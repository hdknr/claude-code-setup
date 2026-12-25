# Issue #2171: 段のファイルに移した後に残った 3 つの文面の食い違いを直す

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2145 --absent` の起動（2026-12-24）。親 Issue #2145。前の周は #2143（PR #2167）。
- 使った線（出所: cruise の確かめた線——利用者の確認 2026-12-24T10:42:41Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **dev-loop を patch**（3.9.0 → 3.9.1。記述の修正）。
- 確認の Issue #2168・#2169・#2170 は、着手の時点（2026-12-25）でどれも開いていて「直さない」の回答は無い。3 項とも直す。閉じない。

## 変更範囲

触る:

- `plugins/dev-loop/skills/cruise/SKILL.md` — 子プロセスの項（#2168）と版の行
- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 手順 4 の `resume.md` の例外（#2169）と版の行
- `plugins/dev-loop/skills/readiness/SKILL.md` — 版の行だけ
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/dev-loop-design.md` — §8.2 の断りの位置（#2170）と生成ブロック
- `docs/plans/issue-2171.md` — この計画

触らない:

- 手順 3・4 の段のファイルへの移動（#2144）
- readiness のスクリプトと `scripts/test-readiness.py`（並行の周）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（文面だけの直し）
差分テスト: なし（動かして比べる実装が無い）

周の大きさ: 直す文は 3 か所と、同じ食い違いの写し 1 か所（手順 4 の「この項だけは読む」）。`plugins/dev-loop`・`docs/plugins`・`notes`・`scripts` を「段のファイル」「行数を」「改名の項」「新規の周でも」「2 節」で引いて数えた。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と公開サイト。マージは親がする。

## 受入基準

| # | 不変条件 | 経路と確かめ方 |
| --- | --- | --- |
| 1 | cruise の子が報告する段のファイルは、入った段の「読むファイル」の全部だと、どの経路でも言っている | cruise の `SKILL.md` の委譲文の項と子プロセスの項・`prompts/child-cycle.md`。`grep -n "と、読んだ段のファイル" plugins/dev-loop/skills/cruise/SKILL.md` が 0 件 |
| 2 | 新規の周で `resume.md` のどの項を読むかが、どこでも同じ 2 項である | `SKILL.md` の「途中から再開する周」と手順 4・`resume.md` の冒頭・`stage-pr.md`。`grep -n "2 段目が指す改名の項だけ" plugins/dev-loop/skills/dev-loop/SKILL.md` が 0 件 |
| 3 | 設計ドキュメント §8.2 の、手順 5・6 を出す前の `SKILL.md` を述べた段落の全部に断りが掛かり、§8.2 の表と食い違わない | 「どちらにも当たらない」の段落から note の手前まで |
| 4 | #2143 の条件を破らない: 規範が落ちない・`SKILL.md` と `references/` に重複しない・合計文字数が 318,312 字を超えない | 直す前 318,281 字、直した後 318,272 字。`check-context-growth.py` |
| 5 | 歯止めが全部緑で、版が 3 種類の箇所で揃う | 判定は PR 側の CI で見る |

- 生成物: 設計ドキュメント §8.2 の生成ブロック（`python3 scripts/skill-metrics.py --check`）。図の書き出しは無い。
- この環境では証明できないもの・BLOCKED: なし。実験: なし。

## 仕様の穴

なし。

## 既知の限界・決着済みの論点

- 段のファイルを実際に読んだかは、機械では見ない（#2143 で決着済み）。
- 子プロセスの結果の JSON（`child-cycle.py`）の `skill_lines` は `SKILL.md` だけを持つ。段のファイルは報告の本文に書く、と `prompts/child-cycle.md` が決めている（#2143 で決着済み）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2171-stage-wording`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2171`・起点 `origin/main`・base `b6a95a846dc193bc467971d1bd392be31cd74303`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 済み: 実装。次は 1 パス目の関門。

- この周の起票: 0 件
