# dev-loop の回帰テストと計測スクリプト（`scripts/`）

> 読むとき: dev-loop のスクリプトのテスト・計測を触るとき。

- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `test-worktree-scripts.py` - **入場と PR 前提条件の回帰テスト**（変異テストを含む。**`MUTATIONS` の変異の数は出力が言う**——
    スクリプトごとに「守る」の行数と等しいことはテスト自身が見る——2 本の合計では見ない。#545・#595）。
    **周の base の取り方も、ここで陽性対照つきで実証している**（#148）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/` にある**
    （`prepare-worktree.sh` / `check-pr-preconditions.sh`）
  - `test-find-cycle.py` - **周の探索の回帰テスト**（変異テストを含む）。
    **本体は `scripts/` に無い**——`plugins/dev-loop/skills/dev-loop/scripts/find-cycle.py`
    に置いてある（**`dev-loop` はどのリポジトリでも使うスキル**なので、
    対象リポジトリの `scripts/` に在ることを当てにできない）
  - `test-check-deps-declared.py` - **依存の申告の歯止め**の回帰テスト（#996。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/check-deps-declared.py`**（`test-find-cycle.py` と同じ形）。
    一時の git リポジトリに当て、**Verifier の委譲文の依存の差し込みが表の欄を全部名指すこと**も見る
  - `test-check-spec-writeback.py` - **仕様への戻しの歯止め**の回帰テスト（#1001。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/check-spec-writeback.py`**（`test-find-cycle.py` と同じ形）。一時の git リポジトリに当て、
    **申告漏れの陽性対照は spec-loop の本物の `scaffold.py` と `green-list.py` で作った緑のケースの一覧で取る**。Q&A 表の列の写しを `check-qa-csv.py` と突き合わせる
  - `test-formal-sync.py` - **形式検査のモデルと実装を揃えておく段**の回帰テスト（#1178。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py`**（`test-find-cycle.py` と同じ形）。一時の git リポジトリに当て、spec-loop の `scripts/` は本物を写して `--spec-loop` で渡し、**TLC は偽物**（`FAKE:VIOLATE` を先に読む）。
    **行為を書き直して反例を出すコードのモデルが `反例あり（コードの不具合）` になり `check` が PR を止めること**（陽性対照）と、性質・設定・陽性対照を変えた写しが `判定できなかった` になることを見る。**ガードが常に偽の行為に書き直したコードのモデルが `反例なし` にならないこと**（#1896 の陽性対照。偽の TLC が `-coverage` の回数の塊を出す）も見る。**変数を足して行為を 2 段に分けた写しが通り、足した変数で性質・Init を変える写しが `判定できなかった` になること**（#1895）も見る。**`drift` は周を通らないコミットで対応の関数を変えたモデルが一覧に出ること**（#1897 の陽性対照）と、出した走らせ直しの行のディレクトリが `rerun` にそのまま通ることも見る。
    **`--tlc <TLC の呼び方>` は手元で回す部分**——本物の TLC で、空きを確かめて確保する原子的な行為を 2 段に分けたコードのモデルが二重確保の反例を出すこと（#1895 の陽性対照）を見る。**CI からは呼ばない**（TLC が無い）——結果を PR に貼る
  - `test-formal-trace.py` - **コードのモデルを実装の記録と照らす段**の回帰テスト（#2129。変異テストを含む）。**本体は `plugins/dev-loop/skills/dev-loop/scripts/formal-trace.py`**（と、行を読む `formal-sync.py` の `check`・`touched`）。
    一時の git リポジトリに置いた sqlite の実装を本物の `record` で動かし、**TLC は、本体が作ったモジュールを読んで記録をたどる偽物**。値の書き方の往復（性質 P1。標準ライブラリの `random`。seed は出力に出す）も見る。
    **`--tlc <TLC の呼び方>` は手元で回す部分**——同じ試料を本物の TLC に渡し、`rerun`・`check` の結果と並べる。**CI からは呼ばない**（TLC が無い）——結果を PR に貼る
  - `test-artifact-reads.py` - **読んだ成果物の集計**の回帰テスト（#1157。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/artifact-reads.py`**（`test-find-cycle.py` と同じ形）。試料の計画ファイルは一時ディレクトリに書き、
    **走らせた前後で試料が変わらないこと**と、**`references/spec-gap.md` の例の行が本体の正規表現に当たること**（陽性対照つき）も見る
  - `test-readiness.py` - **テストフェーズへの引き渡しの確認表**の回帰テスト（#1832。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/readiness/scripts/readiness.py`**。一時ディレクトリに readiness と本物の spec-loop の `scripts/` の写しを並べて `python3 -I` で走らせ、
    確認表のつながり・穴・判断のファイルの違反・方向づけの文書・書く場所・**本物の `scaffold.py` で作った TypeScript の Red テストの ref（Red テストを外すと 0 の陽性対照つき。#2017）**・画面でも確かめる印のあるケースの穴（#2142。範囲と読む書き方・読まない書き方ごとの試料つき）と、**Issue にした穴のチェックリストの行を本物の cruise の `parent-issue.py` の `parse` が読めること**（言い換えない題が拒まれる陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数以上**。
    **変異は作業者のプロセスで同時に当てる**（#2179。`--jobs N`、既定と上限 4。等価な変異が素通りすることを毎回見る）。CI では 1 本で 1 つのジョブ
  - `test-line-effects.py` - **委譲文の行の台帳・最後に効いた周の集計・行を外す PR の歯止め**の回帰テスト（#1194。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/line-effects.py` と `scripts/check-prompt-lines.py`**。一時ディレクトリの skill と**一時の git リポジトリ**（周の順はコミットの時刻で、名前順と食い違う試料）に当て、
    **本物の台帳が通ること・`references/prune.md` の記録の例が本体の正規表現に当たること・「削らない」が「黙って削らない」に置き換わっていること**も見る。
    **変異の観測は最初の赤で試料を打ち切り、CI では `--shard K/N` で変異を複数のステップに分ける**（#1553。1 本ずつのジョブだったが、短くなったので 1 つのジョブの中で続けて回す。#2179。割り当ては `test-autopilot-loop.py` を読み込む——写さない。分け方は docstring を正とする）。
    **`check-all.py` は既定で `--shard 1/4` だけを回す**（#1556。全部は CI）
  - `test-external-reviews.py` - **外部レビュー bot のコメントの取り出し**の回帰テスト（#997。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/external-reviews.py`**（`test-find-cycle.py` と同じ形）。
    **偽の `gh` を `PATH` の先頭に置き、`PATH` の残りは `/usr/bin:/bin` だけにする**——本物の GitHub には届かない。**渡す文面が bot のコメントの中の指示に従わないと書くこと**も見る
  - `test-commit-gate.py` - **コミットの検証の印の hook の回帰テスト**（#1192。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/commit-gate.py`**（`test-find-cycle.py` と同じ形）。一時の git リポジトリに **PreToolUse の stdin を真似た JSON** を渡して当て、
    observe は通して記録・enforce は止める（受入基準）ことを陽性対照にする。**本物の Claude Code の hook 経路は見ない**
  - `test-check-gates.py` - **関門の照合**の回帰テスト（#1043。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/check-gates.py`**（`test-find-cycle.py` と同じ形）。一時ディレクトリに本物の git リポジトリ（周の線・main の取り込み・別の枝）を作って当て、**1 パスしか通していない計画が非 0・全部通した計画が 0** を陽性対照にする
  - `test-check-unattended-env.py` - **利用者が不在になる前の環境点検**の回帰テスト（#394。変異テストを含む）。
    **cruise の起動時の点検（`--cruise`・`--present`）も見る**——利用者が居る cruise でも回す（#466）。
    **不在の間にどこまで進めるか（`--ledger`。#490）は、一時のリポジトリの台帳と偽の `gh` で当てる**——実際の台帳は読まない。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/check-unattended-env.py`**（`test-find-cycle.py` と同じ形）。
    **本体は CI からは呼ばない**——入力が利用者の `~/.claude` にある。**項目と、何を守らないかは本体の docstring を正とする**
  - `test-launch-with-long-token.py` - **長期トークン（`claude setup-token`）で `claude` を起動する起動口**の回帰テスト（#584。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/launch-with-long-token.sh`**（同じ形）。**`PATH` を偽の `security`・`claude`・`uname` と
    道具の symlink だけにして、本物のキーチェーンに届かない形で回す。何を守り何を守らないかは本体の冒頭のコメントを正とする**
    **起動の前の点検（`--check`・`--status` の先に使われる認証。#1718）は偽の値を環境と一時 `HOME` のシェルの設定ファイルに置き、出力に値もその一部も出ないことを見る。
    SessionStart のフック（`--session-start-hook`）も一時 `HOME` で当て、`plugins/dev-loop/hooks/hooks.json` は形だけを見る**
    **アカウントの切り替え（`--switch`。#1982）は偽の `ps`（呼んだ側の pid を置き換えて自分の行も作る）と一時の git リポジトリの台帳・run-serial の枠の記録で当て、`cruise/scripts/switch-check.py` にも変異を当てる——変異の本体はプラグインと同じ並びの一時の木に写す**。
    **`--cruise` と `--switch` の既定（#2013）は木の `cruise-start.py` を偽物（受けた引数とトークンの有無を記録）にして、渡す引数とキーチェーン・トークンの扱いだけを見る——陽性対照も同じ木で回す**
  - `test-ledger.py` - **複数 Issue の台帳の回帰テスト**（#390。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/ledger.py`**（`test-find-cycle.py` と同じ形）。
    テンポラリに**本物の worktree** を作り、その中からでもメインの作業ツリーの台帳を指すことを見る
  - `test-parent-issue.py` - **親 Issue の一覧から台帳を作る入口の回帰テスト**（#446。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/parent-issue.py`**（同じ形）。本文は `--body-file` と偽の `gh` で渡し、
    台帳は**本物の `ledger.py`** で作る
  - `test-child-cycle.py` - **周を `claude -p` の子プロセスで回す起動口と要約の回帰テスト**（#491。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/child-cycle.py`**（同じ形）。**偽の `claude` を `PATH` の先頭に置き、本物の `claude` が在る `PATH` の項は外す**
    ——本物を起こさない。**本物の `claude` の出力の形は見ない**（試料の鍵は 2.1.312 の実測に合わせてある）
  - `test-run-serial.py` - **重い検査・アプリの起動の順番待ちの回帰テスト**（#493。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/run-serial.py`**（同じ形）。テンポラリに偽のリポジトリと worktree を作り、
    **時間ではなく、走らせたコマンドが書く印と待つ側の出力で**「同時に走らない」「待っていると言う」を決める
  - `test-parallel-stop.py` - **cruise の親が止まっている枠の持ち主を止める手順の照合の回帰テスト**（#899。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/references/parallel.md` の「止まっている枠の持ち主」の bash ブロック**——写しを作らず毎回抜き出して流す（`test-tab-match.py` と同じ形）。
    一時の git リポジトリで、本物の run-serial の持ち主と、手で書いた枠の記録の偽の持ち主に当てる。**何を守らないかは docstring を正とする**
  - `test-outer-loop.py` - **cruise の外側のループの回帰テスト**（#791。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/outer-loop.py`**（同じ形）。台帳は**本物の `ledger.py`** で作り、**偽の `claude`（筋書きどおりに台帳を書き換える）と
    偽の `osascript` を `PATH` の先頭に置き、本物の `claude` が在る `PATH` の項は外す**。
    **変異の観測は、正しい本体と違うものが 1 つ決まったところで止める**（#2179。等価な変異が止める経路でも素通りすることを毎回見る。決まりは docstring を正とする）
  - `test-cruise-start.py` - **cruise を確かめた後に切り離した外側のループで回す起動口の回帰テスト**（#2013。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/cruise-start.py`**（同じ形）。一時の木に本体と本物の `ledger.py` を写し、**`outer-loop.py` を偽物（本物の `build_parser` を読み込み、引数・セッション・ロックを記録して印のファイルを待つ）に、
    `--launcher` を偽の本体に、`launchctl` を `PATH` の先頭の偽物にし、`HOME` と台帳のリポジトリは一時ディレクトリ**——本物の `claude`・キーチェーン・launchd には届かない。保険は `DEV_LOOP_TIMER_PLATFORM=darwin` で macOS として当てる。
    **切り離したことは時間ではなく、起動口が返った後の記録・違うセッション・ロックで見る**。
    **変異は作業者のスレッドで同時に当て、変異の本体では最初に落ちた検査で止める**（#2179。`--jobs N`、既定と上限 4。等価な変異が素通りすることを毎回見る）
  - `test-cleanup-cycle.py` - **cruise の周の片付けの回帰テスト**（#823。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/cleanup-cycle.py`**（同じ形）。一時ディレクトリに **bare の `origin` と本物の worktree** を作り、
    **偽の `gh` を `PATH` の先頭に置く**——本物の GitHub には届かない。**隔離木はハーネスの実物ではなく、`git worktree add` で同じ名前の形に作った試料**
  - `test-fence-copies.py` - **コードブロックと HTML コメントの読み方の写し 3 つ**（`run-serial.py`・`check-unattended-env.py`・`parent-issue.py`）を
    **同じ試料の表で突き合わせる**（#758・#759・#760。写しを古い読み方に戻すと落ちる陽性対照つき）。**1 つにまとめず写しのままにした理由と、
    parent-issue だけ違えてよい試料は docstring を正とする**
  - `test-merge-pr.py` - **PR のマージの手続きの回帰テスト**（#389。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/merge-pr.py`**（同じ理由）。
    **偽の `gh` を `PATH` の先頭に置く**——本物の GitHub には届かない。**本物の `gh` の出力形は見ない**
  - `collect-guard-rejections.py` - worktree 隔離セッションのガードによる拒否を
    トランスクリプトから収集する（**CI からは呼ばない**——入力が `~/.claude/projects` にあり、
    リポジトリの外で利用者ごとに違う。`token-metrics.py` と同じ形）
  - `test-collect-guard-rejections.py` - 上の回帰テスト（変異テストを含む。**本体は CI から
    呼ばないがテストは回す**）
  - `count-resume-recreations.py` - dev-loop の**再開の周で worktree／ブランチを作り直した**
    回数（#96 型の候補）をトランスクリプトから数える（#184。**CI からは呼ばない**——
    `token-metrics.py` と同じ形。**PR・Issue に貼るなら `--anonymize`**。
    **何を数え、何を守らないかは docstring を正とする**）
  - `test-count-resume-recreations.py` - 上の回帰テスト（変異テストを含む。**本体は CI から
    呼ばないがテストは回す**）
  - `count-usage-limit-resumes.py` - **利用上限で止まった待ちが、何で続いたか**（自動継続・予告より前の人間・
    取り消し……）をトランスクリプトから数える（#454。**CI からは呼ばない**——`token-metrics.py` と同じ形。
    **PR・Issue に貼るなら `--anonymize`**。**何を数え、何を守らないかは docstring を正とする**）
  - `test-count-usage-limit-resumes.py` - 上の回帰テスト（変異テストを含む。**本体は CI から
    呼ばないがテストは回す**）
  - `record-stop-failure.py` - **`StopFailure` の hook**。利用上限などで止まったその場で `~/.claude/usage-limit-stops.jsonl` に
    1 行残して通知する（#468。**CI からは呼ばない**——書く先が利用者の `~/.claude` にある。**登録は利用者が行う**——
    手順は `docs/usage/usage-limit-stop-hook.md`。**何を書き、何を守らないかは docstring を正とする**）
  - `test-record-stop-failure.py` - 上の回帰テスト（変異テストを含む。一時 `HOME` と偽の `osascript` で回す）
  - `run-dev-loop-evals.py` - `dev-loop` の Eval を**陽性対照と一緒に 1 コマンドで回し、貼れる要約を出す**
    （#190。**CI からは呼ばない**——`claude` を起こして課金する。`notes/evals.md` の「振る舞いを Eval で当てる」。
    **対照の定義と、何を守り何を守らないかは docstring を正とする**）
  - `test-run-dev-loop-evals.py` - 上の回帰テスト（変異テストを含む。**本体は CI から
    呼ばないがテストは回す**）
