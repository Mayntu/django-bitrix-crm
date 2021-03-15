from django.contrib import admin

from bitrixapp.models import Deal


@admin.register(Deal)
class DealAdmin(admin.ModelAdmin):
    pass
