import json
from urllib.parse import parse_qs, urlparse

from sicb.evidence.search import search

OK = {"isOpenAccess": "Y", "pmcid": "PMC1", "pmid": "1", "doi": "10.1/a", "title": "A"}


def pages(*batches):
    def get(url):
        cursor = parse_qs(urlparse(url).query)["cursorMark"][0]
        i = 0 if cursor == "*" else int(cursor)
        return json.dumps({"resultList": {"result": batches[i] if i < len(batches) else []}, "nextCursorMark": str(i + 1)})
    return get


def test_paging_dedup_and_filters():
    p1 = [OK, {**OK, "pmid": "", "pmcid": "PMC9", "doi": "10.1/A"}, {**OK, "pmid": "2", "pmcid": "", "doi": "10.1/b"}]
    p2 = [{**OK, "pmid": "3", "pmcid": "PMC3", "doi": "10.1/c", "pubTypeList": {"pubType": ["Retracted Publication"]}},
          {**OK, "pmid": "4", "pmcid": "PMC4", "doi": "10.1/d"}]
    found, rejected, error = search("x", set(), get=pages(p1, p2))
    assert [p["pmid"] for p in found] == ["1", "4"] and not error
    assert rejected == {"duplicate": 1, "not_open_access": 1, "retracted": 1}


def test_seen_from_store_and_error():
    assert search("x", {"pmid:1"}, get=pages([OK]))[0] == []

    def down(url):
        raise OSError

    assert search("x", set(), get=down) == ([], {}, "OSError")
