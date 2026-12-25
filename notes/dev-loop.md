# dev-loop プラグインの構成

> 読むとき: `plugins/dev-loop/` を触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `dev-loop/` - 1 Issue = 1 周のループ志向開発スキル
    - `hooks/hooks.json` - **SessionStart のフック**（#1718。プラグインの中で唯一のフック）——`skills/dev-loop/scripts/launch-with-long-token.sh --session-start-hook` を呼び、
      版を含まない cruise の起動口 `~/.local/bin/dev-loop-cruise` が無ければ置く（在れば何もしない・置いた起動口でないファイルは上書きしない・キーチェーンに触れない・いつも 0。
      止めるのは `DEV_LOOP_LAUNCHER_HOOK=off`）。**本物の Claude Code での発火は公開ページの「確かめていないこと」を正とする**。テストは `scripts/test-launch-with-long-token.py`
    - `evals/` - **振る舞いの回帰 Eval**（`claude plugin eval`。#181。**CI からは呼ばない**——
      `claude` を起こして課金する。`notes/evals.md` の「振る舞いを Eval で当てる」）
    - `skills/dev-loop/references/stage-plan.md`・`stage-implement.md`・`stage-verify.md`・`stage-review.md`・`stage-pr.md` - **手順 3〜6 の本文（段のファイル）**
      （#2143・#2144。`SKILL.md` の「段と読むファイル」の表が、段に入る前に全部読むと名指しする——条件つきの参照ではない。段の足し方は `notes/skill-md.md`）
    - `skills/dev-loop/references/spec-gap.md` - **仕様の穴を実装で決めず、spec-loop の Q&A 表に差し戻す**規定
      （#219。spec-loop から来た Issue の読み方も持つ。**Issue の印と節は spec-loop の `references/handoff-issue.md`
      の写しで、`scripts/test-scaffold.py` が突き合わせる**——dev-loop から spec-loop を相対パスで指せないため）
    - `skills/dev-loop/references/profile-template.md` - **`.claude/dev-loop.md` が platform-spec の開発の進め方の層から作った雛形（先頭の印 `<!-- platform-spec: 開発の進め方 … -->`）のとき、行が指す本文を手元の clone のタグの時点から読む**規定
      （#1558。`SKILL.md` の「はじめに」の 2 が指す。**印の無い周では読まない**。雛形の印と行の形の原本は platform-spec の `references/layers.md` で、`scripts/test-profile-layers.py` が突き合わせる）
    - `skills/dev-loop/scripts/ledger.py` - 依存のある複数 Issue を回すときの**台帳**（依存グラフと状態）を
      メインの作業ツリーの `.claude/plans/cruise-<名前>.json` に読み書きする（#390。**worktree の中から走らせても同じファイル**。
      いつ書きどう再開するかは `references/ledger.md`、守る／守らないは docstring を正とする。テストは `scripts/test-ledger.py`）
    - `skills/dev-loop/scripts/spec-fingerprint.py` - spec-loop から来た Issue の**機能の指紋**を手元の中間表現から出す
      （#290。**式は spec-loop の `scaffold.py` の `fingerprint` の写しで、`scripts/test-scaffold.py` が両方を走らせて
      一致を見る**——同じ理由）
    - `skills/dev-loop/scripts/check-deps-declared.py` - **依存の定義・lockfile・取得経路の設定を触ったのに、計画に `依存の追加・更新: あり` が無い周を赤くする**
      （#996。周が PR の前に素の 1 行で呼ぶ——どのリポジトリでも。このリポジトリの CI では `scripts/check-plan-scope.py` が判定の関数を読み込んで当てる。
      宣言の書き方・Verifier の包ごとの表・不在の周の扱いは `references/dependencies.md`、守る／守らないは docstring を正とする。テストは `scripts/test-check-deps-declared.py`）
    - `skills/dev-loop/scripts/check-spec-writeback.py` - **spec-loop の正本があるリポジトリで、計画に `仕様の振る舞い:` の申告が無い・`変える` なのに正本に起票する行（`正本に起票する行:`）が計画に無い・緑のケースの一覧から載った行を外したか指紋を変えた周を赤くする**
      （#1001。周が PR の前に素の 1 行で呼ぶ——どのリポジトリでも。正本が無ければ何も求めずに 0。**正本のディレクトリの名前（spec-loop の `merge-versions.py` の `canon_dir`）の写しを持ち、`formal-sync.py` もそれを読む**——#1620。
      申告の値・変える周が残すもの・正本が別リポジトリのとき・Red テストが赤になったときの扱いは `references/spec-writeback.md`、守る／守らないは docstring を正とする。テストは `scripts/test-check-spec-writeback.py`）
    - `skills/dev-loop/scripts/formal-sync.py` - **spec-loop の形式検査のモデルの記録の `実装の対応` のファイルに周が触れたら、モデルを今のコードに当てて走らせ直し、PR の前に計画の再検査の行を見る**
      （#1178。`touched`・`rerun`・`check`。`rerun` は周が書いたコードのモデル（対応の行為の定義だけを書き直した写し）と保存したモデルを TLC で走らせ、反例を既定でコードの不具合にし、対応の行為のほかを変えた写しは判定できなかったにする——**書き直した行為が到達できる状態で 1 回も起きない（TLC の `-coverage` で 0。ガードが常に偽。選択肢の行為は分岐の見出しを、名前つきの行為の選択肢は内側の行為を足し、どちらも無ければ行為を連言に持つ分岐の見出しで数える。保存したモデルでも 0 回なら別の説明）・回数を読めない写しも判定できなかったにする**（#1896）。**実装が行為を非原子的な段に分けているなら、コードのモデルに途中の状態の変数を足して段に分けてよい——足してよいのは新しい名前の `VARIABLE` の行・Init の後ろの初めの値（変数ごとに 1 回）・書き直さない行為の後ろの `UNCHANGED <足した変数>` だけで、性質・制約と Init の補助の定義には足せない**（#1895。段の間の割り込みの競合が反例として出る）。
      **`drift` は周の差分ではなく正本の全部のモデルについて、記録の `対応を確かめたコミット` から HEAD までに対応のファイルを変えたコミットを `ずれの候補` に出し（確かめたコミットが squash で祖先でなければ中身で比べる）、比べる起点の無いモデルは `確かめていない` に出して 3 で終わる（区分は docstring を正とする）——周の手順ではなく、利用者が決めたときに回す入口で、何も書かない**（#1897）。
      **記録の読み方・TLC の呼び方と判定は `--spec-loop` で渡した spec-loop の `check-formal-rerun.py` を読み込む——写さない**。周が PR の前に素の 1 行で `check` を呼ぶ——モデルが無ければ何も求めずに 0。
      手順と結果ごとの扱いは `references/formal-sync.md`、守る／守らないは docstring を正とする。テストは `scripts/test-formal-sync.py`）
    - `skills/dev-loop/scripts/formal-trace.py` - **コードのモデルが今のコードを写しているかを、実装を 1 段ずつ動かして取った記録と TLC で照らす**（#2129。`record`・`match`。仕様のトレースのケースを持つ対象だけ）。
      結果は `rerun` と別の行（`トレースの照合:`）で、**`再現できない` なら `formal-sync.py check` が止め、`照らせなかった` は止めない**。`record` は Python の実装だけ（記録の形は言語に依らない）。`formal-sync.py` と spec-loop のスクリプトを読み込む——写さない。
      手順は `references/formal-trace.md`、記録と対応表の形・守る／守らないは docstring を正とする。テストは `scripts/test-formal-trace.py`）
    - `skills/dev-loop/scripts/artifact-reads.py` - **spec-loop から来た周が計画ファイルに書いた「読んだ成果物」の行を集め、成果物ごとに読んだ周の数と、その周の起票・関門の指摘を並べる**
      （#1157。**測るだけで、閾値も削る候補も決めない。読むだけ**。関門の記録とコードブロックの読み方は同じ場所の `check-gates.py` を読み込む——写さない。いつ何を書くかは `references/spec-gap.md` の「読んだ成果物を記録する」、
      行の形の原本と守る／守らないは docstring を正とする。**CI からは本体を呼ばない**——入力は spec-loop から来た周の計画ファイル（製品のリポジトリ）。テストは `scripts/test-artifact-reads.py`）
    - `skills/dev-loop/scripts/line-effects.py` - **委譲文（`prompts/*.md`）の各行について、計画ファイルの `- 効いた行: <ID>` の記録から最後に効いた周を引き、効いていない行を外す候補・同趣旨の行をまとめる候補として根拠つきで並べる**
      （#1194。「削らない」を「黙って削らない」に置き換える。**台帳は `references/line-registry.csv`（`prompts/` の項は全部載る）で、`check` が台帳と原文の食い違い・未登録の項を 1 にする**。**測るだけで、削る判断はしない**——外すのは人間の承認つきの PR でだけ。
      手順・eval の付け方は `references/prune.md`、行の形・守る／守らないは docstring を正とする。テストは `scripts/test-line-effects.py`）
      - `scripts/check-prompt-lines.py` - **CI（PR）で、上の台帳と原文の整合と、台帳から行を外す PR に元の事故を再現する eval（`plugins/dev-loop/evals/*/case.yaml` の `# 外した行: <ID>`・`# 元の事故:`・`graders`）が差分に在るかを落とす**（#1194。
        eval が通ったかは見ない——PR に要約を貼って人間が見る。同趣旨の行への統合は eval を求めない。守る／守らないは docstring を正とする。テストは `scripts/test-line-effects.py`）
    - `skills/dev-loop/scripts/external-reviews.py` - **PR に付いた外部レビュー bot（CodeRabbit など）のコメントを、`.claude/dev-loop.md` の `外部レビュー:` で宣言した bot の分だけ取り出す**
      （#997。周が手順 6 で PR 側の CI の後に素の 1 行で呼ぶ。**宣言が無ければ 3 で「該当なし」**、本文は `--out` に信頼できない入力の注意つきで書く。
      読む時点・採否の表への載せ方・2 パスとの関係・待ち方は `references/external-review.md`、守る／守らないは docstring を正とする。テストは `scripts/test-external-reviews.py`）
    - `skills/dev-loop/scripts/commit-gate.py` - **周のコミットの検証の印（`Verified:` のトレーラー）を見る、任意の PreToolUse hook**（#1192。**プラグインはこの hook を登録せず（登録するのは `hooks/hooks.json` の SessionStart のフックだけ）、入れるのは利用者**。
      `.claude/dev-loop.md` の `検証の関門: off|observe|enforce`（既定 off）と `検証の関門の逃げ道`。`status`・`report` もある。**形しか見ず、本物の Claude Code に登録して発火させた検証はしていない**。
      トレーラーの語彙・引き方・observe から enforce への上げ方は `references/verification-trailer.md`、守る／守らないは docstring を正とする。テストは `scripts/test-commit-gate.py`）
    - `skills/dev-loop/scripts/check-gates.py` - **計画ファイルの関門の記録（`dev-loop-gates` のブロック）を、リポジトリの履歴と照合する**——周の線のコミットごとにそれを見た関門があるか・2 パスと狭いパス・受入基準ごとの判定と判断の出所・`マージの反映:` の出所
      （#1043。`SKILL.md` 手順 7 がマージの前に素の 1 行で呼び、`merge-pr.py` は `gh pr merge` の前に通して 0 でなければ 13 で止まる。**記録の形の原本と、守る／守らないは docstring を正とする**。判定を足す口は `CHECKS`。**`--absent` では影響範囲（既定ブランチの `.claude/dev-loop.md` の `不在で止める範囲:` と、既定ブランチで revert したコミットが触ったファイル）に触れる差分も通さない**——#1047。テストは `scripts/test-check-gates.py`）
    - `skills/cruise/` - **オートクルーズの入口**（#446。`/dev-loop:cruise <親 Issue> [--absent]`）。親 Issue のチェックリストから
      `scripts/parent-issue.py` が台帳を作る（**`show` の結果を利用者が確かめ、`apply` は本文を取り直して指紋を比べる**。
      親 Issue の `cruise:` の行（線）も確かめてから台帳に残す——#458。線の項目と値は `ledger.py` の `LINES` を読む。
      **`--unattended` は起動口の確かめ（`--launch`）だけで、行の無い線に無人の既定（自律マージ・周の途中の課題を台帳に足す）を書き、外した起こし直しを台帳の隣の `-launch.choice` に残す。既定のブランチに必須のレビュー・マージキューがあれば（判定できなくても）自律マージを書かない**——#2014）。
      **親はメインの作業ツリーから worktree に入らずに起動し、起動時に周で使う操作の権限を点検する**（#466）。
      **dev-loop スキルを `../dev-loop/` で指す**ので、**素のスキルとしては張れない**。書式と守る／守らないは docstring を正とする。
      テストは `scripts/test-parent-issue.py`
      - `skills/cruise/scripts/child-cycle.py` - 周を **`claude -p` の子プロセス**で回す起動口と、出力（stream-json）の要約（#491。**任意で、既定はサブエージェントのまま**。**`--autocompact-window` で auto-compact の窓を子に渡せる**（#1167。**原本は `parse_window`・`window_flag`・`window_override_note`**。`outer-loop.py` は読み込み、spec-loop の `autopilot-loop.py` は写しを持つ）。
        子は親から切り離して起き、`--name cruise-<名前>-<番号>` を付けて親が `SendMessage` で宛てられるようにし（#1039）、記録は台帳の隣の `.claude/plans/cruise-<名前>-children/` に置く。回し方と確かめた範囲は `references/child-process.md`、
        守る／守らないは docstring を正とする。テストは `scripts/test-child-cycle.py`）
      - `skills/cruise/scripts/run-serial.py` - cruise の周の**重い検査・アプリの起動を、同じリポジトリでは順番待ちにして走らせる**（#493。
        本数は `.claude/dev-loop.md` の `並行の検査:`、無ければ 1。どのコマンドを通すか・単独で回す周・版とマージの順（#531）は `references/parallel.md`、
        守る／守らないは docstring を正とする。テストは `scripts/test-run-serial.py`）
      - `skills/cruise/scripts/switch-check.py` - **アカウントの切り替え（`launch-with-long-token.sh --switch <親> [--absent]`。#1982）の前に、同じ親の cruise が `ps` に見えれば名指して 7、進行中の行の worktree に残った背景の検査（`ps` の行・run-serial の枠・子の周）を名指すだけで 0**——**何も止めず、何も書かない**。
        手順の原本は公開ページ `docs/usage/switch-account.md`（cruise の `SKILL.md`・`usage-limit.md`・autopilot の案内はそこを指す）、守る／守らないは docstring を正とする。テストは `scripts/test-launch-with-long-token.py`（偽の `ps`））
      - `skills/cruise/scripts/cleanup-cycle.py` - cruise の周のマージの後に、**その PR から決まる worktree とローカルブランチだけを片付ける**（#823）。
        **未コミットの変更がある木は消さずに名指しし**（親が台帳の `note` に `片付けで残した:` で残す）、**リモートのブランチ・PR には触らない**（`remotes` で数えるだけ）。
        守る／守らないは docstring を正とする。テストは `scripts/test-cleanup-cycle.py`）
      - `skills/cruise/scripts/cruise-start.py` - **置いた起動口 `dev-loop-cruise <親>` の既定の本体**（#2013。起動口の `--cruise`・`--switch` が渡す）——台帳が無ければ対話の `claude "/dev-loop:cruise <親> --absent --launch"`（スキルは確かめだけをして周を始めない）を起こし、
        台帳とトークンを見てから下の `outer-loop.py` を **fork と setsid で端末から切り離して**起こして返る。**ロック（台帳の隣の `-run.lock`）で同じ親のループを 2 本起こさず（7）、再開の保険（macOS の launchd のジョブ。`--tick`・`--status`・`--timer-remove`）を張り、済んだ・人待ちで外す**。
        `--interactive` は今の対話の形。**確かめで起こし直しを外した台帳（`-launch.choice`）では保険を張らず、ループに `--max-limit-wait 0` を渡す**（#2014）。**台帳の隣のファイルを `.json` で終えず（`merge-pr.py` の台帳の列挙）、台帳の `timer` に書かない**。守る／守らないは docstring を正とする。テストは `scripts/test-cruise-start.py`（偽の `launchctl`・外側のループ・本体））
      - `skills/cruise/scripts/outer-loop.py` - cruise を `claude -p` で**外から繰り返し起動するループ**（#791。**任意**）。`ledger.py status` が 0 のときだけ起こし、
        1 回の起動で台帳が進んだかを `ledger.py progress`（`updated`・`note` を含まない要約）で比べ、前進なしが続く・起動の上限・`claude` の失敗・費用の合計の上限（`--max-total-usd`。#992）で止まって通知する。
        **使用量の上限は出力から読み、解除の時刻まで待って起こし直す——解除が遠い・時刻の読めない週の上限では待たずに 10 で止まる**（#1872。**読み方の原本はここで、spec-loop の `autopilot-loop.py` は写しを持つ**。本物の `claude` の上限の出力の形は測っていない）。
        **`--autocompact-window` で起こす `claude` に auto-compact の窓を渡せる**（#1167。検査は `child-cycle.py` を読み込む）。守る／守らないは docstring を正とする。テストは `scripts/test-outer-loop.py`）
    - `skills/readiness/` - **全部の Issue を回し終えた後に、テストフェーズへ渡せるか（実装の完了）を判定し、テストチームへの方向づけの文書を作る入口**（#1832。`/dev-loop:readiness`。**cruise は呼ばない**）。
      **dev-loop スキルを `../dev-loop/` で指す**ので、**素のスキルとしては張れない**。テスト環境の構築（デプロイ・テストデータ・実環境での実走）は範囲の外
      - `skills/readiness/scripts/readiness.py` - spec-loop の正本と製品のリポジトリから、要件（共有の Q&A の決定・画面）→ 仕様のテストケース → テスト → ローカルの結果の**確認表**（`ref` と引用を別の列で数える）と方向づけの文書を作る（#1832）。
        **判断（Q&A の振り分け・見た目・流れの途中のエラー・人に見てほしいこと）はスキルが判断のファイルに書き、スクリプトは形と網羅だけを見る**。**開いた穴が残れば 3 で「実装の完了」と出さず、割合では決めない**。Issue にした穴は cruise の `parent-issue.py` が読める親 Issue のチェックリストの行で出す。
        **テストを走らせず・`gh` を呼ばず・Issue を立てず・正本を書かない**。版の重ね合わせ・ケースの数え方・Q&A の列は `--spec-loop` で渡した spec-loop の `scaffold.py` を読み込む——写さない。**ref の Red テストのファイル名は基盤要件の言語の生成器（spec-loop の `decided_language`・`generator_for`）で引き、Python のほかの言語（TypeScript の `<機能>.test.mts`）は在るファイルだけを ref に数え、生成器の無い言語は数えない**（#2017）。
        **中間表現に画面でも確かめる印（`also`）のある番号は、判断のファイルで `screen` と書いた組のテストに 1 件ずつ出て通っていなければ、Red テストが緑でも穴 `case-screen:` にする**（#2142。番号の範囲は数えない。印の形は spec-loop の `check_also` を読み込んで見る）。守る／守らないは docstring を正とする。テストは `scripts/test-readiness.py`）
