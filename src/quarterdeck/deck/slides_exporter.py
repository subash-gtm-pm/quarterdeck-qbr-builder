"""Google Slides payload. The file on disk is a mock. Live mode creates a presentation."""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from quarterdeck.deck.theme import Theme
from quarterdeck.errors import ConnectorNotConfigured
from quarterdeck.models import QbrPackage


def build_slides_document(package: QbrPackage, theme: Theme) -> dict:
    """A Slides-shaped document a live exporter can turn into batchUpdate calls."""
    sections = [
        ("Cover", [package.account.name, package.quarter_label, package.health]),
        ("Executive summary", package.narrative.executive_bullets),
        ("Adoption and usage", package.narrative.adoption_notes),
        ("Value and ROI", package.narrative.value_notes),
        ("Support and SLA", package.narrative.support_notes),
        ("Peer benchmark", package.narrative.benchmark_notes),
        ("Risks", package.narrative.risks or ["No risk rule fired this quarter."]),
        ("Opportunities", package.narrative.opportunities or ["No expansion rule fired this quarter."]),
        ("Recommendations", package.narrative.recommendations),
    ]
    slides = []
    requests = []
    for index, (title, body) in enumerate(sections):
        object_id = f"qbr_slide_{index}"
        slides.append({"objectId": object_id, "title": title, "body": list(body)})
        requests.append(
            {
                "createSlide": {
                    "objectId": object_id,
                    "slideLayoutReference": {"predefinedLayout": "TITLE_AND_BODY"},
                }
            }
        )
    return {
        "synthetic": True,
        "product": "quarterdeck",
        "theme": theme.id,
        "title": f"QBR {package.account.name} {package.quarter_label} (synthetic)",
        "slides": slides,
        "requests": requests,
        "live_note": (
            "With GOOGLE_SLIDES_ACCESS_TOKEN set, Quarterdeck creates an empty presentation "
            "and returns its id. Placeholder ids from that create call are required before "
            "these requests can insert text. The mock file is the reviewable payload."
        ),
    }


def write_mock(document: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    return path


class GoogleSlidesExporter:
    """Creates a real presentation when a bearer token is configured."""

    def __init__(self, access_token: str) -> None:
        if not access_token:
            raise ConnectorNotConfigured("GOOGLE_SLIDES_ACCESS_TOKEN is empty. The mock JSON was still written.")
        self.access_token = access_token

    def create_presentation(self, document: dict) -> str:
        response = httpx.post(
            "https://slides.googleapis.com/v1/presentations",
            headers={"Authorization": f"Bearer {self.access_token}"},
            json={"title": document["title"]},
            timeout=30.0,
        )
        response.raise_for_status()
        return str(response.json()["presentationId"])
