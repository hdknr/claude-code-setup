#!/usr/bin/env python3
"""コードのモデルを、実装を動かして取った記録と照らす段（#2129）の回帰テスト（変異テストを含む）。

本体は `plugins/dev-loop/skills/dev-loop/scripts/formal-trace.py`（と、行を読む `formal-sync.py` の `check`・`touched`。そちらの `rerun` などは `test-formal-sync.py`）。

usage:
    python3 scripts/test-formal-trace.py                       # CI
    python3 scripts/test-formal-trace.py --tlc <TLC の呼び方>   # 本物の TLC。手元だけ（CI には無い）——結果を PR に貼る

- 一時の git リポジトリに、sqlite の在庫の実装（読む・書くの 2 段に分けたもの、1 つの操作にまとめたもの、排他を持つもの、取り消しの値を誤ったもの）と
  spec-loop の本物の `scripts/` の写しを置き、**記録は本物の `record` で実装を動かして取る**。
- **引数なしの回の TLC は偽物である**——本体が作った `DevLoopTrace.tla` を読み、モデルの本文の印（`FAKE:`）が決める動きで記録をたどって、TLC と同じ形の行を出す。
  TLA+ の式の意味・TLC の出力の形は、`--tlc` の回だけが確かめる（同じ試料を本物に渡す）。
- 値の書き方は、テストの側の別の読み手で読み戻す（性質 P1。標準ライブラリの `random`。seed は毎回変えて出力に出す）。
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins/dev-loop/skills/dev-loop/scripts"
REFERENCES = SCRIPTS.parent / "references"
SPEC_LOOP_SCRIPTS = ROOT / "plugins/spec-loop/scripts"
DIR = "docs/v1/spec/formal/stock"
CASE = "F-001-C2"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sync_test = load(ROOT / "scripts/test-formal-sync.py", "test_formal_sync")
readme, sandbox_env, git, write = sync_test.readme, sync_test.sandbox_env, sync_test.git, sync_test.write


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def swap(text: str, old: str, new: str) -> str:
    check("置き換える相手がちょうど 1 か所", text.count(old) == 1, f"{text.count(old)} か所: {old!r}")
    return text.replace(old, new)


# ---- 実装 ------------------------------------------------------------------------------------------------------------------------
SAFE = '''import sqlite3


class OutOfStock(Exception):
    pass


def connect(path):
    return sqlite3.connect(path, isolation_level=None, timeout=30)


def reserve(path, user, qty, checkpoint=lambda name: None):
    db = connect(path)
    try:
        checkpoint("read")
        seen = db.execute("SELECT stock FROM item").fetchone()[0]
        checkpoint("write")
        if seen < qty:
            raise OutOfStock
        db.execute("BEGIN IMMEDIATE")
        done = db.execute("UPDATE item SET stock = stock - ? WHERE stock >= ?", (qty, qty)).rowcount
        if done:
            db.execute("UPDATE held SET qty = qty + ? WHERE user = ?", (qty, user))
        db.execute("COMMIT")
        if not done:
            raise OutOfStock
    finally:
        db.close()


def cancel(path, user):
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        back = db.execute("SELECT qty FROM held WHERE user = ?", (user,)).fetchone()[0]
        db.execute("UPDATE item SET stock = stock + ?", (back,))
        db.execute("UPDATE held SET qty = 0 WHERE user = ?", (user,))
        db.execute("COMMIT")
    finally:
        db.close()
'''
GUARDED = 'done = db.execute("UPDATE item SET stock = stock - ? WHERE stock >= ?", (qty, qty)).rowcount'
READ = '        checkpoint("read")\n        seen = db.execute("SELECT stock FROM item").fetchone()[0]\n        checkpoint("write")\n        if seen < qty:\n            raise OutOfStock\n        db.execute("BEGIN IMMEDIATE")\n'
BODIES = {
    "safe": SAFE,
    "racy": swap(SAFE, GUARDED, 'done = db.execute("UPDATE item SET stock = ?", (seen - qty,)).rowcount'),
    "split": swap(SAFE, "        if done:\n            db.execute(\"UPDATE held", "        db.execute(\"COMMIT\")\n        db.execute(\"BEGIN IMMEDIATE\")\n        if done:\n            db.execute(\"UPDATE held"),
    "cancel1": swap(SAFE, '(back,))', '(1 if back else 0,))'),
    # 受入基準 4: どちらも段の口を操作の前で続けて呼ぶ
    "atomic": swap(SAFE, READ, '        checkpoint("read")\n        checkpoint("write")\n        db.execute("BEGIN IMMEDIATE")\n'),
    "locked": swap(SAFE, READ, '        checkpoint("read")\n        checkpoint("write")\n        db.execute("BEGIN IMMEDIATE")\n        seen = db.execute("SELECT stock FROM item").fetchone()[0]\n        if seen < qty:\n            raise OutOfStock\n'),
    # 書く段の口を排他の内側で呼ぶ（口の決まりに反する）——割り込みの順を強制できない
    "inside": swap(SAFE, READ, '        checkpoint("read")\n        db.execute("BEGIN IMMEDIATE")\n        seen = db.execute("SELECT stock FROM item").fetchone()[0]\n        checkpoint("write")\n        if seen < qty:\n            raise OutOfStock\n'),
    "exclusive": swap(SAFE, '        checkpoint("write")\n        if seen < qty:\n            raise OutOfStock\n        db.execute("BEGIN IMMEDIATE")\n', '        db.execute("BEGIN EXCLUSIVE")\n        checkpoint("write")\n'),
    "no-gate": swap(swap(SAFE, '        checkpoint("read")\n', ""), '        checkpoint("write")\n', ""),
}
ADAPTER = '''import os
import sqlite3
from pathlib import Path

from app import stock

DB = str(Path(__file__).parent / f"db-{os.getpid()}")
QTY = {"u1": 1, "u2": 2}
CALLERS = ["u1", "u2"]
ENTRIES = {
    "reserve": {"run": lambda who, args, checkpoint: stock.reserve(DB, who, QTY[who], checkpoint=checkpoint), "steps": ["read", "write"]},
    "cancel": {"run": lambda who, args, checkpoint: stock.cancel(DB, who)},
}
CASES = {"F-001-C2": {"calls": {"first": ["u1", "reserve", {}], "second": ["u2", "reserve", {}]},
                      "steps": [["first", "read"], ["second", "read"], ["first", "write"], ["second", "write"]]}}


def reset():
    Path(DB).unlink(missing_ok=True)
    db = sqlite3.connect(DB)
    db.executescript("CREATE TABLE item (stock INTEGER); INSERT INTO item VALUES (2); CREATE TABLE held (user TEXT, qty INTEGER);"
                     "INSERT INTO held VALUES ('u1', 0), ('u2', 0);")
    db.close()


def observe():
    db = sqlite3.connect(DB)
    try:
        db.execute("BEGIN")
        return {"stock": db.execute("SELECT stock FROM item").fetchone()[0], "held": dict(db.execute("SELECT user, qty FROM held"))}
    finally:
        db.close()
'''

# ---- モデル（`FAKE:` の注釈は偽の TLC だけが読む） -----------------------------------------------------------------------------------
SAVED = """---- MODULE Stock ----
EXTENDS Integers
CONSTANT Users
VARIABLES stock, held
Qty == [u1 |-> 1, u2 |-> 2]
Init ==
  /\\ stock = 2
  /\\ held = [u \\in Users |-> 0]
Reserve(u) ==
  /\\ stock >= Qty[u]
  /\\ stock' = stock - Qty[u]
  /\\ held' = [held EXCEPT ![u] = @ + Qty[u]]
Cancel(u) ==
  /\\ stock' = stock + held[u]
  /\\ held' = [held EXCEPT ![u] = 0]
