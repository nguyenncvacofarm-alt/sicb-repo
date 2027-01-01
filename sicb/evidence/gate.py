"""Xếp làn một claim (spec 18.2 và 19.2). Fail-closed: thiếu hay không rõ thì thành nháp."""
from dataclasses import dataclass

AUTO, SOFTEN, DRAFT = "auto", "soften", "draft"
MAX_SOFTEN = 2
BLOCKING_FLAGS = {"species_mismatch", "preparation_mismatch"}


@dataclass(frozen=True)
class Evidence:
    relevance_status: str = "irrelevant"
    source_type: str | None = None
    access: str | None = None
    full_text_read: bool = False
    excerpt_check_state: str = "unchecked"
    retraction_check: str = "unknown"
    direction: str = "supports"
    transfer_flags: tuple = ()


def qualifies(e: Evidence) -> bool:
    return (
        e.relevance_status == "direct"
        and e.source_type == "primary_study"
        and e.access == "open_access"
        and e.full_text_read is True
        and e.excerpt_check_state == "matched"
        and e.retraction_check == "clear"
        and e.direction == "supports"
        and not BLOCKING_FLAGS & set(e.transfer_flags)
    )


def decide(*, auto_approve: bool, claim_intent: str, risk_level: str, evidence: list,
           strength: str = "unknown", second_model: str = "unknown", soften_count: int = 0):
    """strength: 'ok' | 'too_strong' | 'unknown'. Trả (làn, lý do)."""
    if auto_approve is not True:
        return DRAFT, "auto_off"
    if claim_intent != "research_finding" or risk_level not in ("low", "medium"):
        return DRAFT, "high_risk"
    if any(e.direction in ("contradicts", "mixed", "no_effect") for e in evidence):
        return DRAFT, "conflicting_sources"
    if not any(qualifies(e) for e in evidence):
        return DRAFT, "no_qualifying_evidence"
    if strength == "too_strong":
        return (SOFTEN, "wording_too_strong") if soften_count < MAX_SOFTEN else (DRAFT, "soften_limit")
    if strength != "ok":
        return DRAFT, "strength_unknown"
    if second_model != "pass":
        return DRAFT, "second_model"
    return AUTO, "all_checks_passed"
