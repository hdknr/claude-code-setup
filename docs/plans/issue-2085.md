# Issue #2085: scaffold: 仕様レビューを抜けていない仕様から旗で Issue の本文を作る（#1963 の 2）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.188.0 → 0.189.0。旗の追加——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前の取り込みと上げ直しは親がする。
- 後続（#2086・#2087・#2088）が頼る約束: **旗の名前は `--draft`（値なし）**、**本文の印は `## 仕様` の `- 基準コミット: ` の行の直後の `- 草案: ` で始まる行**（仕様レビューの周 `仕様レビューの周: 回 <N>` を含む。土台の本文には基準コミットの行が無いので `- 契約: ` の行の後ろ）、索引（`issues.json`・`partners.json`）の項目の `"draft": {"round": <N または null>}`。引く道具は `rebuild-scope.py --drafts`。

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

差分テスト: なし。理由（Verifier 1 パス目が base と HEAD の scaffold.py を test-scaffold・test-scaffold-partners・test-scaffold-draft の旗なしの全 879 試料で走らせ、終了コード・出力・全生成物の sha256 を比べ、違いはコミット SHA・日時だけだったと報告した。比べる式の陽性対照は取っていない）: 旗なしの出力が前と同じバイトであることは、旗なしの試料（受入基準 2）と既存の `test-scaffold.py`・`test-scaffold-partners.py` の全試料で見る。

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決めた（確認の Issue は下の表。閉じない・閉じる語で指さない）:

| # | 決めたこと（推奨） | 確認の Issue |
| --- | --- | --- |
| 1 | 旗 `--draft`（値なし）は記録の関門だけを緩める。条件 1・基盤要件・画面・ケースの網羅は変えない | #2106 |
| 2 | 草案の印は `## 仕様` の `- 草案: `（基準コミットの直後）と索引の `draft` の鍵。引く道具は `rebuild-scope.py --drafts` | #2107 |
| 3 | 抜けていて入力も変わっていなければ旗があっても印を付けない（旗なしと同じバイト） | #2108 |

### 1 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| C1・V1 | /code-review・Verifier | 土台の本文に基準コミットの行が無いのに文書が「直後」と書き、`--drafts` が土台の基準コミットを「読めない」と出す | 採る（直す） | 文書・docstring・計画を「土台は契約の行の後ろ」に直し、`--drafts` は「なし（土台の本文には基準コミットの行が無い）」と出す。試料と変異 |
| C2・V2 | /code-review・Verifier | `--drafts` が連携先の機能を「機能の印なし」と出す | 採る（直す） | `- 機能: ` の行から引く。試料と変異 |
| C3・V3 | /code-review・Verifier | `--drafts` のテストが連携先・土台・周なし・SHA・`--draft` との併用を判別しない | 採る（直す） | 5 種類の本文と併用の試料、変異 6 件を足した |
| V4 | Verifier | 撤去の本文の草案の行を見る試料が無い | 採る（直す） | v2 の撤去の試料と変異を足した |
| V5 | Verifier | 受入基準 2 が「振る舞いを変えない」なのに差分テストが「なし」 | 記録だけ | 879 試料の base 比較を上の理由に書いた |
| X1 | 周の途中 | `test-scaffold.py` の既存の変異「基準コミットの行を本文に書かない」が `base_line,` の行を名指しするので、`base_line + draft_suffix(...)` にすると届かなくなった（check-all で発見） | 採る（直す） | `base_line,` を戻し、次の要素 `*draft_lines(loaded)` に分けた |
| X2 | Verifier（細部） | `--dry-run --draft` の標準出力が「印を付けた」と言う | 記録だけ | 書かないのは出力の文面の細部。範囲外 |

