#!/usr/bin/env python3
"""`diff-versions.py`（ある版が前の版から何を足し・変え・消したか）の回帰テスト。

    python3 scripts/test-diff-versions.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。重ね方そのものは `scripts/test-merge-versions.py` が見る。
ここで見るのは**比べ方**:

1. **3 種（Q&A・機能・ファイル）それぞれの追加・変更・削除**が、前の版の時点の全体との比較で出る。削除には
   `removed.csv` の理由が付く。**出力の全行を期待値と突き合わせる。**
   **行の単位で重ねる画面の表（#1091）は画面・項目・遷移の行の単位で出す**——v2 に画面を 1 つ足すとその 1 画面だけが追加、
   画面を消すと連鎖で消えた項目・遷移も削除（消した画面の理由を添える）。表の無い正本では種類の行そのものを出さない（上の期待値のまま）。
   **デザインの表（#1617）も種類（トークン・部品・部品の仕様・パターン・規則）ごとに鍵の単位で出し、表のある種類だけを出す**——部品を消して連鎖で消えた
   部品の仕様の削除には、消した部品の理由を添える（親の種類の理由だけを見る）。
2. **同じ中身を置き直しただけのものは変更に数えない。**
3. **v1 は前の版が無いので全部が追加。**
4. **比べる相手は直前の版の時点の全体**——3 版あるとき、v3 の差分に v2 の変更・削除は出ず、`--version 2` の差分に v3 は出ない。
5. **重ねないもの（`feasibility/`・`proposal/`・版でない名前）は差分に出ない。** **形式検査のモデル（`spec/formal/`）は重なるが、
   追加・変更・削除のどれも出ない**（#908。接頭辞だけ同じ `spec/formalx.md` は出る）。
6. **比べられないときは比べない**——その版が無い（2。文言は `--version`）・決まりに反する（1）・`docs` が無い（2）。
7. **同じ入力から同じ出力。**
   **1 変更は 1 行**——セルの改行は `\\n` と書き、偽の変更行を作らない（件数と一覧の行数が食い違わない）。
6'. **想定外の例外（深い入れ子の `RecursionError`・128KB 超のセルの `csv.Error`）も 2 で、トレースバックの 1 にしない**。
   `-OO`（docstring が無い）で引数なしに呼んでも使い方の誤りとして 2（#286）。
8. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。
9. **決まりの原本（`references/versions.md`）に「版の差分」の節があり、3 つの変化の名前とコマンドが載っている。**

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
SCRIPTS = PLUGIN / "scripts"
TARGET = "diff-versions.py"
REFERENCE = PLUGIN / "references" / "versions.md"

QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"


def q(no: str, question: str, answer: str = "未回答", where: str = "—", state: str = "確認中") -> str:
    return f"{no},要求確定,{question},A: 甲 / B: 乙,A,理由,{answer},{where},{state},\n"


def spec(*features: tuple[str, str], title: str | None = "注文") -> str:
    data = {"features": [{"id": i, "title": t} for i, t in features]}
    if title is not None:
        data = {"title": title, **data}
    return json.dumps(data, ensure_ascii=False)


V1 = {
    "v1/shared/qa.csv": QA_HEAD + q("Q-001", "質問1", "A（業務部）", "決定表 1 行目", "反映済み") + q("Q-002", "質問2") + q("Q-003", "質問3"),
    "v1/requirements/a.md": "a\n", "v1/requirements/b.md": "b\n", "v1/requirements/c.md": "c\n",
    "v1/spec/spec_ir.json": spec(("F-001", "割引"), ("F-002", "送料")),
}
V2 = {
    # Q-001 は置き直しただけ（同じ中身）・Q-002 は答えが変わった・Q-004 は新しい
    "v2/shared/qa.csv": QA_HEAD + q("Q-001", "質問1", "A（業務部）", "決定表 1 行目", "反映済み")
    + q("Q-002", "質問2", "B（業務部）", "決定表 2 行目", "反映済み") + q("Q-004", "質問4"),
    "v2/requirements/a.md": "a\n", "v2/requirements/b.md": "b2\n", "v2/requirements/d.md": "d\n",
    "v2/spec/spec_ir.json": spec(("F-002", "送料 v2"), ("F-003", "ポイント"), title=None),
    "v2/removed.csv": "種類,対象,理由\nQ&A,Q-003,不要になった\nファイル,requirements/c.md,統合した\n機能,F-001,廃止\n",
    # 重ねないもの
    "v2/feasibility/estimate.csv": "x\n", "v2/proposal/01.md": "x\n", "index.md": "x\n",
}
V2_EXPECTED = """v2 の差分（v1 の時点の全体との比較）
Q&A: 追加 1・変更 1・削除 1
  変更 Q-002 質問2
  追加 Q-004 質問4
  削除 Q-003 質問3（理由: 不要になった）
