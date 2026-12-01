# Issue #1786: build-site.py が開いたままの `<textarea>`・`<svg>` の中の次の行の見える宣言を読まない（#1759 の後退 R1・R2）

#1759（PR #1782）で残した後退 R1・R2 のフォローアップ（`<!-- cruise-followup: #1632 -->`）。確認の Issue #1758・#1784 は閉じず、閉じるキーワードでは指さない。

作り直しの元: #1784

## 周の形

- cruise #1632 の子の周（不在。出所: `/dev-loop:cruise 1632 --absent` の起動（再開。2026-11-30T07:59Z。2026-12-01 に利用者の指示でフォローアップ 3 件を台帳に足した））。マージは親。
- 確かめた線: 直す線 = 既定／仕様の穴 = 推奨で決めて起票／マージ = 関門を通ればマージ／周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／実機確認: 線なし。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **design-system を patch で上げる**（0.9.1 → 0.9.2。不具合の修正）。マージ直前に上げ直すなら main の先端の版から patch で 1 つ。
- 並行の周: #1766（screen-spec）。触るファイルは重ならない。#1760（PR #1787）が足した `<pre>` の試料 4 つと変異 1 本は崩さない。
- 直し方: `Site.series()` の行の間で、ブラウザの読み方の状態（`_Carry`）を持ち越す——開いたままの `<textarea>`（閉じタグまで空行もまたぐ。段落・見出し・リストの項目の中で開いたものも）と、
  開いている外来の要素の積み上げ（`<title>`・`<desc>`・`<foreignObject>`・MathML の字句の要素も積む）。外来の要素は HTML に戻すタグと Markdown のブロックの境目で HTML に戻る入り口まで閉じ、
  外来の要素の直下（描かれない）の行は読まない。持ち越すだけでは、前の行の `<svg>` を `<p>` などが閉じる形で main（`86d1a31c`）が偶然正しく読んでいた形を壊したので（ブラウザの実測で見つけた）、閉じる側も入れた。

## 変更範囲

触る:

- `plugins/design-system/scripts/build-site.py` — `_BrowserTag`（外来の要素の積み上げ・HTML に戻すタグ・入り口・名前空間）・`_Carry`・`unclosed_comment`・`declare`・`Site.series()`・docstring の「守らないもの」
- `scripts/test-build-site.py` — `SERIES_CASES` と変異（#1759 の変異 1 本の壊す箇所の文字列を新しい本体に合わせた——意図は同じ）
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/handoff/SKILL.md` — 版の 2 行
- `docs/plans/issue-1786.md` — この計画

触らない:

- `references/outputs.md`（系列の宣言の読み方の細部を持たない）・`CLAUDE.md`・#1760 の `<pre>` の試料・段落の中の `<textarea>` でない中身が文字のタグ（中を外さない。残課題のまま）

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

プラグインの配布（main へのマージでカタログの版が進む）。公開サイトは変わらない。

## 周の大きさ

同じことを述べている箇所: 見えない行の決まりは docstring の「守らないもの」の 1 行。HTML に戻すタグ・入り口の名前の一覧は `_BrowserTag` の 1 箇所。種類 1 の HTML のブロックの名前は `HTML_BLOCK`（#1721 の変異が文字列で指す）と `HTML_BLOCK_TYPE1`・`TYPE1_END` の 3 箇所（前者を書き換えると #1721 の変異の文字列が壊れるので分けない）。試料は `test-build-site.py` の 1 箇所。

## 受入基準

不変条件: **`Site.series()` は、ガイドの `CLAUDE.md` を CommonMark で描いてブラウザで見たとき見える行の宣言だけを読む**（#1759 と同じ）。経路（入口）: `Site.series()` を呼ぶのは手で書く profile の頁（CLI の `build-site.py`・`--at`・MkDocs のフック）で、どれも同じ関数を通る——試料は `Site.series()` を直に呼ぶ `s_series`。

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | R1（`<div> <textarea>\n<script>\n<宣言>`）が `{'acme-ui': 'ui-v'}` になる（`0d5801ea` 以降の版——main `86d1a31c`——で `{}`、直した後に緑）。`SERIES_CASES` に足し、直しを外す変異で赤 | `s_series`・`test_mutations`（main の本体で `{}`——陽性対照） |
| A2 | R2（`<svg>\n<title> x\n\n<宣言>`）が `{'acme-ui': 'ui-v'}` になる（Issue の文言） | 下の「判断」——ブラウザでは見えないので、この形は `{}` のままにした |
| A3 | R4（`.lower()`・`.strip()`・最後の同名を探す、の変異が素通り）に試料を足し、その変異で赤 | `test_mutations`（3 本を `MUTATIONS` に足した） |
| A4 | #1759 の受入基準（A1・A2・A6 で足した試料）・#1721 の試料・#1760 の試料が全部緑のまま。既存の `MUTATIONS` も全部赤のまま | `s_series`・`test_mutations` |
| A5 | docstring の「守らないもの」が本体と食い違わない | 関門が読む |
| A6 | `check-all.py` が緑・版が 3 種類で 0.9.2 | `check-all.py`・`check-plugin-versions.py` |

- 判断（A2。仕様の穴として推奨で決めた——線 `仕様の穴 = 推奨で決めて起票`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`）: Issue の「どちらもブラウザでは宣言が見える」は R2 では誤り。
  pandoc（commonmark+raw_html）で描いた HTML をヘッドレスの Chrome で開くと、空行の後ろの段落の `<p>` は SVG の `<title>`（HTML に戻る入り口）の中に入り（DOM: `<svg><title> x <p>宣言</p></title></svg>`）、
  描かれない（テキストノードの矩形が 0 件・スクリーンショットに出ない）。#1759 の当て直しの oracle は祖先の `tagName` を大文字の `TITLE` とだけ比べていたので、SVG の `title`（小文字）の中を見えると数えていた。
  選択肢: (a) ブラウザに合わせて R2 の入力は `{}`（main と同じ）にし、R2 の仕組み（前の行の `<svg>` を持ち越して `<title>`・`<style>` を中身が文字と読まない）は `<svg>\n<style> x\n\n<宣言>`（main `{}`・直した後に読む・ブラウザで見える）で示す（推奨）、
  (b) Issue の文言どおり R2 の入力を読む（不変条件に反し、ブラウザで見えない宣言を読む）。推奨 (a) の理由: 不変条件は「見える行の宣言だけを読む」で、R2 の文言はその不変条件を測り損ねた oracle から来ている。
