from typing import Dict, Any

from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView, ListView

from oauth_client.models import Provider


class ProviderFormMixin:
    template_name = 'bitrixapp/provider_form.html'
    model = Provider
    fields = ['name', 'preset',
              'client_id', 'client_secret',
              'authorization_url', 'token_url']

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Сохранено')
        return response

    def form_invalid(self, form):
        response = super().form_invalid(form)
        messages.error(self.request, 'Ошибка')
        return response

    def get_success_url(self) -> str:
        return reverse_lazy('bitrixapp:provider-update',
                            kwargs={'pk': self.object.id})


class ProviderCreateView(ProviderFormMixin,
                         PermissionRequiredMixin, CreateView):
    permission_required = 'oauth_client.add_provider'

    def get_initial(self) -> Dict[str, Any]:
        initial = super().get_initial()
        initial['token_url'] = 'https://oauth.bitrix.info/oauth/token/'
        return initial


class ProviderUpdateView(ProviderFormMixin,
                         PermissionRequiredMixin, UpdateView):
    permission_required = 'oauth_client.change_provider'


class ProviderDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'oauth_client.delete_provider'
    template_name = 'bitrixapp/provider_confirm_delete.html'
    model = Provider
    success_url = reverse_lazy('bitrixapp:provider-list')

    def delete(self, request, *args, **kwargs):
        response = super().delete(request, *args, **kwargs)
        messages.success(self.request, 'Удалено')
        return response


class ProviderListView(PermissionRequiredMixin, ListView):
    permission_required = 'oauth_client.view_provider'
    template_name = 'bitrixapp/provider_list.html'
    model = Provider
