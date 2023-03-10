import os

from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'example_project.settings')

app = Celery('example_project')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'sync_users': {
        'task': 'bitrixapp.tasks.sync_from_all_integrations_task',
        'schedule': crontab(minute=15, hour='*/2'),
        'args': ('user',),
    },
    # только для проектов с привязками полей
    # 'sync_bitrix_fields': {
    #     'task': 'bitrixapp.tasks.sync_bitrix_fields_task',
    #     'schedule': crontab(minute=40, hour='*/4'),
    # },
}
if os.environ.get('USE_OFFLINE_WEBHOOKS', False):
    app.conf.beat_schedule['bitrixapp.tasks.start_sync_offline_webhooks'] = {
        'task': 'bitrixapp.tasks.start_sync_offline_webhooks',
        'schedule': 2.0  # каждые 2 секунды
    }


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
