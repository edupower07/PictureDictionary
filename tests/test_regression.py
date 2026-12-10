"""今ある主要機能の回帰テスト(変更を入れる前に緑にしたもの)。

フラッシュカード / スペリング / ビンゴ / かるた / 神経衰弱 / 練習クイズ /
My Speech(つくる・ならべかえ・なおす・はっぴょう)を ひととおり操作する。
"""
import re


def go_grade(app, g="grade5"):
    app.page.click(f".grade-btn.g{g[-1]}")
    app.page.wait_for_selector("#category-list .cat-card")


def open_cat(app, label_en):
    app.page.locator("#category-list .cat-card", has_text=label_en).first.click()


# ---------- 学ぶ・単語バンク・フラッシュカード ----------

def test_study_and_bank_and_flashcards(app):
    app.open()
    go_grade(app)
    open_cat(app, "Feelings")
    cards = app.page.locator("#card-area .word-card")
    assert cards.count() == 14
    app.clear_spoken()
    cards.nth(0).click()
    assert app.spoken() == ["fine"]
    # ♥ で 3語 バンクへ
    for i in range(3):
        cards.nth(i).locator(".heart-btn").click()
    assert app.js("getBank().length") == 3
    # もどる → TOP → 単語バンク
    app.page.click("#top-btn")
    app.page.click(".bank-entry-btn")
    app.page.click(".bank-action-btn.check")
    assert app.page.locator("#card-area .word-card").count() == 3
    app.page.click("#back-btn")
    app.page.click(".bank-action-btn.flash")
    assert app.visible("#flash-view")
    assert app.page.inner_text("#flash-counter") == "1 / 3"
    app.clear_spoken()
    app.page.click("#flash-view .flash-speaker-btn >> nth=0")
    assert len(app.spoken()) == 1
    app.page.click(".btn-got-it")
    app.page.click(".btn-not-yet")
    app.page.click(".btn-got-it")
    assert app.visible("#flash-result-view")
    assert app.page.locator(".flash-res-row").count() == 3
    # まちがえた 1語だけ もういちど
    app.page.click("#flash-retry-area button")
    assert app.page.inner_text("#flash-counter") == "1 / 1"
    # せいり(けす)
    app.page.click("#top-btn")
    app.page.click(".bank-entry-btn")
    app.page.click(".bank-action-btn.organize")
    app.page.locator("#card-area .remove-btn").first.click()
    app.page.wait_for_timeout(400)
    assert app.js("getBank().length") == 2


# ---------- 練習クイズ ----------

def test_quiz(app):
    app.open()
    go_grade(app)
    app.page.click("#t-practice")
    open_cat(app, "Sport")
    app.page.locator("#quiz-level-select .big-option-btn").first.click()
    for _ in range(app.js("quizTotal")):
        app.page.wait_for_timeout(50)
        word = app.js("currentTarget.word")
        idx = app.js("""w => [...document.querySelectorAll('#card-area .quiz-card img')]
                         .findIndex(i => decodeURIComponent(i.src).endsWith('/' + w + '.jpg'))""", word)
        assert idx >= 0
        app.page.locator("#card-area .quiz-card").nth(idx).click()
        app.page.wait_for_timeout(1300)
    assert app.page.locator(".quiz-result-box").is_visible()
    assert app.page.inner_text(".quiz-result-score").startswith(str(app.js("quizTotal")))


# ---------- スペリング ----------

def test_spelling(app):
    app.open()
    go_grade(app)
    app.page.click("#t-game")
    open_cat(app, "Days")
    app.page.locator("#game-type-select .big-option-btn", has_text="Spelling").click()
    assert app.visible("#spelling-view")
    total = app.js("spellingTotal")
    assert app.page.inner_text("#spell-counter") == f"1 / {total}"
    # 1問目: キーボードで正しく入れる
    word = app.js("spellingWord").replace(" ", "").lower()
    for ch in word:
        app.page.keyboard.press(ch)
    app.page.wait_for_timeout(2100)
    assert app.page.inner_text("#spell-counter") == f"2 / {total}"
    # 2問目: まちがえて 🔄 で やりなおし
    n = app.js("filledSlots.length")
    app.page.locator("#spell-pool .spell-char").first.click()
    assert app.js("filledSlots.filter(Boolean).length") == 1
    app.page.click(".btn-spell-reset")
    assert app.js("filledSlots.filter(Boolean).length") == 0
    assert n > 0


# ---------- ビンゴ ----------

def test_bingo(app):
    app.open()
    go_grade(app)
    app.page.click("#t-game")
    open_cat(app, "Sport")
    app.page.locator("#game-type-select .big-option-btn", has_text="BINGO").click()
    app.page.click("#bingo-size-select button >> text=3 × 3")
    assert app.visible("#bingo-view")
    start = app.page.locator("#btn-bingo-start")
    assert start.is_disabled()
    for i in range(9):
        app.page.locator("#bingo-pool .pool-card:not(.used)").first.click()
        app.page.locator("#bingo-grid .bingo-cell").nth(i).click()
    assert start.is_enabled()
    start.click()
    assert app.page.inner_text("#bingo-title") == "BINGO Game!"
    # 1行目に ○(ダブルタップ)
    for i in range(3):
        cell = app.page.locator("#bingo-grid .bingo-cell").nth(i)
        cell.click()
        cell.click()
    assert app.js("completedLines") == 1
    assert app.page.inner_text("#overlay-msg") == "BINGO!"


