#!/usr/bin/env python3
"""dev-loop の `formal-sync.py`（形式検査のモデルと実装を揃えておく。#1178）の回帰テスト。

    python3 scripts/test-formal-sync.py

**本体は `plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py`**（`test-find-cycle.py` と同じ形——dev-loop はどのリポジトリでも使う）。
spec-loop の `check-formal-rerun.py`・`formal-baseline.py`・`check-tlc.py` は**本物を一時ディレクトリに写して** `--spec-loop` で渡す。
**本物の TLC は走らせない**——偽の TLC（モデルのファイルの中の印 `FAKE:VIOLATE`・`FAKE:PASS` を読んで TLC 2.19 の出力の行の形を出す）を絶対パスで呼び方の行に書く。
`FAKE:VIOLATE` を先に見るので、保存したモデル（`FAKE:PASS` を持つ）の行為の定義に `FAKE:VIOLATE` を書き足したコードのモデルは反例を出す——
「対応のファイルの不変条件を破る変更」を、行為の定義を書き直す形で作る（Issue の受入基準 3 の陽性対照）。

見るもの:

1. **touched**: 周の差分（コミット済み・未コミット・未追跡）が対応のファイルに触れたモデルを出し、触れない差分・対応の無いモデルでは出さない。
   同じ対象は番号が最大の版の記録を読む。モデルが無ければ `--spec-loop` 無しで 0。base が祖先でない・`--spec-loop` が無い（モデルがある）は 2。
2. **check**: 触れたモデルの行が無い・`反例あり（コードの不具合）`・`正本に起票する行:` の無い `反例あり（モデルのずれ）`・2 本・値の違い・フェンスの中だけは 1（受入基準 2）。
   `反例なし`・`判定できなかった`・ずれと起票の行・触れていないモデルは 0。
3. **rerun**: 保存したモデルと同じコードのモデルは `反例なし`（0）。行為を書き直して反例を出すと `反例あり（コードの不具合）`（1。受入基準 3）、`--intended` で `モデルのずれ`。
   設定・性質・`Init`・陽性対照・定義の外の行・記録の一覧を変えた・定義を消したコードのモデルは `判定できなかった`（4。弱めて通さない）。
   保存したモデルが反例を出す・空振りなら 4。対応の無いモデルは 2。新しい定義を足して行為を書き直すのは通す。
   **空振り（#1896）**: ガードが常に偽の行為に書き直したコードのモデル（偽の TLC は本体で反例なし・`-coverage` で `0:0`）は `反例なし` にならず 4（陽性対照）。
   書き直した行為の見出しが無い・回数の塊が無い・回数の回が通らないも 4。途中の塊ではなく終わりの塊を読む。書き直していない行為の空振りは見ず、写したままのモデルには `-coverage` の回を走らせない
   （偽の TLC が起こされた回数を数え、その回が spec-loop の `owned_dir` の頭の一時ディレクトリで走ったことも見る）。本物の TLC 2.19 の回数の塊の形
   （引数つきの行為・回数の無い性質の見出し・選択肢の行為の分岐ごとの位置の接尾辞つきの見出し）を本体の読み方に当てる。選択肢の行為は分岐の見出しを足し、
   名前つきの行為の選択肢（`Inc == IncA \\/ IncB`）は内側の行為を足す（全部 0 なら 4。行為の見出しがあっても足す）。見出しの無い行為は、行為を連言に持つ分岐（`Next == (x < 2 /\\ Inc) \\/ Reset`）の見出しで数える。
   別のモジュールの同じ名前の見出しは数えない。保存したモデルでも 0 回の行為は別の説明の 4。空白だけの違いは書き直しに数えない。新しい状態を作らない行為には注記を出す。
   `vacuous` のソースが spec-loop の呼び方と一時ディレクトリを通り、`subprocess` を持たないことを静的に見る。
   **行為を段に分ける（#1895）**: 途中の状態の変数を足し（宣言の行・Init の初めの値・書き直さない行為の `UNCHANGED`）、対応の行為を 2 段の選択肢に書き直したコードのモデルは
   `反例なし`（0）、段の間の割り込みで反例を出せば `反例あり（コードの不具合）`（1。SPECIFICATION 形も）。足した変数で性質・`Init` の補助の定義を変える・初めの値を 0 回か 2 回決める・
   Init に足した変数でない行や `=` でない形を足す・初めの値に足した変数を使う・書き直さない行為にガードや保存したモデルの変数の `UNCHANGED` を足す・対応の行為を使う定義に足す・
   保存したモデルにある名前を宣言する・保存したモデルの宣言の行に混ぜる・変数を足さずに連言を足すのは 4（弱めて通さない）。
   **本物の TLC での陽性対照は `--tlc <TLC の呼び方>` で手元で回す**（CI に TLC は無い。`HOME` を一時ディレクトリに差し替えるので、呼び方は `HOME` に依らない形——`java -cp <jar の絶対パス> tlc2.TLC` など——で渡す）——空きを確かめて確保する原子的な行為を保存したモデルにし、
   読む段と書く段に分けたコードのモデルで二重確保の反例（`反例あり（コードの不具合）`）、段の間を排他にしたもので `反例なし`、書き直さない行為に `UNCHANGED` を書かないもので `判定できなかった`、
   変数を足すのを読まない本体（#1895 より前の形）では分けたモデルが `判定できなかった` になることを見る。
4. **drift（#1897）**: 対応を確かめたコミット（試料は base のコミット）から HEAD までに、周を通らないコミットで対応のファイルを変えたモデルが `ずれの候補`（3。受入基準の陽性対照）、
   対応のほかのファイルだけを変えた・確かめる前の変更だけなら `ずれなし`（0）。変えて戻したのもずれの候補。出した走らせ直しの行のディレクトリを、そのまま `rerun` に渡して `反例なし` になる。
   2 行の無いモデル・`未実装`・手元に無いコミット・読めない記録（ほかのモデルも続けて出す）は `確かめていない`（3）。確かめたコミットが HEAD の祖先でない（別の枝の先端——squash の形）なら中身で比べる
   （同じ中身を別のコミットで入れたら `ずれなし`、違えばずれの候補）。TLC でないモデルは `対象外`（0）。モデルが無ければ `--spec-loop` 無しで 0。
   1 パス目の指摘: SHA でない（`HEAD`）・片方だけの対応の行と、どちらの時点にも無い対応のファイルは `確かめていない`、横の枝で変えて戻してマージしたのはずれの候補、
   正本を別のディレクトリに置いて `--canon` を渡すと、出した走らせ直しの行を（`shlex` で読み、コードのモデルの置き場所だけ埋めて）そのまま走らせて `反例なし` になる。
   2 パス目の指摘: `--no-ff` のマージは数えない（1 件）・対応の形が崩れた TLC でないモデルは `対象外`・HEAD が確かめたコミットより古い・値が空のコミットは `確かめていない`。
5. **リポジトリの外で単体で動く**——本体と spec-loop の `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリの git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料の結果が期待と変わることを確かめる（壊す箇所が本体にちょうど 1 回現れることも先に見る）。
"""
from __future__ import annotations

import importlib.util
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
BODY = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "formal-sync.py"
SPEC_LOOP_SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"

FAKE_TLC = f"#!{sys.executable}\n" + r"""import os, sys
text = open(sys.argv[-1], encoding="utf-8").read()
os.makedirs("states", exist_ok=True)
print("TLC2 Version 2.19 of 08 August 2024 (偽物)")
if "FAKE:VIOLATE" in text:
    print("Error: Invariant Inv is violated."); sys.exit(12)
if "FAKE:PASS" in text:
    print("Model checking completed. No error has been found.")
    if "-coverage" in sys.argv:  # 行為ごとの回数（#1896）。本物の TLC 2.19 の行の形——`<名前 line …>: distinct:total`
        with open(__file__ + ".coverage.log", "a", encoding="utf-8") as log:
            log.write(os.getcwd() + chr(10))
        if "FAKE:NOCOVERAGE" not in text:
            import re
            blocks = 2 if "FAKE:TWOBLOCKS" in text else 1
            starts = [(m.start(), m.group(1)) for m in re.finditer(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?:\([^)]*\))?\s*==", text, re.M)]
            for b in range(blocks):
                print("The coverage statistics at 2026-12-09 16:54:50")
                for i, (at, name) in enumerate(starts):
                    body = text[at:starts[i + 1][0] if i + 1 < len(starts) else len(text)]
                    if "FAKE:HIDE" in body:
                        continue
                    dead = "FAKE:DEAD" in body or (blocks == 2 and b == 0)  # 2 つの塊なら、途中の塊は 0（終わりの塊が本当の回数）
                    live = "0:2" if "FAKE:NODISTINCT" in body else "1:2"
                    if "FAKE:OTHERMOD" in body:  # INSTANCE した別のモジュールの同じ名前の行為（起きる）
                        print(f"<{name} line 1, col 1 to line 1, col {len(name)} of module Other>: 1:2")
                    if "FAKE:OUTER" in body:  # 行為を連言に持つ分岐（`Next == (x < 2 /\ Inc) \/ Reset`）——括弧の中の位置の接尾辞つき（本物の TLC 2.19 の形）
                        line_no = text[:at].count(chr(10)) + 1
                        line = text.splitlines()[line_no - 1]
                        print(f"<{name} line {line_no}, col 1 to line {line_no}, col {len(name)} of module Counter ({line_no} {line.index('(') + 2} {line_no} {line.index(')')})>: "
                              + ("0:0" if "FAKE:BRANCHDEAD" in text else "1:2"))
                        continue
                    if "FAKE:SPLIT" in body:  # 選択肢の行為は分岐ごとに位置の接尾辞つきの見出し（本物の TLC 2.19 の形）。2 つ目の分岐は 0
                        print(f"<{name} line {i + 1}, col 1 to line {i + 1}, col {len(name)} of module Counter ({i + 1} 9 {i + 1} 23)>: {'0:0' if dead else live}")
                        print(f"<{name} line {i + 1}, col 1 to line {i + 1}, col {len(name)} of module Counter ({i + 2} 9 {i + 2} 23)>: 0:0")
                        continue
                    print(f"<{name} line {i + 1}, col 1 to line {i + 1}, col {len(name)} of module Counter>: {'0:0' if dead else live}")
                    print(f"  line {i + 1}, col 4 to line {i + 1}, col 9 of module Counter: 3")
                print("End of statistics.")
        if "FAKE:COVFAIL" in text:  # 回数の塊は出したが、回が通らなかった
            sys.exit(75)
    sys.exit(0)
print("Error: Parsing or semantic analysis failed."); sys.exit(150)
"""
# 本物の TLC 2.19（tla2tools v1.7.4）に `-workers auto -coverage 1` で走らせた出力の、行為ごとの回数の塊（#1896。Stop と引数つきの Send はガードが常に偽。
# Inl は本体が選択肢の行為で、分岐ごとに位置の接尾辞つきの見出しに分かれる——2 つ目の分岐はガードが常に偽）
REAL_COVERAGE = """The coverage statistics at 2026-12-09 16:54:50
<Init line 4, col 1 to line 4, col 4 of module M>: 2:2
  line 4, col 9 to line 4, col 28 of module M: 2
<Inc line 5, col 1 to line 5, col 3 of module M>: 3:6
  line 5, col 8 to line 5, col 12 of module M: 6
  |line 5, col 8 to line 5, col 8 of module M: 7
<Stop line 6, col 1 to line 6, col 4 of module M>: 0:0
  line 6, col 9 to line 6, col 21 of module M: 4
<Send line 7, col 1 to line 7, col 7 of module M>: 0:0
  line 7, col 12 to line 7, col 16 of module M: 8
<Inl line 8, col 1 to line 8, col 3 of module M (8 9 8 23)>: 1:3
  line 8, col 9 to line 8, col 23 of module M: 3
<Inl line 8, col 1 to line 8, col 3 of module M (8 30 8 44)>: 0:0
  line 8, col 30 to line 8, col 44 of module M: 4
<Inv line 9, col 1 to line 9, col 3 of module M>
  line 9, col 8 to line 9, col 13 of module M: 4
End of statistics.
4 states generated, 4 distinct states found, 0 states left on queue.
"""
OWNED_PREFIX = "spec-loop-formal-rerun-"  # spec-loop の check-formal-rerun.py の PREFIX（main で本物と突き合わせる）
REAL_HEADERS = [("Init", "M", None, 2, 2), ("Inc", "M", None, 3, 6), ("Stop", "M", None, 0, 0), ("Send", "M", None, 0, 0),
                ("Inl", "M", (8, 9, 8, 23), 1, 3), ("Inl", "M", (8, 30, 8, 44), 0, 0)]
CFG = "INIT Init\nNEXT Next\nINVARIANT Inv\n"
MODEL = """---- MODULE Counter ----
EXTENDS Naturals
VARIABLE x
\\* FAKE:PASS
Init == x = 0
Inc ==
  /\\ x < 2
  /\\ x' = x + 1
Reset == x' = 0
Next == Inc \\/ Reset
Inv == x <= 2
====
"""
BROKEN = "---- MODULE Broken ----\n\\* FAKE:VIOLATE\n====\n"
MAPPING = "`Inc` → `app/counter.py::inc`、`Reset` → `app/counter.py::reset`"
DIR1 = "docs/v1/spec/formal/counter"
DIR2 = "docs/v2/spec/formal/counter"


