"""Optional integration with NetBox Inventory."""

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.db.models import ProtectedError
from django.utils.translation import gettext as _


def get_asset_model():
    if apps.is_installed('netbox_inventory'):
        return apps.get_model('netbox_inventory', 'Asset')
    return None


def visible_assets(user):
    return get_asset_model().objects.restrict(user, 'view')


def protect_asset_assignments(sender, instance, using, **kwargs):
    # A reverse GenericRelation would cascade the deletion to the assignments.
    from netbox_lifecycle.models import SupportContractAssignment

    assignments = SupportContractAssignment.objects.using(using).filter(
        asset_type=ContentType.objects.db_manager(using).get_for_model(sender),
        asset_id=instance.pk,
    )
    if assignments:
        raise ProtectedError(_('Remove the support contract assignments before deleting this asset.'), assignments)
