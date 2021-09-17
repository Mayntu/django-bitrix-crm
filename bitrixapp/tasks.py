from typing import Optional

from celery import shared_task
from django.conf import settings
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from oauth_client.utils import lock_integration, unlock_integration

from .bitrix24 import get_api
from .sync import sync_from_integration, sync_from_webhook


@shared_task
def setup_integration_task(integration_id: int, retry: Optional[int] = None
                           ) -> None:
    """
    Порядок установки:

    - блокировка интеграции
    - установка или обновление полей, встроек и вебхуков
    - разблокировка интеграции
    - синхронизация всех сущностей. прописанных в ``BITRIXAPP_CONFIG.sync``

    При неудачной блокировке задача перезапускается в соответствии с
    настройками из ``BITRIXAPP_CONFIG``
    """
    integration = Integration.objects.get(id=integration_id)

    if not lock_integration(integration):
        CONFIG = settings.BITRIXAPP_CONFIG
        if retry is None:  # default
            retry = CONFIG.setup_integration_retry_attempts
        if retry > 0:
            setup_integration_task.apply_async(
                kwargs={'integration_id': integration_id, 'retry': retry - 1},
                countdown=CONFIG.setup_integration_retry_countdown)
        else:
            return

    api = get_api(integration)
    api.ensure_field_set()
    api.ensure_placement_set()
    api.ensure_webhook_set()

    unlock_integration(integration)

    for entity in settings.BITRIXAPP_CONFIG.sync:
        sync_from_integration(entity=entity, integration=integration)


@shared_task
def sync_from_integration_task(entity: str, integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    sync_from_integration(entity=entity, integration=integration)


@shared_task
def sync_from_all_integrations_task(entity: str) -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_from_integration_task.delay(
            entity=entity, integration_id=integration.id)


@shared_task
def process_webhook_task(integration_id: int, webhook_data: dict) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)

    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        if webhook_config.event.casefold() == webhook_data['event'].casefold():
            if webhook_config.handler:
                handler = import_string(webhook_config.handler)
                handler(api, integration, webhook_data)
            elif webhook_config.sync_entity:
                sync_from_webhook(
                    entity=webhook_config.sync_entity, integration=integration,
                    webhook_data=webhook_data)
