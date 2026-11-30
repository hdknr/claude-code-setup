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
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 交絡: 実験は pandoc で期待を確かめたことと、main で同じ試料が落ちる陽性対照だけ
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet）反証 3 件（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1721-verifier-1-20261130T105342Z.md`）、`/code-review`（high）指摘 4 件（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1721-code-review-1-20261130T110548Z.md`）。どちらも `1e97ed94` に当てた。
- 1 パス目の指摘対応の起点: `1e97ed94f35e34b1951d4d814ab14c3853ac38c1`。差し戻し: あり（V1-1・V1-2・CR1-1〜CR1-4 を直した）。
- 2 パス目: Verifier（sonnet）反証 2 件（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1721-verifier-2-20261130T114308Z.md`）、`/code-review`（high）は 1 回目を受け渡しを送れないまま回した（スキルが同期で終わり、送る前に結果が返った。指摘 5 件は採否の表に載せる）ので、受け渡しを引数に貼って回し直した——指摘 8 件（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1721-code-review-2-20261130T121900Z.md`）。どちらも `eecff71f` に当てた。
- 2 パス目の指摘対応（狭いパス）の起点: `eecff71f13a4fbeaefa9d1dfd28096b5f65081d7`（指摘対応に入る前に書いた）。
- 2 パス目の指摘対応（狭いパス）の終点: `ec6f6be8d82e9fb8c97dce1a032e80ec8492574b`（指摘対応のコミットの直後に書いた）。差し戻し（2 パス目）: CR2-1・CR2b-2・CR2b-3・CR2-4・CR2b-5 を直した。
- 狭いパス: Verifier（sonnet）反証 4 件（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1721-narrow-1-20261130T125151Z.md`）。範囲 `eecff71f` → `ec6f6be8`。
- 推奨で直す（線 `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`）: F1（後退の分け方の 1 の見込み）と F4（満たしていない受入基準 A5——まず周が直す）を 1 つの起点 → 終点にまとめて直し、1 回だけ当て直す。起点 `617a6b8d0c9d00246fcb1193e8f6ef1b56aaed0e`（直す前に書いた）・終点 `a24a20c410b988fafdd009af591f2746aa44dc70`（コミットの直後に書いた）。

## 既知の限界・決着済みの論点

### 1 パス目の採否

直す線: 既定。「示せる」は走らせた出力（`Site.series()` を直に呼んだ結果と pandoc の HTML）。

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V1-1: `<div\n> <!--\n<宣言>` を読む（main は読まない）——HTML のブロックのタグを閉じた行の残りの `<!--` を段落の中のコメントとして扱う | 示せる——`1e97ed94` で読む・main で `{}`・pandoc は生の HTML のブロック（ブラウザでは閉じないコメント） | A4 | 直す（HTML のブロックを始める行とタグを閉じた行の残りの `<!--` は、`-->` を含む行までの生のコメント） |
| V1-2: HTML のブロックを始める行のタグがブロックの中で閉じない形（`<h2\n<!--\n<a b="\n</div>\n<宣言>` など）で読む（main は読まない） | 示せる——`1e97ed94` で読む・main で `{}` | A4 | 直す（ブラウザの読み方で、閉じないタグ・閉じない引用符の値はブロックの終わりまで） |
| V1-3: `> title="x"> <!--\n<宣言>\n</script>\nc='d'>\nz --> w` を pandoc は見せるが読まない | 示せない——CommonMark 0.31 の種類 1 の始まりは開きのタグだけで、`</script>` は段落を切らない（仕様どおりに読むと宣言はコメントの中）。pandoc（commonmark-hs）の読み方の違いの見込み | 無し | 残課題 |
| CR1-1: BROWSER_TAG のバックトラックが指数的（`<div a="b"…` が 22 個で 80 秒） | 示せる——`1e97ed94` で 40 個の試料が 120 秒で終わらない | A4（`Site.series()` が返らない） | 直す（選択肢を重ならない形にし、閉じなければ範囲の終わりまで——必ず最初の道で当たる。2000 個で 0.001 秒） |
| CR1-2: `<div> <!--\n- item\n<宣言>\n-->` を読む（main も読む） | 示せる | 無し（main からの後退ではない） | 直す（V1-1 と同じ行の直しで同時に直る——HTML のブロックを始める行の `<!--` も生のコメント） |
| CR1-3: この周の新しい分岐の変異 11 本が `s_series` で落ちない | 示せる（変異と入力） | A5 | 直す（pandoc で確かめた試料を足し、変異を足した。残る 2 本は等価——タグを閉じた行の位置の引用の頭（引用符の分しかずれず `<!--` に届かない）・行をまたいだ後の `para`（閉じた行で書き直す）——で足さない） |
| CR1-4: docstring の「最初の `>` まで」が本体（引用符の値の中の `>` を飛ばす）と食い違う | 示せる（docstring の行） | A6 | 直す |

### 2 パス目の採否

