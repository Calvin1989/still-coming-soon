"""重新生成 README 里的截图和分享卡片图。需要 playwright 和 Chrome（不是每日任务的一部分）。

    python -m scs render --out /tmp/site
    python scripts/screenshots.py /tmp/site

输出：docs/images/home.{en,zh}.png、docs/images/venue.{en,zh}.png、web/static/og.png
"""

from __future__ import annotations

import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
IMAGES = ROOT / "docs" / "images"
HOME_HEIGHT = 1180  # 截到首页第二个会议为止，和以前的截图一样
VENUE = "cvpr2026"  # README 里"怎样算没兑现"那张图用的会议


def serve(folder: Path) -> str:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    handler.log_message = lambda *a: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def main(site: Path) -> None:
    base = serve(site)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(
            viewport={"width": 1100, "height": HOME_HEIGHT}, device_scale_factor=2
        )
        for lang, prefix in (("en", ""), ("zh", "zh/")):
            page.goto(f"{base}{prefix}index.html")
            page.wait_for_load_state("networkidle")
            page.screenshot(path=IMAGES / f"home.{lang}.png")
            page.goto(f"{base}{prefix}{VENUE}.html")
            page.wait_for_load_state("networkidle")
            box = page.locator(".waffle").first.bounding_box()
            legend = page.locator(".legend").first.bounding_box()
            top, bottom = box["y"] - 24, legend["y"] + legend["height"] + 16
            page.screenshot(
                path=IMAGES / f"venue.{lang}.png",
                clip={"x": 0, "y": top, "width": 1100, "height": bottom - top},
                full_page=True,
            )
        # 分享卡片：1200×630，首页顶部的标题
        # 只留标题和导语，下面的表格截不全，隐藏掉
        card = browser.new_page(viewport={"width": 1000, "height": 525}, device_scale_factor=1.2)
        card.goto(f"{base}index.html")
        card.wait_for_load_state("networkidle")
        card.add_style_tag(
            content="main > :not(.hero) { display: none !important; } footer { display: none; }"
        )
        card.screenshot(path=ROOT / "web" / "static" / "og.png")
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
