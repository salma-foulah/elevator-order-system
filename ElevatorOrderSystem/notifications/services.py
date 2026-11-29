from .models import Notification


def create_notification(
    *,
    recipient,
    notification_type,
    title,
    message,
    order_id=None,
):
    """
    Create a notification for a specific user.
    """

    return Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        order_id=order_id,
    )


def notify_new_order(*, recipient, order):
    """
    Notify a user that a new sales order has been submitted.
    """

    return create_notification(
        recipient=recipient,
        notification_type=Notification.NotificationType.NEW_ORDER,
        title="New order submitted",
        message=(
            f"Order {order.pk} has been submitted "
            f"with reference {order.generated_reference}."
        ),
        order_id=order.pk,
    )


def notify_documents_ready(*, recipient, order):
    """
    Notify a user that the documents for an order are ready.
    """

    return create_notification(
        recipient=recipient,
        notification_type=Notification.NotificationType.DOCUMENTS_READY,
        title="Order documents are ready",
        message=(
            f"The documents for order {order.pk} "
            f"({order.generated_reference}) are ready."
        ),
        order_id=order.pk,
    )


def notify_production_update(*, recipient, order, message):
    """
    Notify a user about a production status update.
    """

    return create_notification(
        recipient=recipient,
        notification_type=Notification.NotificationType.PRODUCTION_UPDATE,
        title="Production update",
        message=message,
        order_id=order.pk,
    )