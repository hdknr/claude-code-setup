#!/usr/bin/env python3
"""`build-mock.py`（screen-spec の UI モックの生成器。#1095）の回帰テスト。

    python3 scripts/test-build-mock.py              # CI で回す部分（文字列の突き合わせ・印・止まること）
    python3 scripts/test-build-mock.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開いて踏む）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/`）。`check-screens.py` と spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/screen-spec/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べて走らせる。
正本は一時ディレクトリの git のリポジトリ（`docs/v1/`・`docs/v2/` と、版の外の `screen-spec/renderers/`）に置く。

**CI で回す部分**（引数なし）が見るもの:

1. **#1095 の受入基準のうち、文字列と印で決まるもの**——生成したモックから埋め込んだ表（JSON）を取り出して表と突き合わせる（画面名・ボタン名）・
   外を指す読み込みが無い・版と表の出どころと生成器の版と描き方のファイルのコミットが出る・描き方のファイルを版の中に置くと止まる・
   `D-` の番号も許可の外の列（パス）も出ない（パスの列は、本体の列を足した写しで作る——表の形にまだパスの列が無いので）。
2. **ほかの決まり**——`--upto`・止まる形（表が揃わない・見出し行・重ね合わせ・引数・spec-loop の版）・書くのは出力の 1 ファイルだけ・同じ入力から同じバイト・
   描き方のファイルの埋め込み（`</script` を閉じない・表に無い画面は警告）・散文の節へのリンク。
3. **本体の定数が `plugins/screen-spec/references/mock.md` の原本と一致する**（崩すと落ちることも見る）。
4. **#1096 の受入基準のうち、埋め込みと出力で決まるもの**——前の版からの差分の印と根拠（`--upto 1` と `--upto 2` が別のモック）・基準の時点（タグ・SHA・
   その時点に v2 が無い）からの差分の印と根拠・消したものと理由・レビュー会の進め方（「質問 → 画面」の逆引き）・未回答の注記（推奨なしを含む）・
   未反映の警告（共有と内部の層。反映済みにした陰性対照）を、テストが独立に重ねた表と突き合わせる。`--since` の止まる形（解決できない・git の外・値が無い）。
5. **デザインの表（spec-loop の行の単位で重ねる表の一覧に載る `requirements/design/data/`。#1617）がある正本でも作れ、画面の表だけを埋め込み・印に使う**
   （前の版からと基準の時点からの両方）。**古い生成器（spec-loop の `ROW_TABLES` の全部を画面の表として回す 0.13.0 以前の形）と今の spec-loop を組んでも作れる**
   ——`ROW_TABLES` は画面の表の 3 つだけで、デザインの表は `ALL_ROW_TABLES` にだけ載る（陽性対照: spec-loop の写しの `ROW_TABLES` にデザインの表を混ぜると、表の無い v2 の正本でも止まる）。

**手元で回す部分**（`--browser`）は、ヘッドレスの Chrome（`SCREEN_SPEC_CHROME`、無ければ macOS の既定の場所か `PATH` の `google-chrome`・`chromium`）と
`node`（組み込みの WebSocket で DevTools のプロトコルを話す。依存は足さない）で、生成したモックを `file://` で開き、ネットワークを切って次を踏む:
遷移の表から作った手順（遷移元を `#screen=` で開き、きっかけを押し、条件で分かれるなら選び、行き先と履歴を見る）・全画面を `#screen=` で開く
（`dialog` は重ね、`tab` は親の中で選ばれる）・描かれた画面名とボタン名が表の中にある・説明の欄に `D-` が無い・遷移の無いボタンと表に無い遷移と表に無い画面の文言・
カーソルを当てたときの遷移の説明・描き方の差し替え・`file:` のほかの要求が 0 件。#1096 の分は、レビュー会の進め方の各質問を選んでその画面に飛ぶこと・
画面の見出しと項目と遷移の差分の印（変わっていない画面に無いこと）・未回答の注記・消したものを選ぶと理由が出ること・未反映の行が説明の欄に出ること（試料は前の版からと
基準の時点からの差分を両方持つ正本）。道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。
Chrome も一時のプロファイルで起こす。

**変異テストを含む**（CI で回す部分）。本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "screen-spec"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
TARGET = "build-mock.py"
REFS = PLUGIN / "references"

DATA = "requirements/screens/data/"
S_HEAD = "画面ID,画面名,種別,親画面,主たる利用者,ステータス,参考資料,目的と背景,できること,機能,帳票,仕様書,根拠\n"
I_HEAD = "番号,画面ID,まとまり,並び順,項目名,種類,中身,例,必須,入力チェック,エラーメッセージ,並び替え,絞り込み,根拠\n"
T_HEAD = "番号,遷移元,きっかけ,操作,条件,遷移先,結果,根拠\n"
QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"

V1_SCREENS = S_HEAD + (
    "S-001,受注一覧,top,,担当者,記入中,,受注を探す,一覧と絞り込み,F-001,,order-list.md,Q-R-001\n"
    "S-002,受注登録,form,,担当者,記入中,,受注を入れる,入力,F-002,,order-new.md,F-002\n"
    "S-003,受注の詳細,detail,,担当者,記入中,,詳しく見る,詳細を見る,F-001,,order-detail.md,F-001、D-S-001\n"
    "S-004,登録の確認,dialog,S-002,担当者,記入中,,確かめる,内容を確かめる,F-002,,order-confirm.md,F-002\n"
    "S-005,明細,tab,S-003,担当者,記入中,,明細を見る,明細の一覧,F-001,,order-lines.md,F-001\n"
    "S-006,履歴,tab,S-003,担当者,記入中,,履歴を見る,変更の履歴,F-001,,order-history.md,F-001\n"
    "S-007,履歴の補足,tab,S-006,担当者,記入中,,補足を見る,補足,F-001,,order-note.md,F-001\n")
V1_ITEMS = I_HEAD + (
    "I-010,S-001,一覧,1,受注の一覧,一覧,受注の並び,,,,,,,Q-R-001\n"
    "I-011,S-001,受注の一覧,2,受注日,一覧の列,受注した日,2026/11/16,,,,はい,はい,Q-R-001\n"
    "I-012,S-001,受注の一覧,3,顧客名,一覧の列,顧客の名前,山田商店,,,,いいえ,いいえ,Q-R-001\n"
    "I-013,S-001,操作,4,新規,ボタン,,,,,,,,F-002\n"
    "I-020,S-002,入力,1,顧客名,入力,顧客の名前,山田,はい,30 文字まで,30 文字までで入れてください,,,F-002、Q-R-005\n"
    "I-021,S-002,操作,2,保存,ボタン,,,,,,,,F-002\n"
    "I-030,S-003,概要,1,受注番号,表示,受注の番号,A-0001,,,,,,F-001、D-S-001\n"
    "I-031,S-003,操作,2,戻る,ボタン,,,,,,,,F-001\n"
    "I-040,S-004,操作,1,閉じる,ボタン,,,,,,,,F-002\n"
    "I-050,S-005,操作,1,履歴へ,ボタン,,,,,,,,F-001\n"
    "I-060,S-006,操作,1,印刷,ボタン,,,,,,,,F-001、Q-R-004\n"
    "I-070,S-007,操作,1,詳細へ,ボタン,,,,,,,,F-001、D-S-002\n"
    "I-015,S-001,一覧,6,空の一覧,一覧,,,,,,,,F-001\n"   # 列の無い一覧（押せる行を持つこと）
    "I-032,S-003,概要,3,中身の無い表示,表示,,,,,,,,F-001\n")   # 例も中身も空（押せる大きさを持つこと）
V1_TRANSITIONS = T_HEAD + (
    "T-001,S-001,I-013,受注の登録,,S-002,,F-002\n"
    "T-002,S-001,I-010,,,S-003,,Q-R-001\n"
    "T-003,S-002,I-021,受注の登録,入力チェックが通ったとき,S-001,保存した,F-002、Q-R-003\n"
    "T-004,S-002,I-021,,入力に確認の要る値があるとき（D-S-001）,S-004,,F-002、D-S-001\n"
    "T-005,S-003,I-031,,,S-001,,F-001\n"
    "T-006,S-004,I-040,,,S-002,,F-002\n"
    "T-007,S-005,I-050,,履歴を 見る,S-006,,F-001\n"
    "T-010,S-003,I-030,,,S-007,,F-001\n"   # 表示の項目が きっかけ
    "T-011,S-002,I-020,,,S-001,,F-002\n"   # 入力の項目が きっかけ
    "T-012,S-001,I-012,,,S-003,,Q-R-001\n"   # 一覧の列が きっかけ
    "T-013,S-007,I-070,,,S-003,,F-001\n"
    "T-014,S-001,I-015,,,S-003,,F-001\n"
    "T-015,S-003,I-032,,,S-001,,F-001\n")
V2_SCREENS = S_HEAD + "S-008,配置図,setting,,管理者,下書き,,配置を見る,機器の配置,F-001,,layout.md,F-001\n"
# 前の版から変えた画面（根拠に共有の Q&A と内部の Q&A。差分の根拠には共有の層だけが出る）
V2_SCREENS += "S-002,受注登録,form,,担当者,記入中,,受注を入れて確かめる,入力と確認,F-002,,order-new.md,F-002、Q-R-002、D-S-001\n"
# 内部の層の番号だけを変えた画面（共有の層には変わって見えないので、差分の印を付けない）
V2_SCREENS += "S-003,受注の詳細,detail,,担当者,記入中,,詳しく見る,詳細を見る,F-001,,order-detail.md,F-001、D-S-002\n"
# 親画面が巡るタブ（検査の違反。生成器は検査の結果に依らず作るので、開いても落ちないことを見る）
V2_SCREENS += ("S-090,巡る A,tab,S-091,担当者,記入中,,巡る,巡る,F-001,,cycle-a.md,F-001\n"
               "S-091,巡る B,tab,S-090,担当者,記入中,,巡る,巡る,F-001,,cycle-b.md,F-001\n")
V2_SCREENS += ("S-092,巡る C,dialog,S-093,担当者,記入中,,巡る,巡る,F-001,,cycle-c.md,F-001\n"
               "S-093,巡る D,dialog,S-092,担当者,記入中,,巡る,巡る,F-001,,cycle-d.md,F-001\n")
CYCLE = ("S-090", "S-091")
DIALOG_CYCLE = ("S-092", "S-093")
V2_ITEMS = I_HEAD + ("I-014,S-001,操作,5,配置図,ボタン,,,,,,,,F-001\n"
                     "I-080,S-008,操作,1,一覧へ戻る,ボタン,,,,,,,,F-001\n"
                     "I-081,S-008,説明,2,配置の説明,表示,配置の見方,,,,,,,F-001、Q-R-003\n"
                     "I-031,S-003,操作,2,戻る,ボタン,一覧へ戻る,,,,,,,F-001、Q-R-002\n")   # 前の版から変えた項目
V2_TRANSITIONS = T_HEAD + ("T-008,S-001,I-014,,,S-008,,F-001\n"
                           "T-009,S-008,I-080,,,S-001,,F-001\n"
                           "T-005,S-003,I-031,,保存せずに戻るとき,S-001,,F-001、Q-R-002、D-S-001\n"   # 前の版から変えた遷移
                           "T-007,S-005,I-050,,履歴を D-S-001 見る,S-006,,F-001\n")   # 文の途中に内部の番号を足しただけ（変更に数えない）
V2_REMOVED = "種類,対象,理由\n遷移,T-015,使わなくなった（Q-R-002、D-S-001）\n"   # 前の版から消した遷移
QA_V1 = QA_HEAD + (
    "Q-R-001,要求確定,一覧の絞り込みを置くか,A: 置く / B: 置かない,A,理由,未回答,—,確認中,\n"
    "Q-R-002,要求確定,登録の後に確かめるか,A: 確かめない / B: 確かめる,B,理由,B,requirements/screens/data/screens.csv,反映済み,\n"
    "Q-R-003,要求確定,保存の後にどこへ戻るか,A: 詳細 / B: 一覧,B,理由,未回答,—,確認中,\n"
    "Q-R-004,要求確定,印刷を置くか,A: 置く / B: 置かない,A,理由,A,—,確認中,\n"   # 回答はあるが未反映（画面 S-006 に掛かる）
    "Q-R-005,要求確定,顧客名の長さ,A: 30 文字 / B: 60 文字,なし,理由,未回答,—,確認中,\n"   # 推奨なし
    "Q-R-006,要求確定,画面に掛からない質問,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n")
QA_DEV_V1 = QA_HEAD + ("D-S-001,仕様レビュー,質問,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"
                       "D-S-002,仕様レビュー,内部の質問,A: はい / B: いいえ,A,理由,A,—,確認中,\n")   # 内部の層の未反映（画面 S-007 に掛かる）
DOCS = {"S-001": "order-list.md", "S-002": "order-new.md", "S-003": "order-detail.md", "S-004": "order-confirm.md",
        "S-005": "order-lines.md", "S-006": "order-history.md", "S-007": "order-note.md"}
RENDERER = """// 案件に固有の描き方（配置図）。名前とボタンは表から読む
var box = document.createElement("div");
box.className = "custom-layout";
box.textContent = "（配置）" + ctx.screen["画面名"] + "</script><!-- 閉じない -->";
ctx.root.appendChild(box);
ctx.root.appendChild(ctx.button("I-080"));
ctx.root.appendChild(ctx.button("I-081"));  // ボタンでない項目——ボタンにしない
"""
SECRET_PATH = "/orders/secret-path-1095"


def doc(key: str) -> str:
    return f"# {key}\n\n## 7. 状態\n\nN/A。無い\n"


def base_files() -> dict[str, str]:
    files = {
        "docs/v1/shared/qa.csv": QA_V1,
        "docs/v1/spec/qa-dev.csv": QA_DEV_V1,
        "docs/v2/removed.csv": V2_REMOVED,
        "docs/v1/requirements/features.csv": "id,名前,種類,関係\nF-001,受注一覧,画面,\nF-002,受注登録,画面,\n",
        "docs/v1/requirements/roles.csv": "操作,担当者\n受注の登録,可\n",
        "docs/v1/" + DATA + "screens.csv": V1_SCREENS,
        "docs/v1/" + DATA + "screen-items.csv": V1_ITEMS,
        "docs/v1/" + DATA + "transitions.csv": V1_TRANSITIONS,
        "docs/v2/" + DATA + "screens.csv": V2_SCREENS,
        "docs/v2/" + DATA + "screen-items.csv": V2_ITEMS,
        "docs/v2/" + DATA + "transitions.csv": V2_TRANSITIONS,
        "docs/v2/requirements/screens/layout.md": doc("S-008"),
        "screen-spec/renderers/S-008.js": RENDERER,
        "screen-spec/renderers/S-999.js": "ctx.root.textContent = 'x';\n",
        "screen-spec/renderers/S-005.js": "var broken = ;\n",  # 構文の誤り（ほかの描き方を巻き込まない）
        "screen-spec/renderers/README.txt": "メモ\n",
    }
    for key, name in DOCS.items():
        files["docs/v1/requirements/screens/" + name] = doc(key)
    return files


def changed(**changes: str | None) -> dict[str, str]:
    files = base_files()
    for path, body in changes.items():
        path = path.replace("__", "/").replace("_DOT_", ".")
        if body is None:
            files.pop(path, None)
        else:
            files[path] = body
    return files


def with_(files: dict[str, str], extra: dict[str, str | None]) -> dict[str, str]:
    out = dict(files)
    for path, body in extra.items():
        if body is None:
            out.pop(path, None)
        else:
            out[path] = body
    return out


# 基準の時点（タグ review-1）の後に変えた正本——画面 S-008 を変え、項目 I-082 を足し、遷移 T-013 を消す（v2 の中で）
def after_review() -> dict[str, str]:
    files = base_files()
    files["docs/v2/" + DATA + "screens.csv"] = V2_SCREENS.replace("配置を見る,機器の配置,F-001,,layout.md,F-001",
                                                                  "配置を見て直す,機器の配置,F-001,,layout.md,F-001、Q-R-006")
    files["docs/v2/" + DATA + "screen-items.csv"] = V2_ITEMS + "I-082,S-008,説明,3,凡例,表示,記号の意味,,,,,,,Q-R-006、D-S-001\n"
    files["docs/v2/removed.csv"] = V2_REMOVED + "遷移,T-013,会で外した（Q-R-006）\n"
    return files


def v1_only() -> dict[str, str]:
    return {k: v for k, v in base_files().items() if not k.startswith("docs/v2/")}


# デザインの表（#1617）——spec-loop の行の単位で重ねる表の一覧に載るが、画面の表ではない。v2 で部品を足し、1 つを消す（指す部品の仕様も連鎖で消える）。
# 生成器はこれを画面の表として回さない——埋め込みと差分の印は画面の 3 つの表だけ（`case_problems` が表と突き合わせる）
DESIGN_DATA = "requirements/design/data/"
DESIGN_V1 = {"docs/v1/" + DESIGN_DATA + "components.csv": "部品ID,名前,根拠\nCMP-001,Button,Q-R-001\nCMP-002,Table,Q-R-001\n",
             "docs/v1/" + DESIGN_DATA + "component-specs.csv": "番号,部品ID,状態,根拠\nCS-001,CMP-001,通常,Q-R-001\nCS-002,CMP-002,通常,Q-R-001\n",
             "docs/v1/" + DESIGN_DATA + "tokens.csv": "トークン,値,根拠\ncolor.blue.600,#0055ff,Q-R-001\n"}


def with_design(files: dict[str, str]) -> dict[str, str]:
    return with_(files, {**DESIGN_V1, "docs/v2/" + DESIGN_DATA + "components.csv": "部品ID,名前,根拠\nCMP-003,Dialog,Q-R-001\n",
                         "docs/v2/removed.csv": files["docs/v2/removed.csv"] + "部品,CMP-002,使わない\n"})


# (名前, 正本のファイル, 準備, 引数, 終了コード, 出力の場所（docs の親から）か None, 出力（標準出力と標準エラー）に在る文字列)
# 準備: "git"（全部コミットしてタグ）／ "dirty"（コミットの後で docs を変える）／ "nogit"（git の外）／ "pathcol"（本体の列にパスを足した写し）／
#       ("version", "<版>")（spec-loop の写しの版を変える）／ ("since", <基準の時点の正本>)（基準の時点の正本をコミットしてタグ review-1 を付け、
#       そのあと正本のファイルに置き換えてコミットする）
ADDED_MARK = "足した列の目印-1606"  # 外部の profile・デザインシステムが足した列のセル。モックに埋め込まない
EXT_DS_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n外部の profile,org/guide org v1\nデザインシステム,org/guide acme-ds release-v1\n"


def added_columns(settings: str, screens: bool = True, items: bool = True) -> dict[str, str]:
    """画面の表に外部の profile が足した列（レイアウト）、項目の表の最後にデザインシステムの 部品 を足した案件（v1・v2 とも。#1606）。clone は置かない——
    見出し行は読まずに受け付けるが、デザインシステムを名指した案件は描画キットを読めずに 4 で止まる（#1614。描くことは test-build-mock-design.py が見る）。
    `items=False` なら項目の表に 部品 を足さない（外部の profile だけを名指した案件）。"""
    def tail(text: str, column: str) -> str:
        return "\n".join(line + ("," + (ADDED_MARK if i else column) if line else "") for i, line in enumerate(text.split("\n")))
    extra = {"docs/v1/requirements/screens/settings.csv": settings}
    if items:
        extra.update({"docs/v1/" + DATA + "screen-items.csv": tail(V1_ITEMS, "部品"), "docs/v2/" + DATA + "screen-items.csv": tail(V2_ITEMS, "部品")})
    if screens:
        extra.update({"docs/v1/" + DATA + "screens.csv": tail(V1_SCREENS, "レイアウト"), "docs/v2/" + DATA + "screens.csv": tail(V2_SCREENS, "レイアウト")})
    return with_(base_files(), extra)


SETTINGS_V1 = "docs/v1/requirements/screens/settings.csv"
SETTINGS_V2 = "docs/v2/requirements/screens/settings.csv"
EXPLAIN_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n説明の既定,{}\n"


def explain_closed_in(files: dict[str, str], upto: int) -> bool:
    """試料の側で読む `説明の既定`（#1807）——設定はファイルの単位で重なるので、upto までで最も後の版の settings.csv の値。"""
    text = next((files[f"docs/v{n}/requirements/screens/settings.csv"] for n in range(upto, 0, -1)
                 if f"docs/v{n}/requirements/screens/settings.csv" in files), "")
    values = [line.split(",", 1)[1].strip() for line in text.splitlines() if line.startswith("説明の既定,")]
    return values[:1] == ["閉じる"]


