#!/usr/bin/env python3
"""デザインシステムの表から生成物（索引・DTCG のトークン・描画キット）を作る。`--check` は書かずに比べる（#1619）。

usage: python3 build-outputs.py <正本のディレクトリ> [--check] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/outputs.md`（置き場所・印・索引の層と列・DTCG の形・描画キットの約束）と `references/tree.md`（表・モード・合成の型）である**
（このプラグインの中にある）。下の定数はその写しで、**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-build-outputs.py` が突き合わせる。**

- **検査を先に当てる**——同じ場所の `check-design-system.py` を読み込み（写さない）、その結果が違反（1）なら 1 つも書かない・比べない。
  未決定の印と必須の欄の空（3）だけなら作る（印のあるセルの出し方は `references/outputs.md` の「未決定のセル」）。
- **作るのは最新の版（作業中の版を含む）を重ねた全体から**——spec-loop の `merge-versions.py` の重ね方（検査が読み込んだもの）。
- **書く先は正本のディレクトリの親（ガイドのリポジトリの根）**——`spec-profile/<名前>/`・`tokens/<名前>.tokens.json`（モードごとに `tokens/<名前>.<モード>.tokens.json`）・`kit/kit.css`・`kit/kit.js`。
  渡した正本のディレクトリの名前が、根の `CLAUDE.md` の `正本のディレクトリ:` の行（spec-loop の `canon_dir`）と違えば 2。
- **同じ入力から同じバイト**——時刻・乱数を書かず、並びは表の重ねた順。
- 標準ライブラリだけを使う。

終了コード:

- 0: 作った（`--check` なら、生成物が今の表から作るものと同じ）。未決定の印があっても 0（検査の出力に出る）
- 1: 作らない——検査の違反・デザインの表が無い・設定の `名前` が決まっていない（未決定・空）
- 2: 判定していない——引数の誤り・正本のディレクトリが無い・読めない・正本のディレクトリの名前が `CLAUDE.md` の行と違う・想定外の例外
- 3: （`--check`）生成物が古い——作り直すと変わる・無い・余分なファイルがある
- 4: 検査の前に止めた——spec-loop が見つからない・版が範囲の外（検査と同じ）
- 5: 書かない——印（`spec-profile/<名前>/.design-system`）の無い同じ名前のディレクトリに中身がある・印に無い同じ名前のファイルがある・
  置き場所にシンボリックリンクかファイルでないものがある・印の中身が決まりと違う（`--check` も 5）

**守ること**:

- 検査が 1・2・4 なら、その終了コードで止まり、何も書かない（`--check` も比べない）
- 書く前に全部の生成物をバイトにし、置き場所の決まり（5）を全部見てから書く——5 なら 1 つも書かない
- 生成器が書くのは、印のある `spec-profile/<名前>/` の中と、印が並べた `tokens/`・`kit/` のファイルだけ。印の無い同じ名前のディレクトリ（中身があるもの）と、
  印に並んでいない同じ名前のファイルは上書きしない。印の中身は `tokens/<ファイル>`・`kit/<ファイル>` の行だけ（ほかの行があれば 5——印を書き換えてほかのファイルを消させない）
- `spec-profile/<名前>/` の中の作らないファイル・ディレクトリと、前の印が並べて今は作らないファイルを消す（モードを減らしたとき）
- 索引は spec-loop の外部の profile の形（`profile.csv` と層ごとの表。先頭の 3 列は `ID,要約,リンク`）。`リンク` は、散文の頁（`<ID>.md`）があればそのファイルを最後に置いた版、
  無ければその行を最後に置いた版の表——版ごとの置き場所は spec-loop の `merge-versions.py` の `list_files`・`read_rows` で読む（写さない）
- 数は丸めない（色の成分だけ小数 4 桁）。DTCG は 2025.10 の形——`.` の入れ子・`$type`・`$value`（色は `colorSpace`・`components`・`alpha`・`hex`、寸法と時間は `value`・`unit`）・`$description`。別名は `{…}` のまま。
  モードごとに全部のトークンを持つファイルを作り、そのモードの行で置き換える（別名はファイルの中で解ける）
- 未決定の印のあるセル: 索引はそのまま写す。DTCG は対応する欄にセルの文字列をそのまま書き、`$extensions` の `design-system` の `未決定` に列の名前を並べる。
  描画キットは CSS の宣言を書かず（トークンと列を名指す注釈だけ。セルの文字列は書かない）、描き方は、部品の仕様のセルに印があるか、列が指すトークン（別名の先と合成の型の中の別名も）の種類か値が
  どれかのモードで未決定なら、要素に `data-ds-undecided` を付けてその列の見た目を当てない。必須の欄の空も未決定と同じに扱う
- 描画キット: 外を読まない（`url(`・`@import`・ネットワーク）・大域の名前は `DesignSystemKit` だけ・描く先は渡された要素だけ・表に無い部品・状態は誤りを示す要素を返す・
  HTML に埋め込んでも閉じない（JS の文字列の `<` と行の区切りの文字は `\\u` で書き、CSS の文字列の `<` は `\\3c ` で書く）
- ファイルを書くのは生成物だけ（spec-loop と検査を読み込むときの `__pycache__` も書かない）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **生成した DTCG を実際の道具（デザインツール・変換の道具）が読めるか** | 道具をこの生成器は持たない。2025.10 の形に合わせて書くだけ |
| **描画キットの見た目**（部品らしく見えるか） | 描き方は参照の実装で、表の色・枠・影・文字の組をそのまま当てるだけ。部品の形（ボタンの角丸など）は表に列が無い |
| **CSS で 1 つの値に書けない値**（`strokeStyle` の `dashArray` の物・それを使う `border`） | CSS の値にならない。宣言を書かず、注釈で名指す |
| **設定の `名前` を変えたときの古い `spec-profile/<前の名前>/`** | 名前は最初の版で決めて変えない（検査が見る）。変えたなら古いディレクトリは手で消す |
| **印を手で書いたディレクトリ** | 印が在れば生成器のものと読む |
| **作業中の版がリリース済みか・使う側が読む時点** | spec-loop の `check-frozen.py` と使う側（`release-v<n>` のタグを読む）が見る |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import json
import os
import re
import sys
import unicodedata
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # 検査と spec-loop を読み込むときに `__pycache__` を書かない

# ---- `references/outputs.md` の写し
PROFILE_DIR = "spec-profile"
TOKENS_DIR = "tokens"
KIT_DIR = "kit"
MARKER = ".design-system"
MARKER_HEAD = ("# design-system の生成物の印（build-outputs.py が書く。手で書かない）\n"
               "# このディレクトリの全部と、下に並べたファイルは生成器が作り直す\n")
OUTSIDE = re.compile(r"(?:tokens|kit)/[^/.][^/]*")  # 印に並べてよい行
PROFILE_CSV = "profile.csv"
PROFILE_COLUMNS = ["層", "形式の版", "ファイル", "重ねる先"]
FORMAT_VERSION = "1"
HEAD3 = ["ID", "要約", "リンク"]
# 層 → (ファイル, 元の表, 要約の列, 後ろの列)。層 `参照` は表を持たない
LAYERS = [
    ("部品", "components.csv", "components.csv", "表示名", ["名前", "項目の種類"]),
    ("パターン", "patterns.csv", "patterns.csv", "名前", ["screen-spec の項目"]),
    ("規則", "rules.csv", "rules.csv", "規則", ["区分", "対象"]),
]
REFERENCE_LAYER, REFERENCE_FILE = "参照", "references.csv"
REF_TOKENS, REF_KIT_CSS, REF_KIT_JS = "tokens", "kit-css", "kit-js"
TOKENS_SUFFIX = ".tokens.json"
KIT_CSS, KIT_JS = "kit/kit.css", "kit/kit.js"
EXTENSION = "design-system"
UNDECIDED = "未決定"
GLOBAL = "DesignSystemKit"
MODE_ATTR = "data-ds-mode"
DEFAULT_VARIATION = None  # 渡さなければ、その部品の表の最初のバリエーション
DEFAULT_STATE = "通常"
DTCG_VERSION = "2025.10"
GENERIC_FAMILIES = ("serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif",
                    "ui-monospace", "ui-rounded", "math", "emoji", "fangsong")
FONT_WEIGHT_NUMBERS = {"thin": 100, "hairline": 100, "extra-light": 200, "ultra-light": 200, "light": 300, "normal": 400, "regular": 400,
                       "book": 400, "medium": 500, "semi-bold": 600, "demi-bold": 600, "bold": 700, "extra-bold": 800, "ultra-bold": 800,
                       "black": 900, "heavy": 900, "extra-black": 950, "ultra-black": 950}
TYPOGRAPHY_CSS = {"fontFamily": "font-family", "fontSize": "font-size", "fontWeight": "font-weight", "letterSpacing": "letter-spacing",
                  "lineHeight": "line-height"}


class Stop(Exception):
    """置き場所の決まりで書かない（5）。"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def csv_bytes(rows: list[list[str]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def json_bytes(data) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def component(value: float) -> int | float:
    """色の成分（0〜1）を小数 4 桁まで。整数なら int。丸めるのは色の成分だけ（16 進の 1 段は 1/255 ≒ 0.0039 で、4 桁で元の 16 進に戻る）。"""
    rounded = round(value, 4)
    return int(rounded) if rounded == int(rounded) else rounded


