#!/usr/bin/env python3
"""`tlc-cache.py`（TLC の検査の結果を入力の指紋でキャッシュする。#1881）と、それを使う `check-formal-rerun.py --cache`・`formal-statechart.py --cache` の回帰テスト。

    python3 scripts/test-tlc-cache.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。
**本物の TLC は走らせない**——偽の TLC（起動のたびに記録のファイルに 1 行書き、`-dump` があれば状態グラフを書く）を絶対パスで呼び方に書き、**起動の回数で「TLC を起こしたか」を見る**。
**キャッシュの置き場所は環境変数 `SPEC_LOOP_TLC_CACHE` で一時ディレクトリに向け、`HOME`・`XDG_CACHE_HOME` も一時ディレクトリにする**——利用者の `~/.cache` に書かない。

見るもの（Issue の完了条件）:

1. **入力を変えずに 2 回目を走らせると、偽の TLC を起こさずに同じ終了コード・出力・状態グラフが返り、`キャッシュから（指紋` が出る**（`tlc-cache.py` の CLI・`check-formal-rerun.py --cache`・`formal-statechart.py --cache`）。
2. **`.tla`・`.cfg`・TLC のファイル（偽の TLC のバイト）・オプションのどれか 1 つを変えると当たらない**——変異ごとに、変えた後の 2 回目は当たる（陽性対照）。
3. **判定を出して走りきった回だけを記録する**——判定の印は `check-formal-rerun.py` と同じ（正式版の v1.8.0 の `Temporal property <名前> was violated.` も。#1892）。
   `-dumpTrace` の回・時間切れの回は記録しない。`-dump` の書く先が作業ディレクトリの外・TLC のファイルを決められない呼び方は使わない。壊れた記録・コマンドの食い違う記録は使わない。
4. **`--cache` を付けなければ前と同じ**——毎回起こし、置き場所に何も書かない。

**変異テストを含む。** `tlc-cache.py` を 1 箇所ずつ壊し、名指しした検査が落ちることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。
**変異は 4 つまで並列に当て（`--jobs`）、名指しした検査が落ちたところで止める**（#2179）——**ほかの検査が落ちても止めない**。壊していない本体は止めずに全部を見る。
**等価な変異（コメントだけを足した本体）が素通りと判定されること**も毎回見る。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import importlib.util
import json
import multiprocessing
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
TARGET = "tlc-cache.py"
MARK = "__TLC_CACHE__"
HIT = "キャッシュから（指紋"
STORED = "走らせて記録した（指紋"

FAKE_TLC = f"""#!{sys.executable}
import os, sys, time
args = sys.argv[1:]
with open(os.environ["FAKE_TLC_LOG"], "a", encoding="utf-8") as log:
    log.write(" ".join(args) + "\\n")
text = open(args[-1], encoding="utf-8").read()
if "FAKE:SLOW" in text:
    time.sleep(30)
if "FAKE:KILLED" in text:  # 判定の印を出してから殺される（判定の印の無い回とは別に、負の終了コードだけで記録しないことを見る）
    import signal
    print("Model checking completed. No error has been found.")
    print("Finished in 01s at (2026-12-07 00:00:00)", flush=True)
    os.kill(os.getpid(), signal.SIGKILL)
if "FAKE:EXIT137" in text:  # `sh` が子の SIGKILL を 128+9 で返した形（Linux の dash）
    print("Model checking completed. No error has been found.")
    print("Finished in 01s at (2026-12-07 00:00:00)"); sys.exit(137)
if "FAKE:VIOLATE_OOM" in text:  # 違反を出した後に落ちる（-continue の回）
    print("Error: Invariant Inv is violated.")
    print("Exception in thread main java.lang.OutOfMemoryError: Java heap space"); sys.exit(1)
if "FAKE:NOVERDICT" in text:
    print("Exception in thread main java.lang.OutOfMemoryError: Java heap space"); sys.exit(1)
if "-dump" in args:
    i = args.index("-dump") + 1
    name = args[i + 1] if args[i].startswith("dot") else args[i]
    if args[i].startswith("dot") and not name.endswith(".dot"):  # 本物の TLC 2.19 と同じく .dot を足す
        name += ".dot"
    open(name, "w", encoding="utf-8").write("digraph {{ 1 -> 2 }} // " + str(len(text)) + "\\n")
    open(args[-1][:-4] + ".dump_liveness.dot", "w", encoding="utf-8").write("liveness\\n")
print("TLC2 Version 2.19 of 08 August 2024 (偽物)")
if "FAKE:TEMPORAL1" in text:  # 正式版の v1.8.0 の性質 1 つの違反の行（#1892 で本物の TLC から取った。v1.8.0 も違反の回に `Finished in` を出す）
    print("Error: Temporal property P was violated.")
    print("3 states generated, 2 distinct states found, 0 states left on queue.")
    print("Finished in 00s at (2026-12-09 14:48:52)"); sys.exit(13)
if "FAKE:VIOLATE" in text:
    print("Error: Invariant Inv is violated.")
    print("5 states generated, 4 distinct states found, 1 states left on queue.")
    print("Finished in 01s at (2026-12-07 00:00:00)"); sys.exit(12)
