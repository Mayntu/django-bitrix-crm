import datetime
from uuid import uuid4

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.indexes import GinIndex
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.db.models.enums import IntegerChoices
from django.utils.timezone import localtime, now

from .choices import ActivityDirection, ActivityNotifyType, ActivityPriority, \
                     ActivityType, ActivityStatus, CrmContentType, \
                     EntityTypeAbbr, OwnerType


class BaseBitrixModel(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='+')
    bx_id = models.IntegerField(blank=True, null=True)
    raw_data = models.JSONField(
        blank=True, default=dict, encoder=DjangoJSONEncoder)

    class Meta:
        abstract = True
        unique_together = [
            ['integration', 'bx_id'],
        ]
        indexes = [GinIndex(fields=['raw_data'])]


class BaseUserField(BaseBitrixModel):
    bx_id = models.IntegerField(blank=True, null=True, db_index=True)
    sync_datetime = models.DateTimeField(blank=True, null=True)

    list = models.JSONField(blank=True, default=list)
    user_type_id = models.CharField(max_length=64)
    field_name = models.CharField(max_length=64)

    edit_form_label = models.JSONField(blank=True, default=dict)
    list_column_label = models.JSONField(blank=True, default=dict)
    list_filter_label = models.JSONField(blank=True, default=dict)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.field_name}'

    def get_label(self, label_type='edit_form_label', lang='ru'):
        """
        Лейблы не синхронизируются при использовании метода .list, поэтому
        при их полном отсутствии запускаем синхронизацию по .get
        Вообще это адовый костыль, но есть надежда, что лейблы будут
        запрашиваться редко, а для большинства полей .get уже будет вызван при
        обработке вебхуков
        """
        if not self.edit_form_label and \
                not self.list_column_label and \
                not self.list_filter_label:
            from .sync import sync_from_external_id

            # HARDCODE
            entity = self.__class__.__name__.lower()
            entity = entity.replace('crm', '').replace('userfield', '')
            entity = 'crm_' + entity + '_userfield'

            uf, _ = sync_from_external_id(entity, self.integration, self.bx_id)
            self.edit_form_label = uf.edit_form_label
            self.list_column_label = uf.list_column_label
            self.list_filter_label = uf.list_filter_label

        return getattr(self, label_type, {}).get(lang, '')


class BaseDepartment(BaseBitrixModel):
    name = models.CharField(
        max_length=200, blank=True, null=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.name}'


class Department(BaseDepartment):
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL,
        related_name='child_departments', blank=True, null=True)
    head = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='subordinate_departments', blank=True, null=True)


class BaseRequisite(BaseBitrixModel):
    class EntityType(models.IntegerChoices):
        CONTACT = 3,
        COMPANY = 4,

    name = models.CharField(max_length=1000, blank=True)
    entity_type = models.IntegerField(
        choices=EntityType.choices,
        blank=True, null=True)
    entity_id = models.IntegerField(blank=True, null=True)
    company_full_name = models.CharField(max_length=255, blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    company_reg_date = models.DateTimeField(blank=True, null=True)
    inn = models.CharField(max_length=12, blank=True)
    kpp = models.CharField(max_length=9, blank=True)
    ogrn = models.CharField(max_length=15, blank=True)
    ogrnip = models.CharField(max_length=15, blank=True)
    okpo = models.CharField(max_length=30, blank=True)
    oktmo = models.CharField(max_length=30, blank=True)
    okved = models.CharField(max_length=30, blank=True)
    first_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    second_name = models.CharField(max_length=255, blank=True)
    director = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class Requisite(BaseRequisite):
    company = models.ForeignKey(
        'bitrixapp.Company', related_name='requisites',
        on_delete=models.CASCADE, blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', related_name='requisites',
        on_delete=models.CASCADE, blank=True, null=True)


class BaseLead(BaseBitrixModel):
    title = models.CharField(max_length=255, blank=True)

    name = models.CharField(max_length=255, blank=True)
    second_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)

    phone = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    status_semantic_id = models.CharField(max_length=10, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Lead(BaseLead):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)
    status = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL, blank=True, null=True)


class BaseLeadUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class LeadUserField(BaseLeadUserField):
    pass


class BaseCompany(BaseBitrixModel):
    title = models.CharField(max_length=1000, blank=True)
    comments = models.TextField(blank=True)

    phone = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Company(BaseCompany):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)


class BaseCompanyUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class CompanyUserField(BaseCompanyUserField):
    pass


class BaseContact(BaseBitrixModel):
    name = models.CharField(max_length=255, blank=True)
    second_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    comments = models.TextField(blank=True)

    phone = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name} {self.last_name}'


class Contact(BaseContact):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)


class BaseContactUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class ContactUserField(BaseContactUserField):
    pass


class BaseDeal(BaseBitrixModel):
    title = models.CharField(max_length=1000, blank=True, db_index=True)
    assigned_by_bx_id = models.IntegerField(blank=True, null=True)
    begindate = models.DateTimeField(blank=True, null=True, db_index=True)
    closedate = models.DateTimeField(blank=True, null=True, db_index=True)
    closed = models.BooleanField(blank=True, null=True, db_index=True)
    comments = models.TextField(blank=True)
    opportunity = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    stage_semantic_id = models.CharField(
        max_length=20, blank=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Deal(BaseDeal):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)
    category = models.ForeignKey(
        'bitrixapp.DealCategory', on_delete=models.SET_NULL, blank=True,
        null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL, blank=True, null=True)
    contacts = models.ManyToManyField(
        'bitrixapp.Contact', related_name='deals',
        through='bitrixapp.DealContact', blank=True)
    products = models.ManyToManyField(
        'bitrixapp.Product', related_name='deals',
        through='bitrixapp.DealProductRows', blank=True)
    status = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL, blank=True, null=True)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.SET_NULL, blank=True, null=True)


class DealContact(models.Model):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='deal_contacts')
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.CASCADE,
        related_name='deal_contacts')
    is_primary = models.BooleanField()

    class Meta:
        unique_together = ['deal', 'contact']

    def __str__(self):
        return f'{self.deal} - {self.contact}'


class BaseDealUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class DealUserField(BaseDealUserField):
    pass


class BaseDealCategory(BaseBitrixModel):
    name = models.CharField(max_length=1000, blank=True)
    is_locked = models.BooleanField(blank=True, null=True)
    status_entity_id = models.CharField(max_length=32, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class DealCategory(BaseDealCategory):
    pass


class BaseStatus(BaseBitrixModel):
    name = models.CharField(max_length=1000, blank=True)
    entity_id = models.CharField(max_length=1000, blank=True)
    status_id = models.CharField(max_length=1000, blank=True)
    sort = models.IntegerField(blank=True, null=True)
    system = models.BooleanField(blank=True, null=True)
    category_id = models.IntegerField(blank=True, null=True)
    color = models.CharField(max_length=32, blank=True)
    semantics = models.CharField(max_length=8, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class Status(BaseStatus):
    pass


class BaseBitrixUser(BaseBitrixModel):
    active = models.BooleanField(
        verbose_name='Активность', default=True, db_index=True)
    email = models.CharField(
        verbose_name='E-Mail', max_length=254,
        blank=True, db_index=True)
    name = models.CharField(
        verbose_name='Имя', max_length=255,
        blank=True, db_index=True)
    last_name = models.CharField(
        verbose_name='Фамилия', max_length=255,
        blank=True, db_index=True)
    second_name = models.CharField(
        verbose_name='Отчество', max_length=255,
        blank=True, db_index=True)
    personal_phone = models.CharField(
        verbose_name='Личный телефон', max_length=255,
        blank=True, db_index=True)
    personal_mobile = models.CharField(
        verbose_name='Личный мобильный', max_length=255,
        blank=True, db_index=True)
    time_zone = models.CharField(max_length=40, blank=True)
    # TODO уточнить, возможно это должен быть null-абельный decimal
    time_zone_offset = models.SmallIntegerField(
        verbose_name='Часовой пояс (сдвиг)', default=0)
    work_position = models.CharField(
        verbose_name='Должность', max_length=255, blank=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.full_name}'

    @property
    def full_name(self):
        chunk_list = [self.name, self.second_name, self.last_name]
        full_name = ' '.join(chunk for chunk in chunk_list if chunk)
        return full_name


class BitrixUser(BaseBitrixUser):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name='+',
        blank=True, null=True, default=None)
    departments = models.ManyToManyField(
        'bitrixapp.Department', blank=True)


class WebhookLock(models.Model):
    """
    - Первый вешает "я работаю, следующий не ранее чем через 3 секунды"
    - Следующий смотрит "о, следующий не ранее чем через 3 секунды, вешаю
      delay с countdown=3 и флаг об этом в БД"
    - Следующий пришедший смотрит "висит с coundown datetime > now()" я
      игнорируюсь!
    """
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE, related_name='+')

    event = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=64)

    task_eta = models.DateTimeField()
    task_id = models.UUIDField(blank=True, null=True)

    class Meta:
        unique_together = ['integration', 'event', 'entity_id', 'task_eta']


