import datetime
import os
from copy import copy
from datetime import timedelta
from json import JSONDecodeError
from logging import getLogger
from time import sleep
from typing import Optional, Union
from urllib.parse import urljoin

import pybitrix24
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.signing import Signer
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from oauth_client.models import UserToken, Integration
from pybitrix24.exceptions import PBx24RequestError
from pybitrix24.requester import request as pybitrix24_request

from bitrixapp.models import Logging
from bitrixapp.utils import report

logger = getLogger(__name__)

User = get_user_model()


# TODO сделать integration обязательным атрибутом


class UserTokenMixin:
    integration: Optional[Integration] = None
    user_token: Optional[UserToken] = None

    @classmethod
    def from_credentials(cls, access_token, refresh_token, **init_kwargs):
        """
        Исходный клиент не подразумевает использования сохранённых токенов,
        данный метод добавляет эту возможность. Метод принимает оба токена и
        те же аргументы, что и __init__.
        """
        instance = cls(**init_kwargs)
        instance._access_token = access_token
        instance._refresh_token = refresh_token
        return instance

    @classmethod
    def from_user_token(cls, user_token: UserToken):
        credentials = {
            'access_token': user_token.access_token,
            'refresh_token': user_token.refresh_token,
            'hostname': user_token.integration.endpoint,
            'client_id': user_token.client_id,
            'client_secret': user_token.client_secret,
        }
        for k, v in credentials.items():
            if not v:
                raise ValueError(f'{k} is empty. User token #{user_token.id}')

        instance = cls.from_credentials(**credentials)
        instance.user_token = user_token
        instance.integration = user_token.integration
        return instance

    def call(self, method, params=None):
        if (self.user_token is not None) and self.user_token.is_expired:
            self.refresh_tokens()
        data = super().call(method, params)
        self.handle_common_errors(data)
        return data

    def refresh_tokens(self, **kwargs) -> dict:
        if self.user_token is None:
            return super().refresh_tokens(**kwargs)

        free = Q(refresh_lock_datetime=None)
        threshold = timezone.now() - timedelta(minutes=1)
        locked_too_long = Q(refresh_lock_datetime__lt=threshold)
        locked = UserToken.objects \
            .filter(free | locked_too_long, id=self.user_token.id) \
            .update(refresh_lock_datetime=timezone.now())
        if locked:
            data = self.refresh_and_unlock_user_token(**kwargs)
        else:
            data = self.wait_for_user_token()
        return data

    def refresh_and_unlock_user_token(self, **kwargs) -> dict:
        data = super().refresh_tokens(**kwargs)
        self.handle_common_errors(data)
        if data.get('access_token') and data.get('refresh_token'):
            self.user_token.access_token = data['access_token']
            self.user_token.refresh_token = data['refresh_token']
            self.user_token.expires_in = data['expires_in']
            now = timezone.now()
            expires_at = now + timedelta(seconds=data['expires_in'])
            self.user_token.expires_at = expires_at
        else:
            logger.warning(f'Failed to refresh token '
                           f'{self.user_token.id}: {data}')
        self.user_token.refresh_lock_datetime = None
        self.user_token.save()
        return data

    def wait_for_user_token(self) -> dict:
        for attempt in range(5):
            try:
                self.user_token = UserToken.objects \
                    .get(refresh_lock_datetime=None, id=self.user_token.id)
            except UserToken.DoesNotExist:
                sleep(1)
                continue
            else:
                self._access_token = self.user_token.access_token
                self._refresh_token = self.user_token.refresh_token
                return {
                    'access_token': self.user_token.access_token,
                    'refresh_token': self.user_token.refresh_token,
                }
        else:
            raise Exception(f'Failed to wait for token {self.user_token.id}')

    def handle_common_errors(self, data: dict) -> bool:
        """
        Возвращает True если найдена ошибка
        """
        # if data.get('error') == 'NOT_INSTALLED':
        #     self.integration.install_start = None
        #     self.integration.install_finish = None
        #     self.integration.save(update_fields=['install_start',
        #                                          'install_finish'])
        #     report('Integration disabled', level='warning', extra={
        #         'integration': self.integration,
        #         'data': data,
        #     })
        #     return True

        return False


class ThrottleMixin:

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.called_queries = 0
        self.last_query_time = timezone.now()

    def call(self, method, params=None):
        half_second_ago = timezone.now() - timedelta(seconds=0.5)
        if (self.called_queries > 45) and (self.last_query_time > half_second_ago):
            sleep(0.5)

        for attempt in range(5):
            response = super().call(method=method, params=params)
            error = str(response.get('error', ''))
            if error.casefold() == 'QUERY_LIMIT_EXCEEDED'.casefold():
                sleep(0.5 * attempt)
                continue
            else:
                break

        self.called_queries += 1
        self.last_query_time = timezone.now()

        return response


