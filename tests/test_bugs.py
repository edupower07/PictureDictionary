"""不具合さがしで 見つけて なおしたものの 再発ふせぎと、全画面の 見まわり。

- 全カテゴリーの 絵が ぜんぶ 読みこめる(画像が出ない語が ない)
- 390px 幅で 主な画面が 横に はみ出さない / JS エラーが 出ない
- ビンゴの マスが からっぽでも 小さくならない(スマホでは 上下に ならぶ)
- ビンゴの マスに カード以外を ドロップしても エラーに ならない
- 練習クイズで おなじ ことばが つづけて 出ない
"""
import pytest


def test_every_card_image_exists(app):
    app.open()
    paths = app.js("""(() => {
        const s = new Set();
        Object.values(allData).forEach(g => Object.values(g).forEach(c => {
            s.add(imgSrc(c.icon));
            c.items.forEach(x => s.add(parseItem(x).img));
        }));
        UNIT_SETS.forEach(u => u.items.forEach(x => s.add(parseItem(x).img)));
        speechFixedSentences.forEach(f => s.add(imgSrc(f.img)));
        return [...s];
    })()""")
    assert len(paths) > 700
    missing = []
    for p in paths:
        r = app.page.request.get(f"{app.base_url}/{p}")
        if r.status != 200 or not r.headers.get("content-type", "").startswith("image/"):
            missing.append(p)
    assert missing == []


SCREENS = [
    ("top", ""),
    ("grade", "pg.click('.grade-btn.g6')"),
    ("study", "pg.click('.grade-btn.g6'); pg.locator('#category-list .cat-card').nth(5).click()"),
    ("quiz", "pg.click('.grade-btn.g5'); pg.click('#t-practice'); pg.locator('#category-list .cat-card').first.click(); pg.locator('#quiz-level-select .big-option-btn').nth(1).click()"),
    ("karuta", "pg.click('.grade-btn.g4'); pg.click('#t-game'); pg.click('#rand-btn'); pg.locator('#game-type-select .big-option-btn').nth(0).click()"),
    ("memory", "pg.click('.grade-btn.g4'); pg.click('#t-game'); pg.click('#rand-btn'); pg.locator('#game-type-select .big-option-btn').nth(1).click(); pg.locator('.player-btn').nth(2).click()"),
    ("spelling", "pg.click('.grade-btn.g3'); pg.click('#t-game'); pg.click('#rand-btn'); pg.locator('#game-type-select .big-option-btn').nth(2).click()"),
    ("bingo", "pg.click('.grade-btn.g3'); pg.click('#t-game'); pg.click('#rand-btn'); pg.locator('#game-type-select .big-option-btn').nth(3).click(); pg.locator('#bingo-size-select button').nth(2).click()"),
    ("bank", "pg.click('.bank-entry-btn')"),
    ("speech", "pg.click('.speech-entry-btn'); pg.click('.btn-add-sentence'); pg.locator('#speech-tpl-say .speech-tpl-btn').first.click()"),
    ("search", "pg.click('#search-entry-btn'); pg.fill('#search-input', 'e')"),
    ("sets", "pg.click('#sets-entry-btn')"),
    ("print", "pg.click('#print-entry-btn')"),
]


@pytest.mark.parametrize("name,steps", SCREENS, ids=[s[0] for s in SCREENS])
def test_phone_width_no_overflow(phone, name, steps):
    phone.open()
    exec(steps, {"pg": phone.page})
    phone.page.wait_for_timeout(300)
    assert phone.h_overflow() <= 0, name


def open_bingo(a, size_idx=2):
    a.page.click(".grade-btn.g5")
    a.page.click("#t-game")
    a.page.click("#rand-btn")
    a.page.locator("#game-type-select .big-option-btn").nth(3).click()
    a.page.locator("#bingo-size-select button").nth(size_idx).click()


def grid_vs_pane(a):
    return a.js("""(() => {
        const g = document.getElementById('bingo-grid').getBoundingClientRect();
        const p = document.getElementById('bingo-capture-area').getBoundingClientRect();
        return [g.width, g.height, Math.min(p.width, p.height)];
    })()""")


def test_bingo_grid_fills_pane_when_empty(app, phone):
    for a in (app, phone):
        a.open()
        open_bingo(a)
        w, h, pane = grid_vs_pane(a)
        assert abs(w - h) < 2
        assert w >= pane * 0.8, (w, pane)
    # スマホでは マスが 上、カードが 下
    g = phone.page.locator("#bingo-capture-area").bounding_box()
    c = phone.page.locator("#bingo-right-pane").bounding_box()
    assert c["y"] >= g["y"] + g["height"] - 1


def test_bingo_foreign_drop_is_ignored(app):
    app.open()
    open_bingo(app, 0)
    app.js("""(() => {
        const dt = new DataTransfer(); dt.setData('text', 'hello, not json');
        const cell = document.querySelector('#bingo-grid .bingo-cell');
        cell.dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true}));
    })()""")
    assert app.js("bingoSetupGrid.filter(Boolean).length") == 0


def test_quiz_no_back_to_back_repeats(app):
    app.open()
    app.page.click(".grade-btn.g5")
    app.page.click("#t-practice")
    app.page.locator("#category-list .cat-card", has_text="Job").click()   # 25語
    app.page.locator("#quiz-level-select .big-option-btn").first.click()
    seen = []
    for _ in range(10):
        seen.append(app.js("currentTarget.word"))
        app.js("nextQuizQuestion()")
    assert len(set(seen)) == 10
