from unittest.mock import patch, call

from django.test import TransactionTestCase, override_settings

from bitrixapp.bitrix24 import Bitrix24
from bitrixapp.config import BitrixappConfig


class Bitrix24Test(TransactionTestCase):

    @override_settings(BITRIXAPP_CONFIG=BitrixappConfig())
    @patch('pybitrix24.bitrix24.Bitrix24.call')
    def test_query_limit_exceeded(self, call_mock):
        api = Bitrix24(hostname='hostname', client_id='client_id',
                       client_secret='client_secret')

        # нормальное поведение ================================================

        call_mock.side_effect = [
            {},
        ]
        response = api.call(method='text', params={})
        call_mock.assert_has_calls([
            call(method='text', params={}),
        ])
        self.assertEqual(response, {})
        call_mock.reset_mock(return_value=True, side_effect=True)

        # одна повторная попытка и снова нормально ============================

        call_mock.side_effect = [
            {'error': 'query_limit_exceeded'},
            {},
        ]
        response = api.call(method='text', params={})
        call_mock.assert_has_calls([
            call(method='text', params={}),
            call(method='text', params={}),
        ])
        self.assertEqual(response, {})
        call_mock.reset_mock(return_value=True, side_effect=True)

        # пять безуспешных попыток и возврат ошибки ===========================

        call_mock.side_effect = [
            {'error': 'query_limit_exceeded'},
            {'error': 'query_limit_exceeded'},
            {'error': 'query_limit_exceeded'},
            {'error': 'query_limit_exceeded'},
            {'error': 'query_limit_exceeded'},
        ]
        response = api.call(method='text', params={})
        call_mock.assert_has_calls([
            call(method='text', params={}),
            call(method='text', params={}),
            call(method='text', params={}),
            call(method='text', params={}),
            call(method='text', params={}),
        ])
        self.assertEqual(response, {'error': 'query_limit_exceeded'})
        call_mock.reset_mock(return_value=True, side_effect=True)
