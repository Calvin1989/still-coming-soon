"""判定准确性：工具库、引用别人代码的说法、子目录、拼写容错、主页模板里的 JS。

例子都来自真实论文（见 DESIGN.md 第 22 节）。
"""

from datetime import date

from scs import config
from scs.build import build_venue, code_dir, scoped
from scs.links import choose_from_fulltext, dir_after, edit_distance, fallback_repos
from scs.models import Fragment, FullText, Paper, RepoLink, RepoSnapshot
from scs.probe import VENDOR_EXT, ext_bytes, ext_of

CFG = config.load()


def full(*frags):
    return FullText("arxiv:1", 200, tuple(Fragment(k, "", (), t) for k, t in frags))


# ---------- 工具库和引用别人代码的说法 ----------


def test_tool_in_body_is_not_the_papers_own_repo():
    f = full(
        (
            "body",
            "Our model configuration employs a smaller variant of GPT-2 "
            "github.com/karpathy/nanoGPT",
        )
    )
    assert choose_from_fulltext(f, CFG.tools) is None


def test_tool_in_abstract_still_counts():
    # 摘要里的链接总算论文自己的（vllm 团队自己的论文会这样写）
    f = full(("abstract", "Code: github.com/vllm-project/vllm"))
    assert choose_from_fulltext(f, CFG.tools).repo == "vllm-project/vllm"


def test_skipping_a_tool_finds_the_real_repo():
    f = full(
        ("appendix", "Repository Address: github.com/llm-attacks/llm-attacks"),
        ("appendix", "Our code is available at github.com/SheltonLiu-N/AutoDAN"),
    )
    assert (
        choose_from_fulltext(f, frozenset({"llm-attacks/llm-attacks"})).repo
        == "SheltonLiu-N/AutoDAN"
    )


def test_sentences_about_someone_elses_code():
    for text in [
        "We utilize the open-source toolkit OpenBackdoor github.com/thunlp/OpenBackdoor",
        "We base our implementation on the publicly available GoT repository "
        "github.com/spcl/graph-of-thoughts",
        "Lou et al. (2024a), whose code can be found here ( "
        "github.com/louaaron/Score-Entropy-Discrete-Diffusion",
        "we adopt BigCodeBench's implementation, github.com/bigcode-project/bigcodebench",
    ]:
        assert choose_from_fulltext(full(("body", text))) is None, text


def test_inspired_elsewhere_in_paragraph_does_not_block_a_hidden_link():
    # 链接藏在超链接里时看整段话；段落里别处的 "inspired by" 不该把论文自己的仓库去掉
    text = (
        "We empirically verify our framework. Afterward, we run a graph transfer task inspired by "
        "Di Giovanni et al. (2023). Our code is available here."
    )
    f = FullText(
        "arxiv:1",
        200,
        (Fragment("body", "", ("https://github.com/simonheilig/porthamiltonian-dgn",), text),),
    )
    assert choose_from_fulltext(f).repo == "simonheilig/porthamiltonian-dgn"


# ---------- 子目录 ----------


def test_dir_after_reads_tree_links_only():
    t = "Code: github.com/google-research/google-research/tree/master/speculative_kd."
    assert dir_after(t, t.index("github")) == "speculative_kd"
    t = "see github.com/a/b/blob/main/train.py"
    assert dir_after(t, t.index("github")) == ""


def test_only_project_directories_are_used():
    assert code_dir(RepoLink("p", "a/b", (), path="speculative_kd")) == "speculative_kd"
    assert code_dir(RepoLink("p", "a/b", (), path="OCR/Platypus/")) == "OCR/Platypus"
    for path in [
        "dataset",
        "Emory/benchmark",
        "projects/rtmo",  # 框架里的项目配置，代码在框架主体里
        "examples/rec_gsm8k",
        "prompts/provider_prompts",
        "sup_mat",
        "labml_nn/gan/wasserstein/gradient_penalty/liperm",  # 太深
    ]:
        assert code_dir(RepoLink("p", "a/b", (), path=path)) == "", path


def test_missing_directory_falls_back_to_whole_repo():
    # 仓库改过结构或链接写错：没法确定代码在哪里，看整个仓库
    link = RepoLink("arxiv:1", "a/b", (), path="mode")
    snap = RepoSnapshot("a/b", "t", True, ext_bytes={".py": 9000}, dirs={"mode": {}})
    assert scoped(link, snap) is snap


