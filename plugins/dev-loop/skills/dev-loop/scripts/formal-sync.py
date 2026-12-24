#!/usr/bin/env python3
"""形式検査のモデル（spec-loop の `spec/formal/<対象>/`）と実装を揃えておく——周が触れたモデルを引き、今のコードに当てて走らせ直し、PR の前に記録を見る（#1178）。

usage:
    python3 formal-sync.py touched <周の base の SHA> --spec-loop <dir> [--canon <dir>]
    python3 formal-sync.py drift --spec-loop <dir> [--canon <dir>]
    python3 formal-sync.py rerun <保存したモデルの対象のディレクトリ> --code-model <dir> --spec-loop <dir> [--canon <dir>] [--intended] [--timeout <秒>]
    python3 formal-sync.py check <計画ファイル> <周の base の SHA> [--spec-loop <dir>] [--canon <dir>]

**周の手順の原本は `references/formal-sync.md` である**（このスキルと同じ場所にある）。ここにあるのは、機械で決まる部分の決まりだけ。
cwd は周の worktree（実装のリポジトリ）。`--spec-loop` は spec-loop プラグインの base ディレクトリ（`scripts/check-formal-rerun.py` を持つ）で、
**記録の読み方（`formal-baseline.py` の `read_records`・`parse_mapping`）・TLC の呼び方と判定（`check-formal-rerun.py` の `rerun`）はそこから読み込む——写さない。**
`--canon` は spec-loop の正本の根（既定は実装のリポジトリの根。正本が別のリポジトリなら、その写しの根）——モデルは `<canon>/docs/v<n>/spec/formal/<対象>/README.md`（`docs` は正本のディレクトリの既定の名前——`<canon>/CLAUDE.md` の `正本のディレクトリ: <名前>` の行があればその名前。#1620。読み方は同じ場所の `check-spec-writeback.py` の `canon_dir`。決められなければ 2）
（同じ対象が 2 つ以上の版にあれば番号が最大の版）、TLC の呼び方は `<canon>/CLAUDE.md` の `TLC の呼び方:` の行。

## touched — 周が触れたモデル

記録の `実装の対応`（`` `<行為>` → `<ファイル>::<関数>` ``。ファイルは実装のリポジトリの根からのパス）のファイルが、周の差分
（`git diff --name-only --no-renames <base>`——2 点なので未コミットも入る——と未追跡のファイル）に入るモデルを出す。
**対応は base の時点の記録と今の記録の両方から引く**（正本が同じリポジトリのとき。base の時点にあって今は消えたモデルも数える）——周が対応を付け替える・`未実装` に戻す・2 行を消す・モデルを消すと、再検査を求められずに抜けるため（#1178 の 2 パス目）。対応が `未実装` か行の無いモデルは「対応の無いモデル」として名前だけ出す。
対応のファイルが今の木に無いモデルは「対応が古い」と出す（触れたモデルには数えない——周が消したファイルは差分に入るので触れたに数える）。
触れたモデルのうち、正本の中間表現のトレースのケースが指すものは「記録との照合が要る」と出す（#2129。無ければ何も足さない）。

## drift — 対応を確かめたコミットから HEAD までのずれ（#1897）

**周の差分ではなく、正本の全部のモデルを見る**——dev-loop を通らない変更（hotfix・手で直した PR・別のツール）・周が一度も触れない関数で、
記録の `対応を確かめたコミット` が古いまま `反例なし` が「今のコードの証明」に見え続けるのを拾う。モデルごとに 1 行、次の区分で出す（モデルは `touched` と同じに番号が最大の版の記録）:

- `ずれの候補`——`対応を確かめたコミット` から HEAD までに、`実装の対応` のファイルを変えたコミットがある（`git log --full-history --no-merges <コミット>..HEAD -- <ファイル>`。変えたコミットと変わったファイルを名指す。変えて戻したものも、横の枝で変えて戻してマージしたものも数え、マージのコミットは数えない）。
  **確かめたコミットが HEAD の祖先でなければ**（squash でマージした PR の先端など——`references/formal-sync.md` の手順 5）、コミットをたどれないので**中身で比べ**（`git diff <コミット> HEAD -- <ファイル>`）、違えばずれの候補。
  次の行に `rerun` の呼び方（そのモデルのディレクトリ・渡した `--spec-loop`・`--canon`。パスは `shlex.quote` で囲む）を出す——**確かめ方は `rerun` と同じ決まり**（弱めて通さない・結果の 4 区分）。
- `ずれなし`——変えたコミットが無い（祖先でなければ、中身が同じ）。
- `確かめていない`——**黙って外さない**: 記録に 2 行が無い（#1178 より前のモデル）・対応が `未実装`（実装が入ったかは対応が無いので決まらない）・
  記録の対応の形が違う（片方だけの行・SHA でないコミット（`HEAD`・`main` など）——spec-loop の `formal-baseline.py` の `check_sync`）・確かめたコミットが手元に無い（短い SHA が曖昧なら、そう言う）・
  記録の値が空・HEAD が確かめたコミットより古い（確かめた変更が HEAD に入っていない）・
  対応のファイルが HEAD にも確かめたコミットにも無い（対応が古いか誤り）・記録が読めないか git が失敗した（ほかのモデルの見直しは続ける）。
- `対象外`——本体に TLC のモデルが無い（Alloy など。`rerun` も走らせない。本体の選び方は spec-loop の `check-formal-rerun.py` の `tlc_bodies` を読む）。名前は出すが、見直すモデルに数えない。

最後の行は `見直すモデル: N 件（ずれの候補 a・確かめていない b）`。**何も書かない**（記録の 2 行を進めるのは、走らせ直して `反例なし` を得た後の手順——`references/formal-sync.md`）。

## rerun — 今のコードに当てて走らせ直す

周が書いた**コードのモデル**（保存したモデルのディレクトリを写し、`実装の対応` の行為の定義だけを今のコードがすることに書き直したもの）と、保存したモデルの両方を
`check-formal-rerun.py` の `rerun` で走らせる（本体と陽性対照。一時ディレクトリで走るので、どちらのディレクトリにも書かない）。

**弱めて通さない**——走らせる前に、コードのモデルが保存したモデルと次で同じかを見る。違えば `判定できなかった`:

- 記録の `モデルのファイル`・`陽性対照のファイル` の一覧と、`実装の対応`
- 一覧の `.cfg` と陽性対照のファイル（バイトで）
- 本体の `.tla` の、**対応に挙げた行為の定義のほか**のすべて——行頭から始まる定義（`<名前> ==`・`<名前>(…) ==`・`LOCAL` つき）は名前ごとに本文で、
  定義の外の行（`MODULE` の行・`EXTENDS`・`VARIABLES`・`CONSTANTS`・`ASSUME`・行頭の注釈・`====`）は順に。
  **モジュールの終わり（注釈を除いた本文で、行のどこにあっても最初の 4 個以上の `=` の並び——字下げ・行の途中・後ろに文字が続く形も）より後ろは、文字列のまま比べる**——TLC は読まないので、性質の定義をそこへ動かす形を違いにする（#1178 の 2 パス目）。行為の定義は書き直してよく、新しい定義を足してよい（書き直した行為が使う）。
  保存したモデルの定義を消す・対応に無い定義（性質・`Init`・`Spec`）を変えるのは違い。
  **比べる前に注釈（`(* … *)`・`\\*`）を除く**——注釈で行頭の定義を隠して行頭でない位置に弱めた定義を置く形を、TLC と同じに読むため。
- **対応に挙げても書き直してはならない定義**——本体の `.cfg` が（注釈の外で）名指す名前（`Init`・`Next`・性質など）と、それらの定義がたどって使う定義。
  たどるのは本体の `.tla` 全部をまとめた定義の中で（`EXTENDS` した別のファイルの定義も）、`NEXT`・`SPECIFICATION` からたどるときだけ対応の行為で止める（行為は書き直してよいので）。
  性質（`INVARIANT`・`PROPERTY`）・`INIT`・`CONSTRAINT` などからは行為でも止めない（#1178 の 2 パス目——`Init` が使う補助の定義を書き直して初期状態を空にする形）。
  **`SPECIFICATION Spec` 形の設定では、`Spec` が公平性（`WF_…(…)`・`SF_…(…)`）の外で直に使う定義（`Init`・`Next`）も名指したものとして守る**（同——`Next` を対応に挙げて `UNCHANGED x` に書き直す形）。

**実装が行為を非原子的な段に分けているなら、途中の状態の変数を足してよい（#1895）**——保存したモデルの 1 つの行為（`Reserve`）を、実装の段ごとの行為の選択肢
（`Reserve(u) == ReadFree(u) \\/ WriteBook(u)`）に書き直し、段の間の状態（「読んだが、まだ書いていない」）を足した変数で持つ。2 つの段の間に他の書き手が割り込む実行順が、TLC の状態空間に入る。
足してよいのは次の 3 つの形だけで、ほかは上のとおり違い（`判定できなかった`）:

- **宣言の行**——定義の外の行に、保存したモデルの一覧のどのファイル（`.tla` は注釈を除いて）にも出ない名前だけを宣言する 1 行の `VARIABLE`・`VARIABLES` を足す。保存したモデルの宣言の行を書き換えない。
- **Init の初めの値**——`INIT` が名指す定義（`SPECIFICATION` 形では、`Spec` の本文の最初の `[]` より前に公平性の外で書いた定義。その定義が `[]` を持てば入れ子の `Spec` としてたどる。性質・制約としても名指す定義は除く）の後ろの行に `/\\ <足した変数> = <式>`。
  式はプライムも足した変数も論理の結合子（`/\\`・`\\/`・`=>` など——`=` より結合が弱く、`/\\ seen = {} /\\ owners = {}` はほかの変数の条件を足す連言になる）も使わない。**足した変数ごとにちょうど 1 回**（決めない・2 回決めるのは違い——2 つの値で初期状態を空にする形を通さない）。
- **`UNCHANGED`**——ほかの定義の後ろの行に `/\\ UNCHANGED <足した変数>`（`<<…>>` も。名前は全部足した変数）。対応の行為を（たどって）使う定義（`Next` など）には足せない——
  足した変数を変えないのは、足した変数を使わない行為（書き直していない `Release` など）の側に書く。

**足した変数は、性質と `Init` の判定に効かない**——機械で確かめるのは次の 3 つ: (1) 性質・`CONSTRAINT` などが（たどって）使う定義と、`Init` が使う補助の定義には 1 行も足せない（保存したモデルと同じ本文なので、足した変数の名前は出ない）、
(2) `Init` に足すのは足した変数ごとに 1 つの `=` だけ（保存したモデルの変数の初めの値の選び方は変わらない）、(3) ほかの定義に足すのは `UNCHANGED <足した変数>` だけ（いつでも満たせるので、保存したモデルの変数の動き方を狭めない）。
足した変数を書き直していない行為が変えないと書かなければ、TLC は `not completely specified` で止まる（本物の TLC 2.19 で確かめた——`判定できなかった`）。
**本体の設定が `VIEW`・`ACTION_CONSTRAINT`・時相の性質（`PROPERTY`）を名指すなら、変数を足した写しは `判定できなかった`**——足した変数だけが変わる段を、`VIEW` は前の状態とまとめ、`ACTION_CONSTRAINT` は刈り、保存したモデルの変数の添字の公平性は何も変わらない一歩と読む（設定と Spec は変えられない）。
**Init の定義をほかの定義（書き直さない行為のガードなど）も使うなら、そこに初めの値を書けない**（足した `=` がそのガードにもなるので——初めの値が 0 回になり `判定できなかった`）。

**渡す保存したモデルは、正本の対象の記録（番号が最大の版）そのもの**——別の版・写しを渡すと 2。

**空振りを確かめる（#1896）**——コードのモデルの本体が反例なしでも、**書き直した行為**（`実装の対応` に挙げた行為のうち、注釈を除き空白をつぶした定義が保存したモデルと違うもの。EXTENDS した一覧の `.tla` も）が
到達できる状態で 1 回も起きなければ、性質は自明に成り立つ（ガードが常に偽になる誤り）。陽性対照は保存したモデルを壊した別の `.tla` なので、書き直した行為を通らない。
そこで、コードのモデルの本体ごとに一覧のファイルを一時ディレクトリ（`check-tlc.py` の `owned_dir`・`record_group`。spec-loop の走らせ直しと同じ頭）に写し、
`check-tlc.py` の `for_verdict` の呼び方に `-coverage 1` を足して `run_model` で走らせ（呼び方は写さない）、
出力の最後の `The coverage statistics at` の塊の行為の見出し（`<名前 line …, col … to line …, col … of module …>: <distinct>:<total>`。本物の TLC 2.19 で確かめた形）の total を読む。
数える見出しは (1) 行為を定義したモジュールの行為の名前の見出し（本体が選択肢 `A == (…) \\/ (…)` の行為は、分岐ごとに位置の接尾辞 ` (5 12 5 30)` の付いた見出しに分かれるので全部）と、
(2) 本体の括弧の外の選択肢に名前だけで書いた行為（`Inc == IncA \\/ IncB`。TLC は内側の名前で見出しを出す。見出しの無いものはさらにたどる）の見出しを足したもの。
どちらも無いときだけ、(3) 行為を括弧の外の連言に名前だけで書いた分岐（`Next == (x < 2 /\\ Inc) \\/ Reset` の `<Next … (7 10 7 21)>`。分かれていない見出しはその名前の定義）の見出しを数える——その分岐が起きれば行為も起きている。
見出しと定義は（名前・モジュール）で引き（書き直した行為はそれを定義したモジュールで持つ）、本体ごとの見出しは足し合わせる。**数えた total が 0 でなければ、その行為は起きた**。
コードのモデルで 0 回の行為があれば、保存したモデルにも同じ回を当てる——保存したモデルでは起きるなら `空振り:`、保存したモデルでも 0 回なら周の書き直しではなく保存したモデルの構成で届かない行為として別の説明にする（どちらも `判定できなかった`）。
数える見出しが無い・塊が無い・その回が通らない（時間切れを含む）も `判定できなかった`。
書き直した行為が無い（写したまま）なら走らせない。起きた行為は `空振りでない:` の行で回数を出し、distinct が 0（新しい状態を作らない）なら注記を添える（判定は変えない）。

| 結果 | 条件 | 終了コード |
| --- | --- | --- |
| `反例なし` | 保存したモデルもコードのモデルも `満たす`（本体で反例なし・陽性対照で反例あり） | 0 |
| `反例あり（コードの不具合）` | 保存したモデルが `満たす` で、コードのモデルの本体が反例を出す（既定） | 1 |
| `反例あり（モデルのずれ）` | 同じで、`--intended`（周の Issue が求める意図した変更と周が判断した）を付けた | 1 |
| `判定できなかった` | 弱めた違いがある・保存したモデルが `満たす` でない（基準が壊れている——spec-loop で直す）・コードのモデルが走らない・空振り（陽性対照で反例が出ない、または書き直した行為が 1 回も起きない・起きた回数を読めない——#1896）・TLC の呼び方が無い | 4 |

出力の最後の行が、計画ファイルに写す行（`形式検査の再検査: <対象> <結果>`）である。

## check — PR の前に計画を見る

`touched` と同じに触れたモデルを引き、計画ファイルの行頭（`- `・`* ` を前に置いてよい。コードフェンスの中は数えない——フェンスは開いた印と同じ文字で同じ長さ以上の印で閉じる。`check-spec-writeback.py` の `scan` と同じ読み方）の `形式検査の再検査: <対象> <結果>` を見る。

- **触れたモデルの行が無い・結果が上の 4 つでない・同じ対象の行が 2 本ある**——1
- **`反例あり（コードの不具合）`**——1（コードを直して走らせ直し、行を書き直してから PR を作る）
- **`反例あり（モデルのずれ）` なのに、計画に中身のある `正本に起票する行:` の行と `仕様の振る舞い: 変える` の申告（`references/spec-writeback.md`）がそろわない**——1
- **周の差分が、保存したモデルのファイルを変えた・消した・記録（`README.md`）の `実装の対応`・`対応を確かめたコミット` のほかの行を変えた**——1（モデルは spec-loop で直す。正本が別のリポジトリなら見ない。**触れたモデルが 0 件でも見る**）
- `判定できなかった`——0（PR コメントで渡す。止めないが緑ではない）・`反例なし`——0
- **正本の中間表現（版を重ねた全体）に、この対象を `trace.formal` で指すトレースのケースがあるなら、`トレースの照合: <対象> <結果>` の行も見る**（#2129。`formal-trace.py match` の最後の行）——行が無い・2 本ある・値が違う・`再現できない` は 1、`照らせなかった`（PR コメントで渡す）・`再現できた` は 0。
  **再検査の行とは別に見て、どちらかが止めれば 1**（照らした結果は、再検査の結果を置き換えない）。トレースのケースが無い対象には何も求めず、出力の行も変えない（触れた対象を指すトレースのケースがどの版の `spec_ir.json` にも無ければ、版を重ねもしない）
- モデルが 1 つも無い——何も求めずに 0（`--spec-loop` も要らない）

## 終了コード

| コード | `touched` | `drift` | `rerun` | `check` |
| --- | --- | --- | --- | --- |
| 0 | 引けた（触れたモデルが 0 件でも） | 見直すモデルが無い（全部 `ずれなし` か `対象外`。モデルが無いときも） | 反例なし | 求めるものが揃っている |
| 1 | — | — | 反例あり | 上の 1 のどれか |
| 2 | 判定できない——引数の誤り・git が失敗した・base が HEAD の祖先でない・`--spec-loop` が無い（モデルがあるとき）・記録が読めない・対応の形が違う・想定外の例外 | 同じ（記録が読めない・対応の形が違うは、そのモデルを `確かめていない` に出して続ける） | 同じ | 同じ |
| 3 | — | `ずれの候補` か `確かめていない` がある | — | — |
| 4 | — | — | 判定できなかった | — |

## 何を守り、何を守らないか

守る:

| 守ること | 破る形 |
| --- | --- |
| 触れたモデルの再検査の行が無ければ PR の前に 1 | 対応のファイルを変えた周が、モデルを走らせずに PR を作る（Issue の受入基準 2） |
| コードのモデルの反例を既定で `コードの不具合` にし、`check` が 1 | 性質を破るコードを PR に載せる（受入基準 3） |
| `モデルのずれ` は `正本に起票する行:` を要る | 性質を変えたことを正本に残さずに、モデルのずれと言って通す |
| 対応の行為の定義のほかが保存したモデルと違えば `判定できなかった` | 性質・`Init`・設定・陽性対照を弱めて「反例なし」にする |
| 保存したモデルに無い名前だけを宣言する 1 行の `VARIABLE` を足してよい（#1895） | 実装が段に分けた行為の途中の状態を表せず、段の間の割り込み（二重確保など）を原子的なモデルのまま素通りさせる |
| 足した宣言の行の名前は、保存したモデルの一覧のファイルに出ない名前に限り、保存したモデルの宣言の行を書き換えない（#1895） | 既にある変数・定義・定数の名前を宣言し直す・`VARIABLE x, y` に書き換えて、定義の外の行の比べを抜ける |
| 性質・制約などが使う定義と、`Init` が使う補助の定義には何も足せない（#1895） | 性質に `/\\ pend = 0` を足して狭め、足した変数で「反例なし」にする |
| `Init` に足すのは足した変数の `= <式>` だけで、足した変数ごとにちょうど 1 回（#1895） | `Init` に保存したモデルの変数の条件を足す・足した変数の値を 2 つ決めて初期状態を空にする・決めずに走らせる |
| 初めの値の式はプライムも足した変数も使わない（#1895） | 足した変数どうしで初めの値を縛り合い、初期状態を狭める |
| 性質・制約として名指した定義は、Spec が `[]` より前に書いても Init と読まない（#1895 の 1 パス目の CR1-2） | `Spec == Init /\\ Bound /\\ [][Next]_v`・`CONSTRAINT Bound` の `Bound` に初めの値を書き、状態制約で段の間の状態を切り捨てる |
| Init の定義をほかの定義が使えば、足した変数の行を足せない（#1895 の 2 パス目の V2-1・CR2-1） | Init を書き直さない行為のガードにも使うモデルで、足した初めの値をそのガードに効かせて行為を塞ぎ、競合の反例を隠す |
| 変数を足した写しは、設定が `ACTION_CONSTRAINT`・`PROPERTY` を名指せば `判定できなかった`（#1895 の 2 パス目の CR2-2・CR2-3） | 保存したモデルの変数が変わる段だけを残す行為の制約が足した変数だけの段を刈り、競合を隠す・時相の性質が段を足踏みと読んで正しい写しを止める |
| Spec の `[]` は `[][` の形だけを Spec と読み、公平性の添字の空白を詰めて読む（#1895 の 2 パス目の CR2-4・CR2-5） | `CASE` の区切りの `[]` を持つ Init を入れ子の Spec と読み、その前の補助の定義に初めの値を書かせる・`WF_<<x, y>>(A)` の `A` を Init と読む |
| 変数を足した写しは、設定が `VIEW` を名指せば `判定できなかった`（#1895 の 1 パス目の CR1-3） | `VIEW` の外の足した変数の違いを TLC がまとめ、段の間の割り込みを探さずに「反例なし」にする |
| 初めの値の式は論理の結合子を使わない（#1895 の 1 パス目の V1-1） | `/\\ seen = {} /\\ owners = {}` の同じ行で保存したモデルの変数の条件を足し、Init を狭めて不具合の反例を隠す |
| ほかの定義に足すのは `UNCHANGED <足した変数>` だけ（#1895） | 書き直していない行為に足した変数のガード（`/\\ pend = 0`）や保存したモデルの変数の `UNCHANGED` を足し、その行為を起きなくする |
| 対応の行為を（たどって）使う定義には `UNCHANGED` も足せない（#1895） | `Next` に `UNCHANGED pend` を足して、書き直した行為の途中の段を起きなくする |
| 足してよい形は、足した変数があるときだけ（#1895） | 変数を足さずに、書き直していない行為の後ろに `UNCHANGED x` を足して起きなくする |
| 保存したモデルが `満たす` でなければ `判定できなかった` | 壊れた基準と比べて「反例なし」と読む |
| 書き直した行為が、コードのモデルの到達できる状態で 1 回も起きなければ `判定できなかった` | 行為のガードを常に偽に書き直し、不変条件が自明に成り立って「反例なし」になる（#1896） |
| 書き直した行為の起きた回数を読めなければ（見出しが無い・塊が無い・その回が通らない）`判定できなかった` | 回数を出さない回・見出しに出ない行為を「起きた」と読む（#1896） |
| 行為の回数は `-coverage` の出力の最後の塊から読む | 検査の途中に出た塊（`-coverage 1` は 1 分ごとにも出す）の 0 を、終わりの回数と読む（#1896） |
| 分岐ごとの見出し（位置の接尾辞つき）も行為の見出しとして読み、同じ名前を足す | 本体が選択肢の行為が起きていても、見出しが読めずに `判定できなかった` で止まり続ける（#1896 の 1 パス目） |
| 行為の見出しに、本体の選択肢に名前だけで書いた内側の行為の見出しを足す（行為の見出しがあっても） | 名前つきの行為の選択肢（PlusCal の `p(self) == a(self) \\/ b(self)` も）・内側の行為と名前の無い分岐を両方持つ行為を書き直すと、起きていても止まり続ける（#1896 の 1・2 パス目） |
| たどるのは括弧の外の選択肢に名前だけで書いた部分だけ | `~ENABLED Tick` のように本体に出た別の行為の名前の回数を、ガードが常に偽の行為の回数と読む（#1896 の 2 パス目） |
| 行為と内側の行為の見出しが無ければ、行為を連言に名前だけで書いた分岐の見出しを数える | ガードと行為の連言を `Next` の分岐に置く形（`(x < 2 /\\ Inc) \\/ Reset`）を書き直すと、起きていても止まり続ける（#1896 の 2 パス目） |
| 見出しは（名前・モジュール）で引く | INSTANCE した別のモジュールの同じ名前の行為の回数を足し、書き直した行為が起きたと読む（#1896 の 2 パス目） |
| 書き直した行為は（モジュール・名前）で持ち、定義も（モジュール・名前）で引く | 同じ名前の行為を別のモジュールも定義すると、一覧の後ろのモジュールの行為の見出しを書き直した行為の回数と読む（#1896 の狭いパス） |
| コードのモデルで 0 回なら保存したモデルにも当て、保存したモデルでも 0 回なら別の説明にする | 保存したモデルの構成で届かない行為を、周のガードの誤りとしてコードを直させる（#1896 の 2 パス目） |
| 空白と空行だけの違いは書き直しに数えない | 書き直していない行為を書き直したに数え、保存したモデルの空振りを周の誤りと読む（#1896 の 2 パス目） |
| `-coverage` の回は `check-tlc.py` の `owned_dir`・`record_group` の一時ディレクトリで走らせる | SIGKILL の後に残った TLC とディレクトリを、spec-loop の走らせ直しの回収が見つけない（#1896 の 1 パス目） |
| 写したまま（書き直した行為が無い）のコードのモデルには `-coverage` の回を走らせない | 保存したモデルの空振りを、周の誤りと読む（そちらは spec-loop の陽性対照の範囲） |
| 未コミット・未追跡の変更も触れたに数える | 2 点の差分の外にある実装を見落とす |
| 差分の名前を `-z` で読む | ASCII でない名前が引用符つきの 8 進で出て、対応の名前と合わない |
| 注釈を除いてから比べる | 注釈で行頭の性質を隠し、行頭でない位置の弱めた定義を TLC に読ませる |
| 設定が名指す名前とそれがたどる定義は、対応に挙げても書き直しを許さない | 対応に性質を挙げて書き直し、弱めて「反例なし」にする |
| 渡す保存したモデルを正本の記録に限り、周の差分が保存したモデルを変えたら `check` が 1（触れたモデルが 0 件でも） | 古い版・写し・周の中で弱めたモデルを基準にする |
| 対応を base の時点と今の記録の両方から引き、base の時点のモデルを消したら `check` が 1 | 対応を付け替える・`未実装` に戻す・2 行を消す・モデルを消して、再検査を求められずに抜ける |
| モジュールの終わり（行のどこにあっても最初の 4 個以上の `=` の並び）より後ろを文字列のまま比べる | 性質の定義を `====` の後ろへ動かし、字下げした弱めた定義を TLC に読ませる・行為の本文に字下げした・行の途中の・後ろに文字が続く `====` を置いて後ろの本物の定義を TLC に読ませない |
| 書き直しを許さない定義を、本体の `.tla` 全部と `.cfg` が名指す名前全部からたどる | `EXTENDS` した別のファイルの補助の定義・`Init` が使う補助の定義を書き直して弱める |
| `SPECIFICATION` が公平性の外で直に使う定義（`Init`・`Next`）を書き直させない | `SPECIFICATION Spec` 形の設定で `Next` を対応に挙げて書き直し、弱めて「反例なし」にする |
| コードフェンスを開いた印と同じ文字・長さ以上の印で閉じる | `~~~` の中の ``` で状態がずれ、例の行を再検査の行と数える |
| 記録の読み方・TLC の呼び方と判定は spec-loop から読み込む | 写しがずれて片方だけ緑になる |
| トレースのケースを持つ対象の、記録との照合の行が無い・`再現できない` なら `check` が 1（#2129） | 今のコードを読み違えたコードのモデルの「反例なし」で PR を作る |
| 照合の結果に依らず、`反例あり（コードの不具合）` は 1 のまま（#2129） | 照らせた・照らせなかったことで、止まっていた不具合が通る |
| `照らせなかった` は止めない（#2129） | 周が直せない食い違い（初めの状態・段の口が無い）で PR が作れないままになる |
| トレースのケースの無い対象には照合の行を求めない（#2129） | 口の無い実装に、記録できないものを求めて止める |
| トレースのケースは版を重ねた全体から引く（#2129） | 後の版で消した・置き換えた機能のケースを求める |
| `drift` は対応を確かめたコミットから HEAD までに対応のファイルを変えたコミットがあれば `ずれの候補` にし、3 で終わる（#1897） | dev-loop を通らない変更で対応の関数が変わっても、次の周が触れるまで `反例なし` が今のコードの証明に見え続ける |
| `drift` は確かめたコミットより前のコミット・対応のほかのファイルの変更を数えない（#1897） | 確かめる前の変更・関係の無いファイルの変更で、全部のモデルがずれの候補になり一覧が役に立たない |
| `drift` は 2 行の無いモデルを `確かめていない` に出す（#1897） | #1178 より前のモデルを、確かめたことのないまま一覧から黙って外す |
| `drift` は対応が `未実装` のモデルを `確かめていない` に出す（#1897） | 実装が入った後も `未実装` のままのモデルを、黙って外す |
| `drift` は確かめたコミットが HEAD の祖先でなければ中身で比べ、違えば `ずれの候補`（#1897） | squash でマージした PR の先端を確かめたコミットに書いたモデルが、たどれないまま全部 `ずれなし` か全部ずれに倒れる |
| `drift` は確かめたコミットが手元に無ければ `確かめていない`（#1897） | 比べる起点の無いモデルを `ずれなし` と読む |
| `drift` は記録が読めないモデルを `確かめていない` に出し、ほかのモデルの見直しを続ける（#1897） | 1 つの壊れた記録で、全部のモデルの見直しが判定できないで止まる |
| `drift` は記録の対応の形が違う（片方だけの行・SHA でないコミット）モデルを `確かめていない` に出す（#1897 の 1 パス目） | `HEAD`・`main` を書いた記録が、いつ見ても `ずれなし` になる |
| `drift` は確かめたコミットから HEAD までを横の枝もたどって数える（`--full-history`。#1897 の 1 パス目） | 横の枝で変えて戻してマージした変更が、既定の履歴の単純化で見えない |
| `drift` は対応のファイルが HEAD にも確かめたコミットにも無ければ `確かめていない`（#1897 の 1 パス目） | 綴りの誤った・古い対応のモデルが、変えたコミットが無いので `ずれなし` になる |
| `drift` の走らせ直しの行は、渡した `--canon` を書く（#1897 の 1 パス目） | 正本が別のリポジトリのとき、出した行がそのままでは `rerun` に通らない |
| `drift` はマージのコミットを変えたコミットに数えない（#1897 の 2 パス目） | `--no-ff` のマージで同じ変更が 2 件に見える |
| `drift` は TLC でないモデルを、対応の行を読む前に `対象外` にする（#1897 の 2 パス目） | Alloy のモデルの対応の形の崩れで、見直すモデルに数える |
| `drift` は HEAD が確かめたコミットより古ければ `確かめていない`（#1897 の 2 パス目） | HEAD に入っていない確かめた変更を、squash と同じ「中身が違う」ずれと呼ぶ |
| `drift` は記録の値が空なら、そう言って `確かめていない`（#1897 の 2 パス目） | 空のコミットを「手元に無い」と誤って説明する |
| `drift` は TLC でないモデルを `対象外` として名前を出し、見直すモデルに数えない（#1897） | 走らせ直せない Alloy のモデルを見直すモデルに数え続ける・黙って外す |

守らない:

| 守らないもの | なぜ |
| --- | --- |
| **コードのモデルが今のコードを正しく写しているか** | 周（LLM）が書く。`rerun` が機械で見るのは、対応の行為のほかを変えていないことと、TLC の結果だけ。Verifier に確かめさせる（`references/formal-sync.md`）。トレースのケースを持つ対象だけは、動かして取った記録と照らす（同じ場所の `formal-trace.py`。#2129）——それでも落とせない形はそちらの「守らない」にある |
| **照合の行の真偽・照合と再検査が同じコードのモデルか**（#2129） | 計画の行を読むだけ（再検査の行と同じ）。関門が当て直す |
| **計画の行が本当に `rerun` の結果か** | 行の申告の真偽は機械で決まらない（`check-spec-writeback.py` と同じ） |
| **書き直した行為の全部の分岐が起きるか**（#1896） | TLC は最上位の選択肢の分岐ごとに見出しを出すが、同じ名前を足して行為として見る——構成の大きさで届かない分岐がある保存したモデルの写しを、周の誤りとして止め続けないため。選択肢でない分岐（`IF`・`CASE`・入れ子の `\\/`）は見出しに出ず、式の行の回数は評価の回数で起きた回数と区別がつかない。一部の分岐だけが空振りする書き直しは関門が見る |
| **状態を変えない書き直し**（`x < 2 /\\ UNCHANGED x`）（#1896） | 行為は起きる（total が 0 でない）ので通る。distinct が 0 なら注記を出すが、既に在る状態に戻るだけの正しい行為も distinct が 0 になるので判定には使わない |
| **内側の行為がほかの行為の選択肢にも使われるとき**（#1896） | 見出しは名前ごとに足すので、`Inc == Reset \\/ Dead` の `Reset` が `Next` から直に起きても `Inc` が起きたに数える |
| **連言の分岐で数えるとき、その分岐がほかにも同じ行為を持つ・入れ子の箇条書き**（#1896） | 括弧の外の `/\\`・`\\/` を文字で分けるだけで、箇条書きの字下げは読まない——連言の中に字下げした `\\/` の箇条書きは、選択肢として読みうる。分岐の範囲の中の名前の位置までは見ない |
| **書き直していない行為の空振り**（#1896） | 定義が保存したモデルと同じで、空振りは spec-loop の陽性対照と spec-review の範囲 |
| **`-coverage` の出力の形が TLC 2.19 以外の版でも同じか**（#1896） | 2.19 の 1 版だけを手元で確かめた。形が違えば見出しが読めず `判定できなかった`（止まる側）に倒れる |
| **数える見出しが無い行為**（`IF`・`CASE`・`\\E` の中に置いた行為・連言の中でも別の演算子の引数にした行為など）（#1896） | TLC が見出しにするのは、`Next` から選択肢として分けた一番内側の名前か、名前の無い分岐の位置。行為・内側の行為・行為を連言に持つ分岐のどれの見出しも無いものは起きたとせず `判定できなかった`（止まる側） |
| **`--intended` の判断が正しいか** | 意図は機械で決まらない。既定を不具合の側に倒し、ずれには正本に戻す行を課す |
| **対応に挙げていないファイルの変更**（対応の外で性質を破る） | 対応が網羅しているかは決まらない。対応を書く周が見る |
| **TLC でないモデル**（Alloy など） | `check-formal-rerun.py` が走らせ直さない（`判定できなかった`） |
| **定義の区切りの読み方** | 行頭から始まる行で区切る。行頭に置いた式の続き・中置の演算子の定義は、別の定義の外の行として比べる（違えば止まる側に倒れる） |
| **正本が別のリポジトリのときの写しの時点** | `--canon` に渡した写しを読むだけ。写しが古いかは見ない |
| **正本が別のリポジトリのときの base の時点の対応・消したモデル** | 周の base は実装のリポジトリの SHA で、正本の履歴は読まない——今の写しの対応だけで引く |
| **`INIT` が行為を使う形**（`NEXT`・`SPECIFICATION` からは行為で止める） | 行為は書き直してよいので `Next`・`Spec`（公平性）からは止める。`Init`・性質から行為に届けば止めずに守る |
| **`SPECIFICATION` の `[][…]_` に行為を直に書いたモデル** | `Spec` が直に使う名前は書き直させないので、その行為を書き直したコードのモデルは `判定できなかった`（止まる側）。`Next` を定義して名指せば書き直せる |
| **段に分けた行為の、全部の段が起きるか**（#1895） | 段は書き直した行為の選択肢の内側の行為なので、空振りの確かめは行為の単位（どれか 1 段でも起きれば起きた）——「書き直した行為の全部の分岐が起きるか」と同じ。書く段が起きないまま読む段だけが起きる書き直しは関門が見る |
| **足した連言の行の位置**（#1895） | 保存したモデルの定義の行の後ろに足した行の字下げは読まない。字下げで最後の分岐だけに掛かっても、`UNCHANGED <足した変数>` はいつでも満たせ、`Init` の `=` は足した変数の値を 1 つ決めるだけなので、保存したモデルの変数の動き方は変わらない（掛からなかった行為が足した変数を決めなければ TLC が止まる） |
| **深さを抑える状態制約**（#1895 の 2 パス目の CR2-2） | `CONSTRAINT` に `TLCGet("level")` などで実行の長さを抑えると、段を足して長くなった実行順が切られうる——式の意味は読まないので見分けない。関門が見る |
| **足した変数の型・値の範囲** | 足した変数に性質は掛からない（`.cfg` は変えない）。途中の状態の値が実装に合っているかは、行為の書き直しと同じく関門が見る |
| **`drift` の未コミット・未追跡の変更**（#1897） | HEAD までのコミットだけを見る——周の中の未コミットの変更は `touched` が見る。**記録は作業ツリーから読む**ので、正本が同じリポジトリで記録を未コミットのまま書き換えると、その値で比べる（#1897 の 2 パス目） |
| **`drift` で squash の後に消えた確かめたコミット**（#1897 の 2 パス目） | 枝を消して gc すると記録の SHA が手元から消え、`確かめていない`（手元に無い）になる——中身で比べる経路に届かない。取り方は `references/formal-sync.md` |
| **`drift` の対応に挙げていないファイルの変更・変えたコミットが性質を破るか**（#1897） | 一覧は候補で、性質を破るかは `rerun` が見る。対応が網羅しているかは決まらない（`touched` と同じ） |
| **`drift` で `未実装` のまま実装が入ったか**（#1897） | 対応が無いので、どのファイルに入ったかを決められない——`未実装` のモデルは全部 `確かめていない` に出す |
| **`drift` で祖先でない確かめたコミットから、変えて戻した変更**（#1897） | 中身で比べるので見えない（祖先なら、変えて戻したコミットも数える） |
| **`drift` の短い SHA が曖昧なときの説明・git の失敗で `確かめていない` に倒すこと**（#1897 の 1 パス目） | 試料を置いていない（曖昧な短い SHA と、部分クローンで木の取れないコミットは一時のリポジトリで作れない）——読んで確かめただけ |
| **字下げした定義・`LET` の中の定義** | 行頭から始まる行だけを定義の始まりと読む。字下げした定義は、それを含む定義の本文として比べる（行為のほかなら違いになる） |

標準ライブラリだけを使う（`git` が要る）。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

LINE_KEY = "形式検査の再検査:"
NO_COUNTEREXAMPLE = "反例なし"
CODE_BUG = "反例あり（コードの不具合）"
MODEL_DRIFT = "反例あり（モデルのずれ）"
UNKNOWN = "判定できなかった"
RESULTS = (NO_COUNTEREXAMPLE, CODE_BUG, MODEL_DRIFT, UNKNOWN)
# drift の区分（#1897）
DRIFT = "ずれの候補"
ALIGNED = "ずれなし"
UNVERIFIED = "確かめていない"
NOT_TLC = "対象外"
UNIMPLEMENTED = "未実装"
WRITEBACK_KEY = "正本に起票する行:"
SYNC_ITEMS = ("実装の対応", "対応を確かめたコミット")
COMPARED_ITEMS = ("モデルのファイル", "陽性対照のファイル", "実装の対応")
VERSION = re.compile(r"v([1-9][0-9]*)")
# 正本のディレクトリの名前（#1620）は同じ場所の `check-spec-writeback.py` の `canon_dir`（spec-loop の `merge-versions.py` の写し）を読む——写さない
def base_readme(name: str) -> re.Pattern[str]:
    return re.compile(re.escape(name) + r"/v([1-9][0-9]*)/spec/formal/([^/]+)/README\.md")


DEFINITION = re.compile(r"(?:LOCAL\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:\([^)]*\))?\s*==")
PLAN_LINE = re.compile(r"^(?:[-*]\s+)?" + re.escape(LINE_KEY) + r"\s*(\S+)\s+(.+?)\s*$")
# `check-spec-writeback.py` の DECLARE・ROW_LINE と同じ形（前置きの `- `・`* ` を許す）
WRITEBACK_LINE = re.compile(r"^(?:[-*]\s+)?" + re.escape(WRITEBACK_KEY) + r"\s*(.*?)\s*$")
DECLARE_LINE = re.compile(r"^(?:[-*]\s+)?仕様の振る舞い:\s*(.*?)\s*$")
# 動かして取った記録との照合（#2129）。行を書くのは `formal-trace.py match`（同じ 4 つの文字列を持つ——テストが突き合わせる）
TRACE_KEY = "トレースの照合:"
REPRODUCED = "再現できた"
NOT_REPRODUCED = "再現できない"
NOT_LIT = "照らせなかった"
TRACE_LINE = re.compile(r"^(?:[-*]\s+)?" + re.escape(TRACE_KEY) + r"\s*(\S+)\s+(.+?)\s*$")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
MODULE_END = re.compile(r"={4,}")  # 行のどこでも 4 個以上の = の並びを終わりと読む（TLC は字下げ・行の途中・後ろに文字が続く ==== でも終える——本物の TLC で確かめた形。#1178 の狭いパスの指摘 N1・N2）
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
CALLED = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)(?:\s*\([^()]*\))?$")  # 名前だけ（引数つきの適用も）の部分（#1896）
# 行為を段に分けるために足してよい形（#1895）——足した変数の宣言の行・定義の後ろに足す連言の行
ADDED_DECLARATION = re.compile(r"VARIABLES?\s+([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)")
ADDED_UNCHANGED = re.compile(r"/\\\s*UNCHANGED\s+(?:([A-Za-z_][A-Za-z0-9_]*)|<<\s*([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s*>>)")
ADDED_INITIAL = re.compile(r"/\\\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)")
# 初めの値の式に書けない論理の結合子——`=` より結合が弱いので、`/\ seen = {} /\ owners = {}` は保存したモデルの変数の条件を足す連言になる（#1895 の 1 パス目の V1-1）
CONNECTIVE = re.compile(r"/\\|\\/|\\land\b|\\lor\b|=>|<=>|\\equiv\b|~>")
CFG_KEYWORDS = {"INIT", "NEXT", "SPECIFICATION", "INVARIANT", "INVARIANTS", "PROPERTY", "PROPERTIES", "CONSTANT", "CONSTANTS",
                "CONSTRAINT", "CONSTRAINTS", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "SYMMETRY", "VIEW", "CHECK_DEADLOCK",
                "POSTCONDITION", "ALIAS", "TRUE", "FALSE"}
BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "PROPERTY", "PROPERTIES"}  # 変数を足した写しでは段の間を探さなくなる見出し（#1895）
BOX_ACTION = re.compile(r"\[\]\s*\[")  # Spec の `[][Next]_v`——CASE の区切りの `[]` と分ける（#1895 の 2 パス目の CR2-4）
STEP_KEYWORDS = {"NEXT", "SPECIFICATION"}  # ここからたどるときだけ、対応の行為で止める（行為は書き直してよい）
COVERAGE_OPTION = "-coverage 1"  # 行為ごとの起きた回数を、検査の終わりに出させる（#1896）
COVERAGE_HEAD = "The coverage statistics at"
# 行為の見出しの行（本物の TLC 2.19 で確かめた形——`<Inc line 5, col 1 to line 5, col 3 of module M>: 3:6`。数は distinct:total）。
# 本体が選択肢（`A == (…) \/ (…)`）の行為は、分岐ごとに位置の接尾辞の付いた見出しに分かれる——`<Inc line 5, … of module M (5 12 5 30)>: 2:2`
COVERAGE_ACTION = re.compile(r"^<([A-Za-z_][A-Za-z0-9_]*) line [0-9]+, col [0-9]+ to line [0-9]+, col [0-9]+ of module ([A-Za-z_][A-Za-z0-9_]*)"
                             r"(?: \(([0-9]+) ([0-9]+) ([0-9]+) ([0-9]+)\))?>:"
                             r"[ \t]*([0-9][0-9,.\u00a0\u202f]*):([0-9][0-9,.\u00a0\u202f]*)[ \t\r]*$", re.MULTILINE)


class Unjudged(Exception):
    """判定できない（終了コード 2）。"""


def canon_dir(repo: Path) -> str:
    """正本のディレクトリの名前（`check-spec-writeback.py` の `canon_dir` を読む）。決められなければ Unjudged——黙って `docs` を読まない。"""
    spec = importlib.util.spec_from_file_location("check_spec_writeback", Path(__file__).resolve().parent / "check-spec-writeback.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.canon_dir(repo)
    except module.CanonDirError as e:
        raise Unjudged(str(e)) from None


def git(*args: str) -> str:
    proc = subprocess.run(["git", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise Unjudged(f"git {' '.join(args)} が失敗した: {proc.stderr.strip()}")
    return proc.stdout


def repo_root() -> Path:
    return Path(git("rev-parse", "--show-toplevel").strip())


def find_models(canon: Path) -> dict[str, Path]:
    """対象の名前 → 記録を持つディレクトリ（同じ対象は番号が最大の版）。"""
    found: dict[str, tuple[int, Path]] = {}
    docs = canon / canon_dir(canon)
    if not docs.is_dir():
        return {}
    for version in sorted(docs.iterdir()):  # 順を決めておく——iterdir の順は OS で違い、同じ対象の版の選び方を順に頼らせない
        m = VERSION.fullmatch(version.name)
        formal = version / "spec" / "formal"
        if not m or not formal.is_dir():
            continue
        for target in sorted(formal.iterdir()):
            if (target / "README.md").is_file():
                number = int(m.group(1))
                if target.name not in found or found[target.name][0] < number:
                    found[target.name] = (number, target)
    return {name: path for name, (_, path) in sorted(found.items())}


def base_models(base: str, canon: Path | None) -> dict[str, str]:
    """base の時点の、対象の名前 → 記録を持つディレクトリ（リポジトリの根からのパス。番号が最大の版）。正本が別のリポジトリなら空。"""
    root = repo_root()
    if canon is not None and canon.resolve() != root.resolve():
        return {}
    found: dict[str, tuple[int, str]] = {}
    name = canon_dir(root)
    pattern = base_readme(name)
    for path in git("ls-tree", "-r", "--name-only", "-z", base, "--", name).split("\0"):
        m = pattern.fullmatch(path)
        if m:
            number = int(m.group(1))
            if m.group(2) not in found or found[m.group(2)][0] < number:
                found[m.group(2)] = (number, path.rsplit("/", 1)[0])
    return {name: rel for name, (_, rel) in sorted(found.items())}


def base_records(rerun_module, base: str, rel: str) -> dict[str, str]:
    """base の時点の `<rel>/README.md` の記録（読めなければ 2——黙って対応の無いモデルにしない）。"""
    text = git("show", f"{base}:{rel}/README.md")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "README.md").write_text(text, encoding="utf-8")
        try:
            return records(rerun_module, Path(tmp))
        except Unjudged as e:
            raise Unjudged(f"base の時点の {rel}/README.md: {e}")


def load_spec_loop(directory: Path | None):
    """spec-loop の `check-formal-rerun.py` を読み込む（`baseline`・`tlc` もそこが読み込む）。"""
    if directory is None:
        raise Unjudged("--spec-loop（spec-loop プラグインの base ディレクトリ）が無い——記録の読み方と TLC の呼び方を写さないので、渡されなければ判定しない")
    script = directory / "scripts" / "check-formal-rerun.py"
    if not script.is_file():
        raise Unjudged(f"{script}: 無い——--spec-loop は spec-loop プラグインの base ディレクトリ（scripts/check-formal-rerun.py を持つ）")
    spec = importlib.util.spec_from_file_location("check_formal_rerun", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not all(hasattr(module.baseline, name) for name in ("parse_mapping", "strip_comments", "spec_references")):
        raise Unjudged(f"{directory}: spec-loop が古い（formal-baseline.py に parse_mapping・strip_comments・spec_references が無い——#1178 より前の版）")
    return module


def records(rerun_module, directory: Path) -> dict[str, str]:
    try:
        found, problems = rerun_module.baseline.read_records(directory / "README.md")
    except rerun_module.baseline.Unjudged as e:
        raise Unjudged(str(e))
    if problems:
        raise Unjudged("; ".join(problems))
    return found


def mapping(rerun_module, directory: Path, found: dict[str, str]) -> list[tuple[str, str, str]]:
    value = found.get(SYNC_ITEMS[0])
    if value is None:
        return []
    entries = rerun_module.baseline.parse_mapping(value)
    if entries is None:
        raise Unjudged(f"{directory}/README.md: 実装の対応の形が違う（formal-baseline.py check を当てる）: {value!r}")
    return entries


def changed_files(base: str) -> set[str]:
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], capture_output=True).returncode != 0:
        raise Unjudged(f"{base}: HEAD の祖先でない——周の base を渡す（SKILL.md 手順 4。main を取り込んだ後は式を当て直す）")
    # -z で読む——既定の core.quotePath では ASCII でない名前が引用符つきの 8 進で出て、対応の名前と合わない
    names = git("diff", "--name-only", "--no-renames", "-z", base).split("\0")
    names += git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return {n for n in names if n}


def touched(base: str, spec_loop: Path | None, canon: Path | None) -> tuple[list[tuple[str, Path, list[str]]], list[str]]:
    """(触れたモデル [(対象, ディレクトリ, 触れたファイル)], 説明の行)。対応は base の時点と今の記録の両方から引く（#1178 の 2 パス目）。"""
    root = repo_root()
    models = find_models(canon or root)
    changed = changed_files(base)
    at_base = base_models(base, canon)
    if not models and not at_base:
        return [], [f"形式検査のモデルが無い（{(canon or root) / canon_dir(canon or root)}/v<n>/spec/formal/<対象>/README.md）——何も求めない"]
    module = load_spec_loop(spec_loop)
    hits, notes = [], []
    unmapped = []
    for name in sorted(set(models) | set(at_base)):
        directory = models.get(name, root / at_base.get(name, ""))
        entries = mapping(module, directory, records(module, directory)) if name in models else []
        if name in at_base:
            entries += mapping(module, root / at_base[name], base_records(module, base, at_base[name]))
        if not entries:
            unmapped.append(name)
            continue
        files = sorted({path for _, path, _ in entries})
        hit = [f for f in files if f in changed]
        stale = [f for f in files if f not in changed and not (root / f).is_file()]
        if stale:
            notes.append(f"対応が古い: {name}——対応のファイルが今の木に無い: {', '.join(stale)}")
        if hit:
            hits.append((name, directory, hit))
    if unmapped:
        notes.append(f"対応の無いモデル（未実装・行が無い）: {', '.join(unmapped)}——触れたかを決められない")
    return hits, notes


