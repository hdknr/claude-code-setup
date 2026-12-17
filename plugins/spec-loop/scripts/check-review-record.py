#!/usr/bin/env python3
"""仕様レビューの記録（`spec-review/v<n>.csv` と `spec-review/v<n>-findings.csv`）から、抜ける条件 2・3 と実行の上限（#1044）と、
条件 5 のうち内部の Q&A 表の行の確かめ（#1155）を数え直す。

usage:
    python3 check-review-record.py conditions <spec-review/v<n>-findings.csv> [--run <回>]
    python3 check-review-record.py internal <spec-review/v<n>-findings.csv> --docs <正本の docs> [--run <回>]
    python3 check-review-record.py targets <spec-review/v<n>-findings.csv> --docs <正本の docs>
    python3 check-review-record.py limit <spec-review/v<n>.csv> [--limit <N>]
    python3 check-review-record.py scope <spec-review/v<n>.csv>
    python3 check-review-record.py scale <spec-review/v<n>.csv>
    python3 check-review-record.py fingerprint --docs <正本の docs>

**決まりの正は `references/spec-exit.md` の「指摘の重さ」と「実行の上限と記録」である**（このプラグインの中にある）。
指摘の表の列と値・実行の記録の読み方は同梱の `check-findings-csv.py` のもの（読み込んで使う——写さない）。
`scaffold.py` は記録の表の最後の実行の行をここの `last_run` で、その行の入力の指紋を `run_fingerprint` で読み、いまの指紋をここの `fingerprint` で出す（写さない。#1707）。
`internal` の版の差分は同梱の `diff-versions.py` の `compare`、重ねた全体は `merge-versions.py` の `merge`、内部の層の番号は `check-qa-csv.py` の
`is_internal_number` で決める（読み込んで使う——写さない）。**内部の行の印（`（内部の行: <No>・指紋 <指紋>）`・指紋の無い `（内部の行: <No>）`）は spec-exit.md の「指摘の表」の写しで、
このリポジトリの `scripts/test-check-review-record.py` が突き合わせる。**

## なぜ在るのか（#1044）

抜ける条件 2・3 は Red Team（モデル）の判定がそのまま条件になり、上限もモデルが記録の表を読んで数えていた。
**記録は機械で読める表なので、数え直せる分は機械で数え直す**——判定役の書き写しと食い違ったら、厳しいほうを取る（spec-review の手順 6）。

## `conditions` — 条件 2・3（と狭いパスの効く重さ）を数え直す

指摘の表を同梱の `check-findings-csv.py` の検査に当て（違反があれば判定していない——2）、`--run` の回（省けば、実行の記録の最後の実行の行）の行を見る:

- **最後のレビュー**: その回に `2回目` の行があるか、`1回目` の行に振り分けが `仕様を直す`・`範囲の外として記録する`・`内部の Q&A 表に記録する` の行があれば 2 回目
  （spec-review の手順 5 が 2 回目を回す条件——内部の Q&A 表に記録した行は、その回に決めて仕様に反映すれば 2 回目が回り、反映していなければ条件 1 が止める。
  2 回目の行が 0 件なら、2 回目は指摘なし）。そうでなければ 1 回目。
- **数える行**: 最後のレビューの `red-team` の行と、`狭いパス` の行（役を問わない——spec-exit.md の「2 回目のあとの直し」の 3 つ目）のうち、
  **重さが `判断が要る`・`結果が割れる`** で、**振り分けが `退ける` でない**もの（退けた指摘は誤り。`確かめられない` の行は判定役の重さのまま数える）。
  **2 回目の `仕様を直す` の行で `結果` が `次の回` でないもの（その回の 2 回目のあとで直した）は数えない**（重さが `判断が要る` の行は除く——解消済みにはならない）——spec-exit.md の「2 回目の `満たさない` を
  解消済みに置き換えてよい」の道で、直しは狭いパスが確かめる（2 パス目の CR2-1）。
- **確かめの行は 2 回目を回したことに数えない**（#1155）——`domain-checker` の行で、振り分けが `内部の Q&A 表に記録する`、`指摘` に内部の行の印
  （`（内部の行: <No>）`。コロンは全角でもよい）がある行は、Domain Checker が内部の表の行を確かめて内部のまま置いた記録で、仕様を直していない
  （spec-review の手順 5 は 2 回目を回さない）。数えると、2 回目の行が 0 件の回に 1 回目の Red Team の効く重さを数え落とす。
  **印を引いただけのほかの行**（Red Team の直し・書き手が仕様に移した行）は今までどおり数える。
- 1 件でもあれば `満たさない`（1）。数えた行を全部出す。

## `internal` — 条件 5 のうち、内部の Q&A 表の行を判定役が確かめたか（#1155）

指摘の表を `conditions` と同じく検査に当て、`--run` の回（省けば最後の実行の行）を見る。版は指摘の表の名前（`v<n>-findings.csv`）の `<n>`:

- **確かめる行**: その版で足した・変えた内部の層の行（`diff-versions.py` の `Q&A（内部）` の `追加`・`変更`。v1 は全部が追加）。
  **前の版から変わらない行は求めない**——その版の spec-review が確かめている（spec-exit.md の条件 5）。
- **確かめた行**: その回の `domain-checker` の行で、`確かめたか` が `確かめた`、`指摘` に印 `（内部の行: <No>）` があるもの（どのレビューでもよい。印の指紋は見ない）。
- **前の回の確かめを持ち越す行（#1884）**: 実行の記録で数える回より前の回のうち、その行の印のある `domain-checker` の行を持つ最後の回で、その回のその行の印の行が全部
  `確かめた`・`内部の Q&A 表に記録する`・`補い` で、印の指紋（`・指紋 <16 進の 12 桁>`）がいまの行の指紋（`row_fingerprint`。重ねた全体の行の全部の列から作る）と同じもの。
  数える回に確かめた行が無くても、確かめた行と同じに数え、`持ち越した: <No> は回 <k> に同じ指紋…` と名指しする。**同じ回の段では持ち越さない**（段ごとの確かめが割れを見せる——#1248）。
  **数える回にその行の印のある `domain-checker` の行が 1 つでもあれば持ち越さない**——今の回の判定（`確かめられない` を含む）に従う。
  **どの内部の行の判定かを読めない `domain-checker` の行**（印に似た書き方——半角の括弧・`内部行`・コロンの抜け・開き括弧の抜け（開き括弧が無ければコロンまで要る）——があるのに番号を取れない行と、番号を取れない `確かめられない` の行）が
  数える回にあれば何も持ち越さず、前の回にあればその回とそれより前の回の確かめを持ち越さない（確かめ直しの側に倒す）。
- 確かめる行のうち、確かめた行も持ち越す確かめも無いものが 1 つでもあれば `満たさない`（1）。
- **確かめた行の振り分けが `共有の Q&A 表に起票する` なのに、その番号が重ねた全体の内部の表に残っていれば `満たさない`（1）**——
  利用者に見える結果が変わると決めた判断を、内部の表に置いたまま抜けない（移し方は `references/qa-csv.md` の「層を移す」）。
- 確かめる行が 0 件なら 0（その旨を出す）。
- **判定を読めない行の名指し（#1248）**: 確かめた行の重さが `-` だと判定（`補い`＝変わらない・`判断が要る`＝変わる）が読めず、割れも見えない。
  `実装に渡す`・`範囲の外として記録する` に振ると重さは `-`（`check-findings-csv.py` の決まり）になり、書き手が重さを `-` のまま振り分けだけ変えた行（`内部の Q&A 表に記録する`・`退ける`）も同じ。重さが `-` の行を `読めない: <No> …` と名指しする（終了コードは変えない。内部の行はその 2 区分に振らない決まり——spec-exit.md）。
- **割れた行の名指し（#1248）**: 同じ回の中で、同じ内部の行の確かめた行の判定が段（`1回目`・`2回目`・`狭いパス`）ごとに食い違ったら、`割れた: <No> …` を出力に足す。
  判定は `重さ` で読む（`補い`＝変わらない・`判断が要る`／`結果が割れる`＝変わる。書き手が判定を退けても重さを書き換えない決まり——spec-exit.md）。**終了コードには数えない**——
  割れたのが、書き手が段の間で行を直したからか、判定役の判断のぶれか、照合先の不足（事実を確かめられなかった）かは、表からは分からない。
  数えると、正当な直しの後の判定替えも止める。割れた行をどう扱うか（退けるなら、どの段の判定をどの根拠で退けたかを `結果` に書く）は
  `references/spec-exit.md` の「内部の表の行を確かめる」。

## `targets` — Domain Checker に渡す内部の行と印を出す（#1884）

`internal` と同じ確かめる行（作業中の版で足した・変えた内部の行）を、**これから回す回**について 2 つに分けて標準出力に出す:
`確かめる: <No> （内部の行: <No>・指紋 <指紋>）`（Domain Checker に渡す行と、返させる印）と、`持ち越す: <No> —— 回 <k> に同じ指紋…`（前の回の確かめを持ち越す行。渡さない）。
**前の回は実行の記録の全部の実行の行**（これから回す回の実行の行は、まだ記録に無い）。指摘の表が無ければ（その版の最初の回）全部が `確かめる:`。最後の行に件数。
spec-review の手順 3 が Domain Checker に渡す前に呼ぶ（spec-exit.md の「内部の表の行を確かめる」）。

## `limit` — 実行の上限を数える

**数え始め**は `判断` が `続ける` か `範囲を決め直す` の最後の `利用者の判断` の行の後（無ければ表の最初）。そこから後の実行の行
（`結果` が `抜けた`／`抜けていない`）で、`条件2〜4` が `満たさない` か `判定できなかった` の行を数え、**N 行（既定 3）以上なら上限（3）**。
**最後の `利用者の判断` の行が `止める` なら、数えずに上限（3）**。表が無ければ実行 0 回（0）。数えた行の `機能` も出す（すべて `-` ならそう言う）。
N は正本の `CLAUDE.md` で変えてよい（spec-exit.md）——このスクリプトは `CLAUDE.md` を読まず、spec-review が `--limit` で渡す。

## `scope` — 上限のところで、同じ機能が続いて満たさないかを数える（#1960）

`limit` が上限（3）を返したあとに、autopilot が `続ける` を選ぶ前に呼ぶ（利用者に訊く回は、訊く材料に出す）。**数え始めの後の（`limit` が数える窓の）`満たさない`・`判定できなかった` の実行の行**の `機能` の列を `;` で分け（`-` は数えない）、
次のどれかに当たる機能を `重なる機能` として名指して **1**:

- **この窓の 2 行以上に出る**（同じ機能が繰り返し満たさない）
- **前の窓にも出る**——前の窓は、1 つ前の `続ける`・`範囲を決め直す` の後から、最後のその判断の前までの行（最後の判断が 1 つしか無ければ、表の最初から）。**最後の判断が `続ける` のときだけ**数える——前の上限のとき `続ける` を選んだのに、同じ機能で満たさない回が続いている。
  最後の判断が `範囲を決め直す` なら、利用者がその機能の範囲を決め直したので、前の窓の機能とは重ねない（この窓の 2 行以上は数える）

当たる機能が無ければ 0。**終了コードの 3 は返さない**（上限は `limit` が決める）。表が無ければ重なりは無い（0）。決まりの原本は spec-exit.md の「上限」の「範囲が動かないまま上限に当たったとき」。

## `scale` — 仕様の規模の比を出す（#1960）

最後の 2 つの実行の行（`結果` が `抜けた`／`抜けていない`）の `仕様の行 ÷ 要求の行` と `テストケース ÷ 決定表の行` を出し、**どちらかが前の回より大きければ**
「範囲を減らす判断が要るかもしれない」の行を足す（利用者への報告に出すだけ——**引き金ではなく、絶対の閾値も置かない**。spec-exit.md の「仕様の規模」。引き金は今までどおり 2 回の比べで、`仕様の行` は参考のまま）。
分母が 0 か数でない行・前の回が無いときは、その比を「比べられない」と書く。**終了コードは出せば 0**（表が無いときも 0）。

## `fingerprint` — 入力の指紋を出す（#1707）

正本の `docs` の版を全部重ねた全体（`merge-versions.py` の `merge`。`scaffold.py` の書く生成と同じ全体）のうち、**見る範囲**——`requirements/` と `shared/` の下のファイルで、
図の書き出し（`UNWATCHED_SUFFIXES`）でないもの——のパスとバイトから指紋（`sha256:` と 64 桁の 16 進）を作り、標準出力に 1 行で出す。
spec-review の手順 6 が、記録の表の実行の行を `抜けた` に書き換えるときに、その行の `入力の指紋` の列に写す。
**`scaffold.py` は最後の `抜けた` の行の指紋といまの指紋を比べ、違えば作らない**——抜けた後に要求・共有の表（画面の表・Q&A 表・基盤要件・決定表）が
変わったのに、仕様レビューを通らないまま開発に渡さないため（#1707）。**`spec/` は見ない**（内部の Q&A 表・中間表現は抜けた後にも正規に書く）。
決まりの原本は spec-exit.md の「記録の表」と「抜けた後の変更」。式（パスとバイトをそれぞれ長さつきで並べる）は `fingerprint` に 1 つだけ置く。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | `conditions`: 数える行が 0 件（条件 2・3 と狭いパスの効く重さを満たす）／`internal`: 確かめる行がすべて確かめてあるか前の回の確かめを持ち越せ、移すと決めた行が内部の表に残らない／`targets`: 対象を出した／`limit`: 上限に達していない／`scope`: 重なる機能が無い／`scale`: 比を出した／`fingerprint`: 指紋を出した |
| 1 | `conditions`: 数える行がある（満たさない）／`internal`: 確かめていない行か、移していない行がある（満たさない）／`scope`: 同じ機能が続いて満たさない（重なる機能がある） |
| 2 | 判定していない——引数の誤り・ファイルが読めない・指摘の表が `check-findings-csv.py` の検査に通らない・実行の行が無い・`--run` の回が実行の行でない・記録の見出しに要る列が無い・`internal`・`targets`・`fingerprint`: `--docs` が無い・正本の版が無い／読めない／重ね合わせが決まりに反する・`targets`: 在る指摘の表が検査に通らない・想定外の例外 |
| 3 | `limit`: 上限に達した（か、最後の利用者の判断が `止める`）——判定役を起動せずに利用者に訊く |

## 何を守り、何を守らないか

守る:

| 守ること | 破る形 |
| --- | --- |
| 最後のレビューの Red Team の効く重さの行が 1 行でもあれば 1 | 判定役が `満たす` と書いた回を、表のとおり満たさないと言えない（Issue の受入基準 1） |
| 狭いパスの効く重さの行は役を問わず数える | 狭いパスの新しい指摘が残ったまま抜けたと読む |
| 1 回目に直した行があれば、最後のレビューは 2 回目と読む | 2 回目で消えた 1 回目の指摘を数えて、抜けた回を満たさないと言う |
| `退ける` の行・`補い` の行・重さが `-` の行は数えない | 誤りと分かった指摘・条件に効かない指摘で止める |
| 指摘の表が検査に通らない・読めないなら 2 | 壊れた表を「行が無い」と読んで 0 にする |
| 実行の行が無い・`--run` が実行の行でないなら 2 | 数える回が決まらないのに 0 にする |
| 記録の表に列の足りない行があれば 2 | その実行の行を数え落として、上限に達したのに 0 にする |
| 数え始めは `続ける`・`範囲を決め直す` の最後の行の後 | 利用者が数え直しを選んだのに、前の行を数え続ける |
| 最後の利用者の判断が `止める` なら上限 | 呼び直しただけで判定役が動き出す |
| `回答待ち`・`満たす` の行は上限に数えない | 利用者の回答待ちを判定役の空回りと数える |
| `scope`: この窓の 2 行以上に出る機能・前の窓にも出る機能を重なると名指して 1。`-` は機能に数えない。窓の外の行・ほかの結果の行は数えない | 同じ機能で満たさない回が続くのに、上限のたびに `続ける` で進む（#1960）／`-` や回答待ちを重なりと数えて止める |
| `scale`: 前の回より大きい比を名指して注意の行を出し、分母が 0・数でない行・前の回が無いときは比べられないと言う（比べずに 0 や例外にしない） | 規模が前の回より増えたのに黙る／分母 0 で例外になり報告が出ない |
| 確かめの行（`domain-checker`・`内部の Q&A 表に記録する`・印）は、2 回目を回したことに数えない。印のほかの行は数える | 確かめの行だけの 1 回目を 2 回目ありと読み、1 回目の Red Team の効く重さを数え落とす／印を引いた直しを 2 回目なしと読み、直した指摘を数える（#1155） |
| 印のコロンは全角でも読む | 全角で書いた確かめの行を、確かめていない・2 回目を回したと読む |
| `internal`: その版で足した・変えた内部の行に、その回の Domain Checker の確かめた行が無ければ 1 | 書き手が判定役に渡し忘れた・判定役が見落とした内部の行が、書き手の自己判定のまま抜ける（#1155） |
| `internal`: `確かめられない` の行・ほかの判定役の行・前の回の行は確かめに数えない | 確かめていない判断を確かめたと読む |
| `internal`: 前の版から変わらない内部の行は求めない | 前の版で確かめた行を毎回確かめ直させる（H1） |
| `internal`・`targets`: 同じ版の前の回に同じ指紋で「変わらない」と確かめた行は持ち越す——その行の最後の前の回の印の行が全部 `確かめた`・`内部の Q&A 表に記録する`・`補い` で指紋が同じときだけ | v1 のあいだ・同じ版で回を重ねるたびに、変わらない内部の行を全部確かめ直させる（#1884）／「変わる」・退けた・割れた・確かめられない・後の回で判定し直した行を、前の判定のまま持ち越す |
| 行の指紋は行の全部の列から作り、どの列の値を変えても・値を別の列へ動かしても変わる（列の名前と値を長さつきで並べる） | 前の回の後に回答・状態・反映先を変えた行を、同じ指紋で持ち越す（#1884） |
| 指紋の無い印・形の崩れた指紋・違う指紋の印は持ち越さない。今の回の確かめは印の指紋に依らず数える | 写し違えた指紋で確かめていない行を持ち越す／古い印の表で今の回の確かめを数え落とす |
| 同じ回の段（`1回目`・`2回目`・`狭いパス`）では持ち越さない（`internal` は数える回より前の回だけ、`targets` は記録に在る回だけを前の回と読む） | 段ごとの確かめが減り、#1248 の割れが見えなくなる |
| `internal`: 数える回にその行の印のある `domain-checker` の行があれば持ち越さない | 今の回に `確かめられない` と返った行を、前の回の確かめのまま満たすと数える |
| 印の `指紋` の欄が崩れていても（`指紋:`・余計な語）・番号と `指紋` の間の区切りが `、`・`,`・空白・無しでも印として読み、欄は厳密に比べる | 崩れた欄・区切りの印で今の回の確かめを落とす・今の回の `確かめられない` の行に前の回の確かめを持ち越す／崩れた欄で持ち越す |
| 指紋の無い印は #1155 の読み方のまま（番号は `）` と空白の手前まで・`・` を含んでよい・`）` の前に空白があれば印と読まない） | 指紋を含まない表で、`conditions`・`internal` の出力が旧と食い違う（#1884 の受入基準 6） |
| `internal`: 数える回の `domain-checker` の行に読めない行（印に似た書き方——半角の括弧・`内部行`・コロンの抜け・開き括弧の抜け（開き括弧が無ければコロンまで要る）——があるのに番号を取れない行・番号を取れない `確かめられない` の行）があれば何も持ち越さず、`持ち越さない:` と名指しする | どの行の判定か分からない今の回の確かめ（`確かめられない` を含む）を見落として持ち越す |
| `internal`・`targets`: 前の回に読めない行があれば、その回とそれより前の回の確かめを持ち越さない | 前の回の読めない行を飛ばして、さらに前の回の確かめを持ち越す |
| 前の回の印の行がいまの内部の表に無くても止まらない（求めないだけ） | 移した・消した行の前の回の印で例外になり、判定していない（2）になる |
| `internal`: 移すと決めた行が内部の表に残れば 1 | 利用者に見える結果が変わる判断が、利用者に見えないまま抜ける |
| `internal`: 重ね合わせが決まりに反する・版が無いなら 2 | 比べられない版を「確かめる行が無い」と読んで 0 にする |
| `internal`: 同じ回の中で段ごとに判定（重さ）が食い違った行を `割れた:` と名指しする（終了コードは変えない） | 段ごとに逆の判定が出た行が、最後の判定だけで決まって、割れたことが誰にも見えない（#1248） |
| `internal`: 確かめた行の重さが `-` なら（`実装に渡す`・`範囲の外として記録する` に振られた行も、重さを `-` のまま振り分けだけ変えた行も）`読めない:` と名指しする | 重さが `-` の行は判定が読めず、段ごとの食い違いが見えなくなる（#1248 の F1） |
| `internal`: `確かめられない` の行・前の回の行・同じ判定の段は割れに数えない | 確かめていない行や回をまたいだ違いを、同じ回の判定の割れと読む |
| `fingerprint`: 見る範囲のどのファイルのパスかバイトを変えても・足しても・消しても指紋が変わる（パスとバイトを長さつきで並べる） | 抜けた後に画面の表・Q&A 表・基盤要件・決定表を変えたのに、scaffold が同じ指紋と読んで作る（#1707） |
| `fingerprint`: `spec/`・見る範囲の外・図の書き出しは指紋に入れない | 抜けた後に正規に書く内部の Q&A 表・中間表現や、同じソースから違うバイトになる図の書き出し直しで scaffold が止まる |
| `fingerprint`: 重ね合わせが決まりに反する・版が無いなら 2 | 重ねられない正本の指紋を出し、記録に写させる |

守らない:

| 守らないもの | なぜ |
| --- | --- |
| **判定役が案を「範囲の外」「実装に渡す」とした行を、範囲の中に振り直した回**（spec-exit.md の条件の表の下） | 指摘の表は判定役の案を残さない。spec-review は判定役の判定と数え直しの両方が `満たす` のときだけ満たすとする |
| **狭いパスが全部の役から返ったか・元の指摘が `解消した` か**（狭いパスの 1・2 つ目） | 指摘の表に残らない。2 回目のあとで直した行は数えないので、その行が解消したかは判定役（狭いパス）の判定だけで決まる |
| **2 回目を回す前に止めた回**で、1 回目に直した行がある | 2 回目は指摘なしと読む。その回の記録は `抜けていない` なので、scaffold は止まる |
| **判定役の書いた重さが正しいか**・行を落とさずに足したか | 判断であり、表の元は会話にしか無い（`check-findings-csv.py` と同じ） |
| **条件 1・4・5** | 条件 1 は `check-spec-exit.py`、条件 4 の TLC のモデルは `check-formal-rerun.py`、条件 5 は振り分けの表——`internal` が見るのは条件 5 のうち内部の行の確かめだけ |
| **`internal`: 判定役の判定（変わる／変わらない）が正しいか** | 判断である。確かめた後に行を書き換えたかは、指紋つきの印なら指紋で見て持ち越さない（#1884）——指紋の無い古い印では見ない（今の回の確かめに数えるだけ） |
| **`internal`・`targets`: 行の判定がほかの行・仕様・照合先に依っていて、それが前の回の後に変わったか** | 指紋は行そのものだけを見る。照合先や仕様が変わって判定が変わりうるときは、書き手が行を変えて問い直す（指紋が変わり確かめ直す） |
| **`targets`: Domain Checker が渡した印をそのまま返したか** | 判定役の出力は会話にある。写し違えた指紋は次の回に持ち越されず、確かめ直しの側に倒れる |
| **`internal`: spec-review を抜けた後に、feasibility・dev-loop が内部の表に足した行** | 抜けた記録は記録の表に残り、scaffold はそれを読むだけ。足した行は次の spec-review の実行で確かめる |
| **`internal`: 書き手が `重さ` を書き換えた行**（判定役の判定と区別できない。書き換えない決まりは spec-exit.md） | 表は判定役の返した重さと書き手の直した重さを区別して残さない。割れが名指しされない（#1248） |
| **`internal`: 割れた行の判定のどちらが正しいか**・書き手が `結果` に退けた根拠を書いたか・割れた原因（行を直した・判定役のぶれ・照合先の不足） | 判断であり、表の行は中身も原因も残さない。名指しは書き手に気づかせるだけで、止めない（#1248） |
| **`internal`: 移した先の共有の表の行があるか**・指し先を直したか | 移し方は `references/qa-csv.md` の「層を移す」。共有の表の行は条件 1 が見る |
| **記録の表の `条件2〜4` の値が判定どおりか** | `limit` は書いた値を数えるだけ |
| **`fingerprint`: 抜けた後の `spec/` の変更**・パスを書かずに画面の表を指した Q&A の `反映先` | `spec/` は spec-review が書く場所で、抜けた後に内部の Q&A 表・中間表現を正規に書く（spec-exit.md の「抜けた後の変更」）。`反映先` は条件 1（`check-spec-exit.py`）が見る |
| **`fingerprint`: 写した指紋が、その回に本当に重ねた全体から出したものか** | 記録は書き手が写す。scaffold はいまの指紋と比べるだけ |

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


findings = _load("check_findings_csv", "check-findings-csv.py")
Unreadable = findings.Unreadable
diff_versions = _load("diff_versions", "diff-versions.py")
merge_versions = diff_versions.merge_versions

# ---- `references/spec-exit.md` の「指摘の重さ」「実行の上限と記録」の写し
EFFECTIVE = ("判断が要る", "結果が割れる")
REJECTED = "退ける"
# spec-review の手順 5 が 2 回目のレビューを回す振り分け（仕様を直した・範囲の文書に足した）。内部の Q&A 表に記録した行は、その回に決めて
# 仕様に反映すれば 2 回目が回る——反映していなければ内部の表に反映していない行が残り、条件 1 が止める（その回は抜けない）
SECOND_TRIGGERS = ("仕様を直す", "範囲の外として記録する", "内部の Q&A 表に記録する")
RED_TEAM = "red-team"
FIRST, SECOND, NARROW = findings.REVIEWS
PASSED = findings.RUN_RESULTS[0]  # `抜けた`（scaffold.py が読む）
COUNTED = ("満たさない", "判定できなかった")
DECISION = "利用者の判断"
RECOUNT = ("続ける", "範囲を決め直す")
KEEP_GOING = RECOUNT[0]
STOP = "止める"
LIMIT = 3
LIMIT_COLUMNS = ("回", "結果", "条件2〜4", "判断", "機能")
# 2 回目の `仕様を直す` の行で、その回は直さなかった印（spec-exit.md の「指摘の表」の `結果`）
NEXT_RUN = "次の回"
DECIDE = EFFECTIVE[0]  # `判断が要る`——直しても解消済みにはならない
FIX = "仕様を直す"
# ---- `references/spec-exit.md` の「指摘の表」の、内部の Q&A 表の行を確かめた印（#1155）の写し
INTERNAL_MARK = re.compile(r"（内部の行\s*[:：]\s*(?:([^）\s・、,，]+)\s*[・、,，]?\s*指紋([^）]*)|([^）\s]+))）")  # コロンは全角でもよい（findings-by-feature.py の機能の印と同じ）。指紋は任意（#1884）
# 指紋つきの印（1 つ目の形）は番号と `指紋` の間の区切り（`・`・`、`・`,`・空白・無し）を緩く読む。指紋の無い印（2 つ目の形）は #1155 の読み方のまま——
# 番号は `）` と空白の手前まで（`・` を含んでよい）で、`）` の前に空白があれば印と読まない（指紋を含まない表の出力を旧と同じに保つ。#1884 の 2 パス目）
# 内部の行の指紋（#1884）: 行の全部の列から作る 16 進の 12 桁（`row_fingerprint`）。印の `指紋` の後ろの欄（前後の空白を外す）がいまの行の指紋と
# 1 文字も違わないときだけ、前の回の確かめを今の回に持ち越す。欄が崩れていても印は印として読む（今の回の確かめは指紋に依らず数える）
# 印に似た書き方（半角の括弧・`の` の抜け・コロンの抜け・開き括弧の抜け）。読めなければ「どの行の判定か分からない」に数える（#1884 の狭いパスと当て直し）。
# 開き括弧が無ければコロンまで要る——括弧もコロンも無い `内部の行` の語は、印ではなく指摘の文面と読む
LOOSE_MARK = re.compile(r"([（(]\s*)?内部\s*の?\s*行(?(1)|\s*[:：])")
KEEP = "内部の Q&A 表に記録する"
DOMAIN_CHECKER = "domain-checker"
MOVE = "共有の Q&A 表に起票する"
SAME = "補い"  # 内部の行の判定が「変わらない」のときの重さ。「変わる」は DECIDE（`判断が要る`）——domain-checker.md の「内部の Q&A 表に置いた判断」

# ---- `references/spec-exit.md` の「記録の表」の `入力の指紋` の列と「抜けた後の変更」の写し（#1707）
FINGERPRINT_COLUMN = "入力の指紋"
WATCHED_DIRS = ("requirements/", "shared/")
UNWATCHED_SUFFIXES = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico")
FINGERPRINT_FORM = re.compile(r"^sha256:[0-9a-f]{64}$")
NO_FINGERPRINT = "-"

EXIT_OK, EXIT_UNMET, EXIT_UNJUDGED, EXIT_LIMIT = 0, 1, 2, 3


def read_runs(path: Path, columns: tuple[str, ...] = ("回", "結果")) -> list[dict[str, str]]:
    """実行の記録の全行（見出しの順）を、`columns` の列だけの辞書で返す。列が欠けた行は飛ばす。"""
    rows = findings.read_csv(path, "実行の記録")
    header = [h.strip() for h in rows[0]]
    missing = [c for c in columns if c not in header]
    if missing:
        raise Unreadable(f"実行の記録の見出しに {'・'.join(missing)} が無い: {path}")
    at = {c: header.index(c) for c in columns}
    short = [n for n, row in enumerate(rows[1:], start=2) if row and len(row) <= max(at.values())]
    if short:
        # 列の欠けた行を飛ばすと、その実行の行を数え落とす（上限が効かない）
        raise Unreadable(f"実行の記録の {'・'.join(map(str, short))} 行目の列が足りない（見出しは {len(header)} 列）: {path}")
    return [{c: row[i].strip() for c, i in at.items()} for row in rows[1:] if len(row) > max(at.values())]


def last_run(path: Path) -> dict[str, str] | None:
    """実行の記録の最後の実行の行（`結果` が `抜けた`／`抜けていない`）。無ければ None。scaffold.py が読み込む。"""
    runs = [r for r in read_runs(path) if r["結果"] in findings.RUN_RESULTS]
    return runs[-1] if runs else None


def watched(rel: str) -> bool:
    """重ねた全体の根からのパス `rel` が、入力の指紋の見る範囲か（`requirements/`・`shared/` の下で、図の書き出しでない）。"""
    return rel.startswith(WATCHED_DIRS) and not rel.lower().endswith(UNWATCHED_SUFFIXES)


def fingerprint(rendered: dict[str, bytes]) -> str:
    """重ねた全体（根からのパス → バイト）の、見る範囲の入力の指紋。scaffold.py も読み込む——式はここに 1 つだけ。

    パスの順に、パスとバイトをそれぞれ 8 バイトの長さを前に付けて並べる——区切りを動かした 2 つの全体が同じ並びにならない。"""
    digest = hashlib.sha256()
    for rel in sorted(r for r in rendered if watched(r)):
        for part in (rel.encode("utf-8"), rendered[rel]):
            digest.update(len(part).to_bytes(8, "big"))
            digest.update(part)
    return "sha256:" + digest.hexdigest()


def run_fingerprint(path: Path, number: str) -> str | None:
    """実行の記録の、`回` が `number` の実行の行の `入力の指紋`（前後の空白を外す）。列が無い・行に列が足りないなら None。"""
    rows = findings.read_csv(path, "実行の記録")
    header = [h.strip() for h in rows[0]]
    if FINGERPRINT_COLUMN not in header or "回" not in header or "結果" not in header:
        return None
    at, no, result = header.index(FINGERPRINT_COLUMN), header.index("回"), header.index("結果")
    value = None
    for row in rows[1:]:
        if len(row) > max(no, result) and row[no].strip() == number and row[result].strip() in findings.RUN_RESULTS:
            value = row[at].strip() if len(row) > at else None
    return value


def docs_fingerprint(docs: Path) -> tuple[int, list[str]]:
    """`fingerprint`: 正本の docs の版を全部重ねた全体の入力の指紋。"""
    try:
        problems, _, _, rendered = merge_versions.merge(docs)
    except merge_versions.Unreadable as e:
        return EXIT_UNJUDGED, [f"指紋を出していない——正本の版を読めない: {e}"]
    if problems:
        return EXIT_UNJUDGED, problems + [f"重ね合わせが決まりに反する（{len(problems)} 件）。指紋を出していない"]
    return EXIT_OK, [fingerprint(rendered)]


def run_cells(table: Path, run: str | None) -> tuple[str | None, list[tuple[int, dict[str, str]]], list[str]]:
    """(数える回, その回の指摘の行（行番号つき）, 判定していない理由)。理由があれば回は None。"""
    code, problems = findings.check(table)
    if code:
        return None, [], problems + [f"指摘の表が check-findings-csv.py の検査に通らない（{len(problems)} 件）。数え直していない"]
    record = findings.runs_path(table)
    runs = [r for r in read_runs(record) if r["結果"] in findings.RUN_RESULTS]
    if not runs:
        return None, [], [f"{record}: 実行の行（結果が {'／'.join(findings.RUN_RESULTS)}）が無い。数え直していない"]
    if run is None:
        run = runs[-1]["回"]
    elif run not in {r["回"] for r in runs}:
        return None, [], [f"{record}: 回 {run} は実行の行でない。数え直していない"]
    cells = table_cells(table)
    return run, [(number, c) for number, c in cells if c["回"] == run], []


def table_cells(table: Path) -> list[tuple[int, dict[str, str]]]:
    """指摘の表の全部の行（行番号つき）。検査は呼び出し元が済ませる。"""
    rows = findings.read_csv(table, "指摘の表")
    return list(enumerate((dict(zip(findings.COLUMNS, (v.strip() for v in r))) for r in rows[1:]), start=2))


def run_order(table: Path) -> list[str]:
    """実行の記録の実行の行の `回`（記録の順）。"""
    return [r["回"] for r in read_runs(findings.runs_path(table)) if r["結果"] in findings.RUN_RESULTS]


def is_confirmation(c: dict[str, str]) -> bool:
    """Domain Checker が内部の行を確かめて、内部のまま置いた行か（印つき・`domain-checker`・振り分けが `内部の Q&A 表に記録する`）。
    仕様を直していないので 2 回目のレビューを回す理由にならない。印を引いただけのほかの行（Red Team の直し・書き手が仕様に移した行）は除く。"""
    return c["判定役"] == DOMAIN_CHECKER and c["振り分け"] == KEEP and internal_number(c) is not None


def internal_number(c: dict[str, str]) -> str | None:
    """`指摘` の内部の行の印が指す番号（無ければ None）。"""
    mark = internal_mark(c)
    return mark[0] if mark else None


def internal_mark(c: dict[str, str]) -> tuple[str, str | None] | None:
    """`指摘` の内部の行の印の (番号, 指紋)。指紋の無い印は (番号, None)。印が無ければ None。"""
    m = INTERNAL_MARK.search(c["指摘"])
    if not m:
        return None
    return (m.group(1), m.group(2).strip()) if m.group(1) is not None else (m.group(3), None)


def unreadable_mark(c: dict[str, str]) -> bool:
    """`domain-checker` の行のうち、どの内部の行の判定かを読めないもの（#1884）: 印に似た書き方（`LOOSE_MARK`）があるのに番号を取れない行と、
    番号を取れない `確かめられない` の行（印を付け忘れた・崩した確かめられなかった行を、内部の行でないと読まない——確かめ直しの側に倒す）。"""
    return (c["判定役"] == DOMAIN_CHECKER and internal_number(c) is None
            and (LOOSE_MARK.search(c["指摘"]) is not None or c["確かめたか"] != findings.CONFIRMED))


def row_fingerprint(row: dict[str, str]) -> str:
    """内部の Q&A 表の行（列の名前 → 値）の指紋（#1884）。列の名前の順に、名前と値をそれぞれ 8 バイトの長さを前に付けて並べた sha256 の先頭 12 桁。
    どの列の値を変えても・値を別の列へ動かしても変わる。式はここに 1 つだけ。"""
    parts = [part for name in sorted(row) for part in (name.encode("utf-8"), (row[name] or "").encode("utf-8"))]
    return hashlib.sha256(b"".join(len(part).to_bytes(8, "big") + part for part in parts)).hexdigest()[:12]


def mark_text(no: str, row: dict[str, str]) -> str:
    """Domain Checker に渡し、指摘の表に写す印（指紋つき）。"""
    return f"（内部の行: {no}・指紋 {row_fingerprint(row)}）"


def carried_checks(cells: list[tuple[int, dict[str, str]]], earlier: list[str], rows: dict[str, dict[str, str]]) -> dict[str, tuple[str, str]]:
    """前の回の確かめを今の回に持ち越せる内部の行 → (その回, 指紋)（#1884）。

    行ごとに、`earlier`（記録の順）のうちその行の印のある `domain-checker` の行を持つ最後の回を見て、その回のその行の印の行が
    **全部** `確かめた`・`内部の Q&A 表に記録する`・`補い` で、印の指紋がいまの行の指紋と同じときだけ持ち越す。
    「変わる」・退けた・移した・割れた・重さ `-`・`確かめられない`・指紋の無い・違う指紋の印は持ち越さない（確かめ直しの側に倒れる）。
    読めない印（`unreadable_mark`）のある回があれば、その回とそれより前の回の確かめは持ち越さない——どの行の判定かが分からない（#1884 の狭いパス）。"""
    last: dict[str, tuple[int, str, list[tuple[dict[str, str], str | None]]]] = {}
    barrier = -1  # 読めない印のある最後の回の位置
    for at, run in enumerate(earlier):
        mine: dict[str, list[tuple[dict[str, str], str | None]]] = {}
        for _, c in cells:
            if c["回"] != run:
                continue
            if unreadable_mark(c):
                barrier = at
            mark = internal_mark(c) if c["判定役"] == DOMAIN_CHECKER else None
            if mark:
                mine.setdefault(mark[0], []).append((c, mark[1]))
        last.update((no, (at, run, marks)) for no, marks in mine.items())
    carried = {}
    for no, (at, run, marks) in last.items():
        if no not in rows or at <= barrier:
            continue
        now = row_fingerprint(rows[no])
        if all(c["確かめたか"] == findings.CONFIRMED and c["振り分け"] == KEEP and c["重さ"] == SAME and fp == now for c, fp in marks):
            carried[no] = (run, now)
    return carried


