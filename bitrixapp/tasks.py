from celery import shared_task
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api


@shared_task
def process_webhook(integration_id: int, webhook_data: dict) -> None:
    integration = Integration.objects.filter(id=integration_id).first()
    if integration is None:
        return None

    api = get_api(integration)
    if api is None:
        return

    api.process_webhook(webhook_data=webhook_data)
