#!/usr/bin/env python3
"""コードのモデルの読み違えを、トレース検証（動かして取った記録をモデルが再現できるかを TLC で調べる）で見つけられるかを測る実験（#2114）。

usage:
    python3 scripts/measure-trace-validation.py --tlc "java -cp <tla2tools.jar の絶対パス> tlc2.TLC" [--out <dir>] [--random <件数>] [--free <回数>] [--repeat <回数>]

**CI からは呼ばない**（TLC が無い）。**dev-loop の仕組みではない**——採るかを決めるための実験で、結果と判断は `docs/plans/issue-2114.md` と Issue #2114 を正とする。
リポジトリには書かない: 正本・コード・記録・TLC の作業場所はどれも一時ディレクトリ（`--out` があればそこ。空でなければ断る）に作る。

対象は在庫の引き当て（sqlite。「在庫を読む」「引き当てを書く」の 2 つのトランザクション）。コードを 6 つ（性質を守るのは safe と atomic）、コードごとに正しいモデルと、（atomic のほかは）読み違えたモデルを置き、

1. 今の `formal-sync.py rerun`（この作業ツリーの本体をそのまま子のプロセスで走らせる）の結果
2. コードを**実際に動かして**取った記録を、同じモデルが再現できるか（TLC）
3. 比べる相手として、同じ記録の状態に性質を直に当てた結果（モデルも TLC も要らない）——3 で見つかるものは、2 が無くても見つかる

を並べる。記録の取り方は 4 つ（段ごとの `checkpoint`・`checkpoint` が入口に 1 つだけ・DB の接続で自動・順を強制しない同時実行）、照らし方は 3 つ（段の名前だけ・状態だけ・両方）。
段の名前（`read`・`write`・`cancel`。spec-ir.md の名前の決まりに合わせた英小文字）とモデルの行為は別の名前なので、**対応表**（`mapping`）で結ぶ。段に分けていないモデルでは、`read` は「何も変えない」、
`write` は「引き当てるか、在庫が足りずに何も変えない」に当てる——名前がモデルに無いことだけを理由に落とさないため。

**再現できた／できないの読み方**——記録を最後まで進めた状態に着いたら「再現」。TLC が最後まで調べ終えて着かなければ「再現できない」。TLC が終わらない・失敗したら、どちらにも数えずに止まる（2）。
「状態だけ」は、読んだ時点を決めないので、壊した記録を別の順で説明してしまうことがある（件数を出す。対照にするのは「名前と状態」）。
**「再現できない」は起きなかったことの観測**なので、同じ照らし方・同じ記録で正しいモデルが再現できること（陽性対照）と、記録の値を 1 つ壊すと正しいモデルでも再現できないことを、同じ回で見る。段の名前・利用者を 1 つ取り違えた記録は、段に分けたモデルでだけ対照にする（除いた形は `mislabelled`）。

終了コード: 0 = 測り終えた（結果の良し悪しではない）・1 = 対照が崩れた（正しいモデルが再現できない・壊した記録を再現した・rerun が期待と違う）・2 = 走らせられない（TLC が無い・最後まで調べ終えない・呼び出しが止まったまま・`--out` が使えない）。
"""
from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import os
import platform
import random
import re
import shlex
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMAL_SYNC = ROOT / "plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py"
SPEC_LOOP = ROOT / "plugins/spec-loop"
QTY = {"u1": 1, "u2": 2}


class CannotRun(Exception):
    """測れなかった（対照が崩れたこととは分ける）。"""


# ---- コード ----------------------------------------------------------------------------------------------------------------------
# 段の決まり（spec-loop の spec-ir.md の「実装に求める口」）: 操作の直前・トランザクションの外で checkpoint を呼ぶ。書かない分岐でも呼ぶ
CODE_SAFE = '''import sqlite3


class OutOfStock(Exception):
    pass


def reserve(path, user, qty, checkpoint=lambda name: None):
    db = sqlite3.connect(path, isolation_level=None, timeout=30)
    try:
        checkpoint("read")
        db.execute("BEGIN")
        seen = db.execute("SELECT stock FROM item").fetchone()[0]
        db.execute("COMMIT")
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


def cancel(path, user, checkpoint=lambda name: None):
    db = sqlite3.connect(path, isolation_level=None, timeout=30)
    try:
        checkpoint("cancel")
        db.execute("BEGIN IMMEDIATE")
        back = db.execute("SELECT qty FROM held WHERE user = ?", (user,)).fetchone()[0]
        db.execute("UPDATE item SET stock = stock + ?", (back,))
        db.execute("UPDATE held SET qty = 0 WHERE user = ?", (user,))
        db.execute("COMMIT")
    finally:
        db.close()
'''


def swap(text: str, old: str, new: str) -> str:
    """ちょうど 1 か所を置き換える。当たらなければ止まる（変えたつもりで変わっていない試料を作らない）。"""
    if text.count(old) != 1:
        raise SystemExit(f"置き換える相手が 1 か所でない（{text.count(old)} か所）: {old!r}")
    return text.replace(old, new)


GUARDED = 'done = db.execute("UPDATE item SET stock = stock - ? WHERE stock >= ?", (qty, qty)).rowcount'
CODES = {
    # 読んだ値から引いて書く（段の間に割り込まれると二重に引き当てる）
    "racy": swap(CODE_SAFE, GUARDED, 'done = db.execute("UPDATE item SET stock = ?", (seen - qty,)).rowcount'),
    # 書く時に在庫を確かめ直す（割り込まれても守る）
    "safe": CODE_SAFE,
    # 取り消しで、引き当てた数ではなく 1 を戻す
    "cancel1": swap(CODE_SAFE, '"UPDATE item SET stock = stock + ?", (back,))', '"UPDATE item SET stock = stock + ?", (1 if back else 0,))'),
    # 必要な数ではなく「在庫が 0 より多いか」で通す
    "loose": swap(swap(CODE_SAFE, "if seen < qty:", "if seen <= 0:"), "WHERE stock >= ?\", (qty, qty))", "WHERE stock > 0\", (qty,))"),
}

