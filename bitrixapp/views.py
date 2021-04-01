from dataclasses import dataclass
from datetime import datetime, timedelta
from logging import getLogger
from typing import Any, Dict, Tuple

from django.conf import settings
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db.models.query import QuerySet
from django.http import Http404, HttpResponse, HttpRequest
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls.base import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import ListView
from django.views.generic import edit
from oauth_client.models import UserToken, ProviderPart, Integration
from oauth_client.views import OAuth2CallbackView
from querystring_parser import parser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_tracking.mixins import LoggingMixin

from bitrixapp.bitrix24 import Bitrix24
from bitrixapp.forms import BitrixEntrypointGETForm, BitrixEntrypointPOSTForm
from bitrixapp.tasks import process_webhook_task

logger = getLogger('integrations')

User = get_user_model()


@dataclass
class Provider:
    codename: str
    client_id: str = ''
    client_secret: str = ''
    authorization_url: str = ''
    token_url: str = ''
    success_url: str = ''


class BaseEntrypointView(View):
    http_method_names = ['post']

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.provider, self.provider_part = self.get_provider()
        self.request_data = self.get_request_data()
        self.integration = self.get_integration()
        self.api = self.get_api()
        user_id = self.api.call('user.current')['result']['ID']
        user = self.get_user(self.integration, user_id)
        user_token = self.ensure_user_token(user)
        request = self.set_request_user(request, user)
        assert request.user == self.request.user
        self.process()
        return self.process_response(self.integration)

    def get_provider(self) -> Tuple[Provider, ProviderPart]:
        codename = self.kwargs['codename']
        part_id = self.kwargs.get('part_id')

        try:
            provider = Provider(codename=codename,
                                **settings.OAUTH2_PROVIDERS[codename])
        except KeyError:
            logger.debug(
                f'Provider {codename} not found in '
                f'{settings.OAUTH2_PROVIDERS}')
            raise Http404()

        if part_id:
            part = ProviderPart.objects.get(pk=part_id)
        else:
            part = None

        return provider, part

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
        integration, _ = Integration.objects.get_or_create(
            endpoint=self.request_data['DOMAIN'])
        return integration

    def get_api(self) -> Bitrix24:
        access_token = self.request_data['AUTH_ID']
        refresh_token = self.request_data['REFRESH_ID']
        domain = self.request_data['DOMAIN']
        if self.provider_part:
            client_id = self.provider_part.client_id
            client_secret = self.provider_part.client_secret
        else:
            client_id = self.provider.client_id
            client_secret = self.provider.client_secret
        api = Bitrix24.from_credentials(
            access_token=access_token, refresh_token=refresh_token,
            hostname=domain, client_id=client_id, client_secret=client_secret)
        return api

    def get_user(self, integration: Integration, user_id: int) -> User:
        """
        :param user_id: user id in bitrix
        """
        username = f'{user_id}@{integration.endpoint}'
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            if settings.OAUTH_REGISTER_NEW:
                logger.debug(f'Registering new user: {username}')
                user = User.objects.create_user(username=username)
            else:
                raise Http404()
        return user

    def ensure_user_token(self, user: User) -> UserToken:
        # TODO оставил для совместимости, наверное стоит больше информаци
        #  складывать в api и сохранять токен прямо оттуда, подставив
        #  пользователя
        expires_in = self.request_data['AUTH_EXPIRES']
        expires_at = timezone.now() + timedelta(seconds=expires_in)
        user_token, _ = self.get_user_token(
            self.integration, self.api._access_token, expires_at,
            self.provider_part, self.provider, self.api._refresh_token, '',
            user)
        return user_token

    def get_user_token(self, integration, access_token, expires_at, part,
                       provider, refresh_token, scope, user):
        user_token, created = UserToken.objects.update_or_create(
            user=user,
            provider=provider.codename,
            provider_part=part,
            endpoint=integration.endpoint,
            defaults={
                'scope': scope,
                'expires_at': expires_at,
                'access_token': access_token,
                'refresh_token': refresh_token,
                'integration': integration,
            })
        return user_token, created

    def set_request_user(self, request: HttpRequest,
                         user: User) -> HttpRequest:
        if request.user != user:
            logout(request)
        if not request.user.is_authenticated:
            login(request, user,
                  backend='django.contrib.auth.backends.ModelBackend')
        return request

    def process(self):
        """
        Хук для запуска какой-нибудь дополнительной обработки.
        """
        pass

    def process_response(self, integration: Integration) -> HttpResponse:
        raise NotImplementedError()


class Oauth2SimplifiedView(BaseEntrypointView):

    def post(self, request, *args, **kwargs):
        logger.debug(f'Oauth simple view with: {kwargs}')

        self.provider, self.provider_part = self.get_provider()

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
            integration, access_token, expires_at, self.provider_part,
            self.provider, refresh_token, scope, user)
        user_token.refresh()

        self.process()

        return self.process_response(integration)

    # TODO сделать для установки отдельную вьюху на отдельном урле
    def process(self):
        if not self.integration.is_installed:
            self.integration.admin = self.request.user
            self.integration.save()
            self.process_setup(self.integration)

    def process_setup(self, integration: Integration) -> None:
        pass

    def process_response(self, integration: Integration) -> HttpResponse:
        data = parser.parse(self.request.POST.urlencode())
        endpoint = data['auth']['client_endpoint']
        return redirect(endpoint)


