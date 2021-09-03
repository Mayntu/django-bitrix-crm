from django.contrib import admin

from bitrixapp.models import Company, Contact, Deal, DealContact, DealUserField


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['integration', 'bx_id', 'title']


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name', 'last_name', 'phone',
    ]
    list_display = ['integration', 'bx_id', 'name', 'last_name', 'phone']


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    raw_id_fields = ['company']
    list_display = ['integration', 'bx_id', 'title']


@admin.register(DealContact)
class DealContactAdmin(admin.ModelAdmin):
    raw_id_fields = ['deal', 'contact']
    list_display = ['__str__']


@admin.register(DealUserField)
class DealUserFieldAdmin(admin.ModelAdmin):
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']
