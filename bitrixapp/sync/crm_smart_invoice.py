from typing import Optional

from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.choices import EntityType
from .api_mixins import CrmItemApiMixin as CrmItemBaseSync
from .base import BitrixModel
from .base.utils import get_synchronizer
from .fields import CharField
from ..models import CrmSmartInvoice


class SyncCrmSmartInvoiceSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(
        source='bx_id', allow_null=True, required=False)
    parentId2 = serializers.IntegerField(
        source='deal.bx_id', allow_null=True, required=False)
    movedBy = serializers.IntegerField(
        source='movedBy.bx_id', allow_null=True, required=False)
    mycompanyId = serializers.IntegerField(
        source='mycompany.bx_id', allow_null=True, required=False)
    stageId = CharField(
        source='stage.status_id', allow_blank=True, required=False)
    companyId = serializers.IntegerField(
        source='company.bx_id', allow_null=True, required=False)
    contactId = serializers.IntegerField(
        source='contact.bx_id', allow_null=True, required=False)
    createdBy = serializers.IntegerField(
        source='createdBy.bx_id', allow_null=True, required=False)
    updatedBy = serializers.IntegerField(
        source='updatedBy.bx_id', allow_null=True, required=False)
    categoryId = serializers.IntegerField(
        source='category.bx_id', allow_null=True, required=False)
    currencyId = CharField(
        source='currency.bx_id', allow_blank=True, required=False)
    assignedById = serializers.IntegerField(
        source='assignedBy.bx_id', allow_null=True, required=False)
    previousStageId = CharField(
        source='previousStage.status_id', allow_blank=True, required=False)

    class Meta:
        model = CrmSmartInvoice
        fields = ['id', 'title', 'xmlId', 'opened', 'movedBy', 'stageId',
                  'comments', 'sourceId', 'taxValue', 'begindate', 'closedate',
                  'companyId', 'contactId', 'createdBy', 'movedTime',
                  'parentId2', 'parentId7', 'updatedBy', 'webformId',
                  'categoryId', 'currencyId', 'locationId', 'createdTime',
                  'mycompanyId', 'opportunity', 'updatedTime', 'assignedById',
                  'entityTypeId', 'accountNumber', 'previousStageId',
                  'sourceDescription', 'isManualOpportunity']


