#!/usr/bin/env python3
"""`design-gate.py`（spec-loop のデザインシステムの表の関門。#1620）の回帰テスト。

    python3 scripts/test-design-gate.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。一時ディレクトリに `plugins/spec-loop/`（本物の `.claude-plugin/` と `scripts/` の写し）を置き、
試料に応じて隣に偽の `plugins/design-system/` を置く・置かない・名指す。読み替えは、design-system を受けた引数を出して決めた終了コードで終わる偽物で当てる。
本物の `plugins/design-system/` の写し（#1618 で検査を持った）が隣にあれば見つかって本物の検査が走ること、検査を外した写しは「見つからない」側に倒れることも見る。
正本の試料は screen-spec の `scripts/test-check-screens.py` の `base()` から画面の表を外し、Q&A を全部 `反映済み` にして使う（`test-screen-gate.py` の `without_screens()` を読み込む——写さない）。

見るもの:

1. **#1620 の受入基準（口 3）**——デザインの表が無い正本で何も出さずに 0、design-system を呼ばない（偽物が 1 でも 0）・画面の表だけの正本も同じ・
   表を持たない `requirements/design/`（散文だけ）も同じ。デザインの表があって design-system が無ければ 4・表か散文に `未定` を 1 つ置くと 1（4 より強い）。
2. **design-system の結果の読み替え**——偽の design-system の終了コード 0・1・2・3・4・7 が 0・1・2・1・4・2 になる。`--spec-loop`・`--upto` を渡す。出力を `design-system: ` を前に付けて写す（起票の候補の行）。
3. **design-system の見つけ方**——引数・環境変数・隣・`installed_plugins.json`（一時の `CLAUDE_CONFIG_DIR`）。名指しが design-system でなければほかを探さずに 4。
   本物の design-system の写しは見つかって本物の検査が走り（#1618）、検査を外した写しは見つからない側（4）。
4. **重ね合わせ**——版の間でデザインの表の見出し行を変えると 1。
5. **ファイルを書かない**——正本・走らせた場所・プラグインの写し（`__pycache__` を含む。`-B` を付けずに走らせる）。
6. **陽性対照**——同じ「未定」のデザインの表の正本で、画面の関門（`screen-gate.py`）は何も出さずに 0（デザインの表を数えるのはこの関門だけ）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SPEC_LOOP_DESIGN_SYSTEM`・
`SPEC_LOOP_SCREEN_SPEC`・`PYTHONDONTWRITEBYTECODE` を外す（試料が名指すときだけ一時ディレクトリの値を渡す）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。壊す箇所が本体にちょうど 1 回現れることを先に確かめる。
"""
from __future__ import annotations

import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
DESIGN_SYSTEM = REAL_REPO / "plugins" / "design-system"
GATE = "design-gate.py"
SCREEN_GATE = "screen-gate.py"

failures: list[str] = []


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


screen_gate_test = load(REAL_REPO / "scripts" / "test-screen-gate.py", "test_screen_gate")


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


# ---- 正本の試料（画面の表を外した正本に、デザインの表を足す）

def plus(files: dict[str, object], **extra: str) -> dict[str, object]:
    out = dict(files)
    out.update({k.replace("__", "/"): v for k, v in extra.items()})
    return out


NONE = screen_gate_test.without_screens()
SCREENS_ONLY = screen_gate_test.reflected()
COMPONENTS = "部品ID,名前,根拠\nCMP-001,Button,Q-R-002\n"
SPECS = "番号,部品ID,状態,根拠\nCS-001,CMP-001,通常,Q-R-002\n"
GOOD = plus(NONE, **{"v1__requirements__design__data__components.csv": COMPONENTS,
                     "v1__requirements__design__data__component-specs.csv": SPECS})
UNDECIDED = plus(NONE, **{"v1__requirements__design__data__components.csv": COMPONENTS.replace("Button", "未定（Q-R-002）"),
                          "v1__requirements__design__data__component-specs.csv": SPECS})
