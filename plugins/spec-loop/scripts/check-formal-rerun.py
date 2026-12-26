#!/usr/bin/env python3
"""保存した TLC のモデル（`spec/formal/<対象>/`）の本体と陽性対照を、正本の `CLAUDE.md` の呼び方で走らせ直し、抜ける条件 4 を判定し直す（#1044）。

usage:
    python3 check-formal-rerun.py <正本リポジトリの根> <spec/formal/<対象> のディレクトリ>... [--timeout <秒>] [--report <報告のファイル>] [--cache | --no-cache [--no-cache-reason <理由>]] [--jobs <N>]
    python3 check-formal-rerun.py --wait <報告のファイル> [--slice <秒>]

**読むだけ**——正本リポジトリに書かない。モデルは一時ディレクトリへ写して走らせ、終わったら消す（TLC の `states/` を正本に残さない）。
**走らせる 1 回ごとに別の一時ディレクトリへ写す**（#1346。下の「何を走らせるか」）。
**止められても片付ける**（#1600）——SIGTERM・SIGINT・SIGHUP を受けたら TLC のプロセスグループを止め、一時ディレクトリを消して 128+信号の番号で終わる。
一時ディレクトリの名前は `spec-loop-formal-rerun-<pid>-<乱字 8 文字>` で、起動時に持ち主の居ない残り（SIGKILL で片付けが走らなかったもの）を回収する。
信号と回収の決まり（親が無視にした信号・回収する名前の形・TLC が走り続けているとき）は同梱の `check-tlc.py` の「一時ディレクトリと信号の部品」を正とする（読み込んで使う——写さない）。

**決まりの正は `references/tree.md` の「形式検査のモデル」（記録の項目）と `references/spec-exit.md` の条件 4 である**（このプラグインの中にある）。
記録（`README.md`）の読み方は同梱の `formal-baseline.py` の `read_records`、TLC の呼び方の読み方・走らせ方・判定の文字列は同梱の
`check-tlc.py` のもの（読み込んで使う——写さない）。

## なぜ在るのか（#1044）

条件 4 は Formal Checker が TLC の出力と陽性対照を根拠にするが、**検査器を走らせて結果を書き写すのはモデル**だった。
`check-tlc.py` は呼び方が通るかを確かめるだけで、保存したモデルを走らせ直して判定し直すものは無かった。

## 何を走らせるか

- **本体**: 記録の `モデルのファイル` の一覧の `.tla` のうち、同じ名前の `.cfg` も一覧にあるもの（1 つ以上）。陽性対照・到達の確かめの一覧にもある名前は本体に数えない。
- **陽性対照**: 記録の `陽性対照のファイル` の一覧の同じ形のもの（1 つ以上）——本体の性質を 1 つずつわざと壊したモデル。
- **到達の確かめ**（任意。#1949）: 記録の `到達の確かめのファイル` の一覧の同じ形のもの——正常な状態に届くことを確かめたモデル。反例が出ることを見るが、**性質の陽性対照には数えない**。
  陽性対照の一覧と同じ名前があれば判定できなかった。
- **本体の性質**（#1949）: 本体の `.cfg` が（注釈の外で）`INVARIANT`・`INVARIANTS`・`PROPERTY`・`PROPERTIES` に挙げる名前（読み方は同梱の `formal-baseline.py` の `checked_properties`）。
  **性質ごとに、その性質の名前で違反を出す陽性対照が要る**——不変条件・行為の性質は `Invariant <名前> is violated`・`Action property <名前> is violated`、時相の性質は v1.8.0 の `Temporal property <名前> was violated`。
  名前を出さない TLC 2.19 の `Temporal properties were violated` は、陽性対照の `.cfg` の時相の性質がちょうど 1 つのときだけ、その性質の違反と読む。行き止まり（`Deadlock reached`）はどの性質の違反でもない。
- 全部の一覧のファイルを一時ディレクトリに写し、呼び方の後ろに `<名前>.tla` を足して、そのディレクトリで `sh` に渡す（`check-tlc.py` と同じ）。
  **本体・陽性対照の 1 回ごとに、一覧のファイルを別の空の一時ディレクトリへ写して走らせる**（#1346）——TLC は作業ディレクトリに `states/<yy-MM-dd-HH-mm-ss>`（秒の単位の名前）を作り、
  時相の性質の違反・構文の誤りで終わった回はそれを残す（TLC 2.19 で確かめた。不変条件の違反・行き止まり・通った回は消した）。同じディレクトリで続けて走らせると、次の回が同じ秒に起動したとき
  `util.FileUtil.makeMetaDir` で検査の前に落ち（`… but that directory already exists.`）、陽性対照なら「空振りの疑い」と読み違える。
  正式版の v1.8.0 は不変条件の違反・行き止まりの回も `states/` を残し（名前はミリ秒まで——`states/26-12-09-14-48-51.988`）、違反の回には
  反例をたどる仕様（`<名前>_TTrace_<数>.tla`・`.bin`）も作業ディレクトリに書く（#1892 で確かめた）——どれも 1 回ごとの一時ディレクトリに書かれ、正本には残らない。
- **複数ワーカーで走らせる**（#1602）——呼び方の行に `-workers` の語が無ければ、後ろに `-workers auto` を足す（有れば足さない）。判定（`満たす`／`反例あり`）は経路に依らない。
  反例で止まった回の状態数はワーカーの数で変わる（重さの注記。判定には使わない）。決まりと実測は同梱の `check-tlc.py` の「ワーカーの数と指紋」を正とする。
- **保存した `.cfg` のまま走らせる**——`PROPERTY`（時相の性質）を外して速くしない（外すと判定が弱くなる。`references/tree.md` の「保存したモデルを CI で走らせ続ける」）。

## キャッシュ（`--cache`。#1881）

**`--cache` を付けたときだけ**、本体・陽性対照の 1 回ごとに同梱の `tlc-cache.py` の `run` で走らせる——入力（一覧のファイルのバイト・呼び方と足したオプション・呼び方に名の出る TLC のファイル）の指紋が
前の回と同じなら TLC を起こさず、記録した終了コードと出力から判定する。行の重さの注記の中に `キャッシュから（指紋 …・記録 …・記録した回の検査 … 秒）`・`走らせて記録した（指紋 …）`・
`キャッシュを使わない（理由）` のどれかを足す。**判定・終了コード・行の並びは変えない。** 付けなければ前と同じ（記録も読みもしない）——正本の CI の雛形と dev-loop の `formal-sync.py` は付けない。
**環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT` が `1` なら、`--cache` を付けなくても付けたのと同じにする**（#1980）——autopilot の外側のループ（`autopilot-loop.py`）が起こす `claude` に渡し、
判定役・親がオプションを付け忘れた走らせ直しも記録に当てる。**`--no-cache` を付ければ、環境変数に依らず使わない**（正本の CI の雛形は付ける）。`--cache` と `--no-cache` を両方付けたら 2。
**この環境変数の下では、`--no-cache` に `--no-cache-reason <理由>` が要る**（#2177。無ければ TLC を起こさずに 2。CI では求めない。決まりは `tlc-cache.py` の docstring を正とする）。
環境変数を読むのは CLI だけで、`rerun` を関数で呼ぶ dev-loop の `formal-sync.py` の既定（使わない）は変わらない。
指紋・置き場所・使ってよい回と使わない回は `tlc-cache.py` の docstring を正とする。

## 陽性対照を並列に走らせる（`--jobs`。#1881）

**`--jobs <N>`（1 以上の整数。既定 1）を付けると、陽性対照を N 本ずつ並列に走らせる**——陽性対照・到達の確かめはどれもすぐに反例で止まる小さい検査で、直列に回すと JVM の起動と合わせて積み上がる。
**本体は直列のまま**（本体は `-workers auto` で既に全部のコアを使う）。**判定・終了コード・行の並びは `--jobs 1` と同じ**——結果を一覧の順に並べてから書く（行の秒だけは回ごとに違う）。陽性対照の名前が一覧に重なっていれば直列で回す（`--cache` の注記が終わる順で変わるので）。
**ただし本物の TLC では、並べた検査が CPU を奪い合うので、直列で `--timeout` の境にある回は並列では時間切れ（判定できなかった）になりうる**——その回は `--jobs` を外して走らせ直す。
並列の回も 1 回ごとに別の空の一時ディレクトリで、`--timeout` は 1 回ごとに効き、呼び方（足す `-workers auto` を含む）も `--cache` の指紋も変えない。
止められたら（信号・1 本の想定外の例外。起こしている途中・止めている途中に届いた信号も）、走っている検査器のプロセスグループを全部止め終えてから片付け、最初に止めた理由で終わる（例外で止めている途中に届いた信号では 2——2 回目以降の信号は無視。終わって回収したグループには送らない）。TLC のプロセスグループの記録は 1 行ずつ足す（同梱の `check-tlc.py` の `record_group`）——SIGKILL の後の回収は、どれか 1 つでも走っていれば消さない。
**付けなければ前と同じ直列**——正本の CI の雛形と、`rerun` を読み込む dev-loop の `formal-sync.py`（`rerun` の `jobs` の既定は 1）は付けない。
何本にするかは呼ぶ側が決める（判定役の回の目安は `references/formal-tlc.md`）。陽性対照もそれぞれ `-workers auto` で走るので、N を上げるとコアの数より多いスレッドが同時に動く。

## 重さの注記（#1339）

走らせたモデルごとの行の終わりに `（状態数 <m>・<秒> 秒）` を付ける——状態数は TLC の出力の最後の `<m> distinct states found` の数（進み具合の行の 3 桁ごとの区切り `,`・`.`・U+00A0・U+202F は外す）、秒はこのスクリプトが測った経過時間。
**時間切れ・重いモデルの切り分け**（状態数が多いのか、少ないのに遅いのか）の材料で、**判定と終了コードには使わない**。読めなければ `状態数は読めなかった` と言う。
時間切れの回の状態数は、そこまでの進み具合の行の数（全体より少ない）。状態数を見た後に何を試すかは `references/formal-tlc.md` の「検査が重いとき」を正とする。

## 判定（対象ごと）

| 判定 | 条件 |
| --- | --- |
| `満たす` | 本体がどれも終了コード 0 で `No error has been found` を出し、陽性対照がどれも本体の性質のどれかの違反を名前で出し（#1949）、本体の性質がどれもいずれかの陽性対照に破られ、到達の確かめがどれもその設定の性質の違反を名前で出した（#1949） |
| `反例あり` | 本体のどれかが違反の印を出した |
| `判定できなかった` | 上のどれでもない——**陽性対照が違反の印を出さない（空振り）**・**陽性対照の無い本体の性質がある・本体の性質のどれの違反でもない陽性対照がある（行き止まりだけ・本体に無い性質の違反）・本体の設定が性質を 1 つも検査しない・到達の確かめが違反を出さない・同じ名前が陽性対照と到達の確かめの両方にある**（#1949）・**本体が通ったが、制約（`CONSTRAINT`）で刈ったまま時相の性質を検査した（TLC 2.19 の警告 `Declaring state or action constraints during liveness checking is dangerous` が出た。#1339。
警告を出さない v1.8.0 では、時相の性質を検査した行 `Implied-temporal checking--satisfiability problem has` が出て、`.cfg` が `CONSTRAINT`・`ACTION_CONSTRAINT`（複数形も。コメントの中は数えない）を宣言した。#1892）**・本体が通らず違反の印も出さない（構文の誤り・時間切れ）・TLC のモデルが一覧に無い・`陽性対照のファイル` が無いか TLC のモデルを含まない・一覧のファイルが無い・記録が読めない・呼び方の行が無い |

**違反の印**: `is violated`（不変条件。`check-tlc.py` の陽性対照と同じ）・`were violated`・`was violated`（時相の性質。`check-tlc.py` の `TEMPORAL_MARKS`——
v1.8.0 は性質 1 つの違反を `Temporal property <名前> was violated.` と書く。#1892）・`Deadlock reached`（行き止まり）。

## 前景の上限を超える回——報告のファイルと待ち（#1722）

Claude Code の Bash の前景は、`timeout` を渡さなければ既定の 120 秒で、渡しても上限の 600 秒で、長いコマンドを背景に移す
（dev-loop の cruise の `references/parallel.md` は、2.1.318 で `timeout` を 600000 にした前景の待ちが 180 秒で背景に移されたと記録している）。
対象の本体と陽性対照を全部続けて走らせると、保存したモデルが増えれば合計がそれを超え、**本体 1 本だけでも 600 秒を超える案件がある**
（#1722 の案件では本体 1 本が約 12 分。だからモデルごとに分けて呼ぶ形は採らない）。
**だから会話の中（判定役・spec-review の書く側）で走らせ直すときは、時間に依らず背景で起こし、前景では区切った時間だけ待つことを繰り返す**——
「待つ」と言ってターンを終えない（背景の完了の通知は届かないことがある）。CI のように前景の上限の無いところでは、`--report` を付けずに走らせてよい。

- **`--report <ファイル>`**——出力（標準出力と標準エラー）を報告のファイルに書く。**1 行目に `__FORMAL_RERUN_PID__ <pid>`**、
  **終わったら最後の行に `__FORMAL_RERUN_DONE__ exit=<終了コード>`** を書く——通常の終わり（0・1・4）でも、信号で止められた回（128+信号の番号）でも、想定外の例外（2）でも。
  印の値はこのプロセスの終了コードと同じ（印を書いた後に届いた信号は捨てる）。**既にあるファイルには書かずに 2 で終わる**——起こすたびに新しい名前にする。
  名前を使い回したとき、既にあるファイルが終わった・止まった前の回の報告なら、別の名前（`<名前>.stale-<pid>-<時刻>`）へ移して名前を空ける
  （中身は書き換えない。同じ名前の `--wait` が前の回の印で 0 を返さず、6 になる）。報告のファイルでない・前の回がまだ走っているものは動かさない。
  ファイルを作れなかった・`--timeout` が違うなど、ファイルを作る前に止まった回はファイルが無い（待ちは 6）。作った後に出力を向けられなかった回は印 `exit=2` を書いて 2 で終わる。
- **`--wait <ファイル> [--slice <秒>]`**——区切りの時間（既定 100 秒。Bash の前景の既定の上限 120 秒に収まる）だけ報告のファイルを見て、状態を終了コードで返す。
  前景で素の 1 行で呼び、3 ならもう一度呼ぶ。**読むだけ**（ファイルを書かない・プロセスに信号を送らない）。

| コード | `--wait` の意味 | 次にすること |
| --- | --- | --- |
| 0 | 終わった（印がある）。走らせ直しの終了コードを `待ち: 終わった（走らせ直しの終了コード N）` の行で出す | 報告のファイルを読み、上の「終了コード」の表で N を読む |
| 3 | まだ走っている（印が無く、1 行目の pid のプロセスが居る） | もう一度 `--wait` を呼ぶ |
| 5 | 印が無いまま、1 行目の pid のプロセスが居ない——止まった（SIGKILL・落ちた） | 緑と読まない。判定できなかったとして扱い、報告のファイルの残りを読んで理由を書く |
| 6 | 起動の猶予（10 秒。区切りの時間がそれより短ければ区切りの時間）のあいだ報告のファイルが無かった——起動していない | 起こしたコマンドの出力を見る |
| 2 | 引数が違う・報告のファイルの 1 行目が PID の行でない（起動の猶予のあいだ空のまま・PID の行の書きかけのままも）・読めない | 繰り返さない。判定できなかったとして扱い、形を直す |

**起動の猶予**（#1980）——走らせる側は起こした直後に報告のファイルと PID の行を書くので、猶予の 10 秒を過ぎても無い・書かれないなら起動していない（起動が拒まれた・別の名前に書いた）。
区切りの時間の終わりまで待たずに 6・2 を返す——起動していない回に、区切りの 100 秒を失わない。終わった（印がある）なら、区切りの中でも直ちに 0 を返す（2 秒ごとに見る）。

**同じ形のファイルを書けば、`check-formal-rerun.py` でないコマンドも `--wait` で待てる**——判定役が TLC を直に走らせる長い回など（`references/formal-tlc.md` の「長く走る検査を待つ」）。
シェルなら `echo "__FORMAL_RERUN_PID__ $$" > <ファイル>; <コマンド> >> <ファイル> 2>&1; rc=$?; printf '\n__FORMAL_RERUN_DONE__ exit=%s\n' "$rc" >> <ファイル>` の形
（`$$` はこの 1 行を走らせるシェルの pid。印の前の改行は、出力が改行で終わらなくても印を行頭に置くため）。
**この 1 行をそのまま Bash の `run_in_background` で起こす——`&`・`( … ) &`・`nohup` で包まない**（包むと `$$` は呼び出しが返ると居なくなる外側のシェルの pid になり、走っている間も `--wait` が 5 を返す）。
**上限の無いコマンドは、起こす前に打ち切る時刻を決め、過ぎても 3 なら 1 行目の pid のプロセスとその子（TLC の java）を止めて、時間切れ（判定できなかった）として扱う**——`--wait` は打ち切らない。
**ファイルは `mktemp` で先に作らない**——名前だけを決める（`--report` は既にあるファイルに書かず、`--wait` は 1 行目の PID の行が起動の猶予のあいだ書かれなければ 2 にする）。
**判定役が TLC を直に走らせる回は、このシェルの 1 行の代わりに同梱の `tlc-cache.py <作業ディレクトリ> <名前> --call '<呼び方>' --report <ファイル>` を素の 1 行で起こす**（#1980。同じ印を書く——
`;`・`>>` を並べたシェルの 1 行は、非対話の許可に当たらず拒まれる）。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 渡した対象がどれも `満たす` |
| 1 | どれかが `反例あり`（条件 4 を満たさない） |
| 2 | 引数が違う・想定外の例外 |
| 4 | `反例あり` は無いが、どれかが `判定できなかった` |
| 128+信号の番号 | SIGTERM（143）・SIGINT（130）・SIGHUP（129）で止められた——判定していない。TLC を止め、一時ディレクトリを消した（#1600） |

## 何を守り、何を守らないか

守る:

| 守ること | 破る形 |
| --- | --- |
| 陽性対照で反例が出ないモデルを 0 にしない（4） | 何にでも「エラーなし」と言う呼び方・壊れたモデルを、反例なしと読む（Issue の受入基準 2） |
| 本体で反例が出たら 1 | 判定役が「反例なし」と書き写したモデルを通す |
| 本体が通らず違反も出さない（構文の誤り・時間切れ）なら 4 | 走っていないモデルを反例なしと読む |
| `陽性対照のファイル` が無い対象は 4 | 空振りでないことを確かめないまま 0 にする |
| 本体の性質ごとに、その性質の名前で違反を出す陽性対照が無ければ 4（#1949） | 自明な不変条件（`TRUE`）を足した本体を、ほかの性質の陽性対照か到達の確かめ 1 つで通す |
| 陽性対照は、本体の性質の名前の違反を出したものだけをその性質に数える——反例を出しても本体の性質のどれでもなければ（行き止まり・本体に無い性質）4（#1949） | 到達の確かめ・行き止まりを陽性対照の一覧に入れて空振りでない根拠にする |
| 到達の確かめ（`到達の確かめのファイル`）を走らせ、その `.cfg` が検査する性質の名前の違反を出さなければ 4（行き止まりだけ・初めの状態での違反（`… is violated by the initial state`）も 4）、出しても性質の陽性対照に数えない。陽性対照の一覧と重なれば 4（#1949） | 届かない到達の確かめを通す・何も許さない（初めの状態で止まる）モデルの行き止まり・初めの状態で破れる性質を「届いた」と読む・到達の確かめで性質の陽性対照を埋める |
| 本体の設定が性質（`INVARIANT`・`PROPERTY`）を 1 つも検査しなければ 4（#1949） | 何も検査しない本体を「反例なし」と読む |
| 名前を出さない時相の性質の違反（TLC 2.19）は、陽性対照の設定の時相の性質が 1 つのときだけその性質に数える（#1949） | 2 つの時相の性質を挙げた陽性対照 1 つで、片方しか破れていないのに両方を埋める |
| 制約で刈ったまま時相の性質を検査した本体の「反例なし」は 4（#1339。警告を出さない v1.8.0 では出力の行と `.cfg` から読む——#1892） | `CONSTRAINT` で刈った先の時相の性質の違反を隠したまま 0 にする |
| 呼び方の行が無ければ 4 | `PATH` の `tlc` で走らせる（探し方を `check-tlc.py` に揃える） |
| 一時ディレクトリで走らせる | 正本に `states/` と出力が残り、`formal-baseline.py check` が落ちる |
| 走らせる 1 回ごとに別の空の一時ディレクトリで走らせる（#1346） | 前の回が残した `states/<秒>` と同じ秒に起動した回が TLC の `makeMetaDir` で落ち、陽性対照を「空振りの疑い」・本体を「通らず、反例も出さなかった」と読む |
| 本体・陽性対照を、呼び方に `-workers` が無ければ `-workers auto` を足して走らせ、有れば足さない（#1602） | 利用者が設定しないと 1 ワーカーで走り、`PROPERTY` つきの本体が数倍遅い・利用者が絞った値を上書きする |
| `--cache` のときだけ `tlc-cache.py` で走らせ、どの行にもキャッシュの注記を付ける。付けなければ記録も読みもしない（#1881） | 変わっていないモデルを毎回走らせ直す・キャッシュから返した判定を走らせた判定と見分けられない・CI が手元の記録を読む |
| 環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` のとき `--cache` を付けた回と同じにし、`--no-cache` はそれに依らず使わない。両方のオプションは 2（#1980） | autopilot の判定役が `--cache` を付け忘れた走らせ直しを毎回 TLC で走らせる・CI の雛形が手元の環境変数で記録を読む |
| 1 回の検査を `--timeout` 秒で止める（プロセスグループごと） | 大きいモデルで待ち続ける |
| `--jobs N` の判定・終了コード・行の並びは `--jobs 1` と同じで（名前の重なる一覧は直列）、陽性対照は同時に高々 N 本・本体は直列（#1881） | 終わった順に行を書いて報告の並びが回ごとに変わる・N を超えて起こす・本体まで並べてコアを奪い合う |
| `--jobs` の回が止められたら（信号・1 本の想定外の例外。起こしている途中・止めている途中に届いた信号も）、走っている検査器を全部止め、止めた後に起きた回も起こした直後に止めてから片付け、終わって回収した検査器のグループには送らない（#1881） | 待ちの外の検査器が別のセッションで走り続け、一時ディレクトリを消した後も書き続ける・使い回された番号の無関係なグループを止める |
| `--jobs` は 1 以上の整数で、ほかは 2 | 0 本で何も走らせずに通す |
| 走らせたモデルごとに状態数と経過時間を出し、状態数が読めなければそう言う（#1339） | 時間切れのとき、状態数が多すぎたのか遅いだけなのかが出力から分からない・読めない回に数を作る（知らない桁区切りの数の最後の 3 桁を数と読む） |
| 状態数が読めなくても判定と終了コードを変えない | 診断の材料が無いことで、通るモデルを「判定できなかった」にする |
| SIGTERM・SIGINT・SIGHUP で、TLC のプロセスグループを止め、一時ディレクトリを消して 128+信号で終わる（親が無視にした信号は無視のまま。#1600） | 止められた実行が `$TMPDIR` に一時ディレクトリと java を残す |
| 片付けの途中に届いた信号の後も、自分の pid の一時ディレクトリを消し直す | 削除が途切れたディレクトリが残る |
| 信号の扱いを戻す入口に届いた信号でも、128+信号で終わる（#1600 の 2 パス目） | `finally` から上がる `Interrupted` がトレースバックの 1（反例あり）になる |
| 止められたことを言う 1 行が書けなくても（SIGHUP の後の閉じた端末）、128+信号で終わる | 120 で終わる |
| 起動時に、持ち主の居ない `spec-loop-formal-rerun-<pid>-<乱字 8 文字>` を回収し、TLC がまだ走っていれば・記録が読めなければ消さずに言う | SIGKILL の残りが溜まり続ける・走り続ける TLC の書くファイルを見えなくする |
| TLC のプロセスグループを一時ディレクトリに記録する（`rerun` を読み込んだ `formal-sync.py` の回も） | SIGKILL の後に走り続ける TLC のディレクトリを、次の起動が消して「消した」と言う |
| `--report` の回は、どの終わり方（0・1・4・信号の 128+n・想定外の例外の 2）でも、報告のファイルの最後に終わりの印を、その回の終了コードで書く（#1722） | 背景で起こした回の終わりを、待つ側が知る手段が無い・印の値が実際の終わり方と違う |
| `--report` は判定・終了コード・出力の行を変えない | 背景で起こすと判定が変わる |
| 既にある報告のファイルに書かずに 2 で終わり、それが終わった・止まった前の回の報告なら、中身を変えずに別の名前へ移す（2 パス目） | 前の回の印を残した同じ名前で、待ちが今回の回の代わりに前の回の結果で 0 を返す |
| 前の回がまだ走っている報告・報告の形でないファイルは移さない | 走っている回の書き先を奪う・ほかのファイルを動かす |
| `--report` の回は、印を書き終えた後に届いた信号を捨て、扱いを戻さずに終わる（2 パス目） | 印を書いた後の信号で、印と違う終了コードで死ぬ |
| 報告のファイルを作った後に出力を向けられなければ、印 `exit=2` を書いて 2 で終わる | 印の無いファイルを残し、待ちが 5（止まった）と言う |
| `--wait` は区切りの時間の中で戻り、印・持ち主の生死・ファイルの有無で 0・3・5・6・2 に分ける | 前景の上限を超えて待つ・止まった回を「まだ走っている」と待ち続ける・止まった回を終わったと読む |
| `--wait` は改行まで書かれた 1 行目だけを PID の行と読み、空・書きかけのまま起動の猶予が終われば 2 | 書きかけの pid（`… 6` まで）を別の pid と読んで 5 にする・`mktemp` で作った空のファイルに 3 を返し続ける |
| `--wait` は、ファイルが無い・PID の行が書かれないまま起動の猶予（10 秒）が過ぎれば、区切りの終わりを待たずに 6・2 を返す（#1980） | 起動が拒まれた回に、毎回区切りの 100 秒を待つ |

守らない:

| 守らないもの | なぜ |
| --- | --- |
| **TLC でないモデル**（Alloy・総当たり・Z3） | Issue の範囲の外（`check-tlc.py` の呼び方で走らせ直す）。渡されたら `判定できなかった`——spec-review は TLC の対象だけを渡し、ほかは判定役の判定を使う |
| **モデルが仕様を正しく写しているか・陽性対照が意味のある壊し方か** | 判定役の仕事（記録の `陽性対照` に書く。性質と仕様の対応は `skills/spec-review/references/stage-review-formal.md` の「性質の対応」）。機械が見るのは、性質ごとに、壊した形でその性質の名前の違反が出ることまで——**陽性対照が性質の定義そのものを書き換えた（`Inv == FALSE`）か、本体と同じ `.cfg` か、はここでは見ない**（定数を変えて破る壊し方もあるので、設定の一致は求めない。#1949） |
| **行為の性質の違反の行の形**（`Action property <名前> is violated`。#1949） | 不変条件と時相の性質の行は本物の TLC で取った形（#912・#1892）だが、行為の性質の行は TLC のメッセージの形から書いただけで、本物の TLC で走らせていない。形が違えば、その性質は「陽性対照が無い」（4）になる——緑にはならない |
| **名前を読めない違反の行**（時相の性質を 2 つ以上同時に破った `Temporal properties P and Q were violated.`・初めの状態の `Property X is violated by the initial state`。#1949） | TLC のメッセージの形から読んだだけで、本物の TLC で走らせていない。名前を読まないので、その陽性対照はどの性質の違反でもない（4）になる——緑にはならない。陽性対照は性質を 1 つずつ破り、時相の性質を `.cfg` に 1 つだけ挙げる（`references/formal-tlc.md` の「性質と陽性対照」） |
| **TLC の版による出力の違い** | 判定の文字列は TLC 2.19 で確かめた——`is violated`・`No error has been found` は `check-tlc.py`（#912）、`Temporal properties were violated.`・`Deadlock reached.` はこの周（#1044）に、本体が通り陽性対照が反例を出す形と、本体が行き止まりで反例を出す形を走らせた。**正式版の v1.8.0（`-h` の版 2026.12.06.053005）でも確かめた**（#1892。この機械・小さいモデルで、本体が通る・反例・行き止まり・時相の性質の違反（性質 1 つと 2 つ）・刈った時相の性質の検査の形を TLC 2.19 と並べて走らせ、判定が揃った）。ほかの版は確かめていない。回帰テストは偽の TLC で当てる |
| **状態数の行の形の違い** | `distinct states found` の形は TLC 2.19 で確かめた（#1339。手元で英語・ドイツ語・フランス語のロケールで走らせた）。v1.8.0 でも同じ形だった（#1892。同じ 3 つのロケールで、時間切れの前の進み具合の行の区切りも同じ）。ほかの版・ほかの区切りで形が違えば「読めなかった」になるだけで、判定は変わらない |
| **呼び方の安全** | 正本の `CLAUDE.md` の文字列をそのまま `sh` で走らせる（`check-tlc.py` と同じ） |
| **前の版の残りのファイル** | 一覧のファイルだけを写す（`tree.md` の「次の回が使うのは一覧のファイルだけ」） |
| **pid の無い古い名前の一時ディレクトリ**（`spec-loop-formal-rerun-<乱字>`。#1600 より前の版の残り） | 持ち主が分からないので回収しない。手で消す |
| **SIGKILL の直後のディスク** | 片付けは走らず、TLC は別のセッションで走り続ける。次の起動は TLC が走っている間は消さずにプロセスグループの番号を言う。TLC を止めるのは人 |
| **`--wait` の持ち主の確かめは pid の生死だけ** | pid が別のプロセスに使い回された・回収されていない（ゾンビの）プロセスは「居る」と読む——そのときは 3 を繰り返すだけで、0 にはならない。止めるかは待つ側が決める |
| **`--report` の回の SIGKILL** | 印は書けない——`--wait` が 5 で拾う |
| **`rerun` を読み込んで呼ぶ側（dev-loop の `formal-sync.py`）の信号** | 信号を例外にするのはこのスクリプトの `main` だけ。読み込んだ側が止められたときの片付けは、その側の扱い（TLC のグループの記録は残るので、次のこのスクリプトの起動が回収する） |

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う。
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import signal
import sys
import tempfile
import threading
import time
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait as wait_futures
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tlc = _load("check_tlc", "check-tlc.py")
baseline = _load("formal_baseline", "formal-baseline.py")
tlc_cache = _load("tlc_cache", "tlc-cache.py")

MODEL_ITEM = "モデルのファイル"
CONTROL_ITEM = "陽性対照のファイル"
REACH_ITEM = baseline.REACH  # 到達の確かめ（#1949）——反例が出ることを確かめるが、性質の陽性対照に数えない
# 違反した性質の名前を出す行（#1949）——不変条件・行為の性質（TLC 2.19 と v1.8.0 の `Invariant <名前> is violated.`）と、v1.8.0 の時相の性質 1 つの違反
NAMED_VIOLATION = re.compile(r"(?:Invariant|Action property) ([A-Za-z_][A-Za-z0-9_]*) is violated|Temporal property ([A-Za-z_][A-Za-z0-9_]*) was violated")
# TLC 2.19 の時相の性質の違反の行（名前を出さない）——陽性対照の設定の時相の性質が 1 つだけのときに、その性質の違反と読む
UNNAMED_TEMPORAL = "Temporal properties were violated"
# 初めの状態での違反の行（#1949 の 2 パス目 CR2-2）——到達の確かめでは「届いた」に数えない（0 歩の到達は、何も許さないモデルでも起きる）
INITIAL_STATE_LINE = re.compile(r"(?m)^.*is violated by the initial state.*$")
VIOLATED = (tlc.BROKEN_MARK, *tlc.TEMPORAL_MARKS, "Deadlock reached")
# 状態・行為の制約（`CONSTRAINT`・`ACTION_CONSTRAINT`）と時相の性質を一緒に検査したときに TLC 2.19 が出す警告（#1339 で本物の TLC で確かめた。
# 正式版の v1.8.0 は出さない——`pruned` が `.cfg` からも読む。#1892）。
# 刈った先の状態が消えるので、時相の性質の「反例なし」は根拠にならない（`references/formal-tlc.md` の「検査が重いとき」）
PRUNED_LIVENESS = "Declaring state or action constraints during liveness checking is dangerous"
# 状態・行為の制約を宣言する `.cfg` の語（#1892。v1.8.0 は上の警告を出さないので、`.cfg` から読む）
CONSTRAINT_WORDS = ("CONSTRAINT", "CONSTRAINTS", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS")
TIMEOUT = 600
# 一時ディレクトリの名前の頭（後ろに持ち主の pid。#1600）
PREFIX = "spec-loop-formal-rerun-"
PASS, COUNTEREXAMPLE, UNKNOWN = "満たす", "反例あり", "判定できなかった"
EXIT_OK, EXIT_COUNTEREXAMPLE, EXIT_USAGE, EXIT_UNKNOWN = 0, 1, 2, 4
# 報告のファイルの印と、`--wait` の終了コード（#1722。docstring の「前景の上限を超える回」）
PID_MARK, DONE_MARK = "__FORMAL_RERUN_PID__", "__FORMAL_RERUN_DONE__"
PID_LINE = re.compile(re.escape(PID_MARK) + r" ([1-9][0-9]*)")
PID_DONE_LINE = re.compile(PID_LINE.pattern + r"\n")  # 改行まで書かれた PID の行
PARTIAL_PID = re.compile("|".join(re.escape(PID_MARK[:i]) for i in range(len(PID_MARK) + 1)) + "|" + re.escape(PID_MARK) + r" [0-9]*")
DONE_LINE = re.compile(r"^" + re.escape(DONE_MARK) + r" exit=([0-9]+)$", re.MULTILINE)
WAIT_DONE, WAIT_RUNNING, WAIT_DEAD, WAIT_MISSING = 0, 3, 5, 6
SLICE = 100  # Bash の前景の既定の上限（120 秒）に収める
POLL = 2.0
STARTUP_GRACE = 10  # 報告のファイルと PID の行が現れるのを待つ秒（#1980）——過ぎれば区切りの終わりを待たずに 6・2
# `--jobs` の回で、親が並列の回の終わりを待つ区切り——信号の扱い（Python の処理）は親のスレッドで走るので、待ちを区切って届いた信号を早く受ける（#1881）
JOBS_POLL = 0.1
# TLC 2.19 の状態数の行（`<n> states generated, <m> distinct states found, <k> states left on queue.`。区切りなし）と、
# 途中の進み具合の行（`Progress(…): … <m> distinct states found …`）。進み具合の行は JVM のロケールで 3 桁ごとに区切る——
# `,`（英語）・`.`（ドイツ語）・U+202F（フランス語）を手元で見た（#1339）。U+00A0 も同じ扱いにする。
# 数は空白・`:`・`(` か行頭の直後から始まるものだけ読む——知らない区切り（`'` など）の数の最後の 3 桁を、数として読まない
GROUP_SEPARATORS = ",.\u00a0\u202f"
DISTINCT = re.compile(r"(?<![^ \t:(\n])([0-9]{1,3}(?:[" + GROUP_SEPARATORS + r"][0-9]{3})+|[0-9]+) distinct states found")


def entries(names: list[str]) -> list[str]:
    """一覧の `.tla` のうち、同じ名前の `.cfg` も一覧にあるものの名前（拡張子なし）。"""
    return [n[:-4] for n in names if n.endswith(".tla") and f"{n[:-4]}.cfg" in names]


def violated(out: str) -> bool:
    return any(mark in out for mark in VIOLATED)


def constrained(cfg: str) -> bool:
    """`.cfg` が状態・行為の制約（`CONSTRAINT`・`ACTION_CONSTRAINT` と複数形）を宣言しているか。コメント（`\\*` の行末まで・入れ子の `(* *)`）は読まない。"""
    return any(word in CONSTRAINT_WORDS for word in re.findall(r"[A-Za-z0-9_]+", uncommented(cfg)))


def uncommented(text: str) -> str:
    """TLA+ のコメントを空白にした `.cfg`。左から 1 度だけ読む——行末のコメントの中の `(*` はブロックを開かず、ブロックの中の `\\*` は読まず、
    ブロックは入れ子を数えて閉じる（#1892 の /code-review 1 パス目の CR1-1・CR1-2）。閉じないブロックは終わりまでコメントとする。"""
    out: list[str] = []
    depth, i = 0, 0
    while i < len(text):
        if text.startswith("(*", i):
            depth += 1
            i += 2
        elif depth and text.startswith("*)", i):
            depth -= 1
            i += 2
            out.append(" ")
        elif depth:
            i += 1
        elif text.startswith("\\*", i):
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            out.append(" ")
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def pruned(out: str, cfg: str) -> bool:
    """制約で刈ったまま時相の性質を検査した回か（#1892）。

    TLC 2.19（v1.7.4）は警告 `PRUNED_LIVENESS` を出すが、正式版の v1.8.0 は出さない（警告を出す行がコメントアウトされた）。
    v1.7.4 の警告と同じ条件——時相の性質を検査した（`LIVENESS_MARK` の行がある）かつ制約を宣言した——を出力と `.cfg` から読む。
    """
    return PRUNED_LIVENESS in out or (tlc.LIVENESS_MARK in out and constrained(cfg))


