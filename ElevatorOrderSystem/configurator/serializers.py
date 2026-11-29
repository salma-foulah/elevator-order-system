from rest_framework import serializers

from .models import ConfigurationField, ConfigurationOption


class ConfigurationOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfigurationOption
        fields = [
            "id",
            "label",
            "code",
        ]


class ConfigurationFieldSerializer(serializers.ModelSerializer):
    options = ConfigurationOptionSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = ConfigurationField
        fields = [
            "id",
            "name",
            "position",
            "options",
        ]