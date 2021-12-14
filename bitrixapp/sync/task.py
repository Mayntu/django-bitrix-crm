from typing import Dict, Tuple

from bitrixapp.bitrix24 import get_api
from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers
from rest_framework.fields import IntegerField

from ..models import Task
from .base import (BaseSync, BaseWebhookFieldsSerializer,
                   BaseWebhookSerializer, sync_from_external_id)
from .fields import DateTimeField


class SyncTaskSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')
    closedDate = DateTimeField(source='close_datetime', allow_null=True)
    deadline = DateTimeField(allow_null=True)
    parentId = IntegerField(allow_null=True)
    createdBy = IntegerField()
    responsibleId = IntegerField(allow_null=True)

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description',
            'closedDate', 'deadline',
            'priority', 'status',
            'parentId', 'createdBy', 'responsibleId'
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
    # task_entity_field: {'entity': 'task MTM Field'}
    task_entity_field = {
        'crm_deal': 'deals',
        'crm_contact': 'contacts',
        'crm_company': 'companies'
    }

    def from_valid_data(self, integration: Integration, valid_data: Dict
                        ) -> Tuple[models.Model, bool]:

        parent_bx_id = valid_data.pop('parentId')
        created_by_bx_id = valid_data.pop('createdBy')
        responsible_bx_id = valid_data.pop('responsibleId')
        task, task_created = super().from_valid_data(integration, valid_data)
        self.attach_parent(integration, task, parent_bx_id)
        self.attach_creator(integration, task, created_by_bx_id)
        self.attach_responsible(integration, task, responsible_bx_id)
        self.attach_crm_task(integration, task)
        return task, task_created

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

    def attach_crm_task(self, integration, task):
        task_entities_names = {
            'D': 'crm_deal',
            'C': 'crm_contact',
            'CO': 'crm_company'
        }
        api = get_api(integration=integration)
        response = api.call(
            'tasks.task.get',
            params={'taskId': task.bx_id,
                    'select': ['ID', 'UF_CRM_TASK']})
        raw_data = response.get('result')
        if 'task' in raw_data:
            raw_data = raw_data['task']
        if raw_data: 
            # ['D_8', 'CO_4', 'C_6']
            # TODO  Собирать список всех одинаковых
            #       сущностей и делать групповой запрос
            for crm_info in raw_data['ufCrmTask']:
                entity_name, bx_id = crm_info.split('_')
                entity = task_entities_names.get(entity_name)
                task_field = self.task_entity_field.get(entity)
                if entity and task_field:
                    instance, created = sync_from_external_id(
                        entity=entity, integration=integration,
                        external_id=int(bx_id))
                    if instance:
                        getattr(task, task_field).add(instance)
