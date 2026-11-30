#!/usr/bin/env python3
"""案件が名指すデザインシステムの 2 つのタグを比べ、案件の表が指す行のうち変わった・消えた・リンクの切れた行を、Q&A 表に起票する候補として出す（#1608）。

usage: python3 check-design-diff.py <docs ディレクトリ> [--upto <n>] [--old <タグ>] [--new <タグ>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/design-system.md` の「版を上げたとき」である**（このプラグインの中にある）。下の定数はその写しで、
**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-check-design-diff.py` が突き合わせる。**

- **比べる 2 つの版**——古い版は `--old` か、無ければ `settings.csv` の `デザインシステム` の行のタグ。新しい版は `--new` か、無ければ手元の clone のタグのうち
  `release-v<n>` の形で、そのデザインシステムの索引（`spec-profile/<名前>/profile.csv`）を持つものの中で n が最も大きいもの。**2 つが同じなら比べずに 0。**
- **案件の表が指す行**——層 `部品` は `screen-items.csv` の列 `部品` の値（古い版の層の `ID` か `名前` で行に引く）。層 `パターン`・`規則` は、Q&A 表（`shared/qa.csv`・`spec/qa-dev.csv`。版を重ねた全体）の
  行の `質問` に、古い版の層の ID が語の区切り（前後が英数字・`-`・`_` でない）で現れる行（既定の答えから起票した行など）。
- **候補**は、指した行のうち 2 つの版の間で**変わった**（どの列でも）・**消えた**（新しい版の層に無い。層ごと無い場合も）・**新しい版でリンクの切れた**行。
  表・鍵（項目の番号か Q&A の番号）・層・ID と、比べた 2 つの版を名指す。項目の値が新しい版の層の `ID` か `名前` のどれにも当たらなければ、それも書く。
  **足した行・指していない行は出さない。Q&A の番号を振らない**——起票するのは利用者と spec-loop の手順で、番号を振るのは Q&A 表に書く人。
- **写さない**——spec-loop の見つけ方と版の確かめ・設定の行の読み方・版の重ね方・未決定の印は同じ場所の `check-screens.py` を、
  タグの読み出し・層の表・リンク・差分は spec-loop の `external-profile.py` の `find_clone`・`resolve_tag`・`list_files`・`read_layer`・`check_links`・`diff_layers` を読み込む。
  **design-system のスクリプトは読み込まない。**
- **読むだけ**——ファイルを 1 つも書かない（読み込むスクリプトの `__pycache__` も）。clone はタグの時点を読むだけ（`git for-each-ref` を足す）。
- 標準ライブラリと `git` だけを使う。

終了コード:

- 0: 候補が無い——デザインシステムを名指していない・比べる 2 つの版が同じ・指した行が変わっていない
- 1: 候補がある、または違反——設定の見出し行と行の形・版の重ね合わせ・項目の `部品` の値が古い版の層の `ID` か `名前` のどれでもない
- 2: 判定していない——引数の誤り・`docs` が無い・表が読めない・想定外の例外
- 4: 止めた（判定できなかった）——spec-loop が見つからない・版が範囲の外・spec-loop に `external-profile.py` が無い・clone が見つからない・タグが無い・
  古い版に層 `部品` が無い・層の形式の版が範囲の外・層の表の形が違う（先頭の 3 列の後ろの列を含む）

**守ること**:

- 設定に `デザインシステム` の行が無ければ（値が空でも）、clone を探さずに 0
- 設定の行の形が違えば、clone を読む前に 1
- 設定（`settings.csv`）の見出し行が決まりと違えば、名指していないと読まずに、clone を読む前に 1。`profile` の行は見ない（照らすのは `check-screens.py`）
- 項目が指す部品の行が 2 つの版で変わっていれば、項目の番号・ID と変わった列を名指して 1
- 項目が指す部品が新しい版に無ければ「消えた」で 1
- 新しい版に層 `部品` が無ければ、項目が指す部品を全部「消えた」にする（4 にしない）
- 項目が指す部品のリンクが新しい版で切れていれば「リンクが切れた」で 1
- 項目の値（`ID` か `名前`）が新しい版の層の `ID` か `名前` のどれにも当たらなければ、候補の詳しくに書く
- 項目の値が `名前` なら、古い版でその `名前` を持つ行の ID で比べる
- 空のセル・未決定の印のあるセルの値は指したと読まない
- 項目の値が古い版の層の `ID` か `名前` のどれでもなければ 1（照合の違反）
- Q&A 表（共有と内部）の行の `質問` に古い版のパターン・規則の ID が語の区切りで現れれば、その行が指したと読む
- `質問` の ID は語の区切りで見る（`PAT-001` は `PAT-0010` に当たらない）
- 指した パターン・規則 の行が変わった・消えた・リンクが切れたなら、表と Q&A の番号と ID を名指して 1
- 古い版に層 `パターン`・`規則` が無ければ、その層は何も指さない
- 新しい版に層 `パターン`・`規則` が無ければ、指した行を全部「消えた」にする
- 指していない行の変化・足した行は名指さない
- 候補の行に Q&A の番号を振らない（出すのは正本の Q&A 表に在る番号だけ）
- `--new` があれば、それを新しい版にする
- `--old` があれば、それを古い版にする
- `--new` が無ければ、`release-v<n>` の形で索引の `profile.csv` を持つタグのうち n が最も大きいものを新しい版にする（n は数で比べる）
- 索引の `profile.csv` を持たないタグ・`release-v<n>` の形でないタグは、新しい版に数えない
- 新しい版が古い版と同じなら比べずに 0
- 新しい版が古い版と同じでも、古い版の層 `部品` と、項目の値が古い版に在るかは照らす
- 古い版に層 `部品` が無ければ 4
- 層の先頭の 3 列の後ろが決まり（`部品` は `名前,項目の種類`、`パターン` は `screen-spec の項目`、`規則` は `区分,対象`）と違えば 4
- 層の形式の版が範囲の外なら 4
- `--upto` で前の版の時点の全体を読む
- ファイルを書かない（`__pycache__` も）・clone の作業ツリー・HEAD・参照を変えない

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **新しい版が古い版より前か**（タグを下げた） | 比べる 2 つを決めるだけで、向きは見ない（`--new` に古いタグを渡せば、その差分が出る） |
| **古い版でリンクが切れていたか** | 新しい版で切れた行だけを候補にする（古い版のリンクは spec-loop の `external-profile.py check` が見る） |
| **規則の `対象` が案件の使う部品・パターンを挙げるか** | 案件の表に規則を指す列は無く、`対象` が `全体` の規則は全部が当たる。規則を指したと読むのは Q&A の `質問` に ID を書いた行だけ（`references/design-system.md` の「版を上げたとき」） |
| **画面の表・遷移の表・散文の仕様書に書いたパターン・規則の ID** | 指す行として読むのは項目の `部品` と Q&A の `質問` だけ |
| **候補を Q&A 表に起票したか・利用者が答えたか** | このスクリプトは版の差分だけを見る。起票の後の状態は spec-loop の関門が見る |
| **clone のタグが最新か**（`git fetch --tags` したか） | clone を取り直さない（読むだけ）。新しい版が出たことは、手元の clone のタグでしか分からない |
| **`release-v<n>` の形でない名前で出した版** | 新しい版を自動で選ぶのは `release-v<n>` の形だけ（design-system の決まり）。ほかの名前は `--new` で名指す |
| **UI プロファイルとの組み合わせが新しい版でも合うか** | 組み合わせは `check-screens.py` が検査で見る（新しいタグに上げた後の最初の検査が 4 で知らせる） |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 読み込むスクリプトの `__pycache__` を書かない（このスクリプトはファイルを 1 つも書かない）
sys.dont_write_bytecode = True

# ---- `references/design-system.md` の「版を上げたとき」の写し
KIND_CHANGED = "変わった"
KIND_REMOVED = "消えた"
KIND_BROKEN = "リンクが切れた"
CANDIDATE = "起票の候補: "
RULE_LAYER = "規則"
RULE_COLUMNS = ("区分", "対象")  # 先頭の `ID,要約,リンク` の後ろ
RULE_RANGE = ("1", "2")  # 形式の版。下限を含み、上限を含まない
QUESTION = "質問"  # Q&A 表の、ID を探す列
OUTSIDE_VOCAB = "新しい版の部品の ID・名前に無い"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cs = _load("screen_spec_check_screens", HERE / "check-screens.py")
Stop, Unreadable = cs.Stop, cs.Unreadable

# 層ごとの (層の名前, 形式の版の範囲, 先頭の 3 列の後ろの列, 古い版に無ければ止めるか)。部品・パターンの形は `check-screens.py` の定数（写さない）
LAYERS = (
    (cs.DESIGN_LAYER, cs.DESIGN_RANGE, cs.DESIGN_COLUMNS, True),
    (cs.PATTERN_LAYER, cs.PATTERN_RANGE, cs.PATTERN_COLUMNS, False),
    (RULE_LAYER, RULE_RANGE, RULE_COLUMNS, False),
)
RELEASE_PREFIX = "release-v"  # `check-screens.py` の `RELEASE_TAG` の接頭辞——n を数で比べる


def id_pattern(rid: str) -> "re.Pattern[str]":
    """`質問` の中の ID——前後が英数字・`-`・`_` でないところに現れるもの（`PAT-001` は `PAT-0010`・`XPAT-001` に当たらない）。"""
    return re.compile(r"(?<![0-9A-Za-z_-])" + re.escape(rid) + r"(?![0-9A-Za-z_-])")


def compare(old_rows: dict, new_rows: dict | None, broken: list[tuple[str, str, str]], rid: str) -> list[tuple[str, str]]:
    """ID ごとの (種類, 詳しく)。`new_rows` が None なら新しい版にその層が無い。変わった・消えた・リンクが切れたの順。"""
    new = new_rows or {}
    if rid not in new:
        return [(KIND_REMOVED, "")]
    out = []
    columns = sorted(set(old_rows[rid]) | set(new[rid]))
    changed = [c for c in columns if old_rows[rid].get(c) != new[rid].get(c)]
    if changed:
        out.append((KIND_CHANGED, "列: " + "・".join(changed)))
    for brid, link, why in broken:
        if brid == rid:
            out.append((KIND_BROKEN, f"{link}（{why}）"))
            break
    return out


class Differ(cs.Checker):
    def __init__(self, spec_loop: Path, docs: Path, upto: int | None, old: str | None, new: str | None) -> None:
        super().__init__(spec_loop, docs, upto)
        self.old = old
        self.new = new
        self.notes: list[str] = []
        self.found = 0

    def newest(self, ext, clone: Path, name: str, old: str) -> str:
        """`release-v<n>` の形で索引の `profile.csv` を持つタグのうち n が最も大きいもの。無ければ古い版。"""
        proc = ext._git(clone, "for-each-ref", "--format=%(refname:strip=2)", "refs/tags/")
        if proc.returncode != 0:
            raise Stop(f"{clone} のタグを並べられない: {proc.stderr.decode('utf-8', 'replace').strip()}")
        want = f"{ext.PROFILE_ROOT}/{name}/{ext.PROFILE_FILE}"
        best: tuple[int, str] | None = None
        for tag in proc.stdout.decode("utf-8", "surrogateescape").split():
            if cs.RELEASE_TAG.fullmatch(tag) is None:
                continue
            n = int(tag[len(RELEASE_PREFIX):])
            if best is not None and n <= best[0]:
                continue
            try:
                commit = ext.resolve_tag(clone, tag)
            except ext.Undetermined:
                continue
            if want in ext.list_files(clone, commit):
                best = (n, tag)
        return best[1] if best is not None else old

    def layer(self, ext, clone: Path, commit: str, name: str, tag: str, spec, missing_ok: bool):
        """層を読む。無ければ None（`missing_ok`）か Stop。読めない・後ろの列が決まりと違えば Stop。"""
        layer_name, rng, columns, _ = spec
        label = f"デザインシステム {name}（タグ {tag}）"
        try:
            found = ext.read_layer(clone, commit, name, layer_name, *rng)
            for path in found.files:  # 見出しは空でない最初の行（spec-loop の `read_layer` と同じ読み方）
                head = next((r for r in csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline="")) if r), [])
                if tuple(head[len(ext.LAYER_HEAD):]) != columns:
                    raise Stop(f"{label} の層 {layer_name} を読めない: {path} の先頭の 3 列の後ろが `{','.join(columns)}` でない: "
                               f"{','.join(head[len(ext.LAYER_HEAD):])}")
            return found
        except ext.LayerMissing as e:
            if missing_ok:
                return None
            raise Stop(f"{label} を読めない: {e}") from None
        except ext.Undetermined as e:
            raise Stop(f"{label} の層 {layer_name} を読めない: {e}") from None
        except UnicodeDecodeError as e:
            raise Stop(f"{label} の層 {layer_name} の表が UTF-8 でない: {e}") from None

    def item_refs(self, whole, old_components) -> list[tuple[str, str, str]]:
        """(項目の番号, 値, 古い版の部品の ID)。値が古い版の層に無い項目は違反に出す。"""
        refs = []
        rows = whole.tables.get(cs.ITEMS, {})
        for key, row in rows.items():
            value = (row.get(cs.COMPONENT_COLUMN) or "").strip()
            if not value or self.find_markers(cs.mask_undecided(value)):
                continue
            rid = value if value in old_components.rows else next(
                (i for i, r in old_components.rows.items() if (r.get(cs.DESIGN_NAME) or "").strip() == value), None)
            if rid is None:
                self.report.violations.append(f"{cs.ITEMS} {key} {cs.COMPONENT_COLUMN}: {value!r} は古い版の部品（ID か名前）に無い（照合の違反——check-screens.py）")
                continue
            refs.append((key, value, rid))
        return refs

    def qa_refs(self, whole, layer) -> list[tuple[str, str, str]]:
        """(Q&A 表, 番号, 古い版の ID)。`質問` に ID が語の区切りで現れる行。"""
        refs = []
        patterns = [(rid, id_pattern(rid)) for rid in layer.rows]
        for table, rows in ((cs.SHARED_QA, whole.qa), (cs.INTERNAL_QA, whole.internal)):
            for number, row in rows.items():
                question = row.get(QUESTION) or ""
                for rid, pattern in patterns:
                    if pattern.search(question):
                        refs.append((table, number, rid))
        return refs

    def check(self) -> int:
        problems, _, whole = self.merged()
        if problems:
            self.report.violations.extend(f"版の重ね合わせ: {problem}" for problem in problems)
            return self.finish()
        # 設定の見出し行が違えば違反（`named_setting` は見出しが違えば名指していないと読む——見出しの違反は `check-screens.py` の `read_profile` が出す前提）。
        # profile の行は見ない——デザインシステムの行と関係が無く、照らすのは `check-screens.py`
        text = self.text(whole, cs.SETTINGS)
        if text is not None:
            try:
                rows = list(csv.reader(io.StringIO(text, newline="")))
            except csv.Error as e:
                raise Unreadable(f"{cs.SETTINGS}: CSV として読めない（{e}）") from None
            if not rows or [cell.strip() for cell in rows[0]] != cs.SETTINGS_COLUMNS:
                self.report.violations.append(f"{cs.SETTINGS}:1: 見出し行が決まり（{','.join(cs.SETTINGS_COLUMNS)}）と違う")
                return self.finish()
        setting = self.named_setting(whole, cs.DESIGN_KEY)
        if setting is None:
            print(f"{cs.SETTINGS} が {cs.DESIGN_KEY} を名指していない——比べるものが無い")
            return 0
        if setting is False:
            return self.finish()
        repo, name, tag = setting
        old = self.old if self.old is not None else tag
        ext = self.external_module("デザインシステムを")
        try:
            clone, source = ext.find_clone(repo, project=self.docs.resolve().parent)
            old_commit = ext.resolve_tag(clone, old)
        except ext.Undetermined as e:
            raise Stop(f"デザインシステム {repo} の {name} を読めない: {e}") from None
        except Exception as e:  # noqa: BLE001 — git が無い・パスが読めないなど
            raise Stop(f"デザインシステム {repo} の {name} を読めない: {type(e).__name__}: {e}") from None
        old_layers = [self.layer(ext, clone, old_commit, name, old, spec, missing_ok=not spec[3]) for spec in LAYERS]
        # 古い版の部品の層と、項目の値が古い版に在るかは、比べる新しい版が無くても照らす
        refs = {LAYERS[0][0]: [(f"{cs.ITEMS} {key} {cs.COMPONENT_COLUMN} {value}", rid, value) for key, value, rid in self.item_refs(whole, old_layers[0])]}
        for spec, layer in zip(LAYERS[1:], old_layers[1:]):
            refs[spec[0]] = [] if layer is None else [(f"{table} {number} {QUESTION}", rid, None) for table, number, rid in self.qa_refs(whole, layer)]
        try:
            new = self.new if self.new is not None else self.newest(ext, clone, name, old)
            if new == old:
                what = f"{old} より大きい release-v<n> のタグが無い" if self.new is None else f"新しい版 {new} は古い版と同じ"
                print(f"デザインシステム {repo} の {name}——{what}。比べない（clone {clone}（出所: {source}））")
                return self.finish()
            new_commit = ext.resolve_tag(clone, new)
        except ext.Undetermined as e:
            raise Stop(f"デザインシステム {repo} の {name} を読めない: {e}") from None
        print(f"デザインシステム {repo} の {name}——タグ {old} → {new}。clone {clone}（出所: {source}）")
        for spec, old_layer in zip(LAYERS, old_layers):
            if old_layer is None:
                continue
            new_layer = self.layer(ext, clone, new_commit, name, new, spec, missing_ok=True)
            try:
                broken = ext.check_links(clone, new_commit, new_layer) if new_layer is not None else []
            except ext.Undetermined as e:
                raise Stop(f"デザインシステム {repo} の {name}（タグ {new}）の層 {spec[0]} のリンクを読めない: {e}") from None
            if new_layer is None and refs[spec[0]]:
                print(f"{new} に層 {spec[0]} が無い——指した行を全部「{KIND_REMOVED}」にする")
            vocab = set()
            if new_layer is not None and spec[0] == cs.DESIGN_LAYER:
                vocab = set(new_layer.rows) | {(r.get(cs.DESIGN_NAME) or "").strip() for r in new_layer.rows.values()}
            for where, rid, value in refs[spec[0]]:
                for kind, detail in compare(old_layer.rows, new_layer.rows if new_layer is not None else None, broken, rid):
                    extra = [detail] if detail else []
                    if value is not None and value not in vocab:
                        extra.append(f"値 {value!r} は{OUTSIDE_VOCAB}")
                    print(f"{CANDIDATE}{where}: 層 {spec[0]} の {rid}: {kind}（{repo} の {name} タグ {old} → {new}）"
                          f"{'——' + '・'.join(extra) if extra else ''}")
                    self.found += 1
        print(f"起票の候補 {self.found} 件（番号は振らない）")
        return self.finish()

    def finish(self) -> int:
        for line in self.report.violations:
            print(f"違反: {line}")
        return 1 if self.report.violations or self.found else 0


def main(argv: list[str]) -> int:
    args = list(argv)
    named: dict[str, str | None] = {"--spec-loop": None, "--upto": None, "--old": None, "--new": None}
    try:
        for flag in named:
            while flag in args:
                at = args.index(flag)
                if at + 1 >= len(args) or named[flag] is not None:
                    raise ValueError(f"{flag} には値を 1 つ渡す")
                named[flag] = args[at + 1]
                del args[at:at + 2]
        if named["--upto"] is not None and not re.fullmatch(r"[1-9][0-9]*", named["--upto"]):
            raise ValueError("--upto には 1 以上の整数を 1 つ渡す")
        for flag in ("--old", "--new"):
            if named[flag] is not None and (not named[flag] or named[flag].startswith("-")):
                raise ValueError(f"{flag} にはタグの名前を 1 つ渡す")
        if len(args) != 1 or args[0].startswith("-"):
            raise ValueError(__doc__.splitlines()[2] if __doc__ else
                             f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    docs = Path(args[0])
    if not docs.is_dir():
        print(f"{docs}: ディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    upto = int(named["--upto"]) if named["--upto"] is not None else None
    try:
        spec_loop = cs.find_spec_loop(named["--spec-loop"], docs)
        shown = cs.check_version(spec_loop)
        differ = Differ(spec_loop, docs, upto, named["--old"], named["--new"])
        print(f"spec-loop {shown}（{spec_loop}）の重ね方と外部の profile の読み方で、デザインシステムの版の差分を見る")
        return differ.check()
    except Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    except Unreadable as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
