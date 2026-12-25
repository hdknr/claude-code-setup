#!/usr/bin/env python3
"""`scaffold.py` の回帰テスト。

    python3 scripts/test-scaffold.py            # 試料と変異を作業者 4 つ（CPU が少なければその数）で同時に当てる
    python3 scripts/test-scaffold.py --jobs 1   # 1 つずつ当てる（check-all.py --jobs 1 が渡す）

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-spec-exit.py` と同じ形。

見るもの:

1. **確定していない仕様からは作らない**（反映済みでない Q&A・未決定の印・中間表現の各規則・指す Q&A や仕様が無い）。
   **作らなかったときは、前の Issue の本文を消し、`scaffold/` は消さない。**
   **入力は版（`docs/v1/`・`docs/v2/`…）を重ね合わせた全体**——v2 で変えた・消した・足した機能が反映され、
   v2 の Q&A・仕様にも関門が掛かり、重ね合わせの誤り・版に分けていない構成からは作らない。
   **`build/merged/` を書かない**（`--check`・`--dry-run` も）。
2. **生成した Red テストが、実装の無い状態で実際に失敗する**——`unittest` で走らせ、
   **ケースの数だけ失敗（エラーではない）**になること。モジュールはあるが関数が無い・誤った値を返す実装でも同じ。
   **陽性対照: 正しい実装を置くと緑になる**（別の理由で落ちているのではないことを見る）。
3. **Issue の本文から辿れる**——印・節の順・ケースごとの Red テストの名前・Q&A の回答・
   **作らないもの**（#851。中間表現の `out_of_scope` に挙げた範囲の外の行が原文のまま・表の見出しつき・範囲の文書の順で写り、
   「次の版の候補」を含む行は別の小見出しに分かれ、挙げていない行は写らない。行の無い機能でも節と「無い」の文言と性能予算の「要求なし」が出る。
   `out_of_scope` が範囲の文書の「範囲の外」の節に原文のまま無い・形が決まりに反するなら作らない）・
   **Red テストにしない受入基準**（#1301。中間表現の `acceptance` に挙げた仕様の行が原文のまま・表の見出しつき・`acceptance` の順で本文の `## 受入基準` の中の小見出しに写り、
   持たない機能と撤去の本文は小見出しを持たず、節は 7 つのまま。原文が機能の `source` に無い・区切りや見出しの行・形が決まりに反するなら作らない。書く生成と `--dry-run` は
   「仕様のケース N 件のうち、Red テスト a 件・受入基準 b 件・どちらにも無い c 件」を出し、どちらにも無いケースを番号と場所で名指しする——0 件なら 0 件と出る）・
   **画面でも確かめる印**（#2141。印（`also`）のあるケース・決定表の行が、Red テストの表に残ったまま、本文の `### 画面でも確かめる受入基準` に仕様の番号・ケース・仕様の行の原文（テストケースの表が先・表の見出しつき）で写る。
   同じ番号は 1 行にまとめ、決定表の行は行ごとに 1 度。内訳に `（うち画面でも確かめる s 件）` が付き、番号が仕様のテストケースでない印は別に挙げる。コードブロックとコメントの中の行は写さず、同じ番号の行が 2 つ以上あれば全部を写して挙げ、見つからない番号も挙げる。
   v2 で印のある番号の仕様の行だけが変われば、中間表現が同じでも変更の本文を作る（陽性対照: 印の無い行なら作らない）。印が無い本文・撤去の本文は持たない。
   値の形（配列でない・空・知らない値・重複）と `ref` の無い印は、ケースか行を名指しして 1）・
   **取りこぼしで止まる**（#1562。取りこぼしがあれば、書く生成（何も作らず前の Issue の本文を消す）・`--dry-run`・`--check`（`scaffold/` が新しくても。
   生成の後に仕様のテストケースの表に 1 行足した再現の形）・`--red-check`（`--in-progress` も）が 1。`--upto` で前の版の時点を見るときは止めない（陽性対照: 同じ試料の作業中の版は止まる）。
   中間表現の最上位の `excluded` に理由つきで挙げた番号は止めずに `外した x 件` に数え、空の配列は `外した 0 件`。形（配列・キー・1 行・重複。前の版の中間表現でも）・仕様に無い番号・
   Red テストか受入基準にもある番号なら作らない。`excluded` の中身を変えても `scaffold/` と Issue の本文は 1 バイトも変わらない）・
   **Issue に効かない暫定の行**（#1984。`--provisional` で、中間表現の最上位の `provisional_unaffecting` に挙げた `暫定反映` の行は、どこからも指されなくても止めずに
   `Issue に効かない暫定の行 N 件` と名指しし（陽性対照: 挙げなければ 1）、挙げていない指されない行が混ざれば 1。旗なしでは挙げても止まる。形（`--check`・`--upto`・前の版のキーでも）・表に無い・`暫定反映` でない・機能が指す行なら 1（中身は旗なしでも見る）。
   挙げた行とキーを消して作り直しても `scaffold/` と Issue の本文は 1 バイトも変わらない。v2 は前の版が挙げた行を崩れに数えない（陽性対照: 挙げなければ崩れ））・
   **性能の要求**（#852。中間表現の `nfr` が指す `shared/nfr.csv` の行の数字が性能予算に写り、性能テスト `scaffold/perf/perf_<機能>.py` が作られ、
   本文がその sha256 と回し方を持つ。性能テストは実装が無ければ「未実装」で失敗し、上限を超える遅い実装で失敗し、速い実装で緑（陽性対照）。
   `nfr` の無い機能は「要求なし」で性能テストを作らない。`nfr` を外せば性能テストを消し、`--check` が残りを古いと言う。
   `nfr` や指した行が決まりに反するなら作らない。性能でない行を指さなければ止めない）・
   **参考資料**（#951。中間表現の `refs` が指す `requirements/` のファイルが本文の `## 参考資料` に `build/merged/` と写しのパスで、`refs` の順に載り、
   参照の無い機能は「無い」、どの本文も受入基準ではないことを書き、撤去の本文は 1 行。写しは `scaffold/refs/<パス>` に元のバイトのまま（UTF-8 でないものも）置かれ、
   目録 `scaffold/refs/index.md` が生成の印とパスと sha256 を持つ。`refs` を外せば写しと目録を消して契約は前と同じバイト、`--check` は残った写しと元を直した写しを古いと言う。
   目録に無いファイル・印の無い目録・目録の `..` の行では消さない。無い・`requirements/` の外・`.` で始まる・大文字小文字だけ違う綴り・空・重複・文字列でない `refs` なら作らない）・
   **課題一覧（案）**（#855。`build/scaffold/issues/proposals.md` に、追加・変更した入口の機能ごとに 1 案——呼ばれる関数・撤去には作らない。
   各案に、未決定事項〔中間表現の `branches` に無い呼ぶ側の分岐〕・受入基準の雛形〔見せるものの原文のチェックボックスと該当なしの分岐〕・
   作らないもの〔本文の `## 作らないもの` と同じ中身〕が出る。`branches` を書かなければ 8 分岐が全部未決定。
   `branches` が決まりに反する・原文が `source` に無い・呼ばれる関数に書いたなら作らない）・
   **仕様の基準コミット**（#874。追加・変更・撤去のどの本文も `## 仕様` に `- 基準コミット: ` の行を 1 本持ち、git のリポジトリなら値が正本の HEAD と
   そのコミットの日時。git の作業ツリーでない・コミットが無い・git を起動できないなら止めずに「記録していない（理由）」を書き、出力でも知らせる）・
   **まとめた本文**（#876。`--bundle` で名指しした機能が 1 件の本文になり、部分が機能 1 件の本文から 1 行目を外したものとバイトで一致し、
   名指ししない機能の本文・課題一覧（案）は `--bundle` を付けない生成と同じ。本文を作らない機能・変化の揃わない機能・1 件・重複・依存の循環・
   `--check` との組み合わせは 2）・**依存の連鎖**（`issues.json` の `depends`。呼ぶ機能が呼ばれる機能に依存し、組の中は数えない。
   **Red テストの前提・後の状態・トレースの呼び出しが呼ぶほかの機能にも依存し、この版で本文を作らない機能には依存しない**。**循環すれば 1 で組とケースと解き方を名指しし、
   書く生成は前の本文を消す。循環する機能を `--bundle` でまとめれば通り、まとめ方だけの循環は 2**——#1347）・
   **土台の本文**（#1347。`--foundation` で `foundation.md` と `issues.json` の先頭の項目を作り、ほかの全部の項目が `foundation` に依存する。本文は口と使うケースの数・
   seed の名前と値のキーと使うケースの数と機能・半分以上が使う seed は土台で作ること・verify の手順を書く指示を持ち、handoff の印を持たない。旗が無ければ作らない。
   v2・`--check`・`--red-check` との組み合わせは 2）・
   **本文の指紋と sha256 が、指しているファイルの実物と一致する**こと（中間表現は `merge-versions.py docs build/merged`
   が書いた実物に、**dev-loop の `scripts/spec-fingerprint.py` を実際に当てた出力**と比べる——2 つのプラグインに
   置いた指紋の式の写しが揃っていることも、これで見る）。**指紋は機能単位**——関係の無い機能を直しても変わらない
   （陽性対照: 全体の sha256 は変わる）。撤去の本文は前の版の全体（`build/merged-v<n-1>/`）を指し、そこで辿れる（#290）。
4. **決定論的で、`--check` が鮮度を見る**——2 回の生成でバイト一致。生成直後の `--check` は 0（陽性対照）、
   中間表現を直した後・手で直した後・消した機能の Red テストが残ったときは 1。
5. **生成した OpenAPI で、パスの変数がすべて `in: path`・必須で宣言され、クエリ・ボディに重ならない**（#289）。
   基準の試料（「OpenAPI と型」）と、パスの変数を持つ試料に当てる。パスに在って `input` に無い変数・壊れた波括弧・重複・
   変数の名前だけが違うパスからは作らない。
   **入口ごとに、パラメータとボディを合わせると `<Base>Input` がちょうど復元できる**（#318）——名前・schema・必須の
   どれかが落ちても、`<Base>Input` が入力の一部しか持たなくても赤。`<Base>Input` の項目と schema は `types.py` の
   同名の型と突き合わせる（OpenAPI の中で一緒に落ちる・変わるのを見るため）。exit 0 の全試料に当てる。
6. **本体の定数が `references/` の表と一致する**（メソッド・型・Issue の印と節・基準コミットの行の形——dev-loop の `spec-gap.md` も同じ形を持つ）。**dev-loop の
   `references/spec-gap.md` も同じ印と節を持ち、dev-loop の `SKILL.md` も同じ印を持つ**（2 つのプラグインの境界の写し）。
6'. **想定外の例外（128KB 超のセルの `csv.Error`）も 2 で、古い Issue の本文を残さない**。`-OO`（docstring が無い）で
   引数なしに呼んでもトレースバックにならない。判定（`run`）の外——引数の解釈——で上がった想定外の例外も入口が 2 にする
   （`argparse` を差し替えて作る。#286）。
6''. **抜けた後の変更で作らない**（#1707）——記録の表の最後の `抜けた` の行の `入力の指紋`（`check-review-record.py fingerprint` の出力を写したもの）と、
   いまの `requirements/`・`shared/` の指紋が違えば、書く生成（前の Issue の本文を消す）と `--dry-run` は 1 で、spec-review を案内する——画面の共通仕様・Q&A 表・共有の表を足す・
   要求を消す・後の版で置き換える。陽性対照: 変えなければ作る。`spec/` と図の書き出しを変えても作る。`--check` は見ない。指紋の無い行（列が無い・`-`）は警告して作り、形の崩れた値は 2。
   **条件 1 の画面だけの反映先**——作業中の版の全体は止め、`--upto` の前の版の時点は止めず、印 `画面だけで足りる` があれば作る。
7. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる（届いていない変異は、
穴が無くても緑になるので）。
**`FOLDING_ONLY` の変異は、一時ディレクトリが大文字小文字を区別しない（実際に作って確かめる。OS の名前で決めない）ときだけ当てる**
——区別するファイルシステム（Linux の CI）では試料がその変異を判別しないので（#852）。当てなかった変異は「変異を当てなかった」と
名前を出し、最後の行の変異の件数に数えず、別に数を出す（当てなかったものを緑と数えない）。
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import contextvars
import copy
import functools
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
SCRIPTS = PLUGIN / "scripts"
TARGET = "scaffold.py"
SPEC_IR_REF = PLUGIN / "references" / "spec-ir.md"
HANDOFF_REF = PLUGIN / "references" / "handoff-issue.md"
NFR_REF = PLUGIN / "references" / "nfr.md"
TREE_REF = PLUGIN / "references" / "tree.md"
VERSIONS_REF = PLUGIN / "references" / "versions.md"
SCAFFOLD_SKILL = PLUGIN / "skills" / "scaffold" / "SKILL.md"
SPEC_GAP_REF = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "references" / "spec-gap.md"
# dev-loop の手順 1 は、この印を見て `spec-gap.md` へ送る——印の写しはここにもある
DEV_LOOP_SKILL = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "SKILL.md"
# 前の形（段 5d より前）の印——登録済みの Issue はこの形のまま残るので、dev-loop は読み続ける
LEGACY_MARKERS = ("<!-- spec-loop-handoff: v2 -->", "<!-- spec-loop-handoff: v1 -->")
# dev-loop が手元の中間表現から機能の指紋を出すスクリプト——`scaffold.py` の `fingerprint` の写しを持つ
DEV_FINGERPRINT = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "spec-fingerprint.py"
# 試料が走らせる dev-loop のスクリプト。dev-loop の側の変異は、その試料を当てる作業者の中でだけ差し替える（#1361）——
# グローバルを書き換えると、同時に走るほかの試料が壊したスクリプトで照合してしまう
DEV_SCRIPT: contextvars.ContextVar[Path] = contextvars.ContextVar("DEV_SCRIPT", default=DEV_FINGERPRINT)
FINGERPRINT = re.compile(r"`([^`]+)` の `(F-[0-9]+)`（機能の指紋: `([0-9a-f]{64})`）")

HEADER = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
QA_DONE = "Q-001,要求確定（決定表）,シルバーで 10000 円未満の割引は？,A: 割引なし / B: 3% 割引,A,理由,A（業務部が回答）,決定表 4 行目,反映済み,\n"
QA_DONE2 = "Q-002,仕様レビュー（Red Team）,金額が負なら？,A: 拒否する / B: 0 とみなす,A,理由,A（業務部が回答）,spec/order.md,反映済み,\n"
# 暫定の回答で反映した行——抜ける条件 1 は通るが、中間表現から指せば止まる（利用者の確認待ち。#325）
QA_PROVISIONAL = QA_DONE.replace("A（業務部が回答）,決定表 4 行目,反映済み", "A（推奨案を暫定で採用。業務部 2026-10-21 の指示）,決定表 4 行目,暫定反映")
assert QA_PROVISIONAL != QA_DONE
# `反映済み` で `回答` に「暫定で採用」と書いた行（#366 の実データの形）。暫定は状態だけで決まる——止めない（#404）
QA_WORDED = QA_DONE.replace("A（業務部が回答）", "A（推奨案を暫定で採用。開発側の指示）")
assert QA_WORDED != QA_DONE
# 中間表現のどこからも指さない暫定の行
QA_PROVISIONAL_UNCITED = "Q-004,要求確定（決定表）,返品の受付期間は？,A: 7 日 / B: 14 日,A,理由,A（暫定で採用。業務部 2026-10-21 の指示）,spec/order.md,暫定反映,\n"
# 内部の Q&A 表（spec/qa-dev.csv）の行。中間表現から D- の番号で指せる（#339）
QA_INTERNAL_DONE = "D-001,仕様レビュー（Red Team）,取り消しの記録の保存先は,A: 同じ表 / B: 別の表,B,検索が速い,B（開発 2026-10-22）,spec/order.md,反映済み,\n"
QA_INTERNAL_OPEN = QA_INTERNAL_DONE.replace("B（開発 2026-10-22）,spec/order.md,反映済み", "未回答,—,確認中")
assert QA_INTERNAL_OPEN != QA_INTERNAL_DONE
# 起票したループの印つきの番号（#278）。共有の表と内部の表の両方を、中間表現から指せる
QA_MARKED = "Q-S-001,仕様レビュー（Red Team）,在庫が足りなければ？,A: 拒否する / B: 取り寄せ,A,理由,A（業務部が回答）,spec/order.md,反映済み,\n"
QA_INTERNAL_MARKED = QA_INTERNAL_DONE.replace("D-001,", "D-S-001,", 1)
assert QA_INTERNAL_MARKED != QA_INTERNAL_DONE
QA_OPEN = "Q-003,開発（#9）,期限切れは？,A: 拒否 / B: 受け付ける,A,理由,未回答,—,確認中,\n"

IR = {
    "spec_ir_version": 1,
    "title": "注文",
    "features": [
        {
            "id": "F-001", "title": "割引額を計算する", "source": ["spec/order.md"], "qa": ["Q-001"],
            "operation": {
                "id": "calc_discount", "method": "POST", "path": "/orders/discount",
                "input": {"rank": {"type": "string", "enum": ["silver", "gold"]}, "amount": {"type": "integer"}},
                "output": {"discount": {"type": "integer"}},
                "errors": ["INVALID_AMOUNT"],
            },
            "cases": [
                {"id": "F-001-C1", "title": "シルバーで 10000 円未満は割引なし",
                 "input": {"rank": "silver", "amount": 9999}, "expected": {"discount": 0}, "qa": ["Q-001"]},
                {"id": "F-001-C2", "title": "金額が負なら拒否する",
                 "input": {"rank": "gold", "amount": -1}, "error": "INVALID_AMOUNT", "qa": ["Q-002"]},
            ],
        },
        {
            "id": "F-002", "title": "注文を取り消せるか", "source": ["spec/order.md"], "qa": [],
            "operation": {
                "id": "can_cancel", "method": "GET", "path": "/orders/cancelable",
                "input": {"shipped": {"type": "boolean"}},
                "output": {"ok": {"type": "boolean"}},
            },
            "cases": [
                {"id": "F-002-C1", "title": "発送前なら取り消せる", "input": {"shipped": False}, "expected": {"ok": True}},
            ],
        },
    ],
}
SPEC = "# 注文\n\n割引と取り消し。\n"
# 試料の正本は版のディレクトリに置く（`references/versions.md`）
V1 = Path("docs") / "v1"
# 仕様レビューの記録（#1044）。列は references/spec-exit.md の「記録の表」
RECORD_HEAD = "回,日付,結果,条件2〜4,要求の行,決定表の行,テストケース,仕様の行,判断,機能\n"
PASSED_RECORD = RECORD_HEAD + "1,2026-11-01,抜けていない,満たさない,10,5,8,40,-,注文\n2,2026-11-02,抜けた,満たす,10,5,9,44,-,-\n"
V2 = Path("docs") / "v2"
IR_FILE = V1 / "spec" / "spec_ir.json"

# 正しい実装（陽性対照）
GOOD_IMPL = '''
def calc_discount(rank, amount):
    if amount < 0:
        return {"error": "INVALID_AMOUNT"}
    return {"discount": 0}


def can_cancel(shipped):
    return {"ok": not shipped}
'''
WRONG_IMPL = '''
def calc_discount(rank, amount):
    return {"discount": 1}


def can_cancel(shipped):
    return {"ok": shipped}
'''
NO_FUNCTION_IMPL = "VALUE = 1\n"
# 値は等しいが型が違う（`0.0 == 0`・`1 == True`）——`assertEqual` だけなら緑になる
WRONG_TYPE_IMPL = '''
def calc_discount(rank, amount):
    if amount < 0:
        return {"error": "INVALID_AMOUNT"}
    return {"discount": 0.0}


def can_cancel(shipped):
    return {"ok": int(not shipped)}
'''
# 逆向き——真偽値を integer の項目に返す（`False == 0`）
WRONG_BOOL_IMPL = '''
def calc_discount(rank, amount):
    if amount < 0:
        return {"error": "INVALID_AMOUNT"}
    return {"discount": False}


def can_cancel(shipped):
    return {"ok": not shipped}
'''

# ---- null を許す項目（#487）。入力・出力の両方に、enum の有る・無い項目を置く
NULLABLE_FEATURE = {
    "id": "F-003", "title": "ラベルを付ける", "source": ["spec/order.md"], "qa": [],
    "operation": {
        "id": "label_of", "method": "POST", "path": "/orders/label",
        "input": {"note": {"type": "string", "nullable": True},
                  "kind": {"type": "string", "enum": ["a", "b"], "nullable": True}},
        "output": {"label": {"type": "string", "nullable": True}, "score": {"type": "integer", "nullable": True},
                   "count": {"type": "integer"}},
    },
    "cases": [
        {"id": "F-003-C1", "title": "メモがあればラベルを付ける", "input": {"note": "x", "kind": "a"},
         "expected": {"label": "x", "score": 1, "count": 1}},
        {"id": "F-003-C2", "title": "メモが無ければラベル無し", "input": {"note": None, "kind": None},
         "expected": {"label": None, "score": None, "count": 0}},
    ],
}
NULLABLE_IMPL = GOOD_IMPL + '''

def label_of(note, kind):
    if note is None:
        return {"label": None, "score": None, "count": 0}
    return {"label": note, "score": 1, "count": 1}
'''
# null を許す整数の項目に真偽値を返す（`True == 1`）——null を許すことが、null でない値の型の検査まで外してはならない
NULLABLE_BOOL_IMPL = NULLABLE_IMPL.replace('"score": 1, "count": 1', '"score": True, "count": 1')
assert NULLABLE_BOOL_IMPL != NULLABLE_IMPL
# `nullable` を書かない基準の試料の生成物の sha256——#487 の前（412ca8f7）の `scaffold.py` が作ったもの。
# **null を許す書き方を足しても、書かない中間表現の生成物は 1 バイトも変えない**（既存の `scaffold/` を `--check` で古くしない）
BASE_SHA256 = {
    "scaffold/openapi.json": "bb382f3f88b73d433944f378b8151d8dfe27b18667cc03bfb40cb4635d2361d9",
    "scaffold/types.py": "0f2cde40b5bf6caa43177aee714f6bfafd0cf713cc9299e4b32457701fad268b",
    "scaffold/tests/test_f_001.py": "7b06b1bbf8f884ddd69c5e4959a31f5fc72983c93dc82c2e828a7bb29ceadb01",
    "scaffold/tests/test_f_002.py": "973acaf11ca2cd5880570b4ece56b275b2f5e6576656fe2ca2ec2556ba3aedf8",
}


def with_nullable(ir: dict) -> None:
    ir["features"].append(copy.deepcopy(NULLABLE_FEATURE))


def f3(ir: dict) -> dict:
    return ir["features"][2]


def unchanged_without_nullable(repo: Path) -> str | None:
    for rel, digest in BASE_SHA256.items():
        actual = hashlib.sha256((repo / rel).read_bytes()).hexdigest()
        if actual != digest:
            return f"{rel} が #487 の前の生成物と違う（{actual}）"
    return None


def nullable_shape(repo: Path) -> str | None:
    doc = json.loads((repo / "scaffold" / "openapi.json").read_text(encoding="utf-8"))
    schemas = doc["components"]["schemas"]
    expected = {
        "LabelOfInput": {"note": {"type": ["string", "null"]}, "kind": {"type": ["string", "null"], "enum": ["a", "b", None]}},
        "LabelOfOutput": {"label": {"type": ["string", "null"]}, "score": {"type": ["integer", "null"]},
                          "count": {"type": "integer"}},
    }
    for name, fields in expected.items():
        if schemas[name]["properties"] != fields:
            return f"OpenAPI の {name} が違う: {schemas[name]['properties']}"
    types = (repo / "scaffold" / "types.py").read_text(encoding="utf-8")
    for needle in ("    note: str | None", "    kind: Literal['a', 'b'] | None", "    label: str | None",
                   "    score: int | None", "    count: int\n"):
        if needle not in types:
            return f"types.py に {needle!r} が無い"
    # null を許す項目を持たない機能の Red テストには、null の扱いを足さない（基準の試料と同じバイト）
    if "NULLABLE" in (repo / "scaffold" / "tests" / "test_f_001.py").read_text(encoding="utf-8"):
        return "null を許す項目を持たない機能の Red テストに NULLABLE がある"
    test = (repo / "scaffold" / "tests" / "test_f_003.py").read_text(encoding="utf-8")
    return None if "NULLABLE = ('label', 'score')" in test else "Red テストが null を許す項目を名指ししていない"


def edit(fn: Callable[[dict], None]) -> Callable[[dict], dict]:
    def apply(ir: dict) -> dict:
        ir = copy.deepcopy(ir)
        fn(ir)
        return ir
    return apply


# ---- 呼ばれる機能（#609）。試料では F-001（割引の判定）を F-002 が呼ぶことにする
def called(callers) -> Callable[[dict], dict]:
    return edit(lambda ir: ir["features"][0].update(called_by=callers))


CALLED = called(["F-002"])
# v2 で呼ばれる機能だけ変える（呼ぶ F-002 は変えない）／呼ぶ機能も変える
V2_CALLED = {**copy.deepcopy(IR["features"][0]), "called_by": ["F-002"]}
V2_CALLED["cases"][0]["expected"] = {"discount": 300}
V2_CALLER = copy.deepcopy(IR["features"][1])
V2_CALLER["cases"][0]["title"] = "発送前なら取り消せる（割引を見直した後も）"
CALLERS_NOTICE = "F-001 は v2 で modify だが、呼ぶ機能（F-002）は v2 で変わっていない"


def callers_in_issue(repo: Path) -> str | None:
    body = (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")
    if "- 呼ぶ機能: `F-002` 注文を取り消せるか（" not in body:
        return "呼ばれる機能の本文に呼ぶ機能の行が無い"
    if body.index("- 呼ぶ機能:") > body.index("\n## 受入基準\n"):
        return "呼ぶ機能の行が ## 仕様 の節に無い"
    # 呼ばれない機能（入口）の本文には行を足さない
    other = (repo / "build" / "scaffold" / "issues" / "F-002.md").read_text(encoding="utf-8")
    return "呼ばれない機能の本文に呼ぶ機能の行がある" if "呼ぶ機能" in other else None


# ---- まとめた本文と依存の連鎖（#876）。3 機能の試料（F-003 は null を許す機能）
THREE = edit(with_nullable)
# F-002 が F-001 を、F-003 が F-002 を呼ぶ連鎖——{F-001, F-003} をまとめると依存が循環する
CHAIN = edit(lambda ir: (with_nullable(ir), f1(ir).update(called_by=["F-002"]),
                         ir["features"][1].update(called_by=["F-003"])))
BUNDLE_MARK = "<!-- spec-loop-bundle: {} -->"


def default_bodies(repo: Path, *extra: str) -> dict[str, str]:
    """同じ正本で `--bundle` を付けずに生成し直した本文（{ファイル名: 中身}）。生成は `repo` に書く。"""
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo), *extra],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return {p.name: p.read_text(encoding="utf-8") for p in sorted((repo / ISSUES).iterdir())}


def bundle_parts(body: str) -> list[str]:
    """まとめた本文の部分（区切りの `---` の行の後ろ）。"""
    return body.split("\n\n---\n\n")[1:]


def bundled(repo: Path) -> str | None:
    """`--bundle F-001,F-002` で 3 機能のうち 2 つをまとめた。"""
    files = sorted(p.name for p in (repo / ISSUES).iterdir())
    if files != ["F-003.md", "bundle-F-001-F-002.md", "issues.json", "proposals.md"]:
        return f"本文のファイルが違う: {files}"
    body = (repo / ISSUES / "bundle-F-001-F-002.md").read_text(encoding="utf-8")
    lines = body.splitlines()
    if lines[:2] != ["<!-- spec-loop-handoff: v3 -->", BUNDLE_MARK.format("F-001・F-002")]:
        return f"まとめた本文の先頭 2 行が印でない: {lines[:2]}"
    if "- `F-001` 割引額を計算する\n- `F-002` 注文を取り消せるか\n" not in body:
        return "まとめた本文に機能の一覧が無い"
    # Python の正本のまとめた本文は #2015 の前と同じ文面（生成器の無い言語だけ sha256 を言わない。#2015 の差分テストで見つけた）
    if "部分ごとに印・節・機能の指紋・Red テストの sha256 を持つ。" not in body:
        return "まとめた本文が部分の持つもの（指紋と Red テストの sha256）を前の文面で言わない"
    # 機能の一覧をタスクリストにしない——Issue の画面でチェックすると本文が書き換わり、parent-checklist.py の本文の一致が外れる
    if re.search(r"^\s*[-*+] \[[ xX]\]", body, flags=re.M):
        return "まとめた本文にタスクリストの行がある（チェックすると本文が変わる）"
    index = json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))
    expected = [{"features": ["F-001", "F-002"], "title": "F-001・F-002: 割引額を計算する／注文を取り消せるか", "change": "add",
                 "body": "bundle-F-001-F-002.md",
                 "red": ["TestF001.test_f_001_c1", "TestF001.test_f_001_c2", "TestF002.test_f_002_c1"]},
                {"feature": "F-003", "title": "F-003: ラベルを付ける", "change": "add", "body": "F-003.md",
                 "red": ["TestF003.test_f_003_c1", "TestF003.test_f_003_c2"]}]
    if index != expected:
        return f"issues.json が違う: {index}"
    # 部分は、機能 1 件の本文から 1 行目を外したものとバイトで一致する（指紋・sha256 が残る）——本文の後ろが、
    # 区切りの行と部分をこの順に並べたものとちょうど同じ
    single = default_bodies(repo)
    parts = [single[f"{fid}.md"].split("\n", 1)[1] for fid in ("F-001", "F-002")]
    tail = "".join(f"\n---\n\n{part}" for part in parts)
    if not body.endswith(tail) or not body[: -len(tail)].endswith("- `F-002` 注文を取り消せるか\n"):
        return "まとめた本文の部分が、機能 1 件の本文から 1 行目を外したものを区切りの行で並べたものと違う"
    if [p.split("\n", 1)[0] for p in bundle_parts(body)] != ["<!-- spec-loop-feature: F-001 -->", "<!-- spec-loop-feature: F-002 -->"]:
        return "部分の先頭が機能の印でない"
    merge_with_script(repo)
    for fid, part in zip(("F-001", "F-002"), parts):
        problem = fingerprint_matches(repo, part, fid, "build/merged")
        if problem:
            return problem
    return None


def bundle_keeps_others(repo: Path) -> str | None:
    """まとめた後も、まとめていない機能の本文・課題一覧（案）は既定と同じバイト。"""
    kept = {name: (repo / ISSUES / name).read_text(encoding="utf-8") for name in ("F-003.md", "proposals.md")}
    single = default_bodies(repo)
    for name, text in kept.items():
        if single[name] != text:
            return f"{name} が --bundle を付けない生成と違う"
    return None


def depends_written(repo: Path) -> str | None:
    """F-002 が F-001 を呼ぶ（CALLED）——F-002 の項目だけが `depends` を持つ。"""
    index = json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))
    found = {i.get("feature"): i.get("depends") for i in index}
    return None if found == {"F-001": None, "F-002": ["F-001"]} else f"issues.json の依存が違う: {index}"


def bundle_depends(repo: Path) -> str | None:
    """連鎖 F-003 → F-002 → F-001 で {F-002, F-003} をまとめた——まとめた項目が F-001 に依存し、組の中の依存は数えない。"""
    index = json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))
    found = [(i.get("feature") or i.get("features"), i.get("depends")) for i in index]
    return None if found == [("F-001", None), (["F-002", "F-003"], ["F-001"])] else f"issues.json の依存が違う: {found}"


def f1(ir: dict) -> dict:
    return ir["features"][0]


def cite_internal(ir: dict) -> None:
    # 共有の行も併せて指す——内部の行だけだと、層の判定を `all` にしても写した元が変わらない（#353 の狭いパス）
    ir["features"][1]["qa"] = ["D-001", "Q-001"]


def cite_marked(ir: dict) -> None:
    # 前の形の番号（Q-001）も併せて指し、表の並びを見る
    ir["features"][1]["qa"] = ["D-S-001", "Q-S-001", "Q-001"]


def marked_in_issue(repo: Path) -> str | None:
    body = (repo / "build" / "scaffold" / "issues" / "F-002.md").read_text(encoding="utf-8")
    order = ("Q-001", "Q-S-001", "D-S-001")  # 共有の表が先・前の形の番号が先（`check-qa-csv.py` の `number_order`）
    missing = [no for no in order if f"| {no} |" not in body]
    if missing:
        return f"Issue の本文に印つきの Q&A（{', '.join(missing)}）が載っていない"
    if [body.index(f"| {no} |") for no in order] != sorted(body.index(f"| {no} |") for no in order):
        return f"Issue の本文の Q&A が {' → '.join(order)} の順に並んでいない"
    # 印つきの D- も内部の層と読む——読まなければ写した元に内部の表が出ない
    return None if "`build/merged/spec/qa-dev.csv`" in body else "印つきの内部の番号を内部の層と読んでいない"


def internal_in_issue(repo: Path) -> str | None:
    body = (repo / "build" / "scaffold" / "issues" / "F-002.md").read_text(encoding="utf-8")
    if "| D-001 |" not in body:
        return "Issue の本文に内部の Q&A（D-001）が載っていない"
    # 写した元にも内部の表を挙げる——共有の表だけを挙げると、dev-loop がそこを引いて D-001 を見つけられない（#339）
    if "`build/merged/spec/qa-dev.csv`" not in body:
        return "Issue の本文が内部の表を写した元に挙げていない"
    # 共有の行（Q-001）しか指さない機能は、内部の表を挙げない——層の判定を外すと全部の Issue に出る（#353）
    shared = (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")
    return "共有の Q&A しか指さない Issue が内部の表を写した元に挙げている" if "qa-dev.csv" in shared else None


# ---- 作らないもの（#851）。範囲の文書の「範囲の外」の節の行を、中間表現の out_of_scope で機能に結びつける
SCOPE_ROWS = ("| ディスクがいっぱい | 失敗を見せる | 既定の線 |",
              "| 外貨での割引 | 円だけで受ける | Q-001。次の版の候補 |",
              "| 取り消しの通知が届かない | 記録を残す | 既定の線 |",
              "- 割引の端数を利用者ごとに変える（原則: 一律に切り捨て。既定の線）",
              "- 取り消しの理由を選ばせる（次の版の候補）")
SCOPE_HEADER = "| 場面 | 原則 | 根拠 |\n| --- | --- | --- |"
SCOPE_MD = ("# 範囲\n\n## 線\n\n既定の線\n\n## 範囲の外\n\n" + SCOPE_HEADER + "\n" + "\n".join(SCOPE_ROWS[:3])
            + "\n\n" + SCOPE_ROWS[3] + "\n\n### 補足\n\n" + SCOPE_ROWS[4]
            + "\n\n## 付録\n\n" + SCOPE_HEADER + "\n| 付録の行 | 原則 | 根拠 |\n")
SCOPE_SPEC = {"order.md": SPEC, "scope.md": SCOPE_MD}
NOT_BUILT_NONE = "この機能に関わるとして写した{}は無い（無いことは、ほかのものを作ってよいという意味ではない）。"
NO_BUDGET = ("要求なし——この Issue は性能の要求（数字のある予算）を渡していない。"
             "速さのための最適化（キャッシュ・並列化・索引の追加など）をしない。最適化は、計測で予算を超えたと示せたときだけ。")
COPIED = "（範囲の文書 `build/merged/spec/scope.md` の「範囲の外」の節から、原文のまま写した。）"


def out_of_scope(f001, f002=None) -> Callable[[dict], dict]:
    def apply(ir: dict) -> None:
        f1(ir)["out_of_scope"] = f001
        if f002 is not None:
            ir["features"][1]["out_of_scope"] = f002
    return edit(apply)


# F-001 は並びを範囲の文書と変えて挙げる（本文は範囲の文書の順）。F-002 は小見出しの下の箇条書きの候補だけ
OUT_OF_SCOPE_IR = out_of_scope([SCOPE_ROWS[3], SCOPE_ROWS[1], SCOPE_ROWS[0]], [SCOPE_ROWS[4]])


def not_built_section(body: str) -> str:
    if "\n## 作らないもの\n\n" not in body:
        return "（作らないものの節が無い）"
    return body.split("\n## 作らないもの\n\n", 1)[1].split("\n\n## 仕様の穴を見つけたら\n", 1)[0]


PIPELESS_SCOPE_MD = "# 範囲\n\n## 範囲の外\n\n場面 | 原則\n--- | ---\n外貨 | 円だけ\n"


def pipeless_copied(repo: Path) -> str | None:
    section = not_built_section(bodies(repo)["F-001"])
    return None if "### 範囲の外\n\n場面 | 原則\n--- | ---\n外貨 | 円だけ\n\n" + COPIED in section else f"先頭の | の無い表の行に見出しが付かない: {section}"


def not_built_added_in_v2(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは out_of_scope を足した機能だけのはず: {list(found)}"
    problem = body_has(found["F-001"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-001-C1` | 回帰 |",
                                        "| `F-001-C2` | 回帰 |"), "out_of_scope を足した変更")
    if problem:
        return problem
    section = not_built_section(found["F-001"])
    return None if f"{SCOPE_HEADER}\n{SCOPE_ROWS[0]}\n\n{COPIED}" in section else f"v2 の本文の作らないものに行が無い: {section}"


def not_built_copied(repo: Path) -> str | None:
    found = bodies(repo)
    head = "受入基準に結びつかないものを作らない。下に挙げたものは、この機能では作らない。"
    budget = f"### 性能予算\n\n{NO_BUDGET}"
    expected = {
        "F-001": "\n\n".join([head, "### 範囲の外", f"{SCOPE_HEADER}\n{SCOPE_ROWS[0]}", SCOPE_ROWS[3], COPIED,
                              "### 次の版の候補", f"{SCOPE_HEADER}\n{SCOPE_ROWS[1]}", COPIED, budget]),
        "F-002": "\n\n".join([head, "### 範囲の外", NOT_BUILT_NONE.format("範囲の外の行"),
                              "### 次の版の候補", SCOPE_ROWS[4], COPIED, budget]),
    }
    for fid, want in expected.items():
        got = not_built_section(found[fid])
        if got != want:
            return f"{fid} の作らないものの節が違う:\n{got}\n---- 期待:\n{want}"
    # 挙げていない行（範囲の外の節の行・節の外の行）は、どの本文にも写らない
    for fid, body in found.items():
        for stray in (SCOPE_ROWS[2], "付録の行"):
            if stray in body:
                return f"{fid} の本文に挙げていない行 {stray!r} がある"
    return None


# ---- Red テストにしない受入基準（#1301）。関数で表せないケースを、中間表現の acceptance で受入基準として Issue に載せる
ACC_HEADER = "| テストケース | 内容 | 期待 |\n| --- | --- | --- |"
ACC_ROWS = ("| F1-1 | シルバーで 9999 円 | 割引なし |",
            "| F1-2 | 金額が負 | 拒否する |",
            "| F1-3 | 確定を 2 回押す（画面） | 注文は 1 件だけ作られる |",
            "| F1-4 | 同時に在庫を取る | 売り越さない |")
ACC_FREE = "- 確定ボタンを 2 回押しても 1 件だけ作る"
# 数えない表（見出しがテストケースの表でない。Q&A・決定表の行の番号を並べた表）と、番号でない先頭のセルの表を含める
ACC_SPEC = ("# 注文\n\n割引と取り消し。\n\n" + ACC_HEADER + "\n" + "\n".join(ACC_ROWS)
            + "\n\n## 別の表\n\n| No | 内容 |\n| --- | --- |\n| F1-9 | 数えない |\n\n" + ACC_FREE + "\n")
ACC_FILES = {"order.md": ACC_SPEC}
# 数えないファイル: `.md` でないファイルの表と、形式検査のモデル（`spec/formal/`）の表
ACC_STRAYS = {str(V1 / "spec" / "memo.txt"): ACC_HEADER + "\n| F1-8 | 数えない |\n",
              str(V1 / "spec" / "formal" / "stock" / "README.md"): ACC_HEADER + "\n| F1-7 | 数えない |\n"}
ACC_INTRO = ("下に挙げた仕様のケースは、関数の 1 回の呼び出しでは表せず、**Red テストにしていない**。**これも受入基準である**——"
             "上の Red テストがすべて緑でも、この行を確かめたことにならない。実装して自分で確かめる。確かめる手段が無いなら、"
             "弱い検査で代えずに、dev-loop の縮退の線のとおり BLOCKED として報告する。")
ACC_COPIED = "（中間表現の機能の `acceptance` が挙げた行を、機能の `source` の仕様の原文から、原文のまま写した。）"
ACC_HEADING = "### Red テストにしない受入基準"
ACC_COUNT = "仕様のテストケース 4 件のうち、Red テスト {} 件・受入基準 {} 件・どちらにも無い {} 件"
# #1562: 外したケース（中間表現の最上位の `excluded`）を書いたときの内訳と、止まるときの行
EXC_COUNT = "仕様のテストケース 4 件のうち、Red テスト {} 件・受入基準 {} 件・外した {} 件・どちらにも無い {} 件"
EXC_REASON = "試料で外す（利用者と決めた）"
UNCOVERED_STOP = "仕様のテストケースが中間表現に揃っていない。生成しない"
# 生成した後に、仕様のテストケースの表に 1 行足す（#1562 の再現の形——中間表現は書き起こし直さない）
ADDED_ROW = "| F1-5 | 後から足したケース | 返す |"


def add_spec_row(repo: Path) -> None:
    path = repo / V1 / "spec" / "order.md"
    text = path.read_text(encoding="utf-8")
    assert text.count(ACC_ROWS[3]) == 1
    path.write_text(text.replace(ACC_ROWS[3], ACC_ROWS[3] + "\n" + ADDED_ROW), encoding="utf-8")


def add_row_and_break(repo: Path) -> None:
    """仕様に 1 行足し、置いてある `scaffold/` も手で壊す——`--check` が取りこぼしと古さを両方出すか（#1562 の CR2-2）。"""
    add_spec_row(repo)
    path = repo / "scaffold" / "openapi.json"
    path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")


def excluded_inert(repo: Path) -> str | None:
    """`excluded` の理由と並びを変えて作り直しても、`scaffold/` と Issue の本文が 1 バイトも変わらない（機能のオブジェクトの外。#1562）。"""
    def snapshot() -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and ("scaffold" in p.parts)}
    before = snapshot()
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    ir["excluded"] = [{"ref": item["ref"], "reason": "別の理由に書き換えた"} for item in reversed(ir["excluded"])]
    path.write_text(json.dumps(ir, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return f"excluded を書き換えた作り直しが通らない: {proc.stdout}{proc.stderr}"
    return None if snapshot() == before else "excluded を書き換えたら scaffold/ か Issue の本文が変わった"


def excluded_empty_inert(repo: Path) -> str | None:
    """`excluded: []` の生成と、キーを消した生成で `scaffold/` と Issue の本文が同じ（#1562）。"""
    before = {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and "scaffold" in p.parts}
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    del ir["excluded"]
    path.write_text(json.dumps(ir, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)],
                          capture_output=True, text=True)
    after = {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and "scaffold" in p.parts}
    if proc.returncode != 0:
        return f"excluded を消した生成が通らない: {proc.stdout}{proc.stderr}"
    return None if before == after else "excluded: [] とキーの無い生成で scaffold/ か Issue の本文が違う"


def accepting(refs=(), acceptance=None, f002_ref=None, f002_acceptance=None, excluded=None) -> Callable[[dict], dict]:
    """F-001 のケースに順に ref を書き、acceptance を書く。F-002 のケースにも ref・acceptance を書ける。
    excluded（#1562）: 番号の並びなら、最上位の `excluded` にその番号を試料の理由で挙げる（並び以外はそのまま置く——形の試料）。"""
    def apply(ir: dict) -> None:
        if excluded is not None:
            ir["excluded"] = ([{"ref": ref, "reason": EXC_REASON} for ref in excluded]
                              if isinstance(excluded, tuple) else excluded)
        for case, ref in zip(f1(ir)["cases"], refs):
            case["ref"] = ref
        if acceptance is not None:
            f1(ir)["acceptance"] = acceptance
        if f002_ref is not None:
            ir["features"][1]["cases"][0]["ref"] = f002_ref
        if f002_acceptance is not None:
            ir["features"][1]["acceptance"] = f002_acceptance
    return edit(apply)


def accepted_section(body: str) -> str | None:
    if f"\n{ACC_HEADING}\n\n" not in body:
        return None
    return body.split(f"\n{ACC_HEADING}\n\n", 1)[1].split("\n\n## Red テスト\n", 1)[0]


def acceptance_copied(repo: Path) -> str | None:
    found = bodies(repo)
    # F-001 は並びを仕様の順と変えて挙げる——本文は acceptance の順。表の行には表の見出し、表でない行には見出しを付けない
    want = "\n\n".join([ACC_INTRO, f"{ACC_HEADER}\n{ACC_ROWS[3]}\n{ACC_ROWS[2]}", ACC_FREE, ACC_COPIED])
    got = accepted_section(found["F-001"])
    if got != want:
        return f"F-001 の Red テストにしない受入基準が違う:\n{got}\n---- 期待:\n{want}"
    # 受入基準の節の中（Red テストの表の後ろ・`## Red テスト` の前）にあり、節は 7 つのまま
    body = found["F-001"]
    if not (body.index("| `F-001-C2` |") < body.index(ACC_HEADING) < body.index("\n## Red テスト\n")):
        return "小見出しが受入基準の表と `## Red テスト` の間に無い"
    if sum(1 for line in body.splitlines() if line.startswith("## ")) != 7:
        return "本文の節が 7 つでない"
    if ACC_HEADING in found["F-002"]:
        return "acceptance を持たない F-002 の本文に小見出しがある"
    return None


def acceptance_absent(repo: Path) -> str | None:
    for fid, body in bodies(repo).items():
        if ACC_HEADING in body or "Red テストにしていない" in body:
            return f"acceptance を書かない {fid} の本文に小見出しがある"
        if "\n\n## 受入基準\n\n" not in body or "\n\n## Red テスト\n\n" not in body:
            return f"{fid} の本文の節が揃っていない"
    return None


def acceptance_added_in_v2(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは acceptance を足した機能だけのはず: {list(found)}"
    problem = body_has(found["F-001"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-001-C1` | 回帰 |", "| `F-001-C2` | 回帰 |"),
                       "acceptance を足した変更")
    if problem:
        return problem
    section = accepted_section(found["F-001"])
    return None if section and f"{ACC_HEADER}\n{ACC_ROWS[2]}\n\n{ACC_COPIED}" in section else f"v2 の本文の小見出しに行が無い: {section}"


def acceptance_not_in_removal(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-002"]:
        return f"本文を作るのは消した機能だけのはず: {list(found)}"
    return "撤去の本文に acceptance の小見出しがある" if ACC_HEADING in found["F-002"] else None


def acceptance_dot_source(repo: Path) -> str | None:
    section = accepted_section(bodies(repo)["F-001"])
    return None if section and f"{ACC_HEADER}\n{ACC_ROWS[2]}\n\n{ACC_COPIED}" in section else f"./ を含む source の行に表の見出しが付かない: {section}"


FOLDED_SOURCE_CASE = "受入基準: source が大文字小文字だけ違う綴りでも表の見出しが付く"


def acceptance_folded_source(repo: Path) -> str | None:
    section = accepted_section(bodies(repo)["F-001"])
    return None if section and f"{ACC_HEADER}\n{ACC_ROWS[2]}\n\n{ACC_COPIED}" in section else f"大文字小文字だけ違う source の行に表の見出しが付かない: {section}"


def acceptance_unnumbered(repo: Path) -> str | None:
    section = accepted_section(bodies(repo)["F-001"])
    return None if section and f"{ACC_INTRO}\n\n{ACC_FREE}\n\n{ACC_COPIED}" in section else f"番号の無い行が写っていない: {section}"


# ---- 画面でも確かめる印（#2141）。Red テストにしたケースのうち、画面の部分が残るものを本文の別の小見出しに出す
SCR_HEADING = "### 画面でも確かめる受入基準"
SCR_INTRO = ("下に挙げた仕様のケースは、**画面でも確かめる**。{0}は関数の呼び出しを見るだけで、画面が渡す値・返った値の見せ方・画面の操作を見ない。"
             "**これも受入基準である**——{0}がすべて通っても、下の行を画面で確かめたことにならない。"
             "実装して、画面を通して確かめる（画面を操作するテストか、動かした画面で）。確かめる手段が無いなら、弱い検査で代えずに、dev-loop の縮退の線のとおり BLOCKED として報告する。")
SCR_TABLE = "| 仕様の番号 | ケース | 確かめること |\n| --- | --- | --- |"
SCR_COPIED = "（中間表現のケースか決定表の行の `also` が `screen` を挙げたもの。仕様の行は、仕様の原文から、原文のまま写した。）"
SCR_COUNT = "仕様のテストケース 4 件のうち、Red テスト {} 件（うち画面でも確かめる {} 件）・受入基準 {} 件・どちらにも無い {} 件"
SCR_TITLES = tuple(case["title"] for case in IR["features"][0]["cases"])
# テストケースの表より前に、同じ番号を先頭のセルに持つ別の表がある仕様（印の番号が引く行は、テストケースの表の行）
SCR_SPEC_TWICE = ACC_SPEC.replace("割引と取り消し。\n", "割引と取り消し。\n\n| No | 担当 |\n| --- | --- |\n| F1-1 | 営業部 |\n")
assert SCR_SPEC_TWICE != ACC_SPEC


def screened(refs, marks, acceptance=None, value=("screen",), excluded=None) -> Callable[[dict], dict]:
    """F-001 のケースに順に ref を書き（None なら書かない）、`marks` の位置のケースに `also` を置く（`value` は組なら配列にし、ほかはそのまま——形の試料）。"""
    def apply(ir: dict) -> None:
        if excluded is not None:
            ir["excluded"] = [{"ref": ref, "reason": EXC_REASON} for ref in excluded]
        for index, (case, ref) in enumerate(zip(f1(ir)["cases"], refs)):
            if ref is not None:
                case["ref"] = ref
            if index in marks:
                case["also"] = list(value) if isinstance(value, tuple) else value
        if acceptance is not None:
            f1(ir)["acceptance"] = acceptance
    return edit(apply)


def screen_part(body: str) -> str | None:
    if f"\n{SCR_HEADING}\n\n" not in body:
        return None
    return re.split(r"\n\n##", body.split(f"\n{SCR_HEADING}\n\n", 1)[1], maxsplit=1)[0]


def screen_is(rows: str, spec_rows: str, tests: str = "上の Red テスト", fid: str = "F-001") -> Callable[[Path], str | None]:
    """`fid` の本文の小見出しの中身が、表 `rows` と仕様の行 `spec_rows` のとおり。"""
    def post(repo: Path) -> str | None:
        want = "\n\n".join([SCR_INTRO.format(tests), f"{SCR_TABLE}\n{rows}", spec_rows, SCR_COPIED])
        got = screen_part(bodies(repo)[fid])
        return None if got == want else f"{fid} の画面でも確かめる受入基準が違う:\n{got}\n---- 期待:\n{want}"
    return post


def screen_copied(repo: Path) -> str | None:
    problem = screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{ACC_ROWS[0]}")(repo)
    if problem:
        return problem
    found = bodies(repo)
    body = found["F-001"]
    # 印のあるケースは Red テストの表からも消えず、小見出しは表の後ろ・Red テストにしない受入基準の前にある
    if not (body.index(f"| `F-001-C1` | 追加 | {SCR_TITLES[0]} | `") < body.index("| `F-001-C2` |") < body.index(SCR_HEADING) < body.index(ACC_HEADING)
            < body.index("\n## Red テスト\n")):
        return "Red テストの表・画面・Red テストにしない受入基準の並びが違う"
    if sum(1 for line in body.splitlines() if line.startswith("## ")) != 7:
        return "本文の節が 7 つでない"
    return "印の無い F-002 の本文に小見出しがある" if SCR_HEADING in found["F-002"] else None


def no_screen(repo: Path) -> str | None:
    return next((f"{fid} の本文に画面の小見出しがある" for fid, body in bodies(repo).items() if SCR_HEADING in body), None)


def screen_added_in_v2(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは印を足した機能だけのはず: {list(found)}"
    return (body_has(found["F-001"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-001-C1` | 回帰 |", "| `F-001-C2` | 回帰 |"), "印を足した変更")
            or screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{ACC_ROWS[0]}")(repo))


def screen_not_in_removal(repo: Path) -> str | None:
    found = bodies(repo)
    return no_screen(repo) if list(found) == ["F-002"] else f"本文を作るのは消した機能だけのはず: {list(found)}"


# 決定表の行 R-F2 の本物の行と見出し。`TABLE_SPEC` の前に、番号が同じで仕様でない行（コードブロック・HTML コメントの中）を置いた仕様
SCR_TABLE_HEAD = "| 行 | ランク | 金額 | 割引 |\n| --- | --- | --- | --- |"
SCR_R2 = "| R-F2 | silver | 10000 以上 | 300 |"
SCR_DECOYS = ("```\n| 行 | 例 |\n| --- | --- |\n| R-F2 | 書き方の例 |\n```\n\n<!-- 消した表\n| 行 | 旧 |\n| --- | --- |\n| R-F2 | 廃止 |\n-->\n\n")
SCR_OTHER_HEAD = "| 行 | 担当 |\n| --- | --- |"
SCR_OTHER = f"{SCR_OTHER_HEAD}\n| R-F2 | 営業 |\n\n"
SCR_RULE = "| R-F2 | 決定表の行 | 下の仕様の行 |"
SCR_SEVERAL = "同じ番号の行が仕様に 2 つ以上あり、番号だけでは決まらないので全部を写した（この機能のケース・決定表の行を見る）: "
SCR_MISSING = "機能の `source` の仕様の表の先頭の列に、この番号の行が見つからない（仕様の全体をその番号で引く）: "
SCR_MOVED = "前の版から仕様の行が変わった番号（Red テストが `回帰` のままでも、画面は作り直しうる）: "
SCR_ROW_V2 = ACC_ROWS[0].replace("割引なし", "割引なし。「対象外です」と出す")


# テストケースの表が `source` の外にあり、`source` には番号を挙げる対応表だけがある仕様（対応表の行を、番号の行と読まない）
SCR_OUTSIDE = {"order.md": SPEC + "\n| 要件 | 対応するテストケース |\n| --- | --- |\n| 割引の表示 | F1-1 |\n| 拒否 | F1-2 |\n",
               "tests.md": f"{ACC_HEADER}\n" + "\n".join(ACC_ROWS) + "\n"}


def screen_moved_v2(repo: Path) -> str | None:
    text = (repo / ISSUES / "proposals.md").read_text(encoding="utf-8")
    if "`F-001`" not in text:
        return f"印のある行の変わった機能が課題一覧（案）に無い: {text[:600]}"
    return screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{SCR_ROW_V2}\n\n{SCR_MOVED}F1-1")(repo)


def screen_piped(ir: dict) -> None:
    """ケースを番号の逆順に並べ、題に `|` を置く——表はケースの番号の順で、セルを崩さない。"""
    feature = f1(ir)
    for case, ref in zip(feature["cases"], ("F1-1", "F1-2")):
        case.update(ref=ref, also=["screen"], title=f"a|b {ref}")
    feature["cases"].reverse()
    feature["acceptance"] = [ACC_ROWS[2], ACC_ROWS[3]]


def marked_f002(ir: dict) -> None:
    ir["features"][1]["cases"][0].update(ref="F1-3", also=["screen"])
    ir["excluded"] = [{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-4")]


def marked_trace(value) -> Callable[[dict], None]:
    def apply(ir: dict) -> None:
        ir["features"][2]["cases"][1].update(ref="F1-4", also=value)
        ir["excluded"] = [{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-3")]
    return apply


# ---- 環境の仮定（#1951）。機能が指す形式検査の対象の記録の `環境の仮定` を、Issue の本文の受入基準の中の小見出しに写す
ENV_HEADING = "### 環境の仮定（形式検査が前提にしたこと）"
ENV_RECORD = "# stock-reserve\n\n結果: 反例あり（売り越し）\n\n| 項目 | 内容 |\n| --- | --- |\n| 置いた前提 | 在庫は 1 種類 |\n| 環境の仮定 | {} |\n"
ENV_VALUE = "`原子性` 在庫の確認と引き当ては 1 つのトランザクションで起きる、`並行の数` 同じ品目を触る書き手は 2 まで"
ENV_FILE = str(V1 / "spec" / "formal" / "stock-reserve" / "README.md")


def env_files(value: str | None) -> dict[str, str]:
    """記録に `環境の仮定` の行を置く（None なら行ごと置かない）。"""
    text = ENV_RECORD.format(value) if value is not None else ENV_RECORD.split("| 環境の仮定")[0]
    return {ENV_FILE: text}


def env_formal(ir: dict) -> None:
    """F-001 が `stock-reserve` の記録を指す。"""
    f1(ir)["formal"] = ["stock-reserve"]


def env_target_line(name: str) -> str:
    """対象ごとの見出し行（本体の `env_section` が対象の名前と記録のパスを添える行。`references/handoff-issue.md` の「対象ごとに、対象の名前と記録のパスを添える」）。"""
    return f"形式検査の対象 `{name}`（`build/merged/spec/formal/{name}/README.md` の `環境の仮定`）:"


# 小見出しの下に書くこと（`references/handoff-issue.md` の「環境の仮定」の 2 つ目の箇条——これも受入基準・未証明・BLOCKED）
ENV_INTRO_NEEDLES = ("**これも受入基準である**", "「未証明」として", "手段が無いだけなら BLOCKED として報告する")


def env_copied(repo: Path) -> str | None:
    found = bodies(repo)
    body = found["F-001"]
    want = [ENV_HEADING, env_target_line("stock-reserve"), "- `原子性`: 在庫の確認と引き当ては 1 つのトランザクションで起きる",
            "- `並行の数`: 同じ品目を触る書き手は 2 まで", "（機能が指す形式検査の対象の記録の `環境の仮定` を、そのまま写した。）", *ENV_INTRO_NEEDLES]
    for needle in want:
        if needle not in body:
            return f"F-001 の本文に {needle!r} が無い"
    if not (body.index("| `F-001-C2` |") < body.index(ENV_HEADING) < body.index("\n## Red テスト\n")):
        return "小見出しが受入基準の中（Red テストの前）に無い"
    if sum(1 for line in body.splitlines() if line.startswith("## ")) != 7:
        return "本文の節が 7 つでない"
    if "stock-reserve" in found["F-002"] or ENV_HEADING in found["F-002"]:
        return "formal を持たない F-002 の本文に小見出しがある"
    # 機能の指紋は `formal` を含む機能のオブジェクトから作り、dev-loop の写しと一致する（狭いパス R3）
    merge_with_script(repo)
    return fingerprint_matches(repo, body, "F-001", "build/merged")


ENV_OTHER = "stock-empty"
ENV_OTHER_FILE = str(V1 / "spec" / "formal" / ENV_OTHER / "README.md")


def env_two_targets(ir: dict) -> None:
    """F-001 が仮定の無い対象（`なし`）を先に、仮定のある対象を後に指す（2 パス目 F3）。"""
    f1(ir)["formal"] = [ENV_OTHER, "stock-reserve"]


def env_two_copied(repo: Path) -> str | None:
    """仮定の無い対象が先にあっても、後ろの対象の仮定を写す。仮定の無い対象の見出し行は書かない。"""
    body = bodies(repo)["F-001"]
    for needle in (env_target_line("stock-reserve"), "- `原子性`: 在庫の確認と引き当ては 1 つのトランザクションで起きる"):
        if needle not in body:
            return f"後ろの対象の {needle!r} が無い（仮定の無い対象で止まった）"
    return f"仮定の無い対象 {ENV_OTHER} の見出し行がある" if env_target_line(ENV_OTHER) in body else None


ENV_THIRD = "stock-ship"
ENV_THIRD_FILE = str(V1 / "spec" / "formal" / ENV_THIRD / "README.md")
# 2 つ目の対象の仮定は、種類の名前の逆順に並べる（記録の並びのまま写すことを、並べ替えの変異と区別するため）
ENV_THIRD_VALUE = "`並行の数` 出荷を確定する書き手は 1 つ、`原子性` 在庫の減算と出荷の記録は 1 つのトランザクションで起きる"


def env_both_targets(ir: dict) -> None:
    """F-001 が、どちらも仮定を持つ 2 つの対象を指す（当て直し N1）。"""
    f1(ir)["formal"] = ["stock-reserve", ENV_THIRD]


def env_both_copied(repo: Path) -> str | None:
    """2 つの対象の見出し行と仮定を、指した順・記録の並びのまま、どちらも写す。"""
    body = bodies(repo)["F-001"]
    order = [env_target_line("stock-reserve"), "- `原子性`: 在庫の確認と引き当ては 1 つのトランザクションで起きる", "- `並行の数`: 同じ品目を触る書き手は 2 まで",
             env_target_line(ENV_THIRD), "- `並行の数`: 出荷を確定する書き手は 1 つ", "- `原子性`: 在庫の減算と出荷の記録は 1 つのトランザクションで起きる"]
    for needle in order:
        if body.count(needle) != 1:
            return f"F-001 の本文の {needle!r} が {body.count(needle)} 回（1 回のはず）"
    places = [body.index(needle) for needle in order]
    return None if places == sorted(places) else f"対象か仮定の並びが記録と違う: {places}"


def env_trace_and_feature(ir: dict) -> None:
    """F-003 の機能の `formal` とトレースのケースの `formal` が同じ対象を指す（2 パス目 F4）。"""
    ir["features"][2]["formal"] = ["stock-reserve"]


def env_once(repo: Path) -> str | None:
    """機能とトレースで同じ対象を指しても、対象の見出しと仮定は 1 度だけ写す（`spec-ir.md` の「二重に書かない」）。"""
    body = bodies(repo)["F-003"]
    for needle in (env_target_line("stock-reserve"), "- `原子性`: 在庫の確認と引き当ては 1 つのトランザクションで起きる"):
        if body.count(needle) != 1:
            return f"F-003 の本文の {needle!r} が {body.count(needle)} 回（1 回のはず）"
    return None


def env_absent(repo: Path) -> str | None:
    for fid, body in bodies(repo).items():
        if ENV_HEADING in body or "環境の仮定" in body:
            return f"環境の仮定を持たない {fid} の本文に小見出しがある"
    return None


def env_same_bytes(repo: Path) -> str | None:
    """`formal` を書いた仮定の無い対象（`なし`）の本文は小見出しを持たず、`formal` を書かない本文と、機能の指紋の行だけが違う。

    同じ正本で F-001 の `formal` を外して生成し直し、本文を行ごとに比べる（狭いパス R1——小見出しが無いことだけでは、ほかの行が増えても通る）。"""
    problem = env_absent(repo)
    if problem:
        return problem
    with_formal = bodies(repo)
    merge_with_script(repo)
    problem = fingerprint_matches(repo, with_formal["F-001"], "F-001", "build/merged")
    if problem:
        return problem
    ir_path = repo / IR_FILE
    ir = json.loads(ir_path.read_text(encoding="utf-8"))
    for feature in ir["features"]:
        feature.pop("formal", None)
    ir_path.write_text(json.dumps(ir, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    without = default_bodies(repo)
    if sorted(bodies(repo)) != sorted(with_formal):
        return f"formal を外した生成の本文の並びが違う: {sorted(bodies(repo))}"
    for fid, body in with_formal.items():
        old, new = without[f"{fid}.md"].splitlines(), body.splitlines()
        if len(old) != len(new):
            return f"{fid}: formal を外した本文と行の数が違う（{len(old)} と {len(new)}）"
        differ = [new[i] for i in range(len(new)) if old[i] != new[i]]
        expect = 1 if fid == "F-001" else 0
        if len(differ) != expect or any("機能の指紋" not in line for line in differ):
            return f"{fid}: formal を外した本文と、機能の指紋の行のほかも違う: {differ}"
    return None


def env_copied_v2(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは formal を足した機能だけのはず: {list(found)}"
    return None if "- `原子性`:" in found["F-001"] and ENV_HEADING in found["F-001"] else "v2 の本文に環境の仮定が無い"


def env_not_in_removal(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-002"]:
        return f"本文を作るのは消した機能だけのはず: {list(found)}"
    return "撤去の本文に環境の仮定の小見出しがある" if ENV_HEADING in found["F-002"] else None


def env_trace_target(repo: Path) -> str | None:
    """トレースのケースの `formal` が指す対象も、機能の対象に数える。"""
    found = bodies(repo)
    if ENV_HEADING in found["F-001"]:
        return "指していない F-001 の本文に小見出しがある"
    body = found["F-003"]
    return None if ENV_HEADING in body and "- `原子性`:" in body else "F-003 の本文にトレースの対象の環境の仮定が無い"


# ---- 参考資料（#951）。重ね合わせた全体の requirements/ の図・モックを、中間表現の refs で機能に結びつける
REF_FLOW = "requirements/flows/受注.svg"
REF_MOCK = "requirements/mocks/注文.html"
REF_FILES = {str(V1 / REF_FLOW): "<svg xmlns='http://www.w3.org/2000/svg'><text>受注</text></svg>\n",
             str(V1 / REF_MOCK): "<html><body>注文の画面</body></html>\n"}
# 本文の文言（本体の `REFS_NOT_CRITERIA`・`REFS_NONE` が本文に書くもの——`refs_copied` と `body_traceable` が本文とバイトで比べる）
REFS_NOTE = ("**参考資料は受入基準ではない**——受入基準は上の Red テストの表である。参考資料（UI モック・業務フロー・画面遷移の図など）は、"
             "見た目・配置・機能どうしのつながりを読むためのもの。参考資料が Red テスト・仕様の原文と食い違うと読めたら、"
             "実装で決めず、仕様の穴として Q&A 表に起票する（下の「仕様の穴を見つけたら」）。")
REFS_NONE_TEXT = "この機能に結びつけた参考資料（中間表現の `refs`）は無い。"
REFS_INDEX_FILE = "scaffold/refs/index.md"


def refs(f001, f002=None) -> Callable[[dict], dict]:
    def apply(ir: dict) -> None:
        f1(ir)["refs"] = f001
        if f002 is not None:
            ir["features"][1]["refs"] = f002
    return edit(apply)


# F-001 はモックを先に（並びは中間表現の順）。F-002 は参照を持たない
REFS_IR = refs([REF_MOCK, REF_FLOW])


def refs_section(body: str) -> str:
    if "\n## 参考資料\n\n" not in body:
        return "（参考資料の節が無い）"
    return body.split("\n## 参考資料\n\n", 1)[1].split("\n\n## 作らないもの\n", 1)[0]


def ref_line(rel: str) -> str:
    return f"- `build/merged/{rel}`（写し: `scaffold/refs/{rel}`）"


def refs_copied(repo: Path) -> str | None:
    found = bodies(repo)
    tail = "（`build/merged/` は上の `## 仕様` のコマンドで作る。写しは `scaffold/` の契約で、正本と開発のリポジトリが別でも `scaffold/` を写せば届く。）"
    expected = {"F-001": "\n\n".join([REFS_NOTE, ref_line(REF_MOCK) + "\n" + ref_line(REF_FLOW), tail]),
                "F-002": REFS_NOTE + "\n\n" + REFS_NONE_TEXT}
    for fid, want in expected.items():
        got = refs_section(found[fid])
        if got != want:
            return f"{fid} の参考資料の節が違う:\n{got}\n---- 期待:\n{want}"
    # 写しは元のバイトのまま、`scaffold/refs/<パス>` に在る
    for rel, text in REF_FILES.items():
        inside = rel.split("/", 2)[2]  # docs/v1/ を外す
        copy_path = repo / "scaffold" / "refs" / inside
        if not copy_path.is_file() or copy_path.read_bytes() != text.encode("utf-8"):
            return f"写し scaffold/refs/{inside} が無いか、元のバイトと違う"
    index = (repo / REFS_INDEX_FILE).read_text(encoding="utf-8")
    if "spec-loop scaffold が生成" not in index.split("\n", 1)[0]:
        return f"目録の 1 行目に生成の印が無い: {index[:120]}"
    for rel, text in REF_FILES.items():
        line = f"- `{rel.split('/', 2)[2]}`（sha256: `{hashlib.sha256(text.encode('utf-8')).hexdigest()}`）"
        if line not in index.splitlines():
            return f"目録に {line!r} が無い"
    # 本文のパスは、本文に書いたコマンドで作った全体の中に在る
    merged = merge_with_script(repo)
    return None if all((merged / rel).is_file() for rel in (REF_MOCK, REF_FLOW)) else "本文の build/merged/ のパスが辿れない"


def drop_refs(repo: Path) -> None:
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    for feature in ir["features"]:
        feature.pop("refs", None)
    path.write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")


def refs_removed(repo: Path) -> str | None:
    # 写しと目録だけでなく、空になったディレクトリも残さない（後で同じ名前のファイルを書けなくなる。#951 の /code-review 1 パス目）
    if (repo / "scaffold" / "refs").exists():
        return f"refs を外したのに scaffold/refs/ が残っている: {sorted(str(p) for p in (repo / 'scaffold' / 'refs').rglob('*'))}"
    # refs を持たない中間表現の契約は、#951 の前と 1 バイトも変わらない
    problem = unchanged_without_nullable(repo)
    if problem:
        return problem
    return None if REFS_NONE_TEXT in refs_section(bodies(repo)["F-001"]) else "refs を外した機能の参考資料が「無い」でない"


HAND_REF = "scaffold/refs/手書き.md"


def plant_hand_ref(repo: Path) -> None:
    drop_refs(repo)
    (repo / HAND_REF).write_text("手で置いた\n", encoding="utf-8")


def hand_ref_kept(repo: Path) -> str | None:
    if not (repo / HAND_REF).is_file():
        return "目録に載っていないファイルを消した"
    gone = [rel for rel in (REF_FLOW, REF_MOCK, "index.md") if (repo / "scaffold" / "refs" / rel).exists()]
    return f"目録に載った写しが残っている: {gone}" if gone else None


def plant_escaping_index(repo: Path) -> None:
    """目録に `scaffold/refs/` の外を指す行を書き足す（`refs/../../docs/v1/spec/order.md` は正本の仕様）。"""
    drop_refs(repo)
    index = repo / REFS_INDEX_FILE
    index.write_text(index.read_text(encoding="utf-8") + f"- `../../docs/v1/spec/order.md`（sha256: `{'0' * 64}`）\n",
                     encoding="utf-8")


def plant_symlink_index(repo: Path) -> None:
    """`scaffold/refs/` の中に正本の `spec/` を指すシンボリックリンクを置き、目録にそれを経由する行を書き足す（#951 の 2 パス目）。"""
    drop_refs(repo)
    (repo / "scaffold" / "refs" / "requirements" / "link").symlink_to(repo / V1 / "spec", target_is_directory=True)
    index = repo / REFS_INDEX_FILE
    index.write_text(index.read_text(encoding="utf-8") + f"- `requirements/link/order.md`（sha256: `{'0' * 64}`）\n",
                     encoding="utf-8")


def escaping_index_ignored(repo: Path) -> str | None:
    return None if (repo / V1 / "spec" / "order.md").is_file() else "目録の .. を辿って scaffold/refs/ の外を消した"


def plant_unmarked_index(repo: Path) -> None:
    """生成の印の無い目録と、そこに載ったファイル——手で置いたものなので消さない。"""
    (repo / "scaffold" / "refs" / "requirements").mkdir(parents=True)
    (repo / "scaffold" / "refs" / "requirements" / "x.svg").write_text("<svg/>\n", encoding="utf-8")
    (repo / REFS_INDEX_FILE).write_text(f"# 目録\n\n- `requirements/x.svg`（sha256: `{'0' * 64}`）\n", encoding="utf-8")


def unmarked_index_kept(repo: Path) -> str | None:
    kept = all((repo / rel).is_file() for rel in (REFS_INDEX_FILE, "scaffold/refs/requirements/x.svg"))
    return None if kept else "生成の印の無い目録と、そこに載ったファイルを消した"


BINARY_REF = bytes(range(256)) + b"\x89PNG\r\n\x1a\n"


def plant_binary_ref(repo: Path) -> None:
    path = repo / V1 / "requirements" / "mock.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(BINARY_REF)


def binary_ref_copied(repo: Path) -> str | None:
    path = repo / "scaffold" / "refs" / "requirements" / "mock.png"
    return None if path.is_file() and path.read_bytes() == BINARY_REF else "UTF-8 でないファイルの写しが元のバイトと違う"


def refs_added_in_v2(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは refs を足した機能だけのはず: {list(found)}"
    problem = body_has(found["F-001"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-001-C1` | 回帰 |",
                                        ref_line(REF_FLOW)), "refs を足した変更")
    return problem or (None if (repo / "scaffold" / "refs" / REF_FLOW).is_file() else "v2 で refs を足した機能の写しが無い")


def touch_ref_source(repo: Path) -> None:
    path = repo / V1 / REF_FLOW
    path.write_text(path.read_text(encoding="utf-8").replace("受注", "受注（直した）"), encoding="utf-8")


# ---- 呼ぶ側の分岐と課題一覧（案）（#855）。仕様の原文の行を、中間表現の branches で分岐に結びつける
BRANCH_LINES = ("- 入力が欠ける: 「データ欠落」と表示する",
                "- 入力が遅れる: 「取得中」と表示する",
                "| 呼ぶ処理が失敗する | 「再計算待ち」と表示し、担当に通知する |",
                "- 入力の順が崩れる: 該当なし（1 回の要求で全部そろって届く）",
                "呼ぶ側の分岐: 該当なし（純粋な計算で、外と結ばない）")
# 仕様の行は 8 分岐のどれにも触れる（#1340。触れていなければ条件 1 が止め、scaffold は作らない）——中間表現の F-001 は一部だけを書き起こす
BRANCH_REST = ("- 呼ぶ処理がやり直される・再起動する: 該当なし（1 回の要求で返る）\n"
               "- 量が上限を超える・重なる: 該当なし（1 件ずつ受ける）")
BRANCH_SPEC = SPEC + "\n## 呼ぶ側の分岐\n\n" + "\n".join(BRANCH_LINES[:2]) + "\n\n| 分岐 | 見せるもの |\n| --- | --- |\n" \
    + "  " + BRANCH_LINES[2] + "  \n\n" + BRANCH_LINES[3] + "\n" + BRANCH_REST + "\n\n" + BRANCH_LINES[4] + "\n"
BRANCH_SPECS = {"order.md": BRANCH_SPEC, "scope.md": SCOPE_MD}
# 未決定事項と受入基準の雛形を見分けるため、F-001 は分岐の一部だけ（見せるもの 3・該当なし 1。並びを分岐の表と変える）、
# F-002 は行ごと該当なし。F-001 は範囲の外の行も持つ（案の作らないもの）
F001_BRANCHES = {"呼ぶ処理が失敗する": {"shows": BRANCH_LINES[2]}, "入力の順が崩れる": {"none": BRANCH_LINES[3]},
                 "入力が遅れる": {"shows": BRANCH_LINES[1]}, "入力が欠ける": {"shows": BRANCH_LINES[0]}}
ALL_BRANCHES = ("入力が欠ける", "入力が遅れる", "入力の順が崩れる", "呼ぶ処理が失敗する", "呼ぶ処理がやり直される",
                "呼ぶ処理が再起動する", "量が上限を超える", "量が重なる")


def branches(f001=None, f002=None, scope=None) -> Callable[[dict], dict]:
    def apply(ir: dict) -> None:
        if f001 is not None:
            f1(ir)["branches"] = f001
        if f002 is not None:
            ir["features"][1]["branches"] = f002
        if scope is not None:
            f1(ir)["out_of_scope"] = scope
    return edit(apply)


BRANCHES_IR = branches(F001_BRANCHES, {"none": BRANCH_LINES[4]}, [SCOPE_ROWS[0], SCOPE_ROWS[1]])
PROPOSALS_FILE = Path("build") / "scaffold" / "issues" / "proposals.md"
# #1340: 仕様の行が 8 分岐に触れていない仕様（BRANCH_REST を外した形）——条件 1 が止め、scaffold は課題一覧（案）を作らない
GAPPED_BRANCH_SPECS = {"order.md": BRANCH_SPEC.replace(BRANCH_REST + "\n", ""), "scope.md": SCOPE_MD}
REST_LINES = BRANCH_REST.split("\n")
# 仕様の行の 8 分岐を全部書き起こした中間表現（まとめて書いた行は、触れる分岐ごとに同じ原文を書く）
FULL_BRANCHES_IR = branches({**F001_BRANCHES, "呼ぶ処理がやり直される": {"none": REST_LINES[0]}, "呼ぶ処理が再起動する": {"none": REST_LINES[0]},
                             "量が上限を超える": {"none": REST_LINES[1]}, "量が重なる": {"none": REST_LINES[1]}},
                            {"none": BRANCH_LINES[4]}, [SCOPE_ROWS[0], SCOPE_ROWS[1]])


def no_proposals(repo: Path) -> str | None:
    return "条件 1 で止まったのに課題一覧（案）を書いた" if (repo / PROPOSALS_FILE).exists() else None


UNDECIDED = "- {}: 中間表現の `branches` に書き起こしていない——仕様が決めていれば書き起こし、決めていなければ `/spec-loop:spec-review` に戻す"
KEEP_GREEN = "- [ ] 周の前に緑だった Red テストが、周の後も緑のままであること（元の機能 `{}` の Red テストを含む）"
NO_RED = "上の分岐に Red テストは無い——見せるものの確かめ方（結合テスト・実機確認）は、この案を登録した Issue の周が決める。"
NOT_BUILT_HEAD = "受入基準に結びつかないものを作らない。下に挙げたものは、この機能では作らない。"


def proposal_sections(repo: Path) -> dict[str, str] | str:
    """{機能の id: 案の本文（見出しの次の行から、次の案の見出しの前まで）}。ファイルが無ければ理由の文字列。"""
    path = repo / PROPOSALS_FILE
    if not path.is_file():
        return f"{PROPOSALS_FILE} が無い"
    text = path.read_text(encoding="utf-8")
    if not text.startswith("# 課題一覧（案）\n\n"):
        return f"課題一覧（案）の見出しで始まらない: {text[:80]!r}"
    if "**scaffold はこの案を登録しない**" not in text or "**未決定事項のある案は、登録の前に `/spec-loop:spec-review` に戻す**" not in text:
        return "課題一覧（案）の冒頭に、登録しないこと・未決定事項を spec-review に戻すことが無い"
    found = {}
    for chunk in text.split("\n## ")[1:]:
        head, _, rest = chunk.partition("\n")
        found[head.split(":", 1)[0]] = (head, rest)
    return found


def proposal_text(fid: str, title: str, change: str, undecided: list[str], template: list[str], not_built: list[str]) -> str:
    return "\n".join([
        "", f"- 元の機能: `{fid}`（Issue の本文 `{fid}.md`・変化 `{change}`）——その Red テストは関数の振る舞いを確かめる。"
        "この案は Red テストの外に残る呼ぶ側の結線を受け持つ",
        "- 仕様の原文: `build/merged/spec/order.md`",
        "", "### 未決定事項", "", *undecided,
        "", "### 受入基準の雛形", "", *template,
        "", KEEP_GREEN.format(fid), "", NO_RED, "", "### 作らないもの", "", *not_built]) + "\n"


def proposals_written(repo: Path) -> str | None:
    found = proposal_sections(repo)
    if isinstance(found, str):
        return found
    if list(found) != ["F-001", "F-002"]:
        return f"案は入口の機能ごとに 1 つのはず: {list(found)}"
    budget = ["#### 性能予算", "", NO_BUDGET]
    expected = {
        "F-001": ("F-001: 割引額を計算する の結線", proposal_text(
            "F-001", "割引額を計算する", "add",
            [UNDECIDED.format(name) for name in ALL_BRANCHES[4:]],
            [f"- [ ] 入力が欠ける: {BRANCH_LINES[0]}", f"- [ ] 入力が遅れる: {BRANCH_LINES[1]}",
             f"- [ ] 呼ぶ処理が失敗する: {BRANCH_LINES[2]}", "", "該当なしの分岐（仕様の原文）:", "",
             f"- 入力の順が崩れる: {BRANCH_LINES[3]}"],
            [NOT_BUILT_HEAD, "", "#### 範囲の外", "", SCOPE_HEADER, SCOPE_ROWS[0], "", COPIED,
             "", "#### 次の版の候補", "", SCOPE_HEADER, SCOPE_ROWS[1], "", COPIED, "", *budget])),
        "F-002": ("F-002: 注文を取り消せるか の結線", proposal_text(
            "F-002", "注文を取り消せるか", "add",
            ["無い（呼ぶ側の分岐は、どれも仕様が決めている）。"],
            [f"呼ぶ側の分岐は行ごと該当なし（仕様の原文: {BRANCH_LINES[4]}）——結線で見せるものは無い。"],
            [NOT_BUILT_HEAD, "", "#### 範囲の外", "", NOT_BUILT_NONE.format("範囲の外の行"),
             "", "#### 次の版の候補", "", NOT_BUILT_NONE.format("次の版の候補"), "", *budget])),
    }
    for fid, want in expected.items():
        if found[fid] != want:
            return f"{fid} の案が違う:\n{found[fid][0]}\n{found[fid][1]}\n---- 期待:\n{want[0]}\n{want[1]}"
    # 案の作らないものは、元の機能の本文の `## 作らないもの` と同じ中身（小見出しだけ 1 段下げる）
    body = not_built_section(bodies(repo)["F-001"])
    section = found["F-001"][1].split("### 作らないもの\n\n", 1)[1].rstrip("\n")
    if section != body.replace("\n### ", "\n#### "):
        return f"案の作らないものが本文の作らないものと違う:\n{section}\n---- 本文:\n{body}"
    return None


def proposals_unwritten(repo: Path) -> str | None:
    """branches を書いていない中間表現——どの入口の機能も 8 分岐が全部未決定。"""
    found = proposal_sections(repo)
    if isinstance(found, str):
        return found
    for fid in ("F-001", "F-002"):
        if fid not in found:
            return f"{fid} の案が無い: {list(found)}"
        part = found[fid][1].split("\n### 未決定事項\n\n", 1)[1].split("\n\n### 受入基準の雛形\n", 1)[0]
        if part.split("\n") != [UNDECIDED.format(name) for name in ALL_BRANCHES]:
            return f"{fid} の未決定事項が 8 分岐でない:\n{part}"
        if "見せるものが決まった分岐は無い（上の未決定事項を先に決める）。" not in found[fid][1]:
            return f"{fid} の受入基準の雛形に、決まった分岐が無いことの文言が無い"
    return None


def proposals_entry_only(repo: Path) -> str | None:
    """F-001 は F-002 から呼ばれる関数——案は呼ぶ入口の F-002 だけ。"""
    found = proposal_sections(repo)
    if isinstance(found, str):
        return found
    return None if list(found) == ["F-002"] else f"案は呼ぶ入口の機能だけのはず: {list(found)}"


def proposals_none(repo: Path) -> str | None:
    found = proposal_sections(repo)
    if isinstance(found, str):
        return found
    if found:
        return f"案は無いはず: {list(found)}"
    text = (repo / PROPOSALS_FILE).read_text(encoding="utf-8")
    return None if "案は無い——v2 で追加・変更した入口の機能（`impl_module` を変えただけのものを除く）が無い。" in text else f"案が無いことの文言が無い: {text[-200:]}"


ALL_NONE_SPEC = SPEC + "\n" + "\n".join(f"- {name}: 該当なし" for name in ALL_BRANCHES) + "\n"


def proposals_all_none(repo: Path) -> str | None:
    """F-001 は 8 分岐を 1 つずつ該当なし——未決定事項は無く、雛形は「決める」と言わない。"""
    found = proposal_sections(repo)
    if isinstance(found, str):
        return found
    text = found["F-001"][1]
    for needle in ("### 未決定事項\n\n無い（呼ぶ側の分岐は、どれも仕様が決めている）。",
                   "### 受入基準の雛形\n\n見せるものが決まった分岐は無い——どの分岐も該当なし。",
                   "- 量が重なる: - 量が重なる: 該当なし"):
        if needle not in text:
            return f"どの分岐も該当なしの案に {needle!r} が無い:\n{text[:600]}"
    return "上の未決定事項を先に決める と書いている" if "上の未決定事項を先に決める" in text else None


def proposals_modified(repo: Path) -> str | None:
    """v2 で branches だけ足した F-001——変更（modify）の案が 1 つ。"""
    found = proposal_sections(repo)
    if isinstance(found, str):
        return found
    if list(found) != ["F-001"]:
        return f"案は変えた機能だけのはず: {list(found)}"
    return None if "・変化 `modify`）" in found["F-001"][1] and f"- [ ] 入力が欠ける: {BRANCH_LINES[0]}" in found["F-001"][1] \
        else f"変更の案が違う: {found['F-001'][1][:300]}"


# ---- 性能の要求（#852）。`shared/nfr.csv` の性能の行を、中間表現の nfr で機能に結びつける
NFR_HEADER = "No,対象,指標,上限,単位,条件,根拠\n"
NFR_ROWS = ("N-001,割引の計算,p95,300,ms,ピーク 50 req/s,2025 年末のピークが 42 req/s",
            "N-002,取り消しの判定,p50,1,ms,負荷を問わない,画面の待ちを 1 ms に収める業務の締め切り",
            # 性能でない行（指標・単位が性能の形でない）——指さなければ止めない
            "N-003,注文の受付,稼働率,99.9,%,月,契約")
NFR_CSV = NFR_HEADER + "\n".join(NFR_ROWS) + "\n"
NFR_FILE = str(V1 / "shared" / "nfr.csv")
PERF_FILE = "scaffold/perf/perf_f_001.py"
# 1 回の呼び出しが 5 ms を下回らない実装（上限 1 ms の p50 を必ず超える）。値は正しい
SLOW_IMPL = "import time\n" + GOOD_IMPL.replace('    if amount < 0:\n', '    time.sleep(0.005)\n    if amount < 0:\n', 1)
assert SLOW_IMPL.count("time.sleep") == 1


def nfr(f001, f002=None) -> Callable[[dict], dict]:
    def apply(ir: dict) -> None:
        f1(ir)["nfr"] = f001
        if f002 is not None:
            ir["features"][1]["nfr"] = f002
    return edit(apply)


def with_nfr(text: str = NFR_CSV) -> dict[str, str]:
    return {NFR_FILE: text}


def perf_run(repo: Path, impl: str | None) -> tuple[int, str]:
    target = repo / "spec_impl.py"
    if impl is None:
        target.unlink(missing_ok=True)
    else:
        target.write_text(impl, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-E", "-s", "-B", "-m", "unittest", "discover", "-s", "scaffold/perf", "-p", "perf_f_001.py"],
                          capture_output=True, text=True, cwd=repo)
    return proc.returncode, proc.stdout + proc.stderr


def budget_section(body: str) -> str:
    return not_built_section(body).split("### 性能予算\n\n", 1)[-1]


def budget_copied(repo: Path) -> str | None:
    found = bodies(repo)
    perf = repo / PERF_FILE
    if not perf.is_file():
        return f"{PERF_FILE} が無い（nfr を持つ機能の性能テスト）"
    others = sorted(p.name for p in (repo / "scaffold" / "perf").iterdir() if p.name != perf.name)
    if others:
        return f"nfr を持たない機能の性能テストがある: {others}"
    sha = hashlib.sha256(perf.read_bytes()).hexdigest()
    want = "\n".join([
        "この機能の性能の要求（`build/merged/shared/nfr.csv` の行から写した）:", "",
        "| No | 対象 | 指標 | 上限 | 条件 | 根拠 |", "| --- | --- | --- | --- | --- | --- |",
        "| N-001 | 割引の計算 | p95 | 300 ms | ピーク 50 req/s | 2025 年末のピークが 42 req/s |", "",
        "**予算の中なら、速さのための最適化をしない。** 最適化は、性能テストか計測で予算を超えたと示せたときだけ。", "",
        f"- 性能テスト: `{PERF_FILE}`（sha256: `{sha}`）——実装をケースの入力で 1 回ずつ 200 回呼び、1 回の時間から指標を出して上限と比べる",
        "- 回し方（正本リポジトリの根で）:", "", "```bash", "python3 -m unittest discover -s scaffold/perf -p perf_f_001.py", "```", "",
        "- **性能テストは `条件` の負荷（同時の呼び出し）を再現しない**——緑でも、負荷の下で上限を守る証明にはならない。"
        "負荷の下で守るかは、負荷試験・本番の計測で確かめる。",
        "- **性能テストは受入基準（上の Red テストの表）ではない**——最適化してよいかを決める計測の道具である。"])
    got = budget_section(found["F-001"])
    if got != want:
        return f"F-001 の性能予算が違う:\n{got}\n---- 期待:\n{want}"
    # nfr を持たない機能は「要求なし」のまま
    if budget_section(found["F-002"]) != NO_BUDGET:
        return f"F-002 の性能予算が「要求なし」でない: {budget_section(found['F-002'])}"
    # 性能テストは Red テストの表（受入基準）に入らない
    for fid, body in found.items():
        if "perf_" in body.split("\n## 作らないもの\n", 1)[0]:
            return f"{fid} の本文の受入基準・Red テストの節に性能テストがある"
    # 実装が無ければ失敗（エラーではない）、正しい実装なら緑（陽性対照）
    code, out = perf_run(repo, None)
    if code == 0 or "FAILED (failures=1)" not in out or "未実装: " not in out:
        return f"実装の無い性能テストが「未実装」で失敗しない: {out[-300:]}"
    code, out = perf_run(repo, GOOD_IMPL)
    return None if code == 0 and "OK" in out else f"速い実装で性能テストが緑にならない: {out[-300:]}"


def budget_compared(repo: Path) -> str | None:
    """上限 1 ms の p50 を、1 回 5 ms の実装は超え（失敗）、速い実装は超えない（陽性対照）。"""
    code, out = perf_run(repo, SLOW_IMPL)
    if code == 0 or "p50 が " not in out or "上限 1 ms を超えた（N-002）" not in out:
        return f"遅い実装で性能テストが上限を超えたと言わない: {out[-300:]}"
    code, out = perf_run(repo, GOOD_IMPL)
    return None if code == 0 else f"速い実装で性能テストが緑にならない: {out[-300:]}"


def drop_nfr(repo: Path) -> None:
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    for feature in ir["features"]:
        feature.pop("nfr", None)
    path.write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")


def perf_removed(repo: Path) -> str | None:
    if (repo / PERF_FILE).exists():
        return f"nfr を外した機能の性能テスト {PERF_FILE} が残っている"
    return None if NO_BUDGET in bodies(repo)["F-001"] else "nfr を外した機能の性能予算が「要求なし」でない"


def nfr_added_in_v2(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは nfr を足した機能だけのはず: {list(found)}"
    problem = body_has(found["F-001"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-001-C1` | 回帰 |",
                                        "| N-001 | 割引の計算 | p95 | 300 ms |"), "nfr を足した変更")
    return problem or (None if (repo / PERF_FILE).is_file() else f"v2 で nfr を足した機能の {PERF_FILE} が無い")


# #923: トレースのケース（形式検査の反例の実行順を、実装の口で強制して再現する Red テスト）
TRACE_FORMAL = {str(V1 / "spec" / "formal" / "stock-reserve" / "README.md"): "# stock-reserve\n\n結果: 反例あり（売り越し）\n"}
STOCK_TRACE = {
    "formal": "stock-reserve",
    "setup": [{"operation": "set_stock", "input": {"item": "a", "qty": 1}, "expected": {"stock": 1}}],
    "calls": {"first": {"operation": "reserve", "input": {"item": "a", "qty": 1}},
              "second": {"operation": "reserve", "input": {"item": "a", "qty": 1}}},
    "steps": [["first", "read"], ["second", "read"], ["first", "write"], ["second", "write"]],
    "outcomes": [{"ok": True}, {"error": "OUT_OF_STOCK"}],
    "after": [{"operation": "get_stock", "input": {"item": "a"}, "expected": {"stock": 0}}],
}
# ---- システム設計書の成果物（#957）。機能一覧と中間表現の照合・成果物の表の未決定で止める関門
FEATURES_FILE = str(V1 / "requirements" / "features.csv")
FEATURES_HEAD = "id,名前,種類,関係\n"
FEATURES_LIST = FEATURES_HEAD + "F-001,割引額を計算する,API,\nF-002,注文を取り消せるか,API,\n"
# 機能一覧の任意の列 `必須度`（#1163）: Won't（作らない）の機能は中間表現に求めず、中間表現に在れば止める
FEATURES_PRIORITY = ("id,名前,種類,関係,必須度\nF-001,割引額を計算する,API,,Must\nF-002,注文を取り消せるか,API,,Should\n")
JOBS_FILE = str(V1 / "requirements" / "jobs.csv")
JOBS_HEAD = "id,名前,契機,周期,失敗したときの扱い\n"
JOBS_DECIDED = JOBS_HEAD + "J-001,売上の締め,毎日 23 時,毎日,翌朝に担当者へ通知する\n"
JOBS_UNDECIDED = JOBS_HEAD + "J-001,売上の締め,毎日 23 時,未定,翌朝に担当者へ通知する\n"
DESIGN_GATE = "関門（システム設計書の成果物の表"
# 目的の表（#1154）: 指標 K-001 が F-001 だけを動かす——F-002 は目的を指さない機能
PURPOSES_FILE = str(V1 / "requirements" / "purposes.csv")
PURPOSES_HEAD = "id,上位,誰の課題か,内容,成功の判定,機能\n"
PURPOSES_PARTIAL = (PURPOSES_HEAD + "G-001,,受注の担当者,割引の計算の手間を減らす,,\n"
                    "K-001,G-001,,1 件の割引の計算にかかる時間,5 分から 1 分以下に,F-001\n")
PURPOSES_FULL = PURPOSES_PARTIAL.replace(",F-001\n", ",F-001・F-002\n")
# 関係者の表（#1161）: 回答者の照合は終了コードに数えない——通ったときにも scaffold が報告を出す
STAKEHOLDERS_FILE = str(V1 / "shared" / "stakeholders.csv")
STAKEHOLDERS_HEAD = "id,名前,役割,関心事,答える範囲,合意\n"
STAKEHOLDERS_OTHER = STAKEHOLDERS_HEAD + "P-001,経理部,予算責任者,開発費,なし,予算\n"
STAKEHOLDERS_LISTED = STAKEHOLDERS_HEAD + "P-001,業務部,利用者,割引の計算,割引の業務ルール,要求確定\n"
# 用語集（#1164）: 使わない言い方の報告も終了コードに数えない——通ったときにも scaffold が報告を出す
GLOSSARY_FILE = str(V1 / "shared" / "glossary.csv")
GLOSSARY_TABLE = "用語,意味,使わない言い方,決めた人,決めた日\n割引,注文の金額から差し引く額,値引き,業務部,2026-11-01\n"
GLOSSARY_PROBE = str(V1 / "requirements" / "glossary-probe.md")
# CRUD 表（#1162）: 注文を作る機能が無い表は未決定（3）——scaffold は止まる。作る機能を足せば作る
ENTITIES_FILE = str(V1 / "requirements" / "entities.csv")
ENTITIES_TABLE = "エンティティ,項目,意味,型,必須,保管期間\n注文,注文番号,注文を一意に示す番号,文字列,はい,7 年\n"
CRUD_FILE = str(V1 / "requirements" / "crud.csv")
CRUD_GAP = "機能,エンティティ,操作\nF-001,注文,R\nF-002,注文,U\nなし,注文,D\n"
CRUD_FULL = CRUD_GAP.replace("F-001,注文,R\n", "F-001,注文,CR\n")
# 運用要件の表（#1159）: 可用性の水準を受ける障害対応の行が無い表は未決定（3）——scaffold は止まる。障害対応の行を足せば作る
OPERATIONS_FILE = str(V1 / "requirements" / "operations.csv")
OPERATIONS_NFR = "No,対象,指標,上限,単位,条件,根拠\nN-101,注文の受付,可用性,99.9,%,月の稼働で,契約\n"
OPERATIONS_GAP = "id,種類,内容,時間帯,担当,目標,SLA,水準\nOP-001,問い合わせ,操作の質問の受付,平日 9〜18 時,開発側,翌営業日までに回答,いいえ,\n"
OPERATIONS_FULL = OPERATIONS_GAP + "OP-002,障害対応,一次対応と復旧,24 時間 365 日,開発側,4 時間以内に復旧,はい,N-101\n"
# 移行の表（#1158）: 切替の行の無い表は未決定（3）——scaffold は止まる。切替を なし と決めれば作る
MIGRATION_FILE = str(V1 / "requirements" / "migration.csv")
MIGRATION_GAP = ("id,種類,移行元,対象,範囲,変換の決まり,切替の方式,並行稼働の期間,切り戻しの条件,担当\n"
                 "M-001,データ,旧販売管理,受注の履歴,直近 5 年,変えない,,,,業務部\nM-002,業務,,なし,,,,,,\n")
MIGRATION_FULL = MIGRATION_GAP + "M-003,切替,,なし,,,,,,\n"
# テスト要件の表（#1160）: 受入の人の行の無い表は未決定（3）——scaffold は止まる。受入の人の行を足せば作る
ACCEPTANCE_FILE = str(V1 / "requirements" / "acceptance.csv")
ACCEPTANCE_GAP = ("id,段,観点,確かめ方,テストケース,担当,使うデータ,期間,合格の条件,機能\n"
                  "A-001,総合,割引の計算,自動,F1-5b,,,,,\n")
ACCEPTANCE_FULL = ACCEPTANCE_GAP + "A-002,受入,月末の帳票,人,,業務部,10 月の写し,2 週間,差が 0 件,\n"
# ---- 画面の表の関門（#1097）。試料の scripts/ の隣に screen-spec は無い（一時ディレクトリ）——画面の表を置けば screen-spec が見つからずに止まる
SCREEN_TABLE = str(V1 / "requirements" / "screens" / "data" / "screens.csv")
SCREEN_GATE = "関門（画面の表。screen-gate.py）"


def hermetic_env() -> dict[str, str]:
    """生成のコマンドの環境——screen-spec の在り処を名指す変数と設定のディレクトリを外す（利用者のシェルの値で画面の関門の試料が変わらないように。#1097）。"""
    return {k: v for k, v in os.environ.items() if k not in ("SPEC_LOOP_SCREEN_SPEC", "CLAUDE_CONFIG_DIR")}
# ---- 基盤要件（#950）。表が無ければ止め（#2015）、未決定・違反で止める。生成器の無い言語では言語に依らない生成物だけを作る（#2015）
INFRA_FILE = str(V1 / "shared" / "infra.csv")
INFRA_HEAD = "項目,決定,理由,費用への影響,水準,根拠,状態\n"
INFRA_QA_ROWS = "".join(f"Q-F-00{n},実現性・コスト,{what}は？,A: x / B: y,A,理由,A（業務部が回答）,shared/infra.csv,反映済み,A が安い\n"
                        for n, what in ((1, "言語"), (2, "DBMS"), (3, "どこで動かすか")))
INFRA_QA = HEADER + QA_DONE + QA_DONE2 + INFRA_QA_ROWS
INFRA_DECIDED = (INFRA_HEAD + "言語,Python 3.12,保守の担当が読める,なし,,Q-F-001,決定\n"
                 "DBMS,PostgreSQL 16,ライセンスが要らない,なし,,Q-F-002,決定\n"
                 "ホスティング環境,AWS,既存の契約,月 5 万円,,Q-F-003,決定\n")
INFRA_GATE = "関門（基盤要件"
INFRA_MISSING = "基盤要件の表（build/merged/shared/infra.csv）が無い"
INFRA_SETTLED = "基盤要件（build/merged/shared/infra.csv）: 言語=Python 3.12・DBMS=PostgreSQL 16・ホスティング環境=AWS"


def plant_go(repo: Path) -> None:
    """生成した後で、言語が Go に決まった基盤要件の表を置く（Python で作った `scaffold/` が生成器の無い言語の正本に残る。#2015）。"""
    (repo / INFRA_FILE).write_text(INFRA_DECIDED.replace("Python 3.12", "Go"), encoding="utf-8")
    (repo / V1 / "shared" / "qa.csv").write_text(INFRA_QA, encoding="utf-8")


# #2015: 表が無ければ Python を仮定せずに止め、生成器の無い言語では言語に依らない生成物だけを作る
INFRA_GO = INFRA_DECIDED.replace("Python 3.12", "Go")
INFRA_UNDECIDED_LANG = "基盤要件の表（build/merged/shared/infra.csv）が無い——言語（と DBMS・ホスティング環境）が決まっていない"
NO_GEN = "Red テスト・型・性能テストを作らない——基盤要件の言語 'Go' の生成器が scaffold に無い"
# 本文の `## 仕様` の行の頭（本体の `NO_GENERATOR_LINE` の写し。突き合わせは下の references の節）
NO_GEN_LINE = "- Red テストを作っていない: "
NOT_MADE_CELL = "—（作っていない）"


def neutral_bodies(repo: Path, kinds: tuple[str, ...] = ("F-001", "F-002")) -> str | None:
    """生成器の無い言語の本文: 作っていないと書き、Red テストのファイル・sha256・Python の回し方・`types.py` を指さない。"""
    found = bodies(repo)
    for fid in kinds:
        body = found.get(fid)
        if body is None:
            return f"{fid} の本文が無い: {sorted(found)}"
        lines = [line for line in spec_section(body).splitlines() if line.startswith(NO_GEN_LINE)]
        if len(lines) != 1 or "`Go`" not in lines[0]:
            return f"{fid} の本文の `## 仕様` に作っていない行（言語つき）が 1 つでない: {lines}"
        for needle in ("scaffold/tests/", "scaffold/types.py", "python3 -m unittest", "Red テストの sha256", "（sha256: `"):
            if needle in body:
                return f"{fid} の本文が作っていないものを指す: {needle!r}"
        red = body.split("\n## Red テスト\n", 1)[-1].split("\n## ", 1)[0]
        if "作っていない——基盤要件の言語 `Go` の生成器" not in red:
            return f"{fid} の本文の `## Red テスト` に作っていないと書いていない: {red[:200]!r}"
    return None


def neutral_written(repo: Path) -> str | None:
    """言語に依らない生成物だけ: `openapi.json` と本文と `issues.json`（`red` は空）・課題一覧（案）。型・Red テスト・性能テストは無い。"""
    for rel in ("scaffold/openapi.json", "build/scaffold/issues/issues.json", "build/scaffold/issues/proposals.md"):
        if not (repo / rel).is_file():
            return f"{rel} が無い"
    for rel in ("scaffold/types.py", "scaffold/tests", "scaffold/perf"):
        if (repo / rel).exists():
            return f"生成器の無い言語で {rel} が在る"
    index = json.loads((repo / "build" / "scaffold" / "issues" / "issues.json").read_text(encoding="utf-8"))
    if any(entry.get("red") for entry in index):
        return f"issues.json の red が空でない: {index}"
    proposals_text = (repo / "build" / "scaffold" / "issues" / "proposals.md").read_text(encoding="utf-8")
    if "Red テストつき" in proposals_text or "Red テストを含む" in proposals_text:
        return "課題一覧（案）が Red テストを指す"
    found = bodies(repo)
    table = [line for line in found.get("F-001", "").splitlines() if line.startswith("| `")]
    if not table or not all(f"| {NOT_MADE_CELL} |" in line for line in table):
        return f"受入基準の表の Red テストの列が作っていないでない: {table}"
    return neutral_bodies(repo)


def python_unmarked(repo: Path) -> str | None:
    """陽性対照: 言語が Python なら、本文に作っていない行は無い（前と同じ本文）。"""
    problem = files_written(repo)
    if problem:
        return problem
    for fid, body in bodies(repo).items():
        if NO_GEN_LINE in body or NOT_MADE_CELL in body:
            return f"言語が Python の {fid} の本文に作っていない印がある"
    return None


def neutral_v2(repo: Path) -> str | None:
    """v2 の変更と撤去の本文も作っていないと書く（撤去の本文は型を `openapi.json` から消えたと言う）。"""
    problem = neutral_bodies(repo)
    if problem:
        return problem
    removed = bodies(repo)["F-002"]
    if "`scaffold/openapi.json` の `components.schemas` から消えた" not in removed or "周の前に緑だったテストが、周の後も緑のままであること" not in removed:
        return "撤去の本文が型の消えた場所・テストの回帰を言語に依らずに書いていない"
    return None


def neutral_bundle(repo: Path) -> str | None:
    found = sorted((repo / ISSUES).glob("bundle-*.md"))
    if len(found) != 1:
        return f"まとめた本文が 1 件でない: {found}"
    text = found[0].read_text(encoding="utf-8")
    if "Red テストの sha256" in text or text.count(NO_GEN_LINE) != 2:
        return "まとめた本文が Red テストの sha256 を言うか、部分ごとの作っていない行が 2 つでない"
    return None


def plant_python_tests_left(repo: Path) -> None:
    """生成器の無い言語の正本の `scaffold/` に、前に Python で作った Red テスト（生成の印つき）を置く——`--check` が Red テストを名指すか。"""
    (repo / "scaffold" / "tests").mkdir(parents=True, exist_ok=True)
    (repo / "scaffold" / "tests" / "test_f_001.py").write_text("# spec-loop scaffold が生成（手で直さない。spec_ir.json を直して作り直す）\n",
                                                                encoding="utf-8")


def plant_python_perf_left(repo: Path) -> None:
    """生成器の無い言語の正本の `scaffold/` に、前に Python で作った性能テスト（生成の印つき）を置く——`--check` が理由を言い間違えないか（#2015 の /code-review）。"""
    (repo / "scaffold" / "perf").mkdir(parents=True, exist_ok=True)
    (repo / "scaffold" / "perf" / "perf_f_001.py").write_text("# spec-loop scaffold が生成（手で直さない。spec_ir.json を直して作り直す）\n",
                                                              encoding="utf-8")


def plant_go_cached(repo: Path) -> None:
    """Python で作って Red テストを走らせた跡（`tests/__pycache__`）を残したまま、言語を Go に替える（#2015 の /code-review）。"""
    plant_go(repo)
    cache = repo / "scaffold" / "tests" / "__pycache__"
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "test_f_001.cpython-312.pyc").write_bytes(b"\x00")


def plant_go_cached_with_note(repo: Path) -> None:
    """上に加えて、`tests/` に利用者のファイルを置く——`__pycache__` も `tests/` も消さない。"""
    plant_go_cached(repo)
    (repo / "scaffold" / "tests" / "notes.txt").write_text("手で書いたメモ\n", encoding="utf-8")


def cache_kept_with_note(repo: Path) -> str | None:
    for rel in ("scaffold/tests/notes.txt", "scaffold/tests/__pycache__/test_f_001.cpython-312.pyc"):
        if not (repo / rel).is_file():
            return f"利用者のファイルのある tests/ の {rel} を消した"
    if (repo / "scaffold" / "tests" / "test_f_001.py").exists():
        return "生成の印つきの Red テストを消していない"
    return None


def neutral_unmoved(repo: Path) -> str | None:
    """生成器の無い言語で v2 に impl_module だけを変えた——変更の本文を作らない。"""
    found = sorted(p.name for p in (repo / ISSUES).glob("F-*.md"))
    return None if not found else f"impl_module だけの違いで本文を作った: {found}"


def neutral_v2_cases(repo: Path) -> str | None:
    """生成器の無い言語で v2 にケースを消した——消したケースの行が Red テストと言わない。"""
    body = bodies(repo).get("F-001", "")
    want = "削除したケース（受入基準の表から外した。その振る舞いはもう求めない）: `F-001-C2` 金額が負なら拒否する"
    return None if want in body and "Red テストから外した" not in body else f"消したケースの行が違う: {body[-600:]!r}"


def neutral_acceptance(repo: Path) -> str | None:
    """生成器の無い言語の `### Red テストにしない受入基準` の前置きは、上の表のケースを書き起こしたテストと言う。"""
    got = accepted_section(bodies(repo)["F-001"])
    want = ("下に挙げた仕様のケースは、関数の 1 回の呼び出しでは表せず、**上の受入基準の表のケースにしていない**。**これも受入基準である**——"
            "上の表のケースを書き起こしたテストがすべて通っても、この行を確かめたことにならない。実装して自分で確かめる。確かめる手段が無いなら、"
            "弱い検査で代えずに、dev-loop の縮退の線のとおり BLOCKED として報告する。")
    return None if got and got.startswith(want + "\n\n") else f"前置きが違う: {got!r}"


def every_feature_modified(repo: Path) -> str | None:
    """前の版から残る機能（F-001・F-002）が両方とも変更の本文になる。"""
    found = sorted(p.stem for p in (repo / ISSUES).glob("F-*.md"))
    if found != ["F-001", "F-002"]:
        return f"残る機能が全部変更になっていない: {found}"
    for fid in found:
        if "変化: 変更" not in bodies(repo)[fid]:
            return f"{fid} の本文が変更の本文でない"
    return None


def neutral_env(repo: Path) -> str | None:
    """生成器の無い言語の `### 環境の仮定` の前置きは、Red テストでなく上の表のケースを書き起こしたテストと言う。"""
    body = bodies(repo)["F-001"]
    if ENV_HEADING not in body:
        return "環境の仮定の小見出しが無い"
    if "（上の受入基準の表のケースを書き起こしたテストは仕様の振る舞いを確かめるが、この仮定は確かめない）" not in body:
        return "前置きが上の表のケースを書き起こしたテストと言わない"
    return "前置きが Red テストを指す" if "Red テストは仕様の振る舞いを確かめるが" in body else None


def plant_symlinked_cache(repo: Path) -> None:
    """Python で作った後に言語を Go に替え、`tests/__pycache__` を正本の外のディレクトリへのシンボリックリンクにする。"""
    plant_go(repo)
    outside = repo.parent / "outside-cache"
    outside.mkdir(exist_ok=True)
    (outside / "keep.pyc").write_bytes(b"\x00")
    (repo / "scaffold" / "tests" / "__pycache__").symlink_to(outside, target_is_directory=True)


def symlinked_cache_kept(repo: Path) -> str | None:
    if not (repo.parent / "outside-cache" / "keep.pyc").is_file():
        return "リンク先の外のファイルを消した"
    link = repo / "scaffold" / "tests" / "__pycache__"
    return None if link.is_symlink() else "シンボリックリンクの __pycache__ を消した"


def plant_cache_with_link(repo: Path) -> None:
    """`tests/__pycache__` の中に、正本の外のファイルへのシンボリックリンクを置く。"""
    plant_go_cached(repo)
    outside = repo.parent / "outside.pyc"
    outside.write_bytes(b"\x00")
    (repo / "scaffold" / "tests" / "__pycache__" / "link.pyc").symlink_to(outside)


def cache_link_kept(repo: Path) -> str | None:
    if not (repo.parent / "outside.pyc").is_file():
        return "リンク先の外のファイルを消した"
    return None if (repo / "scaffold" / "tests" / "__pycache__" / "link.pyc").is_symlink() else "__pycache__ の中のシンボリックリンクを消した"


def plant_tests_link(repo: Path) -> None:
    """Python で作った後に言語を Go に替え、`scaffold/tests` そのものを正本の外のディレクトリへのシンボリックリンクにする（中身は `__pycache__` だけ）。"""
    plant_go(repo)
    outside = repo.parent / "outside-tests"
    shutil.rmtree(repo / "scaffold" / "tests")
    (outside / "__pycache__").mkdir(parents=True, exist_ok=True)
    (outside / "__pycache__" / "x.pyc").write_bytes(b"\x00")
    (repo / "scaffold" / "tests").symlink_to(outside, target_is_directory=True)


def tests_link_kept(repo: Path) -> str | None:
    if not (repo.parent / "outside-tests" / "__pycache__" / "x.pyc").is_file():
        return "リンク先の外の __pycache__ を消した"
    return None if (repo / "scaffold" / "tests").is_symlink() else "シンボリックリンクの tests/ を消した"


# #1998: --provisional では、暫定（根拠が `暫定反映`）だけの基盤要件の表で止めず、暫定の行を根拠とそれを指す機能で名指しする
INFRA_QA_HELD = INFRA_QA.replace("A（業務部が回答）,shared/infra.csv,反映済み,A が安い\nQ-F-003",
                                 "A（暫定で採用。業務部 2026-11-11 の指示）,shared/infra.csv,暫定反映,A が安い\nQ-F-003")
INFRA_HELD = INFRA_DECIDED.replace(",Q-F-002,決定", ",Q-F-002,暫定")
INFRA_HELD_LINE = "  DBMS=PostgreSQL 16（根拠 Q-F-002。指す機能: F-001——その本文に仮回答の印）"
INFRA_SETTLED_REST = "基盤要件（build/merged/shared/infra.csv）: 言語=Python 3.12・ホスティング環境=AWS——"
INFRA_QA_ALL_HELD = INFRA_QA.replace("A（業務部が回答）,shared/infra.csv,反映済み", "A（暫定で採用。業務部 2026-11-11 の指示）,shared/infra.csv,暫定反映")
INFRA_ALL_HELD = INFRA_DECIDED.replace(",決定\n", ",暫定\n")


def cite_infra(*numbers: str, features: tuple[int, ...] = (0,)) -> Callable[[dict], dict]:
    """基盤要件の根拠の No を機能の `qa` から指す（`features` は機能の添字）。"""
    def fn(ir: dict) -> None:
        for index in features:
            ir["features"][index]["qa"].extend(numbers)
    return edit(fn)


def infra_held_marked(repo: Path) -> str | None:
    """基盤要件の暫定の行の根拠（Q-F-002）を指す F-001 の本文は仮回答の印を持ち、指さない F-002 の本文は持たない（今の仕組みのまま。#1998）。"""
    found = bodies(repo)
    lines = [line for line in found.get("F-001", "").splitlines() if line.startswith(PROVISIONAL_LINE)]
    if len(lines) != 1 or "Q-F-002（状態 `暫定反映`" not in lines[0]:
        return f"基盤要件の暫定の根拠を指す F-001 の本文に、Q-F-002 の仮回答の行が無い: {lines}"
    return files_written(repo) or unmarked(found.get("F-002", ""), "根拠を指さない F-002 ")


def plant_infra_held(repo: Path) -> None:
    """生成した後で、基盤要件の DBMS の行と根拠の Q&A を暫定にする（`--check` も旗で通すか。中間表現は変えない）。"""
    (repo / INFRA_FILE).write_text(INFRA_HELD, encoding="utf-8")
    (repo / V1 / "shared" / "qa.csv").write_text(INFRA_QA_HELD, encoding="utf-8")


# v2 で根拠を暫定にした（#1998 の 2 パス目）——F-001 は v1 から Q-F-002 を指し、v2 で変わらないので本文を作らない
INFRA_V1_CITED = copy.deepcopy(IR["features"][0])
INFRA_V1_CITED["qa"].append("Q-F-002")


def infra_v2_held() -> dict[str, str]:
    """v2 の版: 機能は v1 と同じ F-001・F-002 に F-003 を足し、Q-F-002 と DBMS の行を暫定にする（`v2` は後で定義する）。"""
    return {**v2([INFRA_V1_CITED, IR["features"][1], V2_RETURN], qa=HEADER + QA_V2 + INFRA_QA_HELD.splitlines(keepends=True)[-2]),
            str(V2 / "shared" / "infra.csv"): INFRA_HELD}


def nothing_marked(repo: Path) -> str | None:
    """どの本文にも仮回答の印が無い（基盤要件の暫定の行を provisional_unaffecting に挙げた。#1998）。"""
    for fid, body in bodies(repo).items():
        found = unmarked(body, f"{fid} の")
        if found:
            return found
    return files_written(repo)


def plant_undecided_jobs(repo: Path) -> None:
    """生成した後で、決まっていない欄のあるジョブの一覧を置く（`--check`・`--dry-run` も同じ関門で止まるか）。"""
    target = repo / JOBS_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(JOBS_UNDECIDED, encoding="utf-8")


STOCK_FEATURES = [
    {
        "id": "F-003", "title": "在庫を引き当てる", "source": ["spec/order.md"], "qa": [],
        "operation": {"id": "reserve", "method": "POST", "path": "/stock/reserve",
                      "input": {"item": {"type": "string"}, "qty": {"type": "integer"}},
                      "output": {"ok": {"type": "boolean"}}, "errors": ["INVALID_QTY", "OUT_OF_STOCK"]},
        "cases": [
            {"id": "F-003-C1", "title": "数量が 0 なら拒否する", "input": {"item": "a", "qty": 0}, "error": "INVALID_QTY"},
            {"id": "F-003-C2", "title": "同じ品を同時に引き当てても売り越さない", "trace": STOCK_TRACE},
        ],
    },
    {
        "id": "F-004", "title": "在庫を置く", "source": ["spec/order.md"], "qa": [],
        "operation": {"id": "set_stock", "method": "PUT", "path": "/stock",
                      "input": {"item": {"type": "string"}, "qty": {"type": "integer"}}, "output": {"stock": {"type": "integer"}}},
        "cases": [{"id": "F-004-C1", "title": "置いた数を返す", "input": {"item": "b", "qty": 3}, "expected": {"stock": 3}}],
    },
    {
        "id": "F-005", "title": "在庫を数える", "source": ["spec/order.md"], "qa": [],
        "operation": {"id": "get_stock", "method": "GET", "path": "/stock/count",
                      "input": {"item": {"type": "string"}}, "output": {"stock": {"type": "integer"}}},
        "cases": [{"id": "F-005-C1", "title": "置いていない品は 0", "input": {"item": "none"}, "expected": {"stock": 0}}],
    },
]


def traced(fn: Callable[[dict], None] = lambda ir: None) -> Callable[[dict], dict]:
    """基準の中間表現に在庫の 3 機能（F-003 がトレースのケースを持つ）を足し、`fn` で崩す。"""
    def build_ir(ir: dict) -> dict:
        ir = copy.deepcopy(ir)
        ir["features"] += copy.deepcopy(STOCK_FEATURES)
        fn(ir)
        return ir
    return build_ir


def trace_of(ir: dict) -> dict:
    return ir["features"][2]["cases"][1]["trace"]


def after_only(ir: dict) -> None:
    trace = trace_of(ir)
    trace.pop("outcomes")
    trace["setup"][0].update(input={"item": "a", "qty": 2}, expected={"stock": 2})


STOCK_STATE = """
import threading

_stock = {}
_lock = threading.Lock()


def reset_state():
    _stock.clear()


def set_stock(item, qty):
    _stock[item] = qty
    return {"stock": qty}


def get_stock(item):
    return {"stock": _stock.get(item, 0)}
"""
# 競合する実装: 読んでから書くまでの間に、ほかの呼び出しが同じ在庫を読める（トレースの順で売り越す）
RACY_RESERVE = """

def reserve(item, qty, checkpoint=lambda name: None):
    if qty <= 0:
        return {"error": "INVALID_QTY"}
    checkpoint("read")
    have = _stock.get(item, 0)
    checkpoint("write")
    if have < qty:
        return {"error": "OUT_OF_STOCK"}
    _stock[item] = have - qty
    return {"ok": True}
"""
RACY_IMPL = GOOD_IMPL + STOCK_STATE + RACY_RESERVE
# 正しい実装（陽性対照）: 読むから書くまでを排他で守る——トレースの 2 段目で止めた呼び出しが排他を待つ
LOCKED_IMPL = GOOD_IMPL + STOCK_STATE + RACY_RESERVE.replace(
    '    checkpoint("read")\n    have = _stock.get(item, 0)\n    checkpoint("write")\n    if have < qty:\n'
    '        return {"error": "OUT_OF_STOCK"}\n    _stock[item] = have - qty\n    return {"ok": True}\n',
    '    with _lock:\n        checkpoint("read")\n        have = _stock.get(item, 0)\n        checkpoint("write")\n'
    '        if have < qty:\n            return {"error": "OUT_OF_STOCK"}\n        _stock[item] = have - qty\n        return {"ok": True}\n')
# 口を呼ばない競合する実装——順を強制できないので、素通りさせずに失敗にする
SILENT_IMPL = RACY_IMPL.replace('    checkpoint("read")\n', "").replace('    checkpoint("write")\n', "")
# 口の引数を受け取らない実装
NO_KEYWORD_IMPL = SILENT_IMPL.replace("def reserve(item, qty, checkpoint=lambda name: None):", "def reserve(item, qty):")
# 一部の段にだけ口を呼ぶ競合する実装（書く段の前で呼ばない）・段の名前を違える競合する実装——どちらも順を強制できないので失敗にする
PARTIAL_IMPL = RACY_IMPL.replace('    checkpoint("write")\n', "")
RENAMED_STEPS_IMPL = RACY_IMPL.replace('checkpoint("read")', 'checkpoint("load")').replace('checkpoint("write")', 'checkpoint("store")')
# 口の約束（段の操作の直前に、その段のために排他を取る前に呼ぶ）を守る実装（#923 の 2 パス目）。
# 読む段と書く段を別々の排他で守る競合する実装（TOCTOU）は赤、読むから書くまでを 1 つの排他で守る正しい実装は緑
_RACY_BODY = ('    checkpoint("read")\n    have = _stock.get(item, 0)\n    checkpoint("write")\n    if have < qty:\n'
              '        return {"error": "OUT_OF_STOCK"}\n    _stock[item] = have - qty\n    return {"ok": True}\n')
TOCTOU_IMPL = GOOD_IMPL + STOCK_STATE + RACY_RESERVE.replace(_RACY_BODY, (
    '    checkpoint("read")\n    with _lock:\n        have = _stock.get(item, 0)\n    checkpoint("write")\n    with _lock:\n'
    '        if have < qty:\n            return {"error": "OUT_OF_STOCK"}\n        _stock[item] = have - qty\n        return {"ok": True}\n'))
PRELOCK_IMPL = GOOD_IMPL + STOCK_STATE + RACY_RESERVE.replace(_RACY_BODY, (
    '    checkpoint("read")\n    with _lock:\n        have = _stock.get(item, 0)\n        checkpoint("write")\n'
    '        if have < qty:\n            return {"error": "OUT_OF_STOCK"}\n        _stock[item] = have - qty\n        return {"ok": True}\n'))
# 状態を空に戻す関数の無い実装
NO_RESET_IMPL = LOCKED_IMPL.replace("def reset_state():\n    _stock.clear()\n", "")
TRACE_TEST = "scaffold/tests/test_f_003.py"


def expect_trace_red(reason: str) -> Callable[[Path], str | None]:
    """トレースのケースだけが、`reason` を出して失敗（エラーではない）する。"""
    def post(repo: Path) -> str | None:
        code, out = red_run(repo)
        if code == 0:
            return f"トレースの Red テストが通った: {out[-300:]}"
        if "FAILED (failures=1)" not in out:
            return f"失敗がトレースのケースの 1 件（エラーなし）になっていない: {out[-600:]}"
        if "test_f_003_c2" not in out or reason not in out:
            return f"トレースのケースが {reason!r} で失敗していない: {out[-600:]}"
        return None
    return post


def trace_written(repo: Path) -> str | None:
    test = (repo / TRACE_TEST).read_text(encoding="utf-8")
    for needle in ("    def test_f_003_c2(self):\n        self.trace({", "class Schedule:", "import threading",
                   "TRACE_TYPES = {'get_stock': {'stock': 'integer', 'error': 'string'}, 'reserve': {'ok': 'boolean', 'error': 'string'}, "
                   "'set_stock': {'stock': 'integer', 'error': 'string'}}", "RESET = 'reset_state'"):
        if needle not in test:
            return f"{TRACE_TEST} に {needle!r} が無い"
    # トレースのケースを持たない機能の Red テストには足さない
    for rel in ("scaffold/tests/test_f_004.py", "scaffold/tests/test_f_001.py"):
        if "Schedule" in (repo / rel).read_text(encoding="utf-8"):
            return f"トレースのケースを持たない {rel} に順の強制がある"
    # トレースのケースを持たない機能の Red テストは、トレースを足す前と同じバイト（#923 の前の生成物）
    for rel in ("scaffold/tests/test_f_001.py", "scaffold/tests/test_f_002.py"):
        if hashlib.sha256((repo / rel).read_bytes()).hexdigest() != BASE_SHA256[rel]:
            return f"トレースのケースを持たない {rel} が #923 の前の生成物と違う"
    body = bodies(repo)["F-003"]
    return body_has(body, ("| `F-003-C2` | 追加 | 同じ品を同時に引き当てても売り越さない | `TestF003.test_f_003_c2` |",
                           "状態を空に戻す関数 `reset_state()`", "トレースが同時に走らせる関数（`reserve`）",
                           "`checkpoint(\"<段の名前>\")` を呼ぶ"), "トレースのケースを持つ機能")


def trace_kept_out(repo: Path) -> str | None:
    """トレースのケースを持たない機能の本文には、口の行が出ない。"""
    return None if "reset_state" not in bodies(repo)["F-004"] else "トレースのケースを持たない機能の本文に口の行がある"


def trace_perf(repo: Path) -> str | None:
    perf = (repo / "scaffold" / "perf" / "perf_f_003.py").read_text(encoding="utf-8")
    return None if "INPUTS = [{'item': 'a', 'qty': 0}]" in perf else f"性能テストの入力にトレースのケースが混ざった: {perf[:800]}"


def trace_v2(case: str, status: str) -> Callable[[Path], str | None]:
    def post(repo: Path) -> str | None:
        found = bodies(repo)
        if list(found) != ["F-003"]:
            return f"本文を作るのは変えた機能だけのはず: {list(found)}"
        return body_has(found["F-003"], (f"| `{case}` | {status} |",), "v2 の変更")
    return post


def trace_called_moved(repo: Path) -> str | None:
    """v2 でトレースが呼ぶほかの機能の入口（F-005）の出力の型だけを変えた——F-003 は機能が同じでも Red テストが変わるので変更の本文を作る。"""
    found = bodies(repo)
    if list(found) != ["F-003", "F-005"]:
        return f"本文を作るのは F-003（トレースが呼ぶ入口が変わった）と F-005 のはず: {list(found)}"
    return body_has(found["F-003"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-003-C1` | 回帰 |", "| `F-003-C2` | 変更 |"),
                    "トレースが呼ぶ入口が変わった機能")


def reversed_keys(value):
    """入れ子の dict まで、キーの順を逆にした写し（中身は同じ）。"""
    if isinstance(value, dict):
        return {key: reversed_keys(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reversed_keys(item) for item in value]
    return value


def plant_reordered_v2(repo: Path) -> None:
    """v1 で作った Red テストの sha256 を残し、中身が同じで F-003 のキーの順だけ逆にした v2 を置く。"""
    (repo / "before.sha256").write_text(hashlib.sha256((repo / TRACE_TEST).read_bytes()).hexdigest(), encoding="utf-8")
    for rel, body in v2([reversed_keys(STOCK_FEATURES[0])]).items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")


def reordered_kept(repo: Path) -> str | None:
    if "F-003" in bodies(repo):
        return f"キーの順だけ変えた F-003 の本文を作った: {list(bodies(repo))}"
    now = hashlib.sha256((repo / TRACE_TEST).read_bytes()).hexdigest()
    before = (repo / "before.sha256").read_text(encoding="utf-8")
    return None if now == before else f"キーの順だけ変えたのに {TRACE_TEST} のバイトが変わった（{before[:12]} → {now[:12]}）"


def v2_trace(fn: Callable[[dict], None]) -> dict[str, str]:
    feature = copy.deepcopy(STOCK_FEATURES[0])
    fn(feature)
    return {**TRACE_FORMAL, **v2([feature])}


class Case:
    def __init__(self, name: str, code: int, text: str = "", *, ir=None, raw: str | None = None, qa: str | None = None,
                 spec: dict[str, str] | None = None, args: tuple[str, ...] = (), pre: Callable[[Path], None] | None = None,
                 post: Callable[[Path], str | None] | None = None, generate_first: bool = False, impl: str | None = None,
                 extra: dict[str, str] | None = None, root: Path = V1, absent: str = "", env: dict[str, str] | None = None,
                 record: str | None = PASSED_RECORD, infra: bool = True):
        # absent: 出力に現れてはならない文言（対照）。env: 生成のコマンドの環境に重ねるもの（`git` を外す試料）
        self.name, self.code, self.text, self.absent, self.env = name, code, text, absent, env
        self.ir, self.raw, self.qa, self.spec = ir, raw, qa, spec
        self.args, self.pre, self.post = args, pre, post
        self.generate_first, self.impl = generate_first, impl
        # extra: 正本の根からのパス → 中身（v2 の差分など）。root: 試料の版 1 を置く場所（旧い構成なら docs）
        self.extra, self.root = extra or {}, root
        # record: 仕様レビューの記録（`spec-review/v<n>.csv`。#1044）——既定は v1〜v9 のどれにも `抜けた` を置く（pre が版を足しても）。
        # None なら置かない。文字列なら v1〜v9 にその中身を置く
        self.record = record
        # infra: 基盤要件の表（言語 Python に決まった `INFRA_DECIDED`）と根拠の Q&A の行を置く（#2015——表が無ければ scaffold は止まる）。
        # 置くのは Q&A 表を置く試料だけで、Q&A 表が既に根拠の行（`Q-F-001`）を持てば行は足さない。`extra` が表を置けば、そちらで上書きする
        self.infra = infra


def red_run(repo: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-E", "-s", "-m", "unittest", "discover", "-s", "scaffold/tests"],
                          capture_output=True, text=True, cwd=repo)
    return proc.returncode, proc.stdout + proc.stderr


def expect_red(count: int) -> Callable[[Path], str | None]:
    def post(repo: Path) -> str | None:
        code, out = red_run(repo)
        if code == 0:
            return f"Red テストが通った: {out[-300:]}"
        if f"FAILED (failures={count})" not in out:
            return f"失敗が {count} 件の失敗（エラーなし）になっていない: {out[-400:]}"
        if "未実装" not in out and "AssertionError" not in out:
            return f"失敗の理由が出ていない: {out[-300:]}"
        return None
    return post


def expect_green(repo: Path) -> str | None:
    code, out = red_run(repo)
    return None if code == 0 and "OK" in out else f"正しい実装で緑にならない: {out[-400:]}"


def files_written(repo: Path) -> str | None:
    for rel in ("scaffold/openapi.json", "scaffold/types.py", "scaffold/tests/test_f_001.py",
                "scaffold/tests/test_f_002.py", "build/scaffold/issues/F-001.md", "build/scaffold/issues/F-002.md",
                "build/scaffold/issues/issues.json"):
        if not (repo / rel).is_file():
            return f"{rel} が無い"
    if (repo / "build" / "merged").exists():
        return "build/merged/ を書いた（重ね合わせはメモリ上で行う）"
    # nfr を持たない中間表現からは、性能テストを作らない（#852）
    if (repo / "scaffold" / "perf").exists():
        return "nfr を持たない中間表現で scaffold/perf/ を書いた"
    return None


def merge_with_script(repo: Path, out: str = "build/merged", *extra: str) -> Path:
    """`merge-versions.py docs <out>` を走らせ、重ね合わせた全体の根を返す（Issue の本文が指す場所）。"""
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / "merge-versions.py"),
                           str(repo / "docs"), str(repo / out), *extra], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return repo / out


def dev_fingerprint(ir_path: Path, feature: str) -> tuple[int, str]:
    """dev-loop の照合（`spec-gap.md`）が走らせるスクリプトを、そのまま当てる。"""
    proc = subprocess.run([sys.executable, "-I", str(DEV_SCRIPT.get()), str(ir_path), feature],
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip()


def fingerprint_matches(repo: Path, body: str, feature: str, where: str) -> str | None:
    """本文の指紋が `where` の中間表現を指し、そこに dev-loop のスクリプトを当てた出力と一致するか。"""
    found = FINGERPRINT.search(body)
    if not found or found.group(2) != feature:
        return f"本文に {feature} の機能の指紋が無い"
    if found.group(1) != f"{where}/spec/spec_ir.json":
        return f"本文の指紋が {where}/ の中間表現を指していない: {found.group(1)}"
    code, out = dev_fingerprint(repo / found.group(1), feature)
    if code != 0:
        return f"dev-loop のスクリプトが {found.group(1)} で指紋を出せない（exit={code}）"
    return None if out == found.group(3) else f"{found.group(1)} の {feature} の指紋が本文と違う"


def nothing_written(repo: Path) -> str | None:
    if (repo / "scaffold").exists():
        return "scaffold/ を書いた"
    if (repo / "build" / "scaffold" / "issues").exists():
        return "Issue の本文が残っている（前の本文を消していない）"
    return None


def plant_old_issues(repo: Path) -> None:
    old = repo / "build" / "scaffold" / "issues"
    old.mkdir(parents=True)
    (old / "F-009.md").write_text("古い本文\n", encoding="utf-8")


# 入力の指紋（#1707）——spec-review の手順 6 と同じく、`check-review-record.py fingerprint` の出力を `抜けた` の行の `入力の指紋` に写す
RECORD_HEAD_FP = RECORD_HEAD.rstrip("\n") + ",入力の指紋\n"


def fp_record(value: str) -> str:
    return RECORD_HEAD_FP + f"1,2026-11-01,抜けていない,満たさない,10,5,8,40,-,注文,-\n2,2026-11-02,抜けた,満たす,10,5,9,44,-,-,{value}\n"


def stamp(repo: Path) -> None:
    """いまの正本の指紋を、副コマンドで出して記録の表（v1〜v9）の `抜けた` の行に写す。"""
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / "check-review-record.py"), "fingerprint", "--docs", str(repo / "docs")],
                          capture_output=True, text=True)
    assert proc.returncode == 0 and proc.stdout.startswith("sha256:"), f"指紋を出せない: {proc.stdout}{proc.stderr}"
    for number in range(1, 10):
        (repo / "spec-review" / f"v{number}.csv").write_text(fp_record(proc.stdout.strip()), encoding="utf-8")


def stamped(*changes: Callable[[Path], None]) -> Callable[[Path], None]:
    """抜けた時点の指紋を写してから、`changes` を当てる（抜けた後の変更）。"""
    def pre(repo: Path) -> None:
        stamp(repo)
        for change in changes:
            change(repo)
    return pre


def put(rel: str, text: str) -> Callable[[Path], None]:
    def change(repo: Path) -> None:
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return change


def drop(rel: str) -> Callable[[Path], None]:
    return lambda repo: (repo / rel).unlink()


SCREENS_COMMON = str(V1 / "requirements" / "screens" / "common.md")
# 画面の表だけに反映した行（#1707）——反映先が requirements/screens/ を指し、spec/ も印も無い
QA_SCREENS_ONLY = "Q-003,要求確定（画面）,一覧の検索の当て方は？,A: 部分一致 / B: 完全一致,A,理由,A（業務部が回答）,requirements/screens/common.md の検索,反映済み,\n"


def plant_old_contract(repo: Path) -> None:
    plant_old_issues(repo)
    (repo / "scaffold").mkdir()
    (repo / "scaffold" / "openapi.json").write_text("{}\n", encoding="utf-8")


def contract_kept_issues_gone(repo: Path) -> str | None:
    if not (repo / "scaffold" / "openapi.json").is_file():
        return "commit 済みの scaffold/ を消した"
    return nothing_written_issues(repo)


def nothing_written_issues(repo: Path) -> str | None:
    return "前の Issue の本文が残っている" if (repo / "build" / "scaffold" / "issues").exists() else None


def old_issues_kept(repo: Path) -> str | None:
    if not (repo / "build" / "scaffold" / "issues" / "F-009.md").is_file():
        return "--dry-run / --check が前の Issue の本文を消した"
    if (repo / "scaffold").exists():
        return "--dry-run が書いた"
    if (repo / "build" / "merged").exists():
        return "--dry-run / --check が build/merged/ を書いた"
    return None


def body_traceable(repo: Path) -> str | None:
    body = (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")
    lines = body.splitlines()
    if lines[:3] != ["<!-- spec-loop-handoff: v3 -->", "<!-- spec-loop-feature: F-001 -->",
                     "<!-- spec-loop-change: add; base=none -->"]:
        return f"先頭 3 行が印でない: {lines[:3]}"
    positions = [body.find(f"\n{s}\n") for s in ("## 仕様", "## 受入基準", "## Red テスト", "## Q&A の回答", "## 参考資料", "## 作らないもの", "## 仕様の穴を見つけたら")]
    if -1 in positions or positions != sorted(positions):
        return f"節が揃っていないか順が違う: {positions}"
    for needle in ("TestF001.test_f_001_c1", "TestF001.test_f_001_c2", "`F-001-C1`", "`F-001-C2`",
                   "| Q-001 | シルバーで 10000 円未満の割引は？ | A（業務部が回答） | 決定表 4 行目 |",
                   # 機能ではなくケースだけが指す Q&A（受入基準の表の `| Q-002 |` と区別するため、質問まで見る）
                   "| Q-002 | 金額が負なら？ |", "`POST /orders/discount`",
                   "`calc_discount`", "`build/merged/spec/order.md`", "起票元 `開発`", "references/spec-gap.md",
                   "`merge-versions.py docs build/merged --upto 1`", "`docs/v<n>/shared/qa.csv`",
                   "| ケース | 変化 | 確かめること | Red テスト | Q&A |", "| `F-001-C1` | 追加 |", "変化: 追加（v1 の機能）",
                   "実装が無い状態では、ケースの数だけ失敗する。",
                   # 範囲の外の行の無い機能でも、作らないものの節は 3 つの小見出しと「無い」を書く（#851）
                   NOT_BUILT_NONE.format("範囲の外の行"), NOT_BUILT_NONE.format("次の版の候補"),
                   "### 性能予算\n\n" + NO_BUDGET,
                   # 参照の無い機能でも、参考資料の節は受入基準でないことと「無い」を書く（#951）
                   f"## 参考資料\n\n{REFS_NOTE}\n\n{REFS_NONE_TEXT}\n\n## 作らないもの"):
        if needle not in body:
            return f"本文に {needle!r} が無い"
    # 本文の指紋と sha256 と、指しているファイルの実物——中間表現は `merge-versions.py` が書く全体に、dev-loop の照合を当てる
    merge_with_script(repo)
    problem = fingerprint_matches(repo, body, "F-001", "build/merged")
    if problem:
        return problem
    shas = dict(re.findall(r"`([^`]+)`（sha256: `([0-9a-f]{64})`）", body))
    rel = "scaffold/tests/test_f_001.py"
    if rel not in shas:
        return f"本文に {rel} の sha256 が無い"
    if shas[rel] != hashlib.sha256((repo / rel).read_bytes()).hexdigest():
        return f"{rel} の sha256 が実物と違う"
    index = json.loads((repo / "build" / "scaffold" / "issues" / "issues.json").read_text(encoding="utf-8"))
    if [i["title"] for i in index] != ["F-001: 割引額を計算する", "F-002: 注文を取り消せるか"]:
        return f"issues.json の題が違う: {index}"
    if [(i["change"], i["red"]) for i in index] != [("add", ["TestF001.test_f_001_c1", "TestF001.test_f_001_c2"]),
                                                    ("add", ["TestF002.test_f_002_c1"])]:
        return f"issues.json の変化と失敗するはずのテストが違う: {index}"
    other = (repo / "build" / "scaffold" / "issues" / "F-002.md").read_text(encoding="utf-8")
    if "この機能が根拠にした Q&A は無い" not in other:
        return "Q&A の無い機能でそう書いていない"
    return None


def openapi_shape(repo: Path) -> str | None:
    doc = json.loads((repo / "scaffold" / "openapi.json").read_text(encoding="utf-8"))
    problem = path_params_problem(doc)
    if problem:
        return problem
    post = doc["paths"]["/orders/discount"]["post"]
    if post["operationId"] != "calc_discount" or "400" not in post["responses"] or "requestBody" not in post:
        return f"POST の入口が違う: {post}"
    # パスの変数を持たない入口は #289 の前と同じ形——既存の `scaffold/` の `--check` を古くしない（基準 4）
    if "parameters" in post or post["requestBody"]["content"]["application/json"]["schema"]["$ref"] != "#/components/schemas/CalcDiscountInput":
        return f"パスの変数を持たない POST の形が変わった: {post}"
    if any(name.endswith("Body") for name in doc["components"]["schemas"]):
        return "パスの変数を持たない入口にボディの型を作った"
    get = doc["paths"]["/orders/cancelable"]["get"]
    if "requestBody" in get or [p["name"] for p in get["parameters"]] != ["shipped"] or "400" in get["responses"]:
        return f"GET の入口が違う: {get}"
    types = (repo / "scaffold" / "types.py").read_text(encoding="utf-8")
    for needle in ("class CalcDiscountInput(TypedDict):", "    amount: int", "    rank: Literal['silver', 'gold']",
                   "class CalcDiscountError(TypedDict):", "    shipped: bool"):
        if needle not in types:
            return f"types.py に {needle!r} が無い"
    if "class CanCancelError" in types:
        return "errors の無い入口に Error の型を作った"
    return None


def path_params_problem(doc: dict) -> str | None:
    """OpenAPI の最低限の妥当性: 各パスの `{x}` がすべて `in: path`・必須で宣言され、パスに無い宣言が無く、
    クエリ・ボディに重ねていない（#289）。"""
    schemas = doc["components"]["schemas"]
    for path, ops in doc["paths"].items():
        names = re.findall(r"\{([^{}]*)\}", path)
        for method, op in ops.items():
            params = op.get("parameters", [])
            declared = [p["name"] for p in params if p["in"] == "path"]
            if sorted(declared) != sorted(names):
                return f"{method.upper()} {path}: path パラメータ {declared} がパスの変数 {names} と違う"
            if any(not p.get("required") for p in params if p["in"] == "path"):
                return f"{method.upper()} {path}: path パラメータが必須でない"
            if any(p["name"] in names for p in params if p["in"] != "path"):
                return f"{method.upper()} {path}: パスの変数をクエリにも重ねた"
            ref = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {}).get("$ref")
            if ref and set(schemas[ref.rsplit("/", 1)[1]]["properties"]) & set(names):
                return f"{method.upper()} {path}: パスの変数をボディにも重ねた"
    return None


PY_SCHEMA_TYPES = {"str": "string", "int": "integer", "float": "number", "bool": "boolean"}


def typed_dict_fields(types: str) -> dict[str, dict[str, dict]]:
    """`types.py` の型ごとの項目と、その注釈から戻した JSON Schema の候補。`pass` だけの型は項目が無い。
    候補は `{"types": 許される type の集合, "enum": 値の並び（Literal のときだけ）}`。
    `Literal[...]` は値しか持たない——number の enum の値がすべて整数なら integer と区別できないので、
    整数だけなら integer と number の両方を許し、float が 1 つでもあれば number だけを許す（#318 の N1）。"""
    fields: dict[str, dict[str, dict]] = {}
    names = set(re.findall(r"^class (\w+)\(TypedDict\):", types, flags=re.MULTILINE))
    for block in re.findall(r"^class (\w+)\(TypedDict\):\n((?:    .+\n)+)", types, flags=re.MULTILINE):
        fields[block[0]] = {}
        for field, note in re.findall(r"^    (\w+): (.+)$", block[1], flags=re.MULTILINE):
            # `<型> | None` は null を許す項目（#487）——OpenAPI では `type` に `"null"` を足し、enum にも null を足す
            allow_null = note.endswith(" | None")
            note = note.removesuffix(" | None")
            if note.startswith("list["):
                # 配列（#1300）は中の型を見ない——OpenAPI の側が `items` を持つ
                fields[block[0]][field] = {"types": {"array"}}
            elif note in names:
                fields[block[0]][field] = {"types": {"object"}}  # 入れ子のオブジェクトは名前つきの TypedDict
            elif note.startswith("Literal[") and note.endswith("]"):
                values = ast.literal_eval("[" + note[len("Literal["):-1] + "]")
                kinds = {PY_SCHEMA_TYPES[type(value).__name__] for value in values}
                if kinds == {"integer"}:
                    kinds = {"integer", "number"}
                elif kinds == {"integer", "number"}:
                    kinds = {"number"}
                elif len(kinds) != 1:
                    kinds = set()
                fields[block[0]][field] = {"types": kinds, "enum": values}
            else:
                fields[block[0]][field] = {"types": {PY_SCHEMA_TYPES.get(note, note)}}
            if allow_null:
                fields[block[0]][field]["nullable"] = True
    return fields


def schema_matches(schema: dict, expected: dict) -> bool:
    """OpenAPI の項目の schema が、`types.py` の注釈から戻した候補に合うか。"""
    kind, enum = schema.get("type"), expected.get("enum")
    if expected.get("nullable"):
        if not isinstance(kind, list) or len(kind) != 2 or kind[1] != "null":
            return False
        kind, enum = kind[0], None if enum is None else enum + [None]
    if not isinstance(kind, str) or kind not in expected["types"]:
        return False
    if kind in ("array", "object"):
        return True  # 中の項目は、types.py の入れ子の型と別に見る（#1300）
    if enum is not None:
        return set(schema) == {"type", "enum"} and schema["enum"] == enum
    return set(schema) == {"type"}


def input_split_problem(doc: dict, types: str) -> str | None:
    """入口ごとに、パラメータとボディを合わせると `<Base>Input` がちょうど復元できる（#318）。
    名前・schema・必須のどれかが落ちても、`<Base>Input` が入力の一部しか持たなくても赤にする。
    `<Base>Input` の項目と schema は、中間表現から OpenAPI とは別に生成される `types.py` の同名の型と突き合わせる
    ——OpenAPI の中だけで比べると、Input・パラメータ・ボディから同じ項目が一緒に落ちたとき、
    同じ schema が一緒に変わったとき（`types.py` は OpenAPI の schema を作る `schema_of` を通らない）に気づけない。"""
    schemas = doc["components"]["schemas"]
    typed = typed_dict_fields(types)
    for name in schemas:
        if not name.endswith("Input"):
            continue
        expected = typed.get(name, {})
        if sorted(schemas[name]["properties"]) != sorted(expected):
            return f"{name} の項目 {sorted(schemas[name]['properties'])} が types.py の {sorted(expected)} と違う"
        for field, schema in schemas[name]["properties"].items():
            if not schema_matches(schema, expected[field]):
                return f"{name} の項目 {field} の schema {schema} が types.py の {expected[field]} と違う"
    for path, ops in doc["paths"].items():
        for method, op in ops.items():
            where = f"{method.upper()} {path}"
            output = op["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].rsplit("/", 1)[1]
            whole = schemas[output.removesuffix("Output") + "Input"]
            fields = whole["properties"]
            if whole["required"] != sorted(fields):
                return f"{where}: 入力の型の required が全項目でない"
            seen = []
            for p in op.get("parameters", []):
                if not p.get("required"):
                    return f"{where}: {p['in']} パラメータ {p['name']} が必須でない"
                if p["schema"] != fields.get(p["name"]):
                    return f"{where}: {p['in']} パラメータ {p['name']} の schema が入力の型と違う"
                seen.append(p["name"])
            ref = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {}).get("$ref")
            if ref:
                body = schemas[ref.rsplit("/", 1)[1]]
                if body["required"] != sorted(body["properties"]):
                    return f"{where}: ボディの型の required が全項目でない"
                for name, schema in body["properties"].items():
                    if schema != fields.get(name):
                        return f"{where}: ボディの項目 {name} の schema が入力の型と違う"
                    seen.append(name)
            if sorted(seen) != sorted(fields):
                return f"{where}: パラメータとボディの項目 {sorted(seen)} が入力の型の項目 {sorted(fields)} と違う"
    return None


def path_vars_declared(repo: Path) -> str | None:
    doc = json.loads((repo / "scaffold" / "openapi.json").read_text(encoding="utf-8"))
    problem = path_params_problem(doc)
    if problem:
        return problem
    post = doc["paths"].get("/orders/{rank}/discount", {}).get("post")
    if post is None or post["requestBody"]["content"]["application/json"]["schema"]["$ref"] != "#/components/schemas/CalcDiscountBody":
        return f"POST の入口がパスの変数を除いたボディを指さない: {post}"
    if list(doc["components"]["schemas"]["CalcDiscountBody"]["properties"]) != ["amount"]:
        return "CalcDiscountBody がパスの変数を除いた項目でない"
    get = doc["paths"].get("/orders/{shipped}", {}).get("get")
    if get is None or [(p["name"], p["in"]) for p in get["parameters"]] != [("shipped", "path"), ("limit", "query")]:
        return f"GET の入口のパラメータが違う: {get}"
    # 型と Red テストは変わらない——関数はパスの変数も入力の項目として受け取る
    if "    rank: Literal['silver', 'gold']" not in (repo / "scaffold" / "types.py").read_text(encoding="utf-8"):
        return "型からパスの変数が落ちた"
    return None


def path_vars_only(repo: Path) -> str | None:
    doc = json.loads((repo / "scaffold" / "openapi.json").read_text(encoding="utf-8"))
    problem = path_params_problem(doc)
    if problem:
        return problem
    post = doc["paths"]["/orders/{rank}/{amount}"]["post"]
    if "requestBody" in post or [p["name"] for p in post["parameters"]] != ["rank", "amount"]:
        return f"入力がすべてパスの変数の入口が違う: {post}"
    return None


def path_vars_put_delete(repo: Path) -> str | None:
    doc = json.loads((repo / "scaffold" / "openapi.json").read_text(encoding="utf-8"))
    put = doc["paths"].get("/orders/{rank}/discount", {}).get("put")
    if put is None or put["requestBody"]["content"]["application/json"]["schema"]["$ref"] != "#/components/schemas/CalcDiscountBody":
        return f"PUT の入口がパスの変数を除いたボディを指さない: {put}"
    delete = doc["paths"].get("/orders/{shipped}", {}).get("delete")
    if delete is None or "requestBody" in delete or [(p["name"], p["in"]) for p in delete["parameters"]] != [("shipped", "path"), ("limit", "query")]:
        return f"DELETE の入口のパラメータが違う: {delete}"
    return None


def with_path_vars_put_delete(ir: dict) -> None:
    with_path_vars(ir)
    f1(ir)["operation"]["method"] = "PUT"
    ir["features"][1]["operation"]["method"] = "DELETE"


def with_path_vars(ir: dict) -> None:
    f1(ir)["operation"]["path"] = "/orders/{rank}/discount"
    second = ir["features"][1]
    second["operation"]["path"] = "/orders/{shipped}"
    second["operation"]["input"]["limit"] = {"type": "integer"}
    second["cases"][0]["input"]["limit"] = 1


def deterministic(repo: Path) -> str | None:
    before = {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and "scaffold" in p.parts}
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)],
                          capture_output=True, text=True)
    after = {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and "scaffold" in p.parts}
    return None if proc.returncode == 0 and before == after else "2 回目の生成でバイトが違う"


def edit_ir_file(repo: Path) -> None:
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    ir["features"][0]["cases"][0]["expected"]["discount"] = 5
    path.write_text(json.dumps(ir, ensure_ascii=False), encoding="utf-8")


def drop_feature(repo: Path) -> None:
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    ir["features"] = ir["features"][:1]
    path.write_text(json.dumps(ir, ensure_ascii=False), encoding="utf-8")


def hand_edit(repo: Path) -> None:
    path = repo / "scaffold" / "tests" / "test_f_001.py"
    path.write_text(path.read_text(encoding="utf-8").replace("'discount': 0", "'discount': 1"), encoding="utf-8")


def drop_feature_and_plant_own_test(repo: Path) -> None:
    drop_feature(repo)
    (repo / "scaffold" / "tests" / "test_mine.py").write_text("# 自分で書いたテスト\n", encoding="utf-8")


def stale_test_removed(repo: Path) -> str | None:
    if (repo / "scaffold" / "tests" / "test_f_002.py").exists():
        return "消した機能の Red テストが残っている"
    if not (repo / "scaffold" / "tests" / "test_mine.py").is_file():
        return "生成の印の無いテストを消した"
    return None


def impl_module_used(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_001.py").read_text(encoding="utf-8")
    body = (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")
    if "IMPL_MODULE = 'app.core'" not in test:
        return "Red テストが中間表現の impl_module を使っていない"
    if "モジュール `app.core`" not in body:
        return "Issue の本文が中間表現の impl_module を指していない"
    return None


def hand_edit_impl_module(repo: Path) -> None:
    # 全部の Red テストを一様に書き換える——検査する相手から読む `--check` なら新しいと言ってしまう
    for path in (repo / "scaffold" / "tests").glob("test_*.py"):
        path.write_text(path.read_text(encoding="utf-8").replace("spec_impl", "hacked_mod"), encoding="utf-8")


def crlf_test(repo: Path) -> None:
    path = repo / "scaffold" / "tests" / "test_f_001.py"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))


def break_write(repo: Path) -> None:
    # 書き込みの途中で OSError——`types.py` をディレクトリにして、題を変えて作り直させる
    types = repo / "scaffold" / "types.py"
    types.unlink()
    (types / "x").mkdir(parents=True)
    path = repo / IR_FILE
    path.write_text(path.read_text(encoding="utf-8").replace('"注文"', '"注文2"'), encoding="utf-8")


def issues_gone(repo: Path) -> str | None:
    if (repo / "build" / "scaffold" / "issues").exists():
        return "前の Issue の本文が残っている"
    return None


def plant_draft_spec(repo: Path) -> None:
    draft = repo / V1 / "spec" / ".draft"
    draft.mkdir()
    (draft / "order.md").write_text(SPEC + "上限は TBD。\n", encoding="utf-8")


ONE = edit(lambda ir: None)

# ---- 版（v2 は v1 からの差分だけ）
V2_CHANGED = copy.deepcopy(IR["features"][0])
V2_CHANGED["cases"][0]["expected"] = {"discount": 300}  # v2 でシルバーの割引を変えた
V2_RETURN = {
    "id": "F-003", "title": "返品できるか", "source": ["spec/return.md"], "qa": ["Q-004"],
    "operation": {"id": "can_return", "method": "GET", "path": "/orders/returnable",
                  "input": {"days": {"type": "integer"}}, "output": {"ok": {"type": "boolean"}}},
    "cases": [{"id": "F-003-C1", "title": "7 日以内なら返品できる", "input": {"days": 3}, "expected": {"ok": True}, "qa": ["Q-004"]}],
}
# v2 で出力に項目を足した（C1 の期待は変わる。失敗のケース C2 は前の版の実装で緑のまま）
V2_OUTPUT_ADDED = copy.deepcopy(V2_CHANGED)
V2_OUTPUT_ADDED["operation"]["output"]["rate"] = {"type": "integer"}
V2_OUTPUT_ADDED["cases"][0]["expected"] = {"discount": 300, "rate": 3}
# v2 で割引の型を number に広げただけ（期待は同じ）——前の版の実装はどのケースも緑のまま
V2_WIDENED = copy.deepcopy(IR["features"][0])
V2_WIDENED["operation"]["output"]["discount"] = {"type": "number"}
# v2 で割引の出力に null を許しただけ（期待は同じ）——前の版の実装はどのケースも緑のまま（#487）
V2_NULLABLE = copy.deepcopy(IR["features"][0])
V2_NULLABLE["operation"]["output"]["discount"]["nullable"] = True
QA_V2 = "Q-004,要求確定,返品は何日まで？,A: 7 日 / B: 14 日,A,理由,A（業務部が回答）,spec/return.md,反映済み,\n"
RETURN_SPEC = "# 返品\n\n7 日以内。\n"


# ---- 実装の状態（#294。Red テストと受入基準は、実装が前の版の状態にあることを前提にしない）
# #281: 前の版の実装がもう満たす追加・変更——既存の振る舞いのケースを足す・入力だけ変える
V2_SAME_ADDED = copy.deepcopy(IR["features"][0])
V2_SAME_ADDED["cases"].append({"id": "F-001-C3", "title": "ゴールドの 5000 円は割引なし",
                               "input": {"rank": "gold", "amount": 5000}, "expected": {"discount": 0}})
V2_INPUT_ONLY = copy.deepcopy(IR["features"][0])
V2_INPUT_ONLY["cases"][0]["input"] = {"rank": "silver", "amount": 5000}
# #281: 型を number から integer に狭める（v1 は number。v2 は試料の元の integer に戻す）
V1_NUMBER = edit(lambda ir: f1(ir)["operation"]["output"]["discount"].update(type="number"))
# v2 の変更（V2_CHANGED: シルバーの割引 300）をもう実装した（#282・B）
V2_IMPL = GOOD_IMPL.replace('    return {"discount": 0}', '    return {"discount": 300 if rank == "silver" else 0}')
# どちらの版の期待も満たさない（シルバーの割引 7）
NEITHER_IMPL = GOOD_IMPL.replace('    return {"discount": 0}', '    return {"discount": 7 if rank == "silver" else 0}')
# v2 で入力 amount を total に改名した——実装すると、前の版の Red テストは呼び出しでエラーになる（#294 の 1 パス目）
V2_RENAMED = copy.deepcopy(IR["features"][0])
V2_RENAMED["operation"]["input"] = {("total" if k == "amount" else k): v
                                    for k, v in V2_RENAMED["operation"]["input"].items()}
for _case in V2_RENAMED["cases"]:
    _case["input"] = {("total" if k == "amount" else k): v for k, v in _case["input"].items()}
RENAMED_IMPL = GOOD_IMPL.replace("rank, amount", "rank, total").replace("amount < 0", "total < 0")
RENAMED_NEITHER_IMPL = NEITHER_IMPL.replace("rank, amount", "rank, total").replace("amount < 0", "total < 0")
# v2 で必須の入力 coupon を足した——前の版の状態の実装には、作業中の版の Red テストが呼び出しでエラーになる（#294 の 2 パス目）
V2_NEW_INPUT = copy.deepcopy(IR["features"][0])
V2_NEW_INPUT["operation"]["input"]["coupon"] = {"type": "boolean"}
for _case in V2_NEW_INPUT["cases"]:
    _case["input"]["coupon"] = False
# v2 で関数（operation.id）を改名した——前の版の Red テストは「未実装」で落ちる
V2_OP_RENAMED = copy.deepcopy(IR["features"][0])
V2_OP_RENAMED["operation"]["id"] = "compute_discount"
OP_RENAMED_NEITHER_IMPL = NEITHER_IMPL.replace("def calc_discount(", "def compute_discount(")


def v2(features: list[dict], qa: str | None = HEADER + QA_V2, removed: str | None = None,
       spec: dict[str, str] | None = None, top: dict | None = None) -> dict[str, str]:
    files = {str(V2 / "spec" / "spec_ir.json"): json.dumps({**(top or {}), "features": features}, ensure_ascii=False,
                                                            indent=2)}
    if qa is not None:
        files[str(V2 / "shared" / "qa.csv")] = qa
    if removed is not None:
        files[str(V2 / "removed.csv")] = "種類,対象,理由\n" + removed
    for rel, body in (spec or {"return.md": RETURN_SPEC}).items():
        files[str(V2 / "spec" / rel)] = body
    return files


ISSUES = Path("build") / "scaffold" / "issues"


def bodies(repo: Path) -> dict[str, str]:
    """{機能の id: 本文}（作った本文だけ）。"""
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted((repo / ISSUES).glob("F-*.md"))}


def body_has(body: str, needles: tuple[str, ...], what: str) -> str | None:
    for needle in needles:
        if needle not in body:
            return f"{what}の本文に {needle!r} が無い"
    return None


# 仮回答の印（#875。`references/handoff-issue.md` の「仮回答の印」の写し——下の突き合わせが本体の定数と原本を見る）
PROVISIONAL_LINE = "- 仮回答: "
PROVISIONAL_CELL = "（暫定）"


def unmarked(body: str, what: str) -> str | None:
    """依存しない本文は印を持たない（行もセルも）。"""
    if PROVISIONAL_LINE in body or PROVISIONAL_CELL in body:
        return f"{what}の本文に、依存していない仮回答の印がある"
    return None


def provisional_marked(repo: Path) -> str | None:
    """Q-001（暫定反映）は F-001 の機能とケース C1 が指し、Q-002（反映済み）はケース C2 が指す。F-002 は Q&A を指さない。"""
    found = bodies(repo)
    one = found.get("F-001", "")
    lines = [line for line in one.splitlines() if line.startswith(PROVISIONAL_LINE)]
    if len(lines) != 1 or not lines[0].startswith(f"{PROVISIONAL_LINE}Q-001（状態 `暫定反映`"):
        return f"F-001 の本文の仮回答の行が 1 本で Q-001 だけを挙げていない: {lines}"
    if lines and "Q-002" in lines[0]:
        return "確定の Q-002 を仮回答の行に挙げた"
    spec = one.split("## 仕様", 1)[1].split("## 受入基準", 1)[0]
    if lines[0] not in spec:
        return "仮回答の行が ## 仕様 の節に無い"
    rows = {cid: row for row, cid in re.findall(r"^(\| `(F-001-C[0-9])` .*)$", one, flags=re.MULTILINE)}
    if not rows.get("F-001-C1", "").endswith("| Q-001（暫定） |"):
        return f"暫定の Q-001 を根拠にするケースに印が無い: {rows.get('F-001-C1')!r}"
    if not rows.get("F-001-C2", "").endswith("| Q-002 |"):
        return f"確定の Q-002 を根拠にするケースに印が付いた: {rows.get('F-001-C2')!r}"
    return unmarked(found.get("F-002", ""), "依存しない F-002 ")


def provisional_feature_only(repo: Path) -> str | None:
    """暫定の Q-001 を機能の qa だけが指す（どのケースも指さない）——行は付き、表のセルには付かない。"""
    one = bodies(repo).get("F-001", "")
    if f"{PROVISIONAL_LINE}Q-001（" not in one:
        return "機能の qa だけが指す暫定の No を、仮回答の行に挙げていない"
    return "ケースが指さないのに表に印を付けた" if PROVISIONAL_CELL in one else None


# #1984: どの機能の振る舞いにも効かないと決めた暫定の行（中間表現の最上位の `provisional_unaffecting`）——反映先が目的の表だけの行（Issue の再現の形）
QA_PROVISIONAL_PURPOSE = ("Q-005,要求確定（目的）,目的の指標をどう測るか,A: 月次 / B: 週次,A,理由,A（暫定で採用。業務部 2026-10-21 の指示）,"
                          "requirements/purposes.csv,暫定反映,\n")
UNAFF_REASON = "目的の指標の測り方で、どの機能の振る舞いにも効かない"


def unaffecting_listed(*numbers: str, value=None) -> Callable[[dict], dict]:
    """中間表現の最上位の `provisional_unaffecting` に番号を試料の理由で挙げる（`value` を渡せばそのまま置く——形の試料）。"""
    def fn(ir: dict) -> None:
        ir["provisional_unaffecting"] = value if value is not None else [{"qa": no, "reason": UNAFF_REASON} for no in numbers]
    return edit(fn)


def unaffecting_inert(repo: Path) -> str | None:
    """挙げた行（Q-005）を Q&A 表から消し、キーも消して作り直しても、`scaffold/` と Issue の本文が 1 バイトも変わらない
    （機能のオブジェクトの外で、どの本文にも印を付けない。#1984）。"""
    def snapshot() -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and "scaffold" in p.parts}
    before = snapshot()
    for body in bodies(repo).values():
        if "Q-005" in body or PROVISIONAL_LINE in body or PROVISIONAL_CELL in body:
            return "Issue に効かない暫定の行が本文に現れた"
    path = repo / IR_FILE
    ir = json.loads(path.read_text(encoding="utf-8"))
    del ir["provisional_unaffecting"]
    path.write_text(json.dumps(ir, ensure_ascii=False), encoding="utf-8")
    qa_path = repo / V1 / "shared" / "qa.csv"
    qa_path.write_text(qa_path.read_text(encoding="utf-8").replace(QA_PROVISIONAL_PURPOSE, ""), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo), "--provisional"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return f"挙げた行とキーを消した作り直しが通らない: {proc.stdout}{proc.stderr}"
    return None if snapshot() == before else "provisional_unaffecting の有無で scaffold/ か Issue の本文が変わった"


def provisional_resolved(repo: Path) -> str | None:
    """v1 で暫定だった Q-001 を v2 で確定した——v2 の変更の本文は印を持たない。"""
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは変えた機能だけのはず: {list(found)}"
    return unmarked(found["F-001"], "確定した後の変更の")


def provisional_cited_by_feature_only(ir: dict) -> None:
    ir["features"][0]["cases"][0].pop("qa")


def sections_in_order(body: str) -> bool:
    positions = [body.find(f"\n{s}\n") for s in ("## 仕様", "## 受入基準", "## Red テスト", "## Q&A の回答", "## 参考資料", "## 作らないもの", "## 仕様の穴を見つけたら")]
    return -1 not in positions and positions == sorted(positions)


def v2_changed(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_001.py").read_text(encoding="utf-8")
    if "'discount': 300" not in test or "'discount': 0" in test:
        return "v2 で変えた機能のケースが Red テストに入っていない（v1 のまま）"
    if not (repo / "scaffold" / "tests" / "test_f_002.py").is_file():
        return "v2 で触っていない機能の Red テストが無い（契約は全体から作る）"
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのは変えた機能だけのはず: {list(found)}"
    body = found["F-001"]
    if body.splitlines()[:3] != ["<!-- spec-loop-handoff: v3 -->", "<!-- spec-loop-feature: F-001 -->",
                                 "<!-- spec-loop-change: modify; base=v1 -->"]:
        return f"変更の印でない: {body.splitlines()[:3]}"
    if not sections_in_order(body):
        return "変更の本文の節が揃っていない"
    index = json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))
    if index != [{"feature": "F-001", "title": "F-001: 割引額を計算する（v2 で変更）", "change": "modify",
                  "body": "F-001.md", "red": ["TestF001.test_f_001_c1"]}]:
        return f"issues.json が違う: {index}"
    return body_has(body, ("| `F-001-C1` | 変更 |", "| `F-001-C2` | 回帰 |", "変化: 変更（v1 の時点から v2 で変えた機能）",
                           "`merge-versions.py docs build/merged --upto 2`", "**`回帰` のケースも緑であること**",
                           "前の版の実装の上で失敗しうるのは `追加`・`変更` のケース（1 件）だけで",
                           "**ほかの機能は、周の前に緑だった Red テストが、周の後も緑のままであること**"), "変更")


def v2_removed(repo: Path) -> str | None:
    if (repo / "scaffold" / "tests" / "test_f_002.py").exists():
        return "v2 で消した機能の Red テストを作った"
    if not (repo / "scaffold" / "tests" / "test_f_001.py").is_file():
        return "残る機能の Red テストが無い"
    found = bodies(repo)
    if list(found) != ["F-002"]:
        return f"本文を作るのは消した機能だけのはず: {list(found)}"
    body = found["F-002"]
    if body.splitlines()[2] != "<!-- spec-loop-change: remove; base=v1 -->":
        return f"撤去の印でない: {body.splitlines()[:3]}"
    if not sections_in_order(body):
        return "撤去の本文の節が揃っていない"
    if "sha256: `" in body.split("## Red テスト", 1)[1]:
        return "撤去の本文が消した Red テストの sha256 を持つ"
    # 撤去の本文は前の版の全体を指す（#290 の P1-8）——本文のコマンドで作り、仕様の原文と指紋がそこで辿れる
    command = "`merge-versions.py docs build/merged-v1 --upto 1`"
    if command not in body:
        return f"撤去の本文に前の版の全体の作り方 {command} が無い"
    # 末尾の照合は、どちらのコマンドで作った全体に何を当てるかを名指しする（1 パス目 CR4）
    if ("`build/merged-v1/spec/spec_ir.json` での機能の指紋が上と違うか" not in body
            or "`build/merged/spec/spec_ir.json` にこの機能が残っているなら" not in body):
        return "撤去の本文の末尾が、前の版の全体での一致と作業中の版の全体での不在を分けて書いていない"
    # 文言ではなく、本文に書いたコマンドそのものを走らせる（1 パス目 CR8）
    written = command.strip("`").split()[1:]
    old = merge_with_script(repo, written[1], *written[2:])
    sources = re.search(r"^- 仕様の原文（v1 の時点）: (.+)$", body, flags=re.MULTILINE)
    paths = re.findall(r"`([^`]+)`", sources.group(1)) if sources else []
    if not paths or any(not p.startswith("build/merged-v1/") or not (repo / p).is_file() for p in paths):
        return f"撤去の本文の仕様の原文が、前の版の全体の中に辿れない: {paths}"
    problem = fingerprint_matches(repo, body, "F-002", "build/merged-v1")
    if problem:
        return problem
    # 作業中の版の全体には、その機能が無い（dev-loop のスクリプトは 3）。陽性対照: 前の版の全体には在る
    code, _ = dev_fingerprint(merge_with_script(repo) / "spec" / "spec_ir.json", "F-002")
    if code != 3:
        return f"作業中の版の全体で、撤去した機能が「無い」にならない（exit={code}）"
    if dev_fingerprint(old / "spec" / "spec_ir.json", "F-002")[0] != 0:
        return "前の版の全体に撤去した機能が無い（試料が判別しない）"
    # 読めない全体は「無い」（3）ではなく「比べていない」（2）——3 だと読み損ねで撤去が確かめられたことになる（2 パス目 CR2-3）
    code, _ = dev_fingerprint(repo / "build" / "merged-missing" / "spec" / "spec_ir.json", "F-002")
    if code != 2:
        return f"読めない中間表現で、dev-loop のスクリプトが 2 を返さない（exit={code}）"
    return body_has(body, ("理由: 取り消しはやめる", "撤去する API: `GET /orders/cancelable`", "| `F-002-C1` | 削除 |",
                           "—（`scaffold/tests/test_f_002.py` ごと消した）", "モジュール `spec_impl` の関数 `can_cancel`",
                           "python3 -m unittest discover -s scaffold/tests\n", "この機能が根拠にした Q&A は無い",
                           "## 作らないもの\n\n撤去の Issue なので、作るものは無い——消した機能の代わりを作らない。\n\n## 仕様の穴を見つけたら",
                           "## 参考資料\n\n撤去の Issue なので、参考資料は無い——消した機能の画面・流れを作らない。\n\n## 作らないもの"),
                    "撤去")


def outcomes(repo: Path) -> dict[str, str]:
    """{テストの id: ok／FAIL／ERROR}（`unittest -v` の行から）。"""
    proc = subprocess.run([sys.executable, "-E", "-s", "-m", "unittest", "discover", "-v", "-s", "scaffold/tests"],
                          capture_output=True, text=True, cwd=repo)
    return dict((m.group(1), m.group(2)) for m in re.finditer(r"^\S+ \(([^)]+)\) \.\.\. (ok|FAIL|ERROR)$",
                                                               proc.stderr, flags=re.MULTILINE))


def removal_before_after(repo: Path) -> str | None:
    """撤去の受入基準が、同じ版で足した機能が未実装のままでも満たせる（前後で緑の集合が減らない）。"""
    body = bodies(repo).get("F-002", "")
    if "周の前に緑だった Red テストが、周の後も緑のままであること" not in body:
        return "撤去の本文の受入基準が、周の前後を比べる形でない"
    if "ほかの Red テストがすべて緑のまま" in body:
        return "撤去の本文が、同じ版の未実装の追加と両立しない受入基準を残している"
    before = outcomes(repo)
    # 陽性対照: 撤去の前は「全部が緑」ではない（F-003 が未実装）——#280 の行き止まりがこの試料で起きている
    if not before or all(v == "ok" for v in before.values()):
        return f"試料が #280 を再現していない（撤去の前に全部が緑か、何も走らない）: {before}"
    (repo / "spec_impl.py").write_text(GOOD_IMPL.split("\n\n\ndef can_cancel")[0] + "\n", encoding="utf-8")
    after = outcomes(repo)
    lost = sorted(t for t, v in before.items() if v == "ok" and after.get(t) != "ok")
    return f"撤去の後に緑でなくなった: {lost}" if lost else None


def red_check_wrote_nothing(repo: Path) -> str | None:
    """`--red-check` は前の版の Red テストを一時ディレクトリに作る——`scaffold/tests/` と根に置かない。"""
    tests = sorted(p.name for p in (repo / "scaffold" / "tests").glob("test_*.py"))
    if tests != ["test_f_001.py", "test_f_003.py"]:
        return f"scaffold/tests/ に前の版の Red テストが残った: {tests}"
    if (repo / "tests").exists():
        return "正本リポジトリの根に tests/ を作った"
    cache = sorted(str(p.relative_to(repo)) for p in repo.rglob("*.pyc"))
    if cache:
        return f"正本リポジトリにバイトコードを書いた: {cache}"
    return None


def v2_added(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-003"]:
        return f"本文を作るのは足した機能だけのはず: {list(found)}"
    body = found["F-003"]
    if body.splitlines()[2] != "<!-- spec-loop-change: add; base=v1 -->":
        return f"追加の印でない: {body.splitlines()[:3]}"
    return body_has(body, ("`build/merged/spec/return.md`", "| Q-004 | 返品は何日まで？ |", "| `F-003-C1` | 追加 |",
                           "変化: 追加（v2 で足した機能）"), "追加")


# v2 でケースを足し・消し・題だけ変える（C1 は題だけ・C2 は消す・C3 を足す）
V2_CASES = copy.deepcopy(IR["features"][0])
V2_CASES["cases"] = [dict(V2_CASES["cases"][0], title="シルバーの少額は割引しない"),
                     {"id": "F-001-C3", "title": "ゴールドは 10% 割引", "input": {"rank": "gold", "amount": 1000},
                      "expected": {"discount": 100}}]


def v2_cases(repo: Path) -> str | None:
    body = bodies(repo).get("F-001", "")
    problem = body_has(body, ("| `F-001-C1` | 回帰 | シルバーの少額は割引しない |", "| `F-001-C3` | 追加 |",
                              "削除したケース（Red テストから外した。その振る舞いはもう求めない）: `F-001-C2` 金額が負なら拒否する"),
                       "ケースを変えた機能")
    if problem:
        return problem
    index = json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))
    return None if index[0]["red"] == ["TestF001.test_f_001_c3"] else f"失敗するはずのテストが違う: {index}"


def v2_nothing_changed(repo: Path) -> str | None:
    found = bodies(repo)
    index = json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))
    return None if not found and index == [] else f"機能が変わっていないのに本文を作った: {list(found)} {index}"


def add_v3(repo: Path) -> None:
    """v2 で作った後に v3 を足す（F-001 の題を変える）——本文の再現コマンドは v2 の全体を作り直せること（#262 の R2）。

    **v3 は F-001 そのものを変える**——指紋は機能単位なので、ほかの機能や全体の題だけを変える v3 では、
    版を指定しなくても指紋が合い、下の陽性対照が判別しない。
    """
    path = repo / "docs" / "v3" / "spec" / "spec_ir.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"features": [dict(V2_CHANGED, title="割引額を計算する（v3）")]}, ensure_ascii=False),
                    encoding="utf-8")


def sha_reproducible_after_v3(repo: Path) -> str | None:
    body = bodies(repo)["F-001"]
    ir = repo / "build" / "merged" / "spec" / "spec_ir.json"
    expected = FINGERPRINT.search(body).group(3)
    # 陽性対照: 版を指定しないと v3 まで重なり、本文の指紋と合わない
    merge_with_script(repo)
    if dev_fingerprint(ir, "F-001")[1] == expected:
        return "v3 を足しても F-001 の指紋が変わらない（試料が判別しない）"
    command = re.search(r"`(merge-versions\.py [^`]+)`", body).group(1).split()[1:]
    merge_with_script(repo, command[1], *command[2:])
    return None if dev_fingerprint(ir, "F-001")[1] == expected else f"本文のコマンド {command} で作った中間表現の指紋が本文と違う"


# v2 で F-002 の題だけを変える——F-001 とは関係の無い機能の編集（#290 の CR5）
V2_OTHER = dict(IR["features"][1], title="注文を取り消せるか（v2 で言い換え）")


def note_before_unrelated(repo: Path) -> None:
    """v2 で F-001 を変えて作った本文の指紋と、全体の sha256 を控え、F-002 だけを直す（同じ版の作り直しの経路）。"""
    body = bodies(repo)["F-001"]
    whole = merge_with_script(repo) / "spec" / "spec_ir.json"
    note = {"fingerprint": FINGERPRINT.search(body).group(3), "whole": hashlib.sha256(whole.read_bytes()).hexdigest()}
    (repo.parent / "before.json").write_text(json.dumps(note), encoding="utf-8")
    shutil.rmtree(repo / "build" / "merged")
    (repo / V2 / "spec" / "spec_ir.json").write_text(json.dumps({"features": [V2_CHANGED, V2_OTHER]}, ensure_ascii=False),
                                                     encoding="utf-8")


def unrelated_edit_keeps_fingerprint(repo: Path) -> str | None:
    note = json.loads((repo.parent / "before.json").read_text(encoding="utf-8"))
    whole = merge_with_script(repo) / "spec" / "spec_ir.json"
    # 陽性対照: 全体の sha256 は変わる（v2 の本文までの照合なら、F-001 の Issue は不一致になっていた）
    if hashlib.sha256(whole.read_bytes()).hexdigest() == note["whole"]:
        return "F-002 を直しても全体が変わらない（試料が判別しない）"
    body = bodies(repo)["F-001"]
    if FINGERPRINT.search(body).group(3) != note["fingerprint"]:
        return "関係の無い機能（F-002）を直しただけで、F-001 の指紋が変わった"
    problem = fingerprint_matches(repo, body, "F-001", "build/merged")
    if problem:
        return problem
    # その機能自身を変えれば指紋は変わる——v1 の F-001 と v2 の F-001
    old = merge_with_script(repo, "build/merged-v1", "--upto", "1") / "spec" / "spec_ir.json"
    if dev_fingerprint(old, "F-001")[1] == note["fingerprint"]:
        return "F-001 を変えても指紋が変わらない"
    return None


def add_v2_changed(repo: Path) -> None:
    for rel, text in v2([V2_CHANGED]).items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


# v1 の機能 F-002 の期待の型が誤り（v2 で直した）——前の版の中間表現が決まりに反する
BAD_V1 = edit(lambda ir: ir["features"][1]["cases"][0].update(expected={"ok": "yes"}))
# v1 の F-001 のパスの変数が入力に無い（#289 より前の scaffold は通した）
OLD_PATH_V1 = edit(lambda ir: f1(ir)["operation"].update(path="/orders/{order_id}"))
# v1 で F-001 が指す Q-001 が確認中（v2 で反映済みに置き換える）——前の版の時点でも抜ける条件 1 を通らない状態
QA_OPEN_Q001 = QA_DONE.replace(",反映済み,", ",確認中,")
assert QA_OPEN_Q001 != QA_DONE
# v1 の F-001 が表に無い Q-009 も指す（v2 で直した）
MISSING_QA_V1 = edit(lambda ir: f1(ir).update(qa=["Q-001", "Q-009"]))


def only_f001_modified(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"本文を作るのはパスを直した機能だけのはず: {list(found)}"
    if "<!-- spec-loop-change: modify; base=v1 -->" not in found["F-001"]:
        return "パスを直した機能が変更の本文になっていない"
    return None


# ---- 前の版の時点が崩れている（#361。反映済みでない Q&A が v1 に残る）
QA_OPEN_UNCITED = QA_PROVISIONAL_UNCITED.replace(",暫定反映,", ",確認中,")
assert QA_OPEN_UNCITED != QA_PROVISIONAL_UNCITED
# 試料の git は利用者の設定を読まない（`test-check-signoff.py` と同じ形）
GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


def git_in(where: Path, *args: str) -> None:
    assert_in_tmp(where)
    subprocess.run(["git", "-C", str(where), *args], check=True, capture_output=True, env=GIT_ENV)


def release(tag: str | None = "release-v1", top: str = "") -> Callable[[Path], None]:
    """試料を git のリポジトリにして commit し、`tag` を付ける（`top` は根にする親のディレクトリ）。"""
    def apply(repo: Path) -> None:
        root = repo / top if top else repo
        git_in(root, "init", "-q")
        git_in(root, "add", "-A")
        git_in(root, "commit", "-q", "-m", "v1")
        if tag:
            git_in(root, "tag", tag)
    return apply


def shallow_release(repo: Path) -> None:
    release()(repo)
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                          env=GIT_ENV).stdout.strip()
    (repo / ".git" / "shallow").write_text(head + "\n", encoding="utf-8")
    # 浅い clone はタグを取らない——タグが見えないのを「凍結していない」と読まないこと（タグが残ると、
    # `check-frozen.py` の浅い clone の検査が先に 2 を返し、scaffold 側の検査を外しても判別しない）
    git_in(repo, "tag", "-d", "release-v1")


def edited_after_release(repo: Path) -> None:
    """凍結した後に `docs/v1/` を直す（作業ツリー）——`check-frozen.py` は 1。"""
    release()(repo)
    spec = repo / "docs" / "v1" / "spec" / "order.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\n凍結の後に足した行\n", encoding="utf-8")


def release_without_version(repo: Path) -> None:
    """`docs/v1/` を持たないコミットに `release-v1` を付ける——`check-frozen.py` は 2。"""
    (repo / "README.md").write_text("x\n", encoding="utf-8")
    git_in(repo, "init", "-q")
    git_in(repo, "add", "README.md")
    git_in(repo, "commit", "-q", "-m", "before v1")
    git_in(repo, "tag", "release-v1")


def other_release_edited(repo: Path) -> None:
    """`release-v1` と `release-v2` を付けて `docs/v2/` だけを直す——v1 の凍結は変わらない（2 パス目の P2-1）。
    `check-frozen.py` を版で絞らずに呼べば 1 になる。"""
    release()(repo)
    git_in(repo, "tag", "release-v2")
    spec = repo / "docs" / "v2" / "spec" / "return.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\n凍結の後に足した行\n", encoding="utf-8")


def other_release_without_version(repo: Path) -> None:
    """`docs/v2/` を持たないコミットに `release-v2` を付け、その後に `release-v1` を付ける——v1 の凍結は変わらない。
    `check-frozen.py` を版で絞らずに呼べば 2 になる。"""
    (repo / "README.md").write_text("x\n", encoding="utf-8")
    git_in(repo, "init", "-q")
    git_in(repo, "add", "README.md")
    git_in(repo, "commit", "-q", "-m", "before v1")
    git_in(repo, "tag", "release-v2")
    git_in(repo, "add", "-A")
    git_in(repo, "commit", "-q", "-m", "v1")
    git_in(repo, "tag", "release-v1")


def drop_v1_ir(repo: Path) -> None:
    (repo / "docs" / "v1" / "spec" / "spec_ir.json").unlink()


def frozen_all_added(repo: Path) -> str | None:
    found = bodies(repo)
    if list(found) != ["F-001"]:
        return f"凍結した前の版が崩れていたら v2 の機能を全部 追加 にするはず: {list(found)}"
    if "<!-- spec-loop-change: add; base=v1 -->" not in found["F-001"]:
        return "凍結した前の版から変わっていない機能が 追加 の本文になっていない"
    # 凍結した版を作れることそのもの（C）——凍結の確かめは直されていないと言う
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / "check-frozen.py"), "--repo", str(repo)],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return f"凍結の確かめが 0 でない（凍結した版を作れていない）: {proc.stdout}{proc.stderr}"
    return None


def remedy(repo: Path) -> None:
    """`versions.md` の「前の版の時点が崩れていたら」の手当てを、書いてあるとおりに流す（#355）。"""
    aside = repo.parent / "v2-aside"
    shutil.move(str(repo / V2), str(aside))  # 1. docs/ の外へ退ける
    (repo / V1 / "shared" / "qa.csv").write_text(HEADER + QA_DONE + QA_DONE2 + INFRA_QA_ROWS, encoding="utf-8")  # 2. 確定する（基盤要件の根拠の行は残す）
    scaffold = [sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)]
    # 3. v1 で作る（失敗すれば v1 の scaffold/ が無く、本体の `--check --upto 1` が古いと言う）
    subprocess.run(scaffold, capture_output=True, text=True)
    shutil.move(str(aside), str(repo / V2))  # 4. 戻す

def python_v1_then_v2(repo: Path) -> None:
    """表の無い v1 の `scaffold/` を Python で作ってから v2 を足す（#2015 の前の正本——`--check --upto 1` が前と同じく Python の契約で比べるか）。
    v1 は今の scaffold では表が無いと作れないので、表を置いて作ってから表を消す。"""
    (repo / INFRA_FILE).write_text(INFRA_DECIDED, encoding="utf-8")
    qa_path = repo / V1 / "shared" / "qa.csv"
    qa_path.write_text(qa_path.read_text(encoding="utf-8") + INFRA_QA_ROWS, encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)], capture_output=True, text=True)
    (repo / INFRA_FILE).unlink()
    for rel, body in v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}]).items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(body, encoding="utf-8")

# ---- 仕様の基準コミット（#874）。本文の `## 仕様` に、生成した時点の HEAD とその日時か、記録していないことを書く
BASE_LINE = "- 基準コミット: "


def spec_section(body: str) -> str:
    return body.split("\n## 仕様\n", 1)[-1].split("\n## 受入基準\n", 1)[0] if "\n## 仕様\n" in body else ""


def base_lines(body: str) -> list[str]:
    return [line for line in body.splitlines() if line.startswith(BASE_LINE)]


def base_recorded(kinds: tuple[str, ...]) -> Callable[[Path], str | None]:
    """どの本文も、`## 仕様` の中に基準コミットの行を 1 本だけ持ち、値が正本の HEAD とそのコミットの日時である。
    `kinds` は本文の変化の印にそろっているべき変化（試料が追加・変更・撤去を覆っていることを見る）。"""
    def post(repo: Path) -> str | None:
        found = bodies(repo)
        changes = sorted({m for body in found.values() for m in re.findall(r"<!-- spec-loop-change: (\w+);", body)})
        if changes != sorted(kinds):
            return f"試料の本文の変化が {sorted(kinds)} でない（試料が判別しない）: {changes}"
        head = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%H%n%cI", "HEAD"], capture_output=True,
                              text=True, env=GIT_ENV).stdout.split("\n")
        if len(head) < 2 or not re.fullmatch(r"[0-9a-f]{40}", head[0]) or not head[1]:
            return f"試料の HEAD を読めない: {head}"
        want = f"{BASE_LINE}`{head[0]}`（コミットの日時 {head[1]}。"
        for fid, body in found.items():
            lines = base_lines(body)
            if len(lines) != 1 or not lines[0].startswith(want):
                return f"{fid} の本文の基準コミットの行が HEAD とその日時でない: {lines}（期待 {want!r}）"
            if lines[0] not in spec_section(body).splitlines():
                return f"{fid} の本文の基準コミットの行が `## 仕様` の中に無い"
        return None
    return post


def base_unrecorded(reason: str) -> Callable[[Path], str | None]:
    """どの本文も、`## 仕様` の中に「記録していない（理由）」の行を 1 本だけ持つ。"""
    def post(repo: Path) -> str | None:
        found = bodies(repo)
        if not found:
            return "本文を作っていない"
        want = f"{BASE_LINE}記録していない（{reason}"
        for fid, body in found.items():
            lines = base_lines(body)
            if len(lines) != 1 or not lines[0].startswith(want) or lines[0] not in spec_section(body).splitlines():
                return f"{fid} の本文に `## 仕様` の中の {want!r} の行が 1 本だけ無い: {lines}"
        return None
    return post


def git_init_only(repo: Path) -> None:
    git_in(repo, "init", "-q")


# ---- 前提・後の状態（#1298）。在庫の機能に書く（F-003 はトレースのケースも持つ。F-004 は後の状態だけのケースと前提・後の状態のケースを持つ）。
# 書く入口（F-004）が後の状態で読む入口（F-005）を呼ぶので F-004 は F-005 に依存する——読む機能のケースから書く入口を呼ぶと依存が循環して
# scaffold が止まる（#1347）ので、置いてから数えるケースは置くを本体にして F-004 に置く
STAGE_RESERVE_CASE = {
    "id": "F-003-C3", "title": "前提あり: 在庫を置いてから引き当てると、後の在庫が減る",
    "setup": [{"operation": "set_stock", "input": {"item": "a", "qty": 1}, "expected": {"stock": 1}}],
    "input": {"item": "a", "qty": 1}, "expected": {"ok": True},
    "after": [{"operation": "get_stock", "input": {"item": "a"}, "expected": {"stock": 0}}],
}
STAGE_SET_CASE = {
    "id": "F-004-C2", "title": "後の状態: 置いた数を後から読める",
    "input": {"item": "y", "qty": 3}, "expected": {"stock": 3},
    # 2 つ目の後の状態は、前のケース（F-004-C1。前提を書かず、cleanup も無い）が置いた在庫 b が、頭の reset_state() で空に戻っていること
    "after": [{"operation": "get_stock", "input": {"item": "y"}, "expected": {"stock": 3}},
              {"operation": "get_stock", "input": {"item": "b"}, "expected": {"stock": 0}}],
}
STAGE_COUNT_CASE = {
    "id": "F-004-C3", "title": "前提あり: 置き直した数を数える",
    "setup": [{"operation": "set_stock", "input": {"item": "x", "qty": 1}, "expected": {"stock": 1}}],
    "input": {"item": "x", "qty": 2}, "expected": {"stock": 2},
    "after": [{"operation": "get_stock", "input": {"item": "x"}, "expected": {"stock": 2}}],
}
# 前提を書かないケース——前のモジュールの最後の前提のケース（F-004-C3）が置いた在庫を残さない実装でだけ緑（テストが終わったら状態を空に戻す）
STAGE_PLAIN_CASE = {"id": "F-005-C3", "title": "前提を書かないケース: 前のケースの在庫が残らない",
                    "input": {"item": "x"}, "expected": {"stock": 0}}
STAGE_TEST = "scaffold/tests/test_f_004.py"


def staged_ir(fn: Callable[[dict], None] = lambda ir: None, *, trace: bool = False) -> Callable[[dict], dict]:
    """基準の中間表現に在庫の機能を足し、前提・後の状態のケースを書く。`trace` なら F-003（トレースのケースと前提あり）も足す。"""
    def build_ir(ir: dict) -> dict:
        ir = copy.deepcopy(ir)
        features = copy.deepcopy(STOCK_FEATURES)
        features[0]["cases"].append(copy.deepcopy(STAGE_RESERVE_CASE))
        features[1]["cases"] += [copy.deepcopy(STAGE_SET_CASE), copy.deepcopy(STAGE_COUNT_CASE)]
        features[2]["cases"].append(copy.deepcopy(STAGE_PLAIN_CASE))
        ir["features"] += features if trace else features[1:]
        fn(ir)
        return ir
    return build_ir


def stage_feature(ir: dict, fid: str) -> dict:
    return next(f for f in ir["features"] if f["id"] == fid)


def stage_case(ir: dict, cid: str) -> dict:
    return next(c for f in ir["features"] for c in f["cases"] if c["id"] == cid)


# 状態を持つ在庫の実装（`seed` の口は持たない）。set_stock は置いた数を覚える
STAGE_IMPL = GOOD_IMPL + STOCK_STATE
# 置いた数を覚えない実装——前提（set_stock）が効かず、後の状態（get_stock）も変わらない
STAGE_NO_STORE_IMPL = STAGE_IMPL.replace("    _stock[item] = qty\n    return {\"stock\": qty}", "    return {\"stock\": qty}")
assert STAGE_NO_STORE_IMPL != STAGE_IMPL
# 状態を空に戻す関数の無い実装
STAGE_NO_RESET_IMPL = STAGE_IMPL.replace("def reset_state():\n    _stock.clear()\n", "")
assert STAGE_NO_RESET_IMPL != STAGE_IMPL


def stage_red(count: int, *needles: str) -> Callable[[Path], str | None]:
    """Red テストが `count` 件の失敗（エラーなし）になり、出力に `needles` が全部ある。"""
    def post(repo: Path) -> str | None:
        code, out = red_run(repo)
        if code == 0:
            return f"Red テストが通った: {out[-300:]}"
        if f"FAILED (failures={count})" not in out:
            return f"失敗が {count} 件の失敗（エラーなし）になっていない: {out[-600:]}"
        for needle in needles:
            if needle not in out:
                return f"失敗の出力に {needle!r} が無い: {out[-600:]}"
        return None
    return post


def stage_written(repo: Path) -> str | None:
    test = (repo / STAGE_TEST).read_text(encoding="utf-8")
    for needle in ("    def test_f_004_c2(self):\n        self.staged({'item': 'y', 'qty': 3}, {'stock': 3}, [], "
                   "[{'expected': {'stock': 3}, 'input': {'item': 'y'}, 'operation': 'get_stock'}, "
                   "{'expected': {'stock': 0}, 'input': {'item': 'b'}, 'operation': 'get_stock'}])",
                   "RESET = 'reset_state'", "SEED = 'seed'", "    def staged(self, given, expected, setup, after):",
                   "        self.function_of(RESET)()\n        self.addCleanup(self.function_of(RESET))", "    def test_f_004_c1(self):\n        self.check("):
        if needle not in test:
            return f"{STAGE_TEST} に {needle!r} が無い"
    # 動的な比べ方（#1299）を書かない前提・後の状態の機能の Red テストに、動的な道具・定数を足さない
    for needle in ("\nANY = ", "\nREF = ", "\nNULLABLE = ", "def dynamic", "def reason"):
        if needle in test:
            return f"動的な比べ方を書かない {STAGE_TEST} に {needle!r} がある"
    # トレースのケースを持たない機能には、順の強制は要らない
    if "Schedule" in test or "import threading" in test or "TRACE_STEP_WAIT" in test:
        return f"トレースのケースを持たない {STAGE_TEST} に順の強制がある"
    # 前提・後の状態を書かない機能の Red テストは、足す前と同じバイト（#923 の前の生成物と同じ）
    for rel in ("scaffold/tests/test_f_001.py", "scaffold/tests/test_f_002.py"):
        if hashlib.sha256((repo / rel).read_bytes()).hexdigest() != BASE_SHA256[rel]:
            return f"前提・後の状態を書かない {rel} が #1298 の前の生成物と違う"
        if "reset_state" in (repo / rel).read_text(encoding="utf-8"):
            return f"前提・後の状態を書かない {rel} に口がある"
    found = bodies(repo)
    problem = body_has(found["F-004"], ("状態を空に戻す関数 `reset_state()` を持つ（ケースの初めに呼ぶ）",
                                       "前提（`setup`）・後の状態（`after`）を持つケース"), "前提・後の状態を持つ機能")
    if problem:
        return problem
    line = next(l for l in found["F-004"].splitlines() if l.startswith("- 前提（`setup`）・後の状態（`after`）を持つケース"))
    if "seed(" in line:
        return "`seed` を書いていない機能の本文に `seed` の口を求める行がある"
    if "reset_state" in found["F-001"]:
        return "前提・後の状態を書かない機能の本文に口の行がある"
    # 後の状態・前提を持つ機能の指紋も、dev-loop の照合で一致する（式は変えていない）
    merge_with_script(repo)
    return fingerprint_matches(repo, found["F-004"], "F-004", "build/merged")


def stage_both_written(repo: Path) -> str | None:
    """トレースのケースと前提を両方持つ機能は、入口を引く道具を 1 つだけ持つ。"""
    test = (repo / TRACE_TEST).read_text(encoding="utf-8")
    for needle in ("    def trace(self, trace):", "    def staged(self, given, expected, setup, after):",
                   "    def test_f_003_c3(self):\n        self.staged({'item': 'a', 'qty': 1}, {'ok': True}, [{"):
        if needle not in test:
            return f"{TRACE_TEST} に {needle!r} が無い"
    if test.count("    def function_of(self, name):") != 1 or test.count("RESET = 'reset_state'") != 1:
        return "入口を引く道具か口の定数が 2 つある"
    body = bodies(repo)["F-003"]
    return body_has(body, ("トレースが同時に走らせる関数（`reserve`）", "前提（`setup`）・後の状態（`after`）を持つケース"), "両方を持つ機能")


# 仕様の中間表現の「前提と後の状態」の例（spec-ir.md の json のブロック）。**文書の例を、そのまま生成に通す**
def doc_example() -> list[dict]:
    text = SPEC_IR_REF.read_text(encoding="utf-8")
    section = text.split("\n## 前提と後の状態", 1)[1].split("\n## ", 1)[0]
    found = re.findall(r"```json\n(.*?)\n```", section, re.S)
    assert len(found) == 1, f"spec-ir.md の「前提と後の状態」の json のブロックが 1 つでない: {len(found)}"
    return json.loads(found[0])


def doc_ir(fn: Callable[[dict], None] = lambda ir: None) -> Callable[[dict], dict]:
    def build_ir(ir: dict) -> dict:
        ir = copy.deepcopy(ir)
        ir["features"] += copy.deepcopy(doc_example())
        fn(ir)
        return ir
    return build_ir


DOC_STATE = """
_customers, _orders = {}, {}


def reset_state():
    _customers.clear()
    _orders.clear()


def seed(name, /, **values):
    if name == "customer":
        _customers[values["id"]] = values


def create_order(order_no, customer):
    if customer not in _customers:
        return {"error": "UNKNOWN_CUSTOMER"}
    if order_no in _orders:
        return {"error": "DUPLICATE"}
    _orders[order_no] = "open"
    return {"status": "open"}


def cancel_order(order_no):
    if order_no not in _orders:
        return {"error": "NOT_FOUND"}
    _orders[order_no] = "cancelled"
    return {"status": "cancelled"}


def get_order(order_no):
    if order_no not in _orders:
        return {"error": "NOT_FOUND"}
    return {"status": _orders[order_no]}
"""
DOC_IMPL = GOOD_IMPL + DOC_STATE
# 前提を作る口が何もしない・口の関数が無い・状態を空に戻さない・取り消しを覚えない実装
DOC_NO_SEED_IMPL = DOC_IMPL.replace('    if name == "customer":\n        _customers[values["id"]] = values\n', "    pass\n")
DOC_NO_SEED_FUNCTION_IMPL = DOC_IMPL.replace('def seed(name, /, **values):\n    if name == "customer":\n        _customers[values["id"]] = values\n', "")
DOC_NO_RESET_IMPL = DOC_IMPL.replace("def reset_state():\n    _customers.clear()\n    _orders.clear()\n", "")
DOC_LEAKY_IMPL = DOC_IMPL.replace("    _customers.clear()\n    _orders.clear()\n", "    _customers.clear()\n")
DOC_NO_CANCEL_IMPL = DOC_IMPL.replace('    _orders[order_no] = "cancelled"\n', "")
for _mutant in (DOC_NO_SEED_IMPL, DOC_NO_SEED_FUNCTION_IMPL, DOC_NO_RESET_IMPL, DOC_LEAKY_IMPL, DOC_NO_CANCEL_IMPL):
    assert _mutant != DOC_IMPL


def doc_written(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_006.py").read_text(encoding="utf-8")
    for needle in ("SEED = 'seed'", "    def test_f_006_c1(self):\n        self.staged(", "'seed': 'customer'", "'values': {'id': 'c1', 'name': '取引先'}",
                   "    def test_f_006_c2(self):\n        self.check("):
        if needle not in test:
            return f"test_f_006.py に {needle!r} が無い"
    body = bodies(repo)["F-006"]
    return body_has(body, ("`seed(<名前>, /, **値)` も持つ（ケースの `seed` の行が呼ぶ）",), "seed を書いた機能")


def plain_feature(fid: str, op: str, extra_input: dict | None = None) -> dict:
    return {"id": fid, "title": "足した機能", "source": ["spec/order.md"], "qa": [],
            "operation": {"id": op, "method": "GET", "path": f"/{op}", "input": {"k": {"type": "string"}, **(extra_input or {})},
                          "output": {"ok": {"type": "boolean"}}},
            "cases": [{"id": f"{fid}-C1", "title": "足したケース", "input": {"k": "a", **{n: "x" for n in (extra_input or {})}},
                       "expected": {"ok": True}}]}


def trace_v2_of(fid: str, case: str, status: str) -> Callable[[Path], str | None]:
    """v2 で本文を作るのは機能 `fid` だけで、ケース `case` の状態が `status`。"""
    def post(repo: Path) -> str | None:
        found = bodies(repo)
        if list(found) != [fid]:
            return f"本文を作るのは変えた機能だけのはず: {list(found)}"
        return body_has(found[fid], (f"| `{case}` | {status} |",), "v2 の変更")
    return post


def stage_v2_feature(fn: Callable[[dict], None], fid: str = "F-004") -> dict[str, str]:
    feature = copy.deepcopy(stage_feature(staged_ir()(IR), fid))
    fn(feature)
    return v2([feature])


def index_of(repo: Path) -> list[dict]:
    return json.loads((repo / ISSUES / "issues.json").read_text(encoding="utf-8"))


def depends_of(repo: Path) -> dict:
    """{項目の機能の id（まとめた組は id を「・」でつなぐ。土台は foundation）: depends}。"""
    found = {}
    for item in index_of(repo):
        key = "foundation" if item.get("foundation") is True else item.get("feature") or "・".join(item.get("features", []))
        found[key] = item.get("depends")
    return found


def expect_depends(want: dict) -> Callable[[Path], str | None]:
    def post(repo: Path) -> str | None:
        found = depends_of(repo)
        return None if found == want else f"issues.json の依存が違う: {found}（期待 {want}）"
    return post


# ---- 依存の連鎖を Red テストの呼び出しから引く・循環で止まる（#1347）
# 読む機能（F-005）のケースが前提で書く入口（set_stock）を呼ぶ——F-004 の後の状態が F-005 の get_stock を呼ぶので循環する
STAGE_CYCLE_CASE = {
    "id": "F-005-C9", "title": "前提あり: 置いた数を数える（読む機能から書く入口を呼ぶ）",
    "setup": [{"operation": "set_stock", "input": {"item": "x", "qty": 2}, "expected": {"stock": 2}}],
    "input": {"item": "x"}, "expected": {"stock": 2},
}
STAGE_CYCLE = staged_ir(lambda ir: stage_feature(ir, "F-005")["cases"].append(copy.deepcopy(STAGE_CYCLE_CASE)))
# 呼ぶ機能（called_by）と Red テストの呼び出しが混ざる循環——F-002 が F-001 を呼び（called_by）、F-001 のケースが前提で F-002 の入口を呼ぶ
MIXED_CYCLE = edit(lambda ir: (f1(ir).update(called_by=["F-002"]),
                               f1(ir)["cases"][0].update(setup=[{"operation": "can_cancel", "input": {"shipped": False},
                                                                 "expected": {"ok": True}}])))
# まとめて解いた中間表現の循環（F-001 ⇄ F-002）と、まとめ方だけで起きる循環（F-010 → F-009・F-012 → F-011 を {F-010, F-011}・{F-009, F-012} に互い違いに入れる）——
# まとめ方だけの循環は、ほかに中間表現の循環があっても 2（1 パス目の /code-review の指摘）
def bundle_only_with_spec_cycle(ir: dict) -> None:
    ir["features"][:2] = MIXED_CYCLE(ir)["features"][:2]  # MIXED_CYCLE は写しを返す
    ir["features"] += [plain_feature("F-009", "op_a"), plain_feature("F-010", "op_b"), plain_feature("F-011", "op_c"),
                       plain_feature("F-012", "op_d")]
    stage_feature(ir, "F-009")["called_by"] = ["F-010"]
    stage_feature(ir, "F-011")["called_by"] = ["F-012"]


# 土台（--foundation）——文書の例の seed を多くのケースに書き、半分以上が使う seed にする
def doc_more_seeds(ir: dict) -> None:
    for cid in ("F-006-C2", "F-007-C2"):
        stage_case(ir, cid)["setup"] = [{"seed": "customer", "values": {"id": "c2", "code": 7}}]


FOUNDATION_FILE_NAME = "foundation.md"


def foundation_text(repo: Path) -> str:
    return (repo / ISSUES / FOUNDATION_FILE_NAME).read_text(encoding="utf-8")


def foundation_written(repo: Path) -> str | None:
    """文書の例（ケースは基準の 3 件と合わせて 9 件。seed `customer` を 3 件が使う）に --foundation。"""
    index = index_of(repo)
    if not index or index[0] != {"foundation": True, "title": "土台: 実装のモジュール・口・verify の手順（注文）", "change": "add",
                                 "body": FOUNDATION_FILE_NAME, "red": []}:
        return f"issues.json の先頭が土台の項目でない: {index[:1]}"
    others = [item for item in index[1:]]
    if not others or any("foundation" not in item.get("depends", []) for item in others):
        return f"ほかの項目のどれかが土台に依存していない: {others}"
    body = foundation_text(repo)
    lines = body.splitlines()
    if lines[0] != "<!-- spec-loop-foundation: v1 -->" or "<!-- spec-loop-handoff" in body:
        return f"土台の本文の 1 行目が土台の印でないか、handoff の印を持つ: {lines[:2]}"
    return body_has(body, (
        "- 中間表現: `build/merged/spec/spec_ir.json`（機能 5 件・Red テストのケース 9 件）",
        "- `spec_impl`——Red テスト（`scaffold/tests/`）はこのモジュールを読み込み",
        "| `spec_impl.reset_state()` | 3 件 |",
        "| `spec_impl.seed(<名前>, /, **値)` | 3 件 |",
        "| `customer` | `id`・`name` | 3 件 | F-006・F-007 | 機能の Issue で作ってよい |",
        "Red テストのケース 9 件のうち、1/2 以上が使う seed は**土台で作る**",
        "- Red テストの走らせ方（`python3 -m unittest discover -s scaffold/tests`。",
        "- [ ] `seed` が上の一覧の名前を全部受ける（受けない名前で例外を上げない——値を置くのが機能の Issue の seed も、ここでは何もしない口でよい）\n",
        "- [ ] 開発のリポジトリの `CLAUDE.md`・`.claude/dev-loop.md` に、上の verify の手順が書いてある",
    ), "土台")


def foundation_shared(repo: Path) -> str | None:
    """seed `customer` を 9 件のうち 5 件が使う（半分以上）——土台で作る。値のキーは使った全部。"""
    return body_has(foundation_text(repo), (
        "| `customer` | `code`・`id`・`name` | 5 件 | F-006・F-007 | 作る |",
        "| `spec_impl.seed(<名前>, /, **値)` | 5 件 |",
        "**土台で作る seed（`customer`）は、ここで値を置けるところまで作る**",
    ), "土台（共有の seed）")


def foundation_no_ports(repo: Path) -> str | None:
    """前提・後の状態とトレースのケースの無い中間表現——口も seed も要らないと書く。"""
    body = foundation_text(repo)
    problem = body_has(body, ("口は要らない——前提・後の状態とトレースのケースが無い", "無い——どのケースも `seed` を書いていない。"), "土台（口なし）")
    if problem:
        return problem
    return "口の無い中間表現の土台の本文が口の受入基準を持つ" if "- [ ] `reset_state()`" in body or "- [ ] `seed`" in body else None


def foundation_not_without_flag(repo: Path) -> str | None:
    if (repo / ISSUES / FOUNDATION_FILE_NAME).exists():
        return "--foundation を付けないのに土台の本文を作った"
    return None if all(item.get("foundation") is None for item in index_of(repo)) else "--foundation を付けないのに土台の項目がある"


def stage_v2_moved(repo: Path) -> str | None:
    """v2 で呼ぶ入口（F-005 の get_stock）の出力の型だけを変えた——F-004 は機能が同じでも、後の状態で呼ぶ入口が変わったので Red テストが変わる。"""
    found = bodies(repo)
    if list(found) != ["F-004", "F-005"]:
        return f"本文を作るのは F-004（後の状態で呼ぶ入口が変わった）と F-005 のはず: {list(found)}"
    return body_has(found["F-004"], ("<!-- spec-loop-change: modify; base=v1 -->", "| `F-004-C1` | 回帰 |", "| `F-004-C2` | 変更 |"),
                    "後の状態で呼ぶ入口が変わった機能")


def stage_reordered_kept(repo: Path) -> str | None:
    if "F-004" in bodies(repo):
        return f"キーの順だけ変えた F-004 の本文を作った: {list(bodies(repo))}"
    now = hashlib.sha256((repo / STAGE_TEST).read_bytes()).hexdigest()
    before = (repo / "before.sha256").read_text(encoding="utf-8")
    return None if now == before else f"キーの順だけ変えたのに {STAGE_TEST} のバイトが変わった（{before[:12]} → {now[:12]}）"


def plant_stage_reordered_v2(repo: Path) -> None:
    (repo / "before.sha256").write_text(hashlib.sha256((repo / STAGE_TEST).read_bytes()).hexdigest(), encoding="utf-8")
    for rel, body in v2([reversed_keys(stage_feature(staged_ir()(IR), "F-004"))]).items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")


# ---- 実行ごとに変わる出力（#1299）。**文書の例（spec-ir.md の「実行ごとに変わる出力」）と、その実装の例を、そのまま生成に通す**
def dyn_section() -> str:
    text = SPEC_IR_REF.read_text(encoding="utf-8")
    return text.split("\n## 実行ごとに変わる出力", 1)[1].split("\n## ", 1)[0]


def dyn_example() -> list[dict]:
    found = re.findall(r"```json\n(.*?)\n```", dyn_section(), re.S)
    assert len(found) == 1, f"spec-ir.md の「実行ごとに変わる出力」の json のブロックが 1 つでない: {len(found)}"
    return json.loads(found[0])


def dyn_python() -> str:
    found = re.findall(r"```python\n(.*?)\n```", dyn_section(), re.S)
    assert len(found) == 1, f"spec-ir.md の「実行ごとに変わる出力」の python のブロックが 1 つでない: {len(found)}"
    return found[0]


def dyn_ir(fn: Callable[[dict], None] = lambda ir: None) -> Callable[[dict], dict]:
    def build_ir(ir: dict) -> dict:
        ir = copy.deepcopy(ir)
        ir["features"] += copy.deepcopy(dyn_example())
        fn(ir)
        return ir
    return build_ir


DYN_IMPL = GOOD_IMPL + "\n" + dyn_python() + "\n"
# URN が整数・None・余計な項目を持つ・版が真偽値・別の URN を返す・題が違う・状態を空に戻す関数が無い実装
DYN_INT_URN_IMPL = DYN_IMPL.replace('f"urn:doc:{next(_numbers)}"', "next(_numbers)")
DYN_NONE_URN_IMPL = DYN_IMPL.replace('return {"urn": _documents[title]["urn"], "version": 1}', 'return {"urn": None, "version": 1}')
DYN_EXTRA_IMPL = DYN_IMPL.replace('return {"urn": _documents[title]["urn"], "version": 1}',
                                  'return {"urn": _documents[title]["urn"], "version": 1, "extra": 1}')
DYN_BOOL_VERSION_IMPL = DYN_IMPL.replace('return {"urn": _documents[title]["urn"], "version": 1}',
                                         'return {"urn": _documents[title]["urn"], "version": True}')
DYN_OTHER_URN_IMPL = DYN_IMPL.replace("return dict(_documents[title]) if title in _documents",
                                      'return {"urn": "urn:doc:other", "title": title, "version": 1} if title in _documents')
# 読むたびに新しい URN を返す実装——本体の期待（`$any`）は通り、後の読み直し（`$ref`）だけが落とす（F-010-C3）
DYN_FRESH_URN_IMPL = DYN_IMPL.replace("return dict(_documents[title]) if title in _documents",
                                      'return dict(_documents[title], urn=f"urn:doc:fresh{next(_numbers)}") if title in _documents')
DYN_WRONG_TITLE_IMPL = DYN_IMPL.replace('"title": title, "version": 1}\n', '"title": "x", "version": 1}\n')
DYN_NO_RESET_IMPL = DYN_IMPL.replace("def reset_state():\n    _documents.clear()          # 採番は戻さない（URN は実行ごとに変わる）\n", "")
for _mutant in (DYN_INT_URN_IMPL, DYN_NONE_URN_IMPL, DYN_EXTRA_IMPL, DYN_BOOL_VERSION_IMPL, DYN_OTHER_URN_IMPL, DYN_FRESH_URN_IMPL, DYN_WRONG_TITLE_IMPL,
                DYN_NO_RESET_IMPL):
    assert _mutant != DYN_IMPL
# null を許す項目（F-003 の label・score）に `$any` を書く——null は型を見ない。型の違う値（整数の label）は落ちる
NULLABLE_BAD_LABEL_IMPL = NULLABLE_IMPL.replace('{"label": None, "score": None, "count": 0}', '{"label": 5, "score": None, "count": 0}')
assert NULLABLE_BAD_LABEL_IMPL != NULLABLE_IMPL


# 保存した版が真偽値の実装——作ったときの版（整数 1）と等しいが型が違う（`True == 1`）
DYN_BOOL_STORED_IMPL = DYN_IMPL.replace('"title": title, "version": 1}\n', '"title": title, "version": True}\n')
assert DYN_BOOL_STORED_IMPL != DYN_IMPL
# 前提（seed）が効かないと文書が読めない実装——動的なケースの `setup` の seed を呼ぶかを見る
DYN_SEED_IMPL = DYN_IMPL.replace("def reset_state():\n    _documents.clear()          # 採番は戻さない（URN は実行ごとに変わる）\n",
                                 "_ready = []\n\n\ndef reset_state():\n    _documents.clear()\n    _ready.clear()\n\n\n"
                                 "def seed(name, /, **values):\n    _ready.append(name)\n"
                                 ).replace("return dict(_documents[title]) if title in _documents", "return dict(_documents[title]) if _ready and title in _documents")
assert DYN_SEED_IMPL != DYN_IMPL and "_ready" in DYN_SEED_IMPL and DYN_SEED_IMPL.count("_ready") > 3


def dyn_seeded(ir: dict) -> None:
    seed = {"seed": "customer", "values": {"id": "c1"}}
    stage_case(ir, "F-010-C3")["setup"].insert(0, copy.deepcopy(seed))
    stage_case(ir, "F-010-C1")["setup"].insert(0, copy.deepcopy(seed))


def dyn_after_only(ir: dict) -> None:
    """期待に `$any` を書くのが `after` の呼び出しだけのケース（本体も `setup` も等しさで比べる）。"""
    stage_case(ir, "F-010-C2")["after"] = [{"operation": "create_document", "input": {"title": "x"},
                                           "expected": {"urn": {"$any": "string"}, "version": 1}}]


def dyn_as_only(ir: dict) -> None:
    """`as` だけを書き、`$any`・`$ref` を書かないケース（F-003-C1）。"""
    with_nullable(ir)
    f3(ir)["cases"][0]["as"] = "first"


def dyn_as_written(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_003.py").read_text(encoding="utf-8")
    needle = "    def test_f_003_c1(self):\n        self.dynamic({'kind': 'a', 'note': 'x'}, {'count': 1, 'label': 'x', 'score': 1}, [], [], 'first')"
    return None if needle in test else f"test_f_003.py に {needle!r} が無い"


# 返した辞書を実装が持ち続け、後の呼び出しがそれを書き換える実装——`as` で束ねた結果を写さないと、`$ref` が書き換わった値と比べて通る
DYN_ALIAS_IMPL = GOOD_IMPL + '''

_documents, _numbers = {}, __import__("itertools").count(1)


def reset_state():
    _documents.clear()


def create_document(title):
    if not title:
        return {"error": "EMPTY_TITLE"}
    out = {"urn": f"urn:doc:{next(_numbers)}", "version": 1}
    _documents[title] = out
    return out


def get_document(title):
    # 持ち続けている辞書を書き換えて、そのまま返す——本体の `as`（F-010-C3）が写さなければ、後の読み直しが同じ辞書を書き換えて通る
    if title not in _documents:
        return {"error": "NOT_FOUND"}
    out = _documents[title]
    out["version"] += 1
    out["title"] = title
    return out
'''
# null を許す項目の `$ref`——指した値が null でないのに null を返す実装は落ちる
NULLABLE_REF_IMPL = NULLABLE_IMPL + "\n\ndef reset_state():\n    pass\n"


def dyn_nullable_ref(ir: dict) -> None:
    with_nullable(ir)
    case = f3(ir)["cases"][1]
    case["setup"] = [{"operation": "label_of", "input": {"note": "x", "kind": None},
                      "expected": {"label": "x", "score": 1, "count": 1}, "as": "first"}]
    case["expected"] = {"label": {"$ref": "first.label"}, "score": None, "count": 0}


def dyn_setup_error(ir: dict) -> None:
    """動的なケースの `setup` に失敗を期待する呼び出しを書く（失敗の形は項目を持たない）。"""
    dyn_after_only(ir)
    stage_case(ir, "F-010-C2")["setup"] = [{"operation": "create_document", "input": {"title": ""}, "error": "EMPTY_TITLE"}]


def dyn_nullable(ir: dict) -> None:
    with_nullable(ir)
    f3(ir)["cases"][1]["expected"] = {"label": {"$any": "string"}, "score": {"$any": "integer"}, "count": 0}


def dyn_written(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_009.py").read_text(encoding="utf-8")
    for needle in ("ANY = '$any'", "REF = '$ref'", "NULLABLE = ()", "    def dynamic(self, given, expected, setup, after, bind):",
                   "    def test_f_009_c1(self):\n        self.dynamic({'title': '契約書'}, {'urn': {'$any': 'string'}, 'version': {'$any': 'integer'}}, [], [], None)",
                   "    def test_f_009_c3(self):\n        self.check("):
        if needle not in test:
            return f"test_f_009.py に {needle!r} が無い"
    test10 = (repo / "scaffold" / "tests" / "test_f_010.py").read_text(encoding="utf-8")
    # 配列・入れ子を持たない動的な機能は、深い写し（#1300）を使わず、`copy` も読み込まない
    if "import copy" in test or "import copy" in test10 or "deepcopy" in test or "deepcopy" in test10:
        return "配列・入れ子を持たない動的な機能の Red テストに copy の道具がある（#1300）"
    for needle in ("    def test_f_010_c1(self):\n        self.dynamic({'title': '契約書'}, {'title': '契約書', 'urn': {'$ref': 'created.urn'}, 'version': {'$ref': 'created.version'}}, [{",
                   "'as': 'created'", "    def test_f_010_c2(self):\n        self.check(",
                   # 本体を `as` で束ね、後の状態が `$ref` で指す（F-010-C3）
                   "'read.urn'", "}], 'read')"):
        if needle not in test10:
            return f"test_f_010.py に {needle!r} が無い"
    if test10.count("    def function_of(self, name):") != 1 or test10.count("SEED = 'seed'") != 1 or test10.count("RESET = 'reset_state'") != 1:
        return "前提と期待の動的を両方持つ機能が、入口を引く道具か口の定数を 2 つ持つ"
    # 書かない機能の Red テストは、足す前と同じバイト（#1299 の前の生成物と同じ）
    for rel in ("scaffold/tests/test_f_001.py", "scaffold/tests/test_f_002.py"):
        if hashlib.sha256((repo / rel).read_bytes()).hexdigest() != BASE_SHA256[rel]:
            return f"動的な比べ方を書かない {rel} が #1299 の前の生成物と違う"
        text = (repo / rel).read_text(encoding="utf-8")
        if "dynamic" in text or "$any" in text:
            return f"動的な比べ方を書かない {rel} に動的な比べ方の道具がある"
    merge_with_script(repo)
    for fid in ("F-009", "F-010"):
        problem = fingerprint_matches(repo, bodies(repo)[fid], fid, "build/merged")
        if problem:
            return problem
    return None


def dyn_v2_feature(fn: Callable[[dict], None], fid: str = "F-010") -> dict[str, str]:
    feature = copy.deepcopy(stage_feature(dyn_ir()(IR), fid))
    fn(feature)
    return v2([feature])


# ---- 配列と入れ子のオブジェクト（#1300）。**文書の例（spec-ir.md の「配列と入れ子のオブジェクト」）と、その実装の例を、そのまま生成に通す**
def arr_section() -> str:
    text = SPEC_IR_REF.read_text(encoding="utf-8")
    return text.split("\n## 配列と入れ子のオブジェクト", 1)[1].split("\n## ", 1)[0]


def arr_example() -> list[dict]:
    found = re.findall(r"```json\n(.*?)\n```", arr_section(), re.S)
    assert len(found) == 1, f"spec-ir.md の「配列と入れ子のオブジェクト」の json のブロックが 1 つでない: {len(found)}"
    return json.loads(found[0])


def arr_python() -> str:
    found = re.findall(r"```python\n(.*?)\n```", arr_section(), re.S)
    assert len(found) == 1, f"spec-ir.md の「配列と入れ子のオブジェクト」の python のブロックが 1 つでない: {len(found)}"
    return found[0]


def arr_ir(fn: Callable[[dict], None] = lambda ir: None) -> Callable[[dict], dict]:
    def build_ir(ir: dict) -> dict:
        ir = copy.deepcopy(ir)
        ir["features"] += copy.deepcopy(arr_example())
        fn(ir)
        return ir
    return build_ir


def arr_op(ir: dict) -> dict:
    return next(f for f in ir["features"] if f["id"] == "F-011")["operation"]


def arr_out(ir: dict, name: str) -> dict:
    return arr_op(ir)["output"][name]


ARR_IMPL = GOOD_IMPL + "\n" + arr_python() + "\n"
# 実装の例を 1 箇所ずつ壊した実装（どれも文書の例の実装と違う）
ARR_REVERSED_NOTES_IMPL = ARR_IMPL.replace('for note in shown],', 'for note in reversed(shown)],')                       # 順を問う配列の並びが逆
ARR_REVERSED_TAGS_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": sorted({note["tag"] for note in shown}, reverse=True),')  # 順を問わない配列の並びが逆
ARR_FEWER_TAGS_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": sorted({note["tag"] for note in shown})[:1],')   # 要素が足りない
ARR_FLOAT_TOTAL_IMPL = ARR_IMPL.replace('"total": len(found)', '"total": float(len(found))')                                                 # 4.0 == 4 だが integer でない
ARR_EXTRA_KEY_IMPL = ARR_IMPL.replace('{"title": note["title"], "kind": note["kind"]}', '{"title": note["title"], "kind": note["kind"], "size": 1}')
ARR_MISSING_KEY_IMPL = ARR_IMPL.replace('{"title": note["title"], "kind": note["kind"]}', '{"title": note["title"]}')
ARR_INT_STAMP_IMPL = ARR_IMPL.replace('"stamp": str(time.time())', '"stamp": 1')
ARR_TUPLE_NOTES_IMPL = ARR_IMPL.replace('"notes": [{"title": note["title"], "kind": note["kind"]} for note in shown],', '"notes": tuple({"title": note["title"], "kind": note["kind"]} for note in shown),')
ARR_BAD_TITLE_IMPL = ARR_IMPL.replace('{"title": note["title"], "kind": note["kind"]}', '{"title": 1, "kind": note["kind"]}')
# 2 度目に tags の並びが変わる（順を問わないので `$ref` は通る）・2 度目に tags が減る（落ちる）
ARR_FLIP_TAGS_IMPL = ARR_IMPL.replace('_notes = []', '_notes, _calls = [], []', 1).replace(
    '"tags": list({note["tag"] for note in shown}),',
    '"tags": (_calls.append(1), sorted({note["tag"] for note in shown}, reverse=len(_calls) % 2 == 0))[1],')
ARR_SHRINK_TAGS_IMPL = ARR_IMPL.replace('_notes = []', '_notes, _calls = [], []', 1).replace(
    '"tags": list({note["tag"] for note in shown}),',
    '"tags": (_calls.append(1), sorted({note["tag"] for note in shown})[:3 - len(_calls)])[1],')
# tags の要素は null も持てる（`items` に nullable）——元の実装に null の要素を足す
ARR_NULL_ELEMENT_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": sorted({note["tag"] for note in shown}) + [None],')
ARR_ZERO_ELEMENT_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": sorted({note["tag"] for note in shown}) + [0],')
for _mutant in (ARR_REVERSED_NOTES_IMPL, ARR_REVERSED_TAGS_IMPL, ARR_FEWER_TAGS_IMPL, ARR_FLOAT_TOTAL_IMPL, ARR_EXTRA_KEY_IMPL,
                ARR_MISSING_KEY_IMPL, ARR_INT_STAMP_IMPL, ARR_TUPLE_NOTES_IMPL, ARR_BAD_TITLE_IMPL, ARR_FLIP_TAGS_IMPL,
                ARR_SHRINK_TAGS_IMPL, ARR_NULL_ELEMENT_IMPL, ARR_ZERO_ELEMENT_IMPL):
    assert _mutant != ARR_IMPL


def arr_nullable_elements(ir: dict) -> None:
    """tags の要素を null も持てるようにし（`items` に nullable）、期待にも null の要素を足す。"""
    arr_out(ir, "tags")["items"]["nullable"] = True
    for cid in ("F-011-C1", "F-011-C2"):
        stage_case(ir, cid)["expected"]["tags"] = ["x", "y", None]


def arr_multiset(ir: dict) -> None:
    """tags の期待を、同じ要素の重なりを含む並び（x が 2 つ）にする——順を問わなくても数は問う。"""
    stage_case(ir, "F-011-C1")["expected"]["tags"] = ["x", "y", "x"]


# 重なりを返す実装（題の順 a・b・c の tag を、そのまま並べる）と、重なりを減らす実装（set）
ARR_DUP_TAGS_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": [note["tag"] for note in shown],')
assert ARR_DUP_TAGS_IMPL != ARR_IMPL


def arr_expected(ir: dict, cid: str, **values) -> None:
    stage_case(ir, cid)["expected"].update(values)


def arr_written(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_011.py").read_text(encoding="utf-8")
    for needle in ("OUTPUT_TYPES = {'error': 'string', 'notes': {'type': 'array', 'items': {'type': 'object', 'properties': "
                   "{'kind': {'type': 'string'}, 'title': {'type': 'string'}}}}, 'page': {'type': 'object', 'properties': "
                   "{'next': {'type': 'string', 'nullable': True}, 'stamp': {'type': 'string'}, 'total': {'type': 'integer'}}}, "
                   "'tags': {'type': 'array', 'items': {'type': 'string'}, 'unordered': True}}",
                   "def shape_fits(spec, value):", "def matches(spec, want, got, env):",
                   "    def check(self, given, expected):\n        actual = self.call(given)\n        self.agree(f\"{OPERATION}({given!r})\", OUTPUT_TYPES, NULLABLE, actual, expected, {})\n",
                   "        return self.reason(TRACE_TYPES[operation], TRACE_NULLABLE[operation], actual, expected, {}) is None",
                   "NULLABLE = ()", "ANY = '$any'", "REF = '$ref'", "AS = 'as'",
                   "    def test_f_011_c1(self):\n        self.dynamic(", "    def test_f_011_c3(self):\n        self.check("):
        if needle not in test:
            return f"test_f_011.py に {needle!r} が無い"
    api = json.loads((repo / "scaffold" / "openapi.json").read_text(encoding="utf-8"))
    schemas = api["components"]["schemas"]
    output = schemas["ListNotesOutput"]["properties"]
    expected = {"notes": {"type": "array", "items": {"type": "object", "required": ["kind", "title"], "additionalProperties": False,
                                                      "properties": {"kind": {"type": "string", "enum": ["memo", "task"]}, "title": {"type": "string"}}}},
                "tags": {"type": "array", "items": {"type": "string"}},
                "page": {"type": "object", "required": ["next", "stamp", "total"], "additionalProperties": False,
                         "properties": {"next": {"type": ["string", "null"]}, "stamp": {"type": "string"}, "total": {"type": "integer"}}}}
    if output != expected:
        return f"OpenAPI の ListNotesOutput が違う（順を問うかは出さない）: {json.dumps(output, ensure_ascii=False)[:600]}"
    kinds = schemas["ListNotesInput"]["properties"]["kinds"]
    if kinds != {"type": "array", "items": {"type": "string", "enum": ["memo", "task"]}}:
        return f"OpenAPI の入力の配列が違う: {kinds}"
    types = (repo / "scaffold" / "types.py").read_text(encoding="utf-8")
    for needle in ("class ListNotesOutput_Notes_Item(TypedDict):\n    kind: Literal['memo', 'task']\n    title: str\n\n\n",
                   "class ListNotesOutput_Page(TypedDict):\n    next: str | None\n    stamp: str\n    total: int\n\n\n",
                   "class ListNotesOutput(TypedDict):\n    notes: list[ListNotesOutput_Notes_Item]\n    page: ListNotesOutput_Page\n    tags: list[str]\n",
                   "class ListNotesInput(TypedDict):\n    kinds: list[Literal['memo', 'task']]\n    origin: str\n"):
        if needle not in types:
            return f"types.py に {needle!r} が無い"
    # 書かない機能の Red テストは、足す前と同じバイト（配列・入れ子の道具を足さない）
    for rel in ("scaffold/tests/test_f_001.py", "scaffold/tests/test_f_002.py"):
        if hashlib.sha256((repo / rel).read_bytes()).hexdigest() != BASE_SHA256[rel]:
            return f"配列・入れ子を書かない {rel} が #1300 の前の生成物と違う"
        if "shape_fits" in (repo / rel).read_text(encoding="utf-8"):
            return f"配列・入れ子を書かない {rel} に配列・入れ子の道具がある"
    merge_with_script(repo)
    return fingerprint_matches(repo, bodies(repo)["F-011"], "F-011", "build/merged")


def arr_nullable_page(ir: dict) -> None:
    """page を null も持てるようにし（`nullable`）、2 件しか無い C2 は page が null（本体も後の呼び出しも）。"""
    arr_out(ir, "page")["nullable"] = True
    stage_case(ir, "F-011-C2")["expected"]["page"] = None
    stage_case(ir, "F-011-C2")["after"][0]["expected"]["page"] = None


ARR_NULL_PAGE_IMPL = ARR_IMPL.replace('"page": {"total": len(found),', '"page": None if len(found) < 3 else {"total": len(found),')
ARR_SORTED_TAGS_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": sorted({note["tag"] for note in shown}),')
assert ARR_NULL_PAGE_IMPL != ARR_IMPL and ARR_SORTED_TAGS_IMPL != ARR_IMPL


def arr_any_arrays(ir: dict) -> None:
    """notes の期待を、値でなく形（`$any` の `array`）にする。"""
    for cid in ("F-011-C1", "F-011-C2"):
        stage_case(ir, cid)["expected"]["notes"] = {"$any": "array"}


def arr_ref_only_tags(ir: dict) -> None:
    """C2 の本体は tags を形だけで見て、後の呼び出しの `$ref`（本体の tags）だけが値を比べる。"""
    stage_case(ir, "F-011-C2")["expected"]["tags"] = {"$any": "array"}


def arr_no_stamp(ir: dict) -> None:
    """stamp を持たない出力にし、C1 は期待に動的を書かない前提・後の状態のケースにする（後の呼び出しも中まで比べる）。C2 は `as` と `$ref` のまま。"""
    arr_out(ir, "page")["properties"].pop("stamp")
    for cid in ("F-011-C1", "F-011-C2"):
        stage_case(ir, cid)["expected"]["page"].pop("stamp")
    stage_case(ir, "F-011-C2")["after"][0]["expected"]["page"].pop("stamp")
    c1 = stage_case(ir, "F-011-C1")
    c1["after"] = [{"operation": "list_notes", "input": copy.deepcopy(c1["input"]), "expected": copy.deepcopy(c1["expected"])}]


ARR_NOSTAMP_IMPL = ARR_IMPL.replace(', "stamp": str(time.time())', "")
ARR_NOSTAMP_REVERSED_TAGS_IMPL = ARR_REVERSED_TAGS_IMPL.replace(', "stamp": str(time.time())', "")
ARR_NOSTAMP_REVERSED_NOTES_IMPL = ARR_REVERSED_NOTES_IMPL.replace(', "stamp": str(time.time())', "")
ARR_SHORT_NOTES_IMPL = ARR_IMPL.replace('for note in shown],', 'for note in shown[:2]],')
ARR_LONG_NOTES_IMPL = ARR_IMPL.replace('for note in shown],', 'for note in shown] + [{"title": "z", "kind": "memo"}],')
# 3 件のとき tags が x・y・y（期待は x・y・x）——同じ要素を二度数えると合ってしまう
ARR_WRONG_MULTISET_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),',
                                           '"tags": ["x", "y", "y"] if len(shown) == 3 else sorted({note["tag"] for note in shown}),')
for _mutant in (ARR_NOSTAMP_IMPL, ARR_NOSTAMP_REVERSED_TAGS_IMPL, ARR_NOSTAMP_REVERSED_NOTES_IMPL, ARR_SHORT_NOTES_IMPL,
                ARR_LONG_NOTES_IMPL, ARR_WRONG_MULTISET_IMPL):
    assert _mutant != ARR_IMPL


ARR_WRONG_TAG_IMPL = ARR_IMPL.replace('"tags": list({note["tag"] for note in shown}),', '"tags": [tag if tag != "y" else "q" for tag in sorted({note["tag"] for note in shown})],')
ARR_EXTRA_TOP_IMPL = ARR_IMPL.replace('    return {"notes":', '    return {"extra": 1, "notes":')
assert ARR_WRONG_TAG_IMPL != ARR_IMPL and ARR_EXTRA_TOP_IMPL != ARR_IMPL


def arr_plain(ir: dict) -> None:
    """期待に `$any`・`as`・`$ref` を 1 つも書かない（動的でない）機能にする——stamp を外し、C2 の後の呼び出しも値で書く。"""
    arr_no_stamp(ir)
    c2 = stage_case(ir, "F-011-C2")
    c2.pop("as")
    c2["after"][0]["expected"].update(notes=copy.deepcopy(c2["expected"]["notes"]), tags=copy.deepcopy(c2["expected"]["tags"]))


# 返した配列を実装が持ち続け、後の呼び出しがその配列を書き換える実装——束ねた配列を深く写さないと、`$ref` が書き換わった値と比べて通る
ARR_ALIAS_TAGS_IMPL = ARR_IMPL.replace('_notes = []', '_notes, _shared, _calls = [], [], []', 1).replace(
    '"tags": list({note["tag"] for note in shown}),', '"tags": _refill(sorted({note["tag"] for note in shown})),') + '''

def _refill(tags):
    _calls.append(1)
    _shared[:] = tags[:3 - len(_calls)]
    return _shared
'''
assert ARR_ALIAS_TAGS_IMPL != ARR_IMPL


def arr_setup_ref(ir: dict) -> None:
    """C2 を、前提の呼び出しで一覧を束ね（`as`）、本体の tags がそれと同じ（`$ref`）形にする。"""
    c2 = stage_case(ir, "F-011-C2")
    shape = {"notes": {"$any": "array"}, "tags": {"$any": "array"}, "page": {"$any": "object"}}
    c2["setup"].append({"operation": "list_notes", "input": copy.deepcopy(c2["input"]), "expected": shape, "as": "first"})
    c2.pop("as")
    c2.pop("after")
    c2["expected"] = {"notes": {"$any": "array"}, "tags": {"$ref": "first.tags"}, "page": {"$any": "object"}}


def arr_setup_ref_notes(ir: dict) -> None:
    """arr_setup_ref の `$ref` を notes（要素がオブジェクトの配列）に向ける。"""
    arr_setup_ref(ir)
    c2 = stage_case(ir, "F-011-C2")
    c2["expected"].update(tags={"$any": "array"}, notes={"$ref": "first.notes"})


# 要素の辞書を持ち続け、呼ぶたびに題を書き換えて、新しい配列に入れて返す実装——束ねた結果を 1 段しか写さないと、`$ref` が書き換わった要素と比べて通る
ARR_ALIAS_ELEMENTS_IMPL = ARR_IMPL.replace('_notes = []', '_notes, _view, _calls = [], [], []', 1).replace(
    '"notes": [{"title": note["title"], "kind": note["kind"]} for note in shown],', '"notes": _elements(shown),') + '''

def _elements(shown):
    _calls.append(1)
    if not _view:
        _view.extend({"title": note["title"], "kind": note["kind"]} for note in shown)
    else:
        for element in _view:
            element["title"] = f"z{len(_calls)}"
    return list(_view)
'''
assert ARR_ALIAS_ELEMENTS_IMPL != ARR_IMPL


def arr_nullable_any(ir: dict) -> None:
    """tags の要素を null も持てるようにし、期待は値でなく形（`$any` の `array`）にする。"""
    arr_out(ir, "tags")["items"]["nullable"] = True
    for cid in ("F-011-C1", "F-011-C2"):
        stage_case(ir, cid)["expected"]["tags"] = {"$any": "array"}


def arr_nested_unordered(ir: dict) -> None:
    """tags を、順を問わない配列の中に順を問う配列（要素は文字列）を持つ形にし、中の要素に `$any` を書く。"""
    arr_out(ir, "tags").update(items={"type": "array", "items": {"type": "string"}})
    arr_expected(ir, "F-011-C1", tags=[[{"$any": "string"}]])


def arr_mini(ir: dict) -> None:
    """出力に、page と同じ名前の項目でも形でもないオブジェクト（項目 total だけ）を足し、C2 の後の呼び出しで page の `$ref` を mini に書く。"""
    arr_op(ir)["output"]["mini"] = {"type": "object", "properties": {"total": {"type": "integer"}}}
    for cid in ("F-011-C1", "F-011-C2"):
        arr_expected(ir, cid, mini={"total": 1})
    stage_case(ir, "F-011-C2")["after"][0]["expected"]["mini"] = {"$ref": "first.page"}


def arr_called_by_discount(ir: dict) -> None:
    """配列を返す入口 list_notes を、割引の機能（F-001）の後の状態で呼ぶ——F-001 自身の出力は配列を持たない。"""
    stage_case(ir, "F-001-C1")["after"] = [{"operation": "list_notes", "input": {"origin": "root", "kinds": []},
                                            "expected": {"notes": [], "tags": [], "page": {"total": 0, "next": None, "stamp": {"$any": "string"}}}}]


def arr_v2_feature(fn: Callable[[dict], None], fid: str = "F-011") -> dict[str, str]:
    feature = copy.deepcopy(stage_feature(arr_ir()(IR), fid))
    fn(feature)
    return v2([feature])


def arr_v2_kept(repo: Path) -> str | None:
    """キーの順だけ変えた F-011 の本文は作らず、Red テストのバイトは変わらない。"""
    if bodies(repo):
        return f"キーの順だけ変えた F-011 の本文を作った: {list(bodies(repo))}"
    now = hashlib.sha256((repo / "scaffold" / "tests" / "test_f_011.py").read_bytes()).hexdigest()
    before = (repo / "before.sha256").read_text(encoding="utf-8")
    return None if now == before else f"キーの順だけ変えたのに test_f_011.py のバイトが変わった（{before[:12]} → {now[:12]}）"


def plant_arr_reordered_v2(repo: Path) -> None:
    (repo / "before.sha256").write_text(hashlib.sha256((repo / "scaffold" / "tests" / "test_f_011.py").read_bytes()).hexdigest(), encoding="utf-8")
    for rel, body in v2([reversed_keys(stage_feature(arr_ir()(IR), "F-011"))]).items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")



# ---- 決定表のケース（#1898。`references/spec-ir.md` の「決定表のケース」）。F-001 の割引の決定表を `tables` に書く
TABLE_SPEC = SPEC + """
## 割引の決定表

| 行 | ランク | 金額 | 割引 |
| --- | --- | --- | --- |
| R-F1 | gold | 0 以上 | 500 |
| R-F2 | silver | 10000 以上 | 300 |
| R-F3 | silver | 0〜9999 | 0 |
| R-F4 | どれでも | 負 | INVALID_AMOUNT |
"""
TABLE_RULES = [
    {"ref": "R-F1", "when": {"rank": "gold", "amount": {"min": 0}}, "expected": {"discount": 500}},
    {"ref": "R-F2", "when": {"rank": "silver", "amount": {"min": 10000}}, "expected": {"discount": 300}, "qa": ["Q-001"]},
    {"ref": "R-F3", "when": {"rank": "silver", "amount": {"min": 0, "max": 9999}}, "expected": {"discount": 0}},
    {"ref": "R-F4", "when": {"amount": {"max": -1}}, "error": "INVALID_AMOUNT"},
]
# 仕様のテストケースの表（番号が `scaffold.py` の内訳に数えられる）として書いた決定表——重なりの行 R-F5 を持つ
TABLE_SPEC_CASES = TABLE_SPEC.replace("| 行 | ランク |", "| テストケース | ランク |") + "| R-F5 | gold | 5 以上 | 500 |\n"
# 分け方: rank は silver・gold、amount は -1・0・9999・10000——8 件。silver・10000 は 4 番目（T1-C4）
TABLE_COMBOS = 8


def tabled(fn: Callable[[dict], None] | None = None) -> Callable[[dict], dict]:
    def apply(ir: dict) -> None:
        table = {"base": "F-001-C1", "rules": copy.deepcopy(TABLE_RULES)}
        ir["features"][0]["tables"] = [table]
        if fn:
            fn(table)
    return edit(apply)


def table_out(field: str, spec: dict, base, rule):
    """F-001 の出力に項目を 1 つ足し、書いたケース F-001-C1 と、同じ入力に当たる決定表の行 R-F3 に、その項目の期待を書く（狭いパスの反証 1・2）。"""
    def apply(ir: dict) -> None:
        feature = ir["features"][0]
        feature["operation"]["output"][field] = spec
        next(c for c in feature["cases"] if c["id"] == "F-001-C1")["expected"][field] = base
        rules = copy.deepcopy(TABLE_RULES)
        for index, value in ((0, base), (1, base), (2, rule)):
            rules[index]["expected"] = {**rules[index]["expected"], field: value}
        feature["tables"] = [{"base": "F-001-C1", "rules": rules}]
    return edit(apply)


TABLE_ONLY_RANK = edit(lambda ir: ir["features"][0].update(tables=[{"base": "F-001-C1", "rules": [
    {"ref": "R-F1", "when": {"rank": "gold"}, "expected": {"discount": 500}},
    {"ref": "R-F3", "when": {"rank": "silver"}, "expected": {"discount": 0}}]}]))
TABLE_IMPL = """
def calc_discount(rank, amount):
    if amount < 0:
        return {"error": "INVALID_AMOUNT"}
    if rank == "gold":
        return {"discount": 500}
    return {"discount": 300 if amount >= 10000 else 0}


def can_cancel(shipped):
    return {"ok": not shipped}
"""
# 陽性対照: 決定表の 1 つの組み合わせ（silver・10000）だけ違う結果を返す——手で書いたケース（silver・9999 と gold・-1）は満たす
ONE_OFF_IMPL = TABLE_IMPL.replace("amount >= 10000", "amount > 10000")
assert ONE_OFF_IMPL != TABLE_IMPL


def table_generated(repo: Path) -> str | None:
    test = (repo / "scaffold" / "tests" / "test_f_001.py").read_text(encoding="utf-8")
    methods = re.findall(r"def (test_f_001_t1_c\d+)\(self\)", test)
    if methods != [f"test_f_001_t1_c{n}" for n in range(1, TABLE_COMBOS + 1)]:
        return f"決定表のケースのメソッドが分け方の直積（{TABLE_COMBOS} 件）でない: {methods}"
    pairs = re.findall(r'# F-001-T1-C(\d+): 決定表 (R-F\d): rank="(\w+)"・amount=(-?\d+)', test)
    if [(r, k, int(a)) for _, r, k, a in pairs] != [("R-F4", "silver", -1), ("R-F3", "silver", 0), ("R-F3", "silver", 9999), ("R-F2", "silver", 10000),
                                                     ("R-F4", "gold", -1), ("R-F1", "gold", 0), ("R-F1", "gold", 9999), ("R-F1", "gold", 10000)]:
        return f"決定表のケースの行と組み合わせが分け方どおりでない: {pairs}"
    if "# F-001-T1-C4: 決定表 R-F2: rank=\"silver\"・amount=10000（Q-001）" not in test:
        return "行の qa がケースのコメントに出ない"
    if "self.check({'amount': 10000, 'rank': 'silver'}, {'discount': 300})" not in test:
        return "silver・10000 の期待が R-F2 の結果でない"
    body = (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")
    for needle in ("F-001-T1-C4", "R-F2", "test_f_001_t1_c4"):
        if needle not in body:
            return f"Issue の本文に {needle} が無い（どの行のどの組み合わせか分からない）"
    return None


def one_off_red(repo: Path) -> str | None:
    code, out = red_run(repo)
    if code == 0 or "FAILED (failures=1)" not in out:
        return f"1 つの組み合わせだけ違う実装で、失敗がちょうど 1 件でない: {out[-400:]}"
    if "test_f_001_t1_c4" not in out:
        return f"失敗したのが silver・10000 の組み合わせ（T1-C4）でない: {out[-400:]}"
    return None


def enum_amount(ir: dict) -> None:
    """amount に enum を書く——分け方は境で分けず enum の値だけ（-1・0・9999・10000・20000 の 5 値。Verifier 1 パス目の反証 1）。"""
    ir["features"][0]["operation"]["input"]["amount"]["enum"] = [-1, 0, 9999, 10000, 20000]
    ir["features"][0]["tables"] = [{"base": "F-001-C1", "rules": copy.deepcopy(TABLE_RULES)}]


ENUM_TABLE = edit(enum_amount)
OVER_LIMIT = tabled(lambda t: t["rules"].__setitem__(2, {"ref": "R-F3", "when": {"rank": "silver", "amount": list(range(0, 430, 10))},
                                                        "expected": {"discount": 0}}))
TABLE_V2 = copy.deepcopy(IR["features"][0])
TABLE_V2["tables"] = [{"base": "F-001-C1", "rules": copy.deepcopy(TABLE_RULES)}]
TABLE_V2["tables"][0]["rules"][1]["expected"] = {"discount": 400}  # v2 で R-F2 の割引を変えた


def table_v2_changed(repo: Path) -> str | None:
    body = (repo / "build" / "scaffold" / "issues" / "F-001.md").read_text(encoding="utf-8")
    if "| `F-001-T1-C4` | 変更 | 決定表 R-F2" not in body or "| `F-001-T1-C3` | 回帰 |" not in body:
        return f"v2 の本文に変えた組み合わせ（T1-C4）と新しい期待が無い: {body[body.find('## Red'):][:1500]}"
    if (repo / "build" / "scaffold" / "issues" / "F-002.md").exists():
        return "変えていない F-002 の本文を作った"
    return None


CASES: list[Case] = [
    # 仕様レビューの記録（#1044）——最後の実行の行が `抜けた` でなければ何も作らない（Issue の受入基準 3）
    Case("記録: 最後の実行が抜けていない", 1, "最後の実行の行（回 3）が 抜けていない——仕様レビューを抜けていない",
         record=PASSED_RECORD + "3,2026-11-03,抜けていない,満たさない,10,5,9,44,-,注文\n", pre=plant_old_issues, post=nothing_written),
    Case("記録: 抜けた後の実行でない行は見ない", 0, "最後の実行の行（回 2）が 抜けた",
         record=PASSED_RECORD + "3,2026-11-03,モデルの保存,-,-,-,-,-,-,-\n4,2026-11-03,上限,-,-,-,-,-,-,-\n"),
    Case("記録: 抜けていないの後に実行でない行があっても止める", 1, "最後の実行の行（回 3）が 抜けていない",
         record=PASSED_RECORD + "3,2026-11-03,抜けていない,満たさない,10,5,9,44,-,注文\n4,2026-11-04,利用者の判断,-,-,-,-,-,続ける,-\n",
         post=nothing_written),
    Case("記録: 記録が無い", 1, "spec-review/v1.csv: 仕様レビューの記録が無い", record=None, pre=plant_old_issues, post=nothing_written),
    Case("記録: 実行の行が無い", 1, "実行の行（結果が 抜けた／抜けていない）が無い",
         record=RECORD_HEAD + "1,2026-11-01,モデルの保存,-,-,-,-,-,-,-\n", post=nothing_written),
    Case("記録: 見出しに結果が無い", 2, "実行の記録の見出しに 結果 が無い", record=RECORD_HEAD.replace(",結果,", ",出来事,"),
         pre=plant_old_issues, post=nothing_written),
    Case("記録: --dry-run も止める", 1, "仕様レビューを抜けていない", args=("--dry-run",),
         record=PASSED_RECORD + "3,2026-11-03,抜けていない,満たさない,10,5,9,44,-,注文\n", pre=plant_old_issues, post=old_issues_kept),
    Case("記録: --check は記録で止めない", 0, "は新しい", args=("--check",), generate_first=True,
         pre=lambda repo: (repo / "spec-review" / "v1.csv").write_text(RECORD_HEAD, encoding="utf-8")),
    Case("記録: --upto で前の版を確かめるときは読まない", 0, "作れる", args=("--dry-run", "--upto", "1"),
         extra=v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}]),
         pre=lambda repo: (repo / "spec-review" / "v1.csv").unlink()),
    Case("記録: 作業中の版の記録を読む", 1, "spec-review/v2.csv: 最後の実行の行（回 3）が 抜けていない",
         extra=v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}]),
         pre=lambda repo: (repo / "spec-review" / "v2.csv").write_text(
             PASSED_RECORD + "3,2026-11-03,抜けていない,満たさない,10,5,9,44,-,注文\n", encoding="utf-8")),
    Case("記録: 抜けたなら作り、記録を読んだと言う", 0, "仕様レビューの記録: spec-review/v1.csv の最後の実行の行（回 2）が 抜けた——条件 2〜5 は記録を読んだだけ"),
    # 抜けた後の変更（#1707）——最後の `抜けた` の行の入力の指紋といまの指紋が違えば、書く生成と `--dry-run` は作らない
    Case("抜けた後: 変えなければ作る（陽性対照）", 0, "入力の指紋もいまと同じ", extra={SCREENS_COMMON: "検索はキーワード\n"}, pre=stamped(),
         post=files_written),
    Case("抜けた後: 画面の共通仕様を書き換えると止める", 1, "が変わった", extra={SCREENS_COMMON: "検索はキーワード\n"},
         pre=stamped(plant_old_issues, put(SCREENS_COMMON, "検索は項目ごとの部分一致\n")), post=nothing_written),
    Case("抜けた後: 止めたら spec-review を案内する", 1, "/spec-loop:spec-review をもう 1 回回す", extra={SCREENS_COMMON: "検索はキーワード\n"},
         pre=stamped(put(SCREENS_COMMON, "検索は項目ごとの部分一致\n"))),
    Case("抜けた後: Q&A 表を書き換えると止める", 1, "が変わった",
         pre=stamped(put(str(V1 / "shared" / "qa.csv"), HEADER + QA_DONE + QA_DONE2.replace("金額が負なら？", "金額が負のときは？") + INFRA_QA_ROWS))),
    Case("抜けた後: 共有の表を足すと止める", 1, "が変わった", pre=stamped(put(str(V1 / "shared" / "decision_table.csv"), "条件,結果\nA,B\n"))),
    Case("抜けた後: 要求を消すと止める", 1, "が変わった", extra={str(V1 / "requirements" / "a.md"): "要求\n"},
         pre=stamped(drop(str(V1 / "requirements" / "a.md")))),
    Case("抜けた後: 後の版で置き換えると止める", 1, "spec-review/v2.csv: 最後の実行の行（回 2）が 抜けた の後に",
         extra={**v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}]), SCREENS_COMMON: "検索はキーワード\n"},
         pre=stamped(put(str(V2 / "requirements" / "screens" / "common.md"), "検索は項目ごとの部分一致\n"))),
    Case("抜けた後: 仕様と図の書き出しは見ない", 0, "入力の指紋もいまと同じ",
         pre=stamped(put(str(V1 / "spec" / "order.md"), SPEC + "\n補足。\n"), put(str(V1 / "requirements" / "flow.svg"), "<svg/>\n"))),
    Case("抜けた後: --dry-run も止める", 1, "が変わった", args=("--dry-run",), extra={SCREENS_COMMON: "検索はキーワード\n"},
         pre=stamped(plant_old_issues, put(SCREENS_COMMON, "検索は項目ごとの部分一致\n")), post=old_issues_kept),
    Case("抜けた後: --check は指紋を見ない", 0, "は新しい", args=("--check",), generate_first=True, extra={SCREENS_COMMON: "検索はキーワード\n"},
         pre=stamped(put(SCREENS_COMMON, "検索は項目ごとの部分一致\n"))),
    Case("指紋: 列が無ければ警告して作る", 0, "入力の指紋が無い", post=files_written),
    Case("指紋: - なら警告して作る", 0, "入力の指紋が無い", record=fp_record("-"), post=files_written),
    # 2 パス目の CR2-1: 列はあるのに 抜けた の行に欄が無い（短い行）——想定外の例外にせず、警告して作る
    Case("指紋: 抜けた の行に欄が無ければ警告して作る", 0, "入力の指紋が無い", record=fp_record("-").replace(",-,-\n", ",-\n"), post=files_written),
    Case("指紋: 形が崩れていれば判定しない", 2, "sha256:<64 桁の 16 進> でない", record=fp_record("sha256:xyz"), pre=plant_old_issues,
         post=nothing_written_issues),
    # 画面の表だけに反映した行（#1707）——作業中の版の全体では条件 1 が止め、前の版の時点（`--upto`）では止めない
    Case("画面だけの反映先: 作業中の版の全体は止める", 1, "反映先が画面の表（requirements/screens/）だけ",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_SCREENS_ONLY, extra=v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])),
    Case("画面だけの反映先: --upto の前の版の時点は止めない", 0, "作れる", args=("--dry-run", "--upto", "1"),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_SCREENS_ONLY, extra=v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])),
    Case("画面だけの反映先: 印があれば止めない", 0, "作った",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_SCREENS_ONLY.replace("の検索,", "の検索（画面だけで足りる: 見た目の並び）,")),
    Case("作る", 0, "作った", post=files_written),
    Case("Red テストが失敗する", 0, post=expect_red(3)),
    Case("関数の無い実装でも失敗する", 0, impl=NO_FUNCTION_IMPL, post=expect_red(3)),
    Case("誤った実装で失敗する", 0, impl=WRONG_IMPL, post=expect_red(3)),
    Case("正しい実装で緑", 0, impl=GOOD_IMPL, post=expect_green),
    Case("型の違う実装で失敗する", 0, impl=WRONG_TYPE_IMPL, post=expect_red(2)),
    Case("本文から辿れる", 0, post=body_traceable),
    # #923: トレースのケース。陽性対照は排他で守る実装で緑、競合する実装で赤
    Case("トレース: 作る", 0, "作った", ir=traced(), extra=TRACE_FORMAL, post=trace_written),
    Case("トレース: 口の行はトレースのケースを持つ機能だけ", 0, "作った", ir=traced(), extra=TRACE_FORMAL, post=trace_kept_out),
    Case("トレース: 実装が無ければ失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, post=expect_red(7)),
    Case("トレース: 正しい実装で緑", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=LOCKED_IMPL, post=expect_green),
    Case("トレース: 競合する実装で失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=RACY_IMPL,
         post=expect_trace_red("結果が期待と違う")),
    Case("トレース: 口を呼ばない実装で失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=SILENT_IMPL,
         post=expect_trace_red("checkpoint を呼ばない呼び出しがある")),
    Case("トレース: 口の引数を受け取らない実装で失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=NO_KEYWORD_IMPL,
         post=expect_trace_red("TypeError")),
    Case("トレース: 状態を空に戻す関数が無ければ失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=NO_RESET_IMPL,
         post=expect_trace_red("未実装: spec_impl.reset_state が無い")),
    # 在庫 2 を 2 つが 1 ずつ引き当てる——競合する実装は 2 つとも 2 を読んで 1 を書くので、結果は同じで後の状態だけが違う
    Case("トレース: 後の状態だけで確かめる", 0, "作った", ir=traced(after_only), extra=TRACE_FORMAL, impl=RACY_IMPL,
         post=expect_trace_red("get_stock({'item': 'a'}) が {'stock': 1} を返した")),
    Case("トレース: 後の状態だけで確かめる（正しい実装）", 0, "作った", ir=traced(after_only), extra=TRACE_FORMAL, impl=LOCKED_IMPL,
         post=expect_green),
    Case("トレース: --red-check が数える", 0, "失敗 1 件（追加・変更）", args=("--red-check",), generate_first=True,
         ir=traced(), extra=TRACE_FORMAL, impl=RACY_IMPL),
    Case("トレース: 性能テストに入れない", 0, "作った",
         ir=traced(lambda ir: ir["features"][2].update(nfr=["N-001"])), extra={**TRACE_FORMAL, **with_nfr()}, post=trace_perf),
    Case("トレース: v2 でトレースを変えたら変更", 0, "作った", ir=traced(),
         extra=v2_trace(lambda f: f["cases"][1]["trace"]["steps"].reverse()), post=trace_v2("F-003-C2", "変更")),
    Case("トレース: 一部の段にだけ口を呼ぶ実装で失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=PARTIAL_IMPL,
         post=expect_trace_red("段 write の前で checkpoint を呼ばずに終わった")),
    Case("トレース: 段の名前を違える実装で失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=RENAMED_STEPS_IMPL,
         post=expect_trace_red("段 read の前で checkpoint を呼ばずに終わった")),
    Case("トレース: v2 で呼ぶ入口の型だけ変えたら変更", 0, "作った", ir=traced(),
         extra={**TRACE_FORMAL, **v2([dict(copy.deepcopy(STOCK_FEATURES[2]), operation=dict(
             copy.deepcopy(STOCK_FEATURES[2]["operation"]), output={"stock": {"type": "number"}}))])},
         post=trace_called_moved),
    Case("トレース: 排他を分けた競合する実装で失敗", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=TOCTOU_IMPL,
         post=expect_trace_red("結果が期待と違う")),
    Case("トレース: 排他の前で口を呼ぶ正しい実装で緑", 0, "作った", ir=traced(), extra=TRACE_FORMAL, impl=PRELOCK_IMPL,
         post=expect_green),
    Case("トレース: v2 でキーの順だけ変えても Red テストは同じ", 0, "作った", ir=traced(), extra=TRACE_FORMAL,
         generate_first=True, pre=plant_reordered_v2, post=reordered_kept),
    Case("トレース: v2 でほかのケースだけ変えたら回帰", 0, "作った", ir=traced(),
         extra=v2_trace(lambda f: f["cases"][0]["input"].update(qty=-1)), post=trace_v2("F-003-C2", "回帰")),
    # 環境の仮定（#1951）
    Case("環境の仮定: 機能が指す対象の記録から本文に写す", 0, "作った", ir=edit(env_formal), extra=env_files(ENV_VALUE), post=env_copied),
    Case("環境の仮定: 行が無い対象は小見出しを書かない", 0, "作った", ir=edit(env_formal), extra=env_files(None), post=env_absent),
    Case("環境の仮定: なし の対象は小見出しを書かない", 0, "作った", ir=edit(env_formal), extra=env_files("なし"), post=env_same_bytes),
    Case("環境の仮定: formal を書かない機能は書かない", 0, "作った", extra=env_files(ENV_VALUE), post=env_absent),
    Case("環境の仮定: トレースのケースの対象も数える", 0, "作った", ir=traced(), extra=env_files(ENV_VALUE), post=env_trace_target),
    Case("環境の仮定: 仮定の無い対象が先にあっても後ろの対象を写す", 0, "作った", ir=edit(env_two_targets),
         extra={**env_files(ENV_VALUE), ENV_OTHER_FILE: ENV_RECORD.replace("stock-reserve", ENV_OTHER).format("なし")}, post=env_two_copied),
    Case("環境の仮定: 仮定を持つ対象が 2 つなら両方を記録の並びのまま写す", 0, "作った", ir=edit(env_both_targets),
         extra={**env_files(ENV_VALUE), ENV_THIRD_FILE: ENV_RECORD.replace("stock-reserve", ENV_THIRD).format(ENV_THIRD_VALUE)}, post=env_both_copied),
    Case("環境の仮定: 機能とトレースで同じ対象を指しても 1 度だけ写す", 0, "作った", ir=traced(env_trace_and_feature), extra=env_files(ENV_VALUE),
         post=env_once),
    Case("環境の仮定: formal の記録が無い", 1, "F-001.formal: spec/formal/stock-reserve/README.md が無い", ir=edit(env_formal),
         pre=plant_old_issues, post=nothing_written),
    Case("環境の仮定: formal の名前の形", 1, "F-001.formal: 形式検査の対象の名前の形に反する",
         ir=edit(lambda ir: f1(ir).update(formal=["Stock_Reserve"]))),
    Case("環境の仮定: formal が空の配列", 1, "F-001.formal: 形式検査の対象の名前の 1 つ以上の配列でない",
         ir=edit(lambda ir: f1(ir).update(formal=[]))),
    Case("環境の仮定: formal の重複", 1, "F-001.formal: 重複している", extra=env_files(None),
         ir=edit(lambda ir: f1(ir).update(formal=["stock-reserve", "stock-reserve"]))),
    Case("環境の仮定: 同じ項目が 2 行ある記録", 1, "の「環境の仮定」が `なし` か",
         ir=edit(env_formal), extra={ENV_FILE: ENV_RECORD.format(ENV_VALUE) + "| 環境の仮定 | なし |\n"}),
    Case("環境の仮定: 消した機能の本文には小見出しを付けない", 0, "作った", extra={**env_files(ENV_VALUE), **v2([], removed="機能,F-002,取り消しはやめる\n")},
         ir=edit(lambda ir: [f.update(formal=["stock-reserve"]) for f in ir["features"][:2]]), post=env_not_in_removal),
    Case("環境の仮定: 種類の外の仮定", 1, "の「環境の仮定」が `なし` か", ir=edit(env_formal), extra=env_files("`速度` 速い")),
    Case("環境の仮定: v2 で仮定を持つ対象を指す機能を足したら本文にも写る", 0, "作った",
         extra={**env_files(ENV_VALUE), **v2([{**copy.deepcopy(IR["features"][0]), "formal": ["stock-reserve"]}])}, post=env_copied_v2),
    Case("トレース: 形式検査の記録が無い", 1, "F-003-C2.trace.formal: spec/formal/stock-reserve/README.md が無い", ir=traced(),
         pre=plant_old_issues, post=nothing_written),
    Case("トレース: 形式検査の対象の名前の形", 1, "F-003-C2.trace.formal: 形式検査の対象の名前の形に反する",
         ir=traced(lambda ir: trace_of(ir).update(formal="Stock_Reserve")), extra=TRACE_FORMAL),
    Case("トレース: 呼び出しが 1 つ", 1, "F-003-C2.trace.calls: 2 つ以上の呼び出しのオブジェクトでない",
         ir=traced(lambda ir: trace_of(ir)["calls"].pop("second")), extra=TRACE_FORMAL),
    Case("トレース: 入口が中間表現に無い", 1, "F-003-C2.trace.calls.second.operation: 中間表現の入口に無い: 'take'",
         ir=traced(lambda ir: trace_of(ir)["calls"]["second"].update(operation="take")), extra=TRACE_FORMAL),
    Case("トレース: 呼び出しの入力が型に反する", 1, "F-003-C2.trace.calls.first.input.qty: 型 integer でない",
         ir=traced(lambda ir: trace_of(ir)["calls"]["first"]["input"].update(qty="1")), extra=TRACE_FORMAL),
    Case("トレース: 前の呼び出しの期待が型に反する", 1, "F-003-C2.trace.setup[0].expected.stock: 型 integer でない",
         ir=traced(lambda ir: trace_of(ir)["setup"][0]["expected"].update(stock=True)), extra=TRACE_FORMAL),
    Case("トレース: 後の呼び出しの失敗が errors に無い", 1, "F-003-C2.trace.after[0].error: 入口 get_stock の errors に無い",
         ir=traced(lambda ir: (trace_of(ir)["after"][0].update(error="GONE"), trace_of(ir)["after"][0].pop("expected"))),
         extra=TRACE_FORMAL),
    Case("トレース: 段の呼び出しが calls に無い", 1, "F-003-C2.trace.steps[3]: 呼び出し 'third' が calls に無い",
         ir=traced(lambda ir: trace_of(ir)["steps"][3].__setitem__(0, "third")), extra=TRACE_FORMAL),
    Case("トレース: 段の名前の形", 1, "F-003-C2.trace.steps[0]: 段の名前の形に反する",
         ir=traced(lambda ir: trace_of(ir)["steps"][0].__setitem__(1, "Read")), extra=TRACE_FORMAL),
    Case("トレース: 段の形", 1, "F-003-C2.trace.steps[1]: [呼び出しの名前, 段の名前] の形でない",
         ir=traced(lambda ir: trace_of(ir)["steps"].__setitem__(1, "second.read")), extra=TRACE_FORMAL),
    Case("トレース: 段に出ない呼び出し", 1, "F-003-C2.trace.steps: 段に出ない呼び出しがある: second",
         ir=traced(lambda ir: trace_of(ir).update(steps=[["first", "read"], ["first", "write"]])), extra=TRACE_FORMAL),
    Case("トレース: 確かめるものが無い", 1, "F-003-C2.trace: outcomes と after のどちらも無い",
         ir=traced(lambda ir: (trace_of(ir).pop("outcomes"), trace_of(ir).pop("after"))), extra=TRACE_FORMAL),
    Case("トレース: 結果の数が呼び出しの数と違う", 1, "F-003-C2.trace.outcomes: 呼び出しの数と同じ長さの配列でない",
         ir=traced(lambda ir: trace_of(ir)["outcomes"].pop()), extra=TRACE_FORMAL),
    Case("トレース: 結果がどの入口の形にも合わない", 1,
         "F-003-C2.trace.outcomes[1]: どの呼び出しの入口の出力（か errors）の形にも合わない",
         ir=traced(lambda ir: trace_of(ir)["outcomes"].__setitem__(1, {"error": "GONE"})), extra=TRACE_FORMAL),
    Case("トレース: 入力に口と同じ名前の項目", 1, "F-003-C2.trace.calls.first: 入口 reserve の入力に項目 `checkpoint` がある",
         ir=traced(lambda ir: (ir["features"][2]["operation"]["input"].update(checkpoint={"type": "boolean"}),
                               ir["features"][2]["cases"][0]["input"].update(checkpoint=False),
                               [c["input"].update(checkpoint=False) for c in trace_of(ir)["calls"].values()])),
         extra=TRACE_FORMAL),
    Case("トレース: 口と同じ名前の入口", 1, "入口の名前 `reset_state` は、トレースのケースが実装に求める口",
         ir=traced(lambda ir: (ir["features"][3]["operation"].update(id="reset_state"),
                               [c.update(operation="reset_state") for c in trace_of(ir)["setup"]])), extra=TRACE_FORMAL),
    Case("トレース: 入出力と一緒に書く", 1, "F-003.cases[1]: 決まりに無いキー `input`",
         ir=traced(lambda ir: ir["features"][2]["cases"][1].update(input={"item": "a", "qty": 1})), extra=TRACE_FORMAL),
    Case("トレース: 入出力のケースが無い機能", 1, "F-003.cases: 入出力のケース（`trace` でないもの）が 1 つも無い",
         ir=traced(lambda ir: ir["features"][2]["cases"].pop(0)), extra=TRACE_FORMAL),
    # #1298: 入出力のケースの前提（setup）・後の状態（after）と、入口の無い前提を作る口（seed）
    Case("前提・後の状態: 作る", 0, "作った", ir=staged_ir(), post=stage_written),
    Case("前提・後の状態: 実装が無ければ失敗", 0, "作った", ir=staged_ir(), post=expect_red(8)),
    Case("前提・後の状態: 正しい実装で緑", 0, "作った", ir=staged_ir(), impl=STAGE_IMPL, post=expect_green),
    # 前提（set_stock）が効かない・後の状態が変わらない実装は、前提だけのケースと後の状態だけのケースの両方が落ちる
    Case("前提・後の状態: 前提を無視する実装で失敗", 0, "作った", ir=staged_ir(), impl=STAGE_NO_STORE_IMPL,
         post=stage_red(2, "test_f_004_c3", "test_f_004_c2")),
    Case("前提・後の状態: 後の状態を変えない実装で失敗", 0, "作った", ir=staged_ir(), impl=STAGE_NO_STORE_IMPL,
         post=stage_red(2, "get_stock({'item': 'y'}) が {'stock': 0} を返した（期待 {'stock': 3}）")),
    Case("前提・後の状態: 状態を空に戻す関数が無ければ失敗", 0, "作った", ir=staged_ir(), impl=STAGE_NO_RESET_IMPL,
         post=stage_red(2, "未実装: spec_impl.reset_state が無い")),
    Case("前提・後の状態: --red-check が数える", 0, "失敗 2 件（追加・変更）", args=("--red-check",), generate_first=True,
         ir=staged_ir(), impl=STAGE_NO_STORE_IMPL),
    Case("前提・後の状態: トレースのケースと一緒でも作る", 0, "作った", ir=staged_ir(trace=True), extra=TRACE_FORMAL,
         post=stage_both_written),
    Case("前提・後の状態: トレースのケースと一緒でも正しい実装で緑", 0, "作った", ir=staged_ir(trace=True), extra=TRACE_FORMAL,
         impl=LOCKED_IMPL, post=expect_green),
    Case("前提・後の状態: 性能テストの入力に入れる・混ぜない", 0, "作った",
         ir=staged_ir(lambda ir: stage_feature(ir, "F-004").update(nfr=["N-001"])), extra=with_nfr(),
         post=lambda repo: None if "INPUTS = [{'item': 'b', 'qty': 3}, {'item': 'y', 'qty': 3}, {'item': 'x', 'qty': 2}]" in (
             repo / "scaffold" / "perf" / "perf_f_004.py").read_text(encoding="utf-8") else "性能テストの入力が入出力のケースの入力でない"),
    # 文書の例（spec-ir.md の「前提と後の状態」の json）を、そのまま生成に通す。ケースは全部で 9 件
    Case("前提・後の状態: 文書の例を作る", 0, "作った", ir=doc_ir(), post=doc_written),
    Case("前提・後の状態: 文書の例は実装が無ければ失敗", 0, "作った", ir=doc_ir(), post=expect_red(9)),
    Case("前提・後の状態: 文書の例の正しい実装で緑", 0, "作った", ir=doc_ir(), impl=DOC_IMPL, post=expect_green),
    Case("前提・後の状態: seed が何もしない実装で失敗", 0, "作った", ir=doc_ir(), impl=DOC_NO_SEED_IMPL,
         post=stage_red(3, "test_f_006_c1", "test_f_007_c1", "test_f_007_c3")),
    Case("前提・後の状態: seed の関数が無ければ失敗", 0, "作った", ir=doc_ir(), impl=DOC_NO_SEED_FUNCTION_IMPL,
         post=stage_red(3, "未実装: spec_impl.seed が無い")),
    Case("前提・後の状態: 文書の例で状態を空に戻す関数が無ければ失敗", 0, "作った", ir=doc_ir(), impl=DOC_NO_RESET_IMPL,
         post=stage_red(3, "未実装: spec_impl.reset_state が無い")),
    Case("前提・後の状態: 状態を空に戻さない実装で失敗", 0, "作った", ir=doc_ir(), impl=DOC_LEAKY_IMPL,
         post=stage_red(2, "create_order({'customer': 'c1', 'order_no': 'A-1'}) が {'error': 'DUPLICATE'} を返した")),
    Case("前提・後の状態: 取り消しを覚えない実装で失敗", 0, "作った", ir=doc_ir(), impl=DOC_NO_CANCEL_IMPL,
         post=stage_red(1, "get_order({'order_no': 'A-1'}) が {'status': 'open'} を返した（期待 {'status': 'cancelled'}）")),
    Case("前提・後の状態: v2 で前提を変えたら変更", 0, "作った", ir=staged_ir(),
         extra=stage_v2_feature(lambda f: f["cases"][1].update(setup=[dict(STAGE_COUNT_CASE["setup"][0])])),
         post=trace_v2_of("F-004", "F-004-C2", "変更")),
    Case("前提・後の状態: v2 で既にある前提の値だけ変えたら変更", 0, "作った", ir=staged_ir(),
         extra=stage_v2_feature(lambda f: f["cases"][2]["setup"][0]["input"].update(qty=3) or
                                f["cases"][2]["setup"][0]["expected"].update(stock=3)),
         post=trace_v2_of("F-004", "F-004-C3", "変更")),
    Case("前提・後の状態: v2 で後の状態を変えたら変更", 0, "作った", ir=staged_ir(),
         extra=stage_v2_feature(lambda f: f["cases"][1]["after"][0]["expected"].update(stock=4) or
                                f["cases"][1]["after"][0].update(input={"item": "z"})),
         post=trace_v2_of("F-004", "F-004-C2", "変更")),
    Case("前提・後の状態: v2 でほかのケースだけ変えたら回帰", 0, "作った", ir=staged_ir(),
         extra=stage_v2_feature(lambda f: f["cases"][0]["input"].update(qty=4) or f["cases"][0]["expected"].update(stock=4)),
         post=trace_v2_of("F-004", "F-004-C2", "回帰")),
    Case("前提・後の状態: v2 で後の状態が呼ぶ入口の型だけ変えたら変更", 0, "作った", ir=staged_ir(),
         extra=v2([dict(copy.deepcopy(STOCK_FEATURES[2]), operation=dict(copy.deepcopy(STOCK_FEATURES[2]["operation"]),
                                                                            output={"stock": {"type": "number"}}))]),
         post=stage_v2_moved),
    Case("前提・後の状態: v2 でキーの順だけ変えても Red テストは同じ", 0, "作った", ir=staged_ir(), generate_first=True,
         pre=plant_stage_reordered_v2, post=stage_reordered_kept),
    Case("前提・後の状態: setup が空の配列", 1, "F-006-C1.setup: 1 つ以上の呼び出しの配列でない",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1").update(setup=[]))),
    Case("前提・後の状態: after が配列でない", 1, "F-006-C1.after: 1 つ以上の呼び出しの配列でない",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1").update(after={}))),
    Case("前提・後の状態: 入口が中間表現に無い", 1, "F-007-C3.setup[1].operation: 中間表現の入口に無い: 'take'",
         ir=doc_ir(lambda ir: stage_case(ir, "F-007-C3")["setup"][1].update(operation="take"))),
    Case("前提・後の状態: 呼び出しの入力が型に反する", 1, "F-007-C3.setup[1].input.order_no: 型 string でない",
         ir=doc_ir(lambda ir: stage_case(ir, "F-007-C3")["setup"][1]["input"].update(order_no=1))),
    Case("前提・後の状態: 後の期待が型に反する", 1, "F-007-C3.after[1].expected.status: 型 string でない",
         ir=doc_ir(lambda ir: stage_case(ir, "F-007-C3")["after"][1]["expected"].update(status=True))),
    Case("前提・後の状態: 期待も error も無い", 1, "F-007-C3.setup[1]: expected と error のちょうど片方だけを書く",
         ir=doc_ir(lambda ir: stage_case(ir, "F-007-C3")["setup"][1].pop("expected"))),
    Case("前提・後の状態: 入口の error が errors に無い", 1, "F-007-C3.setup[1].error: 入口 create_order の errors に無い: 'NOPE'",
         ir=doc_ir(lambda ir: stage_case(ir, "F-007-C3")["setup"][1].update(error="NOPE") or
                   stage_case(ir, "F-007-C3")["setup"][1].pop("expected"))),
    Case("前提・後の状態: seed の名前の形", 1, "F-006-C1.setup[0].seed: 前提の名前の形に反する",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1")["setup"][0].update(seed="Customer"))),
    Case("前提・後の状態: seed の values が空", 1, "F-006-C1.setup[0].values: 1 つ以上の項目のオブジェクトでない",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1")["setup"][0].update(values={}))),
    Case("前提・後の状態: seed の値が入れ子", 1, "F-006-C1.setup[0].values.id: 文字列・数・真偽・null のどれでもない",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1")["setup"][0]["values"].update(id=["c1"]))),
    Case("前提・後の状態: seed の項目の名前の形", 1, "F-006-C1.setup[0].values: 項目の名前の形に反する",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1")["setup"][0]["values"].update(Id="c1"))),
    Case("前提・後の状態: seed に決まりに無いキー", 1, "F-006-C1.setup[0]: 決まりに無いキー `note`",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1")["setup"][0].update(note="x"))),
    Case("前提・後の状態: seed と入口のキーを混ぜる", 1, "F-006-C1.setup[0]: 決まりに無いキー `input`",
         ir=doc_ir(lambda ir: stage_case(ir, "F-006-C1")["setup"][0].update(input={}))),
    Case("前提・後の状態: seed と同じ名前の入口", 1, "入口の名前 `seed` は、`setup`・`after` が実装に求める口",
         ir=doc_ir(lambda ir: ir["features"].append(plain_feature("F-009", "seed")))),
    Case("前提・後の状態: 入力に seed の項目がある入口", 1, "入口 tag の入力に項目 `seed` がある",
         ir=doc_ir(lambda ir: ir["features"].append(plain_feature("F-009", "tag", {"seed": {"type": "string"}})))),
    # 陽性対照: seed を書かないなら、口と同じ名前の入口・入力の項目を使える
    Case("前提・後の状態: seed を書かなければ同じ名前の入口を使える", 0, "作った",
         ir=staged_ir(lambda ir: ir["features"].append(plain_feature("F-009", "seed", {"seed": {"type": "string"}})))),
    Case("前提・後の状態: setup を書いたケースがあるとき入口の名前 reset_state", 1,
         "入口の名前 `reset_state` は、前提・後の状態（`setup`・`after`）のケースが実装に求める口",
         ir=staged_ir(lambda ir: ir["features"].append(plain_feature("F-009", "reset_state")))),
    Case("前提・後の状態: 書かなければ入口の名前 reset_state を使える", 0, "作った",
         ir=edit(lambda ir: ir["features"].append(plain_feature("F-009", "reset_state")))),
    Case("前提・後の状態: トレースのケースの直下には書けない", 1, "F-003.cases[1]: 決まりに無いキー `setup`",
         ir=traced(lambda ir: ir["features"][2]["cases"][1].update(setup=[dict(STAGE_COUNT_CASE["setup"][0])])), extra=TRACE_FORMAL),
    Case("前提・後の状態: トレースの setup に seed は書けない", 1, "F-003-C2.trace.setup[0]: `operation` が無い",
         ir=traced(lambda ir: trace_of(ir)["setup"].__setitem__(0, {"seed": "item", "values": {"id": "a"}})), extra=TRACE_FORMAL),
    # #1299: 実行ごとに変わる出力を型・同一性で比べる（`$any`・`$ref`・`as`）。文書の例（F-009・F-010。ケースは 8 件）を通す
    Case("動的: 作る", 0, "作った", ir=dyn_ir(), post=dyn_written),
    Case("動的: 実装が無ければ失敗", 0, "作った", ir=dyn_ir(), post=expect_red(8)),
    Case("動的: 文書の実装の例で緑（URN は呼ぶたびに違う）", 0, "作った", ir=dyn_ir(), impl=DYN_IMPL, post=expect_green),
    Case("動的: 型の違う値を返す実装で失敗", 0, "作った", ir=dyn_ir(), impl=DYN_INT_URN_IMPL,
         post=stage_red(3, "create_document({'title': '契約書'}): urn が 1（期待 型 string）")),
    Case("動的: null を許さない項目が null なら失敗", 0, "作った", ir=dyn_ir(), impl=DYN_NONE_URN_IMPL,
         post=stage_red(3, "urn が None（期待 型 string）")),
    Case("動的: 真偽値を integer の項目に返す実装で失敗", 0, "作った", ir=dyn_ir(), impl=DYN_BOOL_VERSION_IMPL,
         post=stage_red(3, "version が True（期待 型 integer）", "version が True（期待 1）")),
    Case("動的: 期待に無い項目を返す実装で失敗", 0, "作った", ir=dyn_ir(), impl=DYN_EXTRA_IMPL,
         post=stage_red(3, "を返した（期待の項目は ['urn', 'version']）")),
    Case("動的: 前に返った値と違う値を返す実装で失敗", 0, "作った", ir=dyn_ir(), impl=DYN_OTHER_URN_IMPL,
         post=stage_red(1, "get_document({'title': '契約書'}): urn が 'urn:doc:other'（期待 created.urn と同じ値（'urn:doc:")),
    # 読むたびに URN が変わる実装——本体を `as` で束ね、後の状態の `$ref` で比べるケース（F-010-C3）が落とす
    Case("動的: 後の状態の $ref が、本体で束ねた値と比べる", 0, "作った", ir=dyn_ir(), impl=DYN_FRESH_URN_IMPL,
         post=stage_red(2, "（期待 read.urn と同じ値（'urn:doc:fresh")),
    Case("動的: 動的でない項目は等しさで比べる", 0, "作った", ir=dyn_ir(), impl=DYN_WRONG_TITLE_IMPL,
         post=stage_red(2, "title が 'x'（期待 '契約書'）")),
    # 前提・後の状態を持たない動的なケース（F-009-C1）は、状態を空に戻す関数が無くても通る——失敗は前提・後の状態を持つ 2 件だけ
    Case("動的: 状態を空に戻す関数は前提・後の状態を持つケースだけが求める", 0, "作った", ir=dyn_ir(), impl=DYN_NO_RESET_IMPL,
         post=stage_red(2, "未実装: spec_impl.reset_state が無い")),
    Case("動的: null を許す項目の null は型を見ない", 0, "作った", ir=edit(dyn_nullable), impl=NULLABLE_IMPL, post=expect_green),
    Case("動的: null を許す項目の型の違う値は落ちる", 0, "作った", ir=edit(dyn_nullable), impl=NULLABLE_BAD_LABEL_IMPL,
         post=stage_red(1, "label が 5（期待 型 string）")),
    Case("動的: 版が真偽値の実装で $ref が落ちる（等しいが型が違う）", 0, "作った", ir=dyn_ir(), impl=DYN_BOOL_STORED_IMPL,
         post=stage_red(2, "version が True（期待 created.version と同じ値（1））")),
    Case("動的: 束ねた結果は写す（実装が返した辞書を後で書き換えても $ref は返った時点の値と比べる）", 0, "作った", ir=dyn_ir(), impl=DYN_ALIAS_IMPL,
         post=stage_red(2, "version が 2（期待 created.version と同じ値（1））")),
    Case("動的: $ref の指した値が null でないのに null を返す実装で失敗", 0, "作った", ir=edit(dyn_nullable_ref), impl=NULLABLE_REF_IMPL,
         post=stage_red(1, "label が None（期待 first.label と同じ値（'x'））")),
    Case("動的: 動的なケースの前提に失敗を期待する呼び出しを書ける", 0, "作った", ir=dyn_ir(dyn_setup_error), impl=DYN_IMPL, post=expect_green),
    Case("動的: $ref が本体の自分自身を指す", 1, "F-010-C3.expected.urn.$ref: `read` は、この呼び出しより前に `as` で束ねた名前でない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C3")["expected"].update(urn={"$ref": "read.urn"}))),
    Case("動的: seed を書いた動的なケースは、前提の seed を呼ぶ実装で緑", 0, "作った", ir=dyn_ir(dyn_seeded), impl=DYN_SEED_IMPL, post=expect_green),
    Case("動的: 後の呼び出しだけが動的なケースも動的に比べる", 0, "作った", ir=dyn_ir(dyn_after_only), impl=DYN_IMPL, post=expect_green),
    Case("動的: as だけを書いたケースも動的に作る", 0, "作った", ir=edit(dyn_as_only), impl=NULLABLE_IMPL, post=dyn_as_written),
    Case("動的: v2 で期待を $ref から $any に変えたら変更", 0, "作った", ir=dyn_ir(),
         extra=dyn_v2_feature(lambda f: f["cases"][0]["expected"].update(version={"$any": "integer"})),
         post=trace_v2_of("F-010", "F-010-C1", "変更")),
    Case("動的: v2 でほかのケースだけ変えたら回帰", 0, "作った", ir=dyn_ir(),
         extra=dyn_v2_feature(lambda f: f["cases"][1].update(input={"title": "x"})),
         post=trace_v2_of("F-010", "F-010-C1", "回帰")),
    Case("動的: $any の型が項目の型と違う", 1, "F-009-C1.expected.version.$any: 項目の型 integer と違う（string）",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-009-C1")["expected"].update(version={"$any": "string"}))),
    Case("動的: $any の型が決まりに無い", 1, "F-009-C1.expected.urn.$any: 型 `date` は決まりに無い",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-009-C1")["expected"].update(urn={"$any": "date"}))),
    Case("動的: $any と $ref を両方書く", 1, "F-010-C1.expected.urn: `$any` か `$ref` のどちらか 1 つだけ",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["expected"].update(urn={"$any": "string", "$ref": "created.urn"}))),
    Case("動的: $ref の形", 1, "F-010-C1.expected.urn.$ref: `<束ねた名前>.<出力の項目>` の形でない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["expected"].update(urn={"$ref": "created"}))),
    Case("動的: $ref が後ろの呼び出しを指す", 1, "F-010-C3.expected.version.$ref: `again` は、この呼び出しより前に `as` で束ねた名前でない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C3")["expected"].update(version={"$ref": "again.version"}) or
                   stage_case(ir, "F-010-C3")["after"][0].update({"as": "again"}))),
    Case("動的: $ref が自分自身を指す", 1, "F-010-C1.setup[0].expected.urn.$ref: `created` は、この呼び出しより前に `as` で束ねた名前でない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["setup"][0]["expected"].update(urn={"$ref": "created.urn"}))),
    Case("動的: $ref が束ねていない名前を指す", 1, "F-010-C1.expected.urn.$ref: `nope` は、この呼び出しより前に `as` で束ねた名前でない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["expected"].update(urn={"$ref": "nope.urn"}))),
    Case("動的: $ref が出力に無い項目を指す", 1, "F-010-C1.expected.title.$ref: `created` の入口の出力に項目 `title` が無い",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["expected"].update(title={"$ref": "created.title"}))),
    Case("動的: $ref の型が項目の型と違う", 1, "F-010-C3.after[0].expected.urn.$ref: 指す項目 read.version の型 integer が、項目の型 string と違う",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C3")["after"][0]["expected"].update(urn={"$ref": "read.version"}))),
    Case("動的: as の名前の形", 1, "F-010-C3.as: 名前の形に反する",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C3").update({"as": "Read"}))),
    Case("動的: error の呼び出しは束ねられない", 1, "F-010-C1.setup[0].as: `expected` の無い呼び出しの結果は束ねられない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["setup"][0].pop("expected") and None or
                   stage_case(ir, "F-010-C1")["setup"][0].update(error="EMPTY_TITLE"))),
    Case("動的: error のケースの本体は束ねられない", 1, "F-009-C3.as: `expected` の無い呼び出しの結果は束ねられない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-009-C3").update({"as": "x"}))),
    Case("動的: as の名前が重なる", 1, "F-010-C1.setup[1].as: 名前 `created` が、同じケースの前の `as` と重なっている",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["setup"].append(copy.deepcopy(stage_case(ir, "F-010-C1")["setup"][0])))),
    Case("動的: seed には as を書けない", 1, "F-010-C1.setup[1]: 決まりに無いキー `as`",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-010-C1")["setup"].append({"seed": "customer", "values": {"id": "c1"}, "as": "x"}))),
    Case("動的: input には $any を書けない", 1, "F-009-C1.input.title: 型 string でない",
         ir=dyn_ir(lambda ir: stage_case(ir, "F-009-C1")["input"].update(title={"$any": "string"}))),
    Case("動的: トレースの setup には $any を書けない", 1, "F-003-C2.trace.setup[0].expected.stock: 型 integer でない",
         ir=traced(lambda ir: trace_of(ir)["setup"][0]["expected"].update(stock={"$any": "integer"})), extra=TRACE_FORMAL),
    Case("動的: トレースの setup には as を書けない", 1, "F-003-C2.trace.setup[0]: 決まりに無いキー `as`",
         ir=traced(lambda ir: trace_of(ir)["setup"][0].update({"as": "x"})), extra=TRACE_FORMAL),
    Case("動的: トレースのケースの直下には as を書けない", 1, "F-003.cases[1]: 決まりに無いキー `as`",
         ir=traced(lambda ir: ir["features"][2]["cases"][1].update({"as": "x"})), extra=TRACE_FORMAL),
    # #1300: 項目の型に配列と入れ子のオブジェクトを足す（`items`・`properties`・`unordered`）。文書の例（F-011）を通す
    Case("配列: 作る", 0, "作った", ir=arr_ir(), post=arr_written),
    Case("配列: 実装が無ければ失敗", 0, "作った", ir=arr_ir(), post=expect_red(6)),
    Case("配列: 文書の実装の例で緑（tags の並びは返すたびに違ってよい）", 0, "作った", ir=arr_ir(), impl=ARR_IMPL, post=expect_green),
    Case("配列: 順を問う配列の並びが違う実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_REVERSED_NOTES_IMPL,
         post=stage_red(2, "notes が [{'title': 'c', 'kind': 'memo'}")),
    Case("配列: 順を問わない配列は並びが違う実装でも緑", 0, "作った", ir=arr_ir(), impl=ARR_REVERSED_TAGS_IMPL, post=expect_green),
    Case("配列: 順を問う印を外すと、並びが違う実装で失敗（陽性対照）", 0, "作った",
         ir=arr_ir(lambda ir: arr_out(ir, "tags").pop("unordered")), impl=ARR_REVERSED_TAGS_IMPL, post=stage_red(2, "tags が ['y', 'x']")),
    Case("配列: 順を問わない配列は並びが同じ実装も緑", 0, "作った", ir=arr_ir(), impl=ARR_SORTED_TAGS_IMPL, post=expect_green),
    Case("配列: 要素が足りない実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_FEWER_TAGS_IMPL, post=stage_red(2, "tags が ['x']")),
    Case("配列: 順を問わなくても同じ要素の数は見る", 0, "作った", ir=arr_ir(arr_multiset), impl=ARR_IMPL, post=stage_red(1, "tags が")),
    Case("配列: 同じ要素の重なりは並びが違っても合う", 0, "作った", ir=arr_ir(arr_multiset), impl=ARR_DUP_TAGS_IMPL, post=expect_green),
    Case("配列: 入れ子の項目の型が違う（4.0 は integer でない）実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_FLOAT_TOTAL_IMPL,
         post=stage_red(2, "'total': 4.0")),
    Case("配列: 入れ子のオブジェクトに余る項目がある実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_EXTRA_KEY_IMPL, post=stage_red(2, "'size': 1")),
    Case("配列: 入れ子のオブジェクトに足りない項目がある実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_MISSING_KEY_IMPL,
         post=stage_red(2, "notes が [{'title': 'a'}")),
    Case("配列: 入れ子の $any の型が違う実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_INT_STAMP_IMPL, post=stage_red(2, "'stamp': 1")),
    Case("配列: 配列でない値を返す実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_TUPLE_NOTES_IMPL, post=stage_red(2, "notes が ({'title': 'a'")),
    Case("配列: $any の array は中の型まで見る（要素の題が整数なら落ちる）", 0, "作った", ir=arr_ir(arr_any_arrays), impl=ARR_BAD_TITLE_IMPL,
         post=stage_red(2, "notes が [{'title': 1")),
    Case("配列: $any の array は中の値を見ない", 0, "作った", ir=arr_ir(arr_any_arrays), impl=ARR_IMPL, post=expect_green),
    Case("配列: $any の array は足りない項目も落とす", 0, "作った", ir=arr_ir(arr_any_arrays), impl=ARR_MISSING_KEY_IMPL, post=stage_red(2, "notes が [{'title': 'a'}")),
    Case("配列: 束ねた配列を実装が後で書き換えても $ref は返った時点の値と比べる", 0, "作った", ir=arr_ir(arr_ref_only_tags), impl=ARR_ALIAS_TAGS_IMPL,
         post=stage_red(1, "tags が []")),
    Case("配列: 前提で束ねた配列と同じ配列を返す実装で緑", 0, "作った", ir=arr_ir(arr_setup_ref), impl=ARR_IMPL, post=expect_green),
    Case("配列: 束ねた配列の要素を実装が後で書き換えても $ref は返った時点の値と比べる", 0, "作った", ir=arr_ir(arr_setup_ref_notes), impl=ARR_ALIAS_ELEMENTS_IMPL,
         post=stage_red(1, "notes が [{'title': 'z3'")),
    Case("配列: 前提で束ねた配列を実装が後で書き換えても $ref は返った時点の値と比べる", 0, "作った", ir=arr_ir(arr_setup_ref), impl=ARR_ALIAS_TAGS_IMPL,
         post=stage_red(1, "tags が []")),
    Case("配列: $any の array は余る項目も落とす", 0, "作った", ir=arr_ir(arr_any_arrays), impl=ARR_EXTRA_KEY_IMPL, post=stage_red(2, "'size': 1")),
    Case("配列: 順を問わない配列の $ref は、並びが変わった配列に合う", 0, "作った", ir=arr_ir(), impl=ARR_FLIP_TAGS_IMPL, post=expect_green),
    Case("配列: $ref が指した配列と違う配列を返す実装で失敗", 0, "作った", ir=arr_ir(arr_ref_only_tags), impl=ARR_SHRINK_TAGS_IMPL,
         post=stage_red(1, "tags が []")),
    Case("配列: 要素の nullable は null の要素を許す", 0, "作った", ir=arr_ir(arr_nullable_elements), impl=ARR_NULL_ELEMENT_IMPL, post=expect_green),
    Case("配列: 要素の nullable は null 以外の型の違う値を許さない", 0, "作った", ir=arr_ir(arr_nullable_elements), impl=ARR_ZERO_ELEMENT_IMPL,
         post=stage_red(2, "tags が ['x', 'y', 0]")),
    Case("配列: 要素の nullable を書かなければ null の要素は落ちる", 0, "作った", ir=arr_ir(), impl=ARR_NULL_ELEMENT_IMPL,
         post=stage_red(2, "tags が ['x', 'y', None]")),
    Case("配列: nullable の入れ子のオブジェクトは null を返せる", 0, "作った", ir=arr_ir(arr_nullable_page), impl=ARR_NULL_PAGE_IMPL, post=expect_green),
    Case("配列: nullable の入れ子のオブジェクトでも、期待が object なら null は落ちる", 0, "作った",
         ir=arr_ir(lambda ir: arr_out(ir, "page").update(nullable=True)), impl=ARR_NULL_PAGE_IMPL, post=stage_red(1, "page が None")),
    Case("配列: nullable でない入れ子のオブジェクトの null は落ちる", 0, "作った", ir=arr_ir(), impl=ARR_NULL_PAGE_IMPL, post=stage_red(1, "page が None")),
    Case("配列: 順を問う配列の要素には $any を書ける", 0, "作った",
         ir=arr_ir(lambda ir: (arr_out(ir, "tags").pop("unordered"), stage_case(ir, "F-011-C1")["expected"].update(tags=[{"$any": "string"}, "y"]))),
         impl=ARR_SORTED_TAGS_IMPL, post=expect_green),
    Case("配列: 順を問う配列の要素の $any の型が項目の型と違う", 1, "F-011-C1.expected.tags[0].$any: 項目の型 string と違う（integer）",
         ir=arr_ir(lambda ir: (arr_out(ir, "tags").pop("unordered"), stage_case(ir, "F-011-C1")["expected"].update(tags=[{"$any": "integer"}, "y"])))),
    # 書けない形（生成が止まる）
    Case("配列: items が無い", 1, "F-011.operation.output.notes: `items` が無い", ir=arr_ir(lambda ir: arr_out(ir, "notes").pop("items"))),
    Case("配列: properties が無い", 1, "F-011.operation.output.page: `properties` が無い", ir=arr_ir(lambda ir: arr_out(ir, "page").pop("properties"))),
    Case("配列: properties が空", 1, "F-011.operation.output.page.properties: 項目が 1 つも無い", ir=arr_ir(lambda ir: arr_out(ir, "page")["properties"].clear())),
    Case("配列: 配列に enum は書けない", 1, "F-011.operation.output.tags: 決まりに無いキー `enum`", ir=arr_ir(lambda ir: arr_out(ir, "tags").update(enum=["a"]))),
    Case("配列: オブジェクトに enum は書けない", 1, "F-011.operation.output.page: 決まりに無いキー `enum`", ir=arr_ir(lambda ir: arr_out(ir, "page").update(enum=["a"]))),
    Case("配列: 文字列に items は書けない", 1, "F-011.operation.output.page.properties.stamp: 決まりに無いキー `items`",
         ir=arr_ir(lambda ir: arr_out(ir, "page")["properties"]["stamp"].update(items={"type": "string"}))),
    Case("配列: unordered は true だけ", 1, "F-011.operation.output.tags: `unordered` は true だけを書く", ir=arr_ir(lambda ir: arr_out(ir, "tags").update(unordered=False))),
    Case("配列: unordered はオブジェクトに書けない", 1, "F-011.operation.output.page: 決まりに無いキー `unordered`",
         ir=arr_ir(lambda ir: arr_out(ir, "page").update(unordered=True))),
    Case("配列: unordered は文字列に書けない", 1, "F-011.operation.output.page.properties.stamp: 決まりに無いキー `unordered`",
         ir=arr_ir(lambda ir: arr_out(ir, "page")["properties"]["stamp"].update(unordered=True))),
    Case("配列: 入れ子の型が決まりに無い", 1, "F-011.operation.output.tags.items: 型 `date` は決まりに無い",
         ir=arr_ir(lambda ir: arr_out(ir, "tags")["items"].update(type="date"))),
    Case("配列: 入れ子の項目名の形", 1, "F-011.operation.output.page.properties.Bad: 項目名の形に反する",
         ir=arr_ir(lambda ir: arr_out(ir, "page")["properties"].update({"Bad": {"type": "string"}}))),
    Case("配列: 入れ子の項目の nullable は true だけ", 1, "F-011.operation.output.tags.items: `nullable` は true だけを書く",
         ir=arr_ir(lambda ir: arr_out(ir, "tags")["items"].update(nullable=False))),
    Case("配列: 入れ子の enum の値の型", 1, "F-011.operation.input.kinds.items: enum の値が型 string でない",
         ir=arr_ir(lambda ir: arr_op(ir)["input"]["kinds"]["items"].update(enum=[1]))),
    Case("配列: 配列はパスの変数にできない", 1, "パスの変数 {kinds} は配列・オブジェクトにできない", ir=arr_ir(lambda ir: arr_op(ir).update(path="/notes/{kinds}"))),
    Case("配列: 期待の要素の値が enum に無い", 1, "F-011-C1.expected.notes[0].kind: enum に無い値",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["expected"]["notes"][0].update(kind="x"))),
    Case("配列: 期待の配列が配列でない", 1, "F-011-C1.expected.tags: 型 array でない", ir=arr_ir(lambda ir: arr_expected(ir, "F-011-C1", tags="x"))),
    Case("配列: 期待の要素の型が違う", 1, "F-011-C1.expected.tags[1]: 型 string でない", ir=arr_ir(lambda ir: arr_expected(ir, "F-011-C1", tags=["x", 1]))),
    Case("配列: 期待のオブジェクトに項目が足りない", 1, "F-011-C1.expected.page: 項目 `total` が無い",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["expected"]["page"].pop("total"))),
    Case("配列: 期待のオブジェクトに余る項目がある", 1, "F-011-C1.expected.notes[1]: 決まりに無い項目 `size`",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["expected"]["notes"][1].update(size=1))),
    Case("配列: 期待のオブジェクトがオブジェクトでない", 1, "F-011-C1.expected.page: 型 object でない", ir=arr_ir(lambda ir: arr_expected(ir, "F-011-C1", page=5))),
    Case("配列: 入力の配列の要素が enum に無い", 1, "F-011-C1.input.kinds[0]: enum に無い値",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["input"].update(kinds=["x"]))),
    Case("配列: 入力に $any は書けない（配列の中でも）", 1, "F-011-C1.input.kinds[0]: 型 string でない",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["input"].update(kinds=[{"$any": "string"}]))),
    Case("配列: 順を問わない配列の要素の中には $any を書けない", 1, "F-011-C1.expected.tags[0]: 順を問わない配列（`unordered`）の要素の中には `$any`・`$ref` を書けない",
         ir=arr_ir(lambda ir: arr_expected(ir, "F-011-C1", tags=[{"$any": "string"}, "y"]))),
    Case("配列: 順を問わない配列の要素の中の入れ子にも $any は書けない", 1, "順を問わない配列（`unordered`）の要素の中には",
         ir=arr_ir(lambda ir: (arr_out(ir, "tags").update(items={"type": "object", "properties": {"name": {"type": "string"}}}),
                               arr_expected(ir, "F-011-C1", tags=[{"name": {"$any": "string"}}])))),
    Case("配列: 入れ子の $any の型が項目の型と違う", 1, "F-011-C1.expected.page.stamp.$any: 項目の型 string と違う（integer）",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["expected"]["page"].update(stamp={"$any": "integer"}))),
    Case("配列: 文字列の項目に $any の array は書けない", 1, "F-011-C1.expected.page.stamp.$any: 項目の型 string と違う（array）",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C1")["expected"]["page"].update(stamp={"$any": "array"}))),
    Case("配列: $ref が指す項目と形が違う", 1, "F-011-C2.after[0].expected.notes.$ref: 指す項目 first.tags の形（中の型）が、項目の形と違う",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C2")["after"][0]["expected"].update(notes={"$ref": "first.tags"}))),
    Case("配列: $ref が指す項目と型が違う", 1, "F-011-C2.after[0].expected.page.$ref: 指す項目 first.notes の型 array が、項目の型 object と違う",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C2")["after"][0]["expected"].update(page={"$ref": "first.notes"}))),
    Case("配列: 配列の項目の $ref も束ねていない名前は止まる", 1, "F-011-C2.after[0].expected.notes.$ref: `nope` は、この呼び出しより前に",
         ir=arr_ir(lambda ir: stage_case(ir, "F-011-C2")["after"][0]["expected"].update(notes={"$ref": "nope.notes"}))),
    Case("配列: 前提・後の状態だけのケース（動的を書かない）も中まで比べる", 0, "作った", ir=arr_ir(arr_no_stamp), impl=ARR_NOSTAMP_IMPL, post=expect_green),
    Case("配列: 前提・後の状態だけのケースは、順を問わない配列の並びが違う実装でも緑", 0, "作った", ir=arr_ir(arr_no_stamp), impl=ARR_NOSTAMP_REVERSED_TAGS_IMPL,
         post=expect_green),
    Case("配列: 前提・後の状態だけのケースは、順を問う配列の並びが違う実装で失敗", 0, "作った", ir=arr_ir(arr_no_stamp), impl=ARR_NOSTAMP_REVERSED_NOTES_IMPL,
         post=stage_red(2, "notes が [{'title': 'c', 'kind': 'memo'}")),
    Case("配列: 順を問わない配列は同じ数でも別の要素なら失敗", 0, "作った", ir=arr_ir(), impl=ARR_WRONG_TAG_IMPL, post=stage_red(2, "tags が ['x', 'q']")),
    Case("配列: 出力に余る項目がある実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_EXTRA_TOP_IMPL, post=stage_red(2, "を返した（期待の項目は")),
    Case("配列: 動的を 1 つも書かない機能も中まで比べる（並びの違う順を問わない配列で緑）", 0, "作った", ir=arr_ir(arr_plain), impl=ARR_NOSTAMP_REVERSED_TAGS_IMPL,
         post=expect_green),
    Case("配列: 順を問う配列の要素が足りない実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_SHORT_NOTES_IMPL, post=stage_red(1, "notes が [{'title': 'a', 'kind': 'task'}, {'title': 'b'")),
    Case("配列: 順を問う配列の要素が余る実装で失敗", 0, "作った", ir=arr_ir(), impl=ARR_LONG_NOTES_IMPL, post=stage_red(2, "'title': 'z'")),
    Case("配列: 順を問わない配列は同じ要素を二度数えない", 0, "作った", ir=arr_ir(arr_multiset), impl=ARR_WRONG_MULTISET_IMPL, post=stage_red(1, "tags が ['x', 'y', 'y']")),
    Case("配列: $any の array は null の要素も形に合う（要素が nullable）", 0, "作った", ir=arr_ir(arr_nullable_any), impl=ARR_NULL_ELEMENT_IMPL, post=expect_green),
    Case("配列: $any の array は null の要素が nullable でなければ落ちる", 0, "作った",
         ir=arr_ir(lambda ir: [stage_case(ir, cid)["expected"].update(tags={"$any": "array"}) for cid in ("F-011-C1", "F-011-C2")]), impl=ARR_NULL_ELEMENT_IMPL, post=stage_red(2, "tags が ['x', 'y', None]")),
    Case("配列: 順を問わない配列の中の順を問う配列の要素にも $any は書けない", 1, "F-011-C1.expected.tags[0][0]: 順を問わない配列（`unordered`）の要素の中には",
         ir=arr_ir(arr_nested_unordered)),
    Case("配列: $ref が指す項目と、中の項目の型が違う形", 1, "F-011-C2.after[0].expected.mini.$ref: 指す項目 first.page の形（中の型）が、項目の形と違う",
         ir=arr_ir(arr_mini)),
    Case("配列: 後の状態で配列を返す入口を呼ぶ機能（自分の出力は配列を持たない）も中まで比べる", 0, "作った",
         ir=arr_ir(arr_called_by_discount), impl=ARR_IMPL, post=expect_green),
    Case("配列: v2 で配列の要素に nullable を足したら変更", 0, "作った", ir=arr_ir(),
         extra=arr_v2_feature(lambda f: f["operation"]["output"]["tags"]["items"].update(nullable=True)), post=trace_v2_of("F-011", "F-011-C1", "変更")),
    Case("配列: v2 で配列の項目の中の型を広げたら変更", 0, "作った", ir=arr_ir(),
         extra=arr_v2_feature(lambda f: f["operation"]["output"]["page"]["properties"]["total"].update(type="number")), post=trace_v2_of("F-011", "F-011-C1", "変更")),
    Case("配列: v2 で順を問う印を外したら変更", 0, "作った", ir=arr_ir(),
         extra=arr_v2_feature(lambda f: f["operation"]["output"]["tags"].pop("unordered")), post=trace_v2_of("F-011", "F-011-C1", "変更")),
    Case("配列: v2 で期待の要素を変えたら変更", 0, "作った", ir=arr_ir(),
         extra=arr_v2_feature(lambda f: f["cases"][0]["expected"]["notes"][0].update(title="z")), post=trace_v2_of("F-011", "F-011-C1", "変更")),
    Case("配列: v2 でキーの順だけ変えても Red テストは同じ", 0, "作った", ir=arr_ir(), generate_first=True, pre=plant_arr_reordered_v2, post=arr_v2_kept),
    # #851: 作らないもの
    Case("作らないもの: 範囲の外の行と次の版の候補を写す", 0, "作った", ir=OUT_OF_SCOPE_IR, spec=SCOPE_SPEC, post=not_built_copied),
    Case("作らないもの: 節に無い行", 1, "F-001.out_of_scope: 範囲の文書の「範囲の外」の節に、この行が原文のまま無い",
         ir=out_of_scope([SCOPE_ROWS[0], "| ディスクがいっぱい | 失敗を見せない | 既定の線 |"]), spec=SCOPE_SPEC,
         pre=plant_old_issues, post=nothing_written),
    Case("作らないもの: 節の外の行", 1, "この行が原文のまま無い（表の見出し・区切りの行は挙げない）: '| 付録の行 | 原則 | 根拠 |'",
         ir=out_of_scope(["| 付録の行 | 原則 | 根拠 |"]), spec=SCOPE_SPEC),
    Case("作らないもの: 表の見出しの行を挙げる", 1, "この行が原文のまま無い（表の見出し・区切りの行は挙げない）: '| 場面 | 原則 | 根拠 |'",
         ir=out_of_scope(["| 場面 | 原則 | 根拠 |"]), spec=SCOPE_SPEC),
    Case("作らないもの: 表の区切りの行を挙げる", 1, "この行が原文のまま無い（表の見出し・区切りの行は挙げない）: '| --- | --- | --- |'",
         ir=out_of_scope(["| --- | --- | --- |"]), spec=SCOPE_SPEC),
    # 先頭の | の無い表も表と読む——見出しの 2 行は挙げられず、行には見出しの 2 行が付く（#851 の /code-review 1 パス目）
    Case("作らないもの: 先頭の | の無い表", 0, "作った", ir=out_of_scope(["外貨 | 円だけ"]),
         spec={"order.md": SPEC, "scope.md": PIPELESS_SCOPE_MD}, post=pipeless_copied),
    # 単独の `---`（水平線）は表の区切りではない——前の `|` を含む行を表の見出しと読まない（#851 の /code-review 2 パス目）
    Case("作らないもの: 水平線の前の | を含む行", 0, "作った", ir=out_of_scope(["- 外貨（円|ドル）は受けない"]),
         spec={"order.md": SPEC, "scope.md": "# 範囲\n\n## 範囲の外\n\n- 外貨（円|ドル）は受けない\n---\n- 別の行\n"}),
    Case("作らないもの: 先頭の | の無い表の見出しを挙げる", 1, "この行が原文のまま無い（表の見出し・区切りの行は挙げない）: '場面 | 原則'",
         ir=out_of_scope(["場面 | 原則"]), spec={"order.md": SPEC, "scope.md": PIPELESS_SCOPE_MD}),
    Case("作らないもの: 見出しの行を挙げる", 1, "この行が原文のまま無い（表の見出し・区切りの行は挙げない）: '### 補足'",
         ir=out_of_scope(["### 補足"]), spec=SCOPE_SPEC),
    Case("作らないもの: 範囲の文書が無い", 1, "F-001.out_of_scope: 範囲の文書 build/merged/spec/scope.md が無い",
         ir=out_of_scope([SCOPE_ROWS[0]])),
    Case("作らないもの: 範囲の外の節が無い", 1, "見出しに「範囲の外」を含む節が無い", ir=out_of_scope([SCOPE_ROWS[0]]),
         spec={"order.md": SPEC, "scope.md": "# 範囲\n\n## 線\n\n既定の線\n"}),
    Case("作らないもの: 空の配列", 1, "F-001.out_of_scope: 範囲の外の行の原文の 1 つ以上の配列でない", ir=out_of_scope([]),
         spec=SCOPE_SPEC),
    Case("作らないもの: 配列でない", 1, "F-001.out_of_scope: 範囲の外の行の原文の 1 つ以上の配列でない",
         ir=out_of_scope(SCOPE_ROWS[0]), spec=SCOPE_SPEC),
    Case("作らないもの: 重複", 1, "F-001.out_of_scope: 重複している", ir=out_of_scope([SCOPE_ROWS[0], SCOPE_ROWS[0]]),
         spec=SCOPE_SPEC),
    Case("作らないもの: 複数行", 1, "F-001.out_of_scope: 前後に空白の無い 1 行の文字列でない行がある",
         ir=out_of_scope([SCOPE_ROWS[0] + "\n" + SCOPE_ROWS[2]]), spec=SCOPE_SPEC),
    Case("作らないもの: 前後に空白", 1, "F-001.out_of_scope: 前後に空白の無い 1 行の文字列でない行がある",
         ir=out_of_scope([" " + SCOPE_ROWS[0]]), spec=SCOPE_SPEC),
    # #951: 参考資料。requirements/ の図・モックを指し、本文に節と写しのパス、契約に写しと目録
    Case("参考資料: requirements の図を写す", 0, "作った", ir=REFS_IR, extra=REF_FILES, post=refs_copied),
    Case("参考資料: 無いファイル", 1, "F-001.refs: requirements/flows/無い.svg が無い", ir=refs(["requirements/flows/無い.svg"]),
         extra=REF_FILES, pre=plant_old_issues, post=nothing_written),
    Case("参考資料: 無いファイルの --check", 1, "F-001.refs: requirements/flows/無い.svg が無い", args=("--check",),
         ir=refs(["requirements/flows/無い.svg"]), extra=REF_FILES),
    Case("参考資料: requirements の外", 1, "F-001.refs: spec/order.md は requirements/ の中に無い", ir=refs(["spec/order.md"]),
         extra=REF_FILES),
    Case("参考資料: 上へ出る", 1, "F-001.refs: requirements/../spec/order.md は `.` で始まる場所にある",
         ir=refs(["requirements/../spec/order.md"]), extra=REF_FILES),
    Case("参考資料: 大文字小文字だけ違う綴り", 1, "F-001.refs: requirements/flows/受注.SVG が無い",
         ir=refs(["requirements/flows/受注.SVG"]), extra=REF_FILES),
    # 本文のコードスパンと目録の行に書けない名前は断る——通すと、外した後に写しが目録から読み戻せずに残る（#951 の 1 パス目）
    Case("参考資料: バッククォート", 1, "F-001.refs: 'requirements/a`b.svg' はバッククォートか \\ か行の区切り",
         ir=refs(["requirements/a`b.svg"]), extra={**REF_FILES, str(V1 / "requirements" / "a`b.svg"): "<svg/>\n"}),
    Case("参考資料: バックスラッシュ", 1, "はバッククォートか \\ か行の区切り",
         ir=refs(["requirements/a\\b.svg"]), extra=REF_FILES),
    # 行の区切り（U+2028）は Cc ではないので 1 行に見えるが、目録を行に分けると割れて読み戻せない（#951 の 2 パス目）
    Case("参考資料: 行の区切りを含む名前", 1, "はバッククォートか \\ か行の区切り",
         ir=refs(["requirements/a\u2028b.svg"]), extra={**REF_FILES, str(V1 / "requirements" / "a\u2028b.svg"): "<svg/>\n"}),
    Case("参考資料: 目録のシンボリックリンクを辿らない", 0, "作った", ir=REFS_IR, extra=REF_FILES, generate_first=True,
         pre=plant_symlink_index, post=escaping_index_ignored),
    Case("参考資料: 空の配列", 1, "F-001.refs: 参考資料のファイルの配列（1 つ以上）でない", ir=refs([]), extra=REF_FILES),
    Case("参考資料: 重複", 1, "F-001.refs: 同じファイルを 2 度指している", ir=refs([REF_FLOW, REF_FLOW]), extra=REF_FILES),
    Case("参考資料: 文字列でない", 1, "F-001.refs: 重ね合わせた全体の根からの相対パスでない（1）", ir=refs([1]), extra=REF_FILES),
    Case("参考資料: UTF-8 でないファイルもバイトのまま写す", 0, "作った", ir=refs(["requirements/mock.png"]),
         pre=plant_binary_ref, post=binary_ref_copied),
    Case("参考資料: refs を外すと写しを消す", 0, "作った", ir=REFS_IR, extra=REF_FILES, generate_first=True,
         pre=drop_refs, post=refs_removed),
    Case("参考資料: refs を外した --check", 1, "scaffold/refs/requirements/flows/受注.svg: 中間表現の refs に無い参考資料の写しが残っている",
         args=("--check",), ir=REFS_IR, extra=REF_FILES, generate_first=True, pre=drop_refs),
    Case("参考資料: 元を直した --check", 1, "scaffold/refs/requirements/flows/受注.svg: 今の入力から作るものと違う", args=("--check",),
         ir=REFS_IR, extra=REF_FILES, generate_first=True, pre=touch_ref_source),
    Case("参考資料: 目録に無いファイルは消さない", 0, "作った", ir=REFS_IR, extra=REF_FILES, generate_first=True,
         pre=plant_hand_ref, post=hand_ref_kept),
    Case("参考資料: 目録の .. を辿らない", 0, "作った", ir=REFS_IR, extra=REF_FILES, generate_first=True,
         pre=plant_escaping_index, post=escaping_index_ignored),
    Case("参考資料: 印の無い目録は読まない", 0, "作った", pre=plant_unmarked_index, post=unmarked_index_kept),
    Case("参考資料: v2 で refs を足す", 0, "作った",
         extra={**REF_FILES, **v2([{**copy.deepcopy(IR["features"][0]), "refs": [REF_FLOW]}])}, post=refs_added_in_v2),
    # #852: 性能の要求。行があれば性能テストと予算、無ければ「要求なし」（基準の試料の本文は body_traceable が見る）
    Case("性能の要求: 行があれば性能テストと予算", 0, "作った", ir=nfr(["N-001"]), extra=with_nfr(), post=budget_copied),
    Case("性能の要求: 性能テストが上限と比べる", 0, "作った", ir=nfr(["N-002"]), extra=with_nfr(), post=budget_compared),
    Case("性能の要求: nfr を外すと性能テストを消す", 0, "作った", ir=nfr(["N-001"]), extra=with_nfr(), generate_first=True,
         pre=drop_nfr, post=perf_removed),
    Case("性能の要求: nfr を外した --check", 1, "scaffold/perf/perf_f_001.py: 性能の要求（nfr）を指す機能に無い性能テストが残っている",
         args=("--check",), ir=nfr(["N-001"]), extra=with_nfr(), generate_first=True, pre=drop_nfr),
    Case("性能の要求: 性能テストを手で直した --check", 1, "perf_f_001.py: 今の入力から作るものと違う", args=("--check",),
         ir=nfr(["N-001"]), extra=with_nfr(), generate_first=True,
         pre=lambda repo: (repo / PERF_FILE).write_text((repo / PERF_FILE).read_text(encoding="utf-8").replace("300", "3000"),
                                                        encoding="utf-8")),
    Case("性能の要求: v2 で nfr を足す", 0, "作った", extra={**with_nfr(), **v2([{**copy.deepcopy(IR["features"][0]), "nfr": ["N-001"]}])},
         post=nfr_added_in_v2),
    Case("性能の要求: 表が無い", 1, "F-001.nfr: 性能の要求の表 build/merged/shared/nfr.csv が無い", ir=nfr(["N-001"]),
         pre=plant_old_issues, post=nothing_written),
    Case("性能の要求: 行が無い", 1, "F-001.nfr: 性能の要求の表 build/merged/shared/nfr.csv に N-009 の行が無い",
         ir=nfr(["N-009"]), extra=with_nfr()),
    Case("性能の要求: 同じ No が 2 行", 1, "に N-001 の行が 2 行ある", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV + NFR_ROWS[0] + "\n")),
    Case("性能の要求: 見出しが違う", 1, "の見出しの行が No,対象,指標,上限,単位,条件,根拠 でない", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace("根拠", "理由", 1))),
    Case("性能の要求: 性能でない行を指す", 1, "F-001.nfr: N-003: 指標が p50・p95・p99・最大 のどれでもない: '稼働率'",
         ir=nfr(["N-003"]), extra=with_nfr()),
    Case("性能の要求: 上限が 0", 1, "F-001.nfr: N-001: 上限が正の数の形でない（整数部は先頭に 0 を付けない 9 桁まで・小数部は 6 桁まで）: '0'", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace(",p95,300,", ",p95,0,", 1))),
    Case("性能の要求: 上限の先頭に 0", 1, "F-001.nfr: N-001: 上限が正の数の形でない（整数部は先頭に 0 を付けない 9 桁まで・小数部は 6 桁まで）: '0300'", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace(",p95,300,", ",p95,0300,", 1))),
    Case("性能の要求: 上限の桁が多い", 1, "上限が正の数の形でない（整数部は先頭に 0 を付けない 9 桁まで・小数部は 6 桁まで）: '1234567890'",
         ir=nfr(["N-001"]), extra=with_nfr(NFR_CSV.replace(",p95,300,", ",p95,1234567890,", 1))),
    Case("性能の要求: 表の名前の綴りが違う", 1, "F-001.nfr: 性能の要求の表 build/merged/shared/nfr.csv が無い", ir=nfr(["N-001"]),
         extra={str(V1 / "shared" / "NFR.csv"): NFR_CSV}),
    Case("性能の要求: 上限が数でない", 1, "F-001.nfr: N-001: 上限が正の数の形でない（整数部は先頭に 0 を付けない 9 桁まで・小数部は 6 桁まで）: '300ms'", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace(",p95,300,", ",p95,300ms,", 1))),
    Case("性能の要求: 単位が ms でない", 1, "F-001.nfr: N-001: 単位が ms でない: '秒'", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace(",300,ms,", ",300,秒,", 1))),
    Case("性能の要求: 根拠が空", 1, "F-001.nfr: N-001: 根拠 が空か、1 行でない", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace(",2025 年末のピークが 42 req/s", ",", 1))),
    Case("性能の要求: 条件が空", 1, "F-001.nfr: N-001: 条件 が空か、1 行でない", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace(",ピーク 50 req/s,", ",,", 1))),
    Case("性能の要求: 列が多い", 1, "F-001.nfr: N-001: 列の数が見出しと違う（8 列）", ir=nfr(["N-001"]),
         extra=with_nfr(NFR_CSV.replace("42 req/s", "42 req/s,余り", 1))),
    Case("性能の要求: 空の配列", 1, "F-001.nfr: 性能の要求の行の No の 1 つ以上の配列でない", ir=nfr([]), extra=with_nfr()),
    Case("性能の要求: 配列でない", 1, "F-001.nfr: 性能の要求の行の No の 1 つ以上の配列でない", ir=nfr("N-001"), extra=with_nfr()),
    Case("性能の要求: No の形", 1, "F-001.nfr: No の形に反する（N- に 3 桁以上の数字）: 'N-1'", ir=nfr(["N-1"]), extra=with_nfr()),
    Case("性能の要求: 重複", 1, "F-001.nfr: 重複している", ir=nfr(["N-001", "N-001"]), extra=with_nfr()),
    # ---- システム設計書の成果物（#957）
    Case("機能一覧: 一致すれば作る", 0, "作った", extra={FEATURES_FILE: FEATURES_LIST}, post=files_written),
    Case("機能一覧: 入口が一覧に無い", 1, "F-002: 入口の機能が機能一覧（build/merged/requirements/features.csv）に無い",
         extra={FEATURES_FILE: FEATURES_HEAD + "F-001,割引額を計算する,API,\n"}, pre=plant_old_issues, post=nothing_written),
    Case("機能一覧: 一覧の機能が中間表現に無い", 1, "F-009: 機能一覧（build/merged/requirements/features.csv）の機能が中間表現に無い",
         extra={FEATURES_FILE: FEATURES_LIST + "F-009,在庫を引き当てる,API,\n"}),
    Case("機能一覧: 呼ばれる機能は一覧に無くてよい", 0, "作った", ir=CALLED,
         extra={FEATURES_FILE: FEATURES_HEAD + "F-002,注文を取り消せるか,API,\n"}),
    Case("機能一覧: v2 で置き換えた一覧で照らす", 1, "F-002: 入口の機能が機能一覧",
         extra={FEATURES_FILE: FEATURES_LIST, str(V2 / "requirements" / "features.csv"): FEATURES_HEAD + "F-001,割引額を計算する,API,\n",
                **v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])}),
    # #972: v2 で機能を消すとき、removed.csv だけでは一覧の行が残って止まる（tree.md の旧い案内の形）。一覧を置き直して行を外せば作る
    Case("機能一覧: removed.csv で消しても一覧の行は残る", 1,
         "F-002: 機能一覧（build/merged/requirements/features.csv）の機能が中間表現に無い",
         extra={FEATURES_FILE: FEATURES_LIST, **v2([], removed="機能,F-002,取り消しはやめる\n")}, post=nothing_written),
    Case("機能一覧: v2 で一覧を置き直して行を外せば作る", 0, "作った",
         extra={FEATURES_FILE: FEATURES_LIST, str(V2 / "requirements" / "features.csv"): FEATURES_HEAD + "F-001,割引額を計算する,API,\n",
                **v2([], removed="機能,F-002,取り消しはやめる\n")}, post=v2_removed, absent="機能一覧（"),
    Case("機能一覧: 表が無ければ照らさない", 0, "作った", absent="機能一覧"),
    Case("機能一覧: 必須度が Won't の機能は中間表現に要らない（#1163）", 0, "作った",
         extra={FEATURES_FILE: FEATURES_PRIORITY + "F-009,在庫を引き当てる,API,,Won't\n"}, post=files_written, absent="機能一覧（"),
    Case("機能一覧: 必須度が Won't の機能が中間表現に在れば止める（#1163）", 1,
         "F-002: 機能一覧（build/merged/requirements/features.csv）で必須度が Won't（作らない）の機能が中間表現に在る",
         extra={FEATURES_FILE: FEATURES_PRIORITY.replace(",Should\n", ",Won't\n")}, pre=plant_old_issues, post=nothing_written),
    Case("機能一覧: 必須度が Won't でない機能は中間表現に要る（#1163）", 1,
         "F-009: 機能一覧（build/merged/requirements/features.csv）の機能が中間表現に無い",
         extra={FEATURES_FILE: FEATURES_PRIORITY + "F-009,在庫を引き当てる,API,,Could\n"}, post=nothing_written),
    Case("機能一覧: 必須度が未定なら止める（#1163）", 1, "build/merged/requirements/features.csv:3: 必須度 に未決定の印（未定）",
         extra={FEATURES_FILE: FEATURES_PRIORITY.replace(",Should\n", ",未定（Q-001）\n")}, post=nothing_written),
    Case("成果物の表: 未決定の欄で止める", 1, "build/merged/requirements/jobs.csv:2: 周期 に未決定の印（未定）",
         extra={JOBS_FILE: JOBS_UNDECIDED}, pre=plant_old_issues, post=nothing_written),
    Case("成果物の表: 必須の欄が空で止める", 1, "build/merged/requirements/jobs.csv:2: 周期 が空",
         extra={JOBS_FILE: JOBS_HEAD + "J-001,売上の締め,毎日 23 時,,翌朝に担当者へ通知する\n"}, post=nothing_written),
    Case("成果物の表: 形式の違反で止める", 1, "id が J- に 3 桁以上の数字の形でない",
         extra={JOBS_FILE: JOBS_HEAD + "J-1,売上の締め,毎日 23 時,毎日,翌朝に担当者へ通知する\n"}, post=nothing_written),
    Case("成果物の表: 決まった表なら作る", 0, "作った", extra={JOBS_FILE: JOBS_DECIDED, FEATURES_FILE: FEATURES_LIST},
         absent=DESIGN_GATE),
    Case("関係者の表: 通っても回答者の照合を出す（#1161）", 0, "Q-001 の回答者 業務部 が関係者の表（shared/stakeholders.csv）の名前に無い",
         extra={STAKEHOLDERS_FILE: STAKEHOLDERS_OTHER}),
    Case("用語集: 通っても使わない言い方を出す（#1164）", 0, "requirements/glossary-probe.md:1: 使わない言い方 「値引き」（用語集の用語: 割引）",
         extra={GLOSSARY_FILE: GLOSSARY_TABLE, GLOSSARY_PROBE: "値引きの上限\n"}),
    Case("関係者の表: 表にある回答者なら照合を出さない（#1161）", 0, "作った",
         extra={STAKEHOLDERS_FILE: STAKEHOLDERS_LISTED}, absent="回答者の照合"),
    Case("目的の表: 目的を指さない機能があれば止める（#1154）", 1,
         "build/merged/requirements/purposes.csv: 機能一覧の F-002 が、どの指標の 機能 にも無い（目的を指さない機能",
         extra={FEATURES_FILE: FEATURES_LIST, PURPOSES_FILE: PURPOSES_PARTIAL}, post=nothing_written),
    Case("目的の表: 機能一覧の機能をどれも指していれば作る（#1154）", 0, "作った",
         extra={FEATURES_FILE: FEATURES_LIST, PURPOSES_FILE: PURPOSES_FULL}, absent=DESIGN_GATE),
    Case("CRUD 表: 作る機能の無いエンティティがあれば止める（#1162）", 1,
         "build/merged/requirements/crud.csv: エンティティ 注文 を作る（C）機能が無い",
         extra={FEATURES_FILE: FEATURES_LIST, ENTITIES_FILE: ENTITIES_TABLE, CRUD_FILE: CRUD_GAP}, post=nothing_written),
    Case("CRUD 表: 抜けが無ければ作る（#1162）", 0, "作った",
         extra={FEATURES_FILE: FEATURES_LIST, ENTITIES_FILE: ENTITIES_TABLE, CRUD_FILE: CRUD_FULL}, absent=DESIGN_GATE),
    Case("運用要件: 可用性を受ける障害対応の行が無ければ止める（#1159）", 1,
         "build/merged/requirements/operations.csv: 可用性の水準 N-101（shared/nfr.csv）を 水準 で指す 障害対応 の行が無い",
         extra={NFR_FILE: OPERATIONS_NFR, OPERATIONS_FILE: OPERATIONS_GAP}, post=nothing_written),
    Case("運用要件: 可用性を受ける障害対応の行があれば作る（#1159）", 0, "作った",
         extra={NFR_FILE: OPERATIONS_NFR, OPERATIONS_FILE: OPERATIONS_FULL}, absent=DESIGN_GATE),
    Case("移行の表: 行の無い種類があれば止める（#1158）", 1,
         "build/merged/requirements/migration.csv: 種類 切替 の行が無い",
         extra={MIGRATION_FILE: MIGRATION_GAP}, post=nothing_written),
    Case("移行の表: 種類がそろえば作る（#1158）", 0, "作った",
         extra={MIGRATION_FILE: MIGRATION_FULL}, absent=DESIGN_GATE),
    Case("テスト要件の表: 受入の人の行が無ければ止める（#1160）", 1,
         "build/merged/requirements/acceptance.csv: 段 受入 で 確かめ方 人 の行が無い",
         extra={ACCEPTANCE_FILE: ACCEPTANCE_GAP}, post=nothing_written),
    Case("テスト要件の表: 受入の人の行があれば作る（#1160）", 0, "作った",
         extra={ACCEPTANCE_FILE: ACCEPTANCE_FULL}, absent=DESIGN_GATE),
    Case("成果物の表: --check も止める", 1, DESIGN_GATE, args=("--check",), generate_first=True, pre=plant_undecided_jobs),
    Case("成果物の表: --dry-run も止める", 1, DESIGN_GATE, args=("--dry-run",), pre=plant_undecided_jobs),
    Case("画面の表: screen-spec が見つからなければ 2 で止める（#1097）", 2, "画面の表があるのに screen-spec が見つからない",
         extra={SCREEN_TABLE: "画面ID,画面名\nS-001,受注一覧\n"}, pre=plant_old_issues, post=nothing_written),
    Case("画面の表: --dry-run も止める", 2, SCREEN_GATE, args=("--dry-run",), extra={SCREEN_TABLE: "画面ID,画面名\nS-001,受注一覧\n"}),
    Case("画面の表: 未定が残れば 1 で止める（screen-spec が無くても）", 1, "requirements/screens/data/screens.csv:2: 未決定の印 未定",
         extra={SCREEN_TABLE: "画面ID,画面名\nS-001,未定\n"}, post=nothing_written),
    Case("画面の表: --upto で前の版を確かめるときは当てない", 0, "", args=("--dry-run", "--upto", "1"),
         extra={SCREEN_TABLE: "画面ID,画面名\nS-001,受注一覧\n", **v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])},
         absent=SCREEN_GATE),
    Case("成果物の表: 非機能要求の種類の行が未決定で止める", 1, "build/merged/shared/nfr.csv:5: 上限 に未決定の印（未定）",
         extra=with_nfr(NFR_CSV + "N-004,注文の受付,可用性,未定,%,月の稼働で,契約\n")),
    Case("成果物の表: 読めない非機能要求の表では止めない", 0, "作った", extra=with_nfr("")),
    Case("成果物の表: --upto で前の版を確かめるときは当てない", 0, "", args=("--dry-run", "--upto", "1"),
         extra={JOBS_FILE: JOBS_UNDECIDED, **v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])},
         absent=DESIGN_GATE),
    Case("成果物の表: --upto に作業中の版を渡しても当てる", 1, DESIGN_GATE, args=("--dry-run", "--upto", "1"),
         extra={JOBS_FILE: JOBS_UNDECIDED}),
    Case("成果物の表: --upto で前の版を確かめるときは機能一覧も照らさない", 0, "", args=("--dry-run", "--upto", "1"),
         extra={FEATURES_FILE: FEATURES_HEAD + "F-001,割引額を計算する,API,\n",
                str(V2 / "requirements" / "features.csv"): FEATURES_LIST,
                **v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])},
         absent="機能一覧（"),
    Case("成果物の表: 読めない非機能要求があっても未決定の案内を出す", 1, "推測で埋めずに Q&A 表に起票する",
         extra={**with_nfr(""), JOBS_FILE: JOBS_UNDECIDED}, absent="判定していない"),
    Case("成果物の表: --upto の無い v2 は当てる", 1, DESIGN_GATE, args=("--dry-run",),
         extra={JOBS_FILE: JOBS_UNDECIDED, **v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])}),
    # ---- 基盤要件（#950）
    Case("基盤要件: 決まっていれば作り、決まった基盤要件を名指しする", 0, INFRA_SETTLED, qa=INFRA_QA, extra={INFRA_FILE: INFRA_DECIDED},
         post=python_unmarked, absent=INFRA_MISSING),
    Case("基盤要件: --dry-run も決まった基盤要件を名指しする", 0, INFRA_SETTLED, args=("--dry-run",), qa=INFRA_QA,
         extra={INFRA_FILE: INFRA_DECIDED}),
    # #2015: 表が無ければ Python を仮定せずに止める（前は警告して Python で作った）
    Case("基盤要件: 表が無ければ Python を仮定せずに止める", 1, INFRA_UNDECIDED_LANG, infra=False, pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: 表が無ければ基盤要件の質問の起票を案内する", 1, "/spec-loop:feasibility で推奨付きで起票し、/spec-loop:req-loop で回答を反映して表を作る",
         infra=False),
    Case("基盤要件: 表が無ければ --dry-run も止める", 1, INFRA_UNDECIDED_LANG, args=("--dry-run",), infra=False, post=nothing_written),
    Case("基盤要件: 表が無ければ --check も止める", 1, INFRA_UNDECIDED_LANG, args=("--check",), infra=False),
    Case("基盤要件: 表が無ければ --red-check も止める", 1, INFRA_UNDECIDED_LANG, args=("--red-check",), infra=False),
    Case("基盤要件: 表が無ければ --provisional でも止める", 1, INFRA_UNDECIDED_LANG, args=("--provisional",), infra=False),
    Case("基盤要件: 必ず置く項目が無ければ止める", 1, "必ず置く項目 'ホスティング環境' の行が無い", qa=INFRA_QA,
         extra={INFRA_FILE: INFRA_DECIDED.replace("ホスティング環境,AWS,既存の契約,月 5 万円,,Q-F-003,決定\n", "")},
         pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: 未決定の印で止める", 1, "build/merged/shared/infra.csv:2: 決定 に未決定の印（未定）", qa=INFRA_QA,
         extra={INFRA_FILE: INFRA_DECIDED.replace("Python 3.12", "未定")}, post=nothing_written),
    Case("基盤要件: 形式の違反で止める", 1, "状態 が 決定・暫定・未決定 のどれでもない: '確定'", qa=INFRA_QA,
         extra={INFRA_FILE: INFRA_DECIDED.replace(",Q-F-001,決定", ",Q-F-001,確定")}, post=nothing_written),
    Case("基盤要件: 読めない表は判定しない", 2, "build/merged/shared/infra.csv: 空のファイル", qa=INFRA_QA, extra={INFRA_FILE: ""},
         post=nothing_written),
    # #2015: 生成器の無い言語では止めず、言語に依らない生成物だけを作る（前は止めた）
    Case("基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る", 0, NO_GEN, extra={INFRA_FILE: INFRA_GO}, pre=plant_old_issues,
         post=neutral_written),
    Case("基盤要件: 生成器の無い言語の --dry-run は作らないと言って何も書かない", 0, NO_GEN, args=("--dry-run",), extra={INFRA_FILE: INFRA_GO},
         post=nothing_written),
    Case("基盤要件: 生成器の無い言語の --check は言語に依らない契約で新しいと言う", 0, "は新しい", args=("--check",), generate_first=True,
         extra={INFRA_FILE: INFRA_GO}),
    Case("基盤要件: Python で作った後に生成器の無い言語にすると --check は残った型を古いと言う", 1, "scaffold/types.py: 生成器の無い言語の正本に、前に作った型が残っている",
         args=("--check",), generate_first=True, pre=plant_go),
    Case("基盤要件: 生成器の無い言語の --check は残った Red テストを古いと言う", 1,
         "scaffold/tests/test_f_001.py: 生成器の無い言語の正本に、前に作った Red テストが残っている",
         args=("--check",), generate_first=True, extra={INFRA_FILE: INFRA_GO}, pre=plant_python_tests_left),
    Case("基盤要件: Python で作った後に生成器の無い言語で作ると、型と Red テストを消す", 0, NO_GEN, generate_first=True, pre=plant_go,
         post=neutral_written),
    Case("基盤要件: 生成器の無い言語の --red-check は判定しない", 2, "--red-check は Red テストを走らせる——基盤要件の言語 'Go' の生成器が無く",
         args=("--red-check",), generate_first=True, extra={INFRA_FILE: INFRA_GO}),
    Case("基盤要件: 生成器の無い言語の --foundation は受け付けない", 2, "--foundation の土台の本文は Red テストを前提にする",
         args=("--foundation",), extra={INFRA_FILE: INFRA_GO}, pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: 生成器の無い言語でも中間表現の検査は効く", 1, "JSON として読めない", raw="{,", extra={INFRA_FILE: INFRA_GO},
         pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: 生成器の無い言語でも仕様レビューの記録の関門は効く", 1, "最後の実行の行（回 3）が 抜けていない",
         record=PASSED_RECORD + "3,2026-11-03,抜けていない,満たさない,10,5,9,44,-,注文\n", extra={INFRA_FILE: INFRA_GO}, post=nothing_written),
    Case("基盤要件: 生成器の無い言語でも暫定の回答の関門は効く", 1, "Q-001: 状態が 暫定反映", qa=HEADER + QA_PROVISIONAL + QA_DONE2,
         extra={INFRA_FILE: INFRA_GO}, post=nothing_written),
    Case("基盤要件: 生成器の無い言語の v2 の変更と撤去の本文", 0, NO_GEN,
         extra={INFRA_FILE: INFRA_GO, **v2([V2_CHANGED], removed="機能,F-002,取り消しはやめる\n")}, post=neutral_v2),
    # #2015 の /code-review 1 パス目
    Case("基盤要件: 生成器の無い言語の --check は残った性能テストを生成器の無い言語のものと言う", 1,
         "scaffold/perf/perf_f_001.py: 生成器の無い言語の正本に、前に作った性能テストが残っている",
         args=("--check",), generate_first=True, extra={INFRA_FILE: INFRA_GO}, pre=plant_python_perf_left),
    Case("基盤要件: Python で作った後に生成器の無い言語で作ると、__pycache__ だけの tests/ も消す", 0, NO_GEN, generate_first=True,
         pre=plant_go_cached, post=neutral_written),
    Case("基盤要件: tests/ に利用者のファイルがあれば __pycache__ も tests/ も消さない", 0, NO_GEN, generate_first=True,
         pre=plant_go_cached_with_note, post=cache_kept_with_note),
    Case("基盤要件: 生成器の無い言語では v2 で impl_module だけ変えても変更にしない", 0, NO_GEN,
         extra={INFRA_FILE: INFRA_GO, **v2([], top={"impl_module": "app_impl"})}, post=neutral_unmoved),
    Case("基盤要件: 生成器の無い言語で v2 にケースを消すと受入基準の表から外したと言う", 0, NO_GEN,
         extra={INFRA_FILE: INFRA_GO, **v2([V2_CASES])}, post=neutral_v2_cases),
    # #2015 の /code-review 2 パス目
    Case("基盤要件: v2 で言語を Python から Go に変えると残る機能を全部変更にする", 0,
         "基盤要件の言語が v1 の 'Python 3.12' から 'Go' に変わった",
         extra={str(V2 / "shared" / "infra.csv"): INFRA_GO, **v2([])}, post=every_feature_modified),
    Case("基盤要件: v2 で言語を Go から Python に変えると残る機能を全部変更にする", 0,
         "基盤要件の言語が v1 の 'Go' から 'Python 3.12' に変わった",
         extra={INFRA_FILE: INFRA_GO, str(V2 / "shared" / "infra.csv"): INFRA_DECIDED, **v2([])}, post=every_feature_modified),
    Case("基盤要件: v2 で生成器の無い言語どうしを替えると残る機能を全部変更にする", 0,
         "基盤要件の言語が v1 の 'Go' から 'Rust 1.80' に変わった",
         extra={INFRA_FILE: INFRA_GO, str(V2 / "shared" / "infra.csv"): INFRA_GO.replace("Go", "Rust 1.80"), **v2([])},
         post=every_feature_modified),
    Case("基盤要件: v2 で生成器の無い言語の版だけを変えても変更にしない", 0, NO_GEN.replace("'Go'", "'Go 5.4'"),
         extra={INFRA_FILE: INFRA_GO, str(V2 / "shared" / "infra.csv"): INFRA_GO.replace("Go", "Go 5.4"), **v2([])},
         absent="基盤要件の言語が v1", post=neutral_unmoved),
    Case("基盤要件: 生成器の無い言語の内訳は Red テストと言わない", 0,
         "仕様のテストケース 4 件のうち、受入基準の表のケース 0 件・表の外の受入基準 2 件・外した 2 件・どちらにも無い 0 件",
         args=("--dry-run",), ir=accepting((), [ACC_ROWS[3], ACC_ROWS[2], ACC_FREE], excluded=("F1-1", "F1-2")), spec=ACC_FILES,
         extra={INFRA_FILE: INFRA_GO}),
    Case("基盤要件: 生成器の無い言語の環境の仮定の前置き", 0, NO_GEN, ir=edit(env_formal),
         extra={INFRA_FILE: INFRA_GO, **env_files(ENV_VALUE)}, post=neutral_env),
    Case("基盤要件: シンボリックリンクの __pycache__ もリンク先も消さない", 0, NO_GEN, generate_first=True,
         pre=plant_symlinked_cache, post=symlinked_cache_kept),
    Case("基盤要件: __pycache__ の中のシンボリックリンクがあれば消さない", 0, NO_GEN, generate_first=True,
         pre=plant_cache_with_link, post=cache_link_kept),
    Case("基盤要件: シンボリックリンクの tests/ は中身ごと残す", 0, NO_GEN, generate_first=True,
         pre=plant_tests_link, post=tests_link_kept),
    Case("基盤要件: 生成器の無い言語の Red テストにしない受入基準の前置き", 0, NO_GEN,
         ir=accepting((), [ACC_ROWS[3], ACC_ROWS[2], ACC_FREE], excluded=("F1-1", "F1-2")), spec=ACC_FILES,
         extra={INFRA_FILE: INFRA_GO}, post=neutral_acceptance),
    Case("基盤要件: 生成器の無い言語でまとめた本文", 0, NO_GEN, ir=THREE, args=("--bundle", "F-001,F-002"), extra={INFRA_FILE: INFRA_GO},
         post=neutral_bundle),
    # 暫定（4）は --provisional（仮回答のまま渡す。#875）なら止めず、暫定の行を根拠とそれを指す機能で名指しする（#1998）
    Case("基盤要件: --provisional なら暫定の行で止めずに作り、根拠を指す機能と名指しする", 0, INFRA_HELD_LINE,
         args=("--provisional",), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}, post=infra_held_marked,
         absent=INFRA_SETTLED),
    Case("基盤要件: --provisional --dry-run は暫定の項目を決まった行に入れない", 0, INFRA_SETTLED_REST,
         args=("--provisional", "--dry-run"), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}, absent="・DBMS="),
    Case("基盤要件: --provisional --dry-run も暫定の行を名指しする", 0, "基盤要件の暫定の行 1 件（build/merged/shared/infra.csv。--provisional で止めていない）",
         args=("--provisional", "--dry-run"), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}),
    Case("基盤要件: 旗が無ければ暫定の行で止める（陽性対照）", 1, "Q-F-002: 状態が 暫定反映（利用者の確認待ち）",
         ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}, pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: --provisional --check も暫定の行で止めない", 0, "新しい", args=("--provisional", "--check"), generate_first=True,
         ir=cite_infra("Q-F-002"), qa=INFRA_QA, extra={INFRA_FILE: INFRA_DECIDED}, pre=plant_infra_held),
    Case("基盤要件: 旗の無い --check は暫定の行で止める（陽性対照）", 1, "Q-F-002: 状態が 暫定反映", args=("--check",), generate_first=True,
         ir=cite_infra("Q-F-002"), qa=INFRA_QA, extra={INFRA_FILE: INFRA_DECIDED}, pre=plant_infra_held),
    Case("基盤要件: --provisional で 2 つの機能が根拠を指せば両方を名指しする", 0, "（根拠 Q-F-002。指す機能: F-001・F-002——",
         args=("--provisional", "--dry-run"), ir=cite_infra("Q-F-002", features=(0, 1)), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}),
    Case("基盤要件: --provisional でも未決定が混ざれば止める", 1, "build/merged/shared/infra.csv:2: 決定 に未決定の印（未定）",
         args=("--provisional",), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD,
         extra={INFRA_FILE: INFRA_HELD.replace("Python 3.12", "未定")}, pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: --provisional でも形式の違反が混ざれば止める", 1, "状態 が 決定・暫定・未決定 のどれでもない: '確定'",
         args=("--provisional",), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD,
         extra={INFRA_FILE: INFRA_HELD.replace(",Q-F-001,決定", ",Q-F-001,確定")}, post=nothing_written),
    # 暫定の行を読んだ後に、その水準の表（nfr.csv）が読めない——暫定の行と読めない表が同じ報告に並ぶ（#1998 の 2 パス目。空の infra.csv では判別しない）
    Case("基盤要件: --provisional でも暫定の行の後に読めない表があれば判定しない", 2, "build/merged/shared/nfr.csv:1: 見出しに No の列が無い",
         args=("--provisional",), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD,
         extra={INFRA_FILE: INFRA_HELD.replace("DBMS,PostgreSQL 16,ライセンスが要らない,なし,,", "DBMS,PostgreSQL 16,ライセンスが要らない,なし,N-001,"),
                NFR_FILE: "x,y\n"}, post=nothing_written),
    Case("基盤要件: --provisional でも読めない表は判定しない", 2, "build/merged/shared/infra.csv: 空のファイル",
         args=("--provisional",), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: ""}, post=nothing_written),
    Case("基盤要件: --provisional でも根拠をどこからも指さなければ止める", 1,
         "Q-F-002: 状態が 暫定反映（利用者の確認待ち）なのに、中間表現のどの機能・ケースの qa からも指していない",
         args=("--provisional",), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}, pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: --provisional で根拠を provisional_unaffecting に挙げれば Issue に効かない行と名指しする", 0,
         "  DBMS=PostgreSQL 16（根拠 Q-F-002。Issue に効かない暫定の行——中間表現の provisional_unaffecting に挙げた）",
         args=("--provisional", "--dry-run"), ir=unaffecting_listed("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}),
    Case("基盤要件: --provisional でも暫定の言語が Python でなければ止める", 1, "言語が 'TypeScript' に暫定で決まっている",
         args=("--provisional",), ir=cite_infra("Q-F-001"),
         qa=INFRA_QA.replace("A（業務部が回答）,shared/infra.csv,反映済み,A が安い\nQ-F-002",
                             "A（暫定で採用。業務部 2026-11-11 の指示）,shared/infra.csv,暫定反映,A が安い\nQ-F-002"),
         extra={INFRA_FILE: INFRA_DECIDED.replace("Python 3.12,保守の担当が読める,なし,,Q-F-001,決定", "TypeScript,保守の担当が読める,なし,,Q-F-001,暫定")},
         post=nothing_written),
    Case("基盤要件: --provisional --red-check も暫定の行で止めない", 0, args=("--provisional", "--red-check"), generate_first=True,
         ir=cite_infra("Q-F-002"), qa=INFRA_QA, extra={INFRA_FILE: INFRA_DECIDED}, pre=plant_infra_held, absent=INFRA_GATE),
    Case("基盤要件: 旗の無い --red-check は暫定の行で止める（陽性対照）", 1, "Q-F-002: 状態が 暫定反映", args=("--red-check",),
         generate_first=True, ir=cite_infra("Q-F-002"), qa=INFRA_QA, extra={INFRA_FILE: INFRA_DECIDED}, pre=plant_infra_held),
    Case("基盤要件: --provisional で provisional_unaffecting に挙げた暫定の行は、書く生成でもどの本文にも印を付けない", 0,
         "Issue に効かない暫定の行——中間表現の provisional_unaffecting に挙げた）", args=("--provisional",),
         ir=unaffecting_listed("Q-F-002"), qa=INFRA_QA_HELD, extra={INFRA_FILE: INFRA_HELD}, post=nothing_marked),
    Case("基盤要件: --provisional でも必ず置く項目が無ければ止める", 1, "必ず置く項目 'ホスティング環境' の行が無い",
         args=("--provisional",), ir=cite_infra("Q-F-002"), qa=INFRA_QA_HELD,
         extra={INFRA_FILE: INFRA_HELD.replace("ホスティング環境,AWS,既存の契約,月 5 万円,,Q-F-003,決定\n", "")},
         pre=plant_old_issues, post=nothing_written),
    Case("基盤要件: --provisional で本文を作らない機能は、印があると言わずに言い分ける", 0,
         "  DBMS=PostgreSQL 16（根拠 Q-F-002。指す機能: F-001——この回は本文を作っていない",
         args=("--provisional", "--dry-run"), ir=cite_infra("Q-F-002"), qa=INFRA_QA, extra={INFRA_FILE: INFRA_DECIDED, **infra_v2_held()},
         absent="その本文に仮回答の印"),
    Case("基盤要件: --provisional で全部が暫定なら決まった行を出さない", 0, "基盤要件の暫定の行 3 件",
         args=("--provisional", "--dry-run"), ir=cite_infra("Q-F-001", "Q-F-002", "Q-F-003"), qa=INFRA_QA_ALL_HELD,
         extra={INFRA_FILE: INFRA_ALL_HELD}, absent="基盤要件（build/merged/shared/infra.csv）:"),
    Case("基盤要件: --provisional で暫定の言語が Python なら名指しして作る", 0, "  言語=Python 3.12（根拠 Q-F-001。指す機能: F-001——",
         args=("--provisional", "--dry-run"), ir=cite_infra("Q-F-001", "Q-F-002", "Q-F-003"), qa=INFRA_QA_ALL_HELD,
         extra={INFRA_FILE: INFRA_ALL_HELD}),
    Case("基盤要件: --upto で前の版を確かめるときは関門を当てず、決まった言語の契約で比べる", 0, NO_GEN, args=("--dry-run", "--upto", "1"), qa=INFRA_QA,
         extra={INFRA_FILE: INFRA_DECIDED.replace("Python 3.12", "Go"),
                **v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}])},
         absent=INFRA_GATE),
    Case("基盤要件: --upto で表の無い前の版は前と同じく Python で比べる", 0, "作れる", args=("--dry-run", "--upto", "1"), infra=False,
         extra=v2([{**copy.deepcopy(IR["features"][0]), "title": "割引額を計算する（v2）"}]), absent="基盤要件"),
    Case("基盤要件: --upto の --check は表の無い前の版を Python の契約で新しいと言う", 0, "新しい（v1 まで", args=("--check", "--upto", "1"),
         infra=False, pre=python_v1_then_v2),
    Case("作らないもの: 文字列でない", 1, "F-001.out_of_scope: 前後に空白の無い 1 行の文字列でない行がある",
         ir=out_of_scope([1]), spec=SCOPE_SPEC),
    Case("OpenAPI と型", 0, post=openapi_shape),
    Case("決定論的", 0, post=deterministic),
    Case("生成直後の --check", 0, "新しい", args=("--check",), generate_first=True),
    Case("中間表現を直した後の --check", 1, "今の入力から作るものと違う", args=("--check",), generate_first=True, pre=edit_ir_file),
    Case("中間表現の実装のモジュールを使う", 0, ir=edit(lambda ir: ir.update(impl_module="app.core")), post=impl_module_used),
    Case("実装のモジュールを手で書き換えた --check", 1, "今の入力から作るものと違う", args=("--check",), generate_first=True,
         pre=hand_edit_impl_module),
    Case("改行を CRLF に変えた --check", 1, "test_f_001.py: 今の入力から作るものと違う", args=("--check",),
         generate_first=True, pre=crlf_test),
    Case("書き込みの途中で失敗する", 2, "予期しない失敗", generate_first=True, pre=break_write, post=issues_gone),
    Case("真偽値を整数の項目に返す実装で失敗する", 0, impl=WRONG_BOOL_IMPL, post=expect_red(1)),
    Case("手で直した後の --check", 1, "test_f_001.py: 今の入力から作るものと違う", args=("--check",), generate_first=True, pre=hand_edit),
    Case("消した機能の Red テストが残る --check", 1, "中間表現に無い機能の Red テスト", args=("--check",), generate_first=True,
         pre=drop_feature),
    Case("消した機能の Red テストを消す", 0, generate_first=True, pre=drop_feature_and_plant_own_test, post=stale_test_removed),
    Case("--dry-run は書かない", 0, "何も書いていない", args=("--dry-run",), pre=plant_old_issues, post=old_issues_kept),
    Case("--dry-run は失敗しても消さない", 1, args=("--dry-run",), qa=HEADER + QA_DONE + QA_DONE2 + QA_OPEN,
         pre=plant_old_issues, post=old_issues_kept),
    Case("暫定反映の Q&A を指す", 1, "Q-001: 状態が 暫定反映", qa=HEADER + QA_PROVISIONAL + QA_DONE2),
    # 中間表現が指さない暫定の行でも止める——仕様には反映されているので、指さない機能にも効いている（#325 の 2 パス目）
    Case("暫定反映の Q&A を指さない", 1, "Q-004: 状態が 暫定反映", qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED),
    Case("文言だけ暫定の反映済みは止めない", 0, qa=HEADER + QA_WORDED + QA_DONE2),
    # #875: 利用者が仮回答のまま渡すと決めたとき（--provisional）だけ通し、依存する本文と受入基準に印を付ける
    Case("--provisional で暫定反映を指す", 0, "仮回答（暫定反映）に依存する本文 1 件（F-001）", args=("--provisional",),
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, post=provisional_marked),
    Case("--provisional で暫定反映を機能だけが指す", 0, args=("--provisional",), qa=HEADER + QA_PROVISIONAL + QA_DONE2,
         ir=edit(provisional_cited_by_feature_only), post=provisional_feature_only),
    Case("--provisional でも指していない暫定反映は止める", 1,
         "Q-004: 状態が 暫定反映（利用者の確認待ち）なのに、中間表現のどの機能・ケースの qa からも指していない",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, pre=plant_old_issues,
         post=nothing_written),
    Case("--provisional --dry-run でも指していない暫定反映は止める", 1, "指していない 暫定反映 の行が 1 件残る",
         args=("--provisional", "--dry-run"), qa=HEADER + QA_PROVISIONAL + QA_DONE2 + QA_PROVISIONAL_UNCITED),
    Case("--provisional --dry-run", 0, "作れる", args=("--provisional", "--dry-run"), qa=HEADER + QA_PROVISIONAL + QA_DONE2,
         post=nothing_written),
    Case("--provisional でも確認中は止める", 1, "Q-003", args=("--provisional",),
         qa=HEADER + QA_PROVISIONAL + QA_DONE2 + QA_OPEN, post=nothing_written),
    Case("--provisional の印は依存しない本文を変えない", 0, args=("--provisional",), post=lambda repo: (
        unmarked(bodies(repo).get("F-001", ""), "暫定反映の無い F-001 ") or unmarked(bodies(repo).get("F-002", ""), "F-002 "))),
    # #1984: どの機能の振る舞いにも効かないと利用者と決めた暫定の行は、provisional_unaffecting に挙げれば止めず、名指しする
    Case("--provisional で Issue に効かない暫定の行を挙げる", 0, "Issue に効かない暫定の行 1 件（Q-005）", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005"), post=unaffecting_inert),
    Case("--provisional で Issue に効かない暫定の行を挙げない（陽性対照）", 1,
         "Q-005: 状態が 暫定反映（利用者の確認待ち）なのに、中間表現のどの機能・ケースの qa からも指していない",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, absent="Issue に効かない暫定の行 1 件"),
    Case("--provisional --dry-run で Issue に効かない暫定の行を挙げる", 0, "Issue に効かない暫定の行 1 件（Q-005）",
         args=("--provisional", "--dry-run"), qa=HEADER + QA_PROVISIONAL + QA_DONE2 + QA_PROVISIONAL_PURPOSE,
         ir=unaffecting_listed("Q-005"), post=nothing_written),
    Case("挙げていない指されない暫定の行が残れば止める", 1, "指していない 暫定反映 の行が 1 件残る", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005"),
         absent="Q-005: 状態が", pre=plant_old_issues, post=nothing_written),
    Case("--provisional なしでは挙げても暫定の行で止める", 1, "Q-005: 状態が 暫定反映（利用者の確認待ち）",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005"), absent="Issue に効かない暫定の行 1 件"),
    Case("Issue に効かない暫定の行: 配列でない", 1, "provisional_unaffecting: Issue に効かないと決めた 暫定反映 の行の配列でない",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed(value="Q-005")),
    Case("Issue に効かない暫定の行: 理由が無い", 1, "provisional_unaffecting[0]: `reason` が無い", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed(value=[{"qa": "Q-005"}])),
    Case("Issue に効かない暫定の行: 決まりに無いキー", 1, "provisional_unaffecting[0]: 決まりに無いキー `ref`", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE,
         ir=unaffecting_listed(value=[{"qa": "Q-005", "reason": UNAFF_REASON, "ref": "F1-1"}])),
    Case("Issue に効かない暫定の行: 理由が 2 行", 1, "provisional_unaffecting[0].reason: Issue に効かない理由が空か、1 行でない",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE,
         ir=unaffecting_listed(value=[{"qa": "Q-005", "reason": "1 行目\n2 行目"}])),
    Case("Issue に効かない暫定の行: 同じ No を 2 度", 1, "provisional_unaffecting[1].qa: Q-005 を 2 度挙げた", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005", "Q-005")),
    Case("Issue に効かない暫定の行: No の形に反する", 1, "provisional_unaffecting[0].qa: Q&A の No の形に反する（'Q5'）",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q5")),
    Case("Issue に効かない暫定の行: 表に無い No", 1, "provisional_unaffecting[0].qa: Q-009 は Q&A 表に無い", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2, ir=unaffecting_listed("Q-009")),
    Case("Issue に効かない暫定の行: 確かめた行を挙げる", 1, "provisional_unaffecting[0].qa: Q-002 は状態が 反映済み（暫定反映 でない）",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2, ir=unaffecting_listed("Q-002")),
    Case("Issue に効かない暫定の行: 機能が指す行を挙げる", 1, "provisional_unaffecting[0].qa: Q-001 を機能・ケースの qa が指している",
         args=("--provisional",), qa=HEADER + QA_PROVISIONAL + QA_DONE2, ir=unaffecting_listed("Q-001")),
    Case("Issue に効かない暫定の行: 空の配列はキーが無いのと同じ", 0, "作った", args=("--provisional",),
         ir=unaffecting_listed(value=[]), absent="Issue に効かない暫定の行 "),
    # 1 パス目の /code-review の指摘: --check と --upto の形の違反
    Case("Issue に効かない暫定の行: --check でも形に反すれば止める", 1, "provisional_unaffecting: Issue に効かないと決めた 暫定反映 の行の配列でない",
         args=("--check", "--provisional"), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed(value="Q-005")),
    Case("Issue に効かない暫定の行: --upto でも形に反すれば止める", 1, "provisional_unaffecting: Issue に効かないと決めた 暫定反映 の行の配列でない",
         args=("--dry-run", "--upto", "1", "--provisional"), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE,
         ir=unaffecting_listed(value="Q-005")),
    Case("内部の Q&A を指す", 0, ir=edit(cite_internal), spec={"order.md": SPEC, "qa-dev.csv": HEADER + QA_INTERNAL_DONE},
         post=internal_in_issue),
    Case("内部の Q&A が反映済みでない（関門が止める）", 1, "qa-dev.csv: D-001: 状態が 確認中", ir=edit(cite_internal),
         spec={"order.md": SPEC, "qa-dev.csv": HEADER + QA_INTERNAL_DONE.replace("反映済み", "確認中")}),
    Case("内部の表に無い D- を指す", 1, "D-001 は Q&A 表に無い", ir=edit(cite_internal)),
    Case("印つきの番号を指す", 0, ir=edit(cite_marked), qa=HEADER + QA_DONE + QA_DONE2 + QA_MARKED,
         spec={"order.md": SPEC, "qa-dev.csv": HEADER + QA_INTERNAL_MARKED}, post=marked_in_issue),
    Case("印の形に反する番号を指す", 1, "Q&A の No の形に反する（'Q-X-001'）",
         ir=edit(lambda ir: ir["features"][1].__setitem__("qa", ["Q-X-001"]))),
    # 関門
    Case("確認中の Q&A", 1, "Q-003: 状態が 確認中", qa=HEADER + QA_DONE + QA_DONE2 + QA_OPEN, pre=plant_old_contract,
         post=contract_kept_issues_gone),
    Case("仕様に未決定の印", 1, "未決定の印 TBD", spec={"order.md": SPEC + "上限は TBD。\n"}, pre=plant_old_issues,
         post=nothing_written),
    Case("Q&A 表が無い", 2, "Q&A 表を読めない", qa="", pre=plant_old_issues, post=nothing_written),
    Case("中間表現が無い", 2, "どの版にも中間表現が無い", raw="", pre=plant_old_issues, post=nothing_written),
    # 版を重ねるときに読むので、重ね合わせの誤り（1）になる
    Case("中間表現が JSON でない", 1, "JSON として読めない", raw="{,", pre=plant_old_issues, post=nothing_written),
    # 中間表現の規則
    Case("版が違う", 1, "spec_ir_version が 1 でない", ir=edit(lambda ir: ir.update(spec_ir_version=2)), post=nothing_written),
    Case("版が true", 1, "spec_ir_version が 1 でない", ir=edit(lambda ir: ir.update(spec_ir_version=True))),
    Case("版が 1.0", 1, "spec_ir_version が 1 でない", ir=edit(lambda ir: ir.update(spec_ir_version=1.0))),
    Case("実装のモジュールの形", 1, "impl_module がモジュール名の形に反する", ir=edit(lambda ir: ir.update(impl_module="Bad-Name"))),
    # 2 つ目以降の部も見る（#219 の狭いパス N1・N2。#291）——最初の部だけの試料では、部ごとの検査と予約語の検査を外しても緑だった
    Case("実装のモジュールの 2 つ目の部の形", 1, "impl_module がモジュール名の形に反する",
         ir=edit(lambda ir: ir.update(impl_module="a.Bad-Name"))),
    Case("実装のモジュールの予約語の部", 1, "impl_module がモジュール名の形に反する",
         ir=edit(lambda ir: ir.update(impl_module="a.class"))),
    Case("機能が無い", 1, "features が 1 つ以上の配列でない", ir=edit(lambda ir: ir.update(features=[]))),
    Case("決まりに無いキー", 1, "決まりに無いキー `priority`", ir=edit(lambda ir: f1(ir).update(priority="高"))),
    Case("ケースの決まりに無いキー", 1, "決まりに無いキー `note`", ir=edit(lambda ir: f1(ir)["cases"][0].update(note="x"))),
    Case("機能の id の形", 1, "id の形に反する", ir=edit(lambda ir: f1(ir).update(id="F-1"))),
    # ケースの id も揃えて全角にする——揃えないと、ケースの id の形で落ちて、機能の id の検査を判別しない
    Case("全角の数字の id", 1, "id の形に反する（F- に 3 桁以上の数字）",
         ir=edit(lambda ir: (f1(ir).update(id="F-００１"),
                             [c.update(id=c["id"].replace("F-001", "F-００１")) for c in f1(ir)["cases"]]))),
    # 版を重ねる段（`merge-versions.py`）が先に断る
    Case("機能の id の重複", 1, "機能の `id` が版の中で重複: F-001",ir=edit(lambda ir: ir["features"][1].update(id="F-001"))),
    Case("改行を含む題", 1, "title が空か、1 行でない", ir=edit(lambda ir: f1(ir).update(title="割引\n計算"))),
    Case("Q&A が表に無い", 1, "Q-099 は Q&A 表に無い", ir=edit(lambda ir: f1(ir).update(qa=["Q-099"]))),
    Case("ケースの Q&A が表に無い", 1, "Q-098 は Q&A 表に無い", ir=edit(lambda ir: f1(ir)["cases"][0].update(qa=["Q-098"]))),
    Case("Q&A の重複", 1, "Q&A の No が重複している", ir=edit(lambda ir: f1(ir).update(qa=["Q-001", "Q-001"]))),
    # ケースの ref——仕様の原文にその番号が在るか（#465）。在れば通る（陽性対照）・無い／別の番号の一部／空なら断る
    Case("ケースの ref が仕様に在る", 0, ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10")),
         spec={"order.md": SPEC + "| R-F10 | silver | 9999 | 0 |\n"}),
    Case("ケースの ref が仕様に無い", 1, "R-F10 が仕様の原文（source）のどこにも無い",
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10"))),
    Case("ケースの ref が別の番号の一部にしか無い", 1, "R-F10 が仕様の原文（source）のどこにも無い",
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10")),
         spec={"order.md": SPEC + "| R-F100 | x |\n| R-F10a | y |\n| R-F10.1 | z |\n| R-F10/2 | w |\n| R-F10ａ | v |\n"}),
    # 前に付く形も別の番号の一部（#465 の 2 パス目）
    Case("ケースの ref が別の番号の後ろの一部にしか無い", 1, "R-F10 が仕様の原文（source）のどこにも無い",
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10")), spec={"order.md": SPEC + "| XR-F10 | x |\n| ＸR-F10 | y |\n"}),
    Case("数字の ref が小番号にしか無い", 1, "1 が仕様の原文（source）のどこにも無い",
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="1")), spec={"order.md": SPEC + "| R-F10.1 | x |\n"}),
    # 区切りの後ろが数字でなければ在ることにする（2 パス目の P2）
    Case("拡張子の付いた ref は在ることにする", 0, ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10")),
         spec={"order.md": SPEC + "R-F10.md を見る。\n"}),
    Case("区切りの後ろの ref は在ることにする", 0, ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F11")),
         spec={"order.md": SPEC + "R-F10/R-F11 を参照。\n"}),
    Case("--dry-run もケースの ref を見る", 1, "R-F10 が仕様の原文（source）のどこにも無い", args=("--dry-run",),
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10"))),
    Case("文末の ref は在ることにする", 0, ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10")),
         spec={"order.md": SPEC + "割引は R-F10.\n"}),
    Case("--check もケースの ref を見る", 1, "R-F10 が仕様の原文（source）のどこにも無い", args=("--check",),
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10"))),
    Case("ケースの ref が空", 1, "仕様の中の番号（1 行・前後に空白なし）でない", ir=edit(lambda ir: f1(ir)["cases"][0].update(ref=""))),
    # 原文に「R-F10 |」と在っても、前後に空白のある ref・複数行の ref は断る（#465 の 1 パス目）
    Case("ケースの ref の後ろに空白", 1, "仕様の中の番号（1 行・前後に空白なし）でない",
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10 ")), spec={"order.md": SPEC + "| R-F10 | x |\n"}),
    Case("ケースの ref が複数行", 1, "仕様の中の番号（1 行・前後に空白なし）でない",
         ir=edit(lambda ir: f1(ir)["cases"][0].update(ref="R-F10\nR-F11")), spec={"order.md": SPEC + "| R-F10 | x |\n| R-F11 | y |\n"}),
    # source に spec/ の外のファイルを書いても（check_source が断る）、ref はそこで探さない（#465 の 1 パス目）
    Case("ケースの ref を仕様の外のファイルで探さない", 1, "R-F10 が仕様の原文（source）のどこにも無い",
         ir=edit(lambda ir: (f1(ir).update(source=["spec/order.md", "requirements/r.md"]),
                             f1(ir)["cases"][0].update(ref="R-F10"))),
         extra={"docs/v1/requirements/r.md": "R-F10\n"}),
    Case("仕様のファイルが無い", 1, "spec/missing.md が無い", ir=edit(lambda ir: f1(ir).update(source=["spec/missing.md"]))),
    Case("仕様の外のファイル", 1, "の中に無い", ir=edit(lambda ir: f1(ir).update(source=["shared/qa.csv"]))),
    # 版のディレクトリのパスは指さない（重ね合わせた全体の根からのパス）
    Case("版のディレクトリのパスを出所にする", 1, "の中に無い", ir=edit(lambda ir: f1(ir).update(source=["docs/v1/spec/order.md"]))),
    Case("ドットの場所の仕様", 1, "`.` で始まる場所", pre=plant_draft_spec,
         ir=edit(lambda ir: f1(ir).update(source=["spec/.draft/order.md"]))),
    # 形式検査のモデル（spec/formal/）も check-spec-exit.py が走査しない——出所にすると未決定の印が素通りする（#908 の V1・CR2）
    Case("形式検査のモデルを出所にする", 1, "形式検査のモデル（spec/formal/）の中にある",
         extra={"docs/v1/spec/formal/order/README.md": SPEC + "上限は TBD。\n"},
         ir=edit(lambda ir: f1(ir).update(source=["spec/formal/order/README.md"]))),
    # 陽性対照: 接頭辞だけ同じ spec/formalx.md は仕様の原文として通す（印が無いので作れる）
    Case("接頭辞だけ同じファイルを出所にする", 0, "作った", extra={"docs/v1/spec/formalx.md": SPEC},
         ir=edit(lambda ir: f1(ir).update(source=["spec/order.md", "spec/formalx.md"]))),
    Case("中間表現を出所にする", 1, "中間表現そのもの", ir=edit(lambda ir: f1(ir).update(source=["spec/spec_ir.json"]))),
    Case("出所が空", 1, "仕様のファイルの配列（1 つ以上）でない", ir=edit(lambda ir: f1(ir).update(source=[]))),
    Case("メソッドが決まりに無い", 1, "operation.method: 決まりに無い", ir=edit(lambda ir: f1(ir)["operation"].update(method="FETCH"))),
    Case("パスが / で始まらない", 1, "operation.path", ir=edit(lambda ir: f1(ir)["operation"].update(path="orders"))),
    Case("入口の重複", 1, "が重複している", ir=edit(lambda ir: ir["features"][1]["operation"].update(method="POST", path="/orders/discount"))),
    # ---- パスの変数（#289）
    Case("パスの変数", 0, "作った", ir=edit(with_path_vars), post=path_vars_declared),
    Case("パスの変数の Red テスト", 0, ir=edit(with_path_vars), post=expect_red(3)),
    Case("パスの変数（PUT・DELETE）", 0, "作った", ir=edit(with_path_vars_put_delete), post=path_vars_put_delete),
    Case("入力がすべてパスの変数", 0, "作った",
         ir=edit(lambda ir: f1(ir)["operation"].update(path="/orders/{rank}/{amount}")), post=path_vars_only),
    # 入力が空の入口（#318。新しい検査が誤って断らない）
    Case("入力が空（GET）", 0, "作った", ir=edit(lambda ir: (ir["features"][1]["operation"].update(input={}),
                                                       ir["features"][1]["cases"][0].update(input={})))),
    Case("入力が空（POST）", 0, "作った", ir=edit(lambda ir: (ir["features"][1]["operation"].update(input={}, method="POST"),
                                                        ir["features"][1]["cases"][0].update(input={})))),
    # number の enum（#318 の N1。`Literal[...]` は値の型しか持たないので、新しい検査が integer と取り違えて断らない）
    Case("number の enum の先頭が整数", 0, "作った",
         ir=edit(lambda ir: (f1(ir)["operation"]["input"]["rank"].update(type="number", enum=[1, 2.5]),
                             f1(ir)["cases"][0]["input"].update(rank=1), f1(ir)["cases"][1]["input"].update(rank=2.5)))),
    Case("number の enum の値がすべて整数", 0, "作った",
         ir=edit(lambda ir: (f1(ir)["operation"]["input"]["rank"].update(type="number", enum=[1, 2]),
                             f1(ir)["cases"][0]["input"].update(rank=1), f1(ir)["cases"][1]["input"].update(rank=2)))),
    Case("パスの変数が入力に無い", 1, "パスの変数 {order_id} が operation.input の項目に無い", pre=plant_old_issues,
         post=issues_gone, ir=edit(lambda ir: f1(ir)["operation"].update(path="/orders/{order_id}"))),
    Case("空のパスの変数", 1, "パスの変数 {} が operation.input の項目に無い",
         ir=edit(lambda ir: f1(ir)["operation"].update(path="/orders/{}"))),
    Case("波括弧が対でない", 1, "波括弧が対になっていない", ir=edit(lambda ir: f1(ir)["operation"].update(path="/orders/{rank"))),
    Case("閉じ括弧だけ", 1, "波括弧が対になっていない", ir=edit(lambda ir: f1(ir)["operation"].update(path="/orders/rank}"))),
    Case("パスの変数の重複", 1, "パスの変数 {rank} が重複している",
         ir=edit(lambda ir: f1(ir)["operation"].update(path="/orders/{rank}/{rank}"))),
    Case("変数の名前だけが違うパス", 1, "/orders/{shipped} は /orders/{rank} と変数の名前だけが違う",
         ir=edit(lambda ir: (f1(ir)["operation"].update(path="/orders/{rank}"),
                             ir["features"][1]["operation"].update(path="/orders/{shipped}")))),
    Case("入口の id の重複", 1, "operation.id: calc_discount が重複している",
         ir=edit(lambda ir: ir["features"][1]["operation"].update(id="calc_discount"))),
    Case("型の名前が潰れる", 1, "同じ型の名前 CalcDiscountInput",
         ir=edit(lambda ir: ir["features"][1]["operation"].update(id="calc__discount")), post=nothing_written),
    Case("予約語の入口", 1, "Python の予約語でない", ir=edit(lambda ir: f1(ir)["operation"].update(id="class"))),
    Case("予約語の項目", 1, "項目名の形に反する", ir=edit(lambda ir: f1(ir)["operation"]["input"].update({"from": {"type": "string"}}))),
    Case("型が決まりに無い", 1, "型 `date` は決まりに無い", ir=edit(lambda ir: f1(ir)["operation"]["output"]["discount"].update(type="date"))),
    Case("出力が無い", 1, "項目が 1 つも無い", ir=edit(lambda ir: f1(ir)["operation"].update(output={}))),
    Case("出力に error", 1, "正常時の出力に `error` は使えない",
         ir=edit(lambda ir: f1(ir)["operation"]["output"].update({"error": {"type": "string"}}))),
    # ---- null を許す項目（#487）
    Case("null を許す項目を書かない生成物は変わらない", 0, post=unchanged_without_nullable),
    Case("null を許す項目", 0, "作った", ir=edit(with_nullable), post=nullable_shape),
    Case("null を許す項目の Red テストが失敗する", 0, ir=edit(with_nullable), post=expect_red(5)),
    Case("null を返す正しい実装で緑", 0, ir=edit(with_nullable), impl=NULLABLE_IMPL, post=expect_green),
    Case("null を許す整数の項目に真偽値を返す実装で失敗する", 0, ir=edit(with_nullable), impl=NULLABLE_BOOL_IMPL,
         post=expect_red(1)),
    Case("nullable が false", 1, "`nullable` は true だけを書く",
         ir=edit(lambda ir: (with_nullable(ir), f3(ir)["operation"]["output"]["label"].update(nullable=False)))),
    Case("nullable が文字列", 1, "`nullable` は true だけを書く",
         ir=edit(lambda ir: (with_nullable(ir), f3(ir)["operation"]["output"]["label"].update(nullable="yes")))),
    Case("null を許さない出力に null を期待する", 1, "expected.count: 型 integer でない（null）",
         ir=edit(lambda ir: (with_nullable(ir), f3(ir)["cases"][1]["expected"].update(count=None)))),
    Case("null を許さない enum の入力に null を書く", 1, "input.rank: 型 string でない（null）",
         ir=edit(lambda ir: f1(ir)["cases"][0]["input"].update(rank=None))),
    Case("null を許す enum の入力に enum に無い値", 1, "input.kind: enum に無い値（\"c\"）",
         ir=edit(lambda ir: (with_nullable(ir), f3(ir)["cases"][0]["input"].update(kind="c")))),
    Case("null を許す項目に型の違う値", 1, "expected.label: 型 string でない（1）",
         ir=edit(lambda ir: (with_nullable(ir), f3(ir)["cases"][0]["expected"].update(label=1)))),
    Case("パスの変数を nullable にする", 1, "パスの変数 {note} は nullable にできない",
         ir=edit(lambda ir: (with_nullable(ir), f3(ir)["operation"].update(path="/orders/label/{note}")))),
    Case("enum の型", 1, "enum の値が型 string でない", ir=edit(lambda ir: f1(ir)["operation"]["input"]["rank"].update(enum=["silver", 1]))),
    Case("enum の重複", 1, "enum の値が重複している", ir=edit(lambda ir: f1(ir)["operation"]["input"]["rank"].update(enum=["gold", "gold"]))),
    Case("enum の 1 と 1.0", 1, "enum の値が重複している",
         ir=edit(lambda ir: f1(ir)["operation"]["input"]["amount"].update(type="number", enum=[1, 1.0]))),
    # 以下は、検査の途中で Python の例外になっていた形——traceback（exit 1）で古い Issue の本文を残さない
    Case("メソッドが配列", 1, "operation.method: 決まりに無い", pre=plant_old_issues, post=issues_gone,
         ir=edit(lambda ir: f1(ir)["operation"].update(method=["POST"]))),
    Case("深い入れ子", 2, "中間表現を読めない", raw="[" * 200000 + "]" * 200000, pre=plant_old_issues, post=issues_gone),
    # 128KB 超のセル（csv.Error）も予期しない失敗として 2 で、古い Issue の本文を残さない（#286）
    Case("巨大なセル", 2, "予期しない失敗（Error: field larger", pre=plant_old_issues, post=issues_gone, absent="Traceback",
         qa=HEADER + QA_DONE.replace("シルバーで 10000 円未満の割引は？", "x" * 200_000) + QA_DONE2),
    Case("仕様のパスに NUL", 2, "予期しない失敗", pre=plant_old_issues, post=issues_gone,
         ir=edit(lambda ir: f1(ir).update(source=["spec/a\u0000b.md"]))),
    Case("桁の多いケースの id", 0, "作った",
         ir=edit(lambda ir: ir["features"][1]["cases"][0].update(id="F-002-C" + "1" * 5000))),
    Case("エラー名の形", 1, "operation.errors: 名前の形に反する", ir=edit(lambda ir: f1(ir)["operation"].update(errors=["bad"]))),
    Case("ケースの id の形", 1, "<機能の id>-C<数字>", ir=edit(lambda ir: f1(ir)["cases"][0].update(id="F-002-C1"))),
    Case("ケースの id の重複", 1, "id F-001-C1 が重複している", ir=edit(lambda ir: f1(ir)["cases"][1].update(id="F-001-C1"))),
    Case("ケースが無い", 1, "cases: 1 つ以上の配列でない", ir=edit(lambda ir: f1(ir).update(cases=[]))),
    Case("入力の項目が足りない", 1, "input: 項目 `amount` が無い", ir=edit(lambda ir: f1(ir)["cases"][0]["input"].pop("amount"))),
    Case("入力に余計な項目", 1, "input: 決まりに無い項目 `coupon`", ir=edit(lambda ir: f1(ir)["cases"][0]["input"].update(coupon="X"))),
    Case("整数に真偽値", 1, "input.amount: 型 integer でない", ir=edit(lambda ir: f1(ir)["cases"][0]["input"].update(amount=True))),
    Case("整数に小数", 1, "input.amount: 型 integer でない", ir=edit(lambda ir: f1(ir)["cases"][0]["input"].update(amount=1.5))),
    Case("enum に無い値", 1, "input.rank: enum に無い値", ir=edit(lambda ir: f1(ir)["cases"][0]["input"].update(rank="bronze"))),
    Case("期待の型", 1, "expected.discount: 型 integer でない", ir=edit(lambda ir: f1(ir)["cases"][0]["expected"].update(discount="0"))),
    Case("期待の項目が足りない", 1, "expected: 項目 `discount` が無い", ir=edit(lambda ir: f1(ir)["cases"][0].update(expected={}))),
    Case("期待とエラーの両方", 1, "ちょうど片方だけ", ir=edit(lambda ir: f1(ir)["cases"][0].update(error="INVALID_AMOUNT"))),
    Case("期待もエラーも無い", 1, "ちょうど片方だけ", ir=edit(lambda ir: f1(ir)["cases"][1].pop("error"))),
    Case("エラーが入口に無い", 1, "error: operation.errors に無い", ir=edit(lambda ir: f1(ir)["cases"][1].update(error="OTHER"))),
    Case("NaN", 1, "型 integer でない", raw=json.dumps(IR).replace('"amount": 9999', '"amount": NaN')),
    Case("number に Infinity", 1, "型 number でない",
         ir=edit(lambda ir: f1(ir)["operation"]["input"]["amount"].update(type="number")),
         pre=lambda repo: (repo / IR_FILE).write_text(
             (repo / IR_FILE).read_text(encoding="utf-8").replace('"amount": 9999', '"amount": Infinity'),
             encoding="utf-8")),
    # 孤立したサロゲートは JSON として読めるが UTF-8 で書けない——書く途中で落ちて契約を切り詰めない
    # （版を重ねる段で `merge-versions.py` が先に断る）
    Case("孤立したサロゲート", 1, "サロゲート",
         raw=json.dumps(IR, ensure_ascii=False).replace("割引額を計算する", "\\ud800"),
         pre=plant_old_contract, post=contract_kept_issues_gone),
    # 桁の大きい整数は float に直せない——`math.isfinite` に渡すと OverflowError で落ちる
    Case("number に桁の大きい整数", 0, "作った",
         ir=edit(lambda ir: f1(ir)["operation"]["input"]["amount"].update(type="number")),
         pre=lambda repo: (repo / IR_FILE).write_text(
             (repo / IR_FILE).read_text(encoding="utf-8").replace('"amount": 9999', '"amount": 1' + "0" * 400),
             encoding="utf-8")),
    Case("全部を出す", 1, "（2 件）",
         ir=edit(lambda ir: (f1(ir)["operation"].update(method="FETCH"), ir["features"][1].update(title="")))),
    # ---- 版（重ね合わせた全体から作る）
    Case("v2 で機能を変える", 0, "作った", extra=v2([V2_CHANGED]), post=v2_changed),
    Case("v2 で機能を消す", 0, "作った", extra=v2([], removed="機能,F-002,取り消しはやめる\n"), post=v2_removed),
    # #874: 仕様の基準コミット。git のリポジトリなら HEAD とその日時を、追加・変更・撤去のどの本文にも書く
    Case("基準コミット: 追加の本文", 0, "作った", pre=release(None), post=base_recorded(("add",)),
         absent="基準コミットを記録していない"),
    Case("基準コミット: 変更と撤去の本文", 0, "作った", pre=release(None),
         extra=v2([V2_CHANGED], removed="機能,F-002,取り消しはやめる\n"), post=base_recorded(("modify", "remove")),
         absent="基準コミットを記録していない"),
    # 記録できなくても止めない——本文に「記録していない（理由）」と書き、出力でも知らせる
    Case("基準コミット: git の作業ツリーでない", 0, "基準コミットを記録していない（正本リポジトリが git の作業ツリーでない",
         post=base_unrecorded("正本リポジトリが git の作業ツリーでない）")),
    # 根でなければ外側のリポジトリの HEAD を書かない（`released` と同じ。#874 の 1 パス目）
    Case("基準コミット: git の作業ツリーの根でない", 0, "基準コミットを記録していない（正本リポジトリが git の作業ツリーの根でない",
         pre=release(None, top=".."), post=base_unrecorded("正本リポジトリが git の作業ツリーの根でない）")),
    # 環境変数 GIT_DIR が別の場所を指していても、正本の HEAD を書く（フックの中。#874 の 1 パス目）
    Case("基準コミット: GIT_DIR が別を指す", 0, "作った", pre=release(None), env={"GIT_DIR": "/nonexistent-874/.git"},
         post=base_recorded(("add",)), absent="基準コミットを記録していない"),
    # 記録した行も決定論（同じ HEAD から同じバイト）
    Case("決定論的（基準コミットを記録する）", 0, pre=release(None), post=deterministic),
    Case("基準コミット: コミットが無い", 0, "基準コミットを記録していない（正本リポジトリの HEAD のコミットを読めない",
         pre=git_init_only, post=base_unrecorded("正本リポジトリの HEAD のコミットを読めない（コミットが無い）")),
    Case("基準コミット: git を起動できない", 0, "基準コミットを記録していない（git を起動できない",
         env={"PATH": ""}, post=base_unrecorded("git を起動できない")),
    # #851: out_of_scope を足すだけでも機能は変更になる（ケースは全部 回帰）。本文の作らないものに写る
    Case("v2 で作らないものだけ足す", 0, "modify 1", spec=SCOPE_SPEC,
         extra=v2([{**copy.deepcopy(IR["features"][0]), "out_of_scope": [SCOPE_ROWS[0]]}]), post=not_built_added_in_v2),
    # #1301: Red テストにしない受入基準。仕様のケースの内訳（Red テスト・受入基準・どちらにも無い）を出し、書いた行を本文に写す
    Case("受入基準: 内訳を出し、どちらにも無いケースを名指しする", 1, ACC_COUNT.format(2, 1, 1) + "\n  どちらにも無い: F1-4（spec/order.md:10）",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]), spec=ACC_FILES, extra=ACC_STRAYS, absent="どちらにも無い: F1-3",
         pre=plant_old_issues, post=nothing_written),
    Case("受入基準: どちらにも無いケースが 0 件", 0, ACC_COUNT.format(2, 2, 0), ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]),
         spec=ACC_FILES, extra=ACC_STRAYS, absent="どちらにも無い: F"),
    Case("受入基準: Red テストと重なる行は Red テストに数える", 0, ACC_COUNT.format(2, 2, 0),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[0], ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, extra=ACC_STRAYS),
    Case("受入基準: 別の機能のケースの ref も数える", 0, ACC_COUNT.format(3, 1, 0),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], f002_ref="F1-4"), spec=ACC_FILES),
    Case("受入基準: 別の機能の acceptance も数える", 0, ACC_COUNT.format(2, 2, 0),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], f002_acceptance=[ACC_ROWS[3]]), spec=ACC_FILES),
    Case("受入基準: 何も書かなければ全部がどちらにも無い", 1,
         ACC_COUNT.format(0, 0, 4) + "\n  どちらにも無い: F1-1（spec/order.md:7）\n  どちらにも無い: F1-2（spec/order.md:8）",
         spec=ACC_FILES, extra=ACC_STRAYS, post=nothing_written),
    Case("受入基準: 全部を外せば Issue の本文に小見出しは出ない", 0, EXC_COUNT.format(0, 0, 4, 0),
         ir=accepting(excluded=("F1-1", "F1-2", "F1-3", "F1-4")), spec=ACC_FILES, extra=ACC_STRAYS, post=acceptance_absent),
    Case("受入基準: --dry-run も内訳を出す", 0, ACC_COUNT.format(2, 2, 0), args=("--dry-run",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES),
    Case("受入基準: 行を原文のまま本文に写す", 0, "作った", ir=accepting((), [ACC_ROWS[3], ACC_ROWS[2], ACC_FREE], excluded=("F1-1", "F1-2")),
         spec=ACC_FILES, post=acceptance_copied),
    Case("受入基準: 番号の無い行は数に入れず、行数を知らせる", 0, "番号の無い受入基準の行 1 件（テストケースの表の行でないので、上の数に入らない）",
         ir=accepting((), [ACC_FREE], excluded=("F1-1", "F1-2", "F1-3", "F1-4")), spec=ACC_FILES, post=acceptance_unnumbered),
    Case("受入基準: 仕様に無い行", 1, "F-001.acceptance: 機能の source の仕様の原文に、この行が原文のまま無い"
         "（表の見出し・区切りの行・見出しの行は挙げない）: '| F1-5 | 仕様に無い | 作らない |'",
         ir=accepting((), ["| F1-5 | 仕様に無い | 作らない |"]), spec=ACC_FILES, pre=plant_old_issues, post=nothing_written),
    Case("受入基準: 別の機能の仕様の行", 1, "F-001.acceptance: 機能の source の仕様の原文に、この行が原文のまま無い",
         ir=accepting((), ["| F2-1 | 別の機能 | 返す |"]), spec={**ACC_FILES, "other.md": "# 別\n\n" + ACC_HEADER + "\n| F2-1 | 別の機能 | 返す |\n"}),
    Case("受入基準: 区切りの行", 1, "この行が原文のまま無い（表の見出し・区切りの行・見出しの行は挙げない）: '| --- | --- | --- |'",
         ir=accepting((), ["| --- | --- | --- |"]), spec=ACC_FILES),
    Case("受入基準: 表の見出しの行", 1, "この行が原文のまま無い（表の見出し・区切りの行・見出しの行は挙げない）: '| テストケース | 内容 | 期待 |'",
         ir=accepting((), ["| テストケース | 内容 | 期待 |"]), spec=ACC_FILES),
    Case("受入基準: 仕様のケースの数に spec/ の外の .md を入れない", 1, ACC_COUNT.format(2, 1, 1), ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]),
         spec=ACC_FILES, extra={str(V1 / "requirements" / "x.md"): ACC_HEADER + "\n| F1-6 | 数えない |\n"}),
    Case("受入基準: ref の全角も半角と同じ番号に数える", 1, ACC_COUNT.format(1, 0, 3), ir=accepting(("Ｆ1-1",)),
         spec={"order.md": ACC_SPEC + "\nＦ1-1 を参照\n"}, absent="どちらにも無い: F1-1"),
    Case("受入基準: 見出しの行", 1, "この行が原文のまま無い（表の見出し・区切りの行・見出しの行は挙げない）: '## 別の表'",
         ir=accepting((), ["## 別の表"]), spec=ACC_FILES),
    Case("受入基準: source が ./ を含む綴りでも表の見出しが付く", 0, "作った", ir=edit(lambda ir: (f1(ir).update(source=["spec/./order.md"]), f1(ir).update(acceptance=[ACC_ROWS[2]]),
                                                                                   ir.update(excluded=[{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-4")]))),
         spec=ACC_FILES, post=acceptance_dot_source),
    # 大文字小文字だけ違う綴り（#1317）。区別しないファイルシステムでは `check_source` が通すので、原文に届いて表の見出しが付く。
    # 区別するファイルシステムでは `check_source` が止める——期待は `FOLDING_CASES` が差し替える
    Case(FOLDED_SOURCE_CASE, 0, "作った", ir=edit(lambda ir: (f1(ir).update(source=["spec/Order.md"]), f1(ir).update(acceptance=[ACC_ROWS[2]]),
                                                          ir.update(excluded=[{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-4")]))),
         spec=ACC_FILES, post=acceptance_folded_source),
    Case("受入基準: 空の配列", 1, "F-001.acceptance: Red テストにしない受入基準の行の原文の 1 つ以上の配列でない",
         ir=accepting((), []), spec=ACC_FILES),
    Case("受入基準: 配列でない", 1, "F-001.acceptance: Red テストにしない受入基準の行の原文の 1 つ以上の配列でない",
         ir=accepting((), ACC_ROWS[2]), spec=ACC_FILES),
    Case("受入基準: 重複", 1, "F-001.acceptance: 重複している", ir=accepting((), [ACC_ROWS[2], ACC_ROWS[2]]), spec=ACC_FILES),
    Case("受入基準: 前後に空白", 1, "F-001.acceptance: 前後に空白の無い 1 行の文字列でない行がある",
         ir=accepting((), [" " + ACC_ROWS[2]]), spec=ACC_FILES),
    Case("受入基準: 複数行", 1, "F-001.acceptance: 前後に空白の無い 1 行の文字列でない行がある",
         ir=accepting((), [ACC_ROWS[2] + "\n" + ACC_ROWS[3]]), spec=ACC_FILES),
    Case("受入基準: 文字列でない", 1, "F-001.acceptance: 前後に空白の無い 1 行の文字列でない行がある",
         ir=accepting((), [1]), spec=ACC_FILES),
    Case("v2 で受入基準だけ足す", 0, "modify 1", spec=ACC_FILES, ir=accepting(excluded=("F1-1", "F1-2", "F1-3", "F1-4")),
         extra=v2([{**copy.deepcopy(IR["features"][0]), "acceptance": [ACC_ROWS[2]]}],
                  top={"excluded": [{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-4")]}), post=acceptance_added_in_v2),
    Case("受入基準: 消した機能の本文には小見出しを付けない", 0, "作った",
         ir=accepting((), None, f002_acceptance=[ACC_ROWS[2]], excluded=("F1-1", "F1-2", "F1-4")), spec=ACC_FILES,
         extra=v2([], removed="機能,F-002,取り消しはやめる\n",
                  top={"excluded": [{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-3", "F1-4")]}), post=acceptance_not_in_removal),
    # #2141: 画面でも確かめる印
    Case("画面: 印のあるケースを Red テストとは別に本文に写す", 0, SCR_COUNT.format(2, 1, 2, 0),
         ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, post=screen_copied),
    Case("画面: --dry-run の内訳にも画面でも確かめる件数を出す", 0, SCR_COUNT.format(2, 2, 2, 0), args=("--dry-run",),
         ir=screened(("F1-1", "F1-2"), (0, 1), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, absent="仕様のテストケースでないもの"),
    Case("画面: 印が無ければ小見出しも件数も出ない", 0, ACC_COUNT.format(2, 2, 0),
         ir=screened(("F1-1", "F1-2"), (), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, post=no_screen),
    Case("画面: 同じ番号のケースは 1 行にまとめる", 0, "（うち画面でも確かめる 1 件）",
         ir=screened(("F1-1", "Ｆ1-1"), (0, 1), [ACC_ROWS[2], ACC_ROWS[3]], excluded=("F1-2",)),
         spec={"order.md": ACC_SPEC + "\n全角の Ｆ1-1 とも書く。\n"},
         post=screen_is(f"| F1-1 | `F-001-C1`・`F-001-C2` | {'／'.join(SCR_TITLES[:2])} |", f"{ACC_HEADER}\n{ACC_ROWS[0]}")),
    Case("画面: 同じ番号の行はテストケースの表から写す", 0, "作った", ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         spec={"order.md": SCR_SPEC_TWICE}, post=screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{ACC_ROWS[0]}")),
    Case("画面: 表の行でない番号は番号だけを挙げる", 0, "番号が仕様のテストケースでないもの 1 件（上の数に入らない。本文には載る）: K-7",
         ir=screened(("K-7",), (0,)), spec={"order.md": SPEC + "\n- K-7 誤りは 1 つずつ見せる\n"},
         post=screen_is(f"| K-7 | `F-001-C1` | {SCR_TITLES[0]} |", f"{SCR_MISSING}K-7")),
    Case("画面: 決定表の行の印は行ごとに 1 度だけ写す", 0, "番号が仕様のテストケースでないもの 2 件（上の数に入らない。本文には載る）: R-F2・R-F4",
         ir=tabled(lambda t: (t["rules"][3].update(also=["screen"]), t["rules"][1].update(also=["screen"]))), spec={"order.md": TABLE_SPEC},
         post=screen_is("| R-F2 | 決定表の行 | 下の仕様の行 |\n| R-F4 | 決定表の行 | 下の仕様の行 |",
                        "| 行 | ランク | 金額 | 割引 |\n| --- | --- | --- | --- |\n| R-F2 | silver | 10000 以上 | 300 |\n| R-F4 | どれでも | 負 | INVALID_AMOUNT |")),
    Case("画面: コードブロックとコメントの中の行は写さない", 0, "作った", ir=tabled(lambda t: t["rules"][1].update(also=["screen"])),
         spec={"order.md": SCR_DECOYS + TABLE_SPEC}, post=screen_is(SCR_RULE, f"{SCR_TABLE_HEAD}\n{SCR_R2}")),
    Case("画面: 同じ番号の行が 2 つの表にあれば全部を写して挙げる", 0, "作った", ir=tabled(lambda t: t["rules"][1].update(also=["screen"])),
         spec={"order.md": SCR_OTHER + TABLE_SPEC},
         post=screen_is(SCR_RULE, f"{SCR_OTHER_HEAD}\n| R-F2 | 営業 |\n\n{SCR_TABLE_HEAD}\n{SCR_R2}\n\n{SCR_SEVERAL}R-F2")),
    Case("画面: 番号が先頭の列に無い表の行は引かず、番号だけを挙げる", 0, "作った", ir=tabled(lambda t: t["rules"][1].update(also=["screen"])),
         spec={"order.md": "| ランク | 行 |\n| --- | --- |\n| gold | R-F1 |\n| silver 10000 以上 | R-F2 |\n| silver | R-F3 |\n| 負 | R-F4 |\n"},
         post=screen_is("| R-F2 | 決定表の行 | 仕様の原文をこの番号で引く |", f"{SCR_MISSING}R-F2")),
    Case("画面: 番号の飾りを外して引く", 0, "作った", ir=tabled(lambda t: t["rules"][1].update(also=["screen"])),
         spec={"order.md": TABLE_SPEC.replace("| R-F2 |", "| **`R-F2`** |")},
         post=screen_is(SCR_RULE, f"{SCR_TABLE_HEAD}\n{SCR_R2.replace('R-F2', '**`R-F2`**')}")),
    Case("画面: 行の見つからない番号の後の番号も写す", 0, "作った",
         ir=tabled(lambda t: (t["rules"][0].update(also=["screen"]), t["rules"][1].update(also=["screen"]))),
         spec={"order.md": TABLE_SPEC.replace("| R-F1 | gold | 0 以上 | 500 |\n", "") + "\nR-F1 は本文に書く。\n"},
         post=screen_is(f"| R-F1 | 決定表の行 | 仕様の原文をこの番号で引く |\n{SCR_RULE}", f"{SCR_TABLE_HEAD}\n{SCR_R2}\n\n{SCR_MISSING}R-F1")),
    Case("画面: source の外の表に在るテストケースの行を写す", 0, "（うち画面でも確かめる 1 件）",
         ir=screened(("F1-1", "F1-2"), (0,), excluded=("F1-3", "F1-4")), spec=SCR_OUTSIDE,
         post=screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{ACC_ROWS[0]}")),
    Case("画面: v2 で source の外の行だけが変わっても変更にする", 0, "（F1-1）——中間表現が同じでも modify にする",
         ir=screened(("F1-1", "F1-2"), (0,), excluded=("F1-3", "F1-4")), spec=SCR_OUTSIDE,
         extra={str(V2 / "spec" / "tests.md"): SCR_OUTSIDE["tests.md"].replace(ACC_ROWS[0], SCR_ROW_V2), **v2([])},
         post=screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{SCR_ROW_V2}\n\n{SCR_MOVED}F1-1")),
    Case("画面: v2 で source の外の印の無い行だけが変わっても変更にしない", 0, "modify 0", absent="画面でも確かめる印のある仕様の行が",
         ir=screened(("F1-1", "F1-2"), (0,), excluded=("F1-3", "F1-4")), spec=SCR_OUTSIDE,
         extra={str(V2 / "spec" / "tests.md"): SCR_OUTSIDE["tests.md"].replace("拒否する", "断る"), **v2([])}),
    Case("画面: v2 で表の整形だけが変わっても変更にしない", 0, "modify 0", spec=ACC_FILES, absent="画面でも確かめる印のある仕様の行が",
         ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_HEADER, "| テストケース | 内容 | 期待 |\n|:---|---|---|").replace(ACC_ROWS[0], ACC_ROWS[0].replace("| F1-1 |", "| F1-1   |")),
                **v2([])}),
    Case("画面: v2 で文言の中の全角の空白だけが変わっても変更にする", 0, "F-001: 画面でも確かめる印のある仕様の行が v1 から変わった（F1-1）",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし", "「山田　太郎」と出す"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし", "「山田 太郎」と出す")), **v2([])}),
    Case("画面: v2 で文言の中の空白の数だけが変わっても変更にする", 0, "F-001: 画面でも確かめる印のある仕様の行が v1 から変わった（F1-1）",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし", "「A  B」と出す"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし", "「A B」と出す")), **v2([])}),
    Case("画面: v2 でセルの端の全角の空白だけが付いても変更にしない", 0, "modify 0", spec=ACC_FILES, absent="画面でも確かめる印のある仕様の行が",
         ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし |", "割引なし\u3000|")), **v2([])}),
    Case("画面: v2 でセルの端の NBSP だけが消えても変更にしない", 0, "modify 0", absent="画面でも確かめる印のある仕様の行が",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("| 割引なし", "|\u00a0割引なし"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC, **v2([])}),
    Case("画面: v2 で文言の中の逃がした縦棒の隣の全角の空白だけが変わっても変更にする", 0, "F-001: 画面でも確かめる印のある仕様の行が v1 から変わった（F1-1）",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし", "「A\\|\u3000B」と出す"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし", "「A\\|B」と出す")), **v2([])}),
    Case("画面: v2 で等幅の中の縦棒の隣の全角の空白だけが変わっても変更にする", 0, "F-001: 画面でも確かめる印のある仕様の行が v1 から変わった（F1-1）",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし |", "`A | B` と出す |"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし |", "`A |\u3000B` と出す |")), **v2([])}),
    Case("画面: v2 で逆斜線で終わるセルの端の空白だけが変わっても変更にしない", 0, "modify 0", absent="画面でも確かめる印のある仕様の行が",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("シルバーで 9999 円 |", "C:\\\\ |"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("シルバーで 9999 円 |", "C:\\\\|")), **v2([])}),
    Case("画面: v2 で行の後ろの空のセルに全角の空白が付いても変更にしない", 0, "modify 0", absent="画面でも確かめる印のある仕様の行が",
         spec={"order.md": ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace(" 割引なし |", "|"))}, ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], ACC_ROWS[0].replace("割引なし |", "\u3000|")), **v2([])}),
    Case("画面: v2 で同じ行の片方の端の全角の空白だけが変わっても変更にしない", 0, "modify 0", absent="画面でも確かめる印のある仕様の行が",
         spec={"order.md": TABLE_SPEC + "\n" + TABLE_SPEC}, ir=tabled(lambda t: t["rules"][1].update(also=["screen"])),
         extra={str(V2 / "spec" / "order.md"): TABLE_SPEC + "\n" + TABLE_SPEC.replace(SCR_R2, SCR_R2.replace("300 |", "300\u3000|")), **v2([])}),
    Case("画面: v2 で機能と印のある行が一緒に変わっても本文は 1 件", 0, "modify 1", spec=ACC_FILES,
         ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], SCR_ROW_V2),
                **v2([{**f1(screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]])(IR)), "title": "割引額を出す"}])},
         post=screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{SCR_ROW_V2}\n\n{SCR_MOVED}F1-1")),
    Case("画面: ケースの番号の順に並べ、題の縦棒を逃がす", 0, "作った", ir=edit(screen_piped), spec=ACC_FILES,
         post=screen_is("| F1-1 | `F-001-C1` | a\\|b F1-1 |\n| F1-2 | `F-001-C2` | a\\|b F1-2 |", f"{ACC_HEADER}\n{ACC_ROWS[0]}\n{ACC_ROWS[1]}")),
    Case("画面: v2 で印のある仕様の行だけが変われば変更にする", 0, "F-001: 画面でも確かめる印のある仕様の行が v1 から変わった（F1-1）", spec=ACC_FILES,
         ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[0], SCR_ROW_V2), **v2([])}, post=screen_moved_v2),
    Case("画面: v2 で印の無い仕様の行だけが変わっても変更にしない", 0, "modify 0", spec=ACC_FILES, absent="画面でも確かめる印のある仕様の行が",
         ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra={str(V2 / "spec" / "order.md"): ACC_SPEC.replace(ACC_ROWS[1], ACC_ROWS[1].replace("拒否する", "断る")), **v2([])}),
    Case("画面: 決定表の行に印があっても Red テストは変わらない", 0, "作った", ir=tabled(lambda t: t["rules"][1].update(also=["screen"])),
         spec={"order.md": TABLE_SPEC}, impl=TABLE_IMPL, post=expect_green),
    Case("画面: トレースのケースにも印を書ける", 0, "Red テスト 1 件（うち画面でも確かめる 1 件）", ir=traced(marked_trace(["screen"])), spec=ACC_FILES,
         extra=TRACE_FORMAL, post=screen_is("| F1-4 | `F-003-C2` | 同じ品を同時に引き当てても売り越さない |", f"{ACC_HEADER}\n{ACC_ROWS[3]}", fid="F-003")),
    Case("画面: 生成器の無い言語では受入基準の表のケースと言う", 0,
         "受入基準の表のケース 2 件（うち画面でも確かめる 1 件）・表の外の受入基準 2 件", ir=screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]]),
         spec=ACC_FILES, extra={INFRA_FILE: INFRA_GO},
         post=screen_is(f"| F1-1 | `F-001-C1` | {SCR_TITLES[0]} |", f"{ACC_HEADER}\n{ACC_ROWS[0]}", "上の受入基準の表のケースを書き起こしたテスト")),
    Case("画面: v2 で印だけ足すと変更になりケースは回帰", 0, "modify 1", spec=ACC_FILES,
         ir=screened(("F1-1", "F1-2"), (), [ACC_ROWS[2], ACC_ROWS[3]]),
         extra=v2([f1(screened(("F1-1", "F1-2"), (0,), [ACC_ROWS[2], ACC_ROWS[3]])(IR))]), post=screen_added_in_v2),
    Case("画面: 消した機能の本文には小見出しを付けない", 0, "作った", ir=edit(marked_f002), spec=ACC_FILES,
         extra=v2([], removed="機能,F-002,取り消しはやめる\n",
                  top={"excluded": [{"ref": n, "reason": EXC_REASON} for n in ("F1-1", "F1-2", "F1-3", "F1-4")]}), post=screen_not_in_removal),
    Case("画面: 知らない値", 1, "F-001-C1.also: 書けない値（書けるのは screen）: 'mobile'", pre=plant_old_issues, post=issues_gone,
         ir=screened(("F1-1",), (0,), value=("screen", "mobile")), spec=ACC_FILES),
    Case("画面: 文字列でない値", 1, "F-001-C1.also: 書けない値（書けるのは screen）: {}", ir=screened(("F1-1",), (0,), value=({},)), spec=ACC_FILES),
    Case("画面: 配列でない", 1, "F-001-C1.also: screen の 1 つ以上の配列でない: 'screen'", ir=screened(("F1-1",), (0,), value="screen"), spec=ACC_FILES),
    Case("画面: true", 1, "F-001-C1.also: screen の 1 つ以上の配列でない: True", ir=screened(("F1-1",), (0,), value=True), spec=ACC_FILES),
    Case("画面: 空の配列", 1, "F-001-C1.also: screen の 1 つ以上の配列でない: []", ir=screened(("F1-1",), (0,), value=()), spec=ACC_FILES),
    Case("画面: 重複", 1, "F-001-C1.also: 重複している: ['screen', 'screen']", ir=screened(("F1-1",), (0,), value=("screen", "screen")), spec=ACC_FILES),
    Case("画面: ref が無い", 1, "F-001-C1.also: `ref` が無い", ir=screened((None,), (0,)), spec=ACC_FILES),
    Case("画面: トレースのケースの知らない値", 1, "F-003-C2.also: 書けない値（書けるのは screen）: 'web'", ir=traced(marked_trace(["web"])), spec=ACC_FILES,
         extra=TRACE_FORMAL),
    Case("画面: 決定表の行の知らない値", 1, "F-001.tables[0].rules[1].also: 書けない値（書けるのは screen）: 'web'",
         ir=tabled(lambda t: t["rules"][1].update(also=["web"])), spec={"order.md": TABLE_SPEC}),
    # #1562: 取りこぼしで止まる——どのモードでも（作業中の版の全体）。`--upto` で前の版の時点を見るときは止めない
    Case("取りこぼし: --dry-run も止まり「作れる」と言わない", 1, ACC_COUNT.format(2, 1, 1) + "\n  どちらにも無い: F1-4（spec/order.md:10）",
         args=("--dry-run",), ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]), spec=ACC_FILES, absent="作れる（", pre=plant_old_issues, post=old_issues_kept),
    Case("取りこぼし: 生成の後に仕様へ足した行で --check が止まる", 1, "どちらにも無い: F1-5（spec/order.md:11）", args=("--check",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_spec_row, absent="は新しい"),
    Case("取りこぼし: 足す前は --check が新しいと言う", 0, "は新しい", args=("--check",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, absent="どちらにも無い"),
    Case("取りこぼし: --check は取りこぼしで止まるときも古さを併せて出す", 1, "scaffold/openapi.json: 今の入力から作るものと違う", args=("--check",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_row_and_break),
    Case("取りこぼし: --check は古くなくても取りこぼしで止まる行を出す", 1, UNCOVERED_STOP, args=("--check",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_spec_row, absent="が古い（"),
    # v2 を作った後の `--check --upto 1` は前の版の時点を見るので、v1 の取りこぼしでは止めない（CR2-3。`scaffold/` を v1 の機能で作れば新しい）
    Case("取りこぼし: v2 を作った後の --check --upto 1 は止めない", 0, "は新しい", args=("--check", "--upto", "1"),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, extra=v2([]), generate_first=True, pre=add_spec_row,
         absent="どちらにも無い"),
    Case("取りこぼし: 生成の後に仕様へ足した行で書く生成が止まる", 1, "どちらにも無い: F1-5（spec/order.md:11）",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_spec_row, post=nothing_written_issues),
    Case("取りこぼし: 生成の後に仕様へ足した行で --red-check が止まる", 1, "どちらにも無い: F1-5（spec/order.md:11）", args=("--red-check",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_spec_row),
    Case("取りこぼし: 生成の後に仕様へ足した行で --red-check --in-progress が止まる", 1, "どちらにも無い: F1-5（spec/order.md:11）",
         args=("--red-check", "--in-progress"), ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_spec_row),
    Case("取りこぼし: 止まる行が理由を言う", 1, UNCOVERED_STOP, ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]), spec=ACC_FILES),
    Case("取りこぼし: --upto で前の版の時点を見るときは止めない", 0, "作れる（", args=("--dry-run", "--upto", "1"),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]), spec=ACC_FILES, extra=v2([]), absent=UNCOVERED_STOP),
    Case("取りこぼし: --upto で前の版の時点を見るときも内訳と名指しは出す", 0, "どちらにも無い: F1-4（spec/order.md:10）", args=("--dry-run", "--upto", "1"),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]), spec=ACC_FILES, extra=v2([])),
    # v<n> を作る前の `--check --upto <n-1>`（差分の周を始める前の確かめ）は作業中の版を見るので止まる（CR1-1。`spec-ir.md` の移行の 4）
    Case("取りこぼし: v2 を作る前の --check --upto 1 は作業中の版として止まる", 1, "どちらにも無い: F1-5（spec/order.md:11）", args=("--check", "--upto", "1"),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]]), spec=ACC_FILES, generate_first=True, pre=add_spec_row, absent="は新しい"),
    Case("取りこぼし: 同じ試料の作業中の版は止まる", 1, "どちらにも無い: F1-4（spec/order.md:10）", args=("--dry-run",),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]]), spec=ACC_FILES, extra=v2([])),
    # #1562: 決めて外すケース（中間表現の最上位の `excluded`）
    Case("外す: 理由つきで挙げた番号は止めずに外したに数える", 0, EXC_COUNT.format(2, 1, 1, 0),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=("F1-4",)), spec=ACC_FILES, absent="どちらにも無い: F", post=excluded_inert),
    Case("外す: 空の配列は外した 0 件", 0, EXC_COUNT.format(2, 2, 0, 0),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]], excluded=[]), spec=ACC_FILES, post=excluded_empty_inert),
    Case("外す: 外した番号の全角も半角と同じ番号に数える", 0, EXC_COUNT.format(2, 1, 1, 0),
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=("Ｆ1-4",)), spec=ACC_FILES),
    Case("外す: 理由が空", 1, "spec_ir.json.excluded[0].reason: 外す理由が空か、1 行でない",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=[{"ref": "F1-4", "reason": " "}]), spec=ACC_FILES, pre=plant_old_issues, post=nothing_written),
    Case("外す: 理由が複数行", 1, "spec_ir.json.excluded[0].reason: 外す理由が空か、1 行でない",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=[{"ref": "F1-4", "reason": "1 行目\n2 行目"}]), spec=ACC_FILES),
    Case("外す: 番号が空", 1, "spec_ir.json.excluded[0].ref: 仕様のケースの番号が空か、1 行でない",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=[{"ref": "", "reason": EXC_REASON}]), spec=ACC_FILES),
    Case("外す: 決まりに無いキー", 1, "spec_ir.json.excluded[0]: 決まりに無いキー `why`",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=[{"ref": "F1-4", "reason": EXC_REASON, "why": "x"}]), spec=ACC_FILES),
    Case("外す: 理由が無い", 1, "spec_ir.json.excluded[0]: `reason` が無い",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=[{"ref": "F1-4"}]), spec=ACC_FILES),
    Case("外す: 要素がオブジェクトでない", 1, "spec_ir.json.excluded[0]: オブジェクトでない",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=["F1-4"]), spec=ACC_FILES),
    Case("外す: 配列でない", 1, "spec_ir.json.excluded: Red テストにも受入基準にもしないと決めたケースの配列でない",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded={"ref": "F1-4", "reason": EXC_REASON}), spec=ACC_FILES),
    Case("外す: 番号の重複（全角も同じ番号）", 1, "spec_ir.json.excluded[1].ref: F1-4 を 2 度挙げた",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=("F1-4", "Ｆ1-4")), spec=ACC_FILES),
    Case("外す: 仕様のテストケースに無い番号", 1, "spec_ir.json.excluded: F1-9 は仕様のテストケースに無い",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]], excluded=("F1-9",)), spec=ACC_FILES),
    Case("外す: Red テストにもある番号", 1, "spec_ir.json.excluded: F1-1 はRed テストにもある",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]], excluded=("F1-1",)), spec=ACC_FILES),
    Case("外す: 受入基準にもある番号", 1, "spec_ir.json.excluded: F1-3 は受入基準にもある",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2], ACC_ROWS[3]], excluded=("F1-3",)), spec=ACC_FILES),
    Case("外す: 前の版の中間表現の形も見る", 1, "excluded[0].reason: 外す理由が空か、1 行でない",
         ir=accepting(("F1-1", "F1-2"), [ACC_ROWS[2]], excluded=[{"ref": "F1-4", "reason": ""}]), spec=ACC_FILES,
         extra=v2([], top={"excluded": [{"ref": "F1-4", "reason": EXC_REASON}]})),
    # #855: 課題一覧（案）。案は入口の機能ごと・未決定事項・受入基準の雛形・作らないもの
    Case("課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの", 0, "課題一覧（案）: build/scaffold/issues/proposals.md（案 2 件・未決定事項 4 件）",
         ir=BRANCHES_IR, spec=BRANCH_SPECS, post=proposals_written),
    Case("課題一覧（案）: branches を書いていなければ全部の分岐が未決定", 0, "（案 2 件・未決定事項 16 件）", post=proposals_unwritten),
    Case("課題一覧（案）: 呼ばれる関数には案を作らない", 0, "（案 1 件・未決定事項 8 件）", ir=CALLED, post=proposals_entry_only),
    Case("課題一覧（案）: v2 で機能を消すだけなら案は無い", 0, "（案 0 件・未決定事項 0 件）",
         extra=v2([], removed="機能,F-002,取り消しはやめる\n"), post=proposals_none),
    # impl_module だけ変えると全部の機能が変更（modify）になるが、結線の課題は変わっていない（1 パス目の /code-review）
    Case("課題一覧（案）: v2 で impl_module だけ変えても案は無い", 0, "（案 0 件・未決定事項 0 件）",
         extra=v2([], top={"impl_module": "app_impl"}), post=proposals_none),
    Case("課題一覧（案）: どの分岐も該当なし", 0, "（案 2 件・未決定事項 8 件）", spec={"order.md": ALL_NONE_SPEC},
         ir=branches({name: {"none": f"- {name}: 該当なし"} for name in ALL_BRANCHES}), post=proposals_all_none),
    Case("課題一覧（案）: v2 で branches だけ足す", 0, "modify 1", spec=BRANCH_SPECS,
         extra=v2([{**copy.deepcopy(IR["features"][0]), "branches": {"入力が欠ける": {"shows": BRANCH_LINES[0]}}}]),
         post=proposals_modified),
    Case("呼ぶ側の分岐: 呼ばれる関数に書く", 1, "F-001.branches: 呼ばれる関数（called_by を持つ機能）には書かない",
         ir=edit(lambda ir: (f1(ir).update(called_by=["F-002"], branches={"none": BRANCH_LINES[4]}))), spec=BRANCH_SPECS,
         pre=plant_old_issues, post=nothing_written_issues),
    # #1340: 仕様の「呼ぶ側の分岐」の行が分岐に触れていなければ、関門（条件 1）で止まり何も作らない——未決定事項は仕様の書き漏れで出ない
    Case("呼ぶ側の分岐: 仕様の行が分岐に触れていなければ条件 1 で止まる", 1, "呼ぶ側の分岐の行が 8 分岐のうち 4 分岐に触れていない",
         ir=BRANCHES_IR, spec=GAPPED_BRANCH_SPECS, post=no_proposals),
    Case("呼ぶ側の分岐: 条件 1 を通った仕様を全部書き起こせば未決定事項は 0 件", 0, "（案 2 件・未決定事項 0 件）",
         ir=FULL_BRANCHES_IR, spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: オブジェクトでない", 1, "F-001.branches: 分岐の名前から", ir=branches([BRANCH_LINES[0]]),
         spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 空", 1, "F-001.branches: 分岐の名前から", ir=branches({}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 分岐の名前でない", 1, "F-001.branches: 分岐の名前でない（入力が欠ける / ", ir=branches({"通信が切れる": {"shows": BRANCH_LINES[0]}}),
         spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: shows と none を両方書く", 1, "F-001.branches.入力が欠ける: {\"shows\": 原文} か {\"none\": 原文} のどちらか 1 つでない",
         ir=branches({"入力が欠ける": {"shows": BRANCH_LINES[0], "none": BRANCH_LINES[3]}}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 値の鍵が違う", 1, "F-001.branches.入力が欠ける: {\"shows\": 原文} か {\"none\": 原文} のどちらか 1 つでない",
         ir=branches({"入力が欠ける": {"show": BRANCH_LINES[0]}}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 行ごとの該当なしと分岐を混ぜる", 1, "F-001.branches: 行ごとの該当なし（none）と分岐を一緒に書いている",
         ir=branches({"none": BRANCH_LINES[4], "入力が欠ける": {"shows": BRANCH_LINES[0]}}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 原文に無い行", 1, "F-001.branches.入力が遅れる.shows: 仕様の原文（source）に、この行が原文のまま無い: '- 入力が遅れる: 「待機中」と表示する'",
         ir=branches({"入力が遅れる": {"shows": "- 入力が遅れる: 「待機中」と表示する"}}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 行ごとの該当なしが原文に無い", 1, "F-001.branches.none: 仕様の原文（source）に、この行が原文のまま無い",
         ir=branches({"none": "該当なし"}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 複数行", 1, "F-001.branches.入力が欠ける.shows: 前後に空白の無い 1 行の文字列でない",
         ir=branches({"入力が欠ける": {"shows": BRANCH_LINES[0] + "\n" + BRANCH_LINES[1]}}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 前後に空白", 1, "F-001.branches.入力が欠ける.shows: 前後に空白の無い 1 行の文字列でない",
         ir=branches({"入力が欠ける": {"shows": " " + BRANCH_LINES[0]}}), spec=BRANCH_SPECS),
    Case("呼ぶ側の分岐: 文字列でない", 1, "F-001.branches.none: 前後に空白の無い 1 行の文字列でない",
         ir=branches({"none": 1}), spec=BRANCH_SPECS),
    # 原文の行は前後の空白を落として比べる（表の行の前後の空白・別の source のファイルの行）
    Case("呼ぶ側の分岐: 別の source の原文", 0, "（案 2 件・未決定事項 15 件）",
         ir=edit(lambda ir: f1(ir).update(source=["spec/order.md", "spec/wire.md"],
                                         branches={"量が重なる": {"shows": "二重送信は 1 件に寄せて「受け付けた」と表示する"}})),
         spec={"order.md": SPEC, "wire.md": "# 結線\n\n二重送信は 1 件に寄せて「受け付けた」と表示する\n"}),
    Case("v2 で機能を足す", 0, "作った", extra=v2([V2_RETURN]), post=v2_added),
    Case("v2 の Q&A が確認中", 1, "build/merged/shared/qa.csv: Q-003: 状態が 確認中",
         extra=v2([V2_RETURN], qa=HEADER + QA_V2 + QA_OPEN), pre=plant_old_issues, post=nothing_written),
    Case("v2 の仕様に未決定の印", 1, "未決定の印 TBD", extra=v2([V2_RETURN], spec={"return.md": RETURN_SPEC + "上限は TBD。\n"}),
         pre=plant_old_issues, post=nothing_written),
    Case("重ね合わせが決まりに反する", 1, "前の版までに無いものを消そうとしている",
         extra=v2([], removed="機能,F-009,無いもの\n"), pre=plant_old_issues, post=nothing_written),
    Case("版に分けていない", 2, "版（v1 など）が 1 つも無い", root=Path("docs"), pre=plant_old_issues, post=nothing_written),
    # 版の名前が決まりに反する（`v02` だけ）のは移していないのではなく、重ね合わせの誤り——2 でなく 1
    Case("版の名前だけが決まりに反する", 1, "v02: 版の名前の形", root=Path("docs/v02"), pre=plant_old_issues,
         post=nothing_written),
    Case("docs が無い", 2, "ディレクトリが無い", root=Path("legacy"), pre=plant_old_issues, post=nothing_written),
    Case("v2 の --check は書かない", 0, "新しい", args=("--check",), generate_first=True, extra=v2([V2_CHANGED]),
         post=lambda repo: "--check が build/merged/ を書いた" if (repo / "build" / "merged").exists() else None),
    # ---- 追加・変更・削除に分ける（段 5d）
    Case("v2 でケースを足し・消し・題を変える", 0, "modify 1", extra=v2([V2_CASES]), post=v2_cases),
    Case("v2 で機能を変えない", 0, "Issue の本文 0 件", extra=v2([]), post=v2_nothing_changed),
    # #609: 呼ばれる機能（called_by）
    Case("呼ばれる機能", 0, "作った", ir=CALLED, post=callers_in_issue, absent="呼ぶ機能（"),
    Case("呼ぶ機能が中間表現に無い", 1, "F-001.called_by: 呼ぶ機能 F-009 が中間表現に無い", ir=called(["F-009"])),
    Case("呼ぶ機能が空の配列", 1, "F-001.called_by: 呼ぶ機能の id の 1 つ以上の配列でない", ir=called([])),
    Case("呼ぶ機能が配列でない", 1, "F-001.called_by: 呼ぶ機能の id の 1 つ以上の配列でない", ir=called("F-002")),
    Case("呼ぶ機能の id の形", 1, "F-001.called_by: id の形に反する", ir=called(["F-2"])),
    Case("呼ぶ機能が自分自身", 1, "F-001.called_by: 自分自身 F-001", ir=called(["F-001"])),
    Case("呼ぶ機能の重複", 1, "F-001.called_by: 重複している", ir=called(["F-002", "F-002"])),
    Case("呼ぶ関係の循環", 1, "呼ぶ関係が循環している",
         ir=edit(lambda ir: (f1(ir).update(called_by=["F-002"]), ir["features"][1].update(called_by=["F-001"])))),
    # #876: まとめた本文（--bundle）と依存の連鎖（depends）
    Case("まとめた本文", 0, "--bundle で 2 件の機能を 1 件の本文にまとめ、登録する本文は 2 件", ir=THREE,
         args=("--bundle", "F-002,F-001"), post=bundled),
    Case("まとめても他の本文は既定と同じ", 0, "作った", ir=THREE, args=("--bundle", "F-001,F-002"), post=bundle_keeps_others),
    Case("まとめる --dry-run は書かない", 0, "登録する本文は 2 件", ir=THREE, args=("--dry-run", "--bundle", "F-001,F-002"),
         pre=plant_old_issues, post=old_issues_kept),
    Case("依存の連鎖", 0, "作った", ir=CALLED, post=depends_written, absent="--bundle で"),
    Case("まとめた組の依存", 0, "作った", ir=CHAIN, args=("--bundle", "F-002,F-003"), post=bundle_depends),
    Case("まとめると依存が循環する", 2, "--bundle でまとめると依存が循環する", ir=CHAIN, args=("--bundle", "F-001,F-003"),
         pre=plant_old_issues, post=nothing_written_issues),
    # #1347: 依存を Red テストの呼び出し（前提・後の状態・トレース）からも引き、循環すれば登録の前に止まる
    Case("依存: 前提・後の状態の呼び出しから引く", 0, "作った", ir=staged_ir(),
         post=expect_depends({"F-001": None, "F-002": None, "F-004": ["F-005"], "F-005": None})),
    Case("依存: トレースの呼び出しから引く", 0, "作った", ir=traced(), extra=TRACE_FORMAL,
         post=expect_depends({"F-001": None, "F-002": None, "F-003": ["F-004", "F-005"], "F-004": None, "F-005": None})),
    Case("依存: 前提・後の状態とトレースを合わせる", 0, "作った", ir=staged_ir(trace=True), extra=TRACE_FORMAL,
         post=expect_depends({"F-001": None, "F-002": None, "F-003": ["F-004", "F-005"], "F-004": ["F-005"], "F-005": None})),
    Case("依存: 文書の例", 0, "作った", ir=doc_ir(),
         post=expect_depends({"F-001": None, "F-002": None, "F-006": ["F-008"], "F-007": ["F-006", "F-008"], "F-008": None})),
    # v2 で F-004 だけ変えた——F-005 は前の版の Issue で作ってあるので依存に出さない
    Case("依存: この版で本文を作らない機能には依存しない", 0, "作った", ir=staged_ir(),
         extra=stage_v2_feature(lambda f: f["cases"][0]["input"].update(qty=4) or f["cases"][0]["expected"].update(stock=4)),
         post=expect_depends({"F-004": None})),
    Case("依存: 循環すると止まり、組を名指す", 1, "循環する組（2 件）: F-004・F-005", ir=STAGE_CYCLE,
         pre=plant_old_issues, post=nothing_written_issues),
    Case("依存: 循環すると依存を作ったケースを名指す", 1, "F-005 → F-004: `F-005-C9` の `setup` が `set_stock` を呼ぶ", ir=STAGE_CYCLE,
         args=("--dry-run",)),
    Case("依存: 循環の相手のケースも名指す", 1, "F-004 → F-005: `F-004-C2` の `after` が `get_stock` を呼ぶ", ir=STAGE_CYCLE,
         args=("--dry-run",)),
    Case("依存: 循環の解き方を出す", 1, "解き方: 循環の中のケースを、呼び出しの順と期待を変えずに", ir=STAGE_CYCLE),
    Case("依存: 呼ぶ機能と Red テストの呼び出しが混ざる循環", 1, "F-002 → F-001: `F-001` の `called_by` に `F-002` がある",
         ir=MIXED_CYCLE),
    Case("依存: 混ざる循環のケースの側", 1, "F-001 → F-002: `F-001-C1` の `setup` が `can_cancel` を呼ぶ", ir=MIXED_CYCLE),
    # 循環する機能を --bundle で 1 件にまとめれば、組の中の依存は数えないので通る
    Case("依存: 循環する機能をまとめれば通る", 0, "作った", ir=STAGE_CYCLE, args=("--bundle", "F-004,F-005"),
         post=expect_depends({"F-001": None, "F-002": None, "F-004・F-005": None})),
    Case("依存: まとめ方だけの循環は、ほかの中間表現の循環をまとめて解いていれば 2", 2, "--bundle でまとめると依存が循環する",
         ir=edit(bundle_only_with_spec_cycle), args=("--bundle", "F-001,F-002", "--bundle", "F-010,F-011", "--bundle", "F-009,F-012")),
    # 循環と関係ない機能をまとめても、中間表現の循環は 1（引数の誤りの 2 ではない）
    Case("依存: まとめても残る中間表現の循環は 1", 1, "循環する組（2 件）: F-004・F-005", ir=STAGE_CYCLE,
         args=("--bundle", "F-001,F-002")),
    # --foundation（#1347）: 一から作る案件（v1）で、土台の本文を足し、ほかの全部の項目をそれに依存させる
    Case("土台: 作る", 0, "--foundation で土台の本文 1 件（foundation.md）を足し", ir=doc_ir(), args=("--foundation",),
         post=foundation_written),
    Case("土台: 依存", 0, "作った", ir=doc_ir(), args=("--foundation",),
         post=expect_depends({"foundation": None, "F-001": ["foundation"], "F-002": ["foundation"], "F-006": ["F-008", "foundation"],
                              "F-007": ["F-006", "F-008", "foundation"], "F-008": ["foundation"]})),
    Case("土台: 多くのケースが使う seed は土台で作る", 0, "作った", ir=doc_ir(doc_more_seeds), args=("--foundation",),
         post=foundation_shared),
    Case("土台: 口の無い中間表現", 0, "作った", args=("--foundation",), post=foundation_no_ports),
    Case("土台: 旗が無ければ作らない", 0, "作った", ir=doc_ir(), post=foundation_not_without_flag, absent="--foundation"),
    Case("土台: --dry-run は書かない", 0, "--foundation で土台の本文 1 件", ir=doc_ir(), args=("--dry-run", "--foundation"),
         pre=plant_old_issues, post=old_issues_kept),
    Case("土台: まとめた組も土台に依存する", 0, "作った", ir=THREE, args=("--foundation", "--bundle", "F-001,F-002"),
         post=expect_depends({"foundation": None, "F-001・F-002": ["foundation"], "F-003": ["foundation"]})),
    Case("土台: --check と一緒に使えない", 2, "--foundation は書く生成か --dry-run と一緒にだけ使う", args=("--check", "--foundation")),
    Case("土台: --red-check と一緒に使えない", 2, "--foundation は書く生成か --dry-run と一緒にだけ使う", args=("--red-check", "--foundation")),
    Case("土台: v2 ではほかの関門より先に 2", 2, "--foundation は v1 でだけ使う", extra=v2([V2_CHANGED]), args=("--foundation",),
         pre=lambda repo: ((repo / "design").mkdir(), (repo / "design" / "sources.csv").write_text("壊れた,表\n", encoding="utf-8"))),
    # v2 の条件 1（load の中の関門）が落ちても、--foundation の引数の誤り（2）を先に言う（2 パス目の /code-review の指摘）
    Case("土台: v2 では条件 1 より先に 2", 2, "--foundation は v1 でだけ使う", args=("--foundation",),
         extra={**v2([V2_CHANGED]), str(V2 / "spec" / "extra.md"): "# 追加\n\n割引の上限は未定。\n"}),
    Case("土台: v2 では使えない", 2, "--foundation は v1 でだけ使う（一から作る案件の最初の版。いまは v2）", extra=v2([V2_CHANGED]),
         args=("--foundation",), pre=plant_old_issues, post=nothing_written_issues),
    Case("まとめる機能が 1 件", 2, "まとめるには機能を 2 件以上並べる", args=("--bundle", "F-001"),
         pre=plant_old_issues, post=nothing_written_issues),
    Case("まとめる機能の id の形", 2, "機能の id（F- に 3 桁以上の数字）をカンマで区切って並べる", args=("--bundle", "F-001, F-002"),
         pre=plant_old_issues, post=nothing_written_issues),
    Case("まとめる機能の重複", 2, "同じ機能を 2 度並べている", ir=THREE, args=("--bundle", "F-001,F-002", "--bundle", "F-002,F-003"),
         pre=plant_old_issues, post=nothing_written_issues),
    Case("まとめる機能が無い", 2, "F-009 はこの版で本文を作る機能でない", args=("--bundle", "F-001,F-009"),
         pre=plant_old_issues, post=nothing_written_issues),
    Case("まとめる機能が変わっていない", 2, "F-002 はこの版で本文を作る機能でない", extra=v2([V2_CHANGED]),
         args=("--bundle", "F-001,F-002")),
    Case("まとめる機能の変化が揃わない", 2, "変化が揃わない（F-001 は modify・F-003 は add）",
         extra=v2([V2_CHANGED, V2_RETURN]), args=("--bundle", "F-001,F-003")),
    Case("まとめるのは --check と一緒に使えない", 2, "--bundle は書く生成か --dry-run と一緒にだけ使う",
         args=("--check", "--bundle", "F-001,F-002")),
    Case("v2 で呼ばれる機能だけ変える", 0, CALLERS_NOTICE, ir=CALLED, extra=v2([V2_CALLED])),
    Case("v2 で呼ぶ機能も変える", 0, "modify 2", ir=CALLED, extra=v2([V2_CALLED, V2_CALLER]), absent="呼ぶ機能（"),
    Case("v2 で呼ぶ機能を消す", 1, "F-001.called_by: 呼ぶ機能 F-002 が中間表現に無い", ir=CALLED,
         extra=v2([], removed="機能,F-002,取り消しはやめる\n")),
    Case("v3 を足しても本文の指紋が合う", 0, generate_first=True, extra=v2([V2_CHANGED]), pre=add_v3,
         args=("--check", "--upto", "2"), post=sha_reproducible_after_v3),
    Case("関係の無い機能を直しても指紋は変わらない", 0, "modify 2", generate_first=True, extra=v2([V2_CHANGED]),
         pre=note_before_unrelated, post=unrelated_edit_keeps_fingerprint),
    Case("前の版の中間表現が決まりに反する", 1, "前の版（v1）の中間表現が決まりに反する", ir=BAD_V1,
         extra=v2([IR["features"][1]]), pre=plant_old_issues, post=nothing_written_issues),
    # #319: #289 より前の scaffold が通した v1（凍結していて直せない）のパスの変数は、v2 で直せば作れる
    Case("前の版だけパスの変数が入力に無い", 0, "modify 1", ir=OLD_PATH_V1, extra=v2([IR["features"][0]]),
         post=only_f001_modified),
    # --red-check も前の版を比べる相手として読むので、パスの変数で止まらない（前の版の Red テストの中身までは見ない）
    Case("前の版だけパスの変数が入力に無い（--red-check）", 0, "失敗 0 件（追加・変更）・緑 3 件（回帰）", args=("--red-check",), generate_first=True,
         ir=OLD_PATH_V1, extra=v2([IR["features"][0]]), impl=GOOD_IMPL),
    Case("前の版だけパスの変数が入力に無い（--dry-run）", 0, "modify 1", args=("--dry-run",), ir=OLD_PATH_V1,
         extra=v2([IR["features"][0]]), post=nothing_written),
    # 前の版の時点を作る・確かめるときは決まりを外さない（生成するので外せない。spec-ir.md の移行の 3）
    Case("前の版だけパスの変数が入力に無い（--check --upto 1）", 1, "パスの変数 {order_id} が operation.input の項目に無い",
         args=("--check", "--upto", "1"), ir=OLD_PATH_V1, extra=v2([IR["features"][0]])),
    Case("前の版だけパスの変数が入力に無い（--dry-run --upto 1）", 1, "パスの変数 {order_id} が operation.input の項目に無い",
         args=("--dry-run", "--upto", "1"), ir=OLD_PATH_V1, extra=v2([IR["features"][0]])),
    # #335: v1 で暫定反映の Q-001 を指し、v2 で反映済みに置き換えた——v1 は scaffold できていないので止め、そう名指しする
    Case("前の版で暫定だった Q&A を後の版で確定する", 1, "v1 の時点では 反映済み でない Q&A が残り、v1 の scaffold は作れていない"
         "（`--check --upto 1` が 0 にならない）。v2 の差分を測る土台が無い——references/versions.md の「前の版の時点が崩れていたら」",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=plant_old_issues,
         post=nothing_written_issues),
    # #875: 前の版を --provisional で作っていれば、前の版の暫定反映は崩れではない
    Case("--provisional で前の版の暫定反映を確定する", 0, args=("--provisional",),
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), post=provisional_resolved),
    # 1 パス目の指摘: 前の版で指されない暫定の行は、旗があっても前の版を作れていない（#335 の形を戻さない）
    Case("--provisional でも前の版の指されない暫定反映は崩れ", 1, "v1 の時点の Q-004: 状態が 暫定反映",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED,
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_UNCITED.replace("暫定反映", "反映済み")), post=nothing_written_issues),
    # #1984: 前の版の中間表現が provisional_unaffecting に挙げた暫定の行は、--provisional なら前の版の崩れに数えない。
    # v2 は前の版のキーを置き換えるので、v2 で確かめた行を挙げたまま残すと止まる（空の配列で置き換える）
    Case("--provisional で前の版が挙げた暫定の行を確定する", 0, args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005"),
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_PURPOSE.replace("暫定反映", "反映済み"),
                  top={"provisional_unaffecting": []}), post=provisional_resolved),
    Case("--provisional でも前の版が挙げていない暫定の行は崩れ（陽性対照）", 1, "v1 の時点の Q-005: 状態が 暫定反映",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE,
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_PURPOSE.replace("暫定反映", "反映済み"),
                  top={"provisional_unaffecting": []})),
    Case("後の版で確かめた行を前の版のキーから引き継ぐと止める", 1, "provisional_unaffecting[0].qa: Q-005 は状態が 反映済み",
         args=("--provisional",), qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005"),
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_PURPOSE.replace("暫定反映", "反映済み"))),
    # 1 パス目の /code-review の指摘: 中身の照合は旗に依らない・前の版のキーの読めない要素は挙げたに数えず崩れ（1。2 で落ちない）
    Case("旗なしでも前の版のキーから引き継いだ確かめた行で止める", 1, "provisional_unaffecting[0].qa: Q-005 は状態が 反映済み",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed("Q-005"),
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_PURPOSE.replace("暫定反映", "反映済み"))),
    Case("前の版のキーが形に反すれば止める", 1, "v1 の時点の Q-005: 状態が 暫定反映", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_PURPOSE, ir=unaffecting_listed(value=["Q-005"]),
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_PURPOSE.replace("暫定反映", "反映済み"),
                  top={"provisional_unaffecting": []})),
    # 1 パス目の指摘: 撤去の本文には仮回答の印を付けない
    Case("--provisional の撤去の本文に印を付けない", 0, args=("--provisional",), qa=HEADER + QA_PROVISIONAL + QA_DONE2,
         ir=edit(lambda ir: ir["features"][1].__setitem__("qa", ["Q-001"])),
         extra=v2([], removed="機能,F-002,取り消しはやめる\n"),
         post=lambda repo: unmarked(bodies(repo).get("F-002", "（撤去の本文が無い）" + PROVISIONAL_LINE), "撤去の")),
    # 2 パス目の指摘: 残るのが前の版の中間表現が指す暫定の行だけなら、旗を付けて作る道があると言う
    Case("前の版を --provisional で作ったときの案内", 1, "v1 を --provisional で作ったなら、利用者のその指示のもとで --provisional を付けて作る",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE)),
    Case("前の版を作れていないときは旗の案内を出さない", 1, "v1 の scaffold は作れていない", absent="--provisional を付けて作る",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, extra=v2([V2_CHANGED])),
    Case("前の版で暫定だった Q&A（どの状態か）", 1, "v1 の時点の Q-001: 状態が 暫定反映（反映済み でない）",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE)),
    # 前の版の時点を作るときも止まる（今の版と同じ関門）
    Case("前の版で暫定だった Q&A（--check --upto 1）", 1, "Q-001: 状態が 暫定反映", args=("--check", "--upto", "1"),
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE)),
    Case("前の版で暫定だった Q&A（--dry-run --upto 1）", 1, "Q-001: 状態が 暫定反映", args=("--dry-run", "--upto", "1"),
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE)),
    # #361: 前の版で確認中だった——条件 1 で v1 の scaffold も作れないので、同じく名指しする（#335 の対照を反転。人間の判断）
    Case("前の版で確認中だった Q&A を後の版で確定する", 1, "v1 の時点の Q-001: 状態が 確認中（反映済み でない）",
         qa=HEADER + QA_OPEN_Q001 + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=plant_old_issues,
         post=nothing_written_issues),
    Case("前の版で確認中だった Q&A（名指し）", 1, "v1 の scaffold は作れていない",
         qa=HEADER + QA_OPEN_Q001 + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE)),
    # #358: 中間表現が指していない行でも止まる（v2 の QA_V2 が Q-004 を反映済みに置き換える）
    Case("前の版に指していない暫定反映の行がある", 1, "v1 の時点の Q-004: 状態が 暫定反映（反映済み でない）",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, extra=v2([V2_CHANGED]), pre=plant_old_issues,
         post=nothing_written_issues),
    Case("前の版に指していない暫定反映の行がある（--dry-run）", 1, "v1 の scaffold は作れていない", args=("--dry-run",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, extra=v2([V2_CHANGED]), post=nothing_written),
    Case("前の版に指していない暫定反映の行がある（--red-check）", 1, "v1 の scaffold は作れていない", args=("--red-check",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, extra=v2([V2_CHANGED]), impl=GOOD_IMPL),
    Case("前の版に指していない確認中の行がある", 1, "v1 の時点の Q-004: 状態が 確認中（反映済み でない）",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_OPEN_UNCITED, extra=v2([V2_CHANGED]), pre=plant_old_issues,
         post=nothing_written_issues),
    # 内部の表（qa-dev.csv）の行も見る——v2 で D-001 を反映済みに置き換える
    Case("前の版の内部の表に確認中の行がある", 1, "v1 の時点の D-001: 状態が 確認中（反映済み でない）",
         spec={"order.md": SPEC, "qa-dev.csv": HEADER + QA_INTERNAL_OPEN},
         extra=v2([V2_CHANGED], spec={"return.md": RETURN_SPEC, "qa-dev.csv": HEADER + QA_INTERNAL_DONE}),
         pre=plant_old_issues, post=nothing_written_issues),
    # #355: versions.md の手当て（v2 を docs/ の外へ退け、v1 を確定して作り、戻す）を流すと、前の版の時点が新しくなり v2 を作れる
    Case("前の版の時点を直す手当て（--check --upto 1）", 0, "新しい（v1 まで", args=("--check", "--upto", "1"),
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=remedy),
    Case("前の版の時点を直す手当て（v2 を作る）", 0, "modify 1",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=remedy,
         post=lambda repo: None if list(bodies(repo)) == ["F-001"] else f"本文は v2 で変えた機能だけのはず: {list(bodies(repo))}"),
    # #357: 凍結した v1（release-v1）に暫定反映が残る状態は作れる——直せないので止めず、v2 の機能を全部 追加 にする
    Case("凍結した前の版が崩れている", 0, "v1 は release-v1 で凍結していて直せない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2,
         extra=v2([V2_CHANGED], qa=HEADER + QA_DONE, removed="機能,F-002,取り消しはやめる\n"), pre=release(),
         post=frozen_all_added, absent="変わっていない機能の本文は作らない"),
    # タグがあるだけでは凍結と読まない（1 パス目の P1-1）——タグの後に直した版は止め、タグの時点に版が無ければ判定しない
    Case("凍結した前の版がタグの後に直されている", 1, "v1 は凍結しているのに直されている",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=edited_after_release,
         absent="凍結していて直せない"),
    Case("凍結のタグの時点に前の版が無い", 2, "v1 が凍結しているかを判定していない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=release_without_version),
    # 別の版のタグは v1 の凍結を言わない（P1-4）
    Case("別の版のタグで凍結と読まない", 1, "v1 の scaffold は作れていない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=release("release-v2"),
         absent="凍結していて"),
    # 他の版のタグの状態は v1 の凍結を変えない（2 パス目の P2-1）——直された版・版の無いタグが v2 の側にあっても全部を追加にする
    Case("他の版のタグの後の直しで止めない", 0, "v1 は release-v1 で凍結していて直せない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=other_release_edited,
         absent="直されている"),
    Case("他の版のタグの時点に版が無くても判定する", 0, "v1 は release-v1 で凍結していて直せない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE),
         pre=other_release_without_version, absent="凍結しているかを判定していない"),
    # git を起動できなければ凍結を判定しない（P1-9）
    Case("凍結を判定できない（git を起動できない）", 2, "git を起動できない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), env={"PATH": ""},
         pre=plant_old_issues, post=nothing_written_issues),
    # 前の版に中間表現が無くても、Q&A の状態は見る（P1-6）
    Case("中間表現の無い前の版に暫定反映の行がある", 1, "v1 の時点の Q-004: 状態が 暫定反映（反映済み でない）",
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED,
         extra=v2(IR["features"], top={k: v for k, v in IR.items() if k != "features"}), pre=drop_v1_ir,
         post=nothing_written),
    Case("凍結した前の版が崩れている（撤去を名指し）", 0, "v2 で消した機能（F-002）の撤去の本文は作らない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2,
         extra=v2([V2_CHANGED], qa=HEADER + QA_DONE, removed="機能,F-002,取り消しはやめる\n"), pre=release()),
    # 対照: git でもタグが無ければ凍結していない——止まる
    Case("凍結していない git の前の版が崩れている", 1, "v1 の scaffold は作れていない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=release(None),
         absent="凍結していて"),
    # 対照: 親のリポジトリのタグは、この docs/ の凍結を言わない（check-frozen.py も根の docs/ を見る）
    Case("親のリポジトリのタグで凍結と読まない", 1, "v1 の scaffold は作れていない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=release(top=".."),
         absent="凍結していて"),
    # 浅い clone はタグがそろわない——凍結しているかを判定しない
    Case("凍結を判定できない（浅い clone）", 2, "v1 が凍結しているかを判定していない",
         qa=HEADER + QA_PROVISIONAL + QA_DONE2, extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=shallow_release),
    # 陽性対照: 凍結していても、前の版が崩れていなければ今までどおり変わった機能だけ
    Case("凍結した前の版が崩れていない", 0, "modify 1", extra=v2([V2_CHANGED]), pre=release(),
         post=lambda repo: None if list(bodies(repo)) == ["F-001"] else f"本文は変えた機能だけのはず: {list(bodies(repo))}",
         absent="凍結していて"),
    # 前の版でも Q&A の実在は見る
    Case("前の版の Q&A が表に無い", 1, "v1 の時点の F-001.qa: Q-009 は Q&A 表に無い", ir=MISSING_QA_V1,
         extra=v2([V2_CHANGED], qa=HEADER + QA_DONE), pre=plant_old_issues, post=nothing_written_issues),
    # 陽性対照: v2 で直さなければ、今の版の誤りとして止まる
    Case("前の版のパスの変数を直さない", 1, "パスの変数 {order_id} が operation.input の項目に無い", ir=OLD_PATH_V1,
         extra=v2([]), pre=plant_old_issues, post=nothing_written_issues),
    # ---- --upto（前の版の時点の鮮度）
    Case("前の版の時点の --check", 0, "新しい（v1 まで", args=("--check", "--upto", "1"), generate_first=True,
         pre=add_v2_changed),
    Case("前の版の時点の --check（陽性対照）", 1, "今の入力から作るものと違う", args=("--check",), generate_first=True,
         pre=add_v2_changed),
    Case("v2 で作り直した後の --upto 1", 1, "今の入力から作るものと違う", args=("--check", "--upto", "1"),
         generate_first=True, extra=v2([V2_CHANGED])),
    Case("--upto で書く", 2, "--upto は --check か --dry-run と一緒にだけ使う", args=("--upto", "1"),
         pre=plant_old_issues, post=old_issues_kept),
    Case("--red-check に --upto", 2, "--upto は --check か --dry-run と一緒にだけ使う", args=("--red-check", "--upto", "1")),
    Case("無い版の --upto", 2, "v3 が無い", args=("--check", "--upto", "3"), extra=v2([V2_CHANGED])),
    Case("--upto 0", 2, "1 以上の整数", args=("--dry-run", "--upto", "0")),
    # ---- --red-check（判定の決まりは scaffold.py の docstring を正とする。#294）
    Case("Red の状態: v1 で実装なし", 0, "失敗 3 件", args=("--red-check",), generate_first=True),
    # v1 には前の版の Red テストが無い——実装がもう満たすケースは「もう緑」として知らせる（#294。前は 1）
    Case("Red の状態: v1 で実装がある", 0, "もう緑 3 件", args=("--red-check",), generate_first=True, impl=GOOD_IMPL),
    Case("Red の状態: v2 で前の版の実装", 0, "失敗 1 件（追加・変更）・緑 2 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_CHANGED]), impl=GOOD_IMPL),
    Case("Red の状態: v2 で実装が無い", 2, "回帰のケース 2 件を判定していない", args=("--red-check",), generate_first=True,
         extra=v2([V2_CHANGED])),
    Case("Red の状態: 回帰が壊れた実装", 1, "test_f_002.TestF002.test_f_002_c1: 回帰のケースなのに失敗した",
         args=("--red-check",), generate_first=True, extra=v2([V2_CHANGED]), impl=WRONG_IMPL),
    Case("Red の状態: v2 で出力の項目を足す", 0, "失敗 1 件（追加・変更）・緑 2 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_OUTPUT_ADDED]), impl=GOOD_IMPL),
    Case("Red の状態: v2 で型を広げる", 0, "失敗 0 件（追加・変更）・緑 3 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_WIDENED]), impl=GOOD_IMPL),
    # null を許すようにしただけ（期待は同じ）——前の版の実装はどのケースも緑のまま（#487）
    Case("Red の状態: v2 で出力に null を許す", 0, "失敗 0 件（追加・変更）・緑 3 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_NULLABLE]), impl=GOOD_IMPL),
    Case("v2 で impl_module だけ変える", 0, "modify 2", extra=v2([], top={"impl_module": "app_impl"})),
    Case("Red の状態: v2 で impl_module だけ変える", 0, "失敗 3 件", args=("--red-check",), generate_first=True,
         extra=v2([], top={"impl_module": "app_impl"}), impl=GOOD_IMPL),
    Case("Red の状態: scaffold が古い", 1, "作り直してから", args=("--red-check",), generate_first=True, pre=edit_ir_file),
    # ---- 実装の状態（#294）
    # #281: 前の版の実装がもう満たす追加・変更は止めず、名指しで知らせる
    Case("Red の状態: 既存の振る舞いのケースを足す", 0, "もう緑: test_f_001.TestF001.test_f_001_c3", args=("--red-check",),
         generate_first=True, extra=v2([V2_SAME_ADDED]), impl=GOOD_IMPL),
    Case("Red の状態: 入力だけ変える", 0, "失敗 0 件（追加・変更）・緑 2 件（回帰）・もう緑 1 件", args=("--red-check",),
         generate_first=True, extra=v2([V2_INPUT_ONLY]), impl=GOOD_IMPL),
    Case("Red の状態: 型を狭めて整数を返す", 0, "もう緑: test_f_001.TestF001.test_f_001_c1", args=("--red-check",),
         generate_first=True, ir=V1_NUMBER, extra=v2([IR["features"][0]]), impl=GOOD_IMPL),
    # 陽性対照: 型を狭めて小数を返す実装は、変更のケースで失敗する（前の版の number では緑）
    Case("Red の状態: 型を狭めて小数を返す", 0, "失敗 1 件（追加・変更）", args=("--red-check",),
         generate_first=True, ir=V1_NUMBER, extra=v2([IR["features"][0]]),
         impl=GOOD_IMPL.replace('{"discount": 0}', '{"discount": 0.0}')),
    # B: 前の版の期待を満たさず、作業中の版の期待を満たす——実装は前の版の状態に無い
    Case("Red の状態: 変更をもう実装した", 1, "実装は前の版の状態に無い", args=("--red-check",), generate_first=True,
         extra=v2([V2_CHANGED]), impl=V2_IMPL),
    Case("Red の状態: どちらの版の期待も満たさない", 1, "作業中の版の期待も満たさない（前の版の仕様とも食い違う）",
         args=("--red-check",), generate_first=True, extra=v2([V2_CHANGED]), impl=NEITHER_IMPL),
    # 作り直しでは、作りかけの実装の誤りを先に挙げる（#300）
    Case("Red の状態: どちらの版の期待も満たさない（作り直し）", 1, "（作りかけの実装の誤りか、前の版の仕様とも食い違う）",
         args=("--red-check", "--in-progress"), generate_first=True, extra=v2([V2_CHANGED]), impl=NEITHER_IMPL),
    # #282: 作り直しの経路
    Case("Red の状態: 作り直し（変更を実装済み）", 0, "実装済み 1 件", args=("--red-check", "--in-progress"),
         generate_first=True, extra=v2([V2_CHANGED]), impl=V2_IMPL),
    # 実装が全く無く、回帰のケースも無い——前の版のテストも「実装が無い」で、食い違いではない（#294 の 1 パス目）
    Case("Red の状態: 実装が無く、変更のケースだけ", 0, "失敗 1 件（追加・変更）", args=("--red-check",),
         generate_first=True, ir=lambda ir: {**ir, "features": [copy.deepcopy(ir["features"][0])]},
         extra=v2([{**V2_CHANGED, "cases": V2_CHANGED["cases"][:1]}]), impl=""),
    # 入力の改名を実装済み——前の版の Red テストはエラーになるが、作業中の版のテストが緑なら「前の版で失敗」と同じ
    Case("Red の状態: 作り直し（入力の改名を実装済み）", 0, "実装済み 2 件", args=("--red-check", "--in-progress"),
         generate_first=True, extra=v2([V2_RENAMED]), impl=RENAMED_IMPL),
    Case("Red の状態: 入力の改名をもう実装した", 1, "実装は前の版の状態に無い", args=("--red-check",),
         generate_first=True, extra=v2([V2_RENAMED]), impl=RENAMED_IMPL),
    # 陽性対照: 改名は実装したが値はどちらの版でもない——前の版のエラーを緑の代わりにしない
    Case("Red の状態: 入力の改名と、どちらの版でもない値", 1, "前の版の状態を判定できない",
         args=("--red-check", "--in-progress"), generate_first=True, extra=v2([V2_RENAMED]), impl=RENAMED_NEITHER_IMPL),
    # 入力の名前・形を変える変更で、実装は前の版の状態——作業中の版の Red テストはエラーになるが、Red の正常な状態（2 パス目）
    Case("Red の状態: 入力を改名する（前の版の実装）", 0, "失敗 2 件（追加・変更）・緑 1 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_RENAMED]), impl=GOOD_IMPL),
    Case("Red の状態: 必須の入力を足す（前の版の実装）", 0, "失敗 2 件（追加・変更）・緑 1 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_NEW_INPUT]), impl=GOOD_IMPL),
    # 陽性対照: 前の版でも失敗する実装なら、作業中の版のエラーを失敗の代わりにしない
    Case("Red の状態: 必須の入力を足し、前の版でも失敗する実装", 1, "エラー（失敗でも緑でもない）", args=("--red-check",),
         generate_first=True, extra=v2([V2_NEW_INPUT]), impl=NEITHER_IMPL),
    # 関数の改名: 前の版の Red テストだけが「未実装」——新しい関数がどちらの版も満たさなければ 1（2 パス目）
    Case("Red の状態: 関数を改名し、どちらの版でもない値", 1, "前の版の期待も作業中の版の期待も満たさない",
         args=("--red-check",), generate_first=True, extra=v2([V2_OP_RENAMED]), impl=OP_RENAMED_NEITHER_IMPL),
    # 関数の改名: 作業中の版のテストが「未実装」、旧名の実装は前の版でも失敗する——どちらの版も満たさないので 1（#298）
    Case("Red の状態: 関数を改名し、旧名だけ誤った値で残す", 1, "前の版の期待も作業中の版の期待も満たさない",
         args=("--red-check",), generate_first=True, extra=v2([V2_OP_RENAMED]), impl=NEITHER_IMPL),
    # 関数の改名も、作り直しでは作りかけの実装の誤りを先に挙げる（#300 の 1 パス目）
    Case("Red の状態: 関数を改名し、どちらの版でもない値（作り直し）", 1, "（作りかけの実装の誤りか、前の版の仕様とも食い違う）",
         args=("--red-check", "--in-progress"), generate_first=True, extra=v2([V2_OP_RENAMED]),
         impl=OP_RENAMED_NEITHER_IMPL),
    Case("Red の状態: 関数を改名する（前の版の実装）", 0, "失敗 2 件（追加・変更）・緑 1 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_OP_RENAMED]), impl=GOOD_IMPL),
    Case("Red の状態: 作り直し（v1 を実装済み）", 0, "もう緑 3 件", args=("--red-check", "--in-progress"),
         generate_first=True, impl=GOOD_IMPL),
    Case("Red の状態: 作り直し（回帰が壊れた実装）", 1, "回帰のケースなのに失敗した", args=("--red-check", "--in-progress"),
         generate_first=True, extra=v2([V2_CHANGED]), impl=WRONG_IMPL),
    Case("--in-progress だけ", 2, "--in-progress は --red-check と一緒にだけ使う", args=("--in-progress",),
         pre=plant_old_issues, post=old_issues_kept),
    Case("--check に --in-progress", 2, "--in-progress は --red-check と一緒にだけ使う", args=("--check", "--in-progress"),
         generate_first=True),
    # #280: 撤去と追加が同じ版にある
    Case("撤去の受入基準は前後を比べる", 0, "remove 1", extra=v2([V2_RETURN], removed="機能,F-002,取り消しはやめる\n"),
         impl=GOOD_IMPL, post=removal_before_after),
    Case("Red の状態: 撤去と追加（前の版の実装）", 0, "失敗 1 件（追加・変更）・緑 2 件（回帰）", args=("--red-check",),
         generate_first=True, extra=v2([V2_RETURN], removed="機能,F-002,取り消しはやめる\n"), impl=GOOD_IMPL,
         post=red_check_wrote_nothing),
    # ---- 決定表のケース（#1898）
    Case("決定表: 全組み合わせを Red テストにする", 0, f"ケース {3 + TABLE_COMBOS} 件", ir=tabled(), spec={"order.md": TABLE_SPEC},
         post=lambda repo: table_generated(repo) or expect_red(3 + TABLE_COMBOS)(repo)),
    Case("決定表: 正しい実装は緑", 0, "作った", ir=tabled(), spec={"order.md": TABLE_SPEC}, impl=TABLE_IMPL, post=expect_green),
    Case("決定表: 1 つの組み合わせだけ違う実装に赤（陽性対照）", 0, "作った", ir=tabled(), spec={"order.md": TABLE_SPEC},
         impl=ONE_OFF_IMPL, post=one_off_red),
    Case("決定表: 同じ実装は書いたケースだけなら緑（陰性対照）", 0, "作った", spec={"order.md": TABLE_SPEC}, impl=ONE_OFF_IMPL,
         post=expect_green),
    Case("決定表: 条件に無い項目は base の値", 0, "作った", ir=TABLE_ONLY_RANK, spec={"order.md": TABLE_SPEC}, impl=TABLE_IMPL,
         post=expect_green),
    Case("決定表: --red-check が決定表のケースも判定する", 0, "失敗 1 件（追加・変更）・緑 0 件（回帰）・もう緑 10 件", ir=tabled(), spec={"order.md": TABLE_SPEC},
         impl=ONE_OFF_IMPL, args=("--red-check",), generate_first=True),
    Case("決定表: 上限を超えたら間引かずに止まる", 1, "組み合わせ 262 件が上限 256 を超える（rank 2 値 × amount 131 値）", ir=OVER_LIMIT,
         spec={"order.md": TABLE_SPEC}, pre=plant_old_issues, post=issues_gone),
    Case("決定表: 上限を超えたら --dry-run も止まる", 1, "上限 256 を超える", ir=OVER_LIMIT, spec={"order.md": TABLE_SPEC},
         args=("--dry-run",)),
    Case("決定表: 上限を超えたら --check も止まる", 1, "上限 256 を超える", ir=OVER_LIMIT, spec={"order.md": TABLE_SPEC},
         args=("--check",)),
    Case("決定表: 上限を超えたら --red-check も止まる", 1, "上限 256 を超える", ir=OVER_LIMIT, spec={"order.md": TABLE_SPEC},
         impl=TABLE_IMPL, args=("--red-check",)),
    Case("決定表: integer の enum は enum の値だけで分ける", 0, f"ケース {3 + 2 * 5} 件",
         ir=ENUM_TABLE, spec={"order.md": TABLE_SPEC}),
    # Verifier 1 パス目の反証 2: 決定表の行の qa も、暫定反映を「指す」に数える（今の版は cited_qa・前の版は cited_loosely）
    Case("決定表: --provisional で行の qa だけが指す暫定反映", 0, "仮回答（暫定反映）に依存する本文 1 件（F-001）", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, ir=tabled(lambda t: t["rules"][0].update(qa=["Q-004"])),
         spec={"order.md": TABLE_SPEC}),
    Case("決定表: --provisional で前の版の行の qa だけが指す暫定反映を確定する", 0, "作った", args=("--provisional",),
         qa=HEADER + QA_DONE + QA_DONE2 + QA_PROVISIONAL_UNCITED, ir=tabled(lambda t: t["rules"][0].update(qa=["Q-004"])),
         spec={"order.md": TABLE_SPEC},
         extra=v2([V2_CHANGED], qa=HEADER + QA_PROVISIONAL_UNCITED.replace("暫定反映", "反映済み"))),
    Case("決定表: 抜けを名指して止まる", 1, "抜け: どの行にも当たらない組み合わせが 2 件ある", ir=tabled(lambda t: t["rules"].pop()),
         spec={"order.md": TABLE_SPEC}),
    Case("決定表: 範囲の上の抜けを名指して止まる", 1, 'rank="silver"・amount=10000', ir=tabled(lambda t: t["rules"].pop(1)),
         spec={"order.md": TABLE_SPEC}),
    Case("決定表: 矛盾を名指して止まる", 1, 'rank="gold"・amount=0: R-F1・R-F5',
         ir=tabled(lambda t: t["rules"].append({"ref": "R-F5", "when": {"rank": "gold"}, "expected": {"discount": 1}})),
         spec={"order.md": TABLE_SPEC + "| R-F5 | gold | どれでも | 1 |\n"}),
    # code-review 1 パス目: 自分の番号を持つ重なりの行（R-F5）が、組み合わせを最初の行（R-F1）に結ばれても、仕様のケースとして Red テストに数えられる
    Case("決定表: 同じ結果の重なりは止めない", 0, "作った",
         ir=tabled(lambda t: t["rules"].append({"ref": "R-F5", "when": {"rank": "gold", "amount": {"min": 5}}, "expected": {"discount": 500}})),
         spec={"order.md": TABLE_SPEC_CASES}),
    Case("決定表: 手で書いたケースと同じ入力に違う結果を期待すれば止まる", 1, "F-001-T1-C3（R-F3）と F-001-C1 が同じ入力",
         ir=tabled(lambda t: t["rules"][2].update(expected={"discount": 5})), spec={"order.md": TABLE_SPEC}),
    # 狭いパスの反証 1・2: 順を問う配列の並びだけの違いは止める・順を問わない配列の並びと整数の値の数の違いは止めない
    Case("決定表: 順を問う配列の並びだけが違えば止まる", 1, "F-001-T1-C3（R-F3）と F-001-C1 が同じ入力",
         ir=table_out("tags", {"type": "array", "items": {"type": "string"}}, ["a", "b"], ["b", "a"]), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 順を問わない配列の並びの違いは止めない", 0, "作った",
         ir=table_out("tags", {"type": "array", "items": {"type": "string"}, "unordered": True}, ["a", "b"], ["b", "a"]), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 順を問わない配列の中身が違えば止まる", 1, "F-001-T1-C3（R-F3）と F-001-C1 が同じ入力",
         ir=table_out("tags", {"type": "array", "items": {"type": "string"}, "unordered": True}, ["a", "b"], ["a", "c"]), spec={"order.md": TABLE_SPEC}),
    # #1909: 外側が順を問う配列・内側が順を問わない配列——内側だけ並びが違う 2 行は止めない（要素への再帰（`items`）を切ると止まる）。
    # 対照: 同じ入れ子で外側の並びが違えば止まる（外側まで並べ替えて通っているのではない）
    Case("決定表: 順を問う配列の中の順を問わない配列の並びの違いは止めない", 0, "作った",
         ir=table_out("groups", {"type": "array", "items": {"type": "array", "items": {"type": "string"}, "unordered": True}},
                      [["a", "b"], ["c"]], [["b", "a"], ["c"]]), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 順を問う配列の中の配列の並びが違えば止まる", 1, "F-001-T1-C3（R-F3）と F-001-C1 が同じ入力",
         ir=table_out("groups", {"type": "array", "items": {"type": "array", "items": {"type": "string"}, "unordered": True}},
                      [["a", "b"], ["c"]], [["c"], ["a", "b"]]), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 整数の値の数の違いは止めない", 0, "作った",
         ir=table_out("rate", {"type": "number"}, 1, 1.0), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 数の値が違えば止まる", 1, "F-001-T1-C3（R-F3）と F-001-C1 が同じ入力",
         ir=table_out("rate", {"type": "number"}, 1, 1.5), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 2 つの表が同じ入力に違う結果を期待すれば止まる", 1, "F-001-T2-C6（R-F1）と F-001-T1-C6 が同じ入力",
         ir=edit(lambda ir: ir["features"][0].update(tables=[
             {"base": "F-001-C1", "rules": copy.deepcopy(TABLE_RULES)},
             {"base": "F-001-C1", "rules": [dict(r, expected={"discount": 501}) if r["ref"] == "R-F1" else r for r in copy.deepcopy(TABLE_RULES)]}])),
         spec={"order.md": TABLE_SPEC}),
    # code-review・Verifier 2 パス目: 決定表を持つ機能に形の崩れたケースがあっても、食い違いの比べで落ちずに違反を名指して止まる
    Case("決定表: 崩れたケースがあっても違反を名指して止まる", 1, "expected と error のちょうど片方だけを書く",
         ir=edit(lambda ir: (ir["features"][0].update(tables=[{"base": "F-001-C1", "rules": copy.deepcopy(TABLE_RULES)}]),
                             ir["features"][0]["cases"][1].pop("expected", None), ir["features"][0]["cases"][1].pop("error", None))),
         spec={"order.md": TABLE_SPEC}),
    Case("決定表: 土台の本文のケースの数に決定表のケースを数える", 0, "作った", ir=tabled(), spec={"order.md": TABLE_SPEC}, args=("--foundation",),
         post=lambda repo: None if f"Red テストのケース {3 + TABLE_COMBOS} 件" in foundation_text(repo) else foundation_text(repo)[:600]),
    Case("決定表: 行の番号が原文に無い", 1, "R-F4 が仕様の原文（source）のどこにも無い", ir=tabled(),
         spec={"order.md": TABLE_SPEC.replace("| R-F4 |", "| R-X |")}),
    Case("決定表: 条件の項目が入力に無い", 1, "tables[0].rules[0].when.size: 入力の項目に無い",
         ir=tabled(lambda t: t["rules"][0]["when"].update(size=1)), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 条件の値が型に合わない", 1, "tables[0].rules[0].when.rank: 値が型に合わない: 'platinum'",
         ir=tabled(lambda t: t["rules"][0]["when"].update(rank="platinum")), spec={"order.md": TABLE_SPEC}),
    Case("決定表: base が入出力のケースでない", 1, "tables[0].base: 同じ機能の入出力のケースの id でない: 'F-001-C9'",
         ir=tabled(lambda t: t.update(base="F-001-C9")), spec={"order.md": TABLE_SPEC}),
    Case("決定表: error が errors に無い", 1, "tables[0].rules[3].error: operation.errors に無い: 'NOPE'",
         ir=tabled(lambda t: t["rules"][3].update(error="NOPE")), spec={"order.md": TABLE_SPEC}),
    Case("決定表: expected の型が出力に合わない", 1, "tables[0].rules[0].expected",
         ir=tabled(lambda t: t["rules"][0].update(expected={"discount": "x"})), spec={"order.md": TABLE_SPEC}),
    Case("決定表: expected に $any を書けない", 1, "`$any`・`$ref` は書けない",
         ir=tabled(lambda t: t["rules"][0].update(expected={"discount": {"$any": "integer"}})), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 表のキーの違反", 1, "tables[0]",
         ir=tabled(lambda t: t.update(extra=1)), spec={"order.md": TABLE_SPEC}),
    Case("決定表: 行の qa が Q&A 表に無い", 1, "tables[0].rules[0].qa: Q-099 は Q&A 表に無い",
         ir=tabled(lambda t: t["rules"][0].update(qa=["Q-099"])), spec={"order.md": TABLE_SPEC}),
    Case("決定表: v2 で行の結果を変える", 0, "作った", ir=tabled(), spec={"order.md": TABLE_SPEC}, extra=v2([TABLE_V2]),
         post=table_v2_changed),
]

# (名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, str]] = [
    # #1161: 関係者の表の回答者の照合
    ("通ったときに回答者の照合を出さない", "            for line in design.respondent_block(lines):\n", "            for line in []:\n",
     "関係者の表: 通っても回答者の照合を出す（#1161）"),
    # #1044: 仕様レビューの記録
    ("記録の関門を当てない", "        code, lines = review_gate(repo, loaded.number, loaded.fingerprint)\n        if code:\n",
     "        code, lines = review_gate(repo, loaded.number, loaded.fingerprint)\n        if False:\n", "記録: 最後の実行が抜けていない"),
    # #1707: 抜けた後の変更
    ("指紋を比べない", "    if recorded != current:\n", "    if False:\n", "抜けた後: 画面の共通仕様を書き換えると止める"),
    ("指紋の - を無いと読まない", "    if recorded in (None, \"\", review.NO_FINGERPRINT):\n", "    if recorded in (None, \"\"):\n", "指紋: - なら警告して作る"),
    ("指紋の形を見ない", "    if not review.FINGERPRINT_FORM.match(recorded):\n", "    if False:\n", "指紋: 形が崩れていれば判定しない"),
    ("指紋の無い行で止める", "    if recorded in (None, \"\", review.NO_FINGERPRINT):\n        return 0, [passed, ",
     "    if recorded in (None, \"\", review.NO_FINGERPRINT):\n        return 1, [passed, ", "指紋: 列が無ければ警告して作る"),
    ("いまの指紋から画面の表を外す", "    loaded.fingerprint = review.fingerprint(rendered)\n",
     "    loaded.fingerprint = review.fingerprint({k: v for k, v in rendered.items() if not k.startswith(\"requirements/screens/\")})\n",
     "抜けた後: 変えなければ作る（陽性対照）"),
    ("画面だけの反映先を前の版でも見る", ", screens_ref=design_gate,\n", ", screens_ref=True,\n", "画面だけの反映先: --upto の前の版の時点は止めない"),
    ("画面だけの反映先を作業中の版でも見ない", ", screens_ref=design_gate,\n", ", screens_ref=False,\n", "画面だけの反映先: 作業中の版の全体は止める"),
    ("抜けていないを通す", '    if last["結果"] != review.PASSED:\n', "    if False:\n", "記録: 最後の実行が抜けていない"),
    ("記録が無いのを通す", "    if not path.exists():\n        return 1, [", "    if False:\n        return 1, [", "記録: 記録が無い"),
    ("--check にも記録の関門を当てる", "    if not (args.check or args.red_check) and args.upto is None:\n",
     "    if not args.red_check and args.upto is None:\n", "記録: --check は記録で止めない"),
    ("--upto でも記録を読む", "    if not (args.check or args.red_check) and args.upto is None:\n",
     "    if not (args.check or args.red_check):\n", "記録: --upto で前の版を確かめるときは読まない"),
    ("v1 の記録を読む", '    rel = f"{REVIEW_DIR}/v{number}.csv"\n', '    rel = f"{REVIEW_DIR}/v1.csv"\n', "記録: 作業中の版の記録を読む"),
    # #950: 基盤要件
    ("基盤要件のゲートを当てない", "    code, lines, notes, settled = infra_gate(rendered, provisional, ir) if design_gate else (0, [], [], (None, [], decided_language(rendered)))",
     "    code, lines, notes, settled = (0, [], [], (None, [], decided_language(rendered)))", "基盤要件: 必ず置く項目が無ければ止める"),
    ("前の版の時点にも基盤要件を当てる", "infra_gate(rendered, provisional, ir) if design_gate else", "infra_gate(rendered, provisional, ir) if True else",
     "基盤要件: --upto で表の無い前の版は前と同じく Python で比べる"),
    # #2015: 表が無ければ止め、生成器の無い言語では言語に依らない生成物だけを作る
    ("表が無くても Python で作る", "    if report.missing:\n        return 1,", "    if False:\n        return 1,", "基盤要件: 表が無ければ Python を仮定せずに止める"),
    ("表が無いときに起票を案内しない", "（基盤要件の質問を /spec-loop:feasibility で推奨付きで起票し、", "（", "基盤要件: 表が無ければ基盤要件の質問の起票を案内する"),
    ("生成器の無い言語でも Python で作る", "    loaded.generator = PYTHON if loaded.language is None else generator_for(loaded.language)",
     "    loaded.generator = PYTHON", "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("生成器の無い言語では止める（#2015 の前の形）", "    if infra.LANGUAGE in tentative and not infra.is_python(language):",
     "    if not infra.is_python(language):", "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("言語の生成器が言語を見ない", "    return next((g for g in GENERATORS if g.matches(language)), None)", "    return GENERATORS[0]",
     "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("生成器が無くても言語のファイルを作る", "    if loaded.generator is not None:\n        # 言語のファイル", "    if True:\n        # 言語のファイル",
     "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("本文に作っていないと書かない", "    if neutral:\n        lines.append(f\"{NO_GENERATOR_LINE}", "    if False:\n        lines.append(f\"{NO_GENERATOR_LINE}",
     "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("まとめた本文の Python の文面を変える", '("" if neutral else "・Red テストの sha256 ")', '("" if neutral else "・Red テストの sha256")', "まとめた本文"),
    ("生成器の無い言語でも Red テストの sha256 を照合させる", "    elif neutral:\n        lines.append(\"**上のコマンドで作った手元の中間表現の機能の指紋が上と違うなら、",
     "    elif False:\n        lines.append(\"**上のコマンドで作った手元の中間表現の機能の指紋が上と違うなら、", "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("生成器の無い言語でも issues.json に Red テストを書く", "        if change.kind == REMOVE or loaded.generator is None:\n",
     "        if change.kind == REMOVE:\n", "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("まとめた本文が Red テストの sha256 を言う", '"部分ごとに印・節・機能の指紋" + ("" if neutral else', '"部分ごとに印・節・機能の指紋" + ("" if False else',
     "基盤要件: 生成器の無い言語でまとめた本文"),
    ("撤去の本文が型を types.py から消えたと言う", '(f"（`{OUT_DIR}/openapi.json` の `components.schemas` から消えた）" if neutral',
     '(f"（`{OUT_DIR}/openapi.json` の `components.schemas` から消えた）" if False', "基盤要件: 生成器の無い言語の v2 の変更と撤去の本文"),
    ("残った型を数えない", '                found.add(types)', "                pass", "基盤要件: Python で作った後に生成器の無い言語にすると --check は残った型を古いと言う"),
    ("残った Red テストを名指ししない", 'if rel.startswith("tests/") and neutral', 'if False',
     "基盤要件: 生成器の無い言語の --check は残った Red テストを古いと言う"),
    ("残った性能テストの理由を nfr と言う", 'if rel.startswith(f"{PERF_DIR}/") and neutral', 'if False',
     "基盤要件: 生成器の無い言語の --check は残った性能テストを生成器の無い言語のものと言う"),
    ("__pycache__ だけの tests/ を残す", "                shutil.rmtree(cache)\n", "                pass\n",
     "基盤要件: Python で作った後に生成器の無い言語で作ると、__pycache__ だけの tests/ も消す"),
    ("ほかのファイルがあっても __pycache__ を消す", "if (list(path.iterdir()) == [cache] and cache.is_dir()", "if (cache in list(path.iterdir()) and cache.is_dir()",
     "基盤要件: tests/ に利用者のファイルがあれば __pycache__ も tests/ も消さない"),
    ("書く生成に生成器の無い言語を渡さない", "    write(repo, contract, issues, loaded.generator is None,\n", "    write(repo, contract, issues, False,\n",
     "基盤要件: Python で作った後に生成器の無い言語で作ると、__pycache__ だけの tests/ も消す"),
    ("生成器の無い言語でも impl_module の違いを変化に数える",
     "    if loaded.generator is None:\n        # 生成器の無い言語では impl_module は",
     "    if False:\n        # 生成器の無い言語では impl_module は",
     "基盤要件: 生成器の無い言語では v2 で impl_module だけ変えても変更にしない"),
    ("生成器の無い言語でも消したケースを Red テストから外したと言う", "{'受入基準の表' if neutral else 'Red テスト'}", "{'Red テスト'}",
     "基盤要件: 生成器の無い言語で v2 にケースを消すと受入基準の表から外したと言う"),
    ("生成器の無い言語でも受入基準の前置きが Red テストと言う", "    if loaded.generator is None:\n        # 生成器の無い言語（#2015）——Red テストを作っていないので",
     "    if False:\n        # 生成器の無い言語（#2015）——Red テストを作っていないので",
     "基盤要件: 生成器の無い言語の Red テストにしない受入基準の前置き"),
    ("言語の変更を変化に数えない", "    if language_moved(before_language, loaded):\n", "    if False:\n",
     "基盤要件: v2 で言語を Python から Go に変えると残る機能を全部変更にする"),
    ("前の版の言語を生成器で比べない", "    if before_generator is not loaded.generator:\n        return True\n", "",
     "基盤要件: v2 で言語を Go から Python に変えると残る機能を全部変更にする"),
    ("生成器の無い言語どうしの変更を数えない",
     "    return loaded.generator is None and language_name(before_language) != language_name(loaded.language)",
     "    return False", "基盤要件: v2 で生成器の無い言語どうしを替えると残る機能を全部変更にする"),
    ("言語の版の違いも変更に数える", 'return re.sub(r"[\\s\\d.]+$", "", language or "Python").strip().lower()',
     'return (language or "Python").strip().lower()', "基盤要件: v2 で生成器の無い言語の版だけを変えても変更にしない"),
    ("生成器の無い言語の内訳も Red テストと言う", '("受入基準の表のケース", "表の外の受入基準") if neutral else', '("Red テスト", "受入基準") if neutral else',
     "基盤要件: 生成器の無い言語の内訳は Red テストと言わない"),
    ("内訳に生成器の無い言語を渡さない", "coverage_lines(rendered, ir, loaded.generator is None)", "coverage_lines(rendered, ir)",
     "基盤要件: 生成器の無い言語の内訳は Red テストと言わない"),
    ("生成器の無い言語でも環境の仮定の前置きが Red テストと言う", "        if loaded.generator is None else ENV_INTRO", "        if False else ENV_INTRO",
     "基盤要件: 生成器の無い言語の環境の仮定の前置き"),
    ("シンボリックリンクの __pycache__ も消す", " and cache.is_dir() and not cache.is_symlink()", " and cache.is_dir()",
     "基盤要件: シンボリックリンクの __pycache__ もリンク先も消さない"),
    ("__pycache__ の中のシンボリックリンクも消す", "all(child.is_file() and not child.is_symlink() for", "all(child.is_file() for",
     "基盤要件: __pycache__ の中のシンボリックリンクがあれば消さない"),
    ("シンボリックリンクの tests/ も片付ける", "            if not path.is_dir() or path.is_symlink():", "            if not path.is_dir():",
     "基盤要件: シンボリックリンクの tests/ は中身ごと残す"),
    ("生成器の無い言語でも --red-check を受ける", "    if loaded.generator is None and (args.red_check or args.foundation):", "    if False:",
     "基盤要件: 生成器の無い言語の --red-check は判定しない"),
    ("生成器の無い言語でも --foundation を受ける", "    if loaded.generator is None and (args.red_check or args.foundation):",
     "    if loaded.generator is None and args.red_check:", "基盤要件: 生成器の無い言語の --foundation は受け付けない"),
    ("前の版の時点で言語を読まない", "(None, [], decided_language(rendered)))", "(None, [], None))",
     "基盤要件: --upto で前の版を確かめるときは関門を当てず、決まった言語の契約で比べる"),
    ("前の版の時点で表が無ければ生成器を外す", "    loaded.generator = PYTHON if loaded.language is None else", "    loaded.generator = None if loaded.language is None else",
     "基盤要件: --upto で表の無い前の版は前と同じく Python で比べる"),
    # #1998: --provisional の基盤要件の暫定の行
    ("--provisional でも暫定の行で止める", "    if code and not (provisional and only_tentative):", "    if code:",
     "基盤要件: --provisional なら暫定の行で止めずに作り、根拠を指す機能と名指しする"),
    ("--provisional なら読めない表（2）も通す", "(report.unreadable or report.violations or report.missing or report.undecided)",
     "(report.violations or report.missing or report.undecided)", "基盤要件: --provisional でも暫定の行の後に読めない表があれば判定しない"),
    # 表が無い（missing）は `infra_gate` の手前で返る——その項を外す変異は等価なので置かない。
    # 旗の項（`provisional and`）を外す変異も scaffold の経路では等価——旗が無ければ、暫定の行の根拠（`暫定反映`。違えば check-infra-csv.py の違反）を
    # Q&A 表の関門（`read_whole`）が先に止める。旗の無い試料（陽性対照）が見ているのはその Q&A 表の関門である（#1998 の 2 パス目）
    ("--provisional なら未決定（3）も通す", "(report.unreadable or report.violations or report.missing or report.undecided)",
     "(report.unreadable or report.violations or report.missing)", "基盤要件: --provisional でも未決定が混ざれば止める"),
    ("--provisional なら違反（1）も通す", "(report.unreadable or report.violations or report.missing or report.undecided)",
     "(report.unreadable or report.missing or report.undecided)", "基盤要件: --provisional でも形式の違反が混ざれば止める"),
    ("暫定の項目を決まった行に入れる", '        values = "・".join(f"{item}={value}" for item, value in report.decided.items())',
     '        values = "・".join(f"{item}={value}" for item, value in {**report.decided, **{k: v[0] for k, v in tentative.items()}}.items())',
     "基盤要件: --provisional --dry-run は暫定の項目を決まった行に入れない"),
    ("決まった項目が無くても決まった行を出す", "    if report.decided:\n        values", "    if True:\n        values",
     "基盤要件: --provisional で全部が暫定なら決まった行を出さない"),
    ("暫定の行を名指ししない", "    if loaded.infra_tentative:\n", "    if False:\n", "基盤要件: --provisional --dry-run も暫定の行を名指しする"),
    ("暫定の言語を見ない", 'or tentative.get(infra.LANGUAGE, ("",))[0]', 'or "Python"',
     "基盤要件: --provisional でも暫定の言語が Python でなければ止める"),
    ("根拠を指す機能を名指ししない", "citing_features(ir, no) if ir is not None else [])", "[])",
     "基盤要件: --provisional なら暫定の行で止めずに作り、根拠を指す機能と名指しする"),
    ("根拠を指す機能を 1 つだけ名指しする", "    return [f[\"id\"] for f in features_of(ir) if no in feature_qa(f)]",
     "    return [f[\"id\"] for f in features_of(ir) if no in feature_qa(f)][:1]",
     "基盤要件: --provisional で 2 つの機能が根拠を指せば両方を名指しする"),
    ("本文を作っていない機能にも印があると言う", "        marked = [fid for fid in citing if any(", "        marked = [fid for fid in citing if True or any(",
     "基盤要件: --provisional で本文を作らない機能は、印があると言わずに言い分ける"),
    ("本文を作っていない機能を名指ししない", "        if rest:\n", "        if False:\n",
     "基盤要件: --provisional で本文を作らない機能は、印があると言わずに言い分ける"),
    ("--check に旗を渡さない", "    code, lines, notes, settled = infra_gate(rendered, provisional, ir) if design_gate else (0, [], [], (None, [], decided_language(rendered)))",
     "    code, lines, notes, settled = infra_gate(rendered, False, ir) if design_gate else (0, [], [], (None, [], decided_language(rendered)))",
     "基盤要件: --provisional --check も暫定の行で止めない"),
    ("作らなかったことを知らせない", "    for line in loaded.notes:", "    for line in ():", "基盤要件: 生成器の無い言語では言語に依らない生成物だけを作る"),
    ("決まった基盤要件を名指ししない", "    lines = [loaded.infra] if loaded.infra else []", "    lines = []",
     "基盤要件: 決まっていれば作り、決まった基盤要件を名指しする"),
    ("読めない基盤要件の表を 1 にする", '        return (2 if code == 2 else 1), lines + [\n            "関門（基盤要件',
     '        return 1, lines + [\n            "関門（基盤要件', "基盤要件: 読めない表は判定しない"),
    # #957: システム設計書の成果物
    ("成果物の表を関門で見ない", "            code, lines = design.check(whole, strict_nfr=False) if design_gate else (0, [])\n            if code:",
     "            code, lines = design.check(whole)\n            if False:", "成果物の表: 未決定の欄で止める"),
    ("決まっていない欄（3）で止めない", "            code, lines = design.check(whole, strict_nfr=False) if design_gate else (0, [])\n            if code:",
     "            code, lines = design.check(whole)\n            if code in (1, 2):", "成果物の表: 必須の欄が空で止める"),
    ("前の版の時点にも成果物の表を当てる", "    design_gate = upto is None or upto >= max((n for n, _ in versions.find_versions(docs, [])), default=0)\n",
     "    design_gate = True\n", "成果物の表: --upto で前の版を確かめるときは当てない"),
    ("--upto に作業中の版を渡すと当てない", "    design_gate = upto is None or upto >= max((n for n, _ in versions.find_versions(docs, [])), default=0)\n",
     "    design_gate = upto is None\n", "成果物の表: --upto に作業中の版を渡しても当てる"),
    ("--upto では機能一覧を照らす", "        if gate and design_gate and not problems:", "        if gate and not problems:",
     "成果物の表: --upto で前の版を確かめるときは機能一覧も照らさない"),
    ("読めない非機能要求の表で止める", "design.check(whole, strict_nfr=False) if design_gate", "design.check(whole, strict_nfr=True) if design_gate",
     "成果物の表: 読めない非機能要求の表では止めない"),
    ("機能一覧を照らさない", "            mismatched = listed_problems(ir, design.listed_features(whole), design.wont_features(whole))",
     "            mismatched = []", "機能一覧: 入口が一覧に無い"),
    ("呼ばれる機能も一覧に要る", """if "called_by" not in f and f["id"] not in listed]""", """if f["id"] not in listed]""",
     "機能一覧: 呼ばれる機能は一覧に無くてよい"),
    ("一覧の余りを照らさない", "for fid in listed if fid not in ids and fid not in wont]", "for fid in listed if False]",
     "機能一覧: 一覧の機能が中間表現に無い"),
    # #1163: 機能一覧の必須度 Won't
    ("Won't の機能も中間表現に求める", "for fid in listed if fid not in ids and fid not in wont]", "for fid in listed if fid not in ids]",
     "機能一覧: 必須度が Won't の機能は中間表現に要らない（#1163）"),
    ("Won't の機能が中間表現に在っても通す", "for fid in ids if fid in wont]", "for fid in ids if False]",
     "機能一覧: 必須度が Won't の機能が中間表現に在れば止める（#1163）"),
    ("Won't の機能を読まない", "listed_problems(ir, design.listed_features(whole), design.wont_features(whole))",
     "listed_problems(ir, design.listed_features(whole))", "機能一覧: 必須度が Won't の機能は中間表現に要らない（#1163）"),
    # #923: トレースのケース
    ("トレースの形式検査の記録を見ない", "        elif not (whole / versions.FORMAL_DIR / formal / FORMAL_RECORD).is_file():",
     "        elif False:", "トレース: 形式検査の記録が無い"),
    ("段の呼び出しを calls と照らさない", "                if calls is not None and who not in calls:", "                if False:",
     "トレース: 段の呼び出しが calls に無い"),
    ("段に出ない呼び出しを見ない", "            if calls is not None and [who for who in calls if who not in seen]:", "            if False:",
     "トレース: 段に出ない呼び出し"),
    ("確かめるものの無いトレースを通す", '    if "outcomes" not in trace and "after" not in trace:', "    if False:",
     "トレース: 確かめるものが無い"),
    ("口と同じ名前の入口を通す", "    if traced and RESET in operation_ids:", "    if False:", "トレース: 口と同じ名前の入口"),
    ("口と同じ名前の入力の項目を通す", '    if not result and CHECKPOINT in op_fields(op, "input"):', "    if False:",
     "トレース: 入力に口と同じ名前の項目"),
    ("入出力のケースの無い機能を通す",
     "        if isinstance(cases, list) and cases and all(isinstance(c, dict) and TRACE in c for c in cases):",
     "        if False:", "トレース: 入出力のケースが無い機能"),
    ("結果の数を呼び出しの数と比べない", "        if not isinstance(outcomes, list) or (calls is not None and len(outcomes) != len(calls)):",
     "        if not isinstance(outcomes, list):", "トレース: 結果の数が呼び出しの数と違う"),
    ("順を強制しない", '    "            for who, name in self.steps:",', '    "            for who, name in []:",',
     "トレース: 競合する実装で失敗"),
    ("口を呼ばない呼び出しを通す", '        "        if silent:",', '        "        if False:",', "トレース: 口を呼ばない実装で失敗"),
    ("トレースの結果を比べない", '        "        if \\"outcomes\\" in trace:",', '        "        if False:",', "トレース: 競合する実装で失敗"),
    ("トレースの後の状態を比べない", '        "        for call in trace.get(\\"after\\", []):",', '        "        for call in []:",',
     "トレース: 後の状態だけで確かめる"),
    ("v2 でトレースの変化を見ない", "        return impl_module, TRACE, literal(canonical(case[TRACE]))", "        return impl_module, TRACE",
     "トレース: v2 でトレースを変えたら変更"),
    ("性能テストにトレースのケースを入れる", '    inputs = [case["input"] for case in plain_cases(feature)]',
     '    inputs = [case.get("input") for case in sorted(feature["cases"], key=case_order)]', "トレース: 性能テストに入れない"),
    ("本文に口の行を書かない", '"（結果で書かない分岐でも呼ぶ。段を飛ばす・違う名前で呼ぶと失敗）"] if any(is_trace(c) for c in feature["cases"]) else []),',
     '"（結果で書かない分岐でも呼ぶ。段を飛ばす・違う名前で呼ぶと失敗）"] if False else []),', "トレース: 作る"),
    ("段を飛ばした呼び出しを通す", '        "        if schedule.strayed:",', '        "        if False:",', "トレース: 一部の段にだけ口を呼ぶ実装で失敗"),
    ("段に来ずに終わった呼び出しを記録しない", '    "                    self.strayed = (who, name, self.at.get(who))",',
     '    "                    pass",', "トレース: 段の名前を違える実装で失敗"),
    ("トレースが呼ぶ入口の型の変化を見ない", "                if key in old and key not in moved and f == old[key] and trace_moved(f, ops_before, ops_now)]",
     "                if False]", "トレース: v2 で呼ぶ入口の型だけ変えたら変更"),
    ("本文の口の行に setup・after だけの入口も挙げる", '               + "・".join(f"`{name}`" for name in concurrent_operations(feature))',
     '               + "・".join(f"`{name}`" for name in traced_operations(feature))', "トレース: 作る"),
    ("トレースのキーを並べ替えない", "        return {key: canonical(value[key]) for key in sorted(value)}",
     "        return {key: canonical(value[key]) for key in value}", "トレース: v2 でキーの順だけ変えても Red テストは同じ"),
    ("トレースの無い機能にも順の強制を足す", '    traced = any(is_trace(case) for case in feature["cases"])',
     "    traced = True", "トレース: 作る"),
    # #1298: 入出力のケースの前提・後の状態
    ("前提・後の状態の検査をしない", '                    problems += check_stage(f"{at}.{SETUP}", case[SETUP], ops, bound)',
     "                    problems += []", "前提・後の状態: 入口が中間表現に無い"),
    ("空の前提・後の状態を通す", "    if not isinstance(items, list) or not items:\n        return [f\"{where}: 1 つ以上の呼び出しの配列でない\"]\n    problems = []\n    for index, item in enumerate(items):",
     "    if not isinstance(items, list):\n        return [f\"{where}: 1 つ以上の呼び出しの配列でない\"]\n    problems = []\n    for index, item in enumerate(items):",
     "前提・後の状態: setup が空の配列"),
    ("前提・後の状態の呼び出しの期待を見ない", "check_seed(at, item) if isinstance(item, dict) and SEED in item else check_call(at, item, ops, True, bound)",
     "check_seed(at, item) if isinstance(item, dict) and SEED in item else check_call(at, item, ops, False, bound)",
     "前提・後の状態: 期待も error も無い"),
    ("seed の名前の形を見ない", '    if "seed" in item and (not isinstance(name, str) or not NAME.fullmatch(name)):', "    if False:",
     "前提・後の状態: seed の名前の形"),
    ("seed の values が空でも通す", "        if not isinstance(values, dict) or not values:\n            problems.append(f\"{where}.values: 1 つ以上",
     "        if not isinstance(values, dict):\n            problems.append(f\"{where}.values: 1 つ以上", "前提・後の状態: seed の values が空"),
    ("seed の項目の名前の形を見ない", "                if not NAME.fullmatch(key):\n                    problems.append(f\"{where}.values: 項目の名前の形",
     "                if False:\n                    problems.append(f\"{where}.values: 項目の名前の形", "前提・後の状態: seed の項目の名前の形"),
    ("seed の値の型を見ない", "                if not (value is None or isinstance(value, (str, bool)) or value_fits(\"number\", value)):",
     "                if False:", "前提・後の状態: seed の値が入れ子"),
    ("seed と入口のキーの混在を通す", "    problems = keys_problem(where, item, {SEED, \"values\"})", "    problems = []",
     "前提・後の状態: seed に決まりに無いキー"),
    ("seed と同じ名前の入口を通す", "        if SEED in operation_ids:", "        if False:", "前提・後の状態: seed と同じ名前の入口"),
    ("入力の項目 seed を通す", "            if SEED in op_fields(op, \"input\"):", "            if False:", "前提・後の状態: 入力に seed の項目がある入口"),
    ("seed を書かなくても口の名前を断る", "    if seeded:\n", "    if True:\n", "前提・後の状態: seed を書かなければ同じ名前の入口を使える"),
    ("前提・後の状態で reset_state と同じ名前の入口を通す", "    elif staged and RESET in operation_ids:", "    elif False:",
     "前提・後の状態: setup を書いたケースがあるとき入口の名前 reset_state"),
    ("書かなくても reset_state と同じ名前の入口を断る", "    elif staged and RESET in operation_ids:", "    elif RESET in operation_ids:",
     "前提・後の状態: 書かなければ入口の名前 reset_state を使える"),
    ("トレースのケースに前提・後の状態のキーを通す", '                found = keys_problem(at, case, {"id", "title", TRACE}, {"qa", "ref", ALSO})',
     '                found = keys_problem(at, case, {"id", "title", TRACE}, {"qa", "ref", ALSO, SETUP, AFTER})',
     "前提・後の状態: トレースのケースの直下には書けない"),
    ("状態を空に戻さない", '        "        self.function_of(RESET)()",', '        "        pass",',
     "前提・後の状態: 正しい実装で緑"),
    ("終わったら状態を空に戻さない", '        "        self.addCleanup(self.function_of(RESET))",', '        "        pass",',
     "前提・後の状態: 正しい実装で緑"),
    ("前提を呼ばない", '        "        for call in setup:",\n        "            self.stage(call)",', '        "        for call in []:",\n        "            self.stage(call)",',
     "前提・後の状態: トレースのケースと一緒でも正しい実装で緑"),
    ("後の状態を比べない", '        "        for call in after:",\n        "            self.stage(call)",', '        "        for call in []:",\n        "            self.stage(call)",',
     "前提・後の状態: 後の状態を変えない実装で失敗"),
    ("seed の口を呼ばない", '        f"            self.function_of(SEED)(call[\\"{SEED}\\"], **call[\\"values\\"])",', '        "            pass",',
     "前提・後の状態: 文書の例の正しい実装で緑"),
    ("本体を呼ばない", '        "        self.check(given, expected)",', '        "        pass",', "前提・後の状態: 文書の例の正しい実装で緑"),
    ("前提を持たないケースにも状態の戻しを足す", "            elif is_staged(case):\n                run = (", "            elif True:\n                run = (",
     "前提・後の状態: 作る"),
    ("前提・後の状態の無い機能にも口を足す", '    staged = any(is_staged(case) for case in feature["cases"])', "    staged = True",
     "前提・後の状態: 作る"),
    ("前提・後の状態のあるトレースの機能で道具を 2 つ足す", "        *(stage_helpers(composite) if traced or staged else []),",
     "        *(stage_helpers(composite) if staged else []),\n        *(stage_helpers(composite) if traced and staged else []),",
     "前提・後の状態: トレースのケースと一緒でも作る"),
    ("本文に口の行を書かない", "if any(is_staged(c) for c in feature[\"cases\"]) else []),", "if False else []),", "前提・後の状態: 作る"),
    ("seed を書かなくても本文に seed の口を求める", "                  if seeds_used(feature) else \"\")]", "                  if True else \"\")]", "前提・後の状態: 作る"),
    ("seed を書いても本文に seed の口を求めない", "                  if seeds_used(feature) else \"\")]", "                  if False else \"\")]", "前提・後の状態: 文書の例を作る"),
    ("前提・後の状態の呼ぶ入口の型を引かない", "    return sorted({name for case in feature[\"cases\"] for name in case_operations(case)})",
     "    return sorted({name for case in feature[\"cases\"] if is_trace(case) for name in case_operations(case)})",
     "前提・後の状態: 正しい実装で緑"),
    ("v2 で前提の変化を見ない", "literal(canonical(expected)), SETUP, repr(canonical(case.get(SETUP, []))),", "literal(canonical(expected)), SETUP, \"\",",
     "前提・後の状態: v2 で既にある前提の値だけ変えたら変更"),
    ("v2 で後の状態の変化を見ない", "                AFTER, repr(canonical(case.get(AFTER, []))))", "                AFTER, \"\")",
     "前提・後の状態: v2 で後の状態を変えたら変更"),
    ("後の状態が呼ぶ入口の型の変化を機能で見ない", "               for case in feature[\"cases\"] if is_trace(case) or is_staged(case))",
     "               for case in feature[\"cases\"] if is_trace(case))", "前提・後の状態: v2 で後の状態が呼ぶ入口の型だけ変えたら変更"),
    ("後の状態が呼ぶ入口の型の変化をケースで見ない", "    if is_staged(case) and trace_shape(old, ops_before or {}) != trace_shape(case, ops_now or {}):",
     "    if False:", "前提・後の状態: v2 で後の状態が呼ぶ入口の型だけ変えたら変更"),
    ("前提・後の状態を並べ替えない", "    if isinstance(value, list):\n        return [canonical(item) for item in value]\n",
     "    if isinstance(value, list):\n        return list(value)\n", "前提・後の状態: v2 でキーの順だけ変えても Red テストは同じ"),
    # #1299: 実行ごとに変わる出力（$any・$ref・as）
    ("動的な比べ方の検査をしない", "    if bound is not None and is_dynamic_value(value):", "    if False:", "動的: 作る"),
    ("期待の検査が束ねた名前を持たない（入力・トレースにも動的を通す）", "    if bound is not None and is_dynamic_value(value):",
     "    if is_dynamic_value(value):", "動的: トレースの setup には $any を書けない"),
    ("入力にも動的な比べ方を通す", '                    problems += check_values(f"{at}.input", case["input"], fields_in)',
     '                    problems += check_values(f"{at}.input", case["input"], fields_in, bound)', "動的: input には $any を書けない"),
    ("$any の型が項目の型と違っても通す", '    if value[ANY] != field["type"]:', "    if False:", "動的: $any の型が項目の型と違う"),
    ("$any の型が決まりに無くても通す", "        if value[ANY] not in ALL_TYPES:", "        if False:", "動的: $any の型が決まりに無い"),
    ("$any と $ref の両方を通す", "    if len(value) != 1:\n        return [f\"{where}: `{ANY}` か", "    if False:\n        return [f\"{where}: `{ANY}` か",
     "動的: $any と $ref を両方書く"),
    ("$ref の形を見ない", "    found = REF_FORM.fullmatch(value[REF]) if isinstance(value[REF], str) else None\n    if not found:",
     "    found = REF_FORM.fullmatch(value[REF]) if isinstance(value[REF], str) else None\n    if False:", "動的: $ref の形"),
    ("束ねていない名前を指しても通す", "    if name not in bound:", "    if False:", "動的: $ref が束ねていない名前を指す"),
    ("指す項目が出力に無くても通す", '    if not isinstance(target, dict) or target.get("type") not in ALL_TYPES:', "    if False:",
     "動的: $ref が出力に無い項目を指す"),
    ("指す項目の型が違っても通す", '    if target["type"] != field["type"]:', "    if False:", "動的: $ref の型が項目の型と違う"),
    ("as の名前の形を見ない", "    if not isinstance(name, str) or not NAME.fullmatch(name):\n        return [f\"{where}.{AS}: 名前の形",
     "    if False:\n        return [f\"{where}.{AS}: 名前の形", "動的: as の名前の形"),
    ("error の呼び出しの as を通す", "    if \"expected\" not in call:\n        return [f\"{where}.{AS}:", "    if False:\n        return [f\"{where}.{AS}:",
     "動的: error の呼び出しは束ねられない"),
    ("as の名前の重なりを通す", "    if name in bound:\n        return [f\"{where}.{AS}:", "    if False:\n        return [f\"{where}.{AS}:", "動的: as の名前が重なる"),
    ("トレースの呼び出しにも as を通す", '({"expected", "error"} | ({AS} if bound is not None else set()))', '({"expected", "error", AS})',
     "動的: トレースの setup には as を書けない"),
    ("seed にも as を通す", "    problems = keys_problem(where, item, {SEED, \"values\"})", "    problems = keys_problem(where, item, {SEED, \"values\", AS})",
     "動的: seed には as を書けない"),
    ("トレースのケースの直下にも as を通す", '                found = keys_problem(at, case, {"id", "title", TRACE}, {"qa", "ref", ALSO})',
     '                found = keys_problem(at, case, {"id", "title", TRACE}, {"qa", "ref", ALSO, AS})', "動的: トレースのケースの直下には as を書けない"),
    ("入出力のケースの as を見ない", "                if AS in case:\n                    problems += check_binding(at, case, fields_out, bound)\n                if AFTER in case:",
     "                if False:\n                    problems += check_binding(at, case, fields_out, bound)\n                if AFTER in case:", "動的: as の名前の形"),
    ("本体の as を、後の状態を検査した後に束ねる",
     "                if AS in case:\n                    problems += check_binding(at, case, fields_out, bound)\n                if AFTER in case:\n"
     "                    problems += check_stage(f\"{at}.{AFTER}\", case[AFTER], ops, bound)\n",
     "                if AFTER in case:\n                    problems += check_stage(f\"{at}.{AFTER}\", case[AFTER], ops, bound)\n"
     "                if AS in case:\n                    problems += check_binding(at, case, fields_out, bound)\n", "動的: 作る"),
    ("後の状態の検査をしない", '                    problems += check_stage(f"{at}.{AFTER}", case[AFTER], ops, bound)',
     "                    problems += []", "前提・後の状態: 後の期待が型に反する"),
    ("呼び出しの as を、期待を見る前に束ねる",
     "        if (\"expected\" in call) == (\"error\" in call):\n            problems.append(f\"{where}: expected と error のちょうど片方だけを書く\")\n"
     "        elif \"expected\" in call:\n            problems += check_values(f\"{where}.expected\", call[\"expected\"], op_fields(op, \"output\"), bound)",
     "        if isinstance(call.get(AS), str) and bound is not None:\n            bound.setdefault(call[AS], op_fields(op, \"output\"))\n"
     "        if (\"expected\" in call) == (\"error\" in call):\n            problems.append(f\"{where}: expected と error のちょうど片方だけを書く\")\n"
     "        elif \"expected\" in call:\n            problems += check_values(f\"{where}.expected\", call[\"expected\"], op_fields(op, \"output\"), bound)",
     "動的: $ref が自分自身を指す"),
    ("動的の無い機能にも動的の道具を足す", '    dynamic = any(is_dynamic(case) for case in feature["cases"])', "    dynamic = True", "動的: 作る"),
    ("null を許す項目を持たない動的な機能に NULLABLE を足さない", "] if allow_null or dynamic or composite else []),", "] if allow_null else []),", "動的: 作る"),
    ("動的なケースを動的に比べない", "            if is_dynamic(case):\n                run = (f\"        self.dynamic(",
     "            if False:\n                run = (f\"        self.dynamic(", "動的: 文書の実装の例で緑（URN は呼ぶたびに違う）"),
    ("本体の as を渡さない", "{canonical(case.get(AFTER, []))!r}, {case.get(AS)!r})\")", "{canonical(case.get(AFTER, []))!r}, None)\")",
     "動的: 文書の実装の例で緑（URN は呼ぶたびに違う）"),
    ("前提・後の状態の呼び出しの動的を数えない", "    calls = [case] + [item for key in (SETUP, AFTER) for item in case.get(key, []) if SEED not in item]",
     "    calls = [case]", "動的: 後の呼び出しだけが動的なケースも動的に比べる"),
    ("as を動的と数えない", "    return any(AS in call or any(contains_dynamic(v)", "    return any(any(contains_dynamic(v)", "動的: as だけを書いたケースも動的に作る"),
    ("$any の型を見ない", '        "                good, shown = nullish or type_fits(want[ANY], got), f\\"型 {want[ANY]}\\"",',
     '        "                good, shown = True, f\\"型 {want[ANY]}\\"",', "動的: 型の違う値を返す実装で失敗"),
    ("null を許さない項目の null も型を見ない", '        "            nullish = got is None and name in allow",', '        "            nullish = got is None",',
     "動的: null を許さない項目が null なら失敗"),
    ("null を許す項目の null も型を見る", '        "            nullish = got is None and name in allow",', '        "            nullish = False",',
     "動的: null を許す項目の null は型を見ない"),
    ("$ref の同一性を見ない", '        "                good = got == env[bound][item] and (nullish or type_fits(types.get(name), got))",',
     '        "                good = (nullish or type_fits(types.get(name), got))",', "動的: 前に返った値と違う値を返す実装で失敗"),
    ("$ref の指す項目の型を見ない", '        "                good = got == env[bound][item] and (nullish or type_fits(types.get(name), got))",',
     '        "                good = got == env[bound][item]",', "動的: 版が真偽値の実装で $ref が落ちる（等しいが型が違う）"),
    ("動的でない項目の型を見ない", '        "                good, shown = got == want and (nullish or type_fits(types.get(name), got)), repr(want)",',
     '        "                good, shown = got == want, repr(want)",', "動的: 真偽値を integer の項目に返す実装で失敗"),
    ("動的でない項目の等しさを見ない", '        "                good, shown = got == want and (nullish or type_fits(types.get(name), got)), repr(want)",',
     '        "                good, shown = (nullish or type_fits(types.get(name), got)), repr(want)",', "動的: 動的でない項目は等しさで比べる"),
    ("出力の項目の数を見ない", '\n        "        if not isinstance(actual, dict) or actual.keys() != expected.keys():",',
     '\n        "        if not isinstance(actual, dict):",', "動的: 期待に無い項目を返す実装で失敗"),
    ("合わなくても失敗にしない", '        "        if problem is not None:",', '        "        if False:",', "動的: 型の違う値を返す実装で失敗"),
    ("後の呼び出しの as を束ねない", "        f\"            env[call[AS]] = {'copy.deepcopy' if composite else 'dict'}(actual)\",", '        "            pass",', "動的: 文書の実装の例で緑（URN は呼ぶたびに違う）"),
    ("本体の as を束ねない", "        f\"            env[bind] = {'copy.deepcopy' if composite else 'dict'}(actual)\",", '        "            pass",', "動的: 文書の実装の例で緑（URN は呼ぶたびに違う）"),
    ("前提・後の状態が無くても状態を空に戻す", '        "        if setup or after:",', '        "        if True:",',
     "動的: 状態を空に戻す関数は前提・後の状態を持つケースだけが求める"),
    ("前提・後の状態があっても状態を空に戻さない", '        "        if setup or after:",', '        "        if False:",',
     "動的: 状態を空に戻す関数は前提・後の状態を持つケースだけが求める"),
    ("動的なケースの前提を呼ばない", '        "        for call in setup:",\n        "            self.dynamic_stage(call, env)",',
     '        "        for call in []:",\n        "            self.dynamic_stage(call, env)",', "動的: 文書の実装の例で緑（URN は呼ぶたびに違う）"),
    ("動的なケースの後の状態を比べない", '        "        for call in after:",\n        "            self.dynamic_stage(call, env)",',
     '        "        for call in []:",\n        "            self.dynamic_stage(call, env)",', "動的: 後の状態の $ref が、本体で束ねた値と比べる"),
    ("動的なケースの本体を比べない", '        "        self.agree(f\\"{OPERATION}({given!r})\\", OUTPUT_TYPES, NULLABLE, actual, expected, env)",',
     '        "        pass",', "動的: 型の違う値を返す実装で失敗"),
    ("束ねる結果を写さない（後の呼び出し）", "        f\"            env[call[AS]] = {'copy.deepcopy' if composite else 'dict'}(actual)\",", '        "            env[call[AS]] = actual",',
     "動的: 束ねた結果は写す（実装が返した辞書を後で書き換えても $ref は返った時点の値と比べる）"),
    ("束ねる結果を写さない（本体）", "        f\"            env[bind] = {'copy.deepcopy' if composite else 'dict'}(actual)\",", '        "            env[bind] = actual",',
     "動的: 束ねた結果は写す（実装が返した辞書を後で書き換えても $ref は返った時点の値と比べる）"),
    ("$ref の指した値が null でないのに null を通す", '        "                good = got == env[bound][item] and (nullish or type_fits(types.get(name), got))",',
     '        "                good = nullish or (got == env[bound][item] and type_fits(types.get(name), got))",',
     "動的: $ref の指した値が null でないのに null を返す実装で失敗"),
    ("動的なケースの前提の失敗を期待しない",
     '        "        expected = call[\\"expected\\"] if \\"expected\\" in call else {\\"error\\": call[\\"error\\"]}",\n        "        self.agree(f\\"{call[\'operation\']}',
     '        "        expected = call.get(\\"expected\\", {})",\n        "        self.agree(f\\"{call[\'operation\']}',
     "動的: 動的なケースの前提に失敗を期待する呼び出しを書ける"),
    ("本体の as を、本体の期待を見る前に束ねる", '                if "input" in case:\n                    problems += check_values(f"{at}.input", case["input"], fields_in)\n',
     '                if isinstance(case.get(AS), str) and "expected" in case:\n                    bound.setdefault(case[AS], fields_out)\n'
     '                if "input" in case:\n                    problems += check_values(f"{at}.input", case["input"], fields_in)\n',
     "動的: $ref が本体の自分自身を指す"),
    ("動的なケースの seed を呼ばない", '        "            self.function_of(SEED)(call[SEED], **call[\\"values\\"])",', '        "            pass",',
     "動的: seed を書いた動的なケースは、前提の seed を呼ぶ実装で緑"),
    # #1300: 配列と入れ子のオブジェクト
    ("配列の items の中を見ない", '        problems += check_field(f"{at}.items", field["items"])\n', "        pass\n", "配列: 入れ子の型が決まりに無い"),
    ("オブジェクトの properties の中を見ない", '        problems += check_fields(f"{at}.properties", field["properties"], True, False)\n', "        pass\n",
     "配列: 入れ子の項目名の形"),
    ("空の properties を許す", 'check_fields(f"{at}.properties", field["properties"], True, False)', 'check_fields(f"{at}.properties", field["properties"], False, False)',
     "配列: properties が空"),
    ("unordered に true 以外を許す", "    for key in (NULLABLE, UNORDERED):\n", "    for key in (NULLABLE,):\n", "配列: unordered は true だけ"),
    ("オブジェクトに unordered を許す", 'required, optional = {"type", "properties"}, {NULLABLE}', 'required, optional = {"type", "properties"}, {NULLABLE, UNORDERED}',
     "配列: unordered はオブジェクトに書けない"),
    ("文字列に unordered を許す", 'required, optional = {"type"}, {"enum", NULLABLE}', 'required, optional = {"type"}, {"enum", NULLABLE, UNORDERED}',
     "配列: unordered は文字列に書けない"),
    ("配列に enum を許す", 'required, optional = {"type", "items"}, {NULLABLE, UNORDERED}', 'required, optional = {"type", "items"}, {"enum", NULLABLE, UNORDERED}',
     "配列: 配列に enum は書けない"),
    ("文字列に items を許す", 'required, optional = {"type"}, {"enum", NULLABLE}', 'required, optional = {"type"}, {"enum", NULLABLE, "items"}',
     "配列: 文字列に items は書けない"),
    ("items を必須にしない", 'required, optional = {"type", "items"}, {NULLABLE, UNORDERED}', 'required, optional = {"type"}, {"items", NULLABLE, UNORDERED}',
     "配列: items が無い"),
    ("パスの変数に配列を許す", "        if name in fields and is_composite(fields[name]):", "        if False:", "配列: 配列はパスの変数にできない"),
    ("配列の要素の値を見ない", '            problems += check_value(f"{where}[{index}]", field["items"], item, bound, inner)\n', "            pass\n",
     "配列: 期待の要素の型が違う"),
    ("配列でない値を通す", '        if not isinstance(value, list):\n            return [f"{where}: 型 array でない', '        if False:\n            return [f"{where}: 型 array でない',
     "配列: 期待の配列が配列でない"),
    ("オブジェクトでない値を通す", '        if not isinstance(value, dict):\n            return [f"{where}: 型 object でない', '        if False:\n            return [f"{where}: 型 object でない',
     "配列: 期待のオブジェクトがオブジェクトでない"),
    ("オブジェクトの中の項目を見ない", '        return check_values(where, value, field["properties"], bound, unordered)\n', "        return []\n",
     "配列: 期待のオブジェクトに項目が足りない"),
    ("順を問わない配列の中の動的を許す", "    if bound is not None and is_dynamic_value(value):\n        if unordered:", "    if bound is not None and is_dynamic_value(value):\n        if False:",
     "配列: 順を問わない配列の要素の中には $any を書けない"),
    ("順を問わない配列の中の入れ子で順を問わないことを引き継がない", "        inner = unordered or field.get(UNORDERED) is True\n", "        inner = field.get(UNORDERED) is True\n",
     "配列: 順を問わない配列の中の順を問う配列の要素にも $any は書けない"),
    ("オブジェクトの中で順を問わないことを引き継がない", '        return check_values(where, value, field["properties"], bound, unordered)\n', '        return check_values(where, value, field["properties"], bound)\n',
     "配列: 順を問わない配列の要素の中の入れ子にも $any は書けない"),
    ("形の違う $ref を通す", "    if is_composite(field) and shape_of(target) != shape_of(field):", "    if False:", "配列: $ref が指す項目と形が違う"),
    ("配列の形に要素を入れない", '        return ("array", shape_of(field["items"]))', '        return "array"', "配列: $ref が指す項目と形が違う"),
    ("オブジェクトの形に項目を入れない", '        return ("object", tuple((name, shape_of(field["properties"][name])) for name in sorted(field["properties"])))', '        return "object"',
     "配列: $ref が指す項目と、中の項目の型が違う形"),
    ("$any の array を決まりに無い型とする", "        if value[ANY] not in ALL_TYPES:", "        if value[ANY] not in TYPES:", "配列: $any の array は中の値を見ない"),
    ("動的を入れ子の中で数えない", "    if isinstance(value, dict):\n        return any(contains_dynamic(item) for item in value.values())\n    return isinstance(value, list) and any(contains_dynamic(item) for item in value)\n",
     "    return False\n", "配列: 作る"),
    ("OpenAPI の配列に items を書かない", 'out = {"type": "array", "items": schema_of(field["items"])}', 'out = {"type": "array"}', "配列: 作る"),
    ("OpenAPI のオブジェクトに項目を書かない", 'out = object_schema(field["properties"])', 'out = {"type": "object"}', "配列: 作る"),
    ("types.py の配列を list にしない", '''base = f"list[{py_type(field['items'], name + '_Item', nested)}]"''', 'base = "list"', "配列: 作る"),
    ("types.py に入れ子の型を書かない", '        nested += typed_dict(name, field["properties"])\n', "        pass\n", "配列: 作る"),
    ("Red テストの型の記述が順を問う印を持たない", "        if field.get(UNORDERED) is True:\n            out[UNORDERED] = True\n", "        if False:\n            out[UNORDERED] = True\n",
     "配列: 順を問わない配列は並びが違う実装でも緑"),
    ("Red テストの型の記述が nullable を持たない", "        out[NULLABLE] = True\n    return out\n", "        pass\n    return out\n", "配列: 要素の nullable は null の要素を許す"),
    ("Red テストの出力の型を名前のままにする", "types = {name: spec_of(field) if is_composite(field) else field[\"type\"] for name, field in op[\"output\"].items()}",
     "types = {name: field[\"type\"] for name, field in op[\"output\"].items()}", "配列: 作る"),
    ("配列を返す入口を呼ぶだけの機能に配列の道具を足さない", "    called = [op] + [ops[name] for name in traced_operations(feature)] if (traced or staged) and ops else [op]\n",
     "    called = [op]\n", "配列: 後の状態で配列を返す入口を呼ぶ機能（自分の出力は配列を持たない）も中まで比べる"),
    ("配列を持たない機能に配列の道具を足す", "    composite = any(is_composite(field) for one in called for field in one[\"output\"].values())\n",
     "    composite = True\n", "配列: 作る"),
    ("shape_fits が配列の要素を見ない", '    "        return isinstance(value, list) and all(shape_fits(spec[\\"items\\"], item) for item in value)",\n',
     '    "        return isinstance(value, list)",\n', "配列: $any の array は中の型まで見る（要素の題が整数なら落ちる）"),
    ("shape_fits がオブジェクトの項目の集合を見ない", '    "        return (isinstance(value, dict) and value.keys() == spec[\\"properties\\"].keys()",\n',
     '    "        return (isinstance(value, dict) and True",\n', "配列: $any の array は余る項目も落とす"),
    ("shape_fits がオブジェクトの項目の足りなさを見ない", '    "        return (isinstance(value, dict) and value.keys() == spec[\\"properties\\"].keys()",\n',
     '    "        return (isinstance(value, dict) and value.keys() <= spec[\\"properties\\"].keys()",\n', "配列: $any の array は足りない項目も落とす"),
    ("束ねた配列を浅く写す（後の呼び出し）", "        f\"            env[call[AS]] = {'copy.deepcopy' if composite else 'dict'}(actual)\",",
     '        "            env[call[AS]] = dict(actual)",', "配列: 前提で束ねた配列を実装が後で書き換えても $ref は返った時点の値と比べる"),
    ("束ねた結果を 1 段しか写さない（後の呼び出し）", "        f\"            env[call[AS]] = {'copy.deepcopy' if composite else 'dict'}(actual)\",",
     "        f\"            env[call[AS]] = {'copy.copy' if composite else 'dict'}(actual)\",", "配列: 束ねた配列の要素を実装が後で書き換えても $ref は返った時点の値と比べる"),
    ("動的な機能に配列・入れ子が無くても copy を読み込む", '*(["import copy"] if composite and dynamic else []),', '*(["import copy"] if dynamic else []),', "動的: 作る"),
    ("束ねた配列を浅く写す（本体）", "        f\"            env[bind] = {'copy.deepcopy' if composite else 'dict'}(actual)\",",
     '        "            env[bind] = dict(actual)",', "配列: 束ねた配列を実装が後で書き換えても $ref は返った時点の値と比べる"),
    ("shape_fits が null を許さない", '    f"        return bool(spec.get({NULLABLE!r}))",\n', '    "        return False",\n',
     "配列: $any の array は null の要素も形に合う（要素が nullable）"),
    ("$any を形で見ない", '    "        return shape_fits(spec, got)",\n', '    "        return True",\n', "配列: 入れ子の $any の型が違う実装で失敗"),
    ("$ref を値で比べない", '    "        return matches(spec, env[bound][item], got, env)",\n', '    "        return shape_fits(spec, got)",\n',
     "配列: $ref が指した配列と違う配列を返す実装で失敗"),
    ("null どうしでなくても通す", '    f"        return want is None and got is None and bool(spec.get({NULLABLE!r}))",\n', '    "        return True",\n',
     "配列: 要素の nullable は null 以外の型の違う値を許さない"),
    ("配列の長さを見ない", '    "        if not (isinstance(want, list) and isinstance(got, list)) or len(want) != len(got):",\n',
     '    "        if not (isinstance(want, list) and isinstance(got, list)):",\n', "配列: 順を問う配列の要素が足りない実装で失敗"),
    ("配列が配列かを見ない", '    "        if not (isinstance(want, list) and isinstance(got, list)) or len(want) != len(got):",\n',
     '    "        if len(want) != len(got):",\n', "配列: 配列でない値を返す実装で失敗"),
    ("順を問う配列を順を問わずに比べる", '    f"        if spec.get({UNORDERED!r}):",\n', '    "        if True:",\n', "配列: 順を問う配列の並びが違う実装で失敗"),
    ("順を問わない配列を順で比べる", '    f"        if spec.get({UNORDERED!r}):",\n', '    "        if False:",\n', "配列: 順を問わない配列は並びが違う実装でも緑"),
    ("順を問わない配列で同じ要素を二度数える", '    "                del rest[found]",\n', '    "                pass",\n', "配列: 順を問わない配列は同じ要素を二度数えない"),
    ("順を問わない配列で要素が無くても通す", '    "                if found is None:",\n    "                    return False",\n',
     '    "                if found is None:",\n    "                    continue",\n', "配列: 順を問わない配列は同じ数でも別の要素なら失敗"),
    ("オブジェクトの項目の集合を見ない", '    "        if not (isinstance(want, dict) and isinstance(got, dict)) or not want.keys() == got.keys() == props.keys():",\n',
     '    "        if not (isinstance(want, dict) and isinstance(got, dict)):",\n', "配列: 入れ子のオブジェクトに余る項目がある実装で失敗"),
    ("入れ子の値の型を見ない", '    "    return got == want and type_fits(kind, got)",\n', '    "    return got == want",\n',
     "配列: 入れ子の項目の型が違う（4.0 は integer でない）実装で失敗"),
    ("composite の reason が型の名前を型の記述にしない", '            "            if isinstance(spec, str):",\n', '            "            if False:",\n',
     "配列: 文書の実装の例で緑（tags の並びは返すたびに違ってよい）"),
    ("composite の reason が項目の集合を見ない", '            "        if not isinstance(actual, dict) or actual.keys() != expected.keys():",\n',
     '            "        if not isinstance(actual, dict):",\n', "配列: 出力に余る項目がある実装で失敗"),
    ("composite の fits が等しさで比べる", '            "        return self.reason(TRACE_TYPES[operation], TRACE_NULLABLE[operation], actual, expected, {}) is None",\n',
     '            "        return actual == expected",\n', "配列: 前提・後の状態だけのケースは、順を問わない配列の並びが違う実装でも緑"),
    ("composite の check が等しさで比べる", '''actual, expected, {{}})"] if composite else [''', '''actual, expected, {{}})"] if False else [''',
     "配列: 前提・後の状態だけのケースは、順を問わない配列の並びが違う実装でも緑"),
    ("配列を持たない機能の道具の定数を足さない", '*([f"ANY = {ANY!r}", f"REF = {REF!r}"] if dynamic or composite else []),', '*([f"ANY = {ANY!r}", f"REF = {REF!r}"] if dynamic else []),',
     "配列: 動的を 1 つも書かない機能も中まで比べる（並びの違う順を問わない配列で緑）"),
    ("配列を返す入口の型を項目名の順に並べない", 'canonical(output_types(ops[name])) if any(is_composite(field) for field in ops[name]["output"].values()) else output_types(ops[name])',
     "output_types(ops[name])", "配列: v2 でキーの順だけ変えても Red テストは同じ"),
    ("v2 で配列の中の型の広げを広げと読む", '    return isinstance(was, str) and isinstance(now, str) and (was, now) in WIDENED', '    return (was, now) in WIDENED if isinstance(was, str) else True',
     "配列: v2 で配列の項目の中の型を広げたら変更"),
    # #876: まとめた本文（--bundle）と依存の連鎖（depends）
    ("まとめない", "        if len(group) == 1:\n", "        if True:\n", "まとめた本文"),
    ("機能の一覧をタスクリストにする", 'f"- `{c.feature[\'id\']}` {cell(', 'f"- [ ] `{c.feature[\'id\']}` {cell(', "まとめた本文"),
    ("部分に 1 行目の印を残す", "{bodies[fid].split(chr(10), 1)[1]}", "{bodies[fid]}", "まとめた本文"),
    ("依存を書かない", '        if depends:\n            entry["depends"] = depends', '        if False:\n            entry["depends"] = depends',
     "依存の連鎖"),
    ("依存の向きを逆にする", 'found[at].setdefault(fid, []).append(', "found[index].setdefault(caller, []).append(", "依存の連鎖"),
    ("組の中の依存も数える", "if at is not None and at != index and", "if at is not None and", "まとめた組の依存"),
    ("まとめた組の循環を見ない", "    loops = cycles(groups)\n", "    loops = []\n", "まとめると依存が循環する"),
    # #1347: 依存を Red テストの呼び出しから引く・循環で止まる・土台の本文
    ("Red テストの呼び出しを依存に数えない", "                for where, name in case_calls(case):", "                for where, name in []:",
     "依存: 前提・後の状態の呼び出しから引く"),
    ("後の状態を依存に数えない", 'return [(key, item["operation"]) for key in (SETUP, AFTER) for item', 'return [(key, item["operation"]) for key in (SETUP,) for item',
     "依存: 前提・後の状態の呼び出しから引く"),
    ("トレースの前提を依存に数えない", '[("trace.setup", call["operation"]) for call in trace.get("setup", [])]', "[]",
     "依存: トレースの呼び出しから引く"),
    ("呼び出しの依存を足さない", "                    if target is not None and owner[target] != index:",
     "                    if target is not None and owner[target] != index and False:", "依存: 文書の例"),
    ("この版で本文を作らない機能の入口にも依存する", "                    target = entry.get(name)",
     '                    target = entry.get(name) or {"get_stock": "F-005"}.get(name)', "依存: この版で本文を作らない機能には依存しない"),
    ("中間表現の循環で止めない", "    if code:\n        # 中間表現の機能どうしの循環", "    if False:\n        # 中間表現の機能どうしの循環",
     "依存: 循環すると止まり、組を名指す"),
    ("中間表現の循環をまとめ方の誤りと言う", "    if bundled and not spec_loops:", "    if bundled:",
     "依存: まとめても残る中間表現の循環は 1"),
    ("循環ごとでなく中間表現の全体で決める", "        if any(len({owner[members[i].feature[\"id\"]] for i in inner}) > 1 for inner in cycles([[c] for c in members])):",
     "        if cycles([[c] for c in changes]):", "依存: まとめ方だけの循環は、ほかの中間表現の循環をまとめて解いていれば 2"),
    ("循環の理由を名指ししない", '                    lines += [f"  {group_label(groups[at])} → {target}: {reason}" for reason in reasons[at][target]]',
     "                    lines += []", "依存: 循環すると依存を作ったケースを名指す"),
    ("循環の解き方を出さない", '    lines.append("解き方: ', '    lines.append("ほかに: ', "依存: 循環の解き方を出す"),
    ("組の中の循環も数える", "        if len(loop) > 1:\n            found.append(loop)", "        if len(loop) > 0:\n            found.append(loop)",
     "依存: 前提・後の状態の呼び出しから引く"),
    ("土台の本文を作らない", "    if foundation:\n        issues[FOUNDATION_FILE] = foundation_body(loaded)",
     "    if False:\n        issues[FOUNDATION_FILE] = foundation_body(loaded)", "土台: 作る"),
    ("土台への依存を足さない", "            depends = sorted(depends + [FOUNDATION_ID])", "            depends = depends", "土台: 依存"),
    ("土台で作る seed を選ばない", 'shared = [name for name, use in seeds.items() if use["cases"] * denominator >= total * numerator]',
     "shared = []", "土台: 多くのケースが使う seed は土台で作る"),
    ("seed を使うケースを数えない", '                found[name]["cases"] += 1', '                found[name]["cases"] += 0', "土台: 作る"),
    ("口の無い中間表現にも口を書く", "    if reset or seeds:\n", "    if True:\n", "土台: 口の無い中間表現"),
    ("v2 でも --foundation を受け付ける", "        if found and number != 1:", "        if False:", "土台: v2 では使えない"),
    ("--foundation の版を条件 1 の後で見る", "    if args.foundation:\n        # 一から作る案件の土台は最初の版で作る", "    if False:\n        # 一から作る案件の土台は最初の版で作る",
     "土台: v2 では条件 1 より先に 2"),
    ("--check・--red-check と --foundation を受け付ける", "    if args.foundation and (args.check or args.red_check):", "    if False:",
     "土台: --check と一緒に使えない"),
    ("変化の揃いを見ない", "        elif len({by_id[i].kind for i in ids}) != 1:", "        elif False:", "まとめる機能の変化が揃わない"),
    ("本文を作らない機能もまとめる", "absent = [i for i in ids if i not in by_id]", "absent = []", "まとめる機能が無い"),
    ("1 件のまとめを受け付ける", "        if len(ids) < 2:", "        if False:", "まとめる機能が 1 件"),
    ("まとめる機能の重複を見ない", "        if len(set(ids)) != len(ids) or seen & set(ids):", "        if False:", "まとめる機能の重複"),
    ("まとめ方の形の誤りで前の本文を消さない", "        return fail(repo, writing, 2, [problem])", "        return 2", "まとめる機能が 1 件"),
    ("--check でもまとめ方を受け付ける", "    if args.bundle and (args.check or args.red_check):", "    if False:",
     "まとめるのは --check と一緒に使えない"),
    # #874: 仕様の基準コミット
    ("基準コミットの行を本文に書かない", '        f"- 変化: {kind_text}",\n        base_line,\n', '        f"- 変化: {kind_text}",\n',
     "基準コミット: 変更と撤去の本文"),
    ("基準コミットにコミットでなく木の名前を書く", '"--format=%H%n%cI", "HEAD"', '"--format=%T%n%cI", "HEAD"',
     "基準コミット: 追加の本文"),
    ("基準コミットに日時を書かない", 'f"{BASE_COMMIT}`{found[0]}`（コミットの日時 {found[1]}。', 'f"{BASE_COMMIT}`{found[0]}`（',
     "基準コミット: 追加の本文"),
    ("git を起動できなければ止める", "    except OSError as exc:\n        reason = f\"git を起動できない",
     "    except ValueError as exc:\n        reason = f\"git を起動できない", "基準コミット: git を起動できない"),
    ("コミットの無いリポジトリで HEAD を信じる", "if len(found) >= 2 and COMMIT_ID.fullmatch(found[0]) and found[1]:", "if True:",
     "基準コミット: コミットが無い"),
    ("git の作業ツリーでないことを見ない", "        if code != 0 or inside.strip() != \"true\":\n            reason = \"正本リポジトリが git の作業ツリーでない\"",
     "        if False:\n            reason = \"正本リポジトリが git の作業ツリーでない\"", "基準コミット: git の作業ツリーでない"),
    ("根でない正本で外側の HEAD を書く", "        elif cdup.strip():", "        elif False:",
     "基準コミット: git の作業ツリーの根でない"),
    ("GIT_DIR を外さずに git を呼ぶ", "proc = versions.run_git(repo, *args)",
     "proc = subprocess.run([\"git\", \"-C\", str(repo), *args], capture_output=True)", "基準コミット: GIT_DIR が別を指す"),
    ("記録していない理由を書かない", 'f"{BASE_COMMIT}{BASE_UNRECORDED}（{reason}）——', 'f"{BASE_COMMIT}{BASE_UNRECORDED}——',
     "基準コミット: コミットが無い"),
    ("記録していないことを出力で知らせない", "    if unrecorded:\n", "    if False:\n", "基準コミット: git の作業ツリーでない"),
    # #852: 性能の要求
    # #875: 仮回答（--provisional）
    ("仮回答の行を書かない", "    if held:\n        lines.append(f\"{PROVISIONAL_LINE}\"", "    if False:\n        lines.append(f\"{PROVISIONAL_LINE}\"",
     "--provisional で暫定反映を指す"),
    ("受入基準の表に暫定の印を付けない", '"・".join(no + (PROVISIONAL_CELL if no in held else "") for no',
     '"・".join(no for no', "--provisional で暫定反映を指す"),
    ("確定の No にも暫定の印を付ける", '(PROVISIONAL_CELL if no in held else "")', "PROVISIONAL_CELL",
     "--provisional で暫定反映を指す"),
    ("機能の qa を仮回答の行に数えない", '    refs = set(feature["qa"]) | {no for _, case in rows',
     '    refs = set() | {no for _, case in rows', "--provisional で暫定反映を機能だけが指す"),
    ("--provisional でも指していない暫定の行を見ない", "            if uncited:", "            if False:",
     "--provisional でも指していない暫定反映は止める"),
    ("--provisional を読まない", "load(repo, args.upto, args.provisional)", "load(repo, args.upto, False)",
     "--provisional で暫定反映を指す"),
    ("--provisional でも暫定の行を qa から指せない", "!= qa.DONE and not (provisional and qa.is_provisional(answered[no])):",
     "!= qa.DONE:", "--provisional で暫定反映を指す"),
    ("前の版の判定に --provisional を当てない", "    unsettled = unsettled_qa(rendered, loaded.provisional)\n",
     "    unsettled = unsettled_qa(rendered)\n", "--provisional で前の版の暫定反映を確定する"),
    ("前の版の中間表現に --provisional を当てない", "read_whole(rendered, gate=False, provisional=loaded.provisional)",
     "read_whole(rendered, gate=False)", "--provisional で前の版の暫定反映を確定する"),
    ("前の版の指されない暫定の行を見ない", "qa.is_provisional(row) and no in cited)", "qa.is_provisional(row))",
     "--provisional でも前の版の指されない暫定反映は崩れ"),
    ("撤去の本文にも印を付ける", "    held = [] if change.kind == REMOVE else sorted(", "    held = [] if False else sorted(",
     "--provisional の撤去の本文に印を付けない"),
    # #1984: Issue に効かない暫定の行（provisional_unaffecting）
    ("挙げた行も指されない行に数える", "no not in cited and no not in unaffecting(ir)]", "no not in cited]",
     "--provisional で Issue に効かない暫定の行を挙げる"),
    ("provisional_unaffecting を決まりに無いキーとして拒む", '{"impl_module", EXCLUDED, UNAFFECTING})', '{"impl_module", EXCLUDED})',
     "--provisional で Issue に効かない暫定の行を挙げる"),
    ("Issue に効かない暫定の行を出力で名指ししない", "    if unaffected:\n", "    if False:\n",
     "--provisional で Issue に効かない暫定の行を挙げる"),
    ("provisional_unaffecting の形を見ない", "        problems += check_unaffecting(ir[UNAFFECTING])\n", "        pass\n",
     "Issue に効かない暫定の行: 配列でない"),
    ("挙げた No の重複を見ない", "            if no in seen:\n                problems.append(f\"{at}.qa: {no} を 2 度挙げた\")",
     "            if False:\n                problems.append(f\"{at}.qa: {no} を 2 度挙げた\")", "Issue に効かない暫定の行: 同じ No を 2 度"),
    ("挙げた理由の形を見ない", "        if not one_line(item[\"reason\"]):\n            problems.append(f\"{at}.reason: Issue に",
     "        if False:\n            problems.append(f\"{at}.reason: Issue に", "Issue に効かない暫定の行: 理由が 2 行"),
    ("挙げた No の形を見ない", "        if not isinstance(no, str) or not (qa.is_internal_number(no) or qa.NUMBER.fullmatch(no)):\n            problems.append(f\"{at}.qa:",
     "        if False:\n            problems.append(f\"{at}.qa:", "Issue に効かない暫定の行: No の形に反する"),
    ("挙げた No を表と中間表現に照らさない", "            problems = unaffecting_problems(ir, answered)\n", "            problems = []\n",
     "Issue に効かない暫定の行: 表に無い No"),
    ("挙げた No の状態を見ない", "        elif not qa.is_provisional(answered[no]):\n", "        elif False:\n",
     "Issue に効かない暫定の行: 確かめた行を挙げる"),
    ("挙げた No を機能が指すかを見ない", "        elif no in cited:\n            problems.append(f\"{at}: {no} を機能", "        elif False:\n            problems.append(f\"{at}: {no} を機能",
     "Issue に効かない暫定の行: 機能が指す行を挙げる"),
    ("前の版が挙げた暫定の行を崩れに数える", " | unaffecting_loosely(rendered.get(IR_PATH))) if provisional", ") if provisional",
     "--provisional で前の版が挙げた暫定の行を確定する"),
    ("前の版のキーの要素の形を見ずに読む", "for item in listed if isinstance(item, dict) and isinstance(item.get(\"qa\"), str)",
     "for item in listed if isinstance(item.get(\"qa\"), str)", "前の版のキーが形に反すれば止める"),
    ("前の版を旗で作ったときの案内を出さない", "            if not loaded.provisional and not unsettled_qa(rendered, provisional=True):",
     "            if False:", "前の版を --provisional で作ったときの案内"),
    ("前の版の暫定の行が残れば必ず旗の案内を出す", "            if not loaded.provisional and not unsettled_qa(rendered, provisional=True):",
     "            if not loaded.provisional:", "前の版を作れていないときは旗の案内を出さない"),
    ("仮回答の本文を出力で名指ししない", "    if marked:\n", "    if False:\n", "--provisional で暫定反映を指す"),
    ("性能予算に数字を写さない", "    if not rows:\n        return [NO_PERFORMANCE_BUDGET]", "    if True:\n        return [NO_PERFORMANCE_BUDGET]",
     "性能の要求: 行があれば性能テストと予算"),
    ("nfr を決まりに無いキーとして拒む", "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})", "{CALLED_BY, OUT_OF_SCOPE, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})",
     "性能の要求: 行があれば性能テストと予算"),
    ("性能テストを作らない", "        if rows:\n            files[f\"{PERF_DIR}/", "        if False:\n            files[f\"{PERF_DIR}/",
     "性能の要求: 行があれば性能テストと予算"),
    ("性能テストが実装の無いことを失敗にしない", '        MISSING_FAIL,\n        "        took = []",',
     '        "            return [0.0]",\n        "        took = []",', "性能の要求: 行があれば性能テストと予算"),
    ("性能テストが実装を呼ばない", '"            function(**given)",', '"            pass",', "性能の要求: 性能テストが上限と比べる"),
    ("性能テストが指標を 0 で出す", '"    return ordered[rank - 1]",', '"    return 0.0",',
     "性能の要求: 性能テストが上限と比べる"),
    ("nfr の検査を呼ばない", "        if NFR in feature:\n            problems += check_nfr", "        if False:\n            problems += check_nfr",
     "性能の要求: 行が無い"),
    ("表の見出しを見ない", "    if header != list(NFR_COLUMNS):", "    if False:", "性能の要求: 見出しが違う"),
    ("行の数を見ない", "        if len(rows) != 1:", "        if not rows:", "性能の要求: 同じ No が 2 行"),
    ("指標を見ない", '    if row.get("指標") not in METRICS:', "    if False:", "性能の要求: 性能でない行を指す"),
    ("上限が 0 を許す", "or float(limit) <= 0:", "or float(limit) < 0:", "性能の要求: 上限が 0"),
    ("上限の先頭の 0 を許す", 'LIMIT = re.compile(r"(0|[1-9]', 'LIMIT = re.compile(r"([0-9]', "性能の要求: 上限の先頭に 0"),
    ("上限の桁を数えない", "[1-9][0-9]{0,8})", "[1-9][0-9]*)", "性能の要求: 上限の桁が多い"),
    ("表の名前の綴りを見ない", " or path.name not in {child.name for child in path.parent.iterdir()}:", ":",
     "性能の要求: 表の名前の綴りが違う"),
    ("上限の形を見ない", "    if not LIMIT.fullmatch(limit) or float(limit) <= 0:", "    if False:", "性能の要求: 上限が数でない"),
    ("単位を見ない", '    if row.get("単位") != NFR_UNIT:', "    if False:", "性能の要求: 単位が ms でない"),
    ("根拠を見ない", '    for name in ("対象", "条件", "根拠"):', '    for name in ("対象", "条件"):', "性能の要求: 根拠が空"),
    ("列の数を見ない", "    if width != len(NFR_COLUMNS):", "    if False:", "性能の要求: 列が多い"),
    ("No の形を見ない", "for no in refs if not isinstance(no, str) or not NFR_ID.fullmatch(no)]", "for no in refs if False]",
     "性能の要求: No の形"),
    ("残った性能テストを数えない", '(PERF_DIR, "perf_*.py")', '(PERF_DIR, "none_*.py")', "性能の要求: nfr を外した --check"),
    # #951: 参考資料
    ("参考資料の節を書かない", '    lines += ["", SECTIONS[4], ""] + references(change, loaded)', "    lines += []", "参考資料: requirements の図を写す"),
    ("参考資料の検査を外す", "        if REFS in feature:\n            problems += check_refs", "        if False:\n            problems += check_refs",
     "参考資料: 無いファイル"),
    ("参考資料が在るかを見ない", "        elif rel not in present:", "        elif False:", "参考資料: 無いファイル"),
    ("参考資料が在るかを resolve で見る", "        elif rel not in present:", "        elif not (whole / rel).is_file():",
     "参考資料: 大文字小文字だけ違う綴り"),
    ("requirements の外を見ない", '        elif not rel.startswith(f"{REQUIREMENTS_DIR}/"):', "        elif False:", "参考資料: requirements の外"),
    (". で始まる場所を見ない", '        elif any(part.startswith(".") for part in rel.split("/")):', "        elif False:", "参考資料: 上へ出る"),
    ("参考資料のバッククォートを断らない", '        elif "`" in rel or "\\\\" in rel or rel.splitlines() != [rel]:', "        elif False:", "参考資料: バッククォート"),
    ("参考資料の行の区切りを断らない", '        elif "`" in rel or "\\\\" in rel or rel.splitlines() != [rel]:',
     '        elif "`" in rel or "\\\\" in rel:', "参考資料: 行の区切りを含む名前"),
    ("目録のシンボリックリンクを辿る", "        if not (out / REFS_DIR / rel).resolve().is_relative_to(refs_root):",
     "        if False:", "参考資料: 目録のシンボリックリンクを辿らない"),
    ("参考資料の空の親を消さない", "            while parent != out and parent.is_dir() and not any(parent.iterdir()):",
     "            while False:", "参考資料: refs を外すと写しを消す"),
    ("参考資料の空の配列を許す", '    if not isinstance(refs, list) or not refs:\n        return [f"{where}: 参考資料',
     '    if not isinstance(refs, list):\n        return [f"{where}: 参考資料', "参考資料: 空の配列"),
    ("参考資料の重複を見ない", '        problems.append(f"{where}: 同じファイルを 2 度指している")', "        pass", "参考資料: 重複"),
    ("参考資料の写しを作らない", '            contract[f"{REFS_DIR}/{rel}"] = copies[rel]', "            pass",
     "参考資料: requirements の図を写す"),
    ("参考資料の目録を作らない", "        contract[REFS_INDEX] = refs_index(copies, loaded.mock is not None)", "        pass", "参考資料: refs を外した --check"),
    ("残った写しを数えない", "    return sorted((generated_tests(out) | generated_refs(out)) - contract.keys())",
     "    return sorted(generated_tests(out) - contract.keys())", "参考資料: refs を外した --check"),
    # 目録の `..` の行を断る行だけを外す変異は、続く resolve の照合（上の変異「目録のシンボリックリンクを辿る」が外すもの）が同じ行を落とすので等価になる（#951 の 2 パス目）
    ("目録の印を見ない", '    if GENERATED not in text.split("\\n", 1)[0]:\n        return set()', "    if False:\n        return set()",
     "参考資料: 印の無い目録は読まない"),
    # #851: 作らないもの
    ("作らないものの節を書かない", '    lines += ["", SECTIONS[5], ""] + not_built(change, loaded, contract)', "    lines += []",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("次の版の候補も範囲の外に入れる", "[r for r in chosen if NEXT_VERSION not in r[0]]", "chosen",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("次の版の候補を分けない", "[r for r in chosen if NEXT_VERSION in r[0]]", "[]",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("挙げていない行も写す", "        if text in picked and text not in seen:", "        if text not in seen:",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("表の見出しを付けない", "                lines += list(header)", "                pass",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("範囲の文書の順に並べない", "    for text, header in rows:", "    for text, header in sorted(rows):",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("表でない行を空の行で区切らない", "            if index and (header is None or header != group[index - 1][1]):",
     "            if index and header is not None and header != group[index - 1][1]:", "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("out_of_scope を決まりに無いキーとして拒む", "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})", "{CALLED_BY, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})",
     "作らないもの: 範囲の外の行と次の版の候補を写す"),
    ("out_of_scope の検査を呼ばない", "        if OUT_OF_SCOPE in feature:\n            problems += check_out_of_scope",
     "        if False:\n            problems += check_out_of_scope", "作らないもの: 節に無い行"),
    ("原文が在ることを見ない", "for row in picked if row not in present]", "for row in picked if False]", "作らないもの: 節に無い行"),
    ("区切りの行を見ず、表の見出しを行に数える",
     '        if "|" in line and "-" in following and TABLE_SEPARATOR.fullmatch(following):', "        if False:",
     "作らないもの: 表の見出しの行を挙げる"),
    ("単独の --- を区切りと読む", "(\\|\\s*:?-+:?\\s*)+\\|?|", "(\\|\\s*:?-+:?\\s*)*\\|?|", "作らないもの: 水平線の前の | を含む行"),
    ("区切りの行を表の行に数える", "            header = (line, following)\n            index += 2",
     "            header = (line, following)\n            index += 1", "作らないもの: 表の区切りの行を挙げる"),
    ("先頭の | の無い区切りを区切りと読まない", 'TABLE_SEPARATOR = re.compile(r"\\|?\\s*:?-+', 'TABLE_SEPARATOR = re.compile(r"\\|\\s*:?-+',
     "作らないもの: 先頭の | の無い表"),
    ("見出しの行を行に数える", "        if line and not proposal.heading_level(line):", "        if line:",
     "作らないもの: 見出しの行を挙げる"),
    ("範囲の文書が無いと言わない", '    if not path.is_file():\n        return [f"{where}: 範囲の文書',
     '    if False:\n        return [f"{where}: 範囲の文書', "作らないもの: 範囲の文書が無い"),
    ("範囲の外の節が無いと言わない", '    if rows is None:\n        return [f"{where}: 範囲の文書',
     '    if False:\n        return [f"{where}: 範囲の文書', "作らないもの: 範囲の外の節が無い"),
    ("out_of_scope の空の配列を許す", "    if not isinstance(picked, list) or not picked:", "    if not isinstance(picked, list):",
     "作らないもの: 空の配列"),
    ("out_of_scope の重複を許す", "    if len(set(map(str, picked))) != len(picked):", "    if False:", "作らないもの: 重複"),
    ("out_of_scope の複数行を許す", " or not one_line(row) or row != row.strip() for row in picked", " or row != row.strip() for row in picked",
     "作らないもの: 複数行"),
    ("out_of_scope の前後の空白を許す", " or row != row.strip() for row in picked", " for row in picked", "作らないもの: 前後に空白"),
    # #1301: Red テストにしない受入基準
    ("acceptance を決まりに無いキーとして拒む", "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})", "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, TABLES, FORMAL_KEY})",
     "受入基準: 行を原文のまま本文に写す"),
    ("acceptance の検査を呼ばない", "        if ACCEPTANCE in feature:\n            problems += check_acceptance(", "        if False:\n            problems += check_acceptance(",
     "受入基準: 仕様に無い行"),
    ("acceptance の空の配列を許す", "    if not isinstance(listed, list) or not listed:", "    if not isinstance(listed, list):", "受入基準: 空の配列"),
    ("acceptance の重複を許す", "    if len(set(map(str, listed))) != len(listed):", "    if False:", "受入基準: 重複"),
    ("acceptance の前後の空白を許す", " or row != row.strip() for row in listed", " for row in listed", "受入基準: 前後に空白"),
    ("acceptance の複数行を許す", " or not one_line(row) or row != row.strip() for row in listed", " or row != row.strip() for row in listed",
     "受入基準: 複数行"),
    ("acceptance の仕様に無い行を許す", "for row in listed if row not in lines]", "for row in listed if False]", "受入基準: 仕様に無い行"),
    ("acceptance の行を表の読み方で絞らない", "    lines = source_lines(sources, whole, rows_only=True)", "    lines = source_lines(sources, whole)",
     "受入基準: 表の見出しの行"),
    ("仕様のケースの数に spec/ の外を入れる", "        if parts[0] != SPEC_DIR or not rel", "        if not rel",
     "受入基準: 仕様のケースの数に spec/ の外の .md を入れない"),
    ("内訳で ref の全角を半角にそろえない", 'red = {unicodedata.normalize("NFKC", case["ref"]).strip() for', 'red = {case["ref"].strip() for',
     "受入基準: ref の全角も半角と同じ番号に数える"),
    ("acceptance を機能の source の外の仕様の行でも許す", "    lines = source_lines(sources, whole, rows_only=True)\n    if lines is None:\n        return []  # source が配列でない",
     "    lines = source_lines([f\"{SPEC_DIR}/{path.name}\" for path in (whole / SPEC_DIR).glob(\"*.md\")], whole)\n    if lines is None:\n        return []  # source が配列でない",
     "受入基準: 別の機能の仕様の行"),
    # #1951: 環境の仮定
    ("環境の仮定の小見出しを書かない", '        lines += ["", ENV_HEADING, ""] + env_section(feature, loaded)', "        pass",
     "環境の仮定: 機能が指す対象の記録から本文に写す"),
    ("環境の仮定を指していない機能にも書く", "    for name in formal_targets(feature):\n        found = loaded.formal_env.get(name)", "    for name in loaded.formal_env:\n        found = loaded.formal_env.get(name)",
     "環境の仮定: トレースのケースの対象も数える"),
    # 狭いパス R1〜R3 と 2 パス目 F3〜F5 の変異（#1951 の当て直し）
    ("機能の指紋から formal を外す", "    return sha256(json.dumps(feature, ensure_ascii=False",
     "    feature = {k: v for k, v in feature.items() if k != FORMAL_KEY}\n    return sha256(json.dumps(feature, ensure_ascii=False",
     "環境の仮定: 機能が指す対象の記録から本文に写す"),
    ("仮定の無い formal の機能に余分な行を書く", '    lines += ["", SECTIONS[2], ""]\n    if neutral:',
     '    if change.kind != REMOVE and formal_targets(feature) and not env_section(feature, loaded):\n        lines += ["", "- 形式検査の対象: " + ",".join(formal_targets(feature))]\n    lines += ["", SECTIONS[2], ""]\n    if neutral:',
     "環境の仮定: なし の対象は小見出しを書かない"),
    ("環境の仮定の対象ごとの見出し行を落とす", "        lines += [f\"形式検査の対象 `{name}`", "        lines = lines + [] if True else [f\"形式検査の対象 `{name}`",
     "環境の仮定: 機能が指す対象の記録から本文に写す"),
    ("仮定の無い対象で後ろの対象を見ない", "        if not found:\n            continue\n        lines += [f\"形式検査の対象", "        if not found:\n            break\n        lines += [f\"形式検査の対象",
     "環境の仮定: 仮定の無い対象が先にあっても後ろの対象を写す"),
    ("トレースの対象の重複を落とさない", "        if isinstance(name, str) and FORMAL_NAME.fullmatch(name) and name not in names:\n            names.append(name)\n    return names",
     "        if isinstance(name, str) and FORMAL_NAME.fullmatch(name):\n            names.append(name)\n    return names",
     "環境の仮定: 機能とトレースで同じ対象を指しても 1 度だけ写す"),
    ("仮定を持つ最初の対象だけを写す", '        lines += [f"- `{kind}`: {cell(text)}" for kind, text in found] + [""]\n',
     '        lines += [f"- `{kind}`: {cell(text)}" for kind, text in found] + [""]\n        break\n',
     "環境の仮定: 仮定を持つ対象が 2 つなら両方を記録の並びのまま写す"),
    ("仮定を記録の並びのまま写さない", "for kind, text in found] + [\"\"]", "for kind, text in sorted(found, reverse=True)] + [\"\"]",
     "環境の仮定: 仮定を持つ対象が 2 つなら両方を記録の並びのまま写す"),
    ("環境の仮定の前置きから BLOCKED を落とす", "、手段が無いだけなら BLOCKED として報告する。\")", "。\")",
     "環境の仮定: 機能が指す対象の記録から本文に写す"),
    ("撤去の本文にも環境の仮定を書く", "    if change.kind != REMOVE and env_section(feature, loaded):", "    if env_section(feature, loaded):",
     "環境の仮定: 消した機能の本文には小見出しを付けない"),
    ("環境の仮定の読み込みを落とす", "            if found:\n                loaded.formal_env[name] = found", "            if False:\n                loaded.formal_env[name] = found",
     "環境の仮定: 機能が指す対象の記録から本文に写す"),
    ("トレースの対象を数えない", "        name = trace.get(\"formal\") if isinstance(trace, dict) else None\n        if isinstance(name, str) and FORMAL_NAME.fullmatch(name) and name not in names:",
     "        name = None\n        if isinstance(name, str) and FORMAL_NAME.fullmatch(name) and name not in names:", "環境の仮定: トレースのケースの対象も数える"),
    ("formal の記録の在ることを見ない", "        elif not (whole / versions.FORMAL_DIR / name / FORMAL_RECORD).is_file():\n            problems.append(f\"{where}: {versions.FORMAL_DIR}{name}",
     "        elif False:\n            problems.append(f\"{where}: {versions.FORMAL_DIR}{name}", "環境の仮定: formal の記録が無い"),
    ("formal の空の配列を許す", "    if not isinstance(listed, list) or len(listed) == 0:", "    if not isinstance(listed, list):", "環境の仮定: formal が空の配列"),
    ("formal の重複を許す", "    if len([n for n in listed if isinstance(n, str)]) != len(set(n for n in listed if isinstance(n, str))):", "    if False:",
     "環境の仮定: formal の重複"),
    ("記録の環境の仮定の 2 行を通す", "    if any(baseline.ENV in line for line in dup):", "    if False:", "環境の仮定: 同じ項目が 2 行ある記録"),
    ("記録の環境の仮定の形を見ない", "        if path.is_file() and env_assumptions(path.read_bytes()) is None:", "        if False:", "環境の仮定: 種類の外の仮定"),
    ("formal を決まりに無いキーとして拒む", "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})",
     "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES})", "環境の仮定: 機能が指す対象の記録から本文に写す"),
    ("acceptance の小見出しを書かない", '        lines += ["", ACCEPTANCE_HEADING, ""] + acceptance_section(feature, loaded)', "        pass",
     "受入基準: 行を原文のまま本文に写す"),
    ("撤去の本文にも acceptance の小見出しを付ける", "    if change.kind != REMOVE and feature.get(ACCEPTANCE):", "    if feature.get(ACCEPTANCE):",
     "受入基準: 消した機能の本文には小見出しを付けない"),
    ("acceptance の表の見出しを付けない", "        if header is not None and (index == 0 or header != previous):\n            lines += list(header)",
     "        if False:\n            lines += list(header)", "受入基準: 行を原文のまま本文に写す"),
    ("source の綴りのまま原文を引く", "                key = keys.get((found.st_dev, found.st_ino))", "                key = rel if rel in rendered else None",
     "受入基準: source が ./ を含む綴りでも表の見出しが付く"),
    ("source の綴りを文字列で正規化して原文を引く（#1317 の前の形）", "                key = keys.get((found.st_dev, found.st_ino))",
     "                key = os.path.normpath(rel) if os.path.normpath(rel) in rendered else None", FOLDED_SOURCE_CASE),
    ("acceptance を中間表現の順でなく並べ替える", "for index, text in enumerate(feature[ACCEPTANCE]):", "for index, text in enumerate(sorted(feature[ACCEPTANCE])):",
     "受入基準: 行を原文のまま本文に写す"),
    ("acceptance の注意書きを書かない", '    lines = [lead + "実装して自分で確かめる。', '    lines = ["", lead + "実装して自分で確かめる。',
     "受入基準: 行を原文のまま本文に写す"),
    ("内訳で Red テストを数えない", "    in_red = [n for n in cases if n in red]", "    in_red = []", "受入基準: 内訳を出し、どちらにも無いケースを名指しする"),
    ("内訳で受入基準を数えない", "    in_acceptance = [n for n in cases if n not in red and n in accepted]", "    in_acceptance = []",
     "受入基準: どちらにも無いケースが 0 件"),
    ("内訳で Red テストと重なる行を受入基準にも数える", "    in_acceptance = [n for n in cases if n not in red and n in accepted]",
     "    in_acceptance = [n for n in cases if n in accepted]", "受入基準: Red テストと重なる行は Red テストに数える"),
    ("内訳で先頭の機能の ref だけを数える", '    red = {unicodedata.normalize("NFKC", case["ref"]).strip() for feature in features_of(ir) for case',
     '    red = {unicodedata.normalize("NFKC", case["ref"]).strip() for feature in features_of(ir)[:1] for case',
     "受入基準: 別の機能のケースの ref も数える"),
    ("内訳で先頭の機能の acceptance だけを数える", "    for feature in features_of(ir):\n        for text in feature.get(ACCEPTANCE, []):",
     "    for feature in features_of(ir)[:1]:\n        for text in feature.get(ACCEPTANCE, []):", "受入基準: 別の機能の acceptance も数える"),
    ("どちらにも無いケースを名指ししない", '    lines += [f"  どちらにも無い: {number}（{cases[number][0]}:{cases[number][1]}）" for number in neither]',
     "    pass", "受入基準: 内訳を出し、どちらにも無いケースを名指しする"),
    ("番号の無い受入基準の行を知らせない", "    if unnumbered:\n", "    if False:\n", "受入基準: 番号の無い行は数に入れず、行数を知らせる"),
    ("仕様のケースの数に .md でないファイルを入れる", ' or not rel.endswith(".md") or any(part.startswith(".")', ' or any(part.startswith(".")',
     "受入基準: 内訳を出し、どちらにも無いケースを名指しする"),
    ("仕様のケースの数に形式検査のモデルを入れる", " or versions.is_formal(rel):\n            continue\n        try:\n            text = rendered[rel]",
     ":\n            continue\n        try:\n            text = rendered[rel]", "受入基準: 内訳を出し、どちらにも無いケースを名指しする"),
    ("内訳を読み込まない", "    loaded.coverage, loaded.uncovered = coverage_lines(rendered, ir, loaded.generator is None)", "    loaded.coverage, loaded.uncovered = [], []",
     "受入基準: 内訳を出し、どちらにも無いケースを名指しする"),
    # #1562: 取りこぼしで止まる・決めて外すケース
    ("取りこぼしで止めない", "    if uncovered and not args.check:\n", "    if False:\n", "取りこぼし: --dry-run も止まり「作れる」と言わない"),
    ("取りこぼしを --upto の前の版でも止める", "    uncovered = loaded.uncovered if loaded.current else []\n", "    uncovered = loaded.uncovered\n",
     "取りこぼし: --upto で前の版の時点を見るときは止めない"),
    ("--check の取りこぼしを --upto の前の版でも止める", "    uncovered = loaded.uncovered if loaded.current else []\n",
     "    uncovered = loaded.uncovered if loaded.current or args.check else []\n", "取りこぼし: v2 を作った後の --check --upto 1 は止めない"),
    ("--check で取りこぼしを見ない", "        if problems or uncovered:\n            return 1\n", "        if problems:\n            return 1\n",
     "取りこぼし: 生成の後に仕様へ足した行で --check が止まる"),
    ("--check の取りこぼしで古さを出さない", "    if uncovered and not args.check:\n", "    if uncovered:\n",
     "取りこぼし: --check は取りこぼしで止まるときも古さを併せて出す"),
    ("--check の取りこぼしの止まる行を出さない", "        if uncovered:\n            print(UNCOVERED_STOP, file=sys.stderr)\n", "",
     "取りこぼし: --check は古くなくても取りこぼしで止まる行を出す"),
    ("どちらにも無いを止める理由にしない", '    problems = [f"どちらにも無い仕様のケースが {len(neither)} 件ある（中間表現が仕様より古い——書き起こし直す）"] if neither else []',
     "    problems = []", "取りこぼし: 生成の後に仕様へ足した行で --check が止まる"),
    ("外した番号を取りこぼしから除かない", "    neither = [n for n in cases if n not in red and n not in accepted and n not in excluded]",
     "    neither = [n for n in cases if n not in red and n not in accepted]", "外す: 理由つきで挙げた番号は止めずに外したに数える"),
    ("外した番号を全角のまま比べる", '    excluded = [unicodedata.normalize("NFKC", item["ref"]).strip() for item in listed] if listed else []',
     '    excluded = [item["ref"].strip() for item in listed] if listed else []', "外す: 外した番号の全角も半角と同じ番号に数える"),
    ("外したを内訳に出さない", '(f"外した {len(in_excluded)} 件・" if EXCLUDED in ir else "")', '("")', "外す: 理由つきで挙げた番号は止めずに外したに数える"),
    ("空の外すで外した 0 件を出さない", '(f"外した {len(in_excluded)} 件・" if EXCLUDED in ir else "")', '(f"外した {len(in_excluded)} 件・" if listed else "")',
     "外す: 空の配列は外した 0 件"),
    ("excluded のキーを許さない", '{"impl_module", EXCLUDED, UNAFFECTING}', '{"impl_module", UNAFFECTING}', "外す: 理由つきで挙げた番号は止めずに外したに数える"),
    ("excluded の形を見ない", "    if EXCLUDED in ir:\n        problems += check_excluded(ir[EXCLUDED])\n", "", "外す: 理由が空"),
    ("excluded の配列でないを許す", "    if not isinstance(listed, list):\n        return [f\"{where}: Red テストにも", "    if False:\n        return [f\"{where}: Red テストにも",
     "外す: 配列でない"),
    ("excluded の要素のキーを見ない", "        found = keys_problem(at, item, EXCLUDED_KEYS)\n", "        found = []\n", "外す: 決まりに無いキー"),
    ("excluded の番号の 1 行を見ない", "        if not one_line(item[\"ref\"]):\n", "        if False:\n", "外す: 番号が空"),
    ("excluded の番号の重複を見ない", "            if number in seen:\n", "            if False:\n", "外す: 番号の重複（全角も同じ番号）"),
    ("excluded の重複を全角のまま比べる", '            number = unicodedata.normalize("NFKC", item["ref"]).strip()\n            if number in seen:',
     '            number = item["ref"].strip()\n            if number in seen:', "外す: 番号の重複（全角も同じ番号）"),
    ("excluded の理由の 1 行を見ない", "        if not one_line(item[\"reason\"]):\n            problems.append(f\"{at}.reason: 外す理由",
     "        if False:\n            problems.append(f\"{at}.reason: 外す理由", "外す: 理由が複数行"),
    ("仕様に無い番号を外しても止めない", "        if number not in cases:\n            problems.append(", "        if False:\n            problems.append(",
     "外す: 仕様のテストケースに無い番号"),
    ("Red テストにもある番号を外しても止めない", "        elif number in red or number in accepted:\n", "        elif number in accepted:\n", "外す: Red テストにもある番号"),
    ("受入基準にもある番号を外しても止めない", "        elif number in red or number in accepted:\n", "        elif number in red:\n", "外す: 受入基準にもある番号"),
    ("内訳を出力しない", "    for line in loaded.coverage:\n        # 仕様のテストケースの内訳（#1301）——止めずに知らせる\n        print(line)\n",
     "", "受入基準: --dry-run も内訳を出す"),
    # #855: 呼ぶ側の分岐と課題一覧（案）
    ("課題一覧（案）を作らない", "    issues[PROPOSALS] = proposals(changes, loaded, contract)\n", "",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("呼ばれる関数にも案を作る", " and not c.feature.get(CALLED_BY)\n", "\n", "課題一覧（案）: 呼ばれる関数には案を作らない"),
    ("機能が同じ変更にも案を作る", "\n            and not (c.kind == MODIFY and c.before == c.feature and not c.screen_moved)]", "]",
     "課題一覧（案）: v2 で impl_module だけ変えても案は無い"),
    ("該当なしだけでも未決定事項を先に決めると書く", 'if missing else "——どの分岐も該当なし。"', 'if True else "——どの分岐も該当なし。"',
     "課題一覧（案）: どの分岐も該当なし"),
    ("撤去にも案を作る", "if c.kind in (ADD, MODIFY) and not", "if c.kind in (ADD, MODIFY, REMOVE) and not",
     "課題一覧（案）: v2 で機能を消すだけなら案は無い"),
    ("未決定事項を出さない", "        if missing:\n", "        if False:\n", "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("書き起こした分岐も未決定に数える", "[name for name in BRANCHES if name not in branches]", "list(BRANCHES)",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("行ごとの該当なしでも未決定に数える", "    return [] if NONE in branches else [", "    return [] if False else [",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("受入基準の雛形に見せるものを写さない", '            lines += [f"- [ ] {name}: {text}" for name, text in shown]\n', "",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("該当なしの分岐を雛形に並べない", "            if absent:\n", "            if False:\n",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("決まった分岐が無いことを書かない", "            if not shown:\n", "            if False:\n",
     "課題一覧（案）: branches を書いていなければ全部の分岐が未決定"),
    ("案に作らないものを付けない", "        lines += [f\"#{line}\" if line in NOT_BUILT else line for line in not_built(change, loaded, contract)]\n", "",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("案の作らないものの小見出しを下げない", 'lines += [f"#{line}" if line in NOT_BUILT else line', "lines += [line",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("案が無いことを書かない", "    if not entries:\n", "    if False:\n", "課題一覧（案）: v2 で機能を消すだけなら案は無い"),
    ("案の件数を出さない", "（案 {len(entries)} 件", "（案 {len(changes)} 件", "課題一覧（案）: 呼ばれる関数には案を作らない"),
    ("branches を決まりに無いキーとして拒む", "{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})", "{CALLED_BY, OUT_OF_SCOPE, NFR, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("branches の検査を呼ばない", "        if BRANCHES_KEY in feature:\n            problems += check_branches",
     "        if False:\n            problems += check_branches", "呼ぶ側の分岐: 原文に無い行"),
    ("呼ばれる関数に書いても通す", "    if CALLED_BY in feature:\n        return [f\"{where}: 呼ばれる関数", "    if False:\n        return [f\"{where}: 呼ばれる関数",
     "呼ぶ側の分岐: 呼ばれる関数に書く"),
    ("branches の空を許す", "    if not isinstance(branches, dict) or not branches:", "    if not isinstance(branches, dict):",
     "呼ぶ側の分岐: 空"),
    ("branches の配列を許す", "    if not isinstance(branches, dict) or not branches:", "    if not branches:",
     "呼ぶ側の分岐: オブジェクトでない"),
    ("行ごとの該当なしと分岐の混在を許す", "        if len(branches) != 1:\n", "        if False:\n",
     "呼ぶ側の分岐: 行ごとの該当なしと分岐を混ぜる"),
    ("分岐の名前を見ない", "            if name not in BRANCHES:\n", "            if False:\n", "呼ぶ側の分岐: 分岐の名前でない"),
    ("値の鍵を 2 つ許す", "or len(value) != 1 or next(iter(value))", "or next(iter(value))", "呼ぶ側の分岐: shows と none を両方書く"),
    ("値の鍵の名前を見ない", " or next(iter(value)) not in (SHOWS, NONE):", ":", "呼ぶ側の分岐: 値の鍵が違う"),
    ("原文の 1 行を見ない", "        if not isinstance(text, str) or not one_line(text) or text != text.strip():",
     "        if not isinstance(text, str) or text != text.strip():", "呼ぶ側の分岐: 複数行"),
    ("原文の前後の空白を許す", " or not one_line(text) or text != text.strip():", " or not one_line(text):", "呼ぶ側の分岐: 前後に空白"),
    ("原文が在ることを見ない（分岐）", "for at, text in good if text not in lines]", "for at, text in good if False]",
     "呼ぶ側の分岐: 原文に無い行"),
    ("原文の行の前後の空白を落とさない", "found = [line.strip() for line in", "found = [line for line in",
     "課題一覧（案）: 未決定事項と受入基準の雛形と作らないもの"),
    ("source の 1 つ目しか読まない", "            continue  # 読めない原文は source の検査と未決定の印の関門が言う\n    return lines",
     "            continue  # 読めない原文は source の検査と未決定の印の関門が言う\n        break\n    return lines",
     "呼ぶ側の分岐: 別の source の原文"),
    ("行の無い小見出しに無いと書かない",
     '            lines.append(f"この機能に関わるとして写した{what}は無い（無いことは、ほかのものを作ってよいという意味ではない）。")',
     "            pass", "本文から辿れる"),
    ("性能予算を書かない", '    lines += ["", NOT_BUILT[2], ""] + budget(change.feature, loaded, contract)', "    lines += []", "本文から辿れる"),
    ("撤去の本文に作らないものの 1 行を書かない", '        return ["撤去の Issue なので、作るものは無い',
     '        return [] and ["撤去の Issue なので、作るものは無い', "v2 で機能を消す"),
    # #609: 呼ばれる機能
    ("呼ぶ機能の検査を呼ばない", "    return problems + check_called_by(features)", "    return problems", "呼ぶ機能が中間表現に無い"),
    ("呼ぶ機能の実在を見ない", "            elif caller not in ids:", "            elif False:", "呼ぶ機能が中間表現に無い"),
    ("呼ぶ機能の空の配列を許す", "if not isinstance(callers, list) or not callers:", "if not isinstance(callers, list):",
     "呼ぶ機能が空の配列"),
    ("呼ぶ機能の id の形を見ない", "            if not isinstance(caller, str) or not FEATURE_ID.fullmatch(caller):",
     "            if not isinstance(caller, str):", "呼ぶ機能の id の形"),
    ("呼ぶ機能に自分自身を許す", "            elif caller == fid:", "            elif False:", "呼ぶ機能が自分自身"),
    ("呼ぶ機能の重複を許す", "        if len(set(map(str, callers))) != len(callers):", "        if False:", "呼ぶ機能の重複"),
    ("呼ぶ関係の循環を見ない", "            if state.get(nxt) == 1:\n                return nxt",
     "            if False:\n                return nxt", "呼ぶ関係の循環"),
    ("呼ぶ機能が変わっていなくても知らせない",
     "        if change.kind in (ADD, MODIFY) and callers and not changed & set(callers):", "        if False:",
     "v2 で呼ばれる機能だけ変える"),
    ("呼ぶ機能が変わっても知らせる", " and callers and not changed & set(callers):", " and callers:", "v2 で呼ぶ機能も変える"),
    ("本文に呼ぶ機能を書かない", "        if feature.get(CALLED_BY):\n            titles", "        if False:\n            titles",
     "呼ばれる機能"),
    ("ケースの ref を見ない", '            if "ref" in case:\n                problems += check_ref',
     '            if False:\n                problems += check_ref', "ケースの ref が仕様に無い"),
    ("ref の部分一致を許す", 'pattern = re.compile(rf"(?<![A-Za-z0-9_\\-Ａ-Ｚａ-ｚ０-９]){sub}{re.escape(ref)}(?![A-Za-z0-9_\\-Ａ-Ｚａ-ｚ０-９]|[./:][0-9])")',
     'pattern = re.compile(re.escape(ref))', "ケースの ref が別の番号の一部にしか無い"),
    ("ref の前の英数字を許す", 'pattern = re.compile(rf"(?<![A-Za-z0-9_\\-Ａ-Ｚａ-ｚ０-９]){sub}', 'pattern = re.compile(rf"{sub}',
     "ケースの ref が別の番号の後ろの一部にしか無い"),
    ("ref の後ろの全角の英数字を許す", '(?![A-Za-z0-9_\\-Ａ-Ｚａ-ｚ０-９]|[./:][0-9])', '(?![A-Za-z0-9_\\-]|[./:][0-9])',
     "ケースの ref が別の番号の一部にしか無い"),
    ("数字の ref の前の小番号を許す", '    sub = r"(?<![A-Za-z0-9Ａ-Ｚａ-ｚ０-９][./:])" if ref[:1].isdigit() else ""', '    sub = ""',
     "数字の ref が小番号にしか無い"),
    ("前の区切りを英字で始まる ref にも当てる", 'if ref[:1].isdigit() else ""', 'if True else ""', "区切りの後ろの ref は在ることにする"),
    ("区切りの後ろの英字も別の番号とみなす", '|[./:][0-9])")', '|[./:][A-Za-z0-9])")', "拡張子の付いた ref は在ることにする"),
    ("ref の空を許す", "    if not isinstance(ref, str) or not one_line(ref) or ref != ref.strip():", "    if not isinstance(ref, str):",
     "ケースの ref が空"),
    ("ref の前後の空白を許す", " or ref != ref.strip():", ":", "ケースの ref の後ろに空白"),
    ("ref の複数行を許す", "    if not isinstance(ref, str) or not one_line(ref) or", "    if not isinstance(ref, str) or not ref or",
     "ケースの ref が複数行"),
    ("ref を仕様の外でも探す", "        if not path.is_relative_to(spec_root):\n            continue\n", "",
     "ケースの ref を仕様の外のファイルで探さない"),
    ("ref の後ろの小番号を別の番号とみなさない", "Ａ-Ｚａ-ｚ０-９]|[./:][0-9])", "Ａ-Ｚａ-ｚ０-９])",
     "ケースの ref が別の番号の一部にしか無い"),
    ("ref を在れば通す", "                return []\n        except (OSError, UnicodeDecodeError, ValueError):", "                pass\n        except (OSError, UnicodeDecodeError, ValueError):",
     "ケースの ref が仕様に在る"),
    ("関門を見ない", "            if code:\n                return code, shown(lines) + [",
     "            if False:\n                return code, shown(lines) + [", "確認中の Q&A"),
    ("失敗時に Issue の本文を消さない", "    if writing:\n        clear_issues(repo)", "    if False:\n        clear_issues(repo)",
     "確認中の Q&A"),
    ("--dry-run でも Issue の本文を消す", "    writing = not (args.check or args.dry_run or args.red_check)", "    writing = True",
     "--dry-run は失敗しても消さない"),
    # 版が無いのは決まりに反するのではなく移していない——2 で止め、1（重ね合わせの誤り）と言わない
    ("版が無いのを重ね合わせの誤りと言う", "        if not versions.find_versions(docs, probe) and not probe:",
     "        if False:", "版に分けていない"),
    ("版の名前の誤りを、版が無いと言う", "        if not versions.find_versions(docs, probe) and not probe:",
     "        if not versions.find_versions(docs, probe):", "版の名前だけが決まりに反する"),
    ("決まりに無いキーを見ない", "    for key in sorted(obj.keys() - required - optional):", "    for key in []:", "決まりに無いキー"),
    ("Q&A の実在を見ない", "        elif no not in answered:", "        elif False:", "Q&A が表に無い"),
    ("暫定の行を見ない", "            if held and not provisional:", "            if False:", "暫定反映の Q&A を指さない"),
    ("内部の表を読まない", "        for path in (QA_PATH, INTERNAL_QA_PATH):", "        for path in (QA_PATH,):", "内部の Q&A を指す"),
    ("D- の番号を指せない", "(qa.NUMBER.fullmatch(no) or qa.is_internal_number(no))", "qa.NUMBER.fullmatch(no)",
     "内部の Q&A を指す"),
    ("番号の形を見ない", "(qa.NUMBER.fullmatch(no) or qa.is_internal_number(no))", "True", "印の形に反する番号を指す"),
    ("写した元に内部の表を挙げない", "(QA_PATH, *([INTERNAL_QA_PATH] if any(", "(QA_PATH, *([] if any(", "内部の Q&A を指す"),
    # 層の判定（`check-qa-csv.py` の `is_internal_number`）を入れ替える（#353）
    ("写した元の層を入れ替える", "if any(qa.is_internal_number(no) for no in refs)",
     "if not any(qa.is_internal_number(no) for no in refs)", "内部の Q&A を指す"),
    ("写した元の層を見ない（常に内部の表を挙げる）", "if any(qa.is_internal_number(no) for no in refs)", "if True",
     "内部の Q&A を指す"),
    ("写した元の層を全部の行で見る", "if any(qa.is_internal_number(no) for no in refs)",
     "if all(qa.is_internal_number(no) for no in refs)", "内部の Q&A を指す"),
    # 2 パス目の前の形（中間表現が指す行だけ見る）に戻す——指さない暫定の行が止まらず 0 になる
    ("中間表現が指す暫定の行だけ見る",
     '            held = [no for no, row in answered.items() if qa.is_provisional(row)]',
     '            held = [no for no, row in answered.items() if qa.is_provisional(row)\n'
     '                    and any(no in f.get("qa", []) for f in ir.get("features", []))]',
     "暫定反映の Q&A を指さない"),
    ("ケースの Q&A を見ない", '            if "qa" in case:\n                problems += check_qa_refs',
     '            if False:\n                problems += check_qa_refs', "ケースの Q&A が表に無い"),
    ("仕様のファイルの実在を見ない", "        elif not path.is_file():", "        elif False:", "仕様のファイルが無い"),
    ("仕様の外を許す", "        if spec_root not in path.parents:", "        if False:", "仕様の外のファイル"),
    ("真偽値を整数に数える", "        return isinstance(value, int) and not isinstance(value, bool)",
     "        return isinstance(value, int)", "整数に真偽値"),
    ("有限を見ない", " and math.isfinite(value)", "", "number に Infinity"),
    ("enum を見ない", '    if isinstance(field.get("enum"), list) and value not in field["enum"]:',
     "    if False:", "enum に無い値"),
    ("入力の過不足を見ない", "    for name in sorted(fields.keys() - values.keys()):", "    for name in []:", "入力の項目が足りない"),
    ("片方だけを見ない", '            if ("expected" in case) == ("error" in case):', "            if False:", "期待とエラーの両方"),
    ("予約語を許す", "        if not NAME.fullmatch(name) or NAMING.field_reserved(name):", "        if not NAME.fullmatch(name):",
     "予約語の項目"),
    ("出力の error を許す", "        if output and name == RESERVED_OUTPUT:", "        if False:", "出力に error"),
    ("改行を許す", 'and not any(unicodedata.category(c) == "Cc" for c in value))', ")", "改行を含む題"),
    ("全角の数字を許す", 'FEATURE_ID = re.compile(r"F-[0-9]{3,}")', 'FEATURE_ID = re.compile(r"F-\\d{3,}")', "全角の数字の id"),
    ("未実装をエラーにする", '    "            return None",\n    "        raise",\n    "    return getattr(module, OPERATION, None)",',
     '    "            raise",\n    "        raise",\n    "    return getattr(module, OPERATION, None)",', "Red テストが失敗する"),
    # #923: トレースのケースが入口を探す関数も、実装が無ければ失敗（エラーではない）にする
    ("トレースで未実装をエラーにする", '    "            return None",\n    "        raise",\n    "    return getattr(module, name, None)",',
     '    "            raise",\n    "        raise",\n    "    return getattr(module, name, None)",', "トレース: 実装が無ければ失敗"),
    ("未実装で fail しない", 'MISSING_FAIL = "            self.fail(f\\"未実装: {IMPL_MODULE}.{OPERATION} が無い\\")"', 'MISSING_FAIL = "            pass"',
     "関数の無い実装でも失敗する"),
    ("期待を比べない", '"        self.assertEqual(actual, expected)",', '"        self.assertIsNotNone(actual)",', "誤った実装で失敗する"),
    ("nullable に true 以外を許す", "        if key in field and field[key] is not True:",
     "        if key in field and field[key] is None:", "nullable が false"),
    ("null を許す項目にも null を拒む", "    if value is None and nullable(field):\n        return []",
     "    if False:\n        return []", "null を許す項目"),
    ("null を許さない項目にも null を許す", "    if value is None and nullable(field):\n        return []",
     "    if value is None:\n        return []", "null を許さない出力に null を期待する"),
    ("null を許す項目の型を見ない", "    if value is None and nullable(field):\n        return []",
     "    if nullable(field):\n        return []", "null を許す項目に型の違う値"),
    ("パスの変数の nullable を見ない", "        if name in fields and nullable(fields[name]):", "        if False:",
     "パスの変数を nullable にする"),
    ("OpenAPI の型に null を足さない", '        out["type"] = [field["type"], "null"]', "        pass", "null を許す項目"),
    ("OpenAPI の enum に null を足さない", '            out["enum"] = field["enum"] + [None]', "            pass",
     "null を許す項目"),
    ("型に None を足さない", 'return base + " | None" if nullable(field) else base', "return base", "null を許す項目"),
    ("Red テストが null を型の検査から外さない",
     '*(["            if value is None and name in NULLABLE:", "                continue"] if allow_null else []),', "",
     "null を返す正しい実装で緑"),
    ("Red テストが null を許す項目の型を見ない", '"            if value is None and name in NULLABLE:"',
     '"            if name in NULLABLE:"', "null を許す整数の項目に真偽値を返す実装で失敗する"),
    ("null を許す項目の無い機能にも NULLABLE を書く", '*([f"NULLABLE = {tuple(allow_null)!r}"] if allow_null or dynamic or composite else []),',
     'f"NULLABLE = {tuple(allow_null)!r}",', "null を許す項目を書かない生成物は変わらない"),
    ("型を見ない", '"            self.assertTrue(type_fits(OUTPUT_TYPES[name], value),",', '"            self.assertTrue(True,",',
     "型の違う実装で失敗する"),
    ("中間表現の実装のモジュールを読まない",
     '    impl_module = ir.get("impl_module", DEFAULT_IMPL_MODULE)\n    files = {"types.py"',
     '    impl_module = DEFAULT_IMPL_MODULE\n    files = {"types.py"',
     "中間表現の実装のモジュールを使う"),
    ("実装のモジュールの形を見ない", '    if "impl_module" in ir and not NAMING.impl_ok(ir["impl_module"]):',
     "    if False:", "実装のモジュールの形"),
    ("実装のモジュールの最初の部しか見ない", '                                          for part in value.split("."))',
     '                                          for part in value.split(".")[:1])', "実装のモジュールの 2 つ目の部の形"),
    ("実装のモジュールの予約語を許す", "all(NAME.fullmatch(part) and not keyword.iskeyword(part)",
     "all(NAME.fullmatch(part)", "実装のモジュールの予約語の部"),
    ("--check が文字列で比べる", '        if current != (text if isinstance(text, bytes) else text.encode("utf-8")):',
     '        if current.decode("utf-8").splitlines() != text.splitlines():',
     "改行を CRLF に変えた --check"),
    ("予期しない失敗で Issue の本文を消さない", "        if writing:\n            try:\n                clear_issues(repo)",
     "        if False:\n            try:\n                clear_issues(repo)", "仕様のパスに NUL"),
    ("予期しない失敗を捕まえない", "    except Exception as exc:  # 予期しない失敗", "    except ZeroDivisionError as exc:  # 予期しない失敗",
     "書き込みの途中で失敗する"),
    ("巨大なセルの予期しない失敗を捕まえない", "    except Exception as exc:  # 予期しない失敗",
     "    except ZeroDivisionError as exc:  # 予期しない失敗", "巨大なセル"),
    ("メソッドが決まりに無くても入口の重複を見る", "                elif method in METHODS and (method, path) in routes:",
     "                elif (method, path) in routes:", "メソッドが配列"),
    # パスの変数（#289）
    ("パスの変数をクエリで宣言する", 'parameters = [{"name": name, "in": "path"', 'parameters = [{"name": name, "in": "query"',
     "パスの変数"),
    ("パスの変数を宣言しない", "                      for name in in_path]", "                      for name in []]", "パスの変数"),
    ("パスの変数を必須にしない", '"in": "path", "required": True', '"in": "path", "required": False', "パスの変数"),
    ("パスの変数をクエリ・ボディに重ねる",
     '        rest = {name: op["input"][name] for name in op["input"] if name not in in_path}',
     '        rest = dict(op["input"])', "パスの変数"),
    ("パスの変数を持たない入口もボディの型を指す",
     '            body = f"{base}Input" if not in_path else f"{base}Body"\n            if in_path:',
     '            body = f"{base}Body"\n            if True:', "OpenAPI と型"),
    ("ボディを持つ入口にも空の parameters を足す", '        if parameters or op["method"] in NO_BODY:', "        if True:",
     "OpenAPI と型"),
    ("パスの変数を入力と突き合わせない", "        if name not in fields:", "        if False:", "パスの変数が入力に無い"),
    ("波括弧の対を見ない", '    if "{" in PATH_VAR.sub("", path) or "}" in PATH_VAR.sub("", path):', "    if False:",
     "波括弧が対でない"),
    ("閉じ括弧だけを見ない", ' or "}" in PATH_VAR.sub("", path):', ":", "閉じ括弧だけ"),
    ("パスの変数の重複を見ない", "        if names.count(name) > 1:", "        if False:", "パスの変数の重複"),
    ("変数の名前だけが違うパスを見ない", "    if templates.setdefault(template, path) != path:", "    if False:",
     "変数の名前だけが違うパス"),
    # 入口の型の整合（#318）
    ("path パラメータの schema を固定する", '"required": True, "schema": schema_of(op["input"][name])}',
     '"required": True, "schema": {"type": "string"}}', "パスの変数"),
    ("入力の型をボディの項目に縮める", "                schemas[body] = object_schema(rest)",
     '                schemas[body] = object_schema(rest)\n                schemas[f"{base}Input"] = object_schema(rest)',
     "パスの変数"),
    ("ボディの型の項目を必須にしない", "                schemas[body] = object_schema(rest)",
     '                schemas[body] = dict(object_schema(rest), required=[])', "パスの変数"),
    ("クエリを必須にしない", '"in": "query", "required": True', '"in": "query", "required": False', "パスの変数"),
    # Input・パラメータ・ボディから同じ項目が一緒に落ちる——OpenAPI の中だけで比べると見えない
    ("OpenAPI から入力の項目を落とす",
     '        op = feature["operation"]\n        base = pascal(op["id"])\n        schemas[f"{base}Input"]',
     '        op = dict(feature["operation"], input={k: v for k, v in feature["operation"]["input"].items()'
     ' if k != "amount"})\n        base = pascal(op["id"])\n        schemas[f"{base}Input"]', "OpenAPI と型"),
    ("OpenAPI の schema から enum を落とす", '        out["enum"] = field["enum"]\n    if nullable(field):',
     "        pass\n    if nullable(field):", "パスの変数"),
    ("深い入れ子を読めないと言わない", "    except RecursionError:\n        # 版の", "    except ZeroDivisionError:\n        # 版の",
     "深い入れ子"),
    ("ケースの id を int() で並べる", '    digits = case["id"].rsplit("C", 1)[1].lstrip("0")\n    return len(digits), digits',
     '    return 0, str(int(case["id"].rsplit("C", 1)[1]))', "桁の多いケースの id"),
    ("版を値だけで比べる", '    if type(ir.get("spec_ir_version")) is not int or', '    if isinstance(ir.get("spec_ir_version"), bool) or',
     "版が 1.0"),
    ("enum の重複を文字列で数える", "        elif any(a == b for i, a in enumerate(enum) for b in enum[i + 1:]):",
     "        elif len({json.dumps(v) for v in enum}) != len(enum):", "enum の 1 と 1.0"),
    ("真偽値をどの型にも合うとする", '"        return kind == \\"boolean\\"",', '"        return True",',
     "真偽値を整数の項目に返す実装で失敗する"),
    ("型の名前の衝突を見ない", "                elif pascal(oid) in type_names:", "                elif False:", "型の名前が潰れる"),
    ("形式検査のモデルの場所を許す", "        elif versions.is_formal(path.relative_to(whole.resolve()).as_posix()):", "        elif False:",
     "形式検査のモデルを出所にする"),
    ("接頭辞で形式検査のモデルの場所を断る", "        elif versions.is_formal(path.relative_to(whole.resolve()).as_posix()):",
     '        elif path.relative_to(whole.resolve()).as_posix().startswith("spec/formal"):', "接頭辞だけ同じファイルを出所にする"),
    ("ドットの場所を許す", '        elif any(part.startswith(".") for part in path.relative_to(spec_root).parts):', "        elif False:",
     "ドットの場所の仕様"),
    # `surrogates(ir)` の検査には変異を置かない——版を重ねる段（`merge-versions.py` の `render`）が先に断るので、
    # 入力から届かない（殺せると主張しない）
    ("整数を isfinite に渡す", "        return isinstance(value, int) or (isinstance(value, float) and math.isfinite(value))",
     "        return math.isfinite(value) and isinstance(value, (int, float))", "number に桁の大きい整数"),
    ("エラーのケースで error を期待しない",
     '            expected = case["expected"] if "expected" in case else {"error": case["error"]}\n            if is_dynamic(case):',
     '            expected = case.get("expected", {})\n            if is_dynamic(case):', "正しい実装で緑"),
    ("ケースを 1 つしか作らない", '    for case in all_cases(feature):\n        refs',
     '    for case in all_cases(feature)[:1]:\n        refs',
     "Red テストが失敗する"),
    ("中間表現の指紋を取らない",
     "            f\"- 中間表現: `{merged(IR_PATH)}` の `{feature['id']}`（機能の指紋: `{fingerprint(feature)}`）\",",
     "            f\"- 中間表現: `{merged(IR_PATH)}` の `{feature['id']}`（機能の指紋: `{sha256(b'')}`）\",", "本文から辿れる"),
    ("Q&A の回答を写さない", "        lines.append(f\"| {no} | {cell(row['質問'])} | {cell(row['回答'])} | {cell(row['反映先'])} |\")",
     "        lines.append(f\"| {no} |\")", "本文から辿れる"),
    ("ケースの Q&A を本文に集めない", '    refs = set(feature["qa"]) | {no for _, case in rows for no in case.get("qa", [])}',
     '    refs = set(feature["qa"])', "本文から辿れる"),
    ("GET にも本文を付ける", '        if op["method"] in NO_BODY:', "        if False:", "OpenAPI と型"),
    ("--check が残った Red テストを見ない", "    for rel in leftovers(out, contract):\n        if not (out / rel).exists():",
     "    for rel in []:\n        if not (out / rel).exists():", "消した機能の Red テストが残る --check"),
    ("書くときに残った Red テストを消さない", "    for rel in leftovers(out, contract):\n        (out / rel).unlink(missing_ok=True)",
     "    for rel in []:\n        (out / rel).unlink(missing_ok=True)", "消した機能の Red テストを消す"),
    ("印の無いテストも消す", "            if GENERATED in head:", "            if True:", "消した機能の Red テストを消す"),
    ("--check が中身を比べない", '        if current != (text if isinstance(text, bytes) else text.encode("utf-8")):', "        if False:", "手で直した後の --check"),
    ("機能の並びを保たない", '    return sorted(ir["features"], key=lambda f: f["id"])', '    return list(ir["features"])[::-1]',
     "本文から辿れる"),
    # ---- 版
    ("v1 だけを読む", "versions.merge(docs, upto)", "versions.merge(docs, 1)", "v2 で機能を変える"),
    # ---- 追加・変更・削除（段 5d）
    ("前の版と比べない", "    if number == 1:\n        return 0, [], [Change(ADD", "    if True:\n        return 0, [], [Change(ADD",
     "v2 で機能を変える"),
    ("削除を変更と書く", "diffs.REMOVED: REMOVE}", "diffs.REMOVED: MODIFY}", "v2 で機能を消す"),
    ("ケースの期待の違いを見ない", "literal(canonical(case[\"input\"])), literal(canonical(expected))\n", "literal(canonical(case[\"input\"]))\n",
     "v2 で機能を変える"),
    ("題だけの違いを変化に数える", "literal(canonical(case[\"input\"])), literal(canonical(expected))\n",
     "literal(canonical(case[\"input\"])), literal(canonical(expected)), case[\"title\"]\n", "v2 でケースを足し・消し・題を変える"),
    ("消したケースを書かない", "    if gone:\n", "    if False:\n", "v2 でケースを足し・消し・題を変える"),
    ("再現コマンドに版を書かない", 'command = f"merge-versions.py {DOCS} {MERGED_DIR} --upto {number}"',
     'command = f"merge-versions.py {DOCS} {MERGED_DIR}"', "v3 を足しても本文の指紋が合う"),
    # ---- 機能の指紋（#290）
    ("全体の sha256 を本文に書く（#290 の前）",
     "            f\"- 中間表現: `{merged(IR_PATH)}` の `{feature['id']}`（機能の指紋: `{fingerprint(feature)}`）\",",
     "            f\"- 中間表現: `{merged(IR_PATH)}` の `{feature['id']}`（機能の指紋: `{sha256(loaded.raw)}`）\",",
     "関係の無い機能を直しても指紋は変わらない"),
    ("指紋の式を dev-loop の写しとずらす", 'separators=(",", ":")))', 'separators=(", ", ":")))', "本文から辿れる"),
    ("撤去の仕様の原文を前の版の全体の外で書く（#290 の前）", '"・".join(f"`{old_dir}/{s}`" for s in feature["source"])',
     '"・".join(f"`{s}`" for s in feature["source"])', "v2 で機能を消す"),
    ("撤去の前の版の全体を作業中の版で作る", 'old_command = f"merge-versions.py {DOCS} {old_dir} --upto {number - 1}"',
     'old_command = f"merge-versions.py {DOCS} {old_dir} --upto {number}"', "v2 で機能を消す"),
    # 検査だけ飛ばし、中間表現は返す形にする——`if code:` を潰すと None を読んで落ち、意味ではなく例外で殺される
    ("前の版の中間表現を検査しない", "        problems = check_ir(ir, whole, answered, path_rules=gate, provisional=provisional, naming=naming_for(rendered))\n",
     "        problems = check_ir(ir, whole, answered, path_rules=gate, provisional=provisional, naming=naming_for(rendered)) if gate else []\n",
     "前の版の中間表現が決まりに反する"),
    ("前の版にもパスの変数の決まりを当てる", "check_ir(ir, whole, answered, path_rules=gate,",
     "check_ir(ir, whole, answered, path_rules=True,", "前の版だけパスの変数が入力に無い"),
    ("今の版にもパスの変数の決まりを当てない", "check_ir(ir, whole, answered, path_rules=gate,",
     "check_ir(ir, whole, answered, path_rules=False,", "前の版のパスの変数を直さない"),
    # #361: 前の版の Q&A の状態を直接見る（#358）・名指し（#335）・凍結した前の版（#357）
    ("前の版の Q&A の状態を見ない", "    unsettled = unsettled_qa(rendered, loaded.provisional)\n", "    unsettled = []\n",
     "前の版に指していない暫定反映の行がある"),
    ("前の版の暫定反映だけを見る", "if row[\"状態\"].strip() != qa.DONE and not (provisional and qa.is_provisional(row) and no in cited)]",
     'if row["状態"].strip() == qa.PROVISIONAL]',
     "前の版に指していない確認中の行がある"),
    ("前の版の内部の表を見ない", "    for path in (QA_PATH, INTERNAL_QA_PATH):\n        if path in rendered:",
     "    for path in (QA_PATH,):\n        if path in rendered:", "前の版の内部の表に確認中の行がある"),
    ("前の版の確認中なら名指ししない", "    if unsettled:\n", "    if any(s == qa.PROVISIONAL for _, s in unsettled):\n",
     "前の版で確認中だった Q&A（名指し）"),
    ("名指しで今の版を確かめさせる", "`--check --upto {number - 1}` が 0 にならない", "`--check --upto {number}` が 0 にならない",
     "前の版で暫定だった Q&A を後の版で確定する"),
    ("凍結を見ない（いつも止める）", "        tag, edited = released(loaded.docs.parent, number - 1)\n", "        tag, edited = None, []\n",
     "凍結した前の版が崩れている"),
    ("凍結していなくても止めない", "        tag, edited = released(loaded.docs.parent, number - 1)\n", '        tag, edited = "release-v0", []\n',
     "前の版に指していない暫定反映の行がある"),
    ("凍結した前の版で全部を追加にしない", "return 0, out, [Change(ADD, f) for _, f in sorted(now.items())], distrusted",
     "return 0, out, [], distrusted", "凍結した前の版が崩れている"),
    ("凍結した前の版で撤去を名指ししない", "        if dropped:\n", "        if False:\n",
     "凍結した前の版が崩れている（撤去を名指し）"),
    ("凍結しても崩れていない前の版は信じる（崩れていなくても全部を追加にする）", "    if unsettled:\n",
     "    if unsettled or released(loaded.docs.parent, number - 1)[0]:\n", "凍結した前の版が崩れていない"),
    ("親のリポジトリのタグを読む", "Path(top.stdout.strip()).resolve() != repo.resolve()", "False",
     "親のリポジトリのタグで凍結と読まない"),
    ("浅い clone を見ない", 'shallow.stdout.strip() != "false"', "False", "凍結を判定できない（浅い clone）"),
    # 1 パス目の指摘対応（P1-1・P1-2・P1-4・P1-6・P1-9）
    ("凍結のタグの時点と比べない", "    code, lines = frozen.check(repo, only=number)\n", "    code, lines = 0, []\n",
     "凍結した前の版がタグの後に直されている"),
    # 2 パス目の指摘対応（P2-1）
    ("凍結の確かめを前の版に絞らない（直された他の版）", "frozen.check(repo, only=number)", "frozen.check(repo)",
     "他の版のタグの後の直しで止めない"),
    ("凍結の確かめを前の版に絞らない（版の無い他のタグ）", "frozen.check(repo, only=number)", "frozen.check(repo)",
     "他の版のタグの時点に版が無くても判定する"),
    ("タグの時点に版が無くても凍結と読む", "    if code == 2:\n        raise Unjudged(", "    if False:\n        raise Unjudged(",
     "凍結のタグの時点に前の版が無い"),
    ("凍結した版が直されていても止めない", "        if edited:\n", "        if False:\n",
     "凍結した前の版がタグの後に直されている"),
    ("別の版のタグでも凍結と読む", "if n == number), None)", "if True), None)", "別の版のタグで凍結と読まない"),
    ("git を起動できないのを判定していないと言わない", "        except OSError as exc:\n            raise Unjudged(f\"git を起動できない",
     "        except ValueError as exc:\n            raise Unjudged(f\"git を起動できない", "凍結を判定できない（git を起動できない）"),
    ("凍結の経路でも変わっていない機能を省いたと言う", "if loaded.number > 1 and before.trusted else",
     "if loaded.number > 1 else", "凍結した前の版が崩れている"),
    # `check_qa_refs` の状態の行（`は状態が {state}`）は、今の版では関門が、前の版では `unsettled_qa` が先に止めるので
    # 届かない——変異を入れても殺せない（等価変異）。守りとして残すが変異には入れない（#361）
    ("期待に無い項目の型も見る", "and not widened(was.get(name), now.get(name)) for name in expected)", "and not widened(was.get(name), now.get(name)) for name in now)",
     "Red の状態: v2 で出力の項目を足す"),
    ("型を広げたのを変化に数える", 'WIDENED = {("integer", "number")}', "WIDENED = set()", "Red の状態: v2 で型を広げる"),
    ("impl_module の変化を見ない", "    if before.impl_module != impl_of(", "    if False and before.impl_module != impl_of(",
     "v2 で impl_module だけ変える"),
    ("--upto で書くのを断らない", "        if not (args.check or args.dry_run):\n", "        if False:\n", "--upto で書く"),
    ("--upto を渡さない", "load(repo, args.upto, args.provisional)", "load(repo, None, args.provisional)", "前の版の時点の --check"),
    ("回帰の失敗を見ない", '            if got != "pass":\n                problems.append(f"{name}: {CASE_KEPT}',
     '            if False:\n                problems.append(f"{name}: {CASE_KEPT}', "Red の状態: 回帰が壊れた実装"),
    # ---- 実装の状態（#294）
    ("前の版の Red テストを当てない", "        previous = previous_outcomes(repo, before, generator)", "        previous = {}",
     "Red の状態: 変更をもう実装した"),
    ("--in-progress を無視する", "        elif in_progress:", "        elif False:", "Red の状態: 作り直し（変更を実装済み）"),
    ("もう緑を止める（#294 の前）", '        elif was in (None, "pass"):\n            satisfied.append(name)',
     '        elif False:\n            satisfied.append(name)', "Red の状態: 既存の振る舞いのケースを足す"),
    ("どちらの版でも失敗を見ない", '        elif got != "pass" and was not in (None, "pass") and (got, was)', "        elif False and (got, was)",
     "Red の状態: どちらの版の期待も満たさない"),
    ("作り直しでは、どちらの版でも失敗を見ない", '        elif got != "pass" and was not in (None, "pass") and (got, was)',
     '        elif not in_progress and got != "pass" and was not in (None, "pass") and (got, was)',
     "Red の状態: どちらの版の期待も満たさない（作り直し）"),
    ("作り直しでも乖離だけを挙げる（#300 の前）", 'if in_progress\n                               else', 'if False\n                               else',
     "Red の状態: どちらの版の期待も満たさない（作り直し）"),
    ("既定の経路でも作りかけの実装を挙げる", 'if in_progress\n                               else', 'if True\n                               else',
     "Red の状態: どちらの版の期待も満たさない"),
    ("前の版の「実装が無い」を食い違いに数える", ' and (got, was) != ("missing", "missing"):', ":",
     "Red の状態: 実装が無く、変更のケースだけ"),
    ("前の版だけの「未実装」を食い違いに数えない（2 パス目の前）", 'was not in (None, "pass") and (got, was) != ("missing", "missing"):',
     'was not in (None, "pass", "missing"):', "Red の状態: 関数を改名し、どちらの版でもない値"),
    ("作業中の版の「未実装」を食い違いに数えない（#298 の前）", ' and (got, was) != ("missing", "missing"):',
     ' and got != "missing":', "Red の状態: 関数を改名し、旧名だけ誤った値で残す"),
    ("作業中の版のエラーを一律に止める（2 パス目の前）", '            if got == "error" and was == "pass":\n                got = "fail"',
     '            if False:\n                got = "fail"', "Red の状態: 入力を改名する（前の版の実装）"),
    ("作業中の版のエラーを失敗の代わりにする", '            if got == "error" and was == "pass":\n                got = "fail"',
     '            if got == "error":\n                got = "fail"', "Red の状態: 必須の入力を足し、前の版でも失敗する実装"),
    ("バイトコードを書く", '[sys.executable, "-B", "-c", DRIVER', '[sys.executable, "-c", DRIVER',
     "Red の状態: 撤去と追加（前の版の実装）"),
    ("前の版のエラーを一律に止める", '            elif was == "error" and got == "pass":\n                was = "fail"',
     '            elif False:\n                was = "fail"', "Red の状態: 作り直し（入力の改名を実装済み）"),
    ("前の版のエラーを緑の代わりにする", '            elif was == "error" and got == "pass":\n                was = "fail"',
     '            elif was == "error":\n                was = "pass"', "Red の状態: 入力の改名と、どちらの版でもない値"),
    ("--in-progress を --red-check 以外でも受け付ける", "    if args.in_progress and not args.red_check:", "    if False:",
     "--check に --in-progress"),
    ("撤去の受入基準を全部緑に戻す（#294 の前）", "を撤去し、{KEPT_GREEN}。**", "を撤去し、ほかの Red テストがすべて緑のままであること。**",
     "撤去の受入基準は前後を比べる"),
    ("変更の受入基準を全部緑に戻す（#294 の前）", "**ほかの機能は、{KEPT_GREEN}**",
     "**ほかの機能の Red テストも緑のままであること。**", "v2 で機能を変える"),
    ("前の版の Red テストを scaffold/tests に置く", '        tests = Path(tmp) / "tests"',
     '        tests = repo / OUT_DIR / "tests"', "Red の状態: 撤去と追加（前の版の実装）"),
    ("実装が無くても回帰を判定したと言う", "    if expected and green and all(", "    if False and all(",
     "Red の状態: v2 で実装が無い"),
    ("--red-check が鮮度を見ない", "    if args.red_check:\n        problems = mock_missing + stale(repo / OUT_DIR, contract, loaded.generator is None, loaded.generator)\n        if problems:",
     "    if args.red_check:\n        problems = mock_missing + stale(repo / OUT_DIR, contract, loaded.generator is None, loaded.generator)\n        if False:", "Red の状態: scaffold が古い"),
    ("画面の関門を当てない（#1097）", "    code, lines = screens.check(docs, upto) if design_gate else (0, [])", "    code, lines = (0, [])",
     "画面の表: screen-spec が見つからなければ 2 で止める（#1097）"),
    ("画面の関門の 4 を 1 にする", "        return (1 if code == screens.EXIT_FAIL else 2), [", "        return 1, [",
     "画面の表: screen-spec が見つからなければ 2 で止める（#1097）"),
    ("前の版の時点にも画面の関門を当てる", "    code, lines = screens.check(docs, upto) if design_gate else (0, [])",
     "    code, lines = screens.check(docs, upto)", "画面の表: --upto で前の版を確かめるときは当てない"),
    ("重ね合わせの誤りを見ない", '    if problems:\n        return 1, problems + ["版の重ね合わせ',
     '    if False:\n        return 1, problems + ["版の重ね合わせ', "重ね合わせが決まりに反する"),
    ("一時ディレクトリの名前で言う", "return [line.replace(str(whole), MERGED_DIR) for line in lines]", "return lines",
     "v2 の Q&A が確認中"),
    ("本文に重ね合わせた全体の場所を書かない", 'return f"{MERGED_DIR}/{path}"', "return path", "本文から辿れる"),
    # #2141: 画面でも確かめる印
    ("印の小見出しを書かない", '        lines += ["", SCREEN_HEADING, ""] + screen_section(feature, loaded, before if change.kind == MODIFY else None)', "        pass", "画面: 印のあるケースを Red テストとは別に本文に写す"),
    ("撤去の本文にも印の小見出しを付ける", "    if change.kind != REMOVE and screen_marks(feature):", "    if screen_marks(feature):",
     "画面: 消した機能の本文には小見出しを付けない"),
    ("印の無い機能にも小見出しを付ける", "    if change.kind != REMOVE and screen_marks(feature):", "    if change.kind != REMOVE:", "画面: 印が無ければ小見出しも件数も出ない"),
    ("印の無いケースも写す", "        if SCREEN in case.get(ALSO, []):", '        if "ref" in case:', "画面: 印のあるケースを Red テストとは別に本文に写す"),
    ("決定表の行の印を読まない", "            if SCREEN in rule.get(ALSO, []):", "            if False:", "画面: 決定表の行の印は行ごとに 1 度だけ写す"),
    ("同じ番号の表記の違いをまとめない", 'found.setdefault(bare_number(case["ref"]), [case["ref"], [], False])', 'found.setdefault(case["ref"], [case["ref"], [], False])',
     "画面: 同じ番号のケースは 1 行にまとめる"),
    ("テストケースの表の行を先に引かない", "    return {**first, **{number: [found] for number, found in cases.items()}}", "    return {**{number: [found] for number, found in cases.items()}, **first}", "画面: 同じ番号の行はテストケースの表から写す"),
    ("決定表の行の原文を引かない", "    return {**first, **{number: [found] for number, found in cases.items()}}", "    return {number: [found] for number, found in cases.items()}", "画面: 決定表の行の印は行ごとに 1 度だけ写す"),
    ("仕様の行に表の見出しを付けない", '                lines += ["", *header]\n            lines.append(row)', '                lines += [""]\n            lines.append(row)',
     "画面: 印のあるケースを Red テストとは別に本文に写す"),
    ("行の引けない番号を黙って落とす", '    if missing:\n        lines += ["", "機能の `source`', '    if False:\n        lines += ["", "機能の `source`',
     "画面: 表の行でない番号は番号だけを挙げる"),
    ("生成器の無い言語でも Red テストと言う", '    tests = "上の受入基準の表のケースを書き起こしたテスト" if loaded.generator is None else "上の Red テスト"', '    tests = "上の Red テスト"',
     "画面: 生成器の無い言語では受入基準の表のケースと言う"),
    ("内訳に画面でも確かめる件数を出さない", '（うち画面でも確かめる {sum(1 for n in in_red if n in marked)} 件）" if marked else ""', '" if marked else ""',
     "画面: --dry-run の内訳にも画面でも確かめる件数を出す"),
    ("印が無くても件数を出す", 'if n in marked)} 件）" if marked else ""', 'if n in marked)} 件）"', "画面: 印が無ければ小見出しも件数も出ない"),
    ("Red テストの全部を画面でも確かめる件数に数える", "sum(1 for n in in_red if n in marked)", "len(in_red)", "画面: 印のあるケースを Red テストとは別に本文に写す"),
    ("仕様のテストケースでない印を知らせない", "    if outside:\n", "    if False:\n", "画面: 表の行でない番号は番号だけを挙げる"),
    ("ケースの印の形を見ない", "            if ALSO in case:\n                problems += check_also(at, case)", "            if False:\n                problems += check_also(at, case)",
     "画面: 重複"),
    ("決定表の行の印の形を見ない", "            if ALSO in rule:\n                problems += check_also(rat, rule)", "            if False:\n                problems += check_also(rat, rule)",
     "画面: 決定表の行の知らない値"),
    ("印の知らない値を通す", "for v in value if v not in ALSO_VALUES]", "for v in value if False]", "画面: 知らない値"),
    ("印の空の配列を通す", "    if not isinstance(value, list) or not value:\n        return [f\"{at}.{ALSO}: {'・'", "    if not isinstance(value, list):\n        return [f\"{at}.{ALSO}: {'・'",
     "画面: 空の配列"),
    ("印の重複を通す", "    if not problems and len(set(value)) != len(value):", "    if False:", "画面: 重複"),
    ("コードブロックの中の行も写す", "            fence = opened.group(1)\n            lines.append(\"\")", "            lines.append(\"\")", "画面: コードブロックとコメントの中の行は写さない"),
    ("コメントの中の行も写す", 'lambda m: "\\n" * m.group(0).count("\\n")', "lambda m: m.group(0)", "画面: コードブロックとコメントの中の行は写さない"),
    ("同じ番号の行の最初だけを写す", "        for row, header in found:\n            if header != previous:", "        for row, header in found[:1]:\n            if header != previous:",
     "画面: 同じ番号の行が 2 つの表にあれば全部を写して挙げる"),
    ("同じ番号の行が 2 つ以上あると言わない", "    if several:\n", "    if False:\n", "画面: 同じ番号の行が 2 つの表にあれば全部を写して挙げる"),
    ("テストケースの行を source の中だけで引く", "        if row in headers[rel]:", "        if row in headers[rel] and rel == 'spec/order.md':", "画面: source の外の表に在るテストケースの行を写す"),
    ("前の版のテストケースの行を引かない", "spec_texts(rendered, before_ir), case_table_rows(rendered)", "spec_texts(rendered, before_ir), {}",
     "画面: v2 で source の外の印の無い行だけが変わっても変更にしない"),
    ("空白の詰め方の違いも行の変化に数える", '[part.strip(" \\t\\u3000\\u00a0") for part in row_cells(row)]', "[row]",
     "画面: v2 で表の整形だけが変わっても変更にしない"),
    ("文言の中の空白の違いを行の変化に数えない", '[part.strip(" \\t\\u3000\\u00a0") for part in', '[" ".join(part.split()) for part in',
     "画面: v2 で文言の中の全角の空白だけが変わっても変更にする"),
    ("文言の中の空白の数の違いを行の変化に数えない", '[part.strip(" \\t\\u3000\\u00a0") for part in', '[re.sub(" +", " ", part.strip(" \\t\\u3000\\u00a0")) for part in',
     "画面: v2 で文言の中の空白の数だけが変わっても変更にする"),
    ("端の全角の空白の違いも行の変化に数える", 'part.strip(" \\t\\u3000\\u00a0")', 'part.strip(" \\t\\u00a0")', "画面: v2 でセルの端の全角の空白だけが付いても変更にしない"),
    ("端の NBSP の違いも行の変化に数える", 'part.strip(" \\t\\u3000\\u00a0")', 'part.strip(" \\t\\u3000")', "画面: v2 でセルの端の NBSP だけが消えても変更にしない"),
    ("逃がした縦棒でもセルを切る", "part in row_cells(row)]", 'part in row.strip("|").split("|")]',
     "画面: v2 で文言の中の逃がした縦棒の隣の全角の空白だけが変わっても変更にする"),
    ("等幅の中の縦棒でもセルを切る", r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)|\\.|\|", r"\\.|\|", "画面: v2 で等幅の中の縦棒の隣の全角の空白だけが変わっても変更にする"),
    ("逃がした逆斜線の後ろの縦棒でセルを切らない", r"(?!`)|\\.|\|", r"(?!`)|\\\||\|", "画面: v2 で逆斜線で終わるセルの端の空白だけが変わっても変更にしない"),
    ("後ろの空のセルも比べる", "            while cells and not cells[-1]:", "            while False:", "画面: v2 で行の後ろの空のセルに全角の空白が付いても変更にしない"),
    ("空白の違いだけの同じ行を 2 つに数える", "            if (cells, header) not in kept:", "            if True:", "画面: v2 で同じ行の片方の端の全角の空白だけが変わっても変更にしない"),
    ("見出しの違いも行の変化に数える", "return [cells for cells, _ in kept]", "return [cells + list(header) for cells, header in kept]",
     "画面: v2 で表の整形だけが変わっても変更にしない"),
    ("変わった機能に印の変更をもう 1 件足す", "        if key in old and key not in moved and (rows := moved_marks", "        if key in old and (rows := moved_marks",
     "画面: v2 で機能と印のある行が一緒に変わっても本文は 1 件"),
    ("印のある行の変わった機能を課題一覧（案）に載せない", " and c.before == c.feature and not c.screen_moved)]", " and c.before == c.feature)]", "画面: v2 で印のある仕様の行だけが変われば変更にする"),
    ("番号の飾りを外さない", '.strip().strip("`*_").strip()', ".strip()", "画面: 番号の飾りを外して引く"),
    ("印のケースを番号の順に並べない", '    for case in sorted(feature["cases"], key=case_order):\n        if SCREEN in', '    for case in feature["cases"]:\n        if SCREEN in',
     "画面: ケースの番号の順に並べ、題の縦棒を逃がす"),
    ("印の題の縦棒を逃がさない", '"／".join([cell(case["title"]) for case in cases]', '"／".join([case["title"] for case in cases]', "画面: ケースの番号の順に並べ、題の縦棒を逃がす"),
    ("印のある行の変化を変更に数えない", "        if key in old and key not in moved and (rows := moved_marks(f, loaded, before)):", "        if False:",
     "画面: v2 で印のある仕様の行だけが変われば変更にする"),
    ("行の変わった番号を本文に挙げない", "    if moved:\n        lines += [\"\", \"前の版から", "    if False:\n        lines += [\"\", \"前の版から", "画面: v2 で印のある仕様の行だけが変われば変更にする"),
    ("印の無い番号の行の変化も数える", "    return [ref for ref, _, _ in screen_marks(feature) if bare_number(ref) in marked\n            and words(rows.get(bare_number(ref), [])) != words(old_rows.get(bare_number(ref), []))]",
     "    return [n for n in rows if words(rows[n]) != words(old_rows.get(n, []))]", "画面: v2 で印の無い仕様の行だけが変わっても変更にしない"),
    ("印に ref を求めない", '    if "ref" not in item:\n        problems.append(f"{at}.{ALSO}', '    if False:\n        problems.append(f"{at}.{ALSO}', "画面: ref が無い"),
    ("トレースのケースに印を許さない", '{"id", "title", TRACE}, {"qa", "ref", ALSO})', '{"id", "title", TRACE}, {"qa", "ref"})', "画面: トレースのケースにも印を書ける"),
    # #1898: 決定表のケース
    ('決定表のケースを Red テストに出さない', '    return sorted(feature["cases"], key=case_order) + (table_cases(feature) if TABLES in feature else [])\n', '    return sorted(feature["cases"], key=case_order)\n', '決定表: 1 つの組み合わせだけ違う実装に赤（陽性対照）'),
    ('決定表を検査しない', '        if TABLES in feature:\n            problems += check_tables(', '        if False:\n            problems += check_tables(', '決定表: 抜けを名指して止まる'),
    ('決定表の上限・抜け・矛盾を見ない', '        _, stops = dtable.judge(fields_in, rules)\n', '        stops = []\n', '決定表: 上限を超えたら間引かずに止まる'),
    ('決定表の行の番号を原文に照らさない', '            problems += check_ref(f"{rat}.ref", rule["ref"], feature.get("source"), whole)\n', '', '決定表: 行の番号が原文に無い'),
    ('決定表の error を errors に照らさない', '            elif rule["error"] not in errors:\n', '            elif False:\n', '決定表: error が errors に無い'),
    ('決定表の expected に $any を通す', '                if contains_dynamic(rule["expected"]):\n', '                if False:\n', '決定表: expected に $any を書けない'),
    ('決定表の expected の型を見ない', '                    problems += check_values(f"{rat}.expected", rule["expected"], fields_out)\n', '                    pass\n', '決定表: expected の型が出力に合わない'),
    ('決定表の行の qa を見ない', '                problems += check_qa_refs(f"{rat}.qa", rule["qa"], answered, provisional)\n', '                pass\n', '決定表: 行の qa が Q&A 表に無い'),
    ('決定表の base を見ない', '        if base is None:\n            problems.append(f"{at}.base:', '        if False:\n            problems.append(f"{at}.base:', '決定表: base が入出力のケースでない'),
    ('条件に無い項目に base の値を入れない', '"input": {**base, **combo}, "ref": rule["ref"]}', '"input": dict(combo), "ref": rule["ref"]}', '決定表: 条件に無い項目は base の値'),
    ('決定表のケースに行の番号を結ばない', 'case = {"id": f"{feature[\'id\']}-T{tindex}-C{cindex}", "title": f"決定表 {rule[\'ref\']}: {dtable.label(combo)}",', 'case = {"id": f"{feature[\'id\']}-T{tindex}-C{cindex}", "title": f"決定表: {dtable.label(combo)}",', '決定表: 全組み合わせを Red テストにする'),
    ('v2 の比べで決定表のケースを見ない', '    old = {c["id"]: c for c in all_cases(change.before)}\n', '    old = {c["id"]: c for c in change.before["cases"]}\n', '決定表: v2 で行の結果を変える'),
    ('--red-check で決定表のケースを判定しない', '    expected = [test_id(f, c) for f in features_of(loaded.ir) for c in all_cases(f)]\n', '    expected = [test_id(f, c) for f in features_of(loaded.ir) for c in f["cases"]]\n', '決定表: --red-check が決定表のケースも判定する'),
    ('今の版の暫定反映の照合で決定表の行の qa を数えない', '               + [n for t in feature.get(TABLES, []) for r in t["rules"] for n in r.get("qa", [])])', '               + [])', '決定表: --provisional で行の qa だけが指す暫定反映'),
    ('前の版の暫定反映の照合で決定表の行の qa を数えない', 'c.get("qa") for c in cases + rules if isinstance(c, dict)]:', 'c.get("qa") for c in cases if isinstance(c, dict)]:', '決定表: --provisional で前の版の行の qa だけが指す暫定反映を確定する'),
    ('決定表の行の全部を Red テストに数えない', '    red |= {unicodedata.normalize("NFKC", rule["ref"]).strip() for feature in features_of(ir) for table in feature.get(TABLES, [])\n            for rule in table["rules"]}', '    pass', '決定表: 同じ結果の重なりは止めない'),
    ('決定表のケースと書いたケースの食い違いを見ない', '                problems += table_clashes(f"{where}.{TABLES}", feature, fields_out)\n', '                pass\n', '決定表: 手で書いたケースと同じ入力に違う結果を期待すれば止まる'),
    ('土台の本文で決定表のケースを数えない', '    total = sum(len(all_cases(f)) for f in features)  # 決定表のケース', '    total = sum(len(f["cases"]) for f in features)  # 決定表のケース', '決定表: 土台の本文のケースの数に決定表のケースを数える'),
    ('機能の形の違反があっても食い違いを比べる', '            if len(problems) == before:\n', '            if True:\n', '決定表: 崩れたケースがあっても違反を名指して止まる'),
    ('食い違いの比べで順を問う配列も並べ替える', '        if field.get(UNORDERED) is True:\n            items.sort(', '        if True:\n            items.sort(', '決定表: 順を問う配列の並びだけが違えば止まる'),
    ('食い違いの比べで順を問わない配列を並べ替えない', '        if field.get(UNORDERED) is True:\n            items.sort(', '        if False:\n            items.sort(', '決定表: 順を問わない配列の並びの違いは止めない'),
    ('食い違いの比べで整数の値の数を整数にしない', '    if isinstance(value, float) and value.is_integer():\n        return int(value)\n    return value\n', '    return value\n', '決定表: 整数の値の数の違いは止めない'),
    ('食い違いの比べで配列の要素へ再帰しない', '        items = [loose(item, field.get("items")) for item in value]\n', '        items = list(value)\n',
     '決定表: 順を問う配列の中の順を問わない配列の並びの違いは止めない'),
    ('tables を機能のキーに許さない', '{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, TABLES, FORMAL_KEY})', '{CALLED_BY, OUT_OF_SCOPE, NFR, BRANCHES_KEY, REFS, ACCEPTANCE, FORMAL_KEY})', '決定表: 正しい実装は緑'),
]

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def build(root: Path, case: Case) -> Path:
    assert_in_tmp(root)
    if case.record is not None:
        (root / "spec-review").mkdir(parents=True)
        for number in range(1, 10):
            (root / "spec-review" / f"v{number}.csv").write_text(case.record, encoding="utf-8")
    base = root / case.root
    (base / "shared").mkdir(parents=True)
    (base / "spec").mkdir(parents=True)
    qa = HEADER + QA_DONE + QA_DONE2 if case.qa is None else case.qa
    if qa and case.infra:
        if "Q-F-001," not in qa:
            qa += INFRA_QA_ROWS
        (base / "shared" / "infra.csv").write_text(INFRA_DECIDED, encoding="utf-8")
    if qa:
        (base / "shared" / "qa.csv").write_text(qa, encoding="utf-8")
    for rel, body in (case.spec or {"order.md": SPEC}).items():
        (base / "spec" / rel).write_text(body, encoding="utf-8")
    if case.raw is not None:
        if case.raw:
            (base / "spec" / "spec_ir.json").write_text(case.raw, encoding="utf-8")
    else:
        ir = (case.ir or ONE)(IR)
        (base / "spec" / "spec_ir.json").write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")
    for rel, body in case.extra.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    if case.impl is not None:
        (root / "spec_impl.py").write_text(case.impl, encoding="utf-8")
    return root


def run_case(scripts: Path, work: Path, case: Case) -> tuple[bool, str]:
    repo = build(work / "repo", case)
    # `deterministic` は `repo.parent / "scripts"` を使う
    shutil.copytree(scripts, work / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    command = [sys.executable, "-I", str(work / "scripts" / TARGET), "--repo", str(repo)]
    if case.generate_first:
        first = subprocess.run(command, capture_output=True, text=True, env=hermetic_env())
        if first.returncode != 0:
            return False, f"前段の生成が失敗した: {first.stdout}{first.stderr}"
    if case.pre:
        case.pre(repo)
    proc = subprocess.run(command + list(case.args), capture_output=True, text=True, env={**hermetic_env(), **(case.env or {})})
    out = proc.stdout + proc.stderr
    if proc.returncode != case.code:
        return False, f"exit={proc.returncode}（期待 {case.code}）{out[-400:]}"
    if case.text and case.text not in out:
        return False, f"出力に {case.text!r} が無い: {out[-400:]}"
    if case.absent and case.absent in out:
        return False, f"出力に {case.absent!r} がある: {out[-400:]}"
    if case.post:
        problem = case.post(repo)
        if problem:
            return False, problem
    # 作った OpenAPI はどの試料でもパスの変数を宣言し（#289）、パラメータとボディで入力の型を復元できる（#318）。
    # post を持たない試料にも当てる
    openapi = repo / "scaffold" / "openapi.json"
    if case.code == 0 and openapi.is_file():
        doc = json.loads(openapi.read_text(encoding="utf-8"))
        # 生成器の無い言語（#2015）なら `types.py` は無い——OpenAPI の中だけを見る
        typed = repo / "scaffold" / "types.py"
        problem = path_params_problem(doc) or (input_split_problem(doc, typed.read_text(encoding="utf-8")) if typed.is_file() else None)
        if problem:
            return False, problem
    return True, ""


# 大文字小文字を区別しないファイルシステムでだけ当てる変異（名前 → 理由）。区別するファイルシステムでは、綴りの違う
# `NFR.csv` は本体の検査が無くても開けないので、試料がその変異を判別しない（#852 の狭いパスの N1）
FOLDING_ONLY = {"表の名前の綴りを見ない": "綴りの違う表の名前を開けるのは大文字小文字を区別しないファイルシステムだけで、区別するなら本体の検査が無くても「表が無い」になる",
                "参考資料が在るかを resolve で見る": "大文字小文字だけ違う綴りのファイルを開けるのは区別しないファイルシステムだけで、区別するなら変異の後も「無い」になる（#951）",
                "source の綴りを文字列で正規化して原文を引く（#1317 の前の形）":
                    "大文字小文字だけ違う `source` を `check_source` が通すのは区別しないファイルシステムだけで、区別するなら変異の前も後も「無い」で止まる（#1317）"}
# 大文字小文字を区別するファイルシステムで期待を差し替える試料（名前 → (終了コード, 出力の文言)）。区別するなら
# `check_source` が綴りの違う `source` を止めるので、生成まで届かない（#1317）
FOLDING_CASES = {FOLDED_SOURCE_CASE: (1, "F-001.source: spec/Order.md が無い")}
skipped: list[str] = []


def case_folding(where: Path) -> bool:
    """`where` の下のファイルシステムが大文字小文字を区別しないか（OS の名前ではなく、実際に作って確かめる）。"""
    probe = where / "case-probe"
    probe.mkdir()
    (probe / "nfr.csv").write_text("", encoding="utf-8")
    return (probe / "NFR.csv").exists()


def table_cells(markdown: str, heading: str) -> list[str]:
    section = markdown.split(heading, 1)[1].split("\n#", 1)[0]
    return re.findall(r"^\| `([^`]+)` \|", section, flags=re.MULTILINE)


def constant(source: str, name: str):
    found = re.search(rf"^{name} = (.+)$", source, flags=re.MULTILINE)
    return ast.literal_eval(found.group(1)) if found else None


# 入口の捕捉（#286）。`argparse` の解釈で ValueError を投げさせ、`__main__` から走らせる
ENTRY_GUARD = "    except Exception as e:  # 想定外の例外も「判定していない」（2）"
UNEXPECTED_RUNNER = """
import argparse, runpy, sys
def parse_args(self, *args, **kwargs):
    raise ValueError("試料")
argparse.ArgumentParser.parse_args = parse_args
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def entry_caught(script: Path, cwd: Path) -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, "-I", "-c", UNEXPECTED_RUNNER, str(script)], capture_output=True, text=True, cwd=cwd)
    output = proc.stdout + proc.stderr
    return (proc.returncode == 2 and "想定外の例外で止まった（ValueError: 試料）" in output and "Traceback" not in output), output


# 機能一覧の Won't を読む関数（`check-design-csv.py` の `wont_features`）を壊す——scaffold は写しを持たずにそれを読む（#1163）
DESIGN = "check-design-csv.py"
DESIGN_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("Won't を読まない", "if len(fields) > at and fields[0].strip() and fields[at].strip() == PRIORITY_WONT}",
     "if False}", "機能一覧: 必須度が Won't の機能が中間表現に在れば止める（#1163）"),
    ("必須度の列の位置を読まない", "    at = header.index(PRIORITY_COLUMN)\n", "    at = 0\n",
     "機能一覧: 必須度が Won't の機能は中間表現に要らない（#1163）"),
]
DTABLE = "decision-table.py"
# 分け方の原本を壊すと scaffold の生成が変わる——scaffold は写しを持たずに読む（#1898）
DTABLE_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("分け方で min の下の値を落とす", "                points |= {cond[\"min\"] - 1, cond[\"min\"]}\n", "                points |= {cond[\"min\"]}\n",
     "決定表: 抜けを名指して止まる"),
    ("分け方で max の上の値を落とす", "                points |= {cond[\"max\"], cond[\"max\"] + 1}\n", "                points |= {cond[\"max\"]}\n",
     "決定表: 範囲の上の抜けを名指して止まる"),
    ("上限を上げる", "LIMIT = 256\n", "LIMIT = 4096\n", "決定表: 上限を超えたら間引かずに止まる"),
    ("enum のある integer を境で分ける", '        if "enum" in fields[name]:\n', '        if "enum" in fields[name] and kind == "string":\n',
     "決定表: integer の enum は enum の値だけで分ける"),
    ("抜けを数えない", "        if not found:\n            gaps.append(combo)\n", "        if not found:\n            continue\n", "決定表: 抜けを名指して止まる"),
]
CHECKER = "check-qa-csv.py"
CHECKER_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("判別の本体で暫定を見ない", 'return row["状態"].strip() == PROVISIONAL', "return False", "暫定反映の Q&A を指さない"),
    ("判別の本体を文言の一致に戻す", 'return row["状態"].strip() == PROVISIONAL',
     'return row["状態"].strip() == PROVISIONAL or (row["状態"].strip() == DONE and "暫定で採用" in row["回答"])',
     "文言だけ暫定の反映済みは止めない"),
]


def copy_scripts(dest: Path, source: str | None = None) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(SCRIPTS, dest, ignore=shutil.ignore_patterns("__pycache__"))
    if source is not None:
        (dest / TARGET).write_text(source, encoding="utf-8")
    return dest


# **試料と変異は作業者のプールで同時に当てる**（#1361）——直列に 1 件ずつ当てていて、CI の spec-loop-generate の半分（438 秒）を
# この 1 本が占めていた。試料と変異は、それぞれ別の一時ディレクトリで子プロセスを走らせるので互いに独立している。
# **プロセスではなくスレッド**——試料はラムダ・クロージャを持ち、spawn のプロセスへは渡せない。仕事の大半は子プロセスの待ちで GIL を放す。
# **結果は渡した順に `check` する**（終わった順ではない）——失敗の行の並びは直列のときと同じ。
# **`--jobs N` で絞る**——`check-all.py` が入れ子として親の半分を渡す（`NESTED`）。上限は `test-ledger.py` と同じ 4。
JOBS_MAX = max(1, min(4, os.cpu_count() or 1))
JOBS = JOBS_MAX
pool_sizes: list[int] = []


class _Pool(concurrent.futures.ThreadPoolExecutor):
    """試料と変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（`--pool-size` が出す）。"""

    def __init__(self, max_workers, **kwargs):
        pool_sizes.append(max_workers)
        super().__init__(max_workers, **kwargs)


def run_jobs(jobs: list[Callable[[], tuple[bool, str]]]) -> list[tuple[bool, str]]:
    """`jobs` を `JOBS` 個の作業者で当て、結果を**渡した順に**返す。"""
    with _Pool(max_workers=JOBS) as pool:
        return list(pool.map(lambda job: job(), jobs))


def with_dev_script(script: Path, job: Callable[[], tuple[bool, str]]) -> tuple[bool, str]:
    """dev-loop のスクリプトを `script` に差し替えて `job` を当てる——差し替えはこの作業者の中だけに効く（`DEV_SCRIPT`）。"""
    token = DEV_SCRIPT.set(script)
    try:
        return job()
    finally:
        DEV_SCRIPT.reset(token)


def mutated_run(scripts_dir: Path, work: Path, case: Case, *, name: str | None = None, text: str | None = None,
                source: str | None = None) -> tuple[bool, str]:
    """本体の写しを作り（`name` を `text` に・`TARGET` を `source` に差し替え）、そこで `case` を当てる。作業者の中で呼ぶ。"""
    mutated = copy_scripts(scripts_dir, source)
    if name is not None:
        (mutated / name).write_text(text, encoding="utf-8")
    return run_case(mutated, work, case)


def check_pool_size() -> None:
    """自分を `--jobs N --pool-size` で起こし、プールに渡した作業者の数が `min(N, 上限)` かを見る
    （`test-check-deps-declared.py` と同じ形——受けた `--jobs` を使わなくても、遅く・速くなるだけで緑のままなので）。"""
    for asked in (1, 99):
        want = min(asked, JOBS_MAX)
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", str(asked), "--pool-size"],
                              capture_output=True, text=True, timeout=120)
        got = proc.stdout.strip()
        check(f"--jobs {asked} で試料と変異のプールに渡す作業者は {want}（出力: {got or '空'}・終了コード {proc.returncode}）",
              proc.returncode == 0 and got == str(want))


def main() -> int:
    global JOBS
    parser = argparse.ArgumentParser(description="scaffold.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=JOBS_MAX,
                        help=f"試料と変異を同時に当てる作業者の数（既定と上限: {JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true",
                        help="試料と変異のプールに渡す作業者の数を出して終わる（試料の中で使う）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    JOBS = min(opts.jobs, JOBS_MAX)
    if opts.pool_size:
        run_jobs([])  # 試料と変異を当てる経路そのもの（`run_jobs`）でプールを作る——仕事が 0 件なので作業者は起きない
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    names = [case.name for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    with tempfile.TemporaryDirectory(prefix="scaffold-test-") as tmp:
        tmp_path = Path(tmp)
        scripts = copy_scripts(tmp_path / "scripts")
        folds = case_folding(tmp_path)
        cases = []
        for case in CASES:
            if case.name in FOLDING_CASES and not folds:
                case = copy.copy(case)
                (case.code, case.text), case.post = FOLDING_CASES[case.name], None
            cases.append(case)
        results = run_jobs([functools.partial(run_case, scripts, tmp_path / f"case{index}", case)
                            for index, case in enumerate(cases)])
        for case, (ok, detail) in zip(cases, results):
            check(f"試料が期待どおりでない: {case.name}", ok, detail)

        # references との突き合わせ
        source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
        ir_ref = SPEC_IR_REF.read_text(encoding="utf-8")
        handoff = HANDOFF_REF.read_text(encoding="utf-8")
        tree = TREE_REF.read_text(encoding="utf-8")
        gap = SPEC_GAP_REF.read_text(encoding="utf-8")
        methods, types = table_cells(ir_ref, "### メソッド"), table_cells(ir_ref, "### 項目")
        check("METHODS が references/spec-ir.md の表と違う", list(constant(source, "METHODS") or ()) == methods,
              f"{constant(source, 'METHODS')} vs {methods}")
        check("TYPES・COMPOSITE が references/spec-ir.md の表と違う", list(constant(source, "TYPES") or ()) + list(constant(source, "COMPOSITE") or ()) == types,
              f"{constant(source, 'TYPES')} {constant(source, 'COMPOSITE')} vs {types}")
        # 配列と入れ子のオブジェクトの書き方（#1300）——原本は spec-ir.md の「配列と入れ子のオブジェクト」
        arr = arr_section()
        check("UNORDERED が references/spec-ir.md の「配列と入れ子のオブジェクト」の書き方と違う",
              f'"{constant(source, "UNORDERED")}": true' in arr and f"`{constant(source, 'UNORDERED')}`" in arr, arr[:400])
        check("試料の実装の例が references/spec-ir.md の python のブロックでない（文書の実装を生成に通していない）",
              arr_python() in ARR_IMPL and "list_notes" in ARR_IMPL)
        check("references からメソッド・型を読めない（読み方が壊れている）", len(methods) >= 3 and len(types) >= 3,
              f"{methods} {types}")
        # 呼ぶ側の分岐の名前（#855）——中間表現の原本は spec-ir.md の表
        branch_names = table_cells(ir_ref, "### 分岐の名前")
        # 分岐の名前の原本は check-spec-exit.py の CALLER_BRANCHES（#1340。条件 1 の揃いと課題一覧（案）の未決定事項を同じ定義で数える）——scaffold.py は読む
        check("scaffold.py の BRANCHES が check-spec-exit.py の CALLER_BRANCHES を読んでいない（写しを持つ）",
              re.search(r"^BRANCHES = spec_exit\.CALLER_BRANCHES$", source, flags=re.MULTILINE) is not None)
        check("scaffold.py が前の版の時点（--upto）で呼ぶ側の分岐の揃いを見ている（凍結した版は直せない）",
              "spec_exit.check(whole / QA_PATH, whole / SPEC_DIR, screen=False, callers=design_gate, screens_ref=design_gate," in source)
        exit_source = (SCRIPTS / "check-spec-exit.py").read_text(encoding="utf-8")
        exit_spec = importlib.util.spec_from_file_location("check_spec_exit_names", SCRIPTS / "check-spec-exit.py")
        exit_module = importlib.util.module_from_spec(exit_spec)
        exit_spec.loader.exec_module(exit_module)
        check("CALLER_BRANCHES が references/spec-ir.md の分岐の名前の表と違う", list(exit_module.CALLER_BRANCHES) == branch_names
              and len(branch_names) == 8 and "CALLER_BRANCHES" in exit_source, f"{exit_module.CALLER_BRANCHES} vs {branch_names}")
        check("試料の ALL_BRANCHES が references/spec-ir.md の分岐の名前の表と違う", list(ALL_BRANCHES) == branch_names,
              f"{ALL_BRANCHES} vs {branch_names}")
        # トレースのケースが実装に求める口（#923）——原本は spec-ir.md の「実装に求める口」の表。待つ時間も原本の文と一致する
        ports = table_cells(ir_ref, "### 実装に求める口")
        check("CHECKPOINT, RESET, SEED が references/spec-ir.md の実装に求める口の表と違う",
              ports == [constant(source, "CHECKPOINT"), constant(source, "RESET"), constant(source, "SEED")], f"{ports}")
        # 入出力のケースの前提・後の状態のキー（#1298）——原本は spec-ir.md のテストケースの表
        case_keys = table_cells(ir_ref, "## テストケース（`cases` の要素）")
        check("SETUP, AFTER が references/spec-ir.md のテストケースの表と違う",
              constant(source, "SETUP") in case_keys and constant(source, "AFTER") in case_keys, f"{case_keys}")
        # 画面でも確かめる印（#2141）——原本は spec-ir.md のテストケースの表・決定表の行の表と「画面でも確かめる印」。小見出しの原本は handoff-issue.md
        also, screen_values = constant(source, "ALSO"), constant(source, "SCREEN")
        check("ALSO が references/spec-ir.md のテストケースの表と違う", also in case_keys, f"{case_keys}")
        check("ALSO・SCREEN が references/spec-ir.md の「画面でも確かめる印」と違う",
              f"## 画面でも確かめる印（`{also}`。#2141）" in ir_ref and f'"{also}": ["{screen_values}"]' in ir_ref, f"{also} {screen_values}")
        check("SCREEN_HEADING が references/handoff-issue.md と違う", f"`{constant(source, 'SCREEN_HEADING')}`" in handoff, constant(source, "SCREEN_HEADING"))
        # 実行ごとに変わる出力の書き方（#1299）——原本は spec-ir.md の「実行ごとに変わる出力」の表とテストケースの表
        check("AS が references/spec-ir.md のテストケースの表と違う", constant(source, "AS") in case_keys, f"{case_keys}")
        dyn = dyn_section()
        check("ANY, REF が references/spec-ir.md の「実行ごとに変わる出力」の表と違う",
              f'{{"{constant(source, "ANY")}": "<型>"}}' in dyn and f'{{"{constant(source, "REF")}": "<名前>.<項目>"}}' in dyn, dyn[:400])
        check("試料の実装の例が references/spec-ir.md の python のブロックでない（文書の実装を生成に通していない）",
              dyn_python() in DYN_IMPL and "next(_numbers)" in DYN_IMPL)
        check("試料の実装が seed の口の名前を使っていない（口の名前の変異を試料が判別しない）",
              f"def {constant(source, 'SEED')}(name, /, **values):" in DOC_IMPL)
        check("TRACE_STEP_WAIT・TRACE_LIMIT が references/spec-ir.md の「Red テストが確かめること」と違う",
              f"（1 段 {constant(source, 'TRACE_STEP_WAIT')} 秒）" in ir_ref and f"（上限 {constant(source, 'TRACE_LIMIT')} 秒。" in ir_ref)
        check("試料の実装が口の名前を使っていない（口の名前の変異を試料が判別しない）",
              f"def {constant(source, 'RESET')}():" in LOCKED_IMPL and f", {constant(source, 'CHECKPOINT')}=" in LOCKED_IMPL)
        markers = table_cells(handoff, "## 印")
        marker = constant(source, "HANDOFF_MARKER")
        feature_marker = constant(source, "FEATURE_MARKER")
        check("HANDOFF_MARKER が references/handoff-issue.md の印と違う", markers[:1] == [marker], f"{marker} vs {markers}")
        check("FEATURE_MARKER が references/handoff-issue.md の印と違う",
              feature_marker is not None and markers[1:2] == [feature_marker.format("<機能の id>")], f"{feature_marker} vs {markers}")
        change_marker = constant(source, "CHANGE_MARKER")
        check("CHANGE_MARKER が references/handoff-issue.md の印と違う",
              change_marker is not None and markers[2:3] == [change_marker.format("<変化>", "<前の版>")],
              f"{change_marker} vs {markers}")
        kinds = table_cells(handoff, "### 変化")
        check("ADD, MODIFY, REMOVE が references/handoff-issue.md の変化の表と違う",
              kinds == list(constant(source, "ADD, MODIFY, REMOVE") or ()), f"{kinds}")
        sections = table_cells(handoff, "## 節")
        check("SECTIONS が references/handoff-issue.md の節の表と違う", list(constant(source, "SECTIONS") or ()) == sections,
              f"{constant(source, 'SECTIONS')} vs {sections}")
        # 性能の要求の表の列と指標（#852）。原本は references/nfr.md
        nfr_ref = NFR_REF.read_text(encoding="utf-8")
        columns, metrics = table_cells(nfr_ref, "## 列"), table_cells(nfr_ref, "### 指標")
        check("NFR_COLUMNS が references/nfr.md の列の表と違う", list(constant(source, "NFR_COLUMNS") or ()) == columns,
              f"{constant(source, 'NFR_COLUMNS')} vs {columns}")
        check("METRICS が references/nfr.md の指標の表と違う", list(constant(source, "METRICS") or ()) == metrics,
              f"{constant(source, 'METRICS')} vs {metrics}")
        check("references/nfr.md から列・指標を読めない（読み方が壊れている）", len(columns) == 7 and len(metrics) >= 2,
              f"{columns} {metrics}")
        check("NFR_UNIT が references/nfr.md の列の表と違う",
              f"| `単位` | 性能の行なら `{constant(source, 'NFR_UNIT')}` |" in nfr_ref)
        check("既定の原則（NO_PERFORMANCE_BUDGET）が references/nfr.md の原則と違う",
              "最適化は、計測で予算を超えたと示せたときだけ" in nfr_ref
              and "最適化は、計測で予算を超えたと示せたときだけ" in NO_BUDGET)
        for rel in (constant(source, "IR_PATH"), constant(source, "QA_PATH"), constant(source, "ISSUES_DIR"),
                    constant(source, "NFR_PATH"), f"{constant(source, 'OUT_NAME')}/openapi.json",
                    f"{constant(source, 'PERF_DIR')}/perf_<機能>.py"):
            check(f"置き場所 {rel} が references/tree.md に無い", rel is not None and rel.rsplit("/", 1)[-1] in tree)
        # 2 つのプラグインの境界の写し
        skill = DEV_LOOP_SKILL.read_text(encoding="utf-8")
        # dev-loop は今の形（v3）も、登録済みの前の形（v2・v1）も読む
        for current in (marker, *LEGACY_MARKERS):
            check(f"dev-loop の references/spec-gap.md に印 {current} が無い", current is not None and current in gap)
            check(f"dev-loop の SKILL.md に印 {current} が無い（手順 1 が spec-loop の Issue に気づかない）",
                  current is not None and current in skill)
        check("dev-loop の references/spec-gap.md に変化の印が無い",
              change_marker is not None and change_marker.split("{}")[0] in gap)
        # 土台の本文の印と id（#1347）——原本は handoff-issue.md の「土台の本文」
        check("FOUNDATION_MARKER・FOUNDATION_FILE・FOUNDATION_ID が references/handoff-issue.md の「土台の本文」と違う",
              f"**1 行目は `{constant(source, 'FOUNDATION_MARKER')}`**" in handoff and f"`{constant(source, 'FOUNDATION_FILE')}`" in handoff
              and f"`depends` に `{constant(source, 'FOUNDATION_ID')}` を足す" in handoff and FOUNDATION_FILE_NAME == constant(source, "FOUNDATION_FILE"))
        # まとめた本文の印（#876）——2 つのプラグインの境界の写し。原本は handoff-issue.md の「まとめた本文」
        bundle_marker = constant(source, "BUNDLE_MARKER")
        shown = bundle_marker.format("<機能の id>・<機能の id>") if isinstance(bundle_marker, str) else None
        check("BUNDLE_MARKER が本体とこのテストの写しで違う", bundle_marker == BUNDLE_MARK, f"{bundle_marker!r}")
        for label, doc in (("handoff-issue.md", handoff), ("dev-loop の references/spec-gap.md", gap)):
            check(f"{label} にまとめた本文の印 {shown!r} が無い", shown is not None and f"`{shown}`" in doc)
        check("まとめた本文の印を言い換えても照合が不一致にならない",
              shown is not None and f"`{shown}`" not in gap.replace("spec-loop-bundle", "spec-loop-group"))
        # 陽性対照: 印を上げたら、`SKILL.md` に残った古い印では当たらない
        check("印の版を変えても SKILL.md の照合が不一致にならない",
              marker is not None and marker.replace("v3", "v4") not in skill)
        gap_sections = table_cells(gap, "## spec-loop から来た Issue を読む")
        check("dev-loop の references/spec-gap.md の節の表が handoff-issue.md と違う", gap_sections == sections,
              f"{gap_sections} vs {sections}")
        # 環境の仮定（#1951）の小見出しと、dev-loop が読む節の名前の写し
        env_heading = constant(source, "ENV_HEADING")
        for label, doc in (("handoff-issue.md", handoff), ("dev-loop の references/spec-gap.md", gap)):
            check(f"{label} に環境の仮定の小見出し {env_heading!r} が無い", isinstance(env_heading, str) and f"`{env_heading}`" in doc,
                  f"{env_heading!r}")
        check("環境の仮定の小見出しを言い換えても照合が不一致にならない",
              isinstance(env_heading, str) and f"`{env_heading}`" not in gap.replace("形式検査が前提にしたこと", "形式検査の前提"))
        # Red テストを作っていない本文の行の頭（#2015）——2 つのプラグインの境界の写し。原本は handoff-issue.md の「Red テストを作っていない本文」
        no_gen = constant(source, "NO_GENERATOR_LINE")
        check("NO_GENERATOR_LINE が本体とこのテストの写しで違う", no_gen == NO_GEN_LINE, f"{no_gen!r}")
        for label, doc in (("handoff-issue.md", handoff), ("dev-loop の references/spec-gap.md", gap)):
            check(f"{label} に作っていない行の頭 {no_gen!r} が無い", isinstance(no_gen, str) and f"`{no_gen.rstrip()} `" in doc
                  if label != "handoff-issue.md" else isinstance(no_gen, str) and f"{no_gen}基盤要件の言語 `<言語>` の生成器が spec-loop の scaffold に無い" in doc)
        check("作っていない行の頭を言い換えても照合が不一致にならない",
              isinstance(no_gen, str) and f"`{no_gen.rstrip()} `" not in gap.replace("Red テストを作っていない: ", "Red テストが無い: "))
        # 実装の状態についての前提（#294）——3 つの文書が定数の文言をそのまま持つ
        scaffold_skill = SCAFFOLD_SKILL.read_text(encoding="utf-8")
        for const in ("PREMISE", "KEPT_GREEN"):
            text = constant(source, const)
            check(f"{const} を本体から読めない", isinstance(text, str) and len(text) > 10, f"{text!r}")
            for label, doc in (("scaffold の SKILL.md", scaffold_skill), ("handoff-issue.md", handoff),
                               ("dev-loop の references/spec-gap.md", gap)):
                check(f"{label} に {const} の文言が無い", isinstance(text, str) and text in doc, f"{text!r}")
        # 前の版の時点が崩れていたときの手当ての指し先（#361）——versions.md にその見出しがある
        remedy_ref = constant(source, "BROKEN_REMEDY")
        versions_ref = VERSIONS_REF.read_text(encoding="utf-8")
        remedy_heading = re.fullmatch(r"references/versions\.md の「(.+)」", remedy_ref or "")
        check("BROKEN_REMEDY が references/versions.md の見出しを指していない",
              remedy_heading is not None and f"\n### {remedy_heading.group(1)}\n" in versions_ref, f"{remedy_ref!r}")
        check("見出しを改名しても BROKEN_REMEDY の照合が不一致にならない（照合が壊れている）",
              remedy_heading is not None
              and f"\n### {remedy_heading.group(1)}\n" not in versions_ref.replace(remedy_heading.group(1), "前の版を直す"))
        # 仕様の基準コミットの行の頭と「記録していない」の文言（#874）——2 つのプラグインの境界の写し
        base_head, base_none = constant(source, "BASE_COMMIT"), constant(source, "BASE_UNRECORDED")
        check("BASE_COMMIT・BASE_UNRECORDED を本体から読めない", base_head == BASE_LINE and isinstance(base_none, str)
              and len(base_none) > 2, f"{base_head!r} {base_none!r}")
        for label, doc in (("handoff-issue.md", handoff), ("dev-loop の references/spec-gap.md", gap)):
            for text in (f"{base_head}`<コミットの名前>`（コミットの日時 <日時>。", f"{base_head}{base_none}（<理由>）"):
                check(f"{label} に基準コミットの行の形 {text!r} が無い", isinstance(base_head, str) and isinstance(base_none, str)
                      and text in doc)
        # 陽性対照: 片方の文言を言い換えると当たらない
        check("基準コミットの文言を言い換えても照合が不一致にならない",
              isinstance(base_none, str) and f"{base_head}{base_none}（<理由>）" not in gap.replace(base_none, "記していない"))
        # 仮回答の印（#875）——2 つのプラグインの境界の写し。原本は handoff-issue.md の「仮回答の印」
        mark_line, mark_cell = constant(source, "PROVISIONAL_LINE"), constant(source, "PROVISIONAL_CELL")
        check("PROVISIONAL_LINE・PROVISIONAL_CELL が本体とこのテストの写しで違う",
              (mark_line, mark_cell) == (PROVISIONAL_LINE, PROVISIONAL_CELL), f"{mark_line!r} {mark_cell!r}")
        for label, doc in (("handoff-issue.md", handoff), ("dev-loop の references/spec-gap.md", gap)):
            for text in (f"{PROVISIONAL_LINE}<No>", f"`{PROVISIONAL_CELL}`"):
                check(f"{label} に仮回答の印の形 {text!r} が無い", text in doc)
        check("仮回答の印を言い換えても照合が不一致にならない",
              f"`{PROVISIONAL_CELL}`" not in gap.replace(PROVISIONAL_CELL, "（仮）"))
        # 突き合わせ自体の陽性対照
        broken = handoff.replace("| `## Red テスト` |", "| `## 赤のテスト` |")
        check("handoff-issue.md の写しを崩しても不一致にならない", table_cells(broken, "## 節") != sections)

        # 変異テスト
        by_name = {case.name: case for case in CASES}
        # 指紋の式の写しの、dev-loop の側だけを崩す（F。scaffold 側の変異は MUTATIONS にある）——
        # 本文の指紋は dev-loop のスクリプトで照合しているので、こちらだけ変えても落ちること
        # 変異はまず全部を並べ（当て先が 1 箇所でないものはその場で失敗に数える）、作業者で同時に当て、宣言順に `check` する
        planned: list[tuple[str, int | None, bool, str]] = []  # (失敗のときの文言, jobs の番号。当てないなら None, 当てないときの判定, 詳細)
        jobs: list[Callable[[], tuple[bool, str]]] = []

        def plan(message: str, job: Callable[[], tuple[bool, str]]) -> None:
            planned.append((message, len(jobs), True, ""))
            jobs.append(job)

        def unreached(name: str, count: int) -> None:
            planned.append((f"変異が届いていない: {name}", None, False, f"壊す箇所が {count} 回現れる"))

        dev_source = DEV_FINGERPRINT.read_text(encoding="utf-8")
        dev_mutations = (
            ("dev-loop の指紋の式をずらす", 'separators=(",", ":"))', 'separators=(", ", ":"))', "本文から辿れる"),
            # 読み損ねを「無い」と答えると、撤去の不在の確認が素通りする（2 パス目 CR2-3）
            ("dev-loop のスクリプトが読めない中間表現に 3 を返す",
             '読めない: {error}", file=sys.stderr)\n        return 2', '読めない: {error}", file=sys.stderr)\n        return 3',
             "v2 で機能を消す"),
        )
        for index, (name, before, after, killer) in enumerate(dev_mutations):
            count = dev_source.count(before)
            if count != 1:
                unreached(name, count)
                continue
            mutated_dev = tmp_path / f"mutdev{index}" / "spec-fingerprint.py"
            assert_in_tmp(mutated_dev)
            mutated_dev.parent.mkdir()
            mutated_dev.write_text(dev_source.replace(before, after), encoding="utf-8")
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(with_dev_script, mutated_dev,
                                   functools.partial(run_case, scripts, tmp_path / f"mutdevwork{index}", by_name[killer])))
        # 判別の本体（`check-qa-csv.py` の `is_provisional`）を壊す——scaffold は写しを持たずにそれを読む（#404）
        checker = (SCRIPTS / CHECKER).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(CHECKER_MUTATIONS):
            count = checker.count(before)
            if count != 1:
                unreached(name, count)
                continue
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(mutated_run, tmp_path / f"checker-mut{index}", tmp_path / f"checker-mutwork{index}",
                                   by_name[killer], name=CHECKER, text=checker.replace(before, after)))
        design_source = (SCRIPTS / DESIGN).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(DESIGN_MUTATIONS):
            count = design_source.count(before)
            if count != 1:
                unreached(name, count)
                continue
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(mutated_run, tmp_path / f"design-mut{index}", tmp_path / f"design-mutwork{index}",
                                   by_name[killer], name=DESIGN, text=design_source.replace(before, after)))
        dtable_source = (SCRIPTS / DTABLE).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(DTABLE_MUTATIONS):
            count = dtable_source.count(before)
            if count != 1:
                unreached(name, count)
                continue
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(mutated_run, tmp_path / f"dtable-mut{index}", tmp_path / f"dtable-mutwork{index}",
                                   by_name[killer], name=DTABLE, text=dtable_source.replace(before, after)))
        unknown = sorted(set(FOLDING_ONLY) - {name for name, *_ in MUTATIONS})
        planned.append(("FOLDING_ONLY に MUTATIONS に無い変異の名前がある", None, not unknown, f"{unknown}"))
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                unreached(name, count)
                continue
            if name in FOLDING_ONLY and not folds:
                # 当てていない——緑には数えず、当てなかったことを出す（数は最後の行にも出る）
                skipped.append(name)
                print(f"変異を当てなかった: {name}（{FOLDING_ONLY[name]}。この一時ディレクトリは大文字小文字を区別する）")
                continue
            plan(f"変異が生き残った: {name}（{killer} で殺せるはず）",
                 functools.partial(mutated_run, tmp_path / f"mut{index}", tmp_path / f"mutwork{index}", by_name[killer],
                                   source=source.replace(before, after)))
        results = run_jobs(jobs)
        for message, k, fixed, detail in planned:  # 宣言順（終わった順ではない）
            if k is None:
                check(message, fixed, detail)
            else:
                ok, detail = results[k]
                check(message, not ok, detail)

        # -OO（docstring が無い）で引数なしに呼んでも、想定外の例外にもトレースバックにもならない（#286）。
        # 引数なしは今のディレクトリを正本として読むので、空のディレクトリでは docs/ が無くて 2
        (tmp_path / "oo").mkdir()
        proc = subprocess.run([sys.executable, "-I", "-OO", str(SCRIPTS / TARGET)], capture_output=True, text=True,
                              cwd=tmp_path / "oo")
        output = proc.stdout + proc.stderr
        check("-OO の引数なしで 2 にならない", proc.returncode == 2 and "予期しない失敗" not in output
              and "想定外の例外" not in output and "Traceback" not in output, output[-300:])
        # 予期しない失敗は `run` の中なら本体が捕まえる。その外（引数の解釈）で上がった例外も入口が 2 にする（#286）
        caught, output = entry_caught(SCRIPTS / TARGET, tmp_path / "oo")
        check("引数の解釈で上がった想定外の例外を入口が 2 にしない", caught, output[-300:])
        if source.count(ENTRY_GUARD) != 1:
            check("変異が届いていない: 入口で想定外の例外を 2 に寄せない", False, f"壊す箇所が {source.count(ENTRY_GUARD)} 回現れる")
        else:
            mutated = copy_scripts(tmp_path / "entry-mut", source.replace(ENTRY_GUARD, ENTRY_GUARD.replace("Exception", "ImportError")))
            caught, output = entry_caught(mutated / TARGET, tmp_path / "oo")
            check("変異が生き残った: 入口で想定外の例外を 2 に寄せない", not caught, output[-300:])
    check_pool_size()

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS) + len(CHECKER_MUTATIONS) + len(DESIGN_MUTATIONS) + len(DTABLE_MUTATIONS) - len(skipped)} 件"
          + (f"（ほかに当てなかった変異 {len(skipped)} 件: {'・'.join(skipped)}）" if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
