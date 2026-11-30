#!/usr/bin/env python3
"""design-system の雛形の原本（`templates/guide/`）と、それを写す `export-template.py`（#1610）の回帰テスト。

    python3 scripts/test-design-system-template.py

**本体はプラグインの中にある**（`plugins/design-system/templates/guide/` と `plugins/design-system/scripts/export-template.py`）。
写すスクリプトは、プラグインを置いたリポジトリが git で未コミットの変更が無いときだけ写す（写した元のコミットを書くため）ので、
**一時ディレクトリに git のリポジトリを作り、design-system・spec-loop・screen-spec の写しをコミットして、そこから写す**。

見るもの（計画ファイル `docs/plans/issue-1610.md` の受入基準 C1〜C6）:

1. **写した雛形を名指した案件で screen-spec の検査が 0**（C1）——写した雛形をコミットして `release-v1` を付け、空の正本で
   screen-spec の `write-screens.py init --design-system` → `add` → 項目の `部品` に雛形の部品の名前 → `check-screens.py` が 0。
   語彙の外の部品で 1（陽性対照）。design-system の `domain-rules.py`（#1605）・`design-sources.py`（#1607）も 0。
2. **形式を壊すと赤**（C2）——原本の表の列（索引の列になる）・写した索引の列・索引の形式の版・読み手の受け付ける形式の版・リンクの切れのどれでも、
   上の流れか雛形の CI のどれかが通らない。壊さない写しで全部通る（陽性対照）。
3. **写した元**（C3）——写した README に design-system・spec-loop の版（`plugin.json`）とコミットが入り、CI の定義の `ref` がそのコミットで、置き換えの印（`{{`）が残らない。
4. **写すスクリプトの安全**（C4）——写す先が空でない・プラグインに未コミットの変更があるときは 3 で何も書かない。原本とプラグインは写す前後で同じ。
5. **雛形の CI**（C5）——写した雛形の `scripts/check-guide.py` が 0 で、雛形のリポジトリの作業ツリーと参照（タグ）を変えない。生成物を古くすると・リンクを切ると 1。
6. **非公開が既定**（C6）——CI の定義にデプロイ（`deploy`・`pages`）が無く、README の始め方が非公開（`Private`）のリポジトリを作る。
7. **本体の定数が `references/template.md` と一致する**——原本の置き場所・名前を直すファイル・置き換える印・写すときに作るもの（崩すと不一致になる陽性対照つき）。
8. **変異テスト**——写すスクリプトを 1 箇所ずつ壊し、名指しした検査が落ちること（変異ごとに、壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**このテストは実環境を触らない。** `HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE`・`GIT_*` を子に渡さない。
git は `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で走らせる。ネットワークには出ない（GitHub に何もしない）。
"""
from __future__ import annotations

import hashlib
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
PLUGINS = REAL_REPO / "plugins"
PLUGIN = PLUGINS / "design-system"
TARGET = "export-template.py"
TEMPLATE_MD = PLUGIN / "references" / "template.md"
REPO = "org/guide"
NAME = "example-ds"
TAG = "release-v1"
TMP_PREFIX = "design-system-template-test-"
COPIED = ("design-system", "spec-loop", "screen-spec")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE", "DESIGN_SYSTEM_PLUGIN")
    env = {k: v for k, v in os.environ.items() if k not in drop and not k.startswith("GIT_")}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    return env


def git(repo: Path, env: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                           "-c", "tag.gpgsign=false", *args], capture_output=True, text=True, env=env, timeout=60)


def py(script: Path, args: list[str], env: dict, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-B", str(script), *args], capture_output=True, text=True, env=env, cwd=cwd, timeout=300)


def snapshot(root: Path) -> dict[str, str]:
    out = {}
    for p in sorted(root.rglob("*")):
        if ".git" in p.relative_to(root).parts:
            continue
        out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir"
    return out


def stage(tmp: Path, env: dict, edit=None) -> Path:
    """一時の git リポジトリに 3 つのプラグインを写してコミットする。`edit(plugins)` はコミットの前に写しを壊す。"""
    src = tmp / "src"
    for name in COPIED:
        shutil.copytree(PLUGINS / name, src / "plugins" / name, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    if edit is not None:
        edit(src / "plugins")
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "src")):
        r = git(src, env, *args)
        if r.returncode != 0:
            raise RuntimeError(f"git {args}: {r.stderr[-300:]}")
    return src


def export(src: Path, out: Path, env: dict) -> subprocess.CompletedProcess:
    return py(src / "plugins" / "design-system" / "scripts" / TARGET, [str(out)], env)


