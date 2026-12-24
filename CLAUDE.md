# Claude Code Setup

Claude Code のセットアップガイドを mkdocs で構築・公開するプロジェクト。

## プロジェクト構成

- `docs/` - mkdocs ドキュメントソース（Part 1〜3 + 付録リンク集）
- `diagrams/` - drawio ダイアグラムソース（`diagrams/icons/` にブランドアイコン SVG）
  - `exports.json` - source → 書き出しの宣言と、書き出し時点の前提の指紋。
    **指紋は手で書かない**（`scripts/export-diagrams.py` が更新する）
- `.claude-plugin/` - マーケットプレイスカタログ（`marketplace.json`）
- `plugins/` - プラグイン配布用ディレクトリ
  - `workspace-setup/` - ワークスペース初期セットアップの**コマンド**（このプラグインだけスキルを持たない）
  - `cmux/` - cmux ウィンドウで GitHub Issue/PR を扱うスキル
  - `orca/` - Orca の内蔵ブラウザで GitHub Issue/PR を扱うスキル（`cmux/` の Orca 版）
  - `dev-loop/` - 1 Issue = 1 周のループ志向開発スキル
    - `hooks/hooks.json` - **SessionStart のフック**（#1718。プラグインの中で唯一のフック）——`skills/dev-loop/scripts/launch-with-long-token.sh --session-start-hook` を呼び、
      版を含まない cruise の起動口 `~/.local/bin/dev-loop-cruise` が無ければ置く（在れば何もしない・置いた起動口でないファイルは上書きしない・キーチェーンに触れない・いつも 0。
      止めるのは `DEV_LOOP_LAUNCHER_HOOK=off`）。**本物の Claude Code での発火は公開ページの「確かめていないこと」を正とする**。テストは `scripts/test-launch-with-long-token.py`
    - `evals/` - **振る舞いの回帰 Eval**（`claude plugin eval`。#181。**CI からは呼ばない**——
      `claude` を起こして課金する。下の「振る舞いを Eval で当てる」）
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
        **テストを走らせず・`gh` を呼ばず・Issue を立てず・正本を書かない**。版の重ね合わせ・ケースの数え方・Q&A の列は `--spec-loop` で渡した spec-loop の `scaffold.py` を読み込む——写さない。**ref の Red テストのファイル名は基盤要件の言語の生成器（spec-loop の `decided_language`・`generator_for`）で引き、Python のほかの言語（TypeScript の `<機能>.test.mts`）は在るファイルだけを ref に数え、生成器の無い言語は数えない**（#2017）。守る／守らないは docstring を正とする。テストは `scripts/test-readiness.py`）
  - `spec-loop/` - dev-loop の手前にある**要求側のループ**（#214）
    - `skills/req-loop/` - 要求確定のループ（#216。1 周 = レビュー会 1 回。**回答待ちで止まる**）。
      **共有の `references/` と `scripts/` を `../../` で指す**ので、**素のスキルとしては張れない**
      （`link-skills.sh` は `plugins/<name>/skills/<name>` しか張らないので、名前の規則で最初から対象外）
    - `skills/spec-review/` - 仕様レビューのループ（#217。**スキル本体が仕様を書く側**で、
      批判する側は `agents/`。**抜ける条件を満たさなければ抜けたと報告しない**）。素のスキルとして張れないのは同上
    - `skills/feasibility/` - 実現性・コストのループ（#218。**スキル本体が見積りを書く側**で、検証役は `agents/`。
      **予算責任者の合意待ちで止まり、合意もタグも推測で埋めない**）。素のスキルとして張れないのは同上
    - `skills/proposal/` - 提案書のループ（#218。**関門の照合も生成もスクリプト**——スキルは照合が通らないとき
      **手で提案書を書かない**。**決裁者の承認待ちで止まる**）。素のスキルとして張れないのは同上
    - `skills/scaffold/` - dev-loop への引き渡し（#219。**中間表現 `spec_ir.json` を書くのがスキル、
      そこから先の生成はスクリプト**。**Issue の登録で止まり、登録の前に利用者に確かめる**）。素のスキルとして張れないのは同上
    - `skills/mock-review/` - モックレビュー（#1808。`/spec-loop:mock-review`）。**利用者と 1 対 1 でモックを確かめ、指摘を 1 件ずつ振り分けて直し、確かめの途中では仕様レビューと scaffold を勧めない**——
      確かめを終えたときだけ、確かめの間の変更を仕様レビューの対象として示す。記録は `scripts/mock-review.py` が書く。素のスキルとして張れないのは同上
    - `evals/` - **差分モード（#263）の振る舞いの Eval**（`claude plugin eval`。#274。4 スキルに 1 ケースずつ。**CI からは呼ばない**——
      `claude` を起こして課金する。陽性対照・差分モードが入る前の版への当て方と、判別の実測は `docs/plans/issue-274.md` を正とする。
      proposal の判別の実測（git が動く形で回した結果）は `docs/plans/issue-832.md`）
    - `agents/` - 仕様の判定役 3 体（red-team / domain-checker / formal-checker）と見積りの検証役（estimate-checker）と scaffold の書き起こしの監査役（ir-auditor。#1983——中間表現の値ごとに仕様の `ファイル:行` を当てる）。
      **書き込みツールを持たず `model` を書かない**——`check-plugin-versions.py` が全プラグインの `agents/` で見る
      **定義 1 つの本体の量に目安がある**（値の原本は `plugins/spec-loop/README.md`。#1899）——Formal Checker の場面でしか要らない細部は `references/formal-tlc.md`（TLC で検査するとき）・`references/formal-calls.md`（保存したモデル・コードから始めた対象・狭いパス）に分け、定義の「読むもの」で名指す。`scripts/test-agent-prose.py` が当てる
    - `references/spec-checklist.md` - 条件 2 の仕様チェックリストと条件 3 の**ケースの出力の形**（#1983 で `spec-exit.md` から分けた。Red Team の担当）。**判定役ごとに全部読む範囲と `読んだ範囲:` の報告、scaffold から戻した穴を受ける穴のパスは `spec-exit.md` を正とする**
    - `references/` - **データの決まりの原本**（**ただし `operations.md` だけは利用者向けの運用の決まりの要約（#1249）で、原本ではない**——決まりの写しを持ち、細部は各原本を正とする）（ツリー・Q&A 表・スケジュールと見積りの表・サインオフのタグ・仕様レビューを抜ける条件・
      **仕様に書く範囲の線と振り分けの区分**（`spec-scope.md`。#329））。
      **スキルの中ではなくプラグイン直下にある**——スキルからは `../../references/…` で指し、
      `check-skill-pointers.py` が**プラグインの中に収まること**まで見る（#216）
    - `scripts/check-qa-csv.py` - Q&A 表の検査（**正本リポジトリで使う**。共有の `shared/qa.csv` と内部の
      `spec/qa-dev.csv` を**ファイルの名前で見分ける**——#339。**行の層を番号で決める関数 `is_internal_number` もここに 1 つだけ置き、
      他のスクリプトはそれを読む**——#353。**暫定の行の判別 `is_provisional`（`状態` だけで決め、`回答` の文言は見ない）も同じで、
      全段が読み、テストが静的に見る**（MkDocs のフックだけは単独で動くので写しを持ち、テストが本体と突き合わせる）——#404。
      **`回答` の括弧から答えた人を読む `respondent` もここに置き、`check-design-csv.py` が関係者の表との照合で読む**——#1161。テストは `scripts/test-check-qa-csv.py`）
    - `scripts/intake-code.py` - 持ち込まれた動くコード（PR・ブランチ・ディレクトリ）から要求の候補を起こす取り込みの段（req-loop の手順 3a。#998）の機械で決まる部分。
      **`snapshot` は正本で `fetch`・`rev-parse`・`ls-tree`・`cat-file`・`check-ignore` だけを走らせて正本の外か（`.gitignore` に外された）`build/` の下へ写し（マージしない）、`rows` はスキルが書いた候補の JSON を検査して作業中の版の Q&A 表に `確認中`・`未回答` の行で足す**
      （回答・状態・反映先の鍵は違反。足した表全体を `check-qa-csv.py` に当ててから書く）。基盤要件の 3 項目はコードの目印と機械で照らし、ほかの食い違いはスキルが引いた正本の文が在るかだけを見る。
      **候補の種類 `形式検査の対象`（#1900。仕様の無い既存システムのコードから、守るべき性質を訊く質問を起こす——対象の種類・壊れたときの害・既存のテスト・`<パス>::<関数>` が要り、コミットの無い `dir:` からは起こさない）と、回答で性質が決まった（`反映済み`）行だけを formal-baseline が組む対象として出す `targets`（読むだけ）も持つ**——formal-baseline はその行から組んだ TLC のモデルの記録に最初から `実装の対応`・`対応を確かめたコミット` を書く。`実装の対応` の形は `formal-baseline.py` の `parse_mapping` を読み込む。
      決まりの原本は `references/intake.md`、守る／守らないは docstring を正とする。テストは `scripts/test-intake-code.py`）
    - `scripts/external-profile.py` - **外部の profile（パターンの持ち主のリポジトリの `spec-profile/<名前>/`）を中身を知らずに読む共通の部分**（#1455。platform-spec と screen-spec が読み込んで使い、写さない）——
      手元の clone の探し方（引数 → 環境変数 `SPEC_PROFILE_CLONE` → 案件の `CLAUDE.md` の行。**`gh` では取りに行かない**）・タグの時点の読み出し（`rev-parse`・`ls-tree`・`cat-file` だけ。**checkout しない**）・形式の版の範囲（呼ぶ側が渡す）・リンクの検査・2 つのタグの間の ID を鍵にした差分。
      **見つからない・タグが無い・形式の版が範囲の外は 4（判定できなかった）、求めた層が無いのは 3（無い）**。層の中身（先頭 3 列 `ID,要約,リンク` より後ろ）は解釈しない。決まりの原本は `references/external-profile.md`、守る／守らないは docstring を正とする。テストは `scripts/test-external-profile.py`）
    - `scripts/qa-to-pptx.py` - Q&A 表からレビュー会用の PPTX を作る（**標準ライブラリのみ**。
      列の定数は `check-qa-csv.py` から読み込む——写しを増やさない。**`--links` で質問ごとのリンク（画面の表から作るモックの `#screen=`）を外から受けて質問の頁に載せ、
      渡さなければ前と同じバイト**——#1100。**`--groups` で質問のまとめ方（画面ごと・テーマ）を外から受けて並べ、`--groups`・`--links` のときは表紙に見た目の注記**——#1082。**注記は `--no-appearance-note` で出さず、リンクのラベル（既定 `モック`）は `--link-label` で変える**——#1617。**`--appearance-from <出どころ>` で注記を見た目の出どころを名指す文にする（出どころは文字列で受ける）**——#1614。テストは
      `scripts/test-qa-to-pptx.py`）
    - `scripts/review-meeting.py` - **モックと Q&A 表で進めるレビュー会の機械で決まる部分**（#1082）——会の記録（`reviews/<日付>/notes.csv`。版の外で、サインオフで比べない）を読んで回答の候補と指摘を出し（`notes`。**何も書かない**——回答は req-loop が利用者に確かめてから書く）、
      指摘の振り分け（`triage.json`）を検査して `確認中`・`未回答` の行として起票し（`rows`。**指摘を 1 件も落とさない**・起票元にレビュー会の日付・質問の文に対象の番号）、資料に載る質問を画面の表の逆引きで画面ごとにまとめる（`groups`。`qa-to-pptx.py --groups` に渡す）。
      決まりの原本は `references/tree.md` の「レビュー会の記録」、守る／守らないは docstring を正とする。番号の振り方は `intake-code.py` の `next_number` を読み込む——写さない。テストは `scripts/test-review-meeting.py`）
    - `scripts/mock-review.py` - **モックを利用者と 1 対 1 で確かめる間（モックレビュー）の記録と状態**（#1808。スキル `/spec-loop:mock-review` が呼ぶ）——正本の根の `mock-review/v<n>.csv` に確かめの開始・指摘 1 件ずつの振り分け（`モックだけ直す`・`起票`・`見た目`）・終了を書き（`start`・`add`・`finish`。**記録全体を検査してから書き、`起票` は重ね合わせた全体の共有の Q&A の番号だけを通す**）、
      `status` は確かめ中なら 3 で仕様レビューと scaffold を勧めない行を出し（req-loop の手順 5 が読む）、`changes`・`finish` は開始のコミットからの正本のディレクトリの下の変更とテストケースの足した・変えた・消したを仕様レビューの対象として出す（**`finish` は commit していない変更があれば書かない**）。
      `mock` は画面の表があれば screen-spec の `build-mock.py` を子のプロセスで呼ぶ（確かめ中なら `--since <開始のコミット>`。見つけ方は `screen-gate.py` を読み込む——spec-loop は screen-spec に依存しない）。**Q&A 表・仕様・モックは書かない**。
      決まりの原本は `references/tree.md` の「モックレビューの記録」、守る／守らないは docstring を正とする。テストは `scripts/test-mock-review.py`）
    - `scripts/check-spec-exit.py` - 仕様レビューを抜ける条件のうち**機械で決まる条件 1 だけ**を判定する
      （**0 でも「抜けた」ではない**。Q&A 表は `qa-to-pptx.py` の `read_rows` で読み、**仕様に反映した状態**
      （`check-qa-csv.py` の `REFLECTED`——`暫定反映` を含む）でない行を数える——**資料に載る行とは別の定義**（#325）。
      **仕様のディレクトリの中の内部の表（`qa-dev.csv`）も数え、未決定の印の走査からは外す**（#339）。
      **`--docs` で画面の関門（`screen-gate.py`）も入れる**（#1097）。**反映した Q&A の行の `反映先` が画面の表（`requirements/screens/`）だけを指し、`spec/` も印 `画面だけで足りる` も無ければ 1**（#1707。`check(screens_ref=False)` は見ない——scaffold の前の版の時点）。テストは
      **仕様のテストケースの番号（表の行の先頭のセル）が重ねた全体の中で重複していたら 1**（#1297。番号の形と読まないものは `references/spec-exit.md` の「テストケースの番号の重複」を正とする）。テストは
      `scripts/test-check-spec-exit.py`・`scripts/test-screen-gate.py`）
    - `scripts/screen-gate.py` - **画面の表の関門**（#1097）——画面の表（`requirements/screens/`。任意）があれば、その未決定の印と screen-spec の検査（`check-screens.py`。**子のプロセスで呼び、読み込まない**）の結果を入れ、
      **画面の表があるのに screen-spec が見つからなければ 4 で止まる**。画面の表が無ければ何も出さずに 0（spec-loop は screen-spec に依存しない）。
      抜ける条件 1（`check-spec-exit.py --docs`）・scaffold の関門（`scaffold.py`）・`autopilot-check.py` が読み込み、req-loop・spec-review・サインオフの前の確かめが CLI で呼ぶ。
      screen-spec の見つけ方は screen-spec の spec-loop の見つけ方と同じ形の写し。守る／守らないは docstring を正とする。テストは `scripts/test-screen-gate.py`
    - `scripts/design-gate.py` - **デザインシステムの表の関門**（#1620。design-system の `references/spec-loop.md` の口 3）——デザインの表（`requirements/design/data/` の 5 つ。`merge-versions.py` の `DESIGN_TABLES`）があれば、その未決定の印と design-system の検査（`check-design-system.py`。**子のプロセスで呼び、読み込まない**）の結果を入れ、
      **デザインの表があるのに design-system が見つからなければ 4 で止まる**。表が無ければ何も出さずに 0。形と見つけ方は `screen-gate.py` の写し。**spec-loop で design-system の名前を持つのはこれだけ**（`test-merge-versions.py` が見る）。
      req-loop（手順 3・4）とサインオフの前の確かめ（`references/signoff-tags.md`）が CLI で呼ぶ。守る／守らないは docstring を正とする。テストは `scripts/test-design-gate.py`
    - `scripts/profile-gate.py` - **外部の profile の関門**（#1457）——基盤要件の表の `profile の行` に値があれば、platform-spec の版の差分（`check-profile-diff.py`。**子のプロセスで呼び、読み込まない**）を入れ、
      **起票の候補が残れば 1、値があるのに platform-spec が見つからなければ 4 で止まる**。値が無ければ platform-spec を探さず、何も出さずに 0（spec-loop は platform-spec に依存しない。
      **spec-loop のスクリプトで platform-spec の名前を持つのはこれだけ**——`test-check-infra-csv.py` が見る）。`scaffold.py`（書く生成と `--dry-run`）・`build-proposal.py`（要求確定のタグの時点の `docs/`）が読み込み、feasibility が CLI で呼ぶ。
      platform-spec の見つけ方は `screen-gate.py` と同じ形の写し。守る／守らないは docstring を正とする。テストは `scripts/test-profile-gate.py`
    - `scripts/check-feasibility-csv.py` - スケジュールと見積りの表の検査（`schedule-to-gantt.py` と
      `build-proposal.py` もこの関数で読む——**検査を通った表しか描かない・載せない**。テストは
      `scripts/test-check-feasibility-csv.py`）
    - `scripts/check-review-record.py` - 仕様レビューの**記録の表と指摘の表から、抜ける条件 2・3（と狭いパスの効く重さ）と実行の上限を数え直す**（#1044。`conditions` と `limit`。
      **`internal` は条件 5 のうち、作業中の版で足した・変えた内部の Q&A 表の行（`D-`）を Domain Checker が確かめたか（指摘の表の印 `（内部の行: <No>）`）と、共有へ移すと決めた行が内部の表に残らないかを数える**——#1155。版の差分は `diff-versions.py` を読み込む。
      **判定役の判定と食い違ったら厳しいほうを取る**——spec-review の手順 1・6 が呼ぶ。`scaffold.py` は記録の表の最後の実行の行が `抜けた` かをここの `last_run` で読み、そうでなければ作らない。**`fingerprint` は `requirements/`・`shared/`（図の書き出しを除く）の入力の指紋を出し、spec-review が `抜けた` の行の列 `入力の指紋` に写し、`scaffold.py` はいまの指紋と違えば作らない——抜けた後の変更を仕様レビューに戻す**（#1707。指紋の無い古い行は警告して作る）。**`targets` は Domain Checker に渡す内部の行と印（`（内部の行: <No>・指紋 <行の指紋>）`）を出し、同じ版の前の回に同じ指紋で「変わらない」と確かめた行は持ち越して渡さない——`internal` も持ち越した行を満たすに数える。同じ回の段では持ち越さない**（#1884。行の指紋は行の全部の列から作る）。
      **`scope` は上限のところで、同じ機能が窓の 2 行以上に出る・前の上限で `続ける` を選んだ後も出ると 1（autopilot は 1 のとき線 `周 <N> まで続ける` でも続けず、範囲を決め直す質問の案を渡して止まる）、`scale` は仕様の行 ÷ 要求の行・テストケース ÷ 決定表の行を前の回と比べて報告に出す（引き金ではない。`記法の移行` をまたがない）**（#1960）。
      指摘の表の列と検査は `check-findings-csv.py` を読み込む——写さない。決まりの原本は `references/spec-exit.md` の「条件 2〜4 と上限を数え直す」、守る／守らないは docstring を正とする。テストは `scripts/test-check-review-record.py`）
    - `scripts/findings-by-feature.py` - 仕様レビューの**指摘の表から、機能ごとの指摘の件数（合計と振り分けの区分ごと）を数える**（#1045。仕事の切り方——範囲の既定の線・scaffold の `--bundle`——を見直す材料）。**`--runs` は回ごとの最多の機能（仕様を増やす区分の行だけ・`--since <回>` でその回より後だけ）を出し、同じ機能が直近 2 回続けて最多なら `偏り:` で名指す**（#1960。機能を簡単にする質問の引き金）。
      **行を機能に結ぶのは `指摘`・`根拠` の文面の印（`（機能: <名前>）` と機能の id）で、印の無い行は「（機能を決められない）」に数える**。指摘の文面は出さない。
      表は `check-findings-csv.py` の検査に当ててから数える（読み込む——写さない）。印の決まりと使い方の原本は `references/spec-exit.md` の「機能ごとに数える」と `references/spec-scope.md`、守る／守らないは docstring を正とする。テストは `scripts/test-findings-by-feature.py`）
    - `scripts/judge-runs.py` - 仕様レビューの**判定役の起動ごとのモデル名と費用（`spec-review/v<n>-judges.csv`）と、ときどきの対の実行（`v<n>-paired.csv`）**（#1889）。`plan` は回の番号（全部の版の実行の行 + 1）が 5 の倍数の回に 1 回目のレビューの Domain Checker へ影を足すかと、本番・影のモデル（書き手と違う 2 つのティアを交互に）と印 `A`・`B` を決め、
      `usage` は子の jsonl から応答のモデル名・トークン（`message.id` ごとに 1 度・`<synthetic>` を除く）・出力トークン・秒を出し、`check` は 2 つの表の形を、`summary` はモデル × 判定役ごとの件数と費用を**文面を出さずに**数え、
      `blind` は**本番の振り分けの commit の後でだけ**本番と影の報告をモデル名を伏せた `A.md`・`B.md` に写す。**`wait` は背景で同時に起こした判定役の報告のファイルの終わりの印を前景で区切って待ち、`report` は判定役が標準入力から報告を書く口（終わりの印を足し、既にあるファイルには書かない）、`usage` は 2 つ以上の jsonl を 1 行に足す（Red Team の「性質の対応だけ」の呼び出し）**（#1980。`claude -p` で背景の判定役を走りきらせるため）。指摘の表の列と検査は `check-findings-csv.py` を読み込む——写さない（表の列は変えない）。
      **後で見つかった欠陥は見落としの表（`spec-review/v<n>-missed.csv`。#1890）に 1 件 1 行で、人が決める最初にあった回と受け持ちの判定役だけを書き（モデルの列を置かない）、`summary` が同じ版の見つかる前の実行の行に広げて 1 回目の本番のモデルの `見落とし`（対の実行の回は本番と影の「両方が見落とした」）に数える**。Q&A の番号の形は `check-qa-csv.py` を読み込む。
      決まりの原本は `references/spec-exit.md` の「判定役の記録の表」、守る／守らないは docstring を正とする。テストは `scripts/test-judge-runs.py`）
    - `scripts/check-formal-rerun.py` - **保存した TLC のモデル（`spec/formal/<対象>/`）の本体と陽性対照（記録の `陽性対照のファイル`）を、正本の `CLAUDE.md` の呼び方で一時ディレクトリに写して走らせ直し、条件 4 を判定し直す**
      （#1044。陽性対照で反例が出ない・陽性対照のファイルが無いは「判定できなかった」（4）。**本体の `.cfg` が検査する性質ごとに、その性質の名前で違反を出す陽性対照が無い・本体の性質のどれも破らない陽性対照（行き止まりだけ）・届かない到達の確かめ（記録の `到達の確かめのファイル`。陽性対照には数えない）も 4**（#1949）。呼び方の読み方と走らせ方は `check-tlc.py`、記録の読み方は `formal-baseline.py` を読み込む——写さない。
      TLC でない対象は走らせ直さない。**正本の CI で回す雛形は `references/tree.md` の「保存したモデルを CI で走らせ続ける」**（#1178。空振りのモデルで落ちる）。
      **会話の中で走らせ直す回は、Bash の前景の上限（既定 120 秒・最大 600 秒）を超えうるので、`--report <ファイル>` で背景に起こし（出力と、最後の行に終わりの印 `__FORMAL_RERUN_DONE__ exit=<終了コード>`。既にあるファイルには書かない）、`--wait <ファイル>` を前景で区切って繰り返して待つ**（#1722。0 終わった・3 まだ・5 印が無いまま止まった・6 ファイルが無い・2 形が違う。形と終了コードは docstring の「前景の上限を超える回」）。**`--wait` はファイル・PID の行が起動の猶予（10 秒）のあいだ現れなければ区切りを待たずに 6・2 を返し、環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` で `--cache` を既定にし `--no-cache` で外す（CI の雛形は `--no-cache` を付ける）**（#1980）。**`--jobs N` で陽性対照を N 本ずつ並列に走らせる——本体は直列のまま、判定・終了コード・行の並びは直列と同じ（本物の TLC で時間切れの境にある回は除く——走らせ直す）、既定 1（CI の雛形と dev-loop の `formal-sync.py` は直列のまま）**（#1881。止められたときは走っている TLC を全部止め、回収はどれか 1 つでも走っていれば一時ディレクトリを消さない——`check-tlc.py` の記録は 1 行 1 グループ）。守る／守らないは docstring を正とする。テストは `scripts/test-check-formal-rerun.py`——偽の TLC で回し、雛形の走らせるステップも抜き出して回す。並列は `scripts/test-check-formal-rerun-jobs.py`）
    - `scripts/formal-statechart.py` - **保存した TLC のモデルを TLC で展開し（`-continue -dump dot,actionlabels`）、図の対応（記録の `図の対応のファイル`。`view.json`）の利用者の言葉で Mermaid の状態遷移図にする**
      （#1177。**図は描かずにモデルからレンダリングする**——変数名・行為の名前は図に出さず、対応に無い状態・行為があれば描かない。規則を破る状態に `⚠` の印、最初の反例を番号つきの経路で描く。
      spec-review の「モデルを残す」が `statechart.md` に書き、範囲の中の反例を Q&A 表に起票するときに質問へパスを添える。置き場所は `references/tree.md` の「形式検査のモデル」、守る／守らないは docstring を正とする。
      テストは `scripts/test-formal-statechart.py`——本物の TLC で取った出力を返す偽の TLC で回す）
    - `scripts/tlc-cache.py` - **TLC の検査の結果を、入力（作業ディレクトリの `.tla`・`.cfg`・コマンドとオプション・呼び方に名の出る TLC のファイル）の指紋でキャッシュし、同じなら TLC を起こさずに記録した終了コード・出力・書いたファイル（状態グラフ）を返す**
      （#1881。`check-formal-rerun.py --cache`・`formal-statechart.py --cache` が読み込み、判定役が直に走らせる図の対応の `-dump` の回は CLI で使う。**付けなければ前と同じ**——CI の雛形と dev-loop の `formal-sync.py` は使わない。
      **反例のトレースの回（`-dumpTrace`）・時間切れは記録しない**。置き場所は正本の外（`SPEC_LOOP_TLC_CACHE`、無ければ `~/.cache/spec-loop/tlc`）。
      **環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1`（autopilot の `autopilot-loop.py` が起こす `claude` に置く）で 2 つの `--cache` を既定にし、`--no-cache` で外す。`formal-statechart.py` だけは時間切れの指紋と秒を覚え、同じ入力では試さない。CLI の `--report` は `check-formal-rerun.py --wait` で待てる印を書く——判定役が TLC を素の 1 行で背景に起こすため**（#1980）。使ってよい回と使わない回・守る／守らないは docstring を正とする。テストは `scripts/test-tlc-cache.py`）
    - `scripts/check-design-csv.py` - システム設計書の成果物の表（`requirements/` の機能一覧・データモデル・入出力・帳票・権限・バッチ・ジョブと、
      `shared/nfr.csv` の可用性などの種類の行）の検査（#957。**形式の違反（1）・表が無い（止めない）・必須の欄が空と未決定の印（3）を分けて出す**。
      `scaffold.py` が関門で重ね合わせた全体に当て、1・3 なら作らず、機能一覧と中間表現の機能も照らす。**機能一覧の任意の列 `必須度`（Must・Should・Could・Won't。#1163）も見て、`Won't` の機能は中間表現に求めず、在れば `scaffold.py` が止まる**（`wont_features` を読む）。未決定の印の判定は `check-spec-exit.py` の `find_markers` を読む。
      **目的の表（`requirements/purposes.csv`。目的 `G-` と指標 `K-`）も見て、指標の `機能` を機能一覧と照らし、目的を指さない機能・測る指標の無い目的を 3 に数える**（#1154。
      `build-proposal.py` は列をここから読んで提案書に「目的と成功の判定」の節を作る）。
      **関係者の表（`shared/stakeholders.csv`。`P-`）も見て、共有の Q&A 表の回答者が表の名前に無い・答える範囲が `なし`・括弧から読めない回答を報告する——終了コードに数えない**（#1161。
      `check-signoff.py` は `agreements` で表を読む）。
      **用語集（`shared/glossary.csv`。用語・意味・使わない言い方）も見て、`requirements/`・`shared/` の文書に現れた使わない言い方を報告する——終了コードに数えない**（#1164。
      英語名は表に置かない。MkDocs のフックは `glossary` の印で描く）。
      **機能とデータの対応（`requirements/crud.csv`。機能 × エンティティの `C`・`R`・`U`・`D`）も見て、機能一覧とデータモデルに照らし、作る・読む機能の無いエンティティと、保管期間が決まっているのに消す機能の無いエンティティを 3 に数える——`なし` の行で「する機能は無い」と決めたものは数えない**（#1162。権限一覧との食い違いは照らさず、spec-review が Formal Checker に並べて渡す）。
      **運用要件の表（`requirements/operations.csv`。障害対応・問い合わせ・定期作業を誰が・いつ・どの目標で受け持つかと SLA）も見て、`水準` を `shared/nfr.csv` の No と照らし、
      表があるのに可用性の行を受ける障害対応の行が無いことを 3 に数える**（#1159。ランブックと SLA の違反の扱いは表に置かない。feasibility は運用費の根拠にこの表の `id` を書く）。
      **移行の表（`requirements/migration.csv`。`M-`。種類 `データ`・`切替`・`業務` で書く列が決まる）も見て、種類の外の欄・`なし` と決めた種類のほかの行を形式の違反に、行の無い種類・種類ごとの必須の欄の空を 3 に数える——`対象` を `なし` にした行で「移すもの・することは無い」と決める**（#1158。表が無いのは未検討で、止めない）。
      **テスト要件の表（`requirements/acceptance.csv`。`A-`。利用者が関わる段 `総合`・`受入`・`移行のリハーサル` の観点を、確かめ方 `自動`（仕様のテストケースを指すだけ）・`人`（担当・使うデータ・期間・合格の条件）で書く）も見て、確かめ方の外の欄・機能一覧に無い `機能` を形式の違反に、必須の欄の空と、段が `受入` で確かめ方が `人` の行が無いことを 3 に数える**（#1160。仕様レビューを抜ける条件にはつながず、scaffold の関門が止める。feasibility は人の行の期間をスケジュールに置く）。
      決まりの原本は `references/tree.md` の「システム設計書の成果物」、守る／守らないは docstring を正とする。テストは `scripts/test-check-design-csv.py`）
    - `scripts/check-infra-csv.py` - 基盤要件の表（`shared/infra.csv`。言語・DBMS・ホスティング環境など）の検査とゲートの判定（#950。
      **形式の違反（1）・未決定（3。表が無いときも）・暫定（4）を分けて出し、表の状態と根拠の Q&A の行の状態の対応も照らす**。
      feasibility がゲートに当て（止めない）、`scaffold.py`（未決定・暫定・Python でない言語で止める）と `build-proposal.py`（未決定で 1・暫定で 3）が読み込んで当てる。
      表が無ければ両方とも警告して進む。**末尾の任意の列 `profile の行`（外部の profile の行 ID。中身は見ない）を置いた表も、置かない 7 列の表も通す**（#1456）。
      決まりの原本は `references/tree.md` の「基盤要件」、守る／守らないは docstring を正とする。テストは `scripts/test-check-infra-csv.py`）
    - `scripts/check-findings-csv.py` - 仕様レビューの**指摘の表**（`spec-review/v<n>-findings.csv`。1 指摘 1 行）の形式の検査（#982。
      **振り分けの列は `references/spec-scope.md` の区分の名前だけ**・数える列の値・`回` が隣の実行の記録（`v<n>.csv`）の実行の行を指し日付が同じこと・**`確かめられない` の行の `結果` が `-`**（#986）を見る。
      spec-review の手順 6 が実行の行と一緒に足して当てる。決まりの原本は `references/spec-exit.md` の「指摘の表」、守る／守らないは docstring を正とする。テストは `scripts/test-check-findings-csv.py`）
    - `scripts/schedule-to-gantt.py` - `schedule.csv` からガントチャート（SVG）を作る（**同じ表から同じバイト**。
      作れなければ**前の出力を消す**——**消せなければ 2 で止まり、残った出力を名指しする**（#499）。テストは `scripts/test-schedule-to-gantt.py`）
    - `scripts/render-diagrams.py` - 正本リポジトリの `docs/` の下の drawio と BPMN を隣の SVG に書き出し、**ソースの指紋を書き出しに書き込む**
      （#268。`--check` は draw.io を起動せずに鮮度を見る——draw.io は同じソースから同じバイトを作らないので、バイトでなくソースの指紋で比べる。
      図の決まりは `references/tree.md` の「図」、終了コードと守る／守らないは docstring を正とする。テストは `scripts/test-render-diagrams.py`。
      **BPMN は同梱の `render-bpmn.mjs`（bpmn-js を headless の Chrome で動かす）を呼ぶ**——#901。テストは偽の描画口を差し、`render-bpmn.mjs` そのものは走らせない）
    - `scripts/check-signoff.py` - 同じ版の 2 つのサインオフのタグ（`signoff/v<n>/req-<k>`）の時点で、
      2 つの承認が見た中身（v1〜v<n> の `shared/`・`requirements/`・`spec/`（`qa-dev.csv` と形式検査のモデル `formal/` を除く。#908）と `removed.csv`。#375）が一致するかの照合（#262。
      **照合した後に、タグの時点の関係者の表で合意が要る関係者とタグの注釈の `承認: ` の行を並べて報告する——CLI の出力だけで、終了コードに数えない。表が無ければ何も出さない**（#1161）。**どちらかの時点に比べる中身が
      無ければ 2**——`git diff` は比べる中身が無くても差分なしを返す。**要求確定のタグの時点に `暫定反映` の Q&A が
      残れば 3**（#325。Q&A の行だけを版の順に重ね、重ね方はテストが `merge-versions.py` と突き合わせる。
      **要求確定のタグの時点の `removed.csv` の共有の Q&A の行（内部の層の `D-` は除く）について `merge` が拒否する配置は 2——判定は `merge-versions.py` の `check_removed`**（#338）。
      **種類 `ファイル` の行の構造ファイルの削除・2 度消しと v1 の `removed.csv` も 2**（#348）。
      **種類 `ファイル` の行の「前の版までに無い」「置きつつ消す」と種類 `機能` の行は、`merge` が拒否しても 2 にしない**
      ——版ごとのファイル（機能）の一覧が要り、`merge-versions.py` の読み方の写しになるので。v2 以降の `removed.csv` の
      形式の違反は、種類によらず両方のタグで 2）。
      テストは `scripts/test-check-signoff.py`）
    - `scripts/build-proposal.py` - **照合が 0 のときだけ**、**承認したタグの時点の中身**から提案書と仕様書を作る
      （照合をスキルの判断に任せないため、**生成の側で照合する**。**前の出力は印 `.build-proposal` が名指しするものだけ消し、印に無いファイルは上書きしない**——#405。**暫定の行の判別は `check-qa-csv.py` の `is_provisional` を読む**——#374・#404。
      **`--pptx` の PPTX は、決裁者が読める既定のデザインを `proposal-pptx.py` で作り、利用者と決めたことの全件は別紙 `decisions.xlsx` に出す**（#1289。指示で変える引数と差し替えスクリプトの口は `--pptx-script` ほか。
      決まりの原本は `references/tree.md` の「PPTX のデザインと指示」）。テストは `scripts/test-build-proposal.py`）
    - `scripts/proposal-pptx.py` - **提案書・仕様書の PPTX の既定のデザイン**（#1289。`build-proposal.py` が読み込む——実行しない。**標準ライブラリだけ**。材料（表・手書き部分・図）から枚を組み、
      費用は開発費・運用費を別のページ・行は枚数で受ける・期間はガントチャートを図形で・手書き部分はカード・図は PNG（`rsvg-convert`。`SPEC_LOOP_RSVG` で差し替え）・決定事項は別紙の xlsx と概要の 1 枚と範囲の 1 枚。
      **`…` で切らない**。文字の寸法は見積りで、**描画して確かめるのは `check-pptx-render.py`**。守る／守らないは docstring を正とする。テストは `scripts/test-proposal-pptx.py`）
    - `scripts/check-pptx-render.py` - **生成した PPTX を LibreOffice で PDF に描画し、見切れ（`…`）・図の中の代わりの文字・はみ出し（ページの外・文字の重なり・枠の下の辺をまたぐ・どの枠の中にも無い文字）を探し、1 ページずつの PNG を書く**
      （#1289。proposal の `SKILL.md` の手順 3a。**道具（LibreOffice・poppler）が無ければ 3（確かめられない）で、緑にしない**。**CI からは呼ばない**——道具が無い。テストは `scripts/test-check-pptx-render.py`——偽の道具で回し、
      手元に道具があれば本物でも回す）
    - `scripts/scaffold.py` - 中間表現から OpenAPI・型・**Red テスト**・Issue の本文を作る（**トレースのケース（`trace`）は、形式検査の反例の実行順を実装の口で強制して再現する Red テストになる**——#923。形と口は `references/spec-ir.md` の「トレースのケース」を正とする。**入出力のケースは `setup`・`after` で前提と後の状態を書け、入口の無い前提を作る口 `seed` も書ける**——#1298。書かないケースの生成物は同じバイト。形と口は `references/spec-ir.md` の「前提と後の状態」を正とする。**期待の項目の値に `{"$any": <型>}`（型だけを見る）・`{"$ref": "<名前>.<項目>"}`（`as` で束ねた前の結果と同じ値）を書け、実行ごとに変わる出力（URN・版・作った日時）を比べられる**——#1299。`$any`・`$ref`・`as` を書かないケースの生成物は同じバイト。形は `references/spec-ir.md` の「実行ごとに変わる出力」を正とする。**項目の型に配列（`items`。`unordered` で順を問わない）と入れ子のオブジェクト（`properties`）を書け、Red テストは値を中まで比べる**——#1300。書かない中間表現の生成物は同じバイト。形・`nullable`・`enum`・`$any`・`$ref` との組み合わせは `references/spec-ir.md` の「配列と入れ子のオブジェクト」を正とする。**生成の側で
      抜ける条件 1 を確かめる**——`build-proposal.py` と同じ形。`--check` で `scaffold/` の鮮度を見る。
      **入力は版を重ね合わせた全体で、メモリ上で重ねる**——`build/merged/` を書かない（#262）。
      **v2 以降は前の版の全体と比べて機能を追加・変更・削除に分け、変わった機能だけ本文を作る**（#264。
      `--red-check` で Red テストを実装に当て（**判定の決まりは `scaffold.py` の docstring を正とする**。#294）、
      `--check --upto <n-1>` で前の版の時点の鮮度を見る）。
      **前の版の時点に `反映済み` でない Q&A が残れば、指しているかに依らず止める——凍結した前の版なら止めずに全部を追加にする**
      （#361。手当ては `references/versions.md`。**凍結を見るときだけ `git` を使う**）。
      **中間表現の機能の `acceptance`（Red テストにしないケースを仕様の行の原文のまま並べる）は本文の `## 受入基準` の中の小見出しに写り、書く生成と `--dry-run` は「仕様のケース N 件のうち、Red テスト a 件・受入基準 b 件・どちらにも無い c 件」を出して、どちらにも無いケースを番号と場所で名指しする。**どちらにも無いケースが 1 件でもあれば、作業中の版の全体を見るどのモード（書く生成・`--dry-run`・`--check`・`--red-check`）も 1 で止まる——`--check` は `scaffold/` が新しくても（#1562。`--upto` で前の版の時点を見るときは止めない）。Red テストにも受入基準にもしないと利用者と決めたケースは、中間表現の最上位の `excluded` に理由つきで挙げたものだけを通す**（形は `references/spec-ir.md` の「決めて外すケース」）。数える番号の形は `check-spec-exit.py` の `case_rows`（条件 1 の重複と同じ）**（#1301。決まりは `references/spec-ir.md` の「Red テストにしない受入基準」）。
      **機能の任意のキー `formal`（形式検査の対象の名前の配列。トレースのケースの `formal` も数える）が指す対象の記録の `環境の仮定`（原子性・並行の数・失敗のしかた・順序。実装が守らなければ「反例なし」が崩れる前提）は、本文の `## 受入基準` の中の小見出し `### 環境の仮定（形式検査が前提にしたこと）` に写り、dev-loop は受入基準として扱う（確かめる手段が無ければ未証明か BLOCKED）。`formal` を書かない機能の生成物は前と同じバイト**（#1951。決まりは `references/spec-ir.md` の「形式検査の対象」・`references/handoff-issue.md` の「環境の仮定」・`references/tree.md` の「環境の仮定」）。
      **`--provisional` で、どの機能・ケースからも指されない `暫定反映` の行が残れば止まる——どの機能の振る舞いにも効かないと利用者と決めて中間表現の最上位の `provisional_unaffecting` に No と理由を挙げた行だけは止めず、出力で名指しする（表に無い・`暫定反映` でない・機能が指す行を挙げれば 1）**
      （#1984。`反映先` の文字列からは推さない。決まりは `references/spec-ir.md` の「Issue に効かない暫定の行」）。
      **`issues.json` の依存（`depends`）は呼ぶ機能（`called_by`）と Red テストの前提・後の状態・トレースの呼び出しから引き、循環すれば書く生成と `--dry-run` が組とケースを名指しして 1 で止まる。
      `--foundation`（一から作る案件の v1。利用者に確かめて付ける）で土台の本文と項目を足し、ほかの全部の項目をそれに依存させる**（#1347。決まりは `references/handoff-issue.md` の「依存の連鎖」「土台の本文」）。
      **画面の表があれば、`機能` の列が機能を挙げる画面の仕様書・ワイヤーフレーム・生成したモック（書く生成が screen-spec の `build-mock.py` で作る）を本文と `scaffold/refs/` に足す——
      機能のオブジェクトには入れず、`--check` はモックを生成し直さない**（#1099。決まりは `references/handoff-issue.md` の「画面の表から引く参考資料」）。
      **正本の根の `design/sources.csv`（版の外。デザインの正本の参照）があれば、画面を持つ機能の本文の `## 参考資料` にだけ載せ、形に反すれば作らない——無ければ前と同じバイト**
      （#1156。決まりは `references/tree.md` の「デザインの正本の参照」。dev-loop は段落があれば見た目を受入基準に足す——dev-loop の `spec-gap.md` の「デザインの正本」）。
      **基盤要件の言語が TypeScript なら、`types.ts`・`node:test` の Red テスト（`tests/<機能>.test.mts`）・性能テスト（`perf/<機能>.perf.mts`）を作り、`--red-check` は Node（22.18 以上の 22 系か 23.6 以上）で走らせる**——#2016。実装は `impl_module`（正本の根からのパス。省けば `spec_impl.ts`）が export する関数で入力を 1 つのオブジェクトで受け、トレースの口は `await checkpoint(…)`。言語を替えた正本は前の言語の生成物を名指して消す。Python の正本の生成物は同じバイト。違いは `references/spec-ir.md` の「言語ごとの違い」を正とする。
      テストは `scripts/test-scaffold.py`・`scripts/test-scaffold-screens.py`・`scripts/test-scaffold-typescript.py`）
    - `scripts/rebuild-scope.py` - **仮回答と推奨で決めた事項の台帳**から、利用者が確かめたときに作り直す範囲（Issue と受入基準のケース）を引く
      （#875。**台帳は登録した Issue の本文**——`scaffold.py --provisional` が付けた仮回答の印と、dev-loop の確認の Issue の `決めた値: `・`影響する Issue: ` の 2 行と閉じのコメントの `確認の結果: ` の行（#884）を、
      `gh issue list --json` の出力から読む。**`gh` は呼ばない**。印の定数は `scaffold.py` から読み、確認の Issue の 2 行の頭は dev-loop の `absent-lines.md` の写しで、テストが突き合わせる。
      **`--draft` で、作り直しの元の印（`作り直しの元: <No か #番号>`。原本は `references/handoff-issue.md`、写しは dev-loop の `spec-gap.md`）を先頭の行に付けた作り直しの Issue の下書きを出す**（#885）。
      守る／守らないは docstring を正とする。テストは `scripts/test-rebuild-scope.py`）
    - `scripts/rework-metrics.py` - 仮回答と推奨で決めた事項のうち**どれだけ変わり、変わったものでどれだけ作り直したか**を数える
      （#886。仮回答と確かめたときに回答が変わった数は**正本リポジトリの Q&A 表の git の履歴**から——**回答の選択肢のラベルで比べ、列全体の変化では見ない**。
      確認の Issue の内訳と作り直しの元の印で結んだ Issue・PR・差分の行数は `gh issue list`・`gh pr list` の JSON から。**`gh` は呼ばず、`git` は読むだけ**。
      確認の Issue と印の読み方は `rebuild-scope.py` を読み込む——写さない。**`--record` で数を spec-loop を回す PC の中（既定 `~/.claude/spec-loop/rework-metrics.jsonl`）に 1 行ずつ貯める**（#989。
      同じ案件・同じコミットは 2 度書かない）。実案件で数えて記録する手順と守らないもの（#885 の限界を含む）は docstring を正とする。
      テストは `scripts/test-rework-metrics.py`）
    - `scripts/rework-report.py` - `rework-metrics.py --record` が貯めた記録を読み、**案件 × 時点の表・同じ案件の時点どうしの差（版ごとの増分）・案件ごとの最新を足した合計と率**を出す
      （#989。**読むだけで何も書かない**。記録の置き場所と形は `rework-metrics.py` から読み込む——写さない。**CI からは呼ばない**——入力が利用者の PC にある。
      守る／守らないは docstring を正とする。テストは `scripts/test-rework-report.py`）
    - `scripts/parent-checklist.py` - 登録した Issue から、**依存の連鎖を cruise の親 Issue の書式**（`- [ ] #N (depends: #M)`）で出す
      （#876。依存は `scaffold.py` が `issues.json` の `depends` に書く——呼ぶ機能が呼ばれる機能に、Red テストが前提・後の状態・トレースでほかの機能の入口を呼ぶ機能がその機能に依存する（#1347）。
      `scaffold.py --foundation` の土台の項目は id `foundation` で読む。**項目の Issue は本文が生成した本文と同じもの**で、
      `gh issue list --json` の出力から引く。**`gh` は呼ばない**。守る／守らないは docstring を正とする。テストは `scripts/test-parent-checklist.py`）
    - `scripts/green-list.py` - 製品のリポジトリで、scaffold の Red テストのうち**緑のケースとその中身の指紋を一覧（`scaffold-green.txt`）に書き（`record`）、CI で一覧のケースが緑のままかを見る（`check`）**
      （#1000。**一覧に無いケース（まだ実装していない機能）の赤では落ちず、`record` は載ったケースを壊していれば書かない**。走らせ方は `scaffold.py` の `run_tests` を読み込む。
      決まり（選び方・性能テストの扱い・別リポジトリの形・GitHub Actions の雛形）の原本は `references/tree.md` の「Red テストを CI で走らせ続ける」、終了コードと守る／守らないは docstring を正とする。テストは `scripts/test-green-list.py`）
    - `scripts/scaffold-estimate.py` - **scaffold の書き起こしの前に、仕様のテストケースのうち開発に渡る（Red テストか受入基準になる）割合の見積もり**の機械で決まる部分（#1302。`list` は重ね合わせた全体の `spec/` のケースを番号・場所・原文で出し、
      `check` はスキルが書いた分け方（`build/scaffold-estimate.json`。`red`・`acceptance`・`neither`）の形と網羅を確かめて件数と割合を数え、どちらにもできないケースを名指しする。**どれに分けるかは判断でスキルが決め、機械は決めない。
      止める割合の線は決めていない**（理由は `references/spec-ir.md` の「書き起こす前の見積もり」）。ケースの数え方は `scaffold.py` の `spec_case_rows` を読み込む——写さない。何も書かない。守る／守らないは docstring を正とする。テストは `scripts/test-scaffold-estimate.py`）
    - `scripts/check-case-reuse.py` - **消したテストケースの番号を別の中身で使い回していないかを、正本の履歴で確かめる**（#2084。親 #1963 の 3。`<正本の根> [--since <基準コミット>]`。
      正本のディレクトリを変えた commit（`--first-parent`）の時点ごとの重ねた全体のケースを比べ、消えた番号が後で違う行で現れたら 1・同じ行で戻したのは 0・判定できなければ 2。**書かない**。
      `merge-versions.py` の `merge`・`check-spec-exit.py` の `case_rows` を読み込む——写さない。決まりは `references/spec-exit.md` の「テストケースの番号を使い回さない」、守る／守らないは docstring を正とする。テストは `scripts/test-check-case-reuse.py`）
    - `scripts/spec-since.py` - **版の中の 2 つの commit（基準コミットと `--to` の commit か作業ツリー）の仕様を、機能（中間表現の `id`）ごとのテストケースの追加・変更・撤去と、回答が変わった Q&A の行（と、その行を根拠にする機能・ケース）に分けて出す**（#2086。親 #1963 の 3。`<正本の根> --since <基準コミット> [--to <commit>] [--json]`。`scaffold.py --since` が呼ぶ読むだけのモードで、旗の無い周は変わらない）。
      **ケースは番号で突き合わせ、機能の節が分かれた・まとまった・題が変わった・id が付け直された・中間表現が無いときは、自動で分けずに名指しして 3**（機能ごとの一覧に出さない）。機能に結べないケースは名指しだけ。`--json` は #2088 の振り分けが読む。
      `merge-versions.py` の `merge`・`check-spec-exit.py` の `case_rows` を読み込む——写さない。決まりは `references/handoff-issue.md` の「版の中の差分（`--since`）」、守る／守らないは docstring を正とする。テストは `scripts/test-spec-since.py`
    - `scripts/spec-triage.py` - **`spec-since.py` の差を、同じ機能の Issue の状態（まだ着手していない・周の途中・マージ済み・無い）で「本文の作り直し」か「変更の Issue」の案に振り分ける**（#2088。親 #1963 の 5。`<正本の根> --since <基準コミット> [--to <commit>] --issues <gh issue list の出力> [--prs <gh pr list の出力>] [--ledger <cruise の台帳>] [--json]`。`scaffold.py --since --issues` が呼ぶ読むだけのモード）。
      **Issue も本文も台帳も書かず、`gh` も呼ばない。機能の印（scaffold の本文・草案・手で起こした Issue）で Issue を引き、番号の最も大きいもので状態を決める（周の途中を先に読む）。機能単位で突き合わせられないものは振り分けずに名指しして 3**。変更の Issue の本文の案は手で起こす本文（機能の印と `spec-loop-hand` の印）で、scaffold の本文ではない。
      台帳（cruise）に入れる口は新しく足さず、既存の `ledger.py add --deps --origin` を使う。`spec-since.py`・`rebuild-scope.py` を読み込む——写さない。決まりは `references/handoff-issue.md` の「差分の振り分け（--since と --issues）」、守る／守らないは docstring を正とする。テストは `scripts/test-spec-triage.py`
    - `scripts/merge-qa.py` - **Q&A 表（`shared/qa.csv`・`spec/qa-dev.csv`）の 3 者マージ**（#2089。親 #1963 の 6。dev-loop の起票と spec-review・autopilot の書き換えが並行しても、マージが止まらないようにする）。
      `merge <base> <ours> <theirs>`・`driver %O %A %B`（git のマージドライバ）・`resolve <qa.csv>`（衝突の後に index の 3 つの版から解く）。**行は `No` が鍵で、別のセルはセルごとに合わせ、開発の印の番号の取り合いだけ ours の行を振り直し（標準エラーに出す）、同じセル・消した行と変えた行・開発でない番号の取り合いは名指して 1 で止まり何も書かない**。
      置き方は変えない（別のファイルに分けない）。番号の順は `check-qa-csv.py` の `number_order` を読み込む——写さない。決まりは `references/qa-csv.md` の「並行して書くとき」、守る／守らないは docstring を正とする。テストは `scripts/test-merge-qa.py`
    - `scripts/merge-versions.py` - バージョンアップの版（`docs/v<n>/`。v2 以降は差分だけ）を重ねて、ある版の時点の全体を作る
      （#261。決まりは `references/versions.md`。**印 `.merged-versions` の無い出力先は消さない**。
      **正本のディレクトリの名前（既定 `docs`。正本の `CLAUDE.md` の `正本のディレクトリ: <名前>`）を読む `canon_dir` もここに 1 つだけ置き、正本のディレクトリを自分で決めるスクリプトはそれを読む**——#1620。
      dev-loop の `check-spec-writeback.py` だけが写しを持ち、`scripts/test-canon-dir.py` が突き合わせる。**spec-loop の記録と道具のフォルダ（`spec-review/`・`reviews/`・`mock-review/`・`scaffold/`・`hooks/`）の置き場所を読む `spec_loop_dir`（正本の `CLAUDE.md` の `spec-loop の置き場所: <値>`。行が無ければ直下に旧のフォルダが在れば直下、無ければ `<正本のディレクトリ>/_spec-loop`。`--spec-loop-dir <根>` で出す）もここに 1 つだけ置き、置き場所を自分で決めるスクリプトはそれを読む**——#1945。dev-loop の `check-spec-writeback.py` だけが写しを持ち（`--spec-loop-dir`）、`scripts/test-spec-loop-dir.py` が突き合わせる。**行の単位で重ねる表は画面の表とデザインの表（`requirements/design/data/` の 5 つ。#1617）で、連鎖は親の種類ごと（`ROW_PARENTS`）。`ROW_TABLES` は画面の表だけのまま（古い screen-spec の生成器が全部を画面の表として回す）で、全部は `ALL_ROW_TABLES`**。
      `scaffold.py` と `check-signoff.py` もここの関数で重ね・版を見つける——写しを作らない。
      テストは `scripts/test-merge-versions.py`）
    - `scripts/diff-versions.py` - ある版が前の版から何を足し・変え・消したかを、**前の版の時点の全体との比較**で出す
      （#263。各スキルの差分モードの「差分」はこれで決まる。**同じ中身の置き直しは変更に数えない**。**Q&A は層で `Q&A` と `Q&A（内部）` に分けて出す**（#344）。重ねるのは
      `merge-versions.py` の `merge`——写しを作らない。`build-proposal.py` も v2 以降の「前の版からの変更」の節をこの関数で作る。
      テストは `scripts/test-diff-versions.py`）
    - `templates/mkdocs/` - 正本リポジトリを MkDocs で閲覧するための雛形（#266。本文の `Q-008` を Q&A 表へのリンクにするのもフック（#324）。**フックは正本リポジトリへ写されて
      単独で動くので、Q&A の列名の写しを持つ**——`scripts/test-init-mkdocs.py` が `check-qa-csv.py` と突き合わせる。
      雛形の `gitignore` は写すときに `.gitignore` になる——プラグインの中で本物として効かないように）
    - `scripts/init-mkdocs.py` - 雛形を正本リポジトリへ写す（いつ何を写すかは `references/tree.md` の「ドキュメントのツール」を正とする。
      **`--hook` はほかのプラグインのフックを `hooks/spec_loop_plugins/` に登録する口**（#1098。雛形のフックが MkDocs のイベントを渡す。**`mkdocs.yml` を書き換えず、在れば変えない**）。
      テストは `scripts/test-init-mkdocs.py`）
    - `scripts/check-frozen.py` - リリースした版（`release-v<n>`）の `docs/v<n>/` が直されていないかの確かめ
      （#262。**正本リポジトリの CI で使う**。タグの時点に版が無ければ 2。テストは `scripts/test-check-frozen.py`）
    - `scripts/autopilot-ledger.py` - autopilot（#789）の**台帳**（phase・周・段・commit と、状態を表す 1 欄 `status`）を
      メインの作業ツリーの `.claude/plans/spec-autopilot-v<版>.json` に読み書きする（#848。`status` は止まった・済んだを終了コードで返し、
      `progress` は進捗の欄だけを出す——時刻や理由の書き換えを前進と読まない（#790）。**メインの作業ツリーの決め方は dev-loop の `ledger.py` の写し**で、
      テストが突き合わせる。書式と守る／守らないは docstring を正とする。テストは `scripts/test-autopilot-ledger.py`）
    - `skills/autopilot/` - autopilot の**入口**（#849。`/spec-loop:autopilot <版> [--lines]`）。1 回の起動で台帳の次の 1 単位（仕様レビューの周の 1 段か feasibility の 1 回）だけを進める。
      **`AskUserQuestion` は台帳が無いときの起動時の確認でだけ使い**、各起動は線に従う。**`stopped`・`done` なら何もせず台帳も書き換えない**。素のスキルとして張れないのは同上
    - `scripts/autopilot-check.py` - autopilot の**線の検査**（項目と値の一覧はここが正）と、線から決まる周で使う操作の**権限の点検**（#849）。
      **入口がしない操作（`git tag`・`git push --tags`・`gh issue create`・`scaffold.py`）を settings が拒むか（deny か）も点検し、deny・ask に当たらずに allow に当たれば要対処にする**（#1046）。
      **設定の層と許可の判定は dev-loop の `check-unattended-env.py` の写し**で、テストが突き合わせる。**`settings` は点検と同じ一覧（`ops`）から外側のループの `claude -p` に渡す settings（allow と deny）を作り、正本の `CLAUDE.md` の検査器の呼び方（`TLC の呼び方:`・`Alloy の呼び方:`）も周で使う操作に入れる**（#1944）。守る／守らないは docstring を正とする。テストは `scripts/test-autopilot-check.py`——**spec-review・feasibility・autopilot の本文と判定役の定義が名指すスクリプト（ほかのプラグインのものも——screen-spec の `check-screens.py`・`build-mock.py`。#1953）が点検の一覧にあることと、線の 24 通りで作った settings が点検で 0 になることも見る**）
    - `scripts/autopilot-start.py` - autopilot の**外側のループの起動口**（#1944。版を含まない `spec-loop-autopilot` を `--install-launcher` で置ける）。台帳と線を見て、起動のたびに settings を作り直して `check --flag-settings` で点検し（要対処なら起こさない）、
      **長期トークンは dev-loop の `launch-with-long-token.sh` を写さずにキャッシュのいちばん新しい版から使い**（無ければ `--no-long-token` のほかは止まる）、その `--check` が通ったときだけ `autopilot-loop.py` を起こす。`stopped` は `--resume` で、点検の後だけ戻す。**`--switch`（#1982）は別のアカウントに替えて起こし直す——ループが動いていれば止めずに 7、張ってある保険は `--account` だけ替えて張り直し、`stopped` は点検の後に戻す**（手順の原本は `docs/usage/switch-account.md`）。**起動（初回・素の起動・`--resume`）はループを起こす前に保険を既定で張り（起動の引数を引き継ぐ。置いた起動口が無ければ台帳を戻さず起こさずに 3）、`--no-timer` で張らず張ってあれば外す——`--switch` は張られていなければ、前のループの記録（`-run.json` の `no_timer`）が `--no-timer` でない限り張る**（#2050）。
      **ループはロック（台帳の隣の `-run.lock`）を持った子として走らせ、同じリポジトリと版で 2 本目を起こさず、終わりを `-run.json` に残す。再開の保険（OS のジョブ。macOS は launchd・Linux は cron）を `--timer-install`・`--timer-remove`・`--timer-status` で張り・外し・見て、ジョブが打つ `--tick` は台帳が `running` で前のループが自分で止まっていない（落ちた・中断・シグナル。11 は `--restart-on-cost` のとき）ときだけ切り離して起こし、`done`・`stopped` では保険を外す**（#1948。台帳の `timer` に張った・外したことを書く）。守る／守らないは docstring を正とする。テストは `scripts/test-autopilot-start.py`）
    - `skills/formal-baseline/` - **レビューをせずに、今の仕様から形式検査のモデルを組んで `spec/formal/<対象>/` に基準として残す**入口（#1031。`/spec-loop:formal-baseline`）。
      Formal Checker だけを別ティアで呼び、渡し方と残し方は spec-review の手順 3 を指す（写さない）。**作業中の版がリリース済みなら書かず、反例が出たらモデルを残して振り分けずに止まる**。
      記録の表に `モデルの保存` の行（実行の行ではない）を足す。素のスキルとして張れないのは同上
    - `scripts/formal-baseline.py` - 形式検査のモデルを**書いてよい版を決め**（`target`。作業中の版がリリース済みなら 3）、**残したモデルの形を確かめる**（`check`。記録の項目・値と、
      **一覧に無いファイル（検査器の作業ファイル・出力・前の残り）**を見る。spec-review の「モデルを残す」も呼ぶ）、**写し終えた Formal Checker の `$TMPDIR` のモデルのディレクトリを消す**（`cleanup`。**報告のパスを信じず、一時ディレクトリの実体の下のディレクトリだけを消し、外・symlink・リポジトリや `HOME` を含むものは消さずに名指しする**——#1601。**ただし正本の根の `build/` の直下の `formal-` で始まるディレクトリ（判定役が `$TMPDIR` に書けないときの置き場所）は、追跡されたファイルを含まなければ消し、`--build` でそれを全部掃く**——#1981。**`--build` では、掃く `build/formal-*` の中の子として渡したパスを引数の検査から外して掃きに任せる**——#2012）（#1031。版の見つけ方は `merge-versions.py`、凍結は `check-frozen.py` を読み込む——写さない。
      記録の項目は `references/tree.md` の写しで、テストが突き合わせる。**記録の `実装の対応`・`対応を確かめたコミット`（任意の 2 行。#1178）の形も見る——dev-loop の `formal-sync.py` は `parse_mapping` を読み込む**。**記録の `環境の仮定`（任意。`` `<種類>` <1 文> `` の並びか `なし`。#1951）の形も見る**。**記録の `性質`（名前・仕様の `ファイル:行`・1 文。#1949）の形と根拠の行と、TLC の本体の `.cfg` が検査する性質と同じ名前であること、`到達の確かめのファイル` をほかの一覧と重ねないことも見る**（移行は `references/tree.md` の「性質と性質ごとの陽性対照」）。**記録の `検査の重さ`（任意。#1903）があれば、TLC の本体と陽性対照の書き漏れと、経過時間が走らせ直しの既定の上限（`check-formal-rerun.py` の `TIMEOUT`。読み込む——写さない）の半分を超える回を名指して止まる**。守る／守らないは docstring を正とする。テストは `scripts/test-formal-baseline.py`）
    - `scripts/check-tlc.py` - **TLC が正本の `CLAUDE.md` に書いた呼び方で使えるか**を、小さいモデル 2 つ（通るもの・わざと違反するもの）を検査させて確かめる（#912。
      **TLC は既定で必須の前提**で、書く行（`TLC の呼び方:`・外す宣言 `業務フローの形式検査: しない`）の原本はここの docstring。**`command -v` では探さない**。
      spec-review の手順 3 が呼び、autopilot は起動時の点検（`autopilot-check.py check` が読み込む）と Formal Checker を起こす段の始め（`--autopilot`。`commit` の段と feasibility では確かめない）で使う。テストは `scripts/test-check-tlc.py`）
    - `scripts/tlc-trace.py` - **TLC の反例の JSON（`-dumpTrace json`）と、人が書く対応表から、spec-ir のトレースのケース（`calls`・`steps` と期待）を作る**（#1020。
      **段は行為の名前と呼び出しの引数だけで決め、状態（`pc`）の差から推さない**。表に無い行為・呼び出しを決められない行為・繰り返しのある反例（活性の違反）は止める。
      `-dumpTrace` は任意（TLC 2.19（v1.7.4）は持たず、v1.8.0 は持つ）。Formal Checker が反例の段の並びを出すのに使う。対応表の形と守る／守らないは docstring を正とする。テストは `scripts/test-tlc-trace.py`）
    - `scripts/decision-table.py` - **決定表の入力の分け方（boolean は 2 値・enum は全部・integer は境の両側）と、全組み合わせの抜け・矛盾・上限（256 件。超えたら間引かずに 1）の原本**（#1898）。
      `scaffold.py` が読み込んで機能の `tables` から全組み合わせの Red テストを作り（写さない）、Formal Checker は決定表の総当たりにこの分け方（CLI）を使う。**読むだけ**。
      **権限・ロール（Alloy）は実装と照らさない**（理由と実装の側の手段は `references/tree.md` の「権限・ロールは実装と照らさない」）。表の形は `references/spec-ir.md` の「決定表のケース」、守る／守らないは docstring を正とする。テストは `scripts/test-decision-table.py`（scaffold の経路は `scripts/test-scaffold.py`））
    - `scripts/check-alloy.py` - **Alloy が正本の `CLAUDE.md` に書いた呼び方（`Alloy の呼び方:`。`exec` まで含めた形）で使えるか**を、小さいモデル 2 つ（到達でき反例の出ないもの・わざと反例の出るもの）を CLI で検査させて確かめる（#922。
      **Alloy は必須ではなく、spec-review の手順 3 が権限・ロールを対象に選んだときに呼ぶ**。**引数なし・`gui` の形は GUI を開くので、`exec` の無い・`gui` の在る呼び方は走らせずに 4**。
      **`command -v` では探さない**。宣言の読み方は `check-tlc.py` の `scan_declarations` を読み込む（写さない）。守る／守らないは docstring を正とする。テストは `scripts/test-check-alloy.py`）
    - `scripts/autopilot-loop.py` - autopilot を `claude -p` で**外から繰り返し起動するループ**（#850）。台帳の `status` が `running` のときだけ起こし、
      `progress` で前進を比べ、前進なしが続く・起動の上限・**同じ状態での起動の上限**（段の行き来）・`claude` の失敗・費用の合計の上限（`--max-total-usd`。#992）で止まって通知する。
      **使用量の上限は出力から読み、解除の時刻まで待って再開する**（本物の `claude` の上限の出力の形は測っていない）。長期トークンは `--claude` に起動口を渡す。**起こす `claude` の環境に `SPEC_LOOP_TLC_CACHE_DEFAULT=1` を置く（利用者の値は残す。#1980）**。
      **cruise の `outer-loop.py` の写しの関数（`notify`・`stop_child`・`cost_of`・`read_cost`、使用量の上限の読み方の `pause`・`epoch`・`shown`・`read_limit` と定数——#1872）と、窓の `--autocompact-window`（#1167）の写し（`child-cycle.py` の `parse_window` など）はテストが突き合わせる**。守る／守らないは docstring を正とする。テストは `scripts/test-autopilot-loop.py`
  - `screen-spec/` - 画面設計書を spec-loop とは別に持つプラグイン（#1081。**spec-loop の決まりに従い、spec-loop は screen-spec に依存しない**。
    いまは表の検査と、スキル `init`・`add` と雛形と、UI モックの生成器（差分の印とレビュー会の進め方——#1096）と、profile `web-spa`（#1094）と、MkDocs のフック（#1098）まで）
    - `references/` - **表の形の原本**（画面・項目・遷移の 3 つの CSV の列と決まった値・案件ごとの設定（`settings.csv`）・`init` と `add`（採番）・検査と終了コードは `tables.md`、
      散文の仕様書の節・雛形・書き方・レビュー観点・共通仕様は `prose.md`、実現方式の profile（列・節と小見出し・方式が未定のとき・誰が決めるか）は `profiles.md`、
      対応する spec-loop の版の範囲と spec-loop の見つけ方は `spec-loop.md`、UI モックの生成器の決まりは `mock.md`、画面の入力と API の入力を照らす調べる道具の決まりは `input-contract.md`）
    - `profiles/` - profile ごとの雛形（`web-spa/`。仕様書の末尾の節と共通仕様の節。**`init` が案件の雛形と共通仕様の末尾に足す**）。
      **profile の列は表の見出し行に入るので、profile は表を置く最初の版で決める**（見出し行は版の間で変えない——#1105）
    - `skills/init/`・`skills/add/` - 画面設計書を始める・画面を 1 つ足すスキル（#1093。`/screen-spec:init`・`/screen-spec:add`）。**書き込みは同梱のスクリプトがし、スキルは値を利用者と決めるだけ**。
      **Q&A 表を書かず、番号を振らない**。共有の `references/` と `scripts/` を `../../` で指すので、**素のスキルとしては張れない**
    - `templates/` - 仕様書（`spec.md`。表で持つ節は表を出す印だけ）・共通仕様（`common.md`）・ワイヤーフレーム（`wireframe.xml`）の雛形。
      **ワイヤーフレームの雛形の拡張子を `.drawio` にしない**——`check-diagram-freshness.py` が `diagrams/` の外の `.drawio` を止める
    - `scripts/write-screens.py` - `init`・`add` のスキルが呼ぶ書き込み（#1093。`hint`・`init`・`add`）。作業中の版の `requirements/screens/` に表と雛形を置き、
      **画面ID をどの版の生の表の鍵とも重ねずに採番する**。`check-screens.py` を読み込み、spec-loop の見つけ方・版の範囲・表の列を共有する（写さない）。
      **書けないときは 1 つも書かない**。**`init` の `--profile` と `--external` を両方省くと、基盤の profile（platform-spec の `shared/platform/settings.csv`）の画面の層の `重ねる先` が初期値になる——platform-spec は読み込まず、設定の置き場所と項目名は写し**（#1460。決められなければ 4 で止まる）。守る／守らないは docstring を正とする。テストは `scripts/test-write-screens.py`
    - `scripts/check-screens.py` - 画面の表と散文の仕様書を、**spec-loop の重ね方（`merge-versions.py` の `merge`）で重ねた全体**に当てる検査（#1092。
      表どうし・入口から辿れること・遷移の無いボタン・Q&A の根拠・成果物の表への参照・未決定の印・散文の節）。**spec-loop の決まりは写さずに読み込み**（Q&A の番号の形・未決定の印・成果物の表の置き場所も）、
      **検査の前に spec-loop の版が対応の範囲かを確かめて、外なら 4 で止まる**。**ファイルを書かず、Q&A の番号を振らない**（起票の候補を出すだけ）。
      **`settings.csv` が外部の profile を名指したときだけ、spec-loop の `external-profile.py` を読み込んで画面の層を `web-spa` などの上に重ね、語彙・種別の既定・足す列を見る——読めない・`重ねる先` が食い違う・既定がその列に書けない値（同じ列の語彙・core の決まった値の外。#1571）・`種別`・`ステータス` の語彙が決まった値と 1 つも重ならない（#1581）なら 4**（#1458。決まりの原本は `references/profiles.md` の「外部の profile」）。
      **画面の層の種類 `答え` の行（既定の答え）は、`web-spa` の「誰が決めるか」で共有（推奨とリンクつき）・内部の起票の候補に分けて出す——番号を振らず、Q&A 表の `質問` に行の ID があれば出さない**（#1459）。
      **外部の profile とデザインシステムを両方名指した案件では、外部の profile の任意の層 `デザインシステム`（範囲は `release-v<n>` の n）・`部品の対応` を照らし、外れれば 4、合えばデザインシステムのパターンを利用者が決める部分の既定の答えにする**（#1612。原本は `references/design-system.md` の「UI プロファイルとの組み合わせ」）。
      **`settings.csv` の `デザインシステム` の行（`<持ち主>/<リポジトリ> <名前> <タグ>`）が名指したときだけ、索引の層 `部品` を同じ `external-profile.py` で読み（design-system のスクリプトは読み込まない）、`screen-items.csv` の最後の列 `部品` の値を層の `ID` か `名前` に照らす——読めなければ 4、タグが `release-v<n>` でなければ警告**（#1606。決まりの原本は `references/design-system.md`）。
      **`add`・モック・MkDocs は、外部の profile かデザインシステムを名指した案件の見出し行の足した列を、それらを読まずに受け付ける（`header_accepts`）**。
      **種類 `ボタン` の `エラーメッセージ`（押した操作が失敗したときのエラー。モックの失敗の分岐——#1815）は違反にしない**（列の意味の原本は `references/tables.md`）。
      **`settings.csv` の外枠の行（#1810）は `frame_setting` で読み（モックも同じこれで読む）、形の誤りを違反に、外枠を描く画面に欠けた外枠の項目（`frame_menu` の並び）を警告に出す——止めない**。
      **項目の表の任意の列 `入力の形`・`選択肢`（#1811。core の列の直後に組で置く——`core_columns`）を見て、語彙の外の入力の形・入力でない項目に書いた値・選択肢の空の要素と重なり・選択肢に無い `例` を違反に、ラジオボタン・選択で選択肢が空を 3 に数える**（列の原本は `references/tables.md` の「入力の形と選択肢」）。
      **遷移の表の任意の列 `出すまとまり`（#1812。core の列の直後——`OPTIONAL_COLUMNS`）を見て、遷移元と遷移先が違う遷移・ボタンでない `きっかけ`・遷移元の画面に無いまとまり・きっかけのボタンを含むまとまり・空の要素と重なりを違反に数える**（列の原本は `references/tables.md` の「押すと出すまとまり」）。
      **項目の表の任意の列 `出す利用者`（#1813。入力の形・選択肢の組の後ろ——任意の列の組 `OPTIONAL_GROUPS` は組ごとに置いても置かなくてもよい）を、spec-loop の権限一覧（`roles.csv`）の見出しのロールに照らし（`role_matrix`——モックも読む）、一覧に無い利用者・権限一覧が無いのに書いた利用者・空の要素と重なりを違反に数える**（列の原本は `references/tables.md` の「出す利用者」）。
      守る／守らないは docstring を正とする。テストは `scripts/test-check-screens.py`・`scripts/test-build-mock-frame.py`）
    - `scripts/build-mock.py` - 画面の表から **UI モック（HTML 1 枚）を生成する**（#1095。`check-screens.py` を読み込み、同じ重ね方の表から `<docs の親>/build/mock/v<n>/index.html` を書く——commit しない）。
      **外を読まず**、表は許可した列だけを JSON で埋め込み、**どのセルからも内部の層の番号（`D-`）を外す**。描き方の差し替えは版の外の `screen-spec/renderers/<画面ID>.js` で、
      **版の中に `renderers` のディレクトリが在れば止める**。版・表の出どころ・生成器の版・描き方のファイルのコミットを書き込む。**表の検査の結果に依らず作る**。
      前の版から（spec-loop の `diff-versions.py` を読み込む）・基準の時点（`--since`。一時ディレクトリに取り出して重ねる）から変えた画面・項目・遷移に印と根拠の Q&A の番号を付け、
      レビュー会の進め方（今回の会の質問 → 画面）・未回答の注記を出し、画面に掛かる回答の未反映を警告する（#1096）。
      **案件がデザインシステムを名指していれば、その描画キット（索引の層 `参照` の `kit-css`・`kit-js`）を手元の clone のタグの時点から読んで埋め込み、`部品` のある項目をその部品の描き方で、
      無い項目を種類の部品の見た目（トークン）で描き、見出しの注記に見た目の出どころを出す——読めなければ書かずに 4。design-system のスクリプトは読み込まない。名指さない案件のモックは前と同じバイト**（#1614）。
      **説明の開閉（既定は `settings.csv` の `説明の既定`。値の読み方と違反は `check-screens.py` の `explain_setting`）・画面だけの表示（`?view=app`）・`#stage` の外の遷移の分岐の欄を持つ**（#1807。決まりは `references/mock.md` の「画面本体と説明を分けて見る」）。
      **版の外の見本のデータ（`screen-spec/samples/` の CSV。架空で仕様ではない）を埋め込み、一覧に複数の行を描いて押した行で行き先の中身を出し分ける——見本を置かない案件のモックは前と同じバイト**（#1814。決まりは `references/mock.md` の「見本のデータ」）。
      決まりの原本は `references/mock.md`、守る／守らないは docstring を正とする。**種類 `ボタン` の `エラーメッセージ` を失敗の分岐にし、押すと `#stage` の外の欄に遷移と失敗を並べ、失敗を選ぶと画面を移さずにボタンの直後にエラーを出す——失敗を持たない案件のモックは前と同じバイト**（#1815。決まりは `references/mock.md` の「失敗の分岐（#1815）」）。
      **`settings.csv` の外枠の行（読み方は `check-screens.py` の `frame_setting`、メニューの並びは `frame_menu`）で、外枠のまとまりを左のサイドメニューにどの画面でも同じ並びで描き、いまの画面の項目を選択中にし、主ボタン・中央のカード・製品の画面の注記を描く——設定を置かない案件のモックは前と同じバイト**（#1810。決まりは `references/mock.md` の「外枠（#1810）」）。
      **レビュー会の進め方の推奨の印 `（推奨）` は、下位の選択肢を持つ推奨の選択肢では親の文の直後・下位の括弧の前に置く——見分け方は spec-loop の `qa-to-pptx.py` の `marked_option` を読み込み（JS に写さない）、印の位置が末尾でない選択肢の無い案件のモックは前と同じバイト。`marked_option` の無い spec-loop では末尾に付けて警告する**（#2072。決まりは `references/mock.md` の「レビュー会の進め方」）。
      **項目の表の `入力の形` が `ラジオボタン`・`選択` の入力の項目を、`選択肢` のラジオボタンの組・選択（`<select>`）で描き、選んだ値を入力の値にする——列を持たない案件・列が空の案件のモックは前と同じバイト**（#1811。決まりは `references/mock.md` の「入力の形（#1811）」）。
      **遷移の表の `出すまとまり`（遷移元と遷移先が同じ遷移）が名指すまとまりを、そのボタンを押すまで隠し、ほかの画面に移ると（戻っても）また隠す——列を持たない案件・列が空の案件のモックは前と同じバイト**（#1812。決まりは `references/mock.md` の「押すと出すまとまり（#1812）」）。
      **道具の帯の「見ている利用者」で権限一覧（spec-loop の `roles.csv`。読み方は `check-screens.py` の `role_matrix`）のロールを選ぶと `?viewer=<ロール>` で開き直し、項目の `出す利用者` がそのロールを挙げない項目・`操作` がそのロールに `不可` の遷移を表から外して描く——隠すものの無い案件のモックは前と同じバイト**（#1813。決まりは `references/mock.md` の「見ている利用者（#1813）」）。**見本のデータの一覧からも、隠した一覧の列と同じ名前の列を見出しと値ごと外す（1 列目が外れる一覧は行ごとの見本を使わない）——外す列の無い案件のモックは前と同じバイト**（#1847）。
      テストは `scripts/test-build-mock.py`・`scripts/test-build-mock-design.py`・`scripts/test-build-mock-samples.py`・`scripts/test-build-mock-failures.py`・`scripts/test-build-mock-frame.py`・`scripts/test-build-mock-inputs.py`・`scripts/test-build-mock-reveal.py`・`scripts/test-build-mock-viewer.py`・`scripts/test-build-mock-agenda.py`）
    - `scripts/mkdocs-pages.py`・`templates/mkdocs/screen_spec_pages.py` - **MkDocs のフック**（#1098）。正本に登録するのは薄いフック（screen-spec を環境変数 `SCREEN_SPEC_PLUGIN` か
      プラグインの記録から探して本体に渡すだけ）で、**`write-screens.py mkdocs` が spec-loop の `init-mkdocs.py --hook` で登録する（`mkdocs.yml` を書き換えない）**。
      本体は画面の表の行を仕様書の「表で持つ」節に表として出し（共有の層だけ・未決定のセルに `⚠️` の飾り）、ビルドのときに版ごとのモックを `build-mock.py` の `build` で作って（**基準の時点（`--since`）は渡さない**——サイトのモックに前回の会からの印は付かない）
      `build/mkdocs/mock/v<n>/`（`build-mock.py` の出力の `build/mock/` と分ける）に書いてサイトの `mock/v<n>/index.html` に置き、spec-loop の口（`spec_loop_mocks`）で `docs/mocks.md` の版ごとの節に載せる。**見つからなければ警告と注意書き（黙って空にしない）**。
      決まりの原本は `references/mkdocs.md`、守る／守らないは docstring を正とする。テストは `scripts/test-screen-spec-pages.py`）
    - `scripts/check-design-diff.py` - **案件が名指すデザインシステムの 2 つのタグ（設定のタグか `--old` と、`--new` か手元の clone の最新の `release-v<n>`）を比べ、項目の `部品` と Q&A 表の `質問` が指す部品・パターン・規則の行の変わった・消えた・リンクの切れたを起票の候補に出す**（#1608。
      **番号を振らない。読むだけ**。設定と表の読み方・spec-loop の見つけ方は `check-screens.py`、タグの読み出し・層・リンクは spec-loop の `external-profile.py` を読み込む——写さない。design-system のスクリプトは読み込まない。
      決まりの原本は `references/design-system.md` の「版を上げたとき」、守る／守らないは docstring を正とする。テストは `scripts/test-check-design-diff.py`）
    - `scripts/survey-input-contract.py` - **画面の入力の項目と、その画面が呼ぶ入口（中間表現の `operation`）の入力を照らし、食い違いと対応の引けない箇所を件数と種類で出す調べる道具**（#1596。
      **関門ではない**——件数に依らず 0。関門の置き場所と対応の持たせ方は、案件の正本に当てた結果を見てから決める）。画面と項目の対応は正本の外に置く対応の CSV（`--map`）で渡せ、無ければ `機能` の列と名前の一致で引く。
      **既定の出力は件数と種類だけ（名前・ID・パスを出さない）**、`--detail` で ID とパス。読むだけ。`check-screens.py` を読み込む（写さない）。
      決まりの原本は `references/input-contract.md`、守る／守らないは docstring を正とする。テストは `scripts/test-survey-input-contract.py`）
  - `platform-spec/` - spec-loop の基盤要件（`shared/infra.csv`）を、組織の開発ガイドのような外部の設計パターン（profile）とつなぐプラグイン（#1312。**spec-loop は platform-spec に依存しない**——
    置かなければ今の `infra.csv` と `check-infra-csv.py` のまま動く。いまは基盤の層の形と照合（#1456）と、版の差分の候補（#1457）と、アーキテクチャと開発の進め方の層を使う側に渡す形にして出す口（#1558）まで。スキルはまだ持たない）
    - `references/` - **決まりの原本**（基盤の層の表の形・形式の版の範囲・案件の設定（版の中の `shared/platform/settings.csv`）・`profile の行` の書き方・照合は `infra-profile.md`、
      spec-loop との境目・対応する spec-loop の版・spec-loop の見つけ方は `spec-loop.md`、アーキテクチャと開発の進め方の層の形・語彙・層ごとの持ち物（platform-spec か使う側か）・出すものの形は `layers.md`）。profile の置き場所と読み方は spec-loop の `references/external-profile.md` を正とし、写さない
    - `scripts/check-infra-profile.py` - 案件の `infra.csv` の末尾の任意の列 `profile の行` が、案件の設定のタグの時点の基盤の層に在るかを照らし、無い ID（別のタグにだけ在る ID も）を名指しする（#1456。
      **spec-loop の重ね方（`merge-versions.py`）・列の名前（`check-infra-csv.py` の `PROFILE_COLUMN`）・外部の profile の読み方（`external-profile.py`）を読み込む——写さない**。読むだけ。
      spec-loop の見つけ方は screen-spec と同じ順の写し（platform-spec は screen-spec に依存しない）。案件の設定の任意の項目 `確かめたタグ`（#1457）も受ける。守る／守らないは docstring を正とする。テストは `scripts/test-check-infra-profile.py`）
    - `scripts/check-profile-diff.py` - 案件の設定のタグと profile の新しい版（`--new` か、手元の clone のタグのうち profile を持つものの中で版の順が最も後ろのもの）を比べ、
      `profile の行` が指す行のうち変わった・消えた・リンクの切れた行を、共有の Q&A 表に起票する候補（`起票の候補: `）として出す（#1457。**番号を振らない。読むだけ**。
      新しい版が `タグ`・`確かめたタグ` と同じなら比べない。設定の読み方と spec-loop の見つけ方は `check-infra-profile.py`、差分は spec-loop の `external-profile.py` を読み込む——写さない。
      spec-loop の `profile-gate.py` が子のプロセスで呼ぶ。決まりの原本は `references/infra-profile.md` の「版の差分と関門」、守る／守らないは docstring を正とする。テストは `scripts/test-check-profile-diff.py`）
    - `scripts/profile-layers.py` - 案件の設定のタグの時点の profile のアーキテクチャの層を spec-review の **Domain Checker の照合先の一覧**（`architecture`。読むコマンドに手元の clone のパスが入るので正本の版の外に置く）に、
      開発の進め方の層を **dev-loop の `.claude/dev-loop.md` の雛形**と正本の `CLAUDE.md` の `impl_module` の行（`dev-loop`。本文は写さず `<リポジトリ>@<タグ>:<パス>` で指し、手元のパスを書かない）にして標準出力に出す（#1558。**読むだけ。使う側は platform-spec を読み込まない**——
      雛形の読み方は dev-loop の `references/profile-template.md`）。設定の読み方と spec-loop の見つけ方は `check-infra-profile.py`、層の読み出しとリンクは spec-loop の `external-profile.py` を読み込む——写さない。
      決まりの原本は `references/layers.md`、守る／守らないは docstring を正とする。テストは `scripts/test-profile-layers.py`）
  - `design-system/` - デザインシステムを spec-loop の決め方（Q&A 表・レビュー会・承認・版）で作るプラグイン（#1613。親 #1609。**spec-loop の決まりに従い、spec-loop は design-system に依存しない**。
    デザインシステムは見た目と振る舞いのルールで、UI プロファイル（実装の方式。screen-spec の外部の profile）とは別の概念。**いまは設計の原本（`references/`）と、`init` のスキル・書き込み・機械の検査（#1618）と、生成物の生成器（#1619）と、レビューのスキル・判定役・レビューの記録の検査（#1621）と、ガイドのサイトに差し込むドキュメントの頁の生成器とフック（#1611）と、UI プロファイルへの引き渡しの Issue の本文の生成器と登録のスキル（#1622）までで、雛形のリポジトリはまだ持たない**——入れる順は `README.md` の「子の Issue」）
    - `references/` - **設計の原本**（spec-loop との境目・使う段と使わない段・spec-loop に要る口は `spec-loop.md`、ガイドのリポジトリ（世界観を説明する文書が、デザインシステム・UI プロファイル・基盤の profile を任意の構成要素として持つ）の木・5 つの表の列・profile と並べる形は `tree.md`、
      生成物（索引・DTCG のトークン・描画キット・ドキュメントのサイト）とコミットと鮮度は `outputs.md`、1 周・機械の検査・判定役・レビューの記録・レビューを抜ける条件・形式検査を使わないことは `review.md`、UI プロファイルへの引き渡しの Issue は `handoff.md`、feasibility を使わない正本で予算側のサインオフのタグが何に合意するか（その版の範囲と使う側に移す費用）は `spec-loop.md` の「予算側のタグ」）。spec-loop の決まりは写さず指す
    - `scripts/check-design-system.py` - **機械の検査**（#1618）——作業中の版までを spec-loop の重ね方（`merge-versions.py` の `merge`。**読み込む——写さない**）で重ねた全体の 5 つの表・設定・散文に当て、
      表の形・`根拠`・トークンの別名（行き先・循環・`種類`）と値の形（合成の型は DTCG と同じ鍵の JSON——#1619）・生成物に書けない名前（グループと重なる・CSS の名前が重なる——#1619）・モードの行（`<トークン>@<モード>`）・部品の仕様とパターンと規則の参照を違反（1）に、未決定の印と必須の欄の空を 3 にし、
      コントラスト比（`settings.csv` の `コントラスト比の基準`。モードごと）・`フォーカス`・`無効` の行・`キーボード操作`・`読み上げ` の空・使われない部品と部品の層のトークン・検査の名前を持たない `機械` の規則を起票の候補に出す。
      **作業中の版の判定役の指摘の表（ガイドのリポジトリの根の `design-review/v<n>-findings.csv`。#1621）の、`Q&A` の空いた候補の行も起票の候補に出し（起票する表と、番号をその行に書くことを添える——spec-loop の関門が写すので req-loop が読む）、番号のある行は Q&A 表に照らす**。
      **終了コードは screen-spec の `check-screens.py` と同じ形で、spec-loop の関門（`design-gate.py`）が子のプロセスで呼ぶ**。**ファイルを書かず、Q&A の番号を振らない**。
      定数は `references/tree.md`・`review.md`・`spec-loop.md` の写しで、screen-spec の語彙（項目の種類・`web-spa` の「誰が決めるか」）も写し（screen-spec を読み込まない）。守る／守らないは docstring を正とする。テストは `scripts/test-check-design-system.py`
    - `scripts/build-outputs.py` - **生成器**（#1619）——`check-design-system.py` を読み込んで先に当て（**違反（1）なら 1 つも書かない、未決定と必須の欄の空（3）だけなら作る**）、
      最新の版を重ねた全体から、ガイドのリポジトリの根に索引（`spec-profile/<名前>/`。spec-loop の外部の profile の形で、層 `部品`・`パターン`・`規則`・`参照`。`リンク` の版は散文はファイル・表は行を最後に置いた版——spec-loop の `list_files`・`read_rows` で読む）・
      DTCG 2025.10 のトークン（`tokens/<名前>.tokens.json` とモードごとのファイル）・描画キット（`kit/kit.css`・`kit/kit.js`。外を読まない・大域の名前は `DesignSystemKit` だけ）を作る。`--check` は書かずに比べる（古ければ 3）。
      **印 `spec-profile/<名前>/.design-system` の無い同じ名前のディレクトリ（中身あり）と、印に並んでいない同じ名前のファイルは上書きせずに 5 で止まる**。未決定のセルの出し方・決まりの原本は `references/outputs.md`、守る／守らないは docstring を正とする。テストは `scripts/test-build-outputs.py`
    - `scripts/build-site.py` - **ドキュメントの頁の生成器と MkDocs のフックの本体**（#1611）——`check-design-system.py` を読み込んで先に当て（違反（1）なら作らない）、最新の版を重ねた全体から、トークン・部品（`build-outputs.py` の `Builder` が作る描画キットで見本を描く）・パターン・規則・変更履歴（spec-loop の `diff-versions.py` の `compare`）・共有の Q&A・手で書く profile の層の表の頁をガイドのリポジトリの根の `build/design-system/`（印 `.design-system-site`。**印の無い中身のあるディレクトリなら 5 で書かない**）に作る。全部の頁の頭に版・作業中かリリース済みか・表の出どころ・生成器の版、最新の版で変えた行に印と根拠の Q&A の番号、未決定のセルに `⚠️`・未反映の行に `⚠️ 未反映`、`D-` を出さない。`--at <参照>` はその時点の木を `git archive` で一時ディレクトリに写して作る。**フックとしては、ガイドに写した薄いフック（`templates/mkdocs/design_system_pages.py`。ガイドの `mkdocs.yml` の `hooks:` に利用者が登録する——design-system は `mkdocs.yml` を書き換えない）から呼ばれ、サイトの `design-system/` に差し込み、`gh-deploy` では `DESIGN_SYSTEM_PAGES=public` のときだけ差し込み（既定は非公開）、ビルドの後に索引の各行のリンクがサイトの頁と見出しの id に当たるかを確かめて警告する**（GitHub の id と揃える）。決まりの原本は `references/outputs.md` の「ドキュメントのサイト」、守る／守らないは docstring を正とする。テストは `scripts/test-build-site.py`
    - `scripts/domain-rules.py` - **索引の層 `規則` を spec-review の Domain Checker の照合先の一覧にして出す**（#1605）——引数で名指したガイドのリポジトリ・デザインシステムの名前・タグ（`release-v<n>`）の時点の `spec-profile/<名前>/` の層 `規則`（形式の版 1 の `ID,要約,リンク,区分,対象`）を、`区分` の語彙の順の節に分けた Markdown にして標準出力に出す（行ごとに ID・対象・要約・本文の参照と、手元の clone のタグの時点を読むコマンド。platform-spec の `profile-layers.py architecture` と同じ形）。
      **どのデザインシステムを読むかは引数で受ける**（案件が名指す行の形は #1606）。clone の探し方・タグの読み出し・層の表・リンクの検査は spec-loop の `external-profile.py`、spec-loop の見つけ方は `check-design-system.py` を読み込む——写さない。**読むだけ**。切れたリンクの行は印を付けて残し 1、形に反する層は 4、層が無ければ 3。
      層の形の原本は `references/outputs.md` の「規則の層（#1605）」、守る／守らないは docstring を正とする。テストは `scripts/test-domain-rules.py`
    - `scripts/design-sources.py` - **索引の層 `参照` を、案件の `design/sources.csv` の `全体` の行の初期値にして出す**（#1607）——引数で名指したガイドのリポジトリ・デザインシステムの名前・タグの時点の層 `参照`（形式の版 1 の `ID,要約,リンク`）を、見出し `対象,参照,メモ` の CSV（`全体,<持ち主>/<リポジトリ>@<タグ>:<パス>,<要約>（デザインシステム <名前> の <ID>）`）にして標準出力に出す。**`--write` を付けたときだけ案件の根の直下の `design/sources.csv` を作り、根の直下か正本のディレクトリの下に既にあれば 1 つも書かずに 5（上書きしない）**。書く人の決まり（デザインの担当）は変えず、spec-loop・screen-spec はこれを呼ばない。clone の探し方・層の読み方は spec-loop の `external-profile.py`、正本のディレクトリの名前は `merge-versions.py`、参照の書き方は `domain-rules.py` を読み込む——写さない。切れたリンクは何も出さずに 1、形に反する層は 4、層が無い・行が無いは 3。層の形の原本は `references/outputs.md` の「参照の層（#1607）」、守る／守らないは docstring を正とする。テストは `scripts/test-design-sources.py`
    - `scripts/write-design.py` - `init` のスキルが呼ぶ書き込み（#1618。`hint`・`init`）——作業中の版の `requirements/design/` に設定（`名前`・`表示名`・`モード`）・5 つの表（見出し行だけ）・散文の雛形（`templates/principles.md`）を置く。
      **置き済み・版が無い・書けないときは 1 つも書かない**。表の列と設定は `check-design-system.py` を読み込む（写さない）。守る／守らないは docstring を正とする。テストは `scripts/test-write-design.py`
    - `scripts/check-design-review.py` - **レビューの記録の検査と抜ける条件**（#1621）——ガイドのリポジトリの根の `design-review/v<n>.csv`（実行の記録）・`v<n>-findings.csv`（指摘の表）の形を見て（`check`）、`check-design-system.py` を読み込んでいまの表に当て直し、抜ける条件（機械の検査が 0・最後の回で 3 つの判定役が報告し `確かめられない` が無い・候補が全部起票されて反映された）を判定する（`exit`。満たさない条件を全部出す）。**指摘が 0 件になるまで回すことは求めない**。列・判定役の名前・振り分けの値は `check-design-system.py` の定数を読み込む（写さない）。**ファイルを書かず、Q&A の番号を振らない**。spec-loop の指摘の表（`check-findings-csv.py`）は判定役と区分を決め打ちにしているので読み込まない。決まりの原本は `references/review.md`、守る／守らないは docstring を正とする。テストは `scripts/test-check-design-review.py`
    - `agents/` - **判定役 3 体**（#1621）——`state-checker`（状態とバリエーションの抜け・矛盾、パターンとの食い違い）・`accessibility-checker`（キーボード操作・読み上げ・フォーカス・動きを WCAG に照らし、コントラスト比の例外を見る）・`rule-checker`（`確かめ方` が `判定役` の規則と、社内規約・既存の製品との食い違い）。**書き込みツールを持たず `model` を書かない**——`check-plugin-versions.py` が全プラグインの `agents/` で見る
    - `skills/review/` - `/design-system:review`（#1621）。機械の検査を当て、判定役を名前空間つきの `subagent_type` と別のティアで呼び、指摘を振り分けてレビューの記録に足し、抜ける条件をスクリプトで確かめる。**表・散文・Q&A 表を書かず、番号を振らず、commit しない**。共有の `references/`・`scripts/`・`agents/` を `../../` で指すので、**素のスキルとしては張れない**
    - `scripts/handoff.py` - **UI プロファイルへの引き渡しの Issue の本文の生成器**（#1622）——ガイドのリポジトリの `release-v<n>` のタグの時点の木を `git archive` で写し（`build-site.py` の `extract` を読み込む）、前のリリース（`release-v<k>`（k < n）の最大。無ければ全部が追加）の版までを重ねた全体と比べ（spec-loop の `merge-versions.py`・`diff-versions.py` の `compare_maps` を読み込む——写さない）、変わった部品ごと（部品の仕様の行が指すトークンは**別名を解いた値**でモードごとに比べ、合成の型の中の別名もたどる）・トークンで 1 件・パターンごとに、印 `<!-- design-system-handoff: v1 -->` で始まる本文と一覧 `issues.json` を `build/design-system-handoff/release-v<n>/<UI プロファイルの名前 か _>/`（印 `.design-system-handoff`。`build/design-system/` は `build-site.py` が作り直すので使わない）に書く。規則だけの変更は 3 で書かない。`--ui-profile <リポジトリ> <名前> <タグ>` を渡せば、そのタグの時点の層 `デザインシステム`・`部品の対応`（screen-spec の `references/design-system.md` の写し。読むのは spec-loop の `external-profile.py`）を読み、対応の無い部品には対応を足す受入基準を先頭に置き、別のデザインシステムを名指すなら 4。**登録はしない**。表から来た文字列はコードスパンに入れ、`D-` を出さない。決まりの原本は `references/handoff.md`（複数の UI プロファイルは UI プロファイルごとに作る・dev-loop は印を読まない）、守る／守らないは docstring を正とする。テストは `scripts/test-handoff.py`
    - `skills/handoff/` - `/design-system:handoff <n>`（#1622）。名指す UI プロファイルを利用者と決めて上のスクリプトで本文を作り、一覧を見せて登録するかと登録先（UI プロファイルの実装のリポジトリ。ガイドのリポジトリではない）を `AskUserQuestion` で確かめてから `gh issue create` で登録する。**本文を手で直さない・タグを付けない・commit しない**。共有の `references/` と `scripts/` を `../../` で指すので、**素のスキルとしては張れない**
    - `templates/guide/` と `scripts/export-template.py` - **雛形のリポジトリの原本と、それを公開リポジトリに入れる形に写すスクリプト**（#1610）。原本はガイドの形（表の例・ガイドの文書の骨組み・検査だけをする CI `scripts/check-guide.py`）で、
      **リポジトリの中で効く名前（`.gitignore`・`.github`・`CLAUDE.md`）は別の名前で置き、写すときに直す**。**生成物（索引・トークン・描画キット）と MkDocs のフックは原本に置かず、写すときに作る**（置けば生成器が変わるたびに古くなる）。
      写した元（design-system・spec-loop の版とコミット）を README と CI の `ref` に書く——**プラグインに未コミットの変更があれば写さない**。**GitHub に何もしない**（公開リポジトリの作成・Template repository の設定・push は利用者。手順は `references/template.md` の「公開する」）。
      決まりの原本は `references/template.md`、守る／守らないは docstring を正とする。テストは `scripts/test-design-system-template.py`
    - `skills/init/` - `/design-system:init`（#1618）。置く値を利用者と決め、上のスクリプトで置いて検査が通ることを確かめる。**Q&A 表を書かず、番号を振らない**。共有の `references/` と `scripts/` を `../../` で指すので、**素のスキルとしては張れない**
    - `templates/` - 散文の雛形（`principles.md`。`init` が表示名を差し込んで置く）
- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `check-all.py` - **歯止めと回帰テストを全部回す入口**（**CI からは呼ばない**
    ——CI は各スクリプトを個別のステップとして呼ぶ。そのほうがどれが落ちたか UI に出る）。
    **中で並列に回す**（#430。既定は CPU の数、`--jobs 1` で直列。**並列で安全である前提と出力の順は docstring を正とする**）。
    **入力が前回の緑から変わっていない回帰テストは `CACHED` として回さない**（#1151。飛ばすかはハッシュで機械が決める。`--no-cache` で全部。
    **何を入力に数え、何を取りこぼすかは docstring を正とする**——取りこぼしの砦は、全部回す PR 側の CI。**差分が軽いパスだけの PR では重いジョブを飛ばす**——`ci-changes.py`。#1785）。
    **`--shard K/N` を受け CI が全シャードを回す回帰テスト（`THINNED`）は、既定で `--shard 1/4` を渡して変異を間引く**（#1556。`--all-mutants` で全部。
    全部の変異は PR 側の CI が当てる。**何を間引き、何が変わらないかは docstring を正とする**）
    - `check_all_trace/usercustomize.py` - 上のキャッシュが、回帰テストとその子の Python の読んだものを集める audit hook（#1151。
      **`check-all.py` が `PYTHONPATH` で差し込むだけで、手で読み込まない**。`sitecustomize` にしないのは Homebrew の Python が自前のものを持つから）
  - `check-plugin-versions.py` - カタログ構造と version 一致。**`agents/` の定義が許可リストで、
    読み取りと `Bash` 以外のツールと `model:` を持たないこと**も見る（#217）
  - `check-version-bump.py` - 中身を変えたのに version を上げていない差分（PR 限定）。
    **base の先端より版が下がった差分も落とす**（#253。比較は数値——`1.38.10` > `1.38.9`）
  - `test-check-version-bump.py` - 上の回帰テスト（変異テストを含む）
  - `check-description-sync.py` - description の同期漏れ（PR 限定）
  - `check-plan-scope.py` - 差分が計画ファイルの「変更範囲」に収まっているか（PR 限定）。**依存の申告（#996）も、プラグインの `check-deps-declared.py` の判定を読み込んで当てる**
  - `check-norm-markers.py` - `（必須）` が原本（**スキルのディレクトリ**＝
    `SKILL.md` ＋ `references/*.md`）の外に漏れていないか
  - `check-duplicate-counts.py` - **同じファイルの中で、同じ語句に違う数が付いていないか**
    （#138。**免除は `dup-counts-ok: <語句>` で語句を名指しさせる**）
  - `test-check-duplicate-counts.py` - 上の回帰テスト（変異テストを含む）。
    **`次の 6 つ` のような助詞を伴わない件数表現は収集しない**（#150。
    **広げる案は実データに当てて捨てた**——**何を守り何を守らないかは docstring を正とする**）
  - `check-bold-flanking.py` - **`plugins/` の Markdown の太字の `**` が、CommonMark（GitHub の描画）の flanking の規則で
    開け閉めできるか**（#525。決めた値は #537。手で直す周が 3 度続き、どの周も一部しか見つけていなかった）。
    **免除は行ごとの印 `bold-flanking-ok: <理由>` で名指しする。何を守り何を守らないかは docstring を正とする**
  - `test-check-bold-flanking.py` - 上の回帰テスト（変異テストを含む。試料は GitHub の描画で確かめた形）
  - `check-mutation-claims.py` - **散文で書かれた「この変異で赤になる」を機械で当てる**
    （#151。**`mutation-claim:` で始まる 1 行を主張の隣に置く**。
    **退避先に `.git` を持ち込まない**——worktree の `.git` は本体を指すファイルなので、
    素の `cp -R` では外に出ない。**「当てられなかった」は緑ではない**。
    **他の歯止めを子プロセスで回すので 1 本だけ重い**。
    **中で並列に当てる**（#431。退避先を作業者ごとに分ける。既定は CPU の数、`--jobs 1` で直列）。
    **何を守り何を守らないかは docstring を正とする**）
  - `test-check-mutation-claims.py` - 上の回帰テスト（変異テストを含む）
  - `check-skill-pointers.py` - **スキルの中の指し先**（`references/…` `prompts/…`
    `scripts/…`）が実在するか（#136。**`check-site-links.py` は絶対 URL しか見ない**）。
    **`../` で始まる指し先も見て、プラグインの外へ出たら落とす**（#216）。
    **散文の指し先（`下の「X」`・`` `references/x.md` の「X」 ``）の X も照合する**（#205）。
    **プラグイン直下の `agents/*.md` と `references/*.md` も見て、プラグインの根から解決する**（#332）
  - `test-check-skill-pointers.py` - 上の回帰テスト（変異テストを含む）
  - `check-plan-counts.py` - **計画ファイルの件数の行**（`- この周の起票: N 件`。dev-loop 手順 8）が
    集める側のパターンに当たる形で 1 本だけあり、入れ子の中に無いか（#384。**周の途中の計画ファイルも見る**
    ——PR の CI がマージ前の関門になる。**免除の条件と、何を守らないかは docstring を正とする**）
  - `test-check-plan-counts.py` - 上の回帰テスト（変異テストを含む）
  - `check-site-links.py` - 公開サイトへの絶対リンクが解決するか
    （`plugins/` だけでなく `CLAUDE.md` や `scripts/` も見る。**範囲の限界は docstring を正とする**）
  - `check-diagram-freshness.py` - drawio を編集して書き出しを更新していない乖離
  - `export-diagrams.py` - drawio の書き出しと `diagrams/exports.json` の更新（**CI からは呼ばない**）
  - `token-metrics.py` - ローカルのトランスクリプトからトークン使用量を集計（**CI からは呼ばない**
    ——入力が `~/.claude/projects/` にあり、リポジトリの外で利用者ごとに違う）
  - `diagram_manifest.py` - 上の 2 本が共有する指紋の式と収集規則（**実行しない**。
    式が 2 箇所にあると片方だけ緑になるので 1 箇所に置く）
  - `skill-metrics.py` - `SKILL.md` の節構造を測り、設計ドキュメント §8.2 の
    生成ブロックに書き込む（`--check` で検査のみ）
  - `markdown_fences.py` - コードフェンスの除去と閉じ忘れの検出（**実行しない**。
    `check-plugin-versions.py` と `skill-metrics.py` が共有する。
    式が 2 箇所にあると片方だけ緑になるので 1 箇所に置く）
  - `site_links.py` - 絶対リンクの収集とアンカーの解決（**実行しない**。
    `check-plugin-versions.py` と `check-site-links.py` が共有する。同上）
  - `test-check-norm-markers.py` - 必須マーカー検査の回帰テスト（変異テストを含む）
  - `test-token-metrics.py` - 集計の回帰テスト（変異テストを含む。**本体は CI から呼ばないが
    テストは回す**——`test-export-diagrams.py` と同じ形）
  - `test-check-site-links.py` - リンク検査の回帰テスト（変異テストを含む）
  - `link-skills.sh` - スキルを `~/.claude/skills` へ素のスキルとして symlink する（bare 呼び出し用）
  - `test-check-all.py` - **収録漏れ**（`scripts/` に検査を足して登録し忘れた。**無条件のジョブの `--shard K/N` の行が 1..N を覆う形は全部を回したに数える**——#1475。`full_runs` の docstring を正とする）と
    集約の検査。**CI のステップをコメントアウトしても素通しだったのを直した**（#155。
    **「そもそも無い」と「コメントアウト」を分けて報告するが、
    分けられる条件があり、外れると前者に出る**——**条件は docstring を正とする**）。
    **変異テストを含む**（**何を守り何を守らないかは docstring を正とする**。**`MUTANTS` の観測は最初に破れた表明で止める**——#1560。本体そのままの契約は全部を回す）。
    **ジョブ単位の `if:`・`needs:` は赤だが、決まった形の skip（`needs: changes` と `if: needs.changes.outputs.skip != 'true'`。同じ `jobs:` に無条件の `changes` ジョブが `ci-changes.py` を走らせる）だけは無条件に数える**（#1785。`gated_runs` の docstring を正とする）
  - `ci-changes.py` - **CI の差分から、重いジョブを飛ばしてよいか（`skip`）を決める分類器**（#1785。`plugins.yml` の `changes` ジョブが走らせる）。
    **葉のプラグイン（orca・cmux・workspace-setup）・カタログ・`docs/`・`test-tab-match.py` だけの PR で `skip=true`**、表に無いパス・main への push・分類できない差分は全部回す。
    **`audit` は手元の `check-all.py` のトレースの記録で、条件つきのジョブのテストが軽いパスを読んでいないかを見る（CI からは呼ばない）**。規則と守る／守らないは docstring を正とする
  - `test-ci-changes.py` - 上の回帰テスト（変異テストを含む。本体は一時の git リポジトリに写して走らせる）。
    **実リポジトリの条件つきのジョブのスクリプトのソースに、`LIGHT` から作った軽いパスの名前が無いこと**（`test-tab-match.py` を戻す・軽いパスに重いプラグインを足す陽性対照つき）と、出力の名前が `test-check-all.py` の決まった形・`plugins.yml` の条件と一致することも見る
  - `test-check-plan-scope.py` - 変更範囲の検査の回帰テスト（変異テストを含む）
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
    確認表のつながり・穴・判断のファイルの違反・方向づけの文書・書く場所・**本物の `scaffold.py` で作った TypeScript の Red テストの ref（Red テストを外すと 0 の陽性対照つき。#2017）**と、**Issue にした穴のチェックリストの行を本物の cruise の `parent-issue.py` の `parse` が読めること**（言い換えない題が拒まれる陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-line-effects.py` - **委譲文の行の台帳・最後に効いた周の集計・行を外す PR の歯止め**の回帰テスト（#1194。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/dev-loop/scripts/line-effects.py` と `scripts/check-prompt-lines.py`**。一時ディレクトリの skill と**一時の git リポジトリ**（周の順はコミットの時刻で、名前順と食い違う試料）に当て、
    **本物の台帳が通ること・`references/prune.md` の記録の例が本体の正規表現に当たること・「削らない」が「黙って削らない」に置き換わっていること**も見る。
    **変異の観測は最初の赤で試料を打ち切り、CI では `--shard K/N` で変異を複数のジョブに分ける**（#1553。割り当ては `test-autopilot-loop.py` を読み込む——写さない。分け方は docstring を正とする）。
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
    偽の `osascript` を `PATH` の先頭に置き、本物の `claude` が在る `PATH` の項は外す**
  - `test-cruise-start.py` - **cruise を確かめた後に切り離した外側のループで回す起動口の回帰テスト**（#2013。変異テストを含む）。
    **本体は `plugins/dev-loop/skills/cruise/scripts/cruise-start.py`**（同じ形）。一時の木に本体と本物の `ledger.py` を写し、**`outer-loop.py` を偽物（本物の `build_parser` を読み込み、引数・セッション・ロックを記録して印のファイルを待つ）に、
    `--launcher` を偽の本体に、`launchctl` を `PATH` の先頭の偽物にし、`HOME` と台帳のリポジトリは一時ディレクトリ**——本物の `claude`・キーチェーン・launchd には届かない。保険は `DEV_LOOP_TIMER_PLATFORM=darwin` で macOS として当てる。
    **切り離したことは時間ではなく、起動口が返った後の記録・違うセッション・ロックで見る**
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
    （#190。**CI からは呼ばない**——`claude` を起こして課金する。下の「振る舞いを Eval で当てる」。
    **対照の定義と、何を守り何を守らないかは docstring を正とする**）
  - `test-run-dev-loop-evals.py` - 上の回帰テスト（変異テストを含む。**本体は CI から
    呼ばないがテストは回す**）
  - `test-qa-to-pptx.py` - spec-loop の PPTX 生成の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**PowerPoint・LibreOffice で開けることは見ない**
    （CI に無い）——見るのは部品の揃い・XML の整形式・載る行・出力の決定性
  - `test-tab-match.py` - orca・cmux の**タブ一致規則**の回帰テスト（#202。変異テストを含む）。
    **本体は両プラグインの `SKILL.md` の共通手順ブロック**——写しを作らず毎回抜き出し、
    偽の `orca` / `cmux` を `PATH` の先頭に置いて bash ごと流す。**実機の出力形は見ない**
  - `test-check-qa-csv.py` - spec-loop の Q&A 表の検査の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**（`test-find-cycle.py` と同じ形）。
    **本体の定数が `references/qa-csv.md` の表と一致することも見る**——決まりの原本は
    `references/` で、本体の定数はその写しなので
  - `test-check-spec-exit.py` - spec-loop の抜ける条件 1 の判定の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**未決定の印が `references/spec-exit.md` の表と
    一致することも見る**（`test-check-qa-csv.py` と同じ形）
  - `test-proposal-pptx.py` - **提案書・仕様書の PPTX の既定のデザイン**（#1289）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/` にある**。
    合成の材料（Q&A 120 件・費用 22 行・工程 14 行・図）を渡し、**描画はせず**構造（費用が別のページ・どの行も 1 度ずつ・ガントチャートの ◆ と網掛け・カードを割っても箇条を落とさない・別紙に全件・PNG の部品）を見る。
    **偽の `rsvg-convert`（`SPEC_LOOP_RSVG`）で、drawio の代わりの文字が変換の入力から消えることも見る**。描画の実機の結果は PR に貼る
  - `test-check-pptx-render.py` - **PPTX の描画の確かめ**（#1289）の回帰テスト（変異テストを含む）。**偽の `soffice`・`pdftotext`・`pdftoppm` を `PATH` の先頭に置く**（残りは `/usr/bin:/bin`）。
    手元に本物の道具があれば、収まる枚は 0・はみ出す枚は 1 も見る（無ければ「走らせていない」と言う）。
    **道具があっても描画できなければ（本体が 2・3・時間切れ）、本体の理由を出して「確かめられない」と言い、3 で終わる——緑にも NG にもしない**（#1359。読み分けは docstring を正とする）
  - `test-check-feasibility-csv.py` / `test-schedule-to-gantt.py` / `test-check-signoff.py` /
    `test-build-proposal.py` - spec-loop の段 3（#218）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。照合と提案書のテストは**一時ディレクトリに本物の git リポジトリと
    タグを作って**当てる（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）。
    **`test-build-proposal.py` は子プロセスだけで判定する変異を作業者のプールで同時に当てる**（#1555。`--jobs N`、既定と上限 4。`check-all.py` が入れ子として親の半分を渡す）
  - `test-check-design-csv.py` - spec-loop のシステム設計書の成果物の表の検査（#957）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**本体の定数が `references/tree.md` の「システム設計書の成果物」と `references/nfr.md` の
    「性能のほかの種類」の表と一致することも見る**（`test-check-qa-csv.py` と同じ形）
  - `test-check-infra-csv.py` - spec-loop の基盤要件の表の検査（#950）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**本体の定数が `references/tree.md` の「基盤要件」の表と一致すること・
    根拠の Q&A の状態の名前が `check-qa-csv.py` の状態にあることも見る**（`test-check-design-csv.py` と同じ形）。
    **末尾の任意の列 `profile の行` の試料と、spec-loop の `scripts/`・`templates/` が platform-spec の名前を探す・求める先に持たないこと（`profile-gate.py` だけを除く——#1457。名前を植える陽性対照つき）も見る**（#1456）
  - `test-check-infra-profile.py` - platform-spec の `infra.csv` と外部の profile の基盤の層の照合（#1456）の回帰テスト（変異テストを含む）。
    **本体は `plugins/platform-spec/scripts/` にある**。**一時ディレクトリに本物の spec-loop と platform-spec の写しを並べ、profile は一時の git リポジトリにタグを付けて作る**（ネットワークに出ない）。
    在る ID・無い ID・タグの外の ID・止まり方（1・4・2）・読むだけ（clone と正本が変わらない）と、**本体の定数が `plugins/platform-spec/references/` と一致すること**を見る。
    **変異の数は docstring の「守ること」の行の数と同じ**（壊さない写しの陰性対照つき）
  - `test-check-profile-diff.py` - platform-spec の profile の版の差分の候補（#1457）の回帰テスト（変異テストを含む）。**本体は `plugins/platform-spec/scripts/` にある**。
    一時ディレクトリに本物の spec-loop と platform-spec の写しを並べ、profile は一時の git リポジトリにタグ（`v9`・`v10`・profile を持たないタグなど）を付けて作る。
    候補の種類と名指し・指していない行を出さない・番号を振らない・新しい版の決め方・止まり方・読むだけと、**候補の性質のプロパティテスト（標準ライブラリの `random`。性質を破る変異で落ちる陽性対照つき）**・
    本体の定数が `references/infra-profile.md` と一致することを見る。**変異の数は docstring の「守ること」の行の数と同じ**
  - `test-profile-layers.py` - platform-spec のアーキテクチャの層と開発の進め方の層の出す口（#1558）の回帰テスト（変異テストを含む）。**本体は `plugins/platform-spec/scripts/` にある**。
    一時ディレクトリに本物の spec-loop と platform-spec の写しを並べ、profile は一時の git リポジトリにタグ（形の違う試料のタグを含む）を付けて作る。
    照合先の一覧と雛形の形・**雛形に手元のパスが出ないこと**・止まり方（1・2・3・4）・読むだけと、**本体の定数が `references/layers.md` と、雛形の印と行の形が dev-loop の `references/profile-template.md`・`SKILL.md` と、
    `impl_module` の行が spec-loop の `references/monorepo.md` の例と一致すること**（崩す陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数と同じ**
  - `test-profile-gate.py` - spec-loop の外部の profile の関門（#1457）と、それを当てる `scaffold.py`・`build-proposal.py` の口の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。一時ディレクトリに本物の spec-loop の写しを置き、隣に本物の platform-spec の写しか、終了コードと受けた引数を記録する偽物を置く・置かない・名指す。
    **陽性対照: 同じ置き方で `profile の行` に値があれば呼ぶ**（値が無ければ呼ばない）。scaffold・提案書の正本の試料は `test-scaffold-screens.py`・`test-build-proposal.py` を読み込む。
    プラグインのキャッシュの形は一時の `CLAUDE_CONFIG_DIR` に作る——利用者の `~/.claude` は読まない。**変異の数は docstring の「守ること」の行の数と同じ**。口も壊して見る
  - `test-check-screens.py` - screen-spec の画面・項目・遷移の表の検査（#1092）の回帰テスト（変異テストを含む）。
    **本体は `plugins/screen-spec/scripts/` にある**。**一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて走らせ**（spec-loop の重ね方を読み込むので）、
    #1092 の受入基準の陽性対照・陰性対照・実行の前後で正本が変わらないこと（Q&A の番号を振らない）と、**本体の定数が `plugins/screen-spec/references/` の原本と一致すること**を見る。
    spec-loop の版の範囲は写しの `plugin.json` を書き換えて、プラグインのキャッシュの形は一時の設定のディレクトリ（`CLAUDE_CONFIG_DIR`）に作って当てる——利用者の `~/.claude` は読まない。
    **外部の profile（#1458）は試料ごとに一時の本物の git リポジトリ（タグつき）で作り、案件の `CLAUDE.md` の行か `SPEC_PROFILE_CLONE` で指す**（利用者の値は外す）。**既定の答えの候補（#1459）は、リンク先の本文の目印が出力に出ないことを、目印を要約に置くと出る陽性対照と並べて見る**。**UI プロファイルとの組み合わせ（#1612）は同じリポジトリに UI プロファイルと `release-v<n>` のデザインシステムを置いて当て、範囲の判定は `test_range_property_A1`（標準ライブラリの `random`。seed を出力に出す）で見る**
  - `test-check-design-diff.py` - screen-spec のデザインシステムの版の差分の候補（#1608）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/check-design-diff.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせ**（正本の試料は `test-check-screens.py` の `ds()` を読み込む）、索引は一時の git リポジトリにタグを付けて作る（ネットワークに出ない）。
    部品を消した版で使う項目が名指されること（消さない版で出ない陽性対照）・変わった・リンクが切れた・指していない行と足した行を出さない・パターンと規則（Q&A の `質問`。語の区切り）・比べる版の選び方・止まり方・`--upto`・
    読むだけ（正本・clone・走らせた場所・プラグインの写しが変わらない）・正本に無い番号を出さない・design-system を読み込まないことと、**本体の定数が `references/design-system.md` の「版を上げたとき」と design-system の `build-outputs.py` の `LAYERS` と一致すること**（崩す陽性対照つき）を見る
  - `test-design-gate.py` - spec-loop のデザインシステムの表の関門（#1620）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/` にある**。
    読み替えは、受けた引数を出して決めた終了コードで終わる偽の design-system を隣に置く・名指す・キャッシュの記録に書く（一時の `CLAUDE_CONFIG_DIR`）で当てる。
    本物の design-system の写し（#1618 の検査を持つ）が隣なら見つかって本物の検査が走り、検査を外した写しは見つからない側（4）。**陽性対照: 同じ未定のデザインの表で、画面の関門は 0**
  - `test-check-design-system.py` - design-system の機械の検査（#1618）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/` にある**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ**、`references/review.md` の「機械の検査」の行ごとに崩した正本で違反・未決定・起票の候補が出ることと、
    実行の前後で一時ディレクトリの全部が変わらないこと（Q&A の番号を振らない・`__pycache__` を書かない）を見る。**本体の定数が `references/` の原本と、screen-spec の語彙の写しが screen-spec の定数と、
    表の置き場所と鍵が spec-loop の `DESIGN_TABLES` と一致すること**（崩す陽性対照つき）と、**コントラスト比の性質（標準ライブラリの `random`。seed は出力に出す。性質を破る変異で落ちる陽性対照つき）**も見る
  - `test-build-outputs.py` - design-system の生成器（#1619）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/build-outputs.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ**、作る・`--check`・置き場所の印の決まり（5）・検査の違反で書かないこと・未決定のセルの出し方・単位ごとのリンクの版を見る。
    **索引は一時の git リポジトリにコミットしてタグを付け、本物の spec-loop の `external-profile.py check` が 4 層とも 0 を返すこと**（リンクを切った陽性対照で 1）、描画キットは `node` があれば偽の DOM で走らせる（無ければ「走らせていない」と言う）。
    **同じ入力から同じバイトと DTCG の往復（標準ライブラリの `random` で生成した表。seed は出力に出す。性質を破る変異で落ちる陽性対照つき）**と、本体の定数が `references/outputs.md` と一致することも見る
  - `test-build-site.py` - design-system のドキュメントの頁の生成器とフック（#1611）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/build-site.py` と `templates/mkdocs/design_system_pages.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べ、一時の git リポジトリのガイドで `python3 -I` で走らせる**（試料の正本は `test-check-design-system.py` の `base()` を読み込む）。頁と値（値を変えると頁が変わる陽性対照）・変更の印（同じ表を v1 だけに置くと付かない陽性対照）・未決定と未反映・`D-` を出さない・3 つの版と `release-v3`・変更履歴・`--at` の頁に作業ツリーの変更が入らない（`--at` なしに入る陽性対照）・書く場所・手で書く profile と、**偽の MkDocs の `File` でフックを呼んで差し込み・`gh-deploy`・`public`・`off`・ぶつかり**を見る。本体と薄いフックの定数が `references/outputs.md` と一致すること（崩す陽性対照つき）も見る。**`--mkdocs <mkdocs>` は手元で回す部分**——本物の `mkdocs build --strict` が通り、作った HTML の相対の参照が全部 `site/` の中に当たり、既定の slugify では日本語の見出しへのリンクで落ちる（陽性対照）。**CI からは呼ばない**（MkDocs が無い）——結果を PR に貼る
  - `test-domain-rules.py` - design-system の Domain Checker の照合先の一覧（#1605）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/domain-rules.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ、profile は一時の git リポジトリにタグを付けて作る**（ネットワークに出ない）。一覧の形・節の順・切れたリンク（1）・形に反する層（4）・層が無い（3）・clone とタグ（4）・引数（2）と、
    **本物の `build-outputs.py` で作った索引をコミットしてタグを付けた試料で全部の規則の行が出ること**（表を消した陽性対照で 1）、読むだけ（clone と案件の根が変わらず `__pycache__` を書かない）を見る。
    **本体の定数が `references/outputs.md` の「規則の層（#1605）」と、作る側の `build-outputs.py`・表の検査の `check-design-system.py`・`references/tree.md` の「規則」と一致すること**（崩す陽性対照つき）と、本体が読み込むのは `check-design-system.py` と spec-loop の `external-profile.py` だけであること（植えた陽性対照つき）も見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-design-sources.py` - design-system の `design/sources.csv` の初期値（#1607）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/design-sources.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ、profile は一時の git リポジトリにタグを付けて作る**（ネットワークに出ない）。出す行・切れたリンク（1）・形に反する層（4）・層や行が無い（3）・clone とタグ（4）・引数（2）、止めたときは `--write` でも書かないことと、**`--write` が根の直下・`docs/` の下・名前を変えた正本のディレクトリの下に在れば（ファイル・ディレクトリ・シンボリックリンク）5 でバイトを変えないこと**（無ければ書く陽性対照。確かめの後に作られたファイルを排他の作成で上書きしないことも）を見る。**本物の `build-outputs.py` で作った索引（モードつき）をコミットしてタグを付けた試料で全部の参照の行が出て、その CSV を本物の spec-loop の `scaffold.py`（`test-scaffold-screens.py` の試料）が通して本文に載せること**（バッククォートを入れた陽性対照で scaffold が止まる）、読むだけ（clone と案件の根が変わらず `__pycache__` を書かない）、spec-loop・screen-spec のスクリプトが本体の名前を持たないこと（植えた陽性対照つき）、**本体の定数が `references/outputs.md` の「参照の層（#1607）」と、作る側の `build-outputs.py`・spec-loop の `scaffold.py` の `DESIGN_*` と一致すること**（崩す陽性対照つき）、本体の読み込み先（植えた陽性対照つき）も見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-handoff.py` - design-system の UI プロファイルへの引き渡しの本文の生成器（#1622）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/handoff.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ、ガイドのリポジトリと UI プロファイルは一時の git リポジトリにタグを付けて作る**（試料の正本は `test-check-design-system.py` の `base()` を読み込む）。単位（別名の先の色だけ・部品の仕様の行だけ・パターンと規則・規則だけで 3・前のリリースが無ければ全部が追加・消した部品の撤去）、**別名を解いた値**（別名の先の変更で部品が出る・解いた値が同じ置き換えでは出ない陰性対照・合成の型の中の別名・モードの行）、本文の形（印・節の順・`D-` を出さない・コードスパン）、タグの時点（作業ツリーの変更と未追跡の版が入らない・タグが無ければ 2）、UI プロファイル（名前でも ID でも引く・対応の無い部品・範囲の外の注記・形ごとの 4）、書く場所（ほかを変えない・印の無いディレクトリで 5・印があれば作り直す・違反で書かない）と、本体の定数が `references/handoff.md` と screen-spec の `references/design-system.md` と一致すること（崩す陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-design-system-template.py` - design-system の雛形の原本と写すスクリプト（#1610）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/templates/guide/` と `scripts/export-template.py`**。
    **一時の git リポジトリに design-system・spec-loop・screen-spec の写しをコミットしてそこから写し**、写した雛形をコミットして `release-v1` を付け、screen-spec（`init --design-system`・`add`・`check-screens.py`）・design-system の `domain-rules.py`・`design-sources.py` と雛形の CI（`check-guide.py`）に当てる（語彙の外の部品で落ちる陽性対照つき）。
    原本の表の列・写した索引の列と形式の版・読み手の形式の版・リンクの切れのどれでも赤になること、写した元（版とコミット）が README と CI の `ref` に入り置き換えの印が残らないこと、写す先が空でない・リポジトリの木の中（大文字小文字だけ違う書き方も）・未コミットの変更・git でない場所で何も書かないこと、雛形の CI が鮮度・検査・層の表とリンクを分けて落とし hook の中でもガイドの index を変えないこと（雛形の CI の変異つき）、
    本体の定数が `references/template.md` と一致すること（崩す陽性対照つき）を見る。**GitHub には何もしない**
  - `test-check-design-review.py` - design-system のレビューの記録の検査と抜ける条件（#1621）と、`check-design-system.py` が指摘の表の候補を出す部分の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ**（試料の正本は `test-check-design-system.py` の `base()` を読み込む）、記録の列と値ごとに崩した記録で違反、抜ける条件を 1 つずつ崩して 3（全部満たして 0・`暫定反映`・前の回の `確かめられない` の陽性対照つき）、
    検査が候補の行を出して spec-loop の本物の `design-gate.py` がその行を写すこと・実行の前後で一時ディレクトリの全部が変わらないことを見る。**本体の定数が `references/review.md` と、判定役の名前が `agents/` の定義とレビューのスキルの `subagent_type` と一致すること**（崩す陽性対照つき）も見る
  - `test-write-design.py` - design-system の `init` の書き込みと雛形（#1618）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/write-design.py` と `templates/`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べ、スキルの手順をスクリプトで再現する**（`hint` → `init` → `check-design-system.py` → spec-loop の `design-gate.py`）。
    書くのが 7 つだけ・Q&A 表を書き換えない・置いた直後に検査も関門も 0・書けないとき（置き済み・版・置き場所・引数・spec-loop・重ね合わせ）に 1 つも書かないことと、雛形の名前が `references/tree.md` と合うことを見る
  - `test-canon-dir.py` - 正本のディレクトリの名前（#1620）の回帰テスト。**原本（spec-loop の `merge-versions.py` の `canon_dir`）と dev-loop の写しを同じ試料で突き合わせ**（写しを崩す陽性対照つき）、
    同じ中身を `docs/`（行なし）と `design-system/`（行あり）に置いた双子の正本で、正本のディレクトリを自分で決める入口の全部（spec-loop の 12・dev-loop の 2）が同じ結果を返すことを見る。
    **陽性対照: 行を外した `design-system/` の正本ではどの入口も違う結果になる**。一時ディレクトリの git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える
  - `test-spec-loop-dir.py` - spec-loop の置き場所（#1945）の回帰テスト。**原本（spec-loop の `merge-versions.py` の `spec_loop_dir`）と dev-loop の写しを同じ試料で突き合わせ**（写しの版の判定を崩す陽性対照つき）、値の性質（標準ライブラリの `random`。seed は出力に出す。原本の版の判定を外す陽性対照つき）と、直下に置いた正本と行で置き場所を決めた正本・既定の置き場所の正本の双子で、置き場所を自分で決める入口（scaffold・green-list・review-meeting・mock-review・judge-runs blind・`--spec-loop-dir`）が置き場所を読み替えれば同じ結果を返すこと（**陽性対照: 行を外した正本では scaffold が違う結果になる**）、拒否が入口まで届くこと、`init-mkdocs.py` の写し方、置き場所の下を `render-diagrams.py`・screen-spec の `build-mock.py` が数えないこと（置き場所の外は数える陽性対照つき）、readiness が製品のリポジトリの置き場所を読むことを見る。一時ディレクトリの git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える
  - `test-screen-gate.py` - spec-loop の画面の表の関門（#1097）と、それを条件 1 に入れる `check-spec-exit.py` の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**一時ディレクトリに本物の spec-loop の写しを置き、隣に本物の screen-spec の写しを置く・置かない・偽物を名指す**で当て、
    正本の試料は `test-check-screens.py` の `base()` を読み込む。**陽性対照: 同じ「未定」の正本で、画面の関門を当てない条件 1 は 0**。プラグインのキャッシュの形は一時の `CLAUDE_CONFIG_DIR` に作る——利用者の `~/.claude` は読まない
  - `test-scaffold-screens.py` - spec-loop の scaffold の画面の表の参考資料と生成したモック（#1099）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/scaffold.py`**。**一時ディレクトリに本物の spec-loop と screen-spec の写しを並べ、本物の `scaffold.py` と生成器を走らせる**
    （正本の試料は `test-screen-gate.py` の `reflected()` を読み込む）。**生成器の版だけを変えた v2 で本文 0 件と、陽性対照（中間表現を直せば変更）**、
    照合（`check-signoff.py`）が画面の表だけの違いを拾うこと（陽性対照つき。一時の git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）も見る
  - `test-scaffold-typescript.py` - spec-loop の scaffold の TypeScript の生成器（#2016）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/scaffold.py`**。
    正本の試料は `test-scaffold.py` を読み込み、基盤要件の言語だけを `TypeScript` にして写した本物の `scaffold.py` を走らせる。生成物の名前と中身・本文の走らせ方と口の文言・名前の決まり・言語を替えた v2（両向き）・Node の無い `--red-check` を見る。
    **Node（22.18 以上の 22 系か 23.6 以上）があれば、ケースの種類ごとに実装が無ければ「未実装: 」で失敗・TypeScript で書いた正しい実装で緑・壊した実装で名指したケースが赤になることを `node --test` の TAP の出力で見る**。
    **CI の Node が古いか無ければその部分を走らせず、そう言う**——その部分の結果は PR に貼る
  - `test-write-screens.py` - screen-spec の `init`・`add` の書き込みと雛形（#1093）の回帰テスト（変異テストを含む）。
    **本体は `plugins/screen-spec/scripts/` と `plugins/screen-spec/templates/` にある**。**一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、スキルの手順をスクリプトで再現する**
    （`hint` → `init` → `add` → `check-screens.py`）。#1093 の受入基準（空の案件で 0・Q&A 表を書き換えない・表で持つ節は印だけ）・採番・書けないときに書かないことと、
    **雛形が `references/prose.md` の「雛形」に、本体の定数が `references/tables.md` に合うこと**を見る。**基盤の profile から引く初期値（#1460）は一時の git リポジトリの profile で当て、プラグインの隣に読み込まれたら印を書く偽の platform-spec を置いて読み込まないことと、写した設定の項目名が platform-spec の定数と一致することを見る**
  - `test-build-mock.py` - screen-spec の UI モックの生成器（#1095）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/` にある**。
    **引数なし（CI）は文字列と印で決まる部分**——一時の git リポジトリの正本で生成し、埋め込んだ表を表と突き合わせ、外を読まない・印・版の中の描き方で止まる・`D-` と許可の外の列が出ない・書くのは出力の 1 ファイルだけ、と
    **本体の定数が `references/mock.md` と一致すること**を見る。**`--browser` は手元で回す部分**——ヘッドレスの Chrome を `node` の組み込みの WebSocket で動かし（依存は足さない）、
    ネットワークを切って遷移の表の手順を踏み、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**（Chrome が無い）——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-design.py` - screen-spec の UI モックをデザインシステムの描画キットで描く部分（#1614）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時の git リポジトリのガイドに本物の design-system の `build-outputs.py` で索引と描画キットを作ってタグ `release-v1` を付け、案件の `CLAUDE.md` の行で指す**（`SPEC_PROFILE_CLONE` は外す）。
    キットのバイトのままの埋め込み・部品と種類の部品の引き当て・印と注記・外を読まない・同じバイト・**キットを変えると出力が変わる陽性対照**・読めない形ごとの 4（前の出力を変えない）・名指さない案件・読むだけ・
    design-system を読み込まない・本体の定数と原本（`mock.md`・`design-system.md`・spec-loop の `spec-scope.md`・`qa-to-pptx.py`・design-system の `build-outputs.py`）の一致・埋め込みのプロパティテスト（標準ライブラリの `random`。seed を出力に出す）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で描いた要素の印と計算した色・ふるまい・キットを変えたモックの色を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-samples.py` - screen-spec の UI モックを見本のデータで描く部分（#1814）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` を読み込む）。埋め込み・`D-` を外す・NFD の名前・警告して読まないもの・置き場所（両方で 1・UTF-8 でなければ 2・版の中は読まない）・見本を置かない案件・
    照合（`check-signoff.py`）に入らないこと（版の `requirements/` に置く陽性対照つき）・MkDocs のフック（`test-screen-spec-pages.py` の足場を読み込む）と、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で見本の行を押し比べ、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-failures.py` - screen-spec の UI モックの失敗の分岐（#1815）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**（と、ボタンの `エラーメッセージ` を違反にしない `check-screens.py`）。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()`、足場は `test-build-mock-samples.py` を読み込む）。埋め込み・`D-` を外す・入力の項目の `エラーメッセージ` を失敗にしない・失敗を持たない案件・検査（表示の項目に書く陽性対照つき）・MkDocs のフックと、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で失敗を選び、画面が移らずにエラーが出ること・閉じ方とフォーカス・ダイアログとタブと描き方の差し替え・`?view=app`・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-frame.py` - screen-spec の UI モックの外枠（#1810）と、`check-screens.py` の外枠の設定と欠けの警告の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py` と `check-screens.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()`、足場は `test-build-mock-samples.py` を読み込む）。埋め込み・設定を置かない案件・形の誤り（検査の違反とモックの 1）・欠けの警告（欠けない正本の陽性対照つき）・MkDocs のフックと、本体の定数が `references/mock.md`・`references/tables.md` と一致すること（崩す陽性対照つき）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で外枠の位置がどの画面でも同じこと・並びと欠けの印・選択中（対応・ダイアログ・タブ）・まとめた部品・下に寄せた項目・主ボタン・中央のカード・製品の注記（`?view=app` で隠れる）・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-inputs.py` - screen-spec の UI モックの入力の形（#1811）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の項目の表に `入力の形`・`選択肢` の列を足したもの、足場は `test-build-mock-samples.py` を読み込む）。埋め込み（`D-` を外す・空の値と重なりを除く・未定の選択肢と入力でない項目を入れない）・描き方の並び（汎用の後ろ・外枠の前）・列を持たない案件と列が空の案件に印が無いことと、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。列を持たない案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome でラジオボタン・選択の描き方と最初の選び・選ぶと入力の値になり画面を移っても残ること・見本の値・未定の選択肢・`?view=app`・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-reveal.py` - screen-spec の UI モックの押すと出すまとまり（#1812）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の遷移の表に `出すまとまり` の列を足したもの、足場は `test-build-mock-samples.py` を読み込む）。埋め込み（`D-` を外す・空の値と重なりを除く・未定のセルと遷移元と遷移先が違う遷移を入れない）・描き方の並び（汎用・入力の形の後ろ・外枠の前）・列を持たない案件と列が空の案件に印が無いこと・MkDocs のフック（節 5 の列とサイトのモック）と、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。列を持たない案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で押すまで隠れること・押すと出ること・同じ画面の描き直しで出したまま・ほかの画面（遷移・`#screen=`・タブ）へ移って戻るとまた隠れること・置いた時点の画面・未定のセル・`?view=app`・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-viewer.py` - screen-spec の UI モックの見ている利用者（#1813）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**（権限一覧の読み方は `check-screens.py` の `role_matrix`）。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の項目の表に `出す利用者` の列を足し、権限一覧に `不可` を置いたもの、足場は `test-build-mock-samples.py` を読み込む）。ロールごとに隠す項目と遷移の埋め込み（未定のセルを隠さない・隠した一覧の列・行ける遷移の無くなったボタン・隠した項目をきっかけにする遷移）・描き方の並び（埋め込んだ表の直後）・隠すものの無い案件（列が無い・列が空・権限一覧が無い）に印が無いこと・列が無くても `不可` だけで遷移を隠すこと・MkDocs のフック（節 3 の列とサイトのモック）と、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。隠すものの無い案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。**見本のデータの一覧の列（#1847）は、一覧を見せたまま列だけを隠す試料で外す列の埋め込みと JS の位置を、一覧を隠す・同じ名前の見える列・同じ名前の列の無い見本の試料で外さないことを見る**。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で選ばないときは全部が出ること・`?viewer=` で隠した項目と分岐の欄の遷移・一覧に無い値・`?view=app`・画面だけのリンク・選び直しの開き直しを見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-agenda.py` - screen-spec の UI モックのレビュー会の進め方の推奨の印の位置（#2072）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**（見分け方は spec-loop の `qa-to-pptx.py` の `marked_option`）。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の Q&A 表に `test-qa-to-pptx.py` の下位の選択肢を持つ行（`SUB_ROWS`。原本の例の行を含む）と `D-` の注記を持つ行を足したもの、足場は `test-build-mock-samples.py` を読み込む）。埋め込みが `SUB_EXPECTED` と、全部の推奨の選択肢の文が写した spec-loop の `marked_option` の返す文と同じこと・`D-` を外すこと・下位の無い案件と推奨の選択肢が下位を持たない案件に印も描き方も無いこと・`marked_option` を持たない spec-loop で警告して末尾に付けること・描き方の並び・MkDocs のフックと、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。下位の無い案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で描いた一覧の選択肢の文と `?view=app` を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-screen-spec-pages.py` - screen-spec の MkDocs のフック（#1098）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/` にある**。
    **一時ディレクトリに screen-spec と本物の spec-loop（`templates/` を含む）の写しを並べ、`write-screens.py mkdocs` で登録した正本のフックを読み込んで MkDocs のイベントを直に呼ぶ**
    （`File` は偽物。`mkdocs build` は走らせない）。#1098 の受入基準（回し直しても登録が消えない・`docs/mocks.md` に版ごとの生成したモック・節に表）と、
    **本体の定数が `references/mkdocs.md` と一致すること**を見る
  - `test-survey-input-contract.py` - screen-spec の画面の入力と API の入力の照らし合わせの道具（#1596）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/` にある**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、合成の試料（編集できる入力 8 つが保存の入口の入力に無い陽性対照・引けない理由ごとの試料・入れ子・`tab` の親・版の重ね合わせ）で走らせる**。
    既定の出力に試料の名前の目印と画面ID・項目の番号が出ないこと・実行の前後で正本とプラグインが変わらないことと、**本体の定数が `references/input-contract.md` と一致すること**を見る
  - `test-check-review-record.py` - spec-loop の仕様レビューの記録の数え直し（#1044）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**本体の定数（効く重さ・上限の数える値と数え直しの判断・内部の行の印）が `references/spec-exit.md` と一致することも見る**（印は `agents/domain-checker.md` とも。#1155）。**前の回の確かめの持ち越し（#1884）は、試料の印の指紋を本体の `targets` が出したものから取り、持ち越さない形（指紋の無い・違う・崩れた印、変わる・退けた・割れた・確かめられない・後の回で判定し直した行）と行の指紋の性質（標準ライブラリの `random`。seed は出力に出す。式を壊す変異で落ちる陽性対照つき）を見る**
  - `test-findings-by-feature.py` - spec-loop の指摘の機能ごとの数え方（#1045）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。試料の表は一時ディレクトリに書き、**出力に指摘の文面が出ないこと**と、
    **本体の docstring の名前の区切りの記号が正規表現と同じこと・`references/spec-exit.md` と `spec-scope.md` が印と数え方を指すこと**も見る
  - `test-judge-runs.py` - spec-loop の判定役のモデルと費用の記録と対の実行（#1889）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/judge-runs.py`**。
    一時ディレクトリにプラグインの `scripts/` を写して `python3 -I` で走らせ、`blind` は一時の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）で commit の前に写さないことを見る。
    **集計の出力に指摘の文面の目印が出ないこと**（目印は試料の表に在る）・対の実行の性質（回 1〜40 と書き手 4 つ。入れ替えない本体で破れる陽性対照つき）・**本体の列と値が `references/spec-exit.md` と、spec-review の `SKILL.md` が対の実行・影の報告・分け方を書くこと**（崩す陽性対照つき）を見る。**見落とし（#1890）は、広げる範囲の境（見つけた回・日付・実行でない行・別の版）と、1 回目の本番から引くモデル・`-` の 3 体・対の実行の両方を 1 つの試料で、表の形を違反ごとの試料で見る**。**変異の数は docstring の「守ること」の行の数以上**
  - `test-check-formal-rerun.py` - spec-loop の保存した TLC のモデルの走らせ直し（#1044）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**偽の TLC（モデルの中の印を読んで TLC 2.19 と正式版の v1.8.0（#1892。時相の性質 1 つの違反・警告を出さない刈った検査）の出力の行の形を出すスクリプト）を絶対パスで呼び、`PATH` の先頭に `command -v` で見つかる偽の `tlc` を置く**——本物の TLC は走らせない。
    偽の TLC は走った場所に `states/` を作り、正本に残さないことも見る。**`--report` の回がどの終わり方でも印を終了コードで書くことと、`--wait` の状態の分け方（走っている・SIGKILL の後・ファイルが無い・docstring のシェルの形）も見る**（#1722）
  - `test-check-formal-rerun-jobs.py` - spec-loop の走らせ直しの陽性対照を並列に走らせる `--jobs`（#1881）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/check-formal-rerun.py` と `check-tlc.py`**。
    **起動と終わりの時刻を記録する偽の TLC で**、既定・`--jobs 1`・`--jobs 3` の出力が秒を除いて同じこと（完了の順が逆になる試料・時間切れ・`--cache`・名前が重なる一覧を含む）・同時に走る本数がちょうど N で本体は直列・信号で全部の TLC を止めて一時ディレクトリを残さない・1 本の例外で遅れて起きた TLC も止める・起こしている途中と止めている途中に届いた信号でも止め終えてから終わり、終わって回収した TLC のグループには送らない・SIGKILL の後の回収が 1 つでも走っていれば消さない・`--jobs` の値の検査を見る。**変異は名指した検査（と試料）の名指した表明で落ちることまで見る**
  - `test-check-findings-csv.py` - spec-loop の指摘の表の検査（#982）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**本体の定数が `references/spec-exit.md` の「指摘の表」と `references/spec-scope.md` の
    「振り分けの区分」の表と一致することも見る**（`test-check-qa-csv.py` と同じ形）
  - `test-render-diagrams.py` - spec-loop の図の書き出し（#268・BPMN は #901）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**偽の draw.io の CLI を `DRAWIO` で、偽の BPMN の描画口を `BPMN_RENDER` で差し、既定のパスは
    `SPEC_LOOP_DRAWIO_DEFAULT`・`SPEC_LOOP_CHROME_DEFAULT` で、`PATH` は一時ディレクトリだけに差し替える**——本物の draw.io・Chrome・Node には届かない。書き出しの見た目は見ない
  - `test-rebuild-scope.py` - spec-loop の作り直す範囲を引くスクリプト（#875）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**spec-loop の Issue の本文は本物の `scaffold.py --provisional` で作り**、`gh issue list` と同じ鍵の JSON に包んで渡す——本物の GitHub には届かない
  - `test-rework-metrics.py` - spec-loop の作り直しの量を数えるスクリプト（#886）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**Q&A 表の履歴は一時ディレクトリに本物の git リポジトリで作り**（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）、
    Issue の本文は `test-rebuild-scope.py` の試料のまま本物の `scaffold.py --provisional` で作る——本物の GitHub には届かない。
    **`--record` の記録は `SPEC_LOOP_REWORK_LOG` と一時の `HOME` の下、一時ディレクトリを cwd にした子プロセスでだけ書き、利用者の記録にもテストを走らせた cwd にも書かないことも見る**（#989）
  - `test-intake-code.py` - spec-loop の持ち込まれたコードの取り込み（#998）の回帰テスト（変異テストを含む）。**形式検査の対象（#1900）は、取り込み → 回答を反映 → `targets` → 記録が本物の `formal-baseline.py check` を通り、本物の dev-loop の `formal-sync.py drift`（写して走らせる）がそのモデルを `ずれなし`・ファイルを変えた後に `ずれの候補` に出すまでを通す**。
    **本体は `plugins/spec-loop/scripts/` にある**。**正本と取り込む元は一時ディレクトリに本物の git リポジトリで作り（PR は bare の `origin` の `refs/pull/<n>/head`）、
    写した前後で正本の参照・HEAD・`git status` が変わらないことと、足した表に本物の `check-qa-csv.py` が通ることを見る**——本物の GitHub には届かない
  - `test-external-profile.py` - spec-loop の外部の profile を読む共通の部分（#1455）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**profile のリポジトリ（2 つのタグ・基盤と画面の 2 つの層・形の違う表のタグ）と案件は一時ディレクトリに本物の git リポジトリで作り**（`HOME`・`GIT_CONFIG_GLOBAL` を差し替え、`SPEC_PROFILE_CLONE` を外す）、
    作業ツリーを書き換え・別のブランチに居ても、タグの中身を読み clone を変えないことと、**本体の定数が `references/external-profile.md` と一致すること**を見る。形式の版の範囲は `random` で生成した版でも当てる（seed は出力に出す）
  - `test-review-meeting.py` - spec-loop のレビュー会の記録の口（#1082）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**正本（2 つの版・画面の表・`reviews/<日付>/`）は試料ごとに一時ディレクトリに作り、写した `scripts/` を `python3 -I` で走らせる**。
    `notes` が何も書かないこと・起票の番号と起票元と対象・指摘を落とさないこと・画面の表の逆引き（遷移先では引かない）と、**本体の定数が `references/tree.md` の「レビュー会の記録」と一致すること**を見る
  - `test-mock-review.py` - spec-loop のモックレビューの記録と状態の口（#1808）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**正本は試料ごとに一時ディレクトリに本物の git リポジトリで作り、写した `scripts/` を `python3 -I` で走らせ、`mock` は偽の screen-spec を名指して当てる**。
    記録と順の決まり・書けないときに書かないこと・確かめ中の `status` が 3・開始からの変更とテストケースの差・名前を変えた正本のディレクトリ・BOM と CRLF と、**本体の定数が `references/tree.md` の「モックレビューの記録」と一致すること**（崩す陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-rework-report.py` - spec-loop の作り直しの量の記録を分析するスクリプト（#989）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**記録のファイルは一時ディレクトリに書き、`HOME` と子プロセスの cwd を一時ディレクトリに差し替える**——利用者の `~/.claude/spec-loop/` は読まない。
    **記録の形を `rework-metrics.py` から読み込むこと（写さないこと）も見る**
  - `test-parent-checklist.py` - spec-loop の親 Issue の一覧を出すスクリプト（#876）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**索引と本文は本物の `scaffold.py` で作り、出した行を本物の dev-loop の `parent-issue.py show` に通す**
    （子 Issue の本文を取る `gh` は `PATH` の先頭に置いた偽物）——本物の GitHub には届かない
  - `test-green-list.py` - spec-loop の緑のケースの一覧のスクリプト（#1000）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**`scaffold/` は本物の `scaffold.py` で作り**（v2 の作り直しも）、実装を壊すと `check` が 1 になる陽性対照と、
    別リポジトリの形（`scaffold.py --check` と `diff -r` が、写しを直す・正本だけ変えると非 0）を見る。**変異の数は本体の docstring の「守ること」の行の数以上**
  - `test-scaffold-estimate.py` - spec-loop の scaffold の書き起こし前の見積もり（#1302）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**一時ディレクトリの正本（v1・v2 の版・数えない表と `.txt`）に、写した本物の `scaffold.py`・`check-spec-exit.py`・`merge-versions.py` で走らせる**。
    割合が低くても 0・どちらにもできないを番号と場所で名指し・走らせた前後で正本が変わらないこと・形と網羅の違反が 1、見積もりのファイルが無いか読めなければ 2、ケースの表が無ければ 3。**変異の数は本体の docstring の「守ること」の行の数以上**
  - `test-check-case-reuse.py` - spec-loop のテストケースの番号の使い回しの検査（#2084）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/check-case-reuse.py`**。
    一時ディレクトリの本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）で、使い回し 1・同じ行で戻す 0・基準の前後・作業ツリー・後の版の置き換え・止まり方（2）を見る
  - `test-spec-since.py` - spec-loop の版の中の差分（`--since`。#2086）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/spec-since.py` と、それを呼ぶ `scaffold.py` の旗**。
    一時ディレクトリの本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）で、追加・変更・撤去・分かれた・まとまった・題が変わった・id の付け直し・中間表現が無い・結べないケース・Q&A の回答の変化と根拠・`--to`・止まり方（2）・読むだけ・`scaffold.py --since` の旗の組み合わせを見る。変異は試料を出す塊だけ回す
  - `test-spec-triage.py` - spec-loop の差分の振り分け（`--since --issues`。#2088）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/spec-triage.py` と、それを呼ぶ `scaffold.py` の旗**。
    一時ディレクトリの本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）と、`gh` の出力を真似た JSON（`gh` は呼ばない）で、着手前・周の途中（台帳・開いた PR）・マージ済み（閉じた Issue・マージした PR・台帳）・Issue 無し・撤去・回答だけの差・組み替え（3）・作り直し済み・止まり方（2）・読むだけ・`scaffold.py` の旗の組み合わせを見る。変異は試料を出す塊だけ回す
  - `test-merge-qa.py` - spec-loop の Q&A 表の 3 者マージ（#2089）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/merge-qa.py`**。
    **一時ディレクトリの本物の git リポジトリで、2 つの枝が同じ表へ追記・書き換えして `git merge` が衝突する試料**（陽性対照: 何も設定しないと衝突する）を、`resolve` と `driver` が解くことと、振り直し・衝突（1）・読めない（2）・元のままの行・BOM と CRLF・並びを見る
  - `test-merge-versions.py` - spec-loop の段 5a（#261）の回帰テスト（変異テストを含む）。
    **本体の定数が `references/versions.md` と一致することも見る**
  - `test-diff-versions.py` - spec-loop の段 5c（#263）の版の差分の回帰テスト（変異テストを含む）。
    **出力の全行を期待値と突き合わせる**
  - `test-init-mkdocs.py` - spec-loop の MkDocs の雛形（#266）の回帰テスト（変異テストを含む）。**写し方とフックの描き方と、ほかのプラグインのフックを登録する口（#1098）を見る。
    `mkdocs build` は走らせない**（CI に MkDocs と Material の組が無い）
  - `test-check-frozen.py` - spec-loop の凍結の確かめ（#262）の回帰テスト（変異テストを含む）。
    `test-check-signoff.py` と同じく**一時ディレクトリに本物の git リポジトリとタグを作って**当てる
  - `test-autopilot-ledger.py` - spec-loop の autopilot の台帳（#848）の回帰テスト（変異テストを含む）。
    **一時ディレクトリに本物の git リポジトリと worktree を作って**当て、本体の時刻を差し替える。**`main_worktree` の写しを dev-loop の `ledger.py` と突き合わせる**
  - `test-autopilot-check.py` - spec-loop の autopilot の線と権限の点検（#849）の回帰テスト（変異テストを含む）。
    **`HOME` をテンポラリにし `CLAUDE_CONFIG_DIR` を外し、flag と managed の層をテンポラリのファイルで渡す**——実機の設定を読まない。**許可の判定の写しを dev-loop の `check-unattended-env.py` と突き合わせる**
  - `test-autopilot-start.py` - spec-loop の autopilot の外側のループの起動口（#1944）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/autopilot-start.py`**。
    **spec-loop の `scripts/` を一時ディレクトリに写し、写しの `autopilot-loop.py` を引数を記録する偽物に、長期トークンの起動口を一時の `CLAUDE_CONFIG_DIR` のキャッシュの形に置いた 2 つの版の偽物にする**——本物の外側のループ・`claude`・キーチェーンには届かない。
    点検は本物の `autopilot-check.py`（managed の層は一時のパス）で、要対処で起こさない・`stopped` を点検の後だけ戻す・置いた起動口がいちばん新しい版を選ぶ（bash で走らせる）・置いていないファイルを上書きしないことを見る
  - `test-check-tlc.py` - spec-loop の TLC の前提の確かめ（#912）の回帰テスト（変異テストを含む）。
    **偽の TLC（本物の出力に合わせた 2 つの文字列を出すスクリプト）を絶対パスで呼び、`PATH` の先頭に `command -v` で見つかる偽の `tlc` を置く**——本物の TLC は走らせない（出力の形は見ない）
  - `test-formal-statechart.py` - spec-loop の保存した TLC のモデルの状態遷移図（#1177）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**偽の TLC が、本物の TLC 2.19 と正式版の v1.8.0（#1892）に `-continue -dump dot,actionlabels` を渡して手元で取った出力と状態グラフをそのまま返す**（CI に TLC は無い）。
    **図と TLC の状態グラフが食い違わないことを、状態グラフと反例をテストの側で別に読んで突き合わせる**（状態・遷移・初めの状態・印・経路。突き合わせの側の陽性対照つき）
  - `test-tlc-cache.py` - spec-loop の TLC の結果のキャッシュ（#1881）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/tlc-cache.py`**（と `check-formal-rerun.py`・`formal-statechart.py` の `--cache`）。
    **起動のたびに記録のファイルに 1 行書く偽の TLC で、2 回目に TLC を起こさないこと**と、`.tla`・`.cfg`・TLC のファイル・オプションを 1 つずつ変えると当たらないこと（変えた後の 2 回目は当たる陽性対照つき）・`-dumpTrace`・時間切れ・外への `-dump`・壊れた記録を見る。
    **置き場所は `SPEC_LOOP_TLC_CACHE` と `HOME` で一時ディレクトリに向ける**——利用者の `~/.cache` に書かない
  - `test-tlc-trace.py` - spec-loop の TLC の反例の JSON から trace ケースを作る変換（#1020）の回帰テスト（変異テストを含む）。
    **試料の反例の JSON は本物の TLC（v1.8.0 のプレリリース）で手元で取ったものを埋める**（正式版の v1.8.0 でも同じ JSON だった——#1892）——CI に TLC は無い。出力は本物の `scaffold.py` の `check_trace` に当てる
  - `test-decision-table.py` - spec-loop の決定表の分け方と全組み合わせの抜け・矛盾（#1898）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/decision-table.py`**。
    CLI を一時ディレクトリで `python3 -I` で走らせ、分け方・抜け・矛盾・上限の境（256 件で 0・257 件で 1）・形の違反と、**分け方の性質（不変条件 I10。標準ライブラリの `random`。seed は出力に出す。境の片側を落とす変異で反例が出る陽性対照つき）**、scaffold が写さずに読み込むこと・文書（`spec-ir.md`・`tree.md` の権限・ロールの節・`agents/formal-checker.md`）の指し先を見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-agent-prose.py` - spec-loop の判定役の指示文の目安（#1899）のテスト（変異テストを含む）。**本体は `plugins/spec-loop/agents/*.md` と `references/formal-tlc.md`・`references/formal-calls.md`**。
    判定役の定義 1 つの文字数が README の目安（その行から読む——写さない）以下・Formal Checker の 3 ファイルに 400 字を超える行・語「パス目」・Issue 番号を 2 つ持つ文・コードスパンの外の括弧の入れ子が無いこと・定義の「読むもの」が分けた参照の節を全部名指すことを見る。
    崩した文面（目安を超える本体・401 字の行・経緯・入れ子・名指さない節・README の目安の行を消す）で赤になる変異と、境の陰性対照（ちょうど 400 字・コードスパンの中の括弧・別の文の番号）つき。読むだけ
  - `test-check-alloy.py` - spec-loop の Alloy の確かめ（#922）の回帰テスト（変異テストを含む）。
    **偽の Alloy（Alloy 6.2.0 の `exec` の結果の行の形を出すスクリプト）を絶対パスで呼び、`PATH` の先頭に `command -v` で見つかる偽の `alloy` を置く**——本物の Alloy は走らせない（出力の形は見ない）。
    **引数なし・`gui` の形は偽物でも走らせない**（走ったら印を書く偽物で見る）
  - `test-formal-baseline.py` - spec-loop の形式検査のモデルの書く場所と形の確かめ（#1031）と、モデルのディレクトリの片付け（`cleanup`。#1601）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**一時ディレクトリに本物の git リポジトリとタグを作って**当て、**本体の記録の項目が `references/tree.md` の表と一致すること**と、
    `check-findings-csv.py` が `モデルの保存` の行を実行の行と読まないことも見る。**`検査の重さ`（#1903）は、上限のちょうど半分で通り半分を超える本体・陽性対照で止まる境の両側の試料と、書き漏れ・`.cfg` の無い `.tla`・2 回・形の違いで見る。上限を写さないことは、写しの `check-formal-rerun.py` の `TIMEOUT` を書き換えた試料で見る**。**`cleanup --build`（#1981）は、根の `build/formal-*` が消えること（陽性対照）と、`build/` のほかの名前・追跡されたもの・symlink・symlink の `build/`・入れ子の `build/`・git でない根を消さないことを、走らせた後に残ったパスで見る**。**`--build` に `build/formal-*` の子を渡すと 0 で消えること（#2012。`--build` なしは 1・親が消えなければ 1）と、spec-review・formal-baseline・autopilot の本文と判定役の定義が作業場所を `build/formal-c…` と名指さないこと（名指しを植えると赤になる陽性対照つき）も見る**
  - `test-autopilot-loop.py` - spec-loop の autopilot の外側のループ（#850）の回帰テスト（変異テストを含む。変異は別のプロセスで並列に観測する。
    **CI では `--shard K/N` で変異の観測を複数のジョブに分ける**——#1475。分け方と各シャードで回すものは docstring を正とする。
    **`check-all.py` は既定で `--shard 1/4` だけを回す**——#1556。全部は CI）。
    **偽の `claude`・`osascript`・`security`・`uname` を `PATH` の先頭に置き、本物の `claude` が在る `PATH` の項は外す**。台帳は本物の `autopilot-ledger.py` で作り、
    長期トークンは本物の起動口（`launch-with-long-token.sh`）を偽の `security` で回す。上限の待ちは眠らずに秒数を記録する
  - `test-scaffold.py` - spec-loop の段 4（#219）の回帰テスト（変異テストを含む）。
    **生成した Red テストを実際に `unittest` で走らせ、実装が無ければケースの数だけ失敗し、
    正しい実装で緑になる（陽性対照）**ことを見る。**dev-loop の `references/spec-gap.md` の印と節の写しも突き合わせる**。
    **試料と変異は作業者のプールで同時に当てる**（#1361。`--jobs N`、既定と上限 4。`check-all.py` が入れ子として親の半分を渡す）
  - `measure-trace-validation.py` - 形式検査の**コードのモデルの読み違えを、トレース検証**（動かして取った記録をモデルが再現できるかを TLC で調べる）で見つけられるかを測る実験（#2114。**CI からは呼ばない**——TLC が要る。
    **dev-loop の仕組みではない**）。正本・コード・記録はリポジトリの外に作る。結果と採否は `docs/plans/issue-2114.md`、何を並べ・終了コードが何を意味するかは docstring を正とする
  - `measure-guard-os.sh` / `measure-guard-os-inner.sh` / `measure-guard-os.Dockerfile` -
    ガードを Linux（コンテナ）と macOS の両方で発火させて測る（**CI からは呼ばない**。
    `docker` と `claude` を起こすので課金が発生する）。**probe の一覧は `-inner.sh` に
    1 箇所だけ置く**——2 箇所に置くと、観測された差が OS の差か probe の差か判別できない
  - `test-link-skills.py` / `test-check-description-sync.py` /
    `test-check-plugin-versions.py` / `test-check-diagram-freshness.py` /
    `test-export-diagrams.py` / `test-skill-metrics.py` - 上記の回帰テスト。
    **いずれも実環境を対象にしないことをアサートで担保している**
- `mkdocs.yml` - mkdocs 設定
- `pyproject.toml` - Python 依存関係（uv で管理）
- `.github/workflows/docs.yml` - GitHub Pages 自動デプロイ ＋ 図の鮮度チェック
  ＋ `SKILL.md` の測定値の鮮度チェック
- `.github/workflows/plugins.yml` - プラグインカタログの整合チェック

## 開発コマンド

```bash
uv sync --no-install-project    # 依存関係インストール
uv run mkdocs serve              # ローカルプレビュー (http://127.0.0.1:8000)
uv run mkdocs build              # サイトビルド
```

## 図表の更新

drawio ファイルを編集したら、**書き出しスクリプトで書き出す**。生の CLI を直接叩かない:

```bash
python3 scripts/export-diagrams.py <name>    # 例: architecture（拡張子は不要）
python3 scripts/export-diagrams.py           # マニフェストにある全件
```

書き出し先・形式・倍率は `diagrams/exports.json` が持っている（`docs/images/` 直下と
`docs/images/screenshots/` の両方に散っており、PNG も 2 件ある。**推測で書き出さない**）。
スクリプトは**書き出しが成功してから**指紋をマニフェストに書き戻す。成功の判定は
**終了コード・出力の実在・中身が形式として読めること**の 3 つを全部見る。
**書き出しの前に出力を消す**ので、「在ること」がそのまま「今回書いたこと」の証明になる
（mtime は読まない）。**失敗したら書き出しを書き出し前の状態に戻す**——ただし
復元自体が失敗しうる（書き込み不可など）ので、そのときは戻せなかったことを明示して報告する。

macOS 以外、あるいは draw.io を別の場所に入れている場合は `DRAWIO` で差し替える
（`DRAWIO=drawio`、`xvfb-run` 越しなら `DRAWIO="xvfb-run -a drawio"`）。
**動作確認は macOS でしか取れていない。**

### 書き出し忘れは差分では見えない

**ソースだけ直して書き出しを忘れると、差分を見ても気づけない**——書き出しは差分に現れないので
「変えていない」と見える。`makemigrations --check` に相当するものが無いことが、そもそも
見落としの原因になる（#50）。そこで `diagrams/exports.json` に**書き出し時点の前提の指紋**を
記録し、CI（`docs.yml`）で現在の前提と突き合わせている:

```bash
python3 scripts/check-diagram-freshness.py       # 乖離を検出して非ゼロ終了（--check 相当）
python3 scripts/test-check-diagram-freshness.py  # 歯止め自体のテスト（変異テストを含む）
python3 scripts/test-export-diagrams.py          # 書き出し側のテスト（偽の CLI で失敗を作る）
```

**指紋は 4 つを混ぜている**——ソースの内容・`output`・`scale`・**書き出しの内容**。
式は `scripts/diagram_manifest.py` に**1 箇所だけ**置く（検査側と書き出し側で式がずれると
片方だけ緑になる）。どれが欠けても、次が見えなくなる:

| 混ぜるもの | これが無いと何が見えなくなるか |
| --- | --- |
| ソースの内容 | 図を編集して書き出し忘れた（本来の目的） |
| `output` | 書き出し先を別の実在ファイルに向け替えた |
| `scale` | **マニフェストの倍率だけ書き換えた**（2 → 4 でも指紋が変わらない） |
| **書き出しの内容** | **書き出しそのものが壊れた・書き換えられた**（マニフェストを 1 文字も触らずに起きる） |

**バイト比較（書き出し直して `git diff --exit-code`）は採れない。** 実測で、書き出しのある
12 件を書き出し直したら **6 件しかバイト一致しなかった**——`architecture.svg` は 922x642 で
寸法が一致して 453602B vs 453646B、`mobile-remote-control.png` は 1646x763 で一致して 3 バイト差。
**原因は特定していない**（drawio の版・環境・埋め込む資源のどれが効いているかは確かめていない）。
確かめたのは「**同じソースから同じ引数で書き出してもバイトは一致しない**」という事実だけで、
それだけでバイト比較は偽陽性になると言える。CI に draw.io CLI（+ xvfb）を入れても解決しない。

**残る限界は 2 つ**。どちらも方式の原理的なもので、検出手段が無い:

1. **マニフェストの指紋だけ手で書き換えて実際には書き出さない。** だから**手で指紋を
   書かない**（`export-diagrams.py` を使うことが、この限界に対する実際の歯止め）。
2. **`output: null` のエントリは、ソースを編集しても何も言わない。** 指紋を持たないので
   比較する相手が無い。いま該当するのは `diagrams/clt-dialog.drawio` の 1 件で、
   **書き出しを持たない図はこの仕組みの外にある**。書き出しを作ると決めた時点で
   マニフェストに `output` を書けば、そこから先は見られるようになる。

逆に、**書き出しが壊れた・書き換えられた場合は検出できる**（指紋に書き出しの内容が
入っているので、マニフェストを触らない改変はすべて乖離として出る）。

**新しい図を足すときは、まずマニフェストにエントリを作る**（`output` と、書き出さないなら
`output: null` と `note`）。未登録の drawio は CI でエラーになる——「書き出し忘れ」と
「書き出さないと決めた」を区別できない状態を残さないため。**`fingerprint` は書かなくてよい**——
初回の `export-diagrams.py` が書き込む（書くまでは検査が「`fingerprint` が無い」で落ちる）。

ブランドアイコンは Simple Icons (simpleicons.org) から取得し、base64 で drawio に埋め込んでいる
（`diagrams/icons/` の SVG は素材で、書き出しの source ではない）。

### 同じ形がもう 1 つある — `SKILL.md` の測定値

設計ドキュメント §8.2 は**判断を測定値だけで正当化している節**で、その数字は
`SKILL.md` の節構造に依存する。**`SKILL.md` を編集すると黙って古くなり、差分にも現れない**
——図の書き出しとまったく同じ形（#78）。

**ただし対処は変えている。指紋を突き合わせるのではなく、数字そのものを生成する。**
直近 3 か月に `SKILL.md` を触った 15 コミットのうち **13 が行数を動かしている**ので、
「ずれたら手で直せ」では**税が重すぎる**（20 個以上の数字がある）。

```bash
python3 scripts/skill-metrics.py           # 生成ブロックを書き直す
python3 scripts/skill-metrics.py --check   # 古ければ非ゼロ終了（CI がこれを呼ぶ）
python3 scripts/test-skill-metrics.py      # 歯止め自体のテスト（変異テストを含む）
```

**生成ブロックを手で書き換えない。** **何が守られ、何が守られないかは
[設計ドキュメント §8.2](https://hdknr.github.io/claude-code-setup/plugins/dev-loop-design/#no-split)
の冒頭を正とする**（ここに再掲しない——列挙を 2 箇所に置くと片方だけ古くなる）。

**この「再掲しない」は、実際に破って確かめた。** 最初はここに列挙と件数を書いており、
**その 2 行上で「再掲しない」と宣言していながら**、2 周後に**両方とも古くなった**。

## プラグインの更新

`plugins/` 配下の `SKILL.md` やコマンド定義を変更したら、**バージョンを必ず上げる**。

- `plugins/<name>/.claude-plugin/plugin.json` の `version`
- `.claude-plugin/marketplace.json` の該当プラグインの `version`

**この 2 つの JSON は同じ値に揃える。** バージョンを据え置いたまま中身だけ変えると、インストール済み
クライアントのキャッシュが更新を検知できず、旧い内容のスキルを使い続ける（#33 で実際に発生した）。

さらに **そのプラグインが持つ `SKILL.md` すべての本文にも同じ版を書く**。
**揃える箇所は合わせて 3 種類**（`marketplace.json` / `plugin.json` / `SKILL.md`）で、
CI のエラーメッセージもそう案内する。
**2 行 1 組**で、見出しの直後に置く（理由は下の「version を上げるだけでは届かない」）:

```markdown
<!-- skill-version: 1.2.3 -->
> **このスキルの版: 1.2.3**（プラグイン `<name>`）。
```

1 行目は機械が読む印、**2 行目が利用者の目に入る側**で、こちらが本体。
`check-plugin-versions.py` は**両方**を検査する（片方だけだとエラー）。
可視テキストは**行頭が `> **このスキルの版: `** であることまで見る（散文の途中に同じ
文字列があっても数えないため）。**コメントやコードフェンスで囲って無効化した記載は
そもそも数えない**——「読者には見えないのに CI は緑」を防ぐのはこちらの仕組み。

刻み方は semver に従う。

| 変更の性質 | 上げ方 | 例 |
| --- | --- | --- |
| 能力・手順の追加 | **minor** | 手順に新しい任意ステップを足す |
| 不具合・記述の修正 | **patch** | 指示の誤りを直す・typo |
| 既存の使い方が壊れる変更 | **major** | 引数や必須前提の変更 |

**版が 0.x のプラグイン（いまは `spec-loop`）は、壊れる変更も minor で上げる**——semver の 0.x の扱いに従い、
1.0.0 は安定版を宣言するときに上げる。**壊れる変更を minor で入れるなら、移行の手順を原本（`references/`）に書く**
（例: #289 でパスの変数の決まりを足した 0.13.0。移行は `spec-loop` の `references/spec-ir.md`。#319）。

### version を上げるだけでは届かない

**version bump は必要条件であって十分条件ではない。** 利用者側のマーケットプレイスのクローンが
導入時のコミットで**凍結したままになる**——実測では、**カタログを読み直すまで
`list --available` が返す版も説明文も古いまま**だった。

実測（#63 / #74 / #77）: `dev-loop` は **1.0.0 のまま 6 週間以上**使われていた。
インストールは **2026-07-29**（`installedAt`）、クローンは **`0b22552` / 2026-07-21** で凍結。
その間に **1.9.1** まで上げていたが、**1 度も届いていなかった**。
#33 の対策（version bump）だけでは防げていなかったことになる。

**2 つの日付は別のものを指す。** `installedAt` が **07-29**、クローンのコミット日が **07-21**。
#63 は「2026-07-29 の**コミット**のまま」と書いており、**誤っていたのは日付ではなく「コミット」
という語のほう**だった（#76 で「07-29 は誤り」としたのは言い過ぎ）。**どちらの日付か明示する。**

**#63 の対策（本文に版のバナーを刻む）は、この経路では効かなかった。** バナーを入れたのは
**1.7.1**（`ff8920d` / #67）で、凍結しているのは 1.0.0 なので、**バナー自体が届いていない**——
**対策が届くには対策より後の版が届いている必要がある**という循環になる。
代わりに **`claude plugin list --json`**（入っている版を返す。バナーを持たない版にも効く）を
第一の確認手段として案内する。

**2026-09-11（#77）に、解除できることを初めて実証した**——`claude plugin marketplace update` →
`claude plugin update` で **1.0.0 → 1.9.1**。#63 も #74 も「凍結している」ことしか
確かめていなかった。

**手順・確認方法・確かめていないことの範囲は公開ページを正とする**（ここに再掲しない）:
<https://hdknr.github.io/claude-code-setup/plugins/#updating>

要点だけ:

- **更新は `claude plugin update` で足りる**（2026-09-13 に実測）。
  **取り直しは必須ではない**——`plugin update` が**自分でカタログを取り直す**。
  ただし `marketplace update` を先に走らせても害は無いので、案内は 2 段階のままにしてある。
  **判定と更新は分けられない**——最新でなければその場で更新される。
  なお `--available` に **`dev-loop` は現れない**（理由は不明。「入っているから」ではない——
  入っている 12 件のうち 7 件は出る）ので、少なくとも `dev-loop` については比較に使えない。
- **`autoUpdate` の設定手段は複数ある**（`/plugin` の画面・`known_marketplaces.json` の
  直接編集・settings の `extraKnownMarketplaces`）。**実測したのは 2 番目と 3 番目**で、
  **非対話の `claude plugin` には項目が見当たらない**（`marketplace` 配下を含む 18 枚の
  `--help` を確認）。**`known_marketplaces.json` は真の出所ではない**
  ——settings の宣言が最優先で、**そこへ実際に書き戻される**（2026-09-14 に両方向で実測）。
  **未設定でも名前で既定が決まる**分岐があり、**`claude-code-setup` はその一覧に入っていない**
  ので、設定しなければ自動更新されない。
  **有効にすると掃引の対象に入る**（2026-09-13 に実測。有効 5 件が一斉に進み、無効 4 件は
  動かなかった。`claude-code-setup` は 2 日止まっていたのがフラグを立てた直後に加わった）。
  **ただし確かめたのは「取り直しに行く」ところまで**——新しいコミットを引くところ・
  走る間隔は測っていない。**発火条件は特定できていない**——2026-09-14 に
  `claude plugin list` でも `-p` の起動でも `lastUpdated` が動かなかった。
  **ただしこれは「発火しない」の証拠ではない**——`plugin list` のログはプロセスの生存
  0.13 秒（38 行）しか覆っておらず、条件も #80 とは違う。**発火を「必ず起きる」と書かない。**
- **リポジトリ側からできるのは「気づける材料を置くこと」まで**——**`autoUpdate` は例外で、
  リポジトリの `.claude/settings.json` から宣言できる**（2026-09-14 に実測。一度「できない」と
  書いて撤回し、次に「試していないので書かない」に退き、今回動かして決着させた）。
  **書き込み先は利用者全体の `known_marketplaces.json` で、宣言を消しても残る**——
  つまり**リポジトリが利用者のクライアント状態を恒久的に書き換えられる**。
  **条件と、確かめていないことの範囲は公開ページを正とする**（ここに再掲しない）。
  更新の実行と再起動はクライアント側で確定。

### キャッシュに在ることは、読み込まれることではない

**降りてきているのに古いほうが読み込まれる形がある**（#120）。
2026-09-18、キャッシュに **1.16.0 が在り、リポジトリと 1 バイトも違わない**のに、
起動したのは **1.15.0** だった。**#63 / #74 / #77 で記録した「クローンが凍結して降りてこない」
形とは別物**なので、`marketplace update` → `plugin update` の**説明**は当たらない
（**対処のほうは変わらない**——下記）。

**読み込まれる版を決めているのは `~/.claude/plugins/installed_plugins.json` である**
（2026-09-20 に実測）。**プラグイン 1 件につき `installPath` が版のディレクトリを 1 つ名指しし、
`version` と `gitCommitSha` を併せ持つ。**
**キャッシュの側は積み上がる**——手元では `cache/claude-code-setup/dev-loop/` に
**13 版**が残っていて、**記録が名指ししているのはそのうち 1 つだけ**だった。
**`claude plugin list --json` が返すのは、この記録の側である。**

**確かめていないこと**——**記録を書き換えたら読み込まれる版が変わるか**は**測っていない**
（実環境の状態を壊すことになるので回していない）。**2026-09-18 に記録が何を指していたかも
遡って見られない。** だから**「1.15.0 が選ばれた理由」は書かない**——
**言えるのは「選んでいるのはキャッシュの最大版ではない」まで。**

**対処は変わらない。** `plugin update` は**記録を進める操作**なので、
「降りてきていない」場合も「降りてきたが記録が古い」場合も同じ手で済む。
**変えたのは診断のほう**で、`SKILL.md` のバナーから「キャッシュが更新されていない」という
断定を外した。

**副産物: 新しいコミットが実際に引かれた 1 例が取れた。** 2026-09-20、main に PR #125 が
入った（**03:26:43Z**）あと、**03:45:40Z** に `installed_plugins.json` の
`gitCommitSha` が**そのマージコミット**に、`version` が **1.18.0 → 1.18.1** に進んでいた。
**上の「新しいコミットを引くところは測っていない」は、この 1 例で埋まった。**
**ただし何が発火させたかは特定していない**——**この 19 分の間に人間のマージ操作と
別セッションの起動があり、交絡している。** **「自動で引かれる」と書かない。**

**常に最新を使いたい場合は、プラグインではなく symlink 経路を選ぶ**——
`scripts/link-skills.sh` で `~/.claude/skills/` に張れば、リポジトリを `git pull` した時点で
反映される（キャッシュを経由しないため、構造的に古くならない）。
**ただしスクリプトは自分の位置からリポジトリを解決して絶対パスで張る**ので、
**worktree から実行するとその worktree に固定される**。メインの作業ツリーから実行すること。

この整合は CI（`.github/workflows/plugins.yml`）で機械的にチェックしている。ローカルでも確認できる:

```bash
python3 scripts/check-plugin-versions.py            # version の一致（3 箇所）・カタログ構造
python3 scripts/check-version-bump.py origin/main   # bump 漏れ（PR の差分に対して）
python3 scripts/check-description-sync.py origin/main   # description の同期漏れ（同上）
python3 scripts/test-check-plugin-versions.py       # 版チェックの歯止め自体のテスト
```

### 並行する周は、同じ版に上げて衝突する

**同じプラグインを触る周が並行していると、先にマージされた周が、こちらと同じ patch 版に上げている。**
**cruise の周では、親は版を割り当てず、マージの直前に子が取り込みと上げ直しをする**——cruise の `references/parallel.md` の「版とマージの順」を正とする（#531）。
#211 の周では**これが 2 回起きた**——こちらが上げた版に、main が #222（1.38.5）と
#210（1.38.6）で先に到達した。2 回目は PR が `CONFLICTING` になり、
**`gh pr checks` が `no checks reported` を返して CI が 1 本も走っていなかった**
（取り込んで push したら走った）。**PR を作っただけでは、CI が回ったことにならない。**

**取り込むときは、版をもう 1 つ上げる。** **両側が同じ値に上げていると、版の行は
衝突せずに自動でマージされる**——**マージが通ったことは、版が正しいことを意味しない。**
取り込んだあとの版は main と同じ値なので、**中身を変えたのに版が据え置きの状態**になっている。
#211 の周で 2 回とも行った手順:

1. `git merge origin/main`
2. **生成ブロック（設計ドキュメント §8.2）が衝突したら、main 側を取ってから
   `python3 scripts/skill-metrics.py` で書き直す**——手で両側を混ぜない（生成ブロックは手で書かない）
   - **衝突は塊ごとに解く。`git checkout --ours`／`--theirs` でファイルごと取らない**——**衝突していない側の変更まで捨てる。**
     #368 の周では、版の行だけが衝突した 7 ファイルを `--ours` で取り、**main（#288）の `SKILL.md` の本文の変更を落としかけた**。
     **戻すなら `git checkout -m -- <ファイル>`**（衝突の印を付けた状態に作り直す）。4 番目の「正味の差分」で気づける
3. **版を次の patch に上げる**（`marketplace.json`・`plugin.json`・`SKILL.md` の 2 行）
4. `git diff origin/main` で、**main との正味の差分がその周の変更だけ**であることを見る
5. **PR を出した後のマージ直前の取り込みなら、ローカルの `check-all.py` は回さない**（#831。衝突の有無・中身に依らない）——
   `python3 scripts/check-plugin-versions.py` と `python3 scripts/skill-metrics.py --check` の 2 本だけ回して push し、
   `gh pr checks <n>` で **PR 側の CI が全部通る**のを見る。落ちたら直して push し、もう 1 度 CI を待つ（直しの中身に応じて、そこでローカルの `check-all.py` を回すのはよい）。
   **マージの直前に、PR の先端が main の先端を含むことを、`git fetch` してから `git merge-base --is-ancestor origin/main <PR の先端>` で確かめ、含まなければ取り込み直す**（`mergeable` は先端が main より古いだけなら `MERGEABLE` のまま）。
   **理由と、省かないものは下の「歯止めは毎回全部回す」を正とする。** PR を出す前の取り込みなら、`check-all.py` を回してから push して PR を作る

**取り込んだ main が足した歯止めは、その時点からこの周にも掛かる**——版の衝突が無い取り込みでも同じである。
#389 の周では、main 側の #384（PR #399）が足した `check-plan-counts.py` が取り込んだ直後に落ちた
（``件数の行（`- この周の起票: N 件`）が無い``）。**件数の行の規約そのものは、周を始めた時点の
`SKILL.md` 手順 7・8 に既にあった**（マージの前に書く）——マージの前に書くはずだった行が、**この検査が周の途中の計画ファイルも見る**ので、
取り込んだ時点から要るようになった。**落ちた検査の出力は自分の周のファイルを名指しするので、その検査が
取り込みで入ったことは出力からは分からない。** **マージ直前の取り込みではローカルの `check-all.py` を回さない**（上の 5）ので、
これに当たるのは PR 側の CI である——CI が自分の周のファイルを名指しして落ちたら、下の差分で取り込みで入った検査かを見る。
取り込みで増えた検査は、**取り込む前に**見る:

```bash
git diff --name-status --no-renames HEAD...origin/main -- scripts/ 'plugins/*/scripts/*'
```

- **3 点（`...`）なので、周の側の変更は出ない。** **取り込んだ後に走らせると、取り込んだ分は出ない**——周を切った点が進むので。
- **取り込んだ後なら、その merge コミットを `<merge>` として `git diff --name-status --no-renames <merge>^1 <merge> -- scripts/ 'plugins/*/scripts/*'`**
  （直近なら `git log --merges -1 --format='%H %s'`。**件名で自分の取り込みだと確かめる**）。
  **`ORIG_HEAD HEAD` では見ない**——取り込んだ後に周がコミットすると、`ORIG_HEAD` は動かないまま、そのコミットが取り込んだ分に混ざる。
  **後の操作で `ORIG_HEAD` 自体も動く**——「Already up to date」の `git merge` の後は HEAD と同じになって出力が空になり、
  `git reset --soft` の後は周のコミットを指して、取り込んだ分は 1 行も出ず、周がコミットした変更の逆（`D`）だけが出る（#412。一時リポジトリで実測）。
- **パスはクォートし、末尾を `*` にする。** `'plugins/*/scripts/'`（末尾が `/`）は `plugins/` の下に 1 件も当たらない。
  **クォートしないとシェルが手元に在るファイルだけに展開する**——取り込む前の形では main が足したファイルが（手元に在るプラグインの中でも）落ち、
  取り込んだ後の形でも `plugins/dev-loop/skills/dev-loop/scripts/` のような入れ子は落ちる（クォートすれば git の `*` は `/` を跨いで当たる。bash・zsh で実測）。