UNDECIDED_PROSE = plus(GOOD, **{"v1__requirements__design__button.md": "# Button\n\n角の丸みは TBD\n"})
PROSE_ONLY = plus(NONE, **{"v1__requirements__design__button.md": "# Button\n\n角の丸みは未定\n"})
HEADER_CHANGED = plus(GOOD, **{"v2__requirements__design__data__components.csv": "部品ID,名前,根拠,備考\nCMP-002,Link,Q-R-002,\n",
                               "v2__spec__rules.md": "# 業務ルール\n\n受注は登録できる。v2\n"})
# 画面の表の見出し行を版の間で変えた正本（重ね合わせが決まりに反する）。デザインの表は無い——重ね合わせもしないので 0
SCREENS_BROKEN = screen_gate_test.HEADER_CHANGED
PROSE_BROKEN = plus(SCREENS_BROKEN, **{"v1__requirements__design__button.md": "# Button\n\n角の丸み\n"})
TOKENS_V2 = plus(GOOD, **{"v2__requirements__design__data__tokens.csv": "トークン,値,根拠\ncolor.primary,#0055aa,Q-R-002\n",
                          "v2__spec__rules.md": "# 業務ルール\n\n受注は登録できる。v2\n"})


# ---- 置き方

def copy_spec_loop(dest: Path) -> Path:
    assert_in_tmp(dest)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def fake_design_system(dest: Path, code: int, name: str = "design-system", extra_line: str = "") -> Path:
    """`check-design-system.py` が受けた引数を出して `code` で終わる偽物。"""
    assert_in_tmp(dest)
    (dest / ".claude-plugin").mkdir(parents=True)
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": name}), encoding="utf-8")
    (dest / "scripts").mkdir()
    body = f"import sys\nprint('偽の検査 ' + ' '.join(sys.argv[1:]))\n"
    if extra_line:
        body += f"print({extra_line!r})\n"
    (dest / "scripts" / "check-design-system.py").write_text(body + f"raise SystemExit({code})\n", encoding="utf-8")
    return dest


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def write_docs(docs: Path, files: dict[str, object]) -> None:
    for rel, body in files.items():
        path = docs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))


class Case:
    """layout: `alone`（隣に design-system が無い）・`sibling`（偽物が隣。終了コード 0）・`sibling-real`（本物の design-system の写しが隣——#1618 の検査を持つ）・`sibling-noscript`（本物の写しから検査を外したものが隣）・
    `fake:<code>`（偽物を --design-system で名指す）・`candidate`（起票の候補の行を出す偽物を名指す。終了コード 3）・`env-bad`（隣に偽物、環境変数は design-system でないもの）・
    `arg-bad`（--design-system が design-system でないもの）・`cache`・`cache-other`（プラグインのキャッシュの形。後者は別のマーケットプレイスの記録だけ）。"""

    def __init__(self, name: str, layout: str, files: dict[str, object], code: int, text: str = "", *, args: tuple[str, ...] = (),
                 empty: bool = False, script: str = GATE) -> None:
        self.name, self.layout, self.files, self.code, self.text = name, layout, files, code, text
        self.args, self.empty, self.script = args, empty, script


