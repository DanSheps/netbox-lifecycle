from dcim.api.serializers_.devices import DeviceSerializer, ModuleSerializer
from dcim.api.serializers_.manufacturers import ManufacturerSerializer
from django.utils.translation import gettext as _
from netbox.api.serializers import NetBoxModelSerializer, WritableNestedSerializer
from rest_framework import serializers
from utilities.api import get_related_object_by_attrs
from virtualization.api.serializers_.virtualmachines import VirtualMachineSerializer

from netbox_lifecycle.api._serializers.license import LicenseAssignmentSerializer
from netbox_lifecycle.api._serializers.vendor import VendorSerializer
from netbox_lifecycle.utilities.inventory import get_asset_model, visible_assets
from netbox_lifecycle.models import (
    SupportContract,
    SupportContractAssignment,
    SupportSKU,
)

__all__ = (
    'SupportContractAssignmentSerializer',
    'SupportContractSerializer',
    'SupportSKUSerializer',
)


class SupportSKUSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(
        view_name='plugins-api:netbox_lifecycle-api:supportsku-detail'
    )
    manufacturer = ManufacturerSerializer(nested=True)

    class Meta:
        model = SupportSKU
        fields = (
            'url',
            'id',
            'display',
            'manufacturer',
            'sku',
            'description',
            'comments',
            'tags',
            'custom_fields',
        )
        brief_fields = (
            'url',
            'id',
            'display',
            'manufacturer',
            'sku',
        )


class SupportContractSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(
        view_name='plugins-api:netbox_lifecycle-api:supportcontract-detail'
    )
    vendor = VendorSerializer(nested=True)
    start = serializers.DateField(required=False)
    renewal = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    class Meta:
        model = SupportContract
        fields = (
            'url',
            'id',
            'display',
            'vendor',
            'contract_id',
            'start',
            'renewal',
            'end',
            'description',
            'comments',
            'tags',
            'custom_fields',
        )
        brief_fields = (
            'url',
            'id',
            'display',
            'vendor',
            'contract_id',
        )


if get_asset_model() is not None:

    class NestedInventoryAssetSerializer(WritableNestedSerializer):
        """Specify the Inventory asset ID or a set of attributes that identifies one asset."""

        class Meta:
            model = get_asset_model()
            fields = ('id', 'url', 'display', 'serial', 'asset_tag')

        def to_internal_value(self, data):
            # Restrict numeric IDs as well as attribute-based lookups.
            user = self.context['request'].user
            return get_related_object_by_attrs(visible_assets(user), data, user=user)


class SupportContractAssignmentSerializer(NetBoxModelSerializer):
    url = serializers.HyperlinkedIdentityField(
        view_name='plugins-api:netbox_lifecycle-api:supportcontractassignment-detail'
    )
    contract = SupportContractSerializer(nested=True)
    sku = SupportSKUSerializer(nested=True, required=False, allow_null=True)
    device = DeviceSerializer(nested=True, required=False, allow_null=True)
    if get_asset_model() is not None:
        asset = NestedInventoryAssetSerializer(required=False, allow_null=True)
    module = ModuleSerializer(nested=True, required=False, allow_null=True)
    virtual_machine = VirtualMachineSerializer(
        nested=True, required=False, allow_null=True
    )
    license = LicenseAssignmentSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = SupportContractAssignment
        fields = (
            'url',
            'id',
            'display',
            'contract',
            'sku',
            'device',
            'module',
            'virtual_machine',
            'license',
            'end',
            'description',
            'comments',
            'tags',
            'custom_fields',
        )

        brief_fields = (
            'url',
            'id',
            'display',
            'contract',
            'sku',
            'device',
            'module',
            'virtual_machine',
            'license',
        )
        if get_asset_model() is not None:
            fields += ('asset',)
            brief_fields += ('asset',)

    def validate(self, data):
        # Check visibility before model validation can disclose a duplicate pair.
        if data.get('asset', getattr(self.instance, 'asset_id', None)):
            user = self.context['request'].user
            contract_id = data['contract'].pk if 'contract' in data else getattr(self.instance, 'contract_id', None)
            if not SupportContract.objects.restrict(user, 'view').filter(pk=contract_id).exists():
                raise serializers.ValidationError({'contract': _('Select a valid support contract.')})
        return super().validate(data)
