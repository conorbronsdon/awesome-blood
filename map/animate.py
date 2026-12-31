#!/usr/bin/env python3
"""Make opening.webp, the moving whale in the README: the opening of the live map, frame by frame.

Needs Chrome, Playwright and Pillow. Run it by hand when the map looks different: python3 animate.py
"""
import functools
import http.server
import io
import pathlib
import threading

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
SIZE = {"width": 960, "height": 540}
RATE = 15
REST = 6000  # The full whale stays this long, in milliseconds.
CLOCK = """
const waiting = [];
window.requestAnimationFrame = call => waiting.push(call);
window.tick = now => { for (const call of waiting.splice(0)) call(now); };
"""
# Numbers go out of date, so the picture has none.
LOOK = """
#top, #star, #tools, #foot, .region small, .tag:not(.ours) span { display: none !important; }
.region { font-size: 17px; }
.tag { font-size: 14px; }
.region, #lines line, .tag { transition: none !important; }
#open { position: fixed; right: 22px; bottom: 20px; padding: 10px 16px; border-radius: 9px; background: #9b0a1d; color: #fff; font-weight: 650; font-size: 17px; }
"""


def frames():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=HERE.parent))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as tools:
        chrome = tools.chromium.launch(channel="chrome", args=["--enable-gpu"])
        page = chrome.new_page(viewport=SIZE)
        page.route("https://api.github.com/**", lambda route: route.abort())
        page.add_init_script(CLOCK)
        page.goto(f"http://127.0.0.1:{server.server_port}/map/")
        page.wait_for_selector("body.filling")
        page.add_style_tag(content=LOOK)
        page.evaluate("document.body.insertAdjacentHTML('beforeend', '<div id=open>Explore the live map</div>')")
        now = 1000
        while page.evaluate("document.body.classList.contains('filling')"):
            now += 1000 / RATE
            page.evaluate("now => tick(now)", now)
            yield Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        chrome.close()
    server.shutdown()


def main():
    shots = list(frames())
    full, empty = shots[-1], shots[0]
    # It opens on the full whale, so that a viewer that doesn't play it still has a picture. Then that fades out.
    fade = [Image.blend(full, empty, step / 5) for step in range(1, 5)]
    film = [full, *fade, *shots[:-1]]
    film[0].save(HERE / "opening.webp", save_all=True, append_images=film[1:], duration=[REST] + [round(1000 / RATE)] * (len(film) - 1),
                 loop=0, quality=62, method=6, minimize_size=False)
    print(len(film), "frames,", (HERE / "opening.webp").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
