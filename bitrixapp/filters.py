from django.http import QueryDict
from oauth_client.models import Integration

try:
    from django_filters import FilterSet
except ImportError:
    FilterSet = object


class IntegrationQuerySetMixin(FilterSet):
    def __init__(self, integration: Integration, *args, **kwargs):
        for name, f in self.base_filters.items():
            if hasattr(f, 'queryset'):
                f.queryset = f.queryset.filter(integration=integration)

        super().__init__(*args, **kwargs)


class InitialAsDefaultFilterSet(FilterSet):
    def __init__(self, data=None, *args, **kwargs):
        if data is None:
            data = QueryDict()

        # get a mutable copy of the QueryDict
        data = data.copy()

        for name, f in self.base_filters.items():
            initial = f.extra.get('initial')

            # filter param is either missing or empty, use initial as default
            if not data.get(name) and initial:
                data[name] = initial

        super().__init__(data, *args, **kwargs)


class BitrixappFilterSet(IntegrationQuerySetMixin, InitialAsDefaultFilterSet):
    pass