def measure(out: str, seconds: float) -> str:
    """走らせた 1 回の重さ（状態数と経過時間）の注記。判定には使わない——時間切れ・重いモデルの切り分けの材料（#1339）。

    状態数は出力の最後の `distinct states found` の数（時間切れなら、そこまでの進み具合の行の数で、全体より少ない）。読めなければそう言う。
    """
    found = DISTINCT.findall(out or "")
    count = f"状態数 {re.sub('[' + GROUP_SEPARATORS + ']', '', found[-1])}" if found else "状態数は読めなかった"
    return f"（{count}・{seconds:.1f} 秒）"


def timed(call: str, where: str, name: str, timeout: int, started=None, cache: bool = False) -> tuple[int | None, str, str]:
    """`tlc.run_model` を走らせ、(終了コード, 出力, 重さの注記)。`started` は `tlc.run_model` に渡す（TLC のプロセスグループの記録）。
    `cache` なら同梱の `tlc-cache.py` の `run` で走らせ、キャッシュの注記を重さの注記の中に足す（#1881）。"""
    begun = time.monotonic()
    if not cache:
        rc, out = tlc.run_model(call, where, name, timeout, started=started)
        return rc, out, measure(out, time.monotonic() - begun)
    rc, out, note = tlc_cache.run(call, where, name, timeout, started=started)
    return rc, out, f"{measure(out, time.monotonic() - begun)[:-1]}・{note}）"


