from typing import Annotated

import strawberry
import strawberry_django
from dcim.graphql.types import (
    DeviceType,
    DeviceTypeType,
    ManufacturerType,
    ModuleType,
    ModuleTypeType,
)
from netbox.graphql.types import PrimaryObjectType
from virtualization.graphql.types import VirtualMachineType

from netbox_lifecycle import models
from netbox_lifecycle.utilities.inventory import get_asset_model

from .filters import *

__all__ = (
    'HardwareLifecycleType',
    'LicenseAssignmentType',
    'LicenseType',
    'SupportContractAssignmentType',
    'SupportContractType',
    'SupportSKUType',
    'VendorType',
)


@strawberry_django.type(models.Vendor, fields='__all__', filters=VendorFilter)
class VendorType(PrimaryObjectType):
    name: str


@strawberry_django.type(models.SupportSKU, fields='__all__', filters=SupportSKUFilter)
class SupportSKUType(PrimaryObjectType):

    sku: str
    manufacturer: ManufacturerType


@strawberry_django.type(
    models.SupportContract, fields='__all__', filters=SupportContractFilter
)
class SupportContractType(PrimaryObjectType):

    vendor: VendorType
    contract_id: str
    start: str | None
    renewal: str | None
    end: str | None


@strawberry_django.type(models.License, fields='__all__', filters=LicenseFilter)
class LicenseType(PrimaryObjectType):

    manufacturer: ManufacturerType
    name: str


@strawberry_django.type(
    models.SupportContractAssignment,
    exclude=['asset_type', 'asset_id'],
    filters=SupportContractAssignmentFilter,
)
class SupportContractAssignmentType(PrimaryObjectType):
    contract: SupportContractType | None
    sku: SupportSKUType | None
    device: DeviceType | None
    if get_asset_model() is not None:
        asset_id: strawberry.ID | None
        asset: Annotated['AssetType', strawberry.lazy('netbox_inventory.graphql.types')] | None
    module: ModuleType | None
    virtual_machine: VirtualMachineType | None
    license: LicenseType | None
    end: str | None


@strawberry_django.type(
    models.LicenseAssignment, fields='__all__', filters=LicenseAssignmentFilter
)
class LicenseAssignmentType(PrimaryObjectType):
    license: LicenseType
    vendor: VendorType
    device: DeviceType | None
    virtual_machine: VirtualMachineType | None
    quantity: int | None


@strawberry_django.type(
    models.HardwareLifecycle, fields='__all__', filters=HardwareLifecycleFilter
)
class HardwareLifecycleType(PrimaryObjectType):
    assigned_object_type: (
        Annotated["ContentTypeType", strawberry.lazy('netbox.graphql.types')] | None
    )
    assigned_object_id: int
    assigned_object: (
        Annotated[
            Annotated["DeviceType", strawberry.lazy('dcim.graphql.types')]
            | Annotated["ModuleType", strawberry.lazy('dcim.graphql.types')],
            strawberry.union("HardwareLifecycleObjectTypes"),
        ]
        | None
    )
    end_of_sale: str
    end_of_maintenance: str | None
    end_of_security: str | None
    last_contract_attach: str | None
    last_contract_renewal: str | None
    end_of_support: str
    notice: str | None
    documentation: str | None


class HardwareLifecycleObjectTypes:
    class Meta:
        types = (
            DeviceTypeType,
            ModuleTypeType,
        )

    @classmethod
    def resolve_type(cls, instance, info):
        if type(instance) is DeviceType:
            return DeviceTypeType
        if type(instance) is ModuleType:
            return ModuleTypeType
