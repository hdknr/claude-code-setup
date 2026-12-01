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

- `plugins/design-system/scripts/build-site.py` — `_BrowserTag`（中身が文字のタグの名前）・`unclosed_comment`・docstring の「守らないもの」
- `scripts/test-build-site.py` — `SERIES_CASES` と変異
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/handoff/SKILL.md` — 版の 2 行
- `docs/plans/issue-1759.md` — この計画

触らない:

- 段落の読み方（`HTML_TAG`）・行頭で始まる中身が文字の HTML のブロックの扱い（`Site.series()` の `raw` の判定）・`references/outputs.md`・`CLAUDE.md`・pre の試料（#1760）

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

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 行頭で始まる中身が文字の HTML のブロックを、行の途中と同じ読み方（`BROWSER_TAG` と中身が文字のタグ）に揃えるか | 揃えない（行頭の判定の正規表現は残す） | Issue の範囲の外（直すのは行の途中で開く形）。揃えると #1721 の行頭の形の結果が変わる（4000 件の生成した本文で 41〜55 件が違った。違いはどちらの向きにもあり、どちらもブラウザの近似）。行頭の判定を残したので、#1721 の行頭の判定の変異 4 本は、行頭で行をまたぐ開きのタグの試料（4 件）で落とす |
| HTML のブロックの行の途中で行をまたいで開く中身が文字のタグ（`<div> <iframe title="a\nb"> <!--\n</iframe>\n<宣言>`）の中の `<!--` | 直さない（docstring の「守らないもの」に書いた） | Issue が名指した形の外。開きのタグが閉じる行に中身が文字の状態を渡す仕組みが要り、行をまたぐタグの読み方（#1721）を変える。main（`4e2d6a4b`）は読んでいた形なので #1721 の後退の残りで、PR コメントに書く |
| 行の終わりまでに閉じない中身が文字のタグの後ろの行（`<div> <iframe>\n<!--\n</iframe>\n<宣言>` など） | 直さない（docstring の「守らないもの」に書いた） | 後ろの行にまたいで中身が文字の状態を持つと、`<textarea>` の中の見える行まで外れる。main（`4e2d6a4b`）も同じ形は読まない（後退ではない） |

## 手順 8（経験の還元）

- この周の起票: 0 件（不在の周。周の中の起票は親が立てる確認の Issue だけで、この周は立てない）
