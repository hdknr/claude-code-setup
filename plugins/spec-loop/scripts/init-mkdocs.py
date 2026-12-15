#!/usr/bin/env python3
"""正本リポジトリに、MkDocs の雛形（`templates/mkdocs/`）を写す。

    python3 init-mkdocs.py [<正本リポジトリの根>] [--dry-run] [--hook <フックのファイル> …]

根を省くと今のディレクトリ。どこに何を置くかの決まりは `references/tree.md` の「ドキュメントのツール」を正とする。

- **`mkdocs.yml` か `mkdocs.yaml` が既にあれば、何も写さない**（プロジェクトの設定が先にある。MkDocs はどちらも読む）。
  ただし `--hook` を渡したときは、spec-loop の置き場所が正本のディレクトリの下なのに、その設定の `exclude_docs` に置き場所が無ければ `注意:` の行で言う（記録がサイトに載る。#1945。`--hook` の無い回の出力は変えない）。
- `mkdocs.yml` は最後に写す——途中で書けずに止まっても、直して再実行すれば残りが写る。
- 無ければ、雛形のファイルのうち**行き先に無いものだけ**を写す。**在るファイルは 1 バイトも変えない**——
  `pyproject.toml`・`.gitignore` が在れば触らず、足りない依存・無視する行を出力で示す（足すかどうかは人が決める）。
- 行き先がシンボリックリンクなら（壊れていても）「在る」とみなす。書くときは排他的に作る（確かめた後に
  別の誰かが作っていても上書きしない）。一時ファイルに書き切ってからリンクで置くので、途中で書けなくても切れたファイルは残らない。
  リンクを作れないファイルシステム（FAT32 など）では行き先を排他的に作って直に書き、途中で書けなければそれを消す
  （消すのにも失敗したらそう出力する。消せなかったときと、プロセスが殺されたときは切れたファイルが残りうる）。
- `--dry-run` は何を写すかを示すだけで、何も書かない。
- 雛形の `gitignore` は `.gitignore` として写す（プラグインの中で本物の `.gitignore` として効かないように名前を変えてある）。
- **`--hook <ファイル>` は、ほかのプラグインのフックを登録する口**（#1098）——ファイルを `hooks/spec_loop_plugins/<同じ名前>` に写し、
  spec-loop のフック（`hooks/spec_loop_pages.py`）が MkDocs のイベントを渡す。**`mkdocs.yml` は書き換えない**。設定が在っても登録だけはする。
  **登録も「在れば変えない」**——同じ名前が在れば写さず、中身が違えばそう言う（新しくするなら消してから登録し直す）。名前は英字で始まる
  `[A-Za-z0-9_]` の `.py` だけを受ける（spec-loop のフックが読み込む名前）。決まりは `references/tree.md` の「ドキュメントのツール」。
- **正本のディレクトリの名前を変えた正本では**（正本の `CLAUDE.md` の `正本のディレクトリ: <名前>` の行。#1620。`references/versions.md` の「正本のディレクトリ」）、
  雛形の `docs/` の下のファイルを `<名前>/` の下に写し、`mkdocs.yml` の `docs_dir: docs` の行を `docs_dir: <名前>` にして写す（ほかの行は変えない）。
  正本のディレクトリの行の無い正本では `docs_dir` の行を変えない（置き場所の `hooks:`・`exclude_docs` は下の項）。名前を決められなければ（行が 2 本以上・形が違う・`CLAUDE.md` が読めない）2 で、何も写さない。
- **spec-loop の置き場所（正本の `CLAUDE.md` の `spec-loop の置き場所: <値>` の行と、旧の置き場所の印。#1945。`references/versions.md` の「spec-loop の置き場所」）が直下でなければ**、
  雛形の `hooks/` の下のファイルと登録（`--hook`）を置き場所の下に写し、`mkdocs.yml` の `hooks:` の行を置き場所の下のフックにし、置き場所が正本のディレクトリの下なら
  `exclude_docs` に置き場所（正本のディレクトリからの `/<パス>/`）を足して写す（ほかの行は変えない。`mkdocs.yml` が在れば書き換えない）。直下の形の出力は変えない。
  置き場所を決められなければ 2 で、何も写さない。
- **登録が在る根では**（`--hook` を渡したときと、`hooks/spec_loop_plugins/` に登録が在るとき）、フックが登録の口を持たない（前の版の写し）・
  `mkdocs.yml` がフックを指していないなら、登録したフックが呼ばれないことを言う（直さない）。**登録の無い根の出力は変えない。**

終了コード: 0 写した・写すものが無い ／ 2 根がディレクトリでない・雛形が読めない・書けない（行き先の親がファイルのときを含む）・
`--hook` のファイルが読めない・名前が受けない形（何も写さない）・
想定外の例外（#286。書いている途中でも一時ファイルは消し、退路で作りかけたファイルも消す——上の「書けない」と同じ）。
"""