def run_all(runs: str, fresh, names: list[str], timeout: int, started, cache: bool, jobs: int) -> list[tuple[int | None, str, str]]:
    """名前の一覧の順に、1 本ずつ `timed` の結果を返す。`jobs` が 2 以上なら、高々 `jobs` 本ずつ並列に走らせる（#1881）。

    結果は終わった順ではなく一覧の順に並べる——行の並びと判定を直列と同じにする。名前が重なる一覧は直列で回す——`--cache` の 2 本目が
    1 本目の記録に当たるかが終わる順で変わり、行の注記が直列と違ってしまう。止められたら（親に届いた信号・1 本が上げた例外・
    起こしている途中に届いた信号）、まだ起こしていない回を取り消し、走っている検査器のプロセスグループを全部止め、止めた後に起きた回も
    起こした直後に止め、どの回も戻ってから上げる——一時ディレクトリを消す前に検査器を残さない。
    並列の間は、`check-tlc.py` の信号の扱い（届いた所で `Interrupted` を上げる）を、届いた最初の信号を覚えるだけの扱いに差し替え、
    待ちのループの決まった所で覚えた信号を見て止める——止める処理のどこに信号が届いても例外は上がらず、止め終えてから最初に止めた理由で上げる
    （例外で止めている途中の信号は捨てる。信号を覚えたら、戻すときに `check-tlc.py` と同じく以後の信号を無視にする。狭いパスの V1——
    包む側を足しても、包む側の入口に同じ窓が残った）。差し替えるのは親のスレッドで、`check-tlc.py` の扱いが入っている信号だけ。
    終わって回収した検査器のグループには送らない（番号が使い回されうる。作業者のスレッドが回収した直後の窓は残る——直列の `run_model` は回収と同じスレッドで確かめる）。"""
    if jobs <= 1 or len(names) <= 1 or len(set(names)) < len(names):
        return [timed(runs, fresh(), name, timeout, started, cache) for name in names]
    lock = threading.Lock()
    procs: list = []
    stopping = False

    def tracked(proc) -> None:
        with lock:
            procs.append(proc)
            late = stopping
        if started is not None:
            started(proc)
        if late:  # 止めると決めた後に起きた回——待つ前に止める
            tlc.with_group(proc, signal.SIGKILL)

    pool = ThreadPoolExecutor(max_workers=jobs, thread_name_prefix="formal-rerun")
    futures: list = []
    got: list = []  # 並列の間に届いた最初の信号

    def note(signum, frame) -> None:
        if not got:
            got.append(signum)

    def stop_if_signalled() -> None:
        if got:
            raise tlc.Interrupted(got[0])

    saved = tlc.current_signals()
    main = threading.current_thread() is threading.main_thread()
    ours = {sig: old for sig, old in saved.items() if main and old is tlc._on_signal}
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, tlc.SIGNALS)  # 差し替えの途中に届いた信号は待たせ、差し替えた後の扱いで覚える
    try:
        for sig in ours:
            signal.signal(sig, note)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
    reason = None
    try:
        for name in names:
            futures.append(pool.submit(lambda n=name: timed(runs, fresh(), n, timeout, tracked, cache)))
        pending = set(futures)
        while pending:  # 区切って待つ——覚えた信号を決まった所で見る（信号を受けたスレッドが待ちの中のスレッドとは限らない）
            stop_if_signalled()
            done, pending = wait_futures(pending, timeout=JOBS_POLL, return_when=FIRST_EXCEPTION)
            for future in done:
                if future.exception() is not None:
                    raise future.exception()
        results = [future.result() for future in futures]
    except BaseException as e:
        reason = e  # 最初に止めた理由——止める処理の後に上げる
    # 取り消し・止める・待つ。ここに届いた信号は覚えるだけで、例外にならない
    for future in futures:
        future.cancel()
    with lock:
        stopping = True
        running = [proc for proc in procs if proc.returncode is None]
    for proc in running:
        tlc.with_group(proc, signal.SIGKILL)
    pool.shutdown(wait=True)
    if got:  # `check-tlc.py` の扱いと同じく、1 回目の後は無視
        for sig in tlc.SIGNALS:
            signal.signal(sig, signal.SIG_IGN)
    else:
        tlc.restore_signals(ours)
    if reason is not None:
        raise reason
    stop_if_signalled()
    return results


