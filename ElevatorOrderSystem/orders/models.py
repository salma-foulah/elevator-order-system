from django.conf import settings
from django.db import models


class SalesOrder(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Brouillon"
        SUBMITTED = "SUBMITTED", "Soumise"
        PILOT_REVIEW = "PILOT_REVIEW", "En révision par le pilote"
        WAITING_FOR_DOCUMENTS = "WAITING_FOR_DOCUMENTS", "En attente des documents"
        READY_FOR_PRODUCTION = "READY_FOR_PRODUCTION", "Prête pour la production"
        IN_PRODUCTION = "IN_PRODUCTION", "En production"
        COMPLETED = "COMPLETED", "Terminée"
        CANCELLED = "CANCELLED", "Annulée"


    class ReferenceStatus(models.TextChoices):
        NOT_CHECKED = "NOT_CHECKED", "Non vérifiée"
        EXISTS = "EXISTS", "Référence existante"
        NOT_FOUND = "NOT_FOUND", "Référence introuvable"

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sales_orders",
    )

    # We don't create a Customer model yet because the real
    # customer master-data structure belongs to the company.
    # We preserve the customer's information as a snapshot
    # when the order is created.
    customer_external_id = models.CharField(
        max_length=255,
        blank=True,
    )

    customer_name = models.CharField(
        max_length=255,
    )

    generated_reference = models.CharField(
        max_length=255,
        blank=True,
    )

    reference_status = models.CharField(
        max_length=20,
        choices=ReferenceStatus.choices,
        default=ReferenceStatus.NOT_CHECKED,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    pilot_reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    pilot_notes = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    def __str__(self):
        if self.generated_reference:
            return self.generated_reference

        return f"Order #{self.pk}"

class SalesOrderConfiguration(models.Model):

    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name="configurations",
    )

    category_name = models.CharField(
        max_length=255,
    )

    option_label = models.CharField(
        max_length=255,
    )

    option_code = models.CharField(
        max_length=100,
    )

    display_order = models.PositiveIntegerField()

    class Meta:
        ordering = ["display_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "display_order"],
                name="unique_order_configuration_position",
            )
        ]

    def __str__(self):
        return f"{self.category_name}: {self.option_label}"

class OrderDocument(models.Model):

    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name="documents",
    )

    document_number = models.PositiveSmallIntegerField()

    file = models.FileField(
        upload_to="orders/documents/",
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_order_documents",
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["document_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "document_number"],
                name="unique_order_document_number",
            )
        ]

    def __str__(self):
        return f"{self.order} - PDF {self.document_number}"
    
class OrderStatusHistory(models.Model):

    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name="status_history",
    )

    old_status = models.CharField(
        max_length=30,
        blank=True,
    )

    new_status = models.CharField(
        max_length=30,
        choices=SalesOrder.Status.choices,
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="order_status_changes",
    )

    changed_at = models.DateTimeField(
        auto_now_add=True,
    )

    note = models.TextField(
        blank=True,
    )

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self):
        return f"{self.order} → {self.new_status}"


class AIAnalysis(models.Model):
    """
    Result of an AI-assistance analysis for a SalesOrder.

    This is purely an assistance layer: it never changes
    generated_reference or reference_status, and it does not gate
    order creation or any status transition. Each row is a snapshot
    of one analysis run; a new "Analyser avec IA" click creates a
    new row rather than overwriting the previous one.
    """

    class Classification(models.TextChoices):
        EXISTING_LIKE = "EXISTING_LIKE", "Produit existant similaire"
        NEW_VARIANT = "NEW_VARIANT", "Nouvelle variante"
        SIGNIFICANTLY_DIFFERENT = (
            "SIGNIFICANTLY_DIFFERENT",
            "Significativement différent",
        )

    class AttentionLevel(models.TextChoices):
        LOW = "LOW", "Faible"
        MEDIUM = "MEDIUM", "Moyen"
        HIGH = "HIGH", "Élevé"

    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name="ai_analyses",
    )

    classification = models.CharField(
        max_length=30,
        choices=Classification.choices,
    )

    attention_level = models.CharField(
        max_length=10,
        choices=AttentionLevel.choices,
    )

    summary = models.TextField(
        blank=True,
    )

    recommendation = models.TextField(
        blank=True,
    )

    key_differences = models.JSONField(
        default=list,
        blank=True,
    )

    model_name = models.CharField(
        max_length=100,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "AI analyses"

    def __str__(self):
        return f"{self.order} - {self.classification} ({self.created_at:%Y-%m-%d %H:%M})"