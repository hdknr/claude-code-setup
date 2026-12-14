# Issue #1953: spec-loop: autopilot の作る settings に screen-spec の build-mock.py が入らない

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**spec-loop を patch で上げる**（点検の一覧の漏れを直す不具合の修正。線・引数・出力の形は変えない）。
  marketplace・plugin.json・spec-loop の全 `SKILL.md`（8 本）の 2 行。始めは 0.170.0 → 0.170.1。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から patch で上げ直す。

## 設計

- `autopilot-check.py` に screen-spec のスクリプトの一覧 `SCREEN_SPEC_SCRIPTS`（`check-screens.py`・`build-mock.py`）を置き、`operations()` は画面の表のある正本で screen-spec を見つけたら、その全部を `python3 <screen-spec の根>/scripts/<名前>` の形で足す。
  `ops`・`check`・`settings` は同じ `operations()` から作るので、3 つとも揃って入る。
- `build-mock.py` の呼び方は spec-review の `SKILL.md` の手順 6（`python3 <check-screens.py と同じディレクトリ>/build-mock.py docs --spec-loop …`）——`check-screens.py` と同じディレクトリなので、同じ根の `scripts/` の下で前方一致の規則に当たる。
- 網羅のテスト（`scripts/test-autopilot-check.py`）は、照らす本文（spec-review・feasibility・autopilot の `SKILL.md` と判定役の定義）と、それらが指す `references/` の打たせる行の中で、**ほかのプラグインのスクリプトの名前**も数える。
  screen-spec のスクリプトは `SCREEN_SPEC_SCRIPTS` に、周の外のもの（autopilot の `SKILL.md` が名指す dev-loop の `launch-with-long-token.sh`——外側のループの起動口が使う）は理由つきで外す。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-check.py` — `SCREEN_SPEC_SCRIPTS`・`operations()`・screen-spec の項目の文言・docstring（点検する操作・守る）
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 権限の点検の screen-spec の項目の文と版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-autopilot-check.py` — screen-spec の試料の期待・settings の allow・網羅のテストをほかのプラグインに広げる・変異
- `CLAUDE.md` — `autopilot-check.py` と `test-autopilot-check.py` の説明に、ほかのプラグインのスクリプトも数えることを 1 句
- `docs/plans/issue-1953.md` — この計画

触らない:

- `plugins/spec-loop/scripts/autopilot-start.py`・`autopilot-loop.py`——`settings` の出力をそのまま使うので変わらない
- `plugins/spec-loop/skills/spec-review/SKILL.md`——`build-mock.py` の呼び方は変えない
- `plugins/screen-spec/`——呼ばれる側は変えない
- req-loop が打つ `build-mock.py`——autopilot は req-loop を回さない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「点検する screen-spec のスクリプト」を述べる箇所は 5 つ（`autopilot-check.py` の docstring の「点検する操作」と「守る」の行・screen-spec の項目の文言・autopilot の `SKILL.md` の権限の点検・テストの期待）。
分けない理由: 一覧の値は `SCREEN_SPEC_SCRIPTS` の 1 箇所に置き、ほかはそれを名指す文。Issue の 2 つの候補（一覧に足す・網羅のテストを広げる）は同じ不変条件の実装と歯止めで、分けると歯止めの無い修正か、赤のままの歯止めになる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）とドキュメント（GitHub Pages。CLAUDE.md はサイトに載らないが、main へのマージで配布に乗る）。

## 受入基準

経路（入口）——(a) 起動口（`autopilot-start.py`）が `settings <版>` で作る settings を外側のループの `claude -p` に渡す、(b) 起動時の確認で入口が `check <版>` を回す、(c) `ops <版>` で一覧を出す、
(d) spec-review の回の終わり（手順 6・手順 7 の前）に `build-mock.py` を打つ、(e) spec-review の手順 1・6 と `screen-gate.py` が `check-screens.py` を打つ、(f) 網羅のテストが本文と references を照らす。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 画面の表のある正本で screen-spec を見つけたら、`settings` の allow に `Bash(python3 <screen-spec の根>/scripts/build-mock.py:*)` があり、spec-review の打つ形（`python3 <根>/scripts/build-mock.py docs --spec-loop …`）がその規則に当たる（Issue の候補 1） | (a)(d) | テストの試料・本体の `rule_matches` で当てる |
| 2 | 同じ正本で `ops` と `check` にも `build-mock.py` が入り、`check` はその許可を点検する（allow しなければ要対処——陽性対照） | (b)(c) | テストの試料 |
| 3 | `check-screens.py` は今までどおり入る（後退しない） | (a)(b)(c)(e) | テストの試料 |
| 4 | 画面の表が無い正本・screen-spec が見つからない正本では、screen-spec のスクリプトを 1 つも足さない（今まで通り） | (a)(b)(c) | テストの試料 |
| 5 | 網羅のテストが、照らす本文と references が名指す・打たせる**ほかのプラグインの**スクリプトも数え、点検の一覧にも理由つきの外す名前にも無ければ赤になる。`build-mock.py` を一覧から外すと赤になる（Issue の候補 2。陽性対照） | (f) | テスト・変異 |
| 6 | 本体の「守る」の行と変異が 1 対 1 で、`build-mock.py` を落とす変異が殺せる | (f) | テスト |
| 7 | 文面（docstring・autopilot の `SKILL.md`・CLAUDE.md・screen-spec の項目の文言）が実装と同じことを言う | — | 読み比べ |
| 8 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）: **本物の `claude -p` が、作った settings の下で spec-review の `build-mock.py` を拒まずに通すか**——`claude` を起こさない（課金）。許可の照合は本体の写しの `rule_matches`（近似。dev-loop の `check-unattended-env.py` の「守らない」）までで確かめる。自動モードの分類器は settings に現れない（`check` が毎回「止まりうる操作」に出す）。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図・書き出しは触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——一覧に名前が入るかの有無）