def tlc_bodies(records: dict[str, str]) -> tuple[list[str], list[str]]:
    """(本体の TLC のモデル, 陽性対照の TLC のモデル)——同じ名前の .tla と .cfg の名前。dev-loop の `formal-sync.py drift` も読む（#1897。写さない）。"""
    models = baseline.FILE.findall(records.get(MODEL_ITEM, ""))
    broken = entries(baseline.FILE.findall(records.get(CONTROL_ITEM, "")))
    reaches = tlc_reaches(records)
    # 陽性対照・到達の確かめの一覧にもある名前は本体として走らせない（両方の一覧に書いた記録で、陽性対照を本体の反例と読まない）
    return [n for n in entries(models) if n not in broken and n not in reaches], broken


def tlc_reaches(records: dict[str, str]) -> list[str]:
    """到達の確かめの TLC のモデル（#1949）——記録の `到達の確かめのファイル` の、同じ名前の .tla と .cfg の名前。"""
    return entries(baseline.FILE.findall(records.get(REACH_ITEM, "")))


def broken_properties(out: str, cfg: str) -> set[str]:
    """陽性対照の出力が違反を言った性質の名前（#1949）。

    名前を出す行（`NAMED_VIOLATION`）はその名前。TLC 2.19 の時相の性質の違反の行（`UNNAMED_TEMPORAL`）は名前を出さないので、
    陽性対照の設定（.cfg）の時相の性質（`PROPERTY`）がちょうど 1 つのときだけ、その性質の違反と読む。行き止まりはどの性質の違反でもない。"""
    names = {a or b for a, b in NAMED_VIOLATION.findall(out)}
    if UNNAMED_TEMPORAL in out:
        temporal = baseline.checked_properties(cfg)[1]
        if len(temporal) == 1:
            names.add(temporal[0])
    return names


