from unittest import skipIf, skipUnless

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from users.models import ObjectPermission
from utilities.testing import APITestCase, create_test_device

from netbox_lifecycle.utilities.inventory import get_asset_model
from netbox_lifecycle.models import SupportContract, SupportContractAssignment, Vendor


@skipIf(get_asset_model(), 'NetBox Inventory is enabled')
class InventoryDisabledAPITest(APITestCase):
    model = SupportContractAssignment
    view_namespace = 'plugins-api:netbox_lifecycle'
    user_permissions = (
        'netbox_lifecycle.view_supportcontractassignment',
        'netbox_lifecycle.view_supportcontract',
        'dcim.view_device',
    )

    def test_unavailable_filters_do_not_return_unrelated_assignments(self):
        device = create_test_device(name='Switch')
        contract = SupportContract.objects.create(vendor=Vendor.objects.create(name='Vendor'), contract_id='Direct')
        self.model.objects.create(contract=contract, device=device)
        url = self._get_list_url()
        for field in ('asset_id', 'asset_id__n', 'applicable_device_id'):
            with self.subTest(field=field):
                response = self.client.get(url, {field: 9999}, **self.header)
                self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
        response = self.client.get(url, {'device_id': device.pk}, **self.header)
        self.assertHttpStatus(response, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)


