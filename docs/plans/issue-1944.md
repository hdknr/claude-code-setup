# Issue #1944: spec-loop autopilot を長期トークンで回す起動口と手順（と、点検を通っても途中で権限に拒まれて止まる不具合）

- 利用者が居る周（2026-12-13 起動）。直す線: **既定**（出所: `.claude/dev-loop.md` に行が無い。利用者は Issue と同時に「準備の手順や途中で指示待ちで止まるなど、使い勝手が悪いので改善したい」と指示）。
- 調査は Issue のコメントに投稿済み: https://github.com/hdknr/claude-code-setup/issues/1944#issuecomment-7665175637
  （非公開の実案件で回した記録。名前と中身は一般化して書いた）
- 版の上げ方: **spec-loop を minor で上げる**（0.168.1 → 0.169.0。能力の追加。`marketplace.json`・`plugin.json`・spec-loop の `SKILL.md` 8 本の 2 行）。

## 調べて分かったこと（実案件の記録から）

1. **`autopilot-check.py` の点検の一覧 `SPEC_REVIEW_SCRIPTS` に、spec-review が今は呼ぶスクリプトが 8 本無い**——`judge-runs.py`・`formal-baseline.py`・`formal-statechart.py`・
   `check-design-csv.py`・`scaffold-estimate.py`・`tlc-cache.py`・`tlc-trace.py`（spec-review の `SKILL.md` が名指す）と `decision-table.py`（Formal Checker の定義が名指す）。
   `check --flag-settings` が 0 で通っても周の途中で拒まれ、入口が `stopped` にして止まった（実案件の 2 回目の起動）。spec-review が新しいスクリプトを使うようになっても、一覧と照らす検査が無い。
   feasibility の `SKILL.md` が名指す `profile-gate.py` も `FEASIBILITY_SCRIPTS` に無い。
2. 止まった後に利用者が手で 3 つ打った——settings に版を含む絶対パスで 3 行足す・対話で `--lines`・`autopilot-ledger.py set … status=running`。
3. settings の allow を spec-loop のスクリプトごとに版を含む絶対パスで約 45 行手書きし、起動のコマンドに spec-loop と dev-loop の両方の版を含むパスが入った。

## 方針

- **点検の一覧を直し、漏れを構造で塞ぐ**——spec-review・autopilot・feasibility の `SKILL.md` と `agents/*.md` が名指す `scripts/*.py` が、点検の一覧（か、拒むべき操作・理由つきの除外）に入っていることをテストで見る。
- **settings を手で書かせない**——`autopilot-check.py settings <版>` が、線から決まる周で使う操作と拒むべき操作から settings（JSON）を作る。作った settings を `check --flag-settings` に当てると要対処 0。
- **版を含まない起動口**——`scripts/autopilot-start.py`（spec-loop）。`--install-launcher` で `~/.local/bin/spec-loop-autopilot` を置き、置いた起動口は呼ぶたびに入っている spec-loop のいちばん新しい版の `autopilot-start.py` を探して呼ぶ。
  起動のたびに settings を作り直して点検し、dev-loop の長期トークンの起動口を探して `--check` を当て、`autopilot-loop.py` を `--claude "bash <起動口> [--account <名前>]" -- --settings <作った settings>` で起こす。
  dev-loop の起動口が無ければ止まって理由を言う（`--no-long-token` で素の `claude`）。`stopped` の台帳は理由を見せて止まり、`--resume` を付けたときだけ点検が通ってから `running` に戻す。
  `--store-token`・`--status`・`--check`（と `--account`）は dev-loop の起動口に渡す。
