# Issue #1785 — 葉のプラグインだけの PR で、重いジョブを skip する

## 変更範囲

触る:

- `.github/workflows/plugins.yml` — `changes` ジョブを足し、`check` と `changes` 以外のジョブに決まった形の `needs:`・`if:` を付ける。`test-tab-match.py` を `check` へ移す
- `scripts/ci-changes.py` — 差分から「全部回すか」を決める分類器（新規）
- `scripts/test-ci-changes.py` — 上の回帰テスト（新規。変異テストを含む）
- `scripts/test-check-all.py` — #931 の歯止め（`gated_runs`）が決まった形だけを許す
- `scripts/check-all.py` — `test-ci-changes.py` を収録する
- `CLAUDE.md` — 新しいスクリプトの記載
- `docs/plans/issue-1785.md` — この計画

触らない:

- `plugins/` 配下（`merge-pr.py` の `SKIPPED` を通過と読む扱いは変えない——決まった形の skip は通過と読んでよい）
- `.github/workflows/docs.yml`・`release.yml`
- 版（プラグインの中身を変えないので bump 不要）

依存の追加・更新: なし

## デプロイ経路

CI 定義の変更。main へのマージで次の PR から効く。プラグインの配布は起きない（`plugins/` を触らない）が、`.claude/dev-loop.md` の宣言どおり `マージの反映: ドキュメントとプラグインの配布` を記録に書く。

## 決めたこと（利用者に `AskUserQuestion` で訊き、300 秒応答なしで推奨を採った。2026-12-01）

- #931 の歯止めは**決まった形だけ許す**: 無条件に走る `changes` ジョブ（`scripts/ci-changes.py` を走らせる）と、`needs: changes`（か `[changes]`）・`if: needs.changes.outputs.skip != 'true'`（`${{ }}` で包んでもよい）の組だけを無条件と数える。ほかの `if:`・`needs:` は今までどおり赤
- 条件は「`skip` が `true` でなければ走る」の向きにする（実装中に決めた）——`full == 'true'` の向きだと、`changes` の `outputs:` の写しを崩しただけで重いジョブが全部黙って SKIPPED になる
- `test-tab-match.py` は `check` ジョブへ移す

## 調べたこと（実測）

- 葉以外のジョブで走るスクリプト（`ci-changes.py audit` の数え方で 83 本）のうち、手元の `check-all.py` のトレースの記録（`.git/check-all-cache`、全 83 本に記録あり）で、
  `plugins/{dev-loop,spec-loop,screen-spec,design-system,platform-spec}/` と `scripts/` の外を読んだのは `test-tab-match.py`（orca・cmux の `SKILL.md`）だけ
- トレースの盲点（`os.stat`・hook の入らない子・git の状態）は `check-all.py` の docstring のとおり。git に依るのは `test-intake-code.py` の 1 本（一時リポジトリ）
- `merge-pr.py` は `SKIPPED` を通過と読む（`CHECK_PASS`）

## 分類の規則（`scripts/ci-changes.py`）

- **軽い（重いジョブを飛ばしてよい）パス**: `plugins/orca/`・`plugins/cmux/`・`plugins/workspace-setup/`・`.claude-plugin/marketplace.json`・`docs/`・`scripts/test-tab-match.py`
- 差分の全ファイルが軽いパスに当たるときだけ `skip=true`。**1 つでも外れれば `skip=false`**（表に無いパスは全部回す側）
- `pull_request` 以外のイベント（main への push）は必ず `skip=false`
- 差分が取れない（git の失敗・base が無い）・差分が空なら `skip=false`
- `GITHUB_OUTPUT` に `skip=<true|false>` を書く。終了コードは引数の誤りのほか 0（分類の失敗も全部回す側に倒す）

## 受入基準

