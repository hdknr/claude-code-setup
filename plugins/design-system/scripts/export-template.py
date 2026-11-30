#!/usr/bin/env python3
"""デザインシステムの雛形の原本（`templates/guide/`）を、公開リポジトリに入れる形に写す（#1610）。

usage: python3 export-template.py <写す先>

**決まりの正は `references/template.md`（原本の置き場所・名前を直すファイル・置き換える印・写すときに作るもの・公開の手順）である**
（このプラグインの中にある）。下の定数はその写しで、**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-design-system-template.py` が突き合わせる。**

- 原本のうち git が追跡しているファイルだけを写す先に写し（無視されたファイルは写さない——写した元のコミットに無いものを入れない）、
  リポジトリの中で効いてしまうので別の名前で置いたファイル（`RENAMES`）を本来の名前に直す。
- 写した元——design-system と spec-loop の版（`.claude-plugin/plugin.json`）と、プラグインを置いたリポジトリのコミット——を、
  README の `{{写した元}}` と CI の定義の `{{写した元のコミット}}` に書く。
- 写すときに作るもの: MkDocs のフック（このプラグインの `templates/mkdocs/design_system_pages.py` を `hooks/` に写す）と、
  生成物（同じ場所の `build-outputs.py` を写した先で走らせ、索引・トークン・描画キットを作る）。原本には置かない——置くと生成器が変わるたびに古くなる。
- 写し終えたら、公開の手順（利用者が打つコマンド）を出す。**GitHub のリポジトリを作らない・push しない・設定を変えない**——外に出る操作は利用者がする。

終了コード:

- 0: 写した
- 2: 引数の誤り・原本が無い・読めない
- 3: 写せない——写す先が空でない（ファイルかシンボリックリンクがある）・写す先がプラグインを置いたリポジトリの木の中・プラグインを置いたリポジトリが git でない・
  design-system か spec-loop のプラグインに未コミットの変更がある（写した元のコミットが中身を表さない）
- 4: 写した先で生成器が通らなかった（生成器の終了コードと出力を出す）——写す先は消す

**守ること**:

- 写す先が空でなければ、何も書かない（3）。写す先が無ければ作る
- 写す先の実体（シンボリックリンクをたどった先。実在するいちばん近い祖先から上を同じファイルかで比べ、大文字と小文字だけ違う書き方もすり抜けない）がプラグインを置いたリポジトリの木の中なら、何も書かない（3）——原本やプラグインの中に写しを置かない
- 写すのは原本のうち git が追跡しているファイルだけ（`git ls-files`）
- 原本とプラグインのどのファイルも書き換えない（生成器は写した先でだけ走らせ、`__pycache__` も書かない）
- 写した元を書けない（git でない・未コミットの変更がある）なら、何も書かない（3）——写した元の無い写しを作らない
- 写した先に置き換えの印（`{{` と `}}` で囲んだ名前）を残さない——残れば 2 で止め、写す先を消す
- 生成器が 0 でなければ 4 で止め、写す先を消す（作りかけの写しを残さない）
- GitHub に何もしない（`gh`・`git push` を呼ばない）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **写した元のコミットが GitHub に在るか** | 手元の git しか見ない。CI が取得できないので、push してから写す——在るかの目安として、リモートの追跡ブランチに含まれないときは警告する |
| **公開リポジトリの作成・Template repository の設定・push** | 外に出る操作で、利用者が出力の手順で行う |
| **写しを公開リポジトリの既存の中身にどう重ねるか** | 写し直しは、空の写す先に写して、公開リポジトリの clone の中身をまるごと置き換える（`references/template.md` の「写し直す」） |
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = "templates/guide"  # references/template.md の「原本」の写し
HOOK_SOURCE = "templates/mkdocs/design_system_pages.py"
HOOK_TARGET = "hooks/design_system_pages.py"
RENAMES = {"gitignore": ".gitignore", "github": ".github", "CLAUDE.guide.md": "CLAUDE.md"}
SOURCE_MARK = "{{写した元}}"
COMMIT_MARK = "{{写した元のコミット}}"
CANON = "design-system"
LEFTOVER = re.compile(r"\{\{[^{}\n]{1,40}\}\}")
REPOSITORY = "hdknr/claude-code-setup"


def plugin_version(root: Path) -> str:
    data = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    return str(data["version"])


def git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)


def source_commit(spec_loop: Path) -> tuple[str | None, str]:
    """(コミット, 理由)。写した元を書けなければコミットは None。"""
    top = git("rev-parse", "--show-toplevel", cwd=PLUGIN_ROOT)
    if top.returncode != 0:
        return None, f"プラグインを置いた場所が git のリポジトリでない: {PLUGIN_ROOT}"
    head = git("rev-parse", "HEAD", cwd=PLUGIN_ROOT)
    if head.returncode != 0:
        return None, f"コミットが読めない: {head.stderr.strip()}"
    dirty = git("status", "--porcelain", "--", str(PLUGIN_ROOT), str(spec_loop), cwd=PLUGIN_ROOT)
    if dirty.returncode != 0:
        return None, f"変更を確かめられない: {dirty.stderr.strip()}"
    if dirty.stdout.strip():
        lines = dirty.stdout.strip().splitlines()
        return None, "design-system か spec-loop に未コミットの変更がある（写した元のコミットが中身を表さない）: " + "、".join(l[3:] for l in lines[:5])
    return head.stdout.strip(), ""


def tracked(top: Path, source: Path) -> list[Path] | None:
    """原本のうち git が追跡しているファイル（`source` からの相対）。読めなければ None。"""
    listed = git("ls-files", "-z", "--", str(source), cwd=top)
    if listed.returncode != 0:
        return None
    return sorted((top / rel).relative_to(source) for rel in listed.stdout.split("\0") if rel)


def inside(dest: Path, top: Path) -> bool:
    """`dest` がリポジトリの根 `top` か、その下か。`..` とシンボリックリンクを畳んでから（`resolve()`。無い要素の `..` も畳む——
    `mkdir(parents=True)` が無い要素を作ってから `..` をたどるのと同じ場所になる）、実在するいちばん近い祖先から上を `os.path.samefile` で比べる——
    大文字と小文字を区別しないファイルシステムで、書き方だけ違うパスを別の場所と読まない。"""
    here = dest.resolve()
    while not here.exists() and here != here.parent:
        here = here.parent
    for candidate in (here, *here.resolve().parents):
        try:
            if os.path.samefile(candidate, top):
                return True
        except OSError:
            continue
    return False


def target_of(rel: Path) -> Path:
    parts = list(rel.parts)
    parts[0] = RENAMES.get(parts[0], parts[0])
    return Path(*parts)


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0].startswith("-"):
        print("usage: python3 export-template.py <写す先>", file=sys.stderr)
        return 2
    dest = Path(argv[0]).expanduser().absolute()
    source = PLUGIN_ROOT / SOURCE_DIR
    spec_loop = PLUGIN_ROOT.parent / "spec-loop"
    if not source.is_dir() or not (PLUGIN_ROOT / HOOK_SOURCE).is_file():
        print(f"原本が無い: {source}", file=sys.stderr)
        return 2
    if not (spec_loop / ".claude-plugin" / "plugin.json").is_file():
        print(f"spec-loop のプラグインが隣に無い: {spec_loop}", file=sys.stderr)
        return 2
    if dest.is_symlink() or (dest.exists() and (not dest.is_dir() or any(dest.iterdir()))):
        print(f"写す先が空でない——何も書かない: {dest}", file=sys.stderr)
        return 3
    commit, reason = source_commit(spec_loop)
    if commit is None:
        print(f"写した元を書けない——何も書かない: {reason}", file=sys.stderr)
        return 3
    top = Path(git("rev-parse", "--show-toplevel", cwd=PLUGIN_ROOT).stdout.strip()).resolve()
    if inside(dest, top):
        print(f"写す先がプラグインを置いたリポジトリの木の中——何も書かない: {dest}（{top}）", file=sys.stderr)
        return 3
    files = tracked(top, source.resolve())
    if not files:
        print(f"原本の追跡しているファイルを並べられない: {source}", file=sys.stderr)
        return 2
    try:
        versions = (plugin_version(PLUGIN_ROOT), plugin_version(spec_loop))
    except (OSError, ValueError, KeyError) as e:
        print(f"版が読めない: {e}", file=sys.stderr)
        return 2
    stamp = f"{REPOSITORY} の design-system {versions[0]}（spec-loop {versions[1]}）、コミット {commit}"

    created = not dest.exists()
    dest.mkdir(parents=True, exist_ok=True)

    def fail(code: int, message: str) -> int:
        print(message, file=sys.stderr)
        for child in list(dest.iterdir()):
            shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()
        if created:
            dest.rmdir()
        return code

    for rel in files:
        path = source / rel
        target = dest / target_of(rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = path.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            target.write_bytes(data)
            continue
        target.write_text(text.replace(SOURCE_MARK, stamp).replace(COMMIT_MARK, commit), encoding="utf-8")
    hook = dest / HOOK_TARGET
    hook.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PLUGIN_ROOT / HOOK_SOURCE, hook)

    for path in sorted(dest.rglob("*")):
        if path.is_file():
            try:
                found = LEFTOVER.search(path.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                continue
            if found:
                return fail(2, f"置き換えの印が残った: {path.relative_to(dest)} の {found.group(0)}——写す先を消した")

    env = {k: v for k, v in os.environ.items() if k not in ("DESIGN_SYSTEM_SPEC_LOOP",)}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    built = subprocess.run([sys.executable, "-B", str(PLUGIN_ROOT / "scripts" / "build-outputs.py"), str(dest / CANON), "--spec-loop", str(spec_loop)],
                           capture_output=True, text=True, env=env)
    if built.returncode != 0:
        return fail(4, f"写した先で生成器が通らなかった（終了コード {built.returncode}）——写す先を消した\n{(built.stdout + built.stderr).rstrip()}")

    print(f"写した: {dest}")
    print(f"写した元: {stamp}")
    remote = git("branch", "-r", "--contains", commit, cwd=PLUGIN_ROOT)
    if remote.returncode != 0 or not remote.stdout.strip():
        print(f"警告: コミット {commit} がリモートの追跡ブランチに無い——雛形の CI はこのコミットを GitHub から取得するので、push してから写し直す")
    print()
    print("公開の手順（利用者が打つ。references/template.md の「公開する」）:")
    print(f"  cd {dest}")
    print("  git init -b main && git add -A && git commit -m \"デザインシステムの雛形（写した元: design-system "
          f"{versions[0]}・コミット {commit[:12]}）\"")
    print("  gh repo create hdknr/<名前> --public --source . --push   # 名前の候補: design-system-template")
    print("  gh repo edit hdknr/<名前> --template")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
