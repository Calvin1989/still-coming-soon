"""README 里的统计数字：每天和网站一起重新生成，不会再停在某一天。

README 里 <!-- stats:start --> 和 <!-- stats:end --> 之间的内容由这里生成，手改会被覆盖。
比例的算法和网站首页一样（scs.render_index.rate），两边的数字总是一致的。
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from typing import Any

from scs.render_index import Upcoming, series_name, series_of, with_repo, year_of
from scs.render_parts import all_rows

START, END = "<!-- stats:start -->", "<!-- stats:end -->"
# 比例表里会议的顺序；不在这里的新会议排在最后
SERIES_ORDER = [
    "neurips",
    "iclr",
    "icml",
    "cvpr",
    "iccv",
    "eccv",
    "acl",
    "emnlp",
    "aaai",
    "ijcai",
    "acmmm",
]
_BLOCK = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _pct(n: int, total: int) -> str:
    return f"{100 * n / total:.1f}%" if total else "–"


def _num(n: int) -> str:
    return f"{n:,}"


def facts(sites: list[dict[str, Any]], series_order: list[str]) -> dict[str, Any]:
    """从各会议的网站数据里算出 README 要用的数字。"""
    per_venue = []
    by_year: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for site in sites:
        rows = with_repo(all_rows(site))
        bad = [r for r in rows if r["status"] in ("empty", "partial", "gone")]
        year = year_of(site)
        by_year[year][0] += len(bad)
        by_year[year][1] += len(rows)
        per_venue.append(
            {
                "key": site["venue"],
                "series": series_of(site["venue"]),
                "series_name": series_name(site["name"]),
                "name": site["name"],
                "year": year,
                "papers": site["papers"],
                "with_repo": len(rows),
                "counts": site["counts"],
                "bad": len(bad),
                "bad_old": sum(1 for r in bad if r["promised_days"] >= 365),
                "bad_future": sum(1 for r in bad if r.get("future")),
            }
        )
    rank = {s: i for i, s in enumerate(series_order)}
    per_venue.sort(key=lambda v: (rank.get(v["series"], 99), v["year"]))
    return {
        "venues": per_venue,
        "by_year": dict(sorted(by_year.items())),
        "papers": sum(v["papers"] for v in per_venue),
        "with_repo": sum(v["with_repo"] for v in per_venue),
        "bad": sum(v["bad"] for v in per_venue),
        "bad_old": sum(v["bad_old"] for v in per_venue),
        "bad_future": sum(v["bad_future"] for v in per_venue),
    }


def _spread(f: dict[str, Any]) -> tuple[list[str], str, list[str], str]:
    """各会议差别：平均比例最低的三个会议和它们的范围，最高的五个会议和它们各自最高值的范围。"""
    rates: dict[str, list[float]] = defaultdict(list)
    names = {}
    for v in f["venues"]:
        if v["with_repo"]:
            rates[v["series"]].append(v["bad"] / v["with_repo"])
            names[v["series"]] = v["series_name"]
    order = sorted(rates, key=lambda s: sum(rates[s]) / len(rates[s]))
    low, high = order[:3], order[-5:]
    low_range = (
        f"{100 * min(min(rates[s]) for s in low):.0f}%–{100 * max(max(rates[s]) for s in low):.0f}%"
    )
    peaks = [max(rates[s]) for s in high]
    high_range = f"{100 * min(peaks):.0f}%–{100 * max(peaks):.0f}%"
    return [names[s] for s in low], low_range, [names[s] for s in high], high_range


def _shown_from(d: str, lang: str) -> str:
    day = date.fromisoformat(d)
    return (
        f"{day.month} 月 {day.day} 日上线"
        if lang == "zh"
        else f"from {_MONTHS[day.month - 1]} {day.day}"
    )


def _rate_table(
    f: dict[str, Any], upcoming: list[Upcoming], series_order: list[str], lang: str
) -> str:
    years = sorted({v["year"] for v in f["venues"]})  # 只列已经有数据的年份
    cell: dict[tuple[str, str], str] = {}
    names: dict[str, str] = {}
    for v in f["venues"]:
        cell[v["series"], v["year"]] = _pct(v["bad"], v["with_repo"])
        names[v["series"]] = v["series_name"]
    for u in upcoming:
        if u.year not in years:
            continue
        cell.setdefault((series_of(u.venue), u.year), _shown_from(u.shown_from, lang))
        names.setdefault(series_of(u.venue), series_name(u.name))
    head = "| 会议 |" if lang == "zh" else "| |"
    lines = [head + "".join(f" {y} |" for y in years), "|---|" + "---:|" * len(years)]
    for s in [s for s in series_order if s in names] + sorted(set(names) - set(series_order)):
        lines.append(f"| {names[s]} |" + "".join(f" {cell.get((s, y), '–')} |" for y in years))
    total = "合计" if lang == "zh" else "All"
    lines.append(
        f"| **{total}** |"
        + "".join(
            f" **{_pct(*f['by_year'][y])}** |" if y in f["by_year"] else " – |" for y in years
        )
    )
    return "\n".join(lines)


def _detail_table(f: dict[str, Any], lang: str) -> str:
    if lang == "zh":
        head = "| 会议 | arXiv 上的录用论文 | 给了自己仓库 | 仓库为空 | 只有少量代码 | 仓库已失效 | 未兑现 |"
    else:
        head = (
            "| Conference | Accepted papers on arXiv | With their own repository "
            "| Empty | A few lines | Gone | Not delivered |"
        )
    lines = [head, "|---|---:|---:|---:|---:|---:|---:|"]
    ordered = sorted(
        f["venues"],
        key=lambda v: (-int(v["year"]), v["bad"] / v["with_repo"] if v["with_repo"] else 0),
    )
    for v in ordered:
        c = v["counts"]
        lines.append(
            f"| {v['name']} | {_num(v['papers'])} | {_num(v['with_repo'])} | {c['empty']} "
            f"| {c['partial']} | {c['gone']} | {v['bad']} ({_pct(v['bad'], v['with_repo'])}) |"
        )
    return "\n".join(lines)


def block(
    sites: list[dict[str, Any]],
    upcoming: list[Upcoming],
    series_order: list[str],
    today: date,
    lang: str,
) -> str:
    """生成 README 里 stats 标记之间的全部内容。"""
    f = facts(sites, series_order)
    n_sites = len(f["venues"])
    series = [v["series_name"] for v in f["venues"]]
    series = list(dict.fromkeys(series))
    years = sorted({v["year"] for v in f["venues"]})
    low, low_range, high, high_range = _spread(f)
    by_year = [(y, _pct(*f["by_year"][y])) for y in years]
    if lang == "zh":
        year_text = "，".join(
            f"{y} 年的会议 {p}" if i == 0 else f"{y} 年的 {p}" for i, (y, p) in enumerate(by_year)
        )
        text = f"""我们在 arXiv 上找到了 {"、".join(series)} 在 {years[0]}–{years[-1]} 年共 {n_sites} 届会议的 **{_num(f["papers"])} 篇录用论文**，其中 **{_num(f["with_repo"])} 篇**给了自己的 GitHub 仓库。

