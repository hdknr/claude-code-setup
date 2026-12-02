# Issue #1806: spec-loop: spec-review の回の終わりの報告に、追従した成果物をサイトのどの頁で見られるかを添える

#1806 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。#1795 の「やること 4」の残り。

## 周の形

- 利用者が居る周（cruise ではない）。
- **直す線: 既定**（出所: 手順 3 の `AskUserQuestion` に 300 秒答えが無かった——答えが返らなければ `既定`）。

## 変更範囲

触る:

- `plugins/spec-loop/skills/spec-review/SKILL.md` — 手順 7 の「追従した成果物の一覧」に、頁（レビューの目次の項目のアンカー）を添える決まりを足す。版の 2 行
- `plugins/spec-loop/references/tree.md` — 「レビューの目次」の報告の項に、`docs/review.md` が無い正本での書き方を足す
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行だけ（0.150.0 → 0.151.0）
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — spec-loop の版
- `docs/plans/issue-1806.md` — この計画

触らない:

- フック（`templates/mkdocs/`）と `REVIEW_ITEMS`——並びとアンカーは変えない
- `agents/`・ほかのスキルの本文

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

main へのマージ = GitHub Pages の再ビルドとプラグインの配布（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。

## 周の大きさ

同じ決まりを述べる箇所: 2（`tree.md` の「レビューの目次」の報告の項が原本、`spec-review/SKILL.md` 手順 7 は指すだけ）。
分けない理由: 手順 7 は原本を指して書き方の要点だけを持ち、アンカーの表・URL の形は写さない——直すのは原本の 1 箇所に寄る。

## verify の受入基準（不変条件 × 経路）

| # | 不変条件 | 経路 |
| --- | --- | --- |
| A1 | 手順 7 の「追従した成果物の一覧」が、成果物ごとにレビューの目次の項目のアンカーを添えることを求める | spec-review の手順 7 を読む Planner（スキル本体）・autopilot の spec-review の段（同じ `SKILL.md` を読む） |
| A2 | 正本に `docs/review.md` が無い（MkDocs の雛形を使っていない）ときの書き方が決まっている——アンカーを添えずにそう書く。原本（`tree.md`）と手順 7 が食い違わない | 同上 |
| A3 | 手順 7 の指し先（`../../references/tree.md` の「レビューの目次」）が `check-skill-pointers.py` を通る（陽性対照: 指し先の名前を崩すと落ちる） | `check-skill-pointers.py` |
| A4 | アンカーの表・URL の形を手順 7 に写していない（原本は `tree.md` の 1 箇所） | 差分 |
| A5 | 版が 3 種類（`marketplace.json`・`plugin.json`・spec-loop の 7 つの `SKILL.md` の 2 行）で 0.151.0 に揃う | `check-plugin-versions.py` |
| A6 | 歯止めの全部（`check-all.py`）が緑——とくに `test-init-mkdocs.py`（`tree.md` の「レビューの目次」の表と `REVIEW_ITEMS` の突き合わせ）が、`tree.md` に項を足しても通る | `check-all.py` |

- 掛け算: A1〜A6 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（ある場合）に渡す。
- 未証明: なし（散文の決まりで、読む側が従うかは Eval の範囲。この周では Eval を回さない——受入基準は決まりがあることで、従わせることではない）。
- 生成物: `SKILL.md` の測定値の生成ブロック（`skill-metrics.py`）は dev-loop の `SKILL.md` だけを測る——spec-loop の `SKILL.md` は対象外。図の書き出し: なし。→ **生成物なし**（`skill-metrics.py --check` は回す）。
- プロパティテスト: なし（散文の決まりの追加で、入力の空間を持たない）
- 差分テスト: なし（振る舞いを変えない周ではない——報告に項目を足す）

## 未解決の判断・確認待ち

なし。

## 起票

- この周の起票: 0 件

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1806-review-report-anchors`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1806`・起点 `83bce0b1`・base は `origin/main`（`refs/remotes/origin/HEAD`）を解決した `83bce0b1223f22cb6cbe339caa3171685a694560`
- 交絡を潰した手順: 実験なし
- 1 つ目の割り目: `AskUserQuestion` に 300 秒応答なし → このまま続けた
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `…/scratchpad/gate-1806-verifier-1.md`）と `/code-review`（high。報告 `…/scratchpad/gate-1806-code-review-1.md`）を `514ccda36a4de69045ec52e1a3206f8069e4c754` に当てた。**1 パス目の指摘対応の起点 = この SHA**
- 1 パス目の結果: Verifier 反証 0 件（規定の穴の指摘 1 件 V1-1。読んだ行数 260・20）、`/code-review` 指摘 6 件（CR1-1〜CR1-6）。どちらも報告のファイルに終わりの印つきで在った
- 1 パス目の指摘対応: V1-1/CR1-1・CR1-2・CR1-5 を直した（`4fc010b1`）
- 2 つ目の割り目: 1 つ目の割り目と手順 3 の問いが 2 度続けて応答なしだったので訊かずに続けた（申告）
- 2 パス目: Verifier（sonnet。報告 `…/scratchpad/gate-1806-verifier-2.md`）と `/code-review`（high。報告 `…/scratchpad/gate-1806-code-review-2.md`）を `4fc010b191397532ebccb0a2a37d13058867c740` に当てた
- 2 パス目の結果: Verifier 反証 0 件、`/code-review` 指摘 8 件（CR2-1〜CR2-8）。どちらも報告のファイルに終わりの印つきで在った
- 狭いパスの起点（2 パス目の指摘対応を始める直前の HEAD）: `4fc010b191397532ebccb0a2a37d13058867c740`
- 狭いパスの終点（2 パス目の指摘対応の最後のコミット）: `87337741f5c3aacb067c152bfaf0e81985c10447`

