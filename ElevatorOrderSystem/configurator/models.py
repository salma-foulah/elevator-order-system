from django.db import models


class ConfigurationField(models.Model):
    """
    One of the fixed fields used to build a product reference.
    The position determines the order in which its code is concatenated.
    """

    name = models.CharField(
        max_length=255,
        unique=True,
    )

    position = models.PositiveIntegerField(
        unique=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    class Meta:
        ordering = ["position"]

    def __str__(self):
        return f"{self.position}. {self.name}"


class ConfigurationOption(models.Model):
    """
    An option belonging to a configuration field.

    Example:
        Field: Type de Manœuvre
        Label: Table
        Code: 03T
    """

    field = models.ForeignKey(
        ConfigurationField,
        on_delete=models.CASCADE,
        related_name="options",
    )

    label = models.CharField(
        max_length=255,
    )

    code = models.CharField(
        max_length=100,
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    class Meta:
        ordering = ["field__position", "label"]
        constraints = [
            models.UniqueConstraint(
                fields=["field", "label"],
                name="unique_option_label_per_field",
        ),
            models.UniqueConstraint(
                fields=["field", "code"],
                condition=~models.Q(code=""),
                name="unique_option_code_per_field",
            ),
        ]

    def __str__(self):
        return f"{self.label} ({self.code})"