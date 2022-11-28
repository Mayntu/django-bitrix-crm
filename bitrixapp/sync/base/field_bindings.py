from typing import Iterable

from django.core.exceptions import ValidationError
from oauth_client.models import Integration
from rest_framework import fields as drf_fields

from bitrixapp.models import BaseFieldBinding
from bitrixapp.sync import fields as bitrixapp_fields


class FieldBindingsMixin:
    #: обрабатываемый тип (ключ SyncMapping): crm_deal, crm_item, task и т.п.
    entity: str

    def handle_field_bindings(self, integration: Integration, raw_data: dict,
                              **kwargs) -> dict:
        binded_data = {}

        field_bindings = self.get_field_bindings(integration, **kwargs)
        for fb in field_bindings:
            if fb.bitrix_field.name not in raw_data:
                continue

            raw_value = raw_data[fb.bitrix_field.name]
            value_bindings = fb.value_bindings.all()
            if value_bindings:
                for vb in value_bindings:
                    # привязка идёт по значениям, отдаваемым битриксом,
                    # поэтому есть надежда, что типы будут одинаковыми, но на
                    # всякий случай в преобразовываем строку
                    if str(raw_value) == str(vb.bitrix_value):
                        # FIXME похоже, для таких случаев надо привязывать
                        #  к local_value сам объект
                        related_model = fb.local_field.instance.related_model
                        if related_model:
                            # интеграцию не проверяем, т.к. она уже должна
                            # быть проверена на этапе обработки формы биндинга
                            value = related_model.objects \
                                .filter(id=vb.local_value) \
                                .first()
                        else:
                            value = vb.local_value
                        break
                else:
                    # если биндинги значений есть, но ни одно не совпало,
                    # то пропускаем преобразование этого поля, т.к.
                    # значение всё равно не подойдёт для поля в модели
                    continue
            else:
                try:
                    value = self.clean_field_binding_raw_value(fb, raw_value)
                except ValidationError:
                    continue

            binded_data[fb.local_field.name] = value

        return binded_data

    def get_field_bindings(self, integration: Integration, **kwargs
                           ) -> Iterable[BaseFieldBinding]:
        # для проектов, где модели биндингов только абстрактные
        if not hasattr(self, 'entity') or \
                not hasattr(integration, 'field_bindings'):
            return []

        q = {'bitrix_field__bitrix_type__entity': self.entity}
        if 'entity_type_id' in kwargs:
            q['bitrix_field__bitrix_type__entity_type_id'] = kwargs['entity_type_id']
        field_bindings = integration.field_bindings \
            .filter(**q) \
            .prefetch_related('bitrix_field', 'local_field', 'value_bindings')
        return field_bindings

    def clean_field_binding_raw_value(self, field_binding, raw_value):
        field_type = field_binding.bitrix_field.type
        if field_type in ['integer', 'crm']:
            f = drf_fields.IntegerField()
            value = f.run_validation(raw_value)
        elif field_type == 'double':
            f = drf_fields.DecimalField(max_digits=32, decimal_places=2)
            value = f.run_validation(raw_value)
        elif field_type == 'boolean':
            f = bitrixapp_fields.BooleanField()
            value = f.run_validation(raw_value)
        elif field_type == 'datetime':
            f = bitrixapp_fields.DateTimeField()
            value = f.run_validation(raw_value)
        elif field_type == 'money':
            f = bitrixapp_fields.MoneyField(max_digits=32, decimal_places=2)
            value = f.run_validation(raw_value)
        else:
            f = bitrixapp_fields.CharField()
            value = f.run_validation(raw_value)
        return value
