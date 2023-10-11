import logging
from contextlib import suppress
from typing import Optional

from bitrixapp.sync.base import BaseSync
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BitrixModel

logger = logging.getLogger(__name__)


class TasksApiMixin(BaseSync):
    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration)
                           .values_list('id', flat=True))

        api = get_api(integration=integration)
        filter_ = {'>ID': 0}
        filter_.update(extra_filter or {})
        params = {
            'order': {'ID': 'ASC'},
            'filter': filter_,
            'select': self.get_fields_to_select(integration),
            'start': -1,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = (response.get('result', {}) or {}).get('tasks', [])
            for raw_data in result:
                instance, created = self.from_raw_data(
                    integration, raw_data, fast=fast, **kwargs)
                with suppress(ValueError, AttributeError):
                    if return_synced_ids:
                        id_list.append(instance.id)
                    else:
                        id_list.remove(instance.id)
            if result:
                if params['filter']['>ID'] != result[-1]['id']:
                    params['filter']['>ID'] = result[-1]['id']
                else:
                    logger.debug('Infinity loop', extra={
                        'integration': integration,
                        'params': params,
                        'result': result,
                    })
                    break
            else:
                break

        return id_list

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        if external_id in [0, '0']:
            return None, None

        api = get_api(integration=integration)
        params = {
            'taskId': external_id,
            'select': self.get_fields_to_select(integration),
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get('task')
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(
            integration, raw_data, fast=fast, **kwargs)
        return instance, created
