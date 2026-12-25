#!/usr/bin/env python3
"""`rebuild-scope.py`（spec-loop の、仮回答と推奨で決めた事項の台帳から作り直す範囲を引くスクリプト。#875）の回帰テスト。

    python3 scripts/test-rebuild-scope.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-qa-csv.py` と同じ形。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、本物の GitHub には届かない（本体は `gh` を呼ばない。
入力の JSON は `gh issue list --json number,title,state,body,comments` と同じ鍵の試料で、本物の出力の形は見ない）。

**spec-loop の Issue の本文は、本物の `scaffold.py --provisional` で作る**——手で書いた本文に当てると、生成の形が変わっても緑のままになる。
**プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる**（正本リポジトリで単体で動くこと）。

**守ること**（各行に変異が 1 つ以上ある——下の `MUTATIONS`）:

- Q&A の No から、それを根拠にした spec-loop の Issue と、その受入基準のケースを引く（表の `（暫定）` を外して読む）
- 機能の `qa` だけが指す No は「ケースに無い（機能全体）」と言う（`## Q&A の回答` の節と `## 仕様` の `- 仮回答: ` の行を読む）
- 確認の Issue を、印 `<!-- cruise-decision: #<親> -->` でも題の `要確認: ` でも見分け、`決めた値: `・`影響する Issue: ` を読む
- 台帳の 2 行が無い確認の Issue・形に反する `影響する Issue: ` の行（説明の中の番号を数えない）・確認の Issue でない番号・入力に無い番号・
  入力に無い影響する Issue・本文に無い No は名指しして 1（引けたものは出す）
- 本文に無い No（`<No>` の引きと `--draft <No>`）には、中間表現の `provisional_unaffecting` に挙げた行なら作り直す Issue は無いと添える——
  挙げた行の本文は本物の `scaffold.py --provisional` で作る（Issue の再現。陽性対照: 同じ入力で機能が指す No は 0。#1991）
- 撤去の Issue（変化の印 `remove`）は作り直す範囲に数えない。空の台帳の行は「決まりの形でない」と言う
- まとめた本文（2 行目が `<!-- spec-loop-bundle: … -->`。#876）は機能の印の行で部分に分け、部分ごとに引く（本物の `scaffold.py --bundle` で作る）
- まとめた本文の改行が `\r\n` でも部分に分ける
- `## 受入基準` の節は `### Red テストにしない受入基準` の手前まで読む（小見出しの下の、先頭のセルを等幅にして最後の列に Q&A の No を持つ仕様の行を、Red テストのケースと読まない。#1318）
- 入力の形が違えば 2（どの Issue が違うかを言う）
- 確認の Issue の閉じのコメントの結果の行を読み、推奨のまま・変えた・結果なしを `#N` と一覧に出す（最後の結果の行を採る。本文の中・装飾つき・文の途中の行は読まない。#884）
- 形に反する結果の行は名指しして 1。`comments` の鍵が無い入力は「読んでいない」と言う（「結果なし」と言わない）。`comments` の形が違えば 2
- `--changed` は結果が `変えた` の確認の Issue だけを出し、結果を読めない・閉じたのに結果の行が無い確認の Issue と、台帳の行が無い／形に反する／影響する Issue が入力に無い変えた確認の Issue を名指しして 1。No・番号と一緒なら 2
- `--draft` は先頭の行に作り直しの元の印（`作り直しの元: <No>`・`作り直しの元: #<番号>`）を付けた下書きを出す——No なら引いた Issue とケース（撤去の Issue は数えない・まとめた本文は部分ごと）、確認の Issue なら推奨で決めた値・新しい値（無ければ「まだ無い」）・影響する Issue（無ければ「なし」）。値は箇条書きにし、行頭を台帳の行・結果の行の頭にしない（#885）
- `--draft` は範囲が空の No・推奨のまま確かめた確認の Issue・推奨のままかを読めない確認の Issue（`comments` が無い・開いていると読めないのに結果の行が無い——閉じた・`state` が無い）・`#N` の引きが 1 になる確認の Issue では下書きを出さずに 1。No・番号・`--changed` と一緒・2 回渡したら 2
- `--drafts` は草案の印（`- 草案: `。`scaffold.py --draft` が `## 仕様` に付ける。#2085）を持つ Issue（まとめた本文は部分ごと）を、番号・機能・仕様レビューの周・基準コミットと一緒に出す。無ければ「草案の Issue は無い」で 0。番号・`--changed`・`--draft` と一緒なら 2
- `--registered <索引>`（#2087）は、scaffold の索引（`issues.json`・`partners.json`）の項目ごとに、既に同じ機能の Issue があるかを引く。`add`（と土台）は機能の印の行（連携先は `spec-loop-partner-of`、土台は土台の印）を持つ Issue が 1 件でもあれば登録しない——手で起こした Issue（機能の印と `spec-loop-hand` の印）・旗で作った草案・scaffold の本文・機能の印だけの本文のどれも、閉じたものも。当たった Issue の種類を添える。無ければ「登録する」
- `--registered` の `modify`・`remove` は、同じ変化の印（変化と前の版まで同じ）を持つ Issue があるときだけ登録しない。前の版の Issue・手で起こした Issue だけなら登録する（同じ機能の前の Issue として挙げる）。まとめた本文は機能の部分ごとに印を比べる
- `--registered` は印の行全体の一致だけを読む（`F-0010` の印は `F-001` に当たらない・改行が `\r\n` でも・行の前後に空白があっても読む）。まとめた項目の一部の機能だけが当たれば「一部だけ登録済み」と当たった機能と無い機能を名指し、連携先の項目は登録先 `repo` を出す
- `--registered` は No・番号・`--changed`・`--draft`・`--drafts` と一緒に渡せず、`--bodies` は `--registered` と一緒でなければ 2。索引が読めない・形が違う・本文が読めなければ 2

**変異テストを含む。** 写した本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。変異ごとに、
**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる（届いていない変異は、穴が無くても緑になるので）。

**写しの突き合わせ**: 確認の Issue の 2 行の頭（本体の `DECIDED`・`AFFECTS`）と、閉じるときの結果の 1 行（`RESULT`・`KEPT`・`CHANGED`）が
dev-loop の `references/absent-lines.md` の「確認の Issue の書き方」に在ること（陽性対照つき）。作り直しの元の印の頭（`ORIGIN`）が、原本の spec-loop の
`references/handoff-issue.md` の「作り直しの元の印」と、写しの dev-loop の `references/spec-gap.md` の「作り直しの周」に 2 つの形で在り、
`absent-lines.md` と dev-loop の `SKILL.md` が同じ頭で指していること（陽性対照つき。#885）。仮回答の印は本体が `scaffold.py` の定数を読む（写さない）。
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
TARGET = "rebuild-scope.py"
DEV_LOOP = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop"
ABSENT_LINES = DEV_LOOP / "references" / "absent-lines.md"
SPEC_GAP = DEV_LOOP / "references" / "spec-gap.md"
DEV_LOOP_SKILL = DEV_LOOP / "SKILL.md"
HANDOFF = REAL_REPO / "plugins" / "spec-loop" / "references" / "handoff-issue.md"

HEADER = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
QA = (HEADER
      + "Q-001,要求確定（決定表）,シルバーで 10000 円未満の割引は？,A: 割引なし / B: 3% 割引,A,理由,"
        "A（暫定で採用。業務部 2026-10-21 の指示）,決定表 4 行目,暫定反映,\n"
      + "Q-002,仕様レビュー（Red Team）,金額が負なら？,A: 拒否する / B: 0 とみなす,A,理由,A（業務部が回答）,spec/order.md,反映済み,\n")
SPEC = "# 注文\n\n割引と取り消し。\n"
IR = {
    "spec_ir_version": 1, "title": "注文",
    "features": [
        {"id": "F-001", "title": "割引額を計算する", "source": ["spec/order.md"], "qa": ["Q-001"],
         "operation": {"id": "calc_discount", "method": "POST", "path": "/orders/discount",
                       "input": {"amount": {"type": "integer"}}, "output": {"discount": {"type": "integer"}},
                       "errors": ["INVALID_AMOUNT"]},
         "cases": [{"id": "F-001-C1", "title": "10000 円未満は割引なし", "input": {"amount": 9999},
                    "expected": {"discount": 0}, "qa": ["Q-001"]},
                   {"id": "F-001-C2", "title": "金額が負なら拒否する", "input": {"amount": -1},
                    "error": "INVALID_AMOUNT", "qa": ["Q-002"]}]},
        # 機能の qa だけが Q-001（暫定）と Q-002 を指す——どのケースも指さない
        {"id": "F-002", "title": "注文を取り消せるか", "source": ["spec/order.md"], "qa": ["Q-001", "Q-002"],
         "operation": {"id": "can_cancel", "method": "GET", "path": "/orders/cancelable",
                       "input": {"shipped": {"type": "boolean"}}, "output": {"ok": {"type": "boolean"}}},
         "cases": [{"id": "F-002-C1", "title": "発送前なら取り消せる", "input": {"shipped": False}, "expected": {"ok": True}}]},
    ],
}


# Red テストにしない受入基準（#1318）——先頭のセルを等幅にし、最後の列が Q&A の No の仕様の行（`acceptance`）を持つ機能
SCREEN_SPEC = "# 画面\n\n| 番号 | 確かめること | Q&A |\n| --- | --- | --- |\n| `F1-3` | 画面を閉じても入力が残る | Q-001 |\n"
IR_ACCEPTANCE = {
    "spec_ir_version": 1, "title": "画面",
    "features": [
        {"id": "F-003", "title": "入力を残す", "source": ["spec/screen.md"], "qa": [],
         "operation": {"id": "keep_input", "method": "GET", "path": "/screen/input",
                       "input": {"draft": {"type": "string"}}, "output": {"kept": {"type": "boolean"}}},
         "cases": [{"id": "F-003-C1", "title": "下書きを返す", "input": {"draft": "a"}, "expected": {"kept": True}}],
         "acceptance": ["| `F1-3` | 画面を閉じても入力が残る | Q-001 |"]},
    ],
}
# 画面でも確かめる印（#2141）——同じ仕様の行を、Red テストにしたケースの印から本文の小見出しに写させる（`acceptance` は書かない）
IR_SCREEN = json.loads(json.dumps(IR_ACCEPTANCE))
del IR_SCREEN["features"][0]["acceptance"]
IR_SCREEN["features"][0]["cases"][0].update(ref="F1-3", also=["screen"])


def decision(marker: bool, title: str, lines: str) -> tuple[str, str]:
    body = ("<!-- cruise-decision: #877 -->\n\n" if marker else "") + (
        "- 何が起きたか: 推奨で決めた\n- あなたが選べること: A（推奨）／B\n- 何もしなければ: A のまま\n\n"
        "重さ: 済んだこと（取り消すなら revert が要る）\n" + lines + "\n## 背景\n\n背景\n")
    return title, body


def issues_json(bodies: dict[str, str]) -> list[dict]:
    t20, b20 = decision(True, "要確認: 返品の受付期間を 7 日にした", "決めた値: 7 日\n影響する Issue: #11, #12\n")
    t21, b21 = decision(True, "返品の受付期間（前の書き方）", "")  # 印だけで題は前の形、台帳の行が無い
    t23, b23 = decision(False, "要確認: 印の無い確認の Issue", "決めた値: B\n影響する Issue: なし\n")
    t24, b24 = decision(True, "要確認: 説明つきの行", "決めた値: C\n影響する Issue: #11（#12 の後続）\n")
    t25, b25 = decision(True, "要確認: 入力に無い Issue を指す", "決めた値: D\n影響する Issue: #11, #99\n")
    t27, b27 = decision(True, "要確認: 空の決めた値", "決めた値: \n影響する Issue: #11\n")
    t28, b28 = decision(True, "要確認: 空の影響する Issue", "決めた値: E\n影響する Issue: \n")
    # 閉じのコメントの結果の行（#884）
    t29, b29 = decision(True, "要確認: 開き直して変えた", "決めた値: A\n影響する Issue: #11\n")
    t32, b32 = decision(True, "要確認: 形に反する結果", "決めた値: F\n影響する Issue: なし\n")
    t33, b33 = decision(True, "要確認: 本文と装飾の結果", "決めた値: G\n影響する Issue: なし\n確認の結果: 変えた: 本文の中\n")
    t34, b34 = decision(True, "要確認: 前の取り方", "決めた値: H\n影響する Issue: なし\n")
    t35, b35 = decision(True, "要確認: 頭の後ろに空白が無い", "決めた値: I\n影響する Issue: なし\n")
    t36, b36 = decision(True, "要確認: 写す前の値のまま", "決めた値: J\n影響する Issue: なし\n")
    # 撤去の Issue（変化の印 remove）——Q-001 を根拠にしていても作り直す範囲に数えない
    removal = bodies["F-002"].replace("<!-- spec-loop-change: add; base=none -->", "<!-- spec-loop-change: remove; base=v1 -->")
    assert removal != bodies["F-002"]
    found = [
        {"number": 11, "title": "F-001: 割引額を計算する", "state": "OPEN", "body": bodies["F-001"]},
        {"number": 12, "title": "F-002: 注文を取り消せるか", "state": "CLOSED", "body": bodies["F-002"]},
        {"number": 20, "title": t20, "state": "OPEN", "body": b20},
        {"number": 21, "title": t21, "state": "OPEN", "body": b21},
        {"number": 22, "title": "ふつうの Issue", "state": "OPEN", "body": "Q-001 に触れているが spec-loop の Issue ではない\n"},
        {"number": 23, "title": t23, "state": "CLOSED", "body": b23},
        {"number": 24, "title": t24, "state": "OPEN", "body": b24},
        {"number": 25, "title": t25, "state": "OPEN", "body": b25},
        {"number": 26, "title": "F-002: 注文を取り消せるか（v2 で撤去）", "state": "OPEN", "body": removal},
        {"number": 27, "title": t27, "state": "OPEN", "body": b27},
        {"number": 28, "title": t28, "state": "OPEN", "body": b28},
        {"number": 29, "title": t29, "state": "CLOSED", "body": b29,
         "comments": [{"body": "<!-- dev-loop: 子 #1 --> PR は #5"}, {"body": "承認します\n確認の結果: 推奨のまま"},
                      {"body": "開き直す"}, {"body": "やはり変える\r\n確認の結果: 変えた: 14 日\r\n"}]},
        {"number": 32, "title": t32, "state": "CLOSED", "body": b32, "comments": [{"body": "確認の結果: 変えた: "}]},
        {"number": 33, "title": t33, "state": "CLOSED", "body": b33,
         "comments": [{"body": "**確認の結果: 変えた: 装飾**"}, {"body": "閉じます。確認の結果: 変えた: 文の途中"}]},
        {"number": 34, "title": t34, "state": "OPEN", "body": b34, "no_comments": True},
        {"number": 35, "title": t35, "state": "CLOSED", "body": b35,
         "comments": [{"body": "確認の結果: 推奨のまま"}, {"body": "確認の結果:変えた: K"}]},
        {"number": 36, "title": t36, "state": "CLOSED", "body": b36, "comments": [{"body": "確認の結果: 変えた: <新しい値>"}]},
    ]
    for issue in found:  # `comments` の鍵は #34（前の取り方）だけ持たない
        if not issue.pop("no_comments", False):
            issue.setdefault("comments", [])
    found[[i["number"] for i in found].index(23)]["comments"] = [{"body": "承認します。\n\n確認の結果: 推奨のまま"}]
    return found


class Case:
    def __init__(self, name: str, args: tuple[str, ...], code: int, has: tuple[str, ...] = (), lacks: tuple[str, ...] = (),
                 data=None, bundle: str = "", starts: str = ""):
        self.name, self.args, self.code, self.has, self.lacks, self.data = name, args, code, has, lacks, data
        self.starts = starts  # 標準出力がこれで始まる（下書きの先頭の行。#885）
        self.bundle = bundle  # まとめた本文の Issue だけの入力（`bundle`・改行を CRLF にした `crlf`）に当てる（#876）


CASES = [
    Case("暫定の Q-001", ("Q-001",), 0,
         ("Q-001（仮回答——本文に印がある）: 作り直す範囲 2 件", "#11 F-001: 割引額を計算する [OPEN]（F-001）——受入基準 `F-001-C1`",
          "#12 F-002: 注文を取り消せるか [CLOSED]（F-002）——ケースに無い（機能全体）"), ("`F-001-C2`", "#22")),
    Case("確定の Q-002", ("Q-002",), 0,
         ("Q-002: 作り直す範囲 2 件", "（F-001）——受入基準 `F-001-C2`", "（F-002）——ケースに無い（機能全体）"),
         ("仮回答", "`F-001-C1`")),
    Case("確認の Issue", ("#20",), 0, ("#20 要確認: 返品の受付期間を 7 日にした [OPEN]", "  決めた値: 7 日",
                                     "  影響する Issue: 2 件（作り直す範囲）", "  - #11 F-001: 割引額を計算する [OPEN]", "  - #12 F-002: 注文を取り消せるか [CLOSED]")),
    Case("印の無い確認の Issue（題で見分ける）", ("23",), 0, ("決めた値: B", "影響する Issue: なし", "  確認の結果: 推奨のまま")),
    Case("確認の結果がまだ無い", ("#20",), 0, ("  確認の結果: 結果なし",)),
    Case("開き直して変えた（最後の結果の行を採る）", ("#29",), 0, ("  確認の結果: 変えた: 14 日",), ("推奨のまま",)),
    Case("結果の行が形に反する", ("#32",), 1, ("結果の行が決まりの形でない（'確認の結果: 変えた: '）",)),
    Case("頭の後ろに空白が無い結果の行", ("#35",), 1, ("結果の行が決まりの形でない（'確認の結果:変えた: K'）",), ("推奨のまま",)),
    Case("写す前の値のままの結果の行", ("#36",), 1, ("結果の行が決まりの形でない（'確認の結果: 変えた: <新しい値>'）",)),
    Case("本文と装飾の結果の行は読まない", ("#33",), 0, ("  確認の結果: 結果なし",), ("本文の中", "変えた: 装飾", "文の途中")),
    Case("comments の無い入力", ("#34",), 0, ("  確認の結果: 読んでいない",), ("結果なし",)),
    Case("変わった確認だけ", ("--changed",), 1,
         ("変わった確認（確認の結果: 変えた）: 1 件",
          "#29 要確認: 開き直して変えた [CLOSED]——決めた値: A／影響する Issue: #11／確認の結果: 変えた: 14 日",
          "引けない——#32 要確認: 形に反する結果", "引けない——#34 要確認: 前の取り方",
          "引けない——#33 要確認: 本文と装飾の結果 [CLOSED]: 閉じたが 確認の結果: の行が無い"), ("#23 要確認", "#20 要確認", "#21 ")),
    Case("変えた確認の範囲を引ききれない", ("--changed",), 1,
         ("変わった確認（確認の結果: 変えた）: 3 件", "引けない——#40 要確認: 入力に無い Issue [CLOSED]: 影響する Issue #99 が入力に無い",
          "引けない——#41 要確認: 説明つき [CLOSED]: 台帳の行が決まりの形でない（作り直す範囲を引けない）",
          "引けない——#45 要確認: 台帳の行が無い [CLOSED]: 台帳の行が無い（前の書き方）（作り直す範囲を引けない）"), bundle="broken"),
    Case("変わった確認だけ（読めるものだけの入力）", ("--changed",), 0, ("変わった確認（確認の結果: 変えた）: 1 件", "#29 要確認"),
         ("引けない",), bundle="decided"),
    Case("--changed と番号", ("--changed", "#20"), 2, ("一緒には渡せない",)),
    Case("台帳の行が無い確認の Issue", ("#21",), 1, ("台帳の行（決めた値:・影響する Issue:）が無い",)),
    Case("影響する Issue に説明を添えた行", ("#24",), 1, ("台帳の行が決まりの形でない（'影響する Issue: #11（#12 の後続）'）",),
         ("#12 F-002",)),
    Case("影響する Issue が入力に無い", ("#25",), 1, ("#99（入力に無い", "#11 F-001")),
    Case("空の決めた値の行", ("#27",), 1, ("台帳の行が決まりの形でない（'決めた値: '）",), ("前の書き方",)),
    Case("空の影響する Issue の行", ("#28",), 1, ("台帳の行が決まりの形でない（'影響する Issue: '）",), ("前の書き方",)),
    Case("確認の Issue でない", ("#22",), 1, ("#22: 確認の Issue でない",)),
    Case("入力に無い番号", ("#99",), 1, ("#99: 入力に無い",)),
    Case("本文に無い No", ("Q-S-009",), 1, ("Q-S-009: 根拠にした spec-loop の Issue が無い",)),
    Case("引けるものと引けないもの", ("Q-001", "#22"), 1, ("作り直す範囲 2 件", "確認の Issue でない")),
    # #1991: Issue に効かないと決めた暫定の行（provisional_unaffecting）の No——本文に無いので 1、挙げた行なら作り直す Issue は無いと添える
    Case("Issue に効かない暫定の行の No", ("Q-003",), 1,
         ("Q-003: 根拠にした spec-loop の Issue が無い", "中間表現の provisional_unaffecting に挙げた行なら", "作り直す Issue は無い——挙げていた時点の中間表現", "挙げていたかに依らず、入力の取り方（--limit・--state all。前の版で作った本文も入るか）と"),
         ("作り直す範囲",), bundle="unaffecting"),
    Case("Issue に効かない暫定の行の No（陽性対照: 機能が指す No は引ける）", ("Q-001",), 0,
         ("Q-001（仮回答——本文に印がある）: 作り直す範囲 2 件",), ("provisional_unaffecting",), bundle="unaffecting"),
    Case("下書き（Issue に効かない暫定の行の No）", ("--draft", "Q-003"), 1,
         ("下書きを出さない", "中間表現の provisional_unaffecting に挙げた行なら"), ("作り直しの元",), bundle="unaffecting"),
    Case("一覧", (), 0, ("仮回答（本文に仮回答の印がある Q&A）: 1 件", "  Q-001: #11（F-001）、#12（F-002）",
                        "推奨で決めた事項（確認の Issue）: 13 件（開いているもの 7 件・変えたもの 1 件）",
                        "#24 要確認: 説明つきの行 [OPEN]——台帳の行が決まりの形でない",
                        "#23 要確認: 印の無い確認の Issue [CLOSED]——決めた値: B／影響する Issue: なし／確認の結果: 推奨のまま",
                        "#34 要確認: 前の取り方 [OPEN]——決めた値: H／影響する Issue: なし／確認の結果: 読んでいない",
                        "#20 要確認: 返品の受付期間を 7 日にした [OPEN]——決めた値: 7 日／影響する Issue: #11、#12",
                        "#21 返品の受付期間（前の書き方） [OPEN]——台帳の行が無い", "#23 要確認: 印の無い確認の Issue [CLOSED]——決めた値: B"),
         ("Q-002: #",)),
    Case("まとめた本文の部分ごとに引く", ("Q-001",), 0,
         ("Q-001（仮回答——本文に印がある）: 作り直す範囲 2 件",
          "#30 F-001・F-002: 割引額を計算する／注文を取り消せるか [OPEN]（F-001）——受入基準 `F-001-C1`",
          "#30 F-001・F-002: 割引額を計算する／注文を取り消せるか [OPEN]（F-002）——ケースに無い（機能全体）"), bundle="bundle"),
    Case("改行が CRLF のまとめた本文", ("Q-001",), 0,
         ("作り直す範囲 2 件", "（F-001）——受入基準 `F-001-C1`", "（F-002）——ケースに無い（機能全体）"), bundle="crlf"),
    # Red テストにしない受入基準（#1318）の行は、Red テストのケースではない
    Case("Red テストにしない受入基準の行をケースに数えない", ("Q-001",), 1,
         ("Q-001: 根拠にした spec-loop の Issue が無い",), ("F1-3", "#50"), bundle="acceptance"),
    # 画面でも確かめる受入基準（#2141）が写す仕様の行も、Red テストのケースではない
    Case("画面でも確かめる受入基準の行をケースに数えない", ("Q-001",), 1,
         ("Q-001: 根拠にした spec-loop の Issue が無い",), ("F1-3", "#51"), bundle="screen"),
    # 作り直しの Issue の下書き（#885）
    Case("下書き（No）", ("--draft", "Q-001"), 0,
         ("## 作り直す範囲", "- #11 F-001: 割引額を計算する [OPEN]（F-001）——受入基準 `F-001-C1`",
          "- #12 F-002: 注文を取り消せるか [CLOSED]（F-002）——ケースに無い（機能全体）"), ("#26", "#22", "`F-001-C2`"),
         starts="作り直しの元: Q-001\n"),
    Case("下書き（変えた確認の Issue）", ("--draft", "#29"), 0,
         ("- 推奨で決めた値: A", "- 新しい値: 14 日", "## 作り直す範囲", "- #11 F-001: 割引額を計算する [OPEN]"),
         ("\n決めた値: ", "\n影響する Issue: ", "\n確認の結果: "), starts="作り直しの元: #29\n"),
    Case("下書き（結果がまだ無い確認の Issue）", ("--draft", "20"), 0,
         ("- 推奨で決めた値: 7 日", "- 新しい値: まだ無い（結果なし", "- #11 F-001", "- #12 F-002"), ("\n決めた値: ", "\n影響する Issue: ", "\n確認の結果: "),
         starts="作り直しの元: #20\n"),
    Case("下書き（影響する Issue が無い）", ("--draft", "#37"), 0, ("- 新しい値: L", "- なし（確認の Issue の影響する Issue が無い）"),
         starts="作り直しの元: #37\n", bundle="draft"),
    Case("下書き（まとめた本文）", ("--draft", "Q-001"), 0, ("（F-001）——受入基準 `F-001-C1`", "（F-002）——ケースに無い（機能全体）"),
         starts="作り直しの元: Q-001\n", bundle="bundle"),
    Case("下書き（推奨のまま）", ("--draft", "#23"), 1, ("推奨のまま——作り直すものが無い",), ("作り直しの元",)),
    Case("下書き（影響する Issue が入力に無い）", ("--draft", "#25"), 1, ("#99（入力に無い", "下書きを出さない"), ("作り直しの元",)),
    Case("下書き（台帳の行が無い）", ("--draft", "#21"), 1, ("台帳の行（決めた値:・影響する Issue:）が無い", "下書きを出さない"), ("作り直しの元",)),
    Case("下書き（結果の行が形に反する）", ("--draft", "#32"), 1, ("結果の行が決まりの形でない", "下書きを出さない"), ("作り直しの元",)),
    Case("下書き（確認の Issue でない）", ("--draft", "#22"), 1, ("#22: 確認の Issue でない",), ("作り直しの元",)),
    Case("下書き（本文に無い No）", ("--draft", "Q-S-009"), 1, ("下書きを出さない",), ("作り直しの元",)),
    Case("--draft と No", ("--draft", "#29", "Q-001"), 2, ("一緒には渡せない",), ("作り直しの元",)),
    Case("--draft と --changed", ("--draft", "#29", "--changed"), 2, ("一緒には渡せない",), ("作り直しの元",)),
    Case("--draft の値が No でも番号でもない", ("--draft", "foo"), 2, ("'foo': Q&A の No",)),
    Case("--draft を 2 回", ("--draft", "#29", "--draft", "#20"), 2, ("1 回だけ渡す",), ("作り直しの元",)),
    Case("下書き（comments の無い入力）", ("--draft", "#34"), 1, ("推奨のままかを読めないので下書きを出さない",), ("作り直しの元",)),
    Case("下書き（閉じたが結果の行が無い）", ("--draft", "#33"), 1, ("開いていると読めないのに 確認の結果: の行が無い",), ("作り直しの元",)),
    Case("下書き（状態が入力に無く結果の行が無い）", ("--draft", "#38"), 1, ("[状態不明]: 開いていると読めないのに",), ("作り直しの元",),
         bundle="draft"),
    Case("No でも番号でもない引数", ("foo",), 2, ("'foo': Q&A の No",)),
    Case("JSON でない", (), 2, ("読めない",), data="{"),
    Case("配列でない", (), 2, ("Issue の配列でない",), data="{}"),
    Case("本文が文字列でない", (), 2, ("0 番目が Issue の形でない",), data=json.dumps([{"number": 1, "title": "t", "body": 1}])),
    Case("comments の形が違う", (), 2, ("0 番目の comments が",),
         data=json.dumps([{"number": 1, "title": "t", "body": "b", "comments": [{"body": 1}]}])),
    Case("草案の Issue を挙げる", ("--drafts",), 0, (
        "草案の Issue", "#60 T-plain [OPEN]（F-001）——仕様レビューの周: 回 2・基準コミット 記録していない",
        "#61 T-sha [OPEN]（F-001）——仕様レビューの周: 回 2・基準コミット 0123456789abcdef0123456789abcdef01234567",
        "#62 T-partner [OPEN]（F-001）", "#63 T-found [OPEN]（機能の印なし）——仕様レビューの周: 回 2・基準コミット なし（土台",
        "#64 T-noround [OPEN]（F-001）——仕様レビューの周: なし（実行の行が無い）",
        "#65 T-bundle [OPEN]（F-001）", "#65 T-bundle [OPEN]（F-002）"), bundle="drafted"),
    Case("--drafts と --draft", ("--drafts", "--draft", "Q-001"), 2, ("--drafts",), bundle="drafted"),
    Case("草案でない Issue だけなら挙げない", ("--drafts",), 0, ("草案の Issue は無い",), ("F-001（",)),
    Case("--drafts と番号", ("--drafts", "Q-001"), 2, ("--drafts",)),
    Case("--drafts と --changed", ("--drafts", "--changed"), 2, ("--drafts",)),
]

# (名前, 壊す箇所, 置き換え, 落ちるはずの試料)
MUTATIONS = [
    ("--drafts が連携先・土台を飛ばす", 'if not issue["body"].startswith(SPEC_LOOP_PREFIX):', 'if not issue["body"].startswith(HANDOFF_PREFIX):', "草案の Issue を挙げる"),
    ("--drafts が周なしを読まない", r'ROUND = re.compile(re.escape(scaffold.DRAFT_ROUND) + r"(回 [0-9]+|" + re.escape(scaffold.DRAFT_NO_ROUND) + ")")',
     r'ROUND = re.compile(re.escape(scaffold.DRAFT_ROUND) + r"(回 [0-9]+)")', "草案の Issue を挙げる"),
    ("--drafts が基準コミットの SHA を読まない", r'r"(`[0-9a-f]{40}`|" + re.escape(scaffold.BASE_UNRECORDED) + ")", re.M)', r'r"(" + re.escape(scaffold.BASE_UNRECORDED) + ")", re.M)',
     "草案の Issue を挙げる"),
    ("--drafts が連携先の機能を読まない", " or SPEC_FEATURE.search(spec)", "", "草案の Issue を挙げる"),
    ("--drafts が土台の基準コミットの無さを言う", "if has_base else", "if True else", "草案の Issue を挙げる"),
    ("--drafts がまとめた本文を部分に分けない", "        for part in parts(issue[\"body\"]):\n            spec = section(part, scaffold.SECTIONS[0])", "        for part in [issue[\"body\"]]:\n            spec = section(part, scaffold.SECTIONS[0])", "草案の Issue を挙げる"),
    ("--drafts と --draft を一緒に受ける", " or args.draft is not None):\n        print", "):\n        print", "--drafts と --draft"),
    ("草案の行の無い本文を飛ばさない", "            if line is None:\n                continue\n", "            if line is None:\n                pass\n",
     "草案でない Issue だけなら挙げない"),
    ("草案の周を読まない", "{found.group(1) if found else '読めない'}", "{'読めない'}", "草案の Issue を挙げる"),
    ("--drafts と番号を一緒に受ける", "    if args.drafts and (", "    if False and (", "--drafts と番号"),
    ("受入基準の節を小見出しの手前で切らない", "    return lines[:ends[0]] if ends else lines",
     "    return lines", "Red テストにしない受入基準の行をケースに数えない"),
    ("画面でも確かめる受入基準の手前で切らない", "if line in (scaffold.SCREEN_HEADING, scaffold.ACCEPTANCE_HEADING)]", "if line in (scaffold.ACCEPTANCE_HEADING,)]",
     "画面でも確かめる受入基準の行をケースに数えない"),
    ("表の暫定の印を外さない", "                    text = text[: -len(scaffold.PROVISIONAL_CELL)]\n", "                    pass\n",
     "暫定の Q-001"),
    ("仕様の行を読まない", "            if line.startswith(scaffold.PROVISIONAL_LINE):", "            if False:", "一覧"),
    ("Q&A の回答の節を読まない", "section(body, scaffold.SECTIONS[3])", 'section(body, "## 無い節")', "確定の Q-002"),
    ("ケースに無いのに機能全体と言わない", 'if cases else "ケースに無い（機能全体）"', 'if cases else ""', "確定の Q-002"),
    ("確認の Issue を印で見分けない", 'return bool(DECISION_MARKER.search(issue["body"])) or ', "return ",
     "台帳の行が無い確認の Issue"),
    ("確認の Issue を題で見分けない", ' or issue["title"].startswith(DECISION_TITLE)', "",
     "印の無い確認の Issue（題で見分ける）"),
    ("影響する Issue を読まない", 'self.affects = [int(n) for n in re.findall(r"#([0-9]+)", rest)]', "self.affects = []",
     "確認の Issue"),
    ("台帳の行が無いのを引けたと言う", "    if d.value is None or d.affects is None:\n        missing",
     "    if False:\n        missing", "台帳の行が無い確認の Issue"),
    ("空の決めた値の行を無いと読む", "                if not self.value:\n", "                if False:\n", "空の決めた値の行"),
    ("空の影響する Issue の行を無いと読む", "                    self.malformed = line\n", "                    self.malformed = rest or None\n",
     "空の影響する Issue の行"),
    ("撤去の Issue も作り直す範囲に数える", ' and not REMOVAL.search(i["body"])\n', "\n", "暫定の Q-001"),
    ("説明の中の番号も影響する Issue に数える", "                elif AFFECTS_LIST.fullmatch(rest):", "                elif True:",
     "影響する Issue に説明を添えた行"),
    ("入力に無い影響する Issue でも 0", "    return not absent and d.result_malformed is None, out",
     "    return d.result_malformed is None, out", "影響する Issue が入力に無い"),
    ("引けない番号でも 0", "        code = code or (0 if ok else 1)", "        code = 0", "確認の Issue でない"),
    ("入力の Issue の形を見ない", "        if not (isinstance(issue, dict)", "        if False and not (isinstance(issue, dict)",
     "本文が文字列でない"),
    ("spec-loop の Issue を見分けない", 'handoffs = [Handoff(i, part) for i in issues if i["body"].startswith(HANDOFF_PREFIX) and',
     "handoffs = [Handoff(i, part) for i in [] if False and", "暫定の Q-001"),
    ("まとめた本文を部分に分けない", "    return [body[a:b] for a, b in zip(starts, starts[1:] + [len(body)])] or [body]",
     "    return [body]", "まとめた本文の部分ごとに引く"),
    ("CRLF の部分の頭を見ない", 'FEATURE.pattern + r"[ \\t]*\\r?$"', 'FEATURE.pattern + r"[ \\t]*$"', "改行が CRLF のまとめた本文"),
    ("結果の行を読まない", "                if not line.startswith(RESULT.rstrip()):", "                if True:",
     "印の無い確認の Issue（題で見分ける）"),
    ("最初の結果の行を採る", "self.result, self.result_malformed = rest, None", "self.result, self.result_malformed = self.result or rest, None",
     "開き直して変えた（最後の結果の行を採る）"),
    ("形に反する結果の行を採る", "self.result, self.result_malformed = None, line", "self.result, self.result_malformed = rest, None",
     "結果の行が形に反する"),
    ("結果の行が形に反しても 0", "    return not absent and d.result_malformed is None, out", "    return not absent, out",
     "結果の行が形に反する"),
    ("本文の結果の行も読む", "        for comment in comments or []:", '        for comment in (comments or []) + [{"body": issue["body"]}]:',
     "本文と装飾の結果の行は読まない"),
    ("comments の鍵が無いのを結果なしと読む", "self.comments_read = comments is not None", "self.comments_read = True",
     "comments の無い入力"),
    ("番号の引きに結果を出さない", 'out = [label(issue), f"  {RESULT}{d.outcome()}"]', "out = [label(issue)]",
     "印の無い確認の Issue（題で見分ける）"),
    ("一覧に結果を出さない", '——{entry(d)}／{RESULT}{d.outcome()}")', '——{entry(d)}")', "一覧"),
    ("comments の形を見ない", "        if not (isinstance(comments, list)", "        if False and not (isinstance(comments, list)",
     "comments の形が違う"),
    ("--changed が変えた以外も出す", "hits = [d for d in ordered if d.changed()]", "hits = [d for d in ordered if True]",
     "変わった確認だけ"),
    ("--changed で読めないものを黙る", "    return not bad, out, bad", "    return True, out, []", "変わった確認だけ"),
    ("頭の後ろに空白が無い行を読まない", "if not line.startswith(RESULT.rstrip()):", "if not line.startswith(RESULT):",
     "頭の後ろに空白が無い結果の行"),
    ("写す前の値のままの行を採る", 'and not (value.startswith("<") and value.endswith(">"))', "", "写す前の値のままの結果の行"),
    ("--changed で閉じて結果なしを黙る", "        elif closed and d.result is None:", "        elif False:", "変わった確認だけ"),
    ("--changed で変えた確認の台帳を見ない", "        elif d.changed() and (d.malformed is not None", "        elif False and (d.malformed is not None",
     "変えた確認の範囲を引ききれない"),
    ("--changed で影響する Issue の入力を見ない", "        elif d.changed() and (absent := ", "        elif False and (absent := ",
     "変えた確認の範囲を引ききれない"),
    ("--changed と番号を一緒に受ける", "    if args.changed and args.keys:", "    if False:", "--changed と番号"),
    ("No の下書きの先頭に印を付けない", '    out = [f"{ORIGIN}{no}", "",', '    out = ["", "",', "下書き（No）"),
    ("確認の Issue の下書きの先頭に印を付けない", '    out = [f"{ORIGIN}#{number}", "",', '    out = ["", "",', "下書き（変えた確認の Issue）"),
    ("下書きにケースを出さない", '        out.append(f"- {label(h.issue)}（{h.feature}）——{where(h, no)}")', '        out.append(f"- {label(h.issue)}（{h.feature}）")',
     "下書き（No）"),
    ("範囲が空の No でも下書きを出す", "    if not hits:\n        return False, [f\"{no}: 根拠にした spec-loop の Issue が無い——作り直す範囲が空",
     "    if False:\n        return False, [f\"{no}: 根拠にした spec-loop の Issue が無い——作り直す範囲が空", "下書き（本文に無い No）"),
    ("本文に無い No に挙げた行の案内を添えない",
     "の本文のどれも、この No を挙げていない）。{UNAFFECTING_HINT}\"]", "の本文のどれも、この No を挙げていない）\"]",
     "Issue に効かない暫定の行の No"),
    ("下書きを出さない No に挙げた行の案内を添えない", "下書きを出さない。{UNAFFECTING_HINT}\"]", "下書きを出さない\"]",
     "下書き（Issue に効かない暫定の行の No）"),
    ("推奨のままでも下書きを出す", "    if d.result == KEPT:\n", "    if False:\n", "下書き（推奨のまま）"),
    ("引けない確認の Issue でも下書きを出す", "    if not ok:\n        return False, lines + [", "    if False:\n        return False, lines + [",
     "下書き（影響する Issue が入力に無い）"),
    ("新しい値を出さない", "    new = d.result[len(CHANGED):] if d.changed() else", '    new = "" if d.changed() else', "下書き（変えた確認の Issue）"),
    ("結果がまだ無いと言わない", 'else f"まだ無い（{d.outcome()}）"', 'else ""', "下書き（結果がまだ無い確認の Issue）"),
    ("影響する Issue を並べない", '    out += [f"- {label(issues[n])}" for n in d.affects] or', "    out += [] or", "下書き（変えた確認の Issue）"),
    ("影響する Issue が無いと言わない", '["- なし（確認の Issue の影響する Issue が無い）"]', "[]", "下書き（影響する Issue が無い）"),
    ("下書きの値を台帳の行の頭で書く", 'f"- 推奨で決めた値: {d.value}"', 'f"{DECIDED}{d.value}"', "下書き（変えた確認の Issue）"),
    ("--draft と No を一緒に受ける", "    if args.draft is not None and (args.keys or args.changed):", "    if False:", "--draft と No"),
    ("--draft と --changed を一緒に受ける", "(args.keys or args.changed)", "(args.keys)", "--draft と --changed"),
    ("--draft を 2 回でも受ける", "    if args.draft is not None and len(args.draft) > 1:", "    if False:", "--draft を 2 回"),
    ("comments が無くても下書きを出す", "    if not d.comments_read:\n        return False, [f\"{label(d.issue)}: {RESULT}{d.outcome()}——推奨",
     "    if False:\n        return False, [f\"{label(d.issue)}: {RESULT}{d.outcome()}——推奨", "下書き（comments の無い入力）"),
    ("閉じて結果なしでも下書きを出す", '    if (d.issue.get("state") or "").upper() != "OPEN" and d.result is None:', "    if False:",
     "下書き（閉じたが結果の行が無い）"),
    ("状態が無いのを開いていると読む", '(d.issue.get("state") or "").upper() != "OPEN"', '(d.issue.get("state") or "OPEN").upper() != "OPEN"',
     "下書き（状態が入力に無く結果の行が無い）"),
]

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


# 仕様レビューの記録（#1044）——scaffold.py は作業中の版の最後の実行の行が `抜けた` でなければ作らない
PASSED_RECORD = "回,日付,結果,条件2〜4,要求の行,決定表の行,テストケース,仕様の行,判断,機能\n1,2026-11-01,抜けた,満たす,1,1,1,1,-,-\n"


# 基盤要件の表（#2015——表が無ければ scaffold.py は言語が決まっていないとして止まる）。言語は Python で、根拠の Q&A の行を Q&A 表に足して置く
INFRA_QA_ROWS = "".join(f"Q-F-00{n},実現性・コスト,{what}は？,A: x / B: y,A,理由,A（業務部が回答）,shared/infra.csv,反映済み,A が安い\n"
                        for n, what in ((1, "言語"), (2, "DBMS"), (3, "どこで動かすか")))
INFRA_CSV = ("項目,決定,理由,費用への影響,水準,根拠,状態\n言語,Python 3.12,保守の担当が読める,なし,,Q-F-001,決定\n"
             "DBMS,PostgreSQL 16,ライセンスが要らない,なし,,Q-F-002,決定\nホスティング環境,AWS,既存の契約,なし,,Q-F-003,決定\n")


def make_bodies(work: Path, scripts: Path) -> dict[str, str]:
    """本物の `scaffold.py --provisional` で本文を作る。`bundle` の鍵に、F-001 と F-002 をまとめた本文（`--bundle`。#876）も入れる。"""
    repo = work / "repo"
    base = repo / "docs" / "v1"
    (base / "shared").mkdir(parents=True)
    (base / "spec").mkdir(parents=True)
    (base / "shared" / "qa.csv").write_text(QA + INFRA_QA_ROWS, encoding="utf-8")
    (base / "shared" / "infra.csv").write_text(INFRA_CSV, encoding="utf-8")
    (base / "spec" / "order.md").write_text(SPEC, encoding="utf-8")
    (base / "spec" / "spec_ir.json").write_text(json.dumps(IR, ensure_ascii=False, indent=2), encoding="utf-8")
    (repo / "spec-review").mkdir()
    (repo / "spec-review" / "v1.csv").write_text(PASSED_RECORD, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(scripts / "scaffold.py"), "--repo", str(repo), "--provisional"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    issues = repo / "build" / "scaffold" / "issues"
    found = {p.stem: p.read_text(encoding="utf-8") for p in sorted(issues.glob("F-*.md"))}
    proc = subprocess.run([sys.executable, "-I", str(scripts / "scaffold.py"), "--repo", str(repo), "--provisional",
                           "--bundle", "F-001,F-002"], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    found["bundle"] = (issues / "bundle-F-001-F-002.md").read_text(encoding="utf-8")
    found["acceptance"] = acceptance_body(work, scripts)
    found["screen"] = acceptance_body(work, scripts, "repo-screen", IR_SCREEN)
    return found


def acceptance_body(work: Path, scripts: Path, name: str = "repo-acceptance", ir: dict = IR_ACCEPTANCE) -> str:
    """`acceptance`（`IR_SCREEN` なら画面でも確かめる印）を書いた機能（F-003）の本文を、本物の `scaffold.py --provisional` で作る（別の正本。#1318）。"""
    repo = work / name
    base = repo / "docs" / "v1"
    (base / "shared").mkdir(parents=True)
    (base / "spec").mkdir(parents=True)
    # どの機能の qa からも指さないので、Q-001 は反映済みにする（暫定のままだと scaffold が作らない）
    (base / "shared" / "qa.csv").write_text(QA.replace("A（暫定で採用。業務部 2026-10-21 の指示）", "A（業務部が回答）").replace("暫定反映", "反映済み")
                                            + INFRA_QA_ROWS, encoding="utf-8")
    (base / "shared" / "infra.csv").write_text(INFRA_CSV, encoding="utf-8")
    (base / "spec" / "screen.md").write_text(SCREEN_SPEC, encoding="utf-8")
    (base / "spec" / "spec_ir.json").write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")
    (repo / "spec-review").mkdir()
    (repo / "spec-review" / "v1.csv").write_text(PASSED_RECORD, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(scripts / "scaffold.py"), "--repo", str(repo), "--provisional"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return (repo / "build" / "scaffold" / "issues" / "F-003.md").read_text(encoding="utf-8")


# Issue に効かないと決めた暫定の行（#1991 の再現）——どの機能も指さない `暫定反映` の Q-003 を `provisional_unaffecting` に挙げる
QA_UNAFFECTING = QA + "Q-003,要求確定（目的）,効果の指標をどう測るか,A: 月次 / B: 週次,A,理由,A（暫定で採用）,requirements/purposes.csv,暫定反映,\n"
UNAFFECTING_REASON = "目的の指標の測り方で、どの機能の振る舞いにも効かない"


def unaffecting_bodies(work: Path, scripts: Path) -> tuple[dict[str, str], str]:
    """Q-003 を `provisional_unaffecting` に挙げた正本から、本物の `scaffold.py --provisional` で本文を作る（#1991）。生成の出力も返す。"""
    repo = work / "repo-unaffecting"
    base = repo / "docs" / "v1"
    (base / "shared").mkdir(parents=True)
    (base / "spec").mkdir(parents=True)
    (base / "shared" / "qa.csv").write_text(QA_UNAFFECTING + INFRA_QA_ROWS, encoding="utf-8")
    (base / "shared" / "infra.csv").write_text(INFRA_CSV, encoding="utf-8")
    (base / "spec" / "order.md").write_text(SPEC, encoding="utf-8")
    ir = dict(IR, provisional_unaffecting=[{"qa": "Q-003", "reason": UNAFFECTING_REASON}])
    (base / "spec" / "spec_ir.json").write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")
    (repo / "spec-review").mkdir()
    (repo / "spec-review" / "v1.csv").write_text(PASSED_RECORD, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(scripts / "scaffold.py"), "--repo", str(repo), "--provisional"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    issues = repo / "build" / "scaffold" / "issues"
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(issues.glob("F-*.md"))}, proc.stdout + proc.stderr


def draft_body(work: Path, scripts: Path) -> str:
    """仕様レビューを抜けていない（最後の実行の行が `抜けていない`・周 2）正本から、本物の `scaffold.py --draft` で F-001 の本文を作る（#2085）。"""
    repo = work / "repo-draft"
    base = repo / "docs" / "v1"
    (base / "shared").mkdir(parents=True)
    (base / "spec").mkdir(parents=True)
    (base / "shared" / "qa.csv").write_text(QA + INFRA_QA_ROWS, encoding="utf-8")
    (base / "shared" / "infra.csv").write_text(INFRA_CSV, encoding="utf-8")
    (base / "spec" / "order.md").write_text(SPEC, encoding="utf-8")
    (base / "spec" / "spec_ir.json").write_text(json.dumps(IR, ensure_ascii=False, indent=2), encoding="utf-8")
    (repo / "spec-review").mkdir()
    (repo / "spec-review" / "v1.csv").write_text(PASSED_RECORD.replace("抜けた", "抜けていない") + "2,2026-11-02,抜けていない,満たさない,1,1,1,1,-,-\n",
                                                 encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(scripts / "scaffold.py"), "--repo", str(repo), "--provisional", "--draft"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")


def scaffold_draft_no_round(scripts: Path) -> str:
    return constant((scripts / "scaffold.py").read_text(encoding="utf-8"), "DRAFT_NO_ROUND") or ""


def run_case(scripts: Path, data: Path, case: Case) -> str | None:
    target = data.parent / f"{case.bundle}.json" if case.bundle else data
    if case.data is not None:
        target = data.parent / f"bad-{abs(hash(case.name))}.json"
        target.write_text(case.data, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--issues", str(target), *case.args],
                          capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    if case.starts and not proc.stdout.startswith(case.starts):
        return f"標準出力が {case.starts!r} で始まらない: {proc.stdout[:200]!r}"
    if proc.returncode != case.code:
        return f"exit={proc.returncode}（期待 {case.code}）{out[-500:]}"
    for needle in case.has:
        if needle not in out:
            return f"出力に {needle!r} が無い: {out[-500:]}"
    for needle in case.lacks:
        if needle in out:
            return f"出力に {needle!r} がある: {out[-500:]}"
    return None


def constant(source: str, name: str):
    found = re.search(rf"^{name} = (.+)$", source, flags=re.MULTILINE)
    return ast.literal_eval(found.group(1)) if found else None


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="test-rebuild-scope-")).resolve()
    assert REAL_REPO not in work.parents
    try:
        scripts = work / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        bodies = make_bodies(work, scripts)
        check("scaffold が F-001・F-002 の本文を作った", sorted(bodies) == ["F-001", "F-002", "acceptance", "bundle", "screen"], f"{sorted(bodies)}")
        check("陽性対照: 受入基準の本文に、Red テストにしない受入基準の小見出しと、Q&A の No を持つ表の行がある",
              "### Red テストにしない受入基準" in bodies["acceptance"] and "| `F1-3` | 画面を閉じても入力が残る | Q-001 |" in bodies["acceptance"])
        data = work / "issues.json"
        data.write_text(json.dumps(issues_json(bodies), ensure_ascii=False), encoding="utf-8")
        (work / "bundle.json").write_text(json.dumps([{"number": 30, "title": "F-001・F-002: 割引額を計算する／注文を取り消せるか",
                                                        "state": "OPEN", "body": bodies["bundle"]}], ensure_ascii=False),
                                          encoding="utf-8")
        (work / "acceptance.json").write_text(json.dumps([{"number": 50, "title": "F-003: 入力を残す", "state": "OPEN",
                                                            "body": bodies["acceptance"]}], ensure_ascii=False), encoding="utf-8")
        check("陽性対照: 印のある本文に、画面でも確かめる受入基準の小見出しと、Q&A の No を持つ表の行があり、Red テストにしない受入基準は無い",
              "### 画面でも確かめる受入基準" in bodies["screen"] and "| `F1-3` | 画面を閉じても入力が残る | Q-001 |" in bodies["screen"]
              and "### Red テストにしない受入基準" not in bodies["screen"])
        (work / "screen.json").write_text(json.dumps([{"number": 51, "title": "F-003: 入力を残す", "state": "OPEN",
                                                        "body": bodies["screen"]}], ensure_ascii=False), encoding="utf-8")
        drafted = draft_body(work, scripts)
        check("陽性対照: 草案の本文に草案の行がある", "\n- 草案: " in drafted and "仕様レビューの周: 回 2" in drafted, drafted[:400])
        sha = "0123456789abcdef0123456789abcdef01234567"
        base_re = re.compile(r"^- 基準コミット: .*$", re.M)
        feature_re = re.compile(r"^<!-- spec-loop-feature: F-001 -->$", re.M)
        variants = [
            (60, "T-plain", drafted),
            (61, "T-sha", base_re.sub(f"- 基準コミット: `{sha}`（HEAD）", drafted)),
            (62, "T-partner", "<!-- spec-loop-partner-of: F-001@wms -->\n" + feature_re.sub("", drafted.split("\n", 1)[1])),
            (63, "T-found", "<!-- spec-loop-foundation: v1 -->\n"
             + base_re.sub("", feature_re.sub("", drafted.split("\n", 1)[1])).replace("- 機能: `F-001` 割引額を計算する\n", "")),
            (65, "T-bundle", drafted.split("\n", 1)[0] + "\n<!-- spec-loop-bundle: F-001・F-002 -->\n" + drafted.split("\n", 1)[1] + "\n"
             + feature_re.sub("<!-- spec-loop-feature: F-002 -->", drafted).split("\n", 1)[1]),
            (64, "T-noround", drafted.replace("仕様レビューの周: 回 2", "仕様レビューの周: " + scaffold_draft_no_round(scripts))),
        ]
        (work / "drafted.json").write_text(json.dumps([{"number": n, "title": t, "state": "OPEN", "body": b} for n, t, b in variants],
                                                       ensure_ascii=False), encoding="utf-8")
        decided = [i for i in issues_json(bodies) if i["number"] in (11, 23, 29)]
        (work / "decided.json").write_text(json.dumps(decided, ensure_ascii=False), encoding="utf-8")
        changed_comment = [{"body": "確認の結果: 変えた: Z"}]
        broken = [{"number": 11, "title": "F-001", "state": "OPEN", "body": "x", "comments": []}]
        for number, title, lines in ((40, "要確認: 入力に無い Issue", "決めた値: A\n影響する Issue: #11, #99\n"),
                                     (41, "要確認: 説明つき", "決めた値: B\n影響する Issue: #11（説明）\n"),
                                     (45, "要確認: 台帳の行が無い", "")):
            t, b = decision(True, title, lines)
            broken.append({"number": number, "title": t, "state": "CLOSED", "body": b, "comments": changed_comment})
        (work / "broken.json").write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
        t37, b37 = decision(True, "要確認: 影響する Issue が無いまま変えた", "決めた値: K\n影響する Issue: なし\n")
        t38, b38 = decision(True, "要確認: 状態の無い入力", "決めた値: M\n影響する Issue: なし\n")
        (work / "draft.json").write_text(json.dumps([{"number": 37, "title": t37, "state": "CLOSED", "body": b37,
                                                       "comments": [{"body": "確認の結果: 変えた: L"}]},
                                                      {"number": 38, "title": t38, "body": b38, "comments": []}], ensure_ascii=False),
                                         encoding="utf-8")
        plain, generated = unaffecting_bodies(work, scripts)
        check("陽性対照: scaffold が Q-003 を Issue に効かない暫定の行と名指しし、どの本文にも Q-003 が無い",
              "Issue に効かない暫定の行 1 件（Q-003）" in generated and sorted(plain) == ["F-001", "F-002"]
              and not any("Q-003" in body for body in plain.values()), generated[-300:])
        (work / "unaffecting.json").write_text(json.dumps([
            {"number": 11, "title": "F-001: 割引額を計算する", "state": "OPEN", "body": plain["F-001"], "comments": []},
            {"number": 12, "title": "F-002: 注文を取り消せるか", "state": "OPEN", "body": plain["F-002"], "comments": []}],
            ensure_ascii=False), encoding="utf-8")
        (work / "crlf.json").write_text(json.dumps([{"number": 31, "title": "まとめた本文（CRLF）", "state": "OPEN",
                                                      "body": bodies["bundle"].replace("\n", "\r\n")}], ensure_ascii=False),
                                        encoding="utf-8")

        print("正しい本体")
        for case in CASES:
            problem = run_case(scripts, data, case)
            check(f"試料: {case.name}", problem is None, problem or "")

        print("写しの突き合わせ")
        source = (scripts / TARGET).read_text(encoding="utf-8")
        doc = ABSENT_LINES.read_text(encoding="utf-8")
        decided, affects = constant(source, "DECIDED"), constant(source, "AFFECTS")
        for name, value in (("DECIDED", decided), ("AFFECTS", affects)):
            check(f"{name} が absent-lines.md の確認の Issue の書き方に無い",
                  isinstance(value, str) and f"**`{value}" in doc.split("## 確認の Issue の書き方", 1)[1], f"{value!r}")
        result, kept, changed = constant(source, "RESULT"), constant(source, "KEPT"), constant(source, "CHANGED")
        closing = doc.split("### 閉じるときの結果の 1 行", 1)[-1].split("\n### ", 1)[0] if "### 閉じるときの結果の 1 行" in doc else ""

        def copies_in(text: str) -> bool:
            return None not in (result, kept, changed) and f"**`{result}{kept}`**" in text and f"**`{result}{changed}<" in text

        check("RESULT・KEPT・CHANGED が absent-lines.md の閉じるときの結果の 1 行に無い", copies_in(closing), f"{(result, kept, changed)!r}")
        # 陽性対照: 原本の側を言い換えると、突き合わせが落ちる（頭・推奨のまま・変えたのそれぞれ）
        for old, new in ((result, "確認結果: "), (f"{result}{kept}", f"{result}了承"), (f"{result}{changed}", f"{result}変更: ")):
            check(f"陽性対照: 原本の {old!r} を言い換えると突き合わせが落ちる",
                  isinstance(old, str) and old in closing and not copies_in(closing.replace(old, new)))
        check("陽性対照: 言い換えると当たらない",
              f"**`{decided}" not in doc.replace(decided or "?", "決定した値: ").split("## 確認の Issue の書き方", 1)[1])

        # 作り直しの元の印（#885）: 原本（handoff-issue.md）と写し（spec-gap.md）に 2 つの形、absent-lines.md と dev-loop の SKILL.md は頭で指す
        origin = constant(source, "ORIGIN")

        def section_of(text: str, heading: str) -> str:
            return text.split(heading + "\n", 1)[1].split("\n## ", 1)[0] if heading + "\n" in text else ""

        def forms_in(text: str) -> bool:
            return isinstance(origin, str) and f"**`{origin}<Q&A の No>`**" in text and f"**`{origin}#<確認の Issue の番号>`**" in text

        handoff = section_of(HANDOFF.read_text(encoding="utf-8"), "## 作り直しの元の印")
        gap = section_of(SPEC_GAP.read_text(encoding="utf-8"), "## 作り直しの周")
        check("ORIGIN が handoff-issue.md の作り直しの元の印（原本）に 2 つの形で無い", forms_in(handoff), f"{origin!r}")
        check("ORIGIN が spec-gap.md の作り直しの周（写し）に 2 つの形で無い", forms_in(gap), f"{origin!r}")
        check("absent-lines.md が作り直しの元の印の頭で指していない", isinstance(origin, str) and f"`{origin}#<この確認の Issue>`" in doc
              and "`references/spec-gap.md` の「作り直しの周」" in doc, f"{origin!r}")
        skill = DEV_LOOP_SKILL.read_text(encoding="utf-8")
        check("dev-loop の SKILL.md が作り直しの元の印の頭で指していない", isinstance(origin, str) and f"行頭が `{origin}` の行" in skill
              and "`references/spec-gap.md` の「作り直しの周」" in skill, f"{origin!r}")
        # 陽性対照: 原本・写しの側を言い換えると、突き合わせが落ちる
        for name, text in (("handoff-issue.md", handoff), ("spec-gap.md", gap)):
            check(f"陽性対照: {name} の作り直しの元の印を言い換えると突き合わせが落ちる",
                  isinstance(origin, str) and origin in text and not forms_in(text.replace(origin, "作り直し元: ")))


        print("--registered（#2087）")
        reg = work / "reg"
        reg.mkdir()
        hand_sha = "fedcba9876543210fedcba9876543210fedcba98"
        modify_marker = "<!-- spec-loop-change: modify; base=v1 -->"
        gen_f1 = bodies["F-001"]
        add_marker = "<!-- spec-loop-change: add; base=none -->"
        assert add_marker in gen_f1
        mod_f1 = gen_f1.replace(add_marker, modify_marker)
        hand = lambda fid, extra="": f"<!-- spec-loop-feature: {fid} -->\n{extra}\n手で起こした Issue（機能 {fid}）\n"
        hand_hash = f"<!-- spec-loop-hand: {hand_sha} -->"
        handoff_head = gen_f1.split("\n", 1)[0]
        bundle_mixed = (handoff_head + "\n<!-- spec-loop-bundle: F-001・F-002 -->\n<!-- spec-loop-feature: F-001 -->\n" + modify_marker
                        + "\n\n---\n<!-- spec-loop-feature: F-002 -->\n" + add_marker + "\n")
        partner_issue = ("<!-- spec-loop-partner: v1 -->\n<!-- spec-loop-partner-of: F-001@wms -->\n" + add_marker + "\n")
        found_issue = "<!-- spec-loop-foundation: v1 -->\n土台\n"

        def reg_entry(change: str, name: str, **extra) -> dict:
            return {"title": name, "change": change, "body": f"{name}.md", **extra}

        def iss(number: int, body: str, state: str = "OPEN") -> dict:
            return {"number": number, "title": f"I{number}", "state": state, "body": body}

        # (名前, 索引の項目と本文 {ファイル名: 本文}, Issue の一覧, 終了コード, 出力にあるもの, 出力に無いもの)
        def item(fid: str, change: str, body: str, **extra):
            return ({"feature": fid, **reg_entry(change, f"{fid}-{change}", **extra)}, {f"{fid}-{change}.md": body})

        REG = [
            ("手で起こした Issue は同じ機能", [item("F-001", "add", gen_f1)], [iss(70, hand("F-001", hand_hash))], 0,
             ("登録しない——既に #70 I70 [OPEN]（手で起こした（基準コミット " + hand_sha + "））", "登録する 0 件・登録しない 1 件"), ("登録する——",)),
            ("旗で作った草案も同じ機能", [item("F-001", "add", gen_f1)], [iss(71, drafted)], 0, ("登録しない——既に #71 I71 [OPEN]（旗で作った草案（--draft））",), ()),
            ("scaffold の本文（閉じたもの）も同じ機能", [item("F-002", "add", bodies["F-002"])], [iss(72, bodies["F-002"], "CLOSED")], 0,
             ("登録しない——既に #72 I72 [CLOSED]（scaffold が作った本文）",), ()),
            ("機能の印だけの本文", [item("F-003", "add", bodies["acceptance"])], [iss(73, hand("F-003"))], 0,
             ("#73 I73 [OPEN]（機能の印だけ（手で起こした））",), ()),
            ("手で起こした印の形が違う", [item("F-004", "add", gen_f1.replace("F-001", "F-004"))], [iss(74, hand("F-004", "<!-- spec-loop-hand: abc -->"))], 0,
             ("手で起こした（<!-- spec-loop-hand: …の印の形が違う）",), ()),
            ("同じ機能の Issue が無ければ登録する", [item("F-005", "add", gen_f1.replace("F-001", "F-005"))], [iss(70, hand("F-001", hand_hash))], 0,
             ("登録する——（同じ機能の Issue は無い）", "登録する 1 件・登録しない 0 件"), ("登録しない——",)),
            ("機能の id の前方一致では当たらない", [item("F-001", "add", gen_f1)], [iss(75, hand("F-0010", hand_hash))], 0, ("登録する——（同じ機能の Issue は無い）",), ("登録しない——",)),
            ("改行が CRLF の手で起こした Issue", [item("F-001", "add", gen_f1)], [iss(76, hand("F-001", hand_hash).replace("\n", "\r\n"))], 0,
             ("登録しない——既に #76", "手で起こした（基準コミット " + hand_sha + "）"), ()),
            ("modify は同じ変化の印があれば登録しない", [item("F-001", "modify", mod_f1)], [iss(77, mod_f1)], 0, ("F-001（modify）: 登録しない——既に #77",), ()),
            ("modify は前の版の Issue だけなら登録する", [item("F-001", "modify", mod_f1)], [iss(78, gen_f1)], 0,
             ("F-001（modify）: 登録する——（同じ機能の前の Issue: #78 I78 [OPEN]（scaffold が作った本文）。同じ変化の印は無い）",), ("登録しない——",)),
            ("modify は前の版が違う印では登録する", [item("F-001", "modify", mod_f1.replace("base=v1", "base=v2"))], [iss(79, mod_f1)], 0,
             ("F-001（modify）: 登録する——",), ("登録しない——",)),
            ("modify は手で起こした Issue だけなら登録する", [item("F-001", "modify", mod_f1)], [iss(70, hand("F-001", hand_hash))], 0,
             ("登録する——（同じ機能の前の Issue: #70 I70 [OPEN]（手で起こした",), ("登録しない——",)),
            ("remove も同じ変化の印で見る", [item("F-001", "remove", gen_f1.replace(add_marker, "<!-- spec-loop-change: remove; base=v1 -->"))],
             [iss(80, gen_f1.replace(add_marker, "<!-- spec-loop-change: remove; base=v1 -->"))], 0, ("F-001（remove）: 登録しない——既に #80",), ()),
            ("まとめた本文は機能の部分ごとに印を比べる", [item("F-002", "modify", bodies["F-002"].replace(add_marker, modify_marker))], [iss(81, bundle_mixed)], 0,
             ("F-002（modify）: 登録する——（同じ機能の前の Issue: #81",), ("登録しない——",)),
            ("まとめた本文に機能が含まれれば add は登録しない", [item("F-002", "add", bodies["F-002"])], [iss(30, bodies["bundle"])], 0, ("F-002（add）: 登録しない——既に #30",), ()),
            ("まとめた項目の一部の機能だけ当たれば一部だけ登録済みと言う", [({"features": ["F-001", "F-009"], **reg_entry("add", "bundle-x")},
                                                  {"bundle-x.md": bodies["bundle"].replace("F-002", "F-009")})], [iss(70, hand("F-001", hand_hash))], 0,
             ("F-001・F-009（add）: 一部だけ登録済み——F-001 は既に #70", "F-009 は無い", "一部だけ登録済み 1 件"), ("登録しない——", "登録する——")),
            ("同じ機能に複数の Issue が当たる一部だけ登録済み", [({"features": ["F-001", "F-009"], **reg_entry("add", "bundle-z")},
                                                  {"bundle-z.md": bodies["bundle"].replace("F-002", "F-009")})],
             [iss(70, hand("F-001", hand_hash)), iss(71, hand("F-001", hand_hash), "CLOSED")], 0, ("F-009 は無い", "#70 I70 [OPEN]", "#71 I71 [CLOSED]"), ("登録しない——",)),
            ("一部だけ登録済みに前の版の Issue を添える", [({"features": ["F-001", "F-002"], **reg_entry("modify", "bundle-m")},
                                             {"bundle-m.md": bundle_mixed.replace("<!-- spec-loop-feature: F-002 -->\n" + add_marker, "<!-- spec-loop-feature: F-002 -->\n" + modify_marker)})],
             [iss(85, bundle_mixed)], 0, ("一部だけ登録済み——F-001 は既に #85", "同じ機能の前の Issue: #85",), ()),
            ("まとめた本文の部分の頭の印に空白があっても部分を分ける", [item("F-002", "modify", bodies["F-002"].replace(add_marker, modify_marker))],
             [iss(87, bundle_mixed.replace("<!-- spec-loop-feature: F-002 -->", "<!-- spec-loop-feature: F-002 --> "))], 0,
             ("F-002（modify）: 登録する——",), ("登録しない——",)),
            ("印の行の前後に空白があっても種類を読む", [item("F-001", "add", gen_f1)], [iss(88, "  <!-- spec-loop-feature: F-001 --> \n" + hand_hash + " \n")], 0,
             ("手で起こした（基準コミット " + hand_sha + "）",), ("印の形が違う",)),
            ("まとめた項目の全部の機能が当たれば登録しない", [({"features": ["F-001", "F-002"], **reg_entry("add", "bundle-y")}, {"bundle-y.md": bodies["bundle"]})],
             [iss(30, bodies["bundle"])], 0, ("F-001・F-002（add）: 登録しない——既に #30",), ("一部だけ登録済み——",)),
            ("印の行の末尾に空白があっても当たる", [item("F-001", "add", gen_f1)], [iss(84, "<!-- spec-loop-feature: F-001 --> \n" + hand_hash + "\n")], 0,
             ("登録しない——既に #84",), ("登録する——",)),
            ("連携先の項目は連携先の印で引く", [({"feature": "F-001", "partner": "wms", "repo": "org/wms", **reg_entry("add", "partner-F-001-wms")},
                                          {"partner-F-001-wms.md": partner_issue})], [iss(82, partner_issue)], 0, ("F-001@wms（登録先 org/wms）（add）: 登録しない——既に #82",), ()),
            ("別の連携先の印では当たらない", [({"feature": "F-001", "partner": "erp", "repo": "org/erp", **reg_entry("add", "partner-F-001-erp")},
                                         {"partner-F-001-erp.md": partner_issue.replace("wms", "erp")})], [iss(82, partner_issue)], 0,
             ("F-001@erp（登録先 org/erp）（add）: 登録する——",), ("登録しない——",)),
            ("土台の項目は土台の印で引く", [({"foundation": True, **reg_entry("add", "foundation")}, {"foundation.md": found_issue})], [iss(83, found_issue)], 0,
             ("土台（add）: 登録しない——既に #83",), ()),
            ("索引の本文が無い", [({"feature": "F-001", **reg_entry("add", "missing")}, {})], [], 2, ("本文を読めない",), ()),
            ("索引の項目の形が違う", [({"feature": "F-001", "title": "x", "change": "oops", "body": "x.md"}, {"x.md": "x"})], [], 2, ("索引の項目の形でない",), ()),
            ("索引に機能の id が無い", [({**reg_entry("add", "noid")}, {"noid.md": "x"})], [], 2, ("機能の id",), ()),
            ("索引の変化の印が本文に無い modify", [item("F-001", "modify", "<!-- spec-loop-feature: F-001 -->\n")], [iss(77, mod_f1)], 0,
             ("F-001（modify）: 登録する——",), ("登録しない——",)),
        ]
        reg_mutations = [
            ("一部だけ当たったまとめた項目を丸ごと登録しないにする", " and len(hit_tags) < len(targets):", " and False:", "まとめた項目の一部の機能だけ当たれば一部だけ登録済みと言う"),
            ("印の行の空白を無視しない", 'any(l.strip() == line for l in body.splitlines())', 'any(l == line for l in body.splitlines())', "印の行の末尾に空白があっても当たる"),
            ("部分の頭の印の空白を許さない", 'FEATURE_LINE = re.compile(r"^[ \\t]*" + FEATURE.pattern + r"[ \\t]*\\r?$", re.M)', 'FEATURE_LINE = re.compile("^" + FEATURE.pattern + r"\\r?$", re.M)',
             "まとめた本文の部分の頭の印に空白があっても部分を分ける"),
            ("種類の判定が空白を無視しない", '    body = "\\n".join(l.strip() for l in body.splitlines())  # 印の行', '    body = body  # 印の行', "印の行の前後に空白があっても種類を読む"),
            ("手で起こした印を種類に出さない", 'if any(l.startswith(HAND_PREFIX) for l in body.splitlines()):', 'if False and any(l.startswith(HAND_PREFIX) for l in body.splitlines()):',
             "手で起こした Issue は同じ機能"),
            ("add でも変化の印を要る", 'if change == scaffold.ADD or item["foundation"]:', 'if item["foundation"]:', "手で起こした Issue は同じ機能"),
            ("modify が前の版の Issue で止まる", 'elif expected is not None and has_line(part, expected.group(0)):', "elif True:", "modify は前の版の Issue だけなら登録する"),
            ("印を前方一致で読む", 'any(l.strip() == line for l in body.splitlines())', 'any(l.startswith(line[:-4]) for l in body.splitlines())',
             "機能の id の前方一致では当たらない"),
            ("草案を種類に出さない", '"旗で作った草案（--draft）" if drafted else', '"scaffold が作った本文" if drafted else', "旗で作った草案も同じ機能"),
            ("閉じた Issue を数えない", "ordered = sorted(issues, key=lambda i: i[\"number\"])", "ordered = sorted([i for i in issues if i.get(\"state\") != \"CLOSED\"], key=lambda i: i[\"number\"])",
             "scaffold の本文（閉じたもの）も同じ機能"),
            ("まとめた本文を部分に分けない", "next((p for p in parts(body) if has_line(p, line)), None)", "next((p for p in [body] if has_line(p, line)), None)",
             "まとめた本文は機能の部分ごとに印を比べる"),
            ("連携先の印で引かない", 'scaffold.PARTNER_OF_MARKER.format(item["ids"][0], item["partner"])', 'scaffold.FEATURE_MARKER.format(item["ids"][0])',
             "連携先の項目は連携先の印で引く"),
            ("土台の印で引かない", '[("土台", scaffold.FOUNDATION_MARKER, None)]', '[("土台", scaffold.FEATURE_MARKER.format("F-000"), None)]', "土台の項目は土台の印で引く"),
            ("機能の印だけの本文を手で起こしたと言わない", '    return "機能の印だけ（手で起こした）"', '    return "scaffold が作った本文"', "機能の印だけの本文"),
            ("索引の形を見ない", 'entry.get("change") in (scaffold.ADD, scaffold.MODIFY, scaffold.REMOVE) and ', "", "索引の項目の形が違う"),
        ]

        def run_reg(scripts_dir: Path, name: str, entries, issues, extra_args=()) -> tuple[int, str]:
            d = work / f"reg-{abs(hash(name))}"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir()
            index = []
            for entry, files in entries:
                index.append(entry)
                for fname, text in files.items():
                    (d / fname).write_text(text, encoding="utf-8")
            (d / "index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            (d / "gh.json").write_text(json.dumps(issues, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run([sys.executable, "-I", str(scripts_dir / TARGET), "--issues", str(d / "gh.json"), "--registered", str(d / "index.json"), *extra_args],
                                  capture_output=True, text=True)
            return proc.returncode, proc.stdout + proc.stderr

        def reg_problem(scripts_dir: Path, case) -> str | None:
            name, entries, issues, code, has, lacks = case
            got, out = run_reg(scripts_dir, name, entries, issues)
            if got != code:
                return f"exit={got}（期待 {code}）{out[-400:]}"
            for needle in has:
                if needle not in out:
                    return f"出力に {needle!r} が無い: {out[-500:]}"
            for needle in lacks:
                if needle in out:
                    return f"出力に {needle!r} がある: {out[-500:]}"
            return None

        for case in REG:
            check(f"--registered: {case[0]}", reg_problem(scripts, case) is None, reg_problem(scripts, case) or "")
        # 索引が JSON でない・配列でない・--bodies の既定と指定・併用
        d = work / "reg-misc"
        d.mkdir()
        (d / "gh.json").write_text("[]", encoding="utf-8")
        (d / "bad.json").write_text("{", encoding="utf-8")
        (d / "obj.json").write_text("{}", encoding="utf-8")
        (d / "ok.json").write_text(json.dumps([{"feature": "F-001", "title": "t", "change": "add", "body": "b.md"}]), encoding="utf-8")
        (d / "sub").mkdir()
        (d / "sub" / "b.md").write_text(gen_f1, encoding="utf-8")

        def reg_misc(*args: str) -> tuple[int, str]:
            proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), "--issues", str(d / "gh.json"), *args], capture_output=True, text=True)
            return proc.returncode, proc.stdout + proc.stderr

        code, out = reg_misc("--registered", str(d / "bad.json"))
        check("--registered: 索引が JSON でない", code == 2 and "読めない" in out, out)
        code, out = reg_misc("--registered", str(d / "obj.json"))
        check("--registered: 索引が配列でない", code == 2 and "索引の配列でない" in out, out)
        code, out = reg_misc("--registered", str(d / "ok.json"), "--bodies", str(d / "sub"))
        check("--registered: --bodies の本文を読む", code == 0 and "登録する 1 件" in out, out)
        code, out = reg_misc("--registered", str(d / "ok.json"))
        check("--registered: 既定は索引と同じディレクトリ（本文が無ければ 2）", code == 2 and "本文を読めない" in out, out)
        for extra in (("--drafts",), ("--changed",), ("Q-001",), ("--draft", "Q-001")):
            code, out = reg_misc("--registered", str(d / "ok.json"), "--bodies", str(d / "sub"), *extra)
            check(f"--registered と {extra[0]} は一緒に渡せない", code == 2 and "一緒には渡せない" in out, out)
        code, out = reg_misc("--bodies", str(d / "sub"))
        check("--bodies だけでは 2", code == 2 and "--bodies は --registered と一緒に" in out, out)

        # 手で起こした Issue の印（#2087）: 原本の文書が印の頭を持ち、scaffold の SKILL.md が --registered で指す
        hand_prefix = (constant((scripts / "scaffold.py").read_text(encoding="utf-8"), "HAND_MARKER") or "?").split("{}", 1)[0]
        hand_doc = section_of(HANDOFF.read_text(encoding="utf-8"), "## 手で起こした Issue の印")
        scaffold_skill = (REAL_REPO / "plugins" / "spec-loop" / "skills" / "scaffold" / "SKILL.md").read_text(encoding="utf-8")
        check("HAND_MARKER の頭が handoff-issue.md の「手で起こした Issue の印」に無い", hand_prefix.startswith("<!-- spec-loop-hand") and f"`{hand_prefix}<基準コミット> -->`" in hand_doc, f"{hand_prefix!r}")
        check("陽性対照: 原本の印を言い換えると突き合わせが落ちる", f"`{hand_prefix}<基準コミット> -->`" not in hand_doc.replace(hand_prefix, "<!-- spec-loop-by-hand: "))
        check("scaffold の SKILL.md が rebuild-scope.py --registered で指していない", "rebuild-scope.py --issues issues.json --registered build/scaffold/issues/issues.json" in scaffold_skill)

        print("変異テスト")
        by_name = {case.name: case for case in CASES}
        pristine = source
        for name, old, new, target in MUTATIONS:
            count = pristine.count(old)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            (scripts / TARGET).write_text(pristine.replace(old, new), encoding="utf-8")
            try:
                problem = run_case(scripts, data, by_name[target])
            finally:
                (scripts / TARGET).write_text(pristine, encoding="utf-8")
            check(f"変異が素通りした: {name}（試料: {target}）", problem is not None)
        print("--registered の変異")
        for name, old, new, target in reg_mutations:
            count = pristine.count(old)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            (scripts / TARGET).write_text(pristine.replace(old, new), encoding="utf-8")
            try:
                case = next(c for c in REG if c[0] == target)
                problem = reg_problem(scripts, case)
            finally:
                (scripts / TARGET).write_text(pristine, encoding="utf-8")
            check(f"変異が素通りした: {name}（試料: {target}）", problem is not None)
        for name, old, new, probe in (
                ("--registered と他の引数を併用できる", "args.registered is not None and (args.keys or", "False and (args.keys or", ("--drafts",)),
                ("--bodies だけを受ける", "if args.bodies is not None and args.registered is None:", "if False:", None)):
            count = pristine.count(old)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            (scripts / TARGET).write_text(pristine.replace(old, new), encoding="utf-8")
            try:
                if probe:
                    code, out = reg_misc("--registered", str(d / "ok.json"), "--bodies", str(d / "sub"), *probe)
                else:
                    code, out = reg_misc("--bodies", str(d / "sub"))
            finally:
                (scripts / TARGET).write_text(pristine, encoding="utf-8")
            check(f"変異が素通りした: {name}", code != 2)
        rules = docstring_rules()
        check("docstring の「守ること」の各行に変異がある（変異の数 ≥ 行の数）", len(MUTATIONS) >= rules,
              f"変異 {len(MUTATIONS)}・行 {rules}")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for line in failures:
            print(f"  - {line}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


def docstring_rules() -> int:
    doc = ast.get_docstring(ast.parse(Path(__file__).read_text(encoding="utf-8"))) or ""
    block = doc.split("**守ること**", 1)[1].split("\n\n", 1)[1].split("\n\n", 1)[0]
    return sum(1 for line in block.splitlines() if line.startswith("- "))


if __name__ == "__main__":
    sys.exit(main())