from __future__ import annotations

import argparse
import errno
import importlib.util
import os
import re
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "mkdocs"
CONFIG = "mkdocs.yml"
# 正本のディレクトリの既定の名前と、雛形の `mkdocs.yml` の行（#1620。名前を変えた正本では、この行だけを直して写す）
DOCS = "docs"
DOCS_DIR_LINE = b"docs_dir: docs\n"
# MkDocs が設定として読む名前（この順に探す）。どれかが在れば、プロジェクトの設定が先にある
CONFIG_NAMES = ("mkdocs.yml", "mkdocs.yaml")
# 雛形の中の名前 → 行き先の名前（書いていないものは同じ名前）
RENAMES = {"gitignore": ".gitignore"}
# pyproject.toml が在って写さなかったときに、無ければ示す依存
DEPENDENCIES = ("mkdocs", "mkdocs-material")
# os.link がこれで失敗したら、リンクを作れないファイルシステムとみなして直に書く（権限・容量の不足は含めない）
NO_LINK = {errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EXDEV, errno.EMLINK, errno.ENOSYS}
# ほかのプラグインのフックを登録する口（#1098）。ディレクトリの名前は雛形のフックの PLUGINS_DIR の写し（テストが突き合わせる）
HOOK = "hooks/spec_loop_pages.py"
PLUGINS_DIR = "hooks/spec_loop_plugins"
# 雛形の `mkdocs.yml` のフックの行と、版の外の入力を外す `exclude_docs` の最後の行（#1945。spec-loop の置き場所に合わせて、この 2 つだけを直して写す）
HOOK_LINE = b"  - hooks/spec_loop_pages.py\n"
EXCLUDE_LAST = b"  /screen-spec/renderers/\n"
HOOK_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*\.py")
TREE = "spec-loop の references/tree.md の「Q&A 表を移す」の手順 4"
UMASK = os.umask(0)
os.umask(UMASK)


def template_files(docs: str = DOCS, spot: str = ".") -> list[tuple[Path, str]]:
    """(雛形のファイル, 根からの行き先) を名前の順に。ただし `mkdocs.yml` は最後に
    （途中で失敗したとき、「設定が在るので何も写さない」で再実行が止まらないように）。`docs` は正本のディレクトリの名前（#1620）で、
    雛形の `docs/` の下のファイルはその下に写す。`spot` は spec-loop の置き場所（#1945）で、雛形の `hooks/` の下のファイルはその下に写す。"""
    files = []
    for path in sorted(TEMPLATE.rglob("*")):
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(TEMPLATE).as_posix()
        rel = RENAMES.get(rel, rel)
        if rel.startswith(DOCS + "/"):
            rel = docs + rel[len(DOCS):]
        elif rel.startswith("hooks/"):
            rel = at(spot, rel)
        files.append((path, rel))
    return sorted(files, key=lambda item: item[1] == CONFIG)


def _versions():
    spec = importlib.util.spec_from_file_location("merge_versions", Path(__file__).resolve().parent / "merge-versions.py")
    versions = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(versions)
    return versions


def canon_dir(root: Path) -> str:
    """正本のディレクトリの名前（同じ場所の `merge-versions.py` の `canon_dir` を読む——写さない。#1620）。決められなければ ValueError（理由つき）。"""
    return canon_and_place(root)[0]


