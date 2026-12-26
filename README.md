<h1 align="center">Still coming soon</h1>

<p align="center">
  <b>Papers say “code will be released.” We check whether it was.</b><br>
  Accepted papers from 11 major AI conferences that are on arXiv and link their own GitHub repository. Repositories without code are checked every day, the rest every week.
</p>

<p align="center">
  <a href="https://calvin1989.github.io/still-coming-soon/"><b>Website</b></a> ·
  <a href="https://calvin1989.github.io/still-coming-soon/about.html">How it works</a> ·
  <a href="#are-you-an-author">For authors</a> ·
  <a href="#the-data">Data</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/Calvin1989/still-coming-soon/actions/workflows/daily.yml"><img src="https://img.shields.io/github/actions/workflow/status/Calvin1989/still-coming-soon/daily.yml?label=daily%20check" alt="daily check"></a>
  <a href="https://github.com/Calvin1989/still-coming-soon/commits/main"><img src="https://img.shields.io/github/last-commit/Calvin1989/still-coming-soon?label=data%20updated" alt="data updated"></a>
  <a href="https://github.com/Calvin1989/still-coming-soon/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/Calvin1989/still-coming-soon/test.yml?label=tests" alt="tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Calvin1989/still-coming-soon" alt="license"></a>
</p>

<p align="center">
  <a href="https://calvin1989.github.io/still-coming-soon/"><img src="docs/images/home.en.png" width="760" alt="The website's front page: a headline comparing two conferences, a year-by-year table, and one square per paper for each conference, red where the repository still has no code"></a>
</p>

## What we found

<!-- stats:start -->
We found **32,002 accepted papers** on arXiv from 27 editions of NeurIPS, ICLR, ICML, CVPR, ICCV, ECCV, ACL, EMNLP, AAAI, IJCAI and ACM MM (2024–2026). **18,397** of them link a GitHub repository as their own.

These are the accepted papers whose arXiv comment names the conference, about 44% of all accepted papers (21% to 67% by conference, see the details below). The papers we did not find may differ: authors who note the conference on arXiv may be more willing to release code, which would make the shares below too low. This matters most for ACM MM and IJCAI, where coverage is lowest.

- **1,041 of those repositories still have no code.** They are empty, hold a few lines, or no longer exist. 653 of them have been waiting for more than a year.
- **Most code arrives by opening day, yet a third of day-90 holdouts still ship later.** Tracking the same repositories by first code commit (Kaplan-Meier): 83.5% have code by opening day, 90.6% by day 90, and 94.1% by day 365; among those still missing code at day 90, 22.7% release by day 180 and 37.1% by day 365 (see curve below).
- **Most of these papers never said “coming soon”.** Only 110 of the 1,041 say the code *will be* released. The rest print the link as the place where the code is.
- **Conferences differ a lot.** NeurIPS, ICLR and ICML stay between 3% and 5%. ICCV, IJCAI, AAAI, ECCV and ACM MM reach 7% to 11%.

Share of papers whose own repository still has no code, as of 2026-12-26 (updated daily):

| | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| NeurIPS | 3.3% | 3.2% | from Mar 6 |
| ICLR | 3.5% | 3.7% | 3.5% |
| ICML | 3.2% | 2.9% | 4.8% |
| CVPR | 5.3% | 6.7% | 7.9% |
| ICCV | – | 7.2% | – |
| ECCV | 9.3% | – | 10.1% |
| ACL | 6.0% | 5.2% | 5.6% |
| EMNLP | 6.5% | 6.8% | from Jan 22 |
| AAAI | 7.4% | 8.3% | 10.0% |
| IJCAI | 3.6% | 9.7% | 9.4% |
| ACM MM | 11.2% | 9.2% | from Feb 8 |
| **All** | **5.3%** | **5.3%** | **6.4%** |

