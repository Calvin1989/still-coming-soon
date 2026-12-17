<h1 align="center">Still coming soon</h1>

<p align="center">
  <b>论文里写着“代码将会开源”，我们每天去看它开源了没有。</b><br>
  11 个 AI 顶会的录用论文，只要给了自己的 GitHub 仓库，就每天检查一遍。
</p>

<p align="center">
  <a href="https://calvin1989.github.io/still-coming-soon/zh/"><b>网站</b></a> ·
  <a href="https://calvin1989.github.io/still-coming-soon/zh/about.html">判定规则</a> ·
  <a href="#如果你是论文作者">作者看这里</a> ·
  <a href="#数据">数据</a> ·
  <a href="README.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/Calvin1989/still-coming-soon/actions/workflows/daily.yml"><img src="https://img.shields.io/github/actions/workflow/status/Calvin1989/still-coming-soon/daily.yml?label=daily%20check" alt="daily check"></a>
  <a href="https://github.com/Calvin1989/still-coming-soon/commits/main"><img src="https://img.shields.io/github/last-commit/Calvin1989/still-coming-soon?label=data%20updated" alt="data updated"></a>
  <a href="https://github.com/Calvin1989/still-coming-soon/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/Calvin1989/still-coming-soon/test.yml?label=tests" alt="tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Calvin1989/still-coming-soon" alt="license"></a>
</p>

<p align="center">
  <a href="https://calvin1989.github.io/still-coming-soon/zh/"><img src="docs/images/home.zh.png" width="760" alt="网站首页：标题比较两个会议的未兑现比例，下面是逐年对比表和各会议的方格图，红色表示仓库里至今没有代码"></a>
</p>

## 发现了什么

<!-- stats:start -->
我们在 arXiv 上找到了 NeurIPS、ICLR、ICML、CVPR、ICCV、ECCV、ACL、EMNLP、AAAI、IJCAI、ACM MM 在 2024–2026 年共 27 届会议的 **32,002 篇录用论文**，其中 **17,752 篇**给了自己的 GitHub 仓库。

- **1,123 个仓库至今没有代码**：要么是空的，要么只有几行，要么已经删了。其中 751 个已经等了一年以上。
- **再等也不会有。** 未兑现的比例：2024 年的会议 6.0%，2025 年的 6.3%，2026 年的 6.6%。会后几个月还没放出来的代码，之后基本也不会放了。
- **大多数论文没说“即将开源”。** 这 1,123 篇里只有 118 篇写的是“代码将会公开”，其余的都把链接写成了代码所在的位置。
- **各会议差别很大。** NeurIPS、ICLR、ICML 在 3%–5%；AAAI、EMNLP、IJCAI、ECCV、ACM MM 最高到 10%–13%。

给了自己仓库、但仓库里至今没有代码的比例（2026-12-17，每天自动更新）：

| 会议 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| NeurIPS | 3.4% | 3.7% | 3 月 6 日上线 |
| ICLR | 3.5% | 3.9% | 3.6% |
| ICML | 3.2% | 3.7% | 5.3% |
| CVPR | 5.7% | 7.6% | 9.1% |
| ICCV | – | 8.1% | – |
| ECCV | 10.4% | – | 10.7% |
| ACL | 8.8% | 7.3% | 7.2% |
| EMNLP | 9.1% | 10.2% | 1 月 22 日上线 |
| AAAI | 6.6% | 10.4% | 8.4% |
| IJCAI | 6.4% | 12.5% | 11.5% |
| ACM MM | 13.2% | 9.8% | 2 月 8 日上线 |
| **合计** | **6.0%** | **6.3%** | **6.6%** |

