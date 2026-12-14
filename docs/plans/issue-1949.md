# Issue #1949: spec-loop: 形式検査の性質を記録に残し、性質ごとの陽性対照で空振りを見る

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**spec-loop を minor で上げる**——前から残した記録（`性質` の行が無い・性質ごとの陽性対照が無い）が `formal-baseline.py check` で 1、`check-formal-rerun.py` で 4 になる壊れる変更で、版が 0.x なので minor（CLAUDE.md の「プラグインの更新」）。移行の手順は `references/tree.md` の「性質と性質ごとの陽性対照」。
  marketplace・plugin.json・spec-loop の全 `SKILL.md`（8 本）の 2 行。始めは 0.170.1 → 0.171.0。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から上げ直す。

## 設計

- **記録の `性質` の行**（欠ければ違反）: `` `<名前>` `<ファイル>:<行>` <1 文> `` を `、` で並べる。`formal-baseline.py check` が形・2 回・根拠のファイルと行（作業中の版から前の版へ探す。`spec/formal/` の中は不可）と、
  **TLC の本体の `.cfg` の `INVARIANT`・`PROPERTY`（複数形も。注釈の外）と名前の集まりが同じこと**を見る。
- **`到達の確かめのファイル` の行**（任意）: 到達の確かめを陽性対照の一覧から分ける。ほかの一覧と重なれば違反。`検査の重さ` の対象にも入る。
- **`check-formal-rerun.py`**: 陽性対照は、TLC の出力の違反の名前（`Invariant X is violated`・`Action property X is violated`・v1.8.0 の `Temporal property X was violated`。名前の無い TLC 2.19 の `Temporal properties were violated` は陽性対照の `.cfg` の時相の性質が 1 つのときだけ）で本体の性質に結ぶ。
  陽性対照の無い性質・どの性質の違反でもない陽性対照（行き止まりだけを含む）・性質を検査しない本体・届かない到達の確かめ・両方の一覧にある名前は 4。到達の確かめは反例が出ても性質に数えない。
- **spec-review の手順 3「性質の対応」**: 形式検査の対象があるレビューでは Red Team を Formal Checker の報告の後に起こし、報告の `性質` と性質の定義を渡して、根拠の行と食い違う・弱い・自明な性質と、どの性質にも当たらない仕様の性質を挙げさせる（判定役の起動の数を増やさない——`judge-runs.py` の記録の表は回・レビュー・判定役・役で 1 行）。
- Formal Checker の定義（8000 字の目安）は報告の表に `性質` の行を足し、一覧の分け方と陽性対照の作り方は `references/formal-tlc.md` の新しい節「性質と陽性対照」へ出す。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/formal-baseline.py` — `性質`・`到達の確かめのファイル` の項目、`check_properties`・`checked_properties`・`evidence`、重なりの違反、`検査の重さ` の対象、docstring
- `plugins/spec-loop/scripts/check-formal-rerun.py` — `tlc_reaches`・`broken_properties`・`read_cfg`、性質ごとの判定、到達の確かめの走らせ直し、docstring
- `plugins/spec-loop/references/tree.md` — 記録の表の 2 行・木の 1 行・`check` の段落・節「性質と性質ごとの陽性対照（#1949）」（移行の手順）
- `plugins/spec-loop/references/spec-exit.md` — 条件 4 と空振りの段
- `plugins/spec-loop/references/formal-tlc.md` — 節「性質と陽性対照」・分けた 1 本の到達の確かめ・報告の道具の列
- `plugins/spec-loop/agents/formal-checker.md` — 一覧の分け方の指し先・空振りの 2・報告の表の `性質`
- `plugins/spec-loop/agents/red-team.md` — 見るもの「形式検査の性質の対応」
- `plugins/spec-loop/skills/spec-review/SKILL.md` — Red Team の起動の順・「性質の対応」・「モデルを残す」の記録の 2 行・検査の重さの対象
- `plugins/spec-loop/skills/formal-baseline/SKILL.md` — 止まるときに「性質の対応はまだ確かめていない」を示す
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-check-formal-rerun.py` — 偽の TLC の `BREAK=`・`TBREAK=`、性質ごとの陽性対照の試料・#1949 の試料・変異・docstring
- `scripts/test-check-formal-rerun-jobs.py` — 試料の本体に時相の性質を足し、行き止まりを通る回の陽性対照から外す
- `scripts/test-formal-baseline.py` — `性質`・到達の確かめの試料・変異
- `scripts/test-intake-code.py` — 形式検査の対象の取り込みの通しの試料の記録に `性質` と根拠の行を足す
- `CLAUDE.md` — `check-formal-rerun.py` と `formal-baseline.py` の説明
- `docs/plans/issue-1949.md` — この計画

