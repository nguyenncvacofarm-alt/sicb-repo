"""Tìm bài trên Europe PMC theo từ khóa (spec 19.1): phân trang bằng cursorMark, bỏ trùng, chỉ giữ bài dùng được."""
import json
import urllib.parse

from .europepmc import BASE, http_get, retraction_status

PAGE_SIZE = 50
MAX_PAGES = 10


def keys_of(paper: dict) -> set:
    """Một bài trùng nếu trùng BẤT KỲ định danh nào (PMID, DOI, PMCID)."""
    out = set()
    for name in ("pmid", "doi", "pmcid"):
        value = str(paper.get(name) or "").strip().lower()
        if value:
            out.add(f"{name}:{value}")
    return out


def reject_reason(rec: dict) -> str:
    if rec.get("source") == "PPR":
        return "preprint"
    if rec.get("isOpenAccess") != "Y" or not rec.get("pmcid"):
        return "not_open_access"
    status = retraction_status(rec)
    return "" if status == "clear" else status


def search(keyword: str, seen: set, limit: int = 10, get=http_get):
    """Trả (bài_mới, số_bị_loại_theo_lý_do, lỗi). `seen` được cập nhật tại chỗ."""
    found, rejected, error, cursor = [], {}, "", "*"
    query = f"({keyword}) AND OPEN_ACCESS:y NOT SRC:PPR"
    try:
        for _ in range(MAX_PAGES):
            url = f"{BASE}/search?" + urllib.parse.urlencode(
                {"query": query, "resultType": "core", "format": "json", "pageSize": PAGE_SIZE, "cursorMark": cursor})
            data = json.loads(get(url))
            records = data["resultList"]["result"]
            for rec in records:
                keys = keys_of(rec)
                reason = reject_reason(rec) if keys else "no_identifier"
                if not reason and keys & seen:
                    reason = "duplicate"
                if reason:
                    rejected[reason] = rejected.get(reason, 0) + 1
                    continue
                seen |= keys
                types = [t.lower() for t in rec.get("pubTypeList", {}).get("pubType", [])]
                found.append({
                    "keyword": keyword, "pmid": rec.get("pmid", ""), "pmcid": rec.get("pmcid", ""),
                    "doi": rec.get("doi", ""), "year": rec.get("pubYear", ""), "title": rec.get("title", ""),
                    "review": "yes" if any("review" in t for t in types) else "no",
                })
                if len(found) >= limit:
                    return found, rejected, error
            nxt = data.get("nextCursorMark")
            if not records or not nxt or nxt == cursor:
                break
            cursor = nxt
    except Exception as exc:
        error = type(exc).__name__
    return found, rejected, error
