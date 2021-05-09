from django.urls import path

from .views import LoggedOAuth2CallbackView, Oauth2SimplifiedView, \
    IntegratoinPartListView, IntegrationPartCreateView, \
    IntegrationPartDeleteView, IntegrationPartUpdateView, BitrixEntrypointView, \
    WebhookView, BitrixInstallView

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

    path('provider_parts/list/',
         IntegratoinPartListView.as_view(),
         name='provider_part-list'),
    path('provider_parts/add/',
         IntegrationPartCreateView.as_view(),
         name='provider_part-create'),
    path('provider_part/delete/<int:pk>/',
         IntegrationPartDeleteView.as_view(),
         name='provider_part-delete'),
    path('provider_part/edit/<int:pk>/',
         IntegrationPartUpdateView.as_view(),
         name='provider_part-edit'),
]
