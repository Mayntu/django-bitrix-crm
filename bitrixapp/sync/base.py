from typing import Tuple, Optional, Type, List

from django.conf import settings
from django.core.exceptions import ValidationError, FieldDoesNotExist
from django.db.models import Model
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.bitrix24 import get_api, Bitrix24
from bitrixapp.config import SyncConfig
from bitrixapp.models import Diff
from bitrixapp.utils import report


class BaseWebhookFieldsSerializer(serializers.Serializer):
    """
    Рассчитан под сущности CRM. Структура:
    ``{'ID': 1}``
    """
    ID = serializers.IntegerField()


class BaseWebhookDataSerializer(serializers.Serializer):
    """
    Рассчитан под сущности CRM. Структура:
    ``{'FIELDS': {'ID': 1}}``
    """
    FIELDS = BaseWebhookFieldsSerializer()


class BaseWebhookSerializer(serializers.Serializer):
    """
    Рассчитан под сущности CRM. Структура:
    ``{'event': 'onSomethingAdd', 'data': {'FIELDS': {'ID': 1}}}``
    """
    event = serializers.CharField()
    data = BaseWebhookDataSerializer()
    # TODO:
    #  ts
    #  auth

    def get_event_uppercase(self) -> str:
        return self.validated_data['event'].upper()

    def get_entity_id(self) -> int:
        return self.validated_data['data']['FIELDS']['ID']