def test_monorepo_only_counts_the_papers_directory():
    link = RepoLink("arxiv:1", "google-research/google-research", (), path="speculative_kd")
    snap = RepoSnapshot(
        "google-research/google-research",
        "t",
        True,
        ext_bytes={".py": 90_000_000},
        dirs={"speculative_kd": {".md": 300}},
    )
    paper = Paper("arxiv:1", "iclr2025", "T", "u", "2025-01-01", "")
    site = build_venue(
        CFG.venues["iclr2025"], [paper], [link], [snap], CFG.classify, date(2026, 12, 17)
    )
    row = site["rows"][0]
    assert (row["status"], row["path"]) == ("empty", "speculative_kd")


def test_directory_not_checked_yet_falls_back_to_whole_repo():
    link = RepoLink("arxiv:1", "a/b", (), path="proj")
    snap = RepoSnapshot("a/b", "t", True, ext_bytes={".py": 9000})
    assert scoped(link, snap) is snap


def test_ext_bytes_for_a_directory():
    files = {"proj/train.py": "a", "other/x.py": "b", "projx/y.py": "c"}
    sizes = {"a": 100, "b": 200, "c": 300}
    assert ext_bytes(files, sizes, 0, prefix="proj") == {".py": 100}


# ---------- 拼写容错、备选仓库 ----------


def test_edit_distance():
    assert edit_distance("powerasymmetric", "powerassymetric", 2) == 2
    assert edit_distance("abcdefgh", "zzzzzzzz", 2) == 3


def test_typo_in_repo_name_is_a_fallback():
    link = RepoLink(
        "p",
        "nvshrao/power-asymmetric-conversations",
        ("nvshrao/power-asymmetric-conversations", "nvshrao/power-assymetric-conversations"),
    )
    assert fallback_repos(link) == ["nvshrao/power-assymetric-conversations"]


def test_complete_keeps_hyphen_suffix_variant_but_not_glued_prose():
    f_suffix = FullText(
        "arxiv:1",
        200,
        (
            Fragment(
                "footnote",
                "",
                ("https://github.com/ma-kjh/CMA",),
                "Our code is available at https://github.com/ma-kjh/CMA-OoDD.",
            ),
        ),
    )
    link = choose_from_fulltext(f_suffix)
    assert link.repo == "ma-kjh/CMA"
    assert "ma-kjh/CMA-OoDD" in link.all_repos
    assert "ma-kjh/CMA-OoDD" in fallback_repos(link)

    f_glued = FullText(
        "arxiv:2",
        200,
        (
            Fragment(
                "body",
                "",
                ("https://github.com/xichen-fy/Fira",),
                "Our code is available at https://github.com/xichen-fy/Firapurple.",
            ),
        ),
    )
    glued_link = choose_from_fulltext(f_glued)
    assert glued_link.repo == "xichen-fy/Fira"
    assert "xichen-fy/Firapurple" not in glued_link.all_repos


def test_empty_primary_uses_released_alternative():
    link = RepoLink("arxiv:1", "a/proj", ("a/proj", "a/proj-code"))
    snaps = [
        RepoSnapshot("a/proj", "t", True),  # 空仓库
        RepoSnapshot("a/proj-code", "t", True, ext_bytes={".py": 9000}),
    ]
    paper = Paper("arxiv:1", "iclr2025", "T", "u", "2025-01-01", "")
    site = build_venue(
        CFG.venues["iclr2025"], [paper], [link], snaps, CFG.classify, date(2026, 12, 17)
    )
    assert (site["rows"][0]["status"], site["rows"][0]["repo"]) == ("released", "a/proj-code")


# ---------- 项目主页模板里的 JS ----------


def test_page_template_js_is_not_code():
    for path in [
        "static/js/bulma-carousel.js",
        "static/js/bulma-slider.min.js",
        "static/js/fontawesome.all.min.js",
        "assets/jquery-3.5.1.js",
    ]:
        assert ext_of(path) == VENDOR_EXT, path
    assert ext_of("static/js/index.js") == ".js"
    assert ext_of("src/model.py") == ".py"
