from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync, BitrixModel
from .fields import CharField, EmailMultiField, PhoneMultiField
from ..models import Lead


class SyncLeadSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')

    TITLE = CharField(source='title', allow_blank=True)

    NAME = CharField(source='name', allow_blank=True)
    SECOND_NAME = CharField(source='second_name', allow_blank=True)
    LAST_NAME = CharField(source='last_name', allow_blank=True)

    PHONE = PhoneMultiField(source='phone', required=False)
    EMAIL = EmailMultiField(source='email', required=False)

    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by.bx_id', allow_null=True, required=False)

    STATUS_SEMANTIC_ID = CharField(
        source='status_semantic_id', allow_blank=True)
    STATUS_ID = CharField(
        source='status.status_id', allow_blank=True)

    class Meta:
        model = Lead
        fields = [
            'ID', 'TITLE', 'NAME', 'SECOND_NAME', 'LAST_NAME', 'PHONE',
            'EMAIL', 'ASSIGNED_BY_ID', 'STATUS_SEMANTIC_ID', 'STATUS_ID',
        ]


class SyncLead(CrmApiMixin, BaseSync):
    model = Lead
    serializer = SyncLeadSerializer
    api_method_list = 'crm.lead.list'
    api_method_get = 'crm.lead.get'
    multifields = ['PHONE', 'EMAIL', 'WEB', 'IM']

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        assigned_by_external_id = valid_data.pop('assigned_by', {}).get('bx_id')
        status_id = valid_data.pop('status', {}).get('status_id', '')

        lead, lead_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:
            update_fields = []
            update_fields += self.attach_assigned_by(
                integration, lead, assigned_by_external_id, save=False)
            update_fields += self.attach_status(
                integration, lead, status_id, save=False)
            if update_fields:
                lead.save(update_fields=update_fields)

        return lead, lead_created

    def attach_assigned_by(self, integration: Integration, lead: Lead,
                           assigned_by_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=lead, field_name='assigned_by',
            entity='user', external_id=assigned_by_external_id, save=save)

    def attach_status(self, integration: Integration, lead: Lead,
                      status_id: str, save: bool = True) -> list[str]:
        return self.attach_related_status(
            integration=integration, instance=lead, field_name='status',
            entity='crm_status', entity_id='STATUS', status_id=status_id,
            save=save)
