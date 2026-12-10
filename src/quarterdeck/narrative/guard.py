"""Reject any numeric token that a metric's canonical format does not produce.

Dates, quarter labels, years, and the incident class P1 are stripped first.
Those digits are names, not measurements. Matching the formatted string,
not the raw float, keeps 2.77x and 2.765 from drifting apart.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quarterdeck.formatting import format_metric
from quarterdeck.models import MetricLedger

_ISO_DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
_QUARTER_KEY = re.compile(r"\b20\d{2}Q[1-4]\b")
_QUARTER_TOKEN = re.compile(r"\bQ[1-4]\b")
_YEAR = re.compile(r"\b20(?:2[0-9]|3[0-5])\b")
_LIST_MARKER = re.compile(r"(?m)^\s*\d{1,2}[.)]\s+")
# P1 is the incident class name. The count sits in front of it as its own token.
_INCIDENT_CLASS = re.compile(r"\bP[1-4]\b")
_NUMBER = re.compile(
    r"(?P<sign>[+-])?(?P<usd>\$)?(?P<num>\d{1,3}(?:,\d{3})+|\d+)"
    r"(?:\.(?P<frac>\d+))?(?P<suffix>%|x|\s*pp|st|nd|rd|th)?"
)


@dataclass(frozen=True)
class NumberToken:
    kind: str
    canonical: str
    raw: str

    @property
    def key(self) -> tuple[str, str]:
        return (self.kind, self.canonical)


def _clean(text: str) -> str:
    text = _ISO_DATE.sub(" ", text)
    text = _QUARTER_KEY.sub(" ", text)
    text = _QUARTER_TOKEN.sub(" ", text)
    text = _YEAR.sub(" ", text)
    text = _LIST_MARKER.sub(" ", text)
    text = _INCIDENT_CLASS.sub(" ", text)
    return text


def _kind(usd: str | None, suffix: str | None) -> str:
    if usd:
        return "usd"
    if not suffix:
        return "plain"
    token = suffix.strip()
    if token == "%":
        return "percent"
    if token == "x":
        return "multiple"
    if token == "pp":
        return "pp"
    return "plain"


def extract_numbers(text: str) -> list[NumberToken]:
    found: list[NumberToken] = []
    for match in _NUMBER.finditer(_clean(text)):
        sign = match.group("sign") or ""
        if sign == "+":
            sign = ""
        digits = match.group("num").replace(",", "")
        frac = match.group("frac")
        canonical = f"{sign}{digits}" + (f".{frac}" if frac else "")
        kind = _kind(match.group("usd"), match.group("suffix"))
        found.append(NumberToken(kind=kind, canonical=canonical, raw=match.group(0)))
    return found


def allowed_keys(ledger: MetricLedger) -> set[tuple[str, str]]:
    keys: set[tuple[str, str]] = set()
    for record in ledger.records:
        for token in extract_numbers(format_metric(record)):
            keys.add(token.key)
    return keys


def ungrounded_numbers(text: str, ledger: MetricLedger) -> list[str]:
    allowed = allowed_keys(ledger)
    bad: list[str] = []
    for token in extract_numbers(text):
        if token.key not in allowed:
            bad.append(token.raw)
    return bad


def novel_numbers(candidate: str, original: str) -> list[str]:
    """Numbers in the polished text that the template did not already use."""
    known = {token.key for token in extract_numbers(original)}
    bad: list[str] = []
    for token in extract_numbers(candidate):
        if token.key not in known:
            bad.append(token.raw)
    return bad
