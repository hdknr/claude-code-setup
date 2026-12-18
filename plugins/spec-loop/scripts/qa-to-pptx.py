#!/usr/bin/env python3
"""Q&A 表（`qa.csv`）から、レビュー会用の PPTX を作る。

usage: python3 qa-to-pptx.py <qa.csv> <出力.pptx> [--title <表紙の題>] [--subtitle <表紙の副題>] [--focus <No>[,<No>…]] [--links <JSON>] [--groups <JSON>] [--link-label <ラベル>] [--no-appearance-note] [--appearance-from <出どころ>]

**載せるのは、利用者にまだ見せる行だけ**——`状態` が `check-qa-csv.py` の
`DONE` でない行である（状態の意味は `references/qa-csv.md` を正とする）。回答待ち・回答はあるが未反映の行に加えて、
**暫定の回答で反映した行も載る**——確認してもらうため（判別は `check-qa-csv.py` の `is_provisional`。写さない——#404）。
**状態の名前を列挙して絞らない**——決まりに状態が増えても、確認が残っている行を黙って落とさない。
表紙・（`--focus` を渡したときだけ）今回の会で決めたい問・一覧・1 問 1 枚の順に並べる。**表紙の件数と各問の回答の見出しは、未反映と暫定で分ける**
（暫定の行を「未反映」と書かない——仕様には反映済みなので）。
**推奨を目立たせる**——一覧の各行に推奨のラベル、各問の頁で推奨の選択肢を太字にして「（推奨）」を添え、推奨の理由を載せる
（推奨しない質問は「推奨なし」と理由。#267）。**推奨の選択肢が下位の選択肢（`C: <親の文>（<何を決めるか>: C1: … ／ C2: …）`。
`references/qa-csv.md` の「選んだ後に決めることが残る選択肢」）を持つなら、「（推奨）」は親の文の直後・下位の括弧の前に置く**——
末尾に置くと最後の下位を推しているように読める（#2069）。下位と読むのは、全角の括弧の対応を数えた外側の 1 組で、中身（中の入れ子の括弧の中は伏せて読む）が
`<何を決めるか>: <親のラベル>1: `（`<何を決めるか>: ` は無くてもよい）で始まり、その後ろの入れ子の括弧の外に ` ／ <親のラベル>2: ` を含む最初の 1 組だけ——形に合わなければ今までどおり末尾に置く
（下位の形は書く側が守る。検査も見ない）。

**`--focus` で、表紙の次に「今回の会で決めたい問」の 1 枚を足す**（#1042）——渡した番号を**渡した順に**、番号・質問の 1 行目・推奨のラベルで載せる。
**どれを選びどう並べるかはこのスクリプトでは決めない**（req-loop の `SKILL.md` の手順 4 を正とする）。守るのは次だけ:
渡せるのは**資料に載る行の番号だけ**（反映済み・表に無い番号は 2）・**重複も空の番号も 2**・**`FOCUS_MAX` 問を超えたら 2**・**`--focus` を 2 度書いたら 2**
（どれも出力を作らず、既存の出力に触らない）。**`--focus` を渡さなければ、出力は前と同じ**——枚を足さない。
**Q&A 表の行の並びは変えない**（表は番号の順。`references/qa-csv.md` の「番号の振り方」）——優先はこの 1 枚でだけ表す。

**`--links <JSON>` で、質問ごとのリンクを外から渡す**（#1100）——JSON のオブジェクトで、鍵が質問の番号、値がリンクの文字列
（req-loop が画面の表から作るモックの `#screen=<画面ID>`。どの質問にどのリンクを渡すかは req-loop の `SKILL.md` の手順 4 を正とする）。
渡した質問の頁（1 問 1 枚）の最後に「モック: <リンク>」の 1 段落を足し、その文字にハイパーリンク（スライドの関係。`TargetMode="External"`）を付ける。
表紙・一覧・今回の会で決めたい問の枚には載せない。**リンクの中身（行き先が在るか・開けるか）は見ない**——文字列のまま載せる。
守るのは次だけ: **読めない・JSON のオブジェクトでない・鍵が資料に載る行の番号でない（反映済み・表に無い）・値が空（XML に書けない文字を外した後で）か文字列でない・`--links` を 2 度書いた、はどれも 2**
（出力を作らず、既存の出力に触らない）。**`--links` を渡さなければ、出力は前と同じバイト**——段落も関係も足さない。

**`--groups <JSON>` で、質問のまとめ方を外から渡す**（#1082）——JSON のオブジェクトで、鍵がまとまりの名前、値が質問の番号の並び
（req-loop は同梱の `review-meeting.py groups` が画面の表の逆引きで作ったものを渡す。どうまとめるかは req-loop の `SKILL.md` の手順 4 を正とする）。
一覧はまとまりの順に、まとまりの名前の行を挟んで並べ、1 問 1 枚の前に、まとまりごとに区切りの 1 枚（名前と質問の数）を置く。まとまりの中の質問は渡した順。
守るのは次だけ: **資料に載る行がどれもちょうど 1 つのまとまりに入る**——読めない・JSON のオブジェクトでない・名前が空・値が空でない番号の並びでない・
資料に載る行でない番号・2 つのまとまりに入る番号・どのまとまりにも無い載る行・`--groups` を 2 度書いた、はどれも 2（出力を作らず、既存の出力に触らない）。
**`--groups` を渡さなければ、並びは前と同じ**（表の順）。

**`--groups` か `--links` を渡したら、表紙に見た目の注記（`APPEARANCE_NOTE`）を足す**（#1082）——モックを見せて進める会で、確かめるのは項目・操作・遷移で、
見た目は確かめる対象ではないことを冒頭で示す（決まりの原本は `references/spec-scope.md` の「見た目」）。どちらも渡さなければ足さない。
**`--no-appearance-note` を一緒に渡したら、注記を足さない**（#1617）——表に列のある見た目の決定（トークンの値・部品の状態ごとの色など）を確かめる会では、
見た目が範囲の中なので、注記は逆を伝える（`references/spec-scope.md` の「見た目」）。**`--links` も `--groups` も渡さずに渡したら 2**（足さない注記を消す口は効かない——黙って効かない口にしない）。

**`--link-label <ラベル>` で、`--links` の段落のラベルを変える**（#1617。既定は `モック`）——段落は「<ラベル>: <リンク>」になる。リンクの先がモックでない会（生成したサイトの頁など）で使う。
**`--links` を渡さずに渡した・ラベルが空（XML に書けない文字を外した後で）・2 度書いた、はどれも 2**（出力を作らず、既存の出力に触らない）。
**`--appearance-from <出どころ>` を一緒に渡したら、注記を見た目の出どころを名指す文（`APPEARANCE_FROM_NOTE`）にする**（#1614）——画面の表の生成したモックを、
案件が名指した見た目の正本（デザインシステムなど）で描いた会では、見た目はその出どころのもので、見た目の指摘はそちらへ渡す（`references/spec-scope.md` の「見た目」）。
出どころは文字列のまま載せる（モックの生成器が書いたときに出す `見た目の出どころ:` の行の値）。**`--links` も `--groups` も渡さずに渡した・`--no-appearance-note` と一緒に渡した・
出どころが空（XML に書けない文字を外した後で）・2 度書いた、はどれも 2**（出力を作らず、既存の出力に触らない）。
**`--link-label`・`--no-appearance-note`・`--appearance-from` を渡さなければ、出力は前と同じバイト。**

**載せるのは共有の層の表だけ**——内部の層の表（`check-qa-csv.py` の `INTERNAL_NAME`）を渡されたら作らない（2）。
内部の質問は開発者が決めるもので、利用者に見せない（`references/qa-csv.md` の「層」。#330）。

**列の決まりは同じディレクトリの `check-qa-csv.py` から読み込む**（定数を写さない）。
決まりの正は `references/qa-csv.md` である（このプラグインの中にある）。
**列検査を通らない表からは作らない**——検査と同じ出力を出して 1 で終わる。

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う
（`zipfile` と XML の文字列で OOXML を直接書く）。

**提案書・仕様書の PPTX も同じ部品で作る**——`build-proposal.py` の既定のデザイン（`proposal-pptx.py`。#1289）が `package`・`write` を読み、`markdown_slides` は読まない
（Markdown を見出しごとに流し込む旧い形は、この関数に残る）。`write` は画像の部品（バイト列）も書く。

**出力は入力と引数だけで決まる**（zip の時刻を固定し、日付を埋め込まない）。
日付を表紙に入れたいなら `--subtitle` で渡す。

終了コード:

- 0: 作った（載せた質問の数を、回答待ち・未反映と暫定に分けて出す）
- 1: 列検査を通らない（**出力は作らない。既存の出力にも触らない**）
- 2: 引数の誤り（`--focus` の番号が資料に載る行に無い・重複・空・`FOCUS_MAX` 問を超える・`--focus` を 2 度書いた、`--links`・`--groups`・`--link-label`・`--no-appearance-note` の拒む形、を含む）・表が読めない・**出力先が入力の表と同じファイル**・**内部の層の表**・
  **書いたパスと大文字小文字だけ違う名前を開く表**（`docs/v2/shared/qa.csv` と書いてディスクが `Shared/`。`check-qa-csv.py` の `misspelled`。#514）・想定外の例外（128KB を超えるセルの
  `csv.Error` など。書いている途中でも一時ファイルを消すので既存の出力は残る。#286）（**同上**）
- 3: 出力を書けなかった（**既存の出力は残る**——一時ファイルに書いてから置き換える）

出力先の親ディレクトリが無ければ作る（既定の出力先 `build/req-loop/` は、
初回には無いのがふつうである。`references/tree.md`）。

**この生成が守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **文字がスライドからはみ出さないこと** | 文字の幅を測る手段が標準ライブラリに無い。枠には自動縮小の指定を付けるが、効くかはアプリ次第 |
| **見た目の作り込み**（配色・ロゴ・テンプレート） | 形式の指定は対象リポジトリの `CLAUDE.md` に任せる（`references/tree.md`） |
| **すべてのアプリで開けること** | 確かめたのは macOS の PowerPoint と LibreOffice だけ |
| **`--links` のリンクをアプリで押して開けること**（相対のパスの解決を含む） | 書くのはハイパーリンクの関係まで。アプリで押して確かめていない（#1100） |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent


def _load_checker():
    spec = importlib.util.spec_from_file_location("check_qa_csv", HERE / "check-qa-csv.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


qa = _load_checker()


# 16:9（EMU）
SLIDE_W, SLIDE_H = 12192000, 6858000
MARGIN = 457200
INDEX_PER_SLIDE = 10
FOCUS_MAX = 3  # 「今回の会で決めたい問」の上限（#1042。元記事の「最大 3 問ずつ」に合わせる）
# 表紙の見た目の注記（#1082。原本は `references/spec-scope.md` の「見た目」。screen-spec の生成器のモックの見出しにも同じ文がある）
APPEARANCE_NOTE = "確かめるのは項目・操作・遷移で、見た目（色・余白・フォント）は確かめる対象ではない"
# 見た目の出どころを名指す注記（#1614。原本は同じ「見た目」。`{}` に出どころを入れる。screen-spec の生成器のモックの見出しにも同じ形がある）
APPEARANCE_FROM_NOTE = "見た目は{}のもの（見た目の指摘はそちらへ）。確かめるのは項目・操作・遷移"
ZIP_TIME = (1980, 1, 1, 0, 0, 0)

# XML 1.0 に書けない文字（タブ・改行・復帰を除く制御文字など）
INVALID_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")

NS = (
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
)
DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT = "application/vnd.openxmlformats-officedocument"


# ---------------------------------------------------------------- 表を読む

def read_rows(path: Path) -> tuple[int, list[str], list[dict[str, str]]]:
    """(終了コード, 出力する行, 全部の行) を返す。検査を通らなければ行は空。

    `check-spec-exit.py` もこの関数で読む（絞り方は向こうが決める——載せる行と、反映が残っている行は別の定義）。
    """
    code, lines = qa.check(path)
    if code:
        return code, lines, []
    text = path.read_text(encoding="utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""))
    next(reader)
    rows = []
    for fields in reader:
        if not any(f.strip() for f in fields):
            continue
        rows.append(dict(zip(qa.COLUMNS, fields)))
    return 0, lines, rows


def read_pending(path: Path) -> tuple[int, list[str], list[dict[str, str]]]:
    """(終了コード, 出力する行, `DONE` でない行＝資料に載せる行) を返す。検査を通らなければ行は空。"""
    code, lines, rows = read_rows(path)
    return code, lines, [row for row in rows if row["状態"].strip() != qa.DONE]


# ---------------------------------------------------------------- XML の部品

def clean(text: str) -> str:
    return escape(INVALID_XML.sub("", text))


def attribute(text: str) -> str:
    """属性の値に書く文字列（`"` も逃がす）。"""
    return escape(INVALID_XML.sub("", text), {'"': "&quot;"})


def link_paragraph(text: str, size: int, rel_id: str) -> str:
    """文字全体にハイパーリンク（スライドの関係 `rel_id`）を付けた 1 段落。"""
    return (f'<a:p><a:r><a:rPr lang="ja-JP" sz="{size}" dirty="0"><a:hlinkClick r:id="{rel_id}"/></a:rPr>'
            f'<a:t>{clean(text)}</a:t></a:r></a:p>')


def paragraph(text: str, size: int, bold: bool = False, indent: int = 0) -> str:
    ppr = f'<a:pPr marL="{indent}"/>' if indent else ""
    b = ' b="1"' if bold else ""
    if not text:
        return f'<a:p>{ppr}<a:endParaRPr lang="ja-JP" sz="{size}"/></a:p>'
    return (f'<a:p>{ppr}<a:r><a:rPr lang="ja-JP" sz="{size}"{b} dirty="0"/>'
            f'<a:t>{clean(text)}</a:t></a:r></a:p>')


def split_lines(text: str) -> list[str]:
    """改行だけで割る。**`str.splitlines()` は使わない**——U+2028 や垂直タブでも割るので、
    Web から貼った質問が段落に化ける（`check-qa-csv.py` が `csv` に渡す前に避けている罠と同じ）。"""
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def lines_of(text: str, size: int, bold: bool = False, indent: int = 0) -> list[str]:
    """セルの中の改行は段落に分ける（`<a:t>` の中の改行は表示されない）。"""
    return [paragraph(t, size, bold, indent) for t in split_lines(text)]


def textbox(shape_id: int, name: str, x: int, y: int, w: int, h: int, paras: list[str]) -> str:
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
        '<p:txBody><a:bodyPr wrap="square" anchor="t"><a:normAutofit/></a:bodyPr><a:lstStyle/>'
        + "".join(paras) + "</p:txBody></p:sp>"
    )


GROUP = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
         '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
         '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')


def slide(title: list[str], body: list[str]) -> str:
    w = SLIDE_W - 2 * MARGIN
    shapes = textbox(2, "Title", MARGIN, MARGIN, w, 1000000, title)
    if body:
        shapes += textbox(3, "Body", MARGIN, MARGIN + 1100000, w, SLIDE_H - 2 * MARGIN - 1100000, body)
    return (DECL + f"<p:sld {NS}><p:cSld><p:spTree>{GROUP}{shapes}</p:spTree></p:cSld>"
            "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>")


# ---------------------------------------------------------------- スライドの中身

def cover(title: str, subtitle: str, rows: list[dict[str, str]], note: bool = False, note_text: str = APPEARANCE_NOTE) -> str:
    settled = sum(qa.is_provisional(row) for row in rows)
    body = lines_of(f"回答待ち・未反映の質問: {len(rows) - settled} 件", 2400)
    body += lines_of(f"暫定の回答（反映済み・確認待ち）: {settled} 件", 2400)
    if subtitle:
        body = lines_of(subtitle, 2000) + body
    if note:
        body += [paragraph("", 1200)] + lines_of(note_text, 1800)
    return slide(lines_of(title, 4000, bold=True), body)


def index_slides(rows: list[dict[str, str]], names: list[str] | None = None) -> list[str]:
    """`names` は `rows` と同じ長さの、行ごとのまとまりの名前（`--groups`。無ければ None）。"""
    if not rows:
        return [slide(lines_of("一覧", 3200, bold=True), lines_of("載せる質問はありません", 2000))]
    chunks = [range(i, min(i + INDEX_PER_SLIDE, len(rows))) for i in range(0, len(rows), INDEX_PER_SLIDE)]
    out = []
    for n, chunk in enumerate(chunks, 1):
        head = "一覧" if len(chunks) == 1 else f"一覧（{n}/{len(chunks)}）"
        body = []
        for i in chunk:
            row = rows[i]
            if names is not None and (i == chunk.start or names[i] != names[i - 1]):
                more = "（続き）" if i > 0 and names[i] == names[i - 1] else ""
                body += lines_of(f"【{names[i]}】{more}", 1600, bold=True)
            first = split_lines(row["質問"])[0]
            mark = "（暫定）" if qa.is_provisional(row) else ""
            body += lines_of(f"{row['No']}{mark}  {first}  ［{recommendation_label(row)}］", 1600)
        out.append(slide(lines_of(head, 3200, bold=True), body))
    return out


def group_slide(name: str, count: int) -> str:
    """まとまりの区切りの 1 枚（`--groups`）。"""
    return slide(lines_of(name, 3600, bold=True), lines_of(f"質問 {count} 件", 2400))


def focus_slide(rows: list[dict[str, str]]) -> str:
    """「今回の会で決めたい問」の 1 枚。`rows` は `--focus` で渡した順。"""
    body = []
    for n, row in enumerate(rows, 1):
        first = split_lines(row["質問"])[0]
        tag = "（暫定）" if qa.is_provisional(row) else ""
        body += lines_of(f"{n}. {row['No']}{tag}  {first}  ［{recommendation_label(row)}］", 2000)
    return slide(lines_of("今回の会で決めたい問", 3200, bold=True), body)


def pick_focus(rows: list[dict[str, str]], numbers: list[str]) -> tuple[list[dict[str, str]], str | None]:
    """(`--focus` の番号の行を渡した順に, 問題) を返す。問題があれば行は空。"""
    if len(numbers) > FOCUS_MAX:
        return [], f"--focus は {FOCUS_MAX} 問まで（{len(numbers)} 問を渡された）"
    if len(set(numbers)) != len(numbers):
        return [], "--focus に同じ番号が 2 度ある"
    by_no = {row["No"].strip(): row for row in rows}
    missing = [n for n in numbers if n not in by_no]
    if missing:
        return [], f"--focus の {', '.join(n or '（空）' for n in missing)} は資料に載る行に無い（反映済みか、表に無い）"
    return [by_no[n] for n in numbers], None


def recommended(row: dict[str, str]) -> str | None:
    """推奨する選択肢のラベル。推奨しないなら None。"""
    value = row["推奨"].strip()
    return None if value == qa.NO_RECOMMENDATION else value


def recommendation_label(row: dict[str, str]) -> str:
    label = recommended(row)
    return "推奨なし" if label is None else f"推奨 {label}"


SUB_OPTIONS_OPEN, SUB_OPTIONS_CLOSE = "（", "）"
MASKED = "\0"  # 下位の括弧の中身を読むときに、入れ子の括弧の中を伏せる文字（NUL が選択肢の文に在っても、`head`・`second` のどちらにも当たらないので判定は変わらない）
SUB_OPTIONS_SEPARATOR = " ／ "  # 下位の区切り（`references/qa-csv.md` の「選んだ後に決めることが残る選択肢」）


def sub_options_start(option: str, label: str) -> int | None:
    """選択肢の文の中の下位の選択肢の括弧の開きの位置。下位の形が無ければ None（#2069）。

    全角の括弧の対応を数え、外側の 1 組ごとに中身を見る。中身の中の入れ子の括弧（対応の取れた 1 組ずつ）は中を伏せて読み、
    伏せた中身が `<何を決めるか>: <label>1: `（`<何を決めるか>: ` は無くてもよい。何を決めるかの中の入れ子の括弧は伏せたまま通す）で始まり、
    その後ろに ` ／ <label>2: ` を含む（入れ子の括弧の中の ` ／ <label>2: ` は数えない）最初の組。対応の取れない閉じは数えず、開いたまま終わる組は見ない。"""
    head = re.compile(rf"(?:[^{SUB_OPTIONS_OPEN}{SUB_OPTIONS_CLOSE}]*?: )?{re.escape(label)}1: ")
    second = f"{SUB_OPTIONS_SEPARATOR}{label}2: "
    depth, start, masked = 0, 0, []
    for i, ch in enumerate(option):
        if ch == SUB_OPTIONS_OPEN:
            if depth == 0:
                start, masked = i, []
            else:
                masked.append(MASKED)
            depth += 1
        elif ch == SUB_OPTIONS_CLOSE and depth:
            depth -= 1
            if depth:
                masked.append(MASKED)
                continue
            top = "".join(masked)
            if (m := head.match(top)) and second in top[m.end():]:
                return start
        elif depth:
            masked.append(ch if depth == 1 else MASKED)
    return None


def marked_option(option: str, label: str) -> str:
    """推奨の印を付けた選択肢の文。下位の選択肢を持つなら、印を親の文の直後・下位の括弧の前に置く（#2069）。"""
    start = sub_options_start(option, label)
    return f"{option}（推奨）" if start is None else f"{option[:start]}（推奨）{option[start:]}"


