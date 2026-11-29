#!/usr/bin/env python3
"""`check-signoff.py`（2 つのサインオフのタグの照合）の回帰テスト。

    python3 scripts/test-check-signoff.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-spec-exit.py` と同じ形。

見るもの:

1. **比べる場所（v1〜v<n> の `shared/`・`requirements/`・`spec/`（`spec/qa-dev.csv` と `spec/formal/` を除く）と `removed.csv`）が
   食い違うタグの組で非ゼロ（1）**——中身の違い・追加・削除・**前の版の `shared/`・`spec/` だけ**・
   **`requirements/`・`spec/` だけ**（#367）・**予算側だけの v1 の `removed.csv`**（#372）・
   **`removed.csv` の範囲に効く行（共有の Q&A・範囲の中のファイル・機能）だけ**の違い・
   **片側だけ `.` で始まる名前の rename**（読む側に新しいファイルが現れる）・**`spec/formal` と接頭辞だけ同じ別のファイル**（`spec/formalx.md`。#908）・
   **システム設計書の成果物の表（機能一覧・権限一覧）だけ**（#957）・**基盤要件の表（`shared/infra.csv`）だけ**（#950）。
2. **一致する組を通す**（陽性対照。比べる場所の外だけ違う組も一致——**`feasibility/`・`proposal/`・`spec/qa-dev.csv`
   だけ・`removed.csv` の内部の Q&A の行・理由・行の順序だけが違う組も**（`removed.csv` のファイルの行は範囲の外の対象でも比べる——
   `merge` が拒否する行なので。#372 の B）。**`.` で始まる名前だけの違いも**——途中の `.` で始まるディレクトリの中も含む）。
   **形式検査のモデル（`spec/formal/`。前の版のものも）だけ・`removed.csv` でそこのファイルを消した行だけが違う組も一致**（#908）。
   **レビュー会の記録（`reviews/<日付>/` の会で見せたモックの写し・会の記録）を足しても結果が変わらない**——足しただけの組は一致のまま、
   中身が違う組に足しても同じ 1 と同じ差分（記録のパスは出ない）（#1082）。
3. **「最新」を数で選ぶ**（`-10` > `-9`）・**命名に合わないタグ（旧い `v<n>/req-signoff-<k>`・`req-signoff-v<n>` を含む）を数えない**・
   指定したタグで照合する・**版を省けば作業中の版（番号の最大）**・`--version` で版を選ぶ・
   **素の `v1` タグがあっても（先でも後でも）承認のタグを作れて照合が 0 になる**（#270）。
   **その試料は、承認のタグを #260 の名前（`v1/req-signoff-1`）にするとタグの手順で作れない**（#309。
   試料が素の `v1` との名前の衝突を判別していることの確かめ——git の挙動はここで毎回当てる）。
4. **照合できない形を 0 にしない（2）**——タグが無い・片方だけ・指定したタグが無い／命名に合わない／**別の版のもの**・
   どちらかの時点に比べる場所が無い（**両方に無いときも**——`git diff` は差分なしを返す。**旧い構成のタグも**）・
   **タグの時点に `docs/v<n>/` が無い（前の版の `shared/` はある）**・
   タグがコミットを指さない・git でない・**作業ツリーの版が決まりに反する／1 つも無い（`--version` を渡しても）**・
   `--version` が版の番号でない。
5. **要求確定のタグの時点に暫定の回答（`暫定反映`）が残れば 3**（#325）——一致しなくても見る・予算のタグの時点は見ない・
   前の版の暫定も数える・**後の版で置き換えた／`removed.csv` で消した行は数えない**（その重ね方が `merge-versions.py`
   の `merge` と同じこと——作業ツリーを重ねて突き合わせる）・Q&A 表が決まりに反する／読めないなら 2・
   **`merge` が拒否する `removed.csv` の配置（同じ版で置きつつ消す・前の版までに無い行を消す・同じ行を 2 度消す）も 2**
   （#338。`merge` が実際に拒否することも突き合わせる）・**種類 `ファイル` の行で構造ファイルを消す・同じファイルを
   2 度消す・v1 に `removed.csv` を置くのも 2**（#348）・**画面の表をファイルとして消す・同じ画面を 2 度消すのも 2**（#1091）・**同じ部品（デザインの表）を 2 度消すのも 2**（#1617）・
   **拒否のメッセージにパスが 1 度だけ出る**（#351）・
   **要求確定側と予算側の `removed.csv` を入れ替えると、要求確定側だけが拒否する試料で捕まる**（#349。その試料と
   「removed.csv だけ違う」の作業ツリー＝予算側は `merge` が受け付ける）・**3 の案内が「要求確定と予算の合意の両方」を取り直させる**（#336。
   出力は試料と変異で、docstring の終了コード 3 の項は文字列で見る）。
5'. **想定外の例外（128KB 超のセルの `csv.Error`）も 2 で、トレースバックの 1 にしない**。`-OO`（docstring が無い）で
   引数なしに呼んでも想定外の例外にならない。**`removed.csv` が権限などで読めないとき「UTF-8 として読めない」と言わない**（#286）。
5''. **照合した後に、合意が要る関係者を報告する**（#1161）——タグの時点の関係者の表で `合意` に要求確定・予算を持つ関係者と、
   タグの注釈の `承認: ` の行を並べ、注釈に無い関係者・表で合意が要るとしていない名前・軽量のタグ・合意が決まっていない関係者・
   表が決まりに反する・片方の時点にだけ表がある、を出す。**前の版の表を遡って読み、後の版の `removed.csv` で消した表は無いと読む。**
   **照合の終了コードは変えない**。**関係者の表の無い試料（「一致」）では何も出さない**（前と同じ出力）。
6. **本体の定数が `references/signoff-tags.md` と一致する**（写しのずれ。承認の行の書き出しと区切りも）。
7. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。

**このテストは実環境を触らない。** 試料の git リポジトリはすべて一時ディレクトリに作り、
`HOME` と `GIT_CONFIG_GLOBAL` を差し替えて利用者の git 設定を読まない。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
**試料は 1 度だけ作り、変異は殺すはずの試料だけに当てる**（#350。本体は試料を読むだけなので使い回せ、
判定に使うのはその 1 つの結果だけなので、全試料を回すのと捕捉は同じ）。
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
SCRIPTS = PLUGIN / "scripts"
TARGET = "check-signoff.py"
REFERENCE = PLUGIN / "references" / "signoff-tags.md"

# Q&A 表は決まりどおりに書く——要求確定のタグの時点の表を読んで暫定の行を数えるので（#325）
QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
QA_1 = "Q-001,要求確定,割引は？,A: なし / B: 3%,A,理由,A（業務部が回答）,決定表 4 行目,反映済み,\n"
QA_2 = "Q-002,開発,上限は？,A: 拒否 / B: 切り詰める,A,理由,未回答,—,確認中,\n"
QA_A = QA_HEAD + QA_1
QA_B = QA_HEAD + QA_1 + QA_2
# 暫定の回答で反映した行（#325）
P_1 = "Q-001,要求確定,割引は？,A: なし / B: 3%,A,理由,A（推奨案を暫定で採用。業務部 2026-10-21 の指示）,決定表 4 行目,暫定反映,\n"
# `反映済み` で `回答` に「暫定で採用」と書いた行（#366 の実データの形）。暫定は状態だけで決まる——照合を止めない（#404）
W_1 = "Q-001,要求確定,割引は？,A: なし / B: 3%,A,理由,A（推奨案を暫定で採用。開発側の指示）,決定表 4 行目,反映済み,\n"
P_2 = "Q-002,開発,上限は？,A: 拒否 / B: 切り詰める,A,理由,A（推奨案を暫定で採用。業務部 2026-10-21 の指示）,spec/a.md,暫定反映,\n"

# 試料の作り方: 手順の列。("w", パス, 中身) 書く／("rm", パス) 消す／("c",) commit／("t", 名前) 軽量タグ／
# ("ta", 名前) 注釈つきタグ／("tm", 名前, 注釈) 注釈を書いたタグ／("tt", 名前) ツリーを指すタグ。None なら git でないディレクトリ
Steps = list[tuple[str, ...]] | None
SHARED = "docs/v1/shared/qa.csv"
SHARED2 = "docs/v2/shared/qa.csv"
REMOVED2 = "docs/v2/removed.csv"
# 行の単位で重ねる画面の表（#1091）
SCREENS1 = "docs/v1/requirements/screens/data/screens.csv"
SCREENS_CSV = "画面ID,画面名\nS-001,一覧\nS-002,詳細\n"
FORMAL1 = "docs/v1/spec/formal/order/Order.tla"
R1, B1 = "signoff/v1/req-1", "signoff/v1/budget-1"
# 関係者の表（#1161）
STAKE1 = "docs/v1/shared/stakeholders.csv"
STAKE_HEAD = "id,名前,役割,関心事,答える範囲,合意\n"
STAKE = (STAKE_HEAD + "P-001,業務部長,利用者・決裁者,受注の入力の手間,受注の業務ルール,要求確定・決裁\n"
         "P-002,経理部,予算責任者,開発費と運用費,なし,予算\n"
         "P-003,倉庫システムの担当,連携先,在庫の連携,IO-001,なし\n")
STAKE_BASE = [("w", SHARED, QA_A), ("w", STAKE1, STAKE), ("c",)]
R2, B2 = "signoff/v2/req-1", "signoff/v2/budget-1"

# (名前, 手順, 引数, 期待する終了コード, 出力に含まれるべき文字列)
CASES: list[tuple[str, Steps, list[str], int, str]] = [
    # ---- 合意が要る関係者（#1161）。照合の終了コードは変えない
    ("関係者: 注釈に無い関係者", STAKE_BASE + [("tm", R1, "要求確定\n承認: 総務部"), ("tm", B1, "承認: 経理部")],
     [], 0, f"{R1}（要求確定）。表 {STAKE1}: 合意が要る 業務部長\n    タグの注釈の承認: 総務部\n"
            "    注釈に無い（合意が要るのに承認の記録が無い）: 業務部長\n    表で要求確定の合意が要るとしていない名前: 総務部"),
    ("関係者: 予算の合意を読む", STAKE_BASE + [("tm", R1, "承認: 業務部長"), ("tm", B1, "予算の合意\n承認: 経理部")],
     [], 0, f"{B1}（予算）。表 {STAKE1}: 合意が要る 経理部\n    タグの注釈の承認: 経理部\n"),
    ("関係者: 軽量のタグ", STAKE_BASE + [("t", R1), ("tm", B1, "承認: 経理部")],
     [], 0, f"{R1}（要求確定）。表 {STAKE1}: 合意が要る 業務部長\n    タグに注釈が無い（軽量のタグ）"),
    ("関係者: 前の版の表を読む", STAKE_BASE + [("w", SHARED2, QA_A), ("c",), ("tm", R2, "承認: 業務部長"), ("tm", B2, "承認: 経理部")],
     [], 0, f"{R2}（要求確定）。表 {STAKE1}: 合意が要る 業務部長"),
    ("関係者: removed.csv で消した表は無い", STAKE_BASE + [("w", SHARED2, QA_A), ("w", REMOVED2, "種類,対象,理由\nファイル,shared/stakeholders.csv,不要\n"),
                                                     ("c",), ("tm", R2, "承認: 業務部長"), ("tm", B2, "承認: 経理部")],
     [], 0, f"一致する: {R2}"),
    ("関係者: 表が決まりに反する", [("w", SHARED, QA_A), ("w", STAKE1, STAKE.replace("P-002", "P-02")), ("c",), ("t", R1), ("t", B1)],
     [], 0, f"{R1}（要求確定）: {STAKE1} が決まりに反する・読めない——合意が要る関係者を報告していない"),
    ("関係者: 巨大なセルでも照合の結果を変えない", [("w", SHARED, QA_A), ("w", STAKE1, STAKE + "P-004," + "x" * 200_000 + ",利用者,a,b,なし\n"), ("c",), ("t", R1), ("t", B1)],
     [], 0, f"{R1}（要求確定）: {STAKE1} が決まりに反する・読めない"),
    ("関係者: UTF-8 でない注釈でも照合の結果を変えない", STAKE_BASE + [("tmb", R1, "要求確定\n承認: 業務部長".encode("cp932")), ("tm", B1, "承認: 経理部")],
     [], 0, f"一致する: {R1}"),
    ("関係者: 合意が決まっていない", [("w", SHARED, QA_A), ("w", STAKE1, STAKE.replace(",予算\n", ",未定\n")), ("c",), ("t", R1), ("t", B1)],
     [], 0, "    合意が決まっていない関係者: 経理部"),
    ("関係者: 片方の時点にだけ表がある", [("w", SHARED, QA_A), ("c",), ("t", R1), ("w", STAKE1, STAKE), ("c",), ("tm", B1, "承認: 経理部")],
     [], 1, f"  {R1}（要求確定）: その時点に関係者の表が無い\n  {B1}（予算）。表 {STAKE1}: 合意が要る 経理部"),
    ("一致", [("w", SHARED, QA_A), ("c",), ("t", R1),
              ("w", "docs/v1/feasibility/schedule.csv", "x\n"), ("c",), ("t", B1)],
     [], 0, f"一致する: {R1}"),
    ("同じコミットの 2 つのタグ", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1)],
     [], 0, "一致する"),
    ("中身が違う", [("w", SHARED, QA_A), ("c",), ("t", R1),
                  ("w", SHARED, QA_B), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/shared/qa.csv"),
    # レビュー会の記録（#1082）——版の外なので、足しても「一致」「中身が違う」と同じ結果
    ("レビュー会の記録だけ違う", [("w", SHARED, QA_A), ("c",), ("t", R1),
                           ("w", "reviews/2026-11-20/mock.html", "<!doctype html><title>モック</title>\n"),
                           ("w", "reviews/2026-11-20/notes.csv", "種類,No,対象,メモ,発言者\n指摘,,S-001,要る,業務部\n"),
                           ("c",), ("t", B1)],
     [], 0, f"一致する: {R1}"),
    ("中身が違い、レビュー会の記録も足した", [("w", SHARED, QA_A), ("c",), ("t", R1),
                                   ("w", SHARED, QA_B), ("w", "reviews/2026-11-20/mock.html", "<!doctype html>\n"), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/shared/qa.csv"),
    ("ファイルの追加", [("w", SHARED, QA_A), ("c",), ("t", R1),
                    ("w", "docs/v1/shared/nfr.csv", "a\n"), ("c",), ("t", B1)],
     [], 1, "A\tdocs/v1/shared/nfr.csv"),
    ("ファイルの削除", [("w", SHARED, QA_A), ("w", "docs/v1/shared/nfr.csv", "a\n"), ("c",), ("t", R1),
                    ("rm", "docs/v1/shared/nfr.csv"), ("c",), ("t", B1)],
     [], 1, "D\tdocs/v1/shared/nfr.csv"),
    # 文字列順なら -9 が最新になり、-9 の中身（QA_A）と budget（QA_B）が食い違う
    ("最新を数で選ぶ", [("w", SHARED, QA_A), ("c",), ("t", "signoff/v1/req-9"),
                     ("w", SHARED, QA_B), ("c",), ("t", "signoff/v1/req-10"), ("t", B1)],
     [], 0, "一致する: signoff/v1/req-10"),
    # 古い budget-1 は一致するが、最新の -2 は食い違う
    ("新しい予算のタグが違う", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1),
                         ("w", SHARED, QA_B), ("c",), ("t", "signoff/v1/budget-2")],
     [], 1, "signoff/v1/budget-2"),
    ("命名に合わないタグを数えない", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1),
                               ("w", SHARED, QA_B), ("c",), ("t", "signoff/v1/req-2-fix"), ("t", "signoff/v1/req-02"),
                               ("t", "req-signoff-v2"), ("t", "signoff/v01/req-3"),
                               # #260 の名前と、根の無い名前
                               ("t", "v1/req-signoff-2"), ("t", "v1/req-2")],
     [], 0, f"一致する: {R1}"),
    # #270: 素の `v1` タグとは ref の名前で衝突しない。版を根にした #260 の名前では、どちらの順でも
    # タグの手順で作れない——それを OLD_NAMES で当てる（#309）
    ("素の v1 タグが先にある", [("w", SHARED, QA_A), ("c",), ("t", "v1"), ("t", R1), ("t", B1)],
     [], 0, f"一致する: {R1}"),
    ("素の v1 タグを後から付ける", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1), ("t", "v1")],
     [], 0, f"一致する: {R1}"),
    ("指定したタグで照合", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1),
                       ("w", SHARED, QA_B), ("c",), ("t", "signoff/v1/req-2")],
     ["--req", R1], 0, f"一致する: {R1}"),
    ("注釈つきタグ", [("w", SHARED, QA_A), ("c",), ("ta", R1), ("ta", B1)],
     [], 0, "一致する"),
    ("サブディレクトリから", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1)],
     ["--repo", "docs"], 0, "一致する"),
    ("タグが無い", [("w", SHARED, QA_A), ("c",)], [], 2, "signoff/v1/req-<k> のタグが 1 つも無い"),
    ("予算のタグだけ無い", [("w", SHARED, QA_A), ("c",), ("t", R1)], [], 2,
     "signoff/v1/budget-<k> のタグが 1 つも無い"),
    ("指定したタグが無い", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1)],
     ["--req", "signoff/v1/req-5"], 2, "タグ signoff/v1/req-5 が無い"),
    ("指定が命名に合わない", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1)],
     ["--budget", R1], 2, "命名（signoff/v1/budget-<k>）に合わない"),
    # 作業中の版は v2。v1 のタグを渡しても組にしない
    ("指定が別の版", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R1), ("t", B1), ("t", R2), ("t", B2)],
     ["--req", R1, "--budget", B1], 2, "版 v2 の命名"),
    ("片方の時点に shared が無い", [("w", "README.md", "x\n"), ("c",), ("t", R1),
                               ("w", SHARED, QA_A), ("c",), ("t", B1)],
     [], 2, f"{R1} の時点に docs/v1/shared/ のファイルが 1 つも無い"),
    # 両方に無いと git diff は「差分なし」を返す——それを一致と読まない（作業ツリーには v1 を置く）
    ("両方に shared が無い", [("w", "README.md", "x\n"), ("c",), ("t", R1), ("t", B1), ("w", SHARED, QA_A)],
     [], 2, "ファイルが 1 つも無い"),
    # 版に分ける前の構成でタグを付け、あとで docs/v1/ へ移した——旧いタグの時点には比べる場所が無い
    ("旧い構成の時点のタグ", [("w", "docs/shared/qa.csv", QA_A), ("c",), ("t", R1), ("t", B1),
                         ("rm", "docs/shared/qa.csv"), ("w", SHARED, QA_A), ("c",)],
     [], 2, "ファイルが 1 つも無い"),
    ("タグがツリーを指す", [("w", SHARED, QA_A), ("c",), ("tt", R1), ("t", B1)],
     [], 2, "コミットを指していない"),
    ("git でない", None, [], 2, "作業ツリーでない"),
    # ---- 版
    ("作業中の版", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R1), ("t", B1), ("t", R2), ("t", B2)],
     [], 0, f"一致する: {R2}"),
    ("前の版の shared だけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                             ("w", SHARED, QA_B), ("c",), ("t", B2)],
     [], 1, "M\tdocs/v1/shared/qa.csv"),
    # 予算側は `merge` が受け付ける配置（v1 の Q-001 を v2 で消す。v2 は Q-001 を置かない——#349）
    ("removed.csv だけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_HEAD + QA_2), ("c",), ("t", R2),
                            ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-001,不要\n"), ("c",), ("t", B2)],
     [], 1, "docs/v2/removed.csv（比べる行が違う）"),
    # `merge` が拒否する配置は要求確定側だけ（予算側は受け付ける）——要求確定側の removed.csv で重ねていれば 2、
    # 予算側で重ねると拒否されず、範囲の違いで 1 になる（#349）
    ("要求確定側だけが拒否する配置", [("w", SHARED, QA_A), ("w", SHARED2, QA_HEAD + QA_2),
                                 ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-003,不要\n"), ("c",), ("t", R2),
                                 ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-001,不要\n"), ("c",), ("t", B2)],
     [], 2, "docs/v2/removed.csv:2: 前の版までに無いものを消そうとしている: Q&A Q-003"),
    ("removed.csv の shared のファイルの行が違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                         ("w", REMOVED2, "種類,対象,理由\nファイル,shared/nfr.csv,不要\n"), ("c",), ("t", B2)],
     [], 1, "docs/v2/removed.csv（比べる行が違う）"),
    # requirements/・spec/ のファイルと機能の削除は範囲の中——承認が見た中身から消すので（#375）
    ("removed.csv の requirements のファイルの行が違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                                 ("w", REMOVED2, "種類,対象,理由\nファイル,requirements/r.md,不要\n"),
                                                 ("c",), ("t", B2)],
     [], 1, "docs/v2/removed.csv（比べる行が違う）"),
    ("removed.csv の spec のファイルの行が違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                         ("w", REMOVED2, "種類,対象,理由\nファイル,spec/spec.json,不要\n"),
                                         ("c",), ("t", B2)],
     [], 1, "docs/v2/removed.csv（比べる行が違う）"),
    ("removed.csv の機能の行だけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                   ("w", REMOVED2, "種類,対象,理由\n機能,F-001,不要\n"), ("c",), ("t", B2)],
     [], 1, "docs/v2/removed.csv（比べる行が違う）"),
    # システム設計書の成果物の表（#957）は requirements/ に置くので、比べる範囲の中——表だけが違う組は一致しない
    ("成果物の表だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/requirements/features.csv", "id,名前,種類,関係\nF-001,注文の受付,API,\n"),
                         ("c",), ("t", R1),
                         ("w", "docs/v1/requirements/features.csv", "id,名前,種類,関係\nF-001,注文の受付,画面,\n"),
                         ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/requirements/features.csv"),
    ("権限一覧だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/requirements/roles.csv", "操作,管理者\n取り消し,可\n"),
                       ("c",), ("t", R1),
                       ("w", "docs/v1/requirements/roles.csv", "操作,管理者\n取り消し,不可\n"),
                       ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/requirements/roles.csv"),
    # 基盤要件の表（#950）は shared/ に置くので、比べる範囲の中——表だけが違う組は一致しない
    ("基盤要件の表だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/shared/infra.csv", "項目,決定,理由,費用への影響,水準,根拠,状態\n言語,Python,a,なし,,Q-001,決定\n"),
                         ("c",), ("t", R1),
                         ("w", "docs/v1/shared/infra.csv", "項目,決定,理由,費用への影響,水準,根拠,状態\n言語,Java,a,なし,,Q-001,決定\n"),
                         ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/shared/infra.csv"),
    # 範囲の外（feasibility/・proposal/・内部の Q&A 表）のファイルの行も比べる——merge が拒否する行が予算側だけにあるのを
    # 一致と言わない（#372 の B。#375 の 1 パス目で反証された）
    ("removed.csv の範囲の外のファイルの行も比べる", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                     ("w", REMOVED2, "種類,対象,理由\nファイル,feasibility/f.md,不要\n"
                                                     "ファイル,proposal/p.md,不要\n"),
                                     ("c",), ("t", B2)],
     [], 1, "docs/v2/removed.csv（比べる行が違う）"),
    # 前の版の内部の Q&A 表も外す（#375 の 1 パス目）
    ("前の版の内部の Q&A 表だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/spec/qa-dev.csv", QA_HEAD), ("w", SHARED2, QA_B),
                                  ("c",), ("t", R2),
                                  ("w", "docs/v1/spec/qa-dev.csv", QA_HEAD + "D-001,仕様レビュー,分けるか,A: 分ける / B: 分けない,B,費用,未回答,—,確認中,\n"),
                                  ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    # 内部の層の Q&A（spec/qa-dev.csv の D-）は共有の範囲の外——表を変えても、removed.csv で消しても一致のまま（#339）
    ("removed.csv の内部の Q&A の行だけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                         ("w", REMOVED2, "種類,対象,理由\nQ&A,D-001,共有へ移した（Q-003）\n"),
                                         ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    ("内部の Q&A 表だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/spec/qa-dev.csv", QA_HEAD), ("c",), ("t", R1),
                           ("w", "docs/v1/spec/qa-dev.csv", QA_HEAD + "D-001,仕様レビュー,分けるか,A: 分ける / B: 分けない,B,費用,未回答,—,確認中,\n"),
                           ("c",), ("t", B1)],
     [], 0, "一致する"),
    # 形式検査のモデル（spec/formal/）は仕様から書き起こした写し——保存し直しても照合は割れない（#908）
    ("形式検査のモデルだけ違う", [("w", SHARED, QA_A), ("w", FORMAL1, "---- MODULE Order ----\n===="), ("c",), ("t", R1),
                              ("w", FORMAL1, "---- MODULE Order ----\nVARIABLE x\n===="),
                              ("w", "docs/v1/spec/formal/order/README.md", "記録\n"), ("c",), ("t", B1)],
     [], 0, "v1〜v1 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    ("前の版の形式検査のモデルだけ違う", [("w", SHARED, QA_A), ("w", FORMAL1, "---- MODULE Order ----\n===="), ("w", SHARED2, QA_B),
                                    ("c",), ("t", R2), ("w", FORMAL1, "---- MODULE Order ----\nVARIABLE x\n===="),
                                    ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    ("removed.csv の形式検査のモデルの行だけ違う", [("w", SHARED, QA_A), ("w", FORMAL1, "---- MODULE Order ----\n===="),
                                             ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                             ("w", REMOVED2, "種類,対象,理由\nファイル,spec/formal/order/Order.tla,組み直した\n"),
                                             ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    # UI モック（#952）——requirements/mocks/ の HTML と React の部品も、2 つの承認が比べる中身に入る
    ("UI モックの HTML が違う", [("w", SHARED, QA_A), ("w", "docs/v1/requirements/mocks/order.html", "<p>a</p>\n"), ("c",), ("t", R1),
                              ("w", "docs/v1/requirements/mocks/order.html", "<p>b</p>\n"), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/requirements/mocks/order.html"),
    ("UI モックの React の部品が違う", [("w", SHARED, QA_A), ("w", "docs/v1/requirements/mocks/stock/index.html", "入口\n"),
                                   ("w", "docs/v1/requirements/mocks/stock/App.jsx", "a\n"), ("c",), ("t", R1),
                                   ("w", "docs/v1/requirements/mocks/stock/App.jsx", "b\n"), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/requirements/mocks/stock/App.jsx"),
    # 陽性対照: `spec/formal` という名前のファイル（ディレクトリでない）は仕様のファイルとして比べる（is_formal と同じ。#908 の CR6）
    ("spec/formal という名前のファイルは比べる", [("w", SHARED, QA_A), ("w", "docs/v1/spec/formal", "a\n"), ("c",), ("t", R1),
                                          ("w", "docs/v1/spec/formal", "b\n"), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/spec/formal"),
    # 陽性対照: 接頭辞だけ同じ別のファイル（spec/formalx.md）は仕様のファイルとして比べる
    ("spec/formal と接頭辞だけ同じファイルは比べる", [("w", SHARED, QA_A), ("w", "docs/v1/spec/formalx.md", "a\n"), ("c",), ("t", R1),
                                              ("w", "docs/v1/spec/formalx.md", "b\n"), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/spec/formalx.md"),
    # 理由の列は比べない（消したものが同じなら、見た共有の範囲は同じ）
    # 消す行は前の版に置く——同じ版で置きつつ消す配置は決まりに反する（versions.md。照合は 2）
    ("removed.csv の理由だけ違う", [("w", SHARED, QA_B),
                                 ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-001,不要\n"), ("c",), ("t", R2),
                                 ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-001,重複\n"), ("c",), ("t", B2)],
     [], 0, "一致する"),
    # v1 の shared/ はあるが、タグの時点に v2 はまだ無い——「v1〜v2 が一致」とは言わない
    ("タグの時点に作業中の版が無い", [("w", SHARED, QA_A), ("c",), ("t", R2), ("t", B2),
                                ("w", "docs/v2/spec/s.md", "x\n"), ("c",)],
     [], 2, f"{R2} の時点に docs/v2/ のファイルが 1 つも無い"),
    # 重ね合わせ（merge-versions.py）は `.` で始まる名前を読まない——承認が見た範囲に入らない
    ("shared の . で始まるファイルだけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                       ("w", "docs/v1/shared/.DS_Store", "x\n"), ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    ("タグの時点の作業中の版が . で始まるファイルだけ", [("w", SHARED, QA_A), ("w", "docs/v2/.gitkeep", ""), ("c",),
                                                ("t", R2), ("t", B2), ("w", "docs/v2/spec/s.md", "x\n"), ("c",)],
     [], 2, f"{R2} の時点に docs/v2/ のファイルが 1 つも無い"),
    # 片側だけ `.` で始まる rename は、読む側に新しいファイルが現れる——違いに数える。
    # 期待に R100 を入れるのは、rename として出ていることの確かめ（D と A に分かれると、A だけで 1 になり判別しない）
    ("片側だけ . で始まる名前の rename", [("w", SHARED, QA_A), ("w", "docs/v1/shared/.x", QA_B), ("c",), ("t", R1),
                                     ("rm", "docs/v1/shared/.x"), ("w", "docs/v1/shared/vis.md", QA_B), ("c",), ("t", B1)],
     [], 1, "R100\tdocs/v1/shared/.x\tdocs/v1/shared/vis.md"),
    # 最後の要素だけでなく、途中の `.` で始まるディレクトリの中も重ね合わせは読まない
    ("shared の . で始まるディレクトリの中だけ違う", [("w", SHARED, QA_A), ("c",), ("t", R1),
                                             ("w", "docs/v1/shared/.cache/x", "x\n"), ("c",), ("t", B1)],
     [], 0, f"一致する: {R1}"),
    # 行の順序だけ違う removed.csv は、同じものを消している
    ("removed.csv の行の順序だけ違う", [("w", SHARED, QA_B),
                                    ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-001,不要\nQ&A,Q-002,不要\n"), ("c",), ("t", R2),
                                    ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-002,不要\nQ&A,Q-001,不要\n"), ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    # 決まりに反する removed.csv（見出しの順が違う）を、無い removed.csv と同じに読まない
    ("removed.csv が決まりに反する", [("w", SHARED, QA_A), ("w", SHARED2, QA_B),
                                   ("w", REMOVED2, "対象,種類,理由\nQ-001,Q&A,x\n"), ("c",), ("t", R2),
                                   ("rm", REMOVED2), ("c",), ("t", B2)],
     [], 2, "removed.csv が決まりに反する（references/versions.md）: docs/v2/removed.csv:1: 見出し行が決まりと違う"),
    # 見積りの根拠（requirements/・spec/）が 2 つのタグの間で変われば、予算の合意は承認と別の中身を見ている（#367）
    ("requirements だけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                            ("w", "docs/v2/requirements/a.md", "x\n"), ("c",), ("t", B2)],
     [], 1, "A\tdocs/v2/requirements/a.md"),
    ("spec だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/spec/s.md", "x\n"), ("c",), ("t", R1),
                    ("w", "docs/v1/spec/s.md", "y\n"), ("c",), ("t", B1)],
     [], 1, "M\tdocs/v1/spec/s.md"),
    ("前の版の requirements だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/requirements/r.md", "x\n"), ("w", SHARED2, QA_B),
                                    ("c",), ("t", R2), ("w", "docs/v1/requirements/r.md", "y\n"), ("c",), ("t", B2)],
     [], 1, "M\tdocs/v1/requirements/r.md"),
    ("前の版の spec だけ違う", [("w", SHARED, QA_A), ("w", "docs/v1/spec/s.md", "x\n"), ("w", SHARED2, QA_B), ("c",),
                            ("t", R2), ("w", "docs/v1/spec/s.md", "y\n"), ("c",), ("t", B2)],
     [], 1, "M\tdocs/v1/spec/s.md"),
    # v1 には removed.csv を置かない（merge が拒否する）——予算側にだけあっても一致と言わない（#372）
    ("v1 の removed.csv が予算側だけ", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                                   ("w", "docs/v1/removed.csv", "種類,対象,理由\n"), ("c",), ("t", B2)],
     [], 1, "A\tdocs/v1/removed.csv"),
    # 範囲の外（予算の合意と決裁の側が書くもの）だけ違うなら一致
    ("範囲の外だけ違う", [("w", SHARED, QA_A), ("w", SHARED2, QA_B), ("c",), ("t", R2),
                       ("w", "docs/v2/feasibility/estimate.md", "x\n"), ("w", "docs/v1/proposal/p.md", "x\n"),
                       ("c",), ("t", B2)],
     [], 0, "v1〜v2 の shared/・requirements/・spec/（spec/qa-dev.csv・spec/formal/ を除く）と removed.csv は同じ"),
    # 作業中の版は v2 だがタグは v1 にしかない。v1 の範囲に v2 は入らない
    ("版を指定", [("w", SHARED, QA_A), ("c",), ("t", R1), ("w", SHARED2, QA_A), ("c",), ("t", B1)],
     ["--version", "1"], 0, f"一致する: {R1}"),
    # 版を渡しても作業ツリーの版の並びは見る（渡したかどうかで判定が変わらない）
    ("版を指定しても作業ツリーの版を見る", [("w", SHARED, QA_A), ("w", "docs/v03/shared/qa.csv", QA_A), ("c",),
                                     ("t", R1), ("t", B1)],
     ["--version", "1"], 2, "版が決まりに反する"),
    ("版を省くと作業中の版のタグを探す", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1), ("w", SHARED2, QA_A), ("c",)],
     [], 2, "signoff/v2/req-<k> のタグが 1 つも無い"),
    ("作業ツリーの版が決まりに反する", [("w", "docs/v02/shared/qa.csv", QA_A), ("c",), ("t", R1), ("t", B1)],
     [], 2, "版が決まりに反する"),
    ("作業ツリーに版が無い", [("w", "README.md", "x\n"), ("c",), ("t", R1), ("t", B1)],
     [], 2, "版（v1 など）が 1 つも無い"),
    ("--version が番号でない", [("w", SHARED, QA_A), ("c",), ("t", R1), ("t", B1)],
     ["--version", "01"], 2, "版の番号"),
    # ---- 暫定の回答（#325）
    ("暫定の行が残る", [("w", SHARED, QA_HEAD + P_1 + QA_2), ("c",), ("t", R1), ("t", B1)],
     [], 3, "暫定の回答（暫定反映）が 1 件残る"),
    ("文言だけ暫定の反映済みは照合を止めない", [("w", SHARED, QA_HEAD + W_1 + QA_2), ("c",), ("t", R1), ("t", B1)],
     [], 0, f"一致する: {R1}"),
    # 確かめると shared/qa.csv が変わり、今の予算の合意とも一致しなくなる——要求確定だけを取り直させない（#336）
    ("暫定の行が残ると両方を取り直す", [("w", SHARED, QA_HEAD + P_1 + QA_2), ("c",), ("t", R1), ("t", B1)],
     [], 3, "要求確定と予算の合意の両方のサインオフを取り直す"),
    # 一致しなくても暫定を見る（両方を出す）
    ("暫定の行が残り、一致もしない", [("w", SHARED, QA_HEAD + P_1), ("c",), ("t", R1),
                                ("w", SHARED, QA_HEAD + QA_1), ("c",), ("t", B1)],
     [], 3, "一致しない"),
    # 予算のタグの時点は見ない——暫定を数えるのは要求確定の側（予算の側だけにあれば、範囲の食い違いとして 1）
    ("予算のタグの時点の暫定は見ない", [("w", SHARED, QA_A), ("c",), ("t", R1),
                                 ("w", SHARED, QA_HEAD + P_1), ("c",), ("t", B1)],
     [], 1, "一致しない"),
    ("前の版の暫定が残る", [("w", SHARED, QA_HEAD + P_1), ("w", SHARED2, QA_HEAD + QA_2), ("c",), ("t", R2), ("t", B2)],
     [], 3, "Q-001: A（推奨案を暫定で採用"),
    # 後の版で同じ No を反映済みに置き換えた——重ねた結果には暫定が無い
    ("後の版で反映済みにした暫定は数えない", [("w", SHARED, QA_HEAD + P_1), ("w", SHARED2, QA_HEAD + QA_1), ("c",),
                                       ("t", R2), ("t", B2)],
     [], 0, f"一致する: {R2}"),
    ("removed.csv で消した暫定は数えない", [("w", SHARED, QA_HEAD + QA_1 + P_2),
                                     ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-002,不要\n"), ("c",), ("t", R2), ("t", B2)],
     [], 0, f"一致する: {R2}"),
    # 同じ版で置きつつ消す配置は `merge` が拒否する——黙って消すと、置いた暫定の行を数え落として 0 になる
    ("同じ版で置いて消した暫定", [("w", SHARED, QA_HEAD + QA_1), ("w", SHARED2, QA_HEAD + P_2),
                                ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-002,不要\n"), ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:2: 同じ版で置きつつ消している: Q-002"),
    # `merge` が拒否する兄弟の配置（#338）——黙って通すと、`merge` が拒否する中身を 0 か 3 で照合したことになる。
    # 直す前は、前者は暫定の Q-001 を数えて 3、後者は 2 度消して 0 だった
    ("前の版までに無い行を消す", [("w", SHARED, QA_HEAD + P_1), ("w", SHARED2, QA_HEAD + QA_2),
                               ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-003,不要\n"), ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:2: 前の版までに無いものを消そうとしている: Q&A Q-003"),
    ("同じ行を 2 度消す", [("w", SHARED, QA_HEAD + QA_1 + P_2),
                         ("w", REMOVED2, "種類,対象,理由\nQ&A,Q-002,不要\nQ&A,Q-002,重複\n"), ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:3: 2 行目と同じ対象を 2 度消す: Q-002"),
    # 内部の層の Q&A（`D-`）を消す行は重ねに渡さない——共有の表だけを重ねるので、渡すと「前の版までに無い」で 2 になる
    # （#339 と #340 を重ねて生じた形。`merge` は内部の表も見て受け入れる）
    ("内部の Q&A を消しても暫定を数える", [("w", SHARED, QA_HEAD + P_1),
                                    ("w", "docs/v1/spec/qa-dev.csv",
                                     QA_HEAD + "D-001,仕様レビュー,分けるか,A: 分ける / B: 分けない,B,費用,未回答,—,確認中,\n"),
                                    ("w", SHARED2, QA_HEAD + QA_2),
                                    ("w", REMOVED2, "種類,対象,理由\nQ&A,D-001,共有へ移した（Q-002）\n"),
                                    ("c",), ("t", R2), ("t", B2)],
     [], 3, "Q-001: A（推奨案を暫定で採用"),
    # 種類 `ファイル` の行のうち、版のファイルの一覧を作らずに判定できる形と、v1 の removed.csv（#348）。
    # 直す前は、どれも暫定の Q-001 を数えて 3 だった
    ("構造ファイルをファイルとして消す", [("w", SHARED, QA_HEAD + P_1), ("w", SHARED2, QA_HEAD + QA_2),
                                   ("w", REMOVED2, "種類,対象,理由\nファイル,shared/qa.csv,不要\n"),
                                   ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:2: shared/qa.csv はファイルとしては消せない"),
    ("同じファイルを 2 度消す", [("w", SHARED, QA_HEAD + P_1), ("w", "docs/v1/shared/nfr.csv", "a\n"),
                             ("w", SHARED2, QA_HEAD + QA_2),
                             ("w", REMOVED2, "種類,対象,理由\nファイル,shared/nfr.csv,不要\nファイル,shared/nfr.csv,重複\n"),
                             ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:3: 2 行目と同じ対象を 2 度消す: shared/nfr.csv"),
    # 行の単位で重ねる画面の表（#1091）——表をファイルとして消す・同じ画面を 2 度消すも 2（見なければ暫定の Q-001 を数えて 3 になる。
    # 2 度消すは `screens = []` の変異で見る）。陽性対照: 正しい画面・項目の行（前の版に在るものを 1 度だけ消す）は拒否しない
    ("画面の表をファイルとして消す", [("w", SHARED, QA_HEAD + P_1), ("w", SCREENS1, SCREENS_CSV), ("w", SHARED2, QA_HEAD + QA_2),
                                 ("w", REMOVED2, "種類,対象,理由\nファイル,requirements/screens/data/screens.csv,不要\n"),
                                 ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:2: requirements/screens/data/screens.csv はファイルとしては消せない"),
    ("同じ画面を 2 度消す", [("w", SHARED, QA_HEAD + P_1), ("w", SCREENS1, SCREENS_CSV), ("w", SHARED2, QA_HEAD + QA_2),
                          ("w", REMOVED2, "種類,対象,理由\n画面,S-001,不要\n画面,S-001,重複\n"), ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:3: 2 行目と同じ対象を 2 度消す: S-001"),
    # デザインの表（#1617）——同じ部品を 2 度消すも 2。陽性対照: 正しい部品・部品の仕様の行（前の版に在るものを 1 度だけ消す）は拒否しない
    ("同じ部品を 2 度消す", [("w", SHARED, QA_HEAD + P_1), ("w", "docs/v1/requirements/design/data/components.csv", "部品ID,名前\nCMP-001,Button\n"),
                          ("w", SHARED2, QA_HEAD + QA_2),
                          ("w", REMOVED2, "種類,対象,理由\n部品,CMP-001,不要\n部品,CMP-001,重複\n"), ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v2/removed.csv:3: 2 行目と同じ対象を 2 度消す: CMP-001"),
    ("要求確定の時点に正しい部品の行がある", [("w", SHARED, QA_HEAD + P_1),
                                       ("w", "docs/v1/requirements/design/data/components.csv", "部品ID,名前\nCMP-001,Button\n"),
                                       ("w", "docs/v1/requirements/design/data/component-specs.csv", "番号,部品ID\nCS-009,CMP-002\n"),
                                       ("w", SHARED2, QA_HEAD + QA_2),
                                       ("w", REMOVED2, "種類,対象,理由\n部品,CMP-001,不要\n部品の仕様,CS-009,不要\n"),
                                       ("c",), ("t", R2), ("t", B2)],
     [], 3, "Q-001: A（推奨案を暫定で採用"),
    ("要求確定の時点に正しい画面の行がある", [("w", SHARED, QA_HEAD + P_1), ("w", SCREENS1, SCREENS_CSV),
                                       ("w", SHARED2, QA_HEAD + QA_2),
                                       ("w", REMOVED2, "種類,対象,理由\n画面,S-001,不要\n項目,I-009,不要\n"),
                                       ("w", "docs/v1/requirements/screens/data/screen-items.csv", "番号,画面ID\nI-009,S-002\n"),
                                       ("c",), ("t", R2), ("t", B2)],
     [], 3, "Q-001: A（推奨案を暫定で採用"),
    ("v1 に removed.csv を置く", [("w", SHARED, QA_HEAD + P_1), ("w", "docs/v1/removed.csv", "種類,対象,理由\n"),
                                ("c",), ("t", R1), ("t", B1)],
     [], 2, "docs/v1/removed.csv: v1 には置かない（消すものが無い）"),
    # v1 の removed.csv は後の版のタグの時点でも拒否する——`merge` はどの版まで重ねても v1 を見る
    ("v2 のタグの時点に v1 の removed.csv がある", [("w", SHARED, QA_HEAD + P_1), ("w", "docs/v1/removed.csv", "種類,対象,理由\n"),
                                              ("w", SHARED2, QA_HEAD + QA_2), ("c",), ("t", R2), ("t", B2)],
     [], 2, "docs/v1/removed.csv: v1 には置かない（消すものが無い）"),
    # 陽性対照: 要求確定の時点の正しい種類 `ファイル` の行（前の版に在るファイルを 1 度だけ消す）は拒否しない——
    # 暫定の Q-001 を数えて 3。ファイルの行を在るとしない・置いたとする変異はここで 2 になる
    ("要求確定の時点に正しいファイルの行がある", [("w", SHARED, QA_HEAD + P_1), ("w", "docs/v1/shared/nfr.csv", "a\n"),
                                           ("w", "docs/v1/requirements/r.md", "a\n"), ("w", SHARED2, QA_HEAD + QA_2),
                                           ("w", REMOVED2, "種類,対象,理由\nファイル,shared/nfr.csv,不要\n"
                                                           "ファイル,requirements/r.md,不要\n"),
                                           ("c",), ("t", R2), ("t", B2)],
     [], 3, "Q-001: A（推奨案を暫定で採用"),
    ("要求確定の時点の Q&A 表が決まりに反する", [("w", SHARED, "No,起票元\nQ-001,要求確定\n"), ("c",), ("t", R1), ("t", B1)],
     [], 2, "docs/v1/shared/qa.csv が決まりに反する（references/qa-csv.md）"),
    ("要求確定の時点の Q&A 表が空", [("w", SHARED, ""), ("c",), ("t", R1), ("t", B1)],
     [], 2, "docs/v1/shared/qa.csv を読めない"),
    # 想定外の例外（128KB 超のセルの csv.Error）も 2 で、トレースバックの 1 にしない（#286）
    ("要求確定の時点の Q&A 表に巨大なセル", [("w", SHARED, QA_HEAD + QA_2.replace("上限は？", "x" * 200_000)), ("c",),
                                       ("t", R1), ("t", B1)],
     [], 2, "想定外の例外で止まった（Error: field larger"),
]

# 暫定の行の重ね方は `references/versions.md` の「重ねるもの」の写し——本体は Q&A の行だけを自前で重ねる。
# 作業ツリー（タグの時点と同じ中身）を `merge-versions.py` の `merge` で重ねた結果と、暫定の行が一致すること
OVERLAY_CASES = ["前の版の暫定が残る", "後の版で反映済みにした暫定は数えない", "removed.csv で消した暫定は数えない",
                 "内部の Q&A を消しても暫定を数える"]

# 照合が 2 にする `removed.csv` の配置は、`merge` も拒否する——試料が `merge` の拒否を表していることの確かめ
# （期待の文字列のうち、`removed.csv` の位置より後ろが `merge` の問題の行にも現れること）
REFUSED_CASES = ["同じ版で置いて消した暫定", "前の版までに無い行を消す", "同じ行を 2 度消す",
                 "構造ファイルをファイルとして消す", "同じファイルを 2 度消す", "v1 に removed.csv を置く",
                 "画面の表をファイルとして消す", "同じ画面を 2 度消す", "同じ部品を 2 度消す",
                 "v2 のタグの時点に v1 の removed.csv がある"]

# 作業ツリー（予算側と同じ中身）を `merge` が受け付ける——変異の捕捉が、拒否される配置に寄りかからない（#349）
ACCEPTED_CASES = ["removed.csv だけ違う", "要求確定側だけが拒否する配置", "要求確定の時点に正しいファイルの行がある",
                  "要求確定の時点に正しい画面の行がある", "要求確定の時点に正しい部品の行がある"]

# `removed.csv` の拒否のメッセージに、そのパスがちょうど 1 度出る（#351）。as_expected で見る
ONCE = {name: path for path, names in (
    ("docs/v2/removed.csv", ["removed.csv が決まりに反する", "同じ版で置いて消した暫定", "前の版までに無い行を消す",
                             "同じ行を 2 度消す", "構造ファイルをファイルとして消す", "同じファイルを 2 度消す",
                             "要求確定側だけが拒否する配置", "画面の表をファイルとして消す", "同じ画面を 2 度消す", "同じ部品を 2 度消す"]),
    ("docs/v1/removed.csv", ["v1 に removed.csv を置く", "v2 のタグの時点に v1 の removed.csv がある"])) for name in names}

# 直す前の `provisional_rows` は `removed.csv` の行を `pop(target, None)` で黙って消していた（#338）
CHECK_REMOVED = (
    "            versions.check_removed(path, sorted(rows + files + screens),\n"
    "                                   {REMOVED_QA: placed, REMOVED_FILE: set(), **{kind: set() for kind in versions.ROW_KINDS}},\n"
    "                                   {REMOVED_QA: set(whole), REMOVED_FILE: {target for _, _, target in files},\n"
    "                                    **{kind: {target for _, k, target in screens if k == kind} for kind in versions.ROW_KINDS}},\n"
    "                                   problems)\n"
    "            if problems:\n"
    "                raise Unjudged(refused(tag, problems))\n"
    "            for _, _, target in rows:\n"
    "                whole.pop(target)\n")
UNCHECKED_REMOVED = (
    "            for _, _, target in rows:\n"
    "                whole.pop(target, None)\n")

# (名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, str]] = [
    # ---- 合意が要る関係者（#1161）
    ("合意を報告しない", "    if info:\n        lines = lines + agreement_report(args.repo, info)", "    if False:\n        lines = lines", "関係者: 注釈に無い関係者"),
    ("表が無くても報告の見出しを出す", "    if not reported:\n        return []", "    if False:\n        return []", "一致"),
    ("要求確定と予算を取り違える", 'AGREEMENT = {"req": "要求確定", "budget": "予算"}', 'AGREEMENT = {"req": "予算", "budget": "要求確定"}',
     "関係者: 予算の合意を読む"),
    ("注釈に無い関係者を出さない", "        if missing:", "        if False:", "関係者: 注釈に無い関係者"),
    ("表に無い名前を出さない", "        if extra:", "        if False:", "関係者: 注釈に無い関係者"),
    ("軽量のタグを見分けない", '    if kind.stdout.strip() != "tag":\n        return None', "    if False:\n        return None", "関係者: 軽量のタグ"),
    ("承認の行を読まない", "        if line.startswith(APPROVAL):", "        if False:", "関係者: 予算の合意を読む"),
    ("removed.csv で消した表を読む", "            if any(kind == REMOVED_FILE and target == design.STAKEHOLDERS for _, kind, target in rows):",
     "            if False:", "関係者: removed.csv で消した表は無い"),
    ("前の版を遡らない", "    for number in range(version, 0, -1):", "    for number in (version,):", "関係者: 前の版の表を読む"),
    ("決まりに反する表を報告しないと言わない", "            if table is None:", "            if table is None and False:", "関係者: 表が決まりに反する"),
    ("表を読む例外を照合の結果に寄せる", "                except Exception:  # 128KB", "                except ValueError:  # 128KB", "関係者: 巨大なセルでも照合の結果を変えない"),
    ("注釈を UTF-8 として厳しく読む", '    for line in body.stdout.decode("utf-8", errors="replace").splitlines():',
     '    for line in body.stdout.decode("utf-8").splitlines():', "関係者: UTF-8 でない注釈でも照合の結果を変えない"),
    ("合意が決まっていない関係者を出さない", "        if unknown:", "        if False:", "関係者: 合意が決まっていない"),
    ("片方の時点の表が無いことを出さない", '                body.append(f"{head}: その時点に関係者の表が無い")', "                pass",
     "関係者: 片方の時点にだけ表がある"),
    # 陽性対照（#1082）——比べる場所に正本の根のレビュー会の記録を足すと、記録だけ違う組が 1 になる
    ("レビュー会の記録も比べる", '    paths.append(f"{DOCS}/v1/{REMOVED}")\n',
     '    paths.append(f"{DOCS}/v1/{REMOVED}")\n    paths.append(":(top)reviews")\n', "レビュー会の記録だけ違う"),
    ("想定外の例外を 2 に寄せない", "    except Exception as e:  # 想定外の例外も「判定していない」（2）",
     "    except ImportError as e:  # 想定外の例外も「判定していない」（2）", "要求確定の時点の Q&A 表に巨大なセル"),
    ("最新を文字列で選ぶ", "numbered = [(int(m.group(1)), name)", "numbered = [(m.group(1), name)", "最新を数で選ぶ"),
    ("命名を前方一致で見る", "if (m := pattern.fullmatch(name))", "if (m := pattern.match(name))",
     "命名に合わないタグを数えない"),
    ("先頭の 0 を許す", 'NUMBER = r"([1-9][0-9]*)"', 'NUMBER = r"([0-9]+)"', "命名に合わないタグを数えない"),
    ("最古を選ぶ", "return max(numbered)[1]", "return min(numbered)[1]", "新しい予算のタグが違う"),
    ("shared が空でも照合する", "    if not files:\n        raise Unjudged", "    if False:\n        raise Unjudged",
     "両方に shared が無い"),
    ("根で走らせない", "        repo = Path(top.stdout.strip())\n", "", "サブディレクトリから"),
    ("差分を見ない", "    if changed:", "    if False:", "中身が違う"),
    ("比べる場所を絞らない", 'info["budget_commit"], "--", *compare_scope(version))', 'info["budget_commit"])', "一致"),
    ("前の版を範囲に含めない", "for i in range(1, version + 1) for d in SCOPE_DIRS]",
     "for i in range(version, version + 1) for d in SCOPE_DIRS]", "前の版の shared だけ違う"),
    ("前の版の spec を範囲に含めない", "for i in range(1, version + 1) for d in SCOPE_DIRS]",
     "for i in range(1, version + 1) for d in SCOPE_DIRS if d == SHARED or i == version]", "前の版の spec だけ違う"),
    ("前の版の requirements を範囲に入れない", "for i in range(1, version + 1) for d in SCOPE_DIRS]",
     "for i in range(1, version + 1) for d in SCOPE_DIRS if d != \"requirements/\" or i == version]",
     "前の版の requirements だけ違う"),
    ("requirements を範囲に入れない", 'SCOPE_DIRS = (SHARED, "requirements/", "spec/")', 'SCOPE_DIRS = (SHARED, "spec/")',
     "requirements だけ違う"),
    ("spec を範囲に入れない", 'SCOPE_DIRS = (SHARED, "requirements/", "spec/")', 'SCOPE_DIRS = (SHARED, "requirements/")',
     "spec だけ違う"),
    ("内部の Q&A 表を除かない", '    return paths + [f":(exclude){DOCS}/v{i}/{INTERNAL_QA}" for i in range(1, version + 1)]',
     "    return paths", "内部の Q&A 表だけ違う"),
    ("形式検査のモデルを除かない", '    paths += [f":(exclude){DOCS}/v{i}/{versions.FORMAL_DIR}" for i in range(1, version + 1)]\n', "",
     "形式検査のモデルだけ違う"),
    ("前の版の形式検査のモデルを除かない", '    paths += [f":(exclude){DOCS}/v{i}/{versions.FORMAL_DIR}" for i in range(1, version + 1)]',
     '    paths += [f":(exclude){DOCS}/v{version}/{versions.FORMAL_DIR}"]', "前の版の形式検査のモデルだけ違う"),
    ("接頭辞で除く", '{DOCS}/v{i}/{versions.FORMAL_DIR}" for i', '{DOCS}/v{i}/{versions.FORMAL_DIR.rstrip(\'/\')}*" for i',
     "spec/formal と接頭辞だけ同じファイルは比べる"),
    # 末尾の `/` を外すと、`spec/formal` という名前のファイルも外れる（`is_formal` と食い違う。#908 の 1 パス目の CR6）
    ("ディレクトリでない formal も除く", '{DOCS}/v{i}/{versions.FORMAL_DIR}" for i', '{DOCS}/v{i}/{versions.FORMAL_DIR.rstrip(\'/\')}" for i',
     "spec/formal という名前のファイルは比べる"),
    ("形式検査のモデルを消した行も比べる", "        if kind == REMOVED_FILE and versions.is_formal(target):\n            continue\n", "",
     "removed.csv の形式検査のモデルの行だけ違う"),
    ("v1 の removed.csv を比べない", '    paths.append(f"{DOCS}/v1/{REMOVED}")\n', "", "v1 の removed.csv が予算側だけ"),
    ("removed.csv を比べない", "if removed_scope_rows(at_req) != removed_scope_rows(at_budget):", "if False:",
     "removed.csv だけ違う"),
    ("内部の Q&A を消した行も比べる", "if not (kind == REMOVED_QA and qa.is_internal_number(target)):", "if True:",
     "removed.csv の内部の Q&A の行だけ違う"),
    # 層の判定（`check-qa-csv.py` の `is_internal_number`）を入れ替える（#353）
    ("比べる行の層を入れ替える", "if not (kind == REMOVED_QA and qa.is_internal_number(target)):",
     "if not (kind == REMOVED_QA and not qa.is_internal_number(target)):", "removed.csv の内部の Q&A の行だけ違う"),
    ("範囲の外のファイルの行を比べない", "if not (kind == REMOVED_QA and qa.is_internal_number(target)):",
     "if not (kind == REMOVED_QA and qa.is_internal_number(target)) and (kind != REMOVED_FILE or target.startswith(SCOPE_DIRS)):",
     "removed.csv の範囲の外のファイルの行も比べる"),
    ("機能の行を比べない", "if not (kind == REMOVED_QA and qa.is_internal_number(target)):",
     "if not (kind == REMOVED_QA and qa.is_internal_number(target)) and kind != versions.KIND_FEATURE:",
     "removed.csv の機能の行だけ違う"),
    ("前の版の内部の Q&A 表を除かない", '    return paths + [f":(exclude){DOCS}/v{i}/{INTERNAL_QA}" for i in range(1, version + 1)]',
     '    return paths + [f":(exclude){DOCS}/v{version}/{INTERNAL_QA}"]', "前の版の内部の Q&A 表だけ違う"),
    ("removed.csv の決まりを見ない", "    if problems:\n        raise Unjudged(refused(tag, problems))\n    return parsed",
     "    if False:\n        raise Unjudged(refused(tag, problems))\n    return parsed", "removed.csv が決まりに反する"),
    # #351 の前の形（前置きにもパスを書く）に戻す
    ("拒否の前置きにパスを書く", 'return (f"{tag} の時点の {REMOVED} が決まりに反する',
     'return (f"{tag} の docs/v2/removed.csv が決まりに反する', "同じ行を 2 度消す"),
    ("拒否の前置きにパスを書く（v1）", 'raise Unjudged(refused(tag, [f"{path}: {versions.V1_REMOVED}"]))',
     'raise Unjudged(f"{tag} の {path} が決まりに反する: " + f"{path}: {versions.V1_REMOVED}")',
     "v1 に removed.csv を置く"),
    ("`.` で始まるファイルで版があると言う", "if line and not hidden(line)]", "if line]",
     "タグの時点の作業中の版が . で始まるファイルだけ"),
    ("`.` で始まるファイルの違いも数える",
     'if line and not all(hidden(path) for path in line.split("\\t")[1:])]', "if line]",
     "shared の . で始まるファイルだけ違う"),
    ("片側だけ `.` で始まる rename を数えない",
     'if line and not all(hidden(path) for path in line.split("\\t")[1:])]',
     'if line and not any(hidden(path) for path in line.split("\\t")[1:])]', "片側だけ . で始まる名前の rename"),
    ("`.` で始まるかを最後の要素だけで見る", 'return any(part.startswith(".") for part in path.split("/"))',
     'return path.split("/")[-1].startswith(".")', "shared の . で始まるディレクトリの中だけ違う"),
    ("removed.csv の行を並べ替えない", "    return sorted(rows)", "    return rows", "removed.csv の行の順序だけ違う"),
    ("タグの時点に版 n があるかを見ない",
     'shared_files(repo, info[f"{key}_commit"], chosen[key], [f"{DOCS}/v{version}/"])', "pass",
     "タグの時点に作業中の版が無い"),
    ("版を渡すと作業ツリーの版を見ない",
     "        working = working_version(repo)\n        if version is None:\n            version = working\n",
     "        if version is None:\n            version = working_version(repo)\n",
     "版を指定しても作業ツリーの版を見る"),
    ("指定の命名を見ない", "if not tag_pattern(prefix, version).fullmatch(given):", "if False:", "指定が命名に合わない"),
    ("タグの版を見ない", 'rf"{re.escape(TAG_ROOT)}/v{version}/', 'rf"{re.escape(TAG_ROOT)}/v[0-9]+/',
     "指定が別の版"),
    ("タグの根を見ない", 'rf"{re.escape(TAG_ROOT)}/v{version}/', 'rf"(?:{re.escape(TAG_ROOT)}/)?v{version}/',
     "命名に合わないタグを数えない"),
    # 殺すのは試料の `v1/req-signoff-2` だけ（#309。その 1 つを消すと生き残ることを手で当てた）
    ("#260 の名前も数える", 'rf"{re.escape(TAG_ROOT)}/v{version}/{re.escape(prefix)}-{NUMBER}"',
     'rf"(?:{re.escape(TAG_ROOT)}/v{version}/{re.escape(prefix)}|v{version}/{re.escape(prefix)}-{re.escape(TAG_ROOT)})-{NUMBER}"',
     "命名に合わないタグを数えない"),
    ("作業中の版を最小にする", "return found[-1][0]", "return found[0][0]", "作業中の版"),
    ("--version を渡さない", "resolve(args.repo, args.req, args.budget, args.version)",
     "resolve(args.repo, args.req, args.budget)", "版を指定"),
    ("作業ツリーの版の誤りを見ない", '    if problems:\n        raise Unjudged("作業ツリーの版が',
     '    if False:\n        raise Unjudged("作業ツリーの版が', "作業ツリーの版が決まりに反する"),
    ("作業ツリーに版が無いのを見ない", "    if not found:\n", "    if False:\n", "作業ツリーに版が無い"),
    ("コミットに剥がさない", 'f"refs/tags/{tag}^{{commit}}"', 'f"refs/tags/{tag}"', "タグがツリーを指す"),
    ("git でないのを見ない", "if top.returncode != 0 or not top.stdout.strip():", "if False:", "git でない"),
    ("タグ無しを見ない", "if found is None:", "if False:", "タグが無い"),
    ("暫定の行を見ない", '    return [row for row in whole.values() if qa.is_provisional(row)]',
     "    return []", "暫定の行が残る"),
    ("一致しないとき暫定を見ない", "        return (3, pending + lines, info) if pending else (1, lines, info)",
     "        return 1, lines, info", "暫定の行が残り、一致もしない"),
    ("前の版を重ねない", "    for number in range(1, version + 1):", "    for number in range(version, version + 1):",
     "前の版の暫定が残る"),
    ("後の版で置き換えない", '                whole[row["No"]] = row', '                whole.setdefault(row["No"], row)',
     "後の版で反映済みにした暫定は数えない"),
    ("removed.csv で消さない", "                whole.pop(target)", "                pass",
     "removed.csv で消した暫定は数えない"),
    ("同じ版で置いて消すのを見ない", "{REMOVED_QA: placed,", "{REMOVED_QA: set(),", "同じ版で置いて消した暫定"),
    ("内部の Q&A を消した行も重ねる", "row[1] == REMOVED_QA and not qa.is_internal_number(row[2])",
     "row[1] == REMOVED_QA", "内部の Q&A を消しても暫定を数える"),
    ("重ねる行の層を入れ替える", "row[1] == REMOVED_QA and not qa.is_internal_number(row[2])",
     "row[1] == REMOVED_QA and qa.is_internal_number(row[2])", "removed.csv で消した暫定は数えない"),
    # 拒否の条件式は `merge-versions.py` にしか無い——本体で壊せるのは、それを呼ぶかどうか（#338）。
    # 直す前の挙動（黙って `pop(target, None)`）に戻す——拒否だけ外すと `pop` の KeyError で落ち、
    # 旧い挙動（3 と 0）を表さないまま殺したことになる（#340 の 1 パス目 R3）
    ("merge が拒否する配置を見ない（無い行）", CHECK_REMOVED, UNCHECKED_REMOVED, "前の版までに無い行を消す"),
    ("merge が拒否する配置を見ない（2 度）", CHECK_REMOVED, UNCHECKED_REMOVED, "同じ行を 2 度消す"),
    # 要求確定側の removed.csv で重ねる——予算側と入れ替えると、要求確定側だけの拒否を見落とす（#349。
    # 殺すのは予算側が受け付ける配置の試料。拒否される配置に寄りかからない）
    ("予算側の removed.csv で重ねる", "{path: at_req for path, (at_req, _) in removed.items()}",
     "{path: at_budget for path, (_, at_budget) in removed.items()}", "要求確定側だけが拒否する配置"),
    # #348 の前の形（種類 `ファイル` の行を渡さない・v1 を見ない）に戻す
    ("ファイルの行を見ない（構造ファイル）", "files = [row for row in removed[path] or [] if row[1] == REMOVED_FILE]",
     "files = []", "構造ファイルをファイルとして消す"),
    ("ファイルの行を見ない（2 度）", "files = [row for row in removed[path] or [] if row[1] == REMOVED_FILE]",
     "files = []", "同じファイルを 2 度消す"),
    # #1091 の前の形（画面・項目・遷移の行を渡さない）に戻す
    ("画面の行を見ない（2 度）", "screens = [row for row in removed[path] or [] if row[1] in versions.ROW_KINDS]",
     "screens = []", "同じ画面を 2 度消す"),
    ("v1 の removed.csv を見ない", "            if listed.stdout.strip():\n                raise Unjudged(refused(",
     "            if False:\n                raise Unjudged(refused(", "v1 に removed.csv を置く"),
    ("v1 の removed.csv を v1 のタグだけで見る", "            if listed.stdout.strip():\n                raise Unjudged(refused(",
     "            if listed.stdout.strip() and version == 1:\n                raise Unjudged(refused(",
     "v2 のタグの時点に v1 の removed.csv がある"),
    # 判定できない 2 形を判定しようとして、正しいファイルの行まで拒否する
    ("ファイルの行を前の版までに無いとする", "REMOVED_FILE: {target for _, _, target in files},",
     "REMOVED_FILE: set(),", "要求確定の時点に正しいファイルの行がある"),
    ("ファイルの行を同じ版で置いたとする", "{REMOVED_QA: placed, REMOVED_FILE: set(),",
     "{REMOVED_QA: placed, REMOVED_FILE: {target for _, _, target in files},", "要求確定の時点に正しいファイルの行がある"),
    # 画面・項目・遷移の行も同じ形（#1091）——在るとしない・置いたとすると、正しい画面の行を 2 にする
    ("画面の行を前の版までに無いとする", "**{kind: {target for _, k, target in screens if k == kind} for kind in versions.ROW_KINDS}}",
     "**{kind: set() for kind in versions.ROW_KINDS}}", "要求確定の時点に正しい画面の行がある"),
    ("画面の行を同じ版で置いたとする", "REMOVED_FILE: set(), **{kind: set() for kind in versions.ROW_KINDS}}",
     "REMOVED_FILE: set(), **{kind: {target for _, k, target in screens if k == kind} for kind in versions.ROW_KINDS}}",
     "要求確定の時点に正しい画面の行がある"),
    ("予算の時点の暫定を見る",'provisional_rows(repo, info["req_commit"], info["req"], version,',
     'provisional_rows(repo, info["budget_commit"], info["budget"], version,', "予算のタグの時点の暫定は見ない"),
    # 確かめると予算の合意とも一致しなくなる——案内を要求確定だけに戻させない（#336）
    ("取り直すのを要求確定だけにする", "要求確定と予算の合意の両方のサインオフを取り直す——",
     "要求確定のサインオフを取り直す——", "暫定の行が残ると両方を取り直す"),
    ("Q&A 表の決まりを見ない", '            if problems:\n                raise Unjudged(f"{tag} の {path} が決まりに反する（references/qa-csv.md）',
     '            if False:\n                raise Unjudged(f"{tag} の {path} が決まりに反する（references/qa-csv.md）',
     "要求確定の時点の Q&A 表が決まりに反する"),
    ("読めない Q&A 表を 2 にしない", "                except versions.Unreadable as e:\n                    raise Unjudged",
     "                except versions.Unreadable as e:\n                    rows = []\n                    if False: raise Unjudged",
     "要求確定の時点の Q&A 表が空"),
    # `git diff` 自体が失敗する分岐（`if diff.returncode != 0`）は、手前の検査（コミットを指すか・
    # shared を読めるか）を通った後には作れなかったので、変異を置いていない（殺せると主張しない）
]

# #260 の名前（版を根にした名前）。素の `v1` と共存する試料を、承認のタグだけこの名前にして作ると、
# タグの手順で作れない（`refs/tags/v1` と `refs/tags/v1/...` は共存できない）——試料が衝突を判別している確かめ
OLD_NAMES = {R1: "v1/req-signoff-1", B1: "v1/budget-signoff-1"}
COEXIST = ["素の v1 タグが先にある", "素の v1 タグを後から付ける"]

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def sandbox_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    return env


def run_git(repo: Path, env: dict[str, str], *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                   check=True, capture_output=True, env=env)


def build_repo(root: Path, steps: Steps, env: dict[str, str]) -> None:
    assert_in_tmp(root)
    root.mkdir(parents=True)
    (root / "docs").mkdir()
    if steps is None:
        return
    run_git(root, env, "init", "-q", "-b", "main")
    for step in steps:
        kind = step[0]
        if kind == "w":
            path = root / step[1]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(step[2], encoding="utf-8")
            run_git(root, env, "add", "-A")
        elif kind == "rm":
            run_git(root, env, "rm", "-q", step[1])
        elif kind == "c":
            run_git(root, env, "commit", "-q", "--allow-empty", "-m", "step")
        elif kind == "t":
            run_git(root, env, "tag", step[1])
        elif kind == "ta":
            run_git(root, env, "tag", "-a", "-m", "signoff", step[1])
        elif kind == "tmb":  # 注釈をバイトのまま渡す（UTF-8 でない注釈）
            message = root.parent / f"{root.name}-message"
            message.write_bytes(step[2])
            run_git(root, env, "tag", "-a", "-F", str(message), step[1])
        elif kind == "tm":
            run_git(root, env, "tag", "-a", "-m", step[2], step[1])
        elif kind == "tt":
            run_git(root, env, "tag", step[1], "HEAD^{tree}")


def build_all(work: Path, env: dict[str, str]) -> dict[str, str]:
    """試料を 1 度だけ作る（#350）。作れなかった試料の名前と理由を返す。

    本体は試料を読むだけ（`git ls-tree`・`git show`・`git diff <コミット> <コミット>`）なので、
    元の本体と全部の変異で同じ試料を使い回せる。
    """
    broken = {}
    for index, (name, steps, _, _, _) in enumerate(CASES):
        try:
            build_repo(work / f"case{index}", steps, env)
        except subprocess.CalledProcessError as e:  # 1 つの試料が作れなくても、実行全体は落とさない
            broken[name] = f"試料を作れなかった: {' '.join(e.cmd[-2:])}: {e.stderr.decode(errors='replace')}"
    return broken


def run_case(scripts: Path, work: Path, env: dict[str, str], broken: dict[str, str], name: str) -> tuple[int | None, str]:
    """作ってある試料に本体（`scripts` の中の）を当てる。"""
    if name in broken:
        return None, broken[name]
    index = [case[0] for case in CASES].index(name)
    root = work / f"case{index}"
    args = CASES[index][2]
    args = [str(root / a) if prev == "--repo" else a for prev, a in zip([""] + args, args)]
    if "--repo" not in args:
        args = ["--repo", str(root), *args]
    proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), *args],
                          capture_output=True, text=True, cwd=work, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def with_old_names(steps: Steps) -> Steps:
    return [(s[0], OLD_NAMES.get(s[1], s[1]), *s[2:]) if s[0] == "t" else s for s in steps]


# 衝突の片側が素の v1 そのものであるときだけ数える——v1/x と v1/x/y の衝突も同じ形で落ちる（#309）
V1_COLLISION = re.compile(r"'refs/tags/v1' exists|cannot (?:lock ref|create) 'refs/tags/v1'")


def old_names_collide(root: Path, steps: Steps, env: dict[str, str]) -> str:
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


def overlay_mismatch(root: Path, result: tuple[int | None, str]) -> str:
    """作業ツリーを `merge-versions.py` の `merge` で重ねた暫定の行と、本体が出した暫定の行を比べる。"""
    spec = importlib.util.spec_from_file_location("merge_versions", SCRIPTS / "merge-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problems, _, whole, _ = module.merge(root / "docs")
    if problems:
        return f"merge が決まりに反すると言う（試料の誤り）: {problems}"
    # 陽性対照: 重ねる前（版ごと）には暫定の行が在る——無ければ、比べても重ね方を判別しない
    raw = sum(path.read_text(encoding="utf-8").count(",暫定反映,") for path in (root / "docs").glob("v*/shared/qa.csv"))
    if not raw:
        return "試料に暫定の行が無い（重ね方を判別しない）"
    expected = sorted(no for no, row in whole.qa.items() if module.qa.is_provisional(row))
    observed = sorted(re.findall(r"^    (Q-[0-9]+): ", result[1], flags=re.MULTILINE))
    return "" if expected == observed else f"merge: {expected} ≠ 本体: {observed}"


def merge_not_refusing(root: Path, name: str) -> str:
    """作業ツリーを `merge` で重ね、試料の期待と同じ理由で拒否するか。拒否すれば空文字列。"""
    problems = merge_refusing(root)
    reason = next(case for case in CASES if case[0] == name)[4].split("removed.csv")[-1]
    return "" if any(reason in line for line in problems) else f"merge が {reason!r} で拒否しない: {problems}"


def merge_refusing(root: Path) -> list[str]:
    """作業ツリーを `merge` で重ねたときの問題（受け付けるなら空）。"""
    spec = importlib.util.spec_from_file_location("merge_versions", SCRIPTS / "merge-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.merge(root / "docs")[0]


# 出力に出てはならない文字列（#1082——レビュー会の記録は比べる範囲の外なので、差分にも出ない）
ABSENT = {"中身が違い、レビュー会の記録も足した": "reviews/", "レビュー会の記録だけ違う": "reviews/",
          # 関係者の表が無ければ、合意の報告を出さない（前と同じ出力。#1161）
          "一致": "合意が要る関係者", "関係者: removed.csv で消した表は無い": "合意が要る関係者",
          "関係者: 予算の合意を読む": "注釈に無い"}


def as_expected(name: str, result: tuple[int | None, str]) -> bool:
    expected = next(case for case in CASES if case[0] == name)
    once = name not in ONCE or result[1].count(ONCE[name]) == 1
    absent = name not in ABSENT or ABSENT[name] not in result[1]
    return result[0] == expected[3] and expected[4] in result[1] and once and absent and "Traceback" not in result[1]


# 想定外の例外・読めなさの原因（#286）。(名前, 壊す前, 壊した後)
ENTRY_MUTATIONS: list[tuple[str, str, str]] = [
    ("-OO で docstring が無いと落ちる", "description=__doc__.splitlines()[0] if __doc__ else None",
     "description=__doc__.splitlines()[0] if True else None"),
    ("removed.csv の読めなさを UTF-8 と言う",
     '            raise Unjudged(f"{tag} の {path} を読めない: {str(e).replace(str(copy), path)}。照合していない")\n        problems = [line',
     '            raise Unjudged(f"{tag} の {path} が UTF-8 として読めない。照合していない")\n        problems = [line'),
]
UNREADABLE_REMOVED = "removed.csv で消した暫定は数えない"  # v2 の removed.csv を持つ試料


def entry_problems(scripts: Path, work: Path, env: dict[str, str]) -> list[str]:
    """CASES の外の 2 つ（#286）:
    `-OO`（docstring が無い）で引数なしに呼んでも、想定外の例外にもトレースバックにもならない（git でない場所なので 2）。
    `removed.csv` が権限などで読めないとき、`Unreadable` の文言を出し「UTF-8 として読めない」と言わない——
    写しは本体が一時ディレクトリに書くので CLI からは作れず、`read_removed` を差し替えて `read_removed_at` を呼ぶ。"""
    problems = []
    proc = subprocess.run([sys.executable, "-I", "-OO", str(scripts / TARGET)], capture_output=True, text=True,
                          cwd=work.parent, env=env)
    output = proc.stdout + proc.stderr
    if proc.returncode != 2 or "想定外の例外" in output or "Traceback" in output:
        problems.append(f"-OO の引数なし: 終了 {proc.returncode}: {output[-300:]!r}")
    spec = importlib.util.spec_from_file_location(f"check_signoff_{id(scripts)}", scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def denied(path, _problems):
        raise module.versions.Unreadable(f"{path}: 読めない（Permission denied）")

    module.versions.read_removed = denied
    root = work / f"case{[c[0] for c in CASES].index(UNREADABLE_REMOVED)}"
    saved = dict(os.environ)
    os.environ.clear()
    os.environ.update(env)  # 本体の git も利用者の設定を読まない
    try:
        module.read_removed_at(root, R2, R2, REMOVED2)
        problems.append("読めない removed.csv で止まらない")
    except module.Unjudged as e:
        if "Permission denied" not in str(e) or "UTF-8" in str(e) or f"{REMOVED2}: 読めない" not in str(e):
            problems.append(f"読めない removed.csv の文言: {e}")
    finally:
        os.environ.clear()
        os.environ.update(saved)
    return problems


NUMBER_WORDS = {"1 から始まる整数": r"([1-9][0-9]*)"}


def constant(source: str, name: str) -> str | None:
    found = re.search(rf'^{name} = r?"([^"]+)"$', source, flags=re.MULTILINE)
    return found.group(1) if found else None


def reference_mismatches(source: str, markdown: str) -> list[str]:
    problems = []
    rows = re.findall(r"^\| [^|]+ \| `([a-z-]+)/v<n>/([a-z-]+)-<k>` \|", markdown, flags=re.MULTILINE)
    roots = sorted({root for root, _ in rows})
    if roots != [constant(source, "TAG_ROOT")]:
        problems.append(f"タグの根 {roots} ≠ 本体 {constant(source, 'TAG_ROOT')!r}")
    prefixes = [prefix for _, prefix in rows]
    actual = [constant(source, k) for k in ("REQ_PREFIX", "BUDGET_PREFIX")]
    if prefixes != actual:
        problems.append(f"タグの種類 {prefixes} ≠ 本体 {actual}")
    word = re.search(r"`<k>` は (.+?)で、", markdown)
    if NUMBER_WORDS.get(word.group(1) if word else "") != constant(source, "NUMBER"):
        problems.append(f"番号の決まり {word and word.group(1)!r} ≠ 本体 {constant(source, 'NUMBER')!r}")
    place = re.search(r"比べる場所は v1〜`v<n>` の ((?:`[^`]+`・?)+) と `([^`]+)`（v1 のものも）", markdown)
    dirs = re.search(r"^SCOPE_DIRS = \((.+)\)$", source, flags=re.MULTILINE)
    actual = (tuple(constant(source, part) if not part.startswith('"') else part.strip('"')
                    for part in dirs.group(1).split(", ")) if dirs else None, constant(source, "REMOVED"))
    found = (tuple(re.findall(r"`([^`]+)`", place.group(1))), place.group(2)) if place else None
    if found != actual:
        problems.append(f"比べる場所 {found!r} ≠ 本体 {actual!r}")
    approval = re.search(r"承認の行は行頭から `([^`]+)` で始め、名前を `([^`]+)` で区切って", markdown)
    if not approval or (approval.group(1).rstrip(), approval.group(2)) != (
            (constant(source, "APPROVAL") or "").rstrip(), constant(source, "APPROVAL_SEPARATOR")):
        problems.append(f"承認の行の書き出しと区切り {approval and approval.groups()} ≠ 本体 "
                        f"{constant(source, 'APPROVAL')!r}・{constant(source, 'APPROVAL_SEPARATOR')!r}")
    internal = constant(source, "INTERNAL_QA")
    if not internal or f"（`{internal}`。番号 `D-`）" not in markdown:
        problems.append(f"比べない内部の Q&A 表 ≠ 本体 {internal!r}")
    return problems


REFERENCE_MUTATIONS: list[tuple[str, str, str]] = [
    ("予算のタグの種類", "| `signoff/v<n>/budget-<k>` |", "| `signoff/v<n>/approval-<k>` |"),
    ("予算のタグの根", "| `signoff/v<n>/budget-<k>` |", "| `approval/v<n>/budget-<k>` |"),
    ("番号の決まり", "`<k>` は 1 から始まる整数で、", "`<k>` は 0 から始まる整数で、"),
    ("比べる場所（shared）", "比べる場所は v1〜`v<n>` の `shared/`・", "比べる場所は v1〜`v<n>` の `common/`・"),
    ("比べる場所（spec）", "`requirements/`・`spec/` と `removed.csv`（v1 のものも）", "`requirements/` と `removed.csv`（v1 のものも）"),
    ("比べる場所（removed.csv）", "と `removed.csv`（v1 のものも）", "と `deleted.csv`（v1 のものも）"),
    ("比べない内部の Q&A 表", "（`spec/qa-dev.csv`。番号 `D-`）", "（`spec/qa-internal.csv`。番号 `D-`）"),
    ("承認の行の書き出し", "行頭から `承認: ` で始め", "行頭から `承認者: ` で始め"),
    ("承認の行の区切り", "名前を `・` で区切って並べる**（表の", "名前を `,` で区切って並べる**（表の"),
]


# 終了コード 3 の案内は、出力（試料が見る）と docstring の両方にある——docstring は試料からは見えない（#340 の R9）
RETAKE_BOTH = "要求確定と予算の合意の両方のサインオフを取り直す"


def docstring_exit3_mismatch(source: str) -> str:
    """docstring の終了コード 3 の項が「両方を取り直す」でなければ、何が違うか。"""
    item = re.search(r"^- 3: (.+?)(?=^- [0-9]: )", source, flags=re.MULTILINE | re.DOTALL)
    if not item:
        return "docstring に終了コード 3 の項が無い"
    return "" if RETAKE_BOTH in item.group(1) else f"終了コード 3 の項に「{RETAKE_BOTH}」が無い"


CHECKER = "check-qa-csv.py"
CHECKER_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("判別の本体で暫定を見ない", 'return row["状態"].strip() == PROVISIONAL', "return False", "暫定の行が残る"),
    ("判別の本体を文言の一致に戻す", 'return row["状態"].strip() == PROVISIONAL',
     'return row["状態"].strip() == PROVISIONAL or (row["状態"].strip() == DONE and "暫定で採用" in row["回答"])',
     "文言だけ暫定の反映済みは照合を止めない"),
]


def copy_scripts(dest: Path) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(SCRIPTS, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def main() -> int:
    if shutil.which("git") is None:
        print("git が無いので走らせていない（緑ではない）", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="signoff-test-") as tmp:
        tmp_path = Path(tmp)
        home = tmp_path / "home"
        home.mkdir()
        env = sandbox_env(home)
        scripts = copy_scripts(tmp_path / "scripts")
        work = tmp_path / "work"
        broken = build_all(work, env)
        results = {case[0]: run_case(scripts, work, env, broken, case[0]) for case in CASES}
        for name, result in results.items():
            check(f"試料が期待どおりでない: {name}", as_expected(name, result), f"exit={result[0]} {result[1][-300:]}")
        for name in ACCEPTED_CASES:
            problems = merge_refusing(work / f"case{[c[0] for c in CASES].index(name)}")
            check(f"試料の作業ツリーを merge が拒否する: {name}", not problems, str(problems))
        for name in OVERLAY_CASES:
            problem = overlay_mismatch(tmp_path / "work" / f"case{[c[0] for c in CASES].index(name)}", results[name])
            check(f"暫定の行の重ね方が merge-versions.py と違う: {name}", not problem, problem)
        for name in REFUSED_CASES:
            problem = merge_not_refusing(tmp_path / "work" / f"case{[c[0] for c in CASES].index(name)}", name)
            check(f"照合が 2 にする配置を merge が拒否しない: {name}", not problem, problem)
        for index, name in enumerate(COEXIST):
            steps = next(case[1] for case in CASES if case[0] == name)
            problem = old_names_collide(tmp_path / f"old{index}", steps, env)
            check(f"試料が #260 の名前を判別していない: {name}", not problem, problem)

        source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        problem = docstring_exit3_mismatch(source)
        check("docstring の終了コード 3 が両方を取り直させない", not problem, problem)
        # 崩すと捕まる: 要求確定だけを取り直す文言（#325 の 1 パス目までの形）に戻す
        reverted = source.replace(f"{RETAKE_BOTH}**", "要求確定のサインオフを取り直す**")
        check("docstring を要求確定だけに戻しても捕まらない",
              reverted != source and bool(docstring_exit3_mismatch(reverted)))
        reference = REFERENCE.read_text(encoding="utf-8")
        problems = reference_mismatches(source, reference)
        check("本体の定数が references/signoff-tags.md と一致しない", not problems, "; ".join(problems))
        for name, before, after in REFERENCE_MUTATIONS:
            if reference.count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {reference.count(before)} 回現れる")
                continue
            check(f"崩すと不一致になる: {name}", bool(reference_mismatches(source, reference.replace(before, after))))

        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"mut{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            # 殺すはずの試料だけを走らせる——判定に使うのはその 1 つの結果だけなので、捕捉は全試料を回すのと同じ（#350）
            killed = run_case(mutated, work, env, broken, killer)
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not as_expected(killer, killed), killed[1][-300:])

        problems = entry_problems(scripts, work, env)
        check("-OO の引数なし・読めない removed.csv の文言", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(ENTRY_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"entry-mut{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}", bool(entry_problems(mutated, work, env)))

        # 判別の本体（`check-qa-csv.py` の `is_provisional`）を壊す——照合は写しを持たずにそれを読む（#404）
        checker = (SCRIPTS / CHECKER).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(CHECKER_MUTATIONS):
            count = checker.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            mutated = copy_scripts(tmp_path / f"checker-mut{index}")
            (mutated / CHECKER).write_text(checker.replace(before, after), encoding="utf-8")
            killed = run_case(mutated, work, env, broken, killer)
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not as_expected(killer, killed), killed[1][-300:])

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件（うち {len(COEXIST)} 件は #260 の名前でも当てた）・変異 {len(MUTATIONS) + len(CHECKER_MUTATIONS) + len(ENTRY_MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
