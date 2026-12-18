#!/usr/bin/env python3
"""`qa-to-pptx.py` の回帰テスト。

    python3 scripts/test-qa-to-pptx.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-qa-csv.py` と同じ形。

見るもの:

1. **PPTX の部品が揃い、どれも XML として読める**——`[Content_Types].xml` が先頭、
   すべての関係（`.rels`）の行き先が実在し、すべてのスライドに型の宣言がある。
2. **回答待ち・未反映・暫定反映の行がすべて載り、反映済みの行は載らない**——番号・質問・選択肢を、
   **段落の単位で**当てる（選択肢が 1 段落に潰れていても部分一致では通ってしまうので）。
3. **XML に書けない文字で壊れない**（`&` `<` `"` と制御文字）。**改行でない改行
   （U+2028）で段落を割らない。**
4. **列検査を通らない表からは作らず、既存の出力に触らない。** 引数の誤り・読めない表は 2、
   書けない出力先は 3 で、**一時ファイルを残さない。**
5. **出力が入力と引数だけで決まる**——時刻をまたいで 2 回作り、バイトが一致する。
6. **リポジトリの外で単体で動く**——2 本のスクリプトだけを一時ディレクトリに写し、`python3 -I` で走らせる。
7. **`--focus` の「今回の会で決めたい問」**（#1042）——表紙の次の 1 枚に、渡した番号だけを渡した順に載せ、
   残りの枚は `--focus` 無しと同じ。資料に載らない番号・表に無い番号・重複・空・上限を超える数・2 度書いた `--focus` は 2 で、
   既存の出力に触らない。値の無い `--focus` も 2。
   内部の表は `--focus` があっても 2。
8. **想定外の例外（128KB 超のセルの `csv.Error`）も 2 で、既存の出力に触らず、トレースバックの 1 にしない**。
   `-OO`（docstring が無い）で引数なしに呼んでも使い方の誤りとして 2（#286）。
9. **`--links` の質問ごとのリンク**（#1100）——渡した質問の頁の最後に「モック: <リンク>」の段落が載り、その文字のハイパーリンクが
   同じ頁の関係（`TargetMode="External"`・行き先がリンクそのもの）を指す。ほかの段落と枚は `--links` 無しと同じ。XML の特殊文字で壊れない。
   **渡さないときは、どの頁にもハイパーリンクも外を指す関係も無い**（今と同じバイトであることは周の実機確認で main の版と `cmp` した——
   テストは main の版を持たないので形で見る）。読めない・オブジェクトでない・載らない番号・空の値・文字列でない値・2 度書いた・値の無い `--links` は 2 で、
   既存の出力に触らない。
10. **`--groups` のまとめ方と見た目の注記**（#1082）——一覧はまとまりの順にまとまりの名前の行を挟んで並び、1 問 1 枚の前にまとまりごとの区切りの枚が入り、
   まとまりの中は渡した順。`--links` と一緒に渡しても、リンクは同じ質問の頁に付く。表紙には `--groups` か `--links` を渡したときだけ見た目の注記が載る。
   読めない・オブジェクトでない・載る行が漏れる・2 つのまとまりに入る・載らない番号・空のまとまり・空の名前・文字列でない番号・2 度書いた・値の無い `--groups` は 2 で、
   既存の出力に触らない。
11. **`--link-label` と `--no-appearance-note`**（#1617）——`--link-label` はリンクの段落のラベルだけを変え（前後の空白は外す）、行き先とほかの段落・枚は同じ。
   `--no-appearance-note` は `--links`・`--groups` と一緒に渡したとき表紙の注記だけを消す。対の口が無い・空のラベル（XML に書けない文字を外した後で）・2 度書いた・値の無いラベルは 2 で、既存の出力に触らない。
   **渡さなければ前と同じバイト**は、周の差分テスト（周の base の版との比べ。計画ファイル）が当てる。
12. **`--appearance-from <出どころ>`**（#1614）——`--links`・`--groups` と一緒に渡すと、表紙の注記だけが出どころを名指す文（前後の空白を外した出どころ）に変わり、ほかの段落・枚は同じ。
   対の口が無い・`--no-appearance-note` と一緒・空の出どころ（XML に書けない文字を外した後で）・2 度書いた・値が無いは 2 で、既存の出力に触らない。
   文の写しが `references/spec-scope.md` の「見た目」と一致する（screen-spec の生成器の写しは test-build-mock-design.py が突き合わせる）。
13. **下位の選択肢を持つ選択肢の推奨の印**（#2069）——推奨の選択肢が下位の選択肢（`C: <親の文>（<何を決めるか>: C1: … ／ C2: …）`）を持つなら、
   「（推奨）」は親の文の直後・下位の括弧の前に 1 つだけ付く。原本（`references/qa-csv.md`）の「例」の行（本文から読む）・親の文と下位の文の入れ子の括弧・
   推奨でない選択肢の下位（印も太字も付かない）・形に合わない括弧（末尾に付く）・下位の形の組が 2 つ（最初の組の前）を試料で当てる。
   **性質のテスト**（標準ライブラリの `random`。seed は出力の 1 行目に出す）: I4——下位の形（`<ラベル>1: `）を含まない選択肢では印を付けた文が `<選択肢>（推奨）`（前と同じ式）、
   I1——下位の括弧を組んだ選択肢では印が親の文の直後に入る、I4 の近い形——下位の形に近いが合わない括弧（`NEAR_MISSES`。下位が 1 つ・ラベルの違い・区切りや空白の違い・半角の括弧・入れ子の中だけ・閉じが無い・2 つ目が 1 つ目より前だけ）を足した選択肢では印が末尾に付く。
   落ちた seed は環境変数 `QA_PPTX_PROPERTY_SEED` に渡して走らせ直す。原本の例の行が読めなければ、名前のついた check（`原本の例の行を読める`）で落ちる。**下位を書かない行の資料が前と同じバイト**は、周の差分テスト（周の base の版との比べ。計画ファイル）が当てる。

**見ないもの**: PowerPoint・LibreOffice で開けること（CI に無い。周の検証で手で当てる）、
文字がはみ出さないこと（本体の docstring の「守らないもの」）。

**このテストは実環境を触らない。** 試料と出力はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**壊したのに全部の観測が期待どおりなら失格**とする。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import contextlib
import csv
import importlib.util
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
SCRIPT = SCRIPTS / "qa-to-pptx.py"
CHECKER = SCRIPTS / "check-qa-csv.py"

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
HEADER = ["No", "起票元", "質問", "選択肢", "推奨", "推奨の理由", "回答", "反映先", "状態", "費用への影響"]

ODD_QUESTION = "特殊文字 & <タグ> \"引用\"\x0b は？ 同じ段落"
ROWS = [
    ["Q-001", "要求確定（決定表）", "シルバー会員で 10000 円未満のとき、割引は？",
     "A: 割引なし（0%） / B: 3% 割引", "A", "差をはっきりさせる", "A（業務部が回答）", "決定表 4 行目", "反映済み", ""],
    ["Q-002", "仕様レビュー（Red Team）", "決済の途中で通信が切れたとき、注文は？",
     "A: 取り消す / B: 決済待ちで残す", "B", "問い合わせを減らす", "未回答", "—", "確認中", ""],
    ["Q-003", "要求確定", "回答済みだが未反映の質問",
     "A: はい / B: いいえ / C: 保留", "C", "急がない", "B（業務部が回答）", "—", "確認中", ""],
    ["Q-004", "実現性・コスト", ODD_QUESTION,
     "A: はい & 続ける / B: <いいえ>", "なし", "見積り待ち & <確認>", "未回答", "—", "確認中", "B は月額が約 2 倍"],
    ["Q-005", "要求確定", "2 行の質問の 1 行目\n2 行目",
     "A: 一 / B: 二", "なし", "事実の確認", "未回答", "—", "確認中", ""],
    ["Q-006", "要求確定", "暫定で採った質問",
     "A: 上限なし / B: 5000 円まで", "A", "上限の説明が手間", "A（暫定で採用。業務部 2026-10-21 の指示）", "決定表 7 行目", "暫定反映", ""],
    # `反映済み` で `回答` に「暫定で採用」と書いた行（#366 の実データの形）。暫定は状態だけで決まるので確定の行——載らない（#404）
    ["Q-007", "要求確定", "文言だけ暫定の質問",
     "A: 可 / B: 不可", "A", "理由", "A（推奨案を暫定で採用。開発側の指示）", "決定表 9 行目", "反映済み", ""],
    # `確認中` で `回答` に「暫定で採用」と書いた行——載るが暫定ではない（未反映）。資料の段で文言の判別を見分ける試料（#404 の 2 パス目）
    ["Q-008", "要求確定", "文言だけ暫定の未反映の質問",
     "A: 月次 / B: 週次", "A", "手間", "B（暫定で採用の予定）", "—", "確認中", ""],
]
# 載る行（反映済みでない行）。暫定反映も載る（#325）
PENDING = [r for r in ROWS if r[8] != "反映済み"]
PROVISIONAL = [r for r in ROWS if r[8] == "暫定反映"]
UNSETTLED = [r for r in PENDING if r not in PROVISIONAL]
DONE = [r for r in ROWS if r[8] == "反映済み"]

# 下位の選択肢を持つ行（#2069）——推奨の印は親の選択肢の文の直後・下位の括弧の前。原本（`references/qa-csv.md`）の「例」の行は
# 本文から読む（Issue が示した失敗の行）。期待の文は原本の行から作るが、下位の括弧の何を決めるかの語 `印の形` は決め打ち——
# 原本の例の語を変えたら、ここも変える（変えなければ名前のついた check `原本の例の行を読める` が落ちる）
QA_CSV_MD = REAL_REPO / "plugins" / "spec-loop" / "references" / "qa-csv.md"


def read_sub_example() -> tuple[list[str], str] | str:
    """原本の「例」の下位を持つ行と、その行の推奨の印を付けた期待の文。読めなければ理由の文字列（main が名前のついた check で落とす）。"""
    try:
        lines = [line for line in QA_CSV_MD.read_text(encoding="utf-8").splitlines() if line.startswith("Q-S-002,")]
        if len(lines) != 1:
            return f"原本に `Q-S-002,` で始まる行が {len(lines)} 行"
        row = next(csv.reader([lines[0] + "\n"]))
        option = next((o for o in row[3].split(" / ") if o.startswith(f"{row[4]}: ")), None)
        if option is None or "（印の形: " not in option:
            return f"推奨 {row[4]!r} の選択肢に下位の括弧 `（印の形: ` が無い: {row[3]!r}"
        parent, subs = option.split("（印の形: ", 1)
        return row, f"{parent}（推奨）（印の形: {subs}"
    except (OSError, IndexError, StopIteration, csv.Error) as e:
        return f"例外: {type(e).__name__}: {e}"


SUB_EXAMPLE = read_sub_example()
SUB_ROWS = ([SUB_EXAMPLE[0]] if isinstance(SUB_EXAMPLE, tuple) else []) + [
    # 親の文と下位の文に全角の括弧（入れ子）——親の文の括弧の前には付けない
    ["Q-S-010", "仕様レビュー（Red Team）", "入れ子の括弧の質問", "A: いまのまま / B: 名前の後ろに「（停止）」を添える（置き場所: B1: 一覧（左） ／ B2: 詳細（右（下）））",
     "B", "理由。B を選ぶなら B1: 目に入る", "未回答", "—", "確認中", ""],
    # 推奨が A で、下位を持つ C には印も太字も付かない
    ["Q-S-011", "仕様レビュー（Red Team）", "推奨でない下位の質問", "A: 出さない / C: 印を添えて出す（印の形: C1: 後ろ ／ C2: 前）",
     "A", "理由。C を選ぶなら C1: 崩れない", "未回答", "—", "確認中", ""],
    # 下位の形に合わない（下位が 1 つだけ・何を決めるかの後ろが下位のラベルでない）——末尾に付ける
    ["Q-S-012", "仕様レビュー（Red Team）", "形に合わない括弧の質問", "A: 印を添える（形: A1: 後ろ） / B: 棚（旧名: X1: の棚 ／ X2: も可）",
     "A", "理由", "未回答", "—", "確認中", ""],
    ["Q-S-013", "仕様レビュー（Red Team）", "形に合わない括弧の質問 2", "A: 印を添える（形: A1: 後ろ） / B: 棚（旧名: X1: の棚 ／ X2: も可）",
     "B", "理由", "未回答", "—", "確認中", ""],
    # 何を決めるかの文に全角の括弧——下位の括弧の前に付ける（#2069 の /code-review 1 パス目）
    ["Q-S-014", "仕様レビュー（Red Team）", "何を決めるかに括弧の質問", "A: 出さない / C: 出す（印の形（文字）: C1: 後ろ ／ C2: 前）",
     "C", "理由。C を選ぶなら C1: 崩れない", "未回答", "—", "確認中", ""],
    # 2 つ目の下位が入れ子の括弧の中にしか無い・下位のラベルが親のラベルでない——下位と読まずに末尾に付ける
    ["Q-S-015", "仕様レビュー（Red Team）", "入れ子の中の 2 つ目の質問", "A: 出さない / C: 親（印の形: C1: x（y ／ C2: z））",
     "C", "理由", "未回答", "—", "確認中", ""],
    ["Q-S-016", "仕様レビュー（Red Team）", "ラベルの違う下位の質問", "A: 出さない / C: 親（形: A1: a ／ C2: b）",
     "C", "理由", "未回答", "—", "確認中", ""],
    # 下位の形の組が 2 つ——印は最初の組の前に 1 つだけ（#2069 の Verifier 2 パス目の指摘）
    ["Q-S-017", "仕様レビュー（Red Team）", "下位の形が 2 組の質問", "A: 出さない / C: 親（補足: C1: の場合 ／ C2: の場合）（印の形: C1: a ／ C2: b）",
     "C", "理由", "未回答", "—", "確認中", ""],
]
SUB_EXPECTED = ([SUB_EXAMPLE[1]] if isinstance(SUB_EXAMPLE, tuple) else []) + [
    "B: 名前の後ろに「（停止）」を添える（推奨）（置き場所: B1: 一覧（左） ／ B2: 詳細（右（下）））",
    "A: 出さない（推奨）",
    "A: 印を添える（形: A1: 後ろ）（推奨）",
    "B: 棚（旧名: X1: の棚 ／ X2: も可）（推奨）",
    "C: 出す（推奨）（印の形（文字）: C1: 後ろ ／ C2: 前）",
    "C: 親（印の形: C1: x（y ／ C2: z））（推奨）",
    "C: 親（形: A1: a ／ C2: b）（推奨）",
    "C: 親（推奨）（補足: C1: の場合 ／ C2: の場合）（印の形: C1: a ／ C2: b）",
]
# `--focus` の試料（#1042）——2 行の質問・推奨なし・暫定の行を混ぜ、番号の順と違う順に渡す
FOCUS = ["Q-005", "Q-002", "Q-006"]
FOCUS_EXPECTED = ["今回の会で決めたい問",
                  "1. Q-005  2 行の質問の 1 行目  ［推奨なし］",
                  "2. Q-002  決済の途中で通信が切れたとき、注文は？  ［推奨 B］",
                  "3. Q-006（暫定）  暫定で採った質問  ［推奨 A］"]
# 拒む形: 反映済み・表に無い・重複・空・空の要素・上限（3）を超える
FOCUS_REJECTED = ["Q-001", "Q-999", "Q-002,Q-002", "", "Q-002,", "Q-002,Q-003,Q-004,Q-005"]
# `--links` の試料（#1100）——モックのリンクと、XML の特殊文字・制御文字を含むリンク
ODD_LINK = 'm.html?a=1&b=<2>#"x"\x01'
LINKS = {"Q-002": "../mock/v1/index.html#screen=S-004", "Q-006": ODD_LINK}
LINKS_EXPECTED = {
    "Q-002（仕様レビュー（Red Team））": [("モック: ../mock/v1/index.html#screen=S-004", "../mock/v1/index.html#screen=S-004", "External")],
    "Q-006（要求確定）": [("モック: " + ODD_LINK.replace("\x01", ""), ODD_LINK.replace("\x01", ""), "External")],
    "<external>": 2,
}
# 拒む形（ファイルの中身）: JSON でない・オブジェクトでない・反映済みの番号・表に無い番号・空の値・文字列でない値
LINKS_REJECTED = ["{", '["Q-002"]', '{"Q-001": "x"}', '{"Q-999": "x"}', '{"Q-002": "  "}', '{"Q-002": 1}', '{"Q-002": "\\u0001 "}']
# `--groups` の試料（#1082）——表の順と違う順に、2 つのまとまりへ載る行を全部入れる
GROUPS = {"画面 S-001 受注一覧": ["Q-005", "Q-002"], "通知": ["Q-006", "Q-003", "Q-004", "Q-008"]}
GROUPS_ORDER = ["画面 S-001 受注一覧", "Q-005（要求確定）", "Q-002（仕様レビュー（Red Team））",
                "通知", "Q-006（要求確定）", "Q-003（要求確定）", "Q-004（実現性・コスト）", "Q-008（要求確定）"]
GROUPS_INDEX = ["一覧", "【画面 S-001 受注一覧】", "Q-005", "Q-002", "【通知】", "Q-006（暫定）", "Q-003", "Q-004", "Q-008"]
GROUPS_REJECTED = [
    "{", '["Q-002"]',
    '{"a": ["Q-005", "Q-002"], "b": ["Q-006", "Q-003", "Q-004"]}',                       # Q-008 が漏れる
    '{"a": ["Q-005", "Q-002"], "b": ["Q-006", "Q-003", "Q-004", "Q-008", "Q-002"]}',     # 2 つのまとまりに入る
    '{"a": ["Q-005", "Q-002", "Q-999"], "b": ["Q-006", "Q-003", "Q-004", "Q-008"]}',     # 表に無い
    '{"a": ["Q-005", "Q-002", "Q-001"], "b": ["Q-006", "Q-003", "Q-004", "Q-008"]}',     # 反映済み
    '{"a": ["Q-005", "Q-002", "Q-006", "Q-003", "Q-004", "Q-008"], "b": []}',            # 空のまとまり
    '{" ": ["Q-005", "Q-002", "Q-006", "Q-003", "Q-004", "Q-008"]}',                     # 空の名前
    '{"a": ["Q-005", "Q-002", "Q-006", "Q-003", "Q-004", "Q-008", 1]}',                  # 文字列でない番号
]
NOTE = "確かめるのは項目・操作・遷移で、見た目（色・余白・フォント）は確かめる対象ではない"
# `--link-label`・`--no-appearance-note` の拒む形（#1617）。`{links}`・`{groups}` は正しい JSON のパスに置き換える
OPTION_REJECTED = [
    ["--link-label", "サイト"],                                          # --links が無い
    ["--groups", "{groups}", "--link-label", "サイト"],                  # --links が無い（--groups だけ）
    ["--links", "{links}", "--link-label", "  "],                        # 空のラベル
    ["--links", "{links}", "--link-label", "\x01 "],                    # XML に書けない文字を外すと空
    ["--links", "{links}", "--link-label", "a", "--link-label", "b"],    # 2 度書いた
    ["--links", "{links}", "--link-label"],                              # 値が無い
    ["--no-appearance-note"],                                            # --links も --groups も無い
    ["--focus", "Q-002", "--no-appearance-note"],                        # --focus だけ
    ["--links", "{links}", "--no-appearance-note", "--no-appearance-note"],  # 2 度書いた
    # `--appearance-from` の拒む形（#1614）
    ["--appearance-from", "デザインシステム x"],                                         # --links も --groups も無い
    ["--links", "{links}", "--appearance-from", "x", "--no-appearance-note"],         # 注記を消す口と一緒
    ["--links", "{links}", "--appearance-from", "  "],                                # 空の出どころ
    ["--groups", "{groups}", "--appearance-from", "\x01 "],                         # XML に書けない文字を外すと空
    ["--links", "{links}", "--appearance-from", "a", "--appearance-from", "b"],      # 2 度書いた
    ["--links", "{links}", "--appearance-from"],                                      # 値が無い
]
FROM = " デザインシステム org/guide@release-v1（acme-ds） "  # 見た目の出どころ（前後の空白は外す）
FROM_NOTE = "見た目は{}のもの（見た目の指摘はそちらへ）。確かめるのは項目・操作・遷移"
# 内部の層の表（qa-dev.csv）——資料に載せない（#330）
INTERNAL_ROWS = [["D-001", "仕様レビュー", "ワーカーを分けるか", "A: 分ける / B: 分けない", "B", "費用", "未回答", "—", "確認中", ""]]

# 提案書・仕様書の手書き部分の太字の行（`writing-style.md` の太字の見出しの行。#965）——`markdown_slides` が `**` を外して太字にする。
# 太字の行でない形（行の中の部分的な太字・2 つの太字・flanking で太字にならない形・コードフェンスの中）は字句のまま
BOLD_MARKDOWN = "\n".join([
    "# 提案書",
    "**表紙の太字の行**",
    "",
    "## 節",
    "**節の太字の行**",
    "",
    "- 一文の箇条。",
    "> **引用の太字の行**",
    "本文の **部分** の太字",
    "**a** と **b**",
    "** 空白の **",
    "```",
    "**フェンスの中**",
    "```",
    # 字下げは 3 個の空白まで太字の行、4 個からはコード（CommonMark）。`~~~` と引用の中のフェンスもコード（#965 の 1 パス目 CR-1）
    "  **前に空白**",
    "    **字下げのコード**",
    "~~~",
    "**チルダの中**",
    "```",
    "~~~",
    "> ```",
    "> **引用のフェンスの中**",
    "> ```",
    # 引用の中の 4 字下げはコード（#965 の 2 パス目 CR2-4）
    ">     **引用のコード**",
    # 外のフェンスは引用の中の印では閉じない・長い印は短い印では閉じない（CR2-1・CR2-3）
    "## 印の節",
    "```markdown",
    "> ```",
    "> **外のフェンスの中**",
    "```",
    "````",
    "```",
    "**長い印の中**",
    "````",
    # 引用の中で開いて閉じないフェンスは、引用が終われば閉じる（CR2-2）
    "> ~~~",
    "> 閉じないコード",
    "",
    "## 後の節",
    "**後の太字の行**",
])
BOLD_EXPECTED = [
    [("提案書", True), ("表紙の太字の行", True)],
    [("節", True), ("節の太字の行", True), ("- 一文の箇条。", False), ("引用の太字の行", True),
     ("本文の **部分** の太字", False), ("**a** と **b**", False), ("** 空白の **", False), ("**フェンスの中**", False),
     ("前に空白", True), ("    **字下げのコード**", False), ("**チルダの中**", False), ("```", False),
     ("> **引用のフェンスの中**", False), ("    **引用のコード**", False),
    ],
    [("印の節", True), ("> ```", False), ("> **外のフェンスの中**", False), ("```", False), ("**長い印の中**", False),
     ("> 閉じないコード", False)],
    [("後の節", True), ("後の太字の行", True)],
]


def marked(option: str, row: list[str]) -> bool:
    return option.split(":")[0] == row[4]

failures: list[str] = []


def check(name: str, cond: bool) -> None:
    print(f"  {'ok  ' if cond else 'FAIL'} {name}")
    if not cond:
        failures.append(name)


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert not resolved.is_relative_to(REAL_REPO), "試料が実リポジトリの内側にある"
    assert resolved.is_relative_to(Path(tempfile.gettempdir()).resolve()), "試料がテンポラリの外"


def write_csv(path: Path, rows: list[list[str]]) -> Path:
    assert_in_tmp(path)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")
    return path


def load(script: Path):
    spec = importlib.util.spec_from_file_location(f"q2p_{id(script)}_{time.time_ns()}", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(mod, *args: str) -> int:
    """本体の `main` を呼ぶ。標準出力・エラーは捨てる（集計だけ見る）。"""
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return mod.main(list(args))


def slide_paragraphs(pptx: Path) -> tuple[list[list[str]], list[str]]:
    """(スライドごとの段落の文字列, 問題の一覧) を返す。部品の検査もここで行う。"""
    problems = []
    with zipfile.ZipFile(pptx) as z:
        names = z.namelist()
        if names[0] != "[Content_Types].xml":
            problems.append(f"先頭が [Content_Types].xml でない: {names[0]}")
        trees = {}
        for name in names:
            try:
                trees[name] = ET.fromstring(z.read(name))
            except ET.ParseError as e:
                problems.append(f"XML として読めない: {name}: {e}")
        if problems:
            return [], problems
        types = trees["[Content_Types].xml"]
        declared = {o.get("PartName") for o in types if o.get("PartName")}
        for name, tree in trees.items():
            if not name.endswith(".rels"):
                continue
            base = Path(name).parent.parent  # `ppt/slides/_rels/x.rels` → `ppt/slides`
            for rel in tree:
                if rel.get("TargetMode") == "External":
                    continue  # 外を指す関係（`--links` のリンク。#1100）は部品の中に無い——行き先は `links_of` で見る
                target = os.path.normpath(base / rel.get("Target")).replace(os.sep, "/")
                if target not in names:
                    problems.append(f"関係の行き先が無い: {name} → {target}")
        slides = sorted((n for n in names if n.startswith("ppt/slides/slide")),
                        key=lambda n: int(n.removeprefix("ppt/slides/slide").removesuffix(".xml")))
        out = []
        for name in slides:
            if f"/{name}" not in declared:
                problems.append(f"型の宣言が無い: {name}")
            out.append(["".join(t.text or "" for t in p.iter(f"{A}t")) for p in trees[name].iter(f"{A}p")])
        pres = trees["ppt/presentation.xml"]
        ids = [e for e in pres.iter() if e.tag.endswith("}sldId")]
        if len(ids) != len(slides):
            problems.append(f"sldIdLst が {len(ids)} 件、スライドが {len(slides)} 件")
    return out, problems


R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def links_of(pptx: Path) -> dict[str, object]:
    """スライドごとの（題の 1 段落目 → [(ハイパーリンクの段落の文字, 関係の行き先, 外か)]）と、外を指す関係の総数。"""
    out: dict[str, object] = {}
    external = 0
    with zipfile.ZipFile(pptx) as z:
        names = z.namelist()
        for name in names:
            if not (name.startswith("ppt/slides/slide") and name.endswith(".xml")):
                continue
            tree = ET.fromstring(z.read(name))
            rels_name = f"ppt/slides/_rels/{name.rsplit('/', 1)[1]}.rels"
            rels = {r.get("Id"): r for r in ET.fromstring(z.read(rels_name))} if rels_name in names else {}
            external += sum(r.get("TargetMode") == "External" for r in rels.values())
            found = []
            for para in tree.iter(f"{A}p"):
                for run in para.iter(f"{A}r"):
                    for click in run.iter(f"{A}hlinkClick"):
                        rel = rels.get(click.get(f"{R}id"))
                        text = "".join(t.text or "" for t in para.iter(f"{A}t"))
                        found.append((text, None if rel is None else rel.get("Target"),
                                      None if rel is None else rel.get("TargetMode")))
            if found:
                first = next(("".join(t.text or "" for t in p.iter(f"{A}t")) for p in tree.iter(f"{A}p")), "")
                out[first] = found
    out["<external>"] = external
    return out


def runs_of(slide_xml: str) -> list[tuple[str, bool]]:
    """スライドの XML の段落ごとの (文字列, 太字か)。空の段落は飛ばす。"""
    out = []
    for p in ET.fromstring(slide_xml.encode("utf-8")).iter(f"{A}p"):
        rs = list(p.iter(f"{A}r"))
        if rs:
            text = "".join(t.text or "" for r in rs for t in r.iter(f"{A}t"))
            out.append((text, all(rpr.get("b") == "1" for r in rs for rpr in r.iter(f"{A}rPr"))))
    return out


def zip_tick() -> tuple[int, ...]:
    """いまの時刻を zip の時刻の刻み（秒は 2 秒単位）で返す。"""
    now = time.localtime()
    return tuple(now[:5]) + (now[5] // 2,)


@contextlib.contextmanager
def shifted_clock(seconds: float):
    """`time` の時計（`time`・`time_ns`・`localtime`・`gmtime`）を `seconds` 秒進める——実時計を待たずに zip の時刻の刻みをまたぐ（#1369）。

    進むのは、差し替えたこの 4 つを `time` モジュールの属性として呼んだときだけ（`time.localtime()`・`__import__("time").gmtime()`・
    `zipfile` が既定で刻む `time.localtime(time.time())` など）。**ほかは進まない**——`from time import localtime` で読み込み時に
    束縛した関数・`time` のほかの関数（引数なしの `time.strftime(fmt)`・`time.ctime()`・`time.asctime()` など）・`datetime` の時計。
    それを読む変異は `CLOCK_MUTATIONS` に入れて実時計で待つ（#1372）。"""
    real_time, real_ns, real_local, real_gm = time.time, time.time_ns, time.localtime, time.gmtime
    time.time = lambda: real_time() + seconds
    time.time_ns = lambda: real_ns() + int(seconds * 1_000_000_000)
    time.localtime = lambda secs=None: real_local(real_time() + seconds if secs is None else secs)
    time.gmtime = lambda secs=None: real_gm(real_time() + seconds if secs is None else secs)
    try:
        yield
    finally:
        time.time, time.time_ns, time.localtime, time.gmtime = real_time, real_ns, real_local, real_gm


