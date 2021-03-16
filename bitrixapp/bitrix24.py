from datetime import timedelta
from time import sleep
from typing import Optional, Union
from urllib.parse import urljoin

import pybitrix24
import requests
from django.conf import settings
from django.utils import timezone
from oauth_client.models import UserToken, Integration


class UserTokenMixin(pybitrix24.Bitrix24):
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


class ThrottleMixin(pybitrix24.Bitrix24):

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


class Bitrix24(UserTokenMixin, ThrottleMixin):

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
        return BitrixBox()

    if not integration.admin:
        return None
    token = UserToken.objects \
        .filter(user=integration.admin, integration=integration) \
        .first()
    if not token:
        return None
    api = Bitrix24.from_user_token(user_token=token)
    return api