def conditions(table: Path, run: str | None) -> tuple[int, list[str]]:
    run, mine, problems = run_cells(table, run)
    if run is None:
        return EXIT_UNJUDGED, problems
    second = any(c["レビュー"] == SECOND for _, c in mine) or any(
        c["レビュー"] == FIRST and c["振り分け"] in SECOND_TRIGGERS and not is_confirmation(c) for _, c in mine)
    last = SECOND if second else FIRST
    counted = [(number, c) for number, c in mine
               if c["重さ"] in EFFECTIVE and c["振り分け"] != REJECTED
               and ((c["レビュー"] == last and c["判定役"] == RED_TEAM and not fixed_after_second(c)) or c["レビュー"] == NARROW)]
    seen = f"回 {run}・最後のレビューは {last}（その行 {sum(1 for _, c in mine if c['レビュー'] == last)} 件）"
    if not counted:
        return EXIT_OK, [f"満たす: {seen}——Red Team と狭いパスに、効く重さ（{'・'.join(EFFECTIVE)}）の行が無い"]
    lines = [f"{table}:{number}: {c['レビュー']}・{c['判定役']}・{c['重さ']}・{c['振り分け']}: {c['指摘']}" for number, c in counted]
    return EXIT_UNMET, lines + [f"満たさない: {seen}——効く重さの行が {len(counted)} 件（条件 2・3 か狭いパスの 3 つ目。references/spec-exit.md の「指摘の重さ」）"]


