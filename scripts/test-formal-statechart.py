#!/usr/bin/env python3
"""`formal-statechart.py`（保存した TLC のモデルを利用者の言葉の状態遷移図にする。#1177）の回帰テスト。

    python3 scripts/test-formal-statechart.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-formal-rerun.py` と同じく、**本物の TLC は走らせない**（CI に無い）——
**偽の TLC** を呼び方の行に絶対パスで書く。偽の TLC はモデルの `MODULE <名前>` で下の `FIXTURES` を引き、**本物の TLC 2.19（tla2tools v1.7.4）に
`-continue -dump dot,actionlabels <ファイル>` を渡して手元で取った出力と状態グラフをそのまま返す**（出力の `Parsing file …` などの絶対パスの行と時刻の行だけ落とした）。
`-continue` を渡されなければ、本物に渡さずに取った出力（`Two:nocontinue`）を返す。走った場所に `states/` を作る——正本に残さないことを見るため。
**`PATH` には同じ偽の TLC を `tlc` の名前で置く**——呼び方の行が無いときに `PATH` で探さないことを見るため。

見るもの:

1. **図と TLC の状態グラフが食い違わない**（Issue の受入基準 3）——試料ごとに、**状態グラフ（`FIXTURES` の dot）と反例（出力）を本体と別に読み**、
   対応（ビュー）で言葉に替えた状態・遷移・初めの状態・規則を破る状態（印）・最初の反例の経路（番号つきの遷移）を、出した Mermaid と突き合わせる。
2. **ラベルは対応の言葉だけ**（受入基準 1）——変数名・行為の名前・TLA+ の値が図に出ない。対応に無い状態・行為は 1。
3. **不変条件を破るモデルで印と経路**（受入基準 2）——本体の反例・陽性対照（`--controls`）の両方。陽性対照で違反が出なければ 4。
4. 対応の誤り（使えない文字・破る状態と破らない状態のまとめ・`skip` の誤用）は 1、時相の性質の反例は 1、記録・呼び方・TLC の欠けは 4、引数の誤りは 2。
5. **正本に `--out` のほかを書かない**（`states/`・状態グラフ）・**描けなかったら `--out` に触らない**。
6. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。
7. **状態グラフを使い終わったら消す**（#1594）——どの試料の後も `TMPDIR`（試料ごとの空のディレクトリ）に `spec-loop-statechart-*` も `.dot` も残らない。
   偽の TLC が起動したときの cwd の `.dot` を記録し、前のモデルの状態グラフ・`_liveness.dot` が残ったまま次のモデルを走らせていないことを見る。
   眠る偽の TLC の間に SIGTERM・SIGINT・SIGHUP を送り、128+信号で終わり、偽の TLC のプロセスも一時ディレクトリも残らず、`--out` に触らないことを見る。
   **本体は信号の扱いを既定に戻した子で起こす**（`default_signals`。#1805）——テストを `cmd &`（SIGINT を無視にする）や `nohup` の下で走らせても、
   本体が「親が無視にした信号は無視のまま」に従って止まらない形にならない（片付けの途中に自分へ SIGTERM を送る試料も同じ）。
   テスト自身が 3 つを無視にした下・ブロックした下でも同じ試料が通ることと、戻さない子が SIGINT の無視・ブロックを継ぐ陽性対照も見る。
   持ち主の居ない pid つきの一時ディレクトリを起動時に消し、持ち主の居るもの・pid の無い古い名前を消さないことを見る。

8. **呼び方に `-workers auto` があっても最初の反例の経路が揺れない**（#1602）——偽の TLC は、最後の `-workers` が 1・最後の `-fp` が 0 でなければ反例の並びを走らせるたびにずらす。
   同じモデルを 2 回描いて同じ図になり、偽の TLC が受けた最後の値が `1`・`0` であることを見る。
9. **Formal Checker の図の対応の書き方が本体の検査と食い違わない**（#1740）——`references/formal-tlc.md` の「図の対応」が `actions` に `skip` の行為を除くと言い、
   `skip` に `actions` と重ねないと言い、手元の確かめに重なりを入れていること、定義のどの文も（`references/formal-tlc.md` と `agents/formal-checker.md` の両方で、節を限らず、文ごとに）`skip` の行為を除かずに「（全部・すべて・全て）の…行為」の語順で全部の行為を求めないこと
   （#1740 の前の書き方・`actions` の項を書き換えた書き方・別の節に足した書き方・除外の語句のある行の別の文に足した書き方で食い違うと言う陽性対照つき）。
   見るのは決めた語句とその語順だけで、「行為の全部に」「どの行為にも」のような語順・意味を逆にした括弧は見ない。判定役がそのとおりに書くかも見ない。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなることを確かめる（壊す箇所が本体にちょうど 1 回現れることも先に見る）。
変異の数は本体の docstring の「守ること」の行の数以上。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
TARGET = "formal-statechart.py"

# 本物の TLC 2.19（tla2tools v1.7.4）で手元で取った出力（2026-11-18）。鍵はモジュールの名前（`:nocontinue` は -continue なし）。
# `ActProp`（行為の性質の違反）・`Ends`（行き止まりで止まり、同じ言葉の終わりの状態が報告されない）は 2 パス目の関門の指摘を、`Mid`（行き止まりと先へ進める状態）は狭いパスの指摘を受けて足した。
# `InitBad`（初めの状態が破る）・`CrashAfter`（反例の後に評価の誤り）・`Dup`（同じ辺を重ねて書く）は 1 パス目の関門の指摘を受けて同じ日に足した。
# `Skew` は本物の `OrderBroken` を書き換えて作った（反例の 2 段目の行為を `Ship` から `Pay` に替え、状態グラフの辺と食い違わせた）。
FIXTURES: dict[str, dict] = {'Order': {'rc': 0,
           'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                     'Semantic processing of module Naturals\n'
                     'Semantic processing of module Order\n'
                     'Computing initial states...\n'
                     'Model checking completed. No error has been found.\n'
                     '  Estimates of the probability that TLC did not check all reachable states\n'
                     '  because two distinct states had the same fingerprint:\n'
                     '  calculated (optimistic):  val = 2.7E-19\n'
                     '6 states generated, 5 distinct states found, 0 states left on queue.\n'
                     'The depth of the complete state graph search is 4.\n'
                     'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n',
           'dot': 'strict digraph DiskGraph {\n'
                  'nodesep=0.35;\n'
                  'subgraph cluster_graph {\n'
                  'color="white";\n'
                  '-3825569175176308035 [label="/\\\\ status = \\"draft\\"\\n/\\\\ paid = FALSE",style = filled]\n'
                  '-3825569175176308035 -> -4253732934433187626 [label="Submit",color="black",fontcolor="black"];\n'
                  '-4253732934433187626 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = FALSE"];\n'
                  '-3825569175176308035 -> 1865327454971209557 [label="Cancel",color="black",fontcolor="black"];\n'
                  '1865327454971209557 [label="/\\\\ status = \\"cancelled\\"\\n/\\\\ paid = FALSE"];\n'
                  '-4253732934433187626 -> -8823999408617791120 [label="Pay",color="black",fontcolor="black"];\n'
                  '-8823999408617791120 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = TRUE"];\n'
                  '-4253732934433187626 -> 1865327454971209557 [label="Cancel",color="black",fontcolor="black"];\n'
                  '-8823999408617791120 -> -2208559592176759684 [label="Ship",color="black",fontcolor="black"];\n'
                  '-2208559592176759684 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = TRUE"];\n'
                  '{rank = same; -3825569175176308035;}\n'
                  '{rank = same; -4253732934433187626;}\n'
                  '{rank = same; -8823999408617791120;}\n'
                  '}\n'
                  '}',
           'tla': '---- MODULE Order ----\n'
                  'EXTENDS Naturals\n'
                  'VARIABLES status, paid\n'
                  'vars == <<status, paid>>\n'
                  'Init == status = "draft" /\\ paid = FALSE\n'
                  'Submit == status = "draft" /\\ status\' = "submitted" /\\ UNCHANGED paid\n'
                  'Pay == status = "submitted" /\\ ~paid /\\ paid\' = TRUE /\\ UNCHANGED status\n'
                  'Ship == status = "submitted" /\\ paid /\\ status\' = "shipped" /\\ UNCHANGED paid\n'
                  'Cancel == status \\in {"draft", "submitted"} /\\ ~paid /\\ status\' = "cancelled" /\\ UNCHANGED paid\n'
                  'Next == Submit \\/ Pay \\/ Ship \\/ Cancel\n'
                  'Spec == Init /\\ [][Next]_vars\n'
                  'NoShipUnpaid == status = "shipped" => paid\n'
                  '====\n',
           'cfg': 'SPECIFICATION Spec\nINVARIANT NoShipUnpaid\nCHECK_DEADLOCK FALSE\n'},
 'OrderBroken': {'rc': 0,
                 'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                           'Semantic processing of module Naturals\n'
                           'Semantic processing of module OrderBroken\n'
                           'Computing initial states...\n'
                           'Error: Invariant NoShipUnpaid is violated.\n'
                           'Error: The behavior up to this point is:\n'
                           'State 1: <Initial predicate>\n'
                           '/\\ status = "draft"\n'
                           '/\\ paid = FALSE\n'
                           '\n'
                           'State 2: <Submit line 6, col 11 to line 6, col 69 of module OrderBroken>\n'
                           '/\\ status = "submitted"\n'
                           '/\\ paid = FALSE\n'
                           '\n'
                           'State 3: <Ship line 8, col 9 to line 8, col 69 of module OrderBroken>\n'
                           '/\\ status = "shipped"\n'
                           '/\\ paid = FALSE\n'
                           '\n'
                           'Model checking completed. No error has been found.\n'
                           '  Estimates of the probability that TLC did not check all reachable states\n'
                           '  because two distinct states had the same fingerprint:\n'
                           '  calculated (optimistic):  val = 3.3E-19\n'
                           '7 states generated, 6 distinct states found, 0 states left on queue.\n'
                           'The depth of the complete state graph search is 4.\n'
                           'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n',
                 'dot': 'strict digraph DiskGraph {\n'
                        'nodesep=0.35;\n'
                        'subgraph cluster_graph {\n'
                        'color="white";\n'
                        '8181626006461855957 [label="/\\\\ status = \\"draft\\"\\n/\\\\ paid = FALSE",style = filled]\n'
                        '8181626006461855957 -> 339239318837375949 [label="Submit",color="black",fontcolor="black"];\n'
                        '339239318837375949 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = FALSE"];\n'
                        '8181626006461855957 -> 1431808373273980104 [label="Cancel",color="black",fontcolor="black"];\n'
                        '1431808373273980104 [label="/\\\\ status = \\"cancelled\\"\\n/\\\\ paid = FALSE"];\n'
                        '339239318837375949 -> -3851923108473148600 [label="Pay",color="black",fontcolor="black"];\n'
                        '-3851923108473148600 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = TRUE"];\n'
                        '339239318837375949 -> 5915724344508359127 [label="Ship",color="black",fontcolor="black"];\n'
                        '5915724344508359127 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = FALSE"];\n'
                        '339239318837375949 -> 1431808373273980104 [label="Cancel",color="black",fontcolor="black"];\n'
                        '-3851923108473148600 -> -7194817092460316334 [label="Ship",color="black",fontcolor="black"];\n'
                        '-7194817092460316334 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = TRUE"];\n'
                        '{rank = same; 8181626006461855957;}\n'
                        '{rank = same; 339239318837375949;}\n'
                        '{rank = same; -3851923108473148600;}\n'
                        '}\n'
                        '}',
                 'tla': '---- MODULE OrderBroken ----\n'
                        'EXTENDS Naturals\n'
                        'VARIABLES status, paid\n'
                        'vars == <<status, paid>>\n'
                        'Init == status = "draft" /\\ paid = FALSE\n'
                        'Submit == status = "draft" /\\ status\' = "submitted" /\\ UNCHANGED paid\n'
                        'Pay == status = "submitted" /\\ ~paid /\\ paid\' = TRUE /\\ UNCHANGED status\n'
                        'Ship == status = "submitted" /\\ status\' = "shipped" /\\ UNCHANGED paid\n'
                        'Cancel == status \\in {"draft", "submitted"} /\\ ~paid /\\ status\' = "cancelled" /\\ UNCHANGED paid\n'
                        'Next == Submit \\/ Pay \\/ Ship \\/ Cancel\n'
                        'Spec == Init /\\ [][Next]_vars\n'
                        'NoShipUnpaid == status = "shipped" => paid\n'
                        '====\n',
                 'cfg': 'SPECIFICATION Spec\nINVARIANT NoShipUnpaid\nCHECK_DEADLOCK FALSE\n'},
 'Two': {'rc': 0,
         'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                   'Semantic processing of module Naturals\n'
                   'Semantic processing of module Two\n'
                   'Computing initial states...\n'
                   'Error: Invariant Small is violated.\n'
                   'Error: The behavior up to this point is:\n'
                   'State 1: <Initial predicate>\n'
                   'x = 0\n'
                   '\n'
                   'State 2: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 1\n'
                   '\n'
                   'State 3: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 2\n'
                   '\n'
                   'Error: Invariant Small is violated.\n'
                   'Error: The behavior up to this point is:\n'
                   'State 1: <Initial predicate>\n'
                   'x = 0\n'
                   '\n'
                   'State 2: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 1\n'
                   '\n'
                   'State 3: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 2\n'
                   '\n'
                   'State 4: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 3\n'
                   '\n'
                   'Error: Invariant Small is violated.\n'
                   'Error: The behavior up to this point is:\n'
                   'State 1: <Initial predicate>\n'
                   'x = 0\n'
                   '\n'
                   'State 2: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 1\n'
                   '\n'
                   'State 3: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 2\n'
                   '\n'
                   'State 4: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 3\n'
                   '\n'
                   'State 5: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                   'x = 4\n'
                   '\n'
                   'Model checking completed. No error has been found.\n'
                   '  Estimates of the probability that TLC did not check all reachable states\n'
                   '  because two distinct states had the same fingerprint:\n'
                   '  calculated (optimistic):  val = 2.7E-19\n'
                   '6 states generated, 5 distinct states found, 0 states left on queue.\n'
                   'The depth of the complete state graph search is 5.\n'
                   'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n',
         'dot': 'strict digraph DiskGraph {\n'
                'nodesep=0.35;\n'
                'subgraph cluster_graph {\n'
                'color="white";\n'
                '-1024003171824700855 [label="x = 0",style = filled]\n'
                '-1024003171824700855 -> -214127697328389584 [label="Inc",color="black",fontcolor="black"];\n'
                '-214127697328389584 [label="x = 1"];\n'
                '-214127697328389584 -> -1706723098300869957 [label="Inc",color="black",fontcolor="black"];\n'
                '-1706723098300869957 [label="x = 2"];\n'
                '-1706723098300869957 -> -1973208759514029374 [label="Inc",color="black",fontcolor="black"];\n'
                '-1973208759514029374 [label="x = 3"];\n'
                '-1973208759514029374 -> -4395786626616183891 [label="Inc",color="black",fontcolor="black"];\n'
                '-4395786626616183891 [label="x = 4"];\n'
                '-4395786626616183891 -> -1024003171824700855 [label="Reset",color="black",fontcolor="black"];\n'
                '{rank = same; -1024003171824700855;}\n'
                '{rank = same; -214127697328389584;}\n'
                '{rank = same; -1706723098300869957;}\n'
                '{rank = same; -1973208759514029374;}\n'
                '{rank = same; -4395786626616183891;}\n'
                '}\n'
                '}',
         'tla': '---- MODULE Two ----\n'
                'EXTENDS Naturals\n'
                'VARIABLES x\n'
                'Init == x = 0\n'
                "Inc == x < 4 /\\ x' = x + 1\n"
                "Reset == x = 4 /\\ x' = 0\n"
                'Next == Inc \\/ Reset\n'
                'Spec == Init /\\ [][Next]_x\n'
                'Small == x < 2\n'
                '====\n',
         'cfg': 'SPECIFICATION Spec\nINVARIANT Small\n'},
 'Par': {'rc': 11,
         'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                   'Semantic processing of module Naturals\n'
                   'Semantic processing of module Par\n'
                   'Computing initial states...\n'
                   'Error: Deadlock reached.\n'
                   'Error: The behavior up to this point is:\n'
                   'State 1: <Initial predicate>\n'
                   'done = {}\n'
                   '\n'
                   'State 2: <Write line 6, col 13 to line 6, col 50 of module Par>\n'
                   'done = {a}\n'
                   '\n'
                   'State 3: <Write line 6, col 13 to line 6, col 50 of module Par>\n'
                   'done = {a, b}\n'
                   '\n'
                   '5 states generated, 4 distinct states found, 0 states left on queue.\n'
                   'The depth of the complete state graph search is 3.\n'
                   'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n',
         'dot': 'strict digraph DiskGraph {\n'
                'nodesep=0.35;\n'
                'subgraph cluster_graph {\n'
                'color="white";\n'
                '-5707877284640651330 [label="done = {}",style = filled]\n'
                '-5707877284640651330 -> -4565032024616907137 [label="Write",color="black",fontcolor="black"];\n'
                '-4565032024616907137 [label="done = {a}"];\n'
                '-5707877284640651330 -> -7045116986138263292 [label="Write",color="black",fontcolor="black"];\n'
                '-7045116986138263292 [label="done = {b}"];\n'
                '-4565032024616907137 -> -7530439614608312686 [label="Write",color="black",fontcolor="black"];\n'
                '-7530439614608312686 [label="done = {a, b}"];\n'
                '-7045116986138263292 -> -7530439614608312686 [label="Write",color="black",fontcolor="black"];\n'
                '{rank = same; -5707877284640651330;}\n'
                '{rank = same; -4565032024616907137;-7045116986138263292;}\n'
                '}\n'
                '}',
         'tla': '---- MODULE Par ----\n'
                'EXTENDS Naturals\n'
                'CONSTANT W\n'
                'VARIABLES done\n'
                'Init == done = {}\n'
                "Write(w) == w \\notin done /\\ done' = done \\cup {w}\n"
                'Next == \\E w \\in W : Write(w)\n'
                'Spec == Init /\\ [][Next]_done\n'
                '====\n',
         'cfg': 'CONSTANT W = {a, b}\nSPECIFICATION Spec\n'},
 'Live': {'rc': 13,
          'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                    'Semantic processing of module Naturals\n'
                    'Semantic processing of module Live\n'
                    'Implied-temporal checking--satisfiability problem has 1 branches.\n'
                    'Computing initial states...\n'
                    'Checking temporal properties for the complete state space with 3 total distinct states at (2026-11-18 06:11:40)\n'
                    'Error: Temporal properties were violated.\n'
                    '\n'
                    'Error: The following behavior constitutes a counter-example:\n'
                    '\n'
                    'State 1: <Initial predicate>\n'
                    'x = 0\n'
                    '\n'
                    'State 2: <Inc line 5, col 8 to line 5, col 26 of module Live>\n'
                    'x = 1\n'
                    '\n'
                    'Back to state 1: <Loop line 6, col 9 to line 6, col 23 of module Live>\n'
                    '\n'
                    'Finished checking temporal properties in 00s at 2026-11-18 06:11:40\n'
                    '4 states generated, 3 distinct states found, 0 states left on queue.\n',
          'dot': 'strict digraph DiskGraph {\n'
                 'nodesep=0.35;\n'
                 'subgraph cluster_graph {\n'
                 'color="white";\n'
                 '5606216787188616689 [label="x = 0",style = filled]\n'
                 '5606216787188616689 -> -4251494465449466658 [label="Inc",color="black",fontcolor="black"];\n'
                 '-4251494465449466658 [label="x = 1"];\n'
                 '5606216787188616689 -> 5606216787188616689 [style="dashed"];\n'
                 '-4251494465449466658 -> 4815952587077643994 [label="Inc",color="black",fontcolor="black"];\n'
                 '4815952587077643994 [label="x = 2"];\n'
                 '-4251494465449466658 -> 5606216787188616689 [label="Loop",color="black",fontcolor="black"];\n'
                 '-4251494465449466658 -> -4251494465449466658 [style="dashed"];\n'
                 '4815952587077643994 -> 4815952587077643994 [style="dashed"];\n'
                 '{rank = same; 5606216787188616689;}\n'
                 '{rank = same; -4251494465449466658;}\n'
                 '{rank = same; 4815952587077643994;}\n'
                 '}\n'
                 '}',
          'tla': '---- MODULE Live ----\n'
                 'EXTENDS Naturals\n'
                 'VARIABLES x\n'
                 'Init == x = 0\n'
                 "Inc == x < 2 /\\ x' = x + 1\n"
                 "Loop == x = 1 /\\ x' = 0\n"
                 'Next == Inc \\/ Loop\n'
                 'Spec == Init /\\ [][Next]_x /\\ WF_x(Next)\n'
                 'Reach == <>(x = 2)\n'
                 '====\n',
          'cfg': 'SPECIFICATION Spec\nPROPERTY Reach\nCHECK_DEADLOCK FALSE\n'},
 'Dead': {'rc': 11,
          'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                    'Semantic processing of module Naturals\n'
                    'Semantic processing of module Dead\n'
                    'Computing initial states...\n'
                    'Error: Deadlock reached.\n'
                    'Error: The behavior up to this point is:\n'
                    'State 1: <Initial predicate>\n'
                    '/\\ r = [s |-> "a"]\n'
                    '/\\ x = 0\n'
                    '\n'
                    'State 2: <Stop line 5, col 9 to line 5, col 46 of module Dead>\n'
                    '/\\ r = [s |-> "stop"]\n'
                    '/\\ x = 1\n'
                    '\n'
                    '3 states generated, 3 distinct states found, 1 states left on queue.\n'
                    'The depth of the complete state graph search is 2.\n'
                    'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n',
          'dot': 'strict digraph DiskGraph {\n'
                 'nodesep=0.35;\n'
                 'subgraph cluster_graph {\n'
                 'color="white";\n'
                 '-450861040123297973 [label="/\\\\ r = [s |-> \\"a\\"]\\n/\\\\ x = 0",style = filled]\n'
                 '-450861040123297973 -> -6996382385565020697 [label="Stop",color="black",fontcolor="black"];\n'
                 '-6996382385565020697 [label="/\\\\ r = [s |-> \\"stop\\"]\\n/\\\\ x = 1"];\n'
                 '-450861040123297973 -> -3945272772725974090 [label="Go",color="black",fontcolor="black"];\n'
                 '-3945272772725974090 [label="/\\\\ r = [s |-> \\"a\\"]\\n/\\\\ x = 2"];\n'
                 '{rank = same; -450861040123297973;}\n'
                 '}\n'
                 '}',
          'tla': '---- MODULE Dead ----\n'
                 'EXTENDS Naturals\n'
                 'VARIABLES x, r\n'
                 'Init == x = 0 /\\ r = [s |-> "a"]\n'
                 'Stop == x = 0 /\\ x\' = 1 /\\ r\' = [s |-> "stop"]\n'
                 "Go == x = 0 /\\ x' = 2 /\\ UNCHANGED r\n"
                 "Step == x >= 2 /\\ x < 4 /\\ x' = x + 1 /\\ UNCHANGED r\n"
                 "Back == x = 4 /\\ x' = 2 /\\ UNCHANGED r\n"
                 'Next == Stop \\/ Go \\/ Step \\/ Back\n'
                 'Spec == Init /\\ [][Next]_<<x, r>>\n'
                 '====\n',
          'cfg': 'SPECIFICATION Spec\n'},
 'Two:nocontinue': {'rc': 12,
                    'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                              'Semantic processing of module Naturals\n'
                              'Semantic processing of module Two\n'
                              'Computing initial states...\n'
                              'Error: Invariant Small is violated.\n'
                              'Error: The behavior up to this point is:\n'
                              'State 1: <Initial predicate>\n'
                              'x = 0\n'
                              '\n'
                              'State 2: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                              'x = 1\n'
                              '\n'
                              'State 3: <Inc line 5, col 8 to line 5, col 26 of module Two>\n'
                              'x = 2\n'
                              '\n'
                              '3 states generated, 3 distinct states found, 0 states left on queue.\n'
                              'The depth of the complete state graph search is 3.\n'
                              'The average outdegree of the complete state graph is 1 (minimum is 1, the maximum 1 and the 95th percentile is 1).\n',
                    'dot': 'strict digraph DiskGraph {\n'
                           'nodesep=0.35;\n'
                           'subgraph cluster_graph {\n'
                           'color="white";\n'
                           '-1189342407435300990 [label="x = 0",style = filled]\n'
                           '-1189342407435300990 -> -1147412928863307716 [label="Inc",color="black",fontcolor="black"];\n'
                           '-1147412928863307716 [label="x = 1"];\n'
                           '-1147412928863307716 -> -3340393667992641282 [label="Inc",color="black",fontcolor="black"];\n'
                           '-3340393667992641282 [label="x = 2"];\n'
                           '{rank = same; -1189342407435300990;}\n'
                           '{rank = same; -1147412928863307716;}\n'
                           '}\n'
                           '}'},
 'Crash': {'rc': 255,
           'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                     'Semantic processing of module Naturals\n'
                     'Semantic processing of module Crash\n'
                     'Computing initial states...\n'
                     'Error: The second argument of \\div is 0.\n'
                     'Error: The behavior up to this point is:\n'
                     'State 1: <Initial predicate>\n'
                     'x = 0\n'
                     '\n'
                     'State 2: <Inc line 5, col 8 to line 5, col 26 of module Crash>\n'
                     'x = 1\n'
                     '\n'
                     'State 3: <Inc line 5, col 8 to line 5, col 26 of module Crash>\n'
                     'x = 2\n'
                     '\n'
                     'Error: The second argument of \\div is 0.\n'
                     'Error: The behavior up to this point is:\n'
                     'State 1: <Initial predicate>\n'
                     'x = 0\n'
                     '\n'
                     'State 2: <Inc line 5, col 8 to line 5, col 26 of module Crash>\n'
                     'x = 1\n'
                     '\n'
                     'State 3: <Inc line 5, col 8 to line 5, col 26 of module Crash>\n'
                     'x = 2\n'
                     '\n'
                     'Error: The error occurred when TLC was evaluating the nested\n'
                     'expressions at the following positions:\n'
                     '0. Line 6, column 9 to line 6, column 37 in Crash\n'
                     '1. Line 6, column 9 to line 6, column 13 in Crash\n'
                     '2. Line 6, column 18 to line 6, column 37 in Crash\n'
                     '3. Line 6, column 23 to line 6, column 37 in Crash\n'
                     '\n'
                     '\n'
                     '4 states generated, 4 distinct states found, 1 states left on queue.\n',
           'dot': 'strict digraph DiskGraph {\n'
                  'nodesep=0.35;\n'
                  'subgraph cluster_graph {\n'
                  'color="white";\n'
                  '-7685261171725000945 [label="x = 0",style = filled]\n'
                  '-7685261171725000945 -> -515189975988816849 [label="Inc",color="black",fontcolor="black"];\n'
                  '-515189975988816849 [label="x = 1"];\n'
                  '-515189975988816849 -> 5646319963321911631 [label="Inc",color="black",fontcolor="black"];\n'
                  '5646319963321911631 [label="x = 2"];\n'
                  '5646319963321911631 -> 2583404599119274607 [label="Inc",color="black",fontcolor="black"];\n'
                  '2583404599119274607 [label="x = 3"];\n'
                  '5646319963321911631 -> 2583404599119274607 [label="Inc",color="black",fontcolor="black"];\n'
                  '{rank = same; -7685261171725000945;}\n'
                  '{rank = same; -515189975988816849;}\n'
                  '{rank = same; 5646319963321911631;}\n'
                  '}\n'
                  '}',
           'tla': '---- MODULE Crash ----\n'
                  'EXTENDS Naturals\n'
                  'VARIABLES x\n'
                  'Init == x = 0\n'
                  "Inc == x < 3 /\\ x' = x + 1\n"
                  "Boom == x = 2 /\\ x' = 10 \\div (x - 2)\n"
                  'Next == Inc \\/ Boom\n'
                  'Spec == Init /\\ [][Next]_x\n'
                  '====\n',
           'cfg': 'SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\n'},
 'InitBad': {'rc': 0,
             'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                       'Semantic processing of module Naturals\n'
                       'Semantic processing of module InitBad\n'
                       'Computing initial states...\n'
                       'Error: Invariant Small is violated by the initial state:\n'
                       'x = 5\n'
                       '\n'
                       'Error: Invariant Small is violated.\n'
                       'Error: The behavior up to this point is:\n'
                       'State 1: <Initial predicate>\n'
                       'x = 5\n'
                       '\n'
                       'State 2: <Inc line 5, col 8 to line 5, col 26 of module InitBad>\n'
                       'x = 6\n'
                       '\n'
                       'Model checking completed. No error has been found.\n'
                       '  Estimates of the probability that TLC did not check all reachable states\n'
                       '  because two distinct states had the same fingerprint:\n'
                       '  calculated (optimistic):  val = 3.8E-19\n'
                       '8 states generated, 7 distinct states found, 0 states left on queue.\n'
                       'The depth of the complete state graph search is 5.\n'
                       'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n',
             'dot': 'strict digraph DiskGraph {\n'
                    'nodesep=0.35;\n'
                    'subgraph cluster_graph {\n'
                    'color="white";\n'
                    '6878809131176742310 [label="x = 0",style = filled]\n'
                    '120556001817863923 [label="x = 5",style = filled]\n'
                    '6878809131176742310 -> -3856709652555242122 [label="Inc",color="black",fontcolor="black"];\n'
                    '-3856709652555242122 [label="x = 1"];\n'
                    '120556001817863923 -> 3754412053038006208 [label="Inc",color="black",fontcolor="black"];\n'
                    '3754412053038006208 [label="x = 6"];\n'
                    '-3856709652555242122 -> -14597302870295483 [label="Inc",color="black",fontcolor="black"];\n'
                    '-14597302870295483 [label="x = 2"];\n'
                    '-14597302870295483 -> 7692258802772710549 [label="Inc",color="black",fontcolor="black"];\n'
                    '7692258802772710549 [label="x = 3"];\n'
                    '7692258802772710549 -> -7737172615487680989 [label="Inc",color="black",fontcolor="black"];\n'
                    '-7737172615487680989 [label="x = 4"];\n'
                    '-7737172615487680989 -> 120556001817863923 [label="Inc",color="black",fontcolor="black"];\n'
                    '{rank = same; 120556001817863923;6878809131176742310;}\n'
                    '{rank = same; -3856709652555242122;}\n'
                    '{rank = same; -14597302870295483;}\n'
                    '{rank = same; 7692258802772710549;}\n'
                    '{rank = same; -7737172615487680989;}\n'
                    '}\n'
                    '}',
             'tla': '---- MODULE InitBad ----\n'
                    'EXTENDS Naturals\n'
                    'VARIABLES x\n'
                    'Init == x \\in {0, 5}\n'
                    "Inc == x < 6 /\\ x' = x + 1\n"
                    'Next == Inc\n'
                    'Spec == Init /\\ [][Next]_x\n'
                    'Small == x < 5\n'
                    '====\n',
             'cfg': 'SPECIFICATION Spec\nINVARIANT Small\nCHECK_DEADLOCK FALSE\n'},
 'CrashAfter': {'rc': 75,
                'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                          'Semantic processing of module Naturals\n'
                          'Semantic processing of module CrashAfter\n'
                          'Computing initial states...\n'
                          'Error: Invariant Small is violated.\n'
                          'Error: The behavior up to this point is:\n'
                          'State 1: <Initial predicate>\n'
                          'x = 0\n'
                          '\n'
                          'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 1\n'
                          '\n'
                          'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 2\n'
                          '\n'
                          'Error: Invariant Small is violated.\n'
                          'Error: The behavior up to this point is:\n'
                          'State 1: <Initial predicate>\n'
                          'x = 0\n'
                          '\n'
                          'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 1\n'
                          '\n'
                          'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 2\n'
                          '\n'
                          'State 4: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 3\n'
                          '\n'
                          'Error: TLC threw an unexpected exception.\n'
                          'This was probably caused by an error in the spec or model.\n'
                          'See the User Output or TLC Console for clues to what happened.\n'
                          ': Attempted to compute the value of an expression of form\n'
                          'CHOOSE x \\in S: P, but no element of S satisfied P.\n'
                          'line 6, col 23 to line 6, col 44 of module CrashAfter\n'
                          'Error: The behavior up to this point is:\n'
                          'State 1: <Initial predicate>\n'
                          'x = 0\n'
                          '\n'
                          'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 1\n'
                          '\n'
                          'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 2\n'
                          '\n'
                          'State 4: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 3\n'
                          '\n'
                          'Error: TLC threw an unexpected exception.\n'
                          'This was probably caused by an error in the spec or model.\n'
                          'See the User Output or TLC Console for clues to what happened.\n'
                          ': Attempted to compute the value of an expression of form\n'
                          'CHOOSE x \\in S: P, but no element of S satisfied P.\n'
                          'line 6, col 23 to line 6, col 44 of module CrashAfter\n'
                          'Error: The behavior up to this point is:\n'
                          'State 1: <Initial predicate>\n'
                          'x = 0\n'
                          '\n'
                          'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 1\n'
                          '\n'
                          'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 2\n'
                          '\n'
                          'State 4: <Inc line 5, col 8 to line 5, col 26 of module CrashAfter>\n'
                          'x = 3\n'
                          '\n'
                          'Error: The error occurred when TLC was evaluating the nested\n'
                          'expressions at the following positions:\n'
                          '0. Line 6, column 9 to line 6, column 44 in CrashAfter\n'
                          '1. Line 6, column 9 to line 6, column 13 in CrashAfter\n'
                          '2. Line 6, column 18 to line 6, column 44 in CrashAfter\n'
                          '3. Line 6, column 23 to line 6, column 44 in CrashAfter\n'
                          '\n'
                          '\n'
                          '4 states generated, 4 distinct states found, 0 states left on queue.\n',
                'dot': 'strict digraph DiskGraph {\n'
                       'nodesep=0.35;\n'
                       'subgraph cluster_graph {\n'
                       'color="white";\n'
                       '67180241641765912 [label="x = 0",style = filled]\n'
                       '67180241641765912 -> 6296468819102642741 [label="Inc",color="black",fontcolor="black"];\n'
                       '6296468819102642741 [label="x = 1"];\n'
                       '6296468819102642741 -> -5768849194604109758 [label="Inc",color="black",fontcolor="black"];\n'
                       '-5768849194604109758 [label="x = 2"];\n'
                       '-5768849194604109758 -> -540485634259276177 [label="Inc",color="black",fontcolor="black"];\n'
                       '-540485634259276177 [label="x = 3"];\n'
                       '{rank = same; 67180241641765912;}\n'
                       '{rank = same; 6296468819102642741;}\n'
                       '{rank = same; -5768849194604109758;}\n'
                       '}\n'
                       '}',
                'tla': '---- MODULE CrashAfter ----\n'
                       'EXTENDS Naturals\n'
                       'VARIABLES x\n'
                       'Init == x = 0\n'
                       "Inc == x < 3 /\\ x' = x + 1\n"
                       "Boom == x = 3 /\\ x' = CHOOSE n \\in {} : TRUE\n"
                       'Next == Inc \\/ Boom\n'
                       'Spec == Init /\\ [][Next]_x\n'
                       'Small == x < 2\n'
                       '====\n',
                'cfg': 'SPECIFICATION Spec\nINVARIANT Small\nCHECK_DEADLOCK FALSE\n'},
 'Dup': {'rc': 0,
         'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                   'Semantic processing of module Dup\n'
                   'Computing initial states...\n'
                   'Model checking completed. No error has been found.\n'
                   '  Estimates of the probability that TLC did not check all reachable states\n'
                   '  because two distinct states had the same fingerprint:\n'
                   '  calculated (optimistic):  val = 3.3E-19\n'
                   '5 states generated, 2 distinct states found, 0 states left on queue.\n'
                   'The depth of the complete state graph search is 2.\n'
                   'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n',
         'dot': 'strict digraph DiskGraph {\n'
                'nodesep=0.35;\n'
                'subgraph cluster_graph {\n'
                'color="white";\n'
                '-4620721407511713798 [label="x = 0",style = filled]\n'
                '-4620721407511713798 -> -3743087399657325628 [label="Next",color="black",fontcolor="black"];\n'
                '-3743087399657325628 [label="x = 1"];\n'
                '-4620721407511713798 -> -3743087399657325628 [label="Next",color="black",fontcolor="black"];\n'
                '-3743087399657325628 -> -3743087399657325628 [label="Next",color="black",fontcolor="black"];\n'
                '-3743087399657325628 -> -3743087399657325628 [label="Next",color="black",fontcolor="black"];\n'
                '{rank = same; -4620721407511713798;}\n'
                '{rank = same; -3743087399657325628;}\n'
                '}\n'
                '}',
         'tla': "---- MODULE Dup ----\nVARIABLES x\nInit == x = 0\nNext == \\E i \\in {1, 2} : x' = 1\nSpec == Init /\\ [][Next]_x\n====\n",
         'cfg': 'SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\n'},
 'ActProp': {'rc': 0,
             'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                       'Semantic processing of module Naturals\n'
                       'Semantic processing of module ActProp\n'
                       'Computing initial states...\n'
                       'Error: Action property Mono is violated.\n'
                       'Error: The behavior up to this point is:\n'
                       'State 1: <Initial predicate>\n'
                       'x = 0\n'
                       '\n'
                       'State 2: <Inc line 5, col 8 to line 5, col 26 of module ActProp>\n'
                       'x = 1\n'
                       '\n'
                       'State 3: <Inc line 5, col 8 to line 5, col 26 of module ActProp>\n'
                       'x = 2\n'
                       '\n'
                       'State 4: <Back line 6, col 9 to line 6, col 23 of module ActProp>\n'
                       'x = 1\n'
                       '\n'
                       'Model checking completed. No error has been found.\n'
                       '  Estimates of the probability that TLC did not check all reachable states\n'
                       '  because two distinct states had the same fingerprint:\n'
                       '  calculated (optimistic):  val = 1.6E-19\n'
                       '4 states generated, 3 distinct states found, 0 states left on queue.\n'
                       'The depth of the complete state graph search is 3.\n'
                       'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n',
             'dot': 'strict digraph DiskGraph {\n'
                    'nodesep=0.35;\n'
                    'subgraph cluster_graph {\n'
                    'color="white";\n'
                    '-1367331574555479329 [label="x = 0",style = filled]\n'
                    '-1367331574555479329 -> -637813419044459402 [label="Inc",color="black",fontcolor="black"];\n'
                    '-637813419044459402 [label="x = 1"];\n'
                    '-637813419044459402 -> -2790308373070655603 [label="Inc",color="black",fontcolor="black"];\n'
                    '-2790308373070655603 [label="x = 2"];\n'
                    '-2790308373070655603 -> -637813419044459402 [label="Back",color="black",fontcolor="black"];\n'
                    '{rank = same; -1367331574555479329;}\n'
                    '{rank = same; -637813419044459402;}\n'
                    '{rank = same; -2790308373070655603;}\n'
                    '}\n'
                    '}',
             'tla': '---- MODULE ActProp ----\n'
                    'EXTENDS Naturals\n'
                    'VARIABLES x\n'
                    'Init == x = 0\n'
                    "Inc == x < 2 /\\ x' = x + 1\n"
                    "Back == x = 2 /\\ x' = 1\n"
                    'Next == Inc \\/ Back\n'
                    'Spec == Init /\\ [][Next]_x\n'
                    "Mono == [][x' >= x]_x\n"
                    '====\n',
             'cfg': 'SPECIFICATION Spec\nPROPERTY Mono\nCHECK_DEADLOCK FALSE\n'},
 'Ends': {'rc': 11,
          'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                    'Semantic processing of module Ends\n'
                    'Computing initial states...\n'
                    'Error: Deadlock reached.\n'
                    'Error: The behavior up to this point is:\n'
                    'State 1: <Initial predicate>\n'
                    '/\\ n = 0\n'
                    '/\\ status = "draft"\n'
                    '\n'
                    'State 2: <Ship line 4, col 9 to line 4, col 62 of module Ends>\n'
                    '/\\ n = 0\n'
                    '/\\ status = "shipped"\n'
                    '\n'
                    '4 states generated, 4 distinct states found, 1 states left on queue.\n'
                    'The depth of the complete state graph search is 2.\n'
                    'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n',
          'dot': 'strict digraph DiskGraph {\n'
                 'nodesep=0.35;\n'
                 'subgraph cluster_graph {\n'
                 'color="white";\n'
                 '-1166403320719592901 [label="/\\\\ n = 0\\n/\\\\ status = \\"draft\\"",style = filled]\n'
                 '389800232400978624 [label="/\\\\ n = 1\\n/\\\\ status = \\"draft\\"",style = filled]\n'
                 '-1166403320719592901 -> -5910665020207294348 [label="Ship",color="black",fontcolor="black"];\n'
                 '-5910665020207294348 [label="/\\\\ n = 0\\n/\\\\ status = \\"shipped\\""];\n'
                 '389800232400978624 -> -8316141006715767992 [label="Ship",color="black",fontcolor="black"];\n'
                 '-8316141006715767992 [label="/\\\\ n = 1\\n/\\\\ status = \\"shipped\\""];\n'
                 '{rank = same; 389800232400978624;-1166403320719592901;}\n'
                 '}\n'
                 '}',
          'tla': '---- MODULE Ends ----\n'
                 'VARIABLES status, n\n'
                 'Init == status = "draft" /\\ n \\in {0, 1}\n'
                 'Ship == status = "draft" /\\ status\' = "shipped" /\\ UNCHANGED n\n'
                 'Next == Ship\n'
                 'Spec == Init /\\ [][Next]_<<status, n>>\n'
                 '====\n',
          'cfg': 'SPECIFICATION Spec\n'},
 'Mid': {'rc': 11,
         'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                   'Semantic processing of module Naturals\n'
                   'Semantic processing of module Mid\n'
                   'Computing initial states...\n'
                   'Error: Deadlock reached.\n'
                   'Error: The behavior up to this point is:\n'
                   'State 1: <Initial predicate>\n'
                   'x = 0\n'
                   '\n'
                   'State 2: <Inc line 5, col 8 to line 5, col 26 of module Mid>\n'
                   'x = 1\n'
                   '\n'
                   'State 3: <Inc line 5, col 8 to line 5, col 26 of module Mid>\n'
                   'x = 2\n'
                   '\n'
                   '3 states generated, 3 distinct states found, 0 states left on queue.\n'
                   'The depth of the complete state graph search is 3.\n'
                   'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n',
         'dot': 'strict digraph DiskGraph {\n'
                'nodesep=0.35;\n'
                'subgraph cluster_graph {\n'
                'color="white";\n'
                '2067335237120451972 [label="x = 0",style = filled]\n'
                '2067335237120451972 -> -243121665473337171 [label="Inc",color="black",fontcolor="black"];\n'
                '-243121665473337171 [label="x = 1"];\n'
                '-243121665473337171 -> 5184847016464905161 [label="Inc",color="black",fontcolor="black"];\n'
                '5184847016464905161 [label="x = 2"];\n'
                '{rank = same; 2067335237120451972;}\n'
                '{rank = same; -243121665473337171;}\n'
                '}\n'
                '}',
         'tla': '---- MODULE Mid ----\n'
                'EXTENDS Naturals\n'
                'VARIABLES x\n'
                'Init == x = 0\n'
                "Inc == x < 2 /\\ x' = x + 1\n"
                'Next == Inc\n'
                'Spec == Init /\\ [][Next]_x\n'
                '====\n',
         'cfg': 'SPECIFICATION Spec\n'},
 'Skew': {'rc': 0,
          'stdout': 'TLC2 Version 2.19 of 08 August 2024 (rev: 5a47802)\n'
                    'Semantic processing of module Naturals\n'
                    'Semantic processing of module Skew\n'
                    'Computing initial states...\n'
                    'Error: Invariant NoShipUnpaid is violated.\n'
                    'Error: The behavior up to this point is:\n'
                    'State 1: <Initial predicate>\n'
                    '/\\ status = "draft"\n'
                    '/\\ paid = FALSE\n'
                    '\n'
                    'State 2: <Submit line 6, col 11 to line 6, col 69 of module Skew>\n'
                    '/\\ status = "submitted"\n'
                    '/\\ paid = FALSE\n'
                    '\n'
                    'State 3: <Pay line 8, col 9 to line 8, col 69 of module Skew>\n'
                    '/\\ status = "shipped"\n'
                    '/\\ paid = FALSE\n'
                    '\n'
                    'Model checking completed. No error has been found.\n'
                    '  Estimates of the probability that TLC did not check all reachable states\n'
                    '  because two distinct states had the same fingerprint:\n'
                    '  calculated (optimistic):  val = 3.3E-19\n'
                    '7 states generated, 6 distinct states found, 0 states left on queue.\n'
                    'The depth of the complete state graph search is 4.\n'
                    'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n',
          'dot': 'strict digraph DiskGraph {\n'
                 'nodesep=0.35;\n'
                 'subgraph cluster_graph {\n'
                 'color="white";\n'
                 '8181626006461855957 [label="/\\\\ status = \\"draft\\"\\n/\\\\ paid = FALSE",style = filled]\n'
                 '8181626006461855957 -> 339239318837375949 [label="Submit",color="black",fontcolor="black"];\n'
                 '339239318837375949 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = FALSE"];\n'
                 '8181626006461855957 -> 1431808373273980104 [label="Cancel",color="black",fontcolor="black"];\n'
                 '1431808373273980104 [label="/\\\\ status = \\"cancelled\\"\\n/\\\\ paid = FALSE"];\n'
                 '339239318837375949 -> -3851923108473148600 [label="Pay",color="black",fontcolor="black"];\n'
                 '-3851923108473148600 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = TRUE"];\n'
                 '339239318837375949 -> 5915724344508359127 [label="Ship",color="black",fontcolor="black"];\n'
                 '5915724344508359127 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = FALSE"];\n'
                 '339239318837375949 -> 1431808373273980104 [label="Cancel",color="black",fontcolor="black"];\n'
                 '-3851923108473148600 -> -7194817092460316334 [label="Ship",color="black",fontcolor="black"];\n'
                 '-7194817092460316334 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = TRUE"];\n'
                 '{rank = same; 8181626006461855957;}\n'
                 '{rank = same; 339239318837375949;}\n'
                 '{rank = same; -3851923108473148600;}\n'
                 '}\n'
                 '}',
          'tla': '---- MODULE Skew ----\n'
                 'EXTENDS Naturals\n'
                 'VARIABLES status, paid\n'
                 'vars == <<status, paid>>\n'
                 'Init == status = "draft" /\\ paid = FALSE\n'
                 'Submit == status = "draft" /\\ status\' = "submitted" /\\ UNCHANGED paid\n'
                 'Pay == status = "submitted" /\\ ~paid /\\ paid\' = TRUE /\\ UNCHANGED status\n'
                 'Ship == status = "submitted" /\\ status\' = "shipped" /\\ UNCHANGED paid\n'
                 'Cancel == status \\in {"draft", "submitted"} /\\ ~paid /\\ status\' = "cancelled" /\\ UNCHANGED paid\n'
                 'Next == Submit \\/ Pay \\/ Ship \\/ Cancel\n'
                 'Spec == Init /\\ [][Next]_vars\n'
                 'NoShipUnpaid == status = "shipped" => paid\n'
                 '====\n',
          'cfg': 'SPECIFICATION Spec\nINVARIANT NoShipUnpaid\nCHECK_DEADLOCK FALSE\n'}}

# 本物の TLA+ v1.8.0（正式版。`-h` の版 `2026.12.06.053005`・rev ee917f6）で、上の試料と同じモデル（モジュールの名前の後ろに `V18` を足した）を
# `formal-statechart.py` と同じ引数（`-workers 1 -fp 0 -continue -dump dot,actionlabels <名前>.dump.dot`）で手元で走らせて取った出力と状態グラフ（#1892）。
# 出力から機械の場所と pid の行（`Running …`・`Parsing file …`）だけを外した。`Skew` は状態グラフと反例をわざと食い違わせた試料なので取らない。
# v1.8.0 は初めの状態でない節点に `tooltip` を足し、出力の頭に `Starting…`・`Linting of module` の行を、終わりに `Finished in` の行を足す
FIXTURES_V18: dict[str, dict] = {'OrderV18': {'rc': 0,
              'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                        'Semantic processing of module Naturals\n'
                        'Semantic processing of module OrderV18\n'
                        'Linting of module OrderV18\n'
                        'Starting... (2026-12-09 15:00:42)\n'
                        'Computing initial states...\n'
                        'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:42.\n'
                        'Model checking completed. No error has been found.\n'
                        '  Estimates of the probability that TLC did not check all reachable states\n'
                        '  because two distinct states had the same fingerprint:\n'
                        '  calculated (optimistic):  val = 2.7E-19\n'
                        '6 states generated, 5 distinct states found, 0 states left on queue.\n'
                        'The depth of the complete state graph search is 4.\n'
                        'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n'
                        'Finished in 00s at (2026-12-09 15:00:42)\n',
              'tla': '---- MODULE OrderV18 ----\n'
                     'EXTENDS Naturals\n'
                     'VARIABLES status, paid\n'
                     'vars == <<status, paid>>\n'
                     'Init == status = "draft" /\\ paid = FALSE\n'
                     'Submit == status = "draft" /\\ status\' = "submitted" /\\ UNCHANGED paid\n'
                     'Pay == status = "submitted" /\\ ~paid /\\ paid\' = TRUE /\\ UNCHANGED status\n'
                     'Ship == status = "submitted" /\\ paid /\\ status\' = "shipped" /\\ UNCHANGED paid\n'
                     'Cancel == status \\in {"draft", "submitted"} /\\ ~paid /\\ status\' = "cancelled" /\\ UNCHANGED paid\n'
                     'Next == Submit \\/ Pay \\/ Ship \\/ Cancel\n'
                     'Spec == Init /\\ [][Next]_vars\n'
                     'NoShipUnpaid == status = "shipped" => paid\n'
                     '====\n',
              'cfg': 'SPECIFICATION Spec\nINVARIANT NoShipUnpaid\nCHECK_DEADLOCK FALSE\n',
              'dot': 'strict digraph DiskGraph {\n'
                     'node [shape=box,style=rounded]\n'
                     'nodesep=0.35;\n'
                     'subgraph cluster_graph {\n'
                     'color="white";\n'
                     '-1704177446215394741 [label="/\\\\ status = \\"draft\\"\\n/\\\\ paid = FALSE",style = filled]\n'
                     '-1704177446215394741 -> 2163106108774856405 [label="Submit",color="black",fontcolor="black"];\n'
                     '2163106108774856405 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = FALSE",tooltip="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = '
                     'FALSE"];\n'
                     '-1704177446215394741 -> -4808367895549157286 [label="Cancel",color="black",fontcolor="black"];\n'
                     '-4808367895549157286 [label="/\\\\ status = \\"cancelled\\"\\n/\\\\ paid = FALSE",tooltip="/\\\\ status = \\"cancelled\\"\\n/\\\\ paid = '
                     'FALSE"];\n'
                     '2163106108774856405 -> -6917457669777239056 [label="Pay",color="black",fontcolor="black"];\n'
                     '-6917457669777239056 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = TRUE",tooltip="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = '
                     'TRUE"];\n'
                     '2163106108774856405 -> -4808367895549157286 [label="Cancel",color="black",fontcolor="black"];\n'
                     '-6917457669777239056 -> -3568291548480247219 [label="Ship",color="black",fontcolor="black"];\n'
                     '-3568291548480247219 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = TRUE",tooltip="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = '
                     'TRUE"];\n'
                     '{rank = same; -1704177446215394741;}\n'
                     '{rank = same; 2163106108774856405;}\n'
                     '{rank = same; -6917457669777239056;}\n'
                     '}\n'
                     '}'},
 'OrderBrokenV18': {'rc': 0,
                    'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                              'Semantic processing of module Naturals\n'
                              'Semantic processing of module OrderBrokenV18\n'
                              'Linting of module OrderBrokenV18\n'
                              'Starting... (2026-12-09 15:00:43)\n'
                              'Computing initial states...\n'
                              'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:43.\n'
                              'Error: Invariant NoShipUnpaid is violated.\n'
                              'Error: The behavior up to this point is:\n'
                              'State 1: <Initial predicate>\n'
                              '/\\ status = "draft"\n'
                              '/\\ paid = FALSE\n'
                              '\n'
                              'State 2: <Submit line 6, col 11 to line 6, col 69 of module OrderBrokenV18>\n'
                              '/\\ status = "submitted"\n'
                              '/\\ paid = FALSE\n'
                              '\n'
                              'State 3: <Ship line 8, col 9 to line 8, col 69 of module OrderBrokenV18>\n'
                              '/\\ status = "shipped"\n'
                              '/\\ paid = FALSE\n'
                              '\n'
                              'Model checking completed. No error has been found.\n'
                              '  Estimates of the probability that TLC did not check all reachable states\n'
                              '  because two distinct states had the same fingerprint:\n'
                              '  calculated (optimistic):  val = 3.3E-19\n'
                              '7 states generated, 6 distinct states found, 0 states left on queue.\n'
                              'The depth of the complete state graph search is 4.\n'
                              'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 2 and the 95th percentile is 2).\n'
                              'Finished in 00s at (2026-12-09 15:00:43)\n',
                    'tla': '---- MODULE OrderBrokenV18 ----\n'
                           'EXTENDS Naturals\n'
                           'VARIABLES status, paid\n'
                           'vars == <<status, paid>>\n'
                           'Init == status = "draft" /\\ paid = FALSE\n'
                           'Submit == status = "draft" /\\ status\' = "submitted" /\\ UNCHANGED paid\n'
                           'Pay == status = "submitted" /\\ ~paid /\\ paid\' = TRUE /\\ UNCHANGED status\n'
                           'Ship == status = "submitted" /\\ status\' = "shipped" /\\ UNCHANGED paid\n'
                           'Cancel == status \\in {"draft", "submitted"} /\\ ~paid /\\ status\' = "cancelled" /\\ UNCHANGED paid\n'
                           'Next == Submit \\/ Pay \\/ Ship \\/ Cancel\n'
                           'Spec == Init /\\ [][Next]_vars\n'
                           'NoShipUnpaid == status = "shipped" => paid\n'
                           '====\n',
                    'cfg': 'SPECIFICATION Spec\nINVARIANT NoShipUnpaid\nCHECK_DEADLOCK FALSE\n',
                    'dot': 'strict digraph DiskGraph {\n'
                           'node [shape=box,style=rounded]\n'
                           'nodesep=0.35;\n'
                           'subgraph cluster_graph {\n'
                           'color="white";\n'
                           '-1704177446215394741 [label="/\\\\ status = \\"draft\\"\\n/\\\\ paid = FALSE",style = filled]\n'
                           '-1704177446215394741 -> 2163106108774856405 [label="Submit",color="black",fontcolor="black"];\n'
                           '2163106108774856405 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = FALSE",tooltip="/\\\\ status = \\"submitted\\"\\n/\\\\ '
                           'paid = FALSE"];\n'
                           '-1704177446215394741 -> -4808367895549157286 [label="Cancel",color="black",fontcolor="black"];\n'
                           '-4808367895549157286 [label="/\\\\ status = \\"cancelled\\"\\n/\\\\ paid = FALSE",tooltip="/\\\\ status = \\"cancelled\\"\\n/\\\\ '
                           'paid = FALSE"];\n'
                           '2163106108774856405 -> -6917457669777239056 [label="Pay",color="black",fontcolor="black"];\n'
                           '-6917457669777239056 [label="/\\\\ status = \\"submitted\\"\\n/\\\\ paid = TRUE",tooltip="/\\\\ status = \\"submitted\\"\\n/\\\\ '
                           'paid = TRUE"];\n'
                           '2163106108774856405 -> 8105992055847554920 [label="Ship",color="black",fontcolor="black"];\n'
                           '8105992055847554920 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = FALSE",tooltip="/\\\\ status = \\"shipped\\"\\n/\\\\ paid '
                           '= FALSE"];\n'
                           '2163106108774856405 -> -4808367895549157286 [label="Cancel",color="black",fontcolor="black"];\n'
                           '-6917457669777239056 -> -3568291548480247219 [label="Ship",color="black",fontcolor="black"];\n'
                           '-3568291548480247219 [label="/\\\\ status = \\"shipped\\"\\n/\\\\ paid = TRUE",tooltip="/\\\\ status = \\"shipped\\"\\n/\\\\ paid '
                           '= TRUE"];\n'
                           '{rank = same; -1704177446215394741;}\n'
                           '{rank = same; 2163106108774856405;}\n'
                           '{rank = same; -6917457669777239056;}\n'
                           '}\n'
                           '}'},
 'TwoV18': {'rc': 0,
            'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                      'Semantic processing of module Naturals\n'
                      'Semantic processing of module TwoV18\n'
                      'Linting of module TwoV18\n'
                      'Starting... (2026-12-09 15:00:43)\n'
                      'Computing initial states...\n'
                      'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:43.\n'
                      'Error: Invariant Small is violated.\n'
                      'Error: The behavior up to this point is:\n'
                      'State 1: <Initial predicate>\n'
                      'x = 0\n'
                      '\n'
                      'State 2: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 1\n'
                      '\n'
                      'State 3: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 2\n'
                      '\n'
                      'Error: Invariant Small is violated.\n'
                      'Error: The behavior up to this point is:\n'
                      'State 1: <Initial predicate>\n'
                      'x = 0\n'
                      '\n'
                      'State 2: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 1\n'
                      '\n'
                      'State 3: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 2\n'
                      '\n'
                      'State 4: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 3\n'
                      '\n'
                      'Error: Invariant Small is violated.\n'
                      'Error: The behavior up to this point is:\n'
                      'State 1: <Initial predicate>\n'
                      'x = 0\n'
                      '\n'
                      'State 2: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 1\n'
                      '\n'
                      'State 3: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 2\n'
                      '\n'
                      'State 4: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 3\n'
                      '\n'
                      'State 5: <Inc line 5, col 8 to line 5, col 26 of module TwoV18>\n'
                      'x = 4\n'
                      '\n'
                      'Model checking completed. No error has been found.\n'
                      '  Estimates of the probability that TLC did not check all reachable states\n'
                      '  because two distinct states had the same fingerprint:\n'
                      '  calculated (optimistic):  val = 2.7E-19\n'
                      '6 states generated, 5 distinct states found, 0 states left on queue.\n'
                      'The depth of the complete state graph search is 5.\n'
                      'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n'
                      'Finished in 00s at (2026-12-09 15:00:43)\n',
            'tla': '---- MODULE TwoV18 ----\n'
                   'EXTENDS Naturals\n'
                   'VARIABLES x\n'
                   'Init == x = 0\n'
                   "Inc == x < 4 /\\ x' = x + 1\n"
                   "Reset == x = 4 /\\ x' = 0\n"
                   'Next == Inc \\/ Reset\n'
                   'Spec == Init /\\ [][Next]_x\n'
                   'Small == x < 2\n'
                   '====\n',
            'cfg': 'SPECIFICATION Spec\nINVARIANT Small\n',
            'dot': 'strict digraph DiskGraph {\n'
                   'node [shape=box,style=rounded]\n'
                   'nodesep=0.35;\n'
                   'subgraph cluster_graph {\n'
                   'color="white";\n'
                   '-3406341414084290173 [label="x = 0",style = filled]\n'
                   '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                   '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                   '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                   '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                   '-7115858903467826205 -> -4900539538744082733 [label="Inc",color="black",fontcolor="black"];\n'
                   '-4900539538744082733 [label="x = 3",tooltip="x = 3"];\n'
                   '-4900539538744082733 -> 5454012627852832067 [label="Inc",color="black",fontcolor="black"];\n'
                   '5454012627852832067 [label="x = 4",tooltip="x = 4"];\n'
                   '5454012627852832067 -> -3406341414084290173 [label="Reset",color="black",fontcolor="black"];\n'
                   '{rank = same; -3406341414084290173;}\n'
                   '{rank = same; -686636423115914061;}\n'
                   '{rank = same; -7115858903467826205;}\n'
                   '{rank = same; -4900539538744082733;}\n'
                   '{rank = same; 5454012627852832067;}\n'
                   '}\n'
                   '}'},
 'ParV18': {'rc': 11,
            'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                      'Semantic processing of module Naturals\n'
                      'Semantic processing of module ParV18\n'
                      'Linting of module ParV18\n'
                      'Starting... (2026-12-09 15:00:43)\n'
                      'Computing initial states...\n'
                      'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:43.\n'
                      'Error: Deadlock reached.\n'
                      'Error: The behavior up to this point is:\n'
                      'State 1: <Initial predicate>\n'
                      'done = {}\n'
                      '\n'
                      'State 2: <Write(a) line 6, col 13 to line 6, col 50 of module ParV18>\n'
                      'done = {a}\n'
                      '\n'
                      'State 3: <Write(b) line 6, col 13 to line 6, col 50 of module ParV18>\n'
                      'done = {a, b}\n'
                      '\n'
                      '5 states generated, 4 distinct states found, 0 states left on queue.\n'
                      'The depth of the complete state graph search is 3.\n'
                      'Finished in 00s at (2026-12-09 15:00:43)\n',
            'tla': '---- MODULE ParV18 ----\n'
                   'EXTENDS Naturals\n'
                   'CONSTANT W\n'
                   'VARIABLES done\n'
                   'Init == done = {}\n'
                   "Write(w) == w \\notin done /\\ done' = done \\cup {w}\n"
                   'Next == \\E w \\in W : Write(w)\n'
                   'Spec == Init /\\ [][Next]_done\n'
                   '====\n',
            'cfg': 'CONSTANT W = {a, b}\nSPECIFICATION Spec\n',
            'dot': 'strict digraph DiskGraph {\n'
                   'node [shape=box,style=rounded]\n'
                   'nodesep=0.35;\n'
                   'subgraph cluster_graph {\n'
                   'color="white";\n'
                   '702527199751068234 [label="done = {}",style = filled]\n'
                   '702527199751068234 -> -8672538613196997005 [label="Write(a)",color="black",fontcolor="black"];\n'
                   '-8672538613196997005 [label="done = {a}",tooltip="done = {a}"];\n'
                   '702527199751068234 -> -1377252815752947421 [label="Write(b)",color="black",fontcolor="black"];\n'
                   '-1377252815752947421 [label="done = {b}",tooltip="done = {b}"];\n'
                   '-8672538613196997005 -> 1920902913312966784 [label="Write(b)",color="black",fontcolor="black"];\n'
                   '1920902913312966784 [label="done = {a, b}",tooltip="done = {a, b}"];\n'
                   '-1377252815752947421 -> 1920902913312966784 [label="Write(a)",color="black",fontcolor="black"];\n'
                   '{rank = same; 702527199751068234;}\n'
                   '{rank = same; -8672538613196997005;-1377252815752947421;}\n'
                   '}\n'
                   '}'},
 'LiveV18': {'rc': 13,
             'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                       'Semantic processing of module Naturals\n'
                       'Semantic processing of module LiveV18\n'
                       'Linting of module LiveV18\n'
                       'Starting... (2026-12-09 15:00:43)\n'
                       'Implied-temporal checking--satisfiability problem has 1 branches.\n'
                       'Computing initial states...\n'
                       'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:43.\n'
                       'Progress(3) at 2026-12-09 15:00:43: 4 states generated, 3 distinct states found, 0 states left on queue.\n'
                       'Checking temporal properties for the complete state space with 3 total distinct states at (2026-12-09 15:00:43)\n'
                       'Error: Temporal property Reach was violated.\n'
                       '\n'
                       'Error: The following behavior constitutes a counter-example:\n'
                       '\n'
                       'State 1: <Initial predicate>\n'
                       'x = 0\n'
                       '\n'
                       'State 2: <Inc line 5, col 8 to line 5, col 26 of module LiveV18>\n'
                       'x = 1\n'
                       '\n'
                       'Back to state 1: <Loop line 6, col 9 to line 6, col 23 of module LiveV18>\n'
                       '\n'
                       'Finished checking temporal properties in 00s at 2026-12-09 15:00:43\n'
                       '4 states generated, 3 distinct states found, 0 states left on queue.\n'
                       'The depth of the complete state graph search is 3.\n'
                       'Finished in 00s at (2026-12-09 15:00:43)\n',
             'tla': '---- MODULE LiveV18 ----\n'
                    'EXTENDS Naturals\n'
                    'VARIABLES x\n'
                    'Init == x = 0\n'
                    "Inc == x < 2 /\\ x' = x + 1\n"
                    "Loop == x = 1 /\\ x' = 0\n"
                    'Next == Inc \\/ Loop\n'
                    'Spec == Init /\\ [][Next]_x /\\ WF_x(Next)\n'
                    'Reach == <>(x = 2)\n'
                    '====\n',
             'cfg': 'SPECIFICATION Spec\nPROPERTY Reach\nCHECK_DEADLOCK FALSE\n',
             'dot': 'strict digraph DiskGraph {\n'
                    'node [shape=box,style=rounded]\n'
                    'nodesep=0.35;\n'
                    'subgraph cluster_graph {\n'
                    'color="white";\n'
                    '-3406341414084290173 [label="x = 0",style = filled]\n'
                    '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                    '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                    '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                    '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                    '-686636423115914061 -> -3406341414084290173 [label="Loop",color="black",fontcolor="black"];\n'
                    '{rank = same; -3406341414084290173;}\n'
                    '{rank = same; -686636423115914061;}\n'
                    '}\n'
                    '}'},
 'DeadV18': {'rc': 11,
             'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                       'Semantic processing of module Naturals\n'
                       'Semantic processing of module DeadV18\n'
                       'Linting of module DeadV18\n'
                       'Starting... (2026-12-09 15:00:44)\n'
                       'Computing initial states...\n'
                       'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:44.\n'
                       'Error: Deadlock reached.\n'
                       'Error: The behavior up to this point is:\n'
                       'State 1: <Initial predicate>\n'
                       '/\\ r = [s |-> "a"]\n'
                       '/\\ x = 0\n'
                       '\n'
                       'State 2: <Stop line 5, col 9 to line 5, col 46 of module DeadV18>\n'
                       '/\\ r = [s |-> "stop"]\n'
                       '/\\ x = 1\n'
                       '\n'
                       '3 states generated, 3 distinct states found, 1 states left on queue.\n'
                       'The depth of the complete state graph search is 2.\n'
                       'Finished in 00s at (2026-12-09 15:00:44)\n',
             'tla': '---- MODULE DeadV18 ----\n'
                    'EXTENDS Naturals\n'
                    'VARIABLES x, r\n'
                    'Init == x = 0 /\\ r = [s |-> "a"]\n'
                    'Stop == x = 0 /\\ x\' = 1 /\\ r\' = [s |-> "stop"]\n'
                    "Go == x = 0 /\\ x' = 2 /\\ UNCHANGED r\n"
                    "Step == x >= 2 /\\ x < 4 /\\ x' = x + 1 /\\ UNCHANGED r\n"
                    "Back == x = 4 /\\ x' = 2 /\\ UNCHANGED r\n"
                    'Next == Stop \\/ Go \\/ Step \\/ Back\n'
                    'Spec == Init /\\ [][Next]_<<x, r>>\n'
                    '====\n',
             'cfg': 'SPECIFICATION Spec\n',
             'dot': 'strict digraph DiskGraph {\n'
                    'node [shape=box,style=rounded]\n'
                    'nodesep=0.35;\n'
                    'subgraph cluster_graph {\n'
                    'color="white";\n'
                    '6662203594988539933 [label="/\\\\ r = [s |-> \\"a\\"]\\n/\\\\ x = 0",style = filled]\n'
                    '6662203594988539933 -> 6364013593644265410 [label="Stop",color="black",fontcolor="black"];\n'
                    '6364013593644265410 [label="/\\\\ r = [s |-> \\"stop\\"]\\n/\\\\ x = 1",tooltip="/\\\\ r = [s |-> \\"stop\\"]\\n/\\\\ x = 1"];\n'
                    '6662203594988539933 -> 1293021621890411133 [label="Go",color="black",fontcolor="black"];\n'
                    '1293021621890411133 [label="/\\\\ r = [s |-> \\"a\\"]\\n/\\\\ x = 2",tooltip="/\\\\ r = [s |-> \\"a\\"]\\n/\\\\ x = 2"];\n'
                    '{rank = same; 6662203594988539933;}\n'
                    '}\n'
                    '}'},
 'CrashV18': {'rc': 255,
              'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                        'Semantic processing of module Naturals\n'
                        'Semantic processing of module CrashV18\n'
                        'Linting of module CrashV18\n'
                        'Starting... (2026-12-09 15:00:44)\n'
                        'Computing initial states...\n'
                        'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:44.\n'
                        'Error: The second argument of \\div is 0.\n'
                        'Error: The behavior up to this point is:\n'
                        'State 1: <Initial predicate>\n'
                        'x = 0\n'
                        '\n'
                        'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashV18>\n'
                        'x = 1\n'
                        '\n'
                        'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashV18>\n'
                        'x = 2\n'
                        '\n'
                        'Error: The second argument of \\div is 0.\n'
                        'Error: The behavior up to this point is:\n'
                        'State 1: <Initial predicate>\n'
                        'x = 0\n'
                        '\n'
                        'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashV18>\n'
                        'x = 1\n'
                        '\n'
                        'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashV18>\n'
                        'x = 2\n'
                        '\n'
                        'Error: The error occurred when TLC was evaluating the nested\n'
                        'expressions at the following positions:\n'
                        '0. Line 6, column 9 to line 6, column 37 in CrashV18\n'
                        '1. Line 6, column 9 to line 6, column 13 in CrashV18\n'
                        '2. Line 6, column 18 to line 6, column 37 in CrashV18\n'
                        '3. Line 6, column 23 to line 6, column 37 in CrashV18\n'
                        '\n'
                        '\n'
                        '4 states generated, 4 distinct states found, 1 states left on queue.\n'
                        'The depth of the complete state graph search is 4.\n'
                        'Finished in 00s at (2026-12-09 15:00:44)\n',
              'tla': '---- MODULE CrashV18 ----\n'
                     'EXTENDS Naturals\n'
                     'VARIABLES x\n'
                     'Init == x = 0\n'
                     "Inc == x < 3 /\\ x' = x + 1\n"
                     "Boom == x = 2 /\\ x' = 10 \\div (x - 2)\n"
                     'Next == Inc \\/ Boom\n'
                     'Spec == Init /\\ [][Next]_x\n'
                     '====\n',
              'cfg': 'SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\n',
              'dot': 'strict digraph DiskGraph {\n'
                     'node [shape=box,style=rounded]\n'
                     'nodesep=0.35;\n'
                     'subgraph cluster_graph {\n'
                     'color="white";\n'
                     '-3406341414084290173 [label="x = 0",style = filled]\n'
                     '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                     '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                     '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                     '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                     '-7115858903467826205 -> -4900539538744082733 [label="Inc",color="black",fontcolor="black"];\n'
                     '-4900539538744082733 [label="x = 3",tooltip="x = 3"];\n'
                     '-7115858903467826205 -> -4900539538744082733 [label="Inc",color="black",fontcolor="black"];\n'
                     '{rank = same; -3406341414084290173;}\n'
                     '{rank = same; -686636423115914061;}\n'
                     '{rank = same; -7115858903467826205;}\n'
                     '}\n'
                     '}'},
 'InitBadV18': {'rc': 0,
                'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                          'Semantic processing of module Naturals\n'
                          'Semantic processing of module InitBadV18\n'
                          'Linting of module InitBadV18\n'
                          'Starting... (2026-12-09 15:00:44)\n'
                          'Computing initial states...\n'
                          'Error: Invariant Small is violated by the initial state:\n'
                          'x = 5\n'
                          '\n'
                          'Finished computing initial states: 2 distinct states generated at 2026-12-09 15:00:44.\n'
                          'Error: Invariant Small is violated.\n'
                          'Error: The behavior up to this point is:\n'
                          'State 1: <Initial predicate>\n'
                          'x = 5\n'
                          '\n'
                          'State 2: <Inc line 5, col 8 to line 5, col 26 of module InitBadV18>\n'
                          'x = 6\n'
                          '\n'
                          'Model checking completed. No error has been found.\n'
                          '  Estimates of the probability that TLC did not check all reachable states\n'
                          '  because two distinct states had the same fingerprint:\n'
                          '  calculated (optimistic):  val = 3.8E-19\n'
                          '8 states generated, 7 distinct states found, 0 states left on queue.\n'
                          'The depth of the complete state graph search is 5.\n'
                          'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n'
                          'Finished in 00s at (2026-12-09 15:00:44)\n',
                'tla': '---- MODULE InitBadV18 ----\n'
                       'EXTENDS Naturals\n'
                       'VARIABLES x\n'
                       'Init == x \\in {0, 5}\n'
                       "Inc == x < 6 /\\ x' = x + 1\n"
                       'Next == Inc\n'
                       'Spec == Init /\\ [][Next]_x\n'
                       'Small == x < 5\n'
                       '====\n',
                'cfg': 'SPECIFICATION Spec\nINVARIANT Small\nCHECK_DEADLOCK FALSE\n',
                'dot': 'strict digraph DiskGraph {\n'
                       'node [shape=box,style=rounded]\n'
                       'nodesep=0.35;\n'
                       'subgraph cluster_graph {\n'
                       'color="white";\n'
                       '-3406341414084290173 [label="x = 0",style = filled]\n'
                       '7886408576706588787 [label="x = 5",style = filled]\n'
                       '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                       '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                       '7886408576706588787 -> 447493647401457443 [label="Inc",color="black",fontcolor="black"];\n'
                       '447493647401457443 [label="x = 6",tooltip="x = 6"];\n'
                       '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                       '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                       '-7115858903467826205 -> -4900539538744082733 [label="Inc",color="black",fontcolor="black"];\n'
                       '-4900539538744082733 [label="x = 3",tooltip="x = 3"];\n'
                       '-4900539538744082733 -> 5454012627852832067 [label="Inc",color="black",fontcolor="black"];\n'
                       '5454012627852832067 [label="x = 4",tooltip="x = 4"];\n'
                       '5454012627852832067 -> 7886408576706588787 [label="Inc",color="black",fontcolor="black"];\n'
                       '{rank = same; 7886408576706588787;-3406341414084290173;}\n'
                       '{rank = same; -686636423115914061;}\n'
                       '{rank = same; -7115858903467826205;}\n'
                       '{rank = same; -4900539538744082733;}\n'
                       '{rank = same; 5454012627852832067;}\n'
                       '}\n'
                       '}'},
 'CrashAfterV18': {'rc': 75,
                   'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                             'Semantic processing of module Naturals\n'
                             'Semantic processing of module CrashAfterV18\n'
                             'Linting of module CrashAfterV18\n'
                             'Starting... (2026-12-09 15:00:44)\n'
                             'Computing initial states...\n'
                             'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:44.\n'
                             'Error: Invariant Small is violated.\n'
                             'Error: The behavior up to this point is:\n'
                             'State 1: <Initial predicate>\n'
                             'x = 0\n'
                             '\n'
                             'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 1\n'
                             '\n'
                             'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 2\n'
                             '\n'
                             'Error: Invariant Small is violated.\n'
                             'Error: The behavior up to this point is:\n'
                             'State 1: <Initial predicate>\n'
                             'x = 0\n'
                             '\n'
                             'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 1\n'
                             '\n'
                             'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 2\n'
                             '\n'
                             'State 4: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 3\n'
                             '\n'
                             'Error: TLC threw an unexpected exception.\n'
                             'This was probably caused by an error in the spec or model.\n'
                             'See the User Output or TLC Console for clues to what happened.\n'
                             'The exception was a java.lang.RuntimeException\n'
                             ': Attempted to compute the value of an expression of form\n'
                             'CHOOSE x \\in S: P, but no element of S satisfied P.\n'
                             'line 6, col 23 to line 6, col 44 of module CrashAfterV18\n'
                             'Error: The behavior up to this point is:\n'
                             'State 1: <Initial predicate>\n'
                             'x = 0\n'
                             '\n'
                             'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 1\n'
                             '\n'
                             'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 2\n'
                             '\n'
                             'State 4: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 3\n'
                             '\n'
                             'Error: TLC threw an unexpected exception.\n'
                             'This was probably caused by an error in the spec or model.\n'
                             'See the User Output or TLC Console for clues to what happened.\n'
                             'The exception was a java.lang.RuntimeException\n'
                             ': Attempted to compute the value of an expression of form\n'
                             'CHOOSE x \\in S: P, but no element of S satisfied P.\n'
                             'line 6, col 23 to line 6, col 44 of module CrashAfterV18\n'
                             'Error: The behavior up to this point is:\n'
                             'State 1: <Initial predicate>\n'
                             'x = 0\n'
                             '\n'
                             'State 2: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 1\n'
                             '\n'
                             'State 3: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 2\n'
                             '\n'
                             'State 4: <Inc line 5, col 8 to line 5, col 26 of module CrashAfterV18>\n'
                             'x = 3\n'
                             '\n'
                             'Error: The error occurred when TLC was evaluating the nested\n'
                             'expressions at the following positions:\n'
                             '0. Line 6, column 9 to line 6, column 44 in CrashAfterV18\n'
                             '1. Line 6, column 9 to line 6, column 13 in CrashAfterV18\n'
                             '2. Line 6, column 18 to line 6, column 44 in CrashAfterV18\n'
                             '3. Line 6, column 23 to line 6, column 44 in CrashAfterV18\n'
                             '\n'
                             '\n'
                             '4 states generated, 4 distinct states found, 0 states left on queue.\n'
                             'The depth of the complete state graph search is 4.\n'
                             'Finished in 00s at (2026-12-09 15:00:44)\n',
                   'tla': '---- MODULE CrashAfterV18 ----\n'
                          'EXTENDS Naturals\n'
                          'VARIABLES x\n'
                          'Init == x = 0\n'
                          "Inc == x < 3 /\\ x' = x + 1\n"
                          "Boom == x = 3 /\\ x' = CHOOSE n \\in {} : TRUE\n"
                          'Next == Inc \\/ Boom\n'
                          'Spec == Init /\\ [][Next]_x\n'
                          'Small == x < 2\n'
                          '====\n',
                   'cfg': 'SPECIFICATION Spec\nINVARIANT Small\nCHECK_DEADLOCK FALSE\n',
                   'dot': 'strict digraph DiskGraph {\n'
                          'node [shape=box,style=rounded]\n'
                          'nodesep=0.35;\n'
                          'subgraph cluster_graph {\n'
                          'color="white";\n'
                          '-3406341414084290173 [label="x = 0",style = filled]\n'
                          '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                          '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                          '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                          '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                          '-7115858903467826205 -> -4900539538744082733 [label="Inc",color="black",fontcolor="black"];\n'
                          '-4900539538744082733 [label="x = 3",tooltip="x = 3"];\n'
                          '{rank = same; -3406341414084290173;}\n'
                          '{rank = same; -686636423115914061;}\n'
                          '{rank = same; -7115858903467826205;}\n'
                          '}\n'
                          '}'},
 'DupV18': {'rc': 0,
            'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                      'Semantic processing of module DupV18\n'
                      'Linting of module DupV18\n'
                      'Starting... (2026-12-09 15:00:45)\n'
                      'Computing initial states...\n'
                      'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:45.\n'
                      'Model checking completed. No error has been found.\n'
                      '  Estimates of the probability that TLC did not check all reachable states\n'
                      '  because two distinct states had the same fingerprint:\n'
                      '  calculated (optimistic):  val = 3.3E-19\n'
                      '5 states generated, 2 distinct states found, 0 states left on queue.\n'
                      'The depth of the complete state graph search is 2.\n'
                      'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n'
                      'Finished in 00s at (2026-12-09 15:00:45)\n',
            'tla': "---- MODULE DupV18 ----\nVARIABLES x\nInit == x = 0\nNext == \\E i \\in {1, 2} : x' = 1\nSpec == Init /\\ [][Next]_x\n====\n",
            'cfg': 'SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\n',
            'dot': 'strict digraph DiskGraph {\n'
                   'node [shape=box,style=rounded]\n'
                   'nodesep=0.35;\n'
                   'subgraph cluster_graph {\n'
                   'color="white";\n'
                   '-3406341414084290173 [label="x = 0",style = filled]\n'
                   '-3406341414084290173 -> -686636423115914061 [label="Next",color="black",fontcolor="black"];\n'
                   '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                   '-3406341414084290173 -> -686636423115914061 [label="Next",color="black",fontcolor="black"];\n'
                   '-686636423115914061 -> -686636423115914061 [label="Next",color="black",fontcolor="black"];\n'
                   '-686636423115914061 -> -686636423115914061 [label="Next",color="black",fontcolor="black"];\n'
                   '{rank = same; -3406341414084290173;}\n'
                   '{rank = same; -686636423115914061;}\n'
                   '}\n'
                   '}'},
 'ActPropV18': {'rc': 0,
                'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                          'Semantic processing of module Naturals\n'
                          'Semantic processing of module ActPropV18\n'
                          'Linting of module ActPropV18\n'
                          'Starting... (2026-12-09 15:00:45)\n'
                          'Computing initial states...\n'
                          'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:45.\n'
                          'Error: Action property Mono is violated.\n'
                          'Error: The behavior up to this point is:\n'
                          'State 1: <Initial predicate>\n'
                          'x = 0\n'
                          '\n'
                          'State 2: <Inc line 5, col 8 to line 5, col 26 of module ActPropV18>\n'
                          'x = 1\n'
                          '\n'
                          'State 3: <Inc line 5, col 8 to line 5, col 26 of module ActPropV18>\n'
                          'x = 2\n'
                          '\n'
                          'State 4: <Back line 6, col 9 to line 6, col 23 of module ActPropV18>\n'
                          'x = 1\n'
                          '\n'
                          'Model checking completed. No error has been found.\n'
                          '  Estimates of the probability that TLC did not check all reachable states\n'
                          '  because two distinct states had the same fingerprint:\n'
                          '  calculated (optimistic):  val = 1.6E-19\n'
                          '4 states generated, 3 distinct states found, 0 states left on queue.\n'
                          'The depth of the complete state graph search is 3.\n'
                          'The average outdegree of the complete state graph is 1 (minimum is 0, the maximum 1 and the 95th percentile is 1).\n'
                          'Finished in 00s at (2026-12-09 15:00:45)\n',
                'tla': '---- MODULE ActPropV18 ----\n'
                       'EXTENDS Naturals\n'
                       'VARIABLES x\n'
                       'Init == x = 0\n'
                       "Inc == x < 2 /\\ x' = x + 1\n"
                       "Back == x = 2 /\\ x' = 1\n"
                       'Next == Inc \\/ Back\n'
                       'Spec == Init /\\ [][Next]_x\n'
                       "Mono == [][x' >= x]_x\n"
                       '====\n',
                'cfg': 'SPECIFICATION Spec\nPROPERTY Mono\nCHECK_DEADLOCK FALSE\n',
                'dot': 'strict digraph DiskGraph {\n'
                       'node [shape=box,style=rounded]\n'
                       'nodesep=0.35;\n'
                       'subgraph cluster_graph {\n'
                       'color="white";\n'
                       '-3406341414084290173 [label="x = 0",style = filled]\n'
                       '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                       '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                       '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                       '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                       '-7115858903467826205 -> -686636423115914061 [label="Back",color="black",fontcolor="black"];\n'
                       '{rank = same; -3406341414084290173;}\n'
                       '{rank = same; -686636423115914061;}\n'
                       '{rank = same; -7115858903467826205;}\n'
                       '}\n'
                       '}'},
 'EndsV18': {'rc': 11,
             'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                       'Semantic processing of module EndsV18\n'
                       'Linting of module EndsV18\n'
                       'Starting... (2026-12-09 15:00:45)\n'
                       'Computing initial states...\n'
                       'Finished computing initial states: 2 distinct states generated at 2026-12-09 15:00:45.\n'
                       'Error: Deadlock reached.\n'
                       'Error: The behavior up to this point is:\n'
                       'State 1: <Initial predicate>\n'
                       '/\\ n = 0\n'
                       '/\\ status = "draft"\n'
                       '\n'
                       'State 2: <Ship line 4, col 9 to line 4, col 62 of module EndsV18>\n'
                       '/\\ n = 0\n'
                       '/\\ status = "shipped"\n'
                       '\n'
                       '4 states generated, 4 distinct states found, 1 states left on queue.\n'
                       'The depth of the complete state graph search is 2.\n'
                       'Finished in 00s at (2026-12-09 15:00:45)\n',
             'tla': '---- MODULE EndsV18 ----\n'
                    'VARIABLES status, n\n'
                    'Init == status = "draft" /\\ n \\in {0, 1}\n'
                    'Ship == status = "draft" /\\ status\' = "shipped" /\\ UNCHANGED n\n'
                    'Next == Ship\n'
                    'Spec == Init /\\ [][Next]_<<status, n>>\n'
                    '====\n',
             'cfg': 'SPECIFICATION Spec\n',
             'dot': 'strict digraph DiskGraph {\n'
                    'node [shape=box,style=rounded]\n'
                    'nodesep=0.35;\n'
                    'subgraph cluster_graph {\n'
                    'color="white";\n'
                    '2495230987859200387 [label="/\\\\ n = 0\\n/\\\\ status = \\"draft\\"",style = filled]\n'
                    '-1001625222447573570 [label="/\\\\ n = 1\\n/\\\\ status = \\"draft\\"",style = filled]\n'
                    '2495230987859200387 -> -2913334005580533603 [label="Ship",color="black",fontcolor="black"];\n'
                    '-2913334005580533603 [label="/\\\\ n = 0\\n/\\\\ status = \\"shipped\\"",tooltip="/\\\\ n = 0\\n/\\\\ status = \\"shipped\\""];\n'
                    '-1001625222447573570 -> 8766534291807472987 [label="Ship",color="black",fontcolor="black"];\n'
                    '8766534291807472987 [label="/\\\\ n = 1\\n/\\\\ status = \\"shipped\\"",tooltip="/\\\\ n = 1\\n/\\\\ status = \\"shipped\\""];\n'
                    '{rank = same; 2495230987859200387;-1001625222447573570;}\n'
                    '}\n'
                    '}'},
 'MidV18': {'rc': 11,
            'stdout': 'TLC2 Version 2026.12.06.053005 (rev: ee917f6)\n'
                      'Semantic processing of module Naturals\n'
                      'Semantic processing of module MidV18\n'
                      'Linting of module MidV18\n'
                      'Starting... (2026-12-09 15:00:45)\n'
                      'Computing initial states...\n'
                      'Finished computing initial states: 1 distinct state generated at 2026-12-09 15:00:45.\n'
                      'Error: Deadlock reached.\n'
                      'Error: The behavior up to this point is:\n'
                      'State 1: <Initial predicate>\n'
                      'x = 0\n'
                      '\n'
                      'State 2: <Inc line 5, col 8 to line 5, col 26 of module MidV18>\n'
                      'x = 1\n'
                      '\n'
                      'State 3: <Inc line 5, col 8 to line 5, col 26 of module MidV18>\n'
                      'x = 2\n'
                      '\n'
                      '3 states generated, 3 distinct states found, 0 states left on queue.\n'
                      'The depth of the complete state graph search is 3.\n'
                      'Finished in 00s at (2026-12-09 15:00:45)\n',
            'tla': '---- MODULE MidV18 ----\n'
                   'EXTENDS Naturals\n'
                   'VARIABLES x\n'
                   'Init == x = 0\n'
                   "Inc == x < 2 /\\ x' = x + 1\n"
                   'Next == Inc\n'
                   'Spec == Init /\\ [][Next]_x\n'
                   '====\n',
            'cfg': 'SPECIFICATION Spec\n',
            'dot': 'strict digraph DiskGraph {\n'
                   'node [shape=box,style=rounded]\n'
                   'nodesep=0.35;\n'
                   'subgraph cluster_graph {\n'
                   'color="white";\n'
                   '-3406341414084290173 [label="x = 0",style = filled]\n'
                   '-3406341414084290173 -> -686636423115914061 [label="Inc",color="black",fontcolor="black"];\n'
                   '-686636423115914061 [label="x = 1",tooltip="x = 1"];\n'
                   '-686636423115914061 -> -7115858903467826205 [label="Inc",color="black",fontcolor="black"];\n'
                   '-7115858903467826205 [label="x = 2",tooltip="x = 2"];\n'
                   '{rank = same; -3406341414084290173;}\n'
                   '{rank = same; -686636423115914061;}\n'
                   '}\n'
                   '}'}}
FIXTURES.update(FIXTURES_V18)

# `Calm` は本物の `Order` のモジュールの名前だけを替えた写し（違反の出ない陽性対照）
FIXTURES["Calm"] = {**FIXTURES["Order"], "tla": FIXTURES["Order"]["tla"].replace("MODULE Order", "MODULE Calm")}
# `Slow` も同じ写し。偽の TLC は状態グラフを書いてから眠る（時間切れ——状態グラフが在っても走りきっていない）
FIXTURES["Slow"] = {**FIXTURES["Order"], "tla": FIXTURES["Order"]["tla"].replace("MODULE Order", "MODULE Slow")}
# `OrderLive` も同じ写しで、cfg に `PROPERTY` を足した——偽の TLC は本物と同じく `<名前>.dump_liveness.dot` も書く（#1594。名前は本物の TLC 2.19 で確かめた）
FIXTURES["OrderLive"] = {**FIXTURES["Order"], "tla": FIXTURES["Order"]["tla"].replace("MODULE Order", "MODULE OrderLive"),
                         "cfg": FIXTURES["Order"]["cfg"] + "PROPERTY Done\n"}
# `Sleepy` も同じ写し。偽の TLC は状態グラフを書き、自分の pid を書いてから眠る（信号で止める試料。#1594）
FIXTURES["Sleepy"] = {**FIXTURES["Order"], "tla": FIXTURES["Order"]["tla"].replace("MODULE Order", "MODULE Sleepy")}
# `TwoPar` は `Two` の写し。偽の TLC は、最後の `-workers` が 1・最後の `-fp` が 0 でなければ、反例の並びを走らせるたびにずらす——
# 複数ワーカーで最初に見つかる反例が回ごとに変わる形（#1602。本物の TLC 2.19 で、最短の反例が多数あるモデルを `-workers auto` で 3 回走らせると 3 回とも違った）
FIXTURES["TwoPar"] = {**FIXTURES["Two"], "tla": FIXTURES["Two"]["tla"].replace("MODULE Two", "MODULE TwoPar")}

# `Share` は `Two` の写しに、`Order` と同じ名前の変数 `status`（いつも "draft"）を足したもの——変数名を共有する 2 つのモジュール（#2101）
def _share(text: str, dot: bool) -> str:
    if dot:
        return re.sub(r'\[label="x = (\d+)"', lambda m: '[label="/\\\\ status = \\"draft\\"\\n/\\\\ x = ' + m.group(1) + '"', text)
    return re.sub(r"^x = (\d+)$", lambda m: '/\\ status = "draft"\n/\\ x = ' + m.group(1), text, flags=re.MULTILINE)


FIXTURES["Share"] = {**FIXTURES["Two"], "tla": FIXTURES["Two"]["tla"].replace("MODULE Two", "MODULE Share"), "stdout": _share(FIXTURES["Two"]["stdout"], False),
                     "dot": _share(FIXTURES["Two"]["dot"], True)}
VIEW_SHARE = {"states": [{"when": {"status": '"draft"', "x": str(n)}, "label": w} for n, w in enumerate(["ゼロ", "いち", "に", "さん", "よん"])],
              "actions": {"Inc": "増やす", "Reset": "戻す"}}

FAKE_TLC = """#!{python}
import json, os, re, sys
fixtures = json.load(open({fixtures!r}, encoding="utf-8"))
args = sys.argv[1:]
os.makedirs("states", exist_ok=True)
text = open(args[-1], encoding="utf-8").read()
module = re.search(r"MODULE (\\w+)", text).group(1)
if os.environ.get("FAKE_TLC_LOG"):  # 起動したときに cwd に在った .dot（前のモデルの状態グラフが残っていないか。#1594）
    with open(os.environ["FAKE_TLC_LOG"], "a", encoding="utf-8") as log:
        log.write(json.dumps([module, sorted(n for n in os.listdir(".") if n.endswith(".dot"))]) + "\\n")
