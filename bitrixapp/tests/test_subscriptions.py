from datetime import timedelta
from unittest import mock

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.signing import dumps
from django.http import HttpResponse
from django.test import RequestFactory
from django.test.testcases import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import localtime
from django.views import View
from oauth_client.models import Integration

from bitrixapp.choices import SubscriptionCheckResult
from bitrixapp.models import BitrixUser, Tariff
from bitrixapp.services import ensure_subscription, ensure_basic_tariff
from bitrixapp.tasks import renew_all_integrations_subscription_task
from bitrixapp.views.mixins import AuthMixinBase
from bitrixapp.views.subscription import SubscriptionAddView

User = get_user_model()


class TestSubscriptionsBitrixapp(TestCase):

    def setUp(self) -> None:
        super().setUp()

        # интеграция для портала, на котором стоит приложение
        # (необязательно сама касса)
        self.integration = Integration.objects.create(endpoint='test')
        # базовый тариф создаётся автоматически в миграциях и при установке
        self.basic_tariff = ensure_basic_tariff()
        # пустая подписка создаётся автоматически при установке
        self.subscription = ensure_subscription(self.integration)

        self.bitrix_user = BitrixUser.objects.create(
            integration=self.integration, is_admin=True)

        self.tariff1 = Tariff.objects.create(name='tariff1', amount=100)
        self.tariff2 = Tariff.objects.create(name='tariff2', amount=200)

        self.admin = User.objects.create_superuser(username='admin')
        self.client.force_login(self.admin)

    @mock.patch('bitrixapp.services.kassa_api_request')
    def test_subscription_list(self, mock_kassa_api_request):
        mock_kassa_api_request.side_effect = [
            {
                'date_create': None,
                'status': None
            },
            {
                'date_create': timezone.now().isoformat(),
                'status': 'Оплата произведена'
            },
        ]

        with override_settings(
            GET_INTEGRATION_FROM_REQUEST='bitrixapp.auth_utils._get_integration_from_settings',
            GET_BITRIX_USER_FROM_REQUEST='bitrixapp.auth_utils._get_bitrix_user_from_settings',
            INTEGRATION_ID=self.integration.id,
            BITRIX_USER_ID=self.bitrix_user.id,
        ):
            self.basic_tariff.amount = 1
            self.basic_tariff.save()

            url = reverse('bitrixapp:subscription')

            # подписка неактивна
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertQuerysetEqual(
                response.context['object_list'],
                [self.basic_tariff, self.tariff1, self.tariff2])
            mock_kassa_api_request.assert_not_called()

            # подписка активна
            self.subscription.basic_tariff = self.tariff1
            yesterday = timezone.now() - timedelta(days=1)
            tomorrow = timezone.now() - timedelta(days=1)
            self.subscription.subscription_start = yesterday
            self.subscription.subscription_end = tomorrow
            self.subscription.save()
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertQuerysetEqual(
                response.context['object_list'],
                [self.basic_tariff, self.tariff1, self.tariff2])
            mock_kassa_api_request.assert_not_called()

            # подписка активна + автопродление + платежи не найдены
            self.subscription.auto_renewal = True
            self.subscription.save()
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertQuerysetEqual(
                response.context['object_list'],
                [self.basic_tariff, self.tariff1, self.tariff2])
            mock_kassa_api_request.assert_called()
            mock_kassa_api_request.reset_mock()

            # подписка активна + автопродление + платежи найдены
            self.subscription.auto_renewal = True
            self.subscription.save()
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertQuerysetEqual(
                response.context['object_list'],
                [self.basic_tariff, self.tariff1, self.tariff2])
            mock_kassa_api_request.assert_called()
            mock_kassa_api_request.reset_mock()

    @mock.patch('bitrixapp.services.kassa_api_request')
    def test_subscription_add(self, mock_kassa_api_request):
        mock_kassa_api_request.side_effect = [
            {'error': 'error'},
            {'url': 'http://test'},
        ]

        with override_settings(
            GET_INTEGRATION_FROM_REQUEST='bitrixapp.auth_utils._get_integration_from_settings',
            GET_BITRIX_USER_FROM_REQUEST='bitrixapp.auth_utils._get_bitrix_user_from_settings',
            INTEGRATION_ID=self.integration.id,
            BITRIX_USER_ID=self.bitrix_user.id,
        ):

            url = reverse('bitrixapp:subscription-add',
                          kwargs={'tariff_uuid': str(self.tariff1.uuid)})

            # вьюха обрабатывает только post
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['error'],
                             SubscriptionAddView.error_msg)

            # платёжная форма не заполнена
            response = self.client.post(
                url, data={'tariff': self.tariff1.id}, follow=False)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['error'],
                             'Ошибка оплаты. Обратитесь к менеджеру.')

            # плохой ответ кассы
            data = {'tariff': self.tariff1.id,
                    'payer_name': 'payer_name',
                    'payer_phone': 'payer_phone',
                    'payer_email': 'payer@ema.il',}
            response = self.client.post(
                url, data=data, follow=False)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['error'], 'error')

            # хороший ответ кассы
            data = {'tariff': self.tariff1.id,
                    'payer_name': 'payer_name',
                    'payer_phone': 'payer_phone',
                    'payer_email': 'payer@ema.il',}
            response = self.client.post(url, data=data, follow=False)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.url, 'http://test')

    @mock.patch('bitrixapp.services.kassa_api_request')
    def test_renew_all_integrations_subscription(self, mock_kassa_api_request):
        mock_kassa_api_request.side_effect = [
            {
            },
        ]

        now = timezone.now()

        integration_renew = Integration.objects.create(
            endpoint='integration_renew',
            install_start=now - timedelta(days=1, minutes=1),
            install_finish=now - timedelta(days=1))

        subscription_renew = ensure_subscription(
            integration_renew, self.tariff1)
        subscription_renew.subscription_end = now
        subscription_renew.auto_renewal = True
        subscription_renew.save()

        integration_trial = Integration.objects.create(
            endpoint='integration_trial',
            install_start=now - timedelta(days=1, minutes=1),
            install_finish=now - timedelta(days=1))
        subscription_trial = ensure_subscription(
            integration_trial, self.tariff2)
        subscription_trial.subscription_end = now
        subscription_trial.is_trial = True
        subscription_trial.save()

        renew_all_integrations_subscription_task()

        # запрос на обновление ушел, ничего не изменилось, ждём вебхука
        subscription_renew.refresh_from_db()
        self.assertEqual(subscription_renew.tariff, self.tariff1)
        self.assertEqual(subscription_renew.auto_renewal, True)
        self.assertEqual(subscription_renew.subscription_end, now)

        # тариф сменился на базовый, триал сбросился
        subscription_trial.refresh_from_db()
        self.assertEqual(subscription_trial.tariff, self.basic_tariff)
        self.assertEqual(subscription_trial.is_trial, False)
        # almost потому что дата сбрасывается при изменении тарифа
        self.assertAlmostEqual(
            subscription_trial.subscription_end,
            now + relativedelta(months=self.basic_tariff.validity),
            delta=timedelta(seconds=1))

    def test_webhook_subscription_success(self):
        now = timezone.now()
        url = reverse('bitrixapp:webhook-subscription-success')

        isub = self.integration.subscription
        isub.subscription_start = now
        isub.subscription_end = now
        isub.save()

        isub.refresh_from_db()
        self.assertEqual(isub.tariff, self.basic_tariff)
        self.assertEqual(isub.auto_renewal, False)

        data = {
            'token': dumps({
                'application_uuid': str(settings.APPLICATION_UUID),
                'payer_endpoint': str(self.integration.endpoint),
                'tariff_uuid': str(self.tariff1.uuid),
            }),
        }
        response = self.client.post(url, data=data)
        self.assertEqual(response.status_code, 200)

        isub.refresh_from_db()
        self.assertEqual(isub.tariff, self.tariff1)
        self.assertEqual(isub.auto_renewal, True)
        self.assertEqual(
            localtime(isub.subscription_start).date(),
            localtime(now).date()
        )
        self.assertEqual(
            localtime(isub.subscription_end).date(),
            localtime(now + relativedelta(months=self.tariff1.validity)).date()
        )

    def test_integration_subscription_mixin(self):

        class ExampleView1(AuthMixinBase, View):

            def get(self, request, *args, **kwargs):
                return HttpResponse('ok1')

        class ExampleView2(AuthMixinBase, View):
            tariff_scope = 'func'

            def get(self, request, *args, **kwargs):
                return HttpResponse('ok2')

        with override_settings(
                GET_INTEGRATION_FROM_REQUEST='bitrixapp.auth_utils._get_integration_from_settings',
                GET_BITRIX_USER_FROM_REQUEST='bitrixapp.auth_utils._get_bitrix_user_from_settings',
                INTEGRATION_ID=self.integration.id,
                BITRIX_USER_ID=self.bitrix_user.id,
        ):
            factory = RequestFactory()

            # открытая вьюха ==================================================

            request = factory.get('/test')
            request.user = self.admin
            response = ExampleView1.as_view()(request)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, b'ok1')

            # закрытая вьюха с истёкшей подпиской =============================

            self.subscription.subscription_end = timezone.now() - timedelta(days=1)
            self.subscription.save()
            self.assertFalse(self.subscription.is_active)

            request = factory.get('/test')
            request.user = self.admin
            response = ExampleView2.as_view()(request)
            self.assertEqual(response.status_code, 302)
            redirected = self.client.get(response.url)
            self.assertEqual(redirected.context_data['check_result'],
                             SubscriptionCheckResult.EXPIRED)
            self.assertQuerysetEqual(redirected.context_data['object_list'], [])

            # закрытая вьюха с активной подпиской и недостаточным тарифом =====

            self.subscription.subscription_end = timezone.now() + timedelta(days=1)
            self.subscription.save()
            self.assertTrue(self.subscription.is_active)

            request = factory.get('/test')
            request.user = self.admin
            response = ExampleView2.as_view()(request)
            self.assertEqual(response.status_code, 302)
            redirected = self.client.get(response.url)
            self.assertEqual(redirected.context_data['check_result'],
                             SubscriptionCheckResult.UNAVAILABLE)
            self.assertQuerysetEqual(redirected.context_data['object_list'], [])

            # закрытая вьюха с активной подпиской и достаточным тарифом =======

            self.basic_tariff.scopes['func'] = True
            self.basic_tariff.save()

            request = factory.get('/test')
            request.user = self.admin
            response = ExampleView2.as_view()(request)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, b'ok2')
