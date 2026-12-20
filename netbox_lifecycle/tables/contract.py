import django_tables2 as tables
from django.utils.translation import gettext as _
from netbox.tables import ChoiceFieldColumn, NetBoxTable

from netbox_lifecycle.utilities.inventory import get_asset_model
from netbox_lifecycle.models import (
    SupportContract,
    SupportContractAssignment,
    SupportSKU,
    Vendor,
)

__all__ = (
    'SupportContractAssignmentTable',
    'SupportContractTable',
    'SupportSKUTable',
    'VendorTable',
)


class VendorTable(NetBoxTable):
    name = tables.Column(linkify=True, verbose_name=_('Name'))

    class Meta(NetBoxTable.Meta):
        model = Vendor
        fields = (
            'pk',
            'name',
        )
        default_columns = (
            'pk',
            'name',
        )


class SupportSKUTable(NetBoxTable):
    sku = tables.Column(
        verbose_name=_('SKU'),
        linkify=True,
    )
    manufacturer = tables.Column(
        verbose_name=_('Manufacturer'),
        linkify=True,
    )

    class Meta(NetBoxTable.Meta):
        model = SupportSKU
        fields = (
            'pk',
            'manufacturer',
            'sku',
            'description',
            'comments',
        )
        default_columns = (
            'pk',
            'manufacturer',
            'sku',
        )


class SupportContractTable(NetBoxTable):
    contract_id = tables.Column(linkify=True, verbose_name=_('Contract ID'))

    class Meta(NetBoxTable.Meta):
        model = SupportContract
        fields = (
            'pk',
            'contract_id',
            'start',
            'renewal',
            'end',
            'description',
            'comments',
        )
        default_columns = (
            'pk',
            'contract_id',
        )


class SupportContractAssignmentTable(NetBoxTable):
    contract = tables.Column(
        verbose_name=_('Contract'),
        linkify=True,
    )
    sku = tables.Column(
        verbose_name=_('SKU'),
        linkify=True,
    )
    if get_asset_model() is not None:
        asset = tables.Column(verbose_name=_('Asset'), linkify=True, orderable=False)
        source = tables.Column(
            verbose_name=_('Source'),
            accessor='asset',
            orderable=False,
            empty_values=(),
            linkify=lambda value: value.get_absolute_url() if value else None,
        )

        def render_asset(self, value):
            return value.serial or value.asset_tag or value.name or str(value.pk)

        def value_asset(self, record):
            return record.asset_id

        def render_source(self, record):
            if record.asset_id:
                return _('Asset')
            return _('Device') if record.device_id else self.default

    device_name = tables.Column(
        verbose_name=_('Device Name'),
        accessor='device__name',
        linkify=True,
        orderable=True,
    )
    device_serial = tables.Column(
        verbose_name=_('Serial Number'),
        accessor='device__serial',
        orderable=True,
    )
    device_model = tables.Column(
        verbose_name=_('Device Model'),
        accessor='device__device_type__model',
        linkify=False,
        orderable=True,
    )
    device_status = ChoiceFieldColumn(
        verbose_name=_('Device Status'),
        accessor='device__status',
        orderable=True,
    )
    module_name = tables.Column(
        verbose_name=_('Module'),
        accessor='module__module_type__model',
        linkify=True,
        orderable=True,
    )
    module_serial = tables.Column(
        verbose_name=_('Module Serial'),
        accessor='module__serial',
        orderable=True,
    )
    virtual_machine_name = tables.Column(
        verbose_name=_('Virtual Machine'),
        accessor='virtual_machine__name',
        linkify=True,
        orderable=True,
    )
    virtual_machine_status = ChoiceFieldColumn(
        verbose_name=_('VM Status'),
        accessor='virtual_machine__status',
        orderable=True,
    )
    license_name = tables.Column(
        verbose_name=_('License'),
        accessor='license__license__name',
        linkify=False,
        orderable=True,
    )
    quantity = tables.Column(
        verbose_name=_('License Quantity'),
        accessor='license__quantity',
        orderable=False,
    )
    renewal = tables.Column(
        verbose_name=_('Renewal Date'),
        accessor='contract__renewal',
    )
    end = tables.Column(
        verbose_name=_('End Date'),
        accessor='end_date',
        orderable=False,
    )

    class Meta(NetBoxTable.Meta):
        model = SupportContractAssignment
        asset_columns = ('asset',) if get_asset_model() is not None else ()
        fields = (
            'pk',
            'contract',
            'sku',
            *asset_columns,
            'device_name',
            'module_name',
            'virtual_machine_name',
            'license_name',
            'device_model',
            'device_serial',
            'module_serial',
            'device_status',
            'virtual_machine_status',
            'quantity',
            'renewal',
            'end',
            'description',
            'comments',
        )
        default_columns = (
            'pk',
            'contract',
            'sku',
            *asset_columns,
            'device_name',
            'module_name',
            'virtual_machine_name',
            'license_name',
            'device_model',
            'device_serial',
        )
