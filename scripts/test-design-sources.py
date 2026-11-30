#!/usr/bin/env python3
"""design-system の `design-sources.py`（索引の層 `参照` を、案件の `design/sources.csv` の `全体` の行の初期値にして出す。#1607）の回帰テスト。

    python3 scripts/test-design-sources.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/design-sources.py`）。同じ場所の `check-design-system.py`（spec-loop の見つけ方）・`domain-rules.py`（参照の書き方）と、
spec-loop の `external-profile.py`（外部の profile の読み方）・`merge-versions.py`（正本のディレクトリの名前）を読み込むので、
**一時ディレクトリに design-system と本物の spec-loop の写し（`.claude-plugin/` と `scripts/`）を並べ、`python3 -I` で走らせる**（隣の `spec-loop` を見つける形）。

見るもの（計画ファイル `docs/plans/issue-1607.md` の受入基準 B1〜B7）:

1. **出すものの形**（B2）——一時の git リポジトリに作った profile（タグつき）から、見出し `対象,参照,メモ` と層の行の順の `全体` の行。
   **本物の生成器（`build-outputs.py`）で作った索引（モードつき）をコミットしてタグを付けた試料でも 0 で、参照の行が全部出る**。
   **出した CSV を本物の spec-loop の `scaffold.py`（画面を持つ正本。`test-scaffold-screens.py` の試料）に置くと 0 で、画面を持つ機能の本文に全部の行が載る**（受入基準 1）。
2. **上書きしない**（B3）——`--write` は根の直下・`docs/` の下・名前を変えた正本のディレクトリの下に在れば（ファイル・ディレクトリ・シンボリックリンク）5 でバイトが変わらない。`design` がシンボリックリンク・ファイルでも 5。無ければ書いて 0（陽性対照）。
3. **名指さない案件では何も変わらない**（B4）——引数なしで 2 と案件の根が変わらない。spec-loop・screen-spec のスクリプトがこの本体の名前を持たない（植えた陽性対照で落ちる）。
4. **形に反する層で止まる**（B5）——見出し・`ID`・`要約`・`リンク`・改行・符号化した改行・書けない文字・同じ参照・形式の版で 4、層が無い・行が無いは 3、切れたリンクは 1、clone・タグで 4、引数で 2。
   止めたときは標準出力が空で、`--write` でも何も書かない。崩さない試料で 0（陽性対照）。
5. **読むだけ／書くのは 1 ファイル**（B6）——走らせた前後で clone の `git status --porcelain`・HEAD・`git for-each-ref` が変わらず、案件の根は `--write` で足した `design/sources.csv`（と `design/`）のほかは変わらず、
   写したプラグインに `__pycache__` ができない。
6. **本体の定数が `references/outputs.md` の「参照の層（#1607）」と一致し、作る側（`build-outputs.py` の `REFERENCE_LAYER`・`HEAD3`・`REF_*`・`FORMAT_VERSION`）と、
   spec-loop の `scaffold.py`（`DESIGN_PATH`・`DESIGN_COLUMNS`・`DESIGN_WHOLE`）と一致する**（B1。原本を崩すと不一致になる陽性対照つき）。
7. **依存の向き**（B7）——本体が読み込むのは `check-design-system.py`・`domain-rules.py` と spec-loop の `external-profile.py`・`merge-versions.py` だけ（platform-spec を読み込む行を植えた陽性対照で落ちる）。
8. **変異テスト**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなること。**変異の数は docstring の「守ること」の行の数以上**（手で数えない）。
   変異ごとに、壊す箇所が本体にちょうど 1 回現れることを先に確かめる。

**このテストは実環境を触らない。** `HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP`・`SPEC_PROFILE_CLONE`・`GIT_*` を子に渡さない。
git は `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で走らせる。ネットワークには出ない。
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "design-system"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
TARGET = "design-sources.py"
SOURCE = PLUGIN / "scripts" / TARGET
OUTPUTS_MD = PLUGIN / "references" / "outputs.md"
REPO = "acme/guide"
NAME = "acme-ds"
CANON = "design-system"
TMP_PREFIX = "design-sources-test-"
HEAD_OUT = "対象,参照,メモ\n"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load(REAL_REPO / "scripts" / "test-check-design-system.py", "test_check_design_system_for_design_sources")


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "SPEC_PROFILE_CLONE", "PYTHONDONTWRITEBYTECODE")
    env = {k: v for k, v in os.environ.items() if k not in drop and not k.startswith("GIT_")}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


def git(repo: Path, env: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                           "-c", "tag.gpgsign=false", *args], capture_output=True, text=True, env=env, timeout=60)


def stage(tmp: Path, script: str | None = None) -> Path:
    plugins = tmp / "plugins"
    shutil.copytree(PLUGIN, plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
    (plugins / "spec-loop").mkdir(parents=True)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
    if script is not None:
        (plugins / "design-system" / "scripts" / TARGET).write_text(script, encoding="utf-8")
    return plugins


# ---- 手で作る profile（タグごとに中身を替える）

PROFILE_OK = "層,形式の版,ファイル,重ねる先\n参照,1,references.csv,\n"
HEAD = "ID,要約,リンク\n"
TOKENS = f"tokens/{NAME}.tokens.json"
DARK = f"tokens/{NAME}.dark.tokens.json"
ROWS = [
    f"tokens,DTCG のトークン（既定のモード light）,{TOKENS}",
    f"tokens@dark,DTCG のトークン（モード dark）,{DARK}",
    "kit-css,描画キットの CSS,kit/kit.css",
    "kit-js,描画キットの描き方,kit/kit.js",
]
FILES = {TOKENS: "{}\n", DARK: "{}\n", "kit/kit.css": "/* */\n", "kit/kit.js": "// \n"}


def refs(*rows: str, head: str = HEAD) -> str:
    return head + "".join(r + "\n" for r in rows)


def line(tag: str, rid: str, summary: str, path: str) -> str:
    return f"全体,{REPO}@{tag}:{path},{summary}（デザインシステム {NAME} の {rid}）\n"


def want_ok(tag: str) -> str:
    return HEAD_OUT + "".join(line(tag, *r.split(",")) for r in ROWS)


# タグ → profile の中で変えるファイル（`profile.csv`・`references.csv`）と、リポジトリの根に足すファイル（`@` で始まる鍵）・消すファイル（値 None）
TAGS: dict[str, dict[str, str | None]] = {
    "ok": {},
    "broken": {"@kit/kit.js": None},
    "head": {"references.csv": "ID,要約,リンク,種類\n" + "".join(r + ",x\n" for r in ROWS)},
    "blankhead": {"references.csv": "\n\n" + refs(*ROWS)},
    "id": {"references.csv": refs(*ROWS, "figma,Figma のライブラリ,kit/kit.css")},
    "summary": {"references.csv": refs(ROWS[0].replace("DTCG のトークン（既定のモード light）", " "), *ROWS[1:])},
    "link": {"references.csv": refs(ROWS[0], ROWS[1], "kit-css,描画キットの CSS, ", ROWS[3])},
    "newline": {"references.csv": refs(ROWS[0].replace("トークン（既定", "トークン （既定"), *ROWS[1:])},
    "encnl": {"references.csv": refs(*ROWS[:3], ROWS[3] + "%0A")},
    "tick": {"references.csv": refs(*ROWS[:3], "kit-js,描画キットの描き方,kit/a`b.js"), "@kit/a`b.js": "// \n"},
    "backslash": {"references.csv": refs(*ROWS[:3], "kit-js,描画キットの描き方,kit/a\\b.js"), "@kit/a\\b.js": "// \n"},
    "space": {"references.csv": refs(ROWS[0], "kit-css,描画キットの CSS,kit/kit.css#a", "kit-js,描画キットの描き方,kit/kit.css#a%20")},
    "dup": {"references.csv": refs(*ROWS[:3], "kit-js,描画キットの描き方,kit/./kit.css")},
    "fmt2": {"profile.csv": PROFILE_OK.replace("参照,1,", "参照,2,")},
    "nolayer": {"profile.csv": "層,形式の版,ファイル,重ねる先\n部品,1,references.csv,\n"},
    "empty": {"references.csv": HEAD},
    "url": {"references.csv": refs(*ROWS, "tokens@print,Figma の印刷用,https://www.figma.com/design/abc?node-id=1-1")},
}


def make_guide(tmp: Path, env: dict) -> Path:
    repo = tmp / "guide"
    repo.mkdir()
    git(repo, env, "init", "-q")
    for tag, changes in TAGS.items():
        for p in list(repo.iterdir()):
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        files: dict[str, str | None] = {f"spec-profile/{NAME}/profile.csv": PROFILE_OK, f"spec-profile/{NAME}/references.csv": refs(*ROWS), **FILES}
        for key, text in changes.items():
            files[key[1:] if key.startswith("@") else f"spec-profile/{NAME}/{key}"] = text
        for rel, text in files.items():
            if text is None:
                continue
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        for args in (("add", "-A"), ("commit", "-q", "--allow-empty", "-m", tag), ("tag", tag)):
            r = git(repo, env, *args)
            if r.returncode != 0:
                raise RuntimeError(f"git {args}: {r.stderr}")
    return repo


class World:
    """手で作った profile の clone と、案件の根（`CLAUDE.md` に clone の行）を一度だけ作る。"""

    def __init__(self) -> None:
        self.dir = tempfile.TemporaryDirectory(prefix=TMP_PREFIX)
        self.tmp = Path(self.dir.name)
        self.env = clean_env(self.tmp)
        self.guide = make_guide(self.tmp, self.env)
        self.project = self.tmp / "project"
        self.project.mkdir()
        (self.project / "CLAUDE.md").write_text(f"# 案件\n\n外部の profile の clone: {REPO} {self.guide}\n", encoding="utf-8")
        self.bare = self.tmp / "bare"  # clone の行を持たない案件の根
        self.bare.mkdir()

    def run(self, plugins: Path, args: list[str], cwd: Path | None = None, project: Path | None = None) -> subprocess.CompletedProcess:
        proj = project or self.project
        args = [a.replace("{clone}", str(self.guide)).replace("{project}", str(proj)).replace("{bare}", str(self.bare)) for a in args]
        return subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), *args],
                              capture_output=True, text=True, env=self.env, cwd=str(cwd or self.tmp), timeout=120)

    def close(self) -> None:
        self.dir.cleanup()


def P(tag: str) -> list[str]:
    """案件の根の CLAUDE.md の行で clone を探す形の引数。"""
    return [REPO, NAME, tag, "--project", "{project}"]


# (名前, 引数, 期待する終了コード, 含むべき文字列（標準出力と標準エラー）, 標準出力に含んではならない文字列, cwd を案件の根にするか)
CASES: list[tuple[str, list[str], int, str, str, bool]] = [
    ("初期値の行", P("ok"), 0, want_ok("ok"), "", False),
    ("見出しの前の空の行", P("blankhead"), 0, want_ok("blankhead"), "", False),
    ("URL のリンク", P("url"), 0, "全体,https://www.figma.com/design/abc?node-id=1-1,Figma の印刷用（デザインシステム acme-ds の tokens@print）\n", "", False),
    ("切れたリンク", P("broken"), 1, "切れたリンクがある——出さない: kit-js: kit/kit.js（ファイルがその時点に無い）", "全体", False),
    ("見出し", P("head"), 4, "形式の版 1 の `ID,要約,リンク` でない", "全体", False),
    ("ID の形", P("id"), 4, "ID 'figma' は形の外", "全体", False),
    ("要約が空", P("summary"), 4, "tokens の 要約 が空", "全体", False),
    ("リンクが空", P("link"), 4, "kit-css の リンク が空", "全体", False),
    ("行の区切りの文字", P("newline"), 4, "tokens の 要約 が改行を含む", "全体", False),
    ("符号化した改行", P("encnl"), 4, "kit-js の リンク が百分率で符号化した改行を含む", "全体", False),
    ("書けない文字", P("tick"), 4, "kit-js の参照", "全体", False),
    ("バックスラッシュ", P("backslash"), 4, "kit-js の参照", "全体", False),
    ("前後の空白", P("space"), 4, "kit-js の参照 'acme/guide@space:kit/kit.css#a ' の前後に空白がある", "全体", False),
    ("同じ参照", P("dup"), 4, "kit-js の参照 'acme/guide@dup:kit/kit.css' が前の行と同じ", "全体", False),
    ("形式の版が範囲の外", P("fmt2"), 4, "受け付ける範囲（1 以上 2 未満）の外", "全体", False),
    ("層が無い", P("nolayer"), 3, "参照の層が無い", "全体", False),
    ("行が無い", P("empty"), 3, "参照の層に行が無い", "全体", False),
    ("タグが無い", P("v9"), 4, "タグ v9 が無い", "全体", False),
    ("引数の clone", [REPO, NAME, "ok", "--clone", "{clone}", "--project", "{bare}"], 0, "出所: 引数 --clone", "", False),
    ("clone が見つからない", [REPO, NAME, "ok", "--project", "{bare}"], 4, "手元の clone が見つからない", "全体", False),
    ("案件の根の既定は今のディレクトリ", [REPO, NAME, "ok"], 0, "CLAUDE.md の `外部の profile の clone:` の行", "", True),
    ("案件の根を名指す", [REPO, NAME, "ok", "--project", "{project}"], 0, "CLAUDE.md の `外部の profile の clone:` の行", "", False),
    ("リポジトリの形", ["guide", NAME, "ok"], 2, "`<持ち主>/<リポジトリ>` の形", "", False),
    ("名前の形", [REPO, "a/b", "ok", "--project", "{project}"], 2, "デザインシステムの名前は", "", False),
    ("名前が ..", [REPO, "..", "ok", "--project", "{project}"], 2, "デザインシステムの名前は", "", False),
    ("タグの形", [REPO, NAME, "a..b", "--project", "{project}"], 2, "タグの名前が git の参照の名前に使えない形", "", False),
    ("名指さない", [], 2, "usage:", "", True),
    ("引数が足りない", [REPO, NAME], 2, "usage:", "", False),
    ("--write が 2 つ", [*P("ok"), "--write", "--write"], 2, "--write は 1 度だけ", "", False),
]


def tree_state(root: Path) -> dict[str, bytes | str | None]:
    out: dict[str, bytes | str | None] = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if ".git" in rel.parts:
            continue
        out[str(rel)] = ("->" + os.readlink(p)) if p.is_symlink() else (p.read_bytes() if p.is_file() else None)
    return out


def check_case(world: World, plugins: Path, case) -> str | None:
    name, args, code, want, forbid, in_project = case
    before = tree_state(world.project)
    proc = world.run(plugins, args, world.project if in_project else None)
    out = proc.stdout + proc.stderr
    if proc.returncode != code or want not in out or (forbid and forbid in proc.stdout):
        return f"{name}: 終了コード {proc.returncode}（期待 {code}）。出力の末尾: {out[-600:]!r}"
    if code != 0 and proc.stdout:
        return f"{name}: 止めたのに標準出力に出した: {proc.stdout[:200]!r}"
    if tree_state(world.project) != before:
        return f"{name}: --write を付けていないのに案件の根が変わった"
    if code != 0 and args and "--write" not in args:  # 止める試料は --write を付けても何も書かない
        wrote = world.run(plugins, [*args, "--write"], world.project if in_project else None)
        if wrote.returncode != code or tree_state(world.project) != before:
            return f"{name}: --write で {wrote.returncode}（期待 {code}）か、案件の根が変わった"
    return None


def test_cases(world: World) -> list[str]:
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        plugins = stage(Path(d))
        failures = [f for f in (check_case(world, plugins, c) for c in CASES) if f]
    print(f"  試料: {len(CASES)} 件")
    return failures


# ---- 書く（上書きしない）

def fresh_project(tmp: Path, world: World, name: str, claude: str = "") -> Path:
    project = tmp / name
    project.mkdir()
    (project / "CLAUDE.md").write_text(f"# 案件\n\n外部の profile の clone: {REPO} {world.guide}\n{claude}", encoding="utf-8")
    return project


# (名前, CLAUDE.md に足す行, 置くもの {パス: 中身（None はディレクトリ、"->x" はシンボリックリンク）}, 期待する終了コード)
WRITES: list[tuple[str, str, dict[str, str | None], int]] = [
    ("無ければ書く", "", {}, 0),
    ("design/ はあるが sources.csv が無い", "", {"design/README.md": "メモ\n"}, 0),
    ("根の直下に在る", "", {"design/sources.csv": "対象,参照,メモ\n全体,x.json,手で書いた\n"}, 5),
    ("docs の下に在る", "", {"docs/design/sources.csv": "対象,参照,メモ\n全体,x.json,手で書いた\n"}, 5),
    ("名前を変えた正本の下に在る", f"正本のディレクトリ: {CANON}\n", {f"{CANON}/design/sources.csv": "対象,参照,メモ\n"}, 5),
    ("ディレクトリで在る", "", {"design/sources.csv": None}, 5),
    ("シンボリックリンクで在る", "", {"design/sources.csv": "->../elsewhere.csv"}, 5),
    ("docs の下に切れたシンボリックリンクで在る", "", {"docs/design/sources.csv": "->../../elsewhere.csv"}, 5),
    ("design がシンボリックリンク", "", {"elsewhere/x": "x\n", "design": "->elsewhere"}, 5),
    ("design がファイル", "", {"design": "x\n"}, 5),
    ("正本のディレクトリの行が 2 本", f"正本のディレクトリ: {CANON}\n正本のディレクトリ: docs\n", {}, 2),
]


def place(project: Path, files: dict[str, str | None]) -> None:
    for rel, text in files.items():
        target = project / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if text is None:
            target.mkdir()
        elif text.startswith("->"):
            target.symlink_to(text[2:])
        else:
            target.write_text(text, encoding="utf-8")


def check_write(world: World, plugins: Path, tmp: Path, case) -> str | None:
    name, claude, files, code = case
    project = fresh_project(tmp, world, f"w-{WRITES.index(case)}", claude)
    place(project, files)
    before = tree_state(project)
    proc = world.run(plugins, [*P("ok"), "--write"], project=project)
    out = proc.stdout + proc.stderr
    if proc.returncode != code:
        return f"{name}: 終了コード {proc.returncode}（期待 {code}）: {out[-500:]!r}"
    if proc.stdout:
        return f"{name}: --write で標準出力に出した: {proc.stdout[:200]!r}"
    after = tree_state(project)
    if code != 0:
        return None if after == before else f"{name}: 書かないはずが案件の根が変わった"
    added = {k: v for k, v in after.items() if before.get(k, "なし") != v}
    want = {"design/sources.csv": want_ok("ok").encode("utf-8")}
    if "design" not in before:
        want["design"] = None
    if added != want:
        return f"{name}: 足したものが違う: {sorted(added)}（期待 {sorted(want)}）"
    again = world.run(plugins, [*P("ok"), "--write"], project=project)  # 2 度目は上書きしない
    if again.returncode != 5 or tree_state(project) != after:
        return f"{name}: 2 度目の --write が {again.returncode}（期待 5）か、書き換えた"
    return None


def test_subdir(world: World, script: str | None = None) -> list[str]:
    """git の作業ツリーの根の下（`docs/`）を案件の根にして --write すると、1 つも書かずに 2。根を名指せば書く（陽性対照）。"""
    failures = []
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        plugins = stage(tmp / "stage", script)
        project = fresh_project(tmp, world, "repo")
        (project / "docs").mkdir()
        git(project, world.env, "init", "-q")
        before = tree_state(project)
        sub = world.run(plugins, [REPO, NAME, "ok", "--clone", "{clone}", "--write"], cwd=project / "docs")
        if sub.returncode != 2 or tree_state(project) != before or "根でない" not in sub.stderr:
            failures.append(f"根の下から --write: {sub.returncode}（期待 2）か、書いた: {sub.stderr[-300:]!r}")
        named = world.run(plugins, [REPO, NAME, "ok", "--clone", "{clone}", "--project", str(project / "docs"), "--write"])
        if named.returncode != 2 or tree_state(project) != before:
            failures.append(f"根の下を --project で名指して --write: {named.returncode}（期待 2）か、書いた")
        top = world.run(plugins, [REPO, NAME, "ok", "--clone", "{clone}", "--write"], cwd=project)
        if top.returncode != 0 or (project / "design" / "sources.csv").read_text(encoding="utf-8") != want_ok("ok"):
            failures.append(f"陽性対照: 根で --write して書かない: {top.returncode} {top.stderr[-300:]!r}")
    return failures


def test_writes(world: World, script: str | None = None, only: list[str] | None = None) -> list[str]:
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        plugins = stage(tmp / "stage", script)
        cases = [c for c in WRITES if only is None or c[0] in only]
        failures = [f for f in (check_write(world, plugins, tmp, c) for c in cases) if f]
    if only is None:
        print(f"  書く試料: {len(WRITES)} 件")
    return failures


# ---- 本物の生成器の索引と、本物の scaffold

def build_guide(tmp: Path, env: dict, plugins: Path) -> tuple[Path, str]:
    """本物の build-outputs.py で、モード（light・dark）のあるデザインシステムの索引を作り、コミットして release-v1 を付ける。"""
    files = T.base(SET=T.DARK)
    repo = tmp / "repo"
    canon = repo / CANON
    canon.mkdir(parents=True)
    (repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
    for rel, text in files.items():
        target = canon / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    built = subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / "build-outputs.py"), str(canon)],
                           capture_output=True, text=True, env=env, timeout=180)
    if built.returncode != 0:
        raise RuntimeError(f"本物の生成器: {built.returncode} {(built.stdout + built.stderr)[-500:]}")
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "v1"), ("tag", "release-v1")):
        r = git(repo, env, *args)
        if r.returncode != 0:
            raise RuntimeError(f"git {args}: {r.stderr[-300:]}")
    index = (repo / "spec-profile" / NAME / "references.csv").read_text(encoding="utf-8")
    return repo, index


def test_real_index() -> list[str]:
    """build-outputs.py で作った索引から、層 `参照` の全部の行が `全体` の行になり（B2）、本物の scaffold がそれを通して本文に載せる（受入基準 1）。"""
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        env = clean_env(tmp)
        plugins = stage(tmp)
        try:
            repo, index = build_guide(tmp, env, plugins)
        except RuntimeError as e:
            return [str(e)]
        rows = [r.split(",", 2) for r in index.splitlines()[1:]]
        want = HEAD_OUT + "".join(f"全体,{REPO}@release-v1:{link},{summary}（デザインシステム {NAME} の {rid}）\n" for rid, summary, link in rows)
        if len(rows) != 4 or not any(rid.startswith("tokens@") for rid, _, _ in rows):
            failures.append(f"本物の生成器の索引の参照の行が少ない: {index!r}")
        proc = subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), REPO, NAME, "release-v1", "--clone", str(repo),
                               "--project", str(tmp)], capture_output=True, text=True, env=env, timeout=120)
        if proc.returncode != 0 or proc.stdout != want:
            return failures + [f"本物の生成器の索引: {proc.returncode}\n{proc.stdout}\n---- 期待:\n{want}\n{proc.stderr[-400:]}"]
        failures += scaffold_accepts(tmp, proc.stdout)
        # 陽性対照: 索引が指す描画キットを消すと、切れたリンクで 1（何も出さない）
        for args in (("rm", "-q", "kit/kit.js"), ("commit", "-q", "-m", "drop"), ("tag", "release-v2")):
            git(repo, env, *args)
        broken = subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), REPO, NAME, "release-v2", "--clone", str(repo),
                                 "--project", str(tmp)], capture_output=True, text=True, env=env, timeout=120)
        if broken.returncode != 1 or broken.stdout or "kit-js: kit/kit.js" not in broken.stderr:
            failures.append(f"本物の生成器の索引の陽性対照（描画キットを消す）: {broken.returncode} {(broken.stdout + broken.stderr)[-400:]!r}")
    print("  本物の生成器の索引: release-v1・release-v2")
    return failures


def scaffold_accepts(tmp: Path, text: str) -> list[str]:
    """出した CSV を、本物の spec-loop の scaffold.py（画面を持つ正本）の `design/sources.csv` に置くと 0 で、画面を持つ機能の本文に全部の行が載る。
    陽性対照: 出した参照の 1 行にバッククォートを入れると、同じ scaffold が 1 で止まる（検査が効いている）。"""
    scr = load(REAL_REPO / "scripts" / "test-scaffold-screens.py", "test_scaffold_screens_for_design_sources")
    rows = [r.split(",", 2) for r in text.splitlines()[1:]]
    want = [f"- 全体: `{ref}`（{memo}）" for _, ref, memo in rows]
    w = scr.World(tmp / "scaffold-ok", scr.base())
    w.design(text)
    code, out = w.scaffold()
    if code != 0:
        return [f"本物の scaffold が出した CSV を通さない: exit={code}: {out[-600:]}"]
    failures = []
    for fid in ("F-001", "F-002"):
        section = scr.refs_section(w.body(fid))
        if scr.DESIGN_NOTE not in section or any(line not in section for line in want):
            failures.append(f"本物の scaffold の {fid} の本文に、出した行が全部は載らない:\n{section}")
    bad = scr.World(tmp / "scaffold-bad", scr.base())
    bad.design(text.replace(":kit/kit.css,", ":kit/kit`.css,", 1))
    code, out = bad.scaffold()
    if code != 1 or "バッククォート" not in out:
        failures.append(f"陽性対照: バッククォートを入れた CSV を本物の scaffold が止めない: exit={code}: {out[-400:]}")
    return failures


# ---- 読むだけ

def clone_state(world: World) -> tuple:
    return tuple(git(world.guide, world.env, *a).stdout for a in (("status", "--porcelain"), ("rev-parse", "HEAD"), ("for-each-ref",)))


def test_read_only(world: World, script: str | None = None) -> list[str]:
    failures = []
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        plugins = stage(Path(d) / "stage", script)
        before = (clone_state(world), tree_state(world.guide), tree_state(world.project))
        for args in (P("ok"), P("broken"), P("id"), [REPO, NAME, "ok", "--clone", "{clone}", "--project", "{bare}"]):
            world.run(plugins, args)
        after = (clone_state(world), tree_state(world.guide), tree_state(world.project))
        if before != after:
            failures.append("読むだけ: clone か案件の根が変わった")
        project = fresh_project(Path(d), world, "w")
        world.run(plugins, [*P("ok"), "--write"], project=project)
        if clone_state(world) != before[0]:
            failures.append("--write: clone が変わった")
        caches = sorted(str(p.relative_to(plugins)) for p in plugins.rglob("__pycache__"))
        if caches:
            failures.append(f"読むだけ: 写したプラグインに __pycache__ ができた: {caches}")
    return failures


# ---- 名指さない案件では何も変わらない（spec-loop・screen-spec は呼ばない）

def callers(roots: list[Path]) -> list[str]:
    """プラグインの全部のファイル（スキル・references・スクリプト・雛形。`__pycache__` を除く）のうち、本体の名前を持つもの。"""
    return sorted(str(p) for root in roots for p in root.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and TARGET.encode() in p.read_bytes())


def test_not_named(world: World | None = None) -> list[str]:
    failures = []
    found = callers([SPEC_LOOP, SCREEN_SPEC])
    if found:
        failures.append(f"spec-loop・screen-spec が本体の名前を持つ: {found}")
    # 陽性対照: 一時ディレクトリのスキルの文書に名前を植えると、同じ callers() が見つける
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        planted = Path(d) / "skills" / "scaffold" / "SKILL.md"
        planted.parent.mkdir(parents=True)
        planted.write_text(f"`{TARGET} --write` を走らせる\n", encoding="utf-8")
        if callers([Path(d)]) != [str(planted)]:
            failures.append("陽性対照: スキルの文書に名前を植えても callers() が見つけない")
    # 陽性対照: 引数が無いときに今のディレクトリ（案件の根）へ書く本体を、試料「名指さない」が落とす
    if world is not None:
        source = SOURCE.read_text(encoding="utf-8")
        old = "    args = list(argv)\n"
        planted_src = source.replace(old, old + "    if not args:\n        Path(\"design\").mkdir(exist_ok=True)\n        Path(\"design/sources.csv\").write_text(\"x\")\n", 1)
        with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
            plugins = stage(Path(d), planted_src)
            case = next(c for c in CASES if c[0] == "名指さない")
            if source.count(old) != 1 or check_case(world, plugins, case) is None:
                failures.append("陽性対照: 引数が無いときに案件の根へ書く本体を、試料「名指さない」が落とさない")
            for p in (world.project / "design" / "sources.csv", world.project / "design"):  # 植えた本体が書いたものを片付ける
                if p.is_file():
                    p.unlink()
                elif p.is_dir():
                    p.rmdir()
    return failures


# ---- 原本と写し

def section(text: str, heading: str) -> str:
    start = text.index(heading)
    rest = text[start + len(heading):]
    m = re.search(r"\n#{1,3} ", rest)
    return rest[: m.start()] if m else rest


def refs_of(outputs: str) -> dict:
    sec = section(outputs, "### 参照の層（#1607）")
    table = [ln for ln in sec.splitlines() if ln.startswith("| `")]
    columns = [re.match(r"\| `([^`]+)`", ln).group(1) for ln in table if not ln.startswith("| `参照` |")]
    id_cell = next(ln for ln in table if ln.startswith("| `ID` |")).split("|")[2]
    ids = tuple(re.findall(r"`([^`]+)`", id_cell.split("のどれか")[0]))
    rng = next(ln for ln in table if ln.startswith("| `参照` |")).split("|")
    low, high = re.search(r"`([^`]+)`", rng[2]).group(1), re.search(r"`([^`]+)`", rng[3]).group(1)
    out_head = re.search(r"見出し `([^`]+)`", sec).group(1)
    return {"columns": columns, "ids": ids, "range": (low, high), "out_head": out_head}


def compare(refs: dict, mod, build, scf) -> list[str]:
    p = []
    if refs["columns"] != mod.COLUMNS:
        p.append(f"列: 原本 {refs['columns']} / 本体 {mod.COLUMNS}")
    plain = [i for i in refs["ids"] if "<" not in i]
    moded = [i for i in refs["ids"] if "<" in i]
    if not plain or not moded or not all(mod.ID_RE.fullmatch(i) for i in plain) or not all(mod.ID_RE.fullmatch(i.split("@")[0] + "@dark") for i in moded):
        p.append(f"ID の形: 原本 {refs['ids']} を本体の {mod.ID_RE.pattern} が受けない")
    if mod.ID_RE.fullmatch("figma") or mod.ID_RE.fullmatch("tokens@"):
        p.append(f"ID の形: 本体の {mod.ID_RE.pattern} が形の外を受ける")
    made = {build.REF_TOKENS, build.REF_KIT_CSS, build.REF_KIT_JS}
    if set(plain) != made or any(not i.startswith(build.REF_TOKENS + "@") for i in moded):
        p.append(f"ID の形: 原本 {refs['ids']} / 作る側 {sorted(made)}・{build.REF_TOKENS}@<モード>")
    if refs["range"] != mod.FORMAT_RANGE:
        p.append(f"形式の版の範囲: 原本 {refs['range']} / 本体 {mod.FORMAT_RANGE}")
    low, high = mod.FORMAT_RANGE
    if build.FORMAT_VERSION != low or low == high:
        p.append(f"作る側の形式の版 {build.FORMAT_VERSION} が範囲 {mod.FORMAT_RANGE} の下限でない")
    if build.REFERENCE_LAYER != mod.LAYER or build.HEAD3 != mod.COLUMNS:
        p.append(f"作る側の層 {build.REFERENCE_LAYER}・{build.HEAD3} / 本体 {mod.LAYER}・{mod.COLUMNS}")
    if refs["out_head"].split(",") != mod.SOURCES_COLUMNS:
        p.append(f"出す見出し: 原本 {refs['out_head']} / 本体 {mod.SOURCES_COLUMNS}")
    if tuple(mod.SOURCES_COLUMNS) != tuple(scf.DESIGN_COLUMNS) or mod.WHOLE != scf.DESIGN_WHOLE or mod.SOURCES_PATH != scf.DESIGN_PATH:
        p.append(f"scaffold の写し: 本体 {mod.SOURCES_COLUMNS}・{mod.WHOLE}・{mod.SOURCES_PATH} / scaffold {scf.DESIGN_COLUMNS}・{scf.DESIGN_WHOLE}・{scf.DESIGN_PATH}")
    if tuple(sorted(mod.FORBIDDEN)) != scf.FORBIDDEN or not scf.FORBIDDEN:
        p.append(f"書けない文字: 本体 {mod.FORBIDDEN} / scaffold {scf.FORBIDDEN}")
    return p


def scaffold_constants():
    """scaffold.py を読み込まずに、定数の行だけを読む（読み込むと spec-loop の決まりを全部読む）。"""
    text = (SPEC_LOOP / "scripts" / "scaffold.py").read_text(encoding="utf-8")

    class C:
        DESIGN_PATH = re.search(r'^DESIGN_PATH = "([^"]+)"', text, re.M).group(1)
        DESIGN_COLUMNS = tuple(re.findall(r'"([^"]+)"', re.search(r"^DESIGN_COLUMNS = \(([^)]*)\)", text, re.M).group(1)))
        DESIGN_WHOLE = re.search(r'^DESIGN_WHOLE = "([^"]+)"', text, re.M).group(1)
        # read_design が `参照` に拒む文字（`elif "`" in ref or "\\" in ref or …:` の行の 1 文字ずつ）
        FORBIDDEN = tuple(sorted(ch.encode().decode("unicode_escape") for ch in re.findall(
            r'"(\\\\|[^"\\])" in ref', next(ln for ln in text.splitlines() if " in ref or " in ln and "elif" in ln))))
    return C


def test_copies() -> list[str]:
    mod = load(SOURCE, "design_sources_under_test")
    build = load(PLUGIN / "scripts" / "build-outputs.py", "build_outputs_for_design_sources")
    scf = scaffold_constants()
    outputs = OUTPUTS_MD.read_text(encoding="utf-8")
    failures = compare(refs_of(outputs), mod, build, scf)
    # 陽性対照: 原本を崩すと不一致になる
    for label, old, new in (("ID の形", "| `ID` | `tokens`・`tokens@<モード>`・`kit-css`・`kit-js`", "| `ID` | `tokens`・`tokens@<モード>`・`kit-css`・`kit-js`・`figma`"),
                            ("列", "| `リンク` | 生成物のファイル", "| `場所` | 生成物のファイル"),
                            ("形式の版", "| `参照` | `1` | `2` |", "| `参照` | `1` | `3` |"),
                            ("出す見出し", "見出し `対象,参照,メモ`", "見出し `対象,参照,備考`")):
        if outputs.count(old) != 1:
            failures.append(f"陽性対照（{label}）: 崩す箇所が原本に {outputs.count(old)} 回")
            continue
        try:
            broken = compare(refs_of(outputs.replace(old, new)), mod, build, scf)
        except (StopIteration, AttributeError, ValueError):
            broken = ["読めない"]
        if not broken:
            failures.append(f"陽性対照（{label}）: 原本を崩しても一致と言う")
    return failures


# ---- 依存の向き

LOAD_RE = re.compile(r"_load\(\s*\"[^\"]+\",\s*([^)]+)\)")


def loaded(source: str) -> set[str]:
    return {re.findall(r"\"([^\"]+\.py)\"", arg)[-1] if re.findall(r"\"([^\"]+\.py)\"", arg) else arg.strip() for arg in LOAD_RE.findall(source)}


def test_dependency() -> list[str]:
    source = SOURCE.read_text(encoding="utf-8")
    want = {"check-design-system.py", "domain-rules.py", "external-profile.py", "merge-versions.py"}
    failures = []
    if loaded(source) != want:
        failures.append(f"依存の向き: 読み込む先 {loaded(source)}（期待 {want}）")
    for word in ("platform-spec", "screen-spec"):
        if word in source.split('"""', 2)[2]:
            failures.append(f"依存の向き: 本体（docstring の外）が {word} の名前を持つ")
    planted = source + '\nx = _load("p", HERE.parent.parent / "platform-spec" / "scripts" / "profile-layers.py")\n'
    if loaded(planted) == want:
        failures.append("依存の向きの陽性対照: platform-spec を読み込む行を植えても見つけない")
    return failures


