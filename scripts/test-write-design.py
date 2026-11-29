#!/usr/bin/env python3
"""`write-design.py`（design-system の `init` のスキルが呼ぶ書き込み。#1618）の回帰テスト。

    python3 scripts/test-write-design.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/write-design.py` と `templates/`）。spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/design-system/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べ、
**スキルの手順をスクリプトで再現する**（`hint` → `init` → `check-design-system.py` → spec-loop の `design-gate.py`）。

見るもの:

1. **#1618 の受入基準（init）**——空の正本（版だけ）で `init` が 0 を返し、作業中の版の `requirements/design/` に設定・5 つの表（見出し行だけ）・散文の雛形の 7 つだけを書く。
   Q&A 表を書き換えない。置いた直後の正本に検査（`check-design-system.py`）が 0、spec-loop の関門（`design-gate.py`。隣に本物の design-system の写し）が 0。
2. **書けないときに 1 つも書かない**——置き済み（どれか 1 つでも・前の版に在っても）・版が無い・置き場所がファイル（3）、引数の誤り（2）、spec-loop の版の範囲の外・名指しが spec-loop でない（4）、
   重ね合わせが決まりに反する（1）。どれも実行の前後で一時ディレクトリの全部のバイトが同じ。
3. **`hint` は何も書かない**——正本のディレクトリの行と渡したディレクトリの名前が違えば言う。
4. **雛形の名前が `references/tree.md` の「散文」と一致し、雛形の差し込み（`{{表示名}}`）が雛形に在る。**

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP`・`SPEC_LOOP_DESIGN_SYSTEM` を外す。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に見る）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "design-system"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
TARGET = "write-design.py"
CANON = "design-system"
D = "requirements/design/"
WRITTEN = sorted([D + "data/tokens.csv", D + "data/components.csv", D + "data/component-specs.csv", D + "data/patterns.csv",
                  D + "data/rules.csv", D + "settings.csv", D + "principles.md"])
QA = "shared/qa.csv"
QA_BODY = ("No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
           "Q-001,要求確定,主色は,A: 青 / B: 緑,A,理由,未回答,—,確認中,\n")
HEADERS = {
    D + "data/tokens.csv": "トークン,層,種類,値,説明,根拠\n",
    D + "data/components.csv": "部品ID,名前,表示名,項目の種類,目的,使う場面,使わない場面,根拠\n",
    D + "data/component-specs.csv": "番号,部品ID,バリエーション,状態,文字色,背景色,枠線,ほかのトークン,キーボード操作,読み上げ,根拠\n",
    D + "data/patterns.csv": "パターンID,名前,場面,使う部品,振る舞い,screen-spec の項目,根拠\n",
    D + "data/rules.csv": "規則ID,区分,対象,規則,確かめ方,根拠\n",
}


def clean_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "SPEC_LOOP_DESIGN_SYSTEM", "PYTHONDONTWRITEBYTECODE")}
    env["HOME"] = str(home)
    return env


def stage(tmp: Path, script: str | None = None) -> Path:
    plugins = tmp / "plugins"
    shutil.copytree(PLUGIN, plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
    (plugins / "spec-loop").mkdir(parents=True)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
    if script is not None:
        (plugins / "design-system" / "scripts" / TARGET).write_text(script, encoding="utf-8")
    return plugins


def canon(tmp: Path, files: dict[str, str], line: bool = True) -> Path:
    root = tmp / "repo" / CANON
    root.mkdir(parents=True)
    if line:
        (tmp / "repo" / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
    for path, text in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return root


def snapshot(root: Path) -> dict[str, bytes | None]:
    """ファイルはバイト、ディレクトリは None（作ったディレクトリが残るのも見る）。"""
    return {str(p.relative_to(root)): (p.read_bytes() if p.is_file() else None) for p in sorted(root.rglob("*"))}


def run(plugins: Path, script: str, args: list[str], env: dict[str, str], flags: tuple = ("-I",)) -> subprocess.CompletedProcess:
    path = plugins / "design-system" / "scripts" / script if not script.startswith("/") else Path(script)
    return subprocess.run([sys.executable, *flags, str(path), *args], capture_output=True, text=True, env=env, timeout=120)


INIT = ["--name", "acme-ds", "--display-name", "ACME デザイン"]


def scenario_init(script: str | None = None) -> list[str]:
    """空の正本に init → 7 つだけ書く・検査 0・関門 0。"""
    problems = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp, script)
        root = canon(tmp, {"v1/" + QA: QA_BODY})
        env = clean_env(tmp)
        hint_before = snapshot(tmp)
        hint = run(plugins, TARGET, ["hint", str(root)], env)
        if hint.returncode != 0 or "正本のディレクトリの行" not in hint.stdout or "置き済み: なし" not in hint.stdout or snapshot(tmp) != hint_before:
            problems.append(f"hint: {hint.returncode} {hint.stdout[-400:]}{hint.stderr[-400:]}")
        before = snapshot(tmp)
        proc = run(plugins, TARGET, ["init", str(root), *INIT, "--modes", "ライト、ダーク"], env)
        if proc.returncode != 0:
            problems.append(f"init: {proc.returncode}（期待 0）{proc.stdout[-400:]}{proc.stderr[-400:]}")
            return problems
        after = snapshot(tmp)
        added = sorted(k for k in after if k not in before and after[k] is not None)  # ディレクトリは数えない
        changed = sorted(k for k in before if after.get(k) != before[k])
        expected = sorted(f"repo/{CANON}/v1/{p}" for p in WRITTEN)
        if added != expected or changed:
            problems.append(f"init が書いたもの: 足した {added}・変えた {changed}（期待は {expected} だけ）")
        for path, head in HEADERS.items():
            got = (root / "v1" / path).read_text(encoding="utf-8")
            if got != head:
                problems.append(f"{path} の中身が見出し行だけでない: {got!r}")
        settings = (root / "v1" / D / "settings.csv").read_text(encoding="utf-8")
        if settings != "項目,値\n名前,acme-ds\n表示名,ACME デザイン\nモード,ライト、ダーク\n":
            problems.append(f"settings.csv: {settings!r}")
        prose = (root / "v1" / D / "principles.md").read_text(encoding="utf-8")
        if "ACME デザイン" not in prose or "{{" in prose:
            problems.append(f"principles.md に表示名が差し込まれていない: {prose[:120]!r}")
        check = run(plugins, "check-design-system.py", [str(root)], env)
        if check.returncode != 0:
            problems.append(f"init の直後の検査: {check.returncode}（期待 0）{check.stdout[-600:]}{check.stderr[-300:]}")
        gate = run(plugins, str(plugins / "spec-loop" / "scripts" / "design-gate.py"), [str(root)], env)
        if gate.returncode != 0 or "デザインシステムの関門を通る" not in gate.stdout:
            problems.append(f"init の直後の関門: {gate.returncode}（期待 0）{gate.stdout[-600:]}{gate.stderr[-600:]}")
        again_before = snapshot(tmp)
        again = run(plugins, TARGET, ["init", str(root), *INIT], env)
        if again.returncode != 3 or "置き済み" not in again.stderr or snapshot(tmp) != again_before:
            problems.append(f"2 度目の init: {again.returncode}（期待 3・何も書かない）{again.stderr[-300:]}")
    return problems


# (名前, 正本の試料, 引数, 期待する終了コード, 出力に在るべき文字列, CLAUDE.md の行を書くか, spec-loop の版)
REFUSALS = [
    ("版が無い: 3", {"README.md": "x\n"}, ["init", "{root}", *INIT], 3, "版（v1 など）が 1 つも無い", True, None),
    ("どれか 1 つ置き済み: 3", {"v1/" + QA: QA_BODY, "v1/" + D + "principles.md": "# x\n"}, ["init", "{root}", *INIT], 3, "置き済み", True, None),
    ("前の版に置き済み: 3", {"v1/" + QA: QA_BODY, "v1/" + D + "data/rules.csv": HEADERS[D + "data/rules.csv"], "v2/" + QA: QA_BODY},
     ["init", "{root}", *INIT], 3, "置き済み", True, None),
    ("置き場所がファイル: 3", {"v1/" + QA: QA_BODY, "v1/requirements/design": "ファイル\n"}, ["init", "{root}", *INIT], 3, "置き場所に書けない", True, None),
    ("名前の形: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", "--name", "ACME", "--display-name", "x"], 2, "英小文字", True, None),
    ("表示名が空: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", "--name", "acme", "--display-name", " "], 2, "空でない 1 行", True, None),
    ("モードが重なる: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", *INIT, "--modes", "ライト、ライト"], 2, "--modes", True, None),
    ("モードに空白: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", *INIT, "--modes", "ライト モード"], 2, "--modes", True, None),
    ("名前が無い: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", "--display-name", "x"], 2, "--name", True, None),
    ("知らない引数: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", *INIT, "--profile", "x"], 2, "使えない引数", True, None),
    ("知らない命令: 2", {"v1/" + QA: QA_BODY}, ["add", "{root}"], 2, "usage", True, None),
    ("spec-loop の版が範囲の外: 4", {"v1/" + QA: QA_BODY}, ["init", "{root}", *INIT], 4, "対応の範囲の外", True, "0.142.0"),
    ("名指しが spec-loop でない: 4", {"v1/" + QA: QA_BODY}, ["init", "{root}", *INIT, "--spec-loop", "{tmp}"], 4, "spec-loop のプラグインの根でない", True, None),
    ("重ね合わせが決まりに反する: 1", {"v1/" + QA: QA_BODY.replace("A: 青 / B: 緑", "青")}, ["init", "{root}", *INIT], 1, "重ね合わせ", True, None),
    ("名前が印に当たる: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", "--name", "todo-ds", "--display-name", "x"], 2, "未決定の印", True, None),
    ("表示名が印に当たる: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", "--name", "acme-ds", "--display-name", "TODO App"], 2, "未決定の印", True, None),
    ("表示名に Q&A の番号: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", "--name", "acme-ds", "--display-name", "ACME Q-001"], 2, "Q&A の番号", True, None),
    ("モードが印に当たる: 2", {"v1/" + QA: QA_BODY}, ["init", "{root}", *INIT, "--modes", "ライト、TBD"], 2, "未決定の印", True, None),
    ("散文が前からある: 3", {"v1/" + QA: QA_BODY, "v1/" + D + "CMP-001.md": "# ボタン\n"}, ["init", "{root}", *INIT], 3, "置き済み", True, None),
    ("前の版に散文: 3", {"v1/" + QA: QA_BODY, "v1/" + D + "notes.md": "# メモ\n", "v2/README.md": "版 2\n"}, ["init", "{root}", *INIT], 3, "置き済み", True, None),
    ("hint は行が無いと言う: 0", {"v1/" + QA: QA_BODY}, ["hint", "{root}"], 0, "と違う", False, None),
]


def run_refusal(case: tuple, script: str | None = None) -> tuple[bool, str]:
    name, files, args, code, text, line, version = case
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp, script)
        root = canon(tmp, files, line)
        if version:
            manifest = plugins / "spec-loop" / ".claude-plugin" / "plugin.json"
            data = json.loads(manifest.read_text(encoding="utf-8"))
            manifest.write_text(json.dumps({**data, "version": version}), encoding="utf-8")
        before = snapshot(tmp)
        proc = run(plugins, TARGET, [a.replace("{root}", str(root)).replace("{tmp}", str(tmp)) for a in args], clean_env(tmp))
        out = proc.stdout + proc.stderr
        problems = []
        if proc.returncode != code:
            problems.append(f"終了コード {proc.returncode}（期待 {code}）")
        if text not in out:
            problems.append(f"出力に {text!r} が無い")
        if snapshot(tmp) != before:
            problems.append("ファイルが変わった（書かないはず）")
        return (not problems), (f"{name}: {'; '.join(problems)}\n{out[-800:]}" if problems else name)


def scenario_working_version(script: str | None = None) -> list[str]:
    """v1・v2 があれば v2 に書く。-OO でも動く。"""
    problems = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp, script)
        root = canon(tmp, {"v1/" + QA: QA_BODY, "v2/README.md": "版 2\n"})
        proc = run(plugins, TARGET, ["init", str(root), *INIT], clean_env(tmp), ("-I", "-OO"))
        if proc.returncode != 0 or not (root / "v2" / D / "settings.csv").is_file() or (root / "v1" / D).exists():
            problems.append(f"作業中の版 v2 に書いていない: {proc.returncode} {proc.stdout[-300:]}{proc.stderr[-300:]}")
        elif (root / "v2" / D / "settings.csv").read_text(encoding="utf-8") != "項目,値\n名前,acme-ds\n表示名,ACME デザイン\n":
            problems.append("モードを渡さない init の settings.csv にモードの行がある")
    return problems


def scenario_rollback(script: str | None = None) -> list[str]:
    """OS が途中で書き込みを拒んだら、置いた分を戻して 3（V1-R1・CR1-1）。"""
    problems = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp, script)
        root = canon(tmp, {"v1/" + QA: QA_BODY})
        design = root / "v1" / D
        (design / "data").mkdir(parents=True)
        design.chmod(0o555)  # data/ は書けるが settings.csv・principles.md は書けない
        try:
            before = snapshot(tmp)
            proc = run(plugins, TARGET, ["init", str(root), *INIT], clean_env(tmp))
            after = snapshot(tmp)
            leftovers = sorted(p.name for p in design.rglob("*") if p.is_file())
        finally:
            design.chmod(0o755)
        if proc.returncode != 3 or "戻した" not in proc.stderr or before != after or leftovers:
            problems.append(f"途中で拒まれた init: {proc.returncode}（期待 3・戻す）残った {leftovers} {proc.stdout[-300:]}{proc.stderr[-300:]}")
    return problems


# OS の拒否を差し込んで main を呼ぶ（rename の失敗・戻しの失敗は権限では作れない形があるので、Path のメソッドを差し替える）
INJECT = """
import pathlib, runpy, sys
fail_replace, fail_unlink = sys.argv[1], sys.argv[2]
real_replace, real_unlink = pathlib.Path.replace, pathlib.Path.unlink
def replace(self, target):
    if pathlib.Path(target).name == fail_replace:
        raise PermissionError(1, "差し込んだ拒否", str(target))
    return real_replace(self, target)
