import functools
import logging
import os
from datetime import timedelta, datetime
from typing import Optional
from urllib.parse import urlunsplit

from django.conf import settings
from django.contrib.auth import logout, login, get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError, ImproperlyConfigured
from django.core.signing import Signer
from django.db import transaction, IntegrityError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from querystring_parser import parser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_tracking.base_mixins import BaseLoggingMixin
from rest_framework_tracking.models import APIRequestLog

from bitrixapp.bitrix24 import Bitrix24
from bitrixapp.forms import BitrixEntrypointGETForm, BitrixEntrypointPOSTForm
from bitrixapp.models import Tariff, BitrixModel
from bitrixapp.services import get_entity_id_from_webhook, \
    get_entity_type_id_from_webhook, ensure_subscription
from bitrixapp.sync import sync_from_external_id, get_or_sync
from bitrixapp.tasks import setup_integration_task, process_webhook_task
from bitrixapp.utils import non_blocking_update_or_create, placement404
from oauth_client import views as oauth_client_views
from oauth_client.models import Provider, Integration, UserToken

logger = logging.getLogger(__name__)

User = get_user_model()


class LoggingMixin(BaseLoggingMixin):

    def handle_log(self):
        if os.environ.get('USE_DB_LOGS_FOR_DRF', False):
            APIRequestLog(**self.log).save()
        else:
            drf_logger = logging.getLogger('drf')
            drf_logger.debug(
                f'drf request;'
                f' requested_at: {self.log["requested_at"].isoformat()};'
                f' response_ms: {self.log.get("response_ms")};'
                f' path: {self.log.get("path")};'
                f' remote_addr: {self.log.get("remote_addr")};'
                f' host: {self.log.get("host")};'
                f' method: {self.log.get("method")};'
                f' query_params: {self.log.get("query_params")};'
                f' data: {self.log.get("data")};'
                f' response: {self.log.get("response")};'
                f' errors: {self.log.get("errors")};'
                f' status_code: {self.log.get("status_code")};')


