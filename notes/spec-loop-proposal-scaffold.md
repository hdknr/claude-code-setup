# spec-loop の構成（サインオフ・提案書・scaffold・作り直しの量）

> 読むとき: spec-loop のサインオフ・提案書・PPTX・scaffold・作り直しの集計・親 Issue・緑の一覧を触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `spec-loop/` - dev-loop の手前にある**要求側のループ**（#214）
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
      **中間表現の機能の `acceptance`（Red テストにしないケースを仕様の行の原文のまま並べる）は本文の `## 受入基準` の中の小見出しに写り、書く生成と `--dry-run` は「仕様のケース N 件のうち、Red テスト a 件・受入基準 b 件・どちらにも無い c 件」を出して、どちらにも無いケースを番号と場所で名指しする。**どちらにも無いケースが 1 件でもあれば、作業中の版の全体を見るどのモード（書く生成・`--dry-run`・`--check`・`--red-check`）も 1 で止まる——`--check` は `scaffold/` が新しくても（#1562。`--upto` で前の版の時点を見るときは止めない）。Red テストにも受入基準にもしないと利用者と決めたケースは、中間表現の最上位の `excluded` に理由つきで挙げたものだけを通す**（形は `references/spec-ir.md` の「決めて外すケース」）。**Red テストにしたケースのうち画面の部分が残るものは、ケースか決定表の行の印 `also`（`["screen"]`。#2141）で本文の `### 画面でも確かめる受入基準` にも写り、内訳に `（うち画面でも確かめる s 件）` が付く**（印の形と付け方の原本は `references/spec-ir.md` の「画面でも確かめる印」。印が無ければ同じバイト）。数える番号の形は `check-spec-exit.py` の `case_rows`（条件 1 の重複と同じ）**（#1301。決まりは `references/spec-ir.md` の「Red テストにしない受入基準」）。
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
