from urllib.parse import urljoin

import requests
from django.conf import settings
from django.contrib.auth import get_user_model

from bitrixapp.bitrix24 import Bitrix24, get_api, get_user_token
from bitrixapp.utils import report
from .subscription import *

User = get_user_model()


def is_admin(user: User, integration: Integration) -> bool:
    if user.is_superuser:
        return True

    if user == integration.admin:
        return True

    user_token = get_user_token(user, integration)
    if user_token is None:
        return False

    api = Bitrix24.from_user_token(user_token=user_token)
    response = api.call('user.admin')
    return response['result']


# TODO точно ли строки могут быть? может в int сразу преобразовывать?
def get_entity_id_from_webhook(webhook_data: dict) -> str:
    if 'data' in webhook_data:
        data = webhook_data['data']
    elif 'EVENT_DATA' in webhook_data:
        data = webhook_data['EVENT_DATA']
    else:
        raise NotImplementedError()

    # calendar
    if 'id' in data:
        return str(data['id']).strip()
    # user
    if 'ID' in data:
        return str(data['ID']).strip()
    # crm
    if 'FIELDS' in data:
        return str(data['FIELDS']['ID']).strip()
    # task
    for key in ['FIELDS_BEFORE', 'FIELDS_AFTER']:
        try:
            return str(data[key]['ID']).strip()
        except (KeyError, TypeError):
            continue

    raise NotImplementedError()


def get_entity_type_id_from_webhook(webhook_data: dict) -> Optional[int]:
    if 'data' in webhook_data:
        data = webhook_data['data']
    elif 'EVENT_DATA' in webhook_data:
        data = webhook_data['EVENT_DATA']
    else:
        raise NotImplementedError()

    if 'ENTITY_TYPE_ID' in data:
        return int(data['ENTITY_TYPE_ID'])

    if 'FIELDS' in data and 'ENTITY_TYPE_ID' in data['FIELDS']:
        return int(data['FIELDS']['ENTITY_TYPE_ID'])

    return None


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


def kassa_api_request(path, data) -> dict:
    url = urljoin(settings.KASSA_BASE_URL, path)
    headers = {'Authorization': f'Token {settings.KASSA_AUTH_TOKEN}'}

    try:
        response = requests.post(url, data=data, headers=headers)
        return response.json()
    except Exception as e:  # FIXME конкретные
        extra = {
            'url': url,
            'data': data,
            'headers': headers,
            'exception': e,
        }
        report('Ошибка запроса в кассу', extra=extra)
        return {}
