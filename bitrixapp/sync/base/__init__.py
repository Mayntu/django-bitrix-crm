from typing import Tuple, Optional, Type, List

from django.conf import settings
from django.core.exceptions import ValidationError, FieldDoesNotExist
from django.utils import timezone
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.config import SyncConfig
from bitrixapp.models import BitrixModel, Diff
from bitrixapp.services import get_entity_id_from_webhook
from bitrixapp.utils import report


# TODO начали появляться сущности со строковым bx_id, подумать над хинтами
#  и конвертацией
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
    model: Type[BitrixModel]
    serializer: Type[serializers.ModelSerializer]
    #: обрабатываемый тип (ключ SyncMapping): crm_deal, crm_item, task и т.п.
    entity: str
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
                        **kwargs) -> Tuple[BitrixModel, bool]:
        # TODO убрать когда sync_datetime переедет в BaseBitrixModel
        try:
            self.model._meta.get_field('sync_datetime')
            valid_data.setdefault('sync_datetime', timezone.now())
        except FieldDoesNotExist:
            pass

        bx_id = valid_data.pop('bx_id')
        instance, created = self.model.objects.update_or_create(
            integration=integration, bx_id=bx_id, defaults=valid_data)
        return instance, created

    def from_raw_data(self, integration: Integration, raw_data: dict,
                      **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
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
        if self.is_save_diff_enabled(integration):
            bx_id = valid_data['bx_id']
            try:
                old_instance = self.model.objects \
                    .get(integration=integration, bx_id=bx_id)
            except self.model.DoesNotExist:
                old_instance = self.model()

        if self.config.save_raw:
            valid_data['raw_data'] = raw_data

        valid_data = self.handle_field_bindings(
            integration=integration, valid_data=valid_data, **kwargs)

        instance, created = self.from_valid_data(
            integration=integration, valid_data=valid_data, **kwargs)

        if self.is_save_diff_enabled(integration):
            self.save_diff(old_instance, instance)

        return instance, created

    def from_integration(self, integration: Integration,
                         **kwargs) -> List[int]:
        """
        Запрашивает из Битрикса все объекты по интеграции. Тип объектов
        определяется в настройках синхронизатора (model и api_method_list).
        Потомки базового синхронизатора могут добавлять возможность
        дополнительной фильтрации запроса к апи через параметр extra_filter
        (передаётся в **kwargs)
        Должен возвратить список id объектов, которые существовали в базе на
        момент запуска синхронизатора, но не были получены по апи. Внимание,
        возвращаемый список можно использовать для очистки только в том случае,
        если синхронизация выполнялась без фильтрации!
        """
        raise NotImplementedError()

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
        """
        Запрашивает из битрикса объект по интеграции и внешнему id
        """
        raise NotImplementedError()

    def from_webhook(self, integration: Integration, event: str,
                     external_id: int, **kwargs) -> None:
        if event.casefold() == self.deletion_webhook.casefold():
            self.handle_deletion(integration=integration,
                                 filter_kwargs={'bx_id': external_id},
                                 **kwargs)
        else:
            self.from_external_id(integration=integration,
                                  external_id=external_id,
                                  **kwargs)

    def from_local(self, integration: Integration, external_id: int
                   ) -> Optional[BitrixModel]:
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

    def is_save_diff_enabled(self, integration: Integration) -> bool:
        return self.config.save_diff

    def clean_raw_data(self, raw_data):
        serializer = self.serializer(data=raw_data)
        if not serializer.is_valid():
            # raw_data не трогаем, чтоб была возможность сообщение об ошибке
            # послать со всеми проблемными полями
            refined_data = raw_data.copy()
            for field_name in serializer.errors.keys():
                if field_name in serializer.fields:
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

    def handle_field_bindings(self, integration: Integration, valid_data: dict,
                              **kwargs) -> dict:
        # для проектов, где модели биндингов только абстрактные
        if not hasattr(self, 'entity') or \
                not hasattr(integration, 'field_bindings'):
            return valid_data

        q = {'bitrix_field__bitrix_type__entity': self.entity}
        if 'entity_type_id' in kwargs:
            q['bitrix_field__bitrix_type__entity_type_id'] = kwargs['entity_type_id']

        field_bindings = integration.field_bindings \
            .filter(**q) \
            .prefetch_related('bitrix_field', 'local_field', 'value_bindings')

        for fb in field_bindings:
            # FIXME работать будет только при наличии save_raw=True
            if fb.bitrix_field.name in valid_data.get('raw_data', {}):
                value = valid_data['raw_data'][fb.bitrix_field.name]
                value_bindings = fb.value_bindings.all()
                if value_bindings:
                    for vb in value_bindings:
                        # FIXME чую потенциальные косяки с приведением типов,
                        #  поэтому пока всё в строки преобразовываем
                        if str(value) == str(vb.bitrix_value):
                            # FIXME похоже, для таких случаев надо привязывать
                            #  к local_value сам объект
                            model = fb.local_field.content_type.model_class()
                            field = model._meta.get_field(fb.local_field.name)
                            related_model = field.related_model
                            if related_model:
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
                # FIXME данные нуждаются в очистке, если они не прошли через
                #  сопоставление значений
                valid_data[fb.local_field.name] = value

        return valid_data

    def get_related_model(self, field_name: str) -> Optional[BitrixModel]:
        try:
            field = self.model._meta.get_field(field_name)
            return field.related_model
        except FieldDoesNotExist:
            return None

    def get_thought_model(self, field_name: str) -> Optional[BitrixModel]:
        try:
            field = self.model._meta.get_field(field_name)
            return field.remote_field.through
        except FieldDoesNotExist:
            return None

    def attach_related(self, integration: Integration, instance: BitrixModel,
                       field_name: str, entity: str, external_id: int,
                       save: bool = True, **kwargs) -> List[str]:
        """
        Возвращает список обновившихся полей
        """
        update_fields = []

        related_model = self.get_related_model(field_name)
        if related_model is None:
            return update_fields

        related_object = getattr(instance, field_name, None)
        related_external_id = getattr(related_object, 'bx_id', None)
        # удалён (0 и '0' обрабатываем в "изменён", т.к. он может указывать
        # на дефолтное значение, например на дефолтную воронку в сделках)
        if external_id in ['', None]:
            if related_object:
                setattr(instance, field_name, None)
                update_fields = [field_name]
        # изменён
        elif external_id != related_external_id:
            related_object, _ = get_or_sync(
                entity=entity, integration=integration,
                external_id=external_id, **kwargs)
            setattr(instance, field_name, related_object)
            update_fields = [field_name]

        if save and update_fields:
            instance.save(update_fields=update_fields)

        return update_fields

    def attach_related_many(self, integration: Integration,
                            instance: BitrixModel, field_name: str,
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

    def attach_related_status(self, integration: Integration, instance: BitrixModel,
                              field_name: str, entity: str, entity_id: str,
                              status_id: str, save: bool = True) -> List[str]:
        update_fields = []

        status_model = self.get_related_model(field_name)
        if status_model is None:
            return update_fields

        related_object = getattr(instance, field_name, None)
        related_status_id = getattr(related_object, 'status_id', None)
        # удалён
        if status_id == '':
            if related_object:
                setattr(instance, field_name, None)
                update_fields = [field_name]
        # изменён
        elif status_id != related_status_id:
            related_object, _ = get_or_sync_status(
                entity=entity, integration=integration,
                entity_id=entity_id, status_id=status_id)
            setattr(instance, field_name, related_object)
            update_fields = [field_name]

        if save and update_fields:
            instance.save(update_fields=update_fields)

        return update_fields

    def attach_related_measure(self, integration: Integration, instance: BitrixModel,
                               field_name: str, entity: str, code: int,
                               save: bool = True, **kwargs) -> List[str]:
        update_fields = []

        related_model = self.get_related_model(field_name)
        if related_model is None:
            return update_fields

        related_object = getattr(instance, field_name, None)
        related_code = getattr(related_object, 'code', None)

        # удалён
        if code in ['', 0, None]:
            if related_object:
                setattr(instance, field_name, None)
                update_fields = [field_name]
        # изменён
        elif code != related_code:
            related_object, _ = get_or_sync_measure(
                entity=entity, integration=integration,
                code=code, **kwargs)
            setattr(instance, field_name, related_object)
            update_fields = [field_name]

        if save and update_fields:
            instance.save(update_fields=update_fields)

        return update_fields

    def get_fields_to_select(self) -> List[str]:
        if self.config.save_raw:
            fields_to_select = ['*', 'UF_*'] + self.multifields
        else:
            fields_to_select = self.serializer.Meta.fields
        return fields_to_select

    def save_diff(self, old_instance: BitrixModel,
                  instance: BitrixModel) -> Diff:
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
                        filter_kwargs: dict, **kwargs) -> None:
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
                          **kwargs) -> List[int]:
    syncronizer = get_syncronizer(entity)
    return syncronizer.from_integration(integration=integration, **kwargs)


