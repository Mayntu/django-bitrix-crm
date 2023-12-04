import datetime
import os
from copy import copy
from datetime import timedelta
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

from bitrixapp.exceptions import Bitrix24InitError
from bitrixapp.models import Logging
from bitrixapp.utils import report  # noqa
from oauth_client.models import UserToken, Integration
from pybitrix24.requester import calculate_timeout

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

    def call(self, method, params=None, timeout: Optional[int] = None, **kwargs):
        data = super().call(method, params, timeout, **kwargs)

        if data.get('error', '') == 'expired_token':
            tokens = self.refresh_tokens()
            if tokens.get('access_token'):  # токен обновился, пробуем ещё
                data = super().call(method, params, timeout, **kwargs)

        self.handle_common_errors(data)
        return data

    def refresh_tokens(self, **kwargs) -> dict:
        if self.user_token is None:
            return super().refresh_tokens(**kwargs)

        if self.lock_user_token():
            data = super().refresh_tokens(**kwargs)
            self.update_user_token(data)
            self.unlock_user_token()
            return data

        return self.wait_for_user_token()

    def lock_user_token(self) -> bool:
        now = timezone.now()
        free = Q(refresh_lock_datetime=None)
        stale = Q(refresh_lock_datetime__lt=now - timedelta(minutes=1))
        locked = UserToken.objects \
            .filter(free | stale, id=self.user_token.id) \
            .update(refresh_lock_datetime=now)
        return locked

    def update_user_token(self, data: dict) -> bool:
        if data.get('access_token') and data.get('refresh_token'):
            self.user_token.access_token = data['access_token']
            self.user_token.refresh_token = data['refresh_token']
            self.user_token.expires_in = data['expires_in']
            self.user_token.expires_at = \
                timezone.now() + timedelta(seconds=data['expires_in'])
            self.user_token.save()
            return True

        logger.debug(f'Failed to refresh token {self.user_token.id}: {data}')
        return False

    def unlock_user_token(self) -> None:
        self.user_token.refresh_lock_datetime = None
        self.user_token.save(update_fields=['refresh_lock_datetime'])

    def wait_for_user_token(self) -> dict:
        # рассчитываем на обновление в параллельном процессе
        for i in range(1, 11):
            sleep(1)
            self.user_token.refresh_from_db()
            if self.user_token.refresh_lock_datetime is None:
                # разлочился, но не обновился, дальше нет смысла пытаться
                if self.user_token.is_expired:
                    return {}

                self._access_token = self.user_token.access_token
                self._refresh_token = self.user_token.refresh_token
                return {'access_token': self.user_token.access_token,
                        'refresh_token': self.user_token.refresh_token}

        return {}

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


class LoggingMixin:
    integration: Optional[Integration] = None

    def call(self, method, params=None, timeout: Optional[int] = None, **kwargs):
        response = super().call(method, params, timeout, **kwargs)

        error = 'error' in response

        if os.environ.get('USE_DB_LOGS_FOR_PYBITRIX', False):
            Logging.objects.create(
                integration=self.integration,
                method=method,
                params=params,
                response=response,
                error=error)
        else:
            integration_id = getattr(self.integration, 'id')
            integration_endpoint = getattr(self.integration, 'endpoint')
            pybitrix_logger = getLogger('pybitrix')
            pybitrix_logger.debug(
                f'pybitrix request;'
                f' datetime: {datetime.datetime.now().isoformat()};'
                f' integration: #{integration_id} {integration_endpoint};'
                f' method: {method};'
                f' params: {params};'
                f' response: {response};'
                f' error: {error};')

        return response


class RetryMixin:

    def _call(self, url, method, query, params, timeout: Optional[int] = None, **kwargs):
        allow_retry = getattr(settings, 'B24_ALLOW_RETRY', False)
        retry_base_delay = getattr(settings, 'B24_RETRY_BASE_DELAY', 0)
        retry_count = getattr(settings, 'B24_RETRY_COUNT', 0)
        retry_add_delay = getattr(settings, 'B24_RETRY_ADD_DELAY', 0)

        attempt = kwargs.pop('attempt', 0)

        try:
            response = super()._call(url, method, query, params, timeout, **kwargs)
        except Exception as e:
            if allow_retry and attempt < retry_count:
                sleep(retry_base_delay + retry_add_delay * attempt)
                if isinstance(e.__cause__, TimeoutError):
                    # таймаут будет увеличиваться с каждой попыткой
                    timeout = (timeout or calculate_timeout(params)) + 10
                return self._call(url, method, query, params, timeout,
                                  attempt=attempt + 1, **kwargs)
            raise e

        if not response or response.get('error') == 'QUERY_LIMIT_EXCEEDED':
            if allow_retry and attempt < retry_count:
                sleep(retry_base_delay + retry_add_delay * attempt)
                return self._call(url, method, query, params,
                                  attempt=attempt + 1, **kwargs)
        return response

    def call_with_retry(self, method, params=None, retry_count=2):
        """
        Устаревший метод. Повторы настраиваются через переменные окружения и
        обрабатываются в _call
        """
        return self.call(method, params)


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

    def call(self, method, params=None, timeout: Optional[int] = None, **kwargs):
        if self.integration is not None and self.integration.read_only and \
                method.split('.')[-1] in self.write_methods:
            raise ReadOnlyException()
        return super().call(method, params, timeout, **kwargs)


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


class Bitrix24(UserTokenMixin, RetryMixin, PlacementMixin, ReadOnlyMixin,
               WebhookMixin, UserFieldTypeMixin, UserFieldMixin, LoggingMixin,
               pybitrix24.Bitrix24):

    def call_method(self, method, params=None):
        return self.call(method, params)

    def _build_oauth_url(self, action, query=None):
        if action == 'token':
            return 'https://oauth.bitrix.info/oauth/token/'
        return super()._build_oauth_url(action=action, query=query)


# TODO похоже что пора это выпилить или перевести на pybitrix24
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


def get_api(integration: Integration) -> Union[Bitrix24RestHook, Bitrix24]:
    if hasattr(integration, 'api'):
        return integration.api

    if getattr(settings, 'BX_REST_HOOK', ''):
        api = Bitrix24RestHook()
        api.integration = integration
        integration.api = api
        return api

    user = integration.admin
    if not user:
        raise Bitrix24InitError('Integration has no admin')

    user_token = get_user_token(user=user, integration=integration)
    if not user_token:
        raise Bitrix24InitError('User token not found')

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