if module == "Broken":
    print("Error: Parsing or semantic analysis failed."); sys.exit(150)
name = module if "-continue" in args else module + ":nocontinue"
case = fixtures.get(name, fixtures[module])
def last(option):
    values = [args[i + 1] for i, a in enumerate(args[:-1]) if a == option]
    return values[-1] if values else None
if os.environ.get("FAKE_TLC_ARGS"):  # 最後の -workers と -fp（#1602）
    with open(os.environ["FAKE_TLC_ARGS"], "a", encoding="utf-8") as log:
        log.write(json.dumps([module, last("-workers"), last("-fp")]) + "\\n")
if module == "TwoPar" and (last("-workers"), last("-fp")) != ("1", "0"):
    runs = os.environ["FAKE_TLC_RUNS"]
    count = int(open(runs).read()) + 1 if os.path.exists(runs) else 1
    open(runs, "w").write(str(count))
    head, *blocks = case["stdout"].split("Error: Invariant")
    rest = blocks[-1].split("Model checking completed.")
    blocks[-1] = rest[0]
    shift = count % len(blocks)
    blocks = blocks[shift:] + blocks[:shift]
    case = {{**case, "stdout": head + "".join("Error: Invariant" + b for b in blocks) + "Model checking completed." + rest[1]}}
