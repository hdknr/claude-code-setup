#!/usr/bin/env python3
"""`build-proposal.py`（照合が通ったときだけ提案書を作る）の回帰テスト。

    python3 scripts/test-build-proposal.py
    python3 scripts/test-build-proposal.py --jobs 1   # 変異を 1 つずつ当てる（check-all.py --jobs 1 が渡す）

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。照合そのものの分岐は
`scripts/test-check-signoff.py` が見る。ここで見るのは**生成の側が照合に従うこと**:

1. **照合が通らないとき、提案書を作らない**——一致しない（1）・照合していない（2）。
   **前に作った提案書とガントチャートも消す**（古いものを今のものと取り違えないため）。
2. **承認したタグの時点の中身から作る**——承認の後に直した見積り・Q&A 表は入らない。
   `docs/v<n>/feasibility/` は `signoff/v<n>/budget-<k>`、`docs/v<n>/shared/` は `signoff/v<n>/req-<k>` の時点。
   **版は照合が決めたもの**（省けば作業中の版・`--version` で指定）で、**その版の表と手書き部分だけ**が載る。
   **v2 以降で `qa.csv` を置かない版は Q&A 0 行で作り、v1 では `qa.csv` が無ければ作らない。**
3. **材料が欠けた・決まりに反するときも作らない**——手書き部分が無い・見積りが無い・見積りが決まりに反する。
4. **作れるときは作る**（陽性対照）——決定事項・未決定の質問・費用の合計・期間・ガントチャートが載り、
   手書き部分がファイル名の順に並ぶ。**同じ入力から同じバイト。**
5. **承認の記録を持たない**——「承認済み」と書かない。
6. **素の `v1` タグと共存する試料が、その `v1` を判別している**（#309）——承認のタグを #260 の名前
   （`v1/req-signoff-1`）にするとタグの手順で作れない。**本体は SHA で読むので `v1` に触れない**——
   判別しているのは本体の判定ではなく、試料の名前が素の `v1` と衝突しないこと（照合の側は
   `scripts/test-check-signoff.py` が同じ形で見る）。
7. **消すのは、印（`.build-proposal`）が名指しする前の出力だけ**（#397・#398・#405）——手で置いたファイルは
   失敗の経路でも消さず、作れる経路でも上書きしない（2）。印が同じ場所の外を名指ししても外は消さない。
   `--out` の誤り（`.`・`/`・`..`・ディレクトリ・名前の衝突）は traceback ではなく 2 で、それでも印の名指しする前の出力は消す。
   **陽性対照は本物の前の実行**——試料の前の出力は印を手で書くので、本体が印に何を載せるかはそこでしか見えない。
8. **前の出力を消せない場所（書けないディレクトリ）では、traceback・1 ではなく 2 で、残ったものを名指しし、印を残す**（#440）
   ——`--out` の親・`--out` に渡したディレクトリ・書きかけの片付けの 3 つの入口。

9. **想定外の例外（128KB 超のセルの `csv.Error`）も 2 で、前の出力を消し、トレースバックの 1 にしない**。読めなさの原因を
   取り違えない——git を起動できない・手書き部分を読めない・出力を書けないを別の文言で、strerror とパスを添えて出す。
   書いている途中の想定外の例外でも書きかけを残さない。`-OO`（docstring が無い）で引数なしに呼んでも想定外の例外にならない（#286）。
10. **作れなかったとき（0 以外。出力先が決まる前に止まった 2——argparse・`--out` 無しで根を求める途中の想定外の例外——は除く）、残った前の出力を名指しし、消さない**（#498）——印に無い出力の名前のファイル
   （大文字小文字・PPTX・図を含む）と読めない印。経路は 1・2・3・git を起動できない（既定の出力先を含む）・引数の誤り・想定外の例外・
   上書きしない・前の出力を消せない（#440）・辿れない場所・印が辿れない symlink。**陽性対照は印つき**——消えて名指しされない。出力と関係の無い名前（`notes.md`・
   図の名前で始まるだけの `spec-figure-01.svg.bak`、`--out` が別の名前のときの `plan.md`）は名指ししない。**同じファイルは 1 度だけ名指しする**——「上書きしない」と
   「今回の出力ではない」で重ねない（#551）。**作れたとき（0）も、印に無い出力の名前のファイルを名指しする**（#553。終了コードは 0 のまま）。
11. **図が増えたとき**（#508）——印があれば 0 で両方の図を書く。印に無い `spec-figure-02.svg` があれば、図が増えない実行は 0 で名指しし、
   図が増える実行は「上書きしない」の 2 で 1 度だけ名指しして消さない。
12. **一時ディレクトリの外を消さない・リンクの古い出力を消さない・読めない印を書き換えない**（#512）——`drop_internal` は途中のリンク
   （`docs/v2/spec`）を辿って外の `qa-dev.csv` を消さない。印が名指しする出力が先の在る symlink なら、リンクも先も消さずに先のパスを名指しして 2
   （辿れない先も同じ。壊れたリンクは消す）。印が読めない（UTF-8 で読めない・symlink）なら書き換えず・先に書かずに 2。`same_entry` は親の違う名前を同じ項目と読まない。
13. **業務フロー（BPMN）の書き出しを仕様書に載せる**（#902）——書き出しの無い `.bpmn` を「載せていない」と名指しし、`X.bpmn.svg` は書き出しと数えず、隣に `X.bpmn` があれば図としても載せない（`X.drawio.svg` は数える）。
   合わない図の見出しは PPTX（図を載せない）でも偽にならない。
   書き出しが今のソースと合わない図（`render-diagrams.py` の印が無い・指紋が違う。drawio も同じ）は載せたうえで名指しし、合う図は名指ししない
   （作業ツリーが CRLF で書いた印も合うと見る）。
   試料の印は `render-diagrams.py` の `mark` で付ける——書き出しの側が書く印を本体が読めることを見る。

**このテストは実環境を触らない。** 試料の git リポジトリはすべて一時ディレクトリに作り、
`HOME` と `GIT_CONFIG_GLOBAL` を差し替える。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
名指しの変異（`LEFTOVER_MUTATIONS`）は、**名指しした試料だけ**を走らせて殺せることを見る（#550）——名札の外の試料が殺していても緑にしない。

**子プロセスだけで判定する変異（`MUTATIONS`・`QA_MUTATIONS`・`PREVIOUS_MUTATIONS`・`NO_GIT_MUTATIONS`）は、作業者のプールで同時に当てる**（#1555。
`--jobs N`、既定と上限 4。`check-all.py` が入れ子として親の半分を渡す）。結果は宣言順に `check` するので、失敗の行の並びは 1 つずつ当てたときと同じ。
本体を同じプロセスに読み込んで呼ぶ変異（`COMPOSE_MUTATIONS` ほか）は、プールが終わった後に 1 つずつ当てる——`entry_problems` は `os.environ` の `PATH` を
書き換え、`link_problems` は標準出力を差し替えるので、同時に走らせると他の作業者に効く。試料（`CASES`）も 1 つずつ回す（範囲の外。#1555）。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import functools
import importlib.util
import itertools
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Callable

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
TARGET = "build-proposal.py"

QA = "docs/v1/shared/qa.csv"
SCHEDULE = "docs/v1/feasibility/schedule.csv"
ESTIMATE = "docs/v1/feasibility/estimate.csv"
R1, B1 = "signoff/v1/req-1", "signoff/v1/budget-1"
QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
QA_ROWS = (
    "Q-001,要求確定,割引は？,A: なし / B: 3%,A,理由,A（業務部が回答）,決定表 4 行目,反映済み,\n"
    "Q-005,実現性・コスト,夜間は止めてよいか,A: 止まってよい / B: 24 時間,A,理由,未回答,—,確認中,B は月額が約 2 倍\n"
)
SCHEDULE_CSV = "No,工程,開始,終了,前提\nT-001,要件定義,2026-11-02,2026-11-27,\nT-002,基本設計,2026-11-30,2026-12-25,T-001\n"
NFC_E, NFD_E = "é", "é"  # é の NFC と NFD


def estimate(amount: str) -> str:
    return f"No,区分,項目,金額,根拠\nE-001,開発費,画面の開発,{amount},12 画面\nE-002,運用費（月額）,サーバ,120000,Q-005\n"


BASE = [("w", QA, QA_HEAD + QA_ROWS), ("w", SCHEDULE, SCHEDULE_CSV), ("w", ESTIMATE, estimate("4800000")),
        ("w", "docs/v1/proposal/02-recommendation.md", "## 推奨案\n\n案 B を推す。\n"),
        ("w", "docs/v1/proposal/01-background.md", "## 背景と目的\n\n受注を自動化する。\n"), ("c",)]
SIGNED = BASE + [("t", R1), ("t", B1)]
# v2: その版の差分だけを置き、v2 のタグで承認する（v1 は凍結したまま）
V2 = SIGNED + [("w", "docs/v2/shared/qa.csv", QA_HEAD + "Q-006,要求確定,返品は？,A: 可 / B: 不可,A,理由,A,決定表 9 行目,反映済み,\n"),
               ("w", "docs/v2/feasibility/schedule.csv", SCHEDULE_CSV),
               ("w", "docs/v2/feasibility/estimate.csv", estimate("700000")),
               ("w", "docs/v2/proposal/01-change.md", "## 変更の背景\n\n返品を受け付ける。\n"), ("c",),
               ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")]
# 前の版との比較: v1 に要求・機能を足して承認し、v2 で Q&A・機能・ファイルをそれぞれ足し・変え・消し、置き直す
SPEC_V1 = '{"title": "注文", "features": [{"id": "F-001", "title": "割引"}, {"id": "F-002", "title": "送料"}]}'
SPEC_V2 = '{"features": [{"id": "F-002", "title": "送料（離島）"}, {"id": "F-003", "title": "返品"}]}'
SIGNED_R = BASE[:-1] + [("w", "docs/v1/requirements/a.md", "A\n"), ("w", "docs/v1/requirements/b.md", "B\n"),
                        ("w", "docs/v1/requirements/same.md", "S\n"), ("w", "docs/v1/spec/spec_ir.json", SPEC_V1),
                        ("c",), ("t", R1), ("t", B1)]
V2_CHANGES = [
    ("w", "docs/v2/shared/qa.csv", QA_HEAD + QA_ROWS.splitlines(True)[0].replace("A（業務部が回答）", "B（業務部が回答）")
     + "Q-006,要求確定,返品は？,A: 可 / B: 不可,A,理由,A,決定表 9 行目,反映済み,\n"),
    ("w", "docs/v2/removed.csv", "種類,対象,理由\nQ&A,Q-005,夜間の停止を決めた\nファイル,requirements/b.md,a.md に統合した\n"
     "機能,F-001,割引を廃止した\n"),
    ("w", "docs/v2/requirements/a.md", "A2\n"), ("w", "docs/v2/requirements/c.md", "C\n"),
    ("w", "docs/v2/requirements/same.md", "S\n"), ("w", "docs/v2/spec/spec_ir.json", SPEC_V2),
    ("w", "docs/v2/feasibility/schedule.csv", SCHEDULE_CSV), ("w", "docs/v2/feasibility/estimate.csv", estimate("700000")),
    ("w", "docs/v2/proposal/01-change.md", "## 変更の背景\n\n返品を受け付ける。\n")]
V2C = SIGNED_R + V2_CHANGES + [("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")]
# 画面の表（行の単位で重ねる。#1091）の比較（#1152）: v1 に画面 2・項目 1・遷移 1 を置いて承認し、v2 で画面・項目を足し、画面を変え、画面 S-002 を消す
# （S-002 を指す遷移 T-001 は連鎖で消える）。表は `requirements/screens/data/` の下（`merge-versions.py` の `ROW_TABLES`）
SCREENS_DIR = "requirements/screens/data/"
SCREENS_V1 = [("w", f"docs/v1/{SCREENS_DIR}screens.csv", "画面ID,画面名\nS-001,一覧\nS-002,詳細\n"),
              ("w", f"docs/v1/{SCREENS_DIR}screen-items.csv", "番号,画面ID,項目名\nI-001,S-001,検索語\n"),
              ("w", f"docs/v1/{SCREENS_DIR}transitions.csv", "番号,遷移元,遷移先\nT-001,S-001,S-002\n")]
SCREENS_V2 = [("w", f"docs/v2/{SCREENS_DIR}screens.csv", "画面ID,画面名\nS-001,一覧（改）\nS-003,返品\n"),
              ("w", f"docs/v2/{SCREENS_DIR}screen-items.csv", "番号,画面ID,項目名\nI-002,S-003,理由\n")]
V2S = (SIGNED_R[:-3] + SCREENS_V1 + [("c",), ("t", R1), ("t", B1)]
       + [("w", "docs/v2/removed.csv", "種類,対象,理由\n画面,S-002,詳細を一覧に統合した\n") if s[:2] == ("w", "docs/v2/removed.csv") else s for s in V2_CHANGES]
       + SCREENS_V2 + [("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")])

# デザインの表（行の単位で重ねる。#1617）の比較: v1 に部品 2・部品の仕様 1 を置いて承認し、v2 で部品 CMP-002 を消し（指す仕様 CS-002 が連鎖で消える）、トークンを足す
DESIGN_DIR = "requirements/design/data/"
DESIGN_V1 = [("w", f"docs/v1/{DESIGN_DIR}components.csv", "部品ID,名前\nCMP-001,Button\nCMP-002,Table\n"),
             ("w", f"docs/v1/{DESIGN_DIR}component-specs.csv", "番号,部品ID\nCS-002,CMP-002\n")]
V2D = (SIGNED_R[:-3] + DESIGN_V1 + [("c",), ("t", R1), ("t", B1)]
       + [("w", "docs/v2/removed.csv", "種類,対象,理由\n部品,CMP-002,表は使わない\n") if s[:2] == ("w", "docs/v2/removed.csv") else s for s in V2_CHANGES]
       + [("w", f"docs/v2/{DESIGN_DIR}tokens.csv", "トークン,値\ncolor.blue.600,#0055ff\n"),
          ("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")])


# 基盤要件（#950）の試料: 根拠は BASE の Q&A（Q-001 が反映済み・Q-005 が確認中）を指す
INFRA = "docs/v1/shared/infra.csv"
INFRA_HEAD = "項目,決定,理由,費用への影響,水準,根拠,状態\n"
INFRA_OK = (INFRA_HEAD + "言語,Python 3.12,保守の担当が読める,なし,,Q-001,決定\nDBMS,PostgreSQL 16,ライセンスが要らない,なし,,Q-001,決定\n"
            "ホスティング環境,AWS,既存の契約,月 5 万円,,Q-001,決定\n")
INFRA_UNDECIDED = INFRA_OK.replace("ホスティング環境,AWS,既存の契約,月 5 万円,,Q-001,決定", "ホスティング環境,,,,,Q-005,未決定")
INFRA_WARN = "基盤要件の表（shared/infra.csv）が無い"
# 目的の表（#1154）。承認したタグの時点の表から「目的と成功の判定」の節を作る
PURPOSES = "docs/v1/requirements/purposes.csv"
PURPOSES_HEAD = "id,上位,誰の課題か,内容,成功の判定,機能\n"
PURPOSES_OK = (PURPOSES_HEAD + "G-001,,受注の担当者,受注の入力の手間を減らす,,\n"
               "K-001,G-001,,1 件の受注の入力にかかる時間,5 分から 2 分以下に,F-001\n"
               "未定,,営業,見積りを早く出す,,\n")
PURPOSES_SECTION = "## 目的と成功の判定"


# 仕様書（#374）の試料: v1 に決定表・範囲の文書・図（書き出しあり／なし）・仕様書の手書き部分を足して承認する
DECISION = "docs/v1/shared/decision_table.csv"
SCOPE_MD = "# 範囲\n\n## 線\n\n既定の線\n\n## 範囲の外\n\n| 場面 | 原則 |\n| --- | --- |\n| ディスクがいっぱい | 失敗を見せる |\n\n## 付録\n\n付録の本文\n"
SVG = '<svg xmlns="http://www.w3.org/2000/svg"><text>構成</text></svg>\n'
SPEC_STEPS = [("w", DECISION, "会員,金額,割引\nシルバー,10000 未満,0%\nゴールド,すべて,5%\n"),
              ("w", "docs/v1/spec/scope.md", SCOPE_MD), ("w", "docs/v1/spec/a.md", "仕様 A\n"),
              ("w", "docs/v1/spec/arch.drawio.svg", SVG), ("w", "docs/v1/shared/chart.svg", SVG), ("w", "docs/v1/requirements/flow.drawio", "<mxfile/>\n"),
              ("w", "docs/v1/proposal/spec/01-notes.md", "## 試作で確かめること\n\n読み取りの速さ。\n")]
SIGNED_S = BASE[:-1] + SPEC_STEPS + [("c",), ("t", R1), ("t", B1)]
# 形式検査のモデル（#908）: モデルと記録と、書き出しの形をした図。spec/formalx.md はモデルではない（接頭辞だけ同じ）
FORMAL_STEPS = [("w", "docs/v1/spec/formal/order/Order.tla", "---- MODULE Order ----\n====\n"),
                ("w", "docs/v1/spec/formal/order/README.md", "記録\n"), ("w", "docs/v1/spec/formal/order/trace.svg", SVG),
                ("w", "docs/v1/spec/formalx.md", "x\n")]


def _render_diagrams():
    spec = importlib.util.spec_from_file_location("render_diagrams", SCRIPTS / "render-diagrams.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# 業務フロー（BPMN）の試料（#902）。書き出しの印は `render-diagrams.py` が書くのと同じ関数で付ける——本体が、書き出しの側が書く印を読めることを見る
_RD = _render_diagrams()
BPMN_SRC = '<?xml version="1.0" encoding="UTF-8"?>\n<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"/>\n'
BPMN_SRC_NEW = BPMN_SRC.replace("/>", "><bpmn:process id=\"p\"/></bpmn:definitions>")
DRAWIO_SRC = "<mxfile><diagram>画面</diagram></mxfile>\n"
DRAWIO_SRC_NEW = DRAWIO_SRC.replace("画面", "画面 2")


def marked(svg: str, source: str) -> str:
    return _RD.mark(svg.encode("utf-8"), _RD.source_digest(source.encode("utf-8"))).decode("utf-8")


FLOWS = "docs/v1/requirements/flows/"
BPMN_STEPS = [
    ("w", FLOWS + "受注.bpmn", BPMN_SRC), ("w", FLOWS + "受注.svg", marked(SVG, BPMN_SRC)),       # 今のソースの書き出し——載せて、名指ししない
    ("w", FLOWS + "出荷.bpmn", BPMN_SRC),                                                         # 書き出しが無い——載せていないと名指し
    ("w", FLOWS + "返品.bpmn", BPMN_SRC_NEW), ("w", FLOWS + "返品.svg", marked(SVG, BPMN_SRC)),   # ソースを直したあと書き出していない——古い
    ("w", FLOWS + "Order.BPMN", BPMN_SRC), ("w", FLOWS + "Order.svg", SVG),                       # 印が無い（名前と拡張子の大文字小文字が違う）
    # `X.bpmn.svg` は BPMN の書き出しと数えず、隣に `X.bpmn` があれば図としても載せない——「載せていない」とだけ出す（利用者の判断で P2-2 を直した）
    ("w", FLOWS + "問合せ.bpmn", BPMN_SRC), ("w", FLOWS + "問合せ.bpmn.svg", SVG),
    ("w", FLOWS + "凡例.bpmn.svg", SVG),                                                          # 隣に `.bpmn` の無い `X.bpmn.svg` はふつうの図
    # 作業ツリーが CRLF（`core.autocrlf`）で書き出した印——blob は LF。合う図と見る（1 パス目 CR-3）
    ("w", FLOWS + "請求.bpmn", BPMN_SRC), ("w", FLOWS + "請求.svg", marked(SVG, BPMN_SRC.replace("\n", "\r\n"))),
    ("w", "docs/v1/spec/画面.drawio", DRAWIO_SRC), ("w", "docs/v1/spec/画面.svg", marked(SVG, DRAWIO_SRC)),  # drawio の今の書き出し
    ("w", "docs/v1/spec/構成.drawio", DRAWIO_SRC_NEW), ("w", "docs/v1/spec/構成.svg", marked(SVG, DRAWIO_SRC)),  # drawio の古い書き出し（1 パス目 V-1）
    ("w", "docs/v1/spec/配置.drawio", DRAWIO_SRC), ("w", "docs/v1/spec/配置.drawio.svg", SVG),  # `X.drawio.svg` は drawio の書き出しと数える（鮮度は見ない）
]
SIGNED_BPMN = BASE[:-1] + SPEC_STEPS + BPMN_STEPS + [("c",), ("t", R1), ("t", B1)]
FIG_MISSING = "書き出し（`.svg`）が無いので載せていない図:"
FIG_STALE = "書き出しが今のソースと合わない図（"


def between(text: str | None, start: str, stop: str) -> str:
    """`start` から `stop`（無ければ終わり）まで。`start` が無ければ空。"""
    text = text or ""
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(stop, i + len(start))
    return text[i:j if j >= 0 else len(text)]


def bpmn_figures(r) -> bool:
    missing = between(r.spec, FIG_MISSING, FIG_STALE)
    stale = between(r.spec, FIG_STALE, "## ")
    return (made(r) and "| 図 | 9（書き出しが無いので載せていない図 3・書き出しが今のソースと合わない図 3） |" in r.spec
            and "![requirements/flows/受注.svg](spec-figure-03.svg)" in r.spec and "spec-figure-09.svg" in r.names
            and "![requirements/flows/凡例.bpmn.svg](spec-figure-02.svg)" in r.spec
            and "![requirements/flows/問合せ.bpmn.svg]" not in r.spec and "spec-figure-10.svg" not in r.names
            and "- `requirements/flows/出荷.bpmn`" in missing and "- `requirements/flow.drawio`" in missing
            and "- `requirements/flows/問合せ.bpmn`" in missing
            and "受注" not in missing and "Order" not in missing and "配置" not in missing and "請求" not in missing
            and "- `spec/構成.svg`（古い——ソース `spec/構成.drawio` を直したあと" in stale
            and "- `requirements/flows/返品.svg`（古い——ソース `requirements/flows/返品.bpmn` を直したあと" in stale
            and "- `requirements/flows/Order.svg`（印が無い" in stale
            and "受注" not in stale and "問合せ" not in stale and "画面" not in stale and "請求" not in stale and "配置" not in stale)
# 回答に「暫定で採用」と書いて反映済みにした行（#366 の実データの形）と、確認中のまま「暫定で採用」と書いた行。
# 暫定は `状態` だけで決まる（#404）——前者は確定の行、後者は未決定の質問
PROVISIONAL_QA = (QA_HEAD + QA_ROWS.replace("A（業務部が回答）", "A（推奨案を暫定で採用。開発側の指示）")
                  + "Q-007,要求確定,返品は？,A: 可 / B: 不可,A,理由,B（暫定で採用の予定）,—,確認中,\n")
PROVISIONAL = [("w", QA, PROVISIONAL_QA)] + BASE[1:] + [("t", R1), ("t", B1)]
# 回答に肯定の書き方で「暫定で採用します」と書いた行——状態が `反映済み` なので確定の行（文言は見ない。#404）
AFFIRMED = [("w", QA, QA_HEAD + QA_ROWS.replace("A（業務部が回答）", "A を暫定で採用します（業務部の確認待ち）"))] + BASE[1:] + [("t", R1), ("t", B1)]
# 確定した回答が暫定の経緯に触れただけの行（否定・取り下げの書き方が続く）——確定の行
SETTLED = [("w", QA, QA_HEAD + QA_ROWS.replace("A（業務部が回答）", "A（暫定で採用していた B を取り下げ、業務部が A に決定）"))] + BASE[1:] + [("t", R1), ("t", B1)]
STALE = ["proposal.md", "gantt.svg", "spec.md", "spec.pptx", "decisions.xlsx", "spec-figure-01.svg"]
# 出力と同じ場所に本体が置く印（#405）。試料の「前の出力」は、本体が書くのと同じ形の印と一緒に置く
MANIFEST = ".build-proposal"
# 手で置いたファイル（印に無い）。前 3 つは出力と同じ名前、最後は出力と関係の無い名前（#397）
HAND = ["proposal.md", "spec.md", "spec-figure-01.svg", "notes.md"]
HAND_TEXT = "手書き\n"


class Result:
    def __init__(self, code: int | None, output: str, text: str | None, svg: bool, again: str | None,
                 spec: str | None = None, names: frozenset = frozenset(), pptx: dict | None = None,
                 again_pptx: dict | None = None, again_spec: str | None = None, directory: Path | None = None):
        self.code, self.output, self.text, self.svg, self.again = code, output, text, svg, again
        # 出力の場所に残ったファイル（名前 → 中身。印も含む）
        self.files = ({p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()}
                      if directory is not None and directory.is_dir() else {})
        self.spec, self.names, self.again_spec = spec, names, again_spec
        self.pptx, self.again_pptx = pptx or {}, again_pptx or {}

    # 2 回目の生成を省いた回（`run_case(..., again=False)`。変異の回だけ）では、読んだ時点で `_AgainSkipped` を投げる
    again_run = True

    def __getattribute__(self, name):
        if name in ("again", "again_spec", "again_pptx") and not object.__getattribute__(self, "again_run"):
            raise _AgainSkipped(name)
        return object.__getattribute__(self, name)


def made(r: Result) -> bool:
    return r.code == 0 and r.text is not None and r.svg and r.spec is not None


def not_made(code: int) -> Callable[[Result], bool]:
    # 提案書だけでなく、仕様書・PPTX・図も 1 つも無い
    return lambda r: (r.code == code and r.text is None and not r.svg and r.spec is None and not r.names
                      and "提案書は作っていない" in r.output)


def section(text: str, head: str) -> str:
    """`head` の行から次の `#`・`##`・`###` の見出しまで。"""
    start = text.find(head)
    if start < 0:
        return ""
    end = re.search(r"^#{1,3} ", text[start + len(head):], re.M)
    return text[start:start + len(head) + (end.start() if end else len(text))]


def pptx_text(parts: dict) -> str:
    return "".join(re.findall(r"<a:t>([^<]*)</a:t>", "".join(v for k, v in sorted(parts.items()) if k.startswith("ppt/slides/slide"))))


def slide_texts(parts: dict) -> list[str]:
    """スライドごとの文字（スライドの番号の順）。"""
    names = sorted((k for k in parts if re.fullmatch(r"ppt/slides/slide\d+\.xml", k)), key=lambda k: int(re.sub(r"\D", "", k)))
    return ["".join(re.findall(r"<a:t>([^<]*)</a:t>", parts[k])) for k in names]


def collided(r: Result) -> bool:
    return r.code == 2 and "同じ名前になる" in r.output and r.text is None and r.spec is None and not r.names


def hand_kept(r: Result) -> bool:
    """手で置いたファイルが 1 つも消えず、書き換わってもいない（#397）。"""
    return all(r.files.get(name) == HAND_TEXT.encode("utf-8") for name in HAND)


