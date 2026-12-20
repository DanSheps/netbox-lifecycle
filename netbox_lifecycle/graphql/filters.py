from typing import Annotated

import strawberry
import strawberry_django
from netbox.graphql.filters import PrimaryModelFilter

from netbox_lifecycle import models
from netbox_lifecycle.utilities.inventory import get_asset_model

__all__ = (
    'HardwareLifecycleFilter',
    'LicenseAssignmentFilter',
    'LicenseFilter',
    'SupportContractAssignmentFilter',
    'SupportContractFilter',
    'SupportSKUFilter',
    'VendorFilter',
)


@strawberry_django.filter(models.Vendor, lookups=True)
class VendorFilter(PrimaryModelFilter):
    pass


@strawberry_django.filter(models.SupportSKU, lookups=True)
class SupportSKUFilter(PrimaryModelFilter):
    manufacturer: (
        Annotated['ManufacturerFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    manufacturer_id: strawberry.ID | None = strawberry_django.filter_field()


@strawberry_django.filter(models.SupportContract, lookups=True)
class SupportContractFilter(PrimaryModelFilter):
    vendor: (
        Annotated['ManufacturerFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    vendor_id: strawberry.ID | None = strawberry_django.filter_field()


@strawberry_django.filter(models.SupportContractAssignment, lookups=True)
class SupportContractAssignmentFilter(PrimaryModelFilter):
    contract: (
        Annotated[
            'SupportContractFilter', strawberry.lazy('netbox_lifecycle.graphql.filters')
        ]
        | None
    ) = strawberry_django.filter_field()
    contract_id: strawberry.ID | None = strawberry_django.filter_field()
    sku: (
        Annotated[
            'SupportSKUFilter', strawberry.lazy('netbox_lifecycle.graphql.filters')
        ]
        | None
    ) = strawberry_django.filter_field()
    sku_id: strawberry.ID | None = strawberry_django.filter_field()
    device: (
        Annotated['DeviceFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    device_id: strawberry.ID | None = strawberry_django.filter_field()
    if get_asset_model() is not None:
        asset_id: strawberry.ID | None = strawberry_django.filter_field()
    virtual_machine: (
        Annotated[
            'VirtualMachineFilter', strawberry.lazy('virtualization.graphql.filters')
        ]
        | None
    ) = strawberry_django.filter_field()
    virtual_machine_id: strawberry.ID | None = strawberry_django.filter_field()
    license: (
        Annotated['LicenseFilter', strawberry.lazy('netbox_lifecycle.graphql.filters')]
        | None
    ) = strawberry_django.filter_field()
    license_id: strawberry.ID | None = strawberry_django.filter_field()


@strawberry_django.filter(models.License, lookups=True)
class LicenseFilter(PrimaryModelFilter):
    manufacturer: (
        Annotated['ManufacturerFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    manufacturer_id: strawberry.ID | None = strawberry_django.filter_field()


@strawberry_django.filter(models.LicenseAssignment, lookups=True)
class LicenseAssignmentFilter(PrimaryModelFilter):
    vendor: (
        Annotated['VendorFilter', strawberry.lazy('netbox_lifecycle.graphql.filters')]
        | None
    ) = strawberry_django.filter_field()
    vendor_id: strawberry.ID | None = strawberry_django.filter_field()
    license: (
        Annotated['LicenseFilter', strawberry.lazy('netbox_lifecycle.graphql.filters')]
        | None
    ) = strawberry_django.filter_field()
    license_id: strawberry.ID | None = strawberry_django.filter_field()
    device: (
        Annotated['DeviceFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    device_id: strawberry.ID | None = strawberry_django.filter_field()
    virtual_machine: (
        Annotated[
            'VirtualMachineFilter', strawberry.lazy('virtualization.graphql.filters')
        ]
        | None
    ) = strawberry_django.filter_field()
    virtual_machine_id: strawberry.ID | None = strawberry_django.filter_field()


@strawberry_django.filter(models.HardwareLifecycle, lookups=True)
class HardwareLifecycleFilter(PrimaryModelFilter):
    device_type: (
        Annotated['DeviceTypeFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    device_type_id: strawberry.ID | None = strawberry_django.filter_field()
    module_type: (
        Annotated['ModuleTypeFilter', strawberry.lazy('dcim.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    module_type_id: strawberry.ID | None = strawberry_django.filter_field()

    assigned_object_type: (
        Annotated['ContentTypeFilter', strawberry.lazy('core.graphql.filters')] | None
    ) = strawberry_django.filter_field()
    assigned_object_id: strawberry.ID | None = strawberry_django.filter_field()
