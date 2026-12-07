#!/usr/bin/env python3
"""`check-formal-rerun.py --jobs`（陽性対照を並列に走らせる。#1881 の案 2）と、`check-tlc.py` の複数のプロセスグループの記録の回帰テスト。

    python3 scripts/test-check-formal-rerun-jobs.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。
**本物の TLC は走らせない**——偽の TLC（モデルのファイルの中の印 `FAKE:<形>` を読んで TLC 2.19 の出力の行の形を出し、起動と終わりの時刻を記録のファイルに 1 行ずつ書く）を
絶対パスで呼び方に書く。試料の正本の組み方（`target`）は `test-check-formal-rerun.py` を読み込む——写さない。
**`TMPDIR`・`SPEC_LOOP_TLC_CACHE`・`HOME` は試料ごとの一時ディレクトリ**——利用者の `$TMPDIR`・`~/.cache` を触らない。

見るもの:

1. **`--jobs N` の判定・終了コード・行の並びが、`--jobs` なし・`--jobs 1` と同じ**（Issue の受入基準 4）——本体の通る・反例・通らない、陽性対照の反例（3 つの印）・空振り・構文の誤り・時間切れ、
   対象 2 つ、`--cache`、**最初の陽性対照がいちばん遅く、終わる順が一覧の順と逆になる試料**。比べる前に行の秒（`・<秒> 秒）`）だけを直す。
2. **陽性対照が実際に並列に走り、同時に高々 N 本**——偽の TLC の起動と終わりの時刻の区間で見る。**陽性対照**: `--jobs` なし・`--jobs 1` では区間が重ならない。
3. **本体は直列のまま**——本体 2 つの区間が重ならず、陽性対照より前に終わる。
4. **信号（SIGTERM・SIGINT・SIGHUP）で、並列に走っている偽の TLC を全部止め、一時ディレクトリを残さず、128+信号で終わる**。`--report` の回は印もその値。
5. **1 本が想定外の例外を上げたら、走っている回と、止めると決めた後に起きた回を止めてから 2 で終わる**（眠る偽の TLC を待たない）。
6. **SIGKILL の後、記録に複数のプロセスグループが残り、回収はどれか 1 つでも走っていれば消さず、全部止めれば消す**（最後に記録したグループを先に止める）。
7. **`running_group` の読み方**——前の版の改行の無い 1 つ・複数の行・居ない行の後の居る行・どれも居ない・読めない行が 1 つ混ざる・空・0。
8. **`--jobs` は 1 以上の整数で、ほかは 2**。`rerun` の `jobs` の既定は 1（dev-loop の `formal-sync.py` が読み込んで既定で呼ぶ）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした検査が落ちることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。
"""
from __future__ import annotations

import importlib.util
import inspect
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
        proc = subprocess.run(self.argv(paths, extra), capture_output=True, text=True, cwd=self.root, env=self.env(), timeout=timeout)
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
SLOW_FIRST = target(controls=("VIOLATE DELAY:1.2", "TEMPORAL DELAY:0.6", "DEADLOCK"))
EQUIV = {
    "通る・3 つの印": ({T1: target(controls=("VIOLATE", "TEMPORAL", "DEADLOCK"))}, [], 0),
    "空振り・構文の誤りが混ざる": ({T1: target(controls=("VIOLATE", "SILENT", "PARSE", "VIOLATE"))}, [], 4),
    "本体の反例": ({T1: target(body="VIOLATE", controls=("VIOLATE", "DEADLOCK"))}, [], 1),
    "本体が通らない": ({T1: target(body="PARSE", controls=("VIOLATE", "SILENT"))}, [], 4),
    "終わる順が逆": ({T1: SLOW_FIRST}, [], 0),
    "時間切れ": ({T1: target(controls=("VIOLATE", "SLEEP", "DEADLOCK"))}, ["--timeout", "1"], 4),
    "対象 2 つ": ({T1: target(controls=("VIOLATE", "SILENT")), T2: target(controls=("DEADLOCK", "TEMPORAL", "VIOLATE"))}, [], 4),
    "キャッシュ": ({T1: target(controls=("VIOLATE DELAY:0.4", "TEMPORAL"))}, ["--cache"], 0),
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
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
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


def report_signal(scripts: Path, work: Path) -> None:
    world = World(work / "report", scripts)
    report = world.root / "report.txt"
    proc = subprocess.Popen(world.argv(world.place({T1: SLEEPY3}), ["--jobs", "3", "--report", str(report)]), cwd=world.root,
                            env=world.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
    world = World(work / "raise", scripts)
    wrapper = world.root / "raiser.py"
    wrapper.write_text(RAISER, encoding="utf-8")
    paths = world.place({T1: SLEEPY3})
    begun = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, "-I", str(wrapper), str(scripts), str(world.root / "pids"), str(world.root / "repo"), *paths,
                               "--jobs", "3"], capture_output=True, text=True, cwd=world.root, env=world.env(), timeout=30)
    except subprocess.TimeoutExpired:
        kill_all(world)
        raise Failed("例外: 30 秒で終わらない（走っている TLC か、後から起きた TLC を待っている）")
    took = time.monotonic() - begun
    try:
        check("例外: 2 で終わる", proc.returncode == 2 and "試料の例外" in proc.stdout + proc.stderr, f"{proc.returncode}\n{proc.stdout}{proc.stderr}")
        check("例外: 眠る TLC を待たずに終わる（止めると決めた後に起きた回も止める）", took < 15, f"{took:.1f} 秒")
        check("例外: 偽の TLC を全部止めた", all(gone(p) for p in world.pids().values()), str(world.pids()))
        check("例外: 一時ディレクトリを残さない", not world.leftovers(), str(world.leftovers()))
    finally:
        kill_all(world)