if "-dump" in args:
    kind, path = args[args.index("-dump") + 1], args[args.index("-dump") + 2]
    if kind == "dot,actionlabels":
        open(path, "w", encoding="utf-8").write(case["dot"])
        cfg = args[-1][:-len(".tla")] + ".cfg"
        if os.path.exists(cfg) and "PROPERTY" in open(cfg, encoding="utf-8").read():  # 本物と同じく活性の挙動グラフも書く
            open(path[:-len(".dot")] + "_liveness.dot", "w", encoding="utf-8").write("digraph {{}}")
if module == "Slow":
    sys.stdout.flush(); import time; time.sleep(5)
if module == "Sleepy":
    open(os.environ["FAKE_TLC_PID"], "w").write(str(os.getpid())); import time; time.sleep(float(os.environ.get("FAKE_TLC_SLEEP", "60")))
sys.stdout.write(case["stdout"])
sys.exit(case["rc"])
"""

VIEW_ORDER = {"states": [
    {"when": {"status": '"draft"'}, "label": "下書き"},
    {"when": {"status": '"submitted"', "paid": "FALSE"}, "label": "申請済み（未払い）"},
    {"when": {"status": '"submitted"', "paid": "TRUE"}, "label": "申請済み（支払い済み）"},
    {"when": {"status": '"shipped"', "paid": "FALSE"}, "label": "未払いのまま出荷済み"},
    {"when": {"status": '"shipped"'}, "label": "出荷済み"},
    {"when": {"status": '"cancelled"'}, "label": "取り消し済み"}],
    "actions": {"Submit": "申請する", "Pay": "支払う", "Ship": "出荷する", "Cancel": "取り消す"}}
# 申請済みを 1 つにまとめ、支払いを同じ状態に戻る行為として描かない
VIEW_ORDER_MERGED = {"states": [
    {"when": {"status": '"draft"'}, "label": "下書き"},
    {"when": {"status": '"submitted"'}, "label": "申請済み"},
    {"when": {"status": '"shipped"'}, "label": "出荷済み"},
    {"when": {"status": '"cancelled"'}, "label": "取り消し済み"}],
    "actions": {"Submit": "申請する", "Ship": "出荷する", "Cancel": "取り消す"}, "skip": ["Pay"]}
VIEW_TWO = {"states": [{"when": {"x": str(n)}, "label": w} for n, w in enumerate(["ゼロ", "いち", "に", "さん", "よん"])],
            "actions": {"Inc": "増やす", "Reset": "戻す"}}
VIEW_PAR = {"states": [{"when": {"done": "{}"}, "label": "まだ"}, {"when": {"done": "{a}"}, "label": "aだけ"},
                       {"when": {"done": "{b}"}, "label": "bだけ"}, {"when": {"done": "{a, b}"}, "label": "両方"}],
            "actions": {"Write": "書く"}}
VIEW_LIVE = {"states": [{"when": {"x": str(n)}, "label": w} for n, w in enumerate(["ゼロ", "いち", "に"])],
             "actions": {"Inc": "増やす", "Loop": "戻す"}}
VIEW_DEAD = {"states": [{"when": {"x": "1"}, "label": "止めた"}, {"when": {"r": '[s |-> "a"]', "x": "0"}, "label": "はじめ"},
                        {"when": {"x": "2"}, "label": "進めた"}, {"when": {"x": "3"}, "label": "3 番目"}, {"when": {"x": "4"}, "label": "4 番目"}],
             "actions": {"Stop": "止める", "Go": "進める", "Step": "次へ", "Back": "戻る"}}
VIEW_INIT = {"states": [{"when": {"x": str(n)}, "label": f"{n} 個"} for n in range(7)], "actions": {"Inc": "増やす"}}
VIEW_DUP = {"states": [{"when": {"x": "0"}, "label": "はじめ"}, {"when": {"x": "1"}, "label": "進んだ"}], "actions": {"Next": "進む"}}
VIEW_ENDS = {"states": [{"when": {"status": '"draft"'}, "label": "下書き"}, {"when": {"status": '"shipped"'}, "label": "出荷済み"}],
             "actions": {"Ship": "出荷する"}}
# 行き止まり（x=2）と、先へ進める状態（x=1）を同じ言葉にまとめる——狭いパスの指摘（R1）の試料
VIEW_MID = {"states": [{"when": {"x": "0"}, "label": "はじめ"}, {"when": {"x": "1"}, "label": "途中終わり"}, {"when": {"x": "2"}, "label": "途中終わり"}],
            "actions": {"Inc": "増やす"}}
# 図に出てはならない語（変数名・行為の名前・TLA+ の値）
HIDDEN = {"Order": ["status", "paid", "Submit", "Ship", "Cancel", "draft", "FALSE"], "OrderBroken": ["status", "paid", "Ship", "FALSE"],
          "Two": ["x =", "Inc", "Reset"], "Par": ["done", "Write"], "Dead": ["|->", "Stop", "Go"]}


def model_files(name: str) -> dict[str, str]:
    return {f"{name}.tla": FIXTURES[name]["tla"], f"{name}.cfg": FIXTURES[name]["cfg"]}


def target(body: str = "Order", controls: tuple[str, ...] = (), view: dict | str | None = VIEW_ORDER,
           extra_rows: tuple[str, ...] = ()) -> dict[str, str]:
    files = {**model_files(body)}
    rows = ["| 項目 | 記録 |", "| --- | --- |", "| 対象 | x |", "| 検査器 | TLC 2.19 |", "| 構成の大きさ | 1 |", "| 結果 | 反例なし |",
            "| 陽性対照 | x |", "| 置いた前提 | なし |", "| 前回のモデル | 無かった |", f"| モデルのファイル | `{body}.tla`・`{body}.cfg` |"]
    if controls:
        rows.append("| 陽性対照のファイル | " + "・".join(f"`{c}.tla`・`{c}.cfg`" for c in controls) + " |")
        for c in controls:
            files.update(model_files(c) if c in FIXTURES else {f"{c}.tla": f"---- MODULE {c} ----\n====\n", f"{c}.cfg": "x\n"})
    if view is not None:
        rows.append("| 図の対応のファイル | `view.json` |")
        files["view.json"] = view if isinstance(view, str) else json.dumps(view, ensure_ascii=False)
    rows += list(extra_rows) + ["| 残した回 | v1・2026-11-18・1 回目 |"]
    files["README.md"] = "\n".join(rows) + "\n"
    return files


T = "docs/v1/spec/formal/order-ship"
CALL = "@FAKE@"
OUT = "OUT"  # --out の置き場所の印（試料を組むときに一時ディレクトリの中のファイルに替える）
OLD = "古い図\n"


def bad_view(**over) -> dict:
    view = json.loads(json.dumps(VIEW_ORDER))
    for k, v in over.items():
        view[k] = v
    return view


def renamed(view: dict, old: str, new: str) -> dict:
    """`when` の変数の名前を打ち間違えた対応（#2101）。"""
    return {**view, "states": [{**s, "when": {new if k == old else k: v for k, v in s["when"].items()}} for s in view["states"]]}


