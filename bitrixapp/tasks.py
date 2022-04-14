from datetime import timedelta
from typing import Optional

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.module_loading import import_string
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import WebhookLockOffline
from bitrixapp.sync import sync_from_integration, sync_from_webhook, \
    sync_offline_webhooks
from bitrixapp.utils import report


@shared_task
def setup_integration_task(integration_id: int, retry: Optional[int] = None
                           ) -> None:
    integration = Integration.objects.get(id=integration_id)
    Installer = import_string(settings.BITRIXAPP_CONFIG.installer)
    Installer().install(integration=integration, retry=retry)


@shared_task
def sync_from_integration_task(entity: str, integration_id: int,
                               **kwargs) -> None:
    integration = Integration.objects.get(id=integration_id)
    sync_from_integration(entity=entity, integration=integration, **kwargs)


@shared_task
def sync_from_all_integrations_task(entity: str, **kwargs) -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_from_integration_task.delay(
            entity=entity, integration_id=integration.id, **kwargs)


@shared_task
def process_webhook_task(integration_id: int, event: str, entity_id: str
                         ) -> None:
    integration = Integration.objects.get(id=integration_id)
    if entity_id.isdigit():
        entity_id = int(entity_id)

    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        if webhook_config.event.casefold() == event.casefold():
            if webhook_config.handler:
                api = get_api(integration)
                handler = import_string(webhook_config.handler)
                handler(api, integration, event, entity_id)
            elif webhook_config.sync_entity:
                sync_from_webhook(
                    entity=webhook_config.sync_entity, integration=integration,
                    event=event, external_id=entity_id)


@shared_task
def get_integration_offline_webhook(integration_id: int):
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    response = api.call('event.offline.get')
    result = response.get('result')
    if result:
        sync_offline_webhooks(integration, result)
    elif response.get('error'):
        report('Get offline webhook list', 'error', {'response': response})
    WebhookLockOffline.objects \
        .filter(integration=integration) \
        .update(datetime_lock=None)


@shared_task
def start_sync_offline_webhooks():
    integrations = Integration.objects.filter(install_finish__isnull=False)
    for integration in integrations.iterator(chunk_size=50):
        lock, _ = WebhookLockOffline.objects \
            .get_or_create(integration=integration)
        # if lock.datetime_lock:
        #     if timezone.now() - lock.datetime_lock > timedelta(minutes=10):
        #         extra = {
        #             'lock': lock
        #         }
        #         report('Lock offline webhook more then 10 min',
        #                extra={'lock': lock})
        #     continue
        lock.datetime_lock = timezone.now()
        lock.save(update_fields=['datetime_lock'])
        transaction.on_commit(
            lambda: get_integration_offline_webhook.delay(integration.id))