def module_end(text: str) -> tuple[str, str]:
    """(最初の 4 個以上の `=` の並びまで, その後ろ)。注釈を除いた本文に当てる。TLC はモジュールの終わりより後ろを読まない（#1178 の 2 パス目・N1・N2）。

    文字列の中の `====` も終わりと読む——保存したモデルとコードのモデルを同じに切るので、両方が同じなら違いにならない（違えば止まる側に倒れる）。
    """
    m = MODULE_END.search(text)
    return (text, "") if m is None else (text[:m.end()], text[m.end():])


def split_module(text: str) -> tuple[dict[str, str], list[str]]:
    """TLA+ の本文を (定義の名前 → 定義の本文, 定義の外の行) に分ける。定義は行頭から始まり、次に行頭から始まる行の前まで。"""
    definitions: dict[str, str] = {}
    others: list[str] = []
    current: str | None = None
    for line in text.splitlines():
        starts = bool(line) and not line[0].isspace()
        if starts:
            m = DEFINITION.match(line)
            current = m.group(1) if m else None
            if current is not None:
                if current in definitions:
                    raise Unjudged(f"定義「{current}」が 2 つある")
                definitions[current] = line + "\n"
                continue
        if current is not None:
            definitions[current] += line + "\n"
        elif line.strip():
            others.append(line)
    return definitions, others


