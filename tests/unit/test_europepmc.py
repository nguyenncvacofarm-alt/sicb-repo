import json

from sicb.evidence.europepmc import fetch

XML = "<article><front><abstract><p>Short summary.</p></abstract></front><body><sec><title>Results</title><p>Cordycepin <italic>reduced</italic> the index in rats.</p></sec></body><back><ref-list><p>other paper</p></ref-list></back></article>"


def fake(record, xml=XML):
    def get(url):
        if "/search?" in url:
            return json.dumps({"resultList": {"result": [record] if record else []}})
        if xml is None:
            raise OSError("down")
        return xml
    return get


OA = {"isOpenAccess": "Y", "pmcid": "PMC1", "abstractText": "Short summary."}


def test_open_access_full_text():
    r = fetch(pmid="1", get=fake(OA))
    assert r["access"] == "open_access" and r["retraction_check"] == "clear"
    assert "Cordycepin reduced the index in rats." in r["text"] and "other paper" not in r["text"]


def test_retracted():
    assert fetch(pmid="1", get=fake({**OA, "pubTypeList": {"pubType": ["Retracted Publication"]}}))["retraction_check"] == "retracted"


def test_failures_never_pass():
    assert fetch(pmid="1", get=fake(None))["retraction_check"] == "unknown"
    assert fetch(doi="bad", get=fake(OA))["error"] == "bad_identifier"
    r = fetch(pmid="1", get=fake(OA, xml=None))
    assert r["full_text_read"] is False and r["access"] == "abstract_only" and r["error"]
