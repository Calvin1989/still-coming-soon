"""Time-to-release 生存分析：用 treeless git clone 回溯仓库首次出现代码的提交日期。

只拉提交和目录树元数据（--bare --filter=blob:none），不下载文件内容。
统计逻辑（Kaplan-Meier 累积兑现率、Greenwood 置信区间、条件兑现率）全部是纯函数。
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from collections import Counter
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import escape
from pathlib import Path
from typing import Any

from scs import store
from scs.classify import classify
from scs.config import Config, ProbeConfig
from scs.models import Status
from scs.probe import _git, _short, ext_of

DEFAULT_HORIZONS = (0, 30, 90, 180, 365)


def parse_first_code_commit(
    git_log_output: str,
    code_extensions: frozenset[str],
) -> tuple[str, str]:
    """解析 `git log --first-parent --reverse --no-renames --name-only --diff-filter=A`。

    返回 (首次提交日期, 首次新增代码文件日期)，均为 YYYY-MM-DD；没有则返回空字符串。
    """
    first_commit = ""
    first_code = ""
    current_date = ""
    for raw in git_log_output.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("COMMIT "):
            current_date = line.removeprefix("COMMIT ").strip()[:10]
            if not first_commit and current_date:
                first_commit = current_date
            continue
        if current_date and not first_code and ext_of(line) in code_extensions:
            first_code = current_date
            break
    return first_commit, first_code


def days_since_conference(conference_date: str, event_date: str) -> int:
    """事件日期相对会议开幕日的天数（开幕前为负数）。"""
    return (date.fromisoformat(event_date[:10]) - date.fromisoformat(conference_date[:10])).days


def kaplan_meier(
    observations: Iterable[tuple[int, bool]],
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
    z: float = 1.96,
) -> list[dict[str, Any]]:
    """计算 Kaplan-Meier 累积兑现率 F(h) = 1 - S(h) 及 Greenwood 95% 置信区间。

    observations: (days, released)
      - released=True: days 为首次代码提交相对开幕日的天数（可 <= 0）
      - released=False: days 为右删失的随访天数（>= 0）
    """
    obs = list(observations)
    n_total = len(obs)
    if not n_total:
        return [{"day": h, "rate": 0.0, "lo": 0.0, "hi": 0.0, "at_risk": 0} for h in horizons]

    events: Counter[int] = Counter()
    censor: Counter[int] = Counter()
    for t, released in obs:
        if released:
            events[t] += 1
        else:
            censor[t] += 1

    # 开幕当天及以前已放出的仓库视为 t=0 初始步
    d0 = sum(cnt for t, cnt in events.items() if t <= 0)
    surv = 1.0
    gw_sum = 0.0
    if d0:
        surv *= (n_total - d0) / n_total
        if n_total > d0:
            gw_sum += d0 / (n_total * (n_total - d0))

    # t > 0 时仍在风险集中的仓库数
    at_risk = n_total - d0 - sum(cnt for t, cnt in censor.items() if t < 0)
    pos_times = sorted({t for t in events if t > 0} | {t for t in censor if t >= 0})

    sorted_h = sorted(horizons)
    out_map: dict[int, dict[str, Any]] = {}
    h_idx = 0

    def _record(day: int) -> None:
        se = surv * math.sqrt(gw_sum) if gw_sum > 0 else 0.0
        rate = 1.0 - surv
        out_map[day] = {
            "day": day,
            "rate": rate,
            "lo": max(0.0, rate - z * se),
            "hi": min(1.0, rate + z * se),
            "at_risk": max(0, at_risk),
        }

    for t in pos_times:
        while h_idx < len(sorted_h) and sorted_h[h_idx] < t:
            _record(sorted_h[h_idx])
            h_idx += 1
        if t == 0:
            at_risk -= censor.get(0, 0)
            continue
        d = events.get(t, 0)
        if d and at_risk > 0:
            surv *= (at_risk - d) / at_risk
            if at_risk > d:
                gw_sum += d / (at_risk * (at_risk - d))
        at_risk -= d + censor.get(t, 0)

    while h_idx < len(sorted_h):
        _record(sorted_h[h_idx])
        h_idx += 1

    return [out_map[h] for h in horizons]


def conditional_release(
    observations: Iterable[tuple[int, bool]],
    start_day: int,
    horizons: tuple[int, ...] = (180, 365),
) -> list[dict[str, Any]]:
    """在第 start_day 天仍未兑现且仍在随访中的仓库里，估计到各时间点的兑现率。"""
    shifted = [(t - start_day, released) for t, released in observations if t > start_day]
    target = tuple(h - start_day for h in horizons if h > start_day)
    if not target:
        return []
    res = kaplan_meier(shifted, horizons=target)
    for item, orig_h in zip(res, (h for h in horizons if h > start_day), strict=True):
        item["day"] = orig_h
    return res


def format_report(
    observations: list[tuple[int, bool]],
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
) -> str:
    """格式化 Time-to-Release 生存分析摘要。"""
    n_total = len(observations)
    n_rel = sum(1 for _, rel in observations if rel)
    km = kaplan_meier(observations, horizons=horizons)
    lines = [
        f"样本：{n_total} 个仓库（已兑现 {n_rel}，右删失未兑现 {n_total - n_rel}）",
        "",
        "累积兑现率（Kaplan-Meier，95% Greenwood 置信区间）：",
    ]
    for row in km:
        label = "开幕当天或之前" if row["day"] == 0 else f"开幕后 {row['day']:>3} 天"
        lines.append(
            f"  {label}：{100 * row['rate']:5.1f}% "
            f"（95% 区间 {100 * row['lo']:.1f}–{100 * row['hi']:.1f}%，风险集 {row['at_risk']}）"
        )
    if any(h > 90 for h in horizons):
        cond = conditional_release(observations, 90, tuple(h for h in horizons if h > 90))
        if cond:
            lines.extend(["", "条件兑现率（开幕后第 90 天仍未兑现的仓库中）："])
            for row in cond:
                lines.append(
                    f"  到第 {row['day']:>3} 天兑现：{100 * row['rate']:5.1f}% "
                    f"（95% 区间 {100 * row['lo']:.1f}–{100 * row['hi']:.1f}%，"
                    f"风险集 {row['at_risk']}）"
                )
    return "\n".join(lines)


def collect_observations(
    cfg: Config,
    data_dir: Path = store.DATA_DIR,
    venues: list[str] | None = None,
    rt_override: dict[str, Path] | None = None,
) -> list[tuple[int, bool]]:
    """从 data/release_times 和 data/snapshots 汇总 (days, released) 观测值。"""
    rt_dir = data_dir / "release_times"
    if venues is None:
        if not rt_dir.exists():
            return []
        venues = sorted(p.stem for p in rt_dir.glob("*.jsonl"))
    rt_override = rt_override or {}
    obs: list[tuple[int, bool]] = []
    for v in venues:
        if v not in cfg.venues or not store.path_for("snapshots", v, data_dir).exists():
            continue
        rt_path = rt_override.get(v, rt_dir / f"{v}.jsonl")
        if not rt_path.exists():
            continue
        vcfg = cfg.venues[v]
        cached = {r["repo"].lower(): r for r in store.read_jsonl(rt_path) if not r.get("error")}
        snaps = {s.repo.lower(): s for s in store.load_snapshots(v, data_dir)}
        for link in store.load_links(v, data_dir):
            snap = snaps.get(link.repo.lower())
            if snap is None:
                continue
            status = classify(snap, cfg.classify).status
            if status == Status.RELEASED:
                rec = cached.get(link.repo.lower())
                if rec and rec.get("first_code"):
                    days = days_since_conference(vcfg.conference_date, rec["first_code"])
                    obs.append((days, True))
            elif status in (Status.EMPTY, Status.PARTIAL, Status.GONE):
                checked = snap.checked_at[:10] or date.today().isoformat()
                days = days_since_conference(vcfg.conference_date, checked)
                obs.append((max(days, 0), False))
    return obs


def render_svg(
    observations: list[tuple[int, bool]],
    lang: str = "en",
    max_day: int = 365,
) -> str:
    """生成零依赖的 Kaplan-Meier 累积兑现曲线 SVG（含 95% Greenwood 置信带与 90 天标记）。"""
    w, h = 720, 300
    ml, mr, mt, mb = 56, 28, 36, 46
    pw, ph = w - ml - mr, h - mt - mb

    def _x(day: int) -> float:
        return ml + (max(0, min(day, max_day)) / max_day) * pw

    def _y(rate: float) -> float:
        return mt + (1.0 - max(0.0, min(rate, 1.0))) * ph

    title = (
        "会议开幕后累积代码兑现率（Kaplan-Meier）"
        if lang == "zh"
        else "Cumulative code release rate after conference opening (Kaplan-Meier)"
    )
    xlab = "距会议开幕天数" if lang == "zh" else "Days since conference opening"
    wait_lbl = "90 天展示门槛" if lang == "zh" else "Day 90 shown"
    empty_lbl = "暂无数据" if lang == "zh" else "No data yet"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{escape(title)}">',
        "<style>",
        "text{font-family:-apple-system,BlinkMacSystemFont,'IBM Plex Sans',"
        "'Segoe UI',sans-serif;fill:#1a1a1a}",
        ".muted{fill:#5c5c5c;font-size:11px}",
        ".title{font-size:14px;font-weight:600}",
        ".note{fill:#b91c1c;font-size:11px;font-weight:500}",
        ".dot-lbl{font-size:11px;font-weight:600}",
        "</style>",
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
        f'<text class="title" x="{ml}" y="22">{escape(title)}</text>',
    ]

    for pct in (0, 25, 50, 75, 100):
        yy = _y(pct / 100.0)
        parts.append(
            f'<line x1="{ml}" y1="{yy:.1f}" x2="{ml + pw}" y2="{yy:.1f}" '
            f'stroke="#e6e6e6" stroke-width="1"/>'
        )
        parts.append(
            f'<text class="muted" x="{ml - 8}" y="{yy + 4:.1f}" text-anchor="end">{pct}%</text>'
        )

    for tick in (0, 90, 180, 270, 365):
        if tick > max_day:
            continue
        xx = _x(tick)
        parts.append(
            f'<text class="muted" x="{xx:.1f}" y="{mt + ph + 18}" text-anchor="middle">'
            f"{tick}</text>"
        )
    parts.append(
        f'<text class="muted" x="{ml + pw / 2:.1f}" y="{h - 10}" text-anchor="middle">'
        f"{escape(xlab)}</text>"
    )

    if 0 < 90 <= max_day:
        x90 = _x(90)
        parts.append(
            f'<line x1="{x90:.1f}" y1="{mt}" x2="{x90:.1f}" y2="{mt + ph}" '
            f'stroke="#b91c1c" stroke-width="1" stroke-dasharray="4,3"/>'
        )
        parts.append(
            f'<text class="note" x="{x90 + 5:.1f}" y="{mt + 13}">{escape(wait_lbl)}</text>'
        )

    if not observations:
        parts.append(
            f'<text class="muted" x="{ml + pw / 2:.1f}" y="{mt + ph / 2:.1f}" '
            f'text-anchor="middle">{escape(empty_lbl)}</text>'
        )
        parts.append("</svg>")
        return "\n".join(parts)

    days = tuple(sorted({0, max_day, *(t for t, rel in observations if rel and 0 < t <= max_day)}))
    km = kaplan_meier(observations, horizons=days)
    # 构建阶梯折线（曲线 + 95% 置信带）
    line_pts: list[tuple[float, float]] = []
    upper_pts: list[tuple[float, float]] = []
    lower_pts: list[tuple[float, float]] = []
    for i, row in enumerate(km):
        xx = _x(row["day"])
        if i:
            prev = km[i - 1]
            line_pts.append((xx, _y(prev["rate"])))
            upper_pts.append((xx, _y(prev["hi"])))
            lower_pts.append((xx, _y(prev["lo"])))
        line_pts.append((xx, _y(row["rate"])))
        upper_pts.append((xx, _y(row["hi"])))
        lower_pts.append((xx, _y(row["lo"])))

    poly = upper_pts + list(reversed(lower_pts))
    poly_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in poly)
    line_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in line_pts)
    parts.append(f'<polygon points="{poly_str}" fill="#1a1a1a" fill-opacity="0.10"/>')
    parts.append(f'<polyline points="{line_str}" fill="none" stroke="#1a1a1a" stroke-width="2"/>')

    milestones = tuple(d for d in (0, 90, 180, 365) if d <= max_day)
    m_rows = kaplan_meier(observations, horizons=milestones)
    for row in m_rows:
        xx, yy = _x(row["day"]), _y(row["rate"])
        pct_txt = f"{100 * row['rate']:.1f}%"
        anchor = "start" if row["day"] == 0 else ("end" if row["day"] == max_day else "middle")
        dx = 6 if row["day"] == 0 else (-6 if row["day"] == max_day else 0)
        dy = 16 if row["rate"] > 0.85 else -9
        parts.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="3.5" fill="#1a1a1a"/>')
        parts.append(
            f'<text class="dot-lbl" x="{xx + dx:.1f}" y="{yy + dy:.1f}" '
            f'text-anchor="{anchor}">{pct_txt}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


# ---------- Git I/O ----------


def fetch_release_date(
    repo: str,
    cfg: ProbeConfig,
    code_extensions: frozenset[str],
    branch: str = "",
) -> dict[str, str]:
    """用 treeless 裸克隆获取仓库首次提交日期和首次新增代码文件日期。"""
    cmd = ["clone", "--bare", "--quiet", "--single-branch", "--filter=blob:none"]
    if branch:
        cmd.extend(["--branch", branch])
    with tempfile.TemporaryDirectory() as tmp:
        try:
            clone = _git(
                [*cmd, f"https://github.com/{repo}.git", tmp],
                cwd=None,
                timeout=cfg.timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return {"repo": repo, "first_commit": "", "first_code": "", "error": "timeout"}
        if clone.returncode != 0:
            return {
                "repo": repo,
                "first_commit": "",
                "first_code": "",
                "error": _short(clone.stderr),
            }
        try:
            log = _git(
                [
                    "log",
                    "--first-parent",
                    "--reverse",
                    "--no-renames",
                    "--name-only",
                    "--diff-filter=A",
                    "--format=COMMIT %cI",
                ],
                cwd=tmp,
                timeout=cfg.timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return {"repo": repo, "first_commit": "", "first_code": "", "error": "timeout"}
        if log.returncode != 0:
            return {
                "repo": repo,
                "first_commit": "",
                "first_code": "",
                "error": _short(log.stderr),
            }
        first_commit, first_code = parse_first_code_commit(log.stdout, code_extensions)
        return {"repo": repo, "first_commit": first_commit, "first_code": first_code, "error": ""}


def fetch_many(
    targets: list[tuple[str, str]],
    cfg: ProbeConfig,
    code_extensions: frozenset[str],
) -> list[dict[str, str]]:
    """并行获取多个 (repo, branch) 的首次代码提交日期。"""
    with ThreadPoolExecutor(max_workers=cfg.workers) as pool:
        return list(
            pool.map(lambda t: fetch_release_date(t[0], cfg, code_extensions, t[1]), targets)
        )
