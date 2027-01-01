#!/usr/bin/env python3
"""Kiểm nguồn của danh sách đề tài. Vào: CSV cột id,doi,pmid,excerpt. Chạy từ gốc repo:
   python tools/check_topics.py topics.csv > report.csv
Chỉ kiểm NGUỒN (đoạn trích, truy cập mở, rút bài), không phán xét câu viết."""
import csv
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sicb.evidence.europepmc import fetch
from sicb.evidence.excerpt import check_excerpt

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["id", "excerpt", "access", "retraction", "source_ok", "error"])
passed = 0
for row in rows:
    r = fetch(row.get("doi", ""), row.get("pmid", ""))
    match = check_excerpt(row.get("excerpt", ""), r["text"])
    ok = match == "matched" and r["access"] == "open_access" and r["retraction_check"] == "clear"
    passed += ok
    out.writerow([row.get("id", ""), match, r["access"], r["retraction_check"], "yes" if ok else "no", r["error"]])
    time.sleep(0.5)
print(f"Nguồn đạt: {passed}/{len(rows)}", file=sys.stderr)
