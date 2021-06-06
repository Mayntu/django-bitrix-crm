from django.contrib.auth import get_user_model
from oauth_client.models import Integration

from .bitrix24 import Bitrix24, get_user_token
from .sync.company import sync_companies, webhook_company_create_update  # noqa
from .sync.contact import sync_contacts, webhook_contact_create_update  # noqa
from .sync.deal import sync_deals, webhook_deal_create_update  # noqa

User = get_user_model()


def is_admin(user: User, integration: Integration) -> bool:
    if user.is_superuser:
        return True

    if user == integration.admin:
        return True

    user_token = get_user_token(user, integration)
    if user_token is None:
        return False

    api = Bitrix24.from_user_token(user_token=user_token)
    response = api.call('user.admin')
    return response['result']
