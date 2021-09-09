from django.core.checks import Error, Tags, register
from django.utils.module_loading import import_string
from django.urls import reverse
from django.conf import settings


class Tags(Tags):
    bitrixapp = 'bitrixapp'


@register(Tags.bitrixapp)
def import_paths_check(app_configs, **kwargs):
    errors = []

    if not hasattr(settings, 'BITRIXAPP_CONFIG'):
        errors.append(
            Error(
                'No BITRIXAPP_CONFIG found',
                hint='Check BITRIXAPP_CONFIG in settings.py.',
                id='bitrixapp.E001'
            )
        )
        return errors

    for i in settings.BITRIXAPP_CONFIG.sync:
        try:
            import_string(settings.BITRIXAPP_CONFIG.sync[i].synchronizer)
        except ImportError:
            errors.append(
                Error(
                    'Synchronizer error in SyncConfig',
                    hint=settings.BITRIXAPP_CONFIG.sync[i],
                    id='bitrixapp.E002'
                )
            )

    for i in settings.BITRIXAPP_CONFIG.placements:
        try:
            reverse(i.placement)
        except ValueError:
            errors.append(
                Error(
                    'Placement error in PlacementConfig',
                    hint=i,
                    id='bitrixapp.E003'
                )
            )

    for i in settings.BITRIXAPP_CONFIG.webhooks:
        try:
            import_string(i.handler)
        except ImportError:
            errors.append(
                Error(
                    'Handler error in WebhookConfig',
                    hint=i,
                    id='bitrixapp.E004'
                )
            )

    return errors
