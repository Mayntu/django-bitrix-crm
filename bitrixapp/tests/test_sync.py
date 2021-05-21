from django.test import TestCase
from oauth_client.models import Integration

from bitrixapp.sync.contact import SyncContact


class BitrixappSyncTestCase(TestCase):

    def test_sync_contact(self):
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
        instance, created = SyncContact().from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.name, raw_data['NAME'])
        self.assertEqual(instance.last_name, raw_data['LAST_NAME'])
        self.assertEqual(instance.phone, raw_data['PHONE'][0]['VALUE'])

        raw_data = {
            'ID': '2',
            'LAST_NAME': None,
            'NAME': None,
        }
        instance, created = SyncContact().from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.name, '')
        self.assertEqual(instance.last_name, '')

        raw_data = {
            'ID': '3',
            'LAST_NAME': '',
            'NAME': '',
        }
        instance, created = SyncContact().from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.name, raw_data['NAME'])
        self.assertEqual(instance.last_name, raw_data['LAST_NAME'])
