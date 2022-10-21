from typing import Tuple, Optional

from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BitrixModel
from bitrixapp.utils import report


class SonetGroupApiMixin:
    def from_integration(self, integration: Integration, **kwargs) -> None:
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
                if params['start'] != response['next']:
                    params['start'] = response['next']
                else:
                    report('Infinity loop', level='error', extra={
                        'integration': integration,
                        'params': params,
                        'result': result,
                    })
                    break
            else:
                break

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
        if external_id in [0, '0']:
            return None, None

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