def rerun(call: str | None, directory: Path, timeout: int, cache: bool = False, jobs: int = 1) -> tuple[str, list[str]]:
    """1 つの対象の (判定, 説明の行)。`cache` は `--cache`（#1881。同梱の `tlc-cache.py`）。
    `jobs` は `--jobs`（#1881。陽性対照を高々その本数ずつ並列に走らせる。既定 1 は直列）。"""
    if not directory.is_dir():
        return UNKNOWN, [f"{directory}: ディレクトリでない"]
    try:
        records, problems = baseline.read_records(directory / baseline.README)
    except baseline.Unjudged as e:
        return UNKNOWN, [str(e)]
    if problems:
        return UNKNOWN, problems
    bodies, broken = tlc_bodies(records)
    reaches = tlc_reaches(records)
    if not bodies:
        return UNKNOWN, [f"{directory}: {MODEL_ITEM}に TLC のモデル（同じ名前の .tla と .cfg）が無い——TLC でない対象は走らせ直さない"]
    if not broken:
        return UNKNOWN, [f"{directory}: {CONTROL_ITEM}に TLC のモデル（同じ名前の .tla と .cfg）が無い——空振りでないことを確かめられない"]
    if set(broken) & set(reaches):
        return UNKNOWN, [f"{directory}: {', '.join(sorted(set(broken) & set(reaches)))} が{CONTROL_ITEM}と{REACH_ITEM}の両方にある——到達の確かめを陽性対照に数えない（#1949）"]
    if call is None:
        return UNKNOWN, [f"{directory}: TLC の呼び方が無い（正本の CLAUDE.md の `{tlc.CALL_KEY}` の行。`command -v` では探さない）"]
    names = list(dict.fromkeys(baseline.FILE.findall(records.get(MODEL_ITEM, "")) + baseline.FILE.findall(records.get(CONTROL_ITEM, ""))
                               + baseline.FILE.findall(records.get(REACH_ITEM, ""))))
    for name in names:
        source = directory / name
        if "/" in name or name in (baseline.README, ".", "..") or source.is_symlink() or not source.is_file():
            return UNKNOWN, [f"{directory}: 一覧のファイル「{name}」がこのディレクトリの通常のファイルとして無い"]
    lines: list[str] = []
    with tlc.owned_dir(PREFIX) as tmp:  # 名前に持ち主の pid を入れる——SIGKILL の残りを次の起動が回収する（#1600）
        group = tlc.record_group(tmp)  # SIGKILL の後も走り続ける TLC を、回収が消さずに言えるように

        def fresh() -> str:
            """一覧のファイルを写した、空の新しい作業ディレクトリ。"""
            # 写した先で走らせる——TLC の `states/` と出力を正本に残さない。1 回ごとに別にする——前の回が残した
            # `states/<秒>` に同じ秒の次の回がぶつかって、検査の前に落ちる（#1346）
            where = tempfile.mkdtemp(dir=tmp)
            for name in names:
                shutil.copyfile(directory / name, Path(where) / name)
            return where

        # 判定だけが要る——呼び方に `-workers` が無ければ複数ワーカーで走らせる（#1602。`check-tlc.py` の「ワーカーの数と指紋」）
        runs = tlc.for_verdict(call)
        verdict = PASS
        for name in bodies:
            rc, out, weight = timed(runs, fresh(), name, timeout, group, cache)
            if violated(out):
                lines.append(f"{directory}: 本体 {name}.tla で反例が出た{weight}: {tlc.tail(out)}")
                verdict = COUNTEREXAMPLE
            elif rc != 0 or tlc.GOOD_MARK not in out:
                lines.append(f"{directory}: 本体 {name}.tla が通らず、反例も出さなかった（終了コード {rc}）{weight}: {tlc.tail(out)}")
                if verdict == PASS:
                    verdict = UNKNOWN
            elif pruned(out, (directory / f"{name}.cfg").read_text(encoding="utf-8", errors="replace")):
                lines.append(f"{directory}: 本体 {name}.tla は反例なしだが、制約（CONSTRAINT）で刈ったまま時相の性質を検査している——"
                             f"時相の性質の「反例なし」は根拠にならない{weight}")
                if verdict == PASS:
                    verdict = UNKNOWN
            else:
                lines.append(f"{directory}: 本体 {name}.tla: 反例なし{weight}")
        # 本体の設定が検査する性質（#1949）——性質ごとに、その性質の違反を出す陽性対照が要る
        properties: list[str] = []
        for name in bodies:
            invariants, temporal = baseline.checked_properties(read_cfg(directory, name))
            properties += [p for p in invariants + temporal if p not in properties]
        covered: set[str] = set()
        results = run_all(runs, fresh, broken + reaches, timeout, group, cache, jobs)
        for name, (rc, out, weight) in zip(broken, results):
            hit = sorted(broken_properties(out, read_cfg(directory, name)) & set(properties))
            if not violated(out):
                lines.append(f"{directory}: 陽性対照 {name}.tla で反例が出ない（終了コード {rc}。空振りの疑い）{weight}: {tlc.tail(out)}")
                if verdict == PASS:
                    verdict = UNKNOWN
            elif not hit:
                lines.append(f"{directory}: 陽性対照 {name}.tla は反例を出したが、本体の性質のどれの違反でもない（行き止まり・本体に無い性質の違反。"
                             f"到達の確かめなら{REACH_ITEM}に書く）{weight}: {tlc.tail(out)}")
                if verdict == PASS:
                    verdict = UNKNOWN
            else:
                covered |= set(hit)
                lines.append(f"{directory}: 陽性対照 {name}.tla: 反例が出た（空振りでない。破った性質: {'・'.join(hit)}）{weight}")
        for name, (rc, out, weight) in zip(reaches, results[len(broken):]):
            reach_cfg = read_cfg(directory, name)
            reached = sorted(broken_properties(INITIAL_STATE_LINE.sub("", out), reach_cfg) & set(sum(baseline.checked_properties(reach_cfg), [])))
            if reached:
                lines.append(f"{directory}: 到達の確かめ {name}.tla: 反例が出た（届いた。破った性質: {'・'.join(reached)}。性質の陽性対照には数えない）{weight}")
            elif violated(out):
                # 行き止まりだけ・設定に無い性質の違反は「届いた」ではない——何も許さないモデルも行き止まりを出す（#1949 の 1 パス目 CR1-1）
                lines.append(f"{directory}: 到達の確かめ {name}.tla は反例を出したが、その設定（.cfg）の性質の違反でない（行き止まりだけ・設定に無い性質・初めの状態での違反。届いたと言えない）{weight}: {tlc.tail(out)}")
                if verdict == PASS:
                    verdict = UNKNOWN
            else:
                lines.append(f"{directory}: 到達の確かめ {name}.tla で反例が出ない（終了コード {rc}。届かない——空振りの疑いがある）{weight}: {tlc.tail(out)}")
                if verdict == PASS:
                    verdict = UNKNOWN
        if not properties:
            lines.append(f"{directory}: 本体の設定（.cfg）が性質（INVARIANT・PROPERTY）を 1 つも検査しない——性質ごとに空振りでないことを確かめられない")
            if verdict == PASS:
                verdict = UNKNOWN
        for prop in properties:
            if prop not in covered:
                lines.append(f"{directory}: 性質 {prop} を破る陽性対照が無い（その性質の名前で違反を出す陽性対照が要る——到達の確かめは数えない）")
                if verdict == PASS:
                    verdict = UNKNOWN
    return verdict, lines


