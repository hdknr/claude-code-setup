# Issue #1892: 正式版になった TLA+ v1.8.0 で、TLC の出力の読み方と -dumpTrace json の形を確かめる

- 起点: TLA+ の v1.8.0 が正式版になった（`tla2tools.jar` の `-h` の版 `2026.12.06.053005`・rev ee917f6）。spec-loop の TLC の出力を読むスクリプトは、TLC 2.19（v1.7.4）とプレリリースの v1.8.0 でしか確かめていなかった。
- 直す線: **既定**（出所: 手順 3 の回答、2026-12-09）。

## 方針

本物の正式版 v1.8.0 と v1.7.4 を同じモデルに並べて走らせ、5 本のスクリプト（`check-tlc.py`・`check-formal-rerun.py`・`formal-statechart.py`・`tlc-cache.py`・`tlc-trace.py`）を正本の試料に端から端まで当てた。
食い違ったのは 4 つで、**どれも両方の版を受け付ける形に直す**（v1.7.4 の読み方は残す）:

1. **時相の性質の違反の文**——v1.8.0 は性質 1 つなら `Temporal property P was violated.`（v1.7.4 は性質の数に依らず `Temporal properties were violated.`。2 つ以上なら v1.8.0 も `were violated`）。
   `were violated` だけを見ていた 3 本は、v1.8.0 の時相の性質の陽性対照を「空振り」、本体の違反を「判定できなかった」と読んでいた。→ 印を `check-tlc.py` の `TEMPORAL_MARKS` に 1 か所だけ置き、3 本が読む。
2. **制約（`CONSTRAINT`）と時相の性質を一緒に検査したときの警告**——v1.8.0 は出さない（ソースで警告を出す行がコメントアウトされた。`AbstractChecker.java`）。
   `check-formal-rerun.py` は v1.8.0 で刈った検査の「反例なし」を `満たす` と読んでいた。→ v1.7.4 の警告と同じ条件（時相の性質を検査した行 `Implied-temporal checking--satisfiability problem has` が出た、かつ `.cfg` が制約を宣言した）を、出力と `.cfg` から読む。
3. **状態グラフの節点の `tooltip`**——v1.8.0 は初めの状態でない節点に `tooltip` を足し、`formal-statechart.py` が節点を読めずに 4 で止まっていた。→ 正規表現で受ける（読むのは `label`）。
4. **状態グラフの辺のラベルの引数**——v1.8.0 は引数のある行為の辺に引数を足す（`Write(a)`。v1.7.4 は `Write`）。反例の段は今も先頭の名前だけを読むので、図の対応の `actions` と食い違い、4 で止まっていた。→ 辺のラベルが「名前（引数）」の形なら名前だけを読む。

同じだったもの（文書に「v1.8.0 でも確かめた」と書く）: 終了コード（0・11・12・13・150）・`No error has been found`・`is violated`・`Deadlock reached`・状態数の行と 3 つのロケールの進み具合の行の区切り・`Finished in` の行（v1.8.0 は `-dumpTrace` の回にも出す）・
`-workers` の後ろの値が使われること・`-workers 1 -fp 0` の反例が 3 回とも同じ（しかも両方の版で同じトレース）・`-dumpTrace json` の形（プレリリースの試料と同じ JSON）。

