from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import ConfigurationField
from .serializers import ConfigurationFieldSerializer


class ConfigurationFieldListView(generics.ListAPIView):
    serializer_class = ConfigurationFieldSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            ConfigurationField.objects
            .filter(is_active=True)
            .prefetch_related("options")
            .order_by("position")
        )