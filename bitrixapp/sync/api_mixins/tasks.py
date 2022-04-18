from typing import Dict, Tuple, Optional

from django.db.models import Model
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api


class TasksApiMixin:
    def from_integration(self, integration: Integration,
                         extra_filter: Optional[Dict] = None,
                         **kwargs) -> None:
        """
        Для синхронизации списка сущностей нужно передать в 
        extra_filter['ID'] список айдишников не более 50 штук!
        """
        api = get_api(integration=integration)
        sync_all_entities = False
        if extra_filter:
            if 'ID' not in extra_filter:
                sync_all_entities = True
                extra_filter['>ID'] = 0
        params = {
            'order': {'ID': 'ASC'},
            'filter': extra_filter,
            'select': self.get_fields_to_select(),
            'start': -1,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = (response.get('result', {}) or {}).get('tasks', [])
            for raw_data in result:
                self.from_raw_data(integration, raw_data, **kwargs)
            if result:
                params['filter']['>ID'] = result[-1]['id']
            else:
                break

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        api = get_api(integration=integration)
        params = {
            'taskId': external_id,
            'select': self.get_fields_to_select(),
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get('task')
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created

    def from_external_ids(self, integration: Integration,
                          external_ids: list, **kwargs) -> Optional[bool]:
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
                self.from_raw_data(integration, raw_data, **kwargs)
