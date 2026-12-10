"""Playwright の操作テストの共通部品。

- リポジトリのルートを その場で静的サーバにして index.html を開く
- speechSynthesis.speak を記録用に差しかえる(実際には鳴らさない)
- マイクは Chromium の にせデバイスを使う
- Google Fonts などの外部への通信は止める(記録は端末内のみ、の確認もかねる)
- ページで起きた JS エラーは テストの最後に まとめて失敗にする
"""
import functools
import glob
import http.server
import os
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def find_chrome():
    """使う Chromium を さがす。PD_CHROME があれば それを使う。
    なければ /opt/pw-browsers の実行ファイル、それも無ければ playwright 同梱のもの(None)。"""
    env = os.environ.get("PD_CHROME")
    if env:
        return env
    for pat in ("/opt/pw-browsers/chromium-*/chrome-linux64/chrome",
                "/opt/pw-browsers/chromium-*/chrome-linux/chrome"):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return None


# 発話を数える計器。アプリのどのスクリプトより先に入れる
SPEECH_PROBE = """
window.__speakLog = [];
(function(){
  if(!window.speechSynthesis) { window.speechSynthesis = {}; }
  var s = window.speechSynthesis;
  s.speak = function(u){
    try { window.__speakLog.push(String(u && u.text || '')); } catch(e){}
    // 読み終わりの しらせを すこしあとで 返す(とおし読みのテスト用)
    var t = setTimeout(function(){ try{ if(u && u.onend) u.onend({}); }catch(e){} }, window.__speakMs || 30);
    (window.__speakTimers = window.__speakTimers || []).push(t);
  };
  s.cancel = function(){ (window.__speakTimers||[]).forEach(clearTimeout); window.__speakTimers = []; };
  s.getVoices = function(){ return []; };
})();
"""


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def base_url():
    handler = functools.partial(_QuietHandler, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=find_chrome(),
            args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                  "--autoplay-policy=no-user-gesture-required"],
        )
        yield b
        b.close()


class AppPage:
    """page に すこしだけ 便利な道具を足したもの。"""

    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url
        self.errors = []
        self.external = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.prompt_answer = None     # prompt() に こたえる文字(None なら そのまま OK)
        page.on("dialog", self._on_dialog)

    def _on_dialog(self, d):
        if d.type == "prompt" and self.prompt_answer is not None:
            d.accept(self.prompt_answer)
        else:
            d.accept()

    def open(self, path="index.html", clear=True):
        self.page.goto(f"{self.base_url}/{path}")
        if clear:
            self.page.evaluate("localStorage.clear()")
            self.page.goto(f"{self.base_url}/{path}")
        self.page.wait_for_load_state("load")

    def js(self, expr, arg=None):
        return self.page.evaluate(expr, arg) if arg is not None else self.page.evaluate(expr)

    def spoken(self):
        return self.js("window.__speakLog.slice()")

    def clear_spoken(self):
        self.js("window.__speakLog.length = 0")

    def visible(self, sel):
        return self.page.locator(sel).first.is_visible()

    def h_overflow(self):
        return self.js("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def _make_context(browser, base_url, **kw):
    ctx = browser.new_context(**kw)
    ctx.add_init_script(SPEECH_PROBE)
    return ctx


@pytest.fixture
def app(browser, base_url):
    ctx = _make_context(browser, base_url, viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    a = AppPage(page, base_url)

    def route(r):
        url = r.request.url
        if url.startswith(base_url) or url.startswith("data:") or url.startswith("blob:"):
            return r.continue_()
        a.external.append(url)
        return r.abort()
    page.route("**/*", route)
    yield a
    ctx.close()
    assert not a.errors, f"JSエラー: {a.errors}"


@pytest.fixture
def phone(browser, base_url):
    """390px 幅・タッチの端末(GIGA端末のタブレット縦/スマホ相当)"""
    ctx = _make_context(browser, base_url, viewport={"width": 390, "height": 844},
                        has_touch=True, is_mobile=True, device_scale_factor=2)
    page = ctx.new_page()
    a = AppPage(page, base_url)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base_url) else r.abort())
    yield a
    ctx.close()
    assert not a.errors, f"JSエラー: {a.errors}"