触らない:

- `plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py`——`tlc_bodies` と `陽性対照のファイル` を読む。到達の確かめを走らせ直さないのは残課題（下の既知の限界）
- `plugins/spec-loop/scripts/formal-statechart.py`——`--controls` は陽性対照のファイルのまま
- `plugins/spec-loop/scripts/intake-code.py`・`judge-runs.py`——記録の形を読まない・判定役の数を変えない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「記録の項目」を述べる箇所は 4 つ（`formal-baseline.py` の `ITEMS`・docstring、`tree.md` の表——テストが突き合わせる、spec-review の「モデルを残す」）。「陽性対照の数え方」は 4 つ（`check-formal-rerun.py` の docstring、`formal-tlc.md`、`formal-checker.md`、`spec-exit.md`）。
分けない理由: Issue の受入基準 1〜3 は同じ記録の形と判定の両側で、片方だけ入れると記録と走らせ直しが食い違う。4・5 はその決まりの使い方と移行で、分けると移行の手順の無い壊れる変更が配布される。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）とドキュメント（GitHub Pages。CLAUDE.md はサイトに載らない）。

## 受入基準

経路（入口）——(a) spec-review・formal-baseline が残したモデルに `formal-baseline.py check` を当てる、(b) spec-exit の条件 4・正本の CI の雛形・dev-loop の `formal-sync.py` が `check-formal-rerun.py` を走らせる、(c) spec-review の手順 3 が判定役を起こす。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | Formal Checker の報告の形と記録の項目に `性質`（名前・`ファイル:行`・1 文）があり、`formal-baseline.py check` が欠け・根拠の無い性質を違反にする | (a) | `test-formal-baseline.py` の試料と変異・tree.md と本体の写しの突き合わせ |
| 2 | `check-formal-rerun.py` が陽性対照の無い性質がある本体を 4 にする。`TRUE` を足した本体と到達の確かめだけの記録で 4、性質ごとの陽性対照がそろえば 0 | (b) | `test-check-formal-rerun.py` の試料（陽性対照つき）と変異 |
| 3 | 到達の確かめが陽性対照の一覧と分かれ、空振りでない根拠に数えられない | (a)(b) | 両テストの試料（一覧に混ぜると 4・両方にあると違反） |
| 4 | spec-review の手順に、モデルの性質と仕様の性質の対応を判定役（Red Team）が確かめる段がある | (c) | 読み比べ（SKILL.md・red-team.md） |
| 5 | 移行の手順が `references/` にある | — | 読み比べ（tree.md の節） |
| 6 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ: 受入基準 × 2 つの関門 × 2 パス。

この環境で証明できないもの（未証明）: **本物の TLC の行為の性質の違反の行の形**（`Action property X is violated`）——本物の TLC で走らせていない。形が違えばその性質は「陽性対照が無い」（4）になり、緑にはならない向きの誤り。
**名前を読めない違反の行**（時相の性質を 2 つ以上同時に破った `Temporal properties P and Q were violated.`・初めの状態の `Property X is violated by the initial state`。TLC のメッセージの形から読んだだけ）——読めなければその陽性対照は 4 になる、緑にならない向き（1 パス目 CR1-3）。初めの状態での違反の行の形（`Invariant X is violated by the initial state`。到達の確かめではこれを届いたと読まない——2 パス目 CR2-2）も本物の TLC で取っていない——形が違えば、名前つきの違反として「届いた」と読みうる向き。
**本物の判定役が「性質の対応」で弱い性質を見つけるか**——`claude` を起こさない（課金）。手順と定義の文面までを確かめる。

