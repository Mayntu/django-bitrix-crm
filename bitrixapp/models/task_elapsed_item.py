import datetime

from django.db import models
from django.utils.timezone import localtime

from bitrixapp.models.base import BaseBitrixModel


class BaseTaskElapsedItem(BaseBitrixModel):
    """
    Тому кто писал апи желаю всего наилучшего. Этот альтернативно одарённый
    организм додумался created_date считать датой/временем начала отсчёта, а
    seconds общим количеством затраченных секунд. Остальные поля по сути
    бесполезны.
    """
    comment_text = models.TextField()
    seconds = models.PositiveIntegerField()
    minutes = models.PositiveIntegerField()
    source = models.PositiveSmallIntegerField()
    created_date = models.DateTimeField()
    date_start = models.DateTimeField()
    date_stop = models.DateTimeField()

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} ' \
               f'{localtime(self.datetime_from)} - {localtime(self.datetime_to)}'

    @property
    def datetime_from(self) -> datetime.datetime:
        return self.created_date

    @property
    def datetime_to(self) -> datetime.datetime:
        return self.datetime_from + datetime.timedelta(seconds=self.seconds)


class TaskElapsedItem(BaseTaskElapsedItem):
    task = models.ForeignKey(
        'bitrixapp.Task', on_delete=models.CASCADE,
        related_name='task_elapsed_items', blank=True, null=True)
    user = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE,
        related_name='task_elapsed_items', blank=True, null=True)

    def __str__(self):
        return f'{self.task} ' \
               f'{localtime(self.datetime_from)} - {localtime(self.datetime_to)}'
