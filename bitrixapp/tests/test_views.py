from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, Client, override_settings
from django.urls import reverse
from oauth_client.models import Provider, Integration

from bitrixapp.config import BitrixappConfig, SyncMapping, SyncConfig
from bitrixapp.tests.mixins import CeleryAlwaysEagerMixin

User = get_user_model()


class ViewsTest(CeleryAlwaysEagerMixin, TransactionTestCase):
    maxDiff = None

    # TODO больше сущностей
    @override_settings(
        BITRIXAPP_CONFIG=BitrixappConfig(
            sync=SyncMapping(
                user=SyncConfig(
                    synchronizer='bitrixapp.sync.bitrix_user.SyncBitrixUser',
                    order=-1),
            ),
        ),
    )
    @mock.patch('bitrixapp.views.BaseEntrypointView.get_success_url')
    @mock.patch('bitrixapp.bitrix24.Bitrix24.call')
    def test_bitrix_views(self, call_mock, success_url_mock):
        success_url_mock.return_value = reverse('bitrixapp:provider-list')

        provider = Provider.objects.create(
            name='bx24', preset='bx24', client_id='client_id',
            client_secret='client_secret')
        http_bitrix = Client()

        url = reverse('bitrixapp:bitrix_install',
                      kwargs={'provider_id': provider.id})
        url += '?DOMAIN=b24-test.bitrix24.ru&PROTOCOL=1&LANG=ru&APP_SID=test'
        data = {
            'AUTH_ID': 'test',
            'AUTH_EXPIRES': 3600,
            'REFRESH_ID': 'test',
            'member_id': '6f61b5484aff6f8aa3fef768153d0226',
            'status': 'L',
            'PLACEMENT': 'DEFAULT',
        }
        call_mock.side_effect = [
            {'result': {'ID': 1}},  # user.current
            {'result': [{'ID': 1, 'NAME': 'Тестовый'}]},  # sync user in view
            {'result': {}},  # placement list
            {'result': {}},  # webhook list
            {'result': [{'ID': 1, 'NAME': 'Тестовый'}]},  # sync user in setup
            {'result': []},  # sync user in setup
        ]
        response = http_bitrix.post(url, data=data)
        self.assertEqual(response.status_code, 200)

        integration = Integration.objects.get(endpoint='b24-test.bitrix24.ru')
        self.assertTrue(integration.is_installed)
        self.assertEqual(integration.app_url, 'http://testserver')

        url = reverse('bitrixapp:bitrix_entrypoint',
                      kwargs={'provider_id': provider.id})
        url += '?DOMAIN=b24-test.bitrix24.ru&PROTOCOL=1&LANG=ru&APP_SID=test'
        data = {
            'AUTH_ID': 'test',
            'AUTH_EXPIRES': 3600,
            'REFRESH_ID': 'test',
            'member_id': '6f61b5484aff6f8aa3fef768153d0226',
            'status': 'L',
            'PLACEMENT': 'DEFAULT',
            'PLACEMENT_OPTIONS': '{"install_finished": "Y"}',
        }
        call_mock.side_effect = [
            {'result': {'ID': 1}},  # user.current
            {'result': [{'ID': 1, 'NAME': 'Тестовый'}]},  # sync user in view
        ]
        response = http_bitrix.post(url, data=data)
        self.assertEqual(response.status_code, 302)
        success_url = reverse('bitrixapp:provider-list')
        self.assertEqual(response['Location'], success_url)
