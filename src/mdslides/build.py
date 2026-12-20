"""Markdown から 16:9 のスライドの HTML と PDF を作る。

使い方: mdslides talk.md [--theme beamer] [-o out.pdf] [--author 名前] [--date 日付]
必要なもの: pandoc、Edge か Chrome。数式は同梱の katex/（KaTeX 0.16.11）で組む。

Markdown の書式:
- 行頭の `---` だけの行でスライドを区切る。
- 1 枚目に `<!-- deck: 資料の名前 -->` と書くと、各ページの下に資料の名前を出す。
  同じように `<!-- author: 名前 -->`、`<!-- date: 日付 -->` も書ける（beamer テーマのページの下に出る）。
- スライドの中に `<!-- class: title -->` と書くと、そのスライドに CSS のクラスを付ける
  （title、divider、loose、snug、tight、keep-label、refs など）。
- スライドの中に `<!-- section: 章の名前 -->` と書くと、そのスライドから先の右上に章の名前を出す
  （`<!-- section: -->` で消す。表紙と章の扉、beamer テーマでは出さない）。
- 発表メモは HTML コメントで書く（PDF には出ない）。
- 画像は Markdown のファイルからの相対パスで書く。

中身がページの下の帯にかかるか、右にはみ出すスライドと、組めなかった数式があれば、
報告して終了コード 1 で終わる。
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

PACKAGE = Path(__file__).resolve().parent
KATEX = PACKAGE / "katex"  # KaTeX 0.16.11 を同梱（ネットワークなしでも数式を組める）
FOOTER_MARGIN = 48  # ページの下の帯の高さ [px]。中身はこれより上に収める
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge",
    "google-chrome",
    "chromium",
    "chrome",
]
FONT_CACHE = Path.home() / ".cache" / "mdslides" / "fonts"

PAGE = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>{title}</title>
{links}
{fonts}
<script src="{katex_js}"></script>
</head>
<body>
{body}
<pre id="build-report" hidden></pre>
<script>
// 数式を KaTeX で組み、はみ出したスライドと数式のエラーを mdslides に報告する。
const errors = [];
if (typeof katex === "undefined") {{
  errors.push("KaTeX を読み込めなかった");
}} else document.querySelectorAll(".math").forEach((el) => {{
  const tex = el.textContent;
  try {{
    katex.render(tex, el, {{ displayMode: el.classList.contains("display"), throwOnError: true }});
  }} catch (e) {{
    const slide = el.closest(".slide");
    const page = slide ? [...document.querySelectorAll(".slide")].indexOf(slide) + 1 : 0;
    errors.push("スライド " + page + ": " + e.message + "\\n    " + tex);
  }}
}});
document.fonts.ready.then(() => {{
  const overflow = [];
  document.querySelectorAll(".slide").forEach((s, i) => {{
    const box = s.getBoundingClientRect();
    let bottom = 0, right = 0;
    s.querySelectorAll("*").forEach((e) => {{
      if (e.closest("footer")) return;
      // 数式の中の部品（幅 400em の根号の線など）は測らず、数式全体の箱だけを測る
      const math = e.closest(".katex");
      if (math && math !== e) return;
      const r = e.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) return;
      bottom = Math.max(bottom, r.bottom - box.top);
      right = Math.max(right, r.right - box.left);
    }});
    const over_bottom = Math.round(bottom - (s.clientHeight - {margin}));
    const over_right = Math.round(right - s.clientWidth);
    if (over_bottom > 0 || over_right > 0) {{
      s.dataset.overflow = "1";
      overflow.push((i + 1) + "（下 " + over_bottom + " px、右 " + over_right + " px）");
    }}
  }});
  document.getElementById("build-report").textContent = JSON.stringify({{ errors, overflow }});
}});
</script>
</body>
</html>
"""

DIRECTIVE = re.compile(
    r"^<!--\s*(class|deck|section|author|date):\s*(.*?)\s*-->\s*$", flags=re.MULTILINE
)


# ---------- テーマ ----------


@dataclass
class Deck:
    """資料全体の情報。ページの下の帯に使う。"""

    title: str = ""
    author: str = ""
    date: str = ""


def footer_default(deck: Deck, page: int, total: int) -> str:
    return (
        f"<footer><span>{html.escape(deck.title)}</span>"
        f"<span>{page} / {total}</span></footer>"
    )