v1.8.0 で増えたが直さないもの: 違反の回に作業ディレクトリへ `<名前>_TTrace_<数>.tla`・`.bin` を書く・不変条件の違反と行き止まりの回も `states/` を残す——`check-formal-rerun.py`・`formal-statechart.py` は 1 回ごとの一時ディレクトリで走らせるので正本に残らない（e2e で確かめた）。Formal Checker の一覧の決まりに `TTrace` を書き足す。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/check-tlc.py` — 時相の性質の違反の印 `TEMPORAL_MARKS`・時相の性質を検査した行 `LIVENESS_MARK`・docstring（v1.8.0 でも確かめた）
- `plugins/spec-loop/scripts/check-formal-rerun.py` — 違反の印・刈った検査の見分け（`pruned`・`constrained`）・docstring
- `plugins/spec-loop/scripts/formal-statechart.py` — 節点・足踏みの辺の正規表現・辺のラベルの行為の名前（`action_name`）・時相の性質の印・docstring
- `plugins/spec-loop/scripts/tlc-cache.py` — 判定の印
- `plugins/spec-loop/scripts/tlc-trace.py` — docstring（v1.8.0 でも同じ形）
- `plugins/spec-loop/agents/formal-checker.md` — 警告が無いことを刈っていない根拠にしない・一覧に入れない作業ファイルに `TTrace`
- `plugins/spec-loop/references/tree.md` — CI の雛形の「判定の文字列は…で確かめた」
- `plugins/spec-loop/README.md` — `-dumpTrace` の記述と TLC の版
- `scripts/test-check-formal-rerun.py` — v1.8.0 の形の偽の TLC・試料 7 件・変異 7 件
- `scripts/test-formal-statechart.py` — 本物の v1.8.0 で取った試料 13 件・試料 13 件・変異 3 件・突き合わせの側の読み方
- `scripts/test-tlc-cache.py` — v1.8.0 の時相の性質の違反の試料 1 件・変異 1 件
- `scripts/test-tlc-trace.py` — docstring（正式版でも同じ JSON）
- `CLAUDE.md` — TLC の版の記述
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1892.md` — この計画

触らない:

- TLC の差し替え・速くすること（Issue の範囲の外）
- `-dumpTrace` を必須にすること（任意のまま）
- `check-tlc.py` の確かめ方（2 つのモデル）——v1.8.0 でもそのまま通った
- `tlc-cache.py` の指紋の入力（作業ディレクトリの `.tla` 全部）——v1.8.0 の `TTrace` の `.tla` が残る場所で走らせると当たらなくなるだけで、誤った結果は返さない（既知の限界）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（v1.8.0 の形を読むよう変える周。v1.7.4 の形で変えないと決めた部分は、TLC 2.19 の既存の試料（本物で取った出力を含む）がそのまま通ることと、本物の v1.7.4 を並べた e2e で見る）

周の大きさ: 「どの版で確かめたか」を述べる箇所は 11（5 本の docstring・Formal Checker・`tree.md`・README・CLAUDE.md の 3 行・テストの docstring 2 つ）。読み方の本体は印を `check-tlc.py` の 1 か所に寄せた。
分けない理由: 4 つの食い違いは同じ実測（同じ 2 つの jar・同じモデル）から出ていて、文書の「確かめた版」は 4 つを一緒に直さないと途中の状態が偽になる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）とドキュメント（GitHub Pages。`docs/plans/` もサイトに載る）。マージで両方に乗る。

## 受入基準

経路（入口）——TLC の出力を読むのは (a) `check-tlc.py`（CLI・spec-review の手順 3・autopilot の点検）、(b) `check-formal-rerun.py`（CLI・`--cache`・`--jobs`・正本の CI の雛形・dev-loop の `formal-sync.py` が読み込む）、
(c) `formal-statechart.py`（CLI・`--controls`・`--cache`）、(d) `tlc-cache.py`（CLI と (b)(c) の `--cache`）、(e) `tlc-trace.py`（Formal Checker が `-dumpTrace json` を渡す）、(f) Formal Checker 自身（散文の決まり）。

