# spec-loop の構成（見積りの表・仕様レビューの記録・形式検査・設計書の表）

> 読むとき: spec-loop の見積り・レビューの記録・判定役の起動・TLC のキャッシュ・設計書と基盤の表・図の書き出しを触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `spec-loop/` - dev-loop の手前にある**要求側のループ**（#214）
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
      **環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1`（autopilot の `autopilot-loop.py` が起こす `claude` に置く）で 2 つの `--cache` を既定にし、`--no-cache` で外す。`formal-statechart.py` だけは時間切れの指紋と秒を覚え、同じ入力では試さない。CLI の `--report` は `check-formal-rerun.py --wait` で待てる印を書く——判定役が TLC を素の 1 行で背景に起こすため**（#1980）。**この環境変数の下では、理由（`--no-cache-reason`）の無い `--no-cache` を断る。CI では求めない**（#2177）。使ってよい回と使わない回・守る／守らないは docstring を正とする。テストは `scripts/test-tlc-cache.py`）
    - `scripts/formal-workdir.py` - 形式検査の**作業場所を作り（`new`）、モデルを写す（`copy`）・書く（`put`）・直す（`replace`）**（#2177。背景の Formal Checker は許可を訊けず、`cp`・`sed -i` が拒まれるため）。
      **`\` の直後が空白か改行・`{` の直後が引用符のコマンドは、許可の一覧に在っても拒まれる**（2026-12-26 に `claude -p` で確かめた）ので、代わりの文字 `＼`・`｛` で受けて戻す。`judge-runs.py report` も同じ `decode` を使う。
      書いてよい場所と守る／守らないは docstring を正とする。テストは `scripts/test-formal-workdir.py`）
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
