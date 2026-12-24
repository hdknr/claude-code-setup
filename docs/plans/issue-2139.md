# Issue #2139: formal-trace.py が、ASCII の Java で日本語の値の違いを見逃さないようにする

- **不在の周**（cruise の子）。出所: 外側のループが起こした `/dev-loop:cruise 2145 --absent`（2026-12-24）。親 Issue #2145。
- 使った線（出所: cruise の台帳 `issue-2145` の確かめた線——利用者の確認・2026-12-24T10:42:41Z・配布を見せて確かめた）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: dev-loop を patch で上げる（3.7.0 → 3.7.1。不具合の修正）。
- 作り直しの元: #2138（Issue の本文の行。PR の本文に写す）。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/scripts/formal-trace.py` — `replay` の TLC の呼び方と、違う文字列が等しくなる Java の確かめ・docstring
- `plugins/dev-loop/skills/dev-loop/references/formal-trace.md` — `照らせなかった` の直せるものに、文字コードを 1 つ足す
- `scripts/test-formal-trace.py` — 試料・偽の TLC・変異
- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 版
- `plugins/dev-loop/skills/cruise/SKILL.md` — 版
- `plugins/dev-loop/skills/readiness/SKILL.md` — 版
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック（`skill-metrics.py` が書く）
- `docs/plans/issue-2139.md` — この計画

触らない:

- `plugins/spec-loop/`（並行の周 #2141 が触る。`check-tlc.py` の `run_model` に環境を渡す口を足さない）
- `formal-sync.py`（`rerun` も同じ Java で日本語の値を区別できないが、この Issue の範囲の外）
- 結果の種類・行の形・終了コード

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（新しい判定は TLC の `#` が全部の組を比べる。値の書き方の往復は既存の P1 がそのまま見る）
差分テスト: あり
デプロイ経路: main へのマージで Pages の再ビルドとプラグインの配布（`マージの反映: ドキュメントとプラグインの配布`）
周の大きさ: スクリプト 1 本の 1 関数。同じことを述べる箇所は 3（docstring の結果の節・守ることの表・`references/formal-trace.md` の表）。分けない理由: 振る舞いを変えたら同時に直す説明だから。

## 直し方

1. TLC を呼ぶシェルの中で `_JAVA_OPTIONS` の後ろに `-Dfile.encoding=UTF-8` を足す。HotSpot は `_JAVA_OPTIONS` をコマンド行の後に読むので、呼び方に直に書いた `-Dfile.encoding` と `JAVA_TOOL_OPTIONS` の両方に勝つ（実測は下）。
2. それが届かない Java（コンテナの中・環境を消す包み・`_JAVA_OPTIONS` を読まない JVM）のために、照らす文字列のうち ASCII の外の文字を持つものと、その文字の 1 つずつが、TLC にとって互いに違うかを `ASSUME` で確かめる。
   等しくなる組があれば、`再現できた` も `再現できない` も言わずに `照らせなかった` にする（モデルの条件も違う文字を取り違えるので、`再現できない` も当てにならない）。

## 承認済みの変更の一覧

承認済みの変更: なし（差分テストの入力は、Java が UTF-8 で読む回と、ASCII だけの回に限る。ASCII の Java での振る舞いは、この Issue が直す対象で、比べない）

## verify の受入基準

| 番号 | 不変条件 | 証明手段 |
| --- | --- | --- |
| 1 | Issue の「示した入力」（TLC 2.19・`java -Dfile.encoding=US-ASCII`）で、「モデルと記録の ASCII の外の文字が違う」が `再現できた` にならない。直す前に赤・直した後に緑 | 本物の TLC の回（`--tlc`） |
| 2 | 親の環境に `JAVA_TOOL_OPTIONS=-Dfile.encoding=US-ASCII` がある形・Java 17 で C のロケールの形でも 1 と同じ | 同上（`2.19-jto-ascii`・`2.19-jdk17-C`） |
| 3 | UTF-8 の指定が届かない Java で違う文字列が等しくなるなら、`再現できた` にも `再現できない` にもせず `照らせなかった` にする | 偽の TLC の試料と、`_JAVA_OPTIONS` を消す包みで包んだ本物の TLC |
| 4 | 文字コードを指定しない回は、TLC 2.19・v1.8.0 とも、全部の試料が期待どおり | `--tlc` の回 2 つ |
| 5 | 正しいコードのモデル（ASCII の外の文字を持つものを含む）は `再現できた` のまま（文字を区別できない Java では `照らせなかった` でもよい） | 1〜4 の回の `rc 0` の試料 |
| 6 | トレースのケースを持たない機能・モデルの無いリポジトリでは、終了コードも出力の行も変わらない | `formal-sync.py` が周の base と同じバイト・差分テスト |
| 7 | 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する | 「差分テストの記録」 |
| 8 | docstring の「対のない `` ` ``」が「`` ` ``」になり、足した記述が実際の振る舞いと合う | 読む・走らせる |
| 9 | 版の 3 種類の箇所が 3.7.1 で揃い、生成ブロック（設計 §8.2）が新しい | `check-plugin-versions.py`・`skill-metrics.py --check` |

生成物: 設計ドキュメント §8.2 の生成ブロック（基準 9）。図は触らない。

### これを破りうる経路

