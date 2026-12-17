"""人工更正：作者或读者在 issue 里指出的错误，记在 data/overrides.jsonl 里，每次生成数据时应用。

自动判定每天重跑，直接改数据文件会被第二天的结果覆盖，所以更正单独存一个文件，纳入版本管理。
一行一条，按 paper_id 对应论文，action 是下面四种之一：

  repo       论文的代码在另一个 GitHub 仓库：{"action": "repo", "repo": "owner/name"}
  not_own    找到的仓库不是这篇论文自己的（是引用的别人的代码）：当作论文没给仓库
  elsewhere  代码放在 GitHub 以外（Hugging Face、个人主页等）：{"action": "elsewhere", "url": "https://…"}
  exclude    这篇不该出现在列表里（不是正式录用论文等）

每条都要写 issue（issue 编号）或 note（说明），网站上会显示，读者能看到为什么改。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path

from scs.models import RepoLink

ACTIONS = ("repo", "not_own", "elsewhere", "exclude")
_REPO = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")


@dataclass(frozen=True)
class Override:
    paper_id: str
    action: str
    repo: str = ""
    url: str = ""
    issue: int = 0
    note: str = ""


def parse(line: str) -> Override:
    """解析一行；格式不对时报错（宁可让每日任务失败，也不要悄悄忽略一条更正）。"""
    raw = json.loads(line)
    o = Override(**raw)
    if o.action not in ACTIONS:
        raise ValueError(f"{o.paper_id}: action 必须是 {ACTIONS} 之一，不是 {o.action!r}")
    if not o.paper_id.startswith("arxiv:"):
        raise ValueError(f"paper_id 应该像 arxiv:2501.12345，不是 {o.paper_id!r}")
    if o.action == "repo" and not _REPO.match(o.repo):
        raise ValueError(f"{o.paper_id}: repo 应该是 owner/name，不是 {o.repo!r}")
    if o.action == "elsewhere" and not o.url.startswith("https://"):
        raise ValueError(f"{o.paper_id}: url 应该以 https:// 开头，不是 {o.url!r}")
    if not (o.issue or o.note):
        raise ValueError(f"{o.paper_id}: 要写 issue 编号或 note，说明为什么更正")
    return o


def load(path: Path) -> dict[str, Override]:
    """读取全部更正，按 paper_id 索引。文件不存在时返回空字典。同一篇论文写了两条时报错。"""
    if not path.exists():
        return {}
    out: dict[str, Override] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = parse(line)
        if o.paper_id in out:
            raise ValueError(f"{o.paper_id} 有两条更正，请合并成一条")
        out[o.paper_id] = o
    return out


def apply_to_links(
    paper_ids: list[str], links: list[RepoLink], overrides: dict[str, Override]
) -> list[RepoLink]:
    """links 步骤用：换仓库（repo）、去掉不是论文自己的仓库（not_own、exclude）。

    换仓库时保留论文里原来那句话（它是"承诺开源"的证据），位置记为 override。
    elsewhere 保留原来的链接，网站上要显示论文原话；状态在 build 步骤改。
    """
    by_paper = {link.paper_id: link for link in links}
    out = []
    for pid in paper_ids:
        o = overrides.get(pid)
        link = by_paper.get(pid)
        if o is None or o.action == "elsewhere":
            if link is not None:
                out.append(link)
        elif o.action == "repo":
            if link is None:
                out.append(RepoLink(pid, o.repo, (o.repo,), where="override"))
            else:
                out.append(replace(link, repo=o.repo, all_repos=(o.repo,), where="override"))
    return out


def label(o: Override, repo_url: str) -> dict[str, str]:
    """网站上显示的更正说明：issue 链接和说明文字。"""
    out = {"note": o.note}
    if o.issue and repo_url:
        out["issue"] = f"{repo_url}/issues/{o.issue}"
    return out
