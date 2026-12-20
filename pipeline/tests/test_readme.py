from datetime import date

import pytest

from scs import readme
from scs.render_index import Upcoming


def site(venue, name, date_, rows):
    return {
        "venue": venue,
        "name": name,
        "conference_date": date_,
        "papers": len(rows) * 2,
        "counts": {
            s: sum(r["status"] == s for r in rows)
            for s in ("released", "partial", "data_only", "empty", "gone", "unknown")
        },
        "rows": rows,
        "no_repo": [{"paper_id": "x", "title": "t", "kind": "no_link", "promised_days": 1}],
    }


def row(status, days=100, future=False):
    return {
        "paper_id": "p",
        "title": "t",
        "repo": "a/b",
        "status": status,
        "promised_days": days,
        "future": future,
    }


SITES = [
    site(
        "iclr2025",
        "ICLR 2025",
        "2025-04-24",
        [row("released")] * 18 + [row("empty", 400, future=True), row("gone", 400)],
    ),
    site("cvpr2025", "CVPR 2025", "2025-06-11", [row("released")] * 9 + [row("partial")]),
]


def test_numbers_match_the_rows():
    f = readme.facts(SITES, readme.SERIES_ORDER)
    assert (f["with_repo"], f["bad"], f["bad_old"], f["bad_future"]) == (30, 3, 2, 1)
    assert f["by_year"] == {"2025": [3, 30]}


def test_block_has_rates_upcoming_dates_and_details():
    up = [Upcoming("iclr2026", "ICLR 2026", "2026", "2026-07-25")]
    zh = readme.block(SITES, up, readme.SERIES_ORDER, date(2026, 12, 17), "zh")
    assert "| ICLR | 10.0% |" in zh and "| CVPR | 10.0% |" in zh
    assert "**10.0%**" in zh  # 合计
    assert "7 月 25 日上线" not in zh  # 2026 年还没有任何数据，不列这一年
    assert "| ICLR 2025 | – | 40 | – | 20 | 1 | 0 | 1 | 2 (10.0%) |" in zh
    assert "约占" not in zh  # 没有官方录用数时不写覆盖率
    assert zh.startswith(readme.START) and zh.endswith(readme.END)


def test_replace_block_only_touches_the_marked_part():
    text = f"head\n{readme.START}\nold\n{readme.END}\ntail\n"
    assert readme.replace_block(text, f"{readme.START}\nnew\n{readme.END}") == (
        f"head\n{readme.START}\nnew\n{readme.END}\ntail\n"
    )


def test_missing_markers_are_an_error():
    with pytest.raises(ValueError):
        readme.replace_block("no markers here", "x")


# ---------- 置信区间、跨年比较、阈值敏感性 ----------


def test_wilson_interval():
    lo, hi = readme.wilson(47, 1295)  # ICLR 2026
    assert round(100 * lo, 1) == 2.7 and round(100 * hi, 1) == 4.8
    assert readme.wilson(0, 0) == (0.0, 0.0)
    assert readme.wilson(0, 50)[0] == 0.0


def edition(venue, name, year, bad, total):
    rows = [row("empty")] * bad + [row("released")] * (total - bad)
    return site(venue, name, f"{year}-05-01", rows)


def test_over_time_compares_editions_of_the_same_conference():
    sites = [
        edition("iclr2024", "ICLR 2024", 2024, 3, 100),
        edition("iclr2026", "ICLR 2026", 2026, 4, 100),
        edition("cvpr2024", "CVPR 2024", 2024, 1, 400),
        edition("cvpr2026", "CVPR 2026", 2026, 40, 400),  # 差别明显
        edition("iccv2025", "ICCV 2025", 2025, 5, 100),  # 只有一届，不参加比较
    ]
    ot = readme.over_time(readme.facts(sites, readme.SERIES_ORDER))
    assert (ot["series"], ot["lower"], ot["clear"]) == (2, 2, 1)
    assert ot["example"][0]["series"] == "cvpr"  # 论文最多的会议做例子


def test_block_says_so_when_differences_are_within_error():
    sites = [
        edition("iclr2024", "ICLR 2024", 2024, 3, 100),
        edition("iclr2026", "ICLR 2026", 2026, 4, 100),
    ]
    zh = readme.block(sites, [], readme.SERIES_ORDER, date(2026, 12, 17), "zh", (6, 1))
    assert "时间久了，比例也只降一点" in zh and "误差范围内" in zh
    assert "人工更正 6 条" in zh and "其中 1 条来自" in zh
    assert "| 95% 区间 |" in zh


def test_threshold_block():
    s = edition("iclr2025", "ICLR 2025", 2025, 2, 100)
    s["undelivered_at"] = {"1000": 1, "5000": 2, "20000": 5}
    zh = readme.threshold_block([s], "zh")
    assert "| 2025 | 1.0% | 2.0% | 5.0% |" in zh and "5 KB（采用）" in zh
    text = f"a\n{readme.T_START}\nOLD-TABLE\n{readme.T_END}\nb\n{readme.START}\nx\n{readme.END}\n"
    out = readme.replace_block(text, zh)
    assert "OLD-TABLE" not in out and f"{readme.START}\nx\n{readme.END}" in out


