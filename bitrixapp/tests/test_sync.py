from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from oauth_client.models import Integration, Provider, UserToken
from rest_framework import serializers

from bitrixapp.sync.base import get_syncronizer
from bitrixapp.sync.fields import BooleanField
from bitrixapp.tests.mixins import CeleryAlwaysEagerMixin

User = get_user_model()


class BitrixappSyncTestCase(CeleryAlwaysEagerMixin, TransactionTestCase):

    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_user(username='admin')
        self.integration = Integration.objects.create(admin=self.admin)
        self.provider = Provider.objects.create()
        self.user_token = UserToken.objects.create(
            integration=self.integration, user=self.admin,
            provider=self.provider)

    def test_sync_boolean(self):
        class S(serializers.Serializer):
            field = BooleanField()

        test_data = [
            [{'field': '1'}, True],
            [{'field': ''}, False],
        ]
        for data, expected in test_data:
            with self.subTest(data=data, expected=expected):
                s = S(data=data)
                self.assertTrue(s.is_valid())
                self.assertEqual(s.validated_data['field'], expected)

    def test_sync_contact(self):
        syncronizer = get_syncronizer(entity='crm.contact')

        integration, _ = Integration.objects.get_or_create(endpoint='test')

        raw_data = {
            'ID': '1',
            'LAST_NAME': 'Василий Алибабаевич',
            'NAME': 'Пупкин',
            'PHONE': [{
                'ID': '1',
                'TYPE_ID': 'PHONE',
                'VALUE': '89111111111',
                'VALUE_TYPE': 'WORK'
            }]
        }
        instance, created = syncronizer.from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.name, raw_data['NAME'])
        self.assertEqual(instance.last_name, raw_data['LAST_NAME'])
        self.assertEqual(instance.phone, raw_data['PHONE'][0]['VALUE'])

        raw_data = {
            'ID': '2',
            'LAST_NAME': None,
            'NAME': None,
        }
        instance, created = syncronizer.from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.name, '')
        self.assertEqual(instance.last_name, '')

        raw_data = {
            'ID': '3',
            'LAST_NAME': '',
            'NAME': '',
        }
        instance, created = syncronizer.from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.name, raw_data['NAME'])
        self.assertEqual(instance.last_name, raw_data['LAST_NAME'])

    @mock.patch('bitrixapp.bitrix24.Bitrix24.call')
    def test_sync_deal(self, call_mock):
        call_mock.side_effect = [
            {'result': {'ID': 1, 'NAME': 'test', 'IS_LOCKED': 'Y'}},
            {'result': {'ID': 1, 'TITLE': 'test'}},
        ]

        syncronizer = get_syncronizer(entity='crm.deal')

        raw_data = {
            'ID': '1',
            'TITLE': 'тест',
            'ASSIGNED_BY_ID': '1',
            'BEGINDATE': '',
            'CLOSEDATE': '',
            'CLOSED': 'N',
            'CATEGORY_ID': '1',
            'COMPANY_ID': '1',
        }
        instance, created = syncronizer.from_raw_data(
            integration=self.integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.title, raw_data['TITLE'])
        self.assertEqual(
            instance.assigned_by_id, int(raw_data['ASSIGNED_BY_ID']))
        self.assertEqual(
            instance.category.bx_id, int(raw_data['CATEGORY_ID']))
        self.assertEqual(
            instance.company.bx_id, int(raw_data['COMPANY_ID']))
