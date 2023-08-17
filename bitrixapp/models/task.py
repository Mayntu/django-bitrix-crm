from django.db import models

from bitrixapp.choices import TaskPriorityChoices, TaskStatusChoices
from bitrixapp.models.base import BaseBitrixModel


class BaseTask(BaseBitrixModel):
    PriorityChoices = TaskPriorityChoices
    StatusChoices = TaskStatusChoices

    title = models.CharField(max_length=257, blank=True, db_index=True)
    description = models.TextField(blank=True, null=True)
    priority = models.IntegerField(choices=PriorityChoices.choices)
    status = models.IntegerField(choices=StatusChoices.choices)
    close_datetime = models.DateTimeField(blank=True, null=True, db_index=True)
    deadline = models.DateTimeField(blank=True, null=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True


class Task(BaseTask):
    parent = models.ForeignKey(
        'bitrixapp.Task', on_delete=models.SET_NULL,
        related_name='child_tasks', blank=True, null=True)
    created_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='created_tasks', blank=True, null=True)
    responsible = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='responsible_tasks', blank=True, null=True)
    accomplices = models.ManyToManyField(
        'bitrixapp.BitrixUser', related_name='accomplice_tasks', blank=True)
    contacts = models.ManyToManyField(
        'bitrixapp.Contact', related_name='tasks', blank=True)
    companies = models.ManyToManyField(
        'bitrixapp.Company', related_name='tasks', blank=True)
    deals = models.ManyToManyField(
        'bitrixapp.Deal', related_name='tasks', blank=True)
    leads = models.ManyToManyField(
        'bitrixapp.Lead', related_name='tasks', blank=True)
    crm_items = models.ManyToManyField(
        'bitrixapp.CrmItem', related_name='tasks', blank=True)

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'