print("Model checking completed. No error has been found.")
print("10 states generated, 7 distinct states found, 0 states left on queue.")
print("Finished in 01s at (2026-12-07 00:00:00)"); sys.exit(0)
# 版の印（変異で書き換える）: v1
"""
CFG = "INIT Init\nNEXT Next\nINVARIANT Inv\n"

FAILS: list[str] = []
STOP_AT: str | None = None  # 変異の回だけ: この名前で始まる検査が落ちたら、残りを見ずに止まる

MUTANT_JOBS_MAX = max(1, min(4, os.cpu_count() or 1))  # 変異を同時に観測するプロセスの数の上限（test-ledger.py と同じ）
MUTANT_JOBS = MUTANT_JOBS_MAX
pool_sizes: list[int] = []


class _MutantPool(concurrent.futures.ProcessPoolExecutor):
    """変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（`--pool-size` が出す）。
    `FAILS`・`STOP_AT` はプロセスごとに 1 つ——スレッドにしない。"""

    def __init__(self, max_workers, **kwargs):
        pool_sizes.append(max_workers)
        super().__init__(max_workers, **kwargs)


class Found(Exception):
    """名指しした検査が落ちた。"""


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        FAILS.append(f"{name}{(': ' + detail) if detail else ''}")
        if STOP_AT is not None and name.startswith(STOP_AT):
            raise Found(name)


class World:
    """1 つの試料の世界——写したプラグインの scripts・偽の TLC・キャッシュの置き場所・作業ディレクトリ。"""

    def __init__(self, base: Path, scripts: Path):
        self.base = base
        self.scripts = scripts
        base.mkdir(parents=True)
        self.fake = base / "fake-tlc"
        self.fake.write_text(FAKE_TLC, encoding="utf-8")
        self.fake.chmod(0o755)
        self.cache = base / "cache"
        self.log = base / "tlc.log"
        self.home = base / "home"
        self.home.mkdir()
        self.work = base / "work"
        self.work.mkdir()
        (self.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:PASS\n====\n", encoding="utf-8")
        (self.work / "Order.cfg").write_text(CFG, encoding="utf-8")

    def env(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if k not in ("SPEC_LOOP_TLC_CACHE", "XDG_CACHE_HOME")}
        env.update({"SPEC_LOOP_TLC_CACHE": str(self.cache), "HOME": str(self.home), "FAKE_TLC_LOG": str(self.log),
                    "PATH": f"/usr/bin{os.pathsep}/bin", "TMPDIR": str(self.base)})
        return env

    def calls(self) -> int:
        return len(self.log.read_text(encoding="utf-8").splitlines()) if self.log.exists() else 0

    def cli(self, call: str | None = None, name: str = "Order", timeout: str = "20", env: dict | None = None) -> tuple[int, str]:
        call = call if call is not None else f"{self.fake} -workers auto"
        proc = subprocess.run([sys.executable, "-I", str(self.scripts / TARGET), str(self.work), name, "--call", call, "--timeout", timeout],
                              capture_output=True, text=True, env=env or self.env(), timeout=120)
        return proc.returncode, proc.stdout + proc.stderr


def body(out: str) -> str:
    """キャッシュの注記の行を除いた出力。"""
    return "\n".join(line for line in out.splitlines() if not line.startswith(MARK))


def cli_problems(base: Path, scripts: Path) -> None:
    # 1. 2 回目は起こさず、同じ結果と状態グラフ
    w = World(base / "hit", scripts)
    call = f"{w.fake} -workers 1 -fp 0 -continue -dump dot,actionlabels Order.dump.dot"
    rc1, out1 = w.cli(call)
    dot1 = (w.work / "Order.dump.dot").read_text(encoding="utf-8") if (w.work / "Order.dump.dot").exists() else None
    check("1 回目は走らせて記録する", rc1 == 0 and w.calls() == 1 and STORED in out1, out1)
    rc3, out3 = w.cli(call)
    check("前の回の状態グラフが残っていても当たる（書く先を指紋に入れない）", w.calls() == 1 and HIT in out3, out3)
    (w.work / "Order.dump.dot").unlink(missing_ok=True)
    rc2, out2 = w.cli(call)
    check("2 回目は TLC を起こさない", w.calls() == 1, f"起動 {w.calls()} 回")
    check("2 回目はキャッシュから返したと言う", HIT in out2 and "記録 " in out2, out2)
    check("2 回目の終了コードと出力は同じ", rc2 == rc1 and body(out2) == body(out1), f"{rc1} {rc2}\n{out1}\n{out2}")
    check("2 回目は状態グラフを戻す", (w.work / "Order.dump.dot").exists()
          and (w.work / "Order.dump.dot").read_text(encoding="utf-8") == dot1)
    check("置き場所は環境変数のディレクトリ", any(w.cache.iterdir()) and not (w.home / ".cache").exists())
    check("作業ディレクトリに記録を書かない", sorted(p.name for p in w.work.iterdir()) == ["Order.cfg", "Order.dump.dot", "Order.dump_liveness.dot", "Order.tla"],
          str(sorted(p.name for p in w.work.iterdir())))

    # 違反の回も同じ（陽性対照の多くはこれ）
    w = World(base / "violate", scripts)
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:VIOLATE\n====\n", encoding="utf-8")
    rc1, out1 = w.cli()
    rc2, out2 = w.cli()
    check("反例の回の 2 回目も起こさず、終了コードと出力が同じ", w.calls() == 1 and rc1 == rc2 == 12 and body(out1) == body(out2) and HIT in out2,
          f"{w.calls()} {rc1} {rc2}")

    # v1.8.0 の時相の性質 1 つの違反（`was violated`。#1892）も判定を出した回として記録する
    w = World(base / "temporal1", scripts)
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:TEMPORAL1\n====\n", encoding="utf-8")
    rc1, out1 = w.cli()
    rc2, out2 = w.cli()
    check("時相の性質 1 つの違反（v1.8.0）の回も記録する", w.calls() == 1 and rc1 == rc2 == 13 and body(out1) == body(out2) and HIT in out2,
          f"{w.calls()} {rc1} {rc2}")

    # 2. 入力を 1 つずつ変えると当たらない（変えた後の 2 回目は当たる——陽性対照）
    changes = {
        ".tla（コメントだけ）": lambda w: (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:PASS\n\\* 注\n====\n", encoding="utf-8"),
        ".cfg": lambda w: (w.work / "Order.cfg").write_text(CFG + "CHECK_DEADLOCK FALSE\n", encoding="utf-8"),
        "ほかの .tla（同じディレクトリ）": lambda w: (w.work / "Other.tla").write_text("---- MODULE Other ----\n====\n", encoding="utf-8"),
        "TLC のファイル（版）": lambda w: w.fake.write_text(FAKE_TLC.replace("# 版の印（変異で書き換える）: v1", "# 版の印（変異で書き換える）: v2"), encoding="utf-8"),
    }
    for label, change in changes.items():
        w = World(base / f"change-{len(list(base.iterdir()))}", scripts)
        w.cli()
        w.cli()
        check(f"変える前の 2 回目は当たる（{label}）", w.calls() == 1, f"{w.calls()}")
        change(w)
        _, out = w.cli()
        check(f"{label}を変えると当たらない", w.calls() == 2 and STORED in out, f"{w.calls()} {out}")
        _, out = w.cli()
        check(f"{label}を変えた後の 2 回目は当たる", w.calls() == 2 and HIT in out, f"{w.calls()} {out}")
    w = World(base / "option", scripts)
    w.cli(f"{w.fake} -workers auto")
    w.cli(f"{w.fake} -workers auto")
    check("オプションを変える前の 2 回目は当たる", w.calls() == 1)
    _, out = w.cli(f"{w.fake} -workers 2")
    check("オプションを変えると当たらない", w.calls() == 2 and STORED in out, out)
    _, out = w.cli(f"{w.fake} -workers 2")
    check("オプションを変えた後の 2 回目は当たる", w.calls() == 2 and HIT in out, out)
    _, out = w.cli(f"{w.fake} -workers auto")
    check("オプションを戻すと前の記録に当たる（記録はコマンドごと）", w.calls() == 2 and HIT in out, out)

    # 3. 使わない・記録しない回
    w = World(base / "trace", scripts)
    trace = f"{w.fake} -workers 1 -fp 0 -dumpTrace json {base / 'trace.json'}"
    w.cli(trace)
    _, out = w.cli(trace)
    check("-dumpTrace の回は記録も読みもしない", w.calls() == 2 and "キャッシュを使わない" in out and HIT not in out, out)
    w = World(base / "dump-outside", scripts)
    outside = f"{w.fake} -continue -dump dot,actionlabels {base / 'g.dot'}"
    w.cli(outside)
    _, out = w.cli(outside)
    check("-dump の書く先が作業ディレクトリの外なら使わない", w.calls() == 2 and "キャッシュを使わない" in out, out)
    w = World(base / "slow", scripts)
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:SLOW\n====\n", encoding="utf-8")
    rc, out = w.cli(timeout="1")
    check("時間切れの回は 125 で、記録しない", rc == 125 and "記録しない" in out and not any(p for p in w.cache.glob("*") if not p.name.startswith(".")),
          f"{rc} {out}")
    w = World(base / "notool", scripts)
    rc, out = w.cli("no-such-tlc-command -workers auto")
    check("TLC のファイルを決められない呼び方では使わない", "キャッシュを使わない" in out and "決められない" in out and not w.cache.exists(), f"{rc} {out}")

    # 壊れた・食い違う記録は使わない
    for label, spoil in (("壊れた記録", lambda e: e.write_text("{", encoding="utf-8")),
                         ("コマンドの食い違う記録", lambda e: e.write_text(json.dumps({**json.loads(e.read_text(encoding="utf-8")), "command": "x"}), encoding="utf-8")),
                         ("書いたファイルの欠けた記録", lambda e: shutil.rmtree(e.parent / "files")),
                         ("状態グラフの無い記録", lambda e: e.write_text(json.dumps({**json.loads(e.read_text(encoding="utf-8")), "files": {}}), encoding="utf-8"))):
        w = World(base / f"spoil-{len(list(base.iterdir()))}", scripts)
        call = f"{w.fake} -continue -dump dot,actionlabels Order.dump.dot"
        w.cli(call)
        entries = [p for p in w.cache.iterdir() if not p.name.startswith(".")]
        spoil(entries[0] / "entry.json")
        _, out = w.cli(call)
        check(f"{label}は使わずに走らせる", w.calls() == 2 and STORED in out, out)
        _, out = w.cli(call)
        check(f"{label}を記録し直した後は当たる", w.calls() == 2 and HIT in out, out)

    # 1 パス目の指摘（R1・R2・R3・R4・R6・V1）
    w = World(base / "liveness", scripts)
    w.cli(f"{w.fake} -continue -dump dot,actionlabels Order.dump.dot")
    stored = sorted(q.name for e in w.cache.iterdir() if not e.name.startswith(".") for q in (e / "files").iterdir())
    check("記録するのは -dump の書く先だけ（dump_liveness を記録しない）", stored == ["Order.dump.dot"], str(stored))
    for label, mark, want, launcher in (("判定の印の無い回", "FAKE:NOVERDICT", 1, ""),
                                        # `exec` で sh が TLC になる——どの OS でも負の終了コード
                                        ("外から信号で殺された回", "FAKE:KILLED", 128 + 9, "exec "),
                                        ("sh が 128+信号を返した回", "FAKE:EXIT137", 128 + 9, "")):
        w = World(base / f"noverdict-{mark[5:].lower()}", scripts)
        (w.work / "Order.tla").write_text(f"---- MODULE Order ----\n\\* {mark}\n====\n", encoding="utf-8")
        rc, out = w.cli(f"{launcher}{w.fake} -workers auto")
        rc2, out2 = w.cli(f"{launcher}{w.fake} -workers auto")
        check(f"{label}は記録しない", w.calls() == 2 and "記録しない" in out and HIT not in out2, f"{w.calls()} {out}")
        check(f"{label}の終了コード", rc == want, f"{rc} {out}")
    w = World(base / "spoil-file", scripts)
    call = f"{w.fake} -continue -dump dot,actionlabels Order.dump.dot"
    w.cli(call)
    entry = [p for p in w.cache.iterdir() if not p.name.startswith(".")][0]
    (entry / "files" / "Order.dump.dot").write_text("dig", encoding="utf-8")
    (w.work / "Order.dump.dot").unlink()
    _, out = w.cli(call)
    check("中身の変わった記録のファイルは使わずに走らせる", w.calls() == 2 and STORED in out
          and (w.work / "Order.dump.dot").read_text(encoding="utf-8") != "dig", out)
    w = World(base / "cpdir", scripts)
    lib = w.base / "lib"
    lib.mkdir()
    for label, cp in (("ディレクトリ", str(lib)), ("ワイルドカード", f"{lib}/*"), ("展開できない変数", "$NO_SUCH_TLC_VAR/x.jar")):
        _, out = w.cli(f"{w.fake} -cp '{cp}' tlc2.TLC")
        check(f"-cp の値が{label}なら使わない", "キャッシュを使わない" in out and "-cp" in out, out)
    (lib / "tla2tools.jar").write_text("v1", encoding="utf-8")
    w.cli(f"{w.fake} -cp {lib / 'tla2tools.jar'} tlc2.TLC")
    _, out = w.cli(f"{w.fake} -cp {lib / 'tla2tools.jar'} tlc2.TLC")
    check("-cp の値が jar なら使う（陽性対照）", HIT in out, out)
    w = World(base / "relative", scripts)
    script = w.work / "tlc.sh"
    script.write_text(f'exec {w.fake} "$@"\n# v1\n', encoding="utf-8")
    w.cli("sh tlc.sh")
    _, out = w.cli("sh tlc.sh")
    check("2 語目の相対の名前のファイル: 変える前の 2 回目は当たる", w.calls() == 1 and HIT in out, out)
    script.write_text(f'exec {w.fake} "$@"\n# v2\n', encoding="utf-8")
    _, out = w.cli("sh tlc.sh")
    check("2 語目の相対の名前のファイルを変えると当たらない", w.calls() == 2 and STORED in out, out)

    # 2 パス目の指摘（Q1〜Q5）
    w = World(base / "predot", scripts)
    call = f"{w.fake} -continue -dump dot,actionlabels Order.dump.dot"
    subprocess.run(f"{call} Order.tla", shell=True, cwd=w.work, env=w.env(), capture_output=True)
    w.cli(call)
    (w.work / "Order.dump.dot").unlink()
    _, out = w.cli(call)
    check("走らせる前から同じ状態グラフがあっても、当たった回に状態グラフを戻す", HIT in out and (w.work / "Order.dump.dot").exists(), out)
    w = World(base / "noext", scripts)
    call = f"{w.fake} -continue -dump dot,actionlabels Graph"
    w.cli(call)
    (w.work / "Graph.dot").unlink(missing_ok=True)
    _, out = w.cli(call)
    check("拡張子の無い dot の書く先は .dot を足した名前で記録して戻す", HIT in out and (w.work / "Graph.dot").exists(), out)
    _, out = w.cli(f"{w.fake} -dump states.out")
    check("dot でない -dump は使わない", "キャッシュを使わない" in out and "dot でない" in out, out)
    w = World(base / "oom", scripts)
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:VIOLATE_OOM\n====\n", encoding="utf-8")
    w.cli()
    _, out = w.cli()
    check("違反を出した後に落ちた回は記録しない", w.calls() == 2 and HIT not in out and "記録しない" in out, out)
    w = World(base / "launcher", scripts)
    bin_dir = w.base / "bin"
    bin_dir.mkdir()
    (bin_dir / "tlc").symlink_to(w.fake)
    env = {**w.env(), "PATH": f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin"}
    w.cli("env tlc", env=env)
    _, out = w.cli("env tlc", env=env)
    check("起動の語の後ろのコマンド: 変える前の 2 回目は当たる", w.calls() == 1 and HIT in out, out)
    w.fake.write_text(FAKE_TLC.replace("# 版の印（変異で書き換える）: v1", "# 版の印（変異で書き換える）: v2"), encoding="utf-8")
    _, out = w.cli("env tlc", env=env)
    check("起動の語の後ろのコマンドを上げると当たらない", w.calls() == 2 and STORED in out, out)
    (bin_dir / "java").symlink_to(w.fake)
    _, out = w.cli("java tlc2.TLC", env=env)
    check("jar の無い java の呼び方では使わない", "キャッシュを使わない" in out and "jar" in out, out)
    w = World(base / "relcache", scripts)
    env = {**w.env(), "SPEC_LOOP_TLC_CACHE": "relcache", "XDG_CACHE_HOME": "relxdg"}
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(w.work), "Order", "--call", str(w.fake)],
                          capture_output=True, text=True, env=env, cwd=w.work, timeout=120)
    check("相対パスの置き場所は使わず、cwd に記録を作らない", not (w.work / "relcache").exists() and not (w.work / "relxdg").exists()
          and (w.home / ".cache" / "spec-loop" / "tlc").is_dir(), proc.stdout + proc.stderr)


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def finishing(base: Path, fake: Path) -> Path:
    """借りた偽の TLC を包み、本物の TLC 2.19 と同じく最後に走りきった印を出す（記録の条件——tlc-cache.py の FINISHED_MARK）。"""
    wrapper = base / f"{fake.name}-finishing"
    wrapper.write_text(f'#!/bin/sh\n"{fake}" "$@"\nrc=$?\necho "Finished in 01s at (2026-12-07 00:00:00)"\nexit $rc\n', encoding="utf-8")
    wrapper.chmod(0o755)
    return wrapper


def rerun_problems(base: Path, scripts: Path) -> None:
    fixture = load(REAL_REPO / "scripts" / "test-check-formal-rerun.py", "test_rerun")
    w = World(base / "rerun", scripts)
    fake = base / "rerun-tlc"
    fake.write_text(fixture.FAKE_TLC, encoding="utf-8")
    fake.chmod(0o755)
    repo = base / "rerun-repo"
    (repo / fixture.T1).mkdir(parents=True)
    (repo / "CLAUDE.md").write_text(f"TLC の呼び方: {finishing(base, fake)}\n", encoding="utf-8")
    for name, text in fixture.target(controls=("VIOLATE", "VIOLATE")).items():
        (repo / fixture.T1 / name).write_text(text, encoding="utf-8")
    env = {**w.env(), "FAKE_TLC_ARGS": str(w.log)}

    def run(*extra: str) -> tuple[int, str]:
        proc = subprocess.run([sys.executable, "-I", str(scripts / "check-formal-rerun.py"), str(repo), str(repo / fixture.T1), *extra],
                              capture_output=True, text=True, env=env, cwd=base, timeout=120)
        return proc.returncode, proc.stdout

    rc0, out0 = run()
    rc0b, _ = run()
    check("--cache なしは毎回起こし、置き場所に書かない", w.calls() == 6 and not w.cache.exists() and rc0 == rc0b == 0, f"{w.calls()} {rc0} {out0}")
    rc1, out1 = run("--cache")
    check("--cache の 1 回目は走らせて記録する", w.calls() == 9 and out1.count(STORED) == 3 and rc1 == 0, out1)
    rc2, out2 = run("--cache")
    check("--cache の 2 回目は TLC を起こさない", w.calls() == 9, f"{w.calls()}")
    check("--cache の 2 回目はどの行にもキャッシュから返したと言う", out2.count(HIT) == 3, out2)
    strip = lambda out: [line.split("（状態数")[0] for line in out.splitlines()]  # noqa: E731
    check("--cache の 2 回目の判定と行の並びはキャッシュなしと同じ", rc2 == rc0 and strip(out2) == strip(out0), f"{out0}\n{out2}")
    (repo / fixture.T1 / "Broken1.tla").write_text((repo / fixture.T1 / "Broken1.tla").read_text(encoding="utf-8") + "\\* 注\n", encoding="utf-8")
    rc3, out3 = run("--cache")
    check("一覧のファイルを 1 つ変えると全部の回が当たらない", w.calls() == 12 and out3.count(STORED) == 3 and rc3 == 0, out3)
    check("正本に記録を書かない", not any(p.name.startswith(".") or p.name in ("states", "files") for p in (repo / fixture.T1).iterdir()))


def statechart_problems(base: Path, scripts: Path) -> None:
    fixture = load(REAL_REPO / "scripts" / "test-formal-statechart.py", "test_statechart")
    w = World(base / "chart", scripts)
    fixtures = base / "fixtures.json"
    fixtures.write_text(json.dumps(fixture.FIXTURES, ensure_ascii=False), encoding="utf-8")
    fake = base / "chart-tlc"
    fake.write_text(fixture.FAKE_TLC.format(python=sys.executable, fixtures=str(fixtures)), encoding="utf-8")
    fake.chmod(0o755)
    repo = base / "chart-repo"
    (repo / fixture.T).mkdir(parents=True)
    (repo / "CLAUDE.md").write_text(f"TLC の呼び方: {finishing(base, fake)}\n", encoding="utf-8")
    for name, text in fixture.target().items():
        (repo / fixture.T / name).write_text(text, encoding="utf-8")
    env = {**w.env(), "FAKE_TLC_LOG": str(w.log)}

    def run(*extra: str) -> tuple[int, str, str]:
        proc = subprocess.run([sys.executable, "-I", str(scripts / "formal-statechart.py"), str(repo), str(repo / fixture.T), *extra],
                              capture_output=True, text=True, env=env, cwd=base, timeout=120)
        return proc.returncode, proc.stdout, proc.stderr

    rc0, chart0, _ = run()
    check("--cache なしは置き場所に書かない", rc0 == 0 and w.calls() == 1 and not w.cache.exists(), f"{rc0}")
    rc1, chart1, err1 = run("--cache")
    check("--cache の 1 回目は走らせて記録する", rc1 == 0 and w.calls() == 2 and STORED in err1, err1)
    rc2, chart2, err2 = run("--cache")
    check("--cache の 2 回目は TLC を起こさず、同じ図を描く", rc2 == 0 and w.calls() == 2 and chart2 == chart0 and chart1 == chart0, f"{w.calls()}\n{err2}")
    check("--cache の 2 回目はキャッシュから描いたと言う", HIT in err2, err2)
    env["SPEC_LOOP_TLC_CACHE_DEFAULT"] = "1"
    rc3, chart3, err3 = run()
    check("環境変数で formal-statechart の既定がキャッシュになる", rc3 == 0 and w.calls() == 2 and HIT in err3 and chart3 == chart0, err3)
    env.pop("CI", None)
    rc4, _, err4 = run("--no-cache")
    check("formal-statechart の理由の無い --no-cache を断る（#2177）", rc4 == 2 and w.calls() == 2 and "理由が要る" in err4, err4)
    rc4, _, err4 = run("--no-cache", "--no-cache-reason", "試し")
    check("formal-statechart の --no-cache は環境変数に勝つ", rc4 == 0 and w.calls() == 3 and HIT not in err4 and "理由: 試し" in err4, err4)
    rc5, _, err5 = run("--cache", "--no-cache")
    check("formal-statechart に --cache と --no-cache を一緒に付けると 2", rc5 == 2, err5)
    del env["SPEC_LOOP_TLC_CACHE_DEFAULT"]


REMEMBER_DRIVER = """
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("tlc_cache", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rc, out, note = m.run(sys.argv[2], sys.argv[3], "Order", int(sys.argv[4]), remember_timeout=sys.argv[5] == "1")
print(json.dumps({"rc": rc, "tail": out[-80:], "note": note}, ensure_ascii=False))
"""


def remember_problems(base: Path, scripts: Path) -> None:
    """#1980: 時間切れを覚える（`remember_timeout`）・CLI の `--no-cache` と `--report`・環境変数の既定。"""
    w = World(base / "remember", scripts)
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:SLOW\n====\n", encoding="utf-8")

    def remember(timeout: int, flag: str = "1", work: Path | None = None) -> dict:
        proc = subprocess.run([sys.executable, "-I", "-c", REMEMBER_DRIVER, str(scripts / TARGET), f"{w.fake} -workers 1", str(work or w.work), str(timeout), flag],
                              capture_output=True, text=True, env=w.env(), timeout=120)
        try:
            return json.loads(proc.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError):
            return {"rc": "?", "note": proc.stdout + proc.stderr, "tail": ""}

    r1 = remember(1)
    check("時間切れを覚え、同じ入力では試さない: 1 回目は走らせて覚える", r1["rc"] is None and w.calls() == 1 and "時間切れを覚えた" in r1["note"], str(r1))
    r2 = remember(1)
    check("時間切れを覚え、同じ入力では試さない", r2["rc"] is None and w.calls() == 1 and "前の回に時間切れ" in r2["note"] and "時間切れ）" in r2["tail"], str(r2))
    r3 = remember(2)
    check("秒を延ばせば試す", w.calls() == 2 and r3["rc"] is None, f"{w.calls()} {r3}")
    remember(1, flag="0")
    check("remember_timeout の無い回は覚えた時間切れでも試す", w.calls() == 3, f"{w.calls()}")
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:SLOW\n\\* 注\n====\n", encoding="utf-8")
    remember(1)
    check("入力を変えれば試す", w.calls() == 4, f"{w.calls()}")

    w = World(base / "nostart", scripts)
    w.fake.chmod(0o644)  # 指紋は取れるが起動できない
    r = remember(1)
    check("時間切れでない失敗の回は覚えない（起動できない）", r["rc"] not in (None, "?") and "覚えた" not in r["note"] and not list(w.cache.rglob("timeout.json")), str(r))
    w = World(base / "killed", scripts)
    (w.work / "Order.tla").write_text("---- MODULE Order ----\n\\* FAKE:KILLED\n====\n", encoding="utf-8")
    r = remember(5)
    check("時間切れでない失敗の回は覚えない（信号）", r["rc"] not in (None, "?") and "覚えた" not in r["note"] and not list(w.cache.rglob("timeout.json")), str(r))

    w = World(base / "nocache", scripts)
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(w.work), "Order", "--call", str(w.fake), "--no-cache"],
                          capture_output=True, text=True, env=w.env(), timeout=120)
    out = proc.stdout + proc.stderr
    check("--no-cache は記録も読みもしない", proc.returncode == 0 and w.calls() == 1 and "キャッシュを使わない（--no-cache）" in out and not w.cache.exists(), out)
    strict = {k: v for k, v in w.env().items() if k != "CI"} | {"SPEC_LOOP_TLC_CACHE_DEFAULT": "1"}

    def direct(env: dict, *extra: str) -> tuple[int, str]:
        p = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(w.work), "Order", "--call", str(w.fake), "--no-cache", *extra],
                           capture_output=True, text=True, env=env, timeout=120)
        return p.returncode, p.stdout + p.stderr

    refused = [direct(strict), direct(strict, "--no-cache-reason", " ")]
    check("理由の無い --no-cache を TLC を起こさずに断る（#2177）", all(rc == 2 and "理由が要る" in o for rc, o in refused) and w.calls() == 1, str(refused))
    rc, out = direct(strict, "--no-cache-reason", "反例を取り直す")
    check("理由を渡した --no-cache は走らせ、理由を残す", rc == 0 and w.calls() == 2 and "理由: 反例を取り直す" in out, out)
    rc, out = direct(strict | {"CI": "true"})
    check("CI では理由を求めない", rc == 0 and w.calls() == 3, out)

    w = World(base / "report", scripts)
    report = w.base / "r.txt"
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(w.work), "Order", "--call", str(w.fake), "--report", str(report)],
                          capture_output=True, text=True, env=w.env(), timeout=120)
    text = report.read_text(encoding="utf-8") if report.exists() else ""
    lines = text.splitlines()
    check("--report は印を書く", proc.returncode == 0 and lines[:1] and lines[0].startswith("__FORMAL_RERUN_PID__ ")
          and lines[-1] == "__FORMAL_RERUN_DONE__ exit=0" and STORED in text, repr(text[-300:]))
    waited = subprocess.run([sys.executable, "-I", str(scripts / "check-formal-rerun.py"), "--wait", str(report)],
                            capture_output=True, text=True, env=w.env(), timeout=200)
    check("--report のファイルを check-formal-rerun.py --wait が 0 で読む", waited.returncode == 0, waited.stdout + waited.stderr)
    before = report.read_bytes() if report.exists() else None  # 壊した本体（`--report` を見ない）は書かない——落とさずに NG にする
    again = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(w.work), "Order", "--call", str(w.fake), "--report", str(report)],
                           capture_output=True, text=True, env=w.env(), timeout=120)
    asides = list(report.parent.glob(report.name + ".stale-*"))
    check("--report は既にあるファイルに書かずに 2", before is not None and again.returncode == 2 and w.calls() == 1
          and len(asides) == 1 and asides[0].read_bytes() == before, again.stderr)
    stale = subprocess.run([sys.executable, "-I", str(scripts / "check-formal-rerun.py"), "--wait", str(report)],
                           capture_output=True, text=True, env=w.env(), timeout=200)
    check("前の回の報告を脇へ移し、同じ名前の --wait は前の印で 0 を返さない（6）", stale.returncode == 6, stale.stdout + stale.stderr)

    w = World(base / "envdefault", scripts)
    fixture = load(REAL_REPO / "scripts" / "test-check-formal-rerun.py", "test_rerun_env")
    fake = base / "envdefault-tlc"
    fake.write_text(fixture.FAKE_TLC, encoding="utf-8")
    fake.chmod(0o755)
    repo = base / "envdefault-repo"
    (repo / fixture.T1).mkdir(parents=True)
    (repo / "CLAUDE.md").write_text(f"TLC の呼び方: {finishing(base, fake)}\n", encoding="utf-8")
    for name, body_text in fixture.target().items():
        (repo / fixture.T1 / name).write_text(body_text, encoding="utf-8")

    def rerun(env_value: str | None, *extra: str) -> tuple[int, str]:
        env = {k: v for k, v in w.env().items() if k not in ("SPEC_LOOP_TLC_CACHE_DEFAULT", "CI")}
        env["FAKE_TLC_ARGS"] = str(w.log)
        if env_value is not None:
            env["SPEC_LOOP_TLC_CACHE_DEFAULT"] = env_value
        proc = subprocess.run([sys.executable, "-I", str(scripts / "check-formal-rerun.py"), *extra, str(repo), str(repo / fixture.T1)],
                              capture_output=True, text=True, env=env, cwd=base, timeout=120)
        return proc.returncode, proc.stdout + proc.stderr

    rc, out = rerun("1")
    check("環境変数で check-formal-rerun の既定がキャッシュになる", rc == 0 and STORED in out, out[-300:])
    rc, out = rerun("1", "--no-cache")
    check("check-formal-rerun の理由の無い --no-cache を断る（#2177）", rc == 2 and "理由が要る" in out, out[-300:])
    rc, out = rerun("1", "--no-cache", "--no-cache-reason", "試し")
    check("--no-cache は環境変数に勝つ", rc == 0 and "理由: 試し" in out and STORED not in out and HIT not in out, out[-300:])
    rc, out = rerun("1", "--no-cache-reason", "試し")
    check("理由だけでは 2", rc == 2, out[-300:])
    rc, out = rerun("0")
    check("環境変数が 1 でなければ既定は使わない", rc == 0 and STORED not in out and HIT not in out, out[-300:])
    rc, out = rerun(None, "--cache", "--no-cache")
    check("--cache と --no-cache を一緒に付けると 2", rc == 2, out[-300:])
    chart = (scripts / "formal-statechart.py").read_text(encoding="utf-8")
    rerun_src = (scripts / "check-formal-rerun.py").read_text(encoding="utf-8")
    check("時間切れを覚えるのは formal-statechart.py だけ", "remember_timeout=True" in chart and "remember_timeout" not in rerun_src)


