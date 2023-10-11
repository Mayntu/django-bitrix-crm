from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmItemApiMixin
from .base import BaseSync, BitrixModel
from ..models import CrmItem


class SyncCrmItemSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')
    categoryId = serializers.IntegerField(source='category.bx_id')
    stageId = serializers.CharField(source='stage.status_id',
                                    allow_blank=True, allow_null=True)
    assignedById = serializers.IntegerField(source='assignedBy.bx_id')
    parentId2 = serializers.IntegerField(source='parent_deal.bx_id',
                                         allow_null=True, required=False)

    class Meta:
        model = CrmItem
        fields = ['id', 'entityTypeId', 'title', 'categoryId', 'stageId',
                  'assignedById', 'parentId2']


class SyncCrmItem(CrmItemApiMixin, BaseSync):
    model = CrmItem
    serializer = SyncCrmItemSerializer
    api_method_list = 'crm.item.list'
    api_method_get = 'crm.item.get'
    result_key_list = 'items'
    result_key_get = 'item'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        assigned_by__bx_id = valid_data.pop('assignedBy', {}).get('bx_id')
        category__bx_id = valid_data.pop('category', {}).get('bx_id')
        parent_deal__bx_id = valid_data.pop('parent_deal', {}).get('bx_id')
        stage__status_id = valid_data.pop('stage', {}).get('status_id')

        crm_item, crm_item_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        if not fast:
            update_fields = []
            update_fields += self.attach_assigned_by(
                integration, crm_item, assigned_by__bx_id, save=False)
            update_fields += self.attach_category(
                integration, crm_item, category__bx_id, save=False)
            update_fields += self.attach_parent_deal(
                integration, crm_item, parent_deal__bx_id, save=False)
            update_fields += self.attach_stage(
                integration, crm_item, stage__status_id, save=False)
            if update_fields:
                crm_item.save(update_fields=update_fields)

        return crm_item, crm_item_created

    def attach_assigned_by(self, integration: Integration, crm_item: CrmItem,
                           assigned_by_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=crm_item,
            field_name='assignedBy', entity='user',
            external_id=assigned_by_external_id, save=save)

    def attach_category(self, integration: Integration, crm_item: CrmItem,
                        category_external_id: int,
                        save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=crm_item,
            field_name='category', entity='crm_category',
            entity_type_id=crm_item.entityTypeId,
            external_id=category_external_id, save=save)

    def attach_parent_deal(self, integration: Integration, crm_item: CrmItem,
                           crm_deal_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=crm_item,
            field_name='parent_deal', entity='crm_deal',
            external_id=crm_deal_external_id, save=save)

    def attach_stage(self, integration: Integration, crm_item: CrmItem,
                     stage_external_id: int,
                     save: bool = True) -> list[str]:
        crm_category = getattr(crm_item, 'category', None)
        if not crm_category:
            return []

        entity_id = f'DYNAMIC_{crm_item.entityTypeId}_STAGE_{crm_category.bx_id}'
        return self.attach_related_status(
            integration=integration, instance=crm_item,
            field_name='stage', entity='crm_status', entity_id=entity_id,
            status_id=stage_external_id, save=save)