不変条件と、それを破りうる経路:

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| 1 | 葉のプラグインだけを触った PR では `check`・`changes` 以外が SKIPPED になる | 分類器の誤り・`if:` の書き損じ | 分類器のテスト。PR 自体で実測（下の 7） |
| 2 | 重いプラグイン・`scripts/`（`test-tab-match.py` 以外）・`.github/`・表に無いパスを触った PR では全ジョブが走る（陽性対照） | 軽いパスの glob が広すぎる・前方一致の誤り（`plugins/orca-x/`・`docs` という名のファイル以外） | 分類器のテスト（パスごと・境界） |
| 3 | main への push では全ジョブが走る | イベントの判定漏れ | 分類器のテスト（`push`・空・未知のイベント） |
| 4 | 分類できない（git 失敗・空の差分）なら全部回す | 例外で `skip` が書かれない・`true` に倒れる | 分類器のテスト（偽の git・base 無し） |
| 5 | 葉のファイルを読むテストを重いジョブに置くと赤 | 後から重いジョブのテストが orca などを読む | 静的: 重いジョブのテストのソースに葉の名前（`orca`・`cmux`・`workspace-setup`）が無いこと（`marketplace.json` は試料の名前として重いテストに現れるので静的には見ない）（`test-ci-changes.py`。陽性対照: `test-tab-match.py` を重いジョブに戻すと赤）。動的: `ci-changes.py audit` がトレースの記録で軽いパスを読んだ重いジョブのテストを名指す（手元用。CI からは呼ばない） |
| 6 | #931 の歯止めは、決まった形以外の `if:`・`needs:` を今までどおり赤にする | 許す形の判定が緩い（値の部分一致・`if:` だけ・`needs:` だけ・別の出力名・2 つ書く・`changes` ジョブが条件つき・`changes` ジョブが分類器を走らせない・別ファイルの `changes`） | `test-check-all.py` の変異と試料。既存の `mutation-claim`（`if: false`・`needs: [check]` を足す）も赤のまま |
| 7 | 葉だけの PR で重いジョブが実際に SKIPPED になり、必須チェックが pending にならず、`merge-pr.py` が通過と読む | ブランチ保護の必須チェックの扱い・GitHub の `needs`/`if` の評価 | `main` にブランチ保護もルールセットも無い（`gh api …/branches/main/protection` が 404、`…/rulesets` が `[]`。2026-12-01）ので必須チェックは無い。`merge-pr.py` の `CHECK_PASS` は `SKIPPED` を含む。**SKIPPED の実測は、この周のブランチに積んだ docs だけの検証用 PR（draft。確かめたら閉じる）で取る**——`pull_request` は PR の側のワークフローで走るので、この周の `plugins.yml` が効く |
| 8 | `test-check-all.py` が緑のまま | 歯止めの改変 | `check-all.py` |

規定同士の交点: 1×6（許した形のジョブが SKIPPED になっても歯止めは緑）・4×6（`changes` の出力が空なら全部走る向きの条件だけを許す）・3×6（push では SKIPPED にならない）・5×2（静的の歯止めは重いジョブだけを見る）。

未証明:

- なし（7 は検証用 PR で実測する。取れなければ BLOCKED として扱う）

生成物: なし（drawio・`SKILL.md` の測定値に触れない）
プロパティテスト: なし（分類は有限の規則で、境界の例を列挙して当てる）
差分テスト: なし（振る舞いを変える周）

直す線: 既定（出所: `.claude/dev-loop.md` に行が無く、訊く時点で利用者が不在のため既定）

周の大きさ: 同じことを述べる箇所は 4（`ci-changes.py` の規則・`test-check-all.py` の許す形・`plugins.yml` の各ジョブ・`CLAUDE.md`）。規則の原本は `ci-changes.py` の docstring に置き、ほかは指す。分けない理由: 分類器と許す形は片方だけでは CI が赤になる。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1785-ci-skip-leaf-plugins`、worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1785`、
  起点 `d34050c2`、base `origin/main` = `d34050c2188a4020ddcc2ac124be8c1f30824240`
- 関門: 1 パス目 Verifier（`8623285d`）反証 2 件・/code-review（`8623285d`）指摘 8 件。1 パス目の指摘対応の起点: `8623285d`。
  報告: Verifier は返事のみ（報告のファイルはガードに拒否されて書けなかったと本人が報告）、/code-review は `scratchpad/code-review-1.md`
