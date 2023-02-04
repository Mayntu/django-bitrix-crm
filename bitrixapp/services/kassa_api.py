from urllib.parse import urljoin

import requests
from django.conf import settings

from bitrixapp.utils import report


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
