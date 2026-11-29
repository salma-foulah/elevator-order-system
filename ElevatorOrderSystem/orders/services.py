from django.db import transaction
from django.utils import timezone

from accounts.models import User
from catalog.services import get_reference_status
from configurator.models import ConfigurationOption
from configurator.services import (
    generate_reference,
    ReferenceGenerationError,
)
from notifications.services import notify_new_order

from .models import (
    OrderStatusHistory,
    SalesOrder,
    SalesOrderConfiguration,
)


class OrderCreationError(Exception):
    """Raised when an order cannot be created."""
    pass


class OrderStatusTransitionError(Exception):
    """Raised when an order status transition is invalid."""
    pass


@transaction.atomic
def create_sales_order(
    *,
    seller,
    customer_name,
    customer_external_id="",
    option_ids,
):
    """
    Create a SalesOrder from the selected configuration options.

    Steps:
    1. Retrieve the selected configuration options.
    2. Generate the product reference.
    3. Check the reference against the imported master data.
    4. Create the SalesOrder.
    5. Save a snapshot of the selected configuration.
    6. Notify all active Pilots.
    """

    # Convert to a list so we can validate and reuse the IDs.
    option_ids = list(option_ids)

    try:
        # Retrieve the actual options from the configurator.
        options = list(
            ConfigurationOption.objects
            .select_related("field")
            .filter(
                id__in=option_ids,
                is_active=True,
                field__is_active=True,
            )
        )

        # Generate the reference.
        reference = generate_reference(option_ids)

    except ReferenceGenerationError as exc:
        raise OrderCreationError(str(exc))

    # Check whether the generated reference already exists
    # in the company's imported master data.
    reference_status = get_reference_status(reference)

    if reference_status["exists"]:
        order_reference_status = SalesOrder.ReferenceStatus.EXISTS
    else:
        order_reference_status = SalesOrder.ReferenceStatus.NOT_FOUND

    # Create the order.
    order = SalesOrder.objects.create(
        seller=seller,
        customer_name=customer_name,
        customer_external_id=customer_external_id,
        generated_reference=reference,
        reference_status=order_reference_status,
        status=SalesOrder.Status.SUBMITTED,
    )

    # Save a snapshot of the selected configuration.
    #
    # We intentionally store the label and code directly rather
    # than linking to ConfigurationOption. This means that if an
    # option is later changed, the historical order remains unchanged.
    for option in options:
        SalesOrderConfiguration.objects.create(
            order=order,
            category_name=option.field.name,
            option_label=option.label,
            option_code=option.code,
            display_order=option.field.position,
        )

    # Notify every active Pilot that a new order has been submitted.
    pilots = User.objects.filter(
        role=User.Role.PILOT,
        is_active=True,
    )

    for pilot in pilots:
        notify_new_order(
            recipient=pilot,
            order=order,
        )

    return order


def review_sales_order(
    *,
    order,
    pilot,
    note="",
):
    """
    Record the Pilot's review of an order.

    This does not change the order status.
    Document completion is responsible for moving the order
    to READY_FOR_PRODUCTION.
    """

    order.pilot_reviewed_at = timezone.now()
    order.pilot_notes = note

    order.save(
        update_fields=[
            "pilot_reviewed_at",
            "pilot_notes",
            "updated_at",
        ]
    )

    return order


@transaction.atomic
def start_production(
    *,
    order,
    production_user,
    note="",
):
    """
    Start production for an order.

    The order must currently be READY_FOR_PRODUCTION.
    """

    if order.status != SalesOrder.Status.READY_FOR_PRODUCTION:
        raise OrderStatusTransitionError(
            "La commande n'est pas prête pour la production."
        )

    old_status = order.status

    order.status = SalesOrder.Status.IN_PRODUCTION

    order.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status,
        new_status=SalesOrder.Status.IN_PRODUCTION,
        changed_by=production_user,
        note=note,
    )

    return order


@transaction.atomic
def complete_production(
    *,
    order,
    production_user,
    note="",
):
    """
    Mark an order as completed.

    The order must currently be IN_PRODUCTION.
    """

    if order.status != SalesOrder.Status.IN_PRODUCTION:
        raise OrderStatusTransitionError(
            "La commande n'est pas actuellement en production."
        )

    old_status = order.status

    order.status = SalesOrder.Status.COMPLETED

    order.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status,
        new_status=SalesOrder.Status.COMPLETED,
        changed_by=production_user,
        note=note,
    )

    return order