class LoggingMixin:
    integration: Optional[Integration] = None

    def call(self, method, params=None):
        response = super().call(method=method, params=params)

        error = 'error' in response

        if os.environ.get('USE_DB_LOGS_FOR_PYBITRIX', False):
            Logging.objects.create(
                integration=self.integration,
                method=method,
                params=params,
                response=response,
                error=error)
        else:
            pybitrix_logger = getLogger('pybitrix')
            pybitrix_logger.debug(
                f'pybitrix request;'
                f' datetime: {datetime.datetime.now().isoformat()};'
                f' integration: #{self.integration.id} {self.integration.endpoint};'
                f' method: {method};'
                f' params: {params};'
                f' response: {response};'
                f' error: {error};')

        return response


class RetryMixin:

    def call_with_retry(self, method, params=None, retry_count=2):
        """
        Sleep 5 seconds and retry. Useful for box setup. Hook recieved earlier
        than you actually can get required object
        """
        while retry_count > 0:
            retry_count -= 1
            try:
                response = self.call(method, params)
            except PBx24RequestError as e:
                if retry_count > 0:
                    sleep(5)
                    continue
                raise e
            errors = [
                not response,
                'result' not in response,
            ]
            if any(errors):
                sleep(5)
            else:
                break
        return response


class PlacementMixin:
    integration: Optional[Integration] = None
    user_token: Optional[UserToken] = None

    def list_placements(self, fail_silently=False):
        response = self.call('placement.get')
        if fail_silently:
            return response.get('result') or []
        else:
            return response['result']

    def ensure_placement_set(self):
        installed = self.list_placements(fail_silently=True)
        for placement in installed:
            response = self.call('placement.unbind', params=placement)

        configured = settings.BITRIXAPP_CONFIG.placements
        provider = self.user_token.provider
        for placement in configured:
            relative_url = reverse(placement.handler, kwargs={
                'provider_id': provider.id})
            absolute_url = urljoin(self.integration.app_url, relative_url)
            response = self.call('placement.bind', params={
                'placement': placement.placement.upper(),
                'handler': absolute_url,
                'title': placement.title})


class ReadOnlyException(Exception):
    pass


class ReadOnlyMixin:
    integration: Optional[Integration] = None
    write_methods = [
        'add', 'update', 'delete', 'set', 'expose', 'reset',
        'forceCommonScopeForAll', 'kill', 'start', 'terminate'
    ]

    def call(self, method, params=None):
        if self.integration.read_only and \
                method.split('.')[-1] in self.write_methods:
            raise ReadOnlyException()
        return super().call(method, params)


class WebhookMixin:
    integration: Optional[Integration] = None

    def list_webhooks(self, fail_silently=False):
        response = self.call('event.get')
        if fail_silently:
            return response.get('result') or []
        else:
            return response['result']

    def ensure_webhook_set(self):
        # [{"event":"ONAPPUNINSTALL",
        #   "handler":"https:\/\/www.apphost.com\/eventhandler.php",
        #   "auth_type":"0"}]
        installed = self.list_webhooks(fail_silently=True)
        for webhook in installed:
            response = self.call('event.unbind', params=webhook)

        configured = settings.BITRIXAPP_CONFIG.webhooks
        signer = Signer()
        relative_url = reverse('bitrixapp:webhook', kwargs={
            'signed_integration_id': signer.sign(self.integration.id)})
        absolute_url = urljoin(self.integration.app_url, relative_url)
        for webhook in configured:
            params = {
                'event': webhook.event.upper(),
                'handler': absolute_url
            }
            if webhook.offline:
                params['event_type'] = 'offline'
            else:
                params['handler'] = absolute_url
            response = self.call('event.bind', params=params)


