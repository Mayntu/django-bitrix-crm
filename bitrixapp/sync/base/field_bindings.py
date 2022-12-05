from typing import Iterable, Type

from django.contrib.contenttypes.models import ContentType
from django.core import exceptions as django_exceptions
from oauth_client.models import Integration
from rest_framework import exceptions as drf_exceptions
from rest_framework import fields as drf_fields

from bitrixapp.models import BaseFieldBinding, BitrixModel
from bitrixapp.sync import fields as bitrixapp_fields


class FieldBindingsMixin:
    #: обрабатываемый тип (ключ SyncMapping): crm_deal, crm_item, task и т.п.
    entity: str
    model: Type[BitrixModel]

    @property
    def content_type(self):
        return ContentType.objects.get_for_model(self.model)

    def handle_field_bindings(self, integration: Integration, raw_data: dict,
                              **kwargs) -> dict:
        binded_data = {}

        field_bindings = self.get_field_bindings(integration, **kwargs)
        for fb in field_bindings:
            if fb.bitrix_field.name not in raw_data:
                continue

            raw_value = raw_data[fb.bitrix_field.name]
            if fb.local_field.allow_value_binding or \
                    fb.local_field.allow_value_autogeneration:
                for vb in fb.value_bindings.all():
                    # привязка идёт по значениям, отдаваемым битриксом,
                    # поэтому есть надежда, что типы будут одинаковыми, но на
                    # всякий случай преобразовываем в строку
                    if str(raw_value) == str(vb.bitrix_value):
                        # TODO возможно стоит перенести в синхронизатор
                        value = fb.transform_local_value(vb.local_value)
                        break
                else:
                    # если подходящее значение не нашлось, то пробуем
                    # сгенерировать его; если генерация отключена или не
                    # удалась, пропускаем, т.к. нет смысла пытаться сохранить
                    # значение в текущем виде, потому что оно для этого не
                    # предназначено
                    if fb.local_field.allow_value_autogeneration:
                        try:
                            # TODO возможно стоит перенести в синхронизатор
                            value = fb.get_or_create_local_value(raw_value)
                        except NotImplementedError as e:
                            continue
                    else:
                        continue
            else:
                try:
                    # TODO возможно стоит перенести в модель
                    value = self.clean_field_binding_raw_value(fb, raw_value)
                except (django_exceptions.ValidationError,
                        drf_exceptions.ValidationError) as e:
                    continue

            # если поле принадлежит модели, используемой в синхронизаторе,
            # то добавляем его напрямую, если нет, то используем префикс,
            # чтобы не было пересечений; предполагается, что потом в
            # from_valid_data эти данные будут убраны из valid_data и
            # обработаны отдельно
            if fb.local_field.content_type == self.content_type:
                binded_data[fb.local_field.name] = value
            else:
                # в данном случае key будет кортежем вида ('myapp', 'mymodel')
                key = fb.local_field.content_type.natural_key()
                binded_data.setdefault(key, {})
                binded_data[key][fb.local_field.name] = value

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
        # TODO для полей типа crm надо сохранять настройки, вынимать оттуда
        #  тип связанной сущности и get_or_sync-ать её
        field_type = field_binding.bitrix_field.type
        if field_type == 'integer':
            f = drf_fields.IntegerField()
            value = f.run_validation(raw_value)
        elif field_type == 'crm':
            # может приходить 10, а может D_10
            f = drf_fields.IntegerField()
            value = f.run_validation(str(raw_value).split('_')[-1])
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
        elif field_type == 'file':
            f = drf_fields.JSONField()
            value = f.run_validation(raw_value)
        else:
            f = bitrixapp_fields.CharField()
            value = f.run_validation(raw_value)
        return value
