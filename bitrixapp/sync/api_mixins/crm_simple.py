from typing import Tuple, Optional

from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BitrixModel


class CrmSimpleApiMixin:
    def from_integration(self, integration: Integration, **kwargs) -> None:
        """Пагинация, выбор полей и фильтрация не поддерживается"""
        api = get_api(integration=integration)
        params = {
            'order': {'SORT': 'ASC'},
        }
        response = api.call(self.api_method_list, params=params)
        result = response.get('result', [])
        for raw_data in result:
            self.from_raw_data(integration, raw_data, **kwargs)

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[BitrixModel], Optional[bool]]:
        if external_id in [0, '0']:
            return None, None

        api = get_api(integration=integration)
        params = {
            'ID': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = response.get('result')
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created
