# spec-loop の構成（版・Q&A 表のマージ・MkDocs・autopilot・形式検査の基準）

> 読むとき: spec-loop の版の差分とマージ・凍結・MkDocs の雛形・autopilot・formal-baseline・TLC/Alloy の確かめを触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `spec-loop/` - dev-loop の手前にある**要求側のループ**（#214）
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
