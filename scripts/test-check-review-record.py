#!/usr/bin/env python3
"""`check-review-record.py`（仕様レビューの記録から、抜ける条件 2・3 と実行の上限（#1044）と、条件 5 のうち内部の Q&A 表の行の確かめ（#1155）を数え直す）の回帰テスト。

    python3 scripts/test-check-review-record.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-findings-csv.py` と同じ形。

見るもの:

1. **`conditions`**——最後のレビューの Red Team に効く重さ（`判断が要る`・`結果が割れる`）の行が 1 行でも残る表で 1（Issue の受入基準 1。陽性対照）。
   `補い`・`退ける`・範囲の外・ほかの判定役の行だけなら 0。1 回目に直した行があれば最後のレビューは 2 回目（2 回目の行が 0 件でも）、
   直した行が無ければ 1 回目。狭いパスの効く重さは役を問わず 1。`--run` で前の回を数える。
2. **`limit`**——数え始め（`続ける`・`範囲を決め直す` の最後の行の後）からの `満たさない`・`判定できなかった` の実行の行が N 以上で 3、未満で 0、
   最後の利用者の判断が `止める` なら 3、`回答待ち`・`満たす` は数えない、表が無ければ 0、`--limit` で N を変える。
3. **`internal`（#1155）**——作業中の版で足した・変えた内部の行（`D-`）に、その回の Domain Checker の確かめた行（印 `（内部の行: <No>）`・`確かめた`）が
   無ければ 1（陽性対照）、すべてあれば 0。前の版から変わらない行・消した行は求めない。`確かめられない` の行・ほかの判定役・前の回の行は数えない。
   `共有の Q&A 表に起票する` に振り分けたのに内部の表に残る行は 1、移していれば 0。確かめる行が無ければ 0。重ね合わせの違反・版が読めない・`--docs` が無いなら 2。
   `conditions` は、確かめの行だけの 1 回目を 2 回目ありと読まない。
   **同じ回の中で、同じ内部の行の判定（重さ）が段ごとに食い違ったら `割れた:` と名指しし、終了コードは変えない**（#1248）——
   割れても確かめていない行があれば 1 のまま、同じ判定の段・`確かめられない` の行・前の回の判定は割れに数えない。名指しの変異は出力の語の有無で殺す（`OUTPUT_KILLED`）。
3a. **前の回の確かめの持ち越しと `targets`（#1884）**——同じ版の前の回に同じ指紋（印 `（内部の行: <No>・指紋 <指紋>）`）で「変わらない」と確かめた行は、
   今の回に確かめていなくても `internal` が 0（陽性対照。指紋の無い印では 1）。指紋の無い・違う・崩れた印、前の回の 変わる・退ける・重さ `-`・割れた・確かめられないが混じる・ほかの判定役、
   後の回で判定し直した行、`--run` で前の回を数えるときの後の回は持ち越さない。今の回の確かめは印の指紋に依らず数える。試料の指紋は、指摘の表を置く前に本体の `targets` が出した印から取る（式を写さない）。
   `targets` は確かめる行と印・持ち越す行と根拠の回・件数を出し、版の誤り・検査に通らない表・`--docs` が無いなら 2。
   **行の指紋の性質**（列の並べ方に依らず、列の値を変える・入れ替える・区切りを動かす・値に次の列の名前を含めると変わる。12 桁の 16 進）を `random` の例で当て、式を壊す変異（`ROW_FINGERPRINT_MUTATIONS`）が性質で落ちる。
4. **中身を数えていない形を 0 にしない（2）**——指摘の表が検査に通らない・実行の行が無い・`--run` が実行の行でない・見出しが欠けた記録・引数の誤り。
5. **本体の定数が references と一致する**（`references/spec-exit.md` の「指摘の重さ」の効く重さ・「上限」の数える値と数え直しの判断・
   「指摘の表」の内部の行の印——`agents/domain-checker.md` の印も同じ形か）。
7. **`fingerprint`（#1707）**——正本の docs を重ねた全体の入力の指紋を `sha256:` で出し、版が無い・重ね合わせが決まりに反する・`--docs` が無いなら 2。
   **指紋の性質（計画の A3）を標準ライブラリの `random` で生成した例で当てる**（seed は出力に出す）——辞書の順・見ない範囲（`spec/`・図・版の外）に依らず、
   見る範囲のバイト・パス・足す・消すで変わり、パスとバイトの区切りを動かした全体が同じにならない。**式を壊す変異（`FINGERPRINT_MUTATIONS`）が性質で落ちる**（陽性対照）。
   列の名前・見る範囲・除く拡張子・指紋の形が spec-exit.md と一致し、spec-review の手順 6 が値を写させる。`run_fingerprint` が値・列の無い表・列の足りない行を読み分ける。
6. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料の終了コードが変わること**を確かめる（文言の違いでは殺したと数えない）。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
SCRIPTS = PLUGIN / "scripts"
TARGET = "check-review-record.py"
SPEC_EXIT = PLUGIN / "references" / "spec-exit.md"
SPEC_REVIEW_STAGES = PLUGIN / "skills" / "spec-review" / "references"
DOMAIN_CHECKER = PLUGIN / "agents" / "domain-checker.md"
SPEC_SCOPE = PLUGIN / "references" / "spec-scope.md"
AUTOPILOT = PLUGIN / "skills" / "autopilot" / "SKILL.md"
RED_TEAM = PLUGIN / "agents" / "red-team.md"

R_HEAD = "回,日付,結果,条件2〜4,要求の行,決定表の行,テストケース,仕様の行,判断,機能\n"


def run_row(no: str, day: str, result: str = "抜けていない", cond: str = "満たさない", decision: str = "-", feature: str = "注文") -> str:
    is_run = result in ("抜けた", "抜けていない")
    size = "10,5,8,40" if is_run else "-,-,-,-"
    return f"{no},{day},{result},{cond if is_run else '-'},{size},{decision},{feature if is_run else '-'}\n"


def size_row(no: str, req: str, dec: str, cases: str, spec: str) -> str:
    return f"{no},2026-11-0{no},抜けていない,満たさない,{req},{dec},{cases},{spec},-,注文\n"


RUNS = R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02", "抜けた", "満たす", feature="-")
F_HEAD = "回,日付,レビュー,判定役,重さ,確かめたか,振り分け,指摘,根拠,結果\n"


def f(no="2", day="2026-11-02", review="1回目", judge="red-team", weight="補い", category="仕様を直す", confirmed="確かめた",
      text="境界の 0 が無い", result="spec/a.md:4") -> str:
    if confirmed == "確かめられない":
        category, result = "-", "-"
    return ",".join([no, day, review, judge, weight, confirmed, category, text, "spec/a.md:3", result]) + "\n"


QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"


def qa(no: str, question: str) -> str:
    return f"{no},仕様レビュー（Domain Checker）,{question},A: 甲 / B: 乙,A,理由,A（開発 山田 2026-11-01）,spec/a.md 1 節,反映済み,\n"


# 正本の docs（版 → 置くファイル）。v1 の内部の行は D-001・D-002・D-004、v2 で D-002 を変え・D-003 を足し・D-004 を消す（D-001 は変わらない）
DOCS_V1 = {"v1/shared/qa.csv": QA_HEAD + qa("Q-001", "共有1"),
           "v1/spec/qa-dev.csv": QA_HEAD + qa("D-001", "内部1") + qa("D-002", "内部2") + qa("D-004", "内部4"),
           "v1/spec/a.md": "a\n"}
DOCS_V2 = {**DOCS_V1, "v2/spec/qa-dev.csv": QA_HEAD + qa("D-002", "内部2 を変えた") + qa("D-003", "内部3"),
           "v2/removed.csv": "種類,対象,理由\nQ&A,D-004,要らなくなった\n"}
# D-003 を共有の表へ移した（Q-002）——v2 の内部の表から消えている
DOCS_V2_MOVED = {**DOCS_V1, "v2/spec/qa-dev.csv": QA_HEAD + qa("D-002", "内部2 を変えた"),
                 "v2/shared/qa.csv": QA_HEAD + qa("Q-001", "共有1") + "Q-002,仕様レビュー（Domain Checker。D-003 から移した）,内部3,A: 甲 / B: 乙,A,理由,未回答,—,確認中,\n",
                 "v2/removed.csv": "種類,対象,理由\nQ&A,D-004,要らなくなった\n"}
RUNS2 = R_HEAD + run_row("1", "2026-11-03", "抜けていない", "満たす", feature="-")


def dc(no: str, review="1回目", category="内部の Q&A 表に記録する", weight="補い", confirmed="確かめた", judge="domain-checker",
       run="1", day="2026-11-03", colon=": ", fp: str | None = None, sep="・", mark: str | None = None) -> str:
    """Domain Checker が内部の行を確かめた指摘の行（印 `（内部の行: <No>）`。`colon` で全角のコロンも作る）。
    `fp` を渡すと印に指紋を入れる（#1884）。`FP` を渡すと、`run_one` が本体の `targets` の出したいまの指紋に置き換える。
    `sep` は番号と `指紋` の間の区切り、`mark` を渡すと印をそれで置き換える（#1884 の 2 パス目。崩れた印の試料）。"""
    if mark is None:
        mark = f"（内部の行{colon}{no}）" if fp is None else f"（内部の行{colon}{no}{sep}指紋 {fp.replace(FP, '{FP:' + no + '}')}）"
    return f(no=run, day=day, review=review, judge=judge, weight=weight, category=category, confirmed=confirmed,
             text=f"{mark}利用者に見える結果は変わらない", result="内部のまま")


FP = "<いまの指紋>"
# 回 1・2 の後に回 3（今の回）。持ち越しの試料（#1884）は今の回を 3 にする
RUNS3 = (R_HEAD + run_row("1", "2026-11-01", "抜けていない", "満たす", feature="-") + run_row("2", "2026-11-02", "抜けていない", "満たす", feature="-")
         + run_row("3", "2026-11-03", "抜けていない", "満たす", feature="-"))


def prev(no: str, run="1", **kw) -> str:
    """前の回（既定は回 1）の Domain Checker の確かめた行。既定はいまの指紋で「変わらない」。"""
    kw.setdefault("fp", FP)
    return dc(no, run=run, day=f"2026-11-0{run}", **kw)