def internal_targets(table: Path, docs: Path, what: str) -> tuple[int, list[str], dict[str, dict[str, str]], list[str]]:
    """(版, 作業中の版で足した・変えた内部の行の番号, 重ねた全体の内部の行, 判定していない理由)。理由があれば版は 0。"""
    match = findings.NAME.match(table.name)
    if not match:
        return 0, [], {}, [f"指摘の表の名前が v<n>-findings.csv でない: {table.name}。{what}"]
    version = int(match.group(1))
    try:
        problems, diff = diff_versions.compare(docs, version)
        if not problems:
            problems, _, whole, _ = merge_versions.merge(docs, version)
    except merge_versions.Unreadable as e:
        return 0, [], {}, [f"正本の版を読めない: {e}。{what}"]
    if problems:
        return 0, [], {}, problems + [f"v{version} の重ね合わせが決まりに反する（{len(problems)} 件）。{what}"]
    targets = [c.key for c in diff.changes[diff_versions.KIND_QA_INTERNAL] if c.status != diff_versions.REMOVED]
    return version, targets, diff_versions.qa_layers(whole)[1], []


def internal(table: Path, docs: Path, run: str | None) -> tuple[int, list[str]]:
    run, mine, problems = run_cells(table, run)
    if run is None:
        return EXIT_UNJUDGED, problems
    version, targets, remaining, problems = internal_targets(table, docs, "数え直していない")
    if problems:
        return EXIT_UNJUDGED, problems
    order = run_order(table)
    carried = carried_checks(table_cells(table), order[:order.index(run)], remaining)
    # 今の回に Domain Checker が印を付けた行は今の回の判定に従う——確かめられなかった行に前の回の確かめを持ち越さない（#1884 の 1 パス目の CR1）
    now_marked = {internal_number(c) for _, c in mine if c["判定役"] == DOMAIN_CHECKER}
    carried = {no: v for no, v in carried.items() if no not in now_marked}
    # 今の回の Domain Checker の行に、どの内部の行の判定かを読めない行（`unreadable_mark`）があれば、何も持ち越さない（#1884 の 2 パス目と狭いパス）
    unreadable = [number for number, c in mine if unreadable_mark(c)]
    dropped = [f"持ち越さない: 回 {run} の Domain Checker の行（{'・'.join(f'{n} 行目' for n in unreadable)}）がどの内部の行の判定かを読めない（印が読めない・印の無い 確かめられない）——"
               f"前の回の確かめ {len(carried)} 件（{'・'.join(sorted(carried))}）を持ち越さず、確かめ直す側に倒す"] if unreadable and carried else []
    if dropped:
        carried = {}
    judged: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for number, c in mine:
        no = internal_number(c)
        if no is not None and c["判定役"] == DOMAIN_CHECKER and c["確かめたか"] == findings.CONFIRMED:
            judged.setdefault(no, []).append((number, c))
    seen = f"回 {run}・v{version} で足した・変えた内部の行 {len(targets)} 件"
    kept = [no for no in targets if no not in judged and no in carried]
    lines = [f"{no}: Domain Checker が確かめた行（印 `（内部の行: {no}）`）が回 {run} の指摘の表に無い" for no in targets if no not in judged and no not in carried]
    carry = [f"持ち越した: {no} は回 {carried[no][0]} に同じ指紋（{carried[no][1]}）で Domain Checker が確かめた（変わらない）——回 {run} では確かめ直していない（#1884）"
             for no in kept]
    lines += [f"{table}:{number}: {no} は {MOVE} に振り分けたのに、重ねた全体の内部の表に残る（references/qa-csv.md の「層を移す」）"
              for no, rows in judged.items() if no in remaining for number, c in rows if c["振り分け"] == MOVE]
    split = split_judgments(judged)  # 名指しするだけで、終了コードには数えない（#1248）
    if lines:
        return EXIT_UNMET, lines + carry + dropped + [f"満たさない: {seen}——確かめていない・移していない行が {len(lines)} 件（条件 5。references/spec-exit.md）"] + split
    if not targets:
        return EXIT_OK, [f"満たす: {seen}——確かめる行が無い"] + split
    if kept:
        return EXIT_OK, carry + [f"満たす: {seen}——すべて Domain Checker が確かめた（回 {run} で {len(targets) - len(kept)} 件・前の回の同じ指紋の確かめを持ち越して {len(kept)} 件）"] + split
    return EXIT_OK, [f"満たす: {seen}——すべて Domain Checker が確かめた"] + split