# `frozen_clock` が止める時計——`shifted_clock` の 4 つに、経過時間を測る時計を足したもの（#1372）
FROZEN_CLOCKS = ("time", "time_ns", "localtime", "gmtime", "monotonic", "monotonic_ns", "perf_counter", "perf_counter_ns")


@contextlib.contextmanager
def frozen_clock(at: float):
    """`time` の時計（`FROZEN_CLOCKS`）を `at` 秒に止める（#1372）。

    止まるのは、これを `time` モジュールの属性として呼んだときだけ（`shifted_clock` と同じ）。経過時間を測る時計
    （`monotonic`・`perf_counter`）も `at` を返す——起点に意味の無い時計なので、同じ `at` なら同じ値でよい。"""
    real = {name: getattr(time, name) for name in FROZEN_CLOCKS}
    ns = int(at * 1_000_000_000)
    time.time = time.monotonic = time.perf_counter = lambda: at
    time.time_ns = time.monotonic_ns = time.perf_counter_ns = lambda: ns
    time.localtime = lambda secs=None: real["localtime"](at if secs is None else secs)
    time.gmtime = lambda secs=None: real["gmtime"](at if secs is None else secs)
    try:
        yield
    finally:
        for name, fn in real.items():
            setattr(time, name, fn)


def output_follows_clock(script: Path, base: Path) -> bool:
    """止めた時計の時刻を変えると出力が変わるか——変異が時計を読むかの動的な判定（#1372）。

    本体を毎回読み込み直し（`load`。前の生成の状態を持ち越さない）、同じ出力の名前（`out.pptx`）で別のディレクトリに 3 回作る
    ——止めた時刻 T で 2 回と、T＋`CLOCK_SHIFT` で 1 回。T の 2 回が割れるなら、止めた時計のほか（乱数・`datetime` など）で
    割れている——時計を読むとは数えない。割れなければ、T と T＋`CLOCK_SHIFT` で割れたときだけ時計を読む。出力の名前・
    呼んだ回数で割れる変異は、名前と読み込み直しで揃えるので割れない。生成が例外・非 0・出力なしで終わったら、決められない
    ——時計を読む側（赤）に倒す（決定性の観測は 0 で終わっているので、変わったのは止めた時計だけ）。"""
    at = time.time()
    outputs = []
    for n, when in enumerate((at, at, at + CLOCK_SHIFT)):
        d = base / f"frozen-{n}"
        d.mkdir(exist_ok=True)
        out = d / "out.pptx"
        try:
            mod = load(script)
            with frozen_clock(when):
                rc = run(mod, str(base / "good.csv"), str(out), "--subtitle", "2026-10-13")
        except Exception:  # noqa: BLE001
            return True
        if rc != 0 or not out.exists():
            return True
        outputs.append(out.read_bytes())
    return outputs[0] == outputs[1] and outputs[0] != outputs[2]