# 名前 → (サブコマンド, 指摘の表（None なら置かない）, 記録の表（None なら置かない）, 足す引数, 期待の終了コード, 出力に含む語[, 正本の docs, 版])
CASES: dict[str, tuple] = {
    # ---- conditions
    "条件: 判断が要るが 1 行（陽性対照）": ("conditions", F_HEAD + f(weight="判断が要る", category="共有の Q&A 表に起票する", result="Q-001"),
                                     RUNS, [], 1, "満たさない: 回 2・最後のレビューは 1回目"),
    "条件: 結果が割れるが 2 回目に 1 行": ("conditions", F_HEAD + f() + f(review="2回目", weight="結果が割れる", result="次の回"), RUNS, [], 1, "最後のレビューは 2回目"),
    # 2 回目のあとで直した行（`結果` が `次の回` でない）は狭いパスに任せて数えない（2 パス目の CR2-1）
    "条件: 2 回目のあとで直した行は数えない": ("conditions", F_HEAD + f() + f(review="2回目", weight="結果が割れる", result="spec/a.md:12"),
                                   RUNS, [], 0, "満たす: 回 2・最後のレビューは 2回目（その行 1 件）"),
    "条件: 2 回目のあとで直しても狭いパスの効く重さは数える": ("conditions", F_HEAD + f() + f(review="2回目", weight="結果が割れる", result="spec/a.md:12")
                                            + f(review="狭いパス", weight="結果が割れる", result="次の回"), RUNS, [], 1, "狭いパス・red-team"),
    # `判断が要る` は直しても解消済みにならない（spec-exit.md。狭いパスの N1）
    "条件: 2 回目の判断が要るは直しても数える": ("conditions", F_HEAD + f() + f(review="2回目", weight="判断が要る", result="spec/a.md:12"),
                                     RUNS, [], 1, "2回目・red-team・判断が要る"),
    "条件: 2 回目の起票の行は直しでないので数える": ("conditions", F_HEAD + f() + f(review="2回目", weight="結果が割れる", category="共有の Q&A 表に起票する",
                                                                     result="Q-009"), RUNS, [], 1, "最後のレビューは 2回目"),
    "条件: 補いだけ": ("conditions", F_HEAD + f() + f(review="2回目", result="次の回") + f(review="2回目", judge="domain-checker", result="次の回"),
                RUNS, [], 0, "満たす: 回 2"),
    "条件: 退けた行は数えない": ("conditions", F_HEAD + f(weight="結果が割れる", category="退ける", result="誤り"), RUNS, [], 0, "満たす"),
    "条件: 範囲の外・実装に渡すは数えない": ("conditions", F_HEAD + f(weight="-", category="実装に渡す") + f(weight="-", category="範囲の外として記録する"),
                                    RUNS, [], 0, "満たす"),
    "条件: ほかの判定役の効く重さは数えない": ("conditions", F_HEAD + f(review="2回目", judge="domain-checker", weight="判断が要る", category="共有の Q&A 表に起票する")
                                     + f(review="2回目", judge="formal-checker", weight="結果が割れる"), RUNS, [], 0, "満たす"),
    "条件: 1 回目に直した行は 2 回目が指摘なしなら数えない": ("conditions", F_HEAD + f(weight="結果が割れる"), RUNS, [], 0, "最後のレビューは 2回目（その行 0 件）"),
    "条件: 範囲の外に足した行も 2 回目を回す": ("conditions", F_HEAD + f(weight="判断が要る", category="共有の Q&A 表に起票する", result="Q-001")
                                    + f(weight="-", category="範囲の外として記録する"), RUNS, [], 0, "最後のレビューは 2回目"),
    "条件: 1 回目が直さなければ 2 回目は無い": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001"),
                                   RUNS, [], 1, "最後のレビューは 1回目"),
    # 内部の Q&A 表に記録した行は、その回に決めて仕様に反映すれば 2 回目が回る（1 パス目の CR3）
    "条件: 内部の Q&A に記録した行も 2 回目を回す": ("conditions", F_HEAD + f(weight="結果が割れる", category="内部の Q&A 表に記録する", result="D-001"),
                                       RUNS, [], 0, "最後のレビューは 2回目（その行 0 件）"),
    # 確かめの行（印つきの 内部の Q&A 表に記録する）は仕様を直していないので 2 回目を回さない（#1155）
    "条件: 内部の行の確かめだけでは 2 回目を回さない": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                         + dc("D-001", run="2", day="2026-11-02"), RUNS, [], 1, "最後のレビューは 1回目"),
    # 確かめの行に当たるのは domain-checker・内部の Q&A 表に記録する・印の 3 つが揃う行だけ（1 パス目の CR1-1・CR1-2）
    "条件: 印を引いた Red Team の直しは 2 回目を回す": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                         + f(weight="結果が割れる", category="内部の Q&A 表に記録する", text="（内部の行: D-002）を決め直す", result="D-002"),
                                         RUNS, [], 0, "最後のレビューは 2回目"),
    "条件: 仕様に移した印つきの行は 2 回目を回す": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                       + dc("D-001", run="2", day="2026-11-02", category="仕様を直す"), RUNS, [], 0, "最後のレビューは 2回目"),
    "条件: 全角のコロンの確かめも 2 回目を回さない": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                         + dc("D-001", run="2", day="2026-11-02", colon="："), RUNS, [], 1, "最後のレビューは 1回目"),
    # 2 パス目の P2-1: 指紋の無い印は #1155 の読み方のまま（受入基準 6）
    "条件: 指紋の無い印は番号に・を含んでも確かめの行（旧の読み方）": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                                + dc("D-001", run="2", day="2026-11-02", mark="（内部の行: D-001・メモ）"), RUNS, [], 1, "最後のレビューは 1回目"),
    "条件: 指紋の無い印は閉じ括弧の前に空白があれば印と読まない（旧の読み方）": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                                    + dc("D-001", run="2", day="2026-11-02", mark="（内部の行: D-001 ）"), RUNS, [], 0, "最後のレビューは 2回目"),
    "条件: 1 回目の効く重さは 2 回目があれば数えない": ("conditions", F_HEAD + f(weight="結果が割れる") + f(review="2回目"), RUNS, [], 0, "満たす"),
    "条件: 狭いパスはほかの役でも数える": ("conditions", F_HEAD + f() + f(review="狭いパス", judge="formal-checker", weight="結果が割れる"),
                                RUNS, [], 1, "狭いパス・formal-checker"),
    "条件: 確かめられない行は重さのまま数える": ("conditions", F_HEAD + f(weight="判断が要る", confirmed="確かめられない"), RUNS, [], 1, "満たさない"),
    "条件: 前の回の行は数えない": ("conditions", F_HEAD + f(no="1", day="2026-11-01", weight="判断が要る", category="共有の Q&A 表に起票する")
                           + f(category="共有の Q&A 表に起票する", result="Q-002"), RUNS, [], 0, "満たす: 回 2・最後のレビューは 1回目"),
    "条件: --run で前の回を数える": ("conditions", F_HEAD + f(no="1", day="2026-11-01", weight="判断が要る", category="共有の Q&A 表に起票する")
                             + f(), RUNS, ["--run", "1"], 1, "回 1"),
    "条件: 見出しだけの表": ("conditions", F_HEAD, RUNS, [], 0, "満たす"),
    # ---- internal（#1155）
    "内部: 確かめた行が無い（陽性対照）": ("internal", F_HEAD + f(no="1", day="2026-11-03"), RUNS2, [], 1, "D-003: Domain Checker が確かめた行", DOCS_V2, 2),
    "内部: 足した・変えた行をすべて確かめた": ("internal", F_HEAD + dc("D-002") + dc("D-003", review="2回目"), RUNS2, [], 0,
                                    "満たす: 回 1・v2 で足した・変えた内部の行 2 件——すべて", DOCS_V2, 2),
    "内部: 1 行だけ確かめていない": ("internal", F_HEAD + dc("D-002"), RUNS2, [], 1, "確かめていない・移していない行が 1 件", DOCS_V2, 2),
    "内部: v1 は全部の行": ("internal", F_HEAD + dc("D-001") + dc("D-002"), RUNS2, [], 1, "D-004:", DOCS_V1, 1),
    "内部: 全角のコロンの印も数える": ("internal", F_HEAD + dc("D-002", colon="：") + dc("D-003", colon="： "), RUNS2, [], 0, "すべて", DOCS_V2, 2),
    "内部: 確かめられない行は数えない": ("internal", F_HEAD + dc("D-002") + dc("D-003", confirmed="確かめられない"), RUNS2, [], 1, "D-003:", DOCS_V2, 2),
    "内部: ほかの判定役の行は数えない": ("internal", F_HEAD + dc("D-002") + dc("D-003", judge="red-team"), RUNS2, [], 1, "D-003:", DOCS_V2, 2),
    "内部: 前の回の行は数えない": ("internal", F_HEAD + dc("D-002", run="1", day="2026-11-02") + dc("D-003", run="1", day="2026-11-02") + dc("D-002", run="2"),
                           R_HEAD + run_row("1", "2026-11-02", "抜けていない", "満たす", feature="-")
                           + run_row("2", "2026-11-03", "抜けていない", "満たす", feature="-"), [], 1, "D-003:", DOCS_V2, 2),
    "内部: 移すと決めたのに残る": ("internal", F_HEAD + dc("D-002") + dc("D-003", category="共有の Q&A 表に起票する", weight="判断が要る"), RUNS2, [], 1,
                           "D-003 は 共有の Q&A 表に起票する に振り分けたのに", DOCS_V2, 2),
    "内部: 移した行は求めない": ("internal", F_HEAD + dc("D-002") + dc("D-003", category="共有の Q&A 表に起票する", weight="判断が要る"), RUNS2, [], 0,
                          "内部の行 1 件——すべて", DOCS_V2_MOVED, 2),
    "内部: 退けた行は残ってよい": ("internal", F_HEAD + dc("D-002") + dc("D-003", category="退ける", weight="判断が要る"), RUNS2, [], 0, "すべて", DOCS_V2, 2),
    # ---- 判定が段ごとに割れた行の名指し（#1248）。終了コードには数えない
    "内部: 割れた行を名指しする（陽性対照）": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目", category="退ける", weight="判断が要る")
                                   + dc("D-002", review="狭いパス", category="退ける", weight="判断が要る") + dc("D-003"), RUNS2, [], 0,
                                   "割れた: D-002 の判定が同じ回の中で段ごとに食い違う——1回目=変わらない（2 行目）・2回目=変わる（3 行目）・狭いパス=変わる（4 行目）",
                                   DOCS_V2, 2),
    "内部: 割れても確かめていない行があれば 1 のまま名指しする": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="狭いパス", weight="判断が要る"), RUNS2, [], 1,
                                           "割れた: D-002", DOCS_V2, 2),
    "内部: 結果が割れるも変わる側として割れを名指しする": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目", weight="結果が割れる", category="退ける") + dc("D-003"),
                                         RUNS2, [], 0, "割れた: D-002", DOCS_V2, 2),
    "内部: 確かめる行が無くても割れを名指しする": ("internal", F_HEAD + dc("D-001") + dc("D-001", review="狭いパス", weight="判断が要る"), RUNS2, [], 0, "割れた: D-001",
                                  {**DOCS_V1, "v2/shared/qa.csv": QA_HEAD + qa("Q-001", "共有1"), "v2/spec/qa-dev.csv": QA_HEAD + qa("D-001", "内部1")}, 2),
    "内部: 往復した判定も割れと名指しする": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目", weight="判断が要る", category="退ける") + dc("D-002", review="狭いパス", category="退ける")
                                 + dc("D-003"), RUNS2, [], 0, "割れた: D-002", DOCS_V2, 2),
    # F1（#1248）: 確かめた行を 実装に渡す に振ると重さが - で判定を読めない。名指しする（終了コードは変えない）
    "内部: 実装に渡すに振った確かめた行を読めないと名指しする（F1。陽性対照）": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="狭いパス", weight="-", category="実装に渡す") + dc("D-003"),
                                                    RUNS2, [], 0, "読めない: D-002 の確かめた行（3 行目・狭いパス）は 実装に渡す に振られ", DOCS_V2, 2),
    "内部: 範囲の外に振った確かめた行も読めないと名指しする": ("internal", F_HEAD + dc("D-002") + dc("D-003", weight="-", category="範囲の外として記録する"), RUNS2, [], 0,
                                            "読めない: D-003 の確かめた行（3 行目・1回目）は 範囲の外として記録する に振られ", DOCS_V2, 2),
    # 当て直しの P1・P2（#1248）: 重さが - のまま振り分けだけ 内部に記録する・退ける に変えた行
    "内部: 重さ - で内部に記録する行も読めないと名指しする（P1。陽性対照）": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="狭いパス", weight="-", category="内部の Q&A 表に記録する") + dc("D-003"),
                                                     RUNS2, [], 0, "読めない: D-002 の確かめた行（3 行目・狭いパス）は 内部の Q&A 表に記録する に振られ（重さが -）", DOCS_V2, 2),
    "内部: 重さ - で退ける行も読めないと名指しする（P2）": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="狭いパス", weight="-", category="退ける") + dc("D-003"),
                                         RUNS2, [], 0, "読めない: D-002 の確かめた行（3 行目・狭いパス）は 退ける に振られ（重さが -）", DOCS_V2, 2),
    # M6: 割れと読めないが同じ行に同時にある。両方を出す
    "内部: 割れと読めないが同じ行に同時にあれば両方出す": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目", weight="判断が要る", category="退ける")
                                         + dc("D-002", review="狭いパス", weight="-", category="実装に渡す") + dc("D-003"), RUNS2, [], 0,
                                         "読めない: D-002", DOCS_V2, 2),
    "内部: 割れと読めないが同じ行に同時にあれば割れも出す": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目", weight="判断が要る", category="退ける")
                                         + dc("D-002", review="狭いパス", weight="-", category="実装に渡す") + dc("D-003"), RUNS2, [], 0,
                                         "割れた: D-002", DOCS_V2, 2),
    "内部: 退けた行は読めないと名指ししない": ("internal", F_HEAD + dc("D-002") + dc("D-003", category="退ける", weight="判断が要る"), RUNS2, [], 0, "!読めない", DOCS_V2, 2),
    # F2: 1・2 回目が一致し、狭いパスだけ違う形（先頭 2 段だけ比べる変異を殺す）
    "内部: 3 段目だけ違う判定も割れと名指しする（F2）": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目") + dc("D-002", review="狭いパス", weight="判断が要る", category="退ける")
                                      + dc("D-003"), RUNS2, [], 0, "割れた: D-002", DOCS_V2, 2),
    "内部: 同じ判定の段は割れと読まない": ("internal", F_HEAD + dc("D-002") + dc("D-002", review="2回目") + dc("D-003", weight="判断が要る", category="退ける")
                                 + dc("D-003", review="狭いパス", weight="判断が要る", category="退ける"), RUNS2, [], 0, "!割れた", DOCS_V2, 2),
    "内部: 確かめられない行は割れに数えない": ("internal", F_HEAD + dc("D-002") + dc("D-003") + dc("D-002", review="2回目", confirmed="確かめられない", weight="判断が要る"),
                                   RUNS2, [], 0, "!割れた", DOCS_V2, 2),
    "内部: 前の回の判定は割れに数えない": ("internal", F_HEAD + dc("D-002", run="1", day="2026-11-02", weight="判断が要る") + dc("D-002", run="2") + dc("D-003", run="2"),
                               R_HEAD + run_row("1", "2026-11-02", "抜けていない", "満たす", feature="-")
                               + run_row("2", "2026-11-03", "抜けていない", "満たす", feature="-"), [], 0, "!割れた", DOCS_V2, 2),
    # ---- 前の回の同じ指紋の確かめを持ち越す（#1884）
    "持ち越し: 前の回に同じ指紋で確かめた行は今の回に確かめなくてよい（陽性対照）": ("internal", F_HEAD + prev("D-002") + prev("D-003"), RUNS3, [], 0,
                                                       "持ち越した: D-002 は回 1 に同じ指紋", DOCS_V2, 2),
    "持ち越し: 満たすの行が持ち越した件数を言う": ("internal", F_HEAD + prev("D-002") + dc("D-003", run="3"), RUNS3, [], 0,
                                     "回 3 で 1 件・前の回の同じ指紋の確かめを持ち越して 1 件", DOCS_V2, 2),
    "持ち越し: v1 の全部の行も持ち越す": ("internal", F_HEAD + prev("D-001") + prev("D-002") + prev("D-004"), RUNS3, [], 0, "持ち越して 3 件", DOCS_V1, 1),
    "持ち越し: 指紋の無い印は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", fp=None), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 違う指紋は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", fp="000000000000"), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 形の崩れた指紋は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", fp=FP + "0"), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 前の回の 変わる は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", weight="判断が要る"), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 前の回の 退ける は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", category="退ける"), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 前の回の 重さ - は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", weight="-"), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 前の回に割れた行は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + prev("D-003", review="2回目", weight="判断が要る"),
                                   RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 前の回の確かめられないが混じれば持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + prev("D-003", review="2回目", confirmed="確かめられない"),
                                          RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: ほかの判定役の印は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003", judge="red-team"), RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 後の回で判定し直した行は最後の回の判定に従う": ("internal", F_HEAD + prev("D-002") + prev("D-003") + prev("D-003", run="2", weight="判断が要る", category="退ける"),
                                            RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 触らなかった後の回を飛ばして持ち越す": ("internal", F_HEAD + prev("D-002", run="2") + prev("D-003"), RUNS3, [], 0, "持ち越した: D-003 は回 1", DOCS_V2, 2),
    # 1 パス目の CR1: 今の回に確かめられなかった行は、前の回の確かめを持ち越さない
    "持ち越し: 今の回に確かめられなかった行は持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", confirmed="確かめられない"),
                                          RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 今の回に確かめられなかった行のほかは持ち越す": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3"),
                                            RUNS3, [], 0, "持ち越した: D-002", DOCS_V2, 2),
    # 1 パス目の V-R1: 前の回の印の行が、いまの内部の表から消えていても止まらない
    "持ち越し: 前の回の印の行が今の表に無くても止まらない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + prev("D-004", fp="000000000000"),
                                          RUNS3, [], 0, "持ち越した: D-003", DOCS_V2, 2),
    # 1 パス目の CR2: 指紋の欄が崩れた印も今の回の確かめに数える
    "持ち越し: 指紋の欄が崩れた印も今の回の確かめに数える": ("internal", F_HEAD + dc("D-002", run="3", fp=": 1a2b3c4d5e6f") + dc("D-003", run="3", fp="1a2b 余計"),
                                          RUNS3, [], 0, "すべて Domain Checker が確かめた", DOCS_V2, 2),
    # 2 パス目の P2-2: 番号と指紋の間の区切りが崩れた印も読む・読めない印があれば何も持ち越さない
    "持ち越し: 区切りが崩れた印も今の回の確かめに数える": ("internal", F_HEAD + dc("D-002", run="3", sep="、", fp="1a2b3c4d5e6f") + dc("D-003", run="3", sep=" ", fp="x"),
                                         RUNS3, [], 0, "すべて Domain Checker が確かめた", DOCS_V2, 2),
    "持ち越し: 区切りが崩れた今の回の確かめられないは持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", sep="、", fp="x", confirmed="確かめられない"),
                                                RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 今の回に読めない印があれば何も持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", mark="（内部の行 D-003）", confirmed="確かめられない"),
                                          RUNS3, [], 1, "持ち越さない: 回 3", DOCS_V2, 2),
    # 狭いパスの N-F1: 前の回に読めない行があれば、その回とそれより前の回の確かめを持ち越さない（後の回の確かめは持ち越す）
    "持ち越し: 前の回に読めない印があればそれより前を持ち越さない": ("internal", F_HEAD + prev("D-002") + prev("D-003")
                                                + dc("D-003", run="2", day="2026-11-02", mark="（内部の行 D-003）", confirmed="確かめられない"),
                                                RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 読めない印の回より後の確かめは持ち越す": ("internal", F_HEAD + dc("D-002", run="1", day="2026-11-01", mark="（内部の行 D-002）", confirmed="確かめられない")
                                          + prev("D-002", run="2") + prev("D-003", run="2"), RUNS3, [], 0, "持ち越した: D-003 は回 2", DOCS_V2, 2),
    # 狭いパスの N-F2: 今の回の読めない行は、半角の括弧・`内部行`・印の無い確かめられないも数える
    "持ち越し: 今の回の半角の括弧の確かめた印は読めない印": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", mark="(内部の行 D-003)", weight="判断が要る", category="共有の Q&A 表に起票する"),
                                       RUNS3, [], 1, "持ち越さない: 回 3", DOCS_V2, 2),
    "持ち越し: 今の回の内部行の確かめた印は読めない印": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", mark="（内部行: D-003）", weight="判断が要る", category="共有の Q&A 表に起票する"),
                                     RUNS3, [], 1, "持ち越さない: 回 3", DOCS_V2, 2),
    # 当て直しの R-1: 開き括弧の無い印も読めない印。括弧もコロンも無い語は印に似た書き方と読まない
    "持ち越し: 今の回の開き括弧の無い確かめた印は読めない印": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", mark="内部の行: D-003）", weight="判断が要る", category="共有の Q&A 表に起票する"),
                                           RUNS3, [], 1, "持ち越さない: 回 3", DOCS_V2, 2),
    "持ち越し: 括弧もコロンも無い内部の行の語は持ち越しを止めない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-009", run="3", mark="内部の行を見直す"),
                                                 RUNS3, [], 0, "持ち越した: D-003", DOCS_V2, 2),
    # 当て直しの R-2: 読めない印と読める印が同じ回にあれば、その回の確かめも持ち越さない（`at <= barrier` の等号）
    "持ち越し: 読めない印と同じ回の確かめも持ち越さない": ("internal", F_HEAD + prev("D-002", run="2") + prev("D-003", run="2")
                                            + dc("D-003", run="2", day="2026-11-02", mark="（内部の行 D-003）", confirmed="確かめられない"),
                                            RUNS3, [], 1, "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 今の回の印の無い確かめられないは読めない行": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-003", run="3", mark="D-003 は", confirmed="確かめられない"),
                                          RUNS3, [], 1, "持ち越さない: 回 3", DOCS_V2, 2),
    "持ち越し: 今の回の印の無い確かめた行は持ち越しを止めない": ("internal", F_HEAD + prev("D-002") + prev("D-003") + dc("D-009", run="3", mark=""),
                                             RUNS3, [], 0, "持ち越した: D-003", DOCS_V2, 2),
    "持ち越し: 指紋の欄の前後の空白は外して比べる": ("internal", F_HEAD + prev("D-002", fp=f" {FP} ") + prev("D-003"), RUNS3, [], 0, "持ち越した: D-002", DOCS_V2, 2),
    "持ち越し: 今の回の印の指紋は確かめに関係しない": ("internal", F_HEAD + dc("D-002", run="3", fp="000000000000") + dc("D-003", run="3", fp="zz"), RUNS3, [], 0,
                                       "すべて Domain Checker が確かめた", DOCS_V2, 2),
    "持ち越し: --run で前の回を数えるときは後の回を持ち越さない": ("internal", F_HEAD + prev("D-002", run="2") + prev("D-003", run="2") + prev("D-002"), RUNS3, ["--run", "1"], 1,
                                                 "D-003: Domain Checker", DOCS_V2, 2),
    "持ち越し: 前の版から変わらない行は相変わらず求めない": ("internal", F_HEAD + prev("D-002") + prev("D-003"), RUNS3, [], 0, "!D-001", DOCS_V2, 2),
    "条件: 指紋つきの確かめも 2 回目を回さない": ("conditions", F_HEAD + f(weight="結果が割れる", category="共有の Q&A 表に起票する", result="Q-001")
                                     + dc("D-001", run="2", day="2026-11-02", fp="1a2b3c4d5e6f"), RUNS, [], 1, "最後のレビューは 1回目"),
    # ---- targets（#1884）
    "対象: 指摘の表が無ければ全部を確かめる（印は指紋つき）": ("targets", None, None, [], 0, "確かめる: D-002 （内部の行: D-002・指紋 ", DOCS_V2, 2),
    "対象: 件数を言う": ("targets", None, None, [], 0, "v2 で足した・変えた内部の行 2 件——確かめる 2 件・持ち越す 0 件", DOCS_V2, 2),
    "対象: 前の回の同じ指紋の確かめを持ち越す": ("targets", F_HEAD + prev("D-002"), RUNS3, [], 0, "持ち越す: D-002 —— 回 1 に同じ指紋", DOCS_V2, 2),
    "対象: 持ち越す行は確かめる行に出さない": ("targets", F_HEAD + prev("D-002"), RUNS3, [], 0, "!確かめる: D-002", DOCS_V2, 2),
    "対象: 違う指紋なら確かめる": ("targets", F_HEAD + prev("D-002", fp="000000000000"), RUNS3, [], 0, "確かめる: D-002 ", DOCS_V2, 2),
    "対象: 前の回に読めない印があればそれより前を持ち越さない": ("targets", F_HEAD + prev("D-002") + dc("D-002", run="2", day="2026-11-02", mark="(内部の行: D-002)", confirmed="確かめられない"),
                                              RUNS3, [], 0, "確かめる: D-002 ", DOCS_V2, 2),
    "対象: 同じ回の行も前の回として読む（記録の全部の回）": ("targets", F_HEAD + prev("D-002", run="3"), RUNS3, [], 0, "持ち越す: D-002 —— 回 3", DOCS_V2, 2),
    "判定しない: 対象の重ね合わせが決まりに反する": ("targets", None, None, [], 2, "重ね合わせが決まりに反する", {**DOCS_V2, "v2/removed.csv": "種類,対象\nQ&A,D-004\n"}, 2),
    "判定しない: 対象の指摘の表が検査に通らない": ("targets", F_HEAD + f(weight="重い"), RUNS3, [], 2, "検査に通らない", DOCS_V2, 2),
    "判定しない: 対象の --docs が無い": ("targets-nodocs", None, None, [], 2, "--docs", DOCS_V2, 2),
    "内部: 確かめる行が無い": ("internal", F_HEAD, RUNS2, [], 0, "確かめる行が無い",
                         {**DOCS_V1, "v2/shared/qa.csv": QA_HEAD + qa("Q-001", "共有1"), "v2/spec/qa-dev.csv": QA_HEAD + qa("D-001", "内部1")}, 2),
    "判定しない: 内部の重ね合わせが決まりに反する": ("internal", F_HEAD + dc("D-002"), RUNS2, [], 2, "重ね合わせが決まりに反する",
                                      {**DOCS_V2, "v2/removed.csv": "種類,対象\nQ&A,D-004\n"}, 2),
    "判定しない: 内部の版が無い": ("internal", F_HEAD + dc("D-002"), RUNS2, [], 2, "正本の版を読めない", DOCS_V1, 2),
    "判定しない: --docs が無い": ("internal-nodocs", F_HEAD + dc("D-002"), RUNS2, [], 2, "--docs", DOCS_V2, 2),
    "判定しない: 指摘の表が検査に通らない": ("conditions", F_HEAD + f(weight="重い"), RUNS, [], 2, "検査に通らない"),
    "判定しない: 実行の記録が無い": ("conditions", F_HEAD + f(), None, [], 2, "実行の記録が無い"),
    "判定しない: 実行の行が無い": ("conditions", F_HEAD, R_HEAD + run_row("1", "2026-11-01", "モデルの保存"), [], 2, "実行の行"),
    "判定しない: --run が実行の行でない": ("conditions", F_HEAD + f(), RUNS, ["--run", "9"], 2, "回 9 は実行の行でない"),
    "判定しない: --run の形": ("conditions", F_HEAD + f(), RUNS, ["--run", "01"], 2, "--run は 1 からの番号"),
    # ---- limit
    "上限: 3 行で達する": ("limit", None, R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02", cond="判定できなかった", feature="-")
                        + run_row("3", "2026-11-03"), [], 3, "上限: 3 件 ≧ 3"),
    "上限: 2 行なら達しない": ("limit", None, R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02"), [], 0, "あと 1 回"),
    "上限: 回答待ち・満たすは数えない": ("limit", None, R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02", cond="回答待ち")
                               + run_row("3", "2026-11-03", cond="満たす") + run_row("4", "2026-11-04"), [], 0, "2 件"),
    "上限: 続けるの後から数える": ("limit", None, R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02") + run_row("3", "2026-11-03")
                          + run_row("4", "2026-11-03", "上限") + run_row("5", "2026-11-03", "利用者の判断", decision="続ける")
                          + run_row("6", "2026-11-04"), [], 0, "数え始め: 回 6 から"),
    "上限: 範囲を決め直すの後から数える": ("limit", None, R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02") + run_row("3", "2026-11-03")
                               + run_row("4", "2026-11-03", "利用者の判断", decision="範囲を決め直す"), [], 0, "0 件"),
    "上限: 止めるなら数えずに達する": ("limit", None, R_HEAD + run_row("1", "2026-11-01", "利用者の判断", decision="止める"), [], 3, "止める"),
    "上限: 止めるの前の続けるは効かない": ("limit", None, R_HEAD + run_row("1", "2026-11-01", "利用者の判断", decision="続ける")
                                + run_row("2", "2026-11-02", "利用者の判断", decision="止める"), [], 3, "止める"),
    "上限: 止めるの後に続けるなら数える": ("limit", None, R_HEAD + run_row("1", "2026-11-01", "利用者の判断", decision="止める")
                                + run_row("2", "2026-11-02", "利用者の判断", decision="続ける"), [], 0, "0 件"),
    "上限: 表が無ければ 0 回": ("limit", None, None, [], 0, "実行 0 回"),
    "上限: --limit で N を変える": ("limit", None, R_HEAD + run_row("1", "2026-11-01") + run_row("2", "2026-11-02"), ["--limit", "2"], 3, "上限: 2 件 ≧ 2"),
    "上限: 機能がすべて - なら言う": ("limit", None, R_HEAD + run_row("1", "2026-11-01", cond="判定できなかった", feature="-"), ["--limit", "1"], 3,
                              "すべて `-`"),
    # ---- scope（#1960）——上限のところで、同じ機能が続いて満たさないか
    "範囲: この窓で同じ機能が 2 行": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-02", feature="出荷")
                              + run_row("3", "2026-11-03", feature="注文"), [], 1, "この窓の 2 行以上に出る: 注文"),
    "範囲: 1 回ずつなら重ならない": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-02", feature="出荷")
                           + run_row("3", "2026-11-03", feature="在庫"), [], 0, "重なる機能: なし"),
    "範囲: 前の窓にも出る": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-02", feature="出荷")
                       + run_row("3", "2026-11-03", feature="在庫") + run_row("4", "2026-11-03", "利用者の判断", decision="続ける")
                       + run_row("5", "2026-11-04", feature="注文"), [], 1, "前の窓にも出る: 注文"),
    "範囲: 前の窓と違う機能なら重ならない": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-02", feature="出荷")
                                + run_row("3", "2026-11-03", feature="在庫") + run_row("4", "2026-11-03", "利用者の判断", decision="続ける")
                                + run_row("5", "2026-11-04", feature="返品"), [], 0, "重なる機能: なし"),
    "範囲: 前の窓は 1 つ前の判断の後から": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-01", "利用者の判断", decision="続ける")
                                + run_row("3", "2026-11-02", feature="出荷") + run_row("4", "2026-11-02", "利用者の判断", decision="続ける")
                                + run_row("5", "2026-11-03", feature="注文"), [], 0, "重なる機能: なし"),
    "範囲: 範囲を決め直した後は前の窓と重ねない": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-02", feature="出荷")
                                    + run_row("3", "2026-11-03", feature="在庫") + run_row("4", "2026-11-03", "利用者の判断", decision="範囲を決め直す")
                                    + run_row("5", "2026-11-04", feature="注文"), [], 0, "重なる機能: なし"),
    "範囲: - は機能に数えない": ("scope", None, R_HEAD + run_row("1", "2026-11-01", cond="判定できなかった", feature="-")
                          + run_row("2", "2026-11-02", cond="判定できなかった", feature="-"), [], 0, "重なる機能: なし"),
    "範囲: 回答待ち・満たすは数えない": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文") + run_row("2", "2026-11-02", cond="回答待ち", feature="注文")
                                + run_row("3", "2026-11-03", cond="満たす", feature="注文"), [], 0, "重なる機能: なし"),
    "範囲: ; で分けた複数の機能": ("scope", None, R_HEAD + run_row("1", "2026-11-01", feature="注文;出荷") + run_row("2", "2026-11-02", feature="出荷"), [], 1,
                           "この窓の 2 行以上に出る: 出荷"),
    "範囲: 表が無ければ 0": ("scope", None, None, [], 0, "重なる機能は無い"),
    "判定しない: 範囲の見出しに判断が無い": ("scope", None, R_HEAD.replace(",判断,", ",決定,") + run_row("1", "2026-11-01"), [], 2, "判断 が無い"),
    # ---- scale（#1960）——仕様の規模の比
    "規模: 前の回より大きければ注意": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "10", "5", "12", "60"), [], 0,
                              "範囲を減らす判断が要るかもしれない: 仕様の行 ÷ 要求の行・テストケース ÷ 決定表の行"),
    "規模: 比が 1 つだけ大きい": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "10", "5", "8", "60"), [], 0,
                          "範囲を減らす判断が要るかもしれない: 仕様の行 ÷ 要求の行 が"),
    "規模: 前の回は直前の回": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "10", "5", "8", "10") + size_row("3", "10", "5", "8", "20"), [], 0,
                        "範囲を減らす判断が要るかもしれない: 仕様の行 ÷ 要求の行"),
    "規模: 記法の移行をまたがない": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + run_row("2", "2026-11-02", "記法の移行") + size_row("3", "10", "5", "12", "60"), [], 0,
                            "!範囲を減らす判断が要るかもしれない"),
    "規模: 同じなら注意を出さない": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "10", "5", "8", "40"), [], 0,
                            "!範囲を減らす判断が要るかもしれない"),
    "規模: 小さくなれば注意を出さない": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "20", "10", "8", "40"), [], 0,
                                "!範囲を減らす判断が要るかもしれない"),
    "規模: 要求が増えて比が下がれば出さない": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "20", "5", "16", "60"), [], 0,
                                   "!範囲を減らす判断が要るかもしれない: 仕様の行"),
    "規模: 前の回が無い": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40"), [], 0, "前の回が無い"),
    "規模: 分母が 0 なら比べられない": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "10", "0", "12", "60"), [], 0,
                              "テストケース ÷ 決定表の行 は比べられない"),
    "規模: 数でない行は比べられない": ("scale", None, R_HEAD + size_row("1", "10", "5", "8", "40") + size_row("2", "-", "5", "12", "60"), [], 0,
                             "仕様の行 ÷ 要求の行 は比べられない"),
    "規模: 表が無ければ 0": ("scale", None, None, [], 0, "規模の比は無い"),
    "判定しない: 規模の見出しに仕様の行が無い": ("scale", None, R_HEAD.replace(",仕様の行,", ",仕様,") + size_row("1", "10", "5", "8", "40"), [], 2, "仕様の行 が無い"),
    # 列の欠けた行を飛ばすと、上限に達した記録で 0 になる（1 パス目の CR4）
    "判定しない: 記録の行の列が足りない": ("limit", None, R_HEAD + "1,2026-11-01,抜けていない,満たさない\n2,2026-11-02,抜けていない,満たさない\n"
                                + run_row("3", "2026-11-03"), [], 2, "列が足りない"),
    "判定しない: 記録の見出しに判断が無い": ("limit", None, R_HEAD.replace(",判断,", ",決定,") + run_row("1", "2026-11-01"), [], 2, "判断 が無い"),
    "判定しない: --limit が 0": ("limit", None, RUNS, ["--limit", "0"], 2, "--limit は 1 以上"),
    "判定しない: 引数なし": ("", None, RUNS, [], 2, "usage"),
    # ---- fingerprint（#1707）
    "指紋: 出す": ("fingerprint", None, None, [], 0, "sha256:", DOCS_V2, 2),
    "判定しない: 指紋の版が無い": ("fingerprint", None, None, [], 2, "正本の版を読めない", {}, 1),
    "判定しない: 指紋の重ね合わせが決まりに反する": ("fingerprint", None, None, [], 2, "指紋を出していない",
                                       {**DOCS_V2, "v2/removed.csv": "種類,対象\nQ&A,D-004\n"}, 2),
    "判定しない: 指紋の --docs が無い": ("fingerprint-nodocs", None, None, [], 2, "--docs", DOCS_V2, 2),
}

