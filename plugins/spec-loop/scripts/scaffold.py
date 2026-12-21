#!/usr/bin/env python3
"""確定した仕様の中間表現（`spec_ir.json`）から、dev-loop に渡すものを作る。

usage: python3 scaffold.py [--repo <正本リポジトリ>] [--check [--upto <n>] | --dry-run [--upto <n>] | --red-check [--in-progress]] [--provisional]
                           [--bundle F-001,F-002]... [--foundation]

作るもの（置き場所の正は `references/tree.md`）:

- `scaffold/openapi.json`・`scaffold/types.py`・`scaffold/tests/test_<機能>.py`（Red テスト）・`scaffold/perf/perf_<機能>.py`（性能テスト。`nfr` を持つ機能だけ）・
  `scaffold/refs/<パス>` と `scaffold/refs/index.md`（参考資料の写しと目録。`refs` を持つ機能があるときだけ）——**commit する契約**。
  **型・Red テスト・性能テストは基盤要件の言語の生成器が作り**（`GENERATORS`。いまは Python と TypeScript——TypeScript なら `scaffold/types.ts`・`scaffold/tests/<機能>.test.mts`（`node:test`）・
  `scaffold/perf/<機能>.perf.mts`。違いは `references/spec-ir.md` の「言語ごとの違い」。#2016）、**生成器の無い言語では作らない**（下の「基盤要件」。#2015）
- `build/scaffold/issues/<機能の id>.md` と `issues.json`——**Issue の本文**（登録はスクリプトの外。`gh` を呼ばない）。`--bundle` でまとめた機能は
  `bundle-<機能の id>-<機能の id>.md` の 1 件（下の「まとめた本文」）。`--foundation` なら土台の本文 `foundation.md` も（下の「土台の本文」）
- `build/scaffold/issues/proposals.md`——**課題一覧（案）**（#855。Issue の本文ではない。登録しない——下の「呼ぶ側の分岐」）

**形の正は `references/spec-ir.md`（中間表現）と `references/handoff-issue.md`（Issue の本文）である**
（このプラグインの中にある）。下の定数（メソッド・型・番号の形・印・節）はその写しで、
**写しがずれていないかはこのリポジトリの `scripts/test-scaffold.py` が突き合わせて見る**。

**入力は、正本の版（`docs/v1/`・`docs/v2/`…）を重ね合わせた全体である**（決まりは `references/versions.md`）。
同梱の `merge-versions.py` の `merge` で**メモリ上で**重ね（同じ入力から、`merge-versions.py docs build/merged` が書くのと
同じバイト）、一時ディレクトリに置いて当てる。**`build/merged/` には書かない。** 重ね合わせが決まりに反すれば 1
（JSON として読めない版を含む）、`docs/` が無い・版が読めない・どの版にも中間表現が無ければ 2。

**契約（`scaffold/`）は全体から作り、Issue の本文は変わった機能だけに作る。** 作業中の版 v<n> の全体と v<n-1> の全体を
機能の `id` で比べ（同梱の `diff-versions.py` の `compare_maps`）、**追加・変更・削除**の機能ごとに本文を 1 件作る。
**変わっていない機能の本文は作らない**（前の版の Issue がある）。v1 だけなら全部が追加。
ケースの変化は**Red テストが実行する中身**（入力・期待・`operation.id`・期待にある項目の出力の型・`impl_module`）で決める——
題だけの違い・`integer` を `number` に広げただけの違い・項目の `nullable` を足した・外しただけの違いは変化に数えない（前の版の実装は落ちない）。
**配列・入れ子のオブジェクトの項目（#1300）は、中の型・`nullable`・`unordered` の違いも変化に数える**（中の違いを項目ごとに見分けない）。
**`impl_module` を変えた版では、残る機能も全部が変更になる**（どの Red テストも前の版の実装を探せない。生成器の無い言語の正本では数えない——#2015）。**前の版の中間表現も決まり（`references/spec-ir.md`）に当て、反すれば分けずに 1。**
**前の版の時点で `反映済み` でない Q&A（`確認中`・`暫定反映`。共有・内部とも）が残れば、中間表現が指しているかに依らず、
後の版で確定しても止め**、v<n-1> を scaffold できていないことを名指しする（#335・#358。手当ては
`references/versions.md` の「前の版の時点が崩れていたら」）。**ただし前の版が凍結していれば（`release-v<n-1>`）止めない**
——直せないので v<n-1> の時点を信じず、v<n> の機能を全部追加にし、v<n> で消した機能の撤去の本文は作らない（そう出力する。#357）。
凍結を見るのはこのときだけで、`git` を起動できない・浅い clone なら判定しない（2）。**タグがあるだけでは凍結と読まない**
——`check-frozen.py` がタグの後に直されたと言えば止め（1）、判定できなければ 2。前の版に中間表現が無くても Q&A の状態は見る。

**呼ばれる機能（`called_by`。#609）**: 機能が他の機能から呼ばれる判定の関数なら、中間表現の `called_by` に呼ぶ機能を書く。
**呼ぶ機能が重ね合わせた全体の中間表現に無ければ 1**（形の誤り・自分自身・循環も 1）。v2 以降で `called_by` を持つ機能が追加・変更され、
**呼ぶ機能がどれも追加・変更されていなければ、止めずに名指しで知らせる**（0）。Issue の本文の `## 仕様` には呼ぶ機能の id と題を書く。
**`called_by` を書かない機能は入口と読む**——書き起こす側が関数を入口と偽れば通る（決まりの正は `references/spec-ir.md` の「呼ばれる機能」）。

**作らないもの（`out_of_scope`。#851）**: 本文の `## 作らないもの` に、中間表現の機能の `out_of_scope` に挙げた範囲の外の行を、
範囲の文書（`spec/scope.md`）の「範囲の外」の節から**原文のまま**写す（表の行なら表の見出しの 2 行を付ける）。「次の版の候補」を含む行は
`### 次の版の候補` に分ける。**挙げた行が節に原文のまま無い（範囲の文書・節が無い・表の見出しや区切りの行を挙げた）なら 1**——
どの行がその機能に関わるかは書き起こす側の判断で、機械は原文が在ることだけを見る
（決まりの正は `references/handoff-issue.md` の「作らないもの」と `references/spec-ir.md` の「作らないもの」）。

**Red テストにしない受入基準（`acceptance`。#1301）**: 関数の 1 回の呼び出しでは表せないケース（画面の振る舞い・障害・同時・時間）の、仕様の行の原文を中間表現の機能の `acceptance` に並べる。
本文の `## 受入基準` の中の `### Red テストにしない受入基準` に原文のまま写す（表の行なら表の見出しの 2 行を付ける）。**挙げた行が機能の `source` の仕様の原文に原文のまま無い
（表の見出し・区切りの行・見出しの行を挙げた）なら 1**——どの行がそのケースかは書き起こす側の判断で、機械は原文の照合だけをする。**書く生成と `--dry-run` は、仕様のテストケース（番号の形は
`check-spec-exit.py` の `case_rows`——条件 1 の重複の検査と同じ）の内訳を出す**: `仕様のテストケース N 件のうち、Red テスト a 件・受入基準 b 件・どちらにも無い c 件`。
Red テスト = ケースの `ref` が番号と一致するもの、受入基準 = `acceptance` の行の先頭のセルの番号（Red テストと重なれば Red テストに数える）。**どちらにも無いケースは番号と `ファイル:行` を全部名指しする**
（0 件なら `0 件`）。`acceptance` を書かない中間表現の本文・`scaffold/` は 1 バイトも変わらない
（決まりの正は `references/spec-ir.md` の「Red テストにしない受入基準」と `references/handoff-issue.md` の「Red テストにしない受入基準」）。
**環境の仮定（`formal`。#1951）**: 機能が形式検査のモデルの前提に寄りかかるなら、中間表現の機能の `formal` に対象の名前（`spec/formal/<対象>/`）の配列を書く（トレースのケースの `formal` が指す対象も同じに数える）。
本文の `## 受入基準` の中の `### 環境の仮定（形式検査が前提にしたこと）` に、対象の記録（`README.md`）の `環境の仮定`（実装が守らなければ「反例なし」が崩れる前提——原子性・並行の数・失敗のしかた・順序）を**そのまま**写す。
**`formal` の名前の形・記録が無い・記録の `環境の仮定` の形が違うなら 1**。どの対象がその機能に効くかは書き起こす側の判断で、機械は記録の在ることと形だけを見る。**`formal` を書かない機能の本文・`scaffold/` は 1 バイトも変わらない（書いて仮定の無い対象だけを指すなら小見出しが出ないだけで、機能の指紋の行は違う）**
（決まりの正は `references/spec-ir.md` の「形式検査の対象」と `references/handoff-issue.md` の「環境の仮定」）。
**どちらにも無いケースが 1 件でもあれば、作業中の版の全体を見るどのモード（書く生成・`--dry-run`・`--check`・`--red-check`）も 1 で止まる**（#1562）——
内訳と名指しを出し、書く生成は何も作らず前の Issue の本文を消す。`--check` は `scaffold/` が新しくても止まる（仕様が中間表現より先に進んだことを CI で赤にする）。
**`--upto` で作業中の版（いま在る最も新しい版）より前の時点を見るときは止めない**（前の版は凍結していれば直せず、#1562 より前の中間表現は下の `excluded` を知らない。
`--dry-run --upto` は内訳と名指しを出し、`--check --upto` は出さない）。**`--check` は取りこぼしで止まるときも `scaffold/` の古さを併せて出す**（取りこぼしだけで止まったのかを出力で見分けられる）。
`docs/v<n>/` を作る前の `--upto <n-1>` は作業中の版を見るので止まる（`references/spec-ir.md` の「0.136.0 より前に作った中間表現の移行」の 4）。
**Red テストにも受入基準にもしないと利用者と決めたケースは、中間表現の最上位の `excluded` に `{"ref": <番号>, "reason": <1 行>}` で挙げたものだけを通す**——内訳に
`外した x 件` と出る（書かなければ内訳の行は #1301 と同じ形）。形（配列・キー・1 行・重複）に反すれば 1、仕様のケースに無い番号・Red テストか受入基準にもある番号を挙げたら作業中の版で 1。
機能のオブジェクトの外なので、Issue の本文と機能の指紋は変わらない（決まりの正は `references/spec-ir.md` の「決めて外すケース」）。

**性能の要求（`nfr`。#852）**: 中間表現の機能の `nfr` に、重ね合わせた全体の `shared/nfr.csv` の性能の行の `No` を書く。
**指した行が無い・2 行ある・性能の行の形（列・指標・上限・単位 `ms`・条件・根拠。`references/nfr.md`）に反するなら 1**——指していない行は見ない。
`nfr` を持つ機能だけ、性能テスト `scaffold/perf/perf_<機能>.py`（契約。実装をケースの入力で 1 回ずつ呼び、1 回の時間から指標を出して上限と比べる）を作り、
本文の `### 性能予算` に行の数字と性能テストを書く。持たない機能の性能予算は「要求なし」（既定の原則）。**性能テストは負荷を再現しない**ので、
Red テストの表（受入基準）にも `--red-check` にも入れない（決まりの正は `references/nfr.md` と `references/spec-ir.md` の「性能の要求」）。

**呼ぶ側の分岐（`branches`。#855）と課題一覧（案）**: 中間表現の機能の `branches` に、仕様チェックリストの「呼ぶ側の分岐」の 8 分岐ごとの
見せるもの（`shows`）か該当なし（`none`）を、**機能の `source` の原文の 1 行**で書く（行ごと該当なしは `none` だけ）。**原文が `source` に無い・
分岐の名前でない・形が決まりに反する・呼ばれる関数（`called_by` を持つ機能）に書いたなら 1**——その行がその分岐を決めているかは書き起こす側の判断。
書く生成は `build/scaffold/issues/proposals.md`（課題一覧（案））も作る——v<n> で追加・変更した入口の機能（`impl_module` を変えただけのものを除く）ごとに 1 案で、
**未決定事項**（`branches` に無い分岐）・**受入基準の雛形**（見せるものの原文のチェックボックス）・**作らないもの**（本文の `## 作らないもの` と同じ中身）を付ける。
**未決定事項があっても止めない**（案は登録しないので。件数を出す）。案を登録するか・未決定事項を spec-review に戻すかは `scaffold` スキルの手順 7
（決まりの正は `references/spec-ir.md` の「呼ぶ側の分岐」）。

**参考資料（`refs`。#951）**: 中間表現の機能の `refs` に、重ね合わせた全体の `requirements/` の中のファイル（UI モック・業務フローの図・画面遷移の図など）を
根からのパスで書く。**`requirements/` の中に原文のまま（大文字小文字も）在るファイルでない・`.` で始まる場所・バッククォートか `\\` を含む・空の配列・重複なら 1**。本文の `## 参考資料` に
`build/merged/<パス>` と写し `scaffold/refs/<パス>` を並べ、**受入基準ではない**こと（食い違ったら仕様の穴として Q&A 表に起票する）を書く——参照の無い機能は「無い」と書き、
撤去の本文は 1 行だけ。**正本と開発のリポジトリが別でも辿れるよう、参照したファイルのバイトの写しを契約 `scaffold/refs/<パス>` に置き**、目録 `scaffold/refs/index.md`
（生成の印つき。パスと sha256）を置く——**目録に載った写しだけ**を、消してよい・残っていたら古いと言ってよい生成物に数える（目録に無いファイルは消さない。消して空になった親のディレクトリは `scaffold/refs/` まで消す）。
**`refs` を持たない中間表現の契約は 1 バイトも変わらない**（目録も作らない）。どのファイルがその機能に関わるかは書き起こす側の判断で、機械は在ることだけを見る。
参照先の中身だけを直しても機能は変わらない（指紋は機能のオブジェクトだけを覆う）——写しが古いことは `--check` が言う
（決まりの正は `references/spec-ir.md` の「参考資料」と `references/handoff-issue.md` の「参考資料」）。

**画面の表の参考資料（#1099）**: 重ね合わせた全体に画面の表（`requirements/screens/data/screens.csv`）があり、その `機能` の列が中間表現の機能の `id` を挙げる画面があれば、
その機能の本文の `## 参考資料` に、画面ごとに仕様書（`requirements/screens/<仕様書の列>`）・ワイヤーフレームの書き出し（`requirements/screens/wireframes/<画面ID>.svg`）
——重ね合わせた全体に在るものだけ——と**生成したモック**（`build/mock/v<n>/index.html#screen=<画面ID>`）を並べ、写しを `scaffold/refs/` に置く（モックは `scaffold/refs/mock/index.html`）。
**どの画面が機能に結びつくかは画面の表の `機能` の列が決め、中間表現の機能のオブジェクトには入れない**——機能の指紋と v2 以降の変更の判定は中間表現だけを見るので、
画面の表の中身や生成器（screen-spec）の版が変わっても機能は「変更」にならない（変わるのは写しだけ）。**書く生成は、モックを screen-spec の `build-mock.py` で作る**
（screen-spec は画面の関門と同じ見つけ方で探し、子のプロセスで呼ぶ——`build/mock/v<n>/` を書く）。**作れなければ何も書かない**（生成器の 1 は 1、ほかは 2）。
**`--check`・`--red-check` はモックを生成し直さない**——写しが目録に載って在ることと、目録の sha256 と同じこと（手で直していない）だけを見る。`--dry-run` は作らない。
**画面の表が無い・どの画面も機能を挙げないなら、契約と本文は #1099 の前と 1 バイトも変わらない**（決まりの正は `references/handoff-issue.md` の「参考資料」と
`references/tree.md` の「UI モック」）。

**デザインの正本の参照（#1156）**: 正本の根の `design/sources.csv`（版の外。見出し `対象,参照,メモ`）か、`docs/design/sources.csv`（`docs/` の下でも版のディレクトリ `docs/v<n>/` の外なら版の外。#1542）があれば、画面の表がその機能を挙げる画面を持つ機能の本文の `## 参考資料` に、
印 `**デザインの正本**` で始まる段落と、`全体` の行・その機能を挙げる画面の行（表の並び）を載せる。**本文にだけ載せる**——`scaffold/` の契約・機能のオブジェクト（指紋・v2 以降の変更の判定）には入れない。
**見出し・列の数・`対象`（`全体` か画面の表の画面ID）・`参照`（空・バッククォート・`\\`・改行）・`メモ`（改行）・組の重複・UTF-8 でないなら 1**——**読むのは本文を作るモード（書く生成・`--dry-run`）で作業中の版の全体を見るときだけ**で、`--check`・`--red-check`（本文を作らない）と、`--upto` で前の版の時点を見るときは読まない。
行があるのにどの本文にも載らない（画面の表がどの機能も挙げない・どの機能にも挙げられていない画面の行）なら、止めずに知らせる。参照が実在するかは見ない。
**`docs/design/sources.csv` を根の直下より先に探し、両方に在れば 1**（どちらを正とするか決められない。片方だけなら根の直下の正本は #1542 の前と 1 バイトも変わらず、
本文の段落は読んだ場所のパスを出す）。**ファイルが無ければ、契約と本文は #1156 の前と 1 バイトも変わらない**（決まりの正は `references/tree.md` の「デザインの正本の参照」と `references/handoff-issue.md` の「デザインの正本」）。

**トレースのケース（`trace`。#923）**: ケースに `input`・`expected`・`error` の代わりに `trace` を書くと、形式検査の反例の実行順
（`calls` の呼び出しと `steps` の段の並び）を実装の口で強制して再現する Red テストを、その機能の Red テストのファイルに足す。
実装に求める口は、呼び出しのキーワード引数 `checkpoint`（段の前で呼ぶ）と、モジュールの `reset_state()`（`CHECKPOINT`・`RESET`）。
**1 段の時間（`TRACE_STEP_WAIT`）のうちに段に来ない（排他で待っている）呼び出しに当たったら順の強制をやめて全部を走らせる**——正しい実装はどの順でも正しいので緑、
競合する実装は順を最後まで進められて反例と同じ誤りになり赤。**段に来ずに終わった・違う段に来た呼び出しは失敗**（口の約束を守っていない——一部の段だけに呼ぶ・名前を違える競合する実装を素通りさせない）。
`checkpoint` は段の操作の直前に、その段のために排他を取る前に呼ぶ（止められている間にほかを排他で待たせない）。
**負荷で 1 段の時間より遅れる・口の約束を破る（排他の内側で呼ぶ・先にまとめて呼ぶ）と競合する実装を見逃しうる。排他を待つ時間に上限を持つ実装は、テストが段で止めている間に待ちを打ち切って失敗しうる**（決まりの正は spec-ir.md）。
**`formal` の `spec/formal/<対象>/README.md` が無い・入口が中間表現に無い・値が型に反する・段の呼び出しが `calls` に無い・確かめるもの（`outcomes`・`after`）が無い・
口と同じ名前の入口や入力の項目があるなら 1。** トレースのケースを持たない機能の Red テストと本文は、足す前と 1 バイトも変わらない
（決まりの正は `references/spec-ir.md` の「トレースのケース」）。

**前提と後の状態（`setup`・`after`。#1298）**: 入出力のケースに、本体を呼ぶ前の状態を作る `setup` と、呼んだ後の状態を確かめる `after` を書ける——
入口の呼び出し（`{"operation", "input", "expected" か "error"}`）か、入口の無い前提（マスタ・利用者・権限）を作る口 `seed` の呼び出し（`{"seed", "values"}`）の配列。
Red テストは `reset_state()` → `setup` → 本体の呼び出し → `after` の順に呼んで比べる。実装に求める口は `reset_state()` と（`seed` を書いたときだけ）`seed(<名前>, /, **値)`。
**書かないケースだけの機能の Red テスト・本文・指紋は 1 バイトも変わらない**（機能の指紋の式は変えない）。**呼び出しの入口・入力・期待が中間表現に合わない・空の配列・`seed` の形に反する・
`setup`・`after` を書いたケースがあるのに入口の名前が `reset_state`・`seed` を書いたのに入口の名前か入力の項目が `seed` なら 1**（決まりの正は `references/spec-ir.md` の「前提と後の状態」）。

**実行ごとに変わる出力（`$any`・`$ref`・`as`。#1299）**: 入出力のケースの `expected`（と `setup`・`after` の呼び出しの `expected`）の項目の値に、等しさの代わりに
`{"$any": <型>}`（型だけを見る）か `{"$ref": "<名前>.<項目>"}`（呼び出しかケースの本体の `as` で束ねた前の結果の項目と同じ値）を書ける。
Red テストは `self.dynamic(…)` で、`setup` → 本体 → `after` の順に呼んで型・同一性で比べる（前提・後の状態があるときだけ `reset_state()` を呼ぶ）。
**`$any` の型・`$ref` の指す項目の型が書く項目の型と違う・`$ref` が束ねていない名前・後ろの呼び出し・自分自身を指す・`as` が `error` の呼び出し・名前の重なり・
`input`・`seed`・トレースのケースに書く、なら 1。** 書かないケースだけの機能の Red テスト・本文・指紋は 1 バイトも変わらない（決まりの正は `references/spec-ir.md` の「実行ごとに変わる出力」）。

**仕様の基準コミット（#874）**: 本文の `## 仕様` に、正本リポジトリで本文を生成した時点の HEAD とそのコミットの日時を
`- 基準コミット: ` の行で書く——dev-loop が周の頭で、その後の変化が仕様の前提（既存のシステム）を崩していないかを点検する
（dev-loop の `references/spec-gap.md`）。**git の作業ツリーの根でない・コミットが無い・git を起動できないなら止めずに**
`記録していない（理由）` と書き、出力でも知らせる（0）。生成の時刻は書かない（同じ HEAD から同じバイト）
（決まりの正は `references/handoff-issue.md` の「基準コミット」）。

**連携先のリポジトリの Issue（`partner_issues`。#1979）**: 仕様の節が、正本のリポジトリ以外のシステム（連携先）が守ることを決めているなら、中間表現の最上位の `partner_issues` に項目（`feature`・`partner`・`repo`・`title`・`lines`・任意の `qa`）を書く。
`lines` は機能の `source` の仕様の原文のまま在る行だけ（`acceptance` と同じ読み方。**内部の層 `D-` の行は `qa` にも `lines` にも挙げられず 1**）。**`(feature, partner)` の組の重複・同じ `partner` が別の `repo` を指す・機能が無い・形の違反は 1**。
書く生成は項目ごとの本文 `build/scaffold/issues/partner-<機能の id>-<連携先>.md` と索引 `partners.json`（登録先 `repo`・題・変化・仮回答に依存するときの `provisional`・登録先が前の版から替わった `modify` の `moved_from`）を作る——**`issues.json` には載せず、機能のオブジェクトの外なので、
開発のリポジトリの本文・機能の指紋・`scaffold/` は 1 バイトも変わらない**。前の版と項目ごとに比べ、中身が違えば `modify`、無くなれば `remove`、同じなら本文を作らない（`partner_issues` を書かなければ何も作らない）。
`--provisional` で通した仮回答に依存する項目は、止めずに名指しする（連携先は合意の相手なので登録の前に利用者に確かめる。決まりの正は `references/spec-ir.md` の「連携先の Issue」と `references/handoff-issue.md` の「連携先の Issue の本文」）。

**仮回答（`--provisional`。#875）**: 既定では Q&A 表に `暫定反映` の行が 1 つでも残れば止める（#325。下の守らないものの表）。
**利用者が仮回答のまま開発へ渡すと決めたときだけ**、`--provisional` を付けて通す——中間表現の `qa`（機能・ケース）が `暫定反映` の行を
指してよくなり、依存する本文の `## 仕様` に `- 仮回答: ` の行（依存する暫定の No）を、受入基準の表の Q&A の列で暫定の No に `（暫定）` を付ける
（依存しない本文は変わらない）。**どの機能・ケースの `qa` からも指されない `暫定反映` の行が残れば、旗があっても止める（1）**——
その仮回答がどの Issue に効くかを本文に書けない。**例外は、どの機能の振る舞いにも効かないと利用者と決めて中間表現の最上位の
`provisional_unaffecting` に理由と挙げた行だけ**（#1984）——止めずに出力で `Issue に効かない暫定の行` と名指しし、どの本文にも印を付けない。
挙げた No が表に無い・`暫定反映` でない・機能やケースの `qa` が指すなら、旗の有無に依らず作業中の版で止める（1）。挙げるのは利用者に確かめた行だけで、`反映先` の文字列から推して挙げない。
前の版の時点の判定でも、前の版の中間表現が指すか `provisional_unaffecting` に挙げた `暫定反映` を崩れに数えない（前の版は同じ旗で作れる状態にある（実際に作ったかは見ない——旗の無い周でも、前の版を作ったかは見ていない））。
**基盤要件の表（`shared/infra.csv`）の `暫定` の行も、旗があれば止めない——暫定の言語が Python で始まらないときを除く**（下の「基盤要件」。#1998）。
旗は全部のモード（`--check`・`--dry-run`・`--red-check`）で受け付ける。作り直す範囲は、登録した本文から同梱の `rebuild-scope.py` で引く
（決まりの正は `references/handoff-issue.md` の「仮回答の印」）。

**まとめた本文（`--bundle`。#876）**: 既定は **1 機能の変化 = Issue 1 件**。`--bundle F-001,F-002`（繰り返せる）で名指しした機能を 1 件の本文にまとめる——
1 行目は同じ handoff の印、2 行目にまとめた印、機能の一覧（素の箇条書き。タスクリストにしない）に続けて、**機能 1 件の本文から 1 行目を外した部分**を `---` の行で区切って並べる
（部分ごとに印・節・指紋・sha256 が残る）。`issues.json` の項目は `feature` の代わりに `features` を持つ。**名指しした機能が、この版で本文を作る機能でない・
変化（追加・変更・撤去）が揃わない・1 件だけ・重複・まとめると依存が循環するなら 2**（引数の誤り）。同じモジュール・同じデプロイ経路かは見ない——
中間表現に無く、選ぶのは scaffold を回す人（決まりの正は `references/handoff-issue.md` の「まとめた本文」）。
**依存の連鎖**: `issues.json` の項目は、依存があるときだけ `depends`（依存先の機能の id）を持つ——呼ぶ機能（`called_by` に挙がった入口）の Issue は、
呼ばれる機能の Issue に依存し、**Red テストが前提・後の状態（`setup`・`after`）・トレースの呼び出しでほかの機能の入口を呼ぶ機能の Issue は、その機能の Issue に依存する**
（その入口ができるまで緑にならない。#1347。`seed` は入口でないので数えない）。番号は登録の後にしか無いので、cruise の親 Issue の書式（`- [ ] #N (depends: #M)`）で出すのは同梱の
`parent-checklist.py`（登録した Issue の一覧から引く）。**書く生成と `--dry-run` は、依存が循環すれば本文を作らずに止まる**——中間表現の機能どうしの循環なら 1 で、
循環する組と、依存を作ったケース（`setup`・`after`・`trace.*` のどれが、どの入口を呼ぶか）か `called_by` を 1 行ずつ名指しし、解き方（循環の中のケースを依存の順で一番後の機能へ移す・
循環する機能を `--bundle` でまとめる）を出す。`--bundle` のまとめ方でだけ循環するなら 2（引数の誤り）。循環する機能を `--bundle` で 1 件にまとめれば、組の中の依存は数えないので通る
（決まりの正は `references/handoff-issue.md` の「依存の連鎖」）。

**土台の本文（`--foundation`。#1347）**: 一から作る案件（既存のシステムの改修でない）の v1 で、利用者がそう答えたときだけ付ける——**機械は一から作る案件かを決めない**。
`issues.json` の先頭に土台の項目（`"foundation": true`・`body` は `foundation.md`・`red` は空）と本文を足し、**ほかの全部の項目の `depends` に `foundation` を足す**。
本文は中間表現から引く——実装のモジュール（`impl_module`）・口（`reset_state`・`seed`）とそれを使うケースの数・seed の名前と値のキーと使うケースの数と機能・
Red テストのケースの半分以上が使う seed は土台で作ること・verify の手順を開発のリポジトリの `CLAUDE.md`・`.claude/dev-loop.md` に書くこと。
1 行目は `<!-- spec-loop-foundation: v1 -->` で、**handoff の印を持たない**（dev-loop はふつうの Issue として読む）。**v1 でだけ・書く生成と `--dry-run` でだけ使える**
（v2 以降・`--check`・`--red-check` は 2）。旗が無ければ本文も `issues.json` も前と同じバイト（決まりの正は `references/handoff-issue.md` の「土台の本文」）。

**システム設計書の成果物（#957）**: 関門で、重ね合わせた全体に同梱の `check-design-csv.py` を当てる——**形式の違反（1）と、
必須の欄が空か未決定の印のある欄（3）が残れば 1 で何も作らない**（未決定の欄が残るうちは開発に渡さない）。**表が無いだけなら止めない**
（前からの正本は表を持たない）。読めない表は 2。**機能一覧（`requirements/features.csv`）があれば、中間表現の機能と照らす**——
入口（`called_by` を持たない機能）が一覧に無い・一覧の id が中間表現に無いなら 1。呼ばれる判定の関数は一覧に無くてよい。
**一覧の任意の列 `必須度` が `Won't`（作らない）の機能は中間表現に求めず、中間表現に在れば 1**（#1163）。
一覧が無ければ照らさない。**読めない `shared/nfr.csv` では止めない**（種類の行が在るかを決められず、性能の行は指された行だけを読む——前からの扱い）。
**`--upto` で前の版の時点を確かめるときは、この関門も照合も当てない**（前の版は凍結していれば直せない）
（決まりの正は `references/tree.md` の「システム設計書の成果物」）。

**基盤要件（#950）**: 上の関門を通ったら、重ね合わせた全体の `shared/infra.csv` に同梱の `check-infra-csv.py` を当てる——
**形式の違反・未決定・暫定（`check-infra-csv.py` の 1・3・4）が残れば 1 で何も作らない**（誰も決めていない基盤で開発に渡さない）。読めない表は 2。
**表が無ければ 1 で何も作らない**（#2015——言語が決まっていないので、Python を仮定して Red テスト・型を作らない。基盤要件の質問の起票を案内する）。
**言語は生成器の表（`GENERATORS`。`Python` で始まる値に Python の生成器）で引き、生成器の無い言語なら止めずに、言語に依らない生成物だけを作る**（#2015）——
中間表現の検査・関門・Issue の本文（`handoff-issue.md` の「Red テストを作っていない本文」）・`scaffold/openapi.json`・参考資料の写しを作り、型・Red テスト・性能テストは作らず、
作らなかったことをどのモードでも標準エラーに出す。前に作った生成の印つきの `types.py`・Red テスト・性能テストは `--check` が古いと言い、書く生成が消す（空になった `tests/`・`perf/` も。中身が Python の `__pycache__` だけなら、それごと）。`impl_module` は版の間で変えても変化に数えない（生成物にも本文にも現れない）。**v2 以降で基盤要件の言語が前の版の時点と違えば（生成器が違う・生成器の無い言語どうしで版を外した名前が違う）、前の版から残る機能も全部を変更にする**——実装をし直すので（`impl_module` を変えた版と同じ形。前の版の時点に表が無ければ Python と読む。版だけの違いは数えない）。本文の言い方（`### 環境の仮定` の前置き）と仕様のテストケースの内訳の行も、Red テストでなく受入基準の表のケースと言う。
**生成器の無い言語では `--red-check`・`--foundation` は 2**（走らせる Red テストが無い・土台の本文は Red テストを前提にする）。全部決まっていれば、決まった基盤要件を
書く生成と `--dry-run` の出力に 1 行で名指しする（開発のリポジトリの `CLAUDE.md` に写すのは利用者）。**`--upto` で前の版の時点を確かめるときは当てない**
（上の関門と同じ条件）——**言語だけはその時点の表から読み、決まっていればその生成器で比べ、表が無いか言語が決まっていなければ前と同じく Python で比べる**（#2015）。**`--provisional`（上の「仮回答」）なら、暫定（4）だけの表では止めない**（#1998）——暫定の行の根拠は `暫定反映` の Q&A の行で、
それをどの機能・ケースも指さず `provisional_unaffecting` にも挙げていなければ Q&A 表の関門が先に止める。止めずに、書く生成と `--dry-run` の出力で
暫定の行を項目・決定・根拠の No・その No を指す機能（挙げた行なら Issue に効かない行。この回に本文を作っていない機能はそう言い分ける）で名指しし、決まった基盤要件の行には入れない
（確かめる前の値を、決まった前提として写させない）。違反・未決定・読めない・暫定の言語が Python で始まらないは、旗があっても止める。
決まりの正は `references/tree.md` の「基盤要件」の「ゲート」。

**画面の表（#1097）**: 上の 2 つを通ったら、同じ条件で同梱の `screen-gate.py` を正本の `docs` に当てる——**画面の表（`requirements/screens/`）が
あれば、その未決定の印か screen-spec の検査の違反・未決定で 1、判定していない・画面の表があるのに screen-spec が無い（などで止めた）で 2、
どちらでも何も作らない**。画面の表が無ければ何も足さない。**`--upto` で前の版の時点を確かめるときは当てない**（上の関門と同じ条件）。
画面の表とは何か・screen-spec の見つけ方・終了コードの読み替えは `screen-gate.py` の docstring を正とする。

**外部の profile（#1457）**: 書く生成と `--dry-run`（`--upto` なし）では、仕様レビューの記録を読んだ後に、同梱の `profile-gate.py` を正本の `docs` に当てる——
**基盤要件の表の `profile の行` が外部の profile を指していれば、platform-spec の版の差分の起票の候補か違反で 1、判定していない・platform-spec が無い
（などで止めた）で 2、どちらでも何も作らない**（書く生成なら前の本文を消す）。値が無ければ何も足さない。`--check`・`--red-check`・`--upto` には当てない
（新しい版が出たかは profile の手元の clone のタグで決まる——別リポジトリの CI が当てる `--check` を clone に依らせない）。
profile を使っているとは何か・platform-spec の見つけ方・終了コードの読み替えは `profile-gate.py` の docstring を正とする。

**生成の前に、自分で関門を通す**——`check-spec-exit.py` の条件 1（仕様に反映した状態でない Q&A・未決定の印が 0 件）を呼び、
通らなければ 1 バイトも書かない。**条件 2〜5 は判定し直さない**——代わりに、**書く生成と `--dry-run`（`--upto` なし）では、作業中の版の
仕様レビューの記録（spec-loop の置き場所の `spec-review/v<n>.csv`。`references/versions.md` の「spec-loop の置き場所」）の最後の実行の行（`結果` が `抜けた`／`抜けていない`）が `抜けた` であることを読む**（#1044。
読み方は同梱の `check-review-record.py` の `last_run`）。**記録が無い・実行の行が無い・最後の実行の行が `抜けていない` なら 1 で何も作らない**
（書く生成なら前の本文を消す）。読めない記録は 2。`--check`・`--red-check` は本文を作らない（別リポジトリの CI が `--check` を当てる。`references/tree.md`）ので、
`--upto` は前の版の時点を見るので、記録を読まない。
**最後の `抜けた` の行に入力の指紋（列 `入力の指紋`。#1707）があれば、いまの重ね合わせた全体の指紋（`check-review-record.py` の `fingerprint`——
`requirements/`・`shared/` の下の、図の書き出しでないファイル）と比べ、違えば 1 で何も作らない**（書く生成なら前の本文を消す）——抜けた後に画面の表・Q&A 表・
基盤要件・決定表が変わったのに、仕様レビューを通らないまま開発に渡さない。spec-review をもう 1 回回すと新しい指紋が残る。
**指紋の無い `抜けた` の行（列が無い・`-`・空。#1707 より前の記録）は、警告して今までどおり作る**。値が `sha256:` と 64 桁の 16 進でなければ 2。
**`抜けた` の後の `spec/` の変更は見ない**（内部の Q&A 表・中間表現は抜けた後にも正規に書く。spec-exit.md の「抜けた後の変更」）。
**全部を組み立ててから書く**ので、入力の誤りで途中で落ちて一部だけ書くことはない。
**書き込みそのもの（ファイルシステム）が途中で失敗すると、`scaffold/` は一部だけ書かれうる**——そのときも
**Issue の本文は書く前に消してある**（古い本文を登録させない）ので、契約の乖離は `--check` が言う。

**実装のモジュールは中間表現の `impl_module` が決める**（省けば `spec_impl`）——引数では渡さない。
引数で渡すと、作り直すたびに指定を繰り返さなければ黙って別のモジュールになり、
`--check` は検査する相手（置いてある Red テスト）からそれを読むしかなくなる。

- `--check`: 書かずに、置いてある `scaffold/` が今の入力から作るものと同じかを確かめる（鮮度）。
  **消した機能の Red テスト・`nfr` を外した機能の性能テストが残っていても古いと言う**（生成の印のあるファイルだけを数える）。
  **バイトで比べる**（改行の違いも古いと言う——Issue の本文の sha256 はバイトの指紋なので）。
- `--dry-run`: 関門と中間表現の検査（前の版との分け方を含む）だけをして、何も書かず何も消さない。
- `--upto <n>`: v<n> までを重ねた全体に当てる（`--check`・`--dry-run` でだけ使える）。**差分の周を始める前に、前の版の
  時点の `scaffold/` が新しいか**を `--check --upto <n-1>` で確かめるのに使う（`references/versions.md`）。
  **書く生成では断る**——古い版の契約を置くと、作業中の版の Issue が指すものと食い違う。
- `--red-check`: 置いてある `scaffold/` が新しいことを確かめてから、Red テストを正本リポジトリの根で走らせ、
  **回帰のケースは緑で、追加・変更のケースは前の版か作業中の版のどちらかの期待を満たすか**を見る。
  **Red テストと受入基準は、実装が前の版の状態にあることを前提にしない**（#294）——**前の版（v<n-1>）の全体から
  Red テストを一時ディレクトリに作り、同じ実装に当てて確かめる**。追加・変更のケースごとに:
    - 作業中の版で失敗し、前の版で緑（か前の版に無い）: 期待どおり（Red）
    - 作業中の版で緑で、前の版でも緑（か前の版に無い）: **0 のまま名指しで知らせる**（もう緑——前の版の実装がもう
      満たし、Red テストはこの変化を判別しない。#281）
    - 作業中の版で緑で、前の版で失敗: **実装は前の版の状態に無い**（1）。`--in-progress` なら実装済みとして数える（#282）
    - どちらでも失敗: 前の版の仕様とも食い違う（1）。`--in-progress` なら**作りかけの実装の誤りを先に挙げる**（同じく 1。
      作り直しでは実装はもう前の版の状態に無いはずなので。#300）。**ただしどちらの版でも「未実装」で落ちるなら、実装が無いだけで
      期待どおり（Red）**——片方の版だけ「未実装」（関数の改名など）なら、もう片方の期待を満たしていないので 1
    - **エラー**（失敗でも緑でもない）: もう一方の版のテストが緑なら、**その版の「失敗」と同じに読む**（入力の名前や
      形を変える変更では、呼び出しの形が合わない側の版のテストが呼び出しで落ちる）。そうでなければ 1——前の版の側なら
      「前の版の状態を判定できない」と言う（乖離とは言い切らない。扱いは scaffold `SKILL.md` 手順 4）。
      **飛ばされた**テストはどちらの版でも 1——前の版の側なら、作業中の版のテストが緑でも「前の版の状態を判定できない」と言う
  **実装が無い**（どのテストも「未実装」で落ちる）なら、期待が全部失敗のとき（v1・追加だけ）は判定でき、
  そうでなければ**回帰を判定していない**（2）。テストを書き換えない・何も書かない。
- `--provisional`: 上の「仮回答」。利用者がそう決めたときだけ付ける。
- `--bundle F-001,F-002`: 上の「まとめた本文」。書く生成と `--dry-run` でだけ使える（`--check`・`--red-check` は本文を作らない）。
- `--foundation`: 上の「土台の本文」。v1 の書く生成と `--dry-run` でだけ使える。
- `--in-progress`: `--red-check` と一緒にだけ使う。**作り直しの経路**（この版の Issue を登録し、実装が始まっている）で、
  追加・変更のケースが作業中の版の期待をもう満たしていても止めない。

終了コード:

- 0: 作った（`--check` なら新しい・`--dry-run` なら作れる・`--red-check` なら期待どおり）
- 1: 作らなかった——版の重ね合わせが決まりに反する・関門の条件 1 を満たさない・画面の関門が 1（#1097）・外部の profile の関門が 1（書く生成と `--dry-run`。#1457）・生成したモックの生成器が 1（#1099）・仕様レビューの記録の最後の実行の行が `抜けた` でない（記録・実行の行が無いを含む）・その行の入力の指紋がいまの指紋と違う（書く生成と `--dry-run`。#1707）・中間表現（前の版のものを含む）が決まりに
  反する（全部を 1 行ずつ出す）・仕様のテストケースのどれかが Red テストにも受入基準にも `excluded` にも無い、または `excluded` が仕様に無い番号・Red テストか受入基準にもある番号を挙げた（作業中の版の全体を見る全モード。#1562。
  `--bundle` のまとめ方の誤り（2）より先に判定する——取りこぼしのある正本では、まとめ方の誤りも 1 で返る）・中間表現の機能どうしの依存が循環する（書く生成と `--dry-run`。#1347）・前の版の時点が崩れている（凍結していない、または凍結したのに直されている）・`--check` で古い・`--red-check` で期待と違う（名指しする）。**Issue の本文の前の出力は消す**
  （古い本文を登録させない。`--check`・`--dry-run`・`--red-check` では消さない）
- 2: 判定していない——仕様レビューの記録が読めない・最後の `抜けた` の行の入力の指紋の形が崩れている（#1707）・画面の関門が 2 か 4（画面の表があるのに screen-spec が無いを含む。#1097）・外部の profile の関門が 2 か 4（`profile の行` が profile を指すのに platform-spec が無いを含む。#1457）・生成したモックを作れない（生成器の 1 のほか。#1099）・引数の誤り（書く生成・`--red-check` に `--upto`、`--red-check` の無い `--in-progress`、無い版の `--upto`、`--bundle` の形・
  まとめ方の誤り（上の「まとめた本文」。まとめ方でだけ起きる依存の循環を含む）・`--check`・`--red-check` との組み合わせ、v1 でない `--foundation` を含む）・`docs/` が無い／版が 1 つも無い／
  版が読めない・関門が判定していない・中間表現が無い・Red テストを走らせられない・実装が無く回帰を判定できない・
  前の版の時点が崩れていて凍結しているかを判定できない（`git` を起動できない・浅い clone・`check-frozen.py` が 2）・
  予期しない失敗（書き込みの失敗・128KB を超えるセルの `csv.Error` を含む）。書く生成では前の Issue の本文は消す。
  **ただし引数を解釈する前・判定の外で上がった想定外の例外は、入口が 2 にするだけで本文を消さない**（書く生成かが決まっていない。#286）

**`scaffold/` は失敗しても消さない**——commit 済みの契約で、古ければ `--check` が言う。

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う（`git` は、前の版の時点が崩れていて
凍結しているかを見るときだけ要る）。

**この生成が守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **中間表現が仕様と意味で一致するか** | 書き起こしは判断（`scaffold` の仕事）。出所（`source` の実在・Q&A が `反映済み`・ケースの `ref` の番号が原文に在ること。#465）までを見る。`暫定反映` の行が表に残れば、指していなくても止める（`--provisional` のときは、どこからも指されず `provisional_unaffecting` にも挙げていない行だけ止める） |
| **`--provisional` で、暫定の行に依存する機能・ケースを中間表現が漏れなく指しているか** | 指しているかは書き起こしの判断。機械が止めるのは、どこからも指されない暫定の行だけ。指し漏らした機能の本文には印が付かない |
| **`provisional_unaffecting` に挙げた行が、本当にどの機能の振る舞いにも効かないか**（#1984） | 効くかは書き起こしと利用者の判断。機械が見るのは形・表に在ること・`暫定反映` であること・機能やケースの `qa` が指していないことだけ。`反映先` の文字列は読まない（自由文で、パスとは限らない） |
| **登録済みの本文の仮回答の印が、いまの Q&A 表の状態と同じか** | 本文は生成した時点の写し。利用者が確かめた後も印は残る——いまの状態の正は Q&A 表（dev-loop の `spec-gap.md`） |
| **Red テストが仕様のケースを漏れなく持つか** | 中間表現に書いたケースだけが生成される。漏れは書き起こしの側で見る |
| **生成器の無い言語の型・テスト**（#2015） | 作らない——本文に作っていないと書き、実装の周が受入基準の表のケースをその言語のテストに書き起こす。型は OpenAPI から対象リポジトリの道具で作る |
| **基盤要件の言語の値が、本当にその生成器の言語か** | `Python` で始まる値を Python に（`check-infra-csv.py` の `is_python`）、`TypeScript` で始まる値を TypeScript に当てる。版（`Python 2`・`TypeScript 3`）は見分けない |
| **TypeScript の Red テストの型の検査が TypeScript の型と同じか**（#2016） | 型は実行のときに値で見る（`tsc` は走らせない）。`integer` は `Number.isInteger` で、`1` と `1.0` は分けられない・2^53 を超える整数は比べられない。テストのファイルは `// @ts-nocheck` |
| **TypeScript の Red テストを走らせる Node の版** | 型を剥がして走らせる Node（22.18 以上の 22 系か 23.6 以上）を前提にする。`--red-check` は Node が無い・その版でない（22.18 より古い・23.0〜23.5。`node --version` で見る）・テストのパスが `node --test` の glob の記号を含むなら 2 で判定しない（テストのファイルは正本リポジトリの根からの相対のパスで渡すので、根のパスの記号は効かない）。`--test-force-exit` で、実装が残した handle があってもテストを終えたら抜ける。22.18 以上で型を剥がせない書き方（`enum` など）の実装を読めないのは見分けない（読み込みの失敗はエラーに数える） |
| **TypeScript の正本の緑のケースの一覧** | `green-list.py` は Python の Red テストだけを読む——TypeScript の正本では使わない（`references/tree.md` の「基盤要件」） |
| **連携先のリポジトリに Issue を作れるか・`repo` が実在するか**（#1979） | `gh` を呼ばない。作れるかの確かめと登録は scaffold の `SKILL.md` の 6 の 5。`partner_issues` の `repo` は形（`owner/repo`）しか見ない |
| **`lines` が本当に「連携先が守ること」か・連携先の合意があるか**（#1979） | どの行が連携先の決まりかは書き起こしの判断で、機械は原文のまま在ることだけを見る。合意は共有の Q&A 表の行で取る（`qa`）——機械は回答の中身を見ない |
| **連携先の Issue のリポジトリをまたぐ依存**（#1979） | 引かない（`parent-checklist.py`・cruise が別のリポジトリの Issue を依存先として読めない）。`partners.json` に `depends` を持たせない |
| **Issue を登録したか・登録した本文が同じか** | 登録はスクリプトの外（`gh issue create --body-file` に、生成した本文をそのまま渡す） |
| **変わった API（メソッド・パス）を Red テストが捕まえるか** | Red テストは関数を呼ぶ。メソッド・パスだけの変更は本文に前の版の API を書くが、ケースの変化には数えない |
| **`--red-check` が回した実装が、開発のリポジトリの実装か** | 走らせるのは正本リポジトリの根で読み込める実装。開発のリポジトリが別なら、そこで回すかは `CLAUDE.md` が決める |
| **タグを取らずに履歴だけ全部取った clone で、前の版が凍結しているか**（`--no-tags`） | 浅くないので、タグが無いことと見分けられない（`check-frozen.py` と同じ）。凍結していないと読み、崩れた前の版で止まる |
| **基準コミットが、仕様を書いた人の見ていた既存のシステムと同じか** | 書くのは生成した時点の HEAD。作業ツリーの commit していない変更は入らず、仕様を書いてから生成までに入ったコミットとも見分けない |
| **基準コミットから後の変化が仕様の前提を崩したか** | 本文に時点を残すだけ。点検は dev-loop の周の頭（dev-loop の `references/spec-gap.md`） |
| **`--bundle` でまとめた機能が、同じモジュール・同じ受入基準・同じデプロイ経路か** | 中間表現はデプロイ経路を持たず、`impl_module` は全体で 1 つ。機械が見るのは変化が揃うことだけで、選ぶのは scaffold を回す人 |
| **撤去の順（呼ぶ側を変えてから撤去する）** | `depends` は今の版の `called_by` と Red テストの呼び出しから作る。撤去の機能は前の版の `called_by` しか持たず、入口はもう呼べないので、依存に出さない |
| **前の版で作った機能の Issue への依存** | `depends` はこの版で本文を作る機能の間だけ。前の版の機能の入口を呼ぶケースは、その機能が前の版の Issue で作ってあるものとして依存に出さない（前の版の Issue が閉じたかは見ない） |
| **一から作る案件か** | `--foundation` は利用者がそう答えたときに付ける（`scaffold` スキルが確かめる）。機械は中間表現・リポジトリから推さない |
| **土台の本文が書く作り方** | 何を作るか（モジュール・口・seed・verify の手順を書くこと）だけ。構成・依存・テスト用のデータベースは利用者と決める |
| **循環を解く移し方** | 名指しして止めるだけ。どのケースを移すか・まとめるかは中間表現を書き起こす側が決める |
| **置いてある生成したモックの写しが、今の画面の表から作るものと同じか**（`--check`・`--red-check`） | 生成し直さない（#1099）——生成器は版で見た目が変わり、`--check` は別のリポジトリの CI でも走る。表を直したら書く生成で作り直す（仕様書の写しと本文は古いと言う） |
| **生成したモックの中の、仕様書へのリンクが写しから辿れるか** | リンクは生成器が生成した場所（`build/mock/v<n>/`）からの相対のパスで書く。同じリポジトリなら写し（`scaffold/refs/mock/`）からも同じ深さで届くが、開発のリポジトリが別なら届かない（仕様書の写しは本文が名指す） |
| **画面の表の `機能` の列が、その機能に関わる画面を漏れなく挙げているか** | 表の中身は利用者と決めるもの。機械は挙げた画面だけを並べる |
| **もう緑の追加・変更が、中間表現の書き起こしの誤りか** | 前の版の実装がもう満たすケースは名指しで知らせるだけ（0）。Red テストがその変化を判別しないのが誤りかは意味の問題で、`scaffold` スキルの手順 4 で利用者に示す |
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import keyword
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
# このプラグインの根（生成したモックを作る screen-spec の `build-mock.py` に、同じ spec-loop の決まりで重ねさせる。#1099）
PLUGIN_ROOT = HERE.parent

# 置き場所（`references/tree.md`・`references/versions.md` の写し）。`DOCS` は正本のディレクトリの既定で、`main` が正本の `CLAUDE.md` の
# `正本のディレクトリ:` の行から読み直す（#1620。`set_root`——`scaffold-estimate.py` も呼ぶ）
DOCS = "docs"
# 重ね合わせた全体の置き場所（`merge-versions.py docs build/merged` が書く場所。このスクリプトは書かない）
MERGED_DIR = "build/merged"
# 撤去の本文が指す、前の版 v<n-1> の全体の置き場所（`build/merged/` を前の版で上書きさせない）
PREVIOUS_DIR = "build/merged-v{}"
# 重ね合わせた全体の根からのパス
QA_PATH = "shared/qa.csv"
SPEC_DIR = "spec"
IR_PATH = "spec/spec_ir.json"
OUT_NAME = "scaffold"
# 正本の根からの相対パス（spec-loop の置き場所の下。#1945——`set_root` が直す。直下の形なら `scaffold` のまま）
OUT_DIR = OUT_NAME
ISSUES_DIR = "build/scaffold/issues"

# `references/spec-ir.md` の写し
IR_VERSION = 1
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
TYPES = ("string", "integer", "number", "boolean")
# 配列と入れ子のオブジェクト（#1300。`references/spec-ir.md` の「配列と入れ子のオブジェクト」の写し）。配列は `items`（要素の項目）、オブジェクトは `properties`（項目名から項目への対応）を持つ
COMPOSITE = ("array", "object")
ALL_TYPES = TYPES + COMPOSITE
# `\d` は全角や他の文字体系の数字にも合うので使わない（`check-qa-csv.py` と同じ理由）
FEATURE_ID = re.compile(r"F-[0-9]{3,}")
NAME = re.compile(r"[a-z][a-z0-9_]*")
ERROR_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
# 正常時の出力の項目に使えない名前（失敗の形 `{"error": …}` と見分けられないため）
RESERVED_OUTPUT = "error"
DEFAULT_IMPL_MODULE = "spec_impl"
# 引数を持たないメソッド（入力はクエリに載せる）
NO_BODY = ("GET", "DELETE")
# パスの変数（`/items/{id}`）。中身は `input` の項目名でなければならない
PATH_VAR = re.compile(r"\{([^{}]*)\}")

# `references/handoff-issue.md` の写し
HANDOFF_MARKER = "<!-- spec-loop-handoff: v3 -->"
FEATURE_MARKER = "<!-- spec-loop-feature: {} -->"
CHANGE_MARKER = "<!-- spec-loop-change: {}; base={} -->"
ADD, MODIFY, REMOVE = "add", "modify", "remove"
NO_BASE = "none"
SECTIONS = ("## 仕様", "## 受入基準", "## Red テスト", "## Q&A の回答", "## 参考資料", "## 作らないもの", "## 仕様の穴を見つけたら")
# `## 作らないもの` の小見出し（#851）
NOT_BUILT = ("### 範囲の外", "### 次の版の候補", "### 性能予算")
# 範囲の外の行のうち、次の版で受け持つ候補の印（`references/spec-scope.md` の「範囲の文書」の写し）
NEXT_VERSION = "次の版の候補"
# 性能の要求を渡していない機能の既定（`references/nfr.md` の「既定の原則」）
NO_PERFORMANCE_BUDGET = ("要求なし——この Issue は性能の要求（数字のある予算）を渡していない。"
                         "速さのための最適化（キャッシュ・並列化・索引の追加など）をしない。最適化は、計測で予算を超えたと示せたときだけ。")
# ケースの変化（受入基準の表の `変化` の列）
CASE_ADDED, CASE_CHANGED, CASE_KEPT, CASE_REMOVED = "追加", "変更", "回帰", "削除"
# Red テストが「実装が無い」で落ちたときの文言の頭（生成する Red テストの `self.fail` と同じ）
MISSING = "未実装: "
# 実装の状態についての前提（#294）。scaffold の `SKILL.md`・`handoff-issue.md`・dev-loop の `spec-gap.md` は
# この 2 つをそのまま持つ（`scripts/test-scaffold.py` が突き合わせる）。本文は `KEPT_GREEN` を持つ
PREMISE = "Red テストと受入基準は、実装が前の版の状態にあることを前提にしない"
KEPT_GREEN = "周の前に緑だった Red テストが、周の後も緑のままであること"
# Red テストを作っていない本文（#2015。`references/handoff-issue.md` の「Red テストを作っていない本文」の写し）——生成器の無い言語の正本で、
# 本文の `## 仕様` に置く行の頭と、`KEPT_GREEN` の代わりに書く文言。dev-loop の `spec-gap.md` も行の頭をそのまま持つ（`scripts/test-scaffold.py` が突き合わせる）
NO_GENERATOR_LINE = "- Red テストを作っていない: "
KEPT_GREEN_TESTS = "周の前に緑だったテストが、周の後も緑のままであること"
# 受入基準の表の `Red テスト` の列に置く値（#2015）
NOT_MADE = "—（作っていない）"
# 仕様の基準コミット（#874。`references/handoff-issue.md` の「基準コミット」の写し）——本文の `## 仕様` の行の頭と、
# 記録できなかったときの文言。dev-loop の `spec-gap.md` もこの 2 つをそのまま持つ（`scripts/test-scaffold.py` が突き合わせる）
BASE_COMMIT = "- 基準コミット: "
BASE_UNRECORDED = "記録していない"
# 仮回答の印（#875。`references/handoff-issue.md` の「仮回答の印」の写し）——本文の `## 仕様` の行の頭と、受入基準の表の
# Q&A の列で `暫定反映` の No に付ける印。`rebuild-scope.py` と dev-loop の `spec-gap.md` もこの 2 つをそのまま持つ
# （`scripts/test-scaffold.py`・`scripts/test-rebuild-scope.py` が突き合わせる）
PROVISIONAL_LINE = "- 仮回答: "
PROVISIONAL_CELL = "（暫定）"
# まとめた本文（#876。`references/handoff-issue.md` の「まとめた本文」の写し）——2 行目の印・ファイル名・部分の区切り。
# dev-loop の `spec-gap.md` も印をそのまま持つ（`scripts/test-scaffold.py` が突き合わせる）
BUNDLE_MARKER = "<!-- spec-loop-bundle: {} -->"
BUNDLE_FILE = "bundle-{}.md"
BUNDLE_RULE = "---"
# 土台の本文（#1347。`references/handoff-issue.md` の「土台の本文」の写し）——1 行目の印・ファイル名・`issues.json` の項目の鍵と、
# ほかの項目の `depends` に書く依存先の id。handoff の印は持たない（dev-loop はふつうの Issue として読む）
FOUNDATION_MARKER = "<!-- spec-loop-foundation: v1 -->"
FOUNDATION_FILE = "foundation.md"
FOUNDATION_ID = "foundation"
# 土台で作る seed——Red テストのケースのうち、この割合（分子/分母）以上が使う seed
SHARED_SEED = (1, 2)
# コミットの名前（SHA-1 の 40 桁か SHA-256 の 64 桁）
COMMIT_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")

# 生成したファイルの印。**これを持つファイルだけを、消してよい・古いと言ってよい生成物に数える**
GENERATED = "spec-loop scaffold が生成（手で直さない。spec_ir.json を直して作り直す）"

PY_TYPES = {"string": "str", "integer": "int", "number": "float", "boolean": "bool"}
# 項目に null を許す印（`"nullable": true`。`references/spec-ir.md` の「項目」の写し）
NULLABLE = "nullable"
# 配列の順を問わない印（`"unordered": true`。書かなければ順を問う）
UNORDERED = "unordered"
# 機能を呼ぶ機能の id の配列（任意。`references/spec-ir.md` の「呼ばれる機能」。#609）
CALLED_BY = "called_by"
# 機能に関わる範囲の外の行の原文の配列（任意。`references/spec-ir.md` の「作らないもの」。#851）
OUT_OF_SCOPE = "out_of_scope"
# Red テストにしないケースを、仕様の行の原文のまま並べる配列（任意。`references/spec-ir.md` の「Red テストにしない受入基準」。#1301）
ACCEPTANCE = "acceptance"
# 本文の `## 受入基準` の中の小見出し（`acceptance` を持つ機能だけ。`references/handoff-issue.md` の「Red テストにしない受入基準」の写し）
ACCEPTANCE_HEADING = "### Red テストにしない受入基準"
# 機能が対応する形式検査の対象の名前の配列（任意。`references/spec-ir.md` の「形式検査の対象」。#1951）——機能のオブジェクトに置く。トレースのケースの `formal` も同じ対象を指す
FORMAL_KEY = "formal"
# 本文の `## 受入基準` の中の小見出し（機能が指す対象の記録に `環境の仮定` があるときだけ。`references/handoff-issue.md` の「環境の仮定」の写し）
ENV_HEADING = "### 環境の仮定（形式検査が前提にしたこと）"
ENV_INTRO = ("下に挙げた仮定は、形式検査のモデルが前提にした、**実装が守るべき環境**である。**これも受入基準である**——実装が守らなければ、形式検査の「反例なし」は成り立たない"
             "（Red テストは仕様の振る舞いを確かめるが、この仮定は確かめない）。実装して自分で確かめる。確かめる手段が無いなら、dev-loop の縮退の線のとおり、"
             "この環境では原理的に証明できないもの（実際の同時実行・障害）は「未証明」として、手段が無いだけなら BLOCKED として報告する。")
ENV_COPIED = "（機能が指す形式検査の対象の記録の `環境の仮定` を、そのまま写した。）"
# Red テストにも受入基準にもしないと決めた仕様のケース（任意。中間表現の最上位。`[{"ref": <番号>, "reason": <1 行>}]`。
# `references/spec-ir.md` の「決めて外すケース」。#1562）——挙げた番号だけを内訳の「外した」に数え、取りこぼしに数えない
EXCLUDED = "excluded"
EXCLUDED_KEYS = {"ref", "reason"}
# Issue に効かないと利用者と決めた `暫定反映` の Q&A の行（任意。中間表現の最上位。`[{"qa": <No>, "reason": <1 行>}]`。
# `references/spec-ir.md` の「Issue に効かない暫定の行」。#1984）——`--provisional` で、挙げた行だけを「どこからも指されない」に数えない
UNAFFECTING = "provisional_unaffecting"
UNAFFECTING_KEYS = {"qa", "reason"}
# 連携先のリポジトリの Issue（#1979。`references/spec-ir.md` の「連携先の Issue」・`references/handoff-issue.md` の「連携先の Issue の本文」の写し）。
# 中間表現の最上位のキーで、機能のオブジェクトの外に置く——機能の指紋・変化の分け方・開発のリポジトリの Issue の本文は 1 バイトも変わらない
PARTNERS = "partner_issues"
PARTNER_KEYS = {"feature", "partner", "repo", "title", "lines"}
PARTNER_OPTIONAL = {"qa"}
PARTNER_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
PARTNER_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*")
PARTNER_MARKER = "<!-- spec-loop-partner: v1 -->"
PARTNER_OF_MARKER = "<!-- spec-loop-partner-of: {}@{} -->"
PARTNER_FILE = "partner-{}-{}.md"
PARTNERS_INDEX = "partners.json"

# 取りこぼしで止まるときの最後の行（#1562）
UNCOVERED_STOP = "仕様のテストケースが中間表現に揃っていない。生成しない（`references/spec-ir.md` の「Red テストにしない受入基準」）"
# 機能に効く性能の要求の行の `No` の配列（任意。`references/spec-ir.md` の「性能の要求」。#852）
NFR = "nfr"
# 機能に関係する参考資料（UI モック・業務フロー・画面遷移の図など）の、重ね合わせた全体の根からのパスの配列（任意。
# `references/spec-ir.md` の「参考資料」。#951）——指せるのは `requirements/` の中だけ。写しは契約の `refs/` に置き、目録を `refs/index.md` に書く
REFS = "refs"
REQUIREMENTS_DIR = "requirements"
REFS_DIR = "refs"
REFS_INDEX = f"{REFS_DIR}/index.md"
# 目録の行（`- `<パス>`（sha256: `<64 桁>`）`）。目録に載った写しだけを生成物に数える
REFS_LINE = re.compile(r"- `([^`]+)`（sha256: `[0-9a-f]{64}`）")
# 本文の `## 参考資料` の文言（`references/handoff-issue.md` の「参考資料」の写し）
REFS_NOT_CRITERIA = ("**参考資料は受入基準ではない**——受入基準は上の Red テストの表である。参考資料（UI モック・業務フロー・画面遷移の図など）は、"
                     "見た目・配置・機能どうしのつながりを読むためのもの。参考資料が Red テスト・仕様の原文と食い違うと読めたら、"
                     "実装で決めず、仕様の穴として Q&A 表に起票する（下の「仕様の穴を見つけたら」）。")
REFS_NONE = "この機能に結びつけた参考資料（中間表現の `refs`）は無い。"
# 画面の表から引く参考資料（#1099。`references/handoff-issue.md` の「参考資料」と `references/tree.md` の「UI モック」の写し）——
# 画面の表の `機能` の列がその機能の id を挙げる画面ごとに、仕様書・ワイヤーフレームの書き出し・生成したモック。**機能のオブジェクトには入れない**
SCREENS_DIR = "requirements/screens"
WIREFRAME = "requirements/screens/wireframes/{}.svg"
SCREEN_COLUMNS = ("画面ID", "画面名", "機能", "仕様書")
SCREEN_SEPARATOR = "、"
# デザインの正本の参照（#1156。`references/tree.md` の「デザインの正本の参照」と `references/handoff-issue.md` の「デザインの正本」の写し）——
# 正本の根の版の外のファイル。画面を持つ機能の本文の `## 参考資料` にだけ載せ、`scaffold/` の契約にも機能のオブジェクトにも入れない。
# 段落は印 `DESIGN_MARK` で始まり、dev-loop の `references/spec-gap.md` の「デザインの正本」がこの印を見る
DESIGN_PATH = "design/sources.csv"
# 同じファイルを `docs/` の下（版のディレクトリ `docs/v<n>/` の外）にも置ける（#1542）——`docs/` の下を根の直下より先に探し、両方に在れば止める
DESIGN_PATH_IN_DOCS = DOCS + "/" + DESIGN_PATH


def set_root(repo: Path) -> None:
    """正本のディレクトリの名前と spec-loop の置き場所を読み、`DOCS`・`DESIGN_PATH_IN_DOCS`・`OUT_DIR`・`REVIEW_DIR` を直す
    （`merge-versions.py` の `canon_dir`・`spec_loop_dir`——写さない。#1620・#1945）。決められなければ Unjudged（黙って `docs`・直下を読まない）。"""
    global DOCS, DESIGN_PATH_IN_DOCS, OUT_DIR, REVIEW_DIR
    try:
        DOCS = versions.canon_dir(repo)
        place = versions.spec_loop_dir(repo)
    except versions.CanonDirError as exc:
        raise Unjudged(f"{exc}。判定していない") from None
    DESIGN_PATH_IN_DOCS = DOCS + "/" + DESIGN_PATH
    OUT_DIR = versions.spec_loop_join(place, OUT_NAME)
    REVIEW_DIR = versions.spec_loop_join(place, REVIEW_NAME)
DESIGN_COLUMNS = ("対象", "参照", "メモ")
DESIGN_WHOLE = "全体"
DESIGN_MARK = "**デザインの正本**"
REFS_DESIGN = ("**デザインの正本**（`design/sources.csv`。版の外にあり、承認の対象ではない）——この機能の画面の見た目（色・余白・フォント・大きさ・飾り）は、ここを正とする。"
               "dev-loop は、この段落があれば、Red テストの表とは別に、見た目がデザインの正本と合うことを受入基準に足し、比べる手段が無ければ BLOCKED にする"
               "（dev-loop の `spec-gap.md` の「デザインの正本」）。デザインの正本が Red テスト・仕様の原文・画面の表と食い違うと読めたら、"
               "実装で決めず、仕様の穴として Q&A 表に起票する（下の「仕様の穴を見つけたら」）。")
# 生成したモック（screen-spec の `references/mock.md` の「出力」の写し）——生成した場所（`docs` の親からのパス）と、写しの置き場所（`refs/` の下）
MOCK_SCRIPT = "scripts/build-mock.py"
MOCK_OUT = "build/mock/v{}/index.html"
MOCK_COPY = "mock/index.html"
REFS_SCREENS = ("画面の表（`requirements/screens/data/screens.csv` の `機能` の列）がこの機能を挙げる画面——仕様書・ワイヤーフレームの書き出し・生成したモック。"
                "**生成したモックは画面の表から作った生成物で、承認の対象は画面の表である**——機能の変更の判定には使わない。モックのコードを実装に流用しない。")
# 呼ぶ側の分岐の書き起こし（任意。`references/spec-ir.md` の「呼ぶ側の分岐」。#855）——分岐の名前 → 見せるもの（`shows`）か
# 該当なし（`none`）。行ごと該当なしは `none` だけ。分岐の名前（`BRANCHES`）は下で `check-spec-exit.py` の `CALLER_BRANCHES` を読む
# （#1340。仕様レビューを抜ける条件 1 の揃いの検査と、課題一覧（案）の未決定事項を同じ定義で数える——写さない）
BRANCHES_KEY = "branches"
SHOWS = "shows"
NONE = "none"
# 課題一覧（案）——Issue の本文と同じ場所に置く（`references/tree.md` の「生成物の置き場所」。#855）
PROPOSALS = "proposals.md"
# 性能の要求の表（重ねた全体の中の場所）と、その列・指標・単位（`references/nfr.md` の写し）
NFR_PATH = "shared/nfr.csv"
NFR_COLUMNS = ("No", "対象", "指標", "上限", "単位", "条件", "根拠")
NFR_ID = re.compile(r"N-[0-9]{3,}")
METRICS = ("p50", "p95", "p99", "最大")
NFR_UNIT = "ms"
# 上限（正の数。生成する性能テストにそのまま Python の数として書くので、この形だけを許す——先頭の 0 の付いた整数部 `0300` は Python の数にならず、
# 4300 桁を超える整数は Python が読まない。整数部は 9 桁・小数部は 6 桁まで）
LIMIT = re.compile(r"(0|[1-9][0-9]{0,8})(\.[0-9]{1,6})?")
# 性能テストの置き場所（`scaffold/` の中）と、1 回のテストで実装を呼ぶ回数
PERF_DIR = "perf"
PERF_CALLS = 200

# トレースのケース（#923。`references/spec-ir.md` の「トレースのケース」が原本）——形式検査の反例の実行順を、実装の口で強制して再現する
TRACE = "trace"
# 決定表のケース（#1898。`references/spec-ir.md` の「決定表のケース」）
TABLES = "tables"
TABLE_KEYS = {"base", "rules"}
# 実装に求める口: 呼び出しのキーワード引数（段の前で呼ぶ）と、状態を空に戻すモジュールの関数
CHECKPOINT = "checkpoint"
RESET = "reset_state"
# 入出力のケースの前提・後の状態（#1298。`references/spec-ir.md` の「前提と後の状態」が原本）。
# 実装に求める口は、`reset_state()`（上）と、入口の無い前提を作るモジュールの関数 `seed(<名前>, /, **値)`
SETUP = "setup"
AFTER = "after"
SEED = "seed"
# 実行ごとに変わる出力の比べ方（#1299。`references/spec-ir.md` の「実行ごとに変わる出力」が原本）。
# 期待の項目の値に `{"$any": <型>}`（型だけを見る）か `{"$ref": "<束ねた名前>.<出力の項目>"}`（前に返った値と同じ）を書く。
# 呼び出し（と、ケースの本体）に `as` を書くと、その結果を名前で束ねて後ろの `$ref` が指せる
ANY = "$any"
REF = "$ref"
AS = "as"
REF_FORM = re.compile(r"([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]*)")
# `spec/formal/<対象>/` の対象の名前（`references/tree.md` の「形式検査のモデル」）
FORMAL_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
FORMAL_RECORD = "README.md"
# 1 段を待つ秒（来なければ、その順にはならないと読んで順の強制をやめる）と、呼び出しが全部終わるまでの上限の秒
TRACE_STEP_WAIT = 2
TRACE_LIMIT = 60


class Unjudged(Exception):
    """判定していない（2）。"""


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


spec_exit = _load("check_spec_exit", "check-spec-exit.py")
# 呼ぶ側の分岐の名前（#1340。原本は `check-spec-exit.py`。`references/spec-ir.md` の分岐の表と同じ）
BRANCHES = spec_exit.CALLER_BRANCHES
qa = spec_exit.pptx.qa
versions = _load("merge_versions", "merge-versions.py")
# 内部の層の Q&A 表の、重ねた全体の中の場所（`merge-versions.py` のもの。写さない——#353）
INTERNAL_QA_PATH = versions.INTERNAL_QA_PATH
# 範囲の文書の置き場所と「範囲の外」の節の読み方は `build-proposal.py` のもの（写さない——#851）
proposal = _load("build_proposal", "build-proposal.py")
SCOPE_PATH = proposal.SCOPE_PATH
# 比べ方は `diff-versions.py` のもの（`compare_maps` は純粋な関数。重ねるのはこのスクリプトの `versions`）
diffs = _load("diff_versions", "diff-versions.py")
# リリースのタグの命名は `check-frozen.py` のもの（`releases`。写さない）
frozen = _load("check_frozen", "check-frozen.py")
baseline = _load("formal_baseline", "formal-baseline.py")
# システム設計書の成果物の表の検査と機能一覧の読み方は `check-design-csv.py` のもの（写さない——#957）
design = _load("check_design_csv", "check-design-csv.py")
# 画面の関門は `check-spec-exit.py` が読み込んだ `screen-gate.py` のもの（写さない——#1097）
screens = spec_exit.screens
# 基盤要件の表の検査とゲートの判定は `check-infra-csv.py` のもの（写さない——#950）
infra = _load("check_infra_csv", "check-infra-csv.py")
# 外部の profile の関門は `profile-gate.py` のもの（写さない——#1457）
profiles = _load("profile_gate", "profile-gate.py")
# 仕様レビューの記録の表の読み方は `check-review-record.py` のもの（写さない——#1044）
review = _load("check_review_record", "check-review-record.py")
REVIEW_NAME = "spec-review"
# 正本の根からの相対パス（spec-loop の置き場所の下。#1945——`set_root` が直す）
REVIEW_DIR = REVIEW_NAME
# 決定表の入力の分け方・組み合わせ・抜けと矛盾は `decision-table.py` のもの（写さない——Formal Checker の総当たりと同じ決まり。#1898）
dtable = _load("decision_table", "decision-table.py")


def merged(path: str) -> str:
    """重ね合わせた全体の中のパスを、利用者が開ける形（`build/merged/…`）で書く。"""
    return f"{MERGED_DIR}/{path}"


# ---------------------------------------------------------------- 中間表現を検査する

def one_line(value) -> bool:
    """空でない 1 行の文字列か（生成するコードのコメントと表のセルに載せるので、制御文字を許さない）。"""
    return (isinstance(value, str) and value.strip() != ""
            and not any(unicodedata.category(c) == "Cc" for c in value))


# 中間表現の検査が当てる名前の決まりを持つ生成器（#2016。`check_ir` が置く——検査の入れ子の関数に引数で渡して回らないため）
NAMING = None


def module_name(value) -> bool:
    return isinstance(value, str) and all(NAME.fullmatch(part) and not keyword.iskeyword(part)
                                          for part in value.split("."))


def surrogates(obj, where: str = "spec_ir.json") -> list[str]:
    """孤立したサロゲート（`"\\ud800"` は JSON として読めるが UTF-8 で書けない）を、キーと値の全部から探す。

    **書く途中で落ちて契約を切り詰めないため**、生成より前に、どの文字列にも許さない。
    """
    if isinstance(obj, str):
        return [f"{where}: UTF-8 で書けない文字（孤立したサロゲート）を含む"] if any(
            unicodedata.category(c) == "Cs" for c in obj) else []
    if isinstance(obj, dict):
        found = []
        for key, value in obj.items():
            found += surrogates(key, f"{where}（キー）") + surrogates(value, f"{where}.{key}")
        return found
    if isinstance(obj, list):
        return [p for i, v in enumerate(obj) for p in surrogates(v, f"{where}[{i}]")]
    return []


def keys_problem(where: str, obj, required: set[str], optional: set[str] = frozenset()) -> list[str]:
    if not isinstance(obj, dict):
        return [f"{where}: オブジェクトでない"]
    problems = []
    for key in sorted(required - obj.keys()):
        problems.append(f"{where}: `{key}` が無い")
    for key in sorted(obj.keys() - required - optional):
        problems.append(f"{where}: 決まりに無いキー `{key}`（書いても生成物に現れない）")
    return problems


def nullable(field) -> bool:
    """項目が null を許すか（`"nullable": true`）。書いていない項目は今までどおり null を拒む。"""
    return isinstance(field, dict) and field.get(NULLABLE) is True


def value_fits(kind: str, value) -> bool:
    if kind == "string":
        return isinstance(value, str)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        # `NaN`・`Infinity` は JSON として読めてしまうが、値として比べられない。
        # 整数は `math.isfinite` に渡さない——桁が大きいと float に直せず OverflowError で落ちる
        if isinstance(value, bool):
            return False
        return isinstance(value, int) or (isinstance(value, float) and math.isfinite(value))
    return isinstance(value, bool)


def check_field(at: str, field) -> list[str]:
    """項目 1 つの型・`enum`・`nullable`（と、配列の `items`・`unordered`・オブジェクトの `properties`。#1300）。中の項目も同じ決まりで見る。"""
    kind = field.get("type") if isinstance(field, dict) else None
    required, optional = {"type"}, {"enum", NULLABLE}
    if kind == "array":
        required, optional = {"type", "items"}, {NULLABLE, UNORDERED}
    elif kind == "object":
        required, optional = {"type", "properties"}, {NULLABLE}
    found = keys_problem(at, field, required, optional)
    if found:
        return found
    problems = []
    if field["type"] not in ALL_TYPES:
        return [f"{at}: 型 `{field['type']}` は決まりに無い（{' / '.join(ALL_TYPES)}）"]
    # `false` は省くのと同じ意味になる——同じ意味の書き方を 2 つ作ると、機能の指紋が違う値になる
    for key in (NULLABLE, UNORDERED):
        if key in field and field[key] is not True:
            problems.append(f"{at}: `{key}` は true だけを書く（{'null を許さない' if key == NULLABLE else '順を問う'}なら省く）")
    if kind == "array":
        problems += check_field(f"{at}.items", field["items"])
    elif kind == "object":
        problems += check_fields(f"{at}.properties", field["properties"], True, False)
    elif "enum" in field:
        enum = field["enum"]
        if not isinstance(enum, list) or not enum:
            problems.append(f"{at}: enum は 1 つ以上の値の配列")
        elif not all(value_fits(field["type"], v) for v in enum):
            problems.append(f"{at}: enum の値が型 {field['type']} でない")
        # `json.dumps` の文字列で比べると `1` と `1.0` を別の値と数える
        elif any(a == b for i, a in enumerate(enum) for b in enum[i + 1:]):
            problems.append(f"{at}: enum の値が重複している")
    return problems


def check_fields(where: str, fields, at_least_one: bool, output: bool) -> list[str]:
    if not isinstance(fields, dict):
        return [f"{where}: オブジェクトでない"]
    problems = []
    if at_least_one and not fields:
        problems.append(f"{where}: 項目が 1 つも無い")
    for name, field in fields.items():
        at = f"{where}.{name}"
        if not NAME.fullmatch(name) or NAMING.field_reserved(name):
            problems.append(f"{at}: 項目名の形に反する（英小文字で始まり英小文字・数字・_、{NAMING.field_note}）")
        if output and name == RESERVED_OUTPUT:
            problems.append(f"{at}: 正常時の出力に `{RESERVED_OUTPUT}` は使えない（失敗の形と見分けられない）")
        problems += check_field(at, field)
    return problems


def is_composite(field) -> bool:
    """項目が配列か入れ子のオブジェクトか（#1300）。"""
    return isinstance(field, dict) and field.get("type") in COMPOSITE


def shape_of(field: dict):
    """項目の形——型と、配列の要素・オブジェクトの項目（`nullable`・`enum`・`unordered` は入れない）。`$ref` が指す項目と書く項目の形を比べるのに使う。"""
    if field["type"] == "array":
        return ("array", shape_of(field["items"]))
    if field["type"] == "object":
        return ("object", tuple((name, shape_of(field["properties"][name])) for name in sorted(field["properties"])))
    return field["type"]


def check_dynamic(where: str, value: dict, field: dict, bound: dict[str, dict]) -> list[str]:
    """期待の項目の値 `{"$any": <型>}`・`{"$ref": "<名前>.<項目>"}`（#1299）。`bound` は、この呼び出しより前に `as` で束ねた {名前: 出力の項目}。

    配列・入れ子のオブジェクト（#1300）の中の値にも書ける——`$any` の型は書く項目の型（`array`・`object` でもよい）、`$ref` は出力の項目（一番外の項目）を指す。
    """
    if len(value) != 1:
        return [f"{where}: `{ANY}` か `{REF}` のどちらか 1 つだけを書く（{json.dumps(value, ensure_ascii=False)}）"]
    if ANY in value:
        if value[ANY] not in ALL_TYPES:
            return [f"{where}.{ANY}: 型 `{value[ANY]}` は決まりに無い（{' / '.join(ALL_TYPES)}）"]
        if value[ANY] != field["type"]:
            return [f"{where}.{ANY}: 項目の型 {field['type']} と違う（{value[ANY]}）"]
        return []
    found = REF_FORM.fullmatch(value[REF]) if isinstance(value[REF], str) else None
    if not found:
        return [f"{where}.{REF}: `<束ねた名前>.<出力の項目>` の形でない（{json.dumps(value[REF], ensure_ascii=False)}）"]
    name, item = found.groups()
    if name not in bound:
        return [f"{where}.{REF}: `{name}` は、この呼び出しより前に `{AS}` で束ねた名前でない（後ろの呼び出し・自分自身・書いていない名前は指せない）"]
    target = bound[name].get(item)
    if not isinstance(target, dict) or target.get("type") not in ALL_TYPES:
        return [f"{where}.{REF}: `{name}` の入口の出力に項目 `{item}` が無い"]
    if target["type"] != field["type"]:
        return [f"{where}.{REF}: 指す項目 {name}.{item} の型 {target['type']} が、項目の型 {field['type']} と違う"]
    if is_composite(field) and shape_of(target) != shape_of(field):
        return [f"{where}.{REF}: 指す項目 {name}.{item} の形（中の型）が、項目の形と違う"]
    return []


def check_value(where: str, field: dict, value, bound: dict[str, dict] | None, unordered: bool) -> list[str]:
    """項目 1 つの値（`nullable` の `null` は型も enum も見ない）。配列・入れ子のオブジェクトは中の値まで見る（#1300）。

    `unordered` は、順を問わない配列の要素の中か——どの要素に当たるかが決まらないので、`$any`・`$ref` を書けない。
    """
    if bound is not None and is_dynamic_value(value):
        if unordered:
            return [f"{where}: 順を問わない配列（`{UNORDERED}`）の要素の中には `{ANY}`・`{REF}` を書けない（どの要素に当たるか決まらない）"]
        return check_dynamic(where, value, field, bound)
    if value is None and nullable(field):
        return []  # null は enum に書かない（enum の値は型に合うものだけ）
    if field["type"] == "array":
        if not isinstance(value, list):
            return [f"{where}: 型 array でない（{json.dumps(value, ensure_ascii=False)}）"]
        inner = unordered or field.get(UNORDERED) is True
        problems = []
        for index, item in enumerate(value):
            problems += check_value(f"{where}[{index}]", field["items"], item, bound, inner)
        return problems
    if field["type"] == "object":
        if not isinstance(value, dict):
            return [f"{where}: 型 object でない（{json.dumps(value, ensure_ascii=False)}）"]
        return check_values(where, value, field["properties"], bound, unordered)
    if not value_fits(field["type"], value):
        return [f"{where}: 型 {field['type']} でない（{json.dumps(value, ensure_ascii=False)}）"]
    if isinstance(field.get("enum"), list) and value not in field["enum"]:
        return [f"{where}: enum に無い値（{json.dumps(value, ensure_ascii=False)}）"]
    return []


def check_values(where: str, values, fields: dict, bound: dict[str, dict] | None = None, unordered: bool = False) -> list[str]:
    """`values` が `fields` の項目をちょうど全部、その型と enum で持つか（`nullable` の項目の `null` は型も enum も見ない）。

    `bound` を渡すと（期待だけ。#1299）、項目の値に `$any`・`$ref` を書ける——型・`enum` の代わりに `check_dynamic` が見る。
    配列・入れ子のオブジェクト（#1300）は中の値まで見る。
    """
    if not isinstance(values, dict):
        return [f"{where}: オブジェクトでない"]
    problems = []
    for name in sorted(fields.keys() - values.keys()):
        problems.append(f"{where}: 項目 `{name}` が無い")
    for name in sorted(values.keys() - fields.keys()):
        problems.append(f"{where}: 決まりに無い項目 `{name}`")
    for name in sorted(values.keys() & fields.keys()):
        field = fields[name]
        if not isinstance(field, dict) or field.get("type") not in ALL_TYPES:
            continue  # 項目の定義の誤りは別に出ている
        if is_composite(field) and not valid_field(field):
            continue  # 中の項目の定義の誤りも別に出ている
        problems += check_value(f"{where}.{name}", field, values[name], bound, unordered)
    return problems


def valid_field(field) -> bool:
    """項目の定義が、中の項目まで決まりに合うか——合わない定義の上では値を見ない（定義の誤りは `check_fields` が出している）。"""
    return not check_field("field", field)


def is_dynamic_value(value) -> bool:
    """期待の項目の値が、等しさでなく型・同一性で比べるもの（`$any`・`$ref` のどちらかを持つオブジェクト）か。"""
    return isinstance(value, dict) and (ANY in value or REF in value)


def contains_dynamic(value) -> bool:
    """期待の値が `$any`・`$ref` を、配列・入れ子のオブジェクトの中も含めて持つか（#1300）。"""
    if is_dynamic_value(value):
        return True
    if isinstance(value, dict):
        return any(contains_dynamic(item) for item in value.values())
    return isinstance(value, list) and any(contains_dynamic(item) for item in value)


def check_binding(where: str, call: dict, fields_out: dict, bound: dict[str, dict]) -> list[str]:
    """呼び出し（かケースの本体）の `as`——結果を束ねる名前（#1299）。期待を持つ呼び出しだけが束ねられ、名前は 1 つのケースの中で重ならない。"""
    name = call[AS]
    if not isinstance(name, str) or not NAME.fullmatch(name):
        return [f"{where}.{AS}: 名前の形に反する（英小文字で始まり英小文字・数字・_）: {name!r}"]
    if "expected" not in call:
        return [f"{where}.{AS}: `expected` の無い呼び出しの結果は束ねられない（失敗の形は項目を持たない）"]
    if name in bound:
        return [f"{where}.{AS}: 名前 `{name}` が、同じケースの前の `{AS}` と重なっている"]
    bound[name] = fields_out
    return []


def check_qa_refs(where: str, refs, answered: dict[str, dict[str, str]], provisional: bool = False) -> list[str]:
    """`provisional`（`--provisional`。#875）なら `暫定反映` の行も指してよい——本文に仮回答の印を付けて渡す。"""
    if not isinstance(refs, list):
        return [f"{where}: 配列でない"]
    problems = []
    for no in refs:
        # 共有の表（`Q-`）と内部の表（`D-`）の番号。どちらの表の行も根拠に指せる（`references/spec-ir.md`。#339）。
        # 番号の形は `check-qa-csv.py` の定数を読む——起票元の印（#278）を写さない
        if not isinstance(no, str) or not (qa.NUMBER.fullmatch(no) or qa.is_internal_number(no)):
            problems.append(f"{where}: Q&A の No の形に反する（{no!r}）")
        elif no not in answered:
            problems.append(f"{where}: {no} は Q&A 表に無い")
        elif (state := answered[no]["状態"].strip()) != qa.DONE and not (provisional and qa.is_provisional(answered[no])):
            problems.append(f"{where}: {no} は状態が {state}（{qa.DONE}"
                            + (f"・{qa.PROVISIONAL}" if provisional else "") + " でない）")
    if len(set(map(str, refs))) != len(refs):
        problems.append(f"{where}: Q&A の No が重複している")
    return problems


def check_source(where: str, sources, whole: Path) -> list[str]:
    """`whole` は重ね合わせた全体の根。`source` はそこからのパス（`spec/order.md`）。"""
    if not isinstance(sources, list) or not sources:
        return [f"{where}: 仕様のファイルの配列（1 つ以上）でない"]
    problems = []
    spec_root = (whole / SPEC_DIR).resolve()
    for rel in sources:
        if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
            problems.append(f"{where}: 重ね合わせた全体の根からの相対パスでない（{rel!r}）")
            continue
        path = (whole / rel).resolve()
        if spec_root not in path.parents:
            problems.append(f"{where}: {rel} は {SPEC_DIR}/ の中に無い")
        elif any(part.startswith(".") for part in path.relative_to(spec_root).parts):
            # `check-spec-exit.py` は `.` で始まる場所を走査しない——そこを指すと未決定の印が関門を素通りする
            problems.append(f"{where}: {rel} は `.` で始まる場所にある（関門が未決定の印を見ない）")
        elif versions.is_formal(path.relative_to(whole.resolve()).as_posix()):
            # 形式検査のモデル（`spec/formal/`）も `check-spec-exit.py` は走査しない——仕様から書き起こした写しで、原文ではない（#908）
            problems.append(f"{where}: {rel} は形式検査のモデル（{versions.FORMAL_DIR}）の中にある（仕様の原文でなく、関門が未決定の印を見ない）")
        elif rel == IR_PATH or path == (whole / IR_PATH).resolve():
            problems.append(f"{where}: {rel} は中間表現そのもの（仕様の原文を指す）")
        elif not path.is_file():
            problems.append(f"{where}: {rel} が無い")
    return problems


def check_refs(where: str, refs, whole: Path) -> list[str]:
    """機能の `refs`（#951）——重ね合わせた全体の根からのパスで、`requirements/` の中に**原文のまま**在るファイル。

    在るかは `requirements/` の下のファイルの一覧と文字列で比べる（`resolve` で比べない）——`requirements/./a.svg`・`../`・
    大文字小文字だけ違う綴りは、大文字小文字を区別しないファイルシステムでも在ることにしない（写しの置き場所と本文のパスが一意に決まるように）。"""
    if not isinstance(refs, list) or not refs:
        return [f"{where}: 参考資料のファイルの配列（1 つ以上）でない"]
    problems = []
    folder = whole / REQUIREMENTS_DIR
    present = ({path.relative_to(whole).as_posix() for path in folder.rglob("*") if path.is_file()}
               if folder.is_dir() else set())
    for rel in refs:
        if not isinstance(rel, str) or not one_line(rel):
            problems.append(f"{where}: 重ね合わせた全体の根からの相対パスでない（{rel!r}）")
        elif "`" in rel or "\\" in rel or rel.splitlines() != [rel]:
            # 本文のコードスパンと目録の行（`REFS_LINE`）に書けず、目録から読み戻せない——外した後に写しが残る
            problems.append(f"{where}: {rel!r} はバッククォートか \\ か行の区切り（U+2028 など）を含む（本文と目録に書けない）")
        elif not rel.startswith(f"{REQUIREMENTS_DIR}/"):
            problems.append(f"{where}: {rel} は {REQUIREMENTS_DIR}/ の中に無い（参考資料は利用者向けの要求の図・モックを指す）")
        elif any(part.startswith(".") for part in rel.split("/")):
            problems.append(f"{where}: {rel} は `.` で始まる場所にある")
        elif rel not in present:
            problems.append(f"{where}: {rel} が無い（重ね合わせた全体の {REQUIREMENTS_DIR}/ に、この綴りのファイルが無い）")
    if len(set(map(str, refs))) != len(refs):
        problems.append(f"{where}: 同じファイルを 2 度指している")
    return problems


def check_ref(where: str, ref, sources, whole: Path) -> list[str]:
    """ケースの `ref`——仕様の中でそのケースの元になった行の番号（決定表の `R-F10`・テストケースの `F1-5b` など。#465）。
    機能の `source` の原文のどれかに、前後に英数字・`_`・`-` が続かない形で現れなければ断る（別の番号の一部は数えない）。
    英数字には全角の英数字も含める（`R-F10ａ` は別の番号）。後ろに `.`・`/`・`:` と数字が続く形（`R-F10.1`・`R-F10/2`）も別の番号とみなし、
    数字で始まる `ref` は前に英数字と `.`・`/`・`:` が付く形（`R-F10.1` の `1`）を別の番号の一部とみなす——
    `R-F10.`（文末）・`R-F10.md`・`R-F10/R-F11` の `R-F11` は在ることにする。
    **値（入力・期待）が仕様と一致するかは見ない**——仕様の表の書式は spec-loop の決まりに無い。"""
    if not isinstance(ref, str) or not one_line(ref) or ref != ref.strip():
        return [f"{where}: 仕様の中の番号（1 行・前後に空白なし）でない: {ref!r}"]
    sub = r"(?<![A-Za-z0-9Ａ-Ｚａ-ｚ０-９][./:])" if ref[:1].isdigit() else ""
    pattern = re.compile(rf"(?<![A-Za-z0-9_\-Ａ-Ｚａ-ｚ０-９]){sub}{re.escape(ref)}(?![A-Za-z0-9_\-Ａ-Ｚａ-ｚ０-９]|[./:][0-9])")
    spec_root = (whole / SPEC_DIR).resolve()
    for rel in sources if isinstance(sources, list) else []:
        # 読むのは check_source が通す原文だけ（全体の根からの相対・spec/ の中）——外のファイルを読まない
        if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
            continue
        path = (whole / rel).resolve()
        if not path.is_relative_to(spec_root):
            continue
        try:
            if path.is_file() and pattern.search(path.read_text(encoding="utf-8")):
                return []
        except (OSError, UnicodeDecodeError, ValueError):
            continue  # 読めない原文は source の検査と未決定の印の関門が言う
    return [f"{where}: {ref} が仕様の原文（source）のどこにも無い——書き起こしの誤りか、仕様の後からの修正とのずれ"]


def path_vars(path: str) -> list[str]:
    return PATH_VAR.findall(path)


def check_path_vars(where: str, path: str, fields: dict, templates: dict[str, str]) -> list[str]:
    problems = []
    if "{" in PATH_VAR.sub("", path) or "}" in PATH_VAR.sub("", path):
        problems.append(f"{where}: 波括弧が対になっていない: {path!r}")
    names = path_vars(path)
    for name in sorted(set(names)):
        if name not in fields:
            problems.append(f"{where}: パスの変数 {{{name}}} が operation.input の項目に無い")
        if names.count(name) > 1:
            problems.append(f"{where}: パスの変数 {{{name}}} が重複している")
        if name in fields and nullable(fields[name]):
            problems.append(f"{where}: パスの変数 {{{name}}} は {NULLABLE} にできない（パスの値は null にならない）")
        if name in fields and is_composite(fields[name]):
            problems.append(f"{where}: パスの変数 {{{name}}} は配列・オブジェクトにできない（パスの値は 1 つの文字列になる）")
    # OpenAPI では変数の名前だけが違うパスは同じパスなので、並べると無効になる（メソッドが違っても）
    template = PATH_VAR.sub("{}", path)
    if templates.setdefault(template, path) != path:
        problems.append(f"{where}: {path} は {templates[template]} と変数の名前だけが違う（OpenAPI では同じパス）")
    return problems


def check_ir(ir, whole: Path, answered: dict[str, dict[str, str]], path_rules: bool = True,
             provisional: bool = False, naming: "Generator | None" = None) -> list[str]:
    """`path_rules` が偽なら、パスの変数の決まり（#289）を当てない——前の版の中間表現だけ（#319。`classify`）。
    `provisional`（`--provisional`。#875）なら、`qa` が `暫定反映` の行を指してよい。
    `naming` は名前の決まり（入口の名前・項目名の予約語と `impl_module` の形）を持つ生成器（#2016）——省けば Python の決まり（`naming_for`）。"""
    global NAMING
    NAMING = naming or PYTHON
    problems = surrogates(ir)
    if problems:
        return problems + ["孤立したサロゲートを含む中間表現は、ほかの規則を見ない"]
    problems = keys_problem("spec_ir.json", ir, {"spec_ir_version", "title", "features"}, ({"impl_module", EXCLUDED, UNAFFECTING}) | {PARTNERS})
    if problems and not isinstance(ir, dict):
        return problems
    # `1.0 == True == 1` なので、値ではなく型ごと見る
    if type(ir.get("spec_ir_version")) is not int or ir.get("spec_ir_version") != IR_VERSION:
        problems.append(f"spec_ir.json: spec_ir_version が {IR_VERSION} でない")
    if "impl_module" in ir and not NAMING.impl_ok(ir["impl_module"]):
        problems.append(f"spec_ir.json: impl_module が{NAMING.impl_shape}に反する: {ir['impl_module']!r}")
    if "title" in ir and not one_line(ir["title"]):
        problems.append("spec_ir.json: title が空か、1 行でない")
    if EXCLUDED in ir:
        problems += check_excluded(ir[EXCLUDED])
    if UNAFFECTING in ir:
        problems += check_unaffecting(ir[UNAFFECTING])
    features = ir.get("features")
    if not isinstance(features, list) or not features:
        problems.append("spec_ir.json: features が 1 つ以上の配列でない")
        return problems

    feature_ids, operation_ids, routes, case_ids = set(), set(), set(), set()
    templates = {}  # 変数の名前を消したパス → 最初に使ったパス
    # トレースのケースは、ほかの機能の入口も呼ぶ（#923）——先に全部の入口を集める（後ろの機能の入口も指せる）
    ops = operations(ir)
    traced = staged = seeded = False
    type_names = {}  # pascal(operation.id) → 最初に使った operation.id
    for index, feature in enumerate(features):
        where = f"features[{index}]"
        before = len(problems)
        found = keys_problem(where, feature, {"id", "title", "source", "qa", "operation", "cases"},
                             {CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})
        if found:
            problems += found
            if not isinstance(feature, dict):
                continue
        fid = feature.get("id")
        if not isinstance(fid, str) or not FEATURE_ID.fullmatch(fid):
            problems.append(f"{where}: id の形に反する（F- に 3 桁以上の数字）: {fid!r}")
            fid = None
        elif fid in feature_ids:
            problems.append(f"{where}: id {fid} が重複している")
        else:
            feature_ids.add(fid)
            where = fid
        if "title" in feature and not one_line(feature["title"]):
            problems.append(f"{where}: title が空か、1 行でない")
        if "source" in feature:
            problems += check_source(f"{where}.source", feature["source"], whole)
        if "qa" in feature:
            problems += check_qa_refs(f"{where}.qa", feature["qa"], answered, provisional)
        if REFS in feature:
            problems += check_refs(f"{where}.{REFS}", feature[REFS], whole)
        if OUT_OF_SCOPE in feature:
            problems += check_out_of_scope(f"{where}.{OUT_OF_SCOPE}", feature[OUT_OF_SCOPE], whole)
        if ACCEPTANCE in feature:
            problems += check_acceptance(f"{where}.{ACCEPTANCE}", feature[ACCEPTANCE], feature.get("source"), whole)
        if NFR in feature:
            problems += check_nfr(f"{where}.{NFR}", feature[NFR], whole)
        if FORMAL_KEY in feature:
            problems += check_formal_targets(f"{where}.{FORMAL_KEY}", feature[FORMAL_KEY], whole)
        problems += check_env_records(where, formal_targets(feature), whole)
        if BRANCHES_KEY in feature:
            problems += check_branches(f"{where}.{BRANCHES_KEY}", feature, whole)

        op = feature.get("operation")
        fields_in, fields_out, errors = {}, {}, []
        if "operation" in feature:
            found = keys_problem(f"{where}.operation", op, {"id", "method", "path", "input", "output"}, {"errors"})
            problems += found
            if isinstance(op, dict):
                oid = op.get("id")
                if not isinstance(oid, str) or not NAME.fullmatch(oid) or NAMING.reserved(oid):
                    problems.append(f"{where}.operation.id: 形に反する（英小文字で始まり英小文字・数字・_、{NAMING.reserved_note}）: {oid!r}")
                elif oid in operation_ids:
                    problems.append(f"{where}.operation.id: {oid} が重複している")
                elif pascal(oid) in type_names:
                    # `a_1` と `a1`・`foo_bar` と `foo__bar` は別の id だが、型の名前が同じになり上書きし合う
                    problems.append(f"{where}.operation.id: {oid} は {type_names[pascal(oid)]} と"
                                    f"同じ型の名前 {pascal(oid)}Input / {pascal(oid)}Output になる")
                else:
                    operation_ids.add(oid)
                    type_names[pascal(oid)] = oid
                method, path = op.get("method"), op.get("path")
                if method not in METHODS:
                    problems.append(f"{where}.operation.method: 決まりに無い（{' / '.join(METHODS)}）: {method!r}")
                if not isinstance(path, str) or not path.startswith("/") or not one_line(path):
                    problems.append(f"{where}.operation.path: / で始まる 1 行でない: {path!r}")
                # メソッドが決まりに無い（配列など）なら入口の重複は見ない——組にできず TypeError で落ちる
                elif method in METHODS and (method, path) in routes:
                    problems.append(f"{where}.operation: {method} {path} が重複している")
                elif method in METHODS:
                    routes.add((method, path))
                if "input" in op:
                    problems += check_fields(f"{where}.operation.input", op["input"], False, False)
                    fields_in = op["input"] if isinstance(op["input"], dict) else {}
                if path_rules and isinstance(path, str) and path.startswith("/") and one_line(path):
                    problems += check_path_vars(f"{where}.operation.path", path, fields_in, templates)
                if "output" in op:
                    problems += check_fields(f"{where}.operation.output", op["output"], True, True)
                    fields_out = op["output"] if isinstance(op["output"], dict) else {}
                errors = op.get("errors", [])
                if not isinstance(errors, list):
                    problems.append(f"{where}.operation.errors: 配列でない")
                    errors = []
                else:
                    for name in errors:
                        if not isinstance(name, str) or not ERROR_NAME.fullmatch(name):
                            problems.append(f"{where}.operation.errors: 名前の形に反する: {name!r}")
                    if len(set(map(str, errors))) != len(errors):
                        problems.append(f"{where}.operation.errors: 重複している")

        cases = feature.get("cases")
        if "cases" in feature and (not isinstance(cases, list) or not cases):
            problems.append(f"{where}.cases: 1 つ以上の配列でない")
            continue
        if isinstance(cases, list) and cases and all(isinstance(c, dict) and TRACE in c for c in cases):
            # 性能テストと課題一覧はケースの入力を使う——入出力のケースが 1 つも無い機能は、それらを作れない
            problems.append(f"{where}.cases: 入出力のケース（`{TRACE}` でないもの）が 1 つも無い")
        for cindex, case in enumerate(cases or []):
            at = f"{where}.cases[{cindex}]"
            trace_case = isinstance(case, dict) and TRACE in case
            if trace_case:
                found = keys_problem(at, case, {"id", "title", TRACE}, {"qa", "ref"})
            else:
                found = keys_problem(at, case, {"id", "title", "input"}, {"expected", "error", "qa", "ref", SETUP, AFTER, AS})
            if found:
                problems += found
                if not isinstance(case, dict):
                    continue
            cid = case.get("id")
            if not isinstance(cid, str) or fid is None or not re.fullmatch(rf"{re.escape(fid)}-C[0-9]+", cid):
                problems.append(f"{at}: id の形に反する（<機能の id>-C<数字>）: {cid!r}")
            elif cid in case_ids:
                problems.append(f"{at}: id {cid} が重複している")
            else:
                case_ids.add(cid)
                at = cid
            if "title" in case and not one_line(case["title"]):
                problems.append(f"{at}: title が空か、1 行でない")
            if trace_case:
                traced = True
                problems += check_trace(f"{at}.{TRACE}", case[TRACE], ops, whole)
            else:
                # 呼ぶ順（`setup` → 本体 → `after`）に、`as` で束ねた名前を足していく（`$ref` は前の呼び出しだけを指せる。#1299）
                bound: dict[str, dict] = {}
                for key in (SETUP, AFTER):
                    if key in case:
                        staged = True
                        seeded = seeded or (isinstance(case[key], list)
                                            and any(isinstance(item, dict) and SEED in item for item in case[key]))
                if SETUP in case:
                    problems += check_stage(f"{at}.{SETUP}", case[SETUP], ops, bound)
                if "input" in case:
                    problems += check_values(f"{at}.input", case["input"], fields_in)
                if ("expected" in case) == ("error" in case):
                    problems.append(f"{at}: expected と error のちょうど片方だけを書く")
                elif "expected" in case:
                    problems += check_values(f"{at}.expected", case["expected"], fields_out, bound)
                elif case["error"] not in errors:
                    problems.append(f"{at}.error: operation.errors に無い: {case['error']!r}")
                if AS in case:
                    problems += check_binding(at, case, fields_out, bound)
                if AFTER in case:
                    problems += check_stage(f"{at}.{AFTER}", case[AFTER], ops, bound)
            if "qa" in case:
                problems += check_qa_refs(f"{at}.qa", case["qa"], answered, provisional)
            if "ref" in case:
                problems += check_ref(f"{at}.ref", case["ref"], feature.get("source"), whole)
        if TABLES in feature:
            problems += check_tables(f"{where}.{TABLES}", feature, fields_in, fields_out, errors, answered, provisional, whole)
            if len(problems) == before:
                # 機能のどこかに形の違反があれば比べない——崩れたケースで落ちずに、違反の名指しで止める（2 パス目の指摘）
                problems += table_clashes(f"{where}.{TABLES}", feature, fields_out)
    if traced and RESET in operation_ids:
        problems.append(f"spec_ir.json: 入口の名前 `{RESET}` は、トレースのケースが実装に求める口（状態を空に戻す関数）と重なる")
    elif staged and RESET in operation_ids:
        problems.append(f"spec_ir.json: 入口の名前 `{RESET}` は、前提・後の状態（`{SETUP}`・`{AFTER}`）のケースが実装に求める口（状態を空に戻す関数）と重なる")
    if seeded:
        # 口 `seed` は入口の関数と並ぶモジュールの関数なので、入口の名前と重ならない。入力の項目の名前も避ける
        # （`checkpoint` と同じ扱い——口の名前を入力の項目に持つ入口の呼び出しを、口と読み違えない）
        if SEED in operation_ids:
            problems.append(f"spec_ir.json: 入口の名前 `{SEED}` は、`{SETUP}`・`{AFTER}` が実装に求める口（入口の無い前提を作る関数）と重なる")
        for oid, op in sorted(ops.items()):
            if SEED in op_fields(op, "input"):
                problems.append(f"spec_ir.json: 入口 {oid} の入力に項目 `{SEED}` がある（`{SETUP}`・`{AFTER}` の口の名前と重なる）")
    if PARTNERS in ir:
        problems += check_partners(ir[PARTNERS], features, whole, answered, provisional)
    return problems + check_called_by(features)


def check_tables(where: str, feature: dict, fields_in: dict, fields_out: dict, errors: list,
                 answered: dict[str, dict[str, str]], provisional: bool, whole: Path) -> list[str]:
    """機能の `tables`（#1898。`references/spec-ir.md` の「決定表のケース」）。形の違反と、分けた組み合わせの抜け・矛盾・上限を見る。
    **分け方と抜け・矛盾の判定は `decision-table.py` のもの**（読み込む——写さない）。"""
    tables = feature[TABLES]
    if not isinstance(tables, list) or not tables:
        return [f"{where}: 決定表の 1 つ以上の配列でない"]
    cases = {c.get("id"): c for c in feature.get("cases", []) if isinstance(c, dict)} if isinstance(feature.get("cases"), list) else {}
    problems = []
    for tindex, table in enumerate(tables):
        at = f"{where}[{tindex}]"
        found = keys_problem(at, table, TABLE_KEYS)
        if found:
            problems += found
            if not isinstance(table, dict):
                continue
        base = cases.get(table.get("base")) if isinstance(table.get("base"), str) else None
        if base is None:
            problems.append(f"{at}.base: 同じ機能の入出力のケースの id でない: {table.get('base')!r}")
        elif is_trace(base) or SETUP in base or AFTER in base or AS in base or "input" not in base:
            problems.append(f"{at}.base: {table['base']} は前提・後の状態・束ねる名前の無い入出力のケースでない")
        rules = table.get("rules")
        shape = dtable.rule_problems(at, fields_in, rules)
        problems += shape
        if shape:
            continue
        for rindex, rule in enumerate(rules):
            rat = f"{at}.rules[{rindex}]"
            problems += check_ref(f"{rat}.ref", rule["ref"], feature.get("source"), whole)
            if "expected" in rule:
                if contains_dynamic(rule["expected"]):
                    problems.append(f"{rat}.expected: `{ANY}`・`{REF}` は書けない（組み合わせごとに同じ期待と比べる）")
                else:
                    problems += check_values(f"{rat}.expected", rule["expected"], fields_out)
            elif rule["error"] not in errors:
                problems.append(f"{rat}.error: operation.errors に無い: {rule['error']!r}")
            if "qa" in rule:
                problems += check_qa_refs(f"{rat}.qa", rule["qa"], answered, provisional)
        _, stops = dtable.judge(fields_in, rules)
        problems += [f"{at}: {line}" if not line.startswith("  ") else line for line in stops]
    return problems


def table_clashes(where: str, feature: dict, fields_out: dict) -> list[str]:
    """決定表のケースが、手で書いた入出力のケース・ほかの表のケースと同じ入力に違う結果を期待していれば名指す（どの実装でも緑にできない Red テストを出さない）。
    比べるのは前提・後の状態・`as`・`$any`・`$ref` の無い入出力のケース（入力だけで結果が決まるもの）。機能の形の検査を全部通った機能にだけ当てる。
    Red テストが等しいと見る期待を違うと読まないように、比べる前に順を問わない配列（`unordered`）だけを並べ替え、整数の値の数（`1.0`）を整数にする——
    順を問う配列の並びの違いは食い違いに数える。"""
    seen: dict[str, tuple[str, str]] = {}
    for case in sorted(feature["cases"], key=case_order):
        if not is_trace(case) and not is_staged(case) and not is_dynamic(case) and "input" in case:
            seen.setdefault(json.dumps(canonical(case["input"]), ensure_ascii=False), (case["id"], result_key(case, fields_out)))
    problems = []
    for case in table_cases(feature):
        key = json.dumps(canonical(case["input"]), ensure_ascii=False)
        other = seen.setdefault(key, (case["id"], result_key(case, fields_out)))
        if other[1] != result_key(case, fields_out):
            problems.append(f"{where}: {case['id']}（{case['ref']}）と {other[0]} が同じ入力 {key} に違う結果を期待する——どの実装でも両方は緑にならない")
    return problems


def result_key(case: dict, fields_out: dict) -> str:
    result = {"expected": loose(case["expected"], {"type": "object", "properties": fields_out})} if "expected" in case else {"error": case["error"]}
    return json.dumps(result, ensure_ascii=False, sort_keys=True)


def loose(value, field: dict | None):
    """食い違いを比べる形——項目の定義（`field`）が順を問わない配列（`unordered`）の値だけを並べ替え、整数の値の数は整数にする
    （順を問わない配列の並び・`1` と `1.0` を違う結果と読まない。順を問う配列の並びは残す）。"""
    field = field if isinstance(field, dict) else {}
    if isinstance(value, dict):
        properties = field.get("properties") if isinstance(field.get("properties"), dict) else {}
        return {key: loose(item, properties.get(key)) for key, item in value.items()}
    if isinstance(value, list):
        items = [loose(item, field.get("items")) for item in value]
        if field.get(UNORDERED) is True:
            items.sort(key=lambda item: json.dumps(item, ensure_ascii=False, sort_keys=True))
        return items
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def operations(ir) -> dict[str, dict]:
    """{入口の名前: 入口}。形の崩れた機能・入口は飛ばす（誤りは `check_ir` が別に出す）。名前が重複すれば最初のもの。"""
    found = {}
    for feature in ir.get("features", []) if isinstance(ir, dict) and isinstance(ir.get("features"), list) else []:
        op = feature.get("operation") if isinstance(feature, dict) else None
        if isinstance(op, dict) and isinstance(op.get("id"), str):
            found.setdefault(op["id"], op)
    return found


def op_fields(op: dict, key: str) -> dict:
    fields = op.get(key)
    return fields if isinstance(fields, dict) else {}


def op_errors(op: dict) -> list:
    errors = op.get("errors", [])
    return errors if isinstance(errors, list) else []


def check_call(where: str, call, ops: dict[str, dict], result: bool, bound: dict[str, dict] | None = None) -> list[str]:
    """トレースの 1 つの呼び出し。`result` なら期待（`expected` か `error`）も持つ（`setup`・`after`）。

    `bound` を渡すのは入出力のケースの `setup`・`after` だけ（#1299）——期待に `$any`・`$ref` を書け、`as` で結果を束ねられる。
    トレースのケースの呼び出しには書けない（`bound` が無い）。
    """
    problems = keys_problem(where, call, {"operation", "input"},
                            ({"expected", "error"} | ({AS} if bound is not None else set())) if result else set())
    if not isinstance(call, dict):
        return problems
    name = call.get("operation")
    op = ops.get(name) if isinstance(name, str) else None
    if op is None:
        if "operation" in call:
            problems.append(f"{where}.operation: 中間表現の入口に無い: {name!r}")
        return problems
    if not result and CHECKPOINT in op_fields(op, "input"):
        problems.append(f"{where}: 入口 {name} の入力に項目 `{CHECKPOINT}` がある（トレースの口の引数と重なる）")
    if "input" in call:
        problems += check_values(f"{where}.input", call["input"], op_fields(op, "input"))
    if result:
        if ("expected" in call) == ("error" in call):
            problems.append(f"{where}: expected と error のちょうど片方だけを書く")
        elif "expected" in call:
            problems += check_values(f"{where}.expected", call["expected"], op_fields(op, "output"), bound)
        elif call["error"] not in op_errors(op):
            problems.append(f"{where}.error: 入口 {name} の errors に無い: {call['error']!r}")
        # 期待の `$ref` を見てから束ねる——自分自身の結果は指せない
        if AS in call and bound is not None:
            problems += check_binding(where, call, op_fields(op, "output"), bound)
    return problems


def check_seed(where: str, item) -> list[str]:
    """入口の無い前提を作る口 `seed` の呼び出し（`{"seed": <名前>, "values": {<項目>: <値>}}`。`references/spec-ir.md` の「前提と後の状態」）。"""
    problems = keys_problem(where, item, {SEED, "values"})
    if not isinstance(item, dict):
        return problems
    name = item.get(SEED)
    if "seed" in item and (not isinstance(name, str) or not NAME.fullmatch(name)):
        problems.append(f"{where}.{SEED}: 前提の名前の形に反する（英小文字で始まり英小文字・数字・_）: {name!r}")
    values = item.get("values")
    if "values" in item:
        if not isinstance(values, dict) or not values:
            problems.append(f"{where}.values: 1 つ以上の項目のオブジェクトでない")
        else:
            for key, value in values.items():
                if not NAME.fullmatch(key):
                    problems.append(f"{where}.values: 項目の名前の形に反する（英小文字で始まり英小文字・数字・_）: {key!r}")
                if not (value is None or isinstance(value, (str, bool)) or value_fits("number", value)):
                    problems.append(f"{where}.values.{key}: 文字列・数・真偽・null のどれでもない（{json.dumps(value, ensure_ascii=False)}）")
    return problems


def check_stage(where: str, items, ops: dict[str, dict], bound: dict[str, dict]) -> list[str]:
    """入出力のケースの `setup`・`after`——入口の呼び出し（`{"operation", "input", "expected" か "error", "as"}`）か、口 `seed` の呼び出しの配列（1 つ以上）。

    `bound` は、このケースでここまでに `as` で束ねた {名前: 出力の項目}（#1299。呼び出しの順に足していく）。
    """
    if not isinstance(items, list) or not items:
        return [f"{where}: 1 つ以上の呼び出しの配列でない"]
    problems = []
    for index, item in enumerate(items):
        at = f"{where}[{index}]"
        problems += check_seed(at, item) if isinstance(item, dict) and SEED in item else check_call(at, item, ops, True, bound)
    return problems


def check_trace(where: str, trace, ops: dict[str, dict], whole: Path) -> list[str]:
    """トレースのケースの `trace`（`references/spec-ir.md` の「トレースのケース」）。"""
    problems = keys_problem(where, trace, {"formal", "calls", "steps"}, {"setup", "outcomes", "after"})
    if not isinstance(trace, dict):
        return problems
    if "formal" in trace:
        formal = trace["formal"]
        if not isinstance(formal, str) or not FORMAL_NAME.fullmatch(formal):
            problems.append(f"{where}.formal: 形式検査の対象の名前の形に反する（英小文字・数字・ハイフン）: {formal!r}")
        elif not (whole / versions.FORMAL_DIR / formal / FORMAL_RECORD).is_file():
            problems.append(f"{where}.formal: {versions.FORMAL_DIR}{formal}/{FORMAL_RECORD} が無い"
                            "（反例を出した形式検査のモデルの記録を指す）")
    calls = trace.get("calls")
    if "calls" in trace:
        if not isinstance(calls, dict) or len(calls) < 2:
            problems.append(f"{where}.calls: 2 つ以上の呼び出しのオブジェクトでない")
            calls = None
        else:
            for who, call in calls.items():
                if not NAME.fullmatch(who):
                    problems.append(f"{where}.calls: 呼び出しの名前の形に反する（英小文字で始まり英小文字・数字・_）: {who!r}")
                problems += check_call(f"{where}.calls.{who}", call, ops, False)
    if "steps" in trace:
        steps = trace["steps"]
        if not isinstance(steps, list) or len(steps) < 2:
            problems.append(f"{where}.steps: 2 つ以上の段の配列でない")
        else:
            seen = set()
            for index, step in enumerate(steps):
                if not (isinstance(step, list) and len(step) == 2 and all(isinstance(part, str) for part in step)):
                    problems.append(f"{where}.steps[{index}]: [呼び出しの名前, 段の名前] の形でない")
                    continue
                who, name = step
                if calls is not None and who not in calls:
                    problems.append(f"{where}.steps[{index}]: 呼び出し {who!r} が calls に無い")
                if not NAME.fullmatch(name):
                    problems.append(f"{where}.steps[{index}]: 段の名前の形に反する（英小文字で始まり英小文字・数字・_）: {name!r}")
                seen.add(who)
            if calls is not None and [who for who in calls if who not in seen]:
                problems.append(f"{where}.steps: 段に出ない呼び出しがある: "
                                + ", ".join(who for who in calls if who not in seen))
    for key in ("setup", "after"):
        if key in trace:
            items = trace[key]
            if not isinstance(items, list) or not items:
                problems.append(f"{where}.{key}: 1 つ以上の呼び出しの配列でない")
                continue
            for index, call in enumerate(items):
                problems += check_call(f"{where}.{key}[{index}]", call, ops, True)
    if "outcomes" in trace:
        outcomes = trace["outcomes"]
        if not isinstance(outcomes, list) or (calls is not None and len(outcomes) != len(calls)):
            problems.append(f"{where}.outcomes: 呼び出しの数と同じ長さの配列でない")
        elif calls is not None:
            called = [ops[c["operation"]] for c in calls.values()
                      if isinstance(c, dict) and isinstance(c.get("operation"), str) and c["operation"] in ops]
            for index, outcome in enumerate(outcomes):
                if not any(outcome_fits(outcome, op) for op in called):
                    problems.append(f"{where}.outcomes[{index}]: どの呼び出しの入口の出力（か errors）の形にも合わない:"
                                    f" {json.dumps(outcome, ensure_ascii=False)}")
    if "outcomes" not in trace and "after" not in trace:
        problems.append(f"{where}: outcomes と after のどちらも無い（トレースの後に何も確かめない）")
    return problems


def outcome_fits(outcome, op: dict) -> bool:
    if isinstance(outcome, dict) and set(outcome) == {RESERVED_OUTPUT}:
        return outcome[RESERVED_OUTPUT] in op_errors(op)
    return not check_values("outcome", outcome, op_fields(op, "output"))


# 表の区切りの行（`| --- | :-: |`・先頭の `|` の無い `--- | ---`）。**`|` を 1 つ以上含む**——単独の `---`（水平線）は区切りと読まない
TABLE_SEPARATOR = re.compile(r"\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|?|\|\s*:?-+:?\s*\|")


def scope_rows(text: str) -> list[tuple[str, tuple[str, str] | None]] | None:
    """範囲の文書の「範囲の外」の節の行と、その行が表の行なら表の見出しの 2 行（見出しと区切り）。節が無ければ None。

    行は前後の空白を落とした原文で、範囲の文書での並びの順。**空の行・見出しの行・表の見出しと区切りの行は行に数えない**。
    **表は、`|` を含む行の次の行が区切りの行（`| --- |`・`--- | ---`）であるところから始まり**、`|` を含む空でない行が続くあいだ続く
    （先頭の `|` の無い表も表と読む。区切りの行の無い `|` の行の並びは表ではなく、ふつうの行）。
    """
    body = proposal.out_of_scope(text)
    if body is None:
        return None
    return rows_with_header([line.strip() for line in body])


def rows_with_header(lines: list[str]) -> list[tuple[str, tuple[str, str] | None]]:
    """前後の空白を落とした行の並びから、(行, その行が表の行なら表の見出しの 2 行) を並びの順に返す（`scope_rows` の表の読み方）。
    **空の行・見出しの行・表の見出しと区切りの行は行に数えない**（`acceptance` の原文の表の見出しにも同じ読み方を当てる。#1301）。"""
    rows: list[tuple[str, tuple[str, str] | None]] = []
    header: tuple[str, str] | None = None  # 続いている表の見出しの 2 行
    index = 0
    while index < len(lines):
        line = lines[index]
        if header is not None and line and "|" in line:
            rows.append((line, header))
            index += 1
            continue
        header = None
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if "|" in line and "-" in following and TABLE_SEPARATOR.fullmatch(following):
            header = (line, following)
            index += 2
            continue
        if line and not proposal.heading_level(line):
            rows.append((line, None))
        index += 1
    return rows


def check_out_of_scope(where: str, picked, whole: Path) -> list[str]:
    """機能の `out_of_scope`（#851。`references/spec-ir.md` の「作らないもの」）。

    **挙げた行が、範囲の文書の「範囲の外」の節に原文のまま在ること**だけを見る——その機能に関わるかは書き起こす側の判断。
    """
    if not isinstance(picked, list) or not picked:
        return [f"{where}: 範囲の外の行の原文の 1 つ以上の配列でない"]
    problems = []
    if any(not isinstance(row, str) or not one_line(row) or row != row.strip() for row in picked):
        problems.append(f"{where}: 前後に空白の無い 1 行の文字列でない行がある")
    if len(set(map(str, picked))) != len(picked):
        problems.append(f"{where}: 重複している")
    if problems:
        return problems
    path = whole / SCOPE_PATH
    if not path.is_file():
        return [f"{where}: 範囲の文書 {merged(SCOPE_PATH)} が無い"]
    try:
        rows = scope_rows(path.read_bytes().decode("utf-8-sig"))
    except UnicodeDecodeError:
        return [f"{where}: 範囲の文書 {merged(SCOPE_PATH)} を UTF-8 として読めない"]
    if rows is None:
        return [f"{where}: 範囲の文書 {merged(SCOPE_PATH)} に見出しに「{proposal.OUT_OF_SCOPE}」を含む節が無い"]
    present = {text for text, _ in rows}
    return [f"{where}: 範囲の文書の「{proposal.OUT_OF_SCOPE}」の節に、この行が原文のまま無い"
            f"（表の見出し・区切りの行は挙げない）: {row!r}" for row in picked if row not in present]


def check_excluded(listed) -> list[str]:
    """中間表現の最上位の `excluded`（#1562。`references/spec-ir.md` の「決めて外すケース」）の形——配列で、要素は `ref`（仕様のケースの番号）と
    `reason`（外す理由）だけを持つオブジェクト、どちらも空でない 1 行、`ref` は重複させない（全角と半角は同じ番号に数える）。
    **空の配列は許す**——v2 以降の版は `features` 以外のキーを消せず置き換えるだけなので（`references/versions.md`）、前の版の `excluded` を無くすには `[]` を書く。
    **番号が仕様のケースに在るか・Red テストか受入基準にもあるかは、ここでは見ない**——仕様の原文が要るので内訳（`coverage_lines`）が見て、作業中の版でだけ止める。"""
    where = f"spec_ir.json.{EXCLUDED}"
    if not isinstance(listed, list):
        return [f"{where}: Red テストにも受入基準にもしないと決めたケースの配列でない"]
    problems, seen = [], set()
    for i, item in enumerate(listed):
        at = f"{where}[{i}]"
        found = keys_problem(at, item, EXCLUDED_KEYS)
        if found:
            problems += found
            continue
        if not one_line(item["ref"]):
            problems.append(f"{at}.ref: 仕様のケースの番号が空か、1 行でない")
        else:
            number = unicodedata.normalize("NFKC", item["ref"]).strip()
            if number in seen:
                problems.append(f"{at}.ref: {number} を 2 度挙げた")
            seen.add(number)
        if not one_line(item["reason"]):
            problems.append(f"{at}.reason: 外す理由が空か、1 行でない（Red テストにも受入基準にもしないと決めた理由を 1 行で書く）")
    return problems


def check_partners(listed, features: list, whole: Path, answered: dict[str, dict[str, str]], provisional: bool = False) -> list[str]:
    """中間表現の最上位の `partner_issues`（#1979。`references/spec-ir.md` の「連携先の Issue」）の形と照合。

    要素は `feature`（中間表現の機能の id）・`partner`（連携先の名前。小文字・数字・`-`）・`repo`（`owner/repo`）・`title`・`lines`（連携先が守ることの原文の行。
    その機能の `source` の仕様の原文に原文のまま在る行だけ——`acceptance` と同じ読み方）と、任意の `qa`（連携先の Issue の根拠にする Q&A の No）。
    **`feature` と `partner` の組は 1 度だけ**、**同じ `partner` は 1 つの `repo` だけを指す**（連携先の名前が別のリポジトリを指すと、登録先が決まらない）。
    **空の配列は許す**——v2 以降の版は前の版のキーを置き換えるので、連携先の Issue を要らなくするには `[]` を書く。
    """
    where = f"spec_ir.json.{PARTNERS}"
    if not isinstance(listed, list):
        return [f"{where}: 連携先の Issue の配列でない"]
    by_id = {f["id"]: f for f in features if isinstance(f, dict) and isinstance(f.get("id"), str)}
    problems, seen, repos = [], set(), {}
    for i, item in enumerate(listed):
        at = f"{where}[{i}]"
        found = keys_problem(at, item, PARTNER_KEYS, PARTNER_OPTIONAL)
        if found:
            problems += found
            continue
        feature, partner, repo = item["feature"], item["partner"], item["repo"]
        if not isinstance(feature, str) or feature not in by_id:
            problems.append(f"{at}.feature: 中間表現の機能の id でない（{feature!r}）")
        if not isinstance(partner, str) or not PARTNER_NAME.fullmatch(partner):
            problems.append(f"{at}.partner: 連携先の名前の形（小文字・数字・`-`）に反する（{partner!r}）")
        if not isinstance(repo, str) or not PARTNER_REPO.fullmatch(repo):
            problems.append(f"{at}.repo: `owner/repo` の形に反する（{repo!r}）")
        if isinstance(feature, str) and isinstance(partner, str):
            if (feature, partner) in seen:
                problems.append(f"{at}: 機能 {feature} と連携先 {partner} の組が重複している")
            seen.add((feature, partner))
        if isinstance(partner, str) and isinstance(repo, str):
            if repos.setdefault(partner, repo) != repo:
                problems.append(f"{at}.repo: 連携先 {partner} が別のリポジトリ（{repos[partner]}）も指している——登録先が決まらない")
        if not one_line(item["title"]):
            problems.append(f"{at}.title: 空か、1 行でない")
        sources = by_id[feature].get("source") if isinstance(feature, str) and feature in by_id else None
        problems += check_acceptance(f"{at}.lines", item["lines"], sources, whole, "連携先が守ること")
        problems += [f"{at}.lines[{n}]: 内部の層（開発者の決定。`D-`）の行——別のリポジトリの Issue に載せない"
                     for n, row in enumerate(item["lines"]) if isinstance(row, str) and qa.is_internal_number(re.split(r"[,|]", row.strip().lstrip("|"), maxsplit=1)[0].strip())]
        if "qa" in item:
            problems += check_qa_refs(f"{at}.qa", item["qa"], answered, provisional)
            problems += [f"{at}.qa: {no} は内部の層（開発者の決定）の行——別のリポジトリの Issue に載せない"
                         for no in item["qa"] if isinstance(no, str) and qa.is_internal_number(no)]
    return problems


def partner_qa(ir: dict) -> set[str]:
    """`partner_issues` の `qa` が指す No の全部（検査を通った後に呼ぶ）。"""
    return {no for item in ir.get(PARTNERS, []) for no in item.get("qa", [])}


def check_unaffecting(listed) -> list[str]:
    """中間表現の最上位の `provisional_unaffecting`（#1984。`references/spec-ir.md` の「Issue に効かない暫定の行」）の形——配列で、要素は `qa`（Q&A の No）と
    `reason`（Issue に効かない理由）だけを持つオブジェクト、どちらも空でない 1 行、`qa` は Q&A の No の形（共有の `Q-`・内部の `D-`）で重複させない。
    **空の配列は許す**——`excluded` と同じく、v2 以降の版は前の版のキーを置き換えるだけなので、無くすには `[]` を書く。
    **No が表に在るか・`暫定反映` か・機能やケースが指していないかは、ここでは見ない**——作業中の版の関門（`unaffecting_problems`）が見る（凍結した前の版は直せない）。"""
    where = f"spec_ir.json.{UNAFFECTING}"
    if not isinstance(listed, list):
        return [f"{where}: Issue に効かないと決めた {qa.PROVISIONAL} の行の配列でない"]
    problems, seen = [], set()
    for i, item in enumerate(listed):
        at = f"{where}[{i}]"
        found = keys_problem(at, item, UNAFFECTING_KEYS)
        if found:
            problems += found
            continue
        no = item["qa"]
        if not isinstance(no, str) or not (qa.is_internal_number(no) or qa.NUMBER.fullmatch(no)):
            problems.append(f"{at}.qa: Q&A の No の形に反する（{no!r}）")
        else:
            if no in seen:
                problems.append(f"{at}.qa: {no} を 2 度挙げた")
            seen.add(no)
        if not one_line(item["reason"]):
            problems.append(f"{at}.reason: Issue に効かない理由が空か、1 行でない（どの機能の振る舞いにも効かないと決めた理由を 1 行で書く）")
    return problems


def unaffecting(ir: dict) -> set[str]:
    """中間表現の `provisional_unaffecting` が挙げた No（形を検査した後に呼ぶ。キーが無ければ空）。"""
    return {item["qa"] for item in ir.get(UNAFFECTING, [])}


def unaffecting_problems(ir: dict, answered: dict[str, dict[str, str]]) -> list[str]:
    """作業中の版の関門で、`provisional_unaffecting` が挙げた No を Q&A 表と中間表現に照らす（#1984）——表に在り、状態が `暫定反映` で、
    機能・ケース・決定表の `qa` のどれも指していないこと。形の検査（`check_ir`）を通った後に呼ぶ。"""
    where = f"spec_ir.json.{UNAFFECTING}"
    cited = cited_qa(ir)
    problems = []
    for i, item in enumerate(ir.get(UNAFFECTING, [])):
        at, no = f"{where}[{i}].qa", item["qa"]
        if no not in answered:
            problems.append(f"{at}: {no} は Q&A 表に無い（表から消したなら、挙げた行も消す）")
        elif not qa.is_provisional(answered[no]):
            problems.append(f"{at}: {no} は状態が {answered[no]['状態'].strip()}（{qa.PROVISIONAL} でない）"
                            "——利用者が確かめた行は挙げた行から消す")
        elif no in cited:
            problems.append(f"{at}: {no} を機能・ケースの qa が指している——Issue に効くなら挙げた行から消し、"
                            "効かないなら指している qa から外す（どちらかを利用者に確かめる。連携先の Issue の `partner_issues` の qa も、指している qa に数える）")
    return problems


def formal_targets(feature: dict) -> list[str]:
    """機能が対応する形式検査の対象の名前（#1951）——機能の `formal` の並び、続けてトレースのケースの `formal`（ケースの並び）。重複は 1 度。
    検査の前にも呼ぶので、形の違うものは飛ばす（形の誤りは `check_formal_targets`・`check_trace` が言う）。"""
    names: list[str] = []
    listed = feature.get(FORMAL_KEY)
    for name in listed if isinstance(listed, list) else []:
        if isinstance(name, str) and FORMAL_NAME.fullmatch(name) and name not in names:
            names.append(name)
    cases = feature.get("cases")
    for case in cases if isinstance(cases, list) else []:
        trace = case.get("trace") if isinstance(case, dict) else None
        name = trace.get("formal") if isinstance(trace, dict) else None
        if isinstance(name, str) and FORMAL_NAME.fullmatch(name) and name not in names:
            names.append(name)
    return names


def check_formal_targets(where: str, listed, whole: Path) -> list[str]:
    """機能の `formal`（#1951。`references/spec-ir.md` の「形式検査の対象」）——対象の名前の 1 つ以上の配列で、重ね合わせた全体の
    `spec/formal/<対象>/README.md` が在る。どの性質・仮定が機能に効くかは書き起こす側の判断で、機械は在ることだけを見る。"""
    if not isinstance(listed, list) or len(listed) == 0:
        return [f"{where}: 形式検査の対象の名前の 1 つ以上の配列でない"]
    problems = []
    for name in listed:
        if not isinstance(name, str) or not FORMAL_NAME.fullmatch(name):
            problems.append(f"{where}: 形式検査の対象の名前の形に反する（英小文字・数字・ハイフン）: {name!r}")
        elif not (whole / versions.FORMAL_DIR / name / FORMAL_RECORD).is_file():
            problems.append(f"{where}: {versions.FORMAL_DIR}{name}/{FORMAL_RECORD} が無い（機能が対応する形式検査のモデルの記録を指す）")
    if len([n for n in listed if isinstance(n, str)]) != len(set(n for n in listed if isinstance(n, str))):
        problems.append(f"{where}: 重複している")
    return problems


def env_assumptions(data: bytes) -> list[tuple[str, str]] | None:
    """形式検査の記録（`README.md`）のバイトから `環境の仮定` の (種類, 実装が守ること) の並びを読む（#1951）。行が無い・`なし` は空の並び、形が違えば None。
    読み方は `formal-baseline.py` の `parse_records`・`parse_assumptions`（写さない）。"""
    try:
        records, dup = baseline.parse_records(data.decode("utf-8-sig"), FORMAL_RECORD)
    except UnicodeDecodeError:
        return None
    if any(baseline.ENV in line for line in dup):  # 同じ項目が 2 行ある記録は、どちらを写すかが決まらない
        return None
    value = records.get(baseline.ENV)
    return [] if value is None else baseline.parse_assumptions(value)


def check_env_records(where: str, names: list[str], whole: Path) -> list[str]:
    """機能が指す対象の記録の `環境の仮定` が形どおりか（#1951）。記録が無いことは指す側の検査が言う。形が違えば、Issue に写せないので 1 で止める。"""
    problems = []
    for name in names:
        path = whole / versions.FORMAL_DIR / name / FORMAL_RECORD
        if path.is_file() and env_assumptions(path.read_bytes()) is None:
            problems.append(f"{where}: {versions.FORMAL_DIR}{name}/{FORMAL_RECORD} の「{baseline.ENV}」が `なし` か `<種類>` <1 文> の並びでない"
                            f"（種類は {'・'.join(baseline.ENV_KINDS)}。`references/tree.md` の「環境の仮定」）")
    return problems


def check_acceptance(where: str, listed, sources, whole: Path, what: str = "Red テストにしない受入基準") -> list[str]:
    """機能の `acceptance`（#1301。`references/spec-ir.md` の「Red テストにしない受入基準」）。

    **挙げた行が、機能の `source` の仕様の原文のどれかに原文のまま在ること**だけを見る——どの行が Red テストにしないケースかは書き起こす側の判断。
    表の見出しの行・区切りの行（`| --- |`）・見出しの行は挙げられない（`scope_rows` と同じ読み方で除く。本文には生成のスクリプトが表の見出しを付ける）。
    """
    if not isinstance(listed, list) or not listed:
        return [f"{where}: {what}の行の原文の 1 つ以上の配列でない"]
    problems = []
    if any(not isinstance(row, str) or not one_line(row) or row != row.strip() for row in listed):
        problems.append(f"{where}: 前後に空白の無い 1 行の文字列でない行がある")
    if len(set(map(str, listed))) != len(listed):
        problems.append(f"{where}: 重複している")
    if problems:
        return problems
    lines = source_lines(sources, whole, rows_only=True)
    if lines is None:
        return []  # source が配列でないことは source の検査が言う
    return [f"{where}: 機能の source の仕様の原文に、この行が原文のまま無い（表の見出し・区切りの行・見出しの行は挙げない）: {row!r}"
            for row in listed if row not in lines]


def nfr_rows(text: str) -> tuple[list[str] | None, dict[str, list[tuple[dict[str, str], int]]]]:
    """性能の要求の表の (見出しの列, {No: [(行, セルの数), …]})。表が空なら見出しは None。空の行は数えない。"""
    table = list(csv.reader(io.StringIO(text)))
    if not table:
        return None, {}
    header = [cell.strip() for cell in table[0]]
    found: dict[str, list[tuple[dict[str, str], int]]] = {}
    for cells in table[1:]:
        if not any(cell.strip() for cell in cells):
            continue
        row = {name: (cells[i].strip() if i < len(cells) else "") for i, name in enumerate(header)}
        found.setdefault(row.get("No", ""), []).append((row, len(cells)))
    return header, found


def nfr_row_problems(row: dict[str, str], width: int) -> list[str]:
    """性能の行の形（`references/nfr.md` の「列」と「指標」）。"""
    problems = []
    if width != len(NFR_COLUMNS):
        problems.append(f"列の数が見出しと違う（{width} 列）")
    for name in ("対象", "条件", "根拠"):
        if not one_line(row.get(name, "")):
            problems.append(f"{name} が空か、1 行でない")
    if row.get("指標") not in METRICS:
        problems.append(f"指標が {'・'.join(METRICS)} のどれでもない: {row.get('指標')!r}")
    limit = row.get("上限", "")
    if not LIMIT.fullmatch(limit) or float(limit) <= 0:
        problems.append(f"上限が正の数の形でない（整数部は先頭に 0 を付けない 9 桁まで・小数部は 6 桁まで）: {limit!r}")
    if row.get("単位") != NFR_UNIT:
        problems.append(f"単位が {NFR_UNIT} でない: {row.get('単位')!r}")
    return problems


def check_nfr(where: str, refs, whole: Path) -> list[str]:
    """機能の `nfr`（#852。`references/spec-ir.md` の「性能の要求」）。**指した行だけ**を見る。"""
    if not isinstance(refs, list) or not refs:
        return [f"{where}: 性能の要求の行の No の 1 つ以上の配列でない"]
    problems = [f"{where}: No の形に反する（N- に 3 桁以上の数字）: {no!r}"
                for no in refs if not isinstance(no, str) or not NFR_ID.fullmatch(no)]
    if len(set(map(str, refs))) != len(refs):
        problems.append(f"{where}: 重複している")
    if problems:
        return problems
    path = whole / NFR_PATH
    # 綴りどおりの名前で在ること——大文字小文字を区別しないファイルシステムでは `NFR.csv` も開けるが、生成は重ねた結果を綴りどおりに引く
    if not path.is_file() or path.name not in {child.name for child in path.parent.iterdir()}:
        return [f"{where}: 性能の要求の表 {merged(NFR_PATH)} が無い"]
    try:
        header, found = nfr_rows(path.read_bytes().decode("utf-8-sig"))
    except UnicodeDecodeError:
        return [f"{where}: 性能の要求の表 {merged(NFR_PATH)} を UTF-8 として読めない"]
    if header != list(NFR_COLUMNS):
        return [f"{where}: 性能の要求の表 {merged(NFR_PATH)} の見出しの行が {','.join(NFR_COLUMNS)} でない"]
    for no in refs:
        rows = found.get(no, [])
        if len(rows) != 1:
            problems.append(f"{where}: 性能の要求の表 {merged(NFR_PATH)} に {no} の行が"
                            + ("無い" if not rows else f" {len(rows)} 行ある"))
            continue
        problems += [f"{where}: {no}: {problem}" for problem in nfr_row_problems(*rows[0])]
    return problems


def source_lines(sources, whole: Path, rows_only: bool = False) -> set[str] | None:
    """機能の `source` の原文の行（前後の空白を落とした）。`source` が配列でなければ None（`check_source` が言う）。

    読むのは `check_ref` と同じく、重ね合わせた全体の `spec/` の中の相対パスだけ——外のファイルを読まない。読めない原文は飛ばす。
    """
    if not isinstance(sources, list):
        return None
    lines: set[str] = set()
    spec_root = (whole / SPEC_DIR).resolve()
    for rel in sources:
        if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
            continue
        path = (whole / rel).resolve()
        if not path.is_relative_to(spec_root):  # spec/ の外は読まない
            continue
        try:
            if path.is_file():
                found = [line.strip() for line in path.read_bytes().decode("utf-8-sig").splitlines()]
                # `rows_only`: `rows_with_header` の読み方で、表の見出しと区切りの行・見出しの行を除く（`acceptance`。#1301）
                lines |= {row for row, _ in rows_with_header(found)} if rows_only else set(found)
        except (OSError, UnicodeDecodeError, ValueError):
            continue  # 読めない原文は source の検査と未決定の印の関門が言う
    return lines


def check_branches(where: str, feature: dict, whole: Path) -> list[str]:
    """呼ぶ側の分岐（#855。`references/spec-ir.md` の「呼ぶ側の分岐」）。

    分岐の名前（`BRANCHES`）→ `{"shows": 見せるもの}` か `{"none": 該当なしの理由}`。行ごと該当なしは `{"none": …}` だけ。
    **値は仕様の原文の 1 行**——機能の `source` のどれかに、前後の空白を落として一致する行が在ること**だけ**を見る
    （その行がその分岐を決めているかは書き起こす側の判断）。**呼ばれる関数（`called_by` を持つ機能）には書かない**——分岐は呼ぶ入口に書く。
    """
    branches = feature[BRANCHES_KEY]
    if CALLED_BY in feature:
        return [f"{where}: 呼ばれる関数（{CALLED_BY} を持つ機能）には書かない——呼ぶ側の分岐は、呼ぶ入口の機能に書く"]
    if not isinstance(branches, dict) or not branches:
        return [f"{where}: 分岐の名前から {{\"{SHOWS}\": 原文}} か {{\"{NONE}\": 原文}} への 1 つ以上のオブジェクトでない"]
    problems, texts = [], []
    if NONE in branches:
        if len(branches) != 1:
            return [f"{where}: 行ごとの該当なし（{NONE}）と分岐を一緒に書いている"]
        texts.append((f"{where}.{NONE}", branches[NONE]))
    else:
        for name, value in branches.items():
            if name not in BRANCHES:
                problems.append(f"{where}: 分岐の名前でない（{' / '.join(BRANCHES)}）: {name!r}")
            elif not isinstance(value, dict) or len(value) != 1 or next(iter(value)) not in (SHOWS, NONE):
                problems.append(f"{where}.{name}: {{\"{SHOWS}\": 原文}} か {{\"{NONE}\": 原文}} のどちらか 1 つでない")
            else:
                key = next(iter(value))
                texts.append((f"{where}.{name}.{key}", value[key]))
    good = []
    for at, text in texts:
        if not isinstance(text, str) or not one_line(text) or text != text.strip():
            problems.append(f"{at}: 前後に空白の無い 1 行の文字列でない")
        else:
            good.append((at, text))
    lines = source_lines(feature.get("source"), whole)
    if lines is None:
        return problems
    return problems + [f"{at}: 仕様の原文（source）に、この行が原文のまま無い: {text!r}" for at, text in good if text not in lines]


def check_called_by(features: list) -> list[str]:
    """呼ばれる機能の `called_by`（#609。`references/spec-ir.md` の「呼ばれる機能」）。

    **呼ぶ機能は、重ね合わせた全体の中間表現に在る機能でなければならない**——関数だけを書き起こして、それを呼ぶ入口
    （API・画面・バッチ）がどの機能にも無いまま Issue にする形を止める。呼ぶ関係は循環しない（循環すると、どの機能も入口にならない）。
    **書き起こす側が関数を入口と偽れば（`called_by` を書かなければ）通る**——欄は任意で、機械は申告の整合だけを見る。
    """
    problems, graph = [], {}
    ids = {f.get("id") for f in features if isinstance(f, dict)}
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or CALLED_BY not in feature:
            continue
        fid = feature.get("id")
        where = f"{fid if isinstance(fid, str) and FEATURE_ID.fullmatch(fid) else f'features[{index}]'}.{CALLED_BY}"
        callers = feature[CALLED_BY]
        if not isinstance(callers, list) or not callers:
            problems.append(f"{where}: 呼ぶ機能の id の 1 つ以上の配列でない")
            continue
        good = []
        for caller in callers:
            if not isinstance(caller, str) or not FEATURE_ID.fullmatch(caller):
                problems.append(f"{where}: id の形に反する（F- に 3 桁以上の数字）: {caller!r}")
            elif caller == fid:
                problems.append(f"{where}: 自分自身 {caller} を呼ぶ機能に挙げている")
            elif caller not in ids:
                problems.append(f"{where}: 呼ぶ機能 {caller} が中間表現に無い——呼ぶ入口（API・画面・バッチ）も機能として"
                                "書き起こす。仕様が呼ぶ側を書いていなければ、仕様が確定していない（spec-review に戻す）")
            else:
                good.append(caller)
        if len(set(map(str, callers))) != len(callers):
            problems.append(f"{where}: 重複している")
        if isinstance(fid, str):
            graph[fid] = good
    # 呼ぶ関係の循環——辿った先に、呼ばれない機能（入口）が無い
    state: dict[str, int] = {}  # 1: 辿っている途中・2: 済んだ

    def visit(node: str) -> str | None:
        state[node] = 1
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                return nxt
            if nxt not in state and (found := visit(nxt)):
                return found
        state[node] = 2
        return None

    for node in sorted(graph):
        if node not in state and (looped := visit(node)):
            problems.append(f"{looped}.{CALLED_BY}: 呼ぶ関係が循環している（辿った先に、呼ばれない入口の機能が無い）")
    return problems


# ---------------------------------------------------------------- 入力を読む

def read_answered(path: Path) -> dict[str, dict[str, str]]:
    """Q&A 表の全行を No で引けるようにする（関門を通った後に呼ぶので、表は検査済み）。"""
    return parse_answered(path.read_text(encoding="utf-8-sig"))


def parse_answered(text: str) -> dict[str, dict[str, str]]:
    """Q&A 表の中身を No → 行にする（`read_answered` と同じ。重ねた全体のバイトからも読む）。"""
    reader = csv.reader(io.StringIO(text, newline=""))
    next(reader)
    rows = {}
    for fields in reader:
        if any(f.strip() for f in fields):
            row = dict(zip(qa.COLUMNS, fields))
            rows[row["No"].strip()] = row
    return rows


# dataclass は使わない——importlib で読み込むと sys.modules に無く、dataclass が落ちる（`diff-versions.py` と同じ）
class Loaded:
    """重ね合わせた全体から読んだもの。"""

    def __init__(self, ir: dict, raw: bytes, answered: dict, number: int, docs: Path, scope: bytes | None = None,
                 nfr: bytes | None = None) -> None:
        self.ir = ir
        self.provisional = False  # `--provisional`（#875）——前の版の時点の判定にも同じ旗を当てる（`classify`）
        self.notes: list[str] = []  # 止めずに標準エラーで知らせる行（生成器の無い言語で作らなかったもの。#2015）
        # 決まった基盤要件の 1 行（書く生成と --dry-run で出す。#950）と、`--provisional` で通した暫定の行
        # （項目・決定・根拠の No・その No を指す機能の id。#1998——名指しの行は、この回に作った本文と照らして `infra_lines` が作る）
        self.infra: str | None = None
        self.infra_tentative: list[tuple[str, str, str, list[str]]] = []
        # 基盤要件の言語と、その言語の生成器（#2015）——生成器が無ければ None で、言語に依らない生成物だけを作る。
        # 言語が無い（前の版の時点を表の無いまま見る `--upto`）なら前と同じく Python の生成器で作る
        self.language: str | None = None
        self.generator: Generator | None = PYTHON
        self.scope = scope  # 範囲の文書（`spec/scope.md`）のバイト。無ければ None
        self.nfr = nfr  # 性能の要求の表（`shared/nfr.csv`）のバイト。無ければ None
        # 機能の `source` の仕様の原文（全体の根からのパス → バイト）と、仕様のテストケースの内訳の行（#1301）——`acceptance` の本文と、書く生成・`--dry-run` の報告
        self.spec_texts: dict[str, bytes] = {}
        self.coverage: list[str] = []
        self.uncovered: list[str] = []  # 内訳が止める理由（#1562）——作業中の版の全体を見るときだけ `run` が止める
        # 機能が指す形式検査の対象の環境の仮定（#1951）——対象の名前 → [(種類, 実装が守ること)]。仮定の無い対象は載せない
        self.formal_env: dict[str, list[tuple[str, str]]] = {}
        self.refs: dict[str, bytes] = {}  # 機能の `refs` が指すファイル（全体の根からのパス → バイト。#951）と、画面の表から引いたファイル（#1099）
        # 画面の表から引いた参考資料（#1099）——機能の id → [(画面ID, 画面名, [全体の根からのパス])]（画面の表の並び）。機能のオブジェクトには入れない
        self.screens: dict[str, list[tuple[str, str, list[str]]]] = {}
        self.mock: bytes | None = None  # 生成したモック（書く生成は作ったもの、`--check`・`--red-check` は置いてある写し。#1099）
        # デザインの正本の参照（#1156）——`design/sources.csv` の行 [(対象, 参照, メモ)]（表の並び）。本文にだけ載せ、契約にも機能のオブジェクトにも入れない
        self.design: list[tuple[str, str, str]] = []
        self.fingerprint = ""  # 重ね合わせた全体の入力の指紋（#1707。`check-review-record.py` の `fingerprint`）
        self.design_path = DESIGN_PATH  # 読んだ場所（`docs/design/sources.csv` か根の `design/sources.csv`。本文と知らせる行に出す。#1542）
        self.screen_ids: set[str] = set()  # 重ね合わせた全体の画面の表の画面ID（デザインの正本の `対象` を照らす。#1156）
        self.current = False  # 作業中の版の全体を見ているか（`--upto` が前の版なら False——デザインの正本を読まない。#1156）
        self.raw = raw  # 中間表現のバイト（本文の指紋は機能単位なので、これ全体の sha256 は使わない。#290）
        self.answered = answered  # Q&A の行（No → 行）
        self.number = number  # 重ねた最後の版の番号
        self.docs = docs


def spec_texts(rendered: dict[str, bytes], ir: dict) -> dict[str, bytes]:
    """機能の `source` の綴り → 重ね合わせた全体のその原文（`acceptance_section` が表の見出しを引く。#1301・#1317）。

    **`check_source` と同じ解決で全体の鍵を決める**——全体の `spec/` を一時ディレクトリに置き、`source` の綴りを
    ファイルシステムに解決させ、同じファイル（デバイスと inode）を指す全体の鍵を引く。だから `check_source` が通す綴りは
    どれも原文に届く——`spec/./order.md`（正規化）も、大文字小文字を区別しないファイルシステムでの `spec/Order.md` も。
    文字列で比べると、後者は検査を通るのに原文が引けず、本文に表の見出しの無い裸の行が写る（#1317）。
    解決できない綴り・`spec/` の外を指す綴りは載せない（`check_source` が止める）。"""
    with tempfile.TemporaryDirectory() as tmp:
        whole = Path(tmp)
        keys = {}
        for rel, data in rendered.items():
            if rel.startswith(f"{SPEC_DIR}/"):
                versions.put(whole / rel, data)
        for rel in rendered:
            if rel.startswith(f"{SPEC_DIR}/"):
                found = (whole / rel).stat()
                keys[(found.st_dev, found.st_ino)] = rel
        spec_root = (whole / SPEC_DIR).resolve()
        texts: dict[str, bytes] = {}
        for feature in features_of(ir):
            for rel in feature.get("source", []):
                if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
                    continue
                path = (whole / rel).resolve()
                if not path.is_relative_to(spec_root):
                    continue
                try:
                    found = path.stat()
                except OSError:
                    continue
                key = keys.get((found.st_dev, found.st_ino))
                if key is not None:
                    texts[rel] = rendered[key]
        return texts


def load(repo: Path, upto: int | None = None, provisional: bool = False) -> tuple[int, list[str], Loaded | None]:
    """(終了コード, 出力する行, 読んだもの) を返す。

    `docs/` の版を**メモリ上で**重ね合わせ（`merge-versions.py` の `merge`。同じバイト）、一時ディレクトリに書いて、
    関門・中間表現の検査をそこに当てる。**`build/merged/` には書かない**——`--check`・`--dry-run` は何も書かない。
    `upto` を渡せば v<upto> までを重ねる（無い版なら判定しない）。`provisional` は `--provisional`（`read_whole`。#875）。
    """
    docs = repo / DOCS
    if not docs.is_dir():
        raise Unjudged(f"{docs}: ディレクトリが無い（版は {DOCS}/v1/ から置く。references/versions.md）")
    # 版が 1 つも無い（版に分ける前の構成）は、決まりに反するのではなく移していない——判定しない
    probe: list[str] = []
    try:
        if not versions.find_versions(docs, probe) and not probe:
            raise Unjudged(f"{docs}: 版（v1 など）が 1 つも無い（版に分ける前の構成なら "
                           "references/versions.md の「移し方」で移す）。判定していない")
    except versions.Unreadable as exc:
        raise Unjudged(f"{exc}。重ね合わせていない")
    try:
        problems, found, _, rendered = versions.merge(docs, upto)
    except versions.Unreadable as exc:
        raise Unjudged(f"{exc}。重ね合わせていない")
    except RecursionError:
        # 版の中間表現の入れ子が深すぎて JSON として読めない（`merge-versions.py` は捕まえない）
        raise Unjudged("版の中間表現を読めない（入れ子が深すぎる）。重ね合わせていない")
    if problems:
        return 1, problems + ["版の重ね合わせが決まりに反する（references/versions.md）。生成しない"], None
    if IR_PATH not in rendered:
        raise Unjudged(f"重ね合わせた全体に {IR_PATH} が無い（どの版にも中間表現が無い）。判定していない")
    # 成果物の表の関門は作業中の版の全体だけ（`--upto` で前の版の時点を確かめるときは当てない。`--upto <作業中の版>` には当てる——前の版は凍結していれば直せず、
    # 0.78.0 より前に渡した版は表の決まりを知らない。#957）
    design_gate = upto is None or upto >= max((n for n, _ in versions.find_versions(docs, [])), default=0)
    code, lines, ir, answered = read_whole(rendered, gate=True, provisional=provisional, design_gate=design_gate)
    if code:
        return code, lines, None
    # 基盤要件のゲート（#950）は成果物の表の関門と同じ条件で当てる（前の版の時点を確かめるときは当てない——言語だけは表から読む。#2015）
    code, lines, notes, settled = infra_gate(rendered, provisional, ir) if design_gate else (0, [], [], (None, [], decided_language(rendered)))
    if code:
        return code, lines, None
    # 画面の関門（#1097。`screen-gate.py` の docstring を正とする）も同じ条件で当てる——1 は 1、2・4（判定していない・
    # 画面の表があるのに screen-spec が無いなどで止めた）は 2。画面の表が無ければ何も足さない
    code, lines = screens.check(docs, upto) if design_gate else (0, [])
    if code:
        return (1 if code == screens.EXIT_FAIL else 2), [line.replace(str(docs), DOCS) for line in lines] + [
            "関門（画面の表。screen-gate.py）を通らない。生成しない"], None
    number = upto if upto is not None else len(found)
    loaded = Loaded(ir, rendered[IR_PATH], answered, number, docs, rendered.get(SCOPE_PATH), rendered.get(NFR_PATH))
    loaded.provisional = provisional
    loaded.notes = notes
    loaded.spec_texts = spec_texts(rendered, ir)
    # 検査（`check_env_records`）を通った後なので、指した記録は読める
    for feature in features_of(ir):
        for name in formal_targets(feature):
            found = env_assumptions(rendered.get(f"{versions.FORMAL_DIR}{name}/{FORMAL_RECORD}", b""))
            if found:
                loaded.formal_env[name] = found
    loaded.infra, loaded.infra_tentative, loaded.language = settled
    # 言語の生成器（#2015）——言語が無ければ（関門を当てない前の版の時点で、表が無いか言語が決まっていない）前と同じく Python
    loaded.generator = PYTHON if loaded.language is None else generator_for(loaded.language)
    if loaded.generator is None:
        loaded.notes.append(no_generator_note(loaded.language))
    loaded.coverage, loaded.uncovered = coverage_lines(rendered, ir, loaded.generator is None)
    # 検査（`check_refs`）を通った後なので、指したパスは重ね合わせた全体に在る
    loaded.refs = {rel: rendered[rel] for feature in features_of(ir) for rel in feature.get(REFS, [])}
    # 画面の表から引いた参考資料（#1099）——在るファイルだけを写す
    loaded.screens = linked_screens(rendered, ir)
    loaded.refs.update({rel: rendered[rel] for linked in loaded.screens.values() for _, _, paths in linked for rel in paths})
    # デザインの正本の参照（#1156）を照らす画面ID（読むのは本文を作るモードだけ——`run` の `check_design`）
    loaded.screen_ids = screen_ids(rendered)
    loaded.current = design_gate
    # 入力の指紋（#1707）——記録の関門が最後の `抜けた` の行の指紋と比べる。式は `check-review-record.py` の `fingerprint`（写さない）
    loaded.fingerprint = review.fingerprint(rendered)
    return 0, [], loaded


def check_design(repo: Path, loaded: Loaded) -> tuple[int, list[str]]:
    """デザインの正本の参照（#1156）を読んで `loaded.design` に置く。(終了コード, 止めるときの行) を返す。

    **本文を作るモード（書く生成・`--dry-run`）で、作業中の版の全体を見るときだけ**呼ぶ——参照は本文にだけ載るので、
    `--check`・`--red-check`（本文を作らない。別のリポジトリの CI も当てる）を版の外のファイルで止めない。前の版の時点（`--upto`）では読まない
    （版の外のファイルで、前の版の時点の画面の表と照らすと、後で足した画面を「無い」と言う）。"""
    if not loaded.current:
        return 0, []
    shown, _ = design_source(repo)
    loaded.design_path = shown or DESIGN_PATH
    problems, loaded.design = read_design(repo, loaded.screen_ids)
    if problems:
        return 1, problems + [f"デザインの正本の参照（{loaded.design_path}。references/tree.md の「デザインの正本の参照」）が決まりに反する。生成しない"]
    loaded.notes += design_notes(loaded)
    return 0, []


def design_source(repo: Path) -> tuple[str | None, list[str]]:
    """デザインの正本の参照を読む場所（#1542）。(正本の根からのパス, 違反の行) を返す。

    **`docs/design/sources.csv`（版のディレクトリ `docs/v<n>/` の外）を、根の直下の `design/sources.csv` より先に探す。** 片方だけに在ればそれ、どちらにも無ければ根の直下の名前
    （無いのだから読まれない）。**両方に在れば違反**——どちらかを選ぶと、もう一方が黙って無視される（`docs/` に移したのに根に写しが残った形）。"""
    present = [name for name in (DESIGN_PATH_IN_DOCS, DESIGN_PATH) if (repo / name).exists() or (repo / name).is_symlink()]
    if len(present) == 2:
        return None, [f"{DESIGN_PATH_IN_DOCS} と {DESIGN_PATH} の両方に在る——どちらを正とするか決められない（片方を消す。references/tree.md の「デザインの正本の参照」）"]
    return (present[0] if present else DESIGN_PATH), []


def read_design(repo: Path, screens: set[str]) -> tuple[list[str], list[tuple[str, str, str]]]:
    """デザインの正本の参照（正本の根の `design/sources.csv`。#1156。決まりの正は `references/tree.md` の「デザインの正本の参照」）。

    (違反の行, [(対象, 参照, メモ)]) を返す。**無ければ何も無い**（違反も行も無い——本文は #1156 の前と同じバイト）。
    見出し（`対象,参照,メモ`）・列の数・`対象`（`全体` か、重ね合わせた全体の画面の表の画面ID）・`参照`（空・バッククォート・`\\`・改行）・
    `メモ`（改行）・同じ `対象` と `参照` の組の重複・UTF-8 でない・ファイルでないを違反にする。参照が実在するか・開けるかは見ない。"""
    shown, found_problems = design_source(repo)
    if found_problems:
        return found_problems, []
    path = repo / (shown or DESIGN_PATH)
    if not path.exists() and not path.is_symlink():
        return [], []
    if not path.is_file():
        return [f"{shown}: ファイルでない（読めない）"], []
    try:
        rows = list(csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig"), newline="")))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return [f"{shown}: 読めない（UTF-8 の CSV でない: {exc}）"], []
    if not rows or tuple(cell.strip() for cell in rows[0]) != DESIGN_COLUMNS:
        return [f"{shown}: 見出しの行が {','.join(DESIGN_COLUMNS)} でない"], []
    problems: list[str] = []
    found: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for number, fields in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in fields):
            continue
        where = f"{shown}: {number} 行目"
        if len(fields) != len(DESIGN_COLUMNS):
            problems.append(f"{where}: 列の数が {len(fields)}（{len(DESIGN_COLUMNS)} のはず）")
            continue
        target, ref, memo = (cell.strip() for cell in fields)
        bad = False
        if target != DESIGN_WHOLE and target not in screens:
            problems.append(f"{where}: 対象 {target!r} が {DESIGN_WHOLE} でも、画面の表（{merged(versions.SCREENS_DATA + 'screens.csv')}）の画面ID でもない")
            bad = True
        if not ref:
            problems.append(f"{where}: 参照が空")
            bad = True
        elif "`" in ref or "\\" in ref or ref.splitlines() != [ref]:
            problems.append(f"{where}: 参照にバッククォート・\\・改行を書けない（本文のコードスパンに入れる）")
            bad = True
        if memo.splitlines() not in ([memo], []):
            problems.append(f"{where}: メモに改行を書けない（本文の 1 行に入れる）")
            bad = True
        if not bad and (target, ref) in seen:
            problems.append(f"{where}: 対象 {target!r} と参照 {ref!r} の組が重複している")
            bad = True
        if not bad:
            seen.add((target, ref))
            found.append((target, ref, memo))
    return problems, ([] if problems else found)


def screen_ids(rendered: dict[str, bytes]) -> set[str]:
    """重ね合わせた全体の画面の表の画面ID（無い・読めない・列が無いなら空——表の決まりは画面の関門が見る）。"""
    raw = rendered.get(versions.SCREENS_DATA + "screens.csv")
    if raw is None:
        return set()
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        return {(row.get("画面ID") or "").strip() for row in reader} - {""}
    except (UnicodeDecodeError, csv.Error):
        return set()


def design_rows(loaded: Loaded, fid: str) -> list[tuple[str, str, str]]:
    """その機能の本文に載せるデザインの正本の行（#1156）——`全体` の行と、画面の表がその機能を挙げる画面の行（表の並び）。
    呼ぶのは、その機能を挙げる画面があるとき（`references` の画面の段落の中）だけである。"""
    linked = {screen for screen, _, _ in loaded.screens.get(fid, [])}
    return [row for row in loaded.design if row[0] == DESIGN_WHOLE or row[0] in linked]


def design_notes(loaded: Loaded) -> list[str]:
    """デザインの正本の行のうち、どの本文にも載らないものを知らせる行（止めない。#1156）。"""
    if not loaded.design:
        return []
    if not loaded.screens:
        return [f"デザインの正本の参照（{loaded.design_path}）に行があるが、画面の表がどの機能も挙げない——どの Issue の本文にも載らない"
                "（載るのは画面を持つ機能だけ。references/tree.md の「デザインの正本の参照」）"]
    linked = {screen for found in loaded.screens.values() for screen, _, _ in found}
    return [f"デザインの正本の参照（{loaded.design_path}）の画面 {target} は、画面の表でどの機能にも挙げられていない——この行（{ref}）はどの Issue の本文にも載らない"
            for target, ref, _ in loaded.design if target != DESIGN_WHOLE and target not in linked]


def linked_screens(rendered: dict[str, bytes], ir: dict) -> dict[str, list[tuple[str, str, list[str]]]]:
    """画面の表（重ね合わせた全体の `screens.csv`）の `機能` の列が、中間表現の機能の id を挙げる画面（#1099）。

    機能の id → [(画面ID, 画面名, [仕様書・ワイヤーフレームの書き出しのうち重ね合わせた全体に在るもの])]。並びは画面の表の行の順。
    画面の表が無い・読めない・列が無い・どの画面も機能を挙げないなら空（何も足さない）——表の決まりは関門（screen-spec の検査）が見る。"""
    raw = rendered.get(versions.SCREENS_DATA + "screens.csv")
    if raw is None:
        return {}
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error):
        return {}
    if not all(column in (reader.fieldnames or []) for column in SCREEN_COLUMNS):
        return {}
    ids = {feature["id"] for feature in features_of(ir)}
    linked: dict[str, list[tuple[str, str, list[str]]]] = {}
    for row in rows:
        screen = (row.get("画面ID") or "").strip()
        if not screen:
            continue
        named = {part.strip() for part in (row.get("機能") or "").split(SCREEN_SEPARATOR)} & ids
        if not named:
            continue
        document = (row.get("仕様書") or "").strip()
        # 本文のコードスパンと目録の行に書けない名前（バッククォート・`\\`・行の区切り）は並べない（`check_refs` と同じ理由）
        paths = [rel for rel in ((f"{SCREENS_DIR}/{document}" if document else ""), WIREFRAME.format(screen))
                 if rel and rel in rendered and "`" not in rel and "\\" not in rel and rel.splitlines() == [rel]]
        for fid in sorted(named):
            linked.setdefault(fid, []).append((screen, (row.get("画面名") or "").strip(), paths))
    return linked


def infra_gate(rendered: dict[str, bytes], provisional: bool = False, ir: dict | None = None
               ) -> tuple[int, list[str], list[str], tuple[str | None, list[tuple[str, str, str, list[str]]], str | None]]:
    """基盤要件のゲート（#950。決まりの正は `references/tree.md` の「基盤要件」の「ゲート」）。

    (終了コード, 止めるときの行, 止めずに知らせる行, (決まった基盤要件の行, 暫定の行, 言語)) を返す。暫定の行は (項目, 決定, 根拠の No, その No を指す機能の id)。
    **表が無ければ 1**（#2015）——言語が決まっていないので、Python を仮定して Red テストを作らない。
    形式の違反・未決定・暫定（`check-infra-csv.py` の 1・3・4）なら 1、読めなければ 2。**言語が決まっていれば、生成器の有無に依らず通す**（#2015）——
    生成器の無い言語なら、呼ぶ側が言語に依らない生成物だけを作る（`generator_for`）。

    **`provisional`（`--provisional`。#875）なら、暫定（4）だけの表で止めない**（#1998）——暫定の行の根拠は `暫定反映` の Q&A の行
    （違えば `check-infra-csv.py` の形式の違反）で、それを中間表現のどの機能・ケースも指さず `provisional_unaffecting` にも挙げていなければ、
    Q&A 表の関門（`read_whole`）が先に止めている。止めずに、暫定の行を項目・決定・根拠の No・その No を指す機能（`ir`）で返し
    （名指しの行は `infra_lines`）、決まった基盤要件の行（`CLAUDE.md` に写す行）には入れない。**暫定の言語は Python で始まらなければ止める**（今のまま——
    暫定の値で生成器の有無を決めると、確かめた後に Red テストの有無が変わる）。"""
    report = infra.inspect_files(rendered)
    if report.missing:
        return 1, [f"基盤要件の表（{merged(infra.INFRA)}）が無い——言語（と {'・'.join(i for i in infra.REQUIRED_ITEMS if i != infra.LANGUAGE)}）が決まっていない。"
                   "Python を仮定して Red テスト・型を作らない。生成しない"
                   "（基盤要件の質問を /spec-loop:feasibility で推奨付きで起票し、/spec-loop:req-loop で回答を反映して表を作る。"
                   "references/tree.md の「基盤要件」の「ゲート」）"], [], (None, [], None)
    code = report.code()
    # 暫定の行だけなら `--provisional` で通す（#1998）——違反・未決定・読めないが混ざれば、旗があっても今のまま止める。
    # 終了コードの番号ではなく `Report` の中身で決める（`check-infra-csv.py` の番号を写さない——#950）
    only_tentative = bool(report.provisional) and not (report.unreadable or report.violations or report.missing or report.undecided)
    if code and not (provisional and only_tentative):
        lines = [re.sub(r"^  shared/", f"  {MERGED_DIR}/shared/", line) for line in report.lines()]
        return (2 if code == 2 else 1), lines + [
            "関門（基盤要件。references/tree.md の「基盤要件」の「ゲート」）を通らない。生成しない"], [], (None, [], None)
    tentative = report.tentative  # 旗が無ければ暫定の行は上で止まっていて、ここでは空
    language = report.decided.get(infra.LANGUAGE) or tentative.get(infra.LANGUAGE, ("",))[0]
    if infra.LANGUAGE in tentative and not infra.is_python(language):
        return 1, [f"{merged(infra.INFRA)}: 言語が {language!r} に暫定で決まっている——暫定の言語が Python で始まらなければ、"
                   "--provisional でも止める（確かめる前の言語で Red テストを作るかを決めない）。生成しない"
                   "（references/tree.md の「基盤要件」の「ゲート」）"], [], (None, [], None)
    settled = None
    if report.decided:
        values = "・".join(f"{item}={value}" for item, value in report.decided.items())
        settled = f"基盤要件（{merged(infra.INFRA)}）: {values}——開発のリポジトリの CLAUDE.md（開発の前提）に写す"
    held = [(item, value, no, citing_features(ir, no) if ir is not None else []) for item, (value, no) in tentative.items()]
    return 0, [], [], (settled, held, language)


def decided_language(rendered: dict[str, bytes]) -> str | None:
    """関門を当てない前の版の時点（`--upto`）で比べる言語（#2015）——表に決まった言語があればそれ、表が無い・言語が決まっていなければ None
    （呼ぶ側が前と同じく Python の生成器で比べる——前の版は凍結していれば直せず、#2015 より前の正本は表を持たない）。"""
    report = infra.inspect_files(rendered)
    return None if report.missing else report.decided.get(infra.LANGUAGE)


def naming_for(rendered: dict[str, bytes]) -> Generator:
    """中間表現の検査に当てる名前の決まりの生成器（#2016）——表に決まった言語の生成器。言語が決まっていない・生成器の無い言語なら Python の決まり
    （#2015 のまま——生成器の無い言語の正本は、名前の決まりを Python のもので見る）。"""
    language = decided_language(rendered)
    return (generator_for(language) if language is not None else None) or PYTHON


def no_generator_note(language: str) -> str:
    """生成器の無い言語で作らなかったものを知らせる行（#2015。どのモードでも標準エラーに出す）。"""
    return (f"Red テスト・型・性能テストを作らない——基盤要件の言語 {language!r} の生成器が scaffold に無い"
            f"（生成器があるのは {'・'.join(g.name for g in GENERATORS)}）。作るのは中間表現の検査・Issue の本文・{OUT_DIR}/openapi.json"
            "（と参考資料の写し）で、本文の `## Red テスト` にも作っていないと書く")


def infra_lines(loaded: "Loaded", bodies: dict[str, str]) -> list[str]:
    """決まった基盤要件の行と、`--provisional` で通した暫定の行の名指し（#950・#1998）。`bodies` はこの回に作った本文（機能の id → 本文）。

    確かめる前の値を、決まった前提として写させない——暫定の行は決まった行と分け、根拠の No とそれを指す機能を並べる。
    「その本文に仮回答の印」と言うのは、この回に作った本文がその No の仮回答の行を持つ機能だけで、本文を作っていない機能
    （前の版から変わっていない）はそう言い分ける。"""
    lines = [loaded.infra] if loaded.infra else []
    if loaded.infra_tentative:
        lines.append(f"基盤要件の暫定の行 {len(loaded.infra_tentative)} 件（{merged(infra.INFRA)}。--provisional で止めていない）——"
                     f"利用者がまだ確かめていない回答（{qa.PROVISIONAL}）で決めた。決まった前提として開発のリポジトリの CLAUDE.md に写さない:")
    for item, value, no, citing in loaded.infra_tentative:
        if not citing:
            lines.append(f"  {item}={value}（根拠 {no}。Issue に効かない暫定の行——中間表現の {UNAFFECTING} に挙げた）")
            continue
        cited = re.compile(rf"(?<![\w-]){re.escape(no)}(?![\w-])")
        marked = [fid for fid in citing if any(line.startswith(PROVISIONAL_LINE) and cited.search(line)
                                                for line in bodies.get(fid, "").splitlines())]
        rest = [fid for fid in citing if fid not in marked]
        said = [f"{'・'.join(marked)}——その本文に仮回答の印"] if marked else []
        if rest:
            said.append(f"{'・'.join(rest)}——この回は本文を作っていない（前の版から変わっていない。この回の本文に仮回答の印は無い）")
        lines.append(f"  {item}={value}（根拠 {no}。指す機能: {'。'.join(said)}）")
    return lines


def read_whole(rendered: dict[str, bytes], gate: bool, provisional: bool = False,
               design_gate: bool = True) -> tuple[int, list[str], dict | None, dict]:
    """重ね合わせた全体を一時ディレクトリに置き、(終了コード, 出力する行, 中間表現, Q&A の行) を返す。

    `gate` なら関門（条件 1）も当てる——前の版の全体には当てない。**前の版がその時点で関門を通ったとは限らない**が、
    通っていない（`反映済み` でない Q&A が残る）前の版は、ここに来る前に `classify` が Q&A の状態を直接見て止める
    （凍結していれば信じずに全部を追加にする。#361）。ここに来る前の版は Q&A が全部 `反映済み` で、残る条件 1 の
    未決定の印は、印の決まりが版をまたいで変わりうるので前の版には当てない。
    パスの変数の決まりも前の版には当てない（#319）——#289 より前の scaffold が通した版は、凍結していれば直せず、
    前の版の中間表現からは OpenAPI を作らない（ケースの比較・前の版の Red テスト・Issue の本文の前の版を指す行にしか使わない）。

    **`provisional`（`--provisional`。#875）なら、`暫定反映` の行が残っても止めず、中間表現から指してよい**——
    ただし `gate` のとき、**どの機能・ケースの `qa` からも指されない `暫定反映` の行が残れば止める**（1）——`provisional_unaffecting` に挙げた行は除く（#1984）。
    指していなければ、その仮回答がどの Issue に効くかを本文に書けない（止めていた理由そのもの。#325）。
    """
    with tempfile.TemporaryDirectory() as tmp:
        whole = Path(tmp)
        for rel, data in rendered.items():
            versions.put(whole / rel, data)

        def shown(lines: list[str]) -> list[str]:
            # 一時ディレクトリの名前ではなく、利用者が `merge-versions.py` で作れる場所で言う
            return [line.replace(str(whole), MERGED_DIR) for line in lines]

        if gate:
            # 画面の関門（#1097）はここでは当てない——`load` が成果物の表の関門と同じ条件で `screen-gate.py` を当てる
            # 呼ぶ側の分岐の行の揃い（#1340）と画面の表だけを指す反映先（#1707）は作業中の版でだけ見る——前の版の時点（`--upto`）は凍結していて直せない（成果物の表の関門と同じ）
            # `反映先` のパスの実在と図の書き出しの鮮度（#1794）はここでは当てない——重ねた全体は一時ディレクトリで、図の鮮度は正本の `docs` で見るもの。
            # 抜けた後の要求・共有の表の変更は、仕様レビューの記録の入力の指紋で止まる（#1707）
            code, lines = spec_exit.check(whole / QA_PATH, whole / SPEC_DIR, screen=False, callers=design_gate, screens_ref=design_gate,
                                          targets=False, diagrams=False)
            if code:
                return code, shown(lines) + ["関門（仕様レビューを抜ける条件 1）を通らない。生成しない"], None, {}
            # システム設計書の成果物の表（#957）。形式の違反（1）と、決まっていない欄（3）で止める——未決定の欄が残るうちは
            # 開発に渡さない。表が無いだけなら止めない（前からの正本は表を持たない）
            code, lines = design.check(whole, strict_nfr=False) if design_gate else (0, [])
            if code:
                # 表のパスは重ね合わせた全体の根から——利用者が `merge-versions.py` で作れる場所で言う
                lines = [re.sub(r"^  (requirements/|shared/)", rf"  {MERGED_DIR}/\1", line) for line in lines]
                return (2 if code == 2 else 1), [line for line in lines if not line.startswith("OK（")] + [
                    "関門（システム設計書の成果物の表。references/tree.md の「システム設計書の成果物」）を通らない。生成しない"], None, {}
            # 通っても、回答者の照合（関係者の表。終了コードに数えない報告。#1161）は利用者に見せる
            for line in design.respondent_block(lines):
                print(line, file=sys.stderr)
        raw = rendered[IR_PATH]
        try:
            ir = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError) as exc:
            raise Unjudged(f"{merged(IR_PATH)}: 中間表現を読めない（{exc.__class__.__name__}: {exc}）")
        answered = {}
        for path in (QA_PATH, INTERNAL_QA_PATH):
            if (whole / path).is_file():
                answered.update(read_answered(whole / path))
        if gate:
            # 暫定の回答は利用者が確かめていない。scaffold の経路はサインオフの照合を通らないので、
            # 中間表現が指すかどうかに依らず、残っていれば止める——指さない機能の仕様にも反映されている（抜ける条件 1 とは別の定義。#325）
            held = [no for no, row in answered.items() if qa.is_provisional(row)]
            if held and not provisional:
                return 1, shown([f"{no}: 状態が {qa.PROVISIONAL}（利用者の確認待ち）" for no in held]) + [
                    f"{merged(QA_PATH)} に {qa.PROVISIONAL} の行が {len(held)} 件残る。"
                    "利用者に確かめてもらうまで生成しない（/spec-loop:req-loop）"], None, {}
        problems = check_ir(ir, whole, answered, path_rules=gate, provisional=provisional, naming=naming_for(rendered))
        if gate and not problems:
            # Issue に効かないと決めた暫定の行（#1984）——作業中の版の関門で、表と中間表現に照らす
            problems = unaffecting_problems(ir, answered)
        if gate and design_gate and not problems:
            mismatched = listed_problems(ir, design.listed_features(whole), design.wont_features(whole))
            if mismatched:
                return 1, mismatched + [f"機能一覧と中間表現の機能がずれている（{len(mismatched)} 件。references/tree.md の"
                                        "「機能一覧と中間表現の照合」）。生成しない"], None, {}
        if gate and provisional and not problems:
            cited = cited_qa(ir)
            # `provisional_unaffecting` に挙げた行（#1984）は、効く Issue が無いと利用者と決めた行——指されなくても止めない
            uncited = [no for no in held if no not in cited and no not in unaffecting(ir)]
            if uncited:
                return 1, shown([f"{no}: 状態が {qa.PROVISIONAL}（利用者の確認待ち）なのに、中間表現のどの機能・ケースの qa からも"
                                 "指していない" for no in uncited]) + [
                    f"--provisional でも、指していない {qa.PROVISIONAL} の行が {len(uncited)} 件残る——その仮回答がどの Issue に"
                    "効くかを本文に書けない。効く機能・ケースの qa から指すか、利用者に確かめてもらう（/spec-loop:req-loop）。"
                    f"どの機能の振る舞いにも効かない行なら、利用者に確かめて中間表現の {UNAFFECTING} に理由と一緒に挙げる"
                    "（references/spec-ir.md の「Issue に効かない暫定の行」）。生成しない"], None, {}
    if problems:
        return 1, problems + [f"中間表現が決まりに反する（{len(problems)} 件）。生成しない"], None, {}
    return 0, [], ir, answered


def listed_problems(ir: dict, listed: list[str] | None, wont: set[str] = frozenset()) -> list[str]:
    """機能一覧（`requirements/features.csv`）と中間表現の機能の照合（#957。`references/tree.md` の「機能一覧と中間表現の照合」）。
    一覧が無ければ照らさない。入口（`called_by` を持たない機能）は一覧に要り、一覧の id は中間表現に要る。
    呼ばれる判定の関数（`called_by` を持つ機能）は一覧に無くてよい。検査を通った中間表現に呼ぶ。
    `wont` は一覧で必須度が `Won't`（作らない）の機能の id（#1163）——中間表現に求めず、中間表現に在れば止める。"""
    if listed is None:
        return []
    ids = [f["id"] for f in features_of(ir)]
    problems = [f"{f['id']}: 入口の機能が機能一覧（{merged(design.FEATURES)}）に無い——一覧に足すか、中間表現から外す"
                for f in features_of(ir) if "called_by" not in f and f["id"] not in listed]
    problems += [f"{fid}: 機能一覧（{merged(design.FEATURES)}）の機能が中間表現に無い——中間表現に書き起こすか、一覧から外す"
                 for fid in listed if fid not in ids and fid not in wont]
    problems += [f"{fid}: 機能一覧（{merged(design.FEATURES)}）で必須度が {design.PRIORITY_WONT}（作らない）の機能が中間表現に在る"
                 "——中間表現から外すか、必須度を利用者に確かめる（推測で直さない）"
                 for fid in ids if fid in wont]
    return problems


def feature_qa(feature: dict) -> set[str]:
    """機能 1 つの `qa`・ケースの `qa`・決定表の規則の `qa` が指す No（検査を通った後に呼ぶ）。"""
    return set(feature["qa"] + [n for c in feature["cases"] for n in c.get("qa", [])]
               + [n for t in feature.get(TABLES, []) for r in t["rules"] for n in r.get("qa", [])])


def cited_qa(ir: dict) -> set[str]:
    """中間表現の機能とケースの `qa` が指す No の全部（検査を通った後に呼ぶ）。"""
    return {no for f in features_of(ir) for no in feature_qa(f)} | partner_qa(ir)


def citing_features(ir: dict, no: str) -> list[str]:
    """`no` を指す機能の id（機能の id の順。#1998——基盤要件の暫定の行の根拠を指す機能を名指しする）。"""
    return [f["id"] for f in features_of(ir) if no in feature_qa(f)]


# ---------------------------------------------------------------- 生成する

def pascal(name: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in name.split("_") if part)


def literal(values: dict) -> str:
    return "{" + ", ".join(f"{k!r}: {values[k]!r}" for k in sorted(values)) + "}"


def schema_of(field: dict) -> dict:
    if field["type"] == "array":
        out = {"type": "array", "items": schema_of(field["items"])}
    elif field["type"] == "object":
        out = object_schema(field["properties"])
    else:
        out = {"type": field["type"]}
    if "enum" in field:
        out["enum"] = field["enum"]
    if nullable(field):
        # JSON Schema の enum は null を拒むので、`type` に足すだけでなく enum にも足す
        out["type"] = [field["type"], "null"]
        if "enum" in field:
            out["enum"] = field["enum"] + [None]
    return out


def object_schema(fields: dict) -> dict:
    return {"type": "object", "required": sorted(fields), "additionalProperties": False,
            "properties": {name: schema_of(fields[name]) for name in sorted(fields)}}


def features_of(ir: dict) -> list[dict]:
    return sorted(ir["features"], key=lambda f: f["id"])


def openapi(ir: dict) -> str:
    paths, schemas = {}, {}
    for feature in features_of(ir):
        op = feature["operation"]
        base = pascal(op["id"])
        schemas[f"{base}Input"] = object_schema(op["input"])
        schemas[f"{base}Output"] = object_schema(op["output"])
        entry = {"operationId": op["id"], "summary": f"{feature['id']}: {feature['title']}"}
        in_path = path_vars(op["path"])
        rest = {name: op["input"][name] for name in op["input"] if name not in in_path}
        parameters = [{"name": name, "in": "path", "required": True, "schema": schema_of(op["input"][name])}
                      for name in in_path]
        if op["method"] in NO_BODY:
            parameters += [{"name": name, "in": "query", "required": True, "schema": schema_of(rest[name])}
                           for name in sorted(rest)]
        if parameters or op["method"] in NO_BODY:
            entry["parameters"] = parameters
        if op["method"] not in NO_BODY and rest:
            # パスの変数はボディに重ねない——変数を持たない入口は前と同じく入力の型そのものを指す
            body = f"{base}Input" if not in_path else f"{base}Body"
            if in_path:
                schemas[body] = object_schema(rest)
            entry["requestBody"] = {"required": True, "content": {"application/json": {
                "schema": {"$ref": f"#/components/schemas/{body}"}}}}
        responses = {"200": {"description": "正常", "content": {"application/json": {
            "schema": {"$ref": f"#/components/schemas/{base}Output"}}}}}
        if op.get("errors"):
            schemas[f"{base}Error"] = {"type": "object", "required": ["error"], "additionalProperties": False,
                                       "properties": {"error": {"type": "string", "enum": op["errors"]}}}
            responses["400"] = {"description": "失敗", "content": {"application/json": {
                "schema": {"$ref": f"#/components/schemas/{base}Error"}}}}
        entry["responses"] = responses
        paths.setdefault(op["path"], {})[op["method"].lower()] = entry
    doc = {
        "openapi": "3.1.0",
        "info": {"title": ir["title"], "version": f"spec-ir-{IR_VERSION}",
                 "description": GENERATED},
        "paths": {path: paths[path] for path in sorted(paths)},
        "components": {"schemas": {name: schemas[name] for name in sorted(schemas)}},
    }
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def py_type(field: dict, name: str = "", nested: list[str] | None = None) -> str:
    """項目の Python の型。入れ子のオブジェクト（#1300）は、`name` の名前の TypedDict の定義を `nested` の行に足して、その名前を返す。"""
    if field["type"] == "array":
        base = f"list[{py_type(field['items'], name + '_Item', nested)}]"
    elif field["type"] == "object":
        nested += typed_dict(name, field["properties"])
        base = name
    elif "enum" in field:
        base = "Literal[" + ", ".join(repr(v) for v in field["enum"]) + "]"
    else:
        base = PY_TYPES[field["type"]]
    return base + " | None" if nullable(field) else base


def typed_dict(name: str, fields: dict) -> list[str]:
    nested: list[str] = []
    lines = [f"class {name}(TypedDict):"]
    lines += [f"    {field}: {py_type(fields[field], name + '_' + pascal(field), nested)}" for field in sorted(fields)] or ["    pass"]
    return nested + lines + ["", ""]


def types_py(ir: dict) -> str:
    lines = [f"# {GENERATED}", f"# {ir['title']} の入出力の型", "from __future__ import annotations", "",
             "from typing import Literal, TypedDict", "", ""]
    for feature in features_of(ir):
        op = feature["operation"]
        base = pascal(op["id"])
        lines.append(f"# {feature['id']}: {feature['title']}")
        lines += typed_dict(f"{base}Input", op["input"])
        lines += typed_dict(f"{base}Output", op["output"])
        if op.get("errors"):
            lines += typed_dict(f"{base}Error", {"error": {"type": "string", "enum": op["errors"]}})
    return "\n".join(lines).rstrip("\n") + "\n"


def case_order(case: dict) -> tuple[int, str]:
    # `int()` は桁が多すぎると ValueError で落ちる——桁数と文字列で数の順に並べる
    digits = case["id"].rsplit("C", 1)[1].lstrip("0")
    return len(digits), digits


def test_file(feature: dict) -> str:
    return f"test_{feature['id'].lower().replace('-', '_')}.py"


def test_method(case: dict) -> str:
    return f"test_{case['id'].lower().replace('-', '_')}"


def test_class(feature: dict) -> str:
    return "Test" + feature["id"].replace("-", "")


def spec_of(field: dict) -> dict:
    """項目の型の記述（`enum` を除く）。配列・入れ子のオブジェクト（#1300）を、Red テストが中まで比べるのに使う。キーは並べ替えて持つ。"""
    out = {"type": field["type"]}
    if field["type"] == "array":
        out["items"] = spec_of(field["items"])
        if field.get(UNORDERED) is True:
            out[UNORDERED] = True
    elif field["type"] == "object":
        out["properties"] = {name: spec_of(field["properties"][name]) for name in sorted(field["properties"])}
    if nullable(field):
        out[NULLABLE] = True
    return out


def output_types(op: dict) -> dict:
    """正常時の出力の項目と、失敗の形（`error`）の型。Red テストが値と一緒に型を見るのに使う。配列・入れ子のオブジェクトの項目は、型の名前でなく型の記述（`spec_of`）。"""
    types = {name: spec_of(field) if is_composite(field) else field["type"] for name, field in op["output"].items()}
    types[RESERVED_OUTPUT] = "string"
    return types


# 生成するテスト（Red テストと性能テスト）が実装を探す関数と、無いときの失敗（`MISSING` で始まる）——2 つのテストで同じ
IMPLEMENTATION = (
    "def implementation():",
    "    try:",
    "        module = importlib.import_module(IMPL_MODULE)",
    "    except ModuleNotFoundError as exc:",
    "        if exc.name is not None and (exc.name == IMPL_MODULE or IMPL_MODULE.startswith(exc.name + \".\")):",
    "            return None",
    "        raise",
    "    return getattr(module, OPERATION, None)",
)
MISSING_FAIL = "            self.fail(f\"未実装: {IMPL_MODULE}.{OPERATION} が無い\")"


def is_trace(case: dict) -> bool:
    return TRACE in case


def canonical(value):
    """入れ子の dict まで、キーを並べ替えた写し——Red テストのバイトが JSON に書いたキーの順で変わらないように（#923 の 2 パス目 P2-4）。"""
    if isinstance(value, dict):
        return {key: canonical(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [canonical(item) for item in value]
    return value


def is_staged(case: dict) -> bool:
    """前提（`setup`）か後の状態（`after`）を持つ入出力のケース（#1298）。"""
    return not is_trace(case) and (SETUP in case or AFTER in case)


def is_dynamic(case: dict) -> bool:
    """期待に `$any`・`$ref` を書くか、結果を `as` で束ねる入出力のケース（#1299。本体も `setup`・`after` の呼び出しも見る）。"""
    if is_trace(case):
        return False
    calls = [case] + [item for key in (SETUP, AFTER) for item in case.get(key, []) if SEED not in item]
    return any(AS in call or any(contains_dynamic(v) for v in call.get("expected", {}).values()) for call in calls)


def seeds_used(feature: dict) -> bool:
    """機能の入出力のケースが、入口の無い前提を作る口（`seed`）を呼ぶか。"""
    return any(SEED in item for case in feature["cases"] if is_staged(case) for key in (SETUP, AFTER) for item in case.get(key, []))


def table_cases(feature: dict) -> list[dict]:
    """決定表（`tables`。#1898）の組み合わせごとの入出力のケース。表の順・組み合わせの順（`decision-table.py` の分け方の順）。
    id は `<機能>-T<表の番号>-C<組み合わせの番号>`、`ref` は結んだ行。条件に使わない項目の値は `base` のケースから取る。
    検査（`check_tables`）を通った機能に当てる。**機能のオブジェクトは書き換えない**——機能の指紋（`fingerprint`）は中間表現のまま。"""
    found = []
    cases = {c["id"]: c for c in feature["cases"]}
    for tindex, table in enumerate(feature.get(TABLES, []), 1):
        fields = feature["operation"]["input"]
        pairs, _ = dtable.judge(fields, table["rules"])
        base = cases[table["base"]]["input"]
        for cindex, (combo, rindex) in enumerate(pairs, 1):
            rule = table["rules"][rindex]
            case = {"id": f"{feature['id']}-T{tindex}-C{cindex}", "title": f"決定表 {rule['ref']}: {dtable.label(combo)}",
                    "input": {**base, **combo}, "ref": rule["ref"]}
            case.update({"expected": rule["expected"]} if "expected" in rule else {"error": rule["error"]})
            if rule.get("qa"):
                case["qa"] = rule["qa"]
            found.append(case)
    return found


def all_cases(feature: dict) -> list[dict]:
    """Red テストにするケースの全部——書いたケースを番号の順に、その後ろに決定表のケース（`table_cases`）。`tables` の無い機能は書いたケースだけ。"""
    return sorted(feature["cases"], key=case_order) + (table_cases(feature) if TABLES in feature else [])


def plain_cases(feature: dict) -> list[dict]:
    """入出力のケース（トレースのケースでないもの）。番号の順。"""
    return [case for case in sorted(feature["cases"], key=case_order) if not is_trace(case)]


def trace_operations(case: dict) -> list[str]:
    """トレースのケースが呼ぶ入口の名前（重複なし・名前の順）。"""
    trace = case[TRACE]
    calls = list(trace["calls"].values()) + trace.get("setup", []) + trace.get("after", [])
    return sorted({call["operation"] for call in calls})


def stage_operations(case: dict) -> list[str]:
    """前提・後の状態を持つ入出力のケースが呼ぶ入口の名前（`seed` は入口でない）。重複なし・名前の順。"""
    return sorted({item["operation"] for key in (SETUP, AFTER) for item in case.get(key, []) if SEED not in item})


def case_operations(case: dict) -> list[str]:
    """ケースの Red テストが、本体の入口のほかに呼ぶ入口の名前。入出力のケースで前提も後の状態も無ければ空。"""
    return trace_operations(case) if is_trace(case) else stage_operations(case)


def traced_operations(feature: dict) -> list[str]:
    return sorted({name for case in feature["cases"] for name in case_operations(case)})


def concurrent_operations(feature: dict) -> list[str]:
    """トレースのケースが同時に走らせる（`calls` の）入口の名前——口（`checkpoint`）を受け取る関数。`setup`・`after` だけの入口は含まない。"""
    return sorted({call["operation"] for case in feature["cases"] if is_trace(case) for call in case[TRACE]["calls"].values()})


def trace_types(feature: dict, ops: dict[str, dict]) -> dict[str, dict]:
    """{入口の名前: 出力の型}——トレースのケースが呼ぶ入口の全部。Red テストが値と一緒に型を見るのに使う。"""
    # 配列・入れ子のオブジェクトの出力を持つ入口の型は、項目名の順に並べる（#1300。JSON に書いた項目の順で、Red テストのバイトが変わらないように）
    return {name: canonical(output_types(ops[name])) if any(is_composite(field) for field in ops[name]["output"].values()) else output_types(ops[name])
            for name in traced_operations(feature)}


def trace_nullable(feature: dict, ops: dict[str, dict]) -> dict[str, tuple]:
    """{入口の名前: null を許す出力の項目}——トレースのケースが呼ぶ入口の全部。"""
    return {name: tuple(sorted(n for n, field in ops[name]["output"].items() if nullable(field)))
            for name in traced_operations(feature)}


# 名前を指して実装の関数を引く（トレースのケースか、前提・後の状態を持つ入出力のケース（#1298）を持つ機能の Red テストにだけ足す）
IMPLEMENTATION_OF = (
    "def implementation_of(name):",
    "    try:",
    "        module = importlib.import_module(IMPL_MODULE)",
    "    except ModuleNotFoundError as exc:",
    "        if exc.name is not None and (exc.name == IMPL_MODULE or IMPL_MODULE.startswith(exc.name + \".\")):",
    "            return None",
    "        raise",
    "    return getattr(module, name, None)",
)
# トレースのケースを持つ機能の Red テストにだけ足す部分（#923。`references/spec-ir.md` の「トレースのケース」）。
# 呼び出しをスレッドで走らせ、口（`checkpoint`）で止めて、トレースの順に 1 段ずつ進める。1 段の時間のうちに段に来ない（排他で待っている）
# 呼び出しに当たったら、その順にはならないと読んで順の強制をやめ、全部を走らせる——正しい実装はどの順でも正しい。
# 段に来ずに終わった・違う段に来た呼び出しは `strayed` に記録して、全部が終わった後に失敗にする（口の約束を守っていない）
TRACE_RUNTIME = (
    "class Schedule:",
    "    # トレースの順に、呼び出しを口（checkpoint）で止めて 1 段ずつ進める",
    "    def __init__(self, steps):",
    "        self.steps = [tuple(step) for step in steps]",
    "        self.names = {name for _, name in self.steps}",
    "        self.cond = threading.Condition()",
    "        self.at = {}",
    "        self.go = set()",
    "        self.free = False",
    "        self.called = set()",
    "        self.done = set()",
    "        self.followed = 0",
    "        self.strayed = None",
    "",
    "    def checkpoint(self, who):",
    "        def checkpoint(name):",
    "            with self.cond:",
    "                self.called.add(who)",
    "                if self.free or name not in self.names:",
    "                    return",
    "                self.at[who] = name",
    "                self.cond.notify_all()",
    "                while not self.free and who not in self.go:",
    "                    self.cond.wait()",
    "                self.go.discard(who)",
    "                self.at.pop(who, None)",
    "        return checkpoint",
    "",
    "    def finished(self, who):",
    "        with self.cond:",
    "            self.done.add(who)",
    "            self.cond.notify_all()",
    "",
    "    def wait_for(self, ready):",
    "        end = time.monotonic() + TRACE_STEP_WAIT",
    "        while not ready():",
    "            left = end - time.monotonic()",
    "            if left <= 0:",
    "                return False",
    "            self.cond.wait(left)",
    "        return True",
    "",
    "    def drive(self):",
    "        with self.cond:",
    "            for who, name in self.steps:",
    "                came = self.wait_for(lambda: who in self.at or who in self.done)",
    "                if came and self.at.get(who) != name:",
    "                    # 段に来ずに終わった・別の段に来た——段の前で checkpoint を呼んでいない（排他を待つのは came が偽）",
    "                    self.strayed = (who, name, self.at.get(who))",
    "                if not came or self.at.get(who) != name:",
    "                    break",
    "                self.go.add(who)",
    "                self.cond.notify_all()",
    "                self.wait_for(lambda: who not in self.go and (who in self.at or who in self.done))",
    "                self.followed += 1",
    "            self.free = True",
    "            self.cond.notify_all()",
)


# 配列・入れ子のオブジェクトの出力を持つ機能の Red テストにだけ足す部分（#1300。`references/spec-ir.md` の「配列と入れ子のオブジェクト」）。
# 値を型の記述（`OUTPUT_TYPES` の値）に沿って中まで比べる。順を問わない配列（unordered）は並びを無視し、`$any`・`$ref` は中の値にも書ける
COMPOSITE_RUNTIME = (
    "def shape_fits(spec, value):",
    f"    # 型の記述（type・items・properties・{NULLABLE}）に、値が中まで合うか",
    "    if value is None:",
    f"        return bool(spec.get({NULLABLE!r}))",
    "    kind = spec[\"type\"]",
    "    if kind == \"array\":",
    "        return isinstance(value, list) and all(shape_fits(spec[\"items\"], item) for item in value)",
    "    if kind == \"object\":",
    "        return (isinstance(value, dict) and value.keys() == spec[\"properties\"].keys()",
    "                and all(shape_fits(spec[\"properties\"][key], item) for key, item in value.items()))",
    "    return type_fits(kind, value)",
    "",
    "",
    "def matches(spec, want, got, env):",
    f"    # 期待 want と実際の値 got が合うか。`{ANY}` は型の記述に合うことだけ、`{REF}` は束ねた結果の項目と同じ値、順を問わない配列（{UNORDERED}）は並びを無視する",
    "    if isinstance(want, dict) and ANY in want:",
    "        return shape_fits(spec, got)",
    "    if isinstance(want, dict) and REF in want:",
    "        bound, item = want[REF].split(\".\")",
    "        return matches(spec, env[bound][item], got, env)",
    "    if want is None or got is None:",
    f"        return want is None and got is None and bool(spec.get({NULLABLE!r}))",
    "    kind = spec[\"type\"]",
    "    if kind == \"array\":",
    "        if not (isinstance(want, list) and isinstance(got, list)) or len(want) != len(got):",
    "            return False",
    f"        if spec.get({UNORDERED!r}):",
    "            rest = list(got)",
    "            for item in want:",
    "                found = next((i for i, other in enumerate(rest) if matches(spec[\"items\"], item, other, env)), None)",
    "                if found is None:",
    "                    return False",
    "                del rest[found]",
    "            return True",
    "        return all(matches(spec[\"items\"], w, g, env) for w, g in zip(want, got))",
    "    if kind == \"object\":",
    "        props = spec[\"properties\"]",
    "        if not (isinstance(want, dict) and isinstance(got, dict)) or not want.keys() == got.keys() == props.keys():",
    "            return False",
    "        return all(matches(props[key], want[key], got[key], env) for key in want)",
    "    return got == want and type_fits(kind, got)",
)


def stage_helpers(composite: bool = False) -> list[str]:
    """トレースのケースか、前提・後の状態を持つ入出力のケースがある機能の Red テストのクラスに足すメソッド（入口の関数を引く・呼んで比べる）。

    `composite`（配列・入れ子のオブジェクトの出力を持つ機能。#1300）なら、`fits` は項目ごとに型の記述に沿って中まで比べる（`reason` を使う）。
    """
    return [
        "",
        "    def function_of(self, name):",
        "        function = implementation_of(name)",
        "        if function is None:",
        f"            self.fail(f\"{MISSING}{{IMPL_MODULE}}.{{name}} が無い\")",
        "        return function",
        "",
        "    def fits(self, operation, actual, expected):",
        *([
            "        # 項目ごとに型の記述に沿って中まで比べる（順を問わない配列は並びを無視する）",
            "        return self.reason(TRACE_TYPES[operation], TRACE_NULLABLE[operation], actual, expected, {}) is None",
        ] if composite else [
            "        # 等しく、項目の型が入口の出力の型に合う（null を許す項目の null は型を見ない）",
            "        if not isinstance(actual, dict) or actual != expected:",
            "            return False",
            "        types, allow = TRACE_TYPES[operation], TRACE_NULLABLE[operation]",
            "        return all((value is None and name in allow) or type_fits(types.get(name), value) for name, value in actual.items())",
        ]),
        "",
        "    def step(self, call):",
        "        actual = self.function_of(call[\"operation\"])(**call[\"input\"])",
        "        expected = call[\"expected\"] if \"expected\" in call else {\"error\": call[\"error\"]}",
        "        self.assertTrue(self.fits(call[\"operation\"], actual, expected),",
        "                        f\"{call['operation']}({call['input']!r}) が {actual!r} を返した（期待 {expected!r}）\")",
    ]


def staged_methods() -> list[str]:
    """前提・後の状態を持つ入出力のケースがある機能の Red テストのクラスに足すメソッド（#1298）。口の名前は定数から入れる。"""
    return [
        "",
        "    def stage(self, call):",
        f"        # 口 `{SEED}` の呼び出しか、入口の呼び出し",
        f"        if \"{SEED}\" in call:",
        f"            self.function_of(SEED)(call[\"{SEED}\"], **call[\"values\"])",
        "        else:",
        "            self.step(call)",
        "",
        "    def staged(self, given, expected, setup, after):",
        "        # 状態を空に戻し、前提を順に作り、本体を呼んで比べ、後の状態を順に確かめる",
        "        self.function_of(RESET)()",
        "        self.addCleanup(self.function_of(RESET))",
        "        for call in setup:",
        "            self.stage(call)",
        "        self.check(given, expected)",
        "        for call in after:",
        "            self.stage(call)",
    ]


def reason_methods(composite: bool = False) -> list[str]:
    """期待に `$any`・`$ref` を書く入出力のケース（#1299）か、配列・入れ子のオブジェクトの出力（#1300）がある機能の Red テストのクラスに足す、比べるメソッド。名前は定数から入れる。

    `composite` なら、項目ごとに型の記述（`OUTPUT_TYPES` の値）に沿って中まで比べる（`matches`）。
    """
    return [
        "",
        *([
            "    def reason(self, types, allow, actual, expected, env):",
            "        # 合わない理由（合えば None）。項目ごとに型の記述に沿って中まで比べる（`$any` は型だけ、`$ref` は束ねた結果の項目と同じ値、順を問わない配列は並びを無視する）",
            "        if not isinstance(actual, dict) or actual.keys() != expected.keys():",
            "            return f\"{actual!r} を返した（期待の項目は {sorted(expected)!r}）\"",
            "        for name in sorted(expected):",
            "            spec = types.get(name)",
            "            if isinstance(spec, str):",
            "                spec = {\"type\": spec, \"nullable\": name in allow}",
            "            if not matches(spec, expected[name], actual[name], env):",
            "                return f\"{name} が {actual[name]!r}（期待 {expected[name]!r}）\"",
            "        return None",
        ] if composite else [
        "    def reason(self, types, allow, actual, expected, env):",
        "        # 合わない理由（合えば None）。`$any` は型だけ、`$ref` は束ねた結果の項目と同じ値か、それ以外は等しさと型を見る",
        "        if not isinstance(actual, dict) or actual.keys() != expected.keys():",
        "            return f\"{actual!r} を返した（期待の項目は {sorted(expected)!r}）\"",
        "        for name in sorted(expected):",
        "            got, want = actual[name], expected[name]",
        "            nullish = got is None and name in allow",
        "            if isinstance(want, dict) and ANY in want:",
        "                good, shown = nullish or type_fits(want[ANY], got), f\"型 {want[ANY]}\"",
        "            elif isinstance(want, dict):",
        "                bound, item = want[REF].split(\".\")",
        "                good = got == env[bound][item] and (nullish or type_fits(types.get(name), got))",
        "                shown = f\"{want[REF]} と同じ値（{env[bound][item]!r}）\"",
        "            else:",
        "                good, shown = got == want and (nullish or type_fits(types.get(name), got)), repr(want)",
        "            if not good:",
        "                return f\"{name} が {got!r}（期待 {shown}）\"",
        "        return None",
        ]),
        "",
        "    def agree(self, label, types, allow, actual, expected, env):",
        "        problem = self.reason(types, allow, actual, expected, env)",
        "        if problem is not None:",
        "            self.fail(f\"{label}: {problem}\")",
    ]


def dynamic_methods(composite: bool = False) -> list[str]:
    """期待に `$any`・`$ref` を書く（結果を `as` で束ねる）入出力のケースがある機能の Red テストのクラスに足すメソッド（#1299。比べるメソッドは `reason_methods`）。名前は定数から入れる。"""
    return [
        "",
        "    def dynamic_stage(self, call, env):",
        "        if SEED in call:",
        "            self.function_of(SEED)(call[SEED], **call[\"values\"])",
        "            return",
        "        actual = self.function_of(call[\"operation\"])(**call[\"input\"])",
        "        expected = call[\"expected\"] if \"expected\" in call else {\"error\": call[\"error\"]}",
        "        self.agree(f\"{call['operation']}({call['input']!r})\", TRACE_TYPES[call[\"operation\"]],",
        "                   TRACE_NULLABLE[call[\"operation\"]], actual, expected, env)",
        "        if AS in call:",
        f"            env[call[AS]] = {'copy.deepcopy' if composite else 'dict'}(actual)",
        "",
        "    def dynamic(self, given, expected, setup, after, bind):",
        "        # 前提・後の状態があれば状態を空に戻し、`setup` → 本体 → `after` の順に比べる。`as` で束ねた結果は写して env に持ち（実装が返した値を後の呼び出しが書き換えても、`$ref` は返った時点の値と比べる）、`$ref` が指す",
        "        env = {}",
        "        if setup or after:",
        "            self.function_of(RESET)()",
        "            self.addCleanup(self.function_of(RESET))",
        "        for call in setup:",
        "            self.dynamic_stage(call, env)",
        "        actual = self.call(given)",
        "        self.agree(f\"{OPERATION}({given!r})\", OUTPUT_TYPES, NULLABLE, actual, expected, env)",
        "        if bind:",
        f"            env[bind] = {'copy.deepcopy' if composite else 'dict'}(actual)",
        "        for call in after:",
        "            self.dynamic_stage(call, env)",
    ]


def trace_methods() -> list[str]:
    """トレースのケースを持つ機能の Red テストのクラスに足すメソッド（口の名前は定数から入れる）。"""
    return [
        "",
        "    def trace(self, trace):",
        "        reset = self.function_of(RESET)",
        "        functions = {who: self.function_of(call[\"operation\"]) for who, call in trace[\"calls\"].items()}",
        "        reset()",
        "        for call in trace.get(\"setup\", []):",
        "            self.step(call)",
        "        schedule = Schedule(trace[\"steps\"])",
        "        results, raised = {}, {}",
        "",
        "        def run(who):",
        "            try:",
        f"                results[who] = functions[who](**trace[\"calls\"][who][\"input\"], {CHECKPOINT}=schedule.checkpoint(who))",
        "            except BaseException as exc:",
        "                raised[who] = exc",
        "            finally:",
        "                schedule.finished(who)",
        "",
        "        threads = {who: threading.Thread(target=run, args=(who,), daemon=True) for who in trace[\"calls\"]}",
        "        for thread in threads.values():",
        "            thread.start()",
        "        schedule.drive()",
        "        end = time.monotonic() + TRACE_LIMIT",
        "        for thread in threads.values():",
        "            thread.join(max(0.0, end - time.monotonic()))",
        "        followed = f\"トレースの {schedule.followed}/{len(schedule.steps)} 段まで順に進めた\"",
        "        stuck = [who for who, thread in threads.items() if thread.is_alive()]",
        "        if stuck:",
        "            self.fail(f\"{TRACE_LIMIT} 秒で終わらない呼び出しがある: {', '.join(stuck)}（{followed}）\")",
        "        for who in trace[\"calls\"]:",
        "            if who in raised:",
        "                self.fail(f\"{who}: 例外 {raised[who]!r}（{followed}）\")",
        "        silent = [who for who in trace[\"calls\"] if who not in schedule.called]",
        "        if silent:",
        f"            self.fail(f\"{CHECKPOINT} を呼ばない呼び出しがある: {{', '.join(silent)}}——トレースの順に止められない"
        f"（段の前で {CHECKPOINT}(<段の名前>) を呼ぶ。{{followed}}）\")",
        "        if schedule.strayed:",
        "            who, name, other = schedule.strayed",
        "            came = \"終わった\" if other is None else f\"段 {other} に来た\"",
        f"            self.fail(f\"{{who}}: 段 {{name}} の前で {CHECKPOINT} を呼ばずに{{came}}——トレースの段は全部、トレースの順に、"
        f"その段の前で {CHECKPOINT}(<段の名前>) を呼ぶ（結果で書かない分岐でも呼ぶ。{{followed}}）\")",
        "        if \"outcomes\" in trace:",
        "            left = list(trace[\"outcomes\"])",
        "            for who, call in trace[\"calls\"].items():",
        "                found = next((i for i, expected in enumerate(left) if self.fits(call[\"operation\"], results[who], expected)), None)",
        "                if found is None:",
        "                    self.fail(f\"結果が期待と違う: {who} が {results[who]!r} を返した（期待の残り {left!r}。{followed}）\")",
        "                del left[found]",
        "        for call in trace.get(\"after\", []):",
        "            self.step(call)",
    ]


def red_test(feature: dict, impl_module: str, ops: dict[str, dict] | None = None) -> str:
    """`ops` は重ね合わせた全体の入口（`operations`）。トレースのケースを持つ機能だけが使う。"""
    op = feature["operation"]
    # null を許す出力の項目。無い機能の Red テストは、`nullable` を足す前と 1 バイトも変えない（既存の `scaffold/` を古くしない）
    allow_null = sorted(name for name, field in op["output"].items() if nullable(field))
    # トレースのケース（#923）。無い機能の Red テストは、トレースを足す前と 1 バイトも変えない
    traced = any(is_trace(case) for case in feature["cases"])
    # 前提・後の状態を持つ入出力のケース（#1298）。無い機能の Red テストは、足す前と 1 バイトも変えない
    staged = any(is_staged(case) for case in feature["cases"])
    # 期待に `$any`・`$ref` を書くケース（#1299）。無い機能の Red テストは、足す前と 1 バイトも変えない
    dynamic = any(is_dynamic(case) for case in feature["cases"])
    # 配列・入れ子のオブジェクトの出力を持つ機能（#1300。呼ぶ入口の出力を含む）。無い機能の Red テストは、足す前と 1 バイトも変えない
    called = [op] + [ops[name] for name in traced_operations(feature)] if (traced or staged) and ops else [op]
    composite = any(is_composite(field) for one in called for field in one["output"].values())
    lines = [
        f"# {GENERATED}",
        f"# {feature['id']}: {feature['title']} の Red テスト",
        f"# 実装は `{impl_module}` モジュールの `{op['id']}(**input) -> dict`。失敗は {{\"error\": \"<名前>\"}} を返す。",
        "# 実装が無ければ、エラーではなく失敗になる。",
        *([f"# トレースのケースは、呼び出しに `{CHECKPOINT}` を渡して段の前で止め、`{RESET}()` で状態を空にしてから当てる"
           "（references/spec-ir.md の「トレースのケース」）。"] if traced else []),
        *([f"# 前提・後の状態を持つケースは、`{RESET}()` で状態を空にし、`{SETUP}` を順に呼んで本体を呼び、`{AFTER}` を順に呼んで比べる"
           "（references/spec-ir.md の「前提と後の状態」）。"] if staged else []),
        *([f"# 期待に `{ANY}`・`{REF}` を書いたケースは、等しさの代わりに型・同一性で比べる（references/spec-ir.md の「実行ごとに変わる出力」）。"]
          if dynamic else []),
        *(["# 配列・入れ子のオブジェクトの項目は、型の記述（OUTPUT_TYPES）に沿って中まで比べる。順を問わない配列は並びを無視する"
           "（references/spec-ir.md の「配列と入れ子のオブジェクト」）。"] if composite else []),
        "from __future__ import annotations",
        "",
        *(["import copy"] if composite and dynamic else []),
        "import importlib",
        *(["import threading", "import time"] if traced else []),
        "import unittest",
        "",
        f"IMPL_MODULE = {impl_module!r}",
        f"OPERATION = {op['id']!r}",
        f"OUTPUT_TYPES = {literal(output_types(op))}",
        *([f"NULLABLE = {tuple(allow_null)!r}"] if allow_null or dynamic or composite else []),
        *([f"TRACE_TYPES = {literal(trace_types(feature, ops))}",
           f"TRACE_NULLABLE = {literal(trace_nullable(feature, ops))}", f"RESET = {RESET!r}"] if traced or staged else []),
        *([f"SEED = {SEED!r}"] if staged else []),
        *([f"ANY = {ANY!r}", f"REF = {REF!r}"] if dynamic or composite else []),
        *([f"AS = {AS!r}"] if dynamic else []),
        *([f"TRACE_STEP_WAIT = {TRACE_STEP_WAIT}", f"TRACE_LIMIT = {TRACE_LIMIT}"] if traced else []),
        "",
        "",
        "def type_fits(kind, value):",
        "    # `assertEqual` は `True == 1 == 1.0` を等しいと見るので、型は別に見る",
        "    if isinstance(value, bool):",
        "        return kind == \"boolean\"",
        "    if kind == \"integer\":",
        "        return isinstance(value, int)",
        "    if kind == \"number\":",
        "        return isinstance(value, (int, float))",
        "    if kind == \"string\":",
        "        return isinstance(value, str)",
        "    return False",
        "",
        "",
        *([*COMPOSITE_RUNTIME, "", ""] if composite else []),
        *IMPLEMENTATION,
        "",
        "",
        *([*IMPLEMENTATION_OF, "", ""] if traced or staged else []),
        *([*TRACE_RUNTIME, "", ""] if traced else []),
        f"class {test_class(feature)}(unittest.TestCase):",
        "    def call(self, given):",
        "        function = implementation()",
        "        if function is None:",
        MISSING_FAIL,
        "        return function(**given)",
        "",
        "    def check(self, given, expected):",
        "        actual = self.call(given)",
        *([f"        self.agree(f\"{{OPERATION}}({{given!r}})\", OUTPUT_TYPES, NULLABLE, actual, expected, {{}})"] if composite else [
        "        self.assertEqual(actual, expected)",
        "        for name, value in actual.items():",
        *(["            if value is None and name in NULLABLE:", "                continue"] if allow_null else []),
        "            self.assertTrue(type_fits(OUTPUT_TYPES[name], value),",
        "                            f\"{name}: 型が {OUTPUT_TYPES[name]} でない（{value!r}）\")",
        ]),
        *(stage_helpers(composite) if traced or staged else []),
        *(staged_methods() if staged else []),
        *(reason_methods(composite) if dynamic or composite else []),
        *(dynamic_methods(composite) if dynamic else []),
        *(trace_methods() if traced else []),
    ]
    for case in all_cases(feature):
        refs = "・".join(case.get("qa", []))
        if is_trace(case):
            run = f"        self.trace({literal(canonical(case[TRACE]))})"
        else:
            expected = case["expected"] if "expected" in case else {"error": case["error"]}
            if is_dynamic(case):
                run = (f"        self.dynamic({literal(canonical(case['input']))}, {literal(canonical(expected))}, "
                       f"{canonical(case.get(SETUP, []))!r}, {canonical(case.get(AFTER, []))!r}, {case.get(AS)!r})")
            elif is_staged(case):
                run = (f"        self.staged({literal(canonical(case['input']))}, {literal(canonical(expected))}, "
                       f"{canonical(case.get(SETUP, []))!r}, {canonical(case.get(AFTER, []))!r})")
            else:
                run = f"        self.check({literal(canonical(case['input']))}, {literal(canonical(expected))})"
        lines += [
            "",
            f"    # {case['id']}: {case['title']}" + (f"（{refs}）" if refs else ""),
            f"    def {test_method(case)}(self):",
            run,
        ]
    lines += ["", "", "if __name__ == \"__main__\":", "    unittest.main()"]
    return "\n".join(lines) + "\n"


def perf_file(feature: dict) -> str:
    return f"perf_{feature['id'].lower().replace('-', '_')}.py"


def performance(loaded: "Loaded", feature: dict) -> list[dict[str, str]]:
    """機能の `nfr` が指す性能の行（指した順）。検査（`check_nfr`）を通った後なので、行は 1 つずつ在る。"""
    if not feature.get(NFR):
        return []
    _, found = nfr_rows(loaded.nfr.decode("utf-8-sig"))
    return [found[no][0][0] for no in feature[NFR]]


def perf_test(feature: dict, rows: list[dict[str, str]], impl_module: str) -> str:
    """性能テスト（`references/nfr.md` の「Issue と性能テストに写す」）。**負荷は再現しない**——1 回ずつ呼んで時間を測る。"""
    op = feature["operation"]
    # トレースのケース（#923）は入力を 1 つに持たない——入出力のケースの入力だけを使う
    inputs = [case["input"] for case in plain_cases(feature)]
    lines = [
        f"# {GENERATED}",
        f"# {feature['id']}: {feature['title']} の性能テスト（{merged(NFR_PATH)} の " + "・".join(feature[NFR]) + "）",
        f"# 実装 `{impl_module}` の `{op['id']}(**input)` を、ケースの入力で 1 回ずつ {PERF_CALLS} 回呼び、1 回の時間（{NFR_UNIT}）から指標を出して上限と比べる。",
        "# 条件の負荷（同時の呼び出し）は再現しない——緑でも、負荷の下で上限を守る証明にはならない。受入基準（Red テスト）ではない。",
        "from __future__ import annotations",
        "",
        "import importlib",
        "import math",
        "import time",
        "import unittest",
        "",
        f"IMPL_MODULE = {impl_module!r}",
        f"OPERATION = {op['id']!r}",
        "INPUTS = [" + ", ".join(literal(canonical(given)) for given in inputs) + "]",
        f"CALLS = {PERF_CALLS}",
        "",
        "",
        *IMPLEMENTATION,
        "",
        "",
        "def indicator(metric, took):",
        "    # 1 回の時間の並びから指標を出す。p50・p95・p99 は小さいほうから数えた順位（nearest-rank）",
        "    ordered = sorted(took)",
        "    if metric == \"最大\":",
        "        return ordered[-1]",
        "    rank = math.ceil(int(metric[1:]) * len(ordered) / 100)",
        "    return ordered[rank - 1]",
        "",
        "",
        f"class {'Perf' + feature['id'].replace('-', '')}(unittest.TestCase):",
        "    def took(self):",
        "        function = implementation()",
        "        if function is None:",
        MISSING_FAIL,
        "        took = []",
        "        for index in range(CALLS):",
        "            given = INPUTS[index % len(INPUTS)]",
        "            start = time.perf_counter()",
        "            function(**given)",
        "            took.append((time.perf_counter() - start) * 1000)",
        "        return took",
    ]
    for row in rows:
        no, metric, limit = row["No"], row["指標"], row["上限"]
        lines += [
            "",
            f"    # {no}: {row['対象']}（{row['条件']}。根拠: {row['根拠']}）",
            f"    def test_{no.lower().replace('-', '_')}(self):",
            f"        value = indicator({metric!r}, self.took())",
            f"        self.assertLessEqual(value, {limit}, f\"{metric} が {{value:.3f}} {NFR_UNIT} で、上限 {limit} {NFR_UNIT} を超えた（{no}）\")",
        ]
    lines += ["", "", "if __name__ == \"__main__\":", "    unittest.main()"]
    return "\n".join(lines) + "\n"


def sha256(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def fingerprint(feature: dict) -> str:
    """機能の指紋（`references/handoff-issue.md` の「機能の指紋で固定する」）。

    中間表現の中の機能のオブジェクトだけの sha256——**関係の無い機能を直しても変わらない**（全体の sha256 は変わる。#290）。
    **dev-loop の `scripts/spec-fingerprint.py` が同じ式の写しを持つ**（プラグインの外を相対パスで指せないため）——
    一致は `scripts/test-scaffold.py` が両方を走らせて見る。
    """
    return sha256(json.dumps(feature, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def cell(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("|", "\\|").replace("\n", "<br>")


def qa_rows(refs: set[str], answered: dict, where: str) -> list[str]:
    if not refs:
        return ["この機能が根拠にした Q&A は無い。"]
    lines = ["| No | 質問 | 回答 | 反映先 |", "| --- | --- | --- | --- |"]
    for no in sorted(refs, key=qa.number_order):
        row = answered[no]
        lines.append(f"| {no} | {cell(row['質問'])} | {cell(row['回答'])} | {cell(row['反映先'])} |")
    return lines + ["", f"（{where}から写した。）"]


# ---------------------------------------------------------------- 前の版と比べる

class Change:
    """Issue の本文 1 件になる機能の変化。"""

    def __init__(self, kind: str, feature: dict, before: dict | None = None) -> None:
        self.kind = kind  # ADD / MODIFY / REMOVE
        self.feature = feature  # この版の機能（削除なら前の版の機能）
        self.before = before  # 前の版の機能（変更・削除）
        self.reason = ""  # 削除の理由（removed.csv）


class Before:
    """前の版（v<n-1>）の全体から読んだもの。v1 なら空。"""

    def __init__(self, answered: dict | None = None, impl_module: str = DEFAULT_IMPL_MODULE, ir: dict | None = None,
                 generator: "Generator | None" = None) -> None:
        self.answered = answered or {}
        self.impl_module = impl_module
        # 前の版の時点の言語の生成器（#2016。生成器の無い言語なら None）——撤去の本文が前の版の生成物の名前を言う
        self.generator = generator
        self.ir = ir or {"features": []}
        self.trusted = True  # 凍結した前の版が崩れていて信じなかったなら False（全部を追加にした。#357）


# 前の版の時点が崩れていたときの手当ての原本（見出しは `scripts/test-scaffold.py` が `versions.md` と突き合わせる）
BROKEN_REMEDY = "references/versions.md の「前の版の時点が崩れていたら」"


def unsettled_qa(rendered: dict[str, bytes], provisional: bool = False) -> list[tuple[str, str]]:
    """重ねた全体の Q&A（共有・内部）のうち、状態が `反映済み` でない行の (No, 状態)。
    `provisional`（`--provisional`。#875）なら、**その版の中間表現が指す** `暫定反映` の行は数えない——前の版は同じ旗で作れる状態にある（実際に作ったかは見ない——旗の無い周でも、前の版を作ったかは見ていない）。
    **指されない `暫定反映` の行は数える**——旗があってもその版は作れていない（`read_whole` が止める。1 パス目の指摘）。
    **その版の中間表現の `provisional_unaffecting` が挙げた `暫定反映` の行も、指す行と同じく数えない**（#1984）——旗があればその版は作れる。"""
    cited = (cited_loosely(rendered.get(IR_PATH)) | unaffecting_loosely(rendered.get(IR_PATH))) if provisional else set()
    found = []
    for path in (QA_PATH, INTERNAL_QA_PATH):
        if path in rendered:
            rows = parse_answered(rendered[path].decode("utf-8-sig"))
            found += [(no, row["状態"].strip()) for no, row in rows.items()
                      if row["状態"].strip() != qa.DONE and not (provisional and qa.is_provisional(row) and no in cited)]
    return found


def unaffecting_loosely(raw: bytes | None) -> set[str]:
    """前の版の中間表現の `provisional_unaffecting` が挙げた No（#1984。検査の前に読むので、形が崩れていれば読めた分だけ。読めなければ空）。"""
    try:
        ir = json.loads(raw.decode("utf-8")) if raw is not None else {}
    except (UnicodeDecodeError, ValueError, RecursionError):
        return set()
    listed = ir.get(UNAFFECTING) if isinstance(ir, dict) else None
    return {item["qa"] for item in listed if isinstance(item, dict) and isinstance(item.get("qa"), str)} if isinstance(listed, list) else set()


def cited_loosely(raw: bytes | None) -> set[str]:
    """前の版の中間表現が `qa` で指す No（検査の前に読むので、形が崩れていれば読めた分だけ。読めなければ空）。"""
    try:
        ir = json.loads(raw.decode("utf-8")) if raw is not None else {}
    except (UnicodeDecodeError, ValueError, RecursionError):
        return set()
    found = set()
    for feature in ir.get("features", []) if isinstance(ir, dict) and isinstance(ir.get("features"), list) else []:
        if not isinstance(feature, dict):
            continue
        cases = feature.get("cases") if isinstance(feature.get("cases"), list) else []
        tables = feature.get(TABLES) if isinstance(feature.get(TABLES), list) else []
        # 決定表の行の `qa`（#1898）も、ケースの `qa` と同じく根拠に数える（`cited_qa` と揃える）
        rules = [r for t in tables if isinstance(t, dict) and isinstance(t.get("rules"), list) for r in t["rules"]]
        for refs in [feature.get("qa")] + [c.get("qa") for c in cases + rules if isinstance(c, dict)]:
            if isinstance(refs, list):
                found |= {no for no in refs if isinstance(no, str)}
    for item in ir.get(PARTNERS, []) if isinstance(ir, dict) and isinstance(ir.get(PARTNERS), list) else []:
        # 連携先の Issue の `qa`（#1979）も、機能・ケースの `qa` と同じく根拠に数える（`cited_qa` と揃える）
        if isinstance(item, dict) and isinstance(item.get("qa"), list):
            found |= {no for no in item["qa"] if isinstance(no, str)}
    return found


def released(repo: Path, number: int) -> tuple[str | None, list[str]]:
    """(v<number> を凍結したリリースのタグの名前, 凍結した版が直されていればその行)。タグが無ければ (None, [])
    （`references/versions.md` の「凍結」）。**タグがあれば `check-frozen.py` の `check` で確かめる**——タグの後に直した版・
    タグの時点に版が無いタグを、凍結していて直せないと読まない（直されていれば行を返して 1、判定できなければ 2）。

    **git の作業ツリーの根でなければ None**——タグを持てない（根が別なら、そのタグは根の `docs/` を指す。
    `check-frozen.py` も根の `docs/` を見る）。**git を起動できない・浅い clone なら判定しない**（タグが見えないのを
    「凍結していない」と読まない）。
    """
    def git(*args: str) -> subprocess.CompletedProcess[str]:
        try:
            return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
        except OSError as exc:
            raise Unjudged(f"git を起動できない（{exc.strerror}）。v{number} が凍結しているかを判定していない")

    top = git("rev-parse", "--show-toplevel")
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != repo.resolve():
        return None, []
    shallow = git("rev-parse", "--is-shallow-repository")
    if shallow.returncode != 0 or shallow.stdout.strip() != "false":
        raise Unjudged(f"浅い clone か確かめられない・浅い clone である（タグがそろっていない）。"
                       f"v{number} が凍結しているかを判定していない")
    listed = git("tag", "--list")
    if listed.returncode != 0:
        raise Unjudged(f"タグを読めない: {listed.stderr.strip()}。v{number} が凍結しているかを判定していない")
    tag = next((tag for n, tag in frozen.releases(listed.stdout.split()) if n == number), None)
    if tag is None:
        return None, []
    # タグがあるだけでは信じない——タグの時点の `docs/v<n>/` と今が同じかは `check-frozen.py` が決める（写さない）。
    # 確かめるのは v<number> だけ——他の版のタグの状態で、この版の凍結を決めない（#361 の 2 パス目）
    code, lines = frozen.check(repo, only=number)
    if code == 2:
        raise Unjudged(f"{lines[0]}（check-frozen.py）。v{number} が凍結しているかを判定していない")
    return tag, (lines[:-1] if code else [])


def base_commit(repo: Path) -> tuple[str, str | None]:
    """(本文の `## 仕様` に書く基準コミットの行, 記録できなかった理由。記録したなら None)（#874）。

    **基準コミットは、正本リポジトリで本文を生成した時点の HEAD** とそのコミットの日時（`%cI`）である——
    仕様を書いた人が見ていた既存のシステムの時点を表す（仕様そのものの時点は、機能の指紋と Red テストの sha256 が表す。
    生成 → commit → 登録の順なので、生成の時点の仕様はふつう未コミットである）。**生成の時刻は書かない**（同じ HEAD から
    同じバイト）。**git の作業ツリーの根でない・コミットが無い・git を起動できないなら止めない**——`記録していない（理由）` と書く。

    - **git は `merge-versions.py` の `run_git` で呼ぶ**——リポジトリの場所を指す環境変数（`GIT_DIR` など）を外す（フックの中で
      引き継ぐと別のリポジトリの HEAD を書く。#874 の 1 パス目）。
    - **根でなければ記録しない**（`released` と同じ）——根が別なら、その HEAD は外側のリポジトリのもので、dev-loop の点検が
      除くパス（根の `docs/`・`scaffold/`）も正本のものでない。
    - **理由は決まった文言だけ**（git の出力を写さない）——本文は公開のリポジトリに登録されうる。
    - **署名の表示（`log.showSignature`）を切って読む**——利用者の設定で出力の頭に署名の検証が混ざると、コミットが読めない。
    """
    def git(*args: str) -> tuple[int, str]:
        proc = versions.run_git(repo, *args)
        return proc.returncode, proc.stdout.decode("utf-8", "replace")

    try:
        # 根かどうかは git に訊く（`--show-cdup` が空なら根）——パスを比べると、大文字小文字を区別しない FS で綴りの違う
        # `--repo` を根でないと読む（#874 の 2 パス目）
        code, where = git("rev-parse", "--is-inside-work-tree", "--show-cdup")
        inside, _, cdup = where.partition("\n")
        if code != 0 or inside.strip() != "true":
            reason = "正本リポジトリが git の作業ツリーでない"
        elif cdup.strip():
            reason = "正本リポジトリが git の作業ツリーの根でない"
        else:
            code, head = git("-c", "log.showSignature=false", "log", "-1", "--format=%H%n%cI", "HEAD")
            found = head.split("\n") if code == 0 else []
            if len(found) >= 2 and COMMIT_ID.fullmatch(found[0]) and found[1]:
                return (f"{BASE_COMMIT}`{found[0]}`（コミットの日時 {found[1]}。正本リポジトリで本文を生成した時点の HEAD"
                        "——dev-loop は周の頭で、この後の変化が仕様の前提を崩していないかを点検する）"), None
            reason = "正本リポジトリの HEAD のコミットを読めない（コミットが無い）"
    except OSError as exc:
        reason = f"git を起動できない（{exc.strerror}）"
    return f"{BASE_COMMIT}{BASE_UNRECORDED}（{reason}）——この Issue からは、仕様を書いた後の変化を辿れない", reason


def classify(loaded: Loaded) -> tuple[int, list[str], list[Change], Before]:
    """(終了コード, 出力する行, 変化, 前の版) を返す。v<n> の全体と v<n-1> の全体を機能の `id` で比べる。

    **先に前の版の Q&A の状態を見る**——`反映済み` でない行が残れば（中間表現が指しているかに依らない）、
    凍結していなければ 1、凍結していれば止めずに全部を追加にして知らせる（0。#361）。
    前の版の中間表現も決まりに当てる——反すると、ケースの変化を Red テストの中身で比べられない（1）。
    **パスの変数の決まりだけは当てない**（`read_whole`。#319）。
    """
    number = loaded.number
    now = {f["id"]: f for f in features_of(loaded.ir)}
    if number == 1:
        return 0, [], [Change(ADD, f) for f in now.values()], Before()
    try:
        problems, found, _, rendered = versions.merge(loaded.docs, number - 1)
    except versions.Unreadable as exc:
        raise Unjudged(f"{exc}。前の版（v{number - 1}）を重ね合わせていない")
    if problems:
        return 1, problems + [f"前の版（v{number - 1}）の全体を重ねられない。生成しない"], [], Before()
    reasons = diffs.removal_reasons(found[number - 1][1])
    # 前の版の時点が崩れている——`反映済み` でない Q&A が残れば、v<n-1> の scaffold は作れていない（確認中は条件 1、
    # 暫定反映は held で止まる）。中間表現が指しているかに依らず、前の版に中間表現が無くても、状態を直接見る（#335・#358）
    unsettled = unsettled_qa(rendered, loaded.provisional)
    if unsettled:
        out = [f"v{number - 1} の時点の {no}: 状態が {state}（{qa.DONE} でない）" for no, state in unsettled]
        tag, edited = released(loaded.docs.parent, number - 1)
        if edited:
            return 1, out + edited + [f"v{number - 1} は凍結しているのに直されている。直した分を {tag} の時点に戻してから"
                                      "作る（凍結した版を信じてよいかが決まらない）。生成しない"], [], Before()
        if tag is None:
            out.append(f"v{number - 1} の時点では {qa.DONE} でない Q&A が残り、v{number - 1} の scaffold は作れていない"
                       f"（`--check --upto {number - 1}` が 0 にならない）。v{number} の差分を測る土台が無い"
                       f"——{BROKEN_REMEDY}")
            if not loaded.provisional and not unsettled_qa(rendered, provisional=True):
                # 残るのが前の版の中間表現が指す暫定の行だけ——前の版を `--provisional` で作ったなら旗で通る（#875 の 2 パス目）
                out.append(f"残るのは v{number - 1} の中間表現が指すか {UNAFFECTING} に挙げた {qa.PROVISIONAL} の行だけ——v{number - 1} を --provisional で"
                           "作ったなら、利用者のその指示のもとで --provisional を付けて作る（付けるのは利用者の指示があるときだけ）")
            out.append(f"前の版（v{number - 1}）の時点が崩れているので、機能を追加・変更・削除に分けない。生成しない")
            return 1, out, [], Before()
        # 凍結した版は直せない——v<n-1> の時点を信じず、全部を追加にする（変わらない機能の Issue も渡る。#357）
        dropped = sorted(key for kind, key in reasons if kind == versions.KIND_FEATURE)
        out.append(f"v{number - 1} は {tag} で凍結していて直せない。v{number - 1} の時点を信じず、v{number} の機能を"
                   f"全部 {ADD} として本文を作る——{BROKEN_REMEDY}")
        if dropped:
            out.append(f"v{number} で消した機能（{'・'.join(dropped)}）の撤去の本文は作らない（比べる前の版を信じないので）")
        distrusted = Before()
        distrusted.trusted = False
        return 0, out, [Change(ADD, f) for _, f in sorted(now.items())], distrusted
    before_language = decided_language(rendered)
    # 前の版の言語の生成器（#2016）——前の版の impl_module はその言語の決まりで読む（言語を替えれば、省いた値どうしも違う実装の場所になる）
    before_generator = PYTHON if before_language is None else generator_for(before_language)
    before_ir, before = {"features": []}, Before(generator=before_generator)
    if IR_PATH in rendered:
        code, lines, before_ir, answered = read_whole(rendered, gate=False, provisional=loaded.provisional)
        if code:
            out = [f"v{number - 1} の時点の {line}" for line in lines[:-1]]
            out.append(f"前の版（v{number - 1}）の中間表現が決まりに反するので、機能を追加・変更・削除に分けない。生成しない")
            return 1, out, [], Before()
        before = Before(answered, impl_of(before_ir, before_generator), before_ir, before_generator)
    kinds = {diffs.ADDED: ADD, diffs.CHANGED: MODIFY, diffs.REMOVED: REMOVE}
    old = {f["id"]: f for f in features_of(before_ir)}
    changes = []
    for diff in diffs.compare_maps(old, now):
        kind = kinds[diff.status]
        change = Change(kind, diff.before if kind == REMOVE else diff.after, diff.before)
        change.reason = reasons.get((versions.KIND_FEATURE, diff.key), "")
        changes.append(change)
    if loaded.generator is None:
        # 生成器の無い言語では impl_module は生成物にも本文にも現れない（#2015）——前の版と違っても、機能とケースの変化に数えない
        before.impl_module = loaded.ir.get("impl_module", DEFAULT_IMPL_MODULE)
    notes = []
    if language_moved(before_language, loaded):
        # 基盤要件の言語が前の版と違う（#2015）——機能が同じでも実装をし直すので、残る機能を全部変更にする（下の impl_module と同じ形）
        notes.append(f"基盤要件の言語が v{number - 1} の {before_language or 'Python（表が無い）'!r} から {loaded.language or 'Python'!r} に変わった——"
                     f"前の版から残る機能も全部を {MODIFY} にする（実装をし直す）")
        moved = {c.feature["id"] for c in changes}
        changes += [Change(MODIFY, f, old[key]) for key, f in now.items() if key in old and key not in moved]
    if before.impl_module != impl_of(loaded.ir, loaded.generator):
        # 実装のモジュールが変わると、機能が同じでも Red テストは全部、前の版の実装を探せずに失敗する
        moved = {c.feature["id"] for c in changes}
        changes += [Change(MODIFY, f, old[key]) for key, f in now.items() if key in old and key not in moved]
    # トレースのケース（#923）はほかの機能の入口も呼ぶ——その出力の型が変われば、機能のオブジェクトが同じでも Red テストが変わる
    ops_before, ops_now = operations(before_ir), operations(loaded.ir)
    moved = {c.feature["id"] for c in changes}
    changes += [Change(MODIFY, f, old[key]) for key, f in now.items()
                if key in old and key not in moved and f == old[key] and trace_moved(f, ops_before, ops_now)]
    return 0, notes + callers_unchanged(changes, number), sorted(changes, key=lambda c: c.feature["id"]), before


def language_name(language: str | None) -> str:
    """言語の値から版を外した名前（小文字）。`None`（表が無い・言語が決まっていない前の版）は Python と読む（`decided_language`）。"""
    return re.sub(r"[\s\d.]+$", "", language or "Python").strip().lower()


def language_moved(before_language: str | None, loaded: Loaded) -> bool:
    """前の版の時点と今とで、基盤要件の言語が変わったか（#2015）。

    生成器が違えば変わった（Python ↔ TypeScript・Python ↔ 生成器の無い言語）。どちらも生成器が無ければ、版を外した名前で比べる（`Go 1.22` → `Rust 1.80`）。
    同じ生成器の版だけの違い（`Python 3.11` → `Python 3.12`・`TypeScript 5` → `TypeScript 5.4`）・同じ名前の版だけの違い（`Go 1.22` → `Go 1.23`）は変えたことにしない。"""
    before_generator = PYTHON if before_language is None else generator_for(before_language)
    if before_generator is not loaded.generator:
        return True
    return loaded.generator is None and language_name(before_language) != language_name(loaded.language)


def callers_unchanged(changes: list[Change], number: int) -> list[str]:
    """呼ばれる機能だけが変わり、呼ぶ機能がどれも変わっていない——止めずに知らせる行（#609）。

    関数の中だけの直しはありうるので止めない。**呼ぶ入口の振る舞いも変わるのに、仕様がその入口の変化を書いていない**
    （v2 の差分に呼ぶ側が無い）なら、呼ぶ側の課題がどの Issue にも載らない——だから名指しする。
    """
    changed = {c.feature["id"] for c in changes if c.kind in (ADD, MODIFY)}
    lines = []
    for change in sorted(changes, key=lambda c: c.feature["id"]):
        callers = change.feature.get(CALLED_BY) or []
        if change.kind in (ADD, MODIFY) and callers and not changed & set(callers):
            lines.append(f"{change.feature['id']} は v{number} で {change.kind} だが、呼ぶ機能（{'・'.join(callers)}）は"
                         f" v{number} で変わっていない——呼ぶ入口の振る舞いも変わるなら、仕様にその入口の変化を書き、"
                         "中間表現でも変える（変わらないなら、このままでよい）")
    return lines


# 前の版の型で通った値は、広げた型にも合う（`type_fits`）——広げただけでは前の版の実装は落ちない
WIDENED = {("integer", "number")}


def widened(was, now) -> bool:
    """型を広げただけか。型の名前（文字列）どうしだけを見る——配列・入れ子のオブジェクトの項目（#1300）は中の型を見分けず、違えば変えたと読む。"""
    return isinstance(was, str) and isinstance(now, str) and (was, now) in WIDENED


def behavior(feature: dict, case: dict, impl_module: str) -> tuple[str, ...]:
    """そのケースの Red テストが実行する中身のうち、型を除いたもの（題・コメントは入れない）。"""
    op = feature["operation"]
    if is_trace(case):
        return impl_module, TRACE, literal(canonical(case[TRACE]))
    expected = case["expected"] if "expected" in case else {"error": case["error"]}
    if is_staged(case):
        # 前提・後の状態（#1298）。書いていないケースの中身は、足す前と同じ。
        # 期待の `$any`・`$ref`（#1299）は `expected` の写しに、前提・後の状態の `as` と `$ref` は `setup`・`after` の写しに入る
        # （本体の `as` だけを変えても、指す `$ref` を書き換えなければ中身は変わらない——書き換えれば `after` の写しが変わる）
        return (impl_module, op["id"], literal(canonical(case["input"])), literal(canonical(expected)), SETUP, repr(canonical(case.get(SETUP, []))),
                AFTER, repr(canonical(case.get(AFTER, []))))
    return impl_module, op["id"], literal(canonical(case["input"])), literal(canonical(expected))


def trace_shape(case: dict, ops: dict[str, dict]) -> tuple:
    """トレースのケースの Red テストが見る、呼ぶ入口の出力の型と null を許す項目（#923）。前の版に無い入口は None。"""
    return tuple((name, literal(output_types(ops[name])),
                  tuple(sorted(n for n, field in ops[name]["output"].items() if nullable(field))))
                 if name in ops else (name, None) for name in case_operations(case))


def trace_moved(feature: dict, ops_before: dict[str, dict], ops_now: dict[str, dict]) -> bool:
    """機能のトレースのケースが呼ぶ入口の出力の型が、前の版から変わったか——機能が同じでも Red テストが変わる（#923）。"""
    return any(trace_shape(case, ops_before) != trace_shape(case, ops_now)
               for case in feature["cases"] if is_trace(case) or is_staged(case))


def case_changed(before: dict, old: dict, impl_before: str, feature: dict, case: dict, impl_now: str,
                 ops_before: dict[str, dict] | None = None, ops_now: dict[str, dict] | None = None) -> bool:
    """前の版で通った実装の上で、このケースの Red テストが失敗しうるか。

    型を見るのは期待にある項目だけ——Red テストは `actual == expected` のあとで `actual` の項目の型を見るので、
    期待に無い出力の項目・失敗のケースの `error` 以外の型は、そのケースの結果を変えない。
    **トレースのケース**（#923）は、トレース・`impl_module`・呼ぶ入口の出力の型と null を許す項目のどれかが違えば変えたと読む
    （型を広げただけの違いも変えたと読む——トレースは呼ぶ入口が多く、項目ごとに見分けない）。
    """
    if is_trace(old) != is_trace(case):
        return True
    if behavior(before, old, impl_before) != behavior(feature, case, impl_now):
        return True
    if is_trace(case):
        return trace_shape(old, ops_before or {}) != trace_shape(case, ops_now or {})
    if is_staged(case) and trace_shape(old, ops_before or {}) != trace_shape(case, ops_now or {}):
        return True  # 前提・後の状態が呼ぶ入口の出力の型が変わった（#1298）
    was, now = output_types(before["operation"]), output_types(feature["operation"])
    expected = case["expected"] if "expected" in case else {"error": case["error"]}
    return any(was.get(name) != now.get(name) and not widened(was.get(name), now.get(name)) for name in expected)


def case_changes(change: Change, impl_now: str, impl_before: str, ops_now: dict[str, dict] | None = None,
                 ops_before: dict[str, dict] | None = None) -> tuple[list[tuple[str, dict]], list[dict]]:
    """([(変化, ケース)], 消したケース) を返す。並びはケースの番号の順。`ops_*` はトレースのケース（#923）の入口の型を見るのに使う。"""
    cases = all_cases(change.feature)
    if change.kind == REMOVE:
        return [(CASE_REMOVED, c) for c in cases], []
    if change.kind == ADD:
        return [(CASE_ADDED, c) for c in cases], []
    old = {c["id"]: c for c in all_cases(change.before)}
    rows = []
    for case in cases:
        if case["id"] not in old:
            rows.append((CASE_ADDED, case))
        elif case_changed(change.before, old[case["id"]], impl_before, change.feature, case, impl_now, ops_before, ops_now):
            rows.append((CASE_CHANGED, case))
        else:
            rows.append((CASE_KEPT, case))
    ids = {case["id"] for case in cases}
    return rows, [c for c in all_cases(change.before) if c["id"] not in ids]


def test_name(feature: dict, case: dict) -> str:
    return f"{test_class(feature)}.{test_method(case)}"


def test_id(feature: dict, case: dict) -> str:
    """`unittest` が `scaffold/tests` から見つけたときの名前（モジュール.クラス.メソッド）。"""
    return f"{test_file(feature)[:-3]}.{test_name(feature, case)}"


def red_cases(rows: list[tuple[str, dict]]) -> list[dict]:
    """前の版の実装の上で失敗しうるケース（追加・変更）。"""
    return [case for status, case in rows if status in (CASE_ADDED, CASE_CHANGED)]


# ---------------------------------------------------------------- Issue の本文

def issue_title(change: Change, number: int) -> str:
    title = f"{change.feature['id']}: {change.feature['title']}"
    if change.kind == MODIFY:
        return f"{title}（v{number} で変更）"
    if change.kind == REMOVE:
        return f"{title}（v{number} で撤去）"
    return title


def impl_of(ir: dict, generator: "Generator | None") -> str:
    """中間表現の `impl_module`（省けば言語の生成器の既定。#2016——TypeScript の正本で省くのと `spec_impl.ts` と書くのを同じに読む）。
    生成器の無い言語は Python と同じに読む（#2015——生成物にも本文にも現れない）。"""
    return shown_impl(ir.get("impl_module", DEFAULT_IMPL_MODULE), generator or PYTHON)


def shown_impl(value: str, generator: Generator) -> str:
    """本文・Red テストが言う実装のモジュール（#2016）——中間表現が `impl_module` を省いた（読んだ値は `DEFAULT_IMPL_MODULE`）なら、
    言語の生成器の省いたときの値（版の間で比べるときも `impl_of` でこの値に読む）（TypeScript は `spec_impl.ts`。TypeScript の形に `spec_impl` は当たらないので、省いたときだけこの値になる）。"""
    return generator.default_impl if value == DEFAULT_IMPL_MODULE else value


def issue_body(change: Change, loaded: Loaded, contract: dict[str, str], before: Before, base_line: str) -> str:
    feature, number = change.feature, loaded.number
    impl_now = impl_of(loaded.ir, loaded.generator)
    # 言語の生成器（#2016）——本文が指すファイル・回し方・実装の置き場所の書き方。生成器の無い言語では言語のファイルを指さない（下の `neutral`）
    gen = loaded.generator or PYTHON
    # 撤去の本文が言う実装・消したファイル・消えた型は、前の版の言語の生成器の名前（#2016。言語を替えた版で撤去すると今の言語と違う）
    made = (before.generator or gen) if change.kind == REMOVE else gen
    impl = shown_impl(before.impl_module if change.kind == REMOVE else impl_now, made)
    op = feature["operation"]
    base = pascal(op["id"])
    names = [f"`{base}Input`", f"`{base}Output`"] + ([f"`{base}Error`"] if op.get("errors") else [])
    tfile = f"{OUT_DIR}/tests/{made.test_file(feature)}"
    # 生成器の無い言語の正本（#2015）——Red テスト・型・性能テストを作っていない本文。Python の正本は前と同じバイト
    neutral = loaded.generator is None
    kept_green = KEPT_GREEN_TESTS if neutral else KEPT_GREEN
    rows, gone = case_changes(change, impl_now, before.impl_module, operations(loaded.ir), operations(before.ir))
    previous = f"v{number - 1}"
    kind_text = {
        ADD: "追加（v1 の機能）" if number == 1 else f"追加（v{number} で足した機能）",
        MODIFY: f"変更（{previous} の時点から v{number} で変えた機能）",
        REMOVE: f"削除（v{number} で消した機能。理由: {cell(change.reason)}）",
    }[change.kind]
    command = f"merge-versions.py {DOCS} {MERGED_DIR} --upto {number}"
    old_dir = PREVIOUS_DIR.format(number - 1)
    old_command = f"merge-versions.py {DOCS} {old_dir} --upto {number - 1}"
    lines = [
        HANDOFF_MARKER,
        FEATURE_MARKER.format(feature["id"]),
        CHANGE_MARKER.format(change.kind, previous if number > 1 else NO_BASE),
        "",
        "この Issue は spec-loop の `scaffold` が、確定した仕様から生成した。**本文を手で直さない。**",
        "",
        SECTIONS[0],
        "",
        f"- 機能: `{feature['id']}` {feature['title']}",
        f"- 変化: {kind_text}",
        base_line,
    ]
    if neutral:
        lines.append(f"{NO_GENERATOR_LINE}基盤要件の言語 `{loaded.language}` の生成器が spec-loop の scaffold に無い——"
                     "Red テスト・型・性能テストを作っていない。下の受入基準の表のケースを、実装の周がこの言語のテストに書き起こす"
                     "（照合は機能の指紋だけ。dev-loop の `references/spec-gap.md`）")
    if change.kind == REMOVE:
        lines += [
            f"- 中間表現（{previous} の時点）: `{old_dir}/{IR_PATH}` の `{feature['id']}`"
            f"（機能の指紋: `{fingerprint(feature)}`）——v{number} の `{merged(IR_PATH)}` にはこの機能が無い",
            f"- 仕様の原文（{previous} の時点）: " + "・".join(f"`{old_dir}/{s}`" for s in feature["source"]),
        ]
    else:
        lines += [
            f"- 中間表現: `{merged(IR_PATH)}` の `{feature['id']}`（機能の指紋: `{fingerprint(feature)}`）",
            "- 仕様の原文: " + "・".join(f"`{merged(s)}`" for s in feature["source"]),
        ]
    lines.append(f"- `{MERGED_DIR}/` は正本の版（`{DOCS}/v1/`…）を v{number} まで重ね合わせた全体で、commit しない——spec-loop の"
                 f" `{command}` で作る（**版を指定する**——後の版を足しても同じバイトになる）")
    if change.kind == REMOVE:
        lines.append(f"- `{old_dir}/` は {previous} までを重ね合わせた全体で、同じく commit しない——`{old_command}` で作る")
    if change.kind == REMOVE:
        lines += [f"- 撤去する API: `{op['method']} {op['path']}`（`operationId`: `{op['id']}`。`{OUT_DIR}/openapi.json` から消えた）",
                  "- 消えた型: " + "・".join(names) + (f"（`{OUT_DIR}/openapi.json` の `components.schemas` から消えた）" if neutral
                                                    else f"（`{OUT_DIR}/{made.types_file}` から消えた）")]
    else:
        lines += [f"- API: `{op['method']} {op['path']}`（`{OUT_DIR}/openapi.json` の `operationId`: `{op['id']}`）",
                  (f"- 型: `{OUT_DIR}/openapi.json` の `components.schemas` の " if neutral else f"- 型: `{OUT_DIR}/{gen.types_file}` の ")
                  + "・".join(names)]
        old_op = change.before["operation"] if change.kind == MODIFY else None
        if old_op and (old_op["method"], old_op["path"], old_op["id"]) != (op["method"], op["path"], op["id"]):
            lines.append(f"- {previous} の API: `{old_op['method']} {old_op['path']}`（`operationId`: `{old_op['id']}`）")
        if feature.get(CALLED_BY):
            titles = {f["id"]: f["title"] for f in features_of(loaded.ir)}
            lines.append("- 呼ぶ機能: " + "・".join(f"`{c}` {cell(titles[c])}" for c in feature[CALLED_BY])
                         + "（この機能を呼ぶ入口の機能。この Issue は呼ぶ側の配線を含まない）")
    refs = set(feature["qa"]) | {no for _, case in rows for no in case.get("qa", [])}
    # 仮回答の印（#875）——`--provisional` で通した `暫定反映` の行に依存する本文だけ。依存しなければ 1 バイトも変わらない。
    # **撤去の本文には付けない**——作るものが無く、前の版の時点の状態で印を付けると、生成した時点で確定した行にも付く（1 パス目の指摘）
    held = [] if change.kind == REMOVE else sorted((no for no in refs if qa.is_provisional(loaded.answered[no])),
                                                   key=qa.number_order)
    if held:
        lines.append(f"{PROVISIONAL_LINE}" + "・".join(held) + f"（状態 `{qa.PROVISIONAL}`——利用者がまだ確かめていない回答で作った。"
                     "回答が変わったら、この Issue と、下の受入基準のうちその No を根拠にするケース"
                     "（ケースに無ければ機能全体）を作り直す。いまの状態の正は Q&A 表）")
    lines += ["", SECTIONS[1], ""]
    if change.kind == REMOVE:
        lines += [
            (f"**この機能の実装（入口 `{op['id']}`）を撤去し、{kept_green}。**" if neutral
             else f"**この機能の実装（{made.function(impl, op['id'])}）を撤去し、{KEPT_GREEN}。**"),
            "撤去した関数を呼ぶ箇所を残さない。下のケースの振る舞いは、もう求めない。",
            "同じ版で足した・変えたほかの機能のケースは、まだ実装されずに失敗していてよい——撤去の周はそれを緑にしない。",
        ]
    elif neutral:
        lines += [
            "**下の表のケースを、それぞれテストに書き起こし、すべて通ること。** ケースの入力と期待は中間表現の機能の `cases` にある——"
            "期待を書き換えて通さない。ケースが仕様と食い違うと思ったら、",
            "それは仕様の穴である（下の「仕様の穴を見つけたら」）。",
        ]
        if change.kind == MODIFY:
            lines += [
                f"**`{CASE_KEPT}` のケースも通ること**——前の版の実装の上で失敗しうるのは",
                f"`{CASE_ADDED}`・`{CASE_CHANGED}` のケースだけである。**ほかの機能は、{kept_green}**",
                "（同じ版で足した・変えたほかの機能のケースは、この周の前に失敗していてよい）。",
            ]
    else:
        lines += [
            "**下の Red テストがすべて緑になること。** テストを書き換えて緑にしない——テストが仕様と食い違うと思ったら、",
            "それは仕様の穴である（下の「仕様の穴を見つけたら」）。",
        ]
        if change.kind == MODIFY:
            lines += [
                f"**`{CASE_KEPT}` のケースも緑であること**——前の版の実装の上で失敗しうるのは",
                f"`{CASE_ADDED}`・`{CASE_CHANGED}` のケースだけである。**ほかの機能は、{KEPT_GREEN}**",
                "（同じ版で足した・変えたほかの機能のケースは、この周の前に失敗していてよい）。",
            ]
    lines += ["", "| ケース | 変化 | 確かめること | Red テスト | Q&A |", "| --- | --- | --- | --- | --- |"]
    for status, case in rows:
        test = (NOT_MADE if neutral else f"—（`{tfile}` ごと消した）" if change.kind == REMOVE
                else f"`{gen.test_name(feature, case)}`")
        lines.append(f"| `{case['id']}` | {status} | {cell(case['title'])} | {test} | "
                     + ("・".join(no + (PROVISIONAL_CELL if no in held else "") for no in case.get("qa", [])) or "—")
                     + " |")
    if gone:
        lines += ["", f"{CASE_REMOVED}したケース（{'受入基準の表' if neutral else 'Red テスト'}から外した。その振る舞いはもう求めない）: "
                  + "・".join(f"`{c['id']}` {cell(c['title'])}" for c in gone)]
    if change.kind != REMOVE and feature.get(ACCEPTANCE):
        # Red テストにしない受入基準（#1301）——`acceptance` を書いた機能だけ。書かなければ #1301 の前と同じバイト
        lines += ["", ACCEPTANCE_HEADING, ""] + acceptance_section(feature, loaded)
    if change.kind != REMOVE and env_section(feature, loaded):
        # 環境の仮定（#1951）——機能が指す形式検査の対象の記録に `環境の仮定` があるときだけ。`formal` を書かなければ #1951 の前と同じバイト
        lines += ["", ENV_HEADING, ""] + env_section(feature, loaded)
    lines += ["", SECTIONS[2], ""]
    if neutral:
        lines += [
            f"作っていない——基盤要件の言語 `{loaded.language}` の生成器が spec-loop の scaffold に無い（この機能の Red テストは無い）。",
            "",
            *([f"- 撤去の前に通っていたこの言語のテストが、撤去の後も通ること（{kept_green}）"] if change.kind == REMOVE else [
                f"- 実装の入口: `operationId` `{op['id']}`（`{OUT_DIR}/openapi.json`）。入力と出力の形は上の型",
                "- 上の受入基準の表のケースを、この言語のテストに書き起こす（ケースの形——前提と後の状態・トレース・決定表——は spec-loop の"
                " `references/spec-ir.md`）。書き起こしたテストは、実装が無い状態で失敗すること",
            ]),
        ]
    elif change.kind == REMOVE:
        lines += [
            f"- 消したファイル: `{tfile}`（`scaffold.py` が消した。この機能の Red テストはもう無い）",
            "- 回帰（正本リポジトリの根で、撤去の前と後に回す。前に緑だったテストが後も緑であること）:",
            "",
            "```bash",
            gen.run_all(),
            "```",
        ]
    else:
        red = red_cases(rows)
        lines += [
            f"- ファイル: `{tfile}`（sha256: `{sha256(contract[f'tests/{gen.test_file(feature)}'])}`）",
            f"- 実装を置く場所: {gen.place(impl, op['id'])}",
            *([f"- トレースのケース（形式検査の反例の実行順を再現する。spec-loop の `references/spec-ir.md` の「トレースのケース」）があるので、"
               f"実装は{gen.module_has(impl)}状態を空に戻す関数 `{RESET}()` を持ち、トレースが同時に走らせる関数（"
               + "・".join(f"`{name}`" for name in concurrent_operations(feature))
               + f"）は{gen.checkpoint_port()}、トレースの段の全部について、その段の操作の直前に——その段のために排他を取る前に——"
               f"{gen.checkpoint_call()}"
               "（結果で書かない分岐でも呼ぶ。段を飛ばす・違う名前で呼ぶと失敗）"] if any(is_trace(c) for c in feature["cases"]) else []),
            *([f"- 前提（`{SETUP}`）・後の状態（`{AFTER}`）を持つケース（spec-loop の `references/spec-ir.md` の「前提と後の状態」）があるので、"
               f"実装は{gen.module_has(impl)}状態を空に戻す関数 `{RESET}()` を持つ（ケースの初めに呼ぶ）"
               + (f"。入口の無い前提（マスタ・利用者・権限など）を作る関数 `{gen.seed_signature}` も持つ（ケースの `{SEED}` の行が呼ぶ）"
                  if seeds_used(feature) else "")] if any(is_staged(c) for c in feature["cases"]) else []),
            "- 回し方（正本リポジトリの根で）:",
            "",
            "```bash",
            gen.run_one(feature),
            "```",
            "",
        ]
        if change.kind == ADD:
            lines.append("実装が無い状態では、ケースの数だけ失敗する。")
        else:
            lines += [f"前の版の実装の上で失敗しうるのは `{CASE_ADDED}`・`{CASE_CHANGED}` のケース（{len(red)} 件）だけで"
                      "（前の版の実装がもう満たすものは緑）、"
                      f"`{CASE_KEPT}` のケース（{len(rows) - len(red)} 件）は緑である。ほかの機能を含む回帰は",
                      f"`{gen.run_all()}` で見る。"]
    lines += ["", SECTIONS[3], ""]
    # 内部の層の行（`D-`）を指していれば、写した元に内部の表も挙げる（#339）
    tables = "・".join(f"`{merged(path)}`" for path in
                       (QA_PATH, *([INTERNAL_QA_PATH] if any(qa.is_internal_number(no) for no in refs) else [])))
    if change.kind == REMOVE:
        lines += qa_rows(refs, before.answered, f"{previous} の時点の {tables} ")
    else:
        lines += qa_rows(refs, loaded.answered, f"生成した時点の {tables} ")
    lines += ["", SECTIONS[4], ""] + references(change, loaded)
    lines += ["", SECTIONS[5], ""] + not_built(change, loaded, contract)
    lines += [
        "",
        SECTIONS[6],
        "",
        f"**実装で決めない。** 作業中の版の Q&A 表（`{DOCS}/v<n>/{QA_PATH}`）に起票元 `開発` で起票して、要求側に差し戻す。",
        "手順は dev-loop の `references/spec-gap.md` にある。",
    ]
    if change.kind == REMOVE:
        lines.append(f"**`{old_command}` で作った `{old_dir}/{IR_PATH}` での機能の指紋が上と違うか、"
                     f"`{command}` で作った `{merged(IR_PATH)}` にこの機能が残っているなら、"
                     "この Issue は手元の仕様と別の時点のもの**——")
    elif neutral:
        lines.append("**上のコマンドで作った手元の中間表現の機能の指紋が上と違うなら、"
                     "この Issue は手元の仕様と別の時点のもの**——")
    else:
        lines.append("**上のコマンドで作った手元の中間表現の機能の指紋か Red テストの sha256 が上と違うなら、"
                     "この Issue は手元の仕様と別の時点のもの**——")
    lines.append("実装に入らず、同じく差し戻す。")
    return "\n".join(lines) + "\n"


def acceptance_section(feature: dict, loaded: Loaded) -> list[str]:
    """`## 受入基準` の中の `### Red テストにしない受入基準` の中身（#1301。`references/handoff-issue.md` の「Red テストにしない受入基準」）。
    中間表現の `acceptance` に挙げた行を、機能の `source` の仕様の原文から**原文のまま**写す（表の行なら表の見出しの 2 行を前に付ける。並びは `acceptance` の順）。"""
    found: dict[str, tuple[str, str] | None] = {}
    for rel in feature["source"]:
        data = loaded.spec_texts.get(rel)
        if data is None:
            continue  # 検査（`check_acceptance`）を通った後なので、読めない原文は無い
        for text, header in rows_with_header([line.strip() for line in data.decode("utf-8-sig").splitlines()]):
            found.setdefault(text, header)
    if loaded.generator is None:
        # 生成器の無い言語（#2015）——Red テストを作っていないので、上の表のケースを書き起こしたテストと言い分ける
        lead = ("下に挙げた仕様のケースは、関数の 1 回の呼び出しでは表せず、**上の受入基準の表のケースにしていない**。**これも受入基準である**——"
                "上の表のケースを書き起こしたテストがすべて通っても、この行を確かめたことにならない。")
    else:
        lead = ("下に挙げた仕様のケースは、関数の 1 回の呼び出しでは表せず、**Red テストにしていない**。**これも受入基準である**——"
                "上の Red テストがすべて緑でも、この行を確かめたことにならない。")
    lines = [lead + "実装して自分で確かめる。確かめる手段が無いなら、弱い検査で代えずに、dev-loop の縮退の線のとおり BLOCKED として報告する。", ""]
    previous: tuple[str, str] | None = None
    for index, text in enumerate(feature[ACCEPTANCE]):
        header = found.get(text)
        if index and (header is None or header != previous):
            lines.append("")
        if header is not None and (index == 0 or header != previous):
            lines += list(header)
        lines.append(text)
        previous = header
    return lines + ["", "（中間表現の機能の `acceptance` が挙げた行を、機能の `source` の仕様の原文から、原文のまま写した。）"]


def env_section(feature: dict, loaded: Loaded) -> list[str]:
    """`## 受入基準` の中の `### 環境の仮定（形式検査が前提にしたこと）` の中身（#1951。`references/handoff-issue.md` の「環境の仮定」）。
    機能が指す形式検査の対象（`formal_targets`）の記録の `環境の仮定` を、対象ごとに、記録の並びのまま写す。仮定を持つ対象が 1 つも無ければ空の並び（小見出しを書かない）。"""
    lines: list[str] = []
    for name in formal_targets(feature):
        found = loaded.formal_env.get(name)
        if not found:
            continue
        lines += [f"形式検査の対象 `{name}`（`{merged(f'{versions.FORMAL_DIR}{name}/{FORMAL_RECORD}')}` の `{baseline.ENV}`）:", ""]
        lines += [f"- `{kind}`: {cell(text)}" for kind, text in found] + [""]
    # 生成器の無い言語（#2015）では Red テストを作らない——上の表のケースを書き起こしたテストと言う
    intro = ENV_INTRO.replace("Red テストは仕様の振る舞いを確かめるが", "上の受入基準の表のケースを書き起こしたテストは仕様の振る舞いを確かめるが") \
        if loaded.generator is None else ENV_INTRO
    return [intro, ""] + lines + [ENV_COPIED] if lines else []


def spec_case_rows(rendered: dict[str, bytes]) -> list[tuple[str, int, str, str]]:
    """重ね合わせた全体の仕様（`spec/`）のテストケースの表の行 (ファイル, 行番号, 番号, 行の原文)。

    **数え方は `check-spec-exit.py` の条件 1（テストケースの番号の重複。`references/spec-exit.md`）と同じ**——`.md` だけ・`.` で始まる場所と形式検査のモデルは見ない・
    見出しがテストケースの表の表の先頭のセルだけを番号と読む（`case_rows`）。読めないファイルは飛ばす（条件 1 が言う）。"""
    found = []
    for rel in sorted(rendered):
        parts = rel.split("/")
        if parts[0] != SPEC_DIR or not rel.endswith(".md") or any(part.startswith(".") for part in parts[1:]) or versions.is_formal(rel):
            continue
        try:
            text = rendered[rel].decode("utf-8-sig")
        except UnicodeDecodeError:
            continue
        found += [(rel, number, case, row) for number, case, row in spec_exit.case_rows(text)]
    return found


def coverage_lines(rendered: dict[str, bytes], ir: dict, neutral: bool = False) -> tuple[list[str], list[str]]:
    """仕様のテストケースの内訳（#1301・#1562）——(内訳の行, 止める理由の行)。

    **Red テスト**: 中間表現のケースの `ref` が番号と一致する仕様のケース。**受入基準**: 機能の `acceptance` に挙げた行の先頭のセルの番号（Red テストと重なれば Red テストに数える）。
    **外した**: 中間表現の最上位の `excluded` に理由つきで挙げた番号（#1562。キーを書かなければ内訳の行に出ない——#1301 の行と同じ形。`[]` なら `外した 0 件`）。
    **どちらにも無いケースは、番号と出た場所（`ファイル:行`）を全部名指しする**。
    止める理由の行は、どちらにも無いケース・仕様のケースに無い番号を外した・Red テストか受入基準にもある番号を外した、の 3 つ（#1562）——
    **止めるかは `run` が決める**（作業中の版の全体を見るときだけ。`--upto` で前の版の時点を見るときは止めない）。"""
    rows = spec_case_rows(rendered)
    cases: dict[str, tuple[str, int]] = {}
    by_row: dict[str, set[str]] = {}
    for rel, line, number, text in rows:
        cases.setdefault(number, (rel, line))
        by_row.setdefault(text, set()).add(number)
    red = {unicodedata.normalize("NFKC", case["ref"]).strip() for feature in features_of(ir) for case in all_cases(feature)
           if isinstance(case.get("ref"), str)}
    # 決定表の行は、どれも 1 つ以上の組み合わせに当たり（当たらない行は `decision-table.py` が止める）、同じ結果の重なりで最初の行に結んだ組み合わせも
    # その行の結果を期待する——結んだ行に限らず、表の行の全部を Red テストに数える（#1898）
    red |= {unicodedata.normalize("NFKC", rule["ref"]).strip() for feature in features_of(ir) for table in feature.get(TABLES, [])
            for rule in table["rules"]}
    accepted: set[str] = set()
    unnumbered = 0
    for feature in features_of(ir):
        for text in feature.get(ACCEPTANCE, []):
            if text in by_row:
                accepted |= by_row[text]
            else:
                unnumbered += 1
    listed = ir.get(EXCLUDED)
    excluded = [unicodedata.normalize("NFKC", item["ref"]).strip() for item in listed] if listed else []
    in_red = [n for n in cases if n in red]
    in_acceptance = [n for n in cases if n not in red and n in accepted]
    in_excluded = [n for n in cases if n not in red and n not in accepted and n in excluded]
    neither = [n for n in cases if n not in red and n not in accepted and n not in excluded]
    # 生成器の無い言語（#2015）では Red テストを作らない——ケースの `ref` で結んだケースは受入基準の表のケースに、`acceptance` の行は表の外の受入基準になる
    red_label, accepted_label = ("受入基準の表のケース", "表の外の受入基準") if neutral else ("Red テスト", "受入基準")
    counted = f"{accepted_label} {len(in_acceptance)} 件・" + (f"外した {len(in_excluded)} 件・" if EXCLUDED in ir else "")
    lines = [f"仕様のテストケース {len(cases)} 件のうち、{red_label} {len(in_red)} 件・{counted}どちらにも無い {len(neither)} 件"]
    lines += [f"  どちらにも無い: {number}（{cases[number][0]}:{cases[number][1]}）" for number in neither]
    if neither:
        lines.append("  ——どちらにも無いケースは、Red テストにも Issue の受入基準にも現れず、開発に渡らない。"
                     "Red テストにするなら、そのケースの `ref` に番号を書く。Red テストにできないなら、機能の `acceptance` に行を原文のまま並べる"
                     "（`references/spec-ir.md` の「Red テストにしない受入基準」）。どちらにもしないと利用者と決めたなら、"
                     f"中間表現の `{EXCLUDED}` に番号と理由を挙げる（同じ文書の「決めて外すケース」）")
    if unnumbered:
        lines.append(f"  番号の無い受入基準の行 {unnumbered} 件（テストケースの表の行でないので、上の数に入らない）")
    problems = [f"どちらにも無い仕様のケースが {len(neither)} 件ある（中間表現が仕様より古い——書き起こし直す）"] if neither else []
    for number in excluded:
        if number not in cases:
            problems.append(f"spec_ir.json.{EXCLUDED}: {number} は仕様のテストケースに無い（仕様から消したなら外す行も消す）")
        elif number in red or number in accepted:
            problems.append(f"spec_ir.json.{EXCLUDED}: {number} は{'Red テスト' if number in red else '受入基準'}にもある（外すか渡すかのどちらかにする）")
    return lines, problems


def references(change: Change, loaded: Loaded) -> list[str]:
    """`## 参考資料` の節の中身（#951。`references/handoff-issue.md` の「参考資料」）。並びは中間表現の `refs` の順。

    画面の表がこの機能を挙げる画面があれば（#1099）、その後ろに画面ごとに仕様書・ワイヤーフレームの書き出し・生成したモックを並べる
    （中間表現の `refs` に同じパスがあれば 2 度並べない）。無ければ #1099 の前と同じバイト。"""
    if change.kind == REMOVE:
        return ["撤去の Issue なので、参考資料は無い——消した機能の画面・流れを作らない。"]
    refs = change.feature.get(REFS, [])
    screens = loaded.screens.get(change.feature["id"], [])
    # 生成器の無い言語（#2015）——Red テストを作っていないので、受入基準の表と言う
    lines = [REFS_NOT_CRITERIA if loaded.generator is not None
             else REFS_NOT_CRITERIA.replace("上の Red テストの表", "上の受入基準の表").replace("Red テスト・仕様の原文", "受入基準のケース・仕様の原文"), ""]
    if not refs and not screens:
        return lines + [REFS_NONE]
    if refs:
        lines += [f"- `{merged(rel)}`（写し: `{OUT_DIR}/{REFS_DIR}/{rel}`）" for rel in refs] + [""]
    if screens:
        mock = MOCK_OUT.format(loaded.number)
        lines += [REFS_SCREENS, ""]
        for screen, name, paths in screens:
            lines.append(f"- 画面 `{screen}`" + (f"（{name}）" if name else ""))
            lines += [f"  - `{merged(rel)}`（写し: `{OUT_DIR}/{REFS_DIR}/{rel}`）" for rel in paths if rel not in refs]
            lines.append(f"  - `{mock}#screen={screen}`（生成したモック。写し: `{OUT_DIR}/{REFS_DIR}/{MOCK_COPY}#screen={screen}`）")
        lines += ["", f"（`{mock}` は scaffold の書く生成が screen-spec の `{MOCK_SCRIPT}` で作り、commit しない——写しは `{OUT_DIR}/` の契約である。）", ""]
        design = design_rows(loaded, change.feature["id"])
        if design:
            # 根の直下なら #1156 のままの 1 文字も変わらない段落。`docs/` の下ならパスだけ差し替える（#1542）
            lines += [REFS_DESIGN.replace(f"`{DESIGN_PATH}`", f"`{loaded.design_path}`", 1), ""]
            for target, ref, memo in design:
                label = DESIGN_WHOLE if target == DESIGN_WHOLE else "画面 `" + target + "`"
                lines.append(f"- {label}: `{ref}`" + (f"（{memo}）" if memo else ""))
            lines.append("")
    return lines + [f"（`{MERGED_DIR}/` は上の `## 仕様` のコマンドで作る。写しは `{OUT_DIR}/` の契約で、"
                    f"正本と開発のリポジトリが別でも `{OUT_DIR}/` を写せば届く。）"]


def not_built(change: Change, loaded: Loaded, contract: dict[str, str]) -> list[str]:
    """`## 作らないもの` の節の中身（#851。`references/handoff-issue.md` の「作らないもの」）。"""
    if change.kind == REMOVE:
        return ["撤去の Issue なので、作るものは無い——消した機能の代わりを作らない。"]
    picked = set(change.feature.get(OUT_OF_SCOPE, []))
    # 検査（`check_out_of_scope`）を通った後なので、挙げた行は節に在り、文書は読める
    rows = scope_rows(loaded.scope.decode("utf-8-sig")) if picked else []
    chosen, seen = [], set()
    for text, header in rows:
        if text in picked and text not in seen:
            seen.add(text)
            chosen.append((text, header))
    lines = ["受入基準に結びつかないものを作らない。下に挙げたものは、この機能では作らない。"]
    groups = ((NOT_BUILT[0], [r for r in chosen if NEXT_VERSION not in r[0]], "範囲の外の行"),
              (NOT_BUILT[1], [r for r in chosen if NEXT_VERSION in r[0]], NEXT_VERSION))
    for heading, group, what in groups:
        lines += ["", heading, ""]
        if not group:
            lines.append(f"この機能に関わるとして写した{what}は無い（無いことは、ほかのものを作ってよいという意味ではない）。")
            continue
        for index, (text, header) in enumerate(group):
            # 表の行は同じ表の行と続けて並べ、表が変わる・表でない行は空の行で区切る（表でない行どうしが 1 段落に繋がらないように）
            if index and (header is None or header != group[index - 1][1]):
                lines.append("")
            if header is not None and (index == 0 or header != group[index - 1][1]):
                lines += list(header)
            lines.append(text)
        lines += ["", f"（範囲の文書 `{merged(SCOPE_PATH)}` の「{proposal.OUT_OF_SCOPE}」の節から、原文のまま写した。）"]
    lines += ["", NOT_BUILT[2], ""] + budget(change.feature, loaded, contract)
    return lines


def budget(feature: dict, loaded: Loaded, contract: dict[str, str]) -> list[str]:
    """`### 性能予算` の中身（#852。`references/nfr.md` の「Issue と性能テストに写す」）。`nfr` が無ければ既定の原則。"""
    rows = performance(loaded, feature)
    if not rows:
        return [NO_PERFORMANCE_BUDGET]
    gen = loaded.generator or PYTHON
    pfile = f"{OUT_DIR}/{PERF_DIR}/{gen.perf_file(feature)}"
    lines = [f"この機能の性能の要求（`{merged(NFR_PATH)}` の行から写した）:", "",
             "| No | 対象 | 指標 | 上限 | 条件 | 根拠 |", "| --- | --- | --- | --- | --- | --- |"]
    for row in rows:
        lines.append(f"| {row['No']} | {cell(row['対象'])} | {row['指標']} | {row['上限']} {NFR_UNIT} | "
                     f"{cell(row['条件'])} | {cell(row['根拠'])} |")
    if loaded.generator is None:
        # 生成器の無い言語（#2015）——性能テストを作っていない
        return lines + [
            "",
            "**予算の中なら、速さのための最適化をしない。** 最適化は、計測で予算を超えたと示せたときだけ。",
            "",
            f"- 性能テスト: 作っていない——基盤要件の言語 `{loaded.language}` の生成器が spec-loop の scaffold に無い。"
            "予算を超えたかは、この言語の計測で確かめる",
            "- **性能の要求は受入基準（上の表）ではない**——最適化してよいかを決める予算である。",
        ]
    lines += [
        "",
        "**予算の中なら、速さのための最適化をしない。** 最適化は、性能テストか計測で予算を超えたと示せたときだけ。",
        "",
        f"- 性能テスト: `{pfile}`（sha256: `{sha256(contract[f'{PERF_DIR}/{gen.perf_file(feature)}'])}`）"
        f"——実装をケースの入力で 1 回ずつ {PERF_CALLS} 回呼び、1 回の時間から指標を出して上限と比べる",
        "- 回し方（正本リポジトリの根で）:",
        "",
        "```bash",
        gen.run_perf(feature),
        "```",
        "",
        "- **性能テストは `条件` の負荷（同時の呼び出し）を再現しない**——緑でも、負荷の下で上限を守る証明にはならない。"
        "負荷の下で守るかは、負荷試験・本番の計測で確かめる。",
        "- **性能テストは受入基準（上の Red テストの表）ではない**——最適化してよいかを決める計測の道具である。",
    ]
    return lines


def proposal_changes(changes: list[Change]) -> list[Change]:
    """課題一覧（案）に載せる変化——追加・変更した入口の機能（`called_by` を持たない機能）。呼ばれる関数・撤去は載せない。

    **`impl_module` を変えただけで変更になった機能（機能のオブジェクトは前の版と同じ）も載せない**——Issue の本文は作るが
    （Red テストが前の版の実装を探せない）、結線の課題は変わっていない。凍結した前の版を信じずに全部を追加にしたときは、
    変わったかを決められないので全部に載せる（本文と同じ。#357）。
    """
    return [c for c in changes if c.kind in (ADD, MODIFY) and not c.feature.get(CALLED_BY)
            and not (c.kind == MODIFY and c.before == c.feature)]


def undecided(feature: dict) -> list[str]:
    """呼ぶ側の分岐のうち、中間表現の `branches` に書き起こしていないもの（行ごと該当なしなら無い）。"""
    branches = feature.get(BRANCHES_KEY) or {}
    return [] if NONE in branches else [name for name in BRANCHES if name not in branches]


def proposals(changes: list[Change], loaded: Loaded, contract: dict[str, str]) -> str:
    """課題一覧（案）（#855。`references/spec-ir.md` の「呼ぶ側の分岐」）。案は登録しない——登録は利用者が決める。

    案ごとに、未決定事項（呼ぶ側の分岐のうち `branches` に無いもの）・受入基準の雛形（見せるものが決まった分岐の原文）・
    作らないもの（元の機能の本文の `## 作らないもの` と同じ中身を、小見出しを 1 段下げて）を付ける。
    """
    entries = proposal_changes(changes)
    # 生成器の無い言語（#2015）——Red テストを作っていないので、受入基準のケースと言う。Python の正本は前と同じバイト
    neutral = loaded.generator is None
    tests = "受入基準のケース" if neutral else " Red テスト"  # 前の空白は Python の正本の文面（`その Red テストは`）のまま
    lines = [
        "# 課題一覧（案）",
        "",
        ("scaffold が Issue にする機能（受入基準のケースつき。Red テストは作っていない）の、**受入基準のケースの外に残る呼ぶ側の結線**の課題の案。" if neutral
         else "scaffold が Issue にする機能（Red テストつき）の、**Red テストの外に残る呼ぶ側の結線**の課題の案。")
        + f"v{loaded.number} で追加・変更した入口の機能（`{CALLED_BY}` を持たない機能。`impl_module` を変えただけで変更になった機能を除く）ごとに 1 案を置き、"
        "呼ぶ側の分岐（spec-loop の `references/spec-checklist.md` の仕様チェックリストの行）を中間表現の"
        f" `{BRANCHES_KEY}` から写す。",
        "",
        "**scaffold はこの案を登録しない**——登録するかは利用者が決める。"
        "**未決定事項のある案は、登録の前に `/spec-loop:spec-review` に戻す**（決まっていないことを実装で決めさせない）。",
    ]
    if not entries:
        lines += ["", f"案は無い——v{loaded.number} で追加・変更した入口の機能（`impl_module` を変えただけのものを除く）が無い。"]
    for change in entries:
        feature = change.feature
        branches = feature.get(BRANCHES_KEY) or {}
        fid = feature["id"]
        lines += [
            "", f"## {fid}: {feature['title']} の結線", "",
            f"- 元の機能: `{fid}`（Issue の本文 `{fid}.md`・変化 `{change.kind}`）——その{tests}は関数の振る舞いを確かめる。"
            f"この案は{tests}の外に残る呼ぶ側の結線を受け持つ",
            "- 仕様の原文: " + "・".join(f"`{merged(s)}`" for s in feature["source"]),
            "", "### 未決定事項", "",
        ]
        missing = undecided(feature)
        if missing:
            lines += [f"- {name}: 中間表現の `{BRANCHES_KEY}` に書き起こしていない——仕様が決めていれば書き起こし、"
                      "決めていなければ `/spec-loop:spec-review` に戻す" for name in missing]
        else:
            lines.append("無い（呼ぶ側の分岐は、どれも仕様が決めている）。")
        lines += ["", "### 受入基準の雛形", ""]
        if NONE in branches:
            lines.append(f"呼ぶ側の分岐は行ごと該当なし（仕様の原文: {branches[NONE]}）——結線で見せるものは無い。")
        else:
            shown = [(name, branches[name][SHOWS]) for name in BRANCHES if SHOWS in branches.get(name, {})]
            absent = [(name, branches[name][NONE]) for name in BRANCHES if NONE in branches.get(name, {})]
            lines += [f"- [ ] {name}: {text}" for name, text in shown]
            if not shown:
                lines.append("見せるものが決まった分岐は無い" + ("（上の未決定事項を先に決める）。" if missing else "——どの分岐も該当なし。"))
            if absent:
                lines += ["", "該当なしの分岐（仕様の原文）:", ""] + [f"- {name}: {text}" for name, text in absent]
        lines += [
            "",
            f"- [ ] {KEPT_GREEN_TESTS if neutral else KEPT_GREEN}（元の機能 `{fid}` の{'テスト' if neutral else ' Red テスト'}を含む）",
            "",
            f"上の分岐に{'テスト' if neutral else ' Red テスト'}は無い——見せるものの確かめ方（結合テスト・実機確認）は、この案を登録した Issue の周が決める。",
            "",
            "### 作らないもの",
            "",
        ]
        # 元の機能の本文の `## 作らないもの` と同じ中身。小見出し（`### 範囲の外` など）を 1 段下げる
        lines += [f"#{line}" if line in NOT_BUILT else line for line in not_built(change, loaded, contract)]
    return "\n".join(lines) + "\n"


class Generator:
    """言語ごとの生成器（#2015・#2016）——型・Red テスト・性能テストを作り、本文が指すファイル・回し方・実装の置き場所と口の書き方を持つ。
    `matches` が基盤要件の表の言語の値を受けたら、その正本に当てる。

    **中間表現は言語に依らない**（`references/spec-ir.md`）——生成器が決めるのは `scaffold/` の言語のファイル（`files`。`scaffold/` からの相対パス → 中身）と、
    その言語での名前の決まり（入口の名前・項目名の予約語、`impl_module` の形）と、本文の言語の書き方だけ。言語を足すなら、生成器を作って `GENERATORS` に行を足す。
    下のメソッドは Python の生成器のもの（#2016 より前と同じバイトを作る）。TypeScript の生成器（`TypeScriptGenerator`）が上書きする。"""

    def __init__(self, name: str, matches, files) -> None:
        self.name = name
        self.matches = matches
        self.files = files

    # 実装のモジュール（中間表現の `impl_module`）を省いたときの値と、その形
    default_impl = DEFAULT_IMPL_MODULE
    impl_shape = "モジュール名の形"

    def impl_ok(self, value) -> bool:
        return module_name(value)

    # 入口の名前（`operation.id`）と項目名の予約語
    reserved_note = "Python の予約語でない"

    def reserved(self, name: str) -> bool:
        return keyword.iskeyword(name)

    def field_reserved(self, name: str) -> bool:
        return keyword.iskeyword(name)

    field_note = "Python の予約語でない"

    # `scaffold/` の中のファイルの名前
    types_file = "types.py"
    # 残った生成物を探す名前（`generated_tests`）——(ディレクトリ, glob)
    patterns = (("tests", "test_*.py"), (PERF_DIR, "perf_*.py"))

    def test_file(self, feature: dict) -> str:
        return test_file(feature)

    def perf_file(self, feature: dict) -> str:
        return perf_file(feature)

    def test_name(self, feature: dict, case: dict) -> str:
        return test_name(feature, case)

    def test_id(self, feature: dict, case: dict) -> str:
        return test_id(feature, case)

    def red_test(self, feature: dict, impl_module: str, ops: dict[str, dict] | None = None) -> str:
        return red_test(feature, impl_module, ops)

    def run_tests(self, repo: Path, tests: Path) -> dict:
        return run_tests(repo, tests)

    # 本文の回し方（正本リポジトリの根で）
    def run_one(self, feature: dict) -> str:
        return f"python3 -m unittest discover -s {OUT_DIR}/tests -p {test_file(feature)}"

    def run_all(self) -> str:
        return f"python3 -m unittest discover -s {OUT_DIR}/tests"

    def run_perf(self, feature: dict) -> str:
        return f"python3 -m unittest discover -s {OUT_DIR}/{PERF_DIR} -p {perf_file(feature)}"

    # 本文の実装の置き場所と口の書き方
    def function(self, impl: str, name: str) -> str:
        return f"モジュール `{impl}` の関数 `{name}`"

    def place(self, impl: str, name: str) -> str:
        return (f"モジュール `{impl}` の関数 `{name}(**input) -> dict`"
                "（失敗は `{\"error\": \"<名前>\"}` を返す）")

    def module_has(self, impl: str) -> str:
        return f"モジュール `{impl}` に"

    def checkpoint_port(self) -> str:
        return f"キーワード引数 `{CHECKPOINT}`（既定は何もしない）を受け取って"

    def checkpoint_call(self) -> str:
        return f"`{CHECKPOINT}(\"<段の名前>\")` を呼ぶ"

    seed_signature = f"{SEED}(<名前>, /, **値)"
    seed_note = "名前だけを位置引数で受け、"

    def port(self, impl: str, signature: str) -> str:
        return f"`{impl}.{signature}`"

    def missing(self, impl: str, name: str) -> str:
        return f"{MISSING}{impl}.{name} が無い"


def python_files(loaded: Loaded) -> dict[str, str]:
    """Python の生成器が作るもの——`types.py`（`TypedDict`）・Red テスト（`unittest`）・性能テスト（`nfr` を持つ機能だけ）。"""
    ir = loaded.ir
    impl_module = ir.get("impl_module", DEFAULT_IMPL_MODULE)
    files = {"types.py": types_py(ir)}
    ops = operations(ir)
    for feature in features_of(ir):
        files[f"tests/{test_file(feature)}"] = red_test(feature, impl_module, ops)
        rows = performance(loaded, feature)
        if rows:
            files[f"{PERF_DIR}/{perf_file(feature)}"] = perf_test(feature, rows, impl_module)
    return files


TS_TYPES = {"string": "string", "integer": "number", "number": "number", "boolean": "boolean"}
# TypeScript の正本の `impl_module`——正本リポジトリの根からの ES モジュールのパス（`..`・`.` で始まる部分・絶対パスを持たない）
TS_IMPL = re.compile(r"(?:[A-Za-z0-9_][A-Za-z0-9_.-]*/)*[A-Za-z0-9_][A-Za-z0-9_.-]*\.(?:ts|mts|js|mjs)")
TS_DEFAULT_IMPL = "spec_impl.ts"
# 入口の名前（実装が `export function <名前>` で書く）に使えない語——JavaScript の予約語と、strict mode で束ねられない `eval`・`arguments`
JS_RESERVED = frozenset((
    "await", "break", "case", "catch", "class", "const", "continue", "debugger", "default", "delete", "do", "else", "enum",
    "export", "extends", "false", "finally", "for", "function", "if", "implements", "import", "in", "instanceof", "interface",
    "let", "new", "null", "package", "private", "protected", "public", "return", "static", "super", "switch", "this", "throw",
    "true", "try", "typeof", "var", "void", "while", "with", "yield", "eval", "arguments",
    # 予約語ではないが、export するとモジュールの名前空間が thenable になり、`import()` が解決しない（Red テストが固まる）
    "then",
))
TS_TEST_SUFFIX = ".test.mts"
TS_PERF_SUFFIX = ".perf.mts"
# Node で走らせる（`--red-check`）——ファイルごとに順に（`reset_state` が同じ状態を触るので並べない）
NODE = "node"
# `--test-force-exit`: 実装が終わらない handle（タイマー・開いたままの接続）を残しても、テストを終えたら抜ける（Node 22 から）
NODE_TEST = f"{NODE} --test --test-concurrency=1 --test-force-exit"
# 型を剥がして .ts・.mts を走らせる Node の版（これより古い Node では `--red-check` は判定しない）
NODE_MIN = (22, 18)
# 23 系は 23.6 から（23.0〜23.5 は 22.18 より後の版でも型を剥がさない）
NODE_ODD = ((23, 0), (23, 6))
# `node --test` は引数を glob として読む——この記号を含むパスはそのファイルに当たらない
GLOB_CHARS = frozenset("*?[]{}()!+@\\")


def ts_type(field: dict) -> str:
    """項目の TypeScript の型。配列は `Array<…>`、入れ子のオブジェクトはその場の型（#1300）、`enum` は文字列の合併。"""
    if field["type"] == "array":
        base = f"Array<{ts_type(field['items'])}>"
    elif field["type"] == "object":
        base = ts_object(field["properties"], inline=True)
    elif "enum" in field:
        base = " | ".join(json.dumps(v, ensure_ascii=False) for v in field["enum"])
    else:
        base = TS_TYPES[field["type"]]
    return base + " | null" if nullable(field) else base


def ts_object(fields: dict, inline: bool = False) -> str:
    if not fields:
        return "Record<string, never>"
    if inline:
        return "{ " + " ".join(f"{name}: {ts_type(fields[name])};" for name in sorted(fields)) + " }"
    return "{\n" + "".join(f"  {name}: {ts_type(fields[name])};\n" for name in sorted(fields)) + "}"


TS_TYPES_FILE = "types.ts"


def types_ts(ir: dict) -> str:
    lines = [f"// {GENERATED}", f"// {ir['title']} の入出力の型（integer も number——JavaScript は整数と小数を分けない）", ""]
    for feature in features_of(ir):
        op = feature["operation"]
        base = pascal(op["id"])
        lines += [f"// {feature['id']}: {feature['title']}",
                  f"export type {base}Input = {ts_object(op['input'])};", "",
                  f"export type {base}Output = {ts_object(op['output'])};", ""]
        if op.get("errors"):
            lines += [f"export type {base}Error = {ts_object({'error': {'type': 'string', 'enum': op['errors']}})};", ""]
    return "\n".join(lines).rstrip("\n") + "\n"


def ts_test_file(feature: dict) -> str:
    return feature["id"].lower().replace("-", "_") + TS_TEST_SUFFIX


def ts_perf_file(feature: dict) -> str:
    return feature["id"].lower().replace("-", "_") + TS_PERF_SUFFIX


def ts_output_types(op: dict) -> dict:
    """正常時の出力の項目と失敗の形（`error`）の型の記述（`spec_of`）——TypeScript の Red テストはどの項目も型の記述で比べる。"""
    types = {name: spec_of(field) for name, field in op["output"].items()}
    types[RESERVED_OUTPUT] = {"type": "string"}
    return canonical(types)


def js(value) -> str:
    """JSON のまま JavaScript の値にする（キーは並べ替えた写し——中間表現に書いた順でバイトが変わらない）。"""
    return json.dumps(canonical(value), ensure_ascii=False)


# TypeScript の Red テストと性能テストの頭（実装を探す関数）。実装のモジュールは走らせた場所（正本リポジトリの根）から引き、
# ファイルが無ければ実装が無い（`MISSING` で始まる失敗）。在るのに読み込めない（依存が無い・構文の誤り）はエラーのまま
TS_IMPLEMENTATION = (
    "function show(value) {",
    "  return value === undefined ? \"undefined\" : JSON.stringify(value);",
    "}",
    "",
    "function own(object, key) {",
    "  return Object.prototype.hasOwnProperty.call(object, key);",
    "}",
    "",
    "async function implementationOf(name) {",
    "  const path = resolve(process.cwd(), IMPL_MODULE);",
    "  if (!existsSync(path)) return null;",
    "  const module = await import(pathToFileURL(path).href);",
    "  return name in module ? module[name] : null;",
    "}",
    "",
    "async function functionOf(name) {",
    "  const found = await implementationOf(name);",
    "  if (found === null) assert.fail(`${MISSING}${IMPL_MODULE} の ${name} が無い`);",
    "  return found;",
    "}",
)

# TypeScript の Red テストの比べ方（Python の Red テストの `type_fits`・`shape_fits`・`matches`・`reason` と同じ意味。#1299・#1300）
TS_COMPARE = (
    "function isObject(value) {",
    "  return value !== null && typeof value === \"object\" && !Array.isArray(value);",
    "}",
    "",
    "function sameKeys(a, b) {",
    "  const x = Object.keys(a).sort();",
    "  const y = Object.keys(b).sort();",
    "  return x.length === y.length && x.every((key, index) => key === y[index]);",
    "}",
    "",
    "function typeFits(kind, value) {",
    "  // 型は値と別に見る。JavaScript は 1 と 1.0 を分けない——integer は Number.isInteger で見る",
    "  if (typeof value === \"boolean\") return kind === \"boolean\";",
    "  if (kind === \"integer\") return Number.isInteger(value);",
    "  if (kind === \"number\") return typeof value === \"number\";",
    "  if (kind === \"string\") return typeof value === \"string\";",
    "  return false;",
    "}",
    "",
    "function shapeFits(spec, value) {",
    "  // 型の記述（type・items・properties・nullable）に、値が中まで合うか",
    "  if (value === null) return Boolean(spec[NULLABLE]);",
    "  if (spec.type === \"array\") return Array.isArray(value) && value.every((item) => shapeFits(spec.items, item));",
    "  if (spec.type === \"object\") {",
    "    return isObject(value) && sameKeys(value, spec.properties)",
    "      && Object.keys(value).every((key) => shapeFits(spec.properties[key], value[key]));",
    "  }",
    "  return typeFits(spec.type, value);",
    "}",
    "",
    "function matches(spec, want, got, env) {",
    "  // 期待 want と実際の値 got が合うか。$any は型の記述に合うことだけ、$ref は束ねた結果の項目と同じ値、順を問わない配列は並びを無視する",
    "  if (isObject(want) && own(want, ANY)) return shapeFits(spec, got);",
    "  if (isObject(want) && own(want, REF)) {",
    "    const [bound, item] = want[REF].split(\".\");",
    "    return matches(spec, env.get(bound)[item], got, env);",
    "  }",
    "  if (want === null || got === null) return want === null && got === null && Boolean(spec[NULLABLE]);",
    "  if (spec.type === \"array\") {",
    "    if (!Array.isArray(want) || !Array.isArray(got) || want.length !== got.length) return false;",
    "    if (spec[UNORDERED]) {",
    "      const rest = [...got];",
    "      for (const item of want) {",
    "        const found = rest.findIndex((other) => matches(spec.items, item, other, env));",
    "        if (found < 0) return false;",
    "        rest.splice(found, 1);",
    "      }",
    "      return true;",
    "    }",
    "    return want.every((item, index) => matches(spec.items, item, got[index], env));",
    "  }",
    "  if (spec.type === \"object\") {",
    "    const props = spec.properties;",
    "    if (!isObject(want) || !isObject(got) || !sameKeys(want, got) || !sameKeys(want, props)) return false;",
    "    return Object.keys(want).every((key) => matches(props[key], want[key], got[key], env));",
    "  }",
    "  return got === want && typeFits(spec.type, got);",
    "}",
    "",
    "function reason(types, actual, expected, env) {",
    "  // 合わない理由（合えば null）。項目ごとに型の記述に沿って中まで比べる",
    "  if (!isObject(actual) || !sameKeys(actual, expected)) {",
    "    return `${show(actual)} を返した（期待の項目は ${show(Object.keys(expected).sort())}）`;",
    "  }",
    "  for (const name of Object.keys(expected).sort()) {",
    "    if (!own(types, name) || !matches(types[name], expected[name], actual[name], env)) {",
    "      return `${name} が ${show(actual[name])}（期待 ${show(expected[name])}）`;",
    "    }",
    "  }",
    "  return null;",
    "}",
    "",
    "function agree(label, types, actual, expected, env) {",
    "  const problem = reason(types, actual, expected, env);",
    "  if (problem !== null) assert.fail(`${label}: ${problem}`);",
    "}",
    "",
    "async function stage(step, env) {",
    "  // 口 seed の呼び出しか、入口の呼び出し（期待と比べ、as があれば結果を写して束ねる）",
    "  if (own(step, SEED)) {",
    "    await (await functionOf(SEED))(step[SEED], step.values);",
    "    return;",
    "  }",
    "  const actual = await (await functionOf(step.operation))(step.input);",
    "  const expected = own(step, \"expected\") ? step.expected : { error: step.error };",
    "  agree(`${step.operation}(${show(step.input)})`, TRACE_TYPES[step.operation], actual, expected, env);",
    "  if (own(step, AS)) env.set(step[AS], structuredClone(actual));",
    "}",
    "",
    "async function check(given, expected, setup = [], after = [], bind = null, reset = false) {",
    "  // reset なら状態を空に戻し、setup → 本体 → after の順に呼んで比べ、終わったら（失敗しても）また空に戻す",
    "  const env = new Map();",
    "  const restore = reset ? await functionOf(RESET) : null;",
    "  if (restore !== null) await restore();",
    "  try {",
    "    for (const step of setup) await stage(step, env);",
    "    const actual = await (await functionOf(OPERATION))(given);",
    "    agree(`${OPERATION}(${show(given)})`, OUTPUT_TYPES, actual, expected, env);",
    "    if (bind !== null) env.set(bind, structuredClone(actual));",
    "    for (const step of after) await stage(step, env);",
    "  } finally {",
    "    if (restore !== null) await restore();",
    "  }",
    "}",
)

# トレースのケースを持つ機能の TypeScript の Red テストにだけ足す部分（#923。Python の `Schedule` と同じ意味）。
# JavaScript は 1 本のスレッドなので、呼び出しは口（`await checkpoint(<段>)`）で止まる async の関数として並べて走らせる。
# 1 段の時間のうちに段に来ない（排他で待っている）呼び出しに当たったら順の強制をやめて全部を走らせる。
# 段に来ずに終わった・違う段に来た呼び出しは `strayed` に記録して、全部が終わった後に失敗にする
TS_TRACE = (
    "class Schedule {",
    "  // トレースの順に、呼び出しを口（checkpoint）で止めて 1 段ずつ進める",
    "  constructor(steps) {",
    "    this.steps = steps;",
    "    this.names = new Set(steps.map((step) => step[1]));",
    "    this.at = new Map();",
    "    this.go = new Map();",
    "    this.free = false;",
    "    this.called = new Set();",
    "    this.done = new Set();",
    "    this.followed = 0;",
    "    this.strayed = null;",
    "    this.waiters = [];",
    "  }",
    "",
    "  notify() {",
    "    const waiters = this.waiters;",
    "    this.waiters = [];",
    "    for (const wake of waiters) wake();",
    "  }",
    "",
    "  checkpoint(who) {",
    "    return async (name) => {",
    "      this.called.add(who);",
    "      if (this.free || !this.names.has(name)) return;",
    "      this.at.set(who, name);",
    "      this.notify();",
    "      await new Promise((wake) => this.go.set(who, wake));",
    "    };",
    "  }",
    "",
    "  finished(who) {",
    "    this.done.add(who);",
    "    this.notify();",
    "  }",
    "",
    "  release(who) {",
    "    const wake = this.go.get(who);",
    "    this.go.delete(who);",
    "    this.at.delete(who);",
    "    if (wake !== undefined) wake();",
    "  }",
    "",
    "  async waitFor(ready) {",
    "    const end = Date.now() + TRACE_STEP_WAIT;",
    "    while (!ready()) {",
    "      const left = end - Date.now();",
    "      if (left <= 0) return false;",
    "      let timer;",
    "      await new Promise((wake) => {",
    "        this.waiters.push(wake);",
    "        timer = setTimeout(wake, left);",
    "      });",
    "      clearTimeout(timer);",
    "    }",
    "    return true;",
    "  }",
    "",
    "  async drive() {",
    "    for (const [who, name] of this.steps) {",
    "      const came = await this.waitFor(() => this.at.has(who) || this.done.has(who));",
    "      if (came && this.at.get(who) !== name) {",
    "        // 段に来ずに終わった・別の段に来た——段の前で checkpoint を呼んでいない（排他を待つのは came が偽）",
    "        this.strayed = [who, name, this.at.has(who) ? this.at.get(who) : null];",
    "      }",
    "      if (!came || this.at.get(who) !== name) break;",
    "      this.release(who);",
    "      await this.waitFor(() => this.at.has(who) || this.done.has(who));",
    "      this.followed += 1;",
    "    }",
    "    this.free = true;",
    "    for (const who of [...this.go.keys()]) this.release(who);",
    "  }",
    "}",
    "",
    "async function trace(spec) {",
    "  const restore = await functionOf(RESET);",
    "  const functions = {};",
    "  for (const [who, step] of Object.entries(spec.calls)) functions[who] = await functionOf(step.operation);",
    "  await restore();",
    "  const env = new Map();",
    "  for (const step of spec.setup ?? []) await stage(step, env);",
    "  const schedule = new Schedule(spec.steps);",
    "  const results = new Map();",
    "  const raised = new Map();",
    "  const runs = Object.keys(spec.calls).map(async (who) => {",
    "    try {",
    "      results.set(who, await functions[who](spec.calls[who].input, { [CHECKPOINT]: schedule.checkpoint(who) }));",
    "    } catch (exc) {",
    "      raised.set(who, exc);",
    "    } finally {",
    "      schedule.finished(who);",
    "    }",
    "  });",
    "  await schedule.drive();",
    "  let timer;",
    "  await Promise.race([Promise.all(runs), new Promise((wake) => { timer = setTimeout(wake, TRACE_LIMIT); })]);",
    "  clearTimeout(timer);",
    "  const followed = `トレースの ${schedule.followed}/${spec.steps.length} 段まで順に進めた`;",
    "  const stuck = Object.keys(spec.calls).filter((who) => !schedule.done.has(who));",
    "  if (stuck.length > 0) assert.fail(`${TRACE_LIMIT / 1000} 秒で終わらない呼び出しがある: ${stuck.join(\", \")}（${followed}）`);",
    "  for (const who of Object.keys(spec.calls)) {",
    "    if (raised.has(who)) assert.fail(`${who}: 例外 ${String(raised.get(who))}（${followed}）`);",
    "  }",
    "  const silent = Object.keys(spec.calls).filter((who) => !schedule.called.has(who));",
    "  if (silent.length > 0) {",
    "    assert.fail(`${CHECKPOINT} を呼ばない呼び出しがある: ${silent.join(\", \")}——トレースの順に止められない`",
    "      + `（段の前で await ${CHECKPOINT}(<段の名前>) を呼ぶ。${followed}）`);",
    "  }",
    "  if (schedule.strayed !== null) {",
    "    const [who, name, other] = schedule.strayed;",
    "    const came = other === null ? \"終わった\" : `段 ${other} に来た`;",
    "    assert.fail(`${who}: 段 ${name} の前で ${CHECKPOINT} を呼ばずに${came}——トレースの段は全部、トレースの順に、`",
    "      + `その段の前で await ${CHECKPOINT}(<段の名前>) を呼ぶ（結果で書かない分岐でも呼ぶ。${followed}）`);",
    "  }",
    "  if (own(spec, \"outcomes\")) {",
    "    const left = [...spec.outcomes];",
    "    for (const [who, step] of Object.entries(spec.calls)) {",
    "      const found = left.findIndex((expected) => reason(TRACE_TYPES[step.operation], results.get(who), expected, new Map()) === null);",
    "      if (found < 0) {",
    "        assert.fail(`結果が期待と違う: ${who} が ${show(results.get(who))} を返した（期待の残り ${show(left)}。${followed}）`);",
    "      }",
    "      left.splice(found, 1);",
    "    }",
    "  }",
    "  for (const step of spec.after ?? []) await stage(step, env);",
    "}",
)

TS_IMPORTS = (
    "// @ts-nocheck",
    "import { test } from \"node:test\";",
    "import assert from \"node:assert/strict\";",
    "import { existsSync } from \"node:fs\";",
    "import { resolve } from \"node:path\";",
    "import { pathToFileURL } from \"node:url\";",
)


def ts_red_test(feature: dict, impl_module: str, ops: dict[str, dict] | None = None) -> str:
    """TypeScript の Red テスト（`node:test`。#2016）——Python の Red テスト（`red_test`）と同じケースを同じ意味で確かめる。
    1 ファイルで閉じる（共有の部品を持たない——本文の sha256 がそのファイルだけで決まる）。テストの名前はケースの id。"""
    op = feature["operation"]
    traced = any(is_trace(item) for item in feature["cases"])
    lines = [
        f"// {GENERATED}",
        f"// {feature['id']}: {feature['title']} の Red テスト（node:test）",
        f"// 実装は `{impl_module}`（正本リポジトリの根からのパス）が export する関数 `{op['id']}(input)`。オブジェクトを返す（async でもよい）。"
        "失敗は {\"error\": \"<名前>\"} を返す。",
        f"// 実装が無ければ、エラーではなく「{MISSING.strip()}」で始まる失敗になる。正本リポジトリの根で走らせる（{NODE_TEST}）。",
        "// 前提と後の状態・実行ごとに変わる出力・配列と入れ子のオブジェクト・トレースのケースの決まりは references/spec-ir.md（Python の Red テストと同じ意味）。",
        *TS_IMPORTS,
        "",
        f"const IMPL_MODULE = {json.dumps(impl_module, ensure_ascii=False)};",
        f"const OPERATION = {json.dumps(op['id'])};",
        f"const OUTPUT_TYPES = {js(ts_output_types(op))};",
        "const TRACE_TYPES = {" + ", ".join(f"{json.dumps(name)}: {js(ts_output_types(ops[name]))}"
                                            for name in traced_operations(feature)) + "};",
        f"const MISSING = {json.dumps(MISSING, ensure_ascii=False)};",
        f"const RESET = {json.dumps(RESET)};",
        f"const SEED = {json.dumps(SEED)};",
        f"const ANY = {json.dumps(ANY)};",
        f"const REF = {json.dumps(REF)};",
        f"const AS = {json.dumps(AS)};",
        f"const NULLABLE = {json.dumps(NULLABLE)};",
        f"const UNORDERED = {json.dumps(UNORDERED)};",
        *([f"const CHECKPOINT = {json.dumps(CHECKPOINT)};", f"const TRACE_STEP_WAIT = {TRACE_STEP_WAIT * 1000};",
           f"const TRACE_LIMIT = {TRACE_LIMIT * 1000};"] if traced else []),
        "",
        *TS_IMPLEMENTATION,
        "",
        *TS_COMPARE,
        *(["", *TS_TRACE] if traced else []),
    ]
    for case in all_cases(feature):  # 1 ケース 1 テスト（テストの名前はケースの id）
        refs = "・".join(case.get("qa", []))
        if is_trace(case):
            run = f"  await trace({js(case[TRACE])});"
        else:
            expected = case["expected"] if "expected" in case else {"error": case["error"]}
            setup, after = case.get(SETUP, []), case.get(AFTER, [])
            # 前提・後の状態を持つケースは状態を空に戻してから当てる。`$any`・`$ref` だけのケースは、前提・後の状態があるときだけ戻す（Python と同じ）
            reset = bool(setup or after) if is_dynamic(case) else is_staged(case)
            if is_dynamic(case) or is_staged(case):
                run = (f"  await check({js(case['input'])}, {js(expected)}, {js(setup)}, {js(after)}, "
                       f"{json.dumps(case.get(AS))}, {json.dumps(reset)});")
            else:
                run = f"  await check({js(case['input'])}, {js(expected)});"
        lines += [
            "",
            f"// {case['id']}: {case['title']}" + (f"（{refs}）" if refs else ""),
            f"test({json.dumps(case['id'])}, async () => {{",
            run,
            "});",
        ]
    return "\n".join(lines) + "\n"


def ts_perf_test(feature: dict, rows: list[dict[str, str]], impl_module: str) -> str:
    """TypeScript の性能テスト（`node:test`。#2016）——Python の性能テスト（`perf_test`）と同じく、1 回ずつ呼んで時間を測る。**負荷は再現しない**。"""
    op = feature["operation"]
    inputs = [plain["input"] for plain in plain_cases(feature)]
    lines = [
        f"// {GENERATED}",
        f"// {feature['id']}: {feature['title']} の性能テスト（{merged(NFR_PATH)} の " + "・".join(feature[NFR]) + "）",
        f"// 実装 `{impl_module}` の `{op['id']}(input)` を、ケースの入力で 1 回ずつ {PERF_CALLS} 回呼び（async なら待ち）、1 回の時間（{NFR_UNIT}）から指標を出して上限と比べる。",
        "// 条件の負荷（同時の呼び出し）は再現しない——緑でも、負荷の下で上限を守る証明にはならない。受入基準（Red テスト）ではない。",
        *TS_IMPORTS,
        "",
        f"const IMPL_MODULE = {json.dumps(impl_module, ensure_ascii=False)};",
        f"const OPERATION = {json.dumps(op['id'])};",
        f"const MISSING = {json.dumps(MISSING, ensure_ascii=False)};",
        "const INPUTS = [" + ", ".join(js(given) for given in inputs) + "];",
        f"const CALLS = {PERF_CALLS};",
        "",
        *TS_IMPLEMENTATION,
        "",
        "function indicator(metric, took) {",
        "  // 1 回の時間の並びから指標を出す。p50・p95・p99 は小さいほうから数えた順位（nearest-rank）",
        "  const ordered = [...took].sort((a, b) => a - b);",
        "  if (metric === \"最大\") return ordered[ordered.length - 1];",
        "  const rank = Math.ceil(Number(metric.slice(1)) * ordered.length / 100);",
        "  return ordered[rank - 1];",
        "}",
        "",
        "async function took() {",
        "  const operation = await functionOf(OPERATION);",
        "  const took = [];",
        "  for (let index = 0; index < CALLS; index += 1) {",
        "    const given = INPUTS[index % INPUTS.length];",
        "    const start = performance.now();",
        "    await operation(given);",
        "    took.push(performance.now() - start);",
        "  }",
        "  return took;",
        "}",
    ]
    for row in rows:
        no, metric, limit = row["No"], row["指標"], row["上限"]
        lines += [
            "",
            f"// {no}: {row['対象']}（{row['条件']}。根拠: {row['根拠']}）",
            f"test({json.dumps(no)}, async () => {{",
            f"  const value = indicator({json.dumps(metric, ensure_ascii=False)}, await took());",
            f"  assert.ok(value <= {limit}, `{metric} が ${{value.toFixed(3)}} {NFR_UNIT} で、上限 {limit} {NFR_UNIT} を超えた（{no}）`);",
            "});",
        ]
    return "\n".join(lines) + "\n"


def typescript_files(loaded: "Loaded") -> dict[str, str]:
    """TypeScript の生成器が作るもの（#2016）——`types.ts`・Red テスト（`node:test`）・性能テスト（`nfr` を持つ機能だけ）。"""
    ir = loaded.ir
    impl_module = ir.get("impl_module", TS_DEFAULT_IMPL)
    files = {TS_TYPES_FILE: types_ts(ir)}
    ops = operations(ir)
    for feature in features_of(ir):
        files[f"tests/{ts_test_file(feature)}"] = ts_red_test(feature, impl_module, ops)
        rows = performance(loaded, feature)
        if rows:
            files[PERF_DIR + "/" + ts_perf_file(feature)] = ts_perf_test(feature, rows, impl_module)
    return {rel: ts_safe(text) for rel, text in files.items()}


def ts_safe(text: str) -> str:
    """JavaScript の行の終わり（U+2028・U+2029）を `\\u2028`・`\\u2029` と書く——題・行の文字列がそれを持つと `//` のコメントを抜けてコードになる。
    文字列のリテラルの中では同じ文字を指す書き方で、コメントの中では文字のまま読める（`one_line` は制御文字（Cc）しか止めない）。"""
    return text.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


# `--red-check` が TypeScript の Red テストを走らせるときの報告の形（node:test の独自の reporter）。テストの名前を
# `<ファイルの名前> <ケースの id>` にして、結果を pass・missing（`MISSING` で始まる失敗）・fail（`assert` の失敗）・error（ほかの例外）・skip に分ける
NODE_REPORTER = r'''
import { basename } from "node:path";

export default async function* reporter(source) {
  const outcomes = {};
  for await (const event of source) {
    if (event.type !== "test:pass" && event.type !== "test:fail") continue;
    const data = event.data;
    if (data.nesting !== 0 || !data.file) continue;
    const id = basename(data.file) + " " + data.name;
    if (event.type === "test:pass") {
      outcomes[id] = data.skip || data.todo ? "skip" : "pass";
      continue;
    }
    const error = data.details && data.details.error;
    const cause = error && error.cause !== undefined ? error.cause : error;
    const message = cause && typeof cause.message === "string" ? cause.message : String(cause);
    outcomes[id] = message.startsWith(process.env.SCAFFOLD_MISSING) ? "missing"
      : cause && cause.code === "ERR_ASSERTION" ? "fail" : "error";
  }
  yield "\n" + JSON.stringify(outcomes) + "\n";
}
'''


def run_node_tests(repo: Path, tests: Path) -> dict:
    """`tests` の TypeScript の Red テスト（`*.test.mts`）を正本リポジトリの根で Node で走らせ、{テストの名前: 結果} を返す（#2016）。
    走らせられなければ OSError（Node が無い）・ValueError など。テストのファイルが無ければ空——`node --test` に何も渡さないと、
    走らせた場所の既定の名前のファイルを探して走らせてしまうので、呼ばない。"""
    found = sorted((repo / tests if not tests.is_absolute() else tests).glob(f"*{TS_TEST_SUFFIX}"))
    if not found:
        return {}
    # 引数は正本リポジトリの根（走らせる場所）からの相対のパス——`node --test` が glob として読むので、根のパスの記号に当てない
    files = [os.path.relpath(path.resolve(), repo.resolve()) for path in found]
    odd = [name for name in files if GLOB_CHARS & set(name)]
    if odd:
        raise ValueError(f"node --test が glob として読む記号を含むパスがある（{odd[0]}）")
    version = node_version()
    if version < NODE_MIN or NODE_ODD[0] <= version < NODE_ODD[1]:
        raise OSError(f"Node {'.'.join(map(str, version))} は TypeScript の型を剥がして走らせない"
                      f"（{'.'.join(map(str, NODE_MIN))} 以上の 22 系か {'.'.join(map(str, NODE_ODD[1]))} 以上が要る）")
    with tempfile.TemporaryDirectory(prefix="scaffold-node-") as tmp:
        reporter = Path(tmp) / "reporter.mjs"
        reporter.write_text(NODE_REPORTER, encoding="utf-8")
        proc = subprocess.run([*NODE_TEST.split(), f"--test-reporter={reporter}",
                               "--test-reporter-destination=stdout", *files], cwd=repo, capture_output=True, text=True,
                              timeout=RED_TIMEOUT, env={**os.environ, "SCAFFOLD_MISSING": MISSING})
    outcomes = json.loads(proc.stdout.rstrip("\n").rsplit("\n", 1)[-1])
    if not isinstance(outcomes, dict):
        raise ValueError(proc.stderr[-400:])
    return outcomes


def node_version() -> tuple[int, ...]:
    """`node --version` の版（v22.18.0 → (22, 18)）。走らせられなければ OSError、読めなければ ValueError。"""
    out = subprocess.run([NODE, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    match = re.fullmatch(r"v(\d+)\.(\d+)\.\d+.*", out)
    if match is None:
        raise ValueError(f"Node の版を読めない（{out[:80]!r}）")
    return int(match.group(1)), int(match.group(2))


class TypeScriptGenerator(Generator):
    """TypeScript（Node.js）の生成器（#2016。`references/spec-ir.md` の「言語ごとの違い」）。"""

    default_impl = TS_DEFAULT_IMPL
    impl_shape = "正本リポジトリの根からの ES モジュールのパス（拡張子 .ts・.mts・.js・.mjs）の形"
    reserved_note = "JavaScript の予約語でない"
    field_note = "予約語の制約は無い"
    types_file = TS_TYPES_FILE
    patterns = (("tests", f"*{TS_TEST_SUFFIX}"), (PERF_DIR, f"*{TS_PERF_SUFFIX}"))
    seed_signature = f"{SEED}(<名前>, 値)"
    seed_note = "名前と値（オブジェクト）を受け、"

    def impl_ok(self, value) -> bool:
        return isinstance(value, str) and TS_IMPL.fullmatch(value) is not None

    def reserved(self, name: str) -> bool:
        return name in JS_RESERVED

    def field_reserved(self, name: str) -> bool:
        return False

    def test_file(self, feature: dict) -> str:
        return ts_test_file(feature)

    def perf_file(self, feature: dict) -> str:
        return ts_perf_file(feature)

    def test_name(self, feature: dict, case: dict) -> str:
        return case["id"]

    def test_id(self, feature: dict, case: dict) -> str:
        return f"{ts_test_file(feature)} {case['id']}"

    def red_test(self, feature: dict, impl_module: str, ops: dict[str, dict] | None = None) -> str:
        return ts_red_test(feature, impl_module, ops)

    def run_tests(self, repo: Path, tests: Path) -> dict:
        return run_node_tests(repo, tests)

    def run_one(self, feature: dict) -> str:
        return f"{NODE_TEST} {OUT_DIR}/tests/{ts_test_file(feature)}"

    def run_all(self) -> str:
        return f"{NODE_TEST} \"{OUT_DIR}/tests/*{TS_TEST_SUFFIX}\""

    def run_perf(self, feature: dict) -> str:
        return f"{NODE_TEST} {OUT_DIR}/{PERF_DIR}/{ts_perf_file(feature)}"

    def function(self, impl: str, name: str) -> str:
        return f"モジュール `{impl}` が export する関数 `{name}`"

    def place(self, impl: str, name: str) -> str:
        return (f"モジュール `{impl}`（正本リポジトリの根からのパス）が export する関数 `{name}(input)`"
                "（オブジェクトを返す。async でもよい。失敗は `{\"error\": \"<名前>\"}` を返す）")

    def module_has(self, impl: str) -> str:
        return f"モジュール `{impl}` に export して"

    def checkpoint_port(self) -> str:
        return (f"2 つ目の引数のオブジェクトの `{CHECKPOINT}`（渡されなければ何もしない）を受け取る async の関数にして"
                "（JavaScript は 1 本のスレッドなので、口を待たなければ止められない）")

    def checkpoint_call(self) -> str:
        return f"`await {CHECKPOINT}(\"<段の名前>\")` を呼ぶ"

    def port(self, impl: str, signature: str) -> str:
        return f"`{signature}`（`{impl}` が export する）"

    def missing(self, impl: str, name: str) -> str:
        return f"{MISSING}{impl} の {name} が無い"


# 基盤要件の言語の値（`check-infra-csv.py` の `is_python`——`Python` で始まる値）を受ける生成器
PYTHON = Generator("Python", infra.is_python, python_files)
# `TypeScript` で始まる値（大文字小文字を問わない。`TypeScript 5`・`TypeScript（Node.js 22）`）を受ける生成器（#2016）
TYPESCRIPT = TypeScriptGenerator("TypeScript", lambda value: re.match(r"\s*typescript(?![a-z])", value, re.IGNORECASE) is not None,
                                 typescript_files)
# 言語 → 生成器の表（#2015）。どの行にも当たらない言語の正本は、言語に依らない生成物（中間表現の検査・Issue の本文・`openapi.json`・参考資料の写し）だけを作る
GENERATORS = (PYTHON, TYPESCRIPT)
# 検査の関数を `check_ir` を通らずに呼んでも決まりがあるように（`check_ir` が正本の言語のものに置き換える）
NAMING = PYTHON


def generator_for(language: str) -> Generator | None:
    """基盤要件の言語の値に当たる生成器。無ければ None。"""
    return next((g for g in GENERATORS if g.matches(language)), None)


def render_contract(loaded: Loaded) -> dict[str, str | bytes]:
    """{`scaffold/` からの相対パス: 中身} を返す。契約は全体から作る（変わっていない機能も）。

    `openapi.json` と参考資料の写しは言語に依らない。型・Red テスト・性能テストは言語の生成器が作り、生成器の無い言語なら作らない（#2015）。

    性能テストは `nfr` を持つ機能だけ（#852）——持たない中間表現の契約は、`nfr` を足す前と 1 バイトも変わらない。
    参考資料の写し（バイトのまま）と目録は `refs` を持つ機能があるときだけ（#951）——持たない中間表現の契約は変わらない。
    """
    contract = {"openapi.json": openapi(loaded.ir)}
    if loaded.generator is not None:
        # 言語のファイル（型・Red テスト・性能テスト）は生成器が作る（#2015）——生成器の無い言語なら作らない
        contract.update(loaded.generator.files(loaded))
    # 生成したモックの写し（#1099）——画面の表が機能を挙げる画面があるときだけ（`run` が置く。`--dry-run` では置かない）
    copies = dict(loaded.refs, **({MOCK_COPY: loaded.mock} if loaded.mock is not None else {}))
    if copies:
        for rel in sorted(copies):
            contract[f"{REFS_DIR}/{rel}"] = copies[rel]
        contract[REFS_INDEX] = refs_index(copies, loaded.mock is not None)
    return contract


def refs_index(refs: dict[str, bytes], mock: bool = False) -> str:
    """参考資料の写しの目録（`scaffold/refs/index.md`。#951）。1 行目に生成の印。目録に載った写しだけを生成物に数える。
    画面の表から引いた写しと生成したモックがあれば（#1099）、そう 1 段落書き足す——無ければ #1099 の前と同じバイト。"""
    lines = [f"<!-- {GENERATED} -->", "", "# 参考資料の写し", "",
             f"中間表現（`{IR_PATH}`）の機能の `{REFS}` が指す `{REQUIREMENTS_DIR}/` のファイルを、重ね合わせた全体から写したもの。"
             f"正本と開発のリポジトリが別でも、`{OUT_DIR}/` を写せば届く。**受入基準ではない**——受入基準は `tests/` の Red テストである。", ""]
    if mock:
        lines += [f"画面の表（`{versions.SCREENS_DATA}screens.csv` の `機能` の列）が機能を挙げる画面の仕様書・ワイヤーフレームの書き出しも写す。"
                  f"`{MOCK_COPY}` は screen-spec の `{MOCK_SCRIPT}` が生成したモックの写しで、`scaffold.py --check` は生成し直さない"
                  "（写しが在ることと、この目録の sha256 と同じことだけを見る）。", ""]
    lines += [f"- `{rel}`（sha256: `{sha256(refs[rel])}`）" for rel in sorted(refs)]
    return "\n".join(lines) + "\n"


def parse_bundles(values: list[str]) -> tuple[list[list[str]], str | None]:
    """`--bundle` の値（`F-001,F-002`）を機能の id の組に分ける（#876）。形の誤りなら ([], 理由)。組の中は id の順に並べる。"""
    bundles: list[list[str]] = []
    seen: set[str] = set()
    for value in values:
        ids = value.split(",")
        if not all(FEATURE_ID.fullmatch(i) for i in ids):
            return [], f"--bundle {value!r}: 機能の id（F- に 3 桁以上の数字）をカンマで区切って並べる（空白を入れない）"
        if len(ids) < 2:
            return [], f"--bundle {value!r}: まとめるには機能を 2 件以上並べる"
        if len(set(ids)) != len(ids) or seen & set(ids):
            return [], f"--bundle {value!r}: 同じ機能を 2 度並べている（1 つの機能は 1 つの組にだけ入れる）"
        seen |= set(ids)
        bundles.append(sorted(ids))
    return sorted(bundles), None


def group_changes(changes: list[Change], bundles: list[list[str]]) -> tuple[list[list[Change]], list[str]]:
    """変化を Issue 1 件ずつの組に分ける（#876）。**`--bundle` が無ければ 1 機能 = 1 件**（既定）。

    まとめてよいのは、この版で本文を作る機能で、変化（追加・変更・撤去）が揃うものだけ——受入基準の形が変化で決まるので。
    同じモジュール・同じデプロイ経路かは中間表現から決められず、選ぶのは scaffold を回す人である（見ない）。
    組の依存の循環は見ない——`dependency_problems` が見る（中間表現の循環とまとめ方の循環で終了コードが違う）。(組, 問題) を返す。
    """
    by_id = {c.feature["id"]: c for c in changes}
    problems = []
    for ids in bundles:
        absent = [i for i in ids if i not in by_id]
        if absent:
            problems.append(f"--bundle {','.join(ids)}: {'・'.join(absent)} はこの版で本文を作る機能でない（中間表現に無いか、"
                            "前の版から変わっていない）")
        elif len({by_id[i].kind for i in ids}) != 1:
            kinds = "・".join(f"{i} は {by_id[i].kind}" for i in ids)
            problems.append(f"--bundle {','.join(ids)}: 変化が揃わない（{kinds}）——受入基準の形が違うのでまとめない")
    if problems:
        return [], problems
    bundled = {i: ids for ids in bundles for i in ids}
    groups, done = [], set()
    for change in changes:
        fid = change.feature["id"]
        if fid not in done:
            ids = bundled.get(fid, [fid])
            groups.append([by_id[i] for i in ids])
            done |= set(ids)
    return groups, problems


def case_calls(case: dict) -> list[tuple[str, str]]:
    """ケースの Red テストが呼ぶ入口の (どこの呼び出しか, 入口の名前)（#1347）。本体の入口と口（`seed`）は含まない。書いた順。"""
    if is_trace(case):
        trace = case[TRACE]
        return ([("trace.setup", call["operation"]) for call in trace.get("setup", [])]
                + [("trace.calls", call["operation"]) for call in trace["calls"].values()]
                + [("trace.after", call["operation"]) for call in trace.get("after", [])])
    return [(key, item["operation"]) for key in (SETUP, AFTER) for item in case.get(key, []) if SEED not in item]


def dependency_reasons(groups: list[list[Change]]) -> list[dict[str, list[str]]]:
    """組ごとの {依存先の機能の id: 理由の並び}（#876・#1347。`references/handoff-issue.md` の「依存の連鎖」）。

    依存は 2 つの形で引く——**呼ぶ機能（入口）の組は、呼ばれる機能（関数）の組に依存する**（`called_by`）と、
    **Red テストが前提・後の状態・トレースでほかの機能の入口を呼ぶ機能の組は、その機能の組に依存する**（その入口ができるまで緑にならない）。
    同じ組の中の依存と、撤去の機能（前の版の `called_by` しか持たず、入口はもう呼べない）は数えない。この版で本文を作らない機能への依存も数えない
    （その機能は前の版の Issue で作ってある）。
    """
    owner = {c.feature["id"]: index for index, group in enumerate(groups) for c in group}
    # 入口の名前 → 機能の id。撤去の機能の入口は数えない（同じ名前を新しい機能が使いうる）
    entry = {c.feature["operation"]["id"]: c.feature["id"] for group in groups for c in group if c.kind != REMOVE}
    found: list[dict[str, list[str]]] = [{} for _ in groups]
    for index, group in enumerate(groups):
        for change in group:
            if change.kind == REMOVE:
                continue
            fid = change.feature["id"]
            for caller in change.feature.get(CALLED_BY, []):
                at = owner.get(caller)
                if at is not None and at != index and groups[at][0].kind != REMOVE:
                    found[at].setdefault(fid, []).append(f"`{fid}` の `{CALLED_BY}` に `{caller}` がある")
            for case in sorted(change.feature["cases"], key=case_order):
                for where, name in case_calls(case):
                    target = entry.get(name)
                    if target is not None and owner[target] != index:
                        reason = f"`{case['id']}` の `{where}` が `{name}` を呼ぶ"
                        if reason not in found[index].setdefault(target, []):
                            found[index][target].append(reason)
    return found


def dependencies(groups: list[list[Change]]) -> list[list[str]]:
    """組ごとの依存先の機能の id（`dependency_reasons` の鍵）。"""
    return [sorted(reasons) for reasons in dependency_reasons(groups)]


def cycles(groups: list[list[Change]]) -> list[list[int]]:
    """依存が循環する組の集まり（強連結成分のうち 2 組以上のもの）を、組の番号の順で返す（無ければ空）。

    どの組から辿れるかを組ごとに数える——組の数は機能の数を超えないので、2 乗で足りる。
    """
    owner = {c.feature["id"]: index for index, group in enumerate(groups) for c in group}
    edges = [{owner[fid] for fid in ids} for ids in dependencies(groups)]
    reach = []
    for start in range(len(groups)):
        seen, stack = set(), list(edges[start])
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(edges[node])
        reach.append(seen)
    found, done = [], set()
    for start in range(len(groups)):
        if start in done:
            continue
        loop = sorted({start} | {other for other in reach[start] if start in reach[other]})
        done |= set(loop)
        if len(loop) > 1:
            found.append(loop)
    return found


def group_label(group: list[Change]) -> str:
    return "・".join(c.feature["id"] for c in group)


def dependency_problems(groups: list[list[Change]], changes: list[Change], bundled: bool) -> tuple[int, list[str]]:
    """依存の循環（#1347。`references/handoff-issue.md` の「依存の連鎖」）——(終了コード, 行)。循環が無ければ (0, [])。

    **中間表現の機能どうしで循環するなら 1**——循環する組と、依存を作ったケース（どこの呼び出しか）を名指しし、解き方を出す。
    **`--bundle` のまとめ方でだけ循環するなら 2**（引数の誤り。#876）。循環する機能を `--bundle` で 1 件にまとめれば、組の中の依存は数えないので通る。
    **組の循環ごとに決める**——その循環の組に入った機能だけで、機能どうしの循環が 2 つ以上の組にまたがって残るなら中間表現の循環（1）。
    ほかの所で中間表現が循環していても（`--bundle` で解いてあっても）、この循環がまとめ方だけで起きたなら 1 と言わない。
    """
    loops = cycles(groups)
    if not loops:
        return 0, []
    owner = {c.feature["id"]: index for index, group in enumerate(groups) for c in group}
    spec_loops = []
    for loop in loops:
        # その循環の組の機能だけで、1 機能 = 1 組にしたときの循環が、2 つ以上の組にまたがって残るか
        members = [c for i in loop for c in groups[i]]
        if any(len({owner[members[i].feature["id"]] for i in inner}) > 1 for inner in cycles([[c] for c in members])):
            spec_loops.append(loop)
    if bundled and not spec_loops:
        labels = " と ".join("・".join(group_label(groups[i]) for i in loop) for loop in loops)
        return 2, [f"--bundle でまとめると依存が循環する（循環する組: {labels}）——呼ぶ機能と呼ばれる機能を、別々の組に"
                   "互い違いに入れている。組み方を変える"]
    loops = spec_loops or loops
    reasons = dependency_reasons(groups)
    lines = [f"依存が循環する（{len(loops)} 組）——Red テストの呼び出し（前提・後の状態・トレース）と `{CALLED_BY}` から引いた依存で、"
             "循環する機能はどれも、相手の入口ができるまで Red テストが緑にならない。登録の前に解く:"]
    for loop in loops:
        lines.append(f"循環する組（{len(loop)} 件）: " + "・".join(group_label(groups[i]) for i in loop))
        for at in loop:
            for target in sorted(reasons[at]):
                to = next(i for i, group in enumerate(groups) if any(c.feature["id"] == target for c in group))
                if to in loop:
                    lines += [f"  {group_label(groups[at])} → {target}: {reason}" for reason in reasons[at][target]]
    lines.append("解き方: 循環の中のケースを、呼び出しの順と期待を変えずに、依存の順で一番後の機能へ移す（その機能の入口の呼び出しを本体にする）か、"
                 "循環する機能を --bundle で 1 件の本文にまとめる。どれを移すかは中間表現を書き起こす側が決める"
                 "（spec-loop の references/handoff-issue.md の「依存の連鎖」）")
    return 1, lines


def bundle_title(group: list[Change], number: int) -> str:
    title = "・".join(c.feature["id"] for c in group) + ": " + "／".join(c.feature["title"] for c in group)
    if group[0].kind == MODIFY:
        return f"{title}（v{number} で変更）"
    if group[0].kind == REMOVE:
        return f"{title}（v{number} で撤去）"
    return title


def bundle_body(group: list[Change], bodies: dict[str, str], neutral: bool = False) -> str:
    """まとめた本文（#876。`references/handoff-issue.md` の「まとめた本文」）。

    **部分は機能 1 件の本文から 1 行目（handoff の印）を外したもの**——印・節・機能の指紋・Red テストの sha256 がそのまま残るので、
    読む側（dev-loop の `spec-gap.md`・`rebuild-scope.py`）は部分ごとに機能 1 件の読み方を当てる。
    """
    ids = [c.feature["id"] for c in group]
    head = [
        HANDOFF_MARKER,
        BUNDLE_MARKER.format("・".join(ids)),
        "",
        "この Issue は spec-loop の `scaffold` が、確定した仕様から生成した。**本文を手で直さない。**",
        f"scaffold を回した人が、{len(ids)} 件の機能（変化はどれも `{group[0].kind}`）を 1 件にまとめた（`scaffold.py --bundle`）。"
        f"下に機能ごとの部分が `{BUNDLE_RULE}` の行で区切って並び、どの部分も機能 1 件の本文から 1 行目の印を外したもの——"
        "部分ごとに印・節・機能の指紋" + ("" if neutral else "・Red テストの sha256 ") + "を持つ。**部分ごとに読み、確かめる。受入基準は、全部の部分の受入基準を合わせたものである。**",
        "",
    ] + [f"- `{c.feature['id']}` {cell(c.feature['title'])}" for c in group]
    # 機能の一覧は素の箇条書き——タスクリスト（`- [ ]`）にすると、Issue の画面で 1 クリックで本文が書き換わり、
    # 本文の一致で Issue を探す `parent-checklist.py` が見つけられなくなる（#876 の 2 パス目の指摘）
    return "\n".join(head) + "\n" + "".join(f"\n{BUNDLE_RULE}\n\n{bodies[fid].split(chr(10), 1)[1]}" for fid in ids)


def seed_uses(ir: dict) -> dict[str, dict]:
    """{seed の名前: {"cases": 使うケースの数, "keys": 値のキー, "features": 使う機能の id}}（#1347。名前の順）。"""
    found: dict[str, dict] = {}
    for feature in features_of(ir):
        for case in feature["cases"]:
            if not is_staged(case):
                continue
            names = set()
            for key in (SETUP, AFTER):
                for item in case.get(key, []):
                    if SEED in item:
                        entry = found.setdefault(item[SEED], {"cases": 0, "keys": set(), "features": set()})
                        entry["keys"] |= set(item["values"])
                        entry["features"].add(feature["id"])
                        names.add(item[SEED])
            for name in names:
                found[name]["cases"] += 1
    return {name: found[name] for name in sorted(found)}


def foundation_title(loaded: Loaded) -> str:
    return f"土台: 実装のモジュール・口・verify の手順（{loaded.ir['title']}）"


def foundation_body(loaded: Loaded) -> str:
    """土台の本文（#1347。`references/handoff-issue.md` の「土台の本文」）——一から作る案件（v1）で、ほかの全部の本文が依存する。

    中身は中間表現から引く: 実装のモジュール・口（`reset_state`・`seed`）とそれを使うケースの数・seed の名前と値のキーと使うケースの数・
    verify の手順を書く指示。作り方（構成・依存・テスト用のデータベース）は書かない——利用者と決める。
    """
    ir = loaded.ir
    gen = loaded.generator or PYTHON  # `--foundation` は生成器の無い言語では受け付けない（`main`）
    impl_module = shown_impl(ir.get("impl_module", DEFAULT_IMPL_MODULE), gen)
    features = features_of(ir)
    total = sum(len(all_cases(f)) for f in features)  # 決定表のケース（#1898）も Red テストのケースに数える
    reset = sum(1 for f in features for c in f["cases"] if is_trace(c) or is_staged(c))
    seeds = seed_uses(ir)
    seeded = sum(1 for f in features for c in f["cases"] if is_staged(c)
                 and any(SEED in item for key in (SETUP, AFTER) for item in c.get(key, [])))
    numerator, denominator = SHARED_SEED
    shared = [name for name, use in seeds.items() if use["cases"] * denominator >= total * numerator]
    lines = [
        FOUNDATION_MARKER,
        "",
        f"この Issue は spec-loop の `scaffold` が、確定した仕様の中間表現から生成した（`scaffold.py --foundation`。一から作る案件の v{loaded.number}）。"
        "**本文を手で直さない。**",
        "ほかの Issue（機能ごとの Red テスト）は、どれもこの Issue に依存する——ここで作る実装の土台（モジュール・口・verify の手順）が無いと、"
        "どの Red テストも緑にならない。",
        "**土台の作り方（構成・依存・テスト用のデータベース・マスタの当て方）は利用者と決める**——この本文は何を作るかだけを書く。",
        "",
        "## 仕様",
        "",
        f"- 題: {cell(ir['title'])}",
        f"- 中間表現: `{merged(IR_PATH)}`（機能 {len(features)} 件・Red テストのケース {total} 件）",
        f"- 契約: `{OUT_DIR}/openapi.json`・`{OUT_DIR}/{gen.types_file}`・`{OUT_DIR}/tests/`（Red テスト）",
        "",
        "## 作るもの",
        "",
        "### 実装のモジュール",
        "",
        f"- `{impl_module}`——Red テスト（`{OUT_DIR}/tests/`）はこのモジュールを読み込み、入口の関数を名前で探す。"
        f"**入口の関数（{len(features)} 件）は機能ごとの Issue が作る——この Issue では作らない。**",
        "",
        "### 口",
        "",
    ]
    if reset or seeds:
        lines += ["| 口 | 使うケース | 書くもの |", "| --- | --- | --- |"]
        if reset:
            lines.append(f"| {gen.port(impl_module, RESET + '()')} | {reset} 件 | 状態を空に戻す（前提・後の状態とトレースのケースの Red テストが、"
                         "テストの初めと終わりに呼ぶ） |")
        if seeds:
            lines.append(f"| {gen.port(impl_module, gen.seed_signature)} | {seeded} 件 | 入口の無い前提（マスタ・利用者・権限など）を作る。"
                         f"{gen.seed_note}下の一覧の名前を受ける |")
    else:
        lines.append(f"口は要らない——前提・後の状態とトレースのケースが無い（`{RESET}`・`{SEED}` を呼ぶ Red テストが無い）。")
    lines += ["", "### seed の一覧", ""]
    if seeds:
        lines += [f"Red テストのケース {total} 件のうち、{numerator}/{denominator} 以上が使う seed は**土台で作る**"
                  "（多くの機能が共有する前提なので、最初の機能の周に任せない）。ほかは使う機能の Issue で作ってよい。", "",
                  "| 名前 | 値のキー | 使うケース | 使う機能 | 土台で作るか |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| `{name}` | {'・'.join(f'`{k}`' for k in sorted(use['keys']))} | {use['cases']} 件 | "
                  f"{'・'.join(sorted(use['features']))} | {'作る' if name in shared else '機能の Issue で作ってよい'} |"
                  for name, use in seeds.items()]
    else:
        lines.append("無い——どのケースも `seed` を書いていない。")
    lines += [
        "",
        "### verify の手順",
        "",
        "開発のリポジトリの `CLAUDE.md` と `.claude/dev-loop.md` に、次を書く（dev-loop の周は「はじめに」でここから verify の手順を拾う）:",
        "",
        f"- Red テストの走らせ方（`{gen.run_all()}`。実装をサブディレクトリに置くなら読み込み方も——"
        "spec-loop の `references/monorepo.md` の「Red テストを走らせる」）",
        "- 歯止めを全部回す 1 本のコマンド",
        "- テスト用のデータベースを使うなら、その作り方と、口 `reset_state()` がそれを空に戻すこと",
        "",
        "## 受入基準",
        "",
        f"- [ ] `{impl_module}` を読み込める——Red テストを走らせると、どのケースも「{gen.missing(impl_module, '<入口>')}」の失敗か緑で終わり、"
        "読み込みのエラーで落ちない",
    ]
    if reset:
        lines.append(f"- [ ] `{RESET}()` があり、状態を空に戻す")
    if seeds:
        lines.append(f"- [ ] `{SEED}` が上の一覧の名前を全部受ける（受けない名前で例外を上げない——値を置くのが機能の Issue の seed も、ここでは何もしない口でよい）" + (
            "。**土台で作る seed（" + "・".join(f"`{n}`" for n in shared) + "）は、ここで値を置けるところまで作る**" if shared else ""))
    lines += [
        "- [ ] 開発のリポジトリの `CLAUDE.md`・`.claude/dev-loop.md` に、上の verify の手順が書いてある",
        "- [ ] 入口の関数を作らない（機能ごとの Issue の受入基準である）",
    ]
    return "\n".join(lines) + "\n"


def feature_bodies(changes: list[Change], loaded: Loaded, contract: dict[str, str], before: Before, base: str) -> dict[str, str]:
    """{機能の id: 機能 1 件の本文}。`base` は基準コミットの行（`base_commit`）。"""
    return {c.feature["id"]: issue_body(c, loaded, contract, before, base) for c in changes}


def render_issues(changes: list[Change], groups: list[list[Change]], bodies: dict[str, str], loaded: Loaded,
                  contract: dict[str, str], before: Before, foundation: bool = False) -> dict[str, str]:
    """{Issue の本文のファイル名: 中身} を返す。本文は変わった機能だけで、`groups` の組 1 つが Issue 1 件（既定は 1 機能 = 1 件）。

    `issues.json` の項目は、まとめた組なら `feature` の代わりに `features` を持ち、依存があるときだけ `depends` を持つ（#876）。
    **`foundation`（`--foundation`。#1347）なら、先頭に土台の項目（`"foundation": true`）と本文を足し、ほかの全部の項目の `depends` に
    `foundation` を足す**——旗が無ければ前と同じバイト。
    """
    impl_now = impl_of(loaded.ir, loaded.generator)
    issues, index = {}, []
    if foundation:
        issues[FOUNDATION_FILE] = foundation_body(loaded)
        index.append({"foundation": True, "title": foundation_title(loaded), "change": ADD, "body": FOUNDATION_FILE, "red": []})

    def red(change: Change) -> list[str]:
        rows, _ = case_changes(change, impl_now, before.impl_module, operations(loaded.ir), operations(before.ir))
        if change.kind == REMOVE or loaded.generator is None:
            return []  # 生成器の無い言語では Red テストを作っていない（#2015）
        return [loaded.generator.test_name(change.feature, c) for c in red_cases(rows)]

    for group, depends in zip(groups, dependencies(groups)):
        if len(group) == 1:
            change = group[0]
            fid = change.feature["id"]
            issues[f"{fid}.md"] = bodies[fid]
            entry = {"feature": fid, "title": issue_title(change, loaded.number), "change": change.kind,
                     "body": f"{fid}.md", "red": red(change)}
        else:
            ids = [c.feature["id"] for c in group]
            name = BUNDLE_FILE.format("-".join(ids))
            issues[name] = bundle_body(group, bodies, loaded.generator is None)
            entry = {"features": ids, "title": bundle_title(group, loaded.number), "change": group[0].kind,
                     "body": name, "red": [test for c in group for test in red(c)]}
        if foundation:
            depends = sorted(depends + [FOUNDATION_ID])
        if depends:
            entry["depends"] = depends
        index.append(entry)
    issues["issues.json"] = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    issues[PROPOSALS] = proposals(changes, loaded, contract)
    return issues


# ---------------------------------------------------------------- 連携先のリポジトリの Issue（#1979）

def partner_changes(loaded: Loaded, before: Before) -> list[tuple[str, dict]]:
    """[(ADD・MODIFY・REMOVE, 連携先の項目)]（`(feature, partner)` の順）。中間表現の最上位の `partner_issues` を前の版と項目ごとに比べる。

    **機能のオブジェクトの外にあるので、機能の変化（`classify`）とは独立に決まる**——連携先が守ることを直しても、開発のリポジトリの機能の Issue は変わらない。
    前の版を信じない（凍結して崩れていた）ときと v1 は、全部を追加にする（撤去の本文は作らない）。
    """
    now = {(i["feature"], i["partner"]): i for i in loaded.ir.get(PARTNERS, [])}
    old = {(i["feature"], i["partner"]): i for i in before.ir.get(PARTNERS, [])} if before.trusted and loaded.number > 1 else {}
    changes = []
    for key in sorted(set(now) | set(old)):
        if key not in old:
            changes.append((ADD, now[key]))
        elif key not in now:
            changes.append((REMOVE, old[key]))
        elif now[key] != old[key]:
            changes.append((MODIFY, now[key]))
    return changes


def moved_from(kind: str, item: dict, before: Before) -> str:
    """変更で連携先のリポジトリ（`repo`）が前の版から替わったとき（ほかの項目も変わっていてよい）、前の版の `repo`（無ければ空）。前の版の Issue は前のリポジトリに登録済みなので、
    本文と索引で名指して、前のリポジトリの Issue を閉じるか決めてもらう。"""
    if kind != MODIFY:
        return ""
    old = next((i for i in before.ir.get(PARTNERS, []) if (i["feature"], i["partner"]) == (item["feature"], item["partner"])), None)
    return old["repo"] if old and old["repo"] != item["repo"] else ""


def partner_title(kind: str, item: dict, number: int) -> str:
    title = f"連携先 {item['partner']}: {item['feature']} {item['title']}"
    return title + {ADD: "", MODIFY: f"（v{number} で変更）", REMOVE: f"（v{number} で撤去）"}[kind]


def partner_body(kind: str, item: dict, loaded: Loaded, before: Before, base_line: str) -> str:
    """連携先のリポジトリに登録する Issue の本文（`references/handoff-issue.md` の「連携先の Issue の本文」）。

    **正本のファイル・Red テスト・OpenAPI は連携先のリポジトリに無いので、本文に原文の行を写す**——原文は正本の仕様の「連携先が守ること」の行（`lines`）のまま。
    受入基準は、原文の行を連携先の実装が守ること（連携先の言語のテストに書き起こして確かめる）。仮回答の印は開発のリポジトリの本文と同じ形（`PROVISIONAL_LINE`）。
    """
    number, previous = loaded.number, f"v{loaded.number - 1}"
    feature = next((f for f in features_of(before.ir if kind == REMOVE else loaded.ir) if f["id"] == item["feature"]), None)
    title = feature["title"] if feature else item["feature"]
    answered = before.answered if kind == REMOVE else loaded.answered
    refs = set(item.get("qa", []))
    held = [] if kind == REMOVE else sorted((no for no in refs if qa.is_provisional(answered[no])), key=qa.number_order)
    kind_text = {ADD: f"追加（v{number} で連携先が守ることに足した）", MODIFY: f"変更（{previous} の時点から v{number} で変えた）",
                 REMOVE: f"撤去（v{number} で連携先が守ることから外した）"}[kind]
    when = previous if kind == REMOVE else f"v{number}"
    spec_files = "・".join(f"`{when} までを重ねた全体の {s}`" for s in (feature["source"] if feature else []))
    moved = moved_from(kind, item, before)
    lines = [
        PARTNER_MARKER,
        PARTNER_OF_MARKER.format(item["feature"], item["partner"]),
        CHANGE_MARKER.format(kind, previous if number > 1 else NO_BASE),
        "",
        "この Issue は spec-loop の `scaffold` が、正本の仕様の「連携先が守ること」から生成した（正本のリポジトリは、この連携先のリポジトリとは別）。**本文を手で直さない。**",
        "",
        SECTIONS[0],
        "",
        f"- 機能: `{item['feature']}` {cell(title)}（正本の機能。入口の実装は正本側の Issue が持つ）",
        f"- 連携先: `{item['partner']}`（登録先 `{item['repo']}`）" + (
            f"。**登録先が前の版の `{moved}` から替わった**——前の版の Issue は `{moved}` に残っている（閉じるかは利用者が決める）" if moved else ""),
        f"- 変化: {kind_text}" + "\n" + base_line,
        f"- 連携先の指紋: `{sha256(json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(',', ':')))}`",
        f"- 仕様の原文（正本のリポジトリ）: {spec_files}",
    ]
    if held:
        lines.append(PROVISIONAL_LINE + "・".join(held) + f"（状態 `{qa.PROVISIONAL}`——利用者がまだ確かめていない回答で作った。"
                     "**連携先は合意の相手なので、確かめてから実装する**。いまの状態の正は正本の Q&A 表）")
    lines += ["", SECTIONS[1], ""]
    if kind == REMOVE:
        lines += ["**下の行が求めていたことを、もう求めない。** 連携先の実装が、これらの行のためだけに作ったものは外してよい"
                  "（正本側の振る舞いは変わっていないかを、正本の機能の Issue で確かめる）。"]
    else:
        lines += ["**下の「連携先が守ること」の各行を、連携先の実装が守ること。** 各行を連携先の言語のテストに書き起こして確かめる"
                  "（正本の Red テストは連携先の言語では走らない）。行を書き換えて満たさない——食い違うと思ったら、仕様の穴である（下の「仕様の穴を見つけたら」）。"]
    lines += ["", "### 連携先が守ること（正本の仕様の原文のまま）", ""]
    lines += [f"- [ ] {row}" if kind != REMOVE else f"- {row}" for row in item["lines"]]  # 原文のまま（表の行の `|` も escape しない）
    lines += ["", SECTIONS[3], ""] + qa_rows(refs, answered, f"生成した時点の `{merged(QA_PATH)}` " if kind != REMOVE else f"{previous} の時点の `{merged(QA_PATH)}` ")
    lines += [
        "",
        SECTIONS[6],
        "",
        f"**実装で決めない。** 正本のリポジトリの作業中の版の Q&A 表（`{DOCS}/v<n>/{QA_PATH}`）に起票元 `開発` で起票して、要求側に差し戻す"
        "（連携先の合意は共有の Q&A 表の行で取る）。手順は dev-loop の `references/spec-gap.md` にある。",
        "**上の連携先の指紋と原文が、正本の手元の中間表現の同じ項目と違うなら、この Issue は手元の仕様と別の時点のもの**——実装に入らず、同じく差し戻す。",
    ]
    return "\n".join(lines) + "\n"


def render_partners(loaded: Loaded, before: Before, base_line: str) -> dict[str, str]:
    """{本文のファイル名: 中身}。連携先の項目が無い（`partner_issues` が無い・変化が無い）なら空——開発のリポジトリの本文と `issues.json` は変えない。

    `partners.json` の項目は `feature`・`partner`・`repo`・`title`・`change`・`body`、登録先が前の版から替わった `modify` のときだけ `moved_from` と、仮回答に依存するときだけ `provisional`（No の配列）を持つ。
    **登録先は項目ごとの `repo`**——`issues.json`（開発のリポジトリ）とは別のファイルなので、`parent-checklist.py` などの読み手は変わらない。
    """
    changes = partner_changes(loaded, before)
    if not changes:
        return {}
    out, index = {}, []
    for kind, item in changes:
        name = PARTNER_FILE.format(item["feature"], item["partner"])
        out[name] = partner_body(kind, item, loaded, before, base_line)
        entry = {"feature": item["feature"], "partner": item["partner"], "repo": item["repo"],
                 "title": partner_title(kind, item, loaded.number), "change": kind, "body": name}
        if moved_from(kind, item, before):
            entry["moved_from"] = moved_from(kind, item, before)
        held = [] if kind == REMOVE else sorted((no for no in item.get("qa", []) if qa.is_provisional(loaded.answered[no])), key=qa.number_order)
        if held:
            entry["provisional"] = held
        index.append(entry)
    out[PARTNERS_INDEX] = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    return out


# ---------------------------------------------------------------- Red の状態を見る

# 子のプロセスで走らせる——実装を読み込むのは正本リポジトリの根（`python3 -m unittest discover` と同じ）
DRIVER = r'''
import json
import sys
import unittest

outcomes = {}


class Result(unittest.TestResult):
    def addSuccess(self, test):
        outcomes[test.id()] = "pass"

    def addFailure(self, test, err):
        outcomes[test.id()] = "missing" if str(err[1]).startswith(sys.argv[2]) else "fail"

    def addError(self, test, err):
        outcomes[test.id()] = "error"

    def addSkip(self, test, reason):
        outcomes[test.id()] = "skip"

    def addExpectedFailure(self, test, err):
        outcomes[test.id()] = "skip"

    def addUnexpectedSuccess(self, test):
        outcomes[test.id()] = "pass"


unittest.defaultTestLoader.discover(sys.argv[1], top_level_dir=sys.argv[1]).run(Result())
print("\n" + json.dumps(outcomes, ensure_ascii=False))
'''
RED_TIMEOUT = 600


def run_tests(repo: Path, tests: Path) -> dict:
    """`tests` の Red テストを正本リポジトリの根で走らせ、{テストの名前: 結果} を返す。走らせられなければ ValueError など。"""
    # -B: 正本リポジトリに __pycache__ を書かない（`--red-check` は何も書かない）
    proc = subprocess.run([sys.executable, "-B", "-c", DRIVER, str(tests), MISSING], cwd=repo,
                          capture_output=True, text=True, timeout=RED_TIMEOUT)
    outcomes = json.loads(proc.stdout.rstrip("\n").rsplit("\n", 1)[-1])
    if proc.returncode != 0 or not isinstance(outcomes, dict):
        raise ValueError(proc.stderr[-400:])
    return outcomes


def previous_outcomes(repo: Path, before: Before, generator: Generator = None) -> dict:
    """前の版（v<n-1>）の全体の Red テストを、同じ実装に当てた結果。v1 なら空。

    **`scaffold/` には書かない**——一時ディレクトリに作って走らせる（`--red-check` は何も書かない）。
    前の版の Red テストは**今の言語の生成器**（`generator`。#2016）で作る——同じ実装に当てるので、前の版の時点の言語が違っても今の言語で書く。
    """
    generator = generator or PYTHON
    features = features_of(before.ir)
    if not features:
        return {}
    with tempfile.TemporaryDirectory(prefix="scaffold-previous-") as tmp:
        tests = Path(tmp) / "tests"
        tests.mkdir()
        for feature in features:
            (tests / generator.test_file(feature)).write_text(
                generator.red_test(feature, shown_impl(before.impl_module, generator), operations(before.ir)), encoding="utf-8")
        return generator.run_tests(repo, tests)


def red_check(repo: Path, loaded: Loaded, changes: list[Change], before: Before, in_progress: bool) -> int:
    """ケースごとに、作業中の版の Red テストと前の版の Red テストの結果を並べて、実装の状態を見る。

    **実装が前の版の状態にあることを前提にしない**（`PREMISE`）——前の版の Red テストを同じ実装に当てて確かめる。
    `in_progress`: 作り直しの経路。追加・変更のケースは、前の版と作業中の版のどちらの期待を満たしてもよい。
    """
    impl_now = impl_of(loaded.ir, loaded.generator)
    # 言語の生成器（#2016）——テストの名前と走らせ方。`--red-check` は生成器の無い言語では受け付けない（`main`）
    generator = loaded.generator or PYTHON
    test_id = generator.test_id
    red = set()
    for change in changes:
        if change.kind != REMOVE:
            rows, _ = case_changes(change, impl_now, before.impl_module, operations(loaded.ir), operations(before.ir))
            red |= {test_id(change.feature, case) for case in red_cases(rows)}
    expected = [test_id(f, c) for f in features_of(loaded.ir) for c in all_cases(f)]
    try:
        outcomes = generator.run_tests(repo, Path(OUT_DIR) / "tests")
        previous = previous_outcomes(repo, before, generator)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"Red テストを走らせられない（{exc.__class__.__name__}: {exc}）。判定していない", file=sys.stderr)
        return 2
    green = [t for t in expected if t not in red]
    if expected and green and all(outcomes.get(t) == "missing" for t in expected):
        print(f"実装が無い（どの Red テストも「{MISSING.strip()}」で失敗した）。回帰のケース {len(green)} 件を判定していない"
              f"——前の版の実装を読み込める場所で走らせる", file=sys.stderr)
        return 2
    problems, failing, satisfied, done = [], [], [], []
    for name in expected:
        got, was = outcomes.get(name), previous.get(name)
        if name in red:
            # 入力の名前や形を変える変更では、呼び出しの形が合わない側の版の Red テストはエラーで落ちる
            # ——もう一方の版のテストが緑なら、エラーはその版の「失敗」と同じに読む
            if got == "error" and was == "pass":
                got = "fail"
            elif was == "error" and got == "pass":
                was = "fail"
        if got is None:
            problems.append(f"{name}: 走らなかった")
        elif got in ("error", "skip"):
            problems.append(f"{name}: {'エラー' if got == 'error' else '飛ばされた'}（失敗でも緑でもない）")
        elif name not in red:
            if got != "pass":
                problems.append(f"{name}: {CASE_KEPT}のケースなのに失敗した")
        elif was in ("error", "skip"):
            problems.append(f"{name}: 前の版の Red テストが{'エラー' if was == 'error' else '飛ばされた'}"
                            "（前の版の状態を判定できない）")
        elif got != "pass" and was not in (None, "pass") and (got, was) != ("missing", "missing"):
            # どちらの版でも「実装が無い」は食い違いではない——片方だけなら、もう片方の期待を満たしていない
            # 作り直しでは、実装はもう前の版の状態に無いはず——食い違いはたいてい作りかけの実装の誤り（#300）
            problems.append(f"{name}: {CASE_ADDED}・{CASE_CHANGED}のケースが、前の版の期待も作業中の版の期待も満たさない"
                            + ("（作りかけの実装の誤りか、前の版の仕様とも食い違う）" if in_progress
                               else "（前の版の仕様とも食い違う）"))
        elif got != "pass":
            failing.append(name)
        elif was in (None, "pass"):
            satisfied.append(name)
        elif in_progress:
            done.append(name)
        else:
            problems.append(f"{name}: 前の版の期待を満たさず、作業中の版の期待をもう満たす——実装は前の版の状態に無い"
                            "（この版をもう実装し始めた作り直しなら --in-progress）")
    for line in problems:
        print(line, file=sys.stderr)
    if problems:
        print(f"Red の状態が期待と違う（{len(problems)} 件）", file=sys.stderr)
        return 1
    for name in satisfied:
        print(f"もう緑: {name}（{CASE_ADDED}・{CASE_CHANGED}のケースを、前の版の実装がもう満たす——"
              "Red テストはこの変化を判別しない。中間表現が仕様のとおりかを確かめる）")
    summary = (f"Red の状態は期待どおり: 失敗 {len(failing)} 件（{CASE_ADDED}・{CASE_CHANGED}）・"
               f"緑 {len(green)} 件（{CASE_KEPT}）")
    if satisfied:
        summary += f"・もう緑 {len(satisfied)} 件（{CASE_ADDED}・{CASE_CHANGED}。前の版の実装がもう満たす）"
    if in_progress:
        summary += f"・実装済み {len(done)} 件（{CASE_ADDED}・{CASE_CHANGED}。作り直しの経路）"
    print(summary)
    return 0


# ---------------------------------------------------------------- 書く・比べる

def generated_tests(out: Path) -> set[str]:
    """どの言語の生成器（`GENERATORS`）の名前でも、`scaffold/tests/` の Red テストと `scaffold/perf/` の性能テストと型（`types.py`・`types.ts`）のうち、
    生成の印を持つもの（`tests/<名前>`・`perf/<名前>`・`types.py`・`types.ts`）。"""
    found = set()
    # どの言語の生成器の名前でも探す（#2016）——言語を替えた正本に、前の言語の生成物が残っていれば数える
    for folder, pattern in sorted({pair for g in GENERATORS for pair in g.patterns}):
        tests = out / folder
        if not tests.is_dir():
            continue
        for path in tests.glob(pattern):
            try:
                head = path.read_text(encoding="utf-8").split("\n", 1)[0]
            except (OSError, UnicodeDecodeError):
                continue
            if GENERATED in head:
                found.add(f"{folder}/{path.name}")
    # 型（#2015）——生成器の無い言語の正本に替えたら、前に作った `types.py` も残った生成物に数える（言語を替えたら前の言語の型も。#2016）
    for types in [g.types_file for g in GENERATORS]:
        try:
            if GENERATED in (out / types).read_text(encoding="utf-8").split("\n", 1)[0]:
                found.add(types)
        except (OSError, UnicodeDecodeError):
            pass
    return found


def generated_refs(out: Path) -> set[str]:
    """前に作った参考資料の写し（#951）——生成の印を持つ目録 `scaffold/refs/index.md` と、そこに載ったパス（`refs/<パス>`）。

    **目録に載っていないファイルは数えない**（手で置いたものを消さない）。目録の行のパスは、`..`・`.`・空の部分・`\\`・
    絶対パスを含めば数えない（目録を書き換えて `scaffold/refs/` の外を消させない）。"""
    index = out / REFS_INDEX
    try:
        text = index.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return set()
    if GENERATED not in text.split("\n", 1)[0]:
        return set()
    found = {REFS_INDEX}
    refs_root = (out / REFS_DIR).resolve()
    for line in text.splitlines():
        match = REFS_LINE.fullmatch(line)
        if not match:
            continue
        rel = match.group(1)
        if "\\" in rel or rel.startswith("/") or any(part in ("", ".", "..") for part in rel.split("/")):
            continue
        if not (out / REFS_DIR / rel).resolve().is_relative_to(refs_root):
            continue  # `scaffold/refs/` の中のシンボリックリンクを経由して外を指す行も数えない
        found.add(f"{REFS_DIR}/{rel}")
    return found


def leftovers(out: Path, contract: dict[str, str | bytes]) -> list[str]:
    """前に作った生成物のうち、今の契約に無いもの（`scaffold/` からの相対パス）。"""
    return sorted((generated_tests(out) | generated_refs(out)) - contract.keys())


def foreign(rel: str, generator: Generator | None) -> str | None:
    """言語の生成器のある正本（`generator`）に残った、ほかの言語の生成器の生成物の名指し（#2016——言語を替えた正本）。当たらなければ None。"""
    if generator is None:
        return None
    for other in GENERATORS:
        if other is generator:
            continue
        kinds = [("型", rel == other.types_file)] + [("Red テスト" if folder == "tests" else "性能テスト",
                                                     rel.startswith(f"{folder}/") and Path(rel).match(pattern))
                                                    for folder, pattern in other.patterns]
        for what, hit in kinds:
            if hit:
                space = " " if what[0].isascii() else ""
                return f"基盤要件の言語の生成器（{generator.name}）の作らない、前の言語（{other.name}）の{space}{what}が残っている"
    return None


def stale(out: Path, contract: dict[str, str | bytes], neutral: bool = False, generator: Generator | None = None) -> list[str]:
    """契約と違う・無いファイルと、残った生成物。`neutral` は生成器の無い言語の正本（#2015）——残った言語のファイルをそう名指す。
    `generator` は言語の生成器（#2016）——ほかの言語の生成器の生成物が残っていれば、前の言語のものと名指す。"""
    problems = []
    for rel, text in contract.items():
        path = out / rel
        try:
            current = path.read_bytes()
        except OSError:
            problems.append(f"{OUT_DIR}/{rel}: 無い（生成していない）")
            continue
        # 文字列で読むと改行が正規化され、CRLF に書き換えたものを新しいと言う
        if current != (text if isinstance(text, bytes) else text.encode("utf-8")):
            problems.append(f"{OUT_DIR}/{rel}: 今の入力から作るものと違う（古い・手で直した）")
    for rel in leftovers(out, contract):
        if not (out / rel).exists():
            continue  # 目録に載っていても、もう無い写しは残っていない
        other = foreign(rel, generator)
        problems.append(f"{OUT_DIR}/{rel}: " + (other if other is not None
                                               else "生成器の無い言語の正本に、前に作った型が残っている" if rel in {g.types_file for g in GENERATORS}
                                               else "生成器の無い言語の正本に、前に作った Red テストが残っている"
                                               if rel.startswith("tests/") and neutral
                                               else "生成器の無い言語の正本に、前に作った性能テストが残っている"
                                               if rel.startswith(f"{PERF_DIR}/") and neutral
                                               else "性能の要求（nfr）を指す機能に無い性能テストが残っている" if rel.startswith(f"{PERF_DIR}/")
                                               else "中間表現の refs に無い参考資料の写しが残っている" if rel.startswith(f"{REFS_DIR}/")
                                               else "中間表現に無い機能の Red テストが残っている"))
    return problems


def clear_issues(repo: Path) -> None:
    path = repo / ISSUES_DIR
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def write(repo: Path, contract: dict[str, str | bytes], issues: dict[str, str], neutral: bool = False, drop_pycache: bool = False) -> None:
    # **1 つ目のファイルに触る前に、全部をバイトにする**——符号化で落ちるなら、何も書かないうちに落ちる
    contract_bytes = {rel: text if isinstance(text, bytes) else text.encode("utf-8") for rel, text in contract.items()}
    issue_bytes = {name: text.encode("utf-8") for name, text in issues.items()}
    # **契約に触る前に前の Issue の本文を消す**——書き込みが途中で失敗しても、古い本文が新しい契約と並ばない
    clear_issues(repo)
    out = repo / OUT_DIR
    for rel in leftovers(out, contract):
        (out / rel).unlink(missing_ok=True)
        if rel.startswith(f"{REFS_DIR}/"):
            # 写しの親が空になったら `refs/` まで遡って消す——空のディレクトリが残ると、後で同じ名前のファイルを書けない
            parent = (out / rel).parent
            while parent != out and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
    if drop_pycache and not neutral:
        # Python でない生成器（#2016。TypeScript）——前の言語（Python）の Red テストを走らせた跡の `__pycache__` を消す（中身がファイルだけのとき）
        for folder in ("tests", PERF_DIR):
            stale_cache = out / folder / "__pycache__"
            if (stale_cache.is_dir() and not stale_cache.is_symlink() and not (out / folder).is_symlink()
                    and not any(child.is_symlink() or not child.is_file() for child in stale_cache.iterdir())):
                shutil.rmtree(stale_cache)
    if neutral:
        # 生成器の無い言語（#2015）——前に作った Red テスト・性能テストを消して空になったディレクトリも消す（言語のファイルを作っていないと見て分かるように）。
        # 中身が Python の `__pycache__`（前に Red テストを走らせた跡。ディレクトリを含まない）だけなら、それごと消す。ほかのものがあれば何も消さない。
        # 生成器のある言語の正本は前と同じ（空になった `perf/` を残す）
        for folder in ("tests", PERF_DIR):
            path = out / folder
            if not path.is_dir() or path.is_symlink():
                continue
            cache = path / "__pycache__"
            if (list(path.iterdir()) == [cache] and cache.is_dir() and not cache.is_symlink()
                    and all(child.is_file() and not child.is_symlink() for child in cache.iterdir())):
                shutil.rmtree(cache)
            if not any(path.iterdir()):
                path.rmdir()
    for rel, data in contract_bytes.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    target = repo / ISSUES_DIR
    target.mkdir(parents=True)
    for name, data in issue_bytes.items():
        (target / name).write_bytes(data)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--upto")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--red-check", action="store_true")
    parser.add_argument("--in-progress", action="store_true")
    parser.add_argument("--provisional", action="store_true")
    parser.add_argument("--bundle", action="append", default=[])
    parser.add_argument("--foundation", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    if args.bundle and (args.check or args.red_check):
        # 本文を作らないモードでは、まとめ方を見る相手が無い——受け付けると、何も確かめていないのに通ったと読める
        print("--bundle は書く生成か --dry-run と一緒にだけ使う（--check・--red-check は Issue の本文を作らない）", file=sys.stderr)
        return 2
    if args.foundation and (args.check or args.red_check):
        # 土台の本文も Issue の本文——作らないモードで受け付けると、何も確かめていないのに通ったと読める（#1347）
        print("--foundation は書く生成か --dry-run と一緒にだけ使う（--check・--red-check は Issue の本文を作らない）", file=sys.stderr)
        return 2
    repo = Path(args.repo)
    writing = not (args.check or args.dry_run or args.red_check)
    if args.upto is not None:
        if not re.fullmatch(r"[1-9][0-9]*", args.upto):
            print("--upto には 1 以上の整数を渡す", file=sys.stderr)
            return 2
        if not (args.check or args.dry_run):
            # 古い版の契約を置くと、作業中の版の Issue が指すものと食い違う
            print("--upto は --check か --dry-run と一緒にだけ使う（書く生成・--red-check は作業中の版に当てる）",
                  file=sys.stderr)
            return 2
        args.upto = int(args.upto)
    if args.in_progress and not args.red_check:
        print("--in-progress は --red-check と一緒にだけ使う（作り直しの経路で Red の状態を見る）", file=sys.stderr)
        return 2
    if not repo.is_dir():
        print(f"{repo}: ディレクトリが無い。判定していない", file=sys.stderr)
        return 2
    try:
        set_root(repo)
    except Unjudged as exc:
        return fail(repo, writing, 2, [str(exc)])
    args.bundle, problem = parse_bundles(args.bundle)
    if problem:
        # 書く生成なら前の本文を消す（2 の決まり）——まとめ方の誤りで止まっても、古い本文を登録させない
        return fail(repo, writing, 2, [problem])
    try:
        return run(repo, args, writing)
    except Exception as exc:  # 予期しない失敗も「作らなかった」(1) と区別し、古い Issue の本文を残さない
        lines = [f"予期しない失敗（{exc.__class__.__name__}: {exc}）。判定していない"]
        if writing:
            try:
                clear_issues(repo)
                lines.append(f"前の Issue の本文（{ISSUES_DIR}/）は消した。"
                             f"{OUT_DIR}/ は一部だけ書かれたかもしれない——--check で確かめる")
            except OSError as again:
                lines.append(f"前の Issue の本文（{ISSUES_DIR}/）を消せなかった（{again}）——登録しないこと")
        for line in lines:
            print(line, file=sys.stderr)
        return 2


def fail(repo: Path, writing: bool, code: int, lines: list[str]) -> int:
    if writing:
        clear_issues(repo)
        lines = lines + [f"前の Issue の本文（{ISSUES_DIR}/）は消した"]
    for line in lines:
        print(line, file=sys.stderr)
    return code


def run(repo: Path, args, writing: bool) -> int:
    if args.foundation:
        # 一から作る案件の土台は最初の版で作る（#1347）——v2 以降は v1 の土台の上に足す。`load` の関門（条件 1・基盤要件・画面）より先に、
        # 版の数だけで見る（引数の誤りを関門の 1 に隠さない）。版を数えられなければ、`load` が判定していないと言う
        try:
            found = versions.find_versions(repo / DOCS, []) if (repo / DOCS).is_dir() else []
        except versions.Unreadable:
            found = []
        number = args.upto if args.upto is not None else len(found)
        if found and number != 1:
            return fail(repo, writing, 2, [f"--foundation は v1 でだけ使う（一から作る案件の最初の版。いまは v{number}）。判定していない"])
    try:
        code, lines, loaded = load(repo, args.upto, args.provisional)
    except Unjudged as exc:
        code, lines = 2, [str(exc)]
    if code:
        return fail(repo, writing, code, lines)
    if not (args.check or args.red_check):
        # デザインの正本の参照（#1156）——本文を作るモードだけ
        code, lines = check_design(repo, loaded)
        if code:
            return fail(repo, writing, code, lines)
    for line in loaded.notes:
        # 止めずに知らせる（生成器の無い言語で作らなかったもの。#2015・デザインの正本）
        print(line, file=sys.stderr)
    if loaded.generator is None and (args.red_check or args.foundation):
        # 生成器の無い言語（#2015）——Red テストが無いので Red の状態を判定できず、土台の本文は Red テストを前提にする
        return fail(repo, writing, 2, [("--red-check は Red テストを走らせる" if args.red_check else "--foundation の土台の本文は Red テストを前提にする")
                                       + f"——基盤要件の言語 {loaded.language!r} の生成器が無く、Red テストを作らない。判定していない"])
    passed = ""
    if not (args.check or args.red_check) and args.upto is None:
        # 仕様レビューの記録（#1044）——本文を作るモードだけ。`--check`・`--red-check` は本文を作らず（別リポジトリの CI が `--check` を当てる）、
        # `--upto` は前の版の時点を見る（システム設計書の関門と同じ）
        code, lines = review_gate(repo, loaded.number, loaded.fingerprint)
        if code:
            return fail(repo, writing, code, lines)
        passed = lines[0]
        for line in lines[1:]:
            # 止めずに知らせる（指紋の無い `抜けた` の行。#1707）
            print(line, file=sys.stderr)
        # 外部の profile の関門（#1457。`profile-gate.py` の docstring を正とする）——本文を作るモードの作業中の版だけ。
        # 新しい版が出たかは clone のタグで決まるので、別リポジトリの CI が当てる `--check` には当てない
        code, lines = profiles.check(repo / DOCS, None, None, repo)
        if code:
            return fail(repo, writing, 1 if code == profiles.EXIT_FAIL else 2, [line.replace(str(repo / DOCS), DOCS) for line in lines] + [
                "関門（外部の profile。profile-gate.py）を通らない。生成しない"])
        for line in lines:
            print(line, file=sys.stderr)

    # 仕様のテストケースの取りこぼし（#1562）——作業中の版の全体を見るときは、どのモードでも止める（`--check` は `scaffold/` が新しくても）。
    # `--upto` で前の版の時点を見るときは止めない——前の版は凍結していれば直せず、#1562 より前の中間表現は `excluded` を知らない。
    # `--check` は下の枝で `scaffold/` の古さも併せて出してから止める（取りこぼしだけで止まったのかを、出力から見分けられるように）
    uncovered = loaded.uncovered if loaded.current else []
    if uncovered and not args.check:
        return fail(repo, writing, 1, loaded.coverage + uncovered + [UNCOVERED_STOP])

    mock_missing: list[str] = []
    if loaded.screens:
        # 生成したモック（#1099）——書く生成は screen-spec の生成器で作る（失敗したら何も書かない）。`--check`・`--red-check` は生成し直さず、
        # 置いてある写しを使う（無ければ古い）。`--dry-run` は作らない（何も書かない）
        if writing:
            code, lines = build_mock(repo, loaded)
            if code:
                return fail(repo, writing, code, lines)
        elif args.check or args.red_check:
            loaded.mock = placed_mock(repo / OUT_DIR)
            if loaded.mock is None:
                mock_missing = [f"{OUT_DIR}/{REFS_DIR}/{MOCK_COPY}: 無い（生成したモックの写し。画面の表が機能を挙げる画面がある——書く生成で作る）"]
    contract = render_contract(loaded)
    features = len(loaded.ir["features"])
    cases = sum(len(all_cases(f)) for f in loaded.ir["features"])  # 決定表のケース（#1898）も Red テストなので数える
    if args.check:
        problems = mock_missing + stale(repo / OUT_DIR, contract, loaded.generator is None, loaded.generator)
        for line in (loaded.coverage + uncovered if uncovered else []) + problems:
            print(line, file=sys.stderr)
        if problems:
            print(f"{OUT_DIR}/ が古い（{len(problems)} 件）。scaffold.py で作り直す", file=sys.stderr)
        if uncovered:
            print(UNCOVERED_STOP, file=sys.stderr)
        if problems or uncovered:
            return 1
        print(f"{OUT_DIR}/ は新しい（v{loaded.number} まで・機能 {features} 件・ケース {cases} 件）")
        return 0

    try:
        code, lines, changes, before = classify(loaded)
    except Unjudged as exc:
        code, lines = 2, [str(exc)]
    if code:
        return fail(repo, writing, code, lines)
    for line in lines:
        # 止めずに知らせること（凍結した前の版を信じなかった。#357・呼ぶ機能が変わっていない。#609）
        print(line)
    if args.red_check:
        problems = mock_missing + stale(repo / OUT_DIR, contract, loaded.generator is None, loaded.generator)
        if problems:
            for line in problems:
                print(line, file=sys.stderr)
            print(f"{OUT_DIR}/ が古い（{len(problems)} 件）。作り直してから Red の状態を見る", file=sys.stderr)
            return 1
        return red_check(repo, loaded, changes, before, args.in_progress)
    for line in loaded.coverage:
        # 仕様のテストケースの内訳（#1301）——止めずに知らせる
        print(line)
    groups, problems = group_changes(changes, args.bundle)
    if problems:
        # 引数の誤り（2）——まとめ方は中間表現ではなく引数が決める（#876）
        return fail(repo, writing, 2, problems + ["--bundle のまとめ方が使えない。生成しない（判定していない）"])
    code, problems = dependency_problems(groups, changes, bool(args.bundle))
    if code == 2:
        return fail(repo, writing, 2, problems + ["--bundle のまとめ方が使えない。生成しない（判定していない）"])
    if code:
        # 中間表現の機能どうしの循環（1。#1347）——登録の前に止める
        return fail(repo, writing, 1, problems + ["依存が循環する。生成しない"])
    base, unrecorded = base_commit(repo)
    bodies = feature_bodies(changes, loaded, contract, before, base)
    issues = render_issues(changes, groups, bodies, loaded, contract, before, args.foundation)
    partners = render_partners(loaded, before, base)
    issues.update(partners)  # 連携先のリポジトリの Issue（#1979）——`partner_issues` が無ければ空で、前と同じバイト
    marked = sorted(fid for fid, body in bodies.items() if PROVISIONAL_LINE in body)
    if marked:
        # 止めない（#875）——`--provisional` で通した仮回答に依存する本文を名指しする
        print(f"仮回答（{qa.PROVISIONAL}）に依存する本文 {len(marked)} 件（{'・'.join(marked)}）——本文の `## 仕様` の"
              f" `{PROVISIONAL_LINE.strip()}` の行と、受入基準の表の `{PROVISIONAL_CELL}` で印を付けた。"
              "利用者が確かめたら rebuild-scope.py で作り直す範囲を引く")
    unaffected = sorted((no for no in unaffecting(loaded.ir) if no in loaded.answered and qa.is_provisional(loaded.answered[no])), key=qa.number_order)
    if unaffected:
        # 止めない（#1984）——Issue に効かないと決めた暫定の行を名指しする（どの本文にも印を付けていない）
        print(f"Issue に効かない暫定の行 {len(unaffected)} 件（{'・'.join(unaffected)}）——中間表現の {UNAFFECTING} に挙げた"
              f"（理由は中間表現）。どの本文にも仮回答の印を付けていない")
    if unrecorded:
        # 止めない（#874）——本文の `## 仕様` に「記録していない」と書き、ここでも知らせる
        print(f"基準コミットを{BASE_UNRECORDED}（{unrecorded}）——本文の `## 仕様` にそう書く")
    counted = "・".join(f"{kind} {sum(1 for c in changes if c.kind == kind)}" for kind in (ADD, MODIFY, REMOVE))
    summary = (f"機能 {features} 件・ケース {cases} 件。Issue の本文 {len(changes)} 件（{counted}）。"
               f"v{loaded.number - 1} から変わっていない機能の本文は作らない" if loaded.number > 1 and before.trusted else
               f"機能 {features} 件・ケース {cases} 件。Issue の本文 {len(changes)} 件（{counted}）")
    if len(groups) != len(changes):
        # 件数は機能の変化で数える（既定と同じ）。まとめたなら、Issue にする本文の数を足して言う（#876）
        merged_groups = [g for g in groups if len(g) > 1]
        summary += (f"。--bundle で {sum(len(g) for g in merged_groups)} 件の機能を {len(merged_groups)} 件の本文にまとめ、"
                    f"登録する本文は {len(groups)} 件")
    if partners:
        # 連携先のリポジトリの Issue（#1979）——件数は機能の変化とは別に数える（登録先が違う）
        entries = json.loads(partners[PARTNERS_INDEX])
        by_repo = {}
        for entry in entries:
            by_repo.setdefault(entry["repo"], []).append(entry)
        summary += ("。連携先の Issue の本文 " + f"{len(entries)} 件（" + "・".join(f"{repo} {len(found)} 件" for repo, found in sorted(by_repo.items()))
                    + "）——登録先は開発のリポジトリではなく項目の repo")
        held_partners = sorted(f"{e['feature']}@{e['partner']}" for e in entries if e.get("provisional"))
        if held_partners:
            # 止めない——ただし連携先は合意の相手なので、登録の前に利用者に確かめる（`scaffold` の `SKILL.md` の手順 6）
            print(f"仮回答（{qa.PROVISIONAL}）に依存する連携先の本文 {len(held_partners)} 件（{'・'.join(held_partners)}）——"
                  "連携先は合意の相手なので、登録の前に利用者に確かめる（`partners.json` の `provisional`）")
    if args.foundation:
        # 土台の本文（#1347）——件数は機能の変化で数えたまま、足した 1 件を言う
        summary += f"。--foundation で土台の本文 1 件（{FOUNDATION_FILE}）を足し、ほかの本文はどれもそれに依存する"
    if args.dry_run:
        print(passed)
        print(f"作れる（{summary}）。何も書いていない")
        for line in infra_lines(loaded, bodies):
            print(line)
        return 0
    write(repo, contract, issues, loaded.generator is None,
          drop_pycache=loaded.generator is not PYTHON)
    print(f"作った: {OUT_DIR}/ と {ISSUES_DIR}/（{summary}）")
    for line in infra_lines(loaded, bodies):
        # 決まった基盤要件の受け渡し（#950）と暫定の行の名指し（#1998）——開発のリポジトリの `CLAUDE.md` に写すのは利用者
        print(line)
    entries = proposal_changes(changes)
    print(f"課題一覧（案）: {ISSUES_DIR}/{PROPOSALS}（案 {len(entries)} 件・未決定事項 "
          f"{sum(len(undecided(c.feature)) for c in entries)} 件）——scaffold は案を登録しない。"
          "未決定事項のある案は、登録の前に spec-review に戻す")
    print(f"{passed}——条件 2〜5 は記録を読んだだけで、判定し直していない")
    return 0


def build_mock(repo: Path, loaded: Loaded) -> tuple[int, list[str]]:
    """生成したモックを作る（#1099）——screen-spec を画面の関門と同じ見つけ方で探し、その `build-mock.py` を子のプロセスで呼んで
    （同じ spec-loop の決まりで重ねさせる）、`<正本>/build/mock/v<n>/index.html` を `loaded.mock` に読む。(終了コード, 止めるときの行)。

    **失敗したら止める**——生成器の 1（決まりに反する）は 1、ほか（2・4・知らない終了コード・起動できない・出力が無い）は 2。
    spec-loop は screen-spec を読み込まない（画面の関門と同じ）。"""
    docs = repo / DOCS
    try:
        root = screens.find_screen_spec(None, docs)
    except screens.NotFound as exc:
        return 2, [f"生成したモックを作れない: {exc}", "参考資料のモックを作れない。生成しない（判定していない）"]
    command = [sys.executable, str(root / MOCK_SCRIPT), str(docs), "--upto", str(loaded.number), "--spec-loop", str(PLUGIN_ROOT)]
    try:
        proc = subprocess.run(command, capture_output=True, text=True, check=False, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    except OSError as exc:
        return 2, [f"screen-spec の {MOCK_SCRIPT} を起動できない（{exc}）", "参考資料のモックを作れない。生成しない（判定していない）"]
    shown = [f"screen-spec: {line}" for line in (proc.stdout + proc.stderr).splitlines()]
    if proc.returncode != 0:
        return (1 if proc.returncode == 1 else 2), shown + [
            f"screen-spec の {MOCK_SCRIPT} の終了コード: {proc.returncode}（{root}）",
            "参考資料のモック（画面の表から生成する）を作れない。生成しない" + ("" if proc.returncode == 1 else "（判定していない）")]
    out = repo / MOCK_OUT.format(loaded.number)
    try:
        loaded.mock = out.read_bytes()
    except OSError as exc:
        return 2, shown + [f"{MOCK_OUT.format(loaded.number)}: 生成器が 0 で終わったのに読めない（{exc}）。生成しない（判定していない）"]
    return 0, []


def placed_mock(out: Path) -> bytes | None:
    """置いてある生成したモックの写し（#1099）——生成の印を持つ目録に載っていれば、そのバイト。無ければ None。"""
    if f"{REFS_DIR}/{MOCK_COPY}" not in generated_refs(out):
        return None
    try:
        return (out / REFS_DIR / MOCK_COPY).read_bytes()
    except OSError:
        return None


def review_gate(repo: Path, number: int, current: str) -> tuple[int, list[str]]:
    """作業中の版の仕様レビューの記録（`spec-review/v<n>.csv`）の最後の実行の行が `抜けた` か（#1044）と、
    その行の入力の指紋がいまの指紋 `current` と同じか（#1707）。(終了コード, 行)——0 のとき、2 行目からは止めずに知らせる行。"""
    rel = f"{REVIEW_DIR}/v{number}.csv"
    path = repo / rel
    if not path.exists():
        return 1, [f"{rel}: 仕様レビューの記録が無い——v{number} で spec-review を回していない（抜けていない）。生成しない（/spec-loop:spec-review）"]
    try:
        last = review.last_run(path)
    except review.Unreadable as exc:
        return 2, [f"{exc}。仕様レビューを抜けたかを読めない。生成しない（判定していない）"]
    if last is None:
        return 1, [f"{rel}: 実行の行（結果が {'／'.join(review.findings.RUN_RESULTS)}）が無い——抜けていない。生成しない（/spec-loop:spec-review）"]
    if last["結果"] != review.PASSED:
        return 1, [f"{rel}: 最後の実行の行（回 {last['回']}）が {last['結果']}——仕様レビューを抜けていない。生成しない（/spec-loop:spec-review）"]
    passed = f"仕様レビューの記録: {rel} の最後の実行の行（回 {last['回']}）が {review.PASSED}"
    try:
        recorded = review.run_fingerprint(path, last["回"])
    except review.Unreadable as exc:
        return 2, [f"{exc}。入力の指紋を読めない。生成しない（判定していない）"]
    if recorded in (None, "", review.NO_FINGERPRINT):
        return 0, [passed, f"{rel}: 最後の実行の行（回 {last['回']}）に{review.FINGERPRINT_COLUMN}が無い——抜けた後に requirements/・shared/ が"
                           "変わったかを確かめていない（#1707 より前の記録）。次に /spec-loop:spec-review を回すと残る（references/spec-exit.md の「抜けた後の変更」）"]
    if not review.FINGERPRINT_FORM.match(recorded):
        return 2, [f"{rel}: 最後の実行の行（回 {last['回']}）の{review.FINGERPRINT_COLUMN} {recorded!r} が sha256:<64 桁の 16 進> でない。"
                   "抜けた後の変更を判定できない。生成しない（判定していない）"]
    if recorded != current:
        return 1, [f"{rel}: 最後の実行の行（回 {last['回']}）が {review.PASSED} の後に、requirements/・shared/（重ね合わせた全体。図の書き出しを除く）が変わった"
                   f"——{review.FINGERPRINT_COLUMN}が記録 {recorded} ／いま {current}。仕様レビューを通っていない変更がある。生成しない"
                   "（/spec-loop:spec-review をもう 1 回回す。references/spec-exit.md の「抜けた後の変更」）"]
    return 0, [passed + f"（{review.FINGERPRINT_COLUMN}もいまと同じ）"]


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）。トレースバックの 1（違反）に化けさせない（#286）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
