# Issue #2115: dev-loop: プロパティテストの型に、操作の順番で破れる性質（ステートフルテスト）が無い

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認（親 Issue #2090 の `cruise:` の行）・2026-12-21T10:11:49Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **dev-loop を minor**（3.5.0 → 3.6.0。型の追加——能力の追加）。`marketplace.json`・`plugin.json`・dev-loop の全 `SKILL.md` の 2 行。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/references/property-tests.md` — 型「操作の列」・付ける条件と付けない条件・書き方・生成の設定・Verifier が返すもの・限界（原本）
- `plugins/dev-loop/skills/dev-loop/prompts/verifier.md` — 差し込み 10（操作の順番でだけ破れる変異・操作の数・空振りの形）
- `plugins/dev-loop/skills/dev-loop/prompts/implementer.md` — プロパティテストの項（操作の列の書き方・報告の生成の設定）
- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 手順 3 の型の列挙と版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-worktree-scripts.py` — 文面の検査（#1190 の検査の並び）
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック（§8.2）だけ
- `docs/plans/issue-2115.md` — この計画

触らない:

- `references/line-registry.csv`（項の頭を足さない・変えない。`line-effects.py check` で確かめる）
- `references/differential-tests.md`（型の名前を例に挙げているだけで、型の一覧ではない）・`references/formal-sync.md`（コードのモデルを走らせる段。実装を直接動かすこの型とは別）
- spec-loop プラグイン（`git grep` で、プロパティテストの型を書いた箇所は無い。形式検査の決まりは変えない）
- このリポジトリの依存（Hypothesis・fast-check は足さない。試料はリポジトリの外で走らせる）
- スキルの description・公開ページの本文（プロパティテストに触れた箇所が無い）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（成果物は決まりの文面で、コードの入力を持たない。受入基準 2・3 の試料はリポジトリの外で走らせる）
差分テスト: なし（受入基準に「振る舞いを変えない」が無い）

周の大きさ: 型の列挙は `property-tests.md`（原本）と `SKILL.md` 手順 3 の 2 箇所、書き方と空振りの形は原本・`verifier.md`・`implementer.md` の 3 箇所。分けない理由: 委譲文は原本を読まない体に渡る写しなので、別の周にすると食い違う。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## verify の受入基準

経路（入口）——手順 3 で型を判定する作者（`SKILL.md` → `property-tests.md`）・実装役（`implementer.md`）・手順 5 の Verifier（`verifier.md` の差し込み 10。1・2 パス目と狭いパス）・ライブラリの無いリポジトリ・spec-loop のモデルを持つリポジトリ。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | `property-tests.md` の型に「操作の列」があり、付ける条件と付けない条件が書いてある。手順 3 を読むだけの作者も、この型があると分かる | `property-tests.md`・`SKILL.md` 手順 3。文面と `test-worktree-scripts.py` の検査 |
| 2 | 不具合のある実装（陽性対照）で反例の操作の列が出て、直した実装で通る。決まりに載せた書き方（Python・JS/TS）そのものがそうなる | 決まりのコードブロックを抜き出し、リポジトリの外で走らせる。記録は下の「実走の記録」 |
| 3 | Verifier が、操作の順番でだけ破れる変異を入れ、テストが落ちることを確かめる段がある。その段は実際に行える | 原本の「Verifier が返すもの」と `verifier.md` の差し込み 10。Verifier に試料で実際に行わせる |
| 4 | 同時実行の割り込みを探さないこと・TLC の代わりにしないこと・形式検査の `判定できなかった` を埋める根拠に使わないことが、決まりに書いてある | `property-tests.md` の限界の節 |
| 5 | 決まりに書いた道具の挙動（既定の値・空振りの形・`await`）が事実で、原本と 2 つの委譲文と `SKILL.md` が食い違わない | 実走の記録・ライブラリの型定義・文面 |
| 6 | 版が 3 か所で揃い、台帳・生成ブロックが新しく、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `docs/plugins/dev-loop-design.md` §8.2 の生成ブロック（`skill-metrics.py`）——書き直して `--check`。図の書き出しは無い。
- この環境では証明できないもの: なし。

## 実走の記録

2026-12-23。リポジトリの外（一時ディレクトリ）で走らせた。Hypothesis は `uv run --no-project --with hypothesis==6.177.3 --with pytest`、fast-check は一時ディレクトリの `npm install`（5.0.1・4.11.1）と `node --test`。このリポジトリの依存は変えていない。
対象は容量 2 の LRU キャッシュ。不具合（`BUG=1`）は「在るキーへの `put` が、使った順を更新しない」、直した実装は `BUG=0`。
テストは、`property-tests.md` の「操作の列を書く」のコードブロックをスクリプトで抜き出したもの（手で写していない）。

| ライブラリ | BUG=1（陽性対照） | BUG=0 |
| --- | --- | --- |
| Hypothesis 6.177.3 | 失敗。反例の操作の列: `put(a)` → `put(b)` → `put(a)` → `put(c)` → `get(a)`。隣に置いた操作 1 回の例のテストは通る（1 failed, 1 passed） | 2 passed |
| fast-check 5.0.1・4.11.1 | 失敗。反例の操作の列: `[put(a, 0),put(c, 0),put(a, 0),put(b, 0),get(a)]` | pass 1 |

不具合のある実装を見つけた割合（20 回。空振りする形の数字の出どころ）:

| 設定 | Hypothesis（seed 1〜20・200 例） | fast-check 5.0.1（seed 1〜20） |
| --- | --- | --- |
| 決まりの例のまま | 20/20 | 20/20（`maxCommands: 50`・`size: 'max'`。生成した列の最長 50） |
| 列を短く切る | 4 操作 0/20・5 操作 3/20 | 4 操作 0/20 |
| 例の数を減らす | 5 例 11/20 | 20 例 20/20（決まりの設定のまま）。既定の設定（最長 10）なら 20 例で 7/20 |
| 入力を固定する | 0/20 | 0/20 |
| キーの空間を広げる（8〜12 文字） | 0/20 | 測っていない |
| `maxCommands: 50` だけ（`size` なし） | — | 19/20（最長 10。既定のままと同じ） |

- fast-check 5 の `fc.assert` は、同期の性質でも Promise を返し（4.11.1 はその場で投げる）、`await` しないと失敗が未処理の拒否になってテスト自体は通った。
- fast-check のコマンドの `check` が常に偽だと、不具合のある実装でも通る。
- 遅い実装（1 パス目の指摘 R2）: 正しい LRU の `put` に 10ms の待ちを入れると、直す前の書き方（既定を引き継がない `settings`）は `DeadlineExceeded` で失敗し、直した書き方は通った（どちらも例の数 20）。
- 非同期の実装（1 パス目の指摘 R3）: `fc.modelRun` を `fc.asyncModelRun` に替えただけのテストは、BUG=1 でも名指しのテストが通り、ファイルだけが落ちて反例は出ない（5.0.1・4.11.1）。`fc.asyncProperty` と `await fc.asyncModelRun` にすると、BUG=1 で反例の操作の列が出て失敗し、BUG=0 で通った（同じ 2 版）。
- 同時実行: 「在庫を確かめてから引き当てる」実装は、操作の列のテスト（1000 例）を通るのに、2 つのスレッドの割り込みでは 1 つの在庫を 2 回引き当てた。**操作の列のテストは割り込みを探さない**ことの実測。
- 決まりの文を消すと文面の検査が赤になること: スキルのディレクトリの一時の写しで、`test-worktree-scripts.py` のこの節の検査を 21 通りの崩し方（型の行・付けない条件・`await`・操作の数・割り込み・TLC・`埋めない`・順番でだけ破れる変異・委譲文 2 つ・手順 3 など）に当て、無変更は全部通り、21 通りとも赤になった（1 パス目の直しの後の数。直す前は 12 通り）。

## 既知の限界・決着済みの論点

- ほかの言語（Rust など）の書き方は走らせていない。決まりにもそう書く。
- 決まりの例（容量 2 の LRU キャッシュ）は、dev-loop の周で実際に見逃した例ではない（Issue の本文のとおり）。

## 未解決の判断・確認待ち

- なし（Issue の「やること（案）」が決めていない細部——付けない条件・fast-check の設定——は実装の細部として決めた。利用者の判断が要る穴は無い）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2115-stateful-property-tests`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2115`・起点 `origin/main`・base `327aea4741aa16379306191d20bb52da5186e2af`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- この周の起票: 0 件
- 報告のファイル（`/private/tmp/claude-503/s2115/`）: Verifier 1 `gate-2115-verifier-1-20261223T125219Z.md`・/code-review 1 `gate-2115-code-review-1-20261223T125219Z.md`。
- 2 パス目の報告のファイル（同じディレクトリ）: Verifier 2 `gate-2115-verifier-2-20261223T131645Z.md`・/code-review 2 `gate-2115-code-review-2-20261223T131645Z.md`。
- 1 パス目の指摘対応の起点: `e3a7e82fb7974c87855bf85e03cbfb9186a871ec`。
- `check-all.py` 1 回目（`check-all-1.txt`。1 パス目に渡した木）: 緑（34/145 本を回して失敗 0、111 本は CACHED、変異は 1/4 に間引き）。

### 1 パス目の指摘（採否）

| # | 指摘 | 出所 | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| R1 | 「操作の順番でだけ破れる変異」の定義が弱く、保存しない `put` や容量を 1 つ多く持つ変異でも満たせる | Verifier F1・/code-review 1 | 3 | 直した——条件を 3 つ（操作 1 つ・短い列・並べ替え）にし、直に示させる |
| R2 | Python の例が、ステートフルテストの既定（deadline なし）を消し、遅い正しい実装で落ちる | /code-review 2 | 2・5 | 直した——既定を引き継ぐ |
| R3 | `fc.asyncModelRun` に替えただけだと、失敗がテストの結果にならない | Verifier F2・/code-review 3 | 5 | 直した——`fc.asyncProperty` と `await` の形を書き、空振りする形にも足した |
| R4 | 実装役が `references/property-tests.md` を読めないと、`size` などの決まりが伝わらない | /code-review 4 | 5 | 直した——要る決まりを委譲文の本文に書いた |
| R5 | 文面の検査が見出しだけを見て、条件・定義を消しても緑 | Verifier F3・/code-review 5 | 1・3 | 直した——条件と定義の句を検査に足した |
| R6 | ライブラリが無いときの代替が「2 つ以上の操作」で、短すぎる列でも満たせる | /code-review 6 | 5（受入基準の行「同じ変異で落ちる」と食い違う） | 直した |
| R7 | 実走の記録の fast-check 20 例 7/20 は、決まりの設定ではなく既定の設定の値 | /code-review 7 | 5 | 直した——決まりの設定で測り直した（20/20） |
| R8 | 「結果」と「直に走らせて示し」の範囲が曖昧 | Verifier F4 | 3 | 直した（R1 と同じ箇所） |
