"""Lấy bài từ Europe PMC (spec 19.1). Chỉ dùng thư viện chuẩn. Lỗi mạng/dữ liệu lạ thì để 'unknown'."""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
_BLOCKS = {"p", "title", "sec", "abstract", "td", "th", "tr", "list-item", "caption"}


def http_get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "sicb-evidence/0.1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def _text(el) -> str:
    out = [el.text or ""]
    for child in el:
        out.append(_text(child))
        out.append(child.tail or "")
    if el.tag in _BLOCKS:
        out.append(" ")
    return "".join(out)


def xml_to_text(xml: str) -> str:
    """Chỉ lấy tóm tắt và thân bài, bỏ tài liệu tham khảo."""
    root = ET.fromstring(xml)
    return " ".join(_text(e) for tag in (".//abstract", "./body") for e in root.findall(tag))


def retraction_status(record: dict) -> str:
    types = [t.lower() for t in record.get("pubTypeList", {}).get("pubType", [])]
    links = [c.get("type", "").lower() for c in record.get("commentCorrectionList", {}).get("commentCorrection", [])]
    if any(t.startswith("retract") for t in types) or any(x.startswith("retraction") for x in links):
        return "retracted"
    if any("concern" in x for x in links + types):
        return "concern"
    return "clear"


def fetch(doi: str = "", pmid: str = "", get=http_get) -> dict:
    result = {"found": False, "access": None, "retraction_check": "unknown", "full_text_read": False, "text": "", "error": ""}
    doi, pmid = (doi or "").strip(), (pmid or "").strip()
    if pmid.isdigit():
        query = f"EXT_ID:{pmid} AND SRC:MED"
    elif re.fullmatch(r"10\.\d{4,9}/[^\s\"]+", doi):
        query = f'DOI:"{doi}"'
    else:
        result["error"] = "bad_identifier"
        return result
    try:
        url = f"{BASE}/search?" + urllib.parse.urlencode({"query": query, "resultType": "core", "format": "json"})
        hits = json.loads(get(url))["resultList"]["result"]
        if len(hits) != 1:
            result["error"] = "not_found" if not hits else "ambiguous"
            return result
        rec = hits[0]
        result.update(found=True, retraction_check=retraction_status(rec),
                      access="abstract_only", text=rec.get("abstractText", ""))
        if rec.get("isOpenAccess") == "Y" and rec.get("pmcid"):
            result.update(text=xml_to_text(get(f"{BASE}/{rec['pmcid']}/fullTextXML")),
                          access="open_access", full_text_read=True)
    except Exception as exc:  # lỗi nào cũng không được thành "đạt"
        result["error"] = type(exc).__name__
    return result