CASES: list[tuple[str, dict, object, list[str], int, str | None, str]] = [
    ("good", base_files(), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("upto-1", base_files(), "git", ["--upto", "1"], 0, "build/mock/v1/index.html", "書いた:"),
    ("dirty", base_files(), "dirty", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("nogit", base_files(), "nogit", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("no-renderers", with_(base_files(), {"screen-spec/renderers/S-008.js": None, "screen-spec/renderers/S-999.js": None,
                                          "screen-spec/renderers/S-005.js": None,
                                          "screen-spec/renderers/README.txt": None}), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    # 描き方のファイルを `docs/` の下（版の外）に置く（#1542）——根の直下に置いたときと同じに埋め込む
    ("renderers-in-docs", with_(base_files(), {**{f"screen-spec/renderers/{n}": None for n in ("S-008.js", "S-999.js", "S-005.js", "README.txt")},
                                               "docs/screen-spec/renderers/S-008.js": RENDERER,
                                               "docs/screen-spec/renderers/S-999.js": "ctx.root.textContent = 'x';\n",
                                               "docs/screen-spec/renderers/S-005.js": "var broken = ;\n",
                                               "docs/screen-spec/renderers/README.txt": "メモ\n"}),
     "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("path-column", with_(base_files(), {
        "docs/v1/" + DATA + "screens.csv": "\n".join(line + ("," + (SECRET_PATH if i else "パス") if line else "")
                                                     for i, line in enumerate(V1_SCREENS.split("\n"))),
        "docs/v2/" + DATA + "screens.csv": "\n".join(line + ("," + (SECRET_PATH if i else "パス") if line else "")
                                                     for i, line in enumerate(V2_SCREENS.split("\n")))}),
     "pathcol", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("web-spa-profile", with_(base_files(), {  # profile web-spa の列（パス・種類）を持つ案件（#1094）。パスは埋め込まない
        "docs/v1/requirements/screens/settings.csv": "項目,値\n画面IDの接頭辞,S-\nprofile,web-spa\n",
        "docs/v1/" + DATA + "screens.csv": "\n".join(line + ("," + (SECRET_PATH if i else "パス") if line else "")
                                                     for i, line in enumerate(V1_SCREENS.split("\n"))),
        "docs/v2/" + DATA + "screens.csv": "\n".join(line + ("," + (SECRET_PATH if i else "パス") if line else "")
                                                     for i, line in enumerate(V2_SCREENS.split("\n"))),
        "docs/v1/" + DATA + "transitions.csv": "\n".join(line + ("," + ("同じタブ" if i else "種類") if line else "")
                                                         for i, line in enumerate(V1_TRANSITIONS.split("\n"))),
        "docs/v2/" + DATA + "transitions.csv": "\n".join(line + ("," + ("別タブ" if i else "種類") if line else "")
                                                         for i, line in enumerate(V2_TRANSITIONS.split("\n")))}),
     "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    # 外部の profile とデザインシステムが足した列のある案件（#1606）——見出し行は断らないが、デザインシステムを名指した案件は描画キットを読む（#1614）。
    # clone を置かないので 4（書かない）——見出し行で断ると 1 になる（陽性対照は下の変異）
    ("added-columns", added_columns(EXT_DS_SETTINGS), "git", [], 4, None, "を読めない"),
    ("added-columns-design-only", added_columns("項目,値\n画面IDの接頭辞,S-\nprofile,未設定\nデザインシステム,org/guide acme-ds release-v1\n", screens=False),
     "git", [], 4, None, "を読めない"),
    # 外部の profile だけを名指した案件——外部の profile は読まずに受け付け、足した列を埋め込まずに作る
    ("added-columns-external-only", added_columns("項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n外部の profile,org/guide org v1\n", items=False),
     "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("added-columns-not-named", added_columns("項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n"), "git", [], 1, None, "見出し行が決まり"),
    ("added-columns-design-only-extra-screens", added_columns("項目,値\n画面IDの接頭辞,S-\nprofile,未設定\nデザインシステム,org/guide acme-ds release-v1\n"),
     "git", [], 1, None, "見出し行が決まり"),
    ("removed", with_(base_files(), {"docs/v2/removed.csv": "種類,対象,理由\n画面,S-004,使わなくなった\nファイル,requirements/screens/order-detail.md,仕様書を消した\n"}),
     "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    # ---- 基準の時点（前回の会）との差分・未反映の警告
    ("since", after_review(), ("since", base_files()), ["--since", "review-1"], 0, "build/mock/v2/index.html", "書いた:"),
    ("since-sha", after_review(), ("since", base_files()), ["--since", "<review-1>"], 0, "build/mock/v2/index.html", "書いた:"),
    ("since-before-v2", base_files(), ("since", v1_only()), ["--since", "review-1"], 0, "build/mock/v2/index.html", "書いた:"),
    ("since-upto-1", after_review(), ("since", base_files()), ["--upto", "1", "--since", "review-1"], 0, "build/mock/v1/index.html", "書いた:"),
    ("since-removed", base_files(), ("since", with_(base_files(), {"docs/v2/removed.csv": None})), ["--since", "review-1"], 0,
     "build/mock/v2/index.html", "書いた:"),
    ("since-v3", with_(base_files(), {"docs/v3/" + DATA + "screens.csv": S_HEAD + "S-009,お知らせ,static,,担当者,下書き,,知らせる,読む,F-001,,,F-001\n"}),
     ("since", v1_only()), ["--since", "review-1"], 0, "build/mock/v3/index.html", "書いた:"),
    ("since-readded", with_(base_files(), {"docs/v3/" + DATA + "transitions.csv": T_HEAD}),
     ("since", with_(base_files(), {"docs/v3/" + DATA + "transitions.csv": T_HEAD + "T-015,S-003,I-032,,,S-001,,F-001\n"})),
     ["--since", "review-1"], 0, "build/mock/v3/index.html", "書いた:"),
    # デザインの表と画面の表の両方がある正本（#1617）——前の版からの印も基準の時点からの印も、画面の表だけで作る
    ("design-tables", with_design(base_files()), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("design-tables-since", with_design(after_review()), ("since", with_(base_files(), DESIGN_V1)), ["--since", "review-1"], 0,
     "build/mock/v2/index.html", "書いた:"),
    ("reflected", with_(base_files(), {"docs/v1/shared/qa.csv": QA_V1.replace("A,理由,A,—,確認中,", "A,理由,A,requirements/screens/data/screen-items.csv,反映済み,"),
                                       "docs/v1/spec/qa-dev.csv": QA_DEV_V1.replace("A,理由,A,—,確認中,", "A,理由,A,spec/x.md,反映済み,")}),
     "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    # ---- 画面本体と説明を分けて見る（#1807）——案件の設定 `説明の既定`。v2 で置き直した設定が効く（ファイルの単位で重なる）
    ("explain-closed", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("閉じる")}), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("explain-open", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("開く")}), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("explain-empty", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("")}), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("explain-v2-open", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("閉じる"), SETTINGS_V2: EXPLAIN_SETTINGS.format("開く")}),
     "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    ("explain-closed-upto-1", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("閉じる"), SETTINGS_V2: EXPLAIN_SETTINGS.format("開く")}),
     "git", ["--upto", "1"], 0, "build/mock/v1/index.html", "書いた:"),
    # 読めないデザインシステムと誤った説明の既定——検査と同じく、先に 4（/code-review 2 パス目の 6 番目）
    ("explain-bad-kit-unreadable", added_columns("項目,値\n画面IDの接頭辞,S-\nprofile,未設定\nデザインシステム,org/guide acme-ds release-v1\n説明の既定,たたむ\n", screens=False),
     "git", [], 4, None, "を読めない"),
    ("explain-bad", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("たたむ")}), "git", [], 1, None, "開く・閉じる のどちらでもない"),
    ("explain-twice", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("閉じる") + "説明の既定,閉じる\n"}), "git", [], 1, None, "行が 2 つある"),
    # 値のある行があれば空の行も数える（検査の `named_setting` と同じ。/code-review 1 パス目の 5 番目）
    ("explain-twice-with-empty", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("") + "説明の既定,閉じる\n"}), "git", [], 1, None, "行が 2 つある"),
    ("explain-twice-empty", with_(base_files(), {SETTINGS_V1: EXPLAIN_SETTINGS.format("") + "説明の既定,\n"}), "git", [], 0, "build/mock/v2/index.html", "書いた:"),
    # ---- 止まる（1）
    ("renderers-in-version", with_(base_files(), {"docs/v1/requirements/screens/renderers/S-001.js": "ctx.root.textContent='x';\n"}),
     "git", [], 1, None, "描き方のファイルを版の中に置いている"),
    ("renderers-in-later-version", with_(base_files(), {"docs/v2/renderers/S-001.js": "ctx.root.textContent='x';\n"}),
     "git", ["--upto", "1"], 1, None, "描き方のファイルを版の中に置いている"),
    ("renderers-in-both", with_(base_files(), {"docs/screen-spec/renderers/S-008.js": RENDERER}),
     "git", [], 1, None, "描き方のファイルのディレクトリが 2 つある"),
    ("tables-missing", with_(base_files(), {"docs/v1/" + DATA + "transitions.csv": None, "docs/v2/" + DATA + "transitions.csv": None,
                                            "docs/v2/removed.csv": None}),
     "git", [], 1, None, "画面の表が揃っていない"),
    ("header-differs-from-rule", with_(base_files(), {
        "docs/v1/" + DATA + "transitions.csv": V1_TRANSITIONS.replace(",結果,", ",成果,"),
        "docs/v2/" + DATA + "transitions.csv": V2_TRANSITIONS.replace(",結果,", ",成果,")}),
     "git", [], 1, None, "見出し行が決まり"),
    ("merge-problem", with_(base_files(), {"docs/v2/" + DATA + "transitions.csv": V2_TRANSITIONS.replace(",根拠\n", ",根拠,備考\n", 1)}),
     "git", [], 1, None, "版の重ね合わせが spec-loop の決まりに反する"),
    # ---- 判定していない（2）・止めた（4）
    ("no-args", base_files(), "git", ["<none>"], 2, None, "usage:"),
    ("upto-missing", base_files(), "git", ["--upto", "9"], 2, None, "作っていない"),
    ("docs-missing", base_files(), "git", ["<missing>"], 2, None, "ディレクトリが無い"),
    ("spec-loop-out-of-range", base_files(), ("version", "1.0.0"), [], 4, None, "対応の範囲の外"),
    ("since-unknown", base_files(), "git", ["--since", "no-such-ref"], 2, None, "コミットに解決できない"),
    ("since-nogit", base_files(), "nogit", ["--since", "HEAD"], 2, None, "git の作業ツリーの外"),
    ("since-no-value", base_files(), "git", ["--since"], 2, None, "--since には基準の時点"),
]


failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def copy_spec_loop(dest: Path, version: str | None = None) -> Path:
    assert_in_tmp(dest)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    if version is not None:
        manifest = json.loads((dest / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        manifest["version"] = version
        (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return dest


def copy_plugin(source: Path, dest: Path) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


PATH_COLUMN = ('"機能", "帳票", "仕様書", "根拠"],', '"機能", "帳票", "仕様書", "根拠", "パス"],')


def snapshot(root: Path, skip: str | None = None) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and not (skip and p.relative_to(root).as_posix().startswith(skip))}


def git(cwd: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(cwd)})
    proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env, check=True)
    return proc.stdout.strip()


def make_repo(case_dir: Path, files: dict[str, str], how) -> Path:
    repo = case_dir / "repo"
    assert_in_tmp(repo)

    def place(contents: dict[str, str]) -> None:
        for rel, body in contents.items():
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")

    since = isinstance(how, tuple) and how[0] == "since"
    place(how[1] if since else files)
    if how != "nogit":
        git(repo, "init", "-q")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "add", "-A")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "正本")
        if since:  # 基準の時点（前回の会）にタグを付け、そのあと正本を置き換えてコミットする
            git(repo, "tag", "review-1")
            for rel in set(how[1]) - set(files):
                (repo / rel).unlink()
            place(files)
            git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "add", "-A")
            git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "会の後")
        if (repo / "screen-spec").is_dir():
            # 描き方のファイルを最後に変えたコミットは、表のコミット（HEAD）と別にする
            (repo / "screen-spec" / "renderers" / "S-008.js").write_text(RENDERER + "// 後で直した\n", encoding="utf-8")
            git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qam", "描き方")
            git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "表")
        git(repo, "tag", "signoff/v2/req-1")
        # 中身を変えずに時刻だけ進める——任意のロックを取る git status は index を書き直す（書かないことを見る陽性対照の足場）
        later = max(p.stat().st_mtime for p in repo.rglob("*") if p.is_file()) + 5
        for path in (repo / "docs").rglob("*"):
            if path.is_file():
                os.utime(path, (later, later))
    if how == "dirty":
        (repo / "docs" / "v1" / DATA / "screens.csv").write_text(V1_SCREENS + "\n", encoding="utf-8")
    return repo


def run_one(plugin: Path, sibling: Path, case_dir: Path, case) -> dict:
    name, files, how, args, _, out_rel, _ = case
    assert_in_tmp(case_dir)
    repo = make_repo(case_dir, files, how)
    home = case_dir / "home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE")}
    env["HOME"] = str(home)
    script = plugin / "scripts" / TARGET
    extra: list[str] = []
    if isinstance(how, tuple) and how[0] == "version":
        extra = ["--spec-loop", str(copy_spec_loop(case_dir / "alt-spec-loop", version=how[1]))]
    if how == "pathcol":
        copied = copy_plugin(plugin, case_dir / "pathcol" / "screen-spec")
        copy_spec_loop(case_dir / "pathcol" / "spec-loop")
        target = copied / "scripts" / "check-screens.py"
        source = target.read_text(encoding="utf-8")
        assert source.count(PATH_COLUMN[0]) == 1, "パスの列を足す箇所が check-screens.py にちょうど 1 回無い"
        target.write_text(source.replace(*PATH_COLUMN), encoding="utf-8")
        script = copied / "scripts" / TARGET
    if args == ["<none>"]:
        argv: list[str] = []
    elif args == ["<missing>"]:
        argv = [str(case_dir / "nowhere")]
    else:
        argv = [str(repo / "docs"), *[git(repo, "rev-parse", "review-1") if a == "<review-1>" else a for a in args]]
    # #1606 の A10: design-system を読み込まない——隣に、読み込まれたら印を書く偽の design-system を置く（印は watched のスナップショットが拾う）
    trap = sibling.parent / "design-system" / "scripts"
    if not trap.is_dir():
        trap.mkdir(parents=True)
        for name in ("check-design-system.py", "build-outputs.py", "domain-rules.py", "design-sources.py"):
            (trap / name).write_text("from pathlib import Path\n(Path(__file__).resolve().parents[2] / 'design-system-loaded').write_text('x')\n", encoding="utf-8")
    watched = (sibling.parent,)
    before = [snapshot(root) for root in watched] + [snapshot(repo, skip="build/")]
    proc = subprocess.run([sys.executable, "-I", str(script), *argv, *extra], capture_output=True, text=True, cwd=case_dir, env=env)
    after = [snapshot(root) for root in watched] + [snapshot(repo, skip="build/")]
    built = snapshot(repo / "build") if (repo / "build").is_dir() else {}
    out = proc.stdout + proc.stderr
    page = (repo / out_rel).read_text(encoding="utf-8") if out_rel and (repo / out_rel).is_file() else None
    return {"code": proc.returncode, "out": out, "page": page, "built": sorted(built), "wrote_elsewhere": before != after,
            "repo": repo, "stdout": proc.stdout}


def embedded(page: str) -> dict:
    found = re.search(r'<script type="application/json" id="screen-spec-data">(.*?)</script>', page, re.S)
    return json.loads(found.group(1)) if found else {}


def table_rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text)))


def merged_rows(files: dict[str, str], upto: int, table: str) -> dict[str, dict[str, str]]:
    """版を重ねた表の行（試料が使う形だけ: 同じ鍵は置き換え、removed.csv の `画面` はその画面を指す項目・遷移も消す）。"""
    rows: dict[str, dict[str, str]] = {}
    for version in range(1, upto + 1):
        text = files.get(f"docs/v{version}/{DATA}{table}")
        for row in table_rows(text) if text else []:
            rows[row["画面ID" if table == "screens.csv" else "番号"]] = row
        removed = files.get(f"docs/v{version}/removed.csv")
        for gone in (table_rows(removed) if removed else []):
            if (gone["種類"], table) in (("項目", "screen-items.csv"), ("遷移", "transitions.csv")):
                rows.pop(gone["対象"], None)
            if gone["種類"] == "画面":
                rows = {k: r for k, r in rows.items()
                        if gone["対象"] not in (k if table == "screens.csv" else None, r.get("画面ID") if table == "screen-items.csv" else None,
                                               r.get("遷移元"), r.get("遷移先"))}
    return rows


TABLE_FILES = {"screens": "screens.csv", "items": "screen-items.csv", "transitions": "transitions.csv"}
QA_NUMBER = re.compile(r"(?<![A-Za-z0-9-])[QD]-(?:[A-Z]-)?[0-9]{3,}(?![0-9])")


def numbers_of(row: dict[str, str], shared_only: bool = False) -> list[str]:
    found: list[str] = []
    for value in row.values():
        for number in QA_NUMBER.findall(value or ""):
            if number not in found and not (shared_only and number.startswith("D-")):
                found.append(number)
    return found


def merged_qa(files: dict[str, str], upto: int) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    shared: dict[str, dict[str, str]] = {}
    internal: dict[str, dict[str, str]] = {}
    for version in range(1, upto + 1):
        for path, into in ((f"docs/v{version}/shared/qa.csv", shared), (f"docs/v{version}/spec/qa-dev.csv", internal)):
            for row in table_rows(files[path]) if path in files else []:
                into[row["No"]] = row
    return shared, internal


def max_version(files: dict[str, str]) -> int:
    return max(int(m.group(1)) for m in (re.match(r"docs/v([0-9]+)/", k) for k in files) if m)


CORE_COLUMNS = {name: (S_HEAD if name == "screens" else I_HEAD if name == "items" else T_HEAD).strip().split(",") for name in TABLE_FILES}


def shared_view(name: str, row: dict[str, str]) -> dict[str, str]:
    """共有の層に見える行（`D-` の番号と、それを囲む括弧・区切りを落とす。profile の列——試料ではパス・遷移の種類——は埋め込まないので落とす）。"""
    return {k: re.sub(r"[、（）()\s]", "", re.sub(r"D-(?:[A-Z]-)?[0-9]{3,}", "", v or "")) for k, v in row.items() if k in CORE_COLUMNS[name]}


def expected_diff(before_files: dict[str, str], before_upto: int, after_files: dict[str, str], upto: int,
                  reason_from: int) -> tuple[dict, dict]:
    """(表 → 鍵 → 追加／変更／削除, 表 → 鍵 → 共有の層の根拠の番号)。重ねた表どうしを独立に比べる。
    消した行の根拠には、v<reason_from>〜v<upto> の removed.csv でその行を名指しした理由の番号も足す。"""
    reasons: dict[str, str] = {}
    for version in range(reason_from, upto + 1):
        removed_csv = after_files.get(f"docs/v{version}/removed.csv")
        reasons.update({r["対象"]: r["理由"] for r in table_rows(removed_csv)} if removed_csv else {})
    marks: dict[str, dict[str, str]] = {}
    basis: dict[str, dict[str, list[str]]] = {}
    for name, table in TABLE_FILES.items():
        before = merged_rows(before_files, before_upto, table) if before_upto else {}
        after = merged_rows(after_files, upto, table)
        marks[name], basis[name] = {}, {}
        for key, row in after.items():
            if key not in before or shared_view(name, before[key]) != shared_view(name, row):
                marks[name][key] = "追加" if key not in before else "変更"
                basis[name][key] = numbers_of(row, shared_only=True)
        for key, row in before.items():
            if key not in after:
                marks[name][key] = "削除"
                basis[name][key] = numbers_of(row, shared_only=True)
                basis[name][key] += [n for n in numbers_of({"理由": reasons.get(key, "")}, shared_only=True) if n not in basis[name][key]]
    return marks, basis


def review_problems(case, result: dict, data: dict, upto: int) -> list[str]:
    """#1096: 差分の印・消したもの・レビュー会の進め方・未回答の注記・未反映の警告を、テストが独立に重ねた表と突き合わせる。"""
    name, files, how, args, *_ = case
    problems = []
    expected_kinds = []
    if upto >= 2:
        expected_kinds.append(("version", files, upto - 1))
    if "--since" in args:
        before = how[1]
        expected_kinds.append(("since", before, upto if any(k.startswith(f"docs/v{upto}/") for k in before) else max_version(before)))
    diffs = data.get("diffs", [])
    if [d.get("kind") for d in diffs] != [k for k, _, _ in expected_kinds]:
        problems.append(f"差分の種類が {[d.get('kind') for d in diffs]}（期待 {[k for k, _, _ in expected_kinds]}）")
        return problems
    for diff, (kind, before, before_upto) in zip(diffs, expected_kinds):
        marks, basis = expected_diff(before, before_upto, files, upto, upto if kind == "version" else max(before_upto, 1))
        if diff.get("marks") != marks:
            problems.append(f"{kind} の差分の印が違う: {diff.get('marks')}（期待 {marks}）")
        if diff.get("basis") != basis:
            problems.append(f"{kind} の差分の根拠が違う: {diff.get('basis')}（期待 {basis}）")
        removed = sorted((r["table"], r["key"]) for r in diff.get("removed", []))
        if removed != sorted((t, k) for t, m in marks.items() for k, st in m.items() if st == "削除"):
            problems.append(f"{kind} の消したものの一覧が違う: {removed}")
        reasons = {r["key"]: r["reason"] for r in diff.get("removed", [])}
        for key, reason in (("T-015", "使わなくなった（Q-R-002）"), ("S-004", "使わなくなった"), ("I-040", "画面 S-004 を消した: 使わなくなった")):
            if name == "since-readded" and kind == "since":
                reason = ""  # 基準の時点より前（v2）に消して v3 で置き直した行——前の版の理由を拾わない
            if key in reasons and reasons[key] != reason and not (kind == "since" and key != "T-015"):
                problems.append(f"消した {key} の理由が {reasons[key]!r}（期待 {reason!r}）")
        if kind == "since" and "--since" in args:
            label = diff.get("label", "")
            if not re.search(r"コミット [0-9a-f]{40}", label):
                problems.append(f"基準の時点の名前にコミットが無い: {label!r}")
    shared, internal = merged_qa(files, upto)
    screens = merged_rows(files, upto, "screens.csv")
    items = merged_rows(files, upto, "screen-items.csv")
    transitions = merged_rows(files, upto, "transitions.csv")
    refs = {key: numbers_of({"s": " ".join(numbers_of(row))
                             + " " + " ".join(n for i in items.values() if i["画面ID"] == key for n in numbers_of(i))
                             + " " + " ".join(n for t in transitions.values() if t["遷移元"] == key for n in numbers_of(t))})
            for key, row in screens.items()}
    agenda = [{"No": no, "screens": [k for k, found in refs.items() if no in found]}
              for no, row in shared.items() if row["状態"] != "反映済み"]
    if data.get("agenda") != agenda:
        problems.append(f"レビュー会の進め方が違う: {data.get('agenda')}（期待 {agenda}）")
    unanswered = {no for no, row in shared.items() if row["回答"] == "未回答"}
    for table, rows in (("items", items), ("transitions", transitions)):
        expected = {k: [n for n in numbers_of(r, shared_only=True) if n in unanswered] for k, r in rows.items()
                    if any(n in unanswered for n in numbers_of(r, shared_only=True))}
        if data.get("pending", {}).get(table) != expected:
            problems.append(f"未回答の注記（{table}）が違う: {data.get('pending', {}).get(table)}（期待 {expected}）")
    every = {**shared, **internal}
    warned = [(k, n) for k, found in refs.items() for n in found
              if n in every and every[n]["回答"] != "未回答" and every[n]["状態"] == "確認中"]
    for key, number in warned:
        if f"画面 {key} に掛かる Q&A {number} は回答があるが未反映" not in result["stdout"]:
            problems.append(f"未反映の警告が無い: 画面 {key} の {number}")
    if result["stdout"].count("は回答があるが未反映") != len(warned):
        problems.append(f"未反映の警告の数が {result['stdout'].count('は回答があるが未反映')}（期待 {len(warned)}）")
    if any(not q.get("No", "").startswith("Q-") for q in data.get("qa", [])):
        problems.append("埋め込んだ Q&A に共有の層でない行がある")
    if sorted(q["No"] for q in data.get("qa", [])) != sorted({a["No"] for a in agenda} | {n for f in refs.values() for n in f if n in shared}):
        problems.append(f"埋め込んだ Q&A の行が違う: {[q.get('No') for q in data.get('qa', [])]}")
    return problems


