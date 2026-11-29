from django.contrib import admin

from .models import MasterProduct


@admin.register(MasterProduct)
class MasterProductAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "reference",
    )