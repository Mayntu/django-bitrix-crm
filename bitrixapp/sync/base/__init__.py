import logging
from typing import Optional

from django.core.exceptions import ValidationError, FieldDoesNotExist
from django.utils import timezone
from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.config import SyncConfig
from bitrixapp.models import BitrixModel
from bitrixapp.sync.base.diff import DiffMixin
from bitrixapp.sync.base.field_bindings import FieldBindingsMixin
from bitrixapp.sync.base.relations import RelationsMixin
from bitrixapp.sync.base.utils import *
from bitrixapp.utils import non_blocking_update_or_create

logger = logging.getLogger(__name__)


# TODO начали появляться сущности со строковым bx_id, подумать над хинтами
#  и конвертацией
class BaseSync(DiffMixin, FieldBindingsMixin, RelationsMixin):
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
    config: SyncConfig
    model: type[BitrixModel]
    serializer: type[serializers.ModelSerializer]
    #: обрабатываемый тип (ключ SyncMapping): crm_deal, crm_item, task и т.п.
    entity: str
    #: ``'crm.contact.list'``, ``'crm.deal.list'``, etc.
    api_method_list: str
    #: ``'crm.contact.get'``, ``'crm.deal.get'``, etc.
    api_method_get: str
    #: множественные поля, такие как PHONE, EMAIL, WEB и IM, не попадают в
    #: выборку при загрузке списка объектов, если только не указать их явно
    multifields: list = []
    #: при совпадении названия вебхука соответствующий объект будет удалён
    deletion_webhook: str = ''

    def __init__(self, config: SyncConfig) -> None:
        super().__init__()
        self.config = config

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        """
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        """
        valid_data['integration'] = integration

        # на всякий случай проверяем, не осталось ли данных, полученных при
        # обработке биндингов другой модели, и удаляем их, чтобы
        # update_or_create не упал
        for k in list(valid_data.keys()):
            if isinstance(k, tuple):
                del valid_data[k]

        # TODO убрать когда sync_datetime переедет в BaseBitrixModel
        try:
            self.model._meta.get_field('sync_datetime')
            valid_data.setdefault('sync_datetime', timezone.now())
        except FieldDoesNotExist:
            pass

        unique_data = self.get_unique_data(valid_data)

        instance, created = non_blocking_update_or_create(
            self.model.objects, defaults=valid_data, **unique_data)
        return instance, created

    def from_raw_data(self, integration: Integration, raw_data: dict, *,
                      fast: bool = False, **kwargs
                      ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        """
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        """
        try:
            valid_data = self.clean_raw_data(raw_data)
        except ValidationError as e:
            logger.warning('Validation error', exc_info=True, extra={
                'integration': integration,
                'raw_data': raw_data,
                'synchronizer': self.__class__.__name__,
                'exception': e,
            })
            return None, None

        valid_data['integration'] = integration

        bound_data = self.handle_field_bindings(
            integration=integration, raw_data=raw_data, fast=fast, **kwargs)
        valid_data.update(bound_data)

        old_instance = None
        if self.is_save_diff_enabled(integration):
            unique_data = self.get_unique_data(valid_data, pop=False)
            try:
                old_instance = self.model.objects.get(**unique_data)
            except self.model.DoesNotExist:
                old_instance = self.model()

        if self.config.save_raw:
            valid_data['raw_data'] = raw_data

        instance, created = self.from_valid_data(
            integration=integration, valid_data=valid_data, fast=fast,
            **kwargs)

        if self.is_save_diff_enabled(integration):
            self.save_diff(old_instance, instance)

        return instance, created

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        """
        Запрашивает из Битрикса все объекты по интеграции. Тип объектов
        определяется в настройках синхронизатора (model и api_method_list).
        :param integration: Интеграция.
        :param extra_filter: Потомки базового синхронизатора могут добавлять
                             возможность дополнительной фильтрации запроса к
                             апи через этот параметр.
        :param return_synced_ids: При указании этой опции метод должен
                                  возвратить список id синхронизированных
                                  объектов (без опции возвращается список id
                                  несинхронизированных объектов).
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        :param kwargs: Прочие аргументы.
        :returns: Если не указан параметр ``return_synced_ids``, то метод
                  должен возвратить список id объектов, которые существовали
                  в базе на момент запуска синхронизатора, но не были получены
                  по апи. Внимание, возвращаемый список можно использовать для
                  очистки только в том случае, если синхронизация выполнялась
                  без фильтрации! См. ``extra_filter`` и ``return_synced_ids``.
        """
        raise NotImplementedError()

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        """
        Запрашивает из битрикса объект по интеграции и внешнему id.
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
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

    def from_local(self, integration: Integration, external_id: int,
                   **kwargs) -> Optional[BitrixModel]:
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

    def clean_raw_data(self, raw_data) -> dict:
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

    def get_fields_to_select(self, integration: Integration) -> list[str]:
        if self.config.save_raw:
            fields_to_select = ['*', 'UF_*'] + self.multifields
        else:
            fields_to_select = self.serializer.Meta.fields.copy()
        return list(set(fields_to_select) |
                    set(self.get_binded_fields_to_select(integration)))

    def get_unique_data(self, valid_data, pop=True):
        # у unique_together два синтаксиса: [['f1', 'f2']] и ['f1', 'f2']
        unique_fields = self.model._meta.unique_together[0]
        if not isinstance(unique_fields, (list, tuple)):
            unique_fields = self.model._meta.unique_together
        unique_data = {}
        for unique_field in unique_fields:
            if pop:
                unique_data[unique_field] = valid_data.pop(unique_field)
            else:
                unique_data[unique_field] = valid_data[unique_field]
        return unique_data

    def handle_deletion(self, integration: Integration,
                        filter_kwargs: dict, **kwargs) -> None:
        if not filter_kwargs:
            raise ValidationError('filter_kwargs can not be empty')

        self.model.objects \
            .filter(integration=integration, **filter_kwargs) \
            .delete()
