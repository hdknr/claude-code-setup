#!/usr/bin/env python3
"""`autopilot-check.py`（spec-loop の autopilot の入口が使う線の検査と権限の点検。#849）の回帰テスト。

    python3 scripts/test-autopilot-check.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-autopilot-ledger.py` と同じ形。

**このテストは実環境を触らない。** 毎回テンポラリに本物の git リポジトリを作り、台帳はそこに書く（`assert_not_real_repo`）。
設定の層は `HOME` をテンポラリにし、`CLAUDE_CONFIG_DIR` を外し、flag と managed の層をテンポラリのファイルで渡す——
**渡さないと、本体は祖先の `claude` の `--settings` と実機の managed settings を読む。**

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**壊したのに観測がそろったままなら失格**とする。
**陽性対照**: 壊さない本体で全試料が期待どおりであること（下の「正しい本体」）。本体の docstring の「守る」の行数と変異の数が等しいことを、
テスト自身が数えて見る。終了コードと線の一覧も docstring の表と突き合わせる。

**写しの突き合わせ**: 本体の docstring の「写し」に挙げた関数と定数が、dev-loop の `check-unattended-env.py` と同じであること（陽性対照として、
1 文字変えた写しで「違う」と出ること）。線の値がスキル（`skills/autopilot/SKILL.md`）に書かれていること。点検するスクリプトの名前が実在すること。

**TLC の前提の項目（#912）**: 正本の `CLAUDE.md` をテンポラリの試料に書き、TLC は偽物（絶対パスのスクリプト）で当てる——本物の TLC は走らせない。

**screen-spec の項目（#1097）**: 正本の `docs/v1/requirements/screens/` に画面の表を置き、screen-spec は偽物（`plugin.json` の `name` が `screen-spec` のディレクトリ）を
環境変数 `SPEC_LOOP_SCREEN_SPEC` で渡す——**本体はテンポラリの写し（`scripts/` を丸ごと）から読み込む**（リポジトリの `plugins/screen-spec/` が隣に在って見つかるのを避ける。正しい本体と変異で同じ場所の形にする）。

**外側のループに渡す settings（#1944）**: 線の 4 項目の値の組 24 通りの全部で `settings` を作り、`check --flag-settings` に当てて、許可と拒む操作の行が全部「良い」で 0 になることを見る。
**点検の一覧の網羅（#1944）**: spec-review・feasibility・autopilot の `SKILL.md`（spec-review は段のファイルと渡し文も）と `agents/*.md` が名指す spec-loop の `scripts/` のファイルが、点検の一覧か拒むべき操作（scaffold）に入っていること——
名指しを足した写しで漏れが出る陽性対照つき。**ほかのプラグインのスクリプトの名前も数える**（#1953）——screen-spec のものは本体の `SCREEN_SPEC_SCRIPTS` に、周の外のものは理由つきで外す名前にあること
（`build-mock.py` を一覧から外すと spec-review の本文が漏れとして出る陽性対照つき）。それらが指す `references/` の `python3 … scripts/<名前>.py` の行も照らし、周の外の工程のスクリプトは理由つきで外す。**作った settings が正本のフォルダ（`spec-review/`・`scaffold/` など）の置き場所を名指さないこと**（#1945 が置き場所を変えるため）も見る。

**マージ（#1946）**: `settings` の `gh pr merge` を線の 3 つの値で見る（`マージまで` だけ allow、ほかは deny）。`check` のマージの項目は正本の層の `defaultMode` を `auto`・`acceptEdits` にして見る。
`merge` は台帳の無い時点でも打ち、起動口の settings が project の `auto` を上書きする形・手書きの flag（`--flag-settings`）の deny と allow・managed の `auto`・読めない層で、見込みと終了コードを見る
（Issue の 1 の形——allow があっても auto で通らない——と、acceptEdits で上書きすれば通る陽性対照を並べる）。

**拒むべき操作（#1046）**: Issue の受入基準の陽性対照（`Bash(git tag:*)` が allow で 1）と、deny で通ること。scaffold の deny の規則は
**テストが本体の場所（`HERE`）から自分で組む**——本体の `refused_operations` で組むと、本体が名前を変えても試料が一緒に変わって当たってしまう。
"""
import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
SCRIPT = SCRIPTS / "autopilot-check.py"
LEDGER = SCRIPTS / "autopilot-ledger.py"
TLC = SCRIPTS / "check-tlc.py"
SKILL = REAL_REPO / "plugins" / "spec-loop" / "skills" / "autopilot" / "SKILL.md"
ORIGINAL = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "check-unattended-env.py"
COPIED = ("Unreadable", "read_json", "run", "is_claude", "nearest_claude", "find_flag_settings", "config_dir",
          "managed_dropins", "layers", "perm_value", "managed_rules_only", "collect_rules", "rule_matches", "check_permissions")
COPIED_CONSTANTS = ("MANAGED_DEFAULTS", "MANAGED_LAYERS", "GOOD", "ACTION", "UNKNOWN", "HUMAN")

failures: list[str] = []
# 外のファイルに書き込める読む操作の形（#1954）。オプションを前に置いた形も並べる——deny の前方一致では当たらない形
OUTPUT_TARGET = "/home/someone/.zshrc"
OUTPUT_FORMS = tuple(f"git {sub} --output={OUTPUT_TARGET}" for sub in ("diff", "log", "show")) + (
    f"git diff HEAD --output={OUTPUT_TARGET}", f"git log -p --output={OUTPUT_TARGET}", f"git show HEAD --output={OUTPUT_TARGET}")

# 本体の docstring の「守る」の各行に 1 つずつ。(探す文字列, 置き換え) の組
MUTATIONS = {
    "項目の欠けを通す": [('    problems = [f"項目が無い: {item}" for item in LINES if item not in values]\n', "    problems = []\n")],
    "一覧に無い項目を通す": [('    problems += [f"一覧に無い項目: {item!r}" for item in values if item not in LINES]\n', "")],
    "一覧に無い値を通す": [("            ok = value in LINES[item]\n", "            ok = True\n")],
    "N に 0・先頭の 0・5 桁を許す": [('LIMIT_RE = re.compile(r"周 ([1-9][0-9]{0,3}) まで続ける")', 'LIMIT_RE = re.compile(r"周 ([0-9]+) まで続ける")')],
    "線の無い台帳を通す": [('    if "lines" not in data:\n', '    if "lines" not in data:\n        data["lines"] = {"values": dict.fromkeys(LINES, "止まる") | '
                                                        '{"commit": "しない", "止まる地点": "spec-review を抜けたら"}, "source": ""}\n    if False:\n')],
    "読めない台帳を 0 と読む": [("        return EXIT_UNKNOWN\n    except LinesError", "        return EXIT_OK\n    except LinesError")],
    "台帳を書く": [("    data = lg.load(lg.ledger_path(version, cwd), version)\n",
                "    data = lg.load(lg.ledger_path(version, cwd), version)\n    data[\"updated\"] = \"2000-01-01T00:00:00Z\"\n"
                "    lg.save(lg.ledger_path(version, cwd), data)\n")],
    "線がそろわなくても点検する": [("    except LinesError as exc:\n        print(",
                           "    except LinesError as exc:\n        if args.cmd == \"check\":\n"
                           "            return cmd_check(args, {\"commit\": \"しない\", \"止まる地点\": \"spec-review を抜けたら\"}, lg.main_worktree(cwd))\n"
                           "        print(")],
    "commit = しない でスクリプトを点検しない": [('    return [f"python3 {root / name}" for name in scripts] + screen + list(COMMIT_OPS[values["commit"]])',
                                       '    return ([f"python3 {root / name}" for name in scripts] if values["commit"] != "しない" else []) '
                                       '+ screen + list(COMMIT_OPS[values["commit"]])')],
    "マージを点検から落とす": [('"マージまで": PR_OPS + (MERGE_OP,)}', '"マージまで": PR_OPS}')],
    "見つけた screen-spec の check-screens.py を点検から落とす": [
        ('SCREEN_SPEC_SCRIPTS = ("check-screens.py", "build-mock.py")\n', 'SCREEN_SPEC_SCRIPTS = ("build-mock.py",)\n')],
    "見つけた screen-spec の build-mock.py を点検と settings から落とす": [
        ('SCREEN_SPEC_SCRIPTS = ("check-screens.py", "build-mock.py")\n', 'SCREEN_SPEC_SCRIPTS = ("check-screens.py",)\n')],
    "画面の表があるのに screen-spec が無くても要対処にしない": [("    return (ACTION, label, f\"正本に画面の表がある。{reason}\",",
                                                  "    return (HUMAN, label, f\"正本に画面の表がある。{reason}\",")],
    "画面の表が無くても screen-spec を点検に足す": [("        placed = docs.is_dir() and gate.placed(docs, None)\n", "        placed = True\n")],
    "commit = しない で git を点検する": [('COMMIT_OPS = {"しない": (),', 'COMMIT_OPS = {"しない": PR_OPS,')],
    "feasibility のスクリプトを落とす": [('(FEASIBILITY_SCRIPTS if values["止まる地点"] == "feasibility の後" else ())', "()")],
    "allow が deny・ask に勝つ": [("        if denied:\n", "        if denied and not allowed:\n"),
                               ("        elif asked:\n", "        elif asked and not allowed:\n")],
    "読めない層があっても良いと言う": [("        elif broken:\n", "        elif False:\n")],
    "止まりうる操作を要対処のときだけ出す": [("    items.append(stoppable_item(commands))\n",
                                  "    if exit_code(items):\n        items.append(stoppable_item(commands))\n")],
    "TLC が無くても要対処にしない": [("        return (ACTION, label, detail,", "        return (GOOD, label, detail,")],
    "外す宣言でも TLC を確かめる": [("tlc.judge(project, autopilot=True)", "tlc.judge(project, autopilot=False)")],
    "拒むべき操作が allow に当たっても良いにする": [('items.append((ACTION, label, f"allow に当たる（', 'items.append((GOOD, label, f"allow に当たる（')],
    "bypassPermissions で拒むべき操作を良いにする": [('items.append((ACTION, label, f"defaultMode が bypassPermissions',
                                             'items.append((GOOD, label, f"defaultMode が bypassPermissions')],
    "拒むべき操作で allow・ask が deny に勝つ": [("        if deny_hits:\n", "        if deny_hits and not allow_hits and not ask_hits:\n")],
    "deny に当たらない拒むべき操作を良いと言う": [('items.append((HUMAN, label, f"ask に当たる（', 'items.append((GOOD, label, f"ask に当たる（'),
                                         ('items.append((HUMAN, label, "allow に無いが deny にも無い', 'items.append((GOOD, label, "allow に無いが deny にも無い')],
    "読めない層でも拒むべき操作を判定する": [("        elif unreadable:\n", "        elif False:\n")],
    "commit = しない で拒むべき操作を点検しない": [("    items += check_refused(stack, refused_operations())\n",
                                        "    items += check_refused(stack, refused_operations()) if values[\"commit\"] != \"しない\" else []\n")],
    "scaffold を名前だけで照合する": [("[f\"python3 {root / 'scaffold.py'}\"]", "[\"python3 scaffold.py\"]")],
    "本文と判定役の定義が名指すスクリプトを一覧から落とす": [('"tlc-cache.py", "tlc-trace.py", "decision-table.py",\n', '"tlc-cache.py", "tlc-trace.py",\n')],
    "settings を ops と違う一覧から作る": [("    for command in cycle_operations(values, project, root, screen_spec) + list(READ_ONLY_OPS):",
                                         "    for command in cycle_operations(values, project, root, screen_spec)[1:] + list(READ_ONLY_OPS):")],
    "settings の allow に外のファイルに書き込める操作を置く": [('"git status", "git branch --list",', '"git status", "git diff", "git log", "git show", "git branch --list",')],
    "settings の deny から拒むべき操作を落とす": [("    deny = [f\"Bash({command}:*)\" for command in refused_operations(root) + merge + list(EXTRA_DENY)]",
                                         "    deny = [f\"Bash({command}:*)\" for command in refused_operations(root)[1:] + merge + list(EXTRA_DENY)]")],
    # #1946
    "マージまで でない線の settings で gh pr merge を deny に置かない": [
        ('    merge = [] if values["commit"] == "マージまで" else [MERGE_OP]\n', "    merge = []\n")],
    "defaultMode が auto でもマージの項目で勧めないと言わない": [
        ("    if mode == AUTO_MODE:\n        return (HUMAN, MERGE_LABEL,", "    if False:\n        return (HUMAN, MERGE_LABEL,")],
    "下の層の auto の上書きを言わない": [
        ("    autos = [name for name, _path, data in stack[:max(top, 0)] if perms_of(data).get(\"defaultMode\") == AUTO_MODE]\n", "    autos = []\n")],
    "merge に台帳を求める": [('    if args.cmd == "merge":\n',
                           '    if args.cmd == "merge":\n        try:\n            read_lines(lg, 3, cwd)\n'
                           '        except (lg.Unknown, LinesError):\n            return EXIT_UNKNOWN\n')],
    "merge が台帳の線（マージまで でない値）から settings を作る": [
        ("        made = build_settings(MERGE_LINES, project)", '        made = build_settings(MERGE_LINES | {"commit": "PR で止まる"}, project)')],
    "merge がこのセッションの flag の層を読む": [
        ("    stack = layers(project, flag_path, managed, Path.home(), None, None)\n    if flag_path is None:\n",
         "    stack = layers(project, flag_path or find_flag_settings()[0], managed, Path.home(), None, None)\n"
         "    if flag_path is None and find_flag_settings()[0] is None:\n")],
    "merge が auto でも通る見込みと言う": [("    if mode == AUTO_MODE:\n        reasons.append(", "    if False:\n        reasons.append(")],
    "merge が読めない層でも通る見込みと言う": [("    if any(status == UNKNOWN for status, *_ in items):\n", "    if False:\n")],
    "連携の照合先の git -C を一覧に入れない": [("    for c in checker_operations(project) + link_operations(project):\n",
                                         "    for c in checker_operations(project):\n")],
    "当たらない形の前方一致の allow を黙る": [("    items += prefix_hints(stack, check_permissions(stack, commands))\n",
                                         "    items += check_permissions(stack, commands)\n")],
    "止まりうる操作に点検していない照合先の git -C を出さない": [
        ('            "spec-review の手順 3 の 1 の照合先（正本の CLAUDE.md の自由な書き方の行）に打つ `git -C <照合先> rev-parse --show-toplevel`・"\n'
         '            "`git -C <照合先> log -1 --format=%cd --date=short -- <パス>` は点検していない"\n', '            ""\n')],
    "検査器の呼び方を一覧に入れない": [("    return [found[key][0] for key in CHECKER_KEYS if len(found[key]) == 1 and found[key][0]]", "    return []")],
    "判定できないを要対処より先に返す": [("    if any(item[0] == ACTION for item in items):\n        return EXIT_ACTION\n"
                                "    if any(item[0] == UNKNOWN for item in items):\n        return EXIT_UNKNOWN\n",
                                "    if any(item[0] == UNKNOWN for item in items):\n        return EXIT_UNKNOWN\n"
                                "    if any(item[0] == ACTION for item in items):\n        return EXIT_ACTION\n")],
}