CASES = [
    # 1. 受入基準
    Case("デザインの表も design-system も無い: 何も出さずに 0", "alone", NONE, 0, empty=True),
    Case("デザインの表が無い: design-system を呼ばない（偽物が 1 でも 0）", "fake:1", NONE, 0, empty=True),
    Case("画面の表だけの正本はデザインの表でない: 何も出さずに 0", "fake:1", SCREENS_ONLY, 0, empty=True),
    Case("散文だけの design/ はデザインの表でない: 何も出さずに 0", "alone", PROSE_ONLY, 0, empty=True),
    Case("デザインの表が無ければ重ね合わせもしない（画面の表の誤りがあっても 0）", "alone", SCREENS_BROKEN, 0, empty=True),
    Case("散文だけの design/ も表と見ないので重ね合わせない（画面の表の誤りがあっても 0）", "alone", PROSE_BROKEN, 0, empty=True),
    Case("デザインの表があって design-system が無い: 4", "alone", GOOD, 4, "デザインの表があるのに design-system が見つからない"),
    Case("検査を持たない design-system は見つからない側: 4", "sibling-noscript", GOOD, 4, "見つからない"),
    Case("本物の design-system の写しが隣: 本物の検査が走る（試料の表は決まりの形でないので 1）", "sibling-real", GOOD, 1,
         "design-system: 違反: requirements/design/data/tokens.csv: 表が無い"),
    Case("デザインの表の未定: design-system が無くても 1（4 より強い）", "alone", UNDECIDED, 1,
         "requirements/design/data/components.csv:2: 未決定の印 未定"),
    Case("デザインの散文の TBD: 1", "fake:0", UNDECIDED_PROSE, 1, "requirements/design/button.md:3: 未決定の印 TBD"),
    Case("v2 にだけ置いたトークンの表も数える（隣の偽物で 0）", "sibling", TOKENS_V2, 0, "デザインシステムの関門を通る"),
    # 2. 読み替え
    Case("design-system の 0 は 0（--spec-loop を渡す）", "fake:0", GOOD, 0, "/docs --spec-loop "),
    Case("design-system の 1 は 1", "fake:1", GOOD, 1, "design-system の検査の終了コード: 1"),
    Case("design-system の 2 は 2", "fake:2", GOOD, 2, "デザインシステムの関門を判定していない"),
    Case("design-system の 3 は 1", "fake:3", GOOD, 1, "design-system の検査の終了コード: 3"),
    Case("design-system の 4 は 4", "fake:4", GOOD, 4, "デザインシステムの関門で止めた"),
    Case("design-system の知らない 7 は 2", "fake:7", GOOD, 2, "design-system の検査の終了コード: 7"),
    Case("--upto を design-system に渡す", "fake:0", GOOD, 0, "--upto 1", args=("--upto", "1")),
    Case("起票の候補の行を design-system: を前に付けて写す", "candidate", GOOD, 1,
         "design-system: 起票の候補: requirements/design/data/components.csv CMP-001 名前: 未定"),
    # 3. 見つけ方
    Case("隣の design-system を見つける", "sibling", GOOD, 0, "デザインシステムの関門を通る"),
    Case("環境変数が design-system でなければ、隣に在っても 4", "env-bad", GOOD, 4, "SPEC_LOOP_DESIGN_SYSTEM が指す"),
    Case("--design-system が design-system でなければ 4", "arg-bad", GOOD, 4, "--design-system が指す"),
    Case("プラグインのキャッシュの記録から見つける", "cache", GOOD, 0, "デザインシステムの関門を通る"),
    Case("別のマーケットプレイスの記録だけなら見つからない", "cache-other", GOOD, 4, "見つからない"),
    # 4. 重ね合わせ
    Case("版の間でデザインの表の見出し行が違う: 1（重ね合わせ）", "sibling", HEADER_CHANGED, 1, "版の重ね合わせが決まりに反する"),
    # 引数
    Case("引数が無い: 2", "alone", NONE, 2, "usage", args=("<none>",)),
    Case("--upto 0: 2", "alone", NONE, 2, "--upto", args=("--upto", "0")),
    Case("--design-system を 2 度: 2", "alone", NONE, 2, "--design-system には", args=("--design-system", "a", "--design-system", "b")),
    Case("正本のディレクトリが無い: 2", "alone", NONE, 2, "ディレクトリが無い", args=("<missing>",)),
    # 6. 陽性対照: 画面の関門はデザインの表を数えない
    Case("陽性対照: 同じ未定のデザインの表で、画面の関門は何も出さずに 0", "alone", UNDECIDED, 0, empty=True, script=SCREEN_GATE),
]


