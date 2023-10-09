import datetime

from django.forms import DateInput, DateTimeInput
from django.utils.timezone import localtime


class Html5DateWidget(DateInput):
    input_type = 'date'

    def __init__(self, attrs=None, format=None):
        if not attrs:
            attrs = {}
        attrs['class'] = 'datepicker'
        super().__init__(attrs, format)

    def format_value(self, value):
        try:
            if value is None or value == '':
                return value
            if isinstance(value, str):
                return datetime.date.fromisoformat(value).isoformat()
            if isinstance(value, datetime.date):
                return value.isoformat()
            if isinstance(value, datetime.datetime):
                return localtime(value).date().isoformat()
        except ValueError:
            return ''
        raise NotImplementedError()


class Html5DateTimeWidget(DateTimeInput):
    input_type = 'datetime-local'

    def __init__(self, attrs=None, format=None):
        if not attrs:
            attrs = {}
        attrs['class'] = 'datetimepicker'
        super().__init__(attrs, format)

    def format_value(self, value):
        try:
            if value is None or value == '':
                return value
            if isinstance(value, str):
                if 'T' in value:
                    return datetime.datetime.fromisoformat(value).isoformat()
                else:
                    return datetime.datetime.strptime(value,
                                                      '%d.%m.%Y %H:%M').isoformat()
            if isinstance(value, datetime.datetime):
                if value.tzinfo:
                    return localtime(value).isoformat()
                else:
                    return value.isoformat()
        except ValueError:
            return ''
        raise NotImplementedError()
