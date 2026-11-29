#!/usr/bin/env python3
"""デザインシステムの表（トークン・部品・部品の仕様・パターン・規則）と設定と散文を、spec-loop の重ね方で重ねた全体に当てて検査する。

usage: python3 check-design-system.py <正本のディレクトリ> [--upto <n>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/tree.md`（置き場所・設定・表の列・鍵・語彙・散文）と `references/review.md`（機械の検査と終了コード・判定役の名前・レビューの記録の列と値）と
`references/spec-loop.md`（spec-loop の版の範囲と見つけ方）である**（このプラグインの中にある）。下の定数はその写しで、
**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-check-design-system.py` が突き合わせる。**
screen-spec の語彙（項目の種類・`web-spa` の「誰が決めるか」の項目）も写しで、同じテストが screen-spec の `check-screens.py` の定数と突き合わせる
（design-system は screen-spec を読み込まない）。

- **spec-loop の決まりを写さない**——版の重ね方は spec-loop の `merge-versions.py` の `merge`（表の置き場所と鍵は `DESIGN_TABLES`）、
  Q&A の番号の形は `check-qa-csv.py`（`merge-versions.py` が読み込んだもの）、未決定の印は `check-spec-exit.py` の `find_markers` を読み込む。
- **検査の前に spec-loop を見つけ、版が対応の範囲（`SPEC_LOOP_MIN` 以上 `SPEC_LOOP_BELOW` 未満）に入るかを確かめる**——外なら何も検査せずに 4。
- **ファイルを 1 つも書かない。Q&A の番号を振らない**——違反と `起票の候補: ` の行を出すだけ（番号は spec-loop の req-loop が振る）。
- spec-loop の `design-gate.py` が子のプロセスで `<正本のディレクトリ> --spec-loop <spec-loop の根> [--upto <n>]` の形で呼ぶ。
- 標準ライブラリだけを使う。

終了コード:

- 0: 違反も未決定も必須の欄の空も無い（警告と起票の候補はあってもよい）。デザインの表が 1 つも無いときも 0
- 1: 違反がある（未決定も併せて出す）。重ね合わせが spec-loop の決まりに反するときも 1
- 3: 違反は無いが、未決定の印か必須の欄の空がある
- 2: 判定していない——引数の誤り・正本のディレクトリが無い・読めない・想定外の例外
- 4: 検査の前に止めた——spec-loop が見つからない・spec-loop の版が読めない・対応の範囲の外・spec-loop のスクリプトを読み込めない

**守ること**:

- `--upto` までの版のディレクトリのどれにも 5 つの表が無ければ、重ね合わせもせずに 0（spec-loop の `design-gate.py` と同じ見方。版が 1 つも無いときも、表と関係ない Q&A 表の誤りがあるときも 0）。
  重ねた全体に 5 つの表が残らないとき（`removed.csv` で消した）も 0
- 5 つの表は揃えて置く——どれかが無ければ違反。見出し行が決まりと違えば違反（列・順）
- 鍵の形（トークンの名前・`CMP-`・`CS-`・`PAT-`・`RUL-` と 3 桁以上の数字）と、語彙のある列（`層`・`種類`・`状態`・`区分`・`確かめ方`・`項目の種類`・`screen-spec の項目`）の値を見て、外れれば違反
- 必須の欄の空を 3 にする（空でよい列は `MAY_BE_EMPTY`）
- `根拠` の値を `、` で区切り、どれも Q&A の番号か（規則の表のほかでは）`規則ID` でなければ違反。指す Q&A が重ねた Q&A 表（共有と内部）に無ければ違反、
  回答はあるが反映した状態（`反映済み`・`暫定反映`）でない行・`removed.csv` で消した行なら警告。指す `規則ID` が規則の表に無ければ違反
- 未決定の印（spec-loop の `find_markers`）のあるセル・設定の値・散文の行を 3 にし、Q&A の番号を添えていないものを起票の候補に出す。印のあるセルは値の決まりに当てない。
  設定の `モード`・`追加の状態` が未決定なら、それに頼る値（モードの行のモード・決まった値の外の状態）も決まりに当てない
- 出力の行を割る文字（セルの値の改行）は `⏎` にして 1 行に保つ（関門が行ごとに写す）
- トークン: 別名（値の全体を `{}` で包んだ名前）の行き先が無い・別名にモードを書く・別名が循環する・別名の先と `種類` が違う・`種類` と値の形が合わない（単純な型）を違反にする
- 合成の型（`COMPOSITE_KEYS`・`strokeStyle`）: 値が JSON で読めない・型ごとの鍵が足りないか知らない鍵がある・中の値の形が違う・中の別名の行き先が無いか、そこに要る種類と違う・別名にモードを書く、を違反にする（#1619）
- 生成物に書けない名前: グループの道筋と重なるトークン（`a.b` と `a.b.c`）・描画キットの CSS の名前（`.` を `-` にしたもの）が重なるトークン（`a.b-c` と `a-b.c`）を違反にする（#1619）。
  モードの名前に `/`・`\\`・制御文字を使う・大文字小文字と Unicode の正規化だけ違うモードを並べると違反（生成器のファイルの名前になる）。
  単純な型の数（`number`・`dimension`・`duration`）が有限の数でない（桁が多すぎる）・`fontFamily` に空の名前か行を割る文字がある・合成の型のセルを JSON の文字列の別名で書く、も違反
- 検査が 0 か 3 を返したら、生成器（`build-outputs.py`）は作れる——生成器が自分で止まるのは名前が決まらないときと、置き場所の印の決まり（`references/outputs.md`）だけ
- モードの行（`<トークン>@<モード>`）: 元のトークンが無い・モードが `settings.csv` の `モード` に無いか既定（最初）のモード・元と `層` か `種類` が違うを違反にする
- 部品: `名前` の形と重なりを見る。部品の仕様: `部品ID` が無い・`文字色`・`背景色`・`枠線`・`ほかのトークン` が無いトークンを指す・`文字色`・`背景色` の `種類` が `color` でない・
  同じ部品・バリエーション・状態の行が 2 つ、を違反にする
- パターンの `使う部品`・規則の `対象`（`全体` のほか）が無い部品・パターンを指せば違反
- 規則の行の、索引の層 `規則` に出るセル（`RULE_INDEX_COLUMNS`）が改行（出力の行を割る文字）を含めば違反——前後の空白を除く前の生の値で見て、未決定の印のあるセルも見る（生成器は生のセルを索引に写す）。索引の層 `規則` の形式の版 1 は改行を含めない（`references/outputs.md` の「規則の層（#1605）」。読む側の `domain-rules.py` が止まる）
- 規則の `対象` が区切り（`、`）だけで値が無ければ違反（読む側の `domain-rules.py` は空として止まる）
- 散文（`requirements/design/` の下の `.md`）の名前が `CMP-`・`PAT-` の ID の形なら、その ID が表に在ること。行の Q&A の番号と未決定の印も見る
- 設定（`settings.csv`）: 無い・見出し行・知らない項目・同じ項目が 2 行を違反にし、`名前`・`表示名` の空を 3 にし、`名前`・`モード`・`追加の状態`・`コントラスト比の基準` の形を見る。
  `名前` を版の途中で変えれば違反（`--upto` までの版の生の `settings.csv` を比べる）
- 起票の候補（終了コードを変えない）: コントラスト比が `コントラスト比の基準` を下回る部品の仕様の行（モードごと）・基準が無いときに基準を訊く 1 件・
  （基準の項目を書いていないときだけ。数えるのは計算できた部品の仕様の行）・部品に `フォーカス`・`無効` の状態の行が無い・`キーボード操作`・`読み上げ` が空・どの部品の仕様からも参照されない `部品` の層のトークン・どのパターンからも使われない部品・
  `確かめ方` が `機械` なのに検査の名前（`MACHINE_CHECKS`）を持たない規則
- 判定役の指摘の表（作業中の版の `design-review/v<n>-findings.csv`。正本のディレクトリの隣。#1621）があれば、`振り分け` が共有か内部の Q&A 表の候補で `Q&A` が空の行を起票の候補に出し
  （起票する表と、番号をその行の `Q&A` の列に書くことを添える）、`Q&A` に番号のある行は Q&A 表に照らす（無ければ `根拠` と同じに違反・`状態` が反映した状態でなければ——未回答も——警告）。表が無ければ何も見ない。
  読めない表・見出しの違う表・列の数の違う行は警告にして飛ばす（形は `check-design-review.py` が見る）。デザインの表が無い・表の形の違反で止まったときは見ない。
  候補の行が名指す行番号は、レコードが始まる物理的な行（セルの中の改行で数えずれない）。空行は飛ばす
- spec-loop が見つからない・版が範囲の外なら、検査の前に 4 で止める（名指しした spec-loop が spec-loop でなければ、ほかを探さずに止める）
- ファイルを書かない（spec-loop を読み込むときの `__pycache__` も書かない）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **合成の型の中の値の意味**（影の色と背景の組み合わせ・文字の大きさと行の高さの釣り合い） | 判断であって一意に決まらない。形（鍵・中の値の形・別名の行き先と種類）だけを見る |
| **透過のある色（`#RGBA`・`#RRGGBBAA` で不透明でない）のコントラスト比** | 下の色が決まらないと計算できない。警告にして計算しない |
| **セルの中身の意味**（目的が合うか・読み上げの文が WCAG に合うか・規則の文が守られているか） | 判断であって一意に決まらない——判定役（`references/review.md` の「判定役」）が見る |
| **印を使わずに書いた未決定**（「あとで決める」） | 言い回しは列挙しきれない。spec-loop の `check-spec-exit.py` と同じ限界 |
| **`ほかのトークン`・`枠線` の `種類`** | 余白・角丸・影・枠線は型が 1 つに決まらない。在るかだけを見る |
| **使う側（screen-spec の項目の `部品`・UI プロファイル）が部品の `名前` を指しているか** | 使う側の検査が見る（#1606・#1612） |
| **作業中の版がリリース済みか** | spec-loop の `check-frozen.py` が正本の CI で見る |
| **本物のプラグインのキャッシュの形が変わったとき**（`installed_plugins.json` の形） | screen-spec と同じ 1 つの実測の形に合わせて読む。読めなければ見つからないとして 4 |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
# spec-loop のスクリプトを読み込むときに `__pycache__` を書かない（このスクリプトはファイルを 1 つも書かない。`-I` では環境変数が効かない）
sys.dont_write_bytecode = True
PLUGIN_ROOT = HERE.parent

# ---- `references/spec-loop.md` の写し（対応する spec-loop の版・見つけ方）
SPEC_LOOP_NAME = "spec-loop"
SPEC_LOOP_MIN = (0, 143, 0)  # この版を含む
SPEC_LOOP_BELOW = (1, 0, 0)  # この版を含まない
SPEC_LOOP_ENV = "DESIGN_SYSTEM_SPEC_LOOP"
INSTALLED = "plugins/installed_plugins.json"

# ---- `references/tree.md` の写し（置き場所・設定・表・散文）
DESIGN_DIR = "requirements/design/"
DATA_DIR = DESIGN_DIR + "data/"
SETTINGS = DESIGN_DIR + "settings.csv"
SETTINGS_COLUMNS = ["項目", "値"]
NAME_KEY, DISPLAY_KEY, MODES_KEY, STATES_KEY, CONTRAST_KEY = "名前", "表示名", "モード", "追加の状態", "コントラスト比の基準"
SETTINGS_KEYS = (NAME_KEY, DISPLAY_KEY, MODES_KEY, STATES_KEY, CONTRAST_KEY)
SETTINGS_REQUIRED = (NAME_KEY, DISPLAY_KEY)
TOKENS = DATA_DIR + "tokens.csv"
COMPONENTS = DATA_DIR + "components.csv"
SPECS = DATA_DIR + "component-specs.csv"
PATTERNS = DATA_DIR + "patterns.csv"
RULES = DATA_DIR + "rules.csv"
TABLES = (TOKENS, COMPONENTS, SPECS, PATTERNS, RULES)
COLUMNS = {
    TOKENS: ["トークン", "層", "種類", "値", "説明", "根拠"],
    COMPONENTS: ["部品ID", "名前", "表示名", "項目の種類", "目的", "使う場面", "使わない場面", "根拠"],
    SPECS: ["番号", "部品ID", "バリエーション", "状態", "文字色", "背景色", "枠線", "ほかのトークン", "キーボード操作", "読み上げ", "根拠"],
    PATTERNS: ["パターンID", "名前", "場面", "使う部品", "振る舞い", "screen-spec の項目", "根拠"],
    RULES: ["規則ID", "区分", "対象", "規則", "確かめ方", "根拠"],
}
MAY_BE_EMPTY = {
    TOKENS: set(),
    COMPONENTS: {"項目の種類", "使わない場面"},
    SPECS: {"文字色", "背景色", "枠線", "ほかのトークン", "キーボード操作", "読み上げ"},
    PATTERNS: {"screen-spec の項目"},
    RULES: set(),
}
SEGMENT = r"[a-z0-9]+(?:-[a-z0-9]+)*"
TOKEN_NAME = re.compile(rf"{SEGMENT}(?:\.{SEGMENT})*")
MODE_MARK = "@"  # 既定でないモードの値の行の鍵: `<トークン>@<モード>`
MODE_NAME = re.compile(r"[^\s@{}.,、/\\\x00-\x1f\x7f]+")  # モードの名前はファイルの名前にもなる（生成器の `<名前>.<モード>.tokens.json`。#1619）
DS_NAME = re.compile(SEGMENT)  # 設定の `名前`
COMPONENT_NAME = re.compile(r"[A-Za-z][A-Za-z0-9]*")
ID_DIGITS = 3
ID_PREFIXES = {COMPONENTS: "CMP-", SPECS: "CS-", PATTERNS: "PAT-", RULES: "RUL-"}
KEY_COLUMNS = {TOKENS: "トークン", COMPONENTS: "部品ID", SPECS: "番号", PATTERNS: "パターンID", RULES: "規則ID"}
LAYERS = ("基本", "意味", "部品")
ALIAS_LAYERS = ("意味", "部品")  # 値に別名を書くのを基本にする層
COMPONENT_LAYER = "部品"
SIMPLE_TYPES = ("color", "dimension", "fontFamily", "fontWeight", "duration", "cubicBezier", "number")
COMPOSITE_TYPES = ("strokeStyle", "border", "transition", "shadow", "gradient", "typography")
TYPES = SIMPLE_TYPES + COMPOSITE_TYPES
# 合成の型のセルは DTCG の `$value` と同じ鍵の JSON（#1619）。鍵 → 中の値の種類。中の値は単純な型のセルと同じ文字列の形か別名
COMPOSITE_KEYS = {
    "border": {"color": "color", "width": "dimension", "style": "strokeStyle"},
    "transition": {"duration": "duration", "delay": "duration", "timingFunction": "cubicBezier"},
    "shadow": {"color": "color", "offsetX": "dimension", "offsetY": "dimension", "blur": "dimension", "spread": "dimension"},
    "typography": {"fontFamily": "fontFamily", "fontSize": "dimension", "fontWeight": "fontWeight", "letterSpacing": "dimension", "lineHeight": "number"},
    "gradient": {"color": "color", "position": "number"},  # 1 つの止まりの鍵（gradient は止まりの配列）
}
COMPOSITE_OPTIONAL = {"shadow": {"inset": "boolean"}}
STROKE_STYLES = ("solid", "dashed", "dotted", "double", "groove", "ridge", "outset", "inset")
LINE_CAPS = ("round", "butt", "square")
CSS_SEP = "-"
TYPOGRAPHY_CSS = ("font-family", "font-size", "font-weight", "letter-spacing", "line-height")  # 描画キットが typography のトークンを分ける名前  # 描画キットの CSS の名前は `--<トークンの . を - にした名前>`（生成器が使う。重なれば違反）
COLOR = "color"
STATES = ("通常", "ホバー", "フォーカス", "押下", "無効", "エラー", "読み込み中", "選択")
REQUIRED_STATES = ("フォーカス", "無効")
RULE_KINDS = ("原則", "使い方", "文言", "アクセシビリティ")
HOW = ("機械", "判定役", "人")
MACHINE = "機械"
MACHINE_SEP = ":"  # `機械:<検査の名前>`
WHOLE = "全体"
SEPARATOR = "、"
RULE_INDEX_COLUMNS = ("規則ID", "規則", "区分", "対象")  # 索引の層 `規則` に出る列（`build-outputs.py` の `LAYERS`。改行を含めない——#1605）
TOKEN_COLUMNS = ("文字色", "背景色", "枠線")  # 部品の仕様のトークンを 1 つ指す列
COLOR_COLUMNS = ("文字色", "背景色")
OTHER_TOKENS = "ほかのトークン"
CONTRAST_RANGE = (1.0, 21.0)
PROSE_ID = re.compile(r"(?:CMP|PAT)-[0-9]{3,}")

# ---- `references/review.md` の写し（機械の検査の名前。`確かめ方` の `機械:<検査の名前>` が結ぶ）
MACHINE_CHECKS = ("コントラスト比", "状態の行", "キーボード操作", "読み上げ")

# ---- screen-spec の写し（design-system は screen-spec を読み込まない。このリポジトリのテストが突き合わせる）
ITEM_KINDS = ("表示", "入力", "ボタン", "一覧", "一覧の列")  # screen-spec の `check-screens.py` の `ITEM_KINDS`
SCREEN_SPEC_ITEMS = ("パス", "種類", "ディープリンク・別タブ", "戻る・進む・再読み込み", "ダイアログの実体", "一覧の送り方",
                     "ファイル出力・印刷", "認証と権限の外れ", "アプリの外枠", "対象デバイスと画面幅")  # `web-spa` の「誰が決めるか」の項目

# ---- 値の形（単純な型）
HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
NUMBER = r"-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
BEZIER_NUMBER = NUMBER + r"(?:[eE][+-]?[0-9]+)?"  # cubicBezier のセルの数は JSON の数と同じく指数を書いてよい（`1e-3`。有限かは bezier_ok が見る）
VALUE_SHAPES = {
    "color": HEX,
    "dimension": re.compile(rf"{NUMBER}(?:px|rem)"),
    "duration": re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:ms|s)"),
    "number": re.compile(NUMBER),
}
FONT_WEIGHTS = ("thin", "hairline", "extra-light", "ultra-light", "light", "normal", "regular", "book", "medium", "semi-bold",
                "demi-bold", "bold", "extra-bold", "ultra-bold", "black", "heavy", "extra-black", "ultra-black")
ALIAS = re.compile(r"\{([^{}]*)\}")
LINE_BREAK = re.compile(r"\r\n|[\r\n\u2028\u2029\x0b\x0c\x1c\x1d\x1e\x85]")  # 出力の行を割る文字（str.splitlines が割るもの）

# ---- `references/review.md` の「判定役」と「レビューの記録」の写し（#1621。`check-design-review.py` はここを読み込む——写さない）
REVIEW_DIR = "design-review"  # ガイドのリポジトリの根（正本のディレクトリの隣）
RUN_COLUMNS = ["回", "日付", "機械の検査", "判定役"]
FINDINGS_COLUMNS = ["回", "判定役", "確かめたか", "振り分け", "指摘", "根拠", "案", "Q&A"]
JUDGES = ("state-checker", "accessibility-checker", "rule-checker")
CONFIRMED, UNCONFIRMED = "確かめた", "確かめられない"
SHARED_CANDIDATE, INTERNAL_CANDIDATE, REJECT, NO_TRIAGE = "共有の Q&A 表の候補", "内部の Q&A 表の候補", "退ける", "-"
TRIAGES = (SHARED_CANDIDATE, INTERNAL_CANDIDATE, REJECT, NO_TRIAGE)
CANDIDATES = (SHARED_CANDIDATE, INTERNAL_CANDIDATE)
CHECK_CODES = ("0", "1", "2", "3", "4")  # 実行の記録の `機械の検査`
QA_TABLES = {SHARED_CANDIDATE: "共有の Q&A 表（shared/qa.csv）", INTERNAL_CANDIDATE: "内部の Q&A 表（spec/qa-dev.csv）"}


def csv_records(text: str) -> list[tuple[int, list[str]]]:
    """CSV のレコードを (レコードが始まる物理的な行, セル) で返す（セルの中の改行で行番号がずれないように）。
    どのセルも空白だけの行（空行）は飛ばす（spec-loop の `merge-versions.py` と同じ）。読めなければ `csv.Error`。"""
    reader = csv.reader(io.StringIO(text, newline=""))
    out = []
    start = 1
    for row in reader:
        if any(cell.strip() for cell in row):
            out.append((start, row))
        start = reader.line_num + 1
    return out


def review_paths(docs: Path, version: int) -> tuple[Path, Path]:
    """作業中の版 `version` のレビューの記録（実行の記録・指摘の表）。置き場所は正本のディレクトリの隣の `design-review/`。"""
    root = docs.resolve().parent / REVIEW_DIR
    return root / f"v{version}.csv", root / f"v{version}-findings.csv"


class Stop(Exception):
    """検査の前に止める（4）。"""


class Unreadable(Exception):
    """判定していない（2）。"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_version(text: object) -> tuple[int, int, int] | None:
    if not isinstance(text, str):
        return None
    match = re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", text)
    return tuple(int(part) for part in match.groups()) if match else None