def test_threshold_block_includes_boundary_sensitivity_note():
    s = edition("iclr2025", "ICLR 2025", 2025, 10, 100)
    s["undelivered_at"] = {"1000": 9, "5000": 10, "20000": 15}
    s["boundary"] = {"external": 3, "survey": 2, "either": 4}
    zh = readme.threshold_block([s], "zh")
    assert "外部下载链接" in zh and "去重 4 篇" in zh and "10.0% 降为 6.0%" in zh
    en = readme.threshold_block([s], "en")
    assert "4 unique in total" in en and "from 10.0% to 6.0%" in en

    s["boundary"] = {"external": 3, "survey": 0, "either": 3}
    zh_only_ext = readme.threshold_block([s], "zh")
    assert "既写了即将开源、又附有外部下载链接" in zh_only_ext and "综述" not in zh_only_ext
    en_only_ext = readme.threshold_block([s], "en")
    assert "pending-code promise with external download" in en_only_ext
    assert "survey" not in en_only_ext


def test_audit_block_renders_only_when_verify_complete():
    incomplete = {
        "sample_done": 200,
        "precision": (72, 72),
        "recall": (72, 75),
        "flagged_ppv": (64, 80),
        "flagged_ppv_same_repo": (64, 78),
        "verify": {"total": 40, "done": 10, "ok": 10, "wrong": 0},
    }
    assert readme.audit_block(incomplete, "zh") == f"{readme.A_START}\n{readme.A_END}"

    complete = {**incomplete, "verify": {"total": 40, "done": 40, "ok": 39, "wrong": 1}}
    zh = readme.audit_block(complete, "zh")
    assert "40/40 篇" in zh and "72/72 = 100%" in zh and "64/80 = 80%" in zh
    en = readme.audit_block(complete, "en")
    assert "40/40 rows" in en and "72/75 = 96%" in en and "95% CI" in en
    text = f"head\n{readme.A_START}\nOLD\n{readme.A_END}\ntail\n"
    assert "OLD" not in readme.replace_block(text, en)

    holdout = {
        "sample_done": 200,
        "precision": (64, 65),
        "recall": (64, 69),
        "flagged_ppv": (72, 80),
        "flagged_ppv_same_repo": (72, 78),
        "verify": {"total": 0, "done": 0, "ok": 0, "wrong": 0},
        "label": "2026-12-20",
        "blind": {"n": 20, "repo_agree": 17, "status_agree": 19, "status_kappa": 0.875},
    }
    zh_h = readme.audit_block(holdout, "zh")
    assert "Cohen's κ = 0.875" in zh_h and "72/80 = 90%" in zh_h and "72/78 = 92%" in zh_h
    en_h = readme.audit_block(holdout, "en")
    assert "Cohen's κ = 0.875" in en_h and "72/80 = 90%" in en_h and "holdout_blind_20.csv" in en_h


def test_release_time_block():
    assert readme.release_time_block([], "en") == f"{readme.R_START}\n{readme.R_END}"
    obs = [(-10, True), (50, True), (100, False), (200, True), (400, False)]
    en = readme.release_time_block(obs, "en", svg_path="docs/images/release-time.en.svg")
    assert "docs/images/release-time.en.svg" in en
    assert "Day 90" in en and "40.0%" in en and "50.0% by day 365" in en
    assert "upper bound" in en
    zh = readme.release_time_block(obs, "zh", svg_path="docs/images/release-time.zh.svg")
    assert "docs/images/release-time.zh.svg" in zh
    assert "开幕后 90 天" in zh and "第 365 天 50.0%" in zh
    assert "上界" in zh
    groups = {"ml": [(-10, True), (200, True)], "nlp": [(100, False), (400, False)]}
    en_g = readme.release_time_block(obs, "en", groups=groups)
    assert "By research area:" in en_g and "ML (NeurIPS/ICLR/ICML)" in en_g
    assert "NLP (ACL/EMNLP)" in en_g
    zh_g = readme.release_time_block(obs, "zh", groups=groups)
    assert "分领域对比：" in zh_g and "机器学习（NeurIPS/ICLR/ICML）" in zh_g
    text = f"head\n{readme.R_START}\nOLD\n{readme.R_END}\ntail\n"
    assert "OLD" not in readme.replace_block(text, zh)


def test_block_uses_kaplan_meier_bullet_when_release_obs_given():
    obs = [(-10, True), (50, True), (100, False), (200, True), (400, False)]
    zh = readme.block(SITES, [], readme.SERIES_ORDER, date(2026, 12, 20), "zh", release_obs=obs)
    assert "按首次代码提交时间追踪同一批仓库" in zh and "这是不同届论文之间的比较" not in zh
    assert "开幕当天已有 20.0%" in zh and "第 90 天升至 40.0%" in zh
    assert "50.0% 在第 365 天前补上" in zh
    en = readme.block(SITES, [], readme.SERIES_ORDER, date(2026, 12, 20), "en", release_obs=obs)
    assert "Tracking the same repositories by first code commit" in en
    assert "different editions" not in en


def test_coverage_uses_official_counts_and_names_lowest_conferences():
    cov = {
        "iclr2025": {"accepted": 100, "source": "https://a"},
        "cvpr2025": {"accepted": 40, "source": "https://b"},
    }
    zh = readme.block(SITES, [], readme.SERIES_ORDER, date(2026, 12, 17), "zh", (0, 0), cov)
    # ICLR 40/100，CVPR 20/40：合计 60/140 = 43%，各会议 40%–50%
    assert "约占 43%（各会议 40%–50%" in zh
    assert "| ICLR 2025 | [100](https://a) | 40 | 40.0% |" in zh
    assert "覆盖率最低的 ICLR、CVPR 受" in zh