# 終了コードを変えず、出力の語の有無でだけ殺す変異（#1248。割れた行の名指しは出力だけで、終了コードに数えない）
OUTPUT_KILLED = {"規模: 前の回が無くても比べる", "規模: 前の回を最初の回にする", "規模: 記法の移行をまたいで比べる", "規模の比で同じ比も注意する", "規模の比で小さくなっても注意する", "規模の注意に比の名前を出さない", "規模の比で前の回の比を見ない", "規模の分母 0 を比べられないと言わない", "対象に持ち越す行も出す", "対象が前の回を読まない", "割れを名指ししない", "読めない行を名指ししない", "範囲の外を読めないと数えない", "重さ - でも振り分けで絞る", "読めないを割れの後に置き換える", "先頭 2 段だけを比べる", "最初と最後だけを比べる", "結果が割れるを変わると読まない", "確かめる行が無いとき割れを出さない", "同じ判定の段も割れと読む", "重さでなく振り分けで判定を読む"}

# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    # ---- 持ち越し（#1884）
    ("持ち越さない", "    carried = carried_checks(table_cells(table), order[:order.index(run)], remaining)\n", "    carried = {}\n",
     "持ち越し: 前の回に同じ指紋で確かめた行は今の回に確かめなくてよい（陽性対照）"),
    ("今の回の印を見ない", "    carried = {no: v for no, v in carried.items() if no not in now_marked}\n", "", "持ち越し: 今の回に確かめられなかった行は持ち越さない"),
    ("今の回の印で全部を持ち越さない", "    carried = {no: v for no, v in carried.items() if no not in now_marked}\n", "    carried = {} if now_marked else carried\n",
     "持ち越し: 今の回に確かめられなかった行のほかは持ち越す"),
    ("今の表に無い行も読む", "        if no not in rows or at <= barrier:\n", "        if at <= barrier:\n", "持ち越し: 前の回の印の行が今の表に無くても止まらない"),
    ("指紋の欄を狭く読む", "指紋([^）]*)|", "指紋\\s*([^）\\s]*)|", "持ち越し: 指紋の欄が崩れた印も今の回の確かめに数える"),
    ("区切りを・だけ読む", "\\s*[・、,，]?\\s*指紋", "\\s*・\\s*指紋", "持ち越し: 区切りが崩れた印も今の回の確かめに数える"),
    ("指紋の無い印の番号に・を許さない", "|([^）\\s]+))）", "|([^）\\s・]+))）", "条件: 指紋の無い印は番号に・を含んでも確かめの行（旧の読み方）"),
    ("閉じ括弧の前の空白を許す", "|([^）\\s]+))）", "|([^）\\s]+))\\s*）", "条件: 指紋の無い印は閉じ括弧の前に空白があれば印と読まない（旧の読み方）"),
    ("読めない印でも持ち越す", "    if dropped:\n        carried = {}\n", "", "持ち越し: 今の回に読めない印があれば何も持ち越さない"),
    ("指紋の欄の空白を外さない", "(m.group(1), m.group(2).strip())", "(m.group(1), m.group(2))", "持ち越し: 指紋の欄の前後の空白は外して比べる"),
    ("後の回も前の回と読む", "order[:order.index(run)]", "order", "持ち越し: --run で前の回を数えるときは後の回を持ち越さない"),
    ("指紋を比べない", " and fp == now for c, fp in marks)", " for c, fp in marks)", "持ち越し: 違う指紋は持ち越さない"),
    ("指紋の無い印も持ち越す", " and fp == now for c, fp in marks)", " and fp in (now, None) for c, fp in marks)", "持ち越し: 指紋の無い印は持ち越さない"),
    ("振り分けを見ない", ' and c["振り分け"] == KEEP and c["重さ"] == SAME and fp', ' and c["重さ"] == SAME and fp', "持ち越し: 前の回の 退ける は持ち越さない"),
    ("重さを見ない", ' and c["重さ"] == SAME and fp', " and fp", "持ち越し: 前の回の 変わる は持ち越さない"),
    ("1 つでも変わらないなら持ち越す", "        if all(c[\"確かめたか\"]", "        if any(c[\"確かめたか\"]", "持ち越し: 前の回に割れた行は持ち越さない"),
    ("前の回の読めない印を見ない", "            if unreadable_mark(c):\n                barrier = at\n", "", "持ち越し: 前の回に読めない印があればそれより前を持ち越さない"),
    ("読めない印の回より後も持ち越さない", " or at <= barrier:", " or barrier >= 0:", "持ち越し: 読めない印の回より後の確かめは持ち越す"),
    ("半角の括弧を印に似た書き方と読まない", 'LOOSE_MARK = re.compile(r"([（(]', 'LOOSE_MARK = re.compile(r"([（]', "持ち越し: 今の回の半角の括弧の確かめた印は読めない印"),
    ("内部行を印に似た書き方と読まない", "内部\\s*の?\\s*行", "内部\\s*の\\s*行", "持ち越し: 今の回の内部行の確かめた印は読めない印"),
    ("開き括弧の無い印を印に似た書き方と読まない", "([（(]\\s*)?内部", "([（(]\\s*)内部", "持ち越し: 今の回の開き括弧の無い確かめた印は読めない印"),
    ("括弧もコロンも無い語も印に似た書き方と読む", "(?(1)|\\s*[:：])", "", "持ち越し: 括弧もコロンも無い内部の行の語は持ち越しを止めない"),
    ("読めない印と同じ回の確かめは持ち越す", " or at <= barrier:", " or at < barrier:", "持ち越し: 読めない印と同じ回の確かめも持ち越さない"),
    ("印の無い確かめられないを読めない行と数えない", ' or c["確かめたか"] != findings.CONFIRMED))', "))", "持ち越し: 今の回の印の無い確かめられないは読めない行"),
    ("印の無い行を全部読めない行と数える", '(LOOSE_MARK.search(c["指摘"]) is not None or c["確かめたか"] != findings.CONFIRMED)', "True",
     "持ち越し: 今の回の印の無い確かめた行は持ち越しを止めない"),
    ("ほかの判定役の印も読む", ' = internal_mark(c) if c["判定役"] == DOMAIN_CHECKER else None', ' = internal_mark(c)',
     "持ち越し: ほかの判定役の印は持ち越さない"),
    ("最初の回の判定に従う", "    for at, run in enumerate(earlier):\n", "    for at, run in reversed(list(enumerate(earlier))):\n", "持ち越し: 後の回で判定し直した行は最後の回の判定に従う"),
    ("最後の回だけを見る", "        last.update((no, (at, run, marks)) for no, marks in mine.items())\n",
     "        last = {no: (at, run, marks) for no, marks in mine.items()}\n", "持ち越し: 触らなかった後の回を飛ばして持ち越す"),
    ("持ち越しても満たさない", "    lines = [f\"{no}: Domain Checker が確かめた行（印 `（内部の行: {no}）`）が回 {run} の指摘の表に無い\" for no in targets if no not in judged and no not in carried]",
     "    lines = [f\"{no}: Domain Checker が確かめた行（印 `（内部の行: {no}）`）が回 {run} の指摘の表に無い\" for no in targets if no not in judged]",
     "持ち越し: v1 の全部の行も持ち越す"),
    ("指紋の印を読まない", "指紋([^）]*)|", "指紋X([^）]*)|", "持ち越し: 前の回に同じ指紋で確かめた行は今の回に確かめなくてよい（陽性対照）"),
    ("指紋つきの印を確かめと読まない", "([^）\\s・、,，]+)", "([^）\\s・、,，]+)(?=）)", "条件: 指紋つきの確かめも 2 回目を回さない"),
    # ---- targets（#1884）
    ("対象に持ち越す行も出す", '    lines = [f"確かめる: {no} {mark_text(no, remaining[no])}" for no in targets if no not in carried]',
     '    lines = [f"確かめる: {no} {mark_text(no, remaining[no])}" for no in targets]', "対象: 持ち越す行は確かめる行に出さない"),
    ("対象が前の回を読まない", "        carried = carried_checks(table_cells(table), run_order(table) if record.exists() else [], remaining)\n", "        carried = {}\n",
     "対象: 前の回の同じ指紋の確かめを持ち越す"),
    ("対象が指摘の表の検査をしない", "            return EXIT_UNJUDGED, problems + [f\"指摘の表が check-findings-csv.py の検査に通らない（{len(problems)} 件）。対象を出していない\"]",
     "            return EXIT_OK, problems + [f\"指摘の表が check-findings-csv.py の検査に通らない（{len(problems)} 件）。対象を出していない\"]",
     "判定しない: 対象の指摘の表が検査に通らない"),
    ("対象が版の誤りでも出す", "    version, targets, remaining, problems = internal_targets(table, docs, \"対象を出していない\")\n    if problems:\n        return EXIT_UNJUDGED,",
     "    version, targets, remaining, problems = internal_targets(table, docs, \"対象を出していない\")\n    if problems:\n        return EXIT_OK,", "判定しない: 対象の重ね合わせが決まりに反する"),
    ("効く重さを見ない", "               if c[\"重さ\"] in EFFECTIVE and c[\"振り分け\"] != REJECTED\n",
     "               if c[\"振り分け\"] != REJECTED\n", "条件: 補いだけ"),
    ("退けた行も数える", " and c[\"振り分け\"] != REJECTED\n", "\n", "条件: 退けた行は数えない"),
    ("Red Team に絞らない", " and c[\"判定役\"] == RED_TEAM and", " and",
     "条件: ほかの判定役の効く重さは数えない"),
    ("狭いパスを数えない", " or c[\"レビュー\"] == NARROW)]", ")]", "条件: 狭いパスはほかの役でも数える"),
    ("1 回目の直しで 2 回目と読まない", "    second = any(c[\"レビュー\"] == SECOND for _, c in mine) or any(\n",
     "    second = any(c[\"レビュー\"] == SECOND for _, c in mine) and any(\n", "条件: 1 回目に直した行は 2 回目が指摘なしなら数えない"),
    ("いつも 2 回目と読む", "    last = SECOND if second else FIRST\n", "    last = SECOND\n", "条件: 1 回目が直さなければ 2 回目は無い"),
    ("回で絞らない", "    return run, [(number, c) for number, c in cells if c[\"回\"] == run], []\n",
     "    return run, [(number, c) for number, c in cells], []\n", "条件: 前の回の行は数えない"),
    ("検査に通らない表を数える", "    if code:\n        return None, [], problems", "    if False:\n        return None, [], problems",
     "判定しない: 指摘の表が検査に通らない"),
    # 「判定しない（2）」を崩す変異は、別の例外で 2 のままの形にしない——判定して 0 を返す形にする
    ("実行の行が無いのに満たすと言う", "    if not runs:\n        return None, [], [", "    if not runs:\n        return \"1\", [], [", "判定しない: 実行の行が無い"),
    ("--run を見ない", "    elif run not in {r[\"回\"] for r in runs}:\n", "    elif False:\n", "判定しない: --run が実行の行でない"),
    ("数えたのに 0", "    return EXIT_UNMET, lines + [f\"満たさない: {seen}——効く重さ", "    return EXIT_OK, lines + [f\"満たさない: {seen}——効く重さ",
     "条件: 判断が要るが 1 行（陽性対照）"),
    ("止めるを見ない", "    if decisions and rows[decisions[-1]][\"判断\"] == STOP:\n", "    if False:\n", "上限: 止めるなら数えずに達する"),
    ("数え始めを見ない", "    start = max((i for i in decisions if rows[i][\"判断\"] in RECOUNT), default=-1) + 1\n", "    start = 0\n",
     "上限: 続けるの後から数える"),
    ("回答待ちも数える", " and r[\"条件2〜4\"] in COUNTED]", "]", "上限: 回答待ち・満たすは数えない"),
    ("範囲: この窓で 3 行以上を重なりとする", "again = [n for n, c in seen.items() if c >= 2]", "again = [n for n, c in seen.items() if c >= 3]", "範囲: この窓で同じ機能が 2 行"),
    ("範囲: 前の窓を見ない", "carried = [n for n in seen if n in earlier]", "carried = []", "範囲: 前の窓にも出る"),
    ("範囲: - も機能に数える", ' and x.strip() != "-"]', "]", "範囲: - は機能に数えない"),
    ("範囲: 回答待ちも数える", 'if r["結果"] in findings.RUN_RESULTS and r["条件2〜4"] in COUNTED:', 'if r["結果"] in findings.RUN_RESULTS:', "範囲: 回答待ち・満たすは数えない"),
    ("範囲: 前の窓を表の最初から取る", "((cuts[-2] + 1) if len(cuts) >= 2 else 0)", "0", "範囲: 前の窓は 1 つ前の判断の後から"),
    ("範囲: 重なっても 0", "return EXIT_REPEAT, [\"重なる機能: \"", "return EXIT_OK, [\"重なる機能: \"", "範囲: この窓で同じ機能が 2 行"),
    ("範囲: 前の窓が無いとき最初の判断までを前の窓と読む", "== KEEP_GOING else []\n", "== KEEP_GOING else rows\n", "範囲: 1 回ずつなら重ならない"),
    ("範囲: 範囲を決め直した後も前の窓と重ねる", 'if cuts and rows[cuts[-1]]["判断"] == KEEP_GOING else []', "if cuts else []", "範囲: 範囲を決め直した後は前の窓と重ねない"),
    ("規模: 前の回を最初の回にする", "(runs[-2] if len(runs) >= 2 else None)", "(runs[0] if len(runs) >= 2 else None)", "規模: 前の回は直前の回"),
    ("規模: 記法の移行をまたいで比べる", 'if any(r["結果"] == MIGRATION for r in between):', "if False:", "規模: 記法の移行をまたがない"),
    ("規模の比で同じ比も注意する", "            if now > old:\n", "            if now >= old:\n", "規模: 同じなら注意を出さない"),
    ("規模の比で小さくなっても注意する", "            if now > old:\n", "            if now != old:\n", "規模: 小さくなれば注意を出さない"),
    ("規模の注意に比の名前を出さない", '"・".join(grown) + " が前の回より大きい', '"" + " が前の回より大きい', "規模: 比が 1 つだけ大きい"),
    ("規模の比で前の回の比を見ない", "ratio(before, top, bottom) if before else None", "None", "規模: 前の回より大きければ注意"),
    ("規模の分母 0 を比べられないと言わない", "or int(r[bottom]) == 0:", ":", "規模: 分母が 0 なら比べられない"),
    ("規模: 数でない行を比べる", 're.fullmatch(r"[0-9]+", r[top]) and re.fullmatch(r"[0-9]+", r[bottom])', "True", "規模: 数でない行は比べられない"),
    ("規模: 前の回が無くても比べる", "runs[-2] if len(runs) >= 2 else None", "runs[-1]", "規模: 前の回が無い"),
    ("N を 1 つずらす", "    if len(counted) >= n:\n", "    if len(counted) > n:\n", "上限: 3 行で達する"),
    ("--limit を使わない", "            code, lines = limit(args.record, int(args.limit))\n", "            code, lines = limit(args.record, LIMIT)\n",
     "上限: --limit で N を変える"),
    ("内部の Q&A で 2 回目と読まない", ', "内部の Q&A 表に記録する")', ")", "条件: 内部の Q&A に記録した行も 2 回目を回す"),
    ("列の足りない行を飛ばす", "    if short:\n", "    if False:\n", "判定しない: 記録の行の列が足りない"),
    ("2 回目のあとで直した行も数える", " and not fixed_after_second(c))", ")", "条件: 2 回目のあとで直した行は数えない"),
    ("次の回の行も直したと読む", 'and c["振り分け"] == FIX and c["結果"] != NEXT_RUN and',
     'and c["振り分け"] == FIX and', "条件: 結果が割れるが 2 回目に 1 行"),
    ("起票の行も直したと読む", 'and c["振り分け"] == FIX and c["結果"] != NEXT_RUN and',
     'and c["結果"] != NEXT_RUN and', "条件: 2 回目の起票の行は直しでないので数える"),
    ("判断が要るも直したと読む", ' and c["重さ"] != DECIDE\n', "\n", "条件: 2 回目の判断が要るは直しても数える"),
    # ---- internal（#1155）
    ("確かめの行で 2 回目と読む", " and not is_confirmation(c) for _, c in mine)", " for _, c in mine)", "条件: 内部の行の確かめだけでは 2 回目を回さない"),
    ("確かめの行を判定役で絞らない", 'return c["判定役"] == DOMAIN_CHECKER and c["振り分け"] == KEEP and', 'return c["振り分け"] == KEEP and',
     "条件: 印を引いた Red Team の直しは 2 回目を回す"),
    ("確かめの行を振り分けで絞らない", 'return c["判定役"] == DOMAIN_CHECKER and c["振り分け"] == KEEP and', 'return c["判定役"] == DOMAIN_CHECKER and',
     "条件: 仕様に移した印つきの行は 2 回目を回す"),
    ("全角のコロンを読まない", "（内部の行\\s*[:：]\\s*", "（内部の行: ", "条件: 全角のコロンの確かめも 2 回目を回さない"),
    ("全角のコロンを内部で読まない", "（内部の行\\s*[:：]\\s*", "（内部の行\\s*:\\s*", "内部: 全角のコロンの印も数える"),
    ("内部: 確かめていない行を見ない", " for no in targets if no not in judged and no not in carried]", " for no in targets if False]", "内部: 確かめた行が無い（陽性対照）"),
    ("内部: 満たさないのに 0", "        return EXIT_UNMET, lines + carry + dropped + [f\"満たさない: {seen}", "        return EXIT_OK, lines + carry + dropped + [f\"満たさない: {seen}",
     "内部: 1 行だけ確かめていない"),
    ("内部: 消した行も確かめる行に数える", " if c.status != diff_versions.REMOVED]", "]", "内部: 足した・変えた行をすべて確かめた"),
    ("内部: 前の版から変わらない行も求める", "    targets = [c.key for c in diff.changes[diff_versions.KIND_QA_INTERNAL]",
     "    targets = list(diff_versions.qa_layers(whole)[1]) or [c.key for c in diff.changes[diff_versions.KIND_QA_INTERNAL]",
     "内部: 足した・変えた行をすべて確かめた"),
    ("内部: 確かめられない行も数える", " and c[\"確かめたか\"] == findings.CONFIRMED:", ":", "内部: 確かめられない行は数えない"),
    ("内部: ほかの判定役も数える", " and c[\"判定役\"] == DOMAIN_CHECKER and", " and", "内部: ほかの判定役の行は数えない"),
    ("内部: 移していない行を見ない", " if c[\"振り分け\"] == MOVE]", " if False]", "内部: 移すと決めたのに残る"),
    ("内部: 退けた行も移すと読む", " if c[\"振り分け\"] == MOVE]", " if c[\"振り分け\"] in (MOVE, \"退ける\")]", "内部: 退けた行は残ってよい"),
    # 重ね合わせの違反・版が読めないは internal_targets が理由を返し、internal が 2 にする（#1884 で internal と targets が共有した）
    ("内部: 重ね合わせの違反でも判定する", "    version, targets, remaining, problems = internal_targets(table, docs, \"数え直していない\")\n    if problems:\n        return EXIT_UNJUDGED,",
     "    version, targets, remaining, problems = internal_targets(table, docs, \"数え直していない\")\n    if problems:\n        return EXIT_OK,", "判定しない: 内部の重ね合わせが決まりに反する"),
    ("内部: 版が読めないのに判定する", "    version, targets, remaining, problems = internal_targets(table, docs, \"数え直していない\")\n    if problems:\n        return EXIT_UNJUDGED,",
     "    version, targets, remaining, problems = internal_targets(table, docs, \"数え直していない\")\n    if problems:\n        return EXIT_OK,", "判定しない: 内部の版が無い"),
    # ---- 割れた行の名指し（#1248）。名指しは出力だけで終了コードを変えないので、殺す条件は「期待どおりでなくなる」（終了コードか、語の有無）
    ("割れを名指ししない", "    split = split_judgments(judged)  #", "    split = []  #", "内部: 割れた行を名指しする（陽性対照）"),
    ("割れを終了コードに数える", '    return EXIT_OK, [f"満たす: {seen}——すべて Domain Checker が確かめた"] + split\n',
     '    return (EXIT_UNMET if split else EXIT_OK), [f"満たす: {seen}——すべて Domain Checker が確かめた"] + split\n', "内部: 割れた行を名指しする（陽性対照）"),
    ("結果が割れるを変わると読まない", '**{w: "変わる" for w in EFFECTIVE}}', '"判断が要る": "変わる"}', "内部: 結果が割れるも変わる側として割れを名指しする"),
    ("確かめる行が無いとき割れを出さない", '[f"満たす: {seen}——確かめる行が無い"] + split', '[f"満たす: {seen}——確かめる行が無い"]', "内部: 確かめる行が無くても割れを名指しする"),
    ("最初と最後だけを比べる", "        if len({v for _, v, _ in verdicts}) > 1:\n", "        if verdicts and verdicts[0][1] != verdicts[-1][1]:\n", "内部: 往復した判定も割れと名指しする"),
    ("読めない行を名指ししない", "    return lines + unread\n", "    return lines\n", "内部: 実装に渡すに振った確かめた行を読めないと名指しする（F1。陽性対照）"),
    ("範囲の外を読めないと数えない", ' if c["重さ"] == "-"]', ' if c["振り分け"] == "実装に渡す"]', "内部: 範囲の外に振った確かめた行も読めないと名指しする"),
    ("重さ - でも振り分けで絞る", ' if c["重さ"] == "-"]', ' if c["重さ"] == "-" and c["振り分け"] in findings.NO_WEIGHT]', "内部: 重さ - で内部に記録する行も読めないと名指しする（P1。陽性対照）"),
    ("読めないを割れの後に置き換える", "    return lines + unread\n", "    return lines or unread\n", "内部: 割れと読めないが同じ行に同時にあれば両方出す"),
    ("先頭 2 段だけを比べる", "        if len({v for _, v, _ in verdicts}) > 1:\n", "        if len({v for _, v, _ in verdicts[:2]}) > 1:\n", "内部: 3 段目だけ違う判定も割れと名指しする（F2）"),
    ("同じ判定の段も割れと読む", "        if len({v for _, v, _ in verdicts}) > 1:\n", "        if len(verdicts) > 1:\n", "内部: 同じ判定の段は割れと読まない"),
    ("重さでなく振り分けで判定を読む", '        verdicts = [(c["レビュー"], names[c["重さ"]], number) for number, c in rows if c["重さ"] in names]\n',
     '        verdicts = [(c["レビュー"], names[c["重さ"]], number) for number, c in rows if c["重さ"] in names and c["振り分け"] != REJECTED]\n',
     "内部: 割れた行を名指しする（陽性対照）"),
    ("表が無ければ判定しない", "    if not record.exists():\n        return EXIT_OK", "    if False:\n        return EXIT_OK", "上限: 表が無ければ 0 回"),
    # ---- fingerprint（#1707）
    ("指紋: 重ね合わせの違反でも出す", '        return EXIT_UNJUDGED, problems + [f"重ね合わせが決まりに反する（{len(problems)} 件）。指紋を出していない"]',
     '        return EXIT_OK, problems + [f"重ね合わせが決まりに反する（{len(problems)} 件）。指紋を出していない"]', "判定しない: 指紋の重ね合わせが決まりに反する"),
    ("指紋: 版が読めないのに出す", '        return EXIT_UNJUDGED, [f"指紋を出していない', '        return EXIT_OK, [f"指紋を出していない', "判定しない: 指紋の版が無い"),
]

