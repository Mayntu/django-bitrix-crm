from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseCrmSmartInvoice(BaseBitrixModel):
    title = models.CharField(
        verbose_name="Название", max_length=255, blank=True)
    xmlId = models.CharField(
        verbose_name="Внешний код", max_length=255, blank=True)
    createdTime = models.DateTimeField(
        verbose_name="Когда создан", blank=True, null=True)
    updatedTime = models.DateTimeField(
        verbose_name="Когда обновлён", blank=True, null=True)
    opened = models.BooleanField(
        verbose_name="Доступно для всех", blank=True, null=True, default=False)
    webformId = models.IntegerField(
        verbose_name="Создано CRM-формой", blank=True, null=True)
    begindate = models.DateTimeField(
        verbose_name="Дата выставления", blank=True, null=True)
    closedate = models.DateTimeField(
        verbose_name="Срок оплаты", blank=True, null=True)
    movedTime = models.DateTimeField(
        verbose_name="Когда передвинут", blank=True, null=True)
    # TODO вообще это статус
    sourceId = models.CharField(
        verbose_name="Источник", max_length=255, blank=True)
    sourceDescription = models.CharField(
        verbose_name="Дополнительно об источнике", max_length=255, blank=True)
    isManualOpportunity = models.BooleanField(
        verbose_name="Режим расчёта суммы", blank=True, null=True, default=False)
    opportunity = models.DecimalField(
        verbose_name="Сумма", max_digits=32, decimal_places=2, blank=True, null=True)
    taxValue = models.DecimalField(
        verbose_name="Сумма налога", max_digits=32, decimal_places=2,
        blank=True, null=True)
    # lastActivityTime = models.DateTimeField(
    #     verbose_name="Последняя активность", blank=True, null=True)
    comments = models.TextField(
        verbose_name="Комментарий", blank=True)
    accountNumber = models.CharField(
        verbose_name="Номер счёта", max_length=255, blank=True)
    # Обязательное, если используется режим налога на документ
    locationId = models.CharField(
        verbose_name="Местоположение", max_length=255, blank=True)
    parentId2 = models.IntegerField(
        verbose_name="ID Сделки", blank=True, null=True)
    parentId7 = models.IntegerField(
        verbose_name="ID Предложения", blank=True, null=True)

    # для совместимости
    entityTypeId = models.PositiveSmallIntegerField(
        blank=True, null=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} - {self.bx_id} - {self.title}'


class CrmSmartInvoice(BaseCrmSmartInvoice):
    createdBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_created_by', verbose_name="Кем создан",
        blank=True, null=True)
    updatedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_updated_by', verbose_name="Кем обновлён",
        blank=True, null=True)
    assignedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_assigned_by', verbose_name="Ответственный",
        blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='invoices_company', verbose_name="Компания",
        blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.SET_NULL,
        related_name='invoices', verbose_name="Контакт",
        blank=True, null=True)
    # contactIds
    # contacts
    # observers
    category = models.ForeignKey(
        'bitrixapp.CrmCategory', on_delete=models.SET_NULL,
        related_name='invoices', verbose_name="Воронка",
        blank=True, null=True)
    movedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_moved_by', verbose_name="Кем передвинут",
        blank=True, null=True)
    stage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='invoices_stage', verbose_name="Стадия",
        blank=True, null=True)
    previousStage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='invoices_previous_stage', verbose_name="Предыдущая стадия",
        blank=True, null=True)
    # sourceId (пока в базовой модели как текстовое поле)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.SET_NULL,
        related_name='invoices', verbose_name="Валюта",
        blank=True, null=True)
    mycompany = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='invoices_mycompany', verbose_name="Реквизиты вашей компании",
        blank=True, null=True)
    # lastActivityBy
    # по идее надо было parent_deal или parent2
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='invoices', verbose_name='Сделка',
        blank=True, null=True)
    # parentId7
