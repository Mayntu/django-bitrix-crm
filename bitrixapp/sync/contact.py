from rest_framework import serializers

from .base import BaseSync
from ..models import Contact


class PhoneField(serializers.CharField):

    def to_internal_value(self, data):
        try:
            value = data[0]['VALUE']
        except (LookupError, TypeError):
            self.fail('invalid')
        return super().to_internal_value(value)

    def to_representation(self, value):
        value = super().to_representation(value)
        r12n = [{
            'VALUE': value,
        }]
        return r12n


class SyncContactSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = serializers.CharField(source='name', allow_blank=True)
    LAST_NAME = serializers.CharField(source='last_name', allow_blank=True)
    PHONE = PhoneField(source='phone', required=False)

    class Meta:
        model = Contact
        fields = ['ID', 'NAME', 'LAST_NAME', 'PHONE']


class SyncContact(BaseSync):
    model = Contact
    serializer = SyncContactSerializer
    api_method_list = 'crm.contact.list'
    api_method_get = 'crm.contact.get'


def sync_contacts(api, integration):
    SyncContact().from_integration(integration=integration)


def webhook_contact_create_update(api, integration, webhook_data):
    SyncContact().from_webhook(integration=integration,
                               webhook_data=webhook_data)
