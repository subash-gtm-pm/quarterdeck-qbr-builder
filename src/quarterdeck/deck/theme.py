"""Brand colors for the deck. An account accent replaces copper so one book can carry two looks."""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Theme:
    id: str
    vendor_name: str
    product_name: str
    ink: str
    paper: str
    card: str
    copper: str
    green: str
    brick: str
    muted: str
    line: str
    font: str
    footer: str

    def with_accent(self, accent: str | None) -> Theme:
        if not accent:
            return self
        cleaned = accent.removeprefix("#")
        return replace(self, copper=cleaned)

    def health_color(self, health: str) -> str:
        return {"expanding": self.green, "steady": self.copper, "at_risk": self.brick}[health]


BRAMBLE = Theme(
    id="bramble",
    vendor_name="Bramble",
    product_name="Quarterdeck",
    ink="1C2430",
    paper="F3EEE4",
    card="FFFCF8",
    copper="C4622D",
    green="1F6A45",
    brick="8E2F2F",
    muted="6E675C",
    line="E4D9C8",
    font="Calibri",
    footer="Bramble Customer Success  ·  Synthetic fixture  ·  Quarterdeck",
)

SLATE = Theme(
    id="slate",
    vendor_name="Bramble",
    product_name="Quarterdeck",
    ink="1A2332",
    paper="F4F1EA",
    card="FFFcf7",
    copper="3E5C76",
    green="2E6B4E",
    brick="8C3A3A",
    muted="6A7280",
    line="D9D3C7",
    font="Calibri",
    footer="Bramble Customer Success  ·  Synthetic fixture  ·  Quarterdeck",
)

THEMES = {"bramble": BRAMBLE, "slate": SLATE}


def resolve_theme(theme_id: str, accent: str | None = None) -> Theme:
    try:
        base = THEMES[theme_id]
    except KeyError as exc:
        known = ", ".join(sorted(THEMES))
        raise KeyError(f"Unknown theme '{theme_id}'. Known themes: {known}.") from exc
    return base.with_accent(accent)