Next == \\E u \\in Users : Reserve(u) \\/ Cancel(u)
Inv == stock >= 0 /\\ stock + held["u1"] + held["u2"] = 2
====
"""
CFG = 'CONSTANT Users = {"u1", "u2"}\nINIT Init\nNEXT Next\nINVARIANT Inv\n'
BROKEN = swap(swap(SAVED, "MODULE Stock", "MODULE Broken"), "  /\\ stock >= Qty[u]\n", "")
RESERVE = SAVED[SAVED.index("Reserve(u) =="):SAVED.index("Cancel(u) ==")]
CANCEL = "  /\\ stock' = stock + held[u]\n"


def staged(guard: str, value: str, mark: str, cancel: str = CANCEL) -> str:
    text = swap(SAVED, "VARIABLES stock, held\n", "VARIABLES stock, held\nVARIABLE seen\n")
    text = swap(text, "  /\\ held = [u \\in Users |-> 0]\n", "  /\\ held = [u \\in Users |-> 0]\n  /\\ seen = [u \\in Users |-> -9]\n")
    text = swap(text, RESERVE, f"ReadStock(u) == \\* {mark}\n  /\\ seen[u] = -9\n  /\\ seen' = [seen EXCEPT ![u] = stock]\n  /\\ UNCHANGED <<stock, held>>\n"
                f"WriteStock(u) ==\n  /\\ seen[u] # -9\n  /\\ seen' = [seen EXCEPT ![u] = -9]\n"
                f"  /\\ IF {guard}\n     THEN stock' = {value} /\\ held' = [held EXCEPT ![u] = @ + Qty[u]]\n     ELSE UNCHANGED <<stock, held>>\n"
                "Reserve(u) == ReadStock(u) \\/ WriteStock(u)\n")
    return swap(text, CANCEL + "  /\\ held' = [held EXCEPT ![u] = 0]\n", cancel + "  /\\ held' = [held EXCEPT ![u] = 0]\n  /\\ UNCHANGED seen\n")


CANCEL_ONE = "  /\\ stock' = stock + (IF held[u] > 0 THEN 1 ELSE 0) \\* FAKE:CANCEL1\n"
MODELS = {
    "写したまま": SAVED,
    "safe": staged("seen[u] >= Qty[u] /\\ stock >= Qty[u]", "stock - Qty[u]", "FAKE:BOTH"),
    "racy": staged("seen[u] >= Qty[u]", "seen[u] - Qty[u]", "FAKE:STALE"),
    "cancel1": staged("seen[u] >= Qty[u] /\\ stock >= Qty[u]", "stock - Qty[u]", "FAKE:BOTH", CANCEL_ONE),
}
# write の段で、在庫と引当を別々に確定する実装の、忠実なモデル（段の中が 2 歩）
SPLIT = swap(swap(swap(swap(MODELS["safe"], "THEN stock' = stock - Qty[u] /\\ held' = [held EXCEPT ![u] = @ + Qty[u]]", "THEN stock' = stock - Qty[u] /\\ UNCHANGED held"),
                       "  /\\ seen[u] # -9\n", "  /\\ seen[u] >= 0\n"), "seen' = [seen EXCEPT ![u] = -9]", "seen' = [seen EXCEPT ![u] = IF seen[u] >= Qty[u] /\\ stock >= Qty[u] THEN -5 ELSE -9]"),
             "Reserve(u) == ReadStock(u) \\/ WriteStock(u)\n",
             "WriteHeld(u) ==\n  /\\ seen[u] = -5\n  /\\ seen' = [seen EXCEPT ![u] = -9]\n  /\\ held' = [held EXCEPT ![u] = @ + Qty[u]]\n  /\\ UNCHANGED stock\n"
             "Reserve(u) == ReadStock(u) \\/ WriteStock(u) \\/ WriteHeld(u)\n")
NAMED = SAVED.replace("Qty == [", "s == 2\nr == 3\nNoChange == 4\nLen(x) == x\nQty == [")


def tagged(text: str, tag: str) -> str:
    return swap(text, "Qty == [", f'Tag == "{tag}"\nQty == [')


SPECED = SAVED.replace("====\n", "Spec == Init /\\ [][Next]_<<stock, held>>\n====\n")
# 書いた後に戻らない（idle → read → done）
ONCE = swap(swap(MODELS["safe"], "  /\\ seen[u] # -9\n", "  /\\ seen[u] >= 0\n"), "seen' = [seen EXCEPT ![u] = -9]", "seen' = [seen EXCEPT ![u] = -1]")
# 取り消しも読む段を持ち、引き当てと共有する
SHARED = swap(MODELS["safe"], "Cancel(u) ==\n", "Undo(u) ==\n").replace("Next == ", "Cancel(u) == ReadStock(u) \\/ Undo(u)\nNext == ")
BOUNDED = SAVED.replace("====\n", "Bounded == stock < 100\nSpec == Init /\\ Bounded /\\ [][Next]_<<stock, held>>\n====\n")
SPLIT_STEPS = {"reserve.read": "ReadStock(r.who)", "reserve.write": ["WriteStock(r.who)", "WriteHeld(r.who) \\/ (seen[r.who] = -9 /\\ NoChange)"], "cancel": "Cancel(r.who)"}
STAGED_STEPS = {"reserve.read": "ReadStock(r.who)", "reserve.write": "WriteStock(r.who)", "cancel": "Cancel(r.who)"}
# 段に分けていないモデル: 読む段は何も変えず、書く段が引き当てるか断る
ONE_STEPS = {"reserve.read": "NoChange", "reserve.write": "Reserve(r.who) \\/ (stock < Qty[r.who] /\\ NoChange)", "cancel": "Cancel(r.who)"}
OBSERVE = {"stock": "stock", "held": "held"}


def table(steps: dict[str, str], **more) -> dict:
    return {"observe": dict(OBSERVE), "steps": dict(steps), **more}


def feature(trace: bool = True) -> dict:
    cases = [{"id": "F-001-C1", "title": "引き当てる", "ref": "R-1", "input": {"qty": 1}, "expected": {"ok": True}}]
    if trace:
        cases.append({"id": CASE, "title": "同時に引き当てる", "ref": "R-2", "trace": {
            "formal": "stock", "calls": {"first": {"operation": "reserve", "input": {}}, "second": {"operation": "reserve", "input": {}}},
            "steps": [["first", "read"], ["second", "read"], ["first", "write"], ["second", "write"]], "outcomes": [{"ok": True}, {"error": "OUT_OF_STOCK"}]}})
    return {"id": "F-001", "title": "引き当て", "source": ["spec/stock.md"], "cases": cases}


def ir(*features: dict) -> str:
    return json.dumps({"spec_ir_version": 1, "title": "在庫", "features": list(features)}, ensure_ascii=False)


# ---- 偽の TLC ---------------------------------------------------------------------------------------------------------------------
READER = r'''
def read_tla(text):
    """本体が書く値の部分集合だけを読む、独立の読み手。レコードと関数は同じ辞書にする（TLA+ では同じもの）。"""
    pos = 0
    def skip():
        nonlocal pos
        while pos < len(text) and text[pos].isspace(): pos += 1
    def eat(word):
        nonlocal pos
        skip()
        if text.startswith(word, pos):
            pos += len(word); return True
        return False
    def need(word):
        if not eat(word): raise ValueError(f"{word!r} が要る: {text[pos:pos+40]!r}")
    def many(end):
        found = []
        if eat(end): return found
        while True:
            found.append(value())
            if eat(end): return found
            need(",")
    def freeze(v):
        return tuple(sorted(((freeze(k), freeze(x)) for k, x in v.items()), key=repr)) if isinstance(v, dict) else tuple(map(freeze, v)) if isinstance(v, (list, frozenset)) else v
    def value():
        nonlocal pos
        skip()
        if eat("<<"):
            return many(">>")
        if eat("{"):
            return ("set", frozenset(map(freeze, many("}"))))
        if eat("["):
            found = {}
            while True:
                skip(); start = pos
                while text[pos].isalnum() or text[pos] == "_": pos += 1
                name = text[start:pos]
                need("|->"); found[name] = value()
                if eat("]"): return found
                need(",")
        if eat("("):
            first = value()
            if eat(":>"):
                found = {first: value()}
            else:
                found = first
            while eat("@@"):
                found = {**value(), **found}
            need(")")
            return found
        if text.startswith('"', pos):
            pos += 1; out = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    out.append({"n": "\n", "t": "\t", "f": "\f", "r": "\r"}.get(text[pos], text[pos]))
                else:
                    out.append(text[pos])
                pos += 1
            pos += 1
            return "".join(out)
        start = pos
        while pos < len(text) and (text[pos].isalnum() or text[pos] in "-_"): pos += 1
        word = text[start:pos]
        if word in ("TRUE", "FALSE"): return word == "TRUE"
        try: return int(word)
        except ValueError: return ("name", word)
    found = value(); skip()
    if pos != len(text): raise ValueError(f"残り: {text[pos:pos+40]!r}")
    return found
'''
FAKE_TLC = "#!" + sys.executable + "\n" + READER + r'''
import os, re, sys, time
from pathlib import Path
name = sys.argv[-1]
text = Path(name).read_text(encoding="utf-8")
model = Path("Stock.tla").read_text(encoding="utf-8")
options = os.environ.get("_JAVA_OPTIONS", "").split()
if "FAKE:HEAP" in model and "-Xmx77m" not in options: print("Error: 利用者の _JAVA_OPTIONS が無い"); sys.exit(1)
# 2.19 は Java の既定の文字コードで読む。ASCII なら、ASCII の外の 1 バイトずつが同じ文字になる。FAKE:DEAF は、環境変数の届かない Java
cfg = Path("DevLoopTrace.cfg").read_text(encoding="utf-8")
if "FAKE:ASCII" in model and ("FAKE:DEAF" in model or [w for w in options if w.startswith("-Dfile.encoding=")][-1:] != ["-Dfile.encoding=UTF-8"]):
    marks_ = model
    def reads(t):
        if "FAKE:CESU8" in marks_: return "".join(c if c <= "\uffff" else "\ufffd" * 4 for c in t)  # UTF-8 の 4 バイトの文字だけを読めない
        return t.encode("utf-8").decode("euc_jp" if "FAKE:EUCJP" in marks_ else "ascii", "replace")
    text, model, cfg = map(reads, (text, model, cfg))
    if "FAKE:WIDE" in marks_: text, model = Path(name).read_text(encoding="utf-8"), marks_  # v1.8.0 は .tla をいつも UTF-8 で読む
if "FAKE:SLOW" in model: time.sleep(30)
if "FAKE:FAIL" in model: print("Error: Attempted to compare integer 1 with string"); sys.exit(75)
assert name == "DevLoopTrace.tla", name
Path("states").mkdir()  # 本物は、同じ秒に同じ場所で 2 回走ると止まる
# 2.19 の字句解析: 16 bit の単位が 0xFF を超え、下の 8 bit が 0x80 より小さい文字を読めない
units = [int.from_bytes(raw, "big") for raw in zip(*[iter(text.encode("utf-16-be"))] * 2)]
if "FAKE:WIDE" not in model and any(u > 0xff and u % 256 < 0x80 for u in units):
    print("Lexical error at line 9, column 9.  Encountered: a character"); sys.exit(150)
assert "INVARIANT Inv" not in cfg and "INIT Init" not in cfg and "Users" in cfg, cfg
written = re.search(r'^CONSTANT DLT_Text = "(.*)"$', cfg, re.M)
assert ("\nCONSTANT DLT_Text\n" in text) == bool(written), "宣言と設定が合わない"
for left, right in re.findall(r'^ASSUME (.*) (?:=) (\S+) \\/ \(PrintT\(<<"DLTU">>\) /\\ FALSE\)$', text, re.M):
    if not (len(left[left.index('"') + 1:-2].encode("utf-16-be")) // 2 == int(right) if left.startswith("DLT_Seq!Len(") and "\nDLT_Seq == INSTANCE Sequences\n" in text else written.group(1) == right.strip('"')):
        print('<<"DLTU">>'); print("Error: Assumption line 9, col 8 to line 9, col 99 of module DevLoopTrace is false."); sys.exit(10)
logs = read_tla(text[text.index("DLT_Logs ==") + 11:text.index("\nDLT_Same")])
steps = {}
for name, j, expression in re.findall(r'DLT_r\.step = "([^"]+)" /\\ DLT_j = (\d+) -> \((.*)\)$', text, re.M):
    steps.setdefault(name, []).append(expression)
    assert len(steps[name]) == int(j), (name, j)
counts = {name: int(n) for name, n in re.findall(r'DLT_r\.step = "([^"]+)" -> (\d+)$', text, re.M)}
assert counts == {name: len(v) for name, v in steps.items()}, (counts, steps)
seen_names = re.findall(r"^  /\\ \((\w+)\) = DLT_s\.", text, re.M)
compared = "DLT_Here == DLT_j > 1 \\/ DLT_Same(DLT_Logs[DLT_k].states[DLT_i])\n" in text  # 着いた状態を記録と照らす
guard = "  /\\ DLT_Here\n" in text  # 照らしてから次へ進む
tag = {"Tag": read_tla(m.group(1)) for m in re.finditer(r"^Tag == (.*)$", model, re.M)}
class Stop(Exception): pass
class Open(Exception): pass
QTY = {"u1": 1, "u2": 2}
def step(state, r, expr):
    """次の状態（名前 → 値）か、起きなければ None。"""
    stock, held, seen = state["stock"], dict(state["held"]), dict(state["seen"])
    u = r["who"]
    if expr == "DLT_NoChange": return state
    if expr.startswith("ReadStock"):
        if seen[u] != -9: return None
        seen[u] = stock
    elif expr.startswith("WriteStock"):
        if seen[u] == -9: return None
        ok = seen[u] >= QTY[u] and ("FAKE:STALE" in model or stock >= QTY[u])
        if ok: stock, held[u] = (seen[u] if "FAKE:STALE" in model else stock) - QTY[u], held[u] + QTY[u]
        seen[u] = -9
    elif expr.startswith("Reserve"):
        if stock >= QTY[u]: stock, held[u] = stock - QTY[u], held[u] + QTY[u]
        elif "NoChange" not in expr: return None
    elif expr.startswith("Cancel"):
        if "FAKE:FORGET" in model or "\\/ TRUE" in expr:
            raise Open
        stock, held[u] = stock + ((1 if held[u] else 0) if "FAKE:CANCEL1" in model else held[u]), "none" if "FAKE:KIND" in model else 0
    else: return None
    return {**state, "stock": stock, "held": held, "seen": seen}
def here(state, want):
    """本物と同じに、種類の違う値を比べると止まる。"""
    if not compared: return True
    if "FAKE:BIG" in model and want["stock"] > 1000:
        print("Error: TLC can't handle a number this big.")
        raise Stop
    for n in seen_names:
        for a, b in (zip(state[n].values(), want[n].values()) if isinstance(want[n], dict) else [(state[n], want[n])]):
            if type(a) is not type(b):
                print(f"Error: Attempted to check equality of integer {b!r} with non-integer: {a!r}")
                raise Stop
    return all(state[n] == want[n] for n in seen_names)
print('<<"DLTS", 0, 1, 1>>')
try:
    for k, log in enumerate(logs, 1):
        assert log["size"] == len(log["steps"]) == len(log["states"]) - 1, log
        state = {**tag, "stock": 2, "held": {"u1": 0, "u2": 0}, "seen": {"u1": -9, "u2": -9}}
        print(f'<<"DLTS", {k}, 1, 1>>')
        if here(state, log["states"][0]): print(f'<<"DLT", {k}, 1>>')
        elif guard: continue
        for i, r in enumerate(log["steps"], 1):
            for expression in steps.get(r["step"], ["FALSE"]):
                try:
                    state = state and step(state, r, expression)
                except Open:  # 本物は、止まると言った後もほかのスレッドで先へ進むことがある
                    print(f"Error: Successor state is not completely specified by the next-state action. The following variable is not {'defined' if 'FAKE:WIDE' in model else 'assigned'}: stock.")
                    print(f'State 1: <Initial predicate>\n/\\ DLT_i = 1\n/\\ DLT_j = 1\nState 2: <DLT_Next>\n/\\ DLT_i = {i + 1}\n/\\ DLT_j = 1\n/\\ stock = null')
                    print(f'<<"DLT", {k}, {len(log["steps"]) + 1}>>')
                    raise Stop
            if state is None: break
            print(f'<<"DLTS", {k}, {i + 1}, 1>>')
            if here(state, log["states"][i]): print(f'<<"DLT", {k}, {i + 1}>>')
            elif guard: break
except Stop:
    sys.exit(75)
print("Model checking completed. No error has been found.")
'''


# ---- 試料 -------------------------------------------------------------------------------------------------------------------------

class Bench:
    """一時の木。本体（変異を当てたものも）・spec-loop の写し・実装のリポジトリ。"""

    def __init__(self, tmp: Path, call: str | None = None):
        self.tmp = tmp
        (tmp / "home").mkdir()
        self.env = {**sandbox_env(tmp / "home"), "PYTHONDONTWRITEBYTECODE": "1"}
        self.spec = tmp / "spec-loop"
        shutil.copytree(SPEC_LOOP_SCRIPTS, self.spec / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        if call is None:
            fake = tmp / "fake-tlc"
            fake.write_text(FAKE_TLC, encoding="utf-8")
            fake.chmod(0o755)
            call = str(fake)
        self.call, self.count, self.records = call, 0, {}
        self.good = self.body("good")

    def body(self, name: str, trace: str | None = None, sync: str | None = None) -> Path:
        where = self.tmp / "bodies" / name
        where.mkdir(parents=True, exist_ok=True)
        for script, text in (("formal-trace.py", trace), ("formal-sync.py", sync), ("check-spec-writeback.py", None)):
            (where / script).write_text(text if text is not None else (SCRIPTS / script).read_text(encoding="utf-8"), encoding="utf-8")
        return where

    def repo(self, code: str, extra: dict[str, str | None] | None = None) -> Path:
        self.count += 1
        repo = self.tmp / f"repo-{self.count}"
        repo.mkdir()
        git(repo, self.env, "init", "-q", "-b", "main")
        files = {"CLAUDE.md": f"TLC の呼び方: {self.call}\n", "app/__init__.py": "", "app/stock.py": "# 前の版\n", "docs/v1/spec/spec_ir.json": ir(feature()),
                 f"{DIR}/README.md": readme("`Reserve` → `app/stock.py::reserve`、`Cancel` → `app/stock.py::cancel`", controls="`Broken.tla`・`Broken.cfg`", models="`Stock.tla`・`Stock.cfg`"),
                 f"{DIR}/Stock.tla": SAVED, f"{DIR}/Stock.cfg": CFG, f"{DIR}/Broken.tla": BROKEN, f"{DIR}/Broken.cfg": CFG, **(extra or {})}
        for rel, text in files.items():
            write(repo / rel, text)
        git(repo, self.env, "add", "-A")
        git(repo, self.env, "commit", "-q", "-m", "base")
        write(repo / "app/stock.py", BODIES[code])
        git(repo, self.env, "commit", "-q", "-am", "周の変更")
        return repo

    def run(self, repo: Path, script: Path, *args, timeout: int = 600) -> tuple[int, str]:
        proc = subprocess.run([sys.executable, str(script), *map(str, args)], cwd=repo, env=self.env, capture_output=True, text=True, timeout=timeout)
        out = proc.stdout + proc.stderr
        check("トレースバックを出さない", "Traceback" not in out, out[-1500:])
        return proc.returncode, out

    def record(self, code: str, runs: int = 8, adapter: str = ADAPTER, body: Path | None = None, *more) -> tuple[dict, str, Path]:
        """本物の `record` で取った記録（同じ引数なら 1 度だけ取る）。"""
        key = (code, runs, adapter, str(body), more)
        if key not in self.records:
            repo = self.repo(code)
            where = self.tmp / f"adapter-{self.count}"
            where.mkdir()
            (where / "adapter.py").write_text(adapter, encoding="utf-8")
            rc, out = self.run(repo, (body or self.good) / "formal-trace.py", "record", where / "adapter.py", "--out", where / "record.json", "--runs", runs, *more)
            check(f"record（{code}）が 0", rc == 0, out)
            check("record は実装のリポジトリを変えない", git(repo, self.env, "status", "--porcelain") == "")
            self.records[key] = (json.loads((where / "record.json").read_text(encoding="utf-8")), out, repo)
        data, out, repo = self.records[key]
        return copy.deepcopy(data), out, repo

    def match(self, case: dict, body: Path | None = None) -> tuple[int, str]:
        """試料 1 つを `match` に渡す。鍵: code・model・steps・edit（記録を書き換える関数）・table（対応表を書き換える関数）・files（コードのモデルのほかのファイル）・repo（リポジトリの足す）・env（足す環境変数）・args。"""
        body = body or self.good
        env, self.env = self.env, {**self.env, **case.get("env", {})}
        try:
            return self.matched(case, body)
        finally:
            self.env = env

    def matched(self, case: dict, body: Path) -> tuple[int, str]:
        data, _, _ = self.record(case["code"], case.get("runs", 8), case.get("adapter", ADAPTER), None, *case.get("record_args", ()))
        data = case.get("edit", lambda d: d)(data) or data
        repo = self.repo(case["code"], case.get("repo"))
        case.get("after", lambda repo: None)(repo)
        where = self.tmp / f"model-{self.count}"
        shutil.copytree(repo / DIR, where / "stock")
        write(where / "stock/Stock.tla", MODELS.get(case["model"], case["model"]))
        for rel, text in case.get("files", {}).items():
            write(where / "stock" / rel, text)
        mapping = table(case.get("steps", STAGED_STEPS))
        mapping = case.get("table", lambda t: t)(mapping) or mapping
        (where / "map.json").write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
        (where / "record.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.last = (repo, where / "stock")
        result = self.run(repo, body / "formal-trace.py", "match", DIR, "--code-model", where / "stock", "--map", where / "map.json", "--record", where / "record.json",
                          "--spec-loop", self.spec, *case.get("args", ()))
        check("match は実装のリポジトリを変えない", git(repo, self.env, "status", "--porcelain") == case.get("dirty", ""))
        return result


def set_last(data: dict, value) -> None:
    data["logs"][1]["steps"][-1]["after"]["stock"] = value


def drop_case(data: dict) -> None:
    data["logs"] = [log for log in data["logs"] if log["case"] != CASE]


def reorder_case(data: dict) -> None:
    log = next(log for log in data["logs"] if log["case"] == CASE)
    log["steps"][0], log["steps"][1] = log["steps"][1], log["steps"][0]


def only_reserve(data: dict) -> None:
    data["logs"] = [log for log in data["logs"] if all(s["step"] != "cancel" for s in log["steps"])]


def change(path: str, text: str):
    return lambda repo: (write(repo / path, text), git(repo, sandbox_env(repo.parent / "home"), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-am", "後の変更"))


def shift_initial(data: dict) -> None:
    for log in data["logs"]:
        log["initial"]["stock"] = 5


def only(data: dict, view) -> None:
    for log in data["logs"]:
        log["initial"] = view(log["initial"])
        for s in log["steps"]:
            s["after"] = view(s["after"])


def forget(steps: dict) -> dict:
    return {**steps, "steps": {k: v for k, v in steps["steps"].items() if k != "cancel"}}


OK, NG, NOT = "トレースの照合: stock 再現できた", "トレースの照合: stock 再現できない", "トレースの照合: stock 照らせなかった"
CASES: dict[str, dict] = {
    # 受入基準 1（書く値・段の数の読み違え）
    "読み違え: 2 段を 1 段で書いた": {"code": "racy", "model": "写したまま", "steps": ONE_STEPS, "rc": 1, "words": [NG, "再現できない: "], "sync": 0},
    "読み違え: 書く値が違う": {"code": "racy", "model": "safe", "rc": 1, "words": [NG, "reserve.write（"], "sync": 0},
    # 受入基準 2・4
    "正しいモデル: safe": {"code": "safe", "model": "safe", "rc": 0, "words": [OK, "照らしていないモデルの変数: seen", CASE], "sync": 0},
    "正しいモデル: 1 つの操作": {"code": "atomic", "model": "写したまま", "steps": ONE_STEPS, "rc": 0, "words": [OK, "状態を変えなかった段: reserve.read（"], "sync": 0},
    "正しいモデル: 排他を持つ": {"code": "locked", "model": "写したまま", "steps": ONE_STEPS, "rc": 0, "words": [OK], "sync": 0},
    # 受入基準 3 は、正しいモデルが反例を出すコード——照らした結果は再現できた、再検査はコードの不具合
    "正しいモデル: racy": {"code": "racy", "model": "racy", "rc": 0, "words": [OK], "sync": 1},
    # 受入基準 5
    "取り消しの値の読み違え": {"code": "cancel1", "model": "safe", "rc": 1, "words": [NG, "cancel（"], "sync": 0},
    "正しいモデル: cancel1": {"code": "cancel1", "model": "cancel1", "rc": 0, "words": [OK], "sync": 1},
    "取り消しを対応表に書き忘れた": {"code": "cancel1", "model": "safe", "edit": only_reserve, "table": forget, "rc": 4, "words": [NOT, "行為「Cancel」が、対応表の steps のどの式にも出ない"]},
    # 受入基準 6
    "初めの状態が合わない": {"code": "safe", "model": "safe", "edit": shift_initial, "rc": 4, "words": [NOT, "初めの状態がモデルの Init と合わない記録が 9 件"]},
    # 受入基準 7
    "記録の値を 1 つ壊す": {"code": "safe", "model": "safe", "edit": lambda d: set_last(d, 77), "rc": 1, "words": [NG, '"stock": 77']},
    "途中の状態だけを壊す": {"code": "safe", "model": "safe", "edit": lambda d: d["logs"][0]["steps"][1]["after"].update(stock=77), "rc": 1, "words": [NG, "の 2 段目 reserve.read"]},
    "記録の段の呼び出し手を壊す": {"code": "safe", "model": "safe", "edit": lambda d: d["logs"][0]["steps"][1].update(who="u1"), "rc": 1, "words": [NG, "の 2 段目 reserve.read"]},
    # 照らせなかった
    "ケースの記録が無い": {"code": "safe", "model": "safe", "edit": drop_case, "rc": 4, "words": [NOT, f"トレースのケース {CASE} の記録が無い"]},
    "ケースの段の順が違う": {"code": "safe", "model": "safe", "edit": reorder_case, "rc": 4, "words": [NOT, "段の順が、ケースの steps と違う"]},
    "記録しない入口がある": {"code": "safe", "model": "safe", "table": lambda t: {**t, "not_recorded": {"refund": "2 段に分かれているのに口が無い"}}, "rc": 4,
                    "words": [NOT, "記録していない入口 refund: 2 段に分かれているのに口が無い"]},
    "記録しない入口があっても、ほかの読み違えは止める": {"code": "racy", "model": "safe", "table": lambda t: {**t, "not_recorded": {"refund": "口が無い"}}, "rc": 1, "words": [NG, "記録していない入口 refund"]},
    "段が記録に出ない": {"code": "safe", "model": "safe", "edit": only_reserve, "rc": 4, "words": [NOT, "対応表の段 cancel が記録に 1 度も出ない"]},
    "段が対応表に無い": {"code": "safe", "model": "safe", "table": lambda t: {**t, "steps": {**{k: v for k, v in STAGED_STEPS.items() if k != "cancel"}, "undo": "Cancel(r.who)"}}, "rc": 4,
                 "words": [NOT, "記録の段 cancel が対応表に無い"]},
    "順を強制できない実装": {"code": "inside", "model": "写したまま", "steps": ONE_STEPS, "record_args": ("--step-timeout", "1"), "runs": 3, "rc": 4, "words": [NOT, f"捨てた実行 ケース {CASE}", "排他を待っているか"]},
    "記録の後に実装が変わった": {"code": "safe", "model": "safe", "after": change("app/stock.py", BODIES["cancel1"]), "rc": 4, "words": [NOT, "記録を取った後に実装のファイルが変わった: app/stock.py"]},
    "内側の段をほかの行為と共有する入口の書き忘れ": {"code": "cancel1", "model": SHARED, "edit": only_reserve, "table": forget, "rc": 4, "words": [NOT, "行為「Cancel」が、対応表の steps のどの式にも出ない"]},
    "実装の例外を注記に出す": {"code": "safe", "model": "safe", "rc": 0, "words": [OK, "注記: 実装の例外: reserve.write の OutOfStock"]},
    "行為のほかを変えたモデル": {"code": "safe", "model": MODELS["safe"].replace("Inv == stock >= 0 /\\ ", "Inv == "), "rc": 4, "words": [NOT, "弱めた違い: "]},
    "TLC の呼び方が無い": {"code": "safe", "model": "safe", "repo": {"CLAUDE.md": "# 正本\n"}, "rc": 4, "words": [NOT, "TLC を走らせられない"]},
    "指紋の無い記録（ほかの言語）": {"code": "safe", "model": "safe", "edit": lambda d: d.update(language="TypeScript") or (d.pop("files") and None), "rc": 0, "words": [OK, "実装のファイルの指紋が無い"]},
    "動かしたファイルが対応と違う": {"code": "safe", "model": "safe", "edit": lambda d: d.update(files={"app/__init__.py": d["files"]["app/__init__.py"]}), "rc": 4, "words": [NOT, "読み込んでいない対応のファイル: app/stock.py"]},
    "Python の記録に指紋が無い": {"code": "safe", "model": "safe", "edit": lambda d: d.pop("files") and None, "rc": 4, "words": [NOT, "読み込んでいない対応のファイル: app/stock.py"]},
    # 一歩が次の値を決めていない・値の種類が違う（1 パス目の指摘）
    "取り消しの在庫を書き忘れたモデル": {"code": "cancel1", "model": MODELS["safe"].replace(CANCEL, "  /\\ TRUE \\* FAKE:FORGET\n"), "rc": 1, "words": [NG, "の 1 段目 cancel（", "変数 stock の次の値を決めていない"]},
    "対応表の枝が次の値を決めていない": {"code": "cancel1", "model": "safe", "table": lambda t: t["steps"].update(cancel="Cancel(r.who) \\/ TRUE"), "rc": 1, "words": [NG, "の 1 段目 cancel（", "stock の次の値を決めていない"]},
    "値の種類の読み違え": {"code": "safe", "model": MODELS["safe"].replace("![u] = 0]", '![u] = "none"] \\* FAKE:KIND'), "rc": 1, "words": [NG, "モデルの値と記録の値の種類が違う"]},
    "種類の違う記録が 1 件あっても、ほかの読み違えを言う": {"code": "racy", "model": "safe", "edit": lambda d: d["logs"][-1]["initial"].update(stock="x"), "rc": 1, "words": [NG, "reserve.write（", "を TLC が最後まで調べていない"]},
    # 記録の 1 段がモデルの 2 歩
    "1 段に 2 歩を並べる": {"code": "safe", "model": "safe", "table": lambda t: t["steps"].update({"cancel": ["Cancel(r.who)", "NoChange"]}), "rc": 0, "words": [OK]},
    "1 段に 2 歩を並べても、後の値の違いは言う": {"code": "cancel1", "model": "safe", "table": lambda t: t["steps"].update({"cancel": ["Cancel(r.who)", "NoChange"]}), "rc": 1, "words": [NG, "Cancel(r.who) → NoChange"]},
    "陽性対照を作れない": {"code": "safe", "model": "safe", "table": lambda t: t.update(observe={"stock": "stock"}),
                  "edit": lambda d: [x.update(stock={"$tla": str(x["stock"])}) for log in d["logs"] for x in (log["initial"], *(s["after"] for s in log["steps"]))] and None, "rc": 4, "words": [NOT, "陽性対照）を作れない段: reserve.read, reserve.write, cancel"]},
    "式に DLT_ の名前を書く": {"code": "safe", "model": "safe", "table": lambda t: t["steps"].update({"cancel": "Cancel(r.who) \\/ stock = DLT_Logs[1].states[2].stock"}), "rc": 2, "words": ["DLT_"]},
    "steps の並びが空": {"code": "safe", "model": "safe", "table": lambda t: t["steps"].update({"cancel": []}), "rc": 2, "words": ["steps"]},
    # 判定できない
    "式にプライムを書く": {"code": "safe", "model": "safe", "table": lambda t: t["steps"].update({"cancel": "stock' = 1"}), "rc": 2, "words": ["プライム"]},
    "式に r.after を書く": {"code": "safe", "model": "safe", "table": lambda t: t["steps"].update({"cancel": "stock = r . after.stock"}), "rc": 2, "words": ["r.after"]},
    "observe が空": {"code": "safe", "model": "safe", "table": lambda t: t.update(observe={}), "rc": 2, "words": ["observe"]},
    "記録に observe の値が無い": {"code": "safe", "model": "safe", "edit": lambda d: d["logs"][2]["steps"][0]["after"].pop("held") and None, "rc": 2, "words": ["記録 3 件目の状態に"]},
    "記録の版が違う": {"code": "safe", "model": "safe", "edit": lambda d: d.update(format=2), "rc": 2, "words": ["format が 1 でない"]},
    "正本の対象でないモデル": {"code": "safe", "model": "safe", "repo": {f"docs/v2/spec/formal/stock/{n}": t for n, t in {"Stock.tla": SAVED, "README.md": readme()}.items()}, "rc": 2, "words": ["番号が最大の版"]},
}
CASES |= {
    "モデルと記録が同じ ASCII の外の文字を持つ": {"code": "safe", "model": tagged(MODELS["safe"], "café 品"), "repo": {f"{DIR}/Stock.tla": tagged(SAVED, "café 品")}, "table": lambda t: t["observe"].update(Tag="Tag"),
                               "edit": lambda d: [(s.update(args={"メモ": "在庫 café"}), [x.update(Tag="café 品") for x in (log["initial"], s["after"])]) for log in d["logs"] for s in log["steps"]] and None, "rc": 0, "words": [OK], "sync": 0},
    "モデルと記録の ASCII の外の文字が違う": {"code": "safe", "model": tagged(MODELS["safe"], "café 品"), "repo": {f"{DIR}/Stock.tla": tagged(SAVED, "café 品")}, "table": lambda t: t["observe"].update(Tag="Tag"),
                             "edit": lambda d: [[x.update(Tag="café 品") for x in (log["initial"], *(s["after"] for s in log["steps"]))] for log in d["logs"]] and d["logs"][1]["steps"][-1]["after"].update(Tag="cafè 品"), "rc": 1, "words": [NG]},
    "引数に読めない文字がある": {"code": "safe", "model": "safe", "edit": lambda d: [s.update(args={"memo": "在庫 \U0001F600"}) for log in d["logs"] for s in log["steps"]] and None, "rc": 0, "words": [OK]},
}
DEAF = "UTF-8 で読んでいない"


def spoken(tag: str, marks: str, seen: str | None = None, last: str | None = None, extra: str = "", **more) -> dict:
    """`Tag` を持つモデルと、それを照らす記録（`seen`。最後の段だけ `last`）。`extra` はモデルに足す定義。"""
    def edit(d: dict) -> None:
        for log in d["logs"]:
            for x in (log["initial"], *(s["after"] for s in log["steps"])):
                x.update(Tag=seen or tag)
        d["logs"][1]["steps"][-1]["after"].update(Tag=last or seen or tag)
    model, saved = (tagged(m, tag).replace("Tag ==", extra + "Tag ==") for m in (MODELS["safe"], SAVED))
    return {"code": "safe", "model": model.replace("FAKE:BOTH", f"FAKE:BOTH {marks}"), "table": lambda t: t["observe"].update(Tag="Tag"), "edit": edit,
            **more, "repo": {f"{DIR}/Stock.tla": saved, **more.get("repo", {})}}


def outside(case: dict) -> dict:
    """モジュールの前と後ろに、TLC が読まない文章を足す。"""
    def noted(text: str) -> str:
        return 'memo: 2" 管\n' + text + 'notes: a 5" pipe 品\nsecond "line"\n'
    return {**case, "model": noted(case["model"]), "repo": {name: noted(text) for name, text in case["repo"].items()}}


OTHER_CFG = {f"{DIR}/Stock.cfg": CFG.replace('"u2"}', '"u2"}\nCONSTANT Other = "è"')}
CASES |= {
    "モジュールの外の文章に、対のない引用符がある": outside(spoken("é", "", rc=0, words=[OK])),
    "文字列に生のタブがある": spoken("品\t", "", rc=0, words=[OK]),
    "設定に ASCII の外の文字がある": spoken("é", "", extra="CONSTANT Other\n", repo=OTHER_CFG, rc=0, words=[OK]),
}
FAKE_ONLY: dict[str, dict] = {
    # 既定の文字コードが ASCII の Java（#2139）
    "ASCII の Java で、文字の違いを言う": spoken("café 品", "FAKE:ASCII", last="cafè 品", rc=1, words=[NG]),
    "ASCII の Java で、同じ文字を再現できたと言う": spoken("café 品", "FAKE:ASCII", rc=0, words=[OK]),
    "利用者の _JAVA_OPTIONS に ASCII がある": spoken("café 品", "FAKE:ASCII FAKE:HEAP", last="cafè 品", env={"_JAVA_OPTIONS": "-Xmx77m -Dfile.encoding=US-ASCII"}, rc=1, words=[NG]),
    "UTF-8 の指定が届かない Java で、文字が違う": spoken("café 品", "FAKE:ASCII FAKE:DEAF", last="cafè 品", rc=4, words=[NOT, DEAF]),
    "UTF-8 の指定が届かない EUC-JP の Java で、文字が違う": spoken("係品", "FAKE:ASCII FAKE:DEAF FAKE:EUCJP", last="俊哉", rc=4, words=[NOT, DEAF]),
    "UTF-8 の指定が届かない CESU-8 の Java で、絵文字が違う": spoken("\U0001F600", "FAKE:ASCII FAKE:DEAF FAKE:CESU8", last="\U0001F601", rc=4, words=[NOT, DEAF]),
    "UTF-8 の指定が届かない Java で、モデルだけが ASCII の外の文字を持つ": spoken("abc", "FAKE:ASCII FAKE:DEAF", extra='Other == "è"\n', rc=4, words=[NOT, DEAF]),
    "UTF-8 の指定が届かない Java で、記録だけが ASCII の外の文字を持つ": spoken("abc", "FAKE:ASCII FAKE:DEAF", last="品", rc=4, words=[NOT, DEAF]),
    "UTF-8 の指定が届かない Java で、設定だけが ASCII の外の文字を持つ": spoken("abc", "FAKE:ASCII FAKE:DEAF", repo=OTHER_CFG, rc=4, words=[NOT, DEAF]),
    "設定だけを ASCII で読む TLC（v1.8.0）": spoken("abc", "FAKE:ASCII FAKE:DEAF FAKE:WIDE", repo=OTHER_CFG, rc=4, words=[NOT, DEAF]),
    "設定が ASCII だけなら、v1.8.0 は照らせる": spoken("café 品", "FAKE:ASCII FAKE:DEAF FAKE:WIDE", last="cafè 品", rc=1, words=[NG]),
    "UTF-8 の指定が届かない Java で、注釈だけが ASCII の外の文字を持つ": spoken("abc", "FAKE:ASCII FAKE:DEAF", extra='\\* "è" は使わない\n', rc=4, words=[NOT, DEAF]),
    "2.19 が読めない文字を、モデルが綴りで書く": spoken("\\\\u{5728}庫", "", seen="在庫", rc=0, words=[OK]),
    "TLC が失敗する": {"code": "safe", "model": MODELS["safe"].replace("FAKE:BOTH", "FAKE:BOTH FAKE:FAIL"), "rc": 4, "words": [NOT, "TLC が最後まで調べていない（終了コード 75", "Attempted to compare"]},
    "陽性対照の回で TLC が止まる": {"code": "safe", "model": MODELS["safe"].replace("FAKE:BOTH", "FAKE:BOTH FAKE:BIG"), "rc": 4, "words": [NOT, "TLC が止まった段: reserve.read, reserve.write, cancel", "a number this big"]},
    "読める文字の広い TLC で、モデルと記録が同じ漢字を持つ": {"code": "safe", "model": tagged(MODELS["safe"], "在庫").replace("FAKE:BOTH", "FAKE:BOTH FAKE:WIDE"), "repo": {f"{DIR}/Stock.tla": tagged(SAVED, "在庫")},
                                     "table": lambda t: t["observe"].update(Tag="Tag"), "edit": lambda d: [x.update(Tag="在庫") for log in d["logs"] for x in (log["initial"], *(s["after"] for s in log["steps"]))] and None, "rc": 0, "words": [OK]},
    "取り消しの在庫を書き忘れたモデル（v1.8.0 の文面）": {"code": "cancel1", "model": MODELS["safe"].replace(CANCEL, "  /\\ TRUE \\* FAKE:FORGET FAKE:WIDE\n"), "rc": 1, "words": [NG, "の 1 段目 cancel（", "変数 stock の次の値を決めていない"]},
    "TLC が終わらない": {"code": "safe", "model": MODELS["safe"].replace("FAKE:BOTH", "FAKE:BOTH FAKE:SLOW"), "args": ("--timeout", "1"), "rc": 4, "words": [NOT, "時間切れ"]},
}
# 本物の TLC だけで見る形: モデル値の利用者・Spec 形の設定・式の観測・日本語の文字列
REAL_ONLY: dict[str, dict] = {
    "モデル値の利用者（宣言されていない）と SPECIFICATION": {
        "code": "safe", "model": MODELS["safe"].replace("Qty == [u1 |-> 1, u2 |-> 2]", "First == CHOOSE u \\in Users : TRUE\nQty == [u \\in Users |-> IF u = First THEN 1 ELSE 2]")
        .replace('stock + held["u1"] + held["u2"] = 2', "TRUE").replace("====\n", "Spec == Init /\\ [][Next]_<<stock, held, seen>>\n====\n"),
        "saved": SAVED.replace("Qty == [u1 |-> 1, u2 |-> 2]", "First == CHOOSE u \\in Users : TRUE\nQty == [u \\in Users |-> IF u = First THEN 1 ELSE 2]")
        .replace('stock + held["u1"] + held["u2"] = 2', "TRUE"),
        "cfg": "CONSTANT Users = {u1, u2}\nINIT Init\nNEXT Next\nINVARIANT Inv\n",
        "edit": lambda d: [log.update(initial={**log["initial"], "held": pairs(log["initial"]["held"])}, steps=[{**s, "after": {**s["after"], "held": pairs(s["after"]["held"])}} for s in log["steps"]]) for log in d["logs"]] and None,
        "table": lambda t: t.update(model_values=["u1", "u2"]), "rc": 0, "words": [OK]},
    "式で照らす状態と、日本語の引数": {"code": "safe", "model": "safe", "table": lambda t: t["observe"].update(total='stock + held["u1"] + held["u2"]'),
                          "edit": lambda d: [(s.update(args={"メモ": "引当 \\ \"1\"\n"}), [x.update(total=2) for x in (log["initial"], s["after"])]) for log in d["logs"] for s in log["steps"]] and None, "rc": 0, "words": [OK]},
    "式で照らす状態が違う": {"code": "safe", "model": "safe", "table": lambda t: t["observe"].update(total='stock + held["u1"] + held["u2"] + 1'),
                    "edit": lambda d: [x.update(total=3 if x is log["initial"] else 2) for log in d["logs"] for x in (log["initial"], *(s["after"] for s in log["steps"]))] and None, "rc": 1, "words": [NG]},
    "値の種類が合わない": {"code": "safe", "model": "safe", "edit": lambda d: set_last(d, "77"), "rc": 1, "words": [NG, "種類が違う"]},
    "式に r の後の状態を別の書き方で書く": {"code": "cancel1", "model": "safe", "table": lambda t: t["steps"].update({"cancel": 'Cancel(r.who) \\/ (stock # r["after"].stock /\\ NoChange)'}), "rc": 4, "words": [NOT, "TLC が最後まで調べていない"]},
    "逆斜線と改行を含む文字列": {"code": "safe", "model": "safe", "table": lambda t: t["observe"].update(tag='"a\\\\b\\n\\t\\"c"'),
                     "edit": lambda d: [x.update(tag='a\\b\n\t"c') for log in d["logs"] for x in (log["initial"], *(s["after"] for s in log["steps"]))] and None, "rc": 0, "words": [OK]},
    "大きい整数の状態": {"code": "safe", "model": "safe", "table": lambda t: t.update(observe={"stamp": "2147483000 + stock"}), "edit": lambda d: only(d, lambda x: {"stamp": 2147483000 + x["stock"]}), "rc": 0, "words": [OK]},
    "1 人が 1 回だけ呼べるモデル（times）": {"code": "safe", "model": ONCE, "adapter": ADAPTER.replace('"steps": ["read", "write"]}', '"steps": ["read", "write"], "times": 1}'), "rc": 0, "words": [OK], "sync": 0},
    "1 人が 1 回だけ呼べるモデル（times を書かない）": {"code": "safe", "model": ONCE, "rc": 1, "words": [NG]},
    "名前順では Init より前に来る初めの条件": {"code": "atomic", "model": BOUNDED, "steps": ONE_STEPS, "repo": {f"{DIR}/Stock.tla": BOUNDED, f"{DIR}/Stock.cfg": CFG.replace("INIT Init\nNEXT Next\n", "SPECIFICATION Spec\n")}, "rc": 0, "words": [OK], "sync": 0},
    "真偽だけの状態": {"code": "safe", "model": "safe", "table": lambda t: t.update(observe={"empty": "stock = 0"}), "edit": lambda d: only(d, lambda x: {"empty": x["stock"] == 0}), "rc": 0, "words": [OK]},
    "集合だけの状態": {"code": "safe", "model": "safe", "table": lambda t: t.update(observe={"having": "{u \\in Users : held[u] > 0}"}),
                "edit": lambda d: only(d, lambda x: {"having": {"$set": [u for u, q in x["held"].items() if q]}}), "rc": 0, "words": [OK]},
    "モデルが s・r・NoChange・Len という名前を持つ": {"code": "atomic", "model": NAMED, "steps": ONE_STEPS, "repo": {f"{DIR}/Stock.tla": NAMED}, "rc": 0, "words": [OK], "sync": 0},
    "段を 2 回に分けて確定する実装の、忠実なモデル": {"code": "split", "model": SPLIT, "steps": SPLIT_STEPS, "rc": 0, "words": [OK], "sync": 1},
    "段を 2 回に分けて確定する実装の、値の読み違え": {"code": "split", "model": SPLIT.replace("WriteHeld(u) ==\n  /\\ seen[u] = -5\n", "WriteHeld(u) ==\n  /\\ seen[u] = -5\n  /\\ u # u\n"), "steps": SPLIT_STEPS, "rc": 1, "words": [NG]},
    "Spec が EXTENDS の先にある": {"code": "atomic", "model": SPECED, "steps": ONE_STEPS, "rc": 0, "words": [OK], "sync": 0, "repo": {
        f"{DIR}/README.md": readme("`Reserve` → `app/stock.py::reserve`、`Cancel` → `app/stock.py::cancel`", controls="`Broken.tla`・`Broken.cfg`", models="`MC.tla`・`MC.cfg`・`Stock.tla`"),
        f"{DIR}/MC.tla": "---- MODULE MC ----\nEXTENDS Stock\n====\n", f"{DIR}/MC.cfg": CFG.replace("INIT Init\nNEXT Next\n", "SPECIFICATION Spec\n"), f"{DIR}/Stock.cfg": None, f"{DIR}/Stock.tla": SPECED}},
}


def pairs(held: dict) -> dict:
    return {"$map": [[k, v] for k, v in held.items()]}


def expect(name: str, case: dict, result: tuple[int, str]) -> str | None:
    rc, out = result
    lines = out.strip().splitlines()
    if rc != case["rc"] or any(w not in out for w in case["words"]):
        return f"{name}: 期待 {case['rc']}・{case['words']} / 実際 {rc}\n{out[-1800:]}"
    if rc != 2 and lines[-1] != {0: OK, 1: NG, 4: NOT}[rc]:
        return f"{name}: 最後の行が計画に写す行でない: {lines[-1]!r}"
    return None


# ---- formal-sync.py の check・touched ------------------------------------------------------------------------------------------------
RERUN = "形式検査の再検査: stock "
CHECKS = {
    # 名前: (中間表現, 計画の行, 終了コード, 語, 出ない語)
    "照合の行が無い": ({"docs/v1/spec/spec_ir.json": ir(feature())}, [RERUN + "反例なし"], 1, "「トレースの照合: stock <結果>」の行が無い", None),
    "再現できない": ({}, [RERUN + "反例なし", NG], 1, "コードのモデルを今のコードに合わせて書き直し", None),
    "再現できた": ({}, [RERUN + "反例なし", "- " + OK], 0, "記録との照合は 再現できた", None),
    "再現できたが、コードの不具合": ({}, [RERUN + "反例あり（コードの不具合）", OK], 1, "コードを直して走らせ直し", None),
    "照らせなかったが、コードの不具合": ({}, [RERUN + "反例あり（コードの不具合）", NOT], 1, "コードを直して走らせ直し", None),
    "照らせなかった": ({}, [RERUN + "反例なし", NOT], 0, "PR コメントで渡し、関門が確かめる", None),
    "再検査が判定できなかったでも、再現できないは止める": ({}, [RERUN + "判定できなかった", NG], 1, "記録との照合が 再現できない", None),
    "照合の行が 2 本": ({}, [RERUN + "反例なし", OK, NOT], 1, "照合の行が 2 本", None),
    "照合の値が違う": ({}, [RERUN + "反例なし", "トレースの照合: stock たぶん"], 1, "のどれでもない", None),
    "照合の行がコードフェンスの中": ({}, [RERUN + "反例なし", "```", OK, "```"], 1, "の行が無い", None),
    "トレースのケースが無い機能": ({"docs/v1/spec/spec_ir.json": ir(feature(trace=False))}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
    "中間表現が無い": ({"docs/v1/spec/spec_ir.json": None}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
    "トレースのケースが別の対象を指す": ({"docs/v1/spec/spec_ir.json": ir(feature()).replace('"formal": "stock"', '"formal": "other"')}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
    "後の版が機能を置き換えてケースを消した": ({"docs/v2/spec/spec_ir.json": json.dumps({"features": [feature(trace=False)]})}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
    "後の版が足したケース": ({"docs/v1/spec/spec_ir.json": ir(feature(trace=False)), "docs/v2/spec/spec_ir.json": json.dumps({"features": [feature()]})}, [RERUN + "反例なし"], 1, "の行が無い", None),
    "版を重ねられない（トレースのケースがある）": ({"docs/v3/spec/spec_ir.json": ir(feature())}, [RERUN + "反例なし", OK], 2, "版を重ねられない", None),
    "版を重ねられない（ケースは別の対象を指す）": ({"docs/v1/spec/spec_ir.json": ir(feature()).replace('"formal": "stock"', '"formal": "other"'), "docs/v2/spec/spec_ir.json": "{"}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
    "版を重ねられない（trace という名前の入力だけ）": ({"docs/v1/spec/spec_ir.json": ir(feature(trace=False)).replace('"qty"', '"trace"'), "docs/v2/spec/spec_ir.json": "{"}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
    "読めない版がこの対象を指しうる": ({"docs/v1/spec/spec_ir.json": ir(feature(trace=False)), "docs/v2/spec/spec_ir.json": ir(feature())[:-1]}, [RERUN + "反例なし", OK], 2, "版を重ねられない", None),
    "版を重ねられない（トレースのケースが無い）": ({"docs/v1/spec/spec_ir.json": ir(feature(trace=False)), "docs/v3/spec/spec_ir.json": "{"}, [RERUN + "反例なし"], 0, "反例なし", "照合"),
}


def run_check(bench: Bench, name: str, body: Path | None = None) -> tuple[int, str]:
    extra, lines, *_ = CHECKS[name]
    repo = bench.repo("safe", extra)
    plan = bench.tmp / f"plan-{bench.count}.md"
    plan.write_text("# 計画\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    base = git(repo, bench.env, "rev-parse", "HEAD~1").strip()
    return bench.run(repo, (body or bench.good) / "formal-sync.py", "check", plan, base, "--spec-loop", bench.spec)


def check_ok(name: str, result: tuple[int, str]) -> bool:
    _, _, code, word, absent = CHECKS[name]
    return result[0] == code and word in result[1] and (absent is None or absent not in result[1])


# ---- 個別の確かめ ----------------------------------------------------------------------------------------------------------------------

def test_record(bench: Bench, body: Path | None = None) -> None:
    data, out, _ = bench.record("safe", 8, ADAPTER, body)
    runs = [log["run"] for log in data["logs"]]
    check("ケースの全部と乱数の順の件数", runs == [f"ケース {CASE}"] + [f"乱数の順 {i}" for i in range(1, 9)], repr(runs))
    case = data["logs"][0]
    check("ケースの段の順のとおり", [[s["call"], s["step"]] for s in case["steps"]] == [["first", "reserve.read"], ["second", "reserve.read"], ["first", "reserve.write"], ["second", "reserve.write"]], repr(case))
    check("段の後の状態を、全部が止まっている間に読む", [s["after"]["stock"] for s in case["steps"]] == [2, 2, 1, 1] and case["initial"] == {"stock": 2, "held": {"u1": 0, "u2": 0}}, repr(case))
    check("実装の例外を残す", case["steps"][-1].get("raised", "").startswith("OutOfStock"), repr(case["steps"][-1]))
    steps = {s["step"] for log in data["logs"] for s in log["steps"]}
    check("口の無い入口は、呼び出し全部を 1 段", steps == {"reserve.read", "reserve.write", "cancel"}, repr(steps))
    first = [log["steps"] for log in data["logs"][1:]]
    check("どの入口も、最初の呼び出し手の 1 回目に順に出る", [next(s["step"].split(".")[0] for s in log if s["call"] == "u1-1") for log in first] == ["reserve", "cancel"] * 4, "")
    # 口の無い入口を番が来るまで始めない——取り消しが状態を変えるのは、自分の段だけ
    for log in data["logs"]:
        before = log["initial"]
        for s in log["steps"]:
            if s["step"] == "reserve.read":
                check("読む段の間に、始めていない呼び出しが状態を変えない", s["after"] == before, repr(log))
            other = "u2" if s["who"] == "u1" else "u1"
            check("段の間に動くのは 1 つの呼び出しだけ", s["after"]["held"][other] == before["held"][other], repr(log))
            before = s["after"]
    check("動かした実装のファイルの指紋", set(data["files"]) == {"app/__init__.py", "app/stock.py"}, repr(data["files"]))
    check("同じ seed なら同じ記録", bench.record("safe", 8, ADAPTER, body, "--seed", "2129")[0]["logs"] == data["logs"])
    check("seed を変えれば違う記録", bench.record("safe", 8, ADAPTER, body, "--seed", "1")[0]["logs"] != data["logs"])


def test_times(bench: Bench, body: Path | None = None) -> None:
    data, _, _ = bench.record("safe", 12, ADAPTER.replace('"steps": ["read", "write"]}', '"steps": ["read", "write"], "times": 1}'), body)
    most = [sum(s["step"] == "reserve.read" and s["who"] == who for s in log["steps"]) for log in data["logs"] for who in ("u1", "u2")]
    cancels = [sum(s["step"] == "cancel" and s["who"] == who for s in log["steps"]) for log in data["logs"] for who in ("u1", "u2")]
    check("times の回数まで（ほかの入口は限らない）", max(most) == 1 and max(cancels) > 1, f"{most} {cancels}")


def blocked(bench: Bench, code: str, adapter: str = ADAPTER, body: Path | None = None) -> str:
    data, _, _ = bench.record(code, 2, adapter, body, "--step-timeout", "1")
    return " / ".join(f"{b['run']}: {b['why']}" for b in data["blocked"])


def test_blocked(bench: Bench, body: Path | None = None) -> None:
    data, out, _ = bench.record("inside", 2, ADAPTER, body, "--step-timeout", "1")
    check("排他を待つ実行を捨てて言う", all(log["case"] != CASE for log in data["logs"]) and "1 秒のうちに次の段にも終わりにも来ない" in blocked(bench, "inside", ADAPTER, body) and "捨てた実行: ケース" in out, out)
    said = blocked(bench, "exclusive", ADAPTER.replace("connect(DB)\n    try:", "connect(DB, timeout=0.1)\n    try:"), body)
    check("段の後の observe が失敗した実行だけを捨てる", "observe() が失敗した（OperationalError" in said, said)
    check("口を呼ばない実装", "段の口を 1 回も呼ばずに終わった" in blocked(bench, "no-gate", ADAPTER, body))
    check("steps に無い段の口", "steps に無い段 'write' の口" in blocked(bench, "safe", ADAPTER.replace('"steps": ["read", "write"]},', '"steps": ["read"]},'), body))
    check("steps の無い入口が口を呼ぶ", "入口に steps が無い" in blocked(bench, "safe", ADAPTER.replace(', "steps": ["read", "write"]},', "},"), body))
    check("ケースの段の順と合わない", "段 'write' でなく 'read' に来た" in blocked(bench, "safe", ADAPTER.replace('"steps": [["first", "read"], ["second", "read"]', '"steps": [["first", "write"], ["second", "read"]'), body))
    # 口が無い・壊れている入口は、対応表の not_recorded でなくても黙って通らない（上は record、下は match の `blocked`）


def test_refusals(bench: Bench) -> None:
    repo = bench.repo("safe")
    where = bench.tmp / "refuse"
    where.mkdir()
    adapter = where / "adapter.py"
    adapter.write_text(ADAPTER, encoding="utf-8")
    script = bench.good / "formal-trace.py"

    def refused(name: str, word: str, *args) -> None:
        rc, out = bench.run(repo, script, *args)
        check(f"断る: {name}", rc == 2 and word in out, f"{rc} {out[-600:]}")

    refused("作業ツリーの中に書く", "作業ツリーの中", "record", adapter, "--out", repo / "record.json")
    check("断ったら書かない", not (repo / "record.json").exists())
    refused("件数が 0", "--runs", "record", adapter, "--out", where / "r.json", "--runs", "0")
    refused("アダプタが無い", "アダプタ", "record", where / "none.py", "--out", where / "r.json")
    for name, old, new, word in [("reset が無い", "def reset():", "def reset_():", "reset() が無い"), ("CALLERS が空", 'CALLERS = ["u1", "u2"]', "CALLERS = []", "CALLERS"),
                                 ("times が 0", '"steps": ["read", "write"]}', '"steps": ["read", "write"], "times": 0}', "times が 1 以上"),
                                 ("ケースが無い入口を指す", '["u1", "reserve", {}]', '["u1", "order", {}]', f"ケース {CASE}"), ("小数を返す", '"stock": db.execute', '"x": 1.5, "stock": db.execute', "記録に書けない"),
                                 ("実装を読み込めない", "from app import stock", "from app import nothing", "アダプタが動かない")]:
        adapter.write_text(swap(ADAPTER, old, new), encoding="utf-8")
        refused(name, word, "record", adapter, "--out", where / "r.json", "--runs", "1")
    refused("match の引数が足りない", "--record", "match", DIR, "--spec-loop", bench.spec)
    refused("理由が空", "理由", "match", DIR, "--not-recorded", " ")
    refused("理由と記録の両方", "一緒に使えない", "match", DIR, "--not-recorded", "x", "--map", adapter)
    refused("モデルが無い", "README.md", "match", "docs/none", "--not-recorded", "x")
    rc, out = bench.run(repo, script, "match", DIR, "--not-recorded", "TypeScript の実装で、\n記録を用意していない")
    check("記録が無ければ理由つきで照らせなかった", rc == 4 and out.splitlines() == ["照らせなかった理由: TypeScript の実装で、 記録を用意していない", NOT], out)


def test_touched(bench: Bench) -> None:
    for trace, word in ((True, f"記録との照合が要る: stock（トレースのケース {CASE}）"), (False, None)):
        repo = bench.repo("safe", {"docs/v1/spec/spec_ir.json": ir(feature(trace))})
        rc, out = bench.run(repo, bench.good / "formal-sync.py", "touched", git(repo, bench.env, "rev-parse", "HEAD~1").strip(), "--spec-loop", bench.spec)
        check("touched が照合の要る対象を言う", rc == 0 and "触れたモデル: stock" in out and (word in out if word else "照合" not in out), out)


def roundtrip_P1(module, seed: int, count: int = 400) -> None:
    """性質 P1: 記録の値を TLA+ に書いて、テストの側の読み手（READER）で読み戻すと元の値。綴り（\\u{16 進}）になるのは対のないサロゲートだけ。
    性質 P2: `spelled` の結果は読めない文字を含まず、綴りを文字へ戻すと元の文に戻り、読める文字は綴りにしない。"""
    scope: dict = {}
    exec(READER, scope)  # noqa: S102 — このファイルの中の文字列
    rng = random.Random(seed)
    letters = 'ab"\\u{} \n\t\x01在庫é品\U0001F600\uF600\ud800'

    def text() -> str:
        if rng.random() < .2:
            return "u1"
        if rng.random() < .03:
            return "\\u{5728}"
        return "".join(rng.choice(letters) for _ in range(rng.randint(0, 12)))

    def value(depth: int):
        kind = rng.randint(0, 6 if depth else 2)
        if kind == 0:
            return rng.choice([0, -1, rng.randint(-(2 ** 31) + 1, 2 ** 31 - 1)])
        if kind == 1:
            return rng.random() < 0.5
        if kind == 2:
            return text()
        if kind == 3:
            return [value(depth - 1) for _ in range(rng.randint(0, 3))]
        if kind == 4:
            return {rng.choice([text, lambda: rng.choice(["stock", "held_1"])])(): value(depth - 1) for _ in range(rng.randint(0, 3))}
        if kind == 5:
            return {"$map": [[k, value(depth - 1)] for k in {key() for key in [rng.choice([text, lambda: rng.randint(-5, 5)])] for _ in range(rng.randint(0, 3))}]}
        return {"$set": [key() for key in [rng.choice([text, lambda: rng.randint(-5, 5)])] for _ in range(rng.randint(0, 3))]}

    def plain(v):
        """期待の値（読み手と同じ姿）。空の対応と空の並びは TLA+ では同じもの。"""
        if isinstance(v, list):
            return [plain(x) for x in v]
        if isinstance(v, dict):
            if set(v) == {"$set"}:
                return ("set", frozenset(map(spell, v["$set"])))
            items = v["$map"] if set(v) == {"$map"} else v.items()
            return {spell(k): plain(x) for k, x in items} or []
        return spell(v)

    def spell(v):
        return ("name", v) if v in values else v

    def decoded(v):
        """読み手が返した値の、対のないサロゲートの綴り（\\u{16 進}）だけを文字へ戻す。"""
        if isinstance(v, str):
            return re.sub(r"\\u\{(d[89a-f][0-9a-f]{2})\}", lambda m: chr(int(m.group(1), 16)), v)
        if isinstance(v, list):
            return [decoded(x) for x in v]
        if isinstance(v, dict):
            return {decoded(k): decoded(x) for k, x in v.items()}
        if isinstance(v, tuple) and v[0] == "set":
            return ("set", frozenset(map(decoded, v[1])))
        return v

    def unwritable(v) -> bool:
        """元から綴りと区別できない並びを含むか。"""
        return "\\u{" in v if isinstance(v, str) else any(map(unwritable, v)) if isinstance(v, list) else any(unwritable(x) for p in v.items() for x in p) if isinstance(v, dict) else False

    def same(a, b) -> bool:
        if type(a) is not type(b):
            return False
        if isinstance(a, dict):
            return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
        return all(map(same, a, b)) and len(a) == len(b) if isinstance(a, list) else a == b

    for n in range(count):
        v = value(3)
        values = frozenset(rng.choice([(), ("u1",)]))
        try:
            written = module.tla(v, values)
        except module.Broken:
            check("P1 断るのは、綴りと区別できない文字列だけ", unwritable(v), f"seed {seed}・{n} 件目: {v!r}")
            continue
        check("P1 綴りと区別できない文字列は断る", not unwritable(v), f"seed {seed}・{n} 件目: {v!r}")
        try:
            back = scope["read_tla"](written)
        except (ValueError, IndexError) as e:
            raise AssertionError(f"P1（seed {seed}・{n} 件目）: {v!r} → {written!r} が読めない（{e}）") from None
        back = decoded(back)
        check("P1 往復", same(back, plain(v)), f"seed {seed}・{n} 件目: {v!r} → {written!r} → {back!r}")
        # 本物の TLC 2.19 で 1 文字ずつ確かめた文字
        source = "".join(rng.choice('ab"\\\n\x01\x7f\x80éÿ庫品\u0180\uffff' "在済\u0100\u0101\u017f\u2028\u3042\U0001F600") for _ in range(12))
        out = module.spelled(source)
        check("P2 読めない文字を残さない", not set(out) & set("在済\u0100\u0101\u017f\u2028\u3042\U0001F600"), f"seed {seed}・{n} 件目: {source!r} → {out!r}")
        spells = re.findall(r"\\\\u\{([0-9a-f]+)\}", out)
        check("P2 読める文字は綴りにしない", all(chr(int(s, 16)) in "在済\u0100\u0101\u017f\u2028\u3042\U0001F600" for s in spells), f"seed {seed}・{n} 件目: {source!r} → {out!r}")
        check("P2 戻すと元の文", re.sub(r"\\\\u\{([0-9a-f]+)\}", lambda m: chr(int(m.group(1), 16)), out) == source, f"seed {seed}・{n} 件目: {source!r} → {out!r}")


def test_static(trace: str) -> None:
    module, sync = load(SCRIPTS / "formal-trace.py", "formal_trace"), load(SCRIPTS / "formal-sync.py", "formal_sync_static")
    check("行の頭と結果の名前が formal-sync.py と同じ", [getattr(module, n) == getattr(sync, n) for n in ("TRACE_KEY", "REPRODUCED", "NOT_REPRODUCED", "NOT_LIT")] == [True] * 4)
    guide, main_guide = (REFERENCES / "formal-trace.md").read_text(encoding="utf-8"), (REFERENCES / "formal-sync.md").read_text(encoding="utf-8")
    for word in ("コードより広いモデル", "記録に出ない実行", "対応表の誤り", "名前の無い段"):
        check(f"受入基準 9: formal-sync.md が落とせないもの「{word}」を書く", word in main_guide)
    check("受入基準 9: 関門の確かめを残すと書く", "関門の確かめを省かない" in main_guide)
    for word in (module.REPRODUCED, module.NOT_REPRODUCED, module.NOT_LIT, module.TRACE_KEY, "not_recorded", "NoChange", "--not-recorded"):
        check(f"formal-trace.md が「{word}」を書く", word in guide)
    kept = [line for line in trace.split("守る:")[1].split("守らない（")[0].splitlines() if line.startswith("| **")]
    check("変異の数は docstring の「守ること」の行の数以上", len(MUTATIONS) >= len(kept), f"{len(MUTATIONS)} / {len(kept)}")
    for number in range(1, len(kept) + 1):
        check(f"守ること {number} に変異がある", any(m[0].startswith(f"{number}. ") for m in MUTATIONS))


# (名前（守ることの番号で始める）, 壊す前, 壊した後, 殺すもの——CASES の名前か、確かめの関数)
MUTATIONS: list[tuple[str, str, str, object]] = [
    ("1. 段の後の状態を照らさない", """DLT_Here == DLT_j > 1 \\\\/ DLT_Same(DLT_Logs[DLT_k].states[DLT_i])",\n""", """DLT_Here == TRUE",\n""", "記録の値を 1 つ壊す"),
    ("1. 合わない状態から先へ進む", """        "  /\\\\ DLT_Here",\n""", "", "途中の状態だけを壊す"),
    ("2. 段の名前を見ない", "-> ({renamed(expression)})", "-> (DLT_NoChange)", "正しいモデル: safe"),
    ("3. 初めの状態の食い違いを再現できないにする", "        if n in reached and n not in stuck and (", "        reached.setdefault(n, 1)\n        if n not in stuck and (", "初めの状態が合わない"),
    ("3. 初めの状態の食い違いを言わない", "    if off:\n        reasons.append", "    if False:\n        reasons.append", "初めの状態が合わない"),
    ("4. 口の無い入口を、初めに始める", "    steps = []\n\n    def take(", "    steps = []\n    for c in (x for chain in chains.values() for x in chain):\n        if not c.entry.get(\"steps\"):\n            c.started = True\n            threading.Thread(target=c.body, daemon=True).start()\n            import time; time.sleep(0.2)\n\n    def take(", test_record),
    ("5. 捨てた実行を言わない", """    reasons += [f"順を強制できずに捨てた実行 {b['run']}: {b['why']}" for b in data["blocked"]]\n""", "", "順を強制できない実装"),
    ("5. 捨てた実行を記録に残さない", "                blocked.append({\"run\": job[\"run\"], \"why\": result[\"blocked\"]})\n", "", test_blocked),
    ("6. ケースの記録を求めない", "        return f\"仕様のトレースのケース {cid} の記録が無い{why}\"\n", "        return None\n", "ケースの記録が無い"),
    ("6. ケースの段の順を見ない", "        if steps[:len(wanted)] != wanted:\n", "        if False:\n", "ケースの段の順が違う"),
    ("7. 対応表に無い行為を言わない", "    missed = uncovered(", "    missed = [] and uncovered(", "取り消しを対応表に書き忘れた"),
    ("7. 段に分けた行為の内側を数えない", "({a} | (inner[a] - {w", "({a} | (set() - {w", "正しいモデル: safe"),
    ("7. 共有する内側の段も数える", " - {w for b in actions if b != a for w in {b} | inner[b]}", "", "内側の段をほかの行為と共有する入口の書き忘れ"),
    ("5. observe の失敗で全部を捨てる", "            raise Unforced(f\"{current.label()}の段 {step} の後に", "            raise Broken(f\"{current.label()}の段 {step} の後に", test_blocked),
    ("8. 記録に出ない段を言わない", "    reasons += [f\"対応表の段 {name} が記録に 1 度も出ない\" for name in steps if name not in played]\n", "", "段が記録に出ない"),
    ("8. 対応表に無い段を言わない", "    reasons += [f\"記録の段 {name} が対応表に無い\" for name in sorted(played - set(steps))]\n", "", "段が対応表に無い"),
    ("9. 壊した写しを足さない・見ない", "if reached.get(n, 0) > len(made[\"steps\"])]:", "if False]:", "control"),
    ("9. 止まった写しを言わない", "    if halted := [", "    if False and [", "陽性対照の回で TLC が止まる"),
    ("9. 作れない写しを言わない", "    if bare := [", "    if False and [", "陽性対照を作れない"),
    ("10. 記録の後の変更を見ない", "    if changed:\n", "    if False:\n", "記録の後に実装が変わった"),
    ("11. 記録しない入口を数えない", "    reasons += [f\"記録していない入口 {name}: {why}\" for name, why in skipped.items()]\n", "", "記録しない入口がある"),
    ("12. 理由があれば再現できないを消す", "    result = NOT_REPRODUCED if failures else NOT_LIT if reasons else REPRODUCED\n", "    result = NOT_LIT if reasons else NOT_REPRODUCED if failures else REPRODUCED\n", "記録しない入口があっても、ほかの読み違えは止める"),
    ("13. 式のプライムを通す", "if \"'\" in expression or ", "if ", "式にプライムを書く"),
    ("13. 式の r.after を通す", "\\br\\s*\\.\\s*after\\b|", "", "式に r.after を書く"),
    ("13. 式の DLT_ の名前を通す", "|\\bDLT_\", expression)", "\", expression)", "式に DLT_ の名前を書く"),
    ("14. 弱めた違いを見ない", "        if weak:\n", "        if False:\n", "行為のほかを変えたモデル"),
    ("15. 作業ツリーの中に書く", "    if in_work_tree(out):\n", "    if False:\n", "refuse"),
    ("16. 決めていない変数を食い違いと読まない", "            if open_:\n", "            if False:\n", "取り消しの在庫を書き忘れたモデル"),
    ("16. v1.8.0 の文面を読まない", "not (?:assigned|defined)", "not assigned", "取り消しの在庫を書き忘れたモデル（v1.8.0 の文面）"),
    ("16. 最後まで着いた印があれば、決めていない変数を見ない", "(n in why or reached[n]", "(reached[n]", "取り消しの在庫を書き忘れたモデル"),
    ("17. 1 件で止まったら全部を捨てる", "        if rc is None:\n            return {}, {}, stopped(rc, out)\n", "        if rc != 0:\n            return {}, {}, stopped(rc, out)\n", "種類の違う記録が 1 件あっても、ほかの読み違えを言う"),
    ("17. 種類の違いを食い違いと読まない", "        if KINDS.search(out) and", "        if False and", "値の種類の読み違え"),
    ("18. 並びの 2 歩目を捨てる", "enumerate(expressions, 1))", "enumerate(expressions[:1], 1))", "1 段に 2 歩を並べる"),
    ("19. 読み込んでいない対応のファイルを言わない", "    if unseen:\n", "    if False:\n", "動かしたファイルが対応と違う"),
    ("照らせなかったを 0 で終える", "NOT_LIT: 4}[result]", "NOT_LIT: 0}[result]", "初めの状態が合わない"),
    ("times を見ない", "entries[e].get(\"times\", MAX_CALLS)", "MAX_CALLS", test_times),
    ("最初の呼び出しの入口を順に回さない", "                picked[0] = names[job[\"index\"] % len(names)]\n", "                pass\n", test_record),
    ("逆斜線を 4 つに重ねる", "\"\\\\\": \"\\\\\\\\\"", "\"\\\\\": \"\\\\\\\\\\\\\\\\\"", "P1"),
    ("綴りと区別できない文字列を通す", "    if \"\\\\u{\" in text:\n", "    if False:\n", "P1"),
    ("モデル値を文字列で書く", "return value if value in values else tla_string(value)", "return tla_string(value)", "P1"),
    ("モデル値の鍵をレコードの欄にする", " and k not in values for k in value)", " for k in value)", "P1"),
    ("文字の番号を 16 bit に切る", "{{{ord(c):x}}}", "{{{ord(c) & 0xffff:x}}}", "P1"),
    ("読める文字を全部、綴りにする（値の綴り）", "    return '\"' + \"\".join(ESCAPES", "    return '\"' + \"\".join(spelling(c) if c > \"~\" else ESCAPES", "モデルと記録が同じ ASCII の外の文字を持つ"),
    ("読める文字を綴りにする（ASCII だけ残す）", "if ord(c) <= 0xFF or all(byte >= 0x80 for byte in c.encode(\"utf-16-le\")[::2])", "if ord(c) <= 0x7E", "モデルと記録が同じ ASCII の外の文字を持つ"),
    ("U+00FF より上の読める文字を綴りにする", " or all(byte >= 0x80 for byte in c.encode(\"utf-16-le\")[::2])", "", "P1"),
    ("字句の誤りでも綴りに替えて走らせ直さない", "dict.fromkeys([source, spelled(source)])", "[source]", "引数に読めない文字がある"),
    ("走らせ直しを同じ場所でする", "                where = Path(tempfile.mkdtemp(dir=tmp))", "                where = Path(tmp) / \"one\"\n                where.mkdir(exist_ok=True)", "引数に読めない文字がある"),
    ("初めから綴りに替える", "dict.fromkeys([source, spelled(source)])", "[spelled(source)]", "読める文字の広い TLC で、モデルと記録が同じ漢字を持つ"),
    ("20. UTF-8 で読んだかを確かめない", " if tla or cfg else []", " if False else []", "UTF-8 の指定が届かない Java で、文字が違う"),
    ("20. 確かめる文字を、2 バイトのものにする", 'SAMPLE = "品\\U00030080"', 'SAMPLE = "ééé"', "UTF-8 の指定が届かない EUC-JP の Java で、文字が違う"),
    ("20. 確かめる文字を、3 バイトのものだけにする", 'SAMPLE = "品\\U00030080"', 'SAMPLE = "品品品"', "UTF-8 の指定が届かない CESU-8 の Java で、絵文字が違う"),
    ("20. 確かめが外れても、訳を言わない", "        if MISREAD in out:\n", "        if False:\n", "UTF-8 の指定が届かない Java で、文字が違う"),
    ("20. モデルの文字を見ない", "read_checks(foreign or not source.isascii(), ", "read_checks(not source.isascii(), ", "UTF-8 の指定が届かない Java で、モデルだけが ASCII の外の文字を持つ"),
    ("20. 記録の文字を見ない", "read_checks(foreign or not source.isascii(), ", "read_checks(foreign, ", "UTF-8 の指定が届かない Java で、記録だけが ASCII の外の文字を持つ"),
    ("20. 設定の文字を見ない", "    foreign_cfg = not config.isascii()\n", "    foreign_cfg = False\n", "設定だけを ASCII で読む TLC（v1.8.0）"),
    ("20. 設定に文字があっても、.tla の読み方を見ない", " if tla or cfg else []", " if tla else []", "UTF-8 の指定が届かない Java で、設定だけが ASCII の外の文字を持つ"),
    ("設定が ASCII だけでも、設定の読み方を見る", "    foreign_cfg = not config.isascii()\n", "    foreign_cfg = True\n", "設定が ASCII だけなら、v1.8.0 は照らせる"),
    ("20. 注釈の中の文字を数えない", "not t.isascii() for t", "not module.baseline.strip_comments(t).isascii() for t", "UTF-8 の指定が届かない Java で、注釈だけが ASCII の外の文字を持つ"),
    ("TLC に UTF-8 の指定を渡さない", "run_model(UTF8 + ", "run_model(", "ASCII の Java で、文字の違いを言う"),
    ("利用者の _JAVA_OPTIONS を捨てる", "${_JAVA_OPTIONS:+$_JAVA_OPTIONS }", "", "利用者の _JAVA_OPTIONS に ASCII がある"),
    ("UTF-8 の指定を、利用者の _JAVA_OPTIONS の前に置く", '"${_JAVA_OPTIONS:+$_JAVA_OPTIONS }-Dfile.encoding=UTF-8"', '"-Dfile.encoding=UTF-8 $_JAVA_OPTIONS"', "利用者の _JAVA_OPTIONS に ASCII がある"),
    ("長い文字列を切る", "\"\\udfff\" else c) for c in text)", "\"\\udfff\" else c) for c in text[:8])", "P1"),
    ("真偽を整数に書く", "    if isinstance(value, bool):\n        return \"TRUE\" if value else \"FALSE\"\n", "", "P1"),
    ("関数の鍵を落とす", "    if not items:\n        return \"<<>>\"", "    items = items[:1]\n    if not items:\n        return \"<<>>\"", "P1"),
]
# formal-sync.py の変異: (名前, 前, 後, 殺す CHECKS の名前)
SYNC_MUTATIONS = [
    ("照合の行が無くても通す", "    if not results:\n        return [f\"{where}: トレースのケース", "    if False:\n        return [f\"{where}: トレースのケース", "照合の行が無い"),
    ("再現できないを止めない", "    if results[0] == NOT_REPRODUCED:\n        return [", "    if results[0] == NOT_REPRODUCED:\n        return [], [", "再現できない"),
    ("照らせなかったを止める", "    if results[0] == NOT_LIT:\n        return [], [", "    if results[0] == NOT_LIT:\n        return [\"x\"], [", "照らせなかった"),
    ("再現できたら不具合を通す", "        elif results[0] == CODE_BUG:\n", "        elif results[0] == CODE_BUG and traced.get(name) != [REPRODUCED]:\n", "再現できたが、コードの不具合"),
    ("照らせなければ不具合を通す", "        elif results[0] == CODE_BUG:\n", "        elif results[0] == CODE_BUG and traced.get(name) != [NOT_LIT]:\n", "照らせなかったが、コードの不具合"),
    ("ケースの無い対象にも求める", "        if name in cases:\n", "        if True:\n            cases.setdefault(name, {})\n", "トレースのケースが無い機能"),
    ("対象の名前を見ない", "found.setdefault(trace[\"formal\"], {})", "found.setdefault(\"x\", {})", "照合の行が無い"),
    ("別の対象を指すケースでも版を重ねる", "in names for t in traces)", "for t in traces)", "版を重ねられない（ケースは別の対象を指す）"),
    ("読めない版を無いことにする", "        return b'\"formal\"' in raw and", "        return False and", "読めない版がこの対象を指しうる"),
    ("トレースの無い正本でも版を重ねる", "    if not any(points_at(p, names) for p in texts):\n", "    if not texts:\n", "版を重ねられない（トレースのケースが無い）"),
]


