"""Kiểm tra hợp đồng v1.1.1: header TSV <-> JSON Schema <-> contract-rules.yaml <-> ví dụ <-> cấu hình kênh.
Harness kiểm thử; logic tham chiếu nằm ở contracts/reference (không phải mã ứng dụng)."""
import copy, json, pathlib, sys
import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = ROOT / "contracts"
sys.path.insert(0, str(C / "reference"))
sys.path.insert(0, str(ROOT / "tools"))
import contract_reference as ref  # noqa: E402
from check_policy_guard_drift import compare  # noqa: E402

RULES = ref.RULES
errors = ref.errors


def header(tab):
    return (C / "sheets" / f"{tab}.tsv").read_text(encoding="utf-8").rstrip("\n").split("\t")


def load(name):
    return json.loads((C / "examples" / name).read_text(encoding="utf-8"))


def mutate(f, fn):
    d = copy.deepcopy(load(f)); fn(d); return d


JOBS = ["review_hub_job.valid.json", "vua_nam_job.valid.json", "radar_job.valid.json"]


# ---- header <-> schema <-> ownership ----
@pytest.mark.parametrize("tab,name", [("SICB_OUTBOX", "outbox"), ("SICB_SCENES", "scene"), ("SICB_EVENTS", "event"),
                                      ("SICB_REVIEW_BRIEFS", "review-brief-row"), ("SICB_REVIEW_CLAIMS", "review-claim-row")])
def test_header_matches_schema(tab, name):
    props = set(ref.schema(name)["properties"])
    assert set(header(tab)) == props and len(header(tab)) == len(set(header(tab)))


def test_column_ownership_covers_outbox_exactly():
    own = RULES["column_ownership"]["SICB_OUTBOX"]
    cols = [c for k in ("sicb", "human", "adapter", "renderer_callback") for c in own[k]]
    assert sorted(cols) == sorted(header("SICB_OUTBOX"))


@pytest.mark.parametrize("tab", ["SICB_REVIEW_BRIEFS", "SICB_REVIEW_CLAIMS"])
def test_review_tabs_ownership(tab):
    own = RULES["column_ownership"][tab]
    assert sorted(own["sicb"] + own["human"]) == sorted(header(tab))


# ---- target / channel ----
def test_targets_consistent_everywhere():
    targets = set(RULES["targets"])
    assert targets == {"review_hub", "vua_nam", "radar"}
    for n in ("outbox", "scene", "event", "scene-batch", "dispatch-check-response"):
        s = ref.schema(n)
        enum = s["properties"]["Pipeline_Target" if n != "scene-batch" else "pipeline_target"]["enum"]
        assert set(enum) == targets, n
    assert set(RULES["channel_targets"].values()) == targets


@pytest.mark.parametrize("target", ["review_hub", "vua_nam"])
def test_fixed_duration_targets_sum(target):
    t = RULES["targets"][target]
    assert sum(t["durations_sec"]) == t["total_duration_sec"] and len(t["durations_sec"]) == t["scene_count"]


def test_vua_nam_contract_values():
    t = RULES["targets"]["vua_nam"]
    assert t["scene_count"] == 4 and t["durations_sec"] == [6, 8, 8, 6] and t["total_duration_sec"] == 28
    assert t["role_order"] == ["hook", "mechanism", "evidence", "takeaway"]
    assert RULES["policy_guard_sync"]["status"] == "IN_SYNC"


@pytest.mark.parametrize("f", sorted((ROOT / "config" / "channels").glob("*.yaml")), ids=lambda p: p.stem)
def test_channel_config_target_matches_rules(f):
    cfg = yaml.safe_load(f.read_text(encoding="utf-8"))
    assert RULES["channel_targets"][cfg["channel_id"]] == cfg["pipeline_target"]


def test_every_channel_has_config_and_example():
    cfgs = {p.stem for p in (ROOT / "config" / "channels").glob("*.yaml")}
    assert set(RULES["channel_targets"]) == cfgs
    assert {load(j)["outbox"]["Channel_ID"] for j in JOBS} == set(RULES["channel_targets"])


# ---- ví dụ hợp lệ ----
@pytest.mark.parametrize("f", JOBS)
def test_valid_examples(f):
    d = load(f)
    assert errors("outbox", d["outbox"]) == []
    ids = {c for s in d["scenes"] for c in filter(None, s.get("Claim_IDs", "").split("|"))}
    assert ref.validate_scenes(d["outbox"], d["scenes"], ids) == []


