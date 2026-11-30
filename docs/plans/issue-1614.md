# Issue #1614: screen-spec: 案件が名指すデザインシステムの部品とトークンで UI モックを描く

cruise（親 #1632）の子の周。**利用者が不在の周**——線の出所: `/dev-loop:cruise 1632 --absent` の起動（再開。2026-11-30T07:59Z。台帳の確かめた線。台帳は親だけが書く）。

| 線 | 値 |
| --- | --- |
| 直す線 | 既定（出所: cruise の確かめた線） |
| 仕様の穴 | 推奨で決めて起票（確認の Issue は親が立てる——子は材料を PR コメントに書く） |
| マージ | 関門を通ればマージ（マージは親がする） |
| 周の途中の課題 | 外に出す |
| マージ前の判断 | 推奨で決めて起票（後退・未達を含む） |
| 実機確認 | 線なし（止まる） |

版の上げ方: **screen-spec を minor（0.15.0 → 0.16.0。能力の追加）**、**spec-loop を minor（0.144.0 → 0.145.0。`qa-to-pptx.py` に口を足す。main の取り込みで #1722 が 0.145.0 にしていたので 0.146.0 に上げ直した）**、
**design-system を patch（0.7.2 → 0.7.3。原本の「#1614 で決める」を決めた先に向け直すだけ。PR の後の main の取り込みで #1721 が 0.7.3 にしていたので 0.7.4 に上げ直した）**。
マージの直前に main を取り込んだら、main の先端の版から同じ上げ方で 1 つ上げ直す（並行の #1722 は spec-loop、#1721 は design-system を上げる）。

## 周の在り処

