from .models import SalesOrder


class PilotOrderError(Exception):
    """Raised when a Pilot cannot process an order."""
    pass


def get_pilot_order_details(order):
    """
    Return the information the Pilot needs to process an order.
    """

    if not isinstance(order, SalesOrder):
        raise PilotOrderError("Invalid order.")

    configurations = [
        {
            "position": configuration.display_order,
            "category": configuration.category_name,
            "option": configuration.option_label,
            "code": configuration.option_code,
        }
        for configuration in order.configurations.all()
    ]

    return {
        "order_id": order.id,
        "customer_name": order.customer_name,
        "reference": order.generated_reference,
        "reference_status": order.reference_status,
        "order_status": order.status,
        "configurations": configurations,
        "documents": [
            {
                "number": document.document_number,
                "uploaded_at": document.uploaded_at,
                "uploaded_by": document.uploaded_by.username,
            }
            for document in order.documents.all()
        ],
    }