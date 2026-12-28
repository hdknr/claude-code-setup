#!/usr/bin/env python3
"""`cruise-start.py`（cruise を確かめた後に切り離した外側のループで回す起動口の本体。#2013）の回帰テスト。

    python3 scripts/test-cruise-start.py

**本体はプラグインの中にある**（`plugins/dev-loop/skills/cruise/scripts/cruise-start.py`）。

**このテストは本物の `claude`・キーチェーン・launchd・外側のループに届かない。** 一時ディレクトリにプラグインと同じ並び
（`skills/cruise/scripts`・`skills/dev-loop/scripts`）の木を作り、本物の `cruise-start.py` と `ledger.py` を写し、
`outer-loop.py` を**偽物**（本物の `build_parser` を読み込み、走らせると引数・セッション・環境を記録して、印のファイルが置かれるまで待つ）にする。
`--launcher`（本体 `launch-with-long-token.sh`）も偽物（引数を記録し、`--status` は決めた終了コードで、確かめの対話（`--launch` の印）は台帳を作る・作らない）。
`launchctl` は `PATH` の先頭に置いた偽物（読み込みの状態を一時ディレクトリのファイルで持つ）、`HOME` は一時ディレクトリ、台帳は一時の git リポジトリに本物の `ledger.py` で作る。
保険の OS は `DEV_LOOP_TIMER_PLATFORM=darwin` で macOS として当てる（CI は Linux）。

**切り離したことは、起動口が返った後に偽のループが記録を書くこと・そのセッションが起動口と違うこと・ロックを持っていること**で見る（時間ではなく印で待つ）。

**変異テストを含む。** 本体の docstring の「守る」の各行に変異を 1 つ以上当て、**壊したのに緑のままなら失格**とする。
**変異の前に、元の本体で全部緑であること（陽性対照）を見る。**
**変異は、検査が 1 つ落ちたところで止める**（#2179。1 つ落ちれば殺せている）。元の本体は止めずに全部を見る。
**等価な変異（コメントだけを足した本体）が素通りと判定されること**も毎回見る。同時に観測する数は `--jobs`（上限 4）。
"""
import argparse
import concurrent.futures
import json
import os
import plistlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "dev-loop"
START = PLUGIN / "skills" / "cruise" / "scripts" / "cruise-start.py"
OUTER = PLUGIN / "skills" / "cruise" / "scripts" / "outer-loop.py"
LEDGER = PLUGIN / "skills" / "dev-loop" / "scripts" / "ledger.py"
JOBS_MAX = max(1, min(4, os.cpu_count() or 1))
JOBS = JOBS_MAX
pool_sizes: list[int] = []

FAKE_LOOP = r'''import importlib.util, json, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("real_outer_loop", HERE / "outer-loop-real.py")
_m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_m)
build_parser = _m.build_parser
if __name__ == "__main__":
    d = Path(os.environ["FAKE_DIR"])
    held = False
    lock = Path(os.getcwd()) / ".claude" / "plans" / ("cruise-issue-%s-run.lock" % sys.argv[1])
    try:
        import fcntl
        fd = os.open(lock, os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            held = True
        os.close(fd)
    except OSError:
        pass
    with open(d / "loop.log", "a") as f:
        f.write(json.dumps({"argv": sys.argv[1:], "sid": os.getsid(0), "token": "CLAUDE_CODE_OAUTH_TOKEN" in os.environ,
                            "cwd": os.getcwd(), "held": held, "stdin_tty": os.isatty(0)}) + "\n")
    end = time.time() + 30
    while d.exists() and not (d / "release").exists() and time.time() < end:  # 途中で止めた変異は木ごと消える
        time.sleep(0.05)
    sys.exit(int(os.environ.get("FAKE_LOOP_RC", "0")))
'''

FAKE_LAUNCHER = r'''#!/bin/bash
printf '%s\n' "$*" >> "$FAKE_DIR/launcher.log"
for a in "$@"; do
    case "$a" in
    --status) exit "${FAKE_STATUS_RC:-0}" ;;
    "/dev-loop:cruise "*" --absent --launch")
        if [ "$FAKE_CONFIRM" = sigint ]; then kill -INT "$PPID"; sleep 1; exit 130; fi
        if [ "$FAKE_CONFIRM" = yes ] || [ "$FAKE_CONFIRM" = yes-stop ]; then
            python3 "$FAKE_LEDGER" init "issue-$FAKE_PARENT" >/dev/null && python3 "$FAKE_LEDGER" add "issue-$FAKE_PARENT" 101 >/dev/null
        fi
        if [ "$FAKE_CONFIRM" = yes-stop ]; then  # 確かめの最中に、ほかの端末から --stop を打つ
            python3 "$FAKE_START" --launcher "$0" "$FAKE_PARENT" --stop >> "$FAKE_DIR/stop.log" 2>&1
            echo "rc=$?" >> "$FAKE_DIR/stop.log"
        fi
        exit 0 ;;
    "/dev-loop:cruise "*)
        python3 -c 'import fcntl, os, sys
fd = os.open(sys.argv[1], os.O_RDWR)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); print("held=no")
except BlockingIOError:
    print("held=yes")' ".claude/plans/cruise-issue-$FAKE_PARENT-run.lock" >> "$FAKE_DIR/interactive.log" 2>&1
        # 対話の claude の子孫が残る（出力のパイプを継がない——継ぐと e.run が子孫の終わりを待ち、ロックの残りを判別しない）
        [ -n "$FAKE_INTERACTIVE_BG" ] && { sleep 8 </dev/null >/dev/null 2>&1 & }
        exit 5 ;;
    esac
done
exit 9
'''

FAKE_LAUNCHCTL = r'''#!/bin/sh
printf '%s\n' "$*" >> "$FAKE_DIR/launchctl.log"
case "$1" in
print) [ -f "$FAKE_DIR/loaded" ] && exit 0; exit 113 ;;
bootstrap) [ -n "$FAKE_BOOTSTRAP_RC" ] && exit "$FAKE_BOOTSTRAP_RC"; : > "$FAKE_DIR/loaded"
    [ -n "$FAKE_BOOTSTRAP_STOP" ] && date -u +%Y-%m-%dT%H:%M:%SZ > "$FAKE_BOOTSTRAP_STOP"  # 保険を張る間に --stop が打たれた
    exit 0 ;;
bootout) rm -f "$FAKE_DIR/loaded"; exit 0 ;;
esac
exit 1
'''

PLACED = """#!/bin/bash
# launch-with-long-token.sh --install-launcher が置いた起動口（書き直すなら --install-launcher を打ち直す）
# 起動口の形: 4（番号は --cruise に渡す・--check・--switch を渡す）
exit 0
"""

PARENT = "77"


