# spec-loop の回帰テスト（レビューの記録・版・scaffold・autopilot・形式検査）

> 読むとき: spec-loop のレビューの記録・版・Q&A 表のマージ・scaffold・autopilot・TLC/Alloy のテストを触るとき。

- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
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
    点検は本物の `autopilot-check.py`（managed の層は一時のパス）で、要対処で起こさない・`stopped` を点検の後だけ戻す・置いた起動口がいちばん新しい版を選ぶ（bash で走らせる）・置いていないファイルを上書きしないことを見る。
    **変異は作業者のプロセスで同時に当て、正しい本体と違う観測が出たところで止める**（#2179。`--jobs N`、既定と上限 4。等価な変異が素通りすることを毎回見る）
  - `test-check-tlc.py` - spec-loop の TLC の前提の確かめ（#912）の回帰テスト（変異テストを含む）。
    **偽の TLC（本物の出力に合わせた 2 つの文字列を出すスクリプト）を絶対パスで呼び、`PATH` の先頭に `command -v` で見つかる偽の `tlc` を置く**——本物の TLC は走らせない（出力の形は見ない）
  - `test-formal-statechart.py` - spec-loop の保存した TLC のモデルの状態遷移図（#1177）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**偽の TLC が、本物の TLC 2.19 と正式版の v1.8.0（#1892）に `-continue -dump dot,actionlabels` を渡して手元で取った出力と状態グラフをそのまま返す**（CI に TLC は無い）。
    **図と TLC の状態グラフが食い違わないことを、状態グラフと反例をテストの側で別に読んで突き合わせる**（状態・遷移・初めの状態・印・経路。突き合わせの側の陽性対照つき）
  - `test-formal-workdir.py` - spec-loop の形式検査の作業場所とモデルの書き込み（#2177）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/formal-workdir.py`**。作った場所を本物の `formal-baseline.py cleanup` が消すことも見る。
  - `test-tlc-cache.py` - spec-loop の TLC の結果のキャッシュ（#1881）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/tlc-cache.py`**（と `check-formal-rerun.py`・`formal-statechart.py` の `--cache`）。
    **起動のたびに記録のファイルに 1 行書く偽の TLC で、2 回目に TLC を起こさないこと**と、`.tla`・`.cfg`・TLC のファイル・オプションを 1 つずつ変えると当たらないこと（変えた後の 2 回目は当たる陽性対照つき）・`-dumpTrace`・時間切れ・外への `-dump`・壊れた記録を見る。
    **置き場所は `SPEC_LOOP_TLC_CACHE` と `HOME` で一時ディレクトリに向ける**——利用者の `~/.cache` に書かない。
    **変異は作業者のプロセスで同時に当て、名指しした検査が落ちたときだけ止める**（#2179。`--jobs N`、既定と上限 4。ほかの検査が落ちても殺したと数えない。等価な変異が素通りすることを毎回見る）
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