Q&A（内部）: 追加 0・変更 0・削除 0
機能: 追加 1・変更 1・削除 1
  変更 F-002 送料 v2
  追加 F-003 ポイント
  削除 F-001 割引（理由: 廃止）
ファイル: 追加 1・変更 1・削除 1
  変更 requirements/b.md
  追加 requirements/d.md
  削除 requirements/c.md（理由: 統合した）
"""
# 形式検査のモデル: v1 に 2 つ置き、v2 で 1 つを変え・1 つを消し・1 つを足す。spec/formalx.md はモデルではない（接頭辞だけ同じ）
FORMAL_TREE = {
    "v1/spec/formal/order/Order.tla": "---- MODULE Order ----\n====\n",
    "v1/spec/formal/stock/Stock.tla": "---- MODULE Stock ----\n====\n",
    "v2/spec/formal/order/Order.tla": "---- MODULE Order ----\nVARIABLE x\n====\n",
    "v2/spec/formal/pay/README.md": "記録\n",
    "v2/spec/formalx.md": "x\n",
    "v2/removed.csv": V2["v2/removed.csv"] + "ファイル,spec/formal/stock/Stock.tla,組み直した\n",
}
# 行の単位で重ねる画面の表（#1091）。v1 に 3 画面・3 項目・3 遷移
SD = "requirements/screens/data/"
SCREENS_HEAD = "画面ID,画面名,種別,根拠\n"
SCREENS_V1 = {
    f"v1/{SD}screens.csv": SCREENS_HEAD + "S-001,一覧,list,Q-001\nS-002,詳細,detail,Q-001\nS-003,編集,form,Q-002\n",
    f"v1/{SD}screen-items.csv": "番号,画面ID,表示名,根拠\nI-001,S-001,名前,Q-001\nI-002,S-002,住所,Q-001\nI-003,S-003,入力,Q-002\n",
    f"v1/{SD}transitions.csv": "番号,遷移元,遷移先,きっかけ,根拠\nT-001,S-001,S-002,行クリック,Q-001\n"
                               "T-002,S-002,S-003,編集,Q-002\nT-003,S-003,S-001,保存,Q-002\n",
}
# v2 に screens.csv の行を 1 つだけ足す（Issue #1091 の受入基準 1）。ほかは V2 と同じ
SCREENS_ADD = {**V1, **V2, **SCREENS_V1, f"v2/{SD}screens.csv": SCREENS_HEAD + "S-004,設定,setting,Q-003\n"}
SCREENS_ADD_EXPECTED = V2_EXPECTED + """画面: 追加 1・変更 0・削除 0
  追加 S-004 設定
項目: 追加 0・変更 0・削除 0
遷移: 追加 0・変更 0・削除 0
"""
# v2 で画面 S-002 を消す（受入基準 2）。項目 I-002 と、S-002 を元・行き先にする遷移 T-001・T-002 が一緒に消える。S-003 は名前を変える
SCREENS_DROP = {**V1, **V2, **SCREENS_V1, f"v2/{SD}screens.csv": SCREENS_HEAD + "S-003,編集 v2,form,Q-004\n",
                "v2/removed.csv": V2["v2/removed.csv"] + "画面,S-002,詳細を一覧に統合した\n"}
SCREENS_DROP_EXPECTED = V2_EXPECTED + """画面: 追加 0・変更 1・削除 1
  変更 S-003 編集 v2
  削除 S-002 詳細（理由: 詳細を一覧に統合した）
