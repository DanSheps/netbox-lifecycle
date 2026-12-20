from django.utils.translation import gettext as _
from netbox.api.viewsets import NetBoxModelViewSet
from rest_framework.exceptions import ValidationError

from netbox_lifecycle.api.serializers import (
    SupportContractAssignmentSerializer,
    SupportContractSerializer,
    SupportSKUSerializer,
    VendorSerializer,
)
from netbox_lifecycle.filtersets import (
    SupportContractAssignmentFilterSet,
    SupportContractFilterSet,
    SupportSKUFilterSet,
    VendorFilterSet,
)
from netbox_lifecycle.utilities.inventory import get_asset_model
from netbox_lifecycle.models import (
    SupportContract,
    SupportContractAssignment,
    SupportSKU,
    Vendor,
)

__all__ = (
    'SupportContractAssignmentViewSet',
    'SupportContractViewSet',
    'SupportSKUViewSet',
    'VendorViewSet',
)


class VendorViewSet(NetBoxModelViewSet):
    queryset = Vendor.objects.all()
    serializer_class = VendorSerializer
    filterset_class = VendorFilterSet


class SupportSKUViewSet(NetBoxModelViewSet):
    queryset = SupportSKU.objects.all()
    serializer_class = SupportSKUSerializer
    filterset_class = SupportSKUFilterSet


class SupportContractViewSet(NetBoxModelViewSet):
    queryset = SupportContract.objects.all()
    serializer_class = SupportContractSerializer
    filterset_class = SupportContractFilterSet


class SupportContractAssignmentViewSet(NetBoxModelViewSet):
    queryset = SupportContractAssignment.objects.all()
    serializer_class = SupportContractAssignmentSerializer
    filterset_class = SupportContractAssignmentFilterSet
    if get_asset_model() is not None:
        # Inventory uses the asset's hardware type for its display name.
        field_prefetches = {
            ('asset', 'display'): (
                'asset__device_type',
                'asset__module_type',
                'asset__inventoryitem_type',
                'asset__rack_type',
            ),
        }

    def get_queryset(self):
        queryset = super().get_queryset()
        # NetBox applies object permissions in initial() for authenticated users only.
        if not self.request.user.is_authenticated:
            return queryset.restrict(self.request.user, 'view')
        return queryset

    def filter_queryset(self, queryset):
        key = self.filterset_class.unavailable_inventory_filter(self.request.query_params)
        if key:
            raise ValidationError({key: _('This filter requires NetBox Inventory.')})
        return super().filter_queryset(queryset)
