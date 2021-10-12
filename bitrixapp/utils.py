from typing import Optional, Dict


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