# ---- 変異

def test_exclusive(script: str | None = None) -> list[str]:
    """書く前の確かめの後に作られたファイルを上書きしない（排他の作成）。確かめが「無い」と見る案件の根を渡して、在るファイルに当てる。"""
    source = script if script is not None else SOURCE.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        path = Path(d) / TARGET
        path.write_text(source, encoding="utf-8")
        mod = load(path, "design_sources_exclusive")

        class Racy(type(Path())):  # 確かめの時点では無かった（その後に作られた）ことにする
            def exists(self, *a, **k):
                return False

            def is_symlink(self):
                return False

        class VM:
            class CanonDirError(Exception):
                pass

            @staticmethod
            def canon_dir(_):
                return "docs"
        project = Racy(d) / "project"
        (Path(d) / "project" / "design").mkdir(parents=True)
        target = Path(d) / "project" / "design" / "sources.csv"
        target.write_text("手で書いた\n", encoding="utf-8")
        try:
            mod.write(VM, project, "対象,参照,メモ\n")
            raised = False
        except mod.Exists:
            raised = True
        if not raised or target.read_text(encoding="utf-8") != "手で書いた\n":
            return ["排他の作成: 確かめの後に作られたファイルを上書きした（か、5 で止めない）"]
    return []


def caught(world: World, mutated: str, names: list[str]) -> bool:
    if names == ["排他の作成"]:
        return bool(test_exclusive(mutated))
    if names == ["根の下"]:
        return bool(test_subdir(world, mutated))
    if names == ["読むだけ"]:
        return bool(test_read_only(world, mutated))
    writes = [n for n in names if n in {c[0] for c in WRITES}]
    if writes:
        return bool(test_writes(world, mutated, writes))
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        plugins = stage(Path(d), mutated)
        by_name = {c[0]: c for c in CASES}
        return any(check_case(world, plugins, by_name[n]) for n in names)


