"""仓库状态的变化记录：哪天哪个仓库从"空的"变成"已开源"、从"已开源"变成"已失效"……

每次检查后追加到 data/events/<venue>.jsonl，网站的"最近变化"页和 RSS 都从这里来。
只记仓库本身真的变了的情况（有新提交，或仓库出现/消失）。判定规则改了引起的状态变化
（比如开始检查其他分支）不是作者做了什么，不记。
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from scs.classify import classify
from scs.config import ClassifyConfig
from scs.models import RepoSnapshot, Status


def changes(
    old: dict[str, RepoSnapshot], new: list[RepoSnapshot], cfg: ClassifyConfig, today: date
) -> list[dict[str, str]]:
    """old：上次的快照（按仓库名小写索引）；new：这次合并后的快照。"""
    out = []
    for snap in new:
        before = old.get(snap.repo.lower())
        if before is None:
            continue
        a, b = classify(before, cfg).status, classify(snap, cfg).status
        if a == b or Status.UNKNOWN in (a, b):
            continue
        if before.branch != snap.branch:
            # 看的分支变了（默认分支没代码，开始看其他分支）：是检查方式变了，不能确定作者做了什么
            continue
        repo_changed = before.exists != snap.exists or before.last_commit != snap.last_commit
        if not repo_changed:
            continue
        out.append({"date": today.isoformat(), "repo": snap.repo, "from": a.value, "to": b.value})
    return sorted(out, key=lambda e: e["repo"].lower())


def append(path: Path, events: list[dict[str, str]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")


def load(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def for_site(
    events: list[dict[str, str]], rows: list[dict[str, Any]], today: date, days: int = 180
) -> list[dict[str, Any]]:
    """网站用：最近 days 天的变化，带上论文标题和链接。一个仓库对应几篇论文时各列一条。"""
    since = (today - timedelta(days=days)).isoformat()
    by_repo: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("repo") and not r.get("elsewhere"):
            by_repo.setdefault(r["repo"].lower(), []).append(r)
    out = []
    for e in events:
        if e["date"] < since:
            continue
        for r in by_repo.get(e["repo"].lower(), []):
            out.append(
                {
                    **e,
                    "paper_id": r["paper_id"],
                    "title": r["title"],
                    "url": r["url"],
                    "repo": r["repo"],
                }
            )
    return sorted(out, key=lambda e: (e["date"], e["paper_id"]), reverse=True)
