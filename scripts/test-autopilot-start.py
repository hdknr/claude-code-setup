#!/usr/bin/env python3
"""`autopilot-start.py`（spec-loop の autopilot の外側のループを長期トークンと作り直した settings で起こす起動口。#1944）の回帰テスト。

    python3 scripts/test-autopilot-start.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。毎回テンポラリに spec-loop の `scripts/` を丸ごと写し、
**写しの `autopilot-loop.py` を、受けた引数と cwd を記録して終わる偽物に差し替える**——本物の外側のループと `claude` を起こさない。
長期トークンの起動口（dev-loop の `launch-with-long-token.sh`）も偽物で、一時の `CLAUDE_CONFIG_DIR` のプラグインのキャッシュの形に
2 つの版（`2.9.0` と `2.10.0`。数の並びで後ろは 2.10.0）を置き、受けた引数を記録して、印のファイルで決めた終了コードで終わる。
本物のキーチェーンには届かない。正本は一時の git リポジトリで、台帳と線は本物の `autopilot-ledger.py` で書き、点検は本物の `autopilot-check.py`
（managed の層は `--managed-settings` で一時のパスを渡す）。`HOME`・`CLAUDE_CONFIG_DIR`・git の設定を一時のものに差し替える。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、観測がそろったままなら失格。本体の docstring の「守る」の行の数と変異の数が等しいことをテスト自身が数える。
**陽性対照**: 壊さない本体で全試料が期待どおりであること。
**変異は 4 つまで並列に当て（`--jobs`）、正しい本体と違う観測が 1 つ出たところで止める**（#2179。`Observed`）——1 つ違えば殺せている。
正しい本体は止めずに全部を観測する。**等価な変異（コメントだけを足した本体）が素通りと判定されること**も毎回見る——打ち切りやプールが、違わないものを「殺した」と数えていないか。

**置いた起動口（`--install-launcher`）は bash で走らせる**——キャッシュの形に `spec-loop/0.9.0` と `0.10.0` の偽の `autopilot-start.py`
（受けた引数と自分の版を記録する）を置き、10 が選ばれること・引数をそのまま渡すことを見る。

**再開の保険とロック（#1948）**: 偽のループは、ロックのファイルが取られているか・自分が起きた時点の終わりの記録・テストと同じセッションか（切り離されたか）を記録し、
印のファイル（`loop-hold`）が在るあいだ待って（上限 20 秒）、決めた終了コードで終わる。OS のジョブは偽の `launchctl`（読み込んだ名前を状態のファイルに持つ）と偽の `crontab`（一時のファイル）を
`PATH` の先頭に置いて当て、`HOME` は一時のもの——本物の launchd・cron には届かない。OS は `SPEC_LOOP_TIMER_PLATFORM` で `darwin`・`linux` を選ぶ。
"""
import argparse
import concurrent.futures
import copy
import fcntl
import json
import multiprocessing
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
SCRIPT = SCRIPTS / "autopilot-start.py"
LEDGER = SCRIPTS / "autopilot-ledger.py"

failures: list[str] = []

MUTANT_JOBS_MAX = max(1, min(4, os.cpu_count() or 1))  # 変異を同時に観測するプロセスの数の上限（test-ledger.py と同じ）
MUTANT_JOBS = MUTANT_JOBS_MAX
pool_sizes: list[int] = []


class _MutantPool(concurrent.futures.ProcessPoolExecutor):
    """変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（`--pool-size` が出す）。
    スレッドにしない——試料がロックを持つ間に別のスレッドが子を起こすと、子に写った fd がロックを持ち続ける一瞬がある。"""

    def __init__(self, max_workers, **kwargs):
        pool_sizes.append(max_workers)
        super().__init__(max_workers, **kwargs)

FAKE_LOOP = """import fcntl, json, os, signal, sys, time
plans = os.path.join(os.getcwd(), ".claude", "plans")
if os.path.exists(os.environ["FAKE_LOOP_KILL_PARENT"]):
    parent = os.getppid()
    os.kill(parent, signal.SIGKILL)
    end = time.time() + 10
    while os.getppid() == parent and time.time() < end:
        time.sleep(0.05)
fd = os.open(os.path.join(plans, "spec-autopilot-v" + sys.argv[1] + "-run.lock"), os.O_RDWR | os.O_CREAT)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    locked = False
    fcntl.flock(fd, fcntl.LOCK_UN)
except BlockingIOError:
    locked = True
os.close(fd)
try:
    with open(os.path.join(plans, "spec-autopilot-v" + sys.argv[1] + "-run.json"), encoding="utf-8") as f:
        record = json.load(f)
except (OSError, ValueError):
    record = {}
same = os.getsid(0) == int(os.environ.get("FAKE_TEST_SID", "-1"))
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps({"who": "loop", "argv": sys.argv[1:], "cwd": os.getcwd(), "locked": locked,
                        "record_exit": record.get("exit", "no-record"), "same_session": same}) + "\\n")
end = time.time() + 20
while os.path.exists(os.environ["FAKE_LOOP_HOLD"]) and time.time() < end:
    time.sleep(0.05)
try:
    code = int(open(os.environ["FAKE_LOOP_CODE"]).read())
except OSError:
    code = 0
sys.exit(code)
"""
FAKE_LAUNCHCTL = """#!/bin/bash
exec python3 - "$@" <<'PY'
import json, os, sys
a = sys.argv[1:]
state = os.environ["FAKE_LAUNCHD"]
loaded = set(open(state).read().split()) if os.path.exists(state) else set()
open(os.environ["FAKE_LOG"], "a").write(json.dumps({"who": "launchctl", "argv": a}) + "\\n")
code = 0
if a[0] == "bootstrap":
    loaded.add(os.path.basename(a[2])[:-len(".plist")])
elif a[0] == "bootout" and os.path.exists(os.environ["FAKE_LAUNCHD"] + "-fail"):
    code = 5
elif a[0] == "bootout":
    label = a[1].split("/", 2)[2]
    code = 0 if label in loaded else 3
    loaded.discard(label)
elif a[0] == "print":
    code = 0 if a[1].split("/", 2)[2] in loaded else 113
open(state, "w").write("\\n".join(sorted(loaded)))
sys.exit(code)
PY
"""
FAKE_CRONTAB = """#!/bin/bash
f="$FAKE_CRONTAB"
if [ -f "$f-deny" ]; then echo "You (t) are not allowed to use this program (crontab)" >&2; exit 1; fi
if [ "$1" = "-l" ]; then
    if [ -f "$f" ]; then cat "$f"; exit 0; fi
    echo "no crontab for t" >&2
    exit 1
fi
if [ "$1" = "-" ]; then cat > "$f"; exit 0; fi
exit 2
"""
FAKE_TOKEN = """#!/bin/bash
python3 -c 'import json,os,sys; open(os.environ["FAKE_LOG"],"a").write(json.dumps({"who":"token","ver":sys.argv[1],"argv":sys.argv[2:]})+"\\n")' "{ver}" "$@"
code=$(cat "$FAKE_TOKEN_CODE" 2>/dev/null || echo 0)
exit "$code"
"""
FAKE_START = """import json, os, sys
open(os.environ["FAKE_LOG"], "a").write(json.dumps({"who": "start", "ver": "{ver}", "argv": sys.argv[1:]}) + "\\n")
"""
GOOD_LINES = ("上限=周 5 まで続ける", "判断が要る=推奨を暫定で採る", "commit=マージまで", "止まる地点=spec-review を抜けたら")