LINK_REL_ID = "rId2"  # 質問の頁の関係: rId1 がレイアウト、rId2 がリンク


LINK_LABEL = "モック"  # `--links` の段落のラベルの既定（`--link-label` で変える。#1617）


def question_slide(row: dict[str, str], link: str | None = None, label: str = LINK_LABEL) -> str:
    title = lines_of(f"{row['No']}（{row['起票元']}）", 2800, bold=True)
    body = lines_of(row["質問"], 2200, bold=True) + [paragraph("", 1200)]
    for option in row["選択肢"].split(qa.OPTION_SEPARATOR):
        option = option.strip()
        if (option_label := qa.OPTION.fullmatch(option)["label"]) == recommended(row):
            body += lines_of(marked_option(option, option_label), 2000, bold=True, indent=342900)
        else:
            body += lines_of(option, 2000, indent=342900)
    head = "推奨の理由" if recommended(row) else "推奨なし"
    body += [paragraph("", 1200)] + lines_of(f"{head}: {row['推奨の理由']}", 1600)
    if row["費用への影響"].strip():
        body += [paragraph("", 1200)] + lines_of(f"費用への影響: {row['費用への影響']}", 1600)
    if qa.is_provisional(row):
        body += [paragraph("", 1200)] + lines_of(f"暫定の回答（反映済み・確認待ち）: {row['回答']}", 1600)
        body += lines_of(f"反映先: {row['反映先']}", 1600)
    elif row["回答"].strip() != qa.NO_ANSWER:
        body += [paragraph("", 1200)] + lines_of(f"回答（未反映）: {row['回答']}", 1600)
    if link is not None:
        body += [paragraph("", 1200), link_paragraph(f"{label}: {link}", 1600, LINK_REL_ID)]
    return slide(title, body)


