"""人工抽查：抽样，以及把人工标注和程序结果对比打分。

抽样分两层：
- random：从全部论文里随机抽（不管有没有找到仓库），用来估计链接抽取的准确率和召回率；
- flagged：从程序判为未兑现（仓库为空、只有少量代码、仓库已失效）的论文里随机抽，
  用来估计 README 里“未兑现”这个数字有多少是真的。

标注的人填两列：
- true_repo：论文自己的代码仓库（owner/name），没有就填“无”；
- true_has_code：这个仓库里有没有代码：“有”“无”；“只有数据”（数据集、综述的论文列表等，
  本来就不一定有代码）；“在别处”（仓库里没有，但 README 指向了放代码、数据或模型的地方）；
  “后补”（现在有，但代码是在 checked_at 之后才加的，说明程序检查时的判断没错）。
  论文没有仓库时留空。

“只有数据”和“在别处”都不算未兑现：程序把这种仓库判为未兑现，算判错。
"""

from __future__ import annotations

import csv
import random
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from scs.readme import wilson

UNDELIVERED = {"empty", "partial", "gone"}
# 标注要填的列放在前面，程序的结果放在最后；两层打乱顺序，标的人看不出哪篇是程序判过未兑现的
FIELDS = [
    "n",
    "venue",
    "paper",
    "title",
    "true_repo",
    "true_has_code",
    "note",
    "checked_at",
    "stratum",
    "our_repo",
    "our_status",
    "our_sentence",
]
# 盲标导出只留论文信息和待填列，彻底去掉程序结果，供人工盲标使用
BLIND_FIELDS = [
    "n",
    "venue",
    "paper",
    "title",
    "true_repo",
    "true_has_code",
    "note",
    "checked_at",
]
NONE = {"", "无", "none", "no", "-"}
YES = {"有", "yes", "y", "只有数据", "data", "在别处", "elsewhere"}
NO = {"无", "no", "n"}
LATER = {"后补", "later"}


def our_view(site: dict[str, Any]) -> dict[str, dict[str, str]]:
    """一个会议里每篇论文的程序结果：仓库、状态、依据的句子、检查日期。"""
    out = {}
    for r in site["rows"]:
        out[r["paper_id"]] = {
            "our_repo": r["repo"],
            "our_status": r["status"],
            "our_sentence": r.get("paper_sentence") or "",
            "checked_at": r.get("checked_at") or site.get("built_on", ""),
        }
    for r in site.get("no_repo", []):
        out.setdefault(
            r["paper_id"],
            {
                "our_repo": "",
                "our_status": "no_repo",
                "our_sentence": "",
                "checked_at": site.get("built_on", ""),
            },
        )
    return out


def paper_keys(rows: Iterable[dict[str, str]]) -> set[tuple[str, str]]:
    """提取 (venue, paper_url) 集合，用于排除已抽查过的论文以保证 holdout 独立。"""
    return {(r["venue"], r["paper"]) for r in rows if r.get("venue") and r.get("paper")}


def sample(
    sites: list[dict[str, Any]],
    papers: dict[str, list[dict[str, Any]]],
    n_random: int = 120,
    n_flagged: int = 80,
    seed: int = 20261217,
    exclude: set[tuple[str, str]] | None = None,
) -> list[dict[str, str]]:
    """papers：会议 → 该会议的全部论文（data/papers）。同样的数据和 seed 总是抽出同样的样本。"""
    blocked = exclude or set()
    pool = []
    for site in sorted(sites, key=lambda s: s["venue"]):
        view = our_view(site)
        for p in sorted(papers.get(site["venue"], []), key=lambda p: p["paper_id"]):
            if (site["venue"], p["url"]) in blocked:
                continue
            ours = view.get(
                p["paper_id"],
                {
                    "our_repo": "",
                    "our_status": "none",
                    "our_sentence": "",
                    "checked_at": site.get("built_on", ""),
                },
            )
            pool.append({"venue": site["venue"], "paper": p["url"], "title": p["title"], **ours})
    rng = random.Random(seed)
    picked = rng.sample(range(len(pool)), min(n_random, len(pool)))
    taken = set(picked)
    flagged = [i for i, r in enumerate(pool) if r["our_status"] in UNDELIVERED and i not in taken]
    rows = [{**pool[i], "stratum": "random"} for i in picked]
    rows += [
        {**pool[i], "stratum": "flagged"} for i in rng.sample(flagged, min(n_flagged, len(flagged)))
    ]
    rng.shuffle(rows)
    for n, r in enumerate(rows, 1):
        r.update(n=str(n), true_repo="", true_has_code="", note="")
    return rows