# ---------- かるた ----------

def test_karuta(app):
    app.open()
    go_grade(app)
    app.page.click("#t-game")
    open_cat(app, "Animal")
    app.page.locator("#game-type-select .big-option-btn", has_text="Karuta").click()
    n = app.js("targetItems.length")
    assert app.page.locator("#card-area .game-card").count() == n
    app.page.wait_for_function("currentTarget && window.__speakLog.length >= 2")
    for _ in range(n):
        word = app.js("currentTarget.word")
        idx = app.js("w => targetItems.findIndex(t => t.word === w)", word)
        app.page.click(f"#k-{idx}")
        app.page.wait_for_timeout(700)
    assert app.visible("#karuta-result-view")
    assert re.match(r"^\d+\.\ds$", app.page.inner_text("#res-time-val"))
    assert app.page.locator("#ranking-body tr").count() == 1


# ---------- 神経衰弱 ----------

def test_memory(app):
    app.open()
    go_grade(app)
    app.page.click("#t-game")
    open_cat(app, "Animal")
    app.page.locator("#game-type-select .big-option-btn", has_text="Memory").click()
    app.page.locator(".player-btn").first.click()
    cards = app.page.locator(".memory-card")
    assert cards.count() == 14
    words = app.js("[...document.querySelectorAll('.memory-card')].map(c=>c.dataset.word)")
    a = words.index(words[0], 1)
    cards.nth(0).click()
    cards.nth(a).click()
    app.page.wait_for_timeout(2400)
    assert app.js("memoryScores[0]") == 1


# ---------- My Speech ----------

def make_like_sentence(app, word_idx=0):
    app.page.click(".btn-add-sentence")
    app.page.locator("#speech-tpl-say .speech-tpl-btn").first.click()   # I like ___.
    app.page.locator("#speech-word-grid .speech-word-card").nth(word_idx).click()
    text = app.page.inner_text("#speech-preview-text")
    app.page.click("#btn-speech-save")
    return text


def test_speech_build_reorder_edit_present(app):
    app.open()
    app.page.click(".speech-entry-btn")
    assert app.page.locator("#btn-present").is_disabled()
    t1 = make_like_sentence(app, 0)
    assert t1.startswith("I like ") and t1.endswith(".")
    # あいさつ文
    app.page.click(".btn-add-sentence")
    app.page.locator("#speech-tpl-fixed .speech-tpl-btn", has_text="Hello, everyone.").click()
    t3 = make_like_sentence(app, 1)
    rows = app.page.locator("#speech-list .speech-row")
    assert rows.count() == 3
    texts = lambda: [r.strip() for r in app.page.locator("#speech-list .speech-row-text").all_inner_texts()]
    assert texts() == [t1, "Hello, everyone.", t3]
    # ▲ で あいさつを いちばん上へ
    rows.nth(1).locator(".speech-mini-btn.up").click()
    assert texts() == ["Hello, everyone.", t1, t3]
    # ドラッグで 3ばんめを 2ばんめへ
    handle = rows.nth(2).locator(".speech-drag-handle")
    box = handle.bounding_box()
    target = rows.nth(1).bounding_box()
    app.page.mouse.move(box["x"] + 5, box["y"] + 5)
    app.page.mouse.down()
    app.page.mouse.move(box["x"] + 5, target["y"] + 5, steps=8)
    app.page.mouse.up()
    assert texts() == ["Hello, everyone.", t3, t1]
    # ✏ で なおす: そえことばを つける
    rows.nth(2).locator(".speech-mini-btn.edit").click()
    assert app.visible("#speech-step2")
    app.page.locator("#speech-tail-row .speech-tail-chip").first.click()
    app.page.click("#btn-speech-save")
    assert texts()[2] == t1[:-1] + " very much."
    assert rows.count() == 3
    # はっぴょう: 自動では読まない
    app.clear_spoken()
    app.page.click("#btn-present")
    assert app.visible("#speech-present-view")
    assert app.page.inner_text("#present-counter") == "1 / 3"
    assert app.page.inner_text("#present-text") == "Hello, everyone."
    app.page.click("#present-next")
    assert app.page.inner_text("#present-counter") == "2 / 3"
    assert app.spoken() == []
    app.page.click(".present-speak")
    assert app.spoken() == [t3]
    # とおしで きく(押したときだけ)。いまの文から さいごまで
    app.clear_spoken()
    app.page.click("#present-auto")
    app.page.wait_for_function("window.__speakLog.length >= 2 && !presentAutoRate", timeout=10000)
    assert app.spoken() == [t3, t1[:-1] + " very much."]
    # けす
    app.page.click("#speech-present-view .nav-btn")
    app.page.locator("#speech-list .speech-row").nth(0).locator(".speech-mini-btn.del").click()
    assert rows.count() == 2


def test_speech_recording(app):
    app.open()
    app.page.click(".speech-entry-btn")
    make_like_sentence(app, 0)
    rec = app.page.locator("#speech-list .speech-row .speech-mini-btn.rec").first
    rec.click()
    app.page.wait_for_function("isSpeechRecording()")
    app.page.wait_for_timeout(400)
    rec.click()
    app.page.wait_for_function("getSpeech()[0].rec === 1")
    assert app.page.locator("#speech-list .speech-mini-btn.mine").count() == 1
