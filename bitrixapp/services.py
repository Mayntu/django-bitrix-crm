from typing import Optional, Union

from django.contrib.auth import get_user_model
from django.db import transaction
from oauth_client.models import Integration, UserToken
from rest_framework import serializers

from bitrixapp.bitrix24 import BitrixBox, Bitrix24
from bitrixapp.models import Deal, Company

User = get_user_model()


class SyncDealSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = serializers.CharField(source='title')
    ASSIGNED_BY_ID = serializers.IntegerField(source='assigned_by_id')
    COMPANY_ID = serializers.IntegerField(source='company.bx_id')

    class Meta:
        model = Deal
        fields = ['ID', 'TITLE', 'ASSIGNED_BY_ID', 'COMPANY_ID']


class SyncCompanySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = serializers.CharField(source='title')

    class Meta:
        model = Company
        fields = ['ID', 'TITLE']


def sync_deals(api, integration):
    start = 0
    while True:
        result = api.call_method(
            'crm.deal.list',
            {'select': SyncDealSerializer.Meta.fields, 'start': start})
        if 'result' not in result:
            print(result)
        for deal_raw in result['result']:
            print(deal_raw)
            deal_serializer = SyncDealSerializer(data=deal_raw)
            if not deal_serializer.is_valid():
                continue
            print(deal_serializer.validated_data)
            deal_data = deal_serializer.validated_data.copy()

            company_bx_id = deal_data.pop('company', {}).get('bx_id')
            deal_data['company'] = get_company(api, integration, company_bx_id)

            bx_id = deal_data.pop('bx_id')
            Deal.objects.update_or_create(
                integration=integration, bx_id=bx_id, defaults=deal_data)
        if 'next' in result:
            start = result['next']
        else:
            break


def get_company(
        api: Union[BitrixBox, Bitrix24],
        integration: Integration,
        bx_id: Optional[int],
) -> Optional[Company]:
    if not bx_id:
        return None

    try:
        company = Company.objects.get(integration=integration, bx_id=bx_id)
    except Company.DoesNotExist:
        company_response = api.call_method('crm.company.get', {'ID': bx_id})
        company_serializer = SyncCompanySerializer(
            data=company_response.get('result'))
        if not company_serializer.is_valid():
            return None

        print(company_serializer.validated_data)
        company_data = company_serializer.validated_data.copy()
        company_data.pop('bx_id')
        company, _ = Company.objects.update_or_create(
            integration=integration, bx_id=bx_id,
            defaults=company_data)

    return company


def sync_deals_from_all_integrations() -> None:
    from .tasks import sync_deals_task

    for integration in Integration.objects.filter(is_installed=True):
        transaction.on_commit(
            lambda : sync_deals_task.delay(integration_id=integration.id))


def webhook_deal_create_update(api, integration, webhook_data):
    deal_bx_id = int(webhook_data['data']['FIELDS']['ID'])
    deal_response = api.call_with_retry(
        'crm.deal.get', params={'id': deal_bx_id})
    deal_serializer = SyncDealSerializer(data=deal_response['result'])
    if not deal_serializer.is_valid():
        return

    deal_data = deal_serializer.validated_data.copy()

    company_bx_id = deal_data.pop('company', {}).get('bx_id')
    deal_data['company'] = get_company(api, integration, company_bx_id)

    bx_id = deal_data.pop('bx_id')
    Deal.objects.update_or_create(
        integration=integration, bx_id=bx_id, defaults=deal_data)


def is_admin(user: User, integration: Integration) -> bool:
    if user.is_superuser:
        return True

    if user == integration.admin:
        return True

    try:
        user_token = UserToken.objects.get(user=user, integration=integration)
    except UserToken.DoesNotExist:
        return False

    api = Bitrix24.from_user_token(user_token=user_token)
    response = api.call('user.admin')
    return response['result']