def case_problems(case, result: dict) -> list[str]:
    name, files, how, args, code, out_rel, text = case
    problems = []
    if result["code"] != code:
        problems.append(f"終了コード {result['code']}（期待 {code}）")
    if text not in result["out"]:
        problems.append(f"出力に {text!r} が無い")
    if "Traceback" in result["out"]:
        problems.append("Traceback")
    if result["wrote_elsewhere"]:
        problems.append("正本か読み込んだプラグインにファイルを書いた")
    expected_built = [Path(out_rel).relative_to("build").as_posix()] if out_rel and code == 0 else []
    if result["built"] != expected_built:
        problems.append(f"build/ に書いたもの {result['built']}（期待 {expected_built}）")
    if code != 0 or result["page"] is None:
        return problems
    page = result["page"]
    data = embedded(page)
    upto = int(args[1]) if args[:1] == ["--upto"] else max_version(files)
    problems += review_problems(case, result, data, upto)
    screens = merged_rows(files, upto, "screens.csv")
    items = merged_rows(files, upto, "screen-items.csv")
    transitions = merged_rows(files, upto, "transitions.csv")
    # M1 画面名・ボタン名がすべて表の中にある（表に無いものを作らない・表の行を落とさない）
    shown_screens = [(s.get("画面ID"), s.get("画面名")) for s in data.get("screens", [])]
    if shown_screens != [(k, r["画面名"]) for k, r in screens.items()]:
        problems.append(f"埋め込んだ画面が表と違う: {shown_screens}")
    shown_buttons = sorted((i.get("番号"), i.get("項目名")) for i in data.get("items", []) if i.get("種類") == "ボタン")
    if shown_buttons != sorted((k, r["項目名"]) for k, r in items.items() if r["種類"] == "ボタン"):
        problems.append(f"埋め込んだボタンが表と違う: {shown_buttons}")
    if sorted(t.get("番号") for t in data.get("transitions", [])) != sorted(transitions):
        problems.append("埋め込んだ遷移が表と違う")
    # M3 外を読まない
    for pattern in (r"<script[^>]*\ssrc=", r"<link\b", r"<img\b", r"<iframe\b", r"url\(", r"@import", r"https?://"):
        if re.search(pattern, page, re.I):
            problems.append(f"外を読みうる {pattern!r} がある")
    # 見た目の注記（#1082）——見出しに出る
    header = re.search(r'<header class="bar"><span>(.*?)</span>', page)
    if not header or "確かめるのは項目・操作・遷移で、見た目（色・余白・フォント）は確かめる対象ではない" not in header.group(1):
        problems.append("見出しに見た目の注記が無い")
    # M4 何で作ったか
    meta = dict(re.findall(r'<meta name="screen-spec-([a-z]+)" content="([^"]*)">', page))
    if meta.get("version") != f"v{upto}":
        problems.append(f"版の印が違う: {meta.get('version')}")
    generator = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    if meta.get("generator") != f"screen-spec {generator}":
        problems.append(f"生成器の印が違う: {meta.get('generator')}")
    repo = result["repo"]
    if how == "nogit":
        if "git の外" not in meta.get("tables", ""):
            problems.append(f"git の外なのに表の出どころが {meta.get('tables')!r}")
    else:
        head = git(repo, "rev-parse", "HEAD")
        if f"コミット {head}" not in meta.get("tables", ""):
            problems.append(f"表の出どころにコミット {head} が無い: {meta.get('tables')!r}")
        if "signoff/v2/req-1" not in meta.get("tables", ""):
            problems.append(f"表の出どころにタグが無い: {meta.get('tables')!r}")
        if (how == "dirty") != ("未コミットの変更あり" in meta.get("tables", "")):
            problems.append(f"未コミットの変更の印が違う: {meta.get('tables')!r}")
        if data.get("renderers"):
            last = git(repo, "log", "-1", "--format=%H", "--", "screen-spec/renderers", "docs/screen-spec/renderers")
            if meta.get("renderers") != f"コミット {last}":
                problems.append(f"描き方のファイルの印が違う: {meta.get('renderers')!r}（期待 コミット {last}）")
        elif meta.get("renderers") != "差し替え無し":
            problems.append(f"埋め込んだ描き方が無いのに {meta.get('renderers')!r}")
    for key in ("version", "tables", "generator", "renderers"):
        if meta.get(key) and meta[key] not in page.split("<footer", 1)[-1]:
            problems.append(f"{key} の印が見える文字に無い")
    # M7 D- の番号もパスの列も出ない
    if re.search(r"D-(?:[A-Z]-)?[0-9]{3}", page):
        problems.append("内部の層の番号（D-）が出ている")
    if ADDED_MARK in page:
        problems.append("外部の profile・デザインシステムが足した列を埋め込んだ")
    if SECRET_PATH in page or '"パス"' in page:
        problems.append("許可の外の列（パス）が出ている")
    detail = next((s for s in data.get("screens", []) if s.get("画面ID") == "S-003"), {})
    if detail.get("根拠") != "F-001":
        problems.append(f"D- を外した根拠が {detail.get('根拠')!r}")
    branch = next((t for t in data.get("transitions", []) if t.get("番号") == "T-004"), {})
    if "T-004" in transitions and (branch.get("条件") != "入力に確認の要る値があるとき" or branch.get("根拠") != "F-002"):
        problems.append(f"D- を外した条件・根拠が {branch.get('条件')!r}・{branch.get('根拠')!r}")
    # M11 描き方の差し替え
    def placed(file: str) -> bool:  # 根の直下か `docs/` の下（#1542）に在るか
        return any(f"{prefix}screen-spec/renderers/{file}" in files for prefix in ("", "docs/"))

    has_renderer = placed("S-008.js") and upto >= 2
    if has_renderer != ('window.screenSpecRenderers["S-008"]' in page):
        problems.append("描き方のファイルの埋め込みが違う")
    if has_renderer and ("<\\/script><\\!-- 閉じない -->" not in page):
        problems.append("描き方のファイルの </script・<!-- を閉じない形にしていない")
    expected_scripts = 4 + len([k for k in data.get("renderers", [])])  # 画面だけの表示の印（<head>。#1807）・データ・描き方の器・APP
    if data.get("renderers") != sorted(k for k in ("S-005", "S-008") if placed(f"{k}.js") and k in screens):
        problems.append(f"埋め込んだ描き方の一覧が違う: {data.get('renderers')}")
    if page.count("</script>") != expected_scripts:
        problems.append(f"</script> が {page.count('</script>')} 回（埋め込みで閉じている）")
    if 'window.screenSpecRenderers["S-999"]' in page:
        problems.append("表に無い画面の描き方を埋め込んだ")
    if placed("S-999.js") and "画面 S-999 が表に無いので埋め込まない" not in result["stdout"]:
        problems.append("表に無い画面の描き方の警告が無い")
    if placed("README.txt") and "README.txt: 描き方のファイル" not in result["stdout"]:
        problems.append(".js でないファイルの警告が無い")
    # 画面本体と説明を分けて見る（#1807）——既定の開き方・道具の帯のボタンとリンク・#stage の外の分岐の欄
    closed = explain_closed_in(files, upto)
    body = re.search(r"<body([^>]*)>", page)
    if not body or (body.group(1) == ' class="explain-closed"') != closed or body.group(1) not in ("", ' class="explain-closed"'):
        problems.append(f"body の印が説明の既定（{'閉じる' if closed else '開く'}）と違う: {body.group(0) if body else None!r}")
    toggle = re.search(r'<button type="button" id="explain-toggle" class="bar-button" aria-controls="explain">([^<]*)</button>', page)
    if not toggle or toggle.group(1) != ("説明を開く" if closed else "説明を閉じる"):
        problems.append(f"説明の開閉のボタンが既定と違う: {toggle.group(1) if toggle else None}")
    head = page.split("</head>", 1)[0]
    if '<script>if (/(?:^\\?|&)view=app(?:&|$)/.test(location.search)) document.documentElement.classList.add("view-app");</script>' not in head:
        problems.append("画面だけの表示の印を <head> で付けていない")
    bar = re.search(r'<header class="bar">(.*?)</header>', page)
    if not bar or 'id="explain-toggle"' not in bar.group(1) or '<a id="app-view-link" href="?view=app" target="_blank" rel="noopener">' not in bar.group(1):
        problems.append("道具の帯に説明の開閉のボタンか画面だけで開くリンクが無い")
    panel = re.search(r'<section id="chooser-panel" aria-label="遷移の分岐" hidden><div class="chooser-head"><strong>([^<]*)</strong>'
                      r'<button type="button" id="chooser-close">閉じる</button></div><div id="chooser-body"></div></section>', page)
    if not panel or panel.group(1) != "遷移の分岐（モックの操作の補助。実際の画面には出ない）" or "</main>" not in page or panel.start() < page.index("</main>"):
        problems.append("遷移の分岐の欄が #stage の外に無い")
    if data.get("appView") != "view=app":
        problems.append(f"画面だけの表示の印が {data.get('appView')!r}")
    # M10 散文の節へのリンク（removed.csv で消した仕様書は指さない）
    if name == "removed" and "S-003" in data.get("documents", {}):
        problems.append(f"消した仕様書を指す: {data['documents']['S-003']!r}")
    if name != "removed" and "S-003" not in data.get("documents", {}):
        problems.append("S-003 の仕様書を指していない")
    if data.get("documents", {}).get("S-001") != "../../../docs/v1/requirements/screens/order-list.md":
        problems.append(f"散文の節へのリンクが違う: {data.get('documents', {}).get('S-001')!r}")
    if data.get("proseSections") != ["7. 状態", "9. 他システム連携", "10. 同時編集", "11. 表示ルール", "未決の論点"]:
        problems.append(f"散文の節が違う: {data.get('proseSections')}")
    return problems


def run_cases(plugin: Path, sibling: Path, work: Path, only: str | None = None) -> dict[str, dict]:
    return {case[0]: run_one(plugin, sibling, work / f"case{i}", case) for i, case in enumerate(CASES) if only is None or case[0] == only}


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("見出しに見た目の注記を出さない", "。{html.escape(note)}</span>", "</span>", "good"),
    ("D- を外さない", "        if not self.internal.search(value):\n            return value\n",
     "        return value\n", "good"),
    ("版の中の描き方で止めない", "    if forbidden:\n", "    if False:\n", "renderers-in-version"),
    ("docs の下を探さない", "    inside, root = docs / RENDERERS, docs.resolve().parent / RENDERERS\n", "    inside, root = docs / 'no-such-dir', docs.resolve().parent / RENDERERS\n",
     "renderers-in-docs"),
    ("両方に在っても止めない", "    if len(found) == 2:\n", "    if False:\n", "renderers-in-both"),
    ("--upto より後の版の描き方を見ない", "    forbidden = forbidden_renderers(versions)\n",
     "    forbidden = forbidden_renderers(versions[:number])\n", "renderers-in-later-version"),
    ("許可の外の列も埋め込む", "for column in SHOWN[name] + (added or {}).get(name, []) if column in row}", "for column in row}", "path-column"),
    ("</script を閉じない形にしない", '    return re.sub(r"<(/script|!--)", lambda m: "<\\\\" + m.group(1), text, flags=re.IGNORECASE)\n',
     "    return text\n", "good"),
    ("--upto を無視する", "    number = upto or len(versions)\n", "    number = len(versions)\n", "upto-1"),
    ("タグを書かない", '        out += f"（タグ: {\', \'.join(sorted(tags))}）"\n', "        pass\n", "good"),
    ("未コミットの変更を書かない", '        out += "（docs に未コミットの変更あり）"\n', "        pass\n", "dirty"),
    ("表に無い画面の描き方も埋め込む", "        if key not in screens:\n", "        if False:\n", "good"),
    ("表が揃っていなくても作る", "    if missing:\n", "    if False:\n", "tables-missing"),
    ("見出し行を見ない", "        if not screens_check.header_accepts(path, whole.headers[path], profile, *named):\n", "        if False:\n", "header-differs-from-rule"),
    ("profile の列を足さずに照らす", "header_accepts(path, whole.headers[path], profile, *named)", "header_accepts(path, whole.headers[path], None, *named)", "web-spa-profile"),
    # ---- #1606: 外部の profile・デザインシステムが足した列（周の前は 1 で断っていた——下の 3 つが陽性対照）
    ("design-system のスクリプトを読み込む", "    profile = checker.read_profile(whole)\n",
     "    profile = checker.read_profile(whole)\n    screens_check._load(\"ds_trap\", screens_check.PLUGIN_ROOT.parent / \"design-system\" / \"scripts\" / \"build-outputs.py\")\n", "good"),
    ("足した列を受け付けない", "        if not screens_check.header_accepts(path, whole.headers[path], profile, *named):\n",
     "        if whole.headers[path] != expected:\n", "added-columns"),
    ("外部の profile の名指しを見ない", "named = (checker.named(whole, screens_check.EXTERNAL_KEY), checker.named(whole, screens_check.DESIGN_KEY))",
     "named = (False, checker.named(whole, screens_check.DESIGN_KEY))", "added-columns-external-only"),
    ("デザインシステムの名指しを見ない", "named = (checker.named(whole, screens_check.EXTERNAL_KEY), checker.named(whole, screens_check.DESIGN_KEY))",
     "named = (checker.named(whole, screens_check.EXTERNAL_KEY), False)", "added-columns-design-only"),
    ("名指さなくても足した列を受け付ける", "named = (checker.named(whole, screens_check.EXTERNAL_KEY), checker.named(whole, screens_check.DESIGN_KEY))",
     "named = (True, True)", "added-columns-not-named"),
    ("消した仕様書も指す", "        if screens_check.SCREENS_DIR + document not in merged_files:\n", "        if False:\n", "removed"),
    ("git の任意のロックを取る", '["git", "--no-optional-locks", "-C"', '["git", "-C"', "dirty"),
    ("描き方のファイルのコミットを書かない", '    out = f"コミット {last}" if last else "コミットが無い"\n', '    out = "コミットが無い"\n', "good"),
    # ---- #1096
    ("前の版との差分を出さない", "    if number > 1:\n        try:\n", "    if False:\n        try:\n", "good"),
    ("基準の時点を無視する", "    if since is not None:\n", "    if False:\n", "since"),
    ("その時点に無い版で止まる", "                problems, found, whole, _ = versions_module.merge(target, None)  # その時点にはまだ v<n> が無い\n",
     "                raise\n", "since-before-v2"),
    ("差分の根拠に内部の層の番号を残す", "            basis[change.key] = numbers.of(row, shared_only=True)\n", "            basis[change.key] = numbers.of(row)\n", "good"),
    ("消した理由の番号を根拠に足さない", '                basis[change.key] += [n for n in numbers.of({"理由": change.reason or ""}, shared_only=True) if n not in basis[change.key]]\n',
     "                pass\n", "good"),
    ("消した行の理由を出さない", '"reason": sharer.clean(change.reason or ""),', '"reason": "",', "removed"),
    ("基準の時点の消した行に理由を添えない", '                    change.reason = reasons.get((row_kind, change.key), "")\n', '                    change.reason = ""\n', "since-removed"),
    ("議題に反映済みも載せる", '    agenda_numbers = [no for no, row in shared.items() if row.get("状態", "").strip() != qa.DONE]\n',
     "    agenda_numbers = list(shared)\n", "good"),
    ("逆引きに遷移を入れない", ' + [r for r in transitions_raw.values() if r.get("遷移元") == key]', "", "good"),
    ("未反映を警告しない", "            if row is not None and qa_class(row, qa) == UNREFLECTED:\n", "            if False:\n", "good"),
    ("未反映と未回答を取り違える", "    return UNREFLECTED\n", "    return UNANSWERED\n", "good"),
    ("未回答の注記を出さない", "               for key, row in whole.tables[path].items() if any(n in unanswered for n in numbers.of(row, shared_only=True))}",
     "               for key, row in whole.tables[path].items() if False}", "good"),
    ("内部の番号だけの変更にも印を付ける", "            if change.status == changed_status and shown_row(name, change.before, sharer, added) == shown_row(name, change.after, sharer, added):\n",
     "            if False:\n", "good"),
    ("基準の時点の理由を作業中の版の removed.csv だけから読む", "        for _, root in versions[max(used, 1) - 1:number]:\n",
     "        for _, root in versions[number - 1:number]:\n", "since-v3"),
    ("基準の時点より前の版の理由も読む", "        for _, root in versions[max(used, 1) - 1:number]:\n",
     "        for _, root in versions[:number]:\n", "since-readded"),
    ("文の途中の番号を外して余った空白を畳まない", '        text = re.sub(r"[ \\t]{2,}", " ", text)  # 文の途中の番号を外して余った空白\n', "", "good"),
    ("基準の時点を一時ディレクトリの外に取り出す", '    with tempfile.TemporaryDirectory(prefix="screen-spec-since-") as tmp:\n        target = Path(tmp) / "docs"\n',
     '    if True:\n        target = docs.resolve().parent / "since-docs"\n', "since"),
    # ---- #1807
    ("説明の既定を読まない", "    closed = explain_closed(checker, whole)\n", "    closed = False\n", "explain-closed"),
    ("説明の既定をいつも閉じる", "    closed = explain_closed(checker, whole)\n", "    closed = True\n", "explain-open"),
    ("説明の既定の空の値を閉じると読む", "    return value == EXPLAIN_CLOSED\n", '    return value != "開く"\n', "explain-empty"),
    ("説明の既定を描画キットより先に読む", "    kit = read_kit(checker, whole)\n", "    explain_closed(checker, whole)\n    kit = read_kit(checker, whole)\n", "explain-bad-kit-unreadable"),
    ("説明の既定の誤りで止めない", "    if problem:\n        raise Refused", "    if False:\n        raise Refused", "explain-bad"),
    ("body に印を付けない", """    body_class = ' class="explain-closed"' if closed else ""\n""", '    body_class = ""\n', "explain-closed"),
    ("ボタンの文言を既定に揃えない", '    toggle = "説明を開く" if closed else "説明を閉じる"', '    toggle = "説明を閉じる"', "explain-closed"),
    # 欄だけを #stage の中へ移す（</main> は欄の後ろに残る）——順序の句だけが倒す（/code-review 2 パス目の 2 番目）
    ("分岐の欄を #stage の中に置く", '<div id="app"><main id="stage"></main><aside id="explain" aria-label="説明"></aside></div>\n<footer id="provenance"><dl>{footer}</dl></footer>\n<section id="chooser-panel" aria-label="遷移の分岐" hidden><div class="chooser-head"><strong>{html.escape(CHOOSER_HEADING)}</strong><button type="button" id="chooser-close">閉じる</button></div><div id="chooser-body"></div></section>',
     '<div id="app"><main id="stage"><section id="chooser-panel" aria-label="遷移の分岐" hidden><div class="chooser-head"><strong>{html.escape(CHOOSER_HEADING)}</strong><button type="button" id="chooser-close">閉じる</button></div><div id="chooser-body"></div></section></main><aside id="explain" aria-label="説明"></aside></div>\n<footer id="provenance"><dl>{footer}</dl></footer>', "good"),
    ("画面だけの表示の印を <head> で付けない", "<script>{VIEW_SCRIPT}</script>\n<style>{STYLE}</style>", "<style>{STYLE}</style>", "good"),
    ("分岐の欄を置かない", '<section id="chooser-panel" aria-label="遷移の分岐" hidden>', '<section id="chooser-gone" aria-label="遷移の分岐" hidden>', "good"),
    ("画面だけで開くリンクを置かない", '<a id="app-view-link" href="?{APP_VIEW}" target="_blank" rel="noopener">画面だけを新しいタブで開く</a>', "", "good"),
]
OO_MUTATIONS = [("-OO で docstring が無いと落ちる", "__doc__.splitlines()[2] if __doc__ else", "__doc__.splitlines()[2] if True else")]


