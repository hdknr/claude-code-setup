# Issue #1881（2 回目の周）: 陽性対照・到達の確かめを並列に走らせる（案 2）

- 1 回目の周は PR #1882（案 1。`Refs #1881`。マージ済み）。その計画は `docs/plans/issue-1881-1882.md` へ `git mv` で改名した（中身は 1 文字も変えない。#584・#491 の 2 回目の周と同じ形）。
  `find-cycle.py 1881` は 1 回目のブランチ・計画・コミットに当たったが、worktree は無く PR #1882 は MERGED——再開ではない。
  `prepare-worktree.sh` は 1 回目のブランチ名に当たって 3 で止まるので、`git worktree add --no-track <絶対パス> -b issue/1881-parallel-controls origin/main` で切った。
- 範囲: **案 2 だけ**。範囲を訊いた `AskUserQuestion`（2026-12-07）に回答が無かったので推奨で進めた。案 3（内部の Q&A 表の行の指紋）は完了条件が無く、spec-review の手順と記録の表を変えるので別にする。
  **Issue を閉じるか（`Fixes`）は、手順 8 で案 3 の起票を訊いてから決める**——起票しないなら `Refs` のまま。
- 直す線: **既定**（`AskUserQuestion` に回答が無かったので既定。2026-12-07）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/check-formal-rerun.py` — `--jobs N`（既定 1）で陽性対照を N 本ずつ並列に走らせる。報告の並びと判定は直列と同じ
- `plugins/spec-loop/scripts/check-tlc.py` — プロセスグループの記録（`GROUP_FILE`）に複数の行を書けるようにし、回収はどれか 1 つでも居れば消さない
- `plugins/spec-loop/agents/formal-checker.md` — 走らせ直しに `--jobs` を付ける
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 同上（手順 6 の走らせ直し）
- `plugins/spec-loop/references/spec-exit.md` — 条件 4 の走らせ直しの呼び方
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-check-formal-rerun-jobs.py` — 新規の回帰テスト（変異テストを含む）
- `scripts/test-check-formal-rerun.py` — 本体の文字列を変えた変異の合わせ（振る舞いの期待は変えない）
- `scripts/check-all.py` — 上の新規テストの登録
- `.github/workflows/plugins.yml` — 同じ（CI のステップ）
- `CLAUDE.md` — 新しいテストの行と `check-formal-rerun.py` の行
- `docs/plans/issue-1881.md` — この計画
- `docs/plans/issue-1881-1882.md` — 1 回目の計画の改名（中身は変えない）

触らない:

- 本体（`モデルのファイル`）の走らせ方——直列のまま（本体は `-workers auto` で既に複数ワーカー）
- `tlc-cache.py`・`formal-statechart.py`——変えない（`run` はスレッドから呼んでも記録は `mkdtemp` と `rename` で別々）
- dev-loop の `formal-sync.py`——`rerun` を既定（`jobs=1`）で呼ぶので変わらない
- CI の雛形（`references/tree.md`）——`--jobs` を付けない（変わらない）
- 案 3

依存の追加・更新: なし（標準ライブラリの `concurrent.futures`・`threading` だけ）
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: `--jobs` の決まり（既定 1・陽性対照だけ・並びは直列と同じ）を述べる箇所は 4 つ（docstring・formal-checker.md・spec-review の SKILL.md・spec-exit.md）と CLAUDE.md の 1 行。
分けない理由: 呼び方を書く箇所が 3 つあり、どれも同じ呼び方の行を持つので、片方だけ直すと呼び方が食い違う。docstring を正とし、ほかは指す形にする。

## デプロイ経路

ドキュメント（GitHub Pages）とプラグインの配布（マーケットプレイスの版）。マージで両方に乗る。

## 受入基準

不変条件 × 経路。経路（入口）は `rerun` を呼ぶもの全部——(a) CLI（`--report` なし）、(b) CLI の `--report`（背景）、(c) `--cache` との組、(d) dev-loop の `formal-sync.py`（`rerun` を読み込む）、(e) CI の雛形、(f) 判定役が `rerun` を通さず TLC を直に走らせる回（対象外——変わらない）。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | `--jobs N`（N≥2）の判定・終了コード・行の並びが `--jobs 1` と同じ（Issue の受入基準 4） | (a)(b)(c) | 結果を名前の順に並べてから書く。試料（本体の通る・反例・通らない、陽性対照の空振り・反例、時間切れ）ごとに 2 つの出力を秒を除いて突き合わせる。完了の順が逆になる試料（最初の陽性対照がいちばん遅い）を含める |
| 2 | 陽性対照が実際に並列に走る（同時に高々 N 本） | (a)(b)(c) | 偽の TLC が起動と終わりの時刻を記録し、区間が重なること・同時に N を超えないこと。**陽性対照**: `--jobs 1` では重ならない |
| 3 | 本体は直列のまま | (a)(b)(c) | 本体の区間が重ならない |
| 4 | 既定（`--jobs` なし）と `rerun` の既定（`formal-sync.py`）は前と同じ直列 | (a)(d)(e) | 既定で区間が重ならない。`rerun` の引数の既定が 1 |
| 5 | SIGTERM・SIGINT・SIGHUP で、並列に走っている TLC のプロセスグループを全部止め、一時ディレクトリを消し、128+信号で終わる（`--report` なら印もその値） | (a)(b) | 2 本を眠らせた状態で信号を送り、両方の pid が居なくなること・一時ディレクトリが無いこと・終了コード |
| 6 | SIGKILL の後、回収はどれか 1 つの TLC でも走っていれば一時ディレクトリを消さず、全部居なくなれば消す | (a) | 記録に複数の行。走っている 2 本の片方だけを止めた状態で回収しても消さない、両方止めれば消す |
| 7 | 記録の読み方（`running_group`）は 1 行の古い形も前と同じに読み、読めない行が 1 つでもあれば消さない | check-tlc を使う全部（`check-alloy.py` を含む） | `test-check-formal-rerun-jobs.py` の「読み方」に試料（計画では `test-check-tlc.py` と書いたが、記録を書く側と同じファイルに置いた。`test-check-tlc.py`・`test-check-alloy.py` は変えずに通る） |
| 8 | 1 本の例外（作業ディレクトリへ写せない等）で、ほかの走っている TLC を止めてから上げ、一時ディレクトリを残さない | (a)(b) | 2 本目で例外を上げる試料 |
| 9 | `--jobs` は 1 以上の整数で、ほかは 2 | (a)(b) | 0・-1・`x` |
| 10 | 1 回ごとの `--timeout` はそのまま効く | (a) | 並列の時間切れの試料の行が直列と同じ |
| 11 | ドキュメント（formal-checker.md・spec-review・spec-exit.md）が `--jobs` を指し、決まりは docstring を正とする | — | 読む |