# 入力の指紋の式（`fingerprint`）を壊す変異（#1707）——性質（`property_problems`）が落ちることで殺す（終了コードの試料では判別しない）
FINGERPRINT_MUTATIONS: list[tuple[str, str, str]] = [
    ("spec/ も見る", "    return rel.startswith(WATCHED_DIRS) and not", "    return True and not"),
    ("図の書き出しも見る", " and not rel.lower().endswith(UNWATCHED_SUFFIXES)\n", "\n"),
    ("長さを前に付けない", '            digest.update(len(part).to_bytes(8, "big"))\n', ""),
    ("パスを入れない", '        for part in (rel.encode("utf-8"), rendered[rel]):\n', "        for part in (rendered[rel],):\n"),
    ("並べない", "    for rel in sorted(r for r in rendered if watched(r)):\n", "    for rel in [r for r in rendered if watched(r)]:\n"),
    ("バイトを入れない", '        for part in (rel.encode("utf-8"), rendered[rel]):\n', '        for part in (rel.encode("utf-8"),):\n'),
    # 1 パス目の V1-R2: 長さの代わりに NUL で区切る・パスにだけ長さを付ける（どちらも、2 つ目のパスを 1 つ目のバイトに埋めた全体と同じ並びになる）
    ("NUL で区切る", '            digest.update(len(part).to_bytes(8, "big"))\n            digest.update(part)\n',
     '            digest.update(part)\n            digest.update(b"\\0")\n'),
    ("パスにだけ長さを付ける", '            digest.update(len(part).to_bytes(8, "big"))\n',
     '            digest.update(len(part).to_bytes(8, "big") if isinstance(part, bytes) and part == rel.encode("utf-8") else b"")\n'),
]


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise AssertionError(f"{name}{(': ' + detail) if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    tmp = Path(tempfile.gettempdir()).resolve()
    check(f"試料が一時ディレクトリの中: {path}", tmp in path.resolve().parents)


def run_one(script: Path, work: Path, case: tuple) -> tuple[int, str]:
    command, table, runs, extra = case[:4]
    docs, version = (case[6], case[7]) if len(case) > 6 else (None, 1)
    if work.exists():
        shutil.rmtree(work)
    folder = work / "spec-review"
    folder.mkdir(parents=True)
    assert_in_tmp(folder)
    for rel, text in (docs or {}).items():
        path = work / "docs" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        assert_in_tmp(path)
        path.write_text(text, encoding="utf-8")
    findings_path = str(folder / f"v{version}-findings.csv")
    if table is not None and "{FP:" in table:
        # いまの指紋は、指摘の表を置く前に本体の targets が出す印から取る（#1884。式を試料に写さない）
        proc = subprocess.run([sys.executable, "-I", str(script), "targets", findings_path, "--docs", str(work / "docs")],
                              capture_output=True, text=True, cwd=work)
        marks = dict(re.findall(r"^確かめる: (\S+) （内部の行: \S+・指紋 ([0-9a-f]+)）$", proc.stdout, flags=re.MULTILINE))
        table = re.sub(r"\{FP:([^}]+)\}", lambda m: marks.get(m.group(1), "指紋を取れなかった"), table)
    if table is not None:
        (folder / f"v{version}-findings.csv").write_text(table, encoding="utf-8")
    if runs is not None:
        (folder / f"v{version}.csv").write_text(runs, encoding="utf-8")
    if command == "conditions":
        argv = ["conditions", findings_path]
    elif command == "internal":
        argv = ["internal", findings_path, "--docs", str(work / "docs")]
    elif command == "internal-nodocs":
        argv = ["internal", findings_path]
    elif command == "targets":
        argv = ["targets", findings_path, "--docs", str(work / "docs")]
    elif command == "targets-nodocs":
        argv = ["targets", findings_path]
    elif command == "fingerprint":
        argv = ["fingerprint", "--docs", str(work / "docs")]
    elif command == "fingerprint-nodocs":
        argv = ["fingerprint"]
    elif command in ("limit", "scope", "scale"):
        argv = [command, str(folder / "v1.csv")]
    else:
        argv = []
    proc = subprocess.run([sys.executable, "-I", str(script), *argv, *extra], capture_output=True, text=True, cwd=work)
    return proc.returncode, proc.stdout + proc.stderr


def as_expected(case: tuple, result: tuple[int, str]) -> bool:
    """終了コードと出力の語を見る。語が `!` で始まれば、その語が出力に無いことを見る（#1248——割れた行を名指ししない試料）。"""
    word = case[5]
    present = word[1:] not in result[1] if word.startswith("!") else word in result[1]
    return result[0] == case[4] and present


def section(markdown: str, heading: str) -> str:
    rest = markdown[markdown.index(heading) + len(heading):]
    m = re.search(r"^#{2,3} ", rest, re.M)
    return rest[: m.start()] if m else rest


def constant(source: str, name: str):
    found = re.search(rf"^{name} = \((.*)\)$", source, flags=re.MULTILINE)
    return re.findall(r'"([^"]+)"', found.group(1)) if found else None


def reference_mismatches(source: str, spec_exit: str) -> list[str]:
    problems = []
    weights = section(spec_exit, "## 指摘の重さ")
    effective = re.findall(r"^\| `([^`]+)` \|[^\n]*\| \*\*効く\*\* \|$", weights, flags=re.MULTILINE)
    if effective != constant(source, "EFFECTIVE"):
        problems.append(f"効く重さ: references {effective} ≠ 本体 {constant(source, 'EFFECTIVE')}")
    limit = section(spec_exit, "### 上限")
    if "`条件2〜4` が `満たさない` か `判定できなかった` の行が 3 つあれば" not in limit or constant(source, "COUNTED") != ["満たさない", "判定できなかった"]:
        problems.append("上限の数える値・N=3 が references と違う")
    if "`判断` が `続ける` か `範囲を決め直す` の最後の行の後" not in limit or constant(source, "RECOUNT") != ["続ける", "範囲を決め直す"]:
        problems.append("数え始めの判断が references と違う")
    if not re.search(r"^LIMIT = 3$", source, flags=re.MULTILINE):
        problems.append("LIMIT が 3 でない")
    problems += mark_mismatches(source, section(spec_exit, "### 指摘の表"), "spec-exit.md の「指摘の表」")
    return problems


def fingerprint_mismatches(source: str, spec_exit: str) -> list[str]:
    """列の名前・見る範囲・除く拡張子・指紋の形が、spec-exit.md の「記録の表」と「抜けた後の変更」の写しか（#1707）。"""
    problems = []
    record = section(spec_exit, "### 記録の表")
    column = re.search(r'^FINGERPRINT_COLUMN = "([^"]+)"$', source, flags=re.MULTILINE)
    if not column or f"| `{column.group(1)}` |" not in record:
        problems.append("記録の表に本体の FINGERPRINT_COLUMN の列が無い")
    after = section(spec_exit, "### 抜けた後の変更（#1707）")
    watched = next((l for l in after.splitlines() if l.startswith("- **見る範囲**")), "")
    dirs = re.findall(r"`([^`]+/)`", watched)
    if dirs != constant(source, "WATCHED_DIRS"):
        problems.append(f"見る範囲: references {dirs} ≠ 本体 {constant(source, 'WATCHED_DIRS')}")
    suffixes = next((l for l in after.splitlines() if l.startswith("- **除く拡張子**")), "")
    found = re.findall(r"`(\.[a-z]+)`", suffixes)
    if found != constant(source, "UNWATCHED_SUFFIXES"):
        problems.append(f"除く拡張子: references {found} ≠ 本体 {constant(source, 'UNWATCHED_SUFFIXES')}")
    if "`sha256:` と 64 桁の 16 進" not in after or 'FINGERPRINT_FORM = re.compile(r"^sha256:[0-9a-f]{64}$")' not in source:
        problems.append("指紋の形が references と本体で違う")
    return problems


def load(path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"crr_{abs(hash(path))}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def property_problems(module, seed: int, examples: int = 300) -> list[str]:
    """入力の指紋の性質（計画の A3）。期待値は本体の式で作らない——同じ全体の 2 つの写しを比べ、違う全体どうしを比べる。"""
    import random
    rng = random.Random(seed)
    fp = module.fingerprint
    problems: list[str] = []
    names = ["a.md", "b.csv", "screens/common.md", "data/x.csv", "é.md", "日本.csv", "s p.md", "z"]
    tops = ["requirements/", "shared/"]

    def rand_bytes() -> bytes:
        return bytes(rng.randrange(256) for _ in range(rng.choice([0, 1, 2, 5, 17])))

    for _ in range(examples):
        watched = {rng.choice(tops) + rng.choice(names) + str(rng.randrange(3)): rand_bytes() for _ in range(rng.randrange(1, 6))}
        other = {"spec/qa-dev.csv": rand_bytes(), "spec/order.md": rand_bytes(), "requirements/flow.svg": rand_bytes(),
                 "shared/infra.PNG": rand_bytes(), "removed.csv": rand_bytes()}
        whole = {**watched, **other}
        base = fp(whole)
        # 等価: 辞書の順と見ない範囲に依らない
        shuffled = list(whole.items())
        rng.shuffle(shuffled)
        if fp(dict(shuffled)) != base:
            problems.append(f"seed {seed}: 辞書の順で指紋が変わる")
            break
        changed_other = {**whole, **{k: v + b"!" for k, v in other.items()}}
        if fp(changed_other) != base:
            problems.append(f"seed {seed}: 見ない範囲（spec/・図・版の外）の変更で指紋が変わる")
            break
        # 鋭敏: 見る範囲の 1 つのバイト・パス・足す・消すで変わる
        key = rng.choice(sorted(watched))
        if fp({**whole, key: whole[key] + b"\x00"}) == base:
            problems.append(f"seed {seed}: {key} のバイトを変えても指紋が変わらない")
            break
        if fp({**{k: v for k, v in whole.items() if k != key}, key + "x": whole[key]}) == base:
            problems.append(f"seed {seed}: {key} のパスを変えても指紋が変わらない")
            break
        if fp({k: v for k, v in whole.items() if k != key}) == base:
            problems.append(f"seed {seed}: {key} を消しても指紋が変わらない")
            break
        if fp({**whole, rng.choice(tops) + "new-" + rng.choice(names): rand_bytes()}) == base:
            problems.append(f"seed {seed}: 見る範囲にファイルを足しても指紋が変わらない")
            break
        # 境界: パスとバイトの区切りを動かした 2 つの全体
        cut = rng.randrange(0, 4)
        tail = rand_bytes() or b"q"
        left = {f"requirements/a{'b' * cut}": tail}
        right = {"requirements/a": ("b" * cut).encode() + tail}
        if cut and fp(left) == fp(right):
            problems.append(f"seed {seed}: パスとバイトの区切りを動かした全体が同じ指紋（{left} / {right}）")
            break
        # 2 つのファイルを 1 つにつないだ全体——ありがちな並べ方（区切りの語・パスにだけ長さ）で、2 つ目のパスを 1 つ目のバイトに埋めた形（1 パス目の V1-R2）
        a, b = sorted(rng.sample([rng.choice(tops) + n for n in names], 2))
        x, y = rand_bytes(), rand_bytes()
        pair = {a: x, b: y}
        for glue in (b"\0", b"", b"\n", b"\0\0", b":"):
            for joined in (x + glue + b.encode() + glue + y, x + glue + b.encode() + glue + y + glue,
                           x + len(b.encode()).to_bytes(8, "big") + b.encode() + y):
                if fp({a: joined}) == fp(pair):
                    problems.append(f"seed {seed}: 2 つのファイル {pair} を 1 つにつないだ全体 {{{a!r}: {joined!r}}} が同じ指紋")
                    break
            if problems:
                break
        if problems:
            break
        two = {"requirements/a": b"x", "requirements/b": b"y"}
        if fp(two) == fp({"requirements/a": b"xrequirements/by"}) or fp(two) == fp({"requirements/a": b"y", "requirements/b": b"x"}):
            problems.append(f"seed {seed}: 2 つのファイルの並びを入れ替えた・つないだ全体が同じ指紋")
            break
    return problems


# 行の指紋の式を壊す変異（#1884）。性質（row_property_problems）で落ちる
ROW_FINGERPRINT_MUTATIONS: list[tuple[str, str, str]] = [
    ("行の指紋に長さを付けない", "b\"\".join(len(part).to_bytes(8, \"big\") + part for part in parts)", "b\"\".join(parts)"),
    ("行の指紋に値を入れない", "(name.encode(\"utf-8\"), (row[name] or \"\").encode(\"utf-8\"))", "(name.encode(\"utf-8\"),)"),
    ("行の指紋を列の名前で並べない", "for name in sorted(row) for part", "for name in row for part"),
    ("行の指紋で最後の列を見ない", "for name in sorted(row) for part", "for name in sorted(row)[:-1] for part"),
    ("行の指紋の桁を減らす", ".hexdigest()[:12]", ".hexdigest()[:8]"),
    ("行の指紋で値の先頭だけを見る", "(row[name] or \"\").encode(\"utf-8\"))", "(row[name] or \"\")[:20].encode(\"utf-8\"))"),
    ("行の指紋で値の先頭 100 文字だけを見る", "(row[name] or \"\").encode(\"utf-8\"))", "(row[name] or \"\")[:100].encode(\"utf-8\"))"),
    ("行の指紋で大文字と小文字を区別しない", "(row[name] or \"\").encode(\"utf-8\"))", "(row[name] or \"\").casefold().encode(\"utf-8\"))"),
    ("行の指紋を NFKC で揃える", "(row[name] or \"\").encode(\"utf-8\"))", "__import__(\"unicodedata\").normalize(\"NFKC\", row[name] or \"\").encode(\"utf-8\"))"),
    ("行の指紋を NUL で区切る", "b\"\".join(len(part).to_bytes(8, \"big\") + part for part in parts)", "b\"\\x00\".join(parts)"),
]


def row_property_problems(module, seed: int, examples: int = 300) -> list[str]:
    """行の指紋（`row_fingerprint`）の性質（計画の受入基準 2。#1884）: 形が 12 桁の 16 進・列の並べ方に依らない・どの列の値を 1 文字変えても変わる・
    値を別の列へ動かしても変わる・隣り合う列の値の区切りを動かしても変わる。"""
    import random
    rng = random.Random(seed)
    alphabet = "ABab甲乙,/ 0０Ａ（）()\n\x00"
    # 見た目の近い文字の組（大文字と小文字・全角と半角）。1 文字をこの片割れに変えても指紋が変わることを見る——casefold・NFKC で揃える式を殺す（狭いパスの N-F3）
    twins = {"A": "a", "a": "A", "B": "b", "b": "B", "Ａ": "A", "０": "0", "0": "０", "（": "(", "(": "（", "）": ")", ")": "）"}
    columns = ["No", "起票元", "質問", "選択肢", "推奨", "推奨の理由", "回答", "反映先", "状態", "費用への影響"]
    fp = module.row_fingerprint
    problems = []
    for _ in range(examples):
        # 短い値と、実運用の回答・質問と同じ長さの値と、それより長い値を混ぜる（2 パス目の P2-3・狭いパスの N-F3——値の先頭だけを見る式を殺す）
        row = {c: "".join(rng.choice(alphabet) for _ in range(rng.choice((rng.randrange(0, 6), rng.randrange(20, 60), rng.randrange(100, 400))))) for c in columns}
        now = fp(row)
        if not re.fullmatch(r"[0-9a-f]{12}", now):
            problems.append(f"seed {seed}: 指紋の形が 12 桁の 16 進でない: {now!r}")
            break
        shuffled = list(row.items())
        rng.shuffle(shuffled)
        if fp(dict(shuffled)) != now:
            problems.append(f"seed {seed}: 列の並べ方で指紋が変わる: {row!r}")
            break
        column = rng.choice(columns)
        at = rng.randrange(len(row[column]) + 1)
        changed = {**row, column: row[column][:at] + rng.choice(alphabet) + row[column][at:]}
        if fp(changed) == now:
            problems.append(f"seed {seed}: 列 {column} を変えても同じ指紋: {row!r}")
            break
        twin = rng.choice(sorted(twins))
        if fp({**row, column: row[column][:at] + twin + row[column][at:]}) == fp({**row, column: row[column][:at] + twins[twin] + row[column][at:]}):
            problems.append(f"seed {seed}: 列 {column} の {at} 文字目を {twin!r} と {twins[twin]!r} にした 2 行が同じ指紋: {row!r}")
            break
        a, b = rng.sample(columns, 2)
        if row[a] != row[b] and fp({**row, a: row[b], b: row[a]}) == now:
            problems.append(f"seed {seed}: 列 {a}・{b} の値を入れ替えても同じ指紋: {row!r}")
            break
        i = rng.randrange(len(columns) - 1)
        left, right = sorted(columns)[i], sorted(columns)[i + 1]
        if row[right]:
            moved = {**row, left: row[left] + row[right][0], right: row[right][1:]}
            if fp(moved) == now:
                problems.append(f"seed {seed}: 列 {left}・{right} の区切りを動かしても同じ指紋: {row!r}")
                break
        # 区切りの文字（NUL）と次の列の名前を値に含めて、境目を動かした 2 行（区切りの文字で並べると同じバイト列になる。2 パス目の P2-3）
        token = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 4)))
        if fp({**row, left: row[left] + "\x00" + right + "\x00" + token}) == fp({**row, right: token + "\x00" + right + "\x00" + row[right]}):
            problems.append(f"seed {seed}: 列 {left}・{right} の境目を NUL と列の名前ごと動かしても同じ指紋: {row!r}")
            break
        # 値に次の列の名前を含む行と、その名前を次の列の値に置いた行（名前と値を区切らずに並べると同じバイト列になる）
        if fp({**row, left: row[left] + right, right: ""}) == fp({**row, right: right}):
            problems.append(f"seed {seed}: 列 {left} の値の末尾の {right!r} と、列 {right} の値 {right!r} が同じ指紋: {row!r}")
            break
    return problems