# 落ちた seed で走らせ直すときは環境変数 `QA_PPTX_PROPERTY_SEED` に渡す（既定は実行ごとに変える）
PROPERTY_SEED = int(os.environ.get("QA_PPTX_PROPERTY_SEED") or random.randrange(2 ** 32))
PROPERTY_CASES = 300
# 選択肢の文の材料——全角の括弧（対応の取れないものも）・鉤括弧・下位の区切り・ラベルの形・数字・非 ASCII・空白
PROPERTY_TOKENS = ["（", "）", "「", "」", "【", "】", " ／ ", "／", " ", ": ", "A", "B", "C", "1", "2", "C1", "C2", "A1",
                   "停止", "形", "é", "x", "0%", "（停止）", "「（停止）」", "（0%）"]
# 親の文の材料——括弧は対応の取れた組だけ（開いたままの括弧は下位の括弧を外側でなくする）。閉じだけは混ぜる
PARENT_TOKENS = [t for t in PROPERTY_TOKENS if t not in ("（", "C1", "A1")] + ["（停止）", "（左（右））"]


def property_I4(mod) -> object:
    """I4（等価性）: 下位の形（`<ラベル>1: `）を含まない任意の選択肢の文 x で、印を付けた文 == `x + "（推奨）"`（旧い式）。
    反例があれば最初の 1 件を返す。"""
    rng = random.Random(PROPERTY_SEED)
    tried = 0
    while tried < PROPERTY_CASES:
        label = rng.choice("ABC")
        text = f"{label}: " + "".join(rng.choice(PROPERTY_TOKENS) for _ in range(rng.randint(1, 14)))
        if f"{label}1: " in text:
            continue
        tried += 1
        try:
            got = mod.marked_option(text, label)
        except Exception as e:  # noqa: BLE001
            return (text, f"例外: {type(e).__name__}")
        if got != f"{text}（推奨）":
            return (text, got)
    return True


def property_I1(mod) -> object:
    """I1（位置）: 親の文 p（下位の形を含まず、開きの括弧は対応が取れる）と下位の括弧 s を組んだ `p + s` で、
    印を付けた文 == `p + "（推奨）" + s`。反例があれば最初の 1 件を返す。"""
    rng = random.Random(PROPERTY_SEED + 1)
    tried = 0
    while tried < PROPERTY_CASES:
        label = rng.choice("ABC")
        parent = f"{label}: " + "".join(rng.choice(PARENT_TOKENS) for _ in range(rng.randint(1, 10)))
        if f"{label}1: " in parent:
            continue
        what = rng.choice(["", "印の形: ", "置き場所: ", "x: y: ", "印の形（文字）: ", "（左（右））: "])
        subs = " ／ ".join(f"{label}{i}: " + "".join(rng.choice(["a", "停止", "（左）", "「（停止）」", "（右（下））", " ", "é"])
                                                     for _ in range(rng.randint(1, 5)))
                          for i in range(1, rng.randint(2, 4) + 1))
        sub = f"（{what}{subs}）"
        tried += 1
        try:
            got = mod.marked_option(parent + sub, label)
        except Exception as e:  # noqa: BLE001
            return (parent + sub, f"例外: {type(e).__name__}")
        if got != f"{parent}（推奨）{sub}":
            return (parent + sub, got)
    return True