- **`A` が足した、`M` が変えた、`D` が消したファイル**である。**`--no-renames` を外すと、足した検査が消えたファイルの改名（`R`）として出ることがある。**
  **検査でないスクリプトも出る**ので、検査かどうかは名前と中身で見る
  （#389 の取り込み `47a45e9` では 8 件が出て、足した検査は `check-plan-counts.py` とそのテスト）。

**取り込んだ main が変えた値の上に、周のコメントや主張の根拠が乗っていることがある。**
#431 の周では、main 側の #434（`22fd99f`）が `test-check-all.py` の待ち合わせの時間切れを、直書きの 2 秒から定数 `BARRIER_WAIT`（0.5 秒）に縮めていた。
周の側のコメント「相手を 2 秒待つ」（`501b01a`）は、取り込んだ時点で偽になった（直したのは取り込みの `c5b9f57`）。
**根拠を書いたコメントは値とは別の行にあるので、衝突の印が付くとは限らない**——その取り込みの衝突は 2 塊で
（`BARRIER_WAIT` を足した行と周が隣に足した行、`.format(…, wait=BARRIER_WAIT)` の行と周が消した行）、
`2` を使っていた行（`end = time.time() + 2`）は衝突せずに書き換わり、**周のコメントの行には印が付かなかった**
（`git merge-tree --write-tree 6cccb71 2bfd29a` で再現。git 2.38 以降）。
**衝突の塊を解くだけでは、古い値を前提にしたコメントは見つからない。** 取り込んだあとは、
その merge コミットの `<merge>^1 <merge>` の差分で **main が変えた値**を見て、その古い値を周の差分の中から探す（`git grep` など）。

