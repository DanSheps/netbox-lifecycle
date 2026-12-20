import csv
import re
from datetime import timedelta
from html import unescape
from unittest import skipIf, skipUnless
from urllib.parse import parse_qs, urlsplit

from core.models import ObjectType
from dcim.models import ModuleType
from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone
from users.models import ObjectPermission
from utilities.testing import TestCase, create_test_device

from netbox_lifecycle.models import HardwareLifecycle, SupportContract, SupportContractAssignment, SupportSKU, Vendor
from netbox_lifecycle.tables import SupportContractAssignmentTable
from netbox_lifecycle.template_content import AssetContent, template_extensions
from netbox_lifecycle.utilities.inventory import get_asset_model

Asset = get_asset_model()


class InventoryRegistrationTest(SimpleTestCase):
    def test_optional_ui(self):
        self.assertEqual(AssetContent in template_extensions, Asset is not None)
        for column in ('source', 'asset'):
            self.assertEqual(column in SupportContractAssignmentTable.base_columns, Asset is not None)


@skipIf(Asset, 'NetBox Inventory is enabled')
class InventoryDisabledViewTest(TestCase):
    user_permissions = (
        'dcim.view_device',
        'netbox_lifecycle.view_supportcontract',
        'netbox_lifecycle.view_supportcontractassignment',
    )

    def test_saved_inventory_filters(self):
        device = create_test_device(name='Switch')
        contract = SupportContract.objects.create(vendor=Vendor.objects.create(name='Vendor'), contract_id='Direct')
        direct = SupportContractAssignment.objects.create(contract=contract, device=device)
        url = reverse('plugins:netbox_lifecycle:supportcontractassignment_list')
        page = self.client.get(url, {'device_id': device.pk})
        self.assertEqual([row.record for row in page.context['table'].rows], [direct])
        for field in ('asset_id', 'asset_id__n', 'applicable_device_id'):
            with self.subTest(field=field):
                page = self.client.get(url, {field: 9999})
                self.assertHttpStatus(page, 200)
                self.assertEqual(len(page.context['table'].rows), 0)
            for export in ('', 'table'):
                with self.subTest(field=field, export=export):
                    response = self.client.get(url, {field: 9999, 'export': export})
                    self.assertHttpStatus(response, 200)
                    data = b''.join(response.streaming_content) if response.streaming else response.content
                    self.assertEqual(list(csv.DictReader(data.decode().splitlines())), [])


@skipUnless(Asset, 'NetBox Inventory is disabled')
class InventoryLifecycleViewTest(TestCase):
    user_permissions = (
        'netbox_inventory.view_asset',
        'netbox_lifecycle.view_hardwarelifecycle',
        'dcim.view_device',
        'dcim.view_devicetype',
        'dcim.view_moduletype',
    )

    @classmethod
    def setUpTestData(cls):
        cls.device = create_test_device(name='Switch')
        cls.asset = Asset.objects.create(device_type=cls.device.device_type, status='stored', serial='SW-01')
        cls.lifecycle = HardwareLifecycle.objects.create(
            assigned_object=cls.device.device_type, description='Switch milestones', end_of_support='2036-04-15'
        )

    def test_device_type_lifecycle_before_and_after_installation(self):
        for device in (None, self.device):
            with self.subTest(device=device):
                self.asset.device = device
                self.asset.save()
                page = self.client.get(self.asset.get_absolute_url())
                self.assertContains(page, self.lifecycle.description)
                self.assertContains(page, '2036-04-15')

    def test_module_type_with_and_without_lifecycle(self):
        module_type = ModuleType.objects.create(manufacturer=self.device.device_type.manufacturer, model='Line card')
        module = Asset.objects.create(module_type=module_type, status='stored', serial='LC-01')
        page = self.client.get(module.get_absolute_url())
        self.assertNotContains(page, self.lifecycle.description)
        HardwareLifecycle.objects.create(assigned_object=module_type, end_of_support='2038-06-30')
        page = self.client.get(module.get_absolute_url())
        self.assertContains(page, '2038-06-30')
        self.assertNotContains(page, '2036-04-15')

    def test_hidden_lifecycle(self):
        ObjectPermission.objects.filter(name='netbox_lifecycle.view_hardwarelifecycle').update(
            constraints={'id': self.lifecycle.pk + 1}
        )
        page = self.client.get(self.asset.get_absolute_url())
        self.assertNotContains(page, self.lifecycle.description)
        self.assertNotContains(page, '2036-04-15')


