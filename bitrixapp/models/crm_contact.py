from django.db import models

from bitrixapp.models.base import BaseBitrixModel, BaseUserField


class BaseContact(BaseBitrixModel):
    name = models.CharField(max_length=255, blank=True)
    second_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    comments = models.TextField(blank=True)

    phone = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name} {self.last_name}'


class Contact(BaseContact):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL, related_name='+',
        blank=True, null=True)
    honorific = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL, related_name='+',
        limit_choices_to={'entity_id': 'HONORIFIC'},
        blank=True, null=True)


class BaseContactUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class ContactUserField(BaseContactUserField):
    pass
