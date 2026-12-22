#!/usr/bin/env python3
"""Q&A 表（`shared/qa.csv`・`spec/qa-dev.csv`）の 3 者マージ。**開発の起票と仕様レビューの書き換えが並行しても、マージで止まらない**（#2089）。

usage:
  python3 merge-qa.py [--later ours|theirs] merge <base> <ours> <theirs> [-o <出力>]   # 3 つの表を行の番号（`No`）を鍵にして合わせる。出力の既定は <ours> の上書きでなく標準出力
  python3 merge-qa.py driver <%O> <%A> <%B>                     # git のマージドライバとして呼ぶ。結果を <%A> に書く
  python3 merge-qa.py resolve <qa.csv のパス>                    # `git merge` が衝突で止まったとき、index の 3 つの版から衝突を解いて作業ツリーに書く（`git add` はしない）

**決まりの正は `references/qa-csv.md` の「並行して書くとき」である**（このプラグインの中にある）。ここは、そのうち機械で決まる部分だけをする。

**ours は、マージを受け取る側（いまのブランチ）、theirs は取り込む側**である。同じ番号の行が両方で別々に足されていたら、**後からマージする側の行を振り直す**
（既定は ours——ブランチに main を取り込むとき。**`git rebase`・`git am` の最中は `driver`・`resolve` が、`git cherry-pick` で止まった後は `resolve` が自動で theirs（当て直す側）にする**。main の上で枝を取り込むなど向きが逆なら `--later theirs`）
（`qa-csv.md` の「番号の振り方」と同じ。**振り直した番号は標準エラーに出す**——その番号を書いた Issue・PR のコメント・中間表現の `qa`・見積りの `根拠` は人が直す）。

守ること（`scripts/test-merge-qa.py` が試料と変異で当てる）:

- 行は `No` を鍵にして合わせる。片側だけが足した行・変えた行・消した行は、そのまま採る。**両方が同じ変更をしたなら 1 つにする**。
- 両方が同じ行の**別のセル**を変えたら、セルごとに合わせる。**同じセルを別の値に変えたら合わせず、衝突として名指す（1）**。
- 両方が同じ番号の別の行を足したとき: **開発の印（`D`）の番号**（`Q-D-001`・`D-D-001`）だけ、ours の行を、3 つの表の同じ層・同じ印の最大の次の番号に振り直す。**それ以外の印の番号は振り直さず衝突（1）**。
- 片側が消した行を、もう片側が変えていたら衝突（1）。**どちらかの行を黙って捨てない**。
- 合わせられないものがあれば、**全部を名指して 1 で終わり、合わせた結果は書かない**。**`driver` は <%A> に衝突の印（`<<<<<<<`）を入れる**（git は、ドライバが 1 で終わったファイルに印を入れない。入れなければ `git add` で相手の行が黙って消える）。
- 行の中身（改行・引用符・CRLF・BOM）は、変えていない行では元のまま写す（theirs だけの行は、改行の種類が ours と違えば ours に揃える。引用の中の単独の CR も行の境にしない）（引用の付け方が変わった差分を作らない）。
- 見出し行が 3 つで違う・読めない・UTF-8 でない・同じ番号が 1 つの表に 2 度あるときは 2（合わせていない）。**`driver` だけは、そのときも <%A> に印を入れて 1 で終わる**。
- 行の終わりは見出し行で決める（LF か CRLF。CR だけの表は扱わない）。**番号の順でない表で振り直した行は、番号の順の位置に入らないことがある**（並べ直さないので）。
- 並びは、base が番号の順（`check-qa-csv.py` の `number_order`）なら、結果も番号の順に並べ直す。そうでなければ ours の並びに、theirs が足した行を theirs での直前の行の後ろへ入れる。

**守らないもの**: 質問・回答の中身の妥当性（検査は `check-qa-csv.py`）。**マージした後の表は `check-qa-csv.py` に当てる**（このスクリプトは当てない）。
行をまたぐ整合（振り直した番号を指す本文）は直さない。`git add` も `git commit` もしない。

標準ライブラリだけを使う。
"""
from __future__ import annotations

import csv
import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


qa = _load("check_qa_csv", "check-qa-csv.py")
# 振り直すのは開発の印の番号だけ（`qa.MARKS["開発"]`）。番号の形は `check-qa-csv.py` を読む——写さない
DEV_MARK = qa.MARKS["開発"]


class Unreadable(Exception):
    """表として読めない（2）。"""


