from typing import Dict, Optional, Tuple
from bitrixapp.bitrix24 import get_api
from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers
from rest_framework.fields import IntegerField

from .base import BaseSync, BaseWebhookFieldsSerializer, BaseWebhookSerializer
from .fields import DateTimeField
from ..models import Task


class SyncTaskSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')
    closedDate = DateTimeField(source='close_datetime', allow_null=True)
    deadline = DateTimeField(allow_null=True)
    parentId = IntegerField()
    createdBy = IntegerField()
    responsibleId = IntegerField(allow_null=True)

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description',
            'closedDate', 'deadline',
            'priority', 'status',
            'createdBy', 'responsibleId'
        ]


class TaskWebhookDataSerializer(serializers.Serializer):
    FIELDS_AFTER = BaseWebhookFieldsSerializer()


class TaskWebhookSerializer(BaseWebhookSerializer):
    data = TaskWebhookDataSerializer()

    def get_entity_id(self) -> int:
        return self.validated_data['data']['FIELDS_AFTER']['ID']


class SyncTask(BaseSync):
    model = Task
    serializer = SyncTaskSerializer
    api_method_list = 'tasks.task.list'
    api_method_get = 'tasks.task.get'
    webhook_serializer = TaskWebhookSerializer

    def from_valid_data(self, integration: Integration, valid_data: Dict
                        ) -> Tuple[models.Model, bool]:
        parent_bx_id = valid_data.pop('')
        created_by_bx_id = valid_data.pop('createdBy')
        responsible_bx_id = valid_data.pop('responsibleId')
        task, task_created = super().from_valid_data(integration, valid_data)
        self.attach_parent(integration, task, parent_bx_id)
        self.attach_creator(integration, task, created_by_bx_id)
        self.attach_responsible(integration, task, responsible_bx_id)
        self.attach_crm_task(integration, task)
        return task, task_created

    def from_integration(self, integration: Integration) -> None:
        # TODO
        super().from_integration(integration)

    def from_external_id(self, integration: Integration, external_id: int
                         ) -> Tuple[Optional[models.Model], Optional[bool]]:
        api = get_api(integration=integration)
        params = {'taskId': external_id,
                  'order': {'ID': 'asc'}}
        response = api.call(self.api_method_get, params=params)
        raw_data = response.get('result')
        if 'task' in raw_data:
            raw_data = raw_data['task']
        if raw_data:
            instance, created = self.from_raw_data(
                integration=integration, raw_data=raw_data)
            return instance, created
        else:
            return None, None

    def attach_parent(self, integration, task, parent_id):
        super().attach_related(
            integration=integration, instance=task, field_name='parent',
            entity='task', external_id=parent_id)

    def attach_creator(self, integration, task, bx_user_id):
        super().attach_related(
            integration=integration, instance=task, field_name='created_by',
            entity='user', external_id=bx_user_id)
    
    def attach_responsible(self, integration, task, bx_user_id):
        super().attach_related(
            integration=integration, instance=task, field_name='responsible',
            entity='user', external_id=bx_user_id)

    def attach_crm_task(integration, task):
        pass
        # TODO
        # response = api.call(
        # 'tasks.task.get',
        # params={'select': ['ID', 'UF_CRM_TASK'],
        #         'order':{'ID':'asc'}})
