from django.db import transaction

from notifications.services import notify_production_update
from accounts.models import User

from .models import (
    OrderDocument,
    OrderStatusHistory,
    SalesOrder,
)


class DocumentUploadError(Exception):
    """Raised when an order document cannot be uploaded."""
    pass


@transaction.atomic
def upload_order_document(
    *,
    order,
    uploaded_by,
    document_number,
    file,
):
    """
    Upload one of the two required PDF documents for an order.
    """

    if not isinstance(order, SalesOrder):
        raise DocumentUploadError("Invalid order.")

    if uploaded_by.role != "PILOT":
        raise DocumentUploadError(
            "Only a Pilot can upload order documents."
        )

    if document_number not in (1, 2):
        raise DocumentUploadError(
            "Document number must be 1 or 2."
        )

    if not file:
        raise DocumentUploadError(
            "A PDF file is required."
        )

    # Basic extension check.
    filename = getattr(file, "name", "").lower()

    if not filename.endswith(".pdf"):
        raise DocumentUploadError(
            "Only PDF files are allowed."
        )

    # Prevent replacing an existing document accidentally.
    if OrderDocument.objects.filter(
        order=order,
        document_number=document_number,
    ).exists():
        raise DocumentUploadError(
            f"Document {document_number} has already been uploaded."
        )

    document = OrderDocument.objects.create(
        order=order,
        document_number=document_number,
        file=file,
        uploaded_by=uploaded_by,
    )

    mark_ready_for_production_if_complete(
    order=order,
    changed_by=uploaded_by,
    )

    return document


def documents_are_complete(order):
    """
    Return True when both required PDFs have been uploaded.
    """

    document_numbers = set(
        order.documents.values_list(
            "document_number",
            flat=True,
        )
    )

    return document_numbers == {1, 2}

def mark_ready_for_production_if_complete(
    *,
    order,
    changed_by,
):
    """
    Move an order to READY_FOR_PRODUCTION when both required
    PDF documents have been uploaded.

    Returns True if the order was moved to READY_FOR_PRODUCTION.
    """

    if not documents_are_complete(order):
        return False

    if order.status == SalesOrder.Status.READY_FOR_PRODUCTION:
        return False
    
    old_status = order.status

    order.status = SalesOrder.Status.READY_FOR_PRODUCTION
    order.save(update_fields=["status", "updated_at"])

    OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status,
        new_status=SalesOrder.Status.READY_FOR_PRODUCTION,
        changed_by=changed_by,
        note="Both required PDF documents were uploaded.",
    )

    production_users = User.objects.filter(
        role=User.Role.PRODUCTION,
        is_active=True,
    )

    for production_user in production_users:
        notify_production_update(
            recipient=production_user,
            order=order,
            message=(
                f"Order {order.pk} "
                f"({order.generated_reference}) "
                "is ready for production."
            ),
        )

    return True