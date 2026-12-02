"""每月从 arXiv OAI-PMH 拉更新记录：算时间范围、粗筛。

时间范围：
- 已经有论文的会议：从上次拉到的日期往前 3 天开始（留一点重叠，防止边界漏掉）；
- 第一次抓的会议：从开幕前 150 天开始。录用论文的备注是在录用通知之后改的，
  各会议的录用通知都在开幕前两到五个月，150 天足够覆盖。
上次拉到哪天记在 data/harvest.json，整个月度任务全部成功后才更新（见 monthly.yml）。

粗筛：备注里提到任何一个会议名（会议的 include 规则）就留下，细筛交给各会议的 papers 步骤。
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from datetime import date, timedelta
from pathlib import Path

from scs.config import VenueConfig
from scs.models import Paper
from scs.store import DATA_DIR

STATE = DATA_DIR / "harvest.json"
LOOKBACK_DAYS = 150
OVERLAP_DAYS = 3
FALLBACK_DAYS = 35  # 有论文、但没有记录上次拉到哪天时，往前拉这么多天


def last_until(path: Path = STATE) -> str | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8")).get("until")


def window(
    venues: Iterable[VenueConfig],
    has_papers: Callable[[str], bool],
    previous: str | None,
    today: date,
) -> tuple[str, str] | None:
    """本次要拉的 [开始, 结束] 日期；没有会议要处理时返回 None。"""
    starts = []
    for v in venues:
        if not has_papers(v.key):
            starts.append(date.fromisoformat(v.conference_date) - timedelta(days=LOOKBACK_DAYS))
        elif previous:
            starts.append(date.fromisoformat(previous) - timedelta(days=OVERLAP_DAYS))
        else:
            starts.append(today - timedelta(days=FALLBACK_DAYS))
    if not starts:
        return None
    return min(starts).isoformat(), today.isoformat()


def mentions_any(venues: Iterable[VenueConfig]) -> Callable[[dict[str, str]], bool]:
    patterns = [p for v in venues for p in v.include]
    return lambda entry: any(p.search(entry["comment"]) for p in patterns)


def merge_papers(old: Iterable[Paper], new: Iterable[Paper]) -> list[Paper]:
    """新筛出的论文合并进已有数据，同一篇以新的为准（标题、备注可能改过）。"""
    merged = {p.paper_id: p for p in old}
    merged.update((p.paper_id, p) for p in new)
    return sorted(merged.values(), key=lambda p: p.paper_id)