def test_control(bench: Bench, body: Path | None = None) -> None:
    """陽性対照: TLC が何でも最後まで着いたと言えば、照らせなかったになる（壊した写しまで再現できた）。"""
    loose = bench.tmp / f"loose-{bench.count}"
    loose.write_text(swap(FAKE_TLC, "return all(state[n] == want[n] for n in seen_names)", "return True"), encoding="utf-8")
    loose.chmod(0o755)
    rc, out = bench.match({"code": "safe", "model": "safe", "repo": {"CLAUDE.md": f"TLC の呼び方: {loose}\n"}}, body)
    check("壊した写しまで再現できたら照らせなかった", rc == 4 and "陽性対照）まで再現できた段: reserve.read, reserve.write, cancel" in out, out)


def killed(bench: Bench, killer, body: Path, name: str) -> bool:
    try:
        if killer == "control":
            test_control(bench, body)
        elif killer == "refuse":
            repo = bench.repo("safe")
            (bench.tmp / "m-adapter.py").write_text(ADAPTER, encoding="utf-8")
            rc, _ = bench.run(repo, body / "formal-trace.py", "record", bench.tmp / "m-adapter.py", "--out", repo / "record.json", "--runs", 1)
            return rc != 2
        elif killer == "P1":
            roundtrip_P1(load(body / "formal-trace.py", f"mutant_{bench.count}_{len(name)}"), 7)
        elif callable(killer):
            killer(bench, body)
        else:
            return expect(name, {**CASES, **FAKE_ONLY}[killer], bench.match({**CASES, **FAKE_ONLY}[killer], body)) is not None
    except AssertionError as e:
        check(f"{name}: 赤になった理由がトレースバックでない", "Traceback" not in str(e), str(e)[-600:])
        return True
    return False


