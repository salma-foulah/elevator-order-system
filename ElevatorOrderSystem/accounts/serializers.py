from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    role_label = serializers.CharField(
        source="get_role_display",
        read_only=True,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "role",
            "role_label",
        ]
        read_only_fields = [
            "id",
            "role",
            "role_label",
        ]