def read_cfg(directory: Path, name: str) -> str:
    """`<name>.cfg` の中身（読めなければ空——一覧のファイルは走らせる前に在ることを確かめている）。"""
    try:
        return (directory / f"{name}.cfg").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def stopped(stop) -> int:
    tlc.sweep(PREFIX)  # 片付けの途中に届いた信号で、削除が途切れていることがある（信号はもう無視している）
    tlc.say(f"判定していない: 信号 {signal.Signals(stop.signum).name} で止められた（TLC を止め、一時ディレクトリを消した）")
    return 128 + stop.signum


def open_report(path: Path) -> int:
    """報告のファイルを新しく作り、1 行目に pid の行を書いて、標準出力と標準エラーをそこへ向ける（#1722）。既にあれば `FileExistsError`。

    作った後の失敗（出力を向けられない）は、印 `exit=2` を書いてから `OSError` を上げる——印の無いファイルを残さない。
    """
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o644)
    try:
        os.write(fd, f"{PID_MARK} {os.getpid()}\n".encode())
        for stream, number in ((sys.stdout, 1), (sys.stderr, 2)):
            if stream is not None:
                stream.flush()
            os.dup2(fd, number)
            if stream is not None:
                stream.reconfigure(line_buffering=True)  # 待つ側が途中の行を読めるように
    except (OSError, ValueError, AttributeError) as e:
        try:
            os.write(fd, f"\n{DONE_MARK} exit={EXIT_USAGE}\n".encode())
        finally:
            os.close(fd)
        raise OSError(f"出力を報告のファイルへ向けられない（{type(e).__name__}: {e}）") from e
    return fd


