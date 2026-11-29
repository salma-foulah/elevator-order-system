from django.urls import path

from .views import ConfigurationFieldListView


urlpatterns = [
    path(
        "fields/",
        ConfigurationFieldListView.as_view(),
        name="configuration-fields",
    ),
]