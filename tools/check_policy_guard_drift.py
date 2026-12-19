#!/usr/bin/env python3
"""So contracts/contract-rules.yaml với một snapshot xuất từ flowbridge-policy-guard (nguồn chuẩn, quyết định 9).

Dùng:  python tools/check_policy_guard_drift.py path/to/snapshot.json
Thoát 0 nếu khớp, 1 nếu lệch. Không sửa file nào. Công cụ kiểm tra repo, không phải mã ứng dụng.
Định dạng snapshot: contracts/policy-guard-snapshot.schema.json. Tạo snapshot: tools/export_policy_guard_snapshot.py.
"""
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]


def compare(rules, snapshot):
    """Trả về danh sách lệch (rỗng = khớp). Role so sánh không phân biệt hoa/thường."""
    drift = []
    scope = rules["policy_guard_sync"]["channels_in_scope"]
    fields = rules["policy_guard_sync"]["compared_fields"]
    for ch in scope:
        target = rules["channel_targets"][ch]
        mine = rules["targets"][target]
        theirs = snapshot["channels"].get(ch)
        if theirs is None:
            drift.append(f"{ch}: không có trong snapshot policy-guard")
            continue
        for f in fields:
            a, b = mine.get(f), theirs.get(f)
            if f == "role_order":
                a = [str(x).lower() for x in a] if a else a
                b = [str(x).lower() for x in b] if b else b
            if f == "voiceover_words":
                a = {str(k): list(v) for k, v in a.items()} if a else a
                b = {str(k): list(v) for k, v in b.items()} if b else b
            if b is None and a is not None:
                drift.append(f"{ch}.{f}: policy-guard không khai báo, SICB đang ghi {a}")
            elif a != b:
                drift.append(f"{ch}.{f}: SICB={a} policy-guard={b}")
    extra = set(snapshot["channels"]) - set(scope)
    return drift, sorted(extra)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    rules = yaml.safe_load((ROOT / "contracts/contract-rules.yaml").read_text(encoding="utf-8"))
    snap = json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8"))
    drift, extra = compare(rules, snap)
    for d in drift:
        print("DRIFT", d)
    for e in extra:
        print("INFO kênh có trong policy-guard nhưng ngoài phạm vi đồng bộ:", e)
    print("IN_SYNC" if not drift else "DRIFT")
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
