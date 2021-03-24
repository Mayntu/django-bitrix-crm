from celery import shared_task
from django.utils.module_loading import import_string
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.config import WEBHOOKS
from bitrixapp.services import sync_deals, sync_deals_from_all_integrations


@shared_task
def sync_deals_task(integration_id: int) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    sync_deals(api, integration)


@shared_task()
def sync_deals_from_all_integrations_task() -> None:
    sync_deals_from_all_integrations()


@shared_task
def process_webhook_task(integration_id: int, webhook_data: dict) -> None:
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)

    for event, handler_path in WEBHOOKS.items():
        if event.casefold() == webhook_data['event'].casefold():
            if handler_path:
                handler = import_string(handler_path)
                handler(api, integration, webhook_data)