def targets_of(table: Path, docs: Path) -> tuple[int, list[str]]:
    """`targets`: これから回す回で Domain Checker に渡す内部の行と印（指紋つき）、前の回の確かめを持ち越す行（#1884）。"""
    version, targets, remaining, problems = internal_targets(table, docs, "対象を出していない")
    if problems:
        return EXIT_UNJUDGED, problems
    carried: dict[str, tuple[str, str]] = {}
    if table.exists():
        code, problems = findings.check(table)
        if code:
            return EXIT_UNJUDGED, problems + [f"指摘の表が check-findings-csv.py の検査に通らない（{len(problems)} 件）。対象を出していない"]
        record = findings.runs_path(table)
        carried = carried_checks(table_cells(table), run_order(table) if record.exists() else [], remaining)
    lines = [f"確かめる: {no} {mark_text(no, remaining[no])}" for no in targets if no not in carried]
    lines += [f"持ち越す: {no} —— 回 {carried[no][0]} に同じ指紋（{carried[no][1]}）で確かめた（変わらない）。Domain Checker に渡さない" for no in targets if no in carried]
    kept = sum(1 for no in targets if no in carried)
    lines.append(f"v{version} で足した・変えた内部の行 {len(targets)} 件——確かめる {len(targets) - kept} 件・持ち越す {kept} 件")
    return EXIT_OK, lines


