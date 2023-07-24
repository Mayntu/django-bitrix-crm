import functools
from typing import Optional

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin, \
    AccessMixin
from django.core.signing import dumps
from django.http.response import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.functional import cached_property
from oauth_client.models import Integration

from bitrixapp.auth_utils import get_integration_from_request, \
    get_integration_settings_from_request, get_bitrix_user_form_request
from bitrixapp.choices import SubscriptionCheckResult
from bitrixapp.models import Tariff
from bitrixapp.services import is_admin
from bitrixapp.sync import get_synchronizer


class IntegrationStateMixin(AccessMixin):

    # TODO редиректить на "подождите", если интеграция не установлена
    def dispatch(self, request, *args, **kwargs):
        if not self.integration or not self.integration.is_enabled:
            return render(request,
                          'bitrixapp/errors/integration_disabled.html')
        return super().dispatch(request, *args, **kwargs)


class IntegrationSubscriptionMixin(AccessMixin):
    """
    Миксин предназначен для использования в составе AuthMixinBase. Функционал
    вынесен в отдельный класс для обеспечения "послойной" проверки доступа:
    логин -> доступ по правам -> доступ по тарифу.
    """
    tariff_scope: Optional[str] = None  # разрешает доступ на любом тарифе

    def dispatch(self, request, *args, **kwargs):
        check_result = self.check_subscription()
        if check_result != SubscriptionCheckResult.ALLOWED:
            return self.handle_subscription_error(check_result)
        return super().dispatch(request, *args, **kwargs)

    def check_subscription(self) -> SubscriptionCheckResult:
        """
        Проверяет наличие указанной возможности в текущем тарифе, а также
        активность подписки
        """
        if self.tariff_scope is None:
            return SubscriptionCheckResult.ALLOWED

        subscription = self.integration.subscription
        if not subscription.is_active:
            return SubscriptionCheckResult.EXPIRED

        tariff = subscription.tariff
        if self.tariff_scope not in tariff.scopes:
            return SubscriptionCheckResult.UNAVAILABLE

        # если тариф поддерживает функционал (не было выхода с UNAVAILABLE),
        # но при этом тариф не разрешен, значит работает какое-то
        # количественное ограничение
        supported_tariffs = self.get_allowed_tariffs()
        if tariff not in supported_tariffs:
            return SubscriptionCheckResult.LIMITED

        return SubscriptionCheckResult.ALLOWED

    def get_allowed_tariffs(self):
        """
        Возвращает кверисет тарифов, поддерживающих необходимую
        функциональность. Проверка с подсчётом количества требует
        переопределения этого метода.
        """
        if self.tariff_scope:
            return Tariff.objects.filter(scopes__has_key=self.tariff_scope)
        return Tariff.objects.all()

    def handle_subscription_error(self, check_result):
        q = dumps({
            'check_result': check_result,
            'allowed_tariffs': list(self.get_allowed_tariffs()
                                    .values_list('id', flat=True)),
        })
        return redirect(f"{reverse('bitrixapp:subscription')}?q={q}")


class InitializationMixin(AccessMixin):
    """
    Миксин сделан для решения проблемы с наследованием при переопределении
    метода dispatch.
    Допустим, есть два класса - родитель и потомок. Если у родителя
    переопределён dispatch, то расширить это переопределение в потомке не
    всегда можно, приходится копировать весь код из dispatch родителя.
    Если копирование не делать, то добавлять можно только код, который будет
    работать до вызова родительского dispatch или уже после этого вызова, т.е.
    в самом конце, когда вернётся уже готовый response.
    Хук initialize и все его потомки будут запущены внутри dispatch но перед
    методами-обработчиками типа get, post и т.д., что позволяет расширять его
    сколько необходимо.
    По умолчанию хук не должен ничего возвращать, однако при необходимости из
    него можно вернуть response, например, с какой-то заглушкой или редиректом.
    """

    def dispatch(self, request, *args, **kwargs):
        response = self.initialize(request, *args, **kwargs)
        if response is not None:
            return response
        return super().dispatch(request, *args, **kwargs)

    def initialize(self, request, *args, **kwargs) -> Optional[HttpResponse]:
        return None


class AuthMixinBase(
    LoginRequiredMixin,
    IntegrationStateMixin,
    InitializationMixin,
    UserPassesTestMixin,
    IntegrationSubscriptionMixin,
):
    """
    За счёт наследования от 5 предков позволяет:
    - выяснить, что пользователь залогинен;
    - определить, включена ли интеграция, и отредиректить на заглушку если нет;
    - запустить дополнительные действия в хуке initialize (см. описание)
    - уточнить, имеет ли он доступ к функционалу;
    - проверить, доступен ли этот функционал в действующей подписке;
    """

    @functools.cached_property
    def integration(self) -> Optional['Integration']:
        return get_integration_from_request(self.request)

    @functools.cached_property
    def integration_settings(self) -> Optional['IntegrationSettings']:
        return get_integration_settings_from_request(self.request)

    @functools.cached_property
    def bitrix_user(self) -> Optional['BitrixUser']:
        return get_bitrix_user_form_request(self.request)

    @functools.cached_property
    def user_is_admin(self) -> bool:
        return self.bitrix_user is not None and \
            (self.bitrix_user.is_admin or self.bitrix_user.can_do_anything)

    def test_func(self) -> bool:
        return self.user_is_admin


class AuthMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Оставлено для совместимости с существующими проектами.
    Для новых проектов используйте настраиваемый AuthMixinBase.
    """

    @cached_property
    def user_is_admin(self):
        if not hasattr(self, 'request'):
            raise Exception('Must be used after setup()')

        return hasattr(self, 'bitrix_user') and self.bitrix_user is not None and \
            (self.bitrix_user.is_admin or self.bitrix_user.can_do_anything)

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)

        if self.request.user.is_authenticated:
            integration_id = self.request.session['integration_id']
            self.integration = get_object_or_404(
                Integration, id=integration_id)

            bitrix_user_model = get_synchronizer('user').model
            bitrix_user__bx_id = self.request.session['bitrix_user__bx_id']
            self.bitrix_user = get_object_or_404(
                bitrix_user_model, bx_id=bitrix_user__bx_id,
                integration=self.integration, user=self.request.user)

    def test_func(self):
        # FIXME узнать где используется и заменить на "только для администраторов"
        return True