- ブランチ: `issue/1614-design-system-mock`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1614`
- 切った元の参照: `origin/main`（`refs/remotes/origin/HEAD`）
- 起点コミット: `4e2d6a4b9a559bcdbe980a38249e31d63f2fea96`
- 周の base: `c4141be467abbee16035d8427895b33e0bbf51b3`（`git merge-base origin/main HEAD`。2 パス目の前に main（#1722 の PR #1754）を取り込んで当て直した。取り込む前の base は `4e2d6a4b9a559bcdbe980a38249e31d63f2fea96`、取り込みのコミットは `440a04c2`）

## 前の周から引き継ぐ前提

- #1606（PR #1708）: 案件は `settings.csv` の `デザインシステム,<持ち主>/<リポジトリ> <名前> <タグ>` で名指し、`screen-items.csv` の最後の列 `部品` を索引の層 `部品` の `ID` か `名前` で照らす。
  そのとき「add・モック・MkDocs はデザインシステムを読まずに見出し行を受け付ける」と決めた（確認の Issue は承認済み）——**この周は、見出し行の受け付けは読まずのまま、描くためにデザインシステムを読む**（Issue #1614 の「読めないときは書かずに止める（4）」）。
- #1619: 描画キット（`kit/kit.css`・`kit/kit.js`。大域の名前 `DesignSystemKit`・`render(<描く先>, <部品の名前か ID>, {variation, state, label})`）と、索引の層 `参照`（`kit-css`・`kit-js` の行がキットのファイルを指す）。
- #1612: UI プロファイルとの組み合わせ（この周は触らない）。
- spec-loop は design-system にも screen-spec にも依存しない（`design-system` の名前を持てるのは `design-gate.py` だけ）。screen-spec は design-system のスクリプトを読み込まない（読むのは spec-loop の `external-profile.py`）。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 推奨 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 部品の無い項目が「色・余白・文字はトークンに従う」ときに**どのトークンを使うか**——トークンに役割（文字色・背景色など）が無く、デザインシステムにも screen-spec にも対応が無い | (a) その項目の `種類` を部品の層の `項目の種類` に挙げる最初の部品の、最初のバリエーションの `通常` の仕様の見た目（文字色・背景色・枠線・影・文字）を、汎用の形のまま要素に当てる。当たる部品が無ければ今の汎用の見た目 (b) 案件の `settings.csv` に役割 → トークンの行を足す (c) デザインシステムの `tokens.csv` に役割の列を足す (d) 当てない（キットの CSS を置くだけ） | **(a)** | デザインシステムが既に宣言している「この種類はこの部品で描ける」だけで決まり、新しい対応の表を作らない。形（並び・入力欄・一覧の表）は汎用のまま。余白はキットの部品の仕様が持たない（`ほかのトークン` は影と文字だけを当てる）ので汎用のまま |
| H2 | デザインシステムを読めないときの **MkDocs のフック** | (a) その版のモックを置かず、警告してモックの頁のその版の節に理由を出す（ほかの作れない版と同じ） (b) 汎用の描き方で作り、注記で読めなかったと示す | **(a)** | 生成器は Issue の受入基準どおり書かずに 4。名指したのに汎用で描いたモックをサイトに置くと、見た目の出どころの注記と食い違う。正本の CI でサイトにモックを置くなら、手元の clone（`SPEC_PROFILE_CLONE` か案件の `CLAUDE.md` の行）が要るようになる——#1606 の「モックとサイトのビルドは clone の無い場所でも走る」の前提が、名指した案件では変わる |
| H3 | フォントを埋め込むか（Issue「設計で決める」） | (a) 埋め込まない——トークンの `fontFamily` の名前で描き、見る PC に無ければ後ろの総称（無ければブラウザの既定） (b) 埋め込む口を足す | **(a)** | デザインシステムの生成物にフォントのファイルが無く（描画キットは外のフォントを参照しない——design-system の `references/outputs.md`）、ライセンスを案件の側で確かめられない。埋め込むと HTML 1 枚が大きくなる |

注記の文（Issue の「見出しの注記と見た目の指摘の行き先」）は Issue が決めている——デザインシステムで描いたモックは「見た目は <出どころ> のもの（見た目の指摘はそちらへ）。確かめるのは項目・操作・遷移」の趣旨。
spec-loop の側は、デザインシステムの名前を持ち込まない形（出どころを文字列で受ける `qa-to-pptx.py --appearance-from`）にする。

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — 描画キットを読んで埋め込み、部品とトークンで描く・印・注記
- `plugins/screen-spec/scripts/check-screens.py` — `load_design` が部品の層の行（`項目の種類` を含む）を残す（コードの口は変えない）
- `plugins/screen-spec/scripts/mkdocs-pages.py` — docstring の「読まない」の向け直し（あれば。コードは変えない見込み）
- `plugins/screen-spec/references/` — `mock.md`（原本）・`design-system.md`・`mkdocs.md`
- `plugins/screen-spec/skills/` — 版の 2 行だけ
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版（と description の同期）
- `plugins/spec-loop/scripts/qa-to-pptx.py` — `--appearance-from <出どころ>`
- `plugins/spec-loop/references/spec-scope.md` — 「見た目」の注記の文に出どころを名指す形を足す
- `plugins/spec-loop/skills/` — `req-loop/SKILL.md` に口の 1 文、ほかは版の 2 行だけ
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/design-system/references/outputs.md` — 「#1614 で決める」を決めた先に向け直す
- `plugins/design-system/references/tree.md` — 「決めていないこと」の表の「フォントを描画キットに埋め込むかは #1614」を決めた先に向け直す（実装の途中で広げた。文書の指し先だけで、受入基準は変えない——A8 の原本の一致の外）
- `plugins/screen-spec/README.md` — 能力の一覧と references の表に #1614 を足す（同上）
- `plugins/design-system/skills/` — 版の 2 行だけ
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版（と description）
- `scripts/test-build-mock.py` — デザインシステムを名指した既存の試料の期待（clone の無い案件は 4 に変わる）
- `scripts/test-build-mock-design.py` — 新しい回帰テスト（CI の部分と `--browser`）
- `scripts/test-screen-spec-pages.py` — デザインシステムを名指した既存の試料の期待（H2）
- `scripts/test-qa-to-pptx.py` — `--appearance-from`
- `scripts/check-all.py` — 新しいテストの収録
- `.github/workflows/plugins.yml` — 新しいテストのステップ
- `CLAUDE.md` — `build-mock.py`・`qa-to-pptx.py` と新しいテストの説明
- `docs/plans/issue-1614.md` — この計画

触らない: `plugins/design-system/scripts/`（描画キットの形は #1619 のまま）・`plugins/screen-spec/scripts/write-screens.py`・`survey-input-contract.py`・UI プロファイルとの組み合わせ（#1612）・
`plugins/dev-loop/`・`plugins/platform-spec/`・公開ページ（`docs/` の plans 以外）・画面の配置（Issue の「画面の配置は今までどおり汎用」）・描画キットのモード（既定のモードで描く）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: あり（受入基準 A5「デザインシステムを名指さない案件のモックは前と同じバイト」・A4 の「`--appearance-from` を渡さなければ PPTX は前と同じバイト」。下の「差分テスト」）
プロパティテスト: あり（A3 の埋め込み——任意のキットの文字列を `<style>`・`<script>` に置いても HTML を閉じない。下の「プロパティテスト」）

## 乗るデプロイ経路

main へのマージでプラグインの配布（`marketplace.json`）と GitHub Pages の再ビルド（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 周の大きさ（同じことを述べている箇所の数）

