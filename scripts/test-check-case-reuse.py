#!/usr/bin/env python3
"""check-case-reuse.py（#2084）の回帰テスト（変異テストを含む）。

本体は `plugins/spec-loop/scripts/check-case-reuse.py`。一時ディレクトリに本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）を作り、
`python3 -I` で本体を走らせる。守ること: 消した番号を別の中身で使うと 1・同じ中身で戻すと 0・`--since` の基準より前の使い回しは見ない・
後の版が置き換えた番号は消した扱いにならない・作業ツリーの使い回しも見る・版を重ねられない正本は 2・git でないと 2。
変異: 本体の判定を壊した写しで、上の試料のどれかが赤になる。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "spec-loop" / "scripts"
FAILS: list[str] = []


def expect(ok: bool, what: str) -> None:
    if not ok:
        FAILS.append(what)
        print(f"NG: {what}")


def table(*rows: tuple[str, str]) -> str:
    return "# 仕様\n\n## テストケース\n\n| テストケース | 内容 |\n| --- | --- |\n" + "".join(f"| {n} | {c} |\n" for n, c in rows)


class Repo:
    def __init__(self, base: Path, scripts: Path):
        self.root = base / "repo"
        self.root.mkdir()
        self.scripts = scripts
        self.env = dict(os.environ, HOME=str(base), GIT_CONFIG_GLOBAL=str(base / "gitconfig"), GIT_CONFIG_SYSTEM="/dev/null")
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            self.env.pop(k, None)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.root), *args], env=self.env, capture_output=True, text=True, check=True).stdout.strip()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run(self, *extra: str) -> tuple[int, str]:
        proc = subprocess.run([sys.executable, "-I", str(self.scripts / "check-case-reuse.py"), str(self.root), *extra],
                              env=self.env, capture_output=True, text=True)
        return proc.returncode, proc.stdout + proc.stderr


SPEC = "docs/v1/spec/f.md"


def scenarios(scripts: Path) -> dict[str, bool]:
    """試料ごとの判定（期待どおりなら True）。"""
    out: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)

        def fresh(name: str) -> Repo:
            d = t / name
            d.mkdir()
            return Repo(d, scripts)

        r = fresh("reuse")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        c1 = r.commit("v1")
        r.write(SPEC, table(("F1-1", "a")))
        c2 = r.commit("F1-2 を消す")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "まったく別")))
        r.commit("F1-2 を別の中身で使う")
        code, text = r.run()
        out["使い回しは 1 で番号を名指す"] = code == 1 and "F1-2" in text and "使い回している" in text
        code, _ = r.run("--since", c2)
        out["基準が消した後なら見ない（基準の時点に無い番号の追加は使い回しに数えない）"] = code == 0
        code, _ = r.run("--since", c1)
        out["基準が消す前なら見える"] = code == 1

        r = fresh("revert")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("v1")
        r.write(SPEC, table(("F1-1", "a")))
        r.commit("消す")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("同じ中身で戻す")
        out["同じ中身で戻すのは使い回しでない"] = r.run()[0] == 0

        r = fresh("worktree")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("v1")
        r.write(SPEC, table(("F1-1", "a")))
        r.commit("消す")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "別")))
        out["commit していない作業ツリーの使い回しも見る"] = r.run()[0] == 1

        r = fresh("replaced")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("v1")
        r.write("docs/v2/spec/f.md", table(("F1-1", "a"), ("F1-2", "b2")))
        r.commit("v2 が同じファイルを置き換える（番号は在り続ける）")
        out["後の版が置き換えた番号は消した扱いにならない"] = r.run()[0] == 0

        r = fresh("plain")
        r.write(SPEC, table(("F1-1", "a")))
        r.commit("v1")
        r.write(SPEC, table(("F1-1", "a"), ("F1-3", "c")))
        r.commit("足す")
        code, text = r.run()
        out["使い回しの無い履歴は 0"] = code == 0 and "使い回しは無い" in text

        r = fresh("broken")
        r.write(SPEC, table(("F1-1", "a")))
        r.commit("v1")
        shutil.rmtree(r.root / "docs")
        r.commit("正本を消す")
        out["正本のディレクトリが無ければ 2"] = r.run()[0] == 2
        out["--since が無い commit なら 2"] = r.run("--since", "deadbeef")[0] == 2

        r = fresh("ws")
        r.write(SPEC, table(("F1-1", "a  b")))
        r.write("docs/v1/spec/g.md", table(("F1-2", "x y")))
        r.commit("v1")
        r.write("docs/v1/spec/g.md", table(("F1-9", "z")))
        r.commit("F1-2 を消す")
        r.write("docs/v1/spec/g.md", table(("F1-9", "z"), ("F1-2", "x    y")))
        r.commit("空白だけ違う行で戻す")
        out["空白だけ違う行で戻すのは使い回しでない"] = r.run()[0] == 0

        r = fresh("arc")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("v1")
        shutil.rmtree(r.root / "docs")
        r.commit("正本のディレクトリごと消す")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "別の中身")))
        r.commit("置き直す")
        out["正本の版が無い時点を空として扱い、使い回しを見る"] = r.run()[0] == 1

        r = fresh("skip")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("v1")
        r.write(SPEC, table(("F1-1", "a")))
        r.write("docs/v01/spec/f.md", "x")
        r.commit("消す（同時に重ねられない版を置く）")
        r.git("rm", "-rq", "docs/v01")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "別")))
        r.commit("使い回す")
        code, text = r.run()
        out["重ねられない commit を飛ばした数を出す"] = "飛ばした commit 1 件" in text

        r = fresh("firstparent")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
        r.commit("v1")
        r.git("checkout", "-q", "-b", "side")
        r.write(SPEC, table(("F1-1", "a")))
        r.commit("枝で消す")
        r.write(SPEC, table(("F1-1", "a"), ("F1-2", "別")))
        r.commit("枝で使い回す")
        r.git("checkout", "-q", "main")
        r.git("merge", "-q", "--no-ff", "-m", "取り込む", "side")
        out["--first-parent は枝の中を歩かない"] = r.run()[0] == 0

        plain = t / "nogit"
        plain.mkdir()
        (plain / "docs" / "v1").mkdir(parents=True)
        proc = subprocess.run([sys.executable, "-I", str(scripts / "check-case-reuse.py"), str(plain)], capture_output=True, text=True,
                              env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(t)))
        out["git でなければ 2"] = proc.returncode == 2
    return out


# 変異: (名前, 置き換える前, 後)。どれも本体の判定を壊す
MUTATIONS = [
    ("消した番号を覚えない", "removed[number] = (name, row)", "pass"),
    ("中身の比べを外す", "if row != old:", "if True:"),
    ("消した後の中身が同じでも落とす", "if row != old:", "if row == row:"),
    ("基準の時点を出発点にしない", "states.append((f\"{sha[:8]}（基準）\", first))", "states.append((f\"{sha[:8]}（基準）\", {}))"),
    ("空白を畳まない", "return \" \".join(row.split())", "return row"),
    ("--first-parent を外す", "\"--first-parent\", ", ""),
    ("archive の失敗を重ねられないに読む", "        return {}\n    work", "        return None\n    work"),
    ("作業ツリーを見ない", "states.append((WORKTREE, cases_of(whole)))", "pass"),
]


def main() -> int:
    for what, ok in scenarios(SCRIPTS).items():
        expect(ok, what)
    base = (SCRIPTS / "check-case-reuse.py").read_text(encoding="utf-8")
    for name, old, new in MUTATIONS:
        expect(old in base, f"変異の対象が本体に無い: {name}")
        with tempfile.TemporaryDirectory() as tmp:
            mutated = Path(tmp) / "scripts"
            shutil.copytree(SCRIPTS, mutated, ignore=shutil.ignore_patterns("__pycache__"))
            (mutated / "check-case-reuse.py").write_text(base.replace(old, new, 1), encoding="utf-8")
            killed = not all(scenarios(mutated).values())
        expect(killed, f"変異が生き残った: {name}")
    if FAILS:
        print(f"{len(FAILS)} 件 NG")
        return 1
    print(f"OK（試料 {len(scenarios(SCRIPTS))} 件・変異 {len(MUTATIONS)} 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