def target_multi(bodies: tuple[str, ...], views: dict[str, dict], controls: tuple[str, ...] = ()) -> dict[str, str]:
    """本体のモデルが複数・対応のファイルが複数の対象（#2101）。`views` は ファイルの名前 → 対応（並べた順）。"""
    files: dict[str, str] = {}
    for body in bodies + controls:
        files.update(model_files(body))
    rows = ["| 項目 | 記録 |", "| --- | --- |", "| 対象 | x |", "| 検査器 | TLC 2.19 |", "| 構成の大きさ | 1 |", "| 結果 | 反例なし |",
            "| 陽性対照 | x |", "| 置いた前提 | なし |", "| 前回のモデル | 無かった |",
            "| モデルのファイル | " + "・".join(f"`{b}.tla`・`{b}.cfg`" for b in bodies) + " |",
            *(["| 陽性対照のファイル | " + "・".join(f"`{c}.tla`・`{c}.cfg`" for c in controls) + " |"] if controls else []),
            "| 図の対応のファイル | " + "・".join(f"`{v}`" for v in views) + " |", "| 残した回 | v1・2026-11-18・1 回目 |"]
    for name, view in views.items():
        files[name] = json.dumps(view, ensure_ascii=False)
    files["README.md"] = "\n".join(rows) + "\n"
    return files


