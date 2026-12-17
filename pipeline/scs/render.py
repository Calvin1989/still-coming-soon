"""把 build 生成的数据渲染成静态网站。

模板、样式、文案都在 web/ 目录里，这里只负责组装页面。输出：
    public/index.html            最新一年的年份页（英文）
    public/<year>.html           某一年：逐年对比表 + 这一年各会议的方格图
    public/<venue>.html          一个会议的完整列表
    public/about.html            判定规则
    public/changes.html          最近变化（作者推送了代码、仓库失效等）
    public/feed.xml              最近变化的 RSS（Atom）
    public/data/                 公开数据：papers.csv（全部论文）和各会议的 JSON
    public/badge/<venue>.json    shields.io 徽章（未兑现比例）
    public/sitemap.xml、robots.txt
    public/zh/…                  中文版，结构相同
    public/static/               样式、脚本、字体
"""

from __future__ import annotations

import json
import re
import shutil
from html import escape
from pathlib import Path
from typing import Any

from scs.render_extra import (
    all_events,
    badge,
    changes_content,
    feed,
    head_links,
    papers_csv,
    robots,
    sitemap,
)
from scs.render_index import (
    Upcoming,
    default_year,
    not_delivered,
    other_years,
    with_repo,
    year_content,
    year_page,
    years_of,
)
from scs.render_parts import all_rows, counts_of, entry_groups, legend, waffle

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
LANGS = ("en", "zh")


def _fill(template: str, **values: str) -> str:
    """替换 {{name}}。值必须已经转义过。"""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template)


# ---------- 页面内容 ----------


def venue_content(
    site: dict[str, Any],
    t: dict[str, Any],
    promise: re.Pattern[str],
    sites: list[dict[str, Any]] = (),
    repo_url: str = "",
) -> str:
    """sites：所有会议，用来链接同一会议的其他年份。repo_url：每条记录的"报错"链接用。"""
    rows = all_rows(site)
    repo_rows = with_repo(rows)
    n, total = not_delivered(repo_rows), len(repo_rows)
    hero = t["hero_venue"].format(n=n, total=f"{total:,}", venue=site["name"])
    toggle = (
        f'<button type="button" class="expand" data-expand="{escape(t["expand_all"])}" '
        f'data-collapse="{escape(t["collapse_all"])}">{escape(t["expand_all"])}</button>'
    )
    return (
        f"{other_years(site, list(sites) or [site], t)}"
        f'<section class="hero"><h1>{escape(hero)}</h1><p>{escape(t["lede_venue"])}</p></section>'
        f"{waffle(repo_rows, t)}{legend(counts_of(rows), t, site.get('checklist_open', 0))}"
        f'<div class="list-head"><p class="count" data-template="{escape(t["count"])}">'
        f"{escape(t['count'].format(n=len(rows)))}</p>"
        f'<div class="tools">{toggle}<input class="search" type="search" '
        f'placeholder="{escape(t["search"])}" aria-label="{escape(t["search"])}"></div></div>'
        f"{entry_groups(rows, t, promise, repo_url, site['name'])}"
        f'<p class="nothing" hidden>{escape(t["nothing"])}</p>'
    )


def coverage_numbers(sites: list[dict[str, Any]], coverage: dict[str, Any]) -> dict[str, str]:
    """arXiv 上找到的论文占官方录用论文的比例：合计、最低、最高。"""
    known = [
        (s["papers"], coverage[s["venue"]]["accepted"]) for s in sites if s["venue"] in coverage
    ]
    if not known:
        return {"coverage": "?", "coverage_low": "?", "coverage_high": "?"}
    shares = [p / a for p, a in known]
    return {
        "coverage": f"{100 * sum(p for p, _ in known) / sum(a for _, a in known):.0f}",
        "coverage_low": f"{100 * min(shares):.0f}",
        "coverage_high": f"{100 * max(shares):.0f}",
    }


def about_content(lang: str, numbers: dict[str, str] | None = None) -> str:
    """关于页。模板里的 {{coverage}} 这类占位符换成实际数字。"""
    text = (WEB_DIR / "templates" / f"about.{lang}.html").read_text(encoding="utf-8")
    for key, value in (numbers or {}).items():
        text = text.replace("{{" + key + "}}", value)
    return text


# ---------- 页面外壳 ----------