class Table:
    def __init__(self, text: str):
        self.bom = text.startswith("\ufeff")
        text = text.lstrip("\ufeff")
        self.crlf = text.split("\n", 1)[0].endswith("\r")  # 見出し行の終わりで決める（引用の中の CRLF で表全体を CRLF と読まない）
        self.header: list[str] | None = None
        self.rows: dict[str, list[str]] = {}
        self.raw: dict[str, str] = {}
        self.order: list[str] = []
        if not text.strip():
            return
        # `csv.reader` の `line_num` は `StringIO(newline="")` の行（`\r`・`\n`・`\r\n` で割る）で数えるので、同じ割り方にする。`splitlines` は U+2028 でも割る（`check-qa-csv.py` と同じ理由）
        lines = re.findall(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+", text)
        reader = csv.reader(io.StringIO(text, newline=""))
        try:
            self.header = next(reader)
            prev = reader.line_num
            for fields in reader:
                end = reader.line_num
                raw = "".join(lines[prev:end])
                prev = end
                if not any(f.strip() for f in fields):
                    continue
                if len(fields) != len(self.header):
                    raise Unreadable(f"{end} 行目: 列の数が {len(fields)}（見出しは {len(self.header)}）")
                key = fields[0]
                if key in self.rows:
                    raise Unreadable(f"{end} 行目: `No` が重複: {key}")
                self.rows[key] = fields
                self.raw[key] = raw if raw.endswith(("\n", "\r")) else raw + ("\r\n" if self.crlf else "\n")
                self.order.append(key)
        except csv.Error as e:
            raise Unreadable(f"CSV として読めない（{e}）") from e


def read(path: Path, may_be_missing: bool = False) -> Table:
    try:
        with open(path, encoding="utf-8", newline="") as f:  # 改行を変換させない（CRLF を保つ）
            return Table(f.read())
    except FileNotFoundError:
        if may_be_missing:
            return Table("")
        raise Unreadable(f"{path}: 無い")
    except OSError as e:
        raise Unreadable(f"{path}: 読めない（{e.strerror}）") from e
    except UnicodeDecodeError as e:
        raise Unreadable(f"{path}: UTF-8 として読めない") from e


def sortable(keys: list[str]) -> bool:
    try:
        return all(qa.number_order(k) <= qa.number_order(n) for k, n in zip(keys, keys[1:]))
    except ValueError:
        return False


def next_number(number: str, taken: set[str]) -> str:
    """`number` と同じ層・同じ印の、`taken` のどれより後の番号。"""
    prefix, _, digits = number.rpartition("-")
    width = max(len(digits), 3)
    top = max((int(n.rpartition("-")[2]) for n in taken if n.rpartition("-")[0] == prefix), default=0)
    return f"{prefix}-{top + 1:0{width}d}"


def is_dev_number(number: str) -> bool:
    for pattern in (qa.NUMBER, qa.INTERNAL_NUMBER):
        m = pattern.fullmatch(number)
        if m is not None and m["mark"] == DEV_MARK:
            return True
    return False


def merge(base: Table, ours: Table, theirs: Table, later: str = "ours") -> tuple[Table | None, list[str], list[str]]:
    """(結果, 衝突, 振り直した番号の知らせ)。衝突があれば結果は None。`later` は後からマージする側（`ours`・`theirs`）で、番号の取り合いで振り直す行の側。"""
    headers = {tuple(t.header) for t in (base, ours, theirs) if t.header is not None}
    if len(headers) > 1:
        raise Unreadable("見出し行が 3 つの表で違う")
    header = list(next(iter(headers))) if headers else []
    conflicts: list[str] = []
    notes: list[str] = []
    rows: dict[str, list[str]] = {}
    raw: dict[str, str] = {}
    nl = "\r\n" if ours.crlf else "\n"

    def fmt(fields: list[str]) -> str:
        buf = io.StringIO(newline="")
        csv.writer(buf, lineterminator=nl).writerow(fields)
        return buf.getvalue()

    def traw(key: str) -> str:  # theirs の行の元の文字列。改行の種類が ours と違えば書き直す（行の終わりを混ぜない）
        return theirs.raw[key] if theirs.crlf == ours.crlf else fmt(theirs.rows[key])

    taken = set(base.rows) | set(ours.rows) | set(theirs.rows)
    renumbered: dict[str, str] = {}  # 振り直した行の旧番号 → 新番号（later の側の行）
    for key in ours.order + [k for k in theirs.order if k not in ours.rows]:
        o, t, b = ours.rows.get(key), theirs.rows.get(key), base.rows.get(key)
        if b is None and o is not None and t is not None and o != t:
            if is_dev_number(key):
                new = next_number(key, taken)
                taken.add(new)
                renumbered[key] = new
                notes.append(f"{key} を {new} に振り直した（{later} の行。両方が同じ番号の別の行を足していた）")
                if later == "ours":
                    rows[new] = [new] + o[1:]
                    raw[new] = fmt(rows[new])
                    rows[key], raw[key] = t, traw(key)
                else:
                    rows[new] = [new] + t[1:]
                    raw[new] = fmt(rows[new])
                    rows[key], raw[key] = o, ours.raw[key]
            else:
                conflicts.append(f"{key}: 両方が同じ番号の別の行を足した（開発の印の番号でないので振り直さない）")
            continue
        if b is None:  # 片側だけが足した、または両方が同じ行を足した
            chosen = o if o is not None else t
            rows[key], raw[key] = chosen, (ours.raw[key] if o is not None else traw(key))
            continue
        if o == b and t == b:
            rows[key], raw[key] = b, ours.raw[key]
        elif o is None and t is None:
            continue
        elif o is None:
            if t == b:
                continue
            conflicts.append(f"{key}: ours が消した行を theirs が変えた")
        elif t is None:
            if o == b:
                continue
            conflicts.append(f"{key}: theirs が消した行を ours が変えた")
        elif o == t:
            rows[key], raw[key] = o, ours.raw[key]
        elif t == b:
            rows[key], raw[key] = o, ours.raw[key]
        elif o == b:
            rows[key], raw[key] = t, traw(key)
        else:
            cells, bad = [], []
            for i, (cb, co, ct) in enumerate(zip(b, o, t)):
                if co == ct or ct == cb:
                    cells.append(co)
                elif co == cb:
                    cells.append(ct)
                else:
                    bad.append(header[i] if i < len(header) else str(i))
                    cells.append(co)
            if bad:
                conflicts.append(f"{key}: 同じセルを別の値に変えた（{'・'.join(bad)}）")
            else:
                rows[key] = cells
                raw[key] = fmt(cells)
    if conflicts:
        return None, conflicts, notes

    # 並び
    if sortable(base.order) and all(_orderable(k) for k in rows):
        order = sorted(rows, key=qa.number_order)
    else:
        order = _anchored(theirs, ours, rows, renumbered, later)
    out = Table("")
    out.header, out.bom, out.crlf = header, ours.bom, ours.crlf
    out.order, out.rows, out.raw = order, rows, raw
    return out, [], notes


def _orderable(key: str) -> bool:
    try:
        qa.number_order(key)
        return True
    except ValueError:
        return False


def _anchored(theirs: Table, ours: Table, rows: dict[str, list[str]], renumbered: dict[str, str], later: str) -> list[str]:
    """ours の並びに、theirs が足した行を theirs での直前の行の後ろへ入れる。振り直した行は later の側の並びに従う。"""
    mine = renumbered if later == "ours" else {}
    his = renumbered if later == "theirs" else {}
    order = [mine.get(k, k) for k in ours.order if mine.get(k, k) in rows]
    prev = None
    for k in theirs.order:
        k = his.get(k, k) if (k in his and k in ours.rows and ours.rows[k] != theirs.rows[k]) else k
        if k not in rows:
            continue
        if k not in order:
            order.insert(order.index(prev) + 1 if prev in order else 0, k)
        prev = k
    return order


def render(table: Table) -> str:
    nl = "\r\n" if table.crlf else "\n"
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator=nl).writerow(table.header or [])
    text = buf.getvalue() + "".join(table.raw[k] for k in table.order)
    return ("\ufeff" if table.bom else "") + text