# ---------------------------------------------------------------- Markdown から（提案書・仕様書）

MARKDOWN_LINES_PER_SLIDE = 14
MARKDOWN_IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
MARKDOWN_TABLE_RULE = re.compile(r"\|(?:\s*:?-+:?\s*\|)+")
MARKDOWN_CELL = re.compile(r"(?<!\\)\|")
# 太字の行（`**…**` だけの行。#965）——中に `**` を含まず、内側の両端が空白でない。字下げは 3 個の空白まで（4 個からはコード）
MARKDOWN_BOLD_LINE = re.compile(r" {0,3}\*\*(?!\s)((?:(?!\*\*).)+?)(?<!\s)\*\*")
# コードフェンスの開き（引用の印を外した行の頭。字下げは問わない——リストの中のフェンスも読む）。
# 閉じるのは、同じ入れ物（引用の中か外か）で、同じ文字が開いた長さ以上並んだだけの行（#965 の 2 パス目）
MARKDOWN_FENCE = re.compile(r"\s*(`{3,}|~{3,})")
# 引用の印（`>` と、その後ろの空白 1 個まで）。残りの字下げは中身の字下げとして読む
MARKDOWN_QUOTE = re.compile(r"(?:> ?)+")


def markdown_row(line: str) -> str:
    """表の 1 行を ` ／ ` でつないだ 1 行にする（`\\|` は区切りではない。`<br>` は空白に）。"""
    cells = MARKDOWN_CELL.split(line.strip().strip("|"))
    return " ／ ".join(c.strip().replace("\\|", "|").replace("<br>", " ") for c in cells)