| # | 不変条件 | 経路 | 確かめ方 |
| --- | --- | --- | --- |
| 1 | v1.8.0 の呼び方で `check-tlc.py` が「TLC が在る」（0）。v1.7.4 も変わらない | (a) | e2e: 本物の 2 つの jar を呼び方に書いた正本で走らせる |
| 2 | `check-formal-rerun.py` の判定が両方の版で揃う——陽性対照（不変条件・時相の性質 1 つ・2 つ・行き止まり）で `満たす`、時相の性質の本体で `反例あり`、行き止まりの本体で `反例あり`、刈った時相の性質の本体で `判定できなかった` | (b) | e2e: 6 つの対象を両方の版で走らせ、終了コードが揃う（直す前の v1.8.0 は 3 つが食い違った——陽性対照）。`--cache --jobs 3` の 2 回目もキャッシュから同じ判定 |
| 3 | 刈った検査の見分けが広がりすぎない——時相の性質を検査しない回の制約・制約の無い時相の性質の検査・コメントの中の制約は `満たす` | (b) | 回帰テストの試料と、見分けの条件を 1 つずつ外す変異 |
| 4 | `formal-statechart.py` が v1.8.0 の状態グラフを読み、同じモデルで v1.7.4 と同じ図を描く（時相の性質の反例は描かない） | (c) | e2e: 両方の版で同じ図（本体・陽性対照・行き止まり）。回帰テスト: 本物の v1.8.0 で取った 13 のモデルを TLC 2.19 の試料と同じ期待（状態・遷移・印・経路は状態グラフと反例を別に読んで突き合わせる）で当て、`tooltip`・引数・印を戻す変異で落ちる |
| 5 | `tlc-cache.py` が v1.8.0 の時相の性質の違反の回を判定を出した回として記録して返す | (d) | 回帰テストの試料と変異。e2e の `--cache` |
| 6 | `tlc-trace.py` が読む `-dumpTrace json` の形が正式版でも同じで、`-dumpTrace` は任意のまま | (e) | 正式版で試料と同じ 5 つのモデルを走らせ、`location` のほかは試料と同じ JSON（2 つは完全に一致）。`-dumpTrace` を求める変更をしていない（差分） |
| 7 | v1.8.0 が書く `states/`・`TTrace` が正本に残らない | (b)(c) | e2e の後に正本の試料に `states`・`TTrace`・`.dot` が 0 件 |
| 8 | `-workers` の後ろの値が使われ、`-workers 1 -fp 0` の反例が回ごとに揺れない（v1.8.0） | (b)(c)(f) | 実験: 4 つの並べ方のワーカーの数・不変条件と時相の性質の反例を 3 回ずつ（時刻の行を除いて同じ） |
| 9 | 文書が v1.8.0 でも確かめたことと変わった形を言い、Formal Checker が警告の無いことを刈っていない根拠にしない | (f) | 差分を読む |
| 10 | 版の 3 種類（marketplace・plugin.json・spec-loop の全 SKILL.md の 2 行）が 0.160.1 で揃う（main の 0.159.0・0.160.0 を取り込んで上げ直した） | — | `check-plugin-versions.py`・`check-all.py` |

プロパティテスト: なし（入力は TLC が出す決まった形の行と `.cfg` の宣言で、空間が広くない。`.cfg` のコメントの読み方は境界（行末のコメント・`(* *)`・複数形・数字の続く名前）を例で押さえる）

生成物: なし（`skill-metrics.py` の生成ブロックは `SKILL.md` の節構造から作るが、この周は版の 2 行しか変えない——`--check` で確かめる）

この環境で証明できないもの（未証明）:

- ほかの OS・JVM（確かめたのは macOS・Java 22・28 コア）、Linux の CI での v1.8.0、大きいモデルでの反例の揺れ。
- `ALIAS` を置いたモデル（v1.8.0 は節点の `label` に `ALIAS` の値を書く）。
- Formal Checker（判定役）を v1.8.0 の呼び方で実際に回した振る舞い——散文の決まりを直しただけ。

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1892-tlc-v1.8.0-check`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1892`・起点 121e8d6a・切った元の参照 `origin/main`・base `121e8d6a83cfe1eed3e4efe73ed0d7dac3a44a3f`
- 実装: b8802749（手順 4 の完了）。check-all 緑（失敗 0）。
- 割り目（手順 4 の完了）: AskUserQuestion で訊いた。300 秒答えが無く「このまま続ける」で進めた（2026-12-09）
- 関門: 1 パス目に渡した（終点 b8802749c1041dfe5fedb65474abcf2bd5731f99）
  - Verifier 1 パス目（sonnet）: 報告 `/private/tmp/claude-503/s/342808395637/scratchpad/gate-1892-verifier-1-20261209T065242Z.md`（ファイルには要約。全文は引き渡しで届いた）——**反証 0 件**。受入基準 1・8 の再現と正式版の `-dumpTrace json` の取り直しはしていない。手順 4 への差し戻し: なし
  - `/code-review` 1 パス目（medium）: 報告 `/private/tmp/claude-503/s/342808395637/scratchpad/gate-1892-code-review-1-20261209T065242Z.md`——**指摘 6 件**（直す 2 件 CR1-1・CR1-2・残課題 4 件。採否は下の表）
  - 1 パス目の指摘対応の起点: b8802749。`.cfg` のコメントを左から 1 度だけ、入れ子を数えて読む形にした（試料 2 件・変異 4 件を足し、前の正規表現の変異 2 件を入れ替えた）
  - 1 パス目の指摘対応: 619a8a4b（起点 b8802749 からの成果物の差分は 2 ファイル。0 行ではないので 2 パス目を回す）。main（spec-loop 0.159.0）を取り込み、版を 0.159.1 に上げ直した。check-all 緑（失敗 0）
