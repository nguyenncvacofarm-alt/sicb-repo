"""Bản tham chiếu (oracle) cho quy tắc hợp đồng SICB. KHÔNG PHẢI mã ứng dụng.

Mục đích: cho tests/contracts kiểm tra rằng contract-rules.yaml, JSON Schema và ví dụ nhất quán với nhau.
Phase 1 sẽ cài đặt lại logic tương đương trong service SICB (kèm Pydantic ở TECHNICAL_SPEC Phụ lục E.2);
không import file này từ mã ứng dụng, không triển khai nó.
"""
import hashlib
import hmac
import json
import pathlib

import yaml
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = ROOT / "contracts"
RULES = yaml.safe_load((C / "contract-rules.yaml").read_text(encoding="utf-8"))


def schema(name):
    return json.loads((C / "json-schema" / f"sicb-{name}-v1.1.schema.json").read_text(encoding="utf-8"))


def errors(name, obj):
    return list(Draft202012Validator(schema(name)).iter_errors(obj))


def normalize_role(role):
    return str(role).strip().lower()


# ---- trạng thái từ claim ----
def needs_verification(c):
    r = RULES["claim_requires_verification"]
    return c["claim_type"] not in r["claim_types_exempt"] or c["risk_level"] in r["always_if_risk_level"]


def fact_verification_status(claims):
    req = [c for c in claims if needs_verification(c)]
    if any(c["fact_status"] in ("rejected", "conflicting") for c in req): return "FAILED"
    if any(c["fact_status"] == "unverified" for c in req): return "PENDING"
    if any(c["fact_status"] == "limited" for c in req): return "HUMAN_REVIEW"
    return "VERIFIED" if req else "NOT_REQUIRED"


def merge_policy(statuses):
    m = RULES["policy_status"]["mapping"]
    order = ["BLOCKED", "HUMAN_REVIEW", "PENDING", "PASS"]
    mapped = [m[s] for s in statuses]
    return min(mapped, key=order.index) if mapped else "PENDING"


# ---- target / channel ----
def channel_target_ok(channel_id, pipeline_target):
    return RULES["channel_targets"].get(channel_id) == pipeline_target


def validate_scenes(outbox, scenes, brief_claim_ids):
    errs = []
    if not channel_target_ok(outbox["Channel_ID"], outbox["Pipeline_Target"]):
        errs.append("channel_target_mismatch")
    t = RULES["targets"][outbox["Pipeline_Target"]]
    scenes = sorted(scenes, key=lambda s: s["Scene_No"])
    if len(scenes) != t["scene_count"]: errs.append("scene_count")
    if [s["Scene_No"] for s in scenes] != list(range(1, t["scene_count"] + 1)): errs.append("scene_no")
    if len({s["Scene_Order"] for s in scenes}) != len(scenes): errs.append("scene_order")
    if t.get("durations_sec") and [s.get("Duration_Sec") for s in scenes] != t["durations_sec"]: errs.append("durations")
    if t.get("role_order") and [normalize_role(s["Scene_Role"]) for s in scenes] != t["role_order"]: errs.append("roles")
    for s in scenes:
        for e in errors("scene", s): errs.append(f"scene{s['Scene_No']}:{e.message[:40]}")
        for cid in filter(None, s.get("Claim_IDs", "").split("|")):
            if cid not in brief_claim_ids: errs.append(f"claim_not_in_brief:{cid}")
    return errs


# ---- hash / chữ ký / event ----
def payload_hash(outbox, scenes):
    keys = ["SICB_Job_ID", "Video_ID", "Pipeline_Target", "Editorial_Brief_ID", "Angle_ID"]
    body = {k: outbox[k] for k in keys}
    body["scenes"] = sorted(scenes, key=lambda s: s["Scene_No"])
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def approval_signature(secret, ob):
    msg = "|".join(ob[k] for k in ("SICB_Job_ID", "Video_ID", "Payload_Hash", "Approved_By", "Approved_At"))
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def event_id(e):
    raw = "|".join(str(e.get(k, "")) for k in ("SICB_Job_ID", "Event_Type", "Event_Source", "Retry_Count", "Renderer_Status", "Done_Count"))
    return hashlib.sha1(raw.encode()).hexdigest()


# ---- dispatch gate -> reason_codes (khớp contract-rules.yaml › dispatch_gates) ----
def dispatch_reasons(outbox, recomputed_hash, secret, supported_schema_versions=("1.1",)):
    r = []
    if outbox.get("Human_Approval") != "APPROVED" or not all(outbox.get(k) for k in ("Approved_By", "Approved_At")):
        r.append("APPROVAL_MISSING_OR_NOT_APPROVED")
    if outbox.get("Evidence_Confidence", 0) < outbox.get("Evidence_Confidence_Threshold", 101):
        r.append("CONFIDENCE_BELOW_THRESHOLD")
    if outbox.get("Fact_Verification_Status") not in RULES["fact_verification_status"]["dispatch_allows"]:
        r.append("FACT_STATUS_NOT_ALLOWED")
    if outbox.get("Policy_Status") not in RULES["policy_status"]["dispatch_allows"]:
        r.append("POLICY_STATUS_NOT_PASS")
    if outbox.get("Scene_Validation_Status") != "PASS":
        r.append("SCENE_VALIDATION_NOT_PASS")
    if outbox.get("Pipeline_Target") not in RULES["targets"]:
        r.append("TARGET_INVALID")
    elif not channel_target_ok(outbox.get("Channel_ID"), outbox["Pipeline_Target"]):
        r.append("CHANNEL_TARGET_MISMATCH")
    if outbox.get("Schema_Version") not in supported_schema_versions:
        r.append("SCHEMA_VERSION_UNSUPPORTED")
    sig_ok = outbox.get("Approval_Signature") and outbox.get("Approved_By") and outbox.get("Approved_At") and \
        hmac.compare_digest(outbox["Approval_Signature"], approval_signature(secret, dict(outbox, Payload_Hash=recomputed_hash)))
    if outbox.get("Payload_Hash") != recomputed_hash or not sig_ok:
        r.append("HASH_OR_SIGNATURE_MISMATCH")
    if outbox.get("Renderer_Status") in ("PROCESSING", "SUCCESS"):
        r.append("RENDERER_ROW_LOCKED")
    if outbox.get("Dispatch_Status") == "DISPATCHED":
        r.append("JOB_ALREADY_DISPATCHED")
    return r
