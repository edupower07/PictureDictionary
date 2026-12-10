"""My Speech の 改良: はっぴょうの 見やすさ(絵を ならべる・大きく・キー/スワイプ)、
聞きくらべ(おてほん→じぶん・まえの声)、文の コピー、けしたあとの もとにもどす、ろくおんの とめわすれ。"""

SEED = """
localStorage.setItem('mySpeech', JSON.stringify([
 {id:'a1',tplId:'fixed',text:'Hello, everyone.',words:[{word:'Hello, everyone.',img:'images/Hello.jpg'}],word:'Hello, everyone.',img:'images/Hello.jpg'},
 {id:'a2',tplId:'like',text:'I like soccer and basketball very much.',words:[{word:'soccer',img:'images/soccer.jpg'},{word:'basketball',img:'images/basketball.jpg'}],tail:'very much',word:'soccer',img:'images/soccer.jpg'},
 {id:'a3',tplId:'be',text:'I want to be a soccer player.',words:[{word:'soccer player',img:'images/soccer player.jpg'}],tail:null,word:'soccer player',img:'images/soccer player.jpg'}
]));
"""


def open_menu(app):
    app.open()
    app.js(SEED)
    app.page.reload()
    app.page.click(".speech-entry-btn")
    assert app.page.locator("#speech-list .speech-row").count() == 3


def texts(app):
    return [t.strip() for t in app.page.locator("#speech-list .speech-row-text").all_inner_texts()]


def record(app, row_btn):
    row_btn.click()
    app.page.wait_for_function("isSpeechRecording()")
    app.page.wait_for_timeout(300)
    app.page.locator("#speech-list .speech-mini-btn.rec.recording, #present-rec.recording").first.click()
    app.page.wait_for_function("!isSpeechRecording()")
    app.page.wait_for_timeout(300)


def test_present_shows_all_word_pictures_and_keys(app):
    open_menu(app)
    app.page.click("#btn-present")
    assert app.page.locator("#present-imgs img").count() == 1
    app.page.keyboard.press("ArrowRight")
    assert app.page.inner_text("#present-counter") == "2 / 3"
    assert app.page.locator("#present-imgs img").count() == 2
    app.page.keyboard.press("PageDown")
    assert app.page.inner_text("#present-counter") == "3 / 3"
    app.page.keyboard.press("ArrowRight")                 # さいごから さきへは いかない
    assert app.page.inner_text("#present-counter") == "3 / 3"
    app.page.keyboard.press("ArrowLeft")
    assert app.page.inner_text("#present-counter") == "2 / 3"
    # タッチの スワイプ
    app.js("""() => {
        const st = document.querySelector('#speech-present-view .present-stage');
        const ev = (t, x) => st.dispatchEvent(new PointerEvent(t, {pointerType:'touch', clientX:x, clientY:300, bubbles:true}));
        ev('pointerdown', 400); ev('pointerup', 250);
    }""")
    assert app.page.inner_text("#present-counter") == "3 / 3"
    assert app.spoken() == []      # めくっても 勝手には 読まない
    # もどる は TOP ではなく いちらんへ
    app.page.click("#back-btn")
    assert app.visible("#speech-menu-view")


def test_present_big_mode(app):
    open_menu(app)
    app.page.click("#btn-present")
    small = app.js("parseFloat(getComputedStyle(document.getElementById('present-text')).fontSize)")
    app.page.click("#present-big-btn")
    assert app.js("document.getElementById('speech-present-view').classList.contains('big')")
    big = app.js("parseFloat(getComputedStyle(document.getElementById('present-text')).fontSize)")
    assert big > small * 1.5
    # 画面いっぱい(ヘッダーより 上に かさなる)
    box = app.page.locator("#speech-present-view").bounding_box()
    assert box["y"] <= 0 and box["height"] >= 790
    assert not app.visible(".present-auto-row")
    app.page.keyboard.press("ArrowRight")
    assert app.page.inner_text("#present-counter") == "2 / 3"
    app.page.keyboard.press("Escape")
    assert not app.js("document.getElementById('speech-present-view').classList.contains('big')")