class WebhookLockOffline(models.Model):
    """
    Лок запроса оффлайн вебхуков по интеграции
    https://dev.1c-bitrix.ru/learning/course/?COURSE_ID=99&LESSON_ID=4462&LESSON_PATH=8771.5380.2461.4462
    """
    integration = models.OneToOneField(
        'oauth_client.Integration', on_delete=models.CASCADE, related_name='+')
    datetime_lock = models.DateTimeField(
        blank=True, null=True)
    
    def __str__(self):
        return f'{self.integration}'


class Diff(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField(db_index=True)
    content_object = GenericForeignKey('content_type', 'object_id')

    create_datetime = models.DateTimeField(auto_now_add=True)

    valid_data = models.JSONField(
        default=dict, encoder=DjangoJSONEncoder,
        help_text='{"field_name": {"old": old_value, "new": new_value}}')
    raw_data = models.JSONField(
        default=dict, encoder=DjangoJSONEncoder,
        help_text='{"key": {"old": old_value, "new": new_value}}')


class Logging(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE, related_name='+')
    datetime = models.DateTimeField(auto_now_add=True, db_index=True)
    method = models.CharField(max_length=50, db_index=True)
    params = models.JSONField(default=dict, null=True)
    response = models.JSONField(default=dict)
    error = models.BooleanField(db_index=True)

    class Meta:
        indexes = [GinIndex(fields=['params']), GinIndex(fields=['response'])]


class BaseMeasure(BaseBitrixModel):
    code = models.IntegerField()
    is_default = models.BooleanField()
    title = models.CharField(max_length=257)
    symbol_intl = models.CharField(max_length=257, blank=True)
    symbol_letter_intl = models.CharField(max_length=257, blank=True)
    symbol_rus = models.CharField(max_length=257, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = BaseBitrixModel.Meta.unique_together + [
            ['integration', 'code'],
        ]


class Measure(BaseMeasure):
    pass


class BaseProduct(BaseBitrixModel):
    name = models.CharField(max_length=257, blank=True)
    description = models.TextField(blank=True)
    active = models.BooleanField(blank=True, null=True)
    price = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class Product(BaseProduct):
    catalog_id = models.IntegerField(blank=True, null=True)
    measure = models.ForeignKey(
        'bitrixapp.Measure', on_delete=models.SET_NULL,
        blank=True, null=True,
        related_name='products')


class BaseDealProductRows(BaseBitrixModel):
    price = models.DecimalField(
        max_digits=32, decimal_places=2,
        blank=True, null=True)
    quantity = models.DecimalField(
        max_digits=32, decimal_places=4,
        blank=True, null=True)
    tax_rate = models.IntegerField(blank=True, null=True)
    tax_included = models.BooleanField(blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True


class DealProductRows(BaseDealProductRows):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='deal_productrows',)
    product = models.ForeignKey(
        'bitrixapp.Product', on_delete=models.CASCADE,
        related_name='productrows')


class TaskPriorityChoices(IntegerChoices):
    hight = 2, 'Высокий'
    medium = 1, 'Средний'  # default
    low = 0, 'Низкий'


class TaskStatusChoices(IntegerChoices):
    waiting = 2, 'Ждет выполнения'  # default
    in_progress = 3, 'Выполняется'
    awaiting = 4, 'Ожидает контроля'
    completed = 5, 'Завершена'
    postponed = 6, 'Отложена'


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

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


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


class BaseCurrency(BaseBitrixModel):
    bx_id = models.CharField(
        verbose_name='Код валюты', max_length=16)
    amount_cnt = models.IntegerField(
        verbose_name='Номинал', blank=True, null=True)
    amount = models.DecimalField(
        verbose_name='Курс обмена', max_digits=32, decimal_places=4,
        blank=True, null=True, default=None)
    full_name = models.CharField(
        verbose_name='Название', max_length=257, blank=True)
    format_string = models.CharField(
        verbose_name='Строка формата для вывода валюты', max_length=16,
        blank=True)
    base = models.BooleanField(blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.full_name}'


class Currency(BaseCurrency):
    pass


class BaseCrmCategory(BaseBitrixModel):
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    name = models.CharField(max_length=255)
    sort = models.PositiveSmallIntegerField()
    isDefault = models.BooleanField(default=False)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.entityTypeId} - {self.name}'


class CrmCategory(BaseCrmCategory):
    pass


class BaseCrmQuote(BaseBitrixModel):
    bx_id = models.IntegerField(
        blank=True, null=True, db_index=True)
    sync_datetime = models.DateTimeField(
        blank=True, null=True)

    begindate = models.DateTimeField(
        blank=True, null=True)
    closedate = models.DateTimeField(
        blank=True, null=True)
    closed = models.BooleanField(
        blank=True, null=True)
    comments = models.TextField(
        blank=True)
    content = models.TextField(
        blank=True)
    date_create = models.DateTimeField(
        blank=True, null=True)
    date_modify = models.DateTimeField(
        blank=True, null=True)
    opened = models.BooleanField(
        blank=True, null=True)
    opportunity = models.DecimalField(
        blank=True, null=True, max_digits=32, decimal_places=2)
    quote_number = models.CharField(
        blank=True, max_length=255)
    tax_value = models.DecimalField(
        blank=True, null=True, max_digits=32, decimal_places=2)
    terms = models.TextField(
        blank=True)
    title = models.CharField(
        blank=True, max_length=1000)
    utm_campaign = models.CharField(
        blank=True, max_length=1000)
    utm_content = models.CharField(
        blank=True, max_length=1000)
    utm_medium = models.CharField(
        blank=True, max_length=1000)
    utm_sourse = models.CharField(
        blank=True, max_length=1000)
    utm_term = models.CharField(
        blank=True, max_length=1000)

    assigned_by_bx_id = models.IntegerField(
        blank=True, null=True)
    company_bx_id = models.IntegerField(
        blank=True, null=True)
    contact_bx_id = models.IntegerField(
        blank=True, null=True)
    created_by_bx_id = models.IntegerField(
        blank=True, null=True)
    currency_bx_id = models.IntegerField(
        blank=True, null=True)
    deal_bx_id = models.IntegerField(
        blank=True, null=True)
    lead_bx_id = models.IntegerField(
        blank=True, null=True)
    location_bx_id = models.IntegerField(
        blank=True, null=True)
    modify_by_bx_id = models.IntegerField(
        blank=True, null=True)
    mycompany_bx_id = models.IntegerField(
        blank=True, null=True)
    person_type_bx_id = models.IntegerField(
        blank=True, null=True)
    # здесь будет Status.status_id, а не Status.bx_id
    status_bx_id = models.CharField(
        blank=True, max_length=64)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class CrmQuote(BaseCrmQuote):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE, related_name='+', 
        blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    created_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE, related_name='+', 
        blank=True, null=True)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    lead = models.ForeignKey(
        'bitrixapp.Lead', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    # location = models.ForeignKey(
    #     'bitrixapp.', on_delete=models.CASCADE, related_name='+',
    #     blank=True, null=True)
    modify_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    mycompany = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    # person_type = models.ForeignKey(
    #     'bitrixapp.', on_delete=models.CASCADE, related_name='+',
    #     blank=True, null=True)
    status = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)