def exact(value) -> int | float:
    """数の文字列（検査を通った形）か JSON の数を、丸めずに数に。整数の形なら int。"""
    if isinstance(value, (int, float)):
        return value
    text = value.strip()
    # 整数は Decimal を通して読む——先頭に 0 を並べた長い数字（`000…01`）で int() の桁の上限に当たらない（値の桁は検査が有限に抑える）
    return int(Decimal(text)) if re.fullmatch(r"-?[0-9]+", text) else float(text)


def decimal_text(value) -> str:
    """数を CSS に書く文字列に——文字列ならそのまま、数なら JSON の書き方（`0.58`・`1`）。"""
    return value.strip() if isinstance(value, str) else json.dumps(value)


def css_name(token: str) -> str:
    return "--" + token.replace(".", "-")


def css_string(text: str) -> str:
    out = text.replace("\\", "\\\\").replace('"', '\\"').replace("<", "\\3c ").replace("\n", "\\a ").replace("\r", "\\d ")
    return f'"{out}"'


def js_safe(text: str) -> str:
    """JS に埋め込む JSON を HTML の `<script>` に入れても閉じないように。"""
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


class Builder:
    def __init__(self, chk, checker, docs: Path) -> None:
        self.chk = chk
        self.checker = checker
        self.vm = checker.versions
        self.docs = docs
        self.whole = checker.whole
        self.settings = checker.settings
        self.rows = checker.rows  # 印の無いセルだけ（検査の `cells`）
        self.raw = {path: self.whole.tables[path] for path in chk.TABLES}
        self.name = self.settings.get(chk.NAME_KEY)
        modes = self.settings.get("modes") or []
        self.default_mode = modes[0] if modes else None
        self.other_modes = modes[1:]

    # ---- 索引

    def placements(self) -> tuple[dict[str, int], dict[tuple[str, str], int]]:
        """版のディレクトリからのパス → それを最後に置いた版、(表, 鍵) → その行を最後に置いた版（spec-loop の `list_files`・`read_rows` で読む）。"""
        vm = self.vm
        found = vm.tracked(self.docs)
        index, owned = (None, None) if found is None else (found[0], vm.owners(self.docs, found[1]))
        files_last: dict[str, int] = {}
        rows_last: dict[tuple[str, str], int] = {}
        for number, root in self.checker.version_list:
            entries = vm.spelled(root, None if index is None else index.get((root.name,), set()))
            files = vm.list_files(root, entries, [], index, owned)
            for path in files:
                files_last[path] = number
            for path, (_, key, refs) in vm.DESIGN_TABLES.items():
                if path in files:
                    read = vm.read_rows(files[path], key, refs, [], None)
                    for row_key in (read[1] if read else {}):
                        rows_last[(path, row_key)] = number
        return files_last, rows_last

    def link(self, table: str, key: str, files_last, rows_last) -> str:
        prose = f"{self.chk.DESIGN_DIR}{key}.md"
        if self.chk.PROSE_ID.fullmatch(key) and prose in self.whole.files and prose in files_last:
            return f"{self.docs.name}/v{files_last[prose]}/{prose}"
        return f"{self.docs.name}/v{rows_last[(table, key)]}/{table}"

    def index(self, outside: list[str]) -> dict[str, bytes]:
        files_last, rows_last = self.placements()
        base = f"{PROFILE_DIR}/{self.name}/"
        out: dict[str, bytes] = {}
        profile = [PROFILE_COLUMNS]
        for layer, filename, source, summary, extra in LAYERS:
            table = self.chk.DATA_DIR + source
            rows = [HEAD3 + extra]
            for key, row in self.raw[table].items():
                rows.append([key, row[summary], self.link(table, key, files_last, rows_last), *[row[c] for c in extra]])
            out[base + filename] = csv_bytes(rows)
            profile.append([layer, FORMAT_VERSION, filename, ""])
        refs = [HEAD3]
        token_files = self.token_files()
        for mode, path in token_files:
            shown = f"既定のモード {mode}" if mode == self.default_mode and mode else (f"モード {mode}" if mode else "")
            ident = REF_TOKENS if mode in (None, self.default_mode) else f"{REF_TOKENS}@{mode}"
            refs.append([ident, f"DTCG のトークン{'（' + shown + '）' if shown else ''}", path])
        refs.append([REF_KIT_CSS, "描画キットの CSS", KIT_CSS])
        refs.append([REF_KIT_JS, "描画キットの描き方", KIT_JS])
        out[base + REFERENCE_FILE] = csv_bytes(refs)
        profile.append([REFERENCE_LAYER, FORMAT_VERSION, REFERENCE_FILE, ""])
        out[base + PROFILE_CSV] = csv_bytes(profile)
        out[base + MARKER] = (MARKER_HEAD + "".join(p + "\n" for p in outside)).encode("utf-8")
        return out

    # ---- トークン

    def token_files(self) -> list[tuple[str | None, str]]:
        files = [(self.default_mode, f"{TOKENS_DIR}/{self.name}{TOKENS_SUFFIX}")]
        files += [(mode, f"{TOKENS_DIR}/{self.name}.{mode}{TOKENS_SUFFIX}") for mode in self.other_modes]
        return files

    def token_rows(self, mode: str | None) -> list[tuple[str, dict[str, str], dict[str, str]]]:
        """(トークン, 生のセル, 印の無いセル)——既定でないモードは `<トークン>@<モード>` の行があればそれ。"""
        mark = self.chk.MODE_MARK
        out = []
        for key in self.raw[self.chk.TOKENS]:
            if mark in key:
                continue
            chosen = key
            if mode is not None and mode != self.default_mode and f"{key}{mark}{mode}" in self.raw[self.chk.TOKENS]:
                chosen = f"{key}{mark}{mode}"
            out.append((key, self.raw[self.chk.TOKENS][chosen], self.rows[self.chk.TOKENS][chosen]))
        return out

    def dtcg_simple(self, kind: str, value):
        """単純な型のセルの文字列（合成の型の中の値も）を DTCG 2025.10 の `$value` に。"""
        chk = self.chk
        if isinstance(value, str) and chk.ALIAS.fullmatch(value):
            return value
        if kind == "color":
            r, g, b, a = chk.hex_rgba(value)
            return {"colorSpace": "srgb", "components": [component(r / 255), component(g / 255), component(b / 255)], "alpha": component(a / 255),
                    "hex": "#%02x%02x%02x" % (r, g, b)}
        if kind in ("dimension", "duration"):
            match = re.fullmatch(r"(-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+))([a-z]+)", value)
            return {"value": exact(match.group(1)), "unit": match.group(2)}
        if kind == "number":
            return exact(value)
        if kind == "fontWeight":
            return int(value) if isinstance(value, int) or re.fullmatch(r"[0-9]+", str(value)) else value
        if kind == "fontFamily":
            families = families_of(value)
            return families[0] if len(families) == 1 else families
        if kind == "cubicBezier":
            numbers = value if isinstance(value, list) else [p.strip() for p in value.strip()[1:-1].split(",")]
            return [exact(n) for n in numbers]
        return value  # boolean・strokeStyle の文字列

    def dtcg_composite(self, kind: str, data):
        chk = self.chk
        if isinstance(data, str) and chk.ALIAS.fullmatch(data):
            return data
        if kind == "strokeStyle":
            if isinstance(data, str):
                return data
            return {"dashArray": [self.dtcg_simple("dimension", d) for d in data["dashArray"]], "lineCap": data["lineCap"]}
        if kind in ("shadow", "gradient") and isinstance(data, list):
            return [self.dtcg_composite(kind, item) for item in data]
        keys = {**chk.COMPOSITE_KEYS[kind], **chk.COMPOSITE_OPTIONAL.get(kind, {})}
        out = {}
        for key, sub in keys.items():
            if key not in data:
                continue
            out[key] = self.dtcg_composite(sub, data[key]) if sub == "strokeStyle" else self.dtcg_simple(sub, data[key])
        return out

    def dtcg(self, mode: str | None) -> dict:
        tree: dict = {}
        for key, raw, decided in self.token_rows(mode):
            token: dict = {}
            open_columns = open_cells(decided, ("種類", "値", "説明"))
            kind = decided.get("種類")
            token["$type"] = raw["種類"] if "種類" in open_columns else kind
            if "値" in open_columns or "種類" in open_columns:
                token["$value"] = raw["値"]
            elif kind in self.chk.COMPOSITE_TYPES and self.chk.cell_alias(kind, decided["値"]) is None:
                token["$value"] = self.dtcg_composite(kind, self.chk.parse_composite(kind, decided["値"]))
            else:
                token["$value"] = self.dtcg_simple(kind, decided["値"])
            description = raw["説明"] if "説明" in open_columns else decided["説明"]
            if description:
                token["$description"] = description
            if open_columns:
                token["$extensions"] = {EXTENSION: {UNDECIDED: open_columns}}
            node = tree
            parts = key.split(".")
            for part in parts[:-1]:
                node = node.setdefault(part, {})
            node[parts[-1]] = token
        return tree

    # ---- 描画キット

    def css_simple(self, kind: str, value) -> str | None:
        chk = self.chk
        if isinstance(value, str) and chk.ALIAS.fullmatch(value):
            return f"var({css_name(chk.ALIAS.fullmatch(value).group(1))})"
        if kind in ("color", "dimension", "duration"):
            return value
        if kind == "number":
            return decimal_text(value)
        if kind == "fontWeight":
            return str(FONT_WEIGHT_NUMBERS[value]) if isinstance(value, str) and value in FONT_WEIGHT_NUMBERS else str(int(value))
        if kind == "fontFamily":
            return ", ".join(f if f in GENERIC_FAMILIES else css_string(f) for f in families_of(value))
        if kind == "cubicBezier":
            numbers = value if isinstance(value, list) else [p.strip() for p in value.strip()[1:-1].split(",")]
            return "cubic-bezier(" + ", ".join(decimal_text(n) for n in numbers) + ")"
        if kind == "strokeStyle":
            return value if isinstance(value, str) else None
        return None

    def css_composite(self, kind: str, data) -> str | None:
        chk = self.chk
        if isinstance(data, str) and chk.ALIAS.fullmatch(data):
            return self.css_simple(kind, data)
        if kind == "strokeStyle":
            return self.css_simple(kind, data)
        if kind == "border":
            parts = [self.css_simple("dimension", data["width"]), self.css_composite("strokeStyle", data["style"]), self.css_simple("color", data["color"])]
            return None if None in parts else " ".join(parts)
        if kind == "shadow":
            items = data if isinstance(data, list) else [data]
            out = []
            for item in items:
                if isinstance(item, str):
                    out.append(self.css_simple(kind, item))
                    continue
                words = ["inset"] if item.get("inset") else []
                words += [self.css_simple("dimension", item[k]) for k in ("offsetX", "offsetY", "blur", "spread")]
                words.append(self.css_simple("color", item["color"]))
                out.append(" ".join(words))
            return ", ".join(out)
        if kind == "transition":
            return " ".join([self.css_simple("duration", data["duration"]), self.css_simple("cubicBezier", data["timingFunction"]),
                             self.css_simple("duration", data["delay"])])
        if kind == "gradient":
            stops = []
            for item in data:
                if isinstance(item, str):
                    stops.append(self.css_simple(kind, item))
                    continue
                position = item["position"]
                shown = f"calc({self.css_simple('number', position)} * 100%)" if isinstance(position, str) else f"{decimal_text(exact(str(Decimal(str(position)) * 100)))}%"
                stops.append(f"{self.css_simple('color', item['color'])} {shown}")
            return ", ".join(stops)
        return None

    def css_block(self, mode: str | None) -> list[str]:
        lines = []
        for key, raw, decided in self.token_rows(mode):
            name = css_name(key)
            open_columns = open_cells(decided, ("種類", "値"))
            if open_columns:
                lines.append(f"  /* {name}: {UNDECIDED}（tokens.csv の {'・'.join(open_columns)}） */")
                continue
            kind, value = decided["種類"], decided["値"]
            target = self.chk.cell_alias(kind, value)
            if kind == "typography" and target is None:
                data = self.chk.parse_composite(kind, value)
                for sub, prop in TYPOGRAPHY_CSS.items():
                    lines.append(f"  {name}-{prop}: {self.css_simple(self.chk.COMPOSITE_KEYS['typography'][sub], data[sub])};")
                continue
            if kind == "typography":
                for prop in TYPOGRAPHY_CSS.values():
                    lines.append(f"  {name}-{prop}: var({css_name(target)}-{prop});")
                continue
            if target is not None:
                css = f"var({css_name(target)})"
            elif kind in self.chk.COMPOSITE_TYPES:
                css = self.css_composite(kind, self.chk.parse_composite(kind, value))
            else:
                css = self.css_simple(kind, value)
            if css is None:
                lines.append(f"  /* {name}: CSS で 1 つの値に書けない（{kind}） */")
            else:
                lines.append(f"  {name}: {css};")
        return lines

    def kit_css(self) -> bytes:
        out = ["/* 描画キットの CSS（design-system の build-outputs.py が tokens.csv から作る。手で直さない。外を読まない） */"]
        if self.default_mode:
            out.append(f":root, [{MODE_ATTR}={css_string(self.default_mode)}] {{")
        else:
            out.append(":root {")
        out += self.css_block(self.default_mode)
        out.append("}")
        for mode in self.other_modes:
            out.append(f"[{MODE_ATTR}={css_string(mode)}] {{")
            out += self.css_block(mode)
            out.append("}")
        out += [
            ".ds-part {",
            "  display: inline-block;",
            "  box-sizing: border-box;",
            "  padding: 0.25em 0.75em;",
            "}",
            ".ds-part.ds-error {",
            "  outline: 2px solid currentColor;",
            "}",
        ]
        return ("\n".join(out) + "\n").encode("utf-8")

    def token_open(self, name: str) -> bool:
        """トークン（別名の先と、合成の型の中の別名も辿る）の種類か値が、どれかのモードで未決定か空か——描き方はその列の見た目を当てない。"""
        chk = self.chk
        for mode in [None] + self.other_modes:
            rows = {key: decided for key, _, decided in self.token_rows(mode)}
            seen: set[str] = set()
            todo = [name]
            while todo:
                current = todo.pop()
                if current in seen:
                    continue
                seen.add(current)
                cells = rows.get(current)
                if cells is None:
                    continue
                if open_cells(cells, ("種類", "値")):
                    return True
                target = chk.cell_alias(cells["種類"], cells["値"])
                if target is not None:
                    todo.append(target)
                elif cells["種類"] in chk.COMPOSITE_TYPES:
                    aliases: list[tuple[str, str]] = []
                    chk.composite_value(cells["種類"], chk.parse_composite(cells["種類"], cells["値"]), [], aliases, "")
                    todo += [t for t, _ in aliases]
        return False

    def spec_styles(self, decided: dict[str, str], kinds: dict[str, str | None], open_columns: list[str]) -> list[list[str]]:
        """部品の仕様の行の見た目。指すトークンが未決定なら、その列を `open_columns` に足して見た目を当てない。"""
        styles = []

        def usable(column: str, token: str) -> bool:
            if self.token_open(token):
                if column not in open_columns:
                    open_columns.append(column)
                return False
            return True

        for column, prop in (("文字色", "color"), ("背景色", "background-color")):
            if decided.get(column) and usable(column, decided[column]):
                styles.append([prop, f"var({css_name(decided[column])})"])
        border = decided.get("枠線")
        if border and usable("枠線", border):
            kind = kinds.get(border)
            if kind == "border":
                styles.append(["border", f"var({css_name(border)})"])
            elif kind == "color":
                styles.append(["border", f"1px solid var({css_name(border)})"])
            elif kind == "strokeStyle":
                styles.append(["border-style", f"var({css_name(border)})"])
        others = self.chk.split(decided.get(self.chk.OTHER_TOKENS))
        if not all([usable(self.chk.OTHER_TOKENS, other) for other in others]):  # 1 つでも未決定なら、その列の見た目を全部当てない
            others = []
        for other in others:
            kind = kinds.get(other)
            if kind == "shadow":
                styles.append(["box-shadow", f"var({css_name(other)})"])
            elif kind == "typography":
                for prop in TYPOGRAPHY_CSS.values():
                    styles.append([prop, f"var({css_name(other)}-{prop})"])
        return styles

    def kit_data(self) -> dict:
        chk = self.chk
        kinds = {key: decided.get("種類") for key, _, decided in self.token_rows(None)}
        components = []
        for key, raw in self.raw[chk.COMPONENTS].items():
            decided = self.rows[chk.COMPONENTS][key]
            components.append({"id": key, "name": decided.get("名前") or None})
        specs = []
        for key, raw in self.raw[chk.SPECS].items():
            decided = self.rows[chk.SPECS][key]
            open_columns = [c for c in chk.COLUMNS[chk.SPECS] if c not in decided]
            styles = self.spec_styles(decided, kinds, open_columns)
            specs.append({"component": raw["部品ID"], "variation": raw["バリエーション"], "state": raw["状態"],
                          "styles": styles, "undecided": open_columns})
        return {"components": components, "specs": specs}

    def kit_js(self) -> bytes:
        data = js_safe(json.dumps(self.kit_data(), ensure_ascii=False))
        text = KIT_JS_TEMPLATE.replace("{{DATA}}", data).replace("{{GLOBAL}}", GLOBAL).replace("{{DEFAULT_STATE}}", DEFAULT_STATE)
        return text.encode("utf-8")

    # ---- 全部

    def build(self) -> dict[str, bytes]:
        out: dict[str, bytes] = {}
        for mode, path in self.token_files():
            out[path] = json_bytes(self.dtcg(mode))
        out[KIT_CSS] = self.kit_css()
        out[KIT_JS] = self.kit_js()
        outside = sorted(out)
        out.update(self.index(outside))
        return out


