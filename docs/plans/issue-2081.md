# Issue #2081 計画

不在の周（cruise 親 #2090、`/dev-loop:cruise 2090 --absent`、2026-12-21）。出所: 利用者の確認（台帳の確かめた線）。
線: 直す線 = 既定 ／ 仕様の穴 = 推奨で決めて起票 ／ 実機確認 = Refs でマージ ／ マージ = 関門を通ればマージ ／ マージ前の判断 = 推奨で決めて起票（後退・未達を含む） ／ 周の途中の課題 = 台帳に足して直す。
割り目: 割らない（cruise の周）。

## 周の在り処
- ブランチ: issue/2081-workflow-less-repo-merge-wait
- worktree: /Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2081
- base: origin/main = c095d72d8db746ca7761f8193547ab9850e1f4d3

## 変更範囲
触る:
- `plugins/dev-loop/skills/dev-loop/scripts/merge-pr.py` — ワークフローが 1 本も無いと判定できれば検査 0 本が 60 秒続いた後に 5
- `plugins/dev-loop/skills/dev-loop/scripts/check-unattended-env.py` — `--cruise` に `PR 側の CI` の点検
- `plugins/dev-loop/skills/cruise/SKILL.md` — 点検と 5 の文面の追記
- `scripts/test-merge-pr.py` — 回帰テスト
- `scripts/test-check-unattended-env.py` — 回帰テスト
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版 3.4.2 → 3.5.0（新しい点検と止め方を足すので minor）
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2081.md`
触らない: `check-gates.py`・台帳（ledger.py）・他プラグイン。

## 受入基準（Issue 本文の案から）
- A1 起動時の点検（`check-unattended-env.py --cruise`）が、既定ブランチへの PR で走るワークフローが無い（判定できない）リポジトリで「PR 側の CI が無いのでマージまで進めない」と名指す。
- A2 `merge-pr.py` は、ワークフローが 1 本も定義されていないと判定できるとき 1 時間（`--timeout`）も `--no-checks-wait` も待たず名指して止まる。判定できなければ今までどおり待つ。

推奨で決めた値（仕様の穴。確認の Issue に起票）:
- 点検の「無い」の判定はファイルだけ（`.github/workflows` の `.yml/.yaml` が無い・`pull_request` を書いたものが無い）。組織の必須のワークフロー・`on:` の細部は見ない。不在は要対処、居る cruise は人が見る。
- `merge-pr.py` は最初の読みでは止めず、0 本のまま `--no-workflow-wait`（既定 60 秒）続いたら止める（Verifier R1: Actions 以外の CI は遅れて付く）。判定は `gh api repos/{owner}/{repo}/actions/workflows` の `total_count == 0` かつ PR が `.github/workflows/` を触らない。止め方は終了コード 5（親は 0 以外を判断待ちにする既存の規定）。

生成物: なし。プロパティテスト: なし（入力空間の広い不変条件が無い）。差分テスト: なし（振る舞いを変えない周ではない）。依存の追加・更新: なし。仕様の振る舞い: 変えない（正本なし）。
複製の数: 規範は merge-pr.py の docstring・check-unattended-env.py の docstring・cruise SKILL.md の 3 箇所。#2080 の `--no-checks-wait` の隣に置く。分けない（小さい追記）。
増やす変更/減らす変更: 増やすだけ。

## 受入基準の判定
| 番号 | 内容 | 判定 |
| --- | --- | --- |
| A1 | 起動時の点検が、PR で走るワークフローが無いリポジトリで「PR 側の CI が無いのでマージまで進めない」と名指す | 満たす（pr_ci_items と試料・変異 2 本） |
| A2 | merge-pr.py がワークフロー 0 本と判定できれば待たず名指して止まる（判定できなければ待つ） | 満たす（0 本が --no-workflow-wait 続いた後に 5。最初の読みでは止めない——外部 CI のため。試料と変異 1 本） |

## 不変条件と、それを破りうる経路
| 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- |
| I1 ワークフローが無いと判定できれば 0 本が --no-workflow-wait 続いた後に 5 | merge-pr.py 直 | workflowless・試料 |
| I2 判定できなければ待つ（gh 失敗・API 不正・PR のファイル不明・100 件で切れた） | 同上 | None を返す・試料 |
| I3 この PR が workflows を足すなら「無い」と言わない | 同上 | startswith 判定・試料 |
| I4 検査が走っていれば（pending）待って通す | 同上 | 既存の分岐・試料 |
| I5 起動時の点検が無い・PR で走らないを名指し、あれば良い、読めなければ判定できない | `--cruise` の点検 | pr_ci_items・試料 |
| I6 `--cruise` でなければ出さない | 点検 | gather の分岐・試料 |

## 既知の限界・決着済みの論点
- 組織の必須ワークフロー・Rulesets 由来の検査は、リポジトリの定義に現れないので点検は「無い」と言いうる（名指しは人が見る）。
- `workflows` API は既定ブランチの定義。PR が最初のワークフローを足す形だけ、PR のファイルで救っている。

## 関門の記録・1 パス目の採否
- Verifier 1 パス目（起点 2e714052）: 反証 3 件。報告 /tmp/claude-503/g2081/gate-2081-verifier-1-20261222.md
| 指摘 | 示せるか | 受入基準 | 採否 |
| --- | --- | --- | --- |
| R1 外部 CI が遅れて付くと最初の読みで止めて後退 | 示せる（P1） | A2（判定できなければ待つ） | 直す（--no-workflow-wait 60 秒） |
| R2 100 件の試料が無い | 示せる（変異） | A2 | 直す（試料を足した） |
| R3 on: の外の pull_request で偽の良い・.YML | 示せる | A1 | 残課題（docstring が「走る保証ではない」と書く） |
- /code-review 1 パス目（起点 2e714052 の後の ab12e956）: 指摘 1 件（F1 既定 60 秒を押さえる試料が無い）。直した（試料から明示を外した）。報告 /tmp/claude-503/g2081/gate-2081-code-review-1-20261222.md
- 1 パス目の指摘対応の起点: ab12e956。
- Verifier 2 パス目（6e6d2dc8）: 反証 4 件。/code-review 2 パス目: 指摘 2 件（C1=V2 試料に引数、C2=V3 head が変わったら計時を戻す）。報告 gate-2081-verifier-2-20261222.md・gate-2081-code-review-2-20261222.md
| 指摘 | 示せるか | 受入基準 | 採否 |
| --- | --- | --- | --- |
| V1 既定を上げても赤にならない | 示せる（60 秒を実時間で待つ試料が要る） | A2 | 残課題（試料が 1 分以上かかる。--no-workflow-wait の配線と既定 60 は読めば分かる） |
| V2/C1 試料に引数の付け忘れ | 示せる | A2 | 直す |
| V3/C2 head が変わっても計時を戻さない | 示せる | A2 | 直す（試料を足した） |
| V4 docstring・計画の文言が古い | 示せる | 無し（文言） | 直す |
- 2 パス目の指摘対応の起点: 6e6d2dc8。

## 狭いパス（起点 6e6d2dc8 → 終点 124c136b）
- 反証 3 件。人間が決める（直さない）。報告 /tmp/claude-503/g2081/gate-2081-narrow-1-20261222.md
  1. push での数え直しが `--no-checks-wait` の計時も戻す（#2080 の挙動が変わる）が docstring と試料に無い（変異 M4 が緑）。上限は --timeout で、マージの側には倒れない。
  2. none_head の変異が MUTATIONS・KILLS に無い（試料 1 件だけが殺す）。
  3. V1（既定 60 秒を押さえる試料）の残課題の理由は手間で、argparse の既定を読む安い試料がありうる。
- 残課題（PR コメントに写す）: R3（on: の外の pull_request・.YML）／V1／狭いパス 1〜3。

## 関門の記録
```dev-loop-gates
周の base: c095d72d8db746ca7761f8193547ab9850e1f4d3
関門: Verifier 1 2e7140520af05054d6c0bcfd32f387b2e9068ee8 反証=3
関門: /code-review 1 ab12e956afe0cd35e798d60ec02a6faad60d9bba 指摘=1
関門: Verifier 2 6e6d2dc8e24ac424003f89eb30332709041174da 反証=4
関門: /code-review 2 6e6d2dc8e24ac424003f89eb30332709041174da 指摘=2
関門: 狭いパス 6e6d2dc8e24ac424003f89eb30332709041174da 124c136bec83e31b2cd31beac333d425ecac7db9 反証=3
関門: 狭いパス 124c136bec83e31b2cd31beac333d425ecac7db9 1459fe6b38d58c6e5728de6f3ca0869c2e32a9b4 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 手順 8
- 切り分けの層: 戻し先（親 Issue・spec-loop）は無し。merge-pr.py と点検の小さな追加。
- 焼き戻す学び: 学びなし。外部レビュー: 該当なし（`外部レビュー:` の宣言なし）。
- 仕様の穴: 推奨で決めた 2 点を確認の Issue に起票。
- この周の起票: 1 件（確認の Issue）

- 狭いパス 2 回目（124c136b → 1459fe6b。試料の名前の文言だけ）: 反証 0 件。報告 /tmp/claude-503/g2081/gate-2081-narrow-2-20261222.md
