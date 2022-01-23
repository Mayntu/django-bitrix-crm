from typing import List

from bitrixapp.sync.base import BaseSync
from bitrixapp.sync.fields import CharField
from rest_framework import serializers

from .api_mixins import UserDepartmentApiMixin
from ..models import Department


class SyncDepartmentSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name')
    PARENT = serializers.IntegerField(
        source='parent.bx_id', allow_null=True, required=False)
    UF_HEAD =  serializers.IntegerField(
        source='head.bx_id', allow_null=True, required=False)

    class Meta:
        model = Department
        fields = [
            'ID', 'NAME', 'PARENT', 'UF_HEAD'
        ]


class SyncDepartment(UserDepartmentApiMixin, BaseSync):
    model = Department
    serializer = SyncDepartmentSerializer
    api_method_get = 'department.get'
    api_method_list = 'department.get'

    def from_valid_data(self, integration, valid_data, **kwargs):
        head_id = valid_data.pop('head', {}).get('bx_id', None)
        parent_id = valid_data.pop('parent', {}).get('bx_id', None)

        department, created = super().from_valid_data(
            integration, valid_data, **kwargs)

        update_fields = []
        update_fields += self.attach_parent(
            integration, department, parent_id, save=False)
        update_fields += self.attach_head(
            integration, department, head_id, save=False)
        if update_fields:
            department.save(update_fields=update_fields)

        return department, created

    def attach_parent(self, integration, department, parent_id,
                      save: bool = True) -> List[str]:
        update_fields = self.attach_related(
            integration=integration, instance=department, field_name='parent',
            entity='department', external_id=parent_id, save=save)
        return update_fields

    def attach_head(self, integration, department, head_id,
                    save: bool = True) -> List[str]:
        update_fields = self.attach_related(
            integration=integration, instance=department, field_name='head',
            entity='user', external_id=head_id, save=save)
        return update_fields
