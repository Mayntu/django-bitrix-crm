from rest_framework import serializers


class CharField(serializers.CharField):
    """
    При синхронизации битрикс отдаёт пустые текстовые поля как None,
    в то время как в django эти поля обычно хранятся в виде пустой строки.
    Данное поле выполняет автоматическую конвертацию этих значений.
    """

    def validate_empty_values(self, data):
        if data is None:
            data = ''
        return super().validate_empty_values(data)

    def to_representation(self, value):
        value = super().to_representation(value)
        if value == '':
            return None
        return value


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
