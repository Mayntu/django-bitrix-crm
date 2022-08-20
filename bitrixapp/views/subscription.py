from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.core.signing import dumps, loads, SignatureExpired, BadSignature
from django.db import transaction
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.timezone import localtime
from django.views.generic import ListView, FormView
from oauth_client.models import Integration
from rest_framework.response import Response
from rest_framework.views import APIView

import bitrixapp.services
from bitrixapp.forms import TariffSelectForm
from bitrixapp.models import Tariff, IntegrationSubscription
from bitrixapp.utils import report
from bitrixapp.views.mixins import AuthMixin


class SubscriptionMixin(AuthMixin):

    def test_func(self):
        return self.user_is_admin


class SubscriptionView(SubscriptionMixin, ListView):
    template_name = 'bitrixapp/subscription.html'
    model = Tariff
    ordering = 'id'
    kassa_method = 'api/v1/subscription/status/'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        subscription = self.integration.subscription
        ctx['subscription'] = subscription
        ctx['current_tariff'] = subscription.tariff
        ctx['last_payment_date_create'], ctx['last_payment_status'] = \
            self.get_last_payment_status(subscription)
        return ctx

    def get_last_payment_status(self, subscription):
        """
        Пытаемся получить данные по последнему платежу из кассы
        """
        if subscription.auto_renewal:  # FIXME почему только для автопродления?
            data = {
                'receiver_endpoint': settings.SUBSCRIPTION_RECEIVER_ENDPOINT,
                'payer_endpoint': self.integration.endpoint,
                'tariff_uuid': subscription.tariff.uuid,
                'tariff_name': subscription.tariff.name
            }
            response = bitrixapp.services.kassa_api_request(
                self.kassa_method, data)
            return response.get('date_create'), response.get('status')
        return None, None


class SubscriptionAddView(SubscriptionMixin, FormView):
    """
    Получаем ссылку на оплату из кассы и перенаправляем юзера
    или показываем ошибку.
    """
    template_name = 'bitrixapp/subscription-error.html'
    form_class = TariffSelectForm
    kassa_method = 'api/v1/subscription/create/'
    error_msg = 'Ошибка оплаты. Обратитесь к менеджеру.'

    def form_valid(self, form):
        tariff = form.cleaned_data['tariff']
        # токен для WebhookSubscriptionSuccess
        success_webhook_token = dumps({
            'integration_endpoint': str(self.integration.endpoint),
            'tariff_uuid': str(tariff.uuid),
        })
        data = {
            'receiver_endpoint': settings.SUBSCRIPTION_RECEIVER_ENDPOINT,
            'application_name': settings.APPLICATION_NAME,
            'payer_endpoint': self.integration.endpoint,
            'payer_name': self.bitrix_user.full_name,
            'payer_phone': self.bitrix_user.personal_phone or
                           self.bitrix_user.personal_mobile,
            'payer_email': self.bitrix_user.email,
            'tariff_name': tariff.name,
            'tariff_uuid': tariff.uuid,
            'tariff_validity': tariff.validity,
            'tariff_amount': tariff.amount,
            'success_webhook_base_url': self.integration.app_url,
            'success_webhook_token': success_webhook_token,
        }
        self.kassa_response = bitrixapp.services.kassa_api_request(
            self.kassa_method, data)
        if 'url' in self.kassa_response:
            return redirect(self.kassa_response['url'])

        # invalid - не опечатка, если редиректа не было, то показываем
        # страницу с ошибкой
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if hasattr(self, 'kassa_response') and 'error' in self.kassa_response:
            ctx['error'] = self.kassa_response['error']
        else:
            ctx['error'] = self.error_msg
        return ctx


class WebhookSubscriptionSuccess(APIView):
    """
    Обработка хука от Финансов+(bitrix_kassa)
    об успешном выполнении платежа.

    При продлении подписки в течение действия тарифа,
    увеличиваем subscription_end дату на кол-во месяцев validity
    Если подписка просрочена, то subscription_start дата - это текущая дата,
    а дата окочания рассчитывается как:
    текущая дата увеличенная на кол-во месяцев validity
    """
    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        token = request.POST.get('token', '')
        try:
            # перехват токена маловероятен, но на всякий случай дополнительно
            # ставлю таймаут в сутки от создания ссылки на платёж
            # TODO по идее надо бы ещё уникальность контролировать (на случай
            #  если касса повторит вебхук, хотя она не должна этого делать)
            data = loads(token, max_age=86400)
        except SignatureExpired:
            report('Подозрительная активность: пришел просроченный платёж',
                   level='warning', extra=loads(token))
            return Response({'status': 'ok'})
        except BadSignature:
            return Response({'status': 'ok'})

        with transaction.atomic():

            integration = Integration.objects \
                .get(endpoint=data['integration_endpoint'])
            isub = IntegrationSubscription.objects \
                .select_for_update() \
                .get(integration=integration)

            tariff = Tariff.objects.get(uuid=data['tariff_uuid'])
            validity = relativedelta(months=tariff.validity)

            now = timezone.now()

            sub_is_new = \
                not isub.subscription_start and not isub.subscription_end
            sub_is_expired = \
                localtime(isub.subscription_end).date() < localtime(now).date()
            if sub_is_new or sub_is_expired:
                isub.subscription_start = now
                isub.subscription_end = now

            isub.subscription_end += validity
            isub.tariff = tariff
            isub.auto_renewal = True
            isub.save()

            return Response({'status': 'ok'})