- 1 パス目の指摘対応: 直す 5 件を直した（下の採否の表）。成果物 `a842f4c0`
- 2 パス目: Verifier（`a842f4c0`）反証 2 件・/code-review（`a842f4c0`）指摘 7 件。報告は `scratchpad/verifier-2.md`・`code-review-2.md`
- 2 パス目の指摘対応の起点（狭いパス）: `a842f4c0`、終点 `0ffb0229`。直す 3 件（下の 2 パス目の採否の表）
- 狭いパス: Verifier（`a842f4c0`→`0ffb0229`）反証 4 件（反証 5 は確認）。報告は `scratchpad/verifier-narrow.md`。狭いパスの指摘は直さず人間が決める（下の狭いパスの採否の表）
- 次: PR の前の歯止め（依存・仕様・形式検査）→ push → PR → 受入基準 7 の検証用 PR
- 実装の後の割り目: 利用者が不在（直前の AskUserQuestion が 300 秒応答なし）のため訊かずに続けた。2 パス目の前の割り目も同じ理由で訊かない
- 交絡を潰した手順: 実験なし（トレースの記録は観測で、主張は「記録のある範囲で外を読まない」まで）

```dev-loop-gates
周の base: d34050c2188a4020ddcc2ac124be8c1f30824240
関門: Verifier 1 8623285d 反証=2
関門: /code-review 1 8623285d 指摘=8
関門: Verifier 2 a842f4c0 反証=2
関門: /code-review 2 a842f4c0 指摘=7
関門: 狭いパス a842f4c0 0ffb0229 反証=4
受入基準: 1 満たす
受入基準: 2 満たさない 判断=利用者の指示（2026-12-01。PR #1789 でマージを指示）
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たさない 判断=利用者の指示（2026-12-01。PR #1789 でマージを指示）
受入基準: 7 満たす
受入基準: 8 満たす
マージの反映: ドキュメントとプラグインの配布
```

- 受入基準 2・6 は狭いパスの VN-4・VN-1 で満たしていない。利用者がマージを指示した（2026-12-01）。直しは #1791
- 受入基準 7 の実測: 検証用の draft PR #1790（base は #1789 のブランチ、差分は `docs/plans/verify-1785.md` だけ）の run 46569932360 で、`changes` のログが `skip=true: 差分の 1 件が全部軽いパス`、
  重い 18 ジョブが SKIPPED、`check`・`changes` は pass。#1789 自身（`scripts/`・`.github/` を触る）は 21 pass（skipping は docs の deploy だけで PR では常にそう）。#1790 は閉じてブランチを消した
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` が 3）

## 既知の限界・決着済みの論点

- 静的の歯止め（受入基準 5）は名前の字句しか見ない（プラグインは名前、`scripts/` のファイルは文字列のパスの形）。`docs/` と `marketplace.json` は試料の名前として重いテストに現れるので静的には見ない——`audit` のトレースが見る。トレースは CI に無いので手元でだけ効く
- `merge-pr.py` の `SKIPPED` を通過と読む扱いは変えない（決まった形の skip は意図した通過）
- 分類のジョブの `actions/checkout` 自身の振る舞いは `gated_runs` が見ない（`classifier_shape` の docstring の「守らないもの」）
- `check-all.py` の docstring の「取りこぼしの砦は PR 側の CI」は、軽いパスだけの PR では重いジョブが走らないことを添えた。軽いパスは重いジョブのテストが読まないものなので、手元のキャッシュと CI の skip は同じ前提（入力が変わっていない）に乗る

### 1 パス目の採否の表

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR1: `LIGHT` に重いプラグインを足しても静的の歯止めも契約も緑（`LEAF_RE` の直書き） | 示せる（/code-review が外の複製で `plugins/dev-loop/` を足して両方 rc=0） | 2・5 | 直す（名前を `LIGHT` から作る・陽性対照 5 本・名前を作れない軽いパスは `DYNAMIC_ONLY` と一致） |
| CR2 / V-v2: 分類器の `run:` に `--paths` を直書きしても `gated_runs` が緑 | 示せる（両関門が外の複製で rc=0） | 6・2 | 直す（`classifier_shape`: `run:` は決まった引数の 1 本だけ） |
| V-v1: `outputs:` を `${{ 'true' }}` に固定しても緑 | 示せる（Verifier が外の複製で「すべて通った」） | 6 | 直す（`outputs:` はその step の `skip` を写す形だけ・`id:` と一致） |
| V-v3: `skip=true` を書くステップを足しても緑（既知の限界に載せていた） | 示せる（Verifier） | 6 | 直す（v1・v2 と同じ形の固定で塞がる。既知の限界から外し、`uses:` だけ残す） |
| CR3: `audit` が前の形の記録（`<名前>.json`）を読む | 示せる（手元のキャッシュに format 1 の `test-worktree-scripts.py.json` が実在） | 5 | 直す（今の形だけを読む・契約と変異） |
| CR4: `audit` が軽いパスの親のディレクトリの一覧を当たりにしない | 示せない（該当 0 件） | 無し | 残課題 |
| CR5: `git diff` の非 ASCII のパスが引用符で包まれ軽くならない | 示せない（該当 0 件。安全側） | 無し | 残課題 |
| CR6: テストの一時リポジトリの commit が大域の git 設定に左右される | 示せない（この環境で再現しない） | 無し | 残課題 |
| CR7: `CLAUDE.md` が `LIGHT` の一覧を写している | 示せる（`CLAUDE.md` の該当行） | 無し | 残課題 |
| CR8: コミットに `Fixes #1785` が無い | 示せる | 無し | 残課題（PR の本文に `Fixes #1785` を書く。コードは変えない） |
| V-2: 計画の「77 本」と audit の「83 本」 | 示せる | 無し | 残課題（計画の記述は直した。関門は計画を検査しない） |