- 未証明: なし。
- 生成物: **なし**——`build-site.py` の出力（`build/design-system/`）はコミットしない。図・`SKILL.md` の測定値は触らない。
- プロパティテスト: なし（正は描いた HTML で、CI にブラウザも pandoc も無い——手元で生成した本文をブラウザに当てた差分の実測は下の「関門の進捗」と PR コメントに書く）
- 差分テスト: なし（振る舞いを変える修正）

## 未解決の判断・確認待ち

- A2（上の判断）——推奨 (a) で進めた。親が確認の Issue を立てるかを決める。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1786-series-carry-textarea-foreign`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1786`・起点 `86d1a31c`・base `origin/main`（`refs/remotes/origin/HEAD`）= `86d1a31ce570871d799ed11a294838b5f3488bd7`
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 交絡: 実験は 2 つ。(1) 試料ごとの陽性対照——同じ本文を e3f29597・main（86d1a31c）・直した本体に当てた。(2) ブラウザの oracle——pandoc（commonmark+raw_html）で描いた HTML を Chrome で開き、宣言の文字が描かれるか（テキストノードの矩形の幅と高さが 0 でない・HTML の `<textarea>` の値）で決めた。
  oracle の交絡の候補「innerText・祖先の `tagName` で見えるかを決めると、SVG の直下・SVG の `<title>` の中の文字を見えると数える」は、矩形で決める形に替えて潰した（R2 のスクリーンショットで陽性側も確かめた——`<textarea>` の R1 は描かれ、R2 は描かれない）。
  観測窓: 生成した本文 7200 件（2 つの生成器・seed 1〜12 と 21〜26）と、手で選んだ 48 件。生成器の断片の外の形は見ていない。

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| R2 の入力を読むか | 読まない（`{}`。上の判断） | ブラウザで見えない。Issue の文言は SVG の `title` を見えると数えた oracle から来ている |
| 持ち越しだけ入れるか、閉じる側（HTML に戻すタグ・ブロックの境目・入り口・外来の要素の直下を読まない）も入れるか | 閉じる側も入れた | 持ち越しだけでは、main が偶然正しく読んでいた形（前の行の `<svg>` を次の行の `<p>` が閉じた後ろの `<iframe>` など）をブラウザの実測で 10 件以上壊した。閉じる側を入れた後の実測は下 |
| ブラウザの実測で残る、main が正しくこの版が誤る形 | 残す（生成した本文 7200 件のうち 13 件。main の誤り 1633 件・この版 1013 件、この版が直した形 633 件） | どれも前からある「守らないもの」の形に当たる——段落・見出し・リストの項目の中の `<textarea>` でない中身が文字のタグ（中を外さない）の後ろの行を読む、SVG の `<title>` の中で開いた HTML の要素の閉じタグ、外来の要素の中の閉じタグが外の HTML の要素を閉じる形、空行の後ろに続く入り口の中の Markdown のブロック。main は持ち越しを持たないので、その形で偶然正しかった |
| `<textarea>` の閉じタグがコードの中でエスケープされる形 | 読まない（閉じタグを行の文字で探す） | 閉じタグがコードの中に在る `<textarea>` は書く人がまず書かない。docstring の「守らないもの」に書いた |