def test_duplicate_and_undo_delete(app):
    open_menu(app)
    rows = app.page.locator("#speech-list .speech-row")
    rows.nth(1).locator(".speech-mini-btn.dup").click()
    assert texts(app) == ["Hello, everyone.", "I like soccer and basketball very much.",
                          "I like soccer and basketball very much.", "I want to be a soccer player."]
    ids = app.js("getSpeech().map(s=>s.id)")
    assert len(set(ids)) == 4
    assert app.visible("#speech-dup-hint")
    # コピーを ✏ で なおす
    rows.nth(2).locator(".speech-mini-btn.edit").click()
    app.page.locator("#speech-chosen-row button").first.click()     # soccer を はずす
    app.page.click("#btn-speech-save")
    assert texts(app)[2] == "I like basketball very much."
    assert not app.visible("#speech-dup-hint")
    # けす → もとにもどす
    rows.nth(0).locator(".speech-mini-btn.del").click()
    assert texts(app)[0] == "I like soccer and basketball very much."
    assert app.visible("#speech-undo")
    app.page.click("#speech-undo button")
    assert texts(app)[0] == "Hello, everyone."
    assert not app.visible("#speech-undo")


def test_undo_keeps_recording_until_flushed(app):
    open_menu(app)
    record(app, app.page.locator("#speech-list .speech-row").nth(0).locator(".speech-mini-btn.rec"))
    assert app.js("getSpeech()[0].rec") == 1
    app.page.locator("#speech-list .speech-row").nth(0).locator(".speech-mini-btn.del").click()
    assert app.page.evaluate("loadSpeechRec('a1').then(b => !!b)")
    app.page.click("#speech-undo button")
    assert app.page.locator("#speech-list .speech-row").nth(0).locator(".speech-mini-btn.mine").count() == 1
    # もういちど けして、もどさずに おわれば ろくおんも きえる
    app.page.locator("#speech-list .speech-row").nth(0).locator(".speech-mini-btn.del").click()
    app.js("flushSpeechUndo()")
    app.page.wait_for_timeout(200)
    assert not app.page.evaluate("loadSpeechRec('a1').then(b => !!b)")


def test_compare_and_previous_take(app):
    open_menu(app)
    row = lambda: app.page.locator("#speech-list .speech-row").nth(2)
    record(app, row().locator(".speech-mini-btn.rec"))
    assert row().locator(".speech-mini-btn.cmp").count() == 1
    app.clear_spoken()
    row().locator(".speech-mini-btn.cmp").click()
    assert app.spoken() == ["I want to be a soccer player."]
    app.page.wait_for_function("speechAudio !== null", timeout=5000)
    # とりなおすと まえの声が のこる
    record(app, row().locator(".speech-mini-btn.rec"))
    assert app.js("getSpeech()[2].recPrev") == 1
    app.page.click("#btn-present")
    app.page.keyboard.press("ArrowRight")
    app.page.keyboard.press("ArrowRight")
    assert app.visible("#present-compare")
    assert app.visible("#present-prevrec")
    assert not app.page.locator("#speech-present-view .present-rec-row button").nth(1).is_hidden()
    app.page.click("#present-prevrec")
    # 🚫 で けすと まえの声も きえる
    app.page.click("#back-btn")
    row().locator(".speech-mini-btn.minedel").click()
    app.page.wait_for_timeout(200)
    assert not app.page.evaluate("loadSpeechRec('a3#prev').then(b => !!b)")


def test_leaving_stops_recording(app):
    open_menu(app)
    app.page.locator("#speech-list .speech-row").nth(0).locator(".speech-mini-btn.rec").click()
    app.page.wait_for_function("isSpeechRecording()")
    app.page.click("#top-btn")
    app.page.wait_for_function("!isSpeechRecording()")
    app.page.wait_for_function("getSpeech()[0].rec === 1")


def test_speech_phone_layout(phone):
    phone.open()
    phone.js(SEED)
    phone.page.reload()
    phone.page.click(".speech-entry-btn")
    assert phone.h_overflow() <= 0
    phone.page.click("#btn-present")
    phone.page.click("#present-next")
    assert phone.h_overflow() <= 0
    phone.page.click("#present-big-btn")
    assert phone.h_overflow() <= 0