生成物: なし。プロパティテスト: なし（性質の名前の集まりの一致は試料で境を当てる）。差分テスト: なし（振る舞いを変える周）。

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 陽性対照が性質の定義そのものを `FALSE` に書き換えて破る形 | 機械では見ない（docstring の守らない・formal-tlc.md で禁じる） | 定数を変えて破る壊し方もあり、設定・定義の一致は求められない |
| dev-loop の `formal-sync.py` は `到達の確かめのファイル` の行とファイルを、保存したモデルとコードのモデルの間で比べない（`COMPARED_ITEMS`・バイトの比較は本体と陽性対照だけ） | 残課題（1 パス目 CR1-2 で理由を直した） | 走らせ直し（`rerun`）は両方のモデルで到達の確かめを走らせるが、コードのモデルの写しで到達の確かめを消す・書き換える弱め方は「弱めた違い」として捕まらない。dev-loop の側の変更で、この周の受入基準（spec-loop の記録と走らせ直し）の外 |
| `formal-statechart.py` は到達の確かめを図に描かない | 残課題 | 図は本体と陽性対照の反例で足りる |
| formal-baseline の入口は Red Team を呼ばないので性質の対応を確かめない | 止まるときに示す | 次の spec-review で確かめる |

## 関門の採否

### 1 パス目（Verifier: 反証 0 件／/code-review: 指摘 4 件（中 1・低 3）。どちらも 290f7289 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 1（CR1-1） | 到達の確かめを `violated(out)` で判定し、行き止まり（`Deadlock reached`）だけのモデルが「届いた」で `満たす` になる——何も許さないモデルの空振りを通す | 示せる（290f7289 の写しで `target(reach=("DEADLOCK",))` が rc 0・`満たす`。直した後は試料「到達の確かめが行き止まりだけ」が 4） | 3（到達の確かめを空振りでない根拠にしない）と docstring の守る行 | 直した——到達の確かめも、その `.cfg` が検査する性質の名前の違反を求める。試料 2・変異 2 を足した |
| /code-review 1（CR1-2） | 既知の限界の「formal-sync.py は到達の確かめを走らせ直さない」は事実と違う（`rerun` は走らせる）。本当の穴は `COMPARED_ITEMS`・バイトの比較が到達の確かめを比べないこと | 示せる（読んだ行。formal-sync.py の 247・470〜490 行） | 無し（計画の記述の誤り。dev-loop の側の穴はこの周の受入基準の外） | 直した（計画の既知の限界の理由）・穴は残課題 |
| /code-review 1（CR1-3） | 時相の性質 2 つ以上の違反・初めの状態の違反の行は名前を読めない | 示せない（本物の TLC で走らせていない。読めなければ 4 で、緑にならない向き） | 無し | 直した（docstring の守らないもの・計画の未証明に書き足す） |
| /code-review 1（CR1-4） | `evidence` の docstring の「2 つ上」はコード（3 つ上）と食い違う | 示せる（読んだ行） | 無し | 直した |
| Verifier 1 | （反証なし。自前の偽の TLC で TRUE を足した本体の 4／0 を判別した） | — | — | — |

### 2 パス目（Verifier: 反証 0 件・観察 1 件／/code-review: 指摘 2 件（低 2）。どちらも cc4ee888 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 2（CR2-1） | 受入基準 3 の試料「到達の確かめは性質の陽性対照に数えない」は CR1-1 の後、到達の確かめそのものが設定の性質の違反でないので 4 になり、変異「到達の確かめを陽性対照に数える」を終了コードでは殺せない（文言でだけ殺す） | 示せる（関門が外の写しで、到達の確かめの設定を `INVARIANT Trivial` にした試料なら変異が rc 0 になることを確かめた） | 3 の歯止めが弱い（実装は満たす） | 直した——到達の確かめの設定を引数（`reach_cfg`）にし、試料の設定を `INVARIANT Trivial` にした |
| /code-review 2（CR2-2） | 到達の確かめが初めの状態で破れる（`Invariant X is violated by the initial state`）と「届いた」と読む——0 歩の到達は何も許さないモデルでも起きる | 示せる（`NAMED_VIOLATION` がその行に当たる。直した後は試料「到達の確かめが初めの状態で破れる」が 4） | 3（届かない到達の確かめを通さない）・docstring の守る行 | 直した——到達の確かめでは初めの状態の違反の行を読まない。試料 1・変異 1。本物の TLC の行の形は未確認（未証明に足す） |
| Verifier 2（O1） | 到達の確かめの設定の時相の性質が 1 つで、TLC 2.19 の名前の無い違反で届く形の試料が無い | 示せない（実装は正しく動く。歯止めの薄さ） | 無し | 直した（試料「到達の確かめの名前の無い時相の違反」を足した） |

