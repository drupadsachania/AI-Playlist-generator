"""JSON schema for LLM playlist intents."""

INTENT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": ["mood", "energy", "genres", "bpm_range", "target_length_minutes"],
    "properties": {
        "mood": {"type": ["string", "null"]},
        "energy": {"type": ["string", "null"]},
        "genres": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 0,
        },
        "bpm_range": {
            "type": "object",
            "additionalProperties": False,
            "required": ["min", "max"],
            "properties": {
                "min": {"type": ["number", "null"]},
                "max": {"type": ["number", "null"]},
            },
        },
        "target_length_minutes": {"type": ["number", "null"], "minimum": 0},
        "artist_dedup": {"type": "boolean", "default": True},
    },
}

INTENT_SCHEMA_EXAMPLE = {
    "mood": "uplifting",
    "energy": "high",
    "genres": ["rock", "alternative"],
    "bpm_range": {"min": 120, "max": 160},
    "target_length_minutes": 45,
    "artist_dedup": True,
}
