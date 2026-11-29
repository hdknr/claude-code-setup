#!/usr/bin/env python3
"""`check-design-system.py`（design-system の機械の検査。#1618）の回帰テスト。

    python3 scripts/test-check-design-system.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/`）。spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/design-system/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べて走らせる。

見るもの:

1. **#1618 の受入基準（機械の検査）**——`references/review.md` の「機械の検査」の行ごとに、1 つずつ崩した正本で違反（1）・未決定（3）・起票の候補が出ること。
   正しく書いた例（v1・モード・足した状態・v2 で行を足して消した例）で 0。デザインの表が無ければ 0。
2. **終了コード**——0・1・2・3・4 と、1 が 3 より強いこと。spec-loop の見つけ方（引数・環境変数・隣・`installed_plugins.json`）と版の範囲で 4。
3. **検査がファイルを書かない・Q&A の番号を振らない**——どの試料でも、実行の前後で一時ディレクトリの全部（正本とプラグインの写し）のバイトが変わらない（`__pycache__` も書かない）。
4. **本体の定数が `plugins/design-system/references/` の原本と一致する**（列・空でよい列・設定の項目・語彙・種類・検査の名前・spec-loop の版の範囲と環境変数）。
   screen-spec の語彙の写しが screen-spec の `check-screens.py` の定数と、表の置き場所と鍵が spec-loop の `merge-versions.py` の `DESIGN_TABLES` と一致する。崩すと落ちることも見る。
5. **コントラスト比の性質（受入基準 A13）**——標準ライブラリの `random` で生成した 2 色で、対称・1 以上 21 以下・同じ色は 1・黒と白は 21・灰色は白から離れるほど比が上がる。seed は毎回変え、出力に出す
   （Hypothesis は依存に無い——計画ファイルの表の代替の記録）。性質を破る変異で落ちることも見る。
6. **リポジトリの外で単体で動く**——プラグインを一時ディレクトリに写し、`python3 -I` で走らせる。`-OO` でも動く。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP` を外す
（試料が名指すときだけ一時ディレクトリの値を渡す）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "design-system"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
TARGET = "check-design-system.py"
REFS = PLUGIN / "references"
CANON = "design-system"

D = "v1/requirements/design/"
TOK, CMP, CS, PAT, RUL, SET, PRO = (D + "data/tokens.csv", D + "data/components.csv", D + "data/component-specs.csv",
                                    D + "data/patterns.csv", D + "data/rules.csv", D + "settings.csv", D + "principles.md")
QA = "v1/shared/qa.csv"
QA_DEV = "v1/spec/qa-dev.csv"

QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
TOK_HEAD = "トークン,層,種類,値,説明,根拠\n"
CMP_HEAD = "部品ID,名前,表示名,項目の種類,目的,使う場面,使わない場面,根拠\n"
CS_HEAD = "番号,部品ID,バリエーション,状態,文字色,背景色,枠線,ほかのトークン,キーボード操作,読み上げ,根拠\n"
PAT_HEAD = "パターンID,名前,場面,使う部品,振る舞い,screen-spec の項目,根拠\n"
RUL_HEAD = "規則ID,区分,対象,規則,確かめ方,根拠\n"

TOKENS = [
    "color.blue.600,基本,color,#0055ff,主の青,Q-001",
    "color.white,基本,color,#ffffff,白,Q-001",
    "color.gray.900,基本,color,#111111,濃い灰,Q-001",
    "color.text.on-primary,意味,color,{color.white},主ボタンの文字,Q-001",
    "color.button.bg,部品,color,{color.blue.600},主ボタンの背景,Q-001",
    "color.button.fg,部品,color,{color.text.on-primary},主ボタンの文字,Q-001",
    "space.2,基本,dimension,8px,余白,Q-001",
    "motion.fast,基本,duration,150ms,速い動き,Q-001",
    "font.bold,基本,fontWeight,700,太字,Q-001",
    "ease.out,基本,cubicBezier,\"[0, 0, 0.58, 1]\",減速,Q-001",
]
COMPONENTS = ["CMP-001,Button,ボタン,ボタン,操作を起こす,主操作,画面の移動,Q-001"]
SPECS = [
    "CS-001,CMP-001,primary,通常,color.button.fg,color.button.bg,,space.2,Enter・Space で押す,button,Q-001",
    "CS-002,CMP-001,primary,フォーカス,color.button.fg,color.button.bg,,space.2,Enter・Space で押す,button,Q-001",
    "CS-003,CMP-001,primary,無効,color.button.fg,color.button.bg,,,なし,button。無効を伝える,RUL-001",
]
PATTERNS = ["PAT-001,確認ダイアログ,消す前,CMP-001,モーダル。Esc で閉じる,ダイアログの実体,Q-001"]
RULES = ["RUL-001,アクセシビリティ,全体,文字と背景のコントラストを保つ,機械:コントラスト比,Q-001"]
SETTINGS = "項目,値\n名前,acme-ds\n表示名,ACME\nコントラスト比の基準,4.5\n"


def qa_row(number: str, answer: str, target: str, state: str) -> str:
    return f"{number},要求確定,質問 {number},A: はい / B: いいえ,A,理由,{answer},{target},{state},\n"


def csv_of(head: str, rows: list[str]) -> str:
    return head + "".join(r + "\n" for r in rows)


def base(**over) -> dict[str, str]:
    files = {
        QA: QA_HEAD + qa_row("Q-001", "A（デザイン担当 2026-11-20）", "requirements/design/data/tokens.csv", "反映済み")
        + qa_row("Q-002", "未回答", "—", "確認中") + qa_row("Q-003", "B（デザイン担当 2026-11-21）", "—", "確認中"),
        QA_DEV: QA_HEAD + qa_row("D-001", "未回答", "—", "確認中"),
        SET: SETTINGS,
        TOK: csv_of(TOK_HEAD, TOKENS),
        CMP: csv_of(CMP_HEAD, COMPONENTS),
        CS: csv_of(CS_HEAD, SPECS),
        PAT: csv_of(PAT_HEAD, PATTERNS),
        RUL: csv_of(RUL_HEAD, RULES),
        PRO: "# ACME の原則\n\n主ボタンは 1 つ（Q-001）\n",
    }
    for key, value in over.items():
        path = {"TOK": TOK, "CMP": CMP, "CS": CS, "PAT": PAT, "RUL": RUL, "SET": SET, "PRO": PRO, "QA": QA}.get(key, key)
        if value is None:
            files.pop(path, None)
        else:
            files[path] = value
    return files


def tokens(*extra: str, drop: tuple[str, ...] = (), replace: dict[str, str] | None = None) -> str:
    rows = [replace.get(r.split(",")[0], r) if replace else r for r in TOKENS if r.split(",")[0] not in drop]
    return csv_of(TOK_HEAD, rows + list(extra))


def specs(*extra: str, drop: tuple[str, ...] = (), replace: dict[str, str] | None = None) -> str:
    rows = [replace.get(r.split(",")[0], r) if replace else r for r in SPECS if r.split(",")[0] not in drop]
    return csv_of(CS_HEAD, rows + list(extra))


DARK = "項目,値\n名前,acme-ds\n表示名,ACME\nモード,ライト、ダーク\nコントラスト比の基準,4.5\n"
V2 = "v2/requirements/design/"

# (名前, 試料, 期待する終了コード, 出力に在るべき文字列, 出力に無いべき文字列, 追加の引数)
CASES: list[tuple] = [
    ("正しい例: 0", base(), 0, ["違反 0 件・必須の欄が空 0 件・未決定 0 件"], ["起票の候補:"], ()),
    ("デザインの表が無い: 0", base(TOK=None, CMP=None, CS=None, PAT=None, RUL=None, SET=None, PRO=None), 0, ["デザインの表が無い"], ["違反"], ()),
    ("init の直後の形（見出し行だけ）: 0", base(TOK=TOK_HEAD, CMP=CMP_HEAD, CS=CS_HEAD, PAT=PAT_HEAD, RUL=RUL_HEAD, PRO=None,
                                          SET="項目,値\n名前,acme-ds\n表示名,ACME\n"), 0, ["違反 0 件"], ["起票の候補:"], ()),
    # ---- 表の形
    ("表が 1 つ無い: 1", base(PAT=None), 1, ["patterns.csv: 表が無い"], [], ()),
    ("見出し行が違う: 1", base(RUL=RUL_HEAD.replace("確かめ方", "確認") + RULES[0] + "\n"), 1, ["見出し行が決まり"], [], ()),
    ("トークンの名前の形: 1", base(TOK=tokens("Color.Red,基本,color,#ff0000,赤,Q-001")), 1, ["Color.Red: トークンの名前は"], [], ()),
    ("部品ID の桁: 1", base(CMP=csv_of(CMP_HEAD, ["CMP-1,Button,ボタン,ボタン,操作,主操作,,Q-001"]),
                         CS=specs(replace={s.split(",")[0]: s.replace("CMP-001", "CMP-1") for s in SPECS}),
                         PAT=csv_of(PAT_HEAD, [PATTERNS[0].replace("CMP-001", "CMP-1")])), 1, ["CMP-1: 部品ID は CMP- と 3 桁以上"], [], ()),
    ("層の語彙: 1", base(TOK=tokens("color.x,中間,color,#ff0000,赤,Q-001")), 1, ["color.x 層: 層 '中間' は決まった値"], [], ()),
    ("種類の語彙: 1", base(TOK=tokens("size.x,基本,size,8px,大きさ,Q-001")), 1, ["種類 'size' は決まった値"], [], ()),
    ("必須の欄が空: 3", base(TOK=tokens(replace={"space.2": "space.2,基本,dimension,8px,,Q-001"})), 3, ["必須の欄が空: requirements/design/data/tokens.csv space.2 説明"], [], ()),
    ("項目の種類の語彙: 1", base(CMP=csv_of(CMP_HEAD, ["CMP-001,Button,ボタン,ボタン、押す,操作,主操作,,Q-001"])), 1, ["screen-spec の項目の種類 '押す'"], [], ()),
    ("部品の名前の形: 1", base(CMP=csv_of(CMP_HEAD, ["CMP-001,1Button,ボタン,ボタン,操作,主操作,,Q-001"])), 1, ["英字で始まる英数字の識別名でない"], [], ()),
    ("部品の名前の重なり: 1", base(CMP=csv_of(CMP_HEAD, COMPONENTS + ["CMP-002,Button,ボタン 2,ボタン,操作,主操作,,Q-001"])), 1, ["CMP-002 名前: Button は CMP-001 と重なる"], [], ()),
    # ---- 根拠
    ("根拠の Q&A が無い: 1", base(TOK=tokens("color.x,基本,color,#ff0000,赤,Q-099")), 1, ["Q&A Q-099 が Q&A 表に無い"], [], ()),
    ("根拠が Q&A でも規則ID でもない: 1", base(TOK=tokens("color.x,基本,color,#ff0000,赤,デザイン担当")), 1, ["'デザイン担当' はQ&A の番号か規則IDでない"], [], ()),
    ("根拠の規則ID が無い: 1", base(TOK=tokens("color.x,基本,color,#ff0000,赤,RUL-009")), 1, ["規則ID RUL-009 が"], [], ()),
    ("規則の根拠に規則ID: 1", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,原則,全体,簡潔に,人,RUL-001"])), 1, ["'RUL-001' はQ&A の番号でない"], [], ()),
    ("根拠に内部の Q&A: 0", base(TOK=tokens("color.x,基本,color,#ff0000,赤,D-001"), CS=specs("CS-004,CMP-001,primary,ホバー,color.button.fg,color.x,,,Enter,button,Q-001")), 0, ["違反 0 件"], [], ()),
    ("回答があるが反映していない Q&A: 警告", base(TOK=tokens("color.x,基本,color,#ff0000,赤,Q-003"), CS=specs("CS-004,CMP-001,primary,ホバー,color.button.fg,color.x,,,Enter,button,Q-001")), 0,
     ["警告: requirements/design/data/tokens.csv color.x 根拠: Q&A Q-003 は回答があるが反映していない"], [], ()),
    # ---- トークン
    ("別名の行き先が無い: 1", base(TOK=tokens("color.x,意味,color,{color.none},x,Q-001")), 1, ["別名の行き先 color.none が"], [], ()),
    ("別名が循環: 1", base(TOK=tokens("color.a,意味,color,{color.b},a,Q-001", "color.b,意味,color,{color.a},b,Q-001")), 1, ["別名が循環する"], [], ()),
    ("別名の先と種類が違う: 1", base(TOK=tokens("color.x,意味,color,{space.2},x,Q-001")), 1, ["別名の行き先 space.2 の種類 dimension とこの行の種類 color が違う"], [], ()),
    ("別名にモード: 1", base(SET=DARK, TOK=tokens("color.x,意味,color,{color.white@ダーク},x,Q-001", "color.white@ダーク,基本,color,#eeeeee,白,Q-001")), 1, ["別名にモードを書かない"], [], ()),
    ("別名を値の一部に: 1", base(TOK=tokens("color.x,意味,color,a{color.white},x,Q-001")), 1, ["別名は値の全体を"], [], ()),
    ("色の形: 1", base(TOK=tokens("color.x,基本,color,blue,青,Q-001")), 1, ["'blue' は種類 color の形でない"], [], ()),
    ("寸法の単位: 1", base(TOK=tokens("space.x,基本,dimension,16,余白,Q-001")), 1, ["'16' は種類 dimension の形でない"], [], ()),
    ("太さの範囲: 1", base(TOK=tokens("font.x,基本,fontWeight,1001,太さ,Q-001")), 1, ["種類 fontWeight の形でない"], [], ()),
    ("ベジェの x: 1", base(TOK=tokens("ease.x,基本,cubicBezier,\"[0, 0, 1.5, 1]\",x,Q-001")), 1, ["種類 cubicBezier の形でない"], [], ()),
    # #1618 では合成の型を空でなければ通した——#1619 で DTCG と同じ鍵の JSON に決めたので、CSS の形の文字列は違反（意図した変更）
    ("合成の型の CSS の形の文字列: 1", base(TOK=tokens("shadow.x,基本,shadow,0 1px 2px #0003,影,Q-001")), 1, ["shadow.x 値: 種類 shadow の値は JSON で書く"], [], ()),
    ("意味の層に値そのもの: 警告", base(TOK=tokens("color.y,意味,color,#123456,y,Q-001")), 0, ["警告: requirements/design/data/tokens.csv color.y: 層 意味 の値は別名"], [], ()),
    # ---- モード
    ("モードの正しい例: 0", base(SET=DARK, TOK=tokens("color.text.on-primary@ダーク,意味,color,{color.gray.900},暗い時の文字,Q-001",
                                                       "color.gray.900@ダーク,基本,color,#ffffff,暗い時の灰,Q-001")), 0, ["違反 0 件"], [], ()),
    ("モードの行の元が無い: 1", base(SET=DARK, TOK=tokens("color.none@ダーク,基本,color,#000000,x,Q-001")), 1, ["モードの値の元のトークン color.none が無い"], [], ()),
    ("宣言していないモード: 1", base(SET=DARK, TOK=tokens("color.white@高コントラスト,基本,color,#ffffff,白,Q-001")), 1, ["モード '高コントラスト' は"], [], ()),
    ("既定のモードの行: 1", base(SET=DARK, TOK=tokens("color.white@ライト,基本,color,#ffffff,白,Q-001")), 1, ["モード 'ライト' は"], [], ()),
    ("モードを宣言していないのにモードの行: 1", base(TOK=tokens("color.white@ダーク,基本,color,#eeeeee,白,Q-001")), 1, ["モードを宣言していない"], [], ()),
    ("モードの行の層が元と違う: 1", base(SET=DARK, TOK=tokens("color.white@ダーク,意味,color,#eeeeee,白,Q-001")), 1, ["層 が元のトークン color.white と違う"], [], ()),
    ("モードの循環: 1", base(SET=DARK, TOK=tokens("color.a,意味,color,{color.white},a,Q-001", "color.b,意味,color,{color.white},b,Q-001",
                                                  "color.a@ダーク,意味,color,{color.b},a,Q-001", "color.b@ダーク,意味,color,{color.a},b,Q-001")), 1, ["別名が循環する", "モード ダーク"], [], ()),
    # ---- 部品の仕様・パターン・規則
    ("仕様の部品ID が無い: 1", base(CS=specs("CS-004,CMP-009,primary,通常,,,,,Enter,button,Q-001")), 1, ["CS-004 部品ID: CMP-009 が"], [], ()),
    ("仕様のトークンが無い: 1", base(CS=specs("CS-004,CMP-001,primary,ホバー,color.none,color.button.bg,,,Enter,button,Q-001")), 1, ["CS-004 文字色: トークン color.none が"], [], ()),
    ("仕様のほかのトークンが無い: 1", base(CS=specs("CS-004,CMP-001,primary,ホバー,,,,space.9,Enter,button,Q-001")), 1, ["CS-004 ほかのトークン: トークン space.9 が"], [], ()),
    ("仕様の背景色が色でない: 1", base(CS=specs("CS-004,CMP-001,primary,ホバー,color.button.fg,space.2,,,Enter,button,Q-001")), 1, ["CS-004 背景色: トークン space.2 の種類が color でない"], [], ()),
    ("仕様に {} で包んだ名前: 1", base(CS=specs("CS-004,CMP-001,primary,ホバー,{color.button.fg},color.button.bg,,,Enter,button,Q-001")), 1, ["CS-004 文字色: トークン {color.button.fg} が"], [], ()),
    ("同じ部品・バリエーション・状態: 1", base(CS=specs("CS-004,CMP-001,primary,通常,color.button.fg,color.button.bg,,,Enter,button,Q-001")), 1, ["CS-004: CS-001 と同じ部品・バリエーション・状態"], [], ()),
    ("状態の語彙: 1", base(CS=specs("CS-004,CMP-001,primary,展開,,,,,Enter,button,Q-001")), 1, ["状態 '展開' は決まった値"], [], ()),
    ("足した状態: 0", base(SET=SETTINGS + "追加の状態,展開、折りたたみ\n", CS=specs("CS-004,CMP-001,primary,展開,color.button.fg,color.button.bg,,,Enter,button,Q-001")), 0, ["違反 0 件"], [], ()),
    ("決まった状態を足す: 1", base(SET=SETTINGS + "追加の状態,ホバー\n"), 1, ["決まった状態（ホバー）は足さない"], [], ()),
    ("パターンの使う部品が無い: 1", base(PAT=csv_of(PAT_HEAD, ["PAT-001,確認,消す前,CMP-001、CMP-009,モーダル,,Q-001"])), 1, ["使う部品: CMP-009 が"], [], ()),
    ("パターンの screen-spec の項目: 1", base(PAT=csv_of(PAT_HEAD, ["PAT-001,確認,消す前,CMP-001,モーダル,ダイアログ,Q-001"])), 1, ["screen-spec の項目 'ダイアログ'"], [], ()),
    ("規則の対象が無い: 1", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,使い方,PAT-009,主は 1 つ,人,Q-001"])), 1, ["対象: PAT-009 は"], [], ()),
    ("規則の区分: 1", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,方針,全体,簡潔に,人,Q-001"])), 1, ["区分 '方針'"], [], ()),
    ("規則の確かめ方の語彙: 1", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,原則,全体,簡潔に,目視,Q-001"])), 1, ["確かめ方 '目視'"], [], ()),
    ("規則のセルの改行: 1", base(RUL=csv_of(RUL_HEAD, RULES + ['RUL-002,文言,全体,"エラーの文言は\n直し方まで書く",人,Q-001'])), 1, ["RUL-002 規則: 改行を含む"], [], ()),
    ("規則のセルの末尾の改行: 1", base(RUL=csv_of(RUL_HEAD, RULES + ['RUL-002,文言,全体,"直し方まで書く\n",人,Q-001'])), 1, ["RUL-002 規則: 改行を含む"], [], ()),
    ("規則の印のあるセルの改行: 1", base(RUL=csv_of(RUL_HEAD, RULES + ['RUL-002,文言,全体,"未定（Q-002）\nあとで",人,Q-001'])), 1, ["RUL-002 規則: 改行を含む"], [], ()),
    ("規則の根拠の改行は見ない: 0", base(RUL=csv_of(RUL_HEAD, RULES + ['RUL-002,文言,全体,簡潔に,人,"Q-001\n"'])), 0, ["違反 0 件"], ["改行を含む"], ()),
    ("規則の対象が区切りだけ: 1", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,文言,、,簡潔に,人,Q-001"])), 1, ["RUL-002 対象: 区切り（、）だけで値が無い"], [], ()),
    # ---- 散文
    ("散文の ID が表に無い: 1", base(**{D + "CMP-009.md": "# CMP-009\n"}), 1, ["CMP-009.md: CMP-009 が"], [], ()),
    ("散文の ID が表に在る: 0", base(**{D + "CMP-001.md": "# ボタン\n\n説明（Q-001）\n"}), 0, ["違反 0 件"], [], ()),
    ("散文の Q&A が無い: 1", base(PRO="# 原則\n\nQ-077 で決めた\n"), 1, ["principles.md:3: Q&A Q-077 が Q&A 表に無い"], [], ()),
    # ---- 設定
    ("設定が無い: 1", base(SET=None), 1, ["settings.csv: 設定が無い"], [], ()),
    ("設定の見出し行: 1", base(SET="項目,値,備考\n名前,acme-ds,\n"), 1, ["settings.csv:1: 見出し行"], [], ()),
    ("設定の知らない項目: 1", base(SET=SETTINGS + "色,青\n"), 1, ["知らない項目 '色'"], [], ()),
    ("設定の項目が 2 行: 1", base(SET=SETTINGS + "表示名,ACME 2\n"), 1, ["項目 表示名 が 2 行ある"], [], ()),
    ("名前の形: 1", base(SET=SETTINGS.replace("acme-ds", "ACME DS")), 1, ["'ACME DS' は英小文字"], [], ()),
    ("表示名が空: 3", base(SET=SETTINGS.replace("表示名,ACME", "表示名,")), 3, ["必須の欄が空: requirements/design/settings.csv 表示名"], [], ()),
    ("名前が無い: 3", base(SET="項目,値\n表示名,ACME\nコントラスト比の基準,4.5\n"), 3, ["必須の欄が空: requirements/design/settings.csv 名前"], [], ()),
    ("基準が範囲の外: 1", base(SET=SETTINGS.replace("4.5", "22")), 1, ["'22' は 1 以上 21 以下の数でない"], [], ()),
    ("基準が数でない: 1", base(SET=SETTINGS.replace("4.5", "AA")), 1, ["'AA' は 1 以上 21 以下の数でない"], [], ()),
    ("モードの名前の形: 1", base(SET=SETTINGS + "モード,ライト、ダーク モード\n"), 1, ["モードの名前に空白"], [], ()),
    ("同じモードが 2 つ: 1", base(SET=SETTINGS + "モード,ライト、ライト\n"), 1, ["同じモードが 2 つある"], [], ()),
    ("設定の未定（Q&A つき）: 3", base(SET=SETTINGS.replace("4.5", "未定（Q-002）")), 3, ["未決定: requirements/design/settings.csv コントラスト比の基準"], ["起票の候補: requirements/design/settings.csv コントラスト比の基準: 未定"], ()),
    # ---- 未決定
    ("セルの未定（Q&A つき）: 3", base(CMP=csv_of(CMP_HEAD, ["CMP-001,Button,ボタン,ボタン,未定（Q-002）,主操作,,Q-001"])), 3, ["未決定: requirements/design/data/components.csv CMP-001 目的"], ["起票の候補: requirements/design/data/components.csv CMP-001 目的"], ()),
    ("セルの未定（Q&A なし）: 3 と候補", base(CMP=csv_of(CMP_HEAD, ["CMP-001,Button,ボタン,ボタン,TBD,主操作,,Q-001"])), 3, ["起票の候補: requirements/design/data/components.csv CMP-001 目的: TBD"], [], ()),
    ("印に添えた Q&A が無い: 1", base(CMP=csv_of(CMP_HEAD, ["CMP-001,Button,ボタン,ボタン,未定（Q-088）,主操作,,Q-001"])), 1, ["Q&A Q-088 が Q&A 表に無い"], [], ()),
    ("印のあるセルは値の決まりに当てない: 3", base(TOK=tokens(replace={"space.2": "space.2,基本,dimension,未定（Q-002）,余白,Q-001"})), 3, ["未決定:"], ["の形でない"], ()),
    ("散文の未定: 3", base(PRO="# 原則\n\n要確認\n"), 3, ["未決定: requirements/design/principles.md:3", "起票の候補: requirements/design/principles.md:3"], [], ()),
    ("違反と未決定: 1 が強い", base(PRO="# 原則\n\n要確認\n", PAT=None), 1, ["表が無い"], [], ()),
    # ---- 起票の候補
    ("コントラスト比が基準を下回る: 候補", base(TOK=tokens("color.gray.400,基本,color,#999999,灰,Q-001"),
                                         CS=specs("CS-004,CMP-001,primary,ホバー,color.gray.400,color.white,,,Enter,button,Q-001")), 0,
     ["起票の候補: requirements/design/data/component-specs.csv CS-004: 文字色 color.gray.400（#999999）と背景色 color.white（#ffffff）のコントラスト比 2.85 が基準 4.5 を下回る"], [], ()),
    ("コントラスト比が基準以上: 候補なし", base(CS=specs("CS-004,CMP-001,primary,ホバー,color.gray.900,color.white,,,Enter,button,Q-001")), 0, ["違反 0 件"], ["コントラスト比"], ()),
    ("モードごとのコントラスト比: 候補", base(SET=DARK, TOK=tokens("color.gray.900@ダーク,基本,color,#eeeeee,暗い時,Q-001"),
                                           CS=specs("CS-004,CMP-001,primary,ホバー,color.gray.900,color.white,,,Enter,button,Q-001")), 0,
     ["CS-004（モード ダーク）: 文字色 color.gray.900（#eeeeee）"], ["CS-004（モード ライト）: 文字色"], ()),
    ("基準が無い: 基準を訊く候補", base(SET="項目,値\n名前,acme-ds\n表示名,ACME\n"), 0, ["起票の候補: requirements/design/settings.csv コントラスト比の基準: 基準が無い"], [], ()),
    ("透過のある色: 警告", base(TOK=tokens("color.shade,基本,color,#00000080,影,Q-001"),
                              CS=specs("CS-004,CMP-001,primary,ホバー,color.shade,color.white,,,Enter,button,Q-001")), 0, ["透過のある色のコントラスト比は計算しない"], [], ()),
    ("フォーカスの行が無い: 候補", base(CS=specs(drop=("CS-002",))), 0, ["起票の候補: requirements/design/data/components.csv CMP-001: 状態 フォーカス の行が"], [], ()),
    ("無効の行が無い: 候補", base(CS=specs(drop=("CS-003",))), 0, ["状態 無効 の行が"], [], ()),
    ("キーボード操作が空: 候補", base(CS=specs(replace={"CS-001": "CS-001,CMP-001,primary,通常,color.button.fg,color.button.bg,,space.2,,button,Q-001"})), 0, ["CS-001 キーボード操作: 空"], [], ()),
    ("読み上げが空: 候補", base(CS=specs(replace={"CS-001": "CS-001,CMP-001,primary,通常,color.button.fg,color.button.bg,,space.2,Enter,,Q-001"})), 0, ["CS-001 読み上げ: 空"], [], ()),
    ("参照されない部品の層のトークン: 候補", base(TOK=tokens("color.card.bg,部品,color,{color.white},カード,Q-001")), 0, ["tokens.csv color.card.bg: 部品の層のトークンを、どの部品の仕様も参照しない"], [], ()),
    ("使われない部品: 候補", base(PAT=csv_of(PAT_HEAD, ["PAT-001,確認,消す前,,モーダル,,Q-001"])), 3, ["components.csv CMP-001: どのパターンも使わない部品"], [], ()),
    ("素の 機械 の規則: 候補", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,使い方,CMP-001,主は 1 つ,機械,Q-001"])), 0, ["RUL-002 確かめ方: 検査の名前が無く検査が見られない"], [], ()),
    ("知らない検査の名前: 候補", base(RUL=csv_of(RUL_HEAD, RULES + ["RUL-002,使い方,CMP-001,主は 1 つ,機械:個数,Q-001"])), 0, ["RUL-002 確かめ方: 検査の名前 '個数'が無く"], [], ()),
    # ---- 版
    ("--upto で前の版の時点: 0", base(**{V2 + "data/patterns.csv": PAT_HEAD + "PAT-002,一覧,探す,CMP-009,送る,,Q-001\n"}), 0, ["違反 0 件"], [], ("--upto", "1")),
    ("v2 の行も重ねて見る: 1", base(**{V2 + "data/patterns.csv": PAT_HEAD + "PAT-002,一覧,探す,CMP-009,送る,,Q-001\n"}), 1, ["PAT-002 使う部品: CMP-009 が"], [], ()),
    ("v2 で部品を消すとパターンの参照が切れる: 1", base(**{"v2/removed.csv": "種類,対象,理由\n部品,CMP-001,使わない\n"}), 1, ["PAT-001 使う部品: CMP-001 が"], ["CS-001 部品ID"], ()),
    ("v2 で名前を変える: 1", base(**{V2 + "settings.csv": SETTINGS.replace("acme-ds", "acme")}), 1, ["v2/requirements/design/settings.csv 名前: v1 の 'acme-ds' から 'acme' に変えた"], [], ()),
    ("重ね合わせが決まりに反する: 1", base(CMP=csv_of(CMP_HEAD, COMPONENTS + COMPONENTS)), 1, ["版の重ね合わせ:"], [], ()),
    # ---- 1 パス目の指摘（CR1-3・CR1-4・CR1-7・CR1-8）
    ("表が無く重ね合わせが壊れている: 0", base(TOK=None, CMP=None, CS=None, PAT=None, RUL=None, SET=None, PRO=None,
                                        QA=QA_HEAD + "Q-001,要求確定,質問,はい,A,理由,未回答,—,確認中,\n"), 0, ["デザインの表が無い"], ["違反"], ()),
    ("版が 1 つも無い: 0", {"README.md": "版はまだ無い\n"}, 0, ["デザインの表が無い"], ["違反"], ()),
    ("未決定のモードに頼るモードの行: 3", base(SET=SETTINGS + "モード,未定（Q-002）\n", TOK=tokens("color.white@ダーク,基本,color,#eeeeee,白,Q-001")), 3,
     ["未決定: requirements/design/settings.csv モード"], ["違反:"], ()),
    ("未決定の追加の状態に頼る状態: 3", base(SET=SETTINGS + "追加の状態,未定（Q-002）\n",
                                         CS=specs("CS-004,CMP-001,primary,展開,color.button.fg,color.button.bg,,,Enter,button,Q-001")), 3,
     ["未決定: requirements/design/settings.csv 追加の状態"], ["違反:"], ()),
    ("基準が形の違反: 基準を訊く候補を出さない", base(SET=SETTINGS.replace("4.5", "22")), 1, ["'22' は 1 以上 21 以下の数でない"], ["基準が無い"], ()),
    ("基準が未決定: 基準を訊く候補を出さない", base(SET=SETTINGS.replace("4.5", "未定（Q-002）")), 3, ["未決定: requirements/design/settings.csv コントラスト比の基準"], ["基準が無い"], ()),
    ("基準が空の値: 基準を訊く候補", base(SET="項目,値\n名前,acme-ds\n表示名,ACME\nコントラスト比の基準,\n"), 0,
     ["起票の候補: requirements/design/settings.csv コントラスト比の基準: 基準が無い"], [], ()),
    ("基準が無いときの件数は行の数（モードで重ねない）", base(SET="項目,値\n名前,acme-ds\n表示名,ACME\nモード,ライト、ダーク\n"), 0,
     ["基準が無い——コントラスト比を計算できる部品の仕様の行が 3 件ある"], [], ()),
    ("改行を含むセルの候補は 1 行", base(CMP=csv_of(CMP_HEAD, ['CMP-001,Button,ボタン,ボタン,"TBD\n会で決める",主操作,,Q-001'])), 3,
     ["起票の候補: requirements/design/data/components.csv CMP-001 目的: TBD ⏎ 会で決める"], [], ()),
    ("消した Q&A を指す: 警告", base(**{"v2/removed.csv": "種類,対象,理由\nQ&A,Q-002,使わない\n",
                                     D + "data/rules.csv": csv_of(RUL_HEAD, RULES + ["RUL-002,原則,全体,簡潔に,人,Q-002"])}), 0, ["removed.csv で消した Q&A Q-002 を指す"], [], ()),
]

def row_of(*cells: str) -> str:
    buffer = io.StringIO()
    csv.writer(buffer, lineterminator="").writerow(cells)
    return buffer.getvalue()


def comp(name: str, kind: str, value) -> str:
    return row_of(name, "基本", kind, value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), "合成", "Q-001")


COMPOSITES = [
    comp("border.default", "border", {"color": "{color.gray.900}", "width": "1px", "style": "solid"}),
    comp("border.dashed", "border", {"color": "#cccccc", "width": "2px", "style": {"dashArray": ["4px", "{space.2}"], "lineCap": "round"}}),
    comp("border.alias", "border", "{border.default}"),
    comp("shadow.one", "shadow", {"color": "#00000033", "offsetX": "0px", "offsetY": "2px", "blur": "4px", "spread": "0px"}),
    comp("shadow.two", "shadow", [{"color": "#00000033", "offsetX": "0px", "offsetY": "2px", "blur": "4px", "spread": "0px", "inset": True}]),
    comp("type.body", "typography", {"fontFamily": "Noto Sans JP", "fontSize": "16px", "fontWeight": "regular", "letterSpacing": "0px", "lineHeight": 1.5}),
    comp("type.head", "typography", {"fontFamily": ["Noto Sans JP", "sans-serif"], "fontSize": "{space.2}", "fontWeight": 700, "letterSpacing": "0px", "lineHeight": 1.2}),
    comp("motion.in", "transition", {"duration": "{motion.fast}", "delay": "0ms", "timingFunction": [0, 0, 0.58, 1]}),
    comp("fade.out", "gradient", [{"color": "#ffffff", "position": 0}, {"color": "{color.gray.900}", "position": 1}]),
    comp("stroke.plain", "strokeStyle", "dashed"),
]
CASES += [
    ("合成の型の正しい例: 0", base(TOK=tokens(*COMPOSITES)), 0, ["違反 0 件"], [], ()),
    ("合成の型が JSON でない: 1", base(TOK=tokens(comp("border.bad", "border", "1px solid {color.gray.900}"))), 1, ["border.bad 値: 種類 border の値は JSON で書く"], [], ()),
    ("合成の型の鍵が足りない: 1", base(TOK=tokens(comp("border.bad", "border", {"color": "#cccccc", "width": "1px"}))), 1, ["足りない: style"], [], ()),
    ("合成の型に知らない鍵: 1", base(TOK=tokens(comp("border.bad", "border", {"color": "#cccccc", "width": "1px", "style": "solid", "radius": "2px"}))), 1, ["知らない: radius"], [], ()),
    ("合成の型の中の値の形: 1", base(TOK=tokens(comp("border.bad", "border", {"color": "#cccccc", "width": "1pt", "style": "solid"}))), 1, ["値.width: \"1pt\" は種類 dimension の形でない"], [], ()),
    ("合成の型の中の別名の行き先が無い: 1", base(TOK=tokens(comp("border.bad", "border", {"color": "{color.nope}", "width": "1px", "style": "solid"}))), 1, ["border.bad 値: 別名の行き先 color.nope が"], [], ()),
    ("合成の型の中の別名の種類が違う: 1", base(TOK=tokens(comp("border.bad", "border", {"color": "{space.2}", "width": "1px", "style": "solid"}))), 1, ["別名の行き先 space.2 の種類 dimension が、そこに要る種類 color と違う"], [], ()),
    ("グループと重なるトークン: 1", base(TOK=tokens("color.blue,基本,color,#0000ff,青,Q-001")), 1, ["tokens.csv color.blue: トークン color.blue.600 のグループの道筋と重なる"], [], ()),
    ("CSS の名前が重なる: 1", base(TOK=tokens("space-2,基本,dimension,9px,余白,Q-001")), 1, ["space-2・space.2 は描画キットの CSS の名前 --space-2 が重なる"], [], ()),
    ("typography の CSS の名前が重なる: 1", base(TOK=tokens(COMPOSITES[5], "type.body-font-size,基本,dimension,9px,大きさ,Q-001")), 1, ["CSS の名前 --type-body-font-size が重なる"], [], ()),
    ("モードの名前に /: 1", base(SET=DARK.replace("ライト、ダーク", "ライト、ダーク/夜")), 1, ["モードの名前に空白・@・{}・.・/・\\ を使わない（ダーク/夜）"], [], ()),
    # ---- #1619 の 1 パス目の関門の指摘（検査が通して生成器が作れない形）
    ("大文字小文字だけ違うモード: 1", base(SET=DARK.replace("ライト、ダーク", "ライト、Dark、dark")), 1, ["大文字小文字・Unicode の正規化だけ違うモードがある"], [], ()),
    ("数の桁が多すぎる: 1", base(TOK=tokens("n.big,基本,number," + "9" * 400 + ",大きい,Q-001")), 1, ["n.big 値:", "は種類 number の形でない"], [], ()),
    ("fontFamily に改行: 1", base(TOK=tokens(row_of("font.nl", "基本", "fontFamily", "Foo\nBar", "改行", "Q-001"))), 1, ["font.nl 値:"], [], ()),
    ("fontFamily が , だけ: 1", base(TOK=tokens(row_of("font.comma", "基本", "fontFamily", ",", "空", "Q-001"))), 1, ["font.comma 値:"], [], ()),
    ("合成の型の JSON の文字列の別名: 1", base(TOK=tokens(COMPOSITES[9], comp("stroke.alias", "strokeStyle", '"{stroke.plain}"'))), 1, ["stroke.alias 値: 別名はセルの全体を {} で包んで書く"], [], ()),
    # ---- #1619 の 2 パス目の関門の指摘
    ("cubicBezier に nan: 1", base(TOK=tokens('ease.nan,基本,cubicBezier,"[0, nan, 0.58, 1]",nan,Q-001')), 1, ["ease.nan 値:"], [], ()),
    ("cubicBezier に inf: 1", base(TOK=tokens('ease.inf,基本,cubicBezier,"[0, inf, 1, 1]",inf,Q-001')), 1, ["ease.inf 値:"], [], ()),
    ("cubicBezier に _: 1", base(TOK=tokens('ease.us,基本,cubicBezier,"[0, 0, 0.5_8, 1]",_,Q-001')), 1, ["ease.us 値:"], [], ()),
    ("cubicBezier に指数の数: 0", base(TOK=tokens('ease.exp,基本,cubicBezier,"[0, 0, 1, 1e-3]",指数,Q-001')), 0, ["違反 0 件"], [], ()),
    ("cubicBezier に指数で inf: 1", base(TOK=tokens('ease.big,基本,cubicBezier,"[0, 0, 1, 1e999]",大きい,Q-001')), 1, ["ease.big 値:"], [], ()),
    ("合成の型の cubicBezier に 1e999: 1", base(TOK=tokens(comp("motion.t", "transition", '{"duration": "1ms", "delay": "0ms", "timingFunction": [0, 1e999, 1, 1]}'))), 1, ["motion.t 値.timingFunction:"], [], ()),
]
CASE_NAMES = [c[0] for c in CASES]
assert len(set(CASE_NAMES)) == len(CASE_NAMES), "試料の名前が重なる"


def clean_env(home: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "PYTHONDONTWRITEBYTECODE")}
    env["HOME"] = str(home)
    env.update(extra or {})
    return env


def stage(tmp: Path, script: str | None = None) -> Path:
    """一時ディレクトリに plugins/design-system と plugins/spec-loop を並べる。`script` を渡せば本体をそれに替える。"""
    plugins = tmp / "plugins"
    shutil.copytree(PLUGIN, plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
    (plugins / "spec-loop").mkdir(parents=True)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
    if script is not None:
        (plugins / "design-system" / "scripts" / TARGET).write_text(script, encoding="utf-8")
    return plugins


def write_canon(root: Path, files: dict[str, str]) -> Path:
    canon = root / "repo" / CANON
    canon.mkdir(parents=True)
    (root / "repo" / "CLAUDE.md").write_text(f"正本のディレクトリ: {CANON}\n", encoding="utf-8")
    for path, text in files.items():
        target = canon / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
    return canon


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def run(plugins: Path, canon: Path, args: tuple = (), env: dict[str, str] | None = None, flags: tuple = ("-I",)) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *flags, str(plugins / "design-system" / "scripts" / TARGET), str(canon), *args],
                          capture_output=True, text=True, env=env, timeout=120)


def run_case(case: tuple, script: str | None = None) -> tuple[bool, str]:
    """(期待どおりか, 説明)。"""
    name, files, code, present, absent, args = case
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp, script)
        canon = write_canon(tmp, files)
        before = snapshot(tmp)
        proc = run(plugins, canon, args, clean_env(tmp))
        after = snapshot(tmp)
        out = proc.stdout + proc.stderr
        problems = []
        if proc.returncode != code:
            problems.append(f"終了コード {proc.returncode}（期待 {code}）")
        problems += [f"出力に {p!r} が無い" for p in present if p not in out]
        problems += [f"出力に {a!r} がある" for a in absent if a in out]
        if before != after:
            changed = sorted(set(before) ^ set(after) | {k for k in before if k in after and before[k] != after[k]})
            problems.append(f"ファイルが変わった: {changed[:5]}")
        for number in re.findall(r"(?<![A-Za-z0-9-])[QD]-(?:[A-Z]+-)?[0-9]{3,}", out):
            if not any(number.encode() in data for data in before.values()):
                problems.append(f"出力の Q&A の番号 {number} が正本に無い（番号を振った）")
        return (not problems), f"{name}: {'; '.join(problems)}\n--- 出力 ---\n{out[-1500:]}" if problems else name


# ---- 終了コードと見つけ方（試料の表の外）

def test_codes() -> list[str]:
    failures = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        plugins = stage(tmp)
        canon = write_canon(tmp, base())
        env = clean_env(tmp)
        checks = [
            ("引数なし: 2", subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET)],
                                          capture_output=True, text=True, env=env).returncode, 2),
            ("ディレクトリが無い: 2", run(plugins, tmp / "none", (), env).returncode, 2),
            ("--upto が 0: 2", run(plugins, canon, ("--upto", "0"), env).returncode, 2),
            ("--spec-loop が spec-loop でない: 4", run(plugins, canon, ("--spec-loop", str(tmp)), env).returncode, 4),
            ("環境変数が spec-loop でない: 4", run(plugins, canon, (), clean_env(tmp, {"DESIGN_SYSTEM_SPEC_LOOP": str(tmp)})).returncode, 4),
            ("--spec-loop で本物の写しを名指す: 0", run(plugins, canon, ("--spec-loop", str(plugins / "spec-loop")), env).returncode, 0),
            ("-OO でも動く: 0", run(plugins, canon, (), env, ("-I", "-OO")).returncode, 0),
        ]
        out = run(plugins, canon, ("--spec-loop", str(tmp)), env)
        if "spec-loop のプラグインの根でない" not in out.stderr:
            failures.append(f"名指しが spec-loop でないときの理由が無い: {out.stderr}")
        for name, got, want in checks:
            if got != want:
                failures.append(f"{name}: {got}")
        # 版の範囲の外
        manifest = plugins / "spec-loop" / ".claude-plugin" / "plugin.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for version, want in (("0.142.9", 4), ("1.0.0", 4), ("0.143.0", 0), ("x", 4)):
            manifest.write_text(json.dumps({**data, "version": version}), encoding="utf-8")
            proc = run(plugins, canon, (), env)
            if proc.returncode != want:
                failures.append(f"spec-loop の版 {version}: {proc.returncode}（期待 {want}）{proc.stderr[-300:]}")
        manifest.write_text(json.dumps(data), encoding="utf-8")
        # UTF-8 で読めない設定
        (canon / SET).write_bytes(b"\xff\xfe\x00bad")
        proc = run(plugins, canon, (), env)
        if proc.returncode != 2:
            failures.append(f"UTF-8 で読めない設定: {proc.returncode}（期待 2）{proc.stdout[-300:]}{proc.stderr[-300:]}")
    # 隣に spec-loop が無い: 4。プラグインのキャッシュの形なら記録から見つける
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        cache = tmp / "config" / "plugins" / "cache" / "market"
        shutil.copytree(PLUGIN, cache / "design-system" / "0.2.0", ignore=shutil.ignore_patterns("__pycache__"))
        canon = write_canon(tmp, base())
        script = cache / "design-system" / "0.2.0" / "scripts" / TARGET
        proc = subprocess.run([sys.executable, "-I", str(script), str(canon)], capture_output=True, text=True,
                              env=clean_env(tmp, {"CLAUDE_CONFIG_DIR": str(tmp / "config")}))
        if proc.returncode != 4 or "spec-loop が見つからない" not in proc.stderr:
            failures.append(f"spec-loop が無い: {proc.returncode}（期待 4）{proc.stderr[-300:]}")
        installed = tmp / "elsewhere" / "spec-loop"
        installed.mkdir(parents=True)
        for part in (".claude-plugin", "scripts"):
            shutil.copytree(SPEC_LOOP / part, installed / part, ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / "config" / "plugins" / "installed_plugins.json").write_text(json.dumps(
            {"plugins": {"spec-loop@market": [{"scope": "user", "installPath": str(installed)}]}}), encoding="utf-8")
        proc = subprocess.run([sys.executable, "-I", str(script), str(canon)], capture_output=True, text=True,
                              env=clean_env(tmp, {"CLAUDE_CONFIG_DIR": str(tmp / "config")}))
        if proc.returncode != 0 or str(installed) not in proc.stdout:
            failures.append(f"キャッシュの記録の spec-loop: {proc.returncode}（期待 0）{proc.stdout[-300:]}{proc.stderr[-300:]}")
    return failures


# ---- 写しと原本

def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def section(text: str, heading: str) -> str:
    at = text.index(heading)
    rest = text[at + len(heading):]
    end = re.search(r"\n#{2,3} ", rest)
    return rest[:end.start()] if end else rest


def first_cells(block: str) -> list[str]:
    """表の行の 1 列目の `…` を順に（見出し・区切りの行は除く）。"""
    names = []
    started = False
    for line in block.splitlines():
        if started and not line.startswith("|"):
            break  # 最初の表だけ
        started = started or line.startswith("|")
        if not line.startswith("| `"):
            continue
        cell = line.split("|")[1]
        names += re.findall(r"`([^`]+)`", cell)
    return names


def backticked_after(block: str, label: str) -> list[str]:
    line = next(l for l in block.splitlines() if l.startswith(label))
    return re.findall(r"`([^`]+)`", line.split(label, 1)[1].split("（")[0])


def compare_refs(tree: str, review: str, spec_loop_md: str, mod) -> list[str]:
    problems = []
    headings = {mod.TOKENS: "### トークン（`tokens.csv`）", mod.COMPONENTS: "### 部品（`components.csv`）", mod.SPECS: "### 部品の仕様（`component-specs.csv`）",
                mod.PATTERNS: "### パターン（`patterns.csv`）", mod.RULES: "### 規則（`rules.csv`）"}
    for path, heading in headings.items():
        block = section(tree, heading)
        if first_cells(block) != mod.COLUMNS[path]:
            problems.append(f"{path} の列: 原本 {first_cells(block)} と本体 {mod.COLUMNS[path]}")
        empty_line = next((l for l in block.splitlines() if l.startswith("空でよい列: ")), None)
        empty = set() if empty_line is None or empty_line.startswith("空でよい列: なし") else set(re.findall(r"`([^`]+)`", re.sub(r"（[^）]*）", "", empty_line)))
        if empty != mod.MAY_BE_EMPTY[path]:
            problems.append(f"{path} の空でよい列: 原本 {sorted(empty)} と本体 {sorted(mod.MAY_BE_EMPTY[path])}")
    settings = section(tree, "## 設定（`requirements/design/settings.csv`）")
    if tuple(first_cells(settings)) != mod.SETTINGS_KEYS:
        problems.append(f"設定の項目: 原本 {first_cells(settings)} と本体 {mod.SETTINGS_KEYS}")
    tok = section(tree, "### トークン（`tokens.csv`）")
    layer = next(l for l in tok.splitlines() if l.startswith("| `層` |"))
    if tuple(re.findall(r"`([^`]+)`", layer.split("|")[2].split("のどれか")[0])) != mod.LAYERS:
        problems.append("層の語彙が原本と違う")
    kinds = next(l for l in tok.splitlines() if l.startswith("| `種類` |")).split("|")[2]
    simple = tuple(re.findall(r"`([^`]+)`", kinds.split("単純な型")[1].split("と、")[0]))
    composite = tuple(re.findall(r"`([^`]+)`", kinds.split("合成の型")[1]))
    if simple != mod.SIMPLE_TYPES or composite != mod.COMPOSITE_TYPES:
        problems.append(f"種類が原本と違う: {simple} {composite}")
    shapes = [r.split("|")[1].strip().strip("`") for r in tok.splitlines() if re.match(r"\| `[a-zA-Z]+` \| ", r) and "|" in r and r.split("|")[1].strip().strip("`") in mod.TYPES]
    if sorted(shapes) != sorted(mod.SIMPLE_TYPES):
        problems.append(f"値の形の表の種類: {shapes}")
    spec = section(tree, "### 部品の仕様（`component-specs.csv`）")
    state = next(l for l in spec.splitlines() if l.startswith("| `状態` |")).split("|")[2].split("のどれか")[0]
    if tuple(re.findall(r"`([^`]+)`", state)) != mod.STATES:
        problems.append("状態の語彙が原本と違う")
    rules = section(tree, "### 規則（`rules.csv`）")
    kind = next(l for l in rules.splitlines() if l.startswith("| `区分` |")).split("|")[2].split("のどれか")[0]
    if tuple(re.findall(r"`([^`]+)`", kind)) != mod.RULE_KINDS:
        problems.append("区分の語彙が原本と違う")
    how = next(l for l in rules.splitlines() if l.startswith("| `確かめ方` |")).split("|")[2]
    found = tuple(dict.fromkeys(w.split(":")[0] for w in re.findall(r"`(機械:<検査の名前>|判定役|人)`", how)))
    if found != mod.HOW:
        problems.append(f"確かめ方の語彙: {found}")
    for path, heading in headings.items():
        if path == mod.TOKENS:
            continue
        prefix = re.search(r"鍵。`([A-Z]+-)` と数字", section(tree, heading))
        if not prefix or prefix.group(1) != mod.ID_PREFIXES[path]:
            problems.append(f"{path} の鍵の頭: 原本 {prefix.group(1) if prefix else None} と本体 {mod.ID_PREFIXES[path]}")
    digits = re.search(r"\*\*([0-9]+) 桁以上の数字\*\*", tree)
    if not digits or int(digits.group(1)) != mod.ID_DIGITS:
        problems.append(f"鍵の数字の桁: 原本 {digits.group(1) if digits else None} と本体 {mod.ID_DIGITS}")
    contrast_row = next((l for l in settings.splitlines() if l.startswith("| `コントラスト比の基準` |")), "")
    bounds = re.search(r"([0-9.]+) 以上 ([0-9.]+) 以下の数", contrast_row)
    if not bounds or (float(bounds.group(1)), float(bounds.group(2))) != mod.CONTRAST_RANGE:
        problems.append(f"コントラスト比の基準の範囲が原本と違う: {bounds.groups() if bounds else None}")
    mode_row = next((l for l in settings.splitlines() if l.startswith("| `モード` |")), "")
    forbidden = re.search(r"名前に(.+?)を使わない", mode_row)
    chars = ("".join(re.findall(r"`([^`]+)`", forbidden.group(1))) + (" " if "空白" in forbidden.group(1) else "")) if forbidden else ""
    if not chars or any(mod.MODE_NAME.fullmatch(f"a{c}b") for c in chars):
        problems.append(f"モードの名前の禁止の文字（原本 {chars}）を本体の MODE_NAME が拒まない")
    composite = section(tree, "### 合成の型")
    for kind in mod.COMPOSITE_KEYS:
        row = next((l for l in composite.splitlines() if l.startswith(f"| `{kind}` |")), "")
        keys = dict(re.findall(r"`([A-Za-z]+)`: ([A-Za-z]+)", row))
        optional = {k: v for k, v in keys.items() if k in mod.COMPOSITE_OPTIONAL.get(kind, {})}
        if {k: v for k, v in keys.items() if k not in optional} != mod.COMPOSITE_KEYS[kind]:
            problems.append(f"合成の型 {kind} の鍵: 原本 {keys} と本体 {mod.COMPOSITE_KEYS[kind]}")
    stroke = next((l for l in composite.splitlines() if l.startswith("| `strokeStyle` |")), "")
    if tuple(re.findall(r"`([a-z]+)`", stroke.split("のどれか")[0])) != mod.STROKE_STYLES:
        problems.append("strokeStyle の文字列が原本と違う")
    checks = section(review, "**検査の名前**")
    if tuple(first_cells(checks)) != mod.MACHINE_CHECKS:
        problems.append(f"検査の名前: 原本 {first_cells(checks)} と本体 {mod.MACHINE_CHECKS}")
    row = re.search(r"\| `([0-9.]+)` \| `([0-9.]+)` \|", section(spec_loop_md, "## 対応する spec-loop の版"))
    if not row or (tuple(map(int, row.group(1).split("."))), tuple(map(int, row.group(2).split(".")))) != (mod.SPEC_LOOP_MIN, mod.SPEC_LOOP_BELOW):
        problems.append("spec-loop の版の範囲が原本と違う")
    if f"環境変数 `{mod.SPEC_LOOP_ENV}`" not in section(spec_loop_md, "## spec-loop の見つけ方"):
        problems.append("spec-loop の見つけ方の環境変数が原本と違う")
    return problems


def test_copies() -> list[str]:
    failures = []
    mod = load(PLUGIN / "scripts" / TARGET, "check_design_system_t")
    tree = (REFS / "tree.md").read_text(encoding="utf-8")
    review = (REFS / "review.md").read_text(encoding="utf-8")
    spec_loop_md = (REFS / "spec-loop.md").read_text(encoding="utf-8")
    failures += compare_refs(tree, review, spec_loop_md, mod)
    # 崩すと落ちる（陽性対照）
    for broken, label in ((tree.replace("| `説明` | 何に使うか |", "| `備考` | 何に使うか |"), "列"),
                          (tree.replace("`押下`・", ""), "状態"),
                          (tree.replace("空でよい列: `screen-spec の項目`。", "空でよい列: なし。"), "空でよい列"),
                          (tree.replace("鍵。`PAT-` と数字", "鍵。`PTN-` と数字"), "鍵の頭"),
                          (tree.replace("**3 桁以上の数字**", "**4 桁以上の数字**"), "鍵の桁"),
                          (tree.replace("（1 以上 21 以下の数。", "（1 以上 20 以下の数。"), "基準の範囲"),
                          (tree.replace("名前に空白・`@`・`{}`・`.`・`/`・`\\`・制御文字を使わない", "名前に空白・`@`・`{}`・`.`・`/`・`\\`・`#`・制御文字を使わない"), "モードの名前"),
                          (tree.replace("| `border` | 物。`color`: color・`width`: dimension・`style`: strokeStyle |", "| `border` | 物。`color`: color・`width`: dimension |"), "合成の型の鍵")):
        if broken == tree or not compare_refs(broken, review, spec_loop_md, mod):
            failures.append(f"原本の{label}を崩しても突き合わせが落ちない")
    if not compare_refs(tree, review.replace("| `読み上げ` | 部品の仕様の", "| `音声` | 部品の仕様の"), spec_loop_md, mod):
        failures.append("検査の名前を崩しても突き合わせが落ちない")
    # screen-spec の写し
    screens = load(SCREEN_SPEC / "scripts" / "check-screens.py", "check_screens_t")
    if mod.ITEM_KINDS != screens.ITEM_KINDS:
        failures.append(f"項目の種類の写し {mod.ITEM_KINDS} が screen-spec の {screens.ITEM_KINDS} と違う")
    if set(mod.SCREEN_SPEC_ITEMS) != set(screens.PROFILES["web-spa"]["deciders"]):
        failures.append("screen-spec の項目の写しが web-spa の「誰が決めるか」と違う")
    # spec-loop の登録
    versions = load(SPEC_LOOP / "scripts" / "merge-versions.py", "merge_versions_t")
    registered = {path: key for path, (_, key, _) in versions.DESIGN_TABLES.items()}
    if registered != {path: mod.KEY_COLUMNS[path] for path in mod.TABLES}:
        failures.append(f"表の置き場所と鍵が spec-loop の DESIGN_TABLES と違う: {registered}")
    if [p for p in mod.TABLES if not p.startswith(versions.DESIGN_DATA)]:
        failures.append("表の置き場所が spec-loop の DESIGN_DATA の下でない")
    return failures


# ---- コントラスト比の性質（A13）

def test_contrast_A13(mod, seed: int | None = None) -> list[str]:
    seed = random.randrange(1 << 30) if seed is None else seed
    rng = random.Random(seed)
    failures = []
    edge = [(0, 0, 0), (255, 255, 255), (255, 0, 0), (0, 255, 0), (0, 0, 255), (128, 128, 128)]
    pairs = [(rng.choice(edge), rng.choice(edge)) for _ in range(200)]
    pairs += [(tuple(rng.randrange(256) for _ in range(3)), tuple(rng.randrange(256) for _ in range(3))) for _ in range(1800)]
    for a, b in pairs:
        ab, ba = mod.contrast(a, b), mod.contrast(b, a)
        if abs(ab - ba) > 1e-12:
            failures.append(f"対称でない（seed {seed}）: {a} {b} → {ab} {ba}")
            break
        if not (1 - 1e-12 <= ab <= 21 + 1e-9):
            failures.append(f"1 以上 21 以下でない（seed {seed}）: {a} {b} → {ab}")
            break
        if abs(mod.contrast(a, a) - 1) > 1e-12:
            failures.append(f"同じ色が 1 でない（seed {seed}）: {a}")
            break
    if abs(mod.contrast((0, 0, 0), (255, 255, 255)) - 21) > 1e-9:
        failures.append(f"黒と白が 21 でない: {mod.contrast((0, 0, 0), (255, 255, 255))}")
    levels = sorted(rng.sample(range(256), 40))
    ratios = [mod.contrast((g, g, g), (255, 255, 255)) for g in levels]
    if any(x < y for x, y in zip(ratios, ratios[1:])):
        failures.append(f"灰色が白から離れるほど比が上がらない（seed {seed}）")
    # 16 進の読み方: 3 桁と 6 桁が同じ色
    for _ in range(200):
        digits = "".join(rng.choice("0123456789abcdefABCDEF") for _ in range(3))
        if mod.hex_rgba("#" + digits) != mod.hex_rgba("#" + "".join(c * 2 for c in digits)):
            failures.append(f"#{digits} の 3 桁と 6 桁が違う色（seed {seed}）")
            break
    print(f"  コントラスト比の性質: seed {seed}・{len(pairs)} 組")
    return failures


# ---- 変異

MUTATIONS = [
    ("違反が無ければ 3 を返さない", "        return 3 if self.undecided or self.empty else 0", "        return 0", ["セルの未定（Q&A つき）: 3"]),
    ("違反を 1 にしない", "        if self.violations:\n            return 1\n", "        if False:\n            return 1\n", ["表が 1 つ無い: 1", "違反と未決定: 1 が強い"]),
    ("印のあるセルを見ない", "            if self.marked(where, value):\n                self.references(where, value)  # 印に添えた",
     "            if False:\n                self.references(where, value)  # 印に添えた", ["セルの未定（Q&A なし）: 3 と候補"]),
    ("必須の欄の空を数えない", "            if not decided[name] and name not in MAY_BE_EMPTY[path]:", "            if False:", ["必須の欄が空: 3"]),
    ("表が揃うことを見ない", "            if path not in whole.headers:\n                self.report.violations.append(f\"{path}: 表が無い",
     "            if False:\n                self.report.violations.append(f\"{path}: 表が無い", ["表が 1 つ無い: 1"]),
    ("別名の行き先を見ない", "        if target not in raw:", "        if False:", ["別名の行き先が無い: 1"]),
    ("循環を見ない", "                if name is not None and name in seen:", "                if False:", ["別名が循環: 1", "モードの循環: 1"]),
    ("別名の先の種類を見ない", "        if kind and other and kind != other:", "        if False:", ["別名の先と種類が違う: 1"]),
    ("値の形を見ない", "        if not simple_ok(kind, value):\n            self.report.violations.append(f\"{where} 値:", "        if False:\n            self.report.violations.append(f\"{where} 値:", ["色の形: 1", "寸法の単位: 1"]),
    # ---- 合成の型と生成物に書けない名前（#1619）
    ("合成の型を JSON として読まない", "            elif cells.get(\"種類\") in COMPOSITE_TYPES:\n                self.check_composite(", "            elif False:\n                self.check_composite(", ["合成の型が JSON でない: 1", "合成の型の鍵が足りない: 1"]),
    ("合成の型の JSON を別名と読む", "    if kind in COMPOSITE_TYPES:\n        try:", "    if False:\n        try:", ["合成の型の正しい例: 0"]),
    ("合成の型の鍵を見ない", "    if missing or extra:", "    if False:", ["合成の型の鍵が足りない: 1", "合成の型に知らない鍵: 1"]),
    ("合成の型の中の値の形を見ない", "    if not ok:\n        problems.append(f\"{where}: {json.dumps(value", "    if False:\n        problems.append(f\"{where}: {json.dumps(value", ["合成の型の中の値の形: 1"]),
    ("合成の型の中の別名の行き先を見ない", "            elif target not in raw:\n                self.report.violations.append(f\"{where} 値: 別名の行き先 {target} が {TOKENS} に無い\")\n            else:\n                other",
     "            elif False:\n                self.report.violations.append(f\"{where} 値: 別名の行き先 {target} が {TOKENS} に無い\")\n            else:\n                other", ["合成の型の中の別名の行き先が無い: 1"]),
    ("合成の型の中の別名の種類を見ない", "                if other and other != sub:", "                if False:", ["合成の型の中の別名の種類が違う: 1"]),
    ("グループと重なるトークンを通す", "                if prefix in known:", "                if False:", ["グループと重なるトークン: 1"]),
    ("CSS の名前の重なりを通す", "            if len(same) > 1:", "            if False:", ["CSS の名前が重なる: 1", "typography の CSS の名前が重なる: 1"]),
    ("大文字小文字だけ違うモードを通す", "        elif len({unicodedata.normalize(\"NFC\", m).casefold() for m in modes}) != len(modes):", "        elif False:", ["大文字小文字だけ違うモード: 1"]),
    ("有限の数かを見ない", "        return math.isfinite(float(re.sub(", "        return True or math.isfinite(float(re.sub(", ["数の桁が多すぎる: 1"]),
    ("fontFamily の名前を読まない", "        return families_ok(value)\n    return True", "        return bool(value.strip())\n    return True", ["fontFamily に改行: 1", "fontFamily が , だけ: 1"]),
    ("合成の型の JSON の文字列の別名を通す", "        if isinstance(data, str) and ALIAS.fullmatch(data):\n            self.report.violations.append(", "        if False:\n            self.report.violations.append(", ["合成の型の JSON の文字列の別名: 1"]),
    ("cubicBezier のセルの数の形を見ない", "        if not parts or not all(re.fullmatch(BEZIER_NUMBER, p) for p in parts):", "        if not parts:", ["cubicBezier に nan: 1", "cubicBezier に _: 1"]),
    ("cubicBezier のセルに指数を書かせない", "BEZIER_NUMBER = NUMBER + r\"(?:[eE][+-]?[0-9]+)?\"", "BEZIER_NUMBER = NUMBER", ["cubicBezier に指数の数: 0"]),
    ("cubicBezier の y が有限かを見ない", "    return (isinstance(numbers, list) and len(numbers) == 4 and all(is_number(n) for n in numbers)",
     "    return (isinstance(numbers, list) and len(numbers) == 4 and all(isinstance(n, (int, float)) for n in numbers)", ["cubicBezier に inf: 1", "合成の型の cubicBezier に 1e999: 1"]),
    ("typography の項目の名前を数えない", "                for prop in TYPOGRAPHY_CSS:\n                    by_css", "                for prop in ():\n                    by_css", ["typography の CSS の名前が重なる: 1"]),
    ("既定のモードの行を通す", "                if mode not in modes[1:] and not settings[\"modes_open\"]:", "                if mode not in modes and not settings[\"modes_open\"]:", ["既定のモードの行: 1"]),
    ("未決定のモードでもモードの行を当てる", "                if mode not in modes[1:] and not settings[\"modes_open\"]:", "                if mode not in modes[1:]:", ["未決定のモードに頼るモードの行: 3"]),
    ("未決定の追加の状態でも状態を当てる", "            if not (open_states and cells.get(\"状態\") not in STATES):", "            if True:", ["未決定の追加の状態に頼る状態: 3"]),
    ("表が在るかを重ね合わせの前に見ない", "        if not self.placed():\n            print(", "        if False:\n            print(", ["表が無く重ね合わせが壊れている: 0", "版が 1 つも無い: 0"]),
    ("出力の行の改行を残す", "        return [LINE_BREAK.sub(\" ⏎ \", line) for line in out]", "        return out", ["改行を含むセルの候補は 1 行"]),
    ("モードの行の元を見ない", "                if base not in raw:", "                if False:", ["モードの行の元が無い: 1"]),
    ("根拠の形を見ない", "            if self.qa_shape.fullmatch(part):", "            if True:", ["根拠が Q&A でも規則ID でもない: 1"]),
    ("規則の根拠に規則ID を通す", "            elif path != RULES and re.fullmatch(", "            elif re.fullmatch(", ["規則の根拠に規則ID: 1"]),
    ("Q&A 表に在るかを見ない", "        if row is None:\n            if number in self.removed:", "        if False:\n            if number in self.removed:", ["根拠の Q&A が無い: 1"]),
    ("仕様の部品ID を見ない", "            if component and component not in components:", "            if False:", ["仕様の部品ID が無い: 1"]),
    ("背景色の種類を見ない", "                elif column in COLOR_COLUMNS and tokens[name].get(\"種類\")", "                elif False and tokens[name].get(\"種類\")", ["仕様の背景色が色でない: 1"]),
    ("同じ部品・状態を通す", "                if triple in seen:", "                if False:", ["同じ部品・バリエーション・状態: 1"]),
    ("フォーカス・無効の行を求めない", "            for state in REQUIRED_STATES:", "            for state in ():", ["フォーカスの行が無い: 候補", "無効の行が無い: 候補"]),
    ("コントラスト比の向きを逆に", "                if threshold is not None and ratio < threshold:", "                if threshold is not None and ratio > threshold:",
     ["コントラスト比が基準を下回る: 候補", "コントラスト比が基準以上: 候補なし"]),
    ("既定でないモードのコントラスト比を見ない", "            for mode in [None] + modes[1:]:\n                shown", "            for mode in [None]:\n                shown", ["モードごとのコントラスト比: 候補"]),
    ("相対輝度の足しすぎ", "    return (hi + 0.05) / (lo + 0.05)", "    return (hi + 0.05) / (lo + 0.5)", ["コントラスト比が基準以上: 候補なし"]),
    ("基準が無いときに訊かない", "        if not settings[\"contrast_given\"] and computed:", "        if False:", ["基準が無い: 基準を訊く候補"]),
    ("基準を書いても訊く", "        if not settings[\"contrast_given\"] and computed:", "        if computed and settings[\"contrast\"] is None:", ["基準が形の違反: 基準を訊く候補を出さない", "基準が未決定: 基準を訊く候補を出さない"]),
    ("空の基準を書いたと読む", "CONTRAST_KEY in values and (CONTRAST_KEY not in decided or bool(decided[CONTRAST_KEY]))", "CONTRAST_KEY in values", ["基準が空の値: 基準を訊く候補"]),
    ("件数をモードで重ねる", "                computed.add(key)", "                computed.add(f\"{key}{mode}\")", ["基準が無いときの件数は行の数（モードで重ねない）"]),
    ("機械の規則を全部通す", "                if check.strip() not in MACHINE_CHECKS:", "                if False:", ["素の 機械 の規則: 候補", "知らない検査の名前: 候補"]),
    ("規則の対象を見ない", "                if target != WHOLE and target not in components and target not in patterns:", "                if False:", ["規則の対象が無い: 1"]),
    ("規則のセルの改行を通す", "                if LINE_BREAK.search(value):\n                    self.report.violations.append(f\"{where} {column}: 改行を含む", "                if False:\n                    self.report.violations.append(f\"{where} {column}: 改行を含む", ["規則のセルの改行: 1"]),
    ("規則のセルの改行を strip した値で見る", "                value = raw.get(key, {}).get(column) or \"\"", "                value = cells.get(column) or \"\"", ["規則のセルの末尾の改行: 1", "規則の印のあるセルの改行: 1"]),
    ("規則の索引に出ない列の改行も見る", "            for column in RULE_INDEX_COLUMNS:", "            for column in COLUMNS[RULES]:", ["規則の根拠の改行は見ない: 0"]),
    ("規則の対象の区切りだけを通す", "            if cells.get(\"対象\") and not split(cells.get(\"対象\")):", "            if False:", ["規則の対象が区切りだけ: 1"]),
    ("パターンの使う部品を見ない", "                if component not in components:\n                    self.report.violations.append(f\"{where} 使う部品:",
     "                if False:\n                    self.report.violations.append(f\"{where} 使う部品:", ["パターンの使う部品が無い: 1"]),
    ("散文の ID を見ない", "            if PROSE_ID.fullmatch(stem) and stem not in known:", "            if False:", ["散文の ID が表に無い: 1"]),
    ("設定の知らない項目を通す", "            if item not in SETTINGS_KEYS:", "            if False:", ["設定の知らない項目: 1"]),
    ("名前の変更を見ない", "            elif name != first[1]:", "            elif False:", ["v2 で名前を変える: 1"]),
    ("--upto を渡さない", "            problems, versions, whole, _ = self.versions.merge(self.docs, self.upto)",
     "            problems, versions, whole, _ = self.versions.merge(self.docs, None)", ["--upto で前の版の時点: 0"]),
    ("重ね合わせの問題を見ない", "        if problems:\n            for problem in problems:", "        if False:\n            for problem in problems:", ["重ね合わせが決まりに反する: 1"]),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True", "sys.dont_write_bytecode = False", ["正しい例: 0"]),
]
PROPERTY_MUTATIONS = [
    ("大小を並べない", "    hi, lo = max(la, lb), min(la, lb)", "    hi, lo = la, lb"),
    ("輝度の重みを入れ替える", "    return 0.2126 * r + 0.7152 * g + 0.0722 * b", "    return 0.2126 * r + 0.7152 * g + 0.2722 * b"),
    ("3 桁を広げない", "        digits = \"\".join(c * 2 for c in digits)", "        digits = digits + digits"),
]


def test_mutations() -> list[str]:
    failures = []
    source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
    by_name = {c[0]: c for c in CASES}
    for label, old, new, names in MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        mutated = source.replace(old, new)
        if not any(not run_case(by_name[n], mutated)[0] for n in names):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    for label, old, new in PROPERTY_MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / TARGET
            path.write_text(source.replace(old, new), encoding="utf-8")
            if not test_contrast_A13(load(path, "mutated_contrast")):
                failures.append(f"変異 {label}: コントラスト比の性質のテストが落ちない")
    print(f"  変異: {len(MUTATIONS) + len(PROPERTY_MUTATIONS)} 本")
    return failures


def main() -> int:
    failures = []
    for case in CASES:
        ok, message = run_case(case)
        if not ok:
            failures.append(message)
    print(f"  試料: {len(CASES)} 件")
    failures += test_codes()
    failures += test_copies()
    failures += test_contrast_A13(load(PLUGIN / "scripts" / TARGET, "check_design_system_p"))
    failures += test_mutations()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: check-design-system.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
