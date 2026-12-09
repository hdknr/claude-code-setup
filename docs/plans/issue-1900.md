# Issue #1900: 仕様の無い既存システムで、コードから形式検査を始める入口が無い

- 起点: pstack の `create-formal-verification-skill`（対象をコードから選ぶ）と比べて見つけた適用範囲の違い（Issue 本文）。spec-loop の形式検査の入口（spec-review・formal-baseline）はどれも仕様から始まり、req-loop の取り込みの段は形式検査の対象の候補を起こさない。
- **範囲の決定**（Issue のコメント。リポジトリの持ち主・2026-12-09）: 新しい入口は作らず、req-loop の取り込みの段（`references/intake.md`）を広げる。受入基準はコメントの 5 項目に絞った（下の「受入基準」）。
- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1901 --absent` の起動、利用者の確認（起動時 2026-12-09T07:50:17Z、配布を見せて確かめた）。台帳 `issue-1901` の確かめた線（台帳は親だけが書く）:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ（マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 依存: #1897（PR #1911 でマージ済み。main c8b05bab の上に作る）。

## 方針

- **取り込みの段に、候補の種類 `形式検査の対象` を足す**（`intake-code.py rows`）。候補は、今の 3 種類の鍵に加えて
  `aspect`（`並行・リトライ・取り消し`・`認可の判定`・`決定表に当たる分岐` のどれか）・`harm`（壊れたときの害）・`tests`（既存のテストが届くか）を持ち、
  `code` の各項に `function`（`実装の対応` に書く関数）を持つ。起票の形は今の取り込みの行と同じ（`確認中`・`未回答`・`—`、起票元 `要求確定（取り込み・形式検査の対象。<出所>）`）で、
  質問の文の後ろの添え書きに、対象の種類・該当箇所（`` `<パス>::<関数>`:<行> ``）・壊れたときの害・既存のテストを足す。
  **コミットの無い取り込む元（`dir:`）からは起こさない**——`対応を確かめたコミット` に書く SHA が無いので（違反 1）。
- **回答の後にモデルを組む対象を、機械で引く口を足す**（`intake-code.py targets <正本の根>`。読むだけ）——重ね合わせた全体の共有の Q&A 表から `形式検査の対象` の取り込みの行を拾い、
  `反映済み`（利用者が回答して反映した）の行だけを「組んでよい」とし、出所のコミットと、`実装の対応` に書ける `<パス>::<関数>` を出す。`確認中`・`暫定反映` の行は「組まない」（性質を推測で決めない）。
  形が崩れた行（手で書き換えた）は 1。行の形を書いたのは同じスクリプトなので、読み方もここに置く（写しを作らない）。
- **formal-baseline に、コードから始めた対象の扱いを足す**（スキルの手順と `tree.md` の「実装との対応」）——`targets` が「組んでよい」とした行ごとに、出所のコミットの木を `snapshot` で写して Formal Checker に渡し、
  行為をそのコミットのコードがすることとして組ませ、性質は回答から取らせる。**TLC の対象**は、報告の対応（行の該当箇所の関数だけ）を `実装の対応` に、出所のコミットを `対応を確かめたコミット` に書く——`未実装` にならない。
  認可の判定（Alloy）・決定表に当たる分岐は今の決まりのまま対応を書かない（`tree.md` の「権限・ロールは実装と照らさない」・#1898）。Formal Checker の報告の形に、コードから始めた対象の `実装の対応` の列を足す。
- **#1897 の drift は、そのまま一覧に出す**——記録は今の形なので、`formal-sync.py drift` の読み方は変えない。回帰テストで、取り込み → `targets` → 記録 → `formal-baseline.py check` → `drift` を通して一覧に出ることを見る。
- **`references/operations.md` に、既存システムで形式検査を始める手順**（取り込みの段 → 回答 → formal-baseline）を書く。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/intake-code.py` — 種類 `形式検査の対象`（鍵・検査・行の形・コミットの要求）と `targets`、docstring（usage・守る・守らない・終了コード）
- `plugins/spec-loop/references/intake.md` — 取り出すもの・候補の JSON・起票の形・手順に `形式検査の対象` と `targets`
- `plugins/spec-loop/references/operations.md` — 「既存システムで形式検査を始める」の節
- `plugins/spec-loop/references/tree.md` — 「実装との対応」にコードから始めた対象の 1 項
- `plugins/spec-loop/skills/formal-baseline/SKILL.md` — 手順 2〜4 にコードから始めた対象
- `plugins/spec-loop/skills/req-loop/SKILL.md` — 手順 3a に 1 行（形式検査の対象も起こすこと）
- `plugins/spec-loop/agents/formal-checker.md` — 報告の形に `実装の対応`（コードから始めた対象だけ）
- `scripts/test-intake-code.py` — 試料・変異・通しの試料（drift まで）
- `CLAUDE.md` — `intake-code.py`・`test-intake-code.py` の行
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック（動けば）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1900.md` — この計画

触らない:

- `plugins/spec-loop/scripts/formal-baseline.py`（記録の形は変えない——読み込むだけ）
- dev-loop の `formal-sync.py`（drift の読み方は変えない。テストが写して走らせるだけ）
- 既存の 3 種類の候補の行の形と検査・`snapshot` の振る舞い
- 新しいスキル・新しい入口（範囲の決定のとおり）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（既存の 3 種類の候補・`snapshot` の振る舞いは、既存の試料と変異がそのまま見る——旧い実装を正解にした別の入力の出どころは要らない）
プロパティテスト: なし（入力は候補の JSON と Q&A 表の決まった形で、往復・冪等・数値の境界の性質を持たない。種類ごとに両側の試料を置く）

周の大きさ: `形式検査の対象` の決まりを述べる箇所は 7 つ（本体の docstring・`intake.md`・`operations.md`・`tree.md` の 1 項・formal-baseline の `SKILL.md`・`formal-checker.md` の 1 列・`CLAUDE.md` の 2 行）と req-loop の 1 行。
分けない理由: 原本は `intake.md`（行の形）と本体の docstring（機械の決まり）と `tree.md`（記録の書き方）で、ほかは指すか要約。1 つの流れ（取り込み → 回答 → モデル）なので、分けると途中の周で流れが閉じない。

版: spec-loop を 0.162.0 → **0.163.0**（能力の追加なので minor。0.x）。dev-loop は触らない。親は版を割り当てない——マージの直前に main が spec-loop の版を進めていたら、取り込んで次の版へ上げ直す（CLAUDE.md の「並行する周は、同じ版に上げて衝突する」・cruise の `references/parallel.md` の「版とマージの順」）。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）とドキュメント（GitHub Pages。`docs/plans/` もサイトに載る）。マージで両方に乗る。

## 受入基準

経路（入口）——行を起こすのは (a) `intake-code.py rows`（CLI）。モデルを組む対象を引くのは (b) `intake-code.py targets`（CLI）。モデルを残すのは (c) formal-baseline のスキル（手順の文書）と記録の形の検査 (d) `formal-baseline.py check`。一覧に出すのは (e) dev-loop の `formal-sync.py drift`。手順の文書 (f) `operations.md`・`intake.md`・req-loop の手順 3a。
性質を推測で決める経路（守る側）: 候補の JSON に回答・状態・反映先を書く／`targets` が回答待ち・暫定の行を「組んでよい」と出す／formal-baseline が `targets` を通さずに組む。

| # | 不変条件 | 経路 | 確かめ方 |
| --- | --- | --- | --- |
| 1 | 取り込みの段で、持ち込まれたコードから `形式検査の対象` の候補を起こせる——対象の種類は 3 つ（並行・リトライ・取り消し／認可の判定／決定表に当たる分岐）のどれかで、候補ごとにコードの該当箇所（パス・行・関数）・壊れたときの害・既存のテストが届くかが行の質問の文に付く。どれかが欠ける・種類の外・関数の形が `実装の対応` に書けない・コミットの無い取り込む元（`dir:`）なら 1 で何も書かない。ほかの種類の候補に `harm` などの鍵を書いても 1 | (a)(f) | 試料「形式検査の対象の行」「欠けた鍵・種類の外」「書けない関数」「dir: から起こさない」「ほかの種類に harm」。変異で赤 |
| 2 | その候補は Q&A 表の回答待ちの質問として起票される——今の取り込みの行と同じ形（`確認中`・`未回答`・`—`・起票元 `要求確定（取り込み・形式検査の対象。<出所>）`・番号 `Q-R-`・本物の `check-qa-csv.py` を通る・同じ質問は重ねない） | (a) | 試料「形式検査の対象の行」（本物の `check-qa-csv.py`）「当て直し」。変異で赤 |
| 3 | 性質が回答で決まった後だけ、モデルを組む対象として引ける——`targets` は `反映済み` の行だけを「組んでよい」とし、`確認中`・`暫定反映` の行は「組まない」。出所のコミットと `実装の対応` に書ける `<パス>::<関数>` を出す。形の崩れた行は 1 | (b)(c) | 試料「targets の状態ごと」「崩れた行」。変異で赤 |
| 4 | formal-baseline でそのモデルを残すと、記録に最初から `実装の対応`・`対応を確かめたコミット` が付く（`未実装` にならない）——`targets` の出力から書いた記録が `formal-baseline.py check` を通る | (b)(c)(d) | 通しの試料: 取り込み → 回答を反映 → `targets` → その値で書いた記録が本物の `formal-baseline.py check` で 0。スキルの手順の文面（formal-baseline の手順・`tree.md`・`formal-checker.md`）は関門が読む |
| 5 | #1897 の見直しの入口（`formal-sync.py drift`）が、このモデルも一覧に出す——対応のファイルを変えていなければ `ずれなし`、出所のコミットの後に対応のファイルを変えたら `ずれの候補` | (e) | 通しの試料の続き: 本物の `formal-sync.py drift`（dev-loop から写す）で 0 と、ファイルを変えたコミットの後に 3 |
| 6 | `references/operations.md` に、既存システムで形式検査を始める手順（取り込みの段 → 回答 → formal-baseline）がある | (f) | 関門が読む |
| 7 | 既存の 3 種類の候補・`snapshot`・食い違いの判定は変わらない | (a) | 既存の試料・変異が全部同じ結果 |
| 8 | docstring の「守ること」の行ごとに変異がある | — | `test-intake-code.py` の行の数 ≤ 変異の数 |
| 9 | 版の 3 種類（marketplace・plugin.json・全 SKILL.md の 2 行）が spec-loop 0.163.0 で揃い、生成ブロックが新しい | — | `check-plugin-versions.py`・`skill-metrics.py --check`・`check-all.py` |

必須要件の掛け算: 受入基準を両方の関門に渡す × 2 パス = 4 つの受け渡し（2 パス目が該当なしなら初回の 2 つ）。

生成物: `docs/plugins/dev-loop-design.md` の §8.2 の生成ブロック（spec-loop の `SKILL.md` の行数が載っていれば動く）。`skill-metrics.py --check` で鮮度を見る。ほかに生成物なし（図・スナップショットを触らない）。

この環境で証明できないもの（未証明）:
- 受入基準 4 のうち「Formal Checker が、コードから始めた対象で行為をコードどおりに組み、行の関数だけで対応を報告する」——判定役の振る舞いで、本物の Formal Checker と TLC をこの周では起動しない（試料の記録は、スキルが報告から写した後の形を手で置いて検査に当てる）。
- 実案件の既存システム（正本と別のリポジトリの実装を remote で足して写す形）での通し——試料は一時の git リポジトリで、正本と実装が同じリポジトリの形。

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1900-formal-from-code`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1900`・起点 c8b05bab・切った元の参照 `origin/main`・base `c8b05babbbb6e478ad4701937d7c2650a56d67b2`
- 割り目（手順 4 の完了）: 割らない（cruise の周）
- 実機確認: 汎用手順（テスト）。
- 交絡を潰した手順: 実験なし（試料はどれも本物と変異で結果が分かれる対照つきの回帰テスト）。
- 実装: `scripts/test-intake-code.py`（試料 47 件・変異 59 件）緑。check-all は run-serial 越しに回した（1 回目は計画ファイルの件数の行が無く check-plan-counts で落ち、足して緑）。

## 経験の還元（手順 8）

- この周の起票: 0 件（不在の cruise の周で、周の中の起票はしない——確認の Issue は親が立てる。周の途中の課題は振り分けて PR コメントに書く）
