from typing import Optional

from django.db.models import QuerySet

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BaseBitrixField


def sync_bitrix_fields(integration, bitrix_type, out=True
                       ) -> Optional[QuerySet[BaseBitrixField]]:
    """
    :param out: Возвращать или нет кверисет с полями
    """
    BitrixField = integration.bitrix_fields.model

    method = '.'.join(bitrix_type.entity.split('_') + ['fields'])
    params = {}
    if bitrix_type.entity_type_id:
        params['entityTypeId'] = bitrix_type.entity_type_id

    result = get_api(integration).call(method, params).get('result', {})
    # формат для старых сущностей crm отличается от формата для crm_item
    if 'fields' in result:
        result = result['fields']

    # TODO оценить нагрузку на базу при запуске по крону
    BitrixField.objects.bulk_create([
        BitrixField(
            integration=integration,
            bitrix_type=bitrix_type,
            name=k,
            type=v['type'],
            is_multiple=v['isMultiple'],
            label=v.get('formLabel', v['title']),
            status_entity_id=v.get('statusType', ''),
            items=v.get('items', []),
            settings=v.get('settings', {})
        ) for k, v in result.items()
    ], ignore_conflicts=True)

    if out:
        return BitrixField.objects.filter(integration=integration,
                                          bitrix_type=bitrix_type)
