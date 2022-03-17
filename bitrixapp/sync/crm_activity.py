from typing import Dict, Tuple, List, Optional

from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers

from . import get_or_sync
from .api_mixins import CrmApiMixin
from .base import BaseSync
from ..bitrix24 import get_api
from ..choices import OwnerType
from .fields import CharField, DateTimeField
from ..models import Company, Contact, CrmActivity


class SyncCrmActivitySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id', allow_null=True)
    OWNER_ID = serializers.IntegerField(source='owner_id', allow_null=True)
    OWNER_TYPE_ID = CharField(source='owner_type_id', allow_blank=True)
    TYPE_ID = CharField(source='type_id', allow_blank=True)
    SUBJECT = CharField(source='subject', allow_blank=True)
    CREATED = DateTimeField(source='created', allow_null=True)
    START_TIME = DateTimeField(source='start_time', allow_null=True)
    DEADLINE = DateTimeField(source='deadline', allow_null=True)
    END_TIME = DateTimeField(source='end_time', allow_null=True)
    LAST_UPDATED = DateTimeField(source='last_updated', allow_null=True)
    COMPLETED = CharField(source='completed', allow_blank=True)
    PRIORITY = CharField(source='priority', allow_blank=True)
    DESCRIPTION = CharField(source='description', allow_blank=True)
    DESCRIPTION_TYPE = CharField(source='description_type', allow_blank=True)
    DIRECTION = CharField(source='direction', allow_blank=True)
    STATUS = CharField(source='status', allow_blank=True)
    PROVIDER_ID = CharField(source='provider_id', allow_blank=True)
    PROVIDER_TYPE_ID = CharField(source='provider_type_id', allow_blank=True)
    NOTIFY_TYPE = CharField(source='notify_type', allow_blank=True)
    NOTIFY_VALUE = CharField(source='notify_value', allow_blank=True)

    AUTHOR_ID = serializers.IntegerField(
        source='author.bx_id', allow_null=True)
    EDITOR_ID = serializers.IntegerField(
        source='editor.bx_id', allow_null=True)
    RESPONSIBLE_ID = serializers.IntegerField(
        source='responsible.bx_id', allow_null=True)

    class Meta:
        model = CrmActivity
        fields = [
            'ID', 'OWNER_ID', 'OWNER_TYPE_ID', 'TYPE_ID', 'SUBJECT', 'CREATED',
            'START_TIME', 'DEADLINE', 'END_TIME', 'LAST_UPDATED', 'COMPLETED',
            'PRIORITY','DESCRIPTION', 'DESCRIPTION_TYPE', 'DIRECTION', 'STATUS',
            'PROVIDER_ID', 'PROVIDER_TYPE_ID', 'NOTIFY_TYPE', 'NOTIFY_VALUE',
            'AUTHOR_ID', 'EDITOR_ID', 'RESPONSIBLE_ID'
        ]


class SyncActivityCompanySerializer(serializers.ModelSerializer):
    ENTITY_ID = serializers.IntegerField(source='bx_id')

    class Meta:
        model = Company
        fields = ['ENTITY_ID']


class SyncActivityContactSerializer(serializers.ModelSerializer):
    ENTITY_ID = serializers.IntegerField(source='bx_id')

    class Meta:
        model = Contact
        fields = ['ENTITY_ID']


