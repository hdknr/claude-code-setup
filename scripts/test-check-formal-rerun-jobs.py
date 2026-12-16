#!/usr/bin/env python3
"""`check-formal-rerun.py --jobs`（陽性対照を並列に走らせる。#1881 の案 2）と、`check-tlc.py` の複数のプロセスグループの記録の回帰テスト。

    python3 scripts/test-check-formal-rerun-jobs.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。
**本物の TLC は走らせない**——偽の TLC（モデルのファイルの中の印 `FAKE:<形>` を読んで TLC 2.19 の出力の行の形を出し、起動と終わりの時刻を記録のファイルに 1 行ずつ書く）を
絶対パスで呼び方に書く。試料の正本の組み方（`target`）は `test-check-formal-rerun.py` を読み込む——写さない。
**`TMPDIR`・`SPEC_LOOP_TLC_CACHE`・`HOME` は試料ごとの一時ディレクトリ**——利用者の `$TMPDIR`・`~/.cache` を触らない。
**試料（本体）は信号の扱いを既定から始める**（`from_defaults`。#2001）——走らせる側が無視にした信号（`( … ) &` の背景のジョブの SIGINT・`nohup` の SIGHUP）は子に受け継がれ、
本体はそれを無視のまま走る（#1600 の決まり）ので、受け継がせると信号の検査が走らせ方で落ちる。

見るもの:

1. **`--jobs N` の判定・終了コード・行の並びが、`--jobs` なし・`--jobs 1` と同じ**（Issue の受入基準 4）——本体の通る・反例・通らない、陽性対照の反例（不変条件と時相の性質の印。行き止まりは性質の陽性対照に数えない——#1949——ので、通らない回にだけ置く）・空振り・構文の誤り・時間切れ、
   対象 2 つ、`--cache`、**最初の陽性対照がいちばん遅く、終わる順が一覧の順と逆になる試料**。比べる前に行の秒（`・<秒> 秒）`）だけを直す。
2. **陽性対照が実際に並列に走り、同時に高々 N 本**——偽の TLC の起動と終わりの時刻の区間で見る。**陽性対照**: `--jobs` なし・`--jobs 1` では区間が重ならない。
3. **本体は直列のまま**——本体 2 つの区間が重ならず、陽性対照より前に終わる。
4. **信号（SIGTERM・SIGINT・SIGHUP）で、並列に走っている偽の TLC を全部止め、一時ディレクトリを残さず、128+信号で終わる**。`--report` の回は印もその値。
   **テストを走らせる側が SIGINT・SIGHUP を無視にしていても同じ**（「信号（走らせる側が無視）」。#2001）——テストの側で無視にしてから当てる。
5. **1 本が想定外の例外を上げたら、走っている回と、止めると決めた後に起きた回を止めてから 2 で終わる**（眠る偽の TLC を待たない）。
6. **SIGKILL の後、記録に複数のプロセスグループが残り、回収はどれか 1 つでも走っていれば消さず、全部止めれば消す**（最後に記録したグループを先に止める）。
7. **`running_group` の読み方**——前の版の改行の無い 1 つ・複数の行・居ない行の後の居る行・どれも居ない・読めない行が 1 つ混ざる・空・0。
8. **`--jobs` は 1 以上の整数で、ほかは 2**。`rerun` の `jobs` の既定は 1（dev-loop の `formal-sync.py` が読み込んで既定で呼ぶ）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした検査が落ちることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。
"""
from __future__ import annotations

import importlib.util
import inspect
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
TARGET = "check-formal-rerun.py"
PREFIX = "spec-loop-formal-rerun-"
T1 = "docs/v1/spec/formal/order-cancel"
T2 = "docs/v1/spec/formal/stock"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = _load("test_check_formal_rerun", REAL_REPO / "scripts" / "test-check-formal-rerun.py")
target = base.target  # 試料の正本の組み方（本体 Order・陽性対照 Broken<i>）

FAKE_TLC = f"""#!{sys.executable}
import os, re, sys, time
name = sys.argv[-1]
def note(event):
    with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
        log.write(f"{{event}} {{name}} {{time.time():.6f}}\\n")
note("start")
text = open(name, encoding="utf-8").read()
delay = re.search(r"DELAY:([0-9.]+)", text)
if delay:
    time.sleep(float(delay.group(1)))
print("TLC2 Version 2.19 of 08 August 2024 (偽物)")
if "FAKE:SLEEPY" in text:  # 自分の pid を書いて眠る（止める試料）
    open(os.path.join(os.environ["FAKE_PIDS"], name), "w").write(str(os.getpid()))
    time.sleep(60)
def done(code):
    print("Finished in 00s at (2026-12-07 00:00:00)")  # 本物の TLC は走りきった回にこの行を出す（キャッシュが記録する条件）
    note("end"); sys.exit(code)
if "FAKE:PASS" in text:
    print("Model checking completed. No error has been found.")
    print("10 states generated, 7 distinct states found, 0 states left on queue."); done(0)
if "FAKE:VIOLATE" in text:
    print("Error: Invariant Inv is violated.")
    print("12 states generated, 9 distinct states found, 3 states left on queue."); done(12)
if "FAKE:TEMPORAL" in text:
    print("Error: Temporal properties were violated."); done(13)
if "FAKE:DEADLOCK" in text:
    print("Error: Deadlock reached."); done(11)
if "FAKE:SILENT" in text:
    done(0)
if "FAKE:SLEEP" in text:  # 時間切れの試料（--timeout 1 で止まる）
    time.sleep(5)
    print("Model checking completed. No error has been found."); done(0)
print("Error: Parsing or semantic analysis failed."); done(150)
"""


