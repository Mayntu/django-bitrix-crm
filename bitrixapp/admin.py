from django.contrib import admin

from bitrixapp.models import Company, Contact, Deal, DealCategory, \
    DealContact, DealUserField, Department, Diff, Logging, \
    Requisite, Status, Task, WebhookLock


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'integration', 'bx_id']


@admin.register(Requisite)
class RequisiteAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name',
    ]
    list_display = ['integration', 'bx_id', 'name']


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
    list_display = [
        'integration', 'bx_id', 'name', 'last_name', 'phone']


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


@admin.register(DealCategory)
class DealCategoryAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name',
    ]
    list_display = ['integration', 'bx_id', 'name']


@admin.register(Diff)
class DiffAdmin(admin.ModelAdmin):
    list_display = ['content_type', 'object_id', 'create_datetime']
    search_fields = ['object_id']


@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name', 'status_id', 'category_id',
        'entity_id',
    ]
    list_display = [
        'integration', 'bx_id', 'name', 'status_id', 'category_id',
        'entity_id',
    ]


@admin.register(WebhookLock)
class WebhookLockAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration']
    list_display = ['integration', 'event', 'entity_id', 'task_id', 'task_eta']
    search_fields = ['integration__endpoint', 'event', 'entity_id']


@admin.register(Logging)
class LoggingAdmin(admin.ModelAdmin):
    list_display = [
        'integration', 'date', 'method', 'error', 'response', 'params'
    ]
    search_fields = [
        'integration__endpoint', 'method', 'error', 'response', 'params'
    ]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