# 下位の形に近いが合わない括弧（I4 の近い形）——どれも下位と読まず、印は末尾に付く
NEAR_MISSES = [
    lambda L, o: f"（形: {L}1: a）",                              # 下位が 1 つ
    lambda L, o: f"（形: {L}1: a ／ {o}2: b）",                   # 2 つ目のラベルが親のラベルでない
    lambda L, o: f"（形: {o}1: a ／ {o}2: b）",                   # 下位のラベルが親のラベルでない
    lambda L, o: f"（形: {o}1: a ／ {L}2: b）",                   # 1 つ目のラベルが親のラベルでない
    lambda L, o: f"（置き場所 {L}1: a ／ {L}2: b）",              # 何を決めるかの後ろに `: ` が無い
    lambda L, o: f"（形: {L}1:a ／ {L}2: b）",                    # `<ラベル>1:` の後ろに空白が無い
    lambda L, o: f"（形: {L}1: a / {L}2: b）",                    # 区切りが半角の ` / `
    lambda L, o: f"（形: {L}1: a ／{L}2: b）",                    # 区切りの後ろに空白が無い
    lambda L, o: f"(形: {L}1: a ／ {L}2: b)",                     # 半角の括弧
    lambda L, o: f"（形: {L}1: a（b ／ {L}2: c））",              # 2 つ目が入れ子の括弧の中だけ
    lambda L, o: f"（形: {L}1: a ／ {L}2: b",                     # 閉じが無い
    lambda L, o: f"（形（{L}1: a ／ {L}2: b））",                 # 下位の形が入れ子の括弧の中だけ
    lambda L, o: f"（x ／ {L}2: y: {L}1: a）",                    # 2 つ目が 1 つ目より前（何を決めるかの中）だけ
]


def property_I4_near(mod) -> object:
    """I4（等価性・近い形）: 親の文 p（下位の形を含まず、開きの括弧は対応が取れる）に、下位の形に近いが合わない括弧 g（`NEAR_MISSES`）と
    任意の後ろの文 t を足した x = p + g + t で、印を付けた文 == `x + "（推奨）"`（旧い式）。反例があれば最初の 1 件を返す。"""
    rng = random.Random(PROPERTY_SEED + 2)
    tried = 0
    while tried < PROPERTY_CASES:
        label = rng.choice("ABC")
        other = rng.choice([c for c in "ABCD" if c != label])
        parent = f"{label}: " + "".join(rng.choice(PARENT_TOKENS) for _ in range(rng.randint(1, 10)))
        tail = "".join(rng.choice(["", "後", "（停止）", " "]) for _ in range(rng.randint(0, 2)))
        if f"{label}1" in parent:
            continue
        text = parent + rng.choice(NEAR_MISSES)(label, other) + tail
        tried += 1
        try:
            got = mod.marked_option(text, label)
        except Exception as e:  # noqa: BLE001
            return (text, f"例外: {type(e).__name__}")
        if got != f"{text}（推奨）":
            return (text, got)
    return True