- モックの見出しの注記: spec-loop の `spec-scope.md`（原本）・`qa-to-pptx.py` の定数・screen-spec の `mock.md`・`build-mock.py` の定数 の 4 箇所（今の注記と同じ形。テストが突き合わせる）。
- 「モックはデザインシステムを読まない」: screen-spec の `design-system.md`（「見出し行」「確かめない口」）・`mock.md`（「共有の層だけを出す」）・`mkdocs.md`・`build-mock.py` の docstring・`CLAUDE.md` の 5 箇所——全部を「見出し行は読まずに受け付け、描くために読む」に直す。
- 描画キットの読み方（層 `参照` の行 `kit-css`・`kit-js`）: screen-spec の `design-system.md`（読む側の写し）・`build-mock.py` の定数 と、作る側の原本 design-system の `outputs.md` の 3 箇所。
- 分けない理由: Issue の受入基準がどれも同じ「キットを読んで描く」に乗り、注記の差し替えは描いたモックとレビュー会の資料を揃えるためのもの（Issue がまとめて求めている）。

## 受入基準（不変条件 × 破りうる経路）

入口: `build-mock.py`（CLI）・MkDocs のフック（`mkdocs-pages.py` が `build-mock.py` の `build` を読み込む）・描き方の差し替え（`ctx.item`）・`qa-to-pptx.py`（CLI。req-loop が呼ぶ）。
読むもの: 正本の `settings.csv`・3 つの表・Q&A 表・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md` の clone の行・デザインシステムの clone のタグの時点の `profile.csv`・層 `部品`・層 `参照`・`kit/kit.css`・`kit/kit.js`。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| A1 | **部品のある項目はその部品の描き方で描く**（受入基準 1 の前半）——一時の git リポジトリのデザインシステム（`release-v1`。本物の design-system の `build-outputs.py` で作った描画キットつき）を名指した案件で、`部品` に値（`ID` でも `名前` でも）のある項目（ボタン・入力・表示・一覧・一覧の列）の要素が、描画キットがその部品に返す要素と同じ印（`ds-part`・`data-ds-component`・`data-ds-variation`・`data-ds-state`）と見た目（インラインの `var()`）を持ち、遷移と入力のふるまいは汎用のときと同じ。表に無い部品ならキットの誤りの要素が見える | 生成器・MkDocs のフック・描き方の差し替え | 埋め込んだキットの `render` で要素を作り、汎用の要素に印と見た目を移す | `--browser`（ヘッドレスの Chrome）で要素の属性と計算した色を見る（陽性対照: 本体の部品の描き方を外すと NG）。CI の部分は埋め込んだ表の `部品` とキットの埋め込み |
| A2 | **部品の無い項目はトークンに従った汎用の描き方**（受入基準 1 の後半。H1）——その種類を `項目の種類` に挙げる部品があれば、汎用の形のまま、その部品の既定の仕様の見た目を当て、無ければ今の汎用の見た目。**描画キットを変えると出力が変わる**（陽性対照: トークンの値だけを変えたデザインシステムで、HTML と計算した色が変わる） | 生成器・フック | 同上（形は汎用、見た目だけ当てる） | `--browser` で計算した色がトークンの値・キットを変えると色が変わる。CI の部分は HTML のバイトが変わる |
| A3 | **外を読まない・同じ入力から同じバイト**（受入基準 2）——デザインシステムで描いたモックにも `<script src>`・`<link>`・`<img>`・`url(` が無く、2 回作ると同じバイト。**埋め込んだキットの文字列が `</style`・`</script`・`<!--` を含んでも HTML を閉じない**（プロパティテスト） | 生成器 | キットを `<style>`・別の `<script>` に置き、閉じる並びを崩す | CI の部分（文字列）・`--browser` の `file:` のほかの要求 0 件・下の「プロパティテスト」 |
| A4 | **印と注記**（受入基準 3）——「何で作ったかの印」（見える文字と `<meta>`）にデザインシステムのリポジトリ・名前・タグ（とタグのコミット）が出て、見出しの注記が「見た目は <出どころ> のもの（見た目の指摘はそちらへ）。確かめるのは項目・操作・遷移」に変わり、出どころにリポジトリとタグが出る。生成器は標準出力に `見た目の出どころ: <出どころ>` を出す。`qa-to-pptx.py --appearance-from <出どころ>`（`--links`・`--groups` と一緒）で表紙の注記が同じ文になる | 生成器・`qa-to-pptx.py` | 注記の文の原本は spec-loop の `spec-scope.md`、写しは `qa-to-pptx.py` と `mock.md`・`build-mock.py` | CI の部分・`test-qa-to-pptx.py` |
| A5 | **名指さない案件は前と同じバイト**（受入基準 4）——旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す）。`qa-to-pptx.py` も `--appearance-from` を渡さなければ前と同じバイト | 生成器・フック・`qa-to-pptx.py` | 名指さなければキットを読まず、埋め込む JSON・HTML・注記を変えない | 下の「差分テスト」 |
| A6 | **読めないときは書かずに止める（4）**（受入基準 5）——clone が見つからない・タグが無い・層 `部品` か `参照` が無い・`参照` に `kit-css`・`kit-js` の行が無い・キットのファイルがその時点に無い・UTF-8 でない・リンクがリポジトリの外を指す・設定の行の形が違うなら、出力のファイルを書かずに 4（前の出力も変えない）。MkDocs のフックはその版のモックを置かず警告する（H2） | 生成器・フック | `build` の中で読み、`Stop` で止める | CI の部分（形ごとの 4 と、書いていないこと）・`test-screen-spec-pages.py` |
| A7 | **描き方の差し替えはそのまま効き、`ctx.item` がデザインシステムの描き方を返す**——差し替えの画面でも `ctx.item(番号)` の要素が、描く先に置かれたとき A1・A2 の描き方になる | 差し替え | 汎用の描き方の要素に移すので、`ctx.item` の要素にも同じに掛かる | `--browser` |
| A8 | 本体の定数が原本と一致する——`build-mock.py` のキットの層・行の名前・形式の版・注記の形が `references/mock.md`・`references/design-system.md` と、`qa-to-pptx.py` の注記の形が `spec-scope.md` と。キットの行の ID が design-system の `build-outputs.py` の `REF_KIT_CSS`・`REF_KIT_JS` と | 原本だけ・本体だけを変える | テストが突き合わせる | 照合と、崩すと不一致になる陽性対照 |
| A9 | 読み込みの向き——screen-spec は design-system のスクリプトを読み込まない（キットはタグの時点のファイルを読むだけで、生成器を走らせない）。spec-loop のプラグインに design-system の名前が無い | 生成器・`qa-to-pptx.py` | spec-loop の `external-profile.py` で読む | 新しいテストの「隣に読み込まれたら印を書く偽の design-system」・`test-merge-versions.py` の見張り |
| A10 | 読むだけ——生成器が書くのは出力の 1 ファイルだけ（clone・正本・プラグインを変えない。`__pycache__` を書かない） | 生成器 | 読むのは `git cat-file` などのタグの時点の読み出しだけ | 実行の前後のスナップショット |
| A11 | 登録と版——screen-spec・spec-loop・design-system の版が 3 種類で揃って上がる・新しいテストが `check-all.py` と CI に収録される・既存の歯止めが緑 | 版の据え置き・収録漏れ | `check-plugin-versions.py`・`check-version-bump.py`・`test-check-all.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: A1〜A11 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方（今の `mock.md` の「守らないもの」と同じ）。

**生成物の該当判定**: 生成物なし——図の書き出しに触れない。`SKILL.md` は版の 2 行と req-loop の 1 文だけで節の構造を変えない（`skill-metrics.py --check` で確かめる）。
UI モック自体は生成物だが commit しない（`build/` の下。#1081）。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。`--browser` の判定は陽性対照（本体を壊したモック）と並べる。

## プロパティテスト

プロパティテスト: あり

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| A3 | 等価性 | 任意の文字列 x（`<`・`/`・`!`・`-`・英字の大小・`style`・`script` を多く含む）について、`<style>` に置く形にした x と `<script>` に置く形にした x が、それぞれ `</style`・`</script`・`<!--` を大文字小文字に依らず含まず、置く形から元の x を（CSS・JS の字句として同じ意味に）戻せる | `test_embed_property_A3` | 無い | 標準ライブラリの `random`・seed を出力に出す・1000 件・閉じる並びを必ず含む例を混ぜる |

ライブラリ: 無い（Python の Hypothesis がこのリポジトリの依存の定義にも lockfile にも無い——`pyproject.toml` に無く、歯止めは標準ライブラリだけの決まり）／代替: 例のテスト（`test_embed_property_A3`。標準ライブラリの `random` で生成した値）／理由: 不在の周で依存を足さない（`references/property-tests.md`）

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | `c4141be467abbee16035d8427895b33e0bbf51b3`（main を取り込んだ後に当て直した周の base。`git archive` でリポジトリの外に取り出して動かす。取り込む前は `4e2d6a4b` で同じ 49 件・差分 0 を取っていた） |
| 新 | `d97d0c54`（1 パス目・2 パス目の指摘対応・main の取り込み・版の上げ直しの後。そこから今までの差は計画ファイルだけ。`cbd6aef0` でも同じ 65 件・差分 0 を取っていた） |
| 入力の出どころ | サンプル——**周の base の** `scripts/test-build-mock.py` の試料 `CASES` のうち、デザインシステムを名指さないもの 32 件（A5 の入力の空間。名指す 3 件と、本体の写しを書き換える `pathcol` の 1 件は飛ばした）を、1 つの正本（base の `make_repo` で 1 回だけ作る——コミットの SHA を揃える）に旧・新の順で走らせ、終了コード・標準出力・標準エラー・`build/` に書いたファイルを比べた。`qa-to-pptx.py` は base の `scripts/test-qa-to-pptx.py` の試料の表（`ROWS`・`LINKS`・`GROUPS`）で、`--appearance-from` を含まない引数の組 17 件（無し・`--subtitle`・`--title`・`--focus`・`--links`・`--groups`・両方・`--link-label`・`--no-appearance-note`・組み合わせ・誤りの形 6 件）の終了コード・標準出力・標準エラー・PPTX のバイト |
| 正規化した項目 | (1) 旧・新のプラグインの根の絶対パス → `<PLUGINS>`（同じ試料を別の場所に置いたことによる違い）。(2) 版の印 `screen-spec <版>`・`spec-loop <版>`（モックの「何で作ったかの印」の生成器と spec-loop の版——このリポジトリの決まりで周ごとに版を上げるので必ず変わる。正規化を外すと、全部の試料でこの 2 行だけが違う——`good` の試料で差の行を全部読んで確かめた）。(3) `qa-to-pptx.py` の使い方の行（`usage: python3 qa-to-pptx.py …`）→ `<USAGE>`（新しい口を足したので引数の説明が変わる。終了コード・PPTX は比べる） |
| 結果 | 比べた 65 件（build-mock の CLI 32・**MkDocs のフックの経路 16**（各側の `build-mock.py` を読み込み、`build` に仕様書のリンクをサイト向けに作る `link` を渡す——1 パス目の V1-2・CR-7 を受けて足した）・qa-to-pptx 17）・差分 0 件・一覧に無い差分 0 件。**陽性対照** 2 つ: (1) 新の写しの `STYLE` の色 1 文字と `qa-to-pptx.py` の注記の 1 文字（`--mutate-new`）で差分 33 件、(2) 新しく足した分岐を壊す——名指さないのに `kit_style` を置く（`--mutate-branch`）——で差分 28 件。どちらも 1 で終わった |
| 回した場所 | リポジトリの外（scratchpad の `difftest1614/difftest.py`。旧は `git archive c4141be4 plugins scripts` で取り出した木（取り込む前の 49 件は `git archive 4e2d6a4b` の木）、作業場所はシステムの一時ディレクトリ。本体は残さない） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）
- 実装: `fe028d1e`。`check-all.py`（run-serial 越し）は 1 回目に `check-bold-flanking.py` だけ落ち（`design-system.md` の太字）、直して 2 回目は 29 本を回し 88 本は CACHED・失敗 0。
  `test-build-mock-design.py --browser` は 13 項目・陽性対照 5 件・失敗 0、`test-build-mock.py --browser` は 61 項目・陽性対照 21 件・失敗 0（手元の Chrome）。
- 1 パス目の起点（1 パス目の関門に渡した時点の HEAD）: `e7a8a1bad961135fb825e205189a85a17ae219a7`
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1614-verifier-1-20261130T120258Z.md`
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1614-code-review-1-20261130T120258Z.md`
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet。v1.md 278 行を読んだと報告）: 反証 2 件（V1-1・V1-2。どちらも軽微と自己申告）。呼び出しの結果は「報告を届けずに終わった」の形で、報告のファイルに終わりの印つき
- /code-review 1 パス目（high）: 指摘 9 件（CR-1〜CR-9。important 4・nit 5）
- 利用上限で止まった（21:50 JST に解除）——関門の体は両方とも報告のファイルに終わりの印つきで届いていたので、取り直しは無い
- 1 パス目の指摘対応: V1-1＝CR-8・CR-2 を直した（下の採否の表）。直す前の再現は scratchpad の `repro1614/repro.py`（CR-8: 終了コード 0 で出力に `@import url(https://example.invalid` が在る／CR-2: Chrome で I-021 が `data-ds-drawn=error`・前に「表に無い部品: 未定（Q-R-005）」）。
  直した後は同じ再現で CR-8 は 4・出力なし、CR-2 は `tokens`（Button）・誤りの要素なし。`test-build-mock-design.py` は試料 14・変異 17 で OK、`--browser` は 14 項目・陽性対照 5・失敗 0。
  V1-2＝CR-7 は残課題（成果物は直さない）だが、差分テストにフックの経路を足して測り直した（上の「差分テスト」の記録を書き直す）
- 割り目（手順 6）: 割らない（cruise の周）。残っているもの: Verifier 2 パス目と /code-review 2 パス目の両方
- Verifier 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1614-verifier-2-20261130T130648Z.md`
- /code-review 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1614-code-review-2-20261130T130648Z.md`
- Verifier 2 パス目（HEAD `b576e7d20472d5cc78c68fb2ea9b0b58e7c64f16` で起こした。v2.md 304 行を読んだと報告）: 反証 1 件（V2-1）
- /code-review 2 パス目（high）: 指摘 6 件（CR2-1〜CR2-6。important 1・nit 5。CR2-1 は V2-1 と同じ）
- check-all（main の取り込みと 1 パス目の直しの後）: 71 本を回し 46 本は CACHED・失敗 0
- 2 パス目の指摘対応の起点（狭いパスの起点）: `b576e7d20472d5cc78c68fb2ea9b0b58e7c64f16`
- 2 パス目の指摘対応: V2-1＝CR2-1 を直した（`d97d0c54`）。CSP の `<meta>` を置き、`KIT_EXTERNAL` に書き方を足した。`test-build-mock-design.py` は試料 18・変異 20 で OK、`--browser` は 14 項目・陽性対照 6 件・失敗 0（実行のときに URL を組み立てて link を足すキットのモックで、外への要求 1 件の blockedReason が `csp`。CSP を外した陽性対照で NG）。check-all は 28 本を回し失敗 0。差分テスト（c4141be4 との 65 件）は差分 0
- 狭いパスの終点: `d97d0c547e456e406e945ed0bd5f66ed80658835`
- 狭いパス（Verifier）: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1614-narrow-1-20261130T133446Z.md`
- 狭いパス（`dev-loop:dev-loop-verifier`・sonnet。vn.md 319 行を読んだと報告）: 反証 2 件（N-1・N-2。どちらも nit〜低）。変異は Verifier が設計し、赤 3（script_safe の `<!--`・大文字小文字、CSP を常に置く）・素通り 4（`KIT_EXTERNAL` の `Worker(`・`EventSource`・`sendBeacon`・バッククォートの `//` を外す——CSP が実害を止めるので二重の守りの片方）。狭いパスの指摘は直さず人間に渡す
- PR #1761（先端 `b2121667`）の PR 側の CI: 20 件 pass・1 件 skipping（deploy）。PR の後に main（#1721 の PR #1755）を取り込み、design-system の版を 0.7.4 に上げ直した（名前のぶつかりなし。取り込みの後は check-plugin-versions と skill-metrics --check だけを回し、CI が全部通った）
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` が 3）
- マージの直前の取り込み（親の依頼 2026-11-30T14:10:59Z）: main `d49c23e8`（#1740 の spec-loop 0.145.1 など）を取り込み、衝突は spec-loop の版の行だけ（9 か所。塊ごとに解いた）。版は main の先端 0.145.1 から minor で 0.146.0——取り込む前と同じ値。名前のぶつかりなし。check-plugin-versions と skill-metrics --check だけ回した

```dev-loop-gates
周の base: c4141be467abbee16035d8427895b33e0bbf51b3
関門: Verifier 1 e7a8a1bad961135fb825e205189a85a17ae219a7 反証=2
関門: /code-review 1 e7a8a1bad961135fb825e205189a85a17ae219a7 指摘=9
関門: Verifier 2 b576e7d20472d5cc78c68fb2ea9b0b58e7c64f16 反証=1
関門: /code-review 2 b576e7d20472d5cc78c68fb2ea9b0b58e7c64f16 指摘=6
関門: 狭いパス b576e7d20472d5cc78c68fb2ea9b0b58e7c64f16 d97d0c547e456e406e945ed0bd5f66ed80658835 反証=2
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
受入基準: A9 満たす
受入基準: A10 満たす
受入基準: A11 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- 上の H1〜H3（推奨で決めた穴）。決めた値も関門を通るが、受入基準は足さない。
- #1606 の「モックはデザインシステムを読まずに見出し行を受け付ける」は、見出し行の受け付けについてはそのまま。描くために読むのは Issue #1614 が求めた変更である（clone の無い案件が名指すと 4）。

### 1 パス目の採否の表（直す線: 既定）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V1-1＝CR-8 | Verifier 1・/code-review 1（nit） | 埋め込む `kit.css`・`kit.js` の外を読む書き方（`url(`・`@import` など）を見ず、タグの時点のキットが外を指せばモックが外を読む | 示せる——`repro1614/repro.py` で `kit.css` の先頭に `@import url(https://example.invalid/x.css);` を足したタグを名指すと、終了コード 0 で出力に `@import url(https://example.invalid` が在る | A3（「デザインシステムで描いたモックにも … `url(` が無い」） | 直す（`KIT_EXTERNAL` の書き方が在れば 4。試料 `kit-css-external`・`kit-js-external` と変異 2 本） |
| CR-2 | /code-review 1（important） | `部品` のセルが未決定の印（`未定（Q-R-…）`）か前後に空白を持つと、検査は通るのにモックは描画キットの誤りの要素を出す | 示せる——`repro1614/repro.py` で I-021 の `部品` を `未定（Q-R-005）` にすると、Chrome で I-021 が `data-ds-drawn=error`・前に「表に無い部品: 未定（Q-R-005）」 | A2（部品の無い項目——未決定の印のセルは値でない（検査の `cells`・`design-system.md` の「項目の部品」）——は種類の部品の見た目で描く） | 直す（前後の空白を外し、未決定の印のあるセルは部品の無い項目として描く。試料の I-020・I-031 と変異 2 本・`--browser` の I-031） |
| CR-1 | /code-review 1（important） | 部品のある一覧の列の `<th>`・一覧の包みに `ds-part` が付き、キットの `.ds-part { display: inline-block }` で表のセルでなくなる（見出しがずれる） | 示せる（関門が Chrome で実測: 部品のある th が `inline-block` で 1 列目の上に並ぶ） | 無し——A1 は印・見た目・遷移と入力のふるまいまでで、表の配置は受入基準に無い（Issue の「画面の配置は今までどおり汎用」は方針で、手順 3 の受入基準に入れていない） | 残課題（振り分けは直す——この周が持ち込んだ利用者に見える後退。推奨は「直してからマージする」——一覧の列の th・一覧の包みでは `display` を汎用の値に戻す。PR コメントに書く） |
| CR-3 | /code-review 1（important） | キットの `:root` のトークンの変数が、モックの汎用の CSS の変数（`--line`・`--accent` など）と同じ名前なら上書きする（キットを後ろに置くので） | 示せない（関門は読みと書き方の例。1 段の名前のトークンの試料で走らせていない） | 無し | 残課題 |
| CR-4 | /code-review 1（important） | `--since` の基準の時点に `部品` の列が無い案件では、部品が空の項目まで全部に「変更」の印が付く | 示せない（関門は読み。走らせていない） | 無し——差分の印は受入基準に無い | 残課題 |
| CR-5 | /code-review 1（nit） | 索引の `名前` が未決定の印の部品（タグが `release-v<n>` でないとき）では、種類の部品の引き当てが黙って汎用に落ちる | 示せない | 無し | 残課題 |
| CR-6 | /code-review 1（nit） | `build-mock.py` の見出し行のコメントと `check-screens.py` の `header_accepts` の docstring に「手元の clone の無い CI でも作る」が残る | 示せる（読む） | 無し | 残課題 |
| V1-2＝CR-7 | Verifier 1・/code-review 1（nit） | 差分テストが MkDocs のフックの経路を通さず、陽性対照も新しい分岐を壊していない | 示せない（差分は出ていない） | 無し——成果物の誤りではなく測定の範囲。測り直した: フックの経路（`build` に `link` を渡す）16 件を足して 65 件・差分 0、新しい分岐を壊す陽性対照（`--mutate-branch`）で差分 28 件 | 残課題（記録を書き直した） |
| CR-9 | /code-review 1（nit） | プロパティテストの「字句として同じ意味に戻せる」は、`<!--` を `<\!--` にしたとき u フラグの正規表現リテラルの中で構文の誤りになる形を見ない | 示せない（いまの生成器のキットに当たらない） | 無し——A3 は「HTML を閉じない」まで | 残課題（主張を「文字列と注釈の中で同じ意味」に弱める候補） |

1 パス目の反証: Verifier 1 は 2 件、/code-review 1 は 9 件（重なり 2）。直す: V1-1＝CR-8・CR-2 の 2 件。

### 2 パス目の採否の表（直す線: 既定）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V2-1＝CR2-1 | Verifier 2・/code-review 2（important） | `KIT_EXTERNAL` は書き方の列挙で、CSS の `image-set("https://…")`・エスケープ `\75rl(…)`・JS の `createElement("link")`＋`setAttribute("href","//…")` などを素通しし、モックが外を読む | 示せる——関門が scratchpad の `cr2probe1614/probe.py` で 3 形とも終了コード 0・出力に `example.invalid` を再現 | A3（デザインシステムで描いたモックも外を読まない） | 直す（デザインシステムで描くときだけ CSP の `<meta>` を置き、書き方に依らず外への要求を止める。列挙にも image-set・CSS のエスケープ・プロトコル相対の URL・Worker・WebSocket・EventSource・sendBeacon を足す） |
| CR2-2 | /code-review 2（nit） | `kit-css-external`・`kit-js-external` の試料が 2 つの書き方を含み、選択肢を 1 つずつ外す変異が生き残る | 示せる（関門が 5 本の変異で実測） | 無し——テストの判別の弱さで、A3 の振る舞いそのものではない | 残課題（V2-1 の直しで足す書き方は 1 つずつの試料にする） |
| CR2-3 | /code-review 2（nit） | 表に無い部品が一覧の列（th）に付くと、誤りの要素が th の前（tr の中）に入り、見出しの列がずれる | 示せない（関門は読みと手順。実測していない） | 無し（A1 は誤りの要素が見えることまで） | 残課題 |
| CR2-4 | /code-review 2（nit） | 計画の差分テストの記録の「回した場所」の旧が取り込む前の SHA のまま・CR-1 の「下の振り分けの表」の指し先が無い | 示せる（読む） | 無し（周の記録） | 記録を直した（計画ファイルだけ） |
| CR2-5 | /code-review 2（nit） | 差分テストの入力に「外部の profile だけ」「デザインシステムの行の値が空」の境目が無い | 示せない（差分は出ていない） | 無し | 残課題 |
| CR2-6 | /code-review 2（nit） | タグの時点の `kit.js` に構文の誤りがあっても生成器は 0 で書き、ページの上の赤い 1 行で汎用に落ちる | 示せない（走らせていない） | 無し——`mock.md` の「デザインシステムで描く」が「描画キットを読み込めない…ときは、その旨を出して汎用の描き方で描く——黙って汎用にしない」と決めた振る舞いどおり | 残課題 |

2 パス目の反証: Verifier 2 は 1 件、/code-review 2 は 6 件（重なり 1）。直す: V2-1＝CR2-1 の 1 件 → 狭いパスを当てる。

### 狭いパスの採否の表

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| N-1 | 狭いパス | CSP（`KIT_CSP`）はナビゲーション（`location.href`）とフォーム送信を止めず、`<base href>` を後から足すのも止めない——描画キットが URL を組み立てて遷移すると、モックが外に出る | 示せる（合成のページで、同じ CSP の `<meta>` で `location.href` と `form.submit()` が外へ遷移した。陽性対照の img の外部 URL は止まった） | 無し——A3 は子リソースの読み込み（`<script src>`・`<link>`・`<img>`・`url(`）を外に向けないことで、それは CSP が止める。遷移は読み込みでない。ただし `mock.md` の「外への要求を止める CSP」の言い方は遷移を含みうる | 人間が決める（推奨: マージする。文言を「外の資源の読み込みを止める」に弱め、`form-action 'none'; base-uri 'none'` を足すかはフォローアップで決める） |
| N-2 | 狭いパス | `KIT_EXTERNAL` に足した `Worker(`・`EventSource`・`sendBeacon`・バッククォートの `//` に、外すと赤になる試料が無い | 示せる（Verifier の変異 4 本が素通り。正規表現の直当てで変異が届くことは示された） | 無し——テストの判別の弱さ。外への読み込みは CSP が止める（`--browser` の CSP の行と陽性対照） | 人間が決める（推奨: マージする。試料を書き方 1 つずつに足すのはフォローアップ） |

### 振り分け（`references/found-lines.md`。周の途中の課題 = 外に出す）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| CR-1 部品のある一覧の列の th・一覧の包みが `ds-part` の `inline-block` で表の配置が崩れる | #1614 /code-review 1 パス目 | 示せる（関門が Chrome で実測） | **直す**（利用者に見える誤り——一覧の列に部品を書くのはふつうの使い方。推奨: マージする（翌朝に直す）。直し方は `#stage th.ds-part, td.ds-part { display: table-cell }`・`[data-list].ds-part { display: block }` をデザインシステムで描くときだけ足す。仕様の穴でない） |
| CR-3 トークンの名前がモックの変数（`--line` など）と重なると汎用の見た目が変わる | #1614 /code-review 1 パス目 | 示せない | 記録だけ |
| CR-4 `--since` の基準の時点に `部品` の列が無いと全部の項目に「変更」の印 | #1614 /code-review 1 パス目 | 示せない | 記録だけ |
| CR-5 索引の `名前` が未決定の部品で種類の引き当てが汎用に落ちる | #1614 /code-review 1 パス目 | 示せない | 記録だけ（release のタグには印が残らない） |
| CR-6 コメント・docstring の「clone の無い CI でも作る」 | #1614 /code-review 1 パス目 | 示せる（読む） | 記録だけ（文言） |
| V1-2＝CR-7 差分テストの範囲 | #1614 Verifier・/code-review 1 パス目 | 示せない | 記録だけ（測り直した） |
| CR-9 プロパティテストの「同じ意味」の言い過ぎ | #1614 /code-review 1 パス目 | 示せない | 記録だけ |
| CR2-2 試料が書き方 2 つを含み変異が生き残る | #1614 /code-review 2 パス目 | 示せる（合成の変異） | 記録だけ（テストの形） |
| CR2-3 表に無い部品の th で誤りの要素が tr に入る | #1614 /code-review 2 パス目 | 示せない | 記録だけ |
| CR2-5 差分テストの境目の入力 | #1614 /code-review 2 パス目 | 示せない | 記録だけ |
| CR2-6 kit.js の構文の誤りで生成器は 0 | #1614 /code-review 2 パス目 | 示せない | 記録だけ（決めた振る舞い） |
| N-1 CSP が遷移・フォーム送信を止めない | #1614 狭いパス | 示せる（合成の敵対的なキット） | 記録だけ（実物のキットに無い書き方——`references/found-lines.md` の (a)） |
| N-2 足した書き方の試料が無い | #1614 狭いパス | 示せる（合成の変異） | 記録だけ（テストの形） |

直す: 1 件（CR-1）——推奨と材料は PR コメント。確認の Issue・フォローアップは親が立てる。

## 手順 8 の記録

- 切り分けの層: 戻す学びは無い（指摘は全部この周の範囲の中。親 Issue の書き方・まとめの基準・spec-loop の切り分けで避けられる形ではない）。焼き戻す学びなし。
- 効いた行: V-03
- 効いた行: V-05
- 効いた行: V-11
- 効いた行: R-02
- 効いた行: R-04

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴の確認の Issue は親が立てる）
