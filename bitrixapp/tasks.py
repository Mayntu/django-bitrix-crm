from celery import shared_task
from django.conf import settings
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from oauth_client.utils import lock_integration, unlock_integration

from .bitrix24 import get_api
from .sync import sync_from_integration


@shared_task
def setup_integration_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)

    api = get_api(integration)

    if not lock_integration(integration):
        return

    # TODO добавить создание полей
    api.ensure_placement_set()
    api.ensure_webhook_set()

    unlock_integration(integration)

    for entity in settings.BITRIXAPP_CONFIG.sync:
        sync_from_integration(entity=entity, integration=integration)


@shared_task
def sync_companies_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    sync_from_integration(entity='company', integration=integration)


@shared_task
def sync_companies_from_all_integrations_task() -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_companies_task.delay(integration_id=integration.id)


@shared_task
def sync_contacts_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    sync_from_integration(entity='contact', integration=integration)


@shared_task
def sync_contacts_from_all_integrations_task() -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_contacts_task.delay(integration_id=integration.id)


@shared_task
def sync_deals_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    sync_from_integration(entity='deal', integration=integration)


@shared_task
def sync_deals_from_all_integrations_task() -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_deals_task.delay(integration_id=integration.id)


@shared_task
def process_webhook_task(integration_id: int, webhook_data: dict) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)

    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        if webhook_config.event.casefold() == webhook_data['event'].casefold():
            handler = import_string(webhook_config.handler)
            if isinstance(handler, type) and hasattr(handler, 'from_webhook'):
                handler().from_webhook(integration=integration,
                                       webhook_data=webhook_data)
            else:
                handler(api, integration, webhook_data)
