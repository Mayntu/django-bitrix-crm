from django.db import models

from bitrixapp.choices import CrmContentType, ActivityDirection, \
    ActivityNotifyType, OwnerType, ActivityPriority, ActivityStatus, \
    ActivityType
from bitrixapp.models.base import BaseBitrixModel


class BaseCrmActivity(BaseBitrixModel):
    associated_entity_id = models.IntegerField(blank=True, null=True)
    autocomplete_rule = models.IntegerField(blank=True, null=True)
    # bindings =
    completed = models.BooleanField(blank=True, null=True, default=False)
    created = models.DateTimeField(blank=True, null=True)
    deadline = models.DateTimeField(blank=True, null=True)
    description = models.TextField(blank=True)
    description_type = models.PositiveSmallIntegerField(
        choices=CrmContentType.choices, blank=True, null=True)
    # Актуально для звонков и писем, для встреч не используется.
    direction = models.PositiveSmallIntegerField(
        choices=ActivityDirection.choices, blank=True, null=True)
    end_time = models.DateTimeField(blank=True, null=True)
    # files =
    last_updated = models.DateTimeField(blank=True, null=True)
    location = models.CharField(max_length=100, blank=True)
    notify_type = models.PositiveSmallIntegerField(
        choices=ActivityNotifyType.choices, blank=True, null=True)
    notify_value = models.IntegerField(blank=True, null=True)
    # originator_id =
    # origin_id =
    # origin_version =
    owner_id = models.IntegerField(blank=True, null=True)
    owner_type_id = models.PositiveSmallIntegerField(
        choices=OwnerType.choices, blank=True, null=True)
    priority = models.PositiveSmallIntegerField(
        choices=ActivityPriority.choices, default=ActivityPriority.LOW)
    # provider_data =
    # provider_group_id =
    provider_id = models.CharField(max_length=50, blank=True)
    provider_type_id = models.CharField(max_length=50, blank=True)
    # provider_params =
    # result_currency_id =
    # result_mark =
    # result_source_id =
    # result_status =
    # result_stream =
    # result_sum =
    # result_value =
    start_time = models.DateTimeField(blank=True, null=True)
    status = models.PositiveSmallIntegerField(
        choices=ActivityStatus.choices, blank=True, null=True)
    subject = models.CharField(max_length=200, blank=True)
    type_id = models.PositiveSmallIntegerField(
        choices=ActivityType.choices,  blank=True, null=True)
    # Устарел, сохраняется для совместимости.
    # webdav_elements =

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} - {self.bx_id} - {self.subject}'


class CrmActivity(BaseCrmActivity):
    author = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        verbose_name='Создатель дела', related_name='activities_by_author',
        blank=True, null=True)
    editor = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        verbose_name='Кто изменил', related_name='activities_by_editor',
        blank=True, null=True)
    responsible = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        verbose_name='Ответственный', related_name='activities_by_responsible',
        blank=True, null=True)
    communication_companies = models.ManyToManyField(
        'bitrixapp.Company', blank=True)
    communication_contacts = models.ManyToManyField(
        'bitrixapp.Contact', blank=True)
    communication_leads = models.ManyToManyField(
        'bitrixapp.Lead', blank=True)
    owner_company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='activities', blank=True, null=True)
    owner_contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.SET_NULL,
        related_name='activities', blank=True, null=True)
    owner_deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.SET_NULL,
        related_name='activities', blank=True, null=True)
    owner_lead = models.ForeignKey(
        'bitrixapp.Lead', on_delete=models.SET_NULL,
        related_name='activities', blank=True, null=True)
