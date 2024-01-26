from django import forms
from django.conf import settings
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



class BitrixUserAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'user']
    search_fields = ['integration__endpoint', 'bx_id']
    list_display = ['__str__', 'integration', 'bx_id']
    raw_id_fields = ['departments']


class CrmActivityAdmin(ModelAdmin):
    raw_id_fields = [
        'integration', 'author', 'editor', 'responsible',
        'communication_leads', 'communication_contacts',
        'communication_companies', 'owner_lead', 'owner_deal',
        'owner_contact', 'owner_company'
    ]
    search_fields = ['integration__endpoint', 'bx_id', 'type_id']
    list_filter = ['type_id']


class CrmCategoryAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']
    list_display = ['name', 'entityTypeId', 'isDefault', 'integration']


class CrmCompanyAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['integration', 'bx_id', 'title']
    raw_id_fields = ['assigned_by']


class CrmCompanyUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']


class CrmContactAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name', 'last_name', 'phone',
        'assigned_by', 'honorific',
    ]
    list_display = [
        'integration', 'bx_id', 'name', 'last_name', 'phone']


class CrmContactUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']


class CrmCurrencyAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'bx_id', 'full_name', 'base']
    search_fields = ['integration__endpoint', 'bx_id', 'full_name']


class CrmDealAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'company', 'assigned_by']
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]
    list_display = ['title', 'bx_id', 'integration']


class DealContactAdmin(ModelAdmin):
    raw_id_fields = ['deal', 'contact']
    list_display = ['__str__']


class CrmDealUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']
    search_fields = ['integration__endpoint', 'field_name']


class CrmDealCategoryAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'name',
    ]
    list_display = ['integration', 'bx_id', 'name']


class CrmDealProductRowAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'deal__bx_id']


class CrmItemAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'category', 'stage', 'assignedBy']
    search_fields = ['integration__endpoint', 'entityTypeId', 'bx_id']
    list_display = ['title', 'bx_id', 'integration']


class CrmItemFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']


class CrmItemProductRowAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'bx_id']


class CrmLeadAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'bx_id', 'title']
    list_display = ['integration', 'bx_id', 'title']
    raw_id_fields = ['assigned_by']


class CrmLeadUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']


class CrmMeasureAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint']


class CrmProductAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint']


class CrmQuoteAdmin(ModelAdmin):
    raw_id_fields = ['integration', 'assigned_by', 'company', 'contact',
                     'created_by', 'currency', 'deal', 'lead', 'modify_by',
                     'mycompany', 'status']
    search_fields = ['integration__endpoint', 'bx_id', 'title']


class CrmQuoteUserFieldAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'field_name']
    list_display = ['integration', 'bx_id', 'field_name', 'user_type_id']


class CrmRequisiteAdmin(ModelAdmin):
    search_fields = ['integration__endpoint', 'bx_id', 'name']
    list_display = ['integration', 'bx_id', 'name']


class CrmSmartInvoiceAdmin(ModelAdmin):
    autocomplete_fields = ['integration', 'deal', 'movedBy', 'mycompany',
                           'stage', 'company', 'contact', 'createdBy',
                           'updatedBy', 'category', 'assignedBy',
                           'previousStage']
    search_fields = ['integration__endpoint', 'bx_id', 'entityTypeId']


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


class CrmTypeAdmin(ModelAdmin):
    autocomplete_fields = ['integration']
    search_fields = ['integration__endpoint', 'entityTypeId']
    list_display = ['title', 'bx_id', 'integration']


class DepartmentAdmin(ModelAdmin):
    list_display = ['__str__', 'integration', 'bx_id']
    raw_id_fields = ['parent', 'head']


class TaskAdmin(ModelAdmin):
    search_fields = [
        'integration__endpoint', 'bx_id', 'title',
    ]


class TaskElapsedItemAdmin(ModelAdmin):
    raw_id_fields = ['integration', 'task', 'user']
    search_fields = [
        'integration__endpoint', 'bx_id', 'task__bx_id', 'user__bx_id',
    ]


# все эти модели по большому счёту созданы для демонстрации, нет смысла
# показывать их в админках реальных проектов
if 'example_app' in settings.INSTALLED_APPS:
    admin.site.register(BitrixUser, BitrixUserAdmin)
    admin.site.register(CrmActivity, CrmActivityAdmin)
    admin.site.register(CrmCategory, CrmCategoryAdmin)
    admin.site.register(Company, CrmCompanyAdmin)
    admin.site.register(CompanyUserField, CrmCompanyUserFieldAdmin)
    admin.site.register(Contact, CrmContactAdmin)
    admin.site.register(ContactUserField, CrmContactUserFieldAdmin)
    admin.site.register(Currency, CrmCurrencyAdmin)
    admin.site.register(Deal, CrmDealAdmin)
    admin.site.register(DealContact, DealContactAdmin)
    admin.site.register(DealUserField, CrmDealUserFieldAdmin)
    admin.site.register(DealCategory, CrmDealCategoryAdmin)
    admin.site.register(DealProductRows, CrmDealProductRowAdmin)
    admin.site.register(CrmItem, CrmItemAdmin)
    admin.site.register(CrmItemField, CrmItemFieldAdmin)
    admin.site.register(CrmItemProductRow, CrmItemProductRowAdmin)
    admin.site.register(Lead, CrmLeadAdmin)
    admin.site.register(LeadUserField, CrmLeadUserFieldAdmin)
    admin.site.register(Measure, CrmMeasureAdmin)
    admin.site.register(Product, CrmProductAdmin)
    admin.site.register(CrmQuote, CrmQuoteAdmin)
    admin.site.register(CrmQuoteUserField, CrmQuoteUserFieldAdmin)
    admin.site.register(Requisite, CrmRequisiteAdmin)
    admin.site.register(CrmSmartInvoice, CrmSmartInvoiceAdmin)
    admin.site.register(Status, CrmStatusAdmin)
    admin.site.register(CrmType, CrmTypeAdmin)
    admin.site.register(Department, DepartmentAdmin)
    admin.site.register(Task, TaskAdmin)
    admin.site.register(TaskElapsedItem, TaskElapsedItemAdmin)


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
