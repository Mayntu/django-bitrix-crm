from oauth_client.models import Integration
from rest_framework import serializers

from . import get_or_sync
from .api_mixins import CrmApiMixin
from .base import BaseSync, BitrixModel
from .fields import BooleanField, CharField, DateTimeField
from ..bitrix24 import get_api
from ..choices import EntityType
from ..models import Deal, DealContact, DealProductRows, BaseCrmCategory, \
    BaseDealCategory
from ..utils import report, non_blocking_update_or_create


class SyncDealSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = CharField(source='title', allow_blank=True)
    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by.bx_id', allow_null=True, required=False)
    BEGINDATE = DateTimeField(source='begindate', allow_null=True)
    CLOSEDATE = DateTimeField(source='closedate', allow_null=True)
    CLOSED = BooleanField(source='closed', allow_null=True)
    COMMENTS = CharField(source='comments', allow_blank=True)
    OPPORTUNITY = serializers.DecimalField(
        source='opportunity', max_digits=32, decimal_places=2, allow_null=True)
    STAGE_SEMANTIC_ID = CharField(source='stage_semantic_id', allow_blank=True)
    CATEGORY_ID = serializers.IntegerField(
        source='category.bx_id', allow_null=True)
    COMPANY_ID = serializers.IntegerField(
        source='company.bx_id', allow_null=True)
    STAGE_ID = CharField(source='status.status_id', allow_blank=True)
    CURRENCY_ID = CharField(
        source='currency.bx_id', allow_blank=True)

    class Meta:
        model = Deal
        fields = [
            'ID', 'TITLE', 'ASSIGNED_BY_ID', 'BEGINDATE', 'CLOSEDATE',
            'CLOSED', 'COMMENTS', 'OPPORTUNITY', 'STAGE_SEMANTIC_ID',
            'CATEGORY_ID', 'COMPANY_ID', 'STAGE_ID', 'CURRENCY_ID',
        ]


class SyncDealContactSerializer(serializers.ModelSerializer):
    CONTACT_ID = serializers.IntegerField(source='contact.bx_id')
    IS_PRIMARY = BooleanField(source='is_primary', default=True)

    class Meta:
        model = DealContact
        fields = ['CONTACT_ID', 'IS_PRIMARY']


class SyncDealProductRowsSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    PRODUCT_ID = serializers.IntegerField(source='product.bx_id')
    PRICE = serializers.DecimalField(
        source='price', max_digits=32, decimal_places=2, allow_null=True)
    QUANTITY = serializers.DecimalField(
        source='quantity', max_digits=32, decimal_places=4, allow_null=True)
    TAX_RATE = serializers.IntegerField(source='tax_rate', allow_null=True)
    TAX_INCLUDED = BooleanField(source='tax_included', allow_null=True)

    class Meta:
        model = DealProductRows
        fields = [
            'ID', 'PRODUCT_ID', 'PRICE', 'QUANTITY', 'TAX_RATE', 'TAX_INCLUDED'
        ]