class Failed(Exception):
    pass


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise Failed(f"{name}{(': ' + detail) if detail else ''}")


SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)


def from_defaults() -> None:
    """試料を起こす `preexec_fn`——信号の扱いを既定に戻す（#2001）。走らせる側が無視にした信号は exec を越えて受け継がれ、
    本体は無視のまま走る（#1600）ので、戻さないと SIGINT・SIGHUP の検査が走らせ方（`( … ) &`・`nohup`）で落ちる。"""
    for sig in SIGNALS:
        signal.signal(sig, signal.SIG_DFL)


class World:
    """試料 1 つぶんの一時ディレクトリ（正本・偽の TLC・TMPDIR・記録）。`scripts` はプラグインの `scripts/` の写し。"""

    def __init__(self, root: Path, scripts: Path):
        self.root, self.scripts = root, scripts
        if root.exists():
            shutil.rmtree(root)
        tmp = Path(tempfile.gettempdir()).resolve()
        check(f"試料が一時ディレクトリの中: {root}", tmp in root.resolve().parents)
        for d in ("repo", "tmp", "pids", "home", "cache"):
            (root / d).mkdir(parents=True)
        self.fake = root / "fake-tlc"
        self.fake.write_text(FAKE_TLC, encoding="utf-8")
        self.fake.chmod(0o755)
        self.log = root / "tlc.log"
        (root / "repo" / "CLAUDE.md").write_text(f"TLC の呼び方: {self.fake}\n", encoding="utf-8")

    def place(self, targets: dict[str, dict[str, str]]) -> list[str]:
        for rel, files in targets.items():
            (self.root / "repo" / rel).mkdir(parents=True, exist_ok=True)
            for name, body in files.items():
                (self.root / "repo" / rel / name).write_text(body, encoding="utf-8")
        return [str(self.root / "repo" / rel) for rel in targets]

    def env(self) -> dict[str, str]:
        return {**os.environ, "PATH": "/usr/bin:/bin", "TMPDIR": str(self.root / "tmp"), "HOME": str(self.root / "home"),
                "XDG_CACHE_HOME": str(self.root / "home" / ".cache"), "SPEC_LOOP_TLC_CACHE": str(self.root / "cache"),
                "FAKE_LOG": str(self.log), "FAKE_PIDS": str(self.root / "pids")}

    def argv(self, paths: list[str], extra: list[str]) -> list[str]:
        return [sys.executable, "-I", str(self.scripts / TARGET), str(self.root / "repo"), *paths, *extra]

    def run(self, paths: list[str], extra: list[str], timeout: int = 60) -> tuple[int, str]:
        self.log.unlink(missing_ok=True)
        proc = subprocess.run(self.argv(paths, extra), capture_output=True, text=True, cwd=self.root, env=self.env(), timeout=timeout,
                              preexec_fn=from_defaults)
        return proc.returncode, proc.stdout + proc.stderr

    def intervals(self) -> dict[str, tuple[float, float]]:
        starts, ends = {}, {}
        for line in self.log.read_text(encoding="utf-8").splitlines() if self.log.is_file() else []:
            event, name, at = line.split()
            (starts if event == "start" else ends)[name] = float(at)
        return {n: (starts[n], ends.get(n, float("inf"))) for n in starts}

    def leftovers(self) -> list[str]:
        return sorted(p.name for p in (self.root / "tmp").iterdir() if p.name.startswith(PREFIX))

    def pids(self) -> dict[str, int]:
        found = {}
        for p in (self.root / "pids").iterdir():
            text = p.read_text().strip()
            if text:
                found[p.name] = int(text)
        return found


def max_overlap(spans: list[tuple[float, float]]) -> int:
    events = sorted([(s, 1) for s, _ in spans] + [(e, -1) for _, e in spans], key=lambda x: (x[0], x[1]))
    now = top = 0
    for _, step in events:
        now += step
        top = max(top, now)
    return top


def normalize(out: str, world: Path) -> str:
    out = re.sub(r"・[0-9]+\.[0-9] 秒([）・])", r"・N 秒\1", out)  # 重さの注記の秒（回ごとに変わり、判定に使わない）
    out = re.sub(r"記録 [0-9T:+-]+・記録した回の検査 [0-9]+\.[0-9] 秒", "記録 T・記録した回の検査 N 秒", out)  # キャッシュから返した回の記録の時刻と秒
    return out.replace(str(world), "<W>")