def in_rebase(cwd: Path) -> bool:
    """`git rebase`・`git am`・`git cherry-pick` の最中か。そのとき ours は土台（先に入っている側）で、theirs が当て直す・取る側になる——後からマージする側は theirs。
    **rebase で止まったままの普通の `git merge` も真になる**（そのときは `--later ours` を付ける）。
    **cherry-pick の最中の `driver` は見分けられない**（実測: ドライバが走る間は `CHERRY_PICK_HEAD` も環境変数も無い）——cherry-pick が衝突したら `resolve` で解く（止まった後は `CHERRY_PICK_HEAD` がある）。"""
    for name in ("rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD", "sequencer"):
        proc = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--git-path", name], capture_output=True, text=True)
        if proc.returncode == 0 and (cwd / proc.stdout.strip()).exists():
            return True
    return False


def mark_conflict(base: Path, ours: Path, theirs: Path) -> None:
    """`driver` が衝突で止まるとき、<%A> に衝突の印を入れる（印が無いと、git add で相手の行が黙って消える）。
    まず git の行のマージ（`git merge-file`）の印を使い、それが印を入れなかったら、全体を ours と theirs で挟む。"""
    before = ours.read_bytes()
    proc = subprocess.run(["git", "merge-file", "-L", "ours", "-L", "base", "-L", "theirs", str(ours), str(base), str(theirs)], capture_output=True)
    if proc.returncode > 0 and b"<<<<<<<" in ours.read_bytes():
        return
    t = theirs.read_bytes()
    ours.write_bytes(b"<<<<<<< ours\n" + before.rstrip(b"\r\n") + b"\n=======\n" + t.rstrip(b"\r\n") + b"\n>>>>>>> theirs\n")