def bad_out(word: str) -> Callable[[Result], bool]:
    # 引数の誤りは traceback ではなく 2（#398）
    return lambda r: r.code == 2 and word in r.output and "Traceback" not in r.output and "提案書は作っていない" in r.output


def pptx_ok(parts: dict) -> bool:
    """部品が揃い、XML がすべて整形式（開けるかは見ない——未証明）。"""
    import xml.dom.minidom
    need = {"[Content_Types].xml", "ppt/presentation.xml", "ppt/slides/slide1.xml"}
    if not need <= set(parts):
        return False
    try:
        for name, body in parts.items():
            if name.endswith(".xml") or name.endswith(".rels"):
                xml.dom.minidom.parseString(body.encode("utf-8"))
    except Exception:
        return False
    return True


# PPTX の差し替えスクリプト（#1289）の試料。`python3 <script> --materials <dir> --proposal-out <p> --spec-out <s>`
SCRIPT_OK = (
    "import sys, zipfile, pathlib\n"
    "a = dict(zip(sys.argv[1::2], sys.argv[2::2]))\n"
    "names = sorted(p.name for p in pathlib.Path(a['--materials']).iterdir())\n"
    "for key in ('--proposal-out', '--spec-out'):\n"
    "    with zipfile.ZipFile(a[key], 'w') as z:\n"
    "        z.writestr('ppt/x.xml', '<a>' + ','.join(names) + '</a>')\n"
)
SCRIPT_FAIL = "import sys\nprint('boom', file=sys.stderr)\nsys.exit(7)\n"
SCRIPT_NONE = "pass\n"
SCRIPT_NOTZIP = "import sys\nfor i in (4, 6):\n    open(sys.argv[i], 'w').write('x')\n"
# 範囲の文書を指す反映済みの質問を足した試料（範囲を決めた質問の 1 枚の既定の選び方）
SCOPE_ROW = "Q-009,要求確定,初版では帳票を作らない範囲でよいか,A: 作らない / B: 作る,A,理由,A（業務部が回答）,spec/scope.md,反映済み,\n"
SIGNED_SCOPE = [("w", QA, QA_HEAD + QA_ROWS + SCOPE_ROW)] + BASE[1:] + [("t", R1), ("t", B1)]


def xlsx_rows(blob: bytes | None) -> int:
    """別紙（xlsx）の行の数（見出しを含む）。zip として読めなければ -1。"""
    import io
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(blob or b"")) as z:
            return z.read("xl/worksheets/sheet1.xml").decode("utf-8").count("<row ")
    except (zipfile.BadZipFile, KeyError):
        return -1


