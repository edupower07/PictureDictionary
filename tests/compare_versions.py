"""リファクタの前後一致を たしかめる道具(pytest では 実行されない)。

乱数(Math.random)を 固定した うえで、2つの版の index.html に 同じ操作
(学ぶ・練習クイズ・かるた・神経衰弱・スペリング・ビンゴ・単語バンク)をして、
各ステップの 画面(DOM)と 読み上げの記録が 一致するかを くらべる。

    python3 tests/compare_versions.py HEAD~1            # 1つ前の コミット と 作業中の index.html
    python3 tests/compare_versions.py v1 v2              # 2つの git リビジョン
"""
import os, subprocess, tempfile
from pathlib import Path
import sys, re, json, hashlib
sys.path.insert(0, str(Path(__file__).resolve().parent))
from conftest import find_chrome, SPEECH_PROBE
from playwright.sync_api import sync_playwright
import http.server, functools, threading
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def handle(self):
        try: super().handle()
        except Exception: pass
SEED = """(function(){ let a = 12345; Math.random = function(){ a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; })();"""
STEPS = r'''
def snap(tag):
    pg.wait_for_timeout(120)
    h = pg.evaluate("['grade-select-view','home-view','app-view','game-setup-view','spelling-view','bingo-view','karuta-result-view','bank-menu-view','flash-view','flash-result-view'].map(id => document.getElementById(id).outerHTML).join('|') + document.getElementById('overlay').innerText")
    h = re.sub(r'\d+\.\ds', 'T', h)
    h = re.sub(r'<td style="font-size:0.8rem; color:#888;">[^<]*</td>', '', h)
    h = re.sub(r'\s+', ' ', h)
    out.append((tag, hashlib.md5(h.encode()).hexdigest(), h[:0]))
    out.append((tag+':speak', json.dumps(pg.evaluate("window.__speakLog.splice(0)"))))
pg.click('.grade-btn.g5'); snap('home')
pg.locator('#category-list .cat-card').nth(3).click(); snap('study')
pg.locator('#card-area .word-card').nth(2).click(); snap('study tap')
pg.click('#back-btn'); pg.click('#t-practice'); pg.locator('#category-list .cat-card').nth(4).click(); snap('lvl')
pg.locator('#quiz-level-select .big-option-btn').nth(1).click(); pg.wait_for_timeout(700); snap('quiz q1')
for k in range(3):
    w = pg.evaluate('currentTarget.word')
    i = pg.evaluate("w => [...document.querySelectorAll('#card-area .quiz-card img')].findIndex(x => decodeURIComponent(x.src).endsWith('/' + w + '.jpg'))", w)
    pg.locator('#card-area .quiz-card').nth((i+1)%6).click(); pg.locator('#card-area .quiz-card').nth(i).click(); pg.wait_for_timeout(1400); snap('quiz '+str(k))
pg.click('#back-btn'); pg.click('#t-game'); pg.locator('#category-list .cat-card').nth(0).click(); snap('setup')
pg.locator('#game-type-select .big-option-btn').nth(0).click(); pg.wait_for_timeout(1200); snap('karuta')
for k in range(14):
    w = pg.evaluate('currentTarget.word'); i = pg.evaluate('w => targetItems.findIndex(t => t.word === w)', w)
    pg.click('#k-'+str(i)); pg.wait_for_timeout(700)
snap('karuta done')
pg.click('#back-btn'); pg.locator('#game-type-select .big-option-btn').nth(1).click(); pg.locator('.player-btn').nth(0).click(); snap('memory')
pg.locator('.memory-card').nth(0).click(); pg.locator('.memory-card').nth(1).click(); pg.wait_for_timeout(3400); snap('memory turn')
pg.click('#back-btn'); pg.click('#t-game'); pg.locator('#category-list .cat-card').nth(0).click()
pg.locator('#game-type-select .big-option-btn').nth(2).click(); snap('spell')
pg.locator('#spell-pool .spell-char').nth(0).click(); pg.locator('#spell-pool .spell-char').nth(1).click(); snap('spell 2')
pg.locator('#spell-slots .spell-slot').nth(0).click(); snap('spell back')
pg.click('.btn-hint-reveal'); pg.click('.btn-spell-reset'); snap('spell reset')
for ch in pg.evaluate('spellingWord').replace(' ','').lower(): pg.keyboard.press(ch)
pg.wait_for_timeout(2200); snap('spell next')
pg.click('#back-btn'); pg.click('#t-game'); pg.locator('#category-list .cat-card').nth(2).click()
pg.locator('#game-type-select .big-option-btn').nth(3).click(); pg.locator('#bingo-size-select button').nth(1).click(); snap('bingo')
for k in range(16):
    L=pg.locator('#bingo-pool .pool-card:not(.used)'); L.nth(min(k % 3, L.count()-1)).click(); pg.locator('#bingo-grid .bingo-cell').nth(15-k).click()
snap('bingo filled')
pg.locator('#bingo-grid .bingo-cell').nth(3).click(); snap('bingo removed')
pg.locator('#bingo-pool .pool-card:not(.used)').first.click(); pg.locator('#bingo-grid .bingo-cell').nth(3).click()
pg.click('#btn-bingo-start'); snap('bingo play')
for i in (0,5,10,15,3,6,9,12):
    c = pg.locator('#bingo-grid .bingo-cell').nth(i); c.click(); c.click()
snap('bingo lines')
pg.click('#btn-bingo-save'); snap('bingo replay')
pg.click('#top-btn'); pg.click('.bank-entry-btn'); pg.click('.bank-action-btn.check'); snap('bank')
'''
def run(dirname):
    h=functools.partial(Q, directory=dirname)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),h); threading.Thread(target=srv.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{srv.server_address[1]}'
    out=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=find_chrome())
        ctx=b.new_context(viewport={'width':1280,'height':800}); ctx.add_init_script(SPEECH_PROBE); ctx.add_init_script(SEED)
        pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        pg.goto(base+'/index.html'); pg.evaluate('localStorage.clear()'); pg.reload()
        exec(STEPS, {'pg':pg,'out':out,'re':re,'json':json,'hashlib':hashlib})
        out.append(('errors', json.dumps(errs)))
    srv.shutdown()
    return out
ROOT = Path(__file__).resolve().parent.parent


def checkout(rev):
    """rev の index.html と images を 一時フォルダに 用意する(None なら 作業中のもの)"""
    d = Path(tempfile.mkdtemp(prefix="pd_cmp_"))
    os.symlink(ROOT / "images", d / "images")
    if rev is None:
        (d / "index.html").write_bytes((ROOT / "index.html").read_bytes())
    else:
        html = subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:index.html"], check=True, capture_output=True).stdout
        (d / "index.html").write_bytes(html)
    return str(d)


if __name__ == "__main__":
    revs = sys.argv[1:] or ["HEAD"]
    old = checkout(revs[0])
    new = checkout(revs[1] if len(revs) > 1 else None)
    a = run(old); b = run(new)
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    print("steps", len(a), len(b), "diffs", len(diff))
    for x, y in diff[:10]:
        print("OLD", x[:2]); print("NEW", y[:2])
    sys.exit(1 if diff or len(a) != len(b) else 0)