def open_cells(decided: dict[str, str], columns: tuple[str, ...]) -> list[str]:
    """未決定の印のあるセル（検査の決まったセルに無い）と、空の必須の欄（検査の 3）。どちらも決まった値に見せない。"""
    return [c for c in columns if not decided.get(c)]


CHK = None  # `main` が読み込んだ検査（`families_of` が読み方を借りる）


def families_of(value) -> list[str]:
    """fontFamily の値（`,` で区切った文字列か、文字列の配列）を名前の並びに——読み方は検査の `font_families`（写さない）。"""
    return list(value) if isinstance(value, list) else CHK.font_families(value)


KIT_JS_TEMPLATE = """/* 描画キットの描き方（design-system の build-outputs.py が component-specs.csv から作る。手で直さない）。外を読まない・大域の名前は {{GLOBAL}} だけ */
(function (root) {
  "use strict";
  var DATA = {{DATA}};
  function find(name) {
    for (var i = 0; i < DATA.components.length; i++) {
      var c = DATA.components[i];
      if (c.id === name || (c.name !== null && c.name === name)) { return c; }
    }
    return null;
  }
  function failure(doc, message) {
    var el = doc.createElement("div");
    el.className = "ds-part ds-error";
    el.setAttribute("data-ds-error", message);
    el.textContent = message;
    return el;
  }
  function draw(doc, part, options) {
    var variation = options.variation, state = options.state || "{{DEFAULT_STATE}}", spec = null, i;
    for (i = 0; i < DATA.specs.length; i++) {
      var s = DATA.specs[i];
      if (s.component !== part.id) { continue; }
      if (variation === undefined || variation === null) { variation = s.variation; }
      if (s.variation === variation && s.state === state) { spec = s; break; }
    }
    if (spec === null) {
      return failure(doc, "表に無い部品の仕様: " + part.id + " " + variation + " " + state);
    }
    var el = doc.createElement("div");
    el.className = "ds-part";
    el.setAttribute("data-ds-component", part.name !== null ? part.name : part.id);
    el.setAttribute("data-ds-variation", spec.variation);
    el.setAttribute("data-ds-state", spec.state);
    if (spec.undecided.length) { el.setAttribute("data-ds-undecided", spec.undecided.join("、")); }
    for (i = 0; i < spec.styles.length; i++) { el.style.setProperty(spec.styles[i][0], spec.styles[i][1]); }
    el.textContent = options.label !== undefined && options.label !== null ? String(options.label) : (part.name !== null ? part.name : part.id);
    return el;
  }
  function render(target, name, options) {
    var doc = target.ownerDocument;
    var part = find(name);
    var el = part === null ? failure(doc, "表に無い部品: " + name) : draw(doc, part, options || {});
    target.appendChild(el);
    return el;
  }
  function components() {
    var out = [];
    for (var i = 0; i < DATA.components.length; i++) { out.push(DATA.components[i].name !== null ? DATA.components[i].name : DATA.components[i].id); }
    return out;
  }
  root.{{GLOBAL}} = { render: render, components: components };
})(typeof globalThis !== "undefined" ? globalThis : this);
"""


