from __future__ import annotations

from quarterdeck.models import Narrative
from quarterdeck.narrative.guard import novel_numbers, ungrounded_numbers
from quarterdeck.narrative.polish import apply_polish


def test_template_prose_is_grounded(bundle, assumptions):
    from quarterdeck.roi.engine import build_qbr

    for account in bundle.crm.list_accounts():
        for quarter in ("2026Q1", "2026Q2", "2026Q3"):
            package = build_qbr(account.account_id, quarter, assumptions, bundle)
            assert ungrounded_numbers(package.narrative.prose(), package.ledger) == []


def test_hallucinated_percent_is_rejected(vesper):
    bad = "Adoption reached 99.4% and the renewal is safe."
    assert ungrounded_numbers(bad, vesper.ledger)


def test_real_adoption_percent_is_accepted(vesper):
    from quarterdeck.formatting import format_metric

    text = f"Adoption is {format_metric(vesper.ledger.get('adoption_rate', '2026Q3'))}."
    assert ungrounded_numbers(text, vesper.ledger) == []


class _Rewrite:
    def __init__(self, narrative: Narrative) -> None:
        self.narrative = narrative

    def polish(self, _narrative: Narrative) -> Narrative:
        return self.narrative


def test_polish_keeps_a_rephrase_and_drops_a_new_number(vesper):
    rewritten = vesper.narrative.model_copy(deep=True)
    rewritten.executive_bullets = [bullet.replace(" is ", " was ") for bullet in rewritten.executive_bullets]
    kept = apply_polish(vesper.model_copy(deep=True), polish="openai", polisher=_Rewrite(rewritten))
    assert kept.narrative_mode == "polished"

    invented = vesper.narrative.model_copy(deep=True)
    invented.executive_bullets = [*invented.executive_bullets, "Hidden lift was 99.4%."]
    rejected = apply_polish(vesper.model_copy(deep=True), polish="openai", polisher=_Rewrite(invented))
    assert rejected.narrative_mode == "rejected_ungrounded"
    assert "99.4%" not in rejected.narrative.prose()


def test_novel_number_helper_flags_an_extra_token():
    assert novel_numbers("Value was $10.", "Value is $10.") == []
    assert novel_numbers("Value was $11.", "Value is $10.") == ["$11"]
