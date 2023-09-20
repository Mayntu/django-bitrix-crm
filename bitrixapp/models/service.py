from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.indexes import GinIndex
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.utils import timezone

from bitrixapp.choices import EntityType


class WebhookLock(models.Model):
    """
    Deprecated, лочим через redis.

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
    Deprecated, лочим через redis.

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
    """
    Deprecated, логируем в консоль.
    """
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE, related_name='+')
    datetime = models.DateTimeField(auto_now_add=True, db_index=True)
    method = models.CharField(max_length=50, db_index=True)
    params = models.JSONField(default=dict, null=True)
    response = models.JSONField(default=dict)
    error = models.BooleanField(db_index=True)

    class Meta:
        indexes = [GinIndex(fields=['params']), GinIndex(fields=['response'])]


class ListenSignal(models.Model):
    """
    Привязывает сигналы к шаблонам бизнес-процессов. Сохраняет идентификатор,
    название и параметры бизнес-процесса (все данные обновляются при каждом
    сохранении в :class:`bitrixapp.views.signal.ListenSignalCreateView` и
    :class:`bitrixapp.views.signal.ListenSignalUpdateView`).
    """
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='+', verbose_name='Интеграция')
    signal_name = models.CharField(
        verbose_name='Название события', max_length=257)
    bizproc_template_label = models.CharField(
        verbose_name='Название шаблона бизнес-процесса', max_length=257)
    bizproc_template_id = models.CharField(
        verbose_name='Идентификатор шаблона бизнес-процесса', max_length=10)
    bizproc_template_params = models.JSONField(
        verbose_name='Параметры бизнес-процесса', blank=True, default=dict)

    def __str__(self):
        return f'{self.integration} {self.signal_name}'


class DeletionLog(models.Model):
    """
    Для сохранения информации об удалённых сущностях
    """
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='+', verbose_name='Интеграция')
    entityTypeId = models.IntegerField(
        verbose_name='Тип сущности в Битриксе', db_index=True,
        choices=EntityType.choices)
    bx_id = models.IntegerField(
        verbose_name='ID сущности в Битриксе', db_index=True)
    extra = models.JSONField(
        verbose_name='Дополнительная информация', blank=True, default=dict,
        encoder=DjangoJSONEncoder)
    datetime = models.DateTimeField(
        verbose_name='Дата и время', default=timezone.now, db_index=True)

    class Meta:
        verbose_name = 'Лог удаления'
        verbose_name_plural = 'Логи удалений'

    @property
    def entityTypeLabel(self):
        """
        В поле entityTypeId ставить choices нельзя, т.к. у crm_item они всегда
        разные, захардкодить всё не получится
        """
        try:
            return EntityType(self.entityTypeId).label
        except ValueError:
            return str(self.entityTypeId)


class NewsletterMessage(models.Model):
    text = models.TextField(
        verbose_name='Текст',
        help_text='HTML разрешён, но поддерживается частично: ссылки работают, '
                  'а параграфы нет. Ссылки не обязательно писать тегами, '
                  'работает преобразование')
    create_datetime = models.DateTimeField(
        auto_now_add=True)

    class Meta:
        verbose_name = 'Сообщение рассылки новостей'
        verbose_name_plural = 'Сообщения рассылок новостей'

    def __str__(self):
        return f'{self.text[:20]} - {self.create_datetime}'