def canon_and_place(root: Path) -> tuple[str, str]:
    """(正本のディレクトリの名前, spec-loop の置き場所)（`merge-versions.py` の `canon_dir`・`spec_loop_dir` を読む——写さない。#1620・#1945）。
    決められなければ ValueError（理由つき）。"""
    versions = _versions()
    try:
        return versions.canon_dir(root), versions.spec_loop_dir(root)
    except versions.CanonDirError as e:
        raise ValueError(str(e)) from None


def at(spot: str, rel: str) -> str:
    """spec-loop の置き場所 `spot` の下の `rel`（直下なら `rel` のまま）。`merge-versions.py` の `spec_loop_join` と同じ。"""
    return rel if spot == "." else f"{spot}/{rel}"


def template_bytes(source: Path, rel: str, docs: str, spot: str = ".") -> bytes:
    """写す中身。`mkdocs.yml` だけ、正本のディレクトリの名前が既定でなければ `docs_dir` の行を直し、
    spec-loop の置き場所が直下でなければフックの行を置き場所の下に直し、置き場所が正本のディレクトリの下なら `exclude_docs` に置き場所を足す（#1945）。"""
    data = source.read_bytes()
    if rel == CONFIG and docs != DOCS:
        data = data.replace(DOCS_DIR_LINE, f"docs_dir: {docs}\n".encode("utf-8"), 1)
    if rel == CONFIG and spot != ".":
        data = data.replace(HOOK_LINE, f"  - {at(spot, HOOK)}\n".encode("utf-8"), 1)
        if spot.startswith(docs + "/"):
            data = data.replace(EXCLUDE_LAST, EXCLUDE_LAST + f"  /{spot[len(docs) + 1:]}/\n".encode("utf-8"), 1)
    return data


def missing_ignores(dest: Path, source: Path) -> list[str]:
    try:
        have = {line.strip() for line in dest.read_text(encoding="utf-8").splitlines()}
    except (OSError, UnicodeDecodeError):
        return []
    return [line for line in source.read_text(encoding="utf-8").splitlines() if line.strip() and line.strip() not in have]


def missing_dependencies(dest: Path) -> list[str]:
    try:
        content = dest.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return [name for name in DEPENDENCIES if f'"{name}' not in content and f"'{name}" not in content]


def place(dest: Path, data: bytes) -> bool:
    """`data` を `dest` に置く。既にあれば置かずに False。途中で書けなければ例外で、`dest` は作らない
    （一時ファイルに書き切ってからリンクで置く——切れたファイルが残ると、再実行が「既にある」と読んで直らない）。
    リンクを作れないファイルシステム（FAT32 など）では `dest` を排他的に作って直に書く（`place_directly`）。"""
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=f".{dest.name}.")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, 0o666 & ~UMASK)  # mkstemp は 0600 で作る——素の open で作ったのと同じ権限にする
        try:
            os.link(tmp, dest)  # 在れば失敗する（排他）
        except FileExistsError:
            return False
        except OSError as e:
            if e.errno not in NO_LINK:
                raise
            return place_directly(dest, data)
        return True
    finally:
        os.unlink(tmp)


def place_directly(dest: Path, data: bytes) -> bool:
    """リンクを作れないときの退路。`dest` を排他的に作って書き、途中で書けなければ自分が作った `dest` を消して例外。
    **消すのにも失敗したとき（そう出力する）と、プロセスが殺されたとき（SIGKILL・電源断）は切れたファイルが残りうる**
    ——リンクの経路には無い弱さ。"""
    try:
        f = dest.open("xb")
    except FileExistsError:
        return False
    try:
        with f:
            f.write(data)
    except BaseException:
        try:
            dest.unlink()  # 排他的に作ったのは自分なので、他人のファイルは消さない
        except OSError as e:
            print(f"{dest}: 書きかけを消せなかった（{e.strerror}）。消してから再実行する", file=sys.stderr)
        raise  # 消せても消せなくても、書けなかった理由のほうを上げる
    return True


