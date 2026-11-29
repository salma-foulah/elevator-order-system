from django.conf import settings
from django.db import models

from orders.models import SalesOrder


class ProductionTask(models.Model):

    class Status(models.TextChoices):
        WAITING = "WAITING", "Waiting"
        PLANNED = "PLANNED", "Planned"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        ON_HOLD = "ON_HOLD", "On Hold"
        CANCELLED = "CANCELLED", "Cancelled"

    order = models.OneToOneField(
        SalesOrder,
        on_delete=models.PROTECT,
        related_name="production_task",
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="production_tasks",
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.WAITING,
    )

    planned_start = models.DateTimeField(
        null=True,
        blank=True,
    )

    actual_start = models.DateTimeField(
        null=True,
        blank=True,
    )

    actual_finish = models.DateTimeField(
        null=True,
        blank=True,
    )

    notes = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        return f"Production - {self.order}"