MUTANTS = [
    ("コマンドを指紋に入れない", "    feed(FORMAT, command)\n", "    feed(FORMAT)\n", "オプションを戻すと前の記録に当たる"),
    ("TLC のファイルを指紋に入れない", '        feed("tool", str(path), digest(path))\n', '        feed("tool", str(path))\n', "TLC のファイル（版）を変えると当たらない"),
    ("モデルを指紋に入れない", '        feed("model", path.name, digest(path))\n', '        feed("model", path.name)\n', ".tla（コメントだけ）を変えると当たらない"),
    ("-dumpTrace を記録する", "    if TRACE_OPTION in words:\n", "    if False:\n", "-dumpTrace の回は記録も読みもしない"),
    ("時間切れを記録する", "    if rc is None:\n        if remember_timeout", "    if False:\n        if remember_timeout", "時間切れの回は 125 で、記録しない"),
    ("コマンドの食い違いを見ない", 'and entry.get("command") == command ', "", "コマンドの食い違う記録は使わずに走らせる"),
    ("書いたファイルを戻さない", "            shutil.copyfile(source, workdir / source.name)\n", "            pass\n", "2 回目は状態グラフを戻す"),
    ("外への -dump を使う", '    if target is not None and (not target or "/" in target):\n', "    if False:\n", "-dump の書く先が作業ディレクトリの外なら使わない"),
    ("TLC のファイルが無くても使う", "    if not tools:\n", "    if False:\n", "TLC のファイルを決められない呼び方では使わない"),
    ("判定の印の無い回を記録する", "    if not judged(out):\n", "    if False:\n", "判定の印の無い回は記録しない"),
    ("信号で止まった回を記録する", "    if rc < 0 or SHELL_SIGNAL_LOW < rc < SHELL_SIGNAL_HIGH:\n", "    if False:\n", "sh が 128+信号を返した回は記録しない"),
    ("負の終了コードをそのまま返す", "    return 128 - rc if rc < 0 else rc\n", "    return rc\n", "外から信号で殺された回の終了コード"),
    ("記録したファイルの中身を照らさない", " and digest(p) == entry[\"files\"][p.name]", "", "中身の変わった記録のファイルは使わずに走らせる"),
    ("-cp のディレクトリを使う", "            if classpath and (", "            if False and (", "-cp の値がディレクトリなら使わない"),
    ("2 語目の相対の名前を混ぜない", "            if path.is_file() and path.suffix not in MODEL_SUFFIXES and text != target:", "            if \"/\" in text and path.is_file() and path.suffix not in MODEL_SUFFIXES and text != target:", "2 語目の相対の名前のファイルを変えると当たらない"),
    ("-dump の書く先を指紋に入れる", " and text != target:", ":", "前の回の状態グラフが残っていても当たる"),
    ("状態グラフを記録しない", "        written = written_file(workdir, target)  #", "        written = {}  #", "2 回目は TLC を起こさない"),
    ("拡張子を足さない", 'return name if not name or name.endswith(".dot") else name + ".dot"', "return name", "拡張子の無い dot の書く先は"),
    ("dot でない -dump を使う", "    if target is NOT_DOT:\n", "    if False:\n", "dot でない -dump は使わない"),
    ("時相の性質の印を TLC 2.19 の形だけにする", "*tlc.TEMPORAL_MARKS", '"were violated"', "時相の性質 1 つの違反（v1.8.0）の回も記録する"),
    ("走りきった印を見ない", "    return FINISHED_MARK in out and any(", "    return any(", "違反を出した後に落ちた回は記録しない"),
    ("2 語目以降を PATH で引かない", '            if "/" not in text and not (workdir / text).is_file():', '            if i == 0 and "/" not in text and not (workdir / text).is_file():', "起動の語の後ろのコマンドを上げると当たらない"),
    ("jar の無い java を使う", '    if any(p.name == "java" for p in found)', "    if False and any(p.name == \"java\" for p in found)", "jar の無い java の呼び方では使わない"),
    ("相対パスの置き場所を使う", "    if os.path.isabs(os.environ.get(ENV, \"\")):", "    if os.environ.get(ENV):", "相対パスの置き場所は使わず"),
    ("書く先の無い -dump の記録を使う", "        if target and target not in entry[\"files\"]:\n            return None", "        if False:\n            return None", "状態グラフの無い記録は使わずに走らせる"),
    ("時間切れを覚えない", "            return rc, out, remember(fp, timeout)", '            return rc, out, "記録しない（走りきらなかった）"', "時間切れを覚え、同じ入力では試さない"),
    ("覚えた秒を見ない", " or timeout > seconds:", ":", "秒を延ばせば試す"),
    ("remember_timeout の無い回も覚えた時間切れを返す", "    if remember_timeout:\n        before = timed_out_before", "    if True:\n        before = timed_out_before", "remember_timeout の無い回は覚えた時間切れでも試す"),
    ("--no-cache を見ない", "            if args.no_cache:", "            if False:", "--no-cache は記録も読みもしない"),
    ("既にある報告を脇へ移さない", "        aside = rerun.set_aside(args.report)\n", "        aside = None\n", "前の回の報告を脇へ移し、同じ名前の --wait は前の印で 0 を返さない（6）"),
    ("--report を見ない", "    if args.report is None:\n        return checked(args)", "    if True:\n        return checked(args)", "--report は印を書く"),
    ("環境変数を見ない", '    return cache or os.environ.get(DEFAULT_ENV) == "1"', "    return cache", "環境変数で check-formal-rerun の既定がキャッシュになる"),
    ("理由の無い --no-cache を通す", "    if reason is None or not reason.strip():", "    if False:", "理由の無い --no-cache を TLC を起こさずに断る（#2177）"),
    ("CI でも理由を求める", ' or os.environ.get("CI"):', ":", "CI では理由を求めない"),
    ("理由だけを通す", "    if reason is not None and not no_cache:", "    if False:", "理由だけでは 2"),
    ("--no-cache が環境変数に勝たない", "    if no_cache:\n        return False\n", "    if False:\n        return False\n", "--no-cache は環境変数に勝つ"),
    ("環境変数の値を見ない", '    return cache or os.environ.get(DEFAULT_ENV) == "1"', "    return cache or DEFAULT_ENV in os.environ", "環境変数が 1 でなければ既定は使わない"),
    ("書く先のほかも記録する", "    path = workdir / target\n", "    return {p.name: digest(p) for p in workdir.iterdir() if p.is_file() and p.suffix not in MODEL_SUFFIXES}\n    path = workdir / target\n", "記録するのは -dump の書く先だけ"),
]


