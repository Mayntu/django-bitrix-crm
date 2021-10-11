def report(message: str, level: str = 'debug') -> None:
    try:
        import sentry_sdk
        sentry_sdk.capture_message(message=message, level='warning')
    except ImportError:
        print(message)