def oo_problems(plugin: Path, cwd: Path) -> list[str]:
    proc = subprocess.run([sys.executable, "-I", "-OO", str(plugin / "scripts" / TARGET)], capture_output=True, text=True, cwd=cwd)
    if proc.returncode != 2 or "usage:" not in proc.stderr or "Traceback" in proc.stderr:
        return [f"-OO の引数なし: 終了 {proc.returncode}: {proc.stderr[-300:]!r}"]
    return []


# ---- references との突き合わせ

def section(markdown: str, heading: str) -> str:
    level = len(heading) - len(heading.lstrip("#"))
    start = markdown.index(heading)
    rest = markdown[start + len(heading):]
    found = re.search(rf"^#{{1,{level}}} ", rest, flags=re.MULTILINE)
    return rest[:found.start()] if found else rest


def table_cells(text: str) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] not in ("決まり", "表", "---"):
            out[cells[0]] = cells[1]
    return out


def reference_mismatches(module, mock: str, tables: str) -> list[str]:
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    output = table_cells(section(mock, "## 出力"))
    same("出力の置き場所", f"`<docs の親>/{module.OUT_DIR}/v<n>/`", output.get("出力の置き場所"))
    same("出力のファイル", f"`{module.OUT_NAME}`", output.get("出力のファイル"))
    same("見出しの注記", f"`{module.APPEARANCE_NOTE}`", output.get("見出しの注記"))
    renderers = table_cells(section(mock, "## 描き方の差し替え"))
    same("描き方の置き場所", f"`<docs の親>/{module.RENDERERS}/`（版の外）", renderers.get("置き場所"))
    same("描き方のファイルの名前", f"`<画面ID>{module.RENDERER_SUFFIX}`", renderers.get("ファイルの名前"))
    same("版の中で止める名前", f"`{module.FORBIDDEN_DIR}`", renderers.get("版の中で止める名前"))
    shown = table_cells(section(mock, "## 共有の層だけを出す"))
    for key, label in (("screens", "画面"), ("items", "項目"), ("transitions", "遷移")):
        same(f"埋め込む列（{label}）", module.SHOWN[key], re.findall(r"`([^`]+)`", shown.get(label, "")))
    same("埋め込む列（Q&A）", module.QA_SHOWN, re.findall(r"`([^`]+)`", shown.get("Q&A", "")))
    classes = re.findall(r"^\| `([^`]+)` \|", section(mock, "## 未回答・未反映"), flags=re.MULTILINE)
    same("Q&A の行の分け方", [module.UNANSWERED, module.UNREFLECTED, module.PROVISIONAL, module.REFLECTED], classes)
    kinds = re.findall(r"^\| `([^`]+)` \|", section(tables, "### 項目の種類"), flags=re.MULTILINE)
    same("一覧の種類", module.LIST in kinds and f"種類 `{module.LIST}`" in mock, True)
    split = table_cells(section(mock, "## 画面本体と説明を分けて見る（#1807）"))
    check_module = module.screens_check  # 設定の行の名前と値は検査（check-screens.py）が持ち、生成器はそれを読む
    same("説明の既定の項目", f"`{check_module.EXPLAIN_KEY}`", split.get("説明の既定の項目"))
    same("説明の既定の値", "・".join(f"`{v}`" for v in check_module.EXPLAIN_VALUES), split.get("説明の既定の値"))
    same("説明を閉じて始める値", module.EXPLAIN_CLOSED in check_module.EXPLAIN_VALUES and module.EXPLAIN_CLOSED, "閉じる")
    same("画面だけの表示", f"`{module.APP_VIEW}`", split.get("画面だけの表示"))
    same("遷移の分岐の欄の見出し", f"`{module.CHOOSER_HEADING}`", split.get("遷移の分岐の欄の見出し"))
    setting = re.search(r"^\| `([^`]+)` \| [^|]*`開く` か `閉じる`", section(tables, "## 案件ごとの設定（`settings.csv`）"), flags=re.MULTILINE)
    same("tables.md の設定の行", setting.group(1) if setting else None, check_module.EXPLAIN_KEY)
    codes = re.findall(r"^\| ([0-9]) \|", section(mock, "## 終了コード"), flags=re.MULTILINE)
    same("終了コード", codes, ["0", "1", "2", "4"])
    return problems


REFERENCE_MUTATIONS = [
    ("出力の置き場所", "| 出力の置き場所 | `<docs の親>/build/mock/v<n>/` |", "| 出力の置き場所 | `<docs の親>/build/mocks/v<n>/` |"),
    ("描き方の置き場所", "| 置き場所 | `<docs の親>/screen-spec/renderers/`（版の外） |", "| 置き場所 | `<docs の親>/renderers/`（版の外） |"),
    ("版の中で止める名前", "| 版の中で止める名前 | `renderers` |", "| 版の中で止める名前 | `renderer` |"),
    ("埋め込む列", "| 遷移 | `番号`・`遷移元`・`きっかけ`・`操作`・`条件`・", "| 遷移 | `番号`・`遷移元`・`きっかけ`・`条件`・"),
    ("埋め込む Q&A の列", "| Q&A | `No`・`質問`・`選択肢`・`推奨`・`回答`・`状態` |", "| Q&A | `No`・`質問`・`選択肢`・`推奨`・`回答`・`推奨の理由`・`状態` |"),
    ("Q&A の行の分け方", "| `未反映` | `回答` があり、", "| `回答はあるが未反映` | `回答` があり、"),
    ("説明の既定の項目", "| 説明の既定の項目 | `説明の既定` |", "| 説明の既定の項目 | `説明` |"),
    ("説明の既定の値", "| 説明の既定の値 | `開く`・`閉じる` |", "| 説明の既定の値 | `開く`・`たたむ` |"),
    ("画面だけの表示", "| 画面だけの表示 | `view=app` |", "| 画面だけの表示 | `mode=app` |"),
    ("遷移の分岐の欄の見出し", "| 遷移の分岐の欄の見出し | `遷移の分岐（モックの操作の補助。実際の画面には出ない）` |", "| 遷移の分岐の欄の見出し | `遷移の分岐` |"),
    ("見出しの注記", "| 見出しの注記 | `確かめるのは項目・操作・遷移で、見た目（色・余白・フォント）は確かめる対象ではない` |", "| 見出しの注記 | `見た目は確かめる対象ではない` |"),
]


