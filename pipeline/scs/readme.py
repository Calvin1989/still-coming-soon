"""README 里的统计数字：每天和网站一起重新生成，不会再停在某一天。

README 里 <!-- stats:start --> 和 <!-- stats:end --> 之间的内容由这里生成，手改会被覆盖。
比例的算法和网站首页一样（scs.render_index.rate），两边的数字总是一致的。
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from datetime import date
from typing import Any

from scs.render_index import Upcoming, series_name, series_of, with_repo, year_of
from scs.render_parts import all_rows

START, END = "<!-- stats:start -->", "<!-- stats:end -->"
# "怎样算没兑现"一节里的阈值敏感性表
T_START, T_END = "<!-- thresholds:start -->", "<!-- thresholds:end -->"
# 人工复核后的抽查准确率区块
A_START, A_END = "<!-- audit:start -->", "<!-- audit:end -->"
# Time-to-Release 生存分析区块
R_START, R_END = "<!-- release-time:start -->", "<!-- release-time:end -->"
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
_T_BLOCK = re.compile(re.escape(T_START) + r".*?" + re.escape(T_END), re.DOTALL)
_A_BLOCK = re.compile(re.escape(A_START) + r".*?" + re.escape(A_END), re.DOTALL)
_R_BLOCK = re.compile(re.escape(R_START) + r".*?" + re.escape(R_END), re.DOTALL)
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _pct(n: int, total: int) -> str:
    return f"{100 * n / total:.1f}%" if total else "–"


def _num(n: int) -> str:
    return f"{n:,}"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """比例 k/n 的 95% Wilson 置信区间。样本小、比例接近 0 时比正态近似可靠。"""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    center = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(center - half, 0.0), min(center + half, 1.0)


def _ci(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{100 * lo:.1f}–{100 * hi:.1f}%"


def over_time(f: dict[str, Any]) -> dict[str, Any]:
    """同一个会议最早一届和最近一届的比较（不同会议的构成每年不同，合在一起比没有意义）。

    返回：有两届以上数据的会议数、最早一届更低的会议数、其中置信区间不重叠（差别明显）的会议数，
    以及论文最多的那个会议的逐年比例，用作例子。
    """
    by_series: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for v in f["venues"]:
        if v["with_repo"]:
            by_series[v["series"]].append(v)
    pairs = []
    for editions in by_series.values():
        if len(editions) < 2:
            continue
        editions.sort(key=lambda v: v["year"])
        pairs.append(editions)
    lower = clear = 0
    for editions in pairs:
        first, last = editions[0], editions[-1]
        if first["bad"] / first["with_repo"] < last["bad"] / last["with_repo"]:
            lower += 1
            if (
                wilson(first["bad"], first["with_repo"])[1]
                < wilson(last["bad"], last["with_repo"])[0]
            ):
                clear += 1
    example = max(pairs, key=lambda e: sum(v["with_repo"] for v in e)) if pairs else []
    return {"series": len(pairs), "lower": lower, "clear": clear, "example": example}


def facts(
    sites: list[dict[str, Any]],
    series_order: list[str],
    coverage: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """从各会议的网站数据里算出 README 要用的数字。

    coverage：data/coverage.json，各会议的官方录用数和来源。
    """
    coverage = coverage or {}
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
                "at": site.get("undelivered_at", {}),
                "boundary": site.get("boundary", {}),
                "accepted": coverage.get(site["venue"], {}).get("accepted", 0),
                "source": coverage.get(site["venue"], {}).get("source", ""),
            }
        )
    rank = {s: i for i, s in enumerate(series_order)}
    per_venue.sort(key=lambda v: (rank.get(v["series"], 99), v["year"]))
    known = [v for v in per_venue if v["accepted"]]
    by_series: dict[str, list[float]] = defaultdict(list)
    names: dict[str, str] = {}
    for v in known:
        by_series[v["series"]].append(v["papers"] / v["accepted"])
        names[v["series"]] = v["series_name"]
    lowest = sorted(by_series, key=lambda k: sum(by_series[k]) / len(by_series[k]))[:2]
    return {
        "coverage": (
            sum(v["papers"] for v in known) / sum(v["accepted"] for v in known) if known else 0.0
        ),
        "coverage_range": (
            (
                min(v["papers"] / v["accepted"] for v in known),
                max(v["papers"] / v["accepted"] for v in known),
            )
            if known
            else (0.0, 0.0)
        ),
        "low_coverage": [names[k] for k in lowest],
        "venues": per_venue,
        "by_year": dict(sorted(by_year.items())),
        "papers": sum(v["papers"] for v in per_venue),
        "with_repo": sum(v["with_repo"] for v in per_venue),
        "bad": sum(v["bad"] for v in per_venue),
        "bad_old": sum(v["bad_old"] for v in per_venue),
        "bad_future": sum(v["bad_future"] for v in per_venue),
        "boundary": {
            k: sum(v["boundary"].get(k, 0) for v in per_venue)
            for k in ("external", "survey", "either")
        },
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
        head = "| 会议 | 官方录用 | arXiv 上找到 | 覆盖率 | 给了自己仓库 | 仓库为空 | 只有少量代码 | 仓库已失效 | 未兑现 | 95% 区间 |"
    else:
        head = (
            "| Conference | Accepted (official) | Found on arXiv | Coverage | With their own repository "
            "| Empty | A few lines | Gone | Not delivered | 95% interval |"
        )
    lines = [head, "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    ordered = sorted(
        f["venues"],
        key=lambda v: (-int(v["year"]), v["bad"] / v["with_repo"] if v["with_repo"] else 0),
    )
    for v in ordered:
        c = v["counts"]
        official = f"[{_num(v['accepted'])}]({v['source']})" if v["accepted"] else "–"
        lines.append(
            f"| {v['name']} | {official} | {_num(v['papers'])} | {_pct(v['papers'], v['accepted'])} "
            f"| {_num(v['with_repo'])} | {c['empty']} "
            f"| {c['partial']} | {c['gone']} | {v['bad']} ({_pct(v['bad'], v['with_repo'])}) "
            f"| {_ci(v['bad'], v['with_repo'])} |"
        )
    return "\n".join(lines)


def block(
    sites: list[dict[str, Any]],
    upcoming: list[Upcoming],
    series_order: list[str],
    today: date,
    lang: str,
    corrections: tuple[int, int] = (0, 0),
    coverage: dict[str, dict[str, Any]] | None = None,
    release_obs: list[tuple[int, bool]] | None = None,
) -> str:
    """生成 README 里 stats 标记之间的全部内容。

    corrections：(人工更正总数, 其中来自 issue 的条数)。
    """
    f = facts(sites, series_order, coverage)
    ot = over_time(f)
    lo, hi = f["coverage_range"]
    example = [(v["year"], _pct(v["bad"], v["with_repo"])) for v in ot["example"]]
    n_fix, n_issue = corrections
    n_sites = len(f["venues"])
    series = [v["series_name"] for v in f["venues"]]
    series = list(dict.fromkeys(series))
    years = sorted({v["year"] for v in f["venues"]})
    low, low_range, high, high_range = _spread(f)
    if lang == "zh":
        ex = "、".join(f"{y} 年 {p}" for y, p in example)
        ex_name = ot["example"][0]["series_name"] if example else ""
        if ot["clear"]:
            gap = f"其中 {ot['clear']} 个的差别超出误差范围，其余在误差范围内"
        else:
            gap = "但差别都在误差范围内（95% 置信区间重叠）"
        cov_text = (
            "\n\n这些论文是官方录用论文中在 arXiv 备注里写明了会议名的那部分，"
            f"约占 {100 * f['coverage']:.0f}%（各会议 {100 * lo:.0f}%–{100 * hi:.0f}%，"
            "见下面的详细数字）。没找到的论文情况可能不同，比如愿意在 arXiv 上注明会议的作者"
            "也许更愿意开源，那样下面的未兑现比例会偏低；覆盖率最低的"
            f" {'、'.join(f['low_coverage'])} 受这一点的影响最大。"
            if f["coverage"]
            else ""
        )
        title = (
            "时间久了，比例会降一些。"
            if ot["clear"] * 2 > ot["series"]
            else "时间久了，比例也只降一点。"
        )
        if release_obs:
            from scs import release_time

            km = {r["day"]: r for r in release_time.kaplan_meier(release_obs, (0, 90, 365))}
            cond = {
                r["day"]: r for r in release_time.conditional_release(release_obs, 90, (180, 365))
            }
            waiting = (
                "**大部分代码在开幕前放出，但第 90 天后仍有一批补上。** "
                "按首次代码提交时间追踪同一批仓库（Kaplan-Meier）："
                f"开幕当天已有 {100 * km[0]['rate']:.1f}% 兑现，"
                f"第 90 天升至 {100 * km[90]['rate']:.1f}%，"
                f"第 365 天达 {100 * km[365]['rate']:.1f}%；"
                f"第 90 天仍未兑现的仓库里，有 {100 * cond[180]['rate']:.1f}% "
                f"在第 180 天前补上、{100 * cond[365]['rate']:.1f}% 在第 365 天前补上（见下方曲线）。"
            )
        else:
            waiting = (
                f"**{title}** 同一个会议的最早一届和最近一届相比，{ot['series']} 个会议里有 "
                f"{ot['lower']} 个是最早那届更低，{gap}，例如 {ex_name} {ex}。"
                "会后几个月还没放出来的代码，之后补上的不多。"
                "这是不同届论文之间的比较，不是对同一批论文的跟踪。"
            )
        text = f"""我们在 arXiv 上找到了 {"、".join(series)} 在 {years[0]}–{years[-1]} 年共 {n_sites} 届会议的 **{_num(f["papers"])} 篇录用论文**，其中 **{_num(f["with_repo"])} 篇**给了自己的 GitHub 仓库。{cov_text}

