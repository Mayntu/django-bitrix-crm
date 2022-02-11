from typing import Optional, Dict
from urllib.parse import urlsplit, urlunsplit

from django.http import HttpRequest, QueryDict
from django.template.response import TemplateResponse


def report(
        message: str,
        level: str = 'debug',
        extra: Optional[Dict] = None
) -> None:
    if extra is None:
        extra = {}
    try:
        import sentry_sdk
        with sentry_sdk.push_scope() as scope:
            for k, v in extra.items():
                scope.set_extra(k, v)
            sentry_sdk.capture_message(message=message, level='warning')
    except ImportError:
        print(message, extra)


def placement404(request: HttpRequest, placement: str,
                 template: str) -> TemplateResponse:
    if placement.startswith('CRM_LEAD'):
        msg = 'Лид ещё не сохранён'
    elif placement.startswith('CRM_COMPANY'):
        msg = 'Компания ещё не сохранена'
    elif placement.startswith('CRM_CONTACT'):
        msg = 'Контакт ещё не сохранён'
    elif placement.startswith('CRM_DEAL'):
        msg = 'Сделка ещё не сохранена'
    else:
        msg = 'Объект ещё не сохранён'
    msg += ', перейдите на вкладку "Общие"'
    return TemplateResponse(request, template, {'error_message': msg})


def update_query_params(url_before: str, **kwargs) -> str:
    scheme, netloc, path, query_before, fragment = urlsplit(url_before)
    query_dict = QueryDict(query_before, mutable=True)
    # на query_dict.update() не менять, иначе будет ?page=1&page=2
    for k, v in kwargs.items():
        query_dict[k] = v
    query_after = query_dict.urlencode()
    url_after = urlunsplit((scheme, netloc, path, query_after, fragment))
    return url_after
