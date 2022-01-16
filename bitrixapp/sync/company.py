from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import CharField
from ..models import Company


class SyncCompanySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = CharField(source='title', allow_blank=True)

    class Meta:
        model = Company
        fields = ['ID', 'TITLE']


class SyncCompany(CrmApiMixin, BaseSync):
    model = Company
    serializer = SyncCompanySerializer
    api_method_list = 'crm.company.list'
    api_method_get = 'crm.company.get'
