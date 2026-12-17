# Contributing

[中文在下面](#参与贡献)

## A paper is listed by mistake

Every entry on the site that says the code is missing has a **"Wrong? Tell us"** link. It opens an issue with the paper already filled in. You can also [open one directly](https://github.com/Calvin1989/still-coming-soon/issues/new?template=wrong-entry.yml).

- **You just pushed your code:** no issue needed. The next daily check picks it up.
- **The code is on another branch:** usually no issue needed either. When the default branch has no code, other branches are checked too.
- **The code is in another repository, outside GitHub, or we picked someone else's repository:** please open an issue.

A correction goes into [`data/overrides.jsonl`](data/overrides.jsonl), one line per paper, so the daily re-check does not undo it. Each line says why, and links the issue it came from. The site marks corrected entries. The format is described at the top of [`pipeline/scs/overrides.py`](pipeline/scs/overrides.py); the tests fail on a malformed line.

## Changing the rules

The rules that find a paper's own repository and judge a repository are in `pipeline/scs/links.py`, `pipeline/scs/classify.py` and `pipeline/config.toml`. A rule change affects thousands of papers at once, so:

1. Add a test with the real sentence or file list from the paper that shows the problem.
2. Run the tests: `cd pipeline && pip install pytest ruff && ruff check . && ruff format --check . && pytest`.
3. Run `python -m scs links` (or `build`) for all conferences and look at **every** paper whose result changes. Say in the pull request how many changed and why they are right. Rules should miss a case rather than blame an author wrongly.
4. Record what changed and why in `DESIGN.md`.

## Other ways to help

- **Official accepted-paper counts.** `data/coverage.json` holds each conference's main-track accepted count and its source. A better source (an official fact sheet or proceedings preface) is welcome.
- **Manual audit.** `data/audit/sample.csv` is a sample of 200 papers for checking how often the program is wrong. See `data/audit/README.md` for how to label it.

## Running it yourself

See [Run it yourself](README.md#run-it-yourself). Python 3.11+ and `git`, no other dependencies.

---

## 参与贡献

## 论文被误判了

网站上每条“没有代码”的记录都有一个 **“这条有误？告诉我们”** 链接，点开就是一个已经填好论文的 issue。也可以[直接提](https://github.com/Calvin1989/still-coming-soon/issues/new?template=wrong-entry.yml)。

- **刚上传了代码**：不用提 issue，下一次每日检查会自动发现。
- **代码在其他分支**：一般也不用提。默认分支没有代码时，会检查其他分支。
- **代码在另一个仓库、不在 GitHub 上，或者我们找错了仓库**：请提 issue。

更正记在 [`data/overrides.jsonl`](data/overrides.jsonl) 里，一篇论文一行，每天重新检查也不会覆盖。每条写明原因，来自 issue 的附上 issue 编号，网站上会标出“已人工更正”。格式见 [`pipeline/scs/overrides.py`](pipeline/scs/overrides.py) 开头的说明；格式写错时测试会失败。

## 修改判定规则

找论文自己的仓库、判定仓库状态的规则在 `pipeline/scs/links.py`、`pipeline/scs/classify.py` 和 `pipeline/config.toml`。改一条规则会同时影响几千篇论文，所以：

1. 用那篇论文里的真实句子或文件列表写一个测试，说明问题在哪。
2. 跑测试：`cd pipeline && pip install pytest ruff && ruff check . && ruff format --check . && pytest`。
3. 对所有会议重新跑 `python -m scs links`（或 `build`），**逐条**看结果变了的论文，在 pull request 里写明变了多少篇、为什么是对的。规则宁可漏判，也不要冤枉作者。
4. 在 `DESIGN.md` 里记下改了什么、为什么改。

## 其他可以帮忙的地方

- **官方录用数**：`data/coverage.json` 记着各会议主会的录用论文数和来源。如果你找到更权威的来源（官方 fact sheet、论文集前言），欢迎替换。
- **人工抽查**：`data/audit/sample.csv` 是 200 篇论文的抽查样本，用来估计程序的出错率，标注方法见 `data/audit/README.md`。

## 自己运行

见 README 的[自己运行](README.zh-CN.md#自己运行)一节。需要 Python 3.11+ 和 `git`，没有其他依赖。
