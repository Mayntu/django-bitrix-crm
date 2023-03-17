import logging

from django.conf import settings
from django.contrib import messages
from django.core.signing import dumps, loads, BadSignature, SignatureExpired
from django.http import Http404
from django.shortcuts import redirect, get_object_or_404
from django.views import View
from django.views.generic import ListView, FormView
from oauth_client.models import Integration
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_tracking.mixins import LoggingMixin

import bitrixapp.services
from bitrixapp.choices import SubscriptionCheckResult
from bitrixapp.forms import TariffPayerForm
from bitrixapp.models import Tariff, IntegrationSubscription
from bitrixapp.services import apply_tariff
from bitrixapp.views import AuthMixinBase

logger = logging.getLogger(__name__)


class SubscriptionView(AuthMixinBase, ListView):
    template_name = 'bitrixapp/subscription.html'
    model = Tariff
    ordering = ['amount', 'id']
    kassa_method = 'api/v2/subscription/status/'

    def dispatch(self, request, *args, **kwargs):
        self.q = request.GET.get('q')
        if self.q:
            try:
                self.q = loads(self.q)
            except BadSignature:
                raise Http404()
        return super().dispatch(request, *args, **kwargs)

    def test_func(self):
        return self.bitrix_user is not None

    def get_queryset(self):
        qs = super().get_queryset().filter(is_hidden=False)
        if self.q and ('allowed_tariffs' in self.q):
            qs = qs.filter(id__in=self.q['allowed_tariffs'])
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        subscription = self.integration.subscription
        ctx['subscription'] = subscription
        ctx['last_payment_date_create'], ctx['last_payment_status'] = \
            self.get_last_payment_status(subscription)

        bu = self.bitrix_user
        initial = {
            'payer_name': bu.full_name,
            'payer_phone': bu.personal_phone or bu.personal_mobile,
            'payer_email': bu.email,
        }
        ctx['payer_form'] = TariffPayerForm(initial=initial)

        if self.q and ('check_result' in self.q):
            check_result = SubscriptionCheckResult(self.q['check_result'])
            ctx['check_result'] = check_result

        ctx['SubscriptionCheckResult'] = SubscriptionCheckResult

        return ctx

    def get_last_payment_status(self, subscription):
        """
        Пытаемся получить данные по последнему платежу из кассы. Запрос делаем
        только в случае автопродления на платный тариф, потому что в иных
        случаях, как правило, платежей быть не должно
        """
        s = subscription
        if s.auto_renewal and s.auto_renewal_tariff.amount:
            data = {
                'receiver_endpoint': settings.SUBSCRIPTION_RECEIVER_ENDPOINT,
                'application_uuid': settings.APPLICATION_UUID,
                'payer_endpoint': self.integration.endpoint,
            }
            r = bitrixapp.services.kassa_api_request(self.kassa_method, data)
            return r.get('date_create'), r.get('status')
        return None, None


class SubscriptionAddView(AuthMixinBase, FormView):
    """
    Получаем ссылку на оплату из кассы и перенаправляем юзера
    или показываем ошибку.
    """
    template_name = 'bitrixapp/subscription-error.html'
    form_class = TariffPayerForm
    kassa_method = 'api/v2/subscription/create/'
    error_msg = 'Ошибка оплаты. Обратитесь к менеджеру.'

    def dispatch(self, request, *args, **kwargs):
        self.tariff = get_object_or_404(
            Tariff, uuid=self.kwargs['tariff_uuid'])
        return super().dispatch(request, *args, **kwargs)

    def test_func(self):
        return self.user_is_admin

    def post(self, request, *args, **kwargs):
        if not self.tariff.amount:
            apply_tariff(self.integration, self.tariff)
            messages.success(request, 'Тариф активирован')
            return redirect('bitrixapp:subscription')
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        data = {
            'receiver_endpoint': settings.SUBSCRIPTION_RECEIVER_ENDPOINT,
            'receiver_deal_category': settings.SUBSCRIPTION_RECEIVER_DEAL_CATEGORY,
            'application_name': settings.APPLICATION_NAME,
            'application_uuid': settings.APPLICATION_UUID,
            'payer_endpoint': self.integration.endpoint,
            'payer_name': form.cleaned_data['payer_name'],
            'payer_phone': form.cleaned_data['payer_phone'],
            'payer_email': form.cleaned_data['payer_email'],
            'tariff_name': self.tariff.name,
            'tariff_uuid': self.tariff.uuid,
            'tariff_validity': self.tariff.validity,
            'tariff_amount': self.tariff.amount,
            # см. WebhookSubscriptionSuccessView
            'success_webhook_base_url': self.integration.app_url,
            'success_webhook_token': dumps({
                'application_uuid': str(settings.APPLICATION_UUID),
                'payer_endpoint': str(self.integration.endpoint),
                'tariff_uuid': str(self.tariff.uuid),
            }),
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


class SubscriptionDisableView(AuthMixinBase, View):
    model = IntegrationSubscription

    def test_func(self):
        return self.user_is_admin

    def post(self, request, *args, **kwargs):
        isub = IntegrationSubscription.objects \
            .select_for_update() \
            .get(integration=self.integration)
        isub.auto_renewal = False
        isub.save(update_fields=['auto_renewal'])
        messages.success(request, 'Автоматическое продление успешно отключено')
        return redirect('bitrixapp:subscription')


class WebhookSubscriptionSuccessView(LoggingMixin, APIView):
    """
    Обработка хука от Финансов+ (bitrix_kassa) об успешном выполнении платежа.
    Данные для отправки задаём сами в виде success_webhook_token, чтобы не
    сильно запариваться с верификацией (токен должен представлять собой
    словарь и быть подписан стандартными джановскими средствами).
    """
    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        token = request.POST.get('token', '')
        try:
            # на всякий случай не принимаем токены старше недели (возможно
            # таймаут стоит радикально понизить, зависит от скорости
            # синхронизации транзакций в кассе)
            # TODO по идее надо бы ещё уникальность контролировать (на случай
            #  если касса повторит вебхук, хотя она не должна этого делать)
            data = loads(token, max_age=60 * 60 * 24 * 7)
        except SignatureExpired:
            logger.error('Токен подписки просрочен', extra={'token': token})
            return Response({'status': 'ok'})
        except BadSignature:
            logger.error('Токен подписки не распознан', extra={'token': token})
            return Response({'status': 'ok'})

        if str(data['application_uuid']) != str(settings.APPLICATION_UUID):
            logger.error('Токен подписки относится к другому приложению',
                         extra={'data': data})
            return Response({'status': 'ok'})

        integration = Integration.objects.get(endpoint=data['payer_endpoint'])
        tariff = Tariff.objects.get(uuid=data['tariff_uuid'])

        apply_tariff(integration, tariff, auto_renewal=True)

        return Response({'status': 'ok'})
