from typing import Dict, Tuple, Optional

from django.db.models import Model
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api


class SonetGroupApiMixin:
    def from_integration(self, integration: Integration,
                         extra_filter: Optional[Dict] = None,
                         **kwargs) -> None:
        api = get_api(integration=integration)
        params = {
            'ORDER': {
                'ID': 'ASC',
            },
            'start': 0,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', [])
            for raw_data in result:
                self.from_raw_data(integration, raw_data, **kwargs)
            if 'next' in response:
                params['start'] = response['next']
            else:
                break

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        api = get_api(integration=integration)
        params = {
            'FILTER': {
                'ID': external_id,
            },
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = response.get('result')
        if raw_data:
            raw_data = raw_data[0]
        else:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created
