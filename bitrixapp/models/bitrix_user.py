from django.conf import settings
from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseBitrixUser(BaseBitrixModel):
    active = models.BooleanField(
        verbose_name='Активность', default=True, db_index=True)

    name = models.CharField(
        verbose_name='Имя', max_length=255, blank=True, db_index=True)
    last_name = models.CharField(
        verbose_name='Фамилия', max_length=255, blank=True, db_index=True)
    second_name = models.CharField(
        verbose_name='Отчество', max_length=255, blank=True, db_index=True)

    email = models.CharField(
        verbose_name='E-Mail', max_length=254, blank=True, db_index=True)

    time_zone = models.CharField(max_length=40, blank=True)
    # TODO уточнить, возможно это должен быть null-абельный decimal
    time_zone_offset = models.SmallIntegerField(
        verbose_name='Часовой пояс (сдвиг)', default=0)

    personal_birthday = models.DateTimeField(
        verbose_name='Дата рождения', blank=True, null=True)
    personal_phone = models.CharField(
        verbose_name='Личный телефон', max_length=255, blank=True, db_index=True)
    personal_mobile = models.CharField(
        verbose_name='Личный мобильный', max_length=255, blank=True, db_index=True)
    personal_city = models.CharField(
        verbose_name='Город проживания', max_length=255, blank=True)
    personal_state = models.CharField(
        verbose_name='Регион проживания', max_length=255, blank=True)
    personal_country = models.CharField(
        verbose_name='Страна проживания', max_length=255, blank=True)

    work_company = models.CharField(
        verbose_name='Компания', max_length=255, blank=True)
    work_department = models.CharField(
        verbose_name='Подразделение', max_length=255, blank=True)
    work_position = models.CharField(
        verbose_name='Должность', max_length=255, blank=True, db_index=True)
    work_phone = models.CharField(
        verbose_name='Рабочий телефон', max_length=255, blank=True)
    work_city = models.CharField(
        verbose_name='Город работы', max_length=255, blank=True)
    work_state = models.CharField(
        verbose_name='Регион работы', max_length=255, blank=True)
    work_country = models.CharField(
        verbose_name='Страна работы', max_length=255, blank=True)

    is_admin = models.BooleanField(
        verbose_name='Администратор в Битрикс24', default=False)
    # поля can_* задают доступ на уровне приложения
    can_do_anything = models.BooleanField(
        verbose_name='Полный доступ', default=False)

    newsletter = models.BooleanField(
        verbose_name='Рассылка новостей', default=True,
        help_text='Об изменениях в приложениях, реклама новых и т.п.')
    newsletter_unsubscribe_token = models.UUIDField(
        verbose_name='Токен для отключения рассылки новостей',
        blank=True, null=True, unique=True)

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
    # в боевых проектах related_name необходимо заменять на bitrix_user
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        related_name='bitrixapp_bitrix_user', blank=True, null=True, default=None)
    departments = models.ManyToManyField(
        'bitrixapp.Department', blank=True)
