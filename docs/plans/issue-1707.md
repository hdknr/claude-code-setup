# Issue #1707: spec-loop: 画面の表だけに反映した回答が仕様に入らないまま、「抜けた」が残り scaffold に渡る

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）——cruise の確かめた線（台帳 `issue-1632`）。
この周は利用者の指示で台帳に足した周（デザインシステムの周とは別の spec-loop の課題）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1707`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる（子は立てない）。
本文の先頭が `<!-- cruise-decision:` の Issue は閉じない・閉じるキーワードで指さない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: spec-loop を minor（抜けた後の変更で scaffold を止める・条件 1 に画面だけの反映先を数える——条件 1 は壊れる変更。0.x なので minor。0.143.0 → 0.144.0）。dev-loop・screen-spec・design-system・platform-spec は触らない。
**マージの直前に上げ直すときは、main の先端の spec-loop の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/*/SKILL.md` の 7 本の 2 行）。

並行の周: #1687（design-system の `build-site.py`。触るのは `plugins/design-system/`・`scripts/test-build-site.py`・`marketplace.json` の design-system の項）。
両方が触りうるのは `.claude-plugin/marketplace.json`（別の項）と `CLAUDE.md`。この周が足す名前: 記録の表の列 `入力の指紋`・`check-review-record.py` の副コマンド `fingerprint`・Q&A の反映先の印 `画面だけで足りる`——#1687 の名前空間（design-system のテストの試料）と重ならない。

## 周の在り処

