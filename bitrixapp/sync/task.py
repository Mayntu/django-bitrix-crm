from typing import Dict, Tuple, List

from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers
from rest_framework.fields import IntegerField

from ..models import Task
from .base import BaseSync, BaseWebhookFieldsSerializer, BaseWebhookSerializer
from .fields import DateTimeField


class SyncTaskSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')
    closedDate = DateTimeField(source='close_datetime', allow_null=True)
    deadline = DateTimeField(allow_null=True)
    parentId = IntegerField(allow_null=True)
    createdBy = IntegerField()
    responsibleId = IntegerField(allow_null=True)
    accomplices = serializers.ListSerializer(
        child=serializers.IntegerField(), required=False)
    ufCrmTask = serializers.ListSerializer(
        child=serializers.CharField(), source='crm_relations', required=False)

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description',
            'closedDate', 'deadline',
            'priority', 'status',
            'parentId', 'createdBy', 'responsibleId', 'accomplices',
            'ufCrmTask',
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

    def get_fields_to_select(self) -> List[str]:
        # эти добрые люди поля для выбора пишут в SCREAMING_SNAKE_CASE а
        # возвращают в camelCase
        return ['*', 'UF_*'] + self.multifields

    def from_valid_data(self, integration: Integration, valid_data: Dict
                        ) -> Tuple[models.Model, bool]:

        parent_bx_id = valid_data.pop('parentId')
        created_by_bx_id = valid_data.pop('createdBy')
        responsible_bx_id = valid_data.pop('responsibleId')
        accomplices = valid_data.pop('accomplices', [])
        crm_relations = valid_data.pop('crm_relations', [])
        task, task_created = super().from_valid_data(integration, valid_data)
        self.attach_parent(integration, task, parent_bx_id)
        self.attach_creator(integration, task, created_by_bx_id)
        self.attach_responsible(integration, task, responsible_bx_id)
        self.attach_accomplices(integration, task, accomplices)
        self.attach_crm_relations(integration, task, crm_relations)
        return task, task_created

    def attach_parent(self, integration, task, parent_id):
        self.attach_related(
            integration=integration, instance=task, field_name='parent',
            entity='task', external_id=parent_id)

    def attach_creator(self, integration, task, bx_user_id):
        self.attach_related(
            integration=integration, instance=task, field_name='created_by',
            entity='user', external_id=bx_user_id)

    def attach_responsible(self, integration, task, bx_user_id):
        self.attach_related(
            integration=integration, instance=task, field_name='responsible',
            entity='user', external_id=bx_user_id)

    def attach_accomplices(self, integration, task, external_ids):
        self.attach_related_many(
            integration=integration, instance=task, field_name='accomplices',
            entity='user', external_ids=external_ids)

    def attach_crm_relations(self, integration, task, crm_relations):
        companies = []
        contacts = []
        deals = []

        for crm_relation in crm_relations:
            entity_codename, external_id = crm_relation.split('_')
            if entity_codename == 'CO':
                companies.append(external_id)
            elif entity_codename == 'C':
                contacts.append(external_id)
            elif entity_codename == 'D':
                deals.append(external_id)

        self.attach_related_many(
            integration=integration, instance=task, field_name='companies',
            entity='crm_company', external_ids=companies)

        self.attach_related_many(
            integration=integration, instance=task, field_name='contacts',
            entity='crm_contact', external_ids=contacts)

        self.attach_related_many(
            integration=integration, instance=task, field_name='deals',
            entity='crm_deal', external_ids=deals)