def observe(mod, base: Path, *, cross_clock: bool = True) -> dict:
    """1 つの本体に対する観測を全部まとめる（変異テストでも同じ観測を使う）。

    `cross_clock` が真なら、決定性の観測の 2 回目の生成の前に実時計で zip の時刻の刻みをまたぐ（`CLOCK_STEP` 秒待つ）。
    偽なら待たずに、`time` の時計を `CLOCK_SHIFT` 秒進めて作り直す（`shifted_clock`）——どちらでも 2 回の生成は刻みをまたぐ（#1369）。"""
    obs: dict = {}
    # 手書き部分の太字の行（#965）——`build-proposal.py --pptx` が読む `markdown_slides` を直に呼ぶ
    try:
        obs["bold_lines"] = [runs_of(x) for x in mod.markdown_slides(BOLD_MARKDOWN, "載せていない")]
    except Exception as e:  # noqa: BLE001
        obs["bold_lines"] = f"例外: {type(e).__name__}"
    # 下位の選択肢を持つ行の推奨の印（#2069）——印の付いた段落と、太字の段落（推奨の選択肢の 1 行だけ）
    sub_out = base / "sub.pptx"
    try:
        sub_rc = run(mod, str(write_csv(base / "sub.csv", SUB_ROWS)), str(sub_out))
    except Exception as e:  # noqa: BLE001
        sub_rc = f"例外: {type(e).__name__}"
    if sub_rc == 0 and sub_out.exists():
        with zipfile.ZipFile(sub_out) as z:
            runs = [r for name in sorted(z.namelist(), key=lambda n: (len(n), n))
                    if name.startswith("ppt/slides/slide") and name.endswith(".xml")
                    for r in runs_of(z.read(name).decode("utf-8"))]
        obs["sub_marked"] = [t for t, _ in runs if "（推奨）" in t]
        obs["sub_bold_options"] = sorted(t for t, b in runs if b and t[:3] in ("A: ", "B: ", "C: "))
    else:
        obs["sub_marked"] = f"作られない（{sub_rc}）"
    # 性質のテスト（#2069。標準ライブラリの random。seed は `PROPERTY_SEED`——main が出力に出す）
    obs["property_I4"] = property_I4(mod)
    obs["property_I1"] = property_I1(mod)
    obs["property_I4_near"] = property_I4_near(mod)
    good = write_csv(base / "good.csv", ROWS)
    out = base / "out.pptx"
    obs["rc"] = run(mod, str(good), str(out), "--subtitle", "2026-10-13")
    if obs["rc"] == 0 and out.exists():
        slides, problems = slide_paragraphs(out)
        obs["problems"] = problems
        flat = [p for s in slides for p in s]
        obs["slides"] = len(slides)
        obs["pending_on_slides"] = all(
            any(p.startswith(f"{r[0]}（") for p in flat) for r in PENDING)
        obs["questions_as_paragraphs"] = all(
            all(line in flat for line in r[2].replace("\x0b", "").split("\n")) for r in PENDING)
        obs["options_as_paragraphs"] = all(
            all((f"{o}（推奨）" if marked(o, r) else o) in flat for o in r[3].split(" / ")) for r in PENDING)
        # 推奨を目立たせる（#267）——推奨の選択肢だけに「（推奨）」、理由（推奨しないなら「推奨なし」と理由）、一覧のラベル
        obs["only_recommended_marked"] = sorted(p for p in flat if p.endswith("（推奨）")) == sorted(
            f"{o}（推奨）" for r in PENDING for o in r[3].split(" / ") if marked(o, r))
        obs["reasons"] = all((f"推奨の理由: {r[5]}" if r[4] != "なし" else f"推奨なし: {r[5]}") in flat for r in PENDING)
        obs["index_recommendation"] = all(
            any(p.startswith(r[0]) and p.endswith("［推奨なし］" if r[4] == "なし" else f"［推奨 {r[4]}］") for p in flat)
            for r in PENDING)
        obs["done_absent"] = not any(r[0] in p or r[2] in p for r in DONE for p in flat)
        # 未反映と暫定を分けて書く（#325）——表紙の件数・一覧の印・各問の回答の見出し
        cover = slides[0] if slides else []
        obs["cover_counts"] = (f"回答待ち・未反映の質問: {len(UNSETTLED)} 件" in cover
                               and f"暫定の回答（反映済み・確認待ち）: {len(PROVISIONAL)} 件" in cover)
        obs["index_marks"] = sorted(p.split("  ")[0] for p in flat if "（暫定）  " in p)
        questions = [p for sl in slides if sl and sl[0].startswith("Q-") for p in sl]
        obs["answer_labels"] = sorted(p for p in questions if p.startswith(("回答（未反映）: ", "暫定の回答（反映済み・確認待ち）: ")))
        # `--focus`（#1042）——表紙の次に 1 枚だけ増え、ほかの枚は `--focus` 無しと同じ
        focused = base / "focused.pptx"
        try:
            obs["focus_rc"] = run(mod, str(good), str(focused), "--subtitle", "2026-10-13", "--focus", ",".join(FOCUS))
        except Exception as e:  # noqa: BLE001
            obs["focus_rc"] = f"例外: {type(e).__name__}"
        fslides = slide_paragraphs(focused)[0] if obs["focus_rc"] == 0 and focused.exists() else []
        obs["focus_slide"] = fslides[1] if len(fslides) > 1 else None
        obs["focus_rest_same"] = fslides[:1] + fslides[2:] == slides
        obs["plain_no_note"] = not any(NOTE in p for p in flat)
        # `--groups`（#1082）——まとまりの順・区切りの枚・一覧の名前の行・リンクは同じ質問の頁・表紙の注記
        groups_file = base / "groups.json"
        groups_file.write_text(json.dumps(GROUPS, ensure_ascii=False), encoding="utf-8")
        links_for_groups = base / "links-for-groups.json"
        links_for_groups.write_text(json.dumps(LINKS, ensure_ascii=False), encoding="utf-8")
        grouped = base / "grouped.pptx"
        try:
            obs["groups_rc"] = run(mod, str(good), str(grouped), "--subtitle", "2026-10-13", "--groups", str(groups_file),
                                   "--links", str(links_for_groups))
        except Exception as e:  # noqa: BLE001
            obs["groups_rc"] = f"例外: {type(e).__name__}"
        if obs["groups_rc"] == 0 and grouped.exists():
            gslides, gproblems = slide_paragraphs(grouped)
            obs["groups_problems"] = gproblems
            obs["groups_cover_note"] = bool(gslides) and gslides[0][-1:] == [NOTE]
            obs["groups_index"] = [p.split("  ")[0] for p in gslides[1]] if len(gslides) > 1 else None
            obs["groups_order"] = [sl[0] for sl in gslides[2:] if sl]
            obs["groups_counts"] = [sl[1] for sl in gslides[2:] if sl and not sl[0].startswith("Q-")]
            obs["groups_links"] = links_of(grouped) if not gproblems else gproblems
            gunnoted = base / "grouped-unnoted.pptx"
            try:
                obs["groups_nonote_rc"] = run(mod, str(good), str(gunnoted), "--subtitle", "2026-10-13", "--groups", str(groups_file),
                                              "--no-appearance-note")
            except Exception as e:  # noqa: BLE001
                obs["groups_nonote_rc"] = f"例外: {type(e).__name__}"
            obs["groups_nonote_absent"] = (obs["groups_nonote_rc"] == 0 and gunnoted.exists()
                                           and not any(NOTE in p for sl in slide_paragraphs(gunnoted)[0] for p in sl))
        # `--links` を渡さなければ、ハイパーリンクも外を指す関係も無い（#1100）
        obs["no_links_plain"] = links_of(out) == {"<external>": 0}
        # `--links`（#1100）——渡した質問の頁の最後に段落とハイパーリンク。ほかは --links 無しと同じ
        links_file = base / "links.json"
        links_file.write_text(json.dumps(LINKS, ensure_ascii=False), encoding="utf-8")
        linked = base / "linked.pptx"
        try:
            obs["links_rc"] = run(mod, str(good), str(linked), "--subtitle", "2026-10-13", "--links", str(links_file))
        except Exception as e:  # noqa: BLE001
            obs["links_rc"] = f"例外: {type(e).__name__}"
        if obs["links_rc"] == 0 and linked.exists():
            lslides, lproblems = slide_paragraphs(linked)
            obs["links_problems"] = lproblems
            obs["links"] = links_of(linked) if not lproblems else lproblems
            stripped = [sl[:-2] if sl and sl[-1].startswith("モック: ") and sl[-2] == "" else sl for sl in lslides]
            # 表紙の見た目の注記（#1082）は `--links` を渡したときだけ載る——外してから比べる
            obs["links_cover_note"] = bool(stripped) and stripped[0][-2:] == ["", NOTE]
            if obs["links_cover_note"]:
                stripped[0] = stripped[0][:-2]
            obs["links_rest_same"] = stripped == slides
            obs["links_last"] = sorted(sl[-1] for sl in lslides if sl and sl[-1].startswith("モック: "))
            # `--link-label`（#1617）——段落のラベルだけが変わり、リンクの行き先とほかの段落・枚は `--links` だけのときと同じ
            labeled = base / "labeled.pptx"
            try:
                obs["label_rc"] = run(mod, str(good), str(labeled), "--subtitle", "2026-10-13", "--links", str(links_file),
                                      "--link-label", " サイトの頁 ")
            except Exception as e:  # noqa: BLE001
                obs["label_rc"] = f"例外: {type(e).__name__}"
            if obs["label_rc"] == 0 and labeled.exists():
                bslides, bproblems = slide_paragraphs(labeled)
                obs["label_last"] = sorted(sl[-1] for sl in bslides if sl and sl[-1].startswith("サイトの頁: "))
                relabeled = [[("モック: " + p[len("サイトの頁: "):]) if p.startswith("サイトの頁: ") else p for p in sl] for sl in bslides]
                obs["label_rest_same"] = not bproblems and relabeled == lslides
                def targets(found: dict) -> dict:  # 頁ごとの (行き先, 種類)——段落の文字（ラベルを含む）は外して比べる
                    return {k: [tuple(link[1:]) for link in v] if k != "<external>" else v for k, v in found.items()}
                obs["label_targets"] = targets(links_of(labeled)) == targets(links_of(linked)) if not bproblems else bproblems
            # `--no-appearance-note`（#1617）——`--links`・`--groups` と一緒に渡すと表紙の注記だけが消える
            unnoted = base / "unnoted.pptx"
            try:
                obs["nonote_rc"] = run(mod, str(good), str(unnoted), "--subtitle", "2026-10-13", "--links", str(links_file),
                                       "--no-appearance-note")
            except Exception as e:  # noqa: BLE001
                obs["nonote_rc"] = f"例外: {type(e).__name__}"
            if obs["nonote_rc"] == 0 and unnoted.exists():
                nslides, nproblems = slide_paragraphs(unnoted)
                expected = [list(sl) for sl in lslides]
                if expected and expected[0][-2:] == ["", NOTE]:
                    expected[0] = expected[0][:-2]
                obs["nonote_same_but_cover"] = not nproblems and nslides == expected and not any(NOTE in p for sl in nslides for p in sl)
            # `--appearance-from`（#1614）——`--links` と一緒に渡すと表紙の注記だけが出どころを名指す文に変わる（前後の空白を外す）
            sourced = base / "sourced.pptx"
            try:
                obs["from_rc"] = run(mod, str(good), str(sourced), "--subtitle", "2026-10-13", "--links", str(links_file),
                                     "--appearance-from", FROM)
            except Exception as e:  # noqa: BLE001
                obs["from_rc"] = f"例外: {type(e).__name__}"
            if obs["from_rc"] == 0 and sourced.exists():
                fslides, fproblems = slide_paragraphs(sourced)
                expected = [list(sl) for sl in lslides]
                if expected and expected[0][-2:] == ["", NOTE]:
                    expected[0] = expected[0][:-1] + [FROM_NOTE.format(FROM.strip())]
                obs["from_same_but_cover"] = not fproblems and fslides == expected and not any(NOTE in p for sl in fslides for p in sl)
        # 決定性: 作り直してバイトを比べる。どちらの枝も zip の時刻の刻みをまたいでから作り直す（zip の時刻を固定していないと、
        # どちらの枝でもここで違う）。実時計で待つ枝（`cross_clock`）は、`shifted_clock` が進めない時計を読む変異のため（#1372）。
        # 待つのは本物の本体と `CLOCK_MUTATIONS` だけ（#1369）——1 回 2.1 秒を約 70 回待って、テストの時間のほぼ全部だった
        again = base / "again.pptx"
        first = zip_tick()
        if cross_clock:
            time.sleep(CLOCK_STEP)
            obs["crossed_clock"] = zip_tick() != first
            run(mod, str(good), str(again), "--subtitle", "2026-10-13")
        else:
            with shifted_clock(CLOCK_SHIFT):
                obs["crossed_clock"] = zip_tick() != first
                run(mod, str(good), str(again), "--subtitle", "2026-10-13")
        obs["deterministic"] = again.exists() and again.read_bytes() == out.read_bytes()

    # `--focus` で拒む形は 2 で、既存の出力に触らない（#1042）
    rejected = []
    for n, value in enumerate(FOCUS_REJECTED):
        target = base / f"focus-kept-{n}.pptx"
        target.write_bytes(b"OLD")
        try:
            rc = run(mod, str(good), str(target), "--focus", value)
        except Exception as e:  # noqa: BLE001
            rc = f"例外: {type(e).__name__}"
        rejected.append((value, rc, target.read_bytes() == b"OLD"))
    obs["focus_rejected"] = rejected
    obs["focus_no_value_rc"] = run(mod, str(good), str(base / "x.pptx"), "--focus")
    # 2 度書いた --focus は後の値で上書きせずに 2（#1042 の 1 パス目の /code-review）
    twice = base / "focus-twice.pptx"
    twice.write_bytes(b"OLD")
    obs["focus_twice"] = (run(mod, str(good), str(twice), "--focus", "Q-002", "--focus", "Q-005"),
                          twice.read_bytes() == b"OLD")
    # `--links` で拒む形は 2 で、既存の出力に触らない（#1100）
    rejected = []
    for n, body in enumerate(LINKS_REJECTED + [None]):
        source = base / f"links-bad-{n}.json"
        if body is not None:
            source.write_text(body, encoding="utf-8")  # None は読めないファイル（無い）
        target = base / f"links-kept-{n}.pptx"
        target.write_bytes(b"OLD")
        try:
            rc = run(mod, str(good), str(target), "--links", str(source))
        except Exception as e:  # noqa: BLE001
            rc = f"例外: {type(e).__name__}"
        rejected.append((body, rc, target.read_bytes() == b"OLD"))
    obs["links_rejected"] = rejected
    ok_links = base / "links-ok.json"
    ok_links.write_text(json.dumps({"Q-002": "x"}), encoding="utf-8")
    twice = base / "links-twice.pptx"
    twice.write_bytes(b"OLD")
    obs["links_twice"] = (run(mod, str(good), str(twice), "--links", str(ok_links), "--links", str(ok_links)),
                          twice.read_bytes() == b"OLD")
    obs["links_no_value_rc"] = run(mod, str(good), str(base / "x.pptx"), "--links")
    # `--groups` で拒む形は 2 で、既存の出力に触らない（#1082）
    rejected = []
    for n, body in enumerate(GROUPS_REJECTED + [None]):
        source = base / f"groups-bad-{n}.json"
        if body is not None:
            source.write_text(body, encoding="utf-8")  # None は読めないファイル（無い）
        target = base / f"groups-kept-{n}.pptx"
        target.write_bytes(b"OLD")
        try:
            rc = run(mod, str(good), str(target), "--groups", str(source))
        except Exception as e:  # noqa: BLE001
            rc = f"例外: {type(e).__name__}"
        rejected.append((body, rc, target.read_bytes() == b"OLD"))
    obs["groups_rejected"] = rejected
    ok_groups = base / "groups-ok.json"
    ok_groups.write_text(json.dumps(GROUPS, ensure_ascii=False), encoding="utf-8")
    twice = base / "groups-twice.pptx"
    twice.write_bytes(b"OLD")
    obs["groups_twice"] = (run(mod, str(good), str(twice), "--groups", str(ok_groups), "--groups", str(ok_groups)),
                           twice.read_bytes() == b"OLD")
    obs["groups_no_value_rc"] = run(mod, str(good), str(base / "x.pptx"), "--groups")
    # `--link-label`・`--no-appearance-note` で拒む形は 2 で、既存の出力に触らない（#1617）——対の口が無い・空のラベル・2 度書いた・値の無いラベル
    rejected = []
    for n, extra in enumerate(OPTION_REJECTED):
        target = base / f"option-kept-{n}.pptx"
        target.write_bytes(b"OLD")
        args = [a.replace("{links}", str(ok_links)).replace("{groups}", str(ok_groups)) for a in extra]
        try:
            rc = run(mod, str(good), str(target), *args)
        except Exception as e:  # noqa: BLE001
            rc = f"例外: {type(e).__name__}"
        rejected.append((tuple(extra), rc, target.read_bytes() == b"OLD"))
    obs["option_rejected"] = rejected

    bad = write_csv(base / "bad.csv", ROWS + [["Q-006", "未知の起票元", "q", "A: x", "A", "r", "未回答", "—", "確認中", ""]])

    # 内部の層の表を渡されたら作らない（#330）
    (base / "internal").mkdir(exist_ok=True)
    internal = write_csv(base / "internal" / "qa-dev.csv", INTERNAL_ROWS)
    internal_out = base / "internal.pptx"
    obs["internal_rc"] = run(mod, str(internal), str(internal_out))
    obs["internal_absent"] = not internal_out.exists()
    obs["internal_focus_rc"] = run(mod, str(internal), str(internal_out), "--focus", "D-001")
    kept = base / "kept.pptx"
    kept.write_bytes(b"OLD")
    obs["bad_rc"] = run(mod, str(bad), str(kept))
    obs["bad_kept"] = kept.read_bytes() == b"OLD"
    # 対の口の無い `--link-label`・`--no-appearance-note` は、列検査を通らない表でも引数の誤り（2）——表を読む前に断る（#1617 の /code-review 1 パス目）
    obs["bad_option_rc"] = (run(mod, str(bad), str(kept), "--link-label", "サイト"), run(mod, str(bad), str(kept), "--no-appearance-note"),
                            kept.read_bytes() == b"OLD")

    # 例外は観測として残す（**変異が別の理由で落ちたのを「殺せた」と数えない**ため、
    # 1 つの観測の例外で残りの観測を止めない）
    try:
        obs["missing_rc"] = run(mod, str(base / "nope.csv"), str(base / "x.pptx"))
    except Exception as e:  # noqa: BLE001
        obs["missing_rc"] = f"例外: {type(e).__name__}"
    obs["usage_rc"] = run(mod, str(good))

    # 出力先が入力の表と同じなら書かない（正本の表が PPTX に置き換わって戻せない。#216 の Verifier）
    same = write_csv(base / "same.csv", ROWS)
    before = same.read_bytes()
    obs["same_rc"] = run(mod, str(same), str(same))
    obs["same_kept"] = same.read_bytes() == before

    # 出力先の親が無ければ作る（既定の出力先 `build/req-loop/` は初回には無い。#216 の /code-review）
    nested = base / "build" / "req-loop" / "qa-review.pptx"
    obs["nested_rc"] = run(mod, str(good), str(nested))
    obs["nested_made"] = nested.is_file()

    blocked = base / "is-a-dir.pptx"
    blocked.mkdir(exist_ok=True)
    obs["unwritable_rc"] = run(mod, str(good), str(blocked))
    obs["no_tmp_left"] = not list(base.glob(".is-a-dir.pptx.*"))
    return obs


