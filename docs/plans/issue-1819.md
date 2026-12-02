# Issue #1819: CI の spec-loop-tables をジョブに分ける

## 背景

run 46814121603 で `spec-loop-tables` が 878 秒（14 分 38 秒）で律速。次点は `spec-loop-tools` の 572 秒。
#1465 で分けた時点（161 秒）から design-system と screen-spec のテストが同じジョブに足され、29 ステップの直列になった。

## 変更範囲

触る:

- `.github/workflows/plugins.yml` — `spec-loop-tables` のステップを 3 つのジョブに分ける
- `docs/plans/issue-1819.md` — この計画

触らない:

- テストの中身（`scripts/test-*.py`）・プラグイン（版を上げない）・`check-all.py`・`ci-changes.py`
- `docs/plans/issue-1465.md`（過去の周の記録）

依存の追加・更新: なし

## 分け方

| ジョブ | ステップ | run 46814121603 の合計 |
| --- | --- | --- |
| `spec-loop-tables` | design-csv・infra-csv・infra-profile・profile-diff・profile-layers・profile-gate・findings-csv・review-record・findings-by-feature（9） | 約 178 秒 |
| `screen-spec`（新） | check-screens・check-design-diff・screen-gate・write-screens・build-mock・build-mock-design・screen-spec-pages・survey-input-contract（8） | 約 356 秒 |
| `design-system`（新） | design-gate・check-design-system・write-design・build-outputs・build-site・domain-rules・design-sources・handoff・design-system-template・check-design-review・canon-dir（11） | 約 335 秒 |

ステップの名前・コメント・`run:` の行は動かすだけで書き換えない。各ジョブは `runs-on: ubuntu-latest`・`needs: changes`・`if: needs.changes.outputs.skip != 'true'`・`actions/checkout@v7` の `fetch-depth: 0`。

同じことを述べている箇所: ジョブの見出しコメント 1 箇所（`plugins.yml` の中）。`CLAUDE.md` はジョブ名を持たない。

## 乗るデプロイ経路

CI 定義だけ。`docs/plans/` の追加は main への push で Pages に載る（`docs.yml`）。

## 受入基準

不変条件 × 経路:

| # | 不変条件 | 破りうる経路 | 証明手段 |
| --- | --- | --- | --- |
| A | 分割前の `spec-loop-tables` の 28 本の `run:` が、分割後の 3 ジョブにちょうど 1 回ずつある（落ち・重複・ほかのジョブへの迷い込みが無い） | 移すときの取りこぼし・二重の貼り付け・コメントアウト・ほかのジョブへの貼り付け | base と HEAD の `plugins.yml` から `run: python3 scripts/test-*.py` の行をジョブごとに抜いて比べる（base の `spec-loop-tables` の集合 = HEAD の 3 ジョブの和、和の中に重複なし、ほかのジョブの行は不変）。`test-check-all.py`（収録漏れ・コメントアウト） |
| B | 新しい 2 ジョブが `changes` の決まった形の skip を持ち、無条件に数えられる | `needs:` か `if:` の書き間違い・欠落 | `test-check-all.py`（`gated_runs`）と `test-ci-changes.py`（`plugins.yml` の条件と一致） |
| C | 新しいジョブも全履歴を取る（`fetch-depth: 0`） | 貼り忘れ（履歴を読むテストが CI で落ちる） | 差分を読む・PR 側の CI が緑 |
| D | YAML として読めて、GitHub が 3 ジョブを走らせる | 字下げの誤り | PR 側の CI（`gh pr checks`）に 3 ジョブが出て緑 |
| E | 分けた 3 ジョブの最長が 878 秒より明確に短く、PR 全体の最長ジョブが `spec-loop-tables` でなくなる | — | PR 側の CI の実測（PR に貼る） |

未証明: なし（E は PR の CI で測れる。ランナーの混み具合でばらつくのは 1 回の実測の限界として PR に書く）。

生成物: なし（`plugins.yml` は生成物ではない。`skill-metrics.py`・図の書き出しに関わらない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い。A は有限の集合の比較）。

差分テスト: なし（テストの振る舞いは変えず、変えるのは CI の並べ方。A の集合比較が旧と新の突き合わせにあたる）。

仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）。

## 未解決の判断

なし。

## 起票（手順 8）

- この周の起票: 0 件（起票の 3 条件を満たす候補が無い——CR1 は失敗を示せず、CR2 は受入基準の外の nit で PR コメントの残課題に残した。2026-12-02 にマージの可否と合わせて `AskUserQuestion` で訊いたが応答なし）

手順 8 の焼き戻し: 学びなし。切り分けの層も見たが、ジョブの分け方は CI 定義の話で、親 Issue・まとめの基準・spec-loop の切り分けのどれにも戻し先が無い。

## 直す線

