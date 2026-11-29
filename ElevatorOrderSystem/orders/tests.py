from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from catalog.models import MasterProduct
from configurator.models import ConfigurationField, ConfigurationOption
from configurator.services import generate_reference
from orders.ai_services import AIAnalysisError
from orders.models import AIAnalysis, SalesOrder, SalesOrderConfiguration
from orders.services import create_sales_order


SUCCESSFUL_AI_RESULT = {
    "classification": "SIGNIFICANTLY_DIFFERENT",
    "attention_level": "HIGH",
    "summary": "Configuration éloignée.",
    "key_differences": ["Type de Manœuvre"],
    "recommendation": "Validation du pilote recommandée.",
}


class AIAnalysisEndpointTestBase(TestCase):
    """
    Shared fixtures for the Pilot and Seller AI-analysis endpoints:
    one configuration field with two coded options, one MasterProduct,
    and one order owned by `self.seller`.
    """

    def setUp(self):
        self.client = APIClient()
        self.pilot = User.objects.create_user(
            username="pilot",
            password="pass",
            role=User.Role.PILOT,
        )
        self.seller = User.objects.create_user(
            username="seller",
            password="pass",
            role=User.Role.SELLER,
        )
        self.other_seller = User.objects.create_user(
            username="other-seller",
            password="pass",
            role=User.Role.SELLER,
        )

        field = ConfigurationField.objects.create(
            name="Type de Manœuvre",
            position=1,
        )
        ConfigurationOption.objects.create(
            field=field,
            label="Table",
            code="T01",
        )
        ConfigurationOption.objects.create(
            field=field,
            label="Hydraulique",
            code="H01",
        )
        MasterProduct.objects.create(reference="H01")

        self.order = SalesOrder.objects.create(
            seller=self.seller,
            customer_name="Client Test",
            generated_reference="T01",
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


class PilotAIAnalysisEndpointTests(AIAnalysisEndpointTestBase):
    def setUp(self):
        super().setUp()
        self.url = f"/api/orders/pilot/{self.order.pk}/ai-analysis/"

    def test_requires_authentication(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 401)

    def test_requires_pilot_role(self):
        self.client.force_authenticate(user=self.seller)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)

    def test_order_not_found(self):
        self.client.force_authenticate(user=self.pilot)
        response = self.client.post("/api/orders/pilot/99999/ai-analysis/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["message"], "Commande introuvable.")

    @patch("orders.ai_services.request_ai_analysis")
    def test_successful_ai_analysis(self, mocked_request):
        mocked_request.return_value = dict(SUCCESSFUL_AI_RESULT)

        self.client.force_authenticate(user=self.pilot)
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["reference"], "T01")
        self.assertEqual(response.data["reference_status"], "NOT_FOUND")
        self.assertEqual(
            response.data["ai_analysis"]["classification"],
            "SIGNIFICANTLY_DIFFERENT",
        )
        self.assertEqual(len(response.data["similar_products"]), 1)
        self.assertEqual(response.data["similar_products"][0]["reference"], "H01")

        # The order's deterministic fields must never be touched by the
        # AI assistance layer.
        self.order.refresh_from_db()
        self.assertEqual(self.order.generated_reference, "T01")
        self.assertEqual(self.order.reference_status, SalesOrder.ReferenceStatus.NOT_FOUND)

        # A successful analysis is persisted as an audit trail.
        self.assertEqual(AIAnalysis.objects.filter(order=self.order).count(), 1)
        saved = AIAnalysis.objects.get(order=self.order)
        self.assertEqual(saved.classification, "SIGNIFICANTLY_DIFFERENT")
        self.assertEqual(response.data["analysis_id"], saved.id)

    @patch("orders.ai_services.request_ai_analysis")
    def test_ai_failure_returns_similar_products(self, mocked_request):
        mocked_request.side_effect = AIAnalysisError(
            "La clé API Gemini n'est pas configurée (GEMINI_API_KEY)."
        )

        self.client.force_authenticate(user=self.pilot)
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 503)
        self.assertIsNone(response.data["ai_analysis"])
        self.assertEqual(response.data["reference"], "T01")
        self.assertEqual(response.data["similar_products"][0]["reference"], "H01")
        self.assertIn("GEMINI_API_KEY", response.data["message"])

        # A failed AI call must not fail the order or leave a partial
        # analysis row behind.
        self.order.refresh_from_db()
        self.assertEqual(self.order.reference_status, SalesOrder.ReferenceStatus.NOT_FOUND)
        self.assertEqual(AIAnalysis.objects.filter(order=self.order).count(), 0)


