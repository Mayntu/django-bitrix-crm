from django import forms
from django.forms import BaseModelFormSet


class BitrixEntrypointGETForm(forms.Form):
    DOMAIN = forms.CharField()
    PROTOCOL = forms.IntegerField()
    LANG = forms.CharField()
    APP_SID = forms.CharField()


class BitrixEntrypointPOSTForm(forms.Form):
    AUTH_ID = forms.CharField()
    AUTH_EXPIRES = forms.IntegerField()
    REFRESH_ID = forms.CharField()
    member_id = forms.CharField()
    status = forms.CharField()
    PLACEMENT = forms.CharField()
    PLACEMENT_OPTIONS = forms.JSONField(required=False)


class TariffPayerForm(forms.Form):
    payer_name = forms.CharField(label='ФИО')
    payer_phone = forms.CharField(label='Телефон')
    payer_email = forms.EmailField(label='Email')


class BaseInstanceKwargsModelFormSet(BaseModelFormSet):

    def __init__(self, instance_kwargs: dict, *args, **kwargs):
        self.instance_kwargs = instance_kwargs
        super().__init__(*args, **kwargs)

    def save_new(self, form, commit=True):
        for k, v in self.instance_kwargs.items():
            setattr(form.instance, k, v)
        return super().save_new(form, commit)
