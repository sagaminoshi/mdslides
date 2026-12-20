<!-- deck: mdslides の見本 -->
<!-- author: Your Name -->
<!-- date: 2027/01/01 -->
<!-- class: title -->

# mdslides の見本：<br>Markdown から 16:9 のスライドを作る

pandoc と Edge / Chrome で HTML と PDF を出力する

[Your Name 　2027 年 1 月 1 日]{.author}

<!-- 発表メモは HTML コメントで書く。PDF には出ない。 -->

---

<!-- class: divider -->
<!-- section: 書き方 -->

# 1．書き方

---

# 定理の囲みと数式

::: {.thm .def}
[定義（二値エントロピー関数）]{.name}  
$H_2(x) = -x\log_2 x-(1-x)\log_2(1-x)$
:::

::: {.thm}
[定理]{.name}  
囲みの見出しは `[…]{.name}` で書き，行末に空白 2 つを置いて改行する．
:::

- 文中の数式は $\langle s\rangle/m \le 1/2 + \sqrt{\cdot}$ のように書く
- 別行の数式は `$$ … $$` で書く

$$
\frac{\langle s\rangle}{m} = \frac{1}{2} + \sqrt{\frac{\ell}{m}\left(1-\frac{\ell}{m}\right)}
$$

---

# 表とコード

<!-- class: snug -->

| 項目 | 書き方 |
|---|---|
| スライドの区切り | 行頭の `---` |
| スライドのクラス | `<!-- class: snug -->` など |
| 章の名前（右上） | `<!-- section: 章の名前 -->` |

```python
import numpy as np

def satisfied(B, v, x):
    return int(np.sum((B @ x) % 2 == v))
```
