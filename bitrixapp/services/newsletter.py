import uuid
from urllib.parse import urljoin

from django.db.models import QuerySet
from django.urls import reverse
from oauth_client.models import Integration


def get_bitrix_users_for_newsletter(integration: Integration
                                    ) -> QuerySet['BitrixUser']:
    from bitrixapp.sync import get_synchronizer

    BitrixUser = get_synchronizer('user').model
    bitrix_users = BitrixUser.objects \
        .filter(integration=integration, active=True, is_admin=True,
                newsletter=True) \
        .prefetch_related('integration')
    return bitrix_users


def ensure_newsletter_unsubscribe_token(bitrix_user: 'BitrixUser') -> None:
    if not bitrix_user.newsletter_unsubscribe_token:
        bitrix_user.newsletter_unsubscribe_token = uuid.uuid4()
        bitrix_user.save(update_fields=['newsletter_unsubscribe_token'])


def add_unsubscribe_link(text: str, bitrix_user: 'BitrixUser') -> str:
    unsubscribe_url = urljoin(bitrix_user.integration.app_url, reverse(
        'bitrixapp:newsletter-unsubscribe',
        kwargs={'token': bitrix_user.newsletter_unsubscribe_token}))
    unsubscribe_text = f'Для отключения рассылки перейдите на страницу ' \
                       f'{unsubscribe_url}'
    return text + '\n\n' + unsubscribe_text