def markdown_slides(text: str, figure_note: str) -> list[str]:
    """`build-proposal.py` が作った Markdown（提案書・仕様書）を、見出し（`# `・`## `）ごとのスライドにする。

    最初の `# ` は表紙の題で、最初の見出しまでの行は表紙の本文。`### ` は太字の行、表は 1 行ずつ ` ／ ` でつなぐ
    （見出しの行は太字）。**`**…**` だけの行（`writing-style.md` の太字の見出しの行。引用の中も）は `**` を外して太字の行にする**
    （#965。行の中の部分的な太字・4 個以上の空白で字下げしたコードは字句のまま）。
    フェンスは ```` ``` ```` と `~~~`（引用の中も）で、同じ入れ物の、同じ文字が開いた長さ以上並んだだけの行で閉じる。
    引用の中で開いたフェンスは、引用が終わったら閉じる。長い節は `MARKDOWN_LINES_PER_SLIDE` 行ずつに分ける。コードフェンスの中は字句のまま。
    **画像は載せない**——画像の行は `figure_note` を添えた 1 行に置き換える（標準ライブラリだけでは SVG を埋められない）。
    """
    lines = split_lines(text)
    title, cover_body, sections, fence = "", [], [], None
    for i, raw in enumerate(lines):
        line = raw.rstrip()
        quote = MARKDOWN_QUOTE.match(line) if line.startswith(">") else None
        content = line[quote.end():] if quote else line
        if fence is not None and fence[0] and not quote:
            fence = None  # 引用が終われば、引用の中のフェンスも閉じる
        if fence is None:
            opening = MARKDOWN_FENCE.match(content)
            if opening:
                fence = (quote is not None, opening.group(1)[0], len(opening.group(1)))
                continue
        elif fence[0] == (quote is not None) and set(run := content.strip()) == {fence[1]} and len(run) >= fence[2]:
            fence = None
            continue
        if not fence and line.startswith("# ") and not title:
            title = line[2:].strip()
            continue
        if not fence and (line.startswith("# ") or line.startswith("## ")):
            sections.append((line.split(" ", 1)[1].strip(), []))
            continue
        body = sections[-1][1] if sections else cover_body
        if fence:
            body.append((line, False))
        elif not line.strip() or MARKDOWN_TABLE_RULE.fullmatch(line.strip()):
            continue
        elif line.startswith("#"):
            body.append((line.lstrip("#").strip(), True))
        elif line.lstrip().startswith("|"):
            header = i + 1 < len(lines) and MARKDOWN_TABLE_RULE.fullmatch(lines[i + 1].strip()) is not None
            body.append((markdown_row(line), header))
        else:
            bold = MARKDOWN_BOLD_LINE.fullmatch(content)
            text = bold.group(1) if bold else content
            body.append((MARKDOWN_IMAGE.sub(lambda m: f"（図「{m.group(1)}」は{figure_note}）", text), bold is not None))
    out = [slide(lines_of(title, 4000, bold=True), [p for t, b in cover_body for p in lines_of(t, 1600, b)])]
    for head, body in sections:
        chunks = [body[i:i + MARKDOWN_LINES_PER_SLIDE] for i in range(0, len(body), MARKDOWN_LINES_PER_SLIDE)] or [[]]
        for n, chunk in enumerate(chunks, 1):
            name = head if len(chunks) == 1 else f"{head}（{n}/{len(chunks)}）"
            out.append(slide(lines_of(name, 3200, bold=True), [p for t, b in chunk for p in lines_of(t, 1600, b)]))
    return out


