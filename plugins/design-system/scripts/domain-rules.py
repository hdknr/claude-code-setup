#!/usr/bin/env python3
"""デザインシステムの索引の規則の層を、名指したタグの時点から読み、spec-review の Domain Checker の照合先の一覧にして出す（#1605）。

usage: python3 domain-rules.py <持ち主>/<リポジトリ> <デザインシステムの名前> <タグ> [--project <案件の根>] [--clone <ガイドのリポジトリの手元の clone>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/outputs.md` の「規則の層（#1605）」（層の表の形・`区分` の語彙・`対象` の書き方・形式の版の範囲・照合先の一覧の形）である**（このプラグインの中にある）。
下の定数はその写しで、**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-domain-rules.py` が突き合わせる**（作る側の `build-outputs.py` と表の検査の `check-design-system.py` の定数とも）。

- 索引（`spec-profile/<名前>/`）は `build-outputs.py` が作り、ガイドのリポジトリにコミットされている。**使う側はタグ（`release-v<n>`）の時点だけを読む**（`references/outputs.md` の「使う側が読む時点」）。
- **どのデザインシステムを読むかは引数で受ける**——案件がデザインシステムを名指す行の形は #1606 が決める。決まったら、その行の値を引数に渡す。design-system は screen-spec・platform-spec を読み込まない。
- **写さない**——手元の clone の探し方（`--clone`・環境変数 `SPEC_PROFILE_CLONE`・案件の根の `CLAUDE.md` の `外部の profile の clone:` の行）・タグの読み出し・層の表（先頭 3 列）・
  リンクの検査は spec-loop の `external-profile.py` の `find_clone`・`resolve_tag`・`read_layer`・`read_blob`・`check_links`・`list_files`・`_safe_rel` を読み込み、
  spec-loop の見つけ方と版の確かめは同じ場所の `check-design-system.py` の `find_spec_loop`・`check_version` を読み込む。
- **読むだけ**——ファイルを 1 つも書かない（読み込むスクリプトの `__pycache__` も）。出力には手元の clone のパスが入るので、置く先（正本の版の外）は利用者が決める。
- 標準ライブラリと `git` だけを使う。

終了コード:

- 0: 出した（切れたリンクも無い）
- 1: 出したが切れたリンクがある（出力にその行を印つきで残す）
- 2: 判定していない——引数の誤り（リポジトリ・名前・タグの形を含む）・案件の根が無い・想定外の例外
- 3: 無い——profile に層 `規則` が無い（何も出さない）
- 4: 止めた（判定できなかった。何も出さない）——spec-loop が見つからない・版が範囲の外・clone が見つからない・タグが無い・profile が読めない・
  層の形式の版が範囲の外・層の表の形が違う（見出し・`区分` の語彙の外・`対象` が空・`要約` が空・改行）

**守ること**:

- profile に層 `規則` が無ければ 3（判定できなかったの 4 にしない）
- 層の見出しが形式の版 1 の 5 列（`ID,要約,リンク,区分,対象`）でなければ 4
- 層の表の見出しは、空の行を飛ばした最初の行で読む
- `区分` が語彙の外なら 4
- `対象` が空（区切りだけを含む）なら 4
- `要約` が空なら 4
- どの列も改行（`str.splitlines()` が行を分ける文字の全部）を含めば 4
- `リンク` が百分率で符号化した改行を含めば 4（参照は符号化を戻して出すので）
- 形式の版の範囲は `1` 以上 `2` 未満（範囲の外は spec-loop の `read_layer` が止める）
- 一覧を `区分` の語彙の順の節に分け、節の中は層の行の順に並べる
- 行ごとに ID・区分・対象・要約・本文の参照（`<持ち主>/<リポジトリ>@<タグ>:<パス>`）を載せ、タグの時点の本文を読むコマンドを載せる
- 本文の参照のパスは `check_links` と同じ `_safe_rel` で正規化し、百分率の符号化を戻した名前がタグの時点に在れば戻した名前で出す
- 切れたリンクの行は一覧に残して理由を書き、1
- 引数 `--clone`・`--project` を外部の profile の探し方に渡す
- リポジトリ（`<持ち主>/<リポジトリ>`）・名前（`/`・`\\` を含まず `.`・`..` でない）・タグ（git の参照の名前に使える形）の形の誤りは、clone を探す前に 2

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **`対象` の部品ID・パターンIDが同じ profile の部品・パターンの層に在るか** | 作る側の検査（`check-design-system.py`）が「規則の `対象` が無い部品・パターンを指せば違反」で止め、生成器は違反なら書かない。読む側で 2 度見ない |
| **本文が正しいか・規則の中身** | 本文はガイドのリポジトリが正。在るか（リンク）までしか見ない |
| **名指したタグがリリースのタグか** | 使う側が `release-v<n>` を名指す決まり（`references/outputs.md` の「使う側が読む時点」）。作業中の索引は未決定の印のセルを持ちうるので、`区分` の語彙の外で 4 になる |
| **版の差分と起票の候補** | 一覧はタグの時点から毎回作り直す。版を上げたら作り直し、差分は出したものの差分で見る（platform-spec のアーキテクチャの層と同じ） |
| **出したものを置いた後に古くなったか** | 書かないので、置いた先の鮮度は見ない |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import re
import shlex
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # 読み込むスクリプトの `__pycache__` を書かない（このスクリプトはファイルを 1 つも書かない）

# ---- `references/outputs.md` の「規則の層（#1605）」の写し
LAYER = "規則"
COLUMNS = ["ID", "要約", "リンク", "区分", "対象"]
KINDS = ("原則", "使い方", "文言", "アクセシビリティ")  # 節に出す順
WHOLE = "全体"
SEPARATOR = "、"
FORMAT_RANGE = ("1", "2")  # (下限（含む）, 上限（含まない）)
SCHEME_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
REPO_RE = re.compile(r"[^/\s]+/[^/\s]+")
NAME_RE = re.compile(r"[^/\\\s]+")


class Missing(Exception):
    """無い（3）。"""


class Stop(Exception):
    """止めた（4）。"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def has_newline(value: str) -> bool:
    return len((value + "x").splitlines()) > 1  # str.splitlines() が分ける文字の全部（\n・\r・U+0085・U+2028 など）


