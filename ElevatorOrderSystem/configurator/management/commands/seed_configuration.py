from django.core.management.base import BaseCommand

from configurator.models import ConfigurationField, ConfigurationOption


CONFIGURATION = [
    {
        "position": 1,
        "name": "Type de Manouvre",
        "options": [
            "Electrique Une Seule Vitesse",
            "Electrique Deux Vitesses",
            "Electrique 3VF",
            "Hydraulique Directe",
            "Hydraulique Etoile/Triangle",
        ],
    },
    {
        "position": 2,
        "name": "Type de Carte",
        "options": [
            "AS200",
            "AS708",
            "AS7100V4.0",
            "AS7100PlusV1.0",
            "AS7120",
            "AS7100PlusV2.x",
            "ARL300",
        ],
    },
    {
        "position": 3,
        "name": "Type de Variateur",
        "options": [
            "Pas de Variateur",
            "LM1S",
            "LM2A",
            "LM2C",
            "ADrive",
            "LM3",
        ],
    },
    {
        "position": 4,
        "name": "Puissance",
        "options": [
            "05.5Kw",
            "07.5Kw",
            "11.0Kw",
            "15.0Kw",
            "18.0Kw",
            "22.0Kw",
        ],
    },
    {
        "position": 5,
        "name": "Nbre d'accès",
        "options": [
            "un accès",
            "deux accès",
        ],
    },
    {
        "position": 6,
        "name": "Type d'accès",
        "options": [
            "Parois Lisse (sans porte cabine)",
            "semi-automatique",
            "automatique VF.",
            "automatique Triphasé.",
            "automatique monophasé",
        ],
    },
    {
        "position": 7,
        "name": "TensionFrein/Vanne",
        "options": [
            "Frein 60VDC",
            "Frein 80VDC",
            "Frein 110VDC",
            "Frein 220VDC",
            "Vanne 48VDC",
            "Vanne 60VDC",
            "Vanne 110VDC",
            "Vanne 220VDC",
        ],
    },
    {
        "position": 8,
        "name": "Tension de la came",
        "options": [
            "Pas de came mobile",
            "Came 60VDC",
            "Came 80VDC",
            "Came 110VDC",
            "Came 220VDC",
        ],
    },
    {
        "position": 9,
        "name": "ISO Nivelage Porte Ouverte",
        "options": [
            "releveling porte ouverte",
            "pas de releveling porte ouverte",
        ],
    },
    {
        "position": 10,
        "name": "système de mise à niveau",
        "options": [
            "sans le système de secours Batterie",
            "avec le système de secours Batterie",
        ],
    },
    {
        "position": 11,
        "name": "Dimension du tableau",
        "options": [
            "Dim: 450x600x160",
            "Dim: 550x600x160",
            "Dim: 700x500x160",
            "Dim: 800x600x160",
            "Dim: 800x600x260",
            "Dim: 900x600x260",
            "Dim: 2000x400x260",
            "Dim: 2000x300x200",
        ],
    },
]


class Command(BaseCommand):
    help = "Create the initial configuration fields and options."

    def handle(self, *args, **options):
        total_fields = 0
        total_options = 0

        for field_data in CONFIGURATION:
            field, created = ConfigurationField.objects.update_or_create(
                position=field_data["position"],
                defaults={
                    "name": field_data["name"],
                    "is_active": True,
                },
            )

            if created:
                total_fields += 1

            for option_label in field_data["options"]:
                option, created = ConfigurationOption.objects.get_or_create(
                    field=field,
                    label=option_label,
                    defaults={
                        "code": "",
                        "is_active": True,
                    },
                )

                if created:
                    total_options += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Configuration seeded successfully: "
                f"{total_fields} fields and "
                f"{total_options} options created."
            )
        )