# ---------------------------------------------------------------- パッケージ

THEME = (
    DECL + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="spec-loop">'
    '<a:themeElements><a:clrScheme name="spec-loop">'
    '<a:dk1><a:srgbClr val="000000"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
    '<a:dk2><a:srgbClr val="1F2937"/></a:dk2><a:lt2><a:srgbClr val="F3F4F6"/></a:lt2>'
    '<a:accent1><a:srgbClr val="2563EB"/></a:accent1><a:accent2><a:srgbClr val="DC2626"/></a:accent2>'
    '<a:accent3><a:srgbClr val="16A34A"/></a:accent3><a:accent4><a:srgbClr val="CA8A04"/></a:accent4>'
    '<a:accent5><a:srgbClr val="7C3AED"/></a:accent5><a:accent6><a:srgbClr val="0891B2"/></a:accent6>'
    '<a:hlink><a:srgbClr val="2563EB"/></a:hlink><a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink>'
    '</a:clrScheme><a:fontScheme name="spec-loop">'
    '<a:majorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
    '<a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
    '</a:fontScheme><a:fmtScheme name="spec-loop">'
    '<a:fillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3 + '</a:fillStyleLst>'
    '<a:lnStyleLst>' + '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>' * 3
    + '</a:lnStyleLst>'
    '<a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3 + '</a:effectStyleLst>'
    '<a:bgFillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3 + '</a:bgFillStyleLst>'
    '</a:fmtScheme></a:themeElements></a:theme>'
)

