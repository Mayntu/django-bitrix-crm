import logging

from bitrixapp.bitrix24 import get_api
from oauth_client.models import Integration

logger = logging.getLogger(__name__)


def get_bizproc_templates(integration: Integration) -> list:
    api = get_api(integration)
    response = api.call('bizproc.workflow.template.list', params={
        'select': ['ID', 'NAME', 'PARAMETERS'],
        'filter': {'MODULE_ID': 'crm'}
    })
    if 'error' in response:
        logger.warning('Failed to get bizproc template list', extra={
            'integration': integration, 'response': response})
    return response.get('result') or []