def footer_beamer(deck: Deck, page: int, total: int) -> str:
    """Beamer の外部テーマ infolines のような 3 つの箱（著者｜資料の名前｜日付とページ番号）。"""
    return (
        f'<footer><span class="fl">{html.escape(deck.author)}</span>'
        f'<span class="fc">{html.escape(deck.title)}</span>'
        f'<span class="fr"><span>{html.escape(deck.date)}</span>'
        f"<span>{page} / {total}</span></span></footer>"
    )


def fonts_none() -> str:
    return ""


def fonts_noto_static() -> str:
    """和文の Noto Sans JP を、太さを固定したフォントとして読み込む @font-face を返す。

    Windows の Noto Sans JP は可変フォントで、そのままだと Chromium が PDF に Type3 で埋め込む。
    そこで可変フォントから太さ 400 と 700 のフォントを fontTools で作り、キャッシュに置いて使う。
    Noto Sans JP がなければ、beamer.css の次の候補（游ゴシック）で組まれる。
    """
    weights = {400: "NotoSansJP-Regular.ttf", 700: "NotoSansJP-Bold.ttf"}
    if not all((FONT_CACHE / name).exists() for name in weights.values()):
        source = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "NotoSansJP-VF.ttf"
        if not source.exists():
            print(f"{source} がないので、和文は游ゴシックで組む。")
            return ""
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont

        print(f"Noto Sans JP の太さを固定したフォントを {FONT_CACHE} に作る（初回だけ）。")
        FONT_CACHE.mkdir(parents=True, exist_ok=True)
        for weight, name in weights.items():
            # updateFontNames で、フォント名を太さに合わせる（そのままだと元の可変フォントの名前 Thin が残る）
            font = instantiateVariableFont(
                TTFont(source), {"wght": weight}, updateFontNames=True
            )
            font.save(FONT_CACHE / name)
    faces = "\n".join(
        f'@font-face {{ font-family: "Noto Sans JP Static"; font-weight: {w}; '
        f'src: url("{(FONT_CACHE / name).as_uri()}") format("truetype"); }}'
        for w, name in weights.items()
    )
    return f"<style>\n{faces}\n</style>"


@dataclass
class Theme:
    css: list[str]
    footer: Callable[[Deck, int, int], str]
    sections: bool = True  # 右上に章の名前を出すか
    fonts: Callable[[], str] = field(default=fonts_none)


THEMES = {
    "default": Theme(css=["default.css"], footer=footer_default),
    "beamer": Theme(
        css=["default.css", "beamer.css"],
        footer=footer_beamer,
        sections=False,
        fonts=fonts_noto_static,
    ),
}


# ---------- Markdown → pandoc ----------


def to_pandoc_markdown(source: str, theme: Theme, deck: Deck) -> str:
    """スライドごとに pandoc の fenced div（.slide）で包む。

    deck の空の項目は、Markdown の deck、author、date の指定で埋める。"""
    chunks = [c.strip() for c in re.split(r"^---\s*$", source, flags=re.MULTILINE)]
    chunks = [c for c in chunks if c]
    for kind, value in DIRECTIVE.findall("\n".join(chunks)):
        if kind == "deck" and not deck.title:
            deck.title = value
        elif kind in ("author", "date") and not getattr(deck, kind):
            setattr(deck, kind, value)

    section = ""
    out = []
    for page, chunk in enumerate(chunks, start=1):
        classes = ["slide"]
        for kind, value in DIRECTIVE.findall(chunk):
            if kind == "class":
                classes += value.split()
            elif kind == "section":
                section = value
        body = DIRECTIVE.sub("", chunk)
        header = ""
        if theme.sections and section and not {"title", "divider"} & set(classes):
            header = (
                f'```{{=html}}\n<div class="sec">{html.escape(section)}</div>\n```\n\n'
            )
        footer = theme.footer(deck, page, len(chunks))
        attrs = " ".join(f".{c}" for c in classes)
        out.append(
            f"::::::::: {{{attrs}}}\n\n{header}{body}\n\n```{{=html}}\n{footer}\n```\n\n:::::::::\n"
        )
    return "\n".join(out)


# ---------- ブラウザ ----------


def find_browsers() -> list[str]:
    found = []
    for b in BROWSERS:
        path = b if Path(b).is_absolute() else shutil.which(b)
        if path and Path(path).exists() and path not in found:
            found.append(path)
    return found


