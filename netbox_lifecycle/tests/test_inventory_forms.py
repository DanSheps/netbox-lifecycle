from unittest import skipUnless

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from utilities.forms import restrict_form_fields
from utilities.testing import create_test_device

from netbox_lifecycle.forms import (
    SupportContractAssignmentFilterForm,
    SupportContractAssignmentForm,
    SupportContractAssignmentImportForm,
)
from netbox_lifecycle.utilities.inventory import get_asset_model
from netbox_lifecycle.models import SupportContract, SupportSKU, Vendor

Asset = get_asset_model()


class InventoryFormFieldsTestCase(TestCase):
    def test_optional_fields(self):
        for form, field in (
            (SupportContractAssignmentForm(), 'asset'),
            (SupportContractAssignmentImportForm(), 'asset'),
            (SupportContractAssignmentFilterForm(), 'asset_id'),
            (SupportContractAssignmentFilterForm(), 'applicable_device_id'),
        ):
            with self.subTest(form=type(form).__name__, field=field):
                self.assertEqual(field in form.fields, Asset is not None)


@skipUnless(Asset, 'NetBox Inventory is disabled')
class InventoryAssignmentFormTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.device = create_test_device(name='Switch')
        cls.asset = Asset.objects.create(device_type=cls.device.device_type, status='stored', serial='SW001')
        cls.contract = SupportContract.objects.create(vendor=Vendor.objects.create(name='Vendor'), contract_id='C-1')
        cls.sku = SupportSKU.objects.create(manufacturer=cls.device.device_type.manufacturer, sku='SKU-1')

    def test_assign_and_edit_stored_asset(self):
        form = SupportContractAssignmentForm(
            data={'contract': self.contract.pk, 'asset': self.asset.pk, 'sku': self.sku.pk, 'end': '2031-02-01'}
        )
        self.assertTrue(form.is_valid(), form.errors)
        assignment = form.save()
        assignment.refresh_from_db()
        self.assertEqual(assignment.asset, self.asset)
        self.assertEqual(assignment.sku, self.sku)
        self.assertEqual(str(assignment.end_date), '2031-02-01')
        self.assertEqual(SupportContractAssignmentForm(instance=assignment)['asset'].value(), self.asset.pk)

        edit = SupportContractAssignmentForm(
            instance=assignment, data={'contract': self.contract.pk, 'asset': '', 'device': self.device.pk}
        )
        self.assertTrue(edit.is_valid(), edit.errors)
        edit.save()
        assignment.refresh_from_db()
        self.assertIsNone(assignment.asset_id)
        self.assertIsNone(assignment.asset_type_id)
        self.assertEqual(assignment.device, self.device)

    def test_reject_asset_and_device(self):
        form = SupportContractAssignmentForm(
            data={'contract': self.contract.pk, 'asset': self.asset.pk, 'device': self.device.pk}
        )
        self.assertFalse(form.is_valid())

    def test_import_stored_asset(self):
        form = SupportContractAssignmentImportForm(data={'contract': self.contract.contract_id, 'asset': self.asset.pk})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().asset, self.asset)

    def test_reject_asset_without_view_permission(self):
        for form_class, contract in (
            (SupportContractAssignmentForm, self.contract.pk),
            (SupportContractAssignmentImportForm, self.contract.contract_id),
        ):
            with self.subTest(form=form_class.__name__):
                form = form_class(data={'contract': contract, 'asset': self.asset.pk})
                restrict_form_fields(form, AnonymousUser())
                self.assertFalse(form.is_valid())
                self.assertIn('asset', form.errors)
