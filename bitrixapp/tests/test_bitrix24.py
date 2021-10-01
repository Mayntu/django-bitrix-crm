from unittest.mock import patch, call

from django.test import TransactionTestCase, override_settings

from bitrixapp.bitrix24 import Bitrix24
from bitrixapp.config import BitrixappConfig
from bitrixapp.models import Logging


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

    @override_settings(BITRIXAPP_CONFIG=BitrixappConfig())
    @patch('pybitrix24.bitrix24.Bitrix24.call')
    def test_logging(self, call_mock):
        api = Bitrix24(hostname='hostname', client_id='client_id',
                       client_secret='client_secret')

        # попытка и проверка логирования ==================================

        call_mock.side_effect = [{
            'time': {
                    'start': 1633521218.500045,
                    'finish': 1633521218.524206,
                    'duration': 0.02416086196899414,
                    'date_start': '2021-10-06T14:53:38+03:00',
                    'processing': 0.0075380802154541016,
                    'date_finish': '2021-10-06T14:53:38+03:00'
            },
            'total': 1,
            'result': [{
                'ID': '1',
                'NAME': 'Andrey',
                'EMAIL': 'andrey@gmail.com',
                'ACTIVE': 'true',
                'UF_XING': 'null',
                'UF_SKYPE': 'null',
                'IS_ONLINE': 'Y',
                'LAST_NAME': 'Lastovich',
                'UF_SKILLS': 'null',
                'USER_TYPE': 'employee',
                'LAST_LOGIN': '2021-10-06T03:00:00+03:00',
                'UF_TWITTER': 'null',
                'WORK_PHONE': 'null',
                'SECOND_NAME': 'null',
                'UF_DISTRICT': 'null',
                'UF_FACEBOOK': 'null',
                'UF_LINKEDIN': 'null',
                'PERSONAL_FAX': 'null',
                'PERSONAL_ICQ': 'null',
                'PERSONAL_WWW': 'null',
                'PERSONAL_ZIP': 'null',
                'UF_INTERESTS': 'null',
                'UF_WEB_SITES': 'null',
                'WORK_COMPANY': 'null',
                'DATE_REGISTER': '2021-09-12T03:00:00+03:00',
                'PERSONAL_CITY': 'null',
                'UF_DEPARTMENT': [1],
                'WORK_POSITION': 'null',
                'PERSONAL_PAGER': 'null',
                'PERSONAL_PHONE': 'null',
                'PERSONAL_PHOTO': 'null',
                'PERSONAL_STATE': 'null',
                'UF_PHONE_INNER': 'null',
                'PERSONAL_GENDER': '',
                'PERSONAL_MOBILE': 'null',
                'PERSONAL_STREET': 'null',
                'PERSONAL_COUNTRY': 'null',
                'TIME_ZONE_OFFSET': '3600',
                'PERSONAL_BIRTHDAY': '',
                'PERSONAL_PROFESSION': 'null'
            }]
        }]
        response = api.call(method='user.get', params={'start': 0,
                                                       'ADMIN_MODE': '1'})
        call_mock.assert_has_calls([
            call(method='user.get', params={'start': 0, 'ADMIN_MODE': '1'}),
        ])
        self.assertEqual(
            {'start': 0, 'ADMIN_MODE': '1'},
            Logging.objects.get().params)
        self.assertEqual('user.get', Logging.objects.get().method)
        self.assertEqual(response, Logging.objects.get().response)
        call_mock.reset_mock(return_value=True, side_effect=True)

        # попытка и возврат ошибки ========================================

        call_mock.side_effect = [
            {'error': 'some_explanation'},
        ]
        response = api.call(method='user.current', params={})
        call_mock.assert_has_calls([
            call(method='user.current', params={}),
        ])
        self.assertIn(Logging.objects.last().error, response['error'])
        call_mock.reset_mock(return_value=True, side_effect=True)