def set_aside(path: Path) -> Path | None:
    """既にある報告のファイルが、終わった・止まった前の回のものなら、別の名前へ移して返す（#1722 の 2 パス目）。

    同じ名前で待つ側が前の回の印を読んで抜けないように、名前を空ける。中身は書き換えない（移すだけ）。
    報告のファイルの形でない・前の回がまだ走っているものは移さずに None——ほかのファイルを動かさない・走っている回の書き先を奪わない。
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    owner = PID_LINE.match(text)
    if owner is None or "\n" not in text:
        return None
    if not DONE_LINE.search(text) and tlc.alive(int(owner.group(1))):
        return None
    aside = path.with_name(f"{path.name}.stale-{os.getpid()}-{time.time_ns()}")
    try:
        path.rename(aside)
    except OSError:
        return None
    return aside


def close_report(fd: int, code: int) -> None:
    """出力を書き切ってから、最後の行に終わりの印を書く（#1722）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError, AttributeError):  # 書けない・閉じた・`tlc.say` が None にした
            pass
    os.write(fd, f"\n{DONE_MARK} exit={code}\n".encode())


def unexpected(e: Exception) -> None:
    print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)


def look(path: Path) -> tuple[int, str] | None:
    """報告のファイルの今の状態。決まれば (終了コード, 行)、まだ走っていれば None（#1722）。"""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    except OSError as e:
        return EXIT_USAGE, f"待ち: 報告のファイルを読めない（{e}）"
    done = DONE_LINE.search(text)
    if done:
        return WAIT_DONE, f"待ち: 終わった（走らせ直しの終了コード {done.group(1)}）"
    first = text.split("\n", 1)[0]
    # PID の行は改行まで書かれたものだけ——書きかけ（`… 6` まで。本当は 60353）を別の pid と読まない（2 パス目の /code-review）
    owner = PID_LINE.fullmatch(first) if "\n" in text else None
    if owner is None:
        if "\n" not in text and PARTIAL_PID.fullmatch(text):  # 1 行目の PID の行を書いている途中（空も）——区切りが終わっても続けば wait が 2 にする
            return None
        return EXIT_USAGE, f"待ち: 報告のファイルの 1 行目が `{PID_MARK} <pid>` でない: {first[:80]!r}"
    if tlc.alive(int(owner.group(1))):
        return None
    # 印を書いてから居なくなったかもしれない——もう一度読む
    if DONE_LINE.search(path.read_text(encoding="utf-8", errors="replace")):
        return look(path)
    return WAIT_DEAD, f"待ち: 印が無いまま、pid {owner.group(1)} のプロセスが居ない（止まった。判定していない）"