class BaseCrmQuoteUserField(BaseUserField):
    bx_id = models.IntegerField(
        blank=True, null=True, db_index=True)
    sync_datetime = models.DateTimeField(
        blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True


class CrmQuoteUserField(BaseCrmQuoteUserField):
    pass


class BaseCrmType(BaseBitrixModel):
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    title = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.entityTypeId} - {self.title}'


class CrmType(BaseCrmType):
    pass


class BaseCrmItem(BaseBitrixModel):
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    title = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.entityTypeId} - {self.title}'


class CrmItem(BaseCrmItem):
    category = models.ForeignKey(
        'bitrixapp.CrmCategory', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)
    stage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)
    assignedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)


class BaseCrmItemField(BaseBitrixModel):
    bx_id = models.CharField(max_length=128)  # f'{entityTypeId}_{name}'
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    name = models.CharField(max_length=128)
    type = models.CharField(max_length=64)
    isMultiple = models.BooleanField(default=False)
    title = models.CharField(max_length=255)
    upperName = models.CharField(max_length=64)
    settings = models.JSONField(
        blank=True, default=dict, encoder=DjangoJSONEncoder)
    items = models.JSONField(
        blank=True, default=list, encoder=DjangoJSONEncoder)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.bx_id} - {self.title}'


class CrmItemField(BaseCrmItemField):
    pass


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


