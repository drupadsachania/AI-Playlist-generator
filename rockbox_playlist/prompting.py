"""Prompt construction for playlist intent generation."""

from __future__ import annotations

import json
from typing import Any, Mapping

from .intent_schema import INTENT_SCHEMA, INTENT_SCHEMA_EXAMPLE


def build_intent_prompt(user_request: str, context: Mapping[str, Any]) -> dict[str, Any]:
    """Build a strict JSON prompt for intent generation.

    The prompt explicitly forbids file paths and requires schema compliance.
    """

    return {
        "instruction": (
            "You are a local playlist intent assistant. "
            "Return only valid JSON that matches the provided schema. "
            "Never include file paths, filenames, or track titles. "
            "Only output the JSON object."
        ),
        "schema": INTENT_SCHEMA,
        "example": INTENT_SCHEMA_EXAMPLE,
        "request": user_request,
        "context": context,
        "response_format": "json",
    }


def serialize_prompt(prompt: Mapping[str, Any]) -> str:
    """Serialize a prompt to JSON for an LLM connector."""

    return json.dumps(prompt, ensure_ascii=False)
