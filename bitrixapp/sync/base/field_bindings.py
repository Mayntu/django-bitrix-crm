import functools
import json
from typing import Iterable, Any

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core import exceptions as django_exceptions
from django.db import models
from oauth_client.models import Integration
from rest_framework import exceptions as drf_exceptions
from rest_framework import fields as drf_fields

from bitrixapp.choices import BitrixFieldType
from bitrixapp.exceptions import SynchronizerNotConfigured
from bitrixapp.models import BaseFieldBinding, BitrixModel
from bitrixapp.sync import fields as bitrixapp_fields
from bitrixapp.sync.base.utils import get_synchronizer, get_or_sync


class FieldBindingsMixin:
    model: type[BitrixModel]

    @functools.cached_property
    def entity(self):
        """
        Обрабатываемый тип (ключ SyncMapping): crm_deal, crm_item, task и т.п.
        """
        ref = f'{self.__class__.__module__}.{self.__class__.__qualname__}'
        for k, v in settings.BITRIXAPP_CONFIG.sync.items():
            if v.synchronizer == ref:
                return k
        return ''

    @property
    def content_type(self):
        return ContentType.objects.get_for_model(self.model)

    def handle_field_bindings(self, integration: Integration, raw_data: dict,
                              *, fast: bool = False, **kwargs) -> dict:
        """
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        """
        bound_data = {}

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
                            value = fb.get_or_create_local_value(raw_value)
                        except NotImplementedError as e:
                            continue
                    else:
                        continue
            else:
                try:
                    value = self.clean_field_binding_raw_value(
                        integration, fb, raw_value)
                    value = self.populate_field_binding_value(
                        integration, fb, value, raw_value, fast=fast)
                except (NotImplementedError,
                        django_exceptions.ValidationError,
                        drf_exceptions.ValidationError,
                        SynchronizerNotConfigured) as e:
                    continue

            bound_data = self.add_field_binding_value_to_bound_data(
                integration, bound_data, fb, value)

        return bound_data

    def get_field_bindings(self, integration: Integration, **kwargs
                           ) -> Iterable[BaseFieldBinding]:
        # для проектов, где модели биндингов только абстрактные
        if not self.entity or not hasattr(integration, 'field_bindings'):
            return []

        q = {'bitrix_field__bitrix_type__entity': self.entity}
        if 'entity_type_id' in kwargs:
            q['bitrix_field__bitrix_type__entity_type_id'] = kwargs['entity_type_id']
        field_bindings = integration.field_bindings \
            .filter(**q) \
            .prefetch_related('bitrix_field', 'local_field__content_type',
                              'value_bindings')
        return field_bindings

    def clean_field_binding_raw_value(self, integration, field_binding,
                                      raw_value, **kwargs):
        """
        Прогоняет сырые значения через run_validation соответствующих полей
        DRF, превращая их в питоновские примитивы
        """
        T = BitrixFieldType
        bitrix_type = field_binding.bitrix_field.type
        if bitrix_type == T.INTEGER:
            f = drf_fields.IntegerField()
            value = f.run_validation(raw_value)
        elif bitrix_type in [T.CRM, T.CRM_ENTITY]:
            # может приходить 10, а может D_10
            f = drf_fields.IntegerField()
            value = f.run_validation(str(raw_value).split('_')[-1])
        elif bitrix_type == T.DOUBLE:
            f = drf_fields.DecimalField(max_digits=32, decimal_places=2)
            value = f.run_validation(raw_value)
        elif bitrix_type in [T.CHAR, T.BOOLEAN]:
            f = bitrixapp_fields.BooleanField()
            value = f.run_validation(raw_value)
        elif bitrix_type == T.DATE:
            f = bitrixapp_fields.DateField()
            value = f.run_validation(raw_value)
        elif bitrix_type == T.DATETIME:
            f = bitrixapp_fields.DateTimeField()
            value = f.run_validation(raw_value)
        elif bitrix_type == T.MONEY:
            f = bitrixapp_fields.MoneyField(max_digits=32, decimal_places=2)
            value = f.run_validation(raw_value)
        elif bitrix_type == T.FILE:
            f = drf_fields.JSONField()
            value = f.run_validation(raw_value)
        elif bitrix_type in [T.EMPLOYEE, T.USER]:
            f = drf_fields.IntegerField()
            value = f.run_validation(raw_value)
        else:
            f = bitrixapp_fields.CharField()
            value = f.run_validation(raw_value)
        return value

    def populate_field_binding_value(self, integration, field_binding,
                                     value, raw_value, *, fast: bool = False,
                                     **kwargs):
        """
        Для fk, o2o и виртуальных полей пробует превратить примитивное
        значение (число/строку) в объект.
        Для json полей пробует распарсить строку.
        :param fast: Параметр вызывает NotImplementedError, если для
                     превращения примитива в объект требуется выполнение
                     запросов в базу или апи. Благодаря этому обработка поля
                     корректно пропускается (см. ``handle_field_bindings``).
        """
        T = BitrixFieldType
        bitrix_field = field_binding.bitrix_field
        local_field = field_binding.local_field

        if isinstance(local_field.instance, (models.ForeignKey, type(None))):
            if fast:
                raise NotImplementedError()

            sync_kwargs = {'integration': integration, 'bx_id': value}

            if bitrix_field.type in [T.CRM, T.CRM_ENTITY]:

                # ориентируемся прежде всего на значение
                if isinstance(raw_value, str) and '_' in raw_value:
                    if raw_value.startswith('CO_'):
                        sync_kwargs['entity'] = 'crm_company'
                    elif raw_value.startswith('C_'):
                        sync_kwargs['entity'] = 'crm_contact'
                    elif raw_value.startswith('D_'):
                        sync_kwargs['entity'] = 'crm_deal'
                    elif raw_value.startswith('L_'):
                        sync_kwargs['entity'] = 'crm_lead'
                    else:
                        raise NotImplementedError()

                # дефолтные поля смарт процессов
                elif bitrix_field.name.startswith('parentId'):
                    parent_id = bitrix_field.name.removeprefix('parentId')
                    if parent_id == '1':
                        sync_kwargs['entity'] = 'crm_lead'
                    elif parent_id == '2':
                        sync_kwargs['entity'] = 'crm_deal'
                    elif parent_id == '3':
                        sync_kwargs['entity'] = 'crm_contact'
                    elif parent_id == '4':
                        sync_kwargs['entity'] = 'crm_company'
                    else:
                        raise NotImplementedError()

                # а потом уже на настройки (если пришло значение без префикса,
                # то скорее всего поле в Битриксе поддерживает только один тип
                # сущности, пробуем определить его)
                else:
                    entity_types = [
                        f'crm_{k.lower()}'
                        for k, v in bitrix_field.settings.items()
                        if k in [
                            'LEAD', 'CONTACT', 'COMPANY', 'DEAL'
                        ] and v == 'Y'
                    ]
                    if len(entity_types) == 1:
                        sync_kwargs['entity'] = entity_types[0]
                    else:
                        # иногда бывает, что поддерживается несколько типов, но
                        # значение приходит без префикса, поэтому невозможно
                        # понять, что это
                        raise NotImplementedError()

            elif bitrix_field.type == T.CRM_COMPANY:
                sync_kwargs['entity'] = 'crm_company'

            elif bitrix_field.type == T.CRM_CONTACT:
                sync_kwargs['entity'] = 'crm_contact'

            elif bitrix_field.type == T.CRM_LEAD:
                sync_kwargs['entity'] = 'crm_lead'

            elif bitrix_field.type in [T.EMPLOYEE, T.USER]:
                sync_kwargs['entity'] = 'user'

            elif bitrix_field.type == T.CRM_STATUS:
                sync_kwargs['entity'] = 'crm_status'
                sync_kwargs['entity_id'] = bitrix_field.status_entity_id
                sync_kwargs['status_id'] = value
                del sync_kwargs['bx_id']

            else:
                raise NotImplementedError()

            # для fk можем убедиться, что определили тип правильно
            if isinstance(local_field.instance, models.ForeignKey):
                expectation = local_field.instance.related_model
                reality = get_synchronizer(sync_kwargs['entity']).model
                if expectation != reality:
                    raise django_exceptions.ValidationError('Wrong field type')

            return get_or_sync(**sync_kwargs)[0]

        if isinstance(local_field.instance, models.JSONField):
            if isinstance(value, str):
                try:
                    return json.loads(value)
                except (TypeError, json.JSONDecodeError):
                    raise django_exceptions.ValidationError('Cannot load JSON')

        return value

    def add_field_binding_value_to_bound_data(self,
                                              integration: Integration,
                                              bound_data: dict,
                                              field_binding: BaseFieldBinding,
                                              value: Any) -> dict:
        """
        Если поле принадлежит модели, используемой в этом синхронизаторе, то
        добавляем его напрямую, если нет, то используем префикс, чтобы не было
        пересечений (предполагается, что потом в методе from_valid_data такие
        данные будут убраны из valid_data и обработаны отдельно).

        На момент написания комментария привязки не проверяются на
        уникальность, т.е. возможна привязка нескольких битриксовских полей к
        одному локальному полю (и наоборот, но здесь это роли не играет).
        В случае дублирования привязок в итоговый словарь попадёт только
        значение битриксовского поля, обработанного последним. Переопределите
        метод, если это поведение вам не подходит.
        """
        if field_binding.local_field.content_type == self.content_type:
            bound_data[field_binding.local_field.name] = value
        else:
            # в данном случае prefix будет кортежем вида ('myapp', 'mymodel')
            prefix = field_binding.local_field.content_type.natural_key()
            bound_data.setdefault(prefix, {})
            bound_data[prefix][field_binding.local_field.name] = value
        return bound_data

    def get_binded_fields_to_select(self, integration: Integration
                                    ) -> list[str]:
        return [fb.bitrix_field.name
                for fb in self.get_field_bindings(integration)]