# 決定性の観測で実時計をまたぐ秒（zip の時刻は 2 秒刻み）
CLOCK_STEP = 2.1
# 待たない回で `time` の時計を進める秒——刻み（2 秒）を必ずまたぐ
CLOCK_SHIFT = 4
# 時計を読む変異の組——決定性の観測で実時計をまたいで当てる（#1369）。ほかの変異は待たずに、`time` の時計を進めて当てる。
# 決まりは「時計を読む変異はここに入れる」の 1 つ（#1372）。`shifted_clock` が進める 4 つの時計を属性として読む変異
# （「zip の時刻を固定しない」など）は進めた時計でも殺せる。進まない時計（`time.strftime`・`time.ctime`・`from time import`
# で束縛した関数・`datetime`・`monotonic` など。`shifted_clock` の docstring）を読む変異は、細かい粒度で読むなら待たずに
# 殺せることもあるが、秒の粒度で読むなら、ここに入れないと生き残ることがある
CLOCK_MUTATIONS = {"zip の時刻を固定しない"}
# 置き換え先がこれを含む変異は時計を読む——`CLOCK_MUTATIONS` に入っていなければ赤にする
CLOCK_READERS = ("time.", "datetime")

EXPECTED = {
    "rc": 0, "problems": [], "slides": 1 + 1 + len(PENDING),
    "pending_on_slides": True, "questions_as_paragraphs": True, "options_as_paragraphs": True,
    "done_absent": True, "deterministic": True, "cover_counts": True,
    "only_recommended_marked": True, "reasons": True, "index_recommendation": True,
    "internal_rc": 2, "internal_absent": True,
    "index_marks": [f"{r[0]}（暫定）" for r in PROVISIONAL],
    "answer_labels": sorted([f"回答（未反映）: {r[6]}" for r in UNSETTLED if r[6] != "未回答"]
                            + [f"暫定の回答（反映済み・確認待ち）: {r[6]}" for r in PROVISIONAL]),
    "bad_rc": 1, "bad_kept": True, "missing_rc": 2, "usage_rc": 2,
    "unwritable_rc": 3, "no_tmp_left": True,
    "same_rc": 2, "same_kept": True, "nested_rc": 0, "nested_made": True,
    "bold_lines": BOLD_EXPECTED,
    "focus_rc": 0, "focus_slide": FOCUS_EXPECTED, "focus_rest_same": True,
    "focus_rejected": [(v, 2, True) for v in FOCUS_REJECTED], "focus_no_value_rc": 2, "internal_focus_rc": 2,
    "focus_twice": (2, True),
    "no_links_plain": True, "links_rc": 0, "links_problems": [], "links": LINKS_EXPECTED, "links_rest_same": True,
    "links_last": sorted(f"モック: {v.replace(chr(1), '')}" for v in LINKS.values()),
    "links_rejected": [(b, 2, True) for b in LINKS_REJECTED + [None]], "links_twice": (2, True), "links_no_value_rc": 2,
    "links_cover_note": True, "plain_no_note": True,
    "groups_rc": 0, "groups_problems": [], "groups_cover_note": True, "groups_index": GROUPS_INDEX, "groups_order": GROUPS_ORDER,
    "groups_counts": ["質問 2 件", "質問 4 件"], "groups_links": LINKS_EXPECTED,
    "groups_rejected": [(b, 2, True) for b in GROUPS_REJECTED + [None]], "groups_twice": (2, True), "groups_no_value_rc": 2,
    "label_rc": 0, "label_last": sorted(f"サイトの頁: {v.replace(chr(1), '')}" for v in LINKS.values()), "label_rest_same": True,
    "label_targets": True, "nonote_rc": 0, "nonote_same_but_cover": True, "from_rc": 0, "from_same_but_cover": True, "groups_nonote_rc": 0, "groups_nonote_absent": True,
    "option_rejected": [(tuple(e), 2, True) for e in OPTION_REJECTED], "bad_option_rc": (2, 2, True),
    "sub_marked": SUB_EXPECTED, "sub_bold_options": sorted(SUB_EXPECTED), "property_I4": True, "property_I1": True, "property_I4_near": True,
}

# 判別の本体を壊す（資料の側には写しが無いので、本体を壊せば資料が変わる）
CHECKER_MUTATIONS: list[tuple[str, str, str]] = [
    ("判別の本体で暫定を見ない", 'return row["状態"].strip() == PROVISIONAL', "return False"),
]