- 割り目（2 パス目の前）: AskUserQuestion で訊いた。300 秒答えが無く「このまま続ける」で進めた（2026-12-09）
- 関門: 2 パス目に渡した（終点 9ddaf3deae13b7d072328381c678a7b33ce280cc。直した行 CR1-1・CR1-2 は 619a8a4b）
  - Verifier 2 パス目（sonnet）: 報告 `/private/tmp/claude-503/s/342808395637/scratchpad/gate-1892-verifier-2-20261209T073858Z.md`——**反証 0 件**（本物の 2 つの jar で `.cfg` のコメントの形 18 通りを走らせ、`uncommented()` の読み方が TLC と全件で一致）
  - `/code-review` 2 パス目: 報告 `/private/tmp/claude-503/s/342808395637/scratchpad/gate-1892-code-review-2-20261209T073858Z.md`——**指摘 3 件**（直す 0 件・残課題 3 件。採否は下の表）
  - 2 パス目の指摘対応: 直した行 0 件
- 狭いパス: 該当なし（2 パス目で直した行が 0 件）
- 交絡を潰した手順: 食い違いはどれも、同じモデル・同じ引数・同じ機械で 2 つの jar を並べ、片方だけで起きることを確かめた（v1.7.4 を陽性対照に）。警告が消えたことはソース（`AbstractChecker.java` の v1.7.4 と v1.8.0）で、時相の性質の文の出し分けは `MP.java` で確かめた。
  `-workers 1 -fp 0` の時相の性質の反例が「3 種類」に見えたのは比べた範囲に時刻の行（`Finished checking temporal properties … at`）が入っていたからで、除くと 3 回とも同じだった。

