"""🔎 ことばを さがす: 前方一致+部分一致・大文字小文字なし。結果から 🔊 / ♥ / 🖨。"""


def words(app):
    return app.js("[...document.querySelectorAll('#search-results .search-card img')].map(i => i.alt)")


def open_search(app):
    app.open()
    app.page.click("#search-entry-btn")
    assert app.visible("#search-view")


def test_search_ranking_and_case(app):
    open_search(app)
    assert "725語" in app.page.inner_text("#search-results")
    app.page.fill("#search-input", "AP")
    w = words(app)
    assert w[:2] == ["ape", "apple"] or w[0] in ("ape", "apple")
    # はじまりが同じ ものが さきで、とちゅうに ふくむ ものは あと
    first_sub = next(i for i, x in enumerate(w) if not x.lower().startswith("ap"))
    assert all(x.lower().startswith("ap") for x in w[:first_sub])
    assert "April" in w[:first_sub]
    assert any("ap" in x.lower() and not x.lower().startswith("ap") for x in w[first_sub:])
    # 大文字小文字は 区別しない
    app.page.fill("#search-input", "japan")
    assert words(app)[0] == "Japan"
    # とちゅうの語の はじまり(baseball より dodgeball…ではなく "play dodgeball" の dodge)
    app.page.fill("#search-input", "dodge")
    assert words(app)[0] == "dodgeball"
    assert "play dodgeball" in words(app)
    # 1つの ことばは 1まいだけ(学年を またいでも)
    app.page.fill("#search-input", "apple")
    assert words(app).count("apple") == 1
    assert "/" in app.page.locator(".search-card .sc-cat").first.inner_text()
    # みつからない
    app.page.fill("#search-input", "zzzz")
    assert "みつからなかった" in app.page.inner_text("#search-results")
    # アポストロフィ入り
    app.page.fill("#search-input", "o'clock")
    assert any("o'clock" in x for x in words(app))


def test_search_actions(app):
    open_search(app)
    app.page.fill("#search-input", "banana")
    card = app.page.locator(".search-card").first
    app.clear_spoken()
    assert app.spoken() == []          # さがしても 読み上げない
    card.locator(".sc-btn.speak").click()
    assert app.spoken() == ["banana"]
    card.locator(".sc-btn.heart").click()
    assert app.js("getBank()") == ["banana"]
    card.locator(".sc-btn.prn").click()
    assert app.js("getPrintSel()") == ["banana"]
    # ぜんぶ いんさつに
    app.page.fill("#search-input", "ball")
    n = app.page.locator(".search-card").count()
    app.page.click("#search-add-all")
    assert len(app.js("getPrintSel()")) == n + 1
    app.page.click("#search-go-print")
    assert app.visible("#print-view")
    assert app.page.inner_text("#pv-count") == f"{n + 1}語"
    # もどると 検索の つづきに もどる
    app.page.click("#back-btn")
    assert app.visible("#search-view")
    assert app.page.input_value("#search-input") == "ball"
    app.page.click("#back-btn")
    assert app.visible("#grade-select-view")


def test_search_japanese_category(app):
    open_search(app)
    app.page.fill("#search-input", "動物")
    w = words(app)
    assert "dog" in w and "cat" in w


def test_search_phone(phone):
    phone.open("index.html#search")
    phone.page.fill("#search-input", "s")
    phone.page.wait_for_timeout(200)
    assert phone.page.locator(".search-card").count() == 200
    assert phone.h_overflow() <= 0