# (名前, 手順, 前の出力を置くか, 判定)
CASES: list[tuple[str, list[tuple[str, ...]], bool, Callable[[Result], bool]]] = [
    ("作れるときは作る", SIGNED, False,
     lambda r: made(r) and "## 主な決定事項" in r.text and "| Q-001 | 割引は？ |" in r.text
     and "| 開発費 | 4,800,000 |" in r.text and "| 運用費（月額） | 120,000 |" in r.text
     and "2026-11-02 〜 2026-12-25" in r.text and "![ガントチャート](gantt.svg)" in r.text),
    ("未決定の質問を載せる", SIGNED, False,
     lambda r: made(r) and "承認の時点で未決定の質問（1 件）" in r.text and "| Q-005 |" in r.text),
    ("手書き部分はファイル名の順", SIGNED, False,
     lambda r: made(r) and 0 < r.text.find("## 背景と目的") < r.text.find("## 推奨案")),
    ("同じ入力から同じバイト", SIGNED, False, lambda r: made(r) and r.text == r.again),
    # 本体の判定は v1 に触れない。この試料が判別するのは名前の衝突で、OLD_NAMES で当てる（#309）
    ("素の v1 タグと共存する", BASE + [("t", "v1"), ("t", R1), ("t", B1)], False,
     lambda r: made(r) and "`signoff/v1/req-1`" in r.text),
    ("承認の記録を持たない", SIGNED, False, lambda r: made(r) and "承認済み" not in r.text and "承認の記録ではありません" in r.text),
    # 予算のタグは見積りを直した後、作業ツリーはさらにその後に直している
    ("承認したタグの時点の見積り", BASE + [("t", R1), ("w", ESTIMATE, estimate("5000000")), ("c",),
                                    ("t", B1), ("w", ESTIMATE, estimate("9999999")), ("c",)], False,
     lambda r: made(r) and "5,000,000" in r.text and "9,999,999" not in r.text and "4,800,000" not in r.text),
    ("承認の後に直した Q&A 表は入らない", SIGNED + [("w", QA, QA_HEAD + QA_ROWS.replace("割引は？", "割引は本当に？")), ("c",)],
     False, lambda r: made(r) and "割引は？" in r.text and "割引は本当に？" not in r.text),
    ("一致しないと作らない", BASE + [("t", R1), ("w", QA, QA_HEAD), ("c",), ("t", B1)],
     False, not_made(1)),
    ("前の提案書を消す", BASE + [("t", R1), ("w", QA, QA_HEAD), ("c",), ("t", B1)],
     True, lambda r: not_made(1)(r) and r.output.count("前に作った出力を消した") == len(STALE)),
    ("照合していないと作らない", BASE, True, not_made(2)),
    # 要求確定の時点に暫定の回答が残る（#325）——照合の 3 をそのまま返し、前の出力も消す
    ("暫定の回答が残ると作らない",
     [("w", QA, QA_HEAD + QA_ROWS.replace("A（業務部が回答）,決定表 4 行目,反映済み",
                                          "A（推奨案を暫定で採用。業務部 2026-10-21 の指示）,決定表 4 行目,暫定反映"))]
     + BASE[1:] + [("t", R1), ("t", B1)],
     True, lambda r: not_made(3)(r) and "暫定の回答（暫定反映）が 1 件残る" in r.output
     and r.output.count("前に作った出力を消した") == len(STALE)),
    # 目的と成功の判定（#1154）——承認したタグ（要求確定）の時点の全体の目的の表から
    ("目的の表から目的と成功の判定の節を作る", BASE[:-1] + [("w", PURPOSES, PURPOSES_OK), ("c",), ("t", R1), ("t", B1)], False,
     lambda r: made(r) and "| G-001 | 目的 |  | 受注の担当者 | 受注の入力の手間を減らす |  |  |" in r.text
     and "| K-001 | 指標 | G-001 |  | 1 件の受注の入力にかかる時間 | 5 分から 2 分以下に | F-001 |" in r.text
     and "| 未定 | — |  | 営業 | 見積りを早く出す |  |  |" in r.text
     and 0 < r.text.find("## 背景と目的") < r.text.find(PURPOSES_SECTION) < r.text.find("## 主な決定事項")),
    ("目的の表が無ければ節を出さない", SIGNED, False, lambda r: made(r) and "目的と成功の判定" not in r.text),
    ("承認の後に足した目的の表は入らない", SIGNED + [("w", PURPOSES, PURPOSES_OK), ("c",)], False,
     lambda r: made(r) and "目的と成功の判定" not in r.text),
    ("目的の表の見出しが違えば作らない", BASE[:-1] + [("w", PURPOSES, PURPOSES_OK.replace("誰の課題か,内容", "内容,誰の課題か", 1)), ("c",),
                                                  ("t", R1), ("t", B1)], True,
     lambda r: not_made(1)(r) and "signoff/v1/req-1:requirements/purposes.csv: 見出しの行が決まり（id,上位,誰の課題か,内容,成功の判定,機能）と違う" in r.output),
    ("目的の表の先頭が空行なら作らない", BASE[:-1] + [("w", PURPOSES, "\n" + PURPOSES_OK), ("c",), ("t", R1), ("t", B1)], True,
     lambda r: not_made(1)(r) and "signoff/v1/req-1:requirements/purposes.csv: 見出しの行が決まり" in r.output),
    ("目的の表が空のファイルなら作らない", BASE[:-1] + [("w", PURPOSES, ""), ("c",), ("t", R1), ("t", B1)], True,
     lambda r: not_made(2)(r) and "signoff/v1/req-1:requirements/purposes.csv: 空のファイル" in r.output),
    ("目的の表の列の数が違えば作らない", BASE[:-1] + [("w", PURPOSES, PURPOSES_OK + "K-002,G-001,,a\n"), ("c",), ("t", R1), ("t", B1)], True,
     lambda r: not_made(1)(r) and "列の数が見出しと違う行がある（空行を除いて 4 行目）" in r.output),
    # 基盤要件のゲート（#950）——承認したタグ（要求確定）の時点の全体に当てる
    ("基盤要件が決まっていれば作る", BASE[:-1] + [("w", INFRA, INFRA_OK), ("c",), ("t", R1), ("t", B1)], False,
     lambda r: made(r) and INFRA_WARN not in r.output and "関門（基盤要件" not in r.output),
    ("基盤要件が未決定なら作らない", BASE[:-1] + [("w", INFRA, INFRA_UNDECIDED), ("c",), ("t", R1), ("t", B1)], True,
     lambda r: not_made(1)(r) and "signoff/v1/req-1: shared/infra.csv:4: ホスティング環境 が未決定（根拠 Q-005 の回答待ち）" in r.output
     and "関門（基盤要件" in r.output and r.output.count("前に作った出力を消した") == len(STALE)),
    ("承認の後に決めた基盤要件は入らない", BASE[:-1] + [("w", INFRA, INFRA_UNDECIDED), ("c",), ("t", R1), ("t", B1),
                                             ("w", INFRA, INFRA_OK), ("c",)], False,
     lambda r: not_made(1)(r) and "ホスティング環境 が未決定" in r.output),
    ("基盤要件の表が無ければ警告して作る", SIGNED, False, lambda r: made(r) and f"signoff/v1/req-1: {INFRA_WARN}" in r.output),
    ("基盤要件の表が読めなければ作らない", BASE[:-1] + [("w", INFRA, ""), ("c",), ("t", R1), ("t", B1)], False,
     lambda r: not_made(2)(r) and "shared/infra.csv: 空のファイル" in r.output),
    ("見積りが決まりに反すると作らない", BASE[:2] + [("w", ESTIMATE, estimate('"4,800,000"'))] + BASE[3:]
     + [("t", R1), ("t", B1)], False, not_made(1)),
    ("見積りが無いと作らない", [s for s in SIGNED if s[:2] != ("w", ESTIMATE)], False,
     lambda r: not_made(1)(r) and "承認の時点に無い" in r.output),
    ("手書き部分が無いと作らない", [s for s in SIGNED if not (len(s) > 1 and s[1].startswith("docs/v1/proposal/"))],
     False, lambda r: not_made(1)(r) and "手書き部分" in r.output),
    # ---- 版
    ("作業中の版から作る", V2, False,
     lambda r: made(r) and "| Q-006 | 返品は？ |" in r.text and "Q-001" not in r.text and "700,000" in r.text
     and "4,800,000" not in r.text and "## 変更の背景" in r.text and "## 推奨案" not in r.text
     and "`docs/v2/shared/`" in r.text and "`signoff/v2/req-1`" in r.text),
    ("版を指定して作る", V2 + [("arg", "--version", "1")], False,
     lambda r: made(r) and "| Q-001 | 割引は？ |" in r.text and "Q-006" not in r.text and "`docs/v1/shared/`" in r.text),
    # v2 の手書き部分が無い——v1 の手書き部分で代わりに作らない
    ("作業中の版の手書き部分が無いと作らない",
     [s for s in V2 if not (len(s) > 1 and s[1].startswith("docs/v2/proposal/"))], False,
     lambda r: not_made(1)(r) and "docs/v2/proposal" in r.output),
    # v2 以降は差分だけ——Q&A を足さない版は qa.csv を置かない（versions.md）。それでも作れる
    ("Q&A を足さない版でも作る", [s for s in V2 if not (len(s) > 1 and s[1] == "docs/v2/shared/qa.csv")]
     + [("w", "docs/v2/requirements/returns.md", "x\n"), ("c",), ("t", "signoff/v2/req-2"), ("t", "signoff/v2/budget-2")],
     False, lambda r: made(r) and "（反映済みの決定事項はありません）" in r.text and "Q-001" not in r.text
     and "700,000" in r.text),
    # v1 は qa.csv が要る（v2 以降の扱いを v1 に広げない）
    ("v1 は Q&A 表が無いと作らない", [s for s in SIGNED if s[:2] != ("w", QA)]
     + [("w", "docs/v1/shared/nfr.csv", "x\n"), ("c",), ("t", "signoff/v1/req-2"), ("t", "signoff/v1/budget-2")],
     False, lambda r: not_made(1)(r) and "docs/v1/shared/qa.csv: 承認の時点に無い" in r.output),
    # ---- 前の版との比較（v2 以降）
    ("前の版との比較を載せる", V2C, False,
     lambda r: made(r) and "## 前の版（v1）からの変更" in r.text
     and "| Q&A | 1 | 1 | 1 |" in r.text and "| 機能 | 1 | 1 | 1 |" in r.text and "| ファイル | 1 | 1 | 1 |" in r.text
     and "| Q-001 | 変更 | 割引は？ | A（業務部が回答） | B（業務部が回答） | — |" in r.text
     and "| Q-006 | 追加 | 返品は？ | — | A | — |" in r.text
     and "| Q-005 | 削除 | 夜間は止めてよいか | 未回答 | — | 夜間の停止を決めた |" in r.text
     and "| F-002 | 変更 | 送料（離島） | — |" in r.text and "| F-003 | 追加 | 返品 | — |" in r.text
     and "| F-001 | 削除 | 割引 | 割引を廃止した |" in r.text
     and "| requirements/a.md | 変更 | — |" in r.text and "| requirements/c.md | 追加 | — |" in r.text
     and "| requirements/b.md | 削除 | a.md に統合した |" in r.text
     and "same.md" not in r.text
     and "この版（v2）の差分の見積り" in r.text
     and r.text.find("## 変更の背景") < r.text.find("## 前の版（v1）からの変更") < r.text.find("## 主な決定事項")),
    ("比較も同じ入力から同じバイト", V2C, False, lambda r: made(r) and r.text == r.again),
    # 画面の表（#1152）。#1091 の後、比較は画面・項目・遷移の変更を「変更なし」と出していた
    ("画面の表の変更を比較に載せる", V2S, False,
     lambda r: made(r) and "| 画面 | 1 | 1 | 1 |" in r.text and "| 項目 | 1 | 0 | 0 |" in r.text and "| 遷移 | 0 | 0 | 1 |" in r.text
     and "### 画面" in r.text and "### 項目" in r.text and "### 遷移" in r.text
     and "| S-003 | 追加 | 返品 | — |" in r.text and "| S-001 | 変更 | 一覧（改） | — |" in r.text
     and "| S-002 | 削除 | 詳細 | 詳細を一覧に統合した |" in r.text
     and "| I-002 | 追加 | — | — |" in r.text
     and "| T-001 | 削除 | — | 画面 S-002 を消した: 詳細を一覧に統合した |" in r.text
     and "（前の版からの変更はありません）" not in r.text),
    ("画面の表だけの変更でも変更なしと言わない",
     SIGNED_R[:-3] + SCREENS_V1 + [("c",), ("t", R1), ("t", B1)]
     + [("w", "docs/v2/feasibility/schedule.csv", SCHEDULE_CSV), ("w", "docs/v2/feasibility/estimate.csv", estimate("700000")),
        ("w", "docs/v2/proposal/01-change.md", "## 変更の背景\n\n画面だけ。\n"), ("w", f"docs/v2/{SCREENS_DIR}screens.csv", "画面ID,画面名\nS-002,詳細（改）\n"),
        ("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "（前の版からの変更はありません）" not in r.text and "| S-002 | 変更 | 詳細（改） | — |" in r.text),
    # デザインの表（#1617）——表のある種類だけを載せる（画面の種類も、表の無いパターン・規則も載らない）。連鎖で消えた仕様の行に消した部品の理由
    ("デザインの表の変更を比較に載せる", V2D, False,
     lambda r: made(r) and "| 部品 | 0 | 0 | 1 |" in r.text and "| 部品の仕様 | 0 | 0 | 1 |" in r.text and "| トークン | 1 | 0 | 0 |" in r.text
     and "### 部品" in r.text and "| CMP-002 | 削除 | — | 表は使わない |" in r.text
     and "| CS-002 | 削除 | — | 部品 CMP-002 を消した: 表は使わない |" in r.text and "| color.blue.600 | 追加 | — | — |" in r.text
     and "| 画面 |" not in r.text and "| パターン |" not in r.text and "| 規則 |" not in r.text),
    # 既定のデザインの PPTX は鍵の列を落とす——題を持たないデザインの表の種類は鍵を題に入れて、どれが変わったかを残す（#1617 の /code-review 1 パス目）
    ("デザインの表の変更を PPTX にも鍵で載せる", V2D + [("arg", "--pptx")], False,
     lambda r: made(r) and all(key in pptx_text(r.pptx.get("proposal.pptx", {})) for key in ("CMP-002", "CS-002", "color.blue.600"))),
    ("画面の表を持たない正本は比較に画面を載せない", V2C, False,
     lambda r: made(r) and (lambda part: "### 画面" not in part and "### 項目" not in part and "### 遷移" not in part
                            and "| 画面 |" not in part and "| 項目 |" not in part and "| 遷移 |" not in part
                            and "| 種類 | 追加 | 変更 | 削除 |\n| --- | --- | --- | --- |\n| Q&A | 1 | 1 | 1 |\n| 機能 | 1 | 1 | 1 |\n| ファイル | 1 | 1 | 1 |\n" in part)(
         r.text.split("## 前の版（v1）からの変更")[1].split("\n## ")[0])),
    ("足しただけの版は追加だけを載せる", V2, False,
     lambda r: made(r) and "| Q&A | 1 | 0 | 0 |" in r.text and "### Q&A" in r.text and "### 機能" not in r.text),
    ("変更が無い版", SIGNED + [("w", "docs/v2/feasibility/schedule.csv", SCHEDULE_CSV),
                             ("w", "docs/v2/feasibility/estimate.csv", estimate("700000")),
                             ("w", "docs/v2/proposal/01-change.md", "## 変更の背景\n\n見直しだけ。\n"), ("c",),
                             ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "（前の版からの変更はありません）" in r.text),
    # 比較は req のタグの時点から作る——承認の後に作業ツリーとコミットで足した要求は載らない
    ("承認の後に直した差分は比較に入らない", V2C + [("w", "docs/v2/requirements/late.md", "L\n"), ("c",)], False,
     lambda r: made(r) and "| requirements/c.md | 追加 |" in r.text and "late.md" not in r.text),
    # 比較は req のタグの時点から作る——2 つのタグの間で removed.csv の理由の列だけを変える（照合は理由を比べないので通る。
    # 提案書の「削除の理由」は req のタグの時点のもの）。#375 で一度「等価変異」として外し、関門に反証された
    ("比較は要求のタグの時点から作る", SIGNED_R + V2_CHANGES + [("c",), ("t", "signoff/v2/req-1"),
                                    ("w", "docs/v2/removed.csv", "種類,対象,理由\nQ&A,Q-005,予算側でだけ書き換えた理由\n"
                                     "ファイル,requirements/b.md,a.md に統合した\n機能,F-001,割引を廃止した\n"),
                                    ("c",), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "夜間の停止を決めた" in r.text and "予算側でだけ書き換えた理由" not in r.text),
    # req のタグと budget のタグの間に要求を足すと、照合が 1 で止める（#375。見積りの根拠が承認と違う）
    ("2 つのタグの間に要求を足すと照合で止まる", SIGNED_R + V2_CHANGES + [("c",), ("t", "signoff/v2/req-1"),
                                             ("w", "docs/v2/requirements/between.md", "B\n"), ("c",), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "docs/v2/requirements/between.md" in r.output),
    # 大文字小文字だけ違うパスは写す前に断る——区別しない FS では上書きし合い、先に置いたリンクを辿って外に書きうる
    ("大文字小文字だけ違うパスは比較で断る", V2C[:-3] + [("i", "docs/v2/requirements/C.md", "100644", "X\n"), ("c",),
                                          ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "写すと同じ場所に書かれる" in r.output and "requirements/C.md" in r.output),
    ("リンクと大文字小文字だけ違うファイルは比較で断る", V2C[:-3] + [("i", "docs/v2/requirements/L", "120000", "x"),
                                                    ("i", "docs/v2/requirements/l", "100644", "OVER\n"), ("c",),
                                                    ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "写すと同じ場所に書かれる" in r.output),
    ("ファイルとディレクトリが大文字小文字だけ違うと比較で断る", V2C[:-3] + [("i", "docs/v2/requirements/D", "100644", "X\n"),
                                                           ("i", "docs/v2/requirements/d/y.md", "100644", "Y\n"), ("c",),
                                                           ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "ファイルとディレクトリの両方" in r.output and "写すと同じ場所に書かれる" in r.output),
    # ファイル名は違ってもディレクトリだけが大文字小文字違い——区別しない FS では片方のディレクトリに寄り、git に無いパスが載る
    ("ディレクトリが大文字小文字だけ違うと比較で断る", V2C[:-3] + [("i", "docs/v2/requirements/Dir/a.md", "100644", "A\n"),
                                                      ("i", "docs/v2/requirements/dir/b.md", "100644", "B\n"), ("c",),
                                                      ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "ディレクトリ" in r.output and "requirements/dir" in r.output
     and "写すと同じ場所に書かれる" in r.output),
    # 大文字小文字ではなく Unicode の正規化（NFC/NFD）だけが違うディレクトリ——macOS の FS では同じ場所になる。
    # 出力に NFD の綴りが出ることまで見る（索引で NFC に潰れていれば衝突が起きず、提案書が作られて赤になる）
    ("ディレクトリが正規化だけ違うと比較で断る", V2C[:-3] + [("i", f"docs/v2/requirements/x/{NFC_E}/a.md", "100644", "A\n"),
                                                    ("i", f"docs/v2/requirements/x/{NFD_E}/b.md", "100644", "B\n"), ("c",),
                                                    ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and f"requirements/x/{NFD_E}" in r.output and f"requirements/x/{NFC_E}" in r.output
     and "写すと同じ場所に書かれる" in r.output),
    # 版の直下の、置き場所・removed.csv と綴りだけ違う名前も写して、重ね合わせに断らせる（#276）——写さないと、作業ツリーの差分
    # （区別しない FS では Removed.csv を removed.csv として読み、v2 でも置く same.md を消して 1）と食い違い、提案書だけ作れてしまう
    ("綴りの違う Removed.csv は比較で断る", SIGNED_R + [("w", "docs/v2/Removed.csv", "種類,対象,理由\nファイル,requirements/same.md,置き直した\n")
                                               if s[:2] == ("w", "docs/v2/removed.csv") else s for s in V2_CHANGES]
     + [("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "docs/v2/Removed.csv: removed.csv と大文字小文字" in r.output),
    # v2 に綴りどおりの shared/ を置かない——並べると、写す前の衝突の検査（別の 1）が先に断り、この経路を通らない
    ("綴りの違う Shared/ は比較で断る", SIGNED_R + [s for s in V2_CHANGES if s[:2] != ("w", "docs/v2/shared/qa.csv")]
     + [("i", "docs/v2/Shared/nfr.csv", "100644", "x\n"), ("c",),
                                           ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "docs/v2/Shared: shared と大文字小文字" in r.output),
    # 内部の層は綴りどおりの spec/qa-dev.csv だけを外す（#276）——spec/QA-dev.csv は写したまま重ね合わせに渡り、重ね合わせが
    # 置き場所の中の構造ファイルの綴り違いとして断る（1。作業ツリーで重ねても同じ答え。#511）。**判別できるのは区別しない FS だけ**
    # （区別する FS では綴りを見ずに外しても当たらない。区別しない FS で外すと重ね合わせが通って作ってしまう）——変異は CASE_FOLD_ONLY
    ("綴りの違う内部の表は重ね合わせが断る", V2C[:-3] + [("i", "docs/v2/spec/QA-dev.csv", "100644", "x\n"), ("c",),
                                                ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "spec/QA-dev.csv: spec/qa-dev.csv と大文字小文字" in r.output),
    # 重ね合わせが読まないもの（版の外・版の中の重ねない置き場所）は写さない——そこで並んでも比較は作れる
    ("重ね合わせが読まないものは写さない", V2C[:-3] + [("i", "docs/notes/A.md", "100644", "X\n"), ("i", "docs/notes/a.md", "100644", "Y\n"),
                                              ("i", "docs/v2/proposal/N.md", "100644", "X\n"), ("i", "docs/v2/proposal/n.md", "100644", "Y\n"),
                                              ("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "| requirements/c.md | 追加 |" in r.text),
    # 内部の層の Q&A（spec/qa-dev.csv の D-）は決裁者に見せない——比較の節にも件数にも入れない（#339）
    ("内部の Q&A は比較に載せない", V2C[:-3] + [("w", "docs/v2/spec/qa-dev.csv", QA_HEAD
                                             + "D-001,仕様レビュー,ワーカーを分けるか,A: 分ける / B: 分けない,B,費用,B（開発）,spec/a.md,反映済み,\n"),
                                            ("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "D-001" not in r.text and "ワーカーを分けるか" not in r.text and "| Q&A | 1 | 1 | 1 |" in r.text
     and "Q&A（内部）" not in r.text),
    # 内部の表は比べる前に外す——内部の表の決まりの違反（`暫定反映`・前の版に無い D- を消す）でも、照合と同じく提案書は作れる
    ("内部の表の違反でも比較を作る", V2C[:-3] + [("w", "docs/v2/spec/qa-dev.csv", QA_HEAD
                                               + "D-001,仕様レビュー,ワーカーを分けるか,A: 分ける / B: 分けない,B,費用,B（開発）,spec/a.md,暫定反映,\n"),
                                              ("w", "docs/v2/removed.csv", "種類,対象,理由\nQ&A,Q-005,夜間の停止を決めた\n"
                                               "ファイル,requirements/b.md,a.md に統合した\n機能,F-001,割引を廃止した\nQ&A,D-009,共有へ移した（Q-007）\n"),
                                              ("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "D-00" not in r.text and "| Q&A | 1 | 1 | 1 |" in r.text),
    # 前の版（v1）の内部の表も比べる前に外す——v1 の内部の表の違反（`暫定反映`）で比較が作れなくならない（#343）
    ("前の版の内部の表の違反でも比較を作る",
     SIGNED_R[:-3] + [("w", "docs/v1/spec/qa-dev.csv", QA_HEAD
                       + "D-001,仕様レビュー,ワーカーを分けるか,A: 分ける / B: 分けない,B,費用,B（開発）,spec/a.md,暫定反映,\n"),
                      ("c",), ("t", R1), ("t", B1)] + V2_CHANGES + [("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")],
     False, lambda r: made(r) and "D-001" not in r.text and "| Q&A | 1 | 1 | 1 |" in r.text),
    ("v1 は比較の節を持たない", SIGNED_R, False,
     lambda r: made(r) and "前の版" not in r.text and "差分の見積り" not in r.text),
    # 重ね合わせが作れない（前の版に無いものを消す）——比較を作れないので書かない
    ("比較を作れないと作らない", SIGNED_R + [s if s[:2] != ("w", "docs/v2/removed.csv")
                                    else ("w", "docs/v2/removed.csv", "種類,対象,理由\n機能,F-999,誤記\n")
                                    for s in V2_CHANGES] + [("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")],
     False, lambda r: not_made(1)(r) and "前の版との比較を作れない" in r.output and "F-999" in r.output),
    ("版の中のシンボリックリンクは比較で断る", V2C[:-2] + [("l", "docs/v2/requirements/link.md", "../../v1/requirements/a.md"), ("c",),
                                              ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: not_made(1)(r) and "シンボリックリンク" in r.output and "link.md" in r.output),
    # ---- 暫定の回答（#366。判別は check-qa-csv.py の is_provisional——`状態` だけで決める。#404）
    # `反映済み` に「暫定で採用」と書いた行は確定の行——主な決定事項に載り、暫定の節は 0 件（暫定反映 の行は照合の 3 で作らない）
    ("文言だけ暫定の反映済みは決定事項に載せる", PROVISIONAL, False,
     lambda r: made(r) and "| Q-001 | 割引は？ | A（推奨案を暫定で採用。開発側の指示） |" in section(r.text, "## 主な決定事項")
     and "（ありません）" in section(r.text, "## 利用者にまだ確かめていない決定（0 件）")),
    # 確認中の行は「暫定で採用」と書いてあっても反映していない——未決定の質問に載り、暫定の節には載らない
    ("確認中の行は暫定にしない", PROVISIONAL, False,
     lambda r: made(r) and "| Q-007 |" in section(r.text, "## 承認の時点で未決定の質問（2 件）")
     and "Q-007" not in section(r.text, "## 利用者にまだ確かめていない決定")),
    # 陽性対照: 確定の書き方の反映済みの行は決定事項に載り、暫定の節は 0 件
    ("確定した行は暫定にしない", SIGNED, False,
     lambda r: made(r) and "| Q-001 | 割引は？ |" in section(r.text, "## 主な決定事項")
     and "（ありません）" in section(r.text, "## 利用者にまだ確かめていない決定（0 件）")),
    ("否定・取り下げの書き方は暫定にしない", SETTLED, False,
     lambda r: made(r) and "| Q-001 | 割引は？ |" in section(r.text, "## 主な決定事項")
     and "（ありません）" in section(r.text, "## 利用者にまだ確かめていない決定（0 件）")),
    ("肯定の書き方も文言では暫定にしない", AFFIRMED, False,
     lambda r: made(r) and "| Q-001 | 割引は？ |" in section(r.text, "## 主な決定事項")
     and "（ありません）" in section(r.text, "## 利用者にまだ確かめていない決定（0 件）") and "前の版までの" not in r.text),
    # v2 以降の暫定の節は、その版の Q&A だけを見ていると言う（前の版の暫定の行は載せない——D2）
    ("v2 の暫定の節はこの版の Q&A と書く", V2C, False,
     lambda r: made(r) and "## この版の Q&A で利用者にまだ確かめていない決定（" in r.text
     and "前の版までの Q&A の暫定の行はここに載らない" in r.text),
    # PPTX では、暫定の節は概要の枚と分けた 1 枚（0 件でも出す）
    ("暫定の節は決定事項のスライドと分ける", SIGNED + [("arg", "--pptx")], False,
     lambda r: made(r) and any(t.startswith("利用者にまだ確かめていない決定") for t in slide_texts(r.pptx.get("proposal.pptx", {})))
     and not any("利用者と決めたことの概要" in t and "利用者にまだ確かめていない決定" in t
                 for t in slide_texts(r.pptx.get("proposal.pptx", {})))),
    ("承認の後に書き足した暫定は載らない", SIGNED + [("w", QA, PROVISIONAL_QA), ("c",)], False,
     lambda r: made(r) and "## 利用者にまだ確かめていない決定（0 件）" in r.text and "Q-007" not in r.text),
    # ---- 仕様書（#371）
    ("仕様書を作る", SIGNED_S, False,
     lambda r: made(r) and "[spec.md](spec.md)" in r.text and "[proposal.md](proposal.md)" in r.spec
     and "`signoff/v1/req-1`" in r.spec and "承認の記録ではありません" in r.spec
     and "## 試作で確かめること" in r.spec
     and "| 決定表の行（見出しを除く） | 2 |" in r.spec and "| Q&A（共有。v1 から重ねた全体） | 2（決定 1・暫定 0・未決定 1） |" in r.spec
     and "| 会員 | 金額 | 割引 |" in r.spec and "| ゴールド | すべて | 5% |" in r.spec
     and "| ディスクがいっぱい | 失敗を見せる |" in section(r.spec, "## 範囲の外") and "付録の本文" not in r.spec
     and "![spec/arch.drawio.svg](spec-figure-01.svg)" in r.spec and "spec-figure-01.svg" in r.names
     and "- `requirements/flow.drawio`" in r.spec and "| 図 | 1（書き出しが無いので載せていない図 1・書き出しが今のソースと合わない図 0） |" in r.spec
     and FIG_STALE not in r.spec
     and "—（中間表現が無い）" in r.spec and "| spec/a.md |" in r.spec and not r.pptx),
    # 業務フロー（BPMN）の書き出しを載せ、書き出しの無い `.bpmn` と、今のソースと合わない書き出しを名指しする（#902）
    ("仕様書に BPMN の書き出しを載せる", SIGNED_BPMN, False, bpmn_figures),
    # 合わない図の見出しは、図を載せない PPTX でも偽にならない（利用者の判断で P2-7 を直した）
    ("合わない図の見出しは PPTX でも偽にならない", SIGNED_BPMN + [("arg", "--pptx")], False,
     lambda r: made(r) and "spec.pptx" in (r.pptx or {}) and "の図にも載せている" in pptx_text(r.pptx["spec.pptx"])
     and "返品.svg" in pptx_text(r.pptx["spec.pptx"]) and "上に載せた" not in pptx_text(r.pptx["spec.pptx"])
     and "PNG にする道具" in pptx_text(r.pptx["spec.pptx"])),
    # `Spec.html` は PPTX が `Spec.pptx`——仕様書の PPTX と大文字小文字だけ違う（区別しない FS では同じファイル）
    ("出力の名前が仕様書の PPTX と重なると作らない", SIGNED + [("out", "Spec.html"), ("arg", "--pptx")], False,
     collided),
    ("出力の名前がガントチャートと重なると作らない", SIGNED + [("out", "Gantt.svg")], False, collided),
    ("出力が PPTX の名前だと作らない", SIGNED + [("out", "proposal.pptx"), ("arg", "--pptx")], False, collided),
    ("出力の名前が図と重なると作らない", SIGNED + [("out", "spec-figure-01.md")], False, collided),
    ("出力の名前が印と重なると作らない", SIGNED + [("out", MANIFEST)], False, collided),
    # ---- 何を消すか（#397・#398・#405）
    # 印に無いファイルは、名前が出力と同じでも消さない——失敗の経路でも、作れる経路でも
    ("手で置いたファイルは作れないときも消さない", BASE + [("t", R1), ("w", QA, QA_HEAD), ("c",), ("t", B1)], "hand",
     lambda r: r.code == 1 and hand_kept(r) and "前に作った出力を消した" not in r.output),
    ("手で置いたファイルを上書きしない", SIGNED, "hand",
     lambda r: r.code == 2 and hand_kept(r) and "上書きしない" in r.output and not r.svg and MANIFEST not in r.files
     and set(r.files) == set(HAND)),
    # 手で置いたのが仕様書だけでも上書きしない——提案書の名前だけ見る検査を判別する（#405 の 2 パス目）
    ("手で置いた仕様書だけでも上書きしない", SIGNED, "handspec",
     lambda r: r.code == 2 and "上書きしない" in r.output and r.files == {"spec.md": HAND_TEXT.encode("utf-8")}),
    # 印が同じ場所の外を名指ししても、外は消さない
    ("印が外を名指ししても消さない", BASE + [("t", R1), ("w", QA, QA_HEAD), ("c",), ("t", B1)], "evil",
     lambda r: r.code == 1 and hand_kept(r) and "前に作った出力を消した" not in r.output),
    # 名前の衝突で止まっても、印の名指しする前の出力は消す（残すと今回のものと取り違える。#398）
    ("名前の衝突で止まっても前の出力を消す", SIGNED + [("out", "Spec.html"), ("arg", "--pptx")], True,
     lambda r: collided(r) and r.output.count("前に作った出力を消した") == len(STALE) and not r.files),
    # `--out` の誤りは traceback ではなく 2（#398）
    ("出力先が . だと 2", SIGNED + [("rawout", ".")], False, bad_out("名前が無い")),
    ("出力先が / だと 2", SIGNED + [("rawout", "/")], False, bad_out("名前が無い")),
    ("出力先が .. だと 2", SIGNED + [("rawout", "..")], False, bad_out("名前が無い")),
    ("出力先がディレクトリだと 2", SIGNED + [("rawout", "docs")], False, bad_out("ディレクトリ")),
    # ディレクトリを渡したなら、指したつもりのその中の前の出力も消す（`--out` の親だけ消すと残る。#405 の 1 パス目）
    ("出力先がディレクトリならその中の前の出力を消す", SIGNED + [("rawout", "build/proposal")], True,
     lambda r: bad_out("ディレクトリ")(r) and r.output.count("前に作った出力を消した") == len(STALE) and not r.files),
    # 印は 1 行 1 名前で前後の空白を落とし `#` の行を飛ばすので、そう読み違える名前では作らない（#405 の 1 パス目）
    ("出力の名前が空白で始まると 2", SIGNED + [("out", " notes.md")], False, bad_out("空白")),
    ("出力の名前が空白で終わると 2", SIGNED + [("out", "notes.md ")], False, bad_out("空白")),
    # 落とすのは前後だけなので、名前の途中の空白は読み違えない——拒まずに作る（#442）
    ("出力の名前の途中の空白は通る", SIGNED + [("out", "my proposal.md")], False,
     lambda r: made(r) and "my proposal.md" in r.files.get(MANIFEST, b"").decode("utf-8")),
    ("出力の名前が改行を含むと 2", SIGNED + [("out", "x\nY.md")], False, bad_out("改行")),
    ("出力の名前が # で始まると 2", SIGNED + [("out", "#draft.md")], False, bad_out("`#`")),
    # 印を読む側は `\` を含む名前を捨て、印は UTF-8 で書く——どちらも印に残せない（#405 の 2 パス目）
    ("出力の名前が \\ を含むと 2", SIGNED + [("out", "a\\b.md")], False, bad_out("`\\`")),
    ("出力の名前が UTF-8 で書けないと 2", SIGNED + [("out", "x\udcff.md")], False, bad_out("UTF-8")),
    # 出力の親が普通のファイルでも traceback の 1（照合の不一致と同じ値）にしない
    ("出力の親がファイルだと 2", SIGNED + [("w", "afile", "x\n"), ("rawout", "afile/proposal.md")], False, bad_out("書けない")),
    ("範囲の外の節が空", [s if s[:2] != ("w", "docs/v1/spec/scope.md") else ("w", "docs/v1/spec/scope.md", "# 範囲\n\n## 範囲の外\n\n## 付録\n\nX\n")
                       for s in SIGNED_S], False,
     lambda r: made(r) and "「範囲の外」の節は空" in r.spec and "節が無い" not in r.spec),
    ("仕様書も同じ入力から同じバイト", SIGNED_S, False, lambda r: made(r) and r.spec == r.again_spec),
    # 承認の後に直した決定表・足した仕様は入らない
    ("仕様書は承認したタグの時点から", SIGNED_S + [("w", DECISION, "会員,金額,割引\nブロンズ,すべて,1%\n"),
                                       ("w", "docs/v1/spec/late.md", "L\n"), ("c",)], False,
     lambda r: made(r) and "| ゴールド | すべて | 5% |" in r.spec and "ブロンズ" not in r.spec and "late.md" not in r.spec),
    ("仕様書の材料が無くても作る", SIGNED, False,
     lambda r: made(r) and "—（決定表が無い）" in r.spec and "「範囲の外」の節が無い" in r.spec
     and "（図はありません）" in r.spec and "手書き部分（`docs/v1/proposal/spec/*.md`）はありません" in r.spec
     and "## 試作" not in r.text and not r.names),
    # 仕様書の手書き部分は提案書に入らない（提案書の手書き部分は proposal/ の直下だけ）
    ("仕様書の手書きは提案書に入らない", SIGNED_S, False, lambda r: made(r) and "試作で確かめること" not in r.text),
    ("v2 の仕様書は重ねた全体と変更", V2C, False,
     lambda r: made(r) and "## 前の版（v1）からの変更" in r.spec and "| F-002 | 送料（離島） |" in r.spec
     and "| F-003 | 返品 |" in r.spec and "| F-001 | 割引 |" not in r.spec and "| 機能（中間表現） | 2 |" in r.spec
     and "| requirements/c.md |" in section(r.spec, "## 仕様と要求のファイル")
     and "requirements/b.md" not in section(r.spec, "## 仕様と要求のファイル")
     and "| Q&A（共有。v1 から重ねた全体） | 2（決定 2・暫定 0・未決定 0） |" in r.spec),
    # 形式検査のモデル（spec/formal/）は仕様から書き起こした写し——規模・図・一覧のどれにも入れない（#908）。
    # 陽性対照: 接頭辞だけ同じ spec/formalx.md は仕様のファイルとして数え、一覧に載る
    ("仕様書に形式検査のモデルを入れない", BASE[:-1] + SPEC_STEPS + FORMAL_STEPS + [("c",), ("t", R1), ("t", B1)], False,
     lambda r: made(r) and "spec/formal/" not in r.spec and "| spec/formalx.md |" in section(r.spec, "## 仕様と要求のファイル")
     and "形式検査のモデルを除く） | 4 |" in r.spec and "spec/formal/" not in r.text),
    ("変更の提案書に形式検査のモデルを載せない", SIGNED_R + [("w", "docs/v1/spec/formal/order/Order.tla", "---- MODULE Order ----\n====\n"),
                                              ("c",), ("t", "signoff/v1/req-2"), ("t", "signoff/v1/budget-2")]
     + V2_CHANGES + [("w", "docs/v2/spec/formal/order/Order.tla", "---- MODULE Order ----\nVARIABLE x\n====\n"),
                     ("c",), ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")], False,
     lambda r: made(r) and "## 前の版（v1）からの変更" in r.spec and "spec/formal/" not in r.spec and "spec/formal/" not in r.text
     and "requirements/c.md" in r.text),
    # ---- PPTX（--pptx）
    # ---- PPTX の指示（#1289）。差し替えスクリプト・別紙・範囲の 1 枚
    ("差し替えスクリプトで PPTX を作る", SIGNED + [("w", "tools/make.py", SCRIPT_OK), ("arg", "--pptx", "--pptx-script", "tools/make.py")], False,
     lambda r: made(r) and set(k for k in r.pptx if not k.endswith(":bytes")) == {"proposal.pptx", "spec.pptx"}
     and all(w in r.pptx["proposal.pptx"].get("ppt/x.xml", "") for w in ("proposal.md", "spec.md", "gantt.svg", "decisions.xlsx"))
     and "proposal.pptx" not in r.pptx["proposal.pptx"].get("ppt/x.xml", "")),
    ("差し替えスクリプトが落ちたら作らない", SIGNED + [("w", "tools/make.py", SCRIPT_FAIL), ("arg", "--pptx", "--pptx-script", "tools/make.py")], False,
     lambda r: not_made(2)(r) and "終了コード 7" in r.output and "boom" in r.output),
    ("差し替えスクリプトの出力が揃わないと作らない", SIGNED + [("w", "tools/make.py", SCRIPT_NONE), ("arg", "--pptx", "--pptx-script", "tools/make.py")], False,
     lambda r: not_made(2)(r) and "出力が揃っていない" in r.output),
    ("差し替えスクリプトの出力が zip でないと作らない", SIGNED + [("w", "tools/make.py", SCRIPT_NOTZIP), ("arg", "--pptx", "--pptx-script", "tools/make.py")], False,
     lambda r: not_made(2)(r) and "zip（PPTX）として読めない" in r.output),
    ("差し替えスクリプトが無いと作らない", SIGNED + [("arg", "--pptx", "--pptx-script", "tools/none.py")], False,
     lambda r: not_made(2)(r) and "スクリプトが無い" in r.output),
    ("PPTX の指示は --pptx と一緒にしか渡せない", SIGNED + [("arg", "--no-appendix")], False,
     lambda r: r.code == 2 and "--pptx と一緒に" in r.output and r.text is None and not r.names),
    ("--overview は決まった値だけ", SIGNED + [("arg", "--pptx", "--overview", "counts,nothing")], False,
     lambda r: r.code == 2 and "--overview は" in r.output and r.text is None and not r.names),
    ("--overview がコンマだけなら作らない", SIGNED + [("arg", "--pptx", "--overview", ",")], False,
     lambda r: r.code == 2 and "--overview が空" in r.output and r.text is None and not r.names),
    ("--slide-strip は正規表現として読めること", SIGNED + [("arg", "--pptx", "--slide-strip", "(")], False,
     lambda r: r.code == 2 and "正規表現として読めない" in r.output and r.text is None),
    ("別紙の表に Q&A の全件がある", SIGNED + [("arg", "--pptx")], False,
     lambda r: made(r) and xlsx_rows(r.files.get("decisions.xlsx")) == 1 + QA_ROWS.count("\n")
     and "decisions.xlsx" in pptx_text(r.pptx["proposal.pptx"])),
    ("別紙を作らない指示", SIGNED + [("arg", "--pptx", "--no-appendix")], False,
     lambda r: made(r) and "decisions.xlsx" not in r.files and "decisions.xlsx" not in pptx_text(r.pptx["proposal.pptx"])),
    ("範囲を決めた質問の 1 枚が載る", SIGNED_SCOPE + [("arg", "--pptx")], False,
     lambda r: made(r) and any(t.startswith("何を作り、何を作らないか") and "帳票を作らない" in t for t in slide_texts(r.pptx["proposal.pptx"]))),
    ("範囲を決めた質問の 1 枚を載せない指示", SIGNED_SCOPE + [("arg", "--pptx", "--no-scope-slide")], False,
     lambda r: made(r) and not any(t.startswith("何を作り、何を作らないか") for t in slide_texts(r.pptx["proposal.pptx"]))),
    ("範囲を決めた質問を番号で選ぶ", SIGNED_SCOPE + [("arg", "--pptx", "--scope-questions", "Q-001")], False,
     lambda r: made(r) and any(t.startswith("何を作り、何を作らないか") and "割引は" in t and "帳票を作らない" not in t
                               for t in slide_texts(r.pptx["proposal.pptx"]))),
    ("指示に無い質問番号は載せない", SIGNED_SCOPE + [("arg", "--pptx", "--scope-questions", "Q-999")], False,
     lambda r: made(r) and not any(t.startswith("何を作り、何を作らないか") for t in slide_texts(r.pptx["proposal.pptx"]))),
    ("PPTX も作る", SIGNED_S + [("arg", "--pptx")], False,
     lambda r: made(r) and set(k for k in r.pptx if not k.endswith(":bytes")) == {"proposal.pptx", "spec.pptx"}
     and pptx_ok(r.pptx["proposal.pptx"]) and pptx_ok(r.pptx["spec.pptx"])
     and "利用者にまだ確かめていない決定" in pptx_text(r.pptx["proposal.pptx"])
     and "ゴールドすべて5%" in pptx_text(r.pptx["spec.pptx"])
     and "PNG にする道具" in pptx_text(r.pptx["spec.pptx"]) and "spec.md で見る" in pptx_text(r.pptx["spec.pptx"])
     and "decisions.xlsx" in r.files and "図 1 枚を仕様書の PPTX に載せていない" in r.output
     and r.pptx["spec.pptx:bytes"] == r.again_pptx.get("spec.pptx:bytes")
     and r.pptx["proposal.pptx:bytes"] == r.again_pptx.get("proposal.pptx:bytes")),
    # ---- 想定外の例外・読めなさの原因（#286）
    # 128KB 超のセル（csv.Error）は照合の中で上がる。2 で、前の出力を消し、トレースバックの 1 にしない
    ("Q&A 表に巨大なセル", [("w", QA, QA_HEAD + QA_ROWS.replace("割引は？", "x" * 200_000))] + BASE[1:] + [("t", R1), ("t", B1)],
     True, lambda r: r.code == 2 and r.text is None and not r.svg and r.spec is None and not r.names
     and "想定外の例外で止まった（Error: field larger" in r.output and "前に作った出力を消した" in r.output
     and "Traceback" not in r.output),
    # 権限で読めない手書き部分を「UTF-8 として読めない」「git を起動できない」と言わない
    ("手書き部分が読めない", SIGNED + [("chmod", "docs/v1/proposal/01-background.md", 0)], False,
     lambda r: not_made(2)(r) and "01-background.md: 手書き部分を読めない（" in r.output
     and "UTF-8" not in r.output and "git を起動" not in r.output),
]

# (名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("--overview の空の要素を数えて通す", '    if args.overview is not None and not [i for i in args.overview.split(",") if i.strip()]:', '    if args.overview is not None and not args.overview.strip():',
     "--overview がコンマだけなら作らない"),
    # #1154: 目的と成功の判定
    ("目的の表を読まない", '    purposes = read_purposes(whole.files, info["req"])\n', "    purposes = None\n", "目的の表から目的と成功の判定の節を作る"),
    ("目的の表を作業ツリーから読む", '    purposes = read_purposes(whole.files, info["req"])\n',
     '    purposes = read_purposes({design.PURPOSES: p.read_bytes()} if (p := top / in_version(info["version"], design.PURPOSES)).exists() else {}, info["req"])\n',
     "承認の後に足した目的の表は入らない"),
    ("目的の表の見出しを空行の後から取る", "    rows = rows[:1] + [r for r in rows[1:] if any(c.strip() for c in r)]\n",
     "    rows = [r for r in rows if any(c.strip() for c in r)]\n", "目的の表の先頭が空行なら作らない"),
    ("目的の表の空のファイルを読めないに数えない", "    if not text.strip():\n        raise Stop(2, [f\"{label}: 空のファイル",
     "    if False:\n        raise Stop(2, [f\"{label}: 空のファイル", "目的の表が空のファイルなら作らない"),
    ("目的の表の見出しを見ない", "    if rows[0] != design.PURPOSES_COLUMNS:", "    if False:", "目的の表の見出しが違えば作らない"),
    ("目的の表の列の数を見ない", '    if bad:\n        raise Stop(1, [f"{label}: 列の数', '    if False:\n        raise Stop(1, [f"{label}: 列の数', "目的の表の列の数が違えば作らない"),
    ("決まらない id の行を落とす", "[[r[0], kind] + r[1:] for r, kind in zip(rows, kinds)]",
     '[[r[0], kind] + r[1:] for r, kind in zip(rows, kinds) if kind != "—"]', "目的の表から目的と成功の判定の節を作る"),
    ("目的の節を手書き部分より前に置く",
     '    for _, body in hand:\n        out += [body.rstrip("\\n"), ""]\n    if purposes is not None:\n        out += purposes_section(purposes)\n',
     '    if purposes is not None:\n        out += purposes_section(purposes)\n    for _, body in hand:\n        out += [body.rstrip("\\n"), ""]\n',
     "目的の表から目的と成功の判定の節を作る"),
    # #950: 基盤要件のゲート
    ("基盤要件のゲートを当てない", '    infra_gate(rendered, info["req"])\n', "", "基盤要件が未決定なら作らない"),
    ("基盤要件を Q&A 表の無い全体に当てる", '    infra_gate(rendered, info["req"])\n', '    infra_gate(whole.files, info["req"])\n',
     "基盤要件が決まっていれば作る"),
    ("基盤要件を作業ツリーから読む", '    infra_gate(rendered, info["req"])\n',
     '    infra_gate({**rendered, infra.INFRA: (top / in_version(info["version"], infra.INFRA)).read_bytes()}, info["req"])\n',
     "承認の後に決めた基盤要件は入らない"),
    ("基盤要件の表が無いのを知らせない", "    if report.missing:\n        print(", "    if report.missing:\n        return\n        print(",
     "基盤要件の表が無ければ警告して作る"),
    ("読めない基盤要件の表を 1 にする", "{2: 2, 4: 3}.get(code, 1)", "{4: 3}.get(code, 1)", "基盤要件の表が読めなければ作らない"),
    ("想定外の例外を 2 に寄せない", "    except Exception as e:  # 想定外の例外も「判定していない」（2）",
     "    except ImportError as e:  # 想定外の例外も「判定していない」（2）", "Q&A 表に巨大なセル"),
    ("手書き部分の読めなさを捕まえない", "        except OSError as e:  # 権限などを", "        except ImportError as e:  # 権限などを",
     "手書き部分が読めない"),
    # 外さなくても `Q&A（内部）` の節は描かない（共有の種類だけ描く。#344）——外すことが効くのは内部の表の違反のほう
    ("仕様書の規模と一覧にモデルを入れる", "    files = sorted(p for p in whole.files if not signoff.versions.is_formal(p))",
     "    files = sorted(whole.files)", "仕様書に形式検査のモデルを入れない"),
    ("図にモデルを入れる", "p.startswith(FIGURE_DIRS) and not signoff.versions.is_formal(p))", "p.startswith(FIGURE_DIRS))",
     "仕様書に形式検査のモデルを入れない"),
    ("内部の Q&A も比較に載せる", "        drop_internal(Path(tmp) / signoff.DOCS)\n", "", "内部の表の違反でも比較を作る"),
    ("removed.csv の D- の行を外さない", "if len(kept) != len(rows):", "if False:", "内部の表の違反でも比較を作る"),
    ("内部の表を外さない", "            internal.unlink()\n", "            pass\n", "内部の表の違反でも比較を作る"),
    ("最後の版の内部の表だけ外す", "for root in sorted(p for p in docs.iterdir() if mv.VERSION.fullmatch(p.name)):",
     "for root in sorted(p for p in docs.iterdir() if mv.VERSION.fullmatch(p.name))[-1:]:", "前の版の内部の表の違反でも比較を作る"),
    # 層の判定（`check-qa-csv.py` の `is_internal_number`）を外す・入れ替える（#353）
    ("removed.csv の層を見ない", "r[0] == mv.KIND_QA and qa.is_internal_number(r[1].strip())", "False",
     "内部の表の違反でも比較を作る"),
    ("removed.csv の層を入れ替える", "r[0] == mv.KIND_QA and qa.is_internal_number(r[1].strip())",
     "r[0] == mv.KIND_QA and not qa.is_internal_number(r[1].strip())", "内部の表の違反でも比較を作る"),
    ("画面の表を比較に載せない", "    row_kinds = [k for k in diffs.ROW_KINDS if k in diff.changes]\n", "    row_kinds = []\n",
     "画面の表の変更を比較に載せる"),
    ("デザインの表の種類の PPTX で鍵を題に入れない", "            untitled = kind not in diffs.merge_versions.SCREEN_ROW_KINDS\n",
     "            untitled = False\n", "デザインの表の変更を PPTX にも鍵で載せる"),
    ("画面の表の節だけ出さない", "    for kind in row_kinds:\n        if diff.changes[kind]:\n", "    for kind in []:\n        if diff.changes[kind]:\n",
     "画面の表の変更を比較に載せる"),
    ("件数の表だけ画面を足さない", "for k in shown])", "for k in diffs.SHARED_KINDS])", "画面の表の変更を比較に載せる"),
    ("変更なしの判定に画面を入れない", "    if not any(diff.changes[k] for k in shown):", "    if not any(diff.changes[k] for k in diffs.SHARED_KINDS):",
     "画面の表だけの変更でも変更なしと言わない"),
    ("表が無くても画面の種類を載せる", "    row_kinds = [k for k in diffs.ROW_KINDS if k in diff.changes]\n",
     "    row_kinds = list(diffs.ROW_KINDS)\n    for k in row_kinds:\n        diff.changes.setdefault(k, [])\n", "画面の表を持たない正本は比較に画面を載せない"),
    ("件数の表に内部の層も載せる", "for k in shown])", "for k in [*diffs.KINDS, *row_kinds]])", "内部の Q&A は比較に載せない"),
    ("v2 以降も Q&A 表を必須にする", 'if info["version"] > 1 and not exists(', 'if False and not exists(',
     "Q&A を足さない版でも作る"),
    ("v1 でも Q&A 表を省ける", 'if info["version"] > 1 and not exists(', 'if not exists(',
     "v1 は Q&A 表が無いと作らない"),
    ("照合を見ない", "    if code:\n        raise Stop(code, lines)\n", "    if False:\n        raise Stop(code, lines)\n",
     "一致しないと作らない"),
    ("見積りを作業ツリーから読む", 'show(top, info["budget_commit"], info["budget"], estimate_path)',
     '(top / estimate_path).read_text(encoding="utf-8")', "承認したタグの時点の見積り"),
    ("見積りを要求のタグの時点で読む", 'show(top, info["budget_commit"], info["budget"], estimate_path)',
     'show(top, info["req_commit"], info["budget"], estimate_path)', "承認したタグの時点の見積り"),
    ("Q&A 表を作業ツリーから読む", 'show(top, info["req_commit"], info["req"], qa_path)',
     '(top / qa_path).read_text(encoding="utf-8")', "承認の後に直した Q&A 表は入らない"),
    ("版のパスを v1 に固定する", 'return f"{signoff.DOCS}/v{version}/{path}"', 'return f"{signoff.DOCS}/v1/{path}"',
     "作業中の版から作る"),
    ("--version を渡さない", "signoff.resolve(args.repo, args.req, args.budget, args.version)",
     "signoff.resolve(args.repo, args.req, args.budget)", "版を指定して作る"),
    ("手書き部分を版の外から読む", 'hand_dir = top / in_version(info["version"], HAND_DIR)',
     'hand_dir = top / in_version(1, HAND_DIR)', "作業中の版の手書き部分が無いと作らない"),
    ("前の出力を消さない", "            stale.unlink()\n", "            pass\n", "前の提案書を消す"),
    ("手書き部分を逆順に並べる", 'sorted(directory.glob("*.md"))', 'sorted(directory.glob("*.md"), reverse=True)',
     "手書き部分はファイル名の順"),
    ("手書きが無くても作る", "    if not hand:\n        raise Stop(1", "    if False:\n        raise Stop(1", "手書き部分が無いと作らない"),
    ("表の検査を見ない", "    if problems:\n        raise Stop(1, problems)", "    if False:\n        raise Stop(1, problems)",
     "見積りが決まりに反すると作らない"),
    ("未決定の質問を載せない", "    if pending:\n", "    if False:\n", "未決定の質問を載せる"),
    ("比較を作業ツリーから作る", "        copy_docs(top, commit, tag, Path(tmp))\n",
     "        __import__('shutil').copytree(top / signoff.DOCS, Path(tmp) / signoff.DOCS, symlinks=True)\n",
     "承認の後に直した差分は比較に入らない"),
    ("比較を予算のタグの時点から作る", 'compare_at(top, info["req_commit"], info["req"]',
     'compare_at(top, info["budget_commit"], info["req"]', "比較は要求のタグの時点から作る"),
    ("大文字小文字だけ違うパスを断らない", "    if clashes:\n", "    if False:\n", "大文字小文字だけ違うパスは比較で断る"),
    ("ファイルとディレクトリの重なりを見ない", "            if fold(parent) in seen:\n", "            if False:\n",
     "ファイルとディレクトリが大文字小文字だけ違うと比較で断る"),
    ("ディレクトリ同士の重なりを見ない", "            if other != parent:\n", "            if False:\n",
     "ディレクトリが大文字小文字だけ違うと比較で断る"),
    ("正規化を畳まない", "    fold = diffs.merge_versions.fold\n", "    fold = lambda p: p.lower()\n",
     "ディレクトリが正規化だけ違うと比較で断る"),
    ("綴りの違う置き場所を写さない", "    return mv.fold(inside[0]) in {mv.fold(name) for name in [*mv.AREAS, mv.REMOVED]}",
     "    return inside[0] in mv.AREAS or inside == (mv.REMOVED,)", "綴りの違う Shared/ は比較で断る"),
    ("綴りの違う removed.csv を写さない", "for name in [*mv.AREAS, mv.REMOVED]}", "for name in mv.AREAS}",
     "綴りの違う Removed.csv は比較で断る"),
    ("内部の表を綴りを見ずに外す", "        internal = mv.exact(root, mv.INTERNAL_QA_PATH)\n        if internal is not None and",
     "        internal = root / mv.INTERNAL_QA_PATH\n        if os.path.lexists(internal) and", "綴りの違う内部の表は重ね合わせが断る"),
    ("重ね合わせが読まないものも写す", "        if not merged_reads(path):\n            continue\n", "",
     "重ね合わせが読まないものは写さない"),
    ("比較が作れなくても作る", "    if problems:\n        raise Stop(1, [f\"{tag}: ",
     "    if False:\n        raise Stop(1, [f\"{tag}: ", "比較を作れないと作らない"),
    ("v1 にも比較の節を出す", "if not problems and version > 1:", "if not problems:", "v1 は比較の節を持たない"),
    ("v2 以降も比較の節を出さない", "if not problems and version > 1:", "if False:", "前の版との比較を載せる"),
    ("シンボリックリンクを中身で写す", '        if mode == "120000":\n', '        if False:\n',
     "版の中のシンボリックリンクは比較で断る"),
    ("比較の節を手書き部分の前に置く", '    for _, body in hand:\n        out += [body.rstrip("\\n"), ""]\n    if purposes is not None:\n        out += purposes_section(purposes)\n    if diff is not None:\n        out += changes_section(diff, info["req"])\n',
     '    if diff is not None:\n        out += changes_section(diff, info["req"])\n    for _, body in hand:\n        out += [body.rstrip("\\n"), ""]\n    if purposes is not None:\n        out += purposes_section(purposes)\n',
     "前の版との比較を載せる"),
    ("削除の理由を載せない", "answer(c.before), answer(c.after), c.reason or \"—\"]",
     "answer(c.before), answer(c.after), \"—\"]", "前の版との比較を載せる"),
    ("区分ごとに合計しない","sum(int(r['金額']) for r in estimate if r['区分'] == c)", "sum(int(r['金額']) for r in estimate)",
     "作れるときは作る"),
    # ---- 暫定の回答（#366）
    ("確認中を決定事項に載せる", 'done = [r for r in qa_rows if r["状態"].strip() == qa.DONE]',
     'done = [r for r in qa_rows if r["状態"].strip() != qa.DONE]', "文言だけ暫定の反映済みは決定事項に載せる"),
    ("暫定の判別を作業ツリーの表で行う", 'show(top, info["req_commit"], info["req"], qa_path)',
     '(top / qa_path).read_text(encoding="utf-8")', "承認の後に書き足した暫定は載らない"),
    # ---- 仕様書（#371）
    ("仕様書を作業ツリーから作る", "        copy_docs(top, commit, tag, Path(tmp))\n",
     "        __import__('shutil').copytree(top / signoff.DOCS, Path(tmp) / signoff.DOCS, symlinks=True)\n",
     "仕様書は承認したタグの時点から"),
    ("仕様書を最後の版だけから作る", "diffs.merge_versions.merge(Path(tmp) / signoff.DOCS, version)",
     "diffs.merge_versions.merge(Path(tmp) / signoff.DOCS, 1)", "v2 の仕様書は重ねた全体と変更"),
    ("図を写さない", "        figures[name] = whole.files[path]\n", "", "仕様書を作る"),
    ("書き出しの無い図を言わない", "\n    if missing:\n", "\n    if False:\n", "仕様書を作る"),
    # ---- 業務フロー（BPMN）と書き出しの鮮度（#902）
    ("BPMN をソースと見ない", "for s in diagrams.SUFFIXES if", 'for s in (".drawio",) if', "仕様書に BPMN の書き出しを載せる"),
    ("ソースの拡張子の大文字小文字を区別する", "if p.lower().endswith(s)), None)", "if p.endswith(s)), None)", "仕様書に BPMN の書き出しを載せる"),
    ("書き出しの名前の大文字小文字を区別する", 'by_lower.get(f"{p[:-len(suffix)]}.svg".lower())', 'by_lower.get(f"{p[:-len(suffix)]}.svg")',
     "仕様書に BPMN の書き出しを載せる"),
    ("X.drawio.svg を書き出しと数えない", '            if f"{p}.svg".lower() not in by_lower:\n', "            if True:\n",
     "仕様書に BPMN の書き出しを載せる"),
    ("鮮度を BPMN だけで見る", "        got = diagrams.marked_digest(whole.files[out])\n",
     "        if suffix == \".drawio\":\n            continue\n        got = diagrams.marked_digest(whole.files[out])\n", "仕様書に BPMN の書き出しを載せる"),
    ("改行の変換を許さない", "        elif got not in eol_digests(whole.files[p]):", "        elif got != diagrams.source_digest(whole.files[p]):",
     "仕様書に BPMN の書き出しを載せる"),
    ("CRLF の形を許さない", "for form in (data, lf, lf.replace(b\"\\n\", b\"\\r\\n\"))", "for form in (data, lf)", "仕様書に BPMN の書き出しを載せる"),
    ("印の無い書き出しを言わない", "        if got is None:\n            stale", "        if False:\n            stale", "仕様書に BPMN の書き出しを載せる"),
    ("古い書き出しを言わない", "        elif got not in eol_digests(whole.files[p]):", "        elif False:", "仕様書に BPMN の書き出しを載せる"),
    ("書き出しの中身で指紋を比べる", "eol_digests(whole.files[p])", "eol_digests(whole.files[out])",
     "仕様書に BPMN の書き出しを載せる"),
    ("合わない図を書かない", "    if stale:\n", "    if False:\n", "仕様書に BPMN の書き出しを載せる"),
    ("合わない図を PPTX に渡さない", '"missing": missing, "stale": stale,', '"missing": missing, "stale": [],', "合わない図の見出しは PPTX でも偽にならない"),
    ("隣に .bpmn のある .bpmn.svg も載せる", ' and not (p.lower().endswith(".bpmn.svg") and p[:-4].lower() in bpmn_sources)]', "]",
     "仕様書に BPMN の書き出しを載せる"),
    (".bpmn.svg を全部載せない", " and p[:-4].lower() in bpmn_sources)]", ")]", "仕様書に BPMN の書き出しを載せる"),
    ("合わない図を数えない", "書き出しが今のソースと合わない図 {len(stale)}", "書き出しが今のソースと合わない図 0", "仕様書に BPMN の書き出しを載せる"),
    ("合わない図は載せない", "    by_lower = {p.lower(): p for p in svgs}\n",
     "    by_lower = {p.lower(): p for p in svgs}\n    svgs = [p for p in svgs if diagrams.marked_digest(whole.files[p]) is not None or p.endswith('drawio.svg') or p.endswith('bpmn.svg')]\n",
     "仕様書に BPMN の書き出しを載せる"),
    ("範囲の外を載せない", '        out += body + [""]\n', '        out += [""]\n', "仕様書を作る"),
    ("範囲の外の節の終わりを見ない", "                if 0 < heading_level(rest) <= level:\n", "                if False:\n", "仕様書を作る"),
    ("決定表を載せない", "        out += table([cell(c) for c in padded[0]], padded[1:])\n", "", "仕様書を作る"),
    ("仕様書の手書きを読まない", 'read_hand(top / in_version(info["version"], SPEC_HAND_DIR))', "[]", "仕様書を作る"),
    ("仕様書の手書きを提案書にも入れる", 'hand = read_hand(hand_dir)', 'hand = read_hand(hand_dir) + read_hand(hand_dir / "spec")',
     "仕様書の手書きは提案書に入らない"),
    ("仕様書に比較の節を出さない", '    if diff is not None:\n        out += changes_section(diff, info["req"])\n\n    out += ["## 仕様と要求',
     '    out += ["## 仕様と要求', "v2 の仕様書は重ねた全体と変更"),
    # ---- 何を消すか（#405）。印に何を載せるかは本物の前の実行で見る（下の PREVIOUS_MUTATIONS）
    ("印を見ずに名前で消す", "    for name in names:\n",
     '    for name in ["proposal.md", "spec.md", "gantt.svg", "spec-figure-01.svg"]:\n', "手で置いたファイルは作れないときも消さない"),
    ("印に無いファイルを上書きする", "        if path.exists() or path.is_symlink():\n            raise Stop(2",
     "        if False:\n            raise Stop(2", "手で置いたファイルを上書きしない"),
    ("印の名前の外へ出る", 'if name and not name.startswith("#") and "/" not in name and "\\\\" not in name\n',
     'if name and not name.startswith("#")\n', "印が外を名指ししても消さない"),
    ("引数の誤りで前の出力を消さない", "    problem = bad_out(out)\n    left = remove_owned(out.parent)\n",
     "    problem = bad_out(out)\n    if problem:\n        return 2\n    left = remove_owned(out.parent)\n",
     "名前の衝突で止まっても前の出力を消す"),
    ("ディレクトリの出力先の中を消さない", "        left += remove_owned(out)  # ディレクトリを", "        pass  # ディレクトリを",
     "出力先がディレクトリならその中の前の出力を消す"),
    ("前後に空白のある名前を見ない", "    if out.name != out.name.strip() or ", "    if ", "出力の名前が空白で始まると 2"),
    ("名前の途中の空白も拒む", "    if out.name != out.name.strip() or ", '    if " " in out.name or ',
     "出力の名前の途中の空白は通る"),
    ("改行を含む名前を見ない","len(out.name.splitlines()) != 1 or ", "", "出力の名前が改行を含むと 2"),
    ("# で始まる名前を見ない", ' or out.name.startswith("#"):\n', ":\n", "出力の名前が # で始まると 2"),
    ("親を作るのを try の外に置く",
     "    try:\n        directory.mkdir(parents=True, exist_ok=True)  # 親が普通のファイルでも traceback にしない\n",
     "    directory.mkdir(parents=True, exist_ok=True)\n    try:\n", "出力の親がファイルだと 2"),
    ("引数を検査しない", "    problem = bad_out(out)\n", "    problem = None\n", "出力先が . だと 2"),
    ("名前の無い出力先を見ない", '    if out.name in ("", ".", ".."):\n', "    if False:\n", "出力先が .. だと 2"),
    ("ディレクトリの出力先を見ない", "    if is_directory:\n        return", "    if False:\n        return", "出力先がディレクトリだと 2"),
    ("\\ を含む名前を見ない", '    if "\\\\" in out.name:\n', "    if False:\n", "出力の名前が \\ を含むと 2"),
    ("UTF-8 で書けない名前を見ない", '        out.name.encode("utf-8")\n', "        pass\n", "出力の名前が UTF-8 で書けないと 2"),
    ("仕様書の名前の上書きを見ない", "    for path in outputs:\n        if path.exists()",
     "    for path in list(outputs)[:1]:\n        if path.exists()", "手で置いた仕様書だけでも上書きしない"),
    ("印の名前を照らさない", "(SPEC_NAME, GANTT_NAME, SPEC_PPTX_NAME, DECISIONS_NAME, MANIFEST)", "(SPEC_NAME, GANTT_NAME, SPEC_PPTX_NAME, DECISIONS_NAME)",
     "出力の名前が印と重なると作らない"),
    ("PPTX を作らない", "    if args.pptx:\n", "    if False:\n", "PPTX も作る"),
    ("shared/ の図も載せる", "for p in whole.files if p.startswith(FIGURE_DIRS)", "for p in whole.files", "仕様書を作る"),
    ("出力の PPTX の名前を照らさない", ', out.with_suffix(".pptx").name.lower()}', "}", "出力の名前が仕様書の PPTX と重なると作らない"),
    ("出力の PPTX の名前を大文字小文字で区別する", 'out.with_suffix(".pptx").name.lower()}', 'out.with_suffix(".pptx").name}',
     "出力の名前が仕様書の PPTX と重なると作らない"),
    ("頼まれなくても PPTX を作る", "    if args.pptx:\n", "    if True:\n", "仕様書を作る"),
    ("ガントチャートの名前を照らさない", "(SPEC_NAME, GANTT_NAME, SPEC_PPTX_NAME, DECISIONS_NAME, MANIFEST)", "(SPEC_NAME, SPEC_PPTX_NAME, DECISIONS_NAME, MANIFEST)",
     "出力の名前がガントチャートと重なると作らない"),
    ("PPTX の拡張子の出力を照らさない", ' or out.suffix.lower() == ".pptx"', "", "出力が PPTX の名前だと作らない"),
    ("図の接頭辞を照らさない", "            or out.name.lower().startswith(FIGURE_PREFIX)):", "            ):", "出力の名前が図と重なると作らない"),
    ("v2 でもこの版と書かない", 'scope = "この版の Q&A で" if diff is not None else ""', 'scope = ""', "v2 の暫定の節はこの版の Q&A と書く"),
    ("v1 でもこの版と書く", 'scope = "この版の Q&A で" if diff is not None else ""', 'scope = "この版の Q&A で"', "確定した行は暫定にしない"),
    ("空の範囲の外も節が無いと書く", "    elif body is not None:\n", "    elif False:\n", "範囲の外の節が空"),
]

# 判別の本体（`check-qa-csv.py` の `is_provisional`）を壊す。(名前, 壊す前, 壊した後, 殺すはずの試料の名前)
QA_TARGET = "check-qa-csv.py"
QA_MUTATIONS: list[tuple[str, str, str, str]] = [
    # 照合（`check-signoff.py`）も同じ判別を読むので、暫定の行を見なければ作ってしまう
    ("判別の本体で暫定を見ない", 'return row["状態"].strip() == PROVISIONAL', "return False", "暫定の回答が残ると作らない"),
    # #374 の形（`反映済み` の `回答` の文言で暫定を決める）に戻す——照合が 3 で止め、文言だけの行で作れなくなる
    ("判別の本体を文言の一致に戻す", 'return row["状態"].strip() == PROVISIONAL',
     'return row["状態"].strip() == PROVISIONAL or (row["状態"].strip() == DONE and "暫定で採用" in row["回答"])',
     "文言だけ暫定の反映済みは決定事項に載せる"),
    ("どの反映済みも暫定にする", 'return row["状態"].strip() == PROVISIONAL',
     'return row["状態"].strip() in (PROVISIONAL, DONE)', "確定した行は暫定にしない"),
]

# 照合を通った提案書では暫定の節は 0 件にしかならない（`暫定反映` が残れば照合が 3）ので、節の中身は `compose` を直接呼んで見る。
# 照合を通らない経路（`compose` だけを使う）でも、暫定の行を決定事項に混ぜないことの歯止め
COMPOSE_ROWS = [
    {"No": "Q-101", "起票元": "要求確定", "質問": "暫定の質問", "選択肢": "A: x / B: y", "推奨": "A", "推奨の理由": "r",
     "回答": "A（業務部 2026-10-21 の指示）", "反映先": "決定表 1 行目", "状態": "暫定反映", "費用への影響": ""},
    {"No": "Q-102", "起票元": "要求確定", "質問": "確定の質問", "選択肢": "A: x / B: y", "推奨": "A", "推奨の理由": "r",
     "回答": "A（推奨案を暫定で採用。開発側の指示）", "反映先": "決定表 2 行目", "状態": "反映済み", "費用への影響": ""},
    {"No": "Q-103", "起票元": "要求確定", "質問": "未決定の質問", "選択肢": "A: x / B: y", "推奨": "A", "推奨の理由": "r",
     "回答": "未回答", "反映先": "—", "状態": "確認中", "費用への影響": ""},
]
COMPOSE_MUTATIONS: list[tuple[str, str, str]] = [
    ("暫定の節に載せない", "provisional = [r for r in qa_rows if qa.is_provisional(r)]", "provisional = []"),
    ("暫定の行を未決定にも載せる", 'pending = [r for r in qa_rows if r["状態"].strip() != qa.DONE and not qa.is_provisional(r)]',
     'pending = [r for r in qa_rows if r["状態"].strip() != qa.DONE]'),
    ("暫定の行を決定事項に混ぜる", 'done = [r for r in qa_rows if r["状態"].strip() == qa.DONE]',
     'done = [r for r in qa_rows if r["状態"].strip() in (qa.DONE, qa.PROVISIONAL)]'),
]


def compose_problems(scripts: Path) -> list[str]:
    """`scripts` の中の `build-proposal.py` の `compose` に暫定・確定・未決定の 3 行を渡し、載る節を見る。"""
    spec = importlib.util.spec_from_file_location("build_proposal_compose", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    info = {"version": 1, "req": R1, "req_commit": "0" * 40, "budget": B1, "budget_commit": "0" * 40}
    schedule = [{"No": "S-001", "工程": "設計", "開始": "2026-11-01", "終了": "2026-11-30", "前提": "—"}]
    estimate_rows = [{"No": "E-001", "区分": "開発費", "項目": "設計", "金額": "1000", "根拠": "r"}]
    text = module.compose("提案書", info, [], COMPOSE_ROWS, schedule, estimate_rows, None)
    problems = []
    if "| Q-101 |" not in section(text, "## 利用者にまだ確かめていない決定（1 件）"):
        problems.append("暫定の行が暫定の節（1 件）に無い")
    if "Q-101" in section(text, "## 主な決定事項") or "Q-101" in section(text, "## 承認の時点で未決定の質問"):
        problems.append("暫定の行が決定事項か未決定に載る")
    if "| Q-102 |" not in section(text, "## 主な決定事項"):
        problems.append("文言だけ暫定の反映済みの行が決定事項に無い")
    if "| Q-103 |" not in section(text, "## 承認の時点で未決定の質問（1 件）"):
        problems.append("確認中の行が未決定（1 件）に無い")
    return problems

# 書いている途中の失敗で殺す変異。(名前, 壊す前, 壊した後)
WRITE_MUTATIONS: list[tuple[str, str, str]] = [
    ("想定外の例外で書きかけを残す", "    except Exception as e:  # 想定外の例外でも書きかけを残さない（#286）",
     "    except OSError as e:  # 想定外の例外でも書きかけを残さない（#286）"),
    ("書きかけを消さない", "        left = remove_owned(directory)\n", "        left = []\n"),
    ("印を書かない（途中の失敗）", "        (directory / MANIFEST).write_text(", "        (directory / MANIFEST).with_name('unused').write_text("),
]


def write_failure_problems(scripts: Path) -> list[str]:
    """`write_outputs` を直接呼び、1 つ目を書いた後の PPTX で失敗させる——書きかけと印が残らず 2 で止まるか（#405 の 1 パス目）。

    CLI からは途中で書けなくする手が無い（書く前に名前の在る・無しを見るので、在るものは書き始める前に 2 になる）。
    """
    import contextlib
    import errno
    import io
    spec = importlib.util.spec_from_file_location("build_proposal_write", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    problems = []
    # OSError は書けなかったパスと strerror を出す。想定外の例外（ValueError）でも書きかけを残さず 2（#286）
    for error, words in ((OSError(errno.EACCES, "書けない（試料）", "proposal.pptx"), ["proposal.pptx: 出力を書けない（書けない（試料））"]),
                         (ValueError("試料"), ["想定外の例外（ValueError: 試料）"])):
        def fail(*_args, error=error) -> None:
            raise error

        module.pptx.write = fail
        with tempfile.TemporaryDirectory(prefix="proposal-write-") as tmp:
            directory = Path(tmp) / "out"
            try:
                with contextlib.redirect_stderr(io.StringIO()):  # 消したことの通知は親の出力に混ぜない
                    module.write_outputs({directory / "proposal.md": b"x", directory / "proposal.pptx": []}, directory)
                problems.append(f"{type(error).__name__}: 書けないのに止まらない")
            except module.Stop as stop:
                if (stop.code != 2 or not any("書きかけを消した" in line for line in stop.lines)
                        or not all(any(w in line for line in stop.lines) for w in words)):
                    problems.append(f"{type(error).__name__}: 止まり方が違う: {stop.code} {stop.lines}")
            except Exception as e:  # noqa: BLE001 — 変異の結果を観測するため
                problems.append(f"{type(error).__name__}: 捕まえない: {type(e).__name__}: {e}")
            left = sorted(p.name for p in directory.iterdir()) if directory.is_dir() else []
            if left:
                problems.append(f"{type(error).__name__}: 書きかけが残る: {left}")
    return problems

# 想定外の例外・git の起動・-OO（#286）。(名前, 壊す前, 壊した後)
ENTRY_MUTATIONS: list[tuple[str, str, str]] = [
    ("git を起動できないのを捕まえない", '    except OSError as e:\n        raise Stop(2, [f"git を起動できない',
     '    except ImportError as e:\n        raise Stop(2, [f"git を起動できない'),
    ("-OO で docstring が無いと落ちる", "description=__doc__.splitlines()[0] if __doc__ else None",
     "description=__doc__.splitlines()[0] if True else None"),
]


def entry_problems(scripts: Path, root: Path, env: dict[str, str]) -> list[str]:
    """CASES の外の 2 つ（#286）:
    材料を読んでいる途中で git を起動できなくなったら、「git を起動できない」と strerror とパスを出して 2——照合（`check-signoff.py`）
    が先に git を起動するので CLI からは作れず、`show` を `PATH` に git の無い環境で呼ぶ。
    `-OO`（docstring が無い）で引数なしに呼んでも、想定外の例外にもトレースバックにもならない（git でない場所なので 2）。"""
    assert_in_tmp(root)
    root.mkdir(parents=True)
    problems = []
    spec = importlib.util.spec_from_file_location(f"build_proposal_{id(root)}", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    (root / "empty-path").mkdir()
    saved = os.environ.get("PATH")
    os.environ["PATH"] = str(root / "empty-path")
    try:
        module.show(root, "HEAD", "t", "x")
        problems.append("git を起動できないのに止まらない")
    except module.Stop as stop:
        if stop.code != 2 or not any("git を起動できない（" in line and ": git）" in line for line in stop.lines):
            problems.append(f"git を起動できない: {stop.code} {stop.lines}")
    except Exception as e:  # noqa: BLE001 — 変異の結果を観測するため
        problems.append(f"git を起動できない: {type(e).__name__}: {e}")
    finally:
        os.environ["PATH"] = saved if saved is not None else ""
    proc = subprocess.run([sys.executable, "-I", "-OO", str(scripts / TARGET)], capture_output=True, text=True,
                          cwd=root, env=env)
    output = proc.stdout + proc.stderr
    if proc.returncode != 2 or "想定外の例外" in output or "Traceback" in output:
        problems.append(f"-OO の引数なし: 終了 {proc.returncode}: {output[-300:]!r}")
    return problems

# 読めない印・辿れない出力先で殺す変異。(名前, 壊す前, 壊した後)
OWN_MUTATIONS: list[tuple[str, str, str]] = [
    ("読めない印を消す", "    if names is None:\n        return []\n", "    names = names or []\n"),
    ("辿れない出力先を見ない", '        return f"{out}: 出力先を確かめられない（{e.strerror}）"\n', "        is_directory = False\n"),
]


def ownership_problems(scripts: Path) -> list[str]:
    """読めない印は消さない／辿れない出力先は traceback でなく 2（#405 の 2 パス目）。

    読めない印は `remove_owned` を直接呼ぶ。辿れない出力先は CLI で走らせる——python3.12 の `pathlib` は
    `is_dir`・`is_file` で `PermissionError` を投げ、3.14 は投げない。`bad_out` が `stat` で見るので、どちらでも同じ文言の 2。
    """
    import contextlib
    import io
    spec = importlib.util.spec_from_file_location("build_proposal_own", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problems = []
    with tempfile.TemporaryDirectory(prefix="proposal-own-") as tmp:
        directory = Path(tmp) / "out"
        directory.mkdir()
        (directory / MANIFEST).write_bytes(b"\xff\nproposal.md\n")
        (directory / "proposal.md").write_text("古い出力\n", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            module.remove_owned(directory)
        if sorted(p.name for p in directory.iterdir()) != sorted([MANIFEST, "proposal.md"]):
            problems.append(f"読めない印のあとに残るものが違う: {sorted(p.name for p in directory.iterdir())}")

        locked = Path(tmp) / "locked"
        locked.mkdir()
        locked.chmod(0)
        try:
            proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", tmp,
                                   "--out", str(locked / "sub" / "proposal.md")], capture_output=True, text=True, cwd=tmp)
        finally:
            locked.chmod(0o755)
        output = proc.stdout + proc.stderr
        # 「出力先を」まで見る——残った前の出力の名指し（#498）も「確かめられない」と言うので、語だけでは判別しない
        if proc.returncode != 2 or "Traceback" in output or "出力先を確かめられない" not in output:
            problems.append(f"辿れない出力先: {proc.returncode} {output[-300:]}")
    return problems

# 手書き部分のフォルダの綴り（#514）。(名前, 壊す前, 壊した後)
HAND_SPELLING_MUTATIONS: list[tuple[str, str, str]] = [
    ("手書き部分の綴りを見ない", "    problem = qa.misspelled(directory)\n    if problem:\n        raise Stop(2,",
     "    problem = None\n    if problem:\n        raise Stop(2,"),
]


def hand_spelling_problems(scripts: Path) -> list[str]:
    """手書き部分（`docs/v2/proposal`）を、ディスクが `docs/v2/Proposal` なら読まずに名指しして 2（`read_hand` の `Stop`）。
    綴りどおりなら読む（陽性対照）。どちらの FS でも同じ答え——区別しない FS では前は読み、区別する FS では前は「無い」（空）だった。"""
    spec = importlib.util.spec_from_file_location(f"build_proposal_hand_{id(scripts)}", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problems = []
    with tempfile.TemporaryDirectory(prefix="proposal-hand-") as tmp:
        for version, folder in (("v2", "Proposal"), ("v3", "proposal")):
            (Path(tmp) / "docs" / version / folder).mkdir(parents=True)
            (Path(tmp) / "docs" / version / folder / "a.md").write_text(HAND_TEXT, encoding="utf-8")
        try:
            got = module.read_hand(Path(tmp) / "docs" / "v2" / "proposal")
            problems.append(f"綴り違いのフォルダを読んだ・止まらない: {got!r}")
        except module.Stop as e:
            if e.code != 2 or "docs/v2/Proposal: proposal と大文字小文字だけ違う名前なので" not in "\n".join(e.lines):
                problems.append(f"綴り違いのフォルダ: {e.code} {e.lines!r}")
        try:
            got = module.read_hand(Path(tmp) / "docs" / "v3" / "proposal")
            if got != [("a.md", HAND_TEXT)]:
                problems.append(f"綴りどおりのフォルダを読まない: {got!r}")
        except module.Stop as e:
            problems.append(f"綴りどおりのフォルダで止まった: {e.code} {e.lines!r}")
    return problems


# 前の出力を消せない場所で殺す変異（#440）。(名前, 壊す前, 壊した後)
LOCKED_MUTATIONS: list[tuple[str, str, str]] = [
    ("消せない出力で traceback", "        except OSError as e:\n            left.append(f\"{stale}",
     "        except FileNotFoundError as e:\n            left.append(f\"{stale}"),
    ("消せなかったのに印を消す", "    if not left:\n        try:\n            if manifest.is_file():",
     "    if True:\n        try:\n            if manifest.is_file():"),
    ("消せなくても続ける", "    if left:  # 消せない場所には", "    if False:  # 消せない場所には"),
    ("ディレクトリの出力先で消せないことを見ない", "        left += remove_owned(out)  # ディレクトリを", "        remove_owned(out)  # ディレクトリを"),
    ("消せないのに作っていないと言わない",
     "            print(line, file=sys.stderr)\n        print(\"提案書は作っていない\", file=sys.stderr)\n        return 2\n    if problem:",
     "            print(line, file=sys.stderr)\n        return 2\n    if problem:"),
    ("symlink より先に is_file を見る", "            if stale.is_symlink():\n                target",
     "            if not stale.is_file() and stale.is_symlink():\n                target"),
    ("書きかけを消せなくても消したと言う", "        if left:\n            raise Stop(2, [f\"{reason}。書きかけを消せなかった",
     "        if False:\n            raise Stop(2, [f\"{reason}。書きかけを消せなかった"),
]


def locked_problems(scripts: Path) -> list[str]:
    """前の出力を消せない（出力先のディレクトリが書けない）とき、traceback・1 ではなく 2 で、残ったものを名指しし、印を残す（#440）。

    入口は `remove_owned` の呼び出しの 3 箇所——`--out` の親・`--out` に渡したディレクトリ（CLI）と、
    `write_outputs` の書きかけの片付け（直接呼ぶ。CLI からは途中で書けなくする手が無い）。
    **消せない場所で unlink が通る環境（root）では判別しないので、問題として返す**——「当てられなかった」は緑ではない。
    印だけを残すこと（I3）はファイルシステムでは作れない（消せるかはディレクトリで決まる）ので、`Path.unlink` を差し替えて見る。
    """
    import contextlib
    import errno
    import io
    import stat
    spec = importlib.util.spec_from_file_location("build_proposal_locked", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problems = []
    with tempfile.TemporaryDirectory(prefix="proposal-locked-") as tmp:
        probe = Path(tmp) / "probe"
        probe.mkdir()
        (probe / "x").write_text("x", encoding="utf-8")
        probe.chmod(0o555)
        try:
            (probe / "x").unlink()
            return ["書けないディレクトリでも消せる（root で走っている？）——試料が判別しない"]
        except OSError:
            pass
        finally:
            probe.chmod(0o755)

        def locked_dir(path: Path) -> Path:
            path.mkdir()
            (path / MANIFEST).write_text("# 印\nproposal.md\nspec.md\n", encoding="utf-8")
            for name in ("proposal.md", "spec.md"):
                (path / name).write_text("古い出力\n", encoding="utf-8")
            path.chmod(0o555)
            return path

        for label, directory, out in (("--out の親", Path(tmp) / "ro", Path(tmp) / "ro" / "proposal.md"),
                                      ("--out のディレクトリ", Path(tmp) / "rodir", Path(tmp) / "rodir")):
            locked_dir(directory)
            try:
                proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", tmp, "--out", str(out)],
                                      capture_output=True, text=True, cwd=tmp)
            finally:
                directory.chmod(0o755)
            output = proc.stdout + proc.stderr
            if proc.returncode != 2 or "Traceback" in output:
                problems.append(f"{label}: 2 で止まらない: {proc.returncode} {output[-300:]}")
            if not all(f"消せない: {directory / name}" in output for name in ("proposal.md", "spec.md")):
                problems.append(f"{label}: 残ったものを名指ししない: {output[-300:]}")
            if "提案書は作っていない" not in output:
                problems.append(f"{label}: 「提案書は作っていない」と言わない: {output[-300:]}")
            left = sorted(p.name for p in directory.iterdir())
            if left != sorted([MANIFEST, "proposal.md", "spec.md"]):
                problems.append(f"{label}: 残るものが違う: {left}")

        directory = Path(tmp) / "half"
        directory.mkdir()

        def fail(*_args) -> None:
            directory.chmod(0o555)  # 1 つ目を書いた後で書けなくする——書きかけを消せない
            raise OSError(errno.EACCES, "書けない（試料）")

        module.pptx.write = fail
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                module.write_outputs({directory / "proposal.md": b"x", directory / "proposal.pptx": []}, directory)
            problems.append("書きかけ: 書けないのに止まらない")
        except module.Stop as stop:
            if stop.code != 2 or not any("書きかけを消せなかった" in line for line in stop.lines) \
                    or not any(f"消せない: {directory / 'proposal.md'}" in line for line in stop.lines):
                problems.append(f"書きかけ: 止まり方が違う: {stop.code} {stop.lines}")
        except OSError as e:
            problems.append(f"書きかけ: 片付けの失敗が例外で逃げる: {e!r}")
        finally:
            directory.chmod(0o755)

        directory = Path(tmp) / "partial"
        directory.mkdir()
        (directory / MANIFEST).write_text("# 印\nproposal.md\nspec.md\n", encoding="utf-8")
        for name in ("proposal.md", "spec.md"):
            (directory / name).write_text("古い出力\n", encoding="utf-8")
        original = Path.unlink

        def unlink(self, *args, **kwargs):
            if self.name == "proposal.md":
                raise OSError(errno.EACCES, "消せない（試料）")
            return original(self, *args, **kwargs)

        Path.unlink = unlink
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                left = module.remove_owned(directory)
        except OSError as e:
            return problems + [f"1 つ消せない: 例外で逃げる: {e!r}"]
        finally:
            Path.unlink = original
        if not left or (directory / MANIFEST).exists() is False:
            problems.append(f"1 つ消せないのに印を消すか、名指ししない: {left} {sorted(p.name for p in directory.iterdir())}")

        # 辿れない先を指す symlink は、消さずに「リンクの先を辿れない」と先のパスを名指しし、印を残す（#512。先に前の出力が残りうる）
        # ——python3.12 の `is_file` はここで例外を投げる（3.13 からは投げない）。3.12 の `is_file` を再現して走らせ、
        # 「symlink より先に is_file を見る」変異（例外が「辿れない」の文言を落とす）を走らせた版によらず殺す（#286 の P2-4・P2-6）
        unreachable = Path(tmp) / "unreachable"
        unreachable.mkdir()
        (unreachable / "target").write_text("x", encoding="utf-8")
        directory = Path(tmp) / "symlink"
        directory.mkdir()
        (directory / MANIFEST).write_text("# 印\nproposal.md\n", encoding="utf-8")
        (directory / "proposal.md").symlink_to(unreachable / "target")
        unreachable.chmod(0)
        original_is_file = Path.is_file

        def is_file_312(self: Path, **kwargs) -> bool:
            # 3.12 の `Path.is_file` は、この 4 つ以外の errno（EACCES など）を投げる
            try:
                return stat.S_ISREG(self.stat().st_mode)
            except OSError as e:
                if e.errno not in (errno.ENOENT, errno.ENOTDIR, errno.EBADF, errno.ELOOP):
                    raise
                return False
            except ValueError:
                return False

        Path.is_file = is_file_312
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                left = module.remove_owned(directory)
        except OSError as e:
            left = [f"例外で逃げる: {e!r}"]
        finally:
            Path.is_file = original_is_file
            unreachable.chmod(0o755)
        if (len(left) != 1 or "リンクの先を辿れない" not in left[0] or f"先: {os.path.realpath(unreachable)}" not in left[0]
                or sorted(p.name for p in directory.iterdir()) != sorted([MANIFEST, "proposal.md"])):
            problems.append(f"辿れない先の symlink を名指しして残さない: {left} {sorted(p.name for p in directory.iterdir())}")
    return problems

# 一時ディレクトリの外・リンクの古い出力・読めない印（#512）。(名前, 壊す前, 壊した後)
LINK_FIXTURES = 5 + 6 + 3 + 1  # link_problems の試料の数（drop_internal・古い出力・読めない印・same_entry）
LINK_MUTATIONS: list[tuple[str, str, str]] = [
    ("途中のリンクを辿って外の内部の表を消す", "        if internal is not None and inside(internal):", "        if internal is not None:"),
    ("版のリンクを辿って外の removed.csv を書き換える", "        if removed is not None and inside(removed) and", "        if removed is not None and"),
    ("版のディレクトリのリンクを見ない", "        while place != docs:", "        while place.parent != docs:"),
    # ディレクトリでない先のリンクだけを、`continue` を飛ばして下の「消した」に落とす（2 パス目 CR2-4 で分岐が入ったので置換箇所を移した）
    ("辿れる先のリンクを消して消したと言う",
     "                        left.append(f\"{stale}（リンクの先に前の出力が残る——リンクを消しても先は消えない。先: {target}）\")\n                    continue",
     "                        mode = None\n                    if mode is not None:\n                        continue"),
    ("壊れたリンクを残す", "                    # 壊れたリンク（先が無い", "                    continue\n                    # 壊れたリンク（先が無い"),
    ("壊れたリンクの判定を schedule-to-gantt.py と別にする", "                    if real or not gantt.absent(Path(target), e):",
     "                    if real or e.errno not in (2, 20):"),
    ("鎖の長いリンクを輪と読む", "                    real = os.path.lexists(target) and not os.path.islink(target)", "                    real = False"),
    ("ディレクトリを指すリンクを前の出力と言う", "                    if stat.S_ISDIR(mode):", "                    if False:"),
    ("読めない印でも書く", "    if unreadable_manifest(out.parent):", "    if False:"),
    ("UTF-8 で読めない印を印なしと読む", "    except (OSError, UnicodeDecodeError):\n        return None",
     "    except UnicodeDecodeError:\n        return []\n    except OSError:\n        return None"),
    ("symlink の印を辿って読む", "        if not stat.S_ISREG(mode):\n            return None\n        lines",
     "        if stat.S_ISLNK(mode) and manifest.is_file():\n            pass\n        elif not stat.S_ISREG(mode):\n            return None\n        lines"),
    ("親の違う項目を同じと読む",
     "    if os.path.normcase(os.path.abspath(a.parent)) != os.path.normcase(os.path.abspath(b.parent)):\n        return False\n", ""),
]


def link_problems(scripts: Path, work: Path, env: dict[str, str], stop: bool = False) -> list[str]:
    """一時ディレクトリの外を消さない・リンクの古い出力を消さずに名指し・読めない印を書き換えない（#512）。

    1. `drop_internal` を直接呼ぶ——`docs/v2/spec` がリンクなら先の `qa-dev.csv` を消さない（重ね合わせがリンクを断る）。
       `qa-dev.csv` そのものがリンクなら一時ディレクトリの中のリンクだけ消え、先は残る。**陽性対照はリンクの無い `spec/`**——外す。
    1 の試料は、版のディレクトリ `docs/v2` そのものがリンクの形（外の `removed.csv` の `D-` の行を書き換えない）と、
    一時ディレクトリの中の別の版を指すリンクの形も持つ。2 は、鎖が OS の上限より長いリンク（先に実物がある）とディレクトリを指すリンクを名指しして残し、
    名前が長すぎる先のリンクは壊れたものとして消す（`schedule-to-gantt.py` の `absent`）。
    2. CLI（照合が通る git のリポジトリ。0 になりうる経路）——印が名指しする `proposal.md` が通常のファイルを指すリンクなら、
       リンクも先も消さず「リンクの先に前の出力が残る」と先のパスを名指しして 2、印を残す。**陽性対照は壊れたリンクと輪になったリンク**——消えて 0。
    3. CLI（同じ）——印が UTF-8 で読めない・辿れない symlink・読める先を指す symlink なら、印を書き換えず・先に書かずに 2。
    4. `same_entry` を直接呼ぶ——親の違う同じ名前は同じ項目ではない（#512 の P2-6。CLI の経路は同じ親しか渡さない）。
    """
    import contextlib
    import io
    spec = importlib.util.spec_from_file_location("build_proposal_link", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problems = Problems(stop)  # stop=True（変異の回）は最初の問題で止める
    work.mkdir(parents=True)
    outside = work / "outside"
    outside.mkdir()
    removed_text = "種類,対象,理由\nQ&A,D-001,内部\nQ&A,Q-001,共有\n"
    for shape in ("root-link", "dir-link", "inner-link", "file-link", "plain"):
        docs = work / f"copy-{shape}" / "docs"
        (docs / "v1").mkdir(parents=True)
        far = outside / f"{shape}-qa-dev.csv"
        far.write_text("No\n", encoding="utf-8")
        if shape == "root-link":
            # 版のディレクトリそのものがリンク（`copy_docs` は `docs/v<n>` のリンクもリンクのまま写す——#512 の 1 パス目 CR1）
            (outside / shape / "spec").mkdir(parents=True)
            far = outside / shape / "spec" / "qa-dev.csv"
            far.write_text("No\n", encoding="utf-8")
            (outside / shape / "removed.csv").write_text(removed_text, encoding="utf-8")
            (docs / "v2").symlink_to(outside / shape)
        else:
            (docs / "v2").mkdir()
        if shape == "root-link":
            pass
        elif shape == "inner-link":  # 一時ディレクトリの中の別の版を指すリンク——中でも、版の外は消さない（2 パス目 CR2-7）
            (docs / "v1" / "shared").mkdir()
            far = docs / "v1" / "shared" / "qa-dev.csv"
            far.write_text("No\n", encoding="utf-8")
            (docs / "v2" / "spec").symlink_to(Path("..") / "v1" / "shared")
        elif shape == "dir-link":
            (outside / shape).mkdir()
            far = outside / shape / "qa-dev.csv"
            far.write_text("No\n", encoding="utf-8")
            (docs / "v2" / "spec").symlink_to(outside / shape)
        else:
            (docs / "v2" / "spec").mkdir()
            inner = docs / "v2" / "spec" / "qa-dev.csv"
            if shape == "file-link":
                inner.symlink_to(far)
            else:
                inner.write_text("No\n", encoding="utf-8")
        try:
            module.drop_internal(docs)
        except Exception as e:  # noqa: BLE001 — 例外も「判別した」と数えない
            problems.append(f"drop_internal（{shape}）: 例外 {e!r}")
            continue
        if not far.exists():
            problems.append(f"drop_internal（{shape}）: 一時ディレクトリの外の {far.name} を消した")
        if shape == "dir-link" and not (docs / "v2" / "spec").is_symlink():
            problems.append("drop_internal（dir-link）: リンクの置き場所を残さない（重ね合わせに断らせられない）")
        if shape == "root-link" and (outside / shape / "removed.csv").read_text(encoding="utf-8") != removed_text:
            problems.append("drop_internal（root-link）: 一時ディレクトリの外の removed.csv を書き換えた")
        if shape in ("file-link", "plain") and os.path.lexists(docs / "v2" / "spec" / "qa-dev.csv"):
            problems.append(f"drop_internal（{shape}）: 内部の表を外さない")

    def signed(name: str) -> tuple[Path, Path]:
        root = work / name
        build_repo(root, SIGNED, env)
        place = root / "build" / "proposal"
        place.mkdir(parents=True)
        return root, place

    # 2. リンクになった古い出力
    for shape in ("live", "chain", "dir", "broken", "loop", "longname"):
        root, place = signed(f"stale-{shape}")
        far = work / f"stale-{shape}-far.md"
        if shape in ("live", "chain"):
            far.write_text(LEFT_TEXT, encoding="utf-8")
        if shape == "dir":
            far.mkdir()
        real = far  # 古い中身が残っているはずのファイル（鎖の先）
        if shape == "chain":  # OS の上限（macOS 32・Linux 40）より長い鎖——`stat` は ELOOP だが、先に実物がある（2 パス目 CR2-1）
            for index in range(48):
                (work / f"chain-{index}").symlink_to(far if index == 0 else work / f"chain-{index - 1}")
            far = work / "chain-47"
        if shape == "longname":  # 名前の 1 つが NAME_MAX を超える先——壊れたリンク（`schedule-to-gantt.py` の `absent`。2 パス目 CR2-2）
            far = work / ("x" * 300) / "y"
        # 輪などは `gantt.svg` に置く——`--out` の名前に置くと、消す前の `bad_out` が「確かめられない」で止める（別の経路）
        name = "proposal.md" if shape in ("live", "broken") else "gantt.svg"
        (place / name).symlink_to(place / name if shape == "loop" else far)
        (place / MANIFEST).write_text(f"# 印\n{name}\n", encoding="utf-8")
        code, output = generate(scripts, root, place / "proposal.md", env)
        if shape == "dir":
            if (code != 2 or "リンクの先がディレクトリ" not in output or "前の出力が残る" in output
                    or not (place / name).is_symlink() or not far.is_dir()):
                problems.append(f"ディレクトリを指すリンクの古い出力: {code} {output[-400:]}")
        elif shape in ("live", "chain"):
            if (code != 2 or ("リンクの先に前の出力が残る" if shape == "live" else "リンクの鎖が長すぎる") not in output
                    or f"先: {os.path.realpath(real)}" not in output
                    or "前に作った出力を消した" in output or not (place / name).is_symlink()
                    or real.read_text(encoding="utf-8") != LEFT_TEXT or not (place / MANIFEST).exists()):
                problems.append(f"辿れる先のリンクの古い出力（{shape}）: {code} {output[-400:]}")
        elif code != 0 or (place / name).is_symlink():
            problems.append(f"壊れたリンクの古い出力（{shape}。陽性対照——輪・長すぎる名前も壊れたリンク）: {code} {output[-400:]}")

    # 3. 読めない印
    for shape in ("utf8", "dangling", "linked"):
        root, place = signed(f"manifest-{shape}")
        far = work / f"manifest-{shape}-far"
        if shape == "utf8":
            (place / MANIFEST).write_bytes(b"\xff\nproposal.md\n")
        else:
            if shape == "linked":
                far.write_text("# 印\n", encoding="utf-8")
            (place / MANIFEST).symlink_to(far)
        before = (place / MANIFEST).read_bytes() if shape != "dangling" else None
        code, output = generate(scripts, root, place / "proposal.md", env)
        after = (place / MANIFEST).read_bytes() if shape != "dangling" and os.path.exists(place / MANIFEST) else None
        if (code != 2 or "読めない印は書き換えない" not in output or f"{MANIFEST}: 印を読めない" not in output
                or os.path.lexists(place / "proposal.md") or after != before
                or (shape == "dangling" and os.path.lexists(far)) or (shape != "utf8" and not (place / MANIFEST).is_symlink())):
            problems.append(f"読めない印（{shape}）: {code} {output[-400:]}")

    # 4. same_entry
    with contextlib.redirect_stderr(io.StringIO()):
        if module.same_entry(work / "x" / "proposal.md", work / "y" / "proposal.md"):
            problems.append("same_entry: 親の違う同じ名前を同じ項目と読む")
        if not module.same_entry(work / "x" / "proposal.md", work / "x" / "proposal.md"):
            problems.append("same_entry: 同じパスを同じ項目と読まない（陽性対照）")
    return problems


# 作れなかったときに残った前の出力の名指し（#498）。
# 出力の名前のファイル（大文字小文字・PPTX・図を含む）と、出力と関係の無い名前の 1 つ（名指ししない）
LEFT_NAMED = ["proposal.md", "gantt.svg", "spec.md", "Spec.pptx", "proposal.pptx", "Decisions.xlsx", "spec-figure-01.svg"]
# 出力と関係の無い名前（名指ししない）。`gantt.pptx` は一度も出力したことが無く、図は `spec-figure-<数字>.svg` だけ（#498 の 2 パス目 P2-4）。
# `spec-figure-01.svg.bak` は図の名前で始まるが図ではない——前方一致（`re.match`）で見る本体を判別する（#552 N1）
LEFT_OTHERS = ["notes.md", "gantt.pptx", "spec-figure-notes.svg", "spec-figure-01.svg.bak"]
# `--out <場所>/plan.md` の経路でだけ出力の名前になる（ほかの経路では出力の名前でない）——`--out` の名前を数えない本体を判別する（#552 N2）
LEFT_PLAN = ["plan.md", "plan.pptx"]
LEFT_TEXT = "前の出力\n"
NOT_THIS = "今回の出力ではない"
# (名前, 試料, 出力の形, git を起動できなくするか, 印なし・読めない印のときの終了コード, 印つきのときの終了コード)
# 出力の形: "file" は `--out <場所>/proposal.md`、"plan" は `--out <場所>/plan.md`、"Spec.html" は名前の衝突、"dir" は `--out <場所>`（ディレクトリ）、
# "default" は `--out` 無しで下位ディレクトリから。前の出力を置く場所はどれも `build/proposal/`
LEFT_SCENARIOS: list[tuple[str, list[tuple[str, ...]], str, bool, int, int]] = [
    ("1 一致しない", BASE + [("t", R1), ("w", QA, QA_HEAD), ("c",), ("t", B1)], "file", False, 1, 1),
    ("1 一致しない・別の --out の名前", BASE + [("t", R1), ("w", QA, QA_HEAD), ("c",), ("t", B1)], "plan", False, 1, 1),
    ("2 照合していない", BASE, "file", False, 2, 2),
    ("3 暫定が残る", next(case[1] for case in CASES if case[0] == "暫定の回答が残ると作らない"), "file", False, 3, 3),
    ("git を起動できない", SIGNED, "file", True, 2, 2),
    ("git を起動できない・既定の出力先", SIGNED, "default", True, 2, 2),
    ("引数の誤り（名前の衝突）", SIGNED, "Spec.html", False, 2, 2),
    ("引数の誤り（ディレクトリ）", SIGNED, "dir", False, 2, 2),
    ("想定外の例外", [("w", QA, QA_HEAD + QA_ROWS.replace("割引は？", "x" * 200_000))] + BASE[1:] + [("t", R1), ("t", B1)],
     "file", False, 2, 2),
    # 作れる経路で、印に無いファイルを上書きしない 2。印つきなら消してから作る（0）。
    # 印の一部だけ（"partial"）なら、ぶつかるものは消してから作り、残ったものを 0 でも名指しする（#553）
    ("上書きしない", SIGNED, "file", False, 2, 0),
]
# 印が一部だけを名指しする形（"partial"）で印に載せるもの——今回の出力（試料 SIGNED は図を作らない）とぶつかる名前だけ
LEFT_PARTIAL = ["proposal.md", "gantt.svg", "spec.md"]


def left_shapes(marked_code: int) -> tuple[str, ...]:
    """経路ごとに走らせる前の出力の形。"partial" は作れる経路（印つきで 0）だけ——作れたときに残ったものの名指しを見る（#553）。"""
    return ("hand", "unreadable", "marked") + (("partial",) if marked_code == 0 else ())


def place_left(directory: Path, shape: str, named: list[str], others: list[str]) -> None:
    """前の出力を置く。shape: "hand"（印なし）・"unreadable"（読めない印）・"marked"（読める印が全部を名指しする）・
    "partial"（読める印が `LEFT_PARTIAL` だけを名指しする）。"""
    directory.mkdir(parents=True)
    for name in named + others:
        (directory / name).write_text(LEFT_TEXT, encoding="utf-8")
    if shape in ("unreadable", "marked", "partial"):
        listed = LEFT_PARTIAL if shape == "partial" else named
        (directory / MANIFEST).write_text("# 印\n" + "\n".join(listed) + "\n", encoding="utf-8")
    if shape == "unreadable":
        (directory / MANIFEST).chmod(0)


NAMING = (NOT_THIS, "前にこの道具が作った出力か確かめられない")


def named_lines(output: str, name: str) -> int:
    """そのファイルを残ったものとして名指しした行の数——`<パス>/<name>: 今回の出力ではない…` と `…: 前にこの道具が作った出力か確かめられない…（上書きしない）`。
    「前に作った出力を消した」「提案書を書いた」の行は数えない。"""
    return sum(1 for line in output.splitlines()
               if line.split(": ", 1)[0].endswith(f"/{name}") and line.split(": ", 1)[-1].startswith(NAMING))


def leftover_problems(scripts: Path, work: Path, env: dict[str, str], only: str | None = None, stop: bool = False) -> list[str]:
    """出力の場所に残った前の出力の名指し（#498・#551・#553）。

    作れなかったとき（0 以外。出力先が決まる前に止まった 2——argparse・`--out` 無しで根を求める途中の想定外の例外——は除く）、
    印に無い出力の名前のファイルと読めない印を名指しし、消さない。**各ファイルを 1 度だけ名指しする**——「上書きしない」と言ったものを
    「今回の出力ではない」で重ねない（#551）。**作れたとき（0）も、印に無い出力の名前のファイルを名指しする**（#553。印の一部だけの形）。
    陽性対照は印つき——消えて名指しされない。

    `only` を渡せば、その名前の試料**だけ**を走らせる（変異用）——`LEFT_SCENARIOS` の経路か、`LEFT_FIXED` の名前。
    **変異の名札が、実際に殺す試料と食い違わないようにするため**（#550。以前は下の固定の試料がいつも走り、名札の外で殺していた）。
    **読めない印が読めてしまう環境（root）では判別しないので、問題として返す**——「当てられなかった」は緑ではない。
    """
    problems = Problems(stop)  # stop=True（変異の回）は最初の問題で止める
    probe = work / "probe"
    probe.mkdir(parents=True)
    (probe / "x").write_text("x", encoding="utf-8")
    (probe / "x").chmod(0)
    try:
        (probe / "x").read_bytes()
        return ["読めない印が読める（root で走っている？）——試料が判別しない"]
    except OSError:
        pass
    finally:
        (probe / "x").chmod(0o644)
    if only is not None and only not in left_names():
        raise ValueError(f"名指しした試料が無い: {only}")  # 名札の綴りの誤りを「殺した」と読まない——問題の一覧で返すと真になる（#550 の 1 パス目 CR1）
    for index, (name, steps, kind, no_git_path, code, marked_code) in enumerate(LEFT_SCENARIOS):
        if only is not None and name != only:
            continue
        named = LEFT_NAMED + (LEFT_PLAN if kind == "plan" else [])
        others = LEFT_OTHERS + ([] if kind == "plan" else LEFT_PLAN)
        for shape in left_shapes(marked_code):
            root = work / f"left{index}-{shape}"
            build_repo(root, steps, env)
            place = root / "build" / "proposal"
            place_left(place, shape, named, others)
            run_env = env
            if no_git_path:
                empty = work / f"left{index}-{shape}-empty-path"
                empty.mkdir()
                run_env = {**env, "PATH": str(empty)}
            args = {"file": ["--out", str(place / "proposal.md")], "plan": ["--out", str(place / "plan.md")],
                    "Spec.html": ["--out", str(place / "Spec.html")], "dir": ["--out", str(place)], "default": []}[kind]
            try:
                proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", "." if kind == "default" else str(root),
                                       *args], capture_output=True, text=True, cwd=root / "docs" if kind == "default" else root,
                                      env=run_env)
            finally:
                if (place / MANIFEST).exists():
                    (place / MANIFEST).chmod(0o644)
            output = proc.stdout + proc.stderr
            label = f"{name}・{shape}"
            expected = code if shape in ("hand", "unreadable") else marked_code
            if proc.returncode != expected or "Traceback" in output:
                problems.append(f"{label}: 終了コードが {proc.returncode}（期待 {expected}）: {output[-300:]}")
            for other in others:
                if named_lines(output, other):
                    problems.append(f"{label}: 出力の名前でない {other} を名指しする")
                if (place / other).read_text(encoding="utf-8") != LEFT_TEXT:
                    problems.append(f"{label}: {other} が変わった")
            if shape == "marked":
                if NOT_THIS in output:
                    problems.append(f"{label}: 印が名指しして消した出力を名指しする: {output[-300:]}")
                if expected and any((place / n).exists() for n in named):
                    problems.append(f"{label}: 印が名指しする前の出力が残る: {sorted(p.name for p in place.iterdir())}")
                continue
            # 印の一部だけ（作れた経路）: 印が名指ししたものは消えて今回の出力になり、印に無いものは残って 0 でも名指しされる（#553）
            left = [n for n in named if n not in LEFT_PARTIAL] if shape == "partial" else named
            if shape == "partial":
                for n in LEFT_PARTIAL:
                    if named_lines(output, n):
                        problems.append(f"{label}: 今回の出力 {n} を名指しする: {output[-300:]}")
                if "提案書を書いた" not in output:
                    problems.append(f"{label}: 書いたと言わない: {output[-300:]}")
                if NOT_THIS not in proc.stderr or NOT_THIS in proc.stdout:  # 0 の経路の名指しは標準エラーに出す（#553。2 パス目 P2-1）
                    problems.append(f"{label}: 0 の経路の名指しが標準エラーに出ない: stdout={proc.stdout[-200:]}")
            missing = [n for n in left if f"/{n}: {NOT_THIS}" not in output and f"/{n}: 前にこの道具が作った出力か確かめられない" not in output]
            if missing:
                problems.append(f"{label}: 残った前の出力を名指ししない: {missing}: {output[-300:]}")
            twice = [n for n in left if named_lines(output, n) > 1]
            if twice:  # 「上書きしない」と「今回の出力ではない」の 2 行で同じファイルを名指ししない（#551）
                problems.append(f"{label}: 同じファイルを 2 度名指しする: {twice}: {output[-400:]}")
            changed = [n for n in left if not (place / n).is_file() or (place / n).read_text(encoding="utf-8") != LEFT_TEXT]
            if changed:
                problems.append(f"{label}: 名指ししたファイルが消えたか変わった: {changed}")
            if shape == "unreadable" and f"{MANIFEST}: 印を読めない" not in output:
                problems.append(f"{label}: 読めない印を名指ししない: {output[-300:]}")
            if shape != "partial" and "提案書は作っていない" not in output and "想定外の例外で止まった" not in output:
                problems.append(f"{label}: 作っていないと言わない")

    # 前の出力を消せない（#440）: 消せなかった出力は「消せない」で名指しし、「今回の出力ではない」とは言わない。印に無いものは名指しする
    if only in (None, "消せない場所"):
        locked = work / "locked"
        locked.mkdir()
        (locked / MANIFEST).write_text("# 印\nproposal.md\n", encoding="utf-8")
        for n in ("proposal.md", "gantt.svg"):
            (locked / n).write_text(LEFT_TEXT, encoding="utf-8")
        locked.chmod(0o555)
        try:
            proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", str(work), "--out", str(locked / "proposal.md")],
                                  capture_output=True, text=True, cwd=work)
        finally:
            locked.chmod(0o755)
        output = proc.stdout + proc.stderr
        if (proc.returncode != 2 or f"消せない: {locked / 'proposal.md'}" not in output or f"/gantt.svg: {NOT_THIS}" not in output
                or f"/proposal.md: {NOT_THIS}" in output):
            problems.append(f"消せない場所: {proc.returncode} {output[-400:]}")

    # 印がディレクトリ・辿れない symlink（普通のファイルとして読めない印）: 「印に無い」ではなく「印を読めない」と名指しする
    # （#498 の 2 パス目 P2-3。symlink は #552 N3——`stat` の OSError を「印なし」と読む本体を判別する）
    for fixed, make in (("印がディレクトリ", lambda m: m.mkdir()), ("印が辿れない symlink", lambda m: m.symlink_to(work / "nowhere"))):
        if only not in (None, fixed):
            continue
        odd = work / ("odd" if fixed == "印がディレクトリ" else "dangling")
        odd.mkdir()
        make(odd / MANIFEST)
        (odd / "proposal.md").write_text(LEFT_TEXT, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", str(work), "--out", str(odd / "proposal.md")],
                              capture_output=True, text=True, cwd=work)
        output = proc.stdout + proc.stderr
        if (proc.returncode != 2 or f"{MANIFEST}: 印を読めない" not in output or "proposal.md: 今回の出力ではない（印が読めない" not in output
                or (odd / "proposal.md").read_text(encoding="utf-8") != LEFT_TEXT):
            problems.append(f"{fixed}: {proc.returncode} {output[-400:]}")

    # 綴りだけ違う項目とハードリンク（#551 の 1 パス目 CR2・CR3）: 手で置いた `Proposal.md` と、そのハードリンクの `spec.md`。
    # 大文字小文字を区別しない FS では `proposal.md` が `Proposal.md` とぶつかり「上書きしない」——同じ項目を「今回の出力ではない」で重ねない。
    # 区別する FS では `spec.md` がぶつかり、`Proposal.md` は別の項目として名指しされる。どちらでも 2 で、各項目を 1 度だけ名指しし、
    # **ハードリンク（別の名前の項目）は、上書きしないと言ったファイルと同じ中身でも名指しする**
    if only in (None, "綴りだけ違う項目とハードリンク"):
        root = work / "spelled"
        build_repo(root, SIGNED, env)
        place = root / "build" / "proposal"
        place.mkdir(parents=True)
        (place / "Proposal.md").write_text(LEFT_TEXT, encoding="utf-8")
        os.link(place / "Proposal.md", place / "spec.md")
        code, output = generate(scripts, root, place / "proposal.md", env)
        counts = {"Proposal.md": named_lines(output, "Proposal.md") + named_lines(output, "proposal.md"),
                  "spec.md": named_lines(output, "spec.md")}
        if code != 2 or counts != {"Proposal.md": 1, "spec.md": 1} or (place / "Proposal.md").read_text(encoding="utf-8") != LEFT_TEXT:
            problems.append(f"綴りだけ違う項目とハードリンク: {code} {counts} {output[-400:]}")
        # 区別する FS でだけ: 綴りだけ違う 2 つのファイル（inode が違う）を両方置く——ぶつかる `proposal.md` は「上書きしない」で、
        # `Proposal.md` は別の項目として「今回の出力ではない」で、それぞれ 1 度（2 パス目 P2-2。区別しない FS では 2 つを置けない）
        both = work / "spelled-both"
        both.mkdir()
        (both / "proposal.md").write_text(LEFT_TEXT, encoding="utf-8")
        (both / "Proposal.md").write_text(LEFT_TEXT, encoding="utf-8")
        if len(list(both.iterdir())) == 2:
            code, output = generate(scripts, root, both / "proposal.md", env)
            counts = {n: named_lines(output, n) for n in ("proposal.md", "Proposal.md")}
            if code != 2 or counts != {"proposal.md": 1, "Proposal.md": 1}:
                problems.append(f"綴りだけ違う 2 つのファイル: {code} {counts} {output[-400:]}")

    # 辿れない場所: 残っているかを確かめられないと言い、想定外の例外にしない
    if only in (None, "辿れない場所"):
        unreachable = work / "unreachable"
        unreachable.mkdir()
        unreachable.chmod(0)
        try:
            proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", str(work),
                                   "--out", str(unreachable / "sub" / "proposal.md")], capture_output=True, text=True, cwd=work)
        finally:
            unreachable.chmod(0o755)
        output = proc.stdout + proc.stderr
        if proc.returncode != 2 or "前の出力が残っているかを確かめられない" not in output or "想定外の例外" in output:
            problems.append(f"辿れない場所: {proc.returncode} {output[-300:]}")

    if only in (None, "図が増える"):
        problems += figure_problems(scripts, work / "figures", env)
    return problems


# 図の入った試料（#508）: v1 に図 1 つ（`spec/arch.drawio.svg`）、v2 で図を 1 つ足す（`spec/b.svg`）。v1 は `--version 1` で作る
SVG_B = SVG.replace("構成", "追加の図")  # v1 の図と中身を変える——2 つ目の図が足した図かを判別する（#508 の 1 パス目 CR6）
FIGURE_V2 = SIGNED_S + [("w", "docs/v2/spec/b.svg", SVG_B), ("w", "docs/v2/feasibility/schedule.csv", SCHEDULE_CSV),
                        ("w", "docs/v2/feasibility/estimate.csv", estimate("700000")),
                        ("w", "docs/v2/proposal/01-change.md", "## 変更の背景\n\n図を足す。\n"), ("c",),
                        ("t", "signoff/v2/req-1"), ("t", "signoff/v2/budget-1")]
STRAY = "spec-figure-02.svg"


def figure_problems(scripts: Path, work: Path, env: dict[str, str]) -> list[str]:
    """図が増えたとき（#508。#441 の狭いパスが走らせていなかった形）。

    1. 印があれば、図が増えても 0 で両方を書き、印に載る（前の実行が書いた印が、前の図を名指しして消す）。
    2. 印に無い `spec-figure-02.svg`（0.25.0 までの出力・手で置いたもの）が在ると——図が増えない実行は 0 で、それを名指しする（#553）。
       図が増える実行は「上書きしない」の 2 で、それを **1 度だけ**名指しし（#551）、消さない。
    """
    problems = []
    root = work / "repo"
    build_repo(root, FIGURE_V2, env)
    place = root / "build" / "proposal"
    out = place / "proposal.md"

    def manifest() -> list[str]:
        return (place / MANIFEST).read_text(encoding="utf-8").splitlines()[1:] if (place / MANIFEST).is_file() else []

    def stray() -> str | None:  # 変異では在るはずのものが無いことがある——例外にせず問題として返す
        return (place / STRAY).read_text(encoding="utf-8") if (place / STRAY).is_file() else None

    code, output = generate(scripts, root, out, env, ["--version", "1"])
    if code != 0 or (place / STRAY).exists() or "spec-figure-01.svg" not in manifest():
        problems.append(f"図 1 つの v1 を作れない: {code} {manifest()} {output[-300:]}")
    code, output = generate(scripts, root, out, env)
    if code != 0 or [n for n in manifest() if n.startswith("spec-figure-")] != ["spec-figure-01.svg", STRAY] or NOT_THIS in output:
        problems.append(f"印があるのに、図が増えた v2 を作れない: {code} {manifest()} {output[-300:]}")
    if stray() != SVG_B or (place / "spec-figure-01.svg").read_text(encoding="utf-8") != SVG:
        problems.append("v2 の 2 つ目の図が、足した図でない")
    # 印に無い図を置く（v2 の印から外して残す——0.25.0 までの出力か手で置いたもの）
    if not (place / MANIFEST).is_file():
        return problems + ["v2 の印が無い"]
    (place / MANIFEST).write_text("\n".join(n for n in (place / MANIFEST).read_text(encoding="utf-8").splitlines() if n != STRAY) + "\n",
                                  encoding="utf-8")
    (place / STRAY).write_text(LEFT_TEXT, encoding="utf-8")
    code, output = generate(scripts, root, out, env, ["--version", "1"])
    if code != 0 or named_lines(output, STRAY) != 1 or f"/{STRAY}: {NOT_THIS}" not in output or stray() != LEFT_TEXT:
        problems.append(f"図が増えない実行で、印に無い図を 0 で名指ししない: {code} {output[-300:]}")
    code, output = generate(scripts, root, out, env)
    if (code != 2 or f"/{STRAY}: 前にこの道具が作った出力か確かめられない" not in output or named_lines(output, STRAY) != 1
            or "提案書は作っていない" not in output):
        problems.append(f"図が増えて印に無い図とぶつかるのに、上書きしないの 2 で 1 度だけ名指ししない: {code} {output[-400:]}")
    if stray() != LEFT_TEXT:
        problems.append("印に無い図を上書きした・消した")
    return problems


# いつも走っていた固定の試料の名前（`only` で選ぶ。#550）
LEFT_FIXED = ["消せない場所", "印がディレクトリ", "印が辿れない symlink", "綴りだけ違う項目とハードリンク", "辿れない場所", "図が増える"]
# 大文字小文字を区別する FS では判別できない変異（区別する FS では綴りだけ違う 2 つは別の項目で、ぶつからない）
LEFTOVER_CASE_FOLD_ONLY = {"綴りだけ違う項目を別の項目と読む"}
# 区別しない FS では判別できない変異（綴りだけ違う 2 つのファイルを置けない。2 パス目 P2-2）
LEFTOVER_CASE_SENSITIVE_ONLY = {"綴りだけ違う別のファイルを同じ項目と読む"}


def left_names() -> set[str]:
    """`only` に渡せる名前——`LEFT_SCENARIOS` の経路と `LEFT_FIXED`。"""
    return {s[0] for s in LEFT_SCENARIOS} | set(LEFT_FIXED)


# 名指しの変異（#498）。(名前, 壊す前, 壊した後, 殺す経路の名前)
LEFTOVER_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("作れないときに名指ししない", "        for line in stop.lines + leftover_lines(out, stop.named):", "        for line in stop.lines:", "1 一致しない"),
    ("引数の誤りで名指ししない", "        for line in leftover_lines(out):  # 印に無い前の出力も", "        for line in []:  # 印に無い前の出力も",
     "引数の誤り（名前の衝突）"),
    ("消せないときに名指ししない", "left_lines(left) + ([problem] if problem else []) + leftover_lines(out):",
     "left_lines(left) + ([problem] if problem else []):", "消せない場所"),
    ("想定外の例外で名指ししない", "外側の 2 に渡す（#286・#498）\n        for line in leftover_lines(out):",
     "外側の 2 に渡す（#286・#498）\n        for line in []:", "想定外の例外"),
    ("読めない印を名指ししない", "        if owned is None:\n            lines.append(", "        if False:\n            lines.append(", "1 一致しない"),
    ("読めない印の場所の出力を名指ししない", "            if owned is None:\n                lines.append(",
     "            if owned is None:\n                continue\n                lines.append(", "1 一致しない"),
    ("印に載る出力も名指しする", "            elif path.name not in owned:", "            else:", "消せない場所"),
    ("出力の名前でないものも名指しする", " or not output_named(path.name, out.name):", ":", "1 一致しない"),
    ("図の名前を見ない", ' or re.fullmatch(re.escape(FIGURE_PREFIX) + r"[0-9]+\\.svg", lower) is not None', "", "1 一致しない"),
    ("図の名前を接頭辞だけで見る", 're.fullmatch(re.escape(FIGURE_PREFIX) + r"[0-9]+\\.svg", lower) is not None',
     '(lower.startswith(FIGURE_PREFIX) and lower.endswith(".svg"))', "1 一致しない"),
    ("PPTX の名前を見ない", '{str(Path(n).with_suffix(".pptx")) for n in proposals}', "set()", "1 一致しない"),
    ("PPTX を固定の名前すべてに付ける", '{str(Path(n).with_suffix(".pptx")) for n in proposals}',
     '{str(Path(n).with_suffix(".pptx")) for n in proposals | {GANTT_NAME}}', "1 一致しない"),
    ("ディレクトリの印を印なしと読む", "        if not stat.S_ISREG(mode):\n            return None",
     "        if stat.S_ISDIR(mode):\n            return []\n        if not stat.S_ISREG(mode):\n            return None", "印がディレクトリ"),
    ("大文字小文字を区別する", "    return lower in {n.lower() for n in names}", "    return name in names", "1 一致しない"),
    ("ディレクトリの出力先の中を見ない", "        directories.append(out)  # ディレクトリを渡したなら", "        pass  # ディレクトリを渡したなら",
     "引数の誤り（ディレクトリ）"),
    ("辿れない場所で例外を投げる", "        except OSError as e:\n            lines.append(f\"{directory}: 前の出力が残っているか",
     "        except ValueError as e:\n            lines.append(f\"{directory}: 前の出力が残っているか", "辿れない場所"),
    # #551: 「上書きしない」と言ったファイルを「今回の出力ではない」で重ねて名指しする
    ("上書きしないと言ったファイルも名指しする", "            if any(same_entry(path, other) for other in named):\n                continue\n", "",
     "上書きしない"),
    # #551 の 1 パス目 CR3・CR2: 項目ではなくファイル（inode）で見る・名前だけで見る
    ("ハードリンクを同じ項目と読む", "    if a.name == b.name:\n        return True\n    if a.name.lower() != b.name.lower():\n        return False\n",
     "    if a.name == b.name:\n        return True\n", "綴りだけ違う項目とハードリンク"),
    ("綴りだけ違う別のファイルを同じ項目と読む", "    return (sa.st_dev, sa.st_ino) == (sb.st_dev, sb.st_ino)\n\n\ndef leftover_lines",
     "    return True\n\n\ndef leftover_lines", "綴りだけ違う項目とハードリンク"),
    # #553 の 2 パス目 P2-1: 0 の経路の名指しを標準出力に出す
    ("0 の経路の名指しを標準出力に出す", "    for line in leftover_lines(out):\n        print(line, file=sys.stderr)\n    return 0",
     "    for line in leftover_lines(out):\n        print(line)\n    return 0", "上書きしない"),
    ("綴りだけ違う項目を別の項目と読む", "    if a.name.lower() != b.name.lower():\n        return False\n", "    if True:\n        return False\n",
     "綴りだけ違う項目とハードリンク"),
    ("上書きしないと言ったファイルを渡さない", "leftover_lines(out, stop.named):", "leftover_lines(out):", "上書きしない"),
    # #553: 作れたとき（0）に、印に無い前の出力を名指ししない
    ("作れたときに名指ししない", "    for line in leftover_lines(out):\n        print(line, file=sys.stderr)\n    return 0",
     "    return 0", "上書きしない"),
    # #552: 狭いパスの N1〜N3
    ("図の名前を前方一致で見る", "re.fullmatch(re.escape(FIGURE_PREFIX)", "re.match(re.escape(FIGURE_PREFIX)", "1 一致しない"),
    ("`--out` の名前を出力の名前に数えない", "proposals = {n for n in (out_name, Path(DEFAULT_OUT).name)",
     "proposals = {n for n in (Path(DEFAULT_OUT).name,)", "1 一致しない・別の --out の名前"),
    ("辿れない印を印なしと読む", "            mode = manifest.lstat().st_mode  # symlink を辿らない",
     "            mode = manifest.stat().st_mode  # symlink を辿らない", "印が辿れない symlink"),
    # #508: 図を印に載せないと、図が増えた次の実行が前の図を消せずに「上書きしない」の 2 になる
    ("図を印に載せない", "*sorted(p.name for p in outputs)]", "*sorted(p.name for p in outputs if not p.name.startswith(FIGURE_PREFIX))]",
     "図が増える"),
]

# #260 の名前（版を根にした名前）。素の `v1` と共存する試料を、承認のタグだけこの名前にして作ると、
# タグの手順で作れない（`refs/tags/v1` と `refs/tags/v1/...` は共存できない）——試料が衝突を判別している確かめ
OLD_NAMES = {R1: "v1/req-signoff-1", B1: "v1/budget-signoff-1"}
COEXIST = ["素の v1 タグと共存する"]

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


class _Found(BaseException):
    """変異の回で、最初の問題を見つけた（#494）。投げるのは `Problems` の足す操作、受けるのは `found` だけ。

    **`Exception` の子にしない**——将来、問題を足す行を `except Exception` で囲むと、そこで飲まれて止まらない
    （`test-ledger.py` の `_Diverged` と同じ将来への備え）。`main` の冒頭が親を表明する。"""


class Problems(list):
    """問題の一覧。**`stop=True`（変異の回だけ）なら、最初の 1 件を足した時点で `_Found` を投げて止める**（#494）。

    **早く止めても判定は変わらない**——変異の回の判定は `bool(問題の一覧)`（1 件でもあれば殺せた）で、1 件目を足した時点で決まっている。
    正しい本体の回（`stop=False`）は全部を回し、全部の問題を出す。"""

    def __init__(self, stop: bool = False):
        super().__init__()
        self.stop = stop

    def append(self, item) -> None:
        super().append(item)
        if self.stop:
            raise _Found(item)

    def extend(self, items) -> None:
        items = list(items)
        super().extend(items)
        if self.stop and items:
            raise _Found(items[0])

    def __iadd__(self, items):
        self.extend(items)
        return self


def found(problems_of: Callable[..., list[str]], *args) -> bool:
    """変異の回: `problems_of(*args, stop=True)` が問題を 1 件でも見つけたか。**止めない回の `bool(problems_of(*args))` と同じ値。**"""
    try:
        return bool(problems_of(*args, stop=True))
    except _Found:
        return True


def found_controls() -> bool:
    """`found` の対照（#494）: 問題が無ければ偽、`append`・`extend`・`+=` のどの足し方でも 1 件あれば真。"""
    def none(stop=False):
        return Problems(stop)

    def by_append(stop=False):
        p = Problems(stop)
        p.append("x")
        return p

    def by_extend(stop=False):
        p = Problems(stop)
        p.extend(["x"])
        return p

    def by_iadd(stop=False):
        p = Problems(stop)
        p += ["x"]
        return p
    return not found(none) and found(by_append) and found(by_extend) and found(by_iadd)


class _AgainSkipped(BaseException):
    """2 回目の生成を省いた変異の回で、判定が 2 回目の結果（`again`・`again_spec`・`again_pptx`）を読んだ（#494）。
    受けるのは `judge_mutant` だけで、その試料を 2 回目の生成つきで回し直す。`Exception` の子にしないのは `_Found` と同じ理由。"""


def sandbox_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
               # 図を PNG にする道具は無いものとして試す（手元に `rsvg-convert` があっても結果を変えない。#1289）。PNG を載せる側は test-proposal-pptx.py が見る
               SPEC_LOOP_RSVG="/nonexistent/rsvg-convert")
    return env


def run_git(repo: Path, env: dict[str, str], *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                   check=True, capture_output=True, env=env)


# 試料のリポジトリの写しの置き場（#494）。`main` が一時ディレクトリの中に決める。None なら写しを使わず毎回作る
TEMPLATES: Path | None = None
_templates: dict[tuple, Path] = {}
_templates_lock = threading.Lock()
_template_names = itertools.count()


def build_repo(root: Path, steps: list[tuple[str, ...]], env: dict[str, str]) -> None:
    """`steps` のとおりにリポジトリを作る。**同じ `steps` で 2 度目からは、1 度目に作り終えた直後の写しを複製する**（#494）。

    1 度目は今までどおりその場で作り（失敗も今までどおり `CalledProcessError` で返る）、作り終えた直後に写しを取る。
    写しは `.git` ごとのバイトの複製なので、本体が読むもの（コミットとタグの中身・作業ツリーのファイル・権限・symlink）は同じ。
    本体は git を索引や作業ツリーと突き合わせて読まない（`show`・`ls-tree`・`cat-file`・コミット間の `diff`・`rev-parse`・`tag --list`）ので、索引の stat 情報の違いは効かない。
    2026-11-01 の測定で、`build_repo` は 296 回・48 秒（git の子 3,769 本）で、変異の回は正しい本体の回と同じ `steps` を作り直していた。
    権限を変える手順（`chmod`——読めないファイルは写せない）を含む `steps` は写しを使わない。写しを取れなければ（`OSError`）その `steps` は毎回作る。

    **変異の作業者が同時に呼ぶ**（#1555）——写しの一覧は `_templates_lock` の中でだけ読み書きし、写しの名前は数え上げで振る
    （`len(_templates)` で振ると、同じ `steps` を同時に作り終えた 2 つの作業者が同じ名前に写し、片方の `rmtree` が他方の写しを消す）。
    一覧に載せるのは写し終えた後だけなので、載った写しを複製する側が書きかけを読むことは無い。"""
    assert_in_tmp(root)
    key = (tuple(tuple(step) for step in steps), tuple(sorted(env.items())))
    cacheable = TEMPLATES is not None and not any(step[0] == "chmod" for step in steps)
    with _templates_lock:
        cached = _templates.get(key) if cacheable else None
    if cached is not None:
        shutil.copytree(cached, root, symlinks=True)
        return
    _build_repo(root, steps, env)
    if cacheable:
        with _templates_lock:
            template = TEMPLATES / str(next(_template_names))
        try:
            shutil.copytree(root, template, symlinks=True)
        except OSError:
            shutil.rmtree(template, ignore_errors=True)
            return
        with _templates_lock:
            _templates.setdefault(key, template)


def _build_repo(root: Path, steps: list[tuple[str, ...]], env: dict[str, str]) -> None:
    root.mkdir(parents=True)
    run_git(root, env, "init", "-q", "-b", "main")
    for step in steps:
        if step[0] == "w":
            path = root / step[1]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(step[2], encoding="utf-8")
            run_git(root, env, "add", "-A")
        elif step[0] == "l":  # シンボリックリンク（リンク先は書いたまま）
            path = root / step[1]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(step[2])
            run_git(root, env, "add", "-A")
        elif step[0] == "i":  # 作業ツリーを通さず索引にだけ置く（大文字小文字を区別しない FS でも並べられる）。("i", パス, モード, 中身)
            blob = subprocess.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=step[3].encode(),
                                  check=True, capture_output=True, env=env).stdout.decode().strip()
            # パスは stdin で渡す——macOS の git は引数のパスを NFC に直す（core.precomposeunicode）ので、
            # --cacheinfo では NFD の試料が NFC に潰れ、試したつもりで試せていない形になる（#275）
            subprocess.run(["git", "-C", str(root), "update-index", "--add", "--index-info"],
                           input=f"{step[2]} {blob}\t{step[1]}\n".encode(), check=True, capture_output=True, env=env)
        elif step[0] == "c":
            run_git(root, env, "commit", "-q", "--allow-empty", "-m", "step")
        elif step[0] == "t":
            run_git(root, env, "tag", step[1])
        elif step[0] == "chmod":  # 作業ツリーのファイルの権限（commit の後。手書き部分は作業ツリーから読む）
            (root / step[1]).chmod(step[2])


def generate(scripts: Path, root: Path, out: Path | str, env: dict[str, str], extra: list[str] = ()) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", str(root), "--out", str(out), *extra],
                          capture_output=True, text=True, cwd=root, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def run_case(scripts: Path, root: Path, steps, stale: bool | str, env: dict[str, str], again: bool = True) -> Result:
    """`stale`: True なら本体が作ったのと同じ形の前の出力（印つき）を、"hand" なら手で置いたファイル（印なし）を、
    "evil" なら同じ場所の外を名指しする印を置いてから生成する。
    `again=False`（変異の回だけ。`judge_mutant`）なら 2 回目の生成を省き、結果の `again` などを読むと `_AgainSkipped` を投げる。"""
    try:
        build_repo(root, steps, env)
    except subprocess.CalledProcessError as e:  # 1 つの試料が作れなくても、実行全体は落とさない
        return Result(None, f"試料を作れなかった: {' '.join(e.cmd[-2:])}: {e.stderr.decode(errors='replace')}",
                      None, False, None)
    # ("arg", …) の手順は、生成に渡す引数（リポジトリには何もしない）
    extra = [value for step in steps if step[0] == "arg" for value in step[1:]]
    # ("out", 名前) の手順は、出力の名前（リポジトリには何もしない）
    out = root / "build" / "proposal" / next((step[1] for step in steps if step[0] == "out"), "proposal.md")
    # ("rawout", 値) の手順は、`--out` にそのまま渡す値（cwd は試料の根）。`.`・`/` は Path にすると名前が消えるので文字列で渡す
    raw = next((step[1] for step in steps if step[0] == "rawout"), None)
    if stale == "hand":
        write_hand(out)
    elif stale == "handspec":
        write_hand(out, ["spec.md"])
    elif stale == "evil":
        write_evil(out)
    elif stale:
        write_stale(out)
    code, output = generate(scripts, root, raw if raw is not None else out, env, extra)
    text = out.read_text(encoding="utf-8", errors="replace") if out.is_file() else None
    svg = (out.parent / "gantt.svg").is_file()
    spec = (out.parent / "spec.md").read_text(encoding="utf-8", errors="replace") if (out.parent / "spec.md").is_file() else None
    names = frozenset(p.name for p in out.parent.iterdir()) - {"proposal.md", "gantt.svg", "spec.md", MANIFEST} if out.parent.is_dir() else frozenset()
    if not again:
        r = Result(code, output, text, svg, None, spec, names, read_pptx(out.parent), None, None, out.parent)
        r.again_run = False
        return r
    again_out = root / "build" / "again" / "proposal.md"
    generate(scripts, root, again_out, env, extra)
    again = again_out.read_text(encoding="utf-8", errors="replace") if again_out.is_file() else None
    again_spec = (again_out.parent / "spec.md").read_text(encoding="utf-8", errors="replace") if (again_out.parent / "spec.md").is_file() else None
    return Result(code, output, text, svg, again, spec, names, read_pptx(out.parent), read_pptx(again_out.parent), again_spec,
                  out.parent)


def write_stale(out: Path) -> None:
    out.parent.mkdir(parents=True)
    for name in STALE:
        (out.parent / name).write_text("古い出力\n", encoding="utf-8")
    (out.parent / MANIFEST).write_text("# 本体が書くのと同じ形\n" + "\n".join(STALE) + "\n", encoding="utf-8")


def write_hand(out: Path, names: list[str] = HAND) -> None:
    out.parent.mkdir(parents=True)
    for name in names:
        (out.parent / name).write_text(HAND_TEXT, encoding="utf-8")


def write_evil(out: Path) -> None:
    """同じ場所の外（上・下のディレクトリ）を名指しする印。名指しされたファイルは消えてはならない。"""
    write_hand(out)
    (out.parent / "sub").mkdir()
    (out.parent / "sub" / "x.md").write_text(HAND_TEXT, encoding="utf-8")
    (out.parent.parent / "outside.md").write_text(HAND_TEXT, encoding="utf-8")
    (out.parent / MANIFEST).write_text("../outside.md\nsub/x.md\n..\n.\n" + MANIFEST + "\n", encoding="utf-8")


def read_pptx(directory: Path) -> dict:
    """PPTX のファイル名 → (zip の中のパス → 中身)。zip として読めなければ中身は空。"""
    import zipfile
    found = {}
    for path in sorted(directory.glob("*.pptx")) if directory.is_dir() else []:
        try:
            with zipfile.ZipFile(path) as z:
                found[path.name] = {n: z.read(n).decode("utf-8" if n.endswith((".xml", ".rels")) else "latin-1") for n in z.namelist()}
        except (zipfile.BadZipFile, UnicodeDecodeError):
            found[path.name] = {}
        found[path.name + ":bytes"] = path.read_bytes()
    return found


def run_no_git(scripts: Path, root: Path, env: dict[str, str], subdir: bool = False, worktree: bool = False,
               shape_checks: list[tuple[str, bool, str]] | None = None) -> Result:
    """作れる状態のリポジトリと古い出力を置いてから、git を起動できない PATH で生成する。

    `subdir` なら `--out` を渡さず下位ディレクトリから走らせる——既定の出力先（根の下）の古い出力が消えるか。
    `worktree` なら根を `git worktree add` で作る——根の `.git` が**ファイル**の形（#218 の狭いパス NP-1。#291）。
    これが無いと、`.git` を上へたどる判定を `.is_dir()` にしても緑のまま（試料の `.git` が常にディレクトリなので）。
    `shape_checks` を渡せば、試料の形の確かめを `check` せずにそこへ足す（#1555）——変異の作業者の中から `check` すると、
    宣言順に `check` する前の変異の結果より先に失敗の行が並ぶので、呼ぶ側が宣言順の位置で `check` する。
    """
    if worktree:
        main = root.parent / f"{root.name}-main"
        build_repo(main, SIGNED, env)
        run_git(main, env, "worktree", "add", "-q", str(root))
        shape = ("試料が worktree 型でない（根の .git がファイルでない）", (root / ".git").is_file(), str(root))
        if shape_checks is None:
            check(*shape)
        else:
            shape_checks.append(shape)
    else:
        build_repo(root, SIGNED, env)
    out = root / "build" / "proposal" / "proposal.md"
    write_stale(out)
    empty = root.parent / f"{root.name}-empty-path"
    empty.mkdir()
    no_git_env = {**env, "PATH": str(empty)}
    if subdir:
        proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--repo", "."],
                              capture_output=True, text=True, cwd=root / "docs", env=no_git_env)
        code, output = proc.returncode, proc.stdout + proc.stderr
    else:
        code, output = generate(scripts, root, out, no_git_env)
    names = frozenset(p.name for p in out.parent.iterdir()) - {"proposal.md", "gantt.svg", "spec.md", MANIFEST}
    return Result(code, output, out.read_text(encoding="utf-8", errors="replace") if out.is_file() else None,
                  (out.parent / "gantt.svg").is_file(), None,
                  (out.parent / "spec.md").read_text(encoding="utf-8", errors="replace") if (out.parent / "spec.md").is_file() else None, names)


# git を起動できないとき: 古い出力を消し、2 で終わる（トレースバックの 1 にしない）
def no_git(r: Result) -> bool:
    return not_made(2)(r) and r.output.count("前に作った出力を消した") == len(STALE) and "Traceback" not in r.output


# git を起動できない試料の形: (下位ディレクトリから走らせるか, 根を worktree 型にするか)
NO_GIT_SHAPES = [(False, False), (True, False), (True, True)]

# (名前, 壊す前, 壊した後, 殺す試料は下位ディレクトリから走らせるか, 根を worktree 型にするか)
NO_GIT_MUTATIONS = [
    ("git を起動できないと落ちる", "    except signoff.Unjudged:\n        pass",
     "    except ZeroDivisionError:\n        pass", True, False),  # `--out` を渡すと根を求めないので、下位からでないと届かない
    ("git で根を求められないと .git をたどらない", "    for parent in (repo.resolve(), *repo.resolve().parents):",
     "    for parent in ():", True, False),
    # worktree の根は `.git` がファイル。ディレクトリ型の試料ではこの変異が生き残る（#218 の狭いパス NP-1。#291）
    ("worktree 型の根の .git を見落とす", '        if (parent / ".git").exists():', '        if (parent / ".git").is_dir():',
     True, True),
]


def run_previous(scripts: Path, root: Path, env: dict[str, str]) -> tuple[int, int, str, list[str]]:
    """本物の前の実行（PPTX と図を含む）のあとに照合で止め、前の実行が書いたものが全部消えるかを見る（陽性対照。#405）。

    試料の前の出力（`write_stale`）は印を手で書くので、**本体が印に何を載せるか**はこちらでしか見えない。
    返すのは (前の実行の終了コード, 止めた実行の終了コード, 出力, 残ったファイル)。
    """
    build_repo(root, SIGNED_S, env)
    out = root / "build" / "proposal" / "proposal.md"
    first, _ = generate(scripts, root, out, env, ["--pptx"])
    second, output = generate(scripts, root, out, env, ["--pptx", "--req", "signoff/v1/req-99"])
    return first, second, output, sorted(p.name for p in out.parent.iterdir()) if out.parent.is_dir() else []


def previous_removed(result: tuple[int, int, str, list[str]]) -> bool:
    first, second, output, left = result
    # 前の実行は提案書・ガントチャート・仕様書・図 1 つ・PPTX 2 つ・別紙（7 つ）を書いた
    return first == 0 and second == 2 and not left and output.count("前に作った出力を消した") == 7


# 本物の前の実行で殺す変異。(名前, 壊す前, 壊した後)
PREVIOUS_MUTATIONS = [
    ("印に PPTX と図を載せない", "*sorted(p.name for p in outputs)]", '*sorted(p.name for p in outputs if p.suffix == ".md")]'),
    ("印を書かない", "        (directory / MANIFEST).write_text(", "        (directory / 'unused').write_text("),
]


def run_all(scripts: Path, work: Path, env: dict[str, str]) -> dict[str, Result]:
    return {name: run_case(scripts, work / f"case{i}", steps, stale, env)
            for i, (name, steps, stale, _) in enumerate(CASES)}


def with_old_names(steps: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
    return [(s[0], OLD_NAMES.get(s[1], s[1]), *s[2:]) if s[0] == "t" else s for s in steps]


# 衝突の片側が素の v1 そのものであるときだけ数える——v1/x と v1/x/y の衝突も同じ形で落ちる（#309）
V1_COLLISION = re.compile(r"'refs/tags/v1' exists|cannot (?:lock ref|create) 'refs/tags/v1'")


def old_names_collide(root: Path, steps: list[tuple[str, ...]], env: dict[str, str]) -> str:
    """承認のタグを #260 の名前にして作る。タグの手順で失敗すれば空文字列、そうでなければ何が起きたか。"""
    old = with_old_names(steps)
    if old == steps:
        return "置き換える承認のタグが試料に無い"
    try:
        build_repo(root, old, env)
    except subprocess.CalledProcessError as e:
        if "tag" not in e.cmd:
            return f"タグ以外の手順で作れなかった: {' '.join(e.cmd[-2:])}"
        # タグの失敗なら何でもよいのではない——同じ名前の付け直しも tag で落ちる（#309）
        stderr = e.stderr.decode(errors="replace")
        return "" if V1_COLLISION.search(stderr) else f"素の v1 との衝突ではない理由で作れなかった: {stderr.strip()}"
    return "#260 の名前でも作れた（素の v1 と衝突していない）"


def as_expected(name: str, result: Result) -> bool:
    return next(case for case in CASES if case[0] == name)[3](result)


def judge_mutant(scripts: Path, root: Path, killer: str, env: dict[str, str]) -> tuple[bool, Result]:
    """変異の回: 名指しした試料を回し、(期待どおりか, 結果) を返す。**まず 2 回目の生成を省いて回し**（#494）、判定が 2 回目の結果を
    読んだら（`_AgainSkipped`）、別の場所で 2 回目の生成つきで回し直して判定する——**省くかどうかは判定が読んだかで決まり、人が選ばない。**

    2 回目の生成（`build/again/`）を読むのは「同じ入力から同じバイト」を見る判定だけで、残りの判定には結果に効かない。
    **省いた回は、手順が 1 つ減る**——2 回目の生成が `build/proposal/` を変える変異（出力の場所の外を書く・消す）なら、`files` が
    全部を回す形と違いうる。違えば殺せる向きにも生き残る向きにもなりうるが、生き残ればこのテストが赤で名指しする（黙って弱くならない）。"""
    _, steps, stale, judge = next(case for case in CASES if case[0] == killer)
    result = run_case(scripts, root, steps, stale, env, again=False)
    try:
        return judge(result), result
    except _AgainSkipped:
        result = run_case(scripts, root.with_name(root.name + "-again"), steps, stale, env)
        return judge(result), result


def copy_scripts(dest: Path) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(SCRIPTS, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


# 大文字小文字を区別しない FS でだけ判別できる試料（区別する FS では旧い実装でも期待どおりになる）。名指しした変異は、
# 区別する FS では飛ばし、飛ばしたことを出力に書く（緑のふりをしない）。試料そのものはどの FS でも走らせる
CASE_FOLD_ONLY = {"綴りの違う内部の表は重ね合わせが断る"}
folded_skips: list[str] = []
folded_left: list[str] = []  # LEFTOVER_MUTATIONS のうち、その FS では判別できないので飛ばしたもの


def case_insensitive(tmp: Path) -> bool:
    probe = tmp / "case-probe"
    probe.write_text("x", encoding="utf-8")
    return (tmp / "CASE-PROBE").exists()


# **子プロセスだけで判定する変異は作業者のプールで同時に当てる**（#1555）——直列に 1 件ずつ当てていて、単体で壁時計 160 秒・CPU ÷ 壁時計 0.9
# だった（#1517 の計測 1）。変異はそれぞれ別の一時ディレクトリに本体の写しと試料を作り、子プロセス（本体・git）を走らせるので互いに独立している。
# **プロセスではなくスレッド**——仕事の大半は子プロセスの待ちで GIL を放す（`test-scaffold.py` の #1361 と同じ形）。
# **結果は渡した順に `check` する**（終わった順ではない）——失敗の行の並びは直列のときと同じ。
# **`--jobs N` で絞る**——`check-all.py` が入れ子として親の半分を渡す（`NESTED`）。上限は `test-scaffold.py`・`test-ledger.py` と同じ 4。
JOBS_MAX = max(1, min(4, os.cpu_count() or 1))
JOBS = JOBS_MAX
pool_sizes: list[int] = []


class _Pool(concurrent.futures.ThreadPoolExecutor):
    """変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（`--pool-size` が出す）。"""

    def __init__(self, max_workers, **kwargs):
        pool_sizes.append(max_workers)
        super().__init__(max_workers, **kwargs)


def run_jobs(jobs: list[Callable[[], tuple[bool, str]]]) -> list[tuple[bool, str]]:
    """`jobs` を `JOBS` 個の作業者で当て、結果を**渡した順に**返す。"""
    with _Pool(max_workers=JOBS) as pool:
        return list(pool.map(lambda job: job(), jobs))


def check_pool_size() -> None:
    """自分を `--jobs N --pool-size` で起こし、プールに渡した作業者の数が `min(N, 上限)` かを見る
    （`test-scaffold.py` と同じ形——受けた `--jobs` を使わなくても、遅く・速くなるだけで緑のままなので）。`--jobs 0` は断る（2）。"""
    for asked in (1, 99):
        want = min(asked, JOBS_MAX)
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", str(asked), "--pool-size"],
                              capture_output=True, text=True, timeout=120)
        got = proc.stdout.strip()
        check(f"--jobs {asked} で変異のプールに渡す作業者は {want}（出力: {got or '空'}・終了コード {proc.returncode}）",
              proc.returncode == 0 and got == str(want))
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", "0", "--pool-size"],
                          capture_output=True, text=True, timeout=120)
    check(f"--jobs 0 を断らない（終了コード {proc.returncode}）", proc.returncode == 2)


def main() -> int:
    global JOBS
    parser = argparse.ArgumentParser(description="build-proposal.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=JOBS_MAX,
                        help=f"子プロセスだけで判定する変異を同時に当てる作業者の数（既定と上限: {JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true",
                        help="変異のプールに渡す作業者の数を出して終わる（試料の中で使う）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    JOBS = min(opts.jobs, JOBS_MAX)
    if opts.pool_size:
        run_jobs([])  # 変異を当てる経路そのもの（`run_jobs`）でプールを作る——仕事が 0 件なので作業者は起きない
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    check("_Found・_AgainSkipped は BaseException の直接の子（将来 except Exception に飲まれない）",
          _Found.__bases__ == (BaseException,) and _AgainSkipped.__bases__ == (BaseException,))
    if shutil.which("git") is None:
        print("git が無いので走らせていない（緑ではない）", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="proposal-test-") as tmp:
        tmp_path = Path(tmp)
        home = tmp_path / "home"
        home.mkdir()
        env = sandbox_env(home)
        global TEMPLATES
        TEMPLATES = tmp_path / "templates"
        scripts = copy_scripts(tmp_path / "scripts")
        for name, result in run_all(scripts, tmp_path / "work", env).items():
            check(f"試料が期待どおりでない: {name}", as_expected(name, result), f"exit={result.code} {result.output[-300:]}")
        # 2 回目の生成を省く形の対照（#494）: 正しい本体で、変異の回と同じ呼び方（judge_mutant）でも期待どおり——
        # 2 回目の結果を読む試料（回し直しの経路）と読まない試料（省いたままの経路）の両方
        for control in ("同じ入力から同じバイト", CASES[0][0]):
            ok, result = judge_mutant(scripts, tmp_path / f"judge-control-{CASES.index(next(c for c in CASES if c[0] == control))}", control, env)
            check(f"judge_mutant: 正しい本体の試料が期待どおりでない（{control}）", ok, result.output[-300:])
            check(f"judge_mutant: 2 回目の生成を{'回し直す' if control == '同じ入力から同じバイト' else '省く'}はずの経路を通らない（{control}）",
                  result.again_run == (control == "同じ入力から同じバイト"))
        for index, name in enumerate(COEXIST):
            steps = next(case[1] for case in CASES if case[0] == name)
            problem = old_names_collide(tmp_path / f"old{index}", steps, env)
            check(f"試料が #260 の名前を判別していない: {name}", not problem, problem)

        for subdir, worktree in NO_GIT_SHAPES:
            result = run_no_git(scripts, tmp_path / f"nogit-{subdir}-{worktree}", env, subdir, worktree)
            check(f"試料が期待どおりでない: git を起動できない（下位から: {subdir}・worktree 型: {worktree}）", no_git(result),
                  f"exit={result.code} {result.output[-300:]}")

        result = run_previous(scripts, tmp_path / "previous", env)
        check("試料が期待どおりでない: 本物の前の実行が書いたものを消す", previous_removed(result), str(result[:2]) + result[2][-300:])

        source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        qa_source = (SCRIPTS / QA_TARGET).read_text(encoding="utf-8")
        fold_fs = case_insensitive(tmp_path)
        # 子プロセスだけで判定する変異は、宣言順に予定を並べてプールで当て、結果を宣言順に check する（#1555）
        planned: list[tuple[str, int | None, bool, str]] = []  # (失敗のときの文言, jobs の番号。当てないなら None, 当てないときの判定, 詳細)
        jobs: list[Callable[[], tuple[bool, str]]] = []

        def plan(message: str, job: Callable[[], tuple[bool, str]]) -> None:
            """`job` は (生き残ったか, 詳細) を返す。"""
            planned.append((message, len(jobs), True, ""))
            jobs.append(job)

        def unreached(name: str, detail: str) -> None:
            planned.append((f"変異が届いていない: {name}", None, False, detail))

        def previous_job(index: int, text: str) -> tuple[bool, str]:
            mutated = copy_scripts(tmp_path / f"mut-prev{index}")
            (mutated / TARGET).write_text(text, encoding="utf-8")
            result = run_previous(mutated, tmp_path / f"mutwork-prev{index}", env)
            return previous_removed(result), result[2][-300:]

        def no_git_job(index: int, text: str, subdir: bool, worktree: bool) -> tuple[bool, str, list[tuple[str, bool, str]]]:
            """試料の形の確かめ（worktree 型）は返して、宣言順の位置で check する（作業者の中で check しない）。"""
            mutated = copy_scripts(tmp_path / f"mut-nogit{index}")
            (mutated / TARGET).write_text(text, encoding="utf-8")
            shapes: list[tuple[str, bool, str]] = []
            result = run_no_git(mutated, tmp_path / f"mutwork-nogit{index}", env, subdir, worktree, shapes)
            return no_git(result), result.output[-300:], shapes

        def judged_job(label: str, index: int, target: str, text: str, killer: str) -> tuple[bool, str]:
            mutated = copy_scripts(tmp_path / f"mut{label}{index}")
            (mutated / target).write_text(text, encoding="utf-8")
            ok, result = judge_mutant(mutated, tmp_path / f"mut{label}work{index}", killer, env)
            return ok, result.output[-300:]

        for index, (name, before, after) in enumerate(PREVIOUS_MUTATIONS):
            if source.count(before) != 1:
                unreached(name, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            plan(f"変異が生き残った: {name}", functools.partial(previous_job, index, source.replace(before, after)))
        for index, (name, before, after, subdir, worktree) in enumerate(NO_GIT_MUTATIONS):
            if source.count(before) != 1:
                unreached(name, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            plan(f"変異が生き残った: {name}", functools.partial(no_git_job, index, source.replace(before, after), subdir, worktree))
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            if killer in CASE_FOLD_ONLY and not fold_fs:
                folded_skips.append(name)
                continue
            count = source.count(before)
            if count != 1:
                unreached(name, f"壊す箇所が {count} 回現れる")
                continue
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(judged_job, "", index, TARGET, source.replace(before, after), killer))
        for index, (name, before, after, killer) in enumerate(QA_MUTATIONS):
            count = qa_source.count(before)
            if count != 1:
                unreached(name, f"{QA_TARGET} で壊す箇所が {count} 回現れる")
                continue
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(judged_job, "qa", index, QA_TARGET, qa_source.replace(before, after), killer))
        results = run_jobs(jobs)
        for message, k, fixed, detail in planned:  # 宣言順（終わった順ではない）
            if k is None:
                check(message, fixed, detail)
            else:
                ok, detail, *shapes = results[k]
                for shape in (shapes[0] if shapes else ()):  # 試料の形の確かめは、1 つずつ当てたときと同じく変異の判定の前
                    check(*shape)
                check(message, not ok, detail)

        problems = compose_problems(SCRIPTS)
        check("compose が暫定・確定・未決定を分けない", not problems, "; ".join(problems))
        source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after) in enumerate(COMPOSE_MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutcompose{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（compose を直接呼んで殺せるはず）", bool(compose_problems(mutated)))

        problems = write_failure_problems(SCRIPTS)
        check("書いている途中で失敗したときに書きかけを消さない", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(WRITE_MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutwrite{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（write_outputs を直接呼んで殺せるはず）", bool(write_failure_problems(mutated)))

        problems = entry_problems(SCRIPTS, tmp_path / "entry", env)
        check("git を起動できない・-OO の引数なしの扱いが違う", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(ENTRY_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutentry{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}", bool(entry_problems(mutated, tmp_path / f"mutentrywork{index}", env)))

        problems = ownership_problems(SCRIPTS)
        check("読めない印か辿れない出力先の扱いが違う", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(OWN_MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutown{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（読めない印か辿れない出力先で殺せるはず）", bool(ownership_problems(mutated)))

        problems = hand_spelling_problems(SCRIPTS)
        check("手書き部分のフォルダの綴り違いを名指しして 2・綴りどおりなら読む（#514）", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(HAND_SPELLING_MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"muthand{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（手書き部分の綴りで殺せるはず）", bool(hand_spelling_problems(mutated)))

        problems = locked_problems(SCRIPTS)
        check("前の出力を消せない場所の扱いが違う", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(LOCKED_MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutlocked{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（消せない出力先で殺せるはず）", bool(locked_problems(mutated)))

        problems = link_problems(SCRIPTS, tmp_path / "link", env)
        check("一時ディレクトリの外・リンクの古い出力・読めない印の扱いが違う", not problems, "; ".join(problems))
        # 止める形の陰性対照（#494）: 正しい本体では、変異の回と同じ呼び方（found）でも「見つけた」にならない
        check("found: 正しい本体のリンクの試料で問題を見つける（止める形が何でも殺す）",
              found_controls() and not found(link_problems, SCRIPTS, tmp_path / "link-found", env))
        for index, (name, before, after) in enumerate(LINK_MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutlink{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（#512 の試料で殺せるはず）", found(link_problems, mutated, tmp_path / f"mutlinkwork{index}", env))

        problems = leftover_problems(SCRIPTS, tmp_path / "leftover", env)
        check("作れなかったときに残った前の出力の名指しが違う", not problems, "; ".join(problems))
        for index, (name, before, after, killer) in enumerate(LEFTOVER_MUTATIONS):
            if killer not in left_names():  # 名札の綴りの誤りを「殺した」と数えない（#550 の 1 パス目 CR1）
                check(f"変異の名札の試料が無い: {name}", False, killer)
                continue
            if (name in LEFTOVER_CASE_FOLD_ONLY and not fold_fs) or (name in LEFTOVER_CASE_SENSITIVE_ONLY and fold_fs):
                folded_left.append(name)
                continue
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mutleft{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                  found(leftover_problems, mutated, tmp_path / f"mutleftwork{index}", env, killer))

    check_pool_size()

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    if folded_skips or folded_left:
        print(f"飛ばした（その FS では判別できない——大文字小文字を区別する／しない）: 変異 {'・'.join(folded_skips + folded_left)}")
    print(f"OK: 試料 {len(CASES) + 8 + sum(len(left_shapes(s[5])) for s in LEFT_SCENARIOS) + len(LEFT_FIXED) + LINK_FIXTURES} 件・変異 {len(MUTATIONS) - len(folded_skips) + len(NO_GIT_MUTATIONS) + len(PREVIOUS_MUTATIONS) + len(QA_MUTATIONS) + len(COMPOSE_MUTATIONS) + len(WRITE_MUTATIONS) + len(OWN_MUTATIONS) + len(HAND_SPELLING_MUTATIONS) + len(LOCKED_MUTATIONS) + len(LINK_MUTATIONS) + len(ENTRY_MUTATIONS) + len(LEFTOVER_MUTATIONS) - len(folded_left)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
