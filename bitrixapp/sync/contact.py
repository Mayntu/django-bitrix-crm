from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import CharField, EmailMultiField, PhoneMultiField
from ..models import Contact


class SyncContactSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')

    NAME = CharField(source='name', allow_blank=True)
    SECOND_NAME = CharField(source='second_name', allow_blank=True)
    LAST_NAME = CharField(source='last_name', allow_blank=True)

    PHONE = PhoneMultiField(source='phone', required=False)
    EMAIL = EmailMultiField(source='email', required=False)

    class Meta:
        model = Contact
        fields = ['ID', 'NAME', 'SECOND_NAME', 'LAST_NAME', 'PHONE', 'EMAIL']


class SyncContact(CrmApiMixin, BaseSync):
    model = Contact
    serializer = SyncContactSerializer
    api_method_list = 'crm.contact.list'
    api_method_get = 'crm.contact.get'
    multifields = ['PHONE', 'EMAIL', 'WEB', 'IM']
