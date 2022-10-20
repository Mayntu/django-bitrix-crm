from django.contrib import admin

from bitrixapp.models import Company, Contact, CrmItemProductRow, \
    CrmSmartInvoice, Deal, DealCategory, DealContact, DealUserField, \
    Department, Diff, Logging, Requisite, Status, Task, WebhookLock, \
    WebhookLockOffline, BitrixUser, Lead, LeadUserField, ListenSignal, \
    CrmCategory, CrmType, CrmItem, CrmItemField, TaskElapsedItem, \
    CrmActivity, CrmQuote, CrmQuoteUserField, Tariff, IntegrationSubscription, \
    DeletionLog


@admin.register(BitrixUser)
class BitrixUserAdmin(admin.ModelAdmin):
    search_fields = ['integration__endpoint', 'bx_id']
    list_display = ['__str__', 'integration', 'bx_id']
    raw_id_fields = ['user', 'departments']


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'integration', 'bx_id']
    raw_id_fields = ['parent', 'head']


@admin.register(Requisite)
class RequisiteAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name',
    ]
    list_display = ['integration', 'bx_id', 'name']


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['integration', 'bx_id', 'title']
    raw_id_fields = ['assigned_by']


@admin.register(LeadUserField)
class LeadUserFieldAdmin(admin.ModelAdmin):
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['integration', 'bx_id', 'title']
    raw_id_fields = ['assigned_by']


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name', 'last_name', 'phone',
    ]
    list_display = [
        'integration', 'bx_id', 'name', 'last_name', 'phone']
    raw_id_fields = ['assigned_by']


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    raw_id_fields = ['company', 'assigned_by']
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
        'entity_id', 'semantics',
    ]


@admin.register(WebhookLock)
class WebhookLockAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration']
    list_display = ['integration', 'event', 'entity_id', 'task_id', 'task_eta']
    list_filter = ['integration', 'event']
    search_fields = ['integration__endpoint', 'event', 'entity_id']


@admin.register(WebhookLockOffline)
class WebhookLockOfflineAdmin(admin.ModelAdmin):
    search_fields = ['integration__endpoint']


@admin.register(Logging)
class LoggingAdmin(admin.ModelAdmin):
    list_display = [
        'integration', 'datetime', 'method', 'error', 'response', 'params'
    ]
    list_filter = [
        'integration', 'method', 'error',
    ]
    search_fields = [
        'integration__endpoint', 'method', 'error', 'response', 'params'
    ]
    readonly_fields = ['datetime']


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]


@admin.register(TaskElapsedItem)
class TaskElapsedItemAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration', 'task', 'user']
    search_fields = [
        'integration__endpoint', 'bx_id', 'task__bx_id', 'user__bx_id',
    ]


@admin.register(CrmCategory)
class CrmCategoryAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']


@admin.register(CrmQuote)
class CrmQuoteAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration', 'assigned_by', 'company', 'contact',
                     'created_by', 'currency', 'deal', 'lead', 'modify_by',
                     'mycompany', 'status']
    search_fields = ['integration__endpoint', 'bx_id', 'title']


@admin.register(CrmQuoteUserField)
class CrmQuoteUserFieldAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']


@admin.register(CrmType)
class CrmTypeAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']


@admin.register(CrmItem)
class CrmItemAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration', 'category', 'stage', 'assignedBy']
    search_fields = ['integration__endpoint', 'entityTypeId']


@admin.register(CrmItemField)
class CrmItemFieldAdmin(admin.ModelAdmin):
    raw_id_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']


@admin.register(CrmActivity)
class CrmActivityAdmin(admin.ModelAdmin):
    raw_id_fields = [
        'integration', 'author', 'editor', 'responsible',
        'communication_leads', 'communication_contacts',
        'communication_companies', 'owner_lead', 'owner_deal',
        'owner_contact', 'owner_company'
    ]
    search_fields = ['integration__endpoint', 'bx_id', 'type_id']
    list_filter = ['type_id']


@admin.register(ListenSignal)
class ListenSignalAdmin(admin.ModelAdmin):
    search_fields = [
        'integration__endpoint', 'signal_name', 'bizproc_template_label',
    ]


@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin):
    search_fields = ['name']
    list_display = ['__str__', 'is_basic', 'is_trial', 'is_hidden', 'validity',
                    'amount']


@admin.register(IntegrationSubscription)
class IntegrationSubscriptionAdmin(admin.ModelAdmin):
    autocomplete_fields = ['integration', 'tariff']
    list_display = ['__str__', 'auto_renewal', 'is_trial',
                    'subscription_start', 'subscription_end']
    search_fields = ['integration__endpoint', 'tariff__name']


@admin.register(CrmSmartInvoice)
class CrmSmartInvoiceAdmin(admin.ModelAdmin):
    autocomplete_fields = ['integration', 'deal', 'movedBy', 'mycompany',
                           'stage', 'company', 'contact', 'createdBy',
                           'updatedBy', 'category', 'assignedBy',
                           'previousStage']
    search_fields = ['integration__endpoint', 'bx_id', 'entityTypeId']


@admin.register(CrmItemProductRow)
class CrmItemProductRowAdmin(admin.ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'bx_id']


@admin.register(DeletionLog)
class DeletionLogAdmin(admin.ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'entityTypeLabel', 'bx_id', 'datetime']
    list_filter = ['entityTypeId']
    search_fields = ['integration__endpoint', 'bx_id']