class SellerAIAnalysisEndpointTests(AIAnalysisEndpointTestBase):
    """
    Covers the seller-facing endpoint at POST /api/orders/<id>/ai-analysis/,
    matching the workflow: seller configures -> reference generated and
    checked -> seller clicks "Analyser avec IA".
    """

    def setUp(self):
        super().setUp()
        self.url = f"/api/orders/{self.order.pk}/ai-analysis/"

    def test_requires_authentication(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 401)

    def test_pilot_cannot_use_seller_endpoint(self):
        self.client.force_authenticate(user=self.pilot)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)

    def test_seller_cannot_analyse_another_sellers_order(self):
        self.client.force_authenticate(user=self.other_seller)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)

    @patch("orders.ai_services.request_ai_analysis")
    def test_seller_can_analyse_own_order(self, mocked_request):
        mocked_request.return_value = dict(SUCCESSFUL_AI_RESULT)

        self.client.force_authenticate(user=self.seller)
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["ai_analysis"]["classification"],
            "SIGNIFICANTLY_DIFFERENT",
        )
        self.assertEqual(AIAnalysis.objects.filter(order=self.order).count(), 1)

    @patch("orders.ai_services.request_ai_analysis")
    def test_ai_unavailable_does_not_break_seller_response(self, mocked_request):
        mocked_request.side_effect = AIAnalysisError(
            "Le service d'IA est indisponible."
        )

        self.client.force_authenticate(user=self.seller)
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 503)
        self.assertIsNone(response.data["ai_analysis"])
        # Deterministic information must remain visible even when the
        # AI provider is down.
        self.assertEqual(response.data["reference"], "T01")
        self.assertEqual(response.data["reference_status"], "NOT_FOUND")


class OrderCreationUnaffectedByAITests(TestCase):
    """
    End-to-end check that order creation, reference generation, and
    reference verification are untouched by the AI-assistance feature:
    the create-order endpoint never imports or calls the AI service,
    and both EXISTS and NOT_FOUND references still work exactly as
    before.
    """

    def _seed_full_configuration(self):
        options_by_field = {}

        for position in range(1, 12):
            field = ConfigurationField.objects.create(
                name=f"Field {position}",
                position=position,
            )
            option = ConfigurationOption.objects.create(
                field=field,
                label=f"Option {position}",
                code=f"F{position:02d}",
            )
            options_by_field[position] = option

        return options_by_field

    def setUp(self):
        self.client = APIClient()
        self.seller = User.objects.create_user(
            username="seller",
            password="pass",
            role=User.Role.SELLER,
        )
        self.options = self._seed_full_configuration()
        self.option_ids = [
            self.options[position].id for position in range(1, 12)
        ]
        self.expected_reference = generate_reference(self.option_ids)

    def test_new_reference_is_not_found(self):
        self.client.force_authenticate(user=self.seller)

        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Client Nouveau",
                "option_ids": self.option_ids,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["generated_reference"], self.expected_reference)
        self.assertEqual(response.data["reference_status"], "NOT_FOUND")

    def test_existing_reference_is_flagged_as_exists(self):
        MasterProduct.objects.create(reference=self.expected_reference)
        self.client.force_authenticate(user=self.seller)

        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Client Existant",
                "option_ids": self.option_ids,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["reference_status"], "EXISTS")

    def test_ai_analysis_after_creation_does_not_change_reference_status(self):
        MasterProduct.objects.create(reference=self.expected_reference)
        self.client.force_authenticate(user=self.seller)

        create_response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Client Existant",
                "option_ids": self.option_ids,
            },
            format="json",
        )
        order_id = create_response.data["id"]

        with patch("orders.ai_services.request_ai_analysis") as mocked_request:
            mocked_request.return_value = dict(SUCCESSFUL_AI_RESULT)
            analysis_response = self.client.post(
                f"/api/orders/{order_id}/ai-analysis/",
            )

        self.assertEqual(analysis_response.status_code, 200)

        order = SalesOrder.objects.get(pk=order_id)
        self.assertEqual(order.reference_status, SalesOrder.ReferenceStatus.EXISTS)
        self.assertEqual(order.generated_reference, self.expected_reference)
