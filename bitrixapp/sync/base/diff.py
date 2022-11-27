from typing import Type

from oauth_client.models import Integration

from bitrixapp.config import SyncConfig
from bitrixapp.models import BitrixModel, Diff


class DiffMixin:
    config: SyncConfig
    model = Type[BitrixModel]

    def is_save_diff_enabled(self, integration: Integration) -> bool:
        return self.config.save_diff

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
