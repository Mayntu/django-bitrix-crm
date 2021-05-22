from rest_framework import serializers

from .base import BaseSync
from .fields import CharField
from ..models import Company


class SyncCompanySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = CharField(source='title', allow_blank=True)

    class Meta:
        model = Company
        fields = ['ID', 'TITLE']


class SyncCompany(BaseSync):
    model = Company
    serializer = SyncCompanySerializer
    api_method_list = 'crm.company.list'
    api_method_get = 'crm.company.get'


def sync_companies(api, integration):
    SyncCompany().from_integration(integration=integration)


def webhook_company_create_update(api, integration, webhook_data):
    SyncCompany().from_webhook(integration=integration,
                               webhook_data=webhook_data)
