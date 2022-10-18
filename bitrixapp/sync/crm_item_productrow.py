from typing import Tuple, List, TYPE_CHECKING

from django.db.models import Model
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmItemProductRowApiMixin
from .base import BaseSync
from ..choices import EntityTypeAbbr
from ..models import CrmItemProductRow


class SyncCrmItemProductRowSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(
        source='bx_id', allow_null=True, required=False)
    measureCode = serializers.IntegerField(
        source='measure.code', allow_null=True, required=False)
    productId = serializers.IntegerField(
        source='product.bx_id', allow_null=True, required=False)

    class Meta:
        model = CrmItemProductRow
        fields = ['id', 'ownerId', 'ownerType', 'productId', 'productName',
                  'price', 'priceAccount', 'priceExclusive', 'priceNetto',
                  'priceBrutto', 'quantity', 'discountTypeId', 'discountRate',
                  'discountSum', 'taxRate', 'taxIncluded', 'customized',
                  'measureCode', 'measureName', 'sort']


class SyncCrmItemProductRow(CrmItemProductRowApiMixin, BaseSync):
    model = CrmItemProductRow
    serializer = SyncCrmItemProductRowSerializer
    api_method_list = 'crm.item.productrow.list'
    api_method_get = 'crm.item.productrow.get'
    result_key_list = 'productRows'
    result_key_get = 'productRow'

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[Model, bool]:
        measure_code = valid_data.pop('measure', {}).get('code')
        # функционал по этой переменной отключен, но саму её не удаляем, т.к.
        # valid_data не должна содержать product
        product_external_id = valid_data.pop('product', {}).get('bx_id')

        product_row, product_row_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        if TYPE_CHECKING:
            assert isinstance(product_row, self.model)

        update_fields = []
        update_fields += self.attach_measure(
            integration, product_row, measure_code, save=False)
        update_fields += self.attach_owner(
            integration, product_row, save=False)
        
        # вместо bx_id продукта, приходит id вариации продукта
        # update_fields += self.attach_product(
        #     integration, product_row, product_external_id, save=False)

        if update_fields:
            product_row.save(update_fields=update_fields)

        return product_row, product_row_created

    def attach_measure(self, integration: Integration,
                       product_row: CrmItemProductRow, code: int,
                       save: bool = True) -> List[str]:
        return self.attach_related_measure(
            integration=integration, instance=product_row,
            field_name='measure', entity='crm_measure', code=code, save=save)

    def attach_owner(self, integration: Integration,
                     product_row: CrmItemProductRow,
                     save: bool = True) -> List[str]:
        # Предполагаю, могут быть другие овнеры в соответствии с EntityTypeAbbr
        if product_row.ownerType == EntityTypeAbbr.SMART_INVOICE:
            field_name = 'owner_smart_invoice'
            entity = 'crm_smart_invoice'
        else:
            raise NotImplementedError()

        return self.attach_related(
            integration=integration, instance=product_row,
            field_name=field_name, entity=entity,
            external_id=product_row.ownerId, save=save)

    def attach_product(self, integration: Integration,
                       product_row: CrmItemProductRow,
                       product_external_id: int,
                       save: bool = True) -> List[str]:
        return self.attach_related(
            integration=integration, instance=product_row,
            field_name='product', entity='crm_product',
            external_id=product_external_id, save=save)
