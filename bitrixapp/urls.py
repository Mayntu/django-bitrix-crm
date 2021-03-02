from django.urls import path

from .views import LoggedOAuth2CallbackView, Oauth2SimplifiedView, \
    IntegratoinPartListView, IntegrationPartCreateView, \
    IntegrationPartDeleteView, IntegrationPartUpdateView, BitrixEntrypointView

app_name = 'bitrixapp'
urlpatterns = [
    path('oauth2_callback/<str:codename>/',
         LoggedOAuth2CallbackView.as_view(),
         name='oauth2_callback_logged'),
    path('oauth2_callback/<str:codename>/<int:part_id>/',
         Oauth2SimplifiedView.as_view(),
         name='oauth2_callback_part_logged'),

    path('bitrix_entrypoint/<str:codename>/',
         BitrixEntrypointView.as_view(),
         name='bitrix_entrypoint'),
    path('bitrix_entrypoint/<str:codename>/<int:part_id>/',
         BitrixEntrypointView.as_view(),
         name='bitrix_entrypoint_part'),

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
