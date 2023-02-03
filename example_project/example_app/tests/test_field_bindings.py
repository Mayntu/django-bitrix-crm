from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from oauth_client.models import Integration

from bitrixapp.models import Deal, BitrixUser, DealCategory, Status, Company
from bitrixapp.sync import get_synchronizer
from example_app.models import BitrixType, BitrixField, LocalField, \
    FieldBinding, ValueBinding


class TestFieldBindings(TestCase):

    def setUp(self) -> None:
        super().setUp()

        self.integration = Integration.objects.create(endpoint='test')

    def test_handle_field_bindings(self):
        bitrix_type = BitrixType.objects.create(
            integration=self.integration, entity='crm_deal')

        bitrix_field_integer = BitrixField.objects.create(
            integration=self.integration, bitrix_type=bitrix_type,
            name='UF_CRM_INTEGER', type='integer', label='Integer')
        bitrix_field_enumeration = BitrixField.objects.create(
            integration=self.integration, bitrix_type=bitrix_type,
            name='UF_CRM_ENUMERATION', type='enumeration', label='Enumeration',
            items=[{'ID': '10', 'VALUE': 'b10'}, {'ID': '20', 'VALUE': 'b20'}])

        content_type = ContentType.objects.get_for_model(Deal)
        local_field_integer = LocalField.objects.create(
            content_type=content_type, name='bx_id',
            label='Integer')
        local_field_enumeration = LocalField.objects.create(
            content_type=content_type, name='assigned_by_bx_id',
            label='Enumeration')

        field_binding_integer = FieldBinding.objects.create(
            integration=self.integration,
            bitrix_field=bitrix_field_integer,
            local_field=local_field_integer)
        field_binding_enumeration = FieldBinding.objects.create(
            integration=self.integration,
            bitrix_field=bitrix_field_enumeration,
            local_field=local_field_enumeration)

        sync_deal = get_synchronizer('crm_deal')

        # без биндингов для значений ==========================================

        given = {
            bitrix_field_integer.name: 50,
            bitrix_field_enumeration.name: '10',
        }
        expected = {
            local_field_integer.name: 50,
            local_field_enumeration.name: '10',
        }
        result = sync_deal.handle_field_bindings(self.integration, given)
        self.assertDictEqual(expected, result)

        # с биндингами для значений ===========================================

        local_field_integer.allow_value_binding = True
        local_field_integer.save()
        local_field_enumeration.allow_value_binding = True
        local_field_enumeration.save()

        ValueBinding.objects.create(
            integration=self.integration,
            field_binding=field_binding_integer,
            bitrix_value='50', local_value='500')
        ValueBinding.objects.create(
            integration=self.integration,
            field_binding=field_binding_enumeration,
            bitrix_value='10', local_value='100')

        # по прямому значению можно привязываться только к строкам, т.к. поля в
        # ValueBinding строковые
        given = {
            bitrix_field_integer.name: 50,
            bitrix_field_enumeration.name: '10',
        }
        expected = {
            local_field_integer.name: '500',
            local_field_enumeration.name: '100',
        }
        result = sync_deal.handle_field_bindings(self.integration, given)
        self.assertDictEqual(expected, result)

        # с биндингами и привязкой объектов ===================================

        # переключаем поля на fk
        local_field_integer.name = 'assigned_by'
        local_field_integer.save()
        local_field_enumeration.name = 'category'
        local_field_enumeration.save()

        ValueBinding.objects.create(
            integration=self.integration,
            field_binding=field_binding_integer,
            bitrix_value='100', local_value='1000')
        ValueBinding.objects.create(
            integration=self.integration,
            field_binding=field_binding_enumeration,
            bitrix_value='20', local_value='200')

        bitrix_user_integer = BitrixUser.objects.create(
            integration=self.integration, id=1000)
        deal_category_enumeration = DealCategory.objects.create(
            integration=self.integration, id=200)

        given = {
            bitrix_field_integer.name: 100,
            bitrix_field_enumeration.name: '20',
        }
        expected = {
            local_field_integer.name: bitrix_user_integer,
            local_field_enumeration.name: deal_category_enumeration,
        }
        result = sync_deal.handle_field_bindings(self.integration, given)
        self.assertDictEqual(expected, result)

    def test_populate_field_binding_value(self):
        bitrix_type = BitrixType.objects.create(
            integration=self.integration, entity='crm_deal')
        bf_stage_id = BitrixField.objects.create(
            integration=self.integration, bitrix_type=bitrix_type,
            name='STAGE_ID', type='crm_status', label='STAGE_ID',
            status_entity_id='DEAL_STAGE')
        bf_company_id = BitrixField.objects.create(
            integration=self.integration, bitrix_type=bitrix_type,
            name='COMPANY_ID', type='crm_company', label='COMPANY_ID')
        bf_assigned_by_id = BitrixField.objects.create(
            integration=self.integration, bitrix_type=bitrix_type,
            name='ASSIGNED_BY_ID', type='user', label='ASSIGNED_BY_ID')

        content_type = ContentType.objects.get_for_model(Deal)
        lf_stage = LocalField.objects.create(
            content_type=content_type, name='status',  # в модели ошибка
            label='stage')
        lf_company = LocalField.objects.create(
            content_type=content_type, name='company',
            label='company')
        lf_assigned_by = LocalField.objects.create(
            content_type=content_type, name='assigned_by',
            label='assigned_by')

        fb_stage = FieldBinding.objects.create(
            integration=self.integration,
            bitrix_field=bf_stage_id, local_field=lf_stage)
        fb_company = FieldBinding.objects.create(
            integration=self.integration,
            bitrix_field=bf_company_id, local_field=lf_company)
        fb_assigned_by = FieldBinding.objects.create(
            integration=self.integration,
            bitrix_field=bf_assigned_by_id, local_field=lf_assigned_by)

        sync_deal = get_synchronizer('crm_deal')

        stage = Status.objects.create(
            integration=self.integration, entity_id='DEAL_STAGE',
            status_id='NEW')
        company = Company.objects.create(
            integration=self.integration, bx_id=1)
        assigned_by = BitrixUser.objects.create(
            integration=self.integration, bx_id=1)

        given = {
            bf_stage_id.name: 'NEW',  # stage.status_id
            bf_company_id.name: '1',  # company.bx_id
            bf_assigned_by_id.name: '1',  # assigned_by.bx_id
        }
        expected = {
            lf_stage.name: stage,
            lf_company.name: company,
            lf_assigned_by.name: assigned_by,
        }
        result = sync_deal.handle_field_bindings(self.integration, given)
        self.assertDictEqual(expected, result)
