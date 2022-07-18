from django.urls import path
from django.views.generic import RedirectView

from .views import LoggedOAuth2CallbackView, Oauth2SimplifiedView, \
    ProviderListView, ProviderCreateView, \
    ProviderDeleteView, ProviderUpdateView, BitrixEntrypointView, \
    WebhookSubscriptionSuccess, WebhookView, BitrixInstallView, \
    ListenSignalCreateView, ListenSignalUpdateView, ListenSignalDeleteView, \
    ListenSignalListView


app_name = 'bitrixapp'
urlpatterns = [
    path('oauth2_callback/<int:provider_id>/',
         LoggedOAuth2CallbackView.as_view(),
         name='oauth2_callback_logged'),
    path('oauth2_callback/<path:provider_slug>/',
         LoggedOAuth2CallbackView.as_view(),
         name='oauth2_callback_logged'),

    path('oauth2_callback/<int:provider_id>/',
         Oauth2SimplifiedView.as_view(),
         name='oauth2_callback_part_logged'),
    path('oauth2_callback/<path:provider_slug>/',
         Oauth2SimplifiedView.as_view(),
         name='oauth2_callback_part_logged'),

    path('bitrix_install/<int:provider_id>/',
         BitrixInstallView.as_view(),
         name='bitrix_install'),
    path('bitrix_install/<path:provider_slug>/',
         BitrixInstallView.as_view(),
         name='bitrix_install'),

    path('bitrix_entrypoint/<int:provider_id>/',
         BitrixEntrypointView.as_view(),
         name='bitrix_entrypoint'),
    path('bitrix_entrypoint/<path:provider_slug>/',
         BitrixEntrypointView.as_view(),
         name='bitrix_entrypoint'),

    path('webhooks/bx24/<str:signed_integration_id>/',
         WebhookView.as_view(),
         name='webhook'),

    path('provider/add/',
         ProviderCreateView.as_view(),
         name='provider-create'),
    path('provider/<int:pk>/change/',
         ProviderUpdateView.as_view(),
         name='provider-update'),
    path('provider/<int:pk>/delete/',
         ProviderDeleteView.as_view(),
         name='provider-delete'),
    path('provider/list/',
         ProviderListView.as_view(),
         name='provider-list'),

    path('provider_parts/add/',
         RedirectView.as_view(pattern_name=f'{app_name}:provider-create'),
         name='provider_part-create'),
    path('provider_part/edit/<int:pk>/',
         RedirectView.as_view(pattern_name=f'{app_name}:provider-update'),
         name='provider_part-edit'),
    path('provider_part/delete/<int:pk>/',
         RedirectView.as_view(pattern_name=f'{app_name}:provider-delete'),
         name='provider_part-delete'),
    path('provider_parts/list/',
         RedirectView.as_view(pattern_name=f'{app_name}:provider-list'),
         name='provider_part-list'),
     
    path('listen-signal/add/',
         ListenSignalCreateView.as_view(), name='listen-signal-create'),
    path('listen-signal/edit/<int:pk>/',
         ListenSignalUpdateView.as_view(), name='listen-signal-update'),
    path('listen-signal/delete/<int:pk>/',
         ListenSignalDeleteView.as_view(), name='listen-signal-delete'),
    path('listen-signal/list/',
         ListenSignalListView.as_view(), name='listen-signal-list'),

    path('webhook/subscription/success/',
         WebhookSubscriptionSuccess.as_view(),
         name='webhook-subscription-success'),
]
