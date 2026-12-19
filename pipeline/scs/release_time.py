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
from typing import Any

from scs.config import ProbeConfig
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
