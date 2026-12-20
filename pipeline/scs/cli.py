"""命令行入口。每个子命令对应一步，读上一步的文件，写这一步的文件。

python -m scs harvest  --out harvest.jsonl [--state state.json]   从 OAI-PMH 拉更新记录
python -m scs papers   --venue iclr2025 --harvest harvest.jsonl   筛出录用论文，增量合并
python -m scs papers   --venue iclr2025 [--dump data/raw/iclr2025-arxiv.json]   旧的检索接口
python -m scs fulltext --venue iclr2025 [--dump data/raw/iclr2025-fulltext.json] [--limit N]
python -m scs links    --venue iclr2025
python -m scs probe    --venue iclr2025 [--limit N]
python -m scs build    --venue iclr2025
python -m scs render
python -m scs readme                                               更新 README 里的统计数字
python -m scs venues   [--when held|due] [--with-data] [--json]   给 GitHub Actions 用
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time
from collections import Counter
from dataclasses import replace
from datetime import date
from pathlib import Path

from scs import audit, config, events, harvest, overrides, readme, release_time, schedule, store
from scs.build import build_venue, code_dir
from scs.classify import bytes_of, classify
from scs.links import fallback_repos, resolve
from scs.models import RepoSnapshot, Status
from scs.probe import canary_ok, due_today, merge_snapshot, outage_reason, probe_many
from scs.render import render_site
from scs.render_index import Upcoming
from scs.sources import arxiv_html, ccfddl, oai
from scs.sources.arxiv import ArxivSource, to_papers


def _has_papers(venue: str) -> bool:
    """至少有一篇论文才算抓过（中途失败留下的空文件不算，下次会重新往前拉）。"""
    path = store.path_for("papers", venue)
    return path.exists() and path.stat().st_size > 0


def cmd_harvest(args: argparse.Namespace, cfg: config.Config) -> None:
    """从 OAI-PMH 拉这段时间更新过的 cs 记录，粗筛后写到 --out；拉到的日期写到 --state。"""
    venues = [cfg.venues[k] for k in cfg.held_venues(date.today())]
    span = harvest.window(
        venues,
        _has_papers,
        harvest.last_until(),
        date.today(),
    )
    entries = []
    if span:
        print(f"harvest: 拉取 {span[0]} 到 {span[1]} 更新过的 cs 记录")
        entries = list(oai.harvest(*span, keep=harvest.mentions_any(venues)))
    n = store.write_jsonl(args.out, entries)
    print(f"harvest: 备注里提到会议名的记录 {n} 条")
    if args.state and span:
        args.state.write_text(json.dumps({"until": span[1]}) + "\n", encoding="utf-8")


def cmd_papers(args: argparse.Namespace, cfg: config.Config) -> None:
    venue = cfg.venues[args.venue]
    path = store.path_for("papers", venue.key)
    if args.harvest:
        # 增量：新筛出的论文合并进已有数据（同一篇以新的为准）
        old = store.load_papers(venue.key) if path.exists() else []
        merged = harvest.merge_papers(old, to_papers(store.read_jsonl(args.harvest), venue))
        n = store.write_jsonl(path, merged)
        print(f"papers: 新增 {n - len(old)} 篇，共 {n} 篇录用论文")
        return
    papers = ArxivSource(venue, dump=args.dump).fetch()
    n = store.write_jsonl(path, papers)
    print(f"papers: {n} 篇录用论文")


def cmd_fulltext(args: argparse.Namespace, cfg: config.Config) -> None:
    """只处理还没有正文的论文，已有的保留（第一次全量很慢，之后每次只抓新论文）。

    --minutes：最多抓这么久，每抓一批就保存一次；没抓完的下次接着抓。
    """
    known = {p.paper_id for p in store.load_papers(args.venue)}
    merged = store.load_fulltexts(args.venue)
    if args.dump:
        _save_fulltexts(args.venue, merged, arxiv_html.load_dump(args.dump), known)
        return
    todo = arxiv_html.missing(sorted(known), merged)[: args.limit]
    print(f"fulltext: 需要抓取 {len(todo)} 篇（已有 {len(merged)} 篇）")
    deadline = time.monotonic() + args.minutes * 60 if args.minutes else None
    for start in range(0, len(todo), FULLTEXT_BATCH):
        batch = arxiv_html.fetch_many(todo[start : start + FULLTEXT_BATCH], deadline)
        _save_fulltexts(args.venue, merged, batch, known)
        if len(batch) < len(todo[start : start + FULLTEXT_BATCH]):
            print(f"fulltext: 到了 {args.minutes} 分钟的上限，剩下的下次再抓")
            break


FULLTEXT_BATCH = 200


def _save_fulltexts(venue: str, merged: dict, new: list, known: set[str]) -> None:
    merged.update({f.paper_id: f for f in new if f.paper_id in known})
    fulltexts = [merged[pid] for pid in sorted(merged) if pid in known]
    store.write_jsonl(store.path_for("fulltext", venue), fulltexts)
    statuses = Counter(f.http_status for f in fulltexts)
    print(f"fulltext: 共 {len(fulltexts)} 篇，HTTP 状态 {dict(statuses)}")


def cmd_links(args: argparse.Namespace, cfg: config.Config) -> None:
    papers = store.load_papers(args.venue)
    fulltexts = store.load_fulltexts(args.venue)
    links = [link for p in papers if (link := resolve(p, fulltexts.get(p.paper_id), cfg.tools))]
    # 人工更正：换成作者指出的仓库，去掉不是论文自己的仓库（见 scs.overrides）
    links = overrides.apply_to_links(
        [p.paper_id for p in papers], links, overrides.load(store.OVERRIDES)
    )
    store.save_links(args.venue, links)
    where = Counter(link.where for link in links)
    print(f"links: {len(papers)} 篇论文中 {len(links)} 篇有自己的仓库链接，位置 {dict(where)}")


def cmd_probe(args: argparse.Namespace, cfg: config.Config) -> None:
    """检查仓库，和上次的结果合并后保存。

    已开源的仓库每 released_every_days 天查一次，其余每天查。看起来像 GitHub 故障时
    （哨兵仓库查不到，或大批仓库同时"不存在"/出错）直接退出，不保存：网站继续显示上次的数据。
    """
    links = store.load_links(args.venue)
    old = {s.repo.lower(): s for s in store.load_snapshots(args.venue)}
    today = date.today()

    def score(snap: RepoSnapshot) -> int:
        """默认分支没有达到"已开源"的代码量时，返回 0，让 probe 去看其他分支。"""
        code = bytes_of(snap, cfg.classify.code_extensions)
        return code if code >= cfg.classify.min_code_bytes else 0

    # 论文链接指向仓库里某个目录时，单独统计这个目录（见 build.code_dir）
    dirs: dict[str, tuple[str, ...]] = {}
    for link in links:
        if path := code_dir(link):
            dirs[link.repo.lower()] = (*dirs.get(link.repo.lower(), ()), path)

    def settled(repo: str) -> bool:
        snap = old.get(repo.lower())
        return (
            snap is not None
            and snap.misses == 0
            and set(dirs.get(repo.lower(), ())) <= set(snap.dirs)  # 新的目录还没查过
            and classify(snap, cfg.classify).status == Status.RELEASED
        )

    primary = list(dict.fromkeys(link.repo for link in links))[: args.limit]
    due = [r for r in primary if due_today(r, settled(r), today, cfg.probe.released_every_days)]
    if not canary_ok(cfg.probe.canary_repo, cfg.probe):
        raise SystemExit(f"probe: 连 {cfg.probe.canary_repo} 都查不到，GitHub 或网络有问题，不保存")
    fresh = probe_many(due, cfg.probe, score, dirs)
    if reason := outage_reason(old, fresh, cfg.probe):
        raise SystemExit(f"probe: {reason}，像是 GitHub 出了问题，这次不保存")
    merged = {r.lower(): old[r.lower()] for r in primary if r.lower() in old}
    merged.update({s.repo.lower(): merge_snapshot(old.get(s.repo.lower()), s) for s in fresh})

    # 主链接查不到或没有代码：再试同一篇论文里的其他写法（见 links.fallback_repos）
    extra = list(
        dict.fromkeys(
            r
            for link in links
            if (snap := merged.get(link.repo.lower())) is not None
            and classify(snap, cfg.classify).status != Status.RELEASED
            for r in fallback_repos(link)
            if r.lower() not in merged
        )
    )
    for s in probe_many(extra, cfg.probe, score):
        merged[s.repo.lower()] = merge_snapshot(old.get(s.repo.lower()), s)

    snapshots = [_slim(s, cfg) for s in merged.values()]
    store.save_snapshots(args.venue, snapshots)
    happened = events.changes(old, snapshots, cfg.classify, today)
    events.append(store.path_for("events", args.venue), happened)
    status = Counter(classify(s, cfg.classify).status.value for s in snapshots)
    print(
        f"probe: 共 {len(snapshots)} 个仓库，今天检查了 {len(due)} 个主链接和 {len(extra)} 个"
        f"备选写法；{sum(1 for s in fresh if s.error)} 个出错（沿用上次结果），"
        f"{sum(1 for s in snapshots if s.pending)} 个第一次查不到（明天再确认），"
        f"{sum(1 for s in snapshots if s.branch)} 个代码在非默认分支；状态 {dict(status)}；"
        f"状态变化 {len(happened)} 个"
    )


def _slim(snap: RepoSnapshot, cfg: config.Config) -> RepoSnapshot:
    """已开源的仓库不保存 README：只有没兑现的仓库要从 README 里找"即将开源"的原话。

    README 占快照文件的七成，已开源仓库的 README 每次改动还会出现在每天的提交里。
    发布清单（tasks）是检查时从完整 README 里提取的，单独保存，不受影响。
    """
    if snap.readme and classify(snap, cfg.classify).status == Status.RELEASED:
        return replace(snap, readme="")
    return snap


def cmd_build(args: argparse.Namespace, cfg: config.Config) -> None:
    venue = cfg.venues[args.venue]
    site = build_venue(
        venue,
        store.load_papers(venue.key),
        store.load_links(venue.key),
        store.load_snapshots(venue.key),
        cfg.classify,
        date.today(),
        store.load_fulltexts(venue.key),
        overrides.load(store.OVERRIDES),
        cfg.repo_url,
    )
    site["events"] = events.for_site(
        events.load(store.path_for("events", venue.key)), site["rows"], date.today()
    )
    out = store.DATA_DIR / "site" / f"{venue.key}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(site, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"build: {site['checked']} 个仓库，状态分布 {site['counts']}")
    print(
        f"       写了'将会发布'的 {sum(site['counts_future'].values())} 个：{site['counts_future']}"
    )
    print(f"       没有仓库但有承诺：{site['no_repo_counts']}")
    if site["corrections"]:
        print(f"       人工更正 {site['corrections']} 条")


def cmd_schedule(args: argparse.Namespace, cfg: config.Config) -> None:
    """从 ccfddl 发现新公布日期的会议，写到 data/schedule.json。"""
    manual = {k: v for k, v in cfg.venues.items() if k not in cfg.auto_keys}
    found, failed = schedule.discover(cfg.auto_series, manual, ccfddl.fetch)
    path = config.DEFAULT_SCHEDULE
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    merged = schedule.merge(old, found, failed)
    path.write_text(json.dumps(merged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for key in sorted(set(merged) - set(old)):
        entry = merged[key]
        print(f"schedule: 新公布 {key}，开幕 {entry['conference_date']}（{entry['said']}）")
    if failed:
        print(f"schedule: 读取失败，保留原来的记录：{', '.join(failed)}")
    print(f"schedule: 自动加入的会议共 {len(merged)} 个")


def cmd_venues(args: argparse.Namespace, cfg: config.Config) -> None:
    """列出该处理的会议。

    held：已开幕，每月抓论文。due：开幕满 wait_days 天，每天检查仓库、上网站。
    """
    today = date.today()
    keys = cfg.held_venues(today) if args.when == "held" else cfg.due_venues(today)
    if args.with_data:
        keys = [k for k in keys if store.path_for("papers", k).exists()]
    print(json.dumps(keys) if args.json else " ".join(keys))


def _due_sites(cfg: config.Config) -> tuple[list[dict], list[Upcoming]]:
    """已到展示时间、且已生成数据的会议（按 config.toml 里的顺序），以及还没上线的会议。"""
    today = date.today()
    sites = []
    for key in cfg.due_venues(today):
        site_file = store.DATA_DIR / "site" / f"{key}.json"
        if site_file.exists():
            sites.append(json.loads(site_file.read_text(encoding="utf-8")))
    upcoming = [
        Upcoming(v.key, v.name, v.year, v.shown_from(cfg.wait_days).isoformat())
        for v in cfg.venues.values()
        if not v.due(today, cfg.wait_days)
    ]
    return sites, upcoming


def _load_audit_summary() -> dict | None:
    """优先读取修复后独立 holdout 与作者盲标；否则回退到基线 sample.csv + verify.csv。"""
    audit_dir = store.DATA_DIR / "audit"
    holdout_path = audit_dir / "holdout_20261220.csv"
    blind_path = audit_dir / "holdout_blind_20.csv"
    if holdout_path.exists() and blind_path.exists():
        return audit.summary(
            audit.read_csv(holdout_path),
            blind_rows=audit.read_csv(blind_path),
            label="2026-12-20",
        )
    sample_path = audit_dir / "sample.csv"
    verify_path = audit_dir / "verify.csv"
    if not (sample_path.exists() and verify_path.exists()):
        return None
    return audit.summary(audit.read_csv(sample_path), audit.read_csv(verify_path))


def cmd_render(args: argparse.Namespace, cfg: config.Config) -> None:
    """渲染已到展示时间、且已生成数据的会议（按 config.toml 里的顺序）。"""
    sites, upcoming = _due_sites(cfg)
    promise = re.compile("|".join(p.pattern for p in cfg.classify.promise_phrases), re.IGNORECASE)
    release_obs = release_time.collect_observations(cfg, store.DATA_DIR)
    release_groups = release_time.collect_by_tier(cfg, store.DATA_DIR)
    release_dates = release_time.load_first_code_dates(store.DATA_DIR)
    pages = render_site(
        sites,
        args.out,
        cfg.repo_url,
        promise,
        upcoming,
        cfg.wait_days,
        cfg.site_url,
        store.load_coverage(),
        release_obs=release_obs,
        release_groups=release_groups,
        release_dates=release_dates,
        audit_summary=_load_audit_summary(),
    )
    print(f"render: {len(sites)} 个会议，生成了 {len(pages)} 个页面，输出到 {args.out}")


def cmd_readme(args: argparse.Namespace, cfg: config.Config) -> None:
    """用和网站相同的数据，重新生成两个 README 里的统计数字（stats 标记之间的部分）。"""
    sites, upcoming = _due_sites(cfg)
    if not sites:
        print("readme: 还没有会议数据，不改 README")
        return
    root = store.DATA_DIR.parent
    fixes = overrides.load(store.OVERRIDES)
    corrections = (len(fixes), sum(1 for o in fixes.values() if o.issue))
    coverage = store.load_coverage()
    release_obs = release_time.collect_observations(cfg, store.DATA_DIR)
    release_groups = release_time.collect_by_tier(cfg, store.DATA_DIR)
    a_sum = _load_audit_summary()
    for lang, name in (("en", "README.md"), ("zh", "README.zh-CN.md")):
        path = root / name
        text = path.read_text(encoding="utf-8")
        new = readme.block(
            sites,
            upcoming,
            readme.SERIES_ORDER,
            date.today(),
            lang,
            corrections,
            coverage,
            release_obs=release_obs,
        )
        text = readme.replace_block(text, new)
        text = readme.replace_block(
            text, readme.threshold_block(sites, lang, cfg.classify.min_code_bytes)
        )
        if readme.A_START in text and a_sum is not None:
            new_audit = readme.audit_block(a_sum, lang)
            if new_audit != f"{readme.A_START}\n{readme.A_END}":
                text = readme.replace_block(text, new_audit)
        if readme.R_START in text and release_obs:
            svg_rel = f"docs/images/release-time.{lang}.svg"
            svg_out = root / svg_rel
            svg_out.parent.mkdir(parents=True, exist_ok=True)
            svg_out.write_text(
                release_time.render_svg(release_obs, lang=lang, groups=release_groups),
                encoding="utf-8",
            )
            text = readme.replace_block(
                text,
                readme.release_time_block(
                    release_obs, lang, svg_path=svg_rel, groups=release_groups
                ),
            )
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"readme: 更新了 {len(sites)} 个会议的数字")


def cmd_audit_sample(args: argparse.Namespace, cfg: config.Config) -> None:
    """抽人工抽查的样本，写成 CSV。已经存在的文件不覆盖，免得冲掉标注。"""
    if args.out.exists():
        raise SystemExit(f"{args.out} 已存在；要重新抽样，先把它移走")
    if args.blind_out and args.blind_out.exists():
        raise SystemExit(f"{args.blind_out} 已存在；要重新导出，先把它移走")
    exclude: set[tuple[str, str]] = set()
    for p in args.exclude:
        exclude |= audit.paper_keys(audit.read_csv(p))
    sites, _ = _due_sites(cfg)
    papers = {s["venue"]: store.read_jsonl(store.path_for("papers", s["venue"])) for s in sites}
    rows = audit.sample(sites, papers, args.random, args.flagged, args.seed, exclude=exclude)
    audit.write_csv(args.out, rows)
    msg = f"audit-sample: 抽了 {len(rows)} 篇，写到 {args.out}"
    if exclude:
        msg += f"（已排除 {len(exclude)} 篇既有样本）"
    print(msg)
    if args.blind_out:
        subset = rows[: args.blind_n] if args.blind_n else rows
        audit.write_blind_csv(args.blind_out, subset)
        print(f"audit-sample: 已导出 {len(subset)} 篇盲标 CSV 到 {args.blind_out}")


def cmd_audit_score(args: argparse.Namespace, cfg: config.Config) -> None:
    """把标注好的 CSV 和程序结果对比，打印准确率。"""
    rows = audit.read_csv(args.file)
    verify_path = args.file.with_name("verify.csv")
    verify_rows = (
        audit.read_csv(verify_path)
        if verify_path.exists() and args.file.name == "sample.csv"
        else None
    )
    print(audit.report(audit.score(rows), verify_rows))
    if args.compare:
        print()
        print(audit.format_agreement(audit.agreement(rows, audit.read_csv(args.compare))))


def cmd_release_time(args: argparse.Namespace, cfg: config.Config) -> None:
    """用 treeless clone 回溯首次代码提交日期，或输出 Kaplan-Meier 兑现曲线。"""
    rt_dir = store.DATA_DIR / "release_times"
    if args.report:
        venues = [args.venue] if args.venue else None
        rt_override = {args.venue: args.out} if (args.venue and args.out) else None
        obs = release_time.collect_observations(cfg, store.DATA_DIR, venues, rt_override)
        groups = None if args.venue else release_time.collect_by_tier(cfg, store.DATA_DIR)
        print(release_time.format_report(obs, groups=groups))
        if args.svg:
            args.svg.parent.mkdir(parents=True, exist_ok=True)
            args.svg.write_text(
                release_time.render_svg(obs, lang=args.lang, groups=groups),
                encoding="utf-8",
            )
            print(f"release-time: 已写出曲线图 {args.svg}")
        return
    if not args.venue:
        raise SystemExit("release-time: 抓取模式需要指定 --venue")
    out = args.out or (rt_dir / f"{args.venue}.jsonl")
    existing = {r["repo"].lower(): r for r in (store.read_jsonl(out) if out.exists() else [])}
    snaps = store.load_snapshots(args.venue)
    targets = [
        (s.repo, s.branch)
        for s in snaps
        if classify(s, cfg.classify).status == Status.RELEASED
        and (s.repo.lower() not in existing or existing[s.repo.lower()].get("error"))
    ]
    if args.sample and len(targets) > args.sample:
        rng = random.Random(args.seed)
        targets = rng.sample(targets, args.sample)
    if args.limit is not None:
        targets = targets[: args.limit]
    print(f"release-time: {args.venue} 需要抓取 {len(targets)} 个仓库（已有 {len(existing)} 个）")
    if targets:
        fresh = release_time.fetch_many(targets, cfg.probe, cfg.classify.code_extensions)
        for r in fresh:
            existing[r["repo"].lower()] = r
        rows = [existing[k] for k in sorted(existing)]
        store.write_jsonl(out, rows)
        errs = sum(1 for r in fresh if r.get("error"))
        found = sum(1 for r in fresh if r.get("first_code"))
        print(f"release-time: 完成 {len(fresh)} 个（找到代码日期 {found} 个，出错 {errs} 个）")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scs")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("schedule")
    sub.add_parser("readme")
    p = sub.add_parser("harvest")
    p.add_argument("--out", type=Path, required=True, help="粗筛后的记录（JSON Lines）")
    p.add_argument(
        "--state", type=Path, help="写入本次拉到的日期，全部成功后再存到 data/harvest.json"
    )
    for name in ("papers", "fulltext", "links", "probe", "build", "render", "venues"):
        p = sub.add_parser(name)
        if name == "venues":
            p.add_argument("--when", choices=("held", "due"), default="due")
            p.add_argument("--with-data", action="store_true", help="只要已经抓过论文的")
            p.add_argument("--json", action="store_true")
            continue
        p.add_argument("--venue", required=name != "render")
        if name in ("papers", "fulltext"):
            p.add_argument("--dump", type=Path, help="读取已保存的原始数据，不联网")
        if name == "papers":
            p.add_argument("--harvest", type=Path, help="harvest 命令的输出；增量合并")
        if name == "fulltext":
            p.add_argument("--minutes", type=float, default=None, help="最多抓多久（分钟）")
        if name in ("fulltext", "probe"):
            p.add_argument("--limit", type=int, default=None, help="只处理前 N 个（调试用）")
        if name == "render":
            p.add_argument("--out", type=Path, default=store.DATA_DIR.parent / "public")
    p = sub.add_parser("audit-sample")
    p.add_argument("--out", type=Path, default=store.DATA_DIR / "audit" / "sample.csv")
    p.add_argument("--random", type=int, default=120, help="从全部论文里随机抽多少篇")
    p.add_argument("--flagged", type=int, default=80, help="从判为未兑现的论文里抽多少篇")
    p.add_argument("--seed", type=int, default=20261217)
    p.add_argument(
        "--exclude",
        type=Path,
        action="append",
        default=[],
        help="排除已有抽查 CSV 中的论文，保证独立 holdout",
    )
    p.add_argument("--blind-out", type=Path, default=None, help="同时导出不含程序结果的盲标 CSV")
    p.add_argument("--blind-n", type=int, default=None, help="盲标 CSV 只取前 N 条（已打乱顺序）")
    p = sub.add_parser("audit-score")
    p.add_argument("--file", type=Path, default=store.DATA_DIR / "audit" / "sample.csv")
    p.add_argument(
        "--compare",
        type=Path,
        default=None,
        help="与另一份独立标注（如作者盲标）对比并计算一致率与 Cohen's kappa",
    )
    p = sub.add_parser("release-time")
    p.add_argument("--venue", default=None)
    p.add_argument("--limit", type=int, default=None, help="最多抓取 N 个仓库")
    p.add_argument("--sample", type=int, default=None, help="随机抽样 N 个已开源仓库")
    p.add_argument("--seed", type=int, default=20261219)
    p.add_argument("--report", action="store_true", help="从已有记录输出 Kaplan-Meier 报告")
    p.add_argument("--svg", type=Path, default=None, help="报告模式下导出 SVG 曲线图")
    p.add_argument("--lang", choices=("en", "zh"), default="en")
    p.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    cfg = config.load()
    commands = {
        "papers": cmd_papers,
        "harvest": cmd_harvest,
        "fulltext": cmd_fulltext,
        "links": cmd_links,
        "probe": cmd_probe,
        "build": cmd_build,
        "render": cmd_render,
        "venues": cmd_venues,
        "schedule": cmd_schedule,
        "readme": cmd_readme,
        "audit-sample": cmd_audit_sample,
        "audit-score": cmd_audit_score,
        "release-time": cmd_release_time,
    }
    commands[args.command](args, cfg)