既定（出所: 利用者の指示なし・`.claude/dev-loop.md` なし——訊かずに既定。2026-12-02）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1819-split-spec-loop-tables`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1819`・起点 `6bfe658f`・base は `origin/main` を解決した `6bfe658f2d38d78bbbcfff26df9422f34723dca8`
- 実験なし
- 手順 4 完了（実装 `14da8386`）。手元: 受入基準 A の集合比較 OK（28 本 = 9 + 8 + 11、重複なし、ほかのジョブ不変）・pyyaml で 3 ジョブとも `needs: changes` と決まった `if:`・`check-all.py` で `test-check-all.py`・`test-ci-changes.py` OK
- 1 パス目の起点: `14da838620dbc869f9683788c66c4366b3949dac`（関門に渡す前の HEAD）
- 手順 4 の割り目: `AskUserQuestion` で訊いたが 300 秒応答なし——このまま続けた
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet）: 報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/a8b6a100-99de-46d8-863c-8569e01c8184/scratchpad/gate-1819-verifier-1-20261202T081243Z.md`
- `/code-review` 1 パス目: 報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/a8b6a100-99de-46d8-863c-8569e01c8184/scratchpad/gate-1819-code-review-1-20261202T081243Z.md`
- Verifier 1 パス目（終点 `14da8386`）: **反証 0 件**。報告のファイルはヒアドキュメントを拒まれて書けず、返事（SubagentHandback）が全文。A を YAML で集合比較し一致・B・C を確認・`test-check-all.py`・`test-ci-changes.py` 緑。`plugins.yml` を壊す変異は当てていない（本人申告）
- `/code-review` 1 パス目（終点 `14da8386`）: **指摘 2 件**（どちらも nit）。B の陽性対照（写しで `needs: check` にすると 11 本が条件つきに出る）を取った
- 著者の陽性対照: A の集合比較のスクリプトに、写しで `test-handoff.py` を `test-canon-dir.py` に書き換えた `plugins.yml` を当てると NG（重複・集合違い）、本物では OK
- 採否の表で「直す」は 0 件 → 1 パス目の指摘対応の差分は 0 行（`git diff 14da8386 -- ':(top)' ':(top,exclude)docs/plans/issue-1819.md'` が空・`git status --porcelain` は計画ファイルだけ）→ **2 パス目: 該当なし**・**狭いパス: 該当なし**
- PR #1820。PR 側の CI（plugins.yml の run 46841461108、先端 `8dc3b576`）: 22 ジョブすべて success。`spec-loop-tables` 118 秒・`screen-spec` 273 秒・`design-system` 332 秒（D・E）。
  最長のジョブは `spec-loop-render` 490 秒・次が `spec-loop-tools` 474 秒。run 全体（最初のジョブの開始から最後の完了まで）は 564 秒（分ける前の run 46814121603 は 890 秒）。
  `spec-loop-render` だけ開始がほかより約 1 分遅かった（08:28:53。ほかは 08:27:47 前後）——同時実行の上限で待った可能性（CR1）。ジョブの `createdAt` は API が返さず、待ちの原因は確かめていない
- 外部レビュー: 該当なし（`external-reviews.py` が 3。`.claude/dev-loop.md` に宣言が無い）
- マージ: 2026-12-02 に `AskUserQuestion` で可否を訊いたが応答なし——**承認待ちで止めた**（マージしていない）

```dev-loop-gates
周の base: 6bfe658f2d38d78bbbcfff26df9422f34723dca8
関門: Verifier 1 14da838620dbc869f9683788c66c4366b3949dac 反証=0
関門: /code-review 1 14da838620dbc869f9683788c66c4366b3949dac 指摘=2
関門: 2 パス目 該当なし 14da838620dbc869f9683788c66c4366b3949dac
関門: 狭いパス 該当なし
受入基準: A 満たす
受入基準: B 満たす
受入基準: C 満たす
受入基準: D 満たす
受入基準: E 満たす
マージの反映: ドキュメントとプラグインの配布
```

- 効いた行: なし（Verifier の反証 0 件）
- 効いた行: なし（`/code-review` 指摘 1——「とくに見てほしいこと」1 から。委譲文の台帳の行は引いていない）
- 効いた行: なし（`/code-review` 指摘 2——該当なし）

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR1: E はジョブごとの長さしか見ず、ジョブが 22 本に増えて同時実行の上限（20）で待つと run 全体が縮まないかもしれない | 示せない（PR がまだ無い。上限で待った run は手元に無い） | 無し（E はジョブの長さで定義した） | 残課題——PR の実測に run 全体の時間とジョブごとの待ち（`createdAt`→`startedAt`）も貼る |
| CR2: `spec-loop-tables` の見出しコメントが、残した `test-profile-gate.py`（外部の profile の関門）に触れていない | 示せる（`plugins.yml` 543 行） | 無し（動作は変わらない） | 残課題 |