def browser_env() -> dict[str, str]:
    """ブラウザに渡す環境変数。VS Code などの Electron アプリの中のターミナルから引き継いだ
    Chromium・Electron 向けの変数は、Edge の起動に干渉しうるので外す。"""
    prefixes = ("CHROME_", "ELECTRON_", "VSCODE_")
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(prefixes)}


def run_browser(
    browser: str, page: Path, *args: str, budget_ms: int = 20000
) -> subprocess.CompletedProcess[str]:
    # ブラウザの子プロセスが終了の直後もプロファイルを掴んでいることがあるので、後片付けの失敗は無視する
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        return subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                "--no-first-run",
                "--allow-file-access-from-files",
                f"--user-data-dir={profile}",
                f"--virtual-time-budget={budget_ms}",
                *args,
                page.as_uri(),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=browser_env(),
            timeout=180,
        )


def read_report(
    browsers: list[str], page: Path, debug: Path
) -> tuple[dict[str, list[str]], str, str]:
    """ブラウザでページを組み、数式のエラーとはみ出しの報告、組み上がった DOM、使ったブラウザを返す。
    読めなければ、待ち時間を延ばして 1 回やり直す。Edge が DOM を返さずに終わることがあるので、
    それでも読めなければ次のブラウザで試し、どれでも読めなければ原因の手がかりを出して止める。"""
    failures = []
    for browser in browsers:
        for budget_ms in (20000, 60000):
            result = run_browser(
                browser, page, "--window-size=1280,720", "--dump-dom", budget_ms=budget_ms
            )
            dom = result.stdout
            report = re.search(
                r'<pre id="build-report"[^>]*>(.*?)</pre>', dom, flags=re.DOTALL
            )
            if report is not None and report.group(1).strip():
                debug.unlink(missing_ok=True)
                return json.loads(html.unescape(report.group(1))), dom, browser
        stderr = "\n".join(result.stderr.strip().splitlines()[-15:])
        failures.append(
            f"  ブラウザ: {browser}\n"
            f"  終了コード: {result.returncode}、受け取った DOM: {len(dom)} 文字\n"
            f"  ブラウザのエラー出力（末尾）:\n{stderr or '  （なし）'}"
        )
        print(f"{browser} から検査結果を受け取れなかった。次のブラウザで試す。")

    debug.write_text(dom, encoding="utf-8")
    sys.exit(
        f"ブラウザからページの検査結果を受け取れなかった（最後の DOM は {debug.name} に保存）。\n"
        + "\n".join(failures)
    )


# ---------- 1 ファイルの HTML にまとめる ----------


def inline_css(path: Path) -> str:
    """CSS を読み、その中の url(....woff2) を data URI に置き換える（woff，ttf の指定は外す）。"""
    css = path.read_text(encoding="utf-8")
    css = re.sub(
        r',\s*url\([^)]*\.(?:woff|ttf)\)\s*format\("(?:woff|truetype)"\)', "", css
    )

    def to_data(m: re.Match[str]) -> str:
        data = base64.b64encode((path.parent / m.group(2)).read_bytes()).decode("ascii")
        return f"url(data:font/woff2;base64,{data})"

    return re.sub(r"""url\((["']?)([^)"']*\.woff2)\1\)""", to_data, css)


IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
}


def static_page(dom: str, styles: dict[str, Path], base: Path) -> str:
    """ブラウザで組んだ DOM から、スクリプトなしで表示できる 1 ファイルの HTML を作る。
    数式は組み上がった状態で残し、KaTeX とテーマの CSS は（フォントも含めて）埋め込む。
    beamer テーマの和文フォントだけは、大きいのでキャッシュのファイルを指したままにする。"""
    dom = re.sub(r"<script\b[^>]*>.*?</script>", "", dom, flags=re.DOTALL)
    dom = re.sub(r'<pre id="build-report"[^>]*>.*?</pre>', "", dom, flags=re.DOTALL)
    dom = dom.replace(' data-overflow="1"', "")

    def inline_image(m: re.Match[str]) -> str:
        path = base / html.unescape(m.group(2))
        mime = IMAGE_TYPES.get(path.suffix.lower())
        if mime is None or not path.exists():
            print(f"画像が見つからない（埋め込まずに残す）: {path}")
            return m.group(0)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"{m.group(1)}data:{mime};base64,{data}{m.group(3)}"

    dom = re.sub(r'(<img\b[^>]*\bsrc=")([^":]+)(")', inline_image, dom)
    for href, path in styles.items():
        dom = dom.replace(
            f'<link rel="stylesheet" href="{href}">',
            f"<style>\n{inline_css(path)}\n</style>",
        )
    if not dom.lstrip().lower().startswith("<!doctype"):
        dom = "<!doctype html>\n" + dom
    return dom