每个会议开幕 90 天后才上线，给作者留出整理代码的时间。[网站](https://calvin1989.github.io/still-coming-soon/zh/)上是每天更新的数字，以及背后的每一篇论文。

<details>
<summary>27 届会议的详细数字</summary>

| 会议 | arXiv 上的录用论文 | 给了自己仓库 | 仓库为空 | 只有少量代码 | 仓库已失效 | 未兑现 |
|---|---:|---:|---:|---:|---:|---:|
| ICLR 2026 | 2,097 | 1,295 | 34 | 1 | 12 | 47 (3.6%) |
| ICML 2026 | 2,607 | 1,490 | 58 | 1 | 20 | 79 (5.3%) |
| ACL 2026 | 1,047 | 683 | 34 | 2 | 13 | 49 (7.2%) |
| AAAI 2026 | 1,570 | 442 | 25 | 1 | 11 | 37 (8.4%) |
| CVPR 2026 | 1,933 | 897 | 71 | 2 | 9 | 82 (9.1%) |
| ECCV 2026 | 1,235 | 506 | 46 | 1 | 7 | 54 (10.7%) |
| IJCAI 2026 | 187 | 96 | 5 | 0 | 6 | 11 (11.5%) |
| NeurIPS 2025 | 2,350 | 1,409 | 37 | 1 | 14 | 52 (3.7%) |
| ICML 2025 | 1,321 | 784 | 21 | 1 | 7 | 29 (3.7%) |
| ICLR 2025 | 1,626 | 1,020 | 23 | 5 | 12 | 40 (3.9%) |
| ACL 2025 | 947 | 613 | 35 | 4 | 6 | 45 (7.3%) |
| CVPR 2025 | 1,395 | 655 | 38 | 6 | 6 | 50 (7.6%) |
| ICCV 2025 | 1,198 | 595 | 38 | 1 | 9 | 48 (8.1%) |
| ACM MM 2025 | 293 | 153 | 12 | 0 | 3 | 15 (9.8%) |
| EMNLP 2025 | 926 | 607 | 50 | 4 | 8 | 62 (10.2%) |
| AAAI 2025 | 1,205 | 480 | 36 | 5 | 9 | 50 (10.4%) |
| IJCAI 2025 | 299 | 144 | 13 | 1 | 4 | 18 (12.5%) |
| ICML 2024 | 1,131 | 685 | 15 | 0 | 7 | 22 (3.2%) |
| NeurIPS 2024 | 2,001 | 1,293 | 35 | 3 | 6 | 44 (3.4%) |
| ICLR 2024 | 1,071 | 679 | 13 | 2 | 9 | 24 (3.5%) |
| CVPR 2024 | 1,418 | 741 | 27 | 6 | 9 | 42 (5.7%) |
| IJCAI 2024 | 282 | 140 | 8 | 0 | 1 | 9 (6.4%) |
| AAAI 2024 | 977 | 516 | 21 | 2 | 11 | 34 (6.6%) |
| ACL 2024 | 631 | 468 | 27 | 3 | 11 | 41 (8.8%) |
| EMNLP 2024 | 719 | 496 | 31 | 5 | 9 | 45 (9.1%) |
| ECCV 2024 | 1,293 | 713 | 65 | 3 | 6 | 74 (10.4%) |
| ACM MM 2024 | 243 | 152 | 13 | 2 | 5 | 20 (13.2%) |

</details>
<!-- stats:end -->

## 怎样算“没兑现”

<p align="center"><img src="docs/images/venue.zh.png" width="760" alt="CVPR 2026 的方格和图例：红色是空仓库，浅红是只有少量代码，黑色是已失效的仓库，灰色是已开源"></p>

| 状态 | 判定 | 算没兑现 |
|---|---|:---:|
| 仓库为空 | 只有 README、许可证或图片 | ✔ |
| 只有少量代码 | 有源代码，但加起来不到 5 KB | ✔ |
| 仓库已失效 | 仓库不存在或已设为私有 | ✔ |
| 只有数据 | 没有源代码，但有 100 KB 以上的数据或模型文件 | |
| 已开源 | 源代码加起来不少于 5 KB | |

定稿里还是匿名评审链接、或者只说会开源却没给链接的论文，网站上会列出来，但不计入比例。

另外，网站会把“已开源，但作者 README 清单（“- [ ] Release training code”）还没勾完”的论文单独标出来，作为补充信息，不计入比例。只算训练代码、模型权重、数据、推理代码这几类明确的发布承诺；仓库里已经有对应文件、或者 README 里有下载链接的，当作已经放了。

我们的原则是宁可漏判，不冤枉作者：

- **只看论文自己的仓库。** 也就是摘要或作者信息里的链接，或者论文明确说是自己代码的链接（“Our code is available at …”）。参考文献里的链接、论文只是用到的别人的代码，一律不算。
- **论文给了两种写法的链接，任何一个有代码都算兑现。** 摘要和正文的链接有时不一致，作者账号也可能改过名。
- **每个“仓库已失效”都人工核对过。** 每个会议第一次跑完后都逐条看过，发现的提取错误都写成了测试用例。

所有阈值都在 [`pipeline/config.toml`](pipeline/config.toml) 里，完整规则见网站的[判定规则](https://calvin1989.github.io/still-coming-soon/zh/about.html)。

## 如果你是论文作者

- **已经上传了代码？** 什么都不用做。下一次每日检查（北京时间 10:17 左右）会发现，网站随之更新。
- **代码在其他分支？** 默认分支没有代码时，我们也会检查其他分支（`gh-pages` 这类网页分支除外），网站上会直接链接到有代码的分支。
- **代码在别的地方？** 比如在 Hugging Face，或者我们找错了仓库，请[告诉我们](https://github.com/Calvin1989/still-coming-soon/issues/new?template=wrong-entry.yml)。更正记在 [`data/overrides.jsonl`](data/overrides.jsonl) 里，每天重新检查也不会被覆盖，网站上的条目会链接到你的 issue。

网站不显示作者姓名。仓库为空可能有各种正当原因，我们关心的是整体情况，不是某一篇论文。

## 数据

所有数据都在 [`data/`](data/) 里，格式是 JSON Lines，每天提交一次，git 历史就是每次检查的记录。

| 路径 | 内容 |
|---|---|
| `data/papers/<venue>.jsonl` | 在 arXiv 上找到的录用论文 |
| `data/fulltext/<venue>.jsonl` | 每篇论文里含链接或承诺的段落 |
| `data/links/<venue>.jsonl` | 每篇论文自己的仓库，以及给出链接的那句话 |
| `data/snapshots/<venue>.jsonl` | 每个仓库最近一次的检查结果 |
| `data/schedule.json` | 自动获取的会议日期 |
| `data/overrides.jsonl` | 人工更正，每条对应一个 issue（格式见 [`pipeline/scs/overrides.py`](pipeline/scs/overrides.py)） |
| `data/events/<venue>.jsonl` | 作者带来的每一次状态变化（有新提交、仓库出现或消失）及日期 |

网站上还有每天更新的现成文件：

- [`papers.csv`](https://calvin1989.github.io/still-coming-soon/data/papers.csv)：全部论文，一篇一行，带状态和仓库。旁边是各会议的 JSON（`data/<venue>.json`）。
- [最近变化](https://calvin1989.github.io/still-coming-soon/zh/changes.html)，也可以订阅 [RSS](https://calvin1989.github.io/still-coming-soon/feed.xml)。
- 每个会议一个 [shields.io](https://shields.io/badges/endpoint-badge) 徽章：`https://img.shields.io/endpoint?url=https://calvin1989.github.io/still-coming-soon/badge/iclr2025.json`

## 工作原理

```mermaid
flowchart LR
  A["arXiv API<br/>录用论文"] --> B["arXiv HTML<br/>论文全文"]
  B --> C["论文自己的<br/>GitHub 链接"]
  C --> D["每天 git 浅克隆<br/>检查仓库"]
  D --> E["判定状态"]
  E --> F["网站"]
```

1. **找论文**（每月）：通过 arXiv 的 OAI-PMH 接口，拉取上次以来更新过的计算机类论文，留下备注里写了被会议录用的，比如 `Accepted at ICLR 2025`。workshop 论文和“under review”的论文会被排除。
2. **读全文**（每月）：读 arXiv 的 HTML 版，靠它的结构区分摘要、脚注和参考文献。
3. **找自己的仓库**（每天）：根据链接出现的位置和所在的句子判断。
4. **检查仓库**（每天）：`git clone --depth 1` 不检出文件，只列出最新一次提交里的文件，不消耗 GitHub API 配额。
5. **生成网站**（每天）：生成静态页面，部署到 GitHub Pages。

新会议会自动加入：每天从 [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) 读取会议日期，某个会议公布新一届的日期后，就照着上一届的设置改年份加进来。

## 自己运行

需要 Python 3.11+（只用标准库）和 `git`。

```bash
cd pipeline
python -m scs harvest  --out ../harvest.jsonl                       # arXiv OAI-PMH，最近更新的 cs 记录
python -m scs papers   --venue iclr2025 --harvest ../harvest.jsonl  # → data/papers/
python -m scs fulltext --venue iclr2025   # arXiv HTML → data/fulltext/（每篇间隔 3 秒）
python -m scs links    --venue iclr2025   # → data/links/
python -m scs probe    --venue iclr2025   # git clone → data/snapshots/
python -m scs build    --venue iclr2025   # → data/site/
python -m scs render                      # → public/
python -m scs readme                      # 更新两个 README 里的统计数字
```

每一步只读上一步的文件，可以单独重跑。测试不需要联网：`pip install pytest ruff && ruff check . && pytest`。

想跟踪别的会议，在 `pipeline/config.toml` 里加一段 `[venues.<key>]`，写上 arXiv 检索词和会议日期；再在 `[auto]` 里写上它在 ccfddl 里的文件，以后每年就会自动加入。设计记录见 [DESIGN.md](DESIGN.md)。

## 常见问题

<details>
<summary><b>这不是在点名批评吗？</b></summary>

网站不显示作者姓名，每一条只是把论文自己写的话和仓库里实际有的东西并排放着。真正有意义的是整体：“代码已公开”有多少时候并不成立，不同领域之间差多少。作者只要上传代码，第二天这一条就会变成“已开源”。
</details>

<details>
<summary><b>为什么只看 arXiv？</b></summary>

arXiv 开放批量获取元数据的接口（OAI-PMH），每篇论文还有结构化的 HTML 版。OpenReview 会拦截自动访问，会议论文集网站也没有全文接口。所以这里的数字是“在 arXiv 上的录用论文”，在这些会议里占了大多数。
</details>

<details>
<summary><b>“已开源”是说代码能跑吗？</b></summary>

不是，只说明仓库里至少有 5 KB 源代码。代码能不能跑、能不能复现论文，是另一个更难的问题。所以我们的数字只是下限。
</details>

<details>
<summary><b>为什么要等 90 天？</b></summary>

很多作者是在会议前后才整理代码的。会议刚开就把仓库标成没兑现不公平，所以每个会议开幕 90 天后才上线，网站上会写明每个待上线会议的日期。
</details>

## 引用

```bibtex
@misc{stillcomingsoon2026,
  title        = {Still Coming Soon: Checking Whether ``Code Will Be Released'' Comes True},
  author       = {Calvin},
  year         = {2026},
  howpublished = {\url{https://github.com/Calvin1989/still-coming-soon}}
}
```

## 许可证

代码采用 [MIT](LICENSE) 许可证。论文元数据来自 arXiv，仓库内容归各自作者所有。
