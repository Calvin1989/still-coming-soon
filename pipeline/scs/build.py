"""把论文、链接、仓库检查结果合在一起，生成网站要用的数据。纯函数。"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import replace
from datetime import date
from typing import Any

from scs import overrides as ov
from scs.checklist import has_download_link, summarize
from scs.classify import classify
from scs.config import ClassifyConfig, VenueConfig
from scs.links import anonymous_link, fallback_repos, promise_without_link
from scs.models import FullText, Paper, RepoLink, RepoSnapshot, Status

_STATUS_ORDER = {
    Status.EMPTY.value: 0,
    Status.GONE.value: 1,
    Status.PARTIAL.value: 2,
    Status.DATA_ONLY.value: 3,
    Status.UNKNOWN.value: 4,
    Status.RELEASED.value: 5,
}


def promised_days(paper: Paper, venue: VenueConfig, today: date) -> int:
    """承诺天数：从论文首次公开和会议开幕中较晚的那天算起。"""
    start = max(date.fromisoformat(paper.published), date.fromisoformat(venue.conference_date))
    return max((today - start).days, 0)


def _effective_status(
    snap: RepoSnapshot, paper_title: str, cfg: ClassifyConfig
) -> tuple[Status, str]:
    """判定仓库最终状态：空综述 / 论文列表仓库归入 DATA_ONLY（不计入未兑现）。"""
    verdict = classify(snap, cfg)
    if verdict.status == Status.EMPTY and is_survey_list(snap.repo, paper_title):
        return Status.DATA_ONLY, verdict.promise_text
    return verdict.status, verdict.promise_text


def _repo_row(
    paper: Paper,
    link: RepoLink,
    snap: RepoSnapshot,
    venue: VenueConfig,
    cfg: ClassifyConfig,
    today: date,
) -> dict[str, Any]:
    status, promise_text = _effective_status(snap, paper.title, cfg)
    row = {
        "paper_id": paper.paper_id,
        "title": paper.title,
        "url": paper.url,
        "repo": snap.repo,
        # 论文链接的仓库不存在、改用了论文里的另一个写法时，记下原来的链接
        "linked_repo": link.repo if snap.repo.lower() != link.repo.lower() else "",
        "status": status.value,
        "promise_text": promise_text,
        "paper_sentence": link.sentence,
        "future": link.future,
        "where": link.where,
        "promised_days": promised_days(paper, venue, today),
        "last_commit": snap.last_commit[:10],
        "file_count": snap.file_count,
        "listing": [list(x) for x in snap.listing],
        "checked_at": snap.checked_at[:10],
    }
    if snap.branch:  # 默认分支没有代码，代码在这个分支上
        row["branch"] = snap.branch
    if (path := code_dir(link)) and snap.repo.lower() == link.repo.lower() and snap.dirs.get(path):
        row["path"] = path  # 论文自己的目录
    # 补充信息：已开源的仓库里，作者自己列的发布清单还没勾完。不影响 status。
    if status in (Status.RELEASED, Status.DATA_ONLY):
        checklist = summarize(snap.tasks, snap.present_kinds)
        if checklist and checklist.open:
            row["checklist"] = {
                "done": checklist.done,
                "total": checklist.total,
                "open": list(checklist.open),
                "open_kinds": list(checklist.open_kinds),
            }
    return row


def _elsewhere_row(
    paper: Paper, link: RepoLink | None, o: ov.Override, venue: VenueConfig, today: date
) -> dict[str, Any]:
    """作者更正：代码放在 GitHub 以外。算已开源，链接指向作者给的地址。"""
    return {
        "paper_id": paper.paper_id,
        "title": paper.title,
        "url": paper.url,
        "repo": o.url.removeprefix("https://"),
        "elsewhere": o.url,
        "linked_repo": "",
        "status": Status.RELEASED.value,
        "promise_text": "",
        "paper_sentence": link.sentence if link else "",
        "future": False,
        "where": "override",
        "promised_days": promised_days(paper, venue, today),
        "last_commit": "",
        "file_count": 0,
        "listing": [],
        "checked_at": today.isoformat(),
    }


def _no_repo_row(paper: Paper, kind: str, evidence: str, venue: VenueConfig, today: date):
    return {
        "paper_id": paper.paper_id,
        "title": paper.title,
        "url": paper.url,
        "kind": kind,  # anonymous（定稿仍是匿名链接）或 no_link（说了会发布但没给链接）
        "evidence": evidence,
        "promised_days": promised_days(paper, venue, today),
    }


# 链接指向的目录里有这些名字时，多半是数据、文档、配置或框架里的示例，代码在仓库别处：
# 仍然看整个仓库。例如 mmpose/projects/rtmo 只放配置，RTMO 的代码在 mmpose 主体里
_NOT_PROJECT_DIR = re.compile(
    r"^(?:data|datasets?|docs?|assets|images?|img|figures?|media|results?|benchmarks?"
    r"|examples?|projects?|contrib|recipes?|configs?|scripts?|prompts?|tools|extensions?"
    r"|sup_?mat|supp|supplementary|papers?|notebooks?)$",
    re.IGNORECASE,
)


def code_dir(link: RepoLink) -> str:
    """论文链接指向的、应该放着这篇论文代码的项目目录；没有时返回空字符串。

    一个仓库放着同一团队多个项目时（google-research/google-research、
    AdvancedLiterateMachinery/OCR/…），论文链接到其中一个目录，就只看这个目录有没有代码，
    不能因为别的项目有代码就算已开源。宁可漏判：只认最多两层、名字不像数据/配置/示例的目录。
    """
    parts = [p for p in link.path.split("/") if p]
    if not parts or len(parts) > 2 or any(_NOT_PROJECT_DIR.match(p) for p in parts):
        return ""
    return "/".join(parts)


def scoped(link: RepoLink, snap: RepoSnapshot) -> RepoSnapshot:
    """只看论文自己的目录下的文件。

    目录还没检查过、或者目录不存在（仓库改过结构、链接写错）时看整个仓库：
    这时没法确定代码在哪里，不冤枉作者。
    """
    path = code_dir(link)
    if not path or not snap.dirs.get(path) or snap.repo.lower() != link.repo.lower():
        return snap
    prefix = path + "/"
    return replace(
        snap,
        ext_bytes=snap.dirs[path],
        listing=tuple(x for x in snap.listing if x[0].startswith(prefix)),
        readme="",  # 根目录的 README 讲的是整个仓库，不是这篇论文
        tasks=(),
        present_kinds=(),
    )


def _snapshot_for(
    link: RepoLink, by_repo: dict[str, RepoSnapshot], cfg: ClassifyConfig
) -> RepoSnapshot | None:
    """论文仓库的检查结果。

    主链接没有代码时，看论文里同一个仓库的其他写法（见 links.fallback_repos）：
    其中有已开源的就用它；主链接不存在时，用第一个存在的写法。宁可漏判，不冤枉作者。
    """
    snap = by_repo.get(link.repo.lower())
    if snap is None:
        return None
    snap = scoped(link, snap)
    if classify(snap, cfg).status == Status.RELEASED:
        return snap
    alternatives = [
        other
        for alt in fallback_repos(link)
        if (other := by_repo.get(alt.lower())) is not None and other.exists and not other.error
    ]
    for other in alternatives:
        if classify(other, cfg).status == Status.RELEASED:
            return other
    if snap.gone and alternatives:
        return alternatives[0]
    return snap


# 阈值敏感性：代码量阈值换成这几档时，各有多少篇算未兑现（README 里的表）
THRESHOLDS = (1000, 5000, 20000)
UNDELIVERED = (Status.EMPTY, Status.PARTIAL, Status.GONE)

_SURVEY_REPO = re.compile(
    r"(?:^|[-_])(?:awesome|survey|paper[-_]?list|reading[-_]?list)(?:$|[-_])",
    re.IGNORECASE,
)
_SURVEY_TITLE = re.compile(r"\bsurvey\b", re.IGNORECASE)


def is_survey_list(repo: str, title: str) -> bool:
    """仓库名或标题表明这是综述 / 论文列表仓库。"""
    name = repo.split("/", 1)[-1]
    return bool(_SURVEY_REPO.search(name) or _SURVEY_TITLE.search(title))


def status_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts = Counter(r["status"] for r in rows)
    return {s.value: counts.get(s.value, 0) for s in Status}


def build_venue(
    venue: VenueConfig,
    papers: list[Paper],
    links: list[RepoLink],
    snapshots: list[RepoSnapshot],
    cfg: ClassifyConfig,
    today: date,
    fulltexts: dict[str, FullText] | None = None,
    overrides: dict[str, ov.Override] | None = None,
    repo_url: str = "",
) -> dict[str, Any]:
    """overrides：人工更正（见 scs.overrides）。换仓库、去掉仓库已经在 links 步骤做了，
    这里处理不在 GitHub 上的代码（elsewhere）和不该列出的论文（exclude），并标出更正过的条目。
    """
    fulltexts = fulltexts or {}
    overrides = overrides or {}
    by_paper = {link.paper_id: link for link in links}
    by_repo = {s.repo.lower(): s for s in snapshots}
    rows, no_repo = [], []
    at_threshold = Counter({t: 0 for t in THRESHOLDS})
    n_ext = n_survey = n_either = 0
    for paper in papers:
        link = by_paper.get(paper.paper_id)
        o = overrides.get(paper.paper_id)
        if o is not None and o.action == "exclude":
            continue
        made: dict[str, Any] | None = None
        if o is not None and o.action == "elsewhere":
            made = _elsewhere_row(paper, link, o, venue, today)
            rows.append(made)
        elif link is not None:
            snap = _snapshot_for(link, by_repo, cfg)
            if snap is not None:
                made = _repo_row(paper, link, snap, venue, cfg, today)
                rows.append(made)
                for t in THRESHOLDS:
                    status, _ = _effective_status(snap, paper.title, replace(cfg, min_code_bytes=t))
                    at_threshold[t] += status in UNDELIVERED
                cur_status = Status(made["status"])
                ext = cur_status in (Status.EMPTY, Status.PARTIAL) and has_download_link(
                    snap.readme
                )
                survey = cur_status == Status.EMPTY and is_survey_list(snap.repo, paper.title)
                n_ext += ext
                n_survey += survey
                n_either += ext or survey
        else:
            full = fulltexts.get(paper.paper_id)
            if anon := anonymous_link(full):
                made = _no_repo_row(paper, "anonymous", anon, venue, today)
                no_repo.append(made)
            elif sentence := promise_without_link(full):
                made = _no_repo_row(paper, "no_link", sentence, venue, today)
                no_repo.append(made)
        if made is not None and o is not None:
            made["correction"] = ov.label(o, repo_url)

    rows.sort(key=lambda r: (_STATUS_ORDER[r["status"]], -r["promised_days"]))
    no_repo.sort(key=lambda r: (r["kind"], -r["promised_days"]))
    return {
        "venue": venue.key,
        "name": venue.name,
        "conference_date": venue.conference_date,
        "built_on": today.isoformat(),
        "papers": len(papers),
        "papers_with_fulltext": sum(1 for f in fulltexts.values() if f.available),
        "papers_with_repo": len(by_paper),
        "corrections": sum(1 for r in rows + no_repo if "correction" in r),
        # 代码量阈值换成 1 KB / 5 KB / 20 KB 时的未兑现篇数（键是字节数的字符串）
        "undelivered_at": {str(t): n for t, n in sorted(at_threshold.items())},
        # 边界敏感性：未兑现里 README 附有外部下载链接或属于综述论文列表的篇数
        "boundary": {"external": n_ext, "survey": n_survey, "either": n_either},
        "checked": len(rows),
        "counts": status_counts(rows),
        "counts_future": status_counts([r for r in rows if r["future"]]),
        "no_repo_counts": dict(Counter(r["kind"] for r in no_repo)),
        # 补充信息，不计入 counts：已开源但作者清单没勾完的仓库数
        "checklist_open": sum(1 for r in rows if "checklist" in r),
        "rows": rows,
        "no_repo": no_repo,
    }
