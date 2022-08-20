from typing import Dict, Any

from django.urls import reverse_lazy
from oauth_client import views as oauth_client_views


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
