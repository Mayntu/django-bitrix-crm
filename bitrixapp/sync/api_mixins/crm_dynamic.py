from typing import Tuple, Optional

from django.db.models import Model
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.sync import get_syncronizer


class CrmDynamicApiMixin:
    """
    FIXME миксин нуждается в переделке и/или переименовании, т.к. он не
     поддерживает пагинацию. Для crm.category вроде годится, для crm.item - нет
    """
    result_key_list: str
    result_key_get: str

    def from_integration(self, integration: Integration, **kwargs) -> None:
        api = get_api(integration=integration)
        crm_type_syncronizer = get_syncronizer('crm_type')
        crm_type_model = crm_type_syncronizer.model
        entity_type_id_qs = crm_type_model.objects \
            .filter(integration=integration) \
            .values_list('entityTypeId', flat=True)
        for entity_type_id in entity_type_id_qs:
            params = {
                'entityTypeId': entity_type_id
            }
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', {}) or {}
            raw_data_list = result.get(self.result_key_list, [])
            for raw_data in raw_data_list:
                self.from_raw_data(integration, raw_data, **kwargs)

    def from_external_id(self, integration: Integration,
                         entity_type_id: int, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        if external_id in [0, '0']:
            return None, None

        api = get_api(integration=integration)
        params = {
            'entityTypeId': entity_type_id,
            'id': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get(self.result_key_get)
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created
