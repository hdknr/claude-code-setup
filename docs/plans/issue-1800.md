# Issue #1800: build-site.py が noembed・noscript の中で開いた要素・リンク先の <…>・template の中を誤る（#1786 の後退 RF1・F5・F7）

#1786（PR #1797）で残した後退 RF1・F5・F7 と試料の穴 RF2 のフォローアップ（`<!-- cruise-followup: #1632 -->`）。確認の Issue #1799・#1798 は閉じず、閉じるキーワードでは指さない（`Refs` のみ）。

作り直しの元: #1799

## 周の形

- cruise #1851 の子の周（**不在の周**。出所: `/dev-loop:cruise 1851 --absent` の起動・2026-12-04T00:31Z。台帳の確かめた線は利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））。マージは親。
- 確かめた線: 直す線 = 既定／仕様の穴 = 推奨で決めて起票／マージ = 関門を通ればマージ／周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／実機確認: 線なし。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **design-system を patch で上げる**（0.9.2 → 0.9.3。不具合の修正）。マージ直前に上げ直すなら main の先端の版から patch で 1 つ。
- 並行の周: #1847（screen-spec の build-mock）・#1850（依存の取得経路の設定）・#1832（dev-loop の readiness）。触るファイルは design-system と `scripts/test-build-site.py` だけで重ならない。同じ名前を足すもの: `.claude-plugin/marketplace.json` の版の行（プラグインが違うので行は別）。
- 直し方（下の「判断」の推奨で決めた値を含む）:
  1. RF1・F7: `<noembed>`・`<noscript>`・`<template>`（外来の要素の外）を開いたら、同じ名前の閉じタグまでを描かれない範囲として、行の間で持ち越す（開いたままの `<textarea>`・`<xmp>` と同じ持ち越しの仕組みで、中の行の宣言を読まない）。中では外来の要素・`<textarea>`・`<xmp>`・コメントを開かない。閉じた行の残りは今までの `<textarea>` を閉じた行と同じ読み方。
  2. F5: 段落の中のリンク（`[…](<…>)`。角括弧のリンク先と、任意の題）のリンク先の `<…>` をタグと読まない。
  3. RF2: `</xmpx>`・`</XMP>`・`<PLAINTEXT>`・`</xmp> <xmp>` の試料と、それで赤になる変異を足す。
  4. A3 のための直し（下の「A3 の測り方と結果」）: 段落・見出し・リストの項目の中で開いた `<textarea>` でない中身が文字のタグ（`<script>`・`<style>`・`<iframe>`・`<title>`・`<noframes>`。今までは `muted`——中を外さない）も、1 の描かれない範囲と同じに閉じタグまで持ち越す。
     `muted` の仕組みはこれで使われなくなるので外す（コメントを閉じた行の残りで開いたものも持ち越す）。

## 変更範囲

触る:

- `plugins/design-system/scripts/build-site.py` — `_BrowserTag`（描かれない範囲のタグ）・`_Carry`（`muted` を外す）・`unclosed_comment`（描かれない範囲の開き・リンク先・段落の中の中身が文字のタグ）・`Site.series()`（描かれない範囲の持ち越し・コメントを閉じた行の残り）・docstring の「守らないもの」
- `scripts/test-build-site.py` — `SERIES_CASES` と `MUTATIONS`
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/handoff/SKILL.md` — 版の 2 行
- `docs/plans/issue-1800.md` — この計画

触らない:

- `references/outputs.md`（系列の宣言の読み方の細部を持たない）・`CLAUDE.md`・宣言の置き場所の形を変える／描いた HTML を `html.parser` で読む根本の手当て（Issue の「出所」のとおり別に決める）・リンクの参照の定義（`[a]: <svg>`）のリンク先（Issue に無い）

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

プラグインの配布（main へのマージでカタログの版が進む。`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。公開サイトは変わらない。

## 周の大きさ

同じことを述べている箇所: 見えない行の決まりは docstring の「守らないもの」の 1 行（1 箇所）。描かれない範囲のタグの名前は `_BrowserTag` の 1 箇所。試料は `test-build-site.py` の 1 箇所。分けない（1 箇所ずつ）。

## 受入基準