# 名前 → (CLAUDE.md（None なら置かない）, 対象の中身, 引数, 期待の終了コード, 出力に含む語, 照らす (モデル, 対応, 経路だけか) の並び)
CASES: dict[str, tuple] = {
    "本体: 反例なし": (f"TLC の呼び方: {CALL}\n", target(), [], 0, "反例なし", [("Order", VIEW_ORDER, False)]),
    "陽性対照に印と経路（受入基準 2）": (f"TLC の呼び方: {CALL}\n", target(controls=("OrderBroken",)), ["--controls"], 0, "⚠ 未払いのまま出荷済み",
                               [("Order", VIEW_ORDER, False), ("OrderBroken", VIEW_ORDER, False)]),
    "本体の反例が 3 つ": (f"TLC の呼び方: {CALL}\n", target("Two", view=VIEW_TWO), [], 0, "反例あり", [("Two", VIEW_TWO, False)]),
    "行き止まり": (f"TLC の呼び方: {CALL}\n", target("Par", view=VIEW_PAR), [], 0, "行き止まり", [("Par", VIEW_PAR, False)]),
    "途中で止まったグラフ・値に ->": (f"TLC の呼び方: {CALL}\n", target("Dead", view=VIEW_DEAD), [], 0, "全体ではない", [("Dead", VIEW_DEAD, False)]),
    "初めの状態が破る": (f"TLC の呼び方: {CALL}\n", target("InitBad", view=VIEW_INIT), [], 0, "反例あり", [("InitBad", VIEW_INIT, False)]),
    "重なった辺は 1 本に数える": (f"TLC の呼び方: {CALL}\n", target("Dup", view=VIEW_DUP), [], 0, "TLC の状態 2・遷移 2）", [("Dup", VIEW_DUP, False)]),
    "反例の後に評価の誤りで止まる": (f"TLC の呼び方: {CALL}\n", target("CrashAfter", view=VIEW_TWO | {"actions": {"Inc": "増やす", "Boom": "壊す"}}),
                          ["--out", OUT], 4, "unexpected exception", []),
    "行為の性質の反例は描かない": (f"TLC の呼び方: {CALL}\n", target("ActProp", view=VIEW_TWO | {"actions": {"Inc": "増やす", "Back": "戻す"}}),
                        ["--out", OUT], 1, "行為の性質", []),
    "行き止まりで止まった同じ言葉の終わり": (f"TLC の呼び方: {CALL}\n", target("Ends", view=VIEW_ENDS), [], 0, "行き止まり", [("Ends", VIEW_ENDS, False)]),
    "行き止まりと先へ進める状態をまとめる": (f"TLC の呼び方: {CALL}\n", target("Mid", view=VIEW_MID), [], 1, "同じ言葉にまとめている", []),
    "大きいモデルは経路だけ": (f"TLC の呼び方: {CALL}\n", target("Two", view=VIEW_TWO), ["--max-edges", "2"], 0, "経路だけを描いた", [("Two", VIEW_TWO, True)]),
    "まとめて skip": (f"TLC の呼び方: {CALL}\n", target(view=VIEW_ORDER_MERGED), [], 0, "申請済み", [("Order", VIEW_ORDER_MERGED, False)]),
    "--out に書く": (f"TLC の呼び方: {CALL}\n", target(), ["--out", OUT], 0, "書いた", [("Order", VIEW_ORDER, False)]),
    "時相の性質の反例は描かない": (f"TLC の呼び方: {CALL}\n", target("Live", view=VIEW_LIVE), ["--out", OUT], 1, "時相の性質", []),
    "対応に無い状態": (f"TLC の呼び方: {CALL}\n", target(view=bad_view(states=VIEW_ORDER["states"][:-1])), ["--out", OUT], 1, "言葉の無い状態", []),
    "対応に無い行為": (f"TLC の呼び方: {CALL}\n", target(view=bad_view(actions={"Submit": "申請する", "Pay": "支払う", "Ship": "出荷する"})), [], 1,
                "言葉の無い行為", []),
    "破る状態と破らない状態をまとめる": (f"TLC の呼び方: {CALL}\n", target(controls=("OrderBroken",), view=VIEW_ORDER_MERGED | {"skip": ["Pay"]}),
                            ["--controls"], 1, "同じ言葉にまとめている", []),
    "actions と skip に同じ行為（#1740）": (f"TLC の呼び方: {CALL}\n", target(view=VIEW_ORDER_MERGED | {"actions": {**VIEW_ORDER_MERGED["actions"], "Pay": "支払う"}}),
                                   ["--out", OUT], 1, "actions と skip に同じ行為がある: ['Pay']", []),
    "actions と skip に同じ行為・--out なし（#1740）": (f"TLC の呼び方: {CALL}\n", target(view=VIEW_ORDER_MERGED | {"actions": {**VIEW_ORDER_MERGED["actions"], "Pay": "支払う"}}),
                                             [], 1, "actions と skip に同じ行為がある: ['Pay']", []),
    "skip が別の状態へ移る": (f"TLC の呼び方: {CALL}\n", target(view=bad_view(actions={"Submit": "申請する", "Pay": "支払う", "Cancel": "取り消す"},
                                                                skip=["Ship"])), [], 1, "別の状態へ移る", []),
    "使えない文字": (f"TLC の呼び方: {CALL}\n", target(view=bad_view(actions={**VIEW_ORDER["actions"], "Pay": "支払う: 全額"})), [], 1,
               "使えない文字", []),
    "対応が無い変数を指す": (f"TLC の呼び方: {CALL}\n", target(view=bad_view(states=[{"when": {"state": '"draft"'}, "label": "a"}])), [], 1,
                   "状態に無い変数", []),
    "対応が JSON でない": (f"TLC の呼び方: {CALL}\n", target(view="{"), [], 1, "JSON として読めない", []),
    "反例の段が状態グラフに無い": (f"TLC の呼び方: {CALL}\n", target(controls=("Skew",)), ["--controls"], 4, "辺に無い", []),
    "対応の項目が無い": (f"TLC の呼び方: {CALL}\n", target(view=None), [], 4, "対応なしでは描かない", []),
    "陽性対照で違反が出ない": (f"TLC の呼び方: {CALL}\n", target(controls=("Calm",)), ["--controls"], 4, "空振り", []),
    "TLC が走りきらない（構文）": (f"TLC の呼び方: {CALL}\n", target(controls=("Broken",)), ["--controls", "--out", OUT], 4, "走りきらなかった", []),
    "TLC が途中で止まる": (f"TLC の呼び方: {CALL}\n", target("Crash", view=VIEW_TWO | {"actions": {"Inc": "増やす", "Boom": "壊す"}}), ["--out", OUT], 4,
                    "走りきらなかった", []),
    "時間切れ": (f"TLC の呼び方: {CALL}\n", target("Slow"), ["--timeout", "1", "--out", OUT], 4, "時間切れ", []),
    "PROPERTY のある本体と陽性対照（#1594）": (f"TLC の呼び方: {CALL}\n", target("OrderLive", controls=("OrderBroken",)), ["--controls"], 0, "⚠ 未払いのまま出荷済み",
                                     [("OrderLive", VIEW_ORDER, False), ("OrderBroken", VIEW_ORDER, False)]),
    # 本物の v1.8.0 で取った試料（#1892）——同じモデルの TLC 2.19 の試料と同じ終了コード・語・図（状態・遷移・印・経路は状態グラフと反例を別に読んで突き合わせる）
    "v1.8.0: 本体: 反例なし": (f"TLC の呼び方: {CALL}\n", target("OrderV18"), [], 0, "反例なし", [("OrderV18", VIEW_ORDER, False)]),
    "v1.8.0: 陽性対照に印と経路": (f"TLC の呼び方: {CALL}\n", target("OrderV18", controls=("OrderBrokenV18",)), ["--controls"], 0, "⚠ 未払いのまま出荷済み",
                             [("OrderV18", VIEW_ORDER, False), ("OrderBrokenV18", VIEW_ORDER, False)]),
    "v1.8.0: 本体の反例が 3 つ": (f"TLC の呼び方: {CALL}\n", target("TwoV18", view=VIEW_TWO), [], 0, "反例あり", [("TwoV18", VIEW_TWO, False)]),
    "v1.8.0: 行き止まり": (f"TLC の呼び方: {CALL}\n", target("ParV18", view=VIEW_PAR), [], 0, "行き止まり", [("ParV18", VIEW_PAR, False)]),
    "v1.8.0: 途中で止まったグラフ・値に ->": (f"TLC の呼び方: {CALL}\n", target("DeadV18", view=VIEW_DEAD), [], 0, "全体ではない", [("DeadV18", VIEW_DEAD, False)]),
    "v1.8.0: 初めの状態が破る": (f"TLC の呼び方: {CALL}\n", target("InitBadV18", view=VIEW_INIT), [], 0, "反例あり", [("InitBadV18", VIEW_INIT, False)]),
    "v1.8.0: 重なった辺は 1 本に数える": (f"TLC の呼び方: {CALL}\n", target("DupV18", view=VIEW_DUP), [], 0, "TLC の状態 2・遷移 2）", [("DupV18", VIEW_DUP, False)]),
    "v1.8.0: 反例の後に評価の誤りで止まる": (f"TLC の呼び方: {CALL}\n", target("CrashAfterV18", view=VIEW_TWO | {"actions": {"Inc": "増やす", "Boom": "壊す"}}),
                                 ["--out", OUT], 4, "unexpected exception", []),
    "v1.8.0: 行為の性質の反例は描かない": (f"TLC の呼び方: {CALL}\n", target("ActPropV18", view=VIEW_TWO | {"actions": {"Inc": "増やす", "Back": "戻す"}}),
                               ["--out", OUT], 1, "行為の性質", []),
    "v1.8.0: 行き止まりで止まった同じ言葉の終わり": (f"TLC の呼び方: {CALL}\n", target("EndsV18", view=VIEW_ENDS), [], 0, "行き止まり", [("EndsV18", VIEW_ENDS, False)]),
    "v1.8.0: 行き止まりと先へ進める状態をまとめる": (f"TLC の呼び方: {CALL}\n", target("MidV18", view=VIEW_MID), [], 1, "同じ言葉にまとめている", []),
    "v1.8.0: 時相の性質の反例は描かない": (f"TLC の呼び方: {CALL}\n", target("LiveV18", view=VIEW_LIVE), ["--out", OUT], 1, "時相の性質", []),
    "v1.8.0: TLC が途中で止まる": (f"TLC の呼び方: {CALL}\n", target("CrashV18", view=VIEW_TWO | {"actions": {"Inc": "増やす", "Boom": "壊す"}}), ["--out", OUT], 4,
                           "走りきらなかった", []),
    # #2101: 変数の組の違う本体のモデルが複数ある対象
    "対応が当たらないモデルは飛ばして名指しする（#2101）": (f"TLC の呼び方: {CALL}\n", target_multi(("Order", "Two"), {"view.json": VIEW_ORDER}), ["--out", OUT], 0,
                                        "対応の無いモデル", [("Order", VIEW_ORDER, False)]),
    "対応を複数並べるとモデルごとに当たるものを使う（#2101）": (f"TLC の呼び方: {CALL}\n", target_multi(("Order", "Two"), {"two.json": VIEW_TWO, "order.json": VIEW_ORDER}),
                                         ["--out", OUT], 0, "反例あり", [("Order", VIEW_ORDER, False), ("Two", VIEW_TWO, False)]),
    "どの対応も当たらないモデルだけなら 1（#2101）": (f"TLC の呼び方: {CALL}\n", target_multi(("Two",), {"a.json": VIEW_ORDER, "b.json": bad_view(states=[{"when": {"q": "1"}, "label": "a"}])}),
                                  ["--out", OUT], 1, "どの対応の when も状態に無い変数を指す", []),
    "一部だけ状態に在る対応は書き誤りとして 1（他のモデルは描ける形でも。#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order", "Two"), {"a.json": bad_view(states=[{"when": {"status": '"draft"', "q": "1"}, "label": "a"}, *VIEW_ORDER["states"]]),
                                                       "b.json": VIEW_TWO}),
        ["--out", OUT], 1, "状態に無い変数を指す: ['q']", []),
    "先に並べた対応が全部の状態を覆わないなら次の対応へ（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order",), {"a.json": {"states": [{"when": {"status": '"draft"'}, "label": "下書き"}], "actions": VIEW_ORDER["actions"]},
                                                         "b.json": VIEW_ORDER}), ["--out", OUT], 0, "反例なし", [("Order", VIEW_ORDER, False)]),
    "--controls: 本体が全部対応なしなら 1（当たる陽性対照があっても。#2101）": (
        f"TLC の呼び方: {CALL}\n", target(controls=("OrderBroken",), view=bad_view(states=[{"when": {"state": '"draft"'}, "label": "a"}])), ["--controls", "--out", OUT], 1,
        "状態に無い変数", []),
    "並べた順の最初に当たる対応を使う（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order",), {"a.json": VIEW_ORDER_MERGED, "b.json": VIEW_ORDER}), ["--out", OUT], 0, "反例なし", [("Order", VIEW_ORDER_MERGED, False)]),
    "全部のモデルの理由を並べる（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order", "Two"), {"view.json": bad_view(states=[{"when": {"q": "1"}, "label": "a"}])}), ["--out", OUT], 1,
        "['q']・Two.tla: 対応の when が状態に無い変数を指す: ['q']", []),
    "--controls: 陽性対照が全部対応なしなら 4（#2101）": (
        f"TLC の呼び方: {CALL}\n", target(controls=("Two",), view=VIEW_ORDER), ["--controls", "--out", OUT], 4, "陽性対照が 1 つも描けない", []),
    "変数を共有するモジュールの対応を並べても止まらない（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order", "Share"), {"share.json": VIEW_SHARE, "order.json": VIEW_ORDER}), ["--out", OUT], 0, "反例なし",
        [("Order", VIEW_ORDER, False), ("Share", VIEW_SHARE, False)]),
    "共有が 1 変数だけの打ち間違いも書き誤りとして 1（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order", "Two"), {"a.json": renamed(VIEW_ORDER, "paid", "piad"), "b.json": VIEW_TWO}), ["--out", OUT], 1,
        "Order.tla: 対応（a.json）の when が状態に無い変数を指す: ['piad']", []),
    "当てはまる対応が在っても、打ち間違いの対応があれば 1（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Order",), {"a.json": renamed(VIEW_ORDER, "paid", "piad"), "b.json": VIEW_ORDER_MERGED}), ["--out", OUT], 1,
        "当てはまるモデルの無い対応がある（変数名の書き誤りか、要らない対応）——a.json: ['piad']", []),
    "変数を共有するモデルの対応の打ち間違いを、別のモデルの対応で描いて通さない（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Two", "Share"), {"share.json": renamed(VIEW_SHARE, "x", "xx"), "two.json": VIEW_TWO}), ["--out", OUT], 1,
        "——share.json: ['xx']", []),
    "変数が 1 つもどのモデルにも無い対応は、ほかの対応で描けても 1（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Two",), {"two.json": VIEW_TWO, "z.json": renamed(VIEW_TWO, "x", "zz")}), ["--out", OUT], 1, "——z.json: ['zz']", []),
    "走らせていない陽性対照のための対応は止めない（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Two",), {"two.json": VIEW_TWO, "order.json": VIEW_ORDER}, ("OrderBroken",)), ["--out", OUT], 0, "反例あり",
        [("Two", VIEW_TWO, False)]),
    "陽性対照があっても、その変数でもない打ち間違いは 1（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Two",), {"two.json": VIEW_TWO, "order.json": renamed(VIEW_ORDER, "paid", "piad")}, ("OrderBroken",)), ["--out", OUT], 1,
        "——order.json: ", []),
    "--controls: 陽性対照に当てはまる対応は止めない（#2101）": (
        f"TLC の呼び方: {CALL}\n", target_multi(("Two",), {"two.json": VIEW_TWO, "order.json": VIEW_ORDER}, ("OrderBroken",)), ["--controls", "--out", OUT], 0, "反例あり",
        [("Two", VIEW_TWO, False), ("OrderBroken", VIEW_ORDER, False)]),
    "--controls: 本体は当たらず陽性対照だけ当たれば 1（#2101）": (
        f"TLC の呼び方: {CALL}\n", target("Two", controls=("OrderBroken",), view=VIEW_TWO) | {"view.json": json.dumps({"states": [{"when": {"x": "0"}, "label": "a"}], "actions": {}})}
        | {"README.md": target("Two", controls=("OrderBroken",), view=VIEW_ORDER)["README.md"]} | {"view.json": json.dumps(VIEW_ORDER, ensure_ascii=False)}, ["--controls", "--out", OUT], 1,
        "状態に無い変数", []),
    "対応の当たらない陽性対照は名指しして飛ばす（#2101）": (
        f"TLC の呼び方: {CALL}\n", target(controls=("OrderBroken", "Two"), view=VIEW_ORDER), ["--controls", "--out", OUT], 0, "反例あり", [("OrderBroken", VIEW_ORDER, False)]),
    "呼び方の行が無い": (None, target(), [], 4, "TLC の呼び方が無い", []),
    "判定しない: --max-edges が 0": (f"TLC の呼び方: {CALL}\n", target(), ["--max-edges", "0"], 2, "--max-edges は 1 以上", []),
}


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise AssertionError(f"{name}{(': ' + detail) if detail else ''}")


