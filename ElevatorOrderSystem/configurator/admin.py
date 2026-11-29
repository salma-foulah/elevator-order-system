from django.contrib import admin

from .models import ConfigurationField, ConfigurationOption


@admin.register(ConfigurationField)
class ConfigurationFieldAdmin(admin.ModelAdmin):
    list_display = ("position", "name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("position",)


@admin.register(ConfigurationOption)
class ConfigurationOptionAdmin(admin.ModelAdmin):
    list_display = ("field", "label", "code", "is_active")
    list_filter = ("field", "is_active")
    search_fields = ("label", "code")
    ordering = ("field__position", "label")
