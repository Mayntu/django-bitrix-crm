import datetime
from decimal import Decimal
from unittest import mock

import pytz
from django.utils.timezone import get_current_timezone

from bitrixapp.config import BitrixappConfig, SyncMapping, SyncConfig
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings
from oauth_client.models import Integration, Provider, UserToken
from rest_framework import serializers

from bitrixapp.models import Department, Diff, Contact, Company, Requisite
from bitrixapp.sync.base import get_syncronizer
from bitrixapp.sync.fields import BooleanField, MoneyField
from bitrixapp.tests.mixins import CeleryAlwaysEagerMixin

User = get_user_model()


class BitrixappSyncTestCase(CeleryAlwaysEagerMixin, TransactionTestCase):
    maxDiff = None

    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_user(username='admin')
        self.integration = Integration.objects.create(
            admin=self.admin, endpoint='endpoint')
        self.provider = Provider.objects.create(
            client_id='client_id', client_secret='client_secret')
        self.user_token = UserToken.objects.create(
            integration=self.integration, user=self.admin,
            provider=self.provider, access_token='access_token',
            refresh_token='refresh_token')

    def test_boolean_field(self):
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

    def test_money_field(self):
        class S(serializers.Serializer):
            field = MoneyField(max_digits=32, decimal_places=2)

        test_data = [
            [{'field': '5000|RUB'}, Decimal(5000)],
            [{'field': '5000'}, Decimal(5000)],
            [{'field': 5000}, Decimal(5000)],
        ]
        for data, expected in test_data:
            with self.subTest(data=data, expected=expected):
                s = S(data=data)
                self.assertTrue(s.is_valid())
                self.assertEqual(s.validated_data['field'], expected)

    def test_sync_requisite(self):
        syncronizer = get_syncronizer(entity='crm.requisite')
        integration, _ = Integration.objects.get_or_create(endpoint='test')
        contact, _ = Contact.objects.get_or_create(integration=integration,
                                                   bx_id=1, name='Vasya')
        company, _ = Company.objects.get_or_create(integration=integration,
                                                   bx_id=1,
                                                   title='OOO Compashka')
        entity_type_ids = ['3', '4']
        raw_data = {
                'ID': '1',
                'NAME': '1Тестовое название',
                'ENTITY_TYPE_ID': '',  # '3' for Contact, '4' for Company
                'ENTITY_ID': '1',
                'RQ_COMPANY_NAME': '1Тест название компании',
                'RQ_COMPANY_FULL_NAME': 'Тест Полное название компании',
                'RQ_COMPANY_REG_DATE': '2021-11-22T11:02:10',
                'RQ_INN': '1233312',
                'RQ_KPP': '436476575',
                'RQ_OGRN': '12324',
                'RQ_OGRNIP': '324234',
                'RQ_OKPO': '121424',
                'RQ_OKTMO': '213123',
                'RQ_OKVED': '12344322',
                'RQ_FIRST_NAME': 'Иван',
                'RQ_LAST_NAME': 'Иванов',
                'RQ_SECOND_NAME': 'Иванович',
                'RQ_DIRECTOR': 'Пупкин',
            }

        for entity_type_id in entity_type_ids:
            raw_data['ENTITY_TYPE_ID'] = entity_type_id
            with self.subTest(data=raw_data):
                instance, created = syncronizer.from_raw_data(
                    integration=integration, raw_data=raw_data)
                instance.refresh_from_db()

                self.assertEqual(instance.bx_id, int(raw_data['ID']))
                self.assertEqual(instance.name, raw_data['NAME'])
                self.assertEqual(instance.entity_type,
                                 int(raw_data['ENTITY_TYPE_ID']))
                self.assertEqual(instance.entity_id, int(raw_data['ENTITY_ID']))
                self.assertEqual(instance.company_full_name,
                                 raw_data['RQ_COMPANY_FULL_NAME'])
                self.assertEqual(instance.company_name,
                                 raw_data['RQ_COMPANY_NAME'])
                self.assertEqual(instance.company_reg_date,
                                 datetime.datetime(2021, 11, 22, 11, 2, 10,
                                                   tzinfo=get_current_timezone()))
                self.assertEqual(instance.kpp, raw_data['RQ_KPP'])
                self.assertEqual(instance.ogrn, raw_data['RQ_OGRN'])
                self.assertEqual(instance.ogrnip, raw_data['RQ_OGRNIP'])
                self.assertEqual(instance.okpo, raw_data['RQ_OKPO'])
                self.assertEqual(instance.oktmo, raw_data['RQ_OKTMO'])
                self.assertEqual(instance.okved, raw_data['RQ_OKVED'])
                self.assertEqual(instance.first_name, raw_data['RQ_FIRST_NAME'])
                self.assertEqual(instance.last_name, raw_data['RQ_LAST_NAME'])
                self.assertEqual(instance.second_name,
                                 raw_data['RQ_SECOND_NAME'])
                self.assertEqual(instance.director, raw_data['RQ_DIRECTOR'])

                if raw_data['ENTITY_TYPE_ID'] == Requisite.EntityType.CONTACT:
                    self.assertEqual(instance.contact.bx_id,
                                     int(raw_data['ENTITY_ID']))
                    self.assertEqual(instance, Contact.objects.get(
                        integration=integration, bx_id=1).requisites.first())
                    # Checking for missing references to other entities
                    self.assertEqual(instance.company, None)

                if raw_data['ENTITY_TYPE_ID'] == Requisite.EntityType.COMPANY:
                    self.assertEqual(instance.company.bx_id,
                                     int(raw_data['ENTITY_ID']))
                    self.assertEqual(instance, Company.objects.get(
                        integration=integration,
                        bx_id=1).requisites.filter(id=instance.id).first())
                    # Checking for missing references to other entities
                    self.assertEqual(instance.contact, None)

        print('test_sync_requisite is ok')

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
                'VALUE': '8 (911) 111-11-11',
                'VALUE_TYPE': 'WORK'
            }]
        }
        instance, created = syncronizer.from_raw_data(
            integration=integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.name, raw_data['NAME'])
        self.assertEqual(instance.last_name, raw_data['LAST_NAME'])
        self.assertEqual(instance.phone, '+79111111111')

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
            # assigned_by
            {'result': [{'ID': 1}]},
            # dealcategory
            {'result': {'ID': 1, 'NAME': 'test', 'IS_LOCKED': 'Y'}},
            # dealcategory.status_entity_id
            {'result': 'DEAL_STAGE'},
            # company
            {'result': {'ID': 1, 'TITLE': 'test'}},
            # currency
            {'result': {'CURRENCY': 'RUB'}},
            # contacts
            {'result': [{'CONTACT_ID': 1}]},
            # products
            {'result': [{'PRODUCT_ID': 1}]}
        ]

        contact = Contact.objects.create(integration=self.integration, bx_id=1)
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
            'CURRENCY_ID': 'RUB',
            'STAGE_ID': '',
        }
        instance, created = syncronizer.from_raw_data(
            integration=self.integration, raw_data=raw_data)
        instance.refresh_from_db()
        self.assertEqual(instance.bx_id, int(raw_data['ID']))
        self.assertEqual(instance.title, raw_data['TITLE'])
        self.assertEqual(
            instance.assigned_by.bx_id, int(raw_data['ASSIGNED_BY_ID']))
        self.assertEqual(
            instance.category.bx_id, int(raw_data['CATEGORY_ID']))
        self.assertEqual(
            instance.category.status_entity_id, 'DEAL_STAGE')
        self.assertEqual(
            instance.company.bx_id, int(raw_data['COMPANY_ID']))
        self.assertEqual(
            instance.currency.bx_id, raw_data['CURRENCY_ID'])
        self.assertEqual(
            instance.contacts.first(), contact)

    @override_settings(
        BITRIXAPP_CONFIG=BitrixappConfig(
            sync=SyncMapping(
                crm_contact=SyncConfig(
                    synchronizer='bitrixapp.sync.contact.SyncContact',
                    save_raw=True, save_diff=True))))
    def test_crm_contact_diff(self):
        syncronizer = get_syncronizer(entity='crm.contact')
        integration, _ = Integration.objects.get_or_create(endpoint='test')

        # 1 синхронизация =====================================================

        raw_data = {
            'ID': '1',
            'LAST_NAME': 'Василий Алибабаевич',
            'NAME': 'Пупкин',
            'PHONE': [{
                'ID': '1',
                'TYPE_ID': 'PHONE',
                'VALUE': '8 (911) 111-11-11',
                'VALUE_TYPE': 'WORK'
            }]
        }
        syncronizer.from_raw_data(integration=integration, raw_data=raw_data)

        # 2 синхронизация =====================================================

        raw_data = {
            'ID': '1',
            'LAST_NAME': 'Батькович',
            'NAME': 'Алибаба',
            'PHONE': [{
                'ID': '1',
                'TYPE_ID': 'PHONE',
                'VALUE': '8 (911) 222-22-22',
                'VALUE_TYPE': 'MOBILE'
            }]
        }
        syncronizer.from_raw_data(integration=integration, raw_data=raw_data)

        # проверка ============================================================

        self.assertQuerysetEqual(
            Diff.objects
                .order_by('id')
                .values('object_id', 'valid_data', 'raw_data'),
            [
                {
                    'object_id': 1,
                    'valid_data': {
                        'id': {
                            'new': 1,
                            'old': None
                        },
                        'name': {
                            'new': 'Пупкин',
                            'old': ''
                        },
                        'bx_id': {
                            'new': 1,
                            'old': None
                        },
                        'phone': {
                            'new': '+79111111111',
                            'old': ''
                        },
                        'last_name': {
                            'new': 'Василий Алибабаевич',
                            'old': ''
                        },
                        'integration': {
                            'new': integration.id,
                            'old': None
                        }},
                    'raw_data': {
                        'ID': {
                            'new': '1',
                            'old': None
                        },
                        'NAME': {
                            'new': 'Пупкин',
                            'old': None
                        },
                        'PHONE': {
                            'new': [{
                                'ID': '1',
                                'VALUE': '8 (911) 111-11-11',
                                'TYPE_ID': 'PHONE',
                                'VALUE_TYPE': 'WORK'
                            }],
                            'old': None
                        },
                        'LAST_NAME': {
                            'new': 'Василий Алибабаевич',
                            'old': None
                        }
                    }
                },
                {
                    'object_id': 1,
                    'valid_data': {
                        'name': {
                            'new': 'Алибаба',
                            'old': 'Пупкин'
                        },
                        'phone': {
                            'new': '+79112222222',
                            'old': '+79111111111'
                        },
                        'last_name': {
                            'new': 'Батькович',
                            'old': 'Василий Алибабаевич'
                        }
                    },
                    'raw_data': {
                        'NAME': {
                            'new': 'Алибаба',
                            'old': 'Пупкин'
                        },
                        'PHONE': {
                            'new': [{
                                'ID': '1',
                                'VALUE': '8 (911) 222-22-22',
                                'TYPE_ID': 'PHONE',
                                'VALUE_TYPE': 'MOBILE'
                            }],
                            'old': [{
                                'ID': '1',
                                'VALUE': '8 (911) 111-11-11',
                                'TYPE_ID': 'PHONE',
                                'VALUE_TYPE': 'WORK'
                            }]
                        },
                        'LAST_NAME': {
                            'new': 'Батькович',
                            'old': 'Василий Алибабаевич'
                        }
                    }
                }
            ]
        )

    @override_settings(
        BITRIXAPP_CONFIG=BitrixappConfig(
            sync=SyncMapping(
                crm_deal=SyncConfig(
                    synchronizer='bitrixapp.sync.deal.SyncDeal',
                    save_raw=True, save_diff=True))))
    @mock.patch('bitrixapp.sync.deal.SyncDeal.attach_products')
    @mock.patch('bitrixapp.sync.deal.SyncDeal.attach_contacts')
    def test_crm_deal_diff(
        self, attach_products_mock, attach_contacts_mock):

        attach_contacts_mock.side_effect = None
        attach_products_mock.side_effect = None

        syncronizer = get_syncronizer(entity='crm.deal')
        integration, _ = Integration.objects.get_or_create(endpoint='test')

        # 1 синхронизация =====================================================

        raw_data = {
            'ID': '1',
            'TITLE': 'тест',
            'ASSIGNED_BY_ID': None,
            'BEGINDATE': datetime.datetime(2021, 10, 5, 0, 0, 0),
            'CLOSEDATE': '',
            'CLOSED': 'N',
            'CATEGORY_ID': None,
            'COMPANY_ID': None,
            'STAGE_ID': '',
            'CURRENCY_ID': '',
        }
        syncronizer.from_raw_data(integration=integration, raw_data=raw_data)

        # 2 синхронизация =====================================================

        raw_data = {
            'ID': '1',
            'TITLE': 'тест',
            'ASSIGNED_BY_ID': None,
            'BEGINDATE': datetime.datetime(2021, 10, 5, 0, 0, 1),
            'CLOSEDATE': '',
            'CLOSED': 'N',
            'CATEGORY_ID': None,
            'COMPANY_ID': None,
            'STAGE_ID': '',
            'CURRENCY_ID': '',
        }
        syncronizer.from_raw_data(integration=integration, raw_data=raw_data)

        # проверка ============================================================

        self.assertQuerysetEqual(
            Diff.objects
                .order_by('id')
                .values('object_id', 'valid_data', 'raw_data'),
            [
                {
                    'object_id': 1,
                    'valid_data': {
                        'id': {
                            'new': 1,
                            'old': None
                        },
                        'bx_id': {
                            'new': 1,
                            'old': None
                        },
                        'title': {
                            'new': 'тест',
                            'old': ''
                        },
                        'closed': {
                            'new': False,
                            'old': None
                        },
                        'begindate': {
                            'new': '2021-10-05T00:00:00Z',
                            'old': None
                        },
                        'integration': {
                            'new': integration.id,
                            'old': None
                        }
                    },
                    'raw_data': {
                        'ID': {
                            'new': '1',
                            'old': None
                        },
                        'TITLE': {
                            'new': 'тест',
                            'old': None
                        },
                        'CLOSED': {
                            'new': 'N',
                            'old': None
                        },
                        'BEGINDATE': {
                            'new': '2021-10-05T00:00:00',
                            'old': None
                        },
                        'CLOSEDATE': {
                            'new': '',
                            'old': None
                        },
                        'CURRENCY_ID': {
                            'new': '',
                            'old': None
                        },
                        'STAGE_ID': {
                            'new': '',
                            'old': None
                        },
                    }
                },
                {
                    'object_id': 1,
                    'valid_data': {
                        'begindate': {
                            'new': '2021-10-05T00:00:01Z',
                            'old': '2021-10-05T00:00:00Z'
                        }
                    },
                    'raw_data': {
                        'BEGINDATE': {
                            'new': '2021-10-05T00:00:01',
                            'old': '2021-10-05T00:00:00'
                        }
                    }
                }
            ]
        )

    @mock.patch('bitrixapp.bitrix24.Bitrix24.call')
    def test_sync_department(self, call_mock):
        call_mock.side_effect = [
            # head, bitrix user
            {'result': [{'ID': '110'}]},
        ]

        department_parent = Department.objects.create(
            integration=self.integration, bx_id=210, name='Деп_1')
        department_subordinate = Department.objects.create(
            integration=self.integration, bx_id=220, name='Деп_2')

        self.assertEqual(department_subordinate.parent, None)
        self.assertEqual(department_subordinate.head, None)

        syncronizer = get_syncronizer(entity='department')
        raw_data = {
            'ID':'220',
            'NAME':'Деп_2',
            'PARENT':'210',
            'UF_HEAD':'110',
        }
        instance, created = syncronizer.from_raw_data(
            integration=self.integration, raw_data=raw_data)
        instance.refresh_from_db()

        self.assertEqual(instance.parent.bx_id, int(raw_data['PARENT']))
        self.assertEqual(instance.head.bx_id, int(raw_data['UF_HEAD']))
