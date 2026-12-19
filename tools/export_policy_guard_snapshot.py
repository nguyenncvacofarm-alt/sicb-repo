#!/usr/bin/env python3
"""Xuất snapshot cấu trúc kênh từ một bản checkout của flowbridge-skills (nguồn chuẩn: flowbridge-policy-guard).

Dùng:  python tools/export_policy_guard_snapshot.py PATH/TO/flowbridge-skills [-o contracts/policy-guard-snapshots/<tên>.json]
Đọc scripts/gatekeeper.js (CHANNEL_PROFILES) và scripts/gatekeeper_radar.js (PLAN); số chữ mỗi cảnh tính đúng công thức của
gatekeeper (rate, leadTail, band, maxTolerance). Không sửa gì trong flowbridge-skills. Công cụ kiểm repo, không phải mã ứng dụng.
Nếu gatekeeper đổi cú pháp khiến regex không khớp, công cụ báo lỗi chứ không đoán.
"""
import argparse
import datetime
import json
import math
import pathlib
import re
import subprocess
import sys

# kênh SICB -> hồ sơ trong policy-guard
CHANNEL_MAP = {"vua_nam": "vua_nam", "reviewhub": "reviewhub", "radar": "radar"}


def num(s):
    return float(s) if "." in s else int(s)


def parse_profiles(js):
    m = re.search(r"const CHANNEL_PROFILES = \{(.*?)\n\};", js, re.S)
    if not m:
        raise SystemExit("Không tìm thấy CHANNEL_PROFILES trong gatekeeper.js")
    out = {}
    for pm in re.finditer(r"\n  (\w+): \{(.*?)\n  \}", m.group(1), re.S):
        name, body = pm.group(1), pm.group(2)
        g = lambda k: re.search(rf"{k}: ([^,\n]+)", body)  # noqa: E731
        secs = re.search(r"sceneSeconds: \[([^\]]*)\]", body)
        stages = re.search(r"stages: \[([^\]]*)\]", body)
        if not (secs and stages):
            raise SystemExit(f"Hồ sơ {name}: thiếu sceneSeconds/stages")
        p = {"sceneSeconds": [int(x) for x in secs.group(1).split(",")],
             "stages": re.findall(r"'(\w+)'", stages.group(1))}
        for k in ("rate", "leadTail", "band", "maxTolerance"):
            mm = g(k)
            p[k] = num(mm.group(1).strip()) if mm else None
        rng = re.search(r"ranges: \{(.*?)\}", body, re.S)
        p["ranges"] = {int(a): [int(b), int(c)] for a, b, c, _ in re.findall(r"(\d+): \[(\d+), (\d+), (\d+)\]", rng.group(1))} if rng else None
        out[name] = p
    return out


def words_by_seconds(p):
    res = {}
    for sec in sorted(set(p["sceneSeconds"])):
        if p["ranges"] and sec in p["ranges"]:
            res[str(sec)] = p["ranges"][sec]
        else:
            t = p["rate"] * (sec - p["leadTail"])
            res[str(sec)] = [math.ceil(t - p["band"]), math.floor(t + p["band"]) + (p["maxTolerance"] or 0)]
    return res


def parse_radar(js):
    plan = re.search(r"const PLAN = \{(.*?)\n\};", js, re.S)
    if not plan:
        raise SystemExit("Không tìm thấy PLAN trong gatekeeper_radar.js")
    rows = re.findall(r"\n\s*(\w+):\s*\{ kind: '(\w+)', words: \[(\d+), (\d+)\], prompts: (\d+) \}", plan.group(1))
    if not rows:
        raise SystemExit("PLAN không khớp mẫu mong đợi")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skills_repo")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    root = pathlib.Path(a.skills_repo) / "flowbridge-policy-guard"
    prof = parse_profiles((root / "scripts" / "gatekeeper.js").read_text(encoding="utf-8"))
    radar = parse_radar((root / "scripts" / "gatekeeper_radar.js").read_text(encoding="utf-8"))
    ver = re.search(r"^version: (\S+)", (root / "SKILL.md").read_text(encoding="utf-8"), re.M)
    try:
        commit = subprocess.check_output(["git", "-C", str(a.skills_repo), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:  # noqa: BLE001
        commit = "unknown"
    channels = {}
    for sicb, name in CHANNEL_MAP.items():
        if name == "radar":
            channels[sicb] = {"scene_count": len(radar), "role_order": [r[0] for r in radar],
                              "voiceover_words": {r[0]: [int(r[2]), int(r[3])] for r in radar}}
        else:
            if name not in prof:
                raise SystemExit(f"policy-guard không có hồ sơ {name}")
            p = prof[name]
            channels[sicb] = {"scene_count": len(p["sceneSeconds"]), "durations_sec": p["sceneSeconds"],
                              "role_order": [s.lower() for s in p["stages"]], "voiceover_words": words_by_seconds(p)}
    snap = {"snapshot_version": "1", "generated_at": datetime.date.today().isoformat(),
            "source_ref": f"flowbridge-skills@{commit}; flowbridge-policy-guard SKILL v{ver.group(1) if ver else '?'}",
            "channels": channels}
    text = json.dumps(snap, ensure_ascii=False, indent=2) + "\n"
    if a.out:
        pathlib.Path(a.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
