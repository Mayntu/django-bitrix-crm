import logging

from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmItemProductRowApiMixin as CrmItemProductRowBaseSync
from .base import BitrixModel
from ..bitrix24 import get_api
from ..choices import EntityTypeAbbr, EntityType
from ..models import CrmItemProductRow

logger = logging.getLogger(__name__)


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


class SyncCrmItemProductRow(CrmItemProductRowBaseSync):
    model = CrmItemProductRow
    serializer = SyncCrmItemProductRowSerializer
    api_method_list = 'crm.item.productrow.list'
    api_method_get = 'crm.item.productrow.get'
    result_key_list = 'productRows'
    result_key_get = 'productRow'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        measure_code = valid_data.pop('measure', {}).get('code')
        # внимание, это ID не самого продукта, а его вариации из каталога
        product_external_id = valid_data.pop('product', {}).get('bx_id')

        product_row, product_row_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        if not fast:

            update_fields = []
            update_fields += self.attach_measure(
                integration, product_row, measure_code, save=False)
            update_fields += self.attach_owner(
                integration, product_row, save=False)
            update_fields += self.attach_product(
                integration, product_row, product_external_id, save=False)

            if update_fields:
                product_row.save(update_fields=update_fields)

        return product_row, product_row_created

    def attach_measure(self, integration: Integration,
                       product_row: CrmItemProductRow, code: int,
                       save: bool = True) -> list[str]:
        return self.attach_related_measure(
            integration=integration, instance=product_row,
            field_name='measure', entity='crm_measure', code=code, save=save)

    def attach_owner(self, integration: Integration,
                     product_row: CrmItemProductRow,
                     save: bool = True) -> list[str]:
        # Предполагаю, могут быть другие овнеры в соответствии с EntityTypeAbbr
        if product_row.ownerType == EntityTypeAbbr.SMART_INVOICE:
            owner_kwargs = {
                'field_name': 'owner_smart_invoice',
                'entity': 'crm_smart_invoice',
                'entity_type_id': EntityType.SMART_INVOICE,
                'external_id': product_row.ownerId,
            }
        else:
            raise NotImplementedError()

        return self.attach_related(
            integration=integration, instance=product_row, save=save,
            **owner_kwargs)

    def attach_product(self, integration: Integration,
                       product_row: CrmItemProductRow,
                       product_external_id: int, save: bool = True
                       ) -> list[str]:
        """
        product_external_id - это ID не самого товара, а его вариации из
        каталога, пробуем получить
        """
        try:
            api = get_api(integration)
            r = api.call('catalog.product.get', {'id': product_external_id})
            product_data = r['result']['product']
            # если родителя нет, значит видимо пришел сам продукт, а не вариация
            if 'parentId' in product_data:
                product_external_id = product_data['parentId']['value']
        except Exception:
            logger.exception('Не удалось получить ID товара', extra={
                'integration': integration, 'product_row': product_row,
                'product_external_id': product_external_id,
                'response': locals().get('r'),
            })
            return []

        return self.attach_related(
            integration=integration, instance=product_row,
            field_name='product', entity='crm_product',
            external_id=product_external_id, save=save)
