from typing import Dict, Tuple, List, Optional

from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from ..choices import OwnerType
from .fields import BooleanField, CharField, DateTimeField
from ..models import Company, Contact, CrmActivity, Lead


class SyncCrmActivitySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(
        source='bx_id', allow_null=True, required=False)
    OWNER_ID = serializers.IntegerField(
        source='owner_id', allow_null=True, required=False)
    OWNER_TYPE_ID = serializers.IntegerField(
        source='owner_type_id', allow_null=True, required=False)
    # Обязательное
    TYPE_ID = serializers.IntegerField(
        source='type_id', allow_null=True)
    # Обязательное
    SUBJECT = CharField(
        source='subject', allow_blank=True)
    CREATED = DateTimeField(
        source='created', allow_null=True, required=False)
    START_TIME = DateTimeField(
        source='start_time', allow_null=True, required=False)
    DEADLINE = DateTimeField(
        source='deadline', allow_null=True, required=False)
    END_TIME = DateTimeField(
        source='end_time', allow_null=True, required=False)
    LAST_UPDATED = DateTimeField(
        source='last_updated', allow_null=True, required=False)
    COMPLETED = BooleanField(
        source='completed', required=False)
    PRIORITY = serializers.IntegerField(
        source='priority', allow_null=True, required=False)
    DESCRIPTION = serializers.IntegerField(
        source='description', allow_null=True, required=False)
    DESCRIPTION_TYPE = serializers.IntegerField(
        source='description_type', allow_null=True, required=False)
    DIRECTION = CharField(
        source='direction', allow_blank=True, required=False)
    STATUS = serializers.IntegerField(
        source='status', allow_null=True, required=False)
    PROVIDER_ID = CharField(
        source='provider_id', allow_blank=True, required=False)
    PROVIDER_TYPE_ID = CharField(
        source='provider_type_id', allow_blank=True, required=False)
    NOTIFY_TYPE = serializers.IntegerField(
        source='notify_type', allow_null=True, required=False)
    NOTIFY_VALUE = CharField(
        source='notify_value', allow_blank=True, required=False)
    AUTHOR_ID = serializers.IntegerField(
        source='author.bx_id', allow_null=True, required=False)
    EDITOR_ID = serializers.IntegerField(
        source='editor.bx_id', allow_null=True, required=False)
    # Обязательное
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


class SyncActivityLeadSerializer(serializers.ModelSerializer):
    ENTITY_ID = serializers.IntegerField(source='bx_id')

    class Meta:
        model = Lead
        fields = ['ENTITY_ID']


class SyncCrmActivity(CrmApiMixin, BaseSync):
    model = CrmActivity
    serializer = SyncCrmActivitySerializer
    api_method_list = 'crm.activity.list'
    api_method_get = 'crm.activity.get'
    multifields = ['COMMUNICATIONS']

    def from_valid_data(self, integration: Integration, valid_data: Dict,
                        **kwargs) -> Tuple[models.Model, bool]:
        author_external_id = valid_data.pop('author', {}).get('bx_id')
        editor_external_id = valid_data.pop('editor', {}).get('bx_id')
        responsible_external_id = valid_data.pop('responsible', {}).get('bx_id')
        owner_id = valid_data.get('owner_id', 0)
        communications = valid_data.get('raw_data', {}).get('COMMUNICATIONS')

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
        self.attach_communication(
            integration, activity, communications, save=False)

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
            field_name = 'owner_lead'
            entity = 'crm.lead'
        elif activity.owner_type_id == OwnerType.DEAL:
            field_name = 'owner_deal'
            entity = 'crm.deal'
        elif activity.owner_type_id == OwnerType.CONTACT:
            field_name = 'owner_contact'
            entity = 'crm.contact'
        elif activity.owner_type_id == OwnerType.COMPANY:
            field_name = 'owner_company'
            entity = 'crm.company'
        return self.attach_related(
            integration=integration, instance=activity, field_name=field_name,
            entity=entity, external_id=owner_id, save=save)

    def attach_communication(self, integration: Integration,
                             activity: CrmActivity, communications: List[dict],
                             save: bool = True) -> None:
        external_lead_ids = []
        external_company_ids = []
        external_contact_ids = []

        for raw_data in communications:
            # сommunication lead -> entity_type_id = 1
            if raw_data['ENTITY_TYPE_ID'] == '1':
                serializer = SyncActivityLeadSerializer(data=raw_data)
                if serializer.is_valid():
                    entity_bx_id = serializer.validated_data.get('bx_id', '')
                    external_lead_ids.append(entity_bx_id)

            # сommunication contact -> entity_type_id = 3
            elif raw_data['ENTITY_TYPE_ID'] == '3':
                serializer = SyncActivityContactSerializer(data=raw_data)
                if serializer.is_valid():
                    entity_bx_id = serializer.validated_data.get('bx_id', '')
                    external_contact_ids.append(entity_bx_id)

            # сommunication company -> entity_type_id = 4
            elif raw_data['ENTITY_TYPE_ID'] == '4':
                serializer = SyncActivityCompanySerializer(data=raw_data)
                if serializer.is_valid():
                    entity_bx_id = serializer.validated_data.get('bx_id', '')
                    external_company_ids.append(entity_bx_id)
        
        self.attach_related_many(
            integration=integration, instance=activity,
            field_name='communication_lead', entity='crm_lead',
            external_ids=external_lead_ids)
        self.attach_related_many(
            integration=integration, instance=activity,
            field_name='communication_contact', entity='crm_contact',
            external_ids=external_contact_ids)
        self.attach_related_many(
            integration=integration, instance=activity,
            field_name='communication_company', entity='crm_company',
            external_ids=external_company_ids)
