from celery import shared_task
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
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
def process_webhook(integration_id: int, webhook_data: dict) -> None:
    integration = Integration.objects.filter(id=integration_id).first()
    if integration is None:
        return None

    api = get_api(integration)
    if api is None:
        return

    api.process_webhook(webhook_data=webhook_data)
