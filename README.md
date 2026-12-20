# mdslides
Markdown で書いた原稿から、16:9（1280×720 px）のスライドの PDF と HTML を作るツールです。数式は KaTeX で表示し、PDF は Edge か Chrome の印刷機能で作ります。

## 必要なもの
- Python 3.10 以降と [uv](https://docs.astral.sh/uv/)
- [pandoc](https://pandoc.org/)（PATH を通しておく）
- Microsoft Edge か Google Chrome
- Noto Sans JP（beamer テーマだけで使う。ない場合、和文は游ゴシックで表示される）

## インストール
```
uv tool install git+https://github.com/sagaminoshi/mdslides
```

インストールせずに試す場合は、このリポジトリをクローンし、リポジトリのフォルダで次のコマンドを実行します。

```
uv run mdslides examples/example.md
```

## 使い方
```
mdslides talk.md
```

talk.md と同じフォルダに talk.pdf と talk.html ができます。HTML には CSS と画像が埋め込まれるので、HTML のファイル 1 つで開けます。

ほかの使い方の例です。

```
mdslides talk.md --theme beamer -o talk_beamer.pdf
mdslides a.md b.md --png
```

| オプション | 内容 |
|---|---|
| `--theme 名前` | テーマを選ぶ（`default`、`beamer`、`report`）。省略すると `default` |
| `-o パス` | PDF の出力先。HTML は同じ名前で拡張子が `.html` のファイルになる。原稿が 1 つのときだけ使える |
| `--author 名前`、`--date 日付` | 原稿の `author`、`date` の代わりに使う |
| `--html-only` | HTML だけを作り、PDF は作らない |
| `--png` | 確認用に、スライド 1 枚ずつの PNG を `PDF の名前_png` フォルダに作る |

Edge と Chrome が見つからない場合は、環境変数 `SLIDES_BROWSER` にブラウザの実行ファイルのパスを指定します。

スライドの中身がフッターに重なるか右端からはみ出した場合と、数式にエラーがある場合は、そのページ番号が表示されます。このときも PDF は作られますが、終了コードは 1 になります。

## テーマ
| テーマ | 見た目 |
|---|---|
| `default` | 白地に紺の見出し。右上に章の名前、下に資料の名前とページ番号を表示する |
| `beamer` | LaTeX の Beamer の標準の青。下に著者、資料の名前、日付とページ番号の 3 つの帯を表示する |
| `report` | 技術報告書の体裁。紺の見出しと罫線、章の扉、工程の図、枠で囲んだ強調を使える |

## 原稿の書き方
次の原稿は、表紙と本文の 2 枚のスライドになります。ほかの書き方の例は [examples/example.md](examples/example.md) にあります。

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

- スライドは `---` だけの行で区切ります。コードブロックの中の `---` は区切りになりません。
- `deck`、`author`、`date` に書いた資料の名前、著者、日付は、フッターに表示されます。
- 画像のパスは、原稿のファイルから見た相対パスで書きます。
- 箇条書きは、段落の直後に空行を入れずに始められます。入れ子の箇条書きは 2 文字下げて書きます。
- 行の先頭から書いた `<svg>` の図は、そのまま HTML に出力されます。

### スライドのクラス
スライドの中に `<!-- class: snug -->` のように書くと、そのスライドの見た目を変えられます。default テーマと beamer テーマでは、次のクラスを使えます。

| クラス | 使う場面 |
|---|---|
| `title` | 表紙 |
| `divider` | 章の扉 |
| `snug` | 中身が入りきらないとき。本文の文字を 22px にし、行間を狭める |
| `tight` | `snug` でも入りきらないとき |
| `dense` | 表の行が多くて入りきらないとき。表の文字を小さくし、行の高さを詰める |
| `loose` | 中身が少ないとき。文字と行間を広げる |
| `airy`、`airy2`、`airy3` | 余白が残るとき。文字の大きさは変えずに、行や囲みの間隔を広げる。数字が大きいほど広い |

default テーマでは、`<!-- section: 章の名前 -->` と書くと、そのスライドから後のスライドの右上に章の名前が表示されます。

### 定義と定理の囲み
定義は `::: {.thm .def}`、定理は `::: {.thm}` で囲みます。囲みの見出しは `[…]{.name}` で書き、行末に空白を 2 つ置いて改行します。

```markdown
::: {.thm .def}
[定義 1]{.name}  
$H_2(x) = -x\log_2 x-(1-x)\log_2(1-x)$
:::
```

### report テーマで書くときの注意
report テーマは、Python-Markdown 向けに書いた原稿をそのまま変換できるように、pandoc の読み方を次のように変えています。

- HTML のブロックの中は、`<div class="cols" markdown="1">` のように `markdown="1"` を付けたときだけ Markdown として読みます。
- 画像だけの段落は図（`<figure>`）になりません。図に説明を付けるときは、`<figure>` と `<figcaption>` を直接書きます。
- 行頭の `(a)` や `a.` は、番号付きの箇条書きになりません。

## beamer テーマの和文フォント
Windows の Noto Sans JP は太さを変えられる可変フォントで、そのまま使うと Chrome と Edge は PDF に Type3 フォントとして埋め込みます。これを避けるため、mdslides は最初に実行したときに、太さ 400 と 700 のフォントのファイルを `~/.cache/mdslides/fonts/` に作ります（約 11 MB）。

HTML はこのフォントのファイルを参照するので、別の PC で開くと和文は游ゴシックで表示されます。PDF にはフォントが埋め込まれるので、どの PC でも同じに表示されます。

## ライセンス
mdslides のコードと CSS は MIT License です（[LICENSE](LICENSE)）。同梱している KaTeX 0.16.11 には、次のライセンスが適用されます。

| ファイル | ライセンス |
|---|---|
| JS と CSS（`src/mdslides/katex/`） | MIT License（[LICENSE](src/mdslides/katex/LICENSE)） |
| フォント（`src/mdslides/katex/fonts/`） | SIL Open Font License 1.1（[OFL.txt](src/mdslides/katex/fonts/OFL.txt)） |