def check_rows(rows: dict[str, dict[str, str]], where: str) -> None:
    for rid, row in rows.items():
        for column, value in row.items():
            if has_newline(value):
                raise Stop(f"{where}: {rid} の {column} が改行を含む")
            if column == "リンク" and has_newline(unquote(value)):  # 参照は符号化を戻して出すので、戻した形でも見る
                raise Stop(f"{where}: {rid} の {column} が百分率で符号化した改行を含む")
        if row["区分"].strip() not in KINDS:
            raise Stop(f"{where}: {rid} の 区分 {row['区分'].strip()!r} は語彙の外（{'・'.join(KINDS)} のどれか）")
        if not targets(row["対象"]):
            raise Stop(f"{where}: {rid} の 対象 が空")
        if not row["要約"].strip():
            raise Stop(f"{where}: {rid} の 要約 が空")


def targets(value: str) -> list[str]:
    return [part.strip() for part in value.split(SEPARATOR) if part.strip()]


def reference(repo: str, tag: str, link: str, files: frozenset, safe_rel) -> str:
    link = link.strip()
    if not link:
        return "なし"
    if SCHEME_RE.match(link):
        return link
    raw, sharp, anchor = link.partition("#")
    path = safe_rel(raw.lstrip("/"))  # check_links と同じく正規化する（`./`・`//`・`x/../`）
    if path is not None and path not in files:
        decoded = safe_rel(unquote(raw).lstrip("/"))
        if decoded in files:
            path = decoded  # check_links と同じく、符号化を戻した名前がタグの時点に在ればそれを指す
    if path is None:
        path = raw.lstrip("/")  # リポジトリの外を指す（check_links が切れたリンクとして名指す）
    return f"{repo}@{tag}:{path}{sharp}{unquote(anchor)}"


