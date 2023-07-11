from typing import Optional

from django.db.models import QuerySet

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BaseBitrixField

__all__ = ['sync_bitrix_fields']


def sync_bitrix_fields(integration, bitrix_type, out=True
                       ) -> Optional[QuerySet[BaseBitrixField]]:
    """
    :param out: Возвращать или нет кверисет с полями
    """
    BitrixField = integration.bitrix_fields.model

    exist = {
        bf.name: bf for bf in BitrixField.objects.filter(
            integration=integration, bitrix_type=bitrix_type)
    }
    create = []
    update = []

    model_fields_for_update = ['type', 'is_multiple', 'label',
                               'status_entity_id', 'items', 'settings']

    for bf_name, bf_data in _get_data(integration, bitrix_type).items():
        bf = BitrixField(
            integration=integration,
            bitrix_type=bitrix_type,
            name=bf_name,
            type=bf_data['type'],
            is_multiple=bf_data['isMultiple'],
            label=bf_data.get('formLabel', bf_data['title']),
            status_entity_id=bf_data.get('statusType', ''),
            items=bf_data.get('items', []),
            settings=bf_data.get('settings', {})
        )
        if bf_name in exist:
            bf.pk = exist[bf_name].pk
            for mf in model_fields_for_update:
                if getattr(bf, mf, None) != getattr(exist[bf_name], mf, None):
                    update.append(bf)
                    break
        else:
            create.append(bf)

    BitrixField.objects.bulk_update(update, fields=model_fields_for_update)
    BitrixField.objects.bulk_create(create, ignore_conflicts=True)

    if out:
        return BitrixField.objects.filter(integration=integration,
                                          bitrix_type=bitrix_type)


def _get_data(integration, bitrix_type) -> dict:
    method = '.'.join(bitrix_type.entity.split('_') + ['fields'])
    params = {}
    if bitrix_type.entity_type_id:
        params['entityTypeId'] = bitrix_type.entity_type_id
    result = get_api(integration).call(method, params).get('result', {})
    # формат для старых сущностей crm отличается от формата для crm_item
    if 'fields' in result:
        result = result['fields']
    return result