class Env:
    def __init__(self, base: Path, script: Path):
        self.base = base
        self.fake = base / "fake"
        self.fake.mkdir()
        plug = base / "plug" / "skills"
        (plug / "cruise" / "scripts").mkdir(parents=True)
        (plug / "dev-loop" / "scripts").mkdir(parents=True)
        self.start = plug / "cruise" / "scripts" / "cruise-start.py"
        shutil.copy(script, self.start)
        shutil.copy(OUTER, plug / "cruise" / "scripts" / "outer-loop-real.py")
        shutil.copy(PLUGIN / "skills" / "cruise" / "scripts" / "child-cycle.py", plug / "cruise" / "scripts" / "child-cycle.py")
        (plug / "cruise" / "scripts" / "outer-loop.py").write_text(FAKE_LOOP, encoding="utf-8")
        shutil.copy(LEDGER, plug / "dev-loop" / "scripts" / "ledger.py")
        self.ledger = plug / "dev-loop" / "scripts" / "ledger.py"
        self.launcher = self.fake / "launch-with-long-token.sh"
        self.launcher.write_text(FAKE_LAUNCHER, encoding="utf-8")
        self.launcher.chmod(0o755)
        self.bin = base / "bin"
        self.bin.mkdir()
        (self.bin / "launchctl").write_text(FAKE_LAUNCHCTL, encoding="utf-8")
        (self.bin / "launchctl").chmod(0o755)
        self.home = base / "home"
        (self.home / ".local" / "bin").mkdir(parents=True)
        self.placed = self.home / ".local" / "bin" / "dev-loop-cruise"
        self.placed.write_text(PLACED, encoding="utf-8")
        self.placed.chmod(0o755)
        self.repo = base / "repo"
        self.repo.mkdir()
        self.env = {"PATH": f"{self.bin}:{os.path.dirname(sys.executable)}:/usr/bin:/bin", "HOME": str(self.home),
                    "FAKE_DIR": str(self.fake), "FAKE_LEDGER": str(self.ledger), "FAKE_PARENT": PARENT, "FAKE_START": str(self.start),
                    "DEV_LOOP_TIMER_PLATFORM": "darwin", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
                    "PYTHONDONTWRITEBYTECODE": "1"}
        for k in ("LANG", "LC_ALL", "TMPDIR"):
            if k in os.environ:
                self.env[k] = os.environ[k]
        self.git("init", "-q", "-b", "main")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "init")
        self.plans = self.repo / ".claude" / "plans"

    def git(self, *args, cwd=None):
        subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, check=True, capture_output=True)

    def ledger_cmd(self, *args):
        return subprocess.run([sys.executable, str(self.ledger), *args], cwd=self.repo, env=self.env,
                              capture_output=True, text=True)

    def make_ledger(self, state="todo"):
        self.ledger_cmd("init", f"issue-{PARENT}")
        self.ledger_cmd("add", f"issue-{PARENT}", "101")
        if state != "todo":
            self.ledger_cmd("set", f"issue-{PARENT}", "101", f"state={state}", "note=試料")

    def run(self, *args, cwd=None, **extra):
        env = {**self.env, **extra}
        # 走らせる側が SIGINT を無視していても（背景の sh -c … & から回す・#2001）、起動口には既定の SIGINT で起こす
        proc = subprocess.run([sys.executable, str(self.start), "--launcher", str(self.launcher), *args], cwd=cwd or self.repo,
                              env=env, capture_output=True, text=True, errors="replace", timeout=60, stdin=subprocess.DEVNULL,
                              preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
        return proc.returncode, proc.stdout + proc.stderr

    def log(self, name):
        p = self.fake / name
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def loops(self):
        return [json.loads(l) for l in self.log("loop.log").splitlines() if l.strip()]

    def wait_loops(self, n, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            if len(self.loops()) >= n:
                return True
            time.sleep(0.05)
        return False

    def record(self):
        p = self.plans / f"cruise-issue-{PARENT}-run.record"
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def release_and_wait(self, timeout=20):
        (self.fake / "release").write_text("", encoding="utf-8")
        end = time.time() + timeout
        while time.time() < end:
            rec = self.record()
            if rec and rec.get("exit") is not None:
                break
            time.sleep(0.05)
        (self.fake / "release").unlink(missing_ok=True)
        # 起動口のロックが放れるのを待つ
        end = time.time() + timeout
        while time.time() < end:
            code, out = self.run(PARENT, "--status")
            if "ループ: 動いていない" in out:
                return True
            time.sleep(0.05)
        return False

    def wait_unlocked(self, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            _code, out = self.run(PARENT, "--status")
            if "ループ: 動いていない" in out:
                return True
            time.sleep(0.05)
        return False

    def plist(self):
        found = list((self.home / "Library" / "LaunchAgents").glob("*.plist")) if (self.home / "Library" / "LaunchAgents").exists() else []
        return plistlib.loads(found[0].read_bytes()) if len(found) == 1 else None

    def cleanup(self):
        (self.fake / "release").write_text("", encoding="utf-8")


class Broken(Exception):
    """変異の本体で検査が 1 つ落ちた。"""


def suite(script: Path, stop: bool = False) -> list[str]:
    """落ちた検査の名前。`stop` なら、最初に落ちたところで `Broken` を投げる（変異の回だけ）。"""
    bad: list[str] = []

    def check(name, cond):
        if not cond:
            bad.append(name)
            if stop:
                raise Broken(name)

    def scenario():
        # 片付けの失敗を見逃すのは変異の回だけ——止めた変異の偽のループが、まだ書いていることがある。壊していない本体の回では赤にする
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=stop)
        return tmp, Env(Path(tmp.name), script)

    # 1: 台帳が無ければ確かめの対話を起こし、台帳ができたら保険を張って切り離して起こし、返る
    tmp, e = scenario()
    with tmp:
        try:
            code, out = e.run(PARENT, "--absent", "--max-launches", "30", "--", "--permission-mode", "auto", FAKE_CONFIRM="yes")
            lines = e.log("launcher.log").splitlines()
            check("既定: 台帳が無ければ確かめの対話を `/dev-loop:cruise <親> --absent --launch` で起こす",
                  lines[:1] == [f"/dev-loop:cruise {PARENT} --absent --launch"])
            check("既定: 確かめの後にトークンの --status を見る", "--status" in lines[1:2])
            check("既定: 起動口は 0 で返る", code == 0)
            check("既定: 切り離した偽のループが記録を書く（起動口が返った後）", e.wait_loops(1))
            loop = (e.loops() or [{}])[0]
            check("既定: ループは outer-loop.py <親> --absent --claude \"bash <本体>\" と、ループの引数・claude の引数",
                  loop.get("argv") == [PARENT, "--absent", "--claude", f"bash {e.launcher}", "--max-launches", "30", "--", "--permission-mode", "auto"])
            check("既定: ループのセッションは起動口と違う（setsid）", loop.get("sid") not in (None, os.getsid(0)))
            check("既定: ループの標準入力は端末でない", loop.get("stdin_tty") is False)
            check("既定: 切り離した子がロックを持っている", loop.get("held") is True)
            check("既定: ループの cwd はメインの作業ツリー", Path(loop.get("cwd", "/")).resolve() == e.repo.resolve())
            p = e.plist()
            check("既定: 保険（plist）を置き、置いた起動口の --tick を同じ引数で打つ",
                  p is not None and p["ProgramArguments"] == ["/bin/bash", str(e.placed.resolve()), PARENT, "--tick", "--max-launches", "30", "--", "--permission-mode", "auto"])
            check("既定: launchctl bootstrap で読み込む", "bootstrap" in e.log("launchctl.log"))
            check("既定: 終わりの記録は終わりの無い形（動いている）", (e.record() or {}).get("exit", 0) is None)
            names = [x.name for x in e.plans.iterdir()]
            check("既定: 台帳の隣に置くファイルは .json で終えない（merge-pr.py の台帳の列挙に入らない）",
                  [n for n in names if n.endswith(".json")] == [f"cruise-issue-{PARENT}.json"])
            ledger = json.loads((e.plans / f"cruise-issue-{PARENT}.json").read_text(encoding="utf-8"))
            check("既定: 台帳の timer に書かない", "timer" not in ledger)
            # 7: 動いている間は、既定・--interactive・--switch とも 7
            for args, name in (((PARENT,), "既定"), ((PARENT, "--interactive"), "--interactive"), (("--switch", PARENT), "--switch")):
                before = e.log("launcher.log")
                code, out = e.run(*args)
                check(f"ロック: ループが動いていれば {name} は 7 で名指す", code == 7 and "動いている" in out)
                check(f"ロック: {name} の 7 は確かめも claude も起こさない", e.log("launcher.log") == before)
            check("ロック: 2 本目のループを起こさない", len(e.loops()) == 1)
            code, out = e.run(PARENT, "--status")
            check("--status: 動いているループと台帳と保険を出す",
                  code == 0 and "ループ: 動いている" in out and "進められる" in out and "plist 在る" in out and "読み込み済み" in out and "アカウント 既定" in out)
            check("--status: キーチェーン（本体）を呼ばない", e.log("launcher.log").count("--status") == 1)
            # --tick: 動いていれば何もしない
            code, out = e.run(PARENT, "--tick")
            check("--tick: ループが動いていれば何もしない", code == 0 and len(e.loops()) == 1 and "動いている" in out)
            check("終わり: ループが終われば終わりの記録を書いてロックを放す", e.release_and_wait())
            check("終わり: 記録の exit はループの終了コード", (e.record() or {}).get("exit") == 0)
            code, out = e.run(PARENT, "--status")
            check("--status: 前のループの終わりを出す", '"exit": 0' in out)
            # worktree から見ても同じ台帳
            wt = e.base / "wt"
            e.git("worktree", "add", "-q", str(wt))
            code, out = e.run(PARENT, "--status", cwd=wt)
            check("--status: worktree の中からも同じ台帳を見る", str(e.plans / f"cruise-issue-{PARENT}.json") in out)
        finally:
            e.cleanup()

    # 1': 確かめの後も台帳が無ければ起こさない
    tmp, e = scenario()
    with tmp:
        code, out = e.run(PARENT, FAKE_CONFIRM="no")
        check("既定: 確かめの後も台帳が無ければ 3 でループも保険も起こさない",
              code == 3 and e.loops() == [] and e.plist() is None and "--status" not in e.log("launcher.log"))

    # 2: 台帳が在れば確かめを起こさない・トークン・済んだ・人待ち
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            code, out = e.run(PARENT, FAKE_STATUS_RC="2")
            check("トークン: --status が 0 でなければ 6 でループも保険も起こさない", code == 6 and e.loops() == [] and e.plist() is None)
            check("トークン: 入れ方を案内する", "--store-token" in out)
            check("既定: 台帳が在れば確かめの対話を起こさない", "--launch" not in e.log("launcher.log"))
            code, out = e.run(PARENT)
            check("既定: 台帳が在れば対話なしで切り離して起こす", code == 0 and e.wait_loops(1) and "--launch" not in e.log("launcher.log"))
            e.release_and_wait()
        finally:
            e.cleanup()
    for state, want, name in (("merged", 0, "済んだ（5）"), ("blocked", 3, "人待ち（3）")):
        tmp, e = scenario()
        with tmp:
            e.make_ledger(state)
            # 保険を外すのを見るため、台帳を進められる状態で起こして保険を張ってから戻す
            e.ledger_cmd("set", f"issue-{PARENT}", "101", "state=todo")
            code, _ = e.run(PARENT)
            e.wait_loops(1)
            e.release_and_wait()
            e.ledger_cmd("set", f"issue-{PARENT}", "101", f"state={state}", "note=試料")
            n = len(e.loops())
            code, out = e.run(PARENT)
            check(f"台帳が {name} なら起こさず {want}", code == want and len(e.loops()) == n)
            if want == 0:
                check("台帳が済んだ（5）なら保険を外す", e.plist() is None)
            e.cleanup()

    # 3: --no-timer・置いた起動口が無い・張れない
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            code, out = e.run(PARENT)
            e.wait_loops(1)
            e.release_and_wait()
            check("陽性対照: 保険が張ってある", e.plist() is not None)
            code, out = e.run(PARENT, "--no-timer")
            check("--no-timer: 張ってあった保険を外して、張らずに起こす", code == 0 and e.plist() is None and e.wait_loops(2))
            e.release_and_wait()
            e.placed.unlink()
            n = len(e.loops())
            code, out = e.run(PARENT)
            check("保険: 置いた起動口が無ければ 3 でループも起こさない", code == 3 and len(e.loops()) == n and e.plist() is None)
            e.placed.write_text(PLACED.replace("# 起動口の形: 4", "# 起動口の形: 3"), encoding="utf-8")
            code, out = e.run(PARENT)
            check("保険: 前の形（形 3）の起動口には張らない（--tick を cruise の引数にしてしまう）", code == 3 and len(e.loops()) == n)
            e.placed.write_text(PLACED, encoding="utf-8")
            code, out = e.run(PARENT, FAKE_BOOTSTRAP_RC="5")
            check("保険: bootstrap が失敗すれば 4 で plist を残さずループも起こさない", code == 4 and e.plist() is None and len(e.loops()) == n)
        finally:
            e.cleanup()

    # 4: --tick
    for exit_code, starts in ((None, True), (130, True), (-15, True), (10, True), (6, False), (8, False), (11, False), (0, False)):
        tmp, e = scenario()
        with tmp:
            try:
                e.make_ledger()
                e.plans.mkdir(parents=True, exist_ok=True)
                (e.plans / f"cruise-issue-{PARENT}-run.record").write_text(
                    json.dumps({"pid": 1, "started": "x", "exit": exit_code, "ended": "y"}), encoding="utf-8")
                code, out = e.run(PARENT, "--tick", "--max-launches", "5")
                if starts:
                    check(f"--tick: 前のループの終わりが {exit_code} なら起こし直す", code == 0 and e.wait_loops(1))
                    check(f"--tick: 起こし直すループに同じ引数を渡す（{exit_code}）",
                          (e.loops() or [{}])[0].get("argv", [])[-2:] == ["--max-launches", "5"])
                else:
                    check(f"--tick: 前のループが {exit_code} で自分で止まったなら起こさない", code == 0 and e.loops() == [] and "起こし直さない" in out)
            finally:
                e.cleanup()
    tmp, e = scenario()
    with tmp:
        e.make_ledger()
        code, out = e.run(PARENT, "--tick", FAKE_STATUS_RC="2")
        check("--tick: トークンが使えなければ 6 で起こさない", code == 6 and e.loops() == [])
    for state, name in (("merged", "済んだ"), ("blocked", "人待ち")):
        tmp, e = scenario()
        with tmp:
            e.make_ledger(state)
            # 張ってある形を作る（台帳を進められる状態で起こしてから戻す）
            e.ledger_cmd("set", f"issue-{PARENT}", "101", "state=todo")
            e.run(PARENT)
            e.wait_loops(1)
            e.release_and_wait()
            e.ledger_cmd("set", f"issue-{PARENT}", "101", f"state={state}", "note=試料")
            check(f"陽性対照（{name}）: 保険が張ってある", e.plist() is not None and (e.fake / "loaded").exists())
            code, out = e.run(PARENT, "--tick")
            check(f"--tick: 台帳が{name}なら保険を外して起こさない",
                  code == 0 and e.plist() is None and not (e.fake / "loaded").exists() and len(e.loops()) == 1)
            e.cleanup()

    # 6: --interactive
    tmp, e = scenario()
    with tmp:
        code, out = e.run(PARENT, "--interactive")
        check("--interactive: 本体に `/dev-loop:cruise <親>` を渡して exec する（終了コードは本体のもの）",
              code == 5 and e.log("launcher.log").splitlines() == [f"/dev-loop:cruise {PARENT}"] and e.loops() == [])
        code, out = e.run("--account", "w", PARENT, "--interactive")
        check("--interactive: --account を本体に渡す", e.log("launcher.log").splitlines()[-1] == f"--account w /dev-loop:cruise {PARENT}")
        for args in ((PARENT, "--interactive", "--absent"), (PARENT, "--interactive", "--max-launches", "3")):
            code, out = e.run(*args)
            check(f"--interactive: 後ろに置いたもの（{' '.join(args[2:])}）は 2", code == 2)

    # 7: --switch
    tmp, e = scenario()
    with tmp:
        try:
            code, out = e.run("--account", "work", "--switch", PARENT)
            check("--switch: 台帳が無ければ 3（確かめを起こさない）", code == 3 and e.log("launcher.log") == "" and e.loops() == [])
            e.make_ledger()
            e.run(PARENT)
            e.wait_loops(1)
            e.release_and_wait()
            check("陽性対照: 既定のアカウントの保険", "--account" not in (e.plist() or {}).get("ProgramArguments", ["--account"]))
            code, out = e.run("--account", "work", "--switch", PARENT, "--absent")
            check("--switch: 切り離したループを新しいアカウントで起こす",
                  code == 0 and e.wait_loops(2) and e.loops()[1]["argv"][:4] == [PARENT, "--absent", "--claude", f"bash {e.launcher} --account work"])
            check("--switch: 保険を新しいアカウントで張り直す",
                  (e.plist() or {}).get("ProgramArguments", [])[:5] == ["/bin/bash", str(e.placed.resolve()), "--account", "work", PARENT])
            check("--switch: 確かめの対話を起こさない", "--launch" not in e.log("launcher.log"))
            e.release_and_wait()
        finally:
            e.cleanup()

    # --stop: 保険を外し、印を書いてからループを止める。--tick は起こし直さない
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            code, out = e.run(PARENT, "--stop")
            check("--stop: ループが動いていなければそう言って 0", code == 0 and "動いていない" in out)
            e.run(PARENT)
            e.wait_loops(1)
            check("陽性対照（--stop）: 保険が張ってある", e.plist() is not None)
            code, out = e.run(PARENT, "--stop")
            check("--stop: 保険を外して 0", code == 0 and e.plist() is None and not (e.fake / "loaded").exists())
            end = time.time() + 20
            while time.time() < end and (e.record() or {}).get("exit") is None:
                time.sleep(0.05)
            rec = e.record() or {}
            check("--stop: ループに SIGTERM が渡って止まり、終わりの記録に印が残る", rec.get("exit") == -15 and bool(rec.get("stop")))
            e.wait_unlocked()
            code, out = e.run(PARENT, "--tick")
            check("--stop: 印があれば --tick は起こし直さない（印の無いシグナルなら起こす——下の --tick の試料）",
                  code == 0 and len(e.loops()) == 1 and "--stop" in out)
        finally:
            e.cleanup()

    # --interactive は張ってある保険を外す・--switch は前の保険の引数を引き継ぐ・--tick は読めない引数で保険を外す
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            e.run(PARENT, "--max-launches", "30", "--interval", "10", "--", "--permission-mode", "auto")
            e.wait_loops(1)
            e.release_and_wait()
            p = e.plist() or {}
            check("陽性対照（引き継ぎ）: 保険に引数と間隔がある", p.get("StartInterval") == 600 and "30" in p.get("ProgramArguments", []))
            code, out = e.run("--account", "work", "--switch", PARENT)
            check("--switch: 引数を置かなければ、張ってある保険のループの引数・claude の引数を引き継いで起こす",
                  code == 0 and e.wait_loops(2) and e.loops()[1]["argv"][4:] == ["--max-launches", "30", "--", "--permission-mode", "auto"])
            p = e.plist() or {}
            check("--switch: 引き継いだ引数と間隔で、新しいアカウントの保険を張る",
                  p.get("StartInterval") == 600 and p.get("ProgramArguments", [])[2:] == ["--account", "work", PARENT, "--tick", "--max-launches", "30", "--", "--permission-mode", "auto"])
            e.release_and_wait()
            code, out = e.run(PARENT, "--interactive", FAKE_INTERACTIVE_BG="1")
            _c, st = e.run(PARENT, "--status")
            check("--interactive: 張ってある保険を外してから今の形を起こし、対話の間ロックを持つ",
                  code == 5 and e.plist() is None and not (e.fake / "loaded").exists() and e.log("interactive.log").strip() == "held=yes")
            check("--interactive: 対話の claude の子孫が残っても、終われば ロックを放している（記述子を継がない）", "ループ: 動いていない" in st)
            e.run(PARENT)
            e.wait_loops(3)
            e.release_and_wait()
            check("陽性対照（読めない引数）: 保険が張ってある", e.plist() is not None)
            code, out = e.run(PARENT, "--tick", "--max-launches", "x")
            check("--tick: 張ってあるループの引数が読めなければ保険を外して 2", code == 2 and e.plist() is None and len(e.loops()) == 3)
        finally:
            e.cleanup()

    # --stop が確かめの最中の起動口と重なる: --stop は送らずに 4、起動口は印を見てループを起こさない。使い回された pid に送らない
    tmp, e = scenario()
    with tmp:
        sleeper = subprocess.Popen(["sleep", "30"])
        try:
            e.plans.mkdir(parents=True, exist_ok=True)
            (e.plans / f"cruise-issue-{PARENT}-run.record").write_text(
                json.dumps({"pid": sleeper.pid, "started": "x", "exit": None, "ended": ""}), encoding="utf-8")
            code, out = e.run(PARENT, FAKE_CONFIRM="yes-stop")
            stop_log = e.log("stop.log")
            rec = e.record() or {}
            check("--stop（確かめの最中）: 記録の pid が起動口でなければシグナルを送らずに 4", "rc=4" in stop_log and sleeper.poll() is None)
            check("--stop（確かめの最中）: 起動口は打ち直した後の印を外さず、保険を張らずにループを起こさない",
                  code == 0 and e.loops() == [] and e.plist() is None and "--stop が打たれた" in out
                  and (e.plans / f"cruise-issue-{PARENT}-run.stop").exists())
            e.wait_unlocked()
            code, out = e.run(PARENT, "--tick")
            check("--stop（確かめの最中）: 印が残り、--tick も起こさない", code == 0 and e.loops() == [])
            mark = e.plans / f"cruise-issue-{PARENT}-run.stop"
            # 起動口の確かめ（印を見る）の後、切り離す前に打たれた印: 切り離した子が記録を書いた後に印を見て起こさない
            mark.unlink()
            code, out = e.run(PARENT, FAKE_BOOTSTRAP_STOP=str(mark))
            end = time.time() + 20
            while time.time() < end and (e.record() or {}).get("exit") is None:
                time.sleep(0.05)
            rec = e.record() or {}
            check("--stop の印（切り離す直前）: 切り離した子は記録を書いた後に印を見て、ループを起こさない",
                  code == 0 and e.loops() == [] and rec.get("exit") == 130 and bool(rec.get("stop")) and bool(rec.get("args") is not None))
            e.wait_unlocked()
            e.run(PARENT, "--timer-remove")
            later = time.time() + 120
            os.utime(mark, (later, later))  # ロックを取った後に打たれた印の代わり（時刻が打ち直しより後）
            code, out = e.run(PARENT)
            check("--stop の印: 打ち直しより後の印は外さず、保険を張らずに起こさない",
                  code == 0 and e.loops() == [] and mark.exists() and e.plist() is None)
            os.utime(mark, (later - 600, later - 600))
            code, out = e.run(PARENT)
            check("--stop の印: 打ち直すと外れて起こす", code == 0 and e.wait_loops(1))
            e.release_and_wait()
            # 印の後に張られた保険（--stop と起動が重なった形）を --tick が外す
            (e.plans / f"cruise-issue-{PARENT}-run.stop").write_text("x\n", encoding="utf-8")
            pl = e.plist() is not None
            code, out = e.run(PARENT, "--tick")
            check("--stop の印: --tick は起こさず、自分の保険を外す", pl and code == 0 and len(e.loops()) == 1 and e.plist() is None)
        finally:
            sleeper.kill()
            sleeper.wait()
            e.cleanup()

    # --switch の引き継ぎ: 保険が無くても（--no-timer）、claude の引数だけでも
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            e.run(PARENT, "--no-timer", "--", "--model", "x")
            e.wait_loops(1)
            e.release_and_wait()
            code, out = e.run("--switch", PARENT, "--no-timer")
            check("--switch: 保険の無いループからも、claude の引数だけでも引き継ぐ",
                  code == 0 and e.wait_loops(2) and e.loops()[1]["argv"][4:] == ["--", "--model", "x"])
            e.release_and_wait()
            code, out = e.run(PARENT, "--cla", "claude")
            code2, _out = e.run(PARENT, "--clau=sh")
            check("ループの引数: --claude の省略形も（既定と同じ値でも）渡せない（2）", code == 2 and code2 == 2 and len(e.loops()) == 2)
        finally:
            e.cleanup()

    # --switch は --no-timer も引き継ぐ（#2049）——利用者が選んだ「保険を張らない」を切り替えで覆さない
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            e.run(PARENT, "--no-timer", "--max-launches", "30")
            e.wait_loops(1)
            check("--no-timer: 記録に no_timer を残す", (e.record() or {}).get("args", {}).get("no_timer") is True)
            e.release_and_wait()
            check("陽性対照（--no-timer の引き継ぎ）: 保険は張っていない", e.plist() is None)
            code, out = e.run("--account", "work", "--switch", PARENT)
            check("--switch: --no-timer で起こしたループからは、何も置かなければ保険を張らずに起こす（#2049）",
                  code == 0 and e.wait_loops(2) and e.plist() is None and e.loops()[1]["argv"][4:] == ["--max-launches", "30"])
            check("--switch: 引き継いだ --no-timer を記録に残す（次の --switch も張らない）",
                  (e.record() or {}).get("args", {}).get("no_timer") is True)
            check("--switch: 引き継いだら、保険を張らないと言う", "保険は張らない" in out)
            e.release_and_wait()
            code, out = e.run("--account", "work", "--switch", PARENT)
            check("--switch: 2 回続けても保険を張らない", code == 0 and e.wait_loops(3) and e.plist() is None)
            e.release_and_wait()
            code, out = e.run("--account", "work", "--switch", PARENT, "--max-launches", "5")
            check("--switch: 引数を置けば何も引き継がない——--no-timer を置かなければ保険を張る",
                  code == 0 and e.wait_loops(4) and e.plist() is not None and (e.record() or {}).get("args", {}).get("no_timer") is False)
            e.release_and_wait()
            rec = e.record() or {}
            rec["args"] = {"loop": ["--max-launches", "7"], "extra": [], "interval": None}  # #2049 より前の起動口が書いた記録
            e.plans.joinpath(f"cruise-issue-{PARENT}-run.record").write_text(json.dumps(rec), encoding="utf-8")
            code, out = e.run(PARENT, "--timer-remove")
            code, out = e.run("--account", "work", "--switch", PARENT)
            check("--switch: no_timer の無い古い記録は張る側に読む",
                  code == 0 and e.wait_loops(5) and e.plist() is not None and e.loops()[4]["argv"][4:] == ["--max-launches", "7"])
        finally:
            e.cleanup()

    # ロックを一瞬だけ持つほかの起動口と重なっても、取り直して起こす
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            e.plans.mkdir(parents=True, exist_ok=True)
            holder = subprocess.Popen([sys.executable, "-c", "import fcntl, os, sys, time\n"
                                       "fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT)\n"
                                       "fcntl.flock(fd, fcntl.LOCK_EX)\nprint('ok', flush=True)\ntime.sleep(0.3)",
                                       str(e.plans / f"cruise-issue-{PARENT}-run.lock")], stdout=subprocess.PIPE, text=True)
            holder.stdout.readline()
            code, out = e.run(PARENT)
            holder.wait()
            check("ロック: ほかが一瞬持っていても取り直して起こす（7 にしない）", code == 0 and e.wait_loops(1))
            e.release_and_wait()
        finally:
            e.cleanup()

    # 確かめの対話の途中の Ctrl-C は 130 でトレースバックを出さず、ロックを放す
    tmp, e = scenario()
    with tmp:
        code, out = e.run(PARENT, FAKE_CONFIRM="sigint")
        check("Ctrl-C: 確かめの途中で中断したら 130・トレースバックを出さない・ループを起こさない",
              code == 130 and "Traceback" not in out and e.loops() == [] and e.plist() is None)
        code, out = e.run(PARENT, "--status")
        check("Ctrl-C: ロックを放している", "ループ: 動いていない" in out)

    # 無人の既定の起こし直し（#2014）: 確かめで外した台帳は保険を張らず --max-limit-wait 0 を渡す。既定は今までどおり
    tmp, e = scenario()
    with tmp:
        try:
            e.make_ledger()
            choice = e.plans / f"cruise-issue-{PARENT}-launch.choice"
            choice.write_text("起こし直し=既定\n", encoding="utf-8")
            code, out = e.run(PARENT, "--max-launches", "3")
            check("起こし直し=既定: 保険を張り、ループに待ちの引数を足さない",
                  code == 0 and e.wait_loops(1) and e.plist() is not None and "--max-limit-wait" not in e.loops()[-1]["argv"])
            e.release_and_wait()
            code, out = e.run(PARENT, "--status")
            check("--status: 起こし直しの既定を出す", "上限の後の起こし直し: 既定" in out)
            choice.write_text("起こし直し=外す\n", encoding="utf-8")
            # 既定で張った保険が残ったまま外した（台帳の作り直し）: --tick は保険を外して起こさない
            e.plans.joinpath(f"cruise-issue-{PARENT}-run.record").write_text(
                json.dumps({"pid": 1, "started": "x", "exit": 130, "ended": "y"}), encoding="utf-8")
            n = len(e.loops())
            code, out = e.run(PARENT, "--tick", "--max-launches", "3")
            time.sleep(1)
            check("--tick: 起こし直しを外した台帳では、残った保険を外してループを起こさない",
                  code == 0 and e.plist() is None and len(e.loops()) == n and "起こし直しを外した" in out)
            code, out = e.run(PARENT, "--max-launches", "3")
            argv = e.loops()[-1]["argv"] if e.wait_loops(2) else []
            check("起こし直し=外す: 張ってあった保険を外して張らず、ループの引数の後ろに --max-limit-wait 0 を足して起こす",
                  code == 0 and e.plist() is None and argv[-4:] == ["--max-launches", "3", "--max-limit-wait", "0"] and "起こし直しを外した" in out)
            check("起こし直し=外す: 足した待ちを記録の引数に残さない（--switch はファイルで決め直す）",
                  (e.record() or {}).get("args", {}).get("loop") == ["--max-launches", "3"])
            e.release_and_wait()
            code, out = e.run(PARENT, "--status")
            check("--status: 起こし直しを外したことを出す", "上限の後の起こし直し: 外した" in out)
            code, out = e.run("--switch", PARENT)
            argv = e.loops()[-1]["argv"] if e.wait_loops(3) else []
            check("--switch: 引き継いだ引数に --max-limit-wait 0 を 2 度足さず、保険も張らない",
                  code == 0 and argv.count("--max-limit-wait") == 1 and argv[-4:-2] == ["--max-launches", "3"] and e.plist() is None)
            e.release_and_wait()
            choice.write_text("起こし直し=既定\n", encoding="utf-8")
            code, out = e.run("--switch", PARENT)
            argv = e.loops()[-1]["argv"] if e.wait_loops(4) else []
            check("--switch: 作り直して既定に戻った台帳では、前の外した待ちを引き継がず保険を張る",
                  code == 0 and "--max-limit-wait" not in argv and argv[-2:] == ["--max-launches", "3"] and e.plist() is not None)
            e.release_and_wait()
            e.run(PARENT, "--timer-remove")
            choice.write_text("起こし直し=たぶん\n", encoding="utf-8")
            n = len(e.loops())
            code, out = e.run(PARENT)
            check("選んだことの形が違えば 4 でループも保険も起こさない", code == 4 and len(e.loops()) == n and e.plist() is None)
        finally:
            e.cleanup()

    # 引数
    tmp, e = scenario()
    with tmp:
        e.make_ledger()
        for args in ((PARENT, "--max-launches", "x"), (PARENT, "--claude", "foo"), (PARENT, "--bogus"), (PARENT, "--interval", "2"),
                     ("abc",), ("0",), (PARENT, "--status", "--tick"), (PARENT, "--status", "--absent"), ("--account", "-x", PARENT)):
            code, out = e.run(*args)
            check(f"引数: {' '.join(args)} は 2 で何も起こさない", code == 2 and e.loops() == [] and e.plist() is None and e.log("launcher.log") == "")
        code, out = e.run(PARENT, "--timer-remove")
        check("--timer-remove: 張っていなければそう言って 0", code == 0 and "張っていない" in out)
        code, out = e.run(PARENT, "--status", DEV_LOOP_TIMER_PLATFORM="linux")
        check("--status: launchd の無い OS でも台帳とループを出す", code == 0 and "張れない OS" in out)
        code, out = e.run(PARENT, DEV_LOOP_TIMER_PLATFORM="linux")
        check("保険: macOS でなければ 4 でループも起こさない（--no-timer なら起こせる）", code == 4 and e.loops() == [])
    return bad


# 本体の「守る」の各行に 1 つ以上
MUTATIONS = {
    "ロックを見ない": ("    lock = take_lock(plans, parent)\n    if lock is None:\n        raise Stop(EXIT_RUNNING, running_message(plans, parent))\n    try:",
                     "    lock = take_lock(plans, parent)\n    if False:\n        raise Stop(EXIT_RUNNING, running_message(plans, parent))\n    try:"),
    "--interactive がロックを見ない": ("    lock = take_lock(plans, parent)\n    if lock is None:\n        raise Stop(EXIT_RUNNING, running_message(plans, parent))\n    if on_darwin():  # 対話",
                                  "    lock = take_lock(plans, parent)\n    if False:\n        raise Stop(EXIT_RUNNING, running_message(plans, parent))\n    if on_darwin():  # 対話"),
    "--interactive がロックを放してから起こす": ("    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)\n", "    os.close(lock)\n    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)\n"),
    "--interactive がロックを子に継ぐ": ("check=False, close_fds=True,", "check=False, pass_fds=(lock,),"),
    "打ち直した後の印も外す": ("        if stop_path(plans, parent).stat().st_mtime_ns < began:", "        if True:"),
    "起動が途中の印で止まらない": ("    stopped = stop_mark(plans, parent)\n    if stopped:  # 確かめ", "    stopped = \"\"\n    if stopped:  # 確かめ"),
    "--tick が印のとき保険を外さない": ("        if stopped:  # 印の後に", "        if False:  # 印の後に"),
    "--interactive が保険を外さない": ("    if on_darwin():  # 対話", "    if False:  # 対話"),
    "--stop が保険を外さない": ('        remove_timer(plans, parent, "利用者が --stop")', '        pass'),
    "--stop が印を書かない": ('        stop_path(plans, parent).write_text(now() + "\\n", encoding="utf-8")', '        pass'),
    "--stop が pid を確かめない": ("            or not is_launcher(pid, parent, project_of(plans)):", "            or False:"),
    "起こす途中の起動口が印を見ない": ("    stopped = stop_mark(plans, parent)\n    if stopped or state", "    stopped = \"\"\n    if stopped or state"),
    "打ち直しが印を外さない": ("            stop_path(plans, parent).unlink()\n", "            pass\n"),
    "--claude の省略形を通す": ('    if args.claude is not unset:', '    if False:'),
    "ロックを取り直さない": ("def take_lock(plans, parent, wait=LOCK_WAIT):", "def take_lock(plans, parent, wait=0):"),
    "--stop がシグナルを送らない": ("        os.kill(pid, signal.SIGTERM)", "        pass"),
    "終わりの記録が --stop の印を落とす": ('        final["stop"] = stopped', '        pass'),
    "--tick が --stop の印を見ない": ('    if stopped:\n        return (f"利用者が --stop', '    if False:\n        return (f"利用者が --stop'),
    "--switch が前のループの引数を引き継がない": ("        if prev:\n            loop_args, extra, interval, no_timer = prev", "        if False:\n            loop_args, extra, interval, no_timer = prev"),
    "--switch が claude の引数を引き継がない": ("        if prev:\n            loop_args, extra, interval, no_timer = prev", "        if prev:\n            loop_args, _x, interval, no_timer = prev"),
    "--switch が --no-timer を引き継がない": ('                flags = {*flags, "--no-timer"}', '                pass'),
    "記録に --no-timer を残さない": ('"interval": interval, "no_timer": "--no-timer" in flags}', '"interval": interval}'),
    "起こし直しを外した台帳の張らないを --no-timer として残す": ('"interval": interval, "no_timer": "--no-timer" in flags}', '"interval": interval, "no_timer": "--no-timer" in flags or bool(no_restart)}'),
    "古い記録を張らない側に読む": ('    return loop, extra, interval, args.get("no_timer") is True', '    return loop, extra, interval, args.get("no_timer") is not False'),
    "記録にループの引数を残さない": ('    base = {"pid": os.getpid(), "started": started, "args": args}', '    base = {"pid": os.getpid(), "started": started}'),
    "--tick が読めない引数で保険を外さない": ("        if exc.code == EXIT_USAGE:  # プラグイン", "        if False:  # プラグイン"),
    "Ctrl-C を 130 にしない": ("    except KeyboardInterrupt:\n        say(", "    except ZeroDivisionError:\n        say("),
    "確かめの後に台帳が無くても起こす": ("        if not ledger_path(plans, parent).exists():\n            raise Stop(EXIT_USER, \"確かめた後も",
                                   "        if False:\n            raise Stop(EXIT_USER, \"確かめた後も"),
    "台帳が在っても確かめを起こす": ("    if not ledger_path(plans, parent).exists():\n        if mode == \"--switch\":", "    if True:\n        if mode == \"--switch\":"),
    "確かめの印を落とす": ('prompt = f"/dev-loop:cruise {parent} --absent {LAUNCH_MARK}"', 'prompt = f"/dev-loop:cruise {parent} --absent"'),
    "人待ちでも起こす": ("    if code == 3:\n        raise Stop(EXIT_USER", "    if code == -3:\n        raise Stop(EXIT_USER"),
    "済んだら保険を外さない": ("        if on_darwin():\n            remove_timer(plans, parent, \"台帳が済んだ\")", "        if False:\n            remove_timer(plans, parent, \"台帳が済んだ\")"),
    "トークンを見ない": ("    say(f\"台帳: {line}\")\n    if not token_ok(launcher, account, project):", "    say(f\"台帳: {line}\")\n    if False:"),
    "ループの引数を当てない": ("        args = parser.parse_args([parent, \"--absent\", *loop_args])", "        args = type(\"A\", (), {\"claude\": unset})()"),
    "setsid しない": ("        os.setsid()\n", ""),
    "切り離さずに待つ": ("        pid = os.fork()\n    except OSError", "        pid = 0\n    except OSError"),
    "終わりを記録しない": ('    write_record(plans, parent, final)\n    say(f"外側のループが終わった', '    say(f"外側のループが終わった'),
    "形 4 を見ない": ("        if LAUNCHER_MARK in body and LAUNCHER_FORM in body:", "        if LAUNCHER_MARK in body:"),
    "置いた起動口が無くても張る": ("    if launcher is None:\n        raise Stop(EXIT_USER", "    if launcher is None:\n        launcher = Path('/x')\n    if False:\n        raise Stop(EXIT_USER"),
    "--no-timer で外さない": ("        if on_darwin():\n            remove_timer(plans, parent, \"--no-timer で起動した\")", "        if False:\n            remove_timer(plans, parent, \"--no-timer で起動した\")"),
    "bootstrap の失敗を見ない": ("    if code != 0:\n        plist.unlink(missing_ok=True)\n        raise Stop(EXIT_UNKNOWN, f\"launchctl bootstrap",
                             "    if False:\n        plist.unlink(missing_ok=True)\n        raise Stop(EXIT_UNKNOWN, f\"launchctl bootstrap"),
    "--tick が済んだ・人待ちで外さない": ("    if code in (3, 5) or code is None:", "    if code is None:"),
    "--tick が動いているループを見ない": ("    lock = take_lock(plans, parent)\n    if lock is None:\n        say(\"ループが動いている",
                                     "    lock = take_lock(plans, parent)\n    if False:\n        say(\"ループが動いている"),
    "--tick が自分で止まったループも起こす": ("    refusal = tick_refusal(record, stopped)\n    if refusal:", "    refusal = ''\n    if refusal:"),
    "--tick が 10 で起こさない": ("RESTART_CODES = (130, 10)", "RESTART_CODES = (130,)"),
    "--tick がシグナルで起こさない": ("    if code < 0 or code in RESTART_CODES:", "    if code in RESTART_CODES:"),
    "--tick がトークンを見ない": ("        return EXIT_OK\n    if not token_ok(launcher, account, project):\n        os.close(lock)\n        return EXIT_TOKEN\n    prev",
                            "        return EXIT_OK\n    if False:\n        os.close(lock)\n        return EXIT_TOKEN\n    prev"),
    "--switch が台帳の無いとき確かめを起こす": ("        if mode == \"--switch\":\n            raise Stop(EXIT_USER", "        if False:\n            raise Stop(EXIT_USER"),
    "--switch が新しいアカウントで張らない": ('    command = ["/bin/bash", str(launcher), *(["--account", account] if account else []), parent, "--tick",',
                                       '    command = ["/bin/bash", str(launcher), parent, "--tick",'),
    "ループにアカウントを渡さない": ('    claude = shlex.join(["bash", str(launcher), *(["--account", account] if account else [])])',
                                 '    claude = shlex.join(["bash", str(launcher)])'),
    "--status がキーチェーンに触れる": ("    code, line = ledger_status(plans, parent)\n    say(f\"台帳: {ledger_path(plans, parent)}",
                                    "    token_ok(Path(os.environ['FAKE_DIR']) / 'launch-with-long-token.sh', None, cwd)\n    code, line = ledger_status(plans, parent)\n    say(f\"台帳: {ledger_path(plans, parent)}"),
    "記録を .json で書く": ('    return plans / f"cruise-issue-{parent}-run.record"', '    return plans / f"cruise-issue-{parent}-run.json"'),
    "起こし直しを外しても保険を張る": ("    if no_restart:\n        if on_darwin():", "    if False:\n        if on_darwin():"),
    "起こし直しを外しても上限で待つ": ("            run_args = [*loop_args, *NO_WAIT]", "            pass"),
    "記録に足した待ちを残す": ("            run_args = [*loop_args, *NO_WAIT]", "            run_args = loop_args = [*loop_args, *NO_WAIT]"),
    "--tick が起こし直しの答えを見ない": ("    if restart_off(plans, parent):  # 張った後に", "    if False:  # 張った後に"),
    "読めない選んだことでも起こす": ('        raise Stop(EXIT_UNKNOWN, f"確かめで選んだことの形が違う', '        return False\n        raise Stop(EXIT_UNKNOWN, f"確かめで選んだことの形が違う'),
    "--status が保険のアカウントを出さない": ('            + (f"・アカウント {account}" if account else ""))', '            )'),
}


def mutate(src: str, old: str, new: str) -> str:
    assert src.count(old) == 1, f"変異の当てる先が 1 か所でない（{src.count(old)}）: {old[:60]!r}"
    return src.replace(old, new)


SURVIVED = "素通り（壊したのに緑）"
EQUIVALENT = "等価な変異"


class _ObservePool(concurrent.futures.ThreadPoolExecutor):
    """変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（`--pool-size` が出す）。"""

    def __init__(self, max_workers):
        pool_sizes.append(max_workers)
        super().__init__(max_workers)


def observe_all(mutations: dict) -> list:
    with _ObservePool(JOBS) as pool:
        return list(pool.map(lambda kv: observe(kv[0], *kv[1]), mutations.items()))


def pool_size_problems() -> list[str]:
    """自分を `--jobs N --pool-size` で起こし、プールに渡した作業者の数が `min(N, 上限)` かを見る。"""
    bad = []
    for asked in (1, 99):
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", str(asked), "--pool-size"],
                              capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or proc.stdout.strip() != str(min(asked, JOBS_MAX)):
            bad.append(f"--jobs {asked}（出力: {proc.stdout.strip() or '空'}・終了コード {proc.returncode}）")
    return bad


def observe(name, old, new):
    src = START.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "cruise-start.py"
        try:
            p.write_text(mutate(src, old, new), encoding="utf-8")
        except AssertionError as exc:
            return name, f"当てられない: {exc}"
        try:
            return name, None if suite(p, stop=True) else SURVIVED
        except Exception:  # 検査が落ちた（Broken）か、変異が試料の前提を壊してシナリオが倒れた——緑ではない（陽性対照では例外を許さない）
            return name, None


def main() -> int:
    global JOBS
    parser = argparse.ArgumentParser(description="cruise-start.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=JOBS_MAX, help=f"変異を同時に観測する数（既定と上限: {JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true", help="変異のプールに渡す作業者の数を出して終わる（試料の中で使う）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    JOBS = min(opts.jobs, JOBS_MAX)
    if opts.pool_size:
        observe_all({})
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    bad, pool_bad = suite(START), pool_size_problems()
    for title, problems in (("元の本体で赤（陽性対照）", bad), ("`--jobs` がプールに届かない", pool_bad)):
        if problems:
            print(f"NG: {title}:")
            for b in problems:
                print(f"  - {b}")
    if bad or pool_bad:
        return 1
    print("OK: 元の本体で全部緑")
    failed = []
    last = START.read_text(encoding="utf-8").splitlines()[-1]
    results = dict(observe_all({**MUTATIONS, EQUIVALENT: (last, last + "  # 等価な変異")}))
    control = results.pop(EQUIVALENT)
    if control != SURVIVED:
        failed.append(f"陽性対照: 等価な変異（コメントだけ）が素通りと判定されない: {control}")
    for name, problem in results.items():
        if problem:
            failed.append(f"{name}: {problem}")
        else:
            print(f"  変異「{name}」を殺した")
    if failed:
        print("NG: 変異:")
        for f in failed:
            print(f"  - {f}")
        return 1
    print(f"OK: 変異 {len(MUTATIONS)} 本を全部殺した")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
