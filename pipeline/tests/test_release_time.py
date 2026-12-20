import math

from scs import config, release_time

CODE_EXTS = config.load().classify.code_extensions


def test_parse_first_code_commit():
    log = (
        "COMMIT 2025-01-10T12:00:00+00:00\n"
        "README.md\n"
        "assets/jquery-3.5.1.js\n"
        "\n"
        "COMMIT 2025-02-01T08:30:00+00:00\n"
        "src/train.py\n"
        "LICENSE\n"
        "\n"
        "COMMIT 2025-03-01T00:00:00+00:00\n"
        "eval.py\n"
    )
    assert release_time.parse_first_code_commit(log, CODE_EXTS) == ("2025-01-10", "2025-02-01")
    assert release_time.parse_first_code_commit("", CODE_EXTS) == ("", "")
    only_docs = "COMMIT 2025-01-01T00:00:00Z\nREADME.md\n"
    assert release_time.parse_first_code_commit(only_docs, CODE_EXTS) == ("2025-01-01", "")


def test_days_since_conference():
    assert release_time.days_since_conference("2025-04-24", "2025-04-24") == 0
    assert release_time.days_since_conference("2025-04-24", "2025-05-04") == 10
    assert release_time.days_since_conference("2025-04-24", "2025-04-14") == -10


def test_kaplan_meier_exact_with_censoring_and_pre_opening():
    # N=5:
    #   (-10, True)  -> t <= 0 初始步放出: S(0) = 4/5 = 0.8
    #   (50, True)   -> t=50 风险集 4, d=1: S(50) = 0.8 * 3/4 = 0.6
    #   (100, False) -> t=100 删失 1: 之后风险集 2
    #   (200, True)  -> t=200 风险集 2, d=1: S(200) = 0.6 * 1/2 = 0.3
    #   (400, False) -> t=400 删失 1: S(365) = 0.3
    obs = [(-10, True), (50, True), (100, False), (200, True), (400, False)]
    res = {r["day"]: r for r in release_time.kaplan_meier(obs, (0, 90, 180, 365))}
    assert math.isclose(res[0]["rate"], 0.2)
    assert math.isclose(res[90]["rate"], 0.4)
    assert math.isclose(res[180]["rate"], 0.4)
    assert math.isclose(res[365]["rate"], 0.7)
    assert res[0]["at_risk"] == 4
    assert res[90]["at_risk"] == 3
    assert res[180]["at_risk"] == 2
    assert res[365]["at_risk"] == 1
    assert 0.0 <= res[365]["lo"] <= res[365]["rate"] <= res[365]["hi"] <= 1.0


def test_conditional_release_and_format_report():
    # 在第 90 天后仍在随访的 3 个仓库：(100, False), (200, True), (400, False)
    # 到第 180 天兑现 0/3 = 0%，到第 365 天（风险集 2）兑现 1/2 = 50%
    obs = [(-10, True), (50, True), (100, False), (200, True), (400, False)]
    cond = {r["day"]: r for r in release_time.conditional_release(obs, 90, (180, 365))}
    assert math.isclose(cond[180]["rate"], 0.0)
    assert math.isclose(cond[365]["rate"], 0.5)
    text = release_time.format_report(obs)
    assert "Kaplan-Meier" in text and "条件兑现率" in text and "50.0%" in text


def test_kaplan_meier_empty():
    res = release_time.kaplan_meier([], (0, 90))
    assert res == [
        {"day": 0, "rate": 0.0, "lo": 0.0, "hi": 0.0, "at_risk": 0},
        {"day": 90, "rate": 0.0, "lo": 0.0, "hi": 0.0, "at_risk": 0},
    ]


def test_render_svg():
    obs = [(-10, True), (50, True), (100, False), (200, True), (400, False)]
    en = release_time.render_svg(obs, lang="en")
    assert en.startswith("<svg ") and en.endswith("</svg>")
    assert "Day 90 shown" in en and "40.0%" in en and "70.0%" in en
    zh = release_time.render_svg(obs, lang="zh")
    assert zh.startswith("<svg ") and "90 天展示门槛" in zh
    empty_en = release_time.render_svg([], lang="en")
    assert "No data yet" in empty_en
    empty_zh = release_time.render_svg([], lang="zh")
    assert "暂无数据" in empty_zh


def test_tier_of_and_multi_tier_svg():
    assert release_time.tier_of("iclr2025") == "ml"
    assert release_time.tier_of("eccv2026") == "cv"
    assert release_time.tier_of("emnlp2024") == "nlp"
    assert release_time.tier_of("acmmm2025") == "ai"
    assert release_time.tier_of("unknown2025") == ""

    obs = [(-10, True), (50, True), (100, False), (200, True), (400, False)]
    groups = {
        "ml": [(-10, True), (50, True)],
        "cv": [(100, False), (200, True)],
        "nlp": [(400, False)],
        "ai": [(-5, True), (150, True)],
    }
    en = release_time.render_svg(obs, lang="en", groups=groups)
    assert 'height="336"' in en
    for tier in ("ml", "cv", "nlp", "ai"):
        assert f'data-tier="{tier}"' in en
    assert "All" in en and "AI &amp; MM" in en
    zh = release_time.render_svg(obs, lang="zh", groups=groups)
    assert "机器学习" in zh and "自然语言处理" in zh and "综合/多媒体" in zh

    report = release_time.format_report(obs, groups=groups)
    assert "分领域 Kaplan-Meier" in report and "自然语言处理" in report


def test_load_first_code_dates(tmp_path):
    rt_dir = tmp_path / "release_times"
    rt_dir.mkdir()
    (rt_dir / "iclr2025.jsonl").write_text(
        '{"repo":"Org/Repo","first_commit":"2025-01-01","first_code":"2025-02-01","error":""}\n'
        '{"repo":"Org/Bad","first_commit":"","first_code":"","error":"timeout"}\n'
        '{"repo":"Org/NoCode","first_commit":"2025-01-01","first_code":"","error":""}\n',
        encoding="utf-8",
    )
    assert release_time.load_first_code_dates(tmp_path) == {("iclr2025", "org/repo"): "2025-02-01"}


def test_fetch_release_date_passes_m_flag(monkeypatch):
    from scs.config import ProbeConfig

    seen_args = []

    class FakeProc:
        def __init__(self, rc=0, stdout="", stderr=""):
            self.returncode = rc
            self.stdout = stdout
            self.stderr = stderr

    def fake_git(args, cwd=None, timeout=60):
        seen_args.append(args)
        if args[0] == "log":
            return FakeProc(stdout="COMMIT 2025-02-01T00:00:00+00:00\ntrain.py\n")
        return FakeProc()

    monkeypatch.setattr(release_time, "_git", fake_git)
    cfg = ProbeConfig(
        workers=1, timeout_seconds=10, blob_limit_bytes=1024, readme_chars=100, max_listing_files=10
    )
    res = release_time.fetch_release_date("a/b", cfg, CODE_EXTS)
    assert res["first_code"] == "2025-02-01"
    log_cmd = next(a for a in seen_args if a[0] == "log")
    assert "--first-parent" in log_cmd and "-m" in log_cmd
