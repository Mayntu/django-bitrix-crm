from typing import Optional, Dict

from django.http import HttpRequest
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