def manifest(root: Path) -> dict | None:
    try:
        data = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def is_spec_loop(root: Path) -> bool:
    data = manifest(root)
    return data is not None and data.get("name") == SPEC_LOOP_NAME


def installed_spec_loop(docs: Path) -> Path | None:
    """プラグインのキャッシュの形（`<config>/plugins/cache/<マーケットプレイス>/design-system/<版>/`）のとき、
    `installed_plugins.json` が名指しする同じマーケットプレイスの spec-loop を返す。形が違う・読めない・1 つに決まらなければ None。"""
    if PLUGIN_ROOT.parent.name != "design-system":
        return None
    market = PLUGIN_ROOT.parent.parent.name
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        data = json.loads((config / INSTALLED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    plugins = data.get("plugins") if isinstance(data, dict) else None
    entries = plugins.get(f"{SPEC_LOOP_NAME}@{market}") if isinstance(plugins, dict) else None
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


def find_spec_loop(named: str | None, docs: Path) -> Path:
    """`references/spec-loop.md` の「spec-loop の見つけ方」の順に探す。名指しされたものが spec-loop でなければ、ほかを探さずに止める。"""
    for source, value in (("--spec-loop", named), (SPEC_LOOP_ENV, os.environ.get(SPEC_LOOP_ENV) or None)):
        if value is not None:
            root = Path(value)
            if not is_spec_loop(root):
                raise Stop(f"{source} が指す {root} は spec-loop のプラグインの根でない（.claude-plugin/plugin.json の name が spec-loop でない・読めない）")
            return root
    sibling = PLUGIN_ROOT.parent / SPEC_LOOP_NAME
    if is_spec_loop(sibling):
        return sibling
    cached = installed_spec_loop(docs)
    if cached is not None and is_spec_loop(cached):
        return cached
    raise Stop(f"spec-loop が見つからない——--spec-loop <spec-loop のプラグインの根> か環境変数 {SPEC_LOOP_ENV} で渡す")


def check_version(root: Path) -> str:
    version = parse_version((manifest(root) or {}).get("version"))
    if version is None:
        raise Stop(f"{root}: spec-loop の版が読めない（.claude-plugin/plugin.json の version）")
    shown = ".".join(map(str, version))
    if not (SPEC_LOOP_MIN <= version < SPEC_LOOP_BELOW):
        raise Stop(f"spec-loop の版 {shown}（{root}）は対応の範囲の外——"
                   f"{'.'.join(map(str, SPEC_LOOP_MIN))} 以上 {'.'.join(map(str, SPEC_LOOP_BELOW))} 未満（references/spec-loop.md）")
    return shown


# ---- コントラスト比（WCAG 2 の相対輝度。sRGB の閾値は 0.04045）

def hex_rgba(value: str) -> tuple[int, int, int, int] | None:
    """`#RGB`・`#RGBA`・`#RRGGBB`・`#RRGGBBAA` を (R, G, B, A)。形が違えば None。"""
    if not HEX.fullmatch(value):
        return None
    digits = value[1:]
    if len(digits) in (3, 4):
        digits = "".join(c * 2 for c in digits)
    if len(digits) == 6:
        digits += "ff"
    return tuple(int(digits[i:i + 2], 16) for i in range(0, 8, 2))


def luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_composite(kind: str, value: str):
    """合成の型のセルを読む——`strokeStyle` は決まった文字列をそのまま書いてよく、ほかは JSON。読めなければ `ValueError`。"""
    if kind == "strokeStyle" and value in STROKE_STYLES:
        return value
    return json.loads(value)


def cell_alias(kind: str | None, value: str) -> str | None:
    """セルの値が別名なら行き先。合成の型のセルは、JSON として読めれば別名でない（`{"color": …}` も `{}` で包んだ形なので）。"""
    match = ALIAS.fullmatch(value)
    if match is None:
        return None
    if kind in COMPOSITE_TYPES:
        try:
            parse_composite(kind, value)
        except ValueError:
            return match.group(1)
        return None
    return match.group(1)


def simple_ok(kind: str, value: str) -> bool:
    """単純な型のセルの値の形（`references/tree.md` の「トークン」の表）。"""
    if kind in VALUE_SHAPES:
        if VALUE_SHAPES[kind].fullmatch(value) is None:
            return False
        if kind == "color":
            return True
        return math.isfinite(float(re.sub(r"[a-z]+$", "", value)))  # 桁の多すぎる数（`9` を 400 個）は DTCG・CSS に書けない
    if kind == "fontWeight":
        return value in FONT_WEIGHTS or (re.fullmatch(r"[0-9]+", value) is not None and 1 <= int(value) <= 1000)
    if kind == "cubicBezier":
        parts = [p.strip() for p in value.strip()[1:-1].split(",")] if value.strip().startswith("[") and value.strip().endswith("]") else []
        if not parts or not all(re.fullmatch(BEZIER_NUMBER, p) for p in parts):  # `nan`・`inf`・`0.5_8` は数の形でない（float は受ける）
            return False
        return bezier_ok([float(p) for p in parts])
    if kind == "fontFamily":
        return families_ok(value)
    return True


def font_families(value: str) -> list[str]:
    """fontFamily のセル（`,` で区切った名前。名前を `"`・`'` で囲んでよい）を名前の並びに。生成器（`build-outputs.py`）も読み込む。"""
    names, current, quote = [], "", None
    for ch in value:
        if quote:
            if ch == quote:
                quote = None
            else:
                current += ch
        elif ch in "\"'" and not current.strip():
            quote, current = ch, ""
        elif ch == ",":
            names.append(current.strip())
            current = ""
        else:
            current += ch
    names.append(current.strip())
    return names


def families_ok(value) -> bool:
    """名前が 1 つ以上あり、どれも空でなく、行を割る文字・制御文字を含まない（CSS の文字列と DTCG に書ける）。"""
    names = font_families(value) if isinstance(value, str) else value
    return (isinstance(names, list) and bool(names)
            and all(isinstance(n, str) and n.strip() and not re.search(r"[\x00-\x1f\x7f\u2028\u2029\x85]", n) for n in names))


def bezier_ok(numbers: object) -> bool:
    return (isinstance(numbers, list) and len(numbers) == 4 and all(is_number(n) for n in numbers)
            and 0 <= numbers[0] <= 1 and 0 <= numbers[2] <= 1)


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and value not in (float("inf"), float("-inf"))


def sub_value(kind: str, value: object, problems: list[str], aliases: list[tuple[str, str]], where: str) -> None:
    """合成の型の中の 1 つの値。文字列の別名（`{…}`）は `aliases` に (行き先, 要る種類) で足し、行き先は呼ぶ側が見る。"""
    if isinstance(value, str) and ALIAS.fullmatch(value):
        aliases.append((ALIAS.fullmatch(value).group(1), kind))
        return
    ok = True
    if kind in ("color", "dimension", "duration"):
        ok = isinstance(value, str) and simple_ok(kind, value)
    elif kind == "number":
        ok = is_number(value)  # JSON の数（`json.loads` は桁の多すぎる小数を inf にする——is_number が落とす）
    elif kind == "fontWeight":
        ok = (isinstance(value, str) and value in FONT_WEIGHTS) or (isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 1000)
    elif kind == "fontFamily":
        ok = families_ok(value)
    elif kind == "cubicBezier":
        ok = bezier_ok(value)
    elif kind == "boolean":
        ok = isinstance(value, bool)
    elif kind == "strokeStyle":
        composite_value("strokeStyle", value, problems, aliases, where)
        return
    if not ok:
        problems.append(f"{where}: {json.dumps(value, ensure_ascii=False)} は種類 {kind} の形でない")


def keyed(kind: str, data: object, problems: list[str], aliases: list[tuple[str, str]], where: str) -> None:
    keys, optional = COMPOSITE_KEYS[kind], COMPOSITE_OPTIONAL.get(kind, {})
    if not isinstance(data, dict):
        problems.append(f"{where}: 種類 {kind} は鍵 {'・'.join(keys)} の JSON の物で書く")
        return
    missing = [k for k in keys if k not in data]
    extra = [k for k in data if k not in keys and k not in optional]
    if missing or extra:
        problems.append(f"{where}: 種類 {kind} の鍵は {'・'.join(keys)}{'（任意: ' + '・'.join(optional) + '）' if optional else ''}"
                        f"（足りない: {'・'.join(missing) or 'なし'}、知らない: {'・'.join(extra) or 'なし'}）")
    for key, sub in {**keys, **optional}.items():
        if key in data:
            sub_value(sub, data[key], problems, aliases, f"{where}.{key}")
    if kind == "gradient" and is_number(data.get("position")) and not 0 <= data["position"] <= 1:
        problems.append(f"{where}.position: 0 以上 1 以下にする")


def composite_value(kind: str, data: object, problems: list[str], aliases: list[tuple[str, str]], where: str) -> None:
    """合成の型の値（JSON を読んだもの）の形。`references/tree.md` の「合成の型」の写し。"""
    if isinstance(data, str) and ALIAS.fullmatch(data):
        aliases.append((ALIAS.fullmatch(data).group(1), kind))
        return
    if kind == "strokeStyle":
        if isinstance(data, str):
            if data not in STROKE_STYLES:
                problems.append(f"{where}: strokeStyle の文字列は {'・'.join(STROKE_STYLES)} のどれか")
            return
        if not isinstance(data, dict) or set(data) != {"dashArray", "lineCap"}:
            problems.append(f"{where}: strokeStyle は {'・'.join(STROKE_STYLES)} のどれかか、鍵 dashArray・lineCap の物で書く")
            return
        if not isinstance(data["dashArray"], list) or not data["dashArray"]:
            problems.append(f"{where}.dashArray: dimension の配列（空でない）にする")
        else:
            for i, item in enumerate(data["dashArray"]):
                sub_value("dimension", item, problems, aliases, f"{where}.dashArray[{i}]")
        if data["lineCap"] not in LINE_CAPS:
            problems.append(f"{where}.lineCap: {'・'.join(LINE_CAPS)} のどれか")
        return
    if kind in ("shadow", "gradient"):
        if kind == "gradient" and not isinstance(data, list):
            problems.append(f"{where}: gradient は止まり（鍵 color・position の物）の配列で書く")
            return
        items = data if isinstance(data, list) else [data]
        if not items:
            problems.append(f"{where}: 空の配列にしない")
        for i, item in enumerate(items):
            keyed(kind, item, problems, aliases, f"{where}[{i}]" if isinstance(data, list) else where)
        return
    keyed(kind, data, problems, aliases, where)


class Report:
    def __init__(self) -> None:
        self.violations: list[str] = []
        self.undecided: list[str] = []
        self.empty: list[str] = []
        self.warnings: list[str] = []
        self.candidates: list[str] = []

    def lines(self) -> list[str]:
        out = [f"違反: {m}" for m in self.violations]
        out += [f"必須の欄が空: {m}" for m in self.empty]
        out += [f"未決定: {m}" for m in self.undecided]
        out += [f"警告: {m}" for m in self.warnings]
        out += [f"起票の候補: {m}" for m in self.candidates]
        out.append(f"違反 {len(self.violations)} 件・必須の欄が空 {len(self.empty)} 件・未決定 {len(self.undecided)} 件・"
                   f"警告 {len(self.warnings)} 件・起票の候補 {len(self.candidates)} 件")
        # セルの値の改行で 1 つの行が割れると、関門（design-gate.py）が写した 2 行目から先が候補として読まれない
        return [LINE_BREAK.sub(" ⏎ ", line) for line in out]

    def code(self) -> int:
        if self.violations:
            return 1
        return 3 if self.undecided or self.empty else 0


def split(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(SEPARATOR) if part.strip()]


class Checker:
    def __init__(self, spec_loop: Path, docs: Path, upto: int | None) -> None:
        scripts = spec_loop / "scripts"
        try:
            self.versions = _load("merge_versions", scripts / "merge-versions.py")
            self.spec_exit = _load("check_spec_exit", scripts / "check-spec-exit.py")
        except (OSError, SyntaxError, ImportError) as e:
            raise Stop(f"{scripts}: spec-loop のスクリプトを読み込めない（{e}）") from None
        self.qa = self.versions.qa
        # 番号の形は spec-loop の `check-qa-csv.py` の `NUMBER`・`INTERNAL_NUMBER`（名前の付いたグループは 2 つを並べると重なるので外す）
        shapes = "|".join(re.sub(r"\(\?P<[^>]+>", "(?:", p.pattern) for p in (self.qa.NUMBER, self.qa.INTERNAL_NUMBER))
        self.qa_shape = re.compile(rf"(?:{shapes})")
        self.qa_number = re.compile(rf"(?<![A-Za-z0-9-])(?:{shapes})(?![0-9])")
        self.docs = docs
        self.upto = upto
        self.report = Report()
        self.all_qa: dict[str, dict[str, str]] = {}
        self.removed: set[str] = set()
        # 検査した全体（生成器 `build-outputs.py` が読む。表が無い・重ね合わせが決まりに反するなら None のまま）
        self.whole = None
        self.version_list: list = []
        self.settings: dict = {}
        self.rows: dict = {}

    # ---- 読む

    def merged(self):
        try:
            problems, versions, whole, _ = self.versions.merge(self.docs, self.upto)
        except self.versions.Unreadable as e:
            raise Unreadable(str(e)) from None
        return problems, versions, whole

    @staticmethod
    def decode(path: str, data: bytes) -> str:
        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise Unreadable(f"{path}: UTF-8 で読めない") from None

    @staticmethod
    def csv_rows(path: str, text: str) -> list[list[str]]:
        try:
            return list(csv.reader(io.StringIO(text, newline="")))
        except csv.Error as e:
            raise Unreadable(f"{path}: CSV として読めない（{e}）") from None

    def removed_qa(self, versions) -> set[str]:
        removed: set[str] = set()
        for _, root in versions[:self.upto]:
            path = root / self.versions.REMOVED
            if path.is_file():
                for _, kind, target in self.versions.read_removed(path, []):
                    if kind == self.versions.KIND_QA:
                        removed.add(target)
        return removed

    # ---- 1 つのセル

    def marked(self, where: str, value: str) -> bool:
        """未決定の印があれば数えて True（Q&A の番号を添えていなければ起票の候補にも出す）。"""
        hits = self.spec_exit.find_markers(value)
        if not hits:
            return False
        for _, marker in hits:
            self.report.undecided.append(f"{where}: 未決定の印 {marker!r}")
        if not self.qa_number.search(value):
            self.report.candidates.append(f"{where}: {value.strip()}")
        return True

    def reference(self, where: str, number: str) -> None:
        row = self.all_qa.get(number)
        if row is None:
            if number in self.removed:
                self.report.warnings.append(f"{where}: removed.csv で消した Q&A {number} を指す（反映を確かめる）")
            else:
                self.report.violations.append(f"{where}: Q&A {number} が Q&A 表に無い")
        elif row.get("回答") != self.qa.NO_ANSWER and row.get("状態") not in self.qa.REFLECTED:
            self.report.warnings.append(f"{where}: Q&A {number} は回答があるが反映していない（状態 {row.get('状態')}。反映を確かめる）")

    def references(self, where: str, value: str) -> None:
        for match in self.qa_number.finditer(value):
            self.reference(where, match.group(0))

    def cells(self, path: str, key: str, row: dict[str, str]) -> dict[str, str]:
        """印の無いセルの値（前後の空白を除く）。印のあるセルは値の決まりに当てないので入れない。空の必須の欄は数える。"""
        decided = {}
        for name in COLUMNS[path]:
            value = row[name]
            where = f"{path} {key} {name}"
            if self.marked(where, value):
                self.references(where, value)  # 印に添えた Q&A の番号も Q&A 表に在ること
                continue
            decided[name] = value.strip()
            if not decided[name] and name not in MAY_BE_EMPTY[path]:
                self.report.empty.append(where)
        return decided

    def one_of(self, where: str, value: str | None, allowed: tuple[str, ...], what: str) -> bool:
        if not value:
            return False
        if value not in allowed:
            self.report.violations.append(f"{where}: {what} {value!r} は決まった値（{'・'.join(allowed)}）でない")
            return False
        return True

    def basis(self, path: str, key: str, value: str | None, rules: set[str]) -> None:
        """`根拠` の値——Q&A の番号か（規則の表のほかでは）規則ID を `、` で区切る。"""
        if not value:
            return
        where = f"{path} {key} 根拠"
        for part in split(value):
            if self.qa_shape.fullmatch(part):
                self.reference(where, part)
            elif path != RULES and re.fullmatch(rf"{ID_PREFIXES[RULES]}[0-9]{{{ID_DIGITS},}}", part):
                if part not in rules:
                    self.report.violations.append(f"{where}: 規則ID {part} が {RULES} に無い")
            else:
                allowed = "Q&A の番号" if path == RULES else "Q&A の番号か規則ID"
                self.report.violations.append(f"{where}: {part!r} は{allowed}でない")

    # ---- 全体

    def placed(self) -> bool:
        """`--upto` までの版のディレクトリのどれかに 5 つの表のどれかがあるか（spec-loop の `design-gate.py` と同じ見方。版の名前は git の index の綴りで読む）。"""
        try:
            found = self.versions.tracked(self.docs)
            index = None if found is None else found[0].get((), set())
            roots = [root for _, root in self.versions.find_versions(self.docs, [], index)[:self.upto]]
        except self.versions.Unreadable as e:
            raise Unreadable(str(e)) from None
        return any((root / table).is_file() for root in roots for table in TABLES)

    def check(self) -> int:
        if not self.placed():
            print(f"デザインの表が無い（{DATA_DIR} に 5 つの表のどれも無い）——検査するものが無い")
            return 0
        problems, versions, whole = self.merged()
        if problems:
            for problem in problems:
                self.report.violations.append(f"版の重ね合わせ: {problem}")
            return self.finish()
        if not any(path in whole.headers for path in TABLES):
            print(f"デザインの表が無い（{DATA_DIR} に 5 つの表のどれも無い）——検査するものが無い")
            return 0
        for path in TABLES:
            if path not in whole.headers:
                self.report.violations.append(f"{path}: 表が無い（5 つの表は揃えて置く。行が無くても見出し行は置く）")
            elif whole.headers[path] != COLUMNS[path]:
                self.report.violations.append(f"{path}:1: 見出し行が決まり（{','.join(COLUMNS[path])}）と違う: {','.join(whole.headers[path])}")
        if self.report.violations:
            return self.finish()

        self.all_qa = {**whole.qa, **whole.internal}
        self.removed = self.removed_qa(versions)
        settings = self.check_settings(whole, versions)
        rows = {path: {k: self.cells(path, k, row) for k, row in whole.tables[path].items()} for path in TABLES}
        rule_ids = set(whole.tables[RULES])
        for path in TABLES:
            for key, decided in rows[path].items():
                self.check_key(path, key, settings)
                self.basis(path, key, decided.get("根拠"), rule_ids)
        self.whole, self.version_list, self.settings, self.rows = whole, versions, settings, rows
        tokens = self.check_tokens(rows[TOKENS], whole.tables[TOKENS], settings)
        self.check_components(rows[COMPONENTS])
        self.check_specs(rows[SPECS], whole.tables[COMPONENTS], tokens, settings)
        self.check_patterns(rows[PATTERNS], whole.tables[COMPONENTS])
        self.check_rules(rows[RULES], whole.tables[COMPONENTS], whole.tables[PATTERNS], whole.tables[RULES])
        self.check_contrast(rows[SPECS], tokens, settings)
        self.check_unused(rows, whole)
        self.check_prose(whole)
        self.check_findings(versions)
        return self.finish()

    def check_key(self, path: str, key: str, settings: dict) -> None:
        where = f"{path} {key}"
        if path == TOKENS:
            base, mark, mode = key.partition(MODE_MARK)
            if not TOKEN_NAME.fullmatch(base) or (mark and not MODE_NAME.fullmatch(mode)):
                self.report.violations.append(f"{where}: トークンの名前は英小文字・数字・- の語を . で区切る（既定でないモードの値は <トークン>@<モード>）")
        elif not re.fullmatch(rf"{re.escape(ID_PREFIXES[path])}[0-9]{{{ID_DIGITS},}}", key):
            self.report.violations.append(f"{where}: {KEY_COLUMNS[path]} は {ID_PREFIXES[path]} と {ID_DIGITS} 桁以上の数字")

    # ---- 設定

    def check_settings(self, whole, versions) -> dict:
        """設定の値（`名前`・`表示名`・`modes`（宣言の順）・`states`（足した状態）・`contrast`（基準。無ければ None））。"""
        # `*_open`: 設定の値が未決定（印）——それに頼る行の値の決まりを当てない。`contrast_given`: 項目を書いた（未決定・形の違反でも）
        out: dict = {"modes": [], "states": [], "contrast": None, "modes_open": False, "states_open": False, "contrast_given": False}
        if SETTINGS not in whole.files:
            self.report.violations.append(f"{SETTINGS}: 設定が無い（名前・表示名を書く。init が置く）")
            return out
        rows = self.csv_rows(SETTINGS, self.decode(SETTINGS, whole.files[SETTINGS]))
        if not rows or rows[0] != SETTINGS_COLUMNS:
            self.report.violations.append(f"{SETTINGS}:1: 見出し行が決まり（{','.join(SETTINGS_COLUMNS)}）と違う")
            return out
        values: dict[str, str] = {}
        for number, row in enumerate(rows[1:], start=2):
            if not any(cell.strip() for cell in row):
                continue
            where = f"{SETTINGS}:{number}"
            if len(row) != len(SETTINGS_COLUMNS):
                self.report.violations.append(f"{where}: 列の数が {len(row)}（見出しは {len(SETTINGS_COLUMNS)}）")
                continue
            item, value = row[0].strip(), row[1]
            if item not in SETTINGS_KEYS:
                self.report.violations.append(f"{where}: 知らない項目 {item!r}（項目は {'・'.join(SETTINGS_KEYS)}）")
                continue
            if item in values:
                self.report.violations.append(f"{where}: 項目 {item} が 2 行ある")
                continue
            values[item] = value
        decided: dict[str, str] = {}
        for item, value in values.items():
            if self.marked(f"{SETTINGS} {item}", value):
                self.references(f"{SETTINGS} {item}", value)
            else:
                decided[item] = value.strip()
        out["modes_open"] = MODES_KEY in values and MODES_KEY not in decided
        out["states_open"] = STATES_KEY in values and STATES_KEY not in decided
        # 項目を書いたと読むのは、値が空でないか未決定の印のとき——空の値は基準が無いのと同じ（V2-R3）
        out["contrast_given"] = CONTRAST_KEY in values and (CONTRAST_KEY not in decided or bool(decided[CONTRAST_KEY]))
        for item in SETTINGS_REQUIRED:
            if item not in values or (item in decided and not decided[item]):
                self.report.empty.append(f"{SETTINGS} {item}")
        name = decided.get(NAME_KEY)
        if name and not DS_NAME.fullmatch(name):
            self.report.violations.append(f"{SETTINGS} {NAME_KEY}: {name!r} は英小文字・数字・- の名前でない")
        out[NAME_KEY] = name
        modes = split(decided.get(MODES_KEY))
        bad = [m for m in modes if not MODE_NAME.fullmatch(m)]
        if bad:
            self.report.violations.append(f"{SETTINGS} {MODES_KEY}: モードの名前に空白・@・{{}}・.・/・\\ を使わない（{'・'.join(bad)}）")
        if len(set(modes)) != len(modes):
            self.report.violations.append(f"{SETTINGS} {MODES_KEY}: 同じモードが 2 つある")
        elif len({unicodedata.normalize("NFC", m).casefold() for m in modes}) != len(modes):
            # 大文字小文字を区別しない FS（macOS・Windows の既定）では、生成器のモードごとのファイルが同じファイルになる（#1619）
            self.report.violations.append(f"{SETTINGS} {MODES_KEY}: 大文字小文字・Unicode の正規化だけ違うモードがある（{'・'.join(modes)}）")
        out["modes"] = modes
        states = split(decided.get(STATES_KEY))
        fixed = [s for s in states if s in STATES]
        if fixed:
            self.report.violations.append(f"{SETTINGS} {STATES_KEY}: 決まった状態（{'・'.join(fixed)}）は足さない")
        if len(set(states)) != len(states):
            self.report.violations.append(f"{SETTINGS} {STATES_KEY}: 同じ状態が 2 つある")
        out["states"] = [s for s in states if s not in STATES]
        threshold = decided.get(CONTRAST_KEY)
        if threshold:
            try:
                number = float(threshold)
            except ValueError:
                number = None
            if number is None or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", threshold) or not (CONTRAST_RANGE[0] <= number <= CONTRAST_RANGE[1]):
                self.report.violations.append(f"{SETTINGS} {CONTRAST_KEY}: {threshold!r} は {CONTRAST_RANGE[0]:g} 以上 {CONTRAST_RANGE[1]:g} 以下の数でない")
            else:
                out["contrast"] = number
        self.check_name_kept(versions)
        return out

    def check_name_kept(self, versions) -> None:
        """`名前` は最初の版で決め、変えない——`--upto` までの版の生の `settings.csv` を比べる。"""
        first = None
        for number, root in versions[:self.upto]:
            path = root / SETTINGS
            if not path.is_file():
                continue
            try:
                data = path.read_bytes()
            except OSError as e:
                raise Unreadable(f"{path}: 読めない（{e.strerror}）") from None
            rows = self.csv_rows(str(path), self.decode(str(path), data))
            name = next((row[1].strip() for row in rows[1:] if len(row) == 2 and row[0].strip() == NAME_KEY), None)
            if not name or self.spec_exit.find_markers(name):
                continue
            if first is None:
                first = (number, name)
            elif name != first[1]:
                self.report.violations.append(f"v{number}/{SETTINGS} {NAME_KEY}: v{first[0]} の {first[1]!r} から {name!r} に変えた（名前は最初の版で決め、変えない）")

    # ---- トークン

    def check_tokens(self, decided: dict[str, dict[str, str]], raw: dict[str, dict[str, str]], settings: dict) -> dict:
        """トークンの名前 → 決まったセル（モードの行も含む）。別名・値の形・モードの行を見る。"""
        modes = settings["modes"]
        for key, cells in decided.items():
            where = f"{TOKENS} {key}"
            base, mark, mode = key.partition(MODE_MARK)
            self.one_of(f"{where} 層", cells.get("層"), LAYERS, "層")
            self.one_of(f"{where} 種類", cells.get("種類"), TYPES, "種類")
            if mark:
                if base not in raw:
                    self.report.violations.append(f"{where}: モードの値の元のトークン {base} が無い")
                if mode not in modes[1:] and not settings["modes_open"]:
                    shown = f"既定は {modes[0]}、ほかは {'・'.join(modes[1:]) or 'なし'}" if modes else "モードを宣言していない"
                    self.report.violations.append(f"{where}: モード {mode!r} は {SETTINGS} の {MODES_KEY} の既定でないモードでない（{shown}）")
                original = decided.get(base, {})
                for column in ("層", "種類"):
                    if cells.get(column) and original.get(column) and cells[column] != original[column]:
                        self.report.violations.append(f"{where}: {column} が元のトークン {base} と違う（{original[column]} と {cells[column]}）")
            value = cells.get("値")
            if value is None:
                continue
            target = cell_alias(cells.get("種類"), value)
            if target is not None:
                self.check_alias(where, cells, target, decided, raw)
            elif cells.get("種類") in COMPOSITE_TYPES:
                self.check_composite(where, cells["種類"], value, decided, raw)
            elif "{" in value or "}" in value:
                self.report.violations.append(f"{where} 値: 別名は値の全体を {{}} で包む（{value!r}）")
            else:
                self.check_value(where, cells.get("種類"), value)
                if cells.get("層") in ALIAS_LAYERS:
                    self.report.warnings.append(f"{where}: 層 {cells['層']} の値は別名（{{…}}）を書くのを基本にする")
        self.check_cycles(decided, modes)
        self.check_writable(raw)
        return decided

    def check_writable(self, raw: dict[str, dict[str, str]]) -> None:
        """生成物に書けない名前——グループの道筋と重なるトークン（DTCG ではトークンは子を持てない）と、描画キットの CSS の名前が重なるトークン（#1619）。"""
        names = sorted(k for k in raw if MODE_MARK not in k and TOKEN_NAME.fullmatch(k))
        known = set(names)
        for name in names:
            parts = name.split(".")
            for depth in range(1, len(parts)):
                prefix = ".".join(parts[:depth])
                if prefix in known:
                    self.report.violations.append(f"{TOKENS} {prefix}: トークン {name} のグループの道筋と重なる（DTCG ではトークンは子を持てない——名前を変える）")
        by_css: dict[str, list[str]] = {}
        for name in names:
            by_css.setdefault(name.replace(".", CSS_SEP), []).append(name)
            if (raw[name].get("種類") or "").strip() == "typography":  # typography は項目ごとの名前（`--<名前>-font-size` など）にする
                for prop in TYPOGRAPHY_CSS:
                    by_css.setdefault(name.replace(".", CSS_SEP) + CSS_SEP + prop, []).append(f"{name}（{prop}）")
        for css, same in by_css.items():
            if len(same) > 1:
                self.report.violations.append(f"{TOKENS}: {'・'.join(same)} は描画キットの CSS の名前 --{css} が重なる（名前を変える）")

    def check_composite(self, where: str, kind: str, value: str, decided, raw) -> None:
        """合成の型のセル——DTCG の `$value` と同じ鍵の JSON（`references/tree.md` の「合成の型」）。中の値は単純な型の形か別名。"""
        try:
            data = parse_composite(kind, value)
        except ValueError:
            self.report.violations.append(f"{where} 値: 種類 {kind} の値は JSON で書く（references/tree.md の「合成の型」）: {value!r}")
            return
        if isinstance(data, str) and ALIAS.fullmatch(data):
            self.report.violations.append(f"{where} 値: 別名はセルの全体を {{}} で包んで書く（JSON の文字列 {value!r} にしない——循環の検査が辿れない）")
            return
        problems: list[str] = []
        aliases: list[tuple[str, str]] = []
        composite_value(kind, data, problems, aliases, "値")
        for problem in problems:
            self.report.violations.append(f"{where} {problem}")
        for target, sub in aliases:
            if MODE_MARK in target:
                self.report.violations.append(f"{where} 値: 別名にモードを書かない（{{{target}}}）")
            elif target not in raw:
                self.report.violations.append(f"{where} 値: 別名の行き先 {target} が {TOKENS} に無い")
            else:
                other = decided.get(target, {}).get("種類")
                if other and other != sub:
                    self.report.violations.append(f"{where} 値: 別名の行き先 {target} の種類 {other} が、そこに要る種類 {sub} と違う")

    @staticmethod
    def alias(value: str) -> str | None:
        match = ALIAS.fullmatch(value)
        return match.group(1) if match else None

    def check_alias(self, where: str, cells: dict[str, str], target: str, decided, raw) -> None:
        if MODE_MARK in target:
            self.report.violations.append(f"{where} 値: 別名にモードを書かない（{{{target}}}——モードは行の鍵で書く）")
            return
        if target not in raw:
            self.report.violations.append(f"{where} 値: 別名の行き先 {target} が {TOKENS} に無い")
            return
        kind, other = cells.get("種類"), decided.get(target, {}).get("種類")
        if kind and other and kind != other:
            self.report.violations.append(f"{where} 値: 別名の行き先 {target} の種類 {other} とこの行の種類 {kind} が違う")

    def check_value(self, where: str, kind: str | None, value: str) -> None:
        if kind not in SIMPLE_TYPES:
            return
        if not simple_ok(kind, value):
            self.report.violations.append(f"{where} 値: {value!r} は種類 {kind} の形でない（references/tree.md の「トークン」）")

    def check_cycles(self, decided: dict[str, dict[str, str]], modes: list[str]) -> None:
        """別名の循環——モードごとに（既定のモードは元の行だけ、ほかのモードは `<トークン>@<モード>` の行があればそれ）たどる。"""
        reported: set[frozenset] = set()
        for mode in [None] + modes[1:]:
            def step(name: str) -> str | None:
                cells = decided.get(f"{name}{MODE_MARK}{mode}") if mode else None
                cells = cells if cells is not None else decided.get(name, {})
                value = cells.get("値")
                return cell_alias(cells.get("種類"), value) if value else None
            for start in sorted(k for k in decided if MODE_MARK not in k):
                seen: list[str] = []
                name: str | None = start
                while name is not None and name not in seen:
                    seen.append(name)
                    name = step(name)
                if name is not None and name in seen:
                    loop = frozenset(seen[seen.index(name):])
                    if loop not in reported:
                        reported.add(loop)
                        shown = " → ".join(seen[seen.index(name):] + [name])
                        self.report.violations.append(f"{TOKENS}: 別名が循環する（{shown}{'・モード ' + mode if mode else ''}）")

    def resolve(self, decided: dict[str, dict[str, str]], name: str, mode: str | None) -> str | None:
        """別名を解いた値（モードの行があればそれ）。解けなければ None。"""
        seen: set[str] = set()
        while name not in seen:
            seen.add(name)
            cells = decided.get(f"{name}{MODE_MARK}{mode}") if mode else None
            cells = cells if cells is not None else decided.get(name)
            if cells is None or not cells.get("値"):
                return None
            target = cell_alias(cells.get("種類"), cells["値"])
            if target is None:
                return cells["値"]
            name = target
        return None

    # ---- 部品・部品の仕様・パターン・規則

    def check_components(self, decided: dict[str, dict[str, str]]) -> None:
        names: dict[str, str] = {}
        for key, cells in decided.items():
            where = f"{COMPONENTS} {key}"
            name = cells.get("名前")
            if name:
                if not COMPONENT_NAME.fullmatch(name):
                    self.report.violations.append(f"{where} 名前: {name!r} は英字で始まる英数字の識別名でない")
                if name in names:
                    self.report.violations.append(f"{where} 名前: {name} は {names[name]} と重なる")
                names.setdefault(name, key)
            for kind in split(cells.get("項目の種類")):
                self.one_of(f"{where} 項目の種類", kind, ITEM_KINDS, "screen-spec の項目の種類")

    def check_specs(self, decided, components, tokens, settings) -> None:
        states = STATES + tuple(settings["states"])
        open_states = settings["states_open"]  # 足した状態が未決定なら、決まった値の外の状態を違反にしない
        seen: dict[tuple[str, str, str], str] = {}
        for key, cells in decided.items():
            where = f"{SPECS} {key}"
            component = cells.get("部品ID")
            if component and component not in components:
                self.report.violations.append(f"{where} 部品ID: {component} が {COMPONENTS} に無い")
            if not (open_states and cells.get("状態") not in STATES):
                self.one_of(f"{where} 状態", cells.get("状態"), states, "状態")
            for column in TOKEN_COLUMNS:
                name = cells.get(column)
                if not name:
                    continue
                if name not in tokens or MODE_MARK in name:
                    self.report.violations.append(f"{where} {column}: トークン {name} が {TOKENS} に無い（{{}} で包まない素の名前を書く）")
                elif column in COLOR_COLUMNS and tokens[name].get("種類") and tokens[name]["種類"] != COLOR:
                    self.report.violations.append(f"{where} {column}: トークン {name} の種類が {COLOR} でない（{tokens[name]['種類']}）")
            for name in split(cells.get(OTHER_TOKENS)):
                if name not in tokens or MODE_MARK in name:
                    self.report.violations.append(f"{where} {OTHER_TOKENS}: トークン {name} が {TOKENS} に無い")
            if all(cells.get(c) for c in ("部品ID", "バリエーション", "状態")):
                triple = (cells["部品ID"], cells["バリエーション"], cells["状態"])
                if triple in seen:
                    self.report.violations.append(f"{where}: {seen[triple]} と同じ部品・バリエーション・状態（{'・'.join(triple)}）")
                seen.setdefault(triple, key)
            for column in ("キーボード操作", "読み上げ"):
                if column in cells and not cells[column]:
                    self.report.candidates.append(f"{where} {column}: 空（決める——操作を受けない状態なら キーボード操作 は なし）")
        for component in components:
            have = {c.get("状態") for c in decided.values() if c.get("部品ID") == component}
            for state in REQUIRED_STATES:
                if state not in have:
                    self.report.candidates.append(f"{COMPONENTS} {component}: 状態 {state} の行が {SPECS} に無い（要るか決める）")

    def check_patterns(self, decided, components) -> None:
        for key, cells in decided.items():
            where = f"{PATTERNS} {key}"
            for component in split(cells.get("使う部品")):
                if component not in components:
                    self.report.violations.append(f"{where} 使う部品: {component} が {COMPONENTS} に無い")
            self.one_of(f"{where} screen-spec の項目", cells.get("screen-spec の項目"), SCREEN_SPEC_ITEMS, "screen-spec の項目")

    def check_rules(self, decided, components, patterns, raw) -> None:
        for key, cells in decided.items():
            where = f"{RULES} {key}"
            for column in RULE_INDEX_COLUMNS:  # 索引の層 `規則` は改行を含めない（#1605）。生成器は生のセルを写すので、strip の前・印のあるセルも見る
                value = raw.get(key, {}).get(column) or ""
                if LINE_BREAK.search(value):
                    self.report.violations.append(f"{where} {column}: 改行を含む（索引の層 規則 は改行を含めない——references/outputs.md の「規則の層（#1605）」）")
            if cells.get("対象") and not split(cells.get("対象")):
                self.report.violations.append(f"{where} 対象: 区切り（{SEPARATOR}）だけで値が無い")
            self.one_of(f"{where} 区分", cells.get("区分"), RULE_KINDS, "区分")
            for target in split(cells.get("対象")):
                if target != WHOLE and target not in components and target not in patterns:
                    self.report.violations.append(f"{where} 対象: {target} は {WHOLE} でも {COMPONENTS} の部品ID でも {PATTERNS} のパターンID でもない")
            how = cells.get("確かめ方")
            if not how:
                continue
            head, sep, check = how.partition(MACHINE_SEP)
            if head == MACHINE:
                if check.strip() not in MACHINE_CHECKS:
                    named = f"検査の名前 {check.strip()!r}" if sep else "検査の名前"
                    self.report.candidates.append(f"{where} 確かめ方: {named}が無く検査が見られない（{MACHINE}{MACHINE_SEP}<{'・'.join(MACHINE_CHECKS)}> にするか、判定役・人に変える）")
            else:
                self.one_of(f"{where} 確かめ方", how, HOW, "確かめ方")

    # ---- 起票の候補

    def check_contrast(self, specs, tokens, settings) -> None:
        threshold = settings["contrast"]
        modes = settings["modes"]
        computed: set[str] = set()
        for key, cells in specs.items():
            fg, bg = cells.get("文字色"), cells.get("背景色")
            if not fg or not bg or fg not in tokens or bg not in tokens:
                continue
            for mode in [None] + modes[1:]:
                shown = f"（モード {mode}）" if mode else (f"（モード {modes[0]}）" if modes else "")
                values = [self.resolve(tokens, fg, mode), self.resolve(tokens, bg, mode)]
                colors = [hex_rgba(v) if v else None for v in values]
                if None in colors:
                    continue
                if any(c[3] != 255 for c in colors):
                    self.report.warnings.append(f"{SPECS} {key}{shown}: 透過のある色のコントラスト比は計算しない（{values[0]} と {values[1]}）")
                    continue
                computed.add(key)
                ratio = contrast(colors[0][:3], colors[1][:3])
                if threshold is not None and ratio < threshold:
                    self.report.candidates.append(f"{SPECS} {key}{shown}: 文字色 {fg}（{values[0]}）と背景色 {bg}（{values[1]}）のコントラスト比 {ratio:.2f} が基準 {threshold:g} を下回る")
        if not settings["contrast_given"] and computed:
            self.report.candidates.append(f"{SETTINGS} {CONTRAST_KEY}: 基準が無い——コントラスト比を計算できる部品の仕様の行が {len(computed)} 件ある（基準を決める）")

    def check_unused(self, rows, whole) -> None:
        referenced = set()
        for cells in rows[SPECS].values():
            referenced |= {cells.get(c) for c in TOKEN_COLUMNS if cells.get(c)}
            referenced |= set(split(cells.get(OTHER_TOKENS)))
        for key, cells in rows[TOKENS].items():
            if MODE_MARK not in key and cells.get("層") == COMPONENT_LAYER and key not in referenced:
                self.report.candidates.append(f"{TOKENS} {key}: 部品の層のトークンを、どの部品の仕様も参照しない（要るか決める）")
        used = set()
        for cells in rows[PATTERNS].values():
            used |= set(split(cells.get("使う部品")))
        for key in whole.tables[COMPONENTS]:
            if key not in used:
                self.report.candidates.append(f"{COMPONENTS} {key}: どのパターンも使わない部品（パターンに足すか決める）")

    # ---- 散文

    def check_prose(self, whole) -> None:
        known = set(whole.tables[COMPONENTS]) | set(whole.tables[PATTERNS])
        for path in sorted(p for p in whole.files if p.startswith(DESIGN_DIR) and p.endswith(".md")):
            text = self.decode(path, whole.files[path])
            stem = Path(path).stem
            if PROSE_ID.fullmatch(stem) and stem not in known:
                self.report.violations.append(f"{path}: {stem} が {COMPONENTS}・{PATTERNS} に無い（部品・パターンの頁は表に在る ID の名前にする）")
            for number, line in enumerate(text.splitlines(), start=1):
                where = f"{path}:{number}"
                self.marked(where, line)
                self.references(where, line)

    # ---- 判定役の指摘の表（#1621）

    def check_findings(self, versions) -> None:
        """作業中の版の指摘の表（`references/review.md` の「レビューの記録」）の候補の行を起票の候補に出し、`Q&A` の番号を Q&A 表に照らす。
        形は `check-design-review.py` が見る——ここは読めない表・見出しの違う表・列の数の違う行を警告にして飛ばす。"""
        numbers = [number for number, _ in versions][:self.upto]
        if not numbers:
            return
        _, path = review_paths(self.docs, numbers[-1])
        if not path.is_file():
            return
        shown = f"{REVIEW_DIR}/{path.name}"
        try:
            rows = csv_records(path.read_bytes().decode("utf-8-sig"))
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            self.report.warnings.append(f"{shown}: 読めない（{e}）——判定役の指摘の候補を見ていない")
            return
        if not rows or rows[0][1] != FINDINGS_COLUMNS:
            self.report.warnings.append(f"{shown}:1: 見出し行が決まり（{','.join(FINDINGS_COLUMNS)}）と違う——判定役の指摘の候補を見ていない")
            return
        for line, row in rows[1:]:
            if len(row) != len(FINDINGS_COLUMNS):
                self.report.warnings.append(f"{shown}:{line}: 列の数が見出しと違う——この行の候補を見ていない")
                continue
            cell = {name: value.strip() for name, value in zip(FINDINGS_COLUMNS, row)}
            if cell["振り分け"] not in CANDIDATES:
                continue
            where = f"{shown}:{line}（{cell['判定役']} の指摘）"
            number = cell["Q&A"]
            if not number:
                self.report.candidates.append(f"{where}: {QA_TABLES[cell['振り分け']]}に起票し、起票した番号をこの行の Q&A の列に書く——{cell['案'] or cell['指摘']}")
            elif self.qa_shape.fullmatch(number):
                row = self.all_qa.get(number)
                if row is None:
                    self.reference(where, number)  # 無い番号は違反（`removed.csv` で消した番号は警告）——`根拠` と同じ
                elif row.get("状態") not in self.qa.REFLECTED:
                    self.report.warnings.append(f"{where}: Q&A {number} はまだ反映していない（状態 {row.get('状態')}。反映を確かめる）")
            else:
                self.report.warnings.append(f"{where}: Q&A の列 {number!r} は Q&A の番号の形でない（形は check-design-review.py が見る）")

    def finish(self) -> int:
        for line in self.report.lines():
            print(line)
        return self.report.code()


def main(argv: list[str]) -> int:
    args = list(argv)
    named = None
    upto = None
    try:
        while "--spec-loop" in args:
            at = args.index("--spec-loop")
            if at + 1 >= len(args) or named is not None:
                raise ValueError("--spec-loop には spec-loop のプラグインの根を 1 つ渡す")
            named = args[at + 1]
            del args[at:at + 2]
        while "--upto" in args:
            at = args.index("--upto")
            if at + 1 >= len(args) or upto is not None or not re.fullmatch(r"[1-9][0-9]*", args[at + 1]):
                raise ValueError("--upto には 1 以上の整数を 1 つ渡す")
            upto = int(args[at + 1])
            del args[at:at + 2]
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
    try:
        spec_loop = find_spec_loop(named, docs)
        shown = check_version(spec_loop)
        checker = Checker(spec_loop, docs, upto)
    except Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    print(f"spec-loop {shown}（{spec_loop}）の決まりで検査する")
    try:
        return checker.check()
    except Unreadable as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
