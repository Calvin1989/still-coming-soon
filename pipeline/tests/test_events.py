import csv
import io
import json
from datetime import date

from scs import config, events
from scs.models import RepoSnapshot
from scs.render_extra import badge, changes_content, feed, head_links, papers_csv, sitemap

CFG = config.load().classify
TODAY = date(2026, 12, 17)
T = json.loads((config.DEFAULT_PATH.parents[1] / "web" / "i18n.json").read_text(encoding="utf-8"))


def snap(code=0, commit="2026-01-01", exists=True):
    return RepoSnapshot(
        "a/b", "t", exists, ext_bytes={".py": code} if code else {}, last_commit=commit
    )


# ---------- 什么算一次变化 ----------


def test_author_pushing_code_is_a_change():
    (e,) = events.changes({"a/b": snap()}, [snap(9000, "2026-12-16")], CFG, TODAY)
    assert e == {"date": "2026-12-17", "repo": "a/b", "from": "empty", "to": "released"}


def test_rule_change_without_new_commit_is_not_a_change():
    # 例如开始排除主页模板里的 JS：状态变了，但作者什么都没做
    assert events.changes({"a/b": snap(9000)}, [snap(400)], CFG, TODAY) == []


def test_switching_to_another_branch_is_not_a_change():
    # 2026-12-17：开始检查其他分支后，20 个仓库的状态和提交时间都变了，但作者什么都没做
    on_branch = RepoSnapshot(
        "a/b", "t", True, ext_bytes={".py": 9000}, last_commit="2025-06-01", branch="code"
    )
    assert events.changes({"a/b": snap()}, [on_branch], CFG, TODAY) == []


def test_new_commit_on_the_same_branch_is_a_change():
    before = RepoSnapshot("a/b", "t", True, last_commit="2025-06-01", branch="code")
    after = RepoSnapshot(
        "a/b", "t", True, ext_bytes={".py": 9000}, last_commit="2026-12-16", branch="code"
    )
    assert len(events.changes({"a/b": before}, [after], CFG, TODAY)) == 1


def test_repository_disappearing_is_a_change():
    gone = RepoSnapshot("a/b", "t", False, misses=2)
    (e,) = events.changes({"a/b": snap(9000)}, [gone], CFG, TODAY)
    assert (e["from"], e["to"]) == ("released", "gone")


def test_pending_and_new_repos_are_not_changes():
    pending = RepoSnapshot("a/b", "t", False, misses=1)
    assert events.changes({"a/b": snap(9000)}, [pending], CFG, TODAY) == []
    assert events.changes({}, [snap(9000)], CFG, TODAY) == []


def test_append_and_load(tmp_path):
    path = tmp_path / "events" / "v.jsonl"
    events.append(path, [{"date": "2026-12-17", "repo": "a/b", "from": "empty", "to": "released"}])
    events.append(path, [])
    assert len(events.load(path)) == 1


def test_site_events_carry_paper_titles_and_drop_old_ones():
    rows = [{"paper_id": "arxiv:1", "title": "T", "url": "u", "repo": "A/B"}]
    log = [
        {"date": "2026-12-17", "repo": "a/b", "from": "empty", "to": "released"},
        {"date": "2025-01-01", "repo": "a/b", "from": "released", "to": "gone"},
    ]
    (e,) = events.for_site(log, rows, TODAY)
    assert (e["title"], e["repo"], e["to"]) == ("T", "A/B", "released")


# ---------- 网站输出 ----------

EVENT = {
    "date": "2026-12-17",
    "repo": "a/b",
    "from": "empty",
    "to": "released",
    "paper_id": "arxiv:1",
    "title": "A & B",
    "url": "https://arxiv.org/abs/1",
    "venue": "iclr2025",
    "venue_name": "ICLR 2025",
}
SITE = "https://example.org/scs/"


def test_changes_page_lists_events_by_day():
    html = changes_content([EVENT], T["zh"], "2026-12-17", "../")
    assert "2026-12-17" in html and "A &amp; B" in html and "仓库为空 → 已开源" in html
    assert 'href="../feed.xml"' in html
    assert T["zh"]["changes_none"] in changes_content([], T["zh"], "2026-12-17", "../")


def test_feed_is_valid_xml_and_escapes_titles():
    from xml.etree import ElementTree

    xml = feed([EVENT], T["en"], SITE, "2026-12-17")
    root = ElementTree.fromstring(xml)
    ns = "{http://www.w3.org/2005/Atom}"
    assert root.find(f"{ns}entry/{ns}title").text == "Code released: A & B (ICLR 2025)"


def test_sitemap_lists_both_languages():
    xml = sitemap(SITE, ["index.html", "about.html"])
    assert f"<loc>{SITE}</loc>" in xml and f"<loc>{SITE}zh/about.html</loc>" in xml


def test_csv_has_every_paper():
    site = {
        "venue": "iclr2025",
        "conference_date": "2025-04-24",
        "rows": [
            {
                "paper_id": "1",
                "title": "T",
                "url": "u",
                "repo": "A/B",
                "status": "empty",
                "future": True,
                "promised_days": 3,
            }
        ],
        "no_repo": [
            {
                "paper_id": "2",
                "title": "U",
                "url": "v",
                "kind": "no_link",
                "evidence": "soon",
                "promised_days": 4,
            }
        ],
    }
    rows = list(
        csv.DictReader(
            io.StringIO(papers_csv([site], release_dates={("iclr2025", "a/b"): "2025-03-01"}))
        )
    )
    assert [(r["paper_id"], r["status"]) for r in rows] == [("1", "empty"), ("2", "no_link")]
    assert rows[0]["conference_date"] == "2025-04-24"
    assert rows[0]["future"] == "true"
    assert rows[0]["first_code_date"] == "2025-03-01"
    assert rows[1]["paper_sentence"] == "soon"
    assert rows[1]["future"] == "" and rows[1]["first_code_date"] == ""


def test_badge_shows_share_not_delivered():
    site = {
        "name": "ICLR 2025",
        "rows": [
            {"repo": "a/b", "status": "empty", "promised_days": 1, "title": "t", "paper_id": "1"}
        ]
        + [
            {
                "repo": "a/c",
                "status": "released",
                "promised_days": 1,
                "title": "t",
                "paper_id": str(i),
            }
            for i in range(9)
        ],
        "no_repo": [],
    }
    b = json.loads(badge(site))
    assert (b["message"], b["schemaVersion"]) == ("10.0%", 1)


def test_head_links_point_to_both_languages():
    tags = head_links(SITE, "zh", "iclr2025.html", "标题", "说明")
    assert f'rel="canonical" href="{SITE}zh/iclr2025.html"' in tags
    assert f'hreflang="en" href="{SITE}iclr2025.html"' in tags
    assert 'property="og:image"' in tags
    assert head_links("", "en", "index.html", "t", "d") == ""