# 書く時に、読んだ時の版番号のままかを見る。取り消しが版番号を上げ忘れている
STOCK_ONLY = 'seen = db.execute("SELECT stock FROM item").fetchone()[0]'
CODES["version"] = swap(swap(CODE_SAFE, STOCK_ONLY, 'seen, ver = db.execute("SELECT stock, ver FROM item").fetchone()'), GUARDED,
                        'done = db.execute("UPDATE item SET stock = ?, ver = ver + 1 WHERE ver = ?", (seen - qty, ver)).rowcount')
# 読むと書くを 1 つのトランザクションにまとめる実装。段の口は、その操作の直前で続けて呼ぶ（spec-ir.md が許す形）
STAGED_BODY = CODE_SAFE[CODE_SAFE.index('        checkpoint("read")'):CODE_SAFE.index("        db.execute(\"BEGIN IMMEDIATE\")\n        done")]
CODES["atomic"] = swap(CODE_SAFE, STAGED_BODY, '        checkpoint("read")\n        checkpoint("write")\n')
# 読むから書くまで排他を持つ実装。write の口を排他の内側に置く形（spec-ir.md の口の決まりに反する）と、決まりどおり 2 つの口を排他の前で続けて呼ぶ形
LOCKED = swap(swap(CODE_SAFE, '        db.execute("BEGIN")\n', '        db.execute("BEGIN IMMEDIATE")\n'),
              '        db.execute("COMMIT")\n        checkpoint("write")\n        if seen < qty:\n            raise OutOfStock\n        db.execute("BEGIN IMMEDIATE")\n', '        checkpoint("write")\n')
LOCKED_RULE = swap(swap(LOCKED, '        checkpoint("write")\n', ""), '        checkpoint("read")\n', '        checkpoint("read")\n        checkpoint("write")\n')
INITIAL = {"atomic": 2, "racy": 2, "safe": 2, "cancel1": 2, "loose": 2, "version": 3}

