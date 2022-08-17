from datetime import datetime, timedelta
from logging import getLogger
from typing import Any, Dict
from urllib.parse import urlunsplit

from dateutil.relativedelta import relativedelta
from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.cache import cache
from django.core.exceptions import (ImproperlyConfigured, PermissionDenied,
                                    ValidationError)
from django.core.signing import Signer, dumps, loads, BadSignature, \
    SignatureExpired
from django.db import transaction
from django.http import (Http404, HttpRequest, HttpResponse,
                         HttpResponseBadRequest)
from django.shortcuts import get_object_or_404, redirect, render
from django.template.response import TemplateResponse
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.functional import cached_property
from django.utils.timezone import localtime
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import (CreateView, DeleteView, ListView,
                                  UpdateView, FormView)
from oauth_client import views as oauth_client_views
from oauth_client.models import Integration, Provider, UserToken
from querystring_parser import parser
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView
from rest_framework_tracking.mixins import LoggingMixin

import bitrixapp.services
from bitrixapp.bitrix24 import Bitrix24
from bitrixapp.forms import BitrixEntrypointGETForm, BitrixEntrypointPOSTForm, \
    TariffSelectForm
from bitrixapp.models import IntegrationSubscription, ListenSignal, Tariff
from bitrixapp.services import (get_bizproc_templates,
                                get_entity_id_from_webhook, is_admin)
from bitrixapp.sync import get_syncronizer, sync_from_external_id
from bitrixapp.tasks import process_webhook_task, setup_integration_task
from bitrixapp.utils import report

logger = getLogger('integrations')

User = get_user_model()


class BitrixWebhookThrottle(SimpleRateThrottle):
    scope = 'bitrix_webhook'

    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': self.scope,
            'ident': request.path,
        }

    def get_rate(self):
        try:
            return self.THROTTLE_RATES[self.scope]
        except KeyError:
            return '20/m'  # 20 запросов в минуту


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
            report(message='Ошибка авторизации Битрикс24', level='warning',
                   extra={'e': e, 'GET': request.GET, 'POST': request.POST})
            return render(request, template_name='bitrixapp/500-auth-error.html')
        self.get_data = self.post_data = self.request_data  # compatibility
        # TODO отрефакторить всё, что ниже, должна быть удобная синхронизация
        #  информации по пользователю и прозрачное сохранение токена
        self.integration = self.get_integration()
        self.api = self.get_api()
        user_id = self.api.call('user.current')['result']['ID']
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
        endpoint = self.request_data['DOMAIN']
        # in case of proxy https
        scheme = self.request.headers.get('X-Forwarded-Proto',
                                          self.request.scheme)
        netloc = self.request.get_host()
        app_url = urlunsplit((scheme, netloc, '', '', ''))
        integration, _ = Integration.objects.update_or_create(
            endpoint=endpoint, defaults={
                'app_url': app_url, 'read_only': self.provider.read_only})
        self.request.session['integration_id'] = integration.id
        subscription, _ = IntegrationSubscription.objects.get_or_create(
            integration=integration)
        return integration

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
        user_token, created = UserToken.objects.update_or_create(
            user=user,
            provider=provider,
            integration=integration,
            defaults={
                'scope': scope,
                'expires_at': expires_at,
                'access_token': access_token,
                'refresh_token': refresh_token,
            })
        return user_token, created

    def set_request_user(self, request: HttpRequest,
                         user: User) -> HttpRequest:
        if request.user != user:
            logout(request)
        if not request.user.is_authenticated:
            login(request, user,
                  backend='django.contrib.auth.backends.ModelBackend')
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
    pass


class LoggedOAuth2CallbackView(LoggingMixin,
                               oauth_client_views.OAuth2CallbackView):
    pass


