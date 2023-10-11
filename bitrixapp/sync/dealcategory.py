from contextlib import suppress
from typing import Optional

from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync, BitrixModel
from .fields import BooleanField, CharField
from ..bitrix24 import get_api
from ..models import DealCategory


class SyncDealCategorySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name', allow_blank=True)
    IS_LOCKED = BooleanField(
        source='is_locked', allow_null=True, required=False)

    class Meta:
        model = DealCategory
        fields = ['ID', 'NAME', 'IS_LOCKED']


class SyncDealCategory(CrmApiMixin, BaseSync):
    model = DealCategory
    serializer = SyncDealCategorySerializer
    api_method_list = 'crm.dealcategory.list'
    api_method_get = 'crm.dealcategory.get'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        dealcategory, created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)
        self.set_status_entity_id(integration=integration,
                                  dealcategory=dealcategory)
        return dealcategory, created

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        api = get_api(integration=integration)
        response = api.call('crm.dealcategory.default.get')
        raw_data = response.get('result')
        instance_id = None
        if raw_data:
            instance, created = self.from_raw_data(
                integration=integration, raw_data=raw_data, fast=fast,
                **kwargs)
            instance_id = instance.id if instance else None

        id_list = super().from_integration(
            integration, extra_filter=extra_filter,
            return_synced_ids=return_synced_ids, fast=fast, **kwargs)

        with suppress(ValueError, AttributeError):
            if return_synced_ids:
                id_list.append(instance_id)
            else:
                id_list.remove(instance_id)

        return id_list

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        if external_id == 0:
            api = get_api(integration=integration)
            response = api.call('crm.dealcategory.default.get')
            raw_data = response.get('result')
            if raw_data:
                instance, created = self.from_raw_data(
                    integration, raw_data, fast=fast, **kwargs)
                return instance, created
            else:
                return None, None
        else:
            return super().from_external_id(
                integration, external_id, fast=fast, **kwargs)

    def set_status_entity_id(self, integration: Integration,
                             dealcategory: DealCategory) -> None:
        api = get_api(integration=integration)
        params = {
            'id': dealcategory.bx_id,
        }
        response = api.call('crm.dealcategory.status', params=params)
        raw_data = str(response.get('result', ''))
        if raw_data != dealcategory.status_entity_id:
            dealcategory.status_entity_id = raw_data
            dealcategory.save(update_fields=['status_entity_id'])
