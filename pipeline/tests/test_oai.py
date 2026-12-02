import io
import urllib.error
from datetime import date

import pytest

from scs import config, harvest
from scs.models import Paper
from scs.sources import oai
from scs.sources.arxiv import to_papers

PAGE = """<?xml version="1.0" encoding="UTF-8"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
<ListRecords>
<record><header><identifier>oai:arXiv.org:2501.12345</identifier></header><metadata>
<arXivRaw xmlns="http://arxiv.org/OAI/arXivRaw/">
<id>2501.12345</id>
<version version="v1"><date>Mon, 13 Jan 2025 10:45:05 GMT</date></version>
<version version="v2"><date>Tue, 11 Mar 2025 08:00:00 GMT</date></version>
<title>A   Paper
  Title</title>
<comments>Accepted at ICLR 2025. Code: github.com/a/b</comments>
<abstract>  We propose something.
 Code is available.</abstract>
</arXivRaw></metadata></record>
<record><header status="deleted"><identifier>oai:arXiv.org:2501.99999</identifier></header></record>
<record><header><identifier>oai:arXiv.org:2501.22222</identifier></header><metadata>
<arXivRaw xmlns="http://arxiv.org/OAI/arXivRaw/">
<id>2501.22222</id>
<version version="v1"><date>Wed, 15 Jan 2025 10:00:00 GMT</date></version>
<title>Other</title>
<abstract>No comment here.</abstract>
</arXivRaw></metadata></record>
<resumptionToken cursor="0" completeListSize="3">tok|1001</resumptionToken>
</ListRecords>
</OAI-PMH>"""

LAST = """<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords>
<resumptionToken cursor="1000" completeListSize="3"/></ListRecords></OAI-PMH>"""
EMPTY = """<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
<error code="noRecordsMatch">No records</error></OAI-PMH>"""


def test_parse_page():
    entries, token = oai.parse_page(PAGE)
    assert token == "tok|1001"
    assert entries == [
        {
            "id": "2501.12345",
            "title": "A Paper Title",
            "published": "2025-01-13",  # 第一个版本的日期
            "summary": "We propose something. Code is available.",
            "comment": "Accepted at ICLR 2025. Code: github.com/a/b",
        },
        {
            "id": "2501.22222",
            "title": "Other",
            "published": "2025-01-15",
            "summary": "No comment here.",
            "comment": "",
        },
    ]
    assert oai.parse_page(EMPTY) == ([], "")
    with pytest.raises(RuntimeError, match="badArgument"):
        oai.parse_page(EMPTY.replace("noRecordsMatch", "badArgument"))


def test_entries_work_with_venue_rules():
    cfg = config.load()
    papers = to_papers(oai.parse_page(PAGE)[0], cfg.venues["iclr2025"])
    assert [(p.paper_id, p.published) for p in papers] == [("arxiv:2501.12345", "2025-01-13")]


def test_harvest_follows_tokens_and_filters():
    urls = []

    def fetch(url):
        urls.append(url)
        return PAGE if len(urls) == 1 else LAST

    kept = list(
        oai.harvest(
            "2026-11-01",
            "2026-12-02",
            keep=lambda e: bool(e["comment"]),
            fetch=fetch,
            sleep=lambda s: None,
            log=lambda m: None,
        )
    )
    assert [e["id"] for e in kept] == ["2501.12345"]
    assert "from=2026-11-01" in urls[0] and "until=2026-12-02" in urls[0] and "set=cs" in urls[0]
    assert "resumptionToken=tok%7C1001" in urls[1] and "from=" not in urls[1]


def test_get_retries_after_503(monkeypatch):
    calls, waits = [], []

    def urlopen(request, timeout):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError("u", 503, "busy", {"Retry-After": "7"}, None)
        return io.BytesIO(b"ok")

    monkeypatch.setattr(oai.urllib.request, "urlopen", urlopen)
    assert oai._get("https://x", sleep=waits.append) == "ok"
    assert waits == [7]
    # 403 不重试，直接报错
    monkeypatch.setattr(
        oai.urllib.request,
        "urlopen",
        lambda r, timeout: (_ for _ in ()).throw(urllib.error.HTTPError("u", 403, "no", {}, None)),
    )
    with pytest.raises(urllib.error.HTTPError):
        oai._get("https://x", sleep=waits.append)


def test_window():
    cfg = config.load()
    v = cfg.venues
    today = date(2026, 12, 2)
    # 都有论文：从上次拉到的日期往前 3 天
    assert harvest.window([v["iclr2025"]], lambda k: True, "2026-11-05", today) == (
        "2026-11-02",
        "2026-12-02",
    )
    # 新会议还没有论文：从开幕前 150 天开始（ACM MM 2026 11-10 开幕）
    span = harvest.window(
        [v["iclr2025"], v["acmmm2026"]], lambda k: k != "acmmm2026", "2026-11-05", today
    )
    assert span == ("2026-06-13", "2026-12-02")
    assert harvest.window([], lambda k: True, None, today) is None
    assert harvest.window([v["iclr2025"]], lambda k: True, None, today)[0] == "2026-10-28"


def test_mentions_any_and_merge():
    cfg = config.load()
    keep = harvest.mentions_any([cfg.venues["iclr2025"], cfg.venues["cvpr2025"]])
    assert keep({"comment": "Accepted at CVPR 2025"})
    assert not keep({"comment": "Accepted at ICML 2025"})

    def paper(pid, title):
        return Paper(pid, "v", title, "u", "2025-01-01", "")

    merged = harvest.merge_papers(
        [paper("arxiv:1", "old"), paper("arxiv:2", "b")],
        [paper("arxiv:1", "new"), paper("arxiv:0", "c")],
    )
    assert [(p.paper_id, p.title) for p in merged] == [
        ("arxiv:0", "c"),
        ("arxiv:1", "new"),
        ("arxiv:2", "b"),
    ]


def test_parse_real_page():
    """arXiv 真实返回的格式（截取），防止解析和实际结构对不上。"""
    from pathlib import Path

    xml = (Path(__file__).parent / "fixtures" / "oai_page.xml").read_text(encoding="utf-8")
    entries, token = oai.parse_page(xml)
    assert [e["id"] for e in entries] == ["1203.2437", "1406.3395"]
    second = entries[1]
    assert second["published"] == "2014-06-13"  # 第一个版本，不是最新版本
    assert second["comment"].startswith("21 pages, 3 figures, 1 table. Accepted for publication")
    assert 'The title of v1 was "An Evolutionary' in second["comment"]
    assert (
        second["title"]
        == "A maximum-entropy reduction for coalition formation with anonymous outsiders"
    )
    # 翻页标记原样取出（arXiv 给的本身就是编码过的文字），发回时再整体编码一次
    assert token.startswith("verb%3DListRecords%26metadataPrefix%3DarXivRaw")
    assert token.endswith("skip%3D1300")