- **{_num(f["bad"])} 个仓库至今没有代码**：要么是空的，要么只有几行，要么已经删了。其中 {_num(f["bad_old"])} 个已经等了一年以上。
- {waiting}
- **大多数论文没说“即将开源”。** 这 {_num(f["bad"])} 篇里只有 {_num(f["bad_future"])} 篇写的是“代码将会公开”，其余的都把链接写成了代码所在的位置。
- **各会议差别很大。** {"、".join(low)} 在 {low_range}；{"、".join(high)} 最高到 {high_range}。

给了自己仓库、但仓库里至今没有代码的比例（{today.isoformat()}，每天自动更新）：

{_rate_table(f, upcoming, series_order, lang)}

每个会议开幕 90 天后才上线，给作者留出整理代码的时间。[网站](https://calvin1989.github.io/still-coming-soon/zh/)上是每天更新的数字，以及背后的每一篇论文。

<details>
<summary>{n_sites} 届会议的详细数字</summary>

{_detail_table(f, lang)}

“官方录用”只算主会（不含 Findings、workshop 等），点数字可以看来源；arXiv 备注里的会议名不总能分清主会和其他 track，所以覆盖率是近似值。“95% 区间”按二项分布计算，只反映随机波动，不包括覆盖率（只看 arXiv 上的论文）和链接抽取带来的偏差。

</details>

人工更正 {n_fix} 条（[`data/overrides.jsonl`](data/overrides.jsonl)），其中 {n_issue} 条来自作者或读者提的 issue。"""
    else:
        ex = ", ".join(f"{p} in {y}" for y, p in example)
        ex_name = ot["example"][0]["series_name"] if example else ""
        if ot["clear"]:
            gap = f"{ot['clear']} of them by more than the margin of error"
        else:
            gap = "all within the margin of error (the 95% intervals overlap)"
        cov_text = (
            "\n\nThese are the accepted papers whose arXiv comment names the conference, "
            f"about {100 * f['coverage']:.0f}% of all accepted papers "
            f"({100 * lo:.0f}% to {100 * hi:.0f}% by conference, see the details below). "
            "The papers we did not find may differ: authors who note the conference on arXiv "
            "may be more willing to release code, which would make the shares below too low. "
            f"This matters most for {' and '.join(f['low_coverage'])}, where coverage is lowest."
            if f["coverage"]
            else ""
        )
        title = (
            "Time helps a little."
            if ot["clear"] * 2 > ot["series"]
            else "Time helps only a little."
        )
        if release_obs:
            from scs import release_time

            km = {r["day"]: r for r in release_time.kaplan_meier(release_obs, (0, 90, 365))}
            cond = {
                r["day"]: r for r in release_time.conditional_release(release_obs, 90, (180, 365))
            }
            waiting = (
                "**Most code arrives by opening day, yet a third of day-90 holdouts "
                "still ship later.** Tracking the same repositories by first code commit "
                f"(Kaplan-Meier): {100 * km[0]['rate']:.1f}% have code by opening day, "
                f"{100 * km[90]['rate']:.1f}% by day 90, and "
                f"{100 * km[365]['rate']:.1f}% by day 365; among those still missing code "
                f"at day 90, {100 * cond[180]['rate']:.1f}% release by day 180 and "
                f"{100 * cond[365]['rate']:.1f}% by day 365 (see curve below)."
            )
        else:
            waiting = (
                f"**{title}** Comparing the earliest and the latest edition of the same conference, "
                f"the earliest is lower at {ot['lower']} of {ot['series']} conferences, {gap}: "
                f"{ex_name} is at {ex}. Code that is not there a few months after the conference "
                "is rarely added later. This compares different editions, not the same papers over time."
            )
        text = f"""We found **{_num(f["papers"])} accepted papers** on arXiv from {n_sites} editions of {", ".join(series[:-1])} and {series[-1]} ({years[0]}–{years[-1]}). **{_num(f["with_repo"])}** of them link a GitHub repository as their own.{cov_text}

- **{_num(f["bad"])} of those repositories still have no code.** They are empty, hold a few lines, or no longer exist. {_num(f["bad_old"])} of them have been waiting for more than a year.
- {waiting}
- **Most of these papers never said “coming soon”.** Only {_num(f["bad_future"])} of the {_num(f["bad"])} say the code *will be* released. The rest print the link as the place where the code is.
- **Conferences differ a lot.** {", ".join(low[:-1])} and {low[-1]} stay between {low_range.replace("–", " and ")}. {", ".join(high[:-1])} and {high[-1]} reach {high_range.replace("–", " to ")}.

Share of papers whose own repository still has no code, as of {today.isoformat()} (updated daily):

{_rate_table(f, upcoming, series_order, lang)}

Conferences appear on the site 90 days after they open, so authors have time to tidy up. The [website](https://calvin1989.github.io/still-coming-soon/) has the live numbers and every paper behind them.

<details>
<summary>All {n_sites} conferences in detail</summary>

{_detail_table(f, lang)}

"Accepted (official)" counts the main conference only (no Findings or workshops); each number links to its source. arXiv comments do not always tell the main conference from other tracks, so coverage is approximate. The 95% interval is a binomial (Wilson) interval. It covers random variation only, not the bias from looking at arXiv papers only or from errors in finding the links.

</details>

Corrections by hand: {n_fix} (in [`data/overrides.jsonl`](data/overrides.jsonl)), {n_issue} of them from issues opened by authors or readers."""
    return f"{START}\n{text}\n{END}"


def threshold_block(sites: list[dict[str, Any]], lang: str, current: int = 5000) -> str:
    """阈值敏感性表：代码量阈值换成 1 KB / 5 KB / 20 KB 时的未兑现比例，按会议年份和合计。"""
    f = facts(sites, SERIES_ORDER)
    thresholds = sorted({int(t) for v in f["venues"] for t in v["at"]})
    by_year: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    totals: dict[str, int] = defaultdict(int)
    for v in f["venues"]:
        totals[v["year"]] += v["with_repo"]
        for t, n in v["at"].items():
            by_year[v["year"]][int(t)] += n
    years = sorted(by_year)

    def label(t: int) -> str:
        kb = f"{t // 1000} KB"
        if t != current:
            return kb
        return f"{kb}（采用）" if lang == "zh" else f"{kb} (used)"

    head = "| 会议年份 |" if lang == "zh" else "| Conference year |"
    lines = [
        head + "".join(f" {label(t)} |" for t in thresholds),
        "|---|" + "---:|" * len(thresholds),
    ]
    for y in years:
        lines.append(
            f"| {y} |" + "".join(f" {_pct(by_year[y][t], totals[y])} |" for t in thresholds)
        )
    all_n = sum(totals.values())
    total = "合计" if lang == "zh" else "All"
    lines.append(
        f"| **{total}** |"
        + "".join(f" **{_pct(sum(by_year[y][t] for y in years), all_n)}** |" for t in thresholds)
    )
    if lang == "zh":
        intro = "把“已开源”的代码量阈值换成别的值，未兑现比例的变化（每天自动更新）："
    else:
        intro = "How the share not delivered changes with the code-size threshold (updated daily):"
    note = ""
    b = f["boundary"]
    if b["either"]:
        bad, ext, survey, either = f["bad"], b["external"], b["survey"], b["either"]
        if lang == "zh":
            if survey:
                note = (
                    f"\n\n另外，当前未兑现的 {_num(bad)} 篇里，有 {_num(ext)} 篇的仓库 README "
                    f"附有外部下载链接（Hugging Face、网盘、Zenodo 等），{_num(survey)} 篇是综述或"
                    f"论文列表仓库（合计去重 {_num(either)} 篇）；把这两类排除在外后，"
                    f"整体未兑现比例从 {_pct(bad, all_n)} 降为 {_pct(bad - either, all_n)}。"
                )
            else:
                note = (
                    f"\n\n另外，当前未兑现的 {_num(bad)} 篇里，仍有 {_num(ext)} 篇的仓库 README "
                    f"既写了即将开源、又附有外部下载链接（Hugging Face、网盘、Zenodo 等）；"
                    f"把它们排除在外后，整体未兑现比例从 {_pct(bad, all_n)} 降为 "
                    f"{_pct(bad - either, all_n)}。"
                )
        else:
            if survey:
                note = (
                    f"\n\nIn addition, among the {_num(bad)} undelivered repositories, "
                    f"{_num(ext)} link external downloads in their README (Hugging Face, "
                    f"cloud drives, Zenodo, etc.) and {_num(survey)} are survey or paper-list "
                    f"repositories ({_num(either)} unique in total); excluding both lowers the "
                    f"overall undelivered share from {_pct(bad, all_n)} to "
                    f"{_pct(bad - either, all_n)}."
                )
            else:
                note = (
                    f"\n\nIn addition, among the {_num(bad)} undelivered repositories, "
                    f"{_num(ext)} still combine a pending-code promise with external download "
                    f"links in their README (Hugging Face, cloud drives, Zenodo, etc.); "
                    f"excluding them lowers the overall undelivered share from "
                    f"{_pct(bad, all_n)} to {_pct(bad - either, all_n)}."
                )
    return f"{T_START}\n{intro}\n\n" + "\n".join(lines) + note + f"\n{T_END}"


def _ci_pct(pair: tuple[int, int], lang: str) -> str:
    k, n = pair
    if not n:
        return "–"
    lo, hi = wilson(k, n)
    if lang == "zh":
        return f"{k}/{n} = {100 * k / n:.0f}%（95% 区间 {100 * lo:.0f}–{100 * hi:.0f}%）"
    return f"{k}/{n} = {100 * k / n:.0f}% (95% CI {100 * lo:.0f}–{100 * hi:.0f}%)"


def audit_block(s: dict[str, Any], lang: str) -> str:
    """生成 README 里 audit 标记之间的抽查准确率区块。

    优先展示修复后独立 holdout + 作者盲标（s["blind"]）；否则在 verify.csv 全部核完时输出基线结果。
    """
    prec = _ci_pct(s["precision"], lang)
    rec = _ci_pct(s["recall"], lang)
    ppv = _ci_pct(s["flagged_ppv"], lang)
    ppv_same = _ci_pct(s["flagged_ppv_same_repo"], lang)
    blind = s.get("blind")
    if blind and blind.get("n"):
        bn = blind["n"]
        repo_ag = f"{blind['repo_agree']}/{bn} = {100 * blind['repo_agree'] / bn:.1f}%"
        st_ag = f"{blind['status_agree']}/{bn} = {100 * blind['status_agree'] / bn:.1f}%"
        kappa = "–" if blind["status_kappa"] is None else f"{blind['status_kappa']:.3f}"
        label = s.get("label") or "2026-12-20"
        if lang == "zh":
            text = (
                f"抽查结果（{label} 修复后独立 holdout，[`data/audit/`](data/audit/)："
                f"`holdout_20261220.csv` 共 {s['sample_done']} 篇，与 2026-12-17 基线零重叠；"
                f"作者通过离线盲标页独立复核 `holdout_blind_20.csv` {bn} 篇 — "
                f"仓库判定一致 {repo_ag}，未兑现判定一致 {st_ag}，Cohen's κ = {kappa}）：\n\n"
                f"- 链接抽取准确率（`random` 层）：{prec}\n"
                f"- 链接抽取召回率（`random` 层）：{rec}\n"
                f"- `flagged` 层真阳性率（含找错仓库）：{ppv}；仅同仓库：{ppv_same}\n\n"
                "注：修复前基线（2026-12-17 `sample.csv`）的 `flagged` 真阳性率为 "
                "61/80 = 76%（95% 区间 66–84%），经 `DESIGN.md` 第 24–29 节修复后已升至"
                "上述水平。全量 200 篇由 LLM 读取一手论文与实时仓库盲标完成，并经作者本人 "
                f"{bn} 篇盲标交叉核验；分歧复核明细见 [`data/audit/README.md`](data/audit/README.md)。"
            )
        else:
            text = (
                f"Audit results ({label} post-fix independent holdout, "
                f"[`data/audit/`](data/audit/): {s['sample_done']} papers in "
                "`holdout_20261220.csv`, disjoint from the 2026-12-17 baseline; cross-checked "
                f"by the author blindly labeling {bn} rows in `holdout_blind_20.csv` — "
                f"{repo_ag} repo agreement, {st_ag} undelivered agreement, "
                f"Cohen's κ = {kappa}):\n\n"
                f"- Link extraction precision (`random` stratum): {prec}\n"
                f"- Link extraction recall (`random` stratum): {rec}\n"
                f"- Flagged true-positive rate (incl. wrong repo): {ppv}; same repo only: {ppv_same}\n\n"
                "Note: up from the pre-fix 2026-12-17 baseline (`sample.csv`: "
                "61/80 = 76%, 95% CI 66–84%) following the fixes in `DESIGN.md` Sections 24–29. "
                "The full 200-paper pass was LLM-assisted against primary sources and live repos, "
                f"cross-checked with {bn} human blind labels; adjudication notes are in "
                "[`data/audit/README.md`](data/audit/README.md)."
            )
        return f"{A_START}\n{text}\n{A_END}"

    v = s["verify"]
    if not v["total"] or v["done"] < v["total"]:
        return f"{A_START}\n{A_END}"
    if lang == "zh":
        text = (
            f"抽查结果（2026-12-17 基线，[`data/audit/`](data/audit/)：{s['sample_done']} 篇"
            f"独立初标，对 `verify.csv` {v['done']}/{v['total']} 篇逐一拉取论文原文与最新 "
            f"GitHub 仓库复核，一致 {v['ok']}、更正 {v['wrong']}）：\n\n"
            f"- 链接抽取准确率（`random` 层）：{prec}\n"
            f"- 链接抽取召回率（`random` 层）：{rec}\n"
            f"- `flagged` 层真阳性率（含找错仓库）：{ppv}；仅同仓库：{ppv_same}\n\n"
            "注：初标与复核均由 LLM 读取一手论文与实时仓库完成，欢迎作者与读者继续"
            "复查纠错；随后修复了漏检与分类问题（见 `DESIGN.md` 第 24–25 节），"
            "修复后的独立新样本抽查待补。"
        )
    else:
        text = (
            f"Audit results (2026-12-17 baseline, [`data/audit/`](data/audit/): "
            f"{s['sample_done']} first-pass labels, {v['done']}/{v['total']} rows in "
            f"`verify.csv` re-checked against live arXiv full text and GitHub repositories — "
            f"{v['ok']} confirmed, {v['wrong']} corrected):\n\n"
            f"- Link extraction precision (`random` stratum): {prec}\n"
            f"- Link extraction recall (`random` stratum): {rec}\n"
            f"- Flagged true-positive rate (incl. wrong repo): {ppv}; same repo only: {ppv_same}\n\n"
            "Note: both passes were performed by LLMs inspecting primary sources (paper text "
            "and live repos); corrections from authors and readers are welcome. Several "
            "extraction and classification bugs found in this audit have since been fixed "
            "(see `DESIGN.md` Sections 24–25); a fresh post-fix holdout audit is pending."
        )
    return f"{A_START}\n{text}\n{A_END}"


def release_time_block(
    observations: list[tuple[int, bool]],
    lang: str,
    svg_path: str = "",
    groups: dict[str, list[tuple[int, bool]]] | None = None,
) -> str:
    """生成 README 里的 Time-to-Release Kaplan-Meier 生存分析区块（含分领域对比与方法注记）。"""
    if not observations:
        return f"{R_START}\n{R_END}"
    from scs import release_time

    n_total = len(observations)
    n_rel = sum(1 for _, rel in observations if rel)
    horizons = (0, 30, 90, 180, 365)
    km = release_time.kaplan_meier(observations, horizons=horizons)
    cond = release_time.conditional_release(observations, 90, (180, 365))
    img = (
        f'<p align="center"><img src="{svg_path}" width="720" '
        f'alt="Kaplan-Meier cumulative code release curve"></p>\n\n'
        if svg_path
        else ""
    )
    tier_rows: list[str] = []
    if groups:
        for key, en_name, zh_name, _ in release_time.TIERS:
            g_obs = groups.get(key)
            if not g_obs:
                continue
            g_km = {r["day"]: r for r in release_time.kaplan_meier(g_obs, (0, 90, 365))}
            g_cond = {r["day"]: r for r in release_time.conditional_release(g_obs, 90, (365,))}
            label = zh_name if lang == "zh" else en_name
            tier_rows.append(
                f"| {label} | {_num(len(g_obs))} | {100 * g_km[0]['rate']:.1f}% | "
                f"{100 * g_km[90]['rate']:.1f}% | {100 * g_km[365]['rate']:.1f}% | "
                f"{100 * g_cond[365]['rate']:.1f}% |"
            )
    if lang == "zh":
        rows = []
        for r in km:
            label = "开幕当天或之前" if r["day"] == 0 else f"开幕后 {r['day']} 天"
            rows.append(
                f"| {label} | {100 * r['rate']:.1f}% | {100 * r['lo']:.1f}–{100 * r['hi']:.1f}% "
                f"| {_num(r['at_risk'])} |"
            )
        c_parts = [f"第 {r['day']} 天 {100 * r['rate']:.1f}%" for r in cond]
        c_line = (
            f"\n\n开幕后第 90 天仍未兑现的仓库中：{'、'.join(c_parts)} 兑现。" if c_parts else ""
        )
        t_block = (
            "\n\n分领域对比：\n\n"
            "| 领域 | 仓库数 | 开幕当天 | 第 90 天 | 第 365 天 | 第 90 天未交→365 天补交 |\n"
            "|---|---:|---:|---:|---:|---:|\n" + "\n".join(tier_rows)
            if tier_rows
            else ""
        )
        caveat = (
            "\n\n注：首次代码日期取自 Git 提交时间（commit date），而非仓库转为公开的时间；"
            "若作者会前在私有仓库开发、会后才设为公开，仍会被计入“开幕当天或之前”，"
            "因此开幕当天兑现率是实际公开率的上界。"
        )
        text = (
            f"{img}"
            f"基于 **{_num(n_total)} 个仓库**（已兑现 {_num(n_rel)}，右删失未兑现 "
            f"{_num(n_total - n_rel)}）的首次代码提交日期（Kaplan-Meier 估计）：\n\n"
            "| 时间点 | 累积兑现率 | 95% 区间 | 风险集 |\n"
            "|---|---:|---:|---:|\n" + "\n".join(rows) + c_line + t_block + caveat
        )
    else:
        rows = []
        for r in km:
            label = "Opening day or earlier" if r["day"] == 0 else f"Day {r['day']}"
            rows.append(
                f"| {label} | {100 * r['rate']:.1f}% | {100 * r['lo']:.1f}–{100 * r['hi']:.1f}% "
                f"| {_num(r['at_risk'])} |"
            )
        c_parts = [f"{100 * r['rate']:.1f}% by day {r['day']}" for r in cond]
        c_line = (
            f"\n\nAmong repositories still missing code at day 90: {', '.join(c_parts)}."
            if c_parts
            else ""
        )
        t_block = (
            "\n\nBy research area:\n\n"
            "| Area | Repos | Opening day | Day 90 | Day 365 | Day 90→365 released |\n"
            "|---|---:|---:|---:|---:|---:|\n" + "\n".join(tier_rows)
            if tier_rows
            else ""
        )
        caveat = (
            "\n\nNote: first code dates come from git commit dates, not when a repository "
            "was switched from private to public; repositories developed privately before the "
            "conference and opened later still count as opening day or earlier, so the "
            "opening-day share is an upper bound on true public availability."
        )
        text = (
            f"{img}"
            f"Based on **{_num(n_total)} repositories** ({_num(n_rel)} released, "
            f"{_num(n_total - n_rel)} right-censored undelivered) with first code-commit dates "
            "(Kaplan-Meier estimate):\n\n"
            "| Horizon | Cumulative released | 95% CI | At risk |\n"
            "|---|---:|---:|---:|\n" + "\n".join(rows) + c_line + t_block + caveat
        )
    return f"{R_START}\n{text}\n{R_END}"


def replace_block(readme: str, new_block: str) -> str:
    """把 README 里对应的区块（按新区块的开始标记判断是哪一个）换成新的。

    找不到标记时报错，免得悄悄什么都没改。
    """
    if new_block.startswith(T_START):
        pattern, start, end = _T_BLOCK, T_START, T_END
    elif new_block.startswith(A_START):
        pattern, start, end = _A_BLOCK, A_START, A_END
    elif new_block.startswith(R_START):
        pattern, start, end = _R_BLOCK, R_START, R_END
    else:
        pattern, start, end = _BLOCK, START, END
    if not pattern.search(readme):
        raise ValueError(f"README 里没有 {start} … {end} 标记")
    return pattern.sub(lambda _: new_block, readme, count=1)