class BaseEntrypointView(View):
    http_method_names = ['post', 'head']
    success_url = None

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.provider = self.get_provider()

        try:
            self.request_data = self.get_request_data()
        except ValidationError as e:
            logger.debug('Ошибка авторизации Битрикс24', extra={
                'e': e, 'GET': request.GET, 'POST': request.POST})
            return render(request, template_name='bitrixapp/errors/500_noauth.html')

        self.get_data = self.post_data = self.request_data  # compatibility
        # TODO отрефакторить всё, что ниже, должна быть удобная синхронизация
        #  информации по пользователю и прозрачное сохранение токена
        self.integration = self.get_integration()
        self.ensure_subscription()
        self.api = self.get_api()

        try:
            user_id_response = self.api.call('user.current')
            user_id = user_id_response['result']['ID']
        except KeyError as e:
            logger.debug(
                'Ошибка получения ID пользователя',
                exc_info=True, stack_info=True, extra={
                    'integration': self.integration,
                    'user_id_response': locals().get('user_id_response')})
            return render(
                request,
                template_name='bitrixapp/errors/500_noauth.html',
                context={'error_message': 'Ошибка получения ID пользователя'})

        user = self.get_user(self.integration, user_id)
        self.api.user_token = self.ensure_user_token(user)
        request = self.set_request_user(request, user)
        assert request.user == self.request.user
        self.process()
        return self.process_response(self.integration)

    def get_provider(self) -> Provider:
        provider_id = self.kwargs.get('provider_id', '')
        if provider_id:
            provider = get_object_or_404(Provider, id=provider_id)
            return provider
        provider_slug = self.kwargs.get('provider_slug', '')
        if provider_slug:
            provider = get_object_or_404(Provider, slug=provider_slug)
            return provider
        raise Http404()

    def get_request_data(self):
        get_data_raw = self.request.GET
        get_form = BitrixEntrypointGETForm(data=get_data_raw)
        if not get_form.is_valid():
            raise ValidationError(str(get_form.errors))
        get_data = get_form.cleaned_data

        post_data_raw = self.request.POST
        post_form = BitrixEntrypointPOSTForm(data=post_data_raw)
        if not post_form.is_valid():
            raise ValidationError(str(post_form.errors))
        post_data = post_form.cleaned_data

        request_data = {**get_data, **post_data}
        return request_data

    def get_integration(self) -> Integration:
        """
        Код немножко избыточный, т.к. обработка member_id появилась сильно
        позже обработки домена. Изначально member_id будет пустым, а для
        порталов, переименованных после установки приложения, будет по две
        интеграции, причем member_id можно записать только в одну, т.к. он
        должен быть уникальным. Интеграции при этом надо будет мерджить вручную
        """
        member_id = self.request_data['member_id']
        endpoint = self.request_data['DOMAIN']

        # in case of proxy https
        scheme = self.request.headers.get('X-Forwarded-Proto',
                                          self.request.scheme)
        netloc = self.request.get_host()
        app_url = urlunsplit((scheme, netloc, '', '', ''))

        read_only = self.provider.read_only

        try:
            integration = Integration.objects.get(member_id=member_id)
        except Integration.DoesNotExist:
            try:
                with transaction.atomic():
                    integration = Integration.objects \
                        .create(member_id=member_id, endpoint=endpoint,
                                app_url=app_url, read_only=read_only)
            except IntegrityError:  # гонка или endpoint существует
                try:
                    integration = Integration.objects.get(member_id=member_id)
                except Integration.DoesNotExist:
                    integration = Integration.objects.get(endpoint=endpoint)
                    try:
                        with transaction.atomic():
                            Integration.objects \
                                .filter(id=integration.id) \
                                .update(member_id=member_id)
                        integration.member_id = member_id
                    except IntegrityError:
                        l = logging.getLogger(__name__)
                        l.error(f'Не удалось задать member_id для {endpoint}',
                                extra={'request_data': self.request_data})

        if (integration.endpoint != endpoint) or \
                (integration.app_url != app_url) or \
                (integration.read_only != read_only):
            Integration.objects \
                .filter(id=integration.id) \
                .exclude(endpoint=endpoint, app_url=app_url, read_only=read_only) \
                .update(endpoint=endpoint, app_url=app_url, read_only=read_only)
            integration.endpoint = endpoint
            integration.app_url = app_url
            integration.read_only = read_only

        return integration

    def ensure_subscription(self):
        tariff = Tariff.objects.filter(is_trial=True).first()
        ensure_subscription(self.integration, tariff=tariff)

    def get_api(self) -> Bitrix24:
        access_token = self.request_data['AUTH_ID']
        refresh_token = self.request_data['REFRESH_ID']
        domain = self.request_data['DOMAIN']
        client_id = self.provider.client_id
        client_secret = self.provider.client_secret
        api = Bitrix24.from_credentials(
            access_token=access_token, refresh_token=refresh_token,
            hostname=domain, client_id=client_id, client_secret=client_secret)
        api.integration = self.integration
        self.integration.api = api
        return api

    def get_user(self, integration: Integration, user_id: int) -> User:
        self.bitrix_user, bitrix_user_created = sync_from_external_id(
            'user', integration=integration, external_id=user_id)
        return self.bitrix_user.user

    def ensure_user_token(self, user: User) -> UserToken:
        # TODO оставил для совместимости, наверное стоит больше информаци
        #  складывать в api и сохранять токен прямо оттуда, подставив
        #  пользователя
        expires_in = self.request_data['AUTH_EXPIRES']
        expires_at = timezone.now() + timedelta(seconds=expires_in)
        user_token, _ = self.get_user_token(
            self.integration, self.api._access_token, expires_at,
            self.provider, self.api._refresh_token, '', user)
        return user_token

    def get_user_token(self, integration, access_token, expires_at,
                       provider, refresh_token, scope, user):
        defaults = {
            'scope': scope,
            'expires_at': expires_at,
            'access_token': access_token,
            'refresh_token': refresh_token,
        }
        user_token, created = non_blocking_update_or_create(
            UserToken.objects, defaults=defaults, user=user,
            provider=provider, integration=integration)
        return user_token, created

    def set_request_user(self, request: HttpRequest,
                         user: User) -> HttpRequest:
        if request.user != user:
            logout(request)
        if not request.user.is_authenticated:
            login(request, user,
                  backend='django.contrib.auth.backends.ModelBackend')
        request.session['integration_id'] = self.integration.id
        request.session['bitrix_user_id'] = self.bitrix_user.id
        request.session['bitrix_user__bx_id'] = self.bitrix_user.bx_id
        return request

    def process(self):
        """
        Хук для запуска какой-нибудь дополнительной обработки.
        """
        pass

    def process_response(self, integration: Integration) -> HttpResponse:
        return redirect(self.get_success_url())

    def get_success_url(self) -> str:
        if self.success_url:
            return self.success_url
        else:
            raise ImproperlyConfigured(
                "No URL to redirect to. Provide a success_url.")

    def head(self, request, *args, **kwargs):
        return HttpResponse()