直す線: 既定。CR2a は受け渡しを送れなかった 1 回目の `/code-review`、CR2b は受け渡しを貼った回し直し。

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V2-P1・CR2a-4・CR2b-6: `<` を含む行ごとに段落の終わりまで読み直すので、段落の行数の 2 乗で遅い（4000 行で約 4 秒、main は 0.01 秒） | 示せる（時間） | 無し——結果は正しく、返る。ガイドの `CLAUDE.md` で数千行の段落はまず無い（`/code-review` がこのリポジトリの `.md` 620 本で 3718 回当てて 1 秒を超えたのは 0 件） | 残課題 |
| V2-P2: 閉じない生のタグの形で main から後退する 2 件（(a) ブロックを始める行のタグの閉じない引用符の値が空行をまたぐ・(b) ブロックを始める行のほかの行で開くタグ） | 示せる（ファザーの入力） | 無し——A4 が挙げた形の外で、docstring の「守らないもの」（空行をまたぐタグ・ほかの行で開くタグ）に当たる | 残課題（(a) の「ブロックの終わりまで」が描画の空行またぎと食い違うことは docstring に書いた——A6） |
| CR2a-1・CR2b-1: `<textarea>`・`<style>`・`<script>` の行の `<!--` を生のコメントにして、ブロックの中・後ろの見える宣言を落とす（main は読む） | 示せる——`eecff71f` で `{}`・main で読む・pandoc と Chrome で見える | A4 | 直す（その 3 つの行は HTML のブロックとして読まない——中身は文字） |
| CR2b-2: 属性の名前の位置の `=`（`<div =">`・`<div a="x"=">`）を値の始まりと読み、見える宣言を落とす（main は読む） | 示せる | A4 | 直す（HTML のブロックの中のタグを正規表現ではなく 1 文字ずつ読む `_BrowserTag` にし、`=` は属性の名前の後ろでだけ値を始める） |
| CR2b-3: 閉じタグもどき（`メモ </a\ntitle="<!--">`）の属性を許し、行をまたいでコメントの中の宣言を読む（main は読まない） | 示せる | A4 | 直す（`HTML_TAG` の閉じタグは属性を持たない——CommonMark） |
| CR2a-5・CR2b-4: 新しい分岐の等価でない変異 4 本が落ちない（見出しの行のタグ・タグの名前の `/`・一重引用符の閉じない値・タグを閉じた行の位置の引用の頭）。CR1-3 の「引用の頭の変異は等価」は誤り | 示せる（変異と入力） | A5 | 直す（試料と変異を足した。CR1-3 の等価の理由は誤りだった——引用の頭のずれの中のバッククォートが `<!--` の後ろのバッククォートと対になる） |
| CR2b-5: docstring が、HTML のブロックを始める行・タグを閉じた行の残りの `<!--` を `-->` の行まで隠す決まりを書いていない | 示せる（docstring の行） | A6 | 直す |
| CR2a-2・CR2b-8: HTML のブロックの行でもバッククォートとエスケープを Markdown として読む（main も同じ） | 示せる | 無し（main からの後退ではない） | 残課題 |
| CR2a-3: HTML のブロックの 2 行目以降・種類 7 のブロックの `<!--` を段落の読み方で読む（main も同じ） | 示せる | 無し（同上。docstring の「守らないもの」） | 残課題 |
| CR2b-7: 種類 3・4・5 の HTML のブロック（`<?`・`<!X`・`<![CDATA[`）で段落を切らない（main も同じ） | 示せる | 無し（同上） | 残課題 |

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 行をまたぐインラインコード・コメントを閉じた行の後ろで開き直すコメント・HTML のブロックを始める行のほかの行で開く行をまたぐタグ・空行をまたぐタグ・`<script>`・`<style>` のブロック・引用とリストの入れ子 | 採らない（docstring の「守らないもの」） | CommonMark と描いた HTML の全部は写さない（#1687 で決着）。宣言は行の全体（`fullmatch`）なので読み違えるのは次の行以降だけで、どれもガイドの `CLAUDE.md` でまれ |
| HTML のブロックの中のタグをブラウザの読み方（最初の `>` まで）で読むのは、ブロックを始める行（種類 1・6）のタグだけ | 採る | R2 の行末で終わる `<div` を直す最小の範囲。ブロックの中のほかの行は今までどおり |

```dev-loop-gates
周の base: 4e2d6a4b9a559bcdbe980a38249e31d63f2fea96
関門: Verifier 1 1e97ed94f35e34b1951d4d814ab14c3853ac38c1 反証=3
関門: /code-review 1 1e97ed94f35e34b1951d4d814ab14c3853ac38c1 指摘=4
関門: Verifier 2 eecff71f13a4fbeaefa9d1dfd28096b5f65081d7 反証=2
関門: /code-review 2 eecff71f13a4fbeaefa9d1dfd28096b5f65081d7 指摘=13
```

## 手順 8（経験の還元）

- この周の起票: 0 件（不在の周。周の中の起票は親が立てる確認の Issue だけで、この周は立てない）