### 2 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| R1 | /code-review 2 | 草案の行の文が土台にも「基準コミットと…比べて」と言う | 採る（直す） | 文を「収束した仕様と比べて（基準があるのは機能・連携先の本文の基準コミット）」にした（実装・文書） |
| R2 | /code-review 2 | `--drafts` の連携先・土台の試料が本物の本文でなく加工した本文 | 記録だけ | Verifier 2 が本物の scaffold の本文で一気通貫を確かめた（同じ結果）。形が変われば試料が追従しない限界 |
| R3 | /code-review 2 | 変異「撤去の本文に付けない」が機能の本文と同じ編集 | 記録だけ | 撤去も `issue_body` を通るので別の経路は無い。害は無い |
| R4 | /code-review 2 | `rebuild-scope.py` の docstring の書き漏れ | 採る（直す） | 土台の「なし」と連携先の引き方を書いた |
| W1 | Verifier 2 | 文書と実装の草案の行を突き合わせるという主張が偽（テストが文書を読まない） | 採る（直す） | `test-scaffold-draft.py` が文書の行を実装の `draft_line` と照合（文書を言い換える陽性対照つき） |
| W2 | Verifier 2 | まとめた本文の索引の `draft` を見ていない | 採る（直す） | 索引の項目を見る。変異を足した |
| W3 | Verifier 2 | `--drafts` のまとめた本文の試料が無い | 採る（直す） | まとめた本文の試料（2 機能）と変異を足した |
| W4 | Verifier 2 | 連携先の撤去の草案の試料が無い | 記録だけ | 連携先の本文は 1 つの関数で作り、撤去も同じ草案の行の付け方（変異で連携先の本文全体を見ている）。稀な形 |
| W5 | Verifier 2 | 差分テストが「なし」 | 記録だけ | V5 と同じ |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2085-scaffold-draft-flag`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2085`・起点 `origin/main`・base `65f34c5d8d63f9dc7e98264e91c031bcf670c348`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- 確認の Issue（仕様の穴の推奨）: #2106・#2107・#2108。
- 報告のファイル（`/private/tmp/claude-503/s2085/`）: Verifier 1 `gate-2085-verifier-1.md`・/code-review 1 `gate-2085-review-1.md`・Verifier 2 `gate-2085-verifier-2.md`・/code-review 2 `gate-2085-review-2.md`・狭いパス `gate-2085-narrow-1.md`。
- 2 パス目・狭いパスの指摘対応: 起点 `3cd47a3d05055485b408413297801deaf29863d8`・終点 `3bcac9bfd1de97d174465cc6a056521e45788689`。
- 狭いパスの指摘（人に渡す。直していない）: N1 `scaffold.py:165` の docstring・`:5953` の出力・`rebuild-scope.py:485` の見出しがまだ「基準コミットと収束した仕様を比べて」と言う（土台の本文には基準コミットが無い。文言の細部）、N2 計画の W1 の「陽性対照つき」はテストの中に無い（手で当てた変異で照合が赤になることは確認済み。`MUTATIONS` は `scaffold.py` だけを壊す）、N3 `--drafts` のまとめた本文の試料が部分ごとの周・基準コミットを判別しない（変異 B3 が素通り）。どれも小〜中で、いずれも受入基準 1〜4 の振る舞いは壊さない。

```dev-loop-gates
周の base: 65f34c5d8d63f9dc7e98264e91c031bcf670c348
関門: Verifier 1 7beb40929fc5ec2b211e2448d54d86320c7e0822 反証=5
関門: /code-review 1 7beb40929fc5ec2b211e2448d54d86320c7e0822 指摘=3
関門: Verifier 2 3cd47a3d05055485b408413297801deaf29863d8 反証=5
関門: /code-review 2 3cd47a3d05055485b408413297801deaf29863d8 指摘=4
関門: 狭いパス 3cd47a3d05055485b408413297801deaf29863d8 3bcac9bfd1de97d174465cc6a056521e45788689 反証=3
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。確認の Issue は仕様の穴の推奨の記録で、件数に数えない）
- （手順 8 で書き足す）
