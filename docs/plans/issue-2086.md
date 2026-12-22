# Issue #2086: scaffold: 版の中の 2 つの commit の差分を機能ごとに出す（#1963 の 3）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.189.0 → 0.190.0。読むだけのモードの追加——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前の取り込みと上げ直しは親がする。
- 後続（#2088）が頼る約束: **旗は `scaffold.py --since <基準コミット> [--to <commit>] [--json]`（読むだけ）**、本体は `spec-since.py`（直に呼んでもよい）、`--json` のキーは `since`・`to`・`features`・`unmatched`・`unattached`・`qa`（形は `spec-since.py` の docstring の「JSON」）、終了コードは 0／3（機能単位で突き合わせられないものがある）／2。
  #2085 の草案の印（`- 草案: `・索引の `draft`）・`rebuild-scope.py --drafts` とは重ならず、基準コミットは草案の本文の `- 基準コミット: ` の行をそのまま `--since` に渡す。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/spec-since.py`（新規）— 差分の本体
- `plugins/spec-loop/scripts/scaffold.py` — 旗 `--since`・`--to`・`--json`（読むだけのモードを本体に渡す）・docstring
- `plugins/spec-loop/references/handoff-issue.md` — 「版の中の差分（`--since`）」
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 草案の後の使いどころ
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-spec-since.py`（新規）— 試料と変異
- `scripts/check-all.py` — 新しい回帰テストの登録
- `.github/workflows/plugins.yml` — 新しい回帰テストの登録
- `CLAUDE.md` — 新しいスクリプトとテストの一覧
- `docs/plans/issue-2086.md` — この計画

触らない:

- 既定の流れ（旗なし）の出力・`check-case-reuse.py`・dev-loop プラグイン・`spec-review` の記録の形
- Issue の状態による振り分け（#2088）・手で起こした Issue の印（#2087）・Q&A 表のマージ（#2089。済み）
- 機能のオブジェクトの変更（型・エンドポイント）・連携先・土台の差分

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（番号の突き合わせは決定的な試料と変異で見る）
差分テスト: なし。理由: 旗の無い周の出力が前と同じバイトであることは、`scaffold.py` の旗の分岐が `args.since is not None` の枝だけで、既存の `test-scaffold*.py`（全試料）と `test-scaffold-draft.py` が旗なしの周を見るので、それで足りる。

周の大きさ: 1 つの決まり（版の中の 2 つの commit の差分）を実装・文書・試料に写す周。同じ規範を述べる箇所は `handoff-issue.md`・`spec-since.py` の docstring・`scaffold.py` の docstring・`scaffold/SKILL.md`・`CLAUDE.md` の 5 つ。分けない理由: 実装と文書が食い違うため。

生成物: `skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` の測定値で、この周は触らない。図の書き出しは無い。生成物なし。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（入口）——`spec-since.py` の直の呼び出しと、`scaffold.py --since`。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 基準コミットと別の commit（か作業ツリー）を渡すと、機能ごとにテストケースの追加・変更・撤去と、回答が変わった Q&A の行（とその行を根拠にする機能・ケース）が出る | 試料（直・`scaffold.py`・`--json`・`--to`・作業ツリー） |
| 2 | 機能の節が組み替わったとき（分かれた・まとまった・題が変わった・id の付け直し・中間表現が無い）は、自動で分けずに名指しして 3。その機能は機能ごとの一覧に出さない | 試料（陽性対照と、題が違う撤去と追加の陰性対照） |
| 3 | 読むだけ。作業ツリー・履歴を変えない。`scaffold.py --since` は本文も契約も書かず、ほかのモードの旗とは組めない（2） | 試料 |
| 4 | 旗の無い既定の流れは変わらない | 既存の `test-scaffold*.py` |
| 5 | 文書（`handoff-issue.md`・docstring・`SKILL.md`・`CLAUDE.md`）が実装と食い違わない | 文面 |
| 6 | 版が 3 か所で揃い、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決めた（確認の Issue は下の表。閉じない・閉じる語で指さない）:

| # | 決めたこと（推奨） | 確認の Issue |
| --- | --- | --- |
| 1 | 入口は `scaffold.py --since`（読むだけ。本体は `spec-since.py`） | #2110 |
| 2 | 機能の単位は中間表現の `id`、ケースの持ち主は `ref`・決定表の行・`acceptance` | #2111 |
| 3 | 組み替わりは終了コード 3、突き合わせられない機能は機能ごとの一覧に出さない | #2112 |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2086-scaffold-since`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2086`・起点 `origin/main`・base `d6a955e7a86ebf0e0f852df4b18ed3af6221d160`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- 確認の Issue（仕様の穴の推奨）: #2110・#2111・#2112。

## 経験の還元

- この周の起票: 3 件（確認の Issue #2110・#2111・#2112。仕様の穴の推奨の記録）
- （手順 8 で書き足す）
