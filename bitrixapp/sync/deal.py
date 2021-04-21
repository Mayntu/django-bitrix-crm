from typing import Dict, Tuple

from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync
from ..models import Deal, Company


class SyncDealSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = serializers.CharField(source='title')
    ASSIGNED_BY_ID = serializers.IntegerField(source='assigned_by_id')
    COMPANY_ID = serializers.IntegerField(source='company.bx_id')

    class Meta:
        model = Deal
        fields = ['ID', 'TITLE', 'ASSIGNED_BY_ID', 'COMPANY_ID']


class SyncDeal(BaseSync):
    model = Deal
    serializer = SyncDealSerializer
    api_method_list = 'crm.deal.list'
    api_method_get = 'crm.deal.get'

    def from_valid_data(self, integration: Integration, valid_data: Dict
                        ) -> Tuple[models.Model, bool]:
        company_bx_id = valid_data.pop('company', {}).get('bx_id')
        try:
            company = Company.objects \
                .get(integration=integration, bx_id=company_bx_id)
        except Company.DoesNotExist:
            company = None
        valid_data['company'] = company
        return super().from_valid_data(integration, valid_data)


def sync_deals(api, integration):
    SyncDeal().from_integration(integration=integration)


def webhook_deal_create_update(api, integration, webhook_data):
    SyncDeal().from_webhook(integration=integration, webhook_data=webhook_data)