@skipUnless(Asset, 'NetBox Inventory is disabled')
class InventoryContractViewTest(TestCase):
    user_permissions = (
        'dcim.view_device',
        'netbox_inventory.view_asset',
        'netbox_lifecycle.view_supportcontract',
        'netbox_lifecycle.view_supportcontractassignment',
    )

    @classmethod
    def setUpTestData(cls):
        cls.device = create_test_device(name='Switch')
        cls.asset = Asset.objects.create(device_type=cls.device.device_type, status='stored', serial='SW-01')
        cls.spare = Asset.objects.create(device_type=cls.device.device_type, status='stored', serial='SW-02')
        cls.sku = SupportSKU.objects.create(manufacturer=cls.device.device_type.manufacturer, sku='SKU-01')
        vendor = Vendor.objects.create(name='Vendor')
        cls.today = timezone.now().date()
        cls.contract = SupportContract.objects.create(vendor=vendor, contract_id='ASSET-01', end=cls.today)
        device_contract = SupportContract.objects.create(vendor=vendor, contract_id='DIRECT-01', end=cls.today)
        cls.direct = SupportContractAssignment.objects.create(contract=device_contract, device=cls.device)
        cls.stored = SupportContractAssignment.objects.create(contract=cls.contract, asset=cls.asset, sku=cls.sku)
        cls.replacement = SupportContractAssignment.objects.create(
            contract=cls.contract, asset=cls.spare, end=cls.today - timedelta(days=1)
        )

    def get_tabs(self, obj):
        page = self.client.get(obj.get_absolute_url())
        self.assertHttpStatus(page, 200)
        path = reverse('plugins:netbox_lifecycle:supportcontractassignment_list')
        urls = re.findall(r'hx-get="([^"]+)"', unescape(page.content.decode()))
        return {parse_qs(urlsplit(url).query)['status'][0]: url for url in urls if urlsplit(url).path == path}

    def get_table(self, url, *expected, show_source=False):
        response = self.client.get(url, HTTP_HX_REQUEST='true')
        self.assertHttpStatus(response, 200)
        table = response.context['table']
        columns = ['contract', 'sku']
        if show_source:
            columns.append('source')
        self.assertEqual([name for name, _ in table.selected_columns], columns)
        self.assertCountEqual([row.record for row in table.rows], expected)
        return table

    def test_stored_asset(self):
        self.add_permissions('netbox_lifecycle.add_supportcontractassignment')
        page = self.client.get(self.asset.get_absolute_url())
        add = reverse('plugins:netbox_lifecycle:supportcontractassignment_add')
        self.assertContains(page, f'{add}?asset={self.asset.pk}&amp;')
        response = self.client.get(add, {'asset': self.asset.pk})
        self.assertHttpStatus(response, 200)
        self.assertEqual(str(response.context['form']['asset'].value()), str(self.asset.pk))
        table = self.get_table(self.get_tabs(self.asset)['active'], self.stored, show_source=True)
        self.assertIn(self.contract.contract_id, table.rows[0].get_cell('contract'))
        self.assertIn(self.sku.sku, table.rows[0].get_cell('sku'))
        self.assertEqual(table.rows[0].get_cell_value('source'), 'Asset')
        self.get_table(self.get_tabs(self.spare)['expired'], self.replacement, show_source=True)

    def test_asset_csv_export(self):
        url = reverse('plugins:netbox_lifecycle:supportcontractassignment_list')
        self.assertContains(self.client.get(url), self.asset.serial)
        for export in ('', 'table'):
            with self.subTest(export=export):
                response = self.client.get(url, {'export': export})
                self.assertHttpStatus(response, 200)
                data = b''.join(response.streaming_content) if response.streaming else response.content
                rows = csv.DictReader(data.decode().splitlines())
                self.assertCountEqual([row['Asset'] for row in rows], [str(self.asset.pk), str(self.spare.pk), ''])

    def test_device_follows_current_link(self):
        tabs = self.get_tabs(self.device)
        self.assertEqual(set(tabs), {'active', 'expired', 'future', 'unspecified'})
        self.get_table(tabs['active'], self.direct)
        self.asset.device = self.device
        self.asset.save()
        table = self.get_table(self.get_tabs(self.device)['active'], self.direct, self.stored, show_source=True)
        sources = {row.record: row.get_cell_value('source') for row in table.rows}
        self.assertEqual(sources, {self.direct: 'Device', self.stored: 'Asset'})
        asset_row = next(row for row in table.rows if row.record == self.stored)
        self.assertIn(self.asset.get_absolute_url(), asset_row.get_cell('source'))
        self.asset.device = None
        self.asset.save()
        self.get_table(self.get_tabs(self.device)['active'], self.direct)
        self.spare.device = self.device
        self.spare.save()
        self.get_table(self.get_tabs(self.device)['expired'], self.replacement, show_source=True)
        self.get_table(self.get_tabs(self.asset)['active'], self.stored, show_source=True)

    def test_device_with_uncovered_asset_keeps_default_columns(self):
        Asset.objects.create(device=self.device, device_type=self.device.device_type, status='used', serial='SW-03')
        self.get_table(self.get_tabs(self.device)['active'], self.direct)

    def test_asset_links_and_object_permissions(self):
        self.remove_permissions('netbox_inventory.view_asset')
        visible = ObjectPermission.objects.create(
            name='Stored asset', actions=['view'], constraints={'pk': self.asset.pk}
        )
        visible.users.add(self.user)
        visible.object_types.add(ObjectType.objects.get_for_model(Asset))
        children = reverse('plugins:netbox_lifecycle:supportcontract_assignments', args=[self.contract.pk])
        for url in (children, reverse('plugins:netbox_lifecycle:supportcontractassignment_list')):
            page = self.client.get(url)
            self.assertContains(page, self.asset.get_absolute_url())
            self.assertNotContains(page, self.spare.serial)
        self.assertContains(self.client.get(self.stored.get_absolute_url()), self.asset.get_absolute_url())
        self.assertHttpStatus(self.client.get(self.replacement.get_absolute_url()), 404)
        self.spare.device = self.device
        self.spare.save()
        self.get_table(self.get_tabs(self.device)['expired'])

    def test_assignment_permission_required(self):
        self.remove_permissions('netbox_lifecycle.view_supportcontractassignment')
        self.assertFalse(self.get_tabs(self.asset))
        self.assertFalse(self.get_tabs(self.device))
