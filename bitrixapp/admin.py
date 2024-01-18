from django import forms
from django.contrib import admin
from django.db import models

from bitrixapp.models import Company, Contact, CrmItemProductRow, \
    CrmSmartInvoice, Deal, DealCategory, DealContact, DealUserField, \
    Department, Diff, Logging, Requisite, Status, Task, WebhookLock, \
    WebhookLockOffline, BitrixUser, Lead, LeadUserField, ListenSignal, \
    CrmCategory, CrmType, CrmItem, CrmItemField, TaskElapsedItem, \
    CrmActivity, CrmQuote, CrmQuoteUserField, Tariff, IntegrationSubscription, \
    DeletionLog, Currency, CompanyUserField, ContactUserField, DealProductRows, \
    Measure, Product, NewsletterMessage

try:
    from django_json_widget.widgets import JSONEditorWidget
except ImportError:
    JSONEditorWidget = forms.Textarea


class ModelAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.JSONField: {'widget': JSONEditorWidget},
    }



@admin.register(BitrixUser)
class BitrixUserAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'user']
    search_fields = ['integration__endpoint', 'bx_id']
    list_display = ['__str__', 'integration', 'bx_id']
    raw_id_fields = ['departments']


@admin.register(CrmActivity)
class CrmActivityAdmin(ModelAdmin):
    raw_id_fields = [
        'integration', 'author', 'editor', 'responsible',
        'communication_leads', 'communication_contacts',
        'communication_companies', 'owner_lead', 'owner_deal',
        'owner_contact', 'owner_company'
    ]
    search_fields = ['integration__endpoint', 'bx_id', 'type_id']
    list_filter = ['type_id']


@admin.register(CrmCategory)
class CrmCategoryAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']
    list_display = ['name', 'entityTypeId', 'isDefault', 'integration']


@admin.register(Company)
class CrmCompanyAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['integration', 'bx_id', 'title']
    raw_id_fields = ['assigned_by']


@admin.register(CompanyUserField)
class CrmCompanyUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']


@admin.register(Contact)
class CrmContactAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name', 'last_name', 'phone',
        'assigned_by', 'honorific',
    ]
    list_display = [
        'integration', 'bx_id', 'name', 'last_name', 'phone']


@admin.register(ContactUserField)
class CrmContactUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']


@admin.register(Currency)
class CrmCurrencyAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'bx_id', 'full_name', 'base']
    search_fields = ['integration__endpoint', 'bx_id', 'full_name']


@admin.register(Deal)
class CrmDealAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'company', 'assigned_by']
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['title', 'bx_id', 'integration']


@admin.register(DealContact)
class DealContactAdmin(ModelAdmin):
    raw_id_fields = ['deal', 'contact']
    list_display = ['__str__']


@admin.register(DealUserField)
class CrmDealUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']
    search_fields = ['integration__endpoint', 'field_name']


@admin.register(DealCategory)
class CrmDealCategoryAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name',
    ]
    list_display = ['integration', 'bx_id', 'name']


@admin.register(DealProductRows)
class CrmDealProductRowAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'deal__bx_id']


@admin.register(CrmItem)
class CrmItemAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'category', 'stage', 'assignedBy']
    search_fields = ['integration__endpoint', 'entityTypeId', 'bx_id']
    list_display = ['title', 'bx_id', 'integration']


@admin.register(CrmItemField)
class CrmItemFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']


@admin.register(CrmItemProductRow)
class CrmItemProductRowAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'bx_id']


@admin.register(Lead)
class CrmLeadAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'bx_id', 'title']
    list_display = ['integration', 'bx_id', 'title']
    raw_id_fields = ['assigned_by']


@admin.register(LeadUserField)
class CrmLeadUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']


@admin.register(Measure)
class CrmMeasureAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint']


@admin.register(Product)
class CrmProductAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint']


@admin.register(CrmQuote)
class CrmQuoteAdmin(ModelAdmin):
    raw_id_fields = ['integration', 'assigned_by', 'company', 'contact',
                     'created_by', 'currency', 'deal', 'lead', 'modify_by',
                     'mycompany', 'status']
    search_fields = ['integration__endpoint', 'bx_id', 'title']


@admin.register(CrmQuoteUserField)
class CrmQuoteUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']


@admin.register(Requisite)
class CrmRequisiteAdmin(ModelAdmin):
    search_fields = ['integration__endpoint', 'bx_id', 'name']
    list_display = ['integration', 'bx_id', 'name']


@admin.register(CrmSmartInvoice)
class CrmSmartInvoiceAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'deal', 'movedBy', 'mycompany',
                           'stage', 'company', 'contact', 'createdBy',
                           'updatedBy', 'category', 'assignedBy',
                           'previousStage']
    search_fields = ['integration__endpoint', 'bx_id', 'entityTypeId']


@admin.register(Status)
class CrmStatusAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = [
        'integration__endpoint', 'bx_id', 'name', 'status_id', 'category_id',
        'entity_id',
    ]
    list_display = [
        'integration', 'bx_id', 'name', 'status_id', 'category_id',
        'entity_id', 'semantics',
    ]


@admin.register(CrmType)
class CrmTypeAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']
    list_display = ['title', 'bx_id', 'integration']


@admin.register(Department)
class DepartmentAdmin(ModelAdmin):
    list_display = ['__str__', 'integration', 'bx_id']
    raw_id_fields = ['parent', 'head']


@admin.register(Task)
class TaskAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]


@admin.register(TaskElapsedItem)
class TaskElapsedItemAdmin(ModelAdmin):
    raw_id_fields = ['integration', 'task', 'user']
    search_fields = [
        'integration__endpoint', 'bx_id', 'task__bx_id', 'user__bx_id',
    ]


@admin.register(WebhookLock)
class WebhookLockAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'event', 'entity_id', 'task_id', 'task_eta']
    list_filter = ['integration', 'event']
    search_fields = ['integration__endpoint', 'event', 'entity_id']


@admin.register(WebhookLockOffline)
class WebhookLockOfflineAdmin(ModelAdmin):
    search_fields = ['integration__endpoint']


@admin.register(Diff)
class DiffAdmin(ModelAdmin):
    list_display = ['content_type', 'object_id', 'create_datetime']
    search_fields = ['object_id']


@admin.register(Logging)
class LoggingAdmin(ModelAdmin):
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


@admin.register(ListenSignal)
class ListenSignalAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'signal_name', 'bizproc_template_label',
    ]


@admin.register(DeletionLog)
class DeletionLogAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'entityTypeLabel', 'bx_id', 'datetime']
    list_filter = ['entityTypeId']
    search_fields = ['integration__endpoint', 'bx_id']


@admin.register(NewsletterMessage)
class NewsletterMessageAdmin(ModelAdmin):
    search_fields = ['text']
    ordering = ['-create_datetime']


@admin.register(Tariff)
class TariffAdmin(ModelAdmin):
    search_fields = ['name']
    list_display = ['__str__', 'is_basic', 'is_trial', 'is_hidden', 'validity',
                    'amount']


@admin.register(IntegrationSubscription)
class IntegrationSubscriptionAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'tariff', 'auto_renewal_tariff']
    list_display = ['__str__', 'auto_renewal', 'is_trial',
                    'subscription_start', 'subscription_end']
    list_filter = ['auto_renewal', 'is_trial']
    search_fields = ['integration__endpoint', 'tariff__name']