def unlink(self, missing_ok=False):
    if self.name == fail_unlink:
        raise PermissionError(1, "差し込んだ拒否", str(self))
    return real_unlink(self, missing_ok=missing_ok)
pathlib.Path.replace, pathlib.Path.unlink = replace, unlink
sys.argv = [sys.argv[3]] + sys.argv[4:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def scenario_injected(script: str | None = None) -> list[str]:
    """rename の失敗で、失敗したファイルの一時ファイルも作ったディレクトリも戻して 3（V2-R1・CR2-1）。戻しきれなければ名指して 2。"""
    problems = []
    for label, existing, fail_replace, fail_unlink, code, text in (
            ("既にあるディレクトリで rename が拒まれる", True, "settings.csv", "-", 3, "書いた分を戻した"),
            ("ディレクトリから作って rename が拒まれる", False, "principles.md", "-", 3, "書いた分を戻した"),
            ("戻しの消去も拒まれる", False, "settings.csv", "tokens.csv", 2, "戻せなかったものが残る")):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            plugins = stage(tmp, script)
            root = canon(tmp, {"v1/" + QA: QA_BODY})
            if existing:
                (root / "v1" / D / "data").mkdir(parents=True)
            runner = tmp / "inject.py"
            runner.write_text(INJECT, encoding="utf-8")
            before = snapshot(root)
            proc = subprocess.run([sys.executable, "-I", str(runner), fail_replace, fail_unlink, str(plugins / "design-system" / "scripts" / TARGET),
                                   "init", str(root), *INIT], capture_output=True, text=True, env=clean_env(tmp), timeout=120)
            after = snapshot(root)
            out = proc.stdout + proc.stderr
            if proc.returncode != code or text not in out:
                problems.append(f"{label}: {proc.returncode}（期待 {code}・{text!r}）{out[-400:]}")
            elif code == 3 and before != after:
                problems.append(f"{label}: 戻したのに残った {sorted(set(after) - set(before))}")
            elif code == 2 and "tokens.csv" not in proc.stderr:
                problems.append(f"{label}: 残ったものを名指していない {proc.stderr[-300:]}")
    return problems


def scenario_hidden(script: str | None = None) -> list[str]:
    """検査が読まないファイル（`.gitkeep`・`.DS_Store`・画像）だけの requirements/design/ には書き、直後の検査が 0（N-F1）。"""
    problems = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp, script)
        root = canon(tmp, {"v1/" + QA: QA_BODY, "v1/" + D + ".gitkeep": "", "v1/" + D + ".DS_Store": "", "v1/" + D + "logo.svg": "<svg/>\n"})
        env = clean_env(tmp)
        proc = run(plugins, TARGET, ["init", str(root), *INIT], env)
        check = run(plugins, "check-design-system.py", [str(root)], env)
        if proc.returncode != 0 or check.returncode != 0:
            problems.append(f"隠しファイルだけの requirements/design/: init {proc.returncode}・検査 {check.returncode}（期待 0・0）{proc.stderr[-300:]}")
    return problems