Conferences appear on the site 90 days after they open, so authors have time to tidy up. The [website](https://calvin1989.github.io/still-coming-soon/) has the live numbers and every paper behind them.

<details>
<summary>All 27 conferences in detail</summary>

| Conference | Accepted (official) | Found on arXiv | Coverage | With their own repository | Empty | A few lines | Gone | Not delivered | 95% interval |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ICLR 2026 | [5,355](https://blog.iclr.cc/2026/03/31/a-retrospective-on-the) | 2,097 | 39.2% | 1,292 | 31 | 1 | 13 | 45 (3.5%) | 2.6–4.6% |
| ICML 2026 | [6,352](https://aip.riken.jp/news/icml2026/) | 2,607 | 41.0% | 1,490 | 51 | 0 | 21 | 72 (4.8%) | 3.9–6.0% |
| ACL 2026 | [2,296](https://aclanthology.org/2026.acl-short.0.pdf) | 1,047 | 45.6% | 682 | 25 | 1 | 12 | 38 (5.6%) | 4.1–7.6% |
| CVPR 2026 | [4,089](https://cvpr.thecvf.com/Conferences/2026/News/Closing) | 1,933 | 47.3% | 897 | 59 | 2 | 10 | 71 (7.9%) | 6.3–9.9% |
| IJCAI 2026 | [713](https://www.bohrium.com/en/blog/ijcai-2026/) | 187 | 26.2% | 96 | 3 | 0 | 6 | 9 (9.4%) | 5.0–16.9% |
| AAAI 2026 | [4,167](https://aip.riken.jp/news/aaai26) | 1,570 | 37.7% | 908 | 66 | 0 | 25 | 91 (10.0%) | 8.2–12.1% |
| ECCV 2026 | [2,883](https://ami.kaist.ac.kr/383fdae6-c854-80d9-b502-c3bc8667f84c) | 1,235 | 42.8% | 506 | 43 | 1 | 7 | 51 (10.1%) | 7.7–13.0% |
| ICML 2025 | [3,260](https://en.wikipedia.org/wiki/International_Conference_on_Machine_Learning) | 1,321 | 40.5% | 783 | 16 | 0 | 7 | 23 (2.9%) | 2.0–4.4% |
| NeurIPS 2025 | [5,290](https://media.neurips.cc/Conferences/NeurIPS2025/press/NeurIPS2025-Fact_Sheet.pdf) | 2,350 | 44.4% | 1,404 | 30 | 1 | 14 | 45 (3.2%) | 2.4–4.3% |
| ICLR 2025 | [3,704](https://media.iclr.cc/Conferences/ICLR2025/ICLR2025_Fact_Sheet.pdf) | 1,626 | 43.9% | 1,020 | 22 | 4 | 12 | 38 (3.7%) | 2.7–5.1% |
| ACL 2025 | [1,699](https://www.aclweb.org/adminwiki/index.php/2025Q3_Reports:_General_Chair) | 947 | 55.7% | 612 | 25 | 1 | 6 | 32 (5.2%) | 3.7–7.3% |
| CVPR 2025 | [2,878](https://voxel51.com/blog/opening-remarks-from-cvpr-2025) | 1,395 | 48.5% | 654 | 35 | 3 | 6 | 44 (6.7%) | 5.0–8.9% |
| EMNLP 2025 | [1,809](https://aclanthology.org/2026.acl-long.2189.pdf) | 926 | 51.2% | 606 | 32 | 0 | 9 | 41 (6.8%) | 5.0–9.0% |
| ICCV 2025 | [2,698](https://myhuiban.com/conference/109?page=5) | 1,198 | 44.4% | 595 | 33 | 1 | 9 | 43 (7.2%) | 5.4–9.6% |
| AAAI 2025 | [3,032](https://hub.baai.ac.cn/view/43878) | 1,205 | 39.7% | 677 | 39 | 3 | 14 | 56 (8.3%) | 6.4–10.6% |
| ACM MM 2025 | [1,250](https://dl.acm.org/doi/proceedings/10.1145/3746027) | 293 | 23.4% | 152 | 11 | 0 | 3 | 14 (9.2%) | 5.6–14.9% |
| IJCAI 2025 | [1,042](https://myhuiban.com/conference/405?lang=zh_cn) | 299 | 28.7% | 144 | 10 | 0 | 4 | 14 (9.7%) | 5.9–15.7% |
| ICML 2024 | [2,609](https://ideas-ncbr.pl/en/?p=23518) | 1,131 | 43.3% | 684 | 15 | 0 | 7 | 22 (3.2%) | 2.1–4.8% |
| NeurIPS 2024 | [4,037](https://media.neurips.cc/Conferences/NeurIPS2024/NeurIPS2024-Fact_Sheet.pdf) | 2,001 | 49.6% | 1,291 | 34 | 2 | 7 | 43 (3.3%) | 2.5–4.5% |
| ICLR 2024 | [2,260](https://legacy.papercopilot.com/statistics/iclr-statistics/) | 1,071 | 47.4% | 678 | 13 | 2 | 9 | 24 (3.5%) | 2.4–5.2% |
| IJCAI 2024 | [791](https://news.sina.cn/ai/2024-08-10/detail-incieihv9479458.d.html) | 282 | 35.7% | 140 | 4 | 0 | 1 | 5 (3.6%) | 1.5–8.1% |
| CVPR 2024 | [2,719](https://www.computer.org/press-room/cvpr-ai-and-computer-vision-research) | 1,418 | 52.2% | 741 | 25 | 5 | 9 | 39 (5.3%) | 3.9–7.1% |
| ACL 2024 | [940](https://papercopilot.com/venue-overview/acl-2024-venue-overview/) | 631 | 67.1% | 468 | 17 | 0 | 11 | 28 (6.0%) | 4.2–8.5% |
| EMNLP 2024 | [1,271](https://www.aalto.fi/en/news/aalto-computer-scientists-in-emnlp-2024) | 719 | 56.6% | 496 | 21 | 2 | 9 | 32 (6.5%) | 4.6–9.0% |
| AAAI 2024 | [2,342](https://papercopilot.com/venue-overview/aaai-2024-venue-overview/) | 977 | 41.7% | 516 | 21 | 3 | 14 | 38 (7.4%) | 5.4–9.9% |
| ECCV 2024 | [2,395](https://legacy.papercopilot.com/statistics/eccv-statistics/) | 1,293 | 54.0% | 713 | 59 | 2 | 5 | 66 (9.3%) | 7.3–11.6% |
| ACM MM 2024 | [1,150](https://ir.cwi.nl/pub/34576/34576.pdf) | 243 | 21.1% | 152 | 11 | 1 | 5 | 17 (11.2%) | 7.1–17.2% |

"Accepted (official)" counts the main conference only (no Findings or workshops); each number links to its source. arXiv comments do not always tell the main conference from other tracks, so coverage is approximate. The 95% interval is a binomial (Wilson) interval. It covers random variation only, not the bias from looking at arXiv papers only or from errors in finding the links.

</details>

Corrections by hand: 6 (in [`data/overrides.jsonl`](data/overrides.jsonl)), 0 of them from issues opened by authors or readers.
<!-- stats:end -->

### Time to release

<!-- release-time:start -->
<p align="center"><img src="docs/images/release-time.en.svg" width="720" alt="Kaplan-Meier cumulative code release curve"></p>

Based on **18,111 repositories** (17,070 released, 1,041 right-censored undelivered) with first code-commit dates (Kaplan-Meier estimate):

| Horizon | Cumulative released | 95% CI | At risk |
|---|---:|---:|---:|
| Opening day or earlier | 83.5% | 83.0–84.0% | 2,988 |
| Day 30 | 87.7% | 87.2–88.1% | 2,233 |
| Day 90 | 90.6% | 90.2–91.1% | 1,697 |
| Day 180 | 92.8% | 92.4–93.1% | 1,154 |
| Day 365 | 94.1% | 93.8–94.5% | 750 |

Among repositories still missing code at day 90: 22.7% by day 180, 37.1% by day 365.

By research area:

| Area | Repos | Opening day | Day 90 | Day 365 | Day 90→365 released |
|---|---:|---:|---:|---:|---:|
| ML (NeurIPS/ICLR/ICML) | 8,588 | 87.9% | 93.6% | 96.3% | 42.9% |
| CV (CVPR/ICCV/ECCV) | 4,058 | 78.2% | 87.6% | 92.3% | 37.6% |
| NLP (ACL/EMNLP) | 2,723 | 85.3% | 90.6% | 93.5% | 30.5% |
| AI & MM (AAAI/IJCAI/ACM MM) | 2,742 | 75.7% | 85.8% | 90.4% | 32.8% |

Note: first code dates come from git commit dates, not when a repository was switched from private to public; repositories developed privately before the conference and opened later still count as opening day or earlier, so the opening-day share is an upper bound on true public availability.
<!-- release-time:end -->

## What counts as “not delivered”

<p align="center"><img src="docs/images/venue.en.png" width="760" alt="Squares for CVPR 2026 with their legend: red for empty repositories, light red for a few lines of code, black for repositories that no longer exist, grey for released code"></p>

| Status | Rule | Counted as not delivered |
|---|---|:---:|
| Empty repository | Only a README, a license or images | ✔ |
| A few lines of code | Some source files, under 5 KB in total | ✔ |
| Repository gone | The repository does not exist or is private (two checks in a row) | ✔ |
| Data only | Under 5 KB of source files, with ≥ 100 KB of data/model files, an external download link in the README (no pending code promise), or a survey/paper-list repository | |
| Code released | Source files add up to ≥ 5 KB (front-end libraries from project-page templates do not count) | |

<!-- thresholds:start -->
How the share not delivered changes with the code-size threshold (updated daily):

| Conference year | 1 KB | 5 KB (used) | 20 KB |
|---|---:|---:|---:|
| 2024 | 5.1% | 5.3% | 6.8% |
| 2025 | 5.1% | 5.3% | 6.7% |
| 2026 | 6.4% | 6.4% | 7.6% |
| **All** | **5.5%** | **5.7%** | **7.0%** |

In addition, among the 1,041 undelivered repositories, 25 still combine a pending-code promise with external download links in their README (Hugging Face, cloud drives, Zenodo, etc.); excluding them lowers the overall undelivered share from 5.7% to 5.5%.
<!-- thresholds:end -->

<!-- audit:start -->
Audit results (2026-12-20 post-fix independent holdout, [`data/audit/`](data/audit/): 200 papers in `holdout_20261220.csv`, disjoint from the 2026-12-17 baseline; cross-checked by the author blindly labeling 20 rows in `holdout_blind_20.csv` — 17/20 = 85.0% repo agreement, 19/20 = 95.0% undelivered agreement, Cohen's κ = 0.875):

- Link extraction precision (`random` stratum): 64/65 = 98% (95% CI 92–100%)
- Link extraction recall (`random` stratum): 64/69 = 93% (95% CI 84–97%)
- Flagged true-positive rate (incl. wrong repo): 72/80 = 90% (95% CI 81–95%); same repo only: 72/78 = 92% (95% CI 84–96%)

Note: up from the pre-fix 2026-12-17 baseline (`sample.csv`: 61/80 = 76%, 95% CI 66–84%) following the fixes in `DESIGN.md` Sections 24–29. The full 200-paper pass was LLM-assisted against primary sources and live repos, cross-checked with 20 human blind labels; adjudication notes are in [`data/audit/README.md`](data/audit/README.md).
<!-- audit:end -->

Papers with only an anonymous review link, or with a promise but no link, are listed on the site but not counted.

As extra information, the site also marks released repositories whose README checklist (“- [ ] Release training code”) still has unticked release items. These are never counted as not delivered. Only clear promises of training code, weights, data or inference code count, and an item is treated as done when the repository has matching files or the README links a download.

We would rather miss a case than accuse someone wrongly:

- **Only the paper's own repository counts.** That is a link in the abstract or the title block, or one the paper presents as its code (“Our code is available at …”). Links in the references, and code the paper merely builds on, never count.
- **If the paper gives two spellings of a link, either one with code is enough.** Abstracts and full texts sometimes disagree, and accounts get renamed.
- **Every “repository gone” entry was read by hand** after each conference's first run. Each extraction error we found became a test case.

All thresholds are in [`pipeline/config.toml`](pipeline/config.toml). The full rules are on the [How it works](https://calvin1989.github.io/still-coming-soon/about.html) page.

## Are you an author?

- **Pushed your code?** You don't need to do anything. The next daily check (02:17 UTC) picks it up and the site updates.
- **Your code is on another branch?** When the default branch has no code, we check the other branches too (except website branches such as `gh-pages`), `.gitmodules` submodules, and explicit README redirects to another GitHub repository, and the site links to the branch with the code.
- **Your code is somewhere else?** If it is on Hugging Face or in a different repository than the one we found, use the **"Wrong? Tell us"** link on your paper's entry, which opens an issue with the paper filled in, or [open one here](https://github.com/Calvin1989/still-coming-soon/issues/new?template=wrong-entry.yml). The fix goes into [`data/overrides.jsonl`](data/overrides.jsonl), so it survives the daily re-check, and the entry links to your issue. See [CONTRIBUTING.md](CONTRIBUTING.md).

The site shows no author names. A repository can be empty for good reasons; the point is the overall picture, not any single paper.

## The data

Everything is in [`data/`](data/) as JSON Lines and committed daily, so the git history is the record of every check.

| Path | What it holds |
|---|---|
| `data/papers/<venue>.jsonl` | Accepted papers found on arXiv |
| `data/fulltext/<venue>.jsonl` | Paragraphs of each paper that contain links or promises |
| `data/links/<venue>.jsonl` | The repository each paper calls its own, with the sentence it appears in |
| `data/snapshots/<venue>.jsonl` | The result of the latest check of each repository |
| `data/schedule.json` | Conference dates picked up automatically |
| `data/overrides.jsonl` | Corrections by hand, each with its reason and, when it came from an issue, the issue number (format in [`pipeline/scs/overrides.py`](pipeline/scs/overrides.py)) |
| `data/events/<venue>.jsonl` | Every status change the authors caused (new commits, a repository appearing or disappearing), with its date |

The website also publishes ready-to-use files, rebuilt every day:

- [`papers.csv`](https://calvin1989.github.io/still-coming-soon/data/papers.csv): every paper, one row each, with its status and repository. One JSON file per conference sits next to it (`data/<venue>.json`).
- [Recent changes](https://calvin1989.github.io/still-coming-soon/changes.html), also as an [RSS feed](https://calvin1989.github.io/still-coming-soon/feed.xml).
- A badge per conference for [shields.io](https://shields.io/badges/endpoint-badge): `https://img.shields.io/endpoint?url=https://calvin1989.github.io/still-coming-soon/badge/iclr2025.json`

## How it works

```mermaid
flowchart LR
  A["arXiv OAI-PMH<br/>accepted papers"] --> B["arXiv HTML<br/>full text"]
  B --> C["the paper's own<br/>GitHub link"]
  C --> D["git shallow clone"]
  D --> E["status"]
  E --> F["website"]
```

1. **Papers** (monthly). Harvest the computer-science records updated on arXiv since the last run, through its OAI-PMH interface, and keep papers whose comment says they were accepted at the conference, for example `Accepted at ICLR 2025`. Workshop papers and papers “under review” are excluded.
2. **Full text** (monthly). Read the arXiv HTML version. Its structure tells the abstract, footnotes and references apart.
3. **The paper's own repository** (daily). Pick the link by where it appears and what its sentence says.
4. **Check**. Run `git clone --depth 1` without checkout and list the files in the latest commit. This uses no GitHub API quota. Repositories without code are checked every day; repositories with code every seven days, spread over the week. When the default branch has no code, other branches are checked too. A repository counts as gone only after two checks in a row cannot find it, and a run in which many repositories fail at once is treated as a GitHub outage: nothing is saved or deployed that day.
5. **Website** (daily). Build static pages and deploy them to GitHub Pages.

New conferences are added by themselves. Every day the pipeline reads conference dates from [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines). When a new edition is announced, it copies last year's settings with the year changed.

## Run it yourself

Python 3.11+ (standard library only) and `git`.

```bash
cd pipeline
python -m scs harvest  --out ../harvest.jsonl                       # arXiv OAI-PMH, recent cs records
python -m scs papers   --venue iclr2025 --harvest ../harvest.jsonl  # → data/papers/
python -m scs fulltext --venue iclr2025   # arXiv HTML → data/fulltext/ (3 s per paper)
python -m scs links    --venue iclr2025   # → data/links/
python -m scs probe    --venue iclr2025   # git clone → data/snapshots/
python -m scs build    --venue iclr2025   # → data/site/
python -m scs render                      # → public/
python -m scs readme                      # numbers in README.md and README.zh-CN.md
```

Each step reads the files of the previous one and can be re-run on its own. Tests need no network: `pip install pytest ruff && ruff check . && pytest`.

To track another conference, add a `[venues.<key>]` section to `pipeline/config.toml` with its arXiv query and date. Add its ccfddl file under `[auto]` and later years will follow on their own. Design notes, in Chinese, are in [DESIGN.md](DESIGN.md).

## FAQ

<details>
<summary><b>Isn't this naming and shaming?</b></summary>

The site shows no author names, and each entry only quotes what the paper itself says next to what the repository holds. The interesting part is the aggregate: how often “code is available” turns out not to be true, and how that differs between communities. An author can fix an entry by pushing the code.
</details>

<details>
<summary><b>Why only arXiv?</b></summary>

arXiv offers open metadata harvesting (OAI-PMH) and a structured HTML version of each paper. OpenReview blocks automated access, and the proceedings sites have no full-text API. So the numbers describe accepted papers that are on arXiv, which is most of them at these conferences.
</details>

<details>
<summary><b>Does “code released” mean the code works?</b></summary>

No. It only means the repository holds at least 5 KB of source files. Whether the code runs or reproduces the paper is a different and harder question. Our numbers are a lower bound.
</details>

<details>
<summary><b>Why wait 90 days?</b></summary>

Many authors clean up their code around the conference. Flagging a repository the week the conference opens would be unfair, so each conference appears on the site 90 days after it opens. The site lists the date each upcoming conference will appear.
</details>

## Citation

GitHub's **Cite this repository** button uses [`CITATION.cff`](CITATION.cff). Or:

```bibtex
@misc{stillcomingsoon2026,
  title        = {Still Coming Soon: Checking Whether ``Code Will Be Released'' Comes True},
  author       = {Calvin},
  year         = {2026},
  howpublished = {\url{https://github.com/Calvin1989/still-coming-soon}}
}
```

## License

Code: [MIT](LICENSE). Paper metadata comes from arXiv; repository contents belong to their authors.
