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
    release_time_section,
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


def _ci_str(pair: tuple[int, int], lang: str) -> str:
    from scs.readme import wilson

    k, n = pair
    if not n:
        return "–"
    lo, hi = wilson(k, n)
    if lang == "zh":
        return f"{k}/{n} = {100 * k / n:.0f}%（95% 区间 {100 * lo:.0f}–{100 * hi:.0f}%）"
    return f"{k}/{n} = {100 * k / n:.0f}% (95% CI {100 * lo:.0f}–{100 * hi:.0f}%)"


def format_audit_note(audit_summary: dict[str, Any] | None, lang: str) -> str:
    """生成关于页的抽查说明 HTML，与 README 的 audit 区块共用同一份数据。"""
    link = '<a href="https://github.com/Calvin1989/still-coming-soon/tree/main/data/audit">data/audit/</a>'
    if not audit_summary:
        if lang == "zh":
            return f"抽查样本与复核记录见 {link}；复核完成后此处自动显示准确率与真阳性率。"
        return (
            f"Audit samples and verification records live in {link}; precision, recall, and "
            "flagged true-positive rates appear here once verification completes."
        )
    prec = _ci_str(audit_summary["precision"], lang)
    rec = _ci_str(audit_summary["recall"], lang)
    ppv = _ci_str(audit_summary["flagged_ppv"], lang)
    ppv_same = _ci_str(audit_summary["flagged_ppv_same_repo"], lang)
    blind = audit_summary.get("blind")
    if blind and blind.get("n"):
        bn = blind["n"]
        repo_ag = f"{blind['repo_agree']}/{bn} = {100 * blind['repo_agree'] / bn:.1f}%"
        st_ag = f"{blind['status_agree']}/{bn} = {100 * blind['status_agree'] / bn:.1f}%"
        kappa = "–" if blind["status_kappa"] is None else f"{blind['status_kappa']:.3f}"
        label = audit_summary.get("label") or "2026-12-20"
        if lang == "zh":
            return (
                f"{label} 修复后独立 holdout 抽查（{link}；"
                f"<code>holdout_20261220.csv</code> {audit_summary['sample_done']} 篇，与 "
                f"2026-12-17 基线零重叠；作者通过离线盲标页独立复核 "
                f"<code>holdout_blind_20.csv</code> {bn} 篇，仓库一致 {repo_ag}，"
                f"未兑现判定一致 {st_ag}，Cohen&rsquo;s &kappa; = {kappa}）："
                f"链接抽取准确率 {prec}，召回率 {rec}，<code>flagged</code> 层真阳性率 "
                f"{ppv}（仅同仓库 {ppv_same}；较修复前基线 61/80 = 76% 显著提升）。"
                "注：全量 200 篇由 LLM 读取一手论文与实时仓库盲标完成，并经作者本人 "
                f"{bn} 篇盲标交叉核验。"
            )
        return (
            f"In a {audit_summary['sample_done']}-paper post-fix independent holdout audit on "
            f"{label} ({link}; <code>holdout_20261220.csv</code>, disjoint from the 2026-12-17 "
            f"baseline; cross-checked by the author blindly labeling {bn} rows in "
            f"<code>holdout_blind_20.csv</code> — {repo_ag} repo agreement, {st_ag} undelivered "
            f"agreement, Cohen&rsquo;s &kappa; = {kappa}), link extraction precision was {prec}, "
            f"recall was {rec}, and the flagged true-positive rate was {ppv} "
            f"(same repo only: {ppv_same}; up from the pre-fix 61/80 = 76% baseline). "
            "The full 200-paper pass was LLM-assisted against primary sources and "
            f"cross-checked with {bn} human blind labels."
        )
    v = audit_summary.get("verify", {})
    if not v.get("total") or v.get("done", 0) < v.get("total", 0):
        if lang == "zh":
            return f"抽查样本与复核记录见 {link}；复核完成后此处自动显示准确率与真阳性率。"
        return (
            f"Audit samples and verification records live in {link}; precision, recall, and "
            "flagged true-positive rates appear here once verification completes."
        )
    if lang == "zh":
        return (
            f"2026-12-17 的 {audit_summary['sample_done']} 篇基线抽查（{link}；"
            f"<code>verify.csv</code> {v['done']}/{v['total']} 条已对照实时论文原文与 "
            f"GitHub 仓库复核，一致 {v['ok']}、更正 {v['wrong']}）："
            f"链接抽取准确率 {prec}，召回率 {rec}，<code>flagged</code> 层真阳性率 "
            f"{ppv}（仅同仓库 {ppv_same}）。"
            "两遍核查均由 LLM 读取一手来源完成；抽查发现的共性问题已修复，"
            "修复后的独立新样本抽查待补。"
        )
    return (
        f"In a {audit_summary['sample_done']}-paper baseline audit on 2026-12-17 ({link}; "
        f"{v['done']}/{v['total']} rows in <code>verify.csv</code> re-checked against live "
        f"arXiv text and GitHub repositories, {v['ok']} confirmed and {v['wrong']} corrected), "
        f"link extraction precision was {prec}, recall was {rec}, and the flagged true-positive "
        f"rate was {ppv} (same repo only: {ppv_same}). "
        "Both passes were performed by LLMs inspecting primary sources; fixes for the common "
        "failure modes found have since landed, and a fresh post-fix holdout audit is pending."
    )


