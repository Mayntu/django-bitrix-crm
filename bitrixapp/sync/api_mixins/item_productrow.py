import logging
from contextlib import suppress
from typing import Optional

from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from ..base import BaseSync
from ..base.utils import get_synchronizer
from ...choices import EntityTypeAbbr
from ...models import BitrixModel

logger = logging.getLogger(__name__)


class CrmItemProductRowApiMixin(BaseSync):
    """
    Внимание, работает только со SMART_INVOICE
    """
    result_key_list: str
    result_key_get: str

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        # если не указано, какой владелец используется, синхронизируем все
        if 'owner_id' not in kwargs:
            smart_invoice_model = get_synchronizer('crm_smart_invoice').model
            owner_id_qs = smart_invoice_model.objects \
                .filter(integration=integration) \
                .values_list('bx_id', flat=True)
            for owner_id in owner_id_qs:
                self.from_integration(
                    integration, extra_filter=extra_filter,
                    return_synced_ids=return_synced_ids, fast=fast,
                    owner_id=owner_id, **kwargs)
            return []

        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration,
                                   ownerId=kwargs['owner_id'])
                           .values_list('id', flat=True))

        api = get_api(integration=integration)
        filter_ = {
            '>id': 0,
            '=ownerType': EntityTypeAbbr.SMART_INVOICE,
            '=ownerId': kwargs['owner_id'],
        }
        filter_.update(extra_filter or {})
        params = {
            'select': self.get_fields_to_select(integration),
            'order': {'id': 'ASC'},
            'filter': filter_,
            'start': -1,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', {}) or {}
            raw_data_list = result.get(self.result_key_list, [])
            for raw_data in raw_data_list:
                instance, created = self.from_raw_data(
                    integration, raw_data, fast=fast, **kwargs)
                with suppress(ValueError, AttributeError):
                    if return_synced_ids:
                        id_list.append(instance.id)
                    else:
                        id_list.remove(instance.id)
            if raw_data_list:
                if params['filter']['>id'] != raw_data_list[-1]['id']:
                    params['filter']['>id'] = raw_data_list[-1]['id']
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
        api = get_api(integration=integration)
        params = {
            'id': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get(self.result_key_get)
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(
            integration, raw_data, fast=fast, **kwargs)
        return instance, created
