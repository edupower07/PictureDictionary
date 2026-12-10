"""📚 単元セット: Englishapp の各アプリの語彙から作った 学年×単元の セットと、先生の じぶんの セット。"""
import json
import re
from pathlib import Path

ENGLISHAPP = Path("/home/user/Englishapp")


def open_sets(app):
    app.open()
    app.page.click("#sets-entry-btn")
    assert app.visible("#sets-view")


def test_unit_sets_data(app):
    app.open()
    sets = app.js("UNIT_SETS.map(s => ({id:s.id, grade:s.grade, name:s.name, items:s.items}))")
    ids = [s["id"] for s in sets]
    # 3年 u1〜u9(4・5 は 1つ)、4年 u2〜u9、5年 u1〜u8、6年 u1〜u8
    assert len(ids) == 32 and len(set(ids)) == 32
    for g, n in (("grade3", 8), ("grade4", 8), ("grade5", 8), ("grade6", 8)):
        assert sum(1 for s in sets if s["grade"] == g) == n
    # すべての ことばに 絵が あり、セットの中で だぶらない
    missing = app.js("""UNIT_SETS.flatMap(s => s.items.filter(x => !getSearchIndex().some(e => e.s === x)).map(x => s.id + ':' + x))""")
    assert missing == []
    for s in sets:
        words = [x.split("=")[0] for x in s["items"]]
        assert len(words) == len(set(words)), s["id"]
        assert len(words) >= 7, s["id"]
    # 単元名は ポータル(Englishapp/index.html の APPS)と そろっている
    if ENGLISHAPP.exists():
        src = (ENGLISHAPP / "index.html").read_text(encoding="utf-8")
        units = dict()
        for m in re.finditer(r'grade:"(g\d)", unit:"([^"]+)".*?file:"apps/(g\d_u\d+)', src):
            units.setdefault(m.group(3), m.group(2))
        for s in sets:
            assert units.get(s["id"]) == s["name"], s["id"]


def test_use_unit_set_for_study_and_game(app):
    open_sets(app)
    app.page.locator("#sets-tabs .pv-chip", has_text="5年").click()
    app.page.locator("#sets-list .set-card", has_text="将来の夢").click()
    app.page.locator("#sets-detail .set-btn", has_text="学ぶ・あそぶ").click()
    assert app.visible("#home-view")
    assert "将来の夢" in app.page.inner_text("#grade-title")
    cards = app.page.locator("#category-list .cat-card")
    assert cards.count() == 1
    n = app.js("UNIT_SETS.find(s=>s.id==='g5_u3').items.length")
    cards.first.click()
    assert app.page.locator("#card-area .word-card").count() == n
    # ゲーム(かるた)も そのまま うごく
    app.page.click("#back-btn")
    app.page.click("#t-game")
    app.page.locator("#category-list .cat-card").first.click()
    app.page.locator("#game-type-select .big-option-btn", has_text="Karuta").click()
    assert app.page.locator("#card-area .game-card").count() == n
    # もどる → ホーム → セットの一覧へ
    app.page.click("#back-btn")
    app.page.click("#back-btn")
    app.page.click("#back-btn")
    assert app.visible("#sets-view")


def test_unit_set_to_print(app):
    open_sets(app)
    app.page.locator("#sets-tabs .pv-chip", has_text="3年").click()
    app.page.locator("#sets-list .set-card", has_text="かず").click()
    app.page.locator("#sets-detail .set-btn", has_text="いんさつ").click()
    assert app.visible("#print-view")
    assert app.page.input_value("#pv-title") == "Unit 3 かず"
    n = app.js("UNIT_SETS.find(s=>s.id==='g3_u3').items.length")
    assert app.page.inner_text("#pv-count") == f"{n}語"
    app.page.click("#back-btn")
    assert app.visible("#sets-view")


def test_make_my_set_and_share_url(app):
    open_sets(app)
    app.page.click("text=➕ セットを つくる")
    app.page.fill("#set-name-input", "くだもの テスト")
    app.page.fill("#set-search-input", "apple")
    app.page.locator("#set-pool .set-word").first.click()
    app.page.fill("#set-search-input", "banana")
    app.page.locator("#set-pool .set-word").first.click()
    app.page.locator("#set-search-input").fill("")
    app.page.locator("#sets-detail .pv-row .pv-chip", has_text="4年").click()
    app.page.locator("#sets-detail .pv-row .pv-chip", has_text="Stationery").click()
    app.page.locator("#set-pool .set-btn").click()           # この カテゴリーを ぜんぶ
    app.page.locator("#sets-detail .set-btn", has_text="ほぞん").click()
    mine = app.js("getMySets()")
    assert len(mine) == 1 and mine[0]["name"] == "くだもの テスト"
    assert mine[0]["items"][:2] == ["apple", "banana"]
    assert len(mine[0]["items"]) == 2 + 14
    # なおす: 1語 はずす
    app.page.locator("#sets-detail .set-btn", has_text="なおす").click()
    app.page.locator("#sets-detail .set-word.del").first.click()
    app.page.locator("#sets-detail .set-btn", has_text="ほぞん").click()
    assert len(app.js("getMySets()")[0]["items"]) == 15
    # 共有URL
    app.page.locator("#sets-detail .set-btn", has_text="共有URL").click()
    url = app.page.input_value(".set-share input")
    assert "#set=" in url and "banana" in url
    # べつの 端末(まっさらな localStorage)で ひらく
    app.js("localStorage.clear()")
    app.page.goto("about:blank")
    app.page.goto(url)
    assert app.visible("#sets-view")
    assert "くだもの テスト" in app.page.inner_text("#sets-detail")
    assert app.page.locator("#sets-detail .set-word").count() == 15
    app.page.locator("#sets-detail .set-btn", has_text="ほぞん").click()
    assert len(app.js("getMySets()")) == 1
    assert "#set=" not in app.page.url


def test_shared_url_ignores_unknown_words(app):
    app.open()
    bad = "#set=" + "x" + "/apple,%3Cimg%20src%3Dx%3E,..%2Fsecret,banana"
    app.page.goto(app.base_url + "/index.html" + bad)
    assert app.js("setsShared.items") == ["apple", "banana"]


def test_print_selection_saved_as_set(app):
    app.open("index.html#print")
    app.page.locator("#pv-cats .pv-chip").first.click()
    app.prompt_answer = "ためし"
    app.page.locator("#pv-sources .pv-chip", has_text="セットに ほぞん").click()
    assert app.js("getMySets()[0].name") == "ためし"


def test_sets_phone(phone):
    phone.open("index.html#sets")
    phone.page.locator("#sets-list .set-card").first.click()
    phone.page.wait_for_timeout(200)
    assert phone.h_overflow() <= 0


def test_import_set_from_pasted_url(app):
    app.open("index.html#sets")
    url = app.base_url + "/index.html#set=" + "%E3%81%8F%E3%81%A0%E3%82%82%E3%81%AE/apple,banana,melon"
    app.prompt_answer = url
    app.page.locator("text=URL・コードから よみこむ").click()
    assert app.js("setsShared.items") == ["apple", "banana", "melon"]
    assert "くだもの" in app.page.inner_text("#sets-detail")