**PR を作ってからマージされるまでの間にも、main は進む。** マージの直前に
`gh pr view <n> --json mergeable` を見る。

### 歯止めは毎回全部回す

**1 本ずつ選ばない。** コミットする前に、**これ 1 本**を回す:

```bash
python3 scripts/check-all.py        # 歯止めと回帰テストを全部（本数は出力が言う）
```

**入力が変わっていない回帰テストは `CACHED` になる**（#1151）——飛ばすかを決めるのは人ではなくハッシュなので、
この節の「選ばない」とは食い違わない。**`CACHED` は回していない**（`OK` と数えない）。全部回したいときは `--no-cache`。
**取りこぼしうる形と、何を入力に数えるかは `check-all.py` の docstring を正とする。**

**変異は一部を間引く**（#1556）——`--shard K/N` を受け、PR 側の CI が全シャードを回している回帰テストには、既定で `--shard 1/4` を渡して
変異の 1/4 だけを当てる。**間引くテストを選ぶのも人ではなく宣言（`THINNED`）なので**、この節の「選ばない」とは食い違わない。
**手元の緑は変異の全部ではない**（集計の `変異を間引いた:` の行が言う）——全部は PR 側の CI が当てる。手元で全部当てたいときは `--all-mutants`。
**何を間引き、何が変わらないか（どのシャードでも全件で見る検査・`check-mutation-claims.py`）は `check-all.py` の docstring を正とする。**