def split_judgments(judged: dict[str, list[tuple[int, dict[str, str]]]]) -> list[str]:
    """同じ回の中で、同じ内部の行の判定（`補い`＝変わらない／`判断が要る`＝変わる）が段（レビュー）ごとに食い違った行を名指しする（#1248）。
    判定は `重さ` で読む——書き手が判定を退けた行も重さは判定役のまま残る（振り分けは `退ける` になる）。終了コードには数えない。"""
    unread = [f"読めない: {no} の確かめた行（{number} 行目・{c['レビュー']}）は {c['振り分け']} に振られ（重さが -）、判定（変わる・変わらない）を読めない。"
              "確かめた内部の行は 実装に渡す・範囲の外として記録する に振らず、重さを 補い・判断が要る のまま書く（references/spec-exit.md の「内部の表の行を確かめる」）"
              for no, rows in sorted(judged.items()) for number, c in rows if c["重さ"] == "-"]
    names = {SAME: "変わらない", **{w: "変わる" for w in EFFECTIVE}}  # `結果が割れる` も「変わる」側（domain-checker.md は迷ったら重いほうと言う）
    lines = []
    for no, rows in sorted(judged.items()):
        verdicts = [(c["レビュー"], names[c["重さ"]], number) for number, c in rows if c["重さ"] in names]
        if len({v for _, v, _ in verdicts}) > 1:
            seen = "・".join(f"{review}={verdict}（{number} 行目）" for review, verdict, number in verdicts)
            lines.append(f"割れた: {no} の判定が同じ回の中で段ごとに食い違う——{seen}。終了コードには数えない。"
                         "書き手が判定を退けるなら、どの段の判定をどの根拠で退けたかを `結果` に書く（references/spec-exit.md の「内部の表の行を確かめる」）")
    return lines + unread


