"""检查仓库：用 git 浅克隆只拿最新一次提交的文件列表，不占 GitHub API 次数。

所有调用 git 的代码都在这个文件里。解析 git 输出的函数是纯函数，单独测试。
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
import zlib
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import PurePosixPath

from scs.checklist import extract_tasks, present_kinds
from scs.config import ProbeConfig
from scs.models import RepoSnapshot

# 默认分支没有代码时，用这个函数给其他分支打分（代码文件的字节数），0 表示不用查其他分支
CodeScore = Callable[[RepoSnapshot], int]

# git 克隆失败时，stderr 里出现这些说明仓库不存在或不公开
_NOT_FOUND_MARKERS = ("could not read username", "repository not found")
_GIT_ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "GCM_INTERACTIVE": "never"}


def probe_many(
    repos: list[str],
    cfg: ProbeConfig,
    score: CodeScore | None = None,
    dirs: dict[str, tuple[str, ...]] | None = None,
) -> list[RepoSnapshot]:
    """dirs：{仓库名小写: 要单独统计的子目录}，论文链接指向大仓库里某个目录时用。"""
    dirs = dirs or {}
    with ThreadPoolExecutor(max_workers=cfg.workers) as pool:
        return list(pool.map(lambda r: probe(r, cfg, score, dirs.get(r.lower(), ())), repos))


def canary_ok(repo: str, cfg: ProbeConfig) -> bool:
    """检查一个肯定存在的仓库。连它都查不到，说明是 GitHub 或网络的问题，这次不该记录任何结果。"""
    try:
        out = _git(
            ["ls-remote", "--heads", f"https://github.com/{repo}.git"],
            cwd=None,
            timeout=cfg.timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        return False
    return out.returncode == 0 and "refs/heads/" in out.stdout


def probe(
    repo: str, cfg: ProbeConfig, score: CodeScore | None = None, dirs: tuple[str, ...] = ()
) -> RepoSnapshot:
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            clone = _git(
                [
                    "clone",
                    "--quiet",
                    "--depth",
                    "1",
                    "--no-checkout",
                    f"--filter=blob:limit={cfg.blob_limit_bytes}",
                    f"https://github.com/{repo}.git",
                    tmp,
                ],
                cwd=None,
                timeout=cfg.timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return RepoSnapshot(repo=repo, checked_at=now, exists=False, error="timeout")
        if clone.returncode != 0:
            if is_not_found(clone.stderr):
                return RepoSnapshot(repo=repo, checked_at=now, exists=False)
            return RepoSnapshot(repo=repo, checked_at=now, exists=False, error=_short(clone.stderr))
        try:
            snap = _inspect(repo, tmp, now, cfg, dirs=dirs)
            if score is not None and score(snap) == 0:
                snap = _best_branch(snap, tmp, now, cfg, score)
            if score is not None and score(snap) == 0:
                snap = _check_submodules(snap, tmp, cfg, score)
            if score is not None and score(snap) == 0:
                snap = _check_readme_redirects(snap, tmp, cfg, score)
        except subprocess.TimeoutExpired:  # 一个仓库超时不能让整次检查中断
            return RepoSnapshot(repo=repo, checked_at=now, exists=False, error="timeout")
        return snap


def _best_branch(
    default: RepoSnapshot, path: str, now: str, cfg: ProbeConfig, score: CodeScore
) -> RepoSnapshot:
    """默认分支没有代码时，看看其他分支（作者常把代码放在 dev、code 之类的分支上）。

    取代码最多的那个分支；都没有代码就保留默认分支的结果。最多看 max_branches 个。
    """
    heads = _git(["ls-remote", "--heads", "origin"], cwd=path, timeout=cfg.timeout_seconds)
    default_branch = _git(["rev-parse", "--abbrev-ref", "origin/HEAD"], cwd=path).stdout.strip()
    branches = candidate_branches(heads.stdout, default_branch.removeprefix("origin/"))
    best, best_score = default, 0
    for branch in branches[: cfg.max_branches]:
        fetch = _git(
            [
                "fetch",
                "--quiet",
                "--depth",
                "1",
                f"--filter=blob:limit={cfg.blob_limit_bytes}",
                "origin",
                f"refs/heads/{branch}",
            ],
            cwd=path,
            timeout=cfg.timeout_seconds,
        )
        if fetch.returncode != 0:
            continue
        snap = replace(_inspect(default.repo, path, now, cfg, rev="FETCH_HEAD"), branch=branch)
        if (s := score(snap)) > best_score:
            best, best_score = snap, s
    return best


def _submodule_repos(files: dict[str, str], tree_output: str, path: str) -> list[str]:
    """仓库含子模块且根目录有 .gitmodules 时，解析其中指向 GitHub 的仓库地址。"""
    if not has_submodules(tree_output) or ".gitmodules" not in files:
        return []
    out = _git(["cat-file", "-p", files[".gitmodules"]], cwd=path)
    if out.returncode != 0:
        return []
    return parse_gitmodules(out.stdout)


def _check_submodules(
    snap: RepoSnapshot, path: str, cfg: ProbeConfig, score: CodeScore
) -> RepoSnapshot:
    """父仓库没有代码时，检查其引用的 GitHub 子模块（不递归，最多 max_branches 个）。"""
    tree = _git(["ls-tree", "-r", "HEAD"], cwd=path)
    if tree.returncode != 0:
        return snap
    files = parse_tree(tree.stdout)
    subs = [r for r in _submodule_repos(files, tree.stdout, path) if r.lower() != snap.repo.lower()]
    for sub in subs[: cfg.max_branches]:
        sub_snap = probe(sub, cfg, score=None)
        if score(sub_snap) > 0:
            return replace(
                snap, ext_bytes=sub_snap.ext_bytes, file_count=snap.file_count + sub_snap.file_count
            )
    return snap


def _check_readme_redirects(
    snap: RepoSnapshot, path: str, cfg: ProbeConfig, score: CodeScore
) -> RepoSnapshot:
    """父仓库没有代码时，检查 README 明确迁移/合并指向的其他 GitHub 仓库（不递归）。"""
    tree = _git(["ls-tree", "-r", "HEAD"], cwd=path)
    if tree.returncode != 0:
        return snap
    files = parse_tree(tree.stdout)
    readme = _read_readme(files, path)
    if not readme:
        return snap
    targets = parse_readme_redirects(readme, snap.repo)
    for target in targets[: cfg.max_branches]:
        target_snap = probe(target, cfg, score=None)
        if score(target_snap) > 0:
            return replace(
                snap,
                ext_bytes=target_snap.ext_bytes,
                file_count=snap.file_count + target_snap.file_count,
            )
    return snap


def _inspect(
    repo: str,
    path: str,
    now: str,
    cfg: ProbeConfig,
    rev: str = "HEAD",
    dirs: tuple[str, ...] = (),
) -> RepoSnapshot:
    tree = _git(["ls-tree", "-r", rev], cwd=path)
    if tree.returncode != 0:  # 仓库存在但一次提交都没有
        return RepoSnapshot(repo=repo, checked_at=now, exists=True)
    sizes = parse_object_sizes(
        _git(["cat-file", "--batch-check", "--batch-all-objects"], cwd=path).stdout
    )
    files = parse_tree(tree.stdout)
    readme = _read_readme(files, path)
    tasks = extract_tasks(readme)
    listing = file_listing(files, sizes) if len(files) <= cfg.max_listing_files else ()
    last_commit = _git(["log", "-1", "--format=%cI", rev], cwd=path).stdout.strip()
    return RepoSnapshot(
        repo=repo,
        checked_at=now,
        exists=True,
        ext_bytes=ext_bytes(files, sizes, cfg.blob_limit_bytes),
        dirs={d: ext_bytes(files, sizes, cfg.blob_limit_bytes, prefix=d) for d in dirs},
        file_count=len(files),
        last_commit=last_commit,
        readme=readme[: cfg.readme_chars],
        listing=listing,
        tasks=tasks,
        present_kinds=present_kinds(files, readme) if tasks else (),
    )


def _read_readme(files: dict[str, str], path: str) -> str:
    """完整的 README（发布清单常在后半部分）；快照里只存开头。"""
    oid = readme_oid(files)
    if not oid:
        return ""
    out = _git(["cat-file", "-p", oid], cwd=path)
    return out.stdout if out.returncode == 0 else ""


def _git(args: list[str], cwd: str | None, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=_GIT_ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _short(stderr: str) -> str:
    lines = [ln for ln in stderr.strip().splitlines() if ln.strip()]
    return lines[-1][:200] if lines else "unknown error"


# ---------- 以下是纯函数 ----------


def is_not_found(stderr: str) -> bool:
    s = stderr.lower()
    return any(m in s for m in _NOT_FOUND_MARKERS)


def has_submodules(ls_tree_output: str) -> bool:
    """`git ls-tree -r` 输出里是否有子模块条目（160000 commit ...）。"""
    for line in ls_tree_output.splitlines():
        meta, _, _ = line.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "commit":
            return True
    return False


_GITMODULE_URL = re.compile(
    r"^\s*url\s*=\s*(?:https?://(?:www\.)?github\.com/|git@github\.com:)"
    r"([A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]+?)(?:\.git)?/?\s*$",
    re.IGNORECASE,
)


def parse_gitmodules(text: str) -> list[str]:
    """从 .gitmodules 内容里提取去重后的 GitHub owner/repo 列表（保持顺序）。"""
    seen: dict[str, str] = {}
    for line in text.splitlines():
        m = _GITMODULE_URL.match(line)
        if m:
            repo = m.group(1)
            seen.setdefault(repo.lower(), repo)
    return list(seen.values())


_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_README_REDIRECT = re.compile(
    r"(?:\b(?:moved|migrated|merged|integrated|transferred|relocated)\s+(?:to|into)\b"
    r"|\b(?:new|official|updated)\s+(?:code\s+)?(?:repo(?:sitory)?|implementation)\s*(?:is\s+)?(?:at|in|:))"
    r"[^.\n]{0,100}?github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]+)",
    re.IGNORECASE,
)
_REDIRECT_NOT_OWN = re.compile(
    r"\b(?:based\s+on|built\s+(?:up)?on|adapted\s+from|borrowed\s+from)\b",
    re.IGNORECASE,
)


def parse_readme_redirects(readme: str, current_repo: str = "") -> list[str]:
    """从 README 中提取明确迁移/合并指向的 GitHub 仓库（忽略 HTML 注释和自身）。"""
    text = _HTML_COMMENT.sub("", readme)
    cur = current_repo.lower()
    seen: dict[str, str] = {}
    for line in text.splitlines():
        if _REDIRECT_NOT_OWN.search(line):
            continue
        for m in _README_REDIRECT.finditer(line):
            repo = m.group(1).rstrip(".,;:/")
            if repo.lower().endswith(".git"):
                repo = repo[:-4]
            if repo and repo.lower() != cur:
                seen.setdefault(repo.lower(), repo)
    return list(seen.values())


def parse_tree(ls_tree_output: str) -> dict[str, str]:
    """解析 `git ls-tree -r HEAD`，返回 {路径: blob 对象 id}。子模块等非 blob 条目忽略。"""
    files = {}
    for line in ls_tree_output.splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob":
            files[path] = parts[2]
    return files


def parse_object_sizes(batch_check_output: str) -> dict[str, int]:
    """解析 `git cat-file --batch-check --batch-all-objects`，返回 {对象 id: 大小}。"""
    sizes = {}
    for line in batch_check_output.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] == "blob":
            sizes[parts[0]] = int(parts[2])
    return sizes


# 项目主页模板里复制来的前端库（bulma-carousel.js、jquery、fontawesome…）和压缩过的 JS
# 不是作者写的代码，单独记成 ".vendor.js"，不计入代码量。否则只放了项目主页的仓库会被算成已开源
VENDOR_EXT = ".vendor.js"
_VENDOR_JS = re.compile(
    r"(?:^|/)(?:[^/]*\.min\.js|(?:jquery|bulma|bootstrap|fontawesome|font-awesome|popper|"
    r"d3|three|plotly|chart|lodash|vue|react|swiper|slick|lightbox|anime|gsap|katex|mathjax|"
    r"highlight|prism|clipboard|video|hls|dash)[^/]*\.js)$",
    re.IGNORECASE,
)


def ext_of(path: str) -> str:
    if _VENDOR_JS.search(path):
        return VENDOR_EXT
    return PurePosixPath(path).suffix.lower() or "(none)"


def ext_bytes(
    files: dict[str, str], sizes: dict[str, int], missing_size: int, prefix: str = ""
) -> dict[str, int]:
    """按扩展名汇总文件大小。没下载内容的大文件按 missing_size 计（实际只会更大）。

    prefix：只统计这个目录下的文件（大仓库里论文自己的子目录）。
    """
    totals: dict[str, int] = defaultdict(int)
    for path, oid in files.items():
        if prefix and not path.startswith(prefix.rstrip("/") + "/"):
            continue
        totals[ext_of(path)] += sizes.get(oid, missing_size)
    return dict(sorted(totals.items()))


def file_listing(files: dict[str, str], sizes: dict[str, int]) -> tuple[tuple[str, int], ...]:
    """按路径排序的 [(路径, 大小)]；没下载内容的大文件大小记为 -1。"""
    return tuple((path, sizes.get(oid, -1)) for path, oid in sorted(files.items()))


def readme_oid(files: dict[str, str]) -> str:
    """根目录下的 README（任意大小写、任意扩展名）。"""
    for path, oid in files.items():
        if "/" not in path and PurePosixPath(path).stem.lower() == "readme":
            return oid
    return ""


# 只放网页、文档、机器人改动的分支：网页里的 JS 会被当成代码，所以不看这些分支
_SKIP_BRANCH = re.compile(
    r"^(?:gh[-_]?pages?|pages|website|webpage|web|site|homepage|project[-_]?page|project"
    r"|docs?|assets|blog)$|^(?:dependabot|copilot|codex|renovate)/|-patch-\d+$",
    re.IGNORECASE,
)


def candidate_branches(ls_remote_heads: str, default: str) -> list[str]:
    """`git ls-remote --heads` 的输出里，除默认分支外、可能放了代码的分支，按名字排序。"""
    names = []
    for line in ls_remote_heads.splitlines():
        _, _, ref = line.partition("\t")
        name = ref.removeprefix("refs/heads/")
        if ref.startswith("refs/heads/") and name != default and not _SKIP_BRANCH.search(name):
            names.append(name)
    return sorted(names)


# ---------- 新旧结果合并、故障判断、检查频率（纯函数） ----------


def merge_snapshot(old: RepoSnapshot | None, new: RepoSnapshot) -> RepoSnapshot:
    """把这次的检查结果和上次的合在一起。

    - 检查出错（超时等）：沿用上次的结果，不让一次网络问题抹掉已知的事实。
    - 第一次说"不存在"：记一次 misses，上次存在的话沿用上次的文件信息，状态不变。
    - 连续第二次说"不存在"：才算失效。
    """
    if new.error:
        return old if old is not None else new
    if not new.gone:
        return new
    previous = old.misses if old is not None else 0
    if old is not None and old.gone and not old.pending:
        previous = max(previous, 1)  # 以前就确认失效了（旧数据里没有 misses 字段）
    misses = previous + 1
    if misses == 1 and old is not None and old.exists and not old.error:
        return replace(old, misses=1)
    return replace(new, misses=misses)


def outage_reason(old: dict[str, RepoSnapshot], new: list[RepoSnapshot], cfg: ProbeConfig) -> str:
    """这次检查的结果看起来像是 GitHub 出了问题时，返回原因；正常时返回空字符串。

    平时每天新失效的仓库只有零到两个。一次检查里大批原本存在的仓库同时"不存在"，
    或大批检查出错，几乎一定是被限流或网络故障，这时不该保存，也不该部署。
    """
    if not new:
        return ""
    vanished = sum(
        1
        for s in new
        if s.gone and (o := old.get(s.repo.lower())) is not None and o.exists and not o.error
    )
    errors = sum(1 for s in new if s.error)
    if vanished > max(cfg.max_vanished, cfg.max_vanished_share * len(new)):
        return f"{vanished} 个原本存在的仓库同时检查不到（共检查 {len(new)} 个）"
    if errors > max(cfg.max_errors, cfg.max_error_share * len(new)):
        return f"{errors} 个仓库检查出错（共检查 {len(new)} 个）"
    return ""


def due_today(repo: str, settled: bool, today: date, every_days: int) -> bool:
    """今天要不要检查这个仓库。

    settled：上次的结果是"已开源"且没有待确认的问题。这类仓库每 every_days 天查一次，
    按仓库名分散到不同的日子；其余仓库每天都查。
    """
    if not settled or every_days <= 1:
        return True
    return zlib.crc32(repo.lower().encode()) % every_days == today.toordinal() % every_days