class Oauth2SimplifiedView(BaseEntrypointView):

    def post(self, request, *args, **kwargs):
        logger = logging.getLogger('integrations')

        logger.debug(f'Oauth simple view with: {kwargs}')

        self.provider = self.get_provider()

        data = parser.parse(request.POST.urlencode())
        access_token = data['auth']['access_token']
        refresh_token = data['auth']['refresh_token']
        domain = data['auth']['domain']
        scope = data['auth']['scope']
        user_id = data['auth']['user_id']
        expires_at = datetime.fromtimestamp(int(data['auth']['expires']))

        integration, _ = Integration.objects.get_or_create(endpoint=domain)

        user = self.get_user(integration, user_id)

        user_token, _ = self.get_user_token(
            integration, access_token, expires_at,
            self.provider, refresh_token, scope, user)

        self.process()

        return self.process_response(integration)

    # TODO сделать для установки отдельную вьюху на отдельном урле
    def process(self):
        if not self.integration.is_installed:
            self.integration.admin = self.request.user
            self.integration.save(update_fields=['admin'])
            self.process_setup(self.integration)

    def process_setup(self, integration: Integration) -> None:
        pass

    def get_success_url(self) -> str:
        data = parser.parse(self.request.POST.urlencode())
        return data['auth']['client_endpoint']


class BitrixInstallView(BaseEntrypointView):
    """
    Вьюха установки приложения
    """
    def process(self):
        self.integration.admin = self.request.user
        self.integration.save(update_fields=['admin'])
        self.process_setup(self.integration)

    def process_setup(self, integration: Integration) -> None:
        """
        Метод предназначен для запуска асинхронной задачи установки
        приложения, которая должна блокировать интеграцию и затем отмечать её
        установленной
        """
        transaction.on_commit(
            lambda: setup_integration_task.delay(integration.id))

    def process_response(self, integration: Integration) -> HttpResponse:
        return TemplateResponse(
            self.request,
            'bitrixapp/install_integration.html',
            {'integration': integration,
             'success_url': self.get_success_url()})


class BitrixEntrypointView(BaseEntrypointView):
    """
    Вьюха входа в приложение через основное меню
    """
    pass


class BitrixPlacementView(BaseEntrypointView):
    """
    Вьюха входа в приложение через встройку (ожидается переопределение метода
    get_success_url под нужды конкретного приложения)
    """

    @functools.cached_property
    def placement_object(self) -> Optional[BitrixModel]:
        """
        Объект, для которого зарегистрирована встройка
        """
        # TODO поддержка смартов
        bx_id = self.request_data['PLACEMENT_OPTIONS']['ID']
        placement = self.request_data['PLACEMENT']
        for entity in settings.BITRIXAPP_CONFIG.sync.keys():
            if placement.startswith(entity.upper()):
                return get_or_sync(entity, self.integration, bx_id=bx_id)[0]
        return None

    def process_response(self, integration: Integration) -> HttpResponse:
        """
        Возвращает редирект на url, собранный в get_success_url или заглушку
        """
        if self.placement_object:
            return super().process_response(integration)

        return placement404(self.request, self.request_data['PLACEMENT'])