def run_all(scripts_src: Path, work: Path, stop_at: str | None = None) -> list[str]:
    global STOP_AT
    FAILS.clear()
    STOP_AT = stop_at
    scripts = work / "scripts"
    shutil.copytree(scripts_src, scripts, ignore=shutil.ignore_patterns("__pycache__"))
    (work / "cli").mkdir()
    try:
        cli_problems(work / "cli", scripts)
        rerun_problems(work, scripts)
        statechart_problems(work, scripts)
        remember_problems(work, scripts)
    except Found:
        pass
    finally:
        STOP_AT = None
    return list(FAILS)


def _observe(job: tuple[str, str, str]) -> list[str]:
    """作業者で変異を 1 つ当て、落ちた検査を返す。名指しした検査が落ちたところで止まる。"""
    base, mutated, expect = job
    src = Path(base) / "src"
    shutil.copytree(SCRIPTS, src, ignore=shutil.ignore_patterns("__pycache__"))
    (src / TARGET).write_text(mutated, encoding="utf-8")
    (Path(base) / "w").mkdir()
    return run_all(src, Path(base) / "w", expect)


def observe_mutants(jobs: list[tuple[str, str, str]]) -> list[list[str]]:
    with _MutantPool(max_workers=MUTANT_JOBS, mp_context=multiprocessing.get_context("spawn")) as pool:
        return list(pool.map(_observe, jobs))


