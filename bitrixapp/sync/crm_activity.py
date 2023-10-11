from typing import Optional

from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync, BitrixModel
from .fields import BooleanField, CharField, DateTimeField
from ..bitrix24 import get_api
from ..choices import EntityType
from ..models import CrmActivity


class SyncCrmActivityCommunicationSerializer(serializers.Serializer):
    ENTITY_ID = serializers.IntegerField(source='entity_id')
    ENTITY_TYPE_ID = serializers.IntegerField(source='entity_type_id')


class SyncCrmActivitySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(
        source='bx_id', allow_null=True, required=False)
    AUTHOR_ID = serializers.IntegerField(
        source='author.bx_id', allow_null=True, required=False)
    ASSOCIATED_ENTITY_ID = serializers.IntegerField(
        source='associated_entity_id', allow_null=True, required=False)
    AUTOCOMPLETE_RULE = serializers.IntegerField(
        source='autocomplete_rule', allow_null=True, required=False)
    COMMUNICATIONS = serializers.ListField(
        child=SyncCrmActivityCommunicationSerializer(),
        source='communications', allow_empty=True)
    COMPLETED = BooleanField(
        source='completed', required=False)
    CREATED = DateTimeField(
        source='created', allow_null=True, required=False)
    DEADLINE = DateTimeField(
        source='deadline', allow_null=True, required=False)  
    DESCRIPTION = CharField(
        source='description', allow_blank=True, required=False)
    DESCRIPTION_TYPE = serializers.IntegerField(
        source='description_type', allow_null=True, required=False)
    DIRECTION = serializers.IntegerField(
        source='direction', allow_null=True, required=False)
    EDITOR_ID = serializers.IntegerField(
        source='editor.bx_id', allow_null=True, required=False)
    END_TIME = DateTimeField(
        source='end_time', allow_null=True, required=False)
    LAST_UPDATED = DateTimeField(
        source='last_updated', allow_null=True, required=False)
    LOCATION = CharField(
        source='location', allow_blank=True, required=False)
    NOTIFY_TYPE = serializers.IntegerField(
        source='notify_type', allow_null=True, required=False)
    NOTIFY_VALUE = serializers.IntegerField(
        source='notify_value', allow_null=True, required=False)
    OWNER_ID = serializers.IntegerField(
        source='owner_id', allow_null=True, required=False)
    OWNER_TYPE_ID = serializers.IntegerField(
        source='owner_type_id', allow_null=True, required=False)
    PRIORITY = serializers.IntegerField(
        source='priority', allow_null=True, required=False)
    PROVIDER_ID = CharField(
        source='provider_id', allow_blank=True, required=False)
    PROVIDER_TYPE_ID = CharField(
        source='provider_type_id', allow_blank=True, required=False)
    # Обязательное
    RESPONSIBLE_ID = serializers.IntegerField(
        source='responsible.bx_id', allow_null=True)
    START_TIME = DateTimeField(
        source='start_time', allow_null=True, required=False)
    STATUS = serializers.IntegerField(
        source='status', allow_null=True, required=False)
    # Обязательное
    SUBJECT = CharField(
        source='subject', allow_blank=True)
    # Обязательное
    TYPE_ID = serializers.IntegerField(
        source='type_id', allow_null=True)

    class Meta:
        model = CrmActivity
        fields = [
            'ID', 'AUTHOR_ID', 'ASSOCIATED_ENTITY_ID', 'AUTOCOMPLETE_RULE',
            'COMMUNICATIONS', 'COMPLETED', 'CREATED', 'DEADLINE', 'DESCRIPTION',
            'DESCRIPTION_TYPE', 'DIRECTION', 'EDITOR_ID', 'END_TIME',
            'LAST_UPDATED', 'LOCATION', 'NOTIFY_TYPE', 'NOTIFY_VALUE',
            'OWNER_ID', 'OWNER_TYPE_ID', 'PRIORITY', 'PROVIDER_ID',
            'PROVIDER_TYPE_ID', 'RESPONSIBLE_ID', 'START_TIME', 'STATUS',
            'SUBJECT', 'TYPE_ID']