class BaseActivityHandlerView(LoggingMixin, APIView):
    authentication_classes = []
    permission_classes = []
    log_this_request = True

    @transaction.non_atomic_requests
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        signed_integration_id = self.kwargs['signed_integration_id']
        integration_id = Signer().unsign(signed_integration_id)
        self.integration = Integration.objects \
            .get(id=integration_id, is_enabled=True)

    def handle_exception(self, exc):
        if isinstance(exc, Integration.DoesNotExist):
            # TODO возможно стоит отправлять 403 или 404, но не будет ли
            #  битрикс повторять запросы?
            self.log_this_request = False
            return Response({'status': 'ok'})
        return super().handle_exception(exc)

    def parse_request_data(self):
        return parser.parse(self.request.POST.urlencode())

    def throttled(self, request, wait):
        self.log_this_request = False
        return super().throttled(request, wait)

    def should_log(self, request, response):
        return self.log_this_request


class LoggedOAuth2CallbackView(LoggingMixin,
                               oauth_client_views.OAuth2CallbackView):
    pass


class BitrixThrottle(ScopedRateThrottle):
    """
    Внимание, для использования у вьюхи на момент вызова get_cache_key должны
    быть атрибуты throttle_scope и integration_id, а в настройках должны быть
    прописаны DEFAULT_THROTTLE_RATES (см. настройки example_project)
    """
    scope_attr = 'throttle_scope'
    ident_attr = 'integration_id'

    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': getattr(view, self.scope_attr, None),  # аналог self.scope
            'ident': getattr(view, self.ident_attr, None)
        }


class BitrixWebhookView(LoggingMixin, APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = [BitrixThrottle]
    throttle_scope = 'BITRIX_WEBHOOK'
    log_this_request = True

    @transaction.non_atomic_requests
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def initial(self, request, *args, **kwargs):
        signer = Signer()
        signed_integration_id = self.kwargs['signed_integration_id']
        self.integration_id = signer.unsign(signed_integration_id)

        if not Integration.objects \
                .filter(id=self.integration_id, is_enabled=True) \
                .exists():
            raise Integration.DoesNotExist()

        super().initial(request, *args, **kwargs)

    def handle_exception(self, exc):
        if isinstance(exc, Integration.DoesNotExist):
            # TODO возможно стоит отправлять 403 или 404, но не будет ли
            #  битрикс повторять запросы?
            self.log_this_request = False
            return Response({'status': 'ok'})

        return super().handle_exception(exc)

    def post(self, request, *args, **kwargs):
        webhook_data = parser.parse(request.POST.urlencode())

        event = webhook_data['event'].upper()
        entity_id: str = \
            get_entity_id_from_webhook(webhook_data=webhook_data)
        entity_type_id: Optional[int] = \
            get_entity_type_id_from_webhook(webhook_data=webhook_data)

        task_kwargs = {
            'integration_id': self.integration_id,
            'event': event,
            'entity_id': entity_id,
            'entity_type_id': entity_type_id,
        }
        task_countdown = 0

        # Время по умолчанию которое пропускаем между хуками по одной сущности
        lock_timeout = getattr(settings, 'WEBHOOK_LOCK_TIMEOUT', 10)
        lock_key = repr(task_kwargs)

        # Запускался ли процесс по сделке в течение lock_timeout секунд?
        lock_launch = cache.lock(f'{lock_key}_launch', timeout=lock_timeout)
        if not lock_launch.acquire(blocking=False):
            # Процесс запускался!
            # Проверяем, есть ли отложенный хук на обработку
            lock_delay = cache.lock(f'{lock_key}_delay', timeout=lock_timeout)
            if not lock_delay.acquire(blocking=False):
                # Хук уже отложен, выходим
                return Response({'status': 'ok'})

            # Нет отложенного хука, откладываем свой на lock_timeout секунд
            task_countdown = lock_timeout

        process_webhook_task.apply_async(
            kwargs=task_kwargs, countdown=task_countdown)

        return Response({'status': 'ok'})

    def throttled(self, request, wait):
        self.log_this_request = False
        return super().throttled(request, wait)

    def should_log(self, request, response):
        return self.log_this_request