def read(ext, repo: str, name: str, tag: str, clone_arg: str | None, project: Path):
    low, high = FORMAT_RANGE
    try:
        clone, source = ext.find_clone(repo, clone_arg, project)
        commit = ext.resolve_tag(clone, tag)
        layer = ext.read_layer(clone, commit, name, LAYER, low, high)
        for path in layer.files:
            head = next((row for row in csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline=""))
                         if any(cell.strip() for cell in row)), [])
            if head != COLUMNS:
                raise Stop(f"{repo} の {path}（タグ {tag}）の見出しが形式の版 1 の `{','.join(COLUMNS)}` でない: {','.join(head)}")
        broken = {rid: reason for rid, _, reason in ext.check_links(clone, commit, layer)}
        files = frozenset(ext.list_files(clone, commit))
    except ext.LayerMissing as e:
        raise Missing(f"デザインシステム {name}（{repo} のタグ {tag}）の索引に{LAYER}の層が無い: {e}") from None
    except ext.Undetermined as e:
        raise Stop(f"{repo} のデザインシステム {name}（タグ {tag}）の索引を読めない: {e}") from None
    except UnicodeDecodeError as e:
        raise Stop(f"{repo} のデザインシステム {name}（タグ {tag}）の{LAYER}の層の表が UTF-8 でない: {e}") from None
    check_rows(layer.rows, f"{repo} のデザインシステム {name}（タグ {tag}）の{LAYER}の層")
    note = f"デザインシステム: {repo} の {name}（タグ {tag}・形式の版 {layer.version}・{len(layer.rows)} 行。clone {clone}（出所: {source}））"
    return clone, commit, layer, broken, files, note


def render(repo: str, name: str, tag: str, clone: Path, commit: str, layer, broken: dict, files: frozenset, safe_rel) -> str:
    lines = [f"# Domain Checker の照合先: デザインシステムの規則（{repo} の {name}・タグ {tag}）", "",
             "design-system の `domain-rules.py` が出した一覧。規則の本文はデザインシステムのガイドのリポジトリが正で、ここには写さない。",
             f"本文は手元の clone のタグの時点を読む: `git -C {shlex.quote(str(clone))} show {commit}:<パス>`（タグ {tag} のコミット）。",
             "**この一覧には手元のパスが入るので、正本の版の外に置き、commit しない。**"]
    for kind in KINDS:
        rows = [(rid, row) for rid, row in layer.rows.items() if row["区分"].strip() == kind]
        if not rows:
            continue
        lines += ["", f"## {kind}", ""]
        for rid, row in rows:
            line = (f"- {rid}（{kind}・対象: {SEPARATOR.join(targets(row['対象']))}）: {row['要約'].strip()}"
                    f"——本文: {reference(repo, tag, row['リンク'], files, safe_rel)}")
            if rid in broken:
                line += f"（リンクが切れている: {broken[rid]}）"
            lines.append(line)
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    args = list(argv)
    named = {"--spec-loop": None, "--clone": None, "--project": None}
    try:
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
        if not REPO_RE.fullmatch(args[0]):
            raise ValueError(f"リポジトリは `<持ち主>/<リポジトリ>` の形で渡す: {args[0]!r}")
        if not NAME_RE.fullmatch(args[1]) or args[1] in (".", ".."):
            raise ValueError(f"デザインシステムの名前は `spec-profile/` の下のディレクトリの名前で渡す（`/`・`\\` を含まず、`.`・`..` でない）: {args[1]!r}")
        if subprocess.run(["git", "check-ref-format", f"refs/tags/{args[2]}"], capture_output=True).returncode != 0:
            raise ValueError(f"タグの名前が git の参照の名前に使えない形: {args[2]!r}")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    repo, name, tag = args
    project = Path(named["--project"]) if named["--project"] is not None else Path.cwd()
    if not project.is_dir():
        print(f"{project}: 案件の根のディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    try:
        chk = _load("design_system_check_for_domain_rules", HERE / "check-design-system.py")
        try:
            spec_loop = chk.find_spec_loop(named["--spec-loop"], project)
            shown = chk.check_version(spec_loop)
        except chk.Stop as e:
            raise Stop(str(e)) from None
        ext = _load("spec_loop_external_profile_for_domain_rules", spec_loop / "scripts" / "external-profile.py")
        print(f"spec-loop {shown}（{spec_loop}）の外部の profile の読み方で、{LAYER}の層を読む", file=sys.stderr)
        clone, commit, layer, broken, files, note = read(ext, repo, name, tag, named["--clone"], project)
    except Missing as e:
        print(f"無い: {e}", file=sys.stderr)
        return 3
    except Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    print(render(repo, name, tag, clone, commit, layer, broken, files, ext._safe_rel), end="")
    print(note, file=sys.stderr)
    for rid, reason in broken.items():
        print(f"切れたリンク: {rid}: {reason}", file=sys.stderr)
    return 1 if broken else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
