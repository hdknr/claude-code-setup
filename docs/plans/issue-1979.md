# Issue #1979: spec-loop scaffold: 正本の仕様の節を連携先のリポジトリの Issue にも振り分ける（partner_issues）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.185.1 → 0.186.0。中間表現に任意のキーを足す——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前の取り込みと上げ直しは親がする。
- 後続: #2085 はこの Issue に依存する（連携先を跨ぐ依存は範囲の外に回した）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — 中間表現の最上位の任意のキー `partner_issues` の検査・連携先の Issue の本文と索引 `partners.json`・版の差分（追加・変更・撤去）・`--provisional`・docstring
- `scripts/test-scaffold-partners.py`（新規）— 試料と変異
- `scripts/test-check-qa-csv.py` — 暫定の判別を呼ぶ読む箇所の数（`scaffold.py` の 6 → 8。連携先の本文が暫定の回答を `is_provisional` で判別する）
- `scripts/check-all.py` — 新しい回帰テストの登録
- `.github/workflows/plugins.yml` — 新しい回帰テストの登録
- `plugins/spec-loop/references/spec-ir.md` — `partner_issues` の形
- `plugins/spec-loop/references/handoff-issue.md` — 連携先の Issue の本文
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 連携先の登録の手順
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1979.md` — この計画

触らない:

- `parent-checklist.py`・`issues.json` の形（連携先は別の索引 `partners.json`。既存の出力は変えない）
- 連携先を跨ぐ依存（`owner/repo#N`。#2085 の側）・readiness の分類・`CLAUDE.md` の `scaffold の登録先:` の行・連携先の言語の Red テスト（#1962）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし

周の大きさ: 1 つの決まり（`partner_issues`）を実装・文書・試料に写す周。分けない理由: 実装と文書が食い違うため。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（入口）——`scaffold.py` の書く生成・`--dry-run`・`--provisional`・v2 以降の差分。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | `partner_issues` を書いた中間表現から、連携先ごとの Issue の本文（`partner-<機能の id>-<連携先>.md`）と索引 `partners.json`（連携先のリポジトリ・題・変更の種類・本文）ができ、本文は仕様の行の原文と Q&A を載せ、連携先を見分ける印を持つ | 書く生成。試料 |
| 2 | `partner_issues` を書かない・消した中間表現の既存の生成物（機能の本文・`issues.json`）は前と同じバイトで、連携先の生成物は書かない | 試料（不変・消すと同じ） |
| 3 | 形の違反（仕様に無い行・見出し行・空・未知の機能・不正な連携先・重複・1 連携先が 2 つのリポジトリ・未知のキー・配列でない・`qa` の不備）は 1 で止まる | 試料 7+ 件 |
| 4 | 暫定の Q&A を指す連携先の Issue は `--provisional` なしで止まり、付ければ本文に暫定の印とともに作る | 試料 |
| 5 | v2 以降は連携先の Issue を `(機能, 連携先)` ごとに追加・変更・撤去に分け、変わらないものは作らない | 試料 |
| 6 | `--dry-run` は何も書かない | 試料 |
| 7 | 文書（`spec-ir.md`・`handoff-issue.md`・scaffold の `SKILL.md`・docstring）が実装と食い違わない。登録の手順は権限の確認・重複の検索・一覧を見せる確認を持つ | 文面と実走 |
| 8 | 版が 3 か所で揃い、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロックは変わらない（`--check` で確認済み）。図の書き出しは無い。
- BLOCKED（許可）: 連携先の実リポジトリへの `gh issue create --repo` の実走——外に書く操作の許可と使い捨ての連携先のリポジトリが無い（線 `実機確認 = Refs でマージ`。PR は `Refs`）。主張は「本文と索引を作るまで」で、登録の手順は文面（SKILL.md）だけ。未証明: なし。
- プロパティテスト: なし（往復・冪等性の不変条件を足さない。決定的な試料と変異で見る）。

## 差分テスト

差分テスト: なし。理由（Verifier 1 パス目が base と HEAD の scaffold.py を 4 件の試料で比べ、`issues/`・`scaffold/` の全ファイルと標準出力が同じだったと報告した。比べる式の陽性対照は取っていない）: 既存の出力が前と同じバイトであることは、`partner_issues` を書かない試料の不変（受入基準 2）と既存の `test-scaffold.py` の全試料で見る。

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決めた（確認の Issue は下の表）:

1. 振り分けの単位と記法——推奨: 中間表現の最上位の任意のキー `partner_issues`（機能の指紋を変えない）。
2. 連携先の Issue の中身——推奨: 仕様の行の原文を受入基準にする（Red テスト・OpenAPI は作らない。#1962 の側）。
3. 印と版の差分——推奨: `spec-loop-partner-of: <機能>@<連携先>` で重複を検出し、`(機能, 連携先)` ごとに追加・変更・撤去。
4. `--provisional`——推奨: 本文に印を付け、登録は利用者の確認まで保留。
5. 登録の権限の確認と一覧——推奨: `gh repo view` で確かめ、連携先ごとの一覧を見せてから `gh issue create --repo`。

### 1 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| C1 | /code-review | `qa` に内部の層（`D-`）の行を挙げると別のリポジトリの Issue に開発者の決定が載る | 採る（直す） | `D-` の行は 1 で止める。試料と変異。SKILL.md は Q&A の節も見せて確かめる |
| C2 | /code-review | `repo` だけが替わった項目が前の登録先を言わない | 採る（直す） | 本文と `partners.json` の `moved_from` で名指し。SKILL.md に確かめを足す。試料と変異 |
| C3 | /code-review | キーを書かないのが `[]` と同じ | 採らない（指摘が誤り） | v2 は書かなければ前の版を引き継ぐ（Verifier が実走で確認）。文書に「引き継ぐ・外すなら `[]`」と書いた |
| C4 | /code-review | `cited_qa` の誤りの文言が連携先に触れない | 採る（直す） | 文言に足した |
| C5 | /code-review | 定数のコメントの位置 | 採る（直す） | 戻した |
| V1 | Verifier | Q&A の出どころが `docs/v<n>/shared/qa.csv`（差分のファイル）で事実と違う | 採る（直す） | `build/merged/…` にする。試料と変異 |
| V2 | Verifier | 変異 4 本を試料が見逃す | 一部採る | 題・Q&A の節・repo の変更は試料と変異を足した。v2 で連携先だけが指す仮回答は記録だけ（稀な形） |
| V3 | Verifier | 差分テストが「なし」 | 記録だけ | 4 件の比較を上の理由に書いた |
| V4 | Verifier | 実走の分類 | 採る（直す） | BLOCKED（許可）にした |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1979-scaffold-partner-repos`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1979`・起点 `origin/main`・base `25cd7b79dcab3fd5fdcae418834f1f6c21533c8e`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。

```dev-loop-gates
周の base: 25cd7b79dcab3fd5fdcae418834f1f6c21533c8e
```

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。確認の Issue は仕様の穴の推奨の記録で、件数に数えない）
- （手順 8 で書き足す）