def wait_for(cond, seconds: float = 20.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def gone(pid: int) -> bool:
    for _ in range(100):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    try:
        os.kill(pid, signal.SIGKILL)  # 偽の TLC を置き去りにしない
    except ProcessLookupError:
        return True
    return False


def kill_all(world: World) -> None:
    for pid in world.pids().values():
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


# --- 1. 並びと判定が直列と同じ ---
# 本体の性質は不変条件 Inv と時相の性質 P（#1949）——VIOLATE が Inv を、TEMPORAL（陽性対照の設定の時相の性質が P だけ）が P を破る。行き止まりは性質の陽性対照に数えない
CFG2 = base.CFG + "PROPERTY P\n"
SLOW_FIRST = target(cfg=CFG2, controls=("VIOLATE DELAY:1.2", "TEMPORAL DELAY:0.6", "TEMPORAL"))  # 1 本目と 3 本目は破る性質が違う——終わった順に並べると行の中身が入れ替わる
EQUIV = {
    "通る・2 つの印": ({T1: target(cfg=CFG2, controls=("VIOLATE", "TEMPORAL", "VIOLATE"))}, [], 0),
    "空振り・構文の誤りが混ざる": ({T1: target(cfg=CFG2, controls=("VIOLATE", "SILENT", "PARSE", "VIOLATE"))}, [], 4),
    "本体の反例": ({T1: target(body="VIOLATE", controls=("VIOLATE", "DEADLOCK"))}, [], 1),
    "本体が通らない": ({T1: target(body="PARSE", controls=("VIOLATE", "SILENT"))}, [], 4),
    "終わる順が逆": ({T1: SLOW_FIRST}, [], 0),
    "時間切れ": ({T1: target(cfg=CFG2, controls=("VIOLATE", "SLEEP", "DEADLOCK"))}, ["--timeout", "1"], 4),
    "対象 2 つ": ({T1: target(cfg=CFG2, controls=("VIOLATE", "SILENT")), T2: target(cfg=CFG2, controls=("DEADLOCK", "TEMPORAL", "VIOLATE"))}, [], 4),
    "キャッシュ": ({T1: target(cfg=CFG2, controls=("VIOLATE DELAY:0.4", "TEMPORAL"))}, ["--cache"], 0),
    # 名前が重なる一覧（1 パス目 F6）——`--cache` の 2 本目が 1 本目の記録に当たるかが終わる順で変わらない（直列で回す）
    "名前が重なる（キャッシュ）": ({T1: target(cfg=CFG2, controls=("VIOLATE DELAY:0.4", "TEMPORAL"),
                                         control_list="`Broken0.tla`・`Broken0.cfg`・`Broken1.tla`・`Broken1.cfg`・`Broken0.tla`・`Broken0.cfg`")},
                                ["--cache"], 0),
}


def equivalence(scripts: Path, work: Path, only: str | None = None) -> None:
    for name, (targets, extra, code) in EQUIV.items():
        if only and name != only:
            continue
        outs = {}
        for label, jobs in (("既定", []), ("1", ["--jobs", "1"]), ("3", ["--jobs", "3"])):
            world = World(work / "eq", scripts)  # 回ごとに作り直す（キャッシュも空）——どの回も記録に当たらず、呼び方（偽の TLC のパス）と指紋は同じ
            paths = world.place(targets)
            rc, out = world.run(paths, [*extra, *jobs])
            check(f"並び: {name}（{label}）の終了コード", rc == code, f"{rc} != {code}\n{out}")
            check(f"並び: {name}（{label}）は一時ディレクトリを残さない", not world.leftovers(), str(world.leftovers()))
            outs[label] = normalize(out, world.root)
        check(f"並び: {name} は --jobs 1 と既定で同じ", outs["1"] == outs["既定"], f"\n{outs['1']}\n---\n{outs['既定']}")
        check(f"並び: {name} は --jobs 3 と --jobs 1 で同じ", outs["3"] == outs["1"], f"\n{outs['3']}\n---\n{outs['1']}")


def report_body(text: str) -> tuple[str, int | None]:
    """報告のファイルから、1 行目の pid の行と最後の終わりの印を外した本文と、印の終了コード。"""
    lines = text.split("\n")
    code = None
    if lines and lines[0].startswith("__FORMAL_RERUN_PID__ "):
        lines = lines[1:]
    m = re.search(r"\n?__FORMAL_RERUN_DONE__ exit=([0-9]+)\n?$", "\n".join(lines))
    body = "\n".join(lines)
    if m:
        code, body = int(m.group(1)), body[:m.start()]
    return body.rstrip("\n"), code


def report_equivalence(scripts: Path, work: Path) -> None:
    """(b) `--report` の経路でも、行の並び・判定・終了コードが `--jobs 1` の素の出力と同じ（2 パス目の /code-review）。"""
    for name in ("終わる順が逆", "空振り・構文の誤りが混ざる", "キャッシュ"):
        targets, extra, code = EQUIV[name]
        world = World(work / "eq-report", scripts)
        paths = world.place(targets)
        rc, plain = world.run(paths, [*extra, "--jobs", "1"])
        plain_n = normalize(plain, world.root).rstrip("\n")
        world = World(work / "eq-report", scripts)
        paths = world.place(targets)
        report = world.root / "report.txt"
        rc2, _ = world.run(paths, [*extra, "--jobs", "3", "--report", str(report)])
        body, mark = report_body(report.read_text(encoding="utf-8"))
        check(f"報告の並び: {name} の終了コードと印", rc == code and rc2 == code and mark == code, f"{rc} {rc2} {mark} != {code}")
        check(f"報告の並び: {name} の本文が --jobs 1 の素の出力と同じ", normalize(body, world.root) == plain_n,
              f"\n{normalize(body, world.root)}\n---\n{plain_n}")


# --- 2・3. 並列に走り、高々 N 本・本体は直列 ---
def concurrency(scripts: Path, work: Path) -> None:
    files = base.two_bodies("PASS DELAY:0.3", "PASS DELAY:0.3")
    for i in range(1, 5):
        files[f"Broken{i}.tla"] = f"---- MODULE Broken{i} ----\n\\* FAKE:VIOLATE DELAY:0.6\n====\n"
        files[f"Broken{i}.cfg"] = base.CFG
    files["Broken0.tla"] = "---- MODULE Broken0 ----\n\\* FAKE:VIOLATE DELAY:0.6\n====\n"
    controls = "・".join(f"`Broken{i}.tla`・`Broken{i}.cfg`" for i in range(5))
    files["README.md"] = re.sub(r"\| 陽性対照のファイル \|[^\n]*", f"| 陽性対照のファイル | {controls} |", files["README.md"])
    for label, jobs, want in (("既定", [], 1), ("--jobs 1", ["--jobs", "1"], 1), ("--jobs 2", ["--jobs", "2"], 2), ("--jobs 3", ["--jobs", "3"], 3)):
        world = World(work / "conc", scripts)
        rc, out = world.run(world.place({T1: files}), jobs)
        check(f"並列: {label} の終了コード", rc == 0, out)
        spans = world.intervals()
        broken = [spans[f"Broken{i}.tla"] for i in range(5)]
        bodies = [spans["Order.tla"], spans["Second.tla"]]
        check(f"並列: {label} の陽性対照は同時に {want} 本まで", max_overlap(broken) == want, f"{max_overlap(broken)} 本: {broken}")
        check(f"並列: {label} の本体は直列", max_overlap(bodies) == 1, str(bodies))
        check(f"並列: {label} の本体は陽性対照より前に終わる", max(e for _, e in bodies) <= min(s for s, _ in broken))


# --- 4. 信号 ---
SLEEPY3 = target(controls=("SLEEPY", "SLEEPY", "SLEEPY"))


def signals(scripts: Path, work: Path, sigs=(signal.SIGTERM, signal.SIGINT, signal.SIGHUP)) -> None:
    for sig in sigs:
        world = World(work / f"sig-{sig.name}", scripts)
        proc = subprocess.Popen(world.argv(world.place({T1: SLEEPY3}), ["--jobs", "3"]), cwd=world.root, env=world.env(),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=from_defaults)
        try:
            check(f"信号 {sig.name}: 3 本が並列に起きた", wait_for(lambda: len(world.pids()) == 3), str(world.pids()))
            pids = world.pids()
            proc.send_signal(sig)
            try:
                out, _ = proc.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate()
                raise Failed(f"信号 {sig.name}: 20 秒で終わらない（走っている TLC を待っている）")
            check(f"信号 {sig.name}: 128+信号で終わる", proc.returncode == 128 + sig, f"{proc.returncode}\n{out}")
            check(f"信号 {sig.name}: 偽の TLC を全部止めた", all(gone(p) for p in pids.values()), str(pids))
            check(f"信号 {sig.name}: 一時ディレクトリを残さない", not world.leftovers(), str(world.leftovers()))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            kill_all(world)


def inherited(scripts: Path, work: Path) -> None:
    """テストを走らせる側が SIGINT・SIGHUP を無視にしていても（`( … ) &`・`nohup`）、信号の検査が同じに通る（#2001）。
    テストの側で無視にしてから `signals` を当てる——試料の起こし方が扱いを既定に戻さなければ、ここで 20 秒の期限に落ちる。"""
    saved = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGHUP)}
    try:
        for sig in saved:
            signal.signal(sig, signal.SIG_IGN)
        try:
            signals(scripts, work, sigs=tuple(saved))
        except Failed as e:
            raise Failed(f"走らせる側が無視: {e}") from None
    finally:
        for sig, old in saved.items():
            signal.signal(sig, signal.SIG_DFL if old is None else old)