def publish(out: Path, env: dict, edit=None) -> None:
    """写した雛形をコミットして release-v1 を付ける（公開リポジトリの代わり）。`edit(out)` はコミットの前に写しを壊す。"""
    if edit is not None:
        edit(out)
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "v1"), ("tag", TAG)):
        r = git(out, env, *args)
        if r.returncode != 0:
            raise RuntimeError(f"git {args}: {r.stderr[-300:]}")


ITEM = "I-001,S-001,上,1,受注番号,入力,受注の番号,A-0001,はい,,,,,業務ルール: 担当者が受注を探す,{}\n"


def consumer(tmp: Path, src: Path, out: Path, env: dict, component: str = "TextField") -> list[str]:
    """写した雛形を名指した案件で、screen-spec の init → add → 部品 → 検査と、#1605・#1607 の口。通らなかったものを返す。"""
    problems: list[str] = []
    project = tmp / "project"
    (project / "docs" / "v1").mkdir(parents=True)
    (project / "CLAUDE.md").write_text(f"# 案件\n\n外部の profile の clone: {REPO} {out}\n", encoding="utf-8")
    ws = src / "plugins" / "screen-spec" / "scripts" / "write-screens.py"
    docs = str(project / "docs")
    init = py(ws, ["init", docs, "--design-system", f"{REPO} {NAME} {TAG}"], env, cwd=project)
    if init.returncode != 0:
        return [f"screen-spec の init: {init.returncode} {(init.stdout + init.stderr)[-400:]}"]
    add = py(ws, ["add", docs, "--name", "受注一覧", "--kind", "top", "--user", "担当者", "--purpose", "受注を探す", "--can", "一覧と絞り込み",
                  "--basis", "業務ルール: 担当者が受注を探す"], env, cwd=project)
    if add.returncode != 0:
        return [f"screen-spec の add: {add.returncode} {(add.stdout + add.stderr)[-400:]}"]
    items = project / "docs" / "v1" / "requirements" / "screens" / "data" / "screen-items.csv"
    with items.open("a", encoding="utf-8") as f:
        f.write(ITEM.format(component))
    check = py(src / "plugins" / "screen-spec" / "scripts" / "check-screens.py", [docs], env, cwd=project)
    if check.returncode != 0 or "違反 0 件" not in check.stdout:
        problems.append(f"screen-spec の検査（部品 {component}）: {check.returncode} {(check.stdout + check.stderr)[-500:]}")
    ds = src / "plugins" / "design-system" / "scripts"
    for script in ("domain-rules.py", "design-sources.py"):
        r = py(ds / script, [REPO, NAME, TAG, "--clone", str(out), "--project", str(project)], env, cwd=project)
        if r.returncode != 0 or not r.stdout.strip():
            problems.append(f"design-system の {script}: {r.returncode} {(r.stdout + r.stderr)[-400:]}")
    return problems


def guide_check(src: Path, out: Path, env: dict) -> tuple[int, str]:
    r = py(out / "scripts" / "check-guide.py", [str(src)], env, cwd=out)
    return r.returncode, r.stdout + r.stderr


def pipeline(src_edit=None, out_edit=None, component: str = "TextField") -> tuple[list[str], dict]:
    """写す → 公開の代わり → 雛形の CI → 案件。(通らなかったもの, 観測) を返す。"""
    seen: dict = {}
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        env = clean_env(tmp / "home")
        (tmp / "home").mkdir()
        src = stage(tmp, env, src_edit)
        out = tmp / "out"
        ex = export(src, out, env)
        seen["export"] = ex.returncode
        if ex.returncode != 0:
            return [f"写す: {ex.returncode} {(ex.stdout + ex.stderr)[-500:]}"], seen
        seen["head"] = git(src, env, "rev-parse", "HEAD").stdout.strip()
        seen["readme"] = (out / "README.md").read_text(encoding="utf-8")
        seen["workflow"] = (out / ".github" / "workflows" / "check.yml").read_text(encoding="utf-8")
        seen["files"] = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
        seen["hook"] = (out / "hooks" / "design_system_pages.py").read_bytes() if (out / "hooks" / "design_system_pages.py").is_file() else None
        seen["leftover"] = [str(p.relative_to(out)) for p in out.rglob("*") if p.is_file() and "{{" in p.read_text(encoding="utf-8", errors="replace")]
        publish(out, env, out_edit)
        before = (git(out, env, "status", "--porcelain").stdout, git(out, env, "for-each-ref").stdout, snapshot(out))
        code, text = guide_check(src, out, env)
        seen["guide"] = code
        after = (git(out, env, "status", "--porcelain").stdout, git(out, env, "for-each-ref").stdout, snapshot(out))
        problems = []
        if code != 0:
            problems.append(f"雛形の CI（check-guide.py）: {code} {text[-600:]}")
        if before != after:
            problems.append("雛形の CI が雛形のリポジトリ（作業ツリー・参照）を変えた")
        problems += consumer(tmp, src, out, env, component)
    return problems, seen