class WebhookView(LoggingMixin, APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = [BitrixWebhookThrottle]

    def setup(self, request, *args, **kwargs):
        # Стандартный приоритет обработки
        self.task_priority = getattr(
            settings, 'CELERY_TASK_DEFAULT_PRIORITY', 5)

        super().setup(request, *args, **kwargs)

    def throttled(self, request, wait):
        # Пропускаем но снижаем приоритет обработки на минимум
        self.task_priority = 1

    @transaction.non_atomic_requests
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        webhook_data = parser.parse(request.POST.urlencode())
        logger.debug(f'Webhook recieved: {webhook_data}')

        signer = Signer()
        signed_integration_id = self.kwargs['signed_integration_id']
        integration_id = signer.unsign(signed_integration_id)

        integration = Integration.objects.get(id=integration_id)
        if not integration.is_installed:
            return Response({'status': 'ok'})

        # подрезаем хвосты
        # WebhookLock.objects.filter(task_eta__lt=self.task_eta_prev).delete()

        event = webhook_data['event'].upper()
        entity_id = get_entity_id_from_webhook(
            webhook_data=webhook_data).strip()

        task_kwargs = {
            'integration_id': integration.id,
            'event': event,
            'entity_id': entity_id,
        }
        task_countdown = 0

        # Время по умолчанию которое пропускаем между хуками по одной сущности
        lock_timeout = getattr(settings, 'WEBHOOK_LOCK_TIMEOUT', 10)
        lock_key = repr(task_kwargs)

        # Запускался ли процесс по сделке в течение lock_timeout секунд?
        lock_launch = cache.lock(f'{lock_key}_launched', timeout=lock_timeout)
        if not lock_launch.acquire(blocking=False):
            # Процесс запускался!
            # Проверяем, есть ли отложенный хук на обработку
            lock_delay = cache.lock(
                f'{lock_key}_delayed', timeout=lock_timeout)
            if not lock_delay.acquire(blocking=False):
                # Есть, выходим
                logger.debug(f'Skipping webhook {lock_key}')
                return Response({'status': 'ok'})

            # Нету, откладываем свой на lock_timeout секунд
            task_countdown = lock_timeout

        async_result = process_webhook_task.apply_async(
            kwargs=task_kwargs, countdown=task_countdown,
            priority=self.task_priority)

        return Response({'status': 'ok'})


class ProviderFormMixin:
    template_name = 'bitrixapp/provider_form.html'

    def get_success_url(self) -> str:
        return reverse_lazy('bitrixapp:provider-update',
                            kwargs={'pk': self.object.id})


class ProviderCreateView(ProviderFormMixin,
                         oauth_client_views.ProviderCreateView):

    def get_initial(self) -> Dict[str, Any]:
        initial = super().get_initial()
        initial['token_url'] = 'https://oauth.bitrix.info/oauth/token/'
        return initial


class ProviderUpdateView(ProviderFormMixin,
                         oauth_client_views.ProviderUpdateView):
    pass


class ProviderDeleteView(oauth_client_views.ProviderDeleteView):
    template_name = 'bitrixapp/provider_confirm_delete.html'
    success_url = reverse_lazy('bitrixapp:provider-list')


class ProviderListView(oauth_client_views.ProviderListView):
    template_name = 'bitrixapp/provider_list.html'


# TODO Распределить вьюхи по файлам
class AuthMixin(LoginRequiredMixin, UserPassesTestMixin):

    @cached_property
    def user_is_admin(self):
        if not hasattr(self, 'request'):
            raise Exception('Must be used after setup()')

        user_is_admin = is_admin(self.request.user, self.integration)
        return user_is_admin

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)

        if self.request.user.is_authenticated:
            integration_id = self.request.session['integration_id']
            self.integration = get_object_or_404(
                Integration, id=integration_id)

            bitrix_user_model = get_syncronizer('user').model
            bitrix_user__bx_id = self.request.session['bitrix_user__bx_id']
            self.bitrix_user = get_object_or_404(
                bitrix_user_model, bx_id=bitrix_user__bx_id,
                integration=self.integration, user=self.request.user)

    def test_func(self):
        return True


class ListenSignalMixin(AuthMixin):
    model = ListenSignal

    def test_func(self):
        return self.user_is_admin


class ListenSignalFormMixin(ListenSignalMixin):
    template_name = 'bitrixapp/listen_signal_form.html'
    fields = ['signal_name', 'bizproc_template_id']
    success_url = reverse_lazy('bitrixapp:listen-signal-list')

    def get_form_class(self):
        form_class = super().get_form_class()

        signal_choices = [
            (signal_config.name, signal_config.label)
            for signal_config in settings.BITRIXAPP_CONFIG.signals]
        form_class.base_fields['signal_name'] = forms.ChoiceField(
            choices=signal_choices, label='Событие')

        bizproc_choices = [
            (raw_data['ID'], raw_data['NAME'])
            for raw_data in get_bizproc_templates(self.integration)]
        form_class.base_fields['bizproc_template_id'] = forms.ChoiceField(
            choices=bizproc_choices, label='Бизнес-процесс')

        return form_class

    def form_valid(self, form) -> HttpResponse:
        self.object = form.save(commit=False)
        self.object.integration = self.integration
        for bizproc_id, label \
                in form.base_fields['bizproc_template_id'].choices:
            if bizproc_id == self.object.bizproc_template_id:
                self.object.bizproc_template_label = label
        self.object.save()
        return super().form_valid(form)


class ListenSignalCreateView(ListenSignalFormMixin, CreateView):
    pass


class ListenSignalUpdateView(ListenSignalFormMixin, UpdateView):

    def get_queryset(self):
        return super().get_queryset().filter(integration=self.integration)


class ListenSignalDeleteView(ListenSignalMixin, DeleteView):
    template_name = 'bitrixapp/listen_signal_delete.html'
    success_url = reverse_lazy('bitrixapp:listen-signal-list')

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.integration != self.integration:
            raise PermissionDenied()


