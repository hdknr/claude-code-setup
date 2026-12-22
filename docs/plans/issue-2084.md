# Issue #2084 計画

不在の周（cruise 親 #2090、`/dev-loop:cruise 2090 --absent`、2026-12-21）。出所: 利用者の確認（台帳の確かめた線）。
線: 直す線 = 既定 ／ 仕様の穴 = 推奨で決めて起票 ／ 実機確認 = Refs でマージ ／ マージ = 関門を通ればマージ ／ マージ前の判断 = 推奨で決めて起票（後退・未達を含む） ／ 周の途中の課題 = 台帳に足して直す。
割り目: 割らない（cruise の周）。

## 周の在り処
- ブランチ: issue/2084-case-number-reuse
- worktree: /Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2084
- 起点: origin/main = 5c4be13efaa851bc504e5512894610f887069df3
- base: 5c4be13efaa851bc504e5512894610f887069df3

## 変更範囲
触る:
- `scripts/test-autopilot-check.py` — spec-exit.md が名指す check-case-reuse.py を、正本の CI が打つものとして `outside` に理由つきで足す（点検の一覧には足さない）
- `plugins/spec-loop/scripts/check-case-reuse.py` — 履歴でテストケースの番号の使い回しを見る検査（新規）
- `scripts/test-check-case-reuse.py` — 回帰テストと変異（新規）
- `scripts/check-all.py` — テストの収録
- `.github/workflows/plugins.yml` — テストの CI ステップ
- `plugins/spec-loop/references/spec-exit.md` — 決まりの節と雛形の箇条
- `CLAUDE.md` — 本体とテストの項
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版 0.186.0 → 0.187.0（能力の追加なので minor）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/spec-loop-design.md` — 生成ブロックがあれば skill-metrics の更新
- `docs/plans/issue-2084.md`
触らない: `check-spec-exit.py`（条件 1 に数えない）・scaffold・dev-loop・他プラグイン。

## 受入基準
| 番号 | 受入基準 |
| --- | --- |
| A1 | 消したテストケースの番号を別の中身で使い回すと、検査が落とす（Issue 本文） |

推奨で決めたこと（仕様の穴）: (1) 2 commit の比べ合いでは置き換えが「変更」と区別できないので、履歴を順に見て「消えた番号が違う行で現れた」を使い回しとする。(2) 条件 1 には数えず、独立のスクリプトにする（履歴が要る・CI は PR の基準を渡す）。(3) 同じ行で戻すのは使い回しでない。理由は spec-exit.md と docstring。

## 不変条件と、それを破りうる経路
| 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- |
| I1 消えた番号が違う行で現れたら 1 | 消した番号を覚えない・中身を比べない・基準の時点を出発点にしない・作業ツリーを見ない | 試料と変異 5 件 |
| I2 使い回しでない履歴は 0 | revert・後の版が置き換えた番号 | 試料 |
| I3 書かない | git・一時ディレクトリ以外 | 読むだけ（docstring） |

生成物: docs の生成ブロックのみ（skill-metrics.py）。プロパティテスト: なし。差分テスト: なし。依存の追加・更新: なし。仕様の振る舞い: 変えない（正本なし）。
複製の数: 規範は spec-exit.md を正にし、docstring・CLAUDE.md は指す。増やす変更/減らす変更: 増やすだけ。
版の上げ方: 0.186.0 → 0.187.0（3 箇所）。マージの直前の取り込みと上げ直しは親が別途頼む。

## 既知の限界・決着済みの論点
- 同じ commit の中の置き換え・`--first-parent` の外・基準より前の使い回しは見ない（docstring）。

## 起票
- この周の起票: 0 件

## 関門の進捗（再開点）
割らない（cruise の周）。
- Verifier 1 パス目（報告 /tmp/gate-2084/gate-2084-verifier-1-20261222T004018Z.md）: 反証 6 件。直した: 浅い clone は 2（6）・試料と変異の追加（3・4）・限界の明記（1・2）・autopilot の一覧から外す（5）。
- /code-review 1 パス目（PR #2100）: 3 件。直した: archive の別の失敗は飛ばす・tar の例外・PR の先端の checkout を明記。
- Verifier 2 パス目（1 パス目の指摘対応 8142aa2a..4b009594。報告 /tmp/gate-2084/gate-2084-verifier-2-20261222T010500Z.md）: 反証 2 件（R1 spec-exit.md の「浅い clone は 2」は `--since` ありで偽・R2 浅い clone と TarError の試料なし）。直さず PR コメントの残課題。
- /code-review 2 パス目: nit 4 件（merge-base・飛ばした commit・cat-file の別の失敗・CI の雛形なし）。直さず PR コメントの残課題。

```dev-loop-gates
周の base: 5c4be13efaa851bc504e5512894610f887069df3
関門: Verifier 1 8142aa2a76ccadda4432cbe5ccc877bdc0966288 反証=6
関門: /code-review 1 e6b214b39cca5e1b7556a5c8e1005c602ff7b3cd 指摘=3
関門: Verifier 2 4b009594cdaf4287bcd4a80c0123692294e5b116 反証=2
関門: /code-review 2 4b009594cdaf4287bcd4a80c0123692294e5b116 指摘=4
関門: 狭いパス 該当なし
受入基準: A1 満たす
マージの反映: ドキュメントとプラグインの配布
```
