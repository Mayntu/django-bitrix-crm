from typing import Tuple, Optional

from django.db.models import Model
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.sync import get_syncronizer

from ...choices import EntityTypeAbbr


class CrmItemProductRowApiMixin:
    result_key_list: str
    result_key_get: str

    def from_integration(self, integration: Integration, **kwargs) -> None:
        api = get_api(integration=integration)
        crm_smart_invoice_syncronizer = get_syncronizer('crm_smart_invoice')
        crm_smart_invoice_model = crm_smart_invoice_syncronizer.model
        ownerId_qs = crm_smart_invoice_model.objects \
            .filter(integration=integration) \
            .values_list('bx_id', flat=True)

        for ownerId in ownerId_qs:
            params = {
                'filter': {
                    '=ownerType': EntityTypeAbbr.SMART_INVOICE,
                    '=ownerId': ownerId
                }
            }
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', {}) or {}
            raw_data_list = result.get(self.result_key_list, [])
            for raw_data in raw_data_list:
                self.from_raw_data(integration, raw_data, **kwargs)

    def from_external_id(self, integration: Integration,
                         external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        api = get_api(integration=integration)
        params = {
            'id': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get(self.result_key_get)
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created