# docstring の「守ること」の行と同じ順の変異（1 行に 2 本のものもある）。(名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, list[str]]] = [
    ("層が無いのを 4 にする", '        raise Missing(f"デザインシステム {name}', '        raise Stop(f"デザインシステム {name}', ["層が無い"]),
    ("行が無いのを通す", "    if not layer.rows:\n", "    if False:\n", ["行が無い"]),
    ("見出しを見ない", "            if head != COLUMNS:", "            if False:", ["見出し"]),
    ("見出しの前の空の行を飛ばさない", "if any(cell.strip() for cell in row)), [])", "if True), [])", ["見出しの前の空の行"]),
    ("ID の形を見ない", "        if not ID_RE.fullmatch(rid):", "        if False:", ["ID の形"]),
    ("要約の空を通す", '        if not row["要約"].strip():', "        if False:", ["要約が空"]),
    ("リンクの空を通す", '        if not row["リンク"].strip():', "        if False:", ["リンクが空"]),
    ("改行を見ない", "            if has_newline(value):\n", "            if False:\n", ["行の区切りの文字"]),
    ("符号化した改行を通す", '            if column == "リンク" and has_newline(unquote(value)):', "            if False:", ["符号化した改行"]),
    ("前後の空白を通す", "        if ref != ref.strip():", "        if False:", ["前後の空白"]),
    ("書けない文字を通す", "        if any(ch in ref for ch in FORBIDDEN) or dr.has_newline(ref):", "        if False:", ["書けない文字"]),
    ("バックスラッシュを書ける文字にする", 'FORBIDDEN = ("`", "\\\\")', 'FORBIDDEN = ("`",)', ["バックスラッシュ"]),
    ("同じ参照を通す", "        if ref in seen:", "        if False:", ["同じ参照"]),
    ("形式の版の範囲を広げる", 'FORMAT_RANGE = ("1", "2")', 'FORMAT_RANGE = ("1", "3")', ["形式の版が範囲の外"]),
    ("切れたリンクを通す", "    if broken:\n", "    if False:\n", ["切れたリンク"]),
    ("メモに ID を載せない", 'MEMO = "{summary}（デザインシステム {name} の {rid}）"', 'MEMO = "{summary}（デザインシステム {name}）"', ["初期値の行"]),
    ("参照にタグを載せない", "        ref = dr.reference(repo, tag, row[\"リンク\"], files, ext._safe_rel)",
     "        ref = dr.reference(repo, 'HEAD', row[\"リンク\"], files, ext._safe_rel)", ["初期値の行"]),
    ("--write なしでも書く", "        if do_write:\n            vm =", "        if True:\n            vm =", ["初期値の行"]),
    # 「根の直下を見ない」は変異にしない——根の直下に在れば、排他の作成が同じ 5 で止める（等価の変異）。下の「排他でなく作る」が排他の作成を見る
    ("正本のディレクトリの下を見ない", '    for rel in (f"{canon}/{SOURCES_PATH}", SOURCES_PATH):', "    for rel in (SOURCES_PATH,):", ["docs の下に在る", "名前を変えた正本の下に在る"]),
    ("シンボリックリンクを見落とす", "        if path.exists() or path.is_symlink():", "        if path.exists():", ["docs の下に切れたシンボリックリンクで在る"]),
    ("design のシンボリックリンクを通す", "    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):",
     "    if folder.exists() and not folder.is_dir():", ["design がシンボリックリンク"]),
    ("design のファイルを通す", "    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):", "    if folder.is_symlink():", ["design がファイル"]),
    ("排他でなく作る", 'with open(target, "x", encoding="utf-8", newline="")', 'with open(target, "w", encoding="utf-8", newline="")', ["排他の作成"]),
    ("根の下でも書く", "    if top.returncode == 0 and Path(top.stdout.strip()).resolve() != project.resolve():", "    if False:", ["根の下"]),
    ("引数の clone を渡さない", "ext.find_clone(repo, clone_arg, project)", "ext.find_clone(repo, None, project)", ["引数の clone"]),
    ("案件の根を渡さない", "ext.find_clone(repo, clone_arg, project)", "ext.find_clone(repo, clone_arg, None)", ["案件の根を名指す"]),
    ("名前の形を見ない", "        if not dr.NAME_RE.fullmatch(name) or name in (\".\", \"..\"):", "        if False:", ["名前の形", "名前が .."]),
    ("タグの形を見ない", "        if subprocess.run([\"git\", \"check-ref-format\"", "        if False and subprocess.run([\"git\", \"check-ref-format\"", ["タグの形"]),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True  # 読み込む", "sys.dont_write_bytecode = False  # 読み込む", ["読むだけ"]),
]


