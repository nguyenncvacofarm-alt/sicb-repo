"""Chạy thật các khối Python của TECHNICAL_SPEC Phụ lục E (E.1 brief, E.2 render) để spec không trôi khỏi contract.
Khối mã trong spec là đặc tả; test này chỉ nạp và kiểm hành vi, không phải mã ứng dụng."""
import json, pathlib, re
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC = (ROOT / "docs" / "TECHNICAL_SPEC.md").read_text(encoding="utf-8")
C = ROOT / "contracts" / "examples"


def spec_ns():
    a, b = SPEC.index("## Phụ lục E"), SPEC.index("## Phụ lục F")
    ns = {}
    for blk in re.findall(r"```python\n(.*?)```", SPEC[a:b], re.S):
        exec(compile(blk, "TECHNICAL_SPEC.md[E]", "exec"), ns)
    return ns


@pytest.fixture(scope="module")
def ns():
    return spec_ns()


def ex(n):
    return json.loads((C / n).read_text(encoding="utf-8"))


def test_scene_batch_vua_nam_valid(ns):
    ns["SceneBatch"].model_validate(ex("scene_batch.vua_nam.valid.json"))


def test_scene_batch_rejects_wrong_shape(ns):
    d = ex("scene_batch.vua_nam.valid.json")
    d["scenes"].pop()
    with pytest.raises(Exception): ns["SceneBatch"].model_validate(d)
    d = ex("scene_batch.vua_nam.valid.json"); d["scenes"][0]["duration_sec"] = 5
    with pytest.raises(Exception): ns["SceneBatch"].model_validate(d)
    d = ex("scene_batch.vua_nam.valid.json"); d["pipeline_target"] = "radar"
    with pytest.raises(Exception): ns["SceneBatch"].model_validate(d)


def test_targets_match_rules(ns):
    import yaml
    rules = yaml.safe_load((ROOT / "contracts" / "contract-rules.yaml").read_text(encoding="utf-8"))
    for name, t in rules["targets"].items():
        assert ns["TARGETS"][name]["count"] == t["scene_count"], name
        if t.get("durations_sec"): assert ns["TARGETS"][name]["durations"] == t["durations_sec"], name
        if t.get("role_order"): assert ns["TARGETS"][name]["roles"] == t["role_order"], name
    assert ns["CHANNEL_TARGETS"] == rules["channel_targets"]


def test_dispatch_check_returns_reason_codes(ns):
    import yaml, hmac
    rules = yaml.safe_load((ROOT / "contracts" / "contract-rules.yaml").read_text(encoding="utf-8"))
    job = {"sicb_job_id": "J", "video_id": "V", "payload_hash": "h", "approved_by": "u", "approved_at": "t",
           "human_approval": "APPROVED", "evidence_confidence": 80, "fact_verification_status": "VERIFIED",
           "policy_status": "PASS", "scene_validation_status": "PASS", "pipeline_target": "vua_nam",
           "channel_id": "vua_nam", "dispatch_status": "READY"}
    job["approval_signature"] = ns["approval_signature"]("k", job)
    assert ns["dispatch_check"](job, 70, "k", None) == (True, [])
    ok, why = ns["dispatch_check"](dict(job, channel_id="reviewhub", policy_status="BLOCKED"), 70, "k", "PROCESSING")
    assert not ok and set(why) == {"CHANNEL_TARGET_MISMATCH", "POLICY_STATUS_NOT_PASS", "RENDERER_ROW_LOCKED"}
    assert set(why) <= set(rules["dispatch_reason_codes"])


def test_brief_model_requires_pipeline_target(ns):
    names = [n for n, v in ns.items() if isinstance(v, type) and n.lower().startswith("productioncontract")]
    assert names and "pipeline_target" in ns[names[0]].model_fields