def report_signal(scripts: Path, work: Path) -> None:
    world = World(work / "report", scripts)
    report = world.root / "report.txt"
    proc = subprocess.Popen(world.argv(world.place({T1: SLEEPY3}), ["--jobs", "3", "--report", str(report)]), cwd=world.root,
                            env=world.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=from_defaults)
    try:
        check("報告: 3 本が並列に起きた", wait_for(lambda: len(world.pids()) == 3), str(world.pids()))
        pids = world.pids()
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            raise Failed("報告: 20 秒で終わらない")
        text = report.read_text(encoding="utf-8")
        check("報告: 143 で終わり、印も 143", proc.returncode == 143 and text.rstrip().endswith("__FORMAL_RERUN_DONE__ exit=143"), text[-300:])
        check("報告: 偽の TLC を全部止めた", all(gone(p) for p in pids.values()), str(pids))
        check("報告: 一時ディレクトリを残さない", not world.leftovers())
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        kill_all(world)


# --- 5. 1 本の例外——走っている回と、止めると決めた後に起きた回を止める ---
RAISER = """import importlib.util, os, sys, time
scripts, pids = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("rerun", os.path.join(scripts, "check-formal-rerun.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
real = m.timed
def timed(runs, where, name, timeout, started=None, cache=False):
    if name == "Broken1":  # Broken0 が走り出してから上げる
        while not os.path.exists(os.path.join(pids, "Broken0.tla")):
            time.sleep(0.02)
        raise RuntimeError("試料の例外")
    if name == "Broken2":  # 止めると決めた後に起きる
        time.sleep(1.0)
    return real(runs, where, name, timeout, started, cache)
m.timed = timed
try:
    sys.exit(m.main(sys.argv[3:]))
except Exception as e:
    m.unexpected(e); sys.exit(2)
"""