# --- 6. SIGKILL の後の回収 ---
def killed(scripts: Path, work: Path) -> None:
    world = World(work / "killed", scripts)
    proc = subprocess.Popen(world.argv(world.place({T1: target(controls=("SLEEPY", "SLEEPY"))}), ["--jobs", "2"]), cwd=world.root,
                            env=world.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
    "報告": report_signal,
    "例外": raising,
    "回収": killed,
    "読み方": reading,
    "引数": arguments,
}

# (名前, ファイル, 壊す前, 壊した後, 落ちるはずの検査)
MUTATIONS = [
    ("終わった順に並べる", TARGET, "        return [future.result() for future in futures]",
     "        return [future.result() for future in __import__('concurrent.futures').futures.as_completed(futures)]", "並び"),
    ("--jobs を使わず直列", TARGET, "    if jobs <= 1 or len(names) <= 1:", "    if True:", "並列"),
    ("N を超えて起こす", TARGET, "ThreadPoolExecutor(max_workers=jobs,", "ThreadPoolExecutor(max_workers=len(names),", "並列"),
    ("CLI が --jobs を渡さない", TARGET, "args.cache, int(args.jobs))", "args.cache, 1)", "並列"),
    ("止めるときに走っている検査器を止めない", TARGET, "        for proc in running:\n            tlc.with_group(proc, signal.SIGKILL)\n",
     "        for proc in running:\n            pass\n", "信号"),
    ("止めると決めた後に起きた回を止めない", TARGET, "        if late:", "        if False:", "例外"),
    ("0 本を通す", TARGET, "    if not args.jobs.isdigit() or int(args.jobs) < 1:", "    if not args.jobs.isdigit():", "引数"),
    ("rerun の既定を並列にする", TARGET, "cache: bool = False, jobs: int = 1)", "cache: bool = False, jobs: int = 4)", "引数"),
    ("グループの記録を上書きする", "check-tlc.py", 'open(Path(directory) / GROUP_FILE, "a", encoding="utf-8")',
     'open(Path(directory) / GROUP_FILE, "w", encoding="utf-8")', "回収"),
    ("最初の居ないグループで探すのをやめる", "check-tlc.py", "        except (OSError, OverflowError):\n            continue\n",
     "        except (OSError, OverflowError):\n            return None\n", "回収"),
    ("読めない行を飛ばす", "check-tlc.py", 'groups = [int(line) for line in raw.decode("ascii").split()]',
     'groups = [int(line) for line in raw.decode("ascii").split() if line.isdigit()]', "読み方"),
    ("最初の行だけ読む", "check-tlc.py", 'groups = [int(line) for line in raw.decode("ascii").split()]',
     'groups = [int(line) for line in raw.decode("ascii").split()[:1]]', "読み方"),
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
        for name, filename, before, after, killer in MUTATIONS:
            mutated = copy_scripts(work / "mutant" / "scripts")
            path = mutated / filename
            text = path.read_text(encoding="utf-8")
            check(f"壊す箇所がちょうど 1 回: {name}", text.count(before) == 1, f"{text.count(before)} 回")
            path.write_text(text.replace(before, after), encoding="utf-8")
            try:
                CHECKS[killer](mutated, work / "m")
            except Failed as e:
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