def load(path: Path):
    import importlib.util
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("build_mock_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- 手元で回す部分（ヘッドレスの Chrome）

WALKER = r"""
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [chrome, mockPath, planPath, outPath] = process.argv.slice(2);
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const profile = mkdtempSync(join(tmpdir(), 'mock-walk-'));
const proc = spawn(chrome, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function finish(result, code) {
  writeFileSync(outPath, JSON.stringify(result, null, 1));
  try { proc.kill('SIGKILL'); } catch (e) { /* 止まっている */ }
  try { rmSync(profile, { recursive: true, force: true }); } catch (e) { /* 消せなくても結果は書いた */ }
  process.exit(code);
}
setTimeout(() => finish({ error: '時間切れ（90 秒）' }, 3), 90000);
let port = null;
for (let i = 0; i < 150 && port === null; i++) {
  const file = join(profile, 'DevToolsActivePort');
  if (existsSync(file)) port = readFileSync(file, 'utf8').split('\n')[0].trim() || null;
  if (port === null) await sleep(100);
}
if (port === null) finish({ error: 'Chrome の DevTools の口が開かない' }, 3);
const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = targets.find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
let seq = 0;
const pending = new Map();
const requests = [];
const errors = [];
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); return; }
  if (msg.method === 'Network.requestWillBeSent') requests.push(msg.params.request.url);
  if (msg.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(msg.params.exceptionDetails).slice(0, 400));
};
const send = (method, params = {}) => new Promise((resolve) => { const id = ++seq; pending.set(id, resolve); ws.send(JSON.stringify({ id, method, params })); });
await send('Network.enable');
await send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
await send('Runtime.enable');
await send('Page.enable');
// 説明の欄が画面の横に並ぶ幅（900px より広い）で開く——説明を閉じて #stage が広がることを幅で見る（#1807）
await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
const url = pathToFileURL(mockPath).href;
await send('Page.navigate', { url });
await sleep(1000);
const walker = async function (plan) {
  const wait = () => new Promise((r) => setTimeout(r, 40));
  const app = document.getElementById('app');
  const msg = () => document.getElementById('message').textContent;
  const out = { steps: [], screens: [], names: [], buttons: [], explain: [], unknown: {}, custom: {} };
  async function go(id) { location.hash = '#screen=' + encodeURIComponent(id); await wait(); await wait(); }
  async function reset() { location.hash = '#'; await wait(); }
  out.loaded = { current: app.getAttribute('data-current'), names: [...document.querySelectorAll('[data-role=screen-name]')].map((n) => n.textContent) };
  for (const s of plan.screens) {
    await reset();
    await go(s);
    out.screens.push({ id: s, current: app.getAttribute('data-current'),
      heads: [...document.querySelectorAll('[data-role=screen-name]')].map((n) => n.textContent),
      dialog: document.querySelector(`[data-dialog="${s}"]`) !== null,
      tabSelected: document.querySelector(`[data-tab="${s}"][aria-selected="true"]`) !== null,
      tables: document.querySelectorAll('table.mock-list').length,
      inputs: document.querySelectorAll('input[data-item]').length,
      proseLinks: [...document.querySelectorAll('[data-role=prose-link]')].map((a) => a.getAttribute('href')) });
    out.names.push(...[...document.querySelectorAll('[data-role=screen-name]')].map((n) => n.textContent));
    out.buttons.push(...[...document.querySelectorAll('[data-role=button]')].map((n) => n.textContent));
    out.explain.push(document.getElementById('explain').textContent);
  }
  for (const t of plan.transitions) {
    await reset();
    await go(t.from);
    const before = window.screenSpecMock.history.length;
    const node = document.querySelector(`[data-trigger="${t.trigger}"]`) || document.querySelector(`[data-item="${t.trigger}"]`);
    const step = { id: t.id, found: node !== null };
    if (node) {
      const box = node.getBoundingClientRect();
      step.size = box.width * box.height;
      node.click();
      await wait(); await wait();
      const choice = document.querySelector(`button[data-transition="${t.id}"]`);
      if (choice) { step.chose = true; choice.click(); await wait(); await wait(); }
      const hist = window.screenSpecMock.history;
      step.current = app.getAttribute('data-current');
      step.last = hist.length > before ? hist[hist.length - 1]['番号'] : null;
      step.historyShown = [...document.querySelectorAll('[data-role=history] [data-transition]')].map((n) => n.getAttribute('data-transition'));
    }
    out.steps.push(step);
  }
  for (const b of plan.untriggered) {
    await reset();
    await go(b.screen);
    const node = document.querySelector(`[data-item="${b.item}"]`);
    if (node) { node.click(); await wait(); }
    out.unknown[b.item] = { found: node !== null, grey: node ? node.classList.contains('no-transition') : null, message: msg(),
      current: app.getAttribute('data-current') };
  }
  await reset();
  await go(plan.screens[0]);
  window.screenSpecMock.follow('T-NOT-IN-TABLE');
  await wait();
  out.unknown.call = msg();
  location.hash = '#screen=S-NOT-IN-TABLE';
  await wait(); await wait();
  out.unknown.screen = msg();
  await reset();
  await go(plan.hover.screen);
  const hovered = document.querySelector(`[data-item="${plan.hover.item}"]`);
  hovered.dispatchEvent(new MouseEvent('mouseenter'));
  await wait();
  out.hover = document.getElementById('explain').textContent;
  await reset();
  await go(plan.custom.screen);
  out.custom.drawn = document.querySelector(plan.custom.selector) !== null;
  out.custom.errors = [...document.querySelectorAll('.renderer-error')].map((n) => n.textContent).join(' / ');
  out.custom.text = (document.querySelector(plan.custom.selector) || {}).textContent || null;
  const own = document.querySelector(`[data-item="${plan.custom.item}"]`);
  out.custom.button = own ? own.textContent : null;
  if (own) { own.click(); await wait(); await wait(); }
  out.custom.current = app.getAttribute('data-current');
  await reset();
  await go(plan.input.screen);
  const field = document.querySelector(`input[data-item="${plan.input.item}"]`);
  if (field) { field.click(); field.value = '入れた'; field.dispatchEvent(new Event('input')); await wait(); await wait(); }
  out.input = { found: field !== null, current: app.getAttribute('data-current'), value: field ? field.value : null };
  await reset();
  await go(plan.dialogCycle);
  out.dialogCycle = [...document.querySelectorAll(`[data-screen="${plan.dialogCycle}"]`)].length;
  await reset();
  await go(plan.cycle);
  out.cycle = { current: app.getAttribute('data-current'), heads: [...document.querySelectorAll('[data-role=screen-name]')].map((n) => n.textContent) };
  await reset();
  location.hash = '#screen=%E0';
  await wait(); await wait();
  out.badHash = msg();
  await reset();
  await go('S-005');
  out.broken = [...document.querySelectorAll('.renderer-error')].map((n) => n.textContent).join(' / ');
  out.brokenDefault = document.querySelector('[data-item="I-050"]') !== null;
  // ---- #1096: レビュー会の進め方・差分の印・未回答の注記・消したもの・未反映
  out.agenda = [];
  for (const a of plan.agenda) {
    await reset();
    await go(a.from);
    const q = document.querySelector(`button.agenda-question[data-question="${a.no}"]`);
    if (q) { q.click(); await wait(); await wait(); }
    out.agenda.push({ no: a.no, found: q !== null, from: a.from, current: app.getAttribute('data-current'), message: msg() });
  }
  const headMarks = () => [...document.querySelectorAll('.screen-head .diff-mark')].map((n) => n.textContent);
  out.marks = {};
  for (const k of plan.markScreens) { await reset(); await go(k); out.marks[k] = headMarks(); }
  await reset();
  await go(plan.changedItem.screen);
  out.itemMark = [...document.querySelectorAll(`.diff-mark[data-diff-table="items"][data-diff-key="${plan.changedItem.item}"]`)].map((n) => n.textContent);
  out.transitionMark = [...document.querySelectorAll(`.diff-mark[data-diff-table="transitions"][data-diff-key="${plan.changedItem.transition}"]`)].map((n) => n.textContent);
  out.changesExplain = [...document.querySelectorAll('[data-role=changes] li')].map((n) => n.textContent);
  out.pending = {};
  for (const pnd of plan.pending) {
    await reset();
    await go(pnd.screen);
    out.pending[pnd.item] = [...document.querySelectorAll(`.pending-note[data-pending="${pnd.item}"]`)].map((n) => n.textContent).join(' / ');
  }
  await reset();
  await go(plan.hover.screen);
  document.querySelector(`[data-item="${plan.hover.item}"]`).dispatchEvent(new MouseEvent('mouseenter'));
  await wait();
  out.hoverPending = document.getElementById('explain').textContent;
  out.removed = {};
  for (const r of plan.removed) {
    await reset();
    const b = document.querySelector(`button.removed-entry[data-removed="${r.key}"][data-diff-of="${r.of}"]`);
    if (b) { b.click(); await wait(); }
    out.removed[r.key] = { found: b !== null, explain: document.getElementById('explain').textContent };
  }
  await reset();
  await go(plan.unreflected.screen);
  out.unreflected = [...document.querySelectorAll('[data-role=unreflected] li')].map((n) => n.textContent).join(' / ');
  out.unansweredExplain = {};
  await reset();
  await go(plan.unansweredScreen);
  out.unansweredExplain = [...document.querySelectorAll('[data-role=unanswered] li')].map((n) => n.textContent).join(' / ');
  out.picker = [...document.querySelectorAll('#screen-picker option')].map((n) => n.textContent);
  out.provenance = document.getElementById('provenance').textContent;
  out.text = document.body.innerText;
  // ---- #1807: 説明の開閉・画面だけで開くリンク・遷移の分岐の欄・data-current-screen
  const stage = document.getElementById('stage');
  const visible = (sel) => [...document.querySelectorAll(sel)].some((n) => n.getClientRects().length > 0);
  const parts = () => Object.fromEntries(['#explain', '#provenance', '#agenda', '#removed'].map((s) => [s, visible(s)]));
  const widths = () => ({ stage: Math.round(stage.getBoundingClientRect().width), app: Math.round(app.getBoundingClientRect().width) });
  const toggle = document.getElementById('explain-toggle');
  await reset(); await go(plan.split.screen);
  out.split = { before: { parts: parts(), ...widths(), label: toggle.textContent } };
  toggle.click(); await wait();
  out.split.closed = { parts: parts(), ...widths(), label: toggle.textContent };
  await go(plan.split.next);
  out.split.moved = { parts: parts(), ...widths(), current: app.getAttribute('data-current') };
  toggle.click(); await wait();
  out.split.reopened = { parts: parts(), ...widths(), label: toggle.textContent };
  const link = document.getElementById('app-view-link');
  out.appLink = [];
  for (const s of plan.screens) { await reset(); await go(s); out.appLink.push({ id: s, href: link.getAttribute('href'), target: link.getAttribute('target') }); }
  await reset(); await go(plan.linkFollow.from);
  const linkNode = document.querySelector(`[data-trigger="${plan.linkFollow.trigger}"]`) || document.querySelector(`[data-item="${plan.linkFollow.trigger}"]`);
  if (linkNode) { linkNode.click(); await wait(); await wait(); }
  out.appLinkAfter = { current: app.getAttribute('data-current'), href: link.getAttribute('href') };
  const panel = document.getElementById('chooser-panel');
  const trig = () => document.querySelector(`[data-trigger="${plan.branch.trigger}"]`) || document.querySelector(`[data-item="${plan.branch.trigger}"]`);
  const inPanel = () => panel.querySelectorAll('[data-role=chooser]').length;
  await reset(); await go(plan.branch.screen);
  out.chooser = { closedAtStart: panel.hidden && !visible('#chooser-panel') };
  trig().click(); await wait();
  out.chooser.inStage = stage.querySelectorAll('[data-role=chooser], button[data-transition]').length;
  out.chooser.inPanel = inPanel();
  out.chooser.shown = !panel.hidden && visible('#chooser-panel');
  out.chooser.heading = (panel.querySelector('.chooser-head strong') || {}).textContent || null;
  out.chooser.choices = [...panel.querySelectorAll('button[data-transition]')].map((b) => b.getAttribute('data-transition'));
  out.chooser.focused = document.activeElement ? document.activeElement.getAttribute('data-transition') : null;
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await wait();
  out.chooser.byEscape = panel.hidden && inPanel() === 0 && document.activeElement === trig();
  trig().click(); await wait();
  trig().click(); await wait();
  out.chooser.again = inPanel();
  const none = document.querySelector(`[data-item="${plan.branch.none}"]`);
  out.chooser.byNone = null;
  if (none) { none.click(); await wait(); out.chooser.byNone = panel.hidden && inPanel() === 0; trig().click(); await wait(); }
  document.getElementById('chooser-close').click(); await wait();
  out.chooser.byButton = panel.hidden && inPanel() === 0 && !visible('#chooser-panel');
  trig().click(); await wait();
  location.hash = '#screen=S-NOT-IN-TABLE'; await wait(); await wait();
  out.chooser.byHash = panel.hidden && inPanel() === 0;
  await reset(); await go(plan.branch.screen);
  trig().click(); await wait();
  const pick = panel.querySelector(`button[data-transition="${plan.branch.ids[0]}"]`);
  if (pick) { pick.click(); await wait(); await wait(); }
  out.chooser.chosen = { found: pick !== null, current: app.getAttribute('data-current'), closed: panel.hidden && inPanel() === 0 };
  out.currentScreen = [];
  for (const s of plan.screens) { await reset(); await go(s); out.currentScreen.push({ id: s, attr: stage.getAttribute('data-current-screen') }); }
  return out;
};
// 画面だけの表示（?view=app。#1807）——同じモックを問い合わせつきで開き直して踏む
const appWalker = async function (plan) {
  const wait = () => new Promise((r) => setTimeout(r, 40));
  const app = document.getElementById('app');
  const visible = (sel) => [...document.querySelectorAll(sel)].some((n) => n.getClientRects().length > 0);
  const out = { current: app.getAttribute('data-current'), body: document.documentElement.className,
    present: Object.fromEntries(plan.appView.hidden.map((s) => [s, document.querySelectorAll(s).length])),
    shown: Object.fromEntries(plan.appView.hidden.map((s) => [s, visible(s)])), stage: visible('#stage [data-role=screen-name]') };
  const panel = document.getElementById('chooser-panel');
  location.hash = '#screen=' + encodeURIComponent(plan.branch.screen); await wait(); await wait();
  const trig = document.querySelector(`[data-trigger="${plan.branch.trigger}"]`) || document.querySelector(`[data-item="${plan.branch.trigger}"]`);
  if (trig) { trig.click(); await wait(); }
  out.panelShown = !panel.hidden && visible('#chooser-panel');
  const pick = panel.querySelector(`button[data-transition="${plan.branch.ids[0]}"]`);
  if (pick) { pick.click(); await wait(); await wait(); }
  out.chosen = app.getAttribute('data-current');
  location.hash = '#screen=S-NOT-IN-TABLE'; await wait(); await wait();
  const m = document.getElementById('message');
  out.message = { text: m.textContent, shown: m.getClientRects().length > 0 };
  return out;
};
const evaluated = await send('Runtime.evaluate', { expression: `(${walker.toString()})(${JSON.stringify(plan)})`, awaitPromise: true, returnByValue: true });
if (evaluated.result.exceptionDetails) finish({ error: '踏む途中で例外: ' + JSON.stringify(evaluated.result.exceptionDetails).slice(0, 800) }, 3);
const result = evaluated.result.result.value;
await send('Page.navigate', { url: url + '?view=app#screen=' + encodeURIComponent(plan.appView.screen) });
await sleep(1000);
const viewed = await send('Runtime.evaluate', { expression: `(${appWalker.toString()})(${JSON.stringify(plan)})`, awaitPromise: true, returnByValue: true });
if (viewed.result.exceptionDetails) finish({ error: '画面だけの表示を踏む途中で例外: ' + JSON.stringify(viewed.result.exceptionDetails).slice(0, 800) }, 3);
result.appView = viewed.result.result.value;
result.url = url;
result.requests = requests;
result.errors = errors;
finish(result, 0);
"""


def find_chrome() -> str | None:
    named = os.environ.get("SCREEN_SPEC_CHROME")
    if named:
        return named if Path(named).is_file() else None
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if Path(mac).is_file():
        return mac
    return shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


# 手元で回す部分の陽性対照: 本体を壊したモックでは、名指しした行が NG になる（踏み方が壊れていれば緑のまま——それを落とす）
BROWSER_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("履歴に積まない", "    history.push(t);\n", "", "遷移 T-001"),
    ("D- を外さない", "        if not self.internal.search(value):\n            return value\n", "        return value\n", "説明の欄に D- の番号が出ない"),
    ("外の画像を読む", '<div id="message" role="status"></div>', '<div id="message" role="status"></div><img src="https://example.invalid/x.png" alt="">',
     "file: のほかの要求が 0 件"),
    ("dialog を重ねない", '      if (screens[k]["種別"] === DATA.tabKind || overlaid[k]) return;\n', "      return;\n", "#screen=S-004（dialog）"),
    ("ボタンのほかの項目を押せない", '      if (byTrigger[item["番号"]]) { shown.className = "clickable-item"; trigger(item, shown); }\n', "", "遷移 T-010"),
    ("入れ子のタブで道筋を選ばない", '      var chosen = inPath ? inPath : (', '      var chosen = false ? inPath : (', "#screen=S-007"),
    ("描き方を 1 つの script に置く", '    blocks = ["<script>window.screenSpecRenderers = {};</script>"]\n',
     '    blocks = ["<script>window.screenSpecRenderers = {};"]\n', "ほかの描き方（S-008）は効く"),
    ("読み込めない描き方を黙る", "    if (!custom && DATA.renderers.indexOf(id) >= 0) {\n", "    if (false) {\n", "その画面に失敗を出して"),
    ("ボタンでない項目もボタンにする", '        if (it["種類"] !== K.button) return el("span", {"class": "renderer-error"}, "ボタンでない項目: " + number);\n', "", "描き方の差し替え（S-008）"),
    ("親画面の巡りで止まらない", ' && screens[k]["親画面"] === id && !drawn[k]; });', ' && screens[k]["親画面"] === id; });', "親画面が巡るタブ"),
    ("入力欄を押すと遷移する", '        row.appendChild(trigger(item, go, "data-trigger"));\n', '        row.appendChild(trigger(item, go, "data-trigger")); trigger(item, input);\n', "入力の項目（I-020"),
    ("巡る dialog の根を重ねる", "    overlaid[base] = true;", "    overlaid[base] = false;", "親画面が巡る dialog"),
    ("列の無い一覧に行を持たせない", '    if (!columns.length) row.appendChild(el("td", null, item["項目名"]));', "", "遷移 T-014"),
    ("壊れたハッシュで落ちる", "      try { id = decodeURIComponent(found[1]); } catch (e) { say(\"画面が表に無い: \" + found[1]); return; }",
     "      id = decodeURIComponent(found[1]);", "壊れた #screen="),
    ("遷移の無いボタンで黙る", '      if (!list.length) { say("遷移が表に無い: "', '      if (!list.length) { say("" + ', "遷移の無いボタン I-060"),
    # ---- #1096
    ("質問を選んでも飛ばない", "        if (a.screens.length) open(a.screens[0]); else say(", "        if (false) open(a.screens[0]); else say(", "レビュー会の進め方の質問"),
    ("画面の見出しに差分の印を描かない", '    markNodes("screens", id).forEach(function (n) { head.appendChild(n); });\n', "", "見出しに前の版からの印"),
    ("項目の注記を描かない", "        drawnItems.forEach(function (d) { var n = notes(d); if (n) box.appendChild(n); });\n", "", "推奨案（A）で描いている"),
    ("消したものを選んでも出さない", '        b.addEventListener("click", function () { drawRemoved(d, r); });\n', "", "消したもの（前の版から"),
    ("推奨なしを推奨案と出す", '    return (r && r !== W.noRecommendation ? "推奨案（"', '    return (r ? "推奨案（"', "推奨なしの質問"),
    ("未反映の行を説明の欄に出さない", "    if (unreflected.length) {\n", "    if (false) {\n", "回答はあるが未反映の行"),
    # ---- #1807
    ("説明の開閉で隠さない", "body.explain-closed #explain, body.explain-closed #provenance, body.explain-closed #agenda, body.explain-closed #removed { display: none; }\n",
     "", "説明を閉じるを押すと"),
    ("説明を閉じても幅を広げない", "body.explain-closed #app, html.view-app #app {", "html.view-app #app {", "説明を閉じるを押すと"),
    ("分岐の選びを画面の中に出す", "      chooserBody.appendChild(chooser);  //", "      (node.closest(\"table\") || node).after(chooser);  //", "#stage の外の欄"),
    ("分岐の欄の中身を入れ替えない", "      closeChooser();  // 前のきっかけの選びを残さない", "      // 前のきっかけの選びを残さない", "押し直しても選びは 1 つ"),
    ("分岐の欄を閉じるで閉じない", 'document.getElementById("chooser-close").addEventListener("click", dismissChooser);', "", "「閉じる」で閉じる"),
    ("分岐の欄でフォーカスを動かさない", '      chooser.querySelector("button").focus();', "", "最初の選びにフォーカス"),
    ("Escape で分岐の欄を閉じない", 'if (e.key === "Escape" && !chooserPanel.hidden) dismissChooser();', "", "Escape で閉じ"),
    ("閉じたらフォーカスを戻さない", "    if (back && document.contains(back)) back.focus();", "", "Escape で閉じ"),
    ("ハッシュの書き換えで分岐の欄を閉じない", "    closeChooser();\n    var found", "    var found", "ハッシュの書き換え"),
    ("data-current-screen を付けない", '    stage.setAttribute("data-current-screen", id);', "", "data-current-screen"),
    ("画面だけのリンクを書き換えない", "    if (appLink) appLink.setAttribute(", "    if (false) appLink.setAttribute(", "画面だけを新しいタブで開くリンク"),
    ("?view=app を見ない", """'document.documentElement.classList.add("view-app");'""", "'void 0;'", "?view=app で開くと"),
    ("?view=app で差分の印を隠さない", "html.view-app .pending-note, html.view-app .diff-mark { display: none; }", "html.view-app .pending-note { display: none; }",
     "?view=app で開くと"),
    ("?view=app で印の入れ物を残す", "html.view-app .item-notes, html.view-app .pending-note", "html.view-app .pending-note", "?view=app で開くと"),
    ("?view=app で画面の ID と種別を出す", "html.view-app .screen-head .meta, html.view-app .item-notes", "html.view-app .item-notes", "?view=app で開くと"),
    ("前のきっかけの選びを残す", "      closeChooser();  // 前のきっかけの選びを残さない", "      // 前のきっかけの選びを残さない", "遷移の無いきっかけを押すと分岐の欄が閉じる"),
    ("?view=app で #message も隠す", "html.view-app .pending-note, html.view-app .diff-mark { display: none; }",
     "html.view-app .pending-note, html.view-app .diff-mark, html.view-app #message { display: none; }", "#message が見える"),
]