**「この編集はあの検査に関係ない」という判断が、この型の事故を作る**
——**関係の有無を判断する側が間違える。** #110 の周では、直前の編集のあと
**7 本のうち 2 本しか回さずにコミットして CI を割った。落ちたのは回さなかったほう**で、
しかも計画ファイルの 2 行上には**「OK」という自己申告**が残っており、
**申告と実測が食い違っていた**（#117）。

**そして、手元で緑にしても PR は赤のままでありうる。** **push したあと `gh pr checks <n>` で
PR 側を見る**——**ローカルの緑を根拠に「緑」と報告しない。**
#110 の周では、CI を割ったあとローカルで直したが **push しておらず、
人間に訊かれるまで PR は赤のまま**だった。**届いていないことは症状として出ない。**

**例外は、PR を出した後のマージ直前の main の取り込みだけである**（#831。利用者 2026-11-04）——取り込みと版の上げ直しの後は、
衝突の有無・中身に依らずローカルの `check-all.py` を回さず、`check-plugin-versions.py` と `skill-metrics.py --check` の 2 本
（軽く、版と生成ブロックの手当ての誤りをすぐ見つける）だけ回して push し、**PR 側の CI が全部通ることで確かめる**
（手順は上の「並行する周は、同じ版に上げて衝突する」の 5。cruise では `plugins/dev-loop/skills/cruise/references/parallel.md` の「版とマージの順」が同じことを決めている）。

