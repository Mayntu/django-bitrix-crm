from rest_framework import serializers

from bitrixapp.models import Deal


class SyncDealSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = serializers.CharField(source='title')
    ASSIGNED_BY_ID = serializers.IntegerField(source='assigned_by_id')

    class Meta:
        model = Deal
        fields = ['ID', 'TITLE', 'ASSIGNED_BY_ID']


def sync_deals(api, integration):
    start = 0
    while True:
        result = api.call_method(
            'crm.deal.list',
            {'select': ['id', 'title', 'assigned_by_id'], 'start': start})
        if 'result' not in result:
            print(result)
        for deal in result['result']:
            print(deal)
            s = SyncDealSerializer(data=deal)
            if not s.is_valid():
                continue
            print(s.validated_data)
            data = s.validated_data.copy()
            bx_id = data.pop('bx_id')
            Deal.objects.update_or_create(
                integration=integration, bx_id=bx_id, defaults=data)
        if 'next' in result:
            start = result['next']
        else:
            break
