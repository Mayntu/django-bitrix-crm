from typing import Optional, List, Type

from django.core.exceptions import FieldDoesNotExist
from oauth_client.models import Integration

from bitrixapp.models import BitrixModel
from bitrixapp.sync.base.utils import get_or_sync, get_or_sync_status, \
    get_or_sync_measure


class RelationsMixin:
    model: Type[BitrixModel]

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
                            entity: str, external_ids: List[int], 
                            **kwargs) -> None:
        related_model = self.get_related_model(field_name)
        if not related_model:
            return

        related_objects = []
        for external_id in external_ids:
            if isinstance(external_id, str):
                if '_' in external_id:
                    entity_type_id, external_id = external_id.split('_')
                    kwargs['entity_type_id'] = entity_type_id
            related_object, _ = get_or_sync(
                entity=entity, integration=integration,
                external_id=external_id, **kwargs)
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