def run_merge(base: Path, ours: Path, theirs: Path, out: Path | None, later: str = "ours", driver: bool = False) -> int:
    try:
        b, o, t = read(base, may_be_missing=True), read(ours), read(theirs)
        result, conflicts, notes = merge(b, o, t, later)
    except Unreadable as e:
        print(f"merge-qa.py: {e}。合わせていない", file=sys.stderr)
        if driver:  # 読めない表でも、印を入れずに 2 で終わると git add で相手の行が消える。git には 1（衝突）で返す
            mark_conflict(base, ours, theirs)
            return 1
        return 2
    for note in notes:
        print(f"振り直し: {note}", file=sys.stderr)
    if result is None:
        for c in conflicts:
            print(f"衝突: {c}", file=sys.stderr)
        if driver:
            if not base.exists():
                base.write_bytes(b"")
            mark_conflict(base, ours, theirs)
        return 1
    text = render(result)
    if out is None:
        sys.stdout.write(text)
    else:
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    return 0


def git_stage(cwd: Path, stage: int, path: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(cwd), "show", f":{stage}:./{path}"], capture_output=True)
    return proc.stdout.decode("utf-8") if proc.returncode == 0 else None


def run_resolve(path: Path, later: str | None = None) -> int:
    path = path.resolve()
    cwd, name = path.parent, path.name
    listed = subprocess.run(["git", "-C", str(cwd), "ls-files", "-u", "--", name], capture_output=True, text=True)
    if listed.returncode != 0:
        print(f"merge-qa.py: git のリポジトリでない（{cwd}）。合わせていない", file=sys.stderr)
        return 2
    stages = {int(line.split()[2]) for line in listed.stdout.splitlines() if line.strip()}
    if not {2, 3} <= stages:
        print(f"merge-qa.py: {path} は衝突中でない（index に ours と theirs の両方が無い）。合わせていない", file=sys.stderr)
        return 2
    texts = [git_stage(cwd, n, name) for n in (1, 2, 3)]
    try:
        b = Table(texts[0] or "")
        o, t = Table(texts[1] or ""), Table(texts[2] or "")
        result, conflicts, notes = merge(b, o, t, later or ("theirs" if in_rebase(cwd) else "ours"))
    except Unreadable as e:
        print(f"merge-qa.py: {e}。合わせていない", file=sys.stderr)
        return 2
    for note in notes:
        print(f"振り直し: {note}", file=sys.stderr)
    if result is None:
        for c in conflicts:
            print(f"衝突: {c}", file=sys.stderr)
        return 1
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(render(result))
    print(f"{path}: 衝突を解いて書いた。check-qa-csv.py に当ててから git add すること")
    return 0


def main(argv: list[str]) -> int:
    later = None
    if "--later" in argv:  # 後からマージする側（番号の取り合いで振り直す行の側）。既定は ours（rebase の最中の driver・resolve は theirs）
        i = argv.index("--later")
        if i + 1 >= len(argv) or argv[i + 1] not in ("ours", "theirs"):
            print("merge-qa.py: --later は ours か theirs。合わせていない", file=sys.stderr)
            return 2
        later = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if argv[:1] == ["merge"] and len(argv) in (4, 6) and (len(argv) == 4 or argv[4] == "-o"):
        return run_merge(Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[5]) if len(argv) == 6 else None, later or "ours")
    if argv[:1] == ["driver"] and len(argv) >= 4:
        return run_merge(Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[2]), later or ("theirs" if in_rebase(Path.cwd()) else "ours"), driver=True)
    if argv[:1] == ["resolve"] and len(argv) == 2:
        return run_resolve(Path(argv[1]), later)
    print(__doc__.splitlines()[2] if __doc__ else "usage: merge-qa.py merge|driver|resolve …", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「合わせていない」（2）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。合わせていない", file=sys.stderr)
        sys.exit(2)
