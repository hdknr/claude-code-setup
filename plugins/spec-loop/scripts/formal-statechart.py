#!/usr/bin/env python3
r"""保存した TLC のモデル（`spec/formal/<対象>/`）を TLC で展開し、利用者の言葉の状態遷移図（Mermaid）にする（#1177）。

usage:
    python3 formal-statechart.py <正本リポジトリの根> <spec/formal/<対象> のディレクトリ> [--out <ファイル>] [--controls] [--max-edges <本数>] [--timeout <秒>] [--cache | --no-cache [--no-cache-reason <理由>]]

**図は描かずに、モデルからレンダリングする。** 状態と遷移は TLC が展開した状態グラフ（`-dump dot,actionlabels`）だけから取り、
ラベルは対象のディレクトリの対応のファイル（記録の `図の対応のファイル`。下の「対応」）の言葉だけを使う——**変数名・行為の名前・TLC の状態の式は図に出さない。**

**正本リポジトリに書くのは `--out` で渡したファイル 1 つだけ**（渡さなければ標準出力に出し、何も書かない）。モデルは一時ディレクトリに写して走らせ、終わったら消す（TLC の `states/` と
状態グラフのファイルを正本に残さない）。**描けなかったら `--out` のファイルに触らない。**

**決まりの正は `references/tree.md` の「形式検査のモデル」（記録の項目と、図と対応の置き場所）である**（このプラグインの中にある）。
記録（`README.md`）の読み方は同梱の `formal-baseline.py` の `read_records`、一覧から TLC のモデルを選ぶのと違反の印は `check-formal-rerun.py` の `entries`・`violated`、
TLC の呼び方の読み方・走らせ方は `check-tlc.py` のもの（読み込んで使う——写さない）。

## なぜ在るのか（#1177）

Formal Checker が組んだモデルは `spec/formal/<対象>/` に残るが、人が読める形にする段が無かった。反例は `[呼び出しの名前, 段の名前]` の並び（テキスト）でしか渡らず、
利用者は「どの状態から、どの操作で、規則を破る状態に行くか」を見て判断できなかった。

## 何を描くか

- **本体**: 記録の `モデルのファイル` の TLC のモデル（同じ名前の `.tla` と `.cfg`。陽性対照の一覧にもある名前は除く——`check-formal-rerun.py` と同じ）。
- **陽性対照**（`--controls` のときだけ）: 記録の `陽性対照のファイル` の TLC のモデル。**違反が 1 つも出なければ描いたことにしない（4）**——印を付ける形を確かめられない。
- 一覧のファイルを 1 つの一時ディレクトリに写し、呼び方の後ろに `-workers 1 -fp 0 -continue -dump dot,actionlabels <名前>.dump.dot <名前>.tla` を足してそのディレクトリで `sh` に渡す。
  **呼び方に `-workers auto` などがあっても 1 ワーカー・指紋を固定して走らせる**（#1602）——複数ワーカーでは最初の反例の経路が回ごとに変わり、指紋の多項式は時相の性質の反例を 1 ワーカーでも変える。決まりと実測は同梱の `check-tlc.py` の「ワーカーの数と指紋」を正とする。
  `-continue` は不変条件の違反の後も展開を続けさせる（違反した状態ごとに反例を出し、状態グラフを最後まで書く）。
- **`--cache` を付けたときだけ**、モデルごとに同梱の `tlc-cache.py` の `run` で走らせる（#1881）——入力の指紋が前の回と同じなら TLC を起こさず、記録した出力と状態グラフ（`.dot`）を返す。
  モデルごとの標準エラーの行の終わりにキャッシュの注記を足す。図は同じ。付けなければ前と同じ（記録も読みもしない）。指紋と置き場所は `tlc-cache.py` の docstring を正とする。
  **環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT` が `1` なら付けたのと同じにし、`--no-cache` で外す**（#1980。両方のオプションは 2。外すには `--no-cache-reason <理由>` が要る。#2177）。
  **キャッシュを使う回は、時間切れを覚える**（#1980。`tlc-cache.py` の「時間切れを覚える」）——同じ入力で前の回が同じ `--timeout` 以下で時間切れなら、TLC を起こさずに 4（走りきらなかった）を返し、
  そう言う。モデル・呼び方・TLC のファイルが変わるか `--timeout` を延ばせば試す。
- **状態グラフのファイルは使い終わったら消す**（#1594。数 GB になり、一時ディレクトリに溜まってディスクを使い切った）——モデルごとに、TLC が走り終えたら
  `<名前>.dump_liveness.dot`（cfg に `PROPERTY`／`PROPERTIES` があると TLC が書く活性の挙動グラフ。図は読まない）を、状態グラフは読み込んだ直後に消す。
  溜まる量は 1 モデル分（TLC が走っている間に書くもの）までになる。**cfg から `PROPERTY` は外さない**——外すと時相の性質の反例（1）と陽性対照の違反（4）の判定が、検査と別のモデルで決まる。
- **止められても片付ける**: SIGTERM・SIGINT・SIGHUP を受けたら（親が無視にしたシグナルは無視のまま——`nohup` で起こした実行を端末を閉じただけで止めない）、TLC のプロセスグループを止め（`check-tlc.py` の `run_model`）、一時ディレクトリを消して、128+信号の番号で終わる（`--out` には触らない）。
  一時ディレクトリの名前は `spec-loop-statechart-<pid>-<乱字 8 文字>` で、**起動時に、名前がこの形どおりで、その pid のプロセスが居ないもの**（SIGKILL で片付けが走らなかった残り）を消す。
- **状態**: 状態グラフの節点。対応で同じ言葉になる状態は 1 つにまとめる（ビュー）。初めの状態（`style = filled`）に `[*]` からの矢印を付ける。
- **遷移**: 状態グラフの辺を、行為の名前を対応の言葉に替えて描く（まとめた結果が同じ遷移は 1 本）。対応の `skip` の行為は、まとめた後で同じ状態に戻る辺に限って描かない。
- **印**: TLC の出力の反例（`is violated`・`Deadlock reached`。初めの状態が破る `is violated by the initial state:` の形も）の最後の状態を、規則を破る状態として `⚠` を付けて描く（`classDef violated` も付ける）。
  行き止まり（`Deadlock reached`）の状態にも同じ印を付け、図にそう書く（`check-formal-rerun.py` も行き止まりを反例に数える）。
- **経路**: 最初の反例（幅優先の展開なので最短）の段を、遷移の言葉の前に段の番号（`1. 申請する`）を付けて描き、図の下に経路の一覧を書く。
- **大きいモデル**: まとめた後の遷移が `--max-edges`（既定 20）本を超え、反例があるなら、**反例までの経路の状態と遷移だけを描き**、そう書く（反例が無ければ全部を描いて、多いと書く）。
- **全体でないグラフ**: TLC が待ちの状態を残して止まった（`N states left on queue` の N が 0 でない。行き止まりで止まったときなど）なら、図に「全体ではない」と書く。

## 対応（`図の対応のファイル`）

**ファイルは複数並べてよい**（#2101。本体のモデルが変数の組の違うモジュールを複数持つ対象のため）。モデルごとに、**並べた順で、`when` が指す変数が全部そのモデルの状態に在り、全部の状態に言葉が当たる最初の対応**を使う
（広い対応を先に並べると後ろの対応は使われない——細かい対応を先に書く）。**`when` の変数が 1 つも状態に無い対応は、別のモデルのものと読んで飛ばす**。
**当てはまる対応が 1 つも無く、一部だけ状態に在る対応があるときは、書き誤り（変数名の打ち間違い・別のモジュールの変数の混ざり）なので、描かずに 1 で止める**（従来どおり。当てはまる対応が在れば、一部だけ当たる別の対応は、モジュールどうしが変数を共有するだけと読んで止めない）。
**どのモデルにも当てはまらない対応が並んでいれば 1**（変数名の書き誤りか、要らない対応。ほかの対応で全部のモデルが描けていても止め、対応のファイルの名前を言う）。
ただし `--controls` を付けない回は陽性対照を走らせないので、`when` の変数の名前が全部、走らせていない陽性対照の `.tla` 1 つに出てくる対応は、その陽性対照のものと読んで止めない。
**どの対応も当たらない本体のモデルは、描かずに「対応の無いモデル」として図に名指しする**（標準エラーにも出す）。**描けた本体のモデルが 1 つも無ければ 1**（対応の誤りと読む。理由は全部のモデル分を並べる）。
対応が 1 つだけなら、その対応が当たるモデルだけを描く。

各ファイルは JSON のオブジェクト。Formal Checker が報告に書き（`references/formal-tlc.md` の「図の対応」）、spec-review がモデルと一緒に残す:

    {"states": [{"when": {"status": "\"draft\""}, "label": "下書き"},
                {"when": {"status": "\"shipped\"", "paid": "FALSE"}, "label": "未払いのまま出荷済み"},
                {"when": {"status": "\"shipped\""}, "label": "出荷済み"}],
     "actions": {"Submit": "申請する", "Ship": "出荷する"},
     "skip": ["Done"]}

| 鍵 | 書くもの |
| --- | --- |
| `states` | 状態の言葉の並び（1 つ以上）。`when` は変数の名前 → 値（TLC が状態に印字する TLA+ の値の文字列。文字列は `"…"` ごと）。**状態ごとに、上から最初に `when` が全部合う行の `label` を使う**（空白の並びは 1 つの空白と見る） |
| `actions` | 行為の名前 → 操作の言葉 |
| `skip` | （任意）描かない行為の名前の配列（終わった後の `Done` のような、同じ状態に戻る行為）。`actions` と重ねない |

**言葉に使えない文字**: 改行と制御文字、半角の `"` `:` `;` `#` `<` `>` `{` `}` `[` `]` `|` と `` ` ``（Mermaid の構文の文字。全角の `：` などは使える）。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 描けた（`--out` に書いたか、標準出力に出した） |
| 1 | 描けない——対応に無い状態・行為がある、対応の形が違う・使えない文字、`skip` の行為が別の状態へ移る、規則を破る状態と破らない状態を 1 つの言葉にまとめた（不変条件の反例のとき）、当てはまるモデルの無い対応がある、時相の性質の反例（繰り返しのある反例）・行為の性質の反例。対応を直すか、描かない対象と読む |
| 2 | 引数が違う・想定外の例外 |
| 128+信号の番号 | SIGTERM（143）・SIGINT（130）・SIGHUP（129）で止められた——描いていない。一時ディレクトリを消し、TLC を止めた |
| 4 | 判定できなかった——呼び方の行が無い、記録が読めない、TLC のモデルが一覧に無い、`図の対応のファイル` の行にファイルが 1 つも無い、一覧のファイルが無い、TLC が走りきらない（時間切れ・反例の印と別の `Error: ` の行——反例の後の評価の誤りを含む）・状態グラフが無いか読めない、反例の状態・段が状態グラフに無い、`--controls` で陽性対照に違反が出ない・陽性対照が 1 つも描けない |

## 何を守り、何を守らないか

**守ること**:

| 守ること | 破る形 |
| --- | --- |
| 図の状態と遷移を TLC の状態グラフの節点と辺だけから作る | 図が TLC の展開と食い違う（描き足す・描き落とす） |
| 対応に無い状態・行為があれば描かない（1） | 変数名・行為の名前・状態の式が図に出る |
| 対応は並べた順で、`when` の変数が全部在り全部の状態に言葉が当たる最初のものを使う。変数が 1 つも無い対応だけのモデルは描かず「対応の無いモデル」と名指しする。当てはまる対応が無く一部だけ在る対応があれば 1。どのモデルにも当てはまらない対応があれば 1（走らせていない陽性対照のものと読めるなら除く）。描けた本体が 1 つも無ければ 1（#2101） | 変数の組の違うモデルが 1 つあるだけで対象の図が作れない・対応の当たらないモデルが黙って消える・変数名の打ち間違いでどのモデルにも当てはまらなくなった対応が、使われないまま 0 で通る |
| `skip` は、まとめた後で同じ状態に戻る辺だけを描かない | 別の状態へ移る遷移が図から黙って消える |
| `actions` と `skip` に同じ行為がある対応を通さない（1。どの行為もどちらか一方にだけ書く——Formal Checker の書き方は `references/formal-tlc.md` の「図の対応」。#1740） | 1 つの行為に描くか消すかの 2 つの決まりが当たり、どちらを採ったかが図から分からない |
| 反例の最後の状態に印を付ける（`-continue` で違反ごとの反例を読む） | 規則を破る状態が図の上で見分けられない |
| 呼び方に `-workers auto` があっても、1 ワーカー・`-fp 0` で走らせる（#1602） | 最初の反例の経路（段の番号つきの遷移と経路の一覧）が、同じモデルを走らせるたびに変わる |
| 規則を破る状態と破らない状態を 1 つの言葉にまとめた対応を通さない（1。行き止まりの反例の状態は、同じ言葉の先へ進める状態とまとめたときだけ——行き止まりで TLC が止まると、同じ言葉のほかの終わりの状態は報告されない） | 印が、破らない状態・先へ進める状態まで覆う |
| 最初の反例の段を番号つきの遷移と経路の一覧で描く | 「どの状態から、どの操作で」破るかが図に出ない |
| 反例の状態と段が状態グラフに無ければ 4 | 状態グラフと食い違う経路を描く |
| `--controls` の陽性対照で違反が出なければ 4。陽性対照が 1 つも描けなければ（対応が当たらない）4（#2101） | 印を付ける形が空振りのまま、描けたと言う |
| 時相の性質の反例（繰り返しのある反例）と行為の性質の反例（`Action property … is violated`）は描かない（1） | 戻る経路や、破った遷移の行き先を、規則を破る状態と読ませる |
| TLC が走りきらない（反例の印と別の `Error: ` の行がある）・状態グラフが無いなら 4 | 走っていないモデル・途中で止まったモデルの図を出す |
| 待ちの状態が残ったグラフには「全体ではない」と書く | 途中で止まった展開を全体と読ませる |
| `--cache` のときだけ `tlc-cache.py` で走らせ、モデルごとの行にキャッシュの注記を付ける。付けなければ記録も読みもしない（#1881） | 変わっていないモデルの状態グラフを毎回取り直す・キャッシュから描いた図を走らせて描いた図と見分けられない |
| キャッシュを使う回は、前の回に同じ入力で時間切れなら TLC を起こさず 4 を返し、そう言う。環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` は `--cache` と同じで、`--no-cache` はそれに依らず使わない（#1980） | 600 秒で描けないモデルを毎回試して 10 分ずつ失う・時間切れを覚えたことを言わずに図を作れなかったと言う |
| 一時ディレクトリで走らせ、描けたときだけ `--out` の 1 ファイルを書く | 正本に `states/` や状態グラフが残る・描けなかったのに古い図が新しく見える |
| モデルごとに、状態グラフを読んだら消し、`_liveness.dot` は TLC が走り終えたら消す（#1594） | 全部のモデルの状態グラフが 1 回の実行の中で溜まり、ディスクを使い切る |
| SIGTERM・SIGINT・SIGHUP で、TLC のプロセスグループを止め、一時ディレクトリを消して 128+信号で終わる | 止められた実行が一時ディレクトリと java を残す |
| 親が無視にしたシグナル（`nohup` の SIGHUP・`&` の SIGINT）は無視のまま | `nohup` で起こした実行が、端末を閉じただけで止まる |
| 起動時に、持ち主の pid が居ない `spec-loop-statechart-<pid>-<乱字 8 文字>` を消す（居る・分からない pid と、この形でない名前——pid の無い名前・全角の数字・pid の先頭の 0・乱字に無い文字・乱字が 8 文字でない・後ろに余分——は消さない）。そこで TLC（記録したプロセスグループ）がまだ走っていれば・その記録が読めなければ（権限・UTF-8 でない・数字でない・0 以下）、消さずにそう言う（例外で起動を止めない） | SIGKILL の残りが溜まり続ける・並行する実行の作業中のディレクトリを消す・走り続ける TLC の書くファイルを見えなくして「消した」と言う |
| 呼び方の行が無ければ 4（`PATH` の `tlc` で探さない） | `check-tlc.py` と違う探し方で走らせる |

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **対応の言葉が正しいか**（状態の言葉が変数の値を正しく言い表しているか） | 判定役（Formal Checker）が書き、人が読む。機械が見るのは全部の状態と、`skip` に入れた行為のほかの全部の行為に言葉があることだけ |
| **図の鮮度**（モデルか対応を直した後で図を作り直したか） | 作り直すのは spec-review の「モデルを残す」（`tree.md`）。作り直すには TLC が要り、正本の CI には無いことが多い |
| **Mermaid の図が GitHub・MkDocs で描けるか** | 描くのは閲覧側。出す文字列の形（`stateDiagram-v2`・`classDef`）は回帰テストで見るが、描画は確かめていない |
| **TLC の版による出力の違い** | 状態グラフ（`-dump dot,actionlabels`）と反例の出力の形は TLC 2.19（tla2tools v1.7.4）と正式版の v1.8.0（`-h` の版 2026.12.06.053005。#1892）で確かめた——v1.8.0 は初めの状態でない節点に `tooltip` を足し、引数のある行為の辺のラベルに引数を足し（`Write(a)`。名前だけを読む）、時相の性質 1 つの違反を `was violated` と書く。同じモデルで両方の版の図は同じだった。回帰テストは両方の版の本物で取った出力を偽の TLC が返す。**`ALIAS` を置いたモデル**は確かめていない（v1.8.0 は節点の `label` に `ALIAS` の値を書く） |
| **最初の反例のほかの反例の経路** | 印は全部の反例の最後の状態に付けるが、経路は最初の 1 つだけ描く |
| **TLC でないモデル**（Alloy・総当たり・Z3） | Issue の範囲の外。渡されたら TLC のモデルが無いとして 4 |
| **TLC が走っている間の 1 モデル分の状態グラフの大きさ** | TLC が走りながら書く。大きさの上限で止める仕組みは無い（#1594 の任意の案。入れていない） |
| **この版が作る形でない名前の一時ディレクトリ**（`spec-loop-statechart-<ランダム>` の #1594 より前の版の残りや、手で作った名前） | 持ち主が分からないので消さない。手で消す |
| **SIGKILL の直後のディスク** | 片付けは走らず、別のセッションの TLC は走り続ける。次の起動は TLC が走っている間は消さずにプロセスグループの番号を言い、止まった後の起動が消す（持ち主の pid が再使用されて居るように見える間は消さない）。TLC を止めるのは人 |
| **呼び方の安全** | 正本の `CLAUDE.md` の文字列をそのまま `sh` で走らせる（`check-tlc.py` と同じ） |

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shlex
import shutil
import signal
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tlc = _load("check_tlc", "check-tlc.py")
baseline = _load("formal_baseline", "formal-baseline.py")
rerun = _load("check_formal_rerun", "check-formal-rerun.py")
tlc_cache = _load("tlc_cache", "tlc-cache.py")

VIEW_ITEM = "図の対応のファイル"
MAX_EDGES = 20
TIMEOUT = 600
EXIT_OK, EXIT_UNDRAWABLE, EXIT_USAGE, EXIT_UNKNOWN = 0, 1, 2, 4
BAD_MARK = "⚠ "
# 言葉に使えない文字（Mermaid の構文の文字）
FORBIDDEN = set('":;#<>{}[]|`')
# TLC v1.8.0 は初めの状態でない節点に `tooltip`（状態そのもの。`ALIAS` が無ければ `label` と同じ）を足す（#1892）——読むのは `label`
NODE = re.compile(r'(-?\d+) \[label="((?:[^"\\]|\\.)*)"(?:,tooltip="(?:[^"\\]|\\.)*")?(,style = filled)?\];?')
# 活性を確かめる設定のとき TLC が書く、行為の名前の無い足踏み（同じ状態に留まる）の辺
# （v1.8.0 は `-dump dot,stuttering` のときだけ書き、`color="lightgray"` を足す。#1892）
STUTTER = re.compile(r'(-?\d+) -> (-?\d+) \[style="dashed"(?:,color="lightgray")?\];?')
EDGE = re.compile(r'(-?\d+) -> (-?\d+) \[label="((?:[^"\\]|\\.)*)"(?:,[^\]]*)?\];?')
# 引数を足した行為のラベル（`<名前>(<引数>)`。v1.8.0。#1892）
ACTION_WITH_ARGS = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\((.*)\)", re.DOTALL)
STATE = re.compile(r"State (\d+): <(.*)>$")
QUEUE = re.compile(r"(\d+) states? left on queue")
TRACE_START = ("is violated", "Deadlock reached", *tlc.TEMPORAL_MARKS)
# 反例の本体の前置き（反例の印の後ろに TLC が書く行）。ほかの `Error: ` の行は、TLC が走りきらなかった印
BEHAVIOR = ("Error: The behavior up to this point is:", "Error: The following behavior constitutes a counter-example:")
INITIAL = "by the initial state:"
# 一時ディレクトリの名前の頭（後ろに持ち主の pid）と、片付ける信号（#1594）
PREFIX = "spec-loop-statechart-"
OWNED = re.compile(re.escape(PREFIX) + r"([1-9][0-9]*)-[a-z0-9_]{8}")  # この版が作る形だけを丸ごと（pid は先頭が 0 でない 10 進、乱字は `tempfile` の英小文字・数字・`_` のちょうど 8 文字）。`\d`・前方だけの一致は作っていない名前まで消す
# 一時ディレクトリに書く、いま走らせている TLC のプロセスグループの番号（SIGKILL の後も TLC は別のセッションで走り続ける）
TLC_GROUP = ".tlc-group"
UNREADABLE = -1  # `.tlc-group` を読み出せない（権限）——プロセスグループの番号にはならない値
SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)


class Stop(Exception):
    """描かずに止まる（終了コードと理由）。"""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


class Interrupted(BaseException):
    """信号で止められた。`Exception` の子にしない——途中の `except Exception` に呑ませず、`with` の片付けまで上げる。"""

    def __init__(self, signum: int):
        super().__init__(signum)
        self.signum = signum


def on_signal(signum, frame):
    for sig in SIGNALS:  # 2 回目は無視する——片付けの途中で止めない
        signal.signal(sig, signal.SIG_IGN)
    raise Interrupted(signum)


def alive(pid: int) -> bool:
    """そのプロセスが居るか。分からない（権限・範囲の外）は居るほうに倒す。"""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (OSError, OverflowError):
        return True
    return True


def reclaim(base: Path) -> list[Path]:
    """持ち主の pid が居ない `spec-loop-statechart-<pid>-…` を消す（SIGKILL の残り）。(消したディレクトリ, TLC がまだ走っているので消さなかった (ディレクトリ, グループ))。"""
    gone, kept = [], []
    try:
        entries = sorted(base.iterdir())
    except OSError:
        return gone, kept
    for path in entries:
        found = OWNED.fullmatch(path.name)
        if not found or path.is_symlink() or not path.is_dir():
            continue
        if int(found.group(1)) == os.getpid() or alive(int(found.group(1))):
            continue
        group = running_group(path)
        if group is not None:  # 持ち主が SIGKILL されても TLC は走り続け、ここに書いている——消しても空かず見えなくなるだけなので、消さずに言う
            kept.append((path, group))
            continue
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            gone.append(path)
    return gone, kept


def running_group(path: Path) -> int | None:
    """そのディレクトリに書いた TLC のプロセスグループが、まだ居ればその番号。

    記録が無ければ None（消してよい）。記録を読み出せない（権限）・正の整数として読めない中身（UTF-8 でない・数字でない・0 以下。本体はこの形を書かない）は
    `UNREADABLE`——走っているかを決められないので、消さない側に倒す（例外で起動を止めない）。
    """
    try:
        raw = (path / TLC_GROUP).read_bytes()
    except FileNotFoundError:
        return None
    except OSError:  # 権限などで読めない
        return UNREADABLE
    try:
        group = int(raw.decode("ascii").strip())
    except ValueError:  # UTF-8・ASCII でない（UnicodeDecodeError も ValueError）・数字でない
        return UNREADABLE
    if group < 1:  # 0 は自分のグループ、負は別の意味の宛先——グループの番号ではない
        return UNREADABLE
    try:
        os.killpg(group, 0)
    except PermissionError:  # 別の利用者のグループが居る
        return group
    except (OSError, OverflowError):
        return None
    return group


def unescape(text: str) -> str:
    return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1), text)


def norm(value: str) -> str:
    return " ".join(value.split())


def assignments(text: str) -> dict[str, str]:
    """TLC が印字する状態（`/\\ x = 1` の並び、変数が 1 つなら `x = 1`）を 変数 → 値 にする。"""
    lines = [line for line in text.strip().splitlines() if line.strip()]
    chunks: list[str] = []
    if lines and lines[0].startswith("/\\ "):
        for line in lines:
            if line.startswith("/\\ "):
                chunks.append(line[3:])
            else:
                chunks[-1] += " " + line.strip()
    elif lines:
        chunks = [" ".join(line.strip() for line in lines)]
    state: dict[str, str] = {}
    for chunk in chunks:
        name, sep, value = chunk.partition(" = ")
        if not sep or not name.strip() or name.strip() in state:
            raise Stop(EXIT_UNKNOWN, f"状態の印字を読めない: {chunk!r}")
        state[name.strip()] = norm(value)
    if not state:
        raise Stop(EXIT_UNKNOWN, "状態の印字が空")
    return state


def key(state: dict[str, str]) -> tuple:
    return tuple(sorted(state.items()))


def action_name(label: str) -> str:
    """辺のラベルの行為の名前。TLC v1.8.0 は引数のある行為に引数を足す（`Write(a)`。TLC 2.19 は `Write`。#1892）——名前だけを読む。

    反例の段（`State <n>: <Write(a) line …>`）も先頭の名前だけを読むので、図の対応の `actions` は版に依らず名前で書ける。
    """
    m = ACTION_WITH_ARGS.fullmatch(label)
    return m.group(1) if m else label


def read_dot(text: str) -> tuple[dict[str, dict[str, str]], set[str], list[tuple[str, str, str]]]:
    """状態グラフ（`-dump dot,actionlabels`）を (節点 → 状態, 初めの節点, 辺 (元, 先, 行為)) にする。"""
    nodes: dict[str, dict[str, str]] = {}
    initial: set[str] = set()
    edges: list[tuple[str, str, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        node = NODE.fullmatch(line)  # 節点を先に読む——状態の値（`[k |-> v]`）が `->` を含む
        if node is not None:
            nodes[node.group(1)] = assignments(unescape(node.group(2)))
            if node.group(3):
                initial.add(node.group(1))
        elif STUTTER.fullmatch(line):
            a, b = STUTTER.fullmatch(line).groups()
            if a != b:
                raise Stop(EXIT_UNKNOWN, f"状態グラフに行為の名前の無い辺が別の状態へ向かう: {line[:120]!r}")
        elif line[:1].isdigit() or line.startswith("-"):
            m = EDGE.fullmatch(line)
            if m is None:
                raise Stop(EXIT_UNKNOWN, f"状態グラフの節点・辺を読めない（辺に行為の名前が無い・形が違う）: {line[:120]!r}")
            edges.append((m.group(1), m.group(2), action_name(unescape(m.group(3)))))
    if not nodes:
        raise Stop(EXIT_UNKNOWN, "状態グラフに節点が 1 つも無い")
    for a, b, _ in edges:
        if a not in nodes or b not in nodes:
            raise Stop(EXIT_UNKNOWN, f"状態グラフの辺が節点に無い状態を指す: {a} -> {b}")
    if not initial:
        raise Stop(EXIT_UNKNOWN, "状態グラフに初めの状態（style = filled）が無い")
    return nodes, initial, edges


def read_traces(out: str) -> list[tuple[bool, list[tuple[str | None, dict[str, str]]]]]:
    """TLC の出力の反例を、(行き止まりか, (段の行為（初めは None）, 状態) の並び) にする。時相の性質の反例は Stop(1)。"""
    traces: list[tuple[bool, list[tuple[str | None, dict[str, str]]]]] = []
    lines = out.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("Error: ") and any(mark in line for mark in TRACE_START):
            if any(mark in line for mark in tlc.TEMPORAL_MARKS):
                raise Stop(EXIT_UNDRAWABLE, "時相の性質の反例（繰り返しのある反例）は描かない")
            if line.startswith("Error: Action property"):
                raise Stop(EXIT_UNDRAWABLE, "行為の性質の反例は描かない（破るのは状態ではなく遷移で、最後の状態に印を付けると誤る）")
            trace: list[tuple[str | None, dict[str, str]]] = []
            deadlock = "Deadlock reached" in line
            i += 1
            if line.rstrip().endswith(INITIAL):  # 初めの状態が破る形——`State 1:` の見出しが無く、状態がすぐ続く
                body = []
                while i < len(lines) and lines[i].strip():
                    body.append(lines[i])
                    i += 1
                traces.append((deadlock, [(None, assignments("\n".join(body)))]))
                continue
            while i < len(lines):
                head = lines[i].strip()
                if head.startswith("Back to state") or head.endswith(": Stuttering"):
                    raise Stop(EXIT_UNDRAWABLE, "繰り返しのある反例は描かない")
                m = STATE.fullmatch(head)
                if m is None:
                    if head.startswith("Error: ") and any(mark in head for mark in TRACE_START):
                        break
                    if trace and head and not head.startswith("Error: The"):
                        break
                    i += 1
                    continue
                inner = m.group(2)
                named = re.match(r"[A-Za-z_][A-Za-z0-9_]*", inner)
                action = None if inner == "Initial predicate" else (named.group(0) if named else inner)
                body = []
                i += 1
                while i < len(lines) and lines[i].strip():
                    body.append(lines[i])
                    i += 1
                trace.append((action, assignments("\n".join(body))))
            if not trace:
                raise Stop(EXIT_UNKNOWN, "反例の印はあるが、反例の状態を読めない")
            traces.append((deadlock, trace))
            continue
        i += 1
    return traces


def check_label(where: str, label) -> str:
    if not isinstance(label, str) or not label.strip():
        raise Stop(EXIT_UNDRAWABLE, f"対応の {where} の言葉が空でない文字列でない: {label!r}")
    bad = sorted({ch for ch in label if ch in FORBIDDEN or ord(ch) < 32 or ord(ch) == 127})
    if bad:
        raise Stop(EXIT_UNDRAWABLE, f"対応の {where} の言葉「{label}」に使えない文字がある: {bad!r}")
    return label.strip()


def read_view(path: Path) -> tuple[list[tuple[dict[str, str], str]], dict[str, str], set[str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as e:
        raise Stop(EXIT_UNDRAWABLE, f"{path}: 対応を JSON として読めない（{e}）")
    if not isinstance(data, dict) or set(data) - {"states", "actions", "skip"} or not {"states", "actions"} <= set(data):
        raise Stop(EXIT_UNDRAWABLE, f"{path}: 対応は states・actions（と任意の skip）だけを持つオブジェクト")
    states = data["states"]
    if not isinstance(states, list) or not states:
        raise Stop(EXIT_UNDRAWABLE, f"{path}: states は 1 つ以上の並び")
    rules: list[tuple[dict[str, str], str]] = []
    for n, entry in enumerate(states, 1):
        if not isinstance(entry, dict) or set(entry) != {"when", "label"}:
            raise Stop(EXIT_UNDRAWABLE, f"{path}: states の {n} 番目は when・label だけを持つオブジェクト")
        when = entry["when"]
        if not isinstance(when, dict) or not when or not all(isinstance(k, str) and isinstance(v, str) for k, v in when.items()):
            raise Stop(EXIT_UNDRAWABLE, f"{path}: states の {n} 番目の when は 変数の名前 → 値の文字列 の空でないオブジェクト")
        rules.append(({k: norm(v) for k, v in when.items()}, check_label(f"states の {n} 番目", entry["label"])))
    actions = data["actions"]
    if not isinstance(actions, dict):
        raise Stop(EXIT_UNDRAWABLE, f"{path}: actions は 行為の名前 → 言葉 のオブジェクト")
    named = {name: check_label(f"actions の {name}", label) for name, label in actions.items()}
    skip = data.get("skip", [])
    if not isinstance(skip, list) or not all(isinstance(s, str) for s in skip):
        raise Stop(EXIT_UNDRAWABLE, f"{path}: skip は行為の名前の並び")
    if set(skip) & set(named):
        raise Stop(EXIT_UNDRAWABLE, f"{path}: actions と skip に同じ行為がある: {sorted(set(skip) & set(named))}")
    return rules, named, set(skip)


def label_of(state: dict[str, str], rules: list[tuple[dict[str, str], str]]) -> str | None:
    for when, label in rules:
        if all(state.get(name) == value for name, value in when.items()):
            return label
    return None


class NoView(Exception):
    """どの対応も、このモデルの状態の変数に当たらない（#2101）。"""