- ブランチ: `issue/1707-spec-review-after-exit-changes`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1707`
- 起点: `6c8f7d60`（`origin/main`）
- 周の base: `origin/main` → `6c8f7d60c4033a6a9cd976e4e03c8e684462371c`

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 決めた値 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 提案 1 の「抜けた の後に変わった」をどう決めるか | (a) 記録の表の実行の行に、抜けた時点の入力の指紋（内容のハッシュ）を書き、scaffold がいまの指紋と比べる (b) 抜けた の行を足したコミットを git で探し、その後の差分を見る (c) 行にコミットの SHA を書く | **(a)** | 正本の作業ツリーの中身だけで決まり、未コミットの変更も拾う。scaffold は git を「凍結を見るときだけ」使う決まり（#361）のまま。(b) は行のコミットの有無・rebase で決まらず、(c) は書いた時点の未コミットの変更を拾えない |
| H2 | 何の変化を見るか | (a) Issue の挙げた `requirements/`・`shared/qa.csv`・`shared/infra.csv` (b) `requirements/` と `shared/` の全部（図の書き出しを除く） (c) (b) に `spec/` も | **(b)** | 決定表（`shared/decision_table.csv`）・性能の要求（`shared/nfr.csv`）・用語集も仕様の入力で、抜けた後に変われば同じ害になる。`spec/` は入れない——feasibility が抜けた後に内部の Q&A 表（`spec/qa-dev.csv`）へ費用だけの行を足すのは正規の経路で、scaffold の中間表現（`spec/spec_ir.json`）も抜けた後に書く。図の書き出し（`.svg`・`.png` など）は除く——draw.io は同じソースから同じバイトを作らない（このリポジトリの `CLAUDE.md` の「書き出し忘れは差分では見えない」）ので、書き出し直しだけで止まる |
| H3 | 指紋の無い 抜けた の行（この版より前の記録・列の無い表）をどうするか | (a) 警告して今までどおり作る (b) 止める（1） | **(a)** | 表が無ければ止めない前例（成果物の表・基盤要件の表）と同じ。止めると、抜けた正本のすべてが spec-review を回し直すまで scaffold を使えない。次に spec-review を回せば指紋が残る（移行は `references/spec-exit.md`）。値の形が崩れていれば 2（判定していない） |
| H4 | 提案 2 を機械で数えるか | (a) 条件 1 に数える（反映先が `requirements/screens/` を指し、`spec/` も印 `画面だけで足りる` も無い反映した行は条件 1 を止める） (b) 候補として出すだけ (c) 数えない（Planner の手順だけ） | **(a)** | Issue の害は「何も止めない」こと。Planner の手順だけでは、抜けた後の再レビューでも同じ見落としが起きうる。印で「画面だけで足りる」と決めた行は通す。壊れる変更なので移行を `references/spec-exit.md` に書く |
| H5 | 「画面だけで足りる」の残し方 | (a) Q&A の行の `反映先` の末尾に `（画面だけで足りる: <理由>）` を書く (b) 別の列 (c) 別の表 | **(a)** | 列を足すと Q&A 表の列検査（`check-qa-csv.py`）と全部の正本の見出しが変わる。`反映先` は回答を反映した場所を書く欄で、「仕様には入れない」もその行の反映の結論である |
| H6 | 提案 3 の範囲 | (a) Red Team に画面の表のパスを渡し、「文書どうしの定義」に画面の表・共通仕様にだけある、サーバー側の振る舞いを足す (b) Domain Checker にも渡す | **(a)** | Issue の提案 3 のとおり。Domain Checker は既存システム・規約との食い違いの役で、文書どうしの割れは Red Team の担当（`references/spec-exit.md` の「ほかの食い違いは、今までの担当のまま」） |

## 変更範囲

触る:

- `plugins/spec-loop/scripts/check-review-record.py` — 列 `入力の指紋` の定数・指紋の式・副コマンド `fingerprint`・実行の行の指紋の読み出し（scaffold が読み込む）
- `plugins/spec-loop/scripts/scaffold.py` — 記録の関門で、抜けた の行の指紋といまの指紋を比べる（違えば 1・無ければ警告・崩れていれば 2）。docstring
- `plugins/spec-loop/scripts/check-spec-exit.py` — 条件 1 に「反映先が画面の表だけ」の行を数える（`screens_only`）。docstring
- `plugins/spec-loop/references/spec-exit.md` — 条件 1 の表と節・記録の表の列・抜けた後の変更・移行
- `plugins/spec-loop/references/qa-csv.md` — `反映先` の印 `画面だけで足りる`
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 手順 2（画面だけの反映先を確かめる）・手順 3（Red Team に画面の表）・手順 6（抜けた に書き換えるときに指紋を書く）・版
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 抜けた後の変更で止まること・版
- `plugins/spec-loop/agents/red-team.md` — 文書どうしの定義に画面の表
- `plugins/spec-loop/skills/*/SKILL.md`（ほかの 5 本）— 版の 2 行だけ
- `plugins/spec-loop/README.md` — スクリプトの表の `check-review-record.py` の行（あれば）
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — spec-loop の版
- `scripts/test-check-review-record.py` — 指紋の式・副コマンド・定数の突き合わせ・プロパティテスト（`random`）
- `scripts/test-scaffold.py` — 抜けた後の変更で止まる・変わらなければ作る・指紋の無い行は警告・崩れた値は 2・`spec/` と図は見ない
- `scripts/test-check-spec-exit.py` — 画面だけの反映先の試料・定数の突き合わせ
- `scripts/test-screen-gate.py` — 試料 `reflected()` の画面だけに反映した 2 行に印 `画面だけで足りる` を足す（条件 1 の壊れる変更。`test-scaffold-screens.py`・`test-profile-gate.py`・`test-design-sources.py` が同じ試料を読み込む。実装の途中で広げた——2026-11-30・理由: 条件 1 が試料を止めた）
- `CLAUDE.md` — `check-review-record.py`・`check-spec-exit.py`・`scaffold.py` の項
- `docs/plans/issue-1707.md`

触らない:

- screen-spec・design-system・platform-spec・dev-loop（spec-loop は screen-spec・design-system に依存しないまま——画面の表は `requirements/screens/` のパスで見るだけで、screen-spec の名前を持たない）
- 仕様（`spec/`）の抜けた後の変更（H2）と、#1633（仕様 → 画面の向き）
- `check-findings-csv.py`（記録の表の形は見ない決まりのまま）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: なし（受入基準は「振る舞いを変えない」を含まない——指紋の無い古い記録の扱いは新しい振る舞い（警告して作る。A4）として試料で決め、既存の回帰テストの期待値を変えずに通すことで見る）
プロパティテスト: あり（下の表）

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| A3 | 等価性 | 見る範囲の中身（パス・バイト）が同じなら指紋は同じ（辞書の順・見ない範囲のファイルに依らない）。見る範囲のどれか 1 つのパスかバイトを変える・ファイルを足す・消すと指紋が変わる。パスとバイトの区切りを動かしても同じ指紋にならない | `property_A3`（`test-check-review-record.py`） | 無い（Python の Hypothesis が依存の定義にも lockfile にも無い——このリポジトリは標準ライブラリだけ）／代替: 標準ライブラリの `random` で生成した例のテスト（seed は出力に出す）／理由: 依存を足さない（不在の周は足さない） | 例の数 300・seed は実行ごとに変え出力に出す・生成器は空のバイト列・NUL・非 ASCII のパスを含む |

## 乗るデプロイ経路

main へのマージ = GitHub Pages の再ビルド（CLAUDE.md の更新を含む）と、プラグイン（spec-loop）の配布（`.claude/dev-loop.md` の「マージの反映: ドキュメントとプラグインの配布」）。

## 周の大きさ（同じことを述べている箇所の数）

見る範囲（`requirements/`・`shared/`・図を除く）と列の名前: `check-review-record.py` の定数（原本の写し）・`references/spec-exit.md`（原本）・scaffold の docstring・spec-review の手順 6・scaffold のスキル・`CLAUDE.md` の 6 箇所。
画面だけの反映先の印: `references/qa-csv.md`（原本）・`references/spec-exit.md` の条件 1・`check-spec-exit.py` の定数・spec-review の手順 2 の 4 箇所。
分けない理由: 3 つの提案は同じ害（抜けた後・画面だけの決定が仕様を通らずに scaffold に渡る）を止める組で、提案 1 だけでは抜けた後の再レビューが同じ見落としをする。式と定数は 1 箇所に置き、ほかは指す。写しのずれはテストが突き合わせる。

## 受入基準（不変条件 × 破りうる経路）

入口: `scaffold.py`（書く生成・`--dry-run`・`--check`・`--red-check`・`--upto`）・`check-review-record.py`（`fingerprint`・`conditions`・`internal`・`limit`）・`check-spec-exit.py`（CLI と `scaffold.py` からの `check`）・spec-review のスキル（手順 2・3・6）・scaffold のスキル。
変えうるもの: 正本の各版の `requirements/`・`shared/` のファイル（足す・消す・書き換える・後の版で置き換える）・`spec/`・図の書き出し・記録の表（列の有無・値）・Q&A 表の `反映先`・`状態`。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| A1 | **最後の 抜けた の行に指紋があり、いまの `requirements/`・`shared/`（重ねた全体。図を除く）の指紋と違えば、書く生成と `--dry-run` は 1 で何も作らない**（書く生成は前の Issue の本文を消す）。出力は spec-review を回し直すよう言う | 抜けた後に画面の表・Q&A 表・基盤要件・決定表を書き換える／ファイルを足す・消す／後の版（v2）のファイルで置き換える／未コミットのまま | scaffold の記録の関門が `check-review-record.py` の式でいまの指紋を出して比べる | `test-scaffold.py` の試料: 画面の表の書き換え・Q&A 表・基盤要件・決定表・足す・消す・v2 の置き換えで 1（陽性対照: 同じ試料で変えなければ 0）。`--dry-run` も 1 |
| A2 | **変えていなければ作る。`--check`・`--red-check`・`--upto` は指紋を見ない**（今までどおり記録を読まない） | 指紋の一致・本文を作らないモード | 記録の関門は書く生成と `--dry-run`（`--upto` なし）でだけ | 一致で 0。`--check` は抜けた後に変えても止めない |
| A3 | **指紋は見る範囲の中身だけで決まる**——`spec/`（内部の Q&A 表・中間表現を含む）と図の書き出しを変えても変わらない。`fingerprint` の副コマンドの値は scaffold が比べる値と同じ式（1 箇所） | `spec/` の書き換え・図の書き出し直し・辞書の順 | 式を `check-review-record.py` に 1 つ置き、scaffold は読み込む | `spec/qa-dev.csv`・`spec/order.md`・`requirements/x.svg` を変えても 0。副コマンドの出力を記録に写した試料で scaffold が 0。プロパティテスト（上の表。性質を破る変異で落ちる——Verifier が示す／代替の例のテストが同じ変異で落ちる） |
| A4 | **指紋の無い 抜けた の行（列が無い・値が `-`・空）は警告して作る**（H3）。値が `sha256:` と 64 桁の 16 進でなければ 2（判定していない） | 古い記録・列を足した表の古い行・崩れた値 | 列の有無と値の形で分ける | 列の無い表で 0 と警告の行・`-` で 0 と警告・崩れた値で 2 |
| A5 | **条件 1: 反映した状態の行で、`反映先` が `requirements/screens/` を指し、`spec/` を指さず、印 `画面だけで足りる` も無ければ、条件 1 を満たさない（1）**——共有の表と内部の表。`screen-spec/` は `spec/` に数えない。反映していない行は今までどおり状態で数える | 画面の表だけに反映した回答（req-loop・spec-review の反映）・scaffold の関門 | `check-spec-exit.py` が `反映先` を見る。scaffold は作業中の版の全体でだけ当てる（前の版の時点（`--upto`）は凍結していて直せない——呼ぶ側の分岐と同じ） | `test-check-spec-exit.py` の試料: 画面だけで 1・`spec/` も指せば 0・印で 0・`screen-spec/` だけでは 1・未回答の行の出力は変わらない。`test-scaffold.py` で作業中の版の全体は止まり、`--upto` の前の版は止めない |
| A6 | 手順の文——spec-review の手順 2 が画面だけの反映先の行を確かめて仕様を直すか印を書くこと、手順 3 が Red Team に画面の表を渡し「画面の表にだけある、サーバー側の振る舞い（受け付ける条件・検索の当て方・権限・同時の操作）」を「文書どうしの定義」で突き合わせさせること、手順 6 が 抜けた に書き換えるときに `fingerprint` の値を書くこと。`agents/red-team.md`・`references/spec-exit.md`・`references/qa-csv.md`・scaffold のスキルが同じことを言う | 片方だけ直す | 原本を 1 つにし、ほかは指す | 文面を読んで、指し先が在り、言っていることが本体（スクリプトの定数・終了コード）と食い違わない（関門が確かめる）。`check-skill-pointers.py` が緑 |
| A7 | 移行——壊れる変更（条件 1 の画面だけの反映先）と指紋の列の足し方を `references/spec-exit.md` に書く | 移行を書かない | 0.144.0 の移行の節 | 節が在り、手順が本体の振る舞いと合う |
| A8 | 本体の定数（列の名前・見る範囲・図の拡張子・指紋の形・印・画面の表のパス）が `references/spec-exit.md`・`qa-csv.md` の写しと一致する | 原本だけ・本体だけを変える | テストが突き合わせる | `test-check-review-record.py`・`test-check-spec-exit.py` の照合と、原本を崩すと不一致になる陽性対照 |
| A9 | spec-loop は screen-spec・design-system に依存しないまま——spec-loop のスクリプトで screen-spec の名前を持つのは `screen-gate.py` だけ、design-system の名前を持つのは `design-gate.py` だけ | 新しいコードが名前を持つ | パスで見るだけ | 既存のテスト（`test-check-infra-csv.py`・`test-merge-versions.py` など）が緑。`git grep` で新しい行が名前を持たない |
| A10 | 登録と版——spec-loop の版が 3 種類で揃って上がる・既存の歯止めが緑 | 版の据え置き | `check-plugin-versions.py`・`check-version-bump.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: A1〜A10 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: spec-review のスキルの手順の文（A6）に、実際の spec-review の実行が従うか——スキルを回す eval は CI から呼ばない（課金する）。文面と指し先までを関門が見る。

**生成物の該当判定**: 生成物なし——この周はリポジトリの生成物（図の書き出し・`skill-metrics.py` の生成ブロック）に触れない（`skill-metrics.py` は dev-loop の `SKILL.md` だけを測る）。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## 関門の進捗（再開点）

- 実装: `check-all.py`（run-serial 越し）116 本で緑（26 本を回し、残りは入力が変わらず CACHED）。1 回目は試料（`test-screen-gate.py` の `reflected()`）が条件 1 の画面だけの反映先で止まり 4 本が落ちた——試料に印を足して緑
- 割り目（手順 4）: 割らない（cruise の周。訊かず、/clear も案内しない）
- 実装のコミット: `e2de001b28e7accee48bb9f62d642836f44c99c7`
- 1 パス目の指摘対応の起点: `e2de001b28e7accee48bb9f62d642836f44c99c7`（1 パス目の 2 つの関門に渡した時点の HEAD）
- Verifier 1 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1707-verifier-1-20261130T052952Z.md`
- /code-review 1 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1707-code-review-1-20261130T052952Z.md`
- Verifier 1 パス目: 反証 2 件（V1-1・V1-2。起動した agent は `dev-loop:dev-loop-verifier`——呼び出しの結果は「報告を届けずに終わった」の形で、報告は報告のファイルに終わりの印つきで在った。`test-scaffold.py` は順番待ちで走らせられなかったと報告——静的な読解と CLI の実行まで）
- /code-review 1 パス目: 指摘 8 件（CR1-1〜CR1-8。報告のファイルに終わりの印つき。回帰テストの全体は順番待ちで走らせていないと報告）
- 1 パス目の指摘対応: 直す 4 件（V1-2・CR1-2・CR1-6・CR1-7）・残課題 6 件（下の「1 パス目の採否」）
- 1 パス目の指摘対応のコミット: `23b7cd12c8958cf770980b4d30fd92128500dbac`（`check-all.py` 116 本で緑——70 本を回し、残りは CACHED）。起点 `e2de001b` からの成果物の差分は 4 ファイル（0 行でない）→ 2 パス目を回す
- 割り目（2 パス目の前）: 割らない（cruise の周。訊かない）。残っているのは手順 5 の当て直し（Verifier 2 パス目）と手順 6 の 2 パス目（/code-review 2 パス目）の両方
- Verifier 2 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet。関門に渡した HEAD `23b7cd12c8958cf770980b4d30fd92128500dbac`）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1707-verifier-2-20261130T062308Z.md`
- /code-review 2 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1707-code-review-2-20261130T062308Z.md`
- Verifier 2 パス目: 反証 2 件（V2-1・V2-2。`test-scaffold.py --jobs 4` 試料 722・変異 572 も走らせて緑。報告のファイルに終わりの印つき・呼び出しの結果は「報告を届けずに終わった」の形）
- /code-review 2 パス目: 指摘 6 件（CR2-1〜CR2-6。すべて nit。外の複製で test-scaffold を含む回帰テストを回して緑）
- 2 パス目の指摘対応: 直す 4 件（V2-1・CR2-1・CR2-3・CR2-4）・残課題 4 件（下の「2 パス目の採否」）
- 狭いパスの起点: `23b7cd12c8958cf770980b4d30fd92128500dbac`（2 パス目の指摘対応を始める直前の HEAD。指摘対応の間に取り込みはしない）
- 狭いパスの終点: `4017ce3af376c6e4ddf2dee870ed215917294b97`（2 パス目の指摘対応のコミット。`check-all.py` 116 本で緑——31 本を回し、残りは CACHED）
- 狭いパス: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1707-narrow-1-20261130T072610Z.md`
- 狭いパス: 反証 0 件（報告のファイルに終わりの印つき。再開した子が 2026-11-30 に読んだ）。V2-1・CR2-3・CR2-4 は一致、CR2-1 は `check-review-record.py` 側が一致（歯止めを外す変異で落ちる）。
  **当てられなかった分**: CR2-1 の scaffold 側の試料（欄の無い 抜けた の行で警告して作る）を変異の下で走らせること——`test-scaffold.py` が前景 10 分を超えて Verifier が止めた（静的な読解のみ）。素通りした変異: なし
- 周の再開（2026-11-30T08:00Z ごろ。cruise の続きの依頼）: 前の起動の子の報告のファイルを使い、狭いパスの結果を書いて PR を作る
- PR: #1723（`49ddb60f`）。PR 側の CI: 20 pass・1 skipping（deploy）。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- 推奨に回すマージ前の判断: CR1-1・CR1-3（下の「振り分け」。直してからマージするものは無い——当て直し: 該当なし）

```dev-loop-gates
周の base: 6c8f7d60c4033a6a9cd976e4e03c8e684462371c
関門: Verifier 1 e2de001b28e7accee48bb9f62d642836f44c99c7 反証=2
関門: /code-review 1 e2de001b28e7accee48bb9f62d642836f44c99c7 指摘=8
関門: Verifier 2 23b7cd12c8958cf770980b4d30fd92128500dbac 反証=2
関門: /code-review 2 23b7cd12c8958cf770980b4d30fd92128500dbac 指摘=6
関門: 狭いパス 23b7cd12c8958cf770980b4d30fd92128500dbac 4017ce3af376c6e4ddf2dee870ed215917294b97 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 未証明
受入基準: A7 満たす
受入基準: A8 満たす
受入基準: A9 満たす
受入基準: A10 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| H1〜H6（上の「推奨で決めた仕様の穴」） | 採った（推奨の値） | 上の表 |
| 抜けた後の `spec/` の変更 | 見ない（守らないものに書く） | H2。spec-review が自分で書く場所で、feasibility の内部の行・中間表現も抜けた後に書く |
| 指紋の無い古い 抜けた の行は止めない | 警告して作る | H3。次の spec-review で指紋が残る |
| `反映先` の文の書き方で画面の表を指していない行（`画面 S-01 の項目表` のようにパスを書かない） | 数えない（守らないもの） | `反映先` は自由文。パス `requirements/screens/` で書いた行だけを機械で見る。書き方は `qa-csv.md` が決める |
| spec-review の手順の文に実際の実行が従うか | 未証明 | 上の「未証明」 |

### 1 パス目の採否

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1-1 | feasibility が抜けた後に共有の Q&A 表・基盤要件を書く通常の流れで、scaffold の前に spec-review をもう 1 回回すことになる（H2 の理由の文が feasibility の書き先と合わない・上限を 1 回使う） | 示せる（流れの読解。feasibility は `shared/qa.csv`・`shared/infra.csv` も書く） | 無し（A1 のとおりの振る舞い。上限は `満たさない`・`判定できなかった` の実行の行だけを数え、`抜けた` の回は数えない——「上限を 1 回使う」は事実でない。feasibility は内部の表（費用だけの選択）にも書くので、H2 の理由も成り立つ） | 残課題（spec-exit.md の「抜けた後の変更」に、feasibility の後も止まることは書いてある） |
| V1-2 | プロパティテスト `property_A3` が、NUL で区切る式（パスとバイトを `\0` でつなぐ）を素通りする——2 つのファイルを 1 つにつないだ全体と同じ指紋になるのに、性質の試料がその形を作らない | 示せる（Verifier が外の複製で `{"requirements/a": b"x\0requirements/b\0y"}` と 2 ファイルの全体が同じ指紋になる変異を作り、`property_problems` が空だった） | A3（証明「性質を破る変異で落ちる」） | 直す——2 つのファイルを区切りの語（`\0`・空・改行・`\0\0`・`:`）とパスにだけ付けた長さで 1 つにつないだ全体を、性質の試料に足す。変異「NUL で区切る」「パスにだけ長さを付ける」を `FINGERPRINT_MUTATIONS` に足し、どちらも性質で落ちる（直す前は NUL の変異が素通り——Verifier の陽性対照） |
| CR1-1 | 暫定反映の行を回答を変えずに確かめる（`反映済み` にする）だけでも `shared/qa.csv` が変わり、scaffold が止まって spec-review の回し直しが要る。どの文もこの経路に触れていない | 示せる（流れの読解） | 無し（A1 のとおりの振る舞い。文に無いのは食い違いではなく書き漏れ） | 残課題（PR コメントで、「抜けた後の変更」に確かめも数えると書くか、回答が変わらない確かめで指紋を写し直す手当てを決めるかを推奨つきで渡す） |
| CR1-2 | 移行の手順が「反映先を直すか印を書く」だけで、前の版（凍結した版）の行を直すと `check-frozen.py` が止める。同じ `No` の行を作業中の版の表に置く直し方が書いていない | 示せる（`versions.md` の Q&A は行の単位で重なる・`check-frozen.py` は凍結した版の変更で止める） | A7（移行の手順が本体の振る舞いと合う） | 直す——`spec-exit.md` の移行と spec-review の手順 2 に、前の版の行は同じ `No` の行を作業中の版の表に置いて直すと書く |
| CR1-3 | `spec/` を丸ごと外しているので、抜けた後に `spec/*.md`（業務ルール・テストケース）を手で書き換えても scaffold が作る。H2 の理由が正当化するのは `spec/qa-dev.csv`・`spec/spec_ir.json`・`spec/formal/` を外すことまで | 示せる（読解） | 無し（A3 は `spec/` を見ないことを求める——H2 で決めた範囲。周の途中で受入基準を変えられない） | 残課題（推奨: 外すのを 3 つに絞るフォローアップ。PR コメントのマージ前の判断に書く） |
| CR1-4 | 指紋は重ねた出力のバイトから作るので、spec-loop の版を上げて重ね方・CSV の書き出し方が変わると、中身を変えていなくても止まる。守らないものに無い | 示せない（今の版で書き出し方は変わっていない——起こりうる） | 無し | 残課題 |
| CR1-5 | `screens_only` は部分文字列で見るので、`proposal/spec/x.md`・「spec/ は変えない」・「画面だけで足りるかは未確認」でも通り、`Requirements/Screens/` は数えない。守らないものに挙がっていない形がある | 示せる（`/code-review` が外で当てた） | 無し（A5 は文字列で決まる。守らないものの表の書き漏れ） | 残課題 |
| CR1-6 | 陽性対照「崩した references で指紋の突き合わせが落ちる」の `shared/` の置換が見る範囲の行に届かず、列の名前の置換だけで落ちていた——見る範囲・除く拡張子・指紋の形の突き合わせに陽性対照が無い | 示せる（`/code-review` が外で当てた: shared の置換だけなら突き合わせは []） | A8（証明「原本を崩すと不一致になる陽性対照」） | 直す——陽性対照を項目ごと（列の名前・見る範囲の行・除く拡張子の行・指紋の形）の 4 つに分ける |
| CR1-7 | A9 の「screen-spec の名前を持つのは screen-gate.py だけ」が事実でなく、この周の `check-spec-exit.py` の docstring も `screen-spec/` を足した | 示せる（`git grep`） | A9（証明「新しい行が名前を持たない」） | 直す——docstring の例を `x-spec/` にする。A9 の意図は「探さない・読み込まない」で、ほかのスクリプトの docstring の名前（周の前から在る）と `scaffold.py` の終了コードの行（周の前から在る文に前置きを足しただけ）は数えない |
| CR1-8 | 列のある表で 抜けた の行の値が `-`・空でも、警告が「#1707 より前の記録」と言い切る——手順 6 の写し忘れと区別しない | 示せる（読解） | 無し（A4 は警告して作ること） | 残課題 |

### 2 パス目の採否

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V2-1 | `screens_only` の「指す」が部分文字列であることを、どのテストも判別しない——先頭一致（`target.startswith(SCREENS_REF)`）の変異が全部の回帰テストで緑。試料の `反映先` はどれもパスが文頭で、散文が先に来る実際の形を持たない | 示せる（Verifier が外の複製で当てた。`screens_only({"反映先": "共通仕様と requirements/screens/screens.csv"})` が原本 True・変異 False） | A5（証明「試料」が判別しない） | 直す——散文が先に来る `反映先` の試料を足し、先頭一致の変異を `MUTATIONS` に足す（直す前は素通り——Verifier の陽性対照） |
| V2-2 | `run_fingerprint` の `.strip()` を外す・実行の行で絞らない・最初の行を取る変異が素通り | 示せない（前後に空白のある指紋・同じ `回` の行が 2 つある記録は決まりの外で、到達を確かめていない） | 無し | 残課題 |
| CR2-1 | 確かめ「run_fingerprint が列の足りない行を None と読む」は、実行の行でない行で確かめていて長さの歯止めに届かない。歯止めを外すと、欄の欠けた 抜けた の行で scaffold が想定外の例外（2）になるのに、どのテストも捕まえない | 示せる（`/code-review` が外で歯止めを外し、テストが緑のまま） | A4（列の無い 抜けた の行は警告して作る——その行の列が無い形を確かめていない） | 直す——欄の無い 抜けた の実行の行で None と読むことを確かめ、scaffold の試料にも足す（警告して作る） |
| CR2-2 | 条件 1 の出力が「反映先が画面の表だけ」と言うが、判定は「画面の表を指し `spec/` を指さない」——決定表にも反映した行でも同じ文が出る | 示せる（読解） | 無し（A5 は `spec/` を指さないことで決まる。出力の文の書き方） | 残課題 |
| CR2-3 | 移行の近道（`git log` で記録の行の後に変更が無ければ今の指紋を写してよい）は、未コミットの変更と記録の行と同じコミットの変更を見ず、確かめていない変更を指紋に変えうる | 示せる（手順どおりに当てると、未コミットの `shared/qa.csv` の変更が指紋に入る） | A7（移行の手順が本体の振る舞い——抜けた後の変更で止まる——と合う） | 直す——近道を消す（移行は spec-review をもう 1 回回すことだけにする） |
| CR2-4 | `screens_ref_mismatches` の陽性対照が qa-csv.md の印を崩す 1 通りだけで、spec-exit.md 側の照合とパスの照合に対照が無い（CR1-6 と同じ型） | 示せる（テストの中身） | A8（証明「原本を崩すと不一致になる陽性対照」） | 直す——spec-exit.md のパス・印、qa-csv.md のパスを崩す対照を項目ごとに足す |
| CR2-5 | autopilot の `commit` の段は、条件 1 を止める行の起票元が仕様レビューでなければ「利用者の回答待ち」で止める——画面だけの反映先で止まった行は回答待ちではない | 示せる（読解） | 無し（A6 の文書に autopilot は無い。止まる側に倒れる） | 残課題 |
| CR2-6 | 計画の変更範囲に `CLAUDE.md` の `scaffold.py` の項を挙げたのに、その項を直していない | 示せる（差分） | 無し | 残課題 |

### 狭いパスの採否

狭いパスの反証は 0 件（採否の表に載せる行なし）。

## 手順 8 の記録

### 振り分け（`references/found-lines.md`）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| V1-1 feasibility が抜けた後に共有の表を書くと scaffold が止まる | #1707 Verifier 1 パス目 | 示せる（読解）——A1 のとおりの振る舞い | 記録だけ（意図した振る舞い。`spec-exit.md` に書いてある） |
| CR1-1 暫定反映を確かめる（回答を変えない）だけでも止まる | #1707 /code-review 1 パス目 | 示せる（読解）——A1 のとおり | 記録だけ。ただし手当ての選び方は利用者の判断が要るので、マージ前の判断（推奨）にも載せる |
| CR1-3 `spec/*.md` の手での書き換えを見ない | #1707 /code-review 1 パス目 | 示せる（読解）——H2 で決めた範囲 | 記録だけ。範囲（H2）を絞るかは利用者の判断が要るので、マージ前の判断（推奨）にも載せる |
| CR1-4 spec-loop の版で書き出し方が変わると指紋が変わる | #1707 /code-review 1 パス目 | 示せない | 記録だけ |
| CR1-5 `screens_only` の部分文字列のまれな書き方 | #1707 /code-review 1 パス目 | 示せる（合成の文字列） | 記録だけ（まれな書き方） |
| CR1-8 警告の文言が写し忘れと古い記録を分けない | #1707 /code-review 1 パス目 | 示せる（読解） | 記録だけ（文言） |
| V2-2 `run_fingerprint` の `.strip()`・行の絞りの変異が素通り | #1707 Verifier 2 パス目 | 示せない | 記録だけ（試料の穴） |
| CR2-2 条件 1 の出力の文が判定より狭い | #1707 /code-review 2 パス目 | 示せる（読解） | 記録だけ（文言） |
| CR2-5 autopilot の commit の段が画面だけの行を「回答待ち」と呼んで止める | #1707 /code-review 2 パス目 | 示せる（読解）——止まる側 | 記録だけ（文言。止まる向き） |
| CR2-6 `CLAUDE.md` の `scaffold.py` の項を直していない | #1707 /code-review 2 パス目 | 示せる（差分） | 記録だけ（文言。狭いパスの後にコミットを足すと関門を通らない） |
| 狭いパスで当てられなかった CR2-1 の scaffold 側の試料 | #1707 狭いパス | 指摘ではない（当てられなかった分） | 記録だけ（`check-all.py` の `test-scaffold.py` は 4017ce3a で緑） |

直すの行: 0 件。捨てる: 0 件。

### 効いた行

- 効いた行: V-03（V1-1。記述と事実——H2 の理由の文と feasibility の書き先）
- 効いた行: V-06（V1-2。緑を穴と読む前に、独立の変異で性質を破る入力を示した）
- 効いた行: V-10（V1-2。プロパティテストの行の判別力）
- 効いた行: R-02（CR1-1・CR1-2・CR1-4・CR1-7・CR1-8・CR2-2・CR2-3・CR2-6。記述と事実）
- 効いた行: R-04（CR1-5・CR1-6・CR2-1。外で当てた）
- 効いた行: R-01（CR1-6・CR2-1・CR2-4。陽性対照が判別するか）
- 効いた行: V-05（V2-1。実行されない主張を当てた）
- 効いた行: V-06（V2-1。先頭一致の変異で素通りを示した）

（CR1-3 は「決着の理由が誤っている」の但し書き、CR2-5 は「該当なし」、V2-2 は番号なし——台帳の行に当てない。）

### 切り分けの層

学びなし（同じ失敗の単位を切り方で消せる形は見ていない——3 つの提案は同じ害を止める組で、分けると抜けた後の再レビューが同じ見落としをする）。

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H6 とマージ前の判断 CR1-1・CR1-3 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
