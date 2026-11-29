#!/usr/bin/env python3
"""デザインシステムの表の関門——デザインの表（`requirements/design/data/`）があれば、その未決定の印と design-system の検査の結果を関門に入れ、
design-system が無ければ止める（#1620。design-system の `references/spec-loop.md` の「spec-loop に要る口」の 3）。

usage: python3 design-gate.py <正本のディレクトリ> [--upto <n>] [--design-system <design-system のプラグインの根>]

**spec-loop は design-system に依存しない**——デザインの表が無ければ何もせずに 0 で、何も出さない。
デザインの表があるときだけ design-system の `scripts/check-design-system.py` を**子のプロセスで**呼ぶ（読み込まない——design-system が無くても
このスクリプトは読み込めて動く）。**spec-loop で design-system の名前を持つのはこのスクリプトだけである**（このリポジトリの `scripts/test-merge-versions.py` が見る。
platform-spec の名前を持つのが `profile-gate.py` だけなのと同じ形）。形は `screen-gate.py` と同じで、見つけ方と読み替えはその写しである。

**デザインの表がある**とは、`--upto` までの版のディレクトリのどれかに 5 つの表（`requirements/design/data/` の `tokens.csv`・`components.csv`・
`component-specs.csv`・`patterns.csv`・`rules.csv`。置き場所は `merge-versions.py` の `DESIGN_TABLES` を読む——写さない）のどれかがあり、
重ねた全体（spec-loop の `merge-versions.py` の `merge`）にも残ること。**表を持たない `requirements/design/`（散文だけ）はデザインの表と見ない**。
版のディレクトリに無ければ重ね合わせもしない。**画面の表はデザインの表に数えない**（画面の表は `screen-gate.py`）。

デザインの表があれば、次の 2 つを見る:

1. **spec-loop が数える未決定の印**——重ねた全体の `requirements/design/` の下の `.csv`・`.md` に、`check-spec-exit.py` の `find_markers` の印
   （`references/spec-exit.md` の「未決定の印」）があれば 1。**design-system が無くても数える**。
2. **design-system の検査**——design-system を下の順に探し、`check-design-system.py <正本のディレクトリ> [--upto <n>] --spec-loop <このプラグインの根>` を走らせる
   （同じ spec-loop の決まりで検査させる。名前と終了コードの分け方の原本は design-system の `references/review.md` の「機械の検査」）。
   終了コードを読み替える: 0 → 通る、1・3（違反・未決定）→ 1、2 → 2、4 → 4、ほか → 2。出力は `design-system: ` を前に付けて全部写す。

**design-system の見つけ方**（最初に見つけたものを使う。`screen-gate.py` の screen-spec の見つけ方と同じ順）:

1. 引数 `--design-system <design-system のプラグインの根>`
2. 環境変数 `SPEC_LOOP_DESIGN_SYSTEM`
3. リポジトリの形——このプラグインの根の隣の `design-system`（`plugins/design-system/`）
4. プラグインのキャッシュの形——このプラグインが `<設定>/plugins/cache/<マーケットプレイス>/spec-loop/<版>/` にあるとき、設定のディレクトリ
   （`CLAUDE_CONFIG_DIR`、無ければ `~/.claude`）の `plugins/installed_plugins.json` の `design-system@<同じマーケットプレイス>` の `installPath`
   （`scope` が `project` で `projectPath` が正本のディレクトリを含むものを先に、無ければ `user`。1 つに決まらなければ見つからないと同じ）

- プラグインの根は、`.claude-plugin/plugin.json` の `name` が `design-system` で `scripts/check-design-system.py` があるディレクトリである。
- **1・2 で名指ししたものが design-system でなければ、3・4 へは進まずに止める（4）**——名指しを黙って別のものに替えない。

終了コード:

- 0: 通る——デザインの表が無い（何も出さない）か、印が無く design-system の検査が 0
- 1: 通らない——印がある・design-system の検査が違反（1）か未決定（3）・版の重ね合わせが決まりに反する。**4・2 より強い**（どちらもあれば 1。出力には両方が出る）
- 2: 判定していない——引数の誤り・正本のディレクトリが無い・読めない（重ね合わせの `Unreadable`、UTF-8 で読めないデザインのファイル）・design-system の検査が 2 か想定外の終了コード
- 4: 止めた——**デザインの表があるのに design-system が見つからない**、または design-system の検査が 4（spec-loop の版が対応の範囲の外など）

関門の使い方（どれも作業中の版の全体に当てる）:

- req-loop——4・2 で止まる（1 では止まらない——未決定を起票する段である）。出力の `design-system: 起票の候補: ` で始まる行
  （design-system の検査が出す、Q&A の番号を添えていない候補）を起票の候補として読む（req-loop の `SKILL.md` の手順 3・4）
- サインオフの前の確かめ（`references/signoff-tags.md`）——要求確定のタグを付ける前に 0 であること
- spec-review・scaffold・抜ける条件 1 には当てない——design-system はその段を使わない（design-system の `references/spec-loop.md` の「どの段を使うか」）

**守ること**:

- デザインの表が無い正本では、重ね合わせもせず、design-system を探さず、何も出さずに 0
- デザインの表があるのに design-system が見つからなければ 0 にしない（4）
- 名指しした design-system が design-system でなければ、ほかを探さずに 4
- デザインの表の下に残った未決定の印を、design-system が無くても 1 にする
- design-system の検査の 1・3 を 1、2 を 2、4 を 4 にし、知らない終了コードを 0 にしない（2）
- design-system の検査の出力を、`design-system: ` を前に付けて全部写す（起票の候補の行を落とさない）
- 1 を 4・2 より強くする
- 画面の表だけの正本をデザインの表のある正本と読まない
- design-system を読み込まない（子のプロセスで呼ぶ）。ファイルを書かない（`__pycache__` も）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **design-system の版の範囲** | design-system の側が spec-loop の版を見る（design-system の `references/spec-loop.md` の「対応する spec-loop の版」） |
| **デザインの表の中身の決まり**（参照・語彙・コントラスト比） | design-system の `check-design-system.py` が見る。ここは結果を読み替えるだけ |
| **表を持たない `requirements/design/` の中の印**（散文だけ） | デザインの表と見ない。表を置いたら数える |
| **`.csv`・`.md` のほかのファイル（画像・SVG）の中の印** | 表と散文だけを数える |
| **大文字小文字を区別しない FS の `Requirements/Design/`** | 表が在るかの先の見方はパスの綴りどおり。重ね合わせは `merge-versions.py` の綴りの決まりのまま |
| **本物のプラグインのキャッシュの形が変わったとき**（`installed_plugins.json` の形） | `screen-gate.py` と同じ 1 つの実測の形に合わせて読む。読めなければ見つからないとして 4 |
| **印を使わずに書いた未決定**（「あとで決める」） | `check-spec-exit.py` と同じ限界 |
| **design-system の検査がまだ無い**（#1618 の前） | 名前と引数の原本は design-system の `references/review.md`。検査を持たない design-system は design-system と見ず、見つからないとして 4 |
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 読み込む spec-loop のスクリプトの `__pycache__` を書かない（このスクリプトはファイルを 1 つも書かない）
sys.dont_write_bytecode = True
PLUGIN_ROOT = HERE.parent

DESIGN_SYSTEM_NAME = "design-system"
DESIGN_SYSTEM_ENV = "SPEC_LOOP_DESIGN_SYSTEM"
DESIGN_SYSTEM_SCRIPT = "scripts/check-design-system.py"
SPEC_LOOP_NAME = "spec-loop"
INSTALLED = "plugins/installed_plugins.json"
DESIGN_DIR = "requirements/design/"
SCANNED_SUFFIXES = (".csv", ".md")

EXIT_OK, EXIT_FAIL, EXIT_UNJUDGED, EXIT_STOPPED = 0, 1, 2, 4
# design-system の `check-design-system.py` の終了コード → この関門の終了コード（知らないコードは 2）
DESIGN_SYSTEM_CODES = {0: EXIT_OK, 1: EXIT_FAIL, 3: EXIT_FAIL, 2: EXIT_UNJUDGED, 4: EXIT_STOPPED}


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


versions = _load("merge_versions", "merge-versions.py")
# デザインの表の 5 つの置き場所（`merge-versions.py` の `DESIGN_TABLES`。写さない）。画面の表（`ROW_TABLES`）は数えない
TABLES = tuple(versions.DESIGN_TABLES)


class NotFound(Exception):
    """design-system が見つからない（4）。"""


def manifest_name(root: Path) -> str | None:
    try:
        data = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data.get("name") if isinstance(data, dict) else None


def is_design_system(root: Path) -> bool:
    return manifest_name(root) == DESIGN_SYSTEM_NAME and (root / DESIGN_SYSTEM_SCRIPT).is_file()


def installed_design_system(docs: Path) -> Path | None:
    """プラグインのキャッシュの形（`<config>/plugins/cache/<マーケットプレイス>/spec-loop/<版>/`）のとき、
    `installed_plugins.json` が名指しする同じマーケットプレイスの design-system を返す。形が違う・読めない・1 つに決まらなければ None。"""
    if PLUGIN_ROOT.parent.name != SPEC_LOOP_NAME:
        return None
    market = PLUGIN_ROOT.parent.parent.name
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        data = json.loads((config / INSTALLED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    plugins = data.get("plugins") if isinstance(data, dict) else None
    entries = plugins.get(f"{DESIGN_SYSTEM_NAME}@{market}") if isinstance(plugins, dict) else None
    if not isinstance(entries, list):
        return None
    here = docs.resolve()
    project = [e for e in entries if isinstance(e, dict) and e.get("scope") == "project" and isinstance(e.get("projectPath"), str)
               and (here == Path(e["projectPath"]) or Path(e["projectPath"]) in here.parents)]
    user = [e for e in entries if isinstance(e, dict) and e.get("scope") == "user"]
    chosen = project if project else user
    if len(chosen) != 1 or not isinstance(chosen[0].get("installPath"), str):
        return None
    return Path(chosen[0]["installPath"])


def find_design_system(named: str | None, docs: Path) -> Path:
    """docstring の「design-system の見つけ方」の順に探す。名指しされたものが design-system でなければ、ほかを探さずに止める。"""
    for source, value in (("--design-system", named), (DESIGN_SYSTEM_ENV, os.environ.get(DESIGN_SYSTEM_ENV) or None)):
        if value is not None:
            root = Path(value)
            if not is_design_system(root):
                raise NotFound(f"{source} が指す {root} は design-system のプラグインの根でない"
                               f"（.claude-plugin/plugin.json の name が design-system でない・{DESIGN_SYSTEM_SCRIPT} が無い）")
            return root
    sibling = PLUGIN_ROOT.parent / DESIGN_SYSTEM_NAME
    if is_design_system(sibling):
        return sibling
    cached = installed_design_system(docs)
    if cached is not None and is_design_system(cached):
        return cached
    raise NotFound("デザインの表があるのに design-system が見つからない——design-system のプラグインを入れるか、"
                   f"--design-system <design-system のプラグインの根> か環境変数 {DESIGN_SYSTEM_ENV} で渡す。"
                   "検査を飛ばしたまま関門を通さない")


def has_tables(root: Path) -> bool:
    """`root`（版のディレクトリか重ねた全体の根）に 5 つの表のどれかがあるか。"""
    return any((root / table).is_file() for table in TABLES)


def placed(docs: Path, upto: int | None) -> bool:
    """`upto` までの版のディレクトリのどれかに 5 つの表のどれかがあるか。版の名前は `merge` と同じく git の index の綴りで読む
    （大文字小文字を区別しない FS で、作業ツリーのフォルダの綴りだけが `V1` に変わっていても `merge` が読む `v1` を見落とさない）。"""
    found = versions.tracked(docs)
    index = None if found is None else found[0].get((), set())
    return any(has_tables(root) for _, root in versions.find_versions(docs, [], index)[:upto])


def run_design_system(root: Path, docs: Path, upto: int | None) -> tuple[int, list[str], str]:
    """(読み替えた終了コード, 出力の行, 走らせたコマンド)。"""
    command = [sys.executable, str(root / DESIGN_SYSTEM_SCRIPT), str(docs), "--spec-loop", str(PLUGIN_ROOT)]
    if upto is not None:
        command += ["--upto", str(upto)]
    shown = shlex.join(["python3"] + command[1:])  # 人とスキルがこの行を直に打つ——空白を含むパスでも打てる形
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        proc = subprocess.run(command, capture_output=True, text=True, check=False, env=env)
    except OSError as e:
        return EXIT_UNJUDGED, [f"design-system の検査を起動できない（{e}）"], shown
    lines = [f"design-system: {line}" for line in (proc.stdout + proc.stderr).splitlines()]
    return DESIGN_SYSTEM_CODES.get(proc.returncode, EXIT_UNJUDGED), lines + [f"design-system の検査の終了コード: {proc.returncode}"], shown


def check(docs: Path, upto: int | None = None, named: str | None = None) -> tuple[int, list[str]]:
    """(終了コード, 出力する行)。デザインの表が無ければ (0, [])。"""
    if not docs.is_dir():
        return EXIT_UNJUDGED, [f"{docs}: ディレクトリが無い——デザインシステムの関門を判定していない"]
    try:
        if not placed(docs, upto):
            return EXIT_OK, []
        problems, _, _, rendered = versions.merge(docs, upto)
    except versions.Unreadable as e:
        return EXIT_UNJUDGED, [f"{e}——デザインシステムの関門を判定していない"]
    if problems:
        return EXIT_FAIL, problems + ["版の重ね合わせが決まりに反する（references/versions.md）——デザインシステムの関門を通らない"]
    if not any(table in rendered for table in TABLES):
        return EXIT_OK, []
    design = sorted(path for path in rendered if path.startswith(DESIGN_DIR))

    spec_exit = _load("check_spec_exit", "check-spec-exit.py")
    lines = [f"デザインの表がある（{DESIGN_DIR} の下に {len(design)} ファイル）——デザインシステムの関門を当てる"]
    marked = 0
    unreadable = False
    for path in design:
        if not path.endswith(SCANNED_SUFFIXES):
            continue
        try:
            text = rendered[path].decode("utf-8-sig")
        except UnicodeDecodeError:
            lines.append(f"{path}: UTF-8 で読めない——未決定の印を数えていない")
            unreadable = True
            continue
        for number, marker in spec_exit.find_markers(text):
            lines.append(f"{path}:{number}: 未決定の印 {marker}")
            marked += 1

    try:
        root = find_design_system(named, docs)
    except NotFound as e:
        lines.append(f"止めた: {e}")
        code = EXIT_STOPPED
    else:
        code, out, shown = run_design_system(root, docs, upto)
        lines += [f"design-system の検査: {shown}"] + out
    if marked or code == EXIT_FAIL:
        result = EXIT_FAIL
    elif code == EXIT_STOPPED:
        result = EXIT_STOPPED
    elif code == EXIT_UNJUDGED or unreadable:
        result = EXIT_UNJUDGED
    else:
        result = EXIT_OK
    lines.append({
        EXIT_OK: "デザインシステムの関門を通る（未決定の印 0 件・design-system の検査が 0）",
        EXIT_FAIL: f"デザインシステムの関門を通らない（未決定の印 {marked} 件・design-system の検査の結果は上）",
        EXIT_UNJUDGED: "デザインシステムの関門を判定していない（上の出力）",
        EXIT_STOPPED: "デザインシステムの関門で止めた（上の出力）",
    }[result])
    return result, lines


def main(argv: list[str]) -> int:
    args = list(argv)
    named = None
    upto = None
    try:
        while "--design-system" in args:
            at = args.index("--design-system")
            if at + 1 >= len(args) or named is not None:
                raise ValueError("--design-system には design-system のプラグインの根を 1 つ渡す")
            named = args[at + 1]
            del args[at:at + 2]
        while "--upto" in args:
            at = args.index("--upto")
            if at + 1 >= len(args) or upto is not None or not re.fullmatch(r"[1-9][0-9]*", args[at + 1]):
                raise ValueError("--upto には 1 以上の整数を 1 つ渡す")
            upto = int(args[at + 1])
            del args[at:at + 2]
        if len(args) != 1 or args[0].startswith("-"):
            raise ValueError(__doc__.splitlines()[3] if __doc__ else
                             f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）")
    except ValueError as e:
        print(e, file=sys.stderr)
        return EXIT_UNJUDGED
    code, lines = check(Path(args[0]), upto, named)
    for line in lines:
        print(line, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"{Path(__file__).name}: 想定外の例外で判定していない（{type(e).__name__}: {e}）", file=sys.stderr)
        sys.exit(EXIT_UNJUDGED)
