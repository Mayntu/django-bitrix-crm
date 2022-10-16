from typing import List, Optional, Tuple

from django.db.models import Model
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import BooleanField, CharField
from ..models import Product


class SyncProductSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name', allow_blank=True)
    DESCRIPTION = CharField(source='description', allow_blank=True)
    ACTIVE = BooleanField(source='active', allow_null=True)
    PRICE = serializers.DecimalField(
        source='price', max_digits=32, decimal_places=2, allow_null=True)
    CATALOG_ID = serializers.IntegerField(source='catalog_id', allow_null=True)
    MEASURE = serializers.IntegerField(
        source='measure.code', allow_null=True)

    class Meta:
        model = Product
        fields = [
            'ID', 'NAME', 'DESCRIPTION', 'ACTIVE',
            'PRICE', 'CATALOG_ID', 'MEASURE'
        ]


class SyncProduct(CrmApiMixin, BaseSync):
    model = Product
    serializer = SyncProductSerializer
    api_method_list = 'crm.product.list'
    api_method_get = 'crm.product.get'

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[Model, bool]:
        measure_external_id = valid_data.pop('measure', {}).get('code')

        product, product_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        update_fields = []
        update_fields += self.attach_measure(
            integration, product, measure_external_id, save=False)

        if update_fields:
            product.save(update_fields=update_fields)

        return product, product_created

    def attach_measure(self, integration: Integration,
                       product: Product,
                       measure_external_code_id: int,
                       save: bool = True) -> List[str]:
        return self.attach_related_measure(
            integration=integration, instance=product,
            field_name='measure', entity='crm_measure',
            external_code_id=measure_external_code_id, save=save)