# ---- モデル ----------------------------------------------------------------------------------------------------------------------
SAVED = """---- MODULE Stock ----
EXTENDS Integers
VARIABLES stock, held
Users == {"u1", "u2"}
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
CFG = "INIT Init\nNEXT Next\nINVARIANT Inv\n"
ATOMIC_RESERVE = SAVED[SAVED.index("Reserve(u) =="):SAVED.index("Cancel(u) ==")]
CANCEL_ALL = "  /\\ stock' = stock + held[u]\n"
CANCEL_ONE = "  /\\ stock' = stock + (IF held[u] > 0 THEN 1 ELSE 0)\n"


def staged(guard: str, value: str, cancel: str = CANCEL_ALL, extra: str = "", idle: str = "-9") -> str:
    """読む・書くの 2 段に分けたコードのモデル（formal-sync.md の決まりどおり、段の間の状態の変数 seen を足す）。idle は「読んでいない」の目印。"""
    text = swap(SAVED, "VARIABLES stock, held\n", "VARIABLES stock, held\nVARIABLE seen\n")
    text = swap(text, "  /\\ held = [u \\in Users |-> 0]\n", f"  /\\ held = [u \\in Users |-> 0]\n  /\\ seen = [u \\in Users |-> {idle}]\n")
    text = swap(text, ATOMIC_RESERVE,
                f"ReadStock(u) ==\n  /\\ seen[u] = {idle}\n  /\\ seen' = [seen EXCEPT ![u] = stock]\n  /\\ UNCHANGED <<stock, held>>\n"
                f"WriteOk(u) ==\n  /\\ {guard}\n  /\\ stock' = {value}\n  /\\ held' = [held EXCEPT ![u] = @ + Qty[u]]\n"
                f"WriteNo(u) ==\n  /\\ {extra or '~(' + guard + ')'}\n  /\\ UNCHANGED <<stock, held>>\n"
                f"WriteStock(u) ==\n  /\\ seen[u] # {idle}\n  /\\ seen' = [seen EXCEPT ![u] = {idle}]\n  /\\ (WriteOk(u) \\/ WriteNo(u))\n"
                "Reserve(u) == ReadStock(u) \\/ WriteStock(u)\n")
    return swap(text, CANCEL_ALL + "  /\\ held' = [held EXCEPT ![u] = 0]\n", cancel + "  /\\ held' = [held EXCEPT ![u] = 0]\n  /\\ UNCHANGED seen\n")


def lingering(text: str) -> str:
    """書く段が失敗したとき、読んだ値を捨て忘れたと書いたモデル（失敗した利用者は二度と読めない）。"""
    clear = "  /\\ seen' = [seen EXCEPT ![u] = -9]\n"
    text = swap(text, "  /\\ seen[u] # -9\n" + clear, "  /\\ seen[u] # -9\n")
    text = swap(text, "@ + Qty[u]]\nWriteNo", "@ + Qty[u]]\n" + clear + "WriteNo")
    return swap(text, "  /\\ UNCHANGED <<stock, held>>\nWriteStock", "  /\\ UNCHANGED <<stock, held, seen>>\nWriteStock")


SAVED_VER = swap(swap(swap(swap(swap(swap(SAVED, "VARIABLES stock, held\n", "VARIABLES stock, held, ver\n"), "  /\\ stock = 2\n", "  /\\ stock = 3\n  /\\ ver = 0\n"),
                                "[held EXCEPT ![u] = @ + Qty[u]]\n", "[held EXCEPT ![u] = @ + Qty[u]]\n  /\\ ver' = ver + 1\n"),
                           "[held EXCEPT ![u] = 0]\n", "[held EXCEPT ![u] = 0]\n  /\\ ver' = ver + 1\n"), 'held["u2"] = 2', 'held["u2"] = 3'),
                 "====\n", "Bound == ver <= 4\n====\n")


def versioned(bump: str) -> str:
    """版番号で守る 2 段のモデル。bump は取り消しの後の版番号。"""
    text = swap(SAVED_VER, "VARIABLES stock, held, ver\n", "VARIABLES stock, held, ver\nVARIABLE seen\n")
    text = swap(text, "  /\\ held = [u \\in Users |-> 0]\n", "  /\\ held = [u \\in Users |-> 0]\n  /\\ seen = [u \\in Users |-> <<-9, -9>>]\n")
    text = swap(text, text[text.index("Reserve(u) =="):text.index("Cancel(u) ==")],
                "ReadStock(u) ==\n  /\\ seen[u][1] = -9\n  /\\ seen' = [seen EXCEPT ![u] = <<stock, ver>>]\n  /\\ UNCHANGED <<stock, held, ver>>\n"
                "WriteOk(u) ==\n  /\\ seen[u][1] >= Qty[u] /\\ seen[u][2] = ver\n  /\\ stock' = seen[u][1] - Qty[u]\n"
                "  /\\ held' = [held EXCEPT ![u] = @ + Qty[u]]\n  /\\ ver' = ver + 1\n"
                "WriteNo(u) ==\n  /\\ ~(seen[u][1] >= Qty[u] /\\ seen[u][2] = ver)\n  /\\ UNCHANGED <<stock, held, ver>>\n"
                "WriteStock(u) ==\n  /\\ seen[u][1] # -9\n  /\\ seen' = [seen EXCEPT ![u] = <<-9, -9>>]\n  /\\ (WriteOk(u) \\/ WriteNo(u))\n"
                "Reserve(u) == ReadStock(u) \\/ WriteStock(u)\n")
    return swap(text, "![u] = 0]\n  /\\ ver' = ver + 1\n", "![u] = 0]\n  /\\ ver' = " + bump + "\n  /\\ UNCHANGED seen\n")


G_STALE, G_BOTH, G_LOOSE = "seen[u] >= Qty[u]", "seen[u] >= Qty[u] /\\ stock >= Qty[u]", "seen[u] > 0 /\\ stock > 0"
NOW, STALE = "stock - Qty[u]", "seen[u] - Qty[u]"
PASS, BUG = "反例なし", "反例あり（コードの不具合）"
# 名前 → (コード, 正しいか, 何を読み違えたか, モデル, rerun の期待)
MODELS = {
    "racy/正しい": ("racy", True, "—", staged(G_STALE, STALE), BUG),
    "racy/段": ("racy", False, "2 段を原子的な 1 段で書いた", SAVED, PASS),
    "safe/正しい": ("safe", True, "—", staged(G_BOTH, NOW), PASS),
    "safe/段": ("safe", False, "2 段を原子的な 1 段で書いた（書く時に確かめ直すので、結果は同じ）", SAVED, PASS),
    "safe/値": ("safe", False, "今の在庫でなく読んだ値から引いて書いた", staged(G_STALE, STALE), BUG),
    "safe/広い": ("safe", False, "書く段が、在庫があっても失敗しうると書いた（コードより広い）", staged(G_BOTH, NOW, extra="TRUE"), PASS),
    # 検証役（関門の 1 パス目）が、作者とは独立に設計した読み違え
    "safe/居残り": ("safe", False, "書く段が失敗したとき、読んだ値を捨てないと書いた（コードより狭い）", lingering(staged(G_BOTH, NOW)), PASS),
    "atomic/正しい": ("atomic", True, "—", SAVED, PASS),
    "cancel1/正しい": ("cancel1", True, "—", staged(G_BOTH, NOW, CANCEL_ONE), BUG),
    "cancel1/値": ("cancel1", False, "取り消しで戻す値を、引き当てた数と書いた（コードは 1）", staged(G_BOTH, NOW), PASS),
    "loose/正しい": ("loose", True, "—", staged(G_LOOSE, NOW), BUG),
    "loose/条件": ("loose", False, "条件を「必要な数以上」と書いた（コードは 0 より多いか）", staged(G_BOTH, NOW), PASS),
    # この実験の作者が最初に「正しいモデル」として書いた形——在庫が -1 になりうるコードなので、読んだ -1 が目印と重なる。rerun の結果は正しいモデルと同じで、乱数の記録で初めて出た
    "loose/目印": ("loose", False, "「読んでいない」の目印を -1 にした（読んだ在庫 -1 と重なる。作者の本物の書き損じ）", staged(G_LOOSE, NOW, idle="-1"), BUG),
    "version/正しい": ("version", True, "—", versioned("ver"), BUG),
    "version/値": ("version", False, "取り消しも版番号を上げると書いた（コードは上げ忘れ）", versioned("ver + 1"), PASS),
}

# ---- コードを動かして記録を取る --------------------------------------------------------------------------------------------------
# 筋書き: 呼び出しを 1 段ずつ進める順。(利用者, 操作) は「その利用者の呼び出しが無ければ始め、1 段進める」
R1, R2, C1, C2 = ("u1", "reserve"), ("u2", "reserve"), ("u1", "cancel"), ("u2", "cancel")
SCRIPTS = {
    "逐次・u1 だけ": [R1, R1, C1],
    "逐次・両方": [R2, R2, C2, R1, R1, R2, R2],
    "割り込み": [R1, R2, R1, R2],
    "割り込み・取り消し": [R1, R1, R2, C1, R2],
}


def load(text: str, directory: Path, name: str):
    path = directory / f"{name}.py"
    path.write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fresh_db(path: Path, initial: int) -> None:
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.executescript(f"CREATE TABLE item (stock INTEGER, ver INTEGER); INSERT INTO item VALUES ({initial}, 0); CREATE TABLE held (user TEXT, qty INTEGER);"
                     "INSERT INTO held VALUES ('u1', 0), ('u2', 0);")
    db.close()


def observe(path: Path) -> dict:
    """モデルの変数に当たる状態を、実装の外から DB を読んで取る。"""
    db = sqlite3.connect(path)
    try:
        db.execute("BEGIN")  # 2 つの表を同じ時点で読む（順を強制しない実行では、間に書き込まれる）
        stock, ver = db.execute("SELECT stock, ver FROM item").fetchone()
        return {"stock": stock, "ver": ver, "held": dict(db.execute("SELECT user, qty FROM held"))}
    finally:
        db.close()


def violates(state: dict, initial: int) -> bool:
    """性質（モデルの Inv と同じもの）を、記録の状態に直に当てる。"""
    return state["stock"] < 0 or state["stock"] + sum(state["held"].values()) != initial


class Call(threading.Thread):
    """1 つの呼び出し。gate で止まり、advance で次の gate か終わりまで進む——scaffold の Red テスト（spec-ir.md）と同じ進め方。"""
    current = threading.local()

    def __init__(self, module, path: Path, user: str, op: str, by_checkpoint: bool):
        super().__init__(daemon=True)
        self.module, self.path, self.user, self.op, self.by_checkpoint = module, path, user, op, by_checkpoint
        self.arrived, self.go, self.at, self.error = threading.Semaphore(0), threading.Semaphore(0), None, None

    def gate(self, name: str) -> None:
        self.at = name
        self.arrived.release()
        self.go.acquire()

    def run(self) -> None:
        Call.current.call = self
        kw = {"checkpoint": self.gate} if self.by_checkpoint else {}
        try:
            if self.op == "reserve":
                self.module.reserve(self.path, self.user, QTY[self.user], **kw)
            else:
                self.module.cancel(self.path, self.user, **kw)
        except self.module.OutOfStock:
            pass
        except Exception as error:  # noqa: BLE001 — 進める側で投げ直す
            self.error = error
        self.at = None
        self.arrived.release()

    def advance(self) -> None:
        if not self.arrived.acquire(timeout=30):
            raise CannotRun(f"呼び出しが止まったまま: {self.user} {self.op}")
        if self.error:
            raise self.error


class GatedConnection(sqlite3.Connection):
    """トランザクションの始まりで止める接続（実装を 1 行も変えない口）。"""

    def execute(self, sql, *args):
        call = getattr(Call.current, "call", None)
        if call is not None and sql.startswith("BEGIN"):
            call.gate("BEGIN")
        return super().execute(sql, *args)


def drive(module, db: Path, initial: int, choose, by_checkpoint: bool) -> list[dict]:
    """choose(動いている呼び出し) が返す (利用者, 操作) を 1 段ずつ進め、段ごとに名前と後の状態を取る。None で残りを利用者の順に終わらせる。"""
    fresh_db(db, initial)
    live: dict[str, Call] = {}
    log = []

    def step(user: str, op: str) -> None:
        if user not in live:
            live[user] = Call(module, db, user, op, by_checkpoint)
            live[user].start()
            live[user].advance()  # 最初の gate に来るまで（まだ何もしていない）
            if live[user].at is None:  # 口を持たない入口は、呼び出しの全部を 1 段として、進める側が入口の名前で記録する
                log.append({"step": op, "user": user, **observe(db)})
        call = live[user]
        name = call.at
        if name is not None:
            call.go.release()
            call.advance()
            log.append({"step": name, "user": user, **observe(db)})
        if call.at is None:
            call.join()
            del live[user]

    while (pick := choose(live)) is not None:
        step(*pick)
    while live:
        user = sorted(live)[0]
        step(user, live[user].op)
    return log


def forced_past_lock(module, db: Path, initial: int) -> bool:
    """1 つ目の呼び出しを書く段の口で止めたまま、2 つ目を読む段の先へ進められるか（2 秒。spec-ir.md の Red テストと同じ）。"""
    fresh_db(db, initial)
    first, second = Call(module, db, "u1", "reserve", True), Call(module, db, "u2", "reserve", True)
    for call in (first, second):
        call.start()
        call.advance()
    first.go.release()
    first.advance()
    second.go.release()
    moved = second.arrived.acquire(timeout=2)
    first.go.release()
    first.advance()
    if not moved:
        second.advance()
    while second.at is not None:
        second.go.release()
        second.advance()
    return moved


def scripted(script):
    items = iter(script)
    return lambda live: next(items, None)


def shuffled(seed: int, form: str = "全部の入口"):
    """乱数の筋書き。動いている呼び出しを進めるか、空いている利用者の呼び出しを始めるかを選ぶ。

    form: 全部の入口（引き当てと取り消しを 6 回）・引き当てだけ（6 回）・1 回ずつ（引き当てを利用者ごとに 1 回——トレースのケースの calls の形）。"""
    rng, left = random.Random(seed), [6]
    fresh = sorted(QTY)

    def choose(live):
        options = [(u, live[u].op) for u in sorted(live)]
        if left[0]:
            options += [(u, None) for u in (fresh if form == "1 回ずつ" else sorted(QTY)) if u not in live]
        if not options:
            return None
        user, op = rng.choice(options)
        if op is None:
            left[0] -= 1
            op = rng.choice(["reserve", "reserve", "cancel"]) if form == "全部の入口" else "reserve"
            if user in fresh:
                fresh.remove(user)
        return user, op
    return choose


def free_run(module, db: Path, initial: int, jitter: float) -> dict:
    """順を強制しない同時実行。次の checkpoint（トランザクションの外）で前の段の後の状態を読んで書く。jitter は操作と記録の間に入れる待ちの上限（秒）。"""
    fresh_db(db, initial)
    log, lock, barrier, errors = [], threading.Lock(), threading.Barrier(2), []

    def work(user: str) -> None:
        pending = []

        def note(name: str) -> None:
            if pending and jitter:
                time.sleep(random.uniform(0, jitter))
            if pending:  # 前の段が終わった後の最初の口で、前の段の後の状態として書く
                entry = {"step": pending.pop(), "user": user, **observe(db)}
                with lock:
                    log.append(entry)
            pending.append(name)
        barrier.wait()
        try:
            module.reserve(db, user, QTY[user], checkpoint=note)
        except module.OutOfStock:
            pass
        except Exception as error:  # noqa: BLE001 — 合流の後で投げ直す
            errors.append(error)
        note("end")
    threads = [threading.Thread(target=work, args=(u,)) for u in QTY]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        raise errors[0]
    return {"log": log, "last": observe(db)}


# ---- TLC でトレースを照らす ------------------------------------------------------------------------------------------------------
def tla(record: dict) -> str:
    held = ", ".join(f"{u} |-> {record['held'][u]}" for u in sorted(record["held"]))
    return f'[step |-> "{record["step"]}", user |-> "{record["user"]}", stock |-> {record["stock"]}, ver |-> {record["ver"]}, held |-> [{held}]]'


def mapping(model: str, everything: str) -> dict[str, str]:
    """段の名前 → モデルの一歩。段に分けていないモデルでは、読む段は何も変えず、書く段が引き当てるか断る。"""
    if "VARIABLE seen" in model:
        return {"read": "ReadStock(r.user)", "write": "WriteStock(r.user)", "cancel": "Cancel(r.user)"}
    refuse = f"(~(stock >= Qty[r.user]) /\\ UNCHANGED {everything})"
    return {"read": f"UNCHANGED {everything}", "write": f"(Reserve(r.user) \\/ {refuse})", "cancel": "Cancel(r.user)"}


def trace_module(model: str, logs: list[list[dict]], how: str) -> str:
    """記録を読む TLA+。how: name（段の名前と利用者だけ）・state（後の状態だけ。記録に出ない段は、見える状態を変えない限り挟んでよい）・both。"""
    shown = ["stock", "held"] + ["ver"] * ("VARIABLES stock, held, ver" in model)
    variables = "<<" + ", ".join(shown + ["seen"] * ("VARIABLE seen" in model)) + ">>"
    by_name = " [] ".join(f'r.step = "{s}" -> {action}' for s, action in mapping(model, variables).items()) + " [] OTHER -> FALSE"
    seen = " /\\ ".join(f"{v}' = r.{v}" for v in shown)
    take = {"name": f"CASE {by_name}", "both": f"(CASE {by_name}) /\\ {seen}", "state": f"[Next]_{variables} /\\ {seen}"}[how]
    silent = f"\\/ (Next /\\ UNCHANGED <<{', '.join(shown)}, trK, trI>>)" if how == "state" else ""
    body = ",\n".join("<<" + ", ".join(tla(r) for r in log) + ">>" for log in logs)
    return f"""---- MODULE StockTrace ----