def readme(mapping: str = MAPPING, controls: str = "`Broken.tla`・`Broken.cfg`", models: str = "`Counter.tla`・`Counter.cfg`") -> str:
    rows = ["| 項目 | 記録 |", "| --- | --- |", "| 対象 | `spec/x.md:1` |", "| 検査器 | TLC 2.19 |", "| 構成の大きさ | 1 |",
            "| 結果 | 反例なし |", "| 陽性対照 | Inv を狭めた |", "| 置いた前提 | なし |", "| 前回のモデル | 無かった |",
            f"| モデルのファイル | {models} |", f"| 陽性対照のファイル | {controls} |"]
    if mapping is not None:
        commit = "未実装" if mapping == "未実装" else "abc1234"
        rows += [f"| 実装の対応 | {mapping} |", f"| 対応を確かめたコミット | {commit} |"]
    rows.append("| 残した回 | v1・2026-11-18・1 回目 |")
    return "\n".join(rows) + "\n"


def model_files(model: str = MODEL, broken: str = BROKEN, mapping: str | None = MAPPING) -> dict[str, str]:
    return {"README.md": readme(mapping), "Counter.tla": model, "Counter.cfg": CFG, "Broken.tla": broken, "Broken.cfg": CFG}


# コードのモデル（行為を書き直したもの）
VIOLATING = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "Inc ==\n  \\* FAKE:VIOLATE（上限の確かめを外した）\n  /\\ x' = x + 1\n")
# 1 パス目の反証: 行為の本文の注釈で行頭の性質の定義を隠し、行頭でない位置に弱めた定義を置く
COMMENT_TRICK = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "Inc ==\n  /\\ x' = x + 1 (*\n").replace(
    "Inv == x <= 2\n", "Inv == x <= 2\nReset == *)\n  Inv == x <= 100\n  Reset == x' = 0\n", 1)
# 性質が使う定義（Max）を持つモデル
MODEL_MAX = MODEL.replace("Inv == x <= 2", "Max == 2\nInv == x <= Max")
# 2 パス目の指摘: 字下げした弱めた性質と、====の後ろへ動かした元の性質
INDENT_TRICK = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "Inc == x' = x + 1\n  Inv == TRUE\n").replace(
    "Inv == x <= 2\n====\n", "====\nInv == x <= 2\n")
# 狭いパスの指摘: 行為の本文に字下げした弱めた Next・Inv と字下げした ==== を置き、行頭の本物の定義を後ろに残す
INDENTED_END = VIOLATING.replace("Reset == x' = 0\n", "Reset == x' = 0\n  Next == Inc \\/ Reset\n  Inv == TRUE\n  ====\n")
# N2: 行の途中の ====・後ろに文字が続く ==== で後ろの本物の定義を隠す
MID_END = VIOLATING.replace("Reset == x' = 0\n", "Reset == x' = 0\n  Next == Inc \\/ Reset\n  Inv == TRUE ====\n")
JUNK_END = VIOLATING.replace("Reset == x' = 0\n", "Reset == x' = 0\n  Next == Inc \\/ Reset\n  Inv == TRUE\n  ==== junk\n")
# EXTENDS した別のファイルの補助の定義（Bound）を性質が使うモデル
MODEL_EXT = MODEL.replace("EXTENDS Naturals", "EXTENDS Naturals, Helper").replace("Inv == x <= 2", "Inv == Bound(x)")
HELPER_TLA = "---- MODULE Helper ----\nEXTENDS Naturals\nBound(v) == v <= 2\n====\n"
# Init が使う補助の定義（Start）を持つモデル
MODEL_START = MODEL.replace("Init == x = 0", "Start == {0}\nInit == x \\in Start")
# SPECIFICATION 形の設定（Verifier 2 パス目の反証）
MODEL_SPEC = MODEL.replace("====\n", "Spec == Init /\\ [][Next]_x /\\ WF_x(Inc)\n====\n")
CFG_SPEC = "SPECIFICATION Spec\nINVARIANT Inv\n"
# 空振り（#1896）: 行為のガードを常に偽に書き直す（偽の TLC は本体で反例なし・`-coverage` で 0:0）
DEAD = MODEL.replace("  /\\ x < 2\n", "  /\\ x = 99 \\* FAKE:DEAD（ガードが常に偽）\n")
LIVE = MODEL.replace("  /\\ x < 2\n", "  /\\ x < 2 + 0\n")  # 書き直したが起きる行為
SPLIT = MODEL.replace("  /\\ x < 2\n", "  /\\ x < 2 + 0 \\* FAKE:SPLIT（選択肢の行為）\n")
NAMED = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "IncA == x < 2 /\\ x' = x + 1\nIncB == x = 99 /\\ x' = 5\nInc == IncA \\/ IncB \\* FAKE:HIDE（TLC は内側の名前で見出しを出す）\n")
NAMED_DEAD = NAMED.replace("IncA == x < 2 /\\ x' = x + 1\n", "IncA == x = 98 /\\ x' = x + 1 \\* FAKE:DEAD\n").replace("IncB == x = 99 /\\ x' = 5\n", "IncB == x = 99 /\\ x' = 5 \\* FAKE:DEAD\n")
MIXED = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "IncA == x < 2 /\\ x' = x + 1\nInc == IncA \\/ (x = 99 /\\ x' = 0) \\* FAKE:SPLIT（名前の無い分岐は 0）FAKE:DEAD\n")
OUTER = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "Inc == x' = x + 1 \\* FAKE:HIDE（TLC は連言の中の行為の見出しを出さない）\n").replace(
    "Next == Inc \\/ Reset\n", "Next == (x < 2 /\\ Inc) \\/ Reset \\* FAKE:OUTER\n")
WS = MODEL.replace("  /\\ x' = x + 1\n", "\n  /\\   x' = x + 1\n")
OTHER_MODULE = "---- MODULE Other ----\nVARIABLE y\nInc == y' = y + 1\n====\n"  # 同じ名前の行為を持つ別のモジュール（一覧の後ろに並ぶ）
MODEL_DEAD_RESET = MODEL.replace("Reset == x' = 0\n", "Reset == x' = 0 \\* FAKE:DEAD（書き直していない行為の空振り）\n")
HELPER = MODEL.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "Step(n) == n + 1\nInc ==\n  /\\ x < 2\n  /\\ x' = Step(x)\n")
# 行為を 2 段に分ける（#1895）: 途中の状態の変数 pend を足し、Inc を「読む」段と「書く」段の選択肢に書き直す。
# 書き直していない Reset には `/\ UNCHANGED pend`、Init には `/\ pend = 0` を後ろの行に足す
STAGED = MODEL.replace("VARIABLE x\n", "VARIABLE x\nVARIABLE pend\n").replace("Init == x = 0\n", "Init == x = 0\n  /\\ pend = 0\n").replace(
    "Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n",
    "IncRead == x < 2 /\\ pend = 0 /\\ pend' = x + 1 /\\ UNCHANGED x\nIncWrite == pend > 0 /\\ x' = pend /\\ pend' = 0\nInc == IncRead \\/ IncWrite\n").replace(
    "Reset == x' = 0\n", "Reset == x' = 0\n  /\\ UNCHANGED pend\n")
STAGED_RACE = STAGED.replace("Inc == IncRead \\/ IncWrite\n", "Inc == IncRead \\/ IncWrite \\* FAKE:VIOLATE（2 段の間に割り込まれる）\n")
STAGED_SPEC = STAGED.replace("====\n", "Spec == Init /\\ [][Next]_x /\\ WF_x(Inc)\n====\n")
# 1 パス目の指摘（#1895）: 入れ子の Spec（CR1-4 の a）・公平性を [] より前に書いた Spec（CR1-4 の b）・Spec が Init の前に書いた制約（CR1-2）・VIEW（CR1-3）
NESTED_SPEC = "Spec == Init /\\ [][Next]_x\nFairSpec == Spec /\\ WF_x(Inc)\n====\n"
CFG_NESTED = "SPECIFICATION FairSpec\nINVARIANT Inv\n"
EARLY_WF = "Spec == Init /\\ WF_x(Next) /\\ [][Next]_x\n====\n"
BOUND_SPEC = "Bound == x <= 5\nSpec == Init /\\ Bound /\\ [][Next]_x /\\ WF_x(Inc)\n====\n"
CFG_BOUND = "SPECIFICATION Spec\nINVARIANT Inv\nCONSTRAINT Bound\n"
VIEW_DEF = "View == x\n====\n"
CFG_VIEW = CFG + "VIEW View\n"
# 2 パス目の指摘（#1895）: Init を書き直さない行為のガードにも使う（V2-1・CR2-1）・ACTION_CONSTRAINT（CR2-2）・時相の性質（CR2-3）・CASE の [] を持つ Init（CR2-4）・空白のある公平性の添字（CR2-5）
SHARED_INIT = ("Reset == x' = 0\n", "Reset == Init /\\ x' = 0\n")
ACTION_CFG = CFG + "ACTION_CONSTRAINT Moves\n"
MOVES = "Moves == x' /= x\n====\n"
PROPERTY_CFG = CFG + "PROPERTY Live\n"
LIVENESS = "Live == <>(x = 2)\n====\n"
CASE_INIT = ("Init == x = 0\n", "Init == x = CASE 1 > 0 -> 0 [] OTHER -> 0\n")
SPACED_WF = "Spec == Init /\\ WF_<<x, x>>(Reset) /\\ [][Next]_x\n====\n"
# 狭いパスの指摘（#1895 の F1）: 複数形の見出し・変数を足さない写しの VIEW・空白のある `[] [`・名前の境界
ACTIONS_CFG = CFG + "ACTION_CONSTRAINTS Moves\n"
PROPERTIES_CFG = CFG + "PROPERTIES Live\n"
SPACED_BOX = "Spec == Init /\\ [] [Next]_x\nFairSpec == Spec /\\ WF_x(Inc)\n====\n"
NEAR_NAMES = "InitVal == 0\nReInit == 1\nUses == InitVal + ReInit\n====\n"
# 保存したモデルにある名前の宣言は、宣言を複数行に書いた保存したモデルで試す（1 行の宣言なら、それを足した宣言と読んだ時点で定義の外の行が違って 4 になり、名前の確かめの変異が見えない）
# 対応に挙げるのは Inc だけ——Reset は書き直さない行為（足した変数を変えないと後ろの行に足す）
ONLY_INC = {f"{DIR1}/README.md": readme("`Inc` → `app/counter.py::inc`")}

# 本物の TLC での陽性対照（#1895。`--tlc <TLC の呼び方>` で手元で回す）: 空きを確かめて確保する原子的な行為（Reserve）を保存したモデルにし、
# 実装が「空きを読む」→「確保を書く」に分けたコードのモデルで二重確保の反例が出ることを見る
BOOKING = """---- MODULE Booking ----
EXTENDS Naturals, FiniteSets
CONSTANTS Users
VARIABLE owners
Init == owners = {}
Reserve(u) ==
  /\\ owners = {}
  /\\ owners' = owners \\cup {u}
Release(u) ==
  /\\ u \\in owners
  /\\ owners' = owners \\ {u}
Next == \\E u \\in Users : Reserve(u) \\/ Release(u)
Inv == Cardinality(owners) <= 1
====
"""
BOOKING_CFG = "CONSTANT Users = {u1, u2}\nINIT Init\nNEXT Next\nINVARIANT Inv\n"
BOOKING_BROKEN = BOOKING.replace("MODULE Booking", "MODULE BookingBroken").replace("  /\\ owners = {}\n", "")  # 空きの確かめを外した陽性対照
BOOKING_STAGED = BOOKING.replace("VARIABLE owners\n", "VARIABLE owners\nVARIABLE seen\n").replace("Init == owners = {}\n", "Init == owners = {}\n  /\\ seen = {}\n").replace(
    "Reserve(u) ==\n  /\\ owners = {}\n  /\\ owners' = owners \\cup {u}\n",
    "ReadFree(u) ==\n  /\\ owners = {}\n  /\\ u \\notin seen\n  /\\ seen' = seen \\cup {u}\n  /\\ UNCHANGED owners\n"
    "WriteBook(u) ==\n  /\\ u \\in seen\n  /\\ owners' = owners \\cup {u}\n  /\\ seen' = seen \\ {u}\n"
    "Reserve(u) == ReadFree(u) \\/ WriteBook(u)\n").replace(
    "  /\\ owners' = owners \\ {u}\n", "  /\\ owners' = owners \\ {u}\n  /\\ UNCHANGED seen\n")
BOOKING_LOCKED = BOOKING_STAGED.replace("  /\\ u \\notin seen\n", "  /\\ seen = {}\n")  # 段の間を排他にした実装（割り込めない）
BOOKING_NO_UNCHANGED = BOOKING_STAGED.replace("  /\\ UNCHANGED seen\n", "")  # 書き直さない行為が足した変数を決めない
BOOKING_DIR = "docs/v1/spec/formal/booking"

# 計画ファイル
PLAN_HEAD = "# 計画\n\n"


