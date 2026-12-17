import json
from datetime import date

import pytest

from scs import config, overrides, store
from scs.build import build_venue
from scs.models import Paper, RepoLink, RepoSnapshot
from scs.render_parts import entry, repo_href

CFG = config.load()
VENUE = CFG.venues["iclr2025"]
TODAY = date(2026, 12, 17)


def line(**kw):
    return json.dumps({"paper_id": "arxiv:1", **kw})


def paper(pid="arxiv:1"):
    return Paper(pid, "iclr2025", "T", "https://arxiv.org/abs/x", "2025-01-01", "")


def snap(repo, code=0):
    return RepoSnapshot(repo, "2026-12-17T00:00:00", True, ext_bytes={".py": code} if code else {})


def build(links, snaps, ovs, papers=None):
    return build_venue(
        VENUE, papers or [paper()], links, snaps, CFG.classify, TODAY, None, ovs, "https://gh/x"
    )


# ---------- 文件格式 ----------


def test_the_overrides_file_in_the_repository_is_valid():
    overrides.load(store.OVERRIDES)  # 格式不对会报错，CI 里先失败


@pytest.mark.parametrize(
    "bad",
    [
        line(action="move", note="n"),  # 不认识的 action
        line(action="repo", repo="https://github.com/a/b", note="n"),  # repo 要写 owner/name
        line(action="elsewhere", url="huggingface.co/a", note="n"),  # url 要带 https://
        line(action="exclude"),  # 没写原因
    ],
)
def test_bad_lines_are_rejected(bad):
    with pytest.raises((ValueError, TypeError)):
        overrides.parse(bad)


def test_two_lines_for_one_paper_are_rejected(tmp_path):
    f = tmp_path / "o.jsonl"
    f.write_text(line(action="exclude", note="a") + "\n" + line(action="exclude", note="b") + "\n")
    with pytest.raises(ValueError):
        overrides.load(f)


def test_missing_file_means_no_overrides(tmp_path):
    assert overrides.load(tmp_path / "none.jsonl") == {}


# ---------- links 步骤 ----------


def test_repo_override_replaces_link_and_keeps_paper_sentence():
    o = {"arxiv:1": overrides.parse(line(action="repo", repo="real/code", issue=7))}
    links = [RepoLink("arxiv:1", "wrong/one", ("wrong/one",), "body", "Our code: …")]
    (new,) = overrides.apply_to_links(["arxiv:1"], links, o)
    assert (new.repo, new.all_repos, new.where, new.sentence) == (
        "real/code",
        ("real/code",),
        "override",
        "Our code: …",
    )


def test_repo_override_adds_link_when_none_was_found():
    o = {"arxiv:1": overrides.parse(line(action="repo", repo="real/code", issue=7))}
    (new,) = overrides.apply_to_links(["arxiv:1"], [], o)
    assert new.repo == "real/code"


@pytest.mark.parametrize("action", ["not_own", "exclude"])
def test_not_own_and_exclude_drop_the_link(action):
    o = {"arxiv:1": overrides.parse(line(action=action, note="baseline code"))}
    links = [RepoLink("arxiv:1", "karpathy/nanoGPT", ("karpathy/nanoGPT",))]
    assert overrides.apply_to_links(["arxiv:1"], links, o) == []


def test_code_elsewhere_keeps_the_link_for_the_paper_sentence():
    o = {"arxiv:1": overrides.parse(line(action="elsewhere", url="https://hf.co/x", note="n"))}
    links = [RepoLink("arxiv:1", "a/b", ("a/b",), "abstract", "Code: …")]
    assert overrides.apply_to_links(["arxiv:1"], links, o) == links
    site = build(links, [snap("a/b")], o)
    assert site["rows"][0]["paper_sentence"] == "Code: …"
    assert site["rows"][0]["status"] == "released"


def test_papers_without_overrides_keep_their_links():
    links = [RepoLink("arxiv:2", "a/b", ("a/b",))]
    assert overrides.apply_to_links(["arxiv:1", "arxiv:2"], links, {}) == links


# ---------- build 和网页 ----------


def test_corrected_row_carries_note_and_issue_link():
    o = {"arxiv:1": overrides.parse(line(action="repo", repo="real/code", issue=7, note="n"))}
    links = [RepoLink("arxiv:1", "real/code", ("real/code",), "override")]
    site = build(links, [snap("real/code", code=9000)], o)
    row = site["rows"][0]
    assert row["status"] == "released"
    assert row["correction"] == {"note": "n", "issue": "https://gh/x/issues/7"}
    assert site["corrections"] == 1


def test_code_elsewhere_counts_as_released_and_links_there():
    url = "https://huggingface.co/org/model"
    o = {"arxiv:1": overrides.parse(line(action="elsewhere", url=url, note="on HF"))}
    site = build([], [], o)
    row = site["rows"][0]
    assert (row["status"], row["repo"], repo_href(row)) == (
        "released",
        "huggingface.co/org/model",
        url,
    )
    html = entry(row, {"corrected": "fixed", "corrected_issue": "issue"}, None)
    assert f'href="{url}"' in html and "fixed" in html


def test_excluded_paper_is_not_listed():
    o = {"arxiv:1": overrides.parse(line(action="exclude", note="workshop paper"))}
    links = [RepoLink("arxiv:1", "a/b", ("a/b",))]
    site = build(links, [snap("a/b")], o)
    assert site["rows"] == [] and site["no_repo"] == []