def run_case(work: Path, case: Case, spec_loop_source: Path | None = None) -> tuple[int, str]:
    """(終了コード, 出力)。`spec_loop_source` は変異した spec-loop の写し（無ければ本物から写す）。"""
    assert_in_tmp(work)
    work.mkdir(parents=True)
    docs = work / "docs"
    write_docs(docs, case.files)
    home = work / "home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_CONFIG_DIR", "SPEC_LOOP_DESIGN_SYSTEM", "SPEC_LOOP_SCREEN_SPEC", "PYTHONDONTWRITEBYTECODE")}
    env["HOME"] = str(home)

    def place_spec_loop(dest: Path) -> Path:
        if spec_loop_source is None:
            return copy_spec_loop(dest)
        assert_in_tmp(dest)
        shutil.copytree(spec_loop_source, dest, ignore=shutil.ignore_patterns("__pycache__"))
        return dest

    extra: list[str] = []
    layout = case.layout
    plugins = work / "plugins"
    if layout.startswith("cache"):
        config = work / "config"
        cache = config / "plugins" / "cache" / "market"
        spec_loop = place_spec_loop(cache / "spec-loop" / "0.143.0")
        installed = fake_design_system(cache / "design-system" / "0.2.0", 0)
        key = "design-system@market" if layout == "cache" else "design-system@other-market"
        (config / "plugins").mkdir(parents=True, exist_ok=True)
        (config / "plugins" / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {
            key: [{"scope": "user", "installPath": str(installed), "version": "0.2.0"}]}}), encoding="utf-8")
        env["CLAUDE_CONFIG_DIR"] = str(config)
    else:
        spec_loop = place_spec_loop(plugins / "spec-loop")
        if layout in ("sibling", "env-bad"):
            fake_design_system(plugins / "design-system", 0)
        elif layout in ("sibling-real", "sibling-noscript"):
            assert_in_tmp(plugins / "design-system")
            shutil.copytree(DESIGN_SYSTEM, plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
            if layout == "sibling-noscript":
                (plugins / "design-system" / "scripts" / "check-design-system.py").unlink()
        if layout.startswith("fake:"):
            extra = ["--design-system", str(fake_design_system(work / "fake", int(layout.split(":")[1])))]
        elif layout == "candidate":
            extra = ["--design-system", str(fake_design_system(work / "fake", 3,
                                                               extra_line="起票の候補: requirements/design/data/components.csv CMP-001 名前: 未定"))]
        elif layout == "env-bad":
            env["SPEC_LOOP_DESIGN_SYSTEM"] = str(fake_design_system(work / "not-design-system", 0, name="other"))
        elif layout == "arg-bad":
            extra = ["--design-system", str(fake_design_system(work / "not-design-system", 0, name="other"))]

    scripts = spec_loop / "scripts"
    if case.args == ("<none>",):
        argv = [str(scripts / case.script)]
    elif case.args == ("<missing>",):
        argv = [str(scripts / case.script), str(work / "nowhere")]
    else:
        argv = [str(scripts / case.script), str(docs), *case.args, *extra]
    before = snapshot(work)
    proc = subprocess.run([sys.executable, *argv], capture_output=True, text=True, cwd=work, env=env)
    out = proc.stdout + proc.stderr
    if snapshot(work) != before:
        out += "\n<<正本か走らせた場所かプラグインの写しにファイルを書いた>>"
    return proc.returncode, out


def as_expected(case: Case, result: tuple[int, str]) -> bool:
    code, out = result
    if code != case.code or "<<" in out:
        return False
    if case.empty and out != "":
        return False
    return not (case.text and case.text not in out)


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS = [
    ("design-system の 3（未決定）を通す", "3: EXIT_FAIL,", "3: EXIT_OK,", "design-system の 3 は 1"),
    ("知らない終了コードを通す", "DESIGN_SYSTEM_CODES.get(proc.returncode, EXIT_UNJUDGED)",
     "DESIGN_SYSTEM_CODES.get(proc.returncode, EXIT_OK)", "design-system の知らない 7 は 2"),
    ("spec-loop が印を数えない", "for number, marker in spec_exit.find_markers(text):", "for number, marker in []:",
     "デザインの表の未定: design-system が無くても 1（4 より強い）"),
    ("印を 4 より弱くする", "if marked or code == EXIT_FAIL:", "if code == EXIT_FAIL:",
     "デザインの表の未定: design-system が無くても 1（4 より強い）"),
    ("名指しが design-system でなくても使う", "            if not is_design_system(root):\n                raise NotFound(",
     "            if False:\n                raise NotFound(", "環境変数が design-system でなければ、隣に在っても 4"),
    ("検査の無い design-system も design-system と見る",
     "return manifest_name(root) == DESIGN_SYSTEM_NAME and (root / DESIGN_SYSTEM_SCRIPT).is_file()",
     "return manifest_name(root) == DESIGN_SYSTEM_NAME", "検査を持たない design-system は見つからない側: 4"),
    ("隣の design-system を探さない", "    if is_design_system(sibling):\n        return sibling",
     "    if False:\n        return sibling", "隣の design-system を見つける"),
    ("キャッシュの記録の user を読まない", "chosen = project if project else user", "chosen = project",
     "プラグインのキャッシュの記録から見つける"),
    ("キャッシュの記録のマーケットプレイスを見ない", 'entries = plugins.get(f"{DESIGN_SYSTEM_NAME}@{market}")',
     'entries = next((v for k, v in plugins.items() if k.startswith(DESIGN_SYSTEM_NAME + "@")), None)',
     "別のマーケットプレイスの記録だけなら見つからない"),
    ("--spec-loop を渡さない", ', "--spec-loop", str(PLUGIN_ROOT)]', "]", "design-system の 0 は 0（--spec-loop を渡す）"),
    ("--upto を渡さない", '        command += ["--upto", str(upto)]', "        pass", "--upto を design-system に渡す"),
    ("デザインの表が無いことを先に見ない", "    return any(has_tables(root) for _, root in versions.find_versions(docs, [], index)[:upto])",
     "    return True", "デザインの表が無ければ重ね合わせもしない（画面の表の誤りがあっても 0）"),
    ("表の無い design/ もデザインの表と見る", "    return any((root / table).is_file() for table in TABLES)",
     "    return any((root / table).is_file() for table in TABLES) or (root / DESIGN_DIR).is_dir()",
     "散文だけの design/ も表と見ないので重ね合わせない（画面の表の誤りがあっても 0）"),
    ("画面の表もデザインの表と読む", "TABLES = tuple(versions.DESIGN_TABLES)", "TABLES = tuple(versions.ALL_ROW_TABLES)",
     "画面の表だけの正本はデザインの表でない: 何も出さずに 0"),
    ("重ね合わせの誤りを見ない", "    if problems:\n        return EXIT_FAIL, problems",
     "    if False:\n        return EXIT_FAIL, problems", "版の間でデザインの表の見出し行が違う: 1（重ね合わせ）"),
    ("design-system の出力を写さない", '    lines = [f"design-system: {line}" for line in (proc.stdout + proc.stderr).splitlines()]',
     "    lines = []", "起票の候補の行を design-system: を前に付けて写す"),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True", "sys.dont_write_bytecode = False",
     "デザインの表があって design-system が無い: 4"),
]