# ---------- Python のコードの色分け（VS Code の Light+ テーマの配色） ----------
# pandoc の色分けは変数や呼び出す関数の名前に色を付けないので，字句を自前で分類する．
# 色は default.css の .py-* で指定する．

PY_CONTROL = {
    "for", "while", "if", "elif", "else", "return", "import", "from", "as",
    "try", "except", "finally", "with", "break", "continue", "pass", "raise",
    "yield", "await", "assert", "del", "global", "nonlocal",
}  # fmt: skip
PY_STORAGE = {
    "def", "class", "lambda", "and", "or", "not", "in", "is",
    "None", "True", "False", "async",
}  # fmt: skip
PY_TOKEN = re.compile(
    r"(?P<com>#[^\n]*)"
    r"|(?P<str>(?P<pre>[rRbBfFuU]{0,2})(?P<q>\"|')(?P<body>(?:\\.|(?!(?P=q)).)*)(?P=q))"
    r"|(?P<num>\b\d+(?:\.\d*)?(?:[eE][-+]?\d+)?j?\b)"
    r"|(?P<name>[A-Za-z_]\w*)"
    r"|(?P<other>\s+|.)",
    re.DOTALL,
)
PY_MODULES = {"np", "numpy", "itertools", "math", "scipy"}  # 名前空間はクラスと同じ色


def _span(cls: str, text: str) -> str:
    return f'<span class="py-{cls}">{html.escape(text, quote=False)}</span>'


def _is_class_name(name: str) -> bool:
    """CapWords（大文字で始まり，小文字を含み，_ を含まない）の名前。"""
    return re.fullmatch(r"[A-Z][A-Za-z0-9]*", name) is not None and not name.isupper()


def _name_class(name: str, prev: str, rest: str) -> str:
    if name in PY_CONTROL:
        return "control"
    if name in PY_STORAGE:
        return "storage"
    if prev == "class" or _is_class_name(name) or name in PY_MODULES:
        return "class"
    if prev == "def" or rest.lstrip().startswith("("):
        return "function"  # 定義と呼び出しの関数名
    if re.fullmatch(r"[A-Z_][A-Z0-9_]*", name):
        return "constant"
    return "variable"


def _highlight_code(code: str) -> str:
    out: list[str] = []
    prev = ""
    for m in PY_TOKEN.finditer(code):
        kind = m.lastgroup
        text = m.group(0)
        if m.group("com") is not None:
            out.append(_span("comment", text))
        elif m.group("str") is not None:
            pre, q, body = m.group("pre"), m.group("q"), m.group("body")
            if pre:
                out.append(_span("storage", pre))
            if "f" in pre.lower():
                # f 文字列：{} の中は式として色分けする
                out.append(_span("string", q))
                for part in re.split(r"(\{[^{}]*\})", body):
                    if part.startswith("{") and part.endswith("}"):
                        out.append(_span("storage", "{"))
                        out.append(_highlight_code(part[1:-1]))
                        out.append(_span("storage", "}"))
                    elif part:
                        out.append(_span("string", part))
                out.append(_span("string", q))
            else:
                out.append(_span("string", q + body + q))
        elif m.group("num") is not None:
            out.append(_span("number", text))
        elif m.group("name") is not None:
            out.append(_span(_name_class(text, prev, code[m.end() :]), text))
        else:
            out.append(html.escape(text, quote=False))
        if kind != "other" or not text.isspace():
            prev = text
    return "".join(out)


def highlight_python(body: str) -> str:
    """pandoc が出した Python のコードブロックを色分けする。"""

    def repl(m: re.Match[str]) -> str:
        code = html.unescape(m.group(2))
        return f"{m.group(1)}{_highlight_code(code)}</code></pre>"

    return re.sub(
        r'(<pre class="python"><code>)(.*?)</code></pre>', repl, body, flags=re.DOTALL
    )


