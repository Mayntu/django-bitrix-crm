from django.db.models import IntegerChoices, TextChoices


class SubscriptionCheckResult(IntegerChoices):
    ALLOWED = 100
    EXPIRED = 200
    LIMITED = 300
    UNAVAILABLE = 400


class ActivityDirection(IntegerChoices):
    INCOMING = 1, 'Входящее'
    OUTGOING = 2, 'Исходящее'


class ActivityNotifyType(IntegerChoices):
    EMPTY = 0, ''
    MINUTE = 1, 'мин.'
    HOUR = 2, 'ч.'
    DAY = 3, 'дн.'


class ActivityPriority(IntegerChoices):
    EMPTY = 0, ''
    LOW = 1, 'низкая'
    AVERAGE = 2, 'средняя'
    HIGH = 3, 'высокая'


class ActivityStatus(IntegerChoices):
    EMPTY = 0, ''
    WAITING = 1, 'Ожидается'
    COMPLETED = 2, 'Завершено'
    AUTO_COMPLETED = 3, 'Завершено автоматически'


class ActivityType(IntegerChoices):
    EMPTY = 0, ''
    MEETING = 1, 'Встреча'
    CALL = 2, 'Звонок'
    TASK = 3, 'Задача'
    VISIT = 4, 'Визит'
    EMAIL = 5, 'Письмо'
    CALLING = 6, 'Обзвон'


class CrmContentType(IntegerChoices):
    EMPTY = 0, ''
    PLAIN_TEXT = 1, 'Plain text'
    BBCODE = 2, 'bbCode'
    HTML = 3, 'HTML'


class EntityType(IntegerChoices):
    """
    Отрицательных в битриксе нет, они добавлены для удобства, чтобы можно было
    из одного класса указать на любой тип сущности
    """
    DEPARTMENT = -2, 'Отдел'
    USER = -1, 'Сотрудник'

    LEAD = 1, 'Лид'
    DEAL = 2, 'Сделка'
    CONTACT = 3, 'Контакт'
    COMPANY = 4, 'Компания'
    INVOICE = 5, 'Счет'
    OFFER = 7, 'Предложение'
    REQUISITES = 8, 'Реквизиты'
    SMART_INVOICE = 31, 'Новый Счет'


OwnerType = EntityType


# https://dev.1c-bitrix.ru/api_d7/bitrix/crm/crm_owner_type/identifiers.php
class EntityTypeAbbr(TextChoices):
    LEAD = 'L', 'Лид'
    DEAL = 'D', 'Сделка'
    CONTACT = 'C', 'Контакт'
    COMPANY = 'CO', 'Компания'
    INVOICE = 'I', 'Счет'
    QUOTE = 'Q', 'Предложение'
    ORDER = 'O', 'Заказы'
    SMART_INVOICE = 'SI', 'Новый Счет'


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


class SMSProviders(TextChoices):
    SMSC = 'smsc', 'SMSC'
    SMSRU = 'smsru', 'SMSRU'


class BitrixFieldType(TextChoices):
    ADDRESS = 'address'
    BOOLEAN = 'boolean'
    CHAR = 'char'
    CRM = 'crm'
    CRM_CATEGORY = 'crm_category'
    CRM_COMPANY = 'crm_company'
    CRM_CONTACT = 'crm_contact'
    CRM_CURRENCY = 'crm_currency'
    CRM_ENTITY = 'crm_entity'
    CRM_LEAD = 'crm_lead'
    CRM_QUOTE = 'crm_quote'
    CRM_STATUS = 'crm_status'
    DATE = 'date'
    DATETIME = 'datetime'
    DOUBLE = 'double'
    EMPLOYEE = 'employee'
    ENUMERATION = 'enumeration'
    FILE = 'file'
    IBLOCK_ELEMENT = 'iblock_element'
    INTEGER = 'integer'
    LOCATION = 'location'
    MONEY = 'money'
    RESOURCEBOOKING = 'resourcebooking'
    STRING = 'string'
    URL = 'url'
    USER = 'user'