def raising(scripts: Path, work: Path) -> None:
    raising_once(scripts, work, report=False)
    raising_once(scripts, work, report=True)  # (b) `--report` の経路（2 パス目の /code-review）


def raising_once(scripts: Path, work: Path, report: bool) -> None:
    world = World(work / "raise", scripts)
    wrapper = world.root / "raiser.py"
    wrapper.write_text(RAISER, encoding="utf-8")
    paths = world.place({T1: SLEEPY3})
    begun = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, "-I", str(wrapper), str(scripts), str(world.root / "pids"), str(world.root / "repo"), *paths,
                               "--jobs", "3", *(["--report", str(world.root / "report.txt")] if report else [])],
                              capture_output=True, text=True, cwd=world.root, env=world.env(), timeout=30, preexec_fn=from_defaults)
    except subprocess.TimeoutExpired:
        kill_all(world)
        raise Failed("例外: 30 秒で終わらない（走っている TLC か、後から起きた TLC を待っている）")
    took = time.monotonic() - begun
    try:
        said = (world.root / "report.txt").read_text(encoding="utf-8") if report else proc.stdout + proc.stderr
        label = "例外（--report）" if report else "例外"
        check(f"{label}: 2 で終わる", proc.returncode == 2 and "試料の例外" in said, f"{proc.returncode}\n{said}")
        if report:
            check(f"{label}: 印も 2", report_body(said)[1] == 2, said[-300:])
        check(f"{label}: 眠る TLC を待たずに終わる（止めると決めた後に起きた回も止める）", took < 15, f"{took:.1f} 秒")
        check(f"{label}: 偽の TLC を全部止めた", all(gone(p) for p in world.pids().values()), str(world.pids()))
        check(f"{label}: 一時ディレクトリを残さない", not world.leftovers(), str(world.leftovers()))
    finally:
        kill_all(world)