class SyncDeal(CrmApiMixin, BaseSync):
    entity = 'crm_deal'
    model = Deal
    serializer = SyncDealSerializer
    api_method_list = 'crm.deal.list'
    api_method_get = 'crm.deal.get'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        assigned_by_external_id = valid_data.pop('assigned_by', {}).get('bx_id')
        category_external_id = valid_data.pop('category', {}).get('bx_id')
        # пустая компания приходит как 0
        company_external_id = valid_data.pop('company', {}).get('bx_id') or None
        currency_external_id = valid_data.pop('currency', {}).get('bx_id')
        status_id = valid_data.pop('status', {}).get('status_id', '')

        # поле есть в базовой модели
        valid_data['assigned_by_bx_id'] = assigned_by_external_id

        deal, deal_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        if not fast:

            update_fields = []
            update_fields += self.attach_assigned_by(
                integration, deal, assigned_by_external_id, save=False)
            update_fields += self.attach_category(
                integration, deal, category_external_id, save=False)
            update_fields += self.attach_company(
                integration, deal, company_external_id, save=False)
            update_fields += self.attach_currency(
                integration, deal, currency_external_id, save=False)
            update_fields += self.attach_status(
                integration, deal, status_id, save=False)
            update_fields += self.attach_stage(
                integration, deal, stage_id=status_id, save=False)
            if update_fields:
                deal.save(update_fields=update_fields)

            self.attach_contacts(integration, deal)
            self.attach_products(integration, deal)

        return deal, deal_created

    def attach_assigned_by(self, integration: Integration, deal: Deal,
                           assigned_by_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=deal, field_name='assigned_by',
            entity='user', external_id=assigned_by_external_id, save=save)

    def attach_category(self, integration: Integration, deal: Deal,
                        category_external_id: int,
                        save: bool = True) -> list[str]:
        field_name = 'category'
        related_model = self.get_related_model(field_name)
        if related_model is None:
            return []
        elif issubclass(related_model, BaseCrmCategory):
            return self.attach_related(
                integration=integration, instance=deal, field_name=field_name,
                entity='crm_category', external_id=category_external_id,
                save=save, entity_type_id=EntityType.DEAL)
        elif issubclass(related_model, BaseDealCategory):
            return self.attach_related(
                integration=integration, instance=deal, field_name=field_name,
                entity='crm.dealcategory', external_id=category_external_id,
                save=save)
        else:
            raise NotImplementedError()

    def attach_company(self, integration: Integration, deal: Deal,
                       company_external_id: int,
                       save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=deal, field_name='company',
            entity='crm.company', external_id=company_external_id, save=save)

    def attach_currency(self, integration: Integration, deal: Deal,
                        currency_external_id: str,
                        save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=deal, field_name='currency',
            entity='crm.currency', external_id=currency_external_id, save=save)

    def attach_status(self, integration: Integration, deal: Deal,
                      status_id: str, save: bool = True) -> list[str]:
        category = getattr(deal, 'category', None)
        if not category:
            return []

        if hasattr(category, 'status_entity_id'):
            entity_id = category.status_entity_id
        elif category.bx_id == 0:
            entity_id = 'DEAL_STAGE'
        else:
            entity_id = f'DEAL_STAGE_{category.bx_id}'

        return self.attach_related_status(
            integration=integration, instance=deal, field_name='status',
            entity='crm_status', entity_id=entity_id, status_id=status_id,
            save=save)

    def attach_stage(self, integration: Integration, deal: Deal,
                     stage_id: str, save: bool = True) -> list[str]:
        """
        То же самое что и attach_status только поле другое, для новых проектов
        """
        category = getattr(deal, 'category', None)
        if not category:
            return []

        if hasattr(category, 'status_entity_id'):
            entity_id = category.status_entity_id
        elif category.bx_id == 0:
            entity_id = 'DEAL_STAGE'
        else:
            entity_id = f'DEAL_STAGE_{category.bx_id}'

        return self.attach_related_status(
            integration=integration, instance=deal, field_name='stage',
            entity='crm_status', entity_id=entity_id, status_id=stage_id,
            save=save)

    def attach_contacts(self, integration: Integration, deal: Deal) -> None:
        contacts_field = 'contacts'
        contact_model = self.get_related_model(contacts_field)
        deal_contact_model = self.get_thought_model(contacts_field)
        if not contact_model or not deal_contact_model:
            return

        # TODO оптимизировать производительность, лишние запросы,
        #  нет удаления устаревших связей
        api = get_api(integration=integration)
        response = api.call(
            'crm.deal.contact.items.get', params={'id': deal.bx_id})
        for raw_data in response.get('result', []):
            serializer = SyncDealContactSerializer(data=raw_data)
            if serializer.is_valid():
                valid_data = serializer.validated_data.copy()
                contact_bx_id = valid_data.pop('contact', {}).get('bx_id')
                contact, _ = get_or_sync(
                    entity='crm.contact', integration=integration,
                    external_id=contact_bx_id)
                if contact:
                    non_blocking_update_or_create(
                        deal_contact_model.objects, defaults=valid_data,
                        deal=deal, contact=contact)
            else:
                report('Validation error', level='warning', extra={
                    'integration': integration,
                    'deal': deal,
                    'raw_data': raw_data,
                    'errors': str(serializer.errors),
                })

    def attach_products(self, integration: Integration, deal: Deal) -> None:
        product_field = 'products'
        product_model = self.get_related_model(product_field)
        deal_product_row_model = self.get_thought_model(product_field)
        if not product_model or not deal_product_row_model:
            return

        # TODO оптимизировать производительность, лишние запросы,
        #  нет удаления устаревших связей
        api = get_api(integration=integration)
        response = api.call(
            'crm.deal.productrows.get', params={'id': deal.bx_id})
        for raw_data in response.get('result', []):
            serializer = SyncDealProductRowsSerializer(data=raw_data)
            if serializer.is_valid():
                valid_data = serializer.validated_data.copy()
                valid_data['deal'] = deal
                product_bx_id = valid_data.pop('product', {}).get('bx_id')
                product, _ = get_or_sync(
                    entity='crm.product', integration=integration,
                    external_id=product_bx_id)
                if product:
                    valid_data['product'] = product
                    bx_id = valid_data.pop('bx_id')
                    non_blocking_update_or_create(
                        deal_product_row_model.objects, defaults=valid_data,
                        integration=integration, bx_id=bx_id)
            else:
                report('Validation error', level='warning', extra={
                    'integration': integration,
                    'deal': deal,
                    'raw_data': raw_data,
                    'errors': str(serializer.errors),
                })