def fixed_after_second(c: dict[str, str]) -> bool:
    """2 回目のあとで直した行か——2 回目の `仕様を直す` で、`結果` が `次の回` でない（その回に直した）。`判断が要る` の行は除く
    （spec-exit.md の「2 回目のあとの直し」——`判断が要る` は起票して条件 1 が止めるので、解消済みにはならない。狭いパスの N1）。

    その直しは狭いパスが確かめる（解消したかは指摘の表に残らない——判定役の側の判定）。数え直しは、狭いパスの新しい効く重さの行を数える。
    """
    return c["レビュー"] == SECOND and c["振り分け"] == FIX and c["結果"] != NEXT_RUN and c["重さ"] != DECIDE


def limit(record: Path, n: int) -> tuple[int, list[str]]:
    if not record.exists():
        return EXIT_OK, [f"{record} が無い——実行 0 回。上限（{n}）まであと {n} 回"]
    rows = read_runs(record, LIMIT_COLUMNS)
    decisions = [i for i, r in enumerate(rows) if r["結果"] == DECISION]
    if decisions and rows[decisions[-1]]["判断"] == STOP:
        return EXIT_LIMIT, [f"上限: 最後の利用者の判断（回 {rows[decisions[-1]]['回']}）が `{STOP}`——数えずに利用者に訊く"]
    start = max((i for i in decisions if rows[i]["判断"] in RECOUNT), default=-1) + 1
    counted = [r for r in rows[start:] if r["結果"] in findings.RUN_RESULTS and r["条件2〜4"] in COUNTED]
    since = f"回 {rows[start]['回']} から" if start < len(rows) else "数え始めの後に行が無い"
    names = [r["機能"] for r in counted]
    features = "すべて `-`（範囲を決め直す は出さない）" if names and all(x == "-" for x in names) else "・".join(names) or "-"
    head = f"数え始め: {since}。満たさない・判定できなかった の実行の行 {len(counted)} 件（回 {'・'.join(r['回'] for r in counted) or '-'}）。機能: {features}"
    if len(counted) >= n:
        return EXIT_LIMIT, [head, f"上限: {len(counted)} 件 ≧ {n}——判定役を起動せず、続ける／範囲を決め直す／止める を利用者に訊く"]
    return EXIT_OK, [head, f"上限（{n}）まであと {n - len(counted)} 回"]