- **{_num(f["bad"])} 个仓库至今没有代码**：要么是空的，要么只有几行，要么已经删了。其中 {_num(f["bad_old"])} 个已经等了一年以上。
- **再等也不会有。** 未兑现的比例：{year_text}。会后几个月还没放出来的代码，之后基本也不会放了。
- **大多数论文没说“即将开源”。** 这 {_num(f["bad"])} 篇里只有 {_num(f["bad_future"])} 篇写的是“代码将会公开”，其余的都把链接写成了代码所在的位置。
- **各会议差别很大。** {"、".join(low)} 在 {low_range}；{"、".join(high)} 最高到 {high_range}。

给了自己仓库、但仓库里至今没有代码的比例（{today.isoformat()}，每天自动更新）：

{_rate_table(f, upcoming, series_order, lang)}

每个会议开幕 90 天后才上线，给作者留出整理代码的时间。[网站](https://calvin1989.github.io/still-coming-soon/zh/)上是每天更新的数字，以及背后的每一篇论文。

<details>
<summary>{n_sites} 届会议的详细数字</summary>

{_detail_table(f, lang)}

</details>"""
    else:
        year_text = ", ".join(f"{p} for {y}" for y, p in by_year)
        text = f"""We found **{_num(f["papers"])} accepted papers** on arXiv from {n_sites} editions of {", ".join(series[:-1])} and {series[-1]} ({years[0]}–{years[-1]}). **{_num(f["with_repo"])}** of them link a GitHub repository as their own.

- **{_num(f["bad"])} of those repositories still have no code.** They are empty, hold a few lines, or no longer exist. {_num(f["bad_old"])} of them have been waiting for more than a year.
- **Waiting longer does not help.** Share not delivered by conference year: {year_text}. Code that is not there a few months after the conference rarely shows up later.
- **Most of these papers never said “coming soon”.** Only {_num(f["bad_future"])} of the {_num(f["bad"])} say the code *will be* released. The rest print the link as the place where the code is.
- **Conferences differ a lot.** {", ".join(low[:-1])} and {low[-1]} stay between {low_range.replace("–", " and ")}. {", ".join(high[:-1])} and {high[-1]} reach {high_range.replace("–", " to ")}.

Share of papers whose own repository still has no code, as of {today.isoformat()} (updated daily):

{_rate_table(f, upcoming, series_order, lang)}

Conferences appear on the site 90 days after they open, so authors have time to tidy up. The [website](https://calvin1989.github.io/still-coming-soon/) has the live numbers and every paper behind them.

<details>
<summary>All {n_sites} conferences in detail</summary>

{_detail_table(f, lang)}

</details>"""
    return f"{START}\n{text}\n{END}"


def replace_block(readme: str, new_block: str) -> str:
    """把 README 里的 stats 区块换成新的。找不到标记时报错，免得悄悄什么都没改。"""
    if not _BLOCK.search(readme):
        raise ValueError(f"README 里没有 {START} … {END} 标记")
    return _BLOCK.sub(lambda _: new_block, readme, count=1)
