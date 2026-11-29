"""
Optional demo-data helper for the AI-assistance feature.

Your real catalog currently has exactly one coded option per
configuration field (11 total), which means only a single
configuration is currently decodable ("T01T02...T11") - there is
nothing else to compare it against, so "Analyser avec IA" always
reports zero similar products.

This command assigns demo codes to a few ALREADY-EXISTING options in
your real catalog (it never invents new fields or options - it only
fills in the empty `code` on options that already have real French
labels from your seed data), and creates a handful of MasterProduct
rows built from those codes so the similarity engine has something
real to compare against for a demo.

This is clearly demo/placeholder data, not real company master data -
label it as such in any report or presentation. Run with --clear to
remove exactly what this command added.

Usage:
    python manage.py seed_demo_master_data
    python manage.py seed_demo_master_data --clear
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import MasterProduct
from configurator.models import ConfigurationOption
from configurator.services import generate_reference


# (option label, field position, demo code) - all three labels
# already exist in the real seeded catalog with an empty code.
DEMO_OPTION_CODES = [
    ("AS708", 2, "T02B"),
    ("07.5Kw", 4, "T04B"),
    ("semi-automatique", 6, "T06B"),
]

# The 11 option labels used by every order currently in the database
# (one per field, in field-position order) - the only configuration
# decodable before this command runs.
BASELINE_OPTION_LABELS = [
    "Electrique 3VF",
    "ARL300",
    "ADrive",
    "05.5Kw",
    "deux accès",
    "Parois Lisse (sans porte cabine)",
    "Frein 110VDC",
    "Came 110VDC",
    "pas de releveling porte ouverte",
    "avec le système de secours Batterie",
    "Dim: 2000x300x200",
]

# Each entry swaps one or more baseline labels for a demo-coded
# label, producing references with a growing number of differences.
DEMO_VARIANTS = [
    ({}, "Exact match with an existing order's configuration (100%)."),
    ({"ARL300": "AS708"}, "One field different (~91%)."),
    ({"ARL300": "AS708", "05.5Kw": "07.5Kw"}, "Two fields different (~82%)."),
    (
        {
            "ARL300": "AS708",
            "05.5Kw": "07.5Kw",
            "Parois Lisse (sans porte cabine)": "semi-automatique",
        },
        "Three fields different (~73%).",
    ),
]


class Command(BaseCommand):
    help = (
        "Populate a small amount of clearly-labelled demo "
        "MasterProduct data so the AI-assistance similarity engine "
        "has something to compare against. Safe to re-run. Use "
        "--clear to remove exactly what it added."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Remove the demo codes/MasterProduct rows this command created.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            self._clear()
        else:
            self._seed()

    def _demo_references(self):
        """
        Resolve every DEMO_VARIANTS entry to a concatenated reference
        string, using whatever codes are on the options right now.
        Must be called BEFORE codes are added (for --seed, so the
        variant codes don't exist yet - handled separately there) or
        BEFORE codes are cleared (for --clear, so they still do).
        """
        references = {}
        for overrides, description in DEMO_VARIANTS:
            labels = BASELINE_OPTION_LABELS.copy()
            for old_label, new_label in overrides.items():
                labels[labels.index(old_label)] = new_label

            option_ids = [
                ConfigurationOption.objects.get(label=label).id
                for label in labels
            ]
            references[generate_reference(option_ids)] = description

        return references

    @transaction.atomic
    def _seed(self):
        self.stdout.write("Assigning demo codes to existing catalog options...")

        for label, position, code in DEMO_OPTION_CODES:
            option = (
                ConfigurationOption.objects
                .filter(label=label, field__position=position)
                .first()
            )
            if option is None:
                self.stdout.write(
                    self.style.WARNING(
                        f"  Skipped: no option '{label}' found at field "
                        f"position {position} (catalog may have changed)."
                    )
                )
                continue

            if option.code and option.code != code:
                self.stdout.write(
                    self.style.WARNING(
                        f"  Skipped '{label}': already has a real code "
                        f"({option.code!r}), not overwriting it."
                    )
                )
                continue

            option.code = code
            option.save(update_fields=["code"])
            self.stdout.write(f"  {label!r} (field {position}) -> code {code!r}")

        self.stdout.write("")
        self.stdout.write("Creating demo MasterProduct rows...")
        for reference, description in self._demo_references().items():
            _, created = MasterProduct.objects.get_or_create(reference=reference)
            status = "created" if created else "already existed"
            self.stdout.write(f"  {reference} - {description} [{status}]")

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "Done. This is demo/placeholder data - label it as such if "
                "you show it in a report or presentation. Run with --clear "
                "to remove it."
            )
        )

    @transaction.atomic
    def _clear(self):
        self.stdout.write("Removing demo MasterProduct rows and codes...")

        # Resolve the reference strings first, while the demo codes
        # this command added are still in place.
        deleted, _ = MasterProduct.objects.filter(
            reference__in=self._demo_references().keys()
        ).delete()
        self.stdout.write(f"  Removed {deleted} demo MasterProduct row(s).")

        for label, position, code in DEMO_OPTION_CODES:
            updated = (
                ConfigurationOption.objects
                .filter(label=label, field__position=position, code=code)
                .update(code="")
            )
            if updated:
                self.stdout.write(f"  Cleared demo code {code!r} from {label!r}")

        self.stdout.write(self.style.SUCCESS("Done."))
