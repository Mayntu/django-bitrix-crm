from django.contrib.auth import get_user_model
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_user_token, Bitrix24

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
    return response.get('result', False)
