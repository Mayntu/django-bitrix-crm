from typing import Tuple, Optional

from django.db.models import Model
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.sync import get_syncronizer
from bitrixapp.utils import report

class CrmDynamicApiMixin:
    result_key_list: str
    result_key_get: str

    def from_integration(self, integration: Integration, **kwargs) -> None:
        api = get_api(integration=integration)
        crm_type_syncronizer = get_syncronizer('crm_type')
        crm_type_model = crm_type_syncronizer.model
        entityTypeId_qs = crm_type_model.objects \
            .filter(integration=integration) \
            .values_list('entityTypeId', flat=True)
        for entityTypeId in entityTypeId_qs:
            params = {
                'entityTypeId': entityTypeId
            }
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', {}) or {}
            raw_data_list = result.get(self.result_key_list, [])
            for raw_data in raw_data_list:
                self.from_raw_data(integration, raw_data, **kwargs)

    def from_external_id(self, integration: Integration,
                         entityTypeId: int, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        api = get_api(integration=integration)
        params = {
            'entityTypeId': entityTypeId,
            'id': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get(self.result_key_get)
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created

    def from_external_ids(self, integration: Integration,
                          external_ids: list, **kwargs):
        api = get_api(integration=integration)

        for ids in [external_ids[i:i + self.chunk_size]
                    for i in range(0, len(external_ids), self.chunk_size)]:
            filter_ = {'ID': ids}
            filter_.update(kwargs.pop('extra_filter', {}))
            params = {
                'filter': filter_,
                'select': self.get_fields_to_select()
            }
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', [])
            for raw_data in result:
                try:
                    self.from_raw_data(integration, raw_data, **kwargs)
                except Exception as e:
                    extra = {
                        'integration': integration,
                        'raw_data': raw_data
                    }
                    report(str(e), 'error', extra)