def mark_mismatches(source: str, text: str, where: str) -> list[str]:
    """内部の行の印——指紋つき `（内部の行: <No>・指紋 <指紋>）`（#1884）と指紋の無い `（内部の行: <No>）`（#1155）——が文書に在り、
    本体の `INTERNAL_MARK` がその形から番号と指紋を取り出すか。"""
    pattern = re.search(r'^INTERNAL_MARK = re\.compile\(r"(.+?)"\)', source, flags=re.MULTILINE)
    if not pattern:
        return ["本体に INTERNAL_MARK が無い"]
    problems = []
    for form, expected in (("（内部の行: <No>・指紋 <指紋>）", ("D-S-003", "1a2b3c4d5e6f")), ("（内部の行: <No>）", ("D-S-003", None))):
        if f"`{form}`" not in text:
            problems.append(f"内部の行の印 {form} が {where} に無い")
            continue
        m = re.search(pattern.group(1), form.replace("<No>", "D-S-003").replace("<指紋>", "1a2b3c4d5e6f"))
        got = None if not m else (m.group(1), m.group(2).strip()) if m.group(1) is not None else (m.group(3), None)
        if got != expected:
            problems.append(f"本体の INTERNAL_MARK が {where} の印 {form} から番号と指紋 {expected} を取り出せない")
    return problems