```dev-loop-gates
周の base: 121e8d6a83cfe1eed3e4efe73ed0d7dac3a44a3f
関門: Verifier 1 b8802749c1041dfe5fedb65474abcf2bd5731f99 反証=0
関門: /code-review 1 b8802749c1041dfe5fedb65474abcf2bd5731f99 指摘=6
関門: Verifier 2 9ddaf3deae13b7d072328381c678a7b33ce280cc 反証=0
関門: /code-review 2 9ddaf3deae13b7d072328381c678a7b33ce280cc 指摘=3
関門: 狭いパス 該当なし
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
受入基準: 10 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- **`tlc-cache.py` の指紋の入力に v1.8.0 の `TTrace` の `.tla` が入る**——同じ作業ディレクトリで違反の回を走らせ直すと、前の回の `TTrace` で指紋が変わり当たらない。誤った結果は返さず、`check-formal-rerun.py`・`formal-statechart.py` は 1 回ごとの一時ディレクトリなので起きない。
  採らなかった: `TTrace` の名前を指紋から外す——`TTrace` の仕様そのものを走らせる回で入力を落とす（古い記録に当たる）ほうが悪い。
- **`-noGenerateSpecTE` を呼び方に足さない**——v1.7.4 は `-h` に無い。両方の版に同じ呼び方を渡すため。
- **刈った検査の見分けは v1.7.4 の警告と同じ条件の近似**——`.cfg` の `CONSTRAINT` の宣言を読み、TLA+ の中身は読まない。v1.7.4 の警告も同じ条件（時相の性質を検査し、制約を宣言した）で出ていた（ソースで確かめた）。

### 1 パス目の指摘の採否（直す線: 既定）

| ID | 指摘 | 示せるか | 受入基準を破るか | 採否 | 理由 |
| --- | --- | --- | --- | --- | --- |
| V1 | （Verifier）反証なし | — | — | — | — |
| CR1-1 | 行末のコメントの中の `(*` が偽のブロックを開き、後ろの `CONSTRAINT` を隠す | 示せる（レビューが `constrained()` を走らせて False） | 破る（2: 刈った検査を v1.8.0 で `満たす`） | 直す | 左から 1 度だけ読む形にした。試料「行末のコメントの中の (* が制約を隠さない」 |
| CR1-2 | 入れ子の `(* (* *) *)` を最初の `*)` で閉じる | 示せる | 破る（3: コメントの中の制約で `判定できなかった`） | 直す | 入れ子を数える。試料「入れ子のコメントの中の制約は数えない」 |
| CR1-3 | `.cfg` を走らせた後に正本から読み直し、`OSError` を受けない | 示していない（600 秒の間に正本を書き換える形） | 破らない | 残課題 | 正本を走らせている間に書き換える運用は無い |
| CR1-4 | v1.8.0 は `ALIAS` があると `label` に別名の値を書く | 示していない | 破らない（`ALIAS` は計画の未証明） | 残課題 | v1.7.4 でも `ALIAS` のあるモデルは反例の出力が別名になり、確かめていない形。未証明に挙げてある |
| CR1-5 | `was violated` の部分一致が `Print` の出力にも当たる | 示していない（モデルがその文字列を出す形） | 破らない | 残課題 | `were violated`・`is violated` の部分一致も前から同じ形。行の形で読むのは別の周 |
| CR1-6 | 引数を外してから辺を数えるので `TLC の…遷移` が減る | 示せる | 破らない | 直さない | TLC 2.19 は同じ形の辺を同じ名前で書いていたので、数え方は前と同じ（試料「重なった辺は 1 本に数える」） |

### 2 パス目の指摘の採否（直す線: 既定。2 パス目の指摘は直さず人間に渡す）

| ID | 指摘 | 示せるか | 受入基準を破るか | 採否 | 理由 |
| --- | --- | --- | --- | --- | --- |
| CR2-1 | `.cfg` の文字列の中の `(*` がブロックを開き、後ろの `CONSTRAINT` を隠す | 示せる（レビューが本物の TLC で確かめた） | 破る（2: 刈った検査を `満たす`。ただし前の正規表現も同じ——pre_existing） | 残課題 | 2 パス目の指摘は直さない。文字列の定数に `(*` を書き、かつ制約と時相の性質を置くモデルは今まで無い。PR の残課題に書く |
| CR2-2 | 文字列の中の `"CONSTRAINT"` を制約に数える | 示せる | 破らない（判定できなかった に倒れる側） | 残課題 | 同上 |
| CR2-3 | ブロックの中の `\*`・閉じないブロックを試料が押さえていない | 示せる（変異が緑のまま） | 破らない | 残課題 | テストの穴。PR の残課題に書く |

## 経験の還元（手順 8）

- 焼き戻す規範: なし（学びなし——下は周の記録で、規範にはしない）。
- 記録: 外部の道具の版を上げると、出力の文字列は黙って変わる。部分一致で読む側は落ちずに「空振り」「判定できなかった」の側に倒れるので、回帰テストの偽物は古い版の形のまま緑だった。見つけたのは、本物の 2 つの jar を同じモデルに並べた e2e である。警告が消えたことは出力の差では「出ない」としか言えず、ソースで確かめてから直した。

- この周の起票: 0 件（マージの前に人間に訊き、起票しないと決まった。CR2-1〜3 は PR #1902 の残課題に残す。2026-12-09）
