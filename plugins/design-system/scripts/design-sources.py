#!/usr/bin/env python3
"""デザインシステムの索引の参照の層を、名指したタグの時点から読み、案件の `design/sources.csv` の `全体` の行の初期値にして出す（#1607）。

usage: python3 design-sources.py <持ち主>/<リポジトリ> <デザインシステムの名前> <タグ> [--write] [--project <案件の根>] [--clone <ガイドのリポジトリの手元の clone>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/outputs.md` の「参照の層（#1607）」（層の表の形・`ID` の形・形式の版の範囲・出す行の形・書く決まり）である**（このプラグインの中にある）。
`design/sources.csv` の形（見出し・`全体`・`参照` に書けない文字・置き場所）の正は spec-loop の `references/tree.md` の「デザインの正本の参照」で、検査は spec-loop の `scaffold.py` が持つ。
下の定数はその写しで、**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-design-sources.py` が突き合わせる**（作る側の `build-outputs.py` と spec-loop の `scaffold.py` の定数とも）。

- 索引（`spec-profile/<名前>/`）は `build-outputs.py` が作り、ガイドのリポジトリにコミットされている。**使う側はタグ（`release-v<n>`）の時点だけを読む**（`references/outputs.md` の「使う側が読む時点」）。
- **どのデザインシステムを読むかは引数で受ける**——案件がデザインシステムを名指す行の形は #1606 が決める。決まったら、その行の値を引数に渡す。design-system は screen-spec・platform-spec を読み込まない。
- **既定は標準出力に CSV（見出しつき）を出すだけ**。`--write` を付けたときだけ、案件の根の直下の `design/sources.csv` を作る——**根の直下にも正本のディレクトリの下（`<正本のディレクトリ>/design/sources.csv`）にも無いときだけ**。
  書くのはデザインの担当（か、その指示を受けた開発者）がこのスクリプトを走らせたときで、spec-loop のスキルはこれを呼ばない（spec-loop の `references/tree.md` の「デザインの正本の参照」の書く人の決まり）。
- **写さない**——手元の clone の探し方・タグの読み出し・層の表（先頭 3 列）・リンクの検査は spec-loop の `external-profile.py` を、正本のディレクトリの名前は spec-loop の `merge-versions.py` の `canon_dir` を、
  spec-loop の見つけ方と版の確かめは同じ場所の `check-design-system.py` の `find_spec_loop`・`check_version` を、参照の書き方（`<持ち主>/<リポジトリ>@<タグ>:<パス>`）・改行の見方・引数の形は同じ場所の `domain-rules.py` を読み込む。
- 標準ライブラリと `git` だけを使う。

終了コード:

- 0: 出した（`--write` なら書いた）
- 1: 切れたリンクがある（何も出さず、書かない）
- 2: 判定していない——引数の誤り（リポジトリ・名前・タグの形を含む）・案件の根が無い・正本のディレクトリの名前を決められない（`--write`）・案件の根が git の作業ツリーの根でない（`--write`）・想定外の例外
- 3: 無い——profile に層 `参照` が無い・層に行が無い（何も出さない）
- 4: 止めた（判定できなかった。何も出さない）——spec-loop が見つからない・版が範囲の外・clone が見つからない・タグが無い・profile が読めない・
  層の形式の版が範囲の外・層の表の形が違う（見出し・`ID` の形・`要約` か `リンク` が空・改行・`参照` に書けない文字か前後の空白・同じ `参照` が 2 行）
- 5: 書かない（`--write`）——`design/sources.csv` が根の直下か正本のディレクトリの下に既にある（ファイルでなくても）・根の直下の `design` がディレクトリでない

**守ること**:

- profile に層 `参照` が無ければ 3（判定できなかったの 4 にしない）
- 層に行が無ければ 3
- 層の見出しが形式の版 1 の 3 列（`ID,要約,リンク`）でなければ 4
- 層の表の見出しは、空の行を飛ばした最初の行で読む
- `ID` が形（`tokens`・`tokens@<モード>`・`kit-css`・`kit-js`）の外なら 4
- `要約` が空なら 4
- `リンク` が空なら 4
- どの列も改行（`str.splitlines()` が行を分ける文字の全部）を含めば 4
- `リンク` が百分率で符号化した改行を含めば 4（参照は符号化を戻して出すので）
- `参照` がバッククォートか `\\` を含めば 4（scaffold が本文のコードスパンに入れる）
- `参照` の前後に空白があれば 4（scaffold はセルの前後の空白を除いてから読む——アンカーの末尾の `%20` を戻すと、ほかの行と同じ参照になりうる）
- 同じ `参照` が 2 行になれば 4（scaffold が同じ `対象` と `参照` の組を拒む）
- 形式の版の範囲は `1` 以上 `2` 未満（範囲の外は spec-loop の `read_layer` が止める）
- 切れたリンクが 1 つでもあれば、何も出さず書かずに 1
- 出す CSV は見出し `対象,参照,メモ` と、層の行の順の `全体` の行（`参照` は `<持ち主>/<リポジトリ>@<タグ>:<パス>`、`メモ` は `<要約>（デザインシステム <名前> の <ID>）`）
- `--write` を付けなければ何も書かない
- `--write` は、根の直下の `design/sources.csv` か `<正本のディレクトリ>/design/sources.csv` が在れば（シンボリックリンク・ディレクトリでも）1 つも書かずに 5
- `--write` は、根の直下の `design` がディレクトリでなければ（シンボリックリンクでも）書かずに 5
- `--write` は排他の作成で書く（書いている間に作られたファイルを上書きしない）
- `--write` は、案件の根が git の作業ツリーの中にあり、その根（`git rev-parse --show-toplevel`）でなければ 1 つも書かずに 2（`docs/` などから走らせると、根の直下にあるのに 2 つ目を書いてしまう）
- 引数 `--clone`・`--project` を外部の profile の探し方に渡す
- リポジトリ（`<持ち主>/<リポジトリ>`）・名前（`/`・`\\` を含まず `.`・`..` でない）・タグ（git の参照の名前に使える形）の形の誤りは、clone を探す前に 2

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **名指したタグがリリースのタグか** | 使う側が `release-v<n>` を名指す決まり（`references/outputs.md` の「使う側が読む時点」）。`domain-rules.py` と同じ |
| **初期値のどの行を残すか** | 初期値である。デザインの担当が出した行を見て、要らない行を消し、画面ごとの行を足す（spec-loop の決まりのまま、書くのは人） |
| **書いた後に、デザインシステムの版を上げて古くなったか** | 書いたファイルは人のもので、鮮度は見ない。版を上げたら出し直して比べる |
| **既にある `design/sources.csv` に足りない行を足す** | 上書きしない（受入基準）。出した行と見比べて人が足す |
| **リンクの先のファイルの中身**（トークンとして読めるか） | 作る側の `build-outputs.py` が `--check` で守る。読む側は在るか（リンク）までしか見ない |
| **案件の根が spec-loop の正本か** | `design/sources.csv` は版の外のファイルで、正本でない根にも置ける。正本のディレクトリの名前は `CLAUDE.md` の行が無ければ既定（`docs`）で探す |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # 読み込むスクリプトの `__pycache__` を書かない（書くのは `--write` の 1 ファイルだけ）

# ---- `references/outputs.md` の「参照の層（#1607）」の写し
LAYER = "参照"
COLUMNS = ["ID", "要約", "リンク"]
ID_RE = re.compile(r"tokens|tokens@[^\s@]+|kit-css|kit-js")
FORMAT_RANGE = ("1", "2")  # (下限（含む）, 上限（含まない）)
MEMO = "{summary}（デザインシステム {name} の {rid}）"
# ---- spec-loop の `references/tree.md` の「デザインの正本の参照」の写し（検査は `scaffold.py` の `read_design`）
SOURCES_PATH = "design/sources.csv"
SOURCES_COLUMNS = ["対象", "参照", "メモ"]
WHOLE = "全体"
FORBIDDEN = ("`", "\\")


class Missing(Exception):
    """無い（3）。"""


class Stop(Exception):
    """止めた（4）。"""


class Broken(Exception):
    """切れたリンクがある（1）。"""


class Exists(Exception):
    """書かない（5）。"""


class NotRoot(Exception):
    """案件の根が git の作業ツリーの根でない（2）。"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_rows(rows: dict[str, dict[str, str]], where: str, has_newline) -> None:
    for rid, row in rows.items():
        for column, value in row.items():
            if has_newline(value):
                raise Stop(f"{where}: {rid} の {column} が改行を含む")
            if column == "リンク" and has_newline(unquote(value)):  # 参照は符号化を戻して出すので、戻した形でも見る
                raise Stop(f"{where}: {rid} の {column} が百分率で符号化した改行を含む")
        if not ID_RE.fullmatch(rid):
            raise Stop(f"{where}: ID {rid!r} は形の外（tokens・tokens@<モード>・kit-css・kit-js のどれか）")
        if not row["要約"].strip():
            raise Stop(f"{where}: {rid} の 要約 が空")
        if not row["リンク"].strip():
            raise Stop(f"{where}: {rid} の リンク が空")