不変条件 I: **`Site.series()` は、ガイドの `CLAUDE.md` を CommonMark で描いてブラウザで見たとき見える行の宣言だけを読む**（#1759・#1786 と同じ）。
経路（入口）: `Site.series()` を呼ぶのは手で書く profile の頁（CLI の `build-site.py`・`--at`・MkDocs のフック）で、どれも同じ関数を通る——試料は `Site.series()` を直に呼ぶ `s_series`、頁を作る経路は `s_profiles`。
読み方の入口（`Site.series()` の中で宣言の見え方を変える経路）: 段落の読み方（`HTML_TAG`）・HTML のブロックの読み方（`BROWSER_TAG`。種類 1・6 とリストの項目・引用の中身）・種類 7 の HTML のブロック・コメントを閉じた行の残り・文字のままの `<!--` の後ろ・行をまたぐタグを閉じた行の残り・持ち越した `<textarea>`／`<xmp>` を閉じた行の残り・段落の中で開いた中身が文字のタグ（`muted`）の中。

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | Issue の入力（RF1: `<noembed>\n<xmp>\n<!--\n<宣言>` → `{}`・`<noembed> <svg>\n</noembed>\n<宣言>` → 読む。F5: `[a](<svg>)\n<宣言>` → 読む。F7: `<template> <textarea>\n<noframes>\n<宣言>` → `{}`）が直した版でブラウザと同じ結果になる（#1797 のマージの版——周の base `33b8643e` で赤・直した後に緑）。`SERIES_CASES` に足し、直しを外す変異で赤 | `s_series`・`test_mutations`・ブラウザの oracle（base で赤——陽性対照） |
| A2 | RF2 の試料（`</xmpx>`・`</XMP>`・`<PLAINTEXT>`・`</xmp> <xmp>`）を足し、#1797 の当て直しで素通りした形の変異（閉じタグの語の境目・大文字小文字・`<PLAINTEXT>` の名前の小文字化・閉じた後に開き直す）で赤 | `test_mutations` |
| A3 | ブラウザを oracle にした生成器（「見える」は `Range.getClientRects()` と `<textarea>` の値で決める）で直す前の版（周の base）と比べ、新しい後退が無い | 手元の oracle（pandoc commonmark+raw_html＋headless Chrome）。CI では回せない——結果を PR に貼る |
| A4 | #1786・#1759・#1760・#1721 の試料（`SERIES_CASES` と `s_profiles` などの既存の試料）が全部緑のまま。既存の `MUTATIONS` も全部赤のまま | `test-build-site.py`（`check-all.py`） |
| A5 | docstring の「守らないもの」が本体と食い違わない | 関門が読む |
| A6 | `check-all.py` が緑・版が 3 種類で 0.9.3 | `check-all.py`・`check-plugin-versions.py` |

- 未証明: なし（A3 は手元でブラウザを動かせるので証明できる。CI に置けないだけ）。
- 生成物: なし（`build-site.py` の出力はガイドの側で作る生成物で、このリポジトリに生成物として置いていない。図・`SKILL.md` の測定値は触らない）。
- 差分テスト: なし（振る舞いを変える周——読み方の誤りを直す。「振る舞いを変えない」を受入基準に含まない）。
- プロパティテスト: なし（不変条件 I は入力の空間が広いが、oracle がブラウザで CI に置けない——A3 の生成器での比較を手元で回して PR に貼る。`SERIES_CASES` は固定の例）。

### 判断（仕様の穴。線 `仕様の穴 = 推奨で決めて起票` で推奨により決めた）

- 穴: Issue の直し方 1（RF1）は「`<noembed>`・`<noscript>` の中を、閉じタグまで外来の要素も `<textarea>`・`<xmp>` も数えない（`muted` と同じ扱い）にし、中の行は今までどおり読む」だが、
  そうすると #1786 の試料 2 つ（`<noembed> <math>\n<宣言>`・`<noscript>\n<math>\n<宣言>`。どちらも `{}` が期待）が宣言を読むようになり、受入基準「#1786 の試料はすべて緑のまま」と「ブラウザと同じ結果」に反する。
  ブラウザの oracle（下の実験）では、この 2 つの宣言は `<noembed>`・`<noscript>` の中で描かれない（見えない）。
- 選択肢: (a) `<noembed>`・`<noscript>` の中を閉じタグまで描かれない範囲として、中の行の宣言を読まない（`<template>` と同じ扱い）／(b) Issue の文言どおり中の行は読む（#1786 の試料 2 つが赤になり、ブラウザと食い違う）。
- 決めた値: **(a)**。理由: 受入基準（ブラウザと同じ・#1786 の試料が緑のまま）を両方満たすのは (a) だけ。文言の「中の行は今までどおり読む」は、受入基準より弱い直し方の提案で、受入基準を変えない。
- 確認の Issue: #1855（起票した。閉じない）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1800-build-site-noembed-template-link`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1800`・起点 `33b8643e`・base は参照 `origin/main` を解決した `33b8643ebe12812e32db995655955c2dc65ef4d0`
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 関門: 1 パス目を起こした（2026-12-04T01:58Z）——Verifier の報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1800-verifier-1-20261204T015826Z.md`・/code-review の報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1800-code-review-1-20261204T015826Z.md`。終点 `c407b010`
- 交絡を潰した手順: oracle の陽性対照——Issue の入力 9 件を main（`86d1a31c`）と base（`33b8643e`）に当て、Issue の言う「main が正しく base が誤る」6 件がそのとおり出た（RF1 の 4 形・F5・F7）。#1786 の試料 2 つは、ブラウザで見えない（main は読み、base は読まない）。

