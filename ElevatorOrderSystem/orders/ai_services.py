"""
Isolated service responsible for calling the external AI provider.

This module is an assistance layer only:
- it never changes generated_reference or reference_status;
- it never creates or modifies any Odoo/MasterProduct data;
- it never blocks or participates in order creation;
- any failure here is caught and turned into a clear, user-facing
  message while the deterministic parts of the analysis (reference,
  reference status, similar products) remain available.
"""

import json
import logging

from django.conf import settings

from catalog.similarity import (
    build_order_configuration,
    find_similar_master_products,
)

from .models import AIAnalysis

logger = logging.getLogger(__name__)

VALID_CLASSIFICATIONS = set(AIAnalysis.Classification.values)
VALID_ATTENTION_LEVELS = set(AIAnalysis.AttentionLevel.values)

# Requests to the AI provider are bounded so a slow/unresponsive
# provider can never hang an "Analyser avec IA" click indefinitely.
AI_REQUEST_TIMEOUT_MS = 15_000


class AIAnalysisError(Exception):
    """Raised when the external AI analysis cannot be completed."""


def build_analysis_payload(order, similar_products=None):
    """
    Build the structured, minimal payload sent to the AI provider.

    Only data already computed deterministically by this system is
    included (reference, reference status, the order's own saved
    configuration, and the similarity results) - the AI is given
    nothing to "discover" on its own.
    """
    if similar_products is None:
        similar_products = find_similar_master_products(order)

    configuration = {
        item["name"]: item["label"]
        for item in build_order_configuration(order)
    }

    return {
        "reference": order.generated_reference,
        "reference_status": order.reference_status,
        "configuration": configuration,
        "similar_products": similar_products,
    }


def _response_schema():
    return {
        "type": "OBJECT",
        "properties": {
            "classification": {
                "type": "STRING",
                "enum": sorted(VALID_CLASSIFICATIONS),
            },
            "attention_level": {
                "type": "STRING",
                "enum": sorted(VALID_ATTENTION_LEVELS),
            },
            "summary": {"type": "STRING"},
            "key_differences": {
                "type": "ARRAY",
                "items": {"type": "STRING"},
            },
            "recommendation": {"type": "STRING"},
        },
        "required": [
            "classification",
            "attention_level",
            "summary",
            "key_differences",
            "recommendation",
        ],
    }


def _extract_json(text):
    if not text:
        raise AIAnalysisError("La réponse de l'IA est vide.")

    stripped = text.strip()

    # Defensive fallback: response_mime_type="application/json" means
    # the model should not wrap its answer in a markdown code fence,
    # but strip one if present rather than fail on it.
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.lower().startswith("json"):
            stripped = stripped[4:]
        stripped = stripped.strip()

    try:
        return json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise AIAnalysisError(
            "L'IA a renvoyé un JSON invalide."
        ) from exc


def _normalize_ai_result(data):
    if not isinstance(data, dict):
        raise AIAnalysisError("L'IA a renvoyé un JSON invalide.")

    classification = str(data.get("classification", "")).upper()
    attention_level = str(data.get("attention_level", "")).upper()
    key_differences = data.get("key_differences") or []

    if classification not in VALID_CLASSIFICATIONS:
        raise AIAnalysisError(
            "L'IA a renvoyé une classification non reconnue."
        )
    if attention_level not in VALID_ATTENTION_LEVELS:
        raise AIAnalysisError(
            "L'IA a renvoyé un niveau d'attention non reconnu."
        )
    if not isinstance(key_differences, list):
        raise AIAnalysisError(
            "L'IA a renvoyé des différences principales invalides."
        )

    return {
        "classification": classification,
        "attention_level": attention_level,
        "summary": str(data.get("summary") or "").strip(),
        "key_differences": [str(item) for item in key_differences],
        "recommendation": str(data.get("recommendation") or "").strip(),
    }


def _build_prompt(payload):
    return (
        "Tu es un assistant d'analyse pour un système de commandes d'ascenseurs.\n"
        "Analyse UNIQUEMENT les données JSON fournies. N'invente aucune référence, "
        "aucun produit et aucune information absente de ces données.\n"
        "Ces données sont déjà déterministes et faisant autorité (référence, "
        "statut de référence, produits similaires) : ne les modifie pas, "
        "contente-toi de les commenter.\n\n"
        f"{json.dumps(payload, ensure_ascii=False)}"
    )


def request_ai_analysis(payload):
    """
    Call the configured AI provider and return a validated result dict.

    Raises AIAnalysisError for every failure mode (missing key, missing
    SDK, network/provider error, malformed response) so callers have a
    single exception type to handle.
    """
    api_key = getattr(settings, "GEMINI_API_KEY", "") or ""
    if not api_key:
        raise AIAnalysisError(
            "La clé API Gemini n'est pas configurée (GEMINI_API_KEY)."
        )

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise AIAnalysisError(
            "Le SDK Google GenAI n'est pas installé (google-genai)."
        ) from exc

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=AI_REQUEST_TIMEOUT_MS),
        )
        response = client.models.generate_content(
            model=getattr(settings, "GEMINI_MODEL", "gemini-3.6-flash"),
            contents=_build_prompt(payload),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=_response_schema(),
            ),
        )
        text = getattr(response, "text", None)
    except AIAnalysisError:
        raise
    except Exception as exc:
        logger.exception("AI analysis provider call failed")
        raise AIAnalysisError(
            "Le service d'IA est indisponible."
        ) from exc

    return _normalize_ai_result(_extract_json(text))


def perform_ai_analysis(order):
    """
    Run the full AI-assistance analysis for a single order and return a
    response payload ready to serialize.

    The deterministic parts (reference, reference status, similar
    products) are always computed and always included, even if the AI
    call itself fails - the caller never has to fall back to a second
    code path for the "AI unavailable" case. On success, the analysis
    is persisted as an audit trail.
    """
    similar_products = find_similar_master_products(order)
    payload = build_analysis_payload(order, similar_products)

    base_response = {
        "reference": order.generated_reference,
        "reference_status": order.reference_status,
        "similar_products": similar_products,
    }

    try:
        ai_result = request_ai_analysis(payload)
    except AIAnalysisError as exc:
        return {
            **base_response,
            "ai_analysis": None,
            "message": str(exc),
        }

    analysis = AIAnalysis.objects.create(
        order=order,
        classification=ai_result["classification"],
        attention_level=ai_result["attention_level"],
        summary=ai_result["summary"],
        recommendation=ai_result["recommendation"],
        key_differences=ai_result["key_differences"],
        model_name=getattr(settings, "GEMINI_MODEL", ""),
    )

    return {
        **base_response,
        "ai_analysis": ai_result,
        "analysis_id": analysis.id,
        "analysed_at": analysis.created_at,
    }
