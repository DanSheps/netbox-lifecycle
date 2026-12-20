from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from utilities.testing import create_test_device

from netbox_lifecycle.utilities.inventory import get_asset_model
from netbox_lifecycle.models import SupportContract, SupportContractAssignment, SupportSKU, Vendor

Asset = get_asset_model()


class AssignmentTargetTest(TestCase):
    def test_only_inventory_assets_are_valid_generic_targets(self):
        vendor = Vendor.objects.create(name='Vendor')
        contract = SupportContract.objects.create(vendor=vendor, contract_id='Support')
        for fields in (
            {'asset_type': ContentType.objects.get_for_model(Vendor), 'asset_id': vendor.pk},
            {'asset_id': vendor.pk},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValidationError):
                SupportContractAssignment(contract=contract, **fields).full_clean()


@skipUnless(Asset, 'NetBox Inventory is disabled')
class InventoryAssignmentTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.device = create_test_device(name='Switch')
        cls.contract = SupportContract.objects.create(vendor=Vendor.objects.create(name='Vendor'), contract_id='PO-1')
        cls.asset, cls.spare = [
            Asset.objects.create(device_type=cls.device.device_type, status='stored', serial=serial)
            for serial in ('A001', 'A002')
        ]
        cls.assignment = SupportContractAssignment.objects.create(contract=cls.contract, asset=cls.asset)

    def test_unique_per_asset_and_sku(self):
        self.assignment.full_clean()
        duplicate = SupportContractAssignment(contract=self.contract, asset=self.asset)
        with self.assertRaises(ValidationError):
            duplicate.full_clean()
        duplicate.sku = SupportSKU.objects.create(manufacturer=self.device.device_type.manufacturer, sku='Extra')
        duplicate.full_clean()
        SupportContractAssignment(contract=self.contract, asset=self.spare).full_clean()

    def test_exclusive_target(self):
        self.assignment.device = self.device
        with self.assertRaises(ValidationError):
            self.assignment.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.assignment.save()

    def test_missing_asset(self):
        self.assignment.asset_id = self.spare.pk + 100
        with self.assertRaises(ValidationError):
            self.assignment.full_clean()

    def test_assignment_can_be_repaired_after_contract_deletion(self):
        user = get_user_model().objects.create(username='admin', is_superuser=True)
        self.contract.delete()
        assignment = SupportContractAssignment.objects.restrict(user).get(pk=self.assignment.pk)
        self.assertEqual(assignment.asset, self.asset)
        self.assertIsNone(assignment.contract)
        self.assertIsNone(assignment.end_date)
        self.assertEqual(assignment.status, 'unspecified')
        self.assertIn(str(assignment.pk), str(assignment))

    def test_protect_assigned_asset(self):
        with self.assertRaises(ProtectedError) as error, transaction.atomic():
            self.asset.delete()
        self.assertEqual(list(error.exception.protected_objects), [self.assignment])
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.asset, self.asset)

        self.assignment.delete()
        self.asset.delete()
        self.assertTrue(SupportContract.objects.filter(pk=self.contract.pk).exists())