class ListenSignal(models.Model):
    """
    Connect bizproc to signals
    """
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='+')
    signal_name = models.CharField('Название события', max_length=257)
    bizproc_template_label = models.CharField(
        'Название бизнес-процесса', max_length=257)
    bizproc_template_id = models.CharField(max_length=10)

    def __str__(self):
        return f'{self.integration} {self.signal_name}'


class Tariff(models.Model):
    name = models.CharField(
        verbose_name='Название тарифа', max_length=255)
    is_basic = models.BooleanField(
        verbose_name='Минимальный базовый тариф',
        blank=True, null=True, default=None, unique=True,
        choices=((True, 'Да'), (None, 'Нет')))
    is_trial = models.BooleanField(
        verbose_name='Триальный тариф',
        blank=True, null=True, default=None, unique=True,
        choices=((True, 'Да'), (None, 'Нет')))
    is_hidden = models.BooleanField(
        verbose_name='Скрытый', default=False)
    uuid = models.UUIDField(
        verbose_name='UUID тарифа', editable=False, default=uuid4, unique=True)
    description = models.TextField(
        verbose_name='Описание тарифа', blank=True)
    validity = models.PositiveSmallIntegerField(
        verbose_name='Срок действия тарифа в месяцах', default=1)
    amount = models.DecimalField(
        verbose_name='Стоимость тарифа в рублях', max_digits=32,
        decimal_places=2)
    scopes = models.JSONField(
        verbose_name='Возможности', blank=True, default=dict)

    class Meta:
        verbose_name = 'Тариф'
        verbose_name_plural = 'Тарифы'

    def __str__(self):
        return f'{self.name}'


# TODO возможно стоит убрать blank=True, null=True из subscription_start и
#  subscription_end т.к. тариф теперь обязателен
class IntegrationSubscription(models.Model):
    integration = models.OneToOneField(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='subscription', verbose_name='Интеграция')
    tariff =  models.ForeignKey(
        'bitrixapp.Tariff', on_delete=models.PROTECT,
        related_name='subscriptions', verbose_name='Тариф')
    auto_renewal = models.BooleanField(
        verbose_name='Автоматическое продление подписки', default=False,
        help_text='Должно включаться автоматически после успешного платежа')
    is_trial = models.BooleanField(
        verbose_name='Пробный период', default=False)
    subscription_start = models.DateTimeField(
        verbose_name='Дата начала подписки на тариф',
        blank=True, null=True)
    subscription_end = models.DateTimeField(
        verbose_name='Дата окончания действия тарифа',
        blank=True, null=True)

    class Meta:
        verbose_name = 'Подписка интеграции'
        verbose_name_plural = 'Подписки интеграций'

    def __str__(self) -> str:
        return f'{self.integration} - {self.tariff}'

    @property
    def subscription_active(self):
        end = self.subscription_end
        return end and (localtime(end).date() >= localtime(now()).date())