# ---------- 全体 ----------


def build(source: Path, pdf: Path, theme_name: str, deck: Deck) -> int:
    """source から pdf と、同じ名前の .html を作る。数式のエラーかはみ出しがあれば 1 を返す。"""
    theme = THEMES[theme_name]
    markdown = to_pandoc_markdown(source.read_text(encoding="utf-8"), theme, deck)
    try:
        converted = subprocess.run(
            [
                "pandoc",
                "-f",
                "markdown",
                "-t",
                "html5",
                "--katex",
                "--columns=10000",
                # Python のコードは highlight_python で色分けする
                "--syntax-highlighting=none",
            ],
            input=markdown,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except FileNotFoundError:
        sys.exit("pandoc が見つからない。pandoc を入れて PATH を通す。")
    if converted.returncode != 0:
        sys.exit(f"pandoc の変換に失敗した:\n{converted.stderr}")
    body = highlight_python(converted.stdout)

    # CSS と KaTeX はパッケージの中のファイルを指す。画像は Markdown からの相対パスで読むので、
    # 組むための HTML は Markdown と同じフォルダに置く
    styles = {(KATEX / "katex.min.css").as_uri(): KATEX / "katex.min.css"}
    styles |= {(PACKAGE / css).as_uri(): PACKAGE / css for css in theme.css}
    links = "\n".join(f'<link rel="stylesheet" href="{href}">' for href in styles)
    page = source.with_name(f".{source.stem}.mdslides.html")
    page.write_text(
        PAGE.format(
            title=html.escape(deck.title),
            links=links,
            fonts=theme.fonts(),
            katex_js=(KATEX / "katex.min.js").as_uri(),
            body=body,
            margin=FOOTER_MARGIN,
        ),
        encoding="utf-8",
        newline="\n",
    )

    browsers = find_browsers()
    if not browsers:
        sys.exit(f"Edge も Chrome も見つからない。{page} をブラウザで開いて PDF に印刷する。")
    try:
        found, dom, browser = read_report(
            browsers, page, pdf.with_name(f"{pdf.stem}-debug.html")
        )
        # 数式を組んだ状態の HTML を出力する。スクリプトもネットワークも使わずに表示でき、PDF もこれから作る
        out_html = pdf.with_suffix(".html")
        out_html.write_text(static_page(dom, styles, source.parent), encoding="utf-8")
    finally:
        page.unlink(missing_ok=True)
    for error in found["errors"]:
        print(f"数式のエラー: {error}")
    for slide in found["overflow"]:
        print(f"はみ出し: スライド {slide}")

    # PDF をビューアーで開いたままだと、ブラウザは黙って書き込みに失敗し、古い PDF が残る。
    # 先に消して、消せなければ止める
    try:
        pdf.unlink(missing_ok=True)
    except PermissionError:
        sys.exit(f"{pdf} を開いているプログラムを閉じてから、もう一度実行する。")
    run_browser(browser, out_html, "--no-pdf-header-footer", f"--print-to-pdf={pdf}")
    if not pdf.exists():
        sys.exit(f"PDF ができなかった: {pdf}")
    # f-string の中で同じ種類の引用符を使うのは Python 3.12 からなので、外で数える
    n_slides = body.count('class="slide')
    print(f"{pdf} を作成した（{n_slides} 枚）。")
    return 1 if found["errors"] or found["overflow"] else 0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="mdslides", description="Markdown から 16:9 のスライドの HTML と PDF を作る。"
    )
    parser.add_argument("source", type=Path, help="スライドの Markdown")
    parser.add_argument(
        "-o", "--output", type=Path, help="PDF の出力先（省略すると Markdown と同じ名前の .pdf）"
    )
    parser.add_argument("--theme", choices=sorted(THEMES), default="default")
    parser.add_argument("--author", default="", help="Markdown の author の指定より優先する")
    parser.add_argument("--date", default="", help="Markdown の date の指定より優先する")
    args = parser.parse_args(argv)

    source = args.source.resolve()
    if not source.exists():
        sys.exit(f"{source} がない。")
    pdf = (args.output or source.with_suffix(".pdf")).resolve()
    sys.exit(build(source, pdf, args.theme, Deck(author=args.author, date=args.date)))


if __name__ == "__main__":
    main()
