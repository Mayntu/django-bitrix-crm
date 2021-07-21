from celery import shared_task
from django.conf import settings
from django.utils.module_loading import import_string
from oauth_client.models import Integration

from .bitrix24 import get_api
from .sync.company import sync_companies
from .sync.contact import sync_contacts
from .sync.deal import sync_deals


@shared_task
def sync_companies_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    sync_companies(api, integration)


@shared_task
def sync_companies_from_all_integrations_task() -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_companies_task.delay(integration_id=integration.id)


@shared_task
def sync_contacts_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    sync_contacts(api, integration)


@shared_task
def sync_contacts_from_all_integrations_task() -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_contacts_task.delay(integration_id=integration.id)


@shared_task
def sync_deals_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    sync_deals(api, integration)


@shared_task
def sync_deals_from_all_integrations_task() -> None:
    for integration in Integration.objects.filter(is_installed=True):
        sync_deals_task.delay(integration_id=integration.id)


@shared_task
def process_webhook_task(integration_id: int, webhook_data: dict) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)

    for event, handler_path in settings.WEBHOOKS.items():
        if event.casefold() == webhook_data['event'].casefold():
            if handler_path:
                handler = import_string(handler_path)
                handler(api, integration, webhook_data)
