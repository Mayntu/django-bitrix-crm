from rest_framework import serializers

from bitrixapp.models import Deal, Company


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

            company = None
            company_bx_id = deal_data.pop('company', {}).get('bx_id')
            if company_bx_id:
                try:
                    company = Company.objects.get(integration=integration,
                                                  bx_id=company_bx_id)
                except Company.DoesNotExist:
                    company_raw = api.call_method(
                        'crm.company.get', {'ID': company_bx_id}
                    )['result']
                    print(company_raw)
                    company_serializer = SyncCompanySerializer(data=company_raw)
                    if company_serializer.is_valid():
                        print(company_serializer.validated_data)
                        company_data = company_serializer.validated_data.copy()
                        company_data.pop('bx_id')
                        company, _ = Company.objects.update_or_create(
                            integration=integration, bx_id=company_bx_id,
                            defaults=company_data)

            bx_id = deal_data.pop('bx_id')
            deal_data['company'] = company
            Deal.objects.update_or_create(
                integration=integration, bx_id=bx_id, defaults=deal_data)
        if 'next' in result:
            start = result['next']
        else:
            break