def guard_lines(source: str) -> int:
    doc = source.split('"""', 2)[1]
    block = doc.split("**守ること**:", 1)[1].split("**守らないもの**", 1)[0]
    return sum(1 for ln in block.splitlines() if ln.startswith("- "))


def test_mutations(world: World) -> list[str]:
    source = SOURCE.read_text(encoding="utf-8")
    failures = []
    if len(MUTATIONS) < guard_lines(source):
        failures.append(f"変異 {len(MUTATIONS)} 本が docstring の「守ること」の行 {guard_lines(source)} より少ない")
    # 陰性対照: 壊さない写しは全部の試料で期待どおり
    if (caught(world, source, [c[0] for c in CASES]) or test_read_only(world, source) or test_writes(world, source, [c[0] for c in WRITES])
            or test_exclusive(source) or test_subdir(world, source)):
        failures.append("陰性対照: 壊さない写しで期待どおりでない試料がある")
    for label, old, new, names in MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        if not caught(world, source.replace(old, new), names):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    print(f"  変異: {len(MUTATIONS)} 本（「守ること」の行 {guard_lines(source)}）")
    return failures


def main() -> int:
    failures: list[str] = []
    world = World()
    try:
        for label, fn in (("試料", lambda: test_cases(world)), ("書く", lambda: test_writes(world)), ("本物の生成器と scaffold", test_real_index),
                          ("排他の作成", test_exclusive), ("根の下", lambda: test_subdir(world)), ("読むだけ", lambda: test_read_only(world)), ("名指さない", lambda: test_not_named(world)), ("原本と写し", test_copies),
                          ("依存の向き", test_dependency), ("変異", lambda: test_mutations(world))):
            found = fn()
            failures += [f"{label}: {f}" for f in found]
            print(f"  {label}: {'OK' if not found else f'NG {len(found)} 件'}")
    finally:
        world.close()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: design-sources.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