def read(ext, dr, repo: str, name: str, tag: str, clone_arg: str | None, project: Path) -> tuple[list[list[str]], str]:
    low, high = FORMAT_RANGE
    where = f"{repo} のデザインシステム {name}（タグ {tag}）の{LAYER}の層"
    try:
        clone, source = ext.find_clone(repo, clone_arg, project)
        commit = ext.resolve_tag(clone, tag)
        layer = ext.read_layer(clone, commit, name, LAYER, low, high)
        for path in layer.files:
            head = next((row for row in csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline=""))
                         if any(cell.strip() for cell in row)), [])
            if head != COLUMNS:
                raise Stop(f"{repo} の {path}（タグ {tag}）の見出しが形式の版 1 の `{','.join(COLUMNS)}` でない: {','.join(head)}")
        broken = ext.check_links(clone, commit, layer)
        files = frozenset(ext.list_files(clone, commit))
    except ext.LayerMissing as e:
        raise Missing(f"デザインシステム {name}（{repo} のタグ {tag}）の索引に{LAYER}の層が無い: {e}") from None
    except ext.Undetermined as e:
        raise Stop(f"{repo} のデザインシステム {name}（タグ {tag}）の索引を読めない: {e}") from None
    except UnicodeDecodeError as e:
        raise Stop(f"{where}の表が UTF-8 でない: {e}") from None
    if not layer.rows:
        raise Missing(f"{where}に行が無い")
    check_rows(layer.rows, where, dr.has_newline)
    if broken:
        raise Broken("; ".join(f"{rid}: {link}（{reason}）" for rid, link, reason in broken))
    out = [SOURCES_COLUMNS]
    seen: set[str] = set()
    for rid, row in layer.rows.items():
        ref = dr.reference(repo, tag, row["リンク"], files, ext._safe_rel)
        if ref != ref.strip():
            raise Stop(f"{where}: {rid} の参照 {ref!r} の前後に空白がある（scaffold は前後の空白を除いて読む）")
        if any(ch in ref for ch in FORBIDDEN) or dr.has_newline(ref):
            raise Stop(f"{where}: {rid} の参照 {ref!r} にバッククォート・\\・改行が入る（scaffold が本文のコードスパンに入れる）")
        if ref in seen:
            raise Stop(f"{where}: {rid} の参照 {ref!r} が前の行と同じ（scaffold が同じ対象と参照の組を拒む）")
        seen.add(ref)
        out.append([WHOLE, ref, MEMO.format(summary=row["要約"].strip(), name=name, rid=rid)])
    note = f"デザインシステム: {repo} の {name}（タグ {tag}・形式の版 {layer.version}・{len(layer.rows)} 行。clone {clone}（出所: {source}））"
    return out, note


