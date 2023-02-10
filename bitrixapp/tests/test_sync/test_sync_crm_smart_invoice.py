from unittest import mock

from django.contrib.auth import get_user_model
from django.test.testcases import TestCase
from oauth_client.models import Integration, Provider, UserToken

from bitrixapp.choices import EntityType
from bitrixapp.models import CrmSmartInvoice
from bitrixapp.sync import sync_from_external_id

User = get_user_model()


class SyncCrmSmartInvoiceTestCase(TestCase):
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

    @mock.patch('bitrixapp.bitrix24.Bitrix24.call')
    def test_sync(self, call_mock):
        smart_invoice_raw_data = {
            'id': 967, 'xmlId': '', 'title': 'Покупка', 'createdBy': 1,
            'updatedBy': 1, 'movedBy': 1,
            'createdTime': '2023-02-10T10:08:04+03:00',
            'updatedTime': '2023-02-10T10:08:16+03:00',
            'movedTime': '2023-02-10T10:08:16+03:00', 'categoryId': 13,
            'opened': 'Y', 'stageId': 'DT31_13:S',
            'previousStageId': 'DT31_13:N',
            'begindate': '2023-02-10T03:00:00+03:00',
            'closedate': '2023-02-17T03:00:00+03:00', 'companyId': 403,
            'contactId': 6643, 'opportunity': 2490, 'isManualOpportunity': 'N',
            'taxValue': 0, 'currencyId': 'RUB', 'mycompanyId': 7,
            'sourceId': '', 'sourceDescription': '', 'webformId': 0,
            'assignedById': 1, 'comments': '', 'accountNumber': '1279',
            'locationId': '', 'parentId2': 12007, 'parentId7': None,
            'parentId135': None, 'observers': [], 'contactIds': [6643],
            'utmSource': None, 'utmMedium': None, 'utmCampaign': None,
            'utmContent': None, 'utmTerm': None, 'entityTypeId': 31
        }

        product_row_raw_data = {
            'id': 3561, 'ownerId': 967, 'ownerType': 'SI', 'productId': 1907,
            'productName': 'Программа', 'price': 2490, 'priceAccount': 2490,
            'priceExclusive': 2490, 'priceNetto': 2490, 'priceBrutto': 2490,
            'quantity': 1, 'discountTypeId': 2, 'discountRate': 0,
            'discountSum': 0, 'taxRate': 0, 'taxIncluded': 'N',
            'customized': 'Y', 'measureCode': 796, 'measureName': 'шт',
            'sort': 10, 'xmlId': 'sale_basket_1969', 'type': 1
        }

        call_mock.side_effect = [
            # sync_from_external_id
            {'result': {'item': smart_invoice_raw_data}},
            # attach_deal
            {'result': {}},
            # attach_moved_by
            {'result': {}},
            # attach_mycompany
            {'result': {}},
            # attach_category
            {'result': {}},
            # will not be synced without category
            # # attach_stage
            # {'result': {}},
            # attach_company
            {'result': {}},
            # attach_contact
            {'result': {}},
            # attach_created_by
            {'result': {}},
            # attach_updated_by
            {'result': {}},
            # attach_currency
            {'result': {}},
            # attach_assigned_by
            {'result': {}},
            # will not be synced without category
            # # attach_previous_stage
            # {'result': {}},
            # attach_products -> sync_from_integration first iteration
            {'result': {'productRows': [product_row_raw_data]}},
            # attach_products -> sync_from_integration second iteration
            {'result': {'productRows': []}},
            # attach_products -> attach_measure
            {'result': {}},
            # attach_products -> attach_owner
            {'result': {}},
            # attach_products -> attach_product
            {'result': {}},
        ]

        sync_from_external_id(
            'crm_smart_invoice', self.integration,
            smart_invoice_raw_data['id'],
            entity_type_id=EntityType.SMART_INVOICE)

        smart_invoice = CrmSmartInvoice.objects \
            .filter(integration=self.integration,
                    bx_id=smart_invoice_raw_data['id']) \
            .first()
        self.assertIsNotNone(smart_invoice)

        self.assertEqual(
            smart_invoice.title, smart_invoice_raw_data['title'])
        self.assertEqual(
            smart_invoice.opened, True)  # ['opened'] == 'Y'
        self.assertEqual(
            smart_invoice.title, smart_invoice_raw_data['title'])
        self.assertEqual(
            smart_invoice.entityTypeId, smart_invoice_raw_data['entityTypeId'])

        product_row = smart_invoice.invoice_productrows.first()
        self.assertIsNotNone(product_row)

        self.assertEqual(
            product_row.ownerId, product_row_raw_data['ownerId'])
        self.assertEqual(
            product_row.ownerType, product_row_raw_data['ownerType'])
        self.assertEqual(
            product_row.productName, product_row_raw_data['productName'])
        self.assertEqual(
            product_row.price, product_row_raw_data['price'])
        self.assertEqual(
            product_row.quantity, product_row_raw_data['quantity'])
        self.assertEqual(
            product_row.measureName, product_row_raw_data['measureName'])