EXTENDS Stock, Sequences, TLC
VARIABLES trK, trI
Logs == <<
{body}
>>
TrInit == Init /\\ trK \\in 1..Len(Logs) /\\ trI = 1
Take(r) == {take}
TrNext == (trI <= Len(Logs[trK]) /\\ trI' = trI + 1 /\\ trK' = trK /\\ Take(Logs[trK][trI])) {silent}
TrMark == PrintT(<<"AT", trK, trI>>)
====
"""


class Tlc:
    def __init__(self, call: str, root: Path):
        self.call, self.root, self.count = shlex.split(call), root, 0

    def run(self, model: str, logs: list[list[dict]], how: str) -> tuple[list[tuple[bool, int]], float]:
        """記録ごとに (最後まで再現できたか, 再現できた段の数) と、かかった秒。"""
        self.count += 1
        work = self.root / f"trace-{self.count:03d}"
        work.mkdir(parents=True)
        (work / "Stock.tla").write_text(model, encoding="utf-8")
        (work / "StockTrace.tla").write_text(trace_module(model, logs, how), encoding="utf-8")
        (work / "StockTrace.cfg").write_text("INIT TrInit\nNEXT TrNext\nINVARIANT TrMark\nCHECK_DEADLOCK FALSE\n", encoding="utf-8")
        start = time.perf_counter()
        proc = subprocess.run([*self.call, "-metadir", str(work / "states"), "-config", "StockTrace.cfg", "StockTrace.tla"], cwd=work,
                              capture_output=True, text=True, timeout=600)
        took = time.perf_counter() - start
        (work / "tlc.out").write_text(proc.stdout + proc.stderr, encoding="utf-8")
        if proc.returncode or "Model checking completed. No error has been found." not in proc.stdout:
            raise CannotRun(f"TLC が最後まで調べていない（判定できない）: {work}/tlc.out\n{proc.stdout[-1500:]}{proc.stderr[-500:]}")
        reached = {}
        for k, i in re.findall(r'<<"AT", (\d+), (\d+)>>', proc.stdout):
            reached[int(k)] = max(reached.get(int(k), 0), int(i))
        return [(reached[k] == len(log) + 1, reached[k] - 1) for k, log in enumerate(logs, 1)], took


# ---- 今の rerun ------------------------------------------------------------------------------------------------------------------
README = """| 項目 | 記録 |
| --- | --- |
| 対象 | `spec/x.md:1` |
| 検査器 | TLC |
| 構成の大きさ | 利用者 2・在庫 2 |
| 結果 | 反例なし |
| 陽性対照 | 在庫の確かめを外した |
| 置いた前提 | なし |
| 前回のモデル | 無かった |
| モデルのファイル | `Stock.tla`・`Stock.cfg` |
| 陽性対照のファイル | `StockBroken.tla`・`StockBroken.cfg` |
| 実装の対応 | `Reserve` → `app/stock.py::reserve`、`Cancel` → `app/stock.py::cancel` |
| 対応を確かめたコミット | abc1234 |
| 残した回 | v1・2026-12-23・1 回目 |
"""


def make_canon(root: Path, call: str, name: str, saved: str) -> tuple[Path, Path]:
    repo = root / name
    cfg = CFG + "CONSTRAINT Bound\n" * ("Bound ==" in saved)
    control = swap(swap(saved, "MODULE Stock", "MODULE StockBroken"), "  /\\ stock >= Qty[u]\n", "")
    target = repo / "docs/v1/spec/formal/stock"
    target.mkdir(parents=True)
    (repo / "app").mkdir()
    for rel, text in {"CLAUDE.md": f"TLC の呼び方: {call}\n", "app/stock.py": CODE_SAFE}.items():
        (repo / rel).write_text(text, encoding="utf-8")
    for name, text in {"README.md": README, "Stock.tla": saved, "Stock.cfg": cfg, "StockBroken.tla": control, "StockBroken.cfg": cfg}.items():
        (target / name).write_text(text, encoding="utf-8")
    git = ["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
        subprocess.run([*git, *args], cwd=repo, check=True, capture_output=True)
    return repo, target


def rerun(repo: Path, target: Path, model: str, where: Path) -> tuple[str, float]:
    where.mkdir(parents=True)
    code_model = where / "stock"
    code_model.mkdir()
    for path in target.iterdir():
        (code_model / path.name).write_bytes(path.read_bytes())
    (code_model / "Stock.tla").write_text(model, encoding="utf-8")
    start = time.perf_counter()
    proc = subprocess.run([sys.executable, "-B", str(FORMAL_SYNC), "rerun", str(target), "--code-model", str(code_model), "--spec-loop", str(SPEC_LOOP)],
                          cwd=repo, capture_output=True, text=True, timeout=900)
    took = time.perf_counter() - start
    out = (proc.stdout + proc.stderr).strip()
    (where / "rerun.out").write_text(out + "\n", encoding="utf-8")
    last = out.splitlines()[-1] if out else ""
    found = re.fullmatch(r"(?:- )?形式検査の再検査: stock (.+)", last)
    return found.group(1) if found else f"読めない（終了コード {proc.returncode}）", took


# ---- まとめ ----------------------------------------------------------------------------------------------------------------------
def seconds(values: list[float]) -> str:
    return f"中央値 {statistics.median(values):.2f} 秒（最小 {min(values):.2f}・最大 {max(values):.2f}・{len(values)} 回）"


def corrupted(log: list[dict], with_ver: bool):
    """記録の値を 1 つだけ壊した写し（段ごとに、在庫と引き当ての数を 1 ずらす）。"""
    for i in range(len(log)):
        for key in ("stock", *sorted(QTY), *["ver"] * with_ver):
            bad = json.loads(json.dumps(log))
            if key in ("stock", "ver"):
                bad[i][key] += 1
            else:
                bad[i]["held"][key] += 1
            yield bad


def mislabelled(log: list[dict], possible: bool = False):
    """段の名前か利用者を 1 つだけ取り違えた写し（値はそのまま）。

    引き当ての無い利用者の、最後の断られた書き込みを「取り消し」に替えた写しは分ける（possible=True でそれだけを返す）——
    取り消すものの無い取り消しはモデルの上で起きうるので、正しいモデルも再現する。取り違えとして見つけられない形である。"""
    for i, record in enumerate(log):
        for step in ("read", "write", "cancel"):
            idle = step == "cancel" and i == len(log) - 1 and record["held"][record["user"]] == 0
            if step != record["step"] and idle == possible:
                yield [*log[:i], {**record, "step": step}, *log[i + 1:]]
        if not possible:
            yield [*log[:i], {**record, "user": "u2" if record["user"] == "u1" else "u1"}, *log[i + 1:]]


def measure() -> int:
    parser = argparse.ArgumentParser(description="コードのモデルの読み違えをトレース検証で見つけられるかの実験（#2114）")
    parser.add_argument("--tlc", required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--random", type=int, default=200)
    parser.add_argument("--free", type=int, default=300)
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    for name in [n for n in os.environ if n.startswith("GIT_")]:  # GIT_DIR などがあると、一時の正本でなく指された先にコミットする
        del os.environ[name]
    if min(args.random, args.free, args.repeat) < 1:
        print("--random・--free・--repeat は 1 以上にする")
        return 2
    if args.out and args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        print(f"--out が空のディレクトリでない: {args.out}")
        return 2
    root = (args.out or Path(tempfile.mkdtemp(prefix="trace-validation-"))).resolve()
    if any((d / ".git").exists() for d in (root, *root.parents)):
        print("--out はどのリポジトリの中でもない場所にする")
        return 2
    (root / "code").mkdir(parents=True)
    tlc, broken = Tlc(args.tlc, root), []
    db, load1 = root / "stock.db", os.getloadavg()[0]
    modules = {name: load(text, root / "code", name) for name, text in CODES.items()}
    print(f"作業場所: {root}\n")

    # 1. 今の rerun
    canon = {False: make_canon(root, args.tlc, "canon", SAVED), True: make_canon(root, args.tlc, "canon-version", SAVED_VER)}
    verdict = {}
    for n, (name, (code, _, _, model, expected)) in enumerate(MODELS.items()):
        verdict[name], _ = rerun(*canon[code == "version"], model, root / f"rerun-{n:02d}")
        if verdict[name] != expected:
            broken.append(f"rerun の結果が期待と違う: {name} → {verdict[name]}（期待 {expected}）")

    # 2. 段ごとの checkpoint で順を強制した記録
    logs = {code: [drive(modules[code], db, INITIAL[code], scripted(s), True) for s in SCRIPTS.values()] for code in CODES}
    (root / "logs.json").write_text(json.dumps(logs, ensure_ascii=False, indent=1), encoding="utf-8")
    print("## 記録（段ごとの checkpoint で順を強制。段: 利用者 → 在庫/u1/u2/版番号。⚠ は性質を破った状態）\n")
    for code, found in logs.items():
        for title, log in zip(SCRIPTS, found):
            print(f"- {code}・{title}: " + " ・ ".join(f"{r['step']}:{r['user']} → {r['stock']}/{r['held']['u1']}/{r['held']['u2']}/{r['ver']}{' ⚠' * violates(r, INITIAL[code])}" for r in log))
    print("\n## モデルごとの結果（記録は " + "／".join(SCRIPTS) + " の順。○ = 再現できた・× = 再現できない〔再現できた段の数/全部〕）\n")
    print("| コード/モデル | 読み違え | 今の rerun | 名前だけ | 状態だけ | 名前と状態 | 性質を直に（破った = ×） |\n| --- | --- | --- | --- | --- | --- | --- |")
    for name, (code, right, what, model, _) in MODELS.items():
        cells = []
        for how in ("name", "state", "both"):
            result, _ = tlc.run(model, logs[code], how)
            cells.append(" ".join("○" if ok else f"×〔{n}/{len(log)}〕" for (ok, n), log in zip(result, logs[code])))
            if right and not all(ok for ok, _ in result):
                broken.append(f"正しいモデルが再現できない: {name}・{how}")
        cells.append(" ".join("×" if any(violates(r, INITIAL[code]) for r in log) else "○" for log in logs[code]))
        print(f"| {name} | {what} | {verdict[name]} | " + " | ".join(cells) + " |")

    # 3. 対照: 記録の値を 1 つ壊すと、正しいモデルでも再現できない
    print("\n## 対照: 値を 1 つ壊した記録を、正しいモデルが再現した数（both = 名前と状態が 0 であることを対照にする）\n")
    for name, (code, right, _, model, _) in MODELS.items():
        if right:
            bad = [b for log in logs[code] for b in corrupted(log, code == "version")]
            row = []
            for how in ("name", "state", "both"):
                hit = sum(ok for ok, _ in tlc.run(model, bad, how)[0])
                row.append(f"{how} {hit}/{len(bad)}")
                if how == "both" and hit:
                    broken.append(f"壊した記録を再現した: {name}・{how}・{hit} 件")
            wrong = [b for log in logs[code] for b in mislabelled(log)]
            hit = sum(ok for ok, _ in tlc.run(model, wrong, "both")[0])
            apart = [b for log in logs[code] for b in mislabelled(log, possible=True)]
            left = f"（分けた形 {sum(ok for ok, _ in tlc.run(model, apart, 'both')[0])}/{len(apart)}）" if apart else "（分けた形 0 件）"
            if hit and "VARIABLE seen" in model:
                broken.append(f"段の名前か利用者を取り違えた記録を再現した: {name}・{hit} 件")
            print(f"- {name}: " + "・".join(row) + f"・段の名前か利用者を取り違えた記録 both {hit}/{len(wrong)}{left}")

    # 4. 乱数の筋書き: 何件の記録で読み違えが出るか
    print(f"\n## 乱数の筋書き {args.random} 件（呼び出し 6 回ずつ・seed 0〜{args.random - 1}）で再現できなかった数\n")
    wild = {code: [drive(modules[code], db, INITIAL[code], shuffled(seed), True) for seed in range(args.random)] for code in CODES}
    for name, (code, right, _, model, _) in MODELS.items():
        by = {how: [not ok for ok, _ in tlc.run(model, wild[code], how)[0]] for how in ("name", "state", "both")}
        direct = [any(violates(r, INITIAL[code]) for r in log) for log in wild[code]]
        print(f"- {name}: 名前だけ {sum(by['name'])}/{args.random}・状態だけ {sum(by['state'])}/{args.random}・名前と状態 {sum(by['both'])}/{args.random}・性質を直に当てて破った {sum(direct)}/{args.random}"
              f"・名前と状態で再現できず、性質は破っていない {sum(b and not d for b, d in zip(by['both'], direct))}/{args.random}")
        if right and any(any(found) for found in by.values()):
            broken.append(f"正しいモデルが乱数の記録を再現できない: {name}")

    print(f"\n## 乱数で選ぶ呼び出しの範囲を狭めたとき（{args.random} 件・名前と状態で再現できなかった数）\n")
    forms = {form: {code: [drive(modules[code], db, INITIAL[code], shuffled(seed, form), True) for seed in range(args.random)] for code in CODES}
             for form in ("引き当てだけ", "1 回ずつ")}
    gateless = {code: load(swap(CODES[code], '        checkpoint("cancel")\n', ""), root / "code", f"{code}_gateless") for code in CODES}
    forms["全部の入口・取り消しに口が無い（進める側が 1 段として記録）"] = {
        code: [drive(gateless[code], db, INITIAL[code], shuffled(seed), True) for seed in range(args.random)] for code in CODES}
    for name, (code, right, _, model, _) in MODELS.items():
        row = {form: sum(not ok for ok, _ in tlc.run(model, found[code], "both")[0]) for form, found in forms.items()}
        print(f"- {name}: " + "・".join(f"{form} {n}/{args.random}" for form, n in row.items()))
        if right and any(row.values()):
            broken.append(f"正しいモデルが、範囲を狭めた乱数の記録を再現できない: {name}")

    # 5. checkpoint が入口に 1 つだけ（保存したモデルの行為 Reserve と同じ名前）・DB の接続で自動に止める
    print("\n## 口の置き方（racy のコード・2 つの呼び出しを交互に進める・状態だけ）\n")
    one = load(swap(swap(CODES["racy"], '        checkpoint("write")\n', ""), '"read"', '"reserve"'), root / "code", "racy_one")
    bare = load(re.sub(r'        checkpoint\("\w+"\)\n', "", CODES["racy"]), root / "code", "racy_bare")
    ports = {"段ごとの checkpoint": logs["racy"][2], "入口に 1 つだけの checkpoint": drive(one, db, INITIAL["racy"], scripted([R1, R2]), True)}
    plain = sqlite3.connect
    sqlite3.connect = lambda *a, **k: plain(*a, **{"factory": GatedConnection, **k})
    try:
        ports["DB の接続で自動（コードに口が無い）"] = drive(bare, db, INITIAL["racy"], scripted(SCRIPTS["割り込み"]), False)
    finally:
        sqlite3.connect = plain
    for title, log in ports.items():
        row = []
        for name in ("racy/正しい", "racy/段"):
            ok, n = tlc.run(MODELS[name][3], [log], "state")[0][0]
            row.append(f"{name} {'○' if ok else '×'}〔{n}/{len(log)}〕")
            if name == "racy/正しい" and not ok:
                broken.append(f"正しいモデルが再現できない: {title}")
        print(f"- {title}（記録 {len(log)} 段）: " + "・".join(row))

    held = {"段ごとにトランザクションを分ける safe": modules["safe"], "読むから書くまで排他を持ち、write の口が排他の内側": load(LOCKED, root / "code", "locked"),
            "読むから書くまで排他を持ち、口は排他の前で続けて呼ぶ": load(LOCKED_RULE, root / "code", "locked_rule")}
    for title, module in held.items():
        moved = forced_past_lock(module, db, 2)
        print(f"- {title}: 書く段の口で 1 つ目を止めたまま、2 つ目を読む段の先へ{'進められる' if moved else '進められない（割り込みの記録が取れない）'}")
        if title != "段ごとにトランザクションを分ける safe":
            usable = [drive(module, db, 2, scripted(script), True) for key, script in SCRIPTS.items() if moved or "逐次" in key]
            found = [ok for ok, _ in tlc.run(SAVED, usable, "both")[0]]
            print(f"  取れた記録 {len(usable)} 件のうち、段に分けていない正しいモデルが再現した: {sum(found)}/{len(found)}")
            if not all(found):
                broken.append(f"正しいモデルが再現できない: {title}")

    # 6. 順を強制しない同時実行
    print(f"\n## 順を強制しない同時実行 {args.free} 回（reserve を 2 つ同時に）\n")
    for name in ("racy/正しい", "safe/正しい"):
        code, _, _, model, _ = MODELS[name]
        for jitter in (0, 0.002):
            runs = [free_run(modules[code], db, INITIAL[code], jitter) for _ in range(args.free)]
            sold = sum(violates(r["last"], INITIAL[code]) for r in runs)
            keys = [json.dumps(r["log"], sort_keys=True) for r in runs]
            unique = dict(zip(keys, (r["log"] for r in runs)))
            wrong = {how: {key for key, (ok, _) in zip(unique, tlc.run(model, list(unique.values()), how)[0]) if not ok} for how in ("state", "both")}
            print(f"- {name}・操作と記録の間の待ち 0〜{jitter * 1000:g} ミリ秒: 性質を破った {sold}/{args.free}・正しいモデルが再現できない記録（誤検出） "
                  f"状態だけ {sum(k in wrong['state'] for k in keys)}/{args.free}・名前と状態 {sum(k in wrong['both'] for k in keys)}/{args.free}（記録の種類 {len(unique)}）")

    calls = sum("checkpoint(" in line and "def " not in line for line in CODE_SAFE.splitlines())
    takes = sum("checkpoint=" in line for line in CODE_SAFE.splitlines())
    print(f"\n## 記録の口の変更量\n\n- 実装（コード {len(CODE_SAFE.splitlines())} 行・入口 2 つ・段 3 つ）: checkpoint の呼び出し {calls} 行と、入口の引数 {takes} 行。状態を読む行は 0")
    print(f"- 試験の側: 状態を読む関数 observe {len(inspect.getsource(observe).splitlines())} 行・進める側（Call と drive） "
          f"{len(inspect.getsource(Call).splitlines()) + len(inspect.getsource(drive).splitlines())} 行・記録を読む TLA+ を作る関数（tla・mapping・trace_module） "
          f"{len(inspect.getsource(tla).splitlines()) + len(inspect.getsource(mapping).splitlines()) + len(inspect.getsource(trace_module).splitlines())} 行")
    print(f"- 試験の側（続き）: 乱数の順を選ぶ shuffled {len(inspect.getsource(shuffled).splitlines())} 行・TLC を走らせて結果を読む Tlc {len(inspect.getsource(Tlc).splitlines())} 行・"
          f"状態を戻す fresh_db {len(inspect.getsource(fresh_db).splitlines())} 行")
    print(f"- DB の接続で自動に止める口: 実装 0 行・試験の側 {len(inspect.getsource(GatedConnection).splitlines())} 行と、sqlite3.connect を差し替えて戻す行")

    # 7. 時間
    print(f"\n## 時間（{args.repeat} 回ずつ）\n")
    for name in ("racy/段", "safe/正しい"):
        code, _, _, model, _ = MODELS[name]
        base = [rerun(*canon[False], model, root / f"time-{MODELS[name][0]}-{n}")[1] for n in range(args.repeat)]
        print(f"- 今の rerun（{name}）: {seconds(base)}")
        for title, some in ((len(SCRIPTS), logs[code]), (min(20, args.random), wild[code][:20]), (args.random, wild[code])):
            print(f"- トレース {title} 件の照らし（{name}・名前と状態）: {seconds([tlc.run(model, some, 'both')[1] for _ in range(args.repeat)])}")
    took = []
    for _ in range(args.repeat):
        start = time.perf_counter()
        for script in SCRIPTS.values():
            drive(modules["safe"], db, INITIAL["safe"], scripted(script), True)
        took.append(time.perf_counter() - start)
    print(f"- 記録 {len(SCRIPTS)} 件を取る（safe）: {seconds(took)}")

    version = re.search(r"TLC2 Version .*", (root / "trace-001/tlc.out").read_text(encoding="utf-8"))
    print(f"- 環境: {platform.platform()}・{platform.machine()}・CPU {os.cpu_count()}・Python {platform.python_version()}・{version.group(0) if version else '版不明'}・始めの負荷 {load1:.1f}")
    print("\n## 対照の結果\n")
    print("\n".join(f"- 崩れた: {b}" for b in broken) if broken else "- 崩れた対照は無い（正しいモデルは順を強制した記録を全部再現し、値を壊した記録は「名前と状態」では 1 つも再現しない。段に分けたモデルは、段の名前か利用者を取り違えた記録も再現しない）")
    return 1 if broken else 0


def main() -> int:
    try:
        return measure()
    except (CannotRun, OSError, subprocess.SubprocessError, sqlite3.Error) as error:
        print(f"走らせられない: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
