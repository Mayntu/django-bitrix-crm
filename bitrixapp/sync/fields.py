from rest_framework import serializers


class BooleanField(serializers.BooleanField):
    """
    Похоже, что в битриксе в качестве отрицательного значения булева поля
    может использоваться пустая строка.
    """

    def validate_empty_values(self, data):
        if data == '':
            data = False
        return super().validate_empty_values(data)


class CharField(serializers.CharField):
    """
    У текстовых полей в битрксе два возможных "пустых" значения: '' и None.
    Для django в базе лучше держать только '', поэтому приводим всё к одному
    виду.
    """

    def validate_empty_values(self, data):
        if data is None:
            data = ''
        return super().validate_empty_values(data)


class DateTimeField(serializers.DateTimeField):

    def validate_empty_values(self, data):
        if data == '':
            data = None
        return super().validate_empty_values(data)


class PhoneField(serializers.CharField):

    def to_internal_value(self, data):
        try:
            value = data[0]['VALUE']
        except (LookupError, TypeError):
            self.fail('invalid')
        return super().to_internal_value(value)

    def to_representation(self, value):
        value = super().to_representation(value)
        r12n = [{
            'VALUE': value,
        }]
        return r12n


class DownloadFileField(serializers.CharField):

    def to_internal_value(self, data):
        try:
            value = data['downloadUrl']
        except (LookupError, TypeError):
            self.fail('invalid')
        return super().to_internal_value(value)

    def to_representation(self, value):
        value = super().to_representation(value)
        r12n = [{
            'downloadUrl': value,
        }]
        return r12n
