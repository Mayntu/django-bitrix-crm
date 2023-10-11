from typing import Optional

from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmSimpleApiMixin
from .base import BaseSync
from .fields import CharField, BooleanField
from ..models import Currency, BitrixModel


class SyncCurrencySerializer(serializers.ModelSerializer):
    CURRENCY = CharField(source='bx_id')
    AMOUNT_CNT = serializers.IntegerField(source='amount_cnt', allow_null=True)
    AMOUNT = serializers.DecimalField(
        source='amount', max_digits=32, decimal_places=4, allow_null=True)
    FULL_NAME = CharField(source='full_name', allow_blank=True)
    FORMAT_STRING = CharField(source='format_string', allow_blank=True)
    BASE = BooleanField(source='base', allow_null=True)

    class Meta:
        model = Currency
        fields = ['CURRENCY', 'AMOUNT_CNT', 'AMOUNT',
                  'FULL_NAME', 'FORMAT_STRING', 'BASE']


class SyncCurrency(CrmSimpleApiMixin, BaseSync):
    model = Currency
    serializer = SyncCurrencySerializer
    api_method_list = 'crm.currency.list'
    api_method_get = 'crm.currency.get'

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        if external_id == 'base':
            self.from_integration(integration, fast=fast)
            return self.from_local(integration, external_id), False
        else:
            return super().from_external_id(
                integration, external_id, fast=fast, **kwargs)

    def from_local(self, integration: Integration, external_id: int,
                   **kwargs) -> Optional[BitrixModel]:
        if external_id == 'base':
            # TODO подумать над тем, чтобы сделать base уникальным на уровне базы
            return self.model.objects \
                .filter(integration=integration, base=True) \
                .first()
        else:
            return super().from_local(integration, external_id)