SCALE_COLUMNS = ("回", "結果", "要求の行", "決定表の行", "テストケース", "仕様の行")
# 規模の比（名前, 分子の列, 分母の列）。spec-exit.md の「仕様の規模」の写し
SCALE_RATIOS = (("仕様の行 ÷ 要求の行", "仕様の行", "要求の行"), ("テストケース ÷ 決定表の行", "テストケース", "決定表の行"))
MIGRATION = "記法の移行"
SCALE_NOTICE = "範囲を減らす判断が要るかもしれない"
EXIT_REPEAT = 1


def feature_names(cell: str) -> list[str]:
    """記録の `機能` の列（`;` 区切り）の機能の名前。`-` と空は数えない。"""
    return [x.strip() for x in cell.split(";") if x.strip() and x.strip() != "-"]


def counted_features(rows: list[dict[str, str]]) -> list[list[str]]:
    """`満たさない`・`判定できなかった` の実行の行ごとの機能の名前（1 行の中の重複は 1 つ）。"""
    out = []
    for r in rows:
        if r["結果"] in findings.RUN_RESULTS and r["条件2〜4"] in COUNTED:
            out.append(list(dict.fromkeys(feature_names(r["機能"]))))
    return out


def scope(record: Path) -> tuple[int, list[str]]:
    """上限のところで、同じ機能が続いて満たさないかを数える（#1960）。重なる機能があれば 1。"""
    if not record.is_file():
        return EXIT_OK, [f"{record} が無い——実行 0 回。重なる機能は無い"]
    rows = read_runs(record, LIMIT_COLUMNS)
    cuts = [i for i, r in enumerate(rows) if r["結果"] == DECISION and r["判断"] in RECOUNT]
    start = (cuts[-1] + 1) if cuts else 0
    before = rows[((cuts[-2] + 1) if len(cuts) >= 2 else 0):cuts[-1]] if cuts and rows[cuts[-1]]["判断"] == KEEP_GOING else []
    now_rows = counted_features(rows[start:])
    seen: dict[str, int] = {}
    for names in now_rows:
        for name in names:
            seen[name] = seen.get(name, 0) + 1
    again = [n for n, c in seen.items() if c >= 2]
    earlier = {n for names in counted_features(before) for n in names}
    carried = [n for n in seen if n in earlier]
    repeated = list(dict.fromkeys(again + carried))
    if not repeated:
        return EXIT_OK, ["重なる機能: なし（この窓の機能は 1 回ずつで、前の窓にも出ていない）"]
    reasons = []
    if again:
        reasons.append("この窓の 2 行以上に出る: " + "・".join(again))
    if carried:
        reasons.append("前の窓にも出る: " + "・".join(carried))
    return EXIT_REPEAT, ["重なる機能: " + "・".join(repeated) + "（" + "。".join(reasons) + "）"]