# ---- 本体と別に読む（受入基準 3 の突き合わせの側）
def parse_state(text: str) -> dict[str, str]:
    lines = [ln for ln in text.strip().split("\n") if ln.strip()]
    parts = [ln[3:] for ln in lines] if lines[0].startswith("/\\ ") else [" ".join(lines)]
    return {p.split(" = ", 1)[0].strip(): " ".join(p.split(" = ", 1)[1].split()) for p in parts}


def parse_graph(dot: str):
    nodes, initial, edges = {}, set(), []
    for line in dot.split("\n"):
        line = line.strip()
        # v1.8.0 の節点は `tooltip` を持つ（#1892）——`label` だけを読む
        m = re.match(r'^(-?\d+) \[label="((?:[^"\\]|\\.)*)"(?:,tooltip="(?:[^"\\]|\\.)*")?(,style = filled)?\];?$', line)
        if m:
            nodes[m.group(1)] = parse_state(m.group(2).replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\"))
            if m.group(3):
                initial.add(m.group(1))
            continue
        m = re.match(r'^(-?\d+) -> (-?\d+) \[label="([^"]+)"', line)
        if m:
            a, b, act = m.groups()
            edges.append((a, b, act.split("(", 1)[0]))  # v1.8.0 は引数を足す（`Write(a)`。#1892）——名前だけ
    return nodes, initial, edges


def parse_traces(out: str) -> list[list[tuple[str | None, dict[str, str]]]]:
    traces = []
    parts = re.split(r"^Error: (?:Invariant \w+ is violated(\.| by the initial state:)|Deadlock reached\.)$", out, flags=re.MULTILINE)
    for form, block in zip(parts[1::2], parts[2::2]):
        if form == " by the initial state:":  # 初めの状態が破る形——見出しが無く、状態がすぐ続く
            traces.append([(None, parse_state(block.strip().split("\n\n")[0]))])
            continue
        steps = []
        for m in re.finditer(r"^State \d+: <(\w+)[^>]*>\n((?:.+\n)+)", block, flags=re.MULTILINE):
            steps.append((None if m.group(1) == "Initial" else m.group(1), parse_state(m.group(2))))
        traces.append(steps)
    return traces


def label(state: dict[str, str], view: dict) -> str:
    return next(r["label"] for r in view["states"] if all(state.get(k) == v for k, v in r["when"].items()))


def expected(model: str, view: dict, path_only: bool):
    nodes, initial, edges = parse_graph(FIXTURES[model]["dot"])
    names = {n: label(s, view) for n, s in nodes.items()}
    skip = set(view.get("skip", []))
    all_edges = {(names[a], names[b], view["actions"][act]) for a, b, act in edges if act not in skip}
    traces = parse_traces(FIXTURES[model]["stdout"])
    bad = {label(t[-1][1], view) for t in traces}
    path = []
    if traces:
        t = traces[0]
        path = [(label(t[i - 1][1], view), label(t[i][1], view), view["actions"][t[i][0]]) for i in range(1, len(t))]
    states = set(names.values())
    if path_only:
        states = {label(s, view) for _, s in traces[0]}
        all_edges = set(path)
    return states, {names[n] for n in initial}, all_edges, bad & states, path


def parse_section(text: str, model: str):
    m = re.search(rf"^## {model}\.tla（[^\n]*）\n.*?```mermaid\nstateDiagram-v2\n(.*?)```", text, flags=re.MULTILINE | re.DOTALL)
    if m is None:
        return None
    ids, initial, edges, bad, numbered = {}, set(), set(), set(), {}
    classes = set()
    for line in m.group(1).split("\n"):
        line = line.strip()
        if mm := re.fullmatch(r"(s\d+): (.+)", line):
            text_ = mm.group(2)
            ids[mm.group(1)] = text_.removeprefix("⚠ ")
            if text_.startswith("⚠ "):
                bad.add(mm.group(1))
        elif mm := re.fullmatch(r"\[\*\] --> (s\d+)", line):
            initial.add(mm.group(1))
        elif mm := re.fullmatch(r"(s\d+) --> (s\d+): (.+)", line):
            nm = re.fullmatch(r"([0-9・]+)\. (.+)", mm.group(3))
            act = nm.group(2) if nm else mm.group(3)
            edges.add((mm.group(1), mm.group(2), act))
            if nm:
                for n in nm.group(1).split("・"):
                    numbered[int(n)] = (mm.group(1), mm.group(2), act)
        elif mm := re.fullmatch(r"class (s\d+) violated", line):
            classes.add(mm.group(1))
    to = ids.get
    return (set(ids.values()), {to(i) for i in initial}, {(to(a), to(b), act) for a, b, act in edges}, {to(i) for i in bad},
            {to(i) for i in classes}, [(to(numbered[k][0]), to(numbered[k][1]), numbered[k][2]) for k in sorted(numbered)])


def compare(text: str, model: str, view: dict, path_only: bool) -> list[str]:
    got = parse_section(text, model)
    if got is None:
        return [f"{model}: 図の節が無い"]
    states, initial, edges, bad, path = expected(model, view, path_only)
    g_states, g_initial, g_edges, g_bad, g_classes, g_path = got
    problems = []
    for what, want, have in (("状態", states, g_states), ("初めの状態", initial, g_initial), ("遷移", edges, g_edges),
                             ("印（⚠）", bad, g_bad), ("印（class）", bad, g_classes)):
        if want != have:
            problems.append(f"{model}: {what}が状態グラフと食い違う: 期待 {sorted(want)} / 図 {sorted(have)}")
    if path != g_path:
        problems.append(f"{model}: 反例の経路が食い違う: 期待 {path} / 図 {g_path}")
    for word in HIDDEN.get(model, []):
        if word in text:
            problems.append(f"{model}: 図に「{word}」が出た")
    return problems


def setup(work: Path, fake: Path, fakebin: Path, case: tuple, seed: tuple[str, ...] = ()) -> tuple[Path, list[str], dict[str, str]]:
    """試料を組む。(正本の根, 引数, 環境)。`TMPDIR` は試料ごとの空のディレクトリ（`seed` の名前のディレクトリを先に置く）。"""
    claude, files, args, *_ = case
    if work.exists():
        shutil.rmtree(work)
    repo = work / "repo"
    (repo / T).mkdir(parents=True)
    (work / "tmp").mkdir()
    for name in seed:
        (work / "tmp" / name).mkdir()
        (work / "tmp" / name / "x.dump.dot").write_text("digraph {}", encoding="utf-8")
    tmp = Path(tempfile.gettempdir()).resolve()
    check(f"試料が一時ディレクトリの中: {repo}", tmp in repo.resolve().parents)
    if claude is not None:
        (repo / "CLAUDE.md").write_text(claude.replace(CALL, str(fake)), encoding="utf-8")
    for name, body in files.items():
        (repo / T / name).write_text(body, encoding="utf-8")
    out_file = repo / T / "statechart.md"
    out_file.write_text(OLD, encoding="utf-8")
    argv = [str(out_file) if a == OUT else a for a in args]
    env = {**os.environ, "PATH": f"{fakebin}{os.pathsep}/usr/bin{os.pathsep}/bin", "TMPDIR": str(work / "tmp"),
           "FAKE_TLC_LOG": str(work / "tlc.log"), "FAKE_TLC_PID": str(work / "tlc.pid")}
    return repo, argv, env


def run_one(script: Path, work: Path, fake: Path, fakebin: Path, case: tuple, seed: tuple[str, ...] = ()) -> tuple[int, str, Path]:
    repo, argv, env = setup(work, fake, fakebin, case, seed)
    proc = subprocess.run([sys.executable, "-I", str(script), str(repo), str(repo / T), *argv],
                          capture_output=True, text=True, cwd=work, env=env, timeout=120)
    return proc.returncode, proc.stdout + proc.stderr, repo


def leftovers(work: Path) -> list[str]:
    """`TMPDIR` に残った一時ディレクトリと .dot（#1594）。"""
    tmp = work / "tmp"
    return sorted(str(p.relative_to(tmp)) for p in tmp.rglob("*") if p.name.startswith("spec-loop-statechart-") or p.suffix == ".dot")


def stale_dots(work: Path) -> list[str]:
    """偽の TLC が起動したときに cwd に在った .dot（前のモデルの状態グラフ。#1594）。"""
    log = work / "tlc.log"
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    return [f"{module}: {dots}" for module, dots in rows if dots]


def problems_of(name: str, case: tuple, result: tuple[int, str, Path]) -> list[str]:
    code, out, repo = result
    _, files, args, want_code, want_text, compares = case
    problems = []
    if code != want_code:
        problems.append(f"終了コード {code}（期待 {want_code}）: {out[-300:]!r}")
    if want_text not in out:
        problems.append(f"出力に「{want_text}」が無い: {out[-300:]!r}")
    written = (repo / T / "statechart.md").read_text(encoding="utf-8")
    if OUT in args and code == 0:
        text = written
        if written == OLD:
            problems.append("--out に書いていない")
    else:
        text = out
        if written != OLD:
            problems.append("--out に触った（描けなかった・--out なし）")
    if ("名指しして飛ばす" in name or "名指しする" in name) and "- 描いていない: 対応の無いモデル" not in text:  # 図そのものに名指しがあること（標準エラーの行では足りない。#2101）
        problems.append("図に「描いていない: 対応の無いモデル」の節が無い")
    for model, view, path_only in compares:
        problems += compare(text, model, view, path_only)
    left = sorted(p.name for p in (repo / T).iterdir()) if (repo / T).is_dir() else []
    if left != sorted([*files, "statechart.md"]):
        problems.append(f"正本に残した: {sorted(set(left) - set(files) - {'statechart.md'})}")
    if leftovers(repo.parent):
        problems.append(f"TMPDIR に残した: {leftovers(repo.parent)}")
    if stale_dots(repo.parent):
        problems.append(f"前のモデルの状態グラフが残ったまま次のモデルを走らせた: {stale_dots(repo.parent)}")
    return problems


def dead_pid() -> int:
    proc = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True, check=True)
    pid = int(proc.stdout)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return pid
    raise AssertionError(f"終わったはずのプロセス {pid} が居る（pid の再使用）——試料を組めない")


