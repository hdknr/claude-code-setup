#!/usr/bin/env python3
"""コードのモデルが今のコードを写しているかを、実装を動かして取った記録と照らす（トレース検証。#2129）。

usage:
    python3 formal-trace.py record <アダプタ.py> --out <記録.json> [--runs <件数>] [--seed <数>] [--step-timeout <秒>]
    python3 formal-trace.py match <保存したモデルの対象のディレクトリ> --code-model <dir> --map <対応表.json> --record <記録.json> --spec-loop <dir> [--canon <dir>] [--timeout <秒>]
    python3 formal-trace.py match <保存したモデルの対象のディレクトリ> --not-recorded <理由>

**いつ使い、結果ごとにどうするかは `references/formal-trace.md` を正とする**（このスキルと同じ場所にある）。ここにあるのは、機械で決まる部分の決まりだけ。
cwd は周の worktree（実装のリポジトリ）。モデルと記録の読み方・弱めた写しの見分けは同じ場所の `formal-sync.py`、TLC の呼び方は spec-loop の `check-formal-rerun.py`・`check-tlc.py` を読み込む——写さない。
**アダプタ・対応表・記録は、コードのモデルと同じくリポジトリの外に置く**（製品のコードにもテストにも足さない）。`--out` がどれかの git の作業ツリーの中なら書かずに 2。

## record — 実装を 1 段ずつ動かして記録を取る（Python の実装）

アダプタは周が書く Python のファイルで、次の名前を持つ:

| 名前 | 中身 |
| --- | --- |
| `CALLERS` | 呼び出し手の名前の並び（モデルの利用者に当たる。1 つ以上） |
| `ENTRIES` | 入口の名前 → `{"run": 関数, "steps": [段の名前, …], "args": [引数, …], "times": 回数}`。`run(who, args, checkpoint)` が実装を呼ぶ。`steps` は段の口（`checkpoint`）を持つ入口だけに書く——**無ければ呼び出し全部を 1 段として記録する**。`args` は乱数の順で選ぶ引数（対応）の候補（省けば空の 1 つ）。`times` は乱数の順で 1 人がその入口を呼ぶ回数の上限（省けば無し）——**モデルが 1 人に何度も呼ばせない（終わったら戻らない）なら書く** |
| `CASES` | 仕様のトレースのケースの id → `{"calls": {呼び出し: [呼び出し手, 入口, 引数]}, "steps": [[呼び出し, 段], …], "setup": 関数（任意。`reset` の後に呼ぶ）}` |
| `reset()` | 状態を初めに戻す（モデルの `Init` に当たる状態にする） |
| `observe()` | モデルの変数に当たる状態を、実装の外から 1 回の読み取りで取り、対応（名前 → 値）で返す |

記録する実行は、`CASES` の全部（段の順のとおり）と、`ENTRIES` の全部から選んだ乱数の順（`--runs`。既定 20 件。呼び出し手ごとに 1〜3 回）。seed は固定（`--seed`。既定 2129）で、同じアダプタと実装から同じ順になる。
乱数の i 件目は、最初の呼び出し手の最初の呼び出しを i 番目の入口にする（どの入口も、件数が足りれば必ず出る）。

**1 度に動くのは 1 つの呼び出しだけである**——呼び出しは自分の番が来るまで始めず、口を持つ入口は「口で止まる → 進める → 次の口か終わりまで」を 1 段、口の無い入口は始まりから終わりまでを 1 段とし、
段が終わって全部が止まっている間に `observe()` を呼ぶ。最初の口より前の処理は最初の段に、最後の段の後の処理は最後の段に入る。
実行ごとに別のプロセスで動かす。段が `--step-timeout`（既定 5 秒）のうちに次の口か終わりに来ない・`steps` に無い段の口を呼んだ・口を 1 回も呼ばずに終わった・ケースの段の順と合わない・
段の後の `observe()` が失敗する（排他を持ったまま口で止まっている、など）実行は、**順を強制できなかったとして捨て、理由を記録の `blocked` に残す**（途中までの記録も使わない）。

## 記録の形（JSON。言語に依らない——ほかの言語の実装は、同じ形の記録を自分で作る）

```json
{"format": 1, "language": "Python", "seed": 2129, "files": {"app/stock.py": "<sha256>"}, "blocked": [{"run": "乱数の順 3", "why": "…"}],
 "logs": [{"run": "ケース F-003-C2", "case": "F-003-C2", "initial": {"stock": 2},
           "steps": [{"call": "first", "who": "u1", "step": "reserve.read", "args": {}, "after": {"stock": 2}}]}]}
```

`step` は、口を持つ入口なら `<入口>.<段>`、口の無い入口なら `<入口>`。`case` は乱数の順なら `null`。`files` は動かした実装のファイル（リポジトリの根から）の指紋で、`blocked` と、`language` が `Python` でない記録の `files` は省ける。
値は整数・真偽・文字列・並び（TLA+ の列）・文字列を鍵にした対応（レコード／関数）と、`{"$set": [値, …]}`（集合）・`{"$map": [[鍵, 値], …]}`（文字列でない鍵の関数）・`{"$tla": "<式>"}`（モデルの定数など）。小数と null は書けない。
アダプタの `observe()` は、集合・組・文字列でない鍵の辞書をそのまま返してよい（この形に直す）。
文字列は TLA+ の同じ文字列になる。**TLC が字句の誤り（`Lexical error`）で止まったときだけ、TLC 2.19 が読めない文字（漢字・かなの一部・絵文字など）を文字 `\\u{16 進}` の綴りに置き換えて走らせ直す**——
その TLC では、モデルにもその文字は書けない（v1.8.0 はどの文字も読むので、置き換えない）。元から `\\u{` を含む文字列は書けない。`` ` `` を含む文字列は TLC 2.19 が読めず、`照らせなかった` になる。
**TLC 2.19 は、Java の既定の文字コードでファイルを読む**——ASCII なら（Java 17 までの C / POSIX のロケール・`-Dfile.encoding=US-ASCII`）、違う日本語の値が等しくなる。そこで、TLC を呼ぶときだけ環境変数 `_JAVA_OPTIONS` の後ろに `-Dfile.encoding=UTF-8` を足す
（元の値は残す。呼び方に直に書いた `-Dfile.encoding` と `JAVA_TOOL_OPTIONS` より優先される）。それが届かない Java（コンテナの中・環境を消す包み）は、モデル（注釈も。EUC-JP で読むと、日本語の直後の改行が消えて次の行まで注釈になることがある）・記録・対応表の式・`.cfg` の定数に ASCII の外の文字があるときだけ、UTF-8 で読んだかを TLC に確かめさせ（`品` と 16 bit に収まらない漢字 1 つを並べた文字列の長さが 3 か。`.cfg` にあれば、そこに書いた同じ文字列と等しいか）、読んでいなければ `照らせなかった` にする
（EUC-JP・CESU-8 などのほかの文字コードも同じ。違う文字を区別できる ISO-8859-1 でも——文字列の長さが変わる）。

## 対応表の形（JSON）

```json
{"observe": {"stock": "stock"}, "model_values": ["u1", "u2"], "not_recorded": {"refund": "<記録できない理由>"},
 "steps": {"reserve.read": "ReadStock(r.who)", "reserve.write": ["WriteStock(r.who)", "WriteHeld(r.who)"], "cancel": "Cancel(r.who)"}}
```

| 鍵 | 中身 |
| --- | --- |
| `observe` | 記録の状態の名前 → モデルの状態の式（ふつうは変数の名前）。1 つ以上 |
| `steps` | 記録の段 → **コードのモデルの一歩**（TLA+ の式）。`r.who`・`r.args.<名前>` を使える。**状態を変えない段は `NoChange`**（モデルの変数の全部を変えない。段に分けていないモデルの「読む」段、操作の前で口を続けて呼ぶ実装の先の段など）。**口と口の間でモデルが 2 歩以上進むなら、式を順に並べる**（並びの全部が起きた後だけを記録の後の状態と照らす）。プライム・`r.after`・`DLT_` で始まる名前は書けない（モデルを通さずに合わせられる） |
| `model_values` | （任意）記録の文字列のうち、モデルではモデル値（`Users = {u1, u2}` の `u1`）であるもの |
| `not_recorded` | （任意）記録しない入口 → 理由（段が 2 つ以上あるのに口が無い、など） |
| `body` | （任意）本体の `.tla` の名前（`.tla` を除く）。本体が 2 つ以上あるときに要る |

## match — 記録をコードのモデルが再現できるか

コードのモデルを一時ディレクトリに写し、記録を 1 段ずつ読むモジュール（`DevLoopTrace`）を隣に作って TLC で走らせる。1 段は「その段に対応させた一歩（並びなら順に全部）が起き、着いた状態の `observe` の式の値が記録の後の状態に等しい」。
**記録の値は一歩の外で照らす**——一歩の中で照らすと、一歩が次の値を決めていない変数に TLC が記録の値を入れてしまい、必ず合う。
全部の記録を 1 回の TLC で照らし、TLC が途中で止まったら 1 件ずつ照らし直す（1 件の誤りで、ほかの記録の `再現できない` を失わない）。
性質・制約・対称性は使わない（本体の `.cfg` の `CONSTANT` だけを使う）。見えない変数（途中の状態など）は何でもよい。

最後の行が計画に写す行である: `トレースの照合: <対象> <結果>`。結果は上から順に決まる:

1. **`再現できない`**（1）——初めの状態が合った記録のうち、最後の段まで進めなかったものがある。段に対応させた一歩がモデルの変数の次の値を決めていない（行為の書き忘れ・断る枝の `NoChange` の書き忘れ）・モデルの値と記録の値の種類が違う、で TLC が止まった記録も数える。
2. **`照らせなかった`**（4）——1 でなく、次のどれかがある: 記録が無い（`--not-recorded`）・`not_recorded` の入口がある・捨てた実行がある・初めの状態が合わない記録がある・
   仕様のトレースのケースの記録が無いか段の順が違う・対応表に無い段が記録にある・対応表の段が記録に 1 度も出ない・`実装の対応` の行為が対応表のどこにも出ない（行為が使う内側の行為を名指せば出たと数える。ほかの対応の行為と共有する内側の行為は数えない）・記録の後に実装のファイルが変わった・`実装の対応` の `.py` を記録が読み込んでいない（`language` が `Python` の記録）・
   コードのモデルが行為のほかを変えている（`formal-sync.py` の「弱めた違い」）・TLC が走らない／終わらない・ASCII の外の文字があるのに TLC の Java が UTF-8 で読んでいない（このときは 1 も言わない——モデルの条件も文字を取り違える）・**値を 1 つ壊した記録の写し（対応表の段ごとに毎回自分で足す陽性対照）まで再現できたか、写しを作れないか、写しの回で TLC が止まった**。
3. **`再現できた`**（0）——1 でも 2 でもない。

`注記:` の行は結果を変えない: 記録の中の実装の例外（業務の断りか、アダプタの呼び間違いかは人が見る）・記録でどの状態も変えなかった段（書く値を照らせていない）・照らしていないモデルの変数・`Python` でない記録か `.py` でない対応のファイルで、動かしたことを確かめられないもの。

## 終了コード

| | |
| --- | --- |
| 0 | `record`: 書いた（捨てた実行があっても。数を出す）／`match`: `再現できた` |
| 1 | `match`: `再現できない` |
| 2 | 判定できない（引数・アダプタ・対応表・記録の形が違う、モデルが無い、spec-loop が読めない） |
| 4 | `match`: `照らせなかった` |

## 何を守り、何を守らないか

守る:

| 守ること | 破る形 |
| --- | --- |
| **1. 段の後の状態がモデルの一歩と違えば `再現できない`** | 状態を照らさない |
| **2. 段に対応させた一歩が起きなければ `再現できない`** | 段の名前を見ない |
| **3. 初めの状態が合わなければ `再現できない` でなく `照らせなかった`** | 初めの状態の食い違いを 1 段目の失敗と読む |
| **4. 口の無い入口は、番が来るまで始めず、呼び出し全部を 1 段として記録する** | 初めに全部の呼び出しを始める |
| **5. 順を強制できない実行を捨て、`照らせなかった` にする** | 途中までの記録を使う・捨てたことを言わない |
| **6. 仕様のトレースのケースの記録が無い・段の順が違えば `照らせなかった`** | 乱数の順だけで通る |
| **7. 対応の行為が対応表のどこにも出なければ `照らせなかった`** | 取り消しなどの入口を書き忘れたまま通る |
| **8. 対応表の段が記録に出ない・記録の段が対応表に無ければ `照らせなかった`** | 動かしていない段を照らしたことにする |
| **9. 段ごとの壊した写しが再現できたら（写しを作れなくても）`照らせなかった`** | 空振りした照らし方が緑になる |
| **10. 記録の後に実装が変わったら `照らせなかった`** | 直す前のコードの記録で通る |
| **11. `not_recorded` の入口があれば、ほかが再現できても `照らせなかった`** | 記録していない入口を照らしたことにする |
| **12. 再現できない記録があれば、照らせなかった理由があっても `再現できない`** | 理由を 1 つ書けば止まらなくなる |
| **13. 対応表の式から記録の後の状態を引けない**（プライム・`r.after`・`DLT_` の名前を断り、式に渡す `r` にも後の状態を入れない） | 記録の値を写すだけの一歩で必ず合う |
| **14. 行為のほかを変えたコードのモデルは `照らせなかった`** | `rerun` に渡したものと違うモデルで通る |
| **15. 記録を git の作業ツリーの中に書かない** | 周の差分に記録が混ざる |
| **16. 一歩が次の値を決めていなければ `再現できない`** | 書き忘れた変数に記録の値が入って必ず合う |
| **17. 1 件で TLC が止まっても、ほかの記録の `再現できない` を出す** | 値の種類の違い 1 つで、読み違えが `照らせなかった` に隠れる |
| **18. 記録の 1 段をモデルの 2 歩以上と照らせる** | 段より細かく分けた正しいモデルが `再現できない` になる |
| **19. Python の記録が対応のファイルを読み込んでいなければ `照らせなかった`** | 別の場所の写しを動かした記録で緑になる |
| **20. ASCII の外の文字があるのに、TLC の Java が UTF-8 で読んでいなければ `照らせなかった`** | 既定の文字コードが ASCII の Java で、日本語の値の違いが消えて必ず合う |

守らない（**だから関門の確かめを残す**——`references/formal-sync.md` の「関門に渡す」）:

| 守らないもの | なぜ |
| --- | --- |
| **コードより広いモデル**（コードがしない動きも許す） | 記録を再現できるかだけを見る。対応表の式に条件の無い `\\/ NoChange` を足した広い一歩も同じ |
| **記録に出ない実行** | 記録した順と引数だけ。正しさの証明ではない |
| **対応表・アダプタの誤り**（段とモデルの一歩の取り違え・`observe` の読み違え・断る枝の条件の誤り） | 周が書く。取り違えはふつう `再現できない` に出るが、合ってしまう取り違えは見えない |
| **仕様の段より細かく分かれた実装の、名前の無い段** | 口と口の間は 1 段に見える。その間に割り込まれる競合は記録に出ない |
| **記録の 1 段に並べた歩の、間の状態** | 記録に無い。並びの後の状態だけを照らす |
| **Python のモジュールでない実装の変更**（SQL・設定・別のプロセスで動く実装） | 指紋を取るのは、記録の時に読み込んだモジュールのファイルだけ |
| **実装が背後で動かし続ける処理**（別のスレッド・ジョブ） | 止まっているのは呼び出しだけ。段の後の状態が後から変わりうる |
| **Python のほかの言語の実装を動かすこと** | `record` は Python だけ。`match` は記録の形だけを見る |

標準ライブラリだけを使う（`git` が要る）。テストは `scripts/test-formal-trace.py`（このプラグインのリポジトリの根の `scripts/`）。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import queue
import random
import re
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

REPRODUCED = "再現できた"
NOT_REPRODUCED = "再現できない"
NOT_LIT = "照らせなかった"
TRACE_KEY = "トレースの照合:"
FORMAT = 1
SEED = 2129
RUNS = 20
STEP_TIMEOUT = 5.0
TIMEOUT = 600
MAX_CALLS = 3  # 乱数の順で、1 人の呼び出し手が続けて呼ぶ回数の上限
SHOWN = 5  # 出力に並べる再現できない記録の数
MODULE = "DevLoopTrace"
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
VARIABLES = re.compile(r"^\s*VARIABLES?\b\s*([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)", re.MULTILINE)
EXTENDS = re.compile(r"^\s*EXTENDS\b\s*([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)", re.MULTILINE)
MARK = re.compile(r'<<"DLT", ([0-9]+), ([0-9]+)>>')
CAME = re.compile(r'<<"DLTS", ([0-9]+), ([0-9]+), ([0-9]+)>>')  # 状態に着いた（まだ照らしていない）
UNSPECIFIED = re.compile(r"not completely specified.*?variables? (?:is|are) not (?:assigned|defined):?\s*([A-Za-z0-9_, ]+)", re.DOTALL)  # 2.19 は assigned、v1.8.0 は defined
AFTER = re.compile(r"^/\\ DLT_([ij]) = ([0-9]+)$", re.MULTILINE)  # 止まった所までの道筋の状態
KINDS = re.compile(r"Attempted to (?:check equality|compare)")
QUOTED = re.compile(r'("(?:[^"\\]|\\.)*")')
UTF8 = 'export _JAVA_OPTIONS="${_JAVA_OPTIONS:+$_JAVA_OPTIONS }-Dfile.encoding=UTF-8"; '  # TLC を呼ぶシェルの頭。HotSpot はこの変数をコマンド行の後に読む
MISREAD = '<<"DLTU">>'  # TLC がファイルを UTF-8 で読んでいない
SAMPLE = "品\U00030080"  # UTF-8 で 3 バイトの文字と 4 バイトの文字。UTF-8 で読むと 16 bit の単位が 3 つ。2 バイトの `é` は EUC-JP・Big5 などでも 1 文字に読め、3 バイトまでの文字は CESU-8 でも読める。どちらも TLC 2.19 が読める文字（`spelled`）
ESCAPES = {'"': '\\"', "\\": "\\\\", "\n": "\\n", "\t": "\\t", "\f": "\\f", "\r": "\\r"}  # TLA+ の文字列の綴り
SPECIAL = ("$set", "$map", "$tla")


class Broken(Exception):
    """判定できない（終了コード 2）。"""


class Unforced(Exception):
    """順を強制できない実行（捨てる）。"""


# ---- 値 ------------------------------------------------------------------------------------------------------------------------

def encode(value, where: str = "値"):
    """Python の値を記録の形（JSON）に直す。書けない値は Broken。"""
    if isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [encode(v, where) for v in value]
    if isinstance(value, (set, frozenset)):
        return {"$set": sorted((encode(v, where) for v in value), key=lambda v: json.dumps(v, sort_keys=True))}
    if isinstance(value, dict):
        if len(value) == 1 and next(iter(value)) in SPECIAL:
            return value
        if all(isinstance(k, str) for k in value):
            return {k: encode(v, where) for k, v in value.items()}
        return {"$map": [[encode(k, where), encode(v, where)] for k, v in value.items()]}
    raise Broken(f"{where}: {value!r} は記録に書けない（整数・真偽・文字列・並び・対応・集合だけ。無いことは {{\"$tla\": \"<モデルの定数>\"}} で書く）")


def tla_string(text: str) -> str:
    """TLA+ の文字列。文字はそのまま書く（TLC が読めない文字は、読めなかったときに `spelled` が置き換える）。対のないサロゲートだけは、ファイルに書けないので先に綴りにする。"""
    if "\\u{" in text:
        raise Broken(f"文字列 {text!r} は、TLC が読めない文字の綴り（\\\\u{{16 進}}）と区別できないので書けない")
    return '"' + "".join(ESCAPES.get(c) or (spelling(c) if "\ud800" <= c <= "\udfff" else c) for c in text) + '"'


def spelling(c: str) -> str:
    return f"\\\\u{{{ord(c):x}}}"


def spelled(source: str) -> str:
    """TLC 2.19 の字句解析が読めない文字を、文字の並び `\\u{16 進}` に置き換える。読めるのは U+00FF までと、UTF-16 の単位の下の 8 ビットが 0x80 以上の文字（é・品は読め、在・絵文字は読めない）——BMP の読めるはずの全部の文字と、読めないはずの 53 文字で確かめた。"""
    return "".join(c if ord(c) <= 0xFF or all(byte >= 0x80 for byte in c.encode("utf-16-le")[::2]) else spelling(c) for c in source)


def tla(value, values: frozenset[str] = frozenset()) -> str:
    """記録の値を TLA+ の式にする。`values` の文字列はモデル値の名前として書く。"""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, int):
        return str(value) if value >= 0 else f"({value})"
    if isinstance(value, str):
        return value if value in values else tla_string(value)
    if isinstance(value, list):
        return "<<" + ", ".join(tla(v, values) for v in value) + ">>"
    if isinstance(value, dict):
        if len(value) == 1 and next(iter(value)) in SPECIAL:
            kind, body = next(iter(value.items()))
            if kind == "$tla" and isinstance(body, str):
                return f"({body})"
            if kind == "$set" and isinstance(body, list):
                return "{" + ", ".join(tla(v, values) for v in body) + "}"
            if kind == "$map" and isinstance(body, list) and all(isinstance(p, list) and len(p) == 2 for p in body):
                return pairs(body, values)
            raise Broken(f"記録の値の形が違う: {value!r}")
        if value and all(IDENT.fullmatch(k) and k not in values for k in value):
            return "[" + ", ".join(f"{k} |-> {tla(v, values)}" for k, v in value.items()) + "]"
        return pairs(list(value.items()), values)
    raise Broken(f"記録の値に書けない: {value!r}（整数・真偽・文字列・並び・対応・$set・$map・$tla だけ）")


def pairs(items, values: frozenset[str]) -> str:
    if not items:
        return "<<>>"  # 空の関数
    return "(" + " @@ ".join(f"({tla(k, values)} :> {tla(v, values)})" for k, v in items) + ")"


def damaged(value):
    """値を 1 か所だけ壊した写し（種類は変えない）。壊せる所が無ければ（`$tla` だけなら）None。"""
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + 1000003 if value < 2 ** 30 else value - 1000003  # TLC の整数は 32 bit
    if isinstance(value, str):
        return value + "#"
    if isinstance(value, list):
        for i, v in enumerate(value):
            if (new := damaged(v)) is not None:
                return value[:i] + [new] + value[i + 1:]
        return value[:-1] or [0]
    if isinstance(value, dict):
        if not value:
            return {"$map": [[0, 0]]}
        if "$tla" in value:
            return None
        if "$set" in value:
            return {"$set": [v for v in value["$set"] if v != value["$set"][0]] if value["$set"] else [0]}
        if "$map" in value:
            if not value["$map"]:
                return {"$map": [[0, 0]]}
            for i, (k, v) in enumerate(value["$map"]):
                if (new := damaged(v)) is not None:
                    return {"$map": value["$map"][:i] + [[k, new]] + value["$map"][i + 1:]}
            return None
        for k, v in value.items():
            if (new := damaged(v)) is not None:
                return {**value, k: new}
    return None


# ---- record --------------------------------------------------------------------------------------------------------------------

def load_adapter(path: Path):
    spec = importlib.util.spec_from_file_location("dev_loop_trace_adapter", path)
    if spec is None or not path.is_file():
        raise Broken(f"{path}: アダプタ（.py）が無い")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def adapter_problems(adapter) -> list[str]:
    problems = []
    callers, entries, cases = (getattr(adapter, name, None) for name in ("CALLERS", "ENTRIES", "CASES"))
    if not isinstance(callers, (list, tuple)) or not callers or not all(isinstance(c, str) and c for c in callers) or len(set(callers)) != len(callers):
        problems.append("CALLERS が、重ならない名前の並び（1 つ以上）でない")
    if not isinstance(entries, dict) or not entries:
        return problems + ["ENTRIES が、入口の名前 → 定義の対応（1 つ以上）でない"]
    for name, entry in entries.items():
        if not isinstance(name, str) or not name or "." in name:
            problems.append(f"入口の名前 {name!r} が空か、点を含む")
        if not isinstance(entry, dict) or not callable(entry.get("run")) or set(entry) - {"run", "steps", "args", "times"}:
            problems.append(f"入口 {name}: {{\"run\": 関数, \"steps\": [...], \"args\": [...], \"times\": 回数}} の形でない")
            continue
        if type(entry.get("times", 1)) is not int or entry.get("times", 1) < 1:
            problems.append(f"入口 {name}: times が 1 以上の整数でない")
        steps = entry.get("steps")
        if steps is not None and (not isinstance(steps, (list, tuple)) or not steps or not all(isinstance(s, str) and s for s in steps)):
            problems.append(f"入口 {name}: steps が段の名前の並び（1 つ以上）でない——口の無い入口なら steps を書かない")
        args = entry.get("args", [{}])
        if not isinstance(args, (list, tuple)) or not args or not all(isinstance(a, dict) for a in args):
            problems.append(f"入口 {name}: args が引数（対応）の並び（1 つ以上）でない")
    if not isinstance(cases, dict):
        return problems + ["CASES が、ケースの id → 定義の対応でない（トレースのケースが無ければ、この段は要らない）"]
    for cid, case in cases.items():
        try:
            calls, steps = case["calls"], case["steps"]
            ok = (calls and steps and all(len(c) == 3 and c[1] in entries and isinstance(c[2], dict) for c in calls.values())
                  and all(len(s) == 2 and s[0] in calls for s in steps) and callable(case.get("setup", len)))
        except (TypeError, KeyError, AttributeError):
            ok = False
        if not ok:
            problems.append(f"ケース {cid}: {{\"calls\": {{呼び出し: [呼び出し手, 入口, 引数]}}, \"steps\": [[呼び出し, 段], …]}} の形でないか、無い入口・呼び出しを指す")
    for name in ("reset", "observe"):
        if not callable(getattr(adapter, name, None)):
            problems.append(f"関数 {name}() が無い")
    return problems


class Call:
    """1 つの呼び出し。`advance` が 1 段だけ進める。"""

    def __init__(self, name: str, who: str, entry_name: str, entry: dict, args: dict, timeout: float):
        self.name, self.who, self.entry_name, self.entry, self.args, self.timeout = name, who, entry_name, entry, args, timeout
        self.events: queue.Queue = queue.Queue()
        self.go = threading.Semaphore(0)
        self.waiting: str | None = None  # 止まっている段の口
        self.started = self.done = False
        self.raised: str | None = None

    def label(self) -> str:
        return f"呼び出し {self.name}（{self.who} の {self.entry_name}）"

    def checkpoint(self, step: str) -> None:
        self.events.put(("at", step))
        self.go.acquire()

    def body(self) -> None:
        raised = None
        try:
            self.entry["run"](self.who, dict(self.args), self.checkpoint)
        except Exception as e:  # noqa: BLE001 — 業務の断り（在庫が無い、など）も例外で返る。後の状態で照らす
            raised = f"{type(e).__name__}: {e}"
        self.events.put(("end", raised))

    def wait(self) -> None:
        """次の口か終わりまで待つ。"""
        try:
            kind, value = self.events.get(timeout=self.timeout)
        except queue.Empty:
            raise Unforced(f"{self.label()}が {self.timeout:g} 秒のうちに次の段にも終わりにも来ない（ほかの呼び出しの排他を待っているか、遅い）") from None
        if kind == "end":
            self.done, self.raised, self.waiting = True, value, None
            return
        steps = self.entry.get("steps")
        if not steps:
            raise Unforced(f"{self.label()}が段の口 {value!r} を呼んだのに、入口に steps が無い")
        if value not in steps:
            raise Unforced(f"{self.label()}が steps に無い段 {value!r} の口を呼んだ")
        self.waiting = value

    def advance(self, expected: str | None = None) -> str:
        """1 段進めて、段の名前を返す。`expected` と違う段なら Unforced。"""
        if self.done:
            raise Unforced(f"{self.label()}は、段 {expected!r} に来る前に終わった")
        if not self.started:
            self.started = True
            threading.Thread(target=self.body, daemon=True).start()
            self.wait()
            if not self.entry.get("steps"):
                return self.entry_name
            if self.done:
                raise Unforced(f"{self.label()}が段の口を 1 回も呼ばずに終わった（{self.raised or '例外なし'}）")
        step = self.waiting
        if expected is not None and step != expected:
            raise Unforced(f"{self.label()}は段 {expected!r} でなく {step!r} に来た")
        self.go.release()
        self.wait()
        return f"{self.entry_name}.{step}"


def play(adapter, job: dict) -> dict:
    """1 つの実行を最初から最後まで動かした記録。順を強制できなければ Unforced。"""
    adapter.reset()
    entries, timeout = adapter.ENTRIES, job["timeout"]

    def call(name, who, entry, args) -> Call:
        return Call(name, who, entry, entries[entry], args, timeout)

    if job["case"] is not None:
        case = adapter.CASES[job["case"]]
        case.get("setup", lambda: None)()
        chains = {name: [call(name, *spec)] for name, spec in case["calls"].items()}
        order = [tuple(step) for step in case["steps"]]
    else:
        rng = random.Random(f"{job['seed']}-{job['index']}")
        names = list(entries)
        chains, order = {}, None
        for c, who in enumerate(adapter.CALLERS):
            picked = [rng.choice(names) for _ in range(rng.randint(1, MAX_CALLS))]
            if c == 0:
                picked[0] = names[job["index"] % len(names)]
            picked = [e for n, e in enumerate(picked) if picked[:n].count(e) < entries[e].get("times", MAX_CALLS)]
            chains[who] = [call(f"{who}-{n}", who, e, rng.choice(list(entries[e].get("args", [{}])))) for n, e in enumerate(picked, 1)]
    initial = encode(adapter.observe(), "observe() の値")
    if not isinstance(initial, dict) or not initial:
        raise Broken("observe() が、名前 → 値の対応（1 つ以上）を返さない")
    steps = []

    def take(current: Call, expected: str | None = None) -> None:
        step = current.advance(expected)
        try:
            after = adapter.observe()
        except Exception as e:  # noqa: BLE001 — 初めの状態は読めたので、読めないのは止まっている実装のせい（排他を持ったまま口で止まった、など）
            raise Unforced(f"{current.label()}の段 {step} の後に observe() が失敗した（{type(e).__name__}: {e}）") from None
        row = {"call": current.name, "who": current.who, "step": step, "args": encode(current.args, "引数"), "after": encode(after, "observe() の値")}
        if current.done and current.raised:
            row["raised"] = current.raised
        steps.append(row)

    for name, expected in order or []:
        take(chains[name][0], expected)
    if order is not None:  # ケースの段の後に残った段（ケースの calls はどれも段が 1 回以上ある）
        for chain in chains.values():
            while not chain[0].done:
                take(chain[0])
    else:
        while alive := [chain for chain in chains.values() if not chain[-1].done]:
            chain = rng.choice(alive)
            take(next(c for c in chain if not c.done))
    return {"run": job["run"], "case": job["case"], "initial": initial, "steps": steps}


def loaded_files(root: Path) -> dict[str, str]:
    """読み込んだモジュールのうち、リポジトリの中のファイルの指紋。"""
    found = {}
    for module in list(sys.modules.values()):
        name = getattr(module, "__file__", None)
        if not isinstance(name, str):
            continue
        path = Path(name).resolve()
        if path.is_file() and path.is_relative_to(root):
            found[path.relative_to(root).as_posix()] = digest(path)
    return found


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def child(adapter_path: str, job_path: str, out_path: str) -> int:
    """1 つの実行を動かす子のプロセス（`record` が起こす）。"""
    sys.dont_write_bytecode = True
    sys.path[0] = os.getcwd()  # このスクリプトの隣のファイルで、実装のモジュールを隠さない
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    try:
        adapter = load_adapter(Path(adapter_path))
        problems = adapter_problems(adapter)
        if problems:
            result = {"broken": "／".join(problems)}
        elif job.get("list"):
            result = {"cases": list(adapter.CASES), "entries": list(adapter.ENTRIES)}
        else:
            result = {"log": play(adapter, job), "files": loaded_files(Path(job["root"]))}
    except Unforced as e:
        result = {"blocked": str(e)}
    except Broken as e:
        result = {"broken": str(e)}
    except Exception as e:  # noqa: BLE001 — アダプタ・実装の読み込みと reset・observe の失敗
        result = {"broken": f"アダプタが動かない（{type(e).__name__}: {e}）"}
    Path(out_path).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    sys.stdout.flush()
    os._exit(0)  # 排他を待ったままのスレッドを残して終わる


def in_work_tree(path: Path) -> bool:
    where = path.resolve().parent
    if not where.is_dir():
        raise Broken(f"{where}: ディレクトリが無い")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    proc = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=where, capture_output=True, text=True, env=env)
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def run_child(adapter: Path, job: dict, tmp: Path, limit: float) -> dict:
    job_path, out = tmp / "job.json", tmp / "out.json"
    job_path.write_text(json.dumps(job), encoding="utf-8")
    out.unlink(missing_ok=True)
    proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "_play", str(adapter), str(job_path), str(out)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try:
        said, _ = proc.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return {"blocked": f"{limit:g} 秒のうちに終わらない"}
    except BaseException:
        os.killpg(proc.pid, signal.SIGKILL)
        raise
    if not out.is_file():
        raise Broken(f"動かす子のプロセスが結果を書かずに終わった（終了コード {proc.returncode}）: {' / '.join(said.strip().splitlines()[-3:])}")
    return json.loads(out.read_text(encoding="utf-8"))


def raised_counts(logs: list[dict]) -> list[str]:
    counts: dict[str, int] = {}
    for log in logs:
        for s in log["steps"]:
            if s.get("raised"):
                key = f"{s['step']} の {str(s['raised']).split(':', 1)[0]}"
                counts[key] = counts.get(key, 0) + 1
    return [f"実装の例外: {'、'.join(f'{key} {n} 回' for key, n in sorted(counts.items()))}（業務の断りでなければ、アダプタの呼び方を見る）"] if counts else []


def record(adapter: Path, out: Path, runs: int, seed: int, step_timeout: float, root: Path) -> tuple[int, list[str]]:
    if in_work_tree(out):
        raise Broken(f"{out}: git の作業ツリーの中——記録はコードのモデルと同じくリポジトリの外に書く")
    adapter = adapter.resolve()
    logs, blocked, files = [], [], {}
    with tempfile.TemporaryDirectory(prefix="dev-loop-trace-") as tmp:
        # 1 回目は一覧を聞くだけ。上限は、口の待ちより長い実装の読み込みに合わせて余らせる
        listed = run_child(adapter, {"list": True}, Path(tmp), 120)
        if "cases" not in listed:
            raise Broken(f"{adapter}: {listed.get('broken') or listed.get('blocked')}")
        jobs = [{"run": f"ケース {cid}", "case": cid} for cid in listed["cases"]]
        jobs += [{"run": f"乱数の順 {i + 1}", "case": None, "index": i} for i in range(runs)]
        for job in jobs:
            result = run_child(adapter, {**job, "seed": seed, "timeout": step_timeout, "root": str(root.resolve())}, Path(tmp), 120 + step_timeout * 60)
            if "broken" in result:
                raise Broken(f"{adapter}: {job['run']}: {result['broken']}")
            if "blocked" in result:
                blocked.append({"run": job["run"], "why": result["blocked"]})
                continue
            logs.append(result["log"])
            files.update(result["files"])
    data = {"format": FORMAT, "language": "Python", "seed": seed, "files": dict(sorted(files.items())), "blocked": blocked, "logs": logs}
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = [f"記録: {out}（{len(logs)} 件・段 {sum(len(log['steps']) for log in logs)}・seed {seed}）", f"動かした実装のファイル: {', '.join(sorted(files)) or '（リポジトリの中のファイルを読み込んでいない）'}"]
    lines += raised_counts(logs)
    lines += [f"捨てた実行: {b['run']}——{b['why']}" for b in blocked]
    return 0, lines


# ---- match ---------------------------------------------------------------------------------------------------------------------

def load_sync():
    path = Path(__file__).resolve().parent / "formal-sync.py"
    spec = importlib.util.spec_from_file_location("formal_sync", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_json(path: Path, what: str) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Broken(f"{path}: {what}が読めない（{e}）") from None
    if not isinstance(data, dict):
        raise Broken(f"{path}: {what}が JSON のオブジェクトでない")
    return data


def read_map(path: Path) -> dict:
    data = read_json(path, "対応表")
    unknown = set(data) - {"observe", "steps", "model_values", "not_recorded", "body"}
    if unknown:
        raise Broken(f"{path}: 対応表に知らない鍵がある: {', '.join(sorted(unknown))}")
    for key in ("observe", "steps"):
        table = data.get(key)
        listed = isinstance(table, dict) and {k: v if key == "steps" and isinstance(v, list) else [v] for k, v in table.items()}
        if not listed or not all(v and all(isinstance(e, str) and e.strip() for e in v) for v in listed.values()):
            raise Broken(f"{path}: 対応表の {key} が、名前 → 式の対応（1 つ以上。steps の値は式の並びでもよい）でない")
        for name, expressions in listed.items():
            for expression in expressions:
                if "'" in expression or "\n" in expression or re.search(r"\br\s*\.\s*after\b|\bDLT_", expression):
                    raise Broken(f"{path}: {key} の {name}: 式にプライム・改行・r.after・DLT_ で始まる名前を書けない（モデルを通さずに記録と合わせられる）: {expression!r}")
        if key == "steps":
            data[key] = listed
    for name in data["observe"]:
        if not IDENT.fullmatch(name):
            raise Broken(f"{path}: observe の名前 {name!r} が英字で始まる英数字と _ でない")
    values, skipped = data.get("model_values", []), data.get("not_recorded", {})
    if not isinstance(values, list) or not all(isinstance(v, str) and IDENT.fullmatch(v) for v in values):
        raise Broken(f"{path}: model_values が名前の並びでない")
    if not isinstance(skipped, dict) or not all(isinstance(v, str) and v.strip() for v in skipped.values()):
        raise Broken(f"{path}: not_recorded が、入口 → 理由（空でない）の対応でない")
    return data


def read_record(path: Path, observed: set[str]) -> dict:
    data = read_json(path, "記録")
    if type(data.get("format")) is not int or data["format"] != FORMAT:
        raise Broken(f"{path}: 記録の format が {FORMAT} でない")
    logs, blocked, files = data.get("logs"), data.setdefault("blocked", []), data.setdefault("files", {})
    if not isinstance(logs, list) or not isinstance(blocked, list) or not isinstance(files, dict):
        raise Broken(f"{path}: 記録の logs・blocked が並びでないか、files が対応でない")
    if not all(isinstance(b, dict) and "run" in b and "why" in b for b in blocked):
        raise Broken(f"{path}: 記録の blocked の要素に run・why が無い")
    for n, log in enumerate(logs, 1):
        try:
            states = [log["initial"], *(s["after"] for s in log["steps"])]
            ok = bool(log["steps"]) and all(isinstance(s["who"], str) and isinstance(s["step"], str) and isinstance(s["args"], dict) for s in log["steps"])
            missing = {name for state in states for name in observed - set(state)}
        except (TypeError, KeyError):
            ok, missing = False, set()
        if not ok:
            raise Broken(f"{path}: 記録 {n} 件目が {{\"run\", \"case\", \"initial\", \"steps\": [{{\"who\", \"step\", \"args\", \"after\"}}, …]}} の形でない（段は 1 つ以上）")
        if missing:
            raise Broken(f"{path}: 記録 {n} 件目の状態に、対応表の observe の {', '.join(sorted(missing))} が無い")
    return data


def model_variables(module, sync, texts: dict[str, str], body: str) -> list[str]:
    """本体と、本体が EXTENDS で引く一覧のモジュールの変数。"""
    names: list[str] = []
    todo, seen = [body], set()
    while todo:
        current = todo.pop()
        if current in seen or current not in texts:
            continue
        seen.add(current)
        text = sync.module_end(module.baseline.strip_comments(texts[current]))[0]
        for m in VARIABLES.finditer(text):
            names += [v for v in IDENT.findall(m.group(1)) if v not in names]
        for m in EXTENDS.finditer(text):
            todo += IDENT.findall(m.group(1))
    return names


def constants(module, cfg: str, keywords: set[str]) -> str:
    """`.cfg` の CONSTANT の部分だけ。"""
    parts = re.split(r"\b(" + "|".join(sorted(keywords - {"TRUE", "FALSE"}, key=len, reverse=True)) + r")\b", module.baseline.strip_comments(cfg))
    return "".join(f"{word}{body.rstrip()}\n" for word, body in zip(parts[1::2], parts[2::2]) if word in ("CONSTANT", "CONSTANTS"))


def renamed(expression: str) -> str:
    """対応表の式の `r`・`NoChange` を、モデルの名前とぶつからない名前にする（文字列と、欄の名前 `.r`・`r |->` は変えない）。"""
    parts = QUOTED.split(expression)
    return "".join(part if n % 2 else re.sub(r"(?<![\w.])(r|NoChange)\b(?!\s*\|->)", r"DLT_\1", part) for n, part in enumerate(parts))


def trace_module(body: str, variables: list[str], table: dict, declared: list[str], logs: list[dict]) -> str:
    values = frozenset(table.get("model_values", []))
    observed = table["observe"]

    def state(s: dict) -> str:
        return "[" + ", ".join(f"{name} |-> {tla(s[name], values)}" for name in observed) + "]"

    def step(s: dict) -> str:
        return f"[who |-> {tla(s['who'], values)}, step |-> {tla_string(s['step'])}, args |-> {tla(s['args'], values)}]"

    rows = ",\n".join(f"[size |-> {len(log['steps'])}, steps |-> <<\n  " + ",\n  ".join(step(s) for s in log["steps"]) + ">>,\n states |-> <<\n  "
                      + ",\n  ".join(state(s) for s in [log["initial"], *(s["after"] for s in log["steps"])]) + ">>]" for log in logs)
    choices = "\n    [] ".join(f"DLT_r.step = {tla_string(name)} /\\ DLT_j = {j} -> ({renamed(expression)})" for name, expressions in table["steps"].items() for j, expression in enumerate(expressions, 1))
    counts = "\n    [] ".join(f"DLT_r.step = {tla_string(name)} -> {len(expressions)}" for name, expressions in table["steps"].items())
    return "\n".join([
        f"---- MODULE {MODULE} ----",
        f"EXTENDS {body}, Integers, TLC",
        *([f"CONSTANTS {', '.join(declared)}"] if declared else []),
        "VARIABLES DLT_k, DLT_i, DLT_j",  # 記録の番号・段の番号（着いた段の数 + 1）・段の中の歩の番号
        f"DLT_NoChange == UNCHANGED <<{', '.join(variables)}>>",
        f"DLT_Logs == <<\n{rows}>>",
        "DLT_Same(DLT_s) ==",
        *(f"  /\\ ({expression}) = DLT_s.{name}" for name, expression in observed.items()),
        # 着いた状態を、記録の状態と照らす（段の中の歩の間は照らさない）。一歩（DLT_Next）の中で次の値と照らすと、決めていない変数に記録の値が入る
        "DLT_Here == DLT_j > 1 \\/ DLT_Same(DLT_Logs[DLT_k].states[DLT_i])",
        # 0 件目は記録でない印——Init が満たせることだけを見る
        f"DLT_Init == Init_DLT /\\ DLT_k \\in 0..{len(logs)} /\\ DLT_i = 1 /\\ DLT_j = 1",
        f"DLT_Step(DLT_r) == CASE {choices}\n    [] OTHER -> FALSE",
        f"DLT_Count(DLT_r) == CASE {counts}\n    [] OTHER -> 1",
        "DLT_Next ==",
        "  /\\ DLT_k > 0",
        "  /\\ DLT_i <= DLT_Logs[DLT_k].size",
        "  /\\ DLT_Here",
        "  /\\ DLT_k' = DLT_k",
        "  /\\ IF DLT_j < DLT_Count(DLT_Logs[DLT_k].steps[DLT_i]) THEN DLT_i' = DLT_i /\\ DLT_j' = DLT_j + 1 ELSE DLT_i' = DLT_i + 1 /\\ DLT_j' = 1",
        "  /\\ DLT_Step(DLT_Logs[DLT_k].steps[DLT_i])",
        'DLT_Mark == PrintT(<<"DLTS", DLT_k, DLT_i, DLT_j>>) /\\ (DLT_k > 0 /\\ DLT_j = 1 => (DLT_Here => PrintT(<<"DLT", DLT_k, DLT_i>>)))',
        "====", ""])


def read_checks(tla: bool, cfg: bool) -> list[str]:
    """TLC が、`.tla`（`cfg` なら `.cfg` も）を UTF-8 で読んだかの確かめ。読んでいなければ `MISREAD` を出して止まる。モデルが `Len` という名前を持てるように、`Sequences` は名前つきで引く。"""
    failed = f"(PrintT({MISREAD}) /\\ FALSE)"
    return [*(["DLT_Seq == INSTANCE Sequences", f'ASSUME DLT_Seq!Len("{SAMPLE}") = 3 \\/ {failed}'] if tla or cfg else []),
            *(["CONSTANT DLT_Text", f'ASSUME DLT_Text = "{SAMPLE}" \\/ {failed}'] if cfg else [])]


def all_definitions(module, sync, code: Path, texts: dict[str, str]) -> dict[str, str]:
    """一覧の全部のモジュールの定義（本体が EXTENDS した先にあるものも）。"""
    definitions: dict[str, str] = {}
    for name in texts:
        definitions.update(sync.body_definitions(module, code, f"{name}.tla"))
    return definitions


def uncovered(module, sync, code: Path, saved_records: dict[str, str], texts: dict[str, str], table: dict) -> list[str]:
    """`実装の対応` の行為のうち、対応表の式が名指さないもの。段に分けた行為は、行為が使う内側の行為（次の状態を書く定義）を 1 つでも名指せば数える——ほかの対応の行為も使うものは、どちらを照らしたか決まらないので数えない。"""
    definitions = all_definitions(module, sync, code, texts)
    named = {w for expressions in table["steps"].values() for expression in expressions for w in IDENT.findall(expression)}
    moving = {name for name, body in definitions.items() if "'" in body or "UNCHANGED" in body}
    actions = list(dict.fromkeys(action for action, _, _ in sync.mapping(module, code, saved_records)))
    inner = {a: sync.closure(definitions, {a}) & moving for a in actions}
    return [a for a in actions if not named & ({a} | (inner[a] - {w for b in actions if b != a for w in {b} | inner[b]}))]


def case_problem(cid: str, wanted: list[list[str]], logs: list[dict], blocked: list[dict]) -> str | None:
    """仕様のトレースのケース `cid` の記録が、ケースの段の順で始まっていなければその説明。"""
    found = [log for log in logs if log.get("case") == cid]
    if not found:
        why = "・捨てた実行" if any(b["run"] == f"ケース {cid}" for b in blocked) else ""
        return f"仕様のトレースのケース {cid} の記録が無い{why}"
    for log in found:
        steps = [[s.get("call"), s["step"].rsplit(".", 1)[-1]] for s in log["steps"]]
        if steps[:len(wanted)] != wanted:
            return f"仕様のトレースのケース {cid} の記録の段の順が、ケースの steps と違う"
    return None


def short(state: dict) -> str:
    text = json.dumps(state, ensure_ascii=False)
    return text if len(text) <= 300 else text[:300] + "…"


def match(target: Path, code: Path, map_path: Path, record_path: Path, spec_loop: Path | None, canon: Path | None, timeout: int, repo: Path) -> tuple[int, list[str]]:
    sync = load_sync()
    try:
        module = sync.load_spec_loop(spec_loop)
        root = canon or repo
        sync.checked_target(target, code, root)
        saved_records = sync.records(module, target)
        actions = sync.mapping(module, target, saved_records)
        if not actions:
            raise Broken(f"{target}: 実装の対応が無い（未実装・行が無い）")
        cases = sync.trace_cases(spec_loop, root, {target.name}).get(target.name, {})
        table = read_map(map_path)
        data = read_record(record_path, set(table["observe"]))
        weak = sync.weakened(module, target, code, saved_records)
        if weak:
            return finish(target.name, [], [f"弱めた違い: {p}" for p in weak], [])
        texts = sync.model_texts(module, code, saved_records)
        missed = uncovered(module, sync, code, saved_records, texts, table)
        controls = module.baseline.FILE.findall(saved_records.get("陽性対照のファイル", ""))
        bodies = [n for n in module.entries(module.baseline.FILE.findall(saved_records.get("モデルのファイル", ""))) if n not in module.entries(controls)]
    except sync.Unjudged as e:
        raise Broken(str(e)) from None
    body = table.get("body") or (bodies[0] if len(bodies) == 1 else None)
    if body not in bodies:
        raise Broken(f"{map_path}: 本体が決まらない（body {table.get('body')!r}・モデルの本体 {', '.join(bodies) or 'なし'}）——対応表の body に 1 つ書く")

    notes, reasons = [], []
    steps, skipped = table["steps"], table.get("not_recorded", {})
    both = sorted(set(skipped) & {name.split(".", 1)[0] for name in steps})
    if both:
        raise Broken(f"{map_path}: 入口 {', '.join(both)} が steps と not_recorded の両方にある")
    reasons += [f"記録していない入口 {name}: {why}" for name, why in skipped.items()]
    reasons += [f"順を強制できずに捨てた実行 {b['run']}: {b['why']}" for b in data["blocked"]]
    reasons += [f"実装の対応の行為「{a}」が、対応表の steps のどの式にも出ない（記録できない入口なら not_recorded に理由を書く）" for a in missed]
    reasons += [p for cid, wanted in cases.items() if (p := case_problem(cid, wanted, data["logs"], data["blocked"]))]
    changed = [name for name, value in sorted(data["files"].items()) if not (repo / name).is_file() or digest(repo / name) != value]
    if changed:
        reasons.append(f"記録を取った後に実装のファイルが変わった: {', '.join(changed)}——record からやり直す")
    idle = sorted({path for _, path, _ in actions} - set(data["files"]))
    unseen = [path for path in idle if path.endswith(".py")] if data.get("language", "Python") == "Python" else []
    if unseen:
        reasons.append(f"記録で読み込んでいない対応のファイル: {', '.join(unseen)}——アダプタが今の作業ツリーのコードを呼んでいない（別の場所の写しを読み込んだ・PYTHONPATH が違う）か、別のプロセスで動かしている")
    if data["files"]:
        if other := [path for path in idle if path not in unseen]:
            notes.append(f"動かしたことを確かめられない対応のファイル: {', '.join(other)}")
    elif not unseen:
        notes.append("記録に実装のファイルの指紋が無い——今のコードで取った記録かは確かめていない")

    played = {s["step"] for log in data["logs"] for s in log["steps"]}
    reasons += [f"記録の段 {name} が対応表に無い" for name in sorted(played - set(steps))]
    reasons += [f"対応表の段 {name} が記録に 1 度も出ない" for name in steps if name not in played]
    logs = [log for log in data["logs"] if all(s["step"] in steps for s in log["steps"])]
    moved = set()
    for log in logs:
        for before, s in zip([log["initial"], *(x["after"] for x in log["steps"])], log["steps"]):
            if any(before[name] != s["after"][name] for name in table["observe"]):
                moved.add(s["step"])
    still = [name for name in steps if name in played and name not in moved]
    if still:
        notes.append(f"記録のどこでも状態を変えなかった段: {', '.join(still)}（書く段なら、書く値を照らせていない）")
    notes += raised_counts(logs)
    if not logs:
        return finish(target.name, [], reasons + ["照らせる記録が 1 件も無い"], notes)

    variables = model_variables(module, sync, texts, body)
    hidden = [v for v in variables if v not in {w for e in table["observe"].values() for w in IDENT.findall(e)}]
    if hidden:
        notes.append(f"照らしていないモデルの変数: {', '.join(hidden)}")
    controls_ = {name: made for name in steps if name in played and (made := control(logs, name, list(table["observe"])))}
    if bare := [name for name in steps if name in played and name not in controls_]:
        reasons.append(f"値を壊した写し（陽性対照）を作れない段: {', '.join(bare)}（照らす状態が $tla だけ）")
    try:
        call, _, note = module.tlc.read_declarations(root)
    except module.tlc.Unknown as e:
        call, note = None, str(e)
    if call is None:
        return finish(target.name, [], reasons + [f"TLC を走らせられない: {note}"], notes)
    reached, why, failure = replay(module, sync, call, code, saved_records, body, variables, table, logs + list(controls_.values()), timeout)
    if failure:
        return finish(target.name, [], reasons + [failure], notes)
    stuck = [n for n in range(1, len(logs) + 1) if n in why and n not in reached or why.get(n, ("",))[0] == "stopped"]
    reasons += [f"{logs[n - 1]['run']}: {why[n][1]}" for n in stuck[:SHOWN]]
    failures = []
    off = [log for n, log in enumerate(logs, 1) if n not in reached and n not in stuck]
    if off:
        reasons.append(f"初めの状態がモデルの Init と合わない記録が {len(off)} 件（{off[0]['run']}: {short(off[0]['initial'])}）——reset・CASES の setup か、モデルの初めの状態を見る")
    for n, log in enumerate(logs, 1):
        if n in reached and n not in stuck and (n in why or reached[n] <= len(log["steps"])):
            i = why[n][2] if n in why else reached[n]
            s = log["steps"][i - 1]
            before = log["steps"][i - 2]["after"] if i > 1 else log["initial"]
            raised = f"・実装の例外 {s['raised']}" if s.get("raised") else ""
            failures.append(f"{log['run']} の {i} 段目 {s['step']}（{s['who']}・{short(s['args'])}）: 前 {short(before)} → 後 {short(s['after'])} を、モデルの一歩「{' → '.join(steps[s['step']])}」が再現できない{raised}{'・' + why[n][1] if n in why else ''}")
    if halted := [name for n, name in enumerate(controls_, len(logs) + 1) if why.get(n, ("",))[0] == "stopped"]:
        reasons.append(f"値を 1 つ壊した記録の写し（陽性対照）で TLC が止まった段: {', '.join(halted)}——空振りでないことを確かめられていない: {why[len(logs) + 1 + list(controls_).index(halted[0])][1]}")
    if empty := [name for n, (name, made) in enumerate(controls_.items(), len(logs) + 1) if reached.get(n, 0) > len(made["steps"])]:
        reasons.append(f"値を 1 つ壊した記録の写し（陽性対照）まで再現できた段: {', '.join(empty)}——照らし方が空振りしている")
    notes.insert(0, f"照らした記録 {len(logs)} 件（{'・'.join(sorted({str(log.get('case')) for log in logs if log.get('case')})) or 'ケースなし'}・段 {sum(len(log['steps']) for log in logs)}）・再現できた {len(logs) - len(failures) - len(off) - len(stuck)} 件")
    return finish(target.name, failures, reasons, notes)


def control(logs: list[dict], step: str, names: list[str]) -> dict | None:
    """段 `step` で終わり、その後の状態の値を 1 つ壊した記録の写し（陽性対照）。作れなければ None。"""
    for log in logs:
        for i, s in enumerate(log["steps"]):
            if s["step"] == step:
                for name in names:
                    if (new := damaged(s["after"][name])) is not None:
                        return {**log, "steps": log["steps"][:i] + [{**s, "after": {**s["after"], name: new}}]}
    return None


def replay(module, sync, call: str, code: Path, records_: dict[str, str], body: str, variables: list[str], table: dict, logs: list[dict], timeout: int) -> tuple[dict[int, int], dict[int, tuple[str, str, int]], str | None]:
    """(記録の番号（1 から）→ 着いた段の番号（len + 1 で最後まで）, 記録の番号 → TLC が途中で止まった訳, 1 件も走らせられなかった説明)。

    初めの状態が合わない記録は 1 つ目に入らない。訳は `("differs", 説明, 段の番号)`（モデルと記録の食い違い）か `("stopped", 説明, 0)`（それと決められない）。"""
    names = [n for n in module.baseline.FILE.findall(records_.get("モデルのファイル", "")) if (code / n).is_file()]
    cfg = (code / f"{body}.cfg").read_text(encoding="utf-8")
    text = module.baseline.strip_comments(cfg)
    start = sync.cfg_names(module, code, [f"{body}.cfg"])
    inits = sorted(start[3]) or spec_order(module, sync, all_definitions(module, sync, code, sync.model_texts(module, code, records_)), start[2])
    if not inits:
        return {}, {}, f"{body}.cfg から初めの状態の定義（INIT・SPECIFICATION の Init）を引けない"
    kept = constants(module, cfg, sync.CFG_KEYWORDS)
    declared = [v for v in table.get("model_values", []) if not re.search(rf"\b{re.escape(v)}\s*(?:=|<-)", text)]
    config = kept + "".join(f"CONSTANT {v} = {v}\n" for v in declared) + "INIT DLT_Init\nNEXT DLT_Next\nINVARIANT DLT_Mark\nCHECK_DEADLOCK FALSE\n"
    # ASCII の外の文字があるか。注釈も数える——EUC-JP で読むと、日本語の直後の改行が消えて次の行まで注釈になることがある。文字列だけを拾わない——TLC が読まないモジュールの外の文章に、対のない引用符がありうる
    foreign = any(not t.isascii() for t in sync.model_texts(module, code, records_).values())
    foreign_cfg = not config.isascii()
    if foreign_cfg:
        config = f'CONSTANT DLT_Text = "{SAMPLE}"\n' + config
    with module.tlc.owned_dir(module.PREFIX) as tmp:
        group = module.tlc.record_group(tmp)

        def tlc(some: list[dict]) -> tuple[int | None, str]:
            source = trace_module(body, variables, table, declared, some).replace("Init_DLT", "(" + " /\\ ".join(inits) + ")")
            checks = read_checks(foreign or not source.isascii(), foreign_cfg)
            source = source.removesuffix("====\n") + "\n".join([*checks, "====", ""])
            for text in dict.fromkeys([source, spelled(source)]):
                where = Path(tempfile.mkdtemp(dir=tmp))  # 回ごとに分ける——TLC は同じ秒に同じ場所で 2 回走ると、作業ディレクトリの名前がぶつかって止まる
                for name in names:
                    (where / name).write_bytes((code / name).read_bytes())
                (where / f"{MODULE}.tla").write_text(text, encoding="utf-8")
                (where / f"{MODULE}.cfg").write_text(config, encoding="utf-8")
                rc, out = module.tlc.run_model(UTF8 + module.tlc.for_verdict(call), str(where), MODULE, timeout, started=group)
                if "Lexical error" not in (out or ""):
                    break
            return (rc if rc != 0 or module.tlc.GOOD_MARK in (out or "") else 1), out or ""

        rc, out = tlc(logs)
        if MISREAD in out:
            return {}, {}, "TLC の Java がファイルを UTF-8 で読んでいない——違う文字を同じ文字に読みうるので、照らした結果を当てにできない。CLAUDE.md の TLC の呼び方の java に -Dfile.encoding=UTF-8 を足す（コンテナの中で走らせるなら、その中の java に）"
        if rc == 0:
            return marks(out), {}, None
        if rc is None:
            return {}, {}, stopped(rc, out)
        rc, out = tlc([])  # 記録の無い回——式の書き方・モデルそのものの誤りは、1 件ずつ照らす前に言う
        if rc != 0:
            return {}, {}, stopped(rc, out)
        reached: dict[int, int] = {}
        why: dict[int, tuple[str, str, int]] = {}
        for n, log in enumerate(logs, 1):
            rc, out = tlc([log])
            at = marks(out).get(1)
            if at:
                reached[n] = at
            if rc != 0:
                why[n] = blame(rc, out, at, variables, len(log["steps"]))
    return reached, why, None


def spec_order(module, sync, definitions: dict[str, str], specs: set[str]) -> list[str]:
    """`SPECIFICATION` の初めの状態の定義を、Spec に書かれた順で（`Bounded` のように変数の値を決めない定義は、決める定義の後でしか評価できない）。"""
    inits, chain = sync.spec_inits(module, definitions, specs)
    found: list[str] = []

    def walk(name: str, above: frozenset[str]) -> None:
        for word in IDENT.findall(definitions[name].split("==", 1)[-1]):
            if word in inits and word not in found:
                found.append(word)
            elif word in chain and word not in above:
                walk(word, above | {word})

    for spec in sorted(specs & chain):
        walk(spec, frozenset({spec}))
    return found + sorted(inits - set(found))


def marks(out: str) -> dict[int, int]:
    """記録の番号 → 照らして合った段の番号の最大。"""
    reached: dict[int, int] = {}
    for m in MARK.finditer(out):
        k, i = int(m.group(1)), int(m.group(2))
        reached[k] = max(reached.get(k, 0), i)
    return reached


def stopped(rc: int | None, out: str) -> str:
    said = [line for line in out.splitlines() if line.strip() and not MARK.search(line) and not CAME.search(line)]
    first = next((i for i, line in enumerate(said) if re.search(r"error|Error|\*\*\*", line)), max(0, len(said) - 4))
    return f"記録を読むモデルを TLC が最後まで調べていない（終了コード {rc}。時間切れなら --timeout を上げる。対応表の式が合わないときもここに出る）: {' / '.join(said[first:first + 6])[:900]}"


def blame(rc: int | None, out: str, at: int | None, variables: list[str], size: int) -> tuple[str, str, int]:
    """1 件だけの回で TLC が止まった訳。初めの状態が合った後の、モデルと記録の食い違いと言えるものだけを `differs` にする。"""
    if at:
        if m := UNSPECIFIED.search(out):
            open_ = [v for v in IDENT.findall(m.group(1)) if v in variables]
            if open_:
                # TLC は止まると言った後も、ほかのスレッドで先の段へ進むことがある——段は、止まった所までの道筋の最後の状態から引く
                trail = dict(AFTER.findall(out))
                i = int(trail["i"]) - (trail["j"] == "1") if len(trail) == 2 else at
                return "differs", f"一歩がモデルの変数 {', '.join(open_)} の次の値を決めていない（行為の書き忘れか、対応表の枝の NoChange の書き忘れ）", min(max(i, 1), size)
        came = [(int(m.group(2)), int(m.group(3))) for m in CAME.finditer(out)]
        # 次の段の状態に着いた印の後、照らした印の前に止まった——止まったのは記録の値と比べた所
        if KINDS.search(out) and came and came[-1] == (at + 1, 1):
            return "differs", "モデルの値と記録の値の種類が違う", at
    return "stopped", stopped(rc, out), 0


def finish(name: str, failures: list[str], reasons: list[str], notes: list[str]) -> tuple[int, list[str]]:
    lines = [f"注記: {n}" for n in notes]
    lines += [f"{NOT_LIT}理由: {r}" for r in reasons]
    lines += [f"{NOT_REPRODUCED}: {f}" for f in failures[:SHOWN]]
    if len(failures) > SHOWN:
        lines.append(f"{NOT_REPRODUCED}: ほか {len(failures) - SHOWN} 件")
    result = NOT_REPRODUCED if failures else NOT_LIT if reasons else REPRODUCED
    lines.append(f"{TRACE_KEY} {name} {result}")
    return {REPRODUCED: 0, NOT_REPRODUCED: 1, NOT_LIT: 4}[result], lines


def positive(text: str, what: str, kind=int):
    try:
        value = kind(text)
    except ValueError:
        value = 0
    if not value > 0 or value == float("inf"):
        raise Broken(f"{what} は正の数: {text!r}")
    return value


def main(argv: list[str]) -> int:
    if argv[:1] == ["_play"] and len(argv) == 4:
        return child(*argv[1:])
    parser = argparse.ArgumentParser(description="コードのモデルを、実装を動かして取った記録と照らす（#2129）")
    sub = parser.add_subparsers(dest="command")
    r = sub.add_parser("record")
    r.add_argument("adapter", type=Path)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--runs", default=str(RUNS))
    r.add_argument("--seed", type=int, default=SEED)
    r.add_argument("--step-timeout", default=str(STEP_TIMEOUT))
    m = sub.add_parser("match")
    m.add_argument("target", type=Path)
    m.add_argument("--code-model", type=Path)
    m.add_argument("--map", type=Path)
    m.add_argument("--record", type=Path)
    m.add_argument("--not-recorded")
    m.add_argument("--spec-loop", type=Path)
    m.add_argument("--canon", type=Path)
    m.add_argument("--timeout", default=str(TIMEOUT))
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    try:
        if args.command == "record":
            code, lines = record(args.adapter, args.out, positive(args.runs, "--runs"), args.seed, positive(args.step_timeout, "--step-timeout", float), repo_root())
        elif args.command == "match" and args.not_recorded is not None:
            if args.code_model or args.map or args.record:
                raise Broken("--not-recorded は、--code-model・--map・--record と一緒に使えない")
            if not args.not_recorded.strip():
                raise Broken("--not-recorded に理由を書く")
            if not (args.target / "README.md").is_file():
                raise Broken(f"{args.target}: 保存したモデルの記録（README.md）が無い")
            code, lines = finish(args.target.resolve().name, [], [" ".join(args.not_recorded.split())], [])
        elif args.command == "match":
            if not (args.code_model and args.map and args.record):
                raise Broken("match には --code-model・--map・--record（か --not-recorded <理由>）が要る")
            code, lines = match(args.target, args.code_model, args.map, args.record, args.spec_loop, args.canon, positive(args.timeout, "--timeout"), repo_root())
        else:
            parser.print_usage(sys.stderr)
            return 2
    except Broken as e:
        print(f"判定できない: {e}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return code


def repo_root() -> Path:
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if proc.returncode != 0:
        raise Broken(f"cwd が git の作業ツリーでない: {proc.stderr.strip()}")
    return Path(proc.stdout.strip())


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も 2（判定できない）。トレースバックの 1 に化けさせない
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定できない", file=sys.stderr)
        sys.exit(2)