def scale(record: Path) -> tuple[int, list[str]]:
    """最後の 2 つの実行の行の規模の比を出し、前の回より大きければ注意の行を足す（#1960）。報告に出すだけで、終了コードは変えない。"""
    if not record.is_file():
        return EXIT_OK, [f"{record} が無い——実行 0 回。規模の比は無い"]
    every = read_runs(record, SCALE_COLUMNS)
    runs = [r for r in every if r["結果"] in findings.RUN_RESULTS]
    if not runs:
        return EXIT_OK, ["規模: 実行の行が無い——比べられない"]
    # 最後の 2 つの実行の行の間に `記法の移行` の行があれば比べない（数え方が変わった回。spec-exit.md の「仕様の規模」）
    if len(runs) >= 2:
        between = every[every.index(runs[-2]) + 1:every.index(runs[-1])]
        if any(r["結果"] == MIGRATION for r in between):
            return EXIT_OK, [f"規模: 回 {runs[-2]['回']} と回 {runs[-1]['回']} の間に `{MIGRATION}` の行がある——数え方が変わったので比べない（"
                             + "・".join(f"{name} 回 {runs[-1]['回']}: {runs[-1][top]}÷{runs[-1][bottom]}" for name, top, bottom in SCALE_RATIOS) + "）"]
    from fractions import Fraction

    def ratio(r: dict[str, str], top: str, bottom: str) -> Fraction | None:
        if not (re.fullmatch(r"[0-9]+", r[top]) and re.fullmatch(r"[0-9]+", r[bottom])) or int(r[bottom]) == 0:
            return None
        return Fraction(int(r[top]), int(r[bottom]))

    last, before = runs[-1], (runs[-2] if len(runs) >= 2 else None)
    lines, grown = [], []
    for name, top, bottom in SCALE_RATIOS:
        now = ratio(last, top, bottom)
        if now is None:
            lines.append(f"規模: {name} は比べられない（回 {last['回']} の {top}・{bottom} が数でないか、{bottom} が 0）")
            continue
        old = ratio(before, top, bottom) if before else None
        shown = f"回 {last['回']}: {last[top]}÷{last[bottom]} = {float(now):.2f}"
        if before is None:
            lines.append(f"規模: {name} {shown}（前の回が無い）")
        elif old is None:
            lines.append(f"規模: {name} {shown}（前の回 {before['回']} とは比べられない）")
        else:
            lines.append(f"規模: {name} {shown}（前の回 {before['回']}: {before[top]}÷{before[bottom]} = {float(old):.2f}）")
            if now > old:
                grown.append(name)
    if grown:
        lines.append(f"{SCALE_NOTICE}: " + "・".join(grown) + " が前の回より大きい（報告に出す。引き金ではない）")
    return EXIT_OK, lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="仕様レビューの記録から、抜ける条件 2・3 と実行の上限を数え直す")
    sub = parser.add_subparsers(dest="command")
    c = sub.add_parser("conditions")
    c.add_argument("table", type=Path, help="spec-review/v<n>-findings.csv")
    c.add_argument("--run", help="数える回（省けば最後の実行の行）")
    i = sub.add_parser("internal")
    i.add_argument("table", type=Path, help="spec-review/v<n>-findings.csv")
    i.add_argument("--docs", type=Path, required=True, help="正本の docs ディレクトリ（版 v1・v2…を持つ）")
    i.add_argument("--run", help="数える回（省けば最後の実行の行）")
    m = sub.add_parser("limit")
    m.add_argument("record", type=Path, help="spec-review/v<n>.csv")
    m.add_argument("--limit", default=str(LIMIT), help=f"上限の N（既定 {LIMIT}）")
    for name in ("scope", "scale"):
        sub.add_parser(name).add_argument("record", type=Path, help="spec-review/v<n>.csv")
    t = sub.add_parser("targets")
    t.add_argument("table", type=Path, help="spec-review/v<n>-findings.csv（無くてもよい——前の回が無い）")
    t.add_argument("--docs", type=Path, required=True, help="正本の docs ディレクトリ（版 v1・v2…を持つ）")
    f = sub.add_parser("fingerprint")
    f.add_argument("--docs", type=Path, required=True, help="正本の docs ディレクトリ（版 v1・v2…を持つ）")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_UNJUDGED
    try:
        if args.command in ("conditions", "internal"):
            if args.run is not None and not findings.NUMBER.match(args.run):
                print(f"--run は 1 からの番号: {args.run!r}", file=sys.stderr)
                return EXIT_UNJUDGED
            if args.command == "conditions":
                code, lines = conditions(args.table, args.run)
            else:
                code, lines = internal(args.table, args.docs, args.run)
        elif args.command == "limit":
            if not re.fullmatch(r"[1-9][0-9]*", args.limit):
                print(f"--limit は 1 以上の整数: {args.limit!r}", file=sys.stderr)
                return EXIT_UNJUDGED
            if not re.fullmatch(r"v[1-9][0-9]*\.csv", args.record.name):
                print(f"記録の表の名前が v<n>.csv でない: {args.record.name}", file=sys.stderr)
                return EXIT_UNJUDGED
            code, lines = limit(args.record, int(args.limit))
        elif args.command in ("scope", "scale"):
            if not re.fullmatch(r"v[1-9][0-9]*\.csv", args.record.name):
                print(f"記録の表の名前が v<n>.csv でない: {args.record.name}", file=sys.stderr)
                return EXIT_UNJUDGED
            code, lines = (scope if args.command == "scope" else scale)(args.record)
        elif args.command == "fingerprint":
            code, lines = docs_fingerprint(args.docs)
        elif args.command == "targets":
            code, lines = targets_of(args.table, args.docs)
        else:
            parser.print_usage(sys.stderr)
            return EXIT_UNJUDGED
    except Unreadable as e:
        print(f"判定していない: {e}", file=sys.stderr)
        return EXIT_UNJUDGED
    for line in lines:
        print(line, file=sys.stderr if code == EXIT_UNJUDGED else sys.stdout)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）。トレースバックの 1 に化けさせない
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
