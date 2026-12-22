# Issue #2085: scaffold: 仕様レビューを抜けていない仕様から旗で Issue の本文を作る（#1963 の 2）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.188.0 → 0.189.0。旗の追加——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前の取り込みと上げ直しは親がする。
- 後続（#2086・#2087・#2088）が頼る約束: **旗の名前は `--draft`（値なし）**、**本文の印は `## 仕様` の `- 基準コミット: ` の行の直後の `- 草案: ` で始まる行**（仕様レビューの周 `仕様レビューの周: 回 <N>` を含む）、索引（`issues.json`・`partners.json`）の項目の `"draft": {"round": <N または null>}`。引く道具は `rebuild-scope.py --drafts`。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — 旗 `--draft`・草案の印（本文・索引）・docstring
- `plugins/spec-loop/scripts/rebuild-scope.py` — `--drafts`（草案の Issue を引く）
- `scripts/test-scaffold-draft.py`（新規）— 試料と変異
- `scripts/test-rebuild-scope.py` — `--drafts` の試料と変異
- `scripts/check-all.py` — 新しい回帰テストの登録
- `.github/workflows/plugins.yml` — 新しい回帰テストの登録
- `plugins/spec-loop/references/handoff-issue.md` — 草案の印
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 旗の使いどころ
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2085.md` — この計画

触らない:

- 既定の流れ（旗なし）の出力・dev-loop プラグイン・`spec-review` の記録の形・`review_gate` の判定そのもの
- 草案から抜けた後の作り直しの自動化（人が `rebuild-scope.py --drafts` と基準コミットを手がかりに決める）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（旗の有無・関門の組み合わせは決定的な試料と変異で見る）

周の大きさ: 1 つの決まり（旗 `--draft` と草案の印）を実装・文書・試料に写す周。分けない理由: 実装と文書が食い違うため。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（入口）——`scaffold.py` の書く生成・`--dry-run`。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 利用者が旗 `--draft` を渡したときだけ、仕様レビューを抜けていない（最後の実行が抜けていない・抜けた後に入力が変わった）仕様から Issue の本文を作れる。本文は抜けていないことと基準コミットを言う | 試料（書く生成・`--dry-run`） |
| 2 | 既定の流れ（旗なし）は変わらない。旗なしは同じ入力で止まり、旗ありでも抜けていて変更も無ければ旗なしと同じバイト | 試料（不変・陽性対照） |
| 3 | 旗は記録の関門だけを緩める（条件 1・基盤要件・画面・記録が読めない・`--check`/`--red-check`/`--upto` との併用は変わらず止まる） | 試料 |
| 4 | 草案の Issue は `rebuild-scope.py --drafts` で引ける | 試料（本物の scaffold の本文） |
| 5 | 文書（`handoff-issue.md`・`scaffold/SKILL.md`・docstring）が実装と食い違わない | 文面 |
| 6 | 版が 3 か所で揃い、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロックは変わらない（`--check` で確認済み）。図の書き出しは無い。

## 差分テスト

差分テスト: なし。理由: 旗なしの出力が前と同じバイトであることは、旗なしの試料（受入基準 2）と既存の `test-scaffold.py`・`test-scaffold-partners.py` の全試料で見る。

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決めた（確認の Issue は下の表。閉じない・閉じる語で指さない）:

| # | 決めたこと（推奨） | 確認の Issue |
| --- | --- | --- |
| 1 | 旗 `--draft`（値なし）は記録の関門だけを緩める。条件 1・基盤要件・画面・ケースの網羅は変えない | #2106 |
| 2 | 草案の印は `## 仕様` の `- 草案: `（基準コミットの直後）と索引の `draft` の鍵。引く道具は `rebuild-scope.py --drafts` | #2107 |
| 3 | 抜けていて入力も変わっていなければ旗があっても印を付けない（旗なしと同じバイト） | #2108 |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2085-scaffold-draft-flag`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2085`・起点 `origin/main`・base `65f34c5d8d63f9dc7e98264e91c031bcf670c348`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- 確認の Issue（仕様の穴の推奨）: #2106・#2107・#2108。

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。確認の Issue は仕様の穴の推奨の記録で、件数に数えない）
- （手順 8 で書き足す）