def write_csv(path: Path, rows: Iterable[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig：Windows 上的 Excel 直接打开不乱码
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def write_blind_csv(path: Path, rows: Iterable[dict[str, str]]) -> None:
    """导出不含任何程序判定列的盲标 CSV，供人工独立标注。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=BLIND_FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _repo(text: str) -> str:
    text = text.strip().lower().removeprefix("https://").removeprefix("github.com/")
    return "" if text in NONE else text.strip("/").removesuffix(".git")


def _rate(k: int, n: int) -> str:
    if not n:
        return "–"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}%（95% 区间 {100 * lo:.0f}–{100 * hi:.0f}%）"


def score(rows: list[dict[str, str]]) -> dict[str, Any]:
    """只算已经标注的行（true_repo 填了内容的行）。"""
    done = [r for r in rows if r["true_repo"].strip()]
    links = Counter()
    for r in done:
        if r["stratum"] != "random":
            continue
        ours, truth = _repo(r["our_repo"]), _repo(r["true_repo"])
        if ours and truth:
            links["same" if ours == truth else "different"] += 1
        elif ours:
            links["extra"] += 1  # 程序找到了仓库，但论文其实没有自己的仓库
        elif truth:
            links["missed"] += 1  # 论文有仓库，程序没找到
        else:
            links["both_none"] += 1
    status = Counter()
    for r in done:
        if r["our_status"] in ("", "none", "no_repo"):
            continue
        if _repo(r["our_repo"]) != _repo(r["true_repo"]):
            status[(r["stratum"], "repo")] += 1  # 仓库就找错了，状态无从谈起
            continue
        truth = r["true_has_code"].strip().lower()
        ours_bad = r["our_status"] in UNDELIVERED
        if truth in YES:
            status[(r["stratum"], "wrong" if ours_bad else "right")] += 1
        elif truth in NO:
            status[(r["stratum"], "right" if ours_bad else "wrong")] += 1
        elif truth in LATER:
            status[(r["stratum"], "later")] += 1
    return {"done": len(done), "total": len(rows), "links": links, "status": status}


OK_MARKS = {"对", "ok", "yes", "y", "true"}


def verify_stats(rows: list[dict[str, str]]) -> dict[str, int]:
    """统计 verify.csv 的复核进度和通过数。"""
    done = [r for r in rows if r.get("ok", "").strip()]
    ok = sum(1 for r in done if r["ok"].strip().lower() in OK_MARKS)
    return {"total": len(rows), "done": len(done), "ok": ok, "wrong": len(done) - ok}


def summary(
    sample_rows: list[dict[str, str]],
    verify_rows: list[dict[str, str]] | None = None,
    blind_rows: list[dict[str, str]] | None = None,
    label: str = "",
) -> dict[str, Any]:
    """供 README 和关于页自动生成的结构化抽查结果。"""
    s = score(sample_rows)
    links, status = s["links"], s["status"]
    found = links["same"] + links["different"] + links["extra"]
    exists = links["same"] + links["different"] + links["missed"]
    flagged_ok = status[("flagged", "right")] + status[("flagged", "later")]
    flagged_same = flagged_ok + status[("flagged", "wrong")]
    flagged_all = flagged_same + status[("flagged", "repo")]
    out: dict[str, Any] = {
        "sample_done": s["done"],
        "sample_total": s["total"],
        "precision": (links["same"], found),
        "recall": (links["same"], exists),
        "flagged_ppv": (flagged_ok, flagged_all),
        "flagged_ppv_same_repo": (flagged_ok, flagged_same),
        "verify": (
            verify_stats(verify_rows)
            if verify_rows is not None
            else {"total": 0, "done": 0, "ok": 0, "wrong": 0}
        ),
    }
    if blind_rows is not None:
        out["blind"] = agreement(sample_rows, blind_rows)
    if label:
        out["label"] = label
    return out


def report(s: dict[str, Any], verify_rows: list[dict[str, str]] | None = None) -> str:
    links, status = s["links"], s["status"]
    found = links["same"] + links["different"] + links["extra"]
    exists = links["same"] + links["different"] + links["missed"]
    later = status[("flagged", "later")]
    flagged_ok = status[("flagged", "right")] + later
    flagged = flagged_ok + status[("flagged", "wrong")]
    lines = [
        f"已标注 {s['done']} / {s['total']} 行",
        "",
        "链接抽取（random 层）：",
        f"  程序找到的仓库确实是论文自己的：{_rate(links['same'], found)}",
        f"  论文自己的仓库被程序找到了：{_rate(links['same'], exists)}",
        f"  找错仓库 {links['different']}，多找 {links['extra']}，漏找 {links['missed']}，"
        f"两边都没有 {links['both_none']}",
        "",
        "状态判断（只算程序和人工认定同一个仓库的行）：",
        f"  flagged 层，判为未兑现的在检查时确实没有代码：{_rate(flagged_ok, flagged)}"
        f"，其中检查后才补上代码的 {later} 个",
        f"  flagged 层，连同找错仓库的 {status[('flagged', 'repo')]} 篇一起算："
        f"{_rate(flagged_ok, flagged + status[('flagged', 'repo')])}",
        f"  random 层，判断一致 {status[('random', 'right')]}，不一致 {status[('random', 'wrong')]}"
        f"，后补 {status[('random', 'later')]}",
    ]
    if verify_rows is not None:
        v = verify_stats(verify_rows)
        lines.extend(
            [
                "",
                f"人工复核（verify.csv）：已核对 {v['done']} / {v['total']} 行，"
                f"同意 {v['ok']}，不同意 {v['wrong']}",
            ]
        )
    return "\n".join(lines)


def cohens_kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    """二分类配对标注的 Cohen's kappa；空样本或期望一致率为 1 时返回 None。"""
    n = len(pairs)
    if not n:
        return None
    agree = sum(1 for a, b in pairs if a == b)
    p_o = agree / n
    p_a = sum(1 for a, _ in pairs if a) / n
    p_b = sum(1 for _, b in pairs if b) / n
    p_e = p_a * p_b + (1.0 - p_a) * (1.0 - p_b)
    if p_e >= 1.0:
        return None
    return (p_o - p_e) / (1.0 - p_e)


def _is_undelivered_label(row: dict[str, str]) -> bool:
    if not _repo(row["true_repo"]):
        return False
    truth = row["true_has_code"].strip().lower()
    return truth in NO or truth in LATER


def agreement(rows_a: list[dict[str, str]], rows_b: list[dict[str, str]]) -> dict[str, Any]:
    """比较两份独立标注（如 LLM 与作者盲标）在重叠已标样本上的一致率与 Cohen's kappa。"""
    map_a = {
        (r["venue"], r["paper"]): r
        for r in rows_a
        if r.get("venue") and r.get("paper") and r["true_repo"].strip()
    }
    map_b = {
        (r["venue"], r["paper"]): r
        for r in rows_b
        if r.get("venue") and r.get("paper") and r["true_repo"].strip()
    }
    keys = sorted(set(map_a) & set(map_b))
    repo_agree = sum(
        1 for k in keys if _repo(map_a[k]["true_repo"]) == _repo(map_b[k]["true_repo"])
    )
    status_pairs = [
        (_is_undelivered_label(map_a[k]), _is_undelivered_label(map_b[k])) for k in keys
    ]
    status_agree = sum(1 for a, b in status_pairs if a == b)
    return {
        "n": len(keys),
        "repo_agree": repo_agree,
        "status_agree": status_agree,
        "status_kappa": cohens_kappa(status_pairs),
    }


def format_agreement(a: dict[str, Any]) -> str:
    """格式化两份标注之间的一致率与 Cohen's kappa。"""
    n = a["n"]
    if not n:
        return "双标一致性：无重叠的已标注行"
    kappa = "–" if a["status_kappa"] is None else f"{a['status_kappa']:.3f}"
    return (
        f"双标一致性（重叠 {n} 行）：\n"
        f"  仓库判定一致：{a['repo_agree']}/{n} = {100 * a['repo_agree'] / n:.1f}%\n"
        f"  未兑现判定一致：{a['status_agree']}/{n} = {100 * a['status_agree'] / n:.1f}%"
        f"（Cohen's κ = {kappa}）"
    )