- **#110 の型の代償を、この取り込みに限って受け入れる。** #110 では、回さなかった検査が PR 側の CI で初めて落ち、PR が赤になって CI の 1 往復を払った（マージの前に CI が止めたので、配布はされていない）。この取り込みの後に起きうるのも同じ形で、それを承知で速さを取る。
  **配布を防いでいるのは、マージの前の PR 側の CI である**——CI（`plugins.yml`・`docs.yml`）は PR の先端（取り込んだ後の形）で同じ検査を回し
  （`check-all.py` に収録した検査が CI にもあることは `test-check-all.py` が見る）、マージの前に先端が main の先端を含むことと `gh pr checks` が全部通ったことを確かめる
  （上の 5。cruise では親が `parallel.md` のとおり）ので、CI が見たものがそのままマージされる。取り込みの後のローカルの `check-all.py` が担っていたのは、落ちたときに CI の 1 往復（約 6 分。#929 で `plugins.yml` をジョブに分けた後の run 42732175841・42736693734・42742968130・42743663412 で 5 分 44 秒〜6 分 56 秒）を省く速さだけで、
  並行する周では順番待ち（`run-serial.py`）の損のほうが大きい（#793 の cruise では main が進むたびに取り込み直しが続き、PR #801 は 3 回だった）。