def csv_text(rows: list[list[str]]) -> str:
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def write(vm, project: Path, text: str) -> Path:
    """案件の根の直下の `design/sources.csv` を作る。根の直下か正本のディレクトリの下に既にあれば Exists（何も書かない）。"""
    top = subprocess.run(["git", "-C", str(project), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode == 0 and Path(top.stdout.strip()).resolve() != project.resolve():
        raise NotRoot(f"{project} は git の作業ツリー {top.stdout.strip()} の根でない——案件の根で走らせるか、--project で根を名指す（書かない）")
    canon = vm.canon_dir(project)  # 決められなければ CanonDirError（呼ぶ側が 2）
    for rel in (f"{canon}/{SOURCES_PATH}", SOURCES_PATH):
        path = project / rel
        if path.exists() or path.is_symlink():
            raise Exists(f"{path} が既にある——上書きしない（出した行と見比べて人が足す）")
    folder = project / Path(SOURCES_PATH).parent
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise Exists(f"{folder} がディレクトリでない（シンボリックリンクを含む）——書かない")
    folder.mkdir(exist_ok=True)
    target = project / SOURCES_PATH
    try:
        with open(target, "x", encoding="utf-8", newline="") as f:  # 排他の作成——書いている間に作られたファイルを上書きしない
            f.write(text)
    except FileExistsError:
        raise Exists(f"{target} が既にある——上書きしない") from None
    return target


def main(argv: list[str]) -> int:
    args = list(argv)
    named = {"--spec-loop": None, "--clone": None, "--project": None}
    do_write = False
    try:
        if args.count("--write") > 1:
            raise ValueError("--write は 1 度だけ渡す")
        if "--write" in args:
            do_write = True
            args.remove("--write")
        for flag in named:
            while flag in args:
                at = args.index(flag)
                if at + 1 >= len(args) or named[flag] is not None:
                    raise ValueError(f"{flag} には値を 1 つ渡す")
                named[flag] = args[at + 1]
                del args[at:at + 2]
        if len(args) != 3 or any(a.startswith("-") for a in args):
            raise ValueError(__doc__.splitlines()[2] if __doc__ else
                             f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    project = Path(named["--project"]) if named["--project"] is not None else Path.cwd()
    try:
        dr = _load("design_system_domain_rules_for_design_sources", HERE / "domain-rules.py")
    except (OSError, SyntaxError, ImportError) as e:
        print(f"{HERE / 'domain-rules.py'}: 参照の書き方を読み込めない（{e}）——判定していない", file=sys.stderr)
        return 2
    repo, name, tag = args
    try:
        if not dr.REPO_RE.fullmatch(repo):
            raise ValueError(f"リポジトリは `<持ち主>/<リポジトリ>` の形で渡す: {repo!r}")
        if not dr.NAME_RE.fullmatch(name) or name in (".", ".."):
            raise ValueError(f"デザインシステムの名前は `spec-profile/` の下のディレクトリの名前で渡す（`/`・`\\` を含まず、`.`・`..` でない）: {name!r}")
        if subprocess.run(["git", "check-ref-format", f"refs/tags/{tag}"], capture_output=True).returncode != 0:
            raise ValueError(f"タグの名前が git の参照の名前に使えない形: {tag!r}")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if not project.is_dir():
        print(f"{project}: 案件の根のディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    try:
        chk = _load("design_system_check_for_design_sources", HERE / "check-design-system.py")
        try:
            spec_loop = chk.find_spec_loop(named["--spec-loop"], project)
            shown = chk.check_version(spec_loop)
        except chk.Stop as e:
            raise Stop(str(e)) from None
        ext = _load("spec_loop_external_profile_for_design_sources", spec_loop / "scripts" / "external-profile.py")
        print(f"spec-loop {shown}（{spec_loop}）の外部の profile の読み方で、{LAYER}の層を読む", file=sys.stderr)
        rows, note = read(ext, dr, repo, name, tag, named["--clone"], project)
        text = csv_text(rows)
        if do_write:
            vm = _load("spec_loop_merge_versions_for_design_sources", spec_loop / "scripts" / "merge-versions.py")
            try:
                target = write(vm, project, text)
            except vm.CanonDirError as e:
                print(f"{e}——判定していない", file=sys.stderr)
                return 2
            except NotRoot as e:
                print(f"判定していない: {e}", file=sys.stderr)
                return 2
    except Missing as e:
        print(f"無い: {e}", file=sys.stderr)
        return 3
    except Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    except Broken as e:
        print(f"切れたリンクがある——出さない: {e}", file=sys.stderr)
        return 1
    except Exists as e:
        print(f"書かない: {e}", file=sys.stderr)
        return 5
    print(note, file=sys.stderr)
    if do_write:
        print(f"書いた: {target}（{len(rows) - 1} 行。初期値——要らない行を消し、画面ごとの行を足す）", file=sys.stderr)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