# 本体の docstring の「守る」の各行に 1 つずつ。(探す文字列, 置き換え) の組
MUTATIONS = {
    "要対処でも起こす": [('    if code == 1:\n        say("点検に要対処がある', '    if code == 99:\n        say("点検に要対処がある')],
    "settings を作り直さない": [('        settings.write_text(out, encoding="utf-8")\n', '        settings.exists() or settings.write_text(out, encoding="utf-8")\n')],
    "起動口が無ければ素の claude に落ちる": [('    if "--no-long-token" in flags:\n', '    if "--no-long-token" in flags or find_long_token() is None:\n')],
    "--check を当てない": [('        code, out, err = run(claude + ["--check"], project)\n', '        code, out, err = 0, "", ""\n')],
    "stopped を --resume なしで戻す": [('        if "--resume" not in flags and "--switch" not in flags:\n            say(f"台帳は stopped', '        if False:\n            say(f"台帳は stopped')],
    "点検の前に running に戻す": [('    if code == 5:\n        if tick:\n', '    if code == 3 and "--resume" in flags:\n'
                                 '        run([sys.executable, str(LEDGER), "set", version, "status=running", "reason=", "next="], project)\n'
                                 '    if code == 5:\n        if tick:\n')],
    "線がそろわなくても起こす": [("    if code == 3:\n        say(err.strip(), err=True)\n", "    if code == 99:\n        say(err.strip(), err=True)\n")],
    "done でも settings を書く": [('        say(f"台帳は done——何もしない（{out.strip()}）")\n        return EXIT_OK\n',
                               '        say(f"台帳は done——何もしない（{out.strip()}）")\n')],
    "--claude を渡させる（略した書き方）": [('        return len(name) >= 3 and "--claude".startswith(name)\n', '        return len(name) >= 4 and "--claude".startswith(name)\n')],
    "読み込まれる spec-loop の外の起動口で起こす": [("    check_installed()\n    project = main_worktree(cwd)", "    project = main_worktree(cwd)")],
    "--dry-run で起こす": [('    if "--dry-run" in flags:\n', '    if "--dry-run" in flags and False:\n')],
    "置いていないファイルを上書きする": [("    if target.is_symlink() or (target.exists() and (not target.is_file() or not placed_by_us(target))):\n",
                                  "    if False:\n")],
    "読めないファイルを置いた起動口と見なす": [(
        "        return LAUNCHER_MARK in target.read_text(encoding=\"utf-8\", errors=\"replace\")\n    except OSError:\n        return False\n",
        "        return LAUNCHER_MARK in target.read_text(encoding=\"utf-8\", errors=\"replace\")\n    except OSError:\n        return True\n")],
    "置いた起動口が記録の installPath を使わない": [('[ -n "$script" ] || script=$(ls -d', 'script=$(ls -d')],
    # #1948
    "ロックが取れなくても起こす": [("    except BlockingIOError:\n        os.close(fd)\n        return None\n", "    except BlockingIOError:\n        return fd\n")],
    "子にロックを持たせない": [("pass_fds=(lock,), ", "")],
    "終わりを記録しない": [('    write_record(project, version, {"pid": os.getpid(), "started": started, "exit": code, "ended": now(), "no_timer": no_timer})\n', "")],
    "--tick が stopped で外さない": [('        if tick:\n            dry_or_remove(project, version, "台帳が stopped", dry)\n', "        if tick:\n")],
    "--tick が自分で止まったループを起こす": [("    if code == INTERRUPTED or code < 0:\n", "    if True:\n")],
    "--tick が --restart-on-cost なしで 11 を起こす": [("    if code == COST_LIMIT and restart_on_cost:\n", "    if code == COST_LIMIT:\n")],
    "--tick が切り離さない": [("    if tick:\n        return detach(command, project, version, lock)\n", "")],
    "置いた起動口が無くても張る": [("    if launcher is None:\n        say(f\"置いた起動口", "    if False:\n        say(f\"置いた起動口")],
    "張り直しで前を外さない": [('    remove_timer(project, version, "張り直す")\n', "")],
    "台帳の timer に書かない": [('    code, out, err = run([sys.executable, str(LEDGER), "set", version, f"timer={text}"], project)\n',
                           '    code, out, err = 0, "", ""\n')],
    "ほかの版の crontab の行も外す": [('    return line.rstrip().endswith(f"# {label}")\n', '    return f"# {TIMER_LABEL}." in line\n')],
    "bootout の失敗を見ずに外したと書く": [("            if code != 0:\n                raise Stop(EXIT_UNKNOWN, f\"launchctl bootout が", "            if False:\n                raise Stop(EXIT_UNKNOWN, f\"launchctl bootout が")],
    "--timer-status がロックのファイルを作る": [("    if not lock_path(project, version).exists():\n        return False\n", "")],
    "置いた起動口が版を含む": [('        target.write_text(LAUNCHER_BODY.format(mark=LAUNCHER_MARK, name=LAUNCHER_NAME, key=INSTALLED_KEY), encoding="utf-8")\n',
                          '        target.write_text(LAUNCHER_BODY.format(mark=LAUNCHER_MARK, name=LAUNCHER_NAME, key=INSTALLED_KEY)'
                          ' + "# " + str(Path(__file__).resolve().parent) + "\\n", encoding="utf-8")\n')],
    # #1982
    "動いているループの pid を名指さない": [("{holder if holder else '不明'}", "不明")],
    "--switch が stopped を戻さない": [('if "--resume" not in flags and "--switch" not in flags:', 'if "--resume" not in flags:')],
    "--switch が前のアカウントで張り直す": [("code = timer_install(version, account, flags", "code = timer_install(version, _old_account, flags")],
    "--switch が --no-timer の記録を引き継がない": [('and (read_record(project, version) or {}).get("no_timer") is True', "and False")],
    "--switch が --check の前に保険を外す": [("    if tick:\n        refusal = tick_refusal(",
                                      '    if "--switch" in flags and timer_command(project, version):\n        remove_timer(project, version, "x")\n'
                                      "    if tick:\n        refusal = tick_refusal(")],
    "--switch --dry-run が張り直す": [("        return EXIT_OK\n    if old is not None:\n        remove_timer",
                                "        if old is None:\n            return EXIT_OK\n    if old is not None:\n        remove_timer")],
    "--switch が前の保険の --no-long-token を残す": [('    flags = set(flags) - {"--no-long-token"}\n', '')],
    # #2050
    "起動が既定で張らない": [("    arm = not tick and not no_timer and old is None", "    arm = False")],
    "既定で張る保険が起動の引数を引き継がない": [("code = timer_install(version, account, keep, loop_args, extra, cwd, minutes, managed=managed)",
                                     "code = timer_install(version, account, keep, [], [], cwd, INTERVAL_DEFAULT, managed=managed)")],
    "張れなくても台帳を戻して起こしに行く": [("        if refusal:\n            say(refusal, err=True)", "        if False:\n            say(refusal, err=True)")],
    "--no-timer で外さない": [('            remove_timer(project, version, "--no-timer で起動した")\n', "            pass\n")],
    "--resume --timer-install を保険だけにする": [('if "--timer-install" in flags and "--resume" not in flags:', 'if "--timer-install" in flags:')],
    "--tick が張り直す": [("    arm = not tick and not no_timer and old is None", "    arm = not no_timer and old is None")],
    "--switch が張り直せなくても起こす": [('    if code != EXIT_OK:\n        raise Stop(code, "保険を新しいアカウントで', '    if False:\n        raise Stop(code, "保険を新しいアカウントで')],
}


EQUIVALENT = "等価な変異"


def check(name: str, cond: bool) -> None:
    print(f"  {'ok  ' if cond else 'FAIL'} {name}")
    if not cond:
        failures.append(name)


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)


