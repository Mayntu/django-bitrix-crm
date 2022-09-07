from typing import Optional

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin, \
    AccessMixin
from django.shortcuts import get_object_or_404
from django.template.response import TemplateResponse
from django.utils.functional import cached_property
from oauth_client.models import Integration

from bitrixapp.auth_utils import get_integration_from_request, \
    get_bitrix_user_form_request
from bitrixapp.choices import SubscriptionCheckResult
from bitrixapp.models import Tariff
from bitrixapp.services import is_admin
from bitrixapp.sync import get_syncronizer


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
        if not subscription.subscription_active:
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
        return TemplateResponse(
            self.request, 'bitrixapp/subscription.html',
            {'view': self,
             'object_list': self.get_allowed_tariffs().order_by('amount', 'id'),
             'current_tariff': self.integration.subscription.tariff,
             'check_result': check_result,
             'SubscriptionCheckResult': SubscriptionCheckResult})


class AuthMixinBase(LoginRequiredMixin, UserPassesTestMixin,
                    IntegrationSubscriptionMixin):
    """
    В отличие от предыдущего AuthMixin не опирается на self.setup(), что
    делает проверку более гибкой. За счёт наследования от 3 предков позволяет
    сначала выяснить, что пользователь залогинен, затем уточнить, имеет ли он
    доступ к функционалу, а затем проверить, доступен ли этот функционал в
    действующей подписке.
    """

    @property
    def integration(self) -> Optional[Integration]:
        return get_integration_from_request(self.request)

    @property
    def bitrix_user(self) -> Optional['BitrixUser']:
        return get_bitrix_user_form_request(self.request)

    @property
    def user_is_admin(self) -> bool:
        if not hasattr(self, '_user_is_admin'):
            self._user_is_admin = is_admin(self.request.user, self.integration)
        return self._user_is_admin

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

        user_is_admin = is_admin(self.request.user, self.integration)
        return user_is_admin

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)

        if self.request.user.is_authenticated:
            integration_id = self.request.session['integration_id']
            self.integration = get_object_or_404(
                Integration, id=integration_id)

            bitrix_user_model = get_syncronizer('user').model
            bitrix_user__bx_id = self.request.session['bitrix_user__bx_id']
            self.bitrix_user = get_object_or_404(
                bitrix_user_model, bx_id=bitrix_user__bx_id,
                integration=self.integration, user=self.request.user)

    def test_func(self):
        # FIXME узнать где используется и заменить на "только для администраторов"
        return True