# --- 5b. 起こしている途中・止めている途中に届いた信号と、止める相手（1 パス目 F1・F2） ---
MIDWAY = """import importlib.util, json, os, signal, sys, threading, time
scripts, pids, mode, log = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
spec = importlib.util.spec_from_file_location("rerun", os.path.join(scripts, "check-formal-rerun.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def asleep(n):
    return os.path.exists(os.path.join(pids, f"Broken{n}.tla"))
if mode == "submit":  # 2 本目を起こした直後、Broken0 が眠り始めてから、自分に SIGTERM——起こしている途中に届く
    real_submit = m.ThreadPoolExecutor.submit
    count = [0]
    def submit(self, *a, **k):
        f = real_submit(self, *a, **k)
        count[0] += 1
        if count[0] == 2:
            while not asleep(0):
                time.sleep(0.02)
            os.kill(os.getpid(), signal.SIGTERM)
            time.sleep(1.0)  # 信号の処理（Interrupted）はここで上がる
        return f
    m.ThreadPoolExecutor.submit = submit
if mode in ("settle", "entry"):  # Broken1 が例外を上げて止める処理に入り、その途中（最初に止める直前）に SIGTERM が届く——1 本の例外の後の信号
    real_timed = m.timed
    def timed(runs, where, name, timeout, started=None, cache=False):
        if name == "Broken1":
            while not asleep(0):
                time.sleep(0.02)
            raise RuntimeError("試料の例外")
        return real_timed(runs, where, name, timeout, started, cache)
    m.timed = timed
if mode == "entry":  # 止める処理の最初（最初の取り消し）を呼んだ瞬間に SIGTERM——止める処理の入口の窓（2 パス目の /code-review・狭いパスの V1）
    fired = [False]
    def prof(frame, event, arg):
        if event == "call" and frame.f_code.co_name == "cancel" and not fired[0]:
            fired[0] = True
            os.kill(os.getpid(), signal.SIGTERM)
            time.sleep(0.3)
    sys.setprofile(prof)  # 親のスレッドだけに効く
real_with = m.tlc.with_group
sent = [False]
def with_group(proc, sig):
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"pid": proc.pid, "returncode": proc.returncode}) + "\\n")
    if mode == "settle" and not sent[0] and threading.current_thread() is threading.main_thread():  # 止めている途中（親のスレッドの止める処理）に信号
        sent[0] = True
        os.kill(os.getpid(), signal.SIGTERM)
        time.sleep(0.5)
    return real_with(proc, sig)
m.tlc.with_group = with_group
try:
    sys.exit(m.main(sys.argv[5:]))
except Exception as e:
    m.unexpected(e); sys.exit(2)
"""


def midway(scripts: Path, work: Path, only: str | None = None) -> None:
    for mode in ("submit", "settle", "entry", "reaped"):
        if only and mode != only:
            continue
        world = World(work / f"midway-{mode}", scripts)
        wrapper = world.root / "midway.py"
        wrapper.write_text(MIDWAY, encoding="utf-8")
        calls = world.root / "with-group.jsonl"
        controls = ("VIOLATE", "SLEEPY", "SLEEPY") if mode == "reaped" else ("SLEEPY", "SLEEPY", "SLEEPY")
        paths = world.place({T1: target(controls=controls)})
        proc = subprocess.Popen([sys.executable, "-I", str(wrapper), str(scripts), str(world.root / "pids"), mode, str(calls),
                                 str(world.root / "repo"), *paths, "--jobs", "3"], cwd=world.root, env=world.env(),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=from_defaults)
        try:
            if mode == "reaped":  # 起こし終えて眠ってから、外から SIGTERM
                check("途中の信号（reaped）: 2 本が眠った", wait_for(lambda: len(world.pids()) == 2), str(world.pids()))
                check("途中の信号（reaped）: 反例の陽性対照が終わった", wait_for(lambda: world.log.is_file() and "end Broken0.tla" in world.log.read_text()))
                proc.send_signal(signal.SIGTERM)
            begun = time.monotonic()
            try:
                out, _ = proc.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate()
                raise Failed(f"途中の信号（{mode}）: 20 秒で終わらない（走っている TLC を待っている）")
            took = time.monotonic() - begun
            want = 2 if mode in ("settle", "entry") else 143  # 例外で止めた回は最初に止めた理由（例外）で終わる
            check(f"途中の信号（{mode}）: {want} で終わる（最初に止めた理由）", proc.returncode == want, f"{proc.returncode}\n{out}")
            check(f"途中の信号（{mode}）: 眠る TLC を待たずに終わる", took < 15, f"{took:.1f} 秒")
            check(f"途中の信号（{mode}）: 偽の TLC を全部止めた", all(gone(p) for p in world.pids().values()), str(world.pids()))
            check(f"途中の信号（{mode}）: 一時ディレクトリを残さない", not world.leftovers(), str(world.leftovers()))
            sent = [json.loads(line) for line in calls.read_text(encoding="utf-8").splitlines()] if calls.is_file() else []
            check(f"途中の信号（{mode}）: 終わって回収した検査器のグループには送らない",
                  all(c["returncode"] is None for c in sent), str(sent))
            if mode == "reaped":
                check("途中の信号（reaped）: 眠る 2 本には送った", len(sent) >= 2, str(sent))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            kill_all(world)


# --- 6. SIGKILL の後の回収 ---
def killed(scripts: Path, work: Path) -> None:
    world = World(work / "killed", scripts)
    proc = subprocess.Popen(world.argv(world.place({T1: target(controls=("SLEEPY", "SLEEPY"))}), ["--jobs", "2"]), cwd=world.root,
                            env=world.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=from_defaults)
    try:
        check("回収: 2 本が並列に起きた", wait_for(lambda: len(world.pids()) == 2), str(world.pids()))
        proc.kill()
        proc.wait()
        tlc = _load("check_tlc_under_test", scripts / "check-tlc.py")
        left = world.leftovers()
        check("回収: SIGKILL の後に一時ディレクトリが残る", len(left) == 1, str(left))
        record = (world.root / "tmp" / left[0] / tlc.GROUP_FILE).read_text(encoding="ascii").split()
        check("回収: 記録に本体と陽性対照 2 本のグループが並ぶ", len(record) == 3, str(record))
        os.killpg(int(record[-1]), signal.SIGKILL)  # 最後に記録したグループを先に止める
        check("回収: 止めたグループが居なくなった", wait_for(lambda: not group_alive(int(record[-1])), 5))
        gone_, kept = tlc.reclaim(PREFIX, base=world.root / "tmp")
        check("回収: 1 本でも走っていれば消さない", not gone_ and len(kept) == 1, f"{gone_} {kept}")
        for group in record:
            if group_alive(int(group)):
                os.killpg(int(group), signal.SIGKILL)
        check("回収: 全部のグループが居なくなった", wait_for(lambda: not any(group_alive(int(g)) for g in record), 5))
        gone_, kept = tlc.reclaim(PREFIX, base=world.root / "tmp")
        check("回収: 全部止めれば消す", len(gone_) == 1 and not kept and not world.leftovers(), f"{gone_} {kept} {world.leftovers()}")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        kill_all(world)


