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

- この周の起票: 0 件（マージの前に起票の候補を利用者に訊いて確定する）

## 直す線

既定（出所: 利用者の指示なし・`.claude/dev-loop.md` なし——訊かずに既定。2026-12-02）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1819-split-spec-loop-tables`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1819`・起点 `6bfe658f`・base は `origin/main` を解決した `6bfe658f2d38d78bbbcfff26df9422f34723dca8`
- 実験なし

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
