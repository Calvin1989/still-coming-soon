"""arXiv 的 OAI-PMH 接口：按学科和日期批量拉论文元数据（包括备注 comments）。

2026 年 12 月起，arXiv 的检索接口（export.arxiv.org/api/query）对自动访问一律返回 403。
OAI-PMH 是 arXiv 推荐的批量获取方式，但不能按关键词搜索，只能拉"某段时间内更新过的全部记录"。
所以做法是：按日期拉计算机类（cs）的更新记录，在本地用会议规则筛选。

为什么不会漏：作者在备注里写上 "Accepted to …" 时，记录的更新日期会变。
所以只要从录用通知前后开始拉，录用论文就都在里面（见 scs.cli 的 harvest_window）。

返回的条目和 scs.sources.arxiv.parse_atom 的格式一样，可以直接交给 to_papers 筛选。
"""

from __future__ import annotations

import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from email.utils import parsedate_to_datetime

URL = "https://oaipmh.arxiv.org/oai"
SET = "cs"
DELAY_SECONDS = 3
MAX_RETRIES = 6
_NS = {"o": "http://www.openarchives.org/OAI/2.0/", "r": "http://arxiv.org/OAI/arXivRaw/"}


def parse_page(xml_text: str) -> tuple[list[dict[str, str]], str]:
    """解析一页 ListRecords，返回 (条目列表, 下一页的 resumptionToken；没有下一页时为空)。"""
    root = ET.fromstring(xml_text)
    error = root.find("o:error", _NS)
    if error is not None:
        if error.get("code") == "noRecordsMatch":  # 这段时间没有更新，正常情况
            return [], ""
        raise RuntimeError(f"OAI-PMH 出错：{error.get('code')} {error.text or ''}".strip())
    entries = []
    for record in root.iterfind(".//o:record", _NS):
        header = record.find("o:header", _NS)
        if header is not None and header.get("status") == "deleted":
            continue
        raw = record.find(".//r:arXivRaw", _NS)
        if raw is None:
            continue

        def text(tag: str, node: ET.Element = raw) -> str:
            return " ".join(node.findtext(f"r:{tag}", default="", namespaces=_NS).split())

        first = raw.find("r:version", _NS)  # 第一个版本的提交日期
        published = ""
        if first is not None:
            stamp = first.findtext("r:date", default="", namespaces=_NS)
            try:
                published = parsedate_to_datetime(stamp).date().isoformat()
            except (TypeError, ValueError):
                published = ""
        entries.append(
            {
                "id": text("id"),
                "title": text("title"),
                "published": published,
                "summary": text("abstract"),
                "comment": text("comments"),
            }
        )
    token = root.findtext(".//o:resumptionToken", default="", namespaces=_NS).strip()
    return entries, token


def _get(url: str, sleep: Callable[[float], None] = time.sleep) -> str:
    """请求一页。arXiv 忙时返回 503 并在 Retry-After 里说等多久，照做后重试。"""
    request = urllib.request.Request(url, headers={"User-Agent": "still-coming-soon (OAI-PMH)"})
    for attempt in range(MAX_RETRIES):
        try:
            with urllib.request.urlopen(request, timeout=120) as resp:
                return resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code != 503 or attempt == MAX_RETRIES - 1:
                raise
            wait = e.headers.get("Retry-After", "")
            sleep(int(wait) if wait.isdigit() else 30)
        except (urllib.error.URLError, TimeoutError):
            if attempt == MAX_RETRIES - 1:
                raise
            sleep(30 * (attempt + 1))
    raise RuntimeError("unreachable")


def harvest(
    start: str,
    until: str,
    keep: Callable[[dict[str, str]], bool] = lambda e: True,
    fetch: Callable[[str], str] = _get,
    sleep: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] = print,
) -> Iterator[dict[str, str]]:
    """拉 [start, until]（含两端，YYYY-MM-DD）之间更新过的 cs 记录，只产出 keep 为真的条目。"""
    params = {"verb": "ListRecords", "metadataPrefix": "arXivRaw", "set": SET}
    params |= {"from": start, "until": until}
    url = f"{URL}?{urllib.parse.urlencode(params)}"
    pages = seen = 0
    while url:
        entries, token = parse_page(fetch(url))
        pages += 1
        seen += len(entries)
        if pages % 20 == 0:
            log(f"harvest: 已读 {pages} 页、{seen} 条记录")
        yield from (e for e in entries if keep(e))
        if not token:
            break
        sleep(DELAY_SECONDS)
        resume = {"verb": "ListRecords", "resumptionToken": token}
        url = f"{URL}?{urllib.parse.urlencode(resume)}"
    log(f"harvest: 共读 {pages} 页、{seen} 条记录")