@pytest.mark.parametrize("f,name", [("editorial_brief.valid.json", "editorial-brief"), ("scene_batch.vua_nam.valid.json", "scene-batch"),
                                     ("review_brief_row.valid.json", "review-brief-row"), ("review_claim_row.valid.json", "review-claim-row"),
                                     ("dispatch_check.allowed.json", "dispatch-check-response"), ("dispatch_check.denied.json", "dispatch-check-response")])
def test_new_schema_examples_valid(f, name):
    assert errors(name, load(f)) == []


def test_brief_target_matches_channel():
    b = load("editorial_brief.valid.json")
    assert RULES["channel_targets"][b["channel_id"]] == b["production_contract"]["pipeline_target"]
    assert b["production_contract"]["target_duration_sec"] == RULES["targets"][b["production_contract"]["pipeline_target"]]["total_duration_sec"]
    assert errors("editorial-brief", mutate("editorial_brief.valid.json", lambda d: d["production_contract"].pop("pipeline_target"))) != []


# ---- từ chối scene sai ----
def test_rejects_wrong_scene_count():
    for f, claim in (("review_hub_job.valid.json", "CLM_001"), ("vua_nam_job.valid.json", "CLM_001")):
        d = mutate(f, lambda d: d["scenes"].pop())
        assert "scene_count" in ref.validate_scenes(d["outbox"], d["scenes"], {claim})


def test_rejects_wrong_durations_and_roles():
    d = mutate("review_hub_job.valid.json", lambda d: d["scenes"][0].update(Duration_Sec=5))
    assert "durations" in ref.validate_scenes(d["outbox"], d["scenes"], {"CLM_001"})
    v = mutate("vua_nam_job.valid.json", lambda d: d["scenes"][1].update(Duration_Sec=6))
    assert "durations" in ref.validate_scenes(v["outbox"], v["scenes"], {"CLM_001"})
    v = mutate("vua_nam_job.valid.json", lambda d: (d["scenes"][1].update(Scene_Role="evidence"), d["scenes"][2].update(Scene_Role="mechanism")))
    assert "roles" in ref.validate_scenes(v["outbox"], v["scenes"], {"CLM_001"})
    r = mutate("radar_job.valid.json", lambda d: d["scenes"][1].update(Scene_Role="data"))
    assert "roles" in ref.validate_scenes(r["outbox"], r["scenes"], {"CLM_010"})


def test_rejects_channel_target_mismatch():
    d = mutate("vua_nam_job.valid.json", lambda d: d["outbox"].update(Channel_ID="reviewhub"))
    assert "channel_target_mismatch" in ref.validate_scenes(d["outbox"], d["scenes"], {"CLM_001"})
    d = mutate("review_hub_job.valid.json", lambda d: d["outbox"].update(Channel_ID="vua_nam"))  # lỗi cũ của v1.1.0
    assert "channel_target_mismatch" in ref.validate_scenes(d["outbox"], d["scenes"], {"CLM_001"})


def test_rejects_unknown_claim_ref_and_stat_without_claim():
    d = mutate("review_hub_job.valid.json", lambda d: d["scenes"][0].update(Claim_IDs="CLM_999"))
    assert any(e.startswith("claim_not_in_brief") for e in ref.validate_scenes(d["outbox"], d["scenes"], {"CLM_001"}))
    r = mutate("radar_job.valid.json", lambda d: d["scenes"][2].pop("Claim_IDs"))
    assert errors("scene", r["scenes"][2])


def test_asset_type_requires_matching_prompt():
    d = mutate("review_hub_job.valid.json", lambda d: d["scenes"][0].update(Video_Prompt=""))
    assert errors("scene", d["scenes"][0])
    d = mutate("radar_job.valid.json", lambda d: d["scenes"][2].update(Image_Prompt_1=""))
    assert errors("scene", d["scenes"][2])


def test_scene_batch_enforces_count_per_target():
    d = mutate("scene_batch.vua_nam.valid.json", lambda d: d["scenes"].pop())
    assert errors("scene-batch", d)
    d = mutate("scene_batch.vua_nam.valid.json", lambda d: d.update(pipeline_target="radar"))
    assert errors("scene-batch", d)
    d = mutate("scene_batch.vua_nam.valid.json", lambda d: d["scenes"][0].update(stat_value="12%", claim_ids=[]))
    assert errors("scene-batch", d)


