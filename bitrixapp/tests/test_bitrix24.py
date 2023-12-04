import os
from unittest.mock import patch, call

from django.test import TransactionTestCase, override_settings

from bitrixapp.bitrix24 import Bitrix24
from bitrixapp.config import BitrixappConfig
from bitrixapp.models import Logging
from oauth_client.models import Integration


class Bitrix24Test(TransactionTestCase):

    @override_settings(BITRIXAPP_CONFIG=BitrixappConfig(),
                       B24_RETRY_BASE_DELAY=0.01,
                       B24_RETRY_COUNT=4,
                       B24_RETRY_ADD_DELAY=0.01)
    @patch('pybitrix24.bitrix24.Bitrix24._call')
    def test_query_limit_exceeded(self, call_mock):
        api = Bitrix24(hostname='hostname', client_id='client_id',
                       client_secret='client_secret')
        integration, _ = Integration.objects.get_or_create(
            endpoint='b24-test.bitrix24.ru')
        api.integration = integration

        # нормальное поведение ================================================

        call_mock.side_effect = [
            {'result': []},
        ]
        response = api.call(method='test', params={})
        call_mock.assert_has_calls([
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
        ])
        self.assertEqual(response, {'result': []})
        call_mock.reset_mock(return_value=True, side_effect=True)

        # одна повторная попытка и снова нормально ============================

        call_mock.side_effect = [
            {'error': 'QUERY_LIMIT_EXCEEDED'},
            {'result': []},
        ]
        response = api.call(method='test', params={})
        call_mock.assert_has_calls([
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
        ])
        self.assertEqual(response, {'result': []})
        call_mock.reset_mock(return_value=True, side_effect=True)

        # пять безуспешных попыток и возврат ошибки ===========================

        call_mock.side_effect = [
            {'error': 'QUERY_LIMIT_EXCEEDED'},
            {'error': 'QUERY_LIMIT_EXCEEDED'},
            {'error': 'QUERY_LIMIT_EXCEEDED'},
            {'error': 'QUERY_LIMIT_EXCEEDED'},
            {'error': 'QUERY_LIMIT_EXCEEDED'},
        ]
        response = api.call(method='test', params={})
        call_mock.assert_has_calls([
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
            call('https://hostname/rest/', 'test', {'auth': None}, {}, None),
        ])
        self.assertEqual(response, {'error': 'QUERY_LIMIT_EXCEEDED'})
        call_mock.reset_mock(return_value=True, side_effect=True)

    @override_settings(BITRIXAPP_CONFIG=BitrixappConfig())
    @patch('pybitrix24.bitrix24.Bitrix24.call')
    @patch.dict(os.environ, {'USE_DB_LOGS_FOR_PYBITRIX': 'True'})
    def test_logging(self, call_mock):
        api = Bitrix24(hostname='hostname', client_id='client_id',
                       client_secret='client_secret')
        integration, _ = Integration.objects.get_or_create(
            endpoint='b24-test.bitrix24.ru')
        api.integration = integration

        # проверка логирования без параметров =================================

        call_mock.side_effect = [{
            'time': {
                'start': 1633521214.771212,
                'finish': 1633521214.797364,
                'duration': 0.02615189552307129,
                'date_start': '2021-10-06T14:53:34+03:00',
                'processing': 0.0045928955078125,
                'date_finish': '2021-10-06T14:53:34+03:00'
                },
            'result': [{
                'title': 'Биллинг',
                'handler': 'https://f701-51-15-84-232.ngrok.io/bitrix_spent_time/1/',
                'langAll': {
                    'ru': {
                        'TITLE': 'Биллинг',
                        'GROUP_NAME': '',
                        'DESCRIPTION': ''
                    }},
                'placement': 'CRM_DEAL_DETAIL_TAB',
                'description': ''
            }, {
                'title': 'Биллинг',
                'handler': 'https://f701-51-15-84-232.ngrok.io/bitrix_spent_time/1/',
                'langAll': {
                    'ru': {
                        'TITLE': 'Биллинг',
                        'GROUP_NAME': '',
                        'DESCRIPTION': ''
                    }},
                'placement': 'CRM_CONTACT_DETAIL_TAB',
                'description': ''
            }, {
                'title': 'Биллинг',
                'handler': 'https://f701-51-15-84-232.ngrok.io/bitrix_spent_time/1/',
                'langAll': {
                    'ru': {
                        'TITLE': 'Биллинг',
                        'GROUP_NAME': '',
                        'DESCRIPTION': ''
                    }},
                'placement': 'CRM_COMPANY_DETAIL_TAB',
                'description': ''}]
        }, {
            'time': {
                'start': 1633521204.185635,
                'finish': 1633521204.210715,
                'duration': 0.025079965591430664,
                'date_start': '2021-10-06T14:53:24+03:00',
                'processing': 0.0038270950317382812,
                'date_finish': '2021-10-06T14:53:24+03:00'
                },
            'total': 1,
            'result': [{
                'ID': '201',
                'SORT': '100',
                'XML_ID': 'UF_CRM_TIMESHEET_CONTRACT',
                'MULTIPLE': 'N',
                'SETTINGS': {
                    'ROWS': 1,
                    'SIZE': 20,
                    'REGEXP': '',
                    'MAX_LENGTH': 0,
                    'MIN_LENGTH': 0,
                    'DEFAULT_VALUE': ''},
                'ENTITY_ID':
                'CRM_CONTACT',
                'MANDATORY': 'N',
                'FIELD_NAME': 'UF_CRM_TIMESHEET_CONTRACT',
                'SHOW_FILTER': 'N',
                'EDIT_IN_LIST': 'Y',
                'SHOW_IN_LIST': 'Y',
                'USER_TYPE_ID': 'string',
                'IS_SEARCHABLE': 'N'}]
        }]
        response = api.call(method='placement.get')
        call_mock.assert_has_calls([
            call('placement.get', None, None),
        ])
        last_logging = Logging.objects.last()
        self.assertEqual(None, last_logging.params)
        self.assertEqual('placement.get', last_logging.method)
        self.assertEqual(response, last_logging.response)

        response = api.call(method='crm.contact.userfield.list')
        call_mock.assert_has_calls([
            call('crm.contact.userfield.list', None, None),
        ])
        last_logging = Logging.objects.last()
        self.assertEqual(None, last_logging.params)
        self.assertEqual('crm.contact.userfield.list', last_logging.method)
        self.assertEqual(response, last_logging.response)

        call_mock.reset_mock(return_value=True, side_effect=True)

        # проверка логирования с параметрами ==================================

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
                'IS_ONLINE': 'Y',
                'LAST_NAME': 'Lastovich',
                'USER_TYPE': 'employee',
                'LAST_LOGIN': '2021-10-06T03:00:00+03:00',
                'WORK_PHONE': 'null',
                'SECOND_NAME': 'null',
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
                'PERSONAL_GENDER': '',
                'PERSONAL_MOBILE': 'null',
                'PERSONAL_STREET': 'null',
                'PERSONAL_COUNTRY': 'null',
                'TIME_ZONE_OFFSET': '3600',
                'PERSONAL_BIRTHDAY': '',
                'PERSONAL_PROFESSION': 'null'}]
        }]
        response = api.call(method='user.get', params={'start': 0,
                                                       'ADMIN_MODE': '1'})
        call_mock.assert_has_calls([
            call('user.get', {'start': 0, 'ADMIN_MODE': '1'}, None),
        ])
        last_logging = Logging.objects.last()
        self.assertEqual(
            {'start': 0, 'ADMIN_MODE': '1'},
            last_logging.params)
        self.assertEqual('user.get', last_logging.method)
        self.assertEqual(response, last_logging.response)
        call_mock.reset_mock(return_value=True, side_effect=True)

        # попытка и возврат ошибки ============================================

        call_mock.side_effect = [{
            'error': 'some_explanation'}]
        response = api.call(method='user.current', params={})
        call_mock.assert_has_calls([
            call('user.current', {}, None),
        ])
        last_logging = Logging.objects.last()
        self.assertEqual(response['error'], last_logging.response['error'])
        call_mock.reset_mock(return_value=True, side_effect=True)
