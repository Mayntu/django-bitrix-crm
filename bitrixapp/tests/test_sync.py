from django.test import TransactionTestCase
from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.sync.base import get_syncronizer
from bitrixapp.sync.deal import SyncDeal
from bitrixapp.sync.fields import BooleanField
from bitrixapp.tests.mixins import CeleryAlwaysEagerMixin


class BitrixappSyncTestCase(CeleryAlwaysEagerMixin, TransactionTestCase):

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

    def test_sync_deal(self):
        SyncDeal._attach_contacts = SyncDeal.attach_contacts
        SyncDeal.attach_contacts = lambda *args, **kwargs: None

        syncronizer = get_syncronizer(entity='crm.deal')

        integration, _ = Integration.objects.get_or_create(endpoint='test')

        raw_data = {
            'ID': '1',
            'TITLE': 'тест',
            'ASSIGNED_BY_ID': '1',
            'BEGINDATE': '',
            'CLOSEDATE': '',
            'CLOSED': 'N',
            'COMPANY_ID': None,
        }
        instance, created = syncronizer.from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.title, raw_data['TITLE'])
        self.assertEqual(instance.assigned_by_id,
                         int(raw_data['ASSIGNED_BY_ID']))
        self.assertEqual(instance.company_id, raw_data['COMPANY_ID'])

        SyncDeal.attach_contacts = SyncDeal._attach_contacts
