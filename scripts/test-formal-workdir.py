#!/usr/bin/env python3
"""`formal-workdir.py`（形式検査の作業場所を作り、モデルを写す・書く・直す。#2177）の回帰テスト。

    python3 scripts/test-formal-workdir.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-decision-table.py` と同じ形。

見るもの: 作業場所（一時ディレクトリの `formal-*` と git の作業ツリーの根の `build/formal-*`）の中にだけ書くこと、断った回は何も書かないこと、
symlink・`..`・追跡されたファイルのある場所・既にあるファイルを断ること、代わりの文字を戻すこと、置き換えがちょうど 1 回のときだけ書くこと、
作った場所を本物の `formal-baseline.py cleanup` が消すこと、文書が呼び方を書いていること。

**このテストは実環境を触らない**——`TMPDIR`・`HOME`・git の設定を一時ディレクトリに差し替える。
**変異テストを含む**——本体を 1 箇所ずつ壊し、名指しした試料が落ちることを見る。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent / "plugins" / "spec-loop"
SCRIPTS = PLUGIN / "scripts"
TARGET = "formal-workdir.py"
MODEL = '---- MODULE m ----\nNext ==\n  /\\ s = {"a"}\n  /\\ t = 1\n====\n'


class World:
    """試料ごとの一時ディレクトリ・正本・作業場所。"""

    def __init__(self, base: Path, scripts: Path):
        self.scripts = scripts
        self.tmp, self.home, self.repo = base / "tmp", base / "home", base / "repo"
        self.docs = self.repo / "docs" / "v1" / "spec" / "formal" / "order"
        for d in (self.tmp, self.home, self.docs):
            d.mkdir(parents=True)
        (self.docs / "m.tla").write_text(MODEL, encoding="utf-8")
        (self.docs / "m.cfg").write_text("SPECIFICATION Spec\n", encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(TMPDIR=str(self.tmp), HOME=str(self.home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x")
        self.work = self.tmp / "formal-order-x"
        self.work.mkdir()
        (self.work / "m.tla").write_text(MODEL, encoding="utf-8")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], env=self.env, check=True, capture_output=True, text=True).stdout

    def run(self, *args: object, stdin: str = "", script: str = TARGET) -> tuple[int, str]:
        p = subprocess.run([sys.executable, "-I", str(self.scripts / script), *map(str, args)], input=stdin, env=self.env,
                           cwd=self.repo, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def put(self, path: object, *flags: str, body: str = "x\n") -> tuple[int, str]:
        return self.run("put", *flags, path, stdin=body)


def refused(w: World, path: Path, *flags: str) -> bool:
    before = path.read_bytes() if path.is_file() else None
    code, out = w.put(path, *flags)
    after = path.read_bytes() if path.is_file() else None
    return code == 1 and "書かなかった" in out and before == after


def new_copies(w: World) -> bool:
    (w.docs / "states").mkdir()
    (w.docs / "link.tla").symlink_to(w.docs / "m.tla")
    code, out = w.run("new", "order", "--from", w.docs)
    made = Path(out.splitlines()[-1])
    return (code == 0 and made.parent.samefile(w.tmp) and made.name.startswith("formal-order-") and sorted(p.name for p in made.iterdir()) == ["m.cfg", "m.tla"]
            and (made / "m.tla").read_text(encoding="utf-8") == MODEL and "states" in out and "link.tla" in out)


def new_build(w: World) -> bool:
    code, out = w.run("new", "order", "--build", w.repo)
    made = Path(out.splitlines()[-1])
    return code == 0 and made.parent.samefile(w.repo / "build") and w.put(made / "a.tla")[0] == 0 and (made / "a.tla").read_text() == "x\n"


def new_build_symlink(w: World) -> bool:
    (w.repo / "build").symlink_to(w.home)
    return w.run("new", "order", "--build", w.repo)[0] == 1 and not list(w.home.iterdir())


def new_build_not_root(w: World) -> bool:
    return w.run("new", "order", "--build", w.repo / "docs")[0] == 1 and not (w.repo / "docs" / "build").exists()


def other_repo_refused(w: World) -> bool:
    other = w.home / "other"
    (other / "build" / "formal-x").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(other)], env=w.env, check=True)
    made = w.run("new", "order", "--build", other)[0]
    return refused(w, other / "build" / "formal-x" / "a") and made == 1 and [p.name for p in (other / "build").iterdir()] == ["formal-x"]


def unreadable_source(w: World) -> bool:
    (w.docs / "m.cfg").chmod(0)
    code, _ = w.run("new", "order", "--build", w.repo, "--from", w.docs)
    (w.docs / "m.cfg").chmod(0o644)
    return code == 1 and not (w.repo / "build").exists()


def overlapping(w: World) -> bool:
    (w.work / "o.tla").write_text("aaa\n")
    return w.run("replace", w.work / "o.tla", stdin="aa\n__TO__\nb\n")[0] == 1 and (w.work / "o.tla").read_text() == "aaa\n"


def new_bad_name(w: World) -> bool:
    return all(w.run("new", n)[0] == 1 for n in ("../order", "Order", "a b")) and [p.name for p in w.tmp.iterdir()] == ["formal-order-x"]


def cleaned(w: World) -> bool:
    a = Path(w.run("new", "order")[1].splitlines()[-1])
    b = Path(w.run("new", "order", "--build", w.repo)[1].splitlines()[-1])
    w.put(a / "a.tla")
    w.put(b / "a.tla")
    code, _ = w.run("cleanup", "--repo", w.repo, "--build", a, script="formal-baseline.py")
    return code == 0 and not a.exists() and not b.exists()


def docs_refused(w: World) -> bool:
    return refused(w, w.docs / "m.tla", "--overwrite") and refused(w, w.docs / "new.tla") and w.git("status", "--porcelain") == ""


def outside_refused(w: World) -> bool:
    (w.tmp / "other").mkdir()
    (w.home / "formal-x").mkdir()
    (w.repo / "build" / "other").mkdir(parents=True)
    return all(refused(w, p) for p in (w.tmp / "a", w.tmp / "other" / "a", w.home / "formal-x" / "a", w.repo / "build" / "a", w.repo / "build" / "other" / "a"))


def nested_build_refused(w: World) -> bool:
    (w.repo / "docs" / "build" / "formal-x").mkdir(parents=True)
    return refused(w, w.repo / "docs" / "build" / "formal-x" / "a")


def dots_refused(w: World) -> bool:
    return refused(w, w.work / ".." / "a") and refused(w, w.work / ".." / "formal-order-x" / "a") and w.put("formal-order-x/a")[0] == 1


def symlink_workdir(w: World) -> bool:
    (w.tmp / "formal-link").symlink_to(w.docs)
    return refused(w, w.tmp / "formal-link" / "m.tla", "--overwrite")


def symlink_inside(w: World) -> bool:
    (w.work / "sub").symlink_to(w.docs)
    (w.work / "l.tla").symlink_to(w.docs / "m.tla")
    return refused(w, w.work / "sub" / "m.tla", "--overwrite") and refused(w, w.work / "l.tla", "--overwrite") and w.git("status", "--porcelain") == ""


def tracked_refused(w: World) -> bool:
    d = w.repo / "build" / "formal-kept"
    d.mkdir(parents=True)
    (d / "a.tla").write_text("kept\n")
    w.git("add", "-f", ".")
    return refused(w, d / "a.tla", "--overwrite") and refused(w, d / "b.tla")


def existing_refused(w: World) -> bool:
    return refused(w, w.work / "m.tla") and w.run("copy", w.docs / "m.cfg", w.work / "m.tla")[0] == 1 and (w.work / "m.tla").read_text() == MODEL


def overwrite(w: World) -> bool:
    return w.put(w.work / "m.tla", "--overwrite")[0] == 0 and (w.work / "m.tla").read_text() == "x\n"


def copies(w: World) -> bool:
    return w.run("copy", w.docs / "m.tla", w.work / "m_c.tla")[0] == 0 and (w.work / "m_c.tla").read_text() == MODEL


def stand_ins(w: World) -> bool:
    code, _ = w.put(w.work / "n.tla", body=MODEL.replace("\\", "＼").replace("{", "｛").replace("}", "｝"))
    return code == 0 and (w.work / "n.tla").read_text(encoding="utf-8") == MODEL


def replaces(w: World) -> bool:
    body = '  /＼ s = ｛"a"}\n__TO__\n  /＼ s = ｛"b"}\n  /＼ u = 2\n__NEXT__\nMODULE m \n__TO__\nMODULE m_c \n'
    code, _ = w.run("replace", w.work / "m.tla", stdin=body)
    return code == 0 and (w.work / "m.tla").read_text() == MODEL.replace('{"a"}', '{"b"}\n  /\\ u = 2').replace("MODULE m ", "MODULE m_c ")


def replace_all_or_nothing(w: World) -> bool:
    twice = w.run("replace", w.work / "m.tla", stdin="MODULE m \n__TO__\nMODULE z \n__NEXT__\n  /＼ \n__TO__\nx\n")
    none = w.run("replace", w.work / "m.tla", stdin="無い\n__TO__\nx\n")
    return twice[0] == 1 and "2 組目" in twice[1] and none[0] == 1 and (w.work / "m.tla").read_text() == MODEL


def replace_shape(w: World) -> bool:
    return all(w.run("replace", w.work / "m.tla", stdin=s)[0] == 2 for s in ("a\n", "\n__TO__\nx\n", "a\n__TO__\nb\n__TO__\nc\n", "")) and (w.work / "m.tla").read_text() == MODEL


def hardlink(w: World) -> bool:
    os.link(w.docs / "m.tla", w.work / "h.tla")
    return w.put(w.work / "h.tla", "--overwrite")[0] == 0 and (w.docs / "m.tla").read_text() == MODEL and (w.work / "h.tla").read_text() == "x\n"


def empty_refused(w: World) -> bool:
    return w.put(w.work / "e.tla", body="\n")[0] == 2 and not (w.work / "e.tla").exists()


CASES = {f.__name__: f for f in (
    new_copies, new_build, new_build_symlink, new_build_not_root, other_repo_refused, unreadable_source, overlapping, new_bad_name, cleaned, docs_refused, outside_refused, nested_build_refused, dots_refused,
    symlink_workdir, symlink_inside, tracked_refused, existing_refused, overwrite, copies, stand_ins, replaces, replace_all_or_nothing, replace_shape,
    hardlink, empty_refused)}

MUTATIONS = [
    ("symlink を写す", "if child.is_file() and not child.is_symlink() else", "if child.is_file() else", new_copies),
    ("build の symlink を見ない", "        if parent.is_symlink():\n            raise", "        if False:\n            raise", new_build_symlink),
    ("根でない --build を受ける", "if not root.is_dir() or toplevel(root) != root or toplevel(Path.cwd()) != root:", "if not root.is_dir():", new_build_not_root),
    ("対象の名前を見ない", "if not base.NAME.fullmatch(args.target):", "if False:", new_bad_name),
    ("一時ディレクトリの直下かを見ない", "in_temp = real_parent == temp", "in_temp = True", outside_refused),
    ("根の build/ かを見ない", " and toplevel(parent) == toplevel(Path.cwd()) == real_parent.parent", "", nested_build_refused),
    ("ほかのリポジトリの build/ に書く", "toplevel(parent) == toplevel(Path.cwd()) == real_parent.parent", "toplevel(parent) == real_parent.parent", other_repo_refused),
    ("ほかのリポジトリに作る", " or toplevel(Path.cwd()) != root:", ":", other_repo_refused),
    ("重なりを数えない", "sum(text.startswith(before, i) for i in range(len(text)))", "text.count(before)", overlapping),
    ("`..` を見ない", 'or ".." in path.parts', "", dots_refused),
    ("作業場所の symlink を見ない", "if candidate.is_symlink() or not candidate.is_dir():", "if not candidate.is_dir():", symlink_workdir),
    ("途中と書き先の symlink を見ない", "        if step.is_symlink():", "        if False:", symlink_inside),
    ("追跡を見ない", "if in_build and (reason :=", "if False and (reason :=", tracked_refused),
    ("既にあるファイルを書き換える", "if not overwrite and path.exists():", "if False:", existing_refused),
    ("代わりの文字を戻さない", "        text = text.replace(stand_in, real)", "        pass", stand_ins),
    ("2 回現れても置き換える", "if count != 1:", "if count == 0:", replace_all_or_nothing),
    ("組の形を見ない", "if any(len(g) != 2 or not", "if any(len(g) < 2 or not", replace_shape),
    ("その場で書く", "        os.replace(name, path)\n", "        path.write_bytes(data)\n        os.unlink(name)\n", hardlink),
    ("空の中身を書く", "if not args.body.strip():", "if False:", empty_refused),
]


def document_problems() -> list[str]:
    read = lambda rel: (PLUGIN / rel).read_text(encoding="utf-8")
    wants = {
        "references/formal-tlc.md": ["## モデルを写す・書く・直す", "… new <対象>", "… copy ", "… put ", "… replace ", "__TO__", "__NEXT__", "`＼`", "`｛`"],
        "agents/formal-checker.md": ["scripts/formal-workdir.py", "`＼`・`｛`"],
        "skills/spec-review/prompts/judge-common.md": ["`＼`", "`｛`"],
    }
    return [f"{rel} に {w} が無い" for rel, words in wants.items() for w in words if w not in read(rel)]


def main() -> int:
    fails = document_problems()
    with tempfile.TemporaryDirectory() as raw:
        root = Path(os.path.realpath(raw))
        for name, case in CASES.items():
            if not case(World(root / name, SCRIPTS)):
                fails.append(f"試料: {name}")
        source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        for i, (name, before, after, killer) in enumerate(MUTATIONS):
            if source.count(before) != 1:
                fails.append(f"壊す箇所が {source.count(before)} 回: {name}")
                continue
            mutated = root / f"mutated{i}"
            shutil.copytree(SCRIPTS, mutated, ignore=shutil.ignore_patterns("__pycache__"))
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            try:
                survived = killer(World(root / f"m{i}", mutated))
            except (OSError, IndexError):
                survived = False
            if survived:
                fails.append(f"変異が生き残った: {name} ← {killer.__name__}")
    for f in fails:
        print(f"NG: {f}")
    if not fails:
        print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