def about_content(lang: str, numbers: dict[str, str] | None = None) -> str:
    """关于页。模板里的 {{coverage}}、{{audit_note}} 这类占位符换成实际内容。"""
    text = (WEB_DIR / "templates" / f"about.{lang}.html").read_text(encoding="utf-8")
    merged = {"audit_note": format_audit_note(None, lang), **(numbers or {})}
    for key, value in merged.items():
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
    release_obs: list[tuple[int, bool]] | None = None,
    release_groups: dict[str, list[tuple[int, bool]]] | None = None,
    release_dates: dict[tuple[str, str], str] | None = None,
    audit_summary: dict[str, Any] | None = None,
) -> list[Path]:
    """sites：各会议 build 生成的数据。promise：README 里承诺短语的正则，用来做荧光笔标记。

    coverage：data/coverage.json，各会议的官方录用数，用来在关于页写覆盖率。
    upcoming：已配置但还没到展示时间的会议，在对应年份里列出上线日期。
    release_obs / release_groups：Time-to-Release 生存分析观测值与分领域分组。
    release_dates：{(venue, repo_lower): first_code_date}，写入公开 papers.csv。
    audit_summary：抽查汇总字典，自动填入关于页。
    """
    from scs import release_time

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
    shutil.copytree(WEB_DIR / "static", out_dir / "static", dirs_exist_ok=True)
    for lang in LANGS:
        t = strings[lang]
        folder = out_dir if lang == "en" else out_dir / lang
        folder.mkdir(parents=True, exist_ok=True)
        root = "" if lang == "en" else "../"
        script = f'<script src="{root}static/app.js"></script>'
        rt_section = ""
        if release_obs:
            svg_path = out_dir / "static" / f"release-time.{lang}.svg"
            svg_path.parent.mkdir(parents=True, exist_ok=True)
            svg_path.write_text(
                release_time.render_svg(release_obs, lang=lang, groups=release_groups),
                encoding="utf-8",
            )
            written.append(svg_path)
            rt_section = release_time_section(release_obs, release_groups, lang, root, t)
        lang_numbers = {**numbers, "audit_note": format_audit_note(audit_summary, lang)}
        pages = [
            (
                "index.html",
                t["title_index"],
                year_content(home, sites, upcoming, t, wait_days, release_section=rt_section),
                "",
            )
        ]
        pages += [
            (
                year_page(y),
                t["title_year"].format(year=y),
                year_content(y, sites, upcoming, t, wait_days, release_section=rt_section),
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
        pages.append(("about.html", t["title_about"], about_content(lang, lang_numbers), ""))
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
    written += _extras(sites, events, out_dir, strings["en"], site_url, today, pages, release_dates)
    return written


def _extras(
    sites: list[dict[str, Any]],
    events: list[dict[str, Any]],
    out_dir: Path,
    t: dict[str, Any],
    site_url: str,
    today: str,
    pages: list[tuple[str, str, str, str]],
    release_dates: dict[tuple[str, str], str] | None = None,
) -> list[Path]:
    """RSS、sitemap、公开数据、徽章。"""
    files: dict[str, str] = {
        "data/papers.csv": papers_csv(sites, release_dates=release_dates),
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