def _page(
    lang: str,
    name: str,
    title: str,
    content: str,
    strings: dict,
    checked: str,
    repo_url: str,
    scripts: str = "",
    site_url: str = "",
) -> str:
    t = strings[lang]
    other = "zh" if lang == "en" else "en"
    link = (
        f'<a href="{escape(repo_url)}/issues">{escape(t["correction_link"])}</a>'
        if repo_url
        else escape(t["correction_link"])
    )
    current = ' aria-current="page"'
    return _fill(
        (WEB_DIR / "templates" / "base.html").read_text(encoding="utf-8"),
        lang="zh-CN" if lang == "zh" else "en",
        title=escape(title),
        description=escape(t["description"]),
        head_links=head_links(site_url, lang, name, title, t["description"]),
        root="" if lang == "en" else "../",
        nav_index=escape(t["nav_index"]),
        nav_about=escape(t["nav_about"]),
        current_index=current if name == "index.html" or re.fullmatch(r"\d{4}\.html", name) else "",
        current_about=current if name == "about.html" else "",
        current_changes=current if name == "changes.html" else "",
        nav_changes=escape(t["nav_changes"]),
        other_lang="zh-CN" if other == "zh" else "en",
        other_lang_url=("zh/" if other == "zh" else "../") + name,
        other_lang_name=escape(strings[other]["lang_name"]),
        content=content,
        footer_data=escape(t["footer_data"].format(date=checked)),
        footer_correction=t["footer_correction"].format(link=link),
        scripts=scripts,
    )


def render_site(
    sites: list[dict[str, Any]],
    out_dir: Path,
    repo_url: str = "",
    promise: re.Pattern[str] | None = None,
    upcoming: list[Upcoming] = (),
    wait_days: int = 0,
    site_url: str = "",
    coverage: dict[str, Any] | None = None,
) -> list[Path]:
    """sites：各会议 build 生成的数据。promise：README 里承诺短语的正则，用来做荧光笔标记。

    coverage：data/coverage.json，各会议的官方录用数，用来在关于页写覆盖率。

    upcoming：已配置但还没到展示时间的会议，在对应年份里列出上线日期。
    """
    upcoming = list(upcoming)
    years = years_of(sites, upcoming)
    home = default_year(sites, upcoming)
    promise = promise or re.compile(r"coming soon|will be \w+", re.IGNORECASE)
    strings = json.loads((WEB_DIR / "i18n.json").read_text(encoding="utf-8"))
    checked = max(
        (r["checked_at"] for s in sites for r in s["rows"]),
        default=max(s["built_on"] for s in sites),
    )
    today = max(s["built_on"] for s in sites)
    events = all_events(sites)
    numbers = coverage_numbers(sites, coverage or {})
    written = []
    for lang in LANGS:
        t = strings[lang]
        folder = out_dir if lang == "en" else out_dir / lang
        folder.mkdir(parents=True, exist_ok=True)
        root = "" if lang == "en" else "../"
        script = f'<script src="{root}static/app.js"></script>'
        pages = [
            ("index.html", t["title_index"], year_content(home, sites, upcoming, t, wait_days), "")
        ]
        pages += [
            (
                year_page(y),
                t["title_year"].format(year=y),
                year_content(y, sites, upcoming, t, wait_days),
                "",
            )
            for y in years
        ]
        pages += [
            (
                f"{s['venue']}.html",
                t["title_venue"].format(venue=s["name"]),
                venue_content(s, t, promise, sites, repo_url),
                script,
            )
            for s in sites
        ]
        pages.append(("about.html", t["title_about"], about_content(lang, numbers), ""))
        pages.append(
            ("changes.html", t["title_changes"], changes_content(events, t, today, root), "")
        )
        for name, title, content, scripts in pages:
            path = folder / name
            path.write_text(
                _page(lang, name, title, content, strings, checked, repo_url, scripts, site_url),
                encoding="utf-8",
            )
            written.append(path)
    shutil.copytree(WEB_DIR / "static", out_dir / "static", dirs_exist_ok=True)
    written += _extras(sites, events, out_dir, strings["en"], site_url, today, pages)
    return written


def _extras(
    sites: list[dict[str, Any]],
    events: list[dict[str, Any]],
    out_dir: Path,
    t: dict[str, Any],
    site_url: str,
    today: str,
    pages: list[tuple[str, str, str, str]],
) -> list[Path]:
    """RSS、sitemap、公开数据、徽章。"""
    files: dict[str, str] = {
        "data/papers.csv": papers_csv(sites),
        **{f"data/{s['venue']}.json": json.dumps(s, ensure_ascii=False) for s in sites},
        **{f"badge/{s['venue']}.json": badge(s) for s in sites},
    }
    if site_url:
        files["feed.xml"] = feed(events, t, site_url, today)
        files["sitemap.xml"] = sitemap(site_url, [name for name, *_ in pages])
        files["robots.txt"] = robots(site_url)
    out = []
    for name, text in files.items():
        path = out_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        out.append(path)
    return out