def env_for(base: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLAUDE", "SPEC_LOOP_"))}
    home = base / "home"
    env.update(HOME=str(home), CLAUDE_CONFIG_DIR=str(base / "config"), GIT_CONFIG_GLOBAL=str(home / "gitconfig"),
               GIT_CONFIG_NOSYSTEM="1", FAKE_LOG=str(base / "log.jsonl"), FAKE_TOKEN_CODE=str(base / "token-code"),
               FAKE_LOOP_CODE=str(base / "loop-code"), FAKE_LOOP_HOLD=str(base / "loop-hold"), FAKE_LOOP_KILL_PARENT=str(base / "loop-kill-parent"), FAKE_TEST_SID=str(os.getsid(0)),
               FAKE_LAUNCHD=str(base / "launchd"), FAKE_CRONTAB=str(base / "crontab"),
               # 利用者が置いた本物の起動口（~/.local/bin など）を shutil.which で拾わない（#1948 の /code-review 1-3）
               PATH=os.pathsep.join(d for d in os.environ.get("PATH", "/usr/bin:/bin").split(os.pathsep)
                                    if d and not os.path.exists(os.path.join(d, "spec-loop-autopilot"))))
    return env


def build(base: Path, body: str) -> dict:
    """一時の世界を作る。(scripts の写し・正本・環境)。"""
    assert base.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    plugin = base / "plugin" / "scripts"
    shutil.copytree(SCRIPTS, plugin, ignore=shutil.ignore_patterns("__pycache__"))
    (plugin / "autopilot-start.py").write_text(body, encoding="utf-8")
    (plugin / "autopilot-loop.py").write_text(FAKE_LOOP, encoding="utf-8")
    home = base / "home"
    home.mkdir()
    (home / "gitconfig").write_text("[user]\n\temail = t@example.invalid\n\tname = t\n", encoding="utf-8")
    cache = base / "config" / "plugins" / "cache" / "claude-code-setup" / "dev-loop"
    for ver in ("2.9.0", "2.10.0"):
        path = cache / ver / "skills" / "dev-loop" / "scripts" / "launch-with-long-token.sh"
        path.parent.mkdir(parents=True)
        path.write_text(FAKE_TOKEN.replace("{ver}", ver), encoding="utf-8")
    repo = base / "repo"
    repo.mkdir()
    env = env_for(base)
    # 偽の launchctl・crontab を最初から PATH の先頭に置き、OS は darwin にする——保険を既定で張る起動（#2050）・--no-timer の外しが
    # どの試料でも本物の launchd・cron に届かない（変異を当てた本体でも）
    fakebin = base / "fakebin"
    fakebin.mkdir()
    for name, text in (("launchctl", FAKE_LAUNCHCTL), ("crontab", FAKE_CRONTAB)):
        (fakebin / name).write_text(text, encoding="utf-8")
        (fakebin / name).chmod(0o755)
    env.update(PATH=f"{fakebin}:{env['PATH']}", SPEC_LOOP_TIMER_PLATFORM="darwin")
    subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
    (repo / "CLAUDE.md").write_text("業務フローの形式検査: しない\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, env=env, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, env=env, check=True)
    return {"plugin": plugin, "repo": repo, "env": env, "base": base, "cache": cache}


NO_TIMER_CLASH = ("--tick", "--switch", "--interval", "--restart-on-cost", "--no-timer", "--timer-install", "--timer-remove", "--timer-status")


def start(w, *args, cwd=None):
    if args and args[0].isdigit():  # managed の層は一時のパス（`--` の前に置く）
        # 保険の試料より前（w["no_timer"]）は --no-timer を足して、#1944 の観測を保険の有無から切り離す
        mine = args[1:args.index("--")] if "--" in args else args[1:]
        no_timer = ("--no-timer",) if w.get("no_timer") and not any(a in NO_TIMER_CLASH for a in mine) else ()
        args = (args[0], "--managed-settings", str(w["base"] / "no-managed.json"), *no_timer, *args[1:])
    proc = subprocess.run([sys.executable, "-I", str(w["plugin"] / "autopilot-start.py"), *args],
                          cwd=cwd or w["repo"], env=w["env"], capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def start_raw(w, *args):
    """managed の層を足さずに打つ（--timer-remove・--timer-status は後ろに引数を置けない）。"""
    proc = subprocess.run([sys.executable, "-I", str(w["plugin"] / "autopilot-start.py"), *args],
                          cwd=w["repo"], env=w["env"], capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def ledger(w, *args):
    return subprocess.run([sys.executable, "-I", str(w["plugin"] / "autopilot-ledger.py"), *args], cwd=w["repo"], env=w["env"],
                          capture_output=True, text=True).returncode


def log(w) -> list:
    path = w["base"] / "log.jsonl"
    if not path.exists():
        return []
    entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    path.unlink()
    if w.get("hide_launchctl"):  # --no-timer の外し（張っていなければ print だけ）を保険の試料より前の観測に混ぜない
        entries = [e for e in entries if e["who"] != "launchctl"]
    return entries


def settings_file(w):
    return w["repo"] / ".claude" / "plans" / "spec-autopilot-v2-settings.json"


def norm(w, value):
    """観測からテンポラリのパスを外す（正しい本体と変異で場所が違う）。"""
    text = json.dumps(value, ensure_ascii=False)
    for key in ("plugin", "repo", "base"):
        text = text.replace(str(w[key].resolve()), f"<{key}>").replace(str(w[key]), f"<{key}>")
    return json.loads(text)


class Diverged(Exception):
    """変異の観測が、正しい本体の観測と違った。"""


class Observed(dict):
    """観測の入れ物。書いた順に `seen` に残す。`expected`（正しい本体の `seen`）を渡すと、違うものを書いた時点で `Diverged` を投げる。"""

    def __init__(self, expected: list | None = None):
        super().__init__()
        self.expected = expected
        self.seen: list = []

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self.seen.append((key, copy.deepcopy(value)))
        if self.expected is not None and self.expected[len(self.seen) - 1:len(self.seen)] != self.seen[-1:]:
            raise Diverged(key)


def _kill_one(job: tuple[str, str, list]) -> bool:
    """作業者で変異を 1 つ観測し、正しい本体と違えば True。**最初に違ったところで止める。**"""
    base, mutated, expected = job
    try:
        return scenario(Path(base), mutated, expected).seen != expected
    except Exception:  # 違う観測（Diverged）か、変異が試料の前提を壊して倒れた
        return True


def kill_mutations(source: str, tmp: Path, expected: list, mutations: dict) -> dict[str, bool]:
    """当てる先のある変異を並列に観測する。{変異の名前: 殺せたか}（宣言の順）。"""
    jobs = {}
    for i, (name, pairs) in enumerate(mutations.items()):
        mutated = source
        missing = [n for n, _ in pairs if n not in mutated]
        if missing:
            check(f"変異を当てる先がある: {name}: {missing}", False)
            continue
        for needle, replacement in pairs:
            mutated = mutated.replace(needle, replacement)
        jobs[name] = (str(tmp / f"mut-{i}"), mutated, expected)
    with _MutantPool(max_workers=MUTANT_JOBS, mp_context=multiprocessing.get_context("spawn")) as pool:
        return dict(zip(jobs, pool.map(_kill_one, jobs.values())))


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


def scenario(base: Path, body: str, expected: list | None = None) -> Observed:
    w = build(base, body)
    w["no_timer"] = w["hide_launchctl"] = True
    o = Observed(expected)
    o["台帳が無い"] = start(w, "2")[0], log(w)
    ledger(w, "init", "2")
    o["線が無い"] = start(w, "2")[0], log(w), settings_file(w).exists()
    ledger(w, "lines", "2", *GOOD_LINES, "--source", "テスト")
    # 要対処: 正本の層で gh pr merge を deny する
    (w["repo"] / ".claude").mkdir(exist_ok=True)
    (w["repo"] / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"deny": ["Bash(gh pr merge:*)"]}}), encoding="utf-8")
    rc, out, err = start(w, "2")
    o["要対処"] = rc, log(w), settings_file(w).exists()
    (w["repo"] / ".claude" / "settings.local.json").unlink()
    # 前の版のパスの settings が残っていても作り直す
    settings_file(w).write_text('{"permissions": {"allow": ["Bash(python3 /old/0.1.0/x.py:*)"]}}', encoding="utf-8")
    rc, out, err = start(w, "2", "--account", "alt", "--max-total-usd", "5", "--", "--verbose")
    made = json.loads(settings_file(w).read_text(encoding="utf-8"))
    o["起こす"] = rc, norm(w, log(w)), "/old/0.1.0/" in json.dumps(made), \
        any(r.endswith("autopilot-ledger.py:*)") and str(w["plugin"]) in r for r in made["permissions"]["allow"])
    canon = re.compile(r"(?<![\w.-])(spec-review|scaffold|hooks|reviews|mock-review|design-review)/")
    found = canon.search(settings_file(w).read_text(encoding="utf-8") + json.dumps(o["起こす"][1], ensure_ascii=False))
    o["正本のフォルダ"] = found.group(0) if found else None
    rc, out, err = start(w, "2", "--dry-run")
    o["dry-run"] = rc, log(w), "autopilot-loop.py" in out
    (w["base"] / "token-code").write_text("44", encoding="utf-8")
    o["--check が 0 でない"] = start(w, "2")[0], [e["argv"] for e in log(w)]
    (w["base"] / "token-code").unlink()
    o["--claude を渡す"] = start(w, "2", "--claude", "x")[0], log(w)
    o["--clau を渡す（略記）"] = start(w, "2", "--clau", "claude")[0], log(w)
    o["--c を渡す（略記の境）"] = start(w, "2", "--c", "claude")[0], log(w)
    o["--max-total-usd は渡せる（--c で始まらない陰性対照）"] = start(w, "2", "--max-total-usd", "1", "--dry-run")[0]
    # 受入基準 #10: 起動口は環境のトークンを読まず、出力・settings・ループの引数に出さない
    marker = "sk-ant-oat01-MARKER1944"
    w["env"].update(CLAUDE_CODE_OAUTH_TOKEN=marker, ANTHROPIC_API_KEY=marker)
    rc, out, err = start(w, "2")
    seen = out + err + settings_file(w).read_text(encoding="utf-8") + json.dumps(log(w))
    o["トークンを出さない"] = rc, marker in seen
    token_sh = w["cache"] / "2.10.0" / "skills" / "dev-loop" / "scripts" / "launch-with-long-token.sh"
    original = token_sh.read_text(encoding="utf-8")
    token_sh.write_text(original.replace("code=$(", 'echo "$CLAUDE_CODE_OAUTH_TOKEN"\ncode=$('), encoding="utf-8")
    rc, out, err = start(w, "2", "--dry-run")
    log(w)
    o["トークンを出さない（陽性対照: 起動口が出せば見える）"] = marker in out + err
    token_sh.write_text(original, encoding="utf-8")
    del w["env"]["CLAUDE_CODE_OAUTH_TOKEN"], w["env"]["ANTHROPIC_API_KEY"]
    # 読み込まれる版の記録（installed_plugins.json）
    installed = w["base"] / "config" / "plugins" / "installed_plugins.json"
    installed.write_text(json.dumps({"version": 2, "plugins": {"spec-loop@claude-code-setup": [{"installPath": str(w["base"] / "elsewhere" / "0.1.0")}]}}), encoding="utf-8")
    o["読み込まれる版の外"] = start(w, "2")[0], log(w)
    installed.write_text(json.dumps({"version": 2, "plugins": {"spec-loop@claude-code-setup": [{"installPath": str(w["plugin"].parent)}]}}), encoding="utf-8")
    o["読み込まれる版の中"] = start(w, "2", "--dry-run")[0], [e["who"] for e in log(w)]
    installed.write_text("{壊れた", encoding="utf-8")
    o["読み込まれる版の記録が読めない"] = start(w, "2")[0], log(w)
    installed.unlink()
    o["-- の後ろで --settings を渡す"] = start(w, "2", "--", "--settings", "x")[0], log(w)
    o["--account の形"] = start(w, "2", "--account", "-x")[0], start(w, "2", "--account=alt")[0]
    o["版の形"] = start(w, "02")[0]
    # 起動口が無い
    hidden = w["cache"].with_name("dev-loop-hidden")
    w["cache"].rename(hidden)
    o["起動口が無い"] = start(w, "2")[0], log(w)
    o["起動口が無い・--no-long-token"] = start(w, "2", "--no-long-token")[0], norm(w, log(w))
    o["起動口が無い・--status"] = start(w, "--status")[0], log(w)
    hidden.rename(w["cache"])
    w["env"]["SPEC_LOOP_LONG_TOKEN_LAUNCHER"] = str(w["cache"] / "2.9.0" / "skills" / "dev-loop" / "scripts" / "launch-with-long-token.sh")
    o["環境変数で名指す"] = start(w, "2", "--dry-run")[0], [e.get("ver") for e in log(w)]
    del w["env"]["SPEC_LOOP_LONG_TOKEN_LAUNCHER"]
    o["--store-token"] = start(w, "--account", "alt", "--store-token")[0], log(w)
    # stopped
    ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=Q-001 に答える")
    o["stopped"] = start(w, "2")[0], log(w), ledger(w, "status", "2")
    (w["repo"] / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"deny": ["Bash(gh pr merge:*)"]}}), encoding="utf-8")
    o["stopped・--resume・要対処"] = start(w, "2", "--resume")[0], log(w), ledger(w, "status", "2")
    (w["repo"] / ".claude" / "settings.local.json").unlink()
    o["stopped・--resume・--dry-run"] = start(w, "2", "--resume", "--dry-run")[0], log(w) != [], ledger(w, "status", "2")
    o["stopped・--resume"] = start(w, "2", "--resume")[0], [e["who"] for e in log(w)], ledger(w, "status", "2")
    # done
    ledger(w, "set", "2", "phase=done", "status=done", "reason=", "next=")
    settings_file(w).unlink()
    o["done"] = start(w, "2")[0], log(w), settings_file(w).exists()
    # worktree の中から
    ledger(w, "set", "2", "phase=spec-review", "status=running", "reason=", "next=")
    subprocess.run(["git", "worktree", "add", "-q", str(w["base"] / "wt"), "-b", "x"], cwd=w["repo"], env=w["env"], check=True)
    rc = start(w, "2", cwd=w["base"] / "wt")[0]
    o["worktree の中から"] = rc, [e["cwd"] for e in norm(w, log(w)) if e["who"] == "loop"]
    timer_scenario(w, o)
    switch_scenario(w, o)
    default_scenario(w, o)
    # 置いた起動口
    bindir = w["base"] / "bin"
    rc, out, err = start(w, "--install-launcher", str(bindir))
    launcher = bindir / "spec-loop-autopilot"
    spec_cache = w["base"] / "config" / "plugins" / "cache" / "claude-code-setup" / "spec-loop"
    for ver in ("0.9.0", "0.10.0"):
        p = spec_cache / ver / "scripts" / "autopilot-start.py"
        p.parent.mkdir(parents=True)
        p.write_text(FAKE_START.replace("{ver}", ver), encoding="utf-8")
    ran = subprocess.run(["bash", str(launcher), "2", "--account", "a b"], env=w["env"], capture_output=True, text=True)
    text = launcher.read_text(encoding="utf-8")
    here = [str(w["plugin"]), str(w["plugin"].resolve()), str(w["plugin"].parent), str(w["plugin"].parent.resolve())]
    o["置いた起動口"] = rc, ran.returncode, log(w), bool(re.search(r"\d+\.\d+\.\d+", text)) or any(h in text for h in here)
    installed = w["base"] / "config" / "plugins" / "installed_plugins.json"
    installed.write_text(json.dumps({"version": 2, "plugins": {"spec-loop@claude-code-setup": [{"installPath": str(spec_cache / "0.9.0")}]}}), encoding="utf-8")
    ran = subprocess.run(["bash", str(launcher), "3"], env=w["env"], capture_output=True, text=True)
    o["置いた起動口は記録の installPath を先に使う"] = ran.returncode, [e.get("ver") for e in log(w)]
    installed.unlink()
    o["置き直す"] = start(w, "--install-launcher", str(bindir))[0]
    launcher.write_text("#!/bin/bash\necho 利用者の\n", encoding="utf-8")
    o["置いていないファイル"] = start(w, "--install-launcher", str(bindir))[0], launcher.read_text(encoding="utf-8")
    # 書けるが読めない（#1955）。000 にすると書き込みのほうが拒まれ、読めないファイルを置いた起動口と見なす変異が「置けない」の 2 に隠れる
    launcher.chmod(0o200)
    try:
        launcher.read_bytes()
        o["読めない試料を作れた"] = False  # root など——試料が読めてしまい、見分けない
    except OSError:
        o["読めない試料を作れた"] = True
    o["読めないファイル"] = start(w, "--install-launcher", str(bindir))[0]
    launcher.chmod(0o644)
    o["読めないファイルは変わらない"] = launcher.read_text(encoding="utf-8")
    # 書けも読めもしない。網羅のための試料で、読めないファイルを置いた起動口と見なす変異を見分けるのは上の 200 の試料だけ（000 では書き込みが拒まれる）。
    # 上の試料の結果に引きずられないよう、中身を書き直してから権限を落とす
    launcher.write_text("#!/bin/bash\necho 利用者の\n", encoding="utf-8")
    launcher.chmod(0o000)
    o["書けも読めもしないファイル"] = start(w, "--install-launcher", str(bindir))[0]
    launcher.chmod(0o644)
    o["書けも読めもしないファイルは変わらない"] = launcher.read_text(encoding="utf-8")
    launcher.unlink()
    launcher.mkdir()
    o["ディレクトリ"] = start(w, "--install-launcher", str(bindir))[0], launcher.is_dir()
    launcher.rmdir()
    launcher.symlink_to(w["base"] / "elsewhere")
    o["シンボリックリンク"] = start(w, "--install-launcher", str(bindir))[0], launcher.is_symlink()
    return o


