from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin as CrmBaseSync
from .base import BitrixModel
from .fields import CharField, EmailMultiField, PhoneMultiField
from ..models import Contact


class SyncContactSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')

    NAME = CharField(source='name', allow_blank=True)
    SECOND_NAME = CharField(source='second_name', allow_blank=True)
    LAST_NAME = CharField(source='last_name', allow_blank=True)
    COMMENTS = CharField(source='comments', allow_blank=True)

    PHONE = PhoneMultiField(source='phone', required=False)
    EMAIL = EmailMultiField(source='email', required=False)

    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by.bx_id', allow_null=True, required=False)

    HONORIFIC = CharField(source='honorific.status_id', allow_blank=True)

    class Meta:
        model = Contact
        fields = [
            'ID', 'NAME', 'SECOND_NAME', 'LAST_NAME', 'COMMENTS', 'PHONE',
            'EMAIL', 'ASSIGNED_BY_ID', 'HONORIFIC',
        ]


class SyncContact(CrmBaseSync):
    model = Contact
    serializer = SyncContactSerializer
    api_method_list = 'crm.contact.list'
    api_method_get = 'crm.contact.get'
    multifields = ['PHONE', 'EMAIL', 'WEB', 'IM']

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        """
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        """
        assigned_by__bx_id = valid_data.pop('assigned_by', {}).get('bx_id')
        honorific__status_id = valid_data.pop('honorific', {}).get('status_id')

        contact, contact_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:
            update_fields = []

            update_fields += self.attach_assigned_by(
                integration, contact, assigned_by__bx_id, save=False)

            update_fields += self.attach_honorific(
                integration, contact, honorific__status_id, save=False)

            if update_fields:
                contact.save(update_fields=update_fields)

        return contact, contact_created

    def attach_assigned_by(self, integration: Integration, contact: Contact,
                           assigned_by_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=contact,
            field_name='assigned_by', entity='user',
            external_id=assigned_by_external_id, save=save)

    def attach_honorific(self, integration: Integration, contact: Contact,
                         honorific__status_id: str,
                         save: bool = True) -> list[str]:
        return self.attach_related_status(
            integration=integration, instance=contact,
            field_name='honorific', entity='crm_status',
            entity_id='HONORIFIC', status_id=honorific__status_id, save=save)