def used_variables(view) -> set[str]:
    return {v for when, _ in view[0] for v in when}


def pick_view(name: str, variables: set[str], views) -> list:
    """このモデルの状態の変数に当てはまる対応（並べた順）。`when` の変数が全部在るものが当てはまる。
    当てはまる対応が在れば、ほかの対応は見ない（どのモデルにも当てはまらない対応は、全部のモデルを見た後に `draw` が止める）。
    当てはまる対応が無く、一部だけ在る対応があれば、書き誤り（変数名の打ち間違い・別のモジュールの変数の混ざり）なので 1 で止める。どの対応も 1 つも無いなら、対応は別のモデルのものと読んで NoView。"""
    fits, disjoint, partial = [], [], []
    for file, view in views:
        used = used_variables(view)
        gone = sorted(used - variables)
        if not gone:
            fits.append(view)
        elif used & variables:
            partial.append((file, gone))
        else:
            disjoint.append((file, gone))
    if fits:  # 当てはまる対応が在れば、変数を共有する別のモジュールの対応が一部だけ当たっても止めない
        return fits
    if partial:
        file, gone = partial[0]
        where = f"（{file}）" if len(views) > 1 else ""
        raise Stop(EXIT_UNDRAWABLE, f"{name}.tla: 対応{where}の when が状態に無い変数を指す: {gone}")
    if len(views) == 1:
        raise NoView(f"{name}.tla: 対応の when が状態に無い変数を指す: {disjoint[0][1]}")
    raise NoView(f"{name}.tla: どの対応の when も状態に無い変数を指す（{'・'.join(f'{file}: {gone}' for file, gone in disjoint)}）")


