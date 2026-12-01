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
| 新 | `29e92260623ff6cfbf0de1d65908dd39c0baee9e`（2 パス目の指摘対応の終点。1 回目は実装のコミット `b7094186` の直前の作業ツリーで回し、2 パス目の指摘対応で `build-mock.py` の `DESIGN_STYLE` を変えたので、終点の直前の作業ツリーで回し直した——そのあと変えたのは計画ファイルだけ） |
| 入力の出どころ | 生成——`scripts/test-build-mock.py` の正本の試料（`base_files()`。名指さない案件。版 1・版 2）と、外部の profile を名指さない試料のうち一覧・タブ・描き方の差し替えを含むもの。`scripts/test-build-mock.py` の `CASES` の全 37 件（ページを書くもの 20 件）。案件の正本は 1 件ごとに 1 つだけ作り、旧と新を同じ正本に当てる（正本のコミットの SHA が旧と新で同じになるように） |
| 正規化した項目 | 生成器の版の文字列（`screen-spec 0.17.0` / `screen-spec 0.17.1`）——版を上げるのはリポジトリの決まりで、ふるまいではない。出力の中の一時ディレクトリのパス（旧と新でプラグインの写しの場所が違う）。ほかはバイトのまま |
| 結果 | 2 回とも比べた 37 件・差分 0 件・一覧に無い差分 0 件（終了コード・標準出力と標準エラー・ページのバイト）。最初の版の差分テスト（旧と新で正本を別々に作った）は、正本のコミットの SHA が違って 19 件の差分になった——正本を共有する形に直した |
| 回した場所 | リポジトリの外（scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1766-mock-list-part-display`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1766`・起点 `e3f29597`・base（`origin/main` = `refs/remotes/origin/HEAD`）`e3f2959779c983539884536274615a0c7a02f253`
- 割り目（手順 4）: 割らない（cruise の周）
- 1 パス目の起点（1 パス目の関門に渡した時点の HEAD）: `41a381d18d0628bd2235ea33c7a34e1fe612eef9`
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1766-verifier-1-20261201T003503Z.md`（sonnet・`dev-loop:dev-loop-verifier`）
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1766-code-review-1-20261201T003503Z.md`（high）
- Verifier 1 パス目（sonnet・`dev-loop:dev-loop-verifier`。呼び出しの結果は「報告を届けずに終わった」の形で、報告はファイルに終わりの印つきで届いた）: 反証 0 件。テンプレート 260 行を読んだと報告（`wc -l` と一致）。差分テストを自分で取り出した旧と新に当て直して差分 0、陽性対照（名指さない案件だけに `<!--x-->` を足す変異）で 20 件の差分を検出。差し込み 11 の「承認済みの変更の一覧」の 6 本は一部未確認と返ったので、親が 6 本を走らせた（確定のコミット `7868492d` は計画ファイルだけ・計画以外のコミット `b7094186` の祖先・一覧は `なし`・確定の後に一覧の節の変わった行なし・未コミットなし）
- /code-review 1 パス目（high）: 指摘 2 件（CR1-1・CR1-2。どちらも nit）。採否は下の表
- 1 パス目の指摘対応: CR1-1 を直す（差し替えの描き方が作る td の試料と行を足す）。CR1-2 は残課題
- 1 パス目の指摘対応のコミット: `230f1585f0d03a692825ef055b182b95b1162e9a`（`--browser` 19 項目・陽性対照 11 件・失敗 0 件。直す前は、CR1-1 の変異（`|| node.tagName === "TD"` を消す）を入れた写しで 17 行・NG 0 行——直した後は同じ変異が陽性対照として NG になる。`check-all.py` 緑）
- 1 パス目の指摘対応の差分: 0 行でない（`git diff 41a381d1 -- ':(top)' ':(top,exclude)docs/plans/issue-1766.md'` が `scripts/test-build-mock-design.py` を出す）→ 2 パス目を回す
- 割り目（手順 6）: 割らない（cruise の周）。残っているもの: Verifier 2 パス目と /code-review 2 パス目の両方
- 2 パス目で経路一覧を再導出: 指摘対応はテストの試料と行だけで、本体に入口を足していない。新しい未証明なし・生成物の該当なし（変わらず）
- Verifier 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1766-verifier-2-20261201T011929Z.md`（sonnet）
- /code-review 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1766-code-review-2-20261201T011929Z.md`（high）
- Verifier 2 パス目（sonnet。結果は「報告を届けずに終わった」の形で、報告はファイルに終わりの印つき）: 反証 0 件。差分テストの陽性対照を別の形（名指さない案件の `STYLE` の値）で当てて 20 件の差分を検出、承認済みの変更の一覧の 6 本を全部走らせて反証なし
- /code-review 2 パス目（high。分岐した背景の実行で、報告はファイルに終わりの印つき）: 指摘 4 件（CR2-1〜CR2-4。どれも nit）。周の base の `build-mock.py` で `browser_rows` を回して 19 行中 #1766 の 5 行が NG（td の 2 行も直す前に赤）を実測
- 2 パス目の指摘対応の起点（狭いパスの起点）: `86cbbcff514b6dc327cebb66be0772181993aa7c`
- 2 パス目の指摘対応: CR2-1 を直す（`DESIGN_STYLE` の包みの規則を `:not(th):not(td)` に狭め、S-007 の試料の 3 つ目のセルに `data-list="I-015"` を付け、陽性対照「包みの規則を表のセルにも当てる」を足した——その変異で td の I-011 の行が NG、直した版で `--browser` 19 項目・陽性対照 12 件・失敗 0 件）。CR2-2・CR2-3 は残課題、CR2-4 は計画の記録だけ直した。差分テストを回し直して 37 件・差分 0 件、`check-all.py` 緑
- 2 パス目の指摘対応の終点（狭いパスの終点）: `29e92260623ff6cfbf0de1d65908dd39c0baee9e`
- 狭いパス: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1766-narrow-1-20261201T021145Z.md`（sonnet）
- 狭いパス（sonnet。結果は「報告を届けずに終わった」の形で、報告はファイルに終わりの印つき）: 反証 0 件・観察 1 件（N1）。独立に設計した変異 4 本のうち 3 本が赤、`:not(td)` だけにする変異（th の除外を外す）が素通り——th に `data-list` を付ける試料が無い。素通りの変異は Chrome の最小の HTML で th が block になることを陽性対照として示した
- PR #1788 を作った（先端 `a3de193c`）。PR 側の CI: 20 pass・1 skipping（deploy）。`mergeable` = MERGEABLE
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- 手順 7（マージ）は親がする（cruise の周）
- 直す線: 既定（出所: cruise の台帳の確かめた線）
- 不在の線（出所: cruise #1632 の台帳の確かめた線）: 仕様の穴 = 推奨で決めて起票・マージ = 関門を通ればマージ・周の途中の課題 = 外に出す・マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 交絡を潰した手順: `--browser` の新しい 3 行は、直す前（周の base の `build-mock.py`）で 3 行とも NG、直した後で OK（同じ試料・同じ Chrome）。新しい行が試料の都合で緑になっていないことは、本体の 3 か所を 1 つずつ戻す陽性対照（`BROWSER_MUTATIONS` の #1766 の 3 件）がそれぞれの行を NG にすることで見た。差分テストは、旧と新で正本を別に作った最初の形が差分を出した（比較が鈍くないことの足場）。陽性対照（新に挙動の変更を入れて差分が出る）は Verifier が設計する
- 実験の記録（2 パス目の /code-review の実測を足す）: 周の base の `build-mock.py` に 1 パス目の指摘対応の後のテスト（19 行）を当てると、#1766 の 5 行（th の I-011・th の I-012・td の I-011・td の I-012・I-015）が NG でほかは OK。陽性対照は #1766 の 5 件。
- 実験の記録（1 パス目の前）: `--browser` 直す前 17 項目のうち新しい 3 行が NG（`I-011` の見出し `inline-block` 幅 87.8 / 列の td 503.6・`I-012` の誤りの要素が見出しのセルの前（`errorPart`）・`I-015` の包み）。直した後 17 項目・陽性対照 9 件・失敗 0 件

```dev-loop-gates
周の base: e3f2959779c983539884536274615a0c7a02f253
関門: Verifier 1 41a381d18d0628bd2235ea33c7a34e1fe612eef9 反証=0
関門: /code-review 1 41a381d18d0628bd2235ea33c7a34e1fe612eef9 指摘=2
関門: Verifier 2 86cbbcff514b6dc327cebb66be0772181993aa7c 反証=0
関門: /code-review 2 86cbbcff514b6dc327cebb66be0772181993aa7c 指摘=4
関門: 狭いパス 86cbbcff514b6dc327cebb66be0772181993aa7c 29e92260623ff6cfbf0de1d65908dd39c0baee9e 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR1-1 受入基準 1・3 の経路「差し替えの描き方（ctx）が作る th/td」を `--browser` のどの行も見ていない（本体の `\|\| node.tagName === "TD"` を消しても落ちない） | 示せる——その変異を入れた写しで `browser_rows` を 1 回回して 17 行・NG 0 行（`scratchpad/cr1/one-mutant.py`） | 1・3（td の経路の証明が無い） | 直す（試料の描き方の差し替えに td の表を足し、`--browser` に行と陽性対照を足す） |
| CR2-1 部品のある項目の `data-list` を持つ td・th は、`#stage [data-list].ds-part`（詳細度 1,2,0）が `#stage td.ds-part`（1,1,1）に勝って `display: block` で描かれる | 示せる——/code-review が S-007 の試料の 3 つ目のセルに `data-list`（部品 TextField）を付けて `browser_rows` を回し、そのセルの計算した `display` が `block`・td の I-011 の行が NG（`scratchpad/cr2/probe2.py`） | 1（経路「差し替えの描き方が作る th/td」——部品を持つ描き方の td が表のセルでない） | 直す（包みの規則を `#stage [data-list].ds-part:not(th):not(td)` に狭め、試料と陽性対照を足す） |
| CR2-2 CI で回る原本の突き合わせが片向き（`DESIGN_STYLE` の規則が mock.md にあることだけを見て、`DESIGN_STYLE` から規則を消しても緑） | 示せない（読解による。走らせていない） | 無し（原本と本体の写しの整合。ふるまいは `--browser` が見る） | 残課題 |
| CR2-3 原本（mock.md）と docstring は誤りの要素をセルの中に入れる場面を「一覧の列の見出し」だけと書き、描き方の差し替えが `data-item` を付けた td を書いていない。計画の経路「差し替えの描き方（ctx）が作る th/td」も、ctx の口は th/td を返さないので言い方が実物と違う（描き方のコードが自分で作る th/td） | 示せる（文面） | 無し（文面。ふるまいは変わらない） | 残課題 |
| CR2-4 計画の「交絡を潰した手順」「実験の記録」に、1 パス目の指摘対応で足した td の 2 行が直す前に NG になるかが無い | 示せる（計画ファイル） | 無し（周の記録——関門は計画ファイルを検査しない） | 記録だけ直す（計画ファイル。成果物ではない） |
| N1（狭いパス）`:not(th)` の側を守る行が無い——`:not(td)` だけにする変異が `--browser` を素通りする（試料の `data-list` は td にしか付かない） | 示せる（狭いパスが本体の写しで `browser_rows` を回して NG 0 行。その変異は Chrome の最小の HTML で th を block にする） | 無し（本体は th を除外している。試料の穴） | 人間が決める（狭いパスの指摘）——振り分けは記録だけ（下の「手順 8」） |
| CR1-2 `PARTS` の I-031 のコメント（前後の空白・未決定の印の説明）が、足した I-012・I-015 の行の後ろに移って、それらを説明しているように読める | 示せる（`scripts/test-build-mock-design.py` の `PARTS`） | 無し（テストの注釈。判定は変わらない） | 残課題 |