MUTATIONS: list[tuple[str, str, str]] = [
    # 推奨の印の位置（#2069）
    ("推奨の印をいつも末尾に付ける", "lines_of(marked_option(option, option_label), 2000", 'lines_of(f"{option}（推奨）", 2000'),
    ("入れ子の括弧を数えない", "            if depth == 0:\n                start, masked = i, []\n            else:\n                masked.append(MASKED)\n",
     "            start, masked = i, []\n"),
    ("下位の 2 つ目を求めない", "            if (m := head.match(top)) and second in top[m.end():]:", "            if head.match(top):"),
    ("外側のどの括弧も下位と読む", "            if (m := head.match(top)) and second in top[m.end():]:", "            if True:"),
    ("親のラベルを見ない", 'head = re.compile(rf"(?:[^{SUB_OPTIONS_OPEN}{SUB_OPTIONS_CLOSE}]*?: )?{re.escape(label)}1: ")',
     'head = re.compile(rf"(?:[^{SUB_OPTIONS_OPEN}{SUB_OPTIONS_CLOSE}]*?: )?[A-Z]1: ")'),
    ("2 つ目のラベルを見ない", 'second = f"{SUB_OPTIONS_SEPARATOR}{label}2: "', 'second = SUB_OPTIONS_SEPARATOR'),
    ("2 つ目を 1 つ目の前でも数える", "            if (m := head.match(top)) and second in top[m.end():]:",
     "            if (m := head.match(top)) and second in top:"),
    ("最後の組を返す", "                return start\n        elif depth:\n            masked.append(ch if depth == 1 else MASKED)\n    return None\n",
     "                found = start\n        elif depth:\n            masked.append(ch if depth == 1 else MASKED)\n    return locals().get(\"found\")\n"),
    ("下位の形をどこからでも探す", "            if (m := head.match(top)) and second in top[m.end():]:", "            if (m := head.search(top)) and second in top[m.end():]:"),
    ("入れ子の括弧の中を伏せない", "            masked.append(ch if depth == 1 else MASKED)", "            masked.append(ch)"),
    ("入れ子の括弧そのものを伏せない", "            if depth:\n                masked.append(MASKED)\n                continue\n",
     "            if depth:\n                masked.append(ch)\n                continue\n"),
    ("下位の括弧の後ろに印を付ける", 'f"{option[:start]}（推奨）{option[start:]}"', 'f"{option}（推奨）"'),
    ("反映済みで絞らない", 'return code, lines, [row for row in rows if row["状態"].strip() != qa.DONE]',
     "return code, lines, rows"),
    ("一覧で暫定を見分けない", 'mark = "（暫定）" if qa.is_provisional(row) else ""', 'mark = ""'),
    # 文言の判別を足す（#404 の 2 パス目）——Q-008 が一覧・各問・表紙で暫定に化ける
    ("一覧で文言も暫定とみなす", 'mark = "（暫定）" if qa.is_provisional(row) else ""',
     'mark = "（暫定）" if qa.is_provisional(row) or "暫定で採用" in row["回答"] else ""'),
    ("各問で文言も暫定とみなす", "    if qa.is_provisional(row):",
     '    if qa.is_provisional(row) or "暫定で採用" in row["回答"]:'),
    ("表紙で文言も暫定に数える", "def cover(title: str, subtitle: str, rows: list[dict[str, str]], note: bool = False, note_text: str = APPEARANCE_NOTE) -> str:\n"
     "    settled = sum(qa.is_provisional(row) for row in rows)",
     "def cover(title: str, subtitle: str, rows: list[dict[str, str]], note: bool = False, note_text: str = APPEARANCE_NOTE) -> str:\n"
     '    settled = sum(qa.is_provisional(row) or "暫定で採用" in row["回答"] for row in rows)'),
    ("表紙の件数を分けない", 'body = lines_of(f"回答待ち・未反映の質問: {len(rows) - settled} 件", 2400)',
     'body = lines_of(f"回答待ち・未反映の質問: {len(rows)} 件", 2400)'),
    ("列検査を飛ばす", "    code, lines = qa.check(path)", "    code, lines = 0, []"),
    ("XML の特殊文字を逃がさない", 'return escape(INVALID_XML.sub("", text))', 'return INVALID_XML.sub("", text)'),
    ("制御文字を落とさない", 'return escape(INVALID_XML.sub("", text))', "return escape(text)"),
    ("選択肢を割らない", 'for option in row["選択肢"].split(qa.OPTION_SEPARATOR):', 'for option in [row["選択肢"]]:'),
    ("splitlines で割る", 'return text.replace("\\r\\n", "\\n").replace("\\r", "\\n").split("\\n")',
     "return text.splitlines() or [\"\"]"),
    ("zip の時刻を固定しない", "info = zipfile.ZipInfo(name, date_time=ZIP_TIME)",
     "info = zipfile.ZipInfo(name, date_time=time.localtime()[:6])"),
    ("一時ファイルを消さない", "        Path(tmp).unlink(missing_ok=True)\n", ""),
    ("入力と同じ出力先を拒まない", "    if out.exists() and src.exists() and out.samefile(src):",
     "    if False:"),
    ("推奨を目立たせない", '        if (option_label := qa.OPTION.fullmatch(option)["label"]) == recommended(row):', "        if False:"),
    ("推奨の理由を載せない", '    body += [paragraph("", 1200)] + lines_of(f"{head}: {row[\'推奨の理由\']}", 1600)\n', ""),
    ("推奨しないのを推奨と書く", 'return "推奨なし" if label is None else f"推奨 {label}"', 'return f"推奨 {label}"'),
    ("内部の表も載せる", "    if qa.is_internal(src):", "    if False:"),
    ("今回の会で決めたい問を載せない", "    head = [cover(title, subtitle, rows, note, note_text)] + ([focus_slide(focus)] if focus else [])",
     "    head = [cover(title, subtitle, rows, note, note_text)]"),
    ("今回の会で決めたい問を一覧の後に置く",
     "    front = head + index_slides(rows)",
     "    front = head[:1] + index_slides(rows) + head[1:]"),
    ("--focus の値を捨てる", 'focus = None if opts["--focus"] is None else', 'focus = None if True else'),
    ("--focus を番号の順に並べ直す", "    return [by_no[n] for n in numbers], None",
     '    return [r for r in rows if r["No"].strip() in numbers], None'),
    ("--focus の上限を見ない", "    if len(numbers) > FOCUS_MAX:", "    if False:"),
    ("--focus の重複を見ない", "    if len(set(numbers)) != len(numbers):", "    if False:"),
    # 検査を外し、載らない番号を例外で落ちずに黙って落とす形（#1042 の 1 パス目の /code-review——
    # 検査だけを外す形は KeyError でも殺せてしまい、検査が守っていることを示さない）
    ("--focus の載らない番号を黙って落とす",
     "    missing = [n for n in numbers if n not in by_no]\n    if missing:\n"
     "        return [], f\"--focus の {', '.join(n or '（空）' for n in missing)} は資料に載る行に無い（反映済みか、表に無い）\"\n"
     "    return [by_no[n] for n in numbers], None",
     "    return [by_no[n] for n in numbers if n in by_no], None"),
    ("値の無い --focus を通す", "            if value is None:\n                return None\n", ""),
    ("2 度目の --focus で上書きする", '            if a in ("--focus", "--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:',
     '            if a in ("--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:'),
    ("--focus で暫定を見分けない", 'tag = "（暫定）" if qa.is_provisional(row) else ""', 'tag = ""'),
    # `--links`（#1100）
    ("リンクの段落を載せない", "    if link is not None:\n        body += [paragraph(", "    if False:\n        body += [paragraph("),
    ("リンクの関係を足さない", 'layout_rel if link is None else rels(layout, (f"{REL}/hyperlink", link))', "layout_rel"),
    ("関係を外を指すものにしない", """                 'TargetMode="External"/>')""", """                 '/>')"""),
    ("関係の行き先の引用符を逃がさない", """return escape(INVALID_XML.sub("", text), {'"': "&quot;"})""",
     'return INVALID_XML.sub("", text).replace("&", "&amp;").replace("<", "&lt;")'),
    ("リンクの文字を逃がさない", "            f'<a:t>{clean(text)}</a:t></a:r></a:p>')\n\n\ndef paragraph(",
     "            f'<a:t>{text}</a:t></a:r></a:p>')\n\n\ndef paragraph("),
    ("リンクを質問の頁でなく前の枚に付ける", "    return package(slides, title, [None] * len(front) + question_links)",
     "    return package(slides, title, question_links + [None] * len(front))"),
    ("オブジェクトでない JSON を通す", "    if not isinstance(data, dict):\n        return {}, f\"--links の",
     "    if False:\n        return {}, f\"--links の"),
    ("載らない番号のリンクを通す", "    if missing:\n        return {}, f\"--links の", "    if False:\n        return {}, f\"--links の"),
    ("空のリンクを通す", "    if empty:\n        return {}", "    if False:\n        return {}"),
    ("制御文字を外す前に空かを見る", 'not INVALID_XML.sub("", v).strip()]', "not v.strip()]"),
    ("--links の値を捨てる", 'links = None if opts["--links"] is None else Path(opts["--links"])', "links = None"),
    ("2 度目の --links で上書きする", '            if a in ("--focus", "--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:',
     '            if a in ("--focus", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:'),
    # `--groups` と表紙の見た目の注記（#1082）
    ("--groups の値を捨てる", 'groups = None if opts["--groups"] is None else Path(opts["--groups"])', "groups = None"),
    ("2 度目の --groups で上書きする", '            if a in ("--focus", "--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:',
     '            if a in ("--focus", "--links", "--link-label", "--appearance-from") and opts[a] is not None:'),
    ("--groups のオブジェクトでない JSON を通す", "    if not isinstance(data, dict):\n        return [], f\"--groups の",
     "    if False:\n        return [], f\"--groups の"),
    ("まとまりから漏れた行を通す", "    if missing:\n        return [], f\"--groups のどのまとまりにも無い",
     "    if False:\n        return [], f\"--groups のどのまとまりにも無い"),
    ("2 つのまとまりに入る行を通す", "            if number in seen:\n", "            if False:\n"),
    ("載らない番号を黙って落とす", "            if number not in by_no:\n                return [], f\"--groups の {name} の",
     "            if number not in by_no:\n                continue\n                return [], f\"--groups の {name} の"),
    ("空のまとまりを通す", "if not isinstance(numbers, list) or not numbers or", "if not isinstance(numbers, list) or"),
    ("空の名前を通す", '        if not INVALID_XML.sub("", name).strip():', "        if False:"),
    ("文字列でない番号を通す", " or not all(isinstance(n, str) for n in numbers):", ":"),
    ("区切りの枚を置かない", "        slides.append(group_slide(name, len(members)))\n        slide_links.append(None)\n", ""),
    ("一覧にまとまりの名前を出さない", 'body += lines_of(f"【{names[i]}】{more}", 1600, bold=True)', "pass"),
    ("一覧を表の順に並べる", "    ordered = [row for _, members in groups for row in members]", "    ordered = rows"),
    ("まとまりの中を表の順に並べる", "            members.append(by_no[number])\n        out.append((name.strip(), members))",
     "            members.append(by_no[number])\n        out.append((name.strip(), sorted(members, key=rows.index)))"),
    ("表紙に見た目の注記を出さない", "    if note:\n        body += [paragraph", "    if False:\n        body += [paragraph"),
    ("--links だけでは注記を出さない", "    note = (links is not None or groups is not None) and appearance_note",
     "    note = groups is not None and appearance_note"),
    ("いつも注記を出す", "    note = (links is not None or groups is not None) and appearance_note", "    note = True"),
    # `--no-appearance-note`・`--link-label`（#1617）
    ("注記を消す口を効かせない", "    note = (links is not None or groups is not None) and appearance_note",
     "    note = links is not None or groups is not None"),
    ("ラベルを渡しても既定のまま", 'link_paragraph(f"{label}: {link}", 1600, LINK_REL_ID)', 'link_paragraph(f"モック: {link}", 1600, LINK_REL_ID)'),
    ("ラベルの前後の空白を残す", "LINK_LABEL if label is None else label.strip(), not no_note,", "LINK_LABEL if label is None else label, not no_note,"),
    ("対の口の無いラベルを通す", "    if label is not None and links_path is None:", "    if False:"),
    ("空のラベルを通す", '    if label is not None and not INVALID_XML.sub("", label).strip():', "    if False:"),
    ("空白だけのラベルを通す", '    if label is not None and not INVALID_XML.sub("", label).strip():',
     '    if label is not None and not INVALID_XML.sub("", label):'),
    ("対の口の無い注記の口を通す", "    if no_note and links_path is None and groups_path is None:", "    if False:"),
    ("--groups だけでは注記の口を通さない", "    if no_note and links_path is None and groups_path is None:", "    if no_note and links_path is None:"),
    ("2 度目の --no-appearance-note を通す", "            if no_note:\n                return None", "            if False:\n                return None"),
    ("2 度目の --link-label で上書きする", '            if a in ("--focus", "--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:',
     '            if a in ("--focus", "--links", "--groups", "--appearance-from") and opts[a] is not None:'),
    # `--appearance-from`（#1614）
    ("出どころの注記に差し替えない", "    note_text = APPEARANCE_NOTE if appearance_from is None else APPEARANCE_FROM_NOTE.format(appearance_from)",
     "    note_text = APPEARANCE_NOTE"),
    ("対の口の無い出どころを通す", '        if links_path is None and groups_path is None:\n            print(f"{src}: --appearance-from は',
     '        if False:\n            print(f"{src}: --appearance-from は'),
    ("注記を消す口と並べても通す", '        if no_note:\n            print(f"{src}: --appearance-from と', '        if False:\n            print(f"{src}: --appearance-from と'),
    ("空の出どころを通す", '        if not INVALID_XML.sub("", appearance_from).strip():', "        if False:"),
    ("2 度目の --appearance-from で上書きする", '            if a in ("--focus", "--links", "--groups", "--link-label", "--appearance-from") and opts[a] is not None:',
     '            if a in ("--focus", "--links", "--groups", "--link-label") and opts[a] is not None:'),
    ("出どころの前後の空白を残す", "None if appearance_from is None else appearance_from.strip()), out)", "appearance_from), out)"),
    ("出力先の親を作らない", "    out.parent.mkdir(parents=True, exist_ok=True)\n", ""),
    # 太字の行（#965）——外すと `**` が文字のまま残る・中に `**` があっても 1 つと読むと 2 つの太字の行が化ける
    ("太字の行を太字にしない", "            bold = MARKDOWN_BOLD_LINE.fullmatch(content)\n",
     "            bold = None\n"),
    ("2 つの太字も太字の行と読む", 'MARKDOWN_BOLD_LINE = re.compile(r" {0,3}\\*\\*(?!\\s)((?:(?!\\*\\*).)+?)(?<!\\s)\\*\\*")',
     'MARKDOWN_BOLD_LINE = re.compile(r" {0,3}\\*\\*(?!\\s)(.+?)(?<!\\s)\\*\\*")'),
    ("空白で始まる太字も太字の行と読む", 'MARKDOWN_BOLD_LINE = re.compile(r" {0,3}\\*\\*(?!\\s)((?:(?!\\*\\*).)+?)(?<!\\s)\\*\\*")',
     'MARKDOWN_BOLD_LINE = re.compile(r" {0,3}\\*\\*((?:(?!\\*\\*).)+?)\\*\\*")'),
    # コードの中を太字にしない（#965 の 1 パス目 CR-1）
    ("4 個の空白の字下げも太字の行と読む", 'MARKDOWN_BOLD_LINE = re.compile(r" {0,3}\\*\\*', 'MARKDOWN_BOLD_LINE = re.compile(r"\\s*\\*\\*'),
    ("~~~ をフェンスと読まない", 'MARKDOWN_FENCE = re.compile(r"\\s*(`{3,}|~{3,})")', 'MARKDOWN_FENCE = re.compile(r"\\s*(`{3,})")'),
    ("引用の中のフェンスを見ない", "            opening = MARKDOWN_FENCE.match(content)", "            opening = MARKDOWN_FENCE.match(line)"),
    ("違う印でもフェンスを閉じる", "set(run := content.strip()) == {fence[1]}", 'set(run := content.strip()) <= {"`", "~"}'),
    # 2 パス目（CR2-1〜CR2-4）
    ("入れ物を見ずにフェンスを閉じる", "        elif fence[0] == (quote is not None) and set(", "        elif set("),
    ("短い印でもフェンスを閉じる", " and len(run) >= fence[2]:", ":"),
    ("引用が終わってもフェンスを閉じない", "        if fence is not None and fence[0] and not quote:", "        if False:"),
    ("引用の印の後の空白を全部外す", 'MARKDOWN_QUOTE = re.compile(r"(?:> ?)+")', 'MARKDOWN_QUOTE = re.compile(r"[> ]+")'),
]


# 想定外の例外は 2（#286）。入口の捕捉と、-OO で docstring が無いときの使い方を壊す。(名前, 壊す前, 壊した後)
ENTRY_GUARD = "    except Exception as e:  # 想定外の例外も「判定していない」（2）"
ENTRY_MUTATIONS = [
    ("想定外の例外を 2 に寄せない", ENTRY_GUARD, ENTRY_GUARD.replace("Exception", "ImportError")),
    ("-OO で docstring が無いと落ちる", "__doc__.splitlines()[2] if __doc__ else", "__doc__.splitlines()[2] if True else"),
]


def unexpected_problems(directory: Path, base: Path) -> list[str]:
    """巨大なセル（128KB 超。`csv.Error`）の表を CLI に渡すと 2 で、既存の出力に触らず、トレースバックの 1 にならないか。
    `-OO`（docstring が無い）で引数なしに呼ぶと、使い方の誤りとして 2 か（#286）。`directory` に本体と検査の 2 本を置く。"""
    problems = []
    big = write_csv(base / f"big-{directory.name}.csv", [ROWS[1][:2] + ["x" * 200_000] + ROWS[1][3:]])
    out = base / f"big-{directory.name}.pptx"
    out.write_bytes(b"old")
    r = subprocess.run([sys.executable, "-I", str(directory / SCRIPT.name), str(big), str(out)],
                       capture_output=True, text=True, cwd=base)
    if r.returncode != 2 or "想定外の例外" not in r.stderr or "field larger" not in r.stderr or "Traceback" in r.stderr:
        problems.append(f"巨大なセル: 終了 {r.returncode}: {r.stderr[-300:]!r}")
    if out.read_bytes() != b"old":
        problems.append("巨大なセル: 既存の出力が変わった")
    r = subprocess.run([sys.executable, "-I", "-OO", str(directory / SCRIPT.name)], capture_output=True, text=True, cwd=base)
    if r.returncode != 2 or "usage:" not in r.stderr or "Traceback" in r.stderr:
        problems.append(f"-OO の引数なし: 終了 {r.returncode}: {r.stderr[-300:]!r}")
    return problems