def plan(*lines: str) -> str:
    return PLAN_HEAD + "".join(line + "\n" for line in lines)


# 試料: 名前 → dict
#   setup: 基準のコミットの上に重ねる {パス: 中身 | None（消す）}
#   after: base の後の変更 [(種類, パス, 中身)]——種類は commit（コミットする）・dirty（コミットしない）
#   args: 走らせる引数（{SPEC}・{BASE}・{PLAN}・{CODE} を置き換える）
#   code: 期待の終了コード・word: 出力に含む語
BASE_FILES = {"CLAUDE.md": "TLC の呼び方: {FAKE}\n", "app/counter.py": "def inc(x):\n    return x + 1\n", "app/other.py": "X = 1\n",
              **{f"{DIR1}/{k}": v for k, v in model_files().items()}}
TOUCH = [("commit", "app/counter.py", "def inc(x):\n    return x + 2\n")]
# drift（#1897）: base のコミットで対応を確かめたと書く（{BASE} は run_case が置き換える）
CONFIRM_AT_BASE = ("commit", f"{DIR1}/README.md", readme().replace("abc1234", "{BASE}"))
DRIFT_ARGS = ["drift", "--spec-loop", "{SPEC}"]
SIDE_MAPPING = "`Inc` → `app/side.py::inc`"
DIR_SECOND = "docs/v1/spec/formal/second"
DIR_ROLES = "docs/v1/spec/formal/roles"
CASES: dict[str, dict] = {
    # touched
    "touched: 触れない差分": {"after": [("commit", "app/other.py", "X = 2\n")], "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"],
                         "code": 0, "word": "触れたモデルは無い"},
    "touched: コミットで触れる": {"after": TOUCH, "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "触れたモデル: counter（app/counter.py）"},
    "touched: 未コミットで触れる": {"after": [("dirty", "app/counter.py", "def inc(x):\n    return x + 3\n")],
                            "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "触れたモデル: counter"},
    "touched: 未追跡で触れる": {"setup": {f"{DIR1}/README.md": readme("`Inc` → `app/new.py::inc`")}, "after": [("untracked", "app/new.py", "x = 1\n")],
                           "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "触れたモデル: counter（app/new.py）"},
    "touched: 対応が未実装": {"setup": {f"{DIR1}/README.md": readme("未実装")}, "after": TOUCH, "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"],
                          "code": 0, "word": "対応の無いモデル（未実装・行が無い）: counter"},
    "touched: 番号が最大の版の記録": {"setup": {f"{DIR1}/README.md": readme("未実装"), **{f"{DIR2}/{k}": v for k, v in model_files().items()}},
                              "after": TOUCH, "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "docs/v2/spec/formal/counter"},
    "touched: 対応が古い": {"setup": {"app/counter.py": None}, "after": [("commit", "app/other.py", "X = 2\n")],
                         "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "対応が古い: counter"},
    "touched: モデルが無い": {"setup": {f"{DIR1}/{k}": None for k in model_files()}, "after": TOUCH, "args": ["touched", "{BASE}"],
                          "code": 0, "word": "形式検査のモデルが無い"},
    "touched: spec-loop が無い": {"after": TOUCH, "args": ["touched", "{BASE}"], "code": 2, "word": "--spec-loop"},
    "touched: base が祖先でない": {"after": TOUCH, "args": ["touched", "{OTHER}", "--spec-loop", "{SPEC}"], "code": 2, "word": "HEAD の祖先でない"},
    "touched: 名前が ASCII でない": {"setup": {f"{DIR1}/README.md": readme("`Inc` → `app/注文.py::inc`"), "app/注文.py": "x = 1\n"},
                                 "after": [("commit", "app/注文.py", "x = 2\n")], "args": ["touched", "{BASE}", "--spec-loop", "{SPEC}"],
                                 "code": 0, "word": "触れたモデル: counter（app/注文.py）"},
    # check
    "check: 行が無い（受入基準 2）": {"after": TOUCH, "plan": plan(), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                              "code": 1, "word": "「形式検査の再検査: counter <結果>」の行が無い"},
    "check: 反例なし": {"after": TOUCH, "plan": plan("- 形式検査の再検査: counter 反例なし"), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                     "code": 0, "word": "counter（触れた対応のファイル: app/counter.py）: 反例なし"},
    "check: コードの不具合（受入基準 3）": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 反例あり（コードの不具合）"),
                                  "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "コードを直して走らせ直し"},
    "check: ずれで起票の行が無い": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 反例あり（モデルのずれ）"),
                             "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "そろっていない"},
    "check: ずれと起票の行": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 反例あり（モデルのずれ）", "正本に起票する行: ,開発（#1）,…,A,A,…,未回答,—,確認中,",
                                                  "仕様の振る舞い: 変える"),
                          "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": ""},
    "check: ずれで起票の行が空": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 反例あり（モデルのずれ）", "正本に起票する行:", "仕様の振る舞い: 変える"),
                             "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "そろっていない"},
    "check: ずれで申告が変えない": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 反例あり（モデルのずれ）", "正本に起票する行: ,開発（#1）,…", "仕様の振る舞い: 変えない"),
                               "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "そろっていない"},
    "check: 星の前置き": {"after": TOUCH, "plan": plan("* 形式検査の再検査: counter 反例なし"), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                       "code": 0, "word": ": 反例なし"},
    "check: 保存したモデルを周が変える": {"after": TOUCH + [("commit", f"{DIR1}/Counter.cfg", "INIT Init\nNEXT Next\n")],
                                  "plan": plan("形式検査の再検査: counter 反例なし"), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                                  "code": 1, "word": "保存したモデルのファイル docs/v1/spec/formal/counter/Counter.cfg を変えた"},
    "check: 記録の 2 行だけを進める": {"after": TOUCH + [("commit", f"{DIR1}/README.md", readme().replace("abc1234", "def5678"))],
                                "plan": plan("形式検査の再検査: counter 反例なし"), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                                "code": 0, "word": ": 反例なし"},
    "check: 記録のほかの行を変える": {"after": TOUCH + [("commit", f"{DIR1}/README.md", readme().replace("| 結果 | 反例なし |", "| 結果 | 反例あり（x） |"))],
                                "plan": plan("形式検査の再検査: counter 反例なし"), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                                "code": 1, "word": "のほかの行を変えた"},
    "check: 判定できなかった": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 判定できなかった"),
                            "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "緑ではない"},
    "check: 2 本": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 反例なし", "形式検査の再検査: counter 反例なし"),
                   "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "2 本ある"},
    "check: 値が違う": {"after": TOUCH, "plan": plan("形式検査の再検査: counter 確かめた"),
                     "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "どれでもない"},
    "check: フェンスの中だけ": {"after": TOUCH, "plan": plan("```text", "形式検査の再検査: counter 反例なし", "```"),
                           "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "の行が無い"},
    # 2 パス目の指摘: 対応の付け替え・モデルを消す・触れずにモデルを変える・フェンスの読み方
    "check: 対応を付け替える": {"after": TOUCH + [("commit", f"{DIR1}/README.md", readme("`Inc` → `app/other.py::inc`、`Reset` → `app/other.py::reset`"))],
                            "plan": plan(), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "「形式検査の再検査: counter <結果>」の行が無い"},
    "check: 対応の 2 行を消す": {"after": TOUCH + [("commit", f"{DIR1}/README.md", readme(None))],
                             "plan": plan(), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "「形式検査の再検査: counter <結果>」の行が無い"},
    "check: モデルを消す": {"after": TOUCH + [("commit", f"{DIR1}/{k}", None) for k in model_files()],
                         "plan": plan("形式検査の再検査: counter 反例なし"), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                         "code": 1, "word": "保存したモデル docs/v1/spec/formal/counter/README.md を消した"},
    "check: 触れずに保存したモデルを変える": {"after": [("commit", "app/other.py", "X = 2\n"), ("commit", f"{DIR1}/Counter.cfg", "INIT Init\nNEXT Next\n")],
                                     "plan": plan(), "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"],
                                     "code": 1, "word": "保存したモデルのファイル docs/v1/spec/formal/counter/Counter.cfg を変えた"},
    "check: 違う印のフェンスの中": {"after": TOUCH, "plan": plan("~~~text", "```", "形式検査の再検査: counter 反例なし", "~~~"),
                               "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "の行が無い"},
    "check: 触れていない": {"after": [("commit", "app/other.py", "X = 2\n")], "plan": plan(),
                         "args": ["check", "{PLAN}", "{BASE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "触れたモデルは無い"},
    "check: モデルが無いリポジトリ": {"setup": {f"{DIR1}/{k}": None for k in model_files()}, "after": TOUCH, "plan": plan(),
                              "args": ["check", "{PLAN}", "{BASE}"], "code": 0, "word": "何も求めない"},
    # rerun（{CODE} はコードのモデル。code_model: {名前: 中身} を保存したモデルの写しに重ねる）
    "rerun: 同じコードのモデルは反例なし": {"code_model": {}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                 "code": 0, "word": "形式検査の再検査: counter 反例なし", "coverage_runs": 0},
    "rerun: 不変条件を破る行為（受入基準 3）": {"code_model": {"Counter.tla": VIOLATING}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                    "code": 1, "word": "形式検査の再検査: counter 反例あり（コードの不具合）"},
    "rerun: 意図した変更": {"code_model": {"Counter.tla": VIOLATING}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}", "--intended"],
                         "code": 1, "word": "形式検査の再検査: counter 反例あり（モデルのずれ）"},
    "rerun: 定義を足して行為を書き直す": {"code_model": {"Counter.tla": HELPER}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                "code": 0, "word": "counter 反例なし"},
    "rerun: 設定を変える": {"code_model": {"Counter.cfg": "INIT Init\nNEXT Next\n"}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                         "code": 4, "word": "Counter.cfg が保存したモデルと違う"},
    "rerun: 性質を弱める": {"code_model": {"Counter.tla": VIOLATING.replace("Inv == x <= 2", "Inv == TRUE")},
                         "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Inv」が保存したモデルと違う"},
    "rerun: Init を変える": {"code_model": {"Counter.tla": MODEL.replace("Init == x = 0", "Init == FALSE")},
                          "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Init」が保存したモデルと違う"},
    "rerun: 陽性対照を変える": {"code_model": {"Broken.tla": "---- MODULE Broken ----\n\\* FAKE:PASS\n====\n"},
                            "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "Broken.tla が保存したモデルと違う"},
    "rerun: 定義の外の行を変える": {"code_model": {"Counter.tla": MODEL.replace("VARIABLE x", "VARIABLE x, y")},
                              "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義の外の行"},
    "rerun: 定義を消す": {"code_model": {"Counter.tla": MODEL.replace("Reset == x' = 0\n", "")},
                        "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Reset」が消えた"},
    "rerun: 記録の一覧を変える": {"code_model": {"README.md": readme(controls="`Counter.tla`・`Counter.cfg`")},
                             "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "記録の「陽性対照のファイル」が保存したモデルと違う"},
    "rerun: 注釈で性質を隠す（1 パス目の反証）": {"code_model": {"Counter.tla": COMMENT_TRICK},
                                       "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Inv」が消えた"},
    "rerun: 対応に性質を挙げて書き直す": {"setup": {f"{DIR1}/README.md": readme(MAPPING + "、`Inv` → `app/counter.py::inc`")},
                                  "code_model": {"Counter.tla": VIOLATING.replace("Inv == x <= 2", "Inv == TRUE")},
                                  "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Inv」は設定（.cfg）が名指すか"},
    "rerun: 性質が使う定義を対応に挙げて書き直す": {"setup": {f"{DIR1}/README.md": readme(MAPPING + "、`Max` → `app/counter.py::inc`"), f"{DIR1}/Counter.tla": MODEL_MAX},
                                         "code_model": {"Counter.tla": MODEL_MAX.replace("Max == 2", "Max == 100")},
                                         "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Max」は設定（.cfg）が名指すか"},
    # 2 パス目の指摘
    "rerun: 字下げと ==== の後ろで性質を差し替える": {"code_model": {"Counter.tla": INDENT_TRICK},
                                          "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Inv」が消えた"},
    "rerun: 字下げした ==== で後ろの本物の定義を隠す（狭いパスの指摘）": {"code_model": {"Counter.tla": INDENTED_END}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                                  "code": 4, "word": "より後ろが保存したモデルと違う"},
    "rerun: 行の途中の ==== で後ろの本物の定義を隠す（N2）": {"code_model": {"Counter.tla": MID_END}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                              "code": 4, "word": "より後ろが保存したモデルと違う"},
    "rerun: 後ろに文字が続く ==== で後ろの本物の定義を隠す（N2）": {"code_model": {"Counter.tla": JUNK_END}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                                   "code": 4, "word": "より後ろが保存したモデルと違う"},
    "rerun: タブで字下げした ====": {"code_model": {"Counter.tla": INDENTED_END.replace("  ====", "\t====")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                 "code": 4, "word": "より後ろが保存したモデルと違う"},
    "rerun: 行末に空白のある長い ====": {"code_model": {"Counter.tla": INDENTED_END.replace("  ====\n", "  =========  \n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                    "code": 4, "word": "より後ろが保存したモデルと違う"},
    "rerun: CRLF の字下げした ====": {"code_model": {"Counter.tla": INDENTED_END.replace("\n", "\r\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                  "code": 4, "word": "判定できなかった"},
    "rerun: 注釈の中の ==== は終わりと読まない": {"code_model": {"Counter.tla": MODEL.replace("Reset == x' = 0\n", "Reset == x' = 0 (* ==== *)\n  \\* ==== もここは注釈\n")},
                                         "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: ==== の後ろを変える": {"code_model": {"Counter.tla": MODEL + "Inv == TRUE\n"},
                               "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "より後ろが保存したモデルと違う"},
    "rerun: EXTENDS した補助の定義を対応に挙げて書き直す": {
        "setup": {f"{DIR1}/README.md": readme(MAPPING + "、`Bound` → `app/counter.py::inc`", models="`Counter.tla`・`Counter.cfg`・`Helper.tla`"),
                  f"{DIR1}/Counter.tla": MODEL_EXT, f"{DIR1}/Helper.tla": HELPER_TLA},
        "code_model": {"Helper.tla": HELPER_TLA.replace("Bound(v) == v <= 2", "Bound(v) == TRUE")},
        "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Bound」は設定（.cfg）が名指すか"},
    "rerun: Init が使う補助の定義を対応に挙げて書き直す": {
        "setup": {f"{DIR1}/README.md": readme(MAPPING + "、`Start` → `app/counter.py::inc`"), f"{DIR1}/Counter.tla": MODEL_START},
        "code_model": {"Counter.tla": MODEL_START.replace("Start == {0}", "Start == {}")},
        "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Start」は設定（.cfg）が名指すか"},
    "rerun: SPECIFICATION 形で Next を対応に挙げて書き直す": {
        "setup": {f"{DIR1}/README.md": readme(MAPPING + "、`Next` → `app/counter.py::step`"), f"{DIR1}/Counter.tla": MODEL_SPEC, f"{DIR1}/Counter.cfg": CFG_SPEC},
        "code_model": {"Counter.tla": MODEL_SPEC.replace("Next == Inc \\/ Reset", "Next == UNCHANGED x")},
        "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "定義「Next」は設定（.cfg）が名指すか"},
    "rerun: SPECIFICATION 形で公平性の行為を書き直す": {
        "setup": {f"{DIR1}/Counter.tla": MODEL_SPEC, f"{DIR1}/Counter.cfg": CFG_SPEC},
        "code_model": {"Counter.tla": MODEL_SPEC.replace("Inc ==\n  /\\ x < 2\n  /\\ x' = x + 1\n", "Step(n) == n + 1\nInc ==\n  /\\ x < 2\n  /\\ x' = Step(x)\n")},
        "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: 変数を足して行為を 2 段に分ける（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: 2 段に分けたコードのモデルの反例（#1895 の受入基準 3）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED_RACE}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 1, "word": "counter 反例あり（コードの不具合）"},
    "rerun: SPECIFICATION 形で変数を足して 2 段に分ける（#1895）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL_SPEC, f"{DIR1}/Counter.cfg": CFG_SPEC},
        "code_model": {"Counter.tla": STAGED_SPEC}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: 足した変数で性質を狭める（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("Inv == x <= 2\n", "Inv == x <= 2\n  /\\ pend = 0\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "性質・制約などが使う定義"},
    "rerun: 足した変数の初めの値を 2 つ決める（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "  /\\ pend = 0\n  /\\ pend = 1\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "ちょうど 1 回決めていない（2 回"},
    "rerun: 足した変数の初めの値を決めない（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "ちょうど 1 回決めていない（0 回"},
    "rerun: Init に足した変数でない行を足す（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "  /\\ pend = 0\n  /\\ x = 5\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "の左辺が足した変数でない"},
    "rerun: Init に初めの値でない形を足す（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "  /\\ pend \\in {}\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "足してよい形でない"},
    "rerun: 初めの値に足した変数を使う（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "  /\\ pend = pend + 1\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "右辺がプライムか足した変数を使う"},
    "rerun: 初めの値の行に保存したモデルの変数の条件を連言で足す（#1895 の V1-1）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "  /\\ pend = 0 /\\ x = 0\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "論理の結合子"},
    "rerun: 入れ子の Spec で変数を足して 2 段に分ける（#1895 の CR1-4）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", NESTED_SPEC), f"{DIR1}/Counter.cfg": CFG_NESTED},
        "code_model": {"Counter.tla": STAGED.replace("====\n", NESTED_SPEC)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: 公平性を [] より前に書いた Spec で変数を足して 2 段に分ける（#1895 の CR1-4）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", EARLY_WF), f"{DIR1}/Counter.cfg": CFG_SPEC},
        "code_model": {"Counter.tla": STAGED.replace("====\n", EARLY_WF)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: Spec が Init の前に書いた制約に初めの値を足す（#1895 の CR1-2）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", BOUND_SPEC), f"{DIR1}/Counter.cfg": CFG_BOUND},
        "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "", 1).replace("====\n", BOUND_SPEC.replace("Bound == x <= 5\n", "Bound == x <= 5\n  /\\ pend = 0\n"))}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "性質・制約などが使う定義"},
    "rerun: Init の前に制約を書いた Spec で変数を足して 2 段に分ける（#1895 の CR1-2）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", BOUND_SPEC), f"{DIR1}/Counter.cfg": CFG_BOUND},
        "code_model": {"Counter.tla": STAGED.replace("====\n", BOUND_SPEC)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: VIEW を名指す設定で変数を足す（#1895 の CR1-3）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", VIEW_DEF), f"{DIR1}/Counter.cfg": CFG_VIEW},
        "code_model": {"Counter.tla": STAGED.replace("====\n", VIEW_DEF)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "VIEW を名指す"},
    "rerun: 初めの値にプライムを使う（#1895 の CR1-5）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ pend = 0\n", "  /\\ pend = x'\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "右辺がプライムか足した変数を使う"},
    "rerun: 同じ名前を 2 度宣言する（#1895 の CR1-5）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("VARIABLE pend\n", "VARIABLE pend, pend\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "定義の外の行"},
    "rerun: Init を書き直さない行為のガードにも使う（#1895 の V2-1）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace(*SHARED_INIT)},
        "code_model": {"Counter.tla": STAGED.replace("Reset == x' = 0\n", "Reset == Init /\\ x' = 0\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "ちょうど 1 回決めていない（0 回"},
    "rerun: ACTION_CONSTRAINT を名指す設定で変数を足す（#1895 の CR2-2）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", MOVES), f"{DIR1}/Counter.cfg": ACTION_CFG},
        "code_model": {"Counter.tla": STAGED.replace("====\n", MOVES)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "ACTION_CONSTRAINT を名指す"},
    "rerun: 時相の性質を名指す設定で変数を足す（#1895 の CR2-3）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", LIVENESS), f"{DIR1}/Counter.cfg": PROPERTY_CFG},
        "code_model": {"Counter.tla": STAGED.replace("====\n", LIVENESS)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "PROPERTY を名指す"},
    "rerun: CASE の [] を持つ Init の SPECIFICATION 形で変数を足す（#1895 の CR2-4）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL_SPEC.replace(*CASE_INIT), f"{DIR1}/Counter.cfg": CFG_SPEC},
        "code_model": {"Counter.tla": STAGED_SPEC.replace("Init == x = 0\n", CASE_INIT[1])}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: 公平性の添字に空白のある Spec で変数を足す（#1895 の CR2-5）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", SPACED_WF), f"{DIR1}/Counter.cfg": CFG_SPEC},
        "code_model": {"Counter.tla": STAGED.replace("====\n", SPACED_WF)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: ACTION_CONSTRAINTS（複数形）を名指す設定で変数を足す（#1895 の F1）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", MOVES), f"{DIR1}/Counter.cfg": ACTIONS_CFG},
        "code_model": {"Counter.tla": STAGED.replace("====\n", MOVES)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "ACTION_CONSTRAINTS を名指す"},
    "rerun: PROPERTIES（複数形）を名指す設定で変数を足す（#1895 の F1）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", LIVENESS), f"{DIR1}/Counter.cfg": PROPERTIES_CFG},
        "code_model": {"Counter.tla": STAGED.replace("====\n", LIVENESS)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "PROPERTIES を名指す"},
    "rerun: VIEW を名指す設定で変数を足さずに行為を書き直す（#1895 の F1）": {"setup": {f"{DIR1}/Counter.tla": MODEL.replace("====\n", VIEW_DEF), f"{DIR1}/Counter.cfg": CFG_VIEW},
        "code_model": {"Counter.tla": LIVE.replace("====\n", VIEW_DEF)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: [] と [ の間に空白のある入れ子の Spec で変数を足す（#1895 の F1）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", SPACED_BOX), f"{DIR1}/Counter.cfg": CFG_NESTED},
        "code_model": {"Counter.tla": STAGED.replace("====\n", SPACED_BOX)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: Init を名前の一部に持つ定義を使うモデルで変数を足す（#1895 の F1）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("====\n", NEAR_NAMES)},
        "code_model": {"Counter.tla": STAGED.replace("====\n", NEAR_NAMES)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし"},
    "rerun: 書き直していない行為に足した変数のガードを足す（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ UNCHANGED pend\n", "  /\\ pend = 0\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "足してよい形でない"},
    "rerun: 書き直していない行為に保存したモデルの変数の UNCHANGED を足す（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("  /\\ UNCHANGED pend\n", "  /\\ UNCHANGED <<pend, x>>\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "足した変数でない名前を UNCHANGED にする"},
    "rerun: 対応の行為を使う定義に UNCHANGED を足す（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("Next == Inc \\/ Reset\n", "Next == Inc \\/ Reset\n  /\\ UNCHANGED pend\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "対応の行為（Inc）を使う定義には UNCHANGED を足せない"},
    "rerun: Init が使う補助の定義に足す（#1895）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL_START},
        "code_model": {"Counter.tla": MODEL_START.replace("VARIABLE x\n", "VARIABLE x\nVARIABLE pend\n").replace("Start == {0}\n", "Start == {0}\n  /\\ pend = 0\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "Init が使う補助の定義には"},
    "rerun: 保存したモデルにある名前を変数として足す（#1895）": {"setup": {**ONLY_INC, f"{DIR1}/Counter.tla": MODEL.replace("VARIABLE x\n", "VARIABLES\n  x\n")},
        "code_model": {"Counter.tla": STAGED.replace("VARIABLE x\n", "VARIABLES\n  x\n").replace("VARIABLE pend\n", "VARIABLE pend\nVARIABLE x\n").replace("  /\\ pend = 0\n", "  /\\ pend = 0\n  /\\ x = 0\n", 1)}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "定義の外の行"},
    "rerun: 足した宣言の行を保存したモデルの行に混ぜる（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": STAGED.replace("VARIABLE x\nVARIABLE pend\n", "VARIABLE x, pend\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "定義の外の行"},
    "rerun: 変数を足さずに行に連言を足す（#1895）": {"setup": ONLY_INC, "code_model": {"Counter.tla": MODEL.replace("Reset == x' = 0\n", "Reset == x' = 0\n  /\\ UNCHANGED x\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
        "code": 4, "word": "足した変数が無い"},
    "rerun: 番号が最大の版でない記録を渡す": {"setup": {**{f"{DIR2}/{k}": v for k, v in model_files().items()}}, "code_model": {},
                                    "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 2, "word": "番号が最大の版）でない"},
    "rerun: 保存したモデルが反例を出す": {"setup": {f"{DIR1}/Counter.tla": MODEL.replace("FAKE:PASS", "FAKE:VIOLATE")}, "code_model": {},
                                "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "比べる基準が壊れている"},
    "rerun: 保存したモデルが空振り": {"setup": {f"{DIR1}/Broken.tla": "---- MODULE Broken ----\n\\* FAKE:PASS\n====\n"}, "code_model": {},
                               "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "空振りの疑い"},
    # 空振り（#1896）
    "rerun: ガードが常に偽の行為（空振り。#1896 の陽性対照）": {"code_model": {"Counter.tla": DEAD}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                                     "code": 4, "word": "空振り: 書き直した行為「Inc」が、コードのモデルの到達できる状態で 1 回も起きない（-coverage 1 で 0。保存したモデルでは 2 回）", "coverage_runs": 2},
    "rerun: 書き直した行為が起きる": {"code_model": {"Counter.tla": LIVE}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                              "code": 0, "word": "空振りでない: 書き直した行為「Inc」が 2 回起きた", "coverage_runs": 1},
    "rerun: 書き直した行為の見出しが無い": {"code_model": {"Counter.tla": LIVE.replace("  /\\ x < 2 + 0\n", "  /\\ x < 2 + 0 \\* FAKE:HIDE\n")},
                                   "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "書き直した行為「Inc」の起きた回数が -coverage 1 の出力に無い"},
    "rerun: 行為ごとの回数の塊が無い": {"code_model": {"Counter.tla": LIVE.replace("\\* FAKE:PASS", "\\* FAKE:PASS FAKE:NOCOVERAGE")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                 "code": 4, "word": "空振りを確かめられない: 本体 Counter.tla"},
    "rerun: 回数の回が通らない": {"code_model": {"Counter.tla": LIVE.replace("\\* FAKE:PASS", "\\* FAKE:PASS FAKE:COVFAIL")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                            "code": 4, "word": "空振りを確かめられない: 本体 Counter.tla"},
    "rerun: 終わりの塊の回数を読む": {"code_model": {"Counter.tla": LIVE.replace("\\* FAKE:PASS", "\\* FAKE:PASS FAKE:TWOBLOCKS")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                "code": 0, "word": "空振りでない: 書き直した行為「Inc」が 2 回起きた"},
    "rerun: 選択肢の行為は分岐ごとの見出しを足す": {"code_model": {"Counter.tla": SPLIT}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                       "code": 0, "word": "空振りでない: 書き直した行為「Inc」が 2 回起きた（-coverage 1）\n", "coverage_runs": 1},
    "rerun: 名前つきの行為の選択肢は内側の行為を足す": {"code_model": {"Counter.tla": NAMED}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                          "code": 0, "word": "空振りでない: 書き直した行為「Inc」が 4 回起きた（-coverage 1・内側の行為 IncA・IncB を足した）", "coverage_runs": 1},
    "rerun: 内側の行為が全部 0 回なら空振り": {"code_model": {"Counter.tla": NAMED_DEAD}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                    "code": 4, "word": "空振り: 書き直した行為「Inc」が、コードのモデルの到達できる状態で 1 回も起きない（-coverage 1 で 0・内側の行為 IncA・IncB を足した。保存したモデルでは 2 回）"},
    "rerun: 新しい状態を作らない行為には注記": {"code_model": {"Counter.tla": LIVE.replace("  /\\ x < 2 + 0\n", "  /\\ x < 2 + 0 \\* FAKE:NODISTINCT\n")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                    "code": 0, "word": "——ただし新しい状態を 1 つも作らない"},
    "rerun: 内側の行為と名前の無い分岐を両方持つ（2 パス目の CR2-1）": {"code_model": {"Counter.tla": MIXED}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                                         "code": 0, "word": "空振りでない: 書き直した行為「Inc」が 2 回起きた（-coverage 1・内側の行為 IncA を足した）"},
    "rerun: 行為を連言に持つ分岐で数える（2 パス目の V2-1）": {"setup": {f"{DIR1}/Counter.tla": OUTER}, "code_model": {"Counter.tla": OUTER.replace("Inc == x' = x + 1 ", "Inc == x' = x + 1 + 0 ")},
                                                   "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "空振りでない: 書き直した行為「Inc」が 2 回起きた（-coverage 1・行為を連言に持つ分岐 Next の見出し）"},
    "rerun: 行為を連言に持つ分岐が 0 回なら空振り": {"setup": {f"{DIR1}/Counter.tla": OUTER},
                                         "code_model": {"Counter.tla": OUTER.replace("Inc == x' = x + 1 ", "Inc == FALSE /\\ x' = x + 1 \\* FAKE:BRANCHDEAD ")},
                                         "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "空振り: 書き直した行為「Inc」が、コードのモデルの到達できる状態で 1 回も起きない（-coverage 1 で 0・行為を連言に持つ分岐 Next の見出し。保存したモデルでは 2 回）"},
    "rerun: 保存したモデルでも起きない行為（2 パス目の CR2-4）": {"setup": {f"{DIR1}/Counter.tla": MODEL_DEAD_RESET},
                                                    "code_model": {"Counter.tla": MODEL_DEAD_RESET.replace("Reset == x' = 0 ", "Reset == x' = 0 + 0 ")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                                    "code": 4, "word": "空振りを確かめられない: 書き直した行為「Reset」は保存したモデルでも 1 回も起きない", "coverage_runs": 2},
    "rerun: 空白と空行だけの違いは書き直しに数えない": {"code_model": {"Counter.tla": WS}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "counter 反例なし", "coverage_runs": 0},
    "rerun: 別のモジュールの同じ名前の見出しを数えない": {"code_model": {"Counter.tla": DEAD.replace("FAKE:DEAD（ガードが常に偽）", "FAKE:DEAD FAKE:OTHERMOD")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                           "code": 4, "word": "空振り: 書き直した行為「Inc」が"},
    "rerun: 同じ名前の行為を別のモジュールも定義する（狭いパスの R1）": {"setup": {f"{DIR1}/README.md": readme(models="`Counter.tla`・`Counter.cfg`・`Other.tla`"),
                                                                 f"{DIR1}/Other.tla": OTHER_MODULE},
                                                       "code_model": {"Counter.tla": DEAD.replace("FAKE:DEAD（ガードが常に偽）", "FAKE:DEAD FAKE:OTHERMOD")}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                                       "code": 4, "word": "空振り: 書き直した行為「Inc」が"},
    "rerun: 書き直していない行為の空振りは見ない": {"setup": {f"{DIR1}/Counter.tla": MODEL_DEAD_RESET}, "code_model": {"Counter.tla": MODEL_DEAD_RESET.replace("  /\\ x < 2\n", "  /\\ x < 2 + 0\n")},
                                         "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 0, "word": "空振りでない: 書き直した行為「Inc」", "coverage_runs": 1},
    "rerun: 写したままには回数の回を走らせない": {"setup": {f"{DIR1}/Counter.tla": MODEL_DEAD_RESET}, "code_model": {}, "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"],
                                        "code": 0, "word": "counter 反例なし", "coverage_runs": 0},
    "rerun: 呼び方の行が無い": {"setup": {"CLAUDE.md": "# 正本\n"}, "code_model": {},
                            "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 4, "word": "counter 判定できなかった"},
    "rerun: 対応の無いモデル": {"setup": {f"{DIR1}/README.md": readme("未実装")}, "code_model": {},
                            "args": ["rerun", DIR1, "--code-model", "{CODE}", "--spec-loop", "{SPEC}"], "code": 2, "word": "実装の対応が無い"},
    # drift（#1897）——対応を確かめたコミットから HEAD までのずれ。周の差分（{BASE}）は渡さない
    "drift: 周を通らないコミットで対応の関数を変える（受入基準 4）": {"after": [CONFIRM_AT_BASE, ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")],
                                                   "args": DRIFT_ARGS, "code": 3, "word": "ずれの候補: counter——対応を確かめたコミット",
                                                   "also": ["1 件: ", "（変わったファイル: app/counter.py）", "走らせ直す: python3 ", "見直すモデル: 1 件（ずれの候補 1・確かめていない 0）"]},
    "drift: 確かめた後に対応のファイルを変えていない": {"after": [CONFIRM_AT_BASE, ("commit", "app/other.py", "X = 2\n")], "args": DRIFT_ARGS,
                                        "code": 0, "word": "ずれなし: counter——対応を確かめたコミット", "also": ["見直すモデル: 0 件"]},
    "drift: 変えて戻した": {"after": [CONFIRM_AT_BASE, ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n"), ("commit", "app/counter.py", BASE_FILES["app/counter.py"])],
                         "args": DRIFT_ARGS, "code": 3, "word": "2 件（中身は同じ——変えて戻した）"},
    "drift: 一覧の対象を rerun で確かめる（受入基準 2）": {"after": [CONFIRM_AT_BASE, ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")],
                                           "args": DRIFT_ARGS, "then_rerun": True, "code": 0, "word": "形式検査の再検査: counter 反例なし", "also": ["[drift=3]"]},
    "drift: 2 行の無いモデル（受入基準 3）": {"setup": {f"{DIR1}/README.md": readme(None)}, "args": DRIFT_ARGS, "code": 3,
                                 "word": "確かめていない: counter——記録に「実装の対応」「対応を確かめたコミット」の行が無い"},
    "drift: 対応が未実装（受入基準 3）": {"setup": {f"{DIR1}/README.md": readme("未実装")}, "args": DRIFT_ARGS, "code": 3,
                                "word": "確かめていない: counter——対応が「未実装」のまま"},
    "drift: 確かめたコミットが手元に無い": {"args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——対応を確かめたコミット abc1234 が手元のリポジトリに無い"},
    "drift: 祖先でない確かめたコミットで中身が違う": {"after": [("commit", f"{DIR1}/README.md", readme().replace("abc1234", "{OTHER}")), ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")],
                                       "args": DRIFT_ARGS, "code": 3, "word": "は HEAD の祖先でない（squash で入ったなど）——中身で比べて、対応のファイルが違う: app/counter.py"},
    # squash の形: 別の枝（other）の先端で確かめ、同じ中身を main に別のコミットで入れた
    "drift: squash で入った確かめたコミット": {"after": [("commit", f"{DIR1}/README.md", readme(SIDE_MAPPING).replace("abc1234", "{OTHER}")), ("commit", "app/side.py", "S = 1\n")],
                                  "args": DRIFT_ARGS, "code": 0, "word": "は HEAD の祖先でない——中身で比べて、対応のファイル（app/side.py）は同じ"},
    "drift: 記録が読めないモデルがあっても続ける": {"setup": {f"{DIR1}/README.md": readme("`Inc` → app/counter.py"), **{f"{DIR_SECOND}/{k}": v for k, v in model_files().items()}},
                                     "args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——記録が読めない",
                                     "also": ["確かめていない: second——", "見直すモデル: 2 件（ずれの候補 0・確かめていない 2）"]},
    "drift: TLC でないモデル": {"setup": {**{f"{DIR1}/{k}": None for k in model_files()}, f"{DIR_ROLES}/README.md": readme(None, controls="`Broken.als`", models="`Roles.als`"),
                                       f"{DIR_ROLES}/Roles.als": "sig User {}\n", f"{DIR_ROLES}/Broken.als": "sig User {}\n"},
                             "args": DRIFT_ARGS, "code": 0, "word": "対象外: roles——本体に TLC のモデル", "also": ["見直すモデル: 0 件"]},
    # 1 パス目の指摘（#1897）
    "drift: SHA でない確かめたコミット": {"after": [("commit", f"{DIR1}/README.md", readme().replace("abc1234", "HEAD")), ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")],
                                 "args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——記録の対応の形が違う"},
    "drift: 対応の行の片方だけ": {"after": [("commit", f"{DIR1}/README.md", "".join(l for l in readme().splitlines(True) if "対応を確かめたコミット" not in l)), ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")],
                             "args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——記録の対応の形が違う"},
    "drift: 横の枝で変えて戻してマージした": {"after": [CONFIRM_AT_BASE, ("git", "", "checkout -q -b side2"), ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n"),
                                            ("commit", "app/counter.py", BASE_FILES["app/counter.py"]), ("git", "", "checkout -q main"),
                                            ("commit", "app/other.py", "X = 2\n"), ("git", "", "merge -q --no-ff side2 -m merge")],
                                  "args": DRIFT_ARGS, "code": 3, "word": "2 件（中身は同じ——変えて戻した）"},
    "drift: 対応のファイルがどちらの時点にも無い": {"after": [("commit", f"{DIR1}/README.md", readme("`Inc` → `app/countr.py::inc`").replace("abc1234", "{BASE}")), ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")],
                                       "args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——対応のファイル（app/countr.py）が HEAD にも確かめたコミットにも無い"},
    "drift: 別のディレクトリの正本で rerun まで通す": {"after": [CONFIRM_AT_BASE, ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n")], "canon": True,
                                        "args": DRIFT_ARGS + ["--canon", "{CANON}"], "then_rerun": True, "code": 0,
                                        "word": "形式検査の再検査: counter 反例なし", "also": ["[drift=3]", " --canon "]},
    # 2 パス目の指摘（#1897）
    "drift: 横の枝の変更を --no-ff でマージしても 1 件": {"after": [CONFIRM_AT_BASE, ("git", "", "checkout -q -b f2"), ("commit", "app/counter.py", "def inc(x):\n    return x + 9\n"), ("git", "", "checkout -q main"),
                                                 ("commit", "app/other.py", "X = 2\n"), ("git", "", "merge -q --no-ff f2 -m merge")],
                                       "args": DRIFT_ARGS, "code": 3, "word": "対応のファイルを変えたコミットが 1 件: "},
    "drift: 対応の形が崩れた TLC でないモデル": {"setup": {**{f"{DIR1}/{k}": None for k in model_files()},
                                                 f"{DIR_ROLES}/README.md": readme("`Inc` → app/x.py", controls="`Broken.als`", models="`Roles.als`"),
                                                 f"{DIR_ROLES}/Roles.als": "sig User {}\n", f"{DIR_ROLES}/Broken.als": "sig User {}\n"},
                                       "args": DRIFT_ARGS, "code": 0, "word": "対象外: roles——", "also": ["見直すモデル: 0 件"]},
    "drift: HEAD が確かめたコミットより古い": {"after": [("dirty", f"{DIR1}/README.md", readme(SIDE_MAPPING).replace("abc1234", "{OTHER}"))],
                                    "args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——HEAD が対応を確かめたコミット"},
    "drift: 確かめたコミットの値が空": {"after": [("commit", f"{DIR1}/README.md", readme().replace("| 対応を確かめたコミット | abc1234 |", "| 対応を確かめたコミット |  |"))],
                                "args": DRIFT_ARGS, "code": 3, "word": "確かめていない: counter——記録の「実装の対応」か「対応を確かめたコミット」の値が空"},
    "drift: モデルが無い": {"setup": {f"{DIR1}/{k}": None for k in model_files()}, "args": ["drift"], "code": 0, "word": "見直すものは無い"},
    "drift: spec-loop が無い": {"args": ["drift"], "code": 2, "word": "--spec-loop"},
}

# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    # drift（#1897）——docstring の「守る」の drift の行ごと
    ("drift: 確かめた後のコミットを数えない", 'f"{full}..HEAD", "--", *specs', 'f"HEAD..{full}", "--", *specs', "drift: 周を通らないコミットで対応の関数を変える（受入基準 4）"),
    ("drift: 見直すものがあっても 0", "    return (3 if total else 0), lines\n", "    return 0, lines\n", "drift: 周を通らないコミットで対応の関数を変える（受入基準 4）"),
    ("drift: 確かめる前のコミットも数える", 'f"{full}..HEAD", "--", *specs', '"HEAD", "--", *specs', "drift: 確かめた後に対応のファイルを変えていない"),
    ("drift: 対応のほかのファイルも数える", '"--format=%h %s", f"{full}..HEAD", "--", *specs)', '"--format=%h %s", f"{full}..HEAD")', "drift: 確かめた後に対応のファイルを変えていない"),
    ("drift: 2 行の無いモデルを外す", 'kind, detail = UNVERIFIED, f"記録に「', 'kind, detail = ALIGNED, f"記録に「', "drift: 2 行の無いモデル（受入基準 3）"),
    ("drift: 未実装を外す", 'kind, detail = UNVERIFIED, f"対応が「', 'kind, detail = ALIGNED, f"対応が「', "drift: 対応が未実装（受入基準 3）"),
    ("drift: 祖先でなくてもコミットをたどる", '    if subprocess.run(["git", "merge-base", "--is-ancestor", full, "HEAD"], capture_output=True).returncode != 0:\n        # squash',
     "    if False:\n        # squash", "drift: squash で入った確かめたコミット"),
    ("drift: 祖先でなければ中身を見ずにずれなし", "        if differ:\n            return DRIFT, f\"対応を確かめたコミット {commit} は HEAD の祖先でない", "        if False:\n            return DRIFT, f\"対応を確かめたコミット {commit} は HEAD の祖先でない",
     "drift: 祖先でない確かめたコミットで中身が違う"),
    ("drift: 手元に無いコミットをずれなしと読む", 'return UNVERIFIED, f"対応を確かめたコミット {commit} が手元', 'return ALIGNED, f"対応を確かめたコミット {commit} が手元', "drift: 確かめたコミットが手元に無い"),
    ("drift: 記録が読めないと止める", "        except Unjudged as e:  # 1 つの記録", "        except KeyError as e:  # 1 つの記録", "drift: 記録が読めないモデルがあっても続ける"),
    ("drift: TLC でないモデルも見直すに数える", "            if not module.tlc_bodies(found)[0]:  #", "            if False:  #", "drift: TLC でないモデル"),
    ("drift: SHA でないコミットを起点にする", '            if problems:\n                kind, detail = UNVERIFIED, f"記録の対応の形が違う', '            if False:\n                kind, detail = UNVERIFIED, f"記録の対応の形が違う',
     "drift: SHA でない確かめたコミット"),
    ("drift: 横の枝をたどらない", '"--full-history", ', '', "drift: 横の枝で変えて戻してマージした"),
    ("drift: どちらの時点にも無いファイルをずれなし", "    if not commits and absent:\n", "    if False:\n", "drift: 対応のファイルがどちらの時点にも無い"),
    ("drift: マージのコミットも数える", '"--no-merges", ', '', "drift: 横の枝の変更を --no-ff でマージしても 1 件"),
    ("drift: TLC でないモデルの対応の行を先に読む", "            if not module.tlc_bodies(found)[0]:  # 対応の行を読む前に",
     "            entries = mapping(module, directory, found)\n            if not module.tlc_bodies(found)[0]:  # 対応の行を読む前に", "drift: 対応の形が崩れた TLC でないモデル"),
    ("drift: HEAD が古くてもずれと呼ぶ", '    if full != git("rev-parse", "HEAD").strip() and', '    if False and', "drift: HEAD が確かめたコミットより古い"),
    ("drift: 空の値をコミットとして引く", "            elif not found.get(SYNC_ITEMS[0]) or not commit:\n", "            elif False:\n", "drift: 確かめたコミットの値が空"),
    ("drift: 走らせ直しの行に正本を書かない", 'extra = f" --canon {shlex.quote(str(canon))}" if canon else ""', 'extra = ""', "drift: 別のディレクトリの正本で rerun まで通す"),
    ("未追跡を数えない", '    names += git("ls-files", "--others", "--exclude-standard", "-z").split("\\0")\n', "", "touched: 未追跡で触れる"),
    ("3 点の差分にする", 'names = git("diff", "--name-only", "--no-renames", "-z", base).split("\\0")',
     'names = git("diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD").split("\\0")', "touched: 未コミットで触れる"),
    ("最小の版を読む", "if target.name not in found or found[target.name][0] < number:", "if target.name not in found:", "touched: 番号が最大の版の記録"),
    ("祖先を確かめない", '    if subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], capture_output=True).returncode != 0:\n',
     "    if False:\n", "touched: base が祖先でない"),
    ("行が無いのを通す", '            problems.append(f"{where}: 計画に「{LINE_KEY} {name} <結果>」', '            lines.append(f"{where}: 計画に「{LINE_KEY} {name} <結果>」',
     "check: 行が無い（受入基準 2）"),
    ("コードの不具合を通す", "        elif results[0] == CODE_BUG:\n", "        elif False:\n", "check: コードの不具合（受入基準 3）"),
    ("ずれに起票の行を求めない", "        elif results[0] == MODEL_DRIFT and not writeback:\n", "        elif False:\n", "check: ずれで起票の行が無い"),
    ("2 本を通す", "        elif len(results) > 1:\n", "        elif False:\n", "check: 2 本"),
    ("値を見ない", "        elif results[0] not in RESULTS:\n", "        elif False:\n", "check: 値が違う"),
    ("フェンスの中も数える", "        if fence is not None:\n            continue\n", "", "check: フェンスの中だけ"),
    ("反例を既定でずれにする", "                result = MODEL_DRIFT if intended else CODE_BUG\n", "                result = MODEL_DRIFT\n",
     "rerun: 不変条件を破る行為（受入基準 3）"),
    ("反例を反例なしと読む", "            if code_verdict == module.PASS:\n", "            if code_verdict != module.UNKNOWN:\n", "rerun: 不変条件を破る行為（受入基準 3）"),
    ("弱めたのを見ない", "    if problems:\n        lines += [f\"弱めた違い:", "    if False:\n        lines += [f\"弱めた違い:", "rerun: 性質を弱める"),
    ("行為でない定義の書き直しを通す", "            elif definition not in actions and code_defs[definition] != body:\n", "            elif False:\n", "rerun: Init を変える"),
    ("行為の書き直しも止める", "            elif definition not in actions and code_defs[definition] != body:\n",
     "            elif code_defs[definition] != body:\n", "rerun: 不変条件を破る行為（受入基準 3）"),
    ("設定と陽性対照のバイトを見ない", "            if a.read_bytes() != b.read_bytes():\n", "            if False:\n", "rerun: 陽性対照を変える"),
    ("定義の外の行を見ない", "        if saved_others != code_others:\n", "        if False:\n", "rerun: 定義の外の行を変える"),
    ("消えた定義を通す", "            if definition not in code_defs:\n                problems.append", "            if False:\n                problems.append",
     "rerun: 定義を消す"),
    ("記録の一覧を比べない", "        if code_records.get(item) != saved_records.get(item):\n", "        if False:\n", "rerun: 記録の一覧を変える"),
    ("保存したモデルを確かめない", "        if saved_verdict != module.PASS:\n", "        if False:\n", "rerun: 保存したモデルが反例を出す"),
    # 1 パス目の指摘対応
    ("注釈を除かない", 'code_head, code_tail = module_end(module.baseline.strip_comments(b.read_text(encoding="utf-8")))',
     'code_head, code_tail = module_end(b.read_text(encoding="utf-8"))', "rerun: 注釈で性質を隠す（1 パス目の反証）"),
    ("設定が名指す行為の書き直しを通す", "    protected = roots | closure(everything, roots - steps) | closure(everything, steps | spec_direct, stop=actions)  #",
     "    protected = set()  #", "rerun: 対応に性質を挙げて書き直す"),
    ("性質が使う定義をたどらない", "    protected = roots | closure(everything, roots - steps) | closure(everything, steps | spec_direct, stop=actions)  #",
     "    protected = roots  #", "rerun: 性質が使う定義を対応に挙げて書き直す"),
    ("Spec が直に使う定義を守らない", "    spec_direct = {n for spec in specs if spec in everything", "    spec_direct = {n for spec in set() if spec in everything", "rerun: SPECIFICATION 形で Next を対応に挙げて書き直す"),
    ("Spec から行為で止めない", "closure(everything, steps | spec_direct, stop=actions)", "closure(everything, steps | spec_direct)",
     "rerun: SPECIFICATION 形で公平性の行為を書き直す"),
    ("-z を外す", 'names = git("diff", "--name-only", "--no-renames", "-z", base).split("\\0")',
     'names = git("diff", "--name-only", "--no-renames", base).split("\\n")', "touched: 名前が ASCII でない"),
    ("古い版の記録を通す", "    if target.name not in models or models[target.name].resolve() != target.resolve():\n",
     "    if target.name not in models:\n", "rerun: 番号が最大の版でない記録を渡す"),
    ("保存したモデルの変更を見ない", "    problems = saved_model_changes(base, canon)  #", "    problems = []  #", "check: 保存したモデルを周が変える"),
    ("記録のほかの行を見ない", "            elif not readme_rows_kept(base, path, root / path):\n", "            elif False:\n", "check: 記録のほかの行を変える"),
    ("空の起票の行を数える", "        if w and w.group(1):\n", "        if w:\n", "check: ずれで起票の行が空"),
    ("申告を見ない", '    return found, bool(rows) and declares == ["変える"], traced\n', "    return found, bool(rows), traced\n", "check: ずれで申告が変えない"),
    ("星の前置きを読まない", r'PLAN_LINE = re.compile(r"^(?:[-*]\s+)?"', r'PLAN_LINE = re.compile(r"^(?:- )?"', "check: 星の前置き"),
    ("新しい定義を止める", '                    raise Unjudged(f"定義「{current}」が 2 つある")\n                definitions[current] = line + "\\n"\n',
     '                    raise Unjudged(f"定義「{current}」が 2 つある")\n                definitions[current] = line + "\\n"\n                others.append("新しい定義")\n',
     "rerun: 定義を足して行為を書き直す"),
    # 2 パス目の指摘対応
    ("モジュールの終わりを読まない", 'MODULE_END = re.compile(r"={4,}")', 'MODULE_END = re.compile(r"(?!)")',
     "rerun: 字下げと ==== の後ろで性質を差し替える"),
    ("字下げした ==== を終わりと読まない", 'MODULE_END = re.compile(r"={4,}")', 'MODULE_END = re.compile(r"^={4,}[ \\t]*$", re.MULTILINE)', "rerun: 字下げした ==== で後ろの本物の定義を隠す（狭いパスの指摘）"),
    ("行の途中の ==== を終わりと読まない", 'MODULE_END = re.compile(r"={4,}")', 'MODULE_END = re.compile(r"^[ \\t]*={4,}", re.MULTILINE)', "rerun: 行の途中の ==== で後ろの本物の定義を隠す（N2）"),
    ("後ろに文字が続く ==== を終わりと読まない", 'MODULE_END = re.compile(r"={4,}")', 'MODULE_END = re.compile(r"={4,}[ \\t]*$", re.MULTILINE)', "rerun: 後ろに文字が続く ==== で後ろの本物の定義を隠す（N2）"),
    ("==== の後ろを比べない", "        if saved_tail.strip() != code_tail.strip():\n", "        if False:\n", "rerun: ==== の後ろを変える"),
    ("別のファイルの定義をたどらない", "    for _, saved_defs, _, _, _ in parsed:\n        for definition, body in saved_defs.items():\n",
     "    for _, saved_defs, _, _, _ in parsed[:1]:\n        for definition, body in saved_defs.items():\n", "rerun: EXTENDS した補助の定義を対応に挙げて書き直す"),
    ("INIT からたどらない", "closure(everything, roots - steps)", "closure(everything, roots - steps - {'Init'})", "rerun: Init が使う補助の定義を対応に挙げて書き直す"),

    ("base の時点の対応を読まない", "            entries += mapping(module, root / at_base[name], base_records(module, base, at_base[name]))\n", "",
     "check: 対応を付け替える"),
    ("base の時点のモデルを数えない", "    for name, rel in sorted(set(now.items()) | set(at_base.items())):\n", "    for name, rel in sorted(set(now.items())):\n",
     "check: モデルを消す"),
    ("触れていなければ保存したモデルを見ない", "        return (1, notes + problems) if problems else (0, notes)\n", "        return 0, notes\n",
     "check: 触れずに保存したモデルを変える"),
    ("どの印でもフェンスを閉じる", "            elif mark[0] == fence[0] and len(mark) >= len(fence) and not line.strip()[len(mark):].strip():\n", "            else:\n",
     "check: 違う印のフェンスの中"),
    # 空振り（#1896）
    ("空振りを確かめない", "                result = UNKNOWN if empty else NO_COUNTEREXAMPLE\n", "                result = NO_COUNTEREXAMPLE\n",
     "rerun: ガードが常に偽の行為（空振り。#1896 の陽性対照）"),
    ("起きた回数を見ない", "        if total == 0:\n", "        if False:\n", "rerun: ガードが常に偽の行為（空振り。#1896 の陽性対照）"),
    ("見出しが無いのを起きたと読む", "    if not counted:\n        return None\n", "    if not counted:\n        return 1, 1, \"\"\n", "rerun: 書き直した行為の見出しが無い"),
    ("塊が無いのを通す", "    if COVERAGE_HEAD not in (out or \"\"):\n        return None\n", "    if COVERAGE_HEAD not in (out or \"\"):\n        return []\n", "rerun: 行為ごとの回数の塊が無い"),
    ("途中の塊を読む", "    block = out.rsplit(COVERAGE_HEAD, 1)[1]\n", "    block = out.split(COVERAGE_HEAD)[1]\n", "rerun: 終わりの塊の回数を読む"),
    ("写したままでも回数の回を走らせる", "    if not actions:\n        return [], []  #", "    if False:\n        return [], []  #", "rerun: 写したままには回数の回を走らせない"),
    ("書き直していない行為も確かめる", "        changed |= {(name, a) for a in actions & set(saved_defs) if \" \".join(code_defs.get(a, \"\").split()) != \" \".join(saved_defs[a].split())}\n",
     "        changed |= {(name, a) for a in actions & set(saved_defs)}\n", "rerun: 書き直していない行為の空振りは見ない"),
    ("分岐ごとの見出しを読まない", 'r"(?: \\(([0-9]+) ([0-9]+) ([0-9]+) ([0-9]+)\\))?>:"', 'r"()()()()>:"',
     "rerun: 選択肢の行為は分岐ごとの見出しを足す"),
    ("内側の行為をたどらない", "                        inner.append(key)\n", "                        pass\n", "rerun: 名前つきの行為の選択肢は内側の行為を足す"),
    ("行為の見出しがあれば内側を足さない", "    counted = own + [h for h", "    counted = own or [h for h", "rerun: 内側の行為と名前の無い分岐を両方持つ（2 パス目の CR2-1）"),
    ("連言に持つ分岐で数えない", "            if target[1] in named_parts(text, \"/\\\\\") and target in resolve(h[1], target[1]):\n", "            if False:\n", "rerun: 行為を連言に持つ分岐で数える（2 パス目の V2-1）"),
    ("保存したモデルの回数で分けない", "            elif before[1] == 0:\n", "            elif False:\n", "rerun: 保存したモデルでも起きない行為（2 パス目の CR2-4）"),
    ("空白の違いも書き直しに数える", "if \" \".join(code_defs.get(a, \"\").split()) != \" \".join(saved_defs[a].split())}", "if code_defs.get(a, \"\") != saved_defs[a]}",
     "rerun: 空白と空行だけの違いは書き直しに数えない"),
    ("見出しのモジュールを見ない", "    own = [h for h in headers if (h[1], h[0]) == target]\n", "    own = [h for h in headers if h[0] == target[1]]\n",
     "rerun: 別のモジュールの同じ名前の見出しを数えない"),
    ("書き直した行為のモジュールを取り違える", "        changed |= {(name, a) for a in", "        changed |= {(list(model_texts(module, saved, saved_records))[-1], a) for a in",
     "rerun: 同じ名前の行為を別のモジュールも定義する（狭いパスの R1）"),
    ("一時ディレクトリを spec-loop の頭にしない", "    with module.tlc.owned_dir(module.PREFIX) as tmp:\n", "    with tempfile.TemporaryDirectory() as tmp:\n",
     "rerun: 書き直した行為が起きる"),
    ("新しい状態を作らない行為に注記しない", "        elif distinct == 0:\n", "        elif False:\n", "rerun: 新しい状態を作らない行為には注記"),
    ("回数の回の失敗を見ない", "            if rc != 0 or module.tlc.GOOD_MARK not in (out or \"\") or found is None:\n",
     "            if found is None:\n", "rerun: 回数の回が通らない"),
    # 行為を段に分けるために足してよい形（#1895）
    ("足した宣言の行を読まない", "        if names and not (set(names) & (known | declared)) and len(set(names)) == len(names):\n",
     "        if False:\n", "rerun: 変数を足して行為を 2 段に分ける（#1895）"),
    ("既にある名前も足した変数と読む", "        if names and not (set(names) & (known | declared)) and len(set(names)) == len(names):\n",
     "        if names:\n", "rerun: 保存したモデルにある名前を変数として足す（#1895）"),
    ("性質が使う定義にも足させる", "    if is_strict:\n", "    if False:\n", "rerun: 足した変数で性質を狭める（#1895）"),
    ("Init が使う補助の定義を性質と同じに守らない", "    strict = closure(everything, (roots - steps - inits) | checked) | (closure(everything, inits) - inits) | shared\n",
     "    strict = closure(everything, (roots - steps - inits) | checked) | shared\n", "rerun: Init が使う補助の定義に足す（#1895）"),
    ("初めの値を決めないのを通す", "        if initial.get(variable, 0) != 1:\n", "        if initial.get(variable, 0) > 1:\n", "rerun: 足した変数の初めの値を決めない（#1895）"),
    ("初めの値を 2 つ決めるのを通す", "        if initial.get(variable, 0) != 1:\n", "        if initial.get(variable, 0) == 0:\n", "rerun: 足した変数の初めの値を 2 つ決める（#1895）"),
    ("Init に保存したモデルの変数の条件を足させる", "            if start.group(1) not in added:\n", "            if False:\n", "rerun: Init に足した変数でない行を足す（#1895）"),
    ("初めの値の式を見ない", "            if \"'\" in start.group(2) or set(IDENT.findall(start.group(2))) & added:\n", "            if False:\n", "rerun: 初めの値に足した変数を使う（#1895）"),
    ("ほかの定義に初めの値の形も足させる", "        elif start and is_init:\n", "        elif start:\n", "rerun: 書き直していない行為に足した変数のガードを足す（#1895）"),
    ("UNCHANGED の名前を見ない", "            if not set(names) <= added:\n", "            if False:\n", "rerun: 書き直していない行為に保存したモデルの変数の UNCHANGED を足す（#1895）"),
    ("対応の行為を使う定義にも UNCHANGED を足させる", "            if uses_actions:\n", "            if False:\n", "rerun: 対応の行為を使う定義に UNCHANGED を足す（#1895）"),
    ("足した変数が無くても足させる", "    if not added:\n        return \"足した変数が無い\"\n", "    if False:\n        return \"足した変数が無い\"\n", "rerun: 変数を足さずに行に連言を足す（#1895）"),
    ("初めの値の式の結合子を見ない", "            if CONNECTIVE.search(start.group(2)):\n", "            if False:\n", "rerun: 初めの値の行に保存したモデルの変数の条件を連言で足す（#1895 の V1-1）"),
    ("入れ子の Spec をたどらない", "            if BOX_ACTION.search(everything[name].split(\"==\", 1)[-1]):\n", "            if False:\n", "rerun: 入れ子の Spec で変数を足して 2 段に分ける（#1895 の CR1-4）"),
    ("Spec の Init に公平性の中も数える", "        for name in module.baseline.spec_references(head):\n",
     "        for name in IDENT.findall(head):\n", "rerun: 公平性を [] より前に書いた Spec で変数を足して 2 段に分ける（#1895 の CR1-4）"),
    ("性質・制約として名指した名前を Init の形なら足させる", "    strict = closure(everything, (roots - steps - inits) | checked) | (closure(everything, inits) - inits) | shared\n",
     "    strict = closure(everything, roots - steps - inits) | (closure(everything, inits) - inits) | shared\n", "rerun: Spec が Init の前に書いた制約に初めの値を足す（#1895 の CR1-2）"),
    ("VIEW を見ない", "    if added and blinders:\n", "    if False:\n", "rerun: VIEW を名指す設定で変数を足す（#1895 の CR1-3）"),
    ("初めの値のプライムを見ない", "            if \"'\" in start.group(2) or set(IDENT.findall(start.group(2))) & added:\n",
     "            if set(IDENT.findall(start.group(2))) & added:\n", "rerun: 初めの値にプライムを使う（#1895 の CR1-5）"),
    ("同じ名前の 2 度の宣言を通す", "        if names and not (set(names) & (known | declared)) and len(set(names)) == len(names):\n",
     "        if names and not (set(names) & (known | declared)):\n", "rerun: 同じ名前を 2 度宣言する（#1895 の CR1-5）"),
    ("Init をほかの定義が使っても足させる", "    strict = closure(everything, (roots - steps - inits) | checked) | (closure(everything, inits) - inits) | shared\n",
     "    strict = closure(everything, (roots - steps - inits) | checked) | (closure(everything, inits) - inits)\n", "rerun: Init を書き直さない行為のガードにも使う（#1895 の V2-1）"),
    ("ACTION_CONSTRAINT を見ない", 'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "PROPERTY", "PROPERTIES"}',
     'BLINDERS = {"VIEW", "PROPERTY", "PROPERTIES"}', "rerun: ACTION_CONSTRAINT を名指す設定で変数を足す（#1895 の CR2-2）"),
    ("時相の性質を見ない", 'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "PROPERTY", "PROPERTIES"}',
     'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS"}', "rerun: 時相の性質を名指す設定で変数を足す（#1895 の CR2-3）"),
    ("CASE の [] も Spec と読む", 'BOX_ACTION = re.compile(r"\\[\\]\\s*\\[")', 'BOX_ACTION = re.compile(r"\\[\\]")',
     "rerun: CASE の [] を持つ Init の SPECIFICATION 形で変数を足す（#1895 の CR2-4）"),
    ("公平性の添字の空白を詰めない", '        head = re.sub(r"<<[^<>]*>>", lambda m: re.sub(r"\\s+", "", m.group()), head)\n', "",
     "rerun: 公平性の添字に空白のある Spec で変数を足す（#1895 の CR2-5）"),
    ("ACTION_CONSTRAINTS（複数形）を見ない", 'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "PROPERTY", "PROPERTIES"}', 'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "PROPERTY", "PROPERTIES"}',
     "rerun: ACTION_CONSTRAINTS（複数形）を名指す設定で変数を足す（#1895 の F1）"),
    ("PROPERTIES（複数形）を見ない", 'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "PROPERTY", "PROPERTIES"}', 'BLINDERS = {"VIEW", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "PROPERTY"}',
     "rerun: PROPERTIES（複数形）を名指す設定で変数を足す（#1895 の F1）"),
    ("変数を足さない写しも VIEW で止める", "    if added and blinders:\n", "    if blinders:\n", "rerun: VIEW を名指す設定で変数を足さずに行為を書き直す（#1895 の F1）"),
    ("[] と [ の間の空白を読まない", 'BOX_ACTION = re.compile(r"\\[\\]\\s*\\[")', 'BOX_ACTION = re.compile(r"\\[\\]\\[")',
     "rerun: [] と [ の間に空白のある入れ子の Spec で変数を足す（#1895 の F1）"),
    ("Init の名前の後ろの境界を見ない", '(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])', '(?<![A-Za-z0-9_]){re.escape(n)}',
     "rerun: Init を名前の一部に持つ定義を使うモデルで変数を足す（#1895 の F1）"),
    ("Init の名前の前の境界を見ない", '(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])', '{re.escape(n)}(?![A-Za-z0-9_])',
     "rerun: Init を名前の一部に持つ定義を使うモデルで変数を足す（#1895 の F1）"),
    ("SPECIFICATION 形の Init を読まない", "    inits |= found\n", "    inits |= set()\n",
     "rerun: SPECIFICATION 形で変数を足して 2 段に分ける（#1895）"),
]


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise AssertionError(f"{name}{(': ' + detail) if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    tmp = Path(tempfile.gettempdir()).resolve()
    check(f"試料が一時ディレクトリの中: {path}", tmp in path.resolve().parents)


def sandbox_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                          check=True, capture_output=True, text=True, env=env).stdout.strip()


def write(path: Path, body: str | None) -> None:
    if body is None:
        if path.exists():
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def run_case(body: Path, spec: Path, work: Path, fake: Path, env: dict[str, str], case: dict) -> tuple[int, str]:
    if work.exists():
        shutil.rmtree(work)
    repo = work / "repo"
    repo.mkdir(parents=True)
    assert_in_tmp(repo)
    git(repo, env, "init", "-q", "-b", "main")
    files = {**BASE_FILES, **case.get("setup", {})}
    for rel, text in files.items():
        write(repo / rel, None if text is None else text.replace("{FAKE}", str(fake)))
    git(repo, env, "add", "-A")
    git(repo, env, "commit", "-q", "-m", "base")
    base = git(repo, env, "rev-parse", "HEAD")
    git(repo, env, "checkout", "-q", "-b", "other")
    write(repo / "app/side.py", "S = 1\n")
    git(repo, env, "add", "-A")
    git(repo, env, "commit", "-q", "-m", "other")
    other = git(repo, env, "rev-parse", "HEAD")
    git(repo, env, "checkout", "-q", "main")
    for kind, rel, text in case.get("after", []):
        if kind == "git":  # 枝を切る・マージする（#1897 の横の枝の試料）
            git(repo, env, *text.split())
            continue
        write(repo / rel, None if text is None else text.replace("{BASE}", base).replace("{OTHER}", other))
        if kind == "commit":
            git(repo, env, "add", "-A")
            git(repo, env, "commit", "-q", "-m", "change")
    canon = work / "canon"
    if case.get("canon"):  # 正本を別のディレクトリに移す（#1897 の 1 パス目の指摘: 走らせ直しの行に --canon が要る）
        shutil.copytree(repo / "docs", canon / "docs")
        shutil.copyfile(repo / "CLAUDE.md", canon / "CLAUDE.md")
        git(repo, env, "rm", "-q", "-r", "docs")
        git(repo, env, "commit", "-q", "-m", "move canon")
    plan_path = work / "plan.md"
    plan_path.write_text(case.get("plan", plan()), encoding="utf-8")
    code_dir = work / "code-model" / "counter"
    if "code_model" in case:
        shutil.copytree(repo / DIR1, code_dir)
        for name, text in case["code_model"].items():
            write(code_dir / name, text)
    args = [a.replace("{SPEC}", str(spec)).replace("{BASE}", base).replace("{OTHER}", other).replace("{PLAN}", str(plan_path)).replace("{CODE}", str(code_dir)).replace("{CANON}", str(canon))
            for a in case["args"]]
    before = git(repo, env, "status", "--porcelain")
    log = Path(str(fake) + ".coverage.log")
    runs_before = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0  # 偽の TLC が -coverage の回の cwd を 1 行ずつ足す
    proc = subprocess.run([sys.executable, "-I", str(body), *args], capture_output=True, text=True, cwd=repo, env=env, timeout=120)
    if case.get("then_rerun"):  # drift が出した走らせ直しの行のディレクトリを、そのまま rerun に渡す（#1897 の受入基準 2）
        # 行そのもの（shlex で読む）を、コードのモデルの置き場所だけ埋めて走らせる——--canon・--spec-loop も行のまま
        line = next((l for l in proc.stdout.splitlines() if "走らせ直す: " in l), "")
        words = [str(code_dir) if w == "<書いたコードのモデル>" else w for w in shlex.split(line.split("走らせ直す: ", 1)[1])] if line else []
        target = words[words.index("rerun") + 1] if "rerun" in words else "（行が無い）"
        shutil.copytree(repo / target, code_dir) if (repo / target).is_dir() else None
        first = f"[drift={proc.returncode}]\n" + proc.stdout + proc.stderr
        proc = subprocess.run([sys.executable, "-I", *words[1:]] if words else [sys.executable, "-c", "raise SystemExit(9)"],
                              capture_output=True, text=True, cwd=repo, env=env, timeout=120)
        proc.stdout = first + proc.stdout
    after = git(repo, env, "status", "--porcelain")
    check("走らせても実装のリポジトリを変えない", before == after, f"{before!r} → {after!r}")
    check("正本に states/ を残さない", not any(p.name == "states" for p in (repo / "docs").rglob("*")) if (repo / "docs").exists() else True)
    check("コードのモデルに states/ を残さない（#1896）", not (code_dir / "states").exists())
    runs = (log.read_text(encoding="utf-8").splitlines() if log.exists() else [])[runs_before:]
    return proc.returncode, proc.stdout + proc.stderr, runs


def as_expected(case: dict, result: tuple[int, str, list[str]]) -> bool:
    """終了コードと語。`coverage_runs` があれば、偽の TLC が `-coverage` で起こされた回数と、その回が spec-loop の走らせ直しと同じ頭の
    一時ディレクトリ（`check-tlc.py` の `owned_dir`。`<頭><pid>-…`）の下で走ったことも（#1896）。"""
    runs_ok = "coverage_runs" not in case or (len(result[2]) == case["coverage_runs"]
                                              and all(Path(cwd).parent.name.startswith(OWNED_PREFIX) for cwd in result[2]))
    also = all(w in result[1] for w in case.get("also", []))
    return result[0] == case["code"] and case["word"] in result[1] and also and "Traceback" not in result[1] and runs_ok


def real_tlc(call: str) -> int:
    """本物の TLC で、行為を 2 段に分けたコードのモデルの陽性対照を回す（#1895）。0: 期待どおり・1: 違う・3: TLC を走らせられない。"""
    words = shlex.split(call)
    if not words or shutil.which(words[0]) is None:
        print(f"TLC を走らせられない（呼び方の最初の語が見つからない: {call!r}）——走らせていない")
        return 3
    with tempfile.TemporaryDirectory(prefix="formal-sync-tlc-") as tmp:
        root = Path(tmp)
        home = root / "home"
        home.mkdir()
        env = sandbox_env(home)
        spec = root / "spec-loop"
        shutil.copytree(SPEC_LOOP_SCRIPTS, spec / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        body = root / "dev-loop" / "formal-sync.py"
        body.parent.mkdir()
        shutil.copyfile(BODY.parent / "check-spec-writeback.py", body.parent / "check-spec-writeback.py")
        source = BODY.read_text(encoding="utf-8")
        before = source.replace("        if names and not (set(names) & (known | declared)) and len(set(names)) == len(names):\n", "        if False:\n")
        check("変数を足すのを読まない本体（#1895 より前の形）を作れる", before != source)
        repo = root / "repo"
        repo.mkdir()
        git(repo, env, "init", "-q", "-b", "main")
        files = {"CLAUDE.md": f"TLC の呼び方: {call}\n", "app/booking.py": "def reserve(u):\n    pass\n",
                 f"{BOOKING_DIR}/README.md": readme("`Reserve` → `app/booking.py::reserve`", controls="`BookingBroken.tla`・`BookingBroken.cfg`", models="`Booking.tla`・`Booking.cfg`"),
                 f"{BOOKING_DIR}/Booking.tla": BOOKING, f"{BOOKING_DIR}/Booking.cfg": BOOKING_CFG, f"{BOOKING_DIR}/BookingBroken.tla": BOOKING_BROKEN, f"{BOOKING_DIR}/BookingBroken.cfg": BOOKING_CFG}
        for rel, text in files.items():
            write(repo / rel, text)
        git(repo, env, "add", "-A")
        git(repo, env, "commit", "-q", "-m", "base")
        expected = [("原子的なまま（写したまま）", BOOKING, source, 0, "booking 反例なし"),
                    ("2 段に分けて割り込める（陽性対照）", BOOKING_STAGED, source, 1, "booking 反例あり（コードの不具合）"),
                    ("2 段に分けて段の間を排他にした", BOOKING_LOCKED, source, 0, "booking 反例なし"),
                    ("書き直さない行為に UNCHANGED を書かない", BOOKING_NO_UNCHANGED, source, 4, "本体 Booking.tla が通らず"),
                    ("#1895 より前の形の本体で 2 段に分ける", BOOKING_STAGED, before, 4, "定義の外の行")]
        failed = 0
        for i, (name, model, text, code, word) in enumerate(expected):
            body.write_text(text, encoding="utf-8")
            code_dir = root / f"code-{i}" / "booking"
            shutil.copytree(repo / BOOKING_DIR, code_dir)
            write(code_dir / "Booking.tla", model)
            proc = subprocess.run([sys.executable, "-I", str(body), "rerun", BOOKING_DIR, "--code-model", str(code_dir), "--spec-loop", str(spec)],
                                  capture_output=True, text=True, cwd=repo, env=env, timeout=600)
            out = proc.stdout + proc.stderr
            # 保存したモデルが本物の TLC で通ったこと（TLC が走らずに 4 になった回を、期待どおりと読まない）——#1895 より前の形の本体は TLC の前に止まる
            ran = text is before or "保存したモデル: " in out and "本体 Booking.tla: 反例なし" in out and "基準が壊れている" not in out
            ok = proc.returncode == code and word in out and "Traceback" not in out and ran
            failed += not ok
            print(f"  {'OK' if ok else 'NG'}: {name} → 終了コード {proc.returncode}（期待 {code}）・{out.strip().splitlines()[-1] if out.strip() else ''}")
            if not ok:
                print(out[-1500:])
        return 1 if failed else 0


def main() -> int:
    source = BODY.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="formal-sync-test-") as tmp:
        root = Path(tmp)
        home = root / "home"
        home.mkdir()
        env = sandbox_env(home)
        spec = root / "spec-loop"
        shutil.copytree(SPEC_LOOP_SCRIPTS, spec / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        body = root / "dev-loop" / "formal-sync.py"
        body.parent.mkdir()
        shutil.copyfile(BODY, body)
        # 正本のディレクトリの名前（#1620）は同じ場所の check-spec-writeback.py の canon_dir を読む
        shutil.copyfile(BODY.parent / "check-spec-writeback.py", body.parent / "check-spec-writeback.py")
        fake = root / "fake-tlc"
        fake.write_text(FAKE_TLC, encoding="utf-8")
        fake.chmod(0o755)
        print("試料")
        for i, (name, case) in enumerate(CASES.items()):
            result = run_case(body, spec, root / f"c{i}", fake, env, case)
            check(f"試料: {name}", as_expected(case, result), f"期待 {case['code']}・{case['word']!r}・{case.get('coverage_runs')} / 実際 {result[0]}・{result[1][-500:]!r}・{result[2]}")
        print(f"  {len(CASES)} 件 OK")
        print("本物の TLC の行為ごとの回数の形（#1896）")
        loaded = importlib.util.spec_from_file_location("formal_sync_under_test", body)
        under_test = importlib.util.module_from_spec(loaded)
        loaded.loader.exec_module(under_test)
        check("本物の TLC 2.19 の塊を読む（引数つきの Send・回数の無い Inv・分岐の位置の接尾辞）", under_test.coverage_headers(REAL_COVERAGE) == REAL_HEADERS,
              repr(under_test.coverage_headers(REAL_COVERAGE)))
        check("塊が無ければ None", under_test.coverage_headers("Model checking completed. No error has been found.\n") is None)
        check("途中の塊ではなく終わりの塊を読む", under_test.coverage_headers(REAL_COVERAGE.replace("3:6", "0:0") + REAL_COVERAGE)[1] == ("Inc", "M", None, 3, 6))
        check("連言の名前を括弧と行をまたいで読む（本物の TLC の分岐の範囲）", under_test.named_parts("/\\ x < 2\n           /\\ Inc", "/\\") == ["Inc"]
              and under_test.named_parts("(x < 2 /\\ Send(m))", "/\\") == ["Send"] and under_test.named_parts("~ENABLED Tick /\\ x' = 0", "/\\") == [])
        check("位置の部分を切り出す", under_test.span_text("Next == (x < 2 /\\ Inc) \\/ Reset\n", (1, 10, 1, 21)) == "x < 2 /\\ Inc")
        check("写しの頭が spec-loop の PREFIX と同じ", f'PREFIX = "{OWNED_PREFIX}"' in (spec / "scripts" / "check-formal-rerun.py").read_text(encoding="utf-8"))
        coverage_src = source[source.index("def coverage("):source.index("def rerun(")]
        check("-coverage の回は spec-loop の呼び方と一時ディレクトリと記録を使う（写さない）",
              all(w in coverage_src for w in ("module.tlc.for_verdict(call)", "module.tlc.run_model(", "module.tlc.owned_dir(module.PREFIX)",
                                              "group = module.tlc.record_group(tmp)", "started=group)"))
              and "subprocess" not in coverage_src and "Popen" not in coverage_src)
        print("  OK")
        print("変異テスト")
        for name, before, after, killer in MUTATIONS:
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            mutated = root / "mutated" / "formal-sync.py"
            mutated.parent.mkdir(exist_ok=True)
            shutil.copyfile(BODY.parent / "check-spec-writeback.py", mutated.parent / "check-spec-writeback.py")
            mutated.write_text(source.replace(before, after), encoding="utf-8")
            case = CASES[killer]
            check(f"変異の前は期待どおり: {name}", as_expected(case, run_case(body, spec, root / "orig", fake, env, case)))
            result = run_case(mutated, spec, root / "mut", fake, env, case)
            check(f"変異を殺す: {name} ← {killer}", not as_expected(case, result), f"{result[0]} {result[1][-300:]!r}")
        print(f"  変異 {len(MUTATIONS)} 件 OK")
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--tlc"]:  # 本物の TLC での陽性対照（#1895）。CI からは呼ばない——TLC が無い
        if len(sys.argv) != 3:
            print("usage: test-formal-sync.py --tlc <TLC の呼び方>")
            sys.exit(2)
        try:
            sys.exit(real_tlc(sys.argv[2]))
        except AssertionError as e:
            print(f"NG: {e}")
            sys.exit(1)
    try:
        sys.exit(main())
    except AssertionError as e:
        print(f"NG: {e}")
        sys.exit(1)
