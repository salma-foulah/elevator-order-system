from django.contrib.auth.models import AbstractUser
from django.db import models
from notifications.services import notify_new_order

class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrateur"
        SELLER = "SELLER", "Vendeur"
        PILOT = "PILOT", "Pilote"
        PRODUCTION = "PRODUCTION", "Production"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.SELLER
    )

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"