- 手順を入口のスキル・README・公開ページに書く（トークンの登録 → 線の確認（対話）→ 起動口）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-check.py` — 点検の一覧に 9 本を足す・`settings` の下位コマンド・docstring
- `plugins/spec-loop/scripts/autopilot-start.py` — 新しい起動口（と `--install-launcher` が置く起動口の本文）
- `plugins/spec-loop/scripts/autopilot-loop.py` — docstring の長期トークンの段落を起動口に向ける（コードは変えない）
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 長期トークンで回す手順・止まったあとの `--resume`・「守らないもの」のプラグイン更新の項・版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md`（spec-review・formal-baseline・mock-review・req-loop・scaffold・feasibility・proposal）— 版の 2 行だけ
- `plugins/spec-loop/README.md` — 部品の表と autopilot の節
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/spec-loop-autopilot.md` — 起動口の手順
- `scripts/test-autopilot-check.py` — 一覧の漏れの検査・`settings` の試料と変異
- `scripts/test-autopilot-start.py` — 新しいテスト
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — 新しいスクリプトとテストの説明
- `docs/plans/issue-1944.md` — この計画

触らない:

- dev-loop の `launch-with-long-token.sh`——spec-loop の起動口から探して呼ぶだけ（写さない）
- `autopilot-loop.py` のコード・`autopilot-ledger.py`
- spec-loop の SessionStart のフック（dev-loop の #1718 の形）——置くのは `--install-launcher` を打ったときだけ。フックは足さない
- 判定役が中で走らせる任意の `Bash`（`python3 -c` など）の許可——settings には spec-loop のスクリプトと TLC の呼び方だけを足す

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
生成物: なし（図・`skill-metrics.py` の生成ブロックが見る dev-loop の `SKILL.md` は触らない。check-all で回る）
プロパティテスト: なし（入力は線の 4 項目の値の組（2×3×2×2 = 24 通り——テストで全部当てる）と台帳の状態で、空間は狭く全部列挙できる）
差分テスト: なし（振る舞いを変えないことを受入基準にしない。`check`・`ops` の既存の出力は一覧が増える分だけ変わる）

周の大きさ: 起動の手順を述べる箇所は 5 つ——autopilot の `SKILL.md`・README・公開ページ・`autopilot-loop.py` の docstring・`CLAUDE.md`。
分けない理由: 起動口・settings の生成・点検の一覧は 1 つの受入基準（spec-loop の手順だけで回せ、更新しても書き直さず、点検の要対処が 0）を 3 つに分けたもので、分けると片方だけでは受入基準を満たさない。
手順の本体は `SKILL.md` に置き、README と公開ページは要点と指し先、docstring は起動口を指すだけにする。

## 受入基準

入口（autopilot の外側のループを起こす・許可を決める経路）:

- 起こす: 起動口 `spec-loop-autopilot`（`autopilot-start.py`）・素の `autopilot-loop.py`（従来どおり）・`claude -p "/spec-loop:autopilot <版>"` を手で
- 許可を決める: 起動口が作る settings（flag の層）・利用者の層・正本の `.claude/settings.json`・`settings.local.json`・managed・`--permission-mode`
- 点検する: 対話の `/spec-loop:autopilot <版> [--lines]`（`autopilot-check.py check`）・起動口（`check --flag-settings`）

| # | 不変条件 | 破りうる経路 | 守り方 | 証明手段 |
| --- | --- | --- | --- | --- |
| 1 | spec-review・feasibility・autopilot の `SKILL.md` と判定役の定義が名指す spec-loop のスクリプトは、どれも点検の一覧に入る（scaffold は拒むべき操作） | spec-review にスクリプトを足して一覧を直し忘れる | テストが `SKILL.md`・`agents/*.md` の `scripts/<名前>.py` を集めて一覧と照らす（除外は理由つきの表だけ） | テスト（一覧から 1 本外す変異で赤・名指しを足す試料で赤） |
| 2 | `settings <版>` が作る settings を `check --flag-settings` に当てると、許可と拒む操作の項目に要対処が無い（線の 24 通りの組のどれでも） | 一覧に足した操作を settings に入れ忘れる・拒む操作を allow の広い規則で通す | settings は `operations`・`refused_operations` から作る（写さない） | テスト（24 通り。deny を 1 本落とす・allow を 1 本落とす変異で赤） |
| 3 | 作った settings は拒むべき操作（`git tag`・`git push --tags`・`gh issue create`・scaffold）を deny に持つ | allow に広い規則（`Bash(git:*)`）を足す | deny を作る・テストで `拒む:` の行が全部「良い」 | テスト |
| 4 | 起動口は、プラグインを更新しても打つコマンドと settings を書き直さずに済む——置いた起動口は版を含まず、settings は起動のたびに今の版のパスで作り直す | 置いた起動口に版のパスを書き込む・settings を前の版のまま使う | 起動口の本文は `sort -V` で最新の版を探す（dev-loop-cruise と同じ形）。settings は毎回書く | テスト（版のディレクトリを 2 つ置いて新しいほうが呼ばれる・置いた起動口に版の文字列が無い） |
| 5 | 起動口は、spec-loop の手順だけで別アカウントの長期トークンを登録し `autopilot-loop.py` を回せる | dev-loop の起動口のパスを手で探させる | `--store-token`・`--status`・`--check` と `--account` を dev-loop の起動口に渡し、起動では `--claude` に組み立てて渡す | テスト（偽の dev-loop の起動口が受けた引数・偽の `claude` まで届くこと） |
| 6 | dev-loop の長期トークンの起動口が無ければ、起動口は `claude` を起こさずに理由を言って止まる（`--no-long-token` なら素の `claude`） | 無いまま素の `claude` に落ちて 8 時間で止まる | 探して無ければ非 0 | テスト |
| 7 | 起動口は点検に要対処・判定できないがあれば、外側のループを起こさない | 点検の結果を見ずに起こす | `check` の終了コードで分ける | テスト（拒む操作を allow する層を正本に置く → 起こさない） |
| 8 | 起動口は `stopped` の台帳を自分で `running` に戻さない——`--resume` を付けたとき、点検が通ってからだけ戻す | 黙って戻す・点検の前に戻す | 順序 | テスト（`--resume` なしで台帳が変わらない・点検で止まると戻さない） |
| 9 | 台帳が無い・線がそろっていないなら、起動口は起こさずに対話の `/spec-loop:autopilot <版>` を案内する | 線の無いまま起こす | `autopilot-check.py lines` の終了コード | テスト |
| 10 | 起動口・settings の生成はトークンを読まない・出力に出さない | 環境のトークンを出力・settings・ループの引数に混ぜる。dev-loop の起動口の出力をそのまま混ぜる | 起動口は値に触れない。`--check` の出力の素通しを止めるのは dev-loop の起動口の守り（起動口では止めない） | テスト（環境に置いた目印の値が出力・settings・ループの引数に無い。起動口が値を出せば観測に現れる陽性対照）・コードを読む |
| 11 | `--install-launcher` は、置いた起動口でないファイル・シンボリックリンクを上書きしない | 同じ名前の別のコマンドを消す | dev-loop の `install_launcher` と同じ守り（印の行） | テスト |
| 12 | 掛け算: 1〜11 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（該当すれば）で渡す | — | 委譲文に受入基準をまるごと貼る | 関門の記録 |

未証明（この環境では証明できない）:

- 本物の Claude Code が、作った settings の規則で実際に許可・拒否すること（点検は規則を近似で照合するだけ）——実案件の次の起動で確かめる（人間レビュー）。
- 本物のキーチェーンと別アカウントのトークンで起動すること——テストは偽の起動口で見る。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1944-autopilot-launcher`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1944`・起点 `1c4943c6`・base（`origin/main` の merge-base）`1c4943c6e03aa9b231920aeb54745cc6f4724653`
- 実装: `61f9380d` で完了（check-all.py は 135 本中 check-plan-counts.py だけが落ち、件数の行を足して単独で通した）
- 関門: 1 パス目 Verifier（sonnet）反証 1・ずれ 3・参考 1 ／ `/code-review`（high）5 件——採否は下の「1 パス目の指摘と採否」（10 件とも直す）。指摘対応の起点 `bfed3d35`、終点はこの後のコミット
- 1 パス目の指摘対応: 起点 `bfed3d35`・終点 `335e9265`（テスト 2 本は全合格。check-all は check-plan-scope.py だけ落ち、行を分けて単独で通した）
- 2 パス目: Verifier（sonnet）反証 0・参考 3 ／ `/code-review`（high）12 件（重要 5・nit 7。報告のファイルは返事の後に 2 件足した版を採る）。報告のファイル: Verifier `/private/tmp/claude-503/s/179637969385/scratchpad/gate-1944-verifier-2-20261213T062226Z.md`・`/code-review` `/private/tmp/claude-503/s/179637969385/scratchpad/gate-1944-code-review-2-20261213T062226Z.md`。採否は下の「2 パス目の指摘と採否」（直す 3・残課題 12）
- 2 パス目の指摘対応: 起点 `27fbccf9`（指摘対応に入る前の HEAD）・終点 `5765cd5c`（テスト全合格・新しいテストを直す前の本体に当てると「読めないファイル」が赤の陽性対照・check-all.py 緑）
- 狭いパス: `git diff 27fbccf9 5765cd5c` に Verifier（sonnet）を 1 回。反証 1（下の N1。直さず人間に渡す）。R6・R10 は一致。報告のファイル `/private/tmp/claude-503/s/179637969385/scratchpad/gate-1944-narrow-1-20261213T071604Z.md`
- 割り目（2 パス目の前）: AskUserQuestion で訊き、「ここで割る」を選んだ——worktree の中で /clear して `/dev-loop:dev-loop 1944` で再開する
- PR: #1952。PR 側の CI 全部通過（成功 23・飛ばし 1・MERGEABLE）。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い）
- 手順 8 の起票とマージ: 2026-12-13 に AskUserQuestion で訊いたが答えが無かった（300 秒）——起票は承認が無いので 0 件、マージは承認待ちで止める
- 交絡を潰した手順: 実験なし（テストの試料のほかに実機の実験はしていない）
- 割り目（手順 4 の後）: AskUserQuestion で訊き、「このまま続ける」を選んだ

関門の記録:

```dev-loop-gates
周の base: 1c4943c6e03aa9b231920aeb54745cc6f4724653
関門: Verifier 1 bfed3d35 反証=1
関門: /code-review 1 bfed3d35 指摘=5
関門: Verifier 2 27fbccf9 反証=0
関門: /code-review 2 27fbccf9 指摘=12
関門: 狭いパス 27fbccf9 5765cd5c 反証=1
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
受入基準: 11 満たす
受入基準: 12 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 版に依らない allow の規則（`Bash(python3 …/spec-loop/*/scripts/*:*)`）にするか、起動のたびに作り直すか | 作り直す | 規則の途中の `*` が本物でどう照合されるかを測っていない。点検（`rule_matches`）も途中の `*` を照合しない。作り直せば点検と本物の両方で当たる形のまま更新に追いつく |
| 利用者が足したい許可（照合先の `git -C` など）を作る settings に入れる口 | 入れない | 正本の `.claude/settings.local.json` に足せば層が重なって効く（点検もその層を読む）。作る settings は毎回上書きする |
| #1945（正本のフォルダを `docs/_spec-loop/` の下に置く）との取り合わせ（利用者のコメント 2026-12-13） | 起動口と settings に正本のフォルダ（`spec-review/`・`scaffold/`・`hooks/`・`reviews/`・`mock-review/` など）の置き場所を書かない | 作る settings は spec-loop のスクリプトのパス・操作・読むだけの操作だけで、起動口が書くのは台帳の隣の `.claude/plans/spec-autopilot-v<版>-settings.json` だけ（正本のフォルダではない）。書かずに済んだので #1945 の直す範囲に足すものは無い。2 つのテストが、作った settings（と外側のループの引数）に正本のフォルダのパスが無いことを見る。既にある autopilot の `SKILL.md` の `spec-review/v<版>.csv` を名指す行は #1945 で直す（この周では触らない） |

## 1 パス目の指摘と採否

報告のファイル: Verifier `/private/tmp/claude-503/s/112342447692/scratchpad/gate-1944-verifier-1-20261213T050937Z.md`（反証 1・ずれ 3・参考 1）・
`/code-review` `/private/tmp/claude-503/s/112342447692/scratchpad/gate-1944-code-review-1-20261213T050937Z.md`（5 件）。1 パス目の指摘対応の起点: `bfed3d35`。

| # | 関門 | 指摘 | 示せるか | 受入基準 | 採否 | 理由・直し方 |
| --- | --- | --- | --- | --- | --- | --- |
| V1 | Verifier | 同じ名前のディレクトリがあると `--install-launcher` がトレースバックで 1（docstring は 2） | 示せる（親が再現） | #11 の守り方の主張が偽 | 直す | ファイルでないものは上書きせずに 2 |
| V2・C5 | 両方 | #10 の証明手段「偽のトークンが出力に出ない」のテストが無い | 示せる（テストに値が無い） | #10 の証明手段が無い | 直す | 環境に目印のトークンを置き、出力・settings・ループの引数に無いことを見る。起動口の `--check` の出力の素通しは dev-loop の守り——計画の守り方にそう書く |
| V3 | Verifier | #2 の「deny を 1 本落とす変異」が無い | 示せる | #2 の証明手段のずれ | 直す | 「守る」を allow と deny に分け、deny から拒む操作を 1 本落とす変異を足す |
| V4・C4 | 両方 | 網羅の検査が `references/` を見ない——spec-exit.md が打たせる `findings-by-feature.py` が一覧に無い | 示せる（spec-exit.md の行） | #1 の経路（同じ型が 1 段深い） | 直す | 3 本の SKILL.md と判定役が指す references/ の `python3 … scripts/<名前>.py` の行も照らす。`findings-by-feature.py` を一覧に足し、周で打たないもの（サインオフ・CI・初期設定）は理由つきで外す |
| C1 | `/code-review` | `--clau` など略した書き方で `--claude` の禁止をすり抜ける（argparse の略記） | 示せる（関門が再現） | #5・#6 を破る | 直す | `--claude` の頭の部分（`--cl` 以上）をループの引数として拒む |
| C2 | `/code-review` | 置いた起動口がキャッシュの最大の版を選び、読み込まれる版（installed_plugins.json）と違うと settings のパスが外れる | 示せる（#120 の実例・記録の形を親が確かめた） | #4（今の版のパス）が偽になりうる | 直す | 置いた起動口は installed_plugins.json の `installPath` を先に使い、起動口も自分の場所が記録の `installPath` に無ければ 4 で止まる |
| C3 | `/code-review` | 作る settings が広すぎる——素の `Write`・`Edit`、書き込める `sed -n`、前方一致の deny をすり抜ける `git push` の別の形 | 示せる | #3 の書いた形の外（不在のループの許可） | 直す（一部は名指し） | `Write`・`Edit`（`acceptEdits` が作業ディレクトリの中の編集を通す）と `sed -n` を外す。deny の前方一致の限界は docstring の「守らない」に名指す |
| V5 | Verifier | 参考: `git push origin refs/tags/x` は deny に当たらない | 示せる | 既存の限界 | C3 と同じ | 名指す |

## 2 パス目の指摘と採否

直す線は既定（示せる かつ 受入基準を破る）。「示せる」は親が走らせて確かめたもの（`git archive` で外に出した木に変異を入れてテストを回した）。

| # | 関門 | 指摘 | 示せるか | 受入基準 | 採否 | 理由・直し方 |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | `/code-review` | 作る settings に screen-spec の `build-mock.py` が入らず、画面の表のある正本では spec-review の回の終わりのモックの作り直しが毎回拒まれる | 示せない（spec-review の名指しは読んだ。拒まれる実走は無い） | 無し（#1 は spec-loop のスクリプトに限る） | 残課題 | #1944 と同じ型。起票の候補として手順 8 で訊く |
| R2・V参3 | 両方 | `READ_ONLY_OPS` の `git diff`・`git log`・`git show` は `--output=<ファイル>` で外に書ける | 示せる（関門が一時リポジトリで確かめた） | 無し（#3 は拒む操作の deny） | 残課題 | 不在のループの許可の広さ。PR コメントに名指す |
| R3・V参1 | 両方 | `TLC の呼び方:`・`Alloy の呼び方:` の値をそのまま `Bash(<値>:*)` にする——`bash` などなら何でも通す | 示せない（そう書いた正本は無い） | 無し | 残課題 | 同上 |
| R4 | `/code-review` | 作った settings が作業ディレクトリの中（`.claude/plans/`）にあり、ループの途中の起動が書き換えれば点検なしに効く | 示せない（Claude Code が `.claude/` の下の編集を通すか未測定） | 無し | 残課題 | 同上 |
| R5 | `/code-review` | ループの途中でプラグインが更新されると、固定の `--settings` の版のパスが外れて止まる（#4 は起動口を打ち直したときだけ成り立つ） | 示せない（本物の更新が要る） | #4 の書き方の範囲の外（起動のたびに作り直す——起動口の起動） | 残課題 | 打ち直せば直る。PR コメントに名指す |
| R6 | `/code-review` | #4 の証明手段「置いた起動口は版を含まない」が判別しない（置く本体が版の無い場所にある） | 示せる（置く本体の場所を起動口に書き込む変異で「版を含まない」が ok のまま） | #4 の証明手段が無い | 直す | 置く本体のディレクトリ（と解決したパス）と版の形の文字列が起動口に無いことを見る。変異「置いた起動口が版を含む」を、置く本体の場所を書き込む形に替える |
| R7 | `/code-review` | `--` の後ろの `--dangerously-skip-permissions`・`--permission-mode` と `--prompt` が素通し | 示せない（実走なし） | 無し（#7 は点検の結果で起こすか） | 残課題 | 利用者が自分で渡す引数。PR コメントに名指す |
| R8 | `/code-review` | `SPEC_LOOP_LONG_TOKEN_LAUNCHER` の相対パスを解決しない | 示せない | 無し | 残課題 | — |
| R9 | `/code-review` | 読めない既存ファイルで `--install-launcher` がトレースバックの 1（docstring は 2） | 示せる（親が chmod 000 で再現） | #11 の守り方の主張が偽（V1 と同じ型） | 直す | 読めなければ上書きせずに 2。テストに試料を足す |
| R10 | `/code-review` | `--c` の境をテストが当てず、`>= 4` にずらしても緑 | 示せる（`>= 4` の変異で挙動の観測が全部 ok） | #5・#6 の証明手段が無い | 直す | `--c` を渡す試料を足し、変異を境をずらす形に替える。計画の C1 の文の `--cl` は本体の `--c` が正しい |
| R11 | `/code-review` | autopilot の `SKILL.md` の「守らないもの」が、検査器の Bash を「点検の一覧に無い」と書いたまま（呼び方の行は入った） | 示せる（行を読んだ） | 無し（利用者向けの文） | 残課題 | 既定の線では受入基準に触れない。PR コメントに名指す |
| R12 | `/code-review` | 同じ版のループが回っていても 2 本目を起こし、点検の前に settings を上書きする | 示せない（実走なし） | 無し | 残課題 | — |
| V参2 | Verifier | 置いた起動口の判定は印の文字列を含むかだけ | 示せない | 無し | 残課題 | dev-loop の起動口と同じ守り |

## 狭いパスの指摘と採否

| # | 関門 | 指摘 | 示せるか | 受入基準 | 採否 | 理由 |
| --- | --- | --- | --- | --- | --- | --- |
| N1 | 狭いパスの Verifier | R9 のテスト「読めないファイルは上書きしない」は chmod 000 の試料なので、`placed_by_us` が OSError で True を返す変異でも書き込みが拒まれて 2 になり、判別しない（chmod 200 なら変異は上書きする） | 示せる（Verifier が chmod 200 の陽性対照と変異で） | #11 の証明手段が弱い（本体は chmod 200 でも 2・中身不変で守る——Verifier の実走） | 人間が決める | 狭いパスの指摘は直さない（手順 6）。PR コメントで渡す |

## 効いた行

- 効いた行: R-02（/code-review 2 パス目の R1〜R5・R9〜R12 を挙げた）
- 効いた行: R-01（/code-review 2 パス目の R6）
- 効いた行: R-04（/code-review 2 パス目の R6・R10——テストの主張を当てた）
- 効いた行: V-01（狭いパスの N1——試料が守りを判別しない）
- 効いた行: V-05（狭いパスの N1——変異を当てて示した）

## 起票

- この周の起票: 3 件（マージ後の起票。マージの後に利用者が起票を承認した——#1953（R1）・#1954（R2）・#1955（N1））