### 関門の記録

```dev-loop-gates
周の base: 83bce0b1223f22cb6cbe339caa3171685a694560
関門: Verifier 1 514ccda36a4de69045ec52e1a3206f8069e4c754 反証=1
関門: /code-review 1 514ccda36a4de69045ec52e1a3206f8069e4c754 指摘=6
関門: Verifier 2 4fc010b191397532ebccb0a2a37d13058867c740 反証=0
関門: /code-review 2 4fc010b191397532ebccb0a2a37d13058867c740 指摘=8
関門: 狭いパス 4fc010b191397532ebccb0a2a37d13058867c740 87337741f5c3aacb067c152bfaf0e81985c10447 反証=1
関門: 当て直し 69c389ed1289fabaaa50bdb50bdb51f31d92f3d8 045667588700b375dfb9a7163e8a8649f8307867 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- アンカーの表は `tree.md` だけに置き、手順 7 は指す——写しを作らない（採った。周の大きさの理由）。
- autopilot では手順 7 の報告を出す起動が、どの成果物を直したかを文脈に持たない（#1793 の CR1-6 の残課題のまま）——A1 の経路「autopilot の spec-review の段」は、同じ `SKILL.md` を読むところまでで、一覧が届くことは守らない（CR1-4。採らなかった——この周の範囲の外）。
- `docs/review.md` に印があっても、0.150.0 より前のフックのままなら印は描かれない（CR1-3）——条件にフックの版を入れない（採らなかった——フックの取り込みは `tree.md` の移行の手順 4 が受け持つ。残課題）。

### 採否の表（1 パス目）

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V1-1/CR1-1 `shared/infra.drawio`・`build/mock/v<n>/index.html` がどの「出どころ」にも無く、当てる項目が決まらない | 示せる——`tree.md` の表の出どころの列に両パスが無い（`infra.svg`・`requirements/mocks/` だけ） | A1 | 直す |
| CR1-2 手順 7 の条件（`docs/review.md` の有無）と原本（印の有無を含む）が食い違う | 示せる——`SKILL.md` 530 行と `tree.md` 1278 行の文面 | A2 | 直す |
| CR1-3 0.150.0 より前のフックでは印が描かれない | 示せない（この周で走らせて見ていない） | 無し | 残課題 |
| CR1-4 autopilot では一覧が利用者に届かない（既存） | 示せる——#1793 の CR1-6 | 無し（計画の経路の書き方の問題で、成果物の基準ではない） | 残課題 |
| CR1-5 `review.html#review-<名前>` に表のアンカー `review-ui` を入れると `review-review-ui` | 示せる——`tree.md` 1276 行と表の列の値 | A1 | 直す |
| CR1-6 コミットに `Fixes #1806` が無い | 示せる | 無し | 残課題（PR の本文に `Fixes #1806` を書く） |

### 採否の表（2 パス目）

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR2-1 `requirements/er.drawio` が当て先の補いに無い（報告の見本も） | 示せる——表の出どころは `requirements/er.svg` だけで、補いは `infra.drawio` だけを名指していた | A1 | 直す（drawio のソースは書き出しの項目、と一般の形にした。報告の見本は追従の成果物に入らないので扱わない） |
| CR2-2 `/` で終わる出どころの下のファイルが当たるか書いていない | 示せる——`requirements/screens/data/*.csv`（追従する画面の表）は出どころの文字列に無い | A1 | 直す |
| CR2-3 印の空白の有無で目次が無いと誤読する | 示せる——フックの `MARKER` は `\s*` で空白を問わない（`spec_loop_pages.py` 98 行） | A2 | 直す |
| CR2-4 `use_directory_urls: true` では URL の形が違う | 示せない（この周で走らせていない） | 無し（アンカーは添わる） | 残課題 |
| CR2-5 `review.md#<アンカー>` は `docs/` 直下のページからしか効かない | 示せない（この周で走らせていない） | 無し | 残課題 |
| CR2-6 生成したモックがモックのページに載るのは screen-spec のフックを登録した正本だけ | 示せない | 無し | 残課題 |
| CR2-7 回の終わりの時点ではサイトがまだ古い | 示せない | 無し | 残課題 |
| CR2-8 コミットに `Fixes #1806` が無い（CR1-6 と同じ） | 示せる | 無し | 残課題（PR の本文に書く） |

### 採否の表（狭いパス）

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V3-1 `tree.md` の「`<!--`・`:`・`-->` の前後の空白は問わない」は偽——フックの `MARKER` は `spec-loop` と `:` の間の空白を許さない（`<!-- spec-loop : review -->` は描かれない） | 示せる——`spec_loop_pages.py` 98 行の正規表現と、`python3 -I` での 3 つの入力の判定 | A2 | 直す（利用者の指示 2026-12-02「A2を修正してマージ」。`04566758` で直し、当て直しの Verifier 反証 0 件——フックの `MARKER` に 8 つの入力を `python3 -I` で当てて文面と一致） |

## 手順 8

- 切り分けの層: 学びなし（範囲の決まりの補いで、仕事の切り方に戻す偏りは無い）
- 効いた行（採否の表の指摘ごと。台帳 `references/line-registry.csv`）:
- 効いた行: V-03
- 効いた行: R-02
- 効いた行: なし
- 焼き戻す学び: なし