項目: 追加 0・変更 0・削除 1
  削除 I-002（理由: 画面 S-002 を消した: 詳細を一覧に統合した）
遷移: 追加 0・変更 0・削除 2
  削除 T-001（理由: 画面 S-002 を消した: 詳細を一覧に統合した）
  削除 T-002（理由: 画面 S-002 を消した: 詳細を一覧に統合した）
"""
# 行の単位で重ねるデザインの表（#1617）。v1 に部品 2・部品の仕様 2・トークン 1。v2 で部品 CMP-001 を消し（指す仕様 CS-001 が連鎖で消える）、
# トークンを 1 つ変え、規則の表を初めて置く。パターンの表はどちらの版にも無い——その種類の行は出ない。画面の表も無い——画面・項目・遷移の行は出ない
DD = "requirements/design/data/"
DESIGN_V1 = {
    f"v1/{DD}components.csv": "部品ID,名前,表示名,根拠\nCMP-001,Button,ボタン,Q-001\nX-9,Dialog,ダイアログ,Q-001\n",
    f"v1/{DD}component-specs.csv": "番号,部品ID,状態,根拠\nCS-001,CMP-001,通常,Q-001\nCS-002,X-9,通常,Q-001\n",
    f"v1/{DD}tokens.csv": "トークン,値,根拠\ncolor.blue.600,#0055ff,Q-001\n",
}
DESIGN_DROP = {**V1, **V2, **DESIGN_V1, f"v2/{DD}tokens.csv": "トークン,値,根拠\ncolor.blue.600,#0044ee,Q-004\n",
               f"v2/{DD}rules.csv": "規則ID,対象,規則,根拠\nRUL-001,全体,です・ます,Q-004\n",
               "v2/removed.csv": V2["v2/removed.csv"] + "部品,CMP-001,ボタンを統合した\n"}
DESIGN_DROP_EXPECTED = V2_EXPECTED + """トークン: 追加 0・変更 1・削除 0
  変更 color.blue.600
部品: 追加 0・変更 0・削除 1
  削除 CMP-001（理由: ボタンを統合した）
部品の仕様: 追加 0・変更 0・削除 1
  削除 CS-001（理由: 部品 CMP-001 を消した: ボタンを統合した）
規則: 追加 1・変更 0・削除 0
  追加 RUL-001
