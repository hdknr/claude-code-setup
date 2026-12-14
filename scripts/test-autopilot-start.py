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

**置いた起動口（`--install-launcher`）は bash で走らせる**——キャッシュの形に `spec-loop/0.9.0` と `0.10.0` の偽の `autopilot-start.py`
（受けた引数と自分の版を記録する）を置き、10 が選ばれること・引数をそのまま渡すことを見る。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
SCRIPT = SCRIPTS / "autopilot-start.py"
LEDGER = SCRIPTS / "autopilot-ledger.py"

failures: list[str] = []

FAKE_LOOP = """import json, os, sys
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps({"who": "loop", "argv": sys.argv[1:], "cwd": os.getcwd()}) + "\\n")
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
    "stopped を --resume なしで戻す": [('        if "--resume" not in flags:\n            say(f"台帳は stopped', '        if False:\n            say(f"台帳は stopped')],
    "点検の前に running に戻す": [('    if code == 5:\n        say(f"台帳は done', '    if code == 3 and "--resume" in flags:\n'
                                 '        run([sys.executable, str(LEDGER), "set", version, "status=running", "reason=", "next="], project)\n'
                                 '    if code == 5:\n        say(f"台帳は done')],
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
    "置いた起動口が版を含む": [('        target.write_text(LAUNCHER_BODY.format(mark=LAUNCHER_MARK, name=LAUNCHER_NAME, key=INSTALLED_KEY), encoding="utf-8")\n',
                          '        target.write_text(LAUNCHER_BODY.format(mark=LAUNCHER_MARK, name=LAUNCHER_NAME, key=INSTALLED_KEY)'
                          ' + "# " + str(Path(__file__).resolve().parent) + "\\n", encoding="utf-8")\n')],
}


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
               PATH=os.environ.get("PATH", "/usr/bin:/bin"))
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
    subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
    (repo / "CLAUDE.md").write_text("業務フローの形式検査: しない\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, env=env, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, env=env, check=True)
    return {"plugin": plugin, "repo": repo, "env": env, "base": base, "cache": cache}


def start(w, *args, cwd=None):
    if args and args[0].isdigit():  # managed の層は一時のパス（`--` の前に置く）
        args = (args[0], "--managed-settings", str(w["base"] / "no-managed.json"), *args[1:])
    proc = subprocess.run([sys.executable, "-I", str(w["plugin"] / "autopilot-start.py"), *args],
                          cwd=cwd or w["repo"], env=w["env"], capture_output=True, text=True)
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
    return entries


def settings_file(w):
    return w["repo"] / ".claude" / "plans" / "spec-autopilot-v2-settings.json"


def norm(w, value):
    """観測からテンポラリのパスを外す（正しい本体と変異で場所が違う）。"""
    text = json.dumps(value, ensure_ascii=False)
    for key in ("plugin", "repo", "base"):
        text = text.replace(str(w[key].resolve()), f"<{key}>").replace(str(w[key]), f"<{key}>")
    return json.loads(text)


def scenario(base: Path, body: str) -> dict:
    w = build(base, body)
    o = {}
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


def main() -> int:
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

        print("\n変異テスト（壊したのに観測がそろったままなら失格）")
        for i, (name, pairs) in enumerate(MUTATIONS.items()):
            mutated = source
            missing = [n for n, _ in pairs if n not in mutated]
            if missing:
                check(f"変異を当てる先がある: {name}: {missing}", False)
                continue
            for needle, replacement in pairs:
                mutated = mutated.replace(needle, replacement)
            try:
                got = scenario(tmp / f"mut-{i}", mutated)
            except Exception:
                check(f"変異を殺せる: {name}", True)
                continue
            check(f"変異を殺せる: {name}", got != o)

        print("\n「守る」の行数と変異の数が 1 対 1 か（手で数えない）")
        body = source.split("守る:")[1].split("守らない:")[0]
        promises = [line for line in body.splitlines() if line.startswith("- ")]
        check(f"本体の「守る」{len(promises)} 行に対して変異が {len(MUTATIONS)} 件", len(promises) == len(MUTATIONS))
        codes = {int(m) for m in re.findall(r"^\| (\d+) \|", source.split("## 終了コード")[1].split("## ")[0], re.M)}
        check(f"終了コードの表 {sorted(codes)} が本体の定数と同じ", codes == {0, 2, 3, 4, 5, 6})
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