def test_template() -> list[str]:
    problems = []
    tree = (PLUGIN / "references" / "tree.md").read_text(encoding="utf-8")
    spec = importlib.util.spec_from_file_location("write_design_t", PLUGIN / "scripts" / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if f"`init` が置く雛形は `{module.PROSE_TEMPLATE}`" not in tree:
        problems.append(f"雛形の名前 {module.PROSE_TEMPLATE} が references/tree.md の「散文」に無い")
    template = (PLUGIN / "templates" / module.PROSE_TEMPLATE).read_text(encoding="utf-8")
    if "{{表示名}}" not in template:
        problems.append("雛形に {{表示名}} の差し込みが無い")
    return problems


MUTATIONS = [
    ("置き済みでも書く", "    if there:\n        raise Refused(\"置き済み", "    if False:\n        raise Refused(\"置き済み", "init"),
    ("名前の形を見ない", "    if not checks.DS_NAME.fullmatch(name):", "    if False:", "名前の形: 2"),
    ("モードの重なりを見ない", " or len(set(mode_list)) != len(mode_list)):", "):", "モードが重なる: 2"),
    ("最初の版に書く", "        self.number, self.root = self.found[-1]", "        self.number, self.root = self.found[0]", "working"),
    ("置き場所の形を見ない", "        if blocked:\n            raise Refused(", "        if False:\n            raise Refused(", "置き場所がファイル: 3"),
    ("表示名を差し込まない", ".replace(\"{{表示名}}\", display.strip())", "", "init"),
    ("見出し行を欠く", "    files = {path: table(checks.COLUMNS[path], []) for path in checks.TABLES}",
     "    files = {path: table(checks.COLUMNS[path][:-1], []) for path in checks.TABLES}", "init"),
    ("モードを書かない", "    if mode_list:\n        settings.append(", "    if False:\n        settings.append(", "init"),
    ("途中で拒まれても戻さない", "        except OSError as e:\n            self.undo(written, made, current, e)", "        except OSError as e:\n            raise", "rollback"),
    ("書いている途中の一時のファイルを戻さない", "        pending = [current] if current is not None else []", "        pending = []", "injected"),
    ("前からある散文を置き済みと見ない", "    there += sorted({path for path in canon.whole.files if prose(path)} - set(there))\n", "", "前の版に散文: 3"),
    ("散文でないファイルも置き済みに数える", "    def prose(path: str) -> bool:\n        return path.startswith(checks.DESIGN_DIR) and path.endswith(\".md\")",
     "    def prose(path: str) -> bool:\n        return path.startswith(checks.DESIGN_DIR)", "hidden"),
    ("作業中の版の散文でないファイルも数える", "working.rglob(\"*.md\")", "working.rglob(\"*\")", "hidden"),
    ("印に当たる値を受ける", "        if canon.spec_exit.find_markers(value):", "        if False:", "名前が印に当たる: 2"),
    ("Q&A の番号の形を受ける", "        if any(shape.search(value) for shape in shapes):", "        if False:", "表示名に Q&A の番号: 2"),
]


def test_mutations() -> list[str]:
    failures = []
    source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
    refusals = {c[0]: c for c in REFUSALS}
    for label, old, new, target in MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        mutated = source.replace(old, new)
        if target == "init":
            caught = bool(scenario_init(mutated))
        elif target == "working":
            caught = bool(scenario_working_version(mutated))
        elif target == "rollback":
            caught = bool(scenario_rollback(mutated)) or bool(scenario_injected(mutated))
        elif target == "injected":
            caught = bool(scenario_injected(mutated))
        elif target == "hidden":
            caught = bool(scenario_hidden(mutated))
        else:
            caught = not run_refusal(refusals[target], mutated)[0]
        if not caught:
            failures.append(f"変異 {label}: 試料（{target}）が落ちない")
    print(f"  変異: {len(MUTATIONS)} 本")
    return failures


def main() -> int:
    failures = scenario_init() + scenario_working_version() + scenario_rollback() + scenario_injected() + scenario_hidden()
    for case in REFUSALS:
        ok, message = run_refusal(case)
        if not ok:
            failures.append(message)
    print(f"  書けない試料: {len(REFUSALS)} 件")
    failures += test_template()
    failures += test_mutations()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: write-design.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
