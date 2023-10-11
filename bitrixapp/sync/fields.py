import logging
from datetime import datetime, date

from rest_framework import serializers
from rest_framework.fields import EmailField

try:
    import phonenumbers

    use_phonenumbers = True
    E164 = phonenumbers.PhoneNumberFormat.E164
except ImportError:
    use_phonenumbers = False

try:
    import pytz

    UTC = pytz.UTC
except ImportError:
    from zoneinfo import ZoneInfo

    UTC = ZoneInfo('UTC')


logger = logging.getLogger(__name__)


class MultiFieldMixin:
    """
    В crm есть множественные поля, такие как PHONE, EMAIL, WEB и IM.
    Обычно их обрабатывают так:

    .. code-block:: python

        class PhoneSerializer(Serializer):
            VALUE = CharField()

        class ContactSerializer(Serializer):
            PHONE = PhoneSerializer(many=True)  # PHONE = [{'VALUE': '123'}]

    Данный миксин предназначен для случаев, когда необходимо получить не
    список вложенных элементов, а сразу первое значение из него:

    .. code-block:: python

        class PhoneMultiField(MultiFieldMixin, CharField):
            pass

        class ContactSerializer(Serializer):
            PHONE = PhoneMultiField()  # PHONE = '123'
    """
    default_error_messages = {
        'wrong_structure': 'data must be a list of dicts with VALUE key',
    }

    def to_internal_value(self, data):
        try:
            data = data[0]['VALUE']
        except (LookupError, TypeError):
            self.fail('wrong_structure')

        value = super().to_internal_value(data)
        return value

    def to_representation(self, value):
        value = super().to_representation(value)
        r12n = [{
            'VALUE': value,
        }]
        return r12n


class BooleanField(serializers.BooleanField):
    """
    Похоже, что в битриксе в качестве отрицательного значения булева поля
    может использоваться пустая строка.
    """

    def run_validation(self, data=serializers.empty):
        if data == '':
            data = False
        return super().run_validation(data)


class CharField(serializers.CharField):
    """
    У текстовых полей в битрксе два возможных "пустых" значения: '' и None.
    Для django в базе лучше держать только '', поэтому приводим всё к одному
    виду.
    """

    def run_validation(self, data=serializers.empty):
        if data is None:
            data = ''
        return super().run_validation(data)


class CharMultiField(MultiFieldMixin, CharField):
    """
    Для электронной почты и других текстовых мультиполей
    """


class DateTimeField(serializers.DateTimeField):

    def run_validation(self, data=serializers.empty):
        if data == '':
            data = None
        return super().run_validation(data)


class DateField(DateTimeField):
    """
    Похоже, что в битриксе могут быть только datetime поля
    """

    def to_internal_value(self, value):
        value = super().to_internal_value(value)
        if isinstance(value, datetime):
            value = value.date()
        return value

    def to_representation(self, value):
        if isinstance(value, date):
            value = datetime.combine(value, datetime.min.time(), tzinfo=UTC)
        return super().to_representation(value)


class MoneyField(serializers.DecimalField):
    """
    Приходит в виде "111|RUB"
    """

    def to_internal_value(self, data):
        divider = '|'
        if isinstance(data, str) and divider in data:
            data = data.split(divider)[0]
        return super().to_internal_value(data)


class PhoneField(CharField):
    """
    Для простых текстовых полей, содержащих телефон
    """

    def to_internal_value(self, data):
        """
        Пробуем три способа нормализации, чтобы распознать телефон из строки.
        Способы применяются последовательно, т.е. каждый следующий принимает
        значение, уже обработанное предыдущим.
        """
        normalizers = [
            lambda x: x,
            lambda x: x.split('#')[0],
            lambda x: x.replace('+8', '+7', 1).replace('\t', ''),
            lambda x: ''.join(y for y in x if y == '+' or y.isdigit()),
        ]

        value = super().to_internal_value(data)

        if value and use_phonenumbers:
            for i, normalizer in enumerate(normalizers, start=1):
                value = normalizer(value)
                try:
                    # TODO Возможно, имеет смысл в настройках интеграции
                    #  указывать основной языковой код и включать
                    #  соответствующий язык при обработке. Код можно будет
                    #  получить через django.utils.translation.get_language.
                    #  Это, конечно, не готовый регион, но хоть что-то.
                    numobj = phonenumbers.parse(value, 'RU')
                    value = phonenumbers.format_number(numobj, E164)
                except phonenumbers.NumberParseException as e:
                    if i == len(normalizers):
                        logger.debug(f'Failed to parse phone number "{data}"')
                else:
                    break

        return value


class PhoneMultiField(MultiFieldMixin, PhoneField):
    """
    Для списочных полей вида ``[{'VALUE': '+79111111111'}]``
    """
    pass


class EmailMultiField(MultiFieldMixin, EmailField):
    """
    Для списочных полей вида ``[{'VALUE': 'test@test.com'}]``
    """
    pass


class DownloadFileField(CharField):
    default_error_messages = {
        'wrong_structure': 'data must be a dict with downloadUrl key',
    }

    def to_internal_value(self, data):
        try:
            value = data['downloadUrl']
        except (LookupError, TypeError):
            self.fail('wrong_structure')
        return super().to_internal_value(value)

    def to_representation(self, value):
        value = super().to_representation(value)
        r12n = [{
            'downloadUrl': value,
        }]
        return r12n
