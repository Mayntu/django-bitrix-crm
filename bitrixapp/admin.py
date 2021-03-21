from django.contrib import admin

from bitrixapp.models import Company, Deal


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    pass


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    pass
