#!/usr/bin/env python3
"""`check-design-review.py`（design-system のレビューの記録の検査と抜ける条件。#1621）と、`check-design-system.py` が指摘の表の候補を出す部分の回帰テスト。

    python3 scripts/test-check-design-review.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/check-design-review.py` と `check-design-system.py`）。spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/design-system/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べて走らせる
（試料の正本は `scripts/test-check-design-system.py` の `base()` を読み込む——写さない）。

見るもの:

1. **記録の形（`check`）**——`references/review.md` の「レビューの記録」の列と値ごとに、1 つずつ崩した記録で違反（1）。正しい記録・指摘の表が無い記録で 0。実行の記録が無ければ 2。
2. **抜ける条件（`exit`）**——「レビューを抜ける条件」の 4 つを 1 つずつ崩して 3（理由の行つき）。全部満たして 0（`暫定反映` も 0、前の回の `確かめられない` は止めない——陽性対照）。
   記録の形の違反は 1、無い版の名指しは 2、spec-loop が見つからなければ 4。満たさない条件は全部出す。
3. **検査が指摘の表の候補を出す**——`check-design-system.py` が、`Q&A` の空いた候補の行を起票する表つきで `起票の候補: ` に出し（終了コードは変えない）、番号のある行を Q&A 表に照らす
   （無ければ違反・反映していなければ警告）。退けた行・作業中でない版の表・見出しの違う表からは出さない。spec-loop の本物の関門（`design-gate.py`）がその行を写す（req-loop が読む経路）。
4. **ファイルを書かない**——どの試料でも、実行の前後で一時ディレクトリの全部（正本・記録・プラグインの写し）のバイトが変わらない（`__pycache__` も書かない）。`python3 -I` で走らせる。
5. **本体の定数が `references/review.md` の原本と一致し、判定役の名前が `agents/` の定義と、レビューのスキルの `subagent_type` と一致する**——崩すと落ちることも見る。
   判定役の定義は `tools:` が `Read, Grep, Glob, Bash` だけで `model:` を持たない。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP` を外す。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "design-system"
TARGET = "check-design-review.py"
CHECKER = "check-design-system.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = _load("test_check_design_system_for_review", REAL_REPO / "scripts" / "test-check-design-system.py")

RUN_HEAD = "回,日付,機械の検査,判定役\n"
FIND_HEAD = "回,判定役,確かめたか,振り分け,指摘,根拠,案,Q&A\n"
ALL = "state-checker、accessibility-checker、rule-checker"
RUN1 = f"1,2026-11-30,0,{ALL}\n"
GOOD_RUNS = RUN_HEAD + RUN1
SHARED_DONE = "1,state-checker,確かめた,共有の Q&A 表の候補,エラーの状態が無い,requirements/design/data/components.csv CMP-001 目的,エラーを足すか（A: 足す / B: 足さない。推奨 A——入力を受ける）,Q-001\n"
SHARED_NEW = "1,state-checker,確かめた,共有の Q&A 表の候補,エラーの状態が無い,requirements/design/data/components.csv CMP-001 目的,エラーを足すか（推奨 A）,\n"
INTERNAL_NEW = "1,accessibility-checker,確かめた,内部の Q&A 表の候補,描き方の都合,kit,CSS の名前の付け方（推奨 A）,\n"
REJECT = "1,rule-checker,確かめた,退ける,規則と合わない,requirements/design/data/rules.csv RUL-001,機械の検査がもう見ている,\n"
UNCONFIRMED = "1,rule-checker,確かめられない,-,照合先が無い,照合先を渡されなかった,-,\n"
GOOD_FINDINGS = FIND_HEAD + SHARED_DONE + REJECT
# 案のセルが 4 行にまたがる行（見出しが 1 行目、この行が 2〜5 行目、次の行は 6 行目から）
MULTILINE = '1,rule-checker,確かめた,退ける,規則と合わない,requirements/design/data/rules.csv RUL-001,"機械の検査が\nもう\n見ている\n理由",\n'


def qa_state(state: str, number: str = "Q-001") -> str:
    rows = T.base()[T.QA].splitlines(keepends=True)
    return "".join(r.replace(",反映済み,", f",{state},") if r.startswith(number + ",") else r for r in rows)


# (名前, 正本の上書き, 実行の記録, 指摘の表, 引数, 期待する終了コード, 出力に在るべき文字列, 出力に無いべき文字列)
# 引数の先頭が `check`・`exit` なら check-design-review.py、`checker` なら check-design-system.py、`gate` なら spec-loop の design-gate.py。
CASES = [
    # ---- check: 記録の形
    ("形が正しい: check 0", {}, GOOD_RUNS, GOOD_FINDINGS, ["check"], 0, ["記録の形の違反 0 件（実行の記録 1 回・指摘 2 件）"], ["違反:"]),
    ("指摘の表が無い: check 0", {}, GOOD_RUNS, None, ["check"], 0, ["指摘 0 件"], []),
    ("実行の記録が無い: check 2", {}, None, GOOD_FINDINGS, ["check"], 2, ["実行の記録が無い"], []),
    ("実行の記録の見出し: 1", {}, "回,日にち,機械の検査,判定役\n" + RUN1, None, ["check"], 1, ["見出し行が決まり"], []),
    ("実行の記録の列の数: 1", {}, GOOD_RUNS + "2,2026-11-30,0\n", None, ["check"], 1, ["列の数（3）"], []),
    ("回が連番でない: 1", {}, RUN_HEAD + f"2,2026-11-30,0,{ALL}\n", None, ["check"], 1, ["1 から 1 ずつ"], []),
    ("回の先頭に 0: 1", {}, RUN_HEAD + f"01,2026-11-30,0,{ALL}\n", None, ["check"], 1, ["1 から 1 ずつ"], []),
    ("在らない日付: 1", {}, RUN_HEAD + f"1,2026-02-30,0,{ALL}\n", None, ["check"], 1, ["在る日の YYYY-MM-DD"], []),
    ("機械の検査の値: 1", {}, RUN_HEAD + f"1,2026-11-30,5,{ALL}\n", None, ["check"], 1, ["機械の検査 '5'"], []),
    ("知らない判定役（実行の記録）: 1", {}, RUN_HEAD + "1,2026-11-30,0,red-team\n", None, ["check"], 1, ["判定役 'red-team'"], []),
    ("判定役を 2 度: 1", {}, RUN_HEAD + "1,2026-11-30,0,state-checker、state-checker\n", None, ["check"], 1, ["2 度書いている"], []),
    ("判定役が空: 1", {}, RUN_HEAD + "1,2026-11-30,0,\n", None, ["check"], 1, ["判定役が空"], []),
    ("指摘の表の見出し: 1", {}, GOOD_RUNS, "回,判定役,確かめたか,振り分け,指摘,根拠,質問,Q&A\n" + REJECT, ["check"], 1, ["見出し行が決まり"], []),
    ("指摘の表の列の数: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.rstrip("\n") + ",余り\n", ["check"], 1, ["列の数（9）"], []),
    ("回が実行の記録に無い: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("1,rule", "2,rule", 1), ["check"], 1, ["回 '2' が実行の記録"], []),
    ("知らない判定役（指摘の表）: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("rule-checker", "domain-checker"), ["check"], 1, ["判定役 'domain-checker'"], []),
    ("その回に並ばない判定役: 1", {}, RUN_HEAD + "1,2026-11-30,0,state-checker\n", FIND_HEAD + REJECT, ["check"], 1, ["その回の実行の記録の判定役に並んでいない"], []),
    ("確かめたかの値: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("確かめた,", "見た,"), ["check"], 1, ["確かめたか '見た'"], []),
    ("振り分けの値: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("退ける", "仕様を直す"), ["check"], 1, ["振り分け '仕様を直す'"], []),
    ("確かめたのに -: 1", {}, GOOD_RUNS, FIND_HEAD + UNCONFIRMED.replace("確かめられない", "確かめた"), ["check"], 1, ["振り分けの - は"], []),
    ("確かめられないのに退ける: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("確かめた,", "確かめられない,"), ["check"], 1, ["振り分けの - は"], []),
    ("指摘が空: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("規則と合わない", ""), ["check"], 1, ["指摘が空"], []),
    ("根拠が空: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("requirements/design/data/rules.csv RUL-001", ""), ["check"], 1, ["根拠が空"], []),
    ("案が空: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("機械の検査がもう見ている", ""), ["check"], 1, ["案が空"], []),
    ("- の行の案が - でない: 1", {}, GOOD_RUNS, FIND_HEAD + UNCONFIRMED.replace(",-,\n", ",あとで,\n"), ["check"], 1, ["行の案は -"], []),
    ("退けるの案が -: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("機械の検査がもう見ている", "-"), ["check"], 1, ["退ける の行の案に -"], []),
    ("退けた行に Q&A: 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("もう見ている,", "もう見ている,Q-001"), ["check"], 1, ["候補の行にだけ書く"], []),
    ("共有の候補に D-: 1", {}, GOOD_RUNS, FIND_HEAD + SHARED_DONE.replace(",Q-001", ",D-001"), ["check"], 1, ["共有の Q&A 表の番号の形"], []),
    ("内部の候補に Q-: 1", {}, GOOD_RUNS, FIND_HEAD + INTERNAL_NEW.replace(",\n", ",Q-001\n"), ["check"], 1, ["内部の Q&A 表の番号の形"], []),
    ("作業中の版（v2）の記録を見る: check 2", {"v2/requirements/design/principles.md": "# ACME の原則\n\n主ボタンは 1 つ（Q-001）\n"},
     None, None, ["check"], 2, ["v2.csv: 実行の記録が無い"], []),
    ("セルの中の改行で行番号がずれない: check 1", {}, GOOD_RUNS, FIND_HEAD + MULTILINE + REJECT.replace("退ける", "仕様を直す"), ["check"], 1,
     ["v1-findings.csv:6: 振り分け '仕様を直す'"], ["v1-findings.csv:3"]),
    ("空行を飛ばす: check 0", {}, GOOD_RUNS + "\n", FIND_HEAD + REJECT + "\n" + SHARED_DONE, ["check"], 0, ["実行の記録 1 回・指摘 2 件"], ["違反:"]),
    # ---- exit: 抜ける条件
    ("全部満たす: exit 0", {}, GOOD_RUNS, GOOD_FINDINGS, ["exit"], 0, ["レビューを抜けた"], ["抜けていない"]),
    ("暫定反映も反映: exit 0", {"QA": qa_state("暫定反映")}, GOOD_RUNS, GOOD_FINDINGS, ["exit"], 0, ["レビューを抜けた"], []),
    ("前の回の確かめられないは止めない: exit 0", {}, GOOD_RUNS + f"2,2026-12-01,0,{ALL}\n", FIND_HEAD + UNCONFIRMED + SHARED_DONE, ["exit"], 0, ["レビューを抜けた"], []),
    ("まだ回していない: exit 3", {}, None, None, ["exit"], 3, ["まだ回していない"], []),
    ("機械の検査が 3: exit 3", {"PRO": "# ACME の原則\n\n主ボタンの数は未定（Q-002）\n"}, GOOD_RUNS, GOOD_FINDINGS, ["exit"], 3, ["機械の検査が 3", "機械の検査| 未決定"], []),
    ("機械の検査が 1: exit 3", {"RUL": None}, GOOD_RUNS, GOOD_FINDINGS, ["exit"], 3, ["機械の検査が 1", "Q&A Q-001 を Q&A 表に照らしていない"], []),
    ("デザインの表が無い: exit 3", {"TOK": None, "CMP": None, "CS": None, "PAT": None, "RUL": None}, GOOD_RUNS, None, ["exit"], 3, ["デザインの表が無い"], []),
    ("最後の回に判定役が欠ける: exit 3", {}, GOOD_RUNS + "2,2026-12-01,0,state-checker、rule-checker\n", GOOD_FINDINGS, ["exit"], 3, ["報告を返していない判定役がいる: accessibility-checker"], []),
    ("最後の回に確かめられない: exit 3", {}, GOOD_RUNS, FIND_HEAD + UNCONFIRMED, ["exit"], 3, ["確かめられていない"], []),
    ("候補をまだ起票していない: exit 3", {}, GOOD_RUNS, FIND_HEAD + SHARED_NEW, ["exit"], 3, ["まだ起票していない"], []),
    ("候補の番号が Q&A 表に無い: exit 3", {}, GOOD_RUNS, FIND_HEAD + SHARED_DONE.replace(",Q-001", ",Q-009"), ["exit"], 3, ["Q&A Q-009 が重ねた Q&A 表に無い"], []),
    ("候補をまだ反映していない: exit 3", {}, GOOD_RUNS, FIND_HEAD + SHARED_DONE.replace(",Q-001", ",Q-002"), ["exit"], 3, ["Q&A Q-002 はまだ反映していない"], []),
    ("満たさない条件を全部出す: exit 3", {}, GOOD_RUNS + "2,2026-12-01,0,state-checker\n", FIND_HEAD + SHARED_NEW,
     ["exit"], 3, ["まだ起票していない", "報告を返していない判定役がいる", "満たさない条件 2 件"], []),
    ("記録の形の違反: exit 1", {}, GOOD_RUNS, FIND_HEAD + REJECT.replace("退ける", "仕様を直す"), ["exit"], 1, ["振り分け '仕様を直す'"], ["レビューを抜けた"]),
    ("無い版の名指し: exit 2", {}, GOOD_RUNS, GOOD_FINDINGS, ["exit", "--version", "3"], 2, ["版 v3 が無い"], []),
    ("spec-loop でないものを名指す: exit 4", {}, GOOD_RUNS, GOOD_FINDINGS, ["exit", "--spec-loop", "{tmp}"], 4, ["spec-loop のプラグインの根でない"], []),
    # ---- check-design-system.py の指摘の表の候補
    ("検査が共有の候補を出す: 0", {}, GOOD_RUNS, FIND_HEAD + SHARED_NEW, ["checker"], 0,
     ["起票の候補: design-review/v1-findings.csv:2（state-checker の指摘）: 共有の Q&A 表（shared/qa.csv）に起票し、起票した番号をこの行の Q&A の列に書く——エラーを足すか（推奨 A）"], []),
    ("検査が内部の候補を出す: 0", {}, GOOD_RUNS, FIND_HEAD + INTERNAL_NEW, ["checker"], 0, ["内部の Q&A 表（spec/qa-dev.csv）に起票し"], []),
    ("検査が退けた行と起票済みの行を出さない: 0", {}, GOOD_RUNS, GOOD_FINDINGS, ["checker"], 0, ["起票の候補 0 件"], ["design-review"]),
    ("検査が無い番号を違反にする: 1", {}, GOOD_RUNS, FIND_HEAD + SHARED_DONE.replace(",Q-001", ",Q-009"), ["checker"], 1,
     ["違反: design-review/v1-findings.csv:2（state-checker の指摘）: Q&A Q-009 が Q&A 表に無い"], []),
    ("検査が反映していない番号を警告にする: 0", {}, GOOD_RUNS, FIND_HEAD + SHARED_DONE.replace(",Q-001", ",Q-003"), ["checker"], 0, ["警告: design-review/v1-findings.csv:2", "反映していない"], []),
    ("検査が未回答の番号を警告にする: 0", {}, GOOD_RUNS, FIND_HEAD + SHARED_DONE.replace(",Q-001", ",Q-002"), ["checker"], 0,
     ["警告: design-review/v1-findings.csv:2（state-checker の指摘）: Q&A Q-002 はまだ反映していない（状態 確認中"], []),
    ("検査が見出しの違う表を警告にして飛ばす: 0", {}, GOOD_RUNS, "回,判定役,確かめたか,振り分け,指摘,根拠,質問,Q&A\n" + SHARED_NEW, ["checker"], 0,
     ["見出し行が決まり", "起票の候補 0 件"], []),
    ("検査が作業中でない版の表を見ない: 0", {"v2/requirements/design/principles.md": "# ACME の原則\n\n主ボタンは 1 つ（Q-001）\n"},
     GOOD_RUNS, FIND_HEAD + SHARED_NEW, ["checker"], 0, ["起票の候補 0 件"], ["design-review"]),
    ("検査の候補の行番号がセルの中の改行でずれない: 0", {}, GOOD_RUNS, FIND_HEAD + MULTILINE + SHARED_NEW, ["checker"], 0,
     ["起票の候補: design-review/v1-findings.csv:6（state-checker の指摘）"], ["v1-findings.csv:3"]),
    ("検査が空行を飛ばす: 0", {}, GOOD_RUNS, FIND_HEAD + REJECT + "\n" + SHARED_NEW, ["checker"], 0,
     ["起票の候補: design-review/v1-findings.csv:4（state-checker の指摘）"], ["列の数が見出しと違う"]),
    ("関門が候補の行を写す: 0", {}, GOOD_RUNS, FIND_HEAD + SHARED_NEW, ["gate"], 0,
     ["design-system: 起票の候補: design-review/v1-findings.csv:2（state-checker の指摘）"], []),
]
CASE_NAMES = [c[0] for c in CASES]
assert len(set(CASE_NAMES)) == len(CASE_NAMES)


def case_insensitive_fs(where: Path) -> bool:
    probe = where / "case-probe-a"
    probe.write_text("", encoding="utf-8")
    try:
        return (where / "case-probe-A").exists()
    finally:
        probe.unlink()


def index_spelling(scripts: dict[str, str] | None = None) -> tuple[bool | None, str]:
    """git の index では `v2/`、ディスクの上では `V2/` の正本で、`exit` が作業中の版を v2 と決める（v2 の記録が無いので 3）。
    大文字小文字を区別する FS では、この形を作れないので走らせない（None）。"""
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        if not case_insensitive_fs(tmp):
            return None, "大文字小文字を区別する FS なので、index の綴りの試料は走らせていない"
        plugins = T.stage(tmp)
        for script, text in (scripts or {}).items():
            (plugins / "design-system" / "scripts" / script).write_text(text, encoding="utf-8")
        canon = T.write_canon(tmp, T.base(**{"v2/requirements/design/principles.md": "# ACME の原則\n\n主ボタンは 1 つ（Q-001）\n"}))
        review = tmp / "repo" / "design-review"
        review.mkdir()
        (review / "v1.csv").write_text(GOOD_RUNS, encoding="utf-8")
        (review / "v1-findings.csv").write_text(GOOD_FINDINGS, encoding="utf-8")
        env = {**T.clean_env(tmp), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
        for command in (["git", "init", "-q"], ["git", "add", "-A"]):
            subprocess.run(command, cwd=tmp / "repo", env=env, check=True, capture_output=True)
        (canon / "v2").rename(canon / "v2-tmp")
        (canon / "v2-tmp").rename(canon / "V2")
        proc = subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), "exit", str(canon)],
                              capture_output=True, text=True, env=env, timeout=120)
        out = proc.stdout + proc.stderr
        if proc.returncode != 3 or "v2.csv" not in out:
            return False, f"index の綴り（ディスクの上は V2）: 終了コード {proc.returncode}（期待 3・v2 の記録が無い）\n{out[-800:]}"
        return True, "index の綴り"


def run_case(case: tuple, scripts: dict[str, str] | None = None) -> tuple[bool, str]:
    name, over, runs, findings, args, code, present, absent = case
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = T.stage(tmp)
        for script, text in (scripts or {}).items():
            (plugins / "design-system" / "scripts" / script).write_text(text, encoding="utf-8")
        canon = T.write_canon(tmp, T.base(**over))
        review = tmp / "repo" / "design-review"
        review.mkdir()
        if runs is not None:
            (review / "v1.csv").write_text(runs, encoding="utf-8")
        if findings is not None:
            (review / "v1-findings.csv").write_text(findings, encoding="utf-8")
        env = T.clean_env(tmp)
        before = T.snapshot(tmp)
        args = [a.replace("{tmp}", str(tmp)) for a in args]
        if args[0] == "checker":
            command = [str(plugins / "design-system" / "scripts" / CHECKER), str(canon), *args[1:]]
        elif args[0] == "gate":
            command = [str(plugins / "spec-loop" / "scripts" / "design-gate.py"), str(canon), *args[1:]]
        else:
            command = [str(plugins / "design-system" / "scripts" / TARGET), args[0], str(canon), *args[1:]]
        proc = subprocess.run([sys.executable, "-I", *command], capture_output=True, text=True, env=env, timeout=120)
        after = T.snapshot(tmp)
        out = proc.stdout + proc.stderr
        problems = []
        if proc.returncode != code:
            problems.append(f"終了コード {proc.returncode}（期待 {code}）")
        problems += [f"出力に無い: {p!r}" for p in present if p not in out]
        problems += [f"出力に在る: {a!r}" for a in absent if a in out]
        if after != before:
            changed = sorted(set(after) ^ set(before) | {k for k in after if k in before and after[k] != before[k]})
            problems.append(f"ファイルを書いた: {changed[:5]}")
        if problems:
            return False, f"{name}: {'・'.join(problems)}\n{out[-1200:]}"
        return True, name


# ---- 原本と写し

def section(text: str, heading: str) -> str:
    at = text.index(heading)
    rest = text[at + len(heading):]
    end = re.search(r"\n#{2,3} ", rest)
    return rest[:end.start()] if end else rest


def row_values(block: str, label: str) -> list[str]:
    line = next(l for l in block.splitlines() if l.startswith(f"| {label} |"))
    return re.findall(r"`([^`]+)`", line.split("|")[2].split("（")[0])


def compare_refs(review: str, skill: str, agents: dict[str, str], mod) -> list[str]:
    problems = []
    records = section(review, "## レビューの記録")
    run_line = next((l for l in records.splitlines() if l.startswith("| `design-review/v<n>.csv`")), "")
    find_line = next((l for l in records.splitlines() if l.startswith("| `design-review/v<n>-findings.csv`")), "")
    if re.findall(r"`([^`]+)`", run_line.split("|")[3] if run_line.count("|") > 3 else "") != mod.RUN_COLUMNS:
        problems.append(f"実行の記録の列: 原本と本体 {mod.RUN_COLUMNS} が違う")
    if re.findall(r"`([^`]+)`", find_line.split("|")[3] if find_line.count("|") > 3 else "") != mod.FINDINGS_COLUMNS:
        problems.append(f"指摘の表の列: 原本と本体 {mod.FINDINGS_COLUMNS} が違う")
    if f"ガイドのリポジトリの根の `{mod.REVIEW_DIR}/`" not in records:
        problems.append(f"記録の置き場所: 原本に `{mod.REVIEW_DIR}/` が無い")
    if tuple(row_values(records, "`機械の検査`")) != mod.CHECK_CODES:
        problems.append("機械の検査の値が原本と違う")
    if tuple(row_values(records, "`確かめたか`")) != (mod.CONFIRMED, mod.UNCONFIRMED):
        problems.append("確かめたかの値が原本と違う")
    if tuple(row_values(records, "`振り分け`")) != mod.TRIAGES:
        problems.append(f"振り分けの値: 原本 {row_values(records, '`振り分け`')} と本体 {mod.TRIAGES}")
    judges_block = section(review, "## 判定役")
    names = tuple(re.findall(r"^\s*\| `([a-z-]+)` \|", judges_block, re.M))
    if names != mod.JUDGES:
        problems.append(f"判定役の名前: 原本 {names} と本体 {mod.JUDGES}")
    if tuple(sorted(agents)) != tuple(sorted(mod.JUDGES)):
        problems.append(f"agents/ の定義 {sorted(agents)} と判定役の名前 {sorted(mod.JUDGES)} が違う")
    for name, text in agents.items():
        front = text.split("---")[1] if text.startswith("---") else ""
        if f"name: {name}\n" not in front:
            problems.append(f"agents/{name}.md: frontmatter の name が {name} でない")
        if "\ntools: Read, Grep, Glob, Bash\n" not in front:
            problems.append(f"agents/{name}.md: tools が Read, Grep, Glob, Bash だけでない")
        if re.search(r"^model:", front, re.M):
            problems.append(f"agents/{name}.md: model を書いている")
    for name in mod.JUDGES:
        if f"`design-system:{name}`" not in skill:
            problems.append(f"レビューのスキルに subagent_type `design-system:{name}` が無い")
    if f"`{mod.SHARED_CANDIDATE}`・`{mod.INTERNAL_CANDIDATE}`・`{mod.REJECT}`" not in skill:
        problems.append("レビューのスキルの振り分けの名前が本体と違う")
    return problems


def originals() -> tuple[str, str, dict[str, str]]:
    review = (PLUGIN / "references" / "review.md").read_text(encoding="utf-8")
    skill = (PLUGIN / "skills" / "review" / "SKILL.md").read_text(encoding="utf-8")
    agents = {p.stem: p.read_text(encoding="utf-8") for p in sorted((PLUGIN / "agents").glob("*.md"))}
    return review, skill, agents


def test_copies() -> list[str]:
    mod = _load("check_design_system_copies", PLUGIN / "scripts" / CHECKER)
    review, skill, agents = originals()
    failures = [f"写し: {p}" for p in compare_refs(review, skill, agents, mod)]
    # 崩すと落ちる（陽性対照）
    broken = [
        ("判定役の名前を原本から 1 つ外す", review.replace("| `rule-checker` |", "| `rules-checker` |"), skill, agents),
        ("指摘の表の列を原本で 1 つ変える", review.replace("`根拠`・`案`・`Q&A`", "`根拠`・`質問`・`Q&A`"), skill, agents),
        ("振り分けの値を原本で 1 つ変える", review.replace("`内部の Q&A 表の候補`・`退ける`・`-`", "`内部の Q&A 表の候補`・`退けた`・`-`"), skill, agents),
        ("判定役の定義に model を足す", review, skill, {**agents, "state-checker": agents["state-checker"].replace("tools: Read", "model: sonnet\ntools: Read")}),
        ("判定役の定義に Write を足す", review, skill, {**agents, "rule-checker": agents["rule-checker"].replace("Glob, Bash", "Glob, Bash, Write")}),
        ("判定役の定義を 1 つ消す", review, skill, {k: v for k, v in agents.items() if k != "accessibility-checker"}),
        ("スキルの subagent_type を名前空間なしにする", review, skill.replace("`design-system:rule-checker`", "`rule-checker`"), agents),
    ]
    for label, r, s, a in broken:
        if not compare_refs(r, s, a, mod):
            failures.append(f"写しの突き合わせが崩しても落ちない: {label}")
    return failures


# ---- 変異

MUTATIONS = [
    (TARGET, "回を連番で見ない", ' or int(cell["回"]) != expected', "", ["回が連番でない: 1"]),
    (TARGET, "日付を見ない", 'if not real_date(cell["日付"]):', "if False:", ["在らない日付: 1"]),
    (TARGET, "機械の検査の値を見ない", 'if cell["機械の検査"] not in chk.CHECK_CODES:', "if False:", ["機械の検査の値: 1"]),
    (TARGET, "実行の記録の判定役の名前を見ない", "                if name not in chk.JUDGES:", "                if False:", ["知らない判定役（実行の記録）: 1"]),
    (TARGET, "判定役の重なりを見ない", "if len(set(judges)) != len(judges):", "if False:", ["判定役を 2 度: 1"]),
    (TARGET, "空の判定役を見ない", "            if not judges:\n", "            if False:\n", ["判定役が空: 1"]),
    (TARGET, "見出し行を見ない", "        if head != columns:", "        if False:", ["実行の記録の見出し: 1", "指摘の表の見出し: 1"]),
    (TARGET, "列の数を見ない", "            if len(row) != len(columns):", "            if False:", ["実行の記録の列の数: 1", "指摘の表の列の数: 1"]),
    (TARGET, "指摘の回の行き先を見ない", 'if cell["回"] not in runs:', "if False:", ["回が実行の記録に無い: 1"]),
    (TARGET, "指摘の判定役の名前を見ない", '            if cell["判定役"] not in chk.JUDGES:', "            if False:", ["知らない判定役（指摘の表）: 1"]),
    (TARGET, "その回に並ぶかを見ない", 'elif cell["回"] in runs and cell["判定役"] not in runs[cell["回"]]:', "elif False:", ["その回に並ばない判定役: 1"]),
    (TARGET, "確かめたかの値を見ない", "if confirmed not in (chk.CONFIRMED, chk.UNCONFIRMED):", "if False:", ["確かめたかの値: 1"]),
    (TARGET, "振り分けの値を見ない", "if triage not in chk.TRIAGES:", "if False:", ["振り分けの値: 1"]),
    (TARGET, "- と確かめられないの組を見ない", "elif (triage == chk.NO_TRIAGE) != (confirmed == chk.UNCONFIRMED) and", "elif False and",
     ["確かめたのに -: 1", "確かめられないのに退ける: 1"]),
    (TARGET, "指摘と根拠の空を見ない", "                if not cell[name]:", "                if False:", ["指摘が空: 1", "根拠が空: 1"]),
    (TARGET, "案の空を見ない", "            if not plan:", "            if False:", ["案が空: 1"]),
    (TARGET, "- の行の案を見ない", "elif triage == chk.NO_TRIAGE and plan != chk.NO_TRIAGE:", "elif False:", ["- の行の案が - でない: 1"]),
    (TARGET, "候補と退けるの案の - を見ない", "elif triage in chk.TRIAGES and triage != chk.NO_TRIAGE and plan == chk.NO_TRIAGE:", "elif False:", ["退けるの案が -: 1"]),
    (TARGET, "候補でない行の Q&A を見ない", "if number and triage not in chk.CANDIDATES:", "if False:", ["退けた行に Q&A: 1"]),
    (TARGET, "共有の候補の番号の形を見ない", "elif number and triage == chk.SHARED_CANDIDATE and not self.qa.NUMBER.fullmatch(number):", "elif False:", ["共有の候補に D-: 1"]),
    (TARGET, "内部の候補の番号の形を見ない", "elif number and triage == chk.INTERNAL_CANDIDATE and not self.qa.INTERNAL_NUMBER.fullmatch(number):", "elif False:", ["内部の候補に Q-: 1"]),
    (TARGET, "作業中の版でなく最初の版を見る", "        version = numbers[-1]", "        version = numbers[0]", ["作業中の版（v2）の記録を見る: check 2"]),
    (TARGET, "機械の検査の終了コードを見ない", "    elif code != 0:", "    elif False:", ["機械の検査が 3: exit 3"]),
    (TARGET, "デザインの表が無いのを抜けたにする", "    if checker.whole is None and code == 0:", "    if False:", ["デザインの表が無い: exit 3"]),
    (TARGET, "欠けた判定役を見ない", "        if missing:", "        if False:", ["最後の回に判定役が欠ける: exit 3", "満たさない条件を全部出す: exit 3"]),
    (TARGET, "確かめられないを最後の回に限らない", 'if cell["回"] == last and cell["確かめたか"] == chk.UNCONFIRMED:', 'if cell["確かめたか"] == chk.UNCONFIRMED:',
     ["前の回の確かめられないは止めない: exit 0"]),
    (TARGET, "最後の回の確かめられないを見ない", 'if cell["回"] == last and cell["確かめたか"] == chk.UNCONFIRMED:', "if False:", ["最後の回に確かめられない: exit 3"]),
    (TARGET, "起票していない候補を見ない", "        if not number:\n            reasons.append", "        if False:\n            reasons.append", ["候補をまだ起票していない: exit 3"]),
    (TARGET, "表を読めないときに照らしたことにする", "        elif checker.whole is None:", "        elif False:", ["機械の検査が 1: exit 3"]),
    (TARGET, "Q&A 表に在るかを見ない", "        elif number not in checker.all_qa:", "        elif False:", ["候補の番号が Q&A 表に無い: exit 3"]),
    (TARGET, "反映したかを見ない", '        elif checker.all_qa[number].get("状態") not in reflected:', "        elif False:", ["候補をまだ反映していない: exit 3"]),
    (TARGET, "理由があっても抜けたにする", "    if reasons:\n        print(f\"レビューを抜けていない", "    if False:\n        print(f\"レビューを抜けていない",
     ["候補をまだ起票していない: exit 3"]),
    (CHECKER, "検査が指摘の表を見ない", "        self.check_findings(versions)\n", "", ["検査が共有の候補を出す: 0", "関門が候補の行を写す: 0"]),
    (CHECKER, "検査が退けた行も候補にする", '            if cell["振り分け"] not in CANDIDATES:\n                continue', '            if cell["振り分け"] == NO_TRIAGE:\n                continue',
     ["検査が退けた行と起票済みの行を出さない: 0"]),
    (CHECKER, "検査が番号の空いた候補を出さない", "            if not number:\n                self.report.candidates", "            if False:\n                self.report.candidates", ["検査が共有の候補を出す: 0"]),
    (CHECKER, "検査が候補の番号を Q&A 表に照らさない", "            elif self.qa_shape.fullmatch(number):\n                row = self.all_qa.get(number)",
     "            elif False:\n                row = self.all_qa.get(number)", ["検査が無い番号を違反にする: 1"]),
    (CHECKER, "検査が無い番号を違反にしない", "                if row is None:\n                    self.reference(where, number)", "                if row is None:\n                    pass",
     ["検査が無い番号を違反にする: 1"]),
    (CHECKER, "検査が反映していない番号を警告にしない", '                elif row.get("状態") not in self.qa.REFLECTED:', "                elif False:",
     ["検査が未回答の番号を警告にする: 0", "検査が反映していない番号を警告にする: 0"]),
    (CHECKER, "検査が作業中でない版の表を見る", "        _, path = review_paths(self.docs, numbers[-1])", "        _, path = review_paths(self.docs, numbers[0])", ["検査が作業中でない版の表を見ない: 0"]),
    (CHECKER, "行番号をレコードの順で数える", "        start = reader.line_num + 1", "        start += 1",
     ["検査の候補の行番号がセルの中の改行でずれない: 0", "セルの中の改行で行番号がずれない: check 1"]),
    (CHECKER, "空行を飛ばさない", "        if any(cell.strip() for cell in row):", "        if True:", ["空行を飛ばす: check 0", "検査が空行を飛ばす: 0"]),
    (CHECKER, "検査が見出しを見ずに候補を出す", "        if not rows or rows[0][1] != FINDINGS_COLUMNS:", "        if not rows:", ["検査が見出しの違う表を警告にして飛ばす: 0"]),
]


def test_mutations() -> list[str]:
    failures = []
    sources = {name: (PLUGIN / "scripts" / name).read_text(encoding="utf-8") for name in (TARGET, CHECKER)}
    by_name = {c[0]: c for c in CASES}
    for script, label, old, new, names in MUTATIONS:
        source = sources[script]
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が {script} に {source.count(old)} 回")
            continue
        for n in names:
            if n not in by_name:
                failures.append(f"変異 {label}: 名指しした試料 {n!r} が無い")
        if not any(not run_case(by_name[n], {script: source.replace(old, new)})[0] for n in names if n in by_name):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    old = "        found = checker.versions.tracked(docs)\n        index = None if found is None else found[0].get((), set())\n        versions = checker.versions.find_versions(docs, problems, index)"
    if sources[TARGET].count(old) != 1:
        failures.append(f"変異 版の名前を index の綴りで読まない: 壊す箇所が {TARGET} に {sources[TARGET].count(old)} 回")
    else:
        ok, message = index_spelling({TARGET: sources[TARGET].replace(old, "        versions = checker.versions.find_versions(docs, problems, None)")})
        if ok is None:
            print(f"  変異 版の名前を index の綴りで読まない: 当てていない（{message}）")
        elif ok:
            failures.append("変異 版の名前を index の綴りで読まない: index の綴りの試料が落ちない")
    print(f"  変異: {len(MUTATIONS) + 1} 本（index の綴りの 1 本は大文字小文字を区別しない FS でだけ当てる）")
    return failures


def main() -> int:
    failures = []
    for case in CASES:
        ok, message = run_case(case)
        if not ok:
            failures.append(message)
    print(f"  試料: {len(CASES)} 件")
    ok, message = index_spelling()
    if ok is None:
        print(f"  {message}")
    elif not ok:
        failures.append(message)
    failures += test_copies()
    failures += test_mutations()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: check-design-review.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
