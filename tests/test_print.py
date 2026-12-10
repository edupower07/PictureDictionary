"""🖨 いんさつ(先生用): 絵カード / かるた札 / ビンゴ用紙 / 単語リスト。

画面の見本の ページ数と、page.pdf() で じっさいに 作った PDF の ページ数・紙の向きが
そろっていること、絵が ぜんぶ 読みこまれていることを たしかめる。
"""
import re

import pytest


def pdf_pages(data: bytes):
    """PDF の ページ数と、各ページの MediaBox(pt)を かんたんに 読む"""
    boxes = re.findall(rb"/Type\s*/Page[^s].*?/MediaBox\s*\[\s*([\d.\s]+)\]", data, re.S)
    sizes = []
    for b in boxes:
        nums = [float(x) for x in b.split()]
        sizes.append((round(nums[2] - nums[0]), round(nums[3] - nums[1])))
    count = len(re.findall(rb"/Type\s*/Page[^s]", data))
    return count, sizes


def open_print_with_feelings(app):
    app.open()
    app.page.click("#print-entry-btn")
    assert app.visible("#print-view")
    app.page.locator("#pv-grades .pv-chip", has_text="5年").click()
    app.page.locator("#pv-cats .pv-chip", has_text="Feelings").click()
    assert app.page.inner_text("#pv-count") == "14語"


def set_kind(app, kind):
    app.page.click(f"#pv-kind button[data-kind={kind}]")


def chip(app, text):
    app.page.locator("#pv-opts .pv-chip", has_text=text).first.click()


def dom_pages(app):
    return app.page.locator("#print-pages .pp-page").count()


def all_images_loaded(app):
    app.page.wait_for_function(
        "[...document.querySelectorAll('#print-pages img')].every(i => i.complete)")
    return app.js("[...document.querySelectorAll('#print-pages img')].every(i => i.naturalWidth > 0)")


def check_pdf(app, expect_pages, land=None):
    n_dom = dom_pages(app)
    assert n_dom == expect_pages
    assert all_images_loaded(app)
    data = app.page.pdf(prefer_css_page_size=True, print_background=True)
    count, sizes = pdf_pages(data)
    assert count == expect_pages, f"PDF {count}ページ(見本 {n_dom})"
    if land is not None:
        assert len(sizes) == count, sizes
        for w, h in sizes:
            assert (w > h) == land, sizes
            assert {w, h} == {595, 842}, sizes   # A4
    return data


def test_print_cards_layouts(app):
    open_print_with_feelings(app)
    set_kind(app, "cards")
    chip(app, "8枚")
    check_pdf(app, 2, land=False)
    chip(app, "16枚")
    check_pdf(app, 1, land=True)
    chip(app, "4枚")
    check_pdf(app, 4, land=True)
    chip(app, "1枚")
    check_pdf(app, 14, land=True)
    # ラベル なし → 下の英語の帯を きりおとす
    chip(app, "16枚")
    chip(app, "なし")
    assert app.page.locator("#print-pages .pp-pic.full").count() == 0
    chip(app, "あり")
    assert app.page.locator("#print-pages .pp-pic.full").count() == 14


def test_print_karuta(app):
    open_print_with_feelings(app)
    set_kind(app, "karuta")
    check_pdf(app, 3, land=False)          # 取り札 8+6 と 読み札 14
    assert app.page.locator(".pp-karuta").count() == 14
    assert app.page.locator(".pp-mark").first.inner_text() == "f"   # fine
    chip(app, "つけない")
    assert dom_pages(app) == 2


def test_print_bingo_sheets_are_shuffled(app):
    open_print_with_feelings(app)
    set_kind(app, "bingo")
    chip(app, "3×3")
    app.page.fill("#pv-opts input[type=number]", "5")
    app.page.press("#pv-opts input[type=number]", "Tab")
    check_pdf(app, 6, land=False)          # 5枚 + よみあげリスト
    sheets = app.js("""[...document.querySelectorAll('.pp-bingo-grid')].map(g =>
        [...g.children].map(c => { const i = c.querySelector('img'); return i ? i.alt : 'FREE'; }))""")
    assert len(sheets) == 5
    for s in sheets:
        assert len(s) == 9 and s[4] == "FREE" and s.count("FREE") == 1
        assert len(set(s)) == 9
    assert len({tuple(s) for s in sheets}) == 5          # 1枚ずつ ちがう
    # 2枚どり
    chip(app, "2枚")
    assert dom_pages(app) == 4
    # ことばが たりないときは FREE で うめて、しらせる
    chip(app, "5×5")
    assert "たりない" in app.page.inner_text("#pv-opts")
    free = app.js("[...document.querySelector('.pp-bingo-grid').children].filter(c=>!c.querySelector('img')).length")
    assert free == 25 - 14


def test_print_word_list(app):
    open_print_with_feelings(app)
    set_kind(app, "list")
    chip(app, "かきこみ")
    check_pdf(app, 2, land=False)
    assert app.page.locator("#print-pages .pp-list-row").count() == 14
    # 4線には 字を のせない（お手本は 横の 絵カードの 英語）
    assert app.page.locator("#print-pages svg text").count() == 0
    assert app.page.locator("#print-pages .pp-list-row .pp-pic.full").count() == 14
    chip(app, "絵だけ（テスト）")
    assert app.page.locator("#print-pages .pp-list-row .pp-pic.full").count() == 0
    assert app.page.locator("#print-pages svg text").count() == 0
    chip(app, "いちらん")
    check_pdf(app, 1, land=False)


def test_print_from_category_and_back(app):
    app.open()
    app.page.click(".grade-btn.g3")
    app.page.locator("#category-list .cat-card", has_text="Colors").click()
    app.page.click("#print-cat-btn")
    assert app.visible("#print-view")
    assert app.page.input_value("#pv-title") == "Colors"
    assert app.page.inner_text("#pv-count") == "13語"
    # 1つ はずす
    app.page.locator("#pv-sel .pv-sel-item").first.click()
    assert app.page.inner_text("#pv-count") == "12語"
    app.page.click("#back-btn")
    assert app.visible("#app-view")
    assert app.page.locator("#card-area .word-card").count() == 13
    # 見本の 設定と えらんだ語は 端末に のこる
    app.page.click("#print-cat-btn")
    assert app.page.inner_text("#pv-count") == "13語"
    assert not app.external or all("fonts.g" in u for u in app.external)


def test_print_view_phone_width(phone):
    phone.open("index.html#print")
    assert phone.visible("#print-view")
    phone.page.locator("#pv-cats .pv-chip").first.click()
    phone.page.wait_for_timeout(200)
    assert phone.h_overflow() <= 0
