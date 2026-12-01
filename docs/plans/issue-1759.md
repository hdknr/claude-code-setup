# Issue #1759: build-site.py が行の途中で開く `<iframe>` などの中の `<!--` で見える宣言を読まない（#1721 の後退）

#1721（PR #1755）で残した後退のフォローアップ（`<!-- cruise-followup: #1632 -->`）。確認の Issue #1757 は閉じるキーワードでは指さない。

作り直しの元: #1757

## 周の形

- cruise #1632 の子の周（不在。出所: `/dev-loop:cruise 1632 --absent` の起動（再開。2026-11-30T07:59Z。2026-12-01 に利用者の指示でフォローアップ 3 件を台帳に足した））。マージは親。
- 確かめた線: 直す線 = 既定／仕様の穴 = 推奨で決めて起票／マージ = 関門を通ればマージ／周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／実機確認: 線なし。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **design-system を patch で上げる**（0.9.0 → 0.9.1。不具合の修正）。マージ直前に上げ直すなら main の先端の版から patch で 1 つ。
- 並行の周: #1766（screen-spec）。触るファイルは重ならない。#1760（同じ `SERIES_CASES` に pre の試料を足す）はこの周のマージの後——この周は pre の試料を足さない。
- 直し方: Issue の直し方のとおり、HTML のブロックの中のタグをブラウザの読み方で読むとき（`BROWSER_TAG`）、`<!--` より前に中身が文字のタグ（`script|style|textarea|iframe|title|noframes`）が開いて閉じていなければ、その `<!--` を開かない。
  実装は `unclosed_comment` の中で、中身が文字のタグを読んだら同じ行の閉じタグ（`</名前` の後ろが空白・`/`・`>`・行末）まで飛ばし、無ければ行の残りは文字として読み終える。仕様の穴ではない（正は描いた HTML）。

## 変更範囲

触る:

- `plugins/design-system/scripts/build-site.py` — `_BrowserTag`（中身が文字のタグの名前・外来の要素）・`unclosed_comment`・`Site.series()` の行頭の中身が文字の HTML のブロックの判定（1 パス目の指摘対応で広げた——下の A6）・docstring の「守らないもの」
- `scripts/test-build-site.py` — `SERIES_CASES` と変異
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/handoff/SKILL.md` — 版の 2 行
- `docs/plans/issue-1759.md` — この計画

触らない:

- 段落の読み方（`HTML_TAG`）・`references/outputs.md`・`CLAUDE.md`・pre の試料（#1760）・`xmp` などほかの中身が文字の要素（残課題）

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

プラグインの配布（main へのマージでカタログの版が進む）。公開サイトは変わらない。

## 周の大きさ

同じことを述べている箇所: 中身が文字のタグの一覧は `Site.series()` の行頭の判定の正規表現と、この周で足す `_BrowserTag` の一覧の 2 箇所（行頭の判定の正規表現は #1721 の変異が文字列で指しているので書き換えない——分けない理由）。見えない行の決まりは docstring の「守らないもの」の 1 行。試料は `test-build-site.py` の 1 箇所。

## 受入基準

不変条件: **`Site.series()` は、ガイドの `CLAUDE.md` を CommonMark で描いてブラウザで見たとき見える行の宣言だけを読む**。経路（入口）: `Site.series()` を呼ぶのは手で書く profile の頁（CLI の `build-site.py`・`--at`・MkDocs のフック）で、どれも同じ関数を通る——試料は `Site.series()` を直に呼ぶ `s_series`。

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | Issue の入力——`<div> <iframe>`・`<p><iframe>`・`<div> <title>`・`<div> <noframes>`・`<div> <textarea>`・`<p><script>`・`<div> <style>`・`<div> <TITLE>`・`<div> <iframe src=x>`・`<div> <textarea> a -->` のそれぞれの後ろに ` <!--\n</閉じタグ>\nprofile のタグ: acme-ui ui-v\n`——が `{'acme-ui': 'ui-v'}` になる（直す前 `e3f29597` で `{}`、直した後に緑）。行頭の `<TITLE>`・`<iframe src=x>`・`<textarea> a -->` の形も読むまま | `s_series`（直す前の本体で `{}`——陽性対照） |
| A2 | A1 の試料を `SERIES_CASES` に足し、直しを外す変異で `s_series` が赤になる | `test_mutations` |
| A3 | 後退しない: `SERIES_CASES` の既存の試料（#1720 の N2c・R1・R2 と、#1721 の関門で直した形）が全部緑のまま。この直しが触る形——同じ行で中身が文字のタグを閉じた後ろの `<!--`・閉じタグの後ろで開き直す `<!--`・中身が文字でないよく似た名前のタグ（`<iframex>`）・閉じタグだけ（`</iframe>`）・コメントの中の `<iframe>`——は今までどおり `{}` | `s_series` |
| A4 | docstring の「守らないもの」が本体と食い違わない（行をまたいで開いたままの中身が文字のタグの中を書く） | 関門が読む |
| A5 | `check-all.py` が緑・版が 3 種類で 0.9.1 | `check-all.py`・`check-plugin-versions.py` |
| A6 | （1 パス目の指摘対応で足した。CR1-1・CR1-2 の直しが広げた範囲）`<textarea>` のほかの中身が文字のタグの中（閉じタグまで。HTML のブロックの終わりまで探す）の行は読まない——行頭で開いても行の途中で開いても同じ（`<script>\n<宣言>\n</script>`・`<div> <iframe> <!--\n<宣言>\n</iframe>` は `{}`、`<textarea>` の中の行は読む）。`<svg>`・`<math>` を同じ行で開いた後ろの `<title>`・`<style>` は中身が文字でない（`<svg/>`・`</svg>` の後ろは中身が文字） | `s_series`（直しを外す変異で赤） |

- 未証明: なし。
- 生成物: **なし**——`build-site.py` の出力（`build/design-system/`）はコミットしない。図・`SKILL.md` の測定値は触らない。
- プロパティテスト: なし（正は描いた HTML で、CI にブラウザも pandoc も無い——試料は Issue が名指した形と、直しの分岐ごとの形から選んだ）
- 差分テスト: なし（振る舞いを変える修正）

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1759-series-raw-text-comment`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1759`・起点 `e3f29597`・base `origin/main`（`refs/remotes/origin/HEAD`）= `e3f2959779c983539884536274615a0c7a02f253`
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 交絡: 実験は直す前の本体（`e3f29597`）と main（`4e2d6a4b`）で同じ試料を走らせた陽性対照だけ
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1759-verifier-1-20261201T000631Z.md`）と `/code-review`（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1759-code-review-1-20261201T000631Z.md`）を `5e216afb` に当てる（起動済み・結果待ち）
- 1 パス目の指摘対応の起点: `5e216afb8e80a709ee684f14cfd47fddd058d37b`

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 行頭で始まる中身が文字の HTML のブロックを、行の途中と同じ読み方（`BROWSER_TAG` と中身が文字のタグ）に揃えるか | 1 パス目の指摘対応で揃えた（行頭の判定の正規表現を外し、#1721 の行頭の判定の変異 4 本も外した。A6） | 実装の前は揃えないと決めた（4000 件の生成した本文で 41〜55 件が違い、向きはどちらもあった）。CR1-2 の直し（中身が文字のタグの中の行を外す）の後は 869〜891 件が違い、ほとんどが行頭の `<script>`・`<iframe>` などの中の行の宣言を読むか外すか——ブラウザでは見えないので、揃えたほうが描いた HTML に近い。残すと同じ要素が行頭か行の途中かで違う読み方になり、残した判定を落とす試料はブラウザと食い違う期待値になる |
| HTML のブロックの行の途中で行をまたいで開く中身が文字のタグ（`<div> <iframe title="a\nb"> <!--\n</iframe>\n<宣言>`）の中の `<!--` | 1 パス目の指摘対応で直した（閉じタグを後ろの行に探すようにしたので、同じ仕組みで直った） | 実装の前は直さないと決めた |
| 行の終わりまでに閉じない中身が文字のタグの後ろの行 | 1 パス目の CR1-2 で決着を変えた——`<textarea>` のほかは HTML のブロックの中の閉じタグまでを見えない行として外す。ブロックの外（空行の後ろ）へは持ち越さない（行をまたぐタグと同じ範囲。docstring の「守らないもの」） | 1 パス目の前の理由（「`<textarea>` の中の見える行まで外れる」）は CR1-6 のとおり成り立たなかった——持ち越すのは `<textarea>` 以外だけにすれば済む |

### 採否の表（1 パス目）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1-1 | `RAW_TEXT` に `xmp`・`noembed`・`noscript`・`plaintext` が無く、`<div> <xmp> <!--\n</xmp>\n<宣言>` を読まない | 示せる——起点 `5e216afb` と直す前 `e3f29597` で `{}`、`4e2d6a4b` は読む（#1721 の後退の残り。この周の後退ではない） | 無し（A1 の名指しの外・A3 の後退でない） | 残課題 |
| V1-2 | HTML のブロックの行のバッククォート・バックスラッシュを段落の読み方で扱い、`` <div> `<iframe>` <!-- `` を読まない | 示せる——`5e216afb`・`e3f29597` で `{}`、`4e2d6a4b` は読む（#1721 の後退の残り） | 無し | 残課題 |
| CR1-1 | SVG・MathML の中の `<title>`・`<style>` を中身が文字と読み、`<div> <svg><title> <!--\n<宣言>\n-->` を読むようになった | 示せる——`5e216afb` は読む、`e3f29597` と `4e2d6a4b` は `{}`（ブラウザでは外来の要素の中の `<title>` は中身が文字でない） | A3（この周の後退） | 直す |
| CR1-2 | 同じ行で閉じない `<iframe>`・`<script>`・`<style>`・`<title>`・`<noframes>` の閉じタグより前の行の宣言を読むようになった（`<div> <iframe> <!--\n<宣言>\n</iframe>`） | 示せる——`5e216afb` は読む、`e3f29597` は `{}`（ブラウザでは要素の中で見えない） | A3（この周の後退） | 直す |
| CR1-3 | V1-1 と同じ（`xmp`・`noembed`・`noscript`・`plaintext`） | V1-1 と同じ | 無し | 残課題 |
| CR1-4 | docstring の足した文「HTML のブロックの中で同じ行に開いた」が本体より広い（本体が当てるのは HTML のブロックを始める行とタグを閉じた行の残りだけ） | 示せる——`<div>\n<span> <iframe> <!-- </iframe>\n<宣言>\n-->` は `{}` | A4 | 直す |
| CR1-5 | 段落の中の生の HTML の中身が文字のタグの中の `<!--` | 示せる——3 つの版とも `{}`（後退でない） | 無し | 残課題 |
| CR1-6 | 計画の決着の表の 3 行目の理由が成り立たない | 計画ファイル（成果物でない）——CR1-2 の直しで決着が変わるので書き直す | 無し | 残課題（計画は直しに合わせて書き直す） |
| CR1-7 | `<script>` の中の `<!-- <script>` の後ろの二重エスケープを追わない | 示せる——`5e216afb`・`e3f29597` で `{}`、`4e2d6a4b` は読む（#1721 の後退の残り） | 無し | 残課題 |

直し方（CR1-1・CR1-2・CR1-4）: 同じ行で `<svg>`・`<math>` を開いた後ろ（閉じるまで）は中身が文字のタグと読まない。`<textarea>` のほかの中身が文字のタグが同じ行で閉じなければ、閉じタグを HTML のブロックの後ろの行（空行の前まで——行をまたぐタグと同じ範囲）に探し、間の行は見えない行として外して閉じタグの行の閉じタグから読む。ブロックの中で閉じなければブロックの終わりまで外す（`<textarea>` の中身は見えるので今までどおり行の残りだけ）。docstring の文を本体の範囲に合わせる。

## 手順 8（経験の還元）

- この周の起票: 0 件（不在の周。周の中の起票は親が立てる確認の Issue だけで、この周は立てない）
