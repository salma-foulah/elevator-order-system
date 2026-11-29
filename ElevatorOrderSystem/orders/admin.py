from django.contrib import admin

from .models import (
    AIAnalysis,
    SalesOrder,
    SalesOrderConfiguration,
    OrderDocument,
    OrderStatusHistory,
)


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "order",
        "old_status",
        "new_status",
        "changed_by",
        "changed_at",
    )

    list_filter = (
        "new_status",
        "changed_at",
    )

    search_fields = (
        "order__generated_reference",
        "order__customer_name",
        "changed_by__username",
    )


@admin.register(SalesOrderConfiguration)
class SalesOrderConfigurationAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "category_name",
        "option_label",
        "option_code",
        "display_order",
    )

    list_filter = (
        "category_name",
    )

    search_fields = (
        "option_label",
        "option_code",
    )


@admin.register(OrderDocument)
class OrderDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "document_number",
        "uploaded_by",
        "uploaded_at",
    )

    list_filter = (
        "uploaded_at",
    )


@admin.register(AIAnalysis)
class AIAnalysisAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "classification",
        "attention_level",
        "model_name",
        "created_at",
    )

    list_filter = (
        "classification",
        "attention_level",
        "created_at",
    )

    search_fields = (
        "order__generated_reference",
        "order__customer_name",
    )

