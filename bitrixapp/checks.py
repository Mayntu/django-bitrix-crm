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
                hint='Check that BITRIXAPP_CONFIG is in settings.py.',
                id='bitrixapp.E001'
            )
        )
        return errors

    for entity, sync_config in settings.BITRIXAPP_CONFIG.sync.items():
        try:
            import_string(sync_config.synchronizer)
        except ImportError:
            errors.append(
                Error(
                    'Synchronizer is not importable',
                    hint=sync_config,
                    id='bitrixapp.E002'
                )
            )

    for placement_config in settings.BITRIXAPP_CONFIG.placements:
        try:
            reverse(placement_config.handler, kwargs={'provider_id': 1})
        except ValueError:
            errors.append(
                Error(
                    'Handler is not importable',
                    hint=placement_config,
                    id='bitrixapp.E003'
                )
            )

    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        if webhook_config.handler and webhook_config.sync_entity:
            errors.append(Error(
                'Webhook config must have handler or sync_entity specified '
                'but not both'
            ))
        elif webhook_config.handler:
            try:
                import_string(webhook_config.handler)
            except ImportError:
                errors.append(
                    Error(
                        'Handler is not importable',
                        hint=webhook_config,
                        id='bitrixapp.E004'
                    )
                )
        elif webhook_config.sync_entity:
            if not settings.BITRIXAPP_CONFIG.sync.get(webhook_config.sync_entity):
                errors.append(
                    Error(
                        'Sync_entity is not defined in BITRIXAPP_CONFIG.sync',
                        hint=webhook_config,
                        id='bitrixapp.E004'
                    )
                )
        else:
            errors.append(Error(
                'Webhook config must have handler or sync_entity specified'
            ))

    for signal_config in settings.BITRIXAPP_CONFIG.signals:
        try:
            import_string(signal_config.signal)
        except ImportError:
            errors.append(
                Error(
                    'Signal is not importable',
                    hint=signal_config,
                    id='bitrixapp.E002'
                )
            )

    return errors