class SyncCrmActivity(CrmApiMixin, BaseSync):
    model = CrmActivity
    serializer = SyncCrmActivitySerializer
    api_method_list = 'crm.activity.list'
    api_method_get = 'crm.activity.get'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        """
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        """
        author_external_id = valid_data.pop('author', {}).get('bx_id')
        communications = valid_data.pop('communications', [])
        editor_external_id = valid_data.pop('editor', {}).get('bx_id')
        responsible_external_id = valid_data.pop('responsible', {}).get('bx_id')

        activity, activity_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:

            update_fields = []
            update_fields += self.attach_author(
                integration, activity, author_external_id, save=False)
            update_fields += self.attach_editor(
                integration, activity, editor_external_id, save=False)
            update_fields += self.attach_owner(
                integration, activity, save=False)
            update_fields += self.attach_responsible(
                integration, activity, responsible_external_id, save=False)

            if update_fields:
                activity.save(update_fields=update_fields)

            self.attach_communications(integration, activity, communications)

        return activity, activity_created

    def attach_author(self, integration: Integration, activity: CrmActivity,
                      author_external_id: int, save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=activity, field_name='author',
            entity='user', external_id=author_external_id, save=save)
    
    def attach_editor(self, integration: Integration, activity: CrmActivity,
                      editor_external_id: int, save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=activity, field_name='editor',
            entity='user', external_id=editor_external_id, save=save)

    def attach_owner(self, integration: Integration, activity: CrmActivity,
                     save: bool = True) -> list[str]:
        field_name = ''
        entity = ''
        owner_field_names = ['owner_lead', 'owner_deal',
                             'owner_contact', 'owner_company']
        update_fields = []

        # Надо добавить другие возможные варианты овнера, например, crm_smart_invoice
        if activity.owner_type_id == EntityType.LEAD:
            field_name = owner_field_names[0]
            entity = 'crm.lead'
        elif activity.owner_type_id == EntityType.DEAL:
            field_name = owner_field_names[1]
            entity = 'crm.deal'
        elif activity.owner_type_id == EntityType.CONTACT:
            field_name = owner_field_names[2]
            entity = 'crm.contact'
        elif activity.owner_type_id == EntityType.COMPANY:
            field_name = owner_field_names[3]
            entity = 'crm.company'

        if field_name:
            owner_field_names.remove(field_name)
            update_fields += self.clean_dependent_fields(activity, owner_field_names)

            update_fields += self.attach_related(
                integration=integration, instance=activity, field_name=field_name,
                entity=entity, external_id=activity.owner_id, save=save)

        return update_fields

    def clean_dependent_fields(self, instance, field_names):
        clean_fields = []
        for field_name in field_names:
            related_object = getattr(instance, field_name, None)
            if related_object is not None:
                setattr(instance, field_name, None)
                clean_fields.append(field_name)
        return clean_fields

    def attach_responsible(self, integration: Integration,
                           activity: CrmActivity,
                           responsible_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=activity,
            field_name='responsible', entity='user',
            external_id=responsible_external_id, save=save)

    def attach_communications(self, integration: Integration,
                             activity: CrmActivity,
                             communications: list[dict]) -> None:
        external_lead_ids = []
        external_contact_ids = []
        external_company_ids = []

        for communication in communications:
            entity_type_id = communication['entity_type_id']
            entity_id = communication['entity_id']
            if entity_type_id == EntityType.LEAD:
                external_lead_ids.append(entity_id)
            elif entity_type_id == EntityType.CONTACT:
                external_contact_ids.append(entity_id)
            elif entity_type_id == EntityType.COMPANY:
                external_company_ids.append(entity_id)

        self.attach_related_many(
            integration=integration, instance=activity,
            field_name='communication_leads', entity='crm_lead',
            external_ids=external_lead_ids)
        self.attach_related_many(
            integration=integration, instance=activity,
            field_name='communication_contacts', entity='crm_contact',
            external_ids=external_contact_ids)
        self.attach_related_many(
            integration=integration, instance=activity,
            field_name='communication_companies', entity='crm_company',
            external_ids=external_company_ids)

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        """
        По .get() не отдают COMMUNICATIONS
        """
        api = get_api(integration=integration)
        filter_ = {'ID': external_id}
        params = {
            'filter': filter_,
            'select': self.get_fields_to_select(integration),
        }
        response = api.call(self.api_method_list, params=params)
        result = response.get('result', [])
        for raw_data in result:
            instance, created = self.from_raw_data(
                integration, raw_data, fast=fast, **kwargs)
            return instance, created
        return None, None