# ---- 置き場所

def read_marker(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise Stop(f"{path}: 印を読めない（{e}）") from None
    listed = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if not OUTSIDE.fullmatch(line):
            raise Stop(f"{path}: 印の行 {line!r} は tokens/<ファイル> か kit/<ファイル> でない——印を手で書き換えない（references/outputs.md の「印」）")
        listed.append(line)
    return listed


def plan(out_root: Path, name: str, outputs: dict[str, bytes]) -> tuple[list[str], list[str]]:
    """置き場所の決まりを見て、(前の印が並べたファイル, 生成器のディレクトリの中の作らないもの) を返す。決まりに反すれば `Stop`。"""
    for top in (PROFILE_DIR, TOKENS_DIR, KIT_DIR, f"{PROFILE_DIR}/{name}"):
        path = out_root / top
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise Stop(f"{path}: ディレクトリでない（シンボリックリンク・ファイル）——書かない")
    gen = out_root / PROFILE_DIR / name
    listed: list[str] = []
    extra: list[str] = []
    if gen.is_dir():
        marker = gen / MARKER
        entries = sorted(p.name for p in gen.iterdir())
        if not marker.is_file() or marker.is_symlink():
            if entries:
                raise Stop(f"{gen}: 印（{MARKER}）の無い同じ名前のディレクトリがある——手で書いた profile を上書きしない（名前を変えるか、手で片づける）")
        else:
            listed = read_marker(marker)
        for path in sorted(gen.rglob("*")):
            rel = path.relative_to(out_root).as_posix()
            if path.is_symlink():
                raise Stop(f"{path}: 生成器のディレクトリにシンボリックリンクがある——書かない")
            if path.is_file() and rel not in outputs:
                extra.append(rel)
            elif path.is_dir() and not any(o.startswith(rel + "/") for o in outputs):
                extra.append(rel + "/")
    for rel in outputs:
        if rel.startswith(f"{PROFILE_DIR}/{name}/"):
            continue
        path = out_root / rel
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise Stop(f"{path}: ファイルでない（シンボリックリンクなど）——書かない")
        # 大文字小文字を区別しない FS では、前に書いた `Dark` のファイルが `dark` の名前でも開く——印のファイルと同じファイルなら自分のもの
        if path.exists() and rel not in listed and not ours_by_case(out_root, rel, listed):
            raise Stop(f"{path}: 印に並んでいない同じ名前のファイルがある——上書きしない（手で書いたものなら名前を変えるか片づける）")
    for rel in listed:
        path = out_root / rel
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise Stop(f"{path}: 印が並べたものがファイルでない——消さない・書かない")
    return listed, extra


def write(out_root: Path, name: str, outputs: dict[str, bytes], listed: list[str], extra: list[str]) -> tuple[int, int]:
    marker_rel = f"{PROFILE_DIR}/{name}/{MARKER}"
    union = sorted(set(listed) | {r for r in outputs if not r.startswith(f"{PROFILE_DIR}/{name}/")})
    before = {rel: (out_root / rel).read_bytes() for rel in outputs if (out_root / rel).is_file()}
    # 途中で止まっても、次の回が自分のファイルと読めるように、印を先に（前と今の両方を並べて）書く
    first = (MARKER_HEAD + "".join(p + "\n" for p in union)).encode("utf-8")
    if before.get(marker_rel) != first:
        put(out_root / marker_rel, first)
    for rel, data in outputs.items():
        path = out_root / rel
        recase(out_root, rel, listed)
        if not (path.is_file() and path.read_bytes() == data):
            put(path, data)
    changed = sum(1 for rel, data in outputs.items() if before.get(rel) != data)
    removed = 0
    for rel in listed:
        if rel not in outputs and (out_root / rel).is_file() and not same_as_output(out_root, rel, outputs):
            (out_root / rel).unlink()
            removed += 1
    for rel in sorted(extra, key=len, reverse=True):
        path = out_root / rel.rstrip("/")
        if path.is_file():
            path.unlink()
            removed += 1
        elif path.is_dir():
            for child in sorted(path.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                child.unlink() if child.is_file() else child.rmdir()
            path.rmdir()
            removed += 1
    return changed, removed


def fold(rel: str) -> str:
    return unicodedata.normalize("NFC", rel).casefold()


def ours_by_case(out_root: Path, rel: str, listed: list[str]) -> bool:
    """`rel` で開くファイルが、印に並んだ大文字小文字だけ違う名前のファイルと同じファイルか（区別する FS では別のファイルなので False——手のファイルを守る）。"""
    for other in listed:
        if other != rel and fold(other) == fold(rel) and (out_root / other).exists():
            try:
                if os.path.samefile(out_root / other, out_root / rel):
                    return True
            except OSError:
                pass
    return False


def recase(out_root: Path, rel: str, listed: list[str]) -> None:
    """印に並んだ、大文字小文字だけ違う名前の前のファイルを先に消す——区別しない FS で名前の大文字小文字を今の名前にする（消さずに書くと前の名前のまま残る）。"""
    parent = (out_root / rel).parent
    if not parent.is_dir():
        return
    for entry in os.listdir(parent):
        old = (Path(rel).parent / entry).as_posix()
        if entry != Path(rel).name and fold(entry) == fold(Path(rel).name) and old in listed and (parent / entry).is_file():
            (parent / entry).unlink()


def same_as_output(out_root: Path, rel: str, outputs: dict[str, bytes]) -> bool:
    """前の印のファイルが、今回の生成物と同じファイルか（大文字小文字を区別しない FS で名前の大文字小文字だけが変わったとき）。"""
    for other in outputs:
        if other != rel and fold(other) == fold(rel) and (out_root / other).exists():
            try:
                return os.path.samefile(out_root / rel, out_root / other)
            except OSError:
                return False
    return False


def put(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-build-outputs")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def compare(out_root: Path, outputs: dict[str, bytes], listed: list[str], extra: list[str]) -> list[str]:
    stale = []
    for rel, data in outputs.items():
        path = out_root / rel
        if not path.is_file():
            stale.append(f"{rel}: 無い")
        elif path.read_bytes() != data:
            stale.append(f"{rel}: 今の表から作るものと違う")
    stale += [f"{rel}: 前の印が並べたが、今は作らない" for rel in listed
              if rel not in outputs and (out_root / rel).exists() and not same_as_output(out_root, rel, outputs)]
    stale += [f"{rel}: 生成器のディレクトリの中の作らないもの" for rel in extra]
    return stale


def main(argv: list[str]) -> int:
    args = list(argv)
    named = None
    check = False
    try:
        while "--spec-loop" in args:
            at = args.index("--spec-loop")
            if at + 1 >= len(args) or named is not None:
                raise ValueError("--spec-loop には spec-loop のプラグインの根を 1 つ渡す")
            named = args[at + 1]
            del args[at:at + 2]
        if "--check" in args:
            if args.count("--check") > 1:
                raise ValueError("--check は 1 つ")
            check = True
            args.remove("--check")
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
    global CHK
    try:
        chk = CHK = _load("check_design_system", HERE / "check-design-system.py")
    except (OSError, SyntaxError, ImportError) as e:
        print(f"{HERE / 'check-design-system.py'}: 検査を読み込めない（{e}）——判定していない", file=sys.stderr)
        return 2
    try:
        spec_loop = chk.find_spec_loop(named, docs)
        shown = chk.check_version(spec_loop)
        checker = chk.Checker(spec_loop, docs, None)
    except chk.Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    docs = docs.resolve()
    out_root = docs.parent
    try:
        canon = checker.versions.canon_dir(out_root)
    except checker.versions.CanonDirError as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2
    if canon != docs.name:
        print(f"{docs}: 正本のディレクトリの名前が {out_root / 'CLAUDE.md'} の行（{canon}）と違う——判定していない（リンクが正本を指さなくなる）", file=sys.stderr)
        return 2
    print(f"spec-loop {shown}（{spec_loop}）の決まりで検査してから作る")
    try:
        code = checker.check()
    except chk.Unreadable as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2
    if code == 1:
        print("検査の違反がある——作らない")
        return 1
    if checker.whole is None:
        print("デザインの表が無い——作るものが無い")
        return 1
    builder = Builder(chk, checker, docs)
    if not builder.name:
        print(f"{chk.SETTINGS} の {chk.NAME_KEY} が決まっていない——生成物の名前を決められず、作らない")
        return 1
    outputs = builder.build()
    try:
        listed, extra = plan(out_root, builder.name, outputs)
    except Stop as e:
        print(f"書かない: {e}", file=sys.stderr)
        return 5
    if check:
        stale = compare(out_root, outputs, listed, extra)
        for line in stale:
            print(f"古い: {line}")
        if stale:
            print(f"生成物が古い（{len(stale)} 件）——python3 {Path(__file__).name} {args[0]} で作り直す")
            return 3
        print(f"生成物は今の表から作るものと同じ（{len(outputs)} 個）")
        return 0
    changed, removed = write(out_root, builder.name, outputs, listed, extra)
    print(f"作った: {len(outputs)} 個（書き換えた {changed}・消した {removed}）——{out_root}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