- **省くのはこの取り込みだけである。** 周の実装・関門の直しのコミットの前は、今までどおりローカルで `check-all.py` を回す。
  PR 側の CI が落ちて直したときも、直しの中身に応じて回してよい。
- **ローカルの緑を根拠に「緑」と報告しない（#110）のは変わらない**——マージの前に PR 側の CI を見る。
- **後続の周の `check-all.py` に任せる（PR 側の CI も見ない）形は採らない**——後続が気づくのは、前の PR がマージされて配布された後になる。

**`check-all.py` が守らないものは docstring を正とする**（ここに列挙しない）。

### ガードの挙動を別の OS で測る

worktree 隔離セッションのガードについて、**#122 の前半で「他の harness 版」、後半で
「他の OS（Linux・コンテナ）」を測った**。手順と結果は
[#122](https://github.com/hdknr/claude-code-setup/issues/122) を正とする（ここに再掲しない）。

```bash
docker build -f scripts/measure-guard-os.Dockerfile -t guard-probe:2.1.278 \
  --build-arg CLAUDE_VERSION=2.1.278 scripts/   # 像を作る（1 度だけ）
bash scripts/measure-guard-os.sh <出力先>          # Linux（コンテナ）
bash scripts/measure-guard-os.sh --host <出力先>   # macOS（このホスト）
python3 scripts/test-collect-guard-rejections.py  # 収集側のテスト
```

**認証はマウントでは渡らない**——`~/.claude` も `~/.claude.json` も
マウントしたうえで `Not logged in` になる（**macOS の資格情報は Keychain にあり、
ファイルとして存在しない**）。**`claude setup-token` の長期トークンを
`CLAUDE_CODE_OAUTH_TOKEN` で渡す。**

**拒否 0 件は「拒否されなかった」ではない。** 測定が成立していない場合も同じ 0 件が出るので、
**通るはずの形（陽性対照）が通ることを併せて見る**。スクリプトは
**出力先が空でなければ断り**（回し直しで二重計上するため）、
**0 件なら非ゼロで終わる**。

**この比較が main/sidechain の構成で交絡していないかは、あとから測った**（#159）——
**両 OS とも拒否はすべて main-chain で、sidechain は皆無だった**ので、
**#122 の比較の解釈に条件は付かない**。**内訳と、確かめていないことの範囲は
[#159](https://github.com/hdknr/claude-code-setup/issues/159) を正とする**（ここに再掲しない）。
**測り直しは要らなかった**——**出力先を残しておけば、あとから別の切り口で数え直せる**
（コンテナ側は `PROBE_COPY_TRANSCRIPTS=1` が持ち出した記録、ホスト側は `--cwd-prefix`）。
**scratchpad に置くと消える**ので、残す気があるならリポジトリの外の安定した場所を指すこと。

**Windows と実機 Linux では測っていない。** **#122 は閉じた**（2026-09-21）——
**題（「測る手段が無い」）は両軸とも成り立たなくなり、残る 2 件に寄りかかっている主張が
1 つも無い**（`references/guard-rejections.md` が「OS に依らないと読んではならない」
「測ったのはコンテナ」「Windows は測っていない」を必須の印つきで持っている）。
**実機で問題が起きたら、その時点で起票する。**

### `SKILL.md` は条件つきの節を `references/` に出す

**`SKILL.md` は周のあいだ毎リクエスト再課金される起点に載る**（#103 / #108）。
**条件が立ったときだけ要る節は、`references/` に出して起点から外す**（#136）。

**参照が起点に載らないことは実測してある**（2026-09-20）——印を並べた参照ファイルを持つ
probe スキルを `claude -p` で起動し、**トランスクリプトに印が現れないこと**を数えた。
**プロジェクト配下の素のスキルでも、`--plugin-dir` のプラグイン経路でも 0 回**だった
（本文は 1 回出るので、スキル自体は起動している）。

**ただしこれはハーネスの現在の挙動であって、約束ではない。**
**将来変わったら、この設計は黙って効かなくなる**——**検出手段は無い**
（CI は `claude` を起こせない）。**「載らない」を前提に規範を薄くしすぎないこと。**

**`references/` は原本の一部である。** `（必須）` はそこでもそのまま効き、
`check-norm-markers.py` の原本は**スキルのディレクトリ**（`SKILL.md` ＋ `references/*.md`）に
一般化してある。**除外にしていない**——除外すると移設先が無検査になる。

**委譲文は `prompts/` に置く**（#136 段 2）——`prompts/verifier.md` と
`prompts/review-handoff.md`、実装役の `prompts/implementer.md`（#391）。**圧縮のためではない**（実測で `SKILL.md` は 411 文字**増えた**）。
**毎周の書き起こしを止めるため**で、実測では 1 周のうちに同じ趣旨の委譲文を **6 回**手書きし、
**そのたびに内容が揺れていた**。**「渡したか」を機械で見る足場にもなる。**

**`prompts/` では必須マーカーを使わない。** あれは**dev-loop の著者が守る規範**の印で、
**`prompts/` はサブエージェントへの指示文**である。混ぜると「どちらに向けた必須か」が
読めなくなる。

**段 4 では D（重複した規範の集約）をやめた**——**測ると割に合わなかった。**
`原則` は 3,645 文字（当時の 5.5%）しかなく大半が既に指し先付きで、
**得られるのは 2〜3% の一方、規範の書き換えという最も危険な操作**になる。
**代わりに、条件つきの塊がまだ 2 つ残っていた**ので、段 1・3 と同じ手を当てた
——**ガードに拒否されたときの対処**（手順 6・101 行）と、
**信頼できない入力の疑う形と委譲先の数え方**（原則・39 行）。

**入場と PR 前提条件もスクリプトにした**（#136 段 3）——`prepare-worktree.sh` と
`check-pr-preconditions.sh`。**手順 4 の入場は #96 / #110 / #113 で繰り返し穴が見つかったのに、
テストが 1 本も無かった**。**いまは変異テストで押さえている**（`MUTATIONS` の変異の数は `test-worktree-scripts.py` の出力が言う——スクリプトごとに「守る」の行数と等しいことはテスト自身が見る。2 本の合計では見ない。#595）。

**`EnterWorktree` / `ExitWorktree` はスクリプトから呼べない。** だから
**スクリプトは素の git で済む部分だけ**を担い、**入場そのものは道具に残す**
——**道具の意味論は散文にしか書けない。**

**`skill-metrics.py` は両者を分けて出す。** 混ぜると、**節を移しただけで「減った」と
読める数字**が出る（内容は 1 行も減っていないのに）。設計 §8.2 は**この数字だけで
判断を正当化している**ので、**分けないと論証の前提が黙って入れ替わる。**

### 振る舞いを Eval で当てる

**歯止めはどれも構造を見ている**（版・マーカー・指し先・件数）。**`dev-loop` の振る舞い**
——再開の周で既存の worktree に入るか、など——は、`plugins/dev-loop/evals/` のケースを
`claude plugin eval` で当てる（#181）。**陽性対照と一緒に回し、要約まで出す 1 コマンドがある**（#190）:

```bash
python3 <worktree の絶対パス>/scripts/run-dev-loop-evals.py   # 本物のケースと対照を回して要約
python3 scripts/run-dev-loop-evals.py --dry-run                # 組むだけ（課金しない）
python3 scripts/run-dev-loop-evals.py --summarize <aggregate-result.json>   # 既存の結果を要約
```

**対照はリポジトリに置かない**——プラグインを**リポジトリの外に複製し、その中で本物のケースから組む**
（違うのは `name` と `prompt` だけ）。**要約はそのまま計画ファイルか PR コメントに貼る。**
**終了コードは「期待と違う」と「判定できなかった」を分ける**（中身は docstring を正とする）。

**1 回およそ $1.5**（本物のケース $1.4・対照 $0.1）。**CI からは呼ばない。**

**worktree 隔離セッションからは起動できない**——ガードが `claude plugin eval` を shell の `eval` と
読んで拒否する（Bash からも `!` 前置からも。#181）。**別の端末で、worktree の絶対パスを渡して回す**
（相対パスのまま main の作業ツリーで走らせると「No eval cases found」になる）。

**ケースが何を判別するかは、ケースの冒頭のコメントを正とする。** 性質だけ言えば、
**修正前の版で赤になることを実際に確かめた grader だけが、回帰を捕まえると言える**
——**ただし赤になった理由まで見る。** 修正前の版で落ちても、**落ちた理由が「修正前の版に
その道具や記述が無いから」なら、それは振る舞いではなく、物の有無を見ている**
（最初のケースがそうだった。中身はケースの冒頭）。

**scaffold を手で走らせない。** cwd のリポジトリに `git config user.*`・コミット・worktree を
書き込む——**`git config` はリポジトリ共有の `.git/config` に入るので、全 worktree に効く**
（#181 の周で著者が実際にやった）。scaffold は**空でないディレクトリ**と、**`HOME` 以外を根とする
リポジトリの中**では断る（eval のワークスペースは一時 `HOME` のリポジトリの下の空のディレクトリ）。
**どのリポジトリにも属さない空のディレクトリでは走る**——試すならそこで。

**サンドボックスの中の `git` は、ホストの設定（`PATH` と、そこに在る git）に左右される**（`PATH` の先頭のものが選ばれるとは限らない——下の段落）。#181 の周では
`/usr/local/bin/git` が切れたリンクで、**子の `git` が `can't exec` で失敗した**
（修正前の版を当てた回の trace で確認）。**現行の版はその設定でも 4/4（当時の grader 4 本。C3）だった**が、
その回の trace は消えており、**正しく再開したのか、探せずに止まったのかは確かめていない**
——**何もしないことは「作らない」と同じに見える。** **通ったら trace を見る**（`--keep-temp`）。
人が Homebrew の git を入れた後（2026-10-04）の回し直し（C4）も 4/4 で、こちらは trace で git が動き、既存の worktree から再開したことを確かめた（`docs/plans/issue-181.md`）。

**macOS で git が Xcode（xcrun の shim）越しにしか無いと、サンドボックスの中で `git` が動かないことがある**（#274・#832）。
#274 の周（2026-11-04）では、サンドボックスの中で xcrun がキャッシュ（`/var/folders/...`）を書けず、Xcode の実体も読めずに
`Failed to locate 'git'` になり、**git を使うスキル（proposal の照合など）はそこで止まった**。
**同じホストで Homebrew の git（`brew install git`。`/opt/homebrew/bin` は `PATH` に入っていた）を入れた後は動いた**——
**利用者の環境を変える操作なので、入れるなら利用者に確かめてから。** 入れた後に観測したのは次の 3 つまでで、**仕組みは推定である**
（`/opt/homebrew/bin` を `PATH` から外した対照は取っていない）:
シェルが選ぶのは shim のまま（`which -a git`・`type -a git` は `/usr/bin/git` だけ。理由は確かめていない）、
サンドボックスの中の `xcrun --find git` は `/opt/homebrew/bin/git`、shim 越しの `git --version` は Homebrew の版（Xcode の版ではない）。
**shim 越し（素の `git`・`xcrun`）で呼ぶたびに `couldn't create cache file` の行が出るが、終了コードは 0 だった**（`/opt/homebrew/bin/git` を直に呼んだ行では出なかった。出力は 1 つのファイルにまとめて見たので、どちらの流れに出たかは見ていない）。
**回す前に、git だけを走らせるケースで陽性対照を取る**——プラグインをリポジトリの外に複製し、**素の `git`** で `git --version` と `git tag` の出力をファイルに書かせ、
**タグ名**を regex で見る（版の文字列だけでは、どの git が動いたかも、素の `git` が動いたかも決まらない。1 回 $0.2 前後。ケースの全文は `docs/plans/issue-832.md` の「陽性対照のケース」——scaffold の断る判定ごと写す）。
**記録の上では、動かなかった回は Homebrew の git が無かったとき、動いた回は在ったとき（か、在ったはずの時期）である**——
#181 は切れた `/usr/local/bin/git` のリンクで動かず、周の途中（2026-10-04）に人が `brew install git` を入れた後の回は xcrun の行が出ても動き、
#183（その翌日の 2026-10-05。在ったかは確かめていない）も動き、#274（`/opt/homebrew/bin/git` が無かった）は動かなかった。
**Homebrew の git はいつの間にか無くなっていることがある**（10-04 から 11-04 の間に無くなった。経緯は記録に無い）ので、**前に動いたことを当てにせず、回す前に対照を取る**。

### トークン使用量を測る

#92 で「1 周の重さを減らす」規範を入れたが、**効果を測る手段が無かった**——
受入基準の「トークンが実際に減ること」は**未証明**のまま人間レビューに回している。
#95 で測る側を置いた（**CI からは呼ばない**。入力がリポジトリの外にある）:

```bash
python3 scripts/token-metrics.py --since 2026-09-01          # 週次の推移
python3 scripts/token-metrics.py --split                     # dev-loop の周とそれ以外
python3 scripts/token-metrics.py --per-cycle                 # dev-loop の周ごと
python3 scripts/token-metrics.py --elapsed                   # 周の経過時間を区分と関門に分ける（#169）
python3 scripts/token-metrics.py --list-repos --repo project  # 先に何に当たるかを見る
python3 scripts/test-token-metrics.py                        # 歯止め自体のテスト
```

**絞る前に `--list-repos` を見ること。** `--repo` は部分一致で、**広すぎることがある**。
**worktree も別プロジェクトとして記録される**（`<repo>--claude-worktrees-<name>`）ので、
寄せたいなら `--merge-worktrees`。

**このスクリプトを作る過程で、設計 §8.3 の表の誤りが分かった**
（1 応答が複数行に書かれ、各行が `usage` を再掲する）。**どの数字がどれだけ影響を
受けるかは
[§8.3 の訂正](https://hdknr.github.io/claude-code-setup/plugins/dev-loop-design/#miscounted-rows)
を正とする**。一度ここにも率を書いており、**2 行下でリンクしている先と食い違った**
（「約 1.8 倍」対「1.7 倍」。#95 の 4 パス目）。
**数え方の落とし穴は docstring を正とする**（同上）。

**`--per-cycle` は「起点」も出す**（#103）——**その周の最初の応答が既に抱えていた文脈**で、
system prompt・道具定義・`CLAUDE.md`・メモリ・スキル本文が入る。
**1 ターンも仕事をしていない時点の文脈**であり、**リクエストごとに再課金される**ので、
「起点比」＝ 起点 × req が周の加重に占める割合を併せて出す。

**起点比はリポジトリで大きく違う。** **どの母集団の値かを必ず添えること。**
**取り方と近似の範囲は docstring を正とする**（`session_floors` / `floor_share`）。

**一度出した「周の 30%」は誤りだった（#108 で訂正）。** 親の起点を、それを払っていない
**サブエージェントのリクエストにまで課金していた**——委譲先は自分の起点を持つ。
実測で **1.65 倍の過大**（中央値 29.3% → **17.8%**）。**#101 / #102 / #103 の
根拠に使った「30%」は、この誤った基準の値である**。
**誤りの中身と、残る近似の向きは `floor_share` の docstring を正とする。**

**`--since` が周の途中に落ちると起点は出ない**（`–（先頭が範囲外）`）。
残っているレコードの先頭は周の途中なので、そこを起点と呼ぶと 100% を超える値が出る。
**近い値で代用しない。**

**周を `Issue` 番号で束ねる**（`--per-issue`、#108）。`--per-cycle` は周を
`(repo, session)` で数えるので、**`/clear` で割ると 1 周が 2 周になり、
per-session の会計では「軽くなった」と必ず出る**。割った周のトークンを見るときは
`--per-issue` を使う。**番号が取れない周は束ねず、件数だけ別に出る**（黙って寄せない）。

**スラッシュ起動は `Skill` の tool_use として残らない。** 検出は起動形
（`<command-name>`）も見る。これが無いと、**`dev-loop-verifier` を呼ぶ手順 5 まで
周が存在しない**——実測で **dev-loop の周 120 本のうち 60 本が丸ごと欠けていた**（#108）。

### 規範の原本は、スキルのディレクトリだけ

**dev-loop の規範は、スキルのディレクトリの中にしか書かない**——
`SKILL.md` と `references/*.md` である（#136 で `references/` に出した。
**起点から外すためで、規範として弱いからではない**）。
`plugins/dev-loop/README.md` も公開ページも設計ドキュメントも、
**指すだけで列挙を持たない**。

**一度ここを「`SKILL.md` だけ」のままにして、`/code-review` に反証された**
——**同じファイルの別の節が「`references/` は原本の一部である」と書いており、
2 つの節が食い違っていた。** **#138 の歯止めは数を伴わないので、これは捕まえられない。**

**経緯（なぜ検査が要ったか）と実測は
[設計ドキュメント §8.1](https://hdknr.github.io/claude-code-setup/plugins/dev-loop-design/#miscount)
を正とする**（ここに再掲しない——**話を 2 箇所に置くのが、この規約が直した形そのもの**）:

```bash
python3 scripts/check-norm-markers.py       # マーカーが原本の外にあれば非ゼロ終了
python3 scripts/test-check-norm-markers.py  # 歯止め自体のテスト（変異テストを含む）
```

**例外と、何を守り何を守らないかはスクリプトの docstring を正とする**（ここに列挙しない——
**列挙を 2 箇所に置くのが、この規約が直した形そのもの**）。性質だけ言えば、これは
「規範が漏れていない」の証明ではなく、
**「著者が必須と申告した規範が原本の外に出ていない」の検査**である。

### 「ここには書かない」ではなく「〇〇を正とする」と書く

複製を 1 箇所に寄せるとき、**禁止の形（「ここには書かない」）で書かない**。
**指し先の形（「〇〇を正とする」）で書く。**

| 形 | 例 | 問題 |
| --- | --- | --- |
| **禁止** | 「具体的な件数はここに書かない」 | **書いた本人が同じ節で破れる。** 破っても文として成立するので気づけない |
| **記述** | 「ここにあるのは各段の名前だけ」 | 破ると**読んで分かる**（書いてあるものと違う） |
| **指し先** | 「率は設計 §8.3 を正とする」 | **書いた時点で指し先が要る**ので、無ければその場で気づく。**リンクの形で書けば機械でも見られる**（下記） |

**禁止の形は、周をまたいで繰り返し破られた。**
**破った箇所の一覧と経緯は [#97](https://github.com/hdknr/claude-code-setup/issues/97) を正とする。**

**機械で見られるのは、指し先を*リンクで*書いたものだけである。**
「`docstring` を正とする」のように**リンクを持たない指し先は拾えない**——
この節の上にもそう書いた箇所がいくつもある。
見られる場合も、分かるのは**アンカーが実在するか**までで、
**指し先に「指すと書いた内容」があるか**は見ていない（#95 で、実在するアンカーを指したのに
その節に当の話が無かった）。**何を守り何を守らないかは `check-site-links.py` の
docstring を正とする。**

```bash
python3 scripts/check-site-links.py       # 指し先が無ければ非ゼロ終了
python3 scripts/test-check-site-links.py  # 歯止め自体のテスト（変異テストを含む）
```

**件数の写しは、もう 1 本の歯止めが見る**（#138）。**#122 の周はこの型で 3 パス目を
回せずに人間レビューへ回った**——件数を複数箇所に書き、**直すたびに直し残しが
次の関門に見つかった**。

```bash
python3 scripts/check-duplicate-counts.py       # 同じ語句に違う数が付いていれば非ゼロ終了
python3 scripts/test-check-duplicate-counts.py  # 歯止め自体のテスト（変異テストを含む）
```

**何を守り、何を守らないかは docstring を正とする。** 性質だけ言えば、これは
**「重複が無い」の証明ではなく、実際に起きた 1 つの形の検査**である
——**ファイルをまたぐ重複は、言い回しが違うと当たらない。**

**スキルの中の指し先も、もう 1 本が見る**（#136）。**`SKILL.md` を大きく圧縮した設計は、
本文に書いた相対パスだけで繋がっている**——**1 文字ずれても誰も気づかない。**
**`check-site-links.py` は公開サイトへの絶対 URL しか解決しない**ので、
**スキルの中の指し先だけが機械の外にあった**（`/code-review` が指摘）。

```bash
python3 scripts/check-skill-pointers.py       # 指し先が実在しなければ非ゼロ終了
python3 scripts/test-check-skill-pointers.py  # 歯止め自体のテスト（変異テストを含む）
```

**置いた瞬間に実物を 1 件捕まえた**——`references/guard-rejections.md` が
`scripts/collect-guard-rejections.py` を指していたが、**あれはリポジトリの `scripts/` に
あり、スキルの中には無い。**

**散文の指し先も見る**（#205）——`下の「X」` と `` `references/resume.md` の「X」 `` の
X が、指したファイルの本文にあるか。**節を `references/` へ移したあと、`SKILL.md` に残った
「下の『改名の…』項」がどこも指していなかった**（パスの形をしていないので見えなかった）。
**項を指すときは「」で文言どおりに引く**——「上項」「直前の項」のような名指ししない形は
照合する相手が無い。**何を守り何を守らないかは docstring を正とする。**

### 散文で書いた「この変異で赤になる」も、機械で当てる

**このリポジトリは「この行を外すと落ちる」を docstring に書く作法を持っているが、
その主張は書いた時点から一度も実行されない**（#151）。**設計が変われば黙って偽になる。**
**`scripts/test-*.py` は各テストの中に変異を埋め込んでいる**が、
**試料そのものについての主張**（「この試料が無いと、あの変異が殺せない」）は
**どこからも当てられていなかった。**

**主張の隣に `mutation-claim:` で始まる 1 行（JSON）を置く**と、機械が当てて赤になることを確かめる:

```bash
python3 scripts/check-mutation-claims.py       # 確認できない主張があれば非ゼロ終了
python3 scripts/test-check-mutation-claims.py  # 歯止め自体のテスト（変異テストを含む）
```

**判定は 3 つに分かれ、「当てられなかった」は緑ではない**——**走らなかった検査を
「変異が届いていない」と読むのが #145 の 3 パス目で実測された誤りである。**
**陽性対照（変異の前に緑であること）を必須にして、そこで倒す。**

**退避先に `.git` を持ち込まない。** **worktree の `.git` は本体を指すファイル**なので、
**素の `cp -R` では外に出ない**（複製の中の `git` が本物の index・ブランチ・共有 stash を
触る）。**書式・判定・何を守り何を守らないかは docstring を正とする。**

**網羅性は主張しない**——**マーカーを書いていない主張は見えないし、
「主張らしい文」を機械で数える手段は無い。** **どれをマーカー化するかは人間が決める。**

### description は 3 箇所にある

`version` と同じく、`description` も **3 箇所**に複製されている。ただし**揃え方が違う**。

| 箇所 | 役割 |
| --- | --- |
| `.claude-plugin/marketplace.json` | カタログの紹介文 |
| `plugins/<name>/.claude-plugin/plugin.json` | マニフェスト |
| `plugins/<name>/skills/<skill>/SKILL.md` の frontmatter | **常時ロードされる要約** |

**JSON の 2 箇所（`marketplace.json` と `plugin.json`）は同じ値に揃える**（#224）。
`check-plugin-versions.py` が**全プラグインで常に**比べる——base を見ないので、**新規プラグインも見える**
（`check-description-sync.py` は base に無いプラグインを見られず、#215 の周でそこを素通りした）。

**frontmatter だけは揃えない——3 つを同じ値に揃えるのは誤り。** frontmatter は「いつこのスキルを起動するか」を
書く別目的の文章で、カタログの紹介文より長く引数の説明も含む（`dev-loop` は frontmatter が
JSON の 2 倍ほどある）。**具体的な文字数はここに書かない**——本文を直すたびに古くなり、
実際 #62 の周で、古い実測値をそのまま書いて事実誤りを出した。

**frontmatter と JSON の間で揃えるべきなのは、値ではなく更新のタイミング。どれかを直したら、残りも点検する。**
とくに frontmatter は**本文を読む前の判断材料**なので、置き去りにすると**古い規範が先に読まれる**。
#59 / PR #60 の周では、本文が「達成不能だから」と否定した文言を要約が掲げ続ける状態が生じ、
同じ同期漏れが**向きを変えて 2 回**起きた（本文＋frontmatter を直して JSON が残る →
JSON を直して frontmatter が残る）。

`check-description-sync.py` はこの**共変**を base との diff で見る。片側だけ直すのが正しい場合
（JSON の typo を直したが、frontmatter の要約は変わらない、など）は、コミットメッセージに理由つきの trailer を書く:

```
Skip-description-sync: JSON の typo 修正のみ。要約の内容は変わらない
```

**trailer が免除するのは共変だけで、JSON 2 箇所の一致は免除しない**——カタログだけ直すことはできない。

**trailer は `Co-Authored-By:` と同じ最後の段落に置く**（間に空行を入れない）。**git は最後の段落しか trailer と読まない**ので、
別の段落に置くと**書いてあるのに効かない**（#219 と #264 で 2 回。#264 では「直した」つもりで 2 パス目まで赤のままだった）。

## Git ワークフロー

- Issue 対応はブランチを切って PR 経由でマージ（ブランチ名: `issue/<番号>-<説明>`）
- main への直接プッシュはしない
- コミットメッセージに `Fixes #<番号>` を含めて Issue を自動クローズ

## デプロイ

- リポジトリ: github.com/hdknr/claude-code-setup（公開）
- サイト: https://hdknr.github.io/claude-code-setup/
- main への push で GitHub Actions が自動デプロイ