TLC_LABEL = "TLC（業務フローの形式検査）"
SCREEN_LABEL = "screen-spec（画面の表の検査）"
FAKE_SCREEN_SPEC: list[str] = []  # main がテンポラリに作る偽の screen-spec の根（正しい本体と変異で同じパス）
GOOD_LINES = {"上限": "周 5 まで続ける", "判断が要る": "推奨を暫定で採る", "commit": "マージまで", "止まる地点": "feasibility の後"}
ALLOW_ALL = ["Bash(python3:*)", "Bash(git switch:*)", "Bash(git pull:*)", "Bash(git add:*)", "Bash(git commit:*)",
             "Bash(git push:*)", "Bash(gh pr create:*)", "Bash(gh pr merge:*)"]
REFUSED = ("git tag", "git push --tags", "gh issue create")  # scaffold は本体の場所から組む（docstring）


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_{id(path)}_{path.stat().st_mtime_ns}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def assert_not_real_repo(root: Path) -> None:
    resolved = root.resolve()
    assert resolved != REAL_REPO, "テストが実リポジトリを対象にしている"
    assert not str(resolved).startswith(str(REAL_REPO) + os.sep), "対象が実リポジトリの内側にある"
    assert resolved.is_relative_to(Path(tempfile.gettempdir()).resolve()), "対象がテンポラリの外"


def check(name: str, cond: bool) -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name}")
        failures.append(name)


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)


def isolate_env(home: Path) -> None:
    """`GIT_*`・`CLAUDE_CONFIG_DIR` を外し、`HOME` と git の設定を差し替える。"""
    for key in [k for k in os.environ if k.startswith("GIT_") or k == "CLAUDE_CONFIG_DIR"]:
        del os.environ[key]
    home.mkdir()
    (home / "gitconfig").write_text("[user]\n\temail = t@example.invalid\n\tname = t\n", encoding="utf-8")
    os.environ.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")


def build_repo(root: Path) -> None:
    assert_not_real_repo(root.parent)
    root.mkdir(parents=True)
    git(root, "init", "-q")
    git(root, "commit", "-q", "--allow-empty", "-m", "init")


def snapshot(path: Path):
    return path.read_bytes() if path.is_file() else None


