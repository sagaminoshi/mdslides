# mdslides
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

Markdown で書いた原稿から、16:9（1280×720 px）のスライドの PDF と HTML を作るコマンドラインツールです。数式の多い講演資料や技術報告を、LaTeX を使わずに Markdown で書きたい人に向けています。

## クイックスタート
[uv](https://docs.astral.sh/uv/)、[pandoc](https://pandoc.org/)、Edge か Chrome を入れておきます。

```
uv tool install git+https://github.com/sagaminoshi/mdslides
mdslides talk.md
```

talk.md と同じフォルダに talk.pdf と talk.html ができます。原稿の例は [examples/example.md](examples/example.md) にあります。

## 特徴
- `---` だけの行でスライドを区切る。コードブロックの中の `---` は区切りにしない
- 数式を KaTeX で表示する。KaTeX は同梱しているので、ネットにつながっていなくても使える
- HTML に CSS と画像を埋め込むので、HTML のファイル 1 つで開ける
- スライドの中身がフッターに重なるか右端からはみ出したページと、数式のエラーを報告する
- `default`、`beamer`、`report` の 3 つのテーマを選べる
- 発表メモを HTML のコメントで書ける。PDF には出ない

## 使い方
```
mdslides talk.md                                   # talk.pdf と talk.html を作る
mdslides talk.md --theme beamer -o talk_beamer.pdf # テーマと出力先を指定する
mdslides a.md b.md --png                           # 2 つの原稿を変換し、確認用の PNG も作る
```

| オプション | 内容 |
|---|---|
| `--theme 名前` | テーマを選ぶ（`default`、`beamer`、`report`）。省略すると `default` |
| `-o パス` | PDF の出力先。HTML は同じ名前で拡張子が `.html` のファイルになる。原稿が 1 つのときだけ使える |
| `--author 名前`、`--date 日付` | 原稿の `author`、`date` の代わりに使う |
| `--html-only` | HTML だけを作り、PDF は作らない |
| `--png` | スライド 1 枚ずつの PNG を `PDF の名前_png` フォルダに作る |

はみ出したページか数式のエラーがあると、そのページ番号が表示され、終了コードは 1 になります。このときも PDF は作られます。

Edge と Chrome が見つからない場合は、環境変数 `SLIDES_BROWSER` にブラウザの実行ファイルのパスを指定します。

## テーマと記法
設定ファイルはありません。テーマはコマンドの `--theme` で選び、資料の名前やスライドごとの見た目は原稿の中に HTML のコメントで書きます。

### テーマ
| テーマ | 見た目 |
|---|---|
| `default` | 白地に紺の見出し。右上に章の名前、下に資料の名前とページ番号を表示する |
| `beamer` | LaTeX の Beamer の標準の青。下に著者、資料の名前、日付とページ番号の 3 つの帯を表示する |
| `report` | 技術報告書の体裁。紺の見出しと罫線、章の扉、工程の図、枠で囲んだ強調を使える |

### 原稿の例
次の原稿は、表紙と本文の 2 枚のスライドになります。

```markdown
<!-- deck: 資料の名前 -->
<!-- author: 著者の名前 -->
<!-- date: 2027/01/01 -->
<!-- class: title -->

# 資料のタイトル

---

# スライドの見出し

- 箇条書き
- 文中の数式は $E = mc^2$ のように書く

<!-- 発表メモは HTML のコメントで書く。PDF には出ない -->
```

| 書き方 | 意味 |
|---|---|
| `<!-- deck: … -->`、`<!-- author: … -->`、`<!-- date: … -->` | 資料の名前、著者、日付。フッターに表示される |
| `<!-- class: … -->` | そのスライドの見た目を変える（次の表） |
| `<!-- section: … -->` | そのスライドから後の右上に章の名前を表示する（default テーマだけ） |
| `::: {.thm .def}`、`::: {.thm}` | 定義と定理の囲み。見出しは `[…]{.name}` で書き、行末に空白を 2 つ置いて改行する |

画像のパスは、原稿のファイルから見た相対パスで書きます。箇条書きは段落の直後に空行を入れずに始められ、入れ子の箇条書きは 2 文字下げて書きます。行の先頭から書いた `<svg>` の図は、そのまま HTML に出力されます。

### スライドのクラス
default テーマと beamer テーマでは、次のクラスを使えます。

| クラス | 使う場面 |
|---|---|
| `title` | 表紙 |
| `divider` | 章の扉 |
| `snug` | 中身が入りきらないとき。本文の文字を 22px にし、行間を狭める |
| `tight` | `snug` でも入りきらないとき |
| `dense` | 表の行が多くて入りきらないとき。表の文字を小さくし、行の高さを詰める |
| `loose` | 中身が少ないとき。文字と行間を広げる |
| `airy`、`airy2`、`airy3` | 余白が残るとき。文字の大きさは変えずに、行や囲みの間隔を広げる。数字が大きいほど広い |

<details>
<summary>report テーマで書くときの注意</summary>

report テーマは、Python-Markdown 向けに書いた原稿をそのまま変換できるように、pandoc の読み方を次のように変えています。

- HTML のブロックの中は、`<div class="cols" markdown="1">` のように `markdown="1"` を付けたときだけ Markdown として読みます。
- 画像だけの段落は図（`<figure>`）になりません。図に説明を付けるときは、`<figure>` と `<figcaption>` を直接書きます。
- 行頭の `(a)` や `a.` は、番号付きの箇条書きになりません。

</details>

<details>
<summary>beamer テーマの和文フォント</summary>

beamer テーマは和文を Noto Sans JP で表示します。Noto Sans JP がない場合は游ゴシックで表示されます。

Windows の Noto Sans JP は太さを変えられる可変フォントで、そのまま使うと Chrome と Edge は PDF に Type3 フォントとして埋め込みます。これを避けるため、mdslides は最初に実行したときに、太さ 400 と 700 のフォントのファイルを `~/.cache/mdslides/fonts/` に作ります（約 11 MB）。

HTML はこのフォントのファイルを参照するので、別の PC で開くと和文は游ゴシックで表示されます。PDF にはフォントが埋め込まれるので、どの PC でも同じに表示されます。

</details>

## 開発
```
git clone https://github.com/sagaminoshi/mdslides
cd mdslides
uv run pytest
uv run mdslides examples/example.md
```

テストは原稿の分割と pandoc に渡す前の変換だけを確かめ、pandoc とブラウザは使いません。バグの報告や提案は Issue で受け付けています。

<details>
<summary>動作に必要なもの</summary>

- Python 3.10 以降（uv が用意する）
- pandoc。PATH を通しておく
- Microsoft Edge か Google Chrome。決まった場所と PATH から探す
- Python のパッケージ：fonttools（beamer テーマのフォントを作る）、Pillow（`--png` の画像を切り分ける）。uv が入れる

</details>

## ライセンス
mdslides のコードと CSS は [MIT License](LICENSE) です。同梱している KaTeX 0.16.11 には、次のライセンスが適用されます。

| ファイル | ライセンス |
|---|---|
| JS と CSS（`src/mdslides/katex/`） | MIT License（[LICENSE](src/mdslides/katex/LICENSE)） |
| フォント（`src/mdslides/katex/fonts/`） | SIL Open Font License 1.1（[OFL.txt](src/mdslides/katex/fonts/OFL.txt)） |
