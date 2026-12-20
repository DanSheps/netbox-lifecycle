import django_filters
from django.utils import timezone

from dcim.models import Device, Manufacturer, Module, DeviceType
from django.db.models import Q
from django.utils.translation import gettext as _
from netbox.filtersets import NetBoxModelFilterSet
from utilities.filters import MultiValueBigNumberFilter
from utilities.filtersets import register_filterset
from virtualization.models import VirtualMachine

from netbox_lifecycle import constants
from netbox_lifecycle.choices import ContractStatusChoices
from netbox_lifecycle.utilities.inventory import get_asset_model, visible_assets
from netbox_lifecycle.models import (
    License,
    SupportContract,
    SupportContractAssignment,
    SupportSKU,
    Vendor,
)

__all__ = (
    'SupportContractAssignmentFilterSet',
    'SupportContractFilterSet',
    'SupportSKUFilterSet',
    'VendorFilterSet',
)


@register_filterset
class VendorFilterSet(NetBoxModelFilterSet):

    class Meta:
        model = Vendor
        fields = (
            'id',
            'q',
            'name',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = Q(name__icontains=value)
        return queryset.filter(qs_filter).distinct()


@register_filterset
class SupportSKUFilterSet(NetBoxModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer'),
    )
    manufacturer = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer__slug',
        queryset=Manufacturer.objects.all(),
        to_field_name='slug',
        label=_('Manufacturer (slug)'),
    )

    class Meta:
        model = SupportSKU
        fields = (
            'id',
            'q',
            'manufacturer_id',
            'sku',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = Q(sku__icontains=value) | Q(manufacturer__name__icontains=value)
        return queryset.filter(qs_filter).distinct()


@register_filterset
class SupportContractFilterSet(NetBoxModelFilterSet):
    vendor_id = django_filters.ModelMultipleChoiceFilter(
        field_name='vendor',
        queryset=Vendor.objects.all(),
        label=_('Vendor'),
    )
    vendor = django_filters.ModelMultipleChoiceFilter(
        field_name='vendor__name',
        queryset=Vendor.objects.all(),
        to_field_name='name',
        label=_('Vendor (Name)'),
    )

    class Meta:
        model = SupportContract
        fields = (
            'id',
            'q',
            'contract_id',
            'vendor_id',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = Q(vendor__name__icontains=value) | Q(contract_id__icontains=value)
        return queryset.filter(qs_filter).distinct()


@register_filterset
class SupportContractAssignmentFilterSet(NetBoxModelFilterSet):
    contract_id = django_filters.ModelMultipleChoiceFilter(
        field_name='contract',
        queryset=SupportContract.objects.all(),
        label=_('Contract'),
    )
    contract = django_filters.ModelMultipleChoiceFilter(
        field_name='contract__contract_id',
        queryset=SupportContract.objects.all(),
        to_field_name='contract_id',
        label=_('Contract'),
    )
    sku_id = django_filters.ModelMultipleChoiceFilter(
        field_name='sku',
        queryset=SupportSKU.objects.all(),
        label=_('SKU'),
    )
    sku = django_filters.ModelMultipleChoiceFilter(
        field_name='sku__sku',
        queryset=SupportSKU.objects.all(),
        to_field_name='sku',
        label=_('SKU'),
    )
    device_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device__device_type',
        queryset=DeviceType.objects.all(),
        label=_('Device Type (ID)'),
    )
    device_type = django_filters.ModelMultipleChoiceFilter(
        field_name='device__device_type__model',
        queryset=DeviceType.objects.all(),
        to_field_name='model',
        label=_('Device Type (model)'),
    )
    device_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device',
        queryset=Device.objects.all(),
        label=_('Device (ID)'),
    )
    if get_asset_model() is not None:
        asset_id = MultiValueBigNumberFilter(label=_('Asset (ID)'))
        applicable_device_id = MultiValueBigNumberFilter(
            method='filter_applicable_device',
            label=_('Device including linked asset (ID)'),
            help_text=_('Include assignments to the device and its current Inventory asset.'),
        )
    device = django_filters.ModelMultipleChoiceFilter(
        field_name='device__name',
        queryset=Device.objects.all(),
        to_field_name='name',
        label=_('Device (name)'),
    )
    module_id = django_filters.ModelMultipleChoiceFilter(
        field_name='module',
        queryset=Module.objects.all(),
        label=_('Module (ID)'),
    )
    module = django_filters.ModelMultipleChoiceFilter(
        field_name='module__serial',
        queryset=Module.objects.all(),
        to_field_name='serial',
        label=_('Module (serial)'),
    )
    license_id = django_filters.ModelMultipleChoiceFilter(
        field_name='license__license',
        queryset=License.objects.all(),
        label=_('License (ID)'),
    )
    license = django_filters.ModelMultipleChoiceFilter(
        field_name='license__license__name',
        queryset=License.objects.all(),
        to_field_name='name',
        label=_('License (SKU)'),
    )
    virtual_machine_id = django_filters.ModelMultipleChoiceFilter(
        field_name='virtual_machine',
        queryset=VirtualMachine.objects.all(),
        label=_('Virtual Machine (ID)'),
    )
    virtual_machine = django_filters.ModelMultipleChoiceFilter(
        field_name='virtual_machine__name',
        queryset=VirtualMachine.objects.all(),
        to_field_name='name',
        label=_('Virtual Machine (name)'),
    )
    device_status = django_filters.ModelMultipleChoiceFilter(
        field_name='device__status',
        queryset=Device.objects.all(),
        to_field_name='status',
        label=_('Device Status'),
    )
    status = django_filters.ChoiceFilter(
        choices=ContractStatusChoices.CHOICES,
        method='filter_status',
        label=_('Status'),
    )

    class Meta:
        model = SupportContractAssignment
        fields = (
            'id',
            'q',
            'contract_id',
            'sku_id',
            'device_type_id',
            'device_id',
            'module_id',
            'virtual_machine_id',
            'license_id',
            'device_status',
            'status',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = (
            Q(contract__contract_id__icontains=value)
            | Q(contract__vendor__name__icontains=value)
            | Q(sku__sku__icontains=value)
            | Q(device__name__icontains=value)
            | Q(module__serial__icontains=value)
            | Q(module__module_type__model__icontains=value)
            | Q(virtual_machine__name__icontains=value)
            | Q(license__device__name__icontains=value)
            | Q(license__virtual_machine__name__icontains=value)
            | Q(license__license__name__icontains=value)
        )
        if get_asset_model() is not None:
            assets = visible_assets(getattr(self.request, 'user', None)).filter(
                Q(serial__icontains=value) | Q(asset_tag__icontains=value) | Q(name__icontains=value)
            )
            qs_filter |= Q(asset_id__in=assets.values('pk'))
        return queryset.filter(qs_filter).distinct()

    @staticmethod
    def unavailable_inventory_filter(params):
        if get_asset_model() is None:
            for key in params:
                if key.split('__', 1)[0] in ('asset_id', 'applicable_device_id'):
                    return key
        return None

    def filter_queryset(self, queryset):
        # A saved Inventory filter must not expand to all direct assignments.
        if self.unavailable_inventory_filter(self.data):
            return queryset.none()
        queryset = super().filter_queryset(queryset)
        # Use the same contract visibility for direct and combined device lookups.
        if (
            get_asset_model() is not None
            and self.request is not None
            and (self.form.cleaned_data.get('device_id') or self.form.cleaned_data.get('applicable_device_id'))
        ):
            queryset = queryset.filter(contract_id__in=SupportContract.objects.restrict(self.request.user, 'view'))
        return queryset

    def filter_applicable_device(self, queryset, name, value):
        user = getattr(self.request, 'user', None)
        device_ids = Device.objects.restrict(user, 'view').filter(pk__in=value).values('pk')
        # Resolve the current link when the query runs. No copy of the assignment is needed.
        linked_assets = visible_assets(user).filter(device_id__in=device_ids)
        return queryset.filter(Q(device_id__in=device_ids) | Q(asset_id__in=linked_assets))

    def filter_status(self, queryset, name, value):
        today = timezone.now().date()
        expired = Q(end__lt=today) | Q(end__isnull=True, contract__end__lt=today)
        future = Q(contract__start__gt=today)
        unspecified = Q(end__isnull=True, contract__end__isnull=True)
        if value == constants.CONTRACT_STATUS_ACTIVE:
            return queryset.exclude(expired).exclude(future)
        elif value == constants.CONTRACT_STATUS_FUTURE:
            return queryset.filter(future)
        elif value == constants.CONTRACT_STATUS_EXPIRED:
            return queryset.filter(expired)
        elif value == constants.CONTRACT_STATUS_UNSPECIFIED:
            return queryset.filter(unspecified).exclude(future)
        return queryset