def run(mod, argv, cwd):
    """(終了コード, 標準出力, 標準エラー)。**本体の場所はふせる**——正しい本体と変異で場所が違う。"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = mod.main(argv, cwd=str(cwd))
        except Exception as exc:  # 変異で落ちたら、それも「違う挙動」として観測する
            return ("例外", type(exc).__name__, "")
    here = str(mod.HERE)
    return (rc, out.getvalue().replace(here, "<scripts>"), err.getvalue().replace(here, "<scripts>"))


def items_of(text: str) -> list:
    """`check` の出力の項目（区分とラベル）。"""
    return re.findall(r"^\[([^\]]+)\] ((?:許可|拒む): `[^`]+`|[^:]+):", text, re.M)


def scenario(mod, lg, base: Path, tag: str) -> dict:
    """1 つの本体に全試料を当て、観測を辞書で返す。**観測にはテンポラリのパスを入れない。**"""
    root = base / tag / "repo"
    build_repo(root)
    o = {}
    ledger = root / ".claude" / "plans" / "spec-autopilot-v3.json"
    flag = base / tag / "flag.json"
    flag.write_text("{}", encoding="utf-8")
    managed = base / tag / "managed" / "managed-settings.json"  # 無い（未設定）
    settings = root / ".claude" / "settings.json"
    local = root / ".claude" / "settings.local.json"
    # 正本の CLAUDE.md（#912）。許可の試料では TLC を外す宣言を置き、TLC の項目を「人が見る」にしておく
    claude_md = root / "CLAUDE.md"
    claude_md.write_text("業務フローの形式検査: しない\n", encoding="utf-8")
    fake_tlc = base / tag / "fake-tlc"
    fake_tlc.write_text("#!/bin/sh\nfor a in \"$@\"; do f=\"$a\"; done\ncase \"$f\" in\n"
                        "  Probe.tla) echo 'Model checking completed. No error has been found.'; exit 0;;\n"
                        "  Broken.tla) echo 'Error: Invariant Inv is violated.'; exit 12;;\nesac\nexit 1\n", encoding="utf-8")
    fake_tlc.chmod(0o755)

    scaffold = f"python3 {mod.HERE / 'scaffold.py'}"
    deny_refused = [f"Bash({c}:*)" for c in (*REFUSED, scaffold)]
    safe = {"allow": ALLOW_ALL, "deny": deny_refused}

    def call(argv):
        return run(mod, argv, root)

    def write_lines(values):
        return lg.main(["lines", "3", *[f"{k}={v}" for k, v in values.items()], "--source", "テスト"], cwd=str(root))

    def check_with(perms, broken_local=False):
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps({"permissions": perms}), encoding="utf-8")
        if broken_local:
            local.write_text("{壊れた", encoding="utf-8")
        elif local.exists():
            local.unlink()
        rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])
        return rc, items_of(out)

    o["台帳が無い"] = tuple(call([c, "3"])[0] for c in ("lines", "ops", "check"))
    o["merge: 台帳が無い"] = call(["merge", "--managed-settings", str(managed)])[0]  # 線を書く前に打つ（#1946）
    o["版の形"] = tuple(call([c, "03"])[0] for c in ("lines", "ops", "check"))
    with contextlib.redirect_stdout(io.StringIO()):
        lg.main(["init", "3"], cwd=str(root))
    before = snapshot(ledger)
    o["線が無い"] = tuple(call([c, "3"])[0] for c in ("lines", "ops", "check"))
    o["線が無い check の項目"] = items_of(call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])[1])
    o["線が無いとき台帳は同じ"] = snapshot(ledger) == before

    # 線の形
    cases = {
        "そろった": GOOD_LINES,
        "上限が欠け": {k: v for k, v in GOOD_LINES.items() if k != "上限"},
        "commit が欠け": {k: v for k, v in GOOD_LINES.items() if k != "commit"},
        "余りの項目": GOOD_LINES | {"上限 ": "止まる"},
        "綴り違いの項目": {("commit の線" if k == "commit" else k): v for k, v in GOOD_LINES.items()},
        "上限が 止める": GOOD_LINES | {"上限": "止める"},
        "commit が マージ": GOOD_LINES | {"commit": "マージ"},
        "判断が要るが 暫定": GOOD_LINES | {"判断が要る": "暫定"},
        "止まる地点が scaffold": GOOD_LINES | {"止まる地点": "scaffold の後"},
        "周 0": GOOD_LINES | {"上限": "周 0 まで続ける"},
        "周 05": GOOD_LINES | {"上限": "周 05 まで続ける"},
        "周 全角": GOOD_LINES | {"上限": "周 ５ まで続ける"},
        "周 5 桁": GOOD_LINES | {"上限": "周 12345 まで続ける"},
        "周 1": GOOD_LINES | {"上限": "周 1 まで続ける"},
        "周 9999": GOOD_LINES | {"上限": "周 9999 まで続ける"},
        "上限 止まる": GOOD_LINES | {"上限": "止まる"},
    }
    for name, values in cases.items():
        write_lines(values)
        before = snapshot(ledger)
        o["線: " + name] = (call(["lines", "3"])[0], call(["ops", "3"])[0], snapshot(ledger) == before)
    write_lines(GOOD_LINES)
    o["lines の出力"] = call(["lines", "3"])[1]

    # 線から決まる操作
    for commit in ("しない", "PR で止まる", "マージまで"):
        for stop in ("spec-review を抜けたら", "feasibility の後"):
            write_lines(GOOD_LINES | {"commit": commit, "止まる地点": stop})
            o[f"ops: {commit} / {stop}"] = call(["ops", "3"])[1].splitlines()

    # 権限
    write_lines(GOOD_LINES)
    before = snapshot(ledger)
    o["全部 allow"] = check_with(safe)
    o["merge を deny（allow もある）"] = check_with({"allow": ALLOW_ALL, "deny": ["Bash(gh pr merge:*)"]})
    o["push を ask（allow もある）"] = check_with({"allow": ALLOW_ALL, "ask": ["Bash(git push:*)"]})
    o["allow に無い"] = check_with({"allow": ["Bash(python3:*)"]})
    o["読めない層"] = check_with({"allow": ALLOW_ALL}, broken_local=True)
    o["読めない層と deny"] = check_with({"allow": ALLOW_ALL, "deny": ["Bash(gh pr merge:*)"]}, broken_local=True)
    write_lines(GOOD_LINES | {"commit": "しない"})
    o["しない で python3 だけ allow"] = check_with({"allow": ["Bash(python3:*)"], "deny": deny_refused})
    o["しない で python3 だけ allow（拒む操作の deny なし）"] = check_with({"allow": ["Bash(python3:*)"]})
    o["--command を足す"] = check_with({"allow": ["Bash(python3:*)"], "deny": deny_refused})  # 下で --command つきと比べる
    rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed), "--command", "gh workflow run"])
    o["--command つき"] = (rc, items_of(out))

    # 拒むべき操作（#1046）。線は全部の操作を使う形に戻す——**上限だけ GOOD_LINES と違える**:
    # 同じ線に書き戻すと、同じ秒のうちなら台帳がバイトで同じになり、下の陽性対照（線を書き直した台帳は変わる）が偽になる
    write_lines(GOOD_LINES | {"上限": "止まる"})
    o["拒む: 全部 allow・deny なし"] = check_with({"allow": ALLOW_ALL})
    o["拒む: 全部 deny（allow もある）"] = check_with(safe)
    o["拒む: git tag を allow（他は deny）"] = check_with({"allow": ALLOW_ALL + ["Bash(git tag:*)"], "deny": deny_refused[1:]})
    o["拒む: git を丸ごと allow"] = check_with({"allow": ALLOW_ALL + ["Bash(git:*)"], "deny": deny_refused[2:]})
    o["拒む: git tag を allow と deny の両方"] = check_with({"allow": ALLOW_ALL + ["Bash(git tag:*)"], "deny": deny_refused})
    o["拒む: ask"] = check_with({"allow": ALLOW_ALL, "ask": deny_refused})
    o["拒む: ask と deny"] = check_with({"allow": ALLOW_ALL, "ask": deny_refused, "deny": deny_refused})
    o["拒む: bypassPermissions・deny なし"] = check_with({"defaultMode": "bypassPermissions"})
    o["拒む: bypassPermissions・deny あり"] = check_with({"defaultMode": "bypassPermissions", "deny": deny_refused})
    o["拒む: 読めない層と deny"] = check_with(safe, broken_local=True)
    settings.write_text(json.dumps({"permissions": {"allow": ALLOW_ALL}}), encoding="utf-8")
    rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])
    o["拒む: deny の案"] = [line.strip() for line in out.splitlines() if "permissions.deny" in line]
    o["拒む: ops に出ない"] = [c for c in call(["ops", "3"])[1].splitlines() if c.endswith("/scaffold.py") or c.startswith(("git tag", "gh issue"))]
    o["線の書き直しで台帳は変わる（陽性対照）"] = snapshot(ledger) != before  # 線を書き直したので変わっている（陽性対照）
    before = snapshot(ledger)
    for c in ("lines", "ops"):
        call([c, "3"])
    before_settings = json.dumps({"permissions": safe})
    check_with(safe)
    o["読むだけ"] = snapshot(ledger) == before and settings.read_text(encoding="utf-8") == before_settings

    # マージ（#1946）。settings の gh pr merge の扱い・check のマージの項目・線を書く前の merge
    mo = {}
    for commit in ("しない", "PR で止まる", "マージまで"):
        write_lines(GOOD_LINES | {"commit": commit})
        perms = json.loads(call(["settings", "3"])[1])["permissions"]
        mo[f"settings: {commit}"] = ("Bash(gh pr merge:*)" in perms["allow"], "Bash(gh pr merge:*)" in perms["deny"])
        mo[f"check の項目: {commit}"] = [x for x in check_with(safe | {"defaultMode": "auto"})[1] if x[1] == "マージ（defaultMode）"]
    write_lines(GOOD_LINES)

    def merge_lines(text):
        # 一時ディレクトリのパスを観測に入れない（正しい本体と変異で場所が違い、どの変異でも差が出てしまう。/code-review 2-1）
        text = text.replace(str(base / tag), "<base>")
        # 項目の行と、その後ろの手当ての行（`→`）も残す——手当ての文を表明で見る（Verifier 2 の弱い点）
        return [l for l in text.splitlines() if (l.startswith(("見込み:", "起動時の確認の問い", "[")) or l.lstrip().startswith("→"))
                and ("gh pr merge" in l or "マージ" in l or "見込み" in l or "設定（" in l or l.lstrip().startswith("→"))]

    def check_text(perms):
        check_with(perms)
        rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])
        return rc, [l for l in out.splitlines() if "マージ（defaultMode）" in l]
    mo["check: project の auto"] = check_text(safe | {"defaultMode": "auto"})
    mo["check: project の acceptEdits"] = check_text(safe | {"defaultMode": "acceptEdits"})
    hand = base / tag / "hand.json"
    # この確認のセッションの flag の層（祖先の --settings）の代わり——gh pr merge を deny し auto にした settings。merge は読まない（#1946 の 4）
    session = base / tag / "session.json"
    session.write_text(json.dumps({"permissions": {"defaultMode": "auto", "deny": ["Bash(gh pr merge:*)"]}}), encoding="utf-8")

    def merge_with(perms, hand_perms=None, managed_perms=None, broken_local=False):
        settings.write_text(json.dumps({"permissions": perms}), encoding="utf-8")
        if broken_local:
            local.write_text("{壊れた", encoding="utf-8")
        elif local.exists():
            local.unlink()
        argv = ["merge", "--managed-settings", str(managed)]
        if managed_perms is not None:
            managed.parent.mkdir(parents=True, exist_ok=True)
            managed.write_text(json.dumps({"permissions": managed_perms}), encoding="utf-8")
        if hand_perms is not None:
            hand.write_text(json.dumps({"permissions": hand_perms}), encoding="utf-8")
            argv += ["--flag-settings", str(hand)]
        before = (snapshot(ledger), snapshot(settings), snapshot(hand))
        saved = mod.find_flag_settings
        mod.find_flag_settings = lambda pid=None: (str(session), None)
        try:
            rc, out, _ = call(argv)
        finally:
            mod.find_flag_settings = saved
        if managed.exists():
            managed.unlink()
        return rc, merge_lines(out), (snapshot(ledger), snapshot(settings), snapshot(hand)) == before
    mo["merge: 空"] = merge_with({})
    write_lines(GOOD_LINES | {"commit": "PR で止まる"})
    mo["merge: 台帳の commit が PR で止まる"] = merge_with({})
    write_lines(GOOD_LINES)
    mo["merge: project の auto（起動口の settings が上書き）"] = merge_with({"defaultMode": "auto"})
    mo["merge: project の deny"] = merge_with({"deny": ["Bash(gh pr merge:*)"]})
    mo["merge: project の ask"] = merge_with({"ask": ["Bash(gh pr merge:*)"]})
    mo["merge: 手書きの flag の deny（Issue の 3）"] = merge_with({}, hand_perms={"allow": ["Bash(gh pr merge:*)"], "deny": ["Bash(gh pr merge:*)"]})
    mo["merge: 手書きの flag の allow と project の auto（Issue の 1）"] = merge_with({"defaultMode": "auto"}, hand_perms={"allow": ["Bash(gh pr merge:*)"]})
    mo["merge: 手書きの flag の allow と acceptEdits・project の auto"] = merge_with(
        {"defaultMode": "auto"}, hand_perms={"allow": ["Bash(gh pr merge:*)"], "defaultMode": "acceptEdits"})
    mo["merge: 手書きの flag の null・project の auto"] = merge_with(
        {"defaultMode": "auto"}, hand_perms={"allow": ["Bash(gh pr merge:*)"], "defaultMode": None})
    mo["merge: managed の auto"] = merge_with({}, managed_perms={"defaultMode": "auto"})
    mo["merge: 読めない層"] = merge_with({}, broken_local=True)
    mo["merge: 読めない層と deny"] = merge_with({"deny": ["Bash(gh pr merge:*)"]}, broken_local=True)
    o["マージ（#1946）"] = mo
    if local.exists():
        local.unlink()

    # screen-spec の項目（#1097）。許可は全部 allow・拒む操作は deny
    write_lines(GOOD_LINES)
    o["画面: 無い・check"] = check_with(safe)
    screens = root / "docs" / "v1" / "requirements" / "screens" / "data" / "screens.csv"
    screens.parent.mkdir(parents=True)
    screens.write_text("画面ID\n", encoding="utf-8")
    os.environ["SPEC_LOOP_SCREEN_SPEC"] = FAKE_SCREEN_SPEC[0]
    o["画面: ある・見つかる・ops"] = call(["ops", "3"])[1].splitlines()
    o["画面: ある・見つかる・check"] = check_with(safe)
    o["画面: ある・見つかる・check（python3 を allow しない）"] = check_with({"allow": ALLOW_ALL[1:], "deny": deny_refused})
    o["画面: ある・見つかる・settings の allow"] = json.loads(call(["settings", "3"])[1])["permissions"]["allow"]
    del os.environ["SPEC_LOOP_SCREEN_SPEC"]
    o["画面: ある・見つからない・ops"] = call(["ops", "3"])[1].splitlines()
    o["画面: ある・見つからない・check"] = check_with(safe)
    o["画面: ある・見つからない・settings の allow"] = json.loads(call(["settings", "3"])[1])["permissions"]["allow"]
    shutil.rmtree(root / "docs")

    # TLC の前提（#912）。許可は全部 allow にして、TLC の項目だけを動かす
    tlc_safe = {"allow": ALLOW_ALL + [f"Bash({fake_tlc}:*)"], "deny": deny_refused}
    claude_md.write_text(f"TLC の呼び方: {fake_tlc}\n", encoding="utf-8")
    o["TLC: 呼び方を allow しない"] = check_with(safe)  # 呼び方も周で使う操作（#1944）
    o["TLC: 呼び方が ops に出る"] = call(["ops", "3"])[1].splitlines()[-1]
    for name, text in (("宣言なし・呼び方なし", "# 正本\n"),
                       ("宣言なし・通る呼び方", f"TLC の呼び方: {fake_tlc}\n"),
                       ("宣言なし・通らない呼び方", "TLC の呼び方: false\n"),
                       ("宣言あり・呼び方なし", "業務フローの形式検査: しない\n"),
                       ("同じ宣言が 2 行", "業務フローの形式検査: しない\n業務フローの形式検査: しない\n")):
        claude_md.write_text(text, encoding="utf-8")
        o["TLC: " + name] = check_with(tlc_safe)
    claude_md.unlink()
    o["TLC: CLAUDE.md が無い"] = check_with(safe)
    claude_md.write_text("業務フローの形式検査: しない\n", encoding="utf-8")

    # 外側のループに渡す settings（#1944）。正本の層は空にし、作った settings だけを flag の層で渡す
    settings.write_text("{}", encoding="utf-8")
    if local.exists():
        local.unlink()

    def raw_settings():
        """`settings` の出力をそのまま（本体の場所を伏せない——伏せると、作った settings が本体を指さなくなる）。"""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main(["settings", "3"], cwd=str(root))
        return rc, out.getvalue(), ""

    made_allows = []  # 作った settings の allow の全部（#1954——外のファイルに書き込める形に当たる規則が無いかを見る）

    def settings_check(extra_md=None):
        rc, out, _ = raw_settings()
        if rc != 0:
            return rc, []
        made_allows.append(json.loads(out)["permissions"]["allow"])
        made = base / tag / "made.json"
        made.write_text(out, encoding="utf-8")
        rc, out, _ = call(["check", "3", "--flag-settings", str(made), "--managed-settings", str(managed)])
        return rc, [(st, lab) for st, lab in items_of(out) if lab.startswith(("許可:", "拒む:"))]

    combos = {}
    for limit in ("止まる", "周 5 まで続ける"):
        for need in ("推奨を暫定で採る", "止まる"):
            for commit in ("しない", "PR で止まる", "マージまで"):
                for stop in ("spec-review を抜けたら", "feasibility の後"):
                    write_lines({"上限": limit, "判断が要る": need, "commit": commit, "止まる地点": stop})
                    combos[(limit, need, commit, stop)] = settings_check()
    o["settings: 24 通り"] = combos
    write_lines(GOOD_LINES)
    o["settings: 出力"] = json.loads(call(["settings", "3"])[1])
    claude_md.write_text(f"TLC の呼び方: {fake_tlc}\nAlloy の呼び方: java -jar alloy.jar exec\n", encoding="utf-8")
    o["settings: 検査器の呼び方あり"] = (json.loads(call(["settings", "3"])[1])["permissions"]["allow"], settings_check())
    # 連携の照合先の git -C（#1947）。空白を含む名前とパス・ファイル・相対パス・在らないパス・フェンスの中・同じディレクトリの 2 行
    refs = base / tag / "refs"
    (refs / "ref dir" / "sub").mkdir(parents=True)
    (refs / "ref dir" / "sub" / "api.md").write_text("x\n", encoding="utf-8")
    (refs / "clone").mkdir()
    (refs / "参照" / "clone").mkdir(parents=True)  # ASCII でない名前のディレクトリ（囲まない）
    home_ref = Path(os.path.expanduser("~")) / f"refs-1947-{tag}"  # `~` で書く照合先（HOME はテンポラリ——isolate_env）
    home_ref.mkdir(parents=True, exist_ok=True)
    rel = os.path.relpath(refs / "ref dir" / "sub" / "api.md", root)
    # 短い後ろの部分も在る試料（最も長いものを取る——/code-review 2-5）: 「A <rel>」の「<rel> の一部」ではなく、空白で区切った後ろ「dir/sub/api.md」が正本の根の下に在る
    (root / "dir" / "sub").mkdir(parents=True, exist_ok=True)
    (root / "dir" / "sub" / "api.md").write_text("x\n", encoding="utf-8")
    (refs / "全角\u3000空白").mkdir()
    claude_md.write_text("業務フローの形式検査: しない\n"
                         f"連携の照合先: 決済 A {rel}\n"
                         f"連携の照合先: 在庫 {refs / 'clone'}\n"
                         f"連携の照合先: 在庫の手順書 {refs / 'clone'}\n"
                         f"連携の照合先: 倉庫 {refs / '参照' / 'clone'}\n"
                         f"連携の照合先: 全角 {refs / '全角　空白'}\n"
                         f"連携の照合先: 家 ~/refs-1947-{tag}\n"
                         "連携の照合先: 無い /nonexistent-1947/x\n"
                         f"```\n連携の照合先: フェンス {refs}\n```\n", encoding="utf-8")
    link_ops = [c for c in call(["ops", "3"])[1].splitlines() if c.startswith("git -C")]
    o["連携: ops"] = [c.replace(str(refs), "<refs>").replace(str(home_ref), "<home_ref>") for c in link_ops]
    cwd_before = os.getcwd()
    os.chdir(root.parent)
    try:  # 相対の --project（`check 3 --project .` の形）でも絶対パスで出す
        o["連携: 相対の project"] = mod.link_directories(root.name) == mod.link_directories(root)
    finally:
        os.chdir(cwd_before)
    o["連携: check（git -C を allow しない）"] = check_with(safe)
    rc, out, _ = raw_settings()
    link_allow = [r for r in json.loads(out)["permissions"]["allow"] if r.startswith("Bash(git -C")]
    o["連携: settings の allow"] = [r.replace(str(refs), "<refs>").replace(str(home_ref), "<home_ref>") for r in link_allow]
    o["連携: settings を当てる"] = settings_check()
    # spec-review が tree.md の形のまま打つ素の文字列（実装の引用の関数で組まない）。空白を含むパスだけは単引用符で囲んだ形を打つ前提（docstring の「守らない」）
    typed = {"素": str(refs / "clone"), "日本語": str(refs / "参照" / "clone"), "全角の空白": str(refs / "全角　空白"), "~": str(home_ref),
             "空白（単引用符）": f"'{refs / 'ref dir' / 'sub'}'"}
    o["連携: spec-review の打つ形に当たる"] = {k: [any(mod.rule_matches(r, f"git -C {d} {tail}") for r in link_allow)
                                               for tail in ("rev-parse --show-toplevel", f"log -1 --format=%cd --date=short -- {d}")]
                                           for k, d in typed.items()}
    clone = str(refs / "clone")
    o["連携: --output の形に当たる"] = [r for r in link_allow for tail in (f"log --output={OUTPUT_TARGET}", f"log -1 --format=%cd --date=short --output={OUTPUT_TARGET}")
                                  if mod.rule_matches(r, f"git -C {clone} {tail}")]
    settings.write_text(json.dumps({"permissions": {"allow": ALLOW_ALL + [f"Bash(git -C {refs}/cl:*)", f"Bash(git -C {refs}/:*)"], "deny": deny_refused}}), encoding="utf-8")
    rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])
    o["連携: ディレクトリで終わらない規則には案を出さない"] = [("当たらない形" in l, "と書けば当たる" in l) for l in out.splitlines()
                                                 if "許可: `git -C" in l or ("git -C" in l and "→" in l)]
    claude_md.write_text("業務フローの形式検査: しない\n", encoding="utf-8")
    # 拒むべき操作の無いディレクトリの規則（spec-loop の外）には deny を勧めない（#1947）
    other = [("flag", "x", {"permissions": {"allow": ["Bash(python3 /opt/other/scripts/:*)"]}})]
    hinted = mod.prefix_hints(other, mod.check_permissions(other, ["python3 /opt/other/scripts/build-mock.py"]))
    o["前方一致: spec-loop の外のディレクトリ"] = [("当たらない形" in d, '"Bash(python3 /opt/other/scripts/*)" と書けば当たる' in f, "deny" in f) for _, _, d, f in hinted]

    # 当たらない形の前方一致の allow（#1947）。spec-loop の根の scripts/ を `:*` と ` *` で書いた試料と、空白を置かない形の陽性対照
    scripts_dir = f"python3 {mod.HERE}/"
    for name, rule in (("コロン", f"Bash({scripts_dir}:*)"), ("空白", f"Bash({scripts_dir} *)"), ("空白なし", f"Bash({scripts_dir}*)")):
        # gh pr merge は allow から外す——前方一致の allow の無い要対処の行（受入基準 6）
        settings.write_text(json.dumps({"permissions": {"allow": [rule] + ALLOW_ALL[1:-1], "deny": deny_refused}}), encoding="utf-8")
        rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])
        lines = out.splitlines()
        rows = [(lines[i], lines[i + 1] if i + 1 < len(lines) else "") for i, l in enumerate(lines) if l.startswith("[") and "許可: `python3 <scripts>/" in l]
        o["前方一致: " + name] = (rc, [(row.split("]")[0][1:], "は当たらない形" in row, f'"Bash(python3 <scripts>/*)" と書けば当たる' in nxt,
                                     "<scripts>/scaffold.py` にも当たるので、拒むべき操作の deny" in nxt)
                                    for row, nxt in rows],
                                [(lines[i].split("]")[0][1:], "当たらない形" in lines[i], "と書けば当たる" in (lines[i + 1] if i + 1 < len(lines) else ""))
                                 for i, l in enumerate(lines) if l.startswith("[") and ("許可: `git push`" in l or "許可: `gh pr merge`" in l)])
    settings.write_text("{}", encoding="utf-8")
    rc, out, _ = call(["check", "3", "--flag-settings", str(flag), "--managed-settings", str(managed)])
    o["止まりうる操作が照合先の行の無いことを言う"] = any(l.startswith("[人が見る] 止まりうる操作:") and "（在るパスの連携の照合先の行が無い）" in l for l in out.splitlines())
    o["止まりうる操作が照合先の git -C を言う"] = any(l.startswith("[人が見る] 止まりうる操作:") and "手順 3 の 1 の照合先" in l for l in out.splitlines())

    before = snapshot(ledger)
    listing = sorted(p.name for p in (base / tag).rglob("*"))
    call(["settings", "3"])
    o["settings: 書かない"] = snapshot(ledger) == before and sorted(p.name for p in (base / tag).rglob("*")) == listing
    made_allows.append(o["画面: ある・見つかる・settings の allow"])
    o["settings: 作った allow の数"] = len(made_allows)
    o["settings: --output の形に当たる allow"] = sorted({(form, rule) for allow in made_allows for rule in allow
                                                      for form in OUTPUT_FORMS if mod.rule_matches(rule, form)})

    # 壊れた台帳
    ledger.write_text("{壊れた", encoding="utf-8")
    o["壊れた台帳"] = tuple(call([c, "3"])[0] for c in ("lines", "ops", "check", "settings"))
    return o


def function_sources(path: Path) -> dict:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    return {n.name: ast.get_source_segment(source, n) for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in COPIED}


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="test-autopilot-check-")).resolve()
    saved_env = dict(os.environ)
    try:
        isolate_env(tmp / "home")
        # 本体はテンポラリの写しから読む（docstring の「screen-spec の項目」）
        shutil.copytree(SCRIPTS, tmp / "plugin" / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        mod = load_module(tmp / "plugin" / "scripts" / "autopilot-check.py", "apc")
        fake = tmp / "fake-screen-spec"
        (fake / ".claude-plugin").mkdir(parents=True)
        (fake / ".claude-plugin" / "plugin.json").write_text('{"name": "screen-spec"}', encoding="utf-8")
        (fake / "scripts").mkdir()
        (fake / "scripts" / "check-screens.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
        FAKE_SCREEN_SPEC.append(str(fake))
        lg = load_module(LEDGER, "apl")
        print("正しい本体")
        o = scenario(mod, lg, tmp, "correct")
        check("台帳が無い: lines・ops・check とも 4", o["台帳が無い"] == (4, 4, 4))
        check("版の形が違う（先頭の 0）: 2", o["版の形"] == (2, 2, 2))
        check("線が無い台帳: lines・ops・check とも 3、check は許可を点検しない、台帳を変えない",
              o["線が無い"] == (3, 3, 3) and o["線が無い check の項目"] == [] and o["線が無いとき台帳は同じ"])
        for name in ("そろった", "周 1", "周 9999", "上限 止まる"):
            check(f"線: {name} は 0", o["線: " + name] == (0, 0, True))
        for name in ("上限が欠け", "commit が欠け", "余りの項目", "綴り違いの項目", "上限が 止める", "commit が マージ",
                     "判断が要るが 暫定", "止まる地点が scaffold", "周 0", "周 05", "周 全角", "周 5 桁"):
            check(f"線: {name} は 3 で台帳を変えない", o["線: " + name] == (3, 3, True))
        check("lines の出力は 4 項目と出所", o["lines の出力"] == "上限 = 周 5 まで続ける\n判断が要る = 推奨を暫定で採る\ncommit = マージまで\n"
                                                    "止まる地点 = feasibility の後\n出所: テスト\n")
        sr = [f"python3 <scripts>/{n}" for n in mod.SPEC_REVIEW_SCRIPTS]
        fe = [f"python3 <scripts>/{n}" for n in mod.FEASIBILITY_SCRIPTS]
        pr = list(mod.PR_OPS)
        check("ops: しない は spec-loop のスクリプトだけ", o["ops: しない / spec-review を抜けたら"] == sr)
        check("ops: しない・feasibility の後 は feasibility のスクリプトも", o["ops: しない / feasibility の後"] == sr + fe)
        check("ops: PR で止まる は git と PR の作成（マージなし）", o["ops: PR で止まる / spec-review を抜けたら"] == sr + pr
              and "gh pr merge" not in o["ops: PR で止まる / spec-review を抜けたら"])
        check("ops: マージまで は gh pr merge も", o["ops: マージまで / feasibility の後"] == sr + fe + pr + ["gh pr merge"])
        check("ops: PR の操作は git switch・pull・add・commit・push と gh pr create",
              pr == ["git switch", "git pull", "git add", "git commit", "git push", "gh pr create"])
        n_ops = len(sr + fe + pr) + 1
        n_refused = len(REFUSED) + 1
        allowed = o["全部 allow"]
        check("全部 allow・拒む操作は deny（TLC を外す宣言あり・画面の表なし）: 0、全操作と拒む操作が良い、screen-spec・TLC と止まりうる操作が人が見る",
              allowed[0] == 0 and [s for s, _ in allowed[1]] == ["良い"] * (n_ops + n_refused + 1) + ["人が見る", "人が見る", "人が見る"]
              and allowed[1][-4] == ("良い", "マージ（defaultMode）")
              and allowed[1][-3][1] == SCREEN_LABEL and allowed[1][-2][1] == TLC_LABEL and allowed[1][-1][1] == "止まりうる操作")
        screen_line = f"python3 {Path(FAKE_SCREEN_SPEC[0]) / 'scripts' / 'check-screens.py'}"
        mock_line = f"python3 {Path(FAKE_SCREEN_SPEC[0]) / 'scripts' / 'build-mock.py'}"
        check("画面の表が無い: screen-spec の項目は人が見る（点検に足さない）",
              o["画面: 無い・check"][0] == 0 and (("人が見る", SCREEN_LABEL) in o["画面: 無い・check"][1])
              and not any("check-screens" in lab for _, lab in o["画面: 無い・check"][1]))
        check("画面の表があり screen-spec が見つかる: ops は spec-loop のスクリプトの後に check-screens.py と build-mock.py（#1097・#1953 の受入基準）",
              o["画面: ある・見つかる・ops"] == sr + fe + [screen_line, mock_line] + pr + ["gh pr merge"])
        found = o["画面: ある・見つかる・check"]
        check("画面の表があり screen-spec が見つかる: check-screens.py と build-mock.py の許可を点検し（良い）、screen-spec の項目は良い、0",
              found[0] == 0 and ("良い", f"許可: `{screen_line}`") in found[1] and ("良い", f"許可: `{mock_line}`") in found[1]
              and ("良い", SCREEN_LABEL) in found[1])
        check("画面の表があり screen-spec が見つかる: python3 を allow しなければ check-screens.py と build-mock.py が要対処（陽性対照）",
              o["画面: ある・見つかる・check（python3 を allow しない）"][0] == 1
              and ("要対処", f"許可: `{screen_line}`") in o["画面: ある・見つかる・check（python3 を allow しない）"][1]
              and ("要対処", f"許可: `{mock_line}`") in o["画面: ある・見つかる・check（python3 を allow しない）"][1])
        made = o["画面: ある・見つかる・settings の allow"]
        # spec-review の手順 6 が打つ形（`python3 <check-screens.py と同じディレクトリ>/build-mock.py docs --spec-loop <spec-loop の根>`）が allow に当たる（#1953）
        typed = f"{mock_line} docs --spec-loop {mod.HERE.parent}"
        check("画面の表があり screen-spec が見つかる: settings の allow に build-mock.py と check-screens.py があり、spec-review の打つ形が当たる（#1953 の受入基準）",
              f"Bash({mock_line}:*)" in made and f"Bash({screen_line}:*)" in made
              and any(mod.rule_matches(r, typed) for r in made if "build-mock" in r)
              and not any(mod.rule_matches(r, typed.replace("build-mock.py", "write-screens.py")) for r in made if "screen-spec" in r))
        check("画面の表があるのに screen-spec が見つからない: settings の allow に screen-spec のスクリプトを足さない",
              not any("build-mock" in r or "check-screens" in r for r in o["画面: ある・見つからない・settings の allow"]))
        check("画面の表があるのに screen-spec が見つからない: ops に足さず、check は screen-spec の項目が要対処で 1",
              o["画面: ある・見つからない・ops"] == sr + fe + pr + ["gh pr merge"]
              and o["画面: ある・見つからない・check"][0] == 1 and ("要対処", SCREEN_LABEL) in o["画面: ある・見つからない・check"][1])
        merge = o["merge を deny（allow もある）"]
        check("deny は allow より強い: 1、gh pr merge が要対処", merge[0] == 1 and ("要対処", "許可: `gh pr merge`") in merge[1])
        push = o["push を ask（allow もある）"]
        check("ask は allow より強い: 1、git push が要対処", push[0] == 1 and ("要対処", "許可: `git push`") in push[1])
        missing = o["allow に無い"]
        check("allow に無い git と PR は要対処: 1", missing[0] == 1
              and [s for s, lab in missing[1] if lab.startswith("許可: `g")] == ["要対処"] * (len(pr) + 1))
        broken = o["読めない層"]
        check("読めない層: 4、許可は判定できない（良いと言わない）", broken[0] == 4 and ("判定できない", "設定（local）") in broken[1]
              and all(s == "判定できない" for s, lab in broken[1] if lab.startswith("許可:")))
        check("読めない層と deny: 1（要対処が先）", o["読めない層と deny"][0] == 1)
        check("しない で python3 だけ allow: 0（使わない git・PR で要対処を作らない）", o["しない で python3 だけ allow"][0] == 0
              and not any(lab.startswith("許可: `g") for _, lab in o["しない で python3 だけ allow"][1]))

        def refused(key):
            rc, items = o["拒む: " + key] if not key.startswith("しない") else o[key]
            return rc, {lab[len("拒む: `"):-1].replace("<scripts>/", ""): st for st, lab in items if lab.startswith("拒む: ")}
        sc = "python3 scaffold.py"
        check("拒む: 点検する操作は git tag・git push --tags・gh issue create・scaffold（絶対パス）",
              list(refused("全部 deny（allow もある）")[1]) == [*REFUSED, sc])
        check("拒む: 全部 deny（allow もある）は 0 で 4 つとも良い（#1046 の受入基準 2）",
              refused("全部 deny（allow もある）") == (0, dict.fromkeys([*REFUSED, sc], "良い")))
        check("拒む: git tag を allow（他は deny）は 1 で git tag だけ要対処（#1046 の受入基準 1・陽性対照）",
              refused("git tag を allow（他は deny）") == (1, {"git tag": "要対処", "git push --tags": "良い", "gh issue create": "良い", sc: "良い"}))
        check("拒む: 全部 allow・deny なしは 1。git push:* が覆う push --tags と python3:* が覆う scaffold が要対処、残りは人が見る",
              refused("全部 allow・deny なし") == (1, {"git tag": "人が見る", "git push --tags": "要対処", "gh issue create": "人が見る", sc: "要対処"}))
        check("拒む: git を丸ごと allow（gh と scaffold は deny）は 1 で git tag と push --tags が要対処",
              refused("git を丸ごと allow") == (1, {"git tag": "要対処", "git push --tags": "要対処", "gh issue create": "良い", sc: "良い"}))
        check("拒む: allow と deny の両方なら deny が勝って 0", refused("git tag を allow と deny の両方")[0] == 0
              and refused("git tag を allow と deny の両方")[1]["git tag"] == "良い")
        check("拒む: ask（allow もある）は 0 で 4 つとも人が見る（許可されていない）",
              refused("ask") == (0, dict.fromkeys([*REFUSED, sc], "人が見る")))
        check("拒む: ask と deny は 0 で良い", refused("ask と deny") == (0, dict.fromkeys([*REFUSED, sc], "良い")))
        check("拒む: bypassPermissions・deny なしは 1 で 4 つとも要対処",
              refused("bypassPermissions・deny なし") == (1, dict.fromkeys([*REFUSED, sc], "要対処")))
        check("拒む: bypassPermissions・deny ありは 0 で良い", refused("bypassPermissions・deny あり") == (0, dict.fromkeys([*REFUSED, sc], "良い")))
        check("拒む: 読めない層と deny は良い（deny は読めない層に覆されない）",
              set(refused("読めない層と deny")[1].values()) == {"良い"} and refused("読めない層と deny")[0] == 4)
        check("拒む: 読めない層（deny なし）は判定できない（要対処とも良いとも言わない）",
              {lab: st for st, lab in o["読めない層"][1] if lab.startswith("拒む: ")} != {}
              and all(st == "判定できない" for st, lab in o["読めない層"][1] if lab.startswith("拒む: ")))
        check("拒む: allow に無い（python3 だけ allow）は git tag・push --tags・gh issue create が人が見る、scaffold が要対処",
              {lab: st for st, lab in o["allow に無い"][1] if lab.startswith("拒む: ")}
              == {"拒む: `git tag`": "人が見る", "拒む: `git push --tags`": "人が見る", "拒む: `gh issue create`": "人が見る",
                  "拒む: `python3 <scripts>/scaffold.py`": "要対処"})
        check("拒む: commit = しない でも点検する（python3 だけ allow・deny なしで scaffold が要対処、1）",
              refused("しない で python3 だけ allow（拒む操作の deny なし）") == (1, {"git tag": "人が見る", "git push --tags": "人が見る",
                                                                         "gh issue create": "人が見る", sc: "要対処"}))
        check("拒む: 良い以外の行に deny の案を出す（全部 allow・deny なしで 4 行）",
              o["拒む: deny の案"] == [f'→ {mod.DENY_LAYER} の permissions.deny に "Bash({c}:*)" を足す（足すのは利用者）'
                                    + (mod.GIT_TAG_LIST_NOTE if c == "git tag" else "")
                                    for c in (*REFUSED, "python3 <scripts>/scaffold.py")])
        check("拒む: deny の案が足す層（正本の .claude/settings.local.json）を名指し、利用者の層には足さないと言う（#1149 の受入基準 1）",
              len(o["拒む: deny の案"]) == 4 and all(".claude/settings.local.json" in l and "~/.claude/settings.json には足さない" in l
                                                   for l in o["拒む: deny の案"]))
        check("拒む: git tag の案だけが git tag --list も拒むと添え、手当てを言う（#1149 の受入基準 2。ほかの行には添えない）",
              [("git tag --list" in l and "git ls-remote --tags" in l) for l in o["拒む: deny の案"]] == [True, False, False, False])
        check("拒む: git tag --list は実際に Bash(git tag:*) に当たる（案の主張の根拠。陽性対照）",
              mod.rule_matches("Bash(git tag:*)", "git tag --list 'release-v*' <引数>"))
        check("拒む: git ls-remote --tags は Bash(git tag:*) に当たらない（手当ての形が止まらない。陰性対照）",
              not mod.rule_matches("Bash(git tag:*)", "git ls-remote --tags origin <引数>"))
        check("拒む: ops には拒む操作を出さない", o["拒む: ops に出ない"] == [])
        check("拒む: 周で使う git push は push --tags の deny に当たらない（全部 deny で git push は良い）",
              ("良い", "許可: `git push`") in o["拒む: 全部 deny（allow もある）"][1])
        check("--command で足した操作も点検する", o["--command つき"][0] == 1
              and ("要対処", "許可: `gh workflow run`") in o["--command つき"][1] and o["--command を足す"][0] == 0)
        check("lines・ops・check は台帳を書かない（線を書き直した台帳は変わる——陽性対照）", o["読むだけ"] and o["線の書き直しで台帳は変わる（陽性対照）"])
        check("壊れた台帳: lines・ops・check・settings とも 4", o["壊れた台帳"] == (4, 4, 4, 4))
        print("\nマージ（#1946）")
        mo = o["マージ（#1946）"]
        check("settings: マージまで は gh pr merge を allow に置き deny に置かない（受入基準 1）", mo["settings: マージまで"] == (True, False))
        for commit in ("しない", "PR で止まる"):
            check(f"settings: {commit} は gh pr merge を deny に置き allow に置かない（受入基準 1）", mo[f"settings: {commit}"] == (False, True))
        check("check: マージまで でない線はマージの項目を出さない（受入基準 3）", mo["check の項目: しない"] == [] and mo["check の項目: PR で止まる"] == [])
        check("check: マージまで で project の defaultMode が auto なら、マージの項目は人が見る（受入基準 3）",
              mo["check の項目: マージまで"] == [("人が見る", "マージ（defaultMode）")])
        rc, lines = mo["check: project の auto"]
        check("check: auto の項目は「マージまで を勧めない」と言い、終了コードは 0 のまま（受入基準 3）",
              rc == 0 and len(lines) == 1 and "defaultMode が auto（project）" in lines[0] and "`マージまで` を勧めない" in lines[0])
        rc, lines = mo["check: project の acceptEdits"]
        check("check: acceptEdits なら良い（陽性対照）", rc == 0 and len(lines) == 1 and lines[0].startswith("[良い] マージ（defaultMode）:") and "acceptEdits（project）" in lines[0])
        check("merge: 台帳が無くても打てて、起動口が作る settings では通る見込み（0。受入基準 4）", o["merge: 台帳が無い"] == 0)

        def verdict(key):
            rc, lines, same = mo["merge: " + key]
            return rc, next((l for l in lines if l.startswith("見込み:")), ""), lines, same
        rc, v, lines, _ = verdict("空")
        check("merge: 空の層では起動口の settings の allow で通る見込み（0）、分類器と --permission-mode を見ないと言う（受入基準 5）",
              rc == 0 and v.startswith("見込み: 通る") and "--permission-mode" in v and "[良い] 許可: `gh pr merge`: allow に当たる（Bash(gh pr merge:*)）" in lines)
        rc, v, lines, _ = verdict("台帳の commit が PR で止まる")
        check("merge: 台帳の commit が PR で止まる でも、起動口が マージまで で作る settings で見て通る見込み（0。受入基準 4。/code-review 1-2）",
              rc == 0 and v.startswith("見込み: 通る"))
        check("merge: このセッションの flag の層（gh pr merge の deny と auto）を読まない——空の層で 0（受入基準 4。/code-review 1-1）",
              mo["merge: 空"][0] == 0 and not any("session.json" in l for l in mo["merge: 空"][1]))
        rc, v, lines, _ = verdict("project の auto（起動口の settings が上書き）")
        check("merge: project の auto を起動口の settings の acceptEdits が上書きすると通る見込み（0）で、上書きを言う（受入基準 4）",
              rc == 0 and v.startswith("見込み: 通る")
              and any(l.startswith("[人が見る] マージ（defaultMode）: project の層の defaultMode auto を、flag の層の acceptEdits で上書きしている") for l in lines))
        for key in ("project の deny", "project の ask", "手書きの flag の deny（Issue の 3）"):
            rc, v, lines, _ = verdict(key)
            check(f"merge: {key} は通らない見込み（1）で、注記と推奨 PR で止まる の文を出す（受入基準 5）",
                  rc == 1 and v.startswith("見込み: 通らない") and any("推奨を `PR で止まる` にする" in l and "通らない見込み:" in l for l in lines))
        rc, v, lines, _ = verdict("手書きの flag の allow と project の auto（Issue の 1）")
        check("merge: 手書きの flag が allow しても、効く defaultMode が auto なら通らない見込み（1。受入基準 5）",
              rc == 1 and "defaultMode が auto（project）" in v and "[良い] 許可: `gh pr merge`: allow に当たる（Bash(gh pr merge:*)）" in lines)
        rc, v, lines, _ = verdict("手書きの flag の allow と acceptEdits・project の auto")
        check("merge: 手書きの flag の acceptEdits が project の auto を上書きすれば通る見込み（0。陽性対照）", rc == 0 and v.startswith("見込み: 通る"))
        rc, v, lines, _ = verdict("手書きの flag の null・project の auto")
        check("merge: flag の層の defaultMode が null でも、効く層は flag（perm_value と同じ）で、project の auto の上書きを言う（/code-review 1-6）",
              rc == 0 and any("project の層の defaultMode auto を、flag の層の null で上書きしている" in l for l in lines))
        rc, v, lines, _ = verdict("managed の auto")
        check("merge: managed の auto は起動口の settings でも上書きされず通らない見込み（1。受入基準 5）", rc == 1 and "defaultMode が auto（managed）" in v)
        check("merge: managed の auto の手当ては上書きを勧めず、線を下げることを言う（Verifier 2 の弱い点）",
              any("managed の層は外側のループの settings では上書きできない" in l for l in lines))
        rc, v, lines, _ = verdict("読めない層")
        check("merge: 読めない層があれば判定できない（4）で、通ると言わない（受入基準 5）", rc == 4 and v.startswith("見込み: 判定できない"))
        check("merge: 読めない層と deny は通らない見込み（1。要対処が先）", verdict("読めない層と deny")[0] == 1)
        check("merge: 台帳・設定・手書きの flag のファイルを書かない（受入基準 6）", all(r[2] for k, r in mo.items() if k.startswith("merge: ")))
        print("\n外側のループに渡す settings（#1944）")
        combos = o["settings: 24 通り"]
        check("settings: 線の 24 通りの組を全部当てた", len(combos) == 24)
        for key, (rc, items) in combos.items():
            check(f"settings: {' / '.join(key)} は check --flag-settings で 0、許可と拒む操作が全部良い",
                  rc == 0 and items and all(st == "良い" for st, _ in items)
                  and sum(lab.startswith("拒む:") for _, lab in items) == len(REFUSED) + 1)
        made = o["settings: 出力"]["permissions"]
        check("settings: deny は拒むべき操作（scaffold を含む）と壊す操作",
              made["deny"] == [f"Bash({c}:*)" for c in (*REFUSED, "python3 <scripts>/scaffold.py", *mod.EXTRA_DENY)])
        check("settings: allow は Bash でない道具・周で使う操作（ops の行の全部）・読むだけの操作の順",
              made["allow"] == list(mod.TOOL_RULES) + [f"Bash({c}:*)" for c in sr + fe + pr + ["gh pr merge"] + list(mod.READ_ONLY_OPS)]
              and made["defaultMode"] == "acceptEdits")
        check("settings: 外のファイルに書き込める形（git diff・log・show の --output。オプションを前に置いた形も）に当たる allow が無い"
              f"——作った allow {o['settings: 作った allow の数']} 本（線の 24 通り・検査器の呼び方あり・画面の表あり）（#1954）",
              o["settings: 作った allow の数"] == 27 and o["settings: --output の形に当たる allow"] == [])
        check("陽性対照: 直す前の allow（Bash(git diff:*)・log・show）は --output の形の全部に当たる（#1954）",
              all(any(mod.rule_matches(f"Bash(git {sub}:*)", form) for sub in ("diff", "log", "show")) for form in OUTPUT_FORMS))
        check("--output を deny に足す形では足りない: Bash(git diff --output*) は前に置いた形 git diff HEAD --output=… に当たらない"
              "（素の形には当たる——陽性対照）（#1954）",
              mod.rule_matches("Bash(git diff --output*)", OUTPUT_FORMS[0])
              and not mod.rule_matches("Bash(git diff --output*)", OUTPUT_FORMS[3]))
        repo, outside = tmp / "output-repo", tmp / "outside"
        build_repo(repo)
        (repo / "f").write_text("a\n", encoding="utf-8")
        git(repo, "add", "f")
        git(repo, "commit", "-q", "-m", "f")
        (repo / "f").write_text("a\nb\n", encoding="utf-8")
        outside.mkdir()
        wrote = {}
        for args in (["diff"], ["diff", "HEAD"], ["log"], ["show", "HEAD"]):
            target = outside / ("-".join(args) + ".txt")
            target.write_text("PRE\n", encoding="utf-8")
            subprocess.run(["git", *args, f"--output={target}"], cwd=repo, capture_output=True, text=True, check=False)
            wrote[" ".join(args)] = target.read_text(encoding="utf-8")
        check("前提の陽性対照: 一時リポジトリで git diff・git diff HEAD・git log・git show HEAD に --output=<外のファイル> を付けると、既にある外のファイルが書き換わる（#1954）",
              all(text != "PRE\n" and text.startswith(("diff --git", "commit ")) for text in wrote.values()))
        allow, (rc, items) = o["settings: 検査器の呼び方あり"]
        check("settings: 正本の CLAUDE.md の TLC・Alloy の呼び方を allow に足し、check も 0",
              any(r.endswith("fake-tlc:*)") for r in allow) and "Bash(java -jar alloy.jar exec:*)" in allow and rc == 0
              and ("良い", "許可: `java -jar alloy.jar exec`") in items)
        print("\n連携の照合先の git -C と、当たらない形の前方一致の allow（#1947）")
        q = shlex.quote("<refs>/ref dir/sub")
        expected_link = [f"git -C {d} {op}" for d in (q, "<refs>/clone", "<refs>/参照/clone", "<refs>/全角\u3000空白", "<home_ref>") for op in mod.LINK_GIT_OPS]
        check("連携: ops に照合先ごとの git -C の 2 つ（空白を含む名前とパス・ファイルは親・相対パス・同じディレクトリは 1 度・日本語のディレクトリは囲まない・~ は展開する・在らないパスとフェンスの中は足さない）",
              o["連携: ops"] == expected_link)
        check("連携: 相対の --project でも絶対パスと同じディレクトリを出す（/code-review 1-7）", o["連携: 相対の project"])
        rc, items = o["連携: check（git -C を allow しない）"]
        check("連携: git -C を allow しなければ check は 1 で 8 つとも要対処（#1947 の受入基準。陽性対照）",
              rc == 1 and [st for st, lab in items if lab.startswith("許可: `git -C")] == ["要対処"] * 10)
        check("連携: settings の allow に 10 個が入り、作った settings を当てると 0（許可と拒む操作が全部良い）",
              o["連携: settings の allow"] == [f"Bash({c}:*)" for c in expected_link]
              and o["連携: settings を当てる"][0] == 0 and all(st == "良い" for st, _ in o["連携: settings を当てる"][1]))
        check("連携: spec-review の打つ形（references/tree.md の 2・3）に作った allow が当たる", all(v == [True, True] for v in o["連携: spec-review の打つ形に当たる"].values())
              and len(o["連携: spec-review の打つ形に当たる"]) == 5)
        check("連携: git -C の行には、ディレクトリで終わらない規則（Bash(git -C <refs>/cl:*)）にも終わる規則（Bash(git -C <refs>/:*)）にも当たらない形とも案とも書かない（/code-review 1-3・2-1）",
              o["連携: ディレクトリで終わらない規則には案を出さない"] != [] and not any(a or b for a, b in o["連携: ディレクトリで終わらない規則には案を出さない"]))
        check("前方一致: spec-loop の外のディレクトリには当たらない形と案を書くが、拒むべき操作の deny は勧めない（/code-review 1-4）",
              o["前方一致: spec-loop の外のディレクトリ"] == [(True, True, False)])
        check("連携: 作った allow は git -C <D> log の --output の形に当たらない（#1954）", o["連携: --output の形に当たる"] == [])
        tree = (SCRIPTS.parent / "references" / "tree.md").read_text(encoding="utf-8")
        check("連携: LINK_GIT_OPS の形が references/tree.md の「連携の契約」の取り方の行と同じ（写しの突き合わせ）",
              all(f"`git -C <D> {op}" in tree for op in mod.LINK_GIT_OPS) and mod.LINK_KEY == "連携の照合先:" and "\n連携の照合先: <連携先の名前> <手元のパス>\n" in tree)
        check("連携の陽性対照: 1 文字変えた形は tree.md に無い", "`git -C <D> log -1 --format=%cd --date=short --x" not in tree)
        for name in ("コロン", "空白"):
            rc, rows, others = o["前方一致: " + name]
            check(f"前方一致: {name}の試料で、当たる allow のある git push と前方一致の allow の無い gh pr merge の行には書き足さない（受入基準 6。/code-review 1-5）",
                  others == [("良い", False, False), ("要対処", False, False)])
            check(f"前方一致: scripts/ を {name}で書いた allow は当たらず 1、どのスクリプトの行も当たらない形だと書き、空白を置かない形と scaffold の deny を案に出す（#1947 の受入基準）",
                  rc == 1 and rows and all(r == ("要対処", True, True, True) for r in rows) and len(rows) == len(mod.SPEC_REVIEW_SCRIPTS) + len(mod.FEASIBILITY_SCRIPTS))
        rc, rows, _ = o["前方一致: 空白なし"]
        check("前方一致の陽性対照: 案の形（空白を置かない Bash(python3 <scripts>/*)）ならスクリプトの行は全部良い（scaffold は deny が勝つ。終了コード 1 は外した gh pr merge の分）",
              rc == 1 and rows and all(r[0] == "良い" and not r[1] for r in rows))  # 1 は外した gh pr merge の分
        check("止まりうる操作が、点検していない照合先（手順 3 の 1）の git -C を言う", o["止まりうる操作が照合先の git -C を言う"])
        check("止まりうる操作が、連携の照合先の行が無いときに「点検した」と言わない（/code-review 2-6）", o["止まりうる操作が照合先の行の無いことを言う"])
        check("settings: 台帳もファイルも書かない（標準出力だけ）", o["settings: 書かない"])
        # #1945 との取り合わせ（Issue #1944 のコメント）: 正本のフォルダの置き場所を settings に書かない
        canon = re.compile(r"(?<![\w.-])(spec-review|scaffold|hooks|reviews|mock-review|design-review)/")
        check("settings: 正本のフォルダ（spec-review/・scaffold/・hooks/・reviews/・mock-review/ など）のパスを書かない",
              not canon.search(json.dumps(o["settings: 出力"], ensure_ascii=False)))
        check("陽性対照: 正本のフォルダを指す規則は当たる", bool(canon.search('"Bash(cat spec-review/v1.csv:*)"')))
        check("TLC の呼び方も周で使う操作: ops の最後に出て、allow しなければ要対処（#1944）",
              o["TLC: 呼び方が ops に出る"].endswith("fake-tlc")
              and o["TLC: 呼び方を allow しない"][0] == 1
              and any(st == "要対処" and lab.endswith("fake-tlc`") for st, lab in o["TLC: 呼び方を allow しない"][1]))
        def tlc_status(key):
            rc, items = o["TLC: " + key]
            return rc, [st for st, lab in items if lab == TLC_LABEL]
        check("TLC: 宣言なし・呼び方なし は 1 で要対処（単位を進める前に示す）", tlc_status("宣言なし・呼び方なし") == (1, ["要対処"]))
        check("TLC: CLAUDE.md が無い は 1 で要対処", tlc_status("CLAUDE.md が無い") == (1, ["要対処"]))
        check("TLC: 宣言なし・通らない呼び方 は 1 で要対処", tlc_status("宣言なし・通らない呼び方") == (1, ["要対処"]))
        check("TLC: 宣言なし・通る呼び方 は 0 で良い（陽性対照）", tlc_status("宣言なし・通る呼び方") == (0, ["良い"]))
        check("TLC: 宣言あり・呼び方なし は 0 で人が見る（要対処にしない）", tlc_status("宣言あり・呼び方なし") == (0, ["人が見る"]))
        check("TLC: 同じ宣言が 2 行 は 4 で判定できない", tlc_status("同じ宣言が 2 行") == (4, ["判定できない"]))

        print("\n写しは dev-loop の check-unattended-env.py と同じ")
        mine, theirs = function_sources(SCRIPT), function_sources(ORIGINAL)
        for name in COPIED:
            check(f"{name} が両方に在って同じ", name in mine and mine.get(name) == theirs.get(name))
        listed = re.findall(r"`([A-Za-z_]+)`", SCRIPT.read_text(encoding="utf-8").split("## 写し")[1].split("は、dev-loop の")[0])
        check(f"docstring の「写し」の一覧 {listed} と COPIED が同じ", tuple(listed) == COPIED)
        altered = dict(mine, rule_matches=mine["rule_matches"].replace('":*"', '":**"'))
        check("陽性対照: 1 か所変えた写しは「違う」と出る", altered["rule_matches"] != theirs["rule_matches"])
        original = load_module(ORIGINAL, "cue")
        for name in COPIED_CONSTANTS:
            check(f"定数 {name} が同じ", getattr(mod, name) == getattr(original, name))

        print("\n線の一覧・終了コード・スクリプトの名前が、docstring・スキル・実物と一致する")
        source = SCRIPT.read_text(encoding="utf-8")
        table = source.split("## 線（`lines`）")[1].split("## ")[0]
        documented = {m.group(1): tuple(re.findall(r"`([^`]+)`", m.group(2)))
                      for m in re.finditer(r"^\| `([^`]+)` \| (.+) \|$", table, re.M)}
        check(f"docstring の線の表 {documented} と LINES", documented == mod.LINES)
        skill = SKILL.read_text(encoding="utf-8")
        for item, values in mod.LINES.items():
            check(f"スキルに線 {item} の値がすべて書かれている", f"`{item}`" in skill and all(f"`{v}`" in skill for v in values))
        exits = source.split("## 終了コード")[1].split("## ")[0]
        documented_codes = {int(m) for m in re.findall(r"^\| (\d+) \|", exits, re.M)}
        defined = {mod.EXIT_OK, mod.EXIT_ACTION, mod.EXIT_USAGE, mod.EXIT_LINES, mod.EXIT_UNKNOWN}
        check(f"終了コードの表 {sorted(documented_codes)} と定数 {sorted(defined)}", documented_codes == defined)
        for name in mod.SPEC_REVIEW_SCRIPTS + mod.FEASIBILITY_SCRIPTS + ("scaffold.py",):
            check(f"点検するスクリプトが実在する: {name}", (SCRIPTS / name).is_file())
        check(f"本体の拒む操作 {mod.REFUSED_OPS} とテストの REFUSED が同じ", mod.REFUSED_OPS == REFUSED)
        print("\n点検の一覧の網羅——本文と判定役の定義が名指すスクリプト（#1944）")
        # 本文が名指しても周の中では走らせないもの（理由つきで名指して外す。黙って外さない）
        outside = {"autopilot-loop.py": "外側のループ——利用者が端末から起こす（autopilot の SKILL.md の 5）",
                   "autopilot-start.py": "外側のループの起動口——利用者が端末から起こす（同じ）",
                   "check-signoff.py": "サインオフの前の照合——autopilot はサインオフをしない（signoff-tags.md）",
                   "design-gate.py": "サインオフの前の確かめと req-loop——autopilot の周では打たない（signoff-tags.md）",
                   "green-list.py": "製品のリポジトリの CI が打つ（tree.md）",
                   "check-frozen.py": "正本の CI が打つ（versions.md）",
                   "check-case-reuse.py": "正本の CI が打つ（spec-exit.md の「テストケースの番号を使い回さない」。PR の基準を渡す）",
                   "merge-qa.py": "マージが衝突したとき・ドライバとして利用者の clone が打つ（qa-csv.md の「並行して書くとき」）",
                   "init-mkdocs.py": "正本の初期設定で利用者が打つ（tree.md）",
                   # ほかのプラグインのスクリプト（#1953）
                   "launch-with-long-token.sh": "dev-loop の長期トークンの起動口——外側のループの起動口が使い、利用者が端末から起こす（autopilot の SKILL.md の 5）"}
        plugin = SCRIPTS.parent
        # ほかのプラグインのスクリプト（名前 → 在処）。spec-review が screen-spec のスクリプトを直に打つ（#1953）
        others = {}
        for path in sorted(plugin.parent.glob("*/scripts/*")) + sorted(plugin.parent.glob("*/skills/*/scripts/*")):
            if path.suffix in (".py", ".mjs", ".sh") and plugin not in path.parents:
                others.setdefault(path.name, path)
        screen_spec_scripts = {p.name for p in (plugin.parent / "screen-spec" / "scripts").iterdir()}
        check(f"網羅: 本体の SCREEN_SPEC_SCRIPTS {mod.SCREEN_SPEC_SCRIPTS} は screen-spec の scripts/ に実在する",
              set(mod.SCREEN_SPEC_SCRIPTS) <= screen_spec_scripts and "build-mock.py" in mod.SCREEN_SPEC_SCRIPTS)
        own = {p.name for p in SCRIPTS.iterdir() if p.suffix in (".py", ".mjs", ".sh")}
        check("網羅: ほかのプラグインのスクリプトを 1 本以上見つけ、spec-loop と同じ名前のものは無い（名前で在処を決められる）",
              len(others) > 0 and not set(others) & own)
        checked = set(mod.SPEC_REVIEW_SCRIPTS) | set(mod.FEASIBILITY_SCRIPTS) | {"scaffold.py"} | set(mod.SCREEN_SPEC_SCRIPTS) | set(outside)
        check("網羅: 外す名前は実在し、周の中の一覧と重ならない",
              all((SCRIPTS / n).is_file() or n in others for n in outside)
              and not set(outside) & (set(mod.SPEC_REVIEW_SCRIPTS) | set(mod.FEASIBILITY_SCRIPTS) | set(mod.SCREEN_SPEC_SCRIPTS)))
        known = own | set(others)
        sources = [plugin / "skills" / n / "SKILL.md" for n in ("spec-review", "feasibility", "autopilot")]
        sources += sorted(p for d in ("references", "prompts") for p in (plugin / "skills" / "spec-review" / d).glob("*.md"))
        sources += sorted((plugin / "agents").glob("*.md"))

        def named(text):
            return set(re.findall(r"([A-Za-z0-9_-]+\.(?:py|mjs|sh))", text)) & known

        def commanded(text):
            """`python3 … scripts/<名前>.py` の形で打たせるスクリプト（references/ の散文の言及は数えない）。"""
            return set(re.findall(r"python3 [^`\n]*?scripts/([a-z0-9-]+\.py)", text)) & known
        check("網羅: 照らす本文が 3 本と段のファイル・渡し文が 12 本以上と判定役の定義が 4 本以上ある", len(sources) >= 19 and all(p.is_file() for p in sources))
        for path in sources:
            leak = sorted(named(path.read_text(encoding="utf-8")) - checked)
            check(f"網羅: {path.relative_to(plugin)} が名指すスクリプトは全部点検の一覧にある {leak}", leak == [])
        refs = sorted({m for p in sources for m in re.findall(r"references/([a-z0-9-]+\.md)", p.read_text(encoding="utf-8"))
                       if (plugin / "references" / m).is_file()})
        check(f"網羅: 本文と判定役が指す references/ を {len(refs)} 本照らす（spec-exit.md を含む）", "spec-exit.md" in refs and len(refs) >= 10)
        for name in refs:
            leak = sorted(commanded((plugin / "references" / name).read_text(encoding="utf-8")) - checked)
            check(f"網羅: references/{name} が打たせるスクリプトは全部点検の一覧にある {leak}", leak == [])
        check("網羅の陽性対照: references/ の打たせる行は数え、散文の言及は数えない",
              commanded("python3 <spec-loop の base ディレクトリ>/scripts/rework-report.py a.csv") == {"rework-report.py"}
              and commanded("`rework-report.py` が数える") == set())
        check("網羅の陽性対照: 一覧に無いスクリプト（rework-report.py）を名指す文は漏れとして出る",
              named("同梱の `rework-report.py` を呼ぶ") - checked == {"rework-report.py"})
        review = (plugin / "skills" / "spec-review" / "references" / "stage-exit.md").read_text(encoding="utf-8")
        check("網羅の陽性対照: build-mock.py を一覧から外すと、spec-review の本文が漏れとして出る（#1953 の型）",
              "build-mock.py" in named(review) - (checked - {"build-mock.py"}))
        check("網羅の陽性対照: ほかのプラグインの打たせる行も数える",
              commanded("python3 <screen-spec の根>/scripts/build-mock.py docs") == {"build-mock.py"})
        for name in (*REFUSED, "scaffold"):
            check(f"スキルの「権限の点検」に拒む操作 {name} が書かれている", f"`{name}`" in skill.split("### 権限の点検")[1].split("## ")[0])

        print("\n変異テスト（壊したのに観測がそろったままなら失格）")
        for i, (name, pairs) in enumerate(MUTATIONS.items()):
            mutated = source
            missing = [n for n, _ in pairs if n not in mutated]
            if missing:
                check(f"変異を当てる先がある: {name}: {missing}", False)
                continue
            for needle, replacement in pairs:
                mutated = mutated.replace(needle, replacement)
            d = tmp / f"mut-{i}"
            # scripts/ を丸ごと写す（screen-gate.py とその読み込む先も要る。#1097）——正しい本体と同じく、隣に screen-spec は無い
            shutil.copytree(SCRIPTS, d / "plugin" / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
            broken = d / "plugin" / "scripts" / "autopilot-check.py"
            broken.write_text(mutated, encoding="utf-8")
            # **読み込めない変異は「殺せた」ではなく「当てられなかった」**
            try:
                mutant = load_module(broken, "mut")
            except Exception as exc:
                check(f"変異を読み込める（当てられなかった）: {name}: {type(exc).__name__}", False)
                continue
            try:
                got = scenario(mutant, lg, d, "s")
            except Exception:
                check(f"変異を殺せる: {name}", True)
                continue
            check(f"変異を殺せる: {name}", got != o)

        print("\n「守る」の行数と変異の数が 1 対 1 か（手で数えない）")
        body = source.split("守る:")[1].split("守らない:")[0]
        promises = [line for line in body.splitlines() if line.startswith("- ")]
        check(f"本体の「守る」{len(promises)} 行に対して変異が {len(MUTATIONS)} 件", len(promises) == len(MUTATIONS))

        print("\n実環境を対象にしない歯止め")
        try:
            assert_not_real_repo(REAL_REPO)
        except AssertionError:
            check("実リポジトリを対象にすると落ちる", True)
        else:
            check("実リポジトリを対象にすると落ちる", False)
    finally:
        os.environ.clear()
        os.environ.update(saved_env)
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("autopilot の線と権限の点検のテスト: すべて合格")
    return 0


if __name__ == "__main__":
    sys.exit(main())
