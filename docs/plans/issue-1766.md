# Issue #1766 — デザインシステムで描くモックの一覧の列の見出し（#1614 CR-1・CR2-3 のフォローアップ）

作り直しの元: #1765

## 何をするか

`plugins/screen-spec/scripts/build-mock.py` のデザインシステムで描くモック（`DESIGN_APP` と、名指した案件だけに足す `<style>`）で、

1. 部品のある一覧の列の `<th>`（と一覧の包み `[data-list]`）に付く `ds-part` が、描画キットの `.ds-part { display: inline-block }` で表のセルとして並ばなくなるのを、
   デザインシステムで描くときだけ足す CSS（`#stage th.ds-part, #stage td.ds-part { display: table-cell } #stage [data-list].ds-part { display: block }`）で戻す。
2. 表に無い部品が th・td に付いているとき、誤りの要素（div）を th の前（tr の中）ではなく、セルの中の先頭（`node.insertBefore(part, node.firstChild)`）に入れる。

名指さない案件のモックは前と同じバイト（足すのは `if kit` の分岐の中だけ。`APP` を変えない）。

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — `DESIGN_APP` の誤りの要素の入れ先、デザインシステムで描くときだけの `<style>`、docstring の 1 行
- `plugins/screen-spec/references/mock.md` — 原本の 2 行（誤りの要素の入れ先・セルの表示）
- `scripts/test-build-mock-design.py` — `--browser` の行と陽性対照（変異）、試料の `部品`（I-012 に表に無い部品・I-015 に部品）
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — screen-spec の版
- `plugins/screen-spec/skills/` — 版の 2 行だけ
- `docs/plans/issue-1766.md` — この計画

触らない:

- `APP`（汎用の描き方）・`STYLE`——名指さない案件のバイトを変えない
- design-system の描画キット（`build-outputs.py` の `.ds-part`）——表のセルの扱いはモックの側の事情で、キットの見本の頁では th に付けない
- `scripts/test-build-mock.py`——名指さない案件の `--browser` は変わらない（直すのはデザインシステムで描く部分だけなので、行は `test-build-mock-design.py --browser` に足す。Issue の受入基準の「`scripts/test-build-mock.py --browser`」は、親の依頼で「該当する方」と指定された）

依存の追加・更新: なし
仕様の振る舞い: 変えない（このリポジトリに spec-loop の正本は無い）

## デプロイ経路

main へのマージで、プラグインの配布（marketplace）と GitHub Pages。`.claude/dev-loop.md` の宣言は `ドキュメントとプラグインの配布`。

版: screen-spec を patch で上げる（0.17.0 → 0.17.1。不具合の修正）。マージの直前に main が進んでいれば、main の先端の版から patch で 1 つ上げた値に上げ直す。

## 受入基準（不変条件 × 経路）

| # | 不変条件 | 破りうる経路 | 守り方・証明手段 |
| --- | --- | --- | --- |
| 1 | デザインシステムで描くとき、部品のある一覧の列の見出し（th）は表のセル（`display: table-cell`）で、x 座標と幅が同じ列の td と同じ | 描画キットの `.ds-part { display: inline-block }`（キットの CSS は案件ごとに違う）・汎用の描き方が作る一覧の見出し（`listTable`）・差し替えの描き方（`ctx`）が作る th/td | 名指した案件だけに足す `<style>`（`#stage th.ds-part, #stage td.ds-part`。詳細度でキットの `.ds-part` に勝つ）。`test-build-mock-design.py --browser` の行で Chrome の計算した `display` と座標を見る。直す前に赤・直した後に緑 |
| 2 | 部品のある一覧の包み（`[data-list]`）は `display: block` | 同上 | 同じ `<style>` の 2 つ目の規則。`--browser` の行（I-015） |
| 3 | 表に無い部品が th・td に付いているとき、誤りの要素はそのセルの中の先頭に入り、見出しの行の子はどれも th のまま（余分なセルができない）。th・td でない項目は今までどおり項目の前 | `DESIGN_APP` の `drawPart` の失敗の分岐（一覧の列の見出し・差し替えの描き方の td） | `--browser` の行（I-012 の見出しの中の誤りの要素・見出しの行の子・ずれ）。I-060（ボタン）の既存の行が、項目の前のままを見る |
| 4 | 名指さない案件のモックは前と同じバイト | `render_html` の `kit` の無い分岐・`APP`・`STYLE` | `test-build-mock.py`（引数なし）の同じバイトの確かめと、base の生成器と比べたバイトの一致（下の「生成物」） |
| 5 | 既存のデザインシステムで描く振る舞い（部品の印・色・遷移・入力・CSP・同じバイト・外を読まない）が変わらない | 同じ `DESIGN_APP`・`render_html` | `test-build-mock-design.py`（引数なしと `--browser`）の既存の行と陽性対照がそのまま緑 |
| 6 | 版が 3 種類で揃い、上がっている | 版の上げ忘れ | `check-plugin-versions.py`・`check-version-bump.py`（`check-all.py`） |

必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に × 1・2 パス（2 パス目が「該当なし」なら 1 パスの 2 つ）。

証明できないもの（未証明）: なし——Chrome と node が手元にある（`--browser` で回す）。Chrome 以外のブラウザ（Safari・Firefox）の表の描き方は測らない（受入基準は Chrome の実測で書いた）。

生成物: 該当なし（このリポジトリの生成物——図の書き出し・`SKILL.md` の測定値——を触らない。モックはテストの中で作るもので、コミットしない）。名指さない案件のバイトは受入基準 4 で見る。

プロパティテスト: なし（入力の空間が広い不変条件が無い——直すのは CSS の 2 規則と分岐 1 つで、試料の形で決まる）。

## 差分テスト

差分テスト: あり——受入基準 4（名指さない案件のモックが前と同じバイト）。受入基準に足す行: 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す）。

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `e3f2959779c983539884536274615a0c7a02f253` の木（`git archive` でリポジトリの外に取り出す） |
| 新 | （回した時点の成果物の SHA を書く） |
| 入力の出どころ | 生成——`scripts/test-build-mock.py` の正本の試料（`base_files()`。名指さない案件。版 1・版 2）と、外部の profile を名指さない試料のうち一覧・タブ・描き方の差し替えを含むもの。件数は回した後に書く |
| 正規化した項目 | なし（バイトのまま比べる） |
| 結果 | （回した後に書く） |
| 回した場所 | リポジトリの外（scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1766-mock-list-part-display`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1766`・起点 `e3f29597`・base（`origin/main` = `refs/remotes/origin/HEAD`）`e3f2959779c983539884536274615a0c7a02f253`
- 割り目（手順 4）: 割らない（cruise の周）
- 直す線: 既定（出所: cruise の台帳の確かめた線）
- 不在の線（出所: cruise #1632 の台帳の確かめた線）: 仕様の穴 = 推奨で決めて起票・マージ = 関門を通ればマージ・周の途中の課題 = 外に出す・マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 交絡を潰した手順: （実験の後に書く）

```dev-loop-gates
周の base: e3f2959779c983539884536274615a0c7a02f253
```

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
