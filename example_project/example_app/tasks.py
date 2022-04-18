from example_project import celery_app

celery_app.conf.beat_schedule = {
    'run-me-every-two-seconds': {
        'task': 'start_sync_offline_webhooks',
        'schedule': 2.0
    }
}