def spec_review_text() -> str:
    """spec-review の手順の本文（段のファイル）を手順の順につなぐ。見出し `### 1.`〜`### 7.` は段のファイルが持つ。"""
    names = ("stage-start.md", "stage-write.md", "stage-review.md", "stage-review-formal.md", "stage-triage.md", "stage-narrow.md", "stage-exit.md", "stage-stop.md")
    return "\n".join((SPEC_REVIEW_STAGES / n).read_text(encoding="utf-8") for n in names)


def step6_problems(skill: str) -> list[str]:
    """spec-review の手順 6 が、数え直しを厳しくする向きにだけ使い、`回答待ち` を `結果が割れる` の行で `満たさない` に直させるか（N2）。"""
    step = skill.split("### 6.", 1)[-1].split("### 7.", 1)[0]
    problems = []
    if "`回答待ち` なら変えない" in step:
        problems.append("「回答待ち なら変えない」が残る——結果が割れる の行が出ても 満たさない にならない")
    if "`回答待ち` で、数えた行に `結果が割れる` があれば `満たさない`" not in step:
        problems.append("回答待ちを 結果が割れる で 満たさない にする文が無い")
    return problems


def scope_doc_problems(spec_exit: str, spec_scope: str, skill: str, autopilot: str, red_team: str) -> list[str]:
    """#1960 の決まり（範囲の重なり・規模の比・偏り・失敗の返し方の既定・範囲を減らす推奨・形式検査の既定の対象）が、原本と入口に書いてあるか。"""
    problems = []
    first = skill.split("### 1.", 1)[-1].split("### 2.", 1)[0]
    six = skill.split("### 6.", 1)[-1].split("### 7.", 1)[0]
    seven = skill.split("### 7.", 1)[-1]
    four = skill.split("### 4.", 1)[-1].split("### 5.", 1)[0]
    going = autopilot.split("### 上限で続ける", 1)[-1].split("### 推奨を暫定で採る", 1)[0]
    limit = section(spec_exit, "### 上限")
    for ok, what in (
        ("check-review-record.py scope spec-review/v<n>.csv" in first and "`続ける` を推奨にしない" in first, "spec-review の手順 1 が scope を呼び、続けるを推奨にしない"),
        ("findings-by-feature.py --runs" in six and "`偏り:`" in six, "spec-review の手順 6 が --runs の偏りで簡単にする質問を起票する"),
        ("check-review-record.py scale" in seven or "scale spec-review/v<n>.csv" in seven, "spec-review の手順 7 が規模の比を報告に出す"),
        ("範囲を減らす案を入れ" in four, "spec-review の手順 4 が推奨に範囲を減らす案を入れさせる"),
        ("check-review-record.py scope" in going and "`続ける` を選ばない" in going and "起票はしない" in going, "autopilot の「上限で続ける」が scope が 1 なら続けず案を渡して止まる"),
        ("check-review-record.py scope <記録>" in limit and "autopilot は 1 のとき `続ける` を線で選ばない" in limit, "spec-exit.md の「上限」が scope を決める"),
        ("check-review-record.py scale" in spec_exit and "範囲を減らす判断が要るかもしれない" in section(spec_exit, "## 仕様の規模"), "spec-exit.md の「仕様の規模」が規模の比を決める"),
        ("**既定の対象は状態の遷移である**" in spec_exit and "言い回し・終了コードの値" in section(spec_exit, "## 形式検査の対象"), "spec-exit.md の形式検査の既定の対象が状態の遷移"),
        ("失敗の言い回し・終了コードの値の違いは、要求がそれを名指していなければ `補い`" in section(spec_exit, "## 指摘の重さ"), "spec-exit.md の指摘の重さが失敗の言い回しを補いにする"),
        ("### 失敗の返し方の既定" in spec_scope and "言い回しと終了コードの値は実装に渡す" in spec_scope, "spec-scope.md が失敗の返し方の既定を持つ"),
        ("### 推奨は範囲を減らす側から考える" in spec_scope and "やらない・断る" in spec_scope, "spec-scope.md が範囲を減らす推奨を持つ"),
        ("`偏り:`" in section(spec_scope, "### 指摘の偏りを、切り方の材料として返す"), "spec-scope.md の指摘の偏りが偏りの行で簡単にする質問を起票させる"),
        ("失敗の返し方の既定" in red_team and "範囲を減らす案" in red_team, "red-team.md が失敗の言い回しを補いにし、範囲を減らす案を選択肢に入れる"),
    ):
        if not ok:
            problems.append(what)
    return problems


