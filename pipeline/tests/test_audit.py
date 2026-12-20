from scs import audit


def _site(venue, rows, no_repo=()):
    return {"venue": venue, "rows": rows, "no_repo": list(no_repo)}


def _row(pid, repo, status):
    return {
        "paper_id": pid,
        "repo": repo,
        "status": status,
        "paper_sentence": "Code: x",
        "checked_at": "2026-12-01",
    }


def _papers(venue, n):
    return [
        {"paper_id": f"{venue}:{i}", "url": f"https://arxiv.org/abs/{i}", "title": f"T{i}"}
        for i in range(n)
    ]


SITES = [
    _site(
        "a",
        [
            _row("a:0", "o/r0", "released"),
            _row("a:1", "o/r1", "empty"),
            _row("a:2", "o/r2", "gone"),
        ],
    ),
    _site("b", [_row("b:3", "o/r3", "partial")], [{"paper_id": "b:4"}]),
]
PAPERS = {"a": _papers("a", 3) + _papers("a", 0), "b": _papers("b", 6)[3:]}


def test_sample_is_stable_and_flagged_rows_are_undelivered_and_not_duplicated():
    one = audit.sample(SITES, PAPERS, n_random=2, n_flagged=10, seed=1)
    two = audit.sample(SITES, PAPERS, n_random=2, n_flagged=10, seed=1)
    assert one == two
    random_rows = [r for r in one if r["stratum"] == "random"]
    flagged = [r for r in one if r["stratum"] == "flagged"]
    assert len(random_rows) == 2
    assert all(r["our_status"] in audit.UNDELIVERED for r in flagged)
    papers = [r["paper"] + r["venue"] for r in one]
    assert len(papers) == len(set(papers))
    statuses = {r["our_status"] for r in audit.sample(SITES, PAPERS, n_random=6, n_flagged=0)}
    assert {"none", "no_repo", "released"} <= statuses  # 没找到仓库的论文也会被抽到
    assert [r["n"] for r in one] == [str(i) for i in range(1, len(one) + 1)]


def test_csv_round_trip(tmp_path):
    rows = audit.sample(SITES, PAPERS, n_random=3, n_flagged=1, seed=2)
    path = tmp_path / "s.csv"
    audit.write_csv(path, rows)
    assert audit.read_csv(path) == rows


def _done(stratum, ours, status, truth, has_code=""):
    return {
        "stratum": stratum,
        "our_repo": ours,
        "our_status": status,
        "true_repo": truth,
        "true_has_code": has_code,
    }


def test_score_counts_links_and_status():
    rows = [
        _done("random", "o/a", "released", "https://github.com/O/A", "有"),  # 同一个仓库，判断对
        _done("random", "o/b", "released", "o/c", "有"),  # 找错仓库，不算状态
        _done("random", "o/d", "released", "无"),  # 多找
        _done("random", "", "none", "o/e", "有"),  # 漏找
        _done("random", "", "none", "无"),
        _done("flagged", "o/f", "empty", "o/f", "无"),  # 判为未兑现，确实没有
        _done("flagged", "o/g", "gone", "o/g", "有"),  # 判错
        _done("flagged", "o/h", "partial", "o/h", "后补"),  # 检查时没错
        _done("flagged", "o/i", "empty", ""),  # 还没标
        _done("flagged", "o/j", "empty", "o/j", "在别处"),  # README 指向别处，判为未兑现算错
        _done("flagged", "o/k", "gone", "o/k-", "有"),  # 仓库名抄错了
    ]
    s = audit.score(rows)
    assert s["done"] == 10
    assert s["status"][("flagged", "repo")] == 1
    assert dict(s["links"]) == {"same": 1, "different": 1, "extra": 1, "missed": 1, "both_none": 1}
    assert s["status"][("random", "right")] == 1
    assert s["status"][("flagged", "right")] == 1
    assert s["status"][("flagged", "wrong")] == 2
    assert s["status"][("flagged", "later")] == 1
    text = audit.report(s)
    assert "1/3 = 33%" in text  # 链接准确率：找到 3 个，对 1 个
    assert "2/4 = 50%" in text  # flagged：对 1 + 后补 1，共 4
    assert "2/5 = 40%" in text  # 连同找错仓库的一起算

    verify = [{"ok": "对"}, {"ok": "不对"}, {"ok": ""}]
    assert audit.verify_stats(verify) == {"total": 3, "done": 2, "ok": 1, "wrong": 1}
    sum_ = audit.summary(rows, verify)
    assert sum_["precision"] == (1, 3)
    assert sum_["recall"] == (1, 3)
    assert sum_["flagged_ppv"] == (2, 5)
    assert sum_["flagged_ppv_same_repo"] == (2, 4)
    assert sum_["verify"] == {"total": 3, "done": 2, "ok": 1, "wrong": 1}
    report_with_v = audit.report(s, verify)
    assert "已核对 2 / 3 行" in report_with_v and "同意 1，不同意 1" in report_with_v


def test_sample_exclude_and_blind_csv(tmp_path):
    base = audit.sample(SITES, PAPERS, n_random=2, n_flagged=1, seed=1)
    excluded = audit.paper_keys(base)
    holdout = audit.sample(SITES, PAPERS, n_random=5, n_flagged=5, seed=2, exclude=excluded)
    assert not (audit.paper_keys(holdout) & excluded)

    blind_path = tmp_path / "blind.csv"
    audit.write_blind_csv(blind_path, holdout[:2])
    blind_rows = audit.read_csv(blind_path)
    assert len(blind_rows) == 2
    assert list(blind_rows[0].keys()) == audit.BLIND_FIELDS
    for hidden in ("stratum", "our_repo", "our_status", "our_sentence"):
        assert hidden not in blind_rows[0]


def test_cohens_kappa_and_agreement():
    assert audit.cohens_kappa([]) is None
    assert audit.cohens_kappa([(True, True), (True, True)]) is None
    assert audit.cohens_kappa([(True, True), (False, False)]) == 1.0
    assert audit.cohens_kappa([(True, True), (True, False), (False, True), (False, False)]) == 0.0
    k = audit.cohens_kappa(
        [(True, True)] * 3 + [(False, False)] * 5 + [(True, False), (False, True)]
    )
    assert round(k, 3) == 0.583

    a = [
        {
            "venue": "v",
            "paper": "p1",
            "true_repo": "o/r1",
            "true_has_code": "无",
        },
        {
            "venue": "v",
            "paper": "p2",
            "true_repo": "o/r2",
            "true_has_code": "有",
        },
        {
            "venue": "v",
            "paper": "p3",
            "true_repo": "无",
            "true_has_code": "",
        },
        {
            "venue": "v",
            "paper": "p4",
            "true_repo": "",  # 未标，跳过
            "true_has_code": "",
        },
    ]
    b = [
        {
            "venue": "v",
            "paper": "p1",
            "true_repo": "https://github.com/O/R1",
            "true_has_code": "后补",  # 检查时同样未兑现
        },
        {
            "venue": "v",
            "paper": "p2",
            "true_repo": "o/r2",
            "true_has_code": "有",
        },
        {
            "venue": "v",
            "paper": "p3",
            "true_repo": "o/r3",
            "true_has_code": "无",
        },
    ]
    ag = audit.agreement(a, b)
    assert ag["n"] == 3 and ag["repo_agree"] == 2 and ag["status_agree"] == 2
    text = audit.format_agreement(ag)
    assert "重叠 3 行" in text and "Cohen's κ" in text
