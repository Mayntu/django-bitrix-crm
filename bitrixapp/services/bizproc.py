import logging

from bitrixapp.bitrix24 import get_api
from oauth_client.models import Integration

logger = logging.getLogger(__name__)


def get_bizproc_templates(integration: Integration) -> list:
    api = get_api(integration)

    bp = []
    start = 0

    while True:

        response = api.call('bizproc.workflow.template.list', params={
            'select': ['ID', 'NAME', 'PARAMETERS'],
            'filter': {'MODULE_ID': 'crm'},
            'start': start,
        })

        error = response.get('error')
        if error:
            logger.debug('Failed to get bizproc template list', extra={
                'integration': integration, 'response': response})
            return bp

        result = response.get('result') or []
        bp.extend(result)

        next_ = response.get('next')
        if next_ and next_ > start:
            start = next_
        else:
            break

    return bp
