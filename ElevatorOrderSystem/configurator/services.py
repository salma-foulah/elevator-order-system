from .models import ConfigurationOption


class ReferenceGenerationError(Exception):
    """Raised when a product reference cannot be generated."""
    pass


def generate_reference(option_ids):
    """
    Generate a product reference by concatenating the codes
    of the selected configuration options in their fixed field order.

    Args:
        option_ids: Iterable of ConfigurationOption IDs.

    Returns:
        str: Generated product reference.

    Raises:
        ReferenceGenerationError: If the selection is invalid.
    """

    options = list(
        ConfigurationOption.objects
        .select_related("field")
        .filter(
            id__in=option_ids,
            is_active=True,
            field__is_active=True,
        )
        .order_by("field__position")
    )

    if not options:
        raise ReferenceGenerationError(
            "No configuration options were selected."
        )

    # Make sure we have exactly one option for each field.
    field_positions = [option.field.position for option in options]

    if len(field_positions) != len(set(field_positions)):
        raise ReferenceGenerationError(
            "Only one option can be selected for each configuration field."
        )

    # Make sure all 11 configuration fields have been selected.
    expected_field_count = 11

    if len(options) != expected_field_count:
        raise ReferenceGenerationError(
            f"A complete configuration requires "
            f"{expected_field_count} options. "
            f"{len(options)} were provided."
        )

    # Codes are currently missing from the master data.
    missing_codes = [
        option.label
        for option in options
        if not option.code
    ]

    if missing_codes:
        raise ReferenceGenerationError(
            "The following options do not have a code yet: "
            + ", ".join(missing_codes)
        )

    return "".join(
        option.code
        for option in options
    )