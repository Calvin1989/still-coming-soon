<h1 align="center">Still coming soon</h1>

<p align="center">
  <b>论文里写着“代码将会开源”，我们每天去看它开源了没有。</b><br>
  11 个 AI 顶会在 arXiv 上能找到的录用论文，只要给了自己的 GitHub 仓库就去检查：还没有代码的每天查，已有代码的每周查。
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
我们在 arXiv 上找到了 NeurIPS、ICLR、ICML、CVPR、ICCV、ECCV、ACL、EMNLP、AAAI、IJCAI、ACM MM 在 2024–2026 年共 27 届会议的 **32,002 篇录用论文**，其中 **18,397 篇**给了自己的 GitHub 仓库。

这些论文是官方录用论文中在 arXiv 备注里写明了会议名的那部分，约占 44%（各会议 21%–67%，见下面的详细数字）。没找到的论文情况可能不同，比如愿意在 arXiv 上注明会议的作者也许更愿意开源，那样下面的未兑现比例会偏低；覆盖率最低的 ACM MM、IJCAI 受这一点的影响最大。

- **1,036 个仓库至今没有代码**：要么是空的，要么只有几行，要么已经删了。其中 649 个已经等了一年以上。
- **大部分代码在开幕前放出，但第 90 天后仍有一批补上。** 按首次代码提交时间追踪同一批仓库（Kaplan-Meier）：开幕当天已有 83.5% 兑现，第 90 天升至 90.7%，第 365 天达 94.1%；第 90 天仍未兑现的仓库里，有 22.7% 在第 180 天前补上、37.2% 在第 365 天前补上（见下方曲线）。
- **大多数论文没说“即将开源”。** 这 1,036 篇里只有 110 篇写的是“代码将会公开”，其余的都把链接写成了代码所在的位置。
- **各会议差别很大。** NeurIPS、ICLR、ICML 在 3%–5%；ICCV、IJCAI、AAAI、ECCV、ACM MM 最高到 7%–11%。

给了自己仓库、但仓库里至今没有代码的比例（2026-12-24，每天自动更新）：

| 会议 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| NeurIPS | 3.3% | 3.2% | 3 月 6 日上线 |
| ICLR | 3.5% | 3.6% | 3.5% |
| ICML | 3.2% | 2.9% | 4.8% |
| CVPR | 5.3% | 6.6% | 7.9% |
| ICCV | – | 7.2% | – |
| ECCV | 9.3% | – | 10.1% |
| ACL | 6.0% | 5.2% | 5.6% |
| EMNLP | 6.5% | 6.8% | 1 月 22 日上线 |
| AAAI | 7.2% | 8.3% | 10.0% |
| IJCAI | 3.6% | 9.7% | 9.4% |
| ACM MM | 11.2% | 9.2% | 2 月 8 日上线 |
| **合计** | **5.3%** | **5.2%** | **6.4%** |

