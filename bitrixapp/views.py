from datetime import datetime
from logging import getLogger
from typing import Any, Dict
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.auth.models import User
from django.db.models.query import QuerySet
from django.http import Http404
from django.shortcuts import redirect
from django.urls.base import reverse_lazy
from django.views import View
from django.views.generic import ListView
from django.views.generic import edit
from oauth_client.models import UserToken, ProviderPart
from oauth_client.views import OAuth2CallbackView
from querystring_parser import parser
from rest_framework_tracking.mixins import LoggingMixin

logger = getLogger('integrations')


class Oauth2SimplifiedView(View):

    def post(self, request, *args, **kwargs):
        logger.debug(f'Oauth simple view with: {kwargs}')
        codename = kwargs['codename']
        part_id = kwargs.get('part_id')
        try:
            provider = settings.OAUTH2_PROVIDERS[codename]
            if part_id:
                part = ProviderPart.objects.get(pk=part_id)
            else:
                part = None
        except KeyError:
            logger.debug(
                f'Provider {codename} not found in {settings.OAUTH2_PROVIDERS}')
            raise Http404()
        data = parser.parse(request.POST.urlencode())
        access_token = data['auth']['access_token']
        refresh_token = data['auth']['refresh_token']
        endpoint = data['auth']['client_endpoint']
        domain = data['auth']['domain']
        scope = data['auth']['scope']
        user_id = data['auth']['user_id']
        expires_at = datetime.fromtimestamp(int(data['auth']['expires']))

        user = request.user
        if user.is_anonymous:
            if settings.OAUTH_REGISTER_NEW:
                username = f'{user_id}@{domain}'
                user = User.objects.filter(username=username).first()
                if not user:
                    logger.debug(f'Registering new user: {username}')
                    user = User.objects.create_user(username=username)
            else:
                raise Http404
        try:
            user_token = UserToken.objects.get(user=user,
                                               provider=codename)
            logger.debug('Current token found')
        except UserToken.DoesNotExist:
            user_token = UserToken(user=user, provider=codename)
            logger.debug('New token created')
        user_token.scope = scope
        user_token.expires_at = expires_at
        user_token.access_token = access_token
        user_token.refresh_token = refresh_token
        user_token.endpoint = urlparse(endpoint).netloc
        user_token.provider_part = part
        user_token.save()
        user_token.refresh()
        return redirect(endpoint)


class LoggedOAuth2CallbackView(LoggingMixin, OAuth2CallbackView):
    def get_success_url(self, user_token):
        return super().get_success_url(user_token)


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
