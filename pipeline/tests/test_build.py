from datetime import date

from scs import config
from scs.build import build_venue
from scs.models import Paper, RepoLink, RepoSnapshot

CFG = config.load()


def snap(repo, exists=True, code=0):
    return RepoSnapshot(
        repo, "2026-11-08T00:00:00", exists, ext_bytes={".py": code} if code else {}
    )


def test_gone_repository_falls_back_to_another_spelling_in_the_paper():
    paper = Paper("arxiv:1", "iclr2025", "T", "u", "2025-01-01", "")
    links = [RepoLink("arxiv:1", "fkluger/parsacare", ("fkluger/parsacare", "fkluger/parsac"))]
    snaps = [snap("fkluger/parsacare", exists=False), snap("fkluger/parsac", code=50_000)]
    site = build_venue(
        CFG.venues["iclr2025"], [paper], links, snaps, CFG.classify, date(2026, 11, 8)
    )
    row = site["rows"][0]
    assert (row["status"], row["repo"], row["linked_repo"]) == (
        "released",
        "fkluger/parsac",
        "fkluger/parsacare",
    )
    # 备选也不存在时仍然是 gone
    snaps = [snap("fkluger/parsacare", exists=False), snap("fkluger/parsac", exists=False)]
    site = build_venue(
        CFG.venues["iclr2025"], [paper], links, snaps, CFG.classify, date(2026, 11, 8)
    )
    assert site["rows"][0]["status"] == "gone" and site["rows"][0]["linked_repo"] == ""


def test_boundary_counts_external_links_and_surveys_with_dedup():
    from scs.build import is_survey_list
    from scs.checklist import has_download_link

    assert has_download_link("Model: https://huggingface.co/org/model") is True
    assert (
        has_download_link("Download: https://storage.googleapis.com/librispeech_long/v0_1.tar.gz")
        is True
    )
    assert has_download_link("<!-- https://huggingface.co/org/model -->") is False
    assert is_survey_list("org/Awesome-LLM-Judge", "A Paper") is True
    assert is_survey_list("org/myrepo", "A Survey of Methods") is True
    assert is_survey_list("org/surveyor", "Object Detection") is False

    papers = [
        Paper("arxiv:1", "iclr2025", "A Survey of X", "u", "2025-01-01", ""),
        Paper("arxiv:2", "iclr2025", "Dataset Paper", "u", "2025-01-01", ""),
        Paper("arxiv:3", "iclr2025", "Normal Empty", "u", "2025-01-01", ""),
        Paper("arxiv:4", "iclr2025", "Released Survey", "u", "2025-01-01", ""),
    ]
    links = [
        RepoLink("arxiv:1", "a/awesome-x", ("a/awesome-x",)),
        RepoLink("arxiv:2", "a/ds", ("a/ds",)),
        RepoLink("arxiv:3", "a/empty", ("a/empty",)),
        RepoLink("arxiv:4", "a/survey-done", ("a/survey-done",)),
    ]
    snaps = [
        RepoSnapshot(
            "a/awesome-x", "t", True, readme="Data at https://huggingface.co/datasets/a/x"
        ),
        RepoSnapshot(
            "a/ds",
            "t",
            True,
            ext_bytes={".py": 500},
            readme="Code coming soon! Download: https://drive.google.com/abc",
        ),
        RepoSnapshot("a/empty", "t", True, readme="Code coming soon"),
        RepoSnapshot("a/survey-done", "t", True, ext_bytes={".py": 9000}),
    ]
    site = build_venue(
        CFG.venues["iclr2025"], papers, links, snaps, CFG.classify, date(2026, 11, 8)
    )
    by_id = {r["paper_id"]: r["status"] for r in site["rows"]}
    assert by_id == {
        "arxiv:1": "data_only",  # 综述仓库 / 无承诺外链
        "arxiv:2": "partial",  # 仍有承诺 + 外链
        "arxiv:3": "empty",
        "arxiv:4": "released",
    }
    assert site["boundary"] == {"external": 1, "survey": 0, "either": 1}
    assert (
        site["undelivered_at"]["5000"]
        == site["counts"]["empty"] + site["counts"]["partial"] + site["counts"]["gone"]
    )
