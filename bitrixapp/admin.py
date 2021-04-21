from django.contrib import admin

from bitrixapp.models import Company, Contact, Deal, DealContact


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    pass


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    pass


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    raw_id_fields = ['company']


@admin.register(DealContact)
class DealContactAdmin(admin.ModelAdmin):
    raw_id_fields = ['deal', 'contact']