MASTER = (
    DECL + f"<p:sldMaster {NS}><p:cSld>"
    '<p:bg><p:bgPr><a:solidFill><a:schemeClr val="bg1"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
    f"<p:spTree>{GROUP}</p:spTree></p:cSld>"
    '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
    'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
    '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
    '<p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="3200"/></a:lvl1pPr></p:titleStyle>'
    '<p:bodyStyle><a:lvl1pPr><a:defRPr sz="2000"/></a:lvl1pPr></p:bodyStyle>'
    '<p:otherStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:otherStyle></p:txStyles>'
    "</p:sldMaster>"
)

LAYOUT = (
    DECL + f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank">'
    f"<p:spTree>{GROUP}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"
)


def rels(items: list[tuple[str, str]], external: tuple[str, str] | None = None) -> str:
    """`external` は (型, 行き先) で、最後の関係として `TargetMode="External"` で足す（質問の頁のリンク。#1100）。"""
    body = "".join(
        f'<Relationship Id="rId{i}" Type="{t}" Target="{target}"/>'
        for i, (t, target) in enumerate(items, 1)
    )
    if external is not None:
        body += (f'<Relationship Id="rId{len(items) + 1}" Type="{external[0]}" Target="{attribute(external[1])}" '
                 'TargetMode="External"/>')
    return (DECL + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + body + "</Relationships>")


