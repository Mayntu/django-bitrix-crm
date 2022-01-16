from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import CharField, EmailMultiField, PhoneMultiField
from ..models import Lead


class SyncLeadSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')

    TITLE = serializers.CharField(source='title', allow_blank=True)

    NAME = CharField(source='name', allow_blank=True)
    SECOND_NAME = CharField(source='second_name', allow_blank=True)
    LAST_NAME = CharField(source='last_name', allow_blank=True)

    PHONE = PhoneMultiField(source='phone', required=False)
    EMAIL = EmailMultiField(source='email', required=False)

    class Meta:
        model = Lead
        fields = [
            'ID', 'TITLE', 'NAME', 'SECOND_NAME', 'LAST_NAME', 'PHONE', 'EMAIL'
        ]


class SyncLead(CrmApiMixin, BaseSync):
    model = Lead
    serializer = SyncLeadSerializer
    api_method_list = 'crm.lead.list'
    api_method_get = 'crm.lead.get'
    multifields = ['PHONE', 'EMAIL', 'WEB', 'IM']
