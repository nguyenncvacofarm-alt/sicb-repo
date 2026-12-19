#!/usr/bin/env python3
"""Kiểm tra nhất quán repo SICB và sinh VALIDATION_REPORT.md, UNRESOLVED_REPORT.md.

Chạy từ thư mục gốc repo:  python tools/validate_repo.py
Thoát 1 nếu có FAIL. Công cụ kiểm repo, không phải mã ứng dụng.
Kiểm: link nội bộ, mã OQ-xx, tham chiếu cũ/ghi cứng đã bị bỏ, nhất quán target/channel/enum giữa
contract-rules.yaml, JSON Schema, DDL và Pydantic trong spec, tham chiếu mục của spec, pytest hợp đồng.
"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

import yaml
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "TECHNICAL_SPEC.md"
OQ_FILE = ROOT / "docs" / "OPEN_DECISIONS.md"
RULES = yaml.safe_load((ROOT / "contracts" / "contract-rules.yaml").read_text(encoding="utf-8"))
SKIP_DIRS = {"archive", ".pytest_cache", "__pycache__", ".git"}
TEXT_EXT = {".md", ".yaml", ".yml", ".json", ".sql", ".py", ".txt", ".tsv", ".example"}
GENERATED = {"VALIDATION_REPORT.md", "UNRESOLVED_REPORT.md"}
# Sản phẩm của các phase sau, chưa tồn tại là bình thường
FUTURE = {"IMPLEMENTATION_PLAN.md", "OPEN_QUESTIONS.md", "pyproject.toml", ".env", "VALIDATION_REPORT.md", "UNRESOLVED_REPORT.md"}

results = []   # (id, tiêu đề, trạng thái PASS/WARN/FAIL, chi tiết)


def add(cid, title, status, detail=""):
    results.append((cid, title, status, detail))


SELF = {"validate_repo.py", "ddl_smoke_test.py"}   # công cụ này tự chứa các mẫu chuỗi cần tìm; không quét chính nó


def files():
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS) and p.suffix in TEXT_EXT and p.name not in SELF:
            yield p


def rel(p):
    return p.relative_to(ROOT).as_posix()


def lines(p):
    return p.read_text(encoding="utf-8").split("\n")


# ---------------------------------------------------------------- C1 link nội bộ
def check_links():
    bad = []
    md_link = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
    tick = re.compile(r"`([A-Za-z0-9_.\-/]+\.(?:md|yaml|json|tsv|sql|py|txt))`")
    for p in files():
        if p.suffix != ".md" or p.name in GENERATED:
            continue
        for i, l in enumerate(lines(p), 1):
            for m in md_link.finditer(l):
                t = m.group(1)
                if re.match(r"[a-z]+://", t) or t.startswith("mailto:"):
                    continue
                if not ((p.parent / t).exists() or (ROOT / t).exists()):
                    bad.append(f"{rel(p)}:{i}: link `{t}` không tồn tại")
            for m in tick.finditer(l):
                t = m.group(1)
                if "/" not in t and t not in {"README.md", "AGENTS.md", "CHANGELOG.md", "VERSION"}:
                    continue            # tên file trần hay nằm trong thư mục khác; chỉ kiểm đường dẫn
                if t.split("/")[-1] in FUTURE or "<" in t or "*" in t:
                    continue
                cands = [ROOT / t, p.parent / t]
                if t.startswith(("sicb/", "scripts/")):   # cây mã ứng dụng tương lai (spec mục 2)
                    continue
                if not any(c.exists() for c in cands):
                    bad.append(f"{rel(p)}:{i}: đường dẫn `{t}` không tồn tại")
    return bad


# ---------------------------------------------------------------- C2 OQ
def check_oq():
    txt = OQ_FILE.read_text(encoding="utf-8")
    defined = set(re.findall(r"^\| (OQ-\d{2}) \|", txt, re.M))
    used = {}
    for p in files():
        if p.name in GENERATED or p == OQ_FILE:
            continue
        for i, l in enumerate(lines(p), 1):
            for m in re.findall(r"OQ-\d{2}", l):
                used.setdefault(m, []).append(f"{rel(p)}:{i}")
    undefined = sorted(set(used) - defined)
    unused = sorted(defined - set(used))
    legacy = []
    pat = re.compile(r"OPEN #\d|OPEN_DECISIONS #\d|câu hỏi mở số|OPEN_DECISIONS\.md #\d")
    for p in files():
        if p == OQ_FILE or p.name in GENERATED:
            continue
        for i, l in enumerate(lines(p), 1):
            if pat.search(l) and "không dùng số thứ tự" not in l:
                legacy.append(f"{rel(p)}:{i}")
    return defined, used, undefined, unused, legacy


# ---------------------------------------------------------------- C3 tham chiếu cũ
def check_legacy():
    bad = []
    spec_hist = None
    t = SPEC.read_text(encoding="utf-8")
    spec_hist = t.index("## Phụ lục C")
    for p in files():
        if p.name in GENERATED or p.name in {"CHANGELOG.md", "ARCHITECTURE_DECISIONS.md", "OPEN_DECISIONS.md"}:
            continue
        ls = lines(p)
        for i, l in enumerate(ls, 1):
            if p == SPEC and sum(len(x) + 1 for x in ls[:i - 1]) >= spec_hist and re.match(r".*", l) and \
                    any(h in "\n".join(ls[max(0, i - 80):i]) for h in ()):
                pass
            if p == SPEC:
                off = sum(len(x) + 1 for x in ls[:i - 1])
                in_hist = off >= spec_hist and not (t.index("## Phụ lục D") <= off < t.index("## Phụ lục E")) \
                    and not (off >= t.index("## Phụ lục E") and off < t.index("## Phụ lục F"))
                if in_hist:
                    continue
            if re.search(r"WF2\.5[^.\n]{0,70}(tạo|viết|authors?)\s*scene|(tạo|viết|authors?)\s*scene[^.\n]{0,40}WF2\.5|WF2\.5 authors", l, re.I):
                bad.append(f"{rel(p)}:{i}: còn ghi cứng WF2.5 tạo scene")
            if "DECISIONS_LOG" in l:
                bad.append(f"{rel(p)}:{i}: còn tham chiếu DECISIONS_LOG.md")
            if re.search(r"\b(brief_status_history|render_approvals)\b", l) and not re.search(r"thay|replace|cũ|supersed", l, re.I):
                bad.append(f"{rel(p)}:{i}: còn dùng bảng đã bị thay (brief_status_history/render_approvals)")
    return bad


# ---------------------------------------------------------------- C4 nhất quán contract
def check_contracts():
    problems = []
    spec = SPEC.read_text(encoding="utf-8")
    targets = set(RULES["targets"])
    # JSON Schema hợp lệ
    for f in sorted((ROOT / "contracts" / "json-schema").glob("*.json")):
        try:
            Draft202012Validator.check_schema(json.loads(f.read_text(encoding="utf-8")))
        except Exception as e:  # noqa: BLE001
            problems.append(f"schema không hợp lệ: {f.name}: {str(e)[:80]}")
    for f in sorted((ROOT / "contracts").glob("*.schema.json")):
        try:
            Draft202012Validator.check_schema(json.loads(f.read_text(encoding="utf-8")))
        except Exception as e:  # noqa: BLE001
            problems.append(f"schema không hợp lệ: {f.name}: {str(e)[:80]}")
    # enum target ở schema
    for n, key in (("outbox", "Pipeline_Target"), ("scene", "Pipeline_Target"), ("event", "Pipeline_Target"), ("dispatch-check-response", "Pipeline_Target")):
        s = json.loads((ROOT / "contracts" / "json-schema" / f"sicb-{n}-v1.1.schema.json").read_text(encoding="utf-8"))
        if set(s["properties"][key]["enum"]) != targets:
            problems.append(f"enum {key} ở schema {n} lệch contract-rules")
    # DDL
    m = re.search(r"CHECK \(pipeline_target IN \(([^)]*)\)\)", spec)
    ddl = set(re.findall(r"'(\w+)'", m.group(1))) if m else set()
    if ddl != targets:
        problems.append(f"DDL render_jobs.pipeline_target {sorted(ddl)} lệch {sorted(targets)}")
    # Pydantic
    m = re.search(r"PipelineTarget = Literal\[([^\]]*)\]", spec)
    py = set(re.findall(r"'(\w+)'", m.group(1))) if m else set()
    if py != targets:
        problems.append(f"Pydantic PipelineTarget {sorted(py)} lệch {sorted(targets)}")
    m = re.search(r"TARGETS = \{(.*?)\n\}\n", spec, re.S)
    keys = set(re.findall(r"^    '(\w+)': \{", m.group(1), re.M)) if m else set()
    if keys != targets:
        problems.append(f"Pydantic TARGETS keys {sorted(keys)} lệch {sorted(targets)}")
    m = re.search(r"CHANNEL_TARGETS = (\{[^}]*\})", spec)
    if not m or eval(m.group(1)) != RULES["channel_targets"]:  # noqa: S307 (chuỗi dict literal từ chính spec của repo)
        problems.append("Pydantic CHANNEL_TARGETS lệch contract-rules.channel_targets")
    # mã lý do dispatch
    codes = set(RULES["dispatch_reason_codes"])
    used = set(re.findall(r"why\.append\('([A-Z_]+)'\)", spec))
    if not used <= codes:
        problems.append(f"mã lý do trong spec không có trong rules: {sorted(used - codes)}")
    # config kênh
    for f in sorted((ROOT / "config" / "channels").glob("*.yaml")):
        c = yaml.safe_load(f.read_text(encoding="utf-8"))
        if RULES["channel_targets"].get(c["channel_id"]) != c["pipeline_target"]:
            problems.append(f"{f.name}: pipeline_target không khớp channel_targets")
    # ví dụ có đủ cho mọi target
    seen = set()
    for f in (ROOT / "contracts" / "examples").glob("*_job.valid.json"):
        seen.add(json.loads(f.read_text(encoding="utf-8"))["outbox"]["Pipeline_Target"])
    if seen != targets:
        problems.append(f"thiếu ví dụ job cho target {sorted(targets - seen)}")
    # roles.sql append-only
    roles = (ROOT / "ops" / "sql" / "roles.sql").read_text(encoding="utf-8")
    for tbl in ("approval_audit_log", "dispatch_checks", "render_events"):
        if f"'{tbl}'" not in roles:
            problems.append(f"roles.sql thiếu bảng append-only {tbl}")
    return problems


# ---------------------------------------------------------------- C5 tham chiếu mục của spec
def check_section_refs():
    spec = SPEC.read_text(encoding="utf-8")
    heads = set(re.findall(r"^#{2,4} (\d+(?:\.\d+)*)\.? ", spec, re.M))
    cut = spec.index("## Phụ lục C")
    bad = []
    for m in re.finditer(r"mục (\d+(?:\.\d+)*)(?![\d.]*\d* của)", spec[:cut]):
        ref = m.group(1).rstrip(".")
        if ref not in heads:
            ln = spec[:m.start()].count("\n") + 1
            bad.append(f"TECHNICAL_SPEC.md:{ln}: mục {ref} không có tiêu đề tương ứng")
    for p in (ROOT / "docs" / "ARCHITECTURE_DECISIONS.md",):
        for i, l in enumerate(lines(p), 1):
            for m in re.finditer(r"TECHNICAL_SPEC\.md` mục (\d+(?:\.\d+)*)", l):
                if m.group(1) not in heads:
                    bad.append(f"{rel(p)}:{i}: mục {m.group(1)} không tồn tại")
    return bad


def run_pytest():
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/contracts", "-q"], cwd=ROOT, capture_output=True, text=True)
    last = [x for x in r.stdout.strip().split("\n") if x][-1] if r.stdout.strip() else r.stderr[-200:]
    return r.returncode == 0, last


def main():
    bad = check_links()
    add("C1", "Link và đường dẫn nội bộ tồn tại", "FAIL" if bad else "PASS", "\n".join(f"- {b}" for b in bad[:40]) or "không có đường dẫn gãy")
    defined, used, undefined, unused, legacy = check_oq()
    add("C2a", "Mọi OQ-xx được nhắc đều được định nghĩa", "FAIL" if undefined else "PASS", ", ".join(undefined) or f"{len(defined)} OQ được định nghĩa; {len(used)} OQ được nhắc ở nơi khác")
    add("C2b", "Không còn tham chiếu câu hỏi mở theo số thứ tự cũ", "FAIL" if legacy else "PASS", "\n".join(f"- {x}" for x in legacy) or "không còn `OPEN #n`, `câu hỏi mở số n`")
    add("C2c", "OQ được định nghĩa nhưng chưa được tài liệu/config nào trỏ tới", "WARN" if unused else "PASS", ", ".join(unused) or "mọi OQ đều có ít nhất một chỗ trỏ tới")
    bad = check_legacy()
    add("C3", "Không còn ghi cứng \"WF2.5 tạo scene\", `DECISIONS_LOG`, bảng audit cũ ngoài phần lịch sử", "FAIL" if bad else "PASS", "\n".join(f"- {b}" for b in bad[:40]) or "sạch (archive, CHANGELOG, ADR, phụ lục lịch sử được loại trừ)")
    bad = check_contracts()
    add("C4", "Target/channel/enum/mã lý do nhất quán: rules ↔ schema ↔ DDL ↔ Pydantic ↔ config ↔ ví dụ", "FAIL" if bad else "PASS", "\n".join(f"- {b}" for b in bad) or f"{len(RULES['targets'])} target, {len(RULES['channel_targets'])} channel, {len(RULES['dispatch_reason_codes'])} mã lý do")
    bad = check_section_refs()
    add("C5", "Tham chiếu \"mục N.M\" trong spec trỏ tới tiêu đề có thật", "WARN" if bad else "PASS", "\n".join(f"- {b}" for b in bad[:30]) or "mọi tham chiếu hợp lệ")
    ok, last = run_pytest()
    add("C6", "pytest tests/contracts", "PASS" if ok else "FAIL", last)
    pg = RULES["policy_guard_sync"]
    status, detail = pg["status"], f"policy_guard_sync.status = {pg['status']} (last_verified_at = {pg['last_verified_at']}). {pg['note']}"
    if status == "IN_SYNC":   # tự kiểm: rules hiện tại còn khớp snapshot đã xác minh không?
        sys.path.insert(0, str(ROOT / "tools"))
        from check_policy_guard_drift import compare
        snap = json.loads((ROOT / pg["last_verified_snapshot"]).read_text(encoding="utf-8"))
        drift, _ = compare(RULES, snap)
        if drift:
            status, detail = "DRIFT", detail + "\n" + "\n".join(f"- {d}" for d in drift)
        else:
            detail += f"\nrules khớp snapshot {pg['last_verified_snapshot']} ({snap['source_ref']}). Chỉ là khớp với snapshot đã lưu; cần xuất lại snapshot khi policy-guard đổi."
    add("C7", "Đồng bộ với flowbridge-policy-guard", "PASS" if status == "IN_SYNC" else ("FAIL" if status == "DRIFT" else "WARN"), detail)

    today = datetime.date.today().isoformat()
    nfail = sum(1 for r in results if r[2] == "FAIL")
    nwarn = sum(1 for r in results if r[2] == "WARN")
    out = [f"# VALIDATION_REPORT", "", f"Sinh bởi `tools/validate_repo.py` · repo `{(ROOT / 'VERSION').read_text().strip()}` · {today}", "",
           f"**Kết quả: {'KHÔNG ĐẠT' if nfail else 'ĐẠT'}** — {len(results) - nfail - nwarn} PASS, {nwarn} WARN, {nfail} FAIL.", "",
           "| Mã | Kiểm tra | Kết quả |", "|---|---|---|"]
    out += [f"| {c} | {t} | {s} |" for c, t, s, _ in results]
    out += ["", "## Chi tiết", ""]
    for c, t, s, d in results:
        out += [f"### {c} — {t}: {s}", "", d, ""]
    out += ["## Phạm vi và giới hạn", "",
            "Báo cáo này chỉ kiểm nhất quán nội bộ của repo (tài liệu, contract, config, ví dụ). Nó **không** chứng minh rằng:",
            "- DDL chạy được trên Neon thật (có thể thử cục bộ bằng `tools/ddl_smoke_test.py`, không thay cho Neon staging);",
            "- `ops/sql/roles.sql` chạy đúng; renderer/Sheets thật khớp contract;",
            "- policy-guard hiện tại vẫn khớp (C7 chỉ so với snapshot đã lưu; xuất lại snapshot để kiểm bản mới).", ""]
    (ROOT / "VALIDATION_REPORT.md").write_text("\n".join(out), encoding="utf-8")

    # ---------------- UNRESOLVED_REPORT
    oq, resolved = [], []
    for l in OQ_FILE.read_text(encoding="utf-8").split("\n"):
        m = re.match(r"^\| (OQ-\d{2}) \| (.*) \| ([^|]+) \| ([^|]+) \| ([^|]*) \|$", l)
        if m:
            (resolved if m.group(4).strip() == "RESOLVED" else oq).append(m.groups())
    spec = SPEC.read_text(encoding="utf-8")
    assume = spec.count("[GIẢ ĐỊNH]")
    unverified = spec.count("CHƯA ĐỐI CHIẾU") + spec.count("chưa đối chiếu")
    todo = []
    for f in sorted((ROOT / "config").rglob("*.yaml")):
        for i, l in enumerate(lines(f), 1):
            if "TODO" in l or re.search(r":\s*\[\]\s*#", l) or "enabled: false" in l:
                todo.append(f"`{rel(f)}:{i}` {l.strip()[:110]}")
    byphase = {}
    for r in oq:
        byphase.setdefault(r[2].strip(), []).append(r[0])
    out = ["# UNRESOLVED_REPORT", "", f"Sinh bởi `tools/validate_repo.py` · {today}. Nguồn: `docs/OPEN_DECISIONS.md` và các dấu hiệu chưa chốt trong repo.", "",
           f"## 1. Câu hỏi mở ({len(oq)})", "", "Tóm tắt theo mức chặn: " + "; ".join(f"**{k}**: {', '.join(v)}" for k, v in sorted(byphase.items())), "",
           "| ID | Câu hỏi | Chặn | Trạng thái |", "|---|---|---|---|"]
    out += [f"| {a} | {b} | {c.strip()} | {d.strip()} |" for a, b, c, d, _ in oq]
    if resolved:
        out += ["", f"Đã đóng ({len(resolved)}): " + "; ".join(f"{a} ({b.split('.')[0][:110]}…)" for a, b, _, _, _ in resolved)]
    out += ["", "## 2. Chưa kiểm chứng / giả định", "",
            f"- `policy_guard_sync.status = {pg['status']}` (xác minh {pg['last_verified_at']}, snapshot `{pg['last_verified_snapshot']}`): chỉ chứng minh rules khớp snapshot tại thời điểm đó; policy-guard có thể đã đổi từ đó.",
            f"- Spec có {assume} chỗ đánh dấu **[GIẢ ĐỊNH]** (ngưỡng, trọng số, N_target, half-life…) và {unverified} chỗ ghi \"chưa đối chiếu\"; phải qua eval/backtest hoặc audit trước khi dùng cho quyết định tự động (OQ-11).",
            "- DDL (Phụ lục D) đã được thử trên một Postgres cục bộ tạm (không phải Neon): tạo được, chạy lại không lỗi, ràng buộc `approval_audit_log` chặn đúng. **Chưa chạy trên Neon staging** (OQ-01); index `pg_trgm` chưa thử được.",
            "- `ops/sql/roles.sql` chưa chạy ở đâu cả.",
            "- Bộ test hợp đồng chỉ kiểm schema, header, quy tắc và logic tham chiếu; chưa có test tích hợp với Sheets, n8n hay Neon.",
            "- Quy tắc trạng thái renderer đơn điệu, cách `FAILED` rời trạng thái cuối, là **[GIẢ ĐỊNH]** cho tới khi audit renderer (OQ-10).",
            "", "## 3. Cấu hình còn trống hoặc đang tắt", ""]
    out += [f"- {x}" for x in todo] or ["- không có"]
    out += ["", "## 4. Việc ngoài repo này", "",
            "- Tạo repo SICB riêng (private) trên GitHub và tải nội dung lên (quyết định 9 của bàn giao). Phiên chat claude.ai không có quyền ghi GitHub.",
            "- Hoàn tất đặc tả Radar Scene Authoring và sinh workflow staging (OQ-21); xác nhận Gatekeeper v1.9.1 đã được dán vào n8n và đưa lên `flowbridge-skills` hay chưa (chưa biết).",
            "- Phase 0 audit (khi giao cho coding agent): workflow sáng tạo, Knowledge_DB, hai workflow render, file nguồn policy-guard cho `vua_nam`.", ""]
    (ROOT / "UNRESOLVED_REPORT.md").write_text("\n".join(out), encoding="utf-8")
    for c, t, s, d in results:
        print(f"{s:5} {c:4} {t}")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