## 既知の限界・決着済みの論点

### 関門の指摘の採否

| パス | 指摘 | 振り分け | 採否と理由 |
| --- | --- | --- | --- |
| Verifier 1 | 入れ子の `<template>` を読む（docstring に無い） | 捨てる | docstring の「守らないもの」に「入れ子の `<template>`」がある（指摘の前提が誤り）。base も同じ |
| Verifier 1 | 属性つきの閉じタグ `</noembed foo>` を閉じと読む | 記録だけ（docstring に足した） | ブラウザ（oracle）では段落の中で閉じない。base も同じ形（`<xmp>` の持ち越し）。docstring の「守らないもの」に足した |
| Verifier 1 | 題 `'t'`・`(t)` の試料が無く、壊す変異が素通り | 直す | 試料 2 件と変異 2 本を足した（どちらも赤になる） |
| Verifier 1 | A3 の生成器の語彙が狭い | 直す | 断片を足して当て直した（上の「A3 の測り方と結果」） |
| /code-review 1 | `"[" in line[:i]` がリンクを開かない `[`（エスケープ・コード・閉じた括弧・閉じたリンク・属性の中）でも働き、`<svg>` を外す（後退 5 形） | 直す | 同じ行でまだ閉じていない `[` を数える（エスケープ・コード・タグの中は読み飛ばした後）。5 形の試料と変異 3 本を足した。陽性対照: 5 形は `c407b010` で赤・直した後に緑 |
| /code-review 1 | A3 の生成器が上の後退を作れない | 直す | 断片を足して当て直した |
| /code-review 1 | HTML のブロックの中でコメントを閉じた行の残りで開いた `<script>` などを持ち越さない | 記録だけ（docstring に足した） | base も同じ（後退でない）。docstring の「コメントを閉じた行の残りで開いたものも持ち越す」を「段落の中で」に直し、「守らないもの」に足した |
| /code-review 1 | コメントを閉じた行の残りで開いた `<textarea>` を持ち越さない | 記録だけ（docstring に足した） | base も同じ（後退でない） |
| /code-review 1 | docstring の「守らないもの」に段落の中の `<script>` などの閉じタグのエスケープと `<template>` の中のコメントが無い | 直す | 足した |
| /code-review 1 | `rest_carry.textarea` が空でも `since` を上書きする・文字のままの `<!--` の後ろで開いたときに `since` を書かない | 直す | 条件に `rest_carry.textarea and` を足し、ループの後で `since` を書く |


| 論点 | 決着 | 理由 |
| --- | --- | --- |
| RF1 の直し方（Issue の文言の「中の行は今までどおり読む」） | 採らない——閉じタグまで描かれない範囲として読まない | 上の「判断」。文言どおりでは #1786 の試料 2 つが赤になり、ブラウザとも食い違う |
| `<template>` の中の `<textarea>`・コメントの中の `</template>` | 閉じタグの位置は文字の並びで探す（中の要素の中の `</template>` でも閉じる） | まれな書き方。docstring の「守らないもの」に書く |
| リンクの参照の定義（`[a]: <svg>`）のリンク先 | 直さない | Issue に無い。docstring の「守らないもの」に残る |
| `Site.series()` を手書きの近似で読む作り | 変えない | Issue の「出所」——design-system の決まりを変える判断で、別に決める |
| リンク先の後ろに空白を置いた題の無いリンク（`[a](<svg> )`） | リンクと読まない（`<svg>` はタグ） | oracle の pandoc（commonmark+raw_html 3.11）がリンクと読まない。CommonMark の仕様ではリンクだが、ここは oracle に合わせる（コードのコメントに書いた） |
| 段落の中の `<script>` などを `muted`（中を外さない）のまま残す | 採らない——描かれない範囲として持ち越す（直し方 4） | F5 を直すと、`[a](<svg>)` を `<svg>` と読み違えていたおかげで当たっていた入力 14 件（どれも段落の中の `<script>`・`<title>`・`<iframe>` の後ろの宣言）が外れた（A3 の後退）。直し方 4 で 13 件が消え、全体の食い違いも 271 → 25 件に減った |
| `<template>` の中で開いた `<iframe>` などの中の `</template>`（生成器の g2680） | 直さない——docstring の「守らないもの」（`<template>` の中の要素の中の `</template>`） | `<template>` の中のタグを読む（中身が文字のタグ・コメント・入れ子）のは別の近似が要る。A3 に 1 件残る（下の「A3 の測り方と結果」） |

### A3 の測り方と結果