def main() -> int:
    names = [case.name for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    killers = {killer for *_, killer in MUTATIONS}
    assert killers <= set(names), f"変異の殺す試料が無い: {killers - set(names)}"
    with tempfile.TemporaryDirectory(prefix="design-gate-test-") as tmp:
        tmp_path = Path(tmp)
        for i, case in enumerate(CASES):
            result = run_case(tmp_path / f"case{i}", case)
            check(f"試料が期待どおりでない: {case.name}", as_expected(case, result), f"exit={result[0]} {result[1][-600:]}")

        # 出力の「design-system の検査:」の行は、空白を含むパスでもそのまま打てる形
        spaced = tmp_path / "sp ace"
        write_docs(spaced / "docs", GOOD)
        fake = fake_design_system(spaced / "fake ds", 0)
        gate_script = copy_spec_loop(spaced / "plugins" / "spec-loop") / "scripts" / GATE
        proc = subprocess.run([sys.executable, "-B", str(gate_script), str(spaced / "docs"), "--design-system", str(fake)],
                              capture_output=True, text=True)
        line = next((l for l in proc.stdout.splitlines() if l.startswith("design-system の検査: ")), "")
        argv = shlex.split(line[len("design-system の検査: "):]) if line else []
        check("design-system の検査の行が、空白を含むパスでも 1 つの引数に読める",
              len(argv) >= 3 and argv[1] == str(fake / "scripts" / "check-design-system.py") and argv[2] == str(spaced / "docs"), line)

        source = (SPEC_LOOP / "scripts" / GATE).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = tmp_path / f"mut{index}" / "spec-loop"
            copy_spec_loop(mutated)
            (mutated / "scripts" / GATE).write_text(source.replace(before, after), encoding="utf-8")
            case = next(c for c in CASES if c.name == killer)
            result = run_case(tmp_path / f"mutwork{index}", case, spec_loop_source=mutated)
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not as_expected(case, result), result[1][-300:])

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