## 手順 8

### 周の途中の課題の振り分け（`references/found-lines.md`）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け | 理由 |
| --- | --- | --- | --- | --- |
| CR1-2 `PARTS` の I-031 のコメントの位置 | #1766 /code-review 1 パス目 | 示せる（文面） | 記録だけ | 文言（テストの注釈） |
| CR2-2 原本と本体の CSS の突き合わせが片向き | #1766 /code-review 2 パス目 | 示せない | 記録だけ | 試料の穴（ふるまいは `--browser` が見る） |
| CR2-3 原本と docstring が td を書いていない・計画の経路の言い方 | #1766 /code-review 2 パス目 | 示せる（文面） | 記録だけ | 文言 |
| N1 `:not(th)` の側を守る試料が無い | #1766 狭いパス | 示せる（変異が素通り） | 記録だけ | 試料の穴（本体は正しい）。後退を示さない（周の base には包みの規則そのものが無い） |

- 切り分けの層: 学びは「経路に挙げた描き方の差し替えの th/td を、試料が持たないまま受入基準に書いた」——戻し先は親 Issue の書き方でも spec-loop の切り分けでもなく、計画の経路の数え方（この周の中で直した）。作業者向けの層に足すものは無し
- 焼き戻す学び: なし（CLAUDE.md・Skill に足すものは無い。非自明な事実として、`test-build-mock.py` の `make_repo` が S-008 の描き方をコミットの後に書き直すことは、テストのコメントに残した）
- 効いた行: R-01（CR1-1——差し替えの描き方の td の経路を試料が持たないこと）
- 効いた行: なし（CR1-2）
- 効いた行: R-01（CR2-1——td の data-list で block になることを試料で実測）
- 効いた行: R-02（CR2-2）
- 効いた行: R-02（CR2-3）
- 効いた行: R-01（CR2-4）
- 効いた行: V-05（N1——変異を当てて素通りを示した）
- この周の起票: 0 件（不在の cruise の周。起票は親の判断で、子は立てない）