# ---- 1・3・5・6: 壊さない写し（陽性対照）


def test_good() -> list[str]:
    failures: list[str] = []
    problems, seen = pipeline()
    if problems:
        return [f"壊さない写しで通らない: {p}" for p in problems]
    versions = [load_version(PLUGIN), load_version(PLUGINS / "spec-loop")]
    stamp = f"design-system {versions[0]}（spec-loop {versions[1]}）、コミット {seen['head']}"
    if stamp not in seen["readme"]:
        failures.append(f"README に写した元（{stamp}）が無い")
    if f"ref: {seen['head']}" not in seen["workflow"]:
        failures.append("CI の定義の ref が写した元のコミットでない")
    if seen["leftover"]:
        failures.append(f"置き換えの印が残った: {seen['leftover']}")
    if seen["hook"] != (PLUGIN / "templates" / "mkdocs" / "design_system_pages.py").read_bytes():
        failures.append("hooks/design_system_pages.py がプラグインの薄いフックの写しでない")
    for must in (".gitignore", ".github/workflows/check.yml", "CLAUDE.md", f"spec-profile/{NAME}/profile.csv", f"tokens/{NAME}.tokens.json", "kit/kit.js"):
        if must not in seen["files"]:
            failures.append(f"写した雛形に {must} が無い")
    for leaked in ("gitignore", "github/workflows/check.yml", "CLAUDE.guide.md"):
        if leaked in seen["files"]:
            failures.append(f"名前を直していないファイルが残った: {leaked}")
    if re.search(r"deploy|pages", seen["workflow"], re.I):
        failures.append("雛形の CI の定義にデプロイがある")
    if "Private" not in seen["readme"] or "Use this template" not in seen["readme"]:
        failures.append("README の始め方が「Use this template」で非公開のリポジトリを作る手順でない")
    # 陽性対照: 語彙の外の部品で screen-spec の検査が通らない
    bad, _ = pipeline(component="NoSuchPart")
    if not any("screen-spec の検査（部品 NoSuchPart）" in p for p in bad):
        failures.append(f"陽性対照（語彙の外の部品）で screen-spec の検査が落ちない: {bad}")
    print("  壊さない写し: 写す・雛形の CI・案件の検査・#1605・#1607 の口が通り、語彙の外の部品で落ちる")
    return failures


def load_version(root: Path) -> str:
    import json
    return json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


# ---- 2: 形式を壊すと赤（C2）