def group_alive(group: int) -> bool:
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# --- 7. running_group の読み方 ---
def dead_group() -> int:
    proc = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True, check=True)
    return int(proc.stdout)


def reading(scripts: Path, work: Path) -> None:
    tlc = _load("check_tlc_reading", scripts / "check-tlc.py")
    alive = subprocess.Popen(["sleep", "30"], start_new_session=True)
    dead = dead_group()
    try:
        cases = {
            "前の版の改行の無い 1 つ": (f"{alive.pid}".encode(), alive.pid),
            "居ない行の後の居る行": (f"{dead}\n{alive.pid}\n".encode(), alive.pid),
            "どれも居ない": (f"{dead}\n".encode(), None),
            "読めない行が 1 つ混ざる": (f"{dead}\nx\n{alive.pid}\n".encode(), tlc.UNREADABLE),
            "居ない行と読めない行": (f"{dead}\nx\n".encode(), tlc.UNREADABLE),
            "空": (b"", tlc.UNREADABLE),
            "0 が混ざる": (f"{alive.pid}\n0\n".encode(), tlc.UNREADABLE),
        }
        for name, (raw, want) in cases.items():
            d = work / "reading"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
            (d / tlc.GROUP_FILE).write_bytes(raw)
            got = tlc.running_group(d)
            check(f"読み方: {name}", got == want, f"{got!r} != {want!r}")
    finally:
        alive.kill()
        alive.wait()


# --- 8. 引数と既定 ---
def arguments(scripts: Path, work: Path) -> None:
    world = World(work / "args", scripts)
    paths = world.place({T1: target()})
    for bad in ("0", "-1", "x", "", "1.5"):
        rc, out = world.run(paths, [f"--jobs={bad}"])
        check(f"引数: --jobs={bad!r} は 2", rc == 2, f"{rc}\n{out}")
        check(f"引数: --jobs={bad!r} では TLC を起こさない", not world.log.is_file())
    rerun = _load("rerun_defaults", scripts / TARGET)
    check("引数: rerun の jobs の既定は 1", inspect.signature(rerun.rerun).parameters["jobs"].default == 1)


CHECKS = {
    "並び": equivalence,
    "並列": concurrency,
    "信号": signals,
    "信号（走らせる側が無視）": inherited,
    "報告": report_signal,
    "報告の並び": report_equivalence,
    "例外": raising,
    "途中の信号": midway,
    "回収": killed,
    "読み方": reading,
    "引数": arguments,
}