- oracle: `/private/tmp/claude-503/s/168941627828/scratchpad/o1800/oracle.py`（pandoc 3.11 の `commonmark+raw_html --wrap=preserve` で描き、headless Chrome の iframe に書いて、宣言の文字の `Range.getClientRects()` の幅と高さが 0 でないか、描かれた `<textarea>` の値に含むかで「見える」を決める）。固定の 9 件と、断片を並べて作る 3000 件（seed 1800）。
- 交絡を潰した手順: pandoc が段落を折り返すと宣言の文字が改行で割れ、見えるのに見えないと出た（最初の回で 28 件の後退のうち 14 件がこれ）。`--wrap=preserve` にしてから比べた。ハーネスの `<script>` の中の JSON の `<!--` と `<script` がスクリプトの読み方を変えて結果が空になった回は、`<` を `\u003c` にして直した。
- 結果（直し方 4 の後）: 周の base `33b8643e` の食い違い 744 件 → この周 25 件。base で当たっていてこの周で外れた入力（新しい後退）1 件（g2680: `1. <template> <iframe> </div>` で始まり、`<iframe>` の中の `</template>` で閉じたと読む。上の表の最後の行）。base で外れていてこの周で当たった入力 720 件。
- 直し方 4 の前は、新しい後退 14 件（13 件は段落の中の中身が文字のタグ、1 件は g2680）。
- 別の seed（7・2000 件）でも当てた: base の食い違い 480 件 → この周 12 件。新しい後退 3 件、base で外れていてこの周で当たった入力 471 件。3 件はどれも、この周が触っていないブロックの読み方の近似で、base は宣言の行を描かれない範囲と読まなかったので当たっていた:
  - g786・g1581（ブラウザで見える）: 引用の中身の HTML のブロック（`> </xmpx>`・`> </noframes> …`）の次の 4 文字字下げの行は字下げのコード（pandoc）だが、段落の続きと読む（`<noscript>`・`<style>` を開く）。同じ形で `<svg>` を置いた入力（`> </xmpx>\n    <svg>\n<宣言>`）は base もこの周も読まない（両方外れる）——docstring の「守らないもの」の「引用とリストの入れ子・ここに挙げたほかの段落の切れ方」。
  - g489（ブラウザで見えない）: 行頭の `</script>` だけの行を pandoc は HTML のブロックにする（CommonMark 0.31 の種類 7 は `script` を除くので段落）。段落と読んでリンク先の `<svg>` を外した（base は `<svg>` と読み違えて当たっていた）。
- **1 パス目の後に当て直した結果**（生成器の断片に `\[`・`` `[` ``・`[x]`・`]`・`](<svg>)`・属性の中の `[`・題つきのリンク・`</noembed foo>` を足した——/code-review 1 パス目の指摘 2。断片が変わったので入力の並びも変わる）:
  seed 1800（3009 件）: base の食い違い 723 件 → この周 24 件、新しい後退 5 件、新しく当たった入力 704 件。seed 7（2009 件）: 497 件 → 15 件、新しい後退 3 件、新しく当たった入力 485 件。後退 8 件の内訳:
  - pandoc が行頭の `</script>`・`</style>`・`</textarea>` だけの行を HTML のブロックにする（CommonMark 0.31 の種類 7 は除く）ので、後ろの `[a](<svg>…)` が生の HTML になる（4 件: g1998・g478・g518・g1216）。この周は段落と読んでリンク先を外す。
  - 段落の中の属性つきの閉じタグ `</noembed foo>` を CommonMark は文字にする（閉じない）が、閉じと読む（2 件: g716・g855）。docstring の「守らないもの」に足した。base は `<noembed>` を読まなかったので当たっていた。
  - ブロックの読み方の近似（HTML のブロックの中の `# ` の行を見出しと読む・引用の中身の HTML のブロックの後ろの字下げの行を段落の続きと読む）（2 件: g634・g310）。
- **A3 の判定（1 パス目の前）: 満たさない**（2 つの seed の 5009 件で、新しい後退 4 件・新しく当たった入力 1191 件。後退 4 件はどれも docstring の「守らないもの」に挙げた近似か、oracle（pandoc）と CommonMark の食い違い）。
  直すには `<template>` の中のタグの読み方と、引用の中身の HTML のブロックの後ろの字下げの読み方を足す要がある——この Issue の範囲の外（「`Site.series()` を手書きの近似で読む作り」は変えない）。マージ前の判断に回す（推奨: マージする。理由は PR コメント）。

```dev-loop-gates
周の base: 33b8643ebe12812e32db995655955c2dc65ef4d0
```

## 経験の還元（手順 8）

- この周の起票: 1 件
- 起票: #1855（要確認——`<noembed>`・`<noscript>` の中の行を読まない。仕様の穴を推奨で決めた確認の Issue）