class BitrixEntrypointView(BaseEntrypointView):

    def post(self, request, *args, **kwargs):
        self.provider, self.provider_part = self.get_provider()

        self.request_data, = self.get_request_data()
        self.get_data = self.post_data = self.request_data  # for compatibility

        domain = self.get_data['DOMAIN']
        if self.provider_part:
            client_id = self.provider_part.client_id
            client_secret = self.provider_part.client_secret
        else:
            client_id = self.provider.client_id
            client_secret = self.provider.client_secret
        access_token = self.post_data['AUTH_ID']
        expires_in = self.post_data['AUTH_EXPIRES']
        expires_at = timezone.now() + timedelta(seconds=expires_in)
        refresh_token = self.post_data['REFRESH_ID']
        scope = ''

        bx24 = Bitrix24.from_credentials(
            access_token=access_token, refresh_token=refresh_token,
            hostname=domain, client_id=client_id, client_secret=client_secret)
        r = bx24.call('user.current')
        user_id = r['result']['ID']

        integration, _ = Integration.objects.get_or_create(endpoint=domain)

        user = self.get_user(integration, user_id)
        if request.user != user:
            logout(request)
        if not request.user.is_authenticated:
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        session_expires_at = request.session.get_expiry_date(
            modification=request.user.last_login)
        if session_expires_at < expires_at:
            request.session.set_expiry(expires_at)

        user_token, _ = self.get_user_token(
            integration, access_token, expires_at, self.provider_part,
            self.provider, refresh_token, scope, request.user)

        self.process()

        return self.process_response(integration)

    # TODO сделать для установки отдельную вьюху на отдельном урле
    def process(self):
        if not self.integration.is_installed:
            self.integration.admin = self.request.user
            self.integration.save()
            self.process_setup(self.integration)

    def process_setup(self, integration: Integration) -> None:
        pass

    def process_response(self, integration: Integration) -> HttpResponse:
        if integration.is_installed:
            return redirect(self.get_success_url())
        # по-хорошему это надо делать скриптом после запуска
        # BX24.installFinish(), но т.к. там никакой callback всё равно не
        # предусмотрен, то пусть так пока
        integration.is_installed = True
        integration.save()
        return TemplateResponse(
            self.request,
            'bitrixapp/install_integration.html',
            {'integration': integration,
             'success_url': self.get_success_url()})

    def get_success_url(self) -> str:
        return '/'


class LoggedOAuth2CallbackView(LoggingMixin, OAuth2CallbackView):
    def get_success_url(self, user_token):
        return super().get_success_url(user_token)


class WebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request, *args, **kwargs):
        webhook_data = parser.parse(request.POST.urlencode())
        logger.debug(f'Webhook recieved: {webhook_data}')
        signer = Signer()
        signed_integration_id = self.kwargs['signed_integration_id']
        integration_id = int(signer.unsign(signed_integration_id))
        process_webhook_task.delay(integration_id=integration_id,
                                   webhook_data=webhook_data)
        return Response({'status': 'ok'})


class IntegrationPartCreateView(PermissionRequiredMixin, edit.CreateView):
    permission_required = 'bitrixapp.integration_admin'
    template_name = 'bitrixapp/integration_part_form.html'
    model = ProviderPart
    fields = ['name', 'client_id', 'client_secret', 'token_url', 'provider']

    def get_initial(self) -> Dict[str, Any]:
        s = super().get_initial()
        s['token_url'] = 'https://oauth.bitrix.info/oauth/token/'
        return s

    def get_success_url(self):
        return reverse_lazy('bitrixapp:provider_part-edit',
                            kwargs={'pk': self.object.id})


class IntegrationPartUpdateView(PermissionRequiredMixin, edit.UpdateView):
    permission_required = 'bitrixapp.integration_admin'
    template_name = 'bitrixapp/integration_part_form.html'
    model = ProviderPart
    fields = ['name', 'client_id', 'client_secret', 'token_url', 'provider']

    def get_success_url(self):
        return reverse_lazy('bitrixapp:provider_part-edit',
                            kwargs={'pk': self.object.id})


class IntegrationPartDeleteView(LoggingMixin, PermissionRequiredMixin,
                                edit.DeleteView):
    permission_required = 'bitrixapp.integration_admin'
    template_name = 'bitrixapp/integration_confirm_delete.html'
    model = ProviderPart
    success_url = reverse_lazy('bitrixapp:provider_part-list')


class IntegratoinPartListView(LoggingMixin, PermissionRequiredMixin, ListView):
    permission_required = 'bitrixapp.integration_admin'
    template_name = 'bitrixapp/integration_part_list.html'

    def get_queryset(self) -> QuerySet:
        return ProviderPart.objects.all()