def registered(root: Path, spot: str = ".") -> list[str]:
    """`hooks/spec_loop_plugins/`（spec-loop の置き場所の下）に登録してあるフックの名前（spec-loop のフックが読み込む形のものだけ）。"""
    try:
        names = os.listdir(root / at(spot, PLUGINS_DIR))
    except OSError:
        return []
    return sorted(name for name in names if HOOK_NAME.fullmatch(name))


def port_problems(root: Path, spot: str = ".") -> list[str]:
    """登録したフックが呼ばれない形——フックが無い・口を持たない（前の版の写し）・`mkdocs.yml` がフックを指していない。"""
    out = []
    hook_rel = at(spot, HOOK)
    try:
        hook = (root / hook_rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        out.append(f"{hook_rel} が読めない——登録したフックは呼ばれない")
        hook = None
    if hook is not None and Path(PLUGINS_DIR).name not in hook:
        out.append(f"{hook_rel} が登録の口を持たない（前の版の写し）——登録したフックは呼ばれない。取り込む手順は {TREE}")
    for name in CONFIG_NAMES:
        path = root / name
        if os.path.lexists(path):
            try:
                config = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                config = ""
            if not points_at(config, hook_rel):  # 置き場所の下のパスごと、項目の行と等しいかで照らす（部分文字列で当てない）
                out.append(f"{name} の hooks が {hook_rel} を指していない——登録したフックは呼ばれない")
            break
    return out


def points_at(config: str, rel: str) -> bool:
    """`mkdocs.yml` の項目の行（`- <パス>`。引用符と先頭の `./` は外す）に `rel` そのものが在るか。"""
    for line in config.splitlines():
        item = line.strip()
        if item.startswith("-"):
            value = item[1:].strip().strip("'\"")
            if value.startswith("./"):
                value = value[2:]
            if value == rel:
                return True
    return False


def unexcluded(root: Path, name: str, docs: str, spot: str) -> str | None:
    """在る `mkdocs.yml` で、正本のディレクトリの下の置き場所が `exclude_docs` に無ければ注意の文（#1945。記録がサイトに載る）。直下の形・読めない設定では None。"""
    if spot == "." or not spot.startswith(docs + "/"):
        return None
    try:
        config = (root / name).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    inside = spot[len(docs) + 1:]
    # exclude_docs は gitignore の形の行の並び——行そのものが置き場所を指すかで見る（フックの行のパスに含まれる文字列で当てない）
    if "exclude_docs" in config and any(line.strip() in (f"/{inside}/", f"/{inside}", f"{inside}/") for line in config.splitlines()):
        return None
    return (f"注意: {name} の exclude_docs に /{inside}/ が無い——spec-loop の記録とフック（{spot}/ の下）がサイトに載る。"
            f"exclude_docs に `/{inside}/` の行を足す（{name} は書き換えない。spec-loop の references/versions.md の「spec-loop の置き場所」）")


def register(root: Path, hooks: list[tuple[Path, bytes]], dry_run: bool, spot: str = ".") -> int:
    """`hooks` を `hooks/spec_loop_plugins/`（spec-loop の置き場所の下）に写す（在れば変えない）。登録が在れば、呼ばれない形かを言う。"""
    for source, data in hooks:
        rel = f"{at(spot, PLUGINS_DIR)}/{source.name}"
        dest = root / rel
        if os.path.lexists(root / rel):  # リンク（壊れていても）も在るとみなす
            print(f"既に登録してあるので触らない: {rel}")
            try:
                same = dest.read_bytes() == data
            except OSError:
                same = False
            if not same:
                print(f"  中身が {source} と違う（新しくするなら、消してから --hook で登録し直す）")
            continue
        if dry_run:
            print(f"登録する（--dry-run なので書かない）: {rel}")
            continue
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not place(dest, data):
                print(f"既に登録してあるので触らない: {rel}")  # 確かめた後に別の誰かが作った
                continue
        except OSError as e:
            print(f"{dest}: 書けない（{e.strerror}）", file=sys.stderr)
            return 2
        print(f"登録した: {rel}")
    if registered(root, spot) or (hooks and not dry_run):
        for message in port_problems(root, spot):
            print(f"注意: {message}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="正本リポジトリに MkDocs の雛形を写す（在るファイルは変えない）")
    parser.add_argument("root", nargs="?", default=".", help="正本リポジトリの根（既定は今のディレクトリ）")
    parser.add_argument("--dry-run", action="store_true", help="何を写すかを示すだけで、何も書かない")
    parser.add_argument("--hook", action="append", default=[], metavar="ファイル",
                        help=f"ほかのプラグインのフックを {PLUGINS_DIR}/ に登録する（在れば変えない。mkdocs.yml は書き換えない）")
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.is_dir():
        print(f"{root}: ディレクトリでない", file=sys.stderr)
        return 2
    hooks: list[tuple[Path, bytes]] = []
    for value in args.hook:
        source = Path(value)
        if not HOOK_NAME.fullmatch(source.name):
            print(f"{source}: 登録できない名前（英字で始まる [A-Za-z0-9_] の .py だけ）。何も写さない", file=sys.stderr)
            return 2
        if any(source.name == other.name for other, _ in hooks):
            print(f"{source}: 同じ名前のフックを 2 つ登録しようとした。何も写さない", file=sys.stderr)
            return 2
        try:
            if not source.is_file():
                raise IsADirectoryError(errno.EISDIR, "ファイルでない")
            hooks.append((source, source.read_bytes()))
        except OSError as e:
            print(f"{source}: フックのファイルが読めない（{e.strerror}）。何も写さない", file=sys.stderr)
            return 2
    try:
        docs, spot = canon_and_place(root)
    except ValueError as e:
        print(f"{e}。何も写さない", file=sys.stderr)
        return 2
    try:
        files = template_files(docs, spot)
    except OSError as e:
        print(f"{TEMPLATE}: 雛形が読めない（{e.strerror}）", file=sys.stderr)
        return 2
    if not files:
        print(f"{TEMPLATE}: 雛形が無い", file=sys.stderr)
        return 2

    for name in CONFIG_NAMES:
        if os.path.lexists(root / name):
            # 登録の無い根の出力は変えない（下の項）——--hook を渡したときだけ言う
            warning = unexcluded(root, name, docs, spot) if hooks else None
            if warning:
                print(warning)
            if not hooks:
                print(f"{root / name} が既にある。何も写さない（プロジェクトの設定に従う）")
                return register(root, [], args.dry_run, spot)
            print(f"{root / name} が既にある。雛形は写さない（プロジェクトの設定に従う）")
            return register(root, hooks, args.dry_run, spot)

    verb = "写す（--dry-run なので書かない）" if args.dry_run else "写した"
    wrote: list[str] = []
    kept: list[str] = []
    for source, rel in files:
        dest = root / rel
        if os.path.lexists(dest):
            kept.append(rel)
            continue
        if not args.dry_run:
            try:
                data = template_bytes(source, rel, docs, spot)
                # 親の名前がファイル・壊れたリンクなら mkdir は FileExistsError を出す——下の「既にある」と混ぜない
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not place(dest, data):
                    kept.append(rel)  # 確かめた後に別の誰かが作った
                    continue
            except OSError as e:
                print(f"{dest}: 書けない（{e.strerror}）。写したもの: {', '.join(wrote) or 'なし'}", file=sys.stderr)
                return 2
        wrote.append(rel)

    for rel in wrote:
        print(f"{verb}: {rel}")
    for rel in kept:
        print(f"既にあるので触らない: {rel}")
        if rel == ".gitignore":
            lines = missing_ignores(root / rel, TEMPLATE / "gitignore")
            if lines:
                print(f"  .gitignore に無い行（足すなら手で）: {' '.join(lines)}")
        elif rel == "pyproject.toml":
            names = missing_dependencies(root / rel)
            if names:
                print(f"  pyproject.toml に無い依存（足すなら手で。mkdocs は 2 未満に）: {' '.join(names)}")
    if not wrote:
        print("写すものは無かった")
    return register(root, hooks, args.dry_run, spot)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）。トレースバックの 1（違反）に化けさせない（#286）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