class SyncCrmSmartInvoice(CrmItemBaseSync):
    model = CrmSmartInvoice
    serializer = SyncCrmSmartInvoiceSerializer
    api_method_list = 'crm.item.list'
    api_method_get = 'crm.item.get'
    result_key_list = 'items'
    result_key_get = 'item'
    deletion_webhook = 'onCrmDynamicItemDelete'

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        entity_type_id = EntityType.SMART_INVOICE
        return super().from_integration(
            integration, extra_filter=extra_filter,
            return_synced_ids=return_synced_ids, fast=fast,
            entity_type_id=entity_type_id, **kwargs)

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        deal_external_id = valid_data.pop('deal', {}).get('bx_id')
        moved_by_external_id = valid_data.pop('movedBy', {}).get('bx_id')
        mycompany_external_id = valid_data.pop('mycompany', {}).get('bx_id')
        category_external_id = valid_data.pop('category', {}).get('bx_id')
        stage_external_id = valid_data.pop('stage', {}).get('status_id')
        company_external_id = valid_data.pop('company', {}).get('bx_id')
        contact_external_id = valid_data.pop('contact', {}).get('bx_id')
        created_by_external_id = valid_data.pop('createdBy', {}).get('bx_id')
        updated_by_external_id = valid_data.pop('updatedBy', {}).get('bx_id')
        currency_external_id = valid_data.pop('currency', {}).get('bx_id')
        assigned_by_external_id = valid_data.pop('assignedBy', {}).get('bx_id')
        previous_stage_external_id = valid_data \
            .pop('previousStage', {}).get('status_id')

        smart_invoice, smart_invoice_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:
            update_fields = []
            update_fields += self.attach_deal(
                integration, smart_invoice, deal_external_id, save=False)
            update_fields += self.attach_moved_by(
                integration, smart_invoice, moved_by_external_id, save=False)
            update_fields += self.attach_mycompany(
                integration, smart_invoice, mycompany_external_id, save=False)
            update_fields += self.attach_category(
                integration, smart_invoice, category_external_id, save=False)
            update_fields += self.attach_stage(
                integration, smart_invoice, stage_external_id, save=False)
            update_fields += self.attach_company(
                integration, smart_invoice, company_external_id, save=False)
            update_fields += self.attach_contact(
                integration, smart_invoice, contact_external_id, save=False)
            update_fields += self.attach_created_by(
                integration, smart_invoice, created_by_external_id, save=False)
            update_fields += self.attach_updated_by(
                integration, smart_invoice, updated_by_external_id, save=False)
            update_fields += self.attach_currency(
                integration, smart_invoice, currency_external_id, save=False)
            update_fields += self.attach_assigned_by(
                integration, smart_invoice, assigned_by_external_id, save=False)
            update_fields += self.attach_previous_stage(
                integration, smart_invoice, previous_stage_external_id, save=False)
            if update_fields:
                smart_invoice.save(update_fields=update_fields)

            self.attach_products(integration, smart_invoice)

        return smart_invoice, smart_invoice_created

    def attach_deal(self, integration: Integration,
                    smart_invoice: CrmSmartInvoice,
                    deal_external_id: int,
                    save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='deal', entity='crm.deal',
            external_id=deal_external_id, save=save)

    def attach_moved_by(self, integration: Integration,
                        smart_invoice: CrmSmartInvoice,
                        moved_by_external_id: int,
                        save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='movedBy', entity='user',
            external_id=moved_by_external_id, save=save)

    def attach_mycompany(self, integration: Integration,
                       smart_invoice: CrmSmartInvoice,
                       mycompany_external_id: int,
                       save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='mycompany', entity='crm.company',
            external_id=mycompany_external_id, save=save)

    def attach_category(self, integration: Integration,
                        smart_invoice: CrmSmartInvoice,
                        category_external_id: int,
                        save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='category', entity='crm_category',
            entity_type_id=smart_invoice.entityTypeId,
            external_id=category_external_id, save=save)

    def attach_stage(self, integration: Integration,
                     smart_invoice: CrmSmartInvoice,
                     stage_external_id: int,
                     save: bool = True) -> list[str]:
        crm_category = getattr(smart_invoice, 'category', None)
        if not crm_category:
            return []

        entity_id = f'SMART_INVOICE_STAGE_{smart_invoice.category.bx_id}'
        return self.attach_related_status(
            integration=integration, instance=smart_invoice,
            field_name='stage', entity='crm_status', entity_id=entity_id,
            status_id=stage_external_id, save=save)

    def attach_company(self, integration: Integration,
                       smart_invoice: CrmSmartInvoice,
                       company_external_id: int,
                       save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='company', entity='crm.company',
            external_id=company_external_id, save=save)

    def attach_contact(self, integration: Integration,
                       smart_invoice: CrmSmartInvoice,
                       contact_external_id: int,
                       save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='contact', entity='crm.contact',
            external_id=contact_external_id, save=save)

    def attach_created_by(self, integration: Integration,
                          smart_invoice: CrmSmartInvoice,
                          created_by_external_id: int,
                          save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='createdBy', entity='user',
            external_id=created_by_external_id, save=save)

    def attach_updated_by(self, integration: Integration,
                          smart_invoice: CrmSmartInvoice,
                          updated_by_external_id: int,
                          save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='updatedBy', entity='user',
            external_id=updated_by_external_id, save=save)

    def attach_currency(self, integration: Integration,
                        smart_invoice: CrmSmartInvoice,
                        currency_external_id: str,
                        save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='currency', entity='crm.currency',
            external_id=currency_external_id, save=save)

    def attach_assigned_by(self, integration: Integration,
                           smart_invoice: CrmSmartInvoice,
                           assigned_by_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=smart_invoice,
            field_name='assignedBy', entity='user',
            external_id=assigned_by_external_id, save=save)

    def attach_previous_stage(self, integration: Integration,
                     smart_invoice: CrmSmartInvoice,
                     stage_external_id: int,
                     save: bool = True) -> list[str]:
        crm_category = getattr(smart_invoice, 'category', None)
        if not crm_category:
            return []

        entity_id = f'SMART_INVOICE_STAGE_{smart_invoice.category.bx_id}'
        return self.attach_related_status(
            integration=integration, instance=smart_invoice,
            field_name='previousStage', entity='crm_status',
            entity_id=entity_id, status_id=stage_external_id, save=save)

    def attach_products(self, integration: Integration,
                        smart_invoice: CrmSmartInvoice) -> None:
        """
        Дергаем синхронизацию товарных позиций по номеру счета
        """
        synchronizer = get_synchronizer('crm_item_productrow')
        synced_ids = synchronizer.from_integration(integration=integration,
            owner_id=smart_invoice.bx_id, return_synced_ids=True)
        synchronizer.model.objects \
            .filter(owner_smart_invoice=smart_invoice) \
            .exclude(id__in=synced_ids) \
            .delete()
