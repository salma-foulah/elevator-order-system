"""
Deterministic configuration similarity against MasterProduct records.

MasterProduct only stores a concatenated reference, so each reference is
decoded using ConfigurationOption codes in field-position order. The current
SalesOrderConfiguration snapshot is then compared parameter-by-parameter.
"""

from configurator.models import ConfigurationField
from .models import MasterProduct


TOP_N = 3


def build_order_configuration(order):
    """
    Return the order configuration as a list of parameter dicts.

    Positions come from SalesOrderConfiguration.display_order, which is
    saved from ConfigurationField.position when the order is created.
    """
    return [
        {
            "position": configuration.display_order,
            "name": configuration.category_name,
            "code": configuration.option_code,
            "label": configuration.option_label,
        }
        for configuration in order.configurations.all()
    ]


def _load_fields_with_options():
    fields = list(
        ConfigurationField.objects.filter(is_active=True)
        .prefetch_related("options")
        .order_by("position")
    )
    return [
        (
            field,
            [
                option
                for option in field.options.all()
                if option.is_active and option.code
            ],
        )
        for field in fields
    ]


MAX_DECODE_STEPS = 50_000


def decode_master_reference(reference, fields_with_options=None):
    """
    Decode a concatenated MasterProduct reference into parameters.

    generate_reference() concatenates option codes with no separator, so
    decoding is a constrained parsing problem: at each field (in position
    order), some option's code must consume a prefix of the remaining
    string, and the whole string must be consumed by the end.

    A left-to-right "longest matching prefix" scan is NOT safe here:
    greedily picking the longest match at an early field can make a later
    field impossible to match, even when a different (shorter) choice at
    the earlier field would have led to a valid decode. For example, with
    field 1 codes {"A", "AB"} and field 2 codes {"BC", "BCD"), the
    reference "ABCD" only decodes correctly as "A" + "BCD" - greedily
    picking "AB" first leaves "CD", which matches nothing.

    This function instead explores every matching option at each field
    and backtracks, so it finds a full decode whenever one exists.

    Returns None when the reference cannot be decoded (no full decode
    exists), when it decodes in more than one way (ambiguous against the
    current option codes), or when the search exceeds a safety budget.
    In every case the MasterProduct is simply excluded from similarity
    comparisons rather than risking an incorrect match.
    """
    if not reference:
        return None

    if fields_with_options is None:
        fields_with_options = _load_fields_with_options()

    if not fields_with_options:
        return None

    solutions = []
    steps = [0]

    def backtrack(field_index, remaining, decoded_so_far):
        # Two full decodes already found: the reference is ambiguous
        # against the current codes. Stop early either way.
        if len(solutions) > 1:
            return

        steps[0] += 1
        if steps[0] > MAX_DECODE_STEPS:
            return

        if field_index == len(fields_with_options):
            if not remaining:
                solutions.append(list(decoded_so_far))
            return

        field, options = fields_with_options[field_index]

        for option in options:
            if remaining.startswith(option.code):
                decoded_so_far.append(
                    {
                        "position": field.position,
                        "name": field.name,
                        "code": option.code,
                        "label": option.label,
                    }
                )
                backtrack(
                    field_index + 1,
                    remaining[len(option.code):],
                    decoded_so_far,
                )
                decoded_so_far.pop()

                if len(solutions) > 1:
                    return

    backtrack(0, reference, [])

    if len(solutions) != 1:
        return None

    return solutions[0]


def compare_configurations(current_parameters, candidate_parameters):
    """
    Compare corresponding parameters by position.

    similarity = matching_parameters / total_parameters * 100

    Parameters present on only one side count as differences.
    """
    current_by_position = {
        item["position"]: item
        for item in current_parameters
    }
    candidate_by_position = {
        item["position"]: item
        for item in candidate_parameters
    }

    positions = sorted(
        set(current_by_position) | set(candidate_by_position)
    )
    total_parameters = len(positions)

    if total_parameters == 0:
        return {
            "similarity": 0,
            "matching": 0,
            "total": 0,
            "differences": [],
        }

    matching = 0
    differences = []

    for position in positions:
        current = current_by_position.get(position)
        candidate = candidate_by_position.get(position)

        current_code = current["code"] if current else None
        candidate_code = candidate["code"] if candidate else None

        if current_code == candidate_code and current_code is not None:
            matching += 1
            continue

        name = (
            current["name"]
            if current
            else candidate["name"]
        )
        differences.append(name)

    similarity = round(matching / total_parameters * 100)

    return {
        "similarity": similarity,
        "matching": matching,
        "total": total_parameters,
        "differences": differences,
    }


def find_similar_master_products(order, limit=TOP_N):
    """
    Rank MasterProduct records against an order's saved configuration.

    Returns the top matches as:
    {"reference", "similarity", "differences"}
    """
    current_parameters = build_order_configuration(order)
    if not current_parameters:
        return []

    fields_with_options = _load_fields_with_options()
    if not fields_with_options:
        return []

    ranked = []

    for product in MasterProduct.objects.order_by("reference"):
        candidate_parameters = decode_master_reference(
            product.reference,
            fields_with_options=fields_with_options,
        )
        if candidate_parameters is None:
            continue

        comparison = compare_configurations(
            current_parameters,
            candidate_parameters,
        )
        ranked.append(
            {
                "reference": product.reference,
                "similarity": comparison["similarity"],
                "differences": comparison["differences"],
            }
        )

    ranked.sort(
        key=lambda item: (-item["similarity"], item["reference"])
    )
    return ranked[:limit]