def render(name: str, kind: str, dot: str, out: str, views, max_edges: int, seen: list[set[str]]) -> tuple[list[str], bool]:
    """1 つのモデルの節（Markdown の行）と、反例があったか。対応が当たらなければ NoView。このモデルの状態の変数を `seen` に足す。"""
    nodes, initial, edges = read_dot(dot)
    variables = {v for state in nodes.values() for v in state}
    seen.append(variables)
    first_missing = None
    for rules, actions, skip in pick_view(name, variables, views):
        labels: dict[str, str] = {}
        missing = []
        for node, state in nodes.items():
            label = label_of(state, rules)
            if label is None:
                missing.append(" /\\ ".join(f"{k} = {v}" for k, v in sorted(state.items())))
            else:
                labels[node] = label
        if not missing:  # 言葉の無い状態が 1 つも無い最初の対応を使う（同じ変数名を持つ別のモジュールの対応が先に並んでいても、次の対応へ進む）
            break
        first_missing = first_missing or missing
    else:
        raise Stop(EXIT_UNDRAWABLE, f"{name}.tla: 対応に言葉の無い状態が {len(first_missing)} 個ある（例: {first_missing[0]}）")
    by_key = {key(state): node for node, state in nodes.items()}
    edge_set = set(edges)
    traces = read_traces(out)
    walks: list[list[tuple[str | None, str]]] = []
    for _, trace in traces:
        walk = []
        for action, state in trace:
            node = by_key.get(key(state))
            if node is None:
                raise Stop(EXIT_UNKNOWN, f"{name}.tla: 反例の状態が状態グラフに無い")
            if walk and (walk[-1][1], node, action) not in edge_set:
                raise Stop(EXIT_UNKNOWN, f"{name}.tla: 反例の段（{action}）が状態グラフの辺に無い")
            walk.append((action, node))
        walks.append(walk)
    bad_nodes = {walk[-1][1] for walk in walks}
    # 不変条件の反例の最後の状態は、同じ言葉のどの状態とも食い違う。行き止まりの反例の最後の状態は、同じ言葉の状態のうち
    # 先へ進める（別の状態への辺を持つ）ものとだけ食い違う——TLC が行き止まりで止まると、同じ言葉のほかの終わりの状態は展開されず報告されない
    broken = {labels[walk[-1][1]] for walk, (dead, _) in zip(walks, traces) if not dead}
    moving = {a for a, b, _ in edges if a != b}
    bad_labels = {labels[n] for n in bad_nodes}
    mixed = sorted(lab for lab in bad_labels
                   if any(labels[n] == lab and n not in bad_nodes and (lab in broken or n in moving) for n in nodes))
    if mixed:
        raise Stop(EXIT_UNDRAWABLE, f"{name}.tla: 規則を破る状態と破らない状態を同じ言葉にまとめている: {mixed}")
    view_edges: set[tuple[str, str, str]] = set()
    for a, b, action in edges:
        if action in skip:
            if labels[a] != labels[b]:
                raise Stop(EXIT_UNDRAWABLE, f"{name}.tla: skip の行為 {action} が別の状態へ移る（描かずに消せない）")
            continue
        if action not in actions:
            raise Stop(EXIT_UNDRAWABLE, f"{name}.tla: 対応に言葉の無い行為がある: {action}")
        view_edges.add((labels[a], labels[b], actions[action]))
    steps: dict[tuple[str, str, str], list[int]] = {}
    path_lines = []
    number = 0
    if walks:
        walk = walks[0]
        path_lines.append(f"- はじめ: {mark(labels[walk[0][1]], bad_labels)}")
        for (_, prev), (action, node) in zip(walk, walk[1:]):
            if action in skip:
                continue
            number += 1
            edge = (labels[prev], labels[node], actions[action])
            steps.setdefault(edge, []).append(number)
            path_lines.append(f"- {number}.「{actions[action]}」→ {mark(labels[node], bad_labels)}")
    starts = {labels[n] for n in initial}
    states = bfs_order(starts, view_edges, set(labels.values()))
    drawn_edges = view_edges
    notes = []
    if any(dead for dead, _ in traces):
        notes.append(f"TLC が行き止まり（次に進める操作の無い状態）を見つけた。行き止まりの状態にも `{BAD_MARK.strip()}` を付けた。")
    if len(view_edges) > max_edges:
        if walks:
            states = bfs_order(starts, set(steps), {labels[n] for _, n in walks[0]})
            drawn_edges = set(steps)
            notes.append(f"遷移が {len(view_edges)} 本あり、{max_edges} 本を超えるので、反例までの経路だけを描いた。")
        else:
            notes.append(f"遷移が {len(view_edges)} 本あり、{max_edges} 本を超える（反例が無いので全部を描いた）。")
    queued = QUEUE.findall(out)
    if queued and int(queued[-1]) != 0:
        notes.append("TLC が途中で止まった（待ちの状態が残った）ので、図は全体ではない。")
    ids = {label: f"s{i}" for i, label in enumerate(states, 1)}
    chart = ["```mermaid", "stateDiagram-v2"]
    chart += [f"    {ids[label]}: {mark(label, bad_labels)}" for label in states]
    chart += [f"    [*] --> {ids[label]}" for label in states if label in starts]
    for a, b, action in sorted(drawn_edges, key=lambda e: (states.index(e[0]), states.index(e[1]), e[2])):
        text = action if (a, b, action) not in steps else f"{'・'.join(map(str, steps[(a, b, action)]))}. {action}"
        chart.append(f"    {ids[a]} --> {ids[b]}: {text}")
    shown_bad = [ids[label] for label in states if label in bad_labels]
    if shown_bad:
        chart.append("    classDef violated fill:#fde2e2,stroke:#c62828,stroke-width:2px")
        chart += [f"    class {i} violated" for i in shown_bad]
    chart.append("```")
    result = "反例あり" if walks else "反例なし"
    lines = [f"## {name}.tla（{kind}）", "",
             f"- 結果: {result}（状態 {len(set(labels.values()))}・遷移 {len(view_edges)}。TLC の状態 {len(nodes)}・遷移 {len(edge_set)}）"]
    lines += [f"- {note}" for note in notes]
    lines += ["", *chart, ""]
    if walks:
        lines += [f"反例の経路（`{BAD_MARK.strip()}` は規則を破る状態）:", "", *path_lines, ""]
    return lines, bool(walks)


