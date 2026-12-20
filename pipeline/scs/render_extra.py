"""网站上页面以外的输出：最近变化页、RSS、sitemap、公开数据文件、会议徽章。纯函数。"""

from __future__ import annotations

import csv
import io
import json
from datetime import date, timedelta
from html import escape
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from scs.render_index import not_delivered, with_repo
from scs.render_parts import all_rows, tidy_title

CHANGES_DAYS = 90
FEED_ENTRIES = 50

# 公开数据里每篇论文的字段（网站数据里还有文件列表等，太大，不放进 CSV）
CSV_FIELDS = (
    "venue",
    "conference_date",
    "paper_id",
    "title",
    "url",
    "status",
    "repo",
    "branch",
    "path",
    "future",
    "promised_days",
    "first_code_date",
    "last_commit",
    "paper_sentence",
)


def all_events(sites: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """所有会议的变化，最新的在前。"""
    out = [
        {**e, "venue": s["venue"], "venue_name": s["name"]}
        for s in sites
        for e in s.get("events", [])
    ]
    return sorted(out, key=lambda e: (e["date"], e["venue"], e["paper_id"]), reverse=True)


def changes_content(events: list[dict[str, Any]], t: dict[str, Any], today: str, root: str) -> str:
    """最近变化页：按日期分组的列表。root：网站根目录的相对路径（中文版是 ../）。"""
    since = (date.fromisoformat(today) - timedelta(days=CHANGES_DAYS)).isoformat()
    recent = [e for e in events if e["date"] >= since]
    intro = t["changes_intro"].format(feed=f"{root}feed.xml", data=f"{root}data/papers.csv")
    head = (
        f'<section class="hero"><h1>{escape(t["changes_hero"].format(days=CHANGES_DAYS))}</h1>'
        f'<p class="lede">{intro}</p></section>'
    )
    if not recent:
        return head + f'<p class="absent">{escape(t["changes_none"])}</p>'
    parts, day = [], None
    for e in recent:
        if e["date"] != day:
            if day is not None:
                parts.append("</ul>")
            day = e["date"]
            parts.append(f'<h2 class="day">{escape(day)}</h2><ul class="changes">')
        change = t["changes_item"].format(from_=t["status"][e["from"]], to=t["status"][e["to"]])
        repo = escape(e["repo"])
        parts.append(
            f'<li><span class="cell {escape(e["to"])}" aria-hidden="true"></span>'
            f'<span class="what"><a class="title" href="{escape(e["url"])}">'
            f"{escape(tidy_title(e['title']))}</a>"
            f'<span class="repo">{escape(e["venue_name"])} · {escape(change)} · '
            f'<a href="https://github.com/{repo}">{repo}</a></span></span></li>'
        )
    parts.append("</ul>")
    return head + "".join(parts)


def feed(events: list[dict[str, Any]], t: dict[str, Any], site_url: str, updated: str) -> str:
    """Atom 订阅源：最近的变化。"""
    entries = []
    for e in events[:FEED_ENTRIES]:
        title = t["feed_entry"].format(
            to=t["status"][e["to"]], title=tidy_title(e["title"]), venue=e["venue_name"]
        )
        change = t["changes_item"].format(from_=t["status"][e["from"]], to=t["status"][e["to"]])
        entry_id = f"{site_url}changes.html#{e['date']}-{e['paper_id']}"
        entries.append(
            "<entry>"
            f"<title>{xml_escape(title)}</title>"
            f'<link href="{xml_escape(e["url"])}"/>'
            f"<id>{xml_escape(entry_id)}</id>"
            f"<updated>{e['date']}T00:00:00Z</updated>"
            f"<summary>{xml_escape(change)} · github.com/{xml_escape(e['repo'])}</summary>"
            "</entry>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        f"<title>{xml_escape(t['feed_title'])}</title>"
        f'<link href="{xml_escape(site_url)}changes.html"/>'
        f'<link rel="self" href="{xml_escape(site_url)}feed.xml"/>'
        f"<id>{xml_escape(site_url)}feed.xml</id>"
        f"<updated>{updated}T00:00:00Z</updated>" + "".join(entries) + "</feed>\n"
    )


def sitemap(site_url: str, names: list[str]) -> str:
    """names：英文版的页面文件名；中文版在 zh/ 下，同名。"""
    urls = [f"{site_url}{'' if n == 'index.html' else n}" for n in names]
    urls += [f"{site_url}zh/{'' if n == 'index.html' else n}" for n in names]
    body = "".join(f"<url><loc>{xml_escape(u)}</loc></url>" for u in urls)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'
    )


def robots(site_url: str) -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {site_url}sitemap.xml\n"


def papers_csv(
    sites: list[dict[str, Any]],
    release_dates: dict[tuple[str, str], str] | None = None,
) -> str:
    """所有会议、所有论文一张表（包括没给仓库但说了会开源的论文）。"""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    dates = release_dates or {}
    for s in sites:
        venue = s["venue"]
        conf_date = s.get("conference_date", "")
        for r in all_rows(s):
            repo = r.get("repo", "")
            future = "" if "future" not in r else ("true" if r["future"] else "false")
            w.writerow(
                {
                    **r,
                    "venue": venue,
                    "conference_date": conf_date,
                    "future": future,
                    "first_code_date": dates.get((venue, repo.lower()), "") if repo else "",
                    "paper_sentence": r.get("paper_sentence") or r.get("evidence", ""),
                }
            )
    return buf.getvalue()


def badge(site: dict[str, Any]) -> str:
    """shields.io 的 endpoint 徽章：这个会议的未兑现比例。

    用法：https://img.shields.io/endpoint?url=<网站>/badge/iclr2025.json
    """
    rows = with_repo(all_rows(site))
    share = not_delivered(rows) / len(rows) if rows else 0.0
    color = "brightgreen" if share < 0.05 else "yellow" if share < 0.08 else "orange"
    return json.dumps(
        {
            "schemaVersion": 1,
            "label": f"{site['name']} code not delivered",
            "message": f"{100 * share:.1f}%",
            "color": color,
        },
        ensure_ascii=False,
    )


def head_links(site_url: str, lang: str, name: str, title: str, description: str) -> str:
    """canonical、中英文互指、分享卡片（Open Graph / Twitter）、RSS。"""
    if not site_url:
        return ""
    page = "" if name == "index.html" else name
    en, zh = f"{site_url}{page}", f"{site_url}zh/{page}"
    url = zh if lang == "zh" else en
    image = f"{site_url}static/og.png"
    tags = [
        f'<link rel="canonical" href="{url}">',
        f'<link rel="alternate" hreflang="en" href="{en}">',
        f'<link rel="alternate" hreflang="zh-CN" href="{zh}">',
        f'<link rel="alternate" hreflang="x-default" href="{en}">',
        '<link rel="alternate" type="application/atom+xml" title="Still coming soon" '
        f'href="{site_url}feed.xml">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Still coming soon">',
        f'<meta property="og:title" content="{escape(title)}">',
        f'<meta property="og:description" content="{escape(description)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image}">',
        f'<meta property="og:locale" content="{"zh_CN" if lang == "zh" else "en_US"}">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    return "\n".join(tags)