def spelling_problems(directory: Path, base: Path) -> list[str]:
    """`docs/v2/shared/qa.csv` と書いてディスクが `docs/v2/Shared/qa.csv` なら、2 で名指しして作らない（#514）。
    どちらの FS でも同じ答え。綴りどおりなら作る（陽性対照）。"""
    work = base / f"spelling-{directory.name}"
    assert_in_tmp(work)
    for folder in (work / "docs" / "v2" / "Shared", work / "docs" / "v3" / "shared"):
        folder.mkdir(parents=True)
        write_csv(folder / "qa.csv", ROWS)
    problems = []
    for version, code in (("v2", 2), ("v3", 0)):
        out = work / f"{version}.pptx"
        r = subprocess.run([sys.executable, "-I", str(directory / SCRIPT.name), f"docs/{version}/shared/qa.csv", out.name],
                           capture_output=True, text=True, cwd=work)
        named = f"docs/{version}/Shared: shared と大文字小文字だけ違う名前なので" in r.stderr
        if r.returncode != code or out.exists() != (code == 0) or named != (code == 2):
            problems.append(f"{version}: 終了 {r.returncode}（期待 {code}）・出力 {out.exists()}・名指し {named}: {r.stderr[-300:]!r}")
    return problems


SPELLING_MUTATIONS = [("入口で綴りを見ない", "    problem = qa.misspelled(src)\n", "    problem = None\n")]


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        assert_in_tmp(base)

        print(f"本物の本体（性質のテストの seed: {PROPERTY_SEED}）")
        check(f"原本の例の行を読める（{QA_CSV_MD.name} の Q-S-002。実際: {SUB_EXAMPLE if isinstance(SUB_EXAMPLE, str) else 'OK'}）",
              isinstance(SUB_EXAMPLE, tuple))
        (base / "real").mkdir()
        obs = observe(load(SCRIPT), base / "real")
        for key, want in EXPECTED.items():
            check(f"{key} = {want!r}（実際: {obs.get(key)!r}）", obs.get(key) == want)
        # 決定性の観測の陽性対照の前提: 本物の本体の 2 回の生成は、実時計で zip の時刻の刻みをまたいでいる（#1369）
        check(f"本物の本体の決定性の観測は zip の時刻の刻みをまたぐ（実際: {obs.get('crossed_clock')!r}）",
              obs.get("crossed_clock") is True)

        # 注記の文と口の原本（`references/spec-scope.md` の「見た目」。#1082・#1617）——本体の写しと原本が食い違わない・原本が口を名指す
        scope = (REAL_REPO / "plugins" / "spec-loop" / "references" / "spec-scope.md").read_text(encoding="utf-8")
        check("spec-scope.md の「見た目」に注記の文（本体の APPEARANCE_NOTE）がある", f"「{load(SCRIPT).APPEARANCE_NOTE}」" in scope)
        check("spec-scope.md の「見た目」が注記を出さない口とラベルの口を名指す",
              "`qa-to-pptx.py --no-appearance-note`" in scope and "`--link-label`" in scope)
        check("spec-scope.md の「見た目」が表に列のある決定を見た目から外す", "**表に列のある決定は見た目ではない**" in scope)
        check("spec-scope.md の「見た目」に出どころを名指す注記の文（本体の APPEARANCE_FROM_NOTE）がある（#1614）",
              f"「{load(SCRIPT).APPEARANCE_FROM_NOTE.format('<出どころ>')}」" in scope and load(SCRIPT).APPEARANCE_FROM_NOTE == FROM_NOTE)
        check("spec-scope.md の「見た目」が出どころの口を名指す（#1614）", "`qa-to-pptx.py --appearance-from <出どころ>`" in scope)

        print("\n確認中が 0 件・一覧が 2 枚に割れる")
        mod = load(SCRIPT)
        empty = write_csv(base / "empty.csv", [ROWS[0]])
        out = base / "empty.pptx"
        rc = run(mod, str(empty), str(out))
        slides, problems = slide_paragraphs(out) if rc == 0 else ([], ["作られない"])
        check("載せる行が 0 件でも作り、そう書く",
              rc == 0 and not problems and any("載せる質問はありません" in p for s in slides for p in s))
        many = [[f"Q-{100 + i}", "要求確定", f"質問 {i}", "A: x / B: y", "A", "r", "未回答", "—", "確認中", ""]
                for i in range(12)]
        out = base / "many.pptx"
        rc = run(mod, str(write_csv(base / "many.csv", many)), str(out))
        slides, problems = slide_paragraphs(out) if rc == 0 else ([], ["作られない"])
        index = [s for s in slides if s and s[0].startswith("一覧")]
        check("一覧が 2 枚に割れ、12 件すべてが一覧に載る",
              not problems and len(index) == 2
              and all(any(p.startswith(f"Q-{100 + i} ") for s in index for p in s) for i in range(12)))

        print("\nリポジトリの外で単体で動く")
        alone = base / "alone"
        alone.mkdir()
        shutil.copy(SCRIPT, alone / SCRIPT.name)
        shutil.copy(CHECKER, alone / CHECKER.name)
        r = subprocess.run([sys.executable, "-I", str(alone / SCRIPT.name),
                            str(base / "real" / "good.csv"), str(alone / "o.pptx")],
                           capture_output=True, text=True, cwd=alone)
        check("python3 -I で 0 で終わり、出力がある", r.returncode == 0 and (alone / "o.pptx").exists())

        print("\n想定外の例外は 2（#286）")
        problems = unexpected_problems(alone, base)
        check(f"巨大なセルで 2・既存の出力に触らない・-OO の引数なしで 2（{'; '.join(problems) or '問題なし'}）", not problems)
        source = SCRIPT.read_text(encoding="utf-8")
        for n, (name, needle, replacement) in enumerate(ENTRY_MUTATIONS):
            if source.count(needle) != 1:
                check(f"変異を当てる先が 1 箇所ある: {name}（{source.count(needle)} 箇所）", False)
                continue
            d = base / f"entry-mut-{n}"
            d.mkdir()
            shutil.copy(CHECKER, d / CHECKER.name)
            (d / SCRIPT.name).write_text(source.replace(needle, replacement, 1), encoding="utf-8")
            check(f"変異を殺せる: {name}", bool(unexpected_problems(d, base)))

        print("\n書いたパスと大文字小文字だけ違う名前の表から作らない（#514）")
        problems = spelling_problems(alone, base)
        check(f"綴り違いは 2 で名指しして作らない・綴りどおりなら作る（{'; '.join(problems) or '問題なし'}）", not problems)
        for n, (name, needle, replacement) in enumerate(SPELLING_MUTATIONS):
            if source.count(needle) != 1:
                check(f"変異を当てる先が 1 箇所ある: {name}（{source.count(needle)} 箇所）", False)
                continue
            d = base / f"spelling-mut-{n}"
            d.mkdir()
            shutil.copy(CHECKER, d / CHECKER.name)
            (d / SCRIPT.name).write_text(source.replace(needle, replacement, 1), encoding="utf-8")
            check(f"変異を殺せる: {name}（綴り）", bool(spelling_problems(d, base)))

        print("\n変異テスト（壊したのに期待どおりなら失格）")
        source = SCRIPT.read_text(encoding="utf-8")
        # 実時計をまたぐのは `CLOCK_MUTATIONS` だけ（#1369）——時計を読む変異がそこから漏れたら、下の静的な検査（`CLOCK_READERS`）か
        # 動的な検査（待たない回で決定性が割れ、止めた時計の時刻を変えると出力が変わる）が赤にする。どちらにも当たらないのは、
        # `frozen_clock` が止めない時計（`time.strftime`・`datetime` など）を、`CLOCK_READERS` に当たらない書き方で読む変異
        # （`__import__("time").strftime` など）——秒の粒度で読めば「変異を殺せる」だけが赤になり、細かい粒度で読めば何も赤にならない（#1372）
        names = {name for name, *_ in MUTATIONS}
        check(f"CLOCK_MUTATIONS の名前が MUTATIONS にある（無いもの: {sorted(CLOCK_MUTATIONS - names)}）",
              CLOCK_MUTATIONS <= names)
        readers = sorted(name for name, _, replacement in MUTATIONS + CHECKER_MUTATIONS
                         if any(word in replacement for word in CLOCK_READERS) and name not in CLOCK_MUTATIONS)
        check(f"時計を読む変異は CLOCK_MUTATIONS にある（漏れ: {readers}）", not readers)
        for n, (name, needle, replacement) in enumerate(MUTATIONS):
            if source.count(needle) != 1:
                check(f"変異を当てる先が 1 箇所ある: {name}（{source.count(needle)} 箇所）", False)
                continue
            d = base / f"mut-{n}"
            d.mkdir()
            shutil.copy(CHECKER, d / CHECKER.name)
            mutated = source.replace(needle, replacement, 1)
            if "time.localtime" in replacement:
                mutated = mutated.replace("import tempfile\n", "import tempfile\nimport time\n", 1)
            (d / SCRIPT.name).write_text(mutated, encoding="utf-8")
            work = d / "work"
            work.mkdir()
            got: dict = {}
            try:
                mod = load(d / SCRIPT.name)
                got = observe(mod, work, cross_clock=name in CLOCK_MUTATIONS)
                diff = [k for k, v in EXPECTED.items() if got.get(k) != v]
            except Exception as e:  # noqa: BLE001
                diff = [f"例外: {type(e).__name__}"]
            check(f"変異を殺せる: {name}（違った観測: {', '.join(diff) or 'なし'}）", bool(diff))
            # 待たずに時計を進めた回で決定性の観測が割れたなら、その変異は時計を読む——実時計で待つ組に入れ忘れている（#1369）。
            # 割れたと数えるのは、主な生成が 0 で終わり決定性が `False` と観測でき、しかも止めた時計の時刻を変えると出力が変わるときだけ
            # （#1372。`output_follows_clock`）——非 0 で終わると決定性は観測されず（`None`）、時刻を変えても変わらないなら時計のほか
            # （出力の名前・呼んだ回数・乱数など）で割れている
            reads_clock = (name not in CLOCK_MUTATIONS and got.get("rc") == 0 and got.get("deterministic") is False
                           and output_follows_clock(d / SCRIPT.name, work))
            check(f"時計を読むらしい変異が CLOCK_MUTATIONS に無い: {name}", not reads_clock)

        # 判別の本体（`check-qa-csv.py` の `is_provisional`）を壊す——資料は写しを持たずにそれを読む（#404）
        checker = CHECKER.read_text(encoding="utf-8")
        for n, (name, needle, replacement) in enumerate(CHECKER_MUTATIONS):
            if checker.count(needle) != 1:
                check(f"変異を当てる先が 1 箇所ある: {name}（{checker.count(needle)} 箇所）", False)
                continue
            d = base / f"checker-mut-{n}"
            d.mkdir()
            shutil.copy(SCRIPT, d / SCRIPT.name)
            (d / CHECKER.name).write_text(checker.replace(needle, replacement, 1), encoding="utf-8")
            work = d / "work"
            work.mkdir()
            got: dict = {}
            try:
                mod = load(d / SCRIPT.name)
                got = observe(mod, work, cross_clock=name in CLOCK_MUTATIONS)
                diff = [k for k, v in EXPECTED.items() if got.get(k) != v]
            except Exception as e:  # noqa: BLE001
                diff = [f"例外: {type(e).__name__}"]
            check(f"変異を殺せる: {name}（違った観測: {', '.join(diff) or 'なし'}）", bool(diff))
            # 待たずに時計を進めた回で決定性の観測が割れたなら、その変異は時計を読む——実時計で待つ組に入れ忘れている（#1369）。
            # 割れたと数えるのは、主な生成が 0 で終わり決定性が `False` と観測でき、しかも止めた時計の時刻を変えると出力が変わるときだけ
            # （#1372。`output_follows_clock`）——非 0 で終わると決定性は観測されず（`None`）、時刻を変えても変わらないなら時計のほか
            # （出力の名前・呼んだ回数・乱数など）で割れている
            reads_clock = (name not in CLOCK_MUTATIONS and got.get("rc") == 0 and got.get("deterministic") is False
                           and output_follows_clock(d / SCRIPT.name, work))
            check(f"時計を読むらしい変異が CLOCK_MUTATIONS に無い: {name}", not reads_clock)

    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("PPTX 生成のテスト: すべて合格")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