def main() -> int:
    source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="check-review-record-test-") as tmp:
        root = Path(tmp)
        scripts = root / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        print("試料")
        for i, (name, case) in enumerate(CASES.items()):
            result = run_one(scripts / TARGET, root / f"c{i}", case)
            check(f"試料: {name}", as_expected(case, result), f"期待 {case[4]}・{case[5]!r} / 実際 {result[0]}・{result[1][-400:]!r}")
        print(f"  {len(CASES)} 件 OK")

        print("references との突き合わせ")
        spec_exit = SPEC_EXIT.read_text(encoding="utf-8")
        problems = reference_mismatches(source, spec_exit)
        check("本体の定数が references/spec-exit.md と一致する", not problems, "; ".join(problems))
        broken = re.sub(r"(\| `結果が割れる` \|[^\n]*\| )\*\*効く\*\*( \|)", r"\1効かない\2", spec_exit, count=1)
        check("崩した references で突き合わせが落ちる（陽性対照）", reference_mismatches(source, broken) != [])
        check("印を崩した references で突き合わせが落ちる（陽性対照）",
              reference_mismatches(source, spec_exit.replace("`（内部の行: <No>）`", "`（内部: <No>）`")) != [])
        check("指紋つきの印を崩した references で突き合わせが落ちる（陽性対照）",
              reference_mismatches(source, spec_exit.replace("`（内部の行: <No>・指紋 <指紋>）`", "`（内部の行: <No> 指紋 <指紋>）`")) != [])
        check("指紋を取り出さない本体で突き合わせが落ちる（陽性対照）",
              mark_mismatches(source.replace("指紋([^）]*)|", "指紋[^）]*()|"), spec_exit, "x") != [])
        problems = mark_mismatches(source, DOMAIN_CHECKER.read_text(encoding="utf-8"), "agents/domain-checker.md")
        check("domain-checker.md の印が本体の印と同じ形", not problems, "; ".join(problems))
        print("  OK")

        print("範囲の重なり・規模の比・偏りの決まり（#1960）")
        scope_md, autopilot_md, red_md = [p.read_text(encoding="utf-8") for p in (SPEC_SCOPE, AUTOPILOT, RED_TEAM)]
        review_md = spec_review_text()
        problems = scope_doc_problems(spec_exit, scope_md, review_md, autopilot_md, red_md)
        check("原本と入口が #1960 の決まりを書いている", not problems, "; ".join(problems))
        for name, args in (("spec-review が scope を呼ばない", (spec_exit, scope_md, review_md.replace("check-review-record.py scope spec-review", "x"), autopilot_md, red_md)),
                           ("autopilot が続けるを選ばない文を持たない", (spec_exit, scope_md, review_md, autopilot_md.replace("`続ける` を選ばない", "x"), red_md)),
                           ("spec-exit が規模の比を持たない", (spec_exit.replace("check-review-record.py scale", "x"), scope_md, review_md, autopilot_md, red_md)),
                           ("spec-scope が失敗の返し方の既定を持たない", (spec_exit, scope_md.replace("### 失敗の返し方の既定", "### x"), review_md, autopilot_md, red_md)),
                           ("red-team が範囲を減らす案を持たない", (spec_exit, scope_md, review_md, autopilot_md, red_md.replace("範囲を減らす案", "x")))):
            check(f"崩した原本・入口で突き合わせが落ちる（陽性対照）: {name}", scope_doc_problems(*args) != [])
        print("  OK")

        print("入力の指紋（#1707）")
        problems = fingerprint_mismatches(source, spec_exit)
        check("本体の指紋の定数が references/spec-exit.md と一致する", not problems, "; ".join(problems))
        # 陽性対照は項目ごと（1 パス目の CR1-6——1 つの置換が見る範囲の行に届かず、列の名前の置換だけで落ちていた）
        watched_line = next(l for l in spec_exit.splitlines() if l.startswith("- **見る範囲**"))
        suffix_line = next(l for l in spec_exit.splitlines() if l.startswith("- **除く拡張子**"))
        for name, broken in (("列の名前", spec_exit.replace("| `入力の指紋` |", "| `指紋` |")),
                             ("見る範囲", spec_exit.replace(watched_line, watched_line.replace("`shared/`", "`shared/x/`"))),
                             ("除く拡張子", spec_exit.replace(suffix_line, suffix_line.replace("・`.ico`", ""))),
                             ("指紋の形", spec_exit.replace("`sha256:` と 64 桁の 16 進", "`sha256:` と 16 進"))):
            check(f"崩した references で指紋の突き合わせが落ちる（陽性対照・{name}）", fingerprint_mismatches(source, broken) != [])
        check("spec-review の手順 6 が fingerprint の値を 抜けた の行に写させる",
              "check-review-record.py fingerprint --docs docs" in spec_review_text().split("### 6.", 1)[-1].split("### 7.", 1)[0])
        import random
        seed = random.randrange(2 ** 32)
        print(f"  プロパティテスト（property_A3）の seed: {seed}")
        module = load(scripts / TARGET)
        problems = property_problems(module, seed)
        check("指紋の性質（property_A3）", not problems, "; ".join(problems))
        # 記録の行の指紋の読み出し（scaffold.py が読み込む）
        rec = root / "fp-record" / "v1.csv"
        rec.parent.mkdir(parents=True)
        rec.write_text(R_HEAD.rstrip("\n") + ",入力の指紋\n" + run_row("1", "2026-11-01").rstrip("\n") + ",-\n"
                       + run_row("2", "2026-11-02", "抜けた", "満たす", feature="-").rstrip("\n") + ",sha256:" + "a" * 64 + "\n"
                       + "3,2026-11-02,モデルの保存,-,-,-,-,-,-,-\n"
                       # 欄の無い 抜けた の実行の行（2 パス目の CR2-1——長さの歯止めに届く行）
                       + run_row("4", "2026-11-03", "抜けた", "満たす", feature="-"), encoding="utf-8")
        check("run_fingerprint が実行の行の値を読む", module.run_fingerprint(rec, "2") == "sha256:" + "a" * 64 and module.run_fingerprint(rec, "1") == "-")
        check("run_fingerprint が実行の行でない行を読まない", module.run_fingerprint(rec, "3") is None)
        check("run_fingerprint が欄の無い 抜けた の行を None と読む（例外にしない）", module.run_fingerprint(rec, "4") is None)
        rec.write_text(RUNS, encoding="utf-8")
        check("run_fingerprint が列の無い表を None と読む", module.run_fingerprint(rec, "2") is None)
        for name, before, after in FINGERPRINT_MUTATIONS:
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            broken = root / "fp-mut" / TARGET
            if broken.parent.exists():
                shutil.rmtree(broken.parent)
            shutil.copytree(scripts, broken.parent)
            broken.write_text(source.replace(before, after), encoding="utf-8")
            check(f"指紋の式の変異を性質で殺す: {name}", property_problems(load(broken), seed) != [])
        print(f"  OK（変異 {len(FINGERPRINT_MUTATIONS)} 件）")

        print("内部の行の指紋（#1884）")
        print(f"  プロパティテスト（受入基準 2）の seed: {seed}")
        problems = row_property_problems(module, seed)
        check("行の指紋の性質", not problems, "; ".join(problems))
        for name, before, after in ROW_FINGERPRINT_MUTATIONS:
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            broken = root / "row-fp-mut" / TARGET
            if broken.parent.exists():
                shutil.rmtree(broken.parent)
            shutil.copytree(scripts, broken.parent)
            broken.write_text(source.replace(before, after), encoding="utf-8")
            check(f"行の指紋の式の変異を性質で殺す: {name}", row_property_problems(load(broken), seed) != [])
        print(f"  OK（変異 {len(ROW_FINGERPRINT_MUTATIONS)} 件）")

        print("spec-review の手順 6（狭いパスの N2）")
        problems = step6_problems(spec_review_text())
        check("手順 6 が、回答待ちの行で数え直しに 結果が割れる があれば 満たさない にさせる", not problems, "; ".join(problems))
        print("  OK")

        print("変異テスト")
        for name, before, after, killer in MUTATIONS:
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            mutated = root / "mutated"
            if mutated.exists():
                shutil.rmtree(mutated)
            shutil.copytree(scripts, mutated)
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            case = CASES[killer]
            original = run_one(scripts / TARGET, root / "orig", case)
            result = run_one(mutated / TARGET, root / "mut", case)
            check(f"変異の前は期待どおり: {name}", as_expected(case, original))
            killed = result[0] != original[0] or (name in OUTPUT_KILLED and not as_expected(case, result))
            check(f"変異を殺す（終了コードが変わる。名指しの変異だけは語の有無）: {name} ← {killer}", killed, f"{result[0]} {result[1][-300:]!r}")
        print(f"  変異 {len(MUTATIONS)} 件 OK")
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print(f"NG: {e}")
        sys.exit(1)