def main() -> int:
    trace, sync = ((SCRIPTS / n).read_text(encoding="utf-8") for n in ("formal-trace.py", "formal-sync.py"))
    test_static(trace)
    seed = random.SystemRandom().randrange(10 ** 9)
    print(f"性質 P1（往復）: seed {seed}")
    roundtrip_P1(load(SCRIPTS / "formal-trace.py", "formal_trace_p1"), seed)
    with tempfile.TemporaryDirectory(prefix="formal-trace-test-") as tmp:
        bench = Bench(Path(tmp).resolve())
        for test in (test_record, test_times, test_blocked, test_refusals, test_touched, test_control):
            test(bench)
        print("record・断り・touched・陽性対照: OK")
        for name, case in {**CASES, **FAKE_ONLY}.items():
            wrong = expect(name, case, bench.match(case))
            check("試料", wrong is None, wrong or "")
        print(f"match: {len(CASES) + len(FAKE_ONLY)} 件 OK")
        for name in CHECKS:
            result = run_check(bench, name)
            check(f"check: {name}", check_ok(name, result), f"{result[0]} {result[1][-800:]}")
        print(f"check: {len(CHECKS)} 件 OK")
        for n, (name, before, after, killer) in enumerate(MUTATIONS):
            check(f"壊す箇所がちょうど 1 回: {name}", trace.count(before) == 1, f"{trace.count(before)} 回: {before!r}")
            check(f"変異を殺す: {name}", killed(bench, killer, bench.body(f"m{n}", trace=trace.replace(before, after)), name))
        for n, (name, before, after, killer) in enumerate(SYNC_MUTATIONS):
            check(f"壊す箇所がちょうど 1 回: {name}", sync.count(before) == 1, f"{sync.count(before)} 回: {before!r}")
            check(f"変異を殺す: {name}", not check_ok(killer, run_check(bench, killer, bench.body(f"s{n}", sync=sync.replace(before, after)))))
        print(f"変異: {len(MUTATIONS) + len(SYNC_MUTATIONS)} 件 OK")
    print("OK")
    return 0