def started(path: Path) -> bool:
    """報告のファイルがあり、1 行目の PID の行が改行まで書かれているか（#1980。起動の猶予の判定）。"""
    try:
        return bool(PID_DONE_LINE.match(path.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return False


def wait(path: Path, seconds: int) -> int:
    """区切りの時間だけ報告のファイルを見て、状態を終了コードで返す（#1722）。"""
    begun = time.monotonic()
    end = begun + seconds
    grace = min(seconds, STARTUP_GRACE)
    while True:
        state = look(path)
        if state is not None or time.monotonic() >= end:
            break
        if time.monotonic() - begun >= grace and not started(path):
            break  # 起動の猶予が過ぎても、ファイルか PID の行が無い——区切りの終わりを待たない（#1980）
        time.sleep(min(POLL, max(0.0, end - time.monotonic())))
    if state is None:
        if not path.exists():
            code, line = WAIT_MISSING, f"待ち: 報告のファイルが {grace} 秒のあいだ無かった（起動していない）: {path}"
        elif not started(path):
            # 空のまま・PID の行の書きかけのまま——`mktemp` で先に作ったファイルなど。待ち続けさせない
            code, line = EXIT_USAGE, (f"待ち: 報告のファイルの 1 行目の `{PID_MARK} <pid>` が {grace} 秒のあいだ書かれなかった"
                                      f"（`--report` には新しい名前を渡す——`mktemp` で先に作ったファイルには書かない）: {path}")
        else:
            code, line = WAIT_RUNNING, f"待ち: まだ走っている（{seconds} 秒の区切り）——もう一度 --wait を呼ぶ"
    else:
        code, line = state
    print(line)
    if path.is_file():
        for row in path.read_text(encoding="utf-8", errors="replace").rstrip("\n").splitlines()[-5:]:
            print(f"  | {row}")
    return code


def wait_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="背景で走らせた走らせ直しの報告のファイルを、区切りの時間だけ待つ（読むだけ）")
    parser.add_argument("--wait", type=Path, required=True, help="--report に渡した報告のファイル")
    parser.add_argument("--slice", default=str(SLICE), help=f"待つ秒（既定 {SLICE}）")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_USAGE
    if not args.slice.isdigit() or int(args.slice) < 1:
        print(f"--slice は 1 以上の整数: {args.slice!r}", file=sys.stderr)
        return EXIT_USAGE
    return wait(args.wait, int(args.slice))


def main(argv: list[str]) -> int:
    if "--wait" in argv:
        return wait_main(argv)
    parser = argparse.ArgumentParser(description="保存した TLC のモデルの本体と陽性対照を走らせ直す（読むだけ）")
    parser.add_argument("root", type=Path, help="正本リポジトリの根（CLAUDE.md の在る場所）")
    parser.add_argument("targets", type=Path, nargs="+", help="spec/formal/<対象> のディレクトリ")
    parser.add_argument("--timeout", default=str(TIMEOUT), help=f"1 回の検査の上限の秒（既定 {TIMEOUT}）")
    parser.add_argument("--report", type=Path, help="出力と終わりの印を書く報告のファイル（新しく作る。--wait で待つ）")
    parser.add_argument("--cache", action="store_true", help="入力の指紋が前の回と同じなら TLC を起こさず記録した結果を返す（#1881。同梱の tlc-cache.py）")
    parser.add_argument("--no-cache", action="store_true", help=f"環境変数 {tlc_cache.DEFAULT_ENV} に依らずキャッシュを使わない（#1980）")
    parser.add_argument("--no-cache-reason", help="--no-cache の理由（#2177）")
    parser.add_argument("--jobs", default="1", help="陽性対照を並列に走らせる本数（#1881。既定 1 は直列。本体は直列のまま）")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_USAGE
    if not args.timeout.isdigit() or int(args.timeout) < 1:
        print(f"--timeout は 1 以上の整数: {args.timeout!r}", file=sys.stderr)
        return EXIT_USAGE
    if not args.jobs.isdigit() or int(args.jobs) < 1:
        print(f"--jobs は 1 以上の整数: {args.jobs!r}", file=sys.stderr)
        return EXIT_USAGE
    if args.cache and args.no_cache:
        print("--cache と --no-cache は一緒に付けない", file=sys.stderr)
        return EXIT_USAGE
    refusal = tlc_cache.no_cache_refusal(args.no_cache, args.no_cache_reason)  # #2177
    if refusal:
        print(refusal, file=sys.stderr)
        return EXIT_USAGE
    args.cache = tlc_cache.wanted(args.cache, args.no_cache)  # 環境変数の既定（#1980）
    if args.report is None:
        return check(args)
    return reported(args)


def reported(args: argparse.Namespace) -> int:
    """`--report` の回。報告のファイルを作ってから印を書き終えるまで、どこで信号が届いても 128+信号の印を書く（#1722）。"""
    saved = tlc.current_signals()
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, tlc.SIGNALS)  # 作る間に届いた信号は待たせ、扱いを入れてから受ける
    try:
        fd = open_report(args.report)
    except FileExistsError:
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
        aside = set_aside(args.report)
        moved = f"前の回の報告は {aside} へ移した——同じ名前の --wait は 6（起動していない）になる" if aside else "前の回の報告ではないか、まだ走っているので動かしていない"
        print(f"報告のファイルが既にある——書かない（{moved}。起こすたびに新しい名前にする）: {args.report}", file=sys.stderr)
        return EXIT_USAGE
    except OSError as e:
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
        print(f"報告のファイルを作れない: {args.report}（{e}）", file=sys.stderr)
        return EXIT_USAGE
    try:
        tlc.catch_signals(saved)  # `check` の中の扱いを入れる前（記録・回収）と戻した後（判定の行）の窓も塞ぐ
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
        try:
            code = check(args)
        except Exception as e:  # 想定外の例外でも終わりの印を書く——待つ側を待たせ続けない
            unexpected(e)
            code = EXIT_USAGE
        # ここまでは信号を受ける——`check` は扱いを入れ直して返すので、返った後の信号もこの try の `Interrupted` になる（2 パス目の /code-review）
        signal.pthread_sigmask(signal.SIG_BLOCK, tlc.SIGNALS)
    except tlc.Interrupted as stop:
        code = stopped(stop)
    # 印を書く間の信号は待たせ、書いた後は捨てて扱いを戻さずに終わる——印の値とこのプロセスの終了コードを食い違わせない
    # （戻すと、印を書いた後に届いた信号で、印と違う終了コードで死ぬ。2 パス目の Verifier と /code-review）
    signal.pthread_sigmask(signal.SIG_BLOCK, tlc.SIGNALS)
    close_report(fd, code)
    for sig in tlc.SIGNALS:
        signal.signal(sig, signal.SIG_IGN)
    signal.pthread_sigmask(signal.SIG_SETMASK, mask)
    return code


def check(args: argparse.Namespace) -> int:
    if args.no_cache_reason:
        print(f"注記: {tlc_cache.no_cache_note(args.no_cache_reason)}")
    try:
        call, _, note = tlc.read_declarations(args.root)
    except tlc.Unknown as e:
        call, note = None, str(e)
    if call is None:
        print(f"注記: {note}")
    for line in tlc.reclaim_lines(*tlc.reclaim(PREFIX)):
        print(line, file=sys.stderr)
    verdicts = []
    saved = tlc.current_signals()
    try:
        try:
            tlc.catch_signals(saved)
            for directory in args.targets:
                verdict, lines = rerun(call, directory, int(args.timeout), args.cache, int(args.jobs))
                verdicts.append(verdict)
                for line in lines:
                    print(line)
                print(f"{directory}: {verdict}")
        except tlc.Interrupted as stop:
            return stopped(stop)
        finally:
            tlc.restore_signals(saved)
    except tlc.Interrupted as stop:  # 信号の扱いを戻す入口（待たせる前）に届いた 1 回目（`check-tlc.py` の部品。以後は無視なので、ここでは止まらない）
        code = stopped(stop)
        tlc.restore_signals(saved)
        return code
    if COUNTEREXAMPLE in verdicts:
        print(f"条件 4 を満たさない（反例あり {verdicts.count(COUNTEREXAMPLE)} 件）")
        return EXIT_COUNTEREXAMPLE
    if UNKNOWN in verdicts:
        print(f"条件 4 は判定できなかった（{verdicts.count(UNKNOWN)} 件）")
        return EXIT_UNKNOWN
    print(f"条件 4 の走らせ直し: 渡した {len(verdicts)} 件とも満たす")
    return EXIT_OK


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も 2。トレースバックの 1（反例あり）に化けさせない
        unexpected(e)
        sys.exit(2)
