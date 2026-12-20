"""Markdown の分割と pandoc への受け渡しの確認。ブラウザと pandoc を使う変換は確かめない。"""

from mdslides.build import THEMES, Deck, split_slides, to_pandoc_markdown


def test_split_slides_ignores_separators_in_code_blocks():
    text = "# 1 枚目\n---\n# 2 枚目\n```\n---\n```\n---\n\n---\n# 3 枚目"
    slides = split_slides(text)
    assert len(slides) == 3
    assert "```\n---\n```" in slides[1]


def test_directives_fill_deck_and_classes():
    text = (
        "<!-- deck: 資料 -->\n<!-- author: 著者 -->\n<!-- class: title -->\n# 表紙\n---\n"
        "<!-- section: 章 -->\n<!-- class: snug two -->\n# 2 枚目"
    )
    deck = Deck(date="2027/01/01")
    md = to_pandoc_markdown(text, THEMES["default"], deck)
    assert (deck.title, deck.author, deck.date) == ("資料", "著者", "2027/01/01")
    assert "{.slide .title}" in md and "{.slide .snug .two}" in md
    assert '<div class="sec">章</div>' in md  # default テーマは右上に章の名前を出す
    assert "<!--" not in md  # 指定の行は本文に残さない


def test_command_line_options_win_over_directives():
    deck = Deck(author="引数の著者")
    to_pandoc_markdown("<!-- author: 原稿の著者 -->\n# 表紙", THEMES["beamer"], deck)
    assert deck.author == "引数の著者"


def test_beamer_footer_and_no_section():
    md = to_pandoc_markdown(
        "<!-- deck: 資料 -->\n<!-- section: 章 -->\n# 1 枚目", THEMES["beamer"], Deck()
    )
    assert 'class="sec"' not in md
    assert '<span class="fc">資料</span>' in md and "1 / 1" in md


def test_inline_svg_is_passed_through_as_raw_html():
    md = to_pandoc_markdown('# 図\n\n<svg viewBox="0 0 10 10">\n  <rect width="5" height="5"/>\n</svg>\n', THEMES["report"], Deck())
    assert '```{=html}\n<svg viewBox="0 0 10 10">' in md