def package(slides: list[str], title: str, links: list[str | None] | None = None) -> list[tuple[str, str]]:
    """(zip の中のパス, 中身) を、書く順に返す。`links` はスライドごとのリンクの行き先（無ければ None）。"""
    n = len(slides)
    types = (
        DECL + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/ppt/presentation.xml" ContentType="{CT}.presentationml.presentation.main+xml"/>'
        f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="{CT}.presentationml.slideMaster+xml"/>'
        f'<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="{CT}.presentationml.slideLayout+xml"/>'
        f'<Override PartName="/ppt/theme/theme1.xml" ContentType="{CT}.theme+xml"/>'
        f'<Override PartName="/ppt/presProps.xml" ContentType="{CT}.presentationml.presProps+xml"/>'
        f'<Override PartName="/ppt/viewProps.xml" ContentType="{CT}.presentationml.viewProps+xml"/>'
        f'<Override PartName="/ppt/tableStyles.xml" ContentType="{CT}.presentationml.tableStyles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        f'<Override PartName="/docProps/app.xml" ContentType="{CT}.extended-properties+xml"/>'
        + "".join(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="{CT}.presentationml.slide+xml"/>'
                  for i in range(1, n + 1))
        + "</Types>"
    )
    root_rels = rels([
        (f"{REL}/officeDocument", "ppt/presentation.xml"),
        ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"),
        (f"{REL}/extended-properties", "docProps/app.xml"),
    ])
    fixed = [
        (f"{REL}/slideMaster", "slideMasters/slideMaster1.xml"),
        (f"{REL}/presProps", "presProps.xml"),
        (f"{REL}/viewProps", "viewProps.xml"),
        (f"{REL}/theme", "theme/theme1.xml"),
        (f"{REL}/tableStyles", "tableStyles.xml"),
    ]
    pres_rels = rels(fixed + [(f"{REL}/slide", f"slides/slide{i}.xml") for i in range(1, n + 1)])
    sld_ids = "".join(f'<p:sldId id="{255 + i}" r:id="rId{len(fixed) + i}"/>' for i in range(1, n + 1))
    presentation = (
        DECL + f'<p:presentation {NS} saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f"<p:sldIdLst>{sld_ids}</p:sldIdLst>"
        f'<p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/><p:notesSz cx="6858000" cy="9144000"/>'
        "</p:presentation>"
    )
    core = (
        DECL + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{clean(title)}</dc:title><dc:creator>spec-loop req-loop</dc:creator></cp:coreProperties>"
    )
    app = (
        DECL + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        f"<Application>spec-loop</Application><Slides>{n}</Slides></Properties>"
    )
    layout_rel = rels([(f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml")])
    parts = [
        ("[Content_Types].xml", types),
        ("_rels/.rels", root_rels),
        ("docProps/core.xml", core),
        ("docProps/app.xml", app),
        ("ppt/presentation.xml", presentation),
        ("ppt/_rels/presentation.xml.rels", pres_rels),
        ("ppt/presProps.xml", DECL + f"<p:presentationPr {NS}/>"),
        ("ppt/viewProps.xml", DECL + f"<p:viewPr {NS}/>"),
        ("ppt/tableStyles.xml", DECL + '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                                       'def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>'),
        ("ppt/theme/theme1.xml", THEME),
        ("ppt/slideMasters/slideMaster1.xml", MASTER),
        ("ppt/slideMasters/_rels/slideMaster1.xml.rels",
         rels([(f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml"), (f"{REL}/theme", "../theme/theme1.xml")])),
        ("ppt/slideLayouts/slideLayout1.xml", LAYOUT),
        ("ppt/slideLayouts/_rels/slideLayout1.xml.rels",
         rels([(f"{REL}/slideMaster", "../slideMasters/slideMaster1.xml")])),
    ]
    layout = [(f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml")]
    for i, body in enumerate(slides, 1):
        link = links[i - 1] if links else None
        parts.append((f"ppt/slides/slide{i}.xml", body))
        parts.append((f"ppt/slides/_rels/slide{i}.xml.rels",
                      layout_rel if link is None else rels(layout, (f"{REL}/hyperlink", link))))
    return parts


def build(rows: list[dict[str, str]], title: str, subtitle: str,
          focus: list[dict[str, str]] | None = None, links: dict[str, str] | None = None,
          groups: list[tuple[str, list[dict[str, str]]]] | None = None,
          label: str = LINK_LABEL, appearance_note: bool = True, appearance_from: str | None = None) -> list[tuple[str, str]]:
    note = (links is not None or groups is not None) and appearance_note
    note_text = APPEARANCE_NOTE if appearance_from is None else APPEARANCE_FROM_NOTE.format(appearance_from)
    links = links or {}
    head = [cover(title, subtitle, rows, note, note_text)] + ([focus_slide(focus)] if focus else [])
    if groups is None:
        front = head + index_slides(rows)
        question_links = [links.get(r["No"].strip()) for r in rows]
        slides = front + [question_slide(r, link, label) for r, link in zip(rows, question_links)]
        return package(slides, title, [None] * len(front) + question_links)
    ordered = [row for _, members in groups for row in members]
    front = head + index_slides(ordered, [name for name, members in groups for _ in members])
    slides, slide_links = list(front), [None] * len(front)
    for name, members in groups:
        slides.append(group_slide(name, len(members)))
        slide_links.append(None)
        for row in members:
            link = links.get(row["No"].strip())
            slides.append(question_slide(row, link, label))
            slide_links.append(link)
    return package(slides, title, slide_links)


def read_links(path: Path, rows: list[dict[str, str]]) -> tuple[dict[str, str], str | None]:
    """(`--links` の表, 問題) を返す。問題があれば表は空。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return {}, f"--links の {path} を JSON として読めない（{type(e).__name__}）"
    if not isinstance(data, dict):
        return {}, f"--links の {path} が JSON のオブジェクトでない（鍵が質問の番号、値がリンク）"
    shown = {row["No"].strip() for row in rows}
    missing = [n for n in data if n not in shown]
    if missing:
        return {}, f"--links の {', '.join(n or '（空）' for n in missing)} は資料に載る行に無い（反映済みか、表に無い）"
    # 空かは XML に書けない文字を外した後で見る（制御文字だけのリンクが空の関係の行き先になる。#1100 の 1 パス目）
    empty = [n for n, v in data.items() if not isinstance(v, str) or not INVALID_XML.sub("", v).strip()]
    if empty:
        return {}, f"--links の {', '.join(empty)} のリンクが空か文字列でない"
    return {n: v.strip() for n, v in data.items()}, None


def read_groups(path: Path, rows: list[dict[str, str]]) -> tuple[list[tuple[str, list[dict[str, str]]]], str | None]:
    """(`--groups` のまとまり（名前, 行）の並び, 問題) を返す。問題があれば並びは空。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return [], f"--groups の {path} を JSON として読めない（{type(e).__name__}）"
    if not isinstance(data, dict):
        return [], f"--groups の {path} が JSON のオブジェクトでない（鍵がまとまりの名前、値が質問の番号の並び）"
    by_no = {row["No"].strip(): row for row in rows}
    seen: set[str] = set()
    out: list[tuple[str, list[dict[str, str]]]] = []
    for name, numbers in data.items():
        if not INVALID_XML.sub("", name).strip():
            return [], "--groups にまとまりの名前が空のものがある"
        if not isinstance(numbers, list) or not numbers or not all(isinstance(n, str) for n in numbers):
            return [], f"--groups の {name} の値が、質問の番号の空でない並びでない"
        members = []
        for number in numbers:
            number = number.strip()
            if number not in by_no:
                return [], f"--groups の {name} の {number or '（空）'} は資料に載る行に無い（反映済みか、表に無い）"
            if number in seen:
                return [], f"--groups の {number} が 2 つのまとまりに入っている"
            seen.add(number)
            members.append(by_no[number])
        out.append((name.strip(), members))
    missing = [no for no in by_no if no not in seen]
    if missing:
        return [], f"--groups のどのまとまりにも無い載る行: {', '.join(missing)}"
    return out, None


def write(parts: list[tuple[str, str]], out: Path) -> None:
    """一時ファイルに書いてから置き換える（途中で失敗しても既存の出力は残る）。"""
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=f".{out.name}.", suffix=".tmp")
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for name, body in parts:
                info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                # 画像の部品（バイト列。提案書・仕様書の図。#1289）はそのまま、XML は UTF-8 に
                z.writestr(info, body if isinstance(body, bytes) else body.encode("utf-8"))
        os.replace(tmp, out)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


# ---------------------------------------------------------------- 入口

def parse(argv: list[str]) -> tuple[Path, Path, str, str, list[str] | None, Path | None, Path | None, str | None, bool, str | None] | None:
    args, opts = [], {"--title": "レビュー会の確認事項", "--subtitle": "", "--focus": None, "--links": None, "--groups": None,
                      "--link-label": None, "--appearance-from": None}
    no_note = False
    it = iter(argv)
    for a in it:
        if a == "--no-appearance-note":
            if no_note:
                return None  # 2 度書いた——ほかの口と同じく断る
            no_note = True
        elif a in opts:
            value = next(it, None)
            if value is None:
                return None
            if a in ("--focus", "--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:
                return None  # 2 度目の --focus・--links・--groups・--link-label・--appearance-from で前の値を黙って捨てない（#1042 の 1 パス目・#1100・#1082・#1617・#1614）
            opts[a] = value
        elif a.startswith("--"):
            return None
        else:
            args.append(a)
    if len(args) != 2:
        return None
    focus = None if opts["--focus"] is None else [n.strip() for n in opts["--focus"].split(",")]
    links = None if opts["--links"] is None else Path(opts["--links"])
    groups = None if opts["--groups"] is None else Path(opts["--groups"])
    return (Path(args[0]), Path(args[1]), opts["--title"], opts["--subtitle"], focus, links, groups, opts["--link-label"], no_note,
            opts["--appearance-from"])


def main(argv: list[str]) -> int:
    parsed = parse(argv)
    if parsed is None:
        print(__doc__.splitlines()[2] if __doc__ else
              f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）", file=sys.stderr)
        return 2
    src, out, title, subtitle, numbers, links_path, groups_path, label, no_note, appearance_from = parsed
    # 対の口が無い・空のラベルは引数の誤り（2）——表を読む前に断る（列検査を通らない表でも 1 にしない。#1617 の /code-review 1 パス目）
    if label is not None and links_path is None:
        print(f"{src}: --link-label は --links と一緒に渡す（リンクの段落が無い）。PPTX を作らない", file=sys.stderr)
        return 2
    if label is not None and not INVALID_XML.sub("", label).strip():
        print(f"{src}: --link-label が空。PPTX を作らない", file=sys.stderr)
        return 2
    if no_note and links_path is None and groups_path is None:
        print(f"{src}: --no-appearance-note は --links か --groups と一緒に渡す（注記は足さない）。PPTX を作らない", file=sys.stderr)
        return 2
    if appearance_from is not None:  # 見た目の出どころ（#1614）——注記を出す会でだけ効き、注記を消す口とは並ばない
        if links_path is None and groups_path is None:
            print(f"{src}: --appearance-from は --links か --groups と一緒に渡す（注記は足さない）。PPTX を作らない", file=sys.stderr)
            return 2
        if no_note:
            print(f"{src}: --appearance-from と --no-appearance-note は一緒に渡さない（注記を出すか出さないか決まらない）。PPTX を作らない", file=sys.stderr)
            return 2
        if not INVALID_XML.sub("", appearance_from).strip():
            print(f"{src}: --appearance-from が空。PPTX を作らない", file=sys.stderr)
            return 2
    problem = qa.misspelled(src)
    if problem:  # 区別しないファイルシステムでだけ開ける綴り違いの表から作らない（#514）
        print(f"{problem}。PPTX を作らない", file=sys.stderr)
        return 2
    # **出力先が入力の表そのものなら書かない**——置き換えで正本の表が PPTX になり、戻せない。
    if out.exists() and src.exists() and out.samefile(src):
        print(f"{out}: 入力の表と同じファイルなので書かない", file=sys.stderr)
        return 2
    if qa.is_internal(src):
        print(f"{src}: 内部の層の表なので PPTX を作らない（資料に載せるのは共有の表 shared/qa.csv だけ）", file=sys.stderr)
        return 2
    code, lines, rows = read_pending(src)
    if code:
        for line in lines:
            print(line, file=sys.stderr)
        print(f"{src}: 列検査を通らないので PPTX を作らない", file=sys.stderr)
        return code
    focus = None
    if numbers is not None:
        focus, problem = pick_focus(rows, numbers)
        if problem:
            print(f"{src}: {problem}。PPTX を作らない", file=sys.stderr)
            return 2
    links = None
    if links_path is not None:
        links, problem = read_links(links_path, rows)
        if problem:
            print(f"{src}: {problem}。PPTX を作らない", file=sys.stderr)
            return 2
    groups = None
    if groups_path is not None:
        groups, problem = read_groups(groups_path, rows)
        if problem:
            print(f"{src}: {problem}。PPTX を作らない", file=sys.stderr)
            return 2
    try:
        write(build(rows, title, subtitle, focus, links, groups,
                    LINK_LABEL if label is None else label.strip(), not no_note,
                    None if appearance_from is None else appearance_from.strip()), out)
    except OSError as e:
        print(f"{out}: 書けない（{e.strerror}）。既存の出力には触っていない", file=sys.stderr)
        return 3
    settled = sum(qa.is_provisional(row) for row in rows)
    picked = f"・今回の会で決めたい問 {len(focus)} 問" if focus else ""
    picked += f"・{'モック' if label is None else label.strip()}へのリンク {len(links)} 問" if links else ""
    picked += "・見た目の注記なし" if no_note else ""
    picked += f"・見た目の出どころ {appearance_from.strip()}" if appearance_from is not None else ""
    picked += f"・まとまり {len(groups)}" if groups else ""
    print(f"{out}: 質問 {len(rows)} 件を載せた（回答待ち・未反映 {len(rows) - settled} 件・暫定の回答 {settled} 件{picked}）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）。トレースバックの 1（違反）に化けさせない（#286）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
