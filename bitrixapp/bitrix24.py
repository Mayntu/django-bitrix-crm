from datetime import timedelta
from logging import getLogger
from time import sleep
from typing import Optional, Union
from urllib.parse import urljoin

import pybitrix24
import requests
from django.conf import settings
from django.core.signing import Signer
from django.urls import reverse
from django.utils import timezone
from oauth_client.models import UserToken, Integration

logger = getLogger(__name__)


class UserTokenMixin:
    user_token: Optional[UserToken] = None

    @classmethod
    def from_credentials(cls, access_token, refresh_token, **init_kwargs):
        """
        Исходный клиент не подразумевает использования сохранённых токенов,
        данный метод добавляет эту возможность. Метод принимает оба токена и
        те же аргументы, что и __init__.
        """
        instance = cls(**init_kwargs)
        instance._access_token=access_token
        instance._refresh_token=refresh_token
        return instance

    @classmethod
    def from_user_token(cls, user_token: UserToken):
        instance = cls.from_credentials(
            access_token=user_token.access_token,
            refresh_token=user_token.refresh_token,
            hostname=user_token.integration.endpoint,
            client_id=user_token.client_id,
            client_secret=user_token.client_secret)
        instance.user_token = user_token
        return instance

    def call(self, method, params=None):
        if (self.user_token is not None) and self.user_token.is_expired:
            self.refresh_tokens()
        return super().call(method, params)

    def refresh_tokens(self, **kwargs):
        data = super().refresh_tokens(**kwargs)
        if (self.user_token is not None) and ('access_token' in data):
            self.user_token.access_token = data['access_token']
            self.user_token.refresh_token = data['refresh_token']
            self.user_token.expires_in = data['expires_in']
            self.user_token.expires_at = \
                timezone.now() + timedelta(seconds=self.user_token.expires_in)
            self.user_token.save()
        return data


class ThrottleMixin:

    def __init__(self, hostname, client_id=None, client_secret=None, user_id=1):
        super().__init__(hostname, client_id, client_secret, user_id)
        self.called_queries = 0
        self.last_query_time = timezone.now()

    def call(self, method, params=None):
        half_second_ago = timezone.now() - timedelta(seconds=0.5)
        if (self.called_queries > 45) and (self.last_query_time > half_second_ago):
            sleep(0.5)

        response = super().call(method=method, params=params)

        self.called_queries += 1
        self.last_query_time = timezone.now()

        return response


class WebhookMixin:
    integration: Optional[Integration] = None

    def process_webhook(self, webhook_data):
        from bitrixapp.models import Deal
        from bitrixapp.services import SyncDealSerializer, get_company

        logger.debug(f'Processing webhook_data {webhook_data} for intergation {self.integration}')
        if webhook_data['event'] in ['ONCRMDEALADD', 'ONCRMDEALUPDATE']:
            deal_bx_id = int(webhook_data['data']['FIELDS']['ID'])
            deal_raw = self.get_deal(deal_bx_id)
            deal_serializer = SyncDealSerializer(data=deal_raw)
            if not deal_serializer.is_valid():
                return
            deal_data = deal_serializer.validated_data.copy()

            company_bx_id = deal_data.pop('company', {}).get('bx_id')
            deal_data['company'] = get_company(self, self.integration, company_bx_id)

            bx_id = deal_data.pop('bx_id')
            Deal.objects.update_or_create(
                integration=self.integration, bx_id=bx_id, defaults=deal_data)

    def get_deal(self, id):
        deal_info = self.call_method('crm.deal.get', params={'id': id})
        if (not deal_info) or ('result' not in deal_info):
            # Sleep 5 seconds and retry. Useful for box setup. Hook recieved earlier
            # than you actually can get deal
            sleep(5)
            deal_info = self.call_method('crm.deal.get', params={'id': id})
        return deal_info['result']

    def list_webhooks(self):
        return self.call_method('event.get')['result']

    def ensure_webhook_set(self):
        hooks = self.list_webhooks()
        logger.debug(f'Current hooks: {hooks}')
        events = [
            'onCrmDealAdd',
            'onCrmDealUpdate',
        ]
        events = [e.upper() for e in events]  # BX24 Return upper names :()
        signer = Signer()
        hook_url = urljoin(
            settings.WEBHOOK_BASE,
            reverse('bitrixapp:webhook', kwargs={
                'signed_integration_id': signer.sign(self.integration.id)})
        )
        fl = list(filter(lambda x: x['event'] in events, hooks))
        logger.debug(f'Filter result {fl}')
        for f in fl:
            logger.debug(f'Dropping hook: {f}')
            self.call_method('event.unbind', params=f)
        hooks = []
        for event in events:
            logger.debug(f'Creating hook for {event}')
            ret = self.call_method('event.bind', params={
                'event':  event, 'handler': hook_url})
            hooks.append(ret)
        return


class Bitrix24(UserTokenMixin, ThrottleMixin, WebhookMixin, pybitrix24.Bitrix24):

    def call_method(self, method, params=None):
        return self.call(method, params)


class BitrixBox:

    def call(self, method, params=None):
        """
        Requests any Bitrix24 method with/out parameters. See:
        https://training.bitrix24.com/rest_help/js_library/rest/callMethod.php
        :param method: str Dot-noted method name
        :param params: dict Request parameters
        :return: dict Decoded response text
        """
        url = settings.BX_REST_HOOK

        # query = {'auth': self.access_token}
        url = urljoin(url, method)
        try:
            print(f'{url}-{params}')
            r = requests.post(url, json=params, verify=False)
        except requests.exceptions.RequestException as e:
            raise e
            r = None
        try:
            result = r.json()
        except Exception as e:
            raise e
        return result

    def call_method(self, method, params=None):
        return self.call(method, params)


def get_api(integration: Integration) -> Union[BitrixBox, Bitrix24, None]:
    if settings.BITRIX_BOX:
        api = BitrixBox()
        api.integration = integration
        return api

    if not integration.admin:
        return None
    token = UserToken.objects \
        .filter(user=integration.admin, integration=integration) \
        .first()
    if not token:
        return None
    api = Bitrix24.from_user_token(user_token=token)
    api.integration = integration
    return api
