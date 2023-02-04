from bitrixapp.bitrix24 import get_api
from bitrixapp.utils import report


def get_bizproc_templates(integration) -> list:
    api = get_api(integration)
    response = api.call('bizproc.workflow.template.list',
                        params={
                            'select': ['ID', 'NAME'],
                            'filter': {'MODULE_ID': 'crm'}})
    if not response.get('result', None):
        msg = 'Get bizproc list'
        extra = {
            'integration': integration,
            'response': response
        }
        report(message=msg, level='warning', extra=extra)
        return []
    return response['result']