@skipUnless(get_asset_model(), 'NetBox Inventory is disabled')
class InventoryAssignmentAPITest(APITestCase):
    model = SupportContractAssignment
    view_namespace = 'plugins-api:netbox_lifecycle'
    user_permissions = (
        'netbox_lifecycle.view_supportcontractassignment',
        'netbox_lifecycle.view_supportcontract',
        'netbox_inventory.view_asset',
        'dcim.view_device',
    )

    @classmethod
    def setUpTestData(cls):
        cls.device = create_test_device(name='Switch')
        cls.asset, cls.spare = [
            get_asset_model().objects.create(device_type=cls.device.device_type, status='stored', serial=serial)
            for serial in ('SN-100', 'SN-101')
        ]
        vendor = Vendor.objects.create(name='Vendor')
        cls.contract = SupportContract.objects.create(vendor=vendor, contract_id='Storage')
        cls.direct = cls.model.objects.create(contract=cls.contract, device=cls.device)
        cls.stored = cls.model.objects.create(contract=cls.contract, asset=cls.asset, end=timezone.now().date())

    def assignment_ids(self, **filters):
        response = self.client.get(self._get_list_url(), filters, **self.header)
        self.assertHttpStatus(response, status.HTTP_200_OK)
        return {row['id'] for row in response.data['results']}

    def test_create_and_update(self):
        self.add_permissions(
            'netbox_lifecycle.add_supportcontractassignment',
            'netbox_lifecycle.change_supportcontractassignment',
        )
        response = self.client.post(
            self._get_list_url(),
            {'asset': self.spare.pk, 'contract': self.contract.pk},
            format='json',
            **self.header,
        )
        self.assertHttpStatus(response, status.HTTP_201_CREATED)
        self.assertEqual(response.data['asset']['serial'], self.spare.serial)
        self.assertIsNone(response.data['device'])

        # A partial update that only changes the date must retain the asset.
        assignment = self.model.objects.get(pk=response.data['id'])
        response = self.client.patch(
            self._get_detail_url(assignment), {'end': '2031-01-01'}, format='json', **self.header
        )
        self.assertHttpStatus(response, status.HTTP_200_OK)
        self.assertEqual(response.data['asset']['id'], self.spare.pk)

    def test_dynamic_device_filter(self):
        replacement = self.model.objects.create(contract=self.contract, asset=self.spare)
        self.assertEqual(self.assignment_ids(asset_id=self.asset.pk), {self.stored.pk})
        self.assertEqual(self.assignment_ids(q=self.asset.serial), {self.stored.pk})
        self.assertEqual(self.assignment_ids(applicable_device_id=self.device.pk), {self.direct.pk})

        self.asset.device = self.device
        self.asset.save()
        self.assertEqual(self.assignment_ids(device_id=self.device.pk), {self.direct.pk})
        self.assertEqual(self.assignment_ids(applicable_device_id=self.device.pk), {self.direct.pk, self.stored.pk})

        self.asset.device = None
        self.asset.save()
        self.assertEqual(self.assignment_ids(applicable_device_id=self.device.pk), {self.direct.pk})
        self.spare.device = self.device
        self.spare.save()
        self.assertEqual(self.assignment_ids(applicable_device_id=self.device.pk), {self.direct.pk, replacement.pk})
        self.assertEqual(self.assignment_ids(asset_id=self.asset.pk), {self.stored.pk})

    def test_hidden_asset(self):
        self.remove_permissions('netbox_inventory.view_asset')
        self.add_permissions('netbox_lifecycle.add_supportcontractassignment')
        self.asset.device = self.device
        self.asset.save()
        self.assertEqual(self.assignment_ids(), {self.direct.pk})
        self.assertEqual(self.assignment_ids(asset_id=self.asset.pk), set())
        self.assertEqual(self.assignment_ids(applicable_device_id=self.device.pk), {self.direct.pk})
        for value in (self.spare.pk, {'serial': self.spare.serial}):
            response = self.client.post(
                self._get_list_url(), {'asset': value, 'contract': self.contract.pk}, format='json', **self.header
            )
            self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
            self.assertIn('asset', response.data)

    def test_hidden_contract(self):
        self.remove_permissions('netbox_lifecycle.view_supportcontract')
        self.add_permissions('netbox_lifecycle.add_supportcontractassignment')
        self.asset.device = self.device
        self.asset.save()
        self.assertEqual(self.assignment_ids(asset_id=self.asset.pk), set())
        self.assertEqual(self.assignment_ids(device_id=self.device.pk), set())
        self.assertEqual(self.assignment_ids(applicable_device_id=self.device.pk), set())
        # An existing assignment must return the same error as a new pair.
        errors = []
        for asset in (self.asset, self.spare):
            response = self.client.post(
                self._get_list_url(), {'asset': asset.pk, 'contract': self.contract.pk}, format='json', **self.header
            )
            self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
            self.assertIn('contract', response.data)
            errors.append(response.data)
        self.assertEqual(errors[0], errors[1])
        self.assertFalse(self.model.objects.filter(asset_id=self.spare.pk).exists())

    def test_patch_hidden_contract(self):
        self.add_permissions('netbox_lifecycle.change_supportcontractassignment')
        hidden = SupportContract.objects.create(vendor=self.contract.vendor, contract_id='Restricted')
        ObjectPermission.objects.filter(name='netbox_lifecycle.view_supportcontract').update(
            constraints={'id': self.contract.pk}
        )
        response = self.client.patch(
            self._get_detail_url(self.stored), {'contract': hidden.pk}, format='json', **self.header
        )
        self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
        self.assertIn('contract', response.data)
        self.stored.refresh_from_db()
        self.assertEqual(self.stored.contract, self.contract)

    def test_protect_assigned_asset_on_delete(self):
        self.add_permissions('netbox_inventory.delete_asset')
        detail = reverse('plugins-api:netbox_inventory-api:asset-detail', args=[self.asset.pk])
        response = self.client.delete(detail, **self.header)
        self.assertHttpStatus(response, status.HTTP_409_CONFLICT)
        url = reverse('plugins-api:netbox_inventory-api:asset-list')
        data = [{'id': self.spare.pk}, {'id': self.asset.pk}]
        response = self.client.delete(url, data, format='json', **self.header)
        self.assertHttpStatus(response, status.HTTP_409_CONFLICT)
        self.spare.refresh_from_db()
        self.asset.refresh_from_db()
        self.stored.refresh_from_db()
        self.assertEqual(self.stored.asset, self.asset)
        self.assertEqual(self.stored.contract, self.contract)

    def graphql_assignments(self):
        data = {
            'query': """
                query ($id: ID!) {
                    support_contract_assignment_list(filters: {asset_id: $id}) {
                        asset { serial }
                        contract { contract_id }
                    }
                }
            """,
            'variables': {'id': self.asset.pk},
        }
        response = self.client.post(reverse('graphql'), data, format='json', **self.header)
        self.assertHttpStatus(response, status.HTTP_200_OK)
        self.assertNotIn('errors', response.json())
        return response.json()['data']['support_contract_assignment_list']

    def test_graphql_asset_without_contract(self):
        self.contract.delete()
        self.assertEqual(
            self.graphql_assignments(),
            [{'asset': {'serial': self.asset.serial}, 'contract': None}],
        )

    def test_graphql_asset(self):
        self.assertEqual(
            self.graphql_assignments(),
            [{'asset': {'serial': self.asset.serial}, 'contract': {'contract_id': self.contract.contract_id}}],
        )
        self.remove_permissions('netbox_inventory.view_asset')
        self.assertEqual(self.graphql_assignments(), [])