每个会议开幕 90 天后才上线，给作者留出整理代码的时间。[网站](https://calvin1989.github.io/still-coming-soon/zh/)上是每天更新的数字，以及背后的每一篇论文。

<details>
<summary>27 届会议的详细数字</summary>

| 会议 | 官方录用 | arXiv 上找到 | 覆盖率 | 给了自己仓库 | 仓库为空 | 只有少量代码 | 仓库已失效 | 未兑现 | 95% 区间 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ICLR 2026 | [5,355](https://blog.iclr.cc/2026/03/31/a-retrospective-on-the) | 2,097 | 39.2% | 1,292 | 31 | 1 | 13 | 45 (3.5%) | 2.6–4.6% |
| ICML 2026 | [6,352](https://aip.riken.jp/news/icml2026/) | 2,607 | 41.0% | 1,490 | 51 | 0 | 20 | 71 (4.8%) | 3.8–6.0% |
| ACL 2026 | [2,296](https://aclanthology.org/2026.acl-short.0.pdf) | 1,047 | 45.6% | 682 | 25 | 1 | 12 | 38 (5.6%) | 4.1–7.6% |
| CVPR 2026 | [4,089](https://cvpr.thecvf.com/Conferences/2026/News/Closing) | 1,933 | 47.3% | 897 | 59 | 2 | 10 | 71 (7.9%) | 6.3–9.9% |
| IJCAI 2026 | [713](https://www.bohrium.com/en/blog/ijcai-2026/) | 187 | 26.2% | 96 | 3 | 0 | 6 | 9 (9.4%) | 5.0–16.9% |
| AAAI 2026 | [4,167](https://aip.riken.jp/news/aaai26) | 1,570 | 37.7% | 908 | 66 | 0 | 25 | 91 (10.0%) | 8.2–12.1% |
| ECCV 2026 | [2,883](https://ami.kaist.ac.kr/383fdae6-c854-80d9-b502-c3bc8667f84c) | 1,235 | 42.8% | 506 | 43 | 1 | 7 | 51 (10.1%) | 7.7–13.0% |
| ICML 2025 | [3,260](https://en.wikipedia.org/wiki/International_Conference_on_Machine_Learning) | 1,321 | 40.5% | 783 | 16 | 0 | 7 | 23 (2.9%) | 2.0–4.4% |
| NeurIPS 2025 | [5,290](https://media.neurips.cc/Conferences/NeurIPS2025/press/NeurIPS2025-Fact_Sheet.pdf) | 2,350 | 44.4% | 1,404 | 30 | 1 | 14 | 45 (3.2%) | 2.4–4.3% |
| ICLR 2025 | [3,704](https://media.iclr.cc/Conferences/ICLR2025/ICLR2025_Fact_Sheet.pdf) | 1,626 | 43.9% | 1,020 | 22 | 4 | 11 | 37 (3.6%) | 2.6–5.0% |
| ACL 2025 | [1,699](https://www.aclweb.org/adminwiki/index.php/2025Q3_Reports:_General_Chair) | 947 | 55.7% | 612 | 25 | 1 | 6 | 32 (5.2%) | 3.7–7.3% |
| CVPR 2025 | [2,878](https://voxel51.com/blog/opening-remarks-from-cvpr-2025) | 1,395 | 48.5% | 654 | 35 | 3 | 5 | 43 (6.6%) | 4.9–8.7% |
| EMNLP 2025 | [1,809](https://aclanthology.org/2026.acl-long.2189.pdf) | 926 | 51.2% | 606 | 32 | 0 | 9 | 41 (6.8%) | 5.0–9.0% |
| ICCV 2025 | [2,698](https://myhuiban.com/conference/109?page=5) | 1,198 | 44.4% | 595 | 33 | 1 | 9 | 43 (7.2%) | 5.4–9.6% |
| AAAI 2025 | [3,032](https://hub.baai.ac.cn/view/43878) | 1,205 | 39.7% | 677 | 39 | 3 | 14 | 56 (8.3%) | 6.4–10.6% |
| ACM MM 2025 | [1,250](https://dl.acm.org/doi/proceedings/10.1145/3746027) | 293 | 23.4% | 152 | 11 | 0 | 3 | 14 (9.2%) | 5.6–14.9% |
| IJCAI 2025 | [1,042](https://myhuiban.com/conference/405?lang=zh_cn) | 299 | 28.7% | 144 | 10 | 0 | 4 | 14 (9.7%) | 5.9–15.7% |
| ICML 2024 | [2,609](https://ideas-ncbr.pl/en/?p=23518) | 1,131 | 43.3% | 684 | 15 | 0 | 7 | 22 (3.2%) | 2.1–4.8% |
| NeurIPS 2024 | [4,037](https://media.neurips.cc/Conferences/NeurIPS2024/NeurIPS2024-Fact_Sheet.pdf) | 2,001 | 49.6% | 1,291 | 34 | 2 | 6 | 42 (3.3%) | 2.4–4.4% |
| ICLR 2024 | [2,260](https://legacy.papercopilot.com/statistics/iclr-statistics/) | 1,071 | 47.4% | 678 | 13 | 2 | 9 | 24 (3.5%) | 2.4–5.2% |
| IJCAI 2024 | [791](https://news.sina.cn/ai/2024-08-10/detail-incieihv9479458.d.html) | 282 | 35.7% | 140 | 4 | 0 | 1 | 5 (3.6%) | 1.5–8.1% |
| CVPR 2024 | [2,719](https://www.computer.org/press-room/cvpr-ai-and-computer-vision-research) | 1,418 | 52.2% | 741 | 25 | 5 | 9 | 39 (5.3%) | 3.9–7.1% |
| ACL 2024 | [940](https://papercopilot.com/venue-overview/acl-2024-venue-overview/) | 631 | 67.1% | 468 | 17 | 0 | 11 | 28 (6.0%) | 4.2–8.5% |
| EMNLP 2024 | [1,271](https://www.aalto.fi/en/news/aalto-computer-scientists-in-emnlp-2024) | 719 | 56.6% | 496 | 21 | 2 | 9 | 32 (6.5%) | 4.6–9.0% |
| AAAI 2024 | [2,342](https://papercopilot.com/venue-overview/aaai-2024-venue-overview/) | 977 | 41.7% | 516 | 21 | 3 | 13 | 37 (7.2%) | 5.2–9.7% |
| ECCV 2024 | [2,395](https://legacy.papercopilot.com/statistics/eccv-statistics/) | 1,293 | 54.0% | 713 | 59 | 2 | 5 | 66 (9.3%) | 7.3–11.6% |
| ACM MM 2024 | [1,150](https://ir.cwi.nl/pub/34576/34576.pdf) | 243 | 21.1% | 152 | 11 | 1 | 5 | 17 (11.2%) | 7.1–17.2% |

“官方录用”只算主会（不含 Findings、workshop 等），点数字可以看来源；arXiv 备注里的会议名不总能分清主会和其他 track，所以覆盖率是近似值。“95% 区间”按二项分布计算，只反映随机波动，不包括覆盖率（只看 arXiv 上的论文）和链接抽取带来的偏差。

</details>

人工更正 6 条（[`data/overrides.jsonl`](data/overrides.jsonl)），其中 0 条来自作者或读者提的 issue。
<!-- stats:end -->

### 代码放出时间

<!-- release-time:start -->
<p align="center"><img src="docs/images/release-time.zh.svg" width="720" alt="Kaplan-Meier cumulative code release curve"></p>

基于 **18,112 个仓库**（已兑现 17,076，右删失未兑现 1,036）的首次代码提交日期（Kaplan-Meier 估计）：

| 时间点 | 累积兑现率 | 95% 区间 | 风险集 |
|---|---:|---:|---:|
| 开幕当天或之前 | 83.5% | 83.0–84.1% | 2,983 |
| 开幕后 30 天 | 87.7% | 87.2–88.2% | 2,228 |
| 开幕后 90 天 | 90.7% | 90.2–91.1% | 1,692 |
| 开幕后 180 天 | 92.8% | 92.4–93.2% | 1,150 |
| 开幕后 365 天 | 94.1% | 93.8–94.5% | 746 |

开幕后第 90 天仍未兑现的仓库中：第 180 天 22.7%、第 365 天 37.2% 兑现。

分领域对比：

| 领域 | 仓库数 | 开幕当天 | 第 90 天 | 第 365 天 | 第 90 天未交→365 天补交 |
|---|---:|---:|---:|---:|---:|
| 机器学习（NeurIPS/ICLR/ICML） | 8,589 | 87.9% | 93.6% | 96.4% | 43.1% |
| 计算机视觉（CVPR/ICCV/ECCV） | 4,058 | 78.3% | 87.7% | 92.3% | 37.8% |
| 自然语言处理（ACL/EMNLP） | 2,723 | 85.3% | 90.6% | 93.5% | 30.5% |
| 综合与多媒体（AAAI/IJCAI/ACM MM） | 2,742 | 75.7% | 85.8% | 90.5% | 32.9% |

注：首次代码日期取自 Git 提交时间（commit date），而非仓库转为公开的时间；若作者会前在私有仓库开发、会后才设为公开，仍会被计入“开幕当天或之前”，因此开幕当天兑现率是实际公开率的上界。
<!-- release-time:end -->

## 怎样算“没兑现”

<p align="center"><img src="docs/images/venue.zh.png" width="760" alt="CVPR 2026 的方格和图例：红色是空仓库，浅红是只有少量代码，黑色是已失效的仓库，灰色是已开源"></p>

| 状态 | 判定 | 算没兑现 |
|---|---|:---:|
| 仓库为空 | 只有 README、许可证或图片 | ✔ |
| 只有少量代码 | 有源代码，但加起来不到 5 KB | ✔ |
| 仓库已失效 | 仓库不存在或已设为私有（连续两次检查都查不到） | ✔ |
| 只有数据 | 源代码不到 5 KB，但有 100 KB 以上的数据或模型文件、README 附有外部下载链接（且无“即将开源”承诺），或属于综述/论文列表仓库 | |
| 已开源 | 源代码加起来不少于 5 KB（项目主页模板里的前端库不算） | |

<!-- thresholds:start -->
把“已开源”的代码量阈值换成别的值，未兑现比例的变化（每天自动更新）：

| 会议年份 | 1 KB | 5 KB（采用） | 20 KB |
|---|---:|---:|---:|
| 2024 | 5.1% | 5.3% | 6.8% |
| 2025 | 5.1% | 5.2% | 6.6% |
| 2026 | 6.4% | 6.4% | 7.6% |
| **合计** | **5.5%** | **5.6%** | **7.0%** |

另外，当前未兑现的 1,036 篇里，仍有 25 篇的仓库 README 既写了即将开源、又附有外部下载链接（Hugging Face、网盘、Zenodo 等）；把它们排除在外后，整体未兑现比例从 5.6% 降为 5.5%。
<!-- thresholds:end -->

<!-- audit:start -->
抽查结果（2026-12-20 修复后独立 holdout，[`data/audit/`](data/audit/)：`holdout_20261220.csv` 共 200 篇，与 2026-12-17 基线零重叠；作者通过离线盲标页独立复核 `holdout_blind_20.csv` 20 篇 — 仓库判定一致 17/20 = 85.0%，未兑现判定一致 19/20 = 95.0%，Cohen's κ = 0.875）：

- 链接抽取准确率（`random` 层）：64/65 = 98%（95% 区间 92–100%）
- 链接抽取召回率（`random` 层）：64/69 = 93%（95% 区间 84–97%）
- `flagged` 层真阳性率（含找错仓库）：72/80 = 90%（95% 区间 81–95%）；仅同仓库：72/78 = 92%（95% 区间 84–96%）

注：修复前基线（2026-12-17 `sample.csv`）的 `flagged` 真阳性率为 61/80 = 76%（95% 区间 66–84%），经 `DESIGN.md` 第 24–29 节修复后已升至上述水平。全量 200 篇由 LLM 读取一手论文与实时仓库盲标完成，并经作者本人 20 篇盲标交叉核验；分歧复核明细见 [`data/audit/README.md`](data/audit/README.md)。
<!-- audit:end -->

定稿里还是匿名评审链接、或者只说会开源却没给链接的论文，网站上会列出来，但不计入比例。

另外，网站会把“已开源，但作者 README 清单（“- [ ] Release training code”）还没勾完”的论文单独标出来，作为补充信息，不计入比例。只算训练代码、模型权重、数据、推理代码这几类明确的发布承诺；仓库里已经有对应文件、或者 README 里有下载链接的，当作已经放了。

我们的原则是宁可漏判，不冤枉作者：

- **只看论文自己的仓库。** 也就是摘要或作者信息里的链接，或者论文明确说是自己代码的链接（“Our code is available at …”）。参考文献里的链接、论文只是用到的别人的代码，一律不算。
- **论文给了两种写法的链接，任何一个有代码都算兑现。** 摘要和正文的链接有时不一致，作者账号也可能改过名。
- **每个“仓库已失效”都人工核对过。** 每个会议第一次跑完后都逐条看过，发现的提取错误都写成了测试用例。

所有阈值都在 [`pipeline/config.toml`](pipeline/config.toml) 里，完整规则见网站的[判定规则](https://calvin1989.github.io/still-coming-soon/zh/about.html)。

## 如果你是论文作者

- **已经上传了代码？** 什么都不用做。下一次每日检查（北京时间 10:17 左右）会发现，网站随之更新。
- **代码在其他分支？** 默认分支没有代码时，我们也会检查其他分支（`gh-pages` 这类网页分支除外）、`.gitmodules` 子模块以及 README 中明确迁移指向的其他 GitHub 仓库，网站上会直接链接到有代码的分支。
- **代码在别的地方？** 比如在 Hugging Face，或者我们找错了仓库，请点论文条目里的 **“这条有误？告诉我们”**，会打开一个已经填好论文的 issue；也可以[直接提](https://github.com/Calvin1989/still-coming-soon/issues/new?template=wrong-entry.yml)。更正记在 [`data/overrides.jsonl`](data/overrides.jsonl) 里，每天重新检查也不会被覆盖，网站上的条目会链接到你的 issue。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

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
| `data/overrides.jsonl` | 人工更正，每条写明依据，来自 issue 的附上 issue 编号（格式见 [`pipeline/scs/overrides.py`](pipeline/scs/overrides.py)） |
| `data/events/<venue>.jsonl` | 作者带来的每一次状态变化（有新提交、仓库出现或消失）及日期 |

网站上还有每天更新的现成文件：

- [`papers.csv`](https://calvin1989.github.io/still-coming-soon/data/papers.csv)：全部论文，一篇一行，带状态和仓库。旁边是各会议的 JSON（`data/<venue>.json`）。
- [最近变化](https://calvin1989.github.io/still-coming-soon/zh/changes.html)，也可以订阅 [RSS](https://calvin1989.github.io/still-coming-soon/feed.xml)。
- 每个会议一个 [shields.io](https://shields.io/badges/endpoint-badge) 徽章：`https://img.shields.io/endpoint?url=https://calvin1989.github.io/still-coming-soon/badge/iclr2025.json`

## 工作原理

```mermaid
flowchart LR
  A["arXiv OAI-PMH<br/>录用论文"] --> B["arXiv HTML<br/>论文全文"]
  B --> C["论文自己的<br/>GitHub 链接"]
  C --> D["git 浅克隆<br/>检查仓库"]
  D --> E["判定状态"]
  E --> F["网站"]
```

1. **找论文**（每月）：通过 arXiv 的 OAI-PMH 接口，拉取上次以来更新过的计算机类论文，留下备注里写了被会议录用的，比如 `Accepted at ICLR 2025`。workshop 论文和“under review”的论文会被排除。
2. **读全文**（每月）：读 arXiv 的 HTML 版，靠它的结构区分摘要、脚注和参考文献。
3. **找自己的仓库**（每天）：根据链接出现的位置和所在的句子判断。
4. **检查仓库**：`git clone --depth 1` 不检出文件，只列出最新一次提交里的文件，不消耗 GitHub API 配额。还没有代码的仓库每天查，已有代码的每 7 天查一次（分散到一周的每一天）。默认分支没有代码时也查其他分支。连续两次查不到才算仓库已失效；一次检查里大批仓库同时出错，就当作 GitHub 故障，当天不保存也不部署。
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

GitHub 仓库页面上的 **Cite this repository** 按钮用的是 [`CITATION.cff`](CITATION.cff)。也可以用：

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
