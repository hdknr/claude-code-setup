# Issue #1721: build-site.py の Site.series() が描画と食い違う 3 つのまれな書き方（#1687 の N2c・R1・R2）

#1687（PR #1719）のフォローアップ（`<!-- cruise-followup: #1632 -->`）。確認の Issue #1720（推奨「マージする（翌朝に直す）」のまま利用者が承認して閉じた——閉じるキーワードでは指さない）の「翌朝に直す手順」を受入基準にした。

作り直しの元: #1720

## 周の形

- cruise #1632 の子の周（不在。出所: `/dev-loop:cruise 1632 --absent` の起動（再開。2026-11-30T07:59Z））。マージは親。
- 確かめた線: 直す線 = 既定／仕様の穴 = 推奨で決めて起票／マージ = 関門を通ればマージ／周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／実機確認: 線なし。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **design-system を patch で上げる**（0.7.2 → 0.7.3。不具合の修正）。マージ直前に上げ直すなら main の先端の版から patch で 1 つ。
- N2c の決め方（Issue の「段落の単位で読むか、守らないものに残すか」）: **段落の単位で読む**を採った——生の HTML のタグを同じ段落（HTML のブロックを始める行なら同じブロック）の後ろの行へまたいで読む。R2 の行末で終わる `<div` も同じ仕組みで直る（Issue の直し方のとおり「N2c と同じ扱い」）。仕様の穴ではない（Issue が 2 つの選択肢を挙げ、どちらでも受入基準は描いた HTML で決まる）。

## 変更範囲

触る:

- `plugins/design-system/scripts/build-site.py` — `PARAGRAPH_BREAK`・HTML のブロックの始まり・`unclosed_comment`・段落の後ろの行（`following`）・`Site.series()`・docstring の「守らないもの」
- `scripts/test-build-site.py` — `SERIES_CASES` と変異
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `docs/plans/issue-1721.md` — この計画

触らない:

- `Site.series()` のほかの頁の作り方・`references/outputs.md`（系列の宣言の形は変えない）・`CLAUDE.md`

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

プラグインの配布（main へのマージでカタログの版が進む）。公開サイトは変わらない。

## 周の大きさ

同じことを述べている箇所: 段落の切れ方と見えない行の決まりは `build-site.py` の docstring の「守らないもの」の 1 行と本体の正規表現の 2 箇所、試料は `test-build-site.py` の 1 箇所。分けない（同じ関数の直しで、docstring は本体の写し）。

## 受入基準

不変条件: **`Site.series()` は、ガイドの `CLAUDE.md` を CommonMark で描いてブラウザで見たとき見える行の宣言だけを読む**（正は pandoc `-f commonmark` で描いた HTML）。経路（入口）: `Site.series()` を呼ぶのは手で書く profile の頁（CLI の `build-site.py`・`--at`・MkDocs のフック）で、どれも同じ関数を通る——試料は `Site.series()` を直に呼ぶ `s_series` と、頁を作る `s_profiles`。

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | N2c: `メモ <a\ntitle="<!--">\n<宣言>\n-->` で `{'acme-ui': 'ui-v'}` | `s_series`（main で `{}`——陽性対照） |
| A2 | R1: `-- -`・`--- -` の行で段落が切れ、`{'acme-ui': 'ui-v'}` | `s_series`（main で `{}`） |
| A3 | R2: `<pre/>`・行末で終わる `<div` の行の形で `{}` | `s_series`（main で読む） |
| A4 | 後退しない: #1687 までの `SERIES_CASES` の全部と、この直しが触る形（タグを閉じた行の後ろで開くコメント（段落・HTML のブロック・引用）・閉じない行をまたぐタグもどき・空行をまたがない・`</pre>`・`<pre>`・`<div/>`・大文字・見出しの形の行をまたぐ HTML のブロックのタグ）が描いた HTML と同じ | `s_series`（期待は pandoc で確かめた） |
| A5 | #1687 の R3: 段落を切る行の正規表現の各項（`-+\s*$`・先頭の 0・大文字のタグ・`___`・`<p>`・閉じタグ・`<hr/>`・字下げの幅・`h[1-6]` ほか）と、この周の新しい分岐の変異が `s_series` で落ちる | `test_mutations` |
| A6 | docstring の「守らないもの」が本体と食い違わない（行をまたぐタグを外し、残る限界を書く） | 関門が読む |
| A7 | `check-all.py` が緑・版が 3 箇所で 0.7.3 | `check-all.py`・`check-plugin-versions.py` |

- 未証明: なし。
- 生成物: **なし**——`build-site.py` の出力（`build/design-system/`）はコミットしない。図・`SKILL.md` の測定値は触らない。
- プロパティテスト: なし（等価性の正は描いた HTML で、pandoc が CI に無い。示す形は Issue が名指したものと CommonMark の HTML のブロックの始まりの条件から選んだ。残る食い違いは docstring の「守らないもの」）
- 差分テスト: なし（振る舞いを変える修正）

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1721-site-series-rare-forms`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1721`・起点 `4e2d6a4b`・base `origin/main` = `4e2d6a4b9a559bcdbe980a38249e31d63f2fea96`
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡: 実験は pandoc で期待を確かめたことと、main で同じ試料が落ちる陽性対照だけ

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 行をまたぐインラインコード・コメントを閉じた行の後ろで開き直すコメント・HTML のブロックを始める行のほかの行で開く行をまたぐタグ・空行をまたぐタグ・`<script>`・`<style>` のブロック・引用とリストの入れ子 | 採らない（docstring の「守らないもの」） | CommonMark と描いた HTML の全部は写さない（#1687 で決着）。宣言は行の全体（`fullmatch`）なので読み違えるのは次の行以降だけで、どれもガイドの `CLAUDE.md` でまれ |
| HTML のブロックの中のタグをブラウザの読み方（最初の `>` まで）で読むのは、ブロックを始める行（種類 1・6）のタグだけ | 採る | R2 の行末で終わる `<div` を直す最小の範囲。ブロックの中のほかの行は今までどおり |

```dev-loop-gates
周の base: 4e2d6a4b9a559bcdbe980a38249e31d63f2fea96
```

## 手順 8（経験の還元）

- この周の起票: 0 件（不在の周。周の中の起票は親が立てる確認の Issue だけで、この周は立てない）
