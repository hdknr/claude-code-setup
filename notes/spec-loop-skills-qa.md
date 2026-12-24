# spec-loop の構成（スキル・判定役・Q&A 表・レビュー会・関門）

> 読むとき: spec-loop のスキル・`agents/`・`references/`、Q&A 表・レビュー会・各関門のスクリプトを触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `spec-loop/` - dev-loop の手前にある**要求側のループ**（#214）
    - `skills/req-loop/` - 要求確定のループ（#216。1 周 = レビュー会 1 回。**回答待ちで止まる**）。
      **共有の `references/` と `scripts/` を `../../` で指す**ので、**素のスキルとしては張れない**
      （`link-skills.sh` は `plugins/<name>/skills/<name>` しか張らないので、名前の規則で最初から対象外）
    - `skills/spec-review/` - 仕様レビューのループ（#217。**スキル本体が仕様を書く側**で、
      批判する側は `agents/`。**抜ける条件を満たさなければ抜けたと報告しない**）。素のスキルとして張れないのは同上
      手順の本文は段ごとに `references/stage-*.md`、判定役への渡し文は `prompts/judge-*.md` に置く。どの段で何を読むかは `SKILL.md` の「段と読むファイル」を正とする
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
    - `agents/` - 仕様の判定役 3 体（red-team / domain-checker / formal-checker）と見積りの検証役（estimate-checker）と scaffold の書き起こしの監査役（ir-auditor。#1983——中間表現の値ごとに仕様の `ファイル:行` を当て、画面でも確かめる印の付け忘れも探す——#2141）。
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