def bfs_order(starts: set[str], edges: set[tuple[str, str, str]], among: set[str]) -> list[str]:
    """状態の言葉を、初めの状態から幅優先でたどった順に並べる（たどれないものは後ろに名前の順で）。"""
    following: dict[str, list[tuple[str, str]]] = {}
    for a, b, action in edges:
        following.setdefault(a, []).append((action, b))
    queue = sorted(starts & among)
    seen = set(queue)
    order: list[str] = []
    while queue:
        current = queue.pop(0)
        order.append(current)
        for _, b in sorted(following.get(current, [])):
            if b in among and b not in seen:
                seen.add(b)
                queue.append(b)
    return order + sorted(among - seen)


def mark(label: str, bad: set[str]) -> str:
    return f"{BAD_MARK}{label}" if label in bad else label


def draw(call: str, directory: Path, max_edges: int, timeout: int, controls: bool, cache: bool = False) -> tuple[str, list[str]]:
    """対象の図（Markdown）と、標準エラーに出す行。描けなければ Stop。"""
    if not directory.is_dir():
        raise Stop(EXIT_UNKNOWN, f"{directory}: ディレクトリでない")
    try:
        records, problems = baseline.read_records(directory / baseline.README)
    except baseline.Unjudged as e:
        raise Stop(EXIT_UNKNOWN, str(e))
    if problems:
        raise Stop(EXIT_UNKNOWN, "・".join(problems))
    models = baseline.FILE.findall(records.get(rerun.MODEL_ITEM, ""))
    control_files = baseline.FILE.findall(records.get(rerun.CONTROL_ITEM, ""))
    broken = rerun.entries(control_files)
    bodies = [n for n in rerun.entries(models) if n not in broken]
    if not bodies:
        raise Stop(EXIT_UNKNOWN, f"{directory}: {rerun.MODEL_ITEM}に TLC のモデル（同じ名前の .tla と .cfg）が無い")
    if controls and not broken:
        raise Stop(EXIT_UNKNOWN, f"{directory}: --controls だが {rerun.CONTROL_ITEM}に TLC のモデルが無い")
    views = list(dict.fromkeys(baseline.FILE.findall(records.get(VIEW_ITEM, ""))))
    if not views:
        raise Stop(EXIT_UNKNOWN, f"{directory}: 記録の「{VIEW_ITEM}」にファイルの名前が 1 つも無い——変数名を出さないので、対応なしでは描かない")
    names = list(dict.fromkeys(models + control_files + views))
    for name in names:
        source = directory / name
        if "/" in name or name in (baseline.README, ".", "..") or source.is_symlink() or not source.is_file():
            raise Stop(EXIT_UNKNOWN, f"{directory}: 一覧のファイル「{name}」がこのディレクトリの通常のファイルとして無い")
    views = [(file, read_view(directory / file)) for file in views]
    targets = [(n, "本体") for n in bodies] + ([(n, "陽性対照（わざと壊した版）") for n in broken] if controls else [])
    sections: list[str] = []
    notes: list[str] = []
    undrawn: list[str] = []  # 対応が当たらず描かなかった本体のモデルの理由（#2101）
    drawn_controls = 0
    seen: list[set[str]] = []  # 走らせたモデルごとの状態の変数
    with tempfile.TemporaryDirectory(prefix=f"{PREFIX}{os.getpid()}-") as tmp:
        for name in names:
            shutil.copyfile(directory / name, Path(tmp) / name)
        for name, kind in targets:
            dot_name = f"{name}.dump.dot"
            # 経路とグラフが要る——呼び方に何があっても 1 ワーカー・指紋を固定して走らせる（#1602。`check-tlc.py` の「ワーカーの数と指紋」）
            command = f"{tlc.for_trace(call)} -continue -dump dot,actionlabels {shlex.quote(dot_name)}"
            group = lambda proc: (Path(tmp) / TLC_GROUP).write_text(str(proc.pid), encoding="utf-8")  # noqa: E731
            if cache:  # 入力が前の回と同じなら記録した出力と状態グラフを返す（#1881）
                rc, out, cached = tlc_cache.run(command, tmp, name, timeout, started=group, remember_timeout=True)
            else:
                rc, out = tlc.run_model(command, tmp, name, timeout, started=group)
                cached = None
            dot_path = Path(tmp) / dot_name
            (Path(tmp) / f"{name}.dump_liveness.dot").unlink(missing_ok=True)  # 活性の挙動グラフ——図は読まない（#1594）
            if rc is None or not (tlc.GOOD_MARK in out or rerun.violated(out)) or not dot_path.is_file():
                why = f"。{cached}" if rc is None and cached else ""  # 時間切れを覚えた・前の回の時間切れで試さなかった（#1980）
                raise Stop(EXIT_UNKNOWN, f"{directory}: {name}.tla を TLC が走りきらなかった（終了コード {rc}{why}）: {tlc.tail(out)}")
            odd = [line for line in out.splitlines()
                   if line.startswith("Error: ") and not any(mark in line for mark in TRACE_START) and not line.startswith(BEHAVIOR)]
            if odd:  # 反例の後に評価の誤りで止まった形——状態グラフが途中で切れている
                raise Stop(EXIT_UNKNOWN, f"{directory}: {name}.tla を TLC が走りきらなかった（終了コード {rc}。{odd[0]}）")
            dot = dot_path.read_text(encoding="utf-8", errors="replace")
            dot_path.unlink()  # 読んだら消す——溜まるのを 1 モデル分にする（#1594）
            try:
                lines, found = render(name, kind, dot, out, views, max_edges, seen)
            except NoView as e:
                if kind == "本体":
                    undrawn.append(str(e))
                notes.append(f"{directory}: {name}.tla（{kind}）: 対応の無いモデルなので描かなかった（{e}）")  # 変数名は図に出さない——標準エラーだけ
                sections += [f"## {name}.tla（{kind}）", "", "- 描いていない: 対応の無いモデル（どの対応の `when` も、このモデルの状態に無い変数を指す）", ""]
                continue
            drawn_controls += kind != "本体"
            if kind != "本体" and not found:
                raise Stop(EXIT_UNKNOWN, f"{directory}: 陽性対照 {name}.tla で違反が出ない（印を付ける形を確かめられない。空振りの疑い）")
            notes.append(f"{directory}: {name}.tla（{kind}）: {'反例あり' if found else '反例なし'}" + (f"（{cached}）" if cached else ""))
            sections += lines
    if len(undrawn) == len(bodies):  # 1 つも描けないなら、対応の誤りと読む（描いたものがあれば、描かなかったモデルは名指しして残す）
        raise Stop(EXIT_UNDRAWABLE, "・".join(undrawn))
    if broken and controls and not drawn_controls:  # 陽性対照が 1 つも描けない（対応が当たらない）なら、印を付ける形を確かめられない
        raise Stop(EXIT_UNKNOWN, f"{directory}: 陽性対照が 1 つも描けない（対応が当たらない。印を付ける形を確かめられない。空振りの疑い）")
    # どのモデルにも当てはまらない対応は、ほかの対応で全部描けていても止める（#2101）。走らせていない陽性対照の変数は `.tla` の語で見る
    unrun = [] if controls else [set(re.findall(r"\w+", (directory / f"{n}.tla").read_text(encoding="utf-8", errors="replace"))) for n in broken]
    lost = [f"{file}: {sorted(used_variables(view) - set().union(*seen)) or sorted(used_variables(view))}" for file, view in views
            if not any(used_variables(view) <= names for names in seen + unrun)]
    if lost:
        raise Stop(EXIT_UNDRAWABLE, f"{directory}: 当てはまるモデルの無い対応がある（変数名の書き誤りか、要らない対応）——{'・'.join(lost)}")
    head = [f"# 状態遷移図: {directory.resolve().name}", "",
            "<!-- 生成物: spec-loop の scripts/formal-statechart.py が、保存したモデルと対応から作った。手で直さない -->", ""]
    return "\n".join(head + sections).rstrip("\n") + "\n", notes


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="保存した TLC のモデルを状態遷移図（Mermaid）にする")
    parser.add_argument("root", type=Path, help="正本リポジトリの根（CLAUDE.md の在る場所）")
    parser.add_argument("directory", type=Path, help="spec/formal/<対象> のディレクトリ")
    parser.add_argument("--out", type=Path, help="書く先（無ければ標準出力）")
    parser.add_argument("--controls", action="store_true", help="陽性対照の図も描く")
    parser.add_argument("--max-edges", default=str(MAX_EDGES), help=f"これを超えたら反例までの経路だけを描く（既定 {MAX_EDGES}）")
    parser.add_argument("--timeout", default=str(TIMEOUT), help=f"1 回の検査の上限の秒（既定 {TIMEOUT}）")
    parser.add_argument("--cache", action="store_true", help="入力の指紋が前の回と同じなら TLC を起こさず記録した出力と状態グラフを返す（#1881。同梱の tlc-cache.py）")
    parser.add_argument("--no-cache", action="store_true", help=f"環境変数 {tlc_cache.DEFAULT_ENV} に依らずキャッシュを使わない（#1980）")
    parser.add_argument("--no-cache-reason", help="--no-cache の理由（#2177）")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_USAGE
    for flag, value in (("--max-edges", args.max_edges), ("--timeout", args.timeout)):
        if not value.isdigit() or int(value) < 1:
            print(f"{flag} は 1 以上の整数: {value!r}", file=sys.stderr)
            return EXIT_USAGE
    if args.out is not None and not args.out.parent.is_dir():
        print(f"--out の親のディレクトリが無い: {args.out.parent}", file=sys.stderr)
        return EXIT_USAGE
    if args.cache and args.no_cache:
        print("--cache と --no-cache は一緒に付けない", file=sys.stderr)
        return EXIT_USAGE
    refusal = tlc_cache.no_cache_refusal(args.no_cache, args.no_cache_reason)  # #2177
    if refusal:
        print(refusal, file=sys.stderr)
        return EXIT_USAGE
    args.cache = tlc_cache.wanted(args.cache, args.no_cache)  # 環境変数の既定（#1980）
    if args.no_cache_reason:
        print(f"注記: {tlc_cache.no_cache_note(args.no_cache_reason)}", file=sys.stderr)
    for sig in SIGNALS:
        if signal.getsignal(sig) is not signal.SIG_IGN:  # 親が無視にしたもの（`nohup` の SIGHUP・`&` の SIGINT）は無視のまま
            signal.signal(sig, on_signal)
    try:
        return run(args)
    except Interrupted as stop:
        # 片付け（TemporaryDirectory の rmtree）の途中に届いた信号で、片付けが途切れていることがある——自分の pid のものを消し直す（信号はもう無視している）
        for path in Path(tempfile.gettempdir()).glob(f"{PREFIX}{os.getpid()}-*"):
            shutil.rmtree(path, ignore_errors=True)
        print(f"描かなかった: 信号 {signal.Signals(stop.signum).name} で止められた（TLC を止め、一時ディレクトリを消した）", file=sys.stderr)
        if args.out is not None:
            print(f"{args.out} には触っていない", file=sys.stderr)
        return 128 + stop.signum


