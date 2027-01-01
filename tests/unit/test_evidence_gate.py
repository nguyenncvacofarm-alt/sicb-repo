from dataclasses import replace

import pytest

from sicb.evidence.excerpt import check_excerpt
from sicb.evidence.gate import AUTO, DRAFT, SOFTEN, Evidence, decide

SRC = "Results: cordycepin reduced the inflammation index in rats given 15 mg daily."
GOOD = Evidence("direct", "primary_study", "open_access", True, "matched", "clear")
BASE = dict(auto_approve=True, claim_intent="research_finding", risk_level="medium",
            evidence=[GOOD], strength="ok", second_model="pass")


def test_excerpt():
    assert check_excerpt("reduced the  inflammation index in rats", SRC) == "matched"
    assert check_excerpt("reduced the inflammation index in humans", SRC) == "not_found"
    assert check_excerpt("5 mg daily", "x") == "unchecked"
    assert check_excerpt("given 15 mg daily.", SRC) == "unchecked"
    assert check_excerpt("5 mg daily for two weeks", "rats got 15 mg daily for two weeks") == "not_found"


def test_all_pass():
    assert decide(**BASE)[0] == AUTO


@pytest.mark.parametrize("change", [
    {"auto_approve": False}, {"claim_intent": "health_effect"}, {"claim_intent": "dosage"},
    {"risk_level": "high"}, {"evidence": []}, {"second_model": "unknown"}, {"strength": "unknown"},
    {"evidence": [replace(GOOD, retraction_check="unknown")]},
    {"evidence": [replace(GOOD, access="abstract_only")]},
    {"evidence": [replace(GOOD, excerpt_check_state="not_found")]},
    {"evidence": [replace(GOOD, transfer_flags=("species_mismatch",))]},
    {"evidence": [GOOD, replace(GOOD, direction="contradicts")]},
])
def test_fail_closed(change):
    assert decide(**{**BASE, **change})[0] == DRAFT


def test_soften_limit():
    assert decide(**{**BASE, "strength": "too_strong"})[0] == SOFTEN
    assert decide(**{**BASE, "strength": "too_strong", "soften_count": 2})[0] == DRAFT