生成物: なし（このリポジトリの生成物——図の書き出し・`SKILL.md` の測定値——に当たる変更は無い。`skill-metrics.py --check` は CI が見る）。
プロパティテスト: なし（入力の空間は試料の組で尽きる——陽性対照の形と数・N。順の不変は完了の順を逆にする試料で見る）。
差分テスト: あり——不変条件 1・4 は「振る舞いを変えない」なので、周の base の `check-formal-rerun.py`（`--jobs` を持たない）を正解にし、
新の既定（`--jobs` なし）と `--jobs 4` に同じ試料を与えて、正規化した出力と終了コードを突き合わせる。

| 項目 | 記録 |
| --- | --- |
| 旧 | 周の base `0f000fba9e9ddf7101040e3efd721a6cca07fbad`（`git archive` でリポジトリの外に取り出す） |
| 新 | 作業ツリー（コミット `db65d61b` の上の未コミットの変更。コミットの後に回し直さない——本体はこの後のコミットで変えない） |
| 入力の出どころ | 生成——`test-check-formal-rerun-jobs.py` の `EQUIV` の 8 件と、陽性対照 6 本の試料 1 件の 9 件（旧・新の既定・新の `--jobs 4` の 3 通り） |
| 正規化した項目 | 行の `・<秒> 秒）` の秒（測った経過時間。回ごとに変わり、判定に使わない）と、一時ディレクトリのパス（回ごとに別の乱字） |
| 結果 | 比べた組 18（旧と新の既定 9・旧と新の `--jobs 4` 9）で違い 0。**陽性対照**: 新側の並列の結果を逆順に並べる変更を 1 か所入れると、`--jobs 4` の 9 組が全部「違う」になった（既定の 9 組は同じ——既定は直列の道を通るので正しい）。走らせたものは `scratchpad/diff1881/harness/diff.py`（リポジトリの外） |
| 回した場所 | リポジトリの外（scratchpad） |

追加の受入基準 12: 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す）。

### 承認済みの変更の一覧

承認済みの変更: なし

未証明:

- 本物の TLC（2.19）を並列に走らせたときの時間の短縮——**手元で測った**（2026-12-07。28 コア・Java 22。本体 1 本と陽性対照 12 本——9 万状態前後の小さいモデル——を `--jobs 1` と `--jobs 4` で 2 回ずつ）:
  `--jobs 1` は 13.2 秒・12.6 秒、`--jobs 4` は 4.9 秒・4.9 秒（約 2.6 倍）。判定（反例が出た・空振りでない）・終了コード・行の並びは同じで、違ったのは反例で止まったときの状態数と本体の行の時刻だけ——
  **`--jobs 1` どうしの 2 回でも同じ 13 行が違った**ので、並列のせいではなく TLC の `-workers auto` の回ごとの揺れ。**実案件の 75 本では測れない**（実案件のモデルはこのリポジトリに無い）——未証明のまま。
- 本物の TLC を並列に走らせて `states/<秒>` がぶつからないこと——上の 4 回で正本に `states` は残らず、どの回も判定が出た。1 回ごとに別の一時ディレクトリなので起きない作りだが、本物の TLC で見たのは手元の 4 回だけ。

## 未解決の判断

- 案 3 を起票するか（手順 8 で訊く）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1881-parallel-controls`、worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1881-parallel`、
  起点 `0f000fba`、base は `origin/main` の merge-base `0f000fba9e9ddf7101040e3efd721a6cca07fbad`。
- 関門: まだ。
- 交絡を潰した手順: 実験なし（まだ）。

```dev-loop-gates
周の base: 0f000fba9e9ddf7101040e3efd721a6cca07fbad
```

## 既知の限界・決着済みの論点

- 陽性対照を並列に走らせると、どれも `-workers auto` なので JVM のスレッドがコアの数より多くなる。小さい検査なので許す（陽性対照はすぐ反例で止まる）。決着: 採った（呼び方を変えない——変えると指紋が変わり、1 回目の周の記録に当たらなくなる）。
- 本体を並列にしない。決着: 採らなかった（本体は既に `-workers auto` で全部のコアを使う。Issue も陽性対照だけを挙げている）。

## 手順 8

- この周の起票: 0 件（起票なし——案 3 の起票は手順 8 で訊いて、決まったらこの行を書き直す）
