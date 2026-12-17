"""检查结果的合并、故障判断、检查频率、分支筛选。都是纯函数，不联网。"""

from datetime import date

from scs.config import ProbeConfig
from scs.models import RepoSnapshot
from scs.probe import candidate_branches, due_today, merge_snapshot, outage_reason

T = "2026-12-17T02:17:00+00:00"
CFG = ProbeConfig(
    workers=1, timeout_seconds=1, blob_limit_bytes=1, readme_chars=1, max_listing_files=1
)


def exists(repo="a/b", **kw):
    return RepoSnapshot(repo, T, True, ext_bytes={".py": 9000}, **kw)


def missing(repo="a/b", **kw):
    return RepoSnapshot(repo, T, False, **kw)


def error(repo="a/b"):
    return RepoSnapshot(repo, T, False, error="timeout")


# ---------- merge_snapshot ----------


def test_error_keeps_previous_facts():
    old = exists()
    assert merge_snapshot(old, error()) is old


def test_error_without_history_stays_unknown():
    assert merge_snapshot(None, error()).error == "timeout"


def test_first_miss_keeps_previous_facts_and_waits():
    merged = merge_snapshot(exists(), missing())
    assert merged.exists and merged.misses == 1
    assert merged.ext_bytes == {".py": 9000}


def test_second_miss_confirms_gone():
    merged = merge_snapshot(exists(misses=1), missing())
    assert merged.gone and merged.misses == 2 and not merged.pending


def test_first_miss_of_new_repo_is_pending_not_gone():
    merged = merge_snapshot(None, missing())
    assert merged.pending


def test_repo_already_gone_in_old_data_stays_gone():
    # 旧数据里的失效仓库没有 misses 字段（读出来是 0）
    merged = merge_snapshot(missing(), missing())
    assert merged.gone and not merged.pending


def test_coming_back_resets_misses():
    merged = merge_snapshot(exists(misses=1), exists())
    assert merged.misses == 0


def test_miss_after_error_is_only_pending():
    merged = merge_snapshot(error(), missing())
    assert merged.pending


# ---------- outage_reason ----------


def test_normal_day_is_not_an_outage():
    old = {f"o/r{i}": exists(f"o/r{i}") for i in range(200)}
    new = [exists(f"o/r{i}") for i in range(198)] + [missing("o/r198"), missing("o/r199")]
    assert outage_reason(old, new, CFG) == ""


def test_mass_vanishing_is_an_outage():
    # 2026-12-14：约 84% 的仓库在同一次检查里"不存在"
    old = {f"o/r{i}": exists(f"o/r{i}") for i in range(200)}
    new = [missing(f"o/r{i}") for i in range(168)] + [exists(f"o/r{i}") for i in range(168, 200)]
    assert "168" in outage_reason(old, new, CFG)


def test_new_repos_missing_do_not_count_as_vanished():
    new = [missing(f"o/r{i}") for i in range(50)]
    assert outage_reason({}, new, CFG) == ""


def test_mass_errors_are_an_outage():
    old = {f"o/r{i}": exists(f"o/r{i}") for i in range(100)}
    new = [error(f"o/r{i}") for i in range(30)] + [exists(f"o/r{i}") for i in range(30, 100)]
    assert "出错" in outage_reason(old, new, CFG)


# ---------- due_today ----------


def test_unsettled_repos_are_checked_every_day():
    assert all(due_today("a/b", False, date(2026, 12, d), 7) for d in range(1, 15))


def test_settled_repo_is_checked_once_a_week():
    days = [d for d in range(1, 29) if due_today("a/b", True, date(2026, 12, d), 7)]
    assert len(days) == 4 and all(b - a == 7 for a, b in zip(days, days[1:], strict=False))


def test_settled_repos_are_spread_over_the_week():
    repos = [f"owner/repo{i}" for i in range(700)]
    per_day = sum(due_today(r, True, date(2026, 12, 17), 7) for r in repos)
    assert 70 < per_day < 130


def test_every_day_setting_checks_everything():
    assert due_today("a/b", True, date(2026, 12, 17), 1)


# ---------- candidate_branches ----------


def test_candidate_branches_skip_default_and_web_and_bot_branches():
    heads = "".join(
        f"{i:040x}\trefs/heads/{name}\n"
        for i, name in enumerate(
            [
                "main",
                "gh-pages",
                "website",
                "project-page",
                "dependabot/pip/torch-2.7.0",
                "copilot/fix-readme",
                "someone-patch-1",
                "code",
                "FedTSP_CVPR2026",
            ]
        )
    )
    assert candidate_branches(heads, "main") == ["FedTSP_CVPR2026", "code"]