class ListenSignalListView(ListenSignalMixin, ListView):
    template_name = 'bitrixapp/listen_signal_list.html'

    def get_queryset(self):
        self.qs = super().get_queryset() \
            .filter(integration=self.integration)
        return self.qs


class SubscriptionMixin(AuthMixin):

    def test_func(self):
        return self.user_is_admin


class SubscriptionView(SubscriptionMixin, ListView):
    template_name = 'bitrixapp/subscription.html'
    model = Tariff
    ordering = 'id'
    kassa_method = 'api/v1/subscription/status/'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        subscription = self.integration.subscription
        ctx['subscription'] = subscription
        ctx['current_tariff'] = subscription.tariff
        ctx['last_payment_date_create'], ctx['last_payment_status'] = \
            self.get_last_payment_status(subscription)
        return ctx

    def get_last_payment_status(self, subscription):
        """
        Пытаемся получить данные по последнему платежу из кассы
        """
        if subscription.auto_renewal:  # FIXME почему только для автопродления?
            data = {
                'receiver': settings.PORTAL_BASE_URL,
                'payer': self.integration.endpoint,
                'uuid': subscription.tariff.uuid,
                'name': subscription.tariff.name
            }
            response = bitrixapp.services.kassa_api_request(
                self.kassa_method, data)
            return response.get('date_create'), response.get('status')
        return None, None


class SubscriptionAddView(SubscriptionMixin, FormView):
    """
    Получаем ссылку на оплату из кассы и перенаправляем юзера
    или показываем ошибку.
    """
    template_name = 'bitrixapp/subscription-error.html'
    form_class = TariffSelectForm
    kassa_method = 'api/v1/subscription/create/'
    error_msg = 'Ошибка оплаты. Обратитесь к менеджеру.'

    def form_valid(self, form):
        tariff = form.cleaned_data['tariff']
        # токен для WebhookSubscriptionSuccess
        success_webhook_token = dumps({
            'integration_endpoint': str(self.integration.endpoint),
            'tariff_uuid': str(tariff.uuid),
        })
        data = {
            'receiver': settings.PORTAL_BASE_URL,
            'payer': self.integration.endpoint,
            'app_url_payer': self.integration.app_url,
            'full_name': self.bitrix_user.full_name,
            'phone': (self.bitrix_user.personal_phone or
                      self.bitrix_user.personal_mobile),
            'email': self.bitrix_user.email,
            'tariff_name': tariff.name,
            'tariff_uuid': tariff.uuid,
            'tariff_validity': tariff.validity,
            'tariff_amount': tariff.amount,
            'success_webhook_token': success_webhook_token,
        }
        self.kassa_response = bitrixapp.services.kassa_api_request(
            self.kassa_method, data)
        if 'url' in self.kassa_response:
            return redirect(self.kassa_response['url'])

        # invalid - не опечатка, если редиректа не было, то показываем
        # страницу с ошибкой
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if hasattr(self, 'kassa_response') and 'error' in self.kassa_response:
            ctx['error'] = self.kassa_response['error']
        else:
            ctx['error'] = self.error_msg
        return ctx


class WebhookSubscriptionSuccess(APIView):
    """
    Обработка хука от Финансов+(bitrix_kassa)
    об успешном выполнении платежа.

    При продлении подписки в течение действия тарифа,
    увеличиваем subscription_end дату на кол-во месяцев validity
    Если подписка просрочена, то subscription_start дата - это текущая дата,
    а дата окочания рассчитывается как:
    текущая дата увеличенная на кол-во месяцев validity
    """
    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        token = request.POST.get('token', '')
        try:
            # перехват токена маловероятен, но на всякий случай дополнительно
            # ставлю таймаут в сутки от создания ссылки на платёж
            # TODO по идее надо бы ещё уникальность контролировать (на случай
            #  если касса повторит вебхук, хотя она не должна этого делать)
            data = loads(token, max_age=86400)
        except SignatureExpired:
            report('Подозрительная активность: пришел просроченный платёж',
                   level='warning', extra=loads(token))
            return Response({'status': 'ok'})
        except BadSignature:
            return Response({'status': 'ok'})

        with transaction.atomic():

            integration = Integration.objects \
                .get(endpoint=data['integration_endpoint'])
            isub = IntegrationSubscription.objects \
                .select_for_update() \
                .get(integration=integration)

            tariff = Tariff.objects.get(uuid=data['tariff_uuid'])
            validity = relativedelta(months=tariff.validity)

            now = timezone.now()

            sub_is_new = \
                not isub.subscription_start and not isub.subscription_end
            sub_is_expired = \
                localtime(isub.subscription_end).date() < localtime(now).date()
            if sub_is_new or sub_is_expired:
                isub.subscription_start = now
                isub.subscription_end = now

            isub.subscription_end += validity
            isub.tariff = tariff
            isub.auto_renewal = True
            isub.save()

            return Response({'status': 'ok'})
