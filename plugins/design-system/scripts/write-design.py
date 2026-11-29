#!/usr/bin/env python3
"""design-system の `init` のスキルが呼ぶ機械の部分——デザインシステムの設定・5 つの表・散文の雛形を正本の作業中の版に置く。

usage: python3 write-design.py hint <正本のディレクトリ> [--spec-loop <spec-loop のプラグインの根>]
       python3 write-design.py init <正本のディレクトリ> --name <名前> --display-name <表示名> [--modes <モード>] [--spec-loop <…>]

- `hint`: 何も書かない。正本のディレクトリの親の `CLAUDE.md` の `正本のディレクトリ:` の行（spec-loop の `merge-versions.py` の `canon_dir`）と、
  渡した正本のディレクトリの名前が合うか・作業中の版・置き済みのものと設定の値を出す（`init` のスキルが値を決める材料）。
- `init`: 作業中の版の `requirements/design/` に、設定（`settings.csv`。`名前`・`表示名`、`--modes` を渡せば `モード`）・
  5 つの表（`data/` の下。見出し行だけ）・散文の雛形（このプラグインの `templates/principles.md`）を置く。

**決まりの正は `references/tree.md`（置き場所・設定・表・散文）である**（このプラグインの中にある）。表の置き場所・列・設定の項目名と形・
spec-loop の見つけ方と版の範囲は `check-design-system.py` を読み込む（写さない）。spec-loop の決まりは spec-loop のスクリプトを読み込む——
版の見つけ方と重ね方は `merge-versions.py`。

終了コード:

- 0: 書いた（`hint` は出した）
- 1: 重ね合わせが spec-loop の決まりに反する——書かない
- 2: 引数の誤り・正本のディレクトリが無い・読めない・想定外の例外——書かない
- 3: 今の正本の状態では書けない——版が無い・置き済み（重ねた全体か作業中の版の `requirements/design/` に対象か散文（`.md`）が在る）・置き場所に書けない。書かない。
  書いている途中で OS が拒んだ（権限など）ときも、置いた分を戻して 3（戻しきれなければ残ったものを名指して 2）
- 4: spec-loop が見つからない・版が対応の範囲の外（`check-design-system.py` と同じ）——書かない

**守ること**:

- Q&A 表を読むだけで書かない——Q&A の番号を振らない（番号は spec-loop の req-loop が振る）
- 書くのは作業中の版（いちばん大きい `v<n>`）の `requirements/design/` の中だけ。版が 1 つも無ければ何も書かない（3。版を作るのは spec-loop）
- `init` は、重ねた全体か作業中の版の `requirements/design/` に、5 つの表・`settings.csv`・散文の雛形か、前からある散文（`.md`。検査が読む）が 1 つでも在れば何も書かない（3）。
  検査が読まないファイル（`.gitkeep`・`.DS_Store` など）は置き済みに数えない
- `--name` は英小文字・数字・`-` の名前、`--display-name` は空でない 1 行、`--modes` は `、` で区切った重ならないモードの名前（空白・`@`・`{}`・`.` を含まない）だけを受ける（受けなければ 2 で何も書かない）。
  どれも spec-loop の未決定の印（`find_markers`）と Q&A の番号の形に当たる値は受けない（置いた直後の検査が 3 か違反になる）
- 表の見出し行は `check-design-system.py` の `COLUMNS` のまま書く（置いた直後の正本に検査が 0 を返す）
- 書く前に全部を決め、決まらなければ 1 つも書かない（引数・状態・重ね合わせ・spec-loop の版・置き場所の形・UTF-8 にできない値）。
  1 つのファイルは一時のファイルに書いてから置き換え、途中で OS が拒んだら置いた分と作ったディレクトリを戻す（置くのは置き済みでないと確かめたファイルだけなので、戻しても前の中身は消えない）
- spec-loop を読み込むときの `__pycache__` を書かない

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **作業中の版がリリース済みか**（`release-v<n>` のタグ） | タグを見るには git とリモートが要る。正本の CI の spec-loop の `check-frozen.py` が見る |
| **正本のディレクトリの名前が `CLAUDE.md` の行と合うか** | `hint` が出すだけで止めない——行を書くのは利用者（`references/tree.md` の「ガイドのリポジトリ」）。合わなければ spec-loop の各段が正本を見つけられない |
| **`名前` が `spec-profile/` の手で書く profile の名前と重ならないか** | 生成物の子の Issue（#1619）の生成器が印で見る（`references/tree.md` の「モノレポで共存させる」） |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
PLUGIN_ROOT = HERE.parent
TEMPLATES = PLUGIN_ROOT / "templates"
PROSE_TEMPLATE = "principles.md"  # `references/tree.md` の「散文」の写し（テストが突き合わせる）


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checks = _load("check_design_system", HERE / "check-design-system.py")
PROSE = checks.DESIGN_DIR + PROSE_TEMPLATE


class Refused(Exception):
    """書けない（3）。"""


class Broken(Exception):
    """重ね合わせが決まりに反する（1）。"""


class Unfinished(Exception):
    """途中で書けず、戻しきれなかった（2）。"""


def table(columns: list[str], rows: list[list[str]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return out.getvalue()


class Canon:
    """正本のディレクトリと、spec-loop で重ねた全体。"""

    def __init__(self, spec_loop: Path, docs: Path) -> None:
        scripts = spec_loop / "scripts"
        try:
            self.versions = _load("merge_versions", scripts / "merge-versions.py")
            self.spec_exit = _load("check_spec_exit", scripts / "check-spec-exit.py")
        except (OSError, SyntaxError, ImportError) as e:
            raise checks.Stop(f"{scripts}: spec-loop のスクリプトを読み込めない（{e}）") from None
        self.docs = docs
        try:
            if not self.versions.find_versions(docs, []):
                raise Refused(f"{docs}: 版（v1 など）が 1 つも無い——spec-loop の正本（<正本のディレクトリ>/v1/）を作ってから")
            problems, self.found, self.whole, _ = self.versions.merge(docs)
        except self.versions.Unreadable as e:
            raise checks.Unreadable(str(e)) from None
        if problems:
            raise Broken("\n".join(f"版の重ね合わせ: {p}" for p in problems))
        self.number, self.root = self.found[-1]

    def placed(self, path: str) -> bool:
        """重ねた全体か作業中の版に在るか。"""
        return path in self.whole.files or path in self.whole.headers or (self.root / path).exists()

    def write(self, files: dict[str, str]) -> None:
        blocked = []
        for path in files:
            target = self.root / path
            for parent in reversed(target.relative_to(self.root).parents):
                if parent.parts and (self.root / parent).exists() and not (self.root / parent).is_dir():
                    blocked.append(f"{path}（{parent} がディレクトリでない）")
                    break
            else:
                if target.is_dir():
                    blocked.append(f"{path}（ディレクトリが在る）")
        if blocked:
            raise Refused("置き場所に書けない——何も書いていない: " + "、".join(blocked))
        try:
            data = {path: text.encode("utf-8") for path, text in files.items()}
        except UnicodeEncodeError as e:
            raise ValueError(f"UTF-8 にできない値がある（{e}）") from None
        written: list[Path] = []
        made: list[Path] = []  # 作ったディレクトリ（戻すときに空なら消す）
        current: Path | None = None  # 書いている途中のファイル（一時のファイルを作った後の rename の失敗で、その一時のファイルを残さない）
        try:
            for path, body in data.items():
                target = self.root / path
                for parent in reversed(target.parents):
                    if self.root in parent.parents and not parent.exists():
                        parent.mkdir()
                        made.append(parent)
                current = target
                temporary = target.with_name(f".{target.name}.write-design")
                temporary.write_bytes(body)
                temporary.replace(target)
                written.append(target)
                current = None
                print(f"書いた: {target}", flush=True)
        except OSError as e:
            self.undo(written, made, current, e)

    @staticmethod
    def undo(written: list[Path], made: list[Path], current: Path | None, error: OSError) -> None:
        """途中で書けなかったら、置いた分（置き済みでないことを確かめたファイルだけ）と一時のファイル（書いている途中のものも）と作ったディレクトリを戻す。"""
        left = []
        pending = [current] if current is not None else []
        for target in written + [w.with_name(f".{w.name}.write-design") for w in written + pending]:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                left.append(str(target))
        for directory in reversed(made):
            for temporary in directory.glob(".*.write-design"):
                try:
                    temporary.unlink()
                except OSError:
                    left.append(str(temporary))
            try:
                directory.rmdir()
            except OSError:
                left.append(str(directory))
        if left:
            raise Unfinished(f"書けない（{error}）——戻せなかったものが残る: {'、'.join(left)}")
        print(f"戻した: 書いた {len(written)} ファイルを消した", flush=True)
        raise Refused(f"書けない（{error}）——書いた分を戻した（何も置いていない）")


def targets() -> list[str]:
    return [*checks.TABLES, checks.SETTINGS, PROSE]


def placed_files(canon: "Canon") -> list[str]:
    """置き済みのもの——対象のどれかと、重ねた全体か作業中の版の `requirements/design/` の下の散文（`.md`。前からある散文は、置いた直後の検査が読んで 0 にならない——CR2-3）。
    検査が読まないファイル（`.gitkeep`・`.DS_Store`・画像など）は数えない（N-F1）。"""
    def prose(path: str) -> bool:
        return path.startswith(checks.DESIGN_DIR) and path.endswith(".md")
    there = [path for path in targets() if canon.placed(path)]
    there += sorted({path for path in canon.whole.files if prose(path)} - set(there))
    working = canon.root / checks.DESIGN_DIR
    if working.is_dir():
        there += sorted(str(p.relative_to(canon.root)) for p in working.rglob("*.md") if p.is_file() and str(p.relative_to(canon.root)) not in there)
    return there


def hint(canon: Canon) -> int:
    repo = canon.docs.resolve().parent
    try:
        name = canon.versions.canon_dir(repo)
    except canon.versions.CanonDirError as e:
        print(f"正本のディレクトリの行: 読めない（{e}）")
    else:
        same = name == canon.docs.resolve().name
        print(f"正本のディレクトリの行（{repo / 'CLAUDE.md'}）: {name}" + ("" if same else
              f"——渡した {canon.docs.resolve().name} と違う（ガイドのリポジトリなら CLAUDE.md に「正本のディレクトリ: {canon.docs.resolve().name}」を書く）"))
    print(f"作業中の版: v{canon.number}（{canon.root}）")
    there = placed_files(canon)
    print("置き済み: " + ("、".join(there) if there else "なし"))
    if checks.SETTINGS in canon.whole.files:
        try:
            rows = list(csv.reader(io.StringIO(canon.whole.files[checks.SETTINGS].decode("utf-8-sig"), newline="")))
        except (UnicodeDecodeError, csv.Error) as e:
            print(f"設定: 読めない（{e}）")
        else:
            for row in rows[1:]:
                if len(row) == 2:
                    print(f"設定: {row[0].strip()} = {row[1].strip()}")
    return 0


def init(canon: Canon, name: str, display: str, modes: str | None) -> int:
    if not checks.DS_NAME.fullmatch(name):
        raise ValueError(f"--name {name!r} は英小文字・数字・- の名前でない（例: acme-ds）")
    if not display.strip() or "\n" in display or "\r" in display:
        raise ValueError("--display-name には空でない 1 行を渡す")
    mode_list = checks.split(modes) if modes is not None else []
    shapes = [canon.versions.qa.NUMBER, canon.versions.qa.INTERNAL_NUMBER]
    for flag, value in (("--name", name), ("--display-name", display), ("--modes", modes or "")):
        if canon.spec_exit.find_markers(value):
            raise ValueError(f"{flag} {value!r} に spec-loop の未決定の印が入る——置いた直後の検査が未決定（3）になる。印に当たらない値にする")
        if any(shape.search(value) for shape in shapes):
            raise ValueError(f"{flag} {value!r} に Q&A の番号の形が入る——検査が Q&A 表を引く。番号に見えない値にする")
    if modes is not None and (not mode_list or any(not checks.MODE_NAME.fullmatch(m) for m in mode_list) or len(set(mode_list)) != len(mode_list)):
        raise ValueError(f"--modes {modes!r} は、空白・@・{{}}・. を含まない重ならないモードの名前を 、 で区切ったものでない（例: ライト、ダーク）")
    there = placed_files(canon)
    if there:
        raise Refused("置き済み——init は何も書かない: " + "、".join(there))
    files = {path: table(checks.COLUMNS[path], []) for path in checks.TABLES}
    settings = [[checks.NAME_KEY, name], [checks.DISPLAY_KEY, display.strip()]]
    if mode_list:
        settings.append([checks.MODES_KEY, checks.SEPARATOR.join(mode_list)])
    files[checks.SETTINGS] = table(checks.SETTINGS_COLUMNS, settings)
    files[PROSE] = (TEMPLATES / PROSE_TEMPLATE).read_text(encoding="utf-8").replace("{{表示名}}", display.strip())
    canon.write(files)
    shown = f"、モード: {'・'.join(mode_list)}" if mode_list else ""
    print(f"版 v{canon.number} に置いた（名前: {name}、表示名: {display.strip()}{shown}）")
    return 0


def parse(args: list[str], allowed: set[str]) -> tuple[list[str], dict[str, str]]:
    positional, options = [], {}
    at = 0
    while at < len(args):
        arg = args[at]
        if arg.startswith("--"):
            if arg not in allowed:
                raise ValueError(f"{arg} は使えない引数")
            if arg in options or at + 1 >= len(args):
                raise ValueError(f"{arg} には値を 1 つ渡す")
            options[arg] = args[at + 1]
            at += 2
        else:
            positional.append(arg)
            at += 1
    return positional, options


def usage() -> str:
    return "\n".join(__doc__.splitlines()[2:4]) if __doc__ else f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）"


def main(argv: list[str]) -> int:
    try:
        if not argv or argv[0] not in ("hint", "init"):
            raise ValueError(usage())
        command = argv[0]
        allowed = {"--spec-loop"} | ({"--name", "--display-name", "--modes"} if command == "init" else set())
        positional, options = parse(argv[1:], allowed)
        if len(positional) != 1:
            raise ValueError(usage())
        if command == "init":
            missing = [flag for flag in ("--name", "--display-name") if flag not in options]
            if missing:
                raise ValueError(f"init には {'・'.join(missing)} が要る")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    docs = Path(positional[0])
    if not docs.is_dir():
        print(f"{docs}: ディレクトリが無い——書いていない", file=sys.stderr)
        return 2
    try:
        spec_loop = checks.find_spec_loop(options.get("--spec-loop"), docs)
        shown = checks.check_version(spec_loop)
        canon = Canon(spec_loop, docs)
    except checks.Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    except checks.Unreadable as e:
        print(f"{e}——書いていない", file=sys.stderr)
        return 2
    except Broken as e:
        print(f"{e}\n重ね合わせが決まりに反する——書いていない", file=sys.stderr)
        return 1
    except Refused as e:
        print(f"{e}", file=sys.stderr)
        return 3
    print(f"spec-loop {shown}（{spec_loop}）の決まりで読む")
    try:
        if command == "hint":
            return hint(canon)
        return init(canon, options["--name"], options["--display-name"], options.get("--modes"))
    except ValueError as e:
        print(f"{e}——書いていない", file=sys.stderr)
        return 2
    except Refused as e:
        print(f"{e}", file=sys.stderr)
        return 3
    except Unfinished as e:
        print(f"{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 にしない
        print(f"想定外の例外で書いていない（書いた分は上に名指しした）: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
