#!/usr/bin/env python3
"""デザインシステムの `release-v<n>` を、前のリリースと比べて、UI プロファイルの実装のリポジトリへ登録する Issue の本文にする（#1622）。

usage: python3 handoff.py <正本のディレクトリ> <n> --repo <持ち主>/<リポジトリ> [--ui-profile <持ち主>/<リポジトリ> <名前> <タグ>] [--clone <UI プロファイルの手元の clone>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/handoff.md`（単位・本文の節・印・置き場所・UI プロファイルの読み方）である**（このプラグインの中にある）。
UI プロファイルの層 `デザインシステム`・`部品の対応` の形の原本は screen-spec の `references/design-system.md` の「UI プロファイルとの組み合わせ」（#1612）。
下の定数はその写しで、**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-handoff.py` が突き合わせる**（design-system は screen-spec を読み込まない）。

- **`release-v<n>` のタグの時点の木を `git archive` で一時ディレクトリに写して読む**——作業ツリーの変更も未追跡のファイルも入らない（読み出しは同じ場所の `build-site.py` の `extract`）。
- 比べるのは、その木で重ねた v1〜v<k>（k はガイドのリポジトリのタグ `release-v<k>`（k < n）の最大。無ければ空——全部が追加）と v1〜v<n> の全体。
  重ね方は spec-loop の `merge-versions.py` の `merge`、行の比べ方は spec-loop の `diff-versions.py` の `compare_maps` を読み込む（写さない）。検査は同じ場所の `check-design-system.py` を先に当てる。
- **トークンは別名を解いた値で比べる**——部品の仕様の行が指すトークンから、別名（合成の型の中の別名も）でたどり着いた値をモードごとに比べ、違えばその部品を変わったとする。
- **UI プロファイルを名指せば**（`--ui-profile`）、そのタグの時点の層 `デザインシステム`・`部品の対応` を spec-loop の `external-profile.py` で読み（写さない）、部品の対応を本文に出す。
- 書くのはガイドのリポジトリの根の `build/design-system-handoff/release-v<n>/<UI プロファイルの名前 か _>/` だけ（印 `.design-system-handoff`。コミットしない）。登録はしない——スキル（`skills/handoff/`）が利用者に確かめてから登録する。
- 標準ライブラリと `git` だけを使う。

終了コード:

- 0: 作った
- 1: 作らない——検査の違反・デザインの表が無い・設定の `名前` が決まっていない・その時点に正本のディレクトリか v<n> が無い・重ね合わせが決まりに反する
- 2: 判定していない——引数の誤り・正本のディレクトリが無い・タグ `release-v<n>` を解決できない・読めない・想定外の例外
- 3: 引き渡すものが無い——部品・トークン・パターンのどれも変わっていない（規則だけの変更を含む）。何も書かない
- 4: 止めた——spec-loop が見つからない・版が範囲の外・UI プロファイルを読めない・UI プロファイルの層が決まりに合わない・別のデザインシステムを名指す
- 5: 書かない——置き場所が印の無い中身のあるディレクトリ・ディレクトリでない・シンボリックリンク

**守ること**:

- 部品の本文は、その部品の `components.csv` の行か、`部品ID` がその部品の `component-specs.csv` の行が、足された・変わった・消えたときに作る
- 部品の仕様の行が指すトークン（`文字色`・`背景色`・`枠線`・`ほかのトークン`）の、別名を解いた値がどれかのモードで違えば、その部品の本文を作る（指すトークンの行が変わらなくても）
- 別名を解いた値が前と後で同じなら、別名の先の行が変わっても部品の本文を作らない（トークンの本文は作る）。値は生成器の DTCG の `$value` の形に直して比べる（`#FFFFFF` と `#ffffff`、`8px` と `8.0px` は同じ）。JSON として読めない合成の型のセルは書いたまま比べる
- 別名の先の変更で出た部品の根拠の Q&A は、別名を解く途中で辿った行のうち前と後で違う行の根拠
- 別名は合成の型の値の中もたどる
- トークンの本文は `tokens.csv` の行が 1 つでも足された・変わった・消えたときに 1 件
- パターンの本文は `patterns.csv` の行が足された・変わった・消えたときに 1 件ずつ
- 規則だけの変更では本文を作らず 3。規則が変わった版では、各本文の `## 変わったもの` に変わった規則を並べる
- 前のリリースのタグが無ければ全部を追加にする
- 本文の先頭の行は印、節は `SECTIONS` の順
- 部品の受入基準は部品の仕様の行ごとに 1 行。消えた部品は撤去の 1 行
- 部品の対応が無い（UI プロファイルを名指さないときも）なら、対応の行を受入基準の先頭に置く
- 部品の対応は部品の `ID` か `名前` で引く
- 内部の層（`D-`）の Q&A の番号を本文（別名を解いた値の行も）と題に出さない。根拠の共有の Q&A の番号を出す
- 題に入れる部品の名前は識別名の形（`check-design-system.py` の `COMPONENT_NAME`）のときだけ——ほかは部品ID だけ
- 表から来た文字列はコードスパンに入れる（中のバッククォートより長い区切りで）
- 層 `デザインシステム` の `リポジトリ`・`名前` が `--repo`・設定の `名前` と違えば 4。行が 1 行ちょうどでなければ 4。`部品の対応` だけあれば 4
- 層の後ろの列が原本と違えば 4。層の形式の版が範囲（`1` 以上 `2` 未満）の外なら 4
- 範囲（`下限`・`上限`）が n を含まなくても止めない——本文に範囲を書く
- タグの時点の木を読み、作業ツリーを読まない
- 書くのは置き場所のディレクトリだけ。印の無い中身のあるディレクトリ・ディレクトリでない（置き場所の親も）・シンボリックリンクなら 1 つも書かずに 5。印があれば中身を消して作り直す
- 1・2・3・4 なら何も書かない

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **前のリリースのタグの時点の木そのものとの比較** | `release-v<n>` の木の v1〜v<k> を重ねる。リリース後に v<k> を直した正本では食い違うが、凍結は spec-loop の `check-frozen.py` が正本の CI で見る |
| **本文を登録したか・登録先が正しいか** | 登録はスキルが利用者に確かめてからする。ここは作るだけ |
| **UI プロファイルの `パッケージ`・`名前` が実装に在るか** | 実装のリポジトリの中身は読まない。対応の行をそのまま出す |
| **規則の変更が実装に要るか** | 規則は判定役と人のレビューで扱う（`references/handoff.md`）。本文に並べるだけ |
| **別名が循環する・行き先の無い別名** | 検査（`check-design-system.py`）が違反（1）で止める——ここに来ない。前の版の表は検査を通ったリリースなので同じ |
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parent
sys.dont_write_bytecode = True  # 検査と spec-loop を読み込むときに `__pycache__` を書かない

# ---- `references/handoff.md` の写し
MARKER_LINE = "<!-- design-system-handoff: v1 -->"
SECTIONS = ("## デザインシステム", "## 変わったもの", "## 受入基準", "## 参考資料", "## 実装との対応")
WORK_DIR = "build/design-system-handoff"  # ガイドのリポジトリの根から（コミットしない）
NO_PROFILE_DIR = "_"  # UI プロファイルを名指さないときの置き場所
OUT_MARKER = ".design-system-handoff"
INDEX_FILE = "issues.json"
RELEASE_TAG = "release-v{}"
RELEASE_RE = re.compile(r"release-v([1-9][0-9]*)")
KIND_TOKENS, KIND_COMPONENT, KIND_PATTERN = "トークン", "部品", "パターン"
TOKEN_REF_COLUMNS = ("文字色", "背景色", "枠線")  # 部品の仕様の行がトークンを 1 つ指す列
OTHER_TOKENS = "ほかのトークン"  # `、` で区切って複数を指す列
# `references/outputs.md` の写し（生成物の置き場所。作る側は `build-outputs.py`）
PROFILE_DIR = "spec-profile"
KIT_CSS, KIT_JS = "kit/kit.css", "kit/kit.js"

# ---- screen-spec の `references/design-system.md` の「UI プロファイルとの組み合わせ」の写し（#1612）
LAYER_DS, LAYER_MAP = "デザインシステム", "部品の対応"
DS_COLUMNS = ["リポジトリ", "名前", "下限", "上限"]  # 先頭の `ID,要約,リンク` の後ろ
MAP_COLUMNS = ["部品", "パッケージ", "名前"]
FORMAT_RANGE = ("1", "2")  # (下限（含む）, 上限（含まない）)
REPO_RE = re.compile(r"[^/\s]+/[^/\s]+")
NAME_RE = re.compile(r"[^/\\\s]+")
OUT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # 置き場所に使う UI プロファイルの名前

MARKER_TEXT = "# design-system の引き渡しの本文の置き場所の印（handoff.py が書く。手で書かない）\n# このディレクトリの全部を生成器が作り直す\n"


class Stop(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def code(text: str) -> str:
    """コードスパン——中のバッククォートの並びより長い区切りで包み、改行は空白にする（`@` のメンション・HTML コメントにしない）。"""
    text = re.sub(r"\r\n|[\r\n  \x0b\x0c\x1c\x1d\x1e\x85]", " ", text)
    if not text:
        return "（空）"
    fence = "`" * (max((len(m) for m in re.findall(r"`+", text)), default=0) + 1)
    pad = " " if text.startswith("`") or text.endswith("`") or (text.startswith(" ") and text.endswith(" ") and text.strip()) else ""
    return f"{fence}{pad}{text}{pad}{fence}"


class Handoff:
    def __init__(self, chk, vm, dv, ep, checker, *, canon: Path, n: int, prev: int | None, repo: str, ui: dict | None) -> None:
        self.chk, self.vm, self.dv, self.ep = chk, vm, dv, ep
        self.checker = checker
        self.canon, self.n, self.prev, self.repo, self.ui = canon, n, prev, repo, ui
        self.name = checker.settings.get(chk.NAME_KEY)
        self.after = {path: checker.whole.tables.get(path, {}) for path in chk.TABLES}
        if prev is None:
            self.before = {path: {} for path in chk.TABLES}
        else:
            problems, _, whole, _ = vm.merge(canon, prev)
            if problems:
                raise Stop(1, f"v{prev} の重ね合わせが決まりに反する: {problems[0]}")
            self.before = {path: whole.tables.get(path, {}) for path in chk.TABLES}
        qa = checker.qa
        internal = re.sub(r"\(\?P<[^>]+>", "(?:", qa.INTERNAL_NUMBER.pattern)
        shared = re.sub(r"\(\?P<[^>]+>", "(?:", qa.NUMBER.pattern)
        self.internal_re = re.compile(rf"(?<![A-Za-z0-9-]){internal}(?![0-9])")
        self.shared_re = re.compile(rf"(?<![A-Za-z0-9-]){shared}(?![0-9])")
        self.changes = {path: dv.compare_maps(self.before[path], self.after[path]) for path in chk.TABLES}
        self.modes = sorted({key.partition(chk.MODE_MARK)[2] for table in (self.before, self.after)
                             for key in table[chk.TOKENS] if chk.MODE_MARK in key})
        self.tag, self.prev_tag = RELEASE_TAG.format(n), (RELEASE_TAG.format(prev) if prev is not None else None)

    # ---- 文字列

    def clean(self, text: str) -> str:
        """内部の層（`D-`）の番号を外す（build-site.py の `clean` と同じ外し方）。"""
        if not self.internal_re.search(text):
            return text.strip()
        text = self.internal_re.sub("\0", text)
        text = re.sub(r"[、・,]\s*\0|\0\s*[、・,]", "", text)
        text = re.sub(r"[（(]\s*\0\s*[）)]", "", text)
        return text.replace("\0", "").strip()

    def numbers(self, rows: list[dict[str, str] | None]) -> list[str]:
        """行の `根拠` の共有の Q&A の番号（出てきた順・重ねない）。"""
        out: list[str] = []
        for row in rows:
            for no in self.shared_re.findall((row or {}).get("根拠", "")):
                if no not in out:
                    out.append(no)
        return out

    # ---- トークンの別名を解く

    def resolve(self, table: dict[str, dict[str, str]], name: str, mode: str | None, seen: tuple = (),
                visited: list | None = None) -> tuple[str, object]:
        """(種類, 別名を解いた値)。合成の型の値の中の別名も解く。辿った行の鍵を visited に足す。"""
        chk = self.chk
        key = f"{name}{chk.MODE_MARK}{mode}" if mode and f"{name}{chk.MODE_MARK}{mode}" in table else name
        row = table.get(key)
        if row is None:
            return ("", "（無い）")
        if name in seen:
            return ("", "（循環）")
        if visited is not None:
            visited.append(key)
        kind, value = row.get("種類", "").strip(), row.get("値", "").strip()
        target = chk.cell_alias(kind, value)
        if target is not None:
            return self.resolve(table, target, mode, seen + (name,), visited)
        if kind in chk.COMPOSITE_TYPES:
            try:
                data = chk.parse_composite(kind, value)
            except ValueError:
                return (kind, value)

            def deep(item):
                if isinstance(item, str) and chk.ALIAS.fullmatch(item):
                    return self.resolve(table, chk.ALIAS.fullmatch(item).group(1), mode, seen + (name,), visited)[1]
                if isinstance(item, list):
                    return [deep(x) for x in item]
                if isinstance(item, dict):
                    return {k: deep(v) for k, v in item.items()}
                return item
            return (kind, deep(data))
        return (kind, value)

    def canonical(self, kind: str, data: object) -> str:
        """比べる形——生成器が DTCG の `$value` に直した形（`build-outputs.py` の `dtcg_simple`・`dtcg_composite`。表記ゆれを同じにする）。"""
        if kind in self.chk.COMPOSITE_TYPES and isinstance(data, str):
            norm = data  # JSON として読めなかった合成の型のセル（未決定の印など）は書いたまま比べる
        else:
            try:
                norm = self.builder.dtcg_composite(kind, data) if kind in self.chk.COMPOSITE_TYPES else self.builder.dtcg_simple(kind, data)
            except Exception:  # noqa: BLE001 — 直せない値（未決定の印のセルなど）は書いたまま比べる
                norm = data

        def numbers(item):  # 8 と 8.0 を同じ数にする（`exact` は書いた桁のまま int か float を返す）
            if isinstance(item, float) and item.is_integer():
                return int(item)
            if isinstance(item, list):
                return [numbers(x) for x in item]
            if isinstance(item, dict):
                return {k: numbers(v) for k, v in item.items()}
            return item
        return json.dumps([kind, numbers(norm)], ensure_ascii=False, sort_keys=True)

    @staticmethod
    def shown(kind: str, data: object) -> str:
        return f"{kind} {data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, sort_keys=True)}".strip()

    # ---- 部品

    def spec_rows(self, tables: dict, component: str) -> dict[str, dict[str, str]]:
        return {k: r for k, r in tables[self.chk.SPECS].items() if r.get("部品ID", "").strip() == component}

    def token_refs(self, rows: list[dict[str, str]]) -> list[str]:
        out: list[str] = []
        for row in rows:
            names = [row.get(c, "").strip() for c in TOKEN_REF_COLUMNS] + self.chk.split(row.get(OTHER_TOKENS))
            for name in names:
                if name and name not in out:
                    out.append(name)
        return out

    def token_drift(self, refs: list[str]) -> tuple[list[tuple[str, str | None, str, str]], list[dict[str, str]]]:
        """(解いた値が違うもの (トークン, モード, 前, 後), 辿った行のうち前と後で違う行（根拠を出す）)。"""
        chk = self.chk
        out, changed = [], []
        for name in refs:
            for mode in [None, *self.modes]:
                seen_before, seen_after = [], []
                kb, vb = self.resolve(self.before[chk.TOKENS], name, mode, visited=seen_before)
                ka, va = self.resolve(self.after[chk.TOKENS], name, mode, visited=seen_after)
                if self.canonical(kb, vb) == self.canonical(ka, va):
                    continue
                out.append((name, mode, self.shown(kb, vb), self.shown(ka, va)))
                for key in dict.fromkeys(seen_before + seen_after):
                    b, a = self.before[chk.TOKENS].get(key), self.after[chk.TOKENS].get(key)
                    if b != a and (a or b) not in changed:
                        changed.append(a or b)
        return out, changed

    def components(self) -> list[dict]:
        chk = self.chk
        keys = list(self.after[chk.COMPONENTS]) + [k for k in self.before[chk.COMPONENTS] if k not in self.after[chk.COMPONENTS]]
        out = []
        for key in keys:
            before_row, after_row = self.before[chk.COMPONENTS].get(key), self.after[chk.COMPONENTS].get(key)
            own = [c for c in self.changes[chk.COMPONENTS] if c.key == key]
            specs = [c for c in self.changes[chk.SPECS]
                     if key in {(c.before or {}).get("部品ID", "").strip(), (c.after or {}).get("部品ID", "").strip()}]
            refs = self.token_refs(list(self.spec_rows(self.before, key).values()) + list(self.spec_rows(self.after, key).values()))
            drift, drift_rows = self.token_drift(refs) if after_row is not None and before_row is not None else ([], [])
            if not own and not specs and not drift:
                continue
            status = self.dv.ADDED if before_row is None else (self.dv.REMOVED if after_row is None else self.dv.CHANGED)
            out.append({"key": key, "status": status, "own": own, "specs": specs, "drift": drift, "drift_rows": drift_rows,
                        "row": after_row if after_row is not None else before_row})
        return out

    # ---- UI プロファイルの対応

    def mapping_for(self, key: str, row: dict[str, str]) -> list[dict[str, str]]:
        if self.ui is None or self.ui.get("map") is None:
            return []
        names = {key, row.get("名前", "").strip()}
        return [m for m in self.ui["map"] if m.get("部品", "").strip() in names]

    def link(self, table: str, key: str) -> str:
        """索引の行の `リンク` と同じもの（散文の頁か、その行を最後に置いた版の表。`build-outputs.py` の `Builder.link`）。"""
        return self.builder.link(table, key, *self.placed)

    # ---- 本文

    def head(self) -> list[str]:
        lines = [MARKER_LINE, "", SECTIONS[0], "",
                 f"- リポジトリ: {code(self.repo)}",
                 f"- デザインシステム: {code(self.name)}",
                 f"- このリリース: {code(self.tag)}",
                 f"- 前のリリース: {code(self.prev_tag) if self.prev_tag else 'なし（全部が追加）'}"]
        if self.ui is not None:
            lines.append(f"- UI プロファイル: {code(self.ui['repo'])} の {code(self.ui['name'])}（{code(self.ui['tag'])} の時点）")
            ds = self.ui.get("ds")
            if ds is not None:
                upper = ds["上限"].strip()
                shown = f"release-v{ds['下限'].strip()} 以上" + (f" release-v{upper} 未満" if upper else "（上限なし）")
                inside = int(ds["下限"]) <= self.n and (not upper or self.n < int(upper))
                lines.append(f"- UI プロファイルが対応する範囲: {shown}" + ("" if inside else f"——{code(self.tag)} を含まない（実装を終えたら範囲を上げる）"))
        return lines + [""]

    def row_lines(self, label: str, change, columns: list[str]) -> list[str]:
        key = code(self.clean(change.key))
        if change.status == self.dv.CHANGED:
            diffs = [c for c in columns if (change.before or {}).get(c, "") != (change.after or {}).get(c, "")]
            parts = "、".join(f"{c} {code(self.clean(change.before.get(c, '')))} → {code(self.clean(change.after.get(c, '')))}" for c in diffs)
            return [f"- {change.status} {label} {key}: {parts}"]
        row = change.after if change.after is not None else change.before
        cells = "、".join(f"{c} {code(self.clean(row.get(c, '')))}" for c in columns[1:] if c != "根拠")
        reason = f"（理由: {code(self.clean(change.reason))}）" if change.status == self.dv.REMOVED and change.reason else ""
        return [f"- {change.status} {label} {key}: {cells}{reason}"]

    def rules_block(self) -> list[str]:
        rules = self.changes[self.chk.RULES]
        if not rules:
            return []
        out = ["", "この版で変わった規則（実装の Issue にはしない——判定役と人のレビューで扱う）:", ""]
        for c in rules:
            out += self.row_lines("規則", c, self.chk.COLUMNS[self.chk.RULES])
        return out

    def basis_line(self, rows: list) -> list[str]:
        numbers = self.numbers(rows)
        return ["", f"根拠の Q&A: {'・'.join(numbers)}" if numbers else "根拠の Q&A: なし"]

    def references(self, items: list[str]) -> list[str]:
        base = f"{self.repo}@{self.tag}:"
        return ["", SECTIONS[3], ""] + [f"- {code(base + item)}" for item in items]

    def component_body(self, comp: dict) -> tuple[str, str]:
        chk, dv = self.chk, self.dv
        key, row = comp["key"], comp["row"]
        name = self.clean(row.get("名前", ""))
        titled = name if chk.COMPONENT_NAME.fullmatch(name) else ""  # 題には識別名の形の名前だけを入れる（表の文字列をシェルや Markdown に出さない）
        verb = {dv.ADDED: "追加", dv.CHANGED: "変更", dv.REMOVED: "撤去"}[comp["status"]]
        label = f"{titled}（{key}）" if titled else key
        title = f"design-system {self.name} {self.tag}: 部品 {label}の{verb}"
        lines = self.head() + [SECTIONS[1], ""]
        for c in comp["own"]:
            lines += self.row_lines("部品", c, chk.COLUMNS[chk.COMPONENTS])
        for c in comp["specs"]:
            lines += self.row_lines("部品の仕様", c, chk.COLUMNS[chk.SPECS])
        for token, mode, before, after in comp["drift"]:
            shown = f"（モード {code(mode)}）" if mode else ""
            lines.append(f"- 変更 トークン {code(token)}{shown}（別名を解いた値）: {code(self.clean(before))} → {code(self.clean(after))}")
        lines += self.basis_line([c.after or c.before for c in comp["own"] + comp["specs"]]
                                 + comp["drift_rows"])
        lines += self.rules_block()
        mapped = self.mapping_for(key, row)
        criteria = []
        if not mapped and comp["status"] != dv.REMOVED:
            if self.ui is None:
                criteria.append(f"- [ ] 登録先の UI プロファイルの層 `{LAYER_MAP}` に部品 {code(key)}（{code(name)}）の対応があるかを確かめ、無ければ足す")
            else:
                criteria.append(f"- [ ] UI プロファイル {code(self.ui['name'])} の層 `{LAYER_MAP}` に部品 {code(key)}（{code(name)}）の対応を足す")
        if comp["status"] == dv.REMOVED:
            criteria.append(f"- [ ] 実装から部品 {code(key)}（{code(name)}）を撤去する（UI プロファイルの層 `{LAYER_MAP}` の行も外す）")
        else:
            for skey, srow in self.spec_rows(self.after, key).items():
                criteria.append(f"- [ ] 実装の見た目・キーボード操作・読み上げが部品の仕様の行 {code(skey)}"
                                f"（バリエーション {code(self.clean(srow.get('バリエーション', '')))} × 状態 {code(self.clean(srow.get('状態', '')))}）と合う")
        lines += ["", SECTIONS[2], ""] + criteria
        refs = [f"{PROFILE_DIR}/{self.name}/components.csv"]
        if comp["status"] != dv.REMOVED:
            refs.append(self.link(chk.COMPONENTS, key))
        refs += [KIT_CSS, KIT_JS]
        lines += self.references(refs)
        lines += ["", SECTIONS[4], ""]
        if self.ui is None:
            lines.append("UI プロファイルを名指さずに作った——登録先の UI プロファイルの層 `部品の対応` を確かめる。")
        elif mapped:
            lines += [f"- {code(m.get('パッケージ', ''))} の {code(m.get('名前', ''))}（対応の行 {code(m.get('ID', ''))}）" for m in mapped]
        else:
            lines.append(f"UI プロファイル {code(self.ui['name'])} の層 `{LAYER_MAP}` に、この部品の対応が無い。")
        return title, "\n".join(lines) + "\n"

    def tokens_body(self) -> tuple[str, str]:
        chk = self.chk
        title = f"design-system {self.name} {self.tag}: トークン"
        lines = self.head() + [SECTIONS[1], ""]
        changes = self.changes[chk.TOKENS]
        for c in changes:
            lines += self.row_lines("トークン", c, chk.COLUMNS[chk.TOKENS])
        lines += self.basis_line([c.after or c.before for c in changes])
        lines += self.rules_block()
        files = [f"tokens/{self.name}.tokens.json"] + [f"tokens/{self.name}.{m}.tokens.json" for m in (self.checker.settings.get("modes") or [])[1:]]
        lines += ["", SECTIONS[2], "",
                  "- [ ] 実装のトークン（テーマの設定など）が " + "・".join(code(f) for f in files) + " と合う"]
        lines += self.references(files + [f"{PROFILE_DIR}/{self.name}/references.csv"])
        lines += ["", SECTIONS[4], "",
                  "トークンは部品の対応の単位でない——トークンを実装の設定にどう写すかは UI プロファイルの規則（CSS フレームワークとトークンの対応）を見る。"]
        return title, "\n".join(lines) + "\n"

    def pattern_body(self, change) -> tuple[str, str]:
        chk, dv = self.chk, self.dv
        key = change.key
        verb = {dv.ADDED: "追加", dv.CHANGED: "変更", dv.REMOVED: "撤去"}[change.status]
        title = f"design-system {self.name} {self.tag}: パターン {key} の{verb}"
        lines = self.head() + [SECTIONS[1], ""]
        lines += self.row_lines("パターン", change, chk.COLUMNS[chk.PATTERNS])
        lines += self.basis_line([change.after or change.before])
        lines += self.rules_block()
        if change.status == dv.REMOVED:
            criteria = [f"- [ ] 実装からパターン {code(key)} の振る舞いを撤去する"]
        else:
            criteria = [f"- [ ] 実装のパターンの振る舞いがパターン {code(key)} の行と合う"]
        lines += ["", SECTIONS[2], ""] + criteria
        lines += self.references([f"{PROFILE_DIR}/{self.name}/patterns.csv"]
                                + ([self.link(chk.PATTERNS, key)] if change.status != dv.REMOVED else []))
        lines += ["", SECTIONS[4], "", "パターンは部品の対応の単位でない——パターンが使う部品の対応は、その部品の本文を見る。"]
        return title, "\n".join(lines) + "\n"

    def build(self) -> list[dict]:
        chk = self.chk
        issues = []
        if self.changes[chk.TOKENS]:
            title, body = self.tokens_body()
            issues.append({"kind": KIND_TOKENS, "key": "tokens", "status": "", "title": title, "body": body})
        for comp in self.components():
            title, body = self.component_body(comp)
            issues.append({"kind": KIND_COMPONENT, "key": comp["key"], "status": comp["status"], "title": title, "body": body})
        for change in self.changes[chk.PATTERNS]:
            title, body = self.pattern_body(change)
            issues.append({"kind": KIND_PATTERN, "key": change.key, "status": change.status, "title": title, "body": body})
        return issues


# ---- ガイドのリポジトリ

def git(root: Path, ep, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=ep._child_env())


def previous_release(root: Path, ep, n: int) -> int | None:
    proc = git(root, ep, "tag", "--list", "release-v*")
    if proc.returncode != 0:
        raise Stop(2, f"{root}: タグを読めない——判定していない")
    found = [int(m.group(1)) for t in proc.stdout.decode().split() if (m := RELEASE_RE.fullmatch(t))]
    lower = [k for k in found if k < n]
    return max(lower) if lower else None


# ---- UI プロファイル

def read_ui(ep, root: Path, repo: str, name: str, tag: str, clone: str | None, ds_repo: str, ds_name: str) -> dict:
    try:
        path, _ = ep.find_clone(repo, clone, project=root)
        commit = ep.resolve_tag(path, tag)
        layers = {}
        for layer, columns in ((LAYER_DS, DS_COLUMNS), (LAYER_MAP, MAP_COLUMNS)):
            try:
                read = ep.read_layer(path, commit, name, layer, *FORMAT_RANGE)
            except ep.LayerMissing:
                layers[layer] = None
                continue
            for file in read.files:
                head = ep._csv_rows(ep.read_blob(path, commit, file), file)[0]
                if head[3:] != columns:
                    raise Stop(4, f"UI プロファイルの層 {layer} の後ろの列が {','.join(columns)} でない: {','.join(head[3:])}")
            layers[layer] = list(read.rows.values())
    except ep.Undetermined as e:
        raise Stop(4, f"UI プロファイルを読めない: {e}") from None
    ui = {"repo": repo, "name": name, "tag": tag, "ds": None, "map": layers[LAYER_MAP]}
    if layers[LAYER_DS] is None:
        if layers[LAYER_MAP] is not None:
            raise Stop(4, f"UI プロファイルに層 {LAYER_MAP} があるのに層 {LAYER_DS} が無い（何のデザインシステムの部品か決められない）")
        return ui
    if len(layers[LAYER_DS]) != 1:
        raise Stop(4, f"UI プロファイルの層 {LAYER_DS} の行が 1 行ちょうどでない（{len(layers[LAYER_DS])} 行）")
    ds = layers[LAYER_DS][0]
    if ds.get("リポジトリ", "").strip() != ds_repo or ds.get("名前", "").strip() != ds_name:
        raise Stop(4, f"UI プロファイルが名指すデザインシステム（{ds.get('リポジトリ', '').strip()} の {ds.get('名前', '').strip()}）が、"
                      f"引き渡すもの（{ds_repo} の {ds_name}）と違う")
    low, high = ds.get("下限", "").strip(), ds.get("上限", "").strip()
    if not re.fullmatch(r"[1-9][0-9]*", low) or (high and (not re.fullmatch(r"[1-9][0-9]*", high) or int(low) >= int(high))):
        raise Stop(4, f"UI プロファイルの層 {LAYER_DS} の範囲（下限 {low!r}・上限 {high!r}）が決まりに合わない")
    ui["ds"] = ds
    return ui


# ---- 書く

def prepare(out: Path) -> None:
    for parent in [*reversed(out.parents[:3]), out]:
        if parent.is_symlink():
            raise Stop(5, f"{parent}: シンボリックリンク——書かない")
        if parent != out and parent.exists() and not parent.is_dir():
            raise Stop(5, f"{parent}: ディレクトリでない——書かない")
    if out.exists():
        if not out.is_dir():
            raise Stop(5, f"{out}: ディレクトリでない——書かない")
        if any(out.iterdir()) and not (out / OUT_MARKER).is_file():
            raise Stop(5, f"{out}: 印（{OUT_MARKER}）の無いディレクトリに中身がある——手で置いたものを消さないよう、書かない")


def write(out: Path, issues: list[dict]) -> list[str]:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / OUT_MARKER).write_text(MARKER_TEXT, encoding="utf-8")
    index, files = [], []
    for i, issue in enumerate(issues, start=1):
        slug = re.sub(r"[^A-Za-z0-9-]", "-", issue["key"]).strip("-") or "item"
        file = f"{i:02d}-{slug}.md"
        (out / file).write_text(issue["body"], encoding="utf-8")
        index.append({"file": file, "title": issue["title"], "kind": issue["kind"], "key": issue["key"], "status": issue["status"]})
        files.append(file)
    (out / INDEX_FILE).write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return files


def generate(canon_arg: Path, n: int, repo: str, *, ui_args: tuple[str, str, str] | None = None, clone: str | None = None,
             named: str | None = None) -> tuple[Path, list[str], str]:
    """(置き場所, 書いたファイル, 検査の出力)。止まるときは Stop（終了コードつき）。"""
    root = canon_arg.resolve().parent
    try:
        chk = _load("check_design_system", HERE / "check-design-system.py")
        bs = _load("build_site", HERE / "build-site.py")
        bo = _load("build_outputs", HERE / "build-outputs.py")
    except (OSError, SyntaxError, ImportError) as e:
        raise Stop(2, f"{HERE}: 検査か読み出しを読み込めない（{e}）——判定していない") from None
    try:
        spec_loop = chk.find_spec_loop(named, canon_arg.resolve())
        shown = chk.check_version(spec_loop)
    except chk.Stop as e:
        raise Stop(4, f"止めた: {e}") from None
    scripts = spec_loop / "scripts"
    try:
        vm = _load("merge_versions", scripts / "merge-versions.py")
        dv = _load("diff_versions", scripts / "diff-versions.py")
        ep = _load("external_profile", scripts / "external-profile.py")
    except (OSError, SyntaxError, ImportError) as e:
        raise Stop(2, f"{scripts}: spec-loop のスクリプトを読み込めない（{e}）——判定していない") from None
    tag = RELEASE_TAG.format(n)
    prev = previous_release(root, ep, n)
    try:
        tmp, _ = bs.extract(root, f"refs/tags/{tag}", ep._child_env())
    except bs.Stop as e:
        raise Stop(2, f"タグ {tag}: {e}") from None
    try:
        try:
            name = vm.canon_dir(tmp)
        except vm.CanonDirError as e:
            raise Stop(2, f"{tag} の時点の {e}——判定していない") from None
        src_canon = tmp / name
        if not src_canon.is_dir():
            raise Stop(1, f"{tag} の時点に正本のディレクトリ {name} が無い——作るものが無い")
        if not (src_canon / f"v{n}").is_dir():
            raise Stop(1, f"{tag} の時点の {name}/ に v{n} が無い——作るものが無い")
        checker = chk.Checker(spec_loop, src_canon, n)
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                result = checker.check()
        except chk.Unreadable as e:
            raise Stop(2, f"{e}——判定していない") from None
        report = f"spec-loop {shown}（{spec_loop}）の決まりで検査した（{tag} の時点）\n" + buffer.getvalue()
        if result == 1:
            raise Stop(1, report + "検査の違反がある——本文を作らない（check-design-system.py の出力を見る）")
        if checker.whole is None:
            raise Stop(1, "デザインの表が無い——作るものが無い")
        ds_name = checker.settings.get(chk.NAME_KEY)
        if not ds_name:
            raise Stop(1, f"{chk.SETTINGS} の {chk.NAME_KEY} が決まっていない——本文を作らない")
        ui = None
        if ui_args is not None:
            ui = read_ui(ep, root, *ui_args, clone, repo, ds_name)
        checker.version_list = checker.version_list[:n]  # 索引の行の `リンク` を v<n> までの版で決める
        handoff = Handoff(chk, vm, dv, ep, checker, canon=src_canon, n=n, prev=prev, repo=repo, ui=ui)
        bo.CHK = chk
        handoff.builder = bo.Builder(chk, checker, src_canon)
        handoff.placed = handoff.builder.placements()
        issues = handoff.build()
    except vm.Unreadable as e:
        raise Stop(2, f"{e}——判定していない") from None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not issues:
        raise Stop(3, report + f"引き渡すものが無い——{tag} は前のリリース（{RELEASE_TAG.format(prev) if prev else 'なし'}）から部品・トークン・パターンを変えていない。何も書かない")
    out = root / WORK_DIR / tag / (ui_args[1] if ui_args else NO_PROFILE_DIR)
    prepare(out)
    files = write(out, issues)
    return out, files, report


def main(argv: list[str]) -> int:
    args = list(argv)
    opts: dict[str, str | None] = {"--repo": None, "--clone": None, "--spec-loop": None}
    ui_args = None
    try:
        for flag in opts:
            while flag in args:
                at = args.index(flag)
                if at + 1 >= len(args) or opts[flag] is not None:
                    raise ValueError(f"{flag} には値を 1 つ渡す")
                opts[flag] = args[at + 1]
                del args[at:at + 2]
        if "--ui-profile" in args:
            at = args.index("--ui-profile")
            if len(args) < at + 4:
                raise ValueError("--ui-profile には <持ち主>/<リポジトリ> <名前> <タグ> を渡す")
            ui_args = tuple(args[at + 1:at + 4])
            del args[at:at + 4]
            if "--ui-profile" in args:
                raise ValueError("--ui-profile は 1 つだけ（UI プロファイルごとに走らせる）")
        if len(args) != 2 or any(a.startswith("-") for a in args) or not re.fullmatch(r"[1-9][0-9]*", args[1]):
            raise ValueError(__doc__.splitlines()[2] if __doc__ else f"usage: python3 {Path(__file__).name} …")
        if not opts["--repo"] or not REPO_RE.fullmatch(opts["--repo"]):
            raise ValueError("--repo には <持ち主>/<リポジトリ>（デザインシステムを置いたガイドのリポジトリ）を渡す")
        if ui_args is not None:
            if not REPO_RE.fullmatch(ui_args[0]) or not NAME_RE.fullmatch(ui_args[1]) or ui_args[1] in (".", "..") \
                    or not OUT_NAME_RE.fullmatch(ui_args[1]) or not ui_args[2] or ui_args[2].startswith("-"):
                raise ValueError("--ui-profile の <持ち主>/<リポジトリ> <名前> <タグ> の形が違う")
        elif opts["--clone"] is not None:
            raise ValueError("--clone は --ui-profile と一緒に渡す")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    canon = Path(args[0])
    if not canon.is_dir():
        print(f"{canon}: ディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    try:
        out, files, report = generate(canon, int(args[1]), opts["--repo"], ui_args=ui_args, clone=opts["--clone"], named=opts["--spec-loop"])
    except Stop as e:
        print(e, file=sys.stderr if e.code in (2, 4, 5) else sys.stdout)
        return e.code
    print(report, end="")
    print(f"作った: 本文 {len(files)} 件——{out}（一覧は {INDEX_FILE}。登録はしていない——/design-system:handoff が確かめてから登録する）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
