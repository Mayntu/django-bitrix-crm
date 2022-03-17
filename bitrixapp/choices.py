from django.db.models import TextChoices


class ActivityDirection(TextChoices):
    INCOMING = '1', 'Входящее'
    OUTGOING = '2', 'Исходящее'


class ActivityNotifyType(TextChoices):
    EMPTY = '0', ''
    MINUTE = '1', 'мин.'
    HOUR = '2', 'ч.'
    DAY = '3', 'дн.'


class ActivityPriority(TextChoices):
    EMPTY = '0', ''
    LOW = '1', 'низкая'
    AVERAGE = '2', 'средняя'
    HIGH = '3', 'высокая'


class ActivityStatus(TextChoices):
    EMPTY = '0', ''
    WAITING = '1', 'Ожидается'
    COMPLETED = '2', 'Завершено'
    AUTO_COMPLETED = '3', 'Завершено автоматически'


class ActivityType(TextChoices):
    EMPTY = '0', ''
    MEETING = '1', 'Встреча'
    CALL = '2', 'Звонок'
    TASK = '3', 'Задача'
    VISIT = '4', 'Визит'
    EMAIL = '5', 'Письмо'
    CALLING = '6', 'Обзвон'


class CrmContentType(TextChoices):
    EMPTY = '0', ''
    PLAIN_TEXT = '1', 'Plain text'
    BBCODE = '2', 'bbCode'
    HTML = '3', 'HTML'


class OwnerType(TextChoices):
    LEAD = '1', 'Лид'
    DEAL = '2', 'Сделка'
    CONTACT = '3', 'Контакт'
    COMPANY = '4', 'Компания'
    INVOICE = '5', 'Счет'
    OFFER = '7', 'Предложение'
    REQUISITES = '8', 'Реквизиты'