def run(args) -> int:
    gone, kept = reclaim(Path(tempfile.gettempdir()))
    for path in gone:
        print(f"持ち主の居ない一時ディレクトリを消した: {path}", file=sys.stderr)
    for path, group in kept:
        if group == UNREADABLE:
            print(f"持ち主の居ない一時ディレクトリだが、TLC のプロセスグループの記録（{TLC_GROUP}）が読めない（権限か、本体の書かない中身）ので消していない: {path}"
                  f"（TLC が走っていないことを確かめてから手で消す）", file=sys.stderr)
            continue
        print(f"持ち主の居ない一時ディレクトリだが、TLC（プロセスグループ {group}）がまだ書いているので消していない: {path}"
              f"（止めるなら kill -9 -{group}。止めた後の起動が消す）", file=sys.stderr)
    try:
        call, _, note = tlc.read_declarations(args.root)
    except tlc.Unknown as e:
        call, note = None, str(e)
    try:
        if call is None:
            raise Stop(EXIT_UNKNOWN, f"TLC の呼び方が無い（{note}。正本の CLAUDE.md の `{tlc.CALL_KEY}` の行。`command -v` では探さない）")
        text, notes = draw(call, args.directory, int(args.max_edges), int(args.timeout), args.controls, args.cache)
    except Stop as stop:
        print(f"描かなかった: {stop}", file=sys.stderr)
        if args.out is not None:
            print(f"{args.out} には触っていない", file=sys.stderr)
        return stop.code
    for sig in SIGNALS:  # 描けた後は止めない——書いたのに「触っていない」と言わない
        signal.signal(sig, signal.SIG_IGN)
    for line in notes:
        print(line, file=sys.stderr)
    if args.out is None:
        sys.stdout.write(text)
    else:
        temp = args.out.with_name(f".{args.out.name}.tmp")
        temp.write_text(text, encoding="utf-8")
        os.replace(temp, args.out)
        print(f"書いた: {args.out}", file=sys.stderr)
    return EXIT_OK


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も 2。トレースバックの 1（描けない）に化けさせない
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。描いていない", file=sys.stderr)
        sys.exit(2)