"""
V3 = {
    # v3 は v2 で変えた b.md をさらに変え、v2 で足した F-003 を消す
    "v3/requirements/b.md": "b3\n",
    "v3/removed.csv": "種類,対象,理由\n機能,F-003,やめた\n",
}


class Result:
    def __init__(self, code: int, output: str, again: str):
        self.code, self.output, self.again = code, output, again


def run(scripts: Path, docs: Path, extra: list[str]) -> tuple[int, str]:
    if extra == ["-OO"]:  # docstring の無い実行で、引数なし（#286）
        proc = subprocess.run([sys.executable, "-I", "-OO", str(scripts / TARGET)], capture_output=True, text=True,
                              cwd=docs.parent)
        return proc.returncode, proc.stdout + proc.stderr
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(docs), *extra],
                          capture_output=True, text=True, cwd=docs.parent)
    return proc.returncode, proc.stdout + proc.stderr


# (名前, 試料の木（None ならディレクトリを作らない）, 引数, 判定)
CASES: list[tuple[str, dict | None, list[str], Callable[[Result], bool]]] = [
    ("3 種の追加・変更・削除", {**V1, **V2}, [], lambda r: r.code == 0 and r.output == V2_EXPECTED),
    ("置き直しは変更に数えない", {**V1, **V2}, [],
     lambda r: r.code == 0 and "Q-001" not in r.output and "requirements/a.md" not in r.output),
    ("v1 は全部が追加", {**V1, **V2}, ["--version", "1"],
     lambda r: r.code == 0 and r.output.startswith("v1 の差分（前の版が無いので、全部が追加）")
     and "Q&A: 追加 3・変更 0・削除 0" in r.output and "ファイル: 追加 3・変更 0・削除 0" in r.output
     and "  追加 F-002 送料\n" in r.output),
    # 画面の表（#1091）——1 画面足すと、その 1 画面だけが追加。表は「ファイル」に出ない
    ("画面を 1 つ足すとその画面だけが追加", SCREENS_ADD, [], lambda r: r.code == 0 and r.output == SCREENS_ADD_EXPECTED),
    ("画面を消すと項目と遷移も削除", SCREENS_DROP, [], lambda r: r.code == 0 and r.output == SCREENS_DROP_EXPECTED),
    # デザインの表（#1617）——種類ごとに鍵の単位で出る・表のある種類だけ・連鎖で消えた仕様の行に消した部品の理由
    ("デザインの表は種類ごとに鍵の単位で出る", DESIGN_DROP, [], lambda r: r.code == 0 and r.output == DESIGN_DROP_EXPECTED),
    ("v1 のデザインの表は全部が追加", DESIGN_DROP, ["--version", "1"],
     lambda r: r.code == 0 and "部品: 追加 2・変更 0・削除 0\n  追加 CMP-001\n  追加 X-9\n" in r.output
     and "部品の仕様: 追加 2・変更 0・削除 0" in r.output and "規則:" not in r.output and "パターン:" not in r.output),
    ("v1 の画面は全部が追加", SCREENS_ADD, ["--version", "1"],
     lambda r: r.code == 0 and "画面: 追加 3・変更 0・削除 0\n  追加 S-001 一覧\n" in r.output and "遷移: 追加 3・変更 0・削除 0" in r.output),
    ("v3 は v2 の時点と比べる", {**V1, **V2, **V3}, [],
     lambda r: r.code == 0 and r.output.startswith("v3 の差分（v2 の時点の全体との比較）")
     and "  変更 requirements/b.md\n" in r.output and "  削除 F-003 ポイント（理由: やめた）\n" in r.output
     and "Q&A: 追加 0・変更 0・削除 0" in r.output and "F-001" not in r.output and "c.md" not in r.output),
    ("版を指定すると後の版を見ない", {**V1, **V2, **V3}, ["--version", "2"], lambda r: r.code == 0 and r.output == V2_EXPECTED),
    ("重ねないものは差分に出ない", {**V1, **V2}, [],
     lambda r: r.code == 0 and "feasibility" not in r.output and "proposal" not in r.output and "index.md" not in r.output),
    ("同じ入力から同じ出力", {**V1, **V2, **V3}, [], lambda r: r.code == 0 and r.output == r.again),
    # 形式検査のモデル（spec/formal/）は仕様から書き起こした写し——追加・変更・削除のどれも出ない（#908）。
    # 同じ試料のほかのファイルの変化（V2_EXPECTED）は出る（陽性対照）。接頭辞だけ同じ spec/formalx.md は出る
    ("形式検査のモデルは差分に出ない", {**V1, **V2, **FORMAL_TREE}, [],
     lambda r: r.code == 0 and r.output == V2_EXPECTED.replace(
         "ファイル: 追加 1・変更 1・削除 1\n", "ファイル: 追加 2・変更 1・削除 1\n").replace(
         "  追加 requirements/d.md\n", "  追加 requirements/d.md\n  追加 spec/formalx.md\n")),
    ("その版が無いと比べない", {**V1, **V2}, ["--version", "3"],
     lambda r: r.code == 2 and "--version 3: v3 が無い" in r.output and "--upto" not in r.output and "比べていない" in r.output),
    ("決まりに反すると比べない", {**V1, **V2, "v2/removed.csv": "種類,対象,理由\n機能,F-999,誤記\n"}, [],
     lambda r: r.code == 1 and "F-999" in r.output and "比べていない" in r.output and "差分（" not in r.output),
    ("docs が無いと比べない", None, [], lambda r: r.code == 2 and "ディレクトリが無い" in r.output),
    ("--version の誤り", {**V1}, ["--version", "0"], lambda r: r.code == 2 and "1 以上の整数" in r.output),
    # セルの改行で偽の変更行を作らない（1 変更 = 1 行。件数と一覧の行数が食い違わない）
    ("セルの改行は 1 行に留める",
     {**V1, "v1/shared/qa.csv": V1["v1/shared/qa.csv"] + 'Q-005,要求確定,"一行目\n  追加 Q-999 偽",A: 甲 / B: 乙,A,理由,未回答,—,確認中,\n'},
     ["--version", "1"],
     lambda r: r.code == 0 and "Q&A: 追加 4・変更 0・削除 0" in r.output
     and sum(line.startswith("  追加 Q-") for line in r.output.splitlines()) == 4
     and "  追加 Q-005 一行目\\n  追加 Q-999 偽\n" in r.output),
    # 内部の Q&A 表（spec/qa-dev.csv）も行で比べ、層で種類を分ける——`Q&A` に D- を、`Q&A（内部）` に Q- を出さない。
    # 内部の行の削除にも removed.csv（種類は `Q&A`）の理由が付く（#339・#344）
    ("内部の表の行も比べる",
     {**V1, "v1/spec/qa-dev.csv": QA_HEAD + q("D-001", "内部1") + q("D-003", "内部3"),
      "v2/spec/qa-dev.csv": QA_HEAD + q("D-001", "内部1", "B（開発）", "spec/a.md", "反映済み") + q("D-002", "内部2"),
      "v2/shared/qa.csv": QA_HEAD + q("Q-004", "質問4"),
      "v2/removed.csv": "種類,対象,理由\nQ&A,D-003,共有へ移した\n"},
     [], lambda r: r.code == 0
     and "Q&A: 追加 1・変更 0・削除 0\n  追加 Q-004 質問4\n"
     "Q&A（内部）: 追加 1・変更 1・削除 1\n  変更 D-001 内部1\n  追加 D-002 内部2\n  削除 D-003 内部3（理由: 共有へ移した）\n機能:"
     in r.output),
    # 想定外の例外（深い入れ子の RecursionError・128KB 超のセルの csv.Error）も 2 で、トレースバックの 1 にしない（#286）
    ("深い入れ子", {**V1, "v2/spec/spec_ir.json": "[" * 200_000 + "]" * 200_000}, [],
     lambda r: r.code == 2 and "想定外の例外で止まった（RecursionError" in r.output and "Traceback" not in r.output),
    ("巨大なセル", {**V1, "v2/shared/qa.csv": QA_HEAD + q("Q-004", "x" * 200_000)}, [],
     lambda r: r.code == 2 and "想定外の例外で止まった（Error: field larger" in r.output and "Traceback" not in r.output),
    ("-OO の引数なし", None, ["-OO"],
     lambda r: r.code == 2 and "usage:" in r.output and "Traceback" not in r.output),
]

# (名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("変更を見ない", "        elif before[key] != value:\n", "        elif False:\n", "3 種の追加・変更・削除"),
    ("置き直しも変更に数える", "        elif before[key] != value:\n", "        else:\n", "置き直しは変更に数えない"),
    ("削除を見ない", "        if key not in after:\n", "        if False:\n", "3 種の追加・変更・削除"),
    ("直前の版でなく v1 と比べる", "merge_versions.merge(docs, number - 1)", "merge_versions.merge(docs, 1)",
     "v3 は v2 の時点と比べる"),
    ("後の版まで重ねる", "merge_versions.merge(docs, version)\n", "merge_versions.merge(docs, None)\n",
     "版を指定すると後の版を見ない"),
    ("削除の理由を添えない", 'change.reason = reasons.get((REMOVED_KIND.get(kind, kind), change.key), "")', 'change.reason = ""',
     "3 種の追加・変更・削除"),
    ("理由を v1 から読む", "removal_reasons(versions[number - 1][1])", "removal_reasons(versions[0][1])",
     "3 種の追加・変更・削除"),
    ("画面の表を比べない", "            diff.changes[kind] = compare_maps(before.tables.get(path, {}), now.tables.get(path, {}))",
     "            diff.changes[kind] = []", "画面を 1 つ足すとその画面だけが追加"),
    ("表が無くても画面の種類を出す", "        if path in before.headers or path in now.headers:", "        if True:",
     "3 種の追加・変更・削除"),
    ("連鎖で消えた行に理由を添えない", "            if not change.reason and parent is not None and refs.get(kind):", "            if False:",
     "画面を消すと項目と遷移も削除"),
    ("画面の名前を添えない", '        return value.get("画面名", "").strip()', '        return ""', "画面を 1 つ足すとその画面だけが追加"),
    ("ファイルを比べない", "    diff.changes[merge_versions.KIND_FILE] = compare_maps(compared_files(before), compared_files(now))",
     "    diff.changes[merge_versions.KIND_FILE] = [] or compare_maps({}, {})", "3 種の追加・変更・削除"),
    ("形式検査のモデルも比べる", "if not merge_versions.is_formal(path)}", "if True}", "形式検査のモデルは差分に出ない"),
    ("範囲外の文言を言い直さない", 'str(e).replace("--upto", "--version", 1)', "str(e)", "その版が無いと比べない"),
    ("改行をそのまま出す", 'return text.replace("\\r\\n", "\\n")', 'return text\n    return text.replace("\\r\\n", "\\n")',
     "セルの改行は 1 行に留める"),
    ("内部の表を比べない", "diff.changes[KIND_QA_INTERNAL] = compare_maps(before_internal, now_internal)",
     "diff.changes[KIND_QA_INTERNAL] = []", "内部の表の行も比べる"),
    # 層の判定（`check-qa-csv.py` の `is_internal_number`）を外す・入れ替える（#353）
    ("層を見ない（全部を共有に）", "if merge_versions.qa.is_internal_number(no)}", "if False}", "内部の表の行も比べる"),
    ("層を入れ替える", "if merge_versions.qa.is_internal_number(no)}", "if not merge_versions.qa.is_internal_number(no)}",
     "内部の表の行も比べる"),
    ("内部の削除の理由を引き当てない", "REMOVED_KIND.get(kind, kind)", "kind", "内部の表の行も比べる"),
    ("決まりに反しても比べる", "    if problems:\n        return problems, None\n    number",
     "    if False:\n        return problems, None\n    number", "決まりに反すると比べない"),
    ("想定外の例外を 2 に寄せない", "    except Exception as e:  # 想定外の例外も「判定していない」（2）",
     "    except ImportError as e:  # 想定外の例外も「判定していない」（2）", "深い入れ子"),
    ("-OO で docstring が無いと落ちる", "__doc__.splitlines()[2] if __doc__ else", "__doc__.splitlines()[2] if True else",
     "-OO の引数なし"),
]

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def run_case(scripts: Path, root: Path, tree: dict | None, extra: list[str]) -> Result:
    assert_in_tmp(root)
    root.mkdir(parents=True)
    docs = root / "docs"
    for path, text in (tree or {}).items():
        dest = docs / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    code, output = run(scripts, docs, extra)
    return Result(code, output, run(scripts, docs, extra)[1])


def as_expected(name: str, result: Result) -> bool:
    return next(case for case in CASES if case[0] == name)[3](result)


def copy_scripts(dest: Path) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(SCRIPTS, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def check_reference() -> None:
    text = REFERENCE.read_text(encoding="utf-8")
    check("references/versions.md に「版の差分」の節が無い", "\n## 版の差分\n" in text)
    section = text.split("\n## 版の差分\n", 1)[-1].split("\n## ", 1)[0]
    for word in ("追加", "変更", "削除", "scripts/diff-versions.py", "`Q&A（内部）`"):
        check(f"references/versions.md の「版の差分」に {word} が無い", word in section)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="diff-versions-test-") as tmp:
        tmp_path = Path(tmp)
        scripts = copy_scripts(tmp_path / "scripts")
        for index, (name, tree, extra, _) in enumerate(CASES):
            result = run_case(scripts, tmp_path / f"case{index}", tree, extra)
            check(f"試料が期待どおりでない: {name}", as_expected(name, result), f"exit={result.code}\n{result.output}")

        source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mut{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            _, tree, extra, _ = next(case for case in CASES if case[0] == killer)
            result = run_case(mutated, tmp_path / f"mutwork{index}", tree, extra)
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not as_expected(killer, result), result.output[-300:])
    check_reference()

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件・原本の照合")
    return 0


if __name__ == "__main__":
    sys.exit(main())
