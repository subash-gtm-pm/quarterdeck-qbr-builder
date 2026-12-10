"""Optional prose polish. A number the template did not use is rejected."""

from __future__ import annotations

import json
from typing import Protocol

import httpx

from quarterdeck.models import Narrative, QbrPackage
from quarterdeck.narrative.guard import novel_numbers, ungrounded_numbers

_SYSTEM = (
    "You rewrite quarterly business review prose for clarity. "
    "Do not add, drop, or change any number, percent, currency amount, multiple, "
    "ordinal, or date. Keep every numeric token exactly as written. "
    "Return a JSON object with the same keys as the input: executive_bullets, wins, "
    "risks, opportunities, recommendations, adoption_notes, value_notes, support_notes, "
    "benchmark_notes. Each value is a list of strings."
)


class Polisher(Protocol):
    def polish(self, narrative: Narrative) -> Narrative: ...


def _parse_narrative(content: str) -> Narrative:
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    payload = json.loads(text)
    return Narrative.model_validate(payload)


def _chat(url: str, headers: dict[str, str], body: dict) -> str:
    response = httpx.post(url, headers=headers, json=body, timeout=60.0)
    response.raise_for_status()
    payload = response.json()
    if "choices" in payload:
        return str(payload["choices"][0]["message"]["content"])
    if "content" in payload and isinstance(payload["content"], list):
        return str(payload["content"][0]["text"])
    message = payload.get("message") or {}
    return str(message.get("content") or "")


class OpenAiPolisher:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def polish(self, narrative: Narrative) -> Narrative:
        content = _chat(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}"},
            {
                "model": self.model,
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": narrative.model_dump_json()},
                ],
            },
        )
        return _parse_narrative(content)


class AnthropicPolisher:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def polish(self, narrative: Narrative) -> Narrative:
        content = _chat(
            "https://api.anthropic.com/v1/messages",
            {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
            {
                "model": self.model,
                "max_tokens": 2000,
                "temperature": 0,
                "system": _SYSTEM,
                "messages": [{"role": "user", "content": narrative.model_dump_json()}],
            },
        )
        return _parse_narrative(content)


class OllamaPolisher:
    def __init__(self, host: str, model: str) -> None:
        self.host = host.rstrip("/")
        self.model = model

    def polish(self, narrative: Narrative) -> Narrative:
        content = _chat(
            f"{self.host}/api/chat",
            {},
            {
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": narrative.model_dump_json()},
                ],
            },
        )
        return _parse_narrative(content)


def make_polisher(mode: str, settings) -> Polisher | None:
    if settings is None:
        return None
    if mode == "openai" and settings.openai_api_key:
        return OpenAiPolisher(settings.openai_api_key, settings.openai_model)
    if mode == "anthropic" and settings.anthropic_api_key:
        return AnthropicPolisher(settings.anthropic_api_key, settings.anthropic_model)
    if mode == "ollama" and settings.ollama_host:
        return OllamaPolisher(settings.ollama_host, settings.ollama_model)
    return None


def apply_polish(
    package: QbrPackage,
    *,
    polish: str = "off",
    settings=None,
    polisher: Polisher | None = None,
) -> QbrPackage:
    mode = (polish or "off").strip().lower()
    if mode in {"", "off", "template"}:
        package.narrative_mode = "template"
        return package
    active = polisher if polisher is not None else make_polisher(mode, settings)
    if active is None:
        package.narrative_mode = "template_no_credentials"
        return package
    original = package.narrative.prose()
    try:
        candidate = active.polish(package.narrative)
    except Exception:
        package.narrative_mode = "polish_error_fallback"
        return package
    # Subset of the template, then the ledger. A rewrite may drop a sentence.
    # It may not introduce a figure, even one that happens to exist elsewhere
    # in the ledger. Failure keeps the template so the deck still ships.
    novel = novel_numbers(candidate.prose(), original)
    ungrounded = ungrounded_numbers(candidate.prose(), package.ledger)
    if novel or ungrounded:
        package.narrative_mode = "rejected_ungrounded"
        return package
    package.narrative = candidate
    package.narrative_mode = "polished"
    return package
