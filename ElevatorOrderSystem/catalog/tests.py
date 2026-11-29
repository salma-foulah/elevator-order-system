from django.test import TestCase

from accounts.models import User
from catalog.models import MasterProduct
from catalog.similarity import (
    compare_configurations,
    decode_master_reference,
    find_similar_master_products,
)
from configurator.models import ConfigurationField, ConfigurationOption
from orders.models import SalesOrder, SalesOrderConfiguration


class SimilarityServiceTests(TestCase):
    def setUp(self):
        self.seller = User.objects.create_user(
            username="seller",
            password="pass",
            role=User.Role.SELLER,
        )

        self.field_manoeuvre = ConfigurationField.objects.create(
            name="Type de Manœuvre",
            position=1,
        )
        self.field_carte = ConfigurationField.objects.create(
            name="Type de Carte",
            position=2,
        )
        self.field_puissance = ConfigurationField.objects.create(
            name="Puissance",
            position=3,
        )

        self.opt_table = ConfigurationOption.objects.create(
            field=self.field_manoeuvre,
            label="Table",
            code="T01",
        )
        self.opt_hydro = ConfigurationOption.objects.create(
            field=self.field_manoeuvre,
            label="Hydraulique",
            code="H01",
        )
        self.opt_as200 = ConfigurationOption.objects.create(
            field=self.field_carte,
            label="AS200",
            code="C02",
        )
        self.opt_as708 = ConfigurationOption.objects.create(
            field=self.field_carte,
            label="AS708",
            code="C08",
        )
        self.opt_11kw = ConfigurationOption.objects.create(
            field=self.field_puissance,
            label="11.0Kw",
            code="P11",
        )
        self.opt_15kw = ConfigurationOption.objects.create(
            field=self.field_puissance,
            label="15.0Kw",
            code="P15",
        )

        self.order = SalesOrder.objects.create(
            seller=self.seller,
            customer_name="Client Test",
            generated_reference="T01C02P15",
            reference_status=SalesOrder.ReferenceStatus.NOT_FOUND,
            status=SalesOrder.Status.SUBMITTED,
        )
        SalesOrderConfiguration.objects.create(
            order=self.order,
            category_name="Type de Manœuvre",
            option_label="Table",
            option_code="T01",
            display_order=1,
        )
        SalesOrderConfiguration.objects.create(
            order=self.order,
            category_name="Type de Carte",
            option_label="AS200",
            option_code="C02",
            display_order=2,
        )
        SalesOrderConfiguration.objects.create(
            order=self.order,
            category_name="Puissance",
            option_label="15.0Kw",
            option_code="P15",
            display_order=3,
        )

        MasterProduct.objects.create(reference="T01C02P11")
        MasterProduct.objects.create(reference="T01C08P15")
        MasterProduct.objects.create(reference="H01C02P15")
        MasterProduct.objects.create(reference="UNDECODABLE")

    def test_decode_master_reference(self):
        decoded = decode_master_reference("T01C02P11")
        self.assertEqual(
            [item["code"] for item in decoded],
            ["T01", "C02", "P11"],
        )

    def test_decode_requires_backtracking(self):
        """
        A left-to-right "longest matching prefix" scan is not safe:
        greedily consuming "AB" at field 1 leaves "CD", which matches
        nothing in field 2, even though "A" + "BCD" is a valid decode.
        The decoder must explore both options to find it.
        """
        field_one = ConfigurationField.objects.create(
            name="Backtrack Field 1",
            position=101,
        )
        field_two = ConfigurationField.objects.create(
            name="Backtrack Field 2",
            position=102,
        )

        option_a = ConfigurationOption.objects.create(
            field=field_one, label="A option", code="A",
        )
        ConfigurationOption.objects.create(
            field=field_one, label="AB option", code="AB",
        )
        ConfigurationOption.objects.create(
            field=field_two, label="BC option", code="BC",
        )
        option_bcd = ConfigurationOption.objects.create(
            field=field_two, label="BCD option", code="BCD",
        )

        fields_with_options = [
            (field_one, [option_a, ConfigurationOption.objects.get(code="AB")]),
            (field_two, [ConfigurationOption.objects.get(code="BC"), option_bcd]),
        ]

        decoded = decode_master_reference(
            "ABCD",
            fields_with_options=fields_with_options,
        )

        self.assertIsNotNone(decoded)
        self.assertEqual(
            [item["code"] for item in decoded],
            ["A", "BCD"],
        )

    def test_decode_rejects_ambiguous_reference(self):
        """
        When more than one full decode is possible against the current
        option codes, the decoder must not silently guess: it should
        report the reference as undecodable rather than risk attaching
        the wrong configuration to a MasterProduct.
        """
        field_one = ConfigurationField.objects.create(
            name="Ambiguous Field 1",
            position=101,
        )
        field_two = ConfigurationField.objects.create(
            name="Ambiguous Field 2",
            position=102,
        )

        opt_1a = ConfigurationOption.objects.create(
            field=field_one, label="A", code="A",
        )
        opt_1aa = ConfigurationOption.objects.create(
            field=field_one, label="AA", code="AA",
        )
        opt_2a = ConfigurationOption.objects.create(
            field=field_two, label="A", code="A",
        )
        opt_2aa = ConfigurationOption.objects.create(
            field=field_two, label="AA", code="AA",
        )

        fields_with_options = [
            (field_one, [opt_1a, opt_1aa]),
            (field_two, [opt_2a, opt_2aa]),
        ]

        # "AAA" decodes both as "A" + "AA" and as "AA" + "A".
        decoded = decode_master_reference(
            "AAA",
            fields_with_options=fields_with_options,
        )

        self.assertIsNone(decoded)

    def test_compare_nine_of_ten_style_percentage(self):
        current = [
            {"position": 1, "name": "A", "code": "1"},
            {"position": 2, "name": "B", "code": "2"},
            {"position": 3, "name": "C", "code": "3"},
            {"position": 4, "name": "D", "code": "4"},
            {"position": 5, "name": "E", "code": "5"},
            {"position": 6, "name": "F", "code": "6"},
            {"position": 7, "name": "G", "code": "7"},
            {"position": 8, "name": "H", "code": "8"},
            {"position": 9, "name": "I", "code": "9"},
            {"position": 10, "name": "Puissance", "code": "X"},
        ]
        candidate = [
            {**item, "code": item["code"] if item["name"] != "Puissance" else "Y"}
            for item in current
        ]
        result = compare_configurations(current, candidate)
        self.assertEqual(result["matching"], 9)
        self.assertEqual(result["total"], 10)
        self.assertEqual(result["similarity"], 90)
        self.assertEqual(result["differences"], ["Puissance"])

    def test_find_top_three_similar_products(self):
        results = find_similar_master_products(self.order)

        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]["similarity"], 67)
        self.assertEqual(
            {item["reference"] for item in results},
            {"T01C02P11", "T01C08P15", "H01C02P15"},
        )
        puissance_match = next(
            item for item in results if item["reference"] == "T01C02P11"
        )
        self.assertEqual(puissance_match["differences"], ["Puissance"])
        self.assertNotIn("UNDECODABLE", [item["reference"] for item in results])