def walk(plugin: Path, sibling: Path, work: Path, chrome: str, node: str) -> tuple[list[tuple[str, bool, str]] | None, str]:
    files = after_review()  # 前の版（v1）からの差分と、基準の時点（review-1）からの差分の両方を持つ
    # 分岐のあるきっかけ（S-002 の I-021）と同じ画面に、遷移の無いボタンを 1 つ置く（#1807——欄を開いたまま押すと閉じる）
    files["docs/v2/" + DATA + "screen-items.csv"] += "I-029,S-002,操作,9,下書きに保存,ボタン,,,,,,,,F-002\n"
    screens = merged_rows(files, 2, "screens.csv")
    items = merged_rows(files, 2, "screen-items.csv")
    transitions = merged_rows(files, 2, "transitions.csv")
    triggered = {t["きっかけ"] for t in transitions.values()}
    plan = {
        "screens": [k for k in screens if k not in CYCLE + DIALOG_CYCLE],
        "cycle": CYCLE[0],
        "dialogCycle": DIALOG_CYCLE[0],
        "input": {"screen": "S-002", "item": "I-020"},
        "transitions": [{"id": k, "from": t["遷移元"], "trigger": t["きっかけ"], "to": t["遷移先"]} for k, t in transitions.items()],
        "untriggered": [{"screen": i["画面ID"], "item": k} for k, i in items.items() if i["種類"] == "ボタン" and k not in triggered],
        "hover": {"screen": "S-002", "item": "I-021"},
        "custom": {"screen": "S-008", "selector": ".custom-layout", "item": "I-080"},
    }
    shared, _ = merged_qa(files, 2)
    refs = {key: [n for n in numbers_of(row) + [n for i in items.values() if i["画面ID"] == key for n in numbers_of(i)]
                  + [n for t in transitions.values() if t["遷移元"] == key for n in numbers_of(t)]] for key, row in screens.items()}
    agenda = [(no, [k for k, f in refs.items() if no in f]) for no, row in shared.items() if row["状態"] != "反映済み"]
    plan["agenda"] = [{"no": no, "to": where[0], "from": next(k for k in plan["screens"] if k not in where)} for no, where in agenda if where]
    plan["markScreens"] = ["S-001", "S-002", "S-008"]
    plan["changedItem"] = {"screen": "S-003", "item": "I-031", "transition": "T-005"}
    plan["pending"] = [{"screen": "S-001", "item": "I-010"}, {"screen": "S-002", "item": "I-020"}]
    plan["removed"] = [{"key": "T-015", "of": "version"}, {"key": "T-013", "of": "since"}]
    plan["unreflected"] = {"screen": "S-006"}
    plan["unansweredScreen"] = "S-002"
    # #1807: 条件で分かれるきっかけ（遷移が 2 つ以上）と、分かれないきっかけ
    by_trigger: dict[tuple[str, str], list[str]] = {}
    for key, t in transitions.items():
        by_trigger.setdefault((t["遷移元"], t["きっかけ"]), []).append(key)
    (branch_from, branch_trigger), branch_ids = next((k, v) for k, v in by_trigger.items() if len(v) > 1)
    plan["branch"] = {"screen": branch_from, "trigger": branch_trigger, "ids": branch_ids, "none": "I-029"}
    single = next(v[0] for (f, _), v in by_trigger.items() if len(v) == 1 and transitions[v[0]]["遷移先"] != f and f == "S-001")
    plan["linkFollow"] = {"from": "S-001", "trigger": transitions[single]["きっかけ"], "to": transitions[single]["遷移先"]}
    plan["split"] = {"screen": "S-001", "next": "S-003"}
    plan["appView"] = {"screen": "S-002", "hidden": ["header.bar", "#agenda", "#removed", "#explain", "#provenance", ".screen-head .meta", ".item-notes", ".pending-note", ".diff-mark"]}
    case = ("browser", files, ("since", base_files()), ["--since", "review-1"], 0, "build/mock/v2/index.html", "書いた:")
    result = run_one(plugin, sibling, work, case)
    if result["code"] != 0:
        return None, f"生成に失敗した: {result['out']}"
    mock = result["repo"] / "build" / "mock" / "v2" / "index.html"
    (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    (work / "walk.mjs").write_text(WALKER, encoding="utf-8")
    proc = subprocess.run([node, str(work / "walk.mjs"), chrome, str(mock), str(work / "plan.json"), str(work / "out.json")],
                          capture_output=True, text=True, timeout=150)
    try:
        out = json.loads((work / "out.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, f"踏めなかった（node の終了 {proc.returncode}）: {proc.stderr[-800:]}"
    if "error" in out:
        return None, f"踏めなかった: {out['error']}"
    names = {r["画面名"] for r in screens.values()}
    buttons = {r["項目名"] for r in items.values() if r["種類"] == "ボタン"}
    rows: list[tuple[str, bool, str]] = []

    def row(what: str, ok: bool, detail: str = "") -> None:
        rows.append((what, bool(ok), detail))

    row("開いた URL が file:// で、file: のほかの要求が 0 件（ネットワークを切って開いた）",
        out["url"].startswith("file://") and all(u.startswith("file:") for u in out["requests"]),
        f"要求 {len(out['requests'])} 件: " + ", ".join(sorted({u.split(':', 1)[0] for u in out['requests']})))
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    # 開くのは 2 回（そのままと ?view=app。#1807）——構文の誤りのある描き方は開くたびに 1 度
    row("構文の誤りのある描き方（S-005）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 2, "; ".join(out["errors"])[:300])
    row("ハッシュ無しで開くと入口（種別 top）の画面が出る", out["loaded"]["current"] == "S-001", str(out["loaded"]))
    for step in out["steps"]:
        t = transitions[step["id"]]
        ok = step["found"] and step.get("size", 0) > 0 and step.get("current") == t["遷移先"] and step.get("last") == step["id"] and step["id"] in step.get("historyShown", [])
        row(f"遷移 {step['id']}（{t['遷移元']} の {t['きっかけ']} → {t['遷移先']}）を踏めて、履歴に出る"
            + ("（条件で分かれるので選んだ）" if step.get("chose") else ""), ok, json.dumps(step, ensure_ascii=False))
    for screen in out["screens"]:
        kind = screens[screen["id"]]["種別"]
        ok = screen["current"] == screen["id"] and screens[screen["id"]]["画面名"] in screen["heads"]
        if kind == "dialog":
            ok = ok and screen["dialog"]
        if kind == "tab":
            ok = ok and screen["tabSelected"]
        row(f"#screen={screen['id']}（{kind}）で開くとその画面が出る", ok,
            json.dumps({k: screen[k] for k in ("current", "heads", "dialog", "tabSelected")}, ensure_ascii=False))
    by_id = {s["id"]: s for s in out["screens"]}
    row("list の画面（S-001）に一覧の表が描かれる", by_id["S-001"]["tables"] >= 1)
    row("form の画面（S-002）に入力欄が描かれる", by_id["S-002"]["inputs"] >= 1)
    row("描かれた画面名がすべて表の中にある", set(out["names"]) <= names, str(sorted(set(out["names"]) - names)))
    row("描かれたボタン名がすべて表の中にある", set(out["buttons"]) <= buttons, str(sorted(set(out["buttons"]) - buttons)))
    row("説明の欄に D- の番号が出ない", not any(re.search(r"D-(?:[A-Z]-)?[0-9]{3}", e) for e in out["explain"] + [out["text"]]))
    row("説明の欄に目的と背景・できること・主たる利用者・項目の中身・根拠が出る",
        all(w in out["explain"][0] for w in ("受注を探す", "一覧と絞り込み", "担当者", "受注した日", "Q-R-001")))
    row("散文の節へのリンクが出る", "../../../docs/v1/requirements/screens/order-list.md" in by_id["S-001"]["proseLinks"])
    for item, seen in out["unknown"].items():
        if item in ("call", "screen"):
            continue
        row(f"遷移の無いボタン {item} は灰色で、押すと「遷移が表に無い」", seen["found"] and seen["grey"] and "遷移が表に無い" in seen["message"],
            json.dumps(seen, ensure_ascii=False))
    row("表に無い遷移を呼ぶと「遷移が表に無い」", "遷移が表に無い" in out["unknown"]["call"], out["unknown"]["call"])
    row("表に無い画面を #screen= で開くと「画面が表に無い」", "画面が表に無い" in out["unknown"]["screen"], out["unknown"]["screen"])
    row("ボタンにカーソルを当てると遷移の番号・条件・根拠が出る",
        all(w in out["hover"] for w in ("T-003", "T-004", "入力チェックが通ったとき", "F-002")) and "D-S-" not in out["hover"], out["hover"][:200])
    row("描き方の差し替え（S-008）で描かれ、ctx.button のボタンで遷移できる",
        out["custom"]["drawn"] and out["custom"]["button"] == "一覧へ戻る" and out["custom"]["current"] == "S-001"
        and "ボタンでない項目: I-081" in out["custom"]["errors"],
        json.dumps(out["custom"], ensure_ascii=False))
    row("構文の誤りのある描き方（S-005）はその画面に失敗を出して既定の描き方で描き、ほかの描き方（S-008）は効く",
        "S-005.js を読み込めない" in out["broken"] and out["brokenDefault"] and out["custom"]["drawn"], out["broken"][:200])
    row("親画面が巡るタブ（S-090・S-091。検査の違反）を開いても落ちず、その画面が描かれる",
        out["cycle"]["current"] == "S-090" and "巡る A" in out["cycle"]["heads"], json.dumps(out["cycle"], ensure_ascii=False))
    row("入力の項目（I-020。遷移の きっかけ）の欄を押しても遷移せず、値を入れられる",
        out["input"]["found"] and out["input"]["current"] == "S-002" and out["input"]["value"] == "入れた", json.dumps(out["input"], ensure_ascii=False))
    row("親画面が巡る dialog（S-092・S-093）を開いても、同じ画面を 2 度描かない", out["dialogCycle"] == 1, str(out["dialogCycle"]))
    row("壊れた #screen=（%E0）で開くと「画面が表に無い」", "画面が表に無い" in out["badHash"], out["badHash"])
    row("何で作ったかの印が見える", all(w in out["provenance"] for w in ("v2", "コミット", "signoff/v2/req-1", "screen-spec ")), out["provenance"][:300])
    # ---- #1096
    row("レビュー会の進め方に、未反映でない質問が全部ある（画面に掛かるもの）", [a["no"] for a in out["agenda"]] == [a["no"] for a in plan["agenda"]] and plan["agenda"],
        str([a["no"] for a in out["agenda"]]))
    for got, want in zip(out["agenda"], plan["agenda"]):
        row(f"レビュー会の進め方の質問 {want['no']} を選ぶと、その質問の画面 {want['to']} に飛ぶ（{want['from']} から）",
            got["found"] and got["current"] == want["to"], json.dumps(got, ensure_ascii=False))
    row("変えた画面（S-002）の見出しに前の版からの印と根拠 Q-R-002 が出る",
        any("前の版（v1）から 変更" in m and "Q-R-002" in m for m in out["marks"]["S-002"]) and not any("D-" in m for m in out["marks"]["S-002"]),
        str(out["marks"]["S-002"]))
    row("変わっていない画面（S-001）の見出しに差分の印が無い", out["marks"]["S-001"] == [], str(out["marks"]["S-001"]))
    row("S-008 の見出しに、前の版からの追加と基準の時点からの変更（根拠 Q-R-006）の印が出る",
        any("前の版（v1）から 追加" in m for m in out["marks"]["S-008"])
        and any("基準の時点 review-1" in m and "変更" in m and "Q-R-006" in m for m in out["marks"]["S-008"]), str(out["marks"]["S-008"]))
    row("変えた項目（I-031）と遷移（T-005）に印が出て、説明の欄の「変わったもの」にも出る",
        any("変更" in m for m in out["itemMark"]) and any("遷移 T-005" in m and "変更" in m for m in out["transitionMark"])
        and any("項目 I-031" in c for c in out["changesExplain"]) and any("遷移 T-005" in c for c in out["changesExplain"]),
        json.dumps([out["itemMark"], out["transitionMark"], out["changesExplain"]], ensure_ascii=False)[:300])
    row("未回答の質問に掛かる項目（I-010）に「推奨案（A）で描いている。Q-R-001 は未回答」が出る",
        "推奨案（A）で描いている。Q-R-001 は未回答" in out["pending"]["I-010"], out["pending"]["I-010"])
    row("推奨なしの質問に掛かる項目（I-020）に「推奨なし（表の値で描いている）。Q-R-005 は未回答」が出る",
        "推奨なし（表の値で描いている）。Q-R-005 は未回答" in out["pending"]["I-020"], out["pending"]["I-020"])
    row("未回答の質問に掛かる遷移（T-003）の注記が、ボタンにカーソルを当てると出る",
        "推奨案（B）で描いている。Q-R-003 は未回答" in out["hoverPending"], out["hoverPending"][:300])
    row("消したもの（前の版から T-015）を選ぶと、理由と根拠が説明の欄に出る",
        out["removed"]["T-015"]["found"] and "使わなくなった（Q-R-002）" in out["removed"]["T-015"]["explain"], out["removed"]["T-015"]["explain"][:200])
    row("消したもの（基準の時点から T-013）を選ぶと、理由と根拠が説明の欄に出る",
        out["removed"]["T-013"]["found"] and "会で外した（Q-R-006）" in out["removed"]["T-013"]["explain"]
        and "基準の時点" in out["removed"]["T-013"]["explain"], out["removed"]["T-013"]["explain"][:200])
    row("回答はあるが未反映の行（Q-R-004）が、その画面（S-006）の説明の欄に出る", "Q-R-004" in out["unreflected"], out["unreflected"])
    row("その画面（S-002）に掛かる未回答の Q&A が説明の欄に出る（反映済みの Q-R-002 は出ない）",
        "Q-R-003" in out["unansweredExplain"] and "Q-R-005" in out["unansweredExplain"] and "Q-R-002" not in out["unansweredExplain"], out["unansweredExplain"])
    row("画面の選択に差分の印が出る（S-002 は変更、S-001 は無し）",
        any(o.startswith("［変更］S-002") for o in out["picker"]) and any(o.startswith("S-001 ") for o in out["picker"]), str(out["picker"][:4]))
    # ---- #1807
    split = out["split"]
    four = ("#explain", "#provenance", "#agenda", "#removed")
    row("説明を閉じるを押すと #explain・#provenance・#agenda・#removed が見えなくなり、#stage が #app の幅いっぱいになる",
        all(split["before"]["parts"][k] for k in four) and not any(split["closed"]["parts"][k] for k in four)
        and split["closed"]["stage"] > split["before"]["stage"] and split["closed"]["stage"] >= split["closed"]["app"] - 33
        and split["before"]["label"] == "説明を閉じる" and split["closed"]["label"] == "説明を開く",
        json.dumps(split, ensure_ascii=False)[:400])
    row("説明を閉じたまま画面を変えても閉じたまま", split["moved"]["current"] == plan["split"]["next"] and not any(split["moved"]["parts"][k] for k in four)
        and split["moved"]["stage"] >= split["moved"]["app"] - 33, json.dumps(split["moved"], ensure_ascii=False))
    row("説明を開くを押すと元に戻る", all(split["reopened"]["parts"][k] for k in four) and split["reopened"]["stage"] < split["reopened"]["app"] - 33
        and split["reopened"]["label"] == "説明を閉じる", json.dumps(split["reopened"], ensure_ascii=False))
    bad_links = [a for a in out["appLink"] if a["href"] != "?view=app#screen=" + a["id"] or a["target"] != "_blank"]
    row("画面だけを新しいタブで開くリンクが、どの画面でもいまの画面を ?view=app で指す", not bad_links and out["appLink"], json.dumps(bad_links, ensure_ascii=False)[:300])
    row("遷移した後の画面だけを新しいタブで開くリンクが、行き先の画面を指す",
        out["appLinkAfter"]["current"] == plan["linkFollow"]["to"] and out["appLinkAfter"]["href"] == "?view=app#screen=" + plan["linkFollow"]["to"],
        json.dumps(out["appLinkAfter"], ensure_ascii=False))
    ch = out["chooser"]
    row(f"条件で分かれるきっかけ（{plan['branch']['trigger']}）を押すと、分岐の選びが #stage の外の欄に出て #stage の中には出ない",
        ch["closedAtStart"] and ch["inStage"] == 0 and ch["inPanel"] == 1 and ch["shown"] and ch["choices"] == plan["branch"]["ids"]
        and ch["heading"] == "遷移の分岐（モックの操作の補助。実際の画面には出ない）", json.dumps(ch, ensure_ascii=False)[:400])
    row("分岐の欄を開くと最初の選びにフォーカスが移る（キーボードで次に選べる）", ch["focused"] == plan["branch"]["ids"][0], str(ch["focused"]))
    row("分岐の欄は Escape で閉じ、押したきっかけにフォーカスが戻る", ch["byEscape"], str(ch["byEscape"]))
    row("分岐の欄は 1 つで、押し直しても選びは 1 つ", ch["again"] == 1, str(ch["again"]))
    row("分岐の欄を開いたまま遷移の無いきっかけを押すと分岐の欄が閉じる", ch["byNone"] is True, str(ch["byNone"]))
    row("分岐の欄は「閉じる」で閉じる", ch["byButton"], str(ch["byButton"]))
    row("分岐の欄はハッシュの書き換え（表に無い画面でも）で閉じる", ch["byHash"], str(ch["byHash"]))
    row("分岐を選ぶと遷移して欄は閉じる", ch["chosen"]["found"] and ch["chosen"]["closed"] and ch["chosen"]["current"] == transitions[plan["branch"]["ids"][0]]["遷移先"],
        json.dumps(ch["chosen"], ensure_ascii=False))
    bad_current = [c for c in out["currentScreen"] if c["attr"] != c["id"]]
    row("#stage の data-current-screen がいまの画面の ID（dialog・tab でも）", not bad_current and out["currentScreen"], json.dumps(bad_current, ensure_ascii=False)[:300])
    view = out["appView"]
    row(f"?view=app で開くと {plan['appView']['screen']} の画面本体だけが見え、道具の帯・会の進め方・消したもの・説明・何で作ったか・未回答と差分の印が見えない",
        view["current"] == plan["appView"]["screen"] and view["stage"] and "view-app" in view["body"].split()
        and all(view["present"][k] > 0 for k in plan["appView"]["hidden"]) and not any(view["shown"].values()),
        json.dumps(view, ensure_ascii=False)[:400])
    row("?view=app でも分岐の欄が出て、選ぶと遷移する",
        view["panelShown"] and view["chosen"] == transitions[plan["branch"]["ids"][0]]["遷移先"], json.dumps({k: view[k] for k in ("panelShown", "chosen")}, ensure_ascii=False))
    row("?view=app でも #message が見える", view["message"]["shown"] and "画面が表に無い" in view["message"]["text"], json.dumps(view["message"], ensure_ascii=False))
    return rows, ""


def browser() -> int:
    chrome = find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-browser-") as tmp:
        tmp_path = Path(tmp)
        plugin = copy_plugin(PLUGIN, tmp_path / "plugins" / "screen-spec")
        sibling = copy_spec_loop(tmp_path / "plugins" / "spec-loop")
        rows, why = walk(plugin, sibling, tmp_path / "work", chrome, node)
        if rows is None:
            print(why)
            return 3
        controls = []
        source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after, expect) in enumerate(BROWSER_MUTATIONS):
            if source.count(before) != 1:
                controls.append((name, False, f"壊す箇所が {source.count(before)} 回現れる"))
                continue
            root = tmp_path / f"mut{index}" / "plugins"
            mutated = copy_plugin(PLUGIN, root / "screen-spec")
            mutated_sibling = copy_spec_loop(root / "spec-loop")
            (mutated / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            got, why = walk(mutated, mutated_sibling, tmp_path / f"mutwork{index}", chrome, node)
            if got is None:
                controls.append((name, False, why))
                continue
            caught = [what for what, ok, _ in got if not ok and expect in what]
            controls.append((name, bool(caught), "NG にならなかった" if not caught else caught[0]))
    print("| 確かめたこと | 結果 |")
    print("| --- | --- |")
    for what, ok, detail in rows:
        print(f"| {what} | {'OK' if ok else 'NG: ' + detail} |")
    print("\n陽性対照（本体を壊したモックでは、その行が NG になる）:\n")
    print("| 壊し方 | 結果 |")
    print("| --- | --- |")
    for name, ok, detail in controls:
        print(f"| {name} | {'NG になった（' + detail + '）' if ok else '捕まえられなかった: ' + detail} |")
    bad = [r for r in rows if not r[1]] + [c for c in controls if not c[1]]
    print(f"\n{len(rows)} 項目・陽性対照 {len(controls)} 件・失敗 {len(bad)} 件（Chrome: {chrome}・node: {node}）")
    return 1 if bad else 0


def main() -> int:
    names = [case[0] for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    killers = {killer for *_, killer in MUTATIONS}
    assert killers <= set(names), f"変異の殺す試料が無い: {killers - set(names)}"
    with tempfile.TemporaryDirectory(prefix="build-mock-test-") as tmp:
        tmp_path = Path(tmp)
        plugins = tmp_path / "plugins"
        plugin = copy_plugin(PLUGIN, plugins / "screen-spec")
        sibling = copy_spec_loop(plugins / "spec-loop")
        results = run_cases(plugin, sibling, tmp_path / "work")
        for case in CASES:
            problems = case_problems(case, results[case[0]])
            check(f"試料が期待どおりでない: {case[0]}", not problems, "; ".join(problems) + f" ／ {results[case[0]]['out'][-300:]}")

        # #1096 A1: --upto 1 と --upto 2 は別のモック（v1 には前の版からの印が無く、v2 にはある）
        v1_page, v2_page = results["upto-1"]["page"], results["good"]["page"]
        check("--upto 1 と --upto 2 が別のモックにならない",
              v1_page is not None and v2_page is not None and v1_page != v2_page
              and not embedded(v1_page).get("diffs") and [d["kind"] for d in embedded(v2_page).get("diffs", [])] == ["version"])
        # 未反映の警告の陰性対照（反映済みにした試料では警告が出ない）と陽性対照（同じ形の試料で出る）
        check("未反映の行が無いのに警告した", "回答があるが未反映" not in results["reflected"]["stdout"], results["reflected"]["stdout"][-300:])
        check("未反映の行があるのに警告しない", "画面 S-006 に掛かる Q&A Q-R-004 は回答があるが未反映" in results["good"]["stdout"])

        # 同じ入力から同じバイト
        again = run_one(plugin, sibling, tmp_path / "again", CASES[0])
        first = run_one(plugin, sibling, tmp_path / "again2", CASES[0])
        check("同じ入力から同じバイトにならない（コミットの SHA を伏せて比べる）",
              again["page"] is not None and _strip_commits(again["page"]) == _strip_commits(first["page"] or ""))

        module = load(plugin / "scripts" / TARGET)
        docs = {"mock": (REFS / "mock.md").read_text(encoding="utf-8"), "tables": (REFS / "tables.md").read_text(encoding="utf-8")}
        problems = reference_mismatches(module, docs["mock"], docs["tables"])
        check("本体の定数が references と一致しない", not problems, "; ".join(problems))
        for name, before, after in REFERENCE_MUTATIONS:
            if docs["mock"].count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {docs['mock'].count(before)} 回現れる")
                continue
            check(f"崩すと不一致になる: {name}", bool(reference_mismatches(module, docs["mock"].replace(before, after), docs["tables"])))
        # tables.md の設定の行（#1807）——名前を崩すと不一致になる
        row = "| `説明の既定` | UI モックを開いたとき"
        check("崩すと不一致になる: tables.md の説明の既定の行",
              docs["tables"].count(row) == 1 and bool(reference_mismatches(module, docs["mock"], docs["tables"].replace(row, "| `説明の初期` | UI モックを開いたとき"))))

        source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            root = tmp_path / f"mut{index}" / "plugins"
            mutated = copy_plugin(PLUGIN, root / "screen-spec")
            copy_spec_loop(root / "spec-loop")
            (mutated / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            case = next(c for c in CASES if c[0] == killer)
            result = run_cases(mutated, root / "spec-loop", tmp_path / f"mutwork{index}", only=killer)[killer]
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", bool(case_problems(case, result)), result["out"][-300:])

        # 古い screen-spec（0.13.0 以前）と組む（#1617 の /code-review 1 パス目）——その生成器は spec-loop の `ROW_TABLES` の全部を画面の表として回す。
        # `ROW_TABLES` が画面の表の 3 つだけ（デザインの表は `ALL_ROW_TABLES`）なら、デザインの表のある正本でも、表の無い v2 の正本でも作れる。
        # 陽性対照: spec-loop の写しの `ROW_TABLES` にデザインの表を混ぜると、表の無い v2 の正本（good）でも止まる
        legacy_line = ("    row_tables = {path: checker.versions.ROW_TABLES[path] for path in names}\n", "    row_tables = checker.versions.ROW_TABLES\n")
        merged_line = ("ALL_ROW_TABLES = {**ROW_TABLES, **DESIGN_TABLES}\n", "ALL_ROW_TABLES = {**ROW_TABLES, **DESIGN_TABLES}\nROW_TABLES = ALL_ROW_TABLES\n")
        spec_source = (SPEC_LOOP / "scripts" / "merge-versions.py").read_text(encoding="utf-8")
        check("古い生成器の形を作れない（本体の行が 1 回現れない）", source.count(legacy_line[0]) == 1 and spec_source.count(merged_line[0]) == 1)
        for label, mix in (("古い生成器と今の spec-loop", False), ("古い生成器と ROW_TABLES にデザインの表を混ぜた spec-loop", True)):
            root = tmp_path / ("legacy-mixed" if mix else "legacy") / "plugins"
            legacy = copy_plugin(PLUGIN, root / "screen-spec")
            (legacy / "scripts" / TARGET).write_text(source.replace(legacy_line[0], legacy_line[1]), encoding="utf-8")
            spec_copy = copy_spec_loop(root / "spec-loop")
            if mix:
                (spec_copy / "scripts" / "merge-versions.py").write_text(spec_source.replace(merged_line[0], merged_line[1]), encoding="utf-8")
            for name in ("good", "design-tables", "since", "design-tables-since"):
                case = next(c for c in CASES if c[0] == name)
                result = run_cases(legacy, spec_copy, tmp_path / f"legacy-work-{int(mix)}-{name}", only=name)[name]
                problems = case_problems(case, result)
                if mix:
                    check(f"{label}: {name} で止まらない（陽性対照が空振り）", bool(problems), result["out"][-300:])
                else:
                    check(f"{label}: {name} が期待どおりでない", not problems, "; ".join(problems) + f" ／ {result['out'][-300:]}")

        problems = oo_problems(plugin, tmp_path)
        check("-OO の引数なしで使い方の誤り（2）にならない", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(OO_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_plugin(PLUGIN, tmp_path / f"oo-mut{index}" / "screen-spec")
            (mutated / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}", bool(oo_problems(mutated, tmp_path)))

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS) + len(OO_MUTATIONS)} 件・references の崩し {len(REFERENCE_MUTATIONS)} 件")
    return 0


def _strip_commits(page: str) -> str:
    """コミットの SHA（試料のリポジトリごとに違う）を伏せる。"""
    return re.sub(r"[0-9a-f]{40}", "<sha>", page)


if __name__ == "__main__":
    if sys.argv[1:] == ["--browser"]:
        sys.exit(browser())
    if sys.argv[1:]:
        print("usage: python3 scripts/test-build-mock.py [--browser]", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
