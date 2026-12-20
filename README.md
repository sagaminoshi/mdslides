# mdslides

Markdown から 16:9（1280×720 px）のスライドの HTML と PDF を作るツールです。
数式は同梱の KaTeX で組み、PDF は Edge か Chrome の印刷機能で出力します。

## 必要なもの
- Python 3.10 以降と [uv](https://docs.astral.sh/uv/)
- [pandoc](https://pandoc.org/)（PATH を通す）
- Microsoft Edge か Google Chrome
- beamer テーマで和文を Noto Sans JP で組む場合は、Noto Sans JP（Windows の追加フォント）

## 入れ方と使い方
```
uv tool install git+https://github.com/<アカウント>/mdslides
mdslides talk.md                      # talk.html と talk.pdf を作る
mdslides talk.md --theme beamer -o talk_beamer.pdf
```

入れずに試すときは、このリポジトリで `uv run mdslides examples/example.md` を実行します。

| オプション | 内容 |
|---|---|
| `--theme default` | 白地に紺の見出し。右上に章の名前、下に資料の名前とページ番号 |
| `--theme beamer` | Beamer の標準の青と、infolines 風のページの下の 3 つの箱（著者、資料の名前、日付とページ番号） |
| `-o PATH` | PDF の出力先。HTML は同じ名前の `.html` で出る |
| `--author`、`--date` | Markdown の `author`、`date` の指定より優先する |

中身がページの下の帯にかかるか右にはみ出したスライドと、組めなかった数式は、ページ番号を報告し、終了コード 1 で終わります。

## Markdown の書き方
[examples/example.md](examples/example.md) に一通りの例があります。

- 行頭の `---` だけの行でスライドを区切る
- 1 枚目に `<!-- deck: 資料の名前 -->`、`<!-- author: 名前 -->`、`<!-- date: 日付 -->` を書く
- スライドの中に `<!-- class: title -->` のように書くと、そのスライドにクラスが付く
  - `title`（表紙）、`divider`（章の扉）
  - 入りきらないとき：`snug`（文字を小さく）、`tight`（行間も狭く）、`dense`
  - 余白を広げるとき：`loose`、`airy`、`airy2`、`airy3`
- `<!-- section: 章の名前 -->` で、そのスライドから先の右上に章の名前を出す（default テーマのみ）
- 定義・定理の囲みは `::: {.thm .def}` と `::: {.thm}`、見出しは `[…]{.name}`
- 発表メモは HTML コメントで書く（PDF には出ない）
- 画像は Markdown のファイルからの相対パスで書き、HTML に埋め込まれる

## beamer テーマの和文フォント
Windows の Noto Sans JP は可変フォントで、そのままでは Chromium が PDF に Type3 フォントで埋め込みます。
そのため mdslides は、初回に太さ 400 と 700 の固定のフォントを `~/.cache/mdslides/fonts/` に作ります（約 11 MB）。
出力する HTML はこのフォントのファイルを参照するので、HTML を別の PC で開くと和文は游ゴシックで表示されます。PDF にはフォントが埋め込まれます。

## 同梱しているもの
- KaTeX 0.16.11（`src/mdslides/katex/`、MIT License。[LICENSE](src/mdslides/katex/LICENSE)）