class SyncCrmActivity(CrmApiMixin, BaseSync):
    model = CrmActivity
    serializer = SyncCrmActivitySerializer
    api_method_list = 'crm.activity.list'
    api_method_get = 'crm.activity.get'

    def from_valid_data(self, integration: Integration, valid_data: Dict,
                        **kwargs) -> Tuple[models.Model, bool]:        
        author_external_id = valid_data.pop('author', {}).get('bx_id')
        editor_external_id = valid_data.pop('editor', {}).get('bx_id')
        responsible_external_id = valid_data.pop('responsible', {}).get('bx_id')
        owner_id = valid_data.get('owner_id', '')

        activity, activity_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        update_fields = []
        update_fields += self.attach_author(
            integration, activity, author_external_id, save=False)
        update_fields += self.attach_editor(
            integration, activity, editor_external_id, save=False)
        update_fields += self.attach_responsible(
            integration, activity, responsible_external_id, save=False)
        update_fields += self.attach_owner(
            integration, activity, owner_id, save=False)
        update_fields += self.attach_communication(
            integration, activity, save=False)

        if update_fields:
            activity.save(update_fields=update_fields)

        return activity, activity_created

    def attach_author(self, integration: Integration, activity: CrmActivity,
                      author_external_id: int, save: bool = True) -> List[str]:
        return self.attach_related(
            integration=integration, instance=activity, field_name='author',
            entity='user', external_id=author_external_id, save=save)
    
    def attach_editor(self, integration: Integration, activity: CrmActivity,
                      editor_external_id: int, save: bool = True) -> List[str]:
        return self.attach_related(
            integration=integration, instance=activity, field_name='editor',
            entity='user', external_id=editor_external_id, save=save)

    def attach_responsible(self, integration: Integration,
                           activity: CrmActivity,
                           responsible_external_id: int,
                           save: bool = True) -> List[str]:
        return self.attach_related(
            integration=integration, instance=activity,
            field_name='responsible', entity='user',
            external_id=responsible_external_id, save=save)

    def attach_owner(self, integration: Integration, activity: CrmActivity,
                     owner_id: int, save: bool = True) -> List[str]:
        field_name = ''
        entity = ''
        if activity.owner_type_id == OwnerType.LEAD:
            field_name = 'lead'
            entity = 'crm.lead'
        elif activity.owner_type_id == OwnerType.DEAL:
            field_name = 'deal'
            entity = 'crm.deal'
        elif activity.owner_type_id == OwnerType.CONTACT:
            field_name = 'contact'
            entity = 'crm.contact'
        elif activity.owner_type_id == OwnerType.COMPANY:
            field_name = 'company'
            entity = 'crm.company'
        return self.attach_related(
            integration=integration, instance=activity, field_name=field_name,
            entity=entity, external_id=owner_id, save=save)

    def attach_communication(self, integration: Integration,
                             activity: CrmActivity,
                             save: bool = True) -> List[str]:
        update_fields = []

        api = get_api(integration=integration)
        response = api.call('crm.activity.list', params={
            'filter': {'=ID': activity.bx_id}, 'select': ['COMMUNICATIONS']})

        try:
            communications = response \
                .get('result', [])[0].get('COMMUNICATIONS', [])
        except IndexError:
            return update_fields

        if not communications:
            # если COMMUNICATIONS это пустой список - точка очистка полей
            setattr(activity, 'communication_contact', None)
            setattr(activity, 'communication_company', None)

        for raw_data in communications:
            # сommunication contact -> entity_type_id = 3
            if raw_data['ENTITY_TYPE_ID'] == '3':
                serializer = SyncActivityContactSerializer(data=raw_data)
                if serializer.is_valid():
                    # очистка смежного поля (либо контакт, либо компания)
                    setattr(activity, 'communication_company', None)
                    self.set_instance_attr(
                        integration=integration, serializer=serializer,
                        instance=activity, entity='crm.contact',
                        field_name='communication_contact')

            # сommunication company -> entity_type_id = 4
            elif raw_data['ENTITY_TYPE_ID'] == '4':
                serializer = SyncActivityCompanySerializer(data=raw_data)
                if serializer.is_valid():
                    # очистка смежного поля (либо контакт, либо компания)
                    setattr(activity, 'communication_contact', None)
                    self.set_instance_attr(
                        integration=integration, serializer=serializer,
                        instance=activity, entity='crm.company',
                        field_name='communication_company')
        update_fields = [
            'communication_contact', 'communication_company']
        return update_fields

    def set_instance_attr(self, integration, serializer,
                          instance, entity, field_name):  
        entity_bx_id = serializer.validated_data.get('bx_id', '')
        instance_object, _ = get_or_sync(
            entity=entity, integration=integration,
            external_id=entity_bx_id)
        if instance_object is not None:
            setattr(instance, field_name, instance_object)