def weakened(module, saved: Path, code: Path, saved_records: dict[str, str]) -> list[str]:
    """コードのモデルが、対応の行為の定義のほかで保存したモデルと違う点。"""
    problems = []
    try:
        code_records = records(module, code)
    except Unjudged as e:
        return [f"コードのモデルの記録が読めない: {e}"]
    for item in COMPARED_ITEMS:
        if code_records.get(item) != saved_records.get(item):
            problems.append(f"記録の「{item}」が保存したモデルと違う")
    actions = {action for action, _, _ in mapping(module, saved, saved_records)}
    controls = module.baseline.FILE.findall(saved_records.get("陽性対照のファイル", ""))
    models = module.baseline.FILE.findall(saved_records.get("モデルのファイル", ""))
    roots, steps, specs, inits, checked, blinders = cfg_names(module, saved, [n for n in models if n.endswith(".cfg") and n not in controls])
    known = known_names(module, saved, models + controls)  # 足した変数の名前は、保存したモデルのどのファイルにも出ない名前に限る（#1895）
    added: set[str] = set()
    parsed: list[tuple[str, dict[str, str], list[str], dict[str, str], list[str]]] = []
    for name in dict.fromkeys(models + controls):
        a, b = saved / name, code / name
        if not b.is_file():
            problems.append(f"コードのモデルに {name} が無い")
            continue
        if not a.is_file():
            continue  # 保存したモデルの欠けは rerun が出す
        if name in controls or not name.endswith(".tla"):
            if a.read_bytes() != b.read_bytes():
                problems.append(f"{name} が保存したモデルと違う（設定と陽性対照は変えない）")
            continue
        try:
            saved_head, saved_tail = module_end(module.baseline.strip_comments(a.read_text(encoding="utf-8")))
            code_head, code_tail = module_end(module.baseline.strip_comments(b.read_text(encoding="utf-8")))
            saved_defs, saved_others = split_module(saved_head)
            code_defs, code_others = split_module(code_head)
        except (Unjudged, UnicodeDecodeError) as e:
            problems.append(f"{name} を読めない: {e}")
            continue
        if saved_tail.strip() != code_tail.strip():
            problems.append(f"{name} のモジュールの終わり（====）より後ろが保存したモデルと違う（TLC は読まない）")
        declared, code_others = added_declarations(code_others, saved_others, known | added)
        added |= declared
        if saved_others != code_others:
            problems.append(f"{name} の定義の外の行（MODULE・EXTENDS・VARIABLES・CONSTANTS・ASSUME など）が保存したモデルと違う"
                            "（足してよいのは、保存したモデルに無い名前の変数だけを宣言する VARIABLE の行——#1895）")
        parsed.append((name, saved_defs, saved_others, code_defs, code_others))
    # 書き直してよいのは、対応の行為のうち、設定が名指す名前から（たどって）使われないものだけ（#1178 の 1・2 パス目の指摘）。
    # たどるのは本体の .tla 全部の定義の中で（EXTENDS した別のファイルも）、NEXT・SPECIFICATION からだけ行為で止める
    everything: dict[str, str] = {}
    for _, saved_defs, _, _, _ in parsed:
        for definition, body in saved_defs.items():
            everything[definition] = everything.get(definition, "") + body
    # SPECIFICATION 形では、Spec が公平性の外で直に使う定義（Init・Next）も名指したものとして守る（#1178 の 2 パス目の反証）
    spec_direct = {n for spec in specs if spec in everything
                   for n in module.baseline.spec_references(everything[spec].split("==", 1)[-1]) if n in everything}
    protected = roots | closure(everything, roots - steps) | closure(everything, steps | spec_direct, stop=actions)  # 根（spec_direct も）は closure が数える
    # SPECIFICATION 形の Init は、Spec の本文の最初の [] より前に公平性の外で書いた定義（`Spec == Init /\ [][Next]_x` の Init）——足した変数の初めの値を書く先（#1895）。
    # その定義の本文が [] を持てば、入れ子の Spec としてたどる（`FairSpec == Spec /\ WF_x(Inc)`。1 パス目の CR1-4）
    found, chain = spec_inits(module, everything, specs)
    inits |= found
    # Init の定義をほかの定義（Spec の連鎖のほか）も使うなら、足した初めの値はそこでガードにもなる——足せない側に倒す（2 パス目の V2-1・CR2-1）
    shared = {n for n in inits if any(re.search(rf"(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])", body.split("==", 1)[-1])
                                      for d, body in everything.items() if d != n and d not in chain)}
    # 足した変数に連言を 1 行も足せない定義——性質・制約などが（たどって）使う定義と、Init が使う補助の定義（#1895）。
    # 性質・制約として名指した名前は、Init の形でも足せない側に倒す（`Spec == Init /\ Bound /\ [][Next]_v` で `CONSTRAINT Bound`。1 パス目の CR1-2）
    strict = closure(everything, (roots - steps - inits) | checked) | (closure(everything, inits) - inits) | shared
    initial: dict[str, int] = {}
    for name, saved_defs, _, code_defs, _ in parsed:
        for action in sorted(actions & protected & set(saved_defs)):
            if code_defs.get(action) != saved_defs[action]:
                problems.append(f"{name} の定義「{action}」は設定（.cfg）が名指すか、名指す定義が使う——実装の対応に挙げても書き直さない")
        for definition, body in saved_defs.items():
            if definition not in code_defs:
                problems.append(f"{name} から定義「{definition}」が消えた")
            elif definition not in actions and code_defs[definition] != body:
                extra = appended(body, code_defs[definition])
                why = None if extra is None else added_conjuncts(definition, extra, added, definition in inits,
                                                                 definition in strict, closure(everything, {definition}) & actions, initial)
                if extra is None or why:
                    problems.append(f"{name} の定義「{definition}」が保存したモデルと違う（書き直してよいのは実装の対応に挙げた行為だけ"
                                    + (f"——{why}" if why else "") + "）")
    if added and blinders:
        problems.append(f"本体の設定（.cfg）が {'・'.join(sorted(blinders))} を名指す——足した変数だけが変わる段を、VIEW はまとめ、ACTION_CONSTRAINT は刈り、"
                        "時相の性質（PROPERTY）は保存したモデルの変数の添字の公平性から見て何も変わらない一歩と読む（#1895 の 1 パス目の CR1-3・2 パス目の CR2-2・CR2-3）")
    for variable in sorted(added):
        if initial.get(variable, 0) != 1:
            problems.append(f"足した変数「{variable}」の初めの値を、Init の定義の後ろの `/\\ {variable} = …` の行でちょうど 1 回決めていない（{initial.get(variable, 0)} 回。#1895）")
    return problems


