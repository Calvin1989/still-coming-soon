from datetime import date

import pytest

from scs import readme
from scs.render_index import Upcoming


def site(venue, name, date_, rows):
    return {
        "venue": venue,
        "name": name,
        "conference_date": date_,
        "papers": len(rows) * 2,
        "counts": {
            s: sum(r["status"] == s for r in rows)
            for s in ("released", "partial", "data_only", "empty", "gone", "unknown")
        },
        "rows": rows,
        "no_repo": [{"paper_id": "x", "title": "t", "kind": "no_link", "promised_days": 1}],
    }


def row(status, days=100, future=False):
    return {
        "paper_id": "p",
        "title": "t",
        "repo": "a/b",
        "status": status,
        "promised_days": days,
        "future": future,
    }


SITES = [
    site(
        "iclr2025",
        "ICLR 2025",
        "2025-04-24",
        [row("released")] * 18 + [row("empty", 400, future=True), row("gone", 400)],
    ),
    site("cvpr2025", "CVPR 2025", "2025-06-11", [row("released")] * 9 + [row("partial")]),
]


def test_numbers_match_the_rows():
    f = readme.facts(SITES, readme.SERIES_ORDER)
    assert (f["with_repo"], f["bad"], f["bad_old"], f["bad_future"]) == (30, 3, 2, 1)
    assert f["by_year"] == {"2025": [3, 30]}


def test_block_has_rates_upcoming_dates_and_details():
    up = [Upcoming("iclr2026", "ICLR 2026", "2026", "2026-07-25")]
    zh = readme.block(SITES, up, readme.SERIES_ORDER, date(2026, 12, 17), "zh")
    assert "| ICLR | 10.0% |" in zh and "| CVPR | 10.0% |" in zh
    assert "**10.0%**" in zh  # 合计
    assert "7 月 25 日上线" not in zh  # 2026 年还没有任何数据，不列这一年
    assert "| ICLR 2025 | 40 | 20 | 1 | 0 | 1 | 2 (10.0%) |" in zh
    assert zh.startswith(readme.START) and zh.endswith(readme.END)


def test_replace_block_only_touches_the_marked_part():
    text = f"head\n{readme.START}\nold\n{readme.END}\ntail\n"
    assert readme.replace_block(text, f"{readme.START}\nnew\n{readme.END}") == (
        f"head\n{readme.START}\nnew\n{readme.END}\ntail\n"
    )


def test_missing_markers_are_an_error():
    with pytest.raises(ValueError):
        readme.replace_block("no markers here", "x")