# ---- cổng và trạng thái ----
@pytest.mark.parametrize("patch", [
    {"Fact_Verification_Status": "HUMAN_REVIEW"}, {"Fact_Verification_Status": "PENDING"},
    {"Policy_Status": "HUMAN_REVIEW"}, {"Scene_Validation_Status": "FAILED"},
    {"Human_Approval": "PENDING_APPROVAL"}])
def test_ready_requires_all_gates(patch):
    d = mutate("review_hub_job.valid.json", lambda d: d["outbox"].update(patch))
    assert errors("outbox", d["outbox"])


def test_approved_requires_identity_and_signature():
    for k in ("Approved_By", "Approved_At", "Approval_Signature"):
        d = mutate("review_hub_job.valid.json", lambda d: d["outbox"].pop(k))
        assert errors("outbox", d["outbox"]), k


def test_not_required_can_dispatch_but_limited_cannot():
    ok = mutate("review_hub_job.valid.json", lambda d: d["outbox"].update(Fact_Verification_Status="NOT_REQUIRED"))
    assert errors("outbox", ok["outbox"]) == []
    claims = lambda st, typ="scientific_health", risk="high": [{"claim_type": typ, "risk_level": risk, "fact_status": st}]
    f = ref.fact_verification_status
    assert f(claims("limited")) == "HUMAN_REVIEW" and f(claims("supported")) == "VERIFIED"
    assert f(claims("unverified")) == "PENDING" and f(claims("conflicting")) == "FAILED"
    assert f(claims("unverified", "opinion", "low")) == "NOT_REQUIRED" and f([]) == "NOT_REQUIRED"


def test_policy_worst_of():
    m = ref.merge_policy
    assert m(["passed", "review_required"]) == "HUMAN_REVIEW" and m(["passed", "blocked", "review_required"]) == "BLOCKED"
    assert m(["passed", "not_evaluated"]) == "PENDING" and m(["passed"]) == "PASS"


def test_hash_signature_and_event_id_deterministic_and_tamper_evident():
    d = load("review_hub_job.valid.json")
    h = ref.payload_hash(d["outbox"], d["scenes"])
    assert h == ref.payload_hash(d["outbox"], list(reversed(d["scenes"])))
    d["scenes"][0]["Voiceover"] += " (sửa)"
    assert h != ref.payload_hash(d["outbox"], d["scenes"])
    ob = dict(load("review_hub_job.valid.json")["outbox"], Payload_Hash=h)
    s1 = ref.approval_signature("k", ob)
    assert s1 == ref.approval_signature("k", ob) and s1 != ref.approval_signature("k2", ob)
    assert s1 != ref.approval_signature("k", dict(ob, Approved_By="someone_else"))
    e = {"SICB_Job_ID": "J", "Event_Type": "RENDER_PROGRESS", "Event_Source": "renderer", "Retry_Count": 0, "Renderer_Status": "PROCESSING", "Done_Count": 2}
    assert ref.event_id(e) == ref.event_id(dict(e)) and ref.event_id(e) != ref.event_id(dict(e, Done_Count=3))
    ev = dict(e, Video_ID="V", Pipeline_Target="vua_nam", Event_At="2026-12-13T00:00:00Z", Event_ID=ref.event_id(e))
    assert errors("event", ev) == []


# ---- dispatch reason codes ----
def _signed(f="vua_nam_job.valid.json", secret="k"):
    d = load(f); ob = dict(d["outbox"], Payload_Hash=ref.payload_hash(d["outbox"], d["scenes"]))
    ob["Approval_Signature"] = ref.approval_signature(secret, ob)
    return ob, ob["Payload_Hash"]


def test_dispatch_reasons_clean_job_allowed():
    ob, h = _signed()
    assert ref.dispatch_reasons(ob, h, "k") == []


