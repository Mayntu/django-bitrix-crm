from example_project import celery_app

celery_app.conf.beat_schedule = {
    'run-me-every-ten-seconds': {
        'task': 'start_sync_offline_webhooks',
        'schedule': 10.0
    }
}
