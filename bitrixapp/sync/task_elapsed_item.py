from datetime import timedelta
from typing import Tuple, Optional, List

from django.db.models import Model
from django.utils import timezone
from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync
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
                        **kwargs) -> Tuple[Model, bool]:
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

    def from_integration(self, integration: Integration, **kwargs) -> None:
        api = get_api(integration)
        period = kwargs.pop('period', None)
        if period == 'year':
            threshold = timezone.now() - timedelta(days=366)
            filter_ = {'>=CREATED_DATE': threshold.isoformat()}
        elif period == 'month':
            threshold = timezone.now() - timedelta(days=31)
            filter_ = {'>=CREATED_DATE': threshold.isoformat()}
        elif period == 'day':
            threshold = timezone.now() - timedelta(days=1)
            filter_ = {'>=CREATED_DATE': threshold.isoformat()}
        elif period == 'hour':
            threshold = timezone.now() - timedelta(hours=1)
            filter_ = {'>=CREATED_DATE': threshold.isoformat()}
        elif period == 'quarter':
            threshold = timezone.now() - timedelta(minutes=15)
            filter_ = {'>=CREATED_DATE': threshold.isoformat()}
        else:
            filter_ = {}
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
                self.from_raw_data(integration, raw_data, **kwargs)
            if 'next' in response:
                params['PARAMS']['NAV_PARAMS']['iNumPage'] += 1
            else:
                break

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        raise NotImplementedError()
