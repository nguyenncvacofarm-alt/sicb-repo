#!/usr/bin/env python3
"""Tìm bài theo danh sách từ khóa và ghi THÊM bài mới vào kho CSV.
   python tools/search_papers.py keywords.txt papers.csv [số_bài_mỗi_từ_khóa]
keywords.txt: mỗi dòng một từ khóa tiếng Anh. Chạy lại không ghi trùng."""
import csv
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sicb.evidence.search import keys_of, search

FIELDS = ["keyword", "pmid", "pmcid", "doi", "year", "title", "review"]


def main(keyword_file, store, limit=10, **kw):
    path = pathlib.Path(store)
    has_data = path.exists() and path.stat().st_size > 0
    seen = set()
    if has_data:
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                seen |= keys_of(row)
    added = failed = 0
    with path.open("a", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, FIELDS)
        if not has_data:
            out.writeheader()
        for line in pathlib.Path(keyword_file).read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            papers, rejected, error = search(line.strip(), seen, int(limit), **kw)
            out.writerows(papers)
            added += len(papers)
            failed += bool(error)
            print(f"{line.strip()}: +{len(papers)} mới, loại {rejected} {error}", file=sys.stderr)
            time.sleep(0.5)
    print(f"Thêm {added} bài, {failed} từ khóa bị lỗi.", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
