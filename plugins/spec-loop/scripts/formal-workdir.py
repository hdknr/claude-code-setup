#!/usr/bin/env python3
"""形式検査の作業場所を作り、保存したモデルを写し、モデルのファイルを書く・直す（#2177）。

usage:
    python3 formal-workdir.py new <対象> [--build <正本の根>] [--from <spec/formal/<対象> のディレクトリ>]
    python3 formal-workdir.py copy <元のファイル> <作業場所の中の新しいファイル>
    python3 formal-workdir.py put [--overwrite] <作業場所の中のファイル>      # 標準入力の中身を書く
    python3 formal-workdir.py replace <作業場所の中のファイル>                # 標準入力の「前 / __TO__ / 後」で置き換える

なぜ要るか: 背景で起こした Formal Checker は許可を訊けず、許可の一覧に無い `cp`・`sed -i`・`${TMPDIR}` を含む `mktemp` は拒まれる。
実案件では、モデルを写せずに何も検査しないで終わった回と、`cat … >` だけで断片から組み立てて Bash が約 300 回になった回があった（#1980 の測り直し）。

- `new`——一時ディレクトリに `formal-<対象>-<乱数>` を作り、最後の行にその絶対パスだけを出す。`--build` なら `<正本の根>/build/` の下に作る。
  `--from` を付けると、そのディレクトリの直下の通常のファイルを全部写す（サブディレクトリと symlink は写さずに名指しする）。
- `copy`——1 つのファイルを作業場所の中へ写す（陽性対照の元にする）。既にあるファイルには書かない。
- `put`——標準入力の中身を書く。既にあるファイルは `--overwrite` を付けたときだけ書き換える。
- `replace`——標準入力の `前の文字列`・行 `__TO__`・`後の文字列` で 1 箇所を置き換える。組が 2 つ以上なら、間に行 `__NEXT__` を置く（上から順に当てる）。
  前の文字列がちょうど 1 回現れない組が 1 つでもあれば、何も書かない。

**代わりの文字**: 標準入力の `＼` は `\\`、`｛` は `{`、`｝` は `}` に戻して書く（`decode`。`judge-runs.py report` も使う）。
Claude Code は、`\\` の直後が空白か改行・`{` の直後が引用符のコマンドを、許可の一覧に在っても訊く扱いにする（`claude -p` の `acceptEdits` で確かめた。2026-12-26。
ヒアドキュメントの中身でも引数でも同じ）。TLA+ の `/\\ ` と `{"a"}` がこれに当たるので、`/＼ `・`｛"a"｝` と書かせる。

**作業場所**は、名前が `formal-` で始まるディレクトリで、一時ディレクトリ（`$TMPDIR`）か、**呼んだ場所（cwd）の git の作業ツリー（正本）の根の `build/` の直下**にあるもの——`formal-baseline.py cleanup` が消す範囲と同じ。

## 終了コード

- 0: 書いた
- 1: 書いてはならない場所・既にあるファイル・置き換える文字列が 1 回でない・読めない——何も書いていない
- 2: 引数・標準入力の形が違う

守ること:

| 守ること | どこで |
| --- | --- |
| 作業場所の外（正本の `docs/`・一時ディレクトリのほかの場所・`build/` のほかの場所）には書かない | `copy`・`put`・`replace` |
| 相対パスと `..` を含むパスには書かない | `copy`・`put`・`replace` |
| 作業場所そのもの・途中のディレクトリ・書き先のどれかが symlink なら書かない | `copy`・`put`・`replace` |
| `build/formal-*` に追跡されたファイルがあれば書かない（判定は `formal-baseline.py` を読み込む） | `copy`・`put`・`replace` |
| 既にあるファイルを黙って書き換えない | `copy`・`put` |
| 置き換えは、全部の組がちょうど 1 回ずつ当たるときだけ書く | `replace` |
| 書き先が別の名前とつながるハードリンクでも、つながる側の中身を変えない（新しいファイルを書いて名前を差し替える） | `put`・`replace` |
| 代わりの文字を戻す | `put`・`replace` |
| `--build` は呼んだ場所の git の作業ツリーの根だけを受け、`build` が symlink なら作らない。元を読めなければ何も作らない | `new` |

守らないもの:

- 代わりの文字そのもの（全角の `＼`・`｛`・`｝`）をモデルに書くこと——必ず半角に戻る。
- 検査器が走らせた後のファイルを直さないこと（判定役の決まり。`agents/formal-checker.md`）。
- 確かめてから書くまでの間に、別のプロセスがディレクトリを symlink に差し替えること。
- 元のファイルの場所（読む側は制限しない）。
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
TO, NEXT = "__TO__", "__NEXT__"
STAND_INS = {"＼": "\\", "｛": "{", "｝": "}"}


class Refused(Exception):
    """書いてはならない・書けない（1）。"""


def _baseline():
    spec = importlib.util.spec_from_file_location("formal_baseline", HERE / "formal-baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def decode(text: str) -> str:
    """許可の判定に掛からないように使った代わりの文字を、元の文字に戻す。"""
    for stand_in, real in STAND_INS.items():
        text = text.replace(stand_in, real)
    return text


def toplevel(directory: Path) -> Path | None:
    """directory の在る git の作業ツリーの根（実体）。git の外・git が無いなら None。"""
    try:
        proc = subprocess.run(["git", "-C", str(directory), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError:
        return None
    top = proc.stdout.rstrip("\n")
    return Path(os.path.realpath(top)) if proc.returncode == 0 and top else None


def workdir_of(path: Path, base) -> Path:
    """path を含む作業場所。無ければ Refused。"""
    if not path.is_absolute() or ".." in path.parts:
        raise Refused(f"絶対パスで、`..` を含まない形で渡す: {path}")
    temp = Path(os.path.realpath(tempfile.gettempdir()))
    for candidate in reversed(path.parents):  # 外側から
        if not candidate.name.startswith(base.BUILD_PREFIX):
            continue
        parent = candidate.parent
        real_parent = Path(os.path.realpath(parent))
        in_temp = real_parent == temp
        in_build = parent.name == base.BUILD_DIR and not parent.is_symlink() and toplevel(parent) == toplevel(Path.cwd()) == real_parent.parent
        if not in_temp and not in_build:
            continue
        if candidate.is_symlink() or not candidate.is_dir():
            raise Refused(f"作業場所が無いか symlink である（`new` で作る）: {candidate}")
        if in_build and (reason := base.build_refusal(candidate, str(real_parent.parent))):
            raise Refused(f"作業場所に書けない（{reason}）: {candidate}")
        return candidate
    raise Refused(f"作業場所（一時ディレクトリか正本の build/ の下の {base.BUILD_PREFIX}*）の中でない: {path}")


def destination(raw: str, base) -> Path:
    path = Path(raw)
    work = workdir_of(path, base)
    step = work
    for part in path.relative_to(work).parts:
        step = step / part
        if step.is_symlink():
            raise Refused(f"symlink には書かない: {step}")
    if path.is_dir() or not path.parent.is_dir():
        raise Refused(f"ディレクトリであるか、置く先のディレクトリが無い: {path}")
    return path


def write(path: Path, data: bytes, overwrite: bool) -> None:
    if not overwrite and path.exists():
        raise Refused(f"既にある——書かない: {path}")
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".formal-workdir-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(name, 0o644)
        os.replace(name, path)
    except OSError:
        Path(name).unlink(missing_ok=True)
        raise


def cmd_new(args, base) -> list[str]:
    if not base.NAME.fullmatch(args.target):
        raise Refused(f"対象の名前は英小文字・数字・ハイフンだけ: {args.target!r}")
    source = args.source
    if source is not None and not source.is_dir():
        raise Refused(f"写す元のディレクトリが無い: {source}")
    parent = Path(tempfile.gettempdir())
    if args.build is not None:
        root = Path(os.path.realpath(args.build))
        if not root.is_dir() or toplevel(root) != root or toplevel(Path.cwd()) != root:
            raise Refused(f"呼んだ場所の git の作業ツリーの根でない: {args.build}")
        parent = root / base.BUILD_DIR
        if parent.is_symlink():
            raise Refused(f"symlink の下には作らない: {parent}")
    files, skipped = [], []
    if source is not None:
        for child in sorted(source.iterdir()):
            (files if child.is_file() and not child.is_symlink() else skipped).append(child)
        data = [(child.name, child.read_bytes()) for child in files]
    parent.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f"{base.BUILD_PREFIX}{args.target}-", dir=parent))
    lines = [f"写さなかった（通常のファイルでない）: {child.name}" for child in skipped]
    if source is not None:
        for name, body in data:
            (work / name).write_bytes(body)
        lines.append(f"写した: {len(data)} 個（{source} から）")
    return lines + [str(work)]


def cmd_copy(args, base) -> list[str]:
    path = destination(args.file, base)
    write(path, args.source.read_bytes(), overwrite=False)
    return [f"写した: {path}"]


def cmd_put(args, base) -> list[str]:
    path = destination(args.file, base)
    write(path, decode(args.body).encode("utf-8"), args.overwrite)
    return [f"書いた: {path}"]


def pairs_of(body: str) -> list[tuple[str, str]] | None:
    """標準入力の「前 / __TO__ / 後」の組。形が違えば None。"""
    groups: list[list[list[str]]] = [[[]]]
    for line in body.removesuffix("\n").split("\n"):
        if line == NEXT:
            groups.append([[]])
        elif line == TO:
            groups[-1].append([])
        else:
            groups[-1][-1].append(line)
    if any(len(g) != 2 or not "\n".join(g[0]) for g in groups):
        return None
    return [(decode("\n".join(g[0])), decode("\n".join(g[1]))) for g in groups]


def cmd_replace(args, base) -> list[str]:
    path = destination(args.file, base)
    text = path.read_bytes().decode("utf-8")
    for number, (before, after) in enumerate(args.pairs, 1):
        count = sum(text.startswith(before, i) for i in range(len(text)))  # 重なりも数える
        if count != 1:
            raise Refused(f"{number} 組目の前の文字列が {count} 回現れる（ちょうど 1 回だけ現れる長さにする）——何も書いていない: {path}")
        text = text.replace(before, after)
    write(path, text.encode("utf-8"), overwrite=True)
    return [f"置き換えた: {len(args.pairs)} 箇所 {path}"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="形式検査の作業場所を作り、モデルを写す・書く・直す", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", allow_abbrev=False)
    new.add_argument("target")
    new.add_argument("--build", type=Path)
    new.add_argument("--from", dest="source", type=Path)
    copy = sub.add_parser("copy", allow_abbrev=False)
    copy.add_argument("source", type=Path)
    copy.add_argument("file")
    put = sub.add_parser("put", allow_abbrev=False)
    put.add_argument("--overwrite", action="store_true")
    put.add_argument("file")
    replace = sub.add_parser("replace", allow_abbrev=False)
    replace.add_argument("file")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_USAGE
    if args.command in ("put", "replace"):
        args.body = sys.stdin.read()
        if not args.body.strip():
            print("標準入力が空——書かない", file=sys.stderr)
            return EXIT_USAGE
    if args.command == "replace":
        args.pairs = pairs_of(args.body)
        if args.pairs is None:
            print(f"形が違う: 前の文字列・行 {TO}・後の文字列（2 組目からは間に行 {NEXT}）", file=sys.stderr)
            return EXIT_USAGE
    try:
        lines = {"new": cmd_new, "copy": cmd_copy, "put": cmd_put, "replace": cmd_replace}[args.command](args, _baseline())
    except Refused as e:
        print(f"書かなかった: {e}", file=sys.stderr)
        return EXIT_REFUSED
    except (OSError, UnicodeDecodeError) as e:
        print(f"書かなかった（読めない・書けない）: {e}", file=sys.stderr)
        return EXIT_REFUSED
    print("\n".join(lines))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