def replace_in(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise RuntimeError(f"{path.name}: {old!r} が {text.count(old)} 回")
    path.write_text(text.replace(old, new), encoding="utf-8")


DATA = "design-system/templates/guide/design-system/v1/requirements/design/data/"
BREAKS = [
    ("原本の部品の表の列（索引の列 名前 になる）", lambda p: replace_in(p / DATA / "components.csv", "部品ID,名前,", "部品ID,識別名,"), None),
    ("写した索引の部品の層の列", None, lambda o: replace_in(o / "spec-profile" / NAME / "components.csv", "ID,要約,リンク,名前,", "ID,要約,リンク,識別名,")),
    ("写した索引の部品の層の形式の版", None, lambda o: replace_in(o / "spec-profile" / NAME / "profile.csv", "部品,1,", "部品,2,")),
    ("読み手（screen-spec）の受け付ける形式の版", lambda p: replace_in(p / "screen-spec" / "scripts" / "check-screens.py",
                                                        'DESIGN_RANGE = ("1", "2")', 'DESIGN_RANGE = ("2", "3")'), None),
    ("リンクの切れ（索引が指す部品の頁が無い）", None, lambda o: (o / "design-system" / "v1" / "requirements" / "design" / "CMP-001.md").unlink()),
    ("リンクの切れ（索引が指す描画キットが無い）", None, lambda o: (o / "kit" / "kit.js").unlink()),
]


def test_breaks() -> list[str]:
    failures: list[str] = []
    for name, src_edit, out_edit in BREAKS:
        try:
            problems, _ = pipeline(src_edit, out_edit)
        except RuntimeError as e:
            failures.append(f"{name}: 壊せない {e}")
            continue
        if not problems:
            failures.append(f"{name}: 壊したのに全部通った")
        else:
            print(f"  {name}: " + " / ".join(p.split(":")[0] for p in problems))
    print(f"  形式を壊す: {len(BREAKS)} 通り")
    return failures


# ---- 4: 写すスクリプトの安全（C4）


def test_refusals() -> list[str]:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        env = clean_env(tmp / "home")
        (tmp / "home").mkdir()
        src = stage(tmp, env)
        plugins_before = snapshot(src / "plugins")
        busy = tmp / "busy"
        busy.mkdir()
        (busy / "keep.txt").write_text("手で置いた\n", encoding="utf-8")
        r = export(src, busy, env)
        if r.returncode != 3 or sorted(p.name for p in busy.iterdir()) != ["keep.txt"]:
            failures.append(f"写す先が空でないのに 3 で止まらない・書いた: {r.returncode} {sorted(p.name for p in busy.iterdir())}")
        (src / "plugins" / "spec-loop" / "scripts" / "dirty.txt").write_text("x\n", encoding="utf-8")
        r = export(src, tmp / "dirty-out", env)
        if r.returncode != 3 or (tmp / "dirty-out").exists():
            failures.append(f"未コミットの変更があるのに 3 で止まらない・書いた: {r.returncode} {(r.stdout + r.stderr)[-300:]}")
        (src / "plugins" / "spec-loop" / "scripts" / "dirty.txt").unlink()
        r = export(src, tmp / "ok-out", env)
        if r.returncode != 0:
            failures.append(f"陽性対照（空の写す先）で写せない: {r.returncode} {(r.stdout + r.stderr)[-300:]}")
        if snapshot(src / "plugins") != plugins_before:
            failures.append("写す前後でプラグイン（原本を含む）が変わった")
        # git でない場所のプラグインからは写さない
        loose = tmp / "loose"
        shutil.copytree(src / "plugins", loose / "plugins")
        r = py(loose / "plugins" / "design-system" / "scripts" / TARGET, [str(tmp / "loose-out")], env)
        if r.returncode != 3 or (tmp / "loose-out").exists():
            failures.append(f"git でない場所から写した: {r.returncode}")
    print("  写すスクリプトの安全: 空でない写す先・未コミットの変更・git でない場所で 3、空の写す先で 0")
    return failures


# ---- 5: 雛形の CI が生成物の古さを見る


def test_stale() -> list[str]:
    def stale(o: Path) -> None:
        replace_in(o / "design-system" / "v1" / "requirements" / "design" / "data" / "components.csv", ",ボタン,ボタン,操作を起こす,", ",ボタンの部品,ボタン,操作を起こす,")
    problems, seen = pipeline(out_edit=stale)
    if seen.get("guide") != 1:
        return [f"表を変えて生成物を作り直さない写しで、雛形の CI が 1 でない: {seen.get('guide')}"]
    print("  雛形の CI: 表を変えて生成物を作り直さないと 1")
    return []


# ---- 7: 本体の定数と原本


def section(text: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def test_constants(md: str | None = None) -> list[str]:
    module = load(PLUGIN / "scripts" / TARGET, "export_template_for_test")
    text = TEMPLATE_MD.read_text(encoding="utf-8") if md is None else md
    failures: list[str] = []
    origin = section(text, "原本")
    if f"`{module.SOURCE_DIR}/`" not in origin:
        failures.append(f"原本の置き場所 {module.SOURCE_DIR} が references/template.md の「原本」に無い")
    renames = dict(re.findall(r"^\| `([^`]+)` \| `([^`]+)` \|", section(text, "名前を直すファイル"), re.M))
    if renames != module.RENAMES:
        failures.append(f"名前を直すファイルが原本と違う: {renames} と {module.RENAMES}")
    marks = section(text, "置き換える印")
    for mark in (module.SOURCE_MARK, module.COMMIT_MARK):
        if f"`{mark}`" not in marks:
            failures.append(f"置き換える印 {mark} が原本に無い")
    made = section(text, "写すときに作るもの")
    for need in (module.HOOK_SOURCE, module.HOOK_TARGET, "build-outputs.py"):
        if f"`{need}`" not in made:
            failures.append(f"写すときに作るもの {need} が原本に無い")
    for rel in module.RENAMES:
        if not (PLUGIN / module.SOURCE_DIR / rel).exists():
            failures.append(f"原本に {rel} が無い")
    return failures


def test_constants_positive() -> list[str]:
    text = TEMPLATE_MD.read_text(encoding="utf-8")
    broken = text.replace("| `gitignore` | `.gitignore` |", "| `gitignore` | `.gitignore2` |")
    if broken == text or not test_constants(broken):
        return ["陽性対照: 原本の名前を直すファイルを崩しても不一致にならない"]
    return []


# ---- 8: 変異テスト（写すスクリプト）

SCRIPT = "design-system/scripts/" + TARGET
MUTANTS = [
    ("名前を直さない", "    parts[0] = RENAMES.get(parts[0], parts[0])\n", "    parts[0] = parts[0]\n", "good"),
    ("写した元を書かない", ".replace(SOURCE_MARK, stamp)", "", "good"),
    ("コミットを書かない", ".replace(COMMIT_MARK, commit)", "", "good"),
    ("フックを写さない", "    shutil.copyfile(PLUGIN_ROOT / HOOK_SOURCE, hook)\n", "", "good"),
    ("写す先が空でなくても写す", "    if dest.is_symlink() or (dest.exists() and (not dest.is_dir() or any(dest.iterdir()))):\n",
     "    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):\n", "refusals"),
    ("未コミットの変更を見ない", "    if dirty.stdout.strip():\n", "    if False:\n", "refusals"),
    ("生成器を呼ばない", 'str(PLUGIN_ROOT / "scripts" / "build-outputs.py")', '"-c", "pass"', "good"),
    ("生成器の失敗を見ない", "    if built.returncode != 0:\n", "    if False:\n", "export-fails"),
]


def mutate(old: str, new: str):
    def edit(p: Path) -> None:
        replace_in(p / SCRIPT, old, new)
    return edit


def test_mutants() -> list[str]:
    failures: list[str] = []
    source = (PLUGINS / SCRIPT).read_text(encoding="utf-8")
    for name, old, new, kind in MUTANTS:
        if source.count(old) != 1:
            failures.append(f"変異 {name}: 壊す箇所が {source.count(old)} 回")
            continue
        if kind == "export-fails":  # 原本の表を壊した写しで、写すスクリプトが 4 で止まるか
            def both(p: Path, o=old, n=new) -> None:
                BREAKS[0][1](p)
                replace_in(p / SCRIPT, o, n)
            _, seen = pipeline(src_edit=both)
            caught = seen.get("export") != 4
        elif kind == "good":
            problems, seen = pipeline(src_edit=mutate(old, new))
            caught = bool(problems) or not good_shape(seen)
        else:
            caught = bool(refusals_with(mutate(old, new)))
        if not caught:
            failures.append(f"変異 {name}: 落ちない")
    print(f"  変異: {len(MUTANTS)} 本")
    return failures


def good_shape(seen: dict) -> bool:
    return (not seen.get("leftover") and "hooks/design_system_pages.py" in seen.get("files", [])
            and f"ref: {seen.get('head')}" in seen.get("workflow", "") and f"コミット {seen.get('head')}" in seen.get("readme", "")
            and ".gitignore" in seen.get("files", []) and f"spec-profile/{NAME}/profile.csv" in seen.get("files", []))


def refusals_with(edit) -> list[str]:
    """変異を入れた写しで、写す先の確かめと未コミットの変更の確かめを当てる。"""
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        env = clean_env(tmp / "home")
        (tmp / "home").mkdir()
        src = stage(tmp, env, edit)
        busy = tmp / "busy"
        busy.mkdir()
        (busy / "keep.txt").write_text("x\n", encoding="utf-8")
        if export(src, busy, env).returncode != 3:
            failures.append("写す先が空でない")
        (src / "plugins" / "spec-loop" / "scripts" / "dirty.txt").write_text("x\n", encoding="utf-8")
        if export(src, tmp / "dirty-out", env).returncode != 3:
            failures.append("未コミットの変更")
    return failures


def main() -> int:
    tests = [test_constants, test_constants_positive, test_good, test_refusals, test_stale, test_breaks, test_mutants]
    failures: list[str] = []
    good = True
    for test in tests:
        print(f"[{test.__name__}]")
        if not good and test in (test_breaks, test_mutants, test_stale):
            got = [f"{test.__name__}: 当てられなかった——壊さない写しが通らないので、壊した写しが落ちても判別にならない"]
        else:
            try:
                got = test()
            except Exception as e:  # noqa: BLE001 —— テストの不具合も失敗として数える
                got = [f"{test.__name__}: 例外 {type(e).__name__}: {e}"]
            if test is test_good and got:
                good = False
        for f in got:
            print(f"  NG: {f}")
        failures += got
    if failures:
        print(f"NG: {len(failures)} 件")
        return 1
    print("OK: 全部通った")
    return 0


if __name__ == "__main__":
    sys.exit(main())
