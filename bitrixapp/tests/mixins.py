from celery import current_app as current_celery_app


class CeleryAlwaysEagerMixin:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        c = current_celery_app.conf
        c._task_always_eager = c.task_always_eager
        c.task_always_eager = True
        c._task_eager_propagates = c.task_eager_propagates
        c.task_eager_propagates = True

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        c = current_celery_app.conf
        c.task_always_eager = c._task_always_eager
        c.task_eager_propagates = c._task_eager_propagates
