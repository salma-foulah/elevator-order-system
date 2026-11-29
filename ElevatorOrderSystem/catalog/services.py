from .models import MasterProduct


def reference_exists(reference):
    """
    Check whether a product reference exists
    in the imported company master data.
    """
    return MasterProduct.objects.filter(
        reference=reference
    ).exists()


def get_reference_status(reference):
    """
    Return information about whether a reference
    already exists in the company master data.
    """
    product = MasterProduct.objects.filter(
        reference=reference
    ).first()

    if product:
        return {
            "exists": True,
            "reference": product.reference,
            "status": "existing",
        }

    return {
        "exists": False,
        "reference": reference,
        "status": "new",
    }