def sync_from_webhook(entity: str, integration: Integration, event: str,
                      external_id: int, **kwargs) -> None:
    syncronizer = get_syncronizer(entity)
    syncronizer.from_webhook(integration=integration, event=event,
                             external_id=external_id, **kwargs)


def sync_from_external_id(entity: str, integration: Integration,
                          external_id: int, **kwargs
                          ) -> Tuple[Optional[BitrixModel], Optional[bool]]:
    syncronizer = get_syncronizer(entity)
    instance, created = syncronizer.from_external_id(integration=integration,
                                                     external_id=external_id,
                                                     **kwargs)
    return instance, created


def sync_from_local(entity: str, integration: Integration, external_id: int
                    ) -> Optional[BitrixModel]:
    syncronizer = get_syncronizer(entity)
    instance = syncronizer.from_local(integration=integration,
                                      external_id=external_id)
    return instance


def get_or_sync(entity: str, integration: Integration, external_id: int,
                **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
    if external_id is None:
        return None, None

    syncronizer = get_syncronizer(entity)
    instance, created = syncronizer.from_local(
        integration=integration, external_id=external_id), False
    if instance is None:
        instance, created = syncronizer.from_external_id(
            integration=integration, external_id=external_id, **kwargs)
    return instance, created


def get_or_sync_measure(entity: str, integration: Integration, code: int,
                        **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
    if code is None:
        return None, None

    syncronizer = get_syncronizer(entity)
    measure_model = syncronizer.model
    filter_kwargs = {
        'integration': integration,
        'code': code,
    }

    measure_object = measure_model.objects.filter(**filter_kwargs).first()
    if measure_object:
        return measure_object, False

    return None, None


# TODO возможно стоит сделать универсальный get_or_sync
def get_or_sync_status(entity: str, integration: Integration,
                       entity_id: str, status_id: str,
                       **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
    if (entity_id == '') or (status_id == ''):
        return None, None

    if (':' in status_id) and (entity_id in ['STATUS', 'DEAL_STAGE']):
        return None, None

    if (':' in status_id) and entity_id.startswith('DEAL_STAGE'):
        status_category = status_id.split(':')[0].strip('C')
        entity_category = entity_id.split('DEAL_STAGE_')[-1]
        if status_category != entity_category:
            return None, None  # категория не совпадает

    syncronizer = get_syncronizer(entity)
    status_model = syncronizer.model
    filter_kwargs = {
        'integration': integration,
        'entity_id': entity_id,
        'status_id': status_id,
    }

    status_qs = status_model.objects.filter(**filter_kwargs).order_by('id')

    if len(status_qs) != 1:
        # TODO дергать статусы только для текущего entity_id
        syncronizer.from_integration(integration, **kwargs)
        status_qs = status_model.objects.filter(**filter_kwargs).order_by('id')

    if len(status_qs) != 1:
        report('Cannot attach status', level='warning', extra={
            'status_id': status_id,
            'entity_id': entity_id,
            'statuses': list(
                status_qs.values_list('id', flat=True)),
        })
        return None, None

    return status_qs.first(), False


def sync_offline_webhooks(integration: Integration, data):
    webhooks = {}
    for webhook_data in data['events']:
        entity_id = get_entity_id_from_webhook(webhook_data)
        webhook_ids = webhooks.setdefault(webhook_data['EVENT_NAME'], [])
        webhook_ids.append(entity_id)
    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        external_ids = webhooks.get(webhook_config.event.upper())
        if external_ids:
            extra_filter = {'ID': external_ids}
            sync_from_integration(
                entity=webhook_config.sync_entity,
                integration=integration,
                extra_filter=extra_filter
            )
