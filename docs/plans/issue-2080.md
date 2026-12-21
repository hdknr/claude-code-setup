# Issue #2080 計画

不在の周（cruise 親 #2090、`/dev-loop:cruise 2090 --absent`、2026-12-21）。出所: 利用者の確認（台帳の確かめた線）。
線: 直す線 = 既定 ／ 仕様の穴 = 推奨で決めて起票 ／ 実機確認 = Refs でマージ ／ マージ = 関門を通ればマージ ／ マージ前の判断 = 推奨で決めて起票 ／ 周の途中の課題 = 台帳に足して直す。
割り目: 割らない（cruise の周）。

## 周の在り処
- ブランチ: issue/2080-cruise-parent-direct-merge
- worktree: /Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2080
- base: origin/main = 173c7206408ab896806ea2d07b289489518036e6

## 変更範囲
触る:
- `plugins/dev-loop/skills/dev-loop/scripts/merge-pr.py` — 検査 0 本のままが続けば `--timeout` を待たず 5 で止める（`--no-checks-wait`）
- `plugins/dev-loop/skills/cruise/SKILL.md` — 親が `gh pr merge` を直に打たない・0 以外は判断待ち・検査 0 本は不在でマージしない
- `scripts/test-merge-pr.py` — 回帰テスト
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版 3.3.0 → 3.4.0（新しい任意オプションを足すので minor）
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2080.md`
触らない: `check-gates.py`・台帳（ledger.py）・他プラグイン。

## 受入基準（Issue 本文の案から）
- A1 cruise の親が `merge-pr.py` を経ずに `gh pr merge` を打たない（止めて直に打つ形を含む）。0 以外（5・3 など）で戻ったら `利用者の判断待ち:` にして止める。経路: 親の手順（cruise SKILL.md §4 の 4）だけ。親の挙動は散文の規定でしか縛れない（未証明: 実際の親が従うか。人間レビューに回す）。
- A2 検査が 0 本の PR は、不在の cruise ではマージしない（止まって名指す）。経路: `merge-pr.py` 直（`--no-checks-wait` 経過で 5）・親の手順（判断待ちにする）。
- A3 偽の `gh` で再現できる部分は回帰テスト。`scripts/test-merge-pr.py` に 0 本のまま続く試料を足し、既存の変異「検査 0 本を通過と読む」の KILLS に載せる。

生成物: なし。プロパティテスト: なし（入力空間の広い不変条件が無い）。差分テスト: なし（振る舞いを変えない周ではない。既定 300 秒で既存の挙動を短縮するが受入基準でない）。依存の追加・更新: なし。仕様の振る舞い: 変えない（正本なし）。
複製の数: 規範は cruise SKILL.md 1 箇所と merge-pr.py の docstring 1 箇所。分けない。
増やす変更/減らす変更: 増やすだけ。

## 関門の進捗（再開点）
- 周の状態: 実装コミット 52839b43（Verified: tests）。check-all 実行中。次: Verifier・/code-review の 1 パス目。

## 不変条件と、それを破りうる経路
| 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- |
| I1 cruise の親は merge-pr.py を経ずに gh pr merge を打たない | 親が merge-pr.py を kill して直に打つ／待ちが長いとき／照合だけ通して打つ | cruise SKILL.md §4 の 4 の規定（散文。構造では縛れない＝未証明は人間レビュー） |
| I2 merge-pr.py が 0 以外で戻り、マージが済んでいなければ（9 はマージ済み。7・8 は MERGED かを見る）、親は台帳の行を `利用者の判断待ち:` にして止める | 5・3・4・10・11・12・13 のどれで戻っても | 同上の規定 |
| I3 検査が 0 本の PR を、merge-pr.py はマージしない | 0 本のまま待つ（既存: --timeout で 5）／新: --no-checks-wait で早く 5 | merge-pr.py の classify_checks "none"・待ちの分岐 |
| I4 検査が途中で現れたら 0 本の計時を戻す（走り始めた CI を誤って打ち切らない） | 0 本→pending→none の反復 | none_since の戻し |
| I5 既存の挙動（--no-checks-wait が --timeout より長い・無指定の短い timeout）は変わらない | 既存試料 | 既定 300 秒 |

## 既知の限界・決着済みの論点
- 親の挙動は散文の規定でしか縛れず、実際の親が従うかは未証明（人間レビューに回す）。
- 「CI の無いリポジトリで不在の cruise が決してマージしない」のは意図（Issue の受入基準）。マージしてよいかは利用者が決める。
- `--no-checks-wait` の既定 300 秒は推奨で決めた値（CI の起動が 300 秒を超える遅いリポジトリは `--no-checks-wait` を延ばす）。

- この周の起票: 0 件（起票候補なし。確認の Issue も立てていない）

## 1 パス目の採否（Verifier F1・F2、/code-review R1〜R5）
| 指摘 | 実物で示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| F1/R3 I4（計時を戻す）をテストが守らない | 示せる（変異 else:pass でスイート全部合格） | I4・A3 | 直す（試料と変異 2 本を足した） |
| F2/R1 規定が 9（マージ済み）と食い違う | 示せる（文面と docstring の 9） | I2 | 直す（マージ済みを先に見る） |
| R2 note が 0 本以外の 5 にも付く | 示せる（文面） | I2 | 直す |
| R4 --no-checks-wait に nan・負値の検査なし | 示せない（実データなし） | 無し | 残課題 |
| R5 子・手順 7 には同じ規定が無い | 示せない | 無し（Issue は親が対象） | 残課題 |
| 軽微 help の文言 | — | 無し | 直した |

## 関門の進捗（再開点）
- Verifier 1 パス目: 反証 2 件（直した）／ /code-review 1 パス目: 5 件（3 件直した・2 件残課題）。報告: /tmp/claude-503/gate-2080-verifier-1-20261221.md ・ gate-2080-code-review-1-20261221.md
- 1 パス目の指摘対応の起点 c7f3efd9。指摘対応はコミット済みでない場合は直後にコミットする。
- 2 パス目（Verifier・/code-review）と狭いパス: 未実施（この報告時点）。

## 2 パス目の採否（Verifier V1〜V3、/code-review R1〜R4）
| 指摘 | 実物で示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V1 既定 300 秒を守る試料が無い（default=0 の変異が素通り） | 示せる（変異で赤 0 件） | I5 | 直す（既定のままの試料を足した） |
| V2/R2 新しい試料の余裕が薄い（偽 gh が 0.09 秒遅れると落ちる） | 示せる（遅延を足して測った） | 無し（テストの安定） | 直す（0 本 3 回ずつ・待ち 1.0 秒に。余裕を広げた） |
| V3 計画の I2 が直した規定と食い違う | 示せる | I2 | 直す（計画ファイル） |
| R1 9 で Issue が閉じない場合が `merged` に黙って落ちる | 示せない（実データなし。既存の grouping.md と同じ扱い） | 無し | 残課題 |
| R3 7 で gh が読めない場合の既定 | 示せない | 無し | 残課題 |
| R4 --timeout < --no-checks-wait の 5 に「のまま」が出ない | 示せるが安全側（マージしない） | 無し | 残課題 |