class UserFieldTypeMixin:
    integration: Optional[Integration] = None
    user_token: Optional[UserToken] = None

    def ensure_field_types(self):
        for field_type in settings.BITRIXAPP_CONFIG.field_types:
            self.create_or_update_field_type(
                field_type_info=field_type.field_type_info)

    def create_or_update_field_type(self, field_type_info):
        handler_relative = reverse(field_type_info['HANDLER'], kwargs={
            'provider_id': self.user_token.provider.id})
        handler_absolute = urljoin(self.integration.app_url, handler_relative)

        # конфиг мутабельный, пересоздаём, чтобы не портить оригинал заменой
        # handler-а; можно через copy, но тогда не очевидно какие поля внутри
        field_type_info = {
            'USER_TYPE_ID': field_type_info['USER_TYPE_ID'],
            'HANDLER': handler_absolute,
            'TITLE': field_type_info['TITLE'],
            'DESCRIPTION': field_type_info['DESCRIPTION'],
        }

        present_types = self.call('userfieldtype.list').get('result', [])
        # ищем по идентификатору, если нашли - при необходимости обновляем и
        # выходим, если не нашли - создаём новый
        for present_type in present_types:
            if present_type['USER_TYPE_ID'] == field_type_info['USER_TYPE_ID']:
                if present_type != field_type_info:
                    # TODO проверить работоспособность, возможно стоит удалять
                    #  и создавать заново
                    self.call('userfieldtype.update', params=field_type_info)
                break
        else:
            self.call('userfieldtype.add', params=field_type_info)


class UserFieldMixin:

    def ensure_field_set(self):
        for field in settings.BITRIXAPP_CONFIG.fields:
            self.create_or_update_field(
                field_info=field.field_info, scope=field.entity)

    def create_or_update_field(self, field_info, delete=False, scope='deal'):
        # FIXME поддержка всех типов сущностей, не только crm
        scope = scope.replace('_', '.')
        if scope.startswith('crm.'):
            scope = scope.replace('crm.', '', 1)

        fields = self.call(f'crm.{scope}.userfield.list')
        fields = fields['result'] if fields else []
        f = [x for x in fields if x['FIELD_NAME'] == field_info['FIELD_NAME']]
        logger.debug(f'filter fields result {f}')
        params = copy(field_info)
        if not f:
            logger.debug('Creating field for target')
            result = self.call(f'crm.{scope}.userfield.add', params=params)
        else:
            if delete:
                logger.debug('Deleting field')
                logger.debug('Updating case field')
                id = f[0]['ID']
                result = self.call(
                    f'crm.{scope}.userfield.delete', params={'ID': id})
                logger.debug('Creating field for target')
                result = self.call(
                    f'crm.{scope}.userfield.add', params=params)
            else:
                logger.debug('Updating case field')
                id = f[0]['ID']
                params['ID'] = id
                result = self.call(
                    f'crm.{scope}.userfield.update', params=params)


class Bitrix24(UserTokenMixin, ThrottleMixin, RetryMixin,
               PlacementMixin, ReadOnlyMixin, WebhookMixin, UserFieldTypeMixin,
               UserFieldMixin, LoggingMixin, pybitrix24.Bitrix24):
    _call_url_template_second_try = '{url}{method}'

    def _call(self, url, method, query, params):
        try:
            data = super()._call(url, method, query, params)
        except JSONDecodeError:
            url = self._call_url_template_second_try \
                .format(url=url, method=method)
            data = pybitrix24_request(url, query, params)
        return data

    def call_method(self, method, params=None):
        return self.call(method, params)

    def _build_oauth_url(self, action, query=None):
        if action == 'token':
            return 'https://oauth.bitrix.info/oauth/token/'
        return super()._build_oauth_url(action=action, query=query)


# FIXME с PlacementMixin работать не будет, т.к. нужен токен
class Bitrix24RestHook(RetryMixin, PlacementMixin, ReadOnlyMixin, WebhookMixin,
                       UserFieldTypeMixin, UserFieldMixin):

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


def get_api(integration: Integration) -> Union[Bitrix24RestHook, Bitrix24, None]:
    if hasattr(integration, 'api'):
        return integration.api

    if getattr(settings, 'BX_REST_HOOK', ''):
        api = Bitrix24RestHook()
        api.integration = integration
        integration.api = api
        return api

    user = integration.admin
    if not user:
        return None

    user_token = get_user_token(user=user, integration=integration)
    if not user_token:
        return None

    api = Bitrix24.from_user_token(user_token=user_token)
    api.integration = integration
    integration.api = api
    return api


def get_user_token(user: User, integration: Integration
                   ) -> Optional[UserToken]:
    # TODO в редких случаях (например когда провайдер настраивался вручную, а
    #  потом приложение добавили из маркета) у пары user+integration возможно
    #  появление нескольких токенов. Надо подумать, можно ли сделать что-то
    #  более правильное, чем просто взять самый новый токен
    tokens = list(UserToken.objects
                  .filter(user=user, integration=integration)
                  .order_by('-expires_at'))
    if len(tokens) == 0:
        return None
    if len(tokens) == 1:
        return tokens[0]
    if len(tokens) > 1:
        # msg = f'Too many tokens: user {user.id}, integration {integration.id}'
        # report(message=msg, level='warning')
        return tokens[0]
