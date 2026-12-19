# 人工抽查 / Manual audit

`sample.csv` 是 200 篇论文的抽查样本，用来估计程序的出错率。由 `python -m scs audit-sample` 抽出，固定随机种子，同样的数据总是抽出同样的样本。

- `random` 层 120 篇：从全部论文里随机抽，不管程序有没有找到仓库。用来估计链接抽取的准确率和召回率。
- `flagged` 层 80 篇：从程序判为未兑现（仓库为空、只有少量代码、仓库已失效）的论文里随机抽。用来估计 README 里的未兑现数字有多少是真的。

## 怎么标

打开每行 `paper` 列的论文（摘要、正文、脚注都看），填三列：

| 列 | 填什么 |
|---|---|
| `true_repo` | 论文给出的、作者自己的代码仓库，写成 `owner/name`。论文没给自己的仓库就填 `无`。链接到别人的代码、基线、数据集都不算。 |
| `true_has_code` | 打开这个仓库看有没有代码：`有` 或 `无`。数据集、综述的论文列表这类本来就不一定有代码的，填 `只有数据`；仓库里没有，但 README 指向了放代码、数据或模型的地方，填 `在别处`。如果现在有代码，但代码是在 `checked_at` 那天之后才提交的，填 `后补`。`true_repo` 是 `无` 时留空。 |
| `note` | 拿不准的情况写一句理由。 |

两层的论文已经打乱顺序。`checked_at` 后面的几列（`stratum`、`our_repo`、`our_status`、`our_sentence`）是程序的结果，标的时候先把它们隐藏起来，标完再对照，免得被程序的结果带偏。

## 这一版是怎么标的（2026-12-17）

第一遍由 Claude 逐篇完成，没有参考程序的结果：读每篇论文的摘要和正文里的全部链接，判断哪个是论文自己的仓库；再重新拉取仓库的文件列表和提交历史（也看了其他分支和 README），判断有没有代码。对正文里没找到仓库的论文，又直接打开其中 5 篇的 arXiv 页面复查，结论一致。

第二遍（2026-12-19）对 `verify.csv` 全部 40 条逐一重新核对一手证据（`data/papers` 摘要与备注、`data/fulltext` 正文/脚注/超链接、实时 GitHub 浅克隆文件列表与完整 README，以及 `ma-kjh/CMA-OoDD`、`walker-hyf/GPT-Talker`、`Trustworthy-AI-Group/TransferAttack`、`jbayrooti/mbrl-lib` 等跳转目标），在 `ok` 列填 `对` 或 `不对`、在 `why` 写明事实依据：

- 40 条中 39 条确认无误，**1 条更正**（`n=159` `gskgautam/TrinityX`：README 指向作者自己的 Hugging Face 模型与 `git-disl/h3fusion` 评测代码，已将 `sample.csv` 从 `无` 改为 `在别处`）；另有 `n=50`、`n=116` 补充了最新事实说明（`n=50` README 已提供 `pip install readmepp` 与 HF 模型，`n=116` 确认 `ma-kjh/CMA-OoDD` 实存且为官方实现）。
- 注：两遍复核均为 LLM 直接读取一手论文与实时仓库完成，欢迎作者本人抽检确认。

## 打分

```bash
cd pipeline
python -m scs audit-score
```

只算 `true_repo` 已经填了的行，标一部分也能先看结果。

---

`sample.csv` holds 200 papers drawn by `python -m scs audit-sample` with a fixed seed: 120 at random from all papers (`random`), and 80 from the papers we mark as not delivered (`flagged`). For each row, read the paper and fill in `true_repo` (the authors' own repository as `owner/name`, or `无` for none), `true_has_code` (`有` yes, `无` no, or `后补` if the code was added after `checked_at`), and `note`. Rows from both groups are shuffled; hide the columns after `checked_at` (the program's results) until you are done. Then run `python -m scs audit-score`.
