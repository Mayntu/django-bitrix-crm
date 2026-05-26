"""example_project URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

from example_app.views import BitrixInstallView, BitrixEntrypointView, DealsListView

urlpatterns = [
    path('',
         TemplateView.as_view(template_name='example_app/index.html'),
         name='index'),

    path('admin/', admin.site.urls),

    path('bitrix_install/<int:provider_id>/',
         BitrixInstallView.as_view(),
         name='bitrix_install'),
    path('bitrix_entrypoint/<int:provider_id>/',
         BitrixEntrypointView.as_view(),
         name='bitrix_entrypoint'),

    path('', include('bitrixapp.urls')),

    # см. документацию о том, как правильно переопределять эти вьюхи
    path('default/', include('bitrixapp.autocomplete.urls')),


    path('deals/', DealsListView.as_view(), name='deals_list'),
]
