from typing import Optional

from django.db.models import QuerySet

from bitrixapp.bitrix24 import get_api
from bitrixapp.choices import BitrixFieldType, EntityType
from bitrixapp.models import BaseBitrixField

__all__ = ['sync_bitrix_fields']


def sync_bitrix_fields(integration, bitrix_type, out=True
                       ) -> Optional[QuerySet[BaseBitrixField]]:
    """
    :param out: Возвращать или нет кверисет с полями
    """
    FieldBinding = integration.field_bindings.model
    BitrixField = integration.bitrix_fields.model

    exist = {
        bf.name: bf for bf in BitrixField.objects.filter(
            integration=integration, bitrix_type=bitrix_type)
    }
    create = []
    update = []

    # TODO удалять отсутствующие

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

    field_bindings_with_value_autogeneration = FieldBinding.objects \
        .filter(bitrix_field__type=BitrixFieldType.ENUMERATION,
                local_field__allow_value_autogeneration=True) \
        .prefetch_related('bitrix_field', 'local_field')
    for field_binding in field_bindings_with_value_autogeneration:
        for item in field_binding.bitrix_field.items:
            try:
                field_binding.get_or_create_local_value(item['ID'])
            except NotImplementedError:
                continue

    if out:
        return BitrixField.objects.filter(integration=integration,
                                          bitrix_type=bitrix_type)


def _get_data(integration, bitrix_type) -> dict:
    entity = bitrix_type.entity
    entity_type_id = bitrix_type.entity_type_id
    if entity == 'crm_smart_invoice':
        entity = 'crm_item'
        entity_type_id = EntityType.SMART_INVOICE

    method = '.'.join(entity.split('_') + ['fields'])
    params = {}
    if entity_type_id:
        params['entityTypeId'] = entity_type_id
    result = get_api(integration).call(method, params).get('result', {})
    # формат для старых сущностей crm отличается от формата для crm_item
    if 'fields' in result:
        result = result['fields']
    return result
