from django.forms import ModelChoiceField, ModelMultipleChoiceField

from bitrixapp.autocomplete.utils import label_from_instance
from bitrixapp.models import BitrixModel


class Bitrix24EntityChoiceFieldMixin:

    def label_from_instance(self, obj: BitrixModel) -> str:
        return label_from_instance(obj)


class Bitrix24EntityChoiceField(Bitrix24EntityChoiceFieldMixin,
                                ModelChoiceField):
    pass


class Bitrix24EntityMultipleChoiceField(Bitrix24EntityChoiceFieldMixin,
                                        ModelMultipleChoiceField):
    pass