def reclaim_problems(script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    """SIGKILL の残り（持ち主の居ない pid つき）だけを消し、持ち主の居るもの・この版が作る形でない名前を消さない（#1594）。"""
    pid = dead_pid()
    dead, live, legacy = f"spec-loop-statechart-{pid}-abcd1234", f"spec-loop-statechart-{os.getpid()}-abcd1234", "spec-loop-statechart-zzflmv9r"
    full = str(pid)[0] + str(pid)[1:].translate({ord(c): ord(c) + 0xFEE0 for c in "0123456789"})  # 2 桁目から全角
    # 持ち主の pid は居ないが、この版が作る形（`<pid>-<乱字 8 文字>`）でない名前——どれも消さない
    odd = {"全角の数字": f"spec-loop-statechart-{full}-abcd1234", "乱字に無い文字": f"spec-loop-statechart-{pid}-abcd12\u00e94",
           "後ろに余分": f"spec-loop-statechart-{pid}-abcd1234-keep", "乱字が 1 文字": f"spec-loop-statechart-{pid}-a",
           "pid の先頭の 0": f"spec-loop-statechart-00{pid}-abcd1234", "pid が 0": "spec-loop-statechart-0-abcd1234"}
    code, out, _ = run_one(script, work, fake, fakebin, CASES["本体: 反例なし"], seed=(dead, live, legacy, *odd.values()))
    problems = [] if code == 0 else [f"終了コード {code}: {out[-300:]!r}"]
    tmp = work / "tmp"
    if (tmp / dead).exists() or "持ち主の居ない一時ディレクトリを消した" not in out:
        problems.append(f"持ち主の居ないディレクトリを消していない: {out[-300:]!r}")
    for name in (live, legacy, *odd.values()):
        if not (tmp / name / "x.dump.dot").is_file():
            problems.append(f"消してはならないディレクトリを消した: {name!r}")
    return problems


# 片付けの途中に信号が届く形——本体を読み込み、最初の `shutil.rmtree`（TemporaryDirectory の片付け）の入口で自分に SIGTERM を送ってから本体を走らせる
IN_CLEANUP = """import importlib.util, os, shutil, signal, sys
spec = importlib.util.spec_from_file_location("formal_statechart", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
real, fired = shutil.rmtree, []
def rmtree(*a, **k):
    if not fired:
        fired.append(1)
        os.kill(os.getpid(), signal.SIGTERM)
    return real(*a, **k)
shutil.rmtree = rmtree
sys.exit(module.main(sys.argv[2:]))
"""


def cleanup_problems(script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    """片付けの途中に信号が届いても、一時ディレクトリと .dot を残さない（#1594。1 パス目の /code-review の指摘）。"""
    problems = []
    for name in ("本体: 反例なし", "TLC が途中で止まる"):
        repo, argv, env = setup(work, fake, fakebin, CASES[name])
        wrapper = work / "in_cleanup.py"
        wrapper.write_text(IN_CLEANUP, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-I", str(wrapper), str(script), str(repo), str(repo / T), *argv],
                              capture_output=True, text=True, cwd=work, env=env, timeout=120,
                              preexec_fn=default_signals)  # 走らせた側が SIGTERM を無視にしていても、自分に送る SIGTERM を本体が受ける（#1805）
        if proc.returncode != 128 + signal.SIGTERM:
            problems.append(f"{name}: 終了コード {proc.returncode}（期待 {128 + signal.SIGTERM}）: {(proc.stdout + proc.stderr)[-300:]!r}")
        if leftovers(work):
            problems.append(f"{name}: TMPDIR に残した: {leftovers(work)}")
    return problems


# 描いている途中の想定外の例外（経路 c）——本体を読み込み、render を例外にして main を呼び、`__main__` と同じく 2 で終わる
UNEXPECTED = """import importlib.util, sys
spec = importlib.util.spec_from_file_location("formal_statechart", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
def render(*a, **k):
    raise RuntimeError("試料: 想定外の例外")
module.render = render
try:
    sys.exit(module.main(sys.argv[2:]))
except Exception as e:
    print(f"想定外の例外: {e}", file=sys.stderr)
    sys.exit(2)
"""


def unexpected_problems(script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    """描いている途中の想定外の例外（2）でも、一時ディレクトリと .dot を残さない（#1594。2 パス目の /code-review の指摘）。"""
    repo, argv, env = setup(work, fake, fakebin, CASES["陽性対照に印と経路（受入基準 2）"])
    wrapper = work / "unexpected.py"
    wrapper.write_text(UNEXPECTED, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(wrapper), str(script), str(repo), str(repo / T), *argv],
                          capture_output=True, text=True, cwd=work, env=env, timeout=120)
    problems = []
    if proc.returncode != 2 or "試料: 想定外の例外" not in proc.stderr:
        problems.append(f"終了コード {proc.returncode}（期待 2）: {(proc.stdout + proc.stderr)[-300:]!r}")
    if leftovers(work):
        problems.append(f"TMPDIR に残した: {leftovers(work)}")
    return problems


def killed_problems(script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    """SIGKILL の後も別のセッションの TLC が走っている間は、次の起動が一時ディレクトリを消さずにそう言い、止まった後の起動が消す（#1594。2 パス目の /code-review の指摘）。"""
    repo, argv, env = setup(work, fake, fakebin, (f"TLC の呼び方: {CALL}\n", target("Sleepy"), [], 0, "", []))
    proc = subprocess.Popen([sys.executable, "-I", str(script), str(repo), str(repo / T), *argv],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=work, env=env)
    pid_file = work / "tlc.pid"
    for _ in range(300):
        if pid_file.is_file() and pid_file.read_text().strip():
            break
        time.sleep(0.05)
    else:
        proc.kill()
        proc.wait()
        return ["偽の TLC が起動しなかった（試料を組めない）"]
    tlc_pid = int(pid_file.read_text())
    proc.kill()
    proc.wait()
    problems = []
    try:
        left = [p for p in (work / "tmp").iterdir() if p.name.startswith("spec-loop-statechart-")]
        if len(left) != 1:
            return [f"SIGKILL の後の一時ディレクトリが 1 つでない: {left}"]
        again = setup(work.with_name(work.name + "b"), fake, fakebin, CASES["本体: 反例なし"])
        env2 = {**again[2], "TMPDIR": str(work / "tmp")}
        run = subprocess.run([sys.executable, "-I", str(script), str(again[0]), str(again[0] / T)], capture_output=True, text=True, env=env2, timeout=120)
        if run.returncode != 0 or not left[0].is_dir() or "がまだ書いているので消していない" not in run.stderr:
            problems.append(f"TLC が走っている間に消した・言わない: rc {run.returncode}・在る {left[0].is_dir()}・{run.stderr[-300:]!r}")
    finally:
        try:
            os.kill(tlc_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    for _ in range(100):
        try:
            os.kill(tlc_pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    run = subprocess.run([sys.executable, "-I", str(script), str(again[0]), str(again[0] / T)], capture_output=True, text=True, env=env2, timeout=120)
    if left[0].exists() or "持ち主の居ない一時ディレクトリを消した" not in run.stderr:
        problems.append(f"TLC が止まった後に消さない: {run.stderr[-300:]!r}")
    return problems


SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)


def default_signals() -> None:
    """本体を起こす子で、信号の扱いを既定に戻す（`preexec_fn`）。無視の扱いは exec を越えて継がれるので、テストを `cmd &`（非対話のシェルは SIGINT を無視にする）や
    `nohup`（SIGHUP）の下で走らせると、本体は「親が無視にした信号は無視のまま」に従って止まらない——信号の試料の前提（親が無視にしていない）を、
    走らせた側の扱いに依らずに作る（#1805。`&` の下の check-all で SIGINT の試料だけが「30 秒で終わらない」で落ちていた）。
    信号のマスク（ブロック）も fork・exec を越えて継がれるので、3 つのブロックも外す（2 パス目の /code-review の CR2-1）。"""
    for sig in SIGNALS:
        signal.signal(sig, signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, SIGNALS)


def signal_problems(script: Path, work: Path, fake: Path, fakebin: Path, sig: int) -> list[str]:
    """TLC が走っている間に信号を受けたら、TLC を止め、一時ディレクトリを消し、--out に触らず、128+信号で終わる（#1594）。"""
    case = (f"TLC の呼び方: {CALL}\n", target("Sleepy"), ["--out", OUT], 128 + sig, "", [])
    repo, argv, env = setup(work, fake, fakebin, case)
    proc = subprocess.Popen([sys.executable, "-I", str(script), str(repo), str(repo / T), *argv],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=work, env=env,
                            preexec_fn=default_signals)
    pid_file = work / "tlc.pid"
    for _ in range(300):
        if pid_file.is_file() and pid_file.read_text().strip():
            break
        time.sleep(0.05)
    else:
        proc.kill()
        proc.communicate()
        return ["偽の TLC が起動しなかった（試料を組めない）"]
    tlc_pid = int(pid_file.read_text())
    proc.send_signal(sig)
    try:
        out, _ = proc.communicate(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        try:  # 偽の TLC を置き去りにしない
            os.kill(tlc_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        return [f"信号の後 30 秒で終わらない: {out[-300:]!r}"]
    problems = []
    if proc.returncode != 128 + sig:
        problems.append(f"終了コード {proc.returncode}（期待 {128 + sig}）: {out[-300:]!r}")
    if "信号" not in out:
        problems.append(f"信号で止められたと言わない: {out[-300:]!r}")
    for _ in range(100):  # 親の居なくなった子は init が拾うまで少しかかる
        try:
            os.kill(tlc_pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    else:
        os.kill(tlc_pid, 9)
        problems.append(f"TLC（偽の TLC。pid {tlc_pid}）が残った")
    if leftovers(work):
        problems.append(f"TMPDIR に残した: {leftovers(work)}")
    if (repo / T / "statechart.md").read_text(encoding="utf-8") != OLD:
        problems.append("--out に触った")
    return problems


def unreadable_problems(script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    """持ち主の居ない残りの `.tlc-group` が読めない（権限・UTF-8 でない・数字でない・0 以下）とき、起動を止めずに描き、その残りを消さずにそう言う（#1594 の狭いパスの R1 とその当て直しの F1・F2）。"""
    pid = dead_pid()
    contents = {"abcd1234": b"1", "efgh5678": b"\xff\xfe", "ijkl9012": b"abc", "mnop3456": b"0", "qrst7890": b"-1"}  # 最初のものは権限を外す
    names = [f"spec-loop-statechart-{pid}-{suffix}" for suffix in contents]
    repo, argv, env = setup(work, fake, fakebin, CASES["本体: 反例なし"], tuple(names))
    for name, body in zip(names, contents.values()):
        (work / "tmp" / name / ".tlc-group").write_bytes(body)
    record = work / "tmp" / names[0] / ".tlc-group"
    record.chmod(0)
    try:
        if os.access(record, os.R_OK):
            return ["権限を外しても読める（root で走っている？）——試料を組めない"]
        proc = subprocess.run([sys.executable, "-I", str(script), str(repo), str(repo / T), *argv],
                              capture_output=True, text=True, cwd=work, env=env, timeout=120)
    finally:
        if record.exists():  # 消された（変異）なら戻すものは無い
            record.chmod(0o600)
    out = proc.stdout + proc.stderr
    problems = [] if proc.returncode == 0 else [f"終了コード {proc.returncode}（期待 0）: {out[-300:]!r}"]
    for name, body in zip(names, contents.values()):
        if not (work / "tmp" / name).is_dir():
            problems.append(f"記録の読めない残りを消した（中身 {body!r}。TLC が走っているかを決められないのに）")
        elif not any(name in line and "読めない" in line and "消していない" in line for line in out.splitlines()):
            problems.append(f"消していないことを言わない（中身 {body!r}）: {out[-300:]!r}")
    return problems


def ignored_problems(script: Path, work: Path, fake: Path, fakebin: Path, sig: int) -> list[str]:
    """親が無視にした信号（`nohup` の SIGHUP・`&` の SIGINT）は無視のまま——TLC が走っている間に受けても止まらず、描き切る（#1594）。"""
    case = (f"TLC の呼び方: {CALL}\n", target("Sleepy"), ["--out", OUT], 0, "", [])
    repo, argv, env = setup(work, fake, fakebin, case)
    env = {**env, "FAKE_TLC_SLEEP": "3"}
    proc = subprocess.Popen([sys.executable, "-I", str(script), str(repo), str(repo / T), *argv],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=work, env=env,
                            preexec_fn=lambda: (default_signals(), signal.signal(sig, signal.SIG_IGN)))  # 無視にするのはその信号だけ。走らせた側のブロックは外す（CR2-1）
    pid_file = work / "tlc.pid"
    for _ in range(300):
        if pid_file.is_file() and pid_file.read_text().strip():
            break
        time.sleep(0.05)
    else:
        proc.kill()
        proc.communicate()
        return ["偽の TLC が起動しなかった（試料を組めない）"]
    proc.send_signal(sig)
    try:
        out, _ = proc.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        return [f"60 秒で終わらない: {out[-300:]!r}"]
    problems = []
    if proc.returncode != 0:
        problems.append(f"終了コード {proc.returncode}（期待 0——親が無視にした信号で止まった）: {out[-300:]!r}")
    if (repo / T / "statechart.md").read_text(encoding="utf-8") == OLD:
        problems.append(f"--out を書かなかった: {out[-300:]!r}")
    if leftovers(work):
        problems.append(f"TMPDIR に残した: {leftovers(work)}")
    return problems


SIGNAL_CASES = {f"信号: {sig.name}": sig for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
IGNORED_CASES = {f"親が無視にした信号: {sig.name}": sig for sig in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)}
SPECIAL = ["回収", "回収: 記録が読めない", "信号: 片付けの途中", "想定外の例外", "SIGKILL の後に TLC が走っている", "経路はワーカーの数で揺れない",
           *SIGNAL_CASES, *IGNORED_CASES]


def special_problems(name: str, script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    if name == "回収":
        return reclaim_problems(script, work, fake, fakebin)
    if name == "回収: 記録が読めない":
        return unreadable_problems(script, work, fake, fakebin)
    if name == "信号: 片付けの途中":
        return cleanup_problems(script, work, fake, fakebin)
    if name == "想定外の例外":
        return unexpected_problems(script, work, fake, fakebin)
    if name == "SIGKILL の後に TLC が走っている":
        return killed_problems(script, work, fake, fakebin)
    if name == "経路はワーカーの数で揺れない":
        return workers_problems(script, work, fake, fakebin)
    if name in IGNORED_CASES:
        return ignored_problems(script, work, fake, fakebin, IGNORED_CASES[name])
    return signal_problems(script, work, fake, fakebin, SIGNAL_CASES[name])


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    # v1.8.0 の状態グラフ（#1892）
    ("節点の tooltip を読まない", '(?:,tooltip="(?:[^"\\\\]|\\\\.)*")?', "", "v1.8.0: 本体: 反例なし"),
    ("辺のラベルの引数を外さない", "    return m.group(1) if m else label\n", "    return label\n", "v1.8.0: 行き止まり"),
    ("時相の性質の印を TLC 2.19 の形だけにする", "if any(mark in line for mark in tlc.TEMPORAL_MARKS):", 'if "were violated" in line:',
     "v1.8.0: 時相の性質の反例は描かない"),
    ("状態グラフを呼び方のワーカーの数で走らせる", "command = f\"{tlc.for_trace(call)} -continue", "command = f\"{call} -continue", "経路はワーカーの数で揺れない"),
    ("対応が当たらないモデルを飛ばさずに止める", "            except NoView as e:\n", "            except ZeroDivisionError as e:\n", "対応が当たらないモデルは飛ばして名指しする（#2101）"),
    ("描けたモデルが無くても通す", "    if len(undrawn) == len(bodies):", "    if False:", "どの対応も当たらないモデルだけなら 1（#2101）"),
    ("一部だけ在る対応を別のモデルのものと読む", "        elif used & variables:\n", "        elif False:\n", "一部だけ状態に在る対応は書き誤りとして 1（他のモデルは描ける形でも。#2101）"),
    ("言葉の無い状態があっても次の対応を試さない", "        first_missing = first_missing or missing\n", "        first_missing = first_missing or missing\n        break\n",
     "先に並べた対応が全部の状態を覆わないなら次の対応へ（#2101）"),
    ("陽性対照が全部対応なしでも通す", "    if broken and controls and not drawn_controls:", "    if False:", "--controls: 陽性対照が全部対応なしなら 4（#2101）"),
    ("並べた順でなく逆から当てる", "    for rules, actions, skip in pick_view(name, variables, views):", "    for rules, actions, skip in reversed(pick_view(name, variables, views)):",
     "並べた順の最初に当たる対応を使う（#2101）"),
    ("理由を最初のモデルだけにする", '        raise Stop(EXIT_UNDRAWABLE, "・".join(undrawn))', '        raise Stop(EXIT_UNDRAWABLE, undrawn[0])', "全部のモデルの理由を並べる（#2101）"),
    ("一部だけ在る対応を、当てはまる対応が在っても止める", "    if fits:  # 当てはまる対応が在れば、変数を共有する別のモジュールの対応が一部だけ当たっても止めない\n        return fits\n", "",
     "変数を共有するモジュールの対応を並べても止まらない（#2101）"),
    ("共有が 1 変数だけの対応を別のモデルのものと読む", "        elif used & variables:\n", "        elif len(used & variables) > 1:\n", "共有が 1 変数だけの打ち間違いも書き誤りとして 1（#2101）"),
    ("当てはまるモデルの無い対応を通す", "    if lost:\n", "    if False:\n", "当てはまる対応が在っても、打ち間違いの対応があれば 1（#2101）"),
    ("一部だけ在る対応だけを見る", "if not any(used_variables(view) <= names for names in seen + unrun)]", "if used_variables(view) & set().union(*seen) and not any(used_variables(view) <= names for names in seen + unrun)]",
     "変数が 1 つもどのモデルにも無い対応は、ほかの対応で描けても 1（#2101）"),
    ("走らせていない陽性対照を見ない", "for names in seen + unrun)]", "for names in seen)]", "走らせていない陽性対照のための対応は止めない（#2101）"),
    ("陽性対照があれば、当てはまるモデルの無い対応を通す", "    if lost:\n", "    if lost and not unrun:\n", "陽性対照があっても、その変数でもない打ち間違いは 1（#2101）"),
    ("本体が全部対応なしでも陽性対照が描ければ通す", "    if len(undrawn) == len(bodies):", "    if len(undrawn) == len(bodies) and not drawn_controls:",
     "--controls: 本体は当たらず陽性対照だけ当たれば 1（#2101）"),
    ("陽性対照の対応なしを本体に数える", '                if kind == "本体":\n                    undrawn.append(str(e))\n', "                undrawn.append(str(e))\n",
     "--controls: 本体が全部対応なしなら 1（当たる陽性対照があっても。#2101）"),
    ("遷移を 1 本落とす", "    for a, b, action in edges:\n        if action in skip:", "    for a, b, action in edges[:-1]:\n        if action in skip:", "本体: 反例なし"),
    ("言葉の無い状態に状態の式を使う", "            return label\n    return None",
     "            return label\n    return \" \".join(f\"{k}={v}\" for k, v in state.items())", "対応に無い状態"),
    ("言葉の無い行為を名前のまま描く", "        if action not in actions:\n            raise Stop(EXIT_UNDRAWABLE",
     "        if action not in actions:\n            actions[action] = action\n        if False:\n            raise Stop(EXIT_UNDRAWABLE", "対応に無い行為"),
    ("actions と skip に同じ行為があっても通す", "    if set(skip) & set(named):", "    if False:", "actions と skip に同じ行為（#1740）"),
    ("skip が別の状態へ移っても消す", "            if labels[a] != labels[b]:", "            if False:", "skip が別の状態へ移る"),
    ("印を付けない", "    bad_nodes = {walk[-1][1] for walk in walks}", "    bad_nodes = set()", "陽性対照に印と経路（受入基準 2）"),
    ("-continue を渡さない", '{tlc.for_trace(call)} -continue -dump dot,actionlabels', '{tlc.for_trace(call)} -dump dot,actionlabels', "本体の反例が 3 つ"),
    ("破る状態と破らない状態をまとめても通す", "    if mixed:\n", "    if False:\n", "破る状態と破らない状態をまとめる"),
    ("経路に番号を付けない", "            steps.setdefault(edge, []).append(number)", "            steps.setdefault(edge, [])", "陽性対照に印と経路（受入基準 2）"),
    ("経路の段が状態グラフに無くても通す", "            if walk and (walk[-1][1], node, action) not in edge_set:",
     "            if walk and (walk[-1][1], node, action) in edge_set and False:", "反例の段が状態グラフに無い"),
    ("陽性対照の空振りを通す", '        if kind != "本体" and not found:', "        if False:", "陽性対照で違反が出ない"),
    ("時相の性質の反例を描く", '                raise Stop(EXIT_UNDRAWABLE, "時相の性質の反例（繰り返しのある反例）は描かない")', "                pass",
     "時相の性質の反例は描かない"),
    ("走りきらない TLC の図を出す", "            if rc is None or not (tlc.GOOD_MARK in out or rerun.violated(out)) or not dot_path.is_file():",
     "            if not dot_path.is_file():", "時間切れ"),
    ("待ちの残ったグラフに書かない", "    if queued and int(queued[-1]) != 0:", "    if False:", "途中で止まったグラフ・値に ->"),
    ("辺を節点より先に読む", "        node = NODE.fullmatch(line)", '        node = None if "->" in line else NODE.fullmatch(line)', "途中で止まったグラフ・値に ->"),
    ("大きいモデルも全部描く", "            drawn_edges = set(steps)", "            drawn_edges = view_edges", "大きいモデルは経路だけ"),
    ("正本で走らせる", "tlc.run_model(command, tmp, name, timeout,", "tlc.run_model(command, str(directory), name, timeout,", "本体: 反例なし"),
    ("呼び方が無ければ PATH の tlc を使う", "        if call is None:\n            raise Stop(",
     "        if call is None:\n            call = \"tlc\"\n        if False:\n            raise Stop(", "呼び方の行が無い"),
    ("描けなくても --out を書く", "        print(f\"描かなかった: {stop}\", file=sys.stderr)\n",
     "        print(f\"描かなかった: {stop}\", file=sys.stderr)\n        args.out and args.out.write_text(\"x\")\n", "時相の性質の反例は描かない"),
    ("初めの状態に矢印を付けない", '    chart += [f"    [*] --> {ids[label]}" for label in states if label in starts]', "", "本体: 反例なし"),
    ("初めの状態が破る形を読まない", "            if line.rstrip().endswith(INITIAL):", "            if False:", "初めの状態が破る"),
    ("反例の後の評価の誤りを通す", "            if odd:", "            if False:", "反例の後に評価の誤りで止まる"),
    ("重なった辺を数える", "遷移 {len(edge_set)}）", "遷移 {len(edges)}）", "重なった辺は 1 本に数える"),
    ("行為の性質の反例を不変条件の反例と読む", '            if line.startswith("Error: Action property"):', "            if False:", "行為の性質の反例は描かない"),
    ("行き止まりにもまとめの検査をそのまま当てる", "    broken = {labels[walk[-1][1]] for walk, (dead, _) in zip(walks, traces) if not dead}",
     "    broken = bad_labels", "行き止まりで止まった同じ言葉の終わり"),
    ("行き止まりを先へ進める状態とまとめても通す", "(lab in broken or n in moving)", "(lab in broken)", "行き止まりと先へ進める状態をまとめる"),
    ("状態グラフを読んでも消さない", "            dot_path.unlink()  # 読んだら消す", "            pass  # 読んだら消す", "陽性対照に印と経路（受入基準 2）"),
    ("活性の挙動グラフを消さない", '            (Path(tmp) / f"{name}.dump_liveness.dot").unlink(missing_ok=True)', "            pass", "PROPERTY のある本体と陽性対照（#1594）"),
    ("信号を例外にしない", "            signal.signal(sig, on_signal)", "            pass", "信号: SIGTERM"),
    ("SIGHUP を片付けない", "SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)", "SIGNALS = (signal.SIGTERM, signal.SIGINT)", "信号: SIGHUP"),
    ("片付けの途中の信号の後に消し直さない", "        for path in Path(tempfile.gettempdir()).glob(f\"{PREFIX}{os.getpid()}-*\"):\n            shutil.rmtree(path, ignore_errors=True)\n", "", "信号: 片付けの途中"),
    ("想定外の例外で一時ディレクトリを残す", '    with tempfile.TemporaryDirectory(prefix=f"{PREFIX}{os.getpid()}-") as tmp:',
     '    for tmp in [tempfile.mkdtemp(prefix=f"{PREFIX}{os.getpid()}-")]:', "想定外の例外"),
    ("TLC が走っていても消す", "        if group is not None:", "        if False:", "SIGKILL の後に TLC が走っている"),
    ("TLC のグループを記録しない", "group = lambda proc: (Path(tmp) / TLC_GROUP)", "group = lambda proc: (Path(tmp) / \"unused\")", "SIGKILL の後に TLC が走っている"),
    ("持ち主の居ないディレクトリを消さない", "        shutil.rmtree(path, ignore_errors=True)\n        if not path.exists():", "        pass\n        if not path.exists():", "回収"),
    ("持ち主の居るディレクトリも消す", "        if int(found.group(1)) == os.getpid() or alive(int(found.group(1))):", "        if False:", "回収"),
    ("pid の無い古い名前も消す", "        if not found or path.is_symlink() or not path.is_dir():\n            continue\n        if int(",
     "        if path.is_symlink() or not path.is_dir():\n            continue\n        if not found:\n            shutil.rmtree(path)\n            continue\n        if int(", "回収"),
    ("全角の数字を pid と読む", 'r"([1-9][0-9]*)-[a-z0-9_]{8}")', 'r"([1-9]\\d*)-[a-z0-9_]{8}")', "回収"),
    ("pid の先頭の 0 と pid 0 を読む", 'r"([1-9][0-9]*)-[a-z0-9_]{8}")', 'r"([0-9]+)-[a-z0-9_]{8}")', "回収"),
    ("乱字に無い文字の名前を消す", 'r"([1-9][0-9]*)-[a-z0-9_]{8}")', 'r"([1-9][0-9]*)-[^-]{8}")', "回収"),
    ("乱字の長さを見ない", 'r"([1-9][0-9]*)-[a-z0-9_]{8}")', 'r"([1-9][0-9]*)-[a-z0-9_]+")', "回収"),
    ("名前の後ろの余分を見ない", "        found = OWNED.fullmatch(path.name)", "        found = OWNED.match(path.name)", "回収"),
    ("読めない記録の残りを消す", "    except OSError:  # 権限などで読めない", "    except ZeroDivisionError:  # 権限などで読めない", "回収: 記録が読めない"),
    ("読めない記録の残りを消して黙る", "    except OSError:  # 権限などで読めない\n        return UNREADABLE", "    except OSError:  # 権限などで読めない\n        return None", "回収: 記録が読めない"),
    ("UTF-8 でない記録で止まる", "        group = int(raw.decode(\"ascii\").strip())\n    except ValueError:", "        group = int(raw.decode(\"ascii\").strip())\n    except ZeroDivisionError:", "回収: 記録が読めない"),
    ("数字でない記録の残りを消す", "    except ValueError:  # UTF-8・ASCII でない（UnicodeDecodeError も ValueError）・数字でない\n        return UNREADABLE",
     "    except ValueError:  # UTF-8・ASCII でない（UnicodeDecodeError も ValueError）・数字でない\n        return None", "回収: 記録が読めない"),
    ("0 以下の記録をグループと読む", "    if group < 1:", "    if False:", "回収: 記録が読めない"),
    ("親が無視にした信号を奪う", "        if signal.getsignal(sig) is not signal.SIG_IGN:", "        if True:", "親が無視にした信号: SIGHUP"),
    ("無視の確認を SIGHUP だけに効かせる", "        if signal.getsignal(sig) is not signal.SIG_IGN:",
     "        if sig != signal.SIGHUP or signal.getsignal(sig) is not signal.SIG_IGN:", "親が無視にした信号: SIGINT"),
    ("使えない文字を通す", "    if bad:\n        raise Stop(EXIT_UNDRAWABLE, f\"対応の {where}", "    if False:\n        raise Stop(EXIT_UNDRAWABLE, f\"対応の {where}",
     "使えない文字"),
]


# check-tlc.py（TLC の走らせ方）を壊す変異——(名前, 壊す前, 壊した後, 殺す試料)
TLC_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("トレースの呼び方に -fp 0 を足さない", "    return f\"{call} {WORKERS_OPTION} {TRACE_WORKERS} {FP_OPTION} {TRACE_FP}\"\n",
     "    return f\"{call} {WORKERS_OPTION} {TRACE_WORKERS}\"\n", "経路はワーカーの数で揺れない"),
    # 止める枝を丸ごと外す（#1594 より前の形）——`with_group` だけを外すと `proc.wait()` が眠る偽の TLC を待ち続け、時間切れでしか落ちない（1 パス目の /code-review の指摘）。
    # #1600 の 2 パス目で、止めるのは `run_model` の `finally` に移った（時間切れの枝で止める前に届いた信号も止めるため）
    ("信号で抜けても TLC を止めない", "        if proc.returncode is None:\n            with_group(proc, signal.SIGKILL)\n            proc.wait()\n",
     "        if False:\n            with_group(proc, signal.SIGKILL)\n            proc.wait()\n", "信号: SIGTERM"),
]


# 「全部の行為」「すべての行為」「全ての行為」「全部の状態と行為」の語順だけ（間に 8 文字まで）。
# 「行為の全部に」「どの行為にも」のような語順は見ない（2 パス目の R2-4——テストの docstring の 9 もそう書く）
ALL_ACTIONS = re.compile(r"(全部|すべて|全て)の.{0,8}行為")
# その行が `skip` の行為を除くと名指しているか（「`skip` に入れた行為を除く」「`skip` に入れた行為のほか」）
SKIP_EXCLUDED = re.compile(r"`skip` に入れた行為(を除く|のほか)")


def view_doc_problems(checker: str, source: str) -> list[str]:
    """Formal Checker の「図の対応」の `actions`・`skip` の書き方が、本体の検査（重ねると 1）と食い違わないか（#1740）。"""
    problems = []
    if "## 図の対応" not in checker:
        return ["formal-tlc.md に「図の対応」の節が無い"]
    section = checker.split("## 図の対応", 1)[1].split("\n## ", 1)[0]
    actions = [line for line in section.splitlines() if line.startswith("- **`actions`**")]
    skip = section.split("- **`skip`**", 1)[1].split("\n- ", 1)[0] if "- **`skip`**" in section else ""
    if len(actions) != 1:
        problems.append(f"`actions` の項が 1 つでない（{len(actions)} 個）")
    elif "`skip` に入れた行為を除く" not in actions[0]:
        problems.append(f"`actions` の項が `skip` の行為を除くと言わない: {actions[0]!r}")
    # 節を限らず、行為の全部に言葉・`actions` を求める文は、同じ文で `skip` の行為を除くと名指す（「手元で確かめてから書く」の形を含む。1 パス目の CR1・CR2）。
    # 見る単位は行ではなく文（`。` まで）——長い 1 行の別の文の除外の語句で通さない（2 パス目の R2-2）
    for line in checker.splitlines():
        for sentence in re.split(r"(?<=。)", line):
            if ALL_ACTIONS.search(sentence) and not SKIP_EXCLUDED.search(sentence):
                problems.append(f"`skip` の行為を除かずに全部の行為を求める文: {sentence.strip()[:80]!r}")
    if "`actions` に書いた行為は入れない" not in skip:
        problems.append("`skip` の項が `actions` と重ねないことを言わない")
    if "`actions` の鍵と `skip` に同じ行為が無いこと" not in section:
        problems.append("手元で確かめることに `actions` と `skip` の重なりが無い")
    if "| `skip` | （任意）描かない行為の名前の配列（終わった後の `Done` のような、同じ状態に戻る行為）。`actions` と重ねない |" not in source:
        problems.append("本体の docstring の対応の表が `actions` と重ねないことを言わない")
    return problems


def guard_rows(source: str) -> int:
    block = source.split("**守ること**:", 1)[1].split("**守らないもの**", 1)[0]
    return sum(1 for line in block.splitlines() if line.startswith("| ") and not line.startswith("| 守ること") and "---" not in line)


def workers_problems(script: Path, work: Path, fake: Path, fakebin: Path) -> list[str]:
    """呼び方に `-workers auto` があっても、同じモデルを 2 回描くと同じ図になる——最初の反例の経路が揺れない（#1602。Issue の受入基準 2・3）。"""
    runs = work.parent / f"{work.name}-runs"
    runs.unlink(missing_ok=True)
    outputs, seen = [], []
    for _ in range(2):
        repo, argv, env = setup(work, fake, fakebin, (f"TLC の呼び方: {CALL} -workers auto\n", target("TwoPar", view=VIEW_TWO), [], 0, "", []))
        env["FAKE_TLC_RUNS"] = str(runs)
        env["FAKE_TLC_ARGS"] = str(work.parent / f"{work.name}-args")
        proc = subprocess.run([sys.executable, "-I", str(script), str(repo), str(repo / T), *argv],
                              capture_output=True, text=True, cwd=work, env=env, timeout=120)
        if proc.returncode != 0 or "1. " not in proc.stdout:
            return [f"描けなかった（終了コード {proc.returncode}）: {(proc.stdout + proc.stderr)[-300:]!r}"]
        outputs.append(proc.stdout)
    args_log = work.parent / f"{work.name}-args"
    seen = [json.loads(line) for line in args_log.read_text(encoding="utf-8").splitlines()] if args_log.is_file() else []
    args_log.unlink(missing_ok=True)
    problems = []
    if outputs[0] != outputs[1]:
        problems.append("2 回の図が違う（最初の反例の経路が揺れた）")
    if not seen or any(row[1:] != ["1", "0"] for row in seen):
        problems.append(f"偽の TLC が受けた最後の -workers・-fp が 1・0 でない: {seen}")
    return problems


def killed(killer: str, script: Path, work: Path, fake: Path, fakebin: Path) -> bool:
    if killer in CASES:
        return bool(problems_of(killer, CASES[killer], run_one(script, work, fake, fakebin, CASES[killer])))
    return bool(special_problems(killer, script, work, fake, fakebin))


def main() -> int:
    source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="formal-statechart-test-") as tmp:
        root = Path(tmp)
        scripts = root / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        fixtures = root / "fixtures.json"
        fixtures.write_text(json.dumps(FIXTURES, ensure_ascii=False), encoding="utf-8")
        fake = root / "fake-tlc"
        fake.write_text(FAKE_TLC.format(python=sys.executable, fixtures=str(fixtures)), encoding="utf-8")
        fake.chmod(0o755)
        fakebin = root / "bin"
        fakebin.mkdir()
        shutil.copyfile(fake, fakebin / "tlc")
        (fakebin / "tlc").chmod(0o755)
        check("偽の tlc が PATH で見つかる（呼び方の行が無いのに探したら描ける形）",
              shutil.which("tlc", path=f"{fakebin}{os.pathsep}/usr/bin{os.pathsep}/bin") == str(fakebin / "tlc"))

        # 突き合わせの側の陽性対照: 状態グラフから遷移を 1 本落とした図は食い違うと言う
        print("試料")
        results = {}
        for i, (name, case) in enumerate(CASES.items()):
            results[name] = run_one(scripts / TARGET, root / f"c{i}", fake, fakebin, case)
            problems = problems_of(name, case, results[name])
            check(f"試料: {name}", not problems, "・".join(problems))
        good = results["陽性対照に印と経路（受入基準 2）"][1]
        first_edge = re.search(r"^    s\d+ --> s\d+: .+$\n", good, flags=re.MULTILINE).group(0)
        check("突き合わせの陽性対照: 遷移を落とした図", bool(compare(good.replace(first_edge, "", 1), "Order", VIEW_ORDER, False)))
        check("突き合わせの陽性対照: 印を外した図", bool(compare(good.replace("⚠ ", ""), "OrderBroken", VIEW_ORDER, False)))
        check("突き合わせの陽性対照: 経路の番号を外した図", bool(compare(re.sub(r": [0-9・]+\. ", ": ", good), "OrderBroken", VIEW_ORDER, False)))
        print(f"  {len(CASES)} 件 OK（突き合わせの陽性対照 3 件）")

        print("Formal Checker の図の対応の書き方（#1740）")
        # 図の対応の節は references/formal-tlc.md にある。全部の行為を求める文は、判定役が読む 2 つのどちらにも置かない（#1899）
        checker = ((SCRIPTS.parent / "references" / "formal-tlc.md").read_text(encoding="utf-8") + "\n\n"
                   + (SCRIPTS.parent / "agents" / "formal-checker.md").read_text(encoding="utf-8"))
        problems = view_doc_problems(checker, source)
        check("formal-tlc.md の actions・skip の書き方が本体の検査と食い違わない", not problems, "・".join(problems))
        # 陽性対照: #1740 の前の書き方（skip を除かずに「全部の行為に書く」・重ねないと言わない）は食い違うと言う
        old_checker = checker.replace("**`skip` に入れた行為を除く**全部の行為に書く。", "全部の行為に書く。")
        old_checker = re.sub(r"\n  \*\*`actions` に書いた行為は入れない\*\*[^\n]*", "", old_checker)
        check("陽性対照: #1740 の前の書き方は食い違うと言う", old_checker != checker and len(view_doc_problems(old_checker, source)) >= 2,
              "・".join(view_doc_problems(old_checker, source)))
        # 陽性対照（1 パス目の CR1・CR2）: 言い回しを変えた・別の節に足した・確かめの文を戻した書き方も食い違うと言う
        variants = {
            "actions をすべての行為に": checker.replace("**`skip` に入れた行為を除く**全部の行為に書く。", "すべての行為に書く（`skip` の行為も）。"),
            # 「図の対応」の外の節（「報告の形」の前——「狭いパスで呼ばれたら」の節の最後）に足す（2 パス目の R2-1）
            "別の節に全ての行為": checker.replace("\n## 報告の形", "\n全ての行為に `actions` の言葉を書いておく。\n\n## 報告の形", 1),
            # `actions` の項は残したまま、別の節に「すべての行為」を足す——`ALL_ACTIONS` の `すべて` の枝だけで赤になる（2 パス目の R2-3）
            "別の節にすべての行為": checker.replace("\n## 報告の形", "\nすべての行為に `actions` の言葉を書く。\n\n## 報告の形", 1),
            # 除外の語句のある長い 1 行に、除外しない文を足す（2 パス目の R2-2）
            "同じ行の別の文に全部の行為": checker.replace("（`skip` の行為には言葉を当てない）である。", "（`skip` の行為には言葉を当てない）である。最後に全部の行為に `actions` の言葉があることを確かめます。", 1),
            "確かめを全部の状態と行為に戻す": checker.replace("出た状態グラフの全部の状態に言葉が当たること、`skip` に入れた行為のほかの全部の行為に言葉が当たること（`skip` の行為には言葉を当てない）である。",
                                                 "出た状態グラフの全部の状態と行為に言葉が当たることである。"),
        }
        for label, variant in variants.items():
            check(f"陽性対照: {label}", variant != checker and bool(view_doc_problems(variant, source)), "崩せていないか、食い違うと言わない")
        for label in ("別の節に全ての行為", "別の節にすべての行為"):
            outside = variants[label].split("## 図の対応", 1)[1].split("\n## ", 1)[1]
            check(f"陽性対照の置き場所: {label} は「図の対応」の節の外に足した", ("の行為に `actions` の言葉を書" in outside)
                  and "の行為に `actions` の言葉を書" not in variants[label].split("## 図の対応", 1)[1].split("\n## ", 1)[0])

        print("片付け（#1594）")
        for i, name in enumerate(SPECIAL):
            problems = special_problems(name, scripts / TARGET, root / f"s{i}", fake, fakebin)
            check(f"試料: {name}", not problems, "・".join(problems))
        print(f"  {len(SPECIAL)} 件 OK")

        print("走らせた側が信号を無視にしていても、信号の試料の前提は崩れない（#1805）")
        probe = [sys.executable, "-I", "-c", "import signal; print(signal.getsignal(signal.SIGINT) is signal.SIG_IGN)"]
        saved = {sig: signal.signal(sig, signal.SIG_IGN) for sig in SIGNALS}  # `cmd &`・`nohup` の下で走らせた形
        try:
            inherited = subprocess.run(probe, capture_output=True, text=True, timeout=60).stdout.strip()
            reset = subprocess.run(probe, capture_output=True, text=True, timeout=60, preexec_fn=default_signals).stdout.strip()
            # 陽性対照: 戻さなければ、子は無視を継ぐ（これが #1805 で落ちた形）
            check("陽性対照: 戻さない子は SIGINT の無視を継ぐ", inherited == "True", f"継がない: {inherited!r}")
            check("default_signals で起こした子は SIGINT を無視にしていない", reset == "False", f"{reset!r}")
            for sig in SIGNALS:
                problems = signal_problems(scripts / TARGET, root / f"ign-{sig.name}", fake, fakebin, sig)
                check(f"走らせた側が信号を無視にした下の試料: 信号: {sig.name}", not problems, "・".join(problems))
            # 本体が自分に SIGTERM を送る試料も同じ前提に乗る（1 パス目の /code-review の CR1-1）
            problems = cleanup_problems(scripts / TARGET, root / "ign-cleanup", fake, fakebin)
            check("走らせた側が信号を無視にした下の試料: 信号: 片付けの途中", not problems, "・".join(problems))
        finally:
            for sig, handler in saved.items():
                signal.signal(sig, handler)
        # 走らせた側が 3 つをブロックした形（マスクも exec を越えて継がれる。2 パス目の /code-review の CR2-1）
        mask = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            probe = [sys.executable, "-I", "-c", "import signal; print(signal.SIGINT in signal.pthread_sigmask(signal.SIG_BLOCK, []))"]
            inherited = subprocess.run(probe, capture_output=True, text=True, timeout=60).stdout.strip()
            reset = subprocess.run(probe, capture_output=True, text=True, timeout=60, preexec_fn=default_signals).stdout.strip()
            check("陽性対照: 戻さない子は SIGINT のブロックを継ぐ", inherited == "True", f"継がない: {inherited!r}")
            check("default_signals で起こした子は SIGINT をブロックしていない", reset == "False", f"{reset!r}")
            for sig in SIGNALS:
                problems = signal_problems(scripts / TARGET, root / f"blk-{sig.name}", fake, fakebin, sig)
                check(f"走らせた側が信号をブロックした下の試料: 信号: {sig.name}", not problems, "・".join(problems))
            problems = cleanup_problems(scripts / TARGET, root / "blk-cleanup", fake, fakebin)
            check("走らせた側が信号をブロックした下の試料: 信号: 片付けの途中", not problems, "・".join(problems))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, mask)
        print("  OK")

        print("変異テスト")
        rows = guard_rows(source)
        check("変異の数が「守ること」の行の数以上", len(MUTATIONS) >= rows, f"変異 {len(MUTATIONS)} < 行 {rows}")
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            mutated = root / f"m{index}"
            shutil.copytree(scripts, mutated)
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異を殺す: {name} ← {killer}", killed(killer, mutated / TARGET, root / f"mw{index}", fake, fakebin))
        tlc_source = (SCRIPTS / "check-tlc.py").read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(TLC_MUTATIONS):
            check(f"壊す箇所がちょうど 1 回: {name}", tlc_source.count(before) == 1, f"{tlc_source.count(before)} 回: {before!r}")
            mutated = root / f"t{index}"
            shutil.copytree(scripts, mutated)
            (mutated / "check-tlc.py").write_text(tlc_source.replace(before, after), encoding="utf-8")
            check(f"変異を殺す: {name} ← {killer}", killed(killer, mutated / TARGET, root / f"tw{index}", fake, fakebin))
        print(f"  変異 {len(MUTATIONS) + len(TLC_MUTATIONS)} 件 OK")
    print(f"OK: 試料 {len(CASES) + len(SPECIAL)} 件・変異 {len(MUTATIONS) + len(TLC_MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print(f"NG: {e}")
        sys.exit(1)
