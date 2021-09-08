from rest_framework import serializers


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


class DateTimeField(serializers.DateTimeField):

    def run_validation(self, data=serializers.empty):
        if data == '':
            data = None
        return super().run_validation(data)


class PhoneField(CharField):
    default_error_messages = {
        'wrong_structure': 'data must be a list of dicts with VALUE key',
    }

    def to_internal_value(self, data):
        try:
            value = data[0]['VALUE']
        except (LookupError, TypeError):
            self.fail('wrong_structure')
        return super().to_internal_value(value)

    def to_representation(self, value):
        value = super().to_representation(value)
        r12n = [{
            'VALUE': value,
        }]
        return r12n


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