### 狭いパス（cc4ee888..ca61af37。Verifier: 反証 0 件・観察 1 件・等価変異 2 件）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 狭いパス（M10） | 陽性対照が初めの状態で性質を破ったとき、その性質の陽性対照に数える扱いは計画にも試料にも無い | 示せない（初めの状態で破れるのも正当な壊し方で、空振りではない） | 無し | 残す（PR に振り分けを書いた） |
| 狭いパス（M6・M11） | 初めの状態の行の正規表現の短縮・DOTALL は素通り | 示せない（等価変異） | 無し | 該当なし |

## 未解決の判断

- なし（マージ前の判断 3 件は推奨で決め、PR のコメントに書いた——判定役を Red Team にして起動をずらす・0.x の壊れる変更として minor で入れる・陽性対照の定義の書き換えを機械で止めない）

## 経験の還元

- この周の起票: 0 件（cruise の周の起票は親がする。親に渡す候補 1 件: dev-loop の `formal-sync.py` が `到達の確かめのファイル` を保存したモデルとコードのモデルの間で比べない——PR のコメントに書いた）

- 効いた行: なし
- 切り分けの層: 戻す先なし
- 焼き戻す学び: なし（直した 2 件はどちらも「行き止まり・初めの状態でも違反の印が出る」の型——到達の確かめを違反の有無で読んだ。陽性対照の側で同じ型を潰したのに到達の確かめに当て直さなかった）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1949-formal-properties`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1949`・起点 `origin/main`・base `8272600f652b92b9f8c27a68a6811cd8f264365a`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 交絡を潰した手順: 実験なし
- 1 パス目の終点: 290f72895ad11b95addf1efb1ab518ab44ba11db
- Verifier 1: 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1949-verifier-1-20261214T064340Z.md・反証 0 件
- /code-review 1: 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1949-code-review-1-20261214T064340Z.md・指摘 4 件（直す 4 件）
- 割り目（2 パス目の前）: 割らない（cruise の周）
- 2 パス目: Verifier 2 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1949-verifier-2-20261214T072854Z.md・反証 0 件／/code-review 2 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1949-code-review-2-20261214T072854Z.md・指摘 2 件
- 2 パス目の指摘対応の起点: cc4ee88831228a38e4943055622b5573cbf024f7
- 歯止め: `check-all.py`（run-serial 越し）は 2 パス目の直しの後、`test-check-formal-rerun-jobs.py` の「信号 SIGINT: 20 秒で終わらない」だけで落ち、run-serial 越しに単独で回し直すと緑——**不安定なテスト**（#1953 の周でも同じ形）。ほかは緑
- 狭いパス: 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1949-verifier-narrow-20261214T080401Z.md・反証 0 件
- PR: #1964

## 関門の記録

```dev-loop-gates
周の base: 8272600f652b92b9f8c27a68a6811cd8f264365a
関門: Verifier 1 290f72895ad11b95addf1efb1ab518ab44ba11db 反証=0
関門: /code-review 1 290f72895ad11b95addf1efb1ab518ab44ba11db 指摘=4
関門: Verifier 2 cc4ee88831228a38e4943055622b5573cbf024f7 反証=0
関門: /code-review 2 cc4ee88831228a38e4943055622b5573cbf024f7 指摘=2
関門: 狭いパス cc4ee88831228a38e4943055622b5573cbf024f7 ca61af376ef8991897e0e63da2b1638db841d2dc 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```