def real(call: str) -> int:
    """本物の TLC。照らした結果と、同じコードのモデルの `rerun` の結果と、2 つの行を計画に写した `check` の終了コードを並べる。"""
    words = shlex.split(call)
    if not words or shutil.which(words[0]) is None:
        print(f"TLC を走らせられない（呼び方の最初の語が見つからない: {call!r}）——走らせていない")
        return 3
    failed = 0
    with tempfile.TemporaryDirectory(prefix="formal-trace-tlc-") as tmp:
        bench = Bench(Path(tmp).resolve(), call)
        for name, case in {**CASES, **REAL_ONLY}.items():
            case = dict(case)
            if "saved" in case:
                saved = {f"{DIR}/Stock.tla": case["saved"], f"{DIR}/Broken.tla": case["saved"].replace("MODULE Stock", "MODULE Broken").replace("  /\\ stock >= Qty[u]\n", ""), f"{DIR}/Stock.cfg": case["cfg"], f"{DIR}/Broken.cfg": case["cfg"]}
                case["repo"] = saved
                # 定義を 1 つ足すのは「行為のほか」なので、Spec は保存したモデルにも置く
                spec = "Spec == Init /\\ [][Next]_<<stock, held>>\n====\n"
                case["model"] = case["model"].replace("Spec == Init /\\ [][Next]_<<stock, held, seen>>\n====\n", spec)
                case["repo"] = {k: v.replace("====\n", spec) if k.endswith("Stock.tla") else v for k, v in saved.items()}
                case["repo"][f"{DIR}/Stock.cfg"] = case["cfg"].replace("INIT Init\nNEXT Next\n", "SPECIFICATION Spec\n")
            result = bench.match(case)
            wrong = expect(name, case, result)
            line = result[1].strip().splitlines()[-1]
            if "sync" in case and not wrong:
                repo, model = bench.last
                rc, out = bench.run(repo, bench.good / "formal-sync.py", "rerun", DIR, "--code-model", model, "--spec-loop", bench.spec)
                again = out.strip().splitlines()[-1]
                plan = bench.tmp / "plan.md"
                plan.write_text(f"# 計画\n\n{again}\n{line}\n", encoding="utf-8")
                base = git(repo, bench.env, "rev-parse", "HEAD~1").strip()
                stops, said = bench.run(repo, bench.good / "formal-sync.py", "check", plan, base, "--spec-loop", bench.spec)
                line += f"｜{again}｜check {stops}"
                if rc != case["sync"] or stops != (1 if case["sync"] or case["rc"] == 1 else 0):
                    wrong = f"rerun {rc}（期待 {case['sync']}）・check {stops}\n{out[-800:]}\n{said[-800:]}"
            failed += wrong is not None
            print(f"  {'NG' if wrong else 'OK'}: {name} → {line}")
            if wrong:
                print(wrong)
    print(f"{'NG' if failed else 'OK'}: 本物の TLC で {len(CASES) + len(REAL_ONLY)} 件（違ったもの {failed} 件）")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:] and (sys.argv[1] != "--tlc" or len(sys.argv) != 3):
        print("usage: test-formal-trace.py [--tlc <TLC の呼び方>]")
        sys.exit(2)
    try:
        sys.exit(real(sys.argv[2]) if sys.argv[1:] else main())
    except AssertionError as e:
        print(f"NG: {e}")
        sys.exit(1)
