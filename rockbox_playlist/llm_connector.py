"""LLM connector interface for local models."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping


class LLMConnector(ABC):
    """Abstract LLM connector interface."""

    @abstractmethod
    def generate_intent(self, prompt: Mapping[str, Any]) -> dict[str, Any]:
        """Send a JSON prompt and return parsed JSON response."""


@dataclass(frozen=True)
class LlamaCppHTTPConnector(LLMConnector):
    base_url: str
    timeout_seconds: float = 30.0

    def generate_intent(self, prompt: Mapping[str, Any]) -> dict[str, Any]:
        payload = json.dumps(prompt, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            self.base_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc

        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise ValueError("LLM response was not valid JSON") from exc
