"""
Модуль содержит функции для получения часто используемых сущностей из request.
В проектах должны применяться публичные (не начинающиеся с подчёркивания)
функции: get_integration_from_request, get_integration_settings_from_request и
get_bitrix_user_form_request. Эти функции являются плейсхолдерами, внутри себя
они импортируют и вызывают обработчики в соответствии с настройками. Это
позволяет легко переопределить поведение в тестах и при разработке.

Пример. В проекте используется получение интеграции из сессии. В тестах,
вместо того, чтобы пытаться прокинуть id нужной интеграции в сессию,
прописываем в settings.GET_INTEGRATION_FROM_REQUEST путь к функции, в которой
захардкожено возвращение нужной интеграции.
"""

from typing import Optional

from django.conf import settings
from django.http import HttpRequest
from django.utils.module_loading import import_string

from bitrixapp.sync import get_synchronizer


# Integration =================================================================


def get_integration_from_request(request: HttpRequest
                                 ) -> Optional['Integration']:
    if not request:
        return None

    if not hasattr(request, '_integration'):
        func = import_string(settings.GET_INTEGRATION_FROM_REQUEST)
        request._integration = func(request)

    return request._integration


def _get_integration_from_session(request: HttpRequest
                                  ) -> Optional['Integration']:
    """
    Вариант по умолчанию для большей части приложений на сентябрь 2022
    """
    if not request:
        return None

    from oauth_client.models import Integration
    try:
        integration_id = request.session['integration_id']
        return Integration.objects.get(id=integration_id)
    except (KeyError, Integration.DoesNotExist):
        return None


def _get_integration_from_user(request: HttpRequest
                               ) -> Optional['Integration']:
    """
    Вариант для приложений, в которых bitrix_user привязан к user через o2o
    (более простой и предпочтительный)
    """
    if not request:
        return None

    try:
        return request.user.bitrix_user.integration
    except AttributeError:
        return None


def _get_integration_from_settings(request: HttpRequest
                                   ) -> Optional['Integration']:
    """
    Для тестирования
    """
    from oauth_client.models import Integration
    return Integration.objects.get(id=settings.INTEGRATION_ID)


# IntegrationSettings =========================================================


def get_integration_settings_from_request(request: HttpRequest
                                          ) -> Optional['IntegrationSettings']:
    if not request:
        return None

    if not hasattr(request, '_integration_settings'):
        func = import_string(settings.GET_INTEGRATION_SETTINGS_FROM_REQUEST)
        request._integration_settings = func(request)

    return request._integration_settings


def _get_integration_settings_from_integration(request: HttpRequest
                                               ) -> Optional['IntegrationSettings']:
    if not request:
        return None

    integration = get_integration_from_request(request)
    return getattr(integration, 'settings', None)


# BitrixUser ==================================================================


def get_bitrix_user_form_request(request: HttpRequest
                                 ) -> Optional['BitrixUser']:
    if not request:
        return None

    if not hasattr(request, '_bitrix_user'):
        func = import_string(settings.GET_BITRIX_USER_FROM_REQUEST)
        request._bitrix_user = func(request)

    return request._bitrix_user


def _get_bitrix_user_from_session(request: HttpRequest
                                  ) -> Optional['BitrixUser']:
    """
    Вариант по умолчанию для большей части приложений на сентябрь 2022
    """
    if not request:
        return None

    # TODO подумать над необходимостью проверки соответствия Integration и User
    BitrixUser = get_synchronizer('user').model
    try:
        bitrix_user_id = request.session['bitrix_user_id']
        return BitrixUser.objects.get(id=bitrix_user_id)
    except (KeyError, BitrixUser.DoesNotExist):
        return None


def _get_bitrix_user_from_user(request: HttpRequest
                               ) -> Optional['BitrixUser']:
    """
    Вариант для приложений, в которых bitrix_user привязан к user через o2o
    (более простой и предпочтительный)
    """
    if not request:
        return None

    # TODO подумать над необходимостью проверки соответствия Integration
    try:
        return request.user.bitrix_user
    except AttributeError:
        return None


def _get_bitrix_user_from_settings(request: HttpRequest
                                   ) -> Optional['Bitrix_user']:
    """
    Для тестирования
    """
    BitrixUser = get_synchronizer('user').model
    return BitrixUser.objects.get(id=settings.BITRIX_USER_ID)