def loops(entries):
    return [{k: e[k] for k in ("locked", "record_exit", "same_session")} for e in entries if e["who"] == "loop"]


def timer_scenario(w, o):
    """ロックと終わりの記録・--tick・再開の保険（#1948）。台帳は running で入る。"""
    plans = w["repo"] / ".claude" / "plans"
    lockf = plans / "spec-autopilot-v2-run.lock"
    rec = plans / "spec-autopilot-v2-run.json"
    data = plans / "spec-autopilot-v2.json"

    def record():
        try:
            return json.loads(rec.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def timer_field():
        value = json.loads(data.read_text(encoding="utf-8")).get("timer", "")
        return value.split(" ")[0], "外し方" in value, "張り直す" in value

    # 1 本に保つ: 別のプロセスがロックを持っていれば、2 本目を起こさず settings も書き換えない
    settings_file(w).write_text("SENTINEL", encoding="utf-8")
    fd = os.open(lockf, os.O_RDWR | os.O_CREAT)
    fcntl.flock(fd, fcntl.LOCK_EX)
    o["動いている"] = start(w, "2")[0], log(w), settings_file(w).read_text(encoding="utf-8")
    o["動いている・--tick"] = start(w, "2", "--tick")[0], log(w), settings_file(w).read_text(encoding="utf-8")
    os.close(fd)
    o["ロックを放したら起こせる（陽性対照）"] = start(w, "2", "--dry-run")[0], [e["who"] for e in log(w)]
    # 子として走らせ、終わりを記録する
    (w["base"] / "loop-code").write_text("9", encoding="utf-8")
    rc = start(w, "2")[0]
    o["子として走らせる"] = rc, loops(log(w)), (record() or {}).get("exit")
    (w["base"] / "loop-code").unlink()
    # 起動口だけが殺されても、ループが生きていればロックは取られたまま（子にもロックを持たせる）
    (w["base"] / "loop-kill-parent").write_text("", encoding="utf-8")
    rc = start(w, "2")[0]
    o["起動口だけが殺される"] = rc, loops(log(w)), (record() or {}).get("exit", "no-record")
    (w["base"] / "loop-kill-parent").unlink()
    # --tick が先へ進むか（終わりの値ごと）。線を空にしておき、先へ進めば線の検査で 3、起こさなければ 0——点検と長期トークンまで回さない
    ledger(w, "lines", "2", "--source", "テスト（空）")
    cases = (("記録なし", None), ("終わりが無い", {"exit": None}), ("130", {"exit": 130}), ("負", {"exit": -9}),
             ("0", {"exit": 0}), ("3", {"exit": 3}), ("4", {"exit": 4}), ("6", {"exit": 6}), ("7", {"exit": 7}), ("8", {"exit": 8}),
             ("9", {"exit": 9}), ("10", {"exit": 10}), ("12", {"exit": 12}), ("11", {"exit": 11}))
    for extra in ((), ("--restart-on-cost",)):
        got = {}
        for name, value in cases:
            if value is None:
                rec.unlink(missing_ok=True)
            else:
                rec.write_text(json.dumps(value), encoding="utf-8")
            got[name] = start(w, "2", "--tick", "--dry-run", *extra)[0], log(w)
        o["--tick が進むか" + "・".join(("",) + extra)] = got
    ledger(w, "lines", "2", *GOOD_LINES, "--source", "テスト")
    # --tick は切り離して起こし、ループの終わりを待たずに返る
    rec.unlink(missing_ok=True)
    (w["base"] / "loop-hold").write_text("", encoding="utf-8")
    with open(w["base"] / "tick-out.txt", "w", encoding="utf-8") as out:
        proc = subprocess.Popen([sys.executable, "-I", str(w["plugin"] / "autopilot-start.py"), "2", "--managed-settings",
                                 str(w["base"] / "no-managed.json"), "--tick"], cwd=w["repo"], env=w["env"], stdout=out, stderr=out)
        rc = proc.wait(timeout=120)
    running_at_return = record() is not None and record().get("exit") is None
    (w["base"] / "loop-hold").unlink()
    end = time.time() + 30
    while time.time() < end and (record() or {}).get("exit") is None:
        time.sleep(0.2)
    o["--tick は切り離す"] = rc, running_at_return, loops(log(w)), (record() or {}).get("exit")

    # 再開の保険（macOS の形）。ここから先は --no-timer を足さず、launchctl も観測する
    w["no_timer"] = w["hide_launchctl"] = False
    log(w)
    o["保険: 置いた起動口が無い"] = start(w, "2", "--timer-install")[0], log(w)
    start(w, "--install-launcher")
    log(w)
    agents = w["base"] / "home" / "Library" / "LaunchAgents"
    agents.mkdir(parents=True)
    other = agents / "io.github.hdknr.spec-loop-autopilot.0123456789ab.v9.plist"
    other.write_bytes(b"other")

    def ours():
        return sorted(p for p in agents.glob("*.plist") if p != other)

    rc = start(w, "2", "--timer-install", "--interval", "10", "--restart-on-cost", "--account", "alt", "--max-total-usd", "5")[0]
    found = ours()
    body = plistlib.loads(found[0].read_bytes()) if len(found) == 1 else {}
    keys = ("ProgramArguments", "WorkingDirectory", "StartInterval", "RunAtLoad", "AbandonProcessGroup", "StandardOutPath")
    o["保険: 張る（launchd）"] = rc, len(found), norm(w, {k: body.get(k) for k in keys}), \
        found and body.get("Label") == found[0].stem, [e["argv"][0] for e in log(w)], timer_field(), other.read_bytes()
    rc = start(w, "2", "--timer-install")[0]
    o["保険: 張り直す（launchd）"] = rc, len(ours()), [e["argv"][0] for e in log(w) if e["who"] == "launchctl"], timer_field()
    o["保険: 間隔の範囲"] = start(w, "2", "--timer-install", "--interval", "4")[0], start(w, "2", "--timer-install", "--interval", "60")[0], log(w)
    o["保険: 組み合わせ"] = start(w, "2", "--timer-install", "--dry-run")[0], start_raw(w, "2", "--timer-remove", "--tick")[0], \
        start(w, "2", "--no-timer", "--restart-on-cost")[0], start(w, "2", "--tick", "--resume")[0], log(w)
    # --timer-status は何も書かない（ロックのファイルも作らない）
    lockf.unlink(missing_ok=True)
    rec.unlink(missing_ok=True)
    before = data.read_bytes(), sorted(p.name for p in plans.iterdir()), sorted(p.name for p in agents.iterdir())
    rc, out, err = start_raw(w, "2", "--timer-status")
    after = data.read_bytes(), sorted(p.name for p in plans.iterdir()), sorted(p.name for p in agents.iterdir())
    o["保険: 状態"] = rc, before == after, "次の --tick: 外側のループを起こす" in out, [e["argv"][0] for e in log(w)]
    # --tick は stopped・done で外す
    ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=答える")
    o["保険: stopped の --tick --dry-run は外さない"] = start(w, "2", "--tick", "--dry-run")[0], len(ours()), timer_field(), \
        [e["argv"][0] for e in log(w) if e["who"] == "launchctl"]
    o["保険: stopped の --tick で外す"] = start(w, "2", "--tick")[0], len(ours()), [e["argv"][0] for e in log(w) if e["who"] == "launchctl"], \
        timer_field(), other.read_bytes()
    o["保険: stopped では張らない"] = start(w, "2", "--timer-install")[0], len(ours()), log(w)
    rc, out, err = start(w, "2", "--resume")
    seq = [e["argv"][0] if e["who"] == "launchctl" else e["who"] for e in log(w)]
    o["保険: --resume で張り直す"] = rc, len(ours()), timer_field(), ledger(w, "status", "2"), \
        "bootstrap" in seq and "loop" in seq and seq.index("bootstrap") < seq.index("loop")
    start(w, "2", "--timer-install")
    log(w)
    ledger(w, "set", "2", "phase=done", "status=done")
    o["保険: done の --tick で外す"] = start(w, "2", "--tick")[0], len(ours()), timer_field()
    log(w)
    ledger(w, "set", "2", "phase=spec-review", "status=running")
    start(w, "2", "--timer-install")
    log(w)
    fail = Path(w["env"]["FAKE_LAUNCHD"] + "-fail")
    fail.write_text("", encoding="utf-8")
    o["保険: 外せない"] = start_raw(w, "2", "--timer-remove")[0], len(ours()), timer_field(), \
        [e["argv"][0] for e in log(w) if e["who"] == "launchctl"]
    fail.unlink()
    o["保険: 外す"] = start_raw(w, "2", "--timer-remove")[0], len(ours()), other.read_bytes(), timer_field(), \
        [e["argv"][0] for e in log(w) if e["who"] == "launchctl"]
    o["保険: 外す（張っていない）"] = start_raw(w, "2", "--timer-remove")[0], start_raw(w, "2", "--timer-status")[0]
    log(w)
    # Linux の形（crontab）
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "linux"
    mine = ["0 * * * * echo mine", "*/30 * * * * x # io.github.hdknr.spec-loop-autopilot.0123456789ab.v3"]
    crontab = w["base"] / "crontab"
    crontab.write_text("\n".join(mine) + "\n", encoding="utf-8")
    rc = start(w, "2", "--timer-install")[0]
    lines = crontab.read_text(encoding="utf-8").splitlines()
    added = [line for line in lines if line not in mine]
    o["保険: 張る（cron）"] = rc, lines[:2] == mine, len(added), added and added[0].startswith("*/30 * * * * cd ") and " --tick " in added[0] \
        and added[0].endswith(".v2"), timer_field()
    start(w, "2", "--timer-install", "--interval", "15")
    lines = crontab.read_text(encoding="utf-8").splitlines()
    o["保険: 張り直す（cron）"] = len(lines), sum(line.startswith("*/15 ") for line in lines)
    o["保険: 状態（cron）"] = start_raw(w, "2", "--timer-status")[0]
    o["保険: 外す（cron）"] = start_raw(w, "2", "--timer-remove")[0], crontab.read_text(encoding="utf-8").splitlines(), \
        start_raw(w, "2", "--timer-status")[0], timer_field()
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "win32"
    o["保険: 張れない OS"] = start(w, "2", "--timer-install")[0]
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "darwin"
    log(w)


def switch_scenario(w, o):
    """アカウントを替えて起こし直す（#1982）。timer_scenario の後で、置いた起動口と偽の launchctl・crontab があり、台帳は running で入る。"""
    plans = w["repo"] / ".claude" / "plans"
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "darwin"
    agents = w["base"] / "home" / "Library" / "LaunchAgents"
    other = agents / "io.github.hdknr.spec-loop-autopilot.0123456789ab.v9.plist"

    def ours():
        return sorted(p for p in agents.glob("*.plist") if p != other)

    def args():
        found = ours()
        if len(found) != 1:
            return len(found)
        body = plistlib.loads(found[0].read_bytes())
        return norm(w, body["ProgramArguments"][2:]), body["StartInterval"]

    def summary(entries):
        return [(e["who"], e["argv"][:3] if e["who"] == "loop" else e["argv"][:1] if e["who"] == "launchctl" else e["argv"])
                for e in norm(w, entries)]

    for name in ("loop-code", "loop-hold", "token-code"):
        (w["base"] / name).unlink(missing_ok=True)
    start_raw(w, "2", "--timer-remove")
    log(w)
    token = "bash <base>/config/plugins/cache/claude-code-setup/dev-loop/2.10.0/skills/dev-loop/scripts/launch-with-long-token.sh"
    # 前のループは保険を張って起こした（記録の no_timer は偽）——張っていない保険を既定で張る（#2050）
    rec = plans / "spec-autopilot-v2-run.json"
    rec.write_text(json.dumps({"pid": 1, "started": "x", "exit": 0, "ended": "y", "no_timer": False}), encoding="utf-8")
    rc = start(w, "2", "--account", "new", "--switch")[0]
    o["切り替え: 保険なし"] = rc, [x for x in summary(log(w)) if x[0] != "launchctl"], args()
    start_raw(w, "2", "--timer-remove")
    log(w)
    o["切り替え: token"] = token
    start(w, "2", "--timer-install", "--interval", "10", "--restart-on-cost", "--account", "old", "--max-total-usd", "5")
    log(w)
    before = args()
    (w["base"] / "token-code").write_text("44", encoding="utf-8")
    ledger(w, "set", "2", "status=stopped", "reason=上限", "next=替える")
    o["切り替え: --check が 0 でない"] = start(w, "2", "--account", "new", "--switch")[0], args() == before, ledger(w, "status", "2"), \
        [e["who"] for e in log(w)]
    (w["base"] / "token-code").unlink()
    o["切り替え: --dry-run"] = start(w, "2", "--account", "new", "--switch", "--dry-run")[0], args() == before, ledger(w, "status", "2"), \
        [e["who"] for e in log(w)]
    rc = start(w, "2", "--account", "new", "--switch", "--max-total-usd", "7")[0]
    o["切り替え: 張り直す（launchd）"] = rc, before, args(), ledger(w, "status", "2"), summary(log(w)), other.read_bytes()
    # 前の保険が --no-long-token で張られていても、張り直した保険は長期トークン（--account）で起こす
    start(w, "2", "--timer-install", "--interval", "10", "--no-long-token")
    log(w)
    start(w, "2", "--account", "new", "--switch")
    log(w)
    o["切り替え: --no-long-token の保険"] = args()
    # 動いているループ: 止めずに 7 で、記録の pid を名指す
    rec = plans / "spec-autopilot-v2-run.json"
    rec.write_text(json.dumps({"pid": 424242, "started": "x", "exit": None, "ended": ""}), encoding="utf-8")
    fd = os.open(plans / "spec-autopilot-v2-run.lock", os.O_RDWR | os.O_CREAT)
    fcntl.flock(fd, fcntl.LOCK_EX)
    rc, out, err = start(w, "2", "--account", "new2", "--switch")
    os.close(fd)
    o["切り替え: 動いている"] = rc, "424242" in err and "止めない" in err and "--timer-remove" in err, args() == o["切り替え: --no-long-token の保険"], log(w)
    # 張り直せない（置いた起動口が無い）: 保険は外れたまま、ループは起こさない
    placed = w["base"] / "home" / ".local" / "bin" / "spec-loop-autopilot"
    hidden = placed.with_name("hidden")
    placed.rename(hidden)
    o["切り替え: 張り直せない"] = start(w, "2", "--account", "new3", "--switch")[0], len(ours()), [e["who"] for e in log(w) if e["who"] != "launchctl"]
    hidden.rename(placed)
    o["切り替え: 組み合わせ"] = [start(w, "2", "--switch", f)[0] for f in ("--resume", "--tick", "--restart-on-cost", "--no-long-token", "--timer-install")], log(w)
    # Linux（crontab）
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "linux"
    crontab = w["base"] / "crontab"
    crontab.write_text("0 * * * * echo mine\n", encoding="utf-8")
    start(w, "2", "--timer-install", "--interval", "15", "--account", "old")
    log(w)
    start(w, "2", "--account", "new", "--switch")
    lines = crontab.read_text(encoding="utf-8").splitlines()
    o["切り替え: 張り直す（cron）"] = len(lines), lines[0], sum(" --account new " in f" {line} " and line.startswith("*/15 ") for line in lines), \
        sum("--account old" in line for line in lines)
    start_raw(w, "2", "--timer-remove")
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "darwin"
    log(w)


def default_scenario(w, o):
    """起動が既定で再開の保険を張る（#2050）。switch_scenario の後で、置いた起動口と偽の launchctl があり、保険は外れている。"""
    plans = w["repo"] / ".claude" / "plans"
    rec = plans / "spec-autopilot-v2-run.json"
    data = plans / "spec-autopilot-v2.json"
    agents = w["base"] / "home" / "Library" / "LaunchAgents"
    other = agents / "io.github.hdknr.spec-loop-autopilot.0123456789ab.v9.plist"
    managed = ["--managed-settings", "<base>/no-managed.json"]
    placed = w["base"] / "home" / ".local" / "bin" / "spec-loop-autopilot"
    hidden = placed.with_name("hidden")

    def ours():
        return sorted(p for p in agents.glob("*.plist") if p != other)

    def args():
        found = ours()
        if len(found) != 1:
            return len(found)
        body = plistlib.loads(found[0].read_bytes())
        return norm(w, body["ProgramArguments"][2:]), body["StartInterval"]

    def seq():
        return [e["argv"][0] if e["who"] == "launchctl" else e["who"] for e in log(w)]

    def before(entries, a, b):
        return a in entries and b in entries and entries.index(a) < entries.index(b)

    def no_timer():
        try:
            return json.loads(rec.read_text(encoding="utf-8")).get("no_timer", "無い")
        except (OSError, ValueError):
            return "記録なし"

    def timer_field():
        return json.loads(data.read_text(encoding="utf-8")).get("timer", "").split(" ")[0]

    for name in ("loop-code", "loop-hold", "token-code"):
        (w["base"] / name).unlink(missing_ok=True)
    ledger(w, "set", "2", "phase=spec-review", "status=running", "reason=", "next=")
    start_raw(w, "2", "--timer-remove")
    log(w)
    # 素の起動（台帳が running）: 張ってからループを起こし、引数を引き継ぐ
    rc, out, err = start(w, "2", "--account", "alt", "--interval", "10", "--restart-on-cost", "--max-total-usd", "5", "--", "--verbose")
    entries = seq()
    o["既定: 素の起動で張る"] = rc, args(), before(entries, "bootstrap", "loop"), no_timer(), timer_field(), "30 分" not in out and "10 分" in out
    # --no-timer: 張ってある保険を外し、張らずに起こす。ほかの plist は残す
    rc, out, err = start(w, "2", "--no-timer")
    entries = seq()
    o["既定: --no-timer で外す"] = rc, len(ours()), other.read_bytes(), "bootstrap" in entries, "loop" in entries, no_timer(), timer_field()
    # stopped を --resume の 1 コマンドで戻して、張って、起こす（既定の間隔 30 分）
    ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=答える")
    rc, out, err = start(w, "2", "--resume")
    entries = seq()
    o["既定: --resume で戻して張る"] = rc, ledger(w, "status", "2"), args(), before(entries, "bootstrap", "loop"), no_timer()
    # --resume --timer-install は --resume と同じ（2 で拒まない）
    start_raw(w, "2", "--timer-remove")
    ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=答える")
    log(w)
    rc, out, err = start(w, "2", "--resume", "--timer-install", "--interval", "15")
    entries = seq()
    o["既定: --resume --timer-install"] = rc, ledger(w, "status", "2"), args(), "loop" in entries
    # --tick は張り直さない（張ってあるジョブのまま、bootstrap を打たない）
    rec.write_text(json.dumps({"pid": 1, "started": "x", "exit": 130, "ended": "y"}), encoding="utf-8")
    body_before = ours()[0].read_bytes() if ours() else b""
    rc = start(w, "2", "--tick")[0]
    end = time.time() + 30
    while time.time() < end and json.loads(rec.read_text(encoding="utf-8")).get("exit") is None:
        time.sleep(0.2)
    entries = seq()
    o["既定: --tick は張り直さない"] = rc, "bootstrap" in entries, "bootout" in entries, "loop" in entries, \
        bool(ours()) and ours()[0].read_bytes() == body_before
    # --dry-run は張らず・外さず、張る（張らない）ことを言う
    start_raw(w, "2", "--timer-remove")
    log(w)
    rc, out, err = start(w, "2", "--dry-run")
    entries = seq()
    o["既定: --dry-run は張らない"] = rc, len(ours()), [e for e in entries if e not in ("print", "token")], "再開の保険を 30 分おきで張る" in out
    start(w, "2", "--timer-install")
    log(w)
    rc, out, err = start(w, "2", "--dry-run", "--no-timer")
    entries = seq()
    o["既定: --no-timer --dry-run は外さない"] = rc, len(ours()), [e for e in entries if e not in ("print", "token")], "張らない" in out
    # 張れない（置いた起動口が無い）: 3 で台帳を戻さず、ループも起こさない。--no-timer なら起こせる（陽性対照）
    start_raw(w, "2", "--timer-remove")
    ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=答える")
    log(w)
    placed.rename(hidden)
    rc, out, err = start(w, "2", "--resume")
    o["既定: 置いた起動口が無い（--resume）"] = rc, ledger(w, "status", "2"), [e for e in seq() if e != "print"], "--no-timer" in err
    rc, out, err = start(w, "2", "--resume", "--dry-run")
    o["既定: 置いた起動口が無い（--dry-run）"] = rc, ledger(w, "status", "2"), [e for e in seq() if e != "print"]
    rc = start(w, "2", "--resume", "--no-timer")[0]
    o["既定: 置いた起動口が無くても --no-timer なら起こす"] = rc, ledger(w, "status", "2"), [e for e in seq() if e != "print"], len(ours())
    rc = start(w, "2")[0]
    o["既定: 置いた起動口が無い（素の起動）"] = rc, [e for e in seq() if e != "print"]
    hidden.rename(placed)
    # 保険を張れない OS: 既定の起動は 4 で起こさない。--no-timer なら起こす
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "win32"
    o["既定: 張れない OS"] = start(w, "2")[0], seq(), start(w, "2", "--no-timer")[0], seq()
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "darwin"
    # 道具（crontab・launchctl）が PATH に無い環境: 既定の起動は 4 で起こさない。--no-timer なら起こす（/code-review 1 の指摘 1）。
    # PATH は git・bash・python3・cat の symlink だけ——本物の /usr/bin/crontab・launchctl に届かない
    tools = w["base"] / "tools-only"
    tools.mkdir(exist_ok=True)
    for name in ("git", "bash", "python3", "cat"):
        if not (tools / name).exists():
            (tools / name).symlink_to(shutil.which(name, path=w["env"]["PATH"]))
    saved_path = w["env"]["PATH"]
    got = {}
    for platform in ("linux", "darwin"):
        w["env"].update(PATH=str(tools), SPEC_LOOP_TIMER_PLATFORM=platform)
        rc_default = start(w, "2")[0]
        default_seq = seq()
        rc_no, _, no_err = start(w, "2", "--no-timer")
        no_seq = seq() + (["外せなかった"] if "外せなかった" in no_err else [])  # 道具が無ければ外しに行かない（警告も出ない）
        ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=答える")
        rc_resume = start(w, "2", "--resume")[0]
        got[platform] = rc_default, default_seq, rc_no, no_seq, rc_resume, ledger(w, "status", "2"), seq()
        ledger(w, "set", "2", "status=running", "reason=", "next=")
    w["env"].update(PATH=saved_path, SPEC_LOOP_TIMER_PLATFORM="darwin")
    o["既定: 道具が無い"] = got
    # /code-review 2: 道具の無い環境の --no-timer --dry-run と --switch
    w["env"].update(PATH=str(tools), SPEC_LOOP_TIMER_PLATFORM="linux")
    rc, out, err = start(w, "2", "--no-timer", "--dry-run")
    o["既定: 道具が無い・--no-timer --dry-run"] = rc, "外すものは無い" in out
    log(w)
    # 前のループは --no-timer でない（引き継いで張らない形にしない）
    (plans / "spec-autopilot-v2-run.json").write_text(json.dumps({"pid": 1, "started": "x", "exit": 0, "ended": "y", "no_timer": False}), encoding="utf-8")
    rc, out, err = start(w, "2", "--account", "new", "--switch")
    o["切り替え: 道具が無い"] = rc, "--no-timer" in err, seq()
    w["env"].update(PATH=saved_path, SPEC_LOOP_TIMER_PLATFORM="darwin")
    # crontab -l が拒まれる Linux: --no-timer は警告して起こす（/code-review 2 の指摘 2）
    deny = Path(w["env"]["FAKE_CRONTAB"] + "-deny")
    deny.write_text("", encoding="utf-8")
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "linux"
    rc, out, err = start(w, "2", "--no-timer")
    o["既定: crontab -l が拒まれる・--no-timer"] = rc, "外せなかった" in err, seq()
    w["env"]["SPEC_LOOP_TIMER_PLATFORM"] = "darwin"
    deny.unlink()
    # 中断（130）で終わったループ: 保険が張ってあれば起こし直すことと止め方を言う。張っていなければ言わない（/code-review 2 の指摘 3）
    (w["base"] / "loop-code").write_text("130", encoding="utf-8")
    rc, out, err = start(w, "2")
    o["既定: 中断の案内（張ってある）"] = rc, len(ours()), "次の発火で起こし直す" in err and "--timer-remove" in err
    log(w)
    rc, out, err = start(w, "2", "--no-timer")
    o["既定: 中断の案内（張っていない）"] = rc, len(ours()), "次の発火で起こし直す" in err
    log(w)
    (w["base"] / "loop-code").unlink()
    # --switch の 7: 保険が張っていなければ --timer-remove を勧めない（/code-review 2 の指摘 6）
    lockf = plans / "spec-autopilot-v2-run.lock"
    fd = os.open(lockf, os.O_RDWR | os.O_CREAT)
    fcntl.flock(fd, fcntl.LOCK_EX)
    rc, out, err = start(w, "2", "--account", "new", "--switch")
    os.close(fd)
    o["切り替え: 動いている（保険なし）"] = rc, "--timer-remove" in err, log(w)
    # --resume --timer-install --dry-run は --resume --dry-run と同じ（/code-review 1 の指摘 4）
    ledger(w, "set", "2", "status=stopped", "reason=判断が要る", "next=答える")
    rc, out, err = start(w, "2", "--resume", "--timer-install", "--dry-run")
    o["既定: --resume --timer-install --dry-run"] = rc, ledger(w, "status", "2"), len(ours()), [e for e in seq() if e not in ("print", "token")]
    ledger(w, "set", "2", "status=running", "reason=", "next=")
    # 組み合わせ
    o["既定: 組み合わせ"] = [start(w, "2", *f)[0] for f in (("--no-timer", "--tick"), ("--no-timer", "--restart-on-cost"), ("--no-timer", "--interval", "10"),
                                                           ("--no-timer", "--timer-install"), ("--tick", "--interval", "10"),
                                                           ("--switch", "--interval", "10"))], log(w)
    # --switch: 前のループを --no-timer で起こしていれば引き継いで張らない。記録が偽なら張る（陽性対照）。--switch --no-timer は外す
    rec.write_text(json.dumps({"pid": 1, "started": "x", "exit": 0, "ended": "y", "no_timer": True}), encoding="utf-8")
    rc, out, err = start(w, "2", "--account", "new", "--switch")
    o["切り替え: --no-timer を引き継ぐ"] = rc, len(ours()), "loop" in seq(), no_timer()
    rec.write_text(json.dumps({"pid": 1, "started": "x", "exit": 0, "ended": "y"}), encoding="utf-8")
    rc = start(w, "2", "--account", "new", "--switch")[0]
    o["切り替え: no_timer の無い記録は張る"] = rc, args(), "loop" in seq()
    rc = start(w, "2", "--account", "new", "--switch", "--no-timer")[0]
    o["切り替え: --switch --no-timer は外す"] = rc, len(ours()), "loop" in seq(), no_timer(), other.read_bytes()
    start_raw(w, "2", "--timer-remove")
    log(w)


def check_default(o):
    """起動が既定で再開の保険を張る（#2050）の観測。"""
    managed = ["--managed-settings", "<base>/no-managed.json"]
    check("既定: 素の起動は、ループを起こす前に保険を張り、--account・ループの引数・claude の引数・--interval・--restart-on-cost を引き継ぐ。記録の no_timer は偽",
          o["既定: 素の起動で張る"] == (0, (["2", "--tick", "--restart-on-cost", "--account", "alt", *managed, "--max-total-usd", "5", "--", "--verbose"], 600),
                                    True, False, "張った", True))
    check("既定: --no-timer は張ってある保険（この版）を外し、張らずに起こす。ほかの plist は残り、記録の no_timer は真",
          o["既定: --no-timer で外す"] == (0, 0, b"other", False, True, True, "外した"))
    check("既定: stopped の --resume 1 コマンドで、running に戻し、30 分の保険を張ってから起こす",
          o["既定: --resume で戻して張る"] == (0, 0, (["2", "--tick", *managed], 1800), True, False))
    check("既定: --resume --timer-install は 2 で拒まず --resume と同じ（戻して、15 分で張って、起こす）",
          o["既定: --resume --timer-install"] == (0, 0, (["2", "--tick", *managed], 900), True))
    check("既定: --tick は保険を張り直さない（bootstrap も bootout も打たず、plist は同じバイト）",
          o["既定: --tick は張り直さない"] == (0, False, False, True, True))
    check("既定: --dry-run は張らず（bootstrap もループも無い）、張ることを言う", o["既定: --dry-run は張らない"] == (0, 0, [], True))
    check("既定: --no-timer --dry-run は張ってある保険を外さず、張らないことを言う", o["既定: --no-timer --dry-run は外さない"] == (0, 1, [], True))
    check("既定: 置いた起動口が無ければ、--resume は 3 で台帳を stopped のまま、ループを起こさず、--no-timer を名指す",
          o["既定: 置いた起動口が無い（--resume）"] == (3, 3, ["token"], True))
    check("既定: 置いた起動口が無ければ、--resume --dry-run も 3", o["既定: 置いた起動口が無い（--dry-run）"] == (3, 3, ["token"]))
    check("既定（陽性対照）: 置いた起動口が無くても --no-timer なら戻して起こす",
          o["既定: 置いた起動口が無くても --no-timer なら起こす"] == (0, 0, ["token", "loop"], 0))
    check("既定: 置いた起動口が無ければ、素の起動も 3 でループを起こさない", o["既定: 置いた起動口が無い（素の起動）"] == (3, ["token"]))
    check("既定: 保険を張れない OS では、素の起動は 4 でループを起こさず、--no-timer なら起こす",
          o["既定: 張れない OS"] == (4, ["token"], 0, ["token", "loop"]))
    check("既定: 道具（crontab・launchctl）が PATH に無ければ、素の起動は 4 でループを起こさず、--no-timer なら起こし、--resume は台帳を stopped のまま 4（Linux・macOS）",
          o["既定: 道具が無い"] == {p: (4, ["token"], 0, ["token", "loop"], 4, 3, ["token"]) for p in ("linux", "darwin")})
    check("既定: 道具が無い環境の --no-timer --dry-run は「外すものは無い」と言う", o["既定: 道具が無い・--no-timer --dry-run"] == (0, True))
    check("--switch: 道具が無い環境では 4 で --no-timer を名指し、ループを起こさない", o["切り替え: 道具が無い"] == (4, True, ["token"]))
    check("既定: crontab -l が拒まれる Linux でも、--no-timer は警告して起こす", o["既定: crontab -l が拒まれる・--no-timer"] == (0, True, ["token", "loop"]))
    check("既定: 中断（130）で終わり保険が張ってあれば、起こし直すことと --timer-remove を言う", o["既定: 中断の案内（張ってある）"] == (130, 1, True))
    check("既定: 保険を張っていなければ、中断の案内を出さない", o["既定: 中断の案内（張っていない）"] == (130, 0, False))
    check("--switch: 保険が張っていなければ、7 の出力で --timer-remove を勧めない", o["切り替え: 動いている（保険なし）"] == (7, False, []))
    check("既定: --resume --timer-install --dry-run は 2 で拒まず、張らず・台帳も戻さない",
          o["既定: --resume --timer-install --dry-run"] == (0, 3, 0, []))
    check("既定: --no-timer と --tick・--restart-on-cost・--interval・--timer-install、--interval と --tick・--switch は 2",
          o["既定: 組み合わせ"] == ([2, 2, 2, 2, 2, 2], []))
    check("--switch: 前のループが --no-timer なら（記録の no_timer）張らずに起こし、引き継いだ no_timer を記録に残す",
          o["切り替え: --no-timer を引き継ぐ"] == (0, 0, True, True))
    check("--switch（陽性対照）: no_timer の無い記録なら張る", o["切り替え: no_timer の無い記録は張る"] == (0, (["2", "--tick", "--account", "new", *managed], 1800), True))
    check("--switch --no-timer: 張ってある保険を張り直さずに外して起こし、ほかの plist は残す",
          o["切り替え: --switch --no-timer は外す"] == (0, 0, True, True, b"other"))


def check_switch(o):
    """アカウントを替えて起こし直す（#1982）の観測。"""
    token = o["切り替え: token"]
    managed = ["--managed-settings", "<base>/no-managed.json"]
    check("--switch: 保険が無ければ（前のループが --no-timer でなければ）今回の引数・30 分で張り、--account の項目で --check を当てて起こす（#2050）",
          o["切り替え: 保険なし"] == (0, [("token", ["--account", "new", "--check"]), ("loop", ["2", "--claude", f"{token} --account new"])],
                                       (["2", "--tick", "--account", "new", *managed], 1800)))
    check("--switch: --check が 0 でなければ 6 で、保険も台帳（stopped のまま）も触らない",
          o["切り替え: --check が 0 でない"] == (6, True, 3, ["token"]))
    check("--switch --dry-run: 0 で、保険を張り直さず台帳も書かず、ループを起こさない",
          o["切り替え: --dry-run"] == (0, True, 3, ["token"]))
    rc, before, after, status, entries, other = o["切り替え: 張り直す（launchd）"]
    check("試料: 張った保険は --account old・10 分・--restart-on-cost・--max-total-usd 5",
          before == (["2", "--tick", "--restart-on-cost", "--account", "old", *managed, "--max-total-usd", "5"], 600))
    check("--switch: 保険を外して --account だけ替えて張り直す（間隔・--restart-on-cost・ループの引数は前のまま）",
          rc == 0 and after == (["2", "--tick", "--restart-on-cost", "--account", "new", *managed, "--max-total-usd", "5"], 600))
    check("--switch: stopped の台帳を running に戻して、新しいアカウントで起こす（ループには今回の引数）",
          status == 0 and ("loop", ["2", "--claude", f"{token} --account new"]) in entries
          and entries.index(("launchctl", ["bootout"])) < entries.index(("launchctl", ["bootstrap"])) and other == b"other")
    check("--switch: 前の保険の --no-long-token を外し、--account で張り直す",
          o["切り替え: --no-long-token の保険"] == (["2", "--tick", "--account", "new", *managed], 600))
    check("--switch: ループが動いていれば止めずに 7 で、起動口の pid を名指し、保険も触らない",
          o["切り替え: 動いている"] == (7, True, True, []))
    check("--switch: 張り直せなければ（置いた起動口が無い）3 で、保険は外れたまま、ループを起こさない",
          o["切り替え: 張り直せない"] == (3, 0, ["token"]))
    check("--switch: --resume・--tick・--restart-on-cost・--no-long-token・--timer-install と一緒なら 2", o["切り替え: 組み合わせ"] == ([2, 2, 2, 2, 2], []))
    check("--switch（cron）: ほかの行を残し、印の行を --account だけ替えて 15 分のまま置き換える",
          o["切り替え: 張り直す（cron）"] == (2, "0 * * * * echo mine", 1, 0))


def check_timer(o):
    """ロックと終わりの記録・--tick・再開の保険（#1948）の観測。"""
    check("動いている: 7 で 2 本目を起こさず、settings も書き換えない", o["動いている"] == (7, [], "SENTINEL"))
    check("動いている・--tick: 0 で何も起こさず、settings も書き換えない", o["動いている・--tick"] == (0, [], "SENTINEL"))
    check("ロックを放したら起こせる（陽性対照）", o["ロックを放したら起こせる（陽性対照）"] == (0, ["token"]))
    check("子として走らせる: 起動口はループの終了コード（9）で終わり、ループが走るあいだロックは取られ、記録の終わりは空、終わったら 9 を書く",
          o["子として走らせる"] == (9, [{"locked": True, "record_exit": None, "same_session": True}], 9))
    check("起動口だけが SIGKILL で殺されても、生きているループはロックを持ち（子に渡した記述子）、記録の終わりは空のまま",
          o["起動口だけが殺される"] == (-9, [{"locked": True, "record_exit": None, "same_session": True}], None))
    go = {"記録なし", "終わりが無い", "130", "負"}
    got = o["--tick が進むか"]
    check("--tick: 記録なし・終わりが無い・130・負のときだけ先へ進み、0・3・4・6〜10・12・11 では起こさずに 0",
          all(got[name] == ((3 if name in go else 0), []) for name in got) and len(got) == 14)
    got = o["--tick が進むか・--restart-on-cost"]
    check("--tick・--restart-on-cost: 11 でも進む（ほかは同じ）", all(got[name] == ((3 if name in go | {"11"} else 0), []) for name in got))
    rc, running_at_return, entries, final = o["--tick は切り離す"]
    check("--tick は切り離して起こし、ループの終わりを待たずに 0 で返る（返った時点で記録の終わりは空）", rc == 0 and running_at_return)
    check("--tick が起こしたループは別のセッションで、終わったら記録に終わりを書く",
          entries == [{"locked": True, "record_exit": None, "same_session": False}] and final == 0)
    check("保険: 置いた起動口が無ければ 3 で何もしない", o["保険: 置いた起動口が無い"] == (3, []))
    rc, count, body, label_ok, entries, field, other = o["保険: 張る（launchd）"]
    launcher = "<base>/home/.local/bin/spec-loop-autopilot"
    check("保険（launchd）: 0 で plist を 1 つ置き、Label はファイル名と同じ", rc == 0 and count == 1 and label_ok)
    check("保険（launchd）: 置いた起動口を --tick で打ち、張るときの引数をそのまま渡す・cwd は作業ツリー・10 分は 600 秒・切り離す",
          body == {"ProgramArguments": ["/bin/bash", launcher, "2", "--tick", "--restart-on-cost", "--account", "alt", "--managed-settings",
                                         "<base>/no-managed.json", "--max-total-usd", "5"],
                   "WorkingDirectory": "<repo>", "StartInterval": 600, "RunAtLoad": False, "AbandonProcessGroup": True,
                   "StandardOutPath": "<repo>/.claude/plans/spec-autopilot-v2-timer.log"})
    check("保険（launchd）: launchctl bootstrap で読み込み、台帳の timer に張ったことと外し方を書き、ほかの plist を変えない",
          entries == ["print", "bootstrap"] and field == ("張った", True, False) and other == b"other")
    check("保険（launchd）: 張り直しは前を外してから張り、plist は 1 つのまま", o["保険: 張り直す（launchd）"] == (0, 1, ["print", "bootout", "bootstrap"], ("張った", True, False)))
    check("保険: --interval は 5〜59（4・60 は 2）", o["保険: 間隔の範囲"] == (2, 2, []))
    check("保険: 組み合わせられない引数は 2（--no-timer と --restart-on-cost も）", o["保険: 組み合わせ"] == (2, 2, 2, 2, []))
    check("保険: --timer-status は 0 で、台帳・plans・plist を変えず（ロックのファイルも作らず）、次の --tick が起こすと言う",
          o["保険: 状態"] == (0, True, True, ["print"]))
    check("保険: stopped の --tick で外し（plist を消して bootout）、台帳の timer に外したと書き、ほかの plist は残る",
          o["保険: stopped の --tick で外す"] == (0, 0, ["print", "bootout"], ("外した", False, True), b"other"))
    check("保険: --resume で戻すと、外れた保険を張り直してからループを起こし、台帳の timer に張ったと書く（#2050）",
          o["保険: --resume で張り直す"] == (0, 1, ("張った", True, False), 0, True))
    check("保険: --tick --dry-run は stopped でも保険を外さず、台帳も書かない", o["保険: stopped の --tick --dry-run は外さない"] == (0, 1, ("張った", True, False), []))
    check("保険: stopped の台帳には張らない（3）", o["保険: stopped では張らない"] == (3, 0, []))
    check("保険: done の --tick でも外す", o["保険: done の --tick で外す"] == (0, 0, ("外した", False, True)))
    check("保険: bootout が失敗したら 4 で、plist を残し、台帳に外したと書かない",
          o["保険: 外せない"] == (4, 1, ("張った", True, False), ["print", "bootout"]))
    check("保険: --timer-remove はこの版の plist だけを外し、台帳の timer に書く",
          o["保険: 外す"] == (0, 0, b"other", ("外した", False, True), ["print", "bootout"]))
    check("保険: 張っていなければ --timer-remove は 0・--timer-status は 3", o["保険: 外す（張っていない）"] == (0, 3))
    check("保険（cron）: ほかの行を残して印つきの 1 行を足し、--tick を打つ・台帳に書く",
          o["保険: 張る（cron）"] == (0, True, 1, True, ("張った", True, False)))
    check("保険（cron）: 張り直しは置き換え（行は 3 のまま・間隔は 15）", o["保険: 張り直す（cron）"] == (3, 1))
    check("保険（cron）: --timer-status は張っていれば 0", o["保険: 状態（cron）"] == 0)
    check("保険（cron）: --timer-remove はこの版の行だけを消し（ほかの版の印の行は残る）、台帳に書く",
          o["保険: 外す（cron）"] == (0, ["0 * * * * echo mine", "*/30 * * * * x # io.github.hdknr.spec-loop-autopilot.0123456789ab.v3"],
                                     3, ("外した", False, True)))
    check("保険: macOS・Linux でなければ 4", o["保険: 張れない OS"] == 4)


def main() -> int:
    global MUTANT_JOBS
    parser = argparse.ArgumentParser(description="autopilot-start.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=MUTANT_JOBS_MAX,
                        help=f"変異を同時に当てるプロセスの数（既定と上限: {MUTANT_JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true", help="変異のプールに渡す作業者の数を出して終わる（試料の中で使う）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    MUTANT_JOBS = min(opts.jobs, MUTANT_JOBS_MAX)
    if opts.pool_size:
        kill_mutations("", Path(tempfile.gettempdir()), [], {})  # 変異を当てる経路そのものでプールを作る——変異が 0 件なので作業者は起きない
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="test-autopilot-start-")).resolve()
    try:
        source = SCRIPT.read_text(encoding="utf-8")
        print("正しい本体")
        o = scenario(tmp / "correct", source)
        check("台帳が無い: 3 で何も起こさない", o["台帳が無い"] == (3, []))
        check("線が無い: 3 で何も起こさず settings も書かない", o["線が無い"] == (3, [], False))
        check("要対処: 5 で長期トークンの起動口も外側のループも起こさない（settings は書く）", o["要対処"] == (5, [], True))
        rc, entries, stale, current = o["起こす"]
        check("起こす: 0", rc == 0)
        check("起こす: 長期トークンの起動口はいちばん新しい版（2.10.0）に --account を付けて --check を当てる",
              entries[:1] == [{"who": "token", "ver": "2.10.0", "argv": ["--account", "alt", "--check"]}])
        loop = [e for e in entries if e["who"] == "loop"]
        token_path = "<base>/config/plugins/cache/claude-code-setup/dev-loop/2.10.0/skills/dev-loop/scripts/launch-with-long-token.sh"
        check("起こす: 外側のループに版・--claude（起動口と --account）・渡した引数・-- --settings <作った settings>・claude の引数を渡す",
              len(loop) == 1 and loop[0]["argv"] == ["2", "--claude", f"bash {token_path} --account alt", "--max-total-usd", "5",
                                                       "--", "--settings", "<repo>/.claude/plans/spec-autopilot-v2-settings.json", "--verbose"])
        check("起こす: cwd はメインの作業ツリー", loop and loop[0]["cwd"] == "<repo>")
        check("起こす: 前の版のパスの settings を作り直し、今の写しのパスで allow する", not stale and current)
        check("起こす: 作った settings と外側のループの引数に正本のフォルダ（spec-review/・scaffold/ など）のパスが無い（#1945）", o["正本のフォルダ"] is None)
        check("--dry-run: 0 で外側のループを起こさず、コマンドを出す", o["dry-run"][0] == 0 and [e["who"] for e in o["dry-run"][1]] == ["token"]
              and o["dry-run"][2])
        check("--check が 0 でない: 6 で外側のループを起こさない", o["--check が 0 でない"] == (6, [["--check"]]))
        check("--claude は渡せない: 2", o["--claude を渡す"] == (2, []))
        check("-- の後ろでも --settings は渡せない: 2", o["-- の後ろで --settings を渡す"] == (2, []))
        check("略した書き方（--clau）でも --claude は渡せない: 2（autopilot-loop の argparse は略記を受ける）", o["--clau を渡す（略記）"] == (2, []))
        check("略記の境（--c。autopilot-loop の引数で --c で始まるのは --claude だけ）でも渡せない: 2", o["--c を渡す（略記の境）"] == (2, []))
        check("--max-total-usd は渡せる（陰性対照）", o["--max-total-usd は渡せる（--c で始まらない陰性対照）"] == 0)
        check("トークン: 環境に置いた値が、起動口の出力・作った settings・外側のループの引数に出ない（受入基準 #10）", o["トークンを出さない"] == (0, False))
        check("トークン（陽性対照）: 長期トークンの起動口が値を出せば観測に現れる——素通しを止めるのは dev-loop の起動口の守り",
              o["トークンを出さない（陽性対照: 起動口が出せば見える）"])
        check("読み込まれる版の記録が別の場所を指せば 4 で何も起こさない", o["読み込まれる版の外"] == (4, []))
        check("読み込まれる版の記録がこの場所を指せば起こせる（陽性対照）", o["読み込まれる版の中"] == (0, ["token"]))
        check("読み込まれる版の記録が読めなければ 4", o["読み込まれる版の記録が読めない"] == (4, []))
        check("置いた起動口は記録の installPath（0.9.0）をキャッシュの最大の版（0.10.0）より先に使う",
              o["置いた起動口は記録の installPath を先に使う"] == (0, ["0.9.0"]))
        check("ディレクトリは上書きしない: 2（トレースバックで落ちない）", o["ディレクトリ"] == (2, True))
        check("--account の名前の形（- で始まる・= でつなぐ）: 2", o["--account の形"] == (2, 2))
        check("版の形（先頭の 0）: 2", o["版の形"] == 2)
        check("起動口が無い: 6 で素の claude にも落ちない", o["起動口が無い"] == (6, []))
        rc, entries = o["起動口が無い・--no-long-token"]
        check("起動口が無い・--no-long-token: 素の claude で起こす", rc == 0 and len(entries) == 1 and entries[0]["argv"][1:3] == ["--claude", "claude"])
        check("起動口が無い・--status: 6", o["起動口が無い・--status"] == (6, []))
        check("環境変数で名指した起動口を使う（2.9.0）", o["環境変数で名指す"] == (0, ["2.9.0"]))
        check("--store-token: --account と一緒に起動口へ渡す", o["--store-token"] == (0, [{"who": "token", "ver": "2.10.0", "argv": ["--account", "alt", "--store-token"]}]))
        check("stopped: --resume が無ければ 3 で何も起こさず、台帳は stopped のまま", o["stopped"] == (3, [], 3))
        check("stopped・--resume でも要対処なら 5 で、台帳は stopped のまま", o["stopped・--resume・要対処"] == (5, [], 3))
        check("stopped・--resume・--dry-run: 0 で台帳は stopped のまま", o["stopped・--resume・--dry-run"] == (0, True, 3))
        check("stopped・--resume: 起動口を確かめ、台帳を running に戻して起こす", o["stopped・--resume"] == (0, ["token", "loop"], 0))
        check("done: 0 で何も起こさず settings も書かない", o["done"] == (0, [], False))
        check("worktree の中から起こしても、cwd はメインの作業ツリー", o["worktree の中から"] == (0, ["<repo>"]))
        rc, ran, entries, versioned = o["置いた起動口"]
        check("置いた起動口: いちばん新しい版（0.10.0）に引数をそのまま渡す（空白を含む引数も）",
              rc == 0 and ran == 0 and entries == [{"who": "start", "ver": "0.10.0", "argv": ["2", "--account", "a b"]}])
        check("置いた起動口は版を含まない（版の形の文字列も、置いた本体の場所も無い）", not versioned)
        check("置いた起動口は置き直せる", o["置き直す"] == 0)
        check("置いていないファイルは上書きしない: 2", o["置いていないファイル"] == (2, "#!/bin/bash\necho 利用者の\n"))
        check("シンボリックリンクは上書きしない: 2", o["シンボリックリンク"] == (2, True))
        check("読めないファイルの試料（chmod 200）は読めない——読めると読めないファイルの変異を見分けない（root で走らせていないか）",
              o["読めない試料を作れた"])
        check("読めないファイルは上書きしない: 2（トレースバックで落ちない）",
              o["読めないファイル"] == 2 and o["読めないファイルは変わらない"] == "#!/bin/bash\necho 利用者の\n")
        check("書けも読めもしないファイルは上書きしない: 2（トレースバックで落ちない）",
              o["書けも読めもしないファイル"] == 2 and o["書けも読めもしないファイルは変わらない"] == "#!/bin/bash\necho 利用者の\n")

        check_timer(o)
        check_switch(o)
        check_default(o)

        print("\n変異テスト（壊したのに観測がそろったままなら失格）")
        check("観測の名前は重ならない（書いた順の比べ方と、そろってからの比べ方が同じになる）", len(o.seen) == len(o) and dict(o.seen) == o)
        last = source.splitlines()[-1]
        results = kill_mutations(source, tmp, o.seen, {**MUTATIONS, EQUIVALENT: [(last, last + "  # 等価な変異")]})
        survived = not results.pop(EQUIVALENT, True)
        for name, killed in results.items():
            check(f"変異を殺せる: {name}", killed)
        check("陽性対照: 等価な変異（コメントだけ）は素通りと判定される", survived)
        check_pool_size()

        print("\n「守る」の行数と変異の数が 1 対 1 か（手で数えない）")
        body = source.split("守る:")[1].split("守らない:")[0]
        promises = [line for line in body.splitlines() if line.startswith("- ")]
        check(f"本体の「守る」{len(promises)} 行に対して変異が {len(MUTATIONS)} 件", len(promises) == len(MUTATIONS))
        codes = {int(m) for m in re.findall(r"^\| (\d+) \|", source.split("## 終了コード")[1].split("## ")[0], re.M)}
        check(f"終了コードの表 {sorted(codes)} が本体の定数と同じ", codes == {0, 2, 3, 4, 5, 6, 7})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("autopilot の起動口のテスト: すべて合格")
    return 0


if __name__ == "__main__":
    sys.exit(main())
