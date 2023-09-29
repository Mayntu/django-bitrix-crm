from contextlib import suppress
from typing import Tuple, Optional, List

from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync, BitrixModel
from .fields import CharField
from ..bitrix24 import get_api
from ..models import TaskElapsedItem


class SyncTaskElapsedItemSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TASK_ID = serializers.IntegerField(source='task.bx_id')
    USER_ID = serializers.IntegerField(source='user.bx_id')
    COMMENT_TEXT = CharField(source='comment_text', allow_blank=True)
    SECONDS = serializers.IntegerField(source='seconds')
    MINUTES = serializers.IntegerField(source='minutes')
    SOURCE = serializers.IntegerField(source='source')
    CREATED_DATE = serializers.DateTimeField(source='created_date')
    DATE_START = serializers.DateTimeField(source='date_start')
    DATE_STOP = serializers.DateTimeField(source='date_stop')

    class Meta:
        model = TaskElapsedItem
        fields = [
            'ID', 'TASK_ID', 'USER_ID', 'COMMENT_TEXT', 'SECONDS', 'MINUTES',
            'SOURCE', 'CREATED_DATE', 'DATE_START', 'DATE_STOP',
        ]


class SyncTaskElapsedItem(BaseSync):
    model = TaskElapsedItem
    serializer = SyncTaskElapsedItemSerializer
    api_method_list = 'task.elapseditem.getlist'
    api_method_get = 'task.elapseditem.get'

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[BitrixModel, bool]:
        task_bx_id = valid_data.pop('task', {}).get('bx_id')
        user_bx_id = valid_data.pop('user', {}).get('bx_id')

        task_elapsed_item, task_elapsed_item_created = \
            super().from_valid_data(integration, valid_data, **kwargs)

        update_fields = []
        update_fields += self.attach_task(
            integration, task_elapsed_item, task_bx_id, save=False)
        update_fields += self.attach_user(
            integration, task_elapsed_item, user_bx_id, save=False)
        if update_fields:
            task_elapsed_item.save(update_fields=update_fields)

        return task_elapsed_item, task_elapsed_item_created

    def attach_task(self, integration: Integration,
                    task_elapsed_item: TaskElapsedItem, task_bx_id: int,
                    save: bool = True) -> List[str]:
        return self.attach_related(
            integration=integration, instance=task_elapsed_item,
            field_name='task', entity='task', external_id=task_bx_id,
            save=save)

    def attach_user(self, integration: Integration,
                    task_elapsed_item: TaskElapsedItem, user_bx_id: int,
                    save: bool = True) -> List[str]:
        return self.attach_related(
            integration=integration, instance=task_elapsed_item,
            field_name='user', entity='user', external_id=user_bx_id,
            save=save)

    def from_integration(self, integration: Integration,
                         **kwargs) -> List[int]:
        return_synced_ids = kwargs.pop('return_synced_ids', False)
        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration)
                           .values_list('id', flat=True))

        api = get_api(integration)
        filter_ = {}
        filter_.update(kwargs.pop('extra_filter', {}))
        params = {
            'ORDER': {'ID': 'asc'},
            'FILTER': filter_,
            'SELECT': ['*'],
            'PARAMS': {
                'NAV_PARAMS': {
                    'nPageSize': 50,
                    'iNumPage': 1,
                }
            }
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', [])
            for raw_data in result:
                instance, created = self.from_raw_data(integration, raw_data, **kwargs)
                with suppress(ValueError, AttributeError):
                    if return_synced_ids:
                        id_list.append(instance.id)
                    else:
                        id_list.remove(instance.id)
            if 'next' in response:
                params['PARAMS']['NAV_PARAMS']['iNumPage'] += 1
            else:
                break

        return id_list

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
        raise NotImplementedError()