@pytest.mark.parametrize("patch,code", [
    ({"Human_Approval": "PENDING_APPROVAL"}, "APPROVAL_MISSING_OR_NOT_APPROVED"),
    ({"Evidence_Confidence": 10}, "CONFIDENCE_BELOW_THRESHOLD"),
    ({"Fact_Verification_Status": "HUMAN_REVIEW"}, "FACT_STATUS_NOT_ALLOWED"),
    ({"Policy_Status": "BLOCKED"}, "POLICY_STATUS_NOT_PASS"),
    ({"Scene_Validation_Status": "FAILED"}, "SCENE_VALIDATION_NOT_PASS"),
    ({"Pipeline_Target": "tiktok"}, "TARGET_INVALID"),
    ({"Channel_ID": "reviewhub"}, "CHANNEL_TARGET_MISMATCH"),
    ({"Schema_Version": "0.9"}, "SCHEMA_VERSION_UNSUPPORTED"),
    ({"Approved_By": "someone_else"}, "HASH_OR_SIGNATURE_MISMATCH"),
    ({"Renderer_Status": "PROCESSING"}, "RENDERER_ROW_LOCKED"),
    ({"Dispatch_Status": "DISPATCHED"}, "JOB_ALREADY_DISPATCHED")])
def test_dispatch_reasons_each_gate(patch, code):
    ob, h = _signed()
    assert code in ref.dispatch_reasons(dict(ob, **patch), h, "k")
    assert code in RULES["dispatch_reason_codes"]


def test_all_reason_codes_are_exercised():
    assert len(RULES["dispatch_reason_codes"]) == 12  # 11 ở bảng trên + JOB_OR_VIDEO_NOT_UNIQUE (cần Neon, kiểm ở Phase 1)


# ---- review row ----
def test_review_claim_evidence_rules():
    d = mutate("review_claim_row.valid.json", lambda d: d.update(Relevance_1="partial"))
    assert errors("review-claim-row", d)                     # supported cần direct
    d = mutate("review_claim_row.valid.json", lambda d: d.update(Relevance_1="partial", Proposed_Fact_Status="limited"))
    assert errors("review-claim-row", d) == []
    d = mutate("review_claim_row.valid.json", lambda d: (d.update(Proposed_Fact_Status="rejected"), d.pop("Reviewer_Note")))
    assert errors("review-claim-row", d)                     # rejected cần reason
    d = mutate("review_brief_row.valid.json", lambda d: d.update(Reviewer_Action="APPROVE_RENDER"))
    assert errors("review-brief-row", d)


def test_dispatch_response_shape():
    assert errors("dispatch-check-response", mutate("dispatch_check.allowed.json", lambda d: d.update(reason_codes=["TARGET_INVALID"])))
    assert errors("dispatch-check-response", mutate("dispatch_check.denied.json", lambda d: d.update(reason_codes=[])))
    assert errors("dispatch-check-response", mutate("dispatch_check.denied.json", lambda d: d.update(reason_codes=["MADE_UP"])))


# ---- đồng bộ policy-guard ----
def stored_snapshot():
    p = ROOT / RULES["policy_guard_sync"]["last_verified_snapshot"]
    return json.loads(p.read_text(encoding="utf-8"))


def test_policy_guard_snapshot_matches_rules():
    snap = stored_snapshot()
    assert errors_snapshot(snap) == []
    assert compare(RULES, snap)[0] == []
    assert set(RULES["policy_guard_sync"]["channels_in_scope"]) == set(RULES["channel_targets"])


def errors_snapshot(snap):
    from jsonschema import Draft202012Validator
    s = json.loads((C / "policy-guard-snapshot.schema.json").read_text(encoding="utf-8"))
    return list(Draft202012Validator(s).iter_errors(snap))


def test_policy_guard_drift_detection():
    snap = stored_snapshot()
    up = copy.deepcopy(snap); up["channels"]["vua_nam"]["role_order"] = [r.upper() for r in up["channels"]["vua_nam"]["role_order"]]
    assert compare(RULES, up)[0] == []                        # role HOA/thường không gây lệch
    bad = copy.deepcopy(snap); bad["channels"]["reviewhub"]["voiceover_words"]["6"] = [10, 12]
    assert any("voiceover_words" in x for x in compare(RULES, bad)[0])
    bad = copy.deepcopy(snap); bad["channels"]["vua_nam"]["durations_sec"] = [4, 6, 6, 4]
    assert any("durations_sec" in x for x in compare(RULES, bad)[0])
    bad = copy.deepcopy(snap); bad["channels"].pop("vua_nam")
    assert any("vua_nam" in x for x in compare(RULES, bad)[0])