| 経路 | 守り方 |
| --- | --- |
| 呼び方に直に書いた `-Dfile.encoding=…` | `_JAVA_OPTIONS` が勝つ |
| `JAVA_TOOL_OPTIONS`・`JDK_JAVA_OPTIONS`・ロケール | 同上 |
| 利用者の環境に元からある `_JAVA_OPTIONS`（ヒープの上限など。文字コードも） | 消さずに後ろへ足す（後の指定が勝つ） |
| 呼び方の中で `_JAVA_OPTIONS` を消す・上書きする・コンテナで走らせる | `ASSUME` の確かめ |
| 1 件ずつ照らし直す回・字句の誤りの後の走らせ直し・記録の無い回 | どれも同じ `tlc()` を通る |
| 記録の引数・呼び出し手・段の名前・対応表の式・モデルの本体と EXTENDS の先の文字列 | 確かめる文字列に全部入れる |
| モデルの注釈だけにある日本語 | 注釈は文字列でないので入れない（照らし方に効かない） |
| `-workers` を書いた呼び方 | `for_verdict` を先に当ててから前に足す |

### この環境では証明できないもの

- HotSpot でない JVM（OpenJ9 など）が `_JAVA_OPTIONS` を読むか——手元に無い。読まなくても基準 3 の確かめに落ちるので、基準には挙げない。

## 差分テストの記録

| 項目 | 値 |
| --- | --- |
| 旧 | `28a1c990a512ebea38bf4ec095aba6e88436a706`（周の base） |
| 新 | `afb61ed411cd9c28d98f8cd27959c4e2d3543792` |
| 入力の出どころ | 偽の TLC で 333 件: `scripts/test-formal-trace.py` の `match` の試料（ASCII の Java の試料は除く）・`check` の試料・`touched`／`check`／`match --not-recorded` を中間表現のケースのある／無い／中間表現の無い／モデルの無いリポジトリに・生成 250 件（seed 20261224。モデルの値と記録の値と引数を 12 種の文字列から）。本物の TLC で 66 件ずつ（2.19・v1.8.0。試料 46 件と生成 20 件・seed 2139） |
| 正規化した項目 | 一時ディレクトリの名前と番号（旧と新で別に作るので必ず違い、判定に使わない）だけ |
| 結果 | 偽の TLC 333 件・2.19 で 66 件・v1.8.0 で 66 件とも、違い 0 件・一覧に無い違い 0 件。旧の終了コードの内訳（偽の TLC）: 0 が 65・1 が 236・2 が 11・4 が 21 |
| 回した場所 | リポジトリの外: `/private/tmp/cruise-2145/2139/diff2139.py <旧の木> <新の木> <生成の件数> <seed> [--tlc <呼び方>]`。旧の木は `/private/tmp/cruise-2145/2139/old`（`git archive` で取り出した） |

## 本物の TLC の結果（2026-12-24。TLC 2.19 は v1.7.4 の jar・v1.8.0 は `2026.12.24.010009`。Java は断りが無ければ JDK 22.0.1）

`scripts/test-formal-trace.py --tlc` を、直す前（周の base）と直した後（`afb61ed4`）で走らせた。62 件ずつ。

| 形 | 直す前 | 直した後 |
| --- | --- | --- |
| 2.19・`java -Dfile.encoding=US-ASCII`（Issue の示した入力） | 1 件違い（値の違いが `再現できた`）・終了 1 | 違い 0・終了 0 |
| 2.19・親の環境に `JAVA_TOOL_OPTIONS=-Dfile.encoding=US-ASCII` | 同じ 1 件・終了 1 | 違い 0・終了 0 |
| 2.19・Java 17.0.21・`LC_ALL=C` | 同じ 1 件・終了 1 | 違い 0・終了 0 |
| 2.19・指定なし | —（差分テストで比べた） | 違い 0・終了 0 |
| v1.8.0・指定なし | —（同上） | 違い 0・終了 0 |
| v1.8.0・`java -Dfile.encoding=US-ASCII` | — | 違い 0・終了 0 |
| 2.19・`env -u _JAVA_OPTIONS java -Dfile.encoding=US-ASCII`（UTF-8 の指定が届かない形） | — | 日本語を持つ 4 件が `照らせなかった`（値の違いの 1 件を含む）、ほかの 58 件は期待どおり |

交絡を潰した手順: 直す前の赤は同じ試料・同じ呼び方で 3 つの形とも出た。最後の行は、直した後の緑が「Java が ASCII で読まなくなった」ことによるもので、確かめ（`ASSUME`）は別に効くことを分けて示す。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2139-ascii-java-trace`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2139`・起点 `28a1c990`・切った元 `origin/main`・base `28a1c990a512ebea38bf4ec095aba6e88436a706`
- 割り目: 割らない（cruise の周）
- 1 パス目の指摘対応の起点: `afb61ed411cd9c28d98f8cd27959c4e2d3543792`（先に当てた関門に渡す成果物。後ろに計画だけのコミットが乗る）
- 報告のファイル（1 パス目）: Verifier `/private/tmp/cruise-2145/2139/gate-2139-verifier-1-20261224T114009Z.md`・`/code-review` `/private/tmp/cruise-2145/2139/gate-2139-code-review-1-20261224T114009Z.md`

## 手順 8 の記録

- この周の起票: 0 件（起票は親が決める）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| `formal-sync.py rerun` も ASCII の Java で日本語の値を区別できない | 広げない | Issue が名指すのは `formal-trace.py` の `replay` |
| モデルが式で組み立てる文字列（`\o`）は、確かめる文字列に入らない | 文字の 1 つずつを入れて補う | 組み立てた結果は静的に数えられない |
