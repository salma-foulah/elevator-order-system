from django.contrib import admin

from .models import ProductionTask


@admin.register(ProductionTask)
class ProductionTaskAdmin(admin.ModelAdmin):

    list_display = (
        "order",
        "assigned_to",
        "status",
        "planned_start",
        "actual_start",
        "actual_finish",
    )

    list_filter = (
        "status",
        "planned_start",
    )

    search_fields = (
        "order__generated_reference",
        "order__customer_name",
    )