def check_pool_size() -> None:
    """自分を `--jobs N --pool-size` で起こし、プールに渡した作業者の数が `min(N, 上限)` かを見る
    （受けた `--jobs` を使わなくても、遅く・速くなるだけで緑のままなので。`test-ledger.py` の #762 と同じ形）。"""
    for asked in (1, 99):
        want = min(asked, MUTANT_JOBS_MAX)
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", str(asked), "--pool-size"],
                              capture_output=True, text=True, timeout=120)
        got = proc.stdout.strip()
        check(f"--jobs {asked} で変異のプールに渡す作業者は {want}（出力: {got or '空'}・終了コード {proc.returncode}）",
              proc.returncode == 0 and got == str(want))


def main() -> int:
    global MUTANT_JOBS
    parser = argparse.ArgumentParser(description="tlc-cache.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=MUTANT_JOBS_MAX,
                        help=f"変異を同時に当てるプロセスの数（既定と上限: {MUTANT_JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true", help="変異のプールに渡す作業者の数を出して終わる（試料の中で使う）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    MUTANT_JOBS = min(opts.jobs, MUTANT_JOBS_MAX)
    if opts.pool_size:
        observe_mutants([])  # 変異を当てる経路そのものでプールを作る——変異が 0 件なので作業者は起きない
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        (base / "real").mkdir()
        problems = run_all(SCRIPTS, base / "real")
        for p in problems:
            print(f"NG: {p}")
        if problems:
            return 1
        print("本体: OK")
        text = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        FAILS.clear()
        check_pool_size()
        for p in FAILS:
            print(f"NG: {p}")
        bad = len(FAILS)
        # 等価な変異は素通りと判定される（陽性対照）。名指しする検査は、ほかの変異が実際に落とすものを借りる
        jobs, labels = [(str(base / "equivalent"), text + "\n# 等価な変異\n", MUTANTS[0][3])], []
        for i, (label, old, new, expect) in enumerate(MUTANTS):
            if text.count(old) != 1:
                print(f"NG: 壊す箇所がちょうど 1 回: {label}: {text.count(old)} 回")
                bad += 1
                continue
            labels.append((label, expect))
            jobs.append((str(base / f"m{i}"), text.replace(old, new), expect))
        equivalent, *results = observe_mutants(jobs)
        if equivalent:
            print(f"NG: 等価な変異（コメントだけ）で検査が落ちた: {equivalent[:3]}")
            bad += 1
        for (label, expect), got in zip(labels, results, strict=True):
            if not any(p.startswith(expect) for p in got):
                print(f"NG: 変異が落ちない: {label}（期待: {expect}。落ちたもの: {got[:3]}）")
                bad += 1
        if bad:
            return 1
        print(f"変異 {len(MUTANTS)} 件: どれも落ちた（等価な変異 1 件は素通り）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