### 2 パス目の採否の表

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V2-R1 / CR2-1: 写しの行を `outputs:` の外（おとり）に置き `outputs:` を固定値にしても緑 | 示せる（両関門が文字列を差し替えた `gated_runs` で無条件のまま、おとり無しの対照は赤） | 6 | 直す（`outputs:` の直後の 1 行だけが写し・`skip:` の鍵は 1 本） |
| V2-R2 / CR2-2: `shell:`・step の `env:`・`working-directory:`・`container:`・最上位の `defaults:`・`env:` で走るものを変えても緑 | 示せる（両関門が `--part registry` rc=0 を確かめた。Actions で skip=true が出るかは未確認） | 6 | 直す（分類のジョブの鍵の許可リスト・`uses:` は checkout だけ・最上位の `env:`・`defaults:` があれば認めない） |
| CR2-7: `is_light` が `strip()` するので ` docs/evil.py` が軽い | 示せる（`decide` に渡すと skip=true） | 2 | 直す（`strip()` を外す・契約と変異） |
| CR2-3: audit が記録の `format` の値を見ない | 示せない（いま format 2 だけ） | 無し | 残課題 |
| CR2-4: `gated_scripts` が `run: |` のブロックの本文を数えない | 示せない（該当の 2 本は別の行でも走る） | 無し | 残課題 |
| CR2-5: `gated_runs` の docstring の「値を読まない」が `classified_skip` と食い違う | 示せる（docstring の行） | 無し | 残課題 |
| CR2-6: `static_guard` が `scripts/` に無いファイルを黙って飛ばす | 示せない（該当 0 件） | 無し | 残課題 |

### 狭いパスの採否の表

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| VN-1: フロー形式の `with: {ref: …}`・`{repository: …}`・別名・式を分類のジョブの checkout に書いても `gated_runs` が無条件のまま（ブロック形式は断る） | 示せる（合成の workflow を `gated_runs` に通して受理。Actions で skip=true が出るかは未確認） | 6 | 人間が決める（満たしていない受入基準として PR に名指す） |
| VN-2: 許可リストの鍵ごと・`uses:` の前方一致・`WORKFLOW_WIDE_KEYS` の `env` を崩す変異 13 本を契約が殺さない | 示せる（変異で契約が緑のまま。陽性対照の試料つき） | 無し（歯止めのテストの強さ） | 人間が決める |
| VN-3: `outputs:` の 2 つの確かめが相互に冗長で、重複キーの試料が無い | 示せる（2 本とも外した変異が緑） | 無し | 人間が決める |
| VN-4: `decide` が空白だけのパスを捨てるので、`' '` という名前のファイルを足すと skip=true | 示せる（`decide('pull_request', ['docs/a.md', ' '])` が True） | 2 | 人間が決める（満たしていない受入基準として PR に名指す。行は差分の外の既存の行ではなくこの周の新しい行） |

### 効いた行

1 パス目と 2 パス目の /code-review は指摘ごとに「とくに見てほしいこと」の番号を添えた。Verifier は項の番号を添えた。

- 効いた行: R-04
- 効いた行: R-05
- 効いた行: R-01
- 効いた行: R-02
- 効いた行: V-01
- 効いた行: V-05
- 効いた行: V-06

- この周の起票: 1 件（#1791。狭いパスの VN-1・VN-4 を直す。利用者が承認）