差分テスト: なし（受入基準に「振る舞いを変えない」が無い——一覧に足すことが目的。3・4 の後退しないことは既存の試料で見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 照らす本文を req-loop・mock-review にも広げるか | 採らなかった | autopilot は spec-review と feasibility しか回さない（autopilot の `SKILL.md`）。req-loop の `build-mock.py` は周の中で打たれない |
| `screen-gate.py` の `screen-spec の検査:` の行は `shlex.join` で空白を含むパスを引用する——引用したパスは前方一致の規則に当たらない | 採らなかった（この周の範囲の外） | `check-screens.py` に前から同じ形であり、この周が持ち込んだものではない。Issue の受入基準の外 |
| 許可の照合は近似（前方一致の写し） | 前から | dev-loop の `check-unattended-env.py` の「守らない」を正とする |

## 関門の採否

### 1 パス目（Verifier: 反証 0 件／/code-review: 指摘 4 件（nit 3・前から 1）。どちらも 94fab677 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 1 | テストが「画面の表が無い正本で `SPEC_LOOP_SCREEN_SPEC` を置いたまま」の `ops`・`settings` を観測していない（`screen_spec_state` が `placed` を見ずに根を返す壊れ方を見落とす） | 示せない（今の本体は `placed` が偽なら根を返さない。試料の穴で、実装の誤りではない） | 無し（4 は今の実装が満たす。前からの試料の穴） | 残課題 |
| /code-review 2 | 見つけた screen-spec に `build-mock.py` が在るかを確かめずに点検・allow に足す（`is_screen_spec` は `check-screens.py` しか見ない） | 示せない（本物の screen-spec には在る。在らない screen-spec は手で作った偽物だけ） | 無し | 残課題 |
| /code-review 3 | テストの `others` は同じ名前の最初の 1 つだけを残し、ほかのプラグインどうしの同名を見ていない | 示せない（いま同名は 0 件） | 無し | 残課題 |
| /code-review 4 | autopilot の `SKILL.md` は呼び出しを symlink を解いた絶対パスに置き換えて打たせるが、screen-spec の根は解かないまま規則にする——symlink の根では前方一致に当たらない | 示せない（本物のキャッシュの根は symlink でない。前から `check-screens.py` にある形） | 無し（この周が持ち込んだものではない） | 残課題 |
| Verifier 1 | （反証なし。テスト全体は 20 分かかるので走らせず、本体の関数を直に当てた） | — | — | — |

1 パス目の指摘対応で直した行は 0 件——成果物の差分は 0 行。

## 未解決の判断

- なし

## 経験の還元

- この周の起票: 0 件（起票の候補なし。cruise の周の起票は親がする）

- 効いた行: なし
- 切り分けの層: 戻す先なし（Issue 1 件で閉じた欠落で、切り方の問題ではない）
- 焼き戻す学び: なし（網羅のテストをほかのプラグインに広げたこと自体が #1944 の型への歯止め）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1953-autopilot-build-mock`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1953`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `772d222ea57df1f1ec52d217172dc4788738cdbf`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 交絡を潰した手順: 実験なし
- 1 パス目の指摘対応の起点（先に当てた Verifier 1 に渡した時点の HEAD）: 94fab677a00e0c6d45491d3c40e54e749b55e82d
- Verifier 1: 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1953-verifier-1-20261214T045502Z.md・反証 0 件
- /code-review 1: 報告 /private/tmp/claude-503/s/315615340157/scratchpad/gate-1953-code-review-1-20261214T045523Z.md・指摘 4 件（直す 0 件）
- 2 パス目: 該当なし（1 パス目の指摘対応の差分 0 行——`git diff 94fab677 -- ':(top)' ':(top,exclude)docs/plans/issue-1953.md'` が空・`git status --porcelain` に計画ファイル以外が出ない）
- 狭いパス: 該当なし
- 割り目（2 パス目の前）: 2 パス目が無いので置かない
- 歯止め: `check-all.py`（run-serial 越し）は `test-autopilot-check.py` を含めて緑。落ちたのは 2 本——`check-plan-counts.py`（件数の行が無かった。計画に足して緑）と
  `test-check-formal-rerun-jobs.py`（「信号 SIGINT: 20 秒で終わらない」。この周は触らないファイルで、run-serial 越しに単独で回し直すと緑——**不安定なテスト**として PR コメントに残す）
- 順番待ち: 最初の `test-autopilot-check.py` の 1 回（赤 1 件を見つけた回）は run-serial を通さずに走らせた。直した後の `check-all.py` は run-serial 越し

## 関門の記録

```dev-loop-gates
周の base: 772d222ea57df1f1ec52d217172dc4788738cdbf
関門: Verifier 1 94fab677 反証=0
関門: /code-review 1 94fab677 指摘=4
関門: 2 パス目 該当なし 94fab677
関門: 狭いパス 該当なし
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
マージの反映: ドキュメントとプラグインの配布
```