def known_names(module, directory: Path, names: list[str]) -> set[str]:
    """保存したモデルの一覧のファイル（`.tla` は注釈を除いて）に出る名前の全部。足した変数の名前は、ここに無いものに限る（#1895）。"""
    found: set[str] = set()
    for name in names:
        try:
            text = (directory / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found |= set(IDENT.findall(module.baseline.strip_comments(text) if name.endswith(".tla") else text))
    return found


def added_declarations(code_others: list[str], saved_others: list[str], known: set[str]) -> tuple[set[str], list[str]]:
    """(足した変数の名前, 足した宣言の行を除いた定義の外の行)。足した宣言の行は、保存したモデルに無い名前だけを宣言する 1 行の `VARIABLE(S)`（#1895）。

    既にある名前を 1 つでも含む行（`VARIABLE x, pend` に書き換えた保存したモデルの行も）は足した宣言と読まない——除いて比べを抜けさせないため。"""
    declared: set[str] = set()
    rest: list[str] = []
    for line in code_others:
        m = ADDED_DECLARATION.fullmatch(line.strip())
        names = [n.strip() for n in m.group(1).split(",")] if m else []
        if names and not (set(names) & (known | declared)) and len(set(names)) == len(names):
            declared |= set(names)
            continue
        rest.append(line)
    return declared, rest


def appended(saved_body: str, code_body: str) -> list[str] | None:
    """コードのモデルの定義が、保存したモデルの定義（空行を除いた行）の後ろに行を足しただけなら、足した行（前後の空白を除く）。そうでなければ None（#1895）。"""
    saved_lines = [line.rstrip() for line in saved_body.splitlines() if line.strip()]
    code_lines = [line.rstrip() for line in code_body.splitlines() if line.strip()]
    if len(code_lines) <= len(saved_lines) or code_lines[:len(saved_lines)] != saved_lines:
        return None
    return [line.strip() for line in code_lines[len(saved_lines):]]


def added_conjuncts(definition: str, extra: list[str], added: set[str], is_init: bool, is_strict: bool,
                    uses_actions: set[str], initial: dict[str, int]) -> str | None:
    """定義の後ろに足した行が、足した変数のための連言だけかを見る。違えば理由（#1895）。

    足してよいのは、Init の定義の `/\\ <足した変数> = <式>`（式は足した変数とプライムと論理の結合子を使わない）と、
    対応の行為を（たどって）使わないほかの定義の `/\\ UNCHANGED <足した変数>`（`<<…>>` も）だけ。性質・制約などが使う定義と Init が使う補助の定義には足せない。
    どちらも保存したモデルの変数の値の選び方を変えない——初めの値は 1 つ決まり、`UNCHANGED` はいつでも満たせる。"""
    if not added:
        return "足した変数が無い"
    if is_strict:
        return "性質・制約などが使う定義か、Init が使う補助の定義には、足した変数の行も足せない"
    for line in extra:
        unchanged = ADDED_UNCHANGED.fullmatch(line)
        start = ADDED_INITIAL.fullmatch(line)
        if unchanged and not is_init:
            names = [n.strip() for n in (unchanged.group(1) or unchanged.group(2)).split(",")]
            if not set(names) <= added:
                return f"`{line}` が足した変数でない名前を UNCHANGED にする"
            if uses_actions:
                return f"対応の行為（{'・'.join(sorted(uses_actions))}）を使う定義には UNCHANGED を足せない——足した変数を変えないのは、足した変数を使わない行為の側に書く"
        elif start and is_init:
            if start.group(1) not in added:
                return f"`{line}` の左辺が足した変数でない"
            if "'" in start.group(2) or set(IDENT.findall(start.group(2))) & added:
                return f"`{line}` の右辺がプライムか足した変数を使う"
            if CONNECTIVE.search(start.group(2)):
                return f"`{line}` の右辺が論理の結合子（`/\\`・`\\/`・`=>` など）を持つ——`=` より結合が弱いので、ほかの変数の条件を足す連言になる"
            initial[start.group(1)] = initial.get(start.group(1), 0) + 1
        else:
            return (f"`{line}` は足してよい形でない（Init の定義には `/\\ <足した変数> = <式>`、ほかの定義には `/\\ UNCHANGED <足した変数>` だけ）")
    return None


def cfg_names(module, directory: Path, cfgs: list[str]) -> tuple[set[str], set[str], set[str], set[str], set[str], set[str]]:
    """本体の `.cfg` が（注釈の外で）名指す名前の全部と、そのうち `NEXT`・`SPECIFICATION` として名指す名前と、`SPECIFICATION` として名指す名前と、`INIT` として名指す名前と、
    `INIT`・`NEXT`・`SPECIFICATION` のほか（性質・制約など）として名指す名前と、変数を足すと段の間を探さなくなる見出し（`BLINDERS`）のうち書いたもの。"""
    named: set[str] = set()
    steps: set[str] = set()
    specs: set[str] = set()
    inits: set[str] = set()
    checked: set[str] = set()
    blinders: set[str] = set()
    for cfg in cfgs:
        try:
            text = module.baseline.strip_comments((directory / cfg).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        keyword = None
        for word in IDENT.findall(text):
            if word in CFG_KEYWORDS:
                keyword = word
                if word in BLINDERS:
                    blinders.add(word)
                continue
            named.add(word)
            if keyword in STEP_KEYWORDS:
                steps.add(word)
            if keyword == "SPECIFICATION":
                specs.add(word)
            if keyword == "INIT":
                inits.add(word)
            if keyword not in STEP_KEYWORDS | {"INIT"}:
                checked.add(word)
    return named, steps, specs, inits, checked, blinders


def spec_inits(module, everything: dict[str, str], specs: set[str]) -> tuple[set[str], set[str]]:
    """(`SPECIFICATION` 形の Init, たどった Spec の連鎖)。Init は Spec の本文の最初の `[][` より前に、公平性（`WF_…(…)`・`SF_…(…)`）の外で書いた定義（#1895）。
    その定義の本文が `[][` を持てば Init ではなく入れ子の Spec としてたどる（`FairSpec == Spec /\\ WF_x(Inc)` の `Spec`）。
    `CASE` の区切りの `[]` は `[` が続かないので Spec と読まない（2 パス目の CR2-4）。公平性の添字の `<<…>>` は空白を詰めてから読む（同 CR2-5）。"""
    found: set[str] = set()
    seen: set[str] = set()
    todo = [s for s in specs if s in everything]
    while todo:
        spec = todo.pop()
        if spec in seen:
            continue
        seen.add(spec)
        head = BOX_ACTION.split(everything[spec].split("==", 1)[-1], 1)[0]
        head = re.sub(r"<<[^<>]*>>", lambda m: re.sub(r"\s+", "", m.group()), head)
        for name in module.baseline.spec_references(head):
            if name not in everything or name in seen:
                continue
            if BOX_ACTION.search(everything[name].split("==", 1)[-1]):
                todo.append(name)
            else:
                found.add(name)
    return found, seen


def closure(definitions: dict[str, str], roots: set[str], stop: set[str] = frozenset()) -> set[str]:
    """roots の定義が（たどって）使う定義の名前（roots を含む）。stop の名前には入らず、数えもしない（roots にあれば数える）。"""
    seen: set[str] = set()
    todo = [r for r in roots if r in definitions]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        body = definitions[name].split("==", 1)[1] if "==" in definitions[name] else ""
        todo += [w for w in IDENT.findall(body) if w in definitions and w not in seen and w not in stop]
    return seen


def body_definitions(module, directory: Path, name: str) -> dict[str, str]:
    """`<directory>/<name>` の、注釈を除いてモジュールの終わりまでの定義（`weakened` と同じ読み方）。"""
    return split_module(module_end(module.baseline.strip_comments((directory / name).read_text(encoding="utf-8")))[0])[0]


def model_texts(module, directory: Path, records_: dict[str, str]) -> dict[str, str]:
    """一覧の `.tla` のうち陽性対照でないもの: モジュールの名前（ファイルの名前の `.tla` の前）→ そのままの本文。"""
    controls = module.baseline.FILE.findall(records_.get("陽性対照のファイル", ""))
    return {name[:-4]: (directory / name).read_text(encoding="utf-8")
            for name in module.baseline.FILE.findall(records_.get("モデルのファイル", ""))
            if name.endswith(".tla") and name not in controls and (directory / name).is_file()}


def rewritten_actions(module, saved: Path, code: Path, saved_records: dict[str, str]) -> list[tuple[str, str]]:
    """対応に挙げた行為のうち、コードのモデルの本体の `.tla`（EXTENDS した別のファイルも）で定義が保存したモデルと違うもの——(モジュール, 行為)。

    `weakened` が違いを出さなかった後に呼ぶ。空白と空行だけの違いは書き直しに数えない。"""
    actions = {action for action, _, _ in mapping(module, saved, saved_records)}
    changed: set[tuple[str, str]] = set()
    for name in model_texts(module, saved, saved_records):
        saved_defs, code_defs = body_definitions(module, saved, f"{name}.tla"), body_definitions(module, code, f"{name}.tla")
        changed |= {(name, a) for a in actions & set(saved_defs) if " ".join(code_defs.get(a, "").split()) != " ".join(saved_defs[a].split())}
    return sorted(changed)


def coverage_headers(out: str) -> list[tuple[str, str, tuple[int, int, int, int] | None, int, int]] | None:
    """TLC の `-coverage` の出力の最後の塊の行為の見出し: (名前, モジュール, 分岐の位置（行・列・行・列。分かれていなければ None）, distinct, total)。

    total が起きた回数、distinct はそのうち新しい状態を作った数。塊が無ければ None。"""
    if COVERAGE_HEAD not in (out or ""):
        return None
    block = out.rsplit(COVERAGE_HEAD, 1)[1]
    headers = []
    for m in COVERAGE_ACTION.finditer(block):
        span = tuple(int(m.group(i)) for i in range(3, 7)) if m.group(3) else None
        distinct, total = (int(re.sub(r"[^0-9]", "", m.group(i))) for i in (7, 8))
        headers.append((m.group(1), m.group(2), span, distinct, total))
    return headers


def unwrap(text: str) -> str:
    """全体を囲む括弧を外す（`(x < 2 /\\ Inc)` → `x < 2 /\\ Inc`）。"""
    text = text.strip()
    while text.startswith("(") and text.endswith(")"):
        depth = 0
        for i, c in enumerate(text):
            depth += c == "("
            depth -= c == ")"
            if depth == 0 and i < len(text) - 1:
                return text  # 最初の括弧が途中で閉じる——全体を囲んでいない
        text = text[1:-1].strip()
    return text


def named_parts(text: str, op: str) -> list[str]:
    """`text` を括弧の外の `op`（`\\/` か `/\\`）で分け、名前だけ（引数つきの適用も）の部分の名前を並べる。"""
    parts, current, depth, i = [], [], 0, 0
    text = unwrap(text)
    while i < len(text):
        c = text[i]
        depth += c in "([{"
        depth -= c in ")]}"
        if depth == 0 and text.startswith(op, i):
            parts.append("".join(current))
            current, i = [], i + len(op)
            continue
        current.append(c)
        i += 1
    parts.append("".join(current))
    return [m.group(1) for part in parts if (m := CALLED.match(unwrap(part)))]


def span_text(text: str, span: tuple[int, int, int, int]) -> str:
    """本文の、TLC の位置（1 から数えた行・列。終わりの列を含む）の部分。"""
    lines = text.splitlines()
    (l1, c1, l2, c2) = span
    if not (1 <= l1 <= l2 <= len(lines)):
        return ""
    if l1 == l2:
        return lines[l1 - 1][c1 - 1:c2]
    return "\n".join([lines[l1 - 1][c1 - 1:]] + lines[l1:l2 - 1] + [lines[l2 - 1][:c2]])


def action_count(module, target: tuple[str, str], texts: dict[str, str], headers) -> tuple[int, int, str] | None:
    """書き直した行為 `action` の (distinct, total, 数えた見出しの説明)。数える見出しが無ければ None（#1896）。

    数えるのは、(1) 行為を定義したモジュールの、行為の名前の見出し（選択肢の行為は分岐ごとの見出しを全部）、
    (2) 本体の括弧の外の選択肢に名前だけで書いた行為（`Inc == IncA \\/ IncB`。たどって見出しのあるもの）の見出し。
    どちらも無いときだけ、(3) 行為を括弧の外の連言に名前だけで書いた分岐（`Next == (x < 2 /\\ Inc) \\/ Reset` の
    `<Next … (7 10 7 21)>`、分かれていない見出しはその名前の定義）の見出しを数える——その分岐が起きれば行為も起きている。
    定義と見出しは（モジュール・名前）で引く——同じ名前の行為を別のモジュールも定義していても、書き直したモジュールのものだけを数える。
    本体に書いた名前は、同じモジュールの定義があればそれ、無ければ（EXTENDS した）ほかのモジュールの定義に解く。"""
    definitions = {(mod, name): body.split("==", 1)[-1]
                   for mod, text in texts.items()
                   for name, body in split_module(module_end(module.baseline.strip_comments(text))[0])[0].items()}

    def resolve(mod: str, name: str) -> list[tuple[str, str]]:
        return [(mod, name)] if (mod, name) in definitions else [key for key in definitions if key[1] == name]

    if target not in definitions:
        return None
    own = [h for h in headers if (h[1], h[0]) == target]
    inner: list[tuple[str, str]] = []
    todo, seen = [target], {target}
    while todo:
        current = todo.pop()
        for name in named_parts(definitions[current], "\\/"):
            for key in resolve(current[0], name):
                if key not in seen:
                    seen.add(key)
                    if any((h[1], h[0]) == key for h in headers):
                        inner.append(key)
                    else:
                        todo.append(key)
    counted = own + [h for h in headers if (h[1], h[0]) in inner]
    via = f"・内側の行為 {'・'.join(sorted(name for _, name in inner))} を足した" if inner else ""
    if not counted:
        for h in headers:
            if h[2] is not None:
                text = module.baseline.strip_comments(span_text(texts.get(h[1], ""), h[2]))
            elif (h[1], h[0]) in definitions:
                text = definitions[(h[1], h[0])]
            else:
                continue
            if target[1] in named_parts(text, "/\\") and target in resolve(h[1], target[1]):
                counted.append(h)
        via = f"・行為を連言に持つ分岐 {'・'.join(sorted({h[0] for h in counted}))} の見出し" if counted else ""
    if not counted:
        return None
    return sum(h[3] for h in counted), sum(h[4] for h in counted), via


def coverage(module, call: str, directory: Path, records_: dict[str, str], actions: list[tuple[str, str]], timeout: int) -> tuple[dict[tuple[str, str], tuple[int, int, str] | None], list[str]]:
    """`directory` のモデルの本体ごとに `-coverage 1` で走らせ、(行為 → `action_count` の結果, 走らせられなかった説明)。

    一覧のファイルを spec-loop の走らせ直しと同じ一時ディレクトリ（`check-tlc.py` の `owned_dir`・`record_group`）に写し、
    `for_verdict` の呼び方に `-coverage 1` を足して `run_model` で走らせる（呼び方は写さない）。本体ごとの見出しは足し合わせる。"""
    controls = module.baseline.FILE.findall(records_.get("陽性対照のファイル", ""))
    models = module.baseline.FILE.findall(records_.get("モデルのファイル", ""))
    names = list(dict.fromkeys(models + controls))
    bodies = [n for n in module.entries(models) if n not in module.entries(controls)]
    headers: list = []
    problems: list[str] = []
    runs = f"{module.tlc.for_verdict(call)} {COVERAGE_OPTION}"
    # spec-loop の走らせ直しと同じ一時ディレクトリの頭と記録——SIGKILL の後に残った TLC とディレクトリを、次の走らせ直しの回収が見つける（#1600）
    with module.tlc.owned_dir(module.PREFIX) as tmp:
        group = module.tlc.record_group(tmp)
        for body in bodies:
            where = Path(tempfile.mkdtemp(dir=tmp))
            for name in names:
                (where / name).write_bytes((directory / name).read_bytes())
            rc, out = module.tlc.run_model(runs, str(where), body, timeout, started=group)
            found = coverage_headers(out)
            if rc != 0 or module.tlc.GOOD_MARK not in (out or "") or found is None:
                problems.append(f"本体 {body}.tla の {COVERAGE_OPTION} の回が通らないか（時間切れなら --timeout を上げて当て直す）、"
                                f"行為ごとの回数を出さなかった（終了コード {rc}）: {module.tlc.tail(out)}")
                continue
            headers += found
    if problems:
        return {}, problems
    texts = model_texts(module, directory, records_)
    return {action: action_count(module, action, texts, headers) for action in actions}, []


def vacuous(module, call: str, saved: Path, code: Path, records_: dict[str, str], actions: list[tuple[str, str]], timeout: int) -> tuple[list[str], list[str]]:
    """(書き直した行為のうち、コードのモデルの到達できる状態で 1 回も起きない・起きた回数を読めないものの説明, 起きた行為の注記)。前が空なら全部起きた（#1896）。

    コードのモデルで 0 回の行為があれば、保存したモデルにも同じ回を当てる——保存したモデルでも 0 回なら、周の書き直しの誤りではなく
    保存したモデルの構成で届かない行為なので、別の説明にする（どちらも `判定できなかった`）。"""
    if not actions:
        return [], []  # 写したまま（書き直した行為が無い）——保存したモデルと同じで、空振りは spec-loop の陽性対照が見る
    counts, failed = coverage(module, call, code, records_, actions, timeout)
    if failed:
        return [f"空振りを確かめられない: {line}" for line in failed], []
    problems: list[str] = []
    notes: list[str] = []
    zero = [t for t in actions if counts[t] is not None and counts[t][1] == 0]
    saved_counts, saved_failed = coverage(module, call, saved, records_, zero, timeout) if zero else ({}, [])
    for target in actions:
        found = counts[target]
        action = target[1] if sum(other[1] == target[1] for other in actions) == 1 else f"{target[0]}!{target[1]}"
        if found is None:
            problems.append(f"空振りを確かめられない: 書き直した行為「{action}」の起きた回数が {COVERAGE_OPTION} の出力に無い"
                            "（行為の見出しも、本体の選択肢の内側の行為の見出しも、行為を連言に持つ分岐の見出しも無い——TLC の出力の形が違うか、読めない形の行為）")
            continue
        distinct, total, via = found
        if total == 0:
            before = saved_counts.get(target)
            if saved_failed or before is None:
                why = "保存したモデルの回数を読めない: " + " / ".join(saved_failed) if saved_failed else "保存したモデルの回数を読めない"
                problems.append(f"空振り: 書き直した行為「{action}」が、コードのモデルの到達できる状態で 1 回も起きない（{COVERAGE_OPTION} で 0{via}）——{why}")
            elif before[1] == 0:
                problems.append(f"空振りを確かめられない: 書き直した行為「{action}」は保存したモデルでも 1 回も起きない（{COVERAGE_OPTION} で 0）"
                                "——周の書き直しではなく保存したモデルの構成で届かない行為（spec-loop で見る）")
            else:
                problems.append(f"空振り: 書き直した行為「{action}」が、コードのモデルの到達できる状態で 1 回も起きない（{COVERAGE_OPTION} で 0{via}。"
                                f"保存したモデルでは {before[1]} 回）——ガードが常に偽になっていないかを見る")
        elif distinct == 0:
            notes.append(f"空振りでない: 書き直した行為「{action}」が {total} 回起きた（{COVERAGE_OPTION}{via}）"
                         "——ただし新しい状態を 1 つも作らない（既に在る状態に戻るだけの行為でもこうなる。状態を変えない書き直しでないかを見る）")
        else:
            notes.append(f"空振りでない: 書き直した行為「{action}」が {total} 回起きた（{COVERAGE_OPTION}{via}）")
    return problems, ([] if problems else notes)


def checked_target(target: Path, code: Path, root: Path) -> None:
    """渡されたのが正本の対象の記録そのものでなければ Unjudged（`rerun` と `formal-trace.py match` が使う）。"""
    if not target.is_dir() or not code.is_dir():
        raise Unjudged(f"{target if not target.is_dir() else code}: ディレクトリでない")
    models = find_models(root)
    if target.name not in models or models[target.name].resolve() != target.resolve():
        where = models[target.name] if target.name in models else "（無い）"
        raise Unjudged(f"{target}: 正本の対象「{target.name}」の記録（番号が最大の版）でない——{where} を渡す（#1178 の 1 パス目の指摘）")


def points_at(path: Path, names: set[str]) -> bool:
    """この版の中間表現に、`names` のどれかを `trace.formal` で指すものがあるか。JSON として読めなければ、文字があるかで見る。"""
    raw = path.read_bytes()
    if b'"trace"' not in raw:
        return False
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return b'"formal"' in raw and any(f'"{name}"'.encode() in raw or json.dumps(name).encode() in raw for name in names)
    features = data.get("features") if isinstance(data, dict) else None
    cases = [case for f in (features if isinstance(features, list) else []) if isinstance(f, dict) and isinstance(f.get("cases"), list) for case in f["cases"]]
    traces = [case.get("trace") for case in cases if isinstance(case, dict)]
    return any(isinstance(t, dict) and isinstance(t.get("formal"), str) and t["formal"] in names for t in traces)


def trace_cases(spec_loop: Path | None, canon: Path, names: set[str]) -> dict[str, dict[str, list[list[str]]]]:
    """正本の中間表現（版を重ねた全体）の、対象 → トレースのケースの id → 段の順（#2129）。

    重ね方は spec-loop の `merge-versions.py` の `merge` を読み込む——写さない。**`names`（周が触れた対象）を指すトレースのケースがどの版にも無ければ、重ねずに空を返す**——
    そういう正本では、重ねられない正本でも今までと同じに動く。"""
    docs = canon / canon_dir(canon)
    texts = [p for p in sorted(docs.glob("v*/spec/spec_ir.json")) if VERSION.fullmatch(p.parent.parent.name)] if docs.is_dir() else []
    if not any(points_at(p, names) for p in texts):
        return {}
    script = (spec_loop or Path()) / "scripts" / "merge-versions.py"
    if spec_loop is None or not script.is_file():
        raise Unjudged(f"{script}: 無い——トレースのケースを読むのに、spec-loop の版の重ね方が要る（--spec-loop）")
    spec = importlib.util.spec_from_file_location("merge_versions", script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    try:
        problems, _, whole, _ = module.merge(docs)
    except module.Unreadable as e:
        problems = [str(e)]
    if problems:
        raise Unjudged(f"{docs}: 版を重ねられないので、トレースのケースを持つ対象が決まらない: {problems[0]}")
    found: dict[str, dict[str, list[list[str]]]] = {}
    for feature in whole.features.values():
        for case in feature.get("cases") or []:
            trace = case.get("trace") if isinstance(case, dict) else None
            if isinstance(trace, dict) and isinstance(trace.get("formal"), str) and isinstance(trace.get("steps"), list):
                found.setdefault(trace["formal"], {})[str(case.get("id"))] = trace["steps"]
    return found


def rerun(target: Path, code: Path, spec_loop: Path | None, canon: Path | None, intended: bool, timeout: int) -> tuple[int, list[str]]:
    module = load_spec_loop(spec_loop)
    root = canon or repo_root()
    checked_target(target, code, root)
    saved_records = records(module, target)
    if not mapping(module, target, saved_records):
        raise Unjudged(f"{target}: 実装の対応が無い（未実装・行が無い）——どの行為をコードに当てるか決まらない")
    lines: list[str] = []
    problems = weakened(module, target, code, saved_records)
    try:
        call, _, note = module.tlc.read_declarations(root)
    except module.tlc.Unknown as e:
        call, note = None, str(e)
    if call is None:
        lines.append(f"注記: {note}")
    if problems:
        lines += [f"弱めた違い: {p}" for p in problems]
        result = UNKNOWN
    else:
        saved_verdict, saved_lines = module.rerun(call, target, timeout)
        lines += [f"保存したモデル: {line}" for line in saved_lines]
        if saved_verdict != module.PASS:
            lines.append(f"保存したモデルが「{module.PASS}」でない（{saved_verdict}）——比べる基準が壊れている。spec-loop で直す")
            result = UNKNOWN
        else:
            code_verdict, code_lines = module.rerun(call, code, timeout)
            lines += [f"コードのモデル: {line}" for line in code_lines]
            if code_verdict == module.PASS:
                # 本体で反例なしでも、書き直した行為が起きなければ性質は自明に成り立つ——空振りを確かめる（#1896）
                empty, fired = vacuous(module, call, target, code, saved_records, rewritten_actions(module, target, code, saved_records), timeout)
                lines += [f"コードのモデル: {line}" for line in empty + fired]
                result = UNKNOWN if empty else NO_COUNTEREXAMPLE
            elif code_verdict == module.COUNTEREXAMPLE:
                result = MODEL_DRIFT if intended else CODE_BUG
            else:
                result = UNKNOWN
    lines.append(f"{LINE_KEY} {target.name} {result}")
    return {NO_COUNTEREXAMPLE: 0, CODE_BUG: 1, MODEL_DRIFT: 1, UNKNOWN: 4}[result], lines


def plan_lines(plan: Path) -> tuple[dict[str, list[str]], bool, dict[str, list[str]]]:
    """計画ファイルの (対象 → 再検査の結果の並び, `正本に起票する行:` があるか, 対象 → 記録との照合の結果の並び)。コードフェンスの中は数えない。"""
    try:
        text = plan.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise Unjudged(f"{plan}: 読めない（{e}）")
    found: dict[str, list[str]] = {}
    traced: dict[str, list[str]] = {}
    rows, declares = [], []
    fence = None  # 開いた印。閉じは同じ文字で同じ長さ以上の印だけの行（check-spec-writeback.py の scan と同じ読み方）
    for line in text.splitlines():
        f = FENCE.match(line)
        if f:
            mark = f.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence) and not line.strip()[len(mark):].strip():
                fence = None
            continue
        if fence is not None:
            continue
        m = PLAN_LINE.match(line)
        if m:
            found.setdefault(m.group(1), []).append(m.group(2))
        t = TRACE_LINE.match(line)
        if t:
            traced.setdefault(t.group(1), []).append(t.group(2))
        w = WRITEBACK_LINE.match(line)
        if w and w.group(1):
            rows.append(w.group(1))
        d = DECLARE_LINE.match(line)
        if d:
            declares.append(d.group(1))
    # モデルのずれは性質を変える——中身のある起票の行と、`仕様の振る舞い: 変える` の申告がそろうときだけ戻したと読む
    return found, bool(rows) and declares == ["変える"], traced


def trace_verdict(where: str, name: str, cases: dict[str, list[list[str]]], results: list[str]) -> tuple[list[str], list[str]]:
    """(止める説明, 止めない説明)。トレースのケースを持つ対象の、記録との照合の行（#2129）。再検査の結果とは別に見る——どちらかが止めれば止まる。"""
    if not results:
        return [f"{where}: トレースのケース（{'・'.join(cases)}）を持つのに、計画に「{TRACE_KEY} {name} <結果>」の行が無い——formal-trace.py で照らして写す（references/formal-trace.md）"], []
    if len(results) > 1:
        return [f"{where}: 記録との照合の行が {len(results)} 本ある——1 本にする"], []
    if results[0] == NOT_REPRODUCED:
        return [f"{where}: 記録との照合が {NOT_REPRODUCED}——コードのモデルを今のコードに合わせて書き直し、rerun と照合をやり直してから PR を作る（references/formal-trace.md）"], []
    if results[0] == NOT_LIT:
        return [], [f"{where}: 記録との照合が {NOT_LIT}——PR コメントで渡し、関門が確かめる（緑ではない）"]
    if results[0] == REPRODUCED:
        return [], [f"{where}: 記録との照合は {REPRODUCED}"]
    return [f"{where}: 記録との照合の結果「{results[0]}」が {REPRODUCED}・{NOT_REPRODUCED}・{NOT_LIT} のどれでもない"], []


def saved_model_changes(base: str, canon: Path | None) -> list[str]:
    """周の差分が、保存したモデル（README.md の 2 行のほか）を変えた・消していないか。正本が別のリポジトリなら見ない。

    base の時点のモデルも数える——周がモデルのディレクトリ・README.md を消すと、今の木だけでは「モデルが無い」になる（#1178 の 2 パス目）。
    """
    root = repo_root()
    if canon is not None and canon.resolve() != root.resolve():
        return []
    changed = changed_files(base)
    now = {name: directory.resolve().relative_to(root.resolve()).as_posix() for name, directory in find_models(root).items()}
    at_base = base_models(base, canon)
    problems = []
    for name, rel in sorted(set(now.items()) | set(at_base.items())):
        if not (root / rel / "README.md").is_file():
            problems.append(f"{name}: 周の差分が保存したモデル {rel}/README.md を消した——モデルは spec-loop で直す")
            continue
        for path in sorted(p for p in changed if p.startswith(rel + "/")):
            if path != f"{rel}/README.md":
                problems.append(f"{name}: 周の差分が保存したモデルのファイル {path} を変えた——モデルは spec-loop で直す（周が書いてよいのは README.md の {'・'.join(SYNC_ITEMS)} だけ）")
            elif not readme_rows_kept(base, path, root / path):
                problems.append(f"{name}: 周の差分が {path} の {'・'.join(SYNC_ITEMS)} のほかの行を変えた——モデルは spec-loop で直す")
    return problems


def readme_rows_kept(base: str, rel: str, now: Path) -> bool:
    """base の時点の記録の表と今の表が、2 行のほかで同じか（base に無ければ新しく足したモデル——変えたと読む）。"""
    proc = subprocess.run(["git", "show", f"{base}:{rel}"], capture_output=True, text=True)
    if proc.returncode != 0:
        return False
    def rows(text: str) -> list[str]:
        return [line.strip() for line in text.splitlines()
                if line.strip().startswith("|") and line.strip().split("|")[1].strip() not in SYNC_ITEMS]
    try:
        return rows(proc.stdout) == rows(now.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False


def check(plan: Path, base: str, spec_loop: Path | None, canon: Path | None) -> tuple[int, list[str]]:
    hits, notes = touched(base, spec_loop, canon)
    problems = saved_model_changes(base, canon)  # 触れたモデルが 0 件でも見る（#1178 の 2 パス目）
    if not hits:
        notes.append("触れたモデルは無い——再検査の行は求めない")
        return (1, notes + problems) if problems else (0, notes)
    found, writeback, traced = plan_lines(plan)
    cases = trace_cases(spec_loop, canon or repo_root(), {name for name, _, _ in hits})
    lines = list(notes)
    for name, _, files in hits:
        results = found.get(name, [])
        where = f"{name}（触れた対応のファイル: {', '.join(files)}）"
        if not results:
            problems.append(f"{where}: 計画に「{LINE_KEY} {name} <結果>」の行が無い——formal-sync.py rerun で走らせ直して写す（references/formal-sync.md）")
        elif len(results) > 1:
            problems.append(f"{where}: 再検査の行が {len(results)} 本ある——1 本にする")
        elif results[0] not in RESULTS:
            problems.append(f"{where}: 結果「{results[0]}」が {'・'.join(RESULTS)} のどれでもない")
        elif results[0] == CODE_BUG:
            problems.append(f"{where}: {CODE_BUG}——コードを直して走らせ直し、行を書き直してから PR を作る")
        elif results[0] == MODEL_DRIFT and not writeback:
            problems.append(f"{where}: {MODEL_DRIFT} なのに計画に中身のある「{WRITEBACK_KEY}」の行と「仕様の振る舞い: 変える」の申告がそろっていない——性質を変えたことを正本に戻す（references/spec-writeback.md）")
        elif results[0] == UNKNOWN:
            lines.append(f"{where}: {UNKNOWN}——PR コメントで渡す（緑ではない）")
        else:
            lines.append(f"{where}: {results[0]}")
        if name in cases:
            stops, says = trace_verdict(where, name, cases[name], traced.get(name, []))
            problems += stops
            lines += says
    if problems:
        return 1, lines + problems
    return 0, lines


def since(commit: str, files: list[str]) -> tuple[str, str]:
    """(区分, 説明)。対応を確かめたコミットから HEAD までに、対応のファイルを変えたか（#1897）。"""
    probe = subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True, text=True)
    if probe.returncode != 0:
        if "ambiguous" in probe.stderr:
            return UNVERIFIED, f"対応を確かめたコミット {commit} が複数のコミットに当たる（短い SHA が曖昧）——長い SHA を書いて当て直す"
        return UNVERIFIED, f"対応を確かめたコミット {commit} が手元のリポジトリに無い（取っていない・別のリポジトリ・消えた）——比べる起点が無い"
    full = git("rev-parse", f"{commit}^{{commit}}").strip()
    specs = [f":(top,literal){f}" for f in files]
    differ = [n for n in git("diff", "--name-only", "--no-renames", "-z", full, "HEAD", "--", *specs).split("\0") if n]
    absent = [f for f in files if subprocess.run(["git", "cat-file", "-e", f"HEAD:{f}"], capture_output=True).returncode != 0]
    if full != git("rev-parse", "HEAD").strip() and subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", full], capture_output=True).returncode == 0:
        return UNVERIFIED, f"HEAD が対応を確かめたコミット {commit} より古い（確かめた変更が HEAD に入っていない——古い checkout・リリースの枝）——確かめたコミットを含む HEAD で当て直す"
    if subprocess.run(["git", "merge-base", "--is-ancestor", full, "HEAD"], capture_output=True).returncode != 0:
        # squash でマージすると、確かめたコミット（PR の先端）は既定ブランチの祖先にならない——中身で比べる（references/formal-sync.md の手順 5）
        if differ:
            return DRIFT, f"対応を確かめたコミット {commit} は HEAD の祖先でない（squash で入ったなど）——中身で比べて、対応のファイルが違う: {', '.join(differ)}"
        if absent:
            return UNVERIFIED, f"対応のファイル（{', '.join(absent)}）が HEAD にも確かめたコミットにも無い（対応が古いか誤り）——対応を書き直して走らせ直す"
        return ALIGNED, f"対応を確かめたコミット {commit} は HEAD の祖先でない——中身で比べて、対応のファイル（{', '.join(files)}）は同じ"
    # --full-history: 横の枝で変えて戻した変更も数える（既定の単純化は、マージの結果が第一の親と同じなら横の枝をたどらない）
    commits = [c for c in git("log", "--full-history", "--no-merges", "--no-renames", "--format=%h %s", f"{full}..HEAD", "--", *specs).splitlines() if c.strip()]
    if not commits and absent:
        return UNVERIFIED, f"対応のファイル（{', '.join(absent)}）が HEAD にも確かめたコミットにも無い（対応が古いか誤り）——対応を書き直して走らせ直す"
    if commits:
        same = "" if differ else "（中身は同じ——変えて戻した）"
        return DRIFT, (f"対応を確かめたコミット {commit} から HEAD までに、対応のファイルを変えたコミットが {len(commits)} 件{same}: " + "・".join(commits)
                       + (f"（変わったファイル: {', '.join(differ)}）" if differ else ""))
    return ALIGNED, f"対応を確かめたコミット {commit} から HEAD までに、対応のファイル（{', '.join(files)}）を変えたコミットは無い"


def drift(spec_loop: Path | None, canon: Path | None) -> tuple[int, list[str]]:
    """正本の全部のモデルについて、対応を確かめたコミットから HEAD までのずれを一覧にする（#1897）。周の差分は見ない。"""
    root = repo_root()
    models = find_models(canon or root)
    if not models:
        return 0, [f"形式検査のモデルが無い（{(canon or root) / canon_dir(canon or root)}/v<n>/spec/formal/<対象>/README.md）——見直すものは無い"]
    module = load_spec_loop(spec_loop)
    if not hasattr(module, "tlc_bodies") or not hasattr(module.baseline, "check_sync"):
        raise Unjudged(f"{spec_loop}: spec-loop が古い（check-formal-rerun.py に tlc_bodies が無い——#1897 より前の版）")
    lines: list[str] = []
    counts = {DRIFT: 0, UNVERIFIED: 0}
    for name, directory in models.items():
        try:
            found = records(module, directory)
            if not module.tlc_bodies(found)[0]:  # 対応の行を読む前に——TLC でないモデルの対応の形の崩れで、見直すに数えない
                lines.append(f"{NOT_TLC}: {name}——本体に TLC のモデル（同じ名前の .tla と .cfg）が無い。実装に当てない（{directory}）")
                continue
            entries = mapping(module, directory, found)
            # 片方だけの行・SHA でないコミット（HEAD・main など）・未実装の食い違いは、比べる起点にしない
            problems = module.baseline.check_sync(directory, found)
            commit = found.get(SYNC_ITEMS[1])
            if problems:
                kind, detail = UNVERIFIED, f"記録の対応の形が違う（{'; '.join(problems)}）——formal-baseline.py check を当てる"
            elif found.get(SYNC_ITEMS[0]) is None or commit is None:
                kind, detail = UNVERIFIED, f"記録に「{SYNC_ITEMS[0]}」「{SYNC_ITEMS[1]}」の行が無い（#1178 より前のモデル）——実装を読んで対応を書き、走らせ直す"
            elif not found.get(SYNC_ITEMS[0]) or not commit:
                kind, detail = UNVERIFIED, f"記録の「{SYNC_ITEMS[0]}」か「{SYNC_ITEMS[1]}」の値が空——formal-baseline.py check を当てる"
            elif not entries or commit == UNIMPLEMENTED:
                kind, detail = UNVERIFIED, f"対応が「{UNIMPLEMENTED}」のまま——実装が入ったかは決まらない。入っていれば対応を書き、走らせ直す"
            else:
                kind, detail = since(commit, sorted({path for _, path, _ in entries}))
        except Unjudged as e:  # 1 つの記録が読めない・git が失敗しても、ほかのモデルの見直しを止めない——黙って外さず確かめていないに出す
            kind, detail = UNVERIFIED, f"記録が読めないか比べられない（{e}）"
        if kind in counts:
            counts[kind] += 1
        lines.append(f"{kind}: {name}——{detail}（{directory}）")
        if kind == DRIFT:
            extra = f" --canon {shlex.quote(str(canon))}" if canon else ""
            lines.append(f"  走らせ直す: python3 {shlex.quote(str(Path(__file__).resolve()))} rerun {shlex.quote(str(directory))} --code-model <書いたコードのモデル>"
                         f" --spec-loop {shlex.quote(str(spec_loop))}{extra}")
    total = sum(counts.values())
    lines.append(f"見直すモデル: {total} 件（{DRIFT} {counts[DRIFT]}・{UNVERIFIED} {counts[UNVERIFIED]}）")
    return (3 if total else 0), lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="形式検査のモデルと実装を揃えておく（#1178）")
    sub = parser.add_subparsers(dest="command")
    t = sub.add_parser("touched")
    t.add_argument("base")
    d = sub.add_parser("drift")
    r = sub.add_parser("rerun")
    r.add_argument("target", type=Path)
    r.add_argument("--code-model", type=Path, required=True)
    r.add_argument("--intended", action="store_true")
    r.add_argument("--timeout", default="600")
    c = sub.add_parser("check")
    c.add_argument("plan", type=Path)
    c.add_argument("base")
    for p in (t, d, r, c):
        p.add_argument("--spec-loop", type=Path)
        p.add_argument("--canon", type=Path)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    try:
        if args.command == "touched":
            hits, notes = touched(args.base, args.spec_loop, args.canon)
            code, lines = 0, notes + [f"触れたモデル: {name}（{', '.join(files)}）——{directory}" for name, directory, files in hits]
            if not hits:
                lines.append("触れたモデルは無い")
            else:
                cases = trace_cases(args.spec_loop, args.canon or repo_root(), {name for name, _, _ in hits})
                lines += [f"記録との照合が要る: {name}（トレースのケース {'・'.join(cases[name])}）——references/formal-trace.md" for name, _, _ in hits if name in cases]
        elif args.command == "drift":
            code, lines = drift(args.spec_loop, args.canon)
        elif args.command == "rerun":
            if not args.timeout.isdigit() or int(args.timeout) < 1:
                raise Unjudged(f"--timeout は 1 以上の整数: {args.timeout!r}")
            code, lines = rerun(args.target, args.code_model, args.spec_loop, args.canon, args.intended, int(args.timeout))
        elif args.command == "check":
            code, lines = check(args.plan, args.base, args.spec_loop, args.canon)
        else:
            parser.print_usage(sys.stderr)
            return 2
    except Unjudged as e:
        print(f"判定できない: {e}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も 2（判定できない）。トレースバックの 1 に化けさせない
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定できない", file=sys.stderr)
        sys.exit(2)