class BaseSync:
    """
    Суть ниженаписанного в разделении процесса синхронизации на этапы.
    Когда необходимо подтянуть все данные с нового портала, запускается метод
    ``from_integration``, который подтягивает данные, передаёт их в цикле в
    ``from_raw_data`` где каждый кусок прогоняется через сериализатор.
    Валидные данные из сериализатора передаются в ``from_valid_data``, где
    происходит создание или обновление записи в базе.
    ``from_webhook`` принимает сигнал с хука, получает данные и передаёт в
    ``from_raw_data``, дальше всё то же самое.
    """
    model: Type[Model]
    serializer: Type[serializers.ModelSerializer]
    webhook_serializer: Type[serializers.Serializer] = BaseWebhookSerializer
    #: ``'crm.contact.list'``, ``'crm.deal.list'``, etc.
    api_method_list: str
    #: ``'crm.contact.get'``, ``'crm.deal.get'``, etc.
    api_method_get: str
    #: множественные поля, такие как PHONE, EMAIL, WEB и IM, не попадают в
    #: выборку при загрузке списка объектов, если только не указать их явно
    multifields: List = []
    #: при совпадении названия вебхука соответствующий объект будет удалён
    deletion_webhook: str = ''

    def __init__(self, config: SyncConfig) -> None:
        super().__init__()
        self.config = config

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[Model, bool]:
        bx_id = valid_data.pop('bx_id')
        instance, created = self.model.objects.update_or_create(
            integration=integration, bx_id=bx_id, defaults=valid_data)
        return instance, created

    def from_raw_data(self, integration: Integration, raw_data: dict,
                      **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        try:
            valid_data = self.clean_raw_data(raw_data)
        except ValidationError as e:
            report('Validation error', level='warning', extra={
                'integration': integration,
                'raw_data': raw_data,
                'synchronizer': self.__class__.__name__,
            })
            return None, None

        old_instance = None
        if self.config.save_diff:
            bx_id = valid_data['bx_id']
            try:
                old_instance = self.model.objects \
                    .get(integration=integration, bx_id=bx_id)
            except self.model.DoesNotExist:
                old_instance = self.model()

        if self.config.save_raw:
            valid_data['raw_data'] = raw_data

        instance, created = self.from_valid_data(
            integration=integration, valid_data=valid_data, **kwargs)

        if self.config.save_diff:
            self.save_diff(old_instance, instance)

        return instance, created

    def from_integration(self, integration: Integration, **kwargs) -> None:
        """
        Принимает необязательный аргумент ``extra_filter`` для дополнительной
        фильтрации. Фильтрация по ``ID`` (кроме ``>ID``) пока не
        поддерживается и может привести к непредсказуемым последствиям.
        """
        api = get_api(integration=integration)
        if self.api_method_list in ['user.get', 'department.get']:
            self.user_department_list_api(integration, api, **kwargs)
        elif self.api_method_list in ['tasks.task.list']:
            self.task_list_api(integration, api, **kwargs)
        elif self.api_method_list.startswith('crm.'):
            if self.api_method_list.endswith('.userfield.list'):
                self.crm_userfield_list_api(integration, api, **kwargs)
            else:
                self.crm_list_api(integration, api, **kwargs)
        else:
            raise NotImplementedError()

    def user_department_list_api(self, integration: Integration,
                                 api: Bitrix24, **kwargs) -> None:
        params = {
            'sort': 'ID',
            'order': 'ASC',
            'start': 0,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', [])
            for raw_data in result:
                self.from_raw_data(integration, raw_data, **kwargs)
            if 'next' in response:
                params['start'] = response['next']
            else:
                break

    def task_list_api(self, integration: Integration,
                      api: Bitrix24, **kwargs) -> None:
        filter_ = {'>ID': 0}
        filter_.update(kwargs.pop('extra_filter', {}))
        params = {
            'order': {'ID': 'ASC'},
            'filter': filter_,
            'select': self.get_fields_to_select(),
            'start': -1,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', {}).get('tasks', [])
            for raw_data in result:
                self.from_raw_data(integration, raw_data, **kwargs)
            if result:
                params['filter']['>ID'] = result[-1]['id']
            else:
                break

    def crm_userfield_list_api(self, integration: Integration,
                               api: Bitrix24, **kwargs) -> None:
        """Поля отдаются без пагинации"""
        params = {
            'order': {'SORT': 'ASC'},
        }
        response = api.call(self.api_method_list, params=params)
        result = response.get('result', [])
        for raw_data in result:
            self.from_raw_data(integration, raw_data, **kwargs)

    def crm_list_api(self, integration: Integration,
                     api: Bitrix24, **kwargs) -> None:
        filter_ = {'>ID': 0}
        filter_.update(kwargs.pop('extra_filter', {}))
        params = {
            'order': {'ID': 'ASC'},
            'filter': filter_,
            'select': self.get_fields_to_select(),
            'start': -1,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', [])
            for raw_data in result:
                self.from_raw_data(integration, raw_data, **kwargs)
            if result:
                params['filter']['>ID'] = result[-1]['ID']
            else:
                break

    def from_webhook(self, integration: Integration, webhook_data: dict,
                     **kwargs) -> None:
        webhook_serializer = self.webhook_serializer(data=webhook_data)
        if not webhook_serializer.is_valid():
            raise ValidationError(str(webhook_serializer.errors))

        event = webhook_serializer.get_event_uppercase()
        entity_id = webhook_serializer.get_entity_id()
        if event == self.deletion_webhook.upper():
            self.handle_deletion(integration=integration,
                                 filter_kwargs={'bx_id': entity_id})
        else:
            self.from_external_id(integration=integration,
                                  external_id=entity_id, **kwargs)

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        """
        Запрашивает из битрикса объект по интеграции и внешнему id
        """
        api = get_api(integration=integration)
        params = {}
        if self.api_method_get == 'sonet_group.get':
            params['FILTER'] = {'ID': external_id}
        elif self.api_method_get == 'tasks.task.get':
            params['taskId'] = external_id
            params['select'] = self.get_fields_to_select()
        else:
            params['ID'] = external_id
        response = api.call(self.api_method_get, params=params)
        result = response.get('result')
        if not result:
            return None, None

        raw_data = result
        if self.api_method_get == 'tasks.task.get':
            raw_data = result.get('task')

        if self.api_method_get == self.api_method_list and \
                isinstance(raw_data, list) and \
                len(raw_data):
            raw_data = raw_data[0]

        if raw_data:
            instance, created = self.from_raw_data(
                integration=integration, raw_data=raw_data, **kwargs)
            return instance, created
        else:
            return None, None

    def from_local(self, integration: Integration, external_id: int
                   ) -> Optional[Model]:
        """
        Ищет в локальной базе объект по интеграции и внешнему id (для моделей,
        построенных на BaseBitrixModel эта пара уникальна)
        """
        try:
            instance = self.model.objects.get(
                integration=integration, bx_id=external_id)
        except self.model.DoesNotExist:
            instance = None
        return instance

    def clean_raw_data(self, raw_data):
        serializer = self.serializer(data=raw_data)
        if not serializer.is_valid():
            # raw_data не трогаем, чтоб была возможность сообщение об ошибке
            # послать со всеми проблемными полями
            refined_data = raw_data.copy()
            for field_name in serializer.errors.keys():
                field = serializer.fields[field_name]
                if not field.required:
                    refined_data.pop(field_name, None)
                elif field.allow_null:
                    refined_data[field_name] = None
                elif getattr(field, 'allow_blank', False):
                    refined_data[field_name] = ''

            serializer = self.serializer(data=refined_data)
            if not serializer.is_valid():
                raise ValidationError(str(serializer.errors))

        return serializer.validated_data.copy()

    def get_related_model(self, field_name: str) -> Optional[Model]:
        try:
            field = self.model._meta.get_field(field_name)
            return field.related_model
        except FieldDoesNotExist:
            return None

    def get_thought_model(self, field_name: str) -> Optional[Model]:
        try:
            field = self.model._meta.get_field(field_name)
            return field.remote_field.through
        except FieldDoesNotExist:
            return None

    def attach_related(self, integration: Integration, instance: Model,
                       field_name: str, entity: str, external_id: int) -> None:
        related_model = self.get_related_model(field_name)
        if not related_model:
            return

        related_object = getattr(instance, field_name, None)
        related_external_id = getattr(related_object, 'bx_id', None)
        if external_id is None:
            if related_object:
                setattr(instance, field_name, None)
                instance.save(update_fields=[field_name])
        else:
            if related_external_id != external_id:
                related_object, _ = get_or_sync(
                    entity=entity, integration=integration,
                    external_id=external_id)
                setattr(instance, field_name, related_object)
                instance.save(update_fields=[field_name])

    def attach_related_many(self, integration: Integration,
                            instance: Model, field_name: str,
                            entity: str, external_ids: List[int]) -> None:
        related_model = self.get_related_model(field_name)
        if not related_model:
            return

        related_objects = []
        for external_id in external_ids:
            related_object, _ = get_or_sync(
                entity=entity, integration=integration,
                external_id=external_id)
            if related_object is not None:
                related_objects.append(related_object)
        getattr(instance, field_name).set(related_objects)

    def get_fields_to_select(self) -> List[str]:
        if self.config.save_raw:
            fields_to_select = ['*', 'UF_*'] + self.multifields
        else:
            fields_to_select = self.serializer.Meta.fields
        return fields_to_select

    def save_diff(self, old_instance: Model,
                  instance: Model) -> Diff:
        valid_data = {}
        raw_data = {}
        for field in self.model._meta.concrete_fields:
            old_value = field.value_from_object(old_instance)
            new_value = field.value_from_object(instance)
            if old_value != new_value:
                if field.name == 'raw_data':
                    for key in (old_value.keys() | new_value.keys()):
                        old = old_value.get(key)
                        new = new_value.get(key)
                        if old != new:
                            raw_data[key] = {'old': old, 'new': new}
                else:
                    valid_data[field.name] = {'old': old_value,
                                              'new': new_value}
        diff = Diff.objects.create(
            content_object=instance, valid_data=valid_data, raw_data=raw_data)
        return diff

    def handle_deletion(self, integration: Integration,
                        filter_kwargs: dict) -> None:
        self.model.objects \
            .filter(integration=integration, **filter_kwargs) \
            .delete()


def get_syncronizer_config(entity: str) -> SyncConfig:
    entity = entity.replace('.', '_').lower()
    syncronizer_config = settings.BITRIXAPP_CONFIG.sync[entity]
    return syncronizer_config


def get_syncronizer(entity: str) -> BaseSync:
    syncronizer_config = get_syncronizer_config(entity)
    syncronizer_class = import_string(syncronizer_config.synchronizer)
    return syncronizer_class(config=syncronizer_config)


def sync_from_integration(entity: str, integration: Integration,
                          **kwargs) -> None:
    syncronizer = get_syncronizer(entity)
    syncronizer.from_integration(integration=integration, **kwargs)


def sync_from_webhook(entity: str, integration: Integration,
                      webhook_data: dict, **kwargs) -> None:
    syncronizer = get_syncronizer(entity)
    syncronizer.from_webhook(integration=integration,
                             webhook_data=webhook_data, **kwargs)


def sync_from_external_id(entity: str, integration: Integration,
                          external_id: int, **kwargs
                          ) -> Tuple[Optional[Model], Optional[bool]]:
    syncronizer = get_syncronizer(entity)
    instance, created = syncronizer.from_external_id(integration=integration,
                                                     external_id=external_id,
                                                     **kwargs)
    return instance, created


def sync_from_local(entity: str, integration: Integration, external_id: int
                    ) -> Optional[Model]:
    syncronizer = get_syncronizer(entity)
    instance = syncronizer.from_local(integration=integration,
                                      external_id=external_id)
    return instance


def get_or_sync(entity: str, integration: Integration, external_id: int,
                **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
    if external_id is None:
        return None, None

    syncronizer = get_syncronizer(entity)
    instance, created = syncronizer.from_local(
        integration=integration, external_id=external_id), False
    if instance is None:
        instance, created = syncronizer.from_external_id(
            integration=integration, external_id=external_id, **kwargs)
    return instance, created
