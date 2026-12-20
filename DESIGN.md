# still-coming-soon 设计文档

> 状态：已上线（[网站](https://calvin1989.github.io/still-coming-soon/)），11 个会议系列、27 届会议，每天检查。早期结果见第 10–12 节，最近的改动见第 21 节。

## 1. 做什么

追踪顶会论文里"代码即将开源"的承诺有没有兑现。

- 只收录**论文里明确给了 GitHub 仓库链接**的论文。给了链接，就算作出了承诺。
- 定期检查这些仓库：放了代码没有、什么时候放的、仓库还在不在。
- 网站上展示：每篇论文的当前状态、承诺了多少天、各会议的兑现率。

第一版（MVP）只做一个会议：**ICLR 2025 的录用论文**。

**论文来源改用 arXiv**（原计划 OpenReview）：实测发现 OpenReview 现在对匿名访问加了人机验证，必须登录才能用接口。arXiv 接口不用登录，做法是搜索备注（comment）里写了会议名的论文，比如 "Accepted at ICLR 2025"，再排除"在审""workshop""被拒"这类。代价是只能覆盖在 arXiv 上注明了会议的论文（ICLR 2025 能找到约 1600 篇，占录用总数的四成多）。

## 2. 状态怎么判定

每个仓库每次检查后得到一个状态。规则全部写成纯函数，阈值放在配置文件里，不写死在代码中。

| 状态 | 判定条件 | 网站上的说法 |
|---|---|---|
| `released` | 仓库里的代码文件达到阈值（暂定：代码文件总大小 ≥ 5 KB） | 已开源 |
| `partial` | 有代码文件，但没达到阈值 | 只放了少量代码 |
| `data_only` | 没有代码，但数据/模型文件 ≥ 100 KB（基准测试类论文常见） | 只放了数据 |
| `empty` | 没有代码，也没有像样的数据（只有 README、LICENSE、图片等） | 仓库还是空的 |
| `gone` | 仓库不存在（被删或设为私有） | 链接已失效 |
| `unknown` | 检查时超时或网络出错 | 不显示，下次重试 |

- "代码文件"按扩展名白名单判断：`.py .ipynb .cpp .cu .c .h .hpp .js .ts .java .jl .m .rs .go .sh .yaml`（白名单放配置文件）。
- `empty` 仓库的 README 里如果有 "coming soon"、"will be released"、"upon acceptance"、"即将开源" 这类话，额外记一个标记 `has_promise_text`，网站上会引用这句原话作为证据。
- **检查仓库用 git 浅克隆，不用 GitHub API**：`git clone --depth 1 --no-checkout --filter=blob:limit=256k` 只下载最新一次提交的文件列表和小文件，不占 API 次数，526 个仓库约 50 秒。超过 256 KB 的文件不下载内容，大小按 256 KB 计（只会更大，不影响判定）。
- 每次检查只记录事实（各扩展名的文件总大小、README 开头、最新提交时间），判定在生成网站数据时才做。改了阈值可以直接重新判定，不用重新检查仓库。

**另外两类没有仓库可查的论文**（单独列出，不计入"未兑现"，原因见第 7 节）：

| 类别 | 判定条件 |
|---|---|
| `anonymous` | arXiv 版本里只有匿名评审链接（anonymous.4open.science），没有 GitHub 仓库 |
| `no_link` | arXiv 版本写了"代码将会发布"，但全文没有仓库链接 |

**哪个链接算"论文自己的仓库"**（`links.py`，宁可漏判，不要错判）：
1. 摘要、标题区（作者信息、标题脚注）里的链接直接算。
2. 正文、脚注、附录里的链接，只有链接前面那句话在说"我们的代码"才算，例如 "Our code is available at …"、"Code: …"、"Code to reproduce the experiments is …"、"We release all code at …"。
3. 句子里出现 "builds upon"、"based on"、"official implementation of"、"we use"、"the code of X" 这类说法时不算，即使有 "our code"。
4. 参考文献里的链接一律不算。
6. 原话只说是项目主页（"Project page: github.com/…"）、没提代码的链接，不算代码承诺，不计入统计（不论仓库里有没有代码，避免只排除空仓库造成偏差）。
5. LaTeX 转 HTML 后脚注编号会粘在正文上（"allocations.⁹⁹ ⁹ Code is …"），先清掉再断句。

这些规则是对着 300 篇真实论文逐条核对出来的，核对中遇到的每个误判、漏判句子都写进了测试。

**承诺天数** = 今天 − 论文公开日期（OpenReview 上录用结果公布的日期）。

**放出代码的日期**：每天的检查结果会提交到 git，状态第一次变成 `released` 的那天就是放出日期。对于第一次检查时就已经开源的仓库，暂时用"第一次提交代码文件的 commit 日期"，这一步比较费 API 次数，放到第二阶段再定方案（见第 8 节）。

## 3. 整体结构

数据处理分六步，每一步是一个独立的命令，**上一步的输出文件就是下一步的输入**，任何一步都能单独重跑。

```
① papers        ② fulltext          ③ links         ④ probe        ⑤ build             ⑥ render
arXiv 接口  →   arXiv HTML 正文  →  论文自己的仓库 →  git 浅克隆  →  判定状态+统计  →   静态网页
sources/arxiv   sources/arxiv_html  links.py        probe.py       build.py+classify   render.py
data/papers/    data/fulltext/      data/links/     data/snapshots/ data/site/         public/
```

- **数据用 JSONL 文本文件存，直接提交进 git**。文本文件能看出每天变了什么；git 历史本身就是每天的检查记录，不需要另外建数据库。
  - 为了让 diff 只包含真正的变化：快照文件里不存检查时间（单独存在 `data/snapshots/<会议>.checked`）；网站数据 `data/site/` 不提交，部署时现场生成（其中"会议过去多少天"每天都变）。
- GitHub Actions：`daily.yml` 每天跑 ④⑤⑥ 并部署到 GitHub Pages；`monthly.yml` 每月跑 ①②③（arXiv 上会有新版本）；`test.yml` 每次提交跑测试。
- 网站是纯静态页面，部署在 GitHub Pages，没有后端，零成本。

### 目录

```
still-coming-soon/
├── pipeline/                 # Python，数据处理
│   ├── scs/
│   │   ├── models.py         # 数据结构（Paper、RepoLink、RepoStatus），只放定义
│   │   ├── config.py         # 读取 config.toml，所有阈值和白名单都从这里来
│   │   ├── store.py          # JSONL 读写
│   │   ├── sources/          # 每个来源一个文件，接口统一
│   │   │   ├── base.py       # 定义 Source 接口：fetch() -> list[Paper]
│   │   │   ├── arxiv.py      # 论文列表：联网抓取，或读取已保存的原始数据（--dump）
│   │   │   └── arxiv_html.py # 论文正文：下载 HTML 版并提取含链接/承诺的段落
│   │   ├── links.py          # 找出论文自己的仓库（第 2 节的规则）
│   │   ├── probe.py          # 用 git 浅克隆检查仓库，所有调用 git 的代码都在这里
│   │   ├── classify.py       # 状态判定，纯函数，不发任何网络请求
│   │   ├── build.py          # 汇总统计，生成网站用的 JSON
│   │   ├── render.py         # 把 JSON 填进 web/ 里的模板，生成静态网页
│   │   └── cli.py            # 命令行入口：python -m scs <步骤> --venue iclr2025
│   ├── tests/                # 99 个测试，不联网；fixtures/ 里是真实页面的结构样例
│   └── config.toml
├── web/
│   ├── templates/            # 页面模板（base.html、规则说明页中英文各一份）
│   ├── static/               # style.css、app.js（筛选和搜索，约 50 行）
│   └── i18n.json             # 中英文文案
├── data/                     # 数据文件，提交进 git
└── .github/workflows/        # daily.yml、monthly.yml、test.yml
```

## 4. 防止写成屎山的约定

1. **网络请求只出现在 `sources/` 和 `probe.py` 里。** 判定逻辑（`classify.py`）和统计逻辑（`build.py`）是纯函数，输入数据、输出结果，方便测试。
2. **加一个会议 = 在 `sources/` 里加一个文件**，实现同一个 `fetch()` 接口，其他代码一行不改。
3. **数据结构只在 `models.py` 里定义**，用 dataclass 加类型标注，模块之间不传裸字典。
4. **阈值、白名单、承诺短语都放 `config.toml`**，代码里不出现魔法数字。
5. **测试不联网。** 把真实的 API 返回存成 fixtures；`classify.py` 用表格式测试，每种状态至少一个正例和一个边界例子。
6. 工具：`ruff`（格式和检查）+ `pytest`，CI 里每次提交都跑。
7. 每个函数只做一件事；一个文件超过 300 行就考虑拆分。

## 5. 技术选型

| 部分 | 选择 | 理由 |
|---|---|---|
| 数据处理 | Python 3.11+，只用标准库 | 不需要装任何依赖；以后加 PDF 解析时再引入 PyMuPDF |
| 前端 | Python 直接生成静态 HTML（原计划 Astro） | 整个项目只用 Python 标准库，为几个页面引入 Node 工具链不划算。页面内容是静态 HTML，搜索引擎能收录；筛选和搜索用约 50 行原生 JS，没有 JS 也能完整显示。模板、样式、文案都在 web/ 里，不写在 Python 代码中 |
| 语言 | 中英双语 | 英文版面向国际社区（更容易拿 star），中文版方便在国内传播 |
| 部署 | GitHub Pages + GitHub Actions | 免费；每天定时跑 |

## 6. 前端设计

第一版照着 Killed by Google 和 CSRankings 做（单列列表、固定句式），能用但没有自己的样子：配色和字体几乎就是 GitHub 界面，读者看不到"仓库里到底有什么"。第二版重新设计，核心是**把"论文说了什么"和"仓库里有什么"并排对照**。

**页面结构**
- 首页：标题直接说结论（"在 ICLR 2025 是 3.3%，在 AAAI 2025 是 9.6%"，由数据生成），下面每个会议一行：左边是比例，右边是方格图，一个方格一篇论文，红色是未兑现。
- 会议页：一句话结论 + 方格图 + 图例。图例同时是筛选按钮，默认只显示未兑现的论文；点方格会跳到对应论文。
- 每篇论文：左边"论文里写着"，右边"仓库里有"（文件列表、大小、最后提交时间，README 里的原话）。已开源的论文只占一行。

**字体和颜色**
| 用途 | 选择 | 理由 |
|---|---|---|
| 论文标题、论文原话、页面大标题 | STIX Two Text | 科技期刊的排版字体，一看就是"论文里的话" |
| 仓库文件列表 | IBM Plex Mono | 像终端里 `ls` 出来的结果，是真实内容而不是装饰 |
| 界面文字 | IBM Plex Sans | 和 Plex Mono 同一家族 |
| 颜色 | 白底、墨色；红色只表示未兑现；荧光黄只用来标出原话里的承诺词 | 颜色都有含义，不做装饰 |

- 字体文件放在网站自己的目录里（`web/static/fonts/`，共 140 KB），不用 Google Fonts：国内加载不了。中文用系统字体。
- 刻意避开的套路：大数字统计卡片、圆角卡片加阴影、全大写小标签、用"·"连接的元信息、渐变色。

## 7. 措辞和边界

这个项目本质上是在公开"谁没兑现承诺"，处理不好会变成挂人，所以：

- **只陈述事实**：承诺日期、当前状态、README 原话。不写评价性的词（如"跑路"、"失信"）。
- **列表里不显示作者名字**，只显示论文标题和链接。
- **提供更正渠道**：作者如果代码放在别的地址，可以提 issue 或 PR 补充正确链接，我们会改。
- **"未兑现"只算能确认的情况**：仓库在但没有代码（空仓库、只有少量代码），或者仓库没了。"仍是匿名链接"和"没有仓库链接"单独列出、不计入未兑现。原因：arXiv 上的最新版本有时还是双盲评审期间的版本（例如有篇论文原话是 "…will be released … without breaking the double-blind rules"），作者可能把代码发在了项目主页，只是没更新 arXiv。
- **只有数据的仓库**（基准测试类论文常见）单独列出，不算未兑现。
- 页面上的句子只说事实："arXiv 上的版本写了代码将会发布，但没有给出仓库链接"，而不是"作者没给链接"。

## 8. 已解决和待解决的问题

已解决：
- **OpenReview 需要登录** → 改用 arXiv（见第 1 节）。
- **GitHub API 次数不够** → 改用 git 浅克隆（见第 2 节）。
- **arXiv 摘要里下划线写成 LaTeX 转义 `\_`**，会把链接截断 → 提取前先还原。
- **备注写法五花八门**（"(ICLR) 2025"、"ICLR'2025"、"ICLR-2025"）→ 正则已覆盖；排除词改为逐句判断，避免 "Accepted at ICLR 2025. Earlier version at a workshop." 这类被误排除。

- **只看摘要有偏差** → 加了正文分析（arXiv HTML 版，比解析 PDF 准），结果见第 11 节。
- **浏览器导出时段落被截断成 1500 字符**，长摘要结尾的链接被截断成错误的仓库名 → 用链接 href 里的完整名字补全；生产环境的解析器上限放宽到 4000 字符。
- **链接文字不是网址**（"Code is available here"）时无法按位置判断上下文 → 生产环境的解析器会把地址插回原文位置。

待解决：
1. **正文目前只分析了 300 篇随机样本**：在国内下载 arXiv HTML 很慢（实测约 50 KB/s，单篇最大 2.8 MB）。全量分析交给 GitHub Actions 的 monthly.yml（网络快，每篇间隔 3 秒，1626 篇约 2 小时）。
2. **只检查默认分支**：代码放在其他分支的仓库会被误判为空，目前没发现，但要留意。
3. **数据放在 Hugging Face 的基准测试论文**：仓库里只有 README 指向数据集，现在会算作"空"。可以检查 README 里有没有 huggingface.co/datasets 链接，单独标出来。
4. **放在 GitHub 以外的代码**（GitLab、Hugging Face、项目主页）目前识别不到。
5. **arXiv 版本可能是评审期版本**：可以用论文标题去 GitHub 搜索同名仓库，作为"没有仓库链接"这一类的补充核对。

## 9. 里程碑

| 阶段 | 内容 | 产出 |
|---|---|---|
| M1 | 跑通 ICLR 2025：拿论文 → 从摘要提取链接 → 检查仓库 → 输出统计 | 一份数字：有多少空仓库。数字不好看就及时止损 |
| M2 ✅ | 正文链接提取（arXiv HTML），用 300 篇随机样本重新测比例 | 见第 11 节 |
| M3 ✅ | 网站：中英双语列表页 + 规则说明页；GitHub Actions 定时更新和部署 | public/ |
| M4 ✅ | 加 CVPR 2025、AAAI 2025，比较各会议的兑现率 | 见第 12 节 |
| M5 ✅ | 建 GitHub 仓库、部署网站；全量正文分析交给 Actions；视情况加更多会议（NeurIPS、ACL、ACM MM 等） | 正式上线 |

## 10. M1 结果（2026-11-08，ICLR 2025）

| 步骤 | 数量 |
|---|---|
| arXiv 备注里提到 ICLR 2025 | 1833 |
| 判定为正式录用 | 1626 |
| 摘要或备注里给了 GitHub 链接 | 526 |

526 个仓库的状态：

| 状态 | 数量 | 占比 |
|---|---|---|
| 已开源 | 508 | 96.6% |
| 仓库为空 | 12 | 2.3% |
| 只放了少量代码 | 3 | 0.6% |
| 只放了数据 | 2 | 0.4% |
| 已失效 | 1 | 0.2% |

**结论：只看 arXiv 摘要，没兑现的比例只有 3.4%，话题性不够。** 但这个数字很可能偏低，原因是选择偏差：

- 只有 32% 的论文在摘要里放了链接，其余论文的链接在 PDF 里（脚注 "Code will be released at …" 是最常见的承诺写法）。
- 很多作者是代码放出来之后才把链接补进摘要的，arXiv 接口返回的是最新版摘要，所以"摘要里有链接"本身就偏向"已开源"。

下一步要先解决这个偏差，再决定做不做下去（见第 9 节 M2）。

## 11. M2 结果（2026-11-08，ICLR 2025，300 篇随机样本）

从 1626 篇里按固定随机种子抽 300 篇，298 篇有 arXiv HTML 版。

| 方法 | 找到自己仓库的论文 | 其中未兑现（空 + 少量代码 + 失效） |
|---|---|---|
| 只看 arXiv 接口里的摘要 | 98 篇（33%） | 4 个（4.1%） |
| 看正文 | 190 篇（64%） | 9 个（4.7%） |
| 其中只在正文里找到的 | 92 篇 | 5 个（5.4%） |

另有 2 篇只有匿名评审链接、3 篇写了"将会发布"但没有仓库链接。把这两类也算上：195 个承诺中 14 个没兑现，**7.2%**（95% 置信区间大约 ±3.6 个百分点）。

**结论：第 10 节"摘要有选择偏差"的猜测基本不成立。** 看正文让覆盖率翻了一倍，但未兑现比例只从 4% 左右升到 5%~7%。ICLR 2025 的真实情况大约是：每 20 个承诺里有 1 个没兑现。

**写了"将会发布"的承诺非常少**：样本里只有 4 个，全部已兑现。大多数论文到 arXiv 上的版本时，写的已经是"代码在这里"。

**这对项目意味着什么**：按比例推算，ICLR 2025 全部录用论文里大约有一两百篇没兑现，绝对数量仍然可观，但比例不够惊人。可能的方向：
1. **换会议测一次再决定**：ICLR 用 OpenReview、开源文化最强，可能是兑现率最高的会议。CVPR、AAAI、ACM MM 等的比例可能明显更高；用同一套流程，加一个会议只需改配置。
2. **改成正面的"代码开源率榜单"**：比较各会议、各年份的开源率和放出代码所需时间，话题性来自对比，而且不容易得罪人。
3. **保持现状**：列表本身仍有用，但单靠 ICLR 数据传播力有限。

## 12. M4 结果（2026-11-08，三个会议对比）

| 会议 | arXiv 上的录用论文 | 有自己仓库链接的 | 未兑现（空 + 少量代码 + 失效） | 正文样本里的未兑现 |
|---|---|---|---|---|
| ICLR 2025 | 1,626 | 613 | 20（**3.3%**） | 9 / 189（4.8%） |
| CVPR 2025 | 1,393 | 472 | 37（**7.8%**） | 6 / 73（8.2%） |
| AAAI 2025 | 1,205 | 303 | 29（**9.6%**） | 5 / 69（7.2%） |

- "有自己仓库链接的"：ICLR 用了 300 篇正文样本 + 其余论文的摘要；CVPR、AAAI 各用了 150 篇正文样本 + 其余论文的摘要。正文样本的结果和全部数据一致。
- ICLR 和 CVPR、AAAI 的差别在统计上显著（两比例检验 z 约 3.3 和 4.0）。
- **结论：会议之间差两到三倍，"跨会议对比"是这个项目最有话题性的角度。** 网站首页已经改成以对比为主。

下一步：部署上线；全量正文分析在 GitHub Actions 上跑完后，比例会更准；再加几个会议（NeurIPS、ACL、ACM MM、IJCAI 等）让对比更完整。

### 12.1 全量正文分析后的结果（2026-11-08，GitHub Actions 第一次 monthly 运行）

| 会议 | 有自己仓库链接的 | 空 | 少量代码 | 失效 | 未兑现 |
|---|---|---|---|---|---|
| ICLR 2025 | 1,022 | 23 | 5 | 11 | **3.8%** |
| CVPR 2025 | 655 | 37 | 6 | 6 | **7.5%** |
| AAAI 2025 | 482 | 36 | 6 | 9 | **10.6%** |

- 看全文后，找到自己仓库的论文从约 1,400 篇增加到 2,159 篇，会议之间的差距保持（AAAI 是 ICLR 的近 3 倍）。
- 第一次全量运行后逐条核对了"仓库已失效"，修掉了几类提取错误：两个网址连写（"CoLeG-Mathhttps"）、LaTeX 下划线的不同写法（`_\_`、HTML 里的 `˙`）、脚注命令残留（"00footnotetext"）、网址后紧跟下一句的单词（"TimeCAPSee"）。修复后失效数从 44 降到 26，抽查的都是真 404。
- daily.yml 增加了重新找链接这一步（不联网，几秒），以后改进规则，第二天自动生效。

## 13. 扩展到 10 个会议（2026-11-08）

新增 NeurIPS 2025、ICML 2025、ICCV 2025、ACL 2025、EMNLP 2025、IJCAI 2025、ACM MM 2025。

- 筛选规则：ACL 要排除 NAACL、EACL（用 `(?<![A-Za-z])ACL`）；ACL、EMNLP 只算主会，排除 Findings、Industry Track、System Demonstrations；ACM MM 的写法最多（"ACM MM 2025"、"ACM Multimedia 2025"、"MM '25"），同时排除 MMM、ICMM。
- 首页按未兑现比例从低到高排列。
- 只看摘要的预览：ICML 3.8%、NeurIPS 4.0%、ACL 5.0%、IJCAI 6.5%、ICCV 7.1%、ACM MM 8.9%、EMNLP 10.2%。全量正文分析由 monthly 完成后会更新。
- 初步规律：机器学习三大会（ICLR、ICML、NeurIPS）约 4%，视觉会议（CVPR、ICCV）约 7%，AAAI、EMNLP、ACM MM 在 9%–11%。

### 13.1 全量结果（2026-11-08）

| 会议 | 有自己仓库的 | 空 | 少量代码 | 失效 | 未兑现 |
|---|---|---|---|---|---|
| ICML 2025 | 784 | 20 | 1 | 7 | **3.6%** |
| ICLR 2025 | 1,022 | 23 | 5 | 11 | **3.8%** |
| NeurIPS 2025 | 1,410 | 39 | 1 | 17 | **4.0%** |
| CVPR 2025 | 655 | 37 | 6 | 6 | **7.5%** |
| ACL 2025 | 613 | 38 | 3 | 7 | **7.8%** |
| ICCV 2025 | 597 | 39 | 1 | 9 | **8.2%** |
| ACM MM 2025 | 153 | 13 | 0 | 3 | **10.5%** |
| EMNLP 2025 | 610 | 50 | 4 | 10 | **10.5%** |
| AAAI 2025 | 481 | 36 | 6 | 9 | **10.6%** |
| IJCAI 2025 | 143 | 12 | 1 | 4 | **11.9%** |

- 分档：机器学习三大会约 4%；CVPR、ACL、ICCV 约 8%；EMNLP、ACM MM、AAAI、IJCAI 超过 10%。
- 核对"已失效"时又修了三类提取问题：LaTeX 颜色命令和下一个网址粘连（"BioDetmagentagithub.com"）、作者用 `github.com/anonymous/…` 占位（改为归入"仍是匿名链接"）、摘要里网址中间多了空格（"E- LDA"，改用正文里的完整链接）。

## 14. 加入 2024、2026 年的会议（2026-11-08）

新增 2026 年的 AAAI、ICLR、CVPR、ICML、ACL、IJCAI、ECCV、EMNLP、ACM MM、NeurIPS，以及 2024 年的同一批会议（ICCV 只在奇数年开，2024 年是 ECCV），共 30 个会议。2026 年的日期都核对过官网：

| 会议 | 开幕 | 网站上线（+90 天） |
|---|---|---|
| AAAI 2026 | 2026-01-20 | 已上线 |
| ICLR 2026 | 2026-04-23 | 已上线 |
| CVPR 2026 | 2026-06-03 | 已上线 |
| ACL 2026 | 2026-07-02 | 已上线 |
| ICML 2026 | 2026-07-06 | 已上线 |
| IJCAI 2026 | 2026-08-15 | 2026-11-13 |
| ECCV 2026 | 2026-09-08 | 2026-12-07 |
| EMNLP 2026 | 2026-10-24 | 2027-01-22 |
| ACM MM 2026 | 2026-11-10 | 2027-02-08 |
| NeurIPS 2026 | 2026-12-06 | 2027-03-06 |

- **等待期**：会议刚开幕就把仓库标成"未兑现"不公平，所以开幕满 `[schedule] wait_days`（90）天才上网站。还没到时间的会议在首页对应年份下列出上线日期。
- **工作流不再写死会议列表**：`python -m scs venues --when held` 给 monthly（已开幕就开始抓论文，到上线时数据已经准备好），`--when due --with-data` 给 daily。以后加会议只改 config.toml。monthly 用 `max-parallel: 8`，避免同时请求 arXiv 太多被限流。
- **首页按年份分节**，新的年份在前，每个会议注明开幕了多少天。标题只比较同一年的会议，因为 2026 年的会议过去的时间短，直接和 2025 年比会显得更差。
- **正文分批保存**：2026 年的会议第一次要抓几千篇正文，ICLR、CVPR 可能超过 Actions 5 小时的上限，超时的任务什么都不会提交。现在每 200 篇保存一次，`--minutes 240` 到点就停，下个月接着抓。
- IJCAI 2026 和 ECAI 合办，备注常写 "IJCAI-ECAI 2026"，规则兼容；只写 "ECAI 2026" 的不收（宁可漏收）。
- **2024 年**：作用是看"晚了很久，代码最后到底来了没有"。原以为 2023 年 12 月以前提交的论文没有 arXiv HTML 版，实际抓下来 99% 都有（arXiv 补生成了旧论文）。

### 14.1 前端：多个年份

三个年份的方格图全堆在首页会很长，也会让人把不同年份直接比。调整为：

- **每年一个页面**（`2024.html`、`2025.html`、`2026.html`），首页就是有数据的最新一年。方格图上方的大号年份是切换标签，像报纸的分栏标题。
- **逐年对比表**放在每个年份页的标题下面：一行一个会议，一列一年，数字下面一条红色短线表示比例，还没上线的格子写上线日期。表头写每一年开幕了多少天，提醒读者年份越早、时间越长。行按各年平均比例从低到高排。
- **会议页顶部**加了"回到这一年"和"同一会议的其他年份"的链接。
- 标题只比较同一年的会议。
- 手机上对比表的说明文字可以换行，三列年份放得下。

## 15. 2024、2026 年数据跑完后的检查（2026-11-08）

逐条看了新会议 143 个"仓库已失效"，绝大多数确实是作者删了或从没建过。修了两类误判：

- **提取错误**：`gist.github.com/…` 是代码片段，不是仓库，不再当仓库；`github.com/xxx/xxx` 是忘了替换的占位链接，按匿名链接处理。
- **论文里给了两个写法**：摘要和正文的链接不一致、作者账号改过名、名字后面粘了单词（`parsacare`、`JudgeCode`）。现在主链接不存在时，probe 会再检查论文里的其他写法，有代码就不算没兑现，网页上注明原来的链接不存在。
  - 备选必须像是同一个仓库：同一账号且名字相近（互相包含，或者短名字的每个词都是长名字里的词或首字母缩写，如 IRT = Item Response Theory）；或者名字相同且账号相近（`sxq` / `sxq11`）。
  - 一开始只要求"同一账号"，结果把同一作者的其他项目也当成了备选（`ReflectionV` → `ClearVQA`），所以加了名字相近的要求。
  - 全部 25 个会议里因此改判 7 篇，都核对过是同一个项目。
- 顺带确认 NeurIPS 2024 正好 2000 篇是巧合：arXiv 返回 2409 条，最后一页也抓到了，过滤后剩 2000。

## 16. 先加 2027 年已公布日期的会议（2026-11-08）

AAAI（02-16）、ICLR（04-26）、CVPR（06-20）、ICML（07-31）、IJCAI（08-07）、ACL（08-17）、ICCV（10-02），日期都来自官网。EMNLP（只说了 11 月初、墨西哥或中美洲）、NeurIPS（只说了欧洲）、ACM MM（只说了香港）还没有具体日期，公布后再加。

还没有任何结果的年份不单独成页、不在对比表里占一列（否则 2027 年会是一整列"x 月 x 日上线"，手机上也放不下）。这些会议列在最新一年页面的"暂不展示"里，第一个会议满 90 天后这一年自动出现。

## 17. 会议公布日期后自动加入（2026-11-08）

以前每年都要手动把新会议写进 config.toml。现在 daily 第一步运行 `python -m scs schedule`：

- **日期来源**：ccfddl/ccf-deadlines（ccfddl.com 的数据，社区维护，会议一公布通常很快就更新）。每个会议一个 YAML 文件，只用 `year` 和 `date` 两项，逐行读，不引入 YAML 库。日期取第一天；写的是 TBD、格式不对或年份对不上就跳过。
- **生成设置**：用同一会议更早的最近一年（必须是 config.toml 手写的）复制，检索词、匹配规则、名称里的年份换掉（包括 `'26`、`(?:20)?26` 这类简写），排除规则不变。
- **记录**：发现的会议写到 `data/schedule.json`，随 daily 提交，monthly 读同一个文件。手写的会议优先；某个会议的文件读取失败时保留原来的记录，不影响当天其他步骤。
- **注意**：ccfddl 记的多是正会日期，比我们手写的开幕日（含 workshop）晚一两天，对 90 天等待期来说只会更保守。新会议如果改了名字或评审方式（比如 IJCAI-ECAI 合办），自动生成的匹配规则可能漏收，这种情况在 config.toml 手写一段覆盖即可。

## 18. 作者清单（补充信息，2026-11-08）

很多 README 有 "- [x] Release inference code / - [ ] Release training code" 这样的清单。已开源的论文里，作者自己清单上还没勾的项单独标出来，**不计入未兑现比例**。原则是宁可漏标，不冤枉作者。

- **存什么**：probe 读完整 README，只把所有勾选项（最多 40 项）和"已经放了哪些类别"存进快照，不存 README 全文。筛选和分类在 build 里做，改规则不用重新检查仓库。
- **算什么**：只认以 Release / Open-source / Upload / Publish 开头、或 "Training code" 这类短名词的项，而且只认训练代码、模型权重、数据、推理/评测代码四类。扩展计划（more、other datasets、new version、integration、support、Code for XX dataset）、删除线、HTML 注释、论文本身、说明文档类的项都不算。
- **交叉核对**：没勾的项如果仓库里已有对应代码文件（train.py、infer.py …），或 README 里有 Hugging Face、网盘、Zenodo、GitHub Releases 等下载链接，当作作者忘了勾。
- **试跑**：CVPR 2024/2025、NeurIPS 2024、ICLR 2025 共 3,667 个仓库。宽松规则下标出 68 个，抽样发现不少是长期计划；逐步收紧并加上交叉核对后剩 7 个（已开源仓库的 0.2%），逐条核对都是明确没兑现的承诺。每类误判都写成了测试用例。
- **网站**：图例里单独一个"已开源，但作者清单没勾完"的按钮，默认不按下；条目下面原样引用没勾的清单项，不下结论。
- **顺带修了一个 bug**：`.entry.compact` 的 `display: flex` 盖过了 `.entry[hidden]`，会议页默认会把所有已开源的论文也显示出来（计数是对的）。改成 `display: none !important`。

## 19. 会议页的论文列表改成可折叠的分组列表（2026-11-08）

以前每篇论文都展开了完整的证据（论文原话、仓库文件、README），一篇 300 多像素，CVPR 2026 一页 2.6 万像素高，手机上将近 4 万，滚到中间就不知道在看哪一类。参考 GitHub Issues、Linear 这类长列表：

- **一篇一行**：方块（颜色同方格图）、标题、仓库名，右边是展开箭头。用 `<details>`，没有脚本也能点开。展开后才显示"arXiv 论文 · 会议过去 N 天"和"论文里写着 / 仓库里有"。同一会议的天数几乎都一样，放在每行右边没有信息量，所以挪进展开内容。
- **按状态分组**：每组一个小标题和数量，顺序和图例一致；筛选、搜索时数量跟着变，空组隐藏。
- **工具栏吸顶**：篇数、"全部展开 / 全部收起"、搜索框。条目设 `scroll-margin-top`，点方格跳过去时不会被挡住，并自动展开。
- **已开源的论文**只有一行，标题链到 arXiv，仓库名链到 GitHub。
- **标题里的 LaTeX** 整理成能读的文字：`A$^3$` → A³，`$\beta$-DPO` → β-DPO。

CVPR 2026 一页从 2.6 万像素降到约 7 千，手机上从约 4 万降到 1.1 万。配色、字体不变。

## 20. arXiv 检索接口被拦，改用 OAI-PMH（2026-12-02）

12 月 2 日的月度任务 29 个会议全部在十几秒内失败。原因是 arXiv 的检索接口 `export.arxiv.org/api/query` 对自动访问一律返回 403（从用户自己的网络访问也是，按编号查一篇也不行；同期其他项目也报了同样的问题）。论文页和 HTML 全文（arxiv.org/html）正常，OAI-PMH（oaipmh.arxiv.org）正常，而且返回的 arXivRaw 格式里有备注（comments）。

- **怎么找论文**：OAI-PMH 不能按关键词搜，只能按学科和日期拉"这段时间更新过的全部记录"。所以每月由一个 harvest 任务按顺序拉 cs 类的更新（一天两千多条、两页，二十秒左右），只留下备注里提到会议名的记录，交给各会议的 papers 步骤用原来的规则细筛，**增量合并**进已有论文（不再整份替换）。
- **为什么不会漏**：作者在备注里写上 "Accepted to …" 时记录的更新日期会变。已有论文的会议从上次拉到的日期往前 3 天开始；第一次抓的会议从开幕前 150 天开始（各会议的录用通知都在开幕前两到五个月）。
- **上次拉到哪天**记在 `data/harvest.json`，由 finish 任务在全部成功后才更新；有任务失败就不更新，下次从旧日期重新拉。
- **只拉 cs**：主类别是 stat.ML、eess.IV 的论文一般都交叉列到 cs，在 cs 集合里；纯 eess 的极少。
- 测试里存了一段 arXiv 的真实返回（`tests/fixtures/oai_page.xml`），防止解析和实际格式对不上。注意 arXiv 给的翻页标记本身就是编码过的文字，发回时要再整体编码一次（浏览器里验证过能翻到第二页）。
- 顺带把用到的 actions 都升到用 Node.js 24 的版本（GitHub 提示 Node.js 20 已弃用）：checkout v5、setup-python v6、upload-artifact v6、download-artifact v7、upload-pages-artifact v5、deploy-pages v5。upload-pages-artifact 从 v4 起默认不上传以点开头的隐藏文件，网站输出里没有这类文件，不受影响。
- **第一次运行（12 月 2 日）**：harvest 从 6 月 13 日拉到 12 月 2 日，用了 14 分钟，GitHub 的服务器能正常访问 OAI-PMH；29 个会议里 28 个成功，ACM MM 2026 补上了。ICML 2025 失败在提交那一步：二十多个任务在两三分钟内同时推送，5 次重试都被别人抢先。改成各会议任务把结果作为 artifact 交给 finish，由 finish 一次提交；finish 在 harvest 成功时就运行，有会议失败也照样提交其他会议的数据，只是不更新 `data/harvest.json`。

## 21. 防止故障数据上线、降低检查量、人工更正（2026-12-17）

**起因**：查看每天的检查历史，11 月 12 日和 12 月 14 日各有一次运行把约 6 千、1.5 万个仓库（后一次占全部的 84%）判成"已失效"，照常提交并部署，半天后的下一次运行才恢复。这些快照里没有错误信息，是 git 的报错里出现了 `could not read username`，被当成仓库不存在。最可能的原因是每天两次、每次约 1.8 万个匿名克隆，被 GitHub 限流后返回 401。

- **哨兵**：每次检查前先 `git ls-remote` 本项目的仓库（`canary_repo`），查不到就报错退出，不保存任何结果。
- **故障判断**（`probe.outage_reason`）：一次检查里原本存在的仓库同时"不存在"超过 max(5 个, 3%)，或出错超过 max(20 个, 20%)，就当作故障，报错退出。平时每天新失效的只有零到两个。报错后 daily 的提交和部署都不执行，网站保持上一次的数据，晚上的备用运行再试。
- **失效要连续两次确认**（`probe.merge_snapshot`、快照的 `misses` 字段）：第一次查不到时沿用上次的结果，状态不变；连续第二次才算失效。以前没见过的仓库第一次查不到时显示为"检查失败"（unknown），第二天确认。检查出错（超时等）时也沿用上次的结果，不再用空结果覆盖。
- **分层检查**：已开源的仓库每 7 天查一次，按仓库名分散到每一天（`due_today`）；其余仓库每天查。早上那次已经成功提交时，晚上的备用运行直接跳过。每天的克隆从约 3.5 万次降到约 3,600 次，限流的根源也去掉了。全部会议跑一遍约 10 分钟。
- **其他分支**：默认分支没有代码时，再看其他分支（网页、文档、机器人分支除外，最多 3 个），取代码最多的那个。12 月 17 日全量运行：895 个空仓库和只有少量代码的仓库里，有 21 个的代码在其他分支（例如 `code`、`dev`、`FedTSP_CVPR2026`），从"未兑现"改为"已开源"，网站上写明分支并直接链接过去。一个仓库放几个项目、每个项目一个分支时，取到的不一定是这篇论文的分支；按"宁可漏判"的原则算已开源，读者可以点进分支核对。
- **快照瘦身**：已开源的仓库不再保存 README（只有没兑现的仓库要从 README 里找"即将开源"的原话；发布清单单独保存，不受影响）。README 原来占快照文件的七成，快照从 35 MB 降到约 12 MB，已开源仓库改 README 也不会再出现在每天的提交里。
- **人工更正**（`data/overrides.jsonl`，`scs.overrides`）：自动判定每天重跑，直接改数据会被覆盖，所以更正单独存一个文件，在 links 和 build 两步应用。四种：`repo`（代码在另一个仓库）、`not_own`（找到的仓库是别人的代码）、`elsewhere`（代码不在 GitHub 上，算已开源）、`exclude`（不该列出）。每条必须写 issue 编号或说明，网站上标出"已人工更正"并链接到 issue。格式不对时测试失败。
- **README 自动生成**（`python -m scs readme`）：两个 README 里 `<!-- stats:start -->` 和 `<!-- stats:end -->` 之间的数字每天和网站一起生成，比例的算法和网站首页相同。


## 22. 判定准确性、变化记录和公开数据（2026-12-17）

第 21 节之后接着做的几件事，判定规则的每一处改动都用全部数据跑过，逐条看过受影响的论文。

- **常见工具库**（`config.toml` 的 `[links] tools`）：nanoGPT、vllm、tiktoken、jax、diffusers、Time-Series-Library、llm-attacks、equinox 等。出现在摘要以外的地方时不算论文自己的仓库。摘要里的链接仍然总算（工具库团队自己的论文会这样写）。
- **引用别人代码的说法**（`links._NOT_OWN_NEAR`）：we utilize/adopt/employ …、we base our implementation on …、whose code can be found here、inspired by、leaderboard。只检查紧挨着链接的那一句：第一版也拿去检查整段话，把一篇论文自己的仓库（`simonheilig/porthamiltonian-dgn`，同段里有 "inspired by"）误判成别人的，改了。最终 28 篇论文受影响，逐条看过都对，其中几篇因此找到了真正属于自己的仓库（`cleanlab` → `outlier-gradient-analysis`、`llm-attacks` → `AutoDAN`、SEDD → `s-sahoo/duo`、gRNAde → `darkflash03/SOLD`）。
- **多篇论文认领同一个仓库**：144 个，绝大多数是同一团队多篇论文共用一个仓库（LMOps、EasyEdit、OpenOCR）。规则管不到的 6 个误认写进了 `data/overrides.jsonl`，每条写明论文原话作为依据。HEBO、LTRP 两条看原话判断不了，没动。
- **子目录**（`build.code_dir`）：论文链接到 `…/tree/<分支>/<目录>` 时，只看那个目录有没有代码。共 106 条这样的链接。第一版对所有目录都这样做，21 篇从"已开源"变成"空"，逐个看后发现一半是冤枉的：框架里的示例和配置目录（`mmpose/projects/rtmo`，代码在 mmpose 主体里）、提示词和补充材料目录、改过结构后已经不存在的目录。收紧为：目录必须存在、最多两层、名字不是 examples/projects/contrib/configs/prompts/extensions/papers/数据/文档之类。最终 10 篇变为"空"，都是多项目仓库里这篇论文的目录只有 README（如 `AdvancedLiterateMachinery/OCR/Platypus`、`IntelLabs/…/SK-VQA`），1 篇只有少量代码。
- **备选仓库**：从"主链接不存在时"扩到"主链接没有代码时"，并容忍名字里差两个字母以内的拼写错误（`power-asymmetric` / `power-assymetric`）。
- **项目主页模板里的 JS**（`probe.VENDOR_EXT`）：`*.min.js` 和 bulma、jquery、bootstrap、fontawesome 等前端库的文件不计入代码量。只放了项目主页的仓库（共用同一个模板，前端库约 409 KB）以前被算成已开源，现在是"只有少量代码"。已开源的仓库每周重新检查，一周内全部按新规则更新。
- **变化记录**（`scs.events`，`data/events/<venue>.jsonl`）：每次检查后记下状态变化。只记作者真的做了什么的情况（有新提交，或仓库出现/消失）；判定规则改动引起的变化不记，否则这次的改动会被当成"本周新兑现"。网站新增"最近变化"页和 RSS（`feed.xml`）。
- **公开数据和传播**：网站输出 `data/papers.csv`（全部论文一张表）、各会议的 JSON、每个会议的 shields.io 徽章（`badge/<venue>.json`）、`sitemap.xml`、`robots.txt`；每页加了 canonical、中英文互指和分享卡片（Open Graph）。分享卡片图和 README 截图由 `pipeline/scripts/screenshots.py` 生成（需要 playwright，不在每日任务里，数字变化大时手动跑一次）。
- 没做：兑现曲线（会后 90/180/365 天有多少兑现）。需要每篇论文的历史状态，变化记录从今天开始积累，几个月后再做。

## 23. 说明和实现对齐、误差范围、覆盖率、人工抽查（2026-12-17）

针对第二轮外部意见做的改动。

- **说明和实现对齐**：README 和关于页原来写"每天检查每个仓库""只看默认分支"，和第 21、22 节之后的实现不符。改成：未兑现的仓库每天查，已开源的每 7 天查一次；会看其他分支和论文指向的子目录；连续两次查不到才算失效；前端库不算代码。
- **误差范围**（`readme.wilson`）：README 详细数字表加了 95% 区间（Wilson 区间），只反映随机波动。"时间久了比例降不降"改成同一会议最早一届和最近一届比（`readme.over_time`），并说明差别是否超出误差范围：10 个会议里 8 个是最早那届更低，但都在误差范围内。这是不同届之间的比较，不是同一批论文的跟踪；真正的兑现曲线等变化记录积累几个月后再做。
- **阈值敏感性**（`build.THRESHOLDS`）：每次 build 同时算"少于 1 KB / 5 KB / 20 KB 算没有代码"三种阈值下的未兑现数（`undelivered_at`），README 列表展示。全部会议 6.0% / 6.3% / 8.5%，阈值从 1 KB 放到 5 KB 几乎不变，结论不依赖阈值的选法。
- **覆盖率**（`data/coverage.json`）：各会议主会的官方录用数，每条附来源链接。arXiv 上找到的论文约占 44%，各会议 21%（ACM MM 2024）到 67%（ACL 2024）。README 详细数字表加了官方录用数和覆盖率两列，正文说明没找到的论文情况可能不同。来源里官方的 fact sheet、论文集前言、官方博客优先；找不到时用第三方统计，`note` 里写明。新增一届会议时要补这个文件，没补的那届在表里显示"–"，不影响其他数字。
- **纠错通道**：网站上每条未兑现和"arXiv 版本里没有仓库"的论文加了"这条有误？告诉我们"链接，点开是预填了论文链接和标题的 issue 表单。README 末尾写人工更正的条数和其中来自 issue 的条数。新增 `CONTRIBUTING.md`（怎么报错、更正怎么落到 `data/overrides.jsonl`、改判定规则要用全部数据跑一遍并逐条看差异）和 `CITATION.cff`。
- **人工抽查**（`scs.audit`，`data/audit/`）：`audit-sample` 抽 200 篇，120 篇从全部论文随机抽（估计链接抽取的准确率和召回率），80 篇从判为未兑现的论文里抽（估计未兑现数字有多少是真的）；两层打乱顺序，程序结果放在最后几列，标的人先隐藏。`audit-score` 只算已标注的行。标注说明在 `data/audit/README.md`。结果出来后写进 README。
- 没做：把数据移到单独分支或仓库。`data/papers` 约 52 MB，每月 harvest 时才变；每日提交只改 snapshots、site 和 events，体积增长慢，git 历史本身就是每天状态的存档。等发 Zenodo 数据集时再按版本打包。

## 24. 抽查发现的四处判定规则修复（2026-12-19）

根据第 23 节人工抽查（200 篇初标）暴露的共性误差，修复四处规则并同步测试：

- **AAAI `Code —` 标签写法**（`links.py`、网站高亮 `render_parts.py`）：AAAI 2025/2026 官方模板生成的 `Code — https://github.com/...` 原来只认冒号不认破折号，漏掉大量官方代码链接。改为允许 `: / — / –` 后，全库新增 **665 篇**（`aaai2025` +198、`aaai2026` +466、`emnlp2026` +1），并纠正 **12 篇** AAAI 论文把别人基线/数据集误当自己仓库的情况（如 `hendrycks/test`、`teknium1/GPTeacher`、`OSU-NLP-Group/Mind2Web`）；另有 3 篇 `aaai2025` 因正文 `Code —` 优先于 API 摘要，`future` 从 `True` 变为 `False`。
- **保留仓库名末尾的 `-` / `_`**（`links.py`）：`_clean_name` 原来会把合法的末尾连字符/下划线删掉，导致 `gone` 误判。改为只去掉句末标点 `.,;:`，同时在 `fallback_repos` 里保留去掉末尾 `-`/`_` 的备选写法。全库影响 **6 个**原本判为 `gone` 的仓库，逐一实时探测后 **6/6 均为 `released`**（代码量 65 KB–516 KB）：`Sunny-Hack/Code-for-Mamba-CAD-AAAI-2025-`、`tommyEzreal/P-Check_`、`ahan-2000/Lost-in-Translation-`、`chennuriprateek/Quanta_Video_Restoration-QUIVER-`、`Akko000/RUDDER-Residual-Update-Directed-DEcoding-Regulation-`、`bkjod/FedQS_`。
- **排除 `<owner>/<owner>.github.io` 仓库**（`links.py`）：GitHub Pages 同名主页仓库不是代码仓库。只排除 `owner/owner.github.io` 形式（而非所有 `*.github.io`），移除 `acl2026` 的空网页仓库 `ARBORproject/arborproject.github.io`，并将 `neurips2024` 的 `embodied-agent-eval` 切换到真正的代码仓库 `embodied-agent-eval/embodied-agent-eval`（实时探测为 `released`，1.08 MB 代码），同时保留了 `cvpr2026` 的 `GrumpySloths/SGS_Intrinsic.github.io`（虽以 `.github.io` 结尾，但实际含 1.04 MB Python/CUDA 代码）。
- **`data_only` 优先于 `partial`**（`classify.py`）：原来只要有 1 字节代码就会判成 `partial`，不会检查数据量阈值，导致数据集/基准测试仓库带一个几百字节加载脚本就被计为未兑现。改为在代码量不足 `min_code_bytes` 时先判 `data_extensions >= min_data_bytes` 为 `DATA_ONLY`。按当前 `HEAD`（`5e53deb`）快照重算，全部 27 个已上线会议共 **21 篇**从 `partial` 改为 `data_only`（未兑现数从 1,124 / 6.33% 降至 1,103 / 6.21%）；其中 `aaai2025` 的 `teknium1/GPTeacher` 在重跑 `links` 后还会进一步切到论文自己的 `sqzhang-lazy/GuidelineLLM`。
- 本次按仓库惯例（见第 21、23 节）只改代码、测试和本文档，不手改 `data/links/` 与 `data/snapshots/`；提交推送后由 GitHub Actions 的 `daily.yml` 统一重生成链接、探测新增的约 677 个 AAAI 仓库并更新网站与 README。

## 25. 子模块检测与边界敏感性统计（2026-12-19）

继续处理第 23 节抽查里剩下的两类主要误判来源：

- **Git 子模块检测**（`probe.py`）：父仓库没有达到“已开源”代码量、但 `git ls-tree` 含 `160000 commit` 子模块条目且根目录有 `.gitmodules` 时，解析其中的 GitHub 仓库地址（最多 `max_branches` 个，排除自身，不递归）。若子模块达到 `min_code_bytes`，沿用父仓库的元数据并计入子模块代码量，保持快照结构和 `events.py` 完全兼容。对当前快照里 9 个含 `.gitmodules` 的未兑现仓库实时验证，**7/9 变为 `released`**：`jbayrooti/hot_gp`（1.69 MB）、`dvlab-research/GroupContrast`（4.84 MB）、`AI4Bharat/romansetu`（745 KB）、`Glasgow-AI4BioMed/RRG-BioNLP-ACL2024`（330 KB）、`lukovnikov/ClusterMark`（224 KB）、`acelych/hadaptivenet`（247 KB）、`YaoChengTang/3D-Visual-Illusion-Depth-Estimation`（419 KB）；`hxixixh/amo-release`（`partial`）和 `AhmedImtiazPrio/magnet-polarity`（`empty`）不变。
  - 注意：极少数仓库可能把第三方库挂作子模块；当前实现按“宁可漏判、不冤枉作者”原则处理，后续如需收紧可限制仅同账号或同名子模块。
- **边界敏感性统计**（`checklist.py`、`build.py`、`readme.py`）：新增公共辅助函数 `checklist.has_download_link`（复用 `_LINK_KINDS`，忽略 HTML 注释）和 `build.is_survey_list`（识别 `awesome`/`survey`/`paper-list`/`reading-list` 仓库或标题含 `survey` 的空仓库）。在 `build_venue` 输出 `boundary`（`external` / `survey` / 去重 `either`），并由 `readme.threshold_block` 在阈值敏感性表下方自动追加中英文说明。按当前 `HEAD`（`5e53deb`）快照重算（已含第 24 节 `data_only` 修复）：27 个已上线会议共 17,752 篇带仓库论文中未兑现 1,103 篇（6.2%），其中 README 含外部下载链接 **121 篇**、综述或论文列表 **30 篇**（去重 **149 篇**）；排除这两类后整体未兑现比例从 **6.2% 降至 5.4%**（954 篇）。同时因 `data_only` 优先于 `partial`，20 KB 阈值下的整体比例从 8.5% 降至 **7.6%**。

## 26. 抽查汇总接口与 Time-to-Release 生存分析（2026-12-19）

- **抽查复核汇总接口**（`audit.py`、`readme.py`、`cli.py`）：新增 `verify_stats` 和 `summary`，`cmd_audit_score` 自动读取同目录 `verify.csv` 并输出复核进度；新增 `readme.audit_block`（`<!-- audit:start -->` / `<!-- audit:end -->`），仅在 `verify.csv` 全部 40 条由作者人工核完后自动写入带 95% Wilson 置信区间的准确率、召回率与 `flagged` 真阳性率。`data/audit/verify.csv` 保持原样留待作者本人复核，不用 AI 代标充当 ground truth。
- **Time-to-Release 生存分析**（`release_time.py`、`cli.py`、`.github/workflows/release-time.yml`）：不用等一年积累 `events`，直接用 `git clone --bare --single-branch --filter=blob:none` 配合 `git log --first-parent --reverse --no-renames --name-only --diff-filter=A` 回溯首次出现代码文件的提交日期（`--no-renames` 避免触发 promisor 懒拉取，实测 `Tencent/TFace` 从超时降为 0.16 秒）。统计层实现纯函数 `kaplan_meier`（含 Greenwood 95% 置信区间）与 `conditional_release`（第 90 天仍未兑现仓库在后续 180/365 天的条件兑现率）。
- **实测烟雾测试**：在 5 个 2024–2025 会议中随机抽取 60 个已开源仓库，**49.5 秒完成 60/60（零出错，平均 0.82 秒/仓库）**，样本中首次代码提交相对开幕日中位数为 -71 天（`<=0d`: 50/60，`<=90d`: 55/60，`<=180d`: 57/60，`<=365d`: 59/60）。全量 27 届会议回溯由手动触发的 `.github/workflows/release-time.yml` 在 GitHub Actions 上执行并提交到 `data/release_times/`。

## 27. 全量 Time-to-Release 生存曲线与 SVG 图表（2026-12-20）

- **全量回溯结果**（`a17aad8`，`release-time.yml` Run #1）：共抓取 **17,072 个**已开源仓库，成功获取首次代码提交日期 **17,070 个（99.99%）**，仅 2 个出错。
- **Kaplan-Meier 累积兑现率**（合并右删失未兑现仓库后共 **18,262 个**：已兑现 17,103、未兑现 1,159）：
  - 开幕当天或之前：**83.0%**（95% 区间 82.4–83.5%，风险集 3,107）
  - 开幕后 30 天：**87.1%**（95% 区间 86.6–87.6%，风险集 2,351）
  - 开幕后 90 天：**90.1%**（95% 区间 89.6–90.5%，风险集 1,815）
  - 开幕后 180 天：**92.2%**（95% 区间 91.8–92.6%，风险集 1,255）
  - 开幕后 365 天：**93.5%**（95% 区间 93.2–93.9%，风险集 841）
- **条件兑现率（推翻了简单跨届比较的直觉）**：开幕后第 90 天仍未兑现的仓库中，到第 180 天有 **21.3%**（95% 区间 19.4–23.2%）补上了代码，到第 365 天有 **34.8%**（95% 区间 32.4–37.1%）补上了代码。
- **零依赖 SVG 曲线图与自动更新**（`release_time.render_svg`、`readme.release_time_block`）：纯标准库生成 720×300 的阶梯曲线 `docs/images/release-time.{en,zh}.svg`（含 95% Greenwood 置信带与第 90 天展示门槛虚线），并由 `python -m scs readme` 自动更新两个 README 的 `<!-- release-time:start -->` 区块；`daily.yml` 同步纳入这两张 SVG。`release-time.yml` 已设为每周日（UTC 05:23）自动增量补抓新开源仓库与新上线会议，曲线全程无需人工维护。

## 28. 抽查新样本前的分类与抽取收紧（2026-12-20）

在抽取 post-fix 新 holdout 样本之前，先把基线抽查（`data/audit/sample.csv` 19 条 `flagged` 假阳性）和 `release_times` 异常值里暴露的剩余误判来源一次性清理完毕，并对齐 `audit.py` 与分类规则口径：

- **扩展 `data_extensions` 与 `promise_phrases`**（`pipeline/config.toml`）：补入纯表格/矩阵/模型后缀 `.xlsx`、`.xls`、`.mat`、`.onnx`、`.gguf`、`.feather`、`.orc`、`.db`、`.sqlite`、`.sqlite3`（明确不收 `.mp4`/`.avi`/`.mov`/`.wav` 等项目主页演示音视频）；`promise_phrases` 新增 `'currently (?:organizing|cleaning|preparing|refactoring)'`，避免 README 同时写“正在整理代码”和外部数据集链接时被提前归入 `data_only`。
- **对齐 `DATA_ONLY` 口径**（`classify.py`、`build.py`、`checklist.py`、`readme.py`）：`checklist._LINK_KINDS` 补入 `storage.googleapis.com`（覆盖 GCS 公开数据集/模型链接如 `google-deepmind/librispeech-long`）；代码量不足阈值时，若 README 附有外部下载链接且**无**待发布承诺（`not promise and has_download_link`），或为空综述/论文列表仓库（`build.is_survey_list`），统一归入 `data_only`（不计入未兑现分子，`counts` 与 `undelivered_at` 复用同一个 `_effective_status` 保持一致）。`readme.threshold_block` 在 `survey == 0` 时自动精简文案，仅报告仍带承诺的外部下载边界数。
  - 按当前快照（相同 `links`）重算 27 届已上线会议：未兑现从 **1,151 / 18,415（6.25%）** 降至 **1,036 / 18,415（5.63%）**（减少 **115** 篇：无承诺外链 91、综述列表 28、新增数据后缀 13，含交叉重叠 3 与其余 2）；剩余边界降至 **26** 篇（均为既写即将开源又附外部下载链接）。
- **README 迁移链接探测**（`probe.py`）：新增纯函数 `parse_readme_redirects` 与 `_check_readme_redirects`（不递归，最多 `max_branches` 个），在默认分支、其他分支和 `.gitmodules` 子模块都没有代码时，跟随 README 中明确说明已迁移/合并过去的 GitHub 仓库。扫查当前未兑现快照共命中 **4** 个，4/4 均为真实迁移：`aaai2025` `YukhoY/TimeDP → microsoft/TimeCraft`、`icml2025` `qianlima-lab/PyOmniTS → Ladbaby/PyOmniTS`、`iclr2026` `SCUT-MMPR/Graph-CAD → EESJGong/Graph-CAD`、`cvpr2026` `anotherbricki/CA-TTS → alibaba/CA-TTS`。
- **修复链接抽取误判与后缀丢失**（`links.py`）：
  - `_iter_candidates` / `choose_from_fulltext` 在 `_complete()` 用超链接短名覆盖原文长名时，若被裁掉的后缀以 `-` 或 `_` 开头（如 `ma-kjh/CMA-OoDD` 被误指 404 超链接 `ma-kjh/CMA` 覆盖），同时把原文长名保留进 `all_repos` 供 `fallback_repos()` 兜底；粘连正文（如 `xichen-fy/Firapurple`）仍不保留。
  - 收紧 `_NOT_OWN`（增加 `sourced from`、`refers? to`、`(?:uses?|refers?\s+to)\s+(?:the\s+)?author['’]s`，不误伤 `"available from the first author’s GitHub"`）与 `_NOT_OWN_NEAR`（允许 `we directly utilize` 等副词间隔）。
  - 将 `_AVAILABLE` 里的 `|\(\s*$` 拆回 `_AVAILABLE_NO_PAREN` 供 `_SELF_REFERENCE[1]` 使用，另设两条窄正则：句首/标点后的短标签（`Code (` / `GitHub Repository (`）和区分大小写的资源栏短标签（`Project Page | Code (` / `Model Suite Datasets Code (` / `DPA Code and Model (`），清掉由 `release_times` 异常检查发现的一批第三方工具误挂（含 `iclr2024` SWE-bench → `rubik/radon`、`acl2025` `c2nes/javalang`、`icml2025` `TeaPearce/Censored_Quantile_Regression_NN`、`neurips2025` `diyiiyiii/StyTR-2`、`neurips2025` `Jiayi-Pan/TinyZero`、`icml2024` `xizeroplus/POLY-HOOT`、`neurips2024` `UCSB-NLP-Chang/SemanticSmooth`）。
- **基线 80 条 `flagged` 样本内存重算**（尚未执行实时迁移/备选仓库探测）：假阳性从 **19/80** 降至 **5/63**（消除 **14/19**），隐含真阳性率从 **61/80（76.3%）** 升至 **58/63（92.1%）**；剩余 5 条中 `n=116` `ma-kjh/CMA` 已进入 `all_repos` 备选（下次实时探测可切到 `CMA-OoDD`），其余 4 条为 `n=4` `afridoc-mt`、`n=37` `DeCoWA`、`n=57` `AceGPT-v2`、`n=198` `GPT-Talker`。
- 按第 24 节惯例，本次只改代码、配置、测试与文档（同步更新 `README.md`、`README.zh-CN.md`、`web/templates/about.{en,zh}.html`），不手改 `data/links/` 与 `data/snapshots/`，推送后由 GitHub Actions `daily.yml` 统一重跑生效。

## 29. Time-to-Release 方法学完善、分领域曲线、网站同步与 CSV 增强（2026-12-20）

在第 27 节 Kaplan-Meier 全量生存曲线与第 28 节 `DATA_ONLY` 口径对齐之后，补齐方法学披露、分领域可视化和网站/公开数据同步：

- **修复 merge commit 盲区**（`release_time.fetch_release_date`）：`git log --first-parent` 增加 `-m`，避免仓库先建空 README、再经 PR merge 提交首批代码时被 Git 默认跳过。
- **与 `build.py` 口径完全对齐**（`release_time._venue_observations`）：复用 `build._snapshot_for` 和 `build._effective_status`，使右删失未兑现数（1,036）与 `build_venue` 严格一致，并剔除了混在 NLP 领域中的综述论文列表仓库（NLP 的 90→365 天条件兑现率因此从粗算的 24.1% 校准为 **30.5%**，仍显著低于 ML 的 43.0%）。
- **显式披露 `commit date ≠ public date` 偏倚**：在 `README.md`、`README.zh-CN.md`、`about.{en,zh}.html` 与网站首页 KM 区块统一注明——`first_code` 取自 Git 提交时间而非仓库转为公开的时间，因此“开幕当天兑现率”是真实公开率的上界。
- **分领域 4 曲线 Kaplan-Meier SVG 与报表**（`release_time.TIERS`、`collect_by_tier`、`render_svg`、`readme.release_time_block`）：零依赖生成 720×336 的 `docs/images/release-time.{en,zh}.svg`（总体粗黑线 + 95% 置信带 + 四领域细线与顶部图例）。校准后的全量结果（`n=18,136`：已兑现 17,100，右删失未兑现 1,036）：
  - **全部**：开幕当天 **83.5%**（83.0–84.1%）、第 90 天 **90.7%**（90.2–91.1%）、第 365 天 **94.2%**（93.8–94.5%）；第 90 天未交里第 180 天 **22.9%**（20.9–25.0%）、第 365 天 **37.4%**（34.9–39.8%）。
  - **机器学习（NeurIPS/ICLR/ICML，n=8,606）**：开幕 87.9% / 第 90 天 93.6% / 第 365 天 96.4%；第 90 天未交→365 天 **43.0%**。
  - **计算机视觉（CVPR/ICCV/ECCV，n=4,061）**：开幕 78.2% / 第 90 天 87.6% / 第 365 天 92.3%；第 90 天未交→365 天 **38.0%**。
  - **自然语言处理（ACL/EMNLP，n=2,725）**：开幕 85.4% / 第 90 天 90.8% / 第 365 天 93.6%；第 90 天未交→365 天 **30.5%**。
  - **综合与多媒体（AAAI/IJCAI/ACM MM，n=2,744）**：开幕 75.8% / 第 90 天 85.9% / 第 365 天 90.6%；第 90 天未交→365 天 **33.3%**。
- **网站与 README 同步**（`render.py`、`render_index.py`、`cli.py`、`web/i18n.json`、`web/static/style.css`）：首页和各年份页在逐年对比表下方新增 `.release-time` 区块（嵌入分领域 KM SVG、4 领域汇总表与偏倚注记）；`about.{en,zh}.html` 移除写死的抽查数字，改由 `render.format_audit_note` 自动注入 `{{audit_note}}`（与 README 共用同一份 `audit.summary`）。
- **增强公开数据导出 `papers.csv`**（`render_extra.py`）：新增 `conference_date`、`future`、`first_code_date` 三列，便于外部研究者直接复现全部表格与 Kaplan-Meier 生存曲线（为后续 Zenodo DOI 快照做准备）。

## 30. 独立 Holdout / 盲标工具、Zenodo 发布打包与仓库维护（2026-12-20）

为“最后一公里”（人工盲标验证 + 数据集 DOI 引用 + 分发）补齐工程工具：

- **独立 holdout 抽样与盲标导出**（`audit.py`、`cli.py`）：
  - `audit-sample` 新增 `--exclude <csv>`（可重复），按 `(venue, paper_url)` 排除基线 `sample.csv`，确保 post-fix holdout 与基线严格不重叠。
  - 新增 `write_blind_csv` 与 `--blind-out` / `--blind-n`，导出只含 `BLIND_FIELDS`（彻底移除 `stratum`、`our_repo`、`our_status`、`our_sentence`）的盲标 CSV，方便作者亲自盲标一小批样本（如 30 条）。
  - `audit-score` 新增 `--compare <csv>`，在重叠已标样本上计算仓库判定一致率、未兑现判定一致率及 **Cohen's κ**；且仅在 `--file` 为 `sample.csv` 时附带基线 `verify.csv` 进度，避免混用。
- **Zenodo DOI 与轻量 Release 数据集打包**（`CITATION.cff`、`.zenodo.json`、`.github/workflows/release.yml`）：
  - `CITATION.cff` 补齐 `version: "2026.12"` 与 `date-released: "2026-12-20"`，新增 `.zenodo.json` 声明数据集元数据与相关链接。
  - 新增 `release.yml`：推送 `v*` 标签时自动生成最新 `papers.csv`，打包轻量研究归档 `still-coming-soon-<tag>-dataset.zip`（含 `papers.csv`、`data/links`、`data/snapshots`、`data/release_times`、`data/events`、`data/coverage.json`、`data/overrides.jsonl`、`data/audit`、双语 KM SVG、`CITATION.cff`、`.zenodo.json`、`LICENSE`，不含体积较大的 `data/papers` 与 `data/fulltext`），自动挂载到 GitHub Release，供研究者下载及 Zenodo 自动签发 DOI。
- **本地 `.git` 清理**：执行 `git gc --prune=now` 回收孤立的 `tmp_pack_RcXEMA` 与散对象。

## 31. 修复后独立 Holdout 抽查与作者人工盲标（2026-12-20）

线上 `daily.yml` 完成全库重算（`309dc30`：32,002 篇论文、18,397 篇有自有仓库、未兑现 **1,032 / 5.6%**）后，对新规则完成了与基线零重叠的独立 holdout 审计与作者本人盲标：

- **独立 Holdout（`data/audit/holdout_20261220.csv`）**：用新种子 `20261220` 排除基线 `sample.csv` 全部 200 篇后抽取 120 篇 `random` + 80 篇 `flagged`。由 LLM 在隐藏 `stratum`/`our_*` 下读取一手原文判定 `true_repo`，再实时浅克隆 141 个候选仓库（零出错）并盲评 `true_has_code`（随后修正了 8 条证据包摘要截断与 1 条未按子目录 `SK-VQA` 统计的标注，全部经完整原文与实时克隆复核确认）：
  - 链接抽取 Precision（`random`）：**64/65 = 98%**（95% 区间 92–100%）
  - 链接抽取 Recall（`random`）：**64/69 = 93%**（95% 区间 84–97%）
  - `flagged` 真阳性率（含找错仓库）：**72/80 = 90%**（95% 区间 81–95%），较基线 **61/80 = 76%** 提升 **14 个百分点**
  - `flagged` 真阳性率（仅同仓库）：**72/78 = 92%**（95% 区间 84–96%）
  - `random` 状态判断一致：**64/64 = 100%**
- **作者人工盲标（`data/audit/holdout_blind_20.csv`）**：作者通过完全隐藏程序和 LLM 判定的离线网页独立标注前 20 篇（原始记录原样保存）：
  - 仓库判定一致：**17/20 = 85.0%**
  - 未兑现判定一致：**19/20 = 95.0%**（**Cohen's κ = 0.875**）
  - 3 条分歧复核记录见 `data/audit/README.md`。
- **自动同步**：`cli._load_audit_summary`、`readme.audit_block` 和 `render.format_audit_note` 已升级为优先展示 `holdout_20261220.csv` + `holdout_blind_20.csv`，README 与网站 About 页共用同一份结构化数据。