class BaseCrmSmartInvoice(BaseBitrixModel):
    title = models.CharField(max_length=255, blank=True)
    xmlId = models.CharField(max_length=255, blank=True)
    opened = models.BooleanField(blank=True, null=True, default=False)
    comments = models.TextField(blank=True)
    sourceId = models.CharField(max_length=100, blank=True)
    taxValue = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    begindate = models.DateTimeField(blank=True, null=True)
    closedate = models.DateTimeField(blank=True, null=True)
    movedTime = models.DateTimeField(blank=True, null=True)
    parentId2 = models.IntegerField(blank=True, null=True)
    parentId7 = models.IntegerField(blank=True, null=True)
    webformId = models.IntegerField(blank=True, null=True)
    # Обязательное, если используется режим налога на документ
    locationId = models.CharField(max_length=255, blank=True)
    createdTime = models.DateTimeField(blank=True, null=True)
    opportunity = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    updatedTime = models.DateTimeField(blank=True, null=True)
    entityTypeId = models.PositiveSmallIntegerField(
        blank=True, null=True, db_index=True)
    accountNumber = models.CharField(max_length=255, blank=True)
    sourceDescription = models.CharField(max_length=255, blank=True)
    isManualOpportunity = models.BooleanField(
        blank=True, null=True, default=False)
    # utmSource = None
    # utmMedium = None
    # utmCampaign = None
    # utmContent = None 
    # utmTerm = None

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} - {self.bx_id} - {self.title}'


class CrmSmartInvoice(BaseCrmSmartInvoice):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='invoices', blank=True, null=True)
    movedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_moved_by', blank=True, null=True)
    mycompany = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='invoices_mycompany', blank=True, null=True)
    stage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='invoices_stage', blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='invoices_company', blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.SET_NULL,
        related_name='invoices', blank=True, null=True)
    createdBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_created_by', blank=True, null=True)
    updatedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_updated_by', blank=True, null=True)
    category = models.ForeignKey(
        'bitrixapp.CrmCategory', on_delete=models.SET_NULL,
        related_name='invoices', blank=True, null=True)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.SET_NULL,
        related_name='invoices', blank=True, null=True)
    assignedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_assigned_by', blank=True, null=True)
    previousStage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='invoices_previous_stage', blank=True, null=True)


class BaseCrmItemProductRow(BaseBitrixModel):
    ownerId = models.IntegerField(blank=True, null=True)
    ownerType = models.CharField(
        choices=EntityTypeAbbr.choices, max_length=3, blank=True, null=True)
    productName = models.CharField(
        max_length=255, blank=True, null=True)
    price = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceAccount = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceExclusive = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceNetto = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceBrutto = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    quantity = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    discountTypeId = models.PositiveSmallIntegerField(default=2)
    discountRate = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    discountSum = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    taxRate = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    taxIncluded = models.BooleanField(blank=True, null=True, default=False)
    customized = models.BooleanField(blank=True, null=True, default=True)
    measureName = models.CharField(max_length=100, blank=True, null=True)
    sort = models.IntegerField(blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} - {self.bx_id} - {self.productName}'


class CrmItemProductRow(BaseCrmItemProductRow):
    measure = models.ForeignKey(
        'bitrixapp.Measure', on_delete=models.SET_NULL,
        related_name='item_productrows', blank=True, null=True)
    owner_smart_invoice = models.ForeignKey(
        'bitrixapp.CrmSmartInvoice', on_delete=models.SET_NULL,
        related_name='invoice_productrows', blank=True, null=True)
    product = models.ForeignKey(
        'bitrixapp.Product', on_delete=models.SET_NULL,
        related_name='item_productrows', blank=True, null=True)