# (名前, ファイル, 壊す前, 壊した後, 落ちるはずの検査（「検査:試料」ならその試料だけ）, 落ちるはずの表明の名前の頭)
WAIT_LOOP = """        pending = set(futures)
        while pending:  # 区切って待つ——覚えた信号を決まった所で見る（信号を受けたスレッドが待ちの中のスレッドとは限らない）
            stop_if_signalled()
            done, pending = wait_futures(pending, timeout=JOBS_POLL, return_when=FIRST_EXCEPTION)
            for future in done:
                if future.exception() is not None:
                    raise future.exception()
        results = [future.result() for future in futures]
"""
MUTATIONS = [
    # 待ちのループで終わった順に集める（1 パス目 F7——全部終わった futures に as_completed を当てても終わった順にならない）
    ("終わった順に並べる", TARGET, WAIT_LOOP,
     WAIT_LOOP.replace("        pending = set(futures)\n", "        pending = set(futures)\n        order = []\n")
              .replace("                    raise future.exception()\n", "                    raise future.exception()\n                order.append(future)\n")
              .replace("[future.result() for future in futures]", "[future.result() for future in order]"),
     "並び:終わる順が逆", "並び: 終わる順が逆 は --jobs 3"),
    ("--jobs を使わず直列", TARGET, "    if jobs <= 1 or len(names) <= 1 or len(set(names)) < len(names):", "    if True:", "並列", "並列:"),
    ("名前が重なる一覧も並列", TARGET, "    if jobs <= 1 or len(names) <= 1 or len(set(names)) < len(names):",
     "    if jobs <= 1 or len(names) <= 1:", "並び:名前が重なる（キャッシュ）", "並び: 名前が重なる（キャッシュ） は --jobs 3"),
    ("N を超えて起こす", TARGET, "ThreadPoolExecutor(max_workers=jobs,", "ThreadPoolExecutor(max_workers=len(names),", "並列", "並列:"),
    ("CLI が --jobs を渡さない", TARGET, "args.cache, int(args.jobs))", "args.cache, 1)", "並列", "並列:"),
    ("止めるときに走っている検査器を止めない", TARGET, "    for proc in running:\n        tlc.with_group(proc, signal.SIGKILL)\n",
     "    for proc in running:\n        pass\n", "信号", "信号 SIGTERM:"),
    ("回収した検査器のグループにも送る", TARGET, "[proc for proc in procs if proc.returncode is None]", "list(procs)",
     "途中の信号:reaped", "途中の信号（reaped）: 終わって回収した"),
    ("止める処理の途中の信号を例外にする", TARGET, "        if not got:\n            got.append(signum)\n",
     "        raise tlc.Interrupted(signum)\n", "途中の信号:settle", "途中の信号（settle）:"),
    ("並列の間も信号の扱いを差し替えない", TARGET, "old is tlc._on_signal}", "False}", "途中の信号:entry", "途中の信号（entry）:"),
    ("待ちのループで覚えた信号を見ない", TARGET, "            stop_if_signalled()\n            done, pending", "            done, pending",
     "途中の信号:reaped", "途中の信号（reaped）:"),
    ("止めると決めた後に起きた回を止めない", TARGET, "        if late:", "        if False:", "例外", "例外:"),
    ("0 本を通す", TARGET, "    if not args.jobs.isdigit() or int(args.jobs) < 1:", "    if not args.jobs.isdigit():", "引数", "引数: --jobs='0'"),
    ("rerun の既定を並列にする", TARGET, "cache: bool = False, jobs: int = 1)", "cache: bool = False, jobs: int = 4)", "引数", "引数: rerun の jobs"),
    ("グループの記録を上書きする", "check-tlc.py", 'open(Path(directory) / GROUP_FILE, "a", encoding="utf-8")',
     'open(Path(directory) / GROUP_FILE, "w", encoding="utf-8")', "回収", "回収: 記録に"),
    ("最初の居ないグループで探すのをやめる", "check-tlc.py", "        except (OSError, OverflowError):\n            continue\n",
     "        except (OSError, OverflowError):\n            return None\n", "回収", "回収: 1 本でも"),
    ("読めない行を飛ばす", "check-tlc.py", 'groups = [int(line) for line in raw.decode("ascii").split()]',
     'groups = [int(line) for line in raw.decode("ascii").split() if line.isdigit()]', "読み方", "読み方: 読めない行"),
    ("最初の行だけ読む", "check-tlc.py", 'groups = [int(line) for line in raw.decode("ascii").split()]',
     'groups = [int(line) for line in raw.decode("ascii").split()[:1]]', "読み方", "読み方: 居ない行の後"),
]


def copy_scripts(dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(SCRIPTS, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def main() -> int:
    only = sys.argv[1:] or None
    with tempfile.TemporaryDirectory(prefix="test-formal-rerun-jobs-") as tmpdir:
        work = Path(tmpdir).resolve()
        scripts = copy_scripts(work / "plugin" / "scripts")
        print("本体どおり")
        for name, fn in CHECKS.items():
            if only and name not in only:
                continue
            fn(scripts, work / "w")
            print(f"  ok   {name}")
        if only:
            return 0
        print("変異テスト")
        for name, filename, before, after, killer, expected in MUTATIONS:
            mutated = copy_scripts(work / "mutant" / "scripts")
            path = mutated / filename
            text = path.read_text(encoding="utf-8")
            check(f"壊す箇所がちょうど 1 回: {name}", text.count(before) == 1, f"{text.count(before)} 回")
            path.write_text(text.replace(before, after), encoding="utf-8")
            check_name, _, fixture = killer.partition(":")  # 「検査:試料」は、その試料だけで当てる（落ちたのがその試料であることを判別する）
            try:
                if fixture:
                    CHECKS[check_name](mutated, work / "m", fixture)
                else:
                    CHECKS[check_name](mutated, work / "m")
            except Failed as e:
                # 名指した検査の、名指した表明で落ちること（ほかの表明で落ちたのは、その変異を判別したことにならない——1 パス目 F7）
                check(f"変異が名指した表明で落ちる: {name}", str(e).startswith(expected), f"{expected!r} でなく: {str(e).splitlines()[0][:120]}")
                print(f"  ok   {name}（{killer}: {str(e).splitlines()[0][:80]}）")
                continue
            raise Failed(f"変異が素通りした: {name}（{killer} が落ちない）")
        print(f"OK: 検査 {len(CHECKS)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Failed as e:
        print(f"NG: {e}")
        sys.exit(1)
