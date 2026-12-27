#!/usr/bin/env python3
"""`readiness.py`（dev-loop の readiness スキルの確認表と方向づけの文書。#1832）の回帰テスト。

    python3 scripts/test-readiness.py

**本体はプラグインの中にある**（`plugins/dev-loop/skills/readiness/scripts/readiness.py`）。`test-find-cycle.py` と同じ形。

見るもの（本体の docstring の「守ること」の行ごと）:

1. **ref と引用を分けて数える**——中間表現の `ref` だけのケースは引用 0、引用だけのケースは ref 0 と出る。
2. **穴**——つながるテストが無い・結果が無い（どの組にも入っていない Red テスト）・全部落ちたケースと画面が穴になり、中間表現の `excluded` に挙げたケースは穴にならない
   （`excluded` を外すと穴になる陽性対照）。
3. **境目**——`F1-30`・`XF1-3`・`F1-3-1`・`F1_3`・`F1-3a` は `F1-3` の引用に数えない（`（F1-3）` は数える陽性対照）。
4. **Q&A の振り分けの網羅**——振り分け漏れ・引かれた決定の番号・決まりの外の `class`・理由の無い `範囲の外`・`非機能・基盤` は 1 で、何も書かない。
5. **Q&A の穴**——`振る舞い`・`暫定反映`・`確認中`（共有と内部）は穴、`範囲の外`・`非機能・基盤` は穴でない。
6. **見た目と流れの途中のエラー**——無い・形の違う節は 1、`違い（直す）`・定義に無い異常は穴、`{"none": …}` は通る。
7. **組と Issue**——`fail` の組と、印で始まる開いた Issue（閉じた Issue・印の無い Issue は数えない）が穴。
8. **判定**——開いた穴が残れば 3 で「実装の完了」と出さず、無ければ 0。
9. **holes**——理由つきの穴は開いた穴に数えず、Issue にした穴は `- [ ] #<番号>` の行で出し、その行を本物の cruise の `parent-issue.py` の `parse` が読める
   （題に `#<数>`・依存の語がある穴でも）。
10. **古い holes の鍵**——今の穴に無い鍵・形の違う値は 1。
11. **方向づけの文書**——4 つの節・テスト環境の構築を範囲の外とする行・開いた穴が残れば下書き・内部の Q&A の番号（`D-`）を出さない。
12. **書く場所**——書くのは `--out` の 3 つだけ（正本・製品・spec-loop と dev-loop の写しが 1 バイトも変わらず `__pycache__` も書かない）、印の無い空でないディレクトリは 5、印があれば作り直す。
13. **0 にしない**——`suites` の無い判断のファイル・読めない入力・無い `--issues`・違う `--spec-loop` は 2。
14. **ref の Red テストの言語**（#2017）——**本物の `scaffold.py` で作った**正本と Red テスト（`scripts/test-scaffold.py` の試料を読み込み、基盤要件の言語だけを替える）で、
    TypeScript の Red テスト（`<機能>.test.mts`）のケースに ref が数えられて「確かめた」になり、**Red テストのファイルを外すと ref が 0 になる（陽性対照）**。
    言語 Python の正本も ref を数え、Python の案件はファイルが無くても ref を数える（前のまま）。生成器の無い言語（Go）は、置かれたファイルがあっても ref を数えない。
    言語の読み方を持たない古い spec-loop は 2。
15. **画面でも確かめる印**（#2142）——印のあるケース・トレースのケース・決定表の行の番号は、Red テストが緑でも画面のテスト（`screen` の組）に 1 件ずつ出るまで穴（`case-screen:`）で、理由では残せず、
    方向づけの文書の「確かめた範囲」に載らない。画面のテストが緑なら消え（陽性対照）、落ちた組・`screen` の無い組・`scaffold/tests/` の中の引用では消えない。
    番号の範囲（書き方ごと）は数えず、範囲に見えるだけの書き方と題名の番号は数える。印の形の誤りと、印を読めない古い spec-loop は 2。印の無い正本では、古い spec-loop でも新しい行を出さない。
    全角の `：`・`／` と数字の記号（`①`）は、番号の中か・すぐ後ろか・`ref` の綴りかで分けて読む（#2164・#2165。本体の docstring の表の欄ごと。同じ番号の `ref` が 2 つの綴りである形も）。
    **本物の `scaffold.py` で作った**印つきの正本でも同じ結果になる。

**一時ディレクトリに dev-loop の `readiness` と本物の spec-loop の写しを並べ、`python3 -I` で走らせる。** 試料はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待（終了コードと、出力・確認表・方向づけの文書に含む語・含まない語）から外れること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**と、**変異の前は期待どおりであること**を先に確かめる。**変異の数は docstring の「守ること」の行の数以上**であることも見る。
**変異は 4 つまで並列に当てる**（`--jobs`。#2179）。**等価な変異（コメントだけを足した本体）が素通りと判定されること**も毎回見る。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import copy
import hashlib
import importlib.util
import json
import multiprocessing
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
DEV_LOOP = REAL_REPO / "plugins" / "dev-loop"
SKILL = DEV_LOOP / "skills" / "readiness"
TARGET = SKILL / "scripts" / "readiness.py"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
PARENT_ISSUE = DEV_LOOP / "skills" / "cruise" / "scripts" / "parent-issue.py"
TEST_SCAFFOLD = REAL_REPO / "scripts" / "test-scaffold.py"

QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"


def qa_row(number: str, question: str, state: str = "反映済み", target: str = "requirements/nfr.md") -> str:
    return f"{number},要求確定,{question},A: x / B: y,A,r,A,{target if state != '確認中' else '—'},{state},\n"


SPEC = "# 注文（Q-R-001）\n\n## テストケース\n\n| テストケース | 入力 | 期待 |\n| --- | --- | --- |\n" + "".join(f"| F1-{i} | {i} | {2 * i} |\n" for i in range(1, 5))
IR = {"features": [{"id": "order", "cases": [{"id": "c1", "ref": "F1-1"}]}], "excluded": [{"ref": "F1-4", "reason": "手で確かめる"}]}


def base() -> dict:
    """完了している案件（開いた穴が無い）。"""
    return {
        "files": {
            "docs/v1/shared/qa.csv": QA_HEAD + qa_row("Q-R-001", "割引の率は", target="spec/order.md") + qa_row("Q-R-002", "稼働率は") + qa_row("Q-R-003", "旧データの移行は"),
            "docs/v1/spec/order.md": SPEC,
            "docs/v1/spec/spec_ir.json": json.dumps(IR, ensure_ascii=False),
            "docs/v1/requirements/screens/data/screens.csv": "画面ID,画面名\nS-001,注文\n",
            "scaffold/tests/test_order.py": "# Red テスト\n",
            "tests/e2e/test_flow.py": "def test_flow():\n    '''F1-2 と S-001 と（F1-3）'''\n",
        },
        "judgments": {
            "suites": [{"name": "Red テスト", "command": "python3 -m unittest discover scaffold/tests", "paths": ["scaffold/tests/"], "result": "pass"},
                       {"name": "e2e", "command": "pytest tests/e2e", "paths": ["tests/e2e/"], "result": "pass"}],
            "qa": {"Q-R-002": {"class": "非機能・基盤", "reason": "本番の監視で見る"}, "Q-R-003": {"class": "範囲の外", "reason": "この版では移さない"}},
            "visual": [{"target": "S-001 注文", "against": "モック", "result": "一致"}],
            "flow_errors": [{"scenario": "受注", "allowed": "数量の入れ忘れ", "defined": True}],
            "holes": {},
            "focus": [{"theme": "本物に近いデータでの通し", "detail": "件数の多い注文で"}],
            "guide": {"test_guide": "テストガイドの手順 1 から", "bug_report": "Issue に起票する"},
        },
        "issues": [],
        "args": [],
        "cmd": "report",
    }


def edit(fn):
    def build():
        p = base()
        fn(p)
        return p
    return build


# ---- 本物の scaffold で作った正本と Red テスト（#2017）。`test-scaffold.py` の試料（仕様のケース F1-1〜F1-4・F1-1 と F1-2 に ref）を読み込み、
# 基盤要件の言語だけを替えて写した本物の `scaffold.py` で作る——試料の形と生成物を写さない
_REAL: dict[tuple[str, bool], dict[str, str]] = {}
TS_SUITE = {"name": "Red テスト", "command": "node --test --test-concurrency=1 --test-force-exit \"scaffold/tests/*.test.mts\"", "paths": ["scaffold/tests/"], "result": "pass"}
PY_SUITE = {"name": "Red テスト", "command": "python3 -m unittest discover scaffold/tests", "paths": ["scaffold/tests/"], "result": "pass"}


def real_scaffold(language: str, mark: bool = False) -> dict[str, str]:
    key = (language, mark)
    if key not in _REAL:
        sys.dont_write_bytecode = True  # リポジトリの scripts/ に __pycache__ を書かない
        spec = importlib.util.spec_from_file_location("test_scaffold_for_readiness", TEST_SCAFFOLD)
        tsb = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = tsb
        spec.loader.exec_module(tsb)
        infra = tsb.INFRA_DECIDED.replace("Python 3.12", language)
        check(f"試料の言語を替えた: {language}", language == "Python 3.12" or infra != tsb.INFRA_DECIDED)
        accepting = tsb.accepting(("F1-1", "F1-2"), [tsb.ACC_ROWS[2], tsb.ACC_ROWS[3]])

        def ir(data):
            data = accepting(data)
            if mark:
                next(c for f in data["features"] for c in f["cases"] if c.get("ref") == "F1-1")["also"] = ["screen"]
            return data

        case = tsb.Case("readiness", 0, ir=ir, spec=tsb.ACC_FILES,
                        extra={tsb.INFRA_FILE: infra})
        with tempfile.TemporaryDirectory(prefix="readiness-real-") as tmp:
            work = Path(tmp)
            repo = tsb.build(work / "repo", case)
            shutil.copytree(tsb.SCRIPTS, work / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
            proc = subprocess.run([sys.executable, "-I", str(work / "scripts" / "scaffold.py"), "--repo", str(repo)],
                                  capture_output=True, text=True, env=tsb.hermetic_env())
            check(f"本物の scaffold が通る: {language}", proc.returncode == 0, (proc.stdout + proc.stderr)[-800:])
            _REAL[key] = {f.relative_to(repo).as_posix(): f.read_text(encoding="utf-8") for f in sorted(repo.rglob("*"))
                               if f.is_file() and ".git" not in f.relative_to(repo).parts}
    return dict(_REAL[key])


def real(language: str, *fns, cmd: str = "scan", suite: dict | None = None, mark: bool = False):
    """本物の scaffold の正本と Red テストを files にした試料。`scan` は suites だけを読む。"""
    def build():
        p = base()
        p["files"] = real_scaffold(language, mark)
        chosen = copy.deepcopy(suite or TS_SUITE)  # 試料が組を書き換えても（under_spec_loop_dir）、ほかの試料の組は変わらない
        p["judgments"] = {"suites": [chosen]} if cmd == "scan" else {**p["judgments"], "suites": [chosen],
                                                                                  "qa": {n: {"class": "非機能・基盤", "reason": "基盤要件"} for n in ("Q-F-001", "Q-F-002", "Q-F-003")}}
        p["cmd"] = cmd
        for fn in fns:
            fn(p)
        return p
    return build


LEGACY = ("spec-review/", "reviews/", "mock-review/", "scaffold/", "hooks/")


def under_spec_loop_dir(p):
    """spec-loop の置き場所を正本のディレクトリの下（`docs/_spec-loop`）に移す——直下に旧のフォルダが無ければ spec-loop がそこを読む（#1945）。"""
    moved = {k: v for k, v in p["files"].items() if k.startswith(LEGACY)}
    check("移す spec-loop のフォルダがある", any(k.startswith("scaffold/tests/") for k in moved))
    for k, v in moved.items():
        del p["files"][k]
        p["files"]["docs/_spec-loop/" + k] = v
    for suite in p["judgments"]["suites"]:
        suite["paths"] = ["docs/_spec-loop/" + x for x in suite["paths"]]


def drop_matching(suffix):
    def run(p):
        found = [k for k in p["files"] if k.startswith("scaffold/tests/") and k.endswith(suffix)]
        check(f"外す Red テストがある: {suffix}", bool(found))
        for k in found:
            del p["files"][k]
        p["files"]["scaffold/tests/.keep"] = ""  # 組の paths（scaffold/tests/）は残す——外すのは Red テストだけ
    return run


def put(path, body):
    return lambda p: p["files"].__setitem__(path, body)


def jset(key, value):
    return lambda p: p["judgments"].__setitem__(key, value)


def many(*fns):
    def run(p):
        for f in fns:
            f(p)
    return run


def drop_files(*paths):
    def run(p):
        for path in paths:
            del p["files"][path]
    return run


def no_red(p):
    p["judgments"]["suites"] = p["judgments"]["suites"][1:]


def e2e_fail(p):
    p["judgments"]["suites"][1]["result"] = "fail"


def qa_set(number, value):
    return lambda p: p["judgments"]["qa"].__setitem__(number, value)


def qa_del(number):
    return lambda p: p["judgments"]["qa"].pop(number)


def add_qa(row):
    return lambda p: p["files"].__setitem__("docs/v1/shared/qa.csv", p["files"]["docs/v1/shared/qa.csv"] + row)


def holes(value):
    return jset("holes", value)


# ---- 画面でも確かめる印（#2142）
def ir_with(**feature):
    return put("docs/v1/spec/spec_ir.json", json.dumps({**IR, "features": [{"id": "order", **feature}]}, ensure_ascii=False))


MARK = {"also": ["screen"]}
MARKED = ir_with(cases=[{"id": "c1", "ref": "F1-1", **MARK}])


def screen_suite(p):
    p["judgments"]["suites"][1]["screen"] = True


def flow(body):
    """画面のテスト（e2e の組）の中身。ほかのケースと画面の引用は別のファイルに残す。"""
    return many(put("tests/unit/test_rest.py", "# F1-2 と S-001 と（F1-3）\n"), put("tests/e2e/test_flow.py", body),
                lambda p: p["judgments"]["suites"].append({"name": "単体", "command": "pytest tests/unit", "paths": ["tests/unit/"], "result": "pass"}))


def marked(*fns, body=None):
    return edit(many(MARKED, screen_suite, *([flow(body)] if body is not None else []), *fns))


def real_mark(p):
    ir = json.loads(p["files"]["docs/v1/spec/spec_ir.json"])
    case = next(c for f in ir["features"] for c in f["cases"] if c.get("ref") == "F1-1")
    check("本物の scaffold の中間表現が印を持つ", case.get("also") == ["screen"], repr(case))


NO_SCREEN = "case-screen:F1-1  画面でも確かめるケース F1-1（spec/order.md:7）: 画面のテストが無い"
# 範囲と読む書き方・読まない書き方（docstring の「画面のテスト」の形ごと）
RANGES = ["F1-1〜F1-76", "F1-1～76", "`F1-1` 〜 `F1-76`", "F1-0~F1-1", "「F1-0」〜「F1-1」", "F1-1 – F1-76", "F1-1 - F1-4", "F1-1 — F1-4", "F1-1..F1-4", "F1-1…F1-4", "F1-1から F1-4",
          "F1-1 to F1-4", "F1-1 through F1-4", "F1-0 – F1-1", "F1-0 から F1-1", "F1-1..76", "F1-1–76",
          "F1-1 ‐ F1-4", "F1-1 ‒ F1-4", "F1-1 ― F1-4", "F1-1 − F1-4", "F1-1〰F1-4", "F1-1∼F1-4", "【F1-1】〜【F1-76】", "“F1-1”〜“F1-76”", "‘F1-1’ - ‘F1-4’", "〈F1-1〉〜〈F1-4〉", "《F1-1》〜《F1-4》",
          "<F1-1>〜<F1-4>", "{F1-1} - {F1-4}", "F1-0a〜F1-1", "F1-1 - F1-4b",
          "〔F1-1〕〜〔F1-76〕", "〖F1-1〗〜〖F1-76〗", "«F1-1»〜«F1-76»", "**F1-1** 〜 **F1-4**", "（F1-1）〜（F1-4）", "『F1-1』〜『F1-4』", "F1-1 -- F1-4", "F1-1——F1-4", "F1-1〜F2-3", "F1-1 ~200ms", "F1-1 〜e2e〜", "F1-1〜R10", "F1-1〜R-F3", "F1-1〜-5",
          "F1-1．．F1-76", "F1-1．．76", "10〜F1-1", "\"F1-1\" 〜 \"F1-4\"", "'F1-1' - 'F1-4'", "F1-1\t〜\tF1-4"]
SINGLES = ["test('F1-1 並べ替えた後の左端')", "F1-1 - 2 件返す", "F1-1 – 2 errors", "F1-1、F1-2", "F1-1, F1-4", "F1-1〜並べ替え〜", "F1-1 から 2 件を消す", "F1-1...2 件", "F1-1 to 2 rows",
           "F1-1 - S-001 の一覧", "F1-1〜\n# F1-4", "# F1-0\n〜F1-1", "F1-1〜F1-76 と F1-1", "注文 - F1-1", "F1-0、F1-1",
           "F1-1 - F1-4_x", "XF1-0 - F1-1", "F1-1 – F1-x", "F1-1.", "F1-1/F1-2", "F1-1.2 と F1-1", "F1-1：2 件返す", "F1-1／2 件", "F1-1／F1-2", "F1-① 在庫なし", "Ｆ１-１：2 件", "F1-1① 在庫なし", "F1-1² の注", "F1-1〜expectation"]
# 番号の形ごと（印のある番号・画面のテストの中身・数えるか）。範囲の端・別の番号の一部・裸の数字（#2142 の関門の 1 パス目）
FORMS = [("F1-5f", "F1-5a〜F1-5f", 0), ("F1-5a", "F1-5a〜F1-5f", 0), ("F1-5a", "F1-5a〜f", 0), ("F1-5a", "F1-5a - F1-5f", 0), ("F1-5f", "F1-5a..F1-5f", 0), ("F1-5f", "F1-5f 左端", 1), ("F1-5a", "F1-5a〜foo", 1),
         ("UT-C", "UT-A〜UT-C", 0), ("UT-A", "UT-A - UT-C", 0), ("R-F3d", "R-F3a〜R-F3d", 0), ("1-5", "1-1 - 1-5", 0), ("行1", "行1〜行4", 0), ("行4", "行1〜行4", 0), ("行1", "行1 - 行4", 0), ("行1", "行1 の値", 1),
         ("R10", "R10 - R12", 0), ("R10", "R10 - 2 件", 1), ("R-F10", "R-F10.1 x", 0), ("R-F10", "R-F10/2", 0), ("R-F10", "R-F10:3", 0), ("R-F10", "R-F10.", 1), ("1a", "v1.1a", 0), ("1a", "F1/1a", 0), ("1a", "F1:1a", 0), ("1a", "1a 左端", 1), ("F1-11", "F1-1① 在庫なし", 0),
         ("R-F10", "R-F10．1 境界", 0), ("R-F10", "R-F10：1 境界", 1), ("1/2", "残り 1/2 件", 0), ("1:2", "1:2", 0), ("行4", "1〜行4", 0), ("1.5", "expect(price).toBe(1.5)", 0), ("3-1", "const n = 3-1", 0), ("1.5", "【1.5】 端数", 1), ("1-2", "「1-1」 - 「1-2」", 0),
         # 全角の `：`・`／` と数字の記号（#2164・#2165。docstring の表の欄ごと）
         ("IPv4/IPv6", "test('IPv4／IPv6 の画面')", 1), ("IPv4/IPv6", "test('IPv4/IPv6 の画面')", 1), ("画面A:甲", "test('画面A：甲 の画面')", 1), ("画面A:1", "画面A：1 件表示", 0), ("R-F10:2", "R-F10：2 件返す", 0), ("R-F10/2", "R-F10／2 件返す", 0), ("1/2", "「1／2」 件", 0), ("在庫:1", "在庫：1 の値", 1), ("注文/取消", "注文／取消", 1),
         ("正常系", "test('正常系：2 件返す')", 1), ("正常系", "test('正常系 2 件返す')", 1), ("正常系", "正常系／2 件", 1), ("正常系", "正常系:2 件", 0), ("正常系", "正常系①", 0), ("在庫:1", "在庫：12", 0), ("画面A:1", "画面A:1：2 件", 1), ("画面A:甲", "画面A\0:甲", 0), ("F1-1", "\0F1-1 在庫なし", 1), ("正常系", "正常系⑴ 在庫なし", 1), ("正常系", "正常系❶ 在庫なし", 1),
         ("F1-1", "F1-①：3 件返す", 1), ("F1-11", "F1-⑪ 左端", 1), ("F1-11", "F1-①① 左端", 1), ("F1-1", "F1-1-① 左端", 0), ("F1-1", "F1-1.① 左端", 0), ("F1-1", "F1-①〜F1-④", 0), ("F1-4", "F1-①〜F1-④", 0), ("F1-1", "F1-1〜④", 0), ("F1-4", "F1-① - F1-④", 0), ("F1-4", "F1-1① - F1-4 の画面", 1), ("F1-1", "F1-1〜Step②の流れ", 1), ("F1-1", "F1-1〜Step2の流れ", 0), ("IPv4/IPv6", "IPv4／IPv6 - IPv4／IPv8 の画面", 0), ("正常1", "正常① の値", 1),
         ("1", "test('「①」 手順')", 0), ("1", "【①】 手順", 0), ("1", "「1」 手順", 1), ("10", "「⑩」 手順", 0), ("1a", "①a 左端", 1), ("(1)", "⑴ 在庫なし", 1), ("1行", "①行 の値", 1), ("1-1", "「①-1」 左端", 1), ("1a", "在庫-①a 左端", 0),
         ("3", "expect(rows).toHaveCount(3)", 0), ("3", "rows[3]", 0), ("3", "【3】在庫なし", 1), ("3", "「3」 - 2 件", 1), ("3", "「1」〜「3」", 0), ("1", "「1」 - 「3」", 0), ("3", "【1】 - 【3】", 0), ("A", "A", 0), ("A", "「A」", 1), ("A", "「A」〜「C」", 0)]
NO_F13 = put("tests/e2e/test_flow.py", "def test_flow():\n    '''F1-2 と S-001'''\n")
NEAR = put("tests/e2e/test_near.py", "# F1-30 XF1-3 F1-3-1 F1_3 F1-3a\n")
GUIDE_HEADS = ["## 1. 自動テストで確かめた範囲", "## 2. 人に重点的に見てほしいこと", "## 3. 既知の制約", "## 4. テストガイドの使い方と不具合の報告の経路",
               "テスト環境の構築（テストチームが使う環境へのデプロイ・テストデータ・実環境でのシナリオの実走）は、この文書の範囲の外である"]
DONE = "判定: 実装の完了（開いた穴が無い）"

# 名前 → (試料を作る関数, 期待の終了コード, 含む語, 含まない語)。語は標準出力・標準エラー・table.md・guide.md を繋いだものに当てる。
CASES: dict[str, tuple] = {
    "完了: 開いた穴が無い（陽性対照）": (base, 0, [DONE, "| F1-1 | spec/order.md:7 | 1 | 0 | 確かめた |", "| F1-2 | spec/order.md:8 | 0 | 1 | 確かめた |",
                                     "| F1-4 | spec/order.md:10 | 0 | 0 | 外した（手で確かめる） |", "ref（Red テスト）あり 1 件・引用あり 2 件・両方 0 件・どちらも無い 0 件・外した 1 件",
                                     "| S-001 | 1 | 確かめた |", "状態: 実装の完了", *GUIDE_HEADS, "**Red テスト**（`python3 -m unittest discover scaffold/tests`）: 仕様のケース 1 件（F1-1）",
                                     "**e2e**（`pytest tests/e2e`）: 仕様のケース 2 件（F1-2, F1-3）・画面 S-001", "**実環境で確かめる**（Q-R-002）", "**範囲の外**（Q-R-003）",
                                     "**テストにしないと決めた仕様のケース**（F1-4）"], ["case:", "下書き"]),
    "穴: テストが無い": (edit(NO_F13), 3, ["判定: まだ（開いた穴 1 件）", "case:F1-3  仕様のケース F1-3（spec/order.md:9）: テストが無い", "状態: 下書き"], [DONE]),
    "穴: 境目に当たる語は引用でない": (edit(many(NO_F13, NEAR)), 3, ["case:F1-3  仕様のケース F1-3（spec/order.md:9）: テストが無い"], [DONE]),
    "穴: 結果が無い（Red テストがどの組にも無い）": (edit(no_red), 3, ["case:F1-1  仕様のケース F1-1（spec/order.md:7）: 結果が無い"], [DONE]),
    "穴: 全部落ちた": (edit(e2e_fail), 3, ["case:F1-2  仕様のケース F1-2（spec/order.md:8）: 落ちた", "screen:S-001  画面 S-001: 落ちた",
                                         "suite:e2e  テストの組 e2e（pytest tests/e2e）: 落ちた"], [DONE, "**e2e**（"]),
    "穴: 2 つの組に入るファイルはどちらかが落ちれば落ちた": (edit(many(e2e_fail, lambda p: p["judgments"]["suites"].append(
        {"name": "全部", "command": "pytest tests", "paths": ["tests/"], "result": "pass"}))), 3,
        ["case:F1-2  仕様のケース F1-2（spec/order.md:8）: 落ちた"], [DONE]),
    "穴: excluded を外すと穴": (edit(put("docs/v1/spec/spec_ir.json", json.dumps({"features": IR["features"]}))), 3,
                            ["case:F1-4  仕様のケース F1-4（spec/order.md:10）: テストが無い"], [DONE, "外した（"]),
    "穴: 画面にテストが無い": (edit(put("docs/v1/requirements/screens/data/screens.csv", "画面ID,画面名\nS-001,注文\nS-002,一覧\n")), 3,
                         ["screen:S-002  画面 S-002: テストが無い"], [DONE]),
    "穴: 振る舞いに振り分けた決定": (edit(qa_set("Q-R-003", {"class": "振る舞い"})), 3, ["qa:Q-R-003  Q&A Q-R-003（旧データの移行は）: 振る舞いの決定が仕様に引かれていない"], [DONE]),
    "穴: 暫定反映と確認中（共有と内部）": (edit(many(add_qa(qa_row("Q-R-004", "締めの日は", state="暫定反映")), add_qa(qa_row("Q-R-005", "上限は", state="確認中")),
                                            put("docs/v1/spec/qa-dev.csv", QA_HEAD + qa_row("D-001", "索引の形は", state="確認中")))), 3,
                                ["qa:Q-R-004  Q&A Q-R-004（締めの日は）: 暫定反映のまま", "qa:Q-R-005  Q&A Q-R-005（上限は）: 確認中", "qa:D-001  Q&A D-001（索引の形は）: 確認中",
                                 "確認中（共有と内部）2 件"], [DONE]),
    "穴: 違い（直す）と定義に無い異常": (edit(many(jset("visual", [{"target": "S-001 注文", "against": "モック", "result": "違い（直す）"}]),
                                          jset("flow_errors", [{"scenario": "受注", "allowed": "数量の入れ忘れ", "defined": False}]))), 3,
                              ["visual:S-001 注文  見た目 S-001 注文（モック と比べた）: 違い（直す）", "flow:受注  流れの途中のエラー 受注（数量の入れ忘れ）: 定義に入っていない",
                               "| 受注 | 数量の入れ忘れ | いいえ |"], [DONE]),
    "穴: 開いている spec-loop の Issue だけ": (edit(lambda p: p.__setitem__("issues", [
        {"number": 5, "title": "機能 A", "body": "<!-- spec-loop-handoff: v3 -->\nx"}, {"number": 6, "title": "他", "body": "x"},
        {"number": 7, "title": "閉じた", "body": "<!-- spec-loop-handoff: v3 -->", "state": "CLOSED"}])), 3,
        ["issue:#5  Issue #5（機能 A）: 開いている spec-loop の Issue", "判定: まだ（開いた穴 1 件）"], ["issue:#6", "issue:#7"]),
    "通る: 比べる相手が無い・異常の定義が無い": (edit(many(jset("visual", {"none": "モックが無い"}), jset("flow_errors", {"none": "シナリオが無い"}))), 0,
                                  [DONE, "比べていない・定義が無い: モックが無い", "比べていない・定義が無い: シナリオが無い"], []),
    "通る: 違い（そのまま）と比べられないは人に見てほしいことに載る": (edit(jset("visual", [{"target": "S-001 注文", "against": "モック", "result": "違い（そのまま）", "reason": "余白は製品で決める"},
                                                                {"target": "帳票", "against": "見本", "result": "比べられない", "reason": "開く道具が無い"}])), 0,
                                            [DONE, "**見た目（違い（そのまま））**: S-001 注文——モック と。余白は製品で決める", "**見た目（比べられない）**: 帳票——見本 と。開く道具が無い"], []),
    "holes: Issue にした穴はチェックリストの行で出る": (edit(many(NO_F13, holes({"case:F1-3": {"issue": 77}}))), 3,
                                        ["- [ ] #77 仕様のケース F1-3（spec/order.md:9）: テストが無い", "## 親 Issue のチェックリスト（Issue にした穴）\n\n- [ ] #77 ", "| `case:F1-3` | 仕様のケース F1-3（spec/order.md:9）: テストが無い | Issue #77 |",
                                         "判定: まだ（開いた穴 1 件）"], [DONE]),
    "holes: 同じ Issue にした穴は 1 行": (edit(many(NO_F13, e2e_fail, holes({"case:F1-2": {"issue": 77}, "case:F1-3": {"issue": 77}, "suite:e2e": {"issue": 78},
                                                           "screen:S-001": {"issue": 78}}))), 3,
                                ["- [ ] #77 仕様のケース F1-2（spec/order.md:8）: 落ちた / 仕様のケース F1-3（spec/order.md:9）: テストが無い"], []),
    "holes: チェックリストの題に # と依存の語を残さない": (edit(many(
        lambda p: p.__setitem__("issues", [{"number": 5, "title": "#12 に依存する depends 機能", "body": "<!-- spec-loop-handoff: v3 -->"}]),
        holes({"issue:#5": {"issue": 88}}))), 3, ["- [ ] #88 Issue No.5（No.12 に依拠する dep.s 機能）: 開いている spec-loop の Issue"], []),
    "方向づけ: 内部の Q&A の番号をどの欄から来ても出さない": (edit(many(
        put("docs/v1/spec/spec_ir.json", json.dumps({**IR, "excluded": [{"ref": "F1-4", "reason": "D-003 で決めた"}]}, ensure_ascii=False)),
        jset("focus", [{"theme": "通し（D-S-004）", "detail": "D-001 の索引を見る"}, {"theme": "全角", "detail": "Ｄ－００９ と v2-D-008"}]),
        jset("visual", [{"target": "帳票", "against": "見本", "result": "比べられない", "reason": "D-002 のとおり"}]),
        jset("guide", {"test_guide": "D-R-005 の手順", "bug_report": "Issue に（D-006）"}))), 0,
        [DONE, "**通し（（内部の番号））**: （内部の番号） の索引を見る", "（F1-4）: （内部の番号） で決めた", "テストガイド: （内部の番号） の手順"],
        ["guide:D-001", "guide:D-002", "guide:D-003", "guide:D-S-004", "guide:D-R-005", "guide:D-006", "guide:Ｄ－００９", "guide:D-008"]),
    "方向づけ: ./ つきの paths でも確かめた範囲に数える": (edit(lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["./tests/e2e/"])), 0,
                                              [DONE, "**e2e**（`pytest tests/e2e`）: 仕様のケース 2 件（F1-2, F1-3）・画面 S-001"], []),
    "違反: 回していないテストを理由で残す": (edit(many(no_red, holes({"case:F1-1": {"reason": "時間が無い"}}))), 1, ["holes: case:F1-1: 仕様のケース・画面・落ちた組"], ["書いた:"]),
    "判定しない: 中間表現の cases が配列でない": (edit(put("docs/v1/spec/spec_ir.json", json.dumps({"features": [{"id": "order", "cases": 5}]}))), 2,
                                        ["判定していない:", "features・features[].cases・excluded が配列でない"], ["書いた:", "Traceback"]),
    "判定しない: 中間表現の excluded が配列でない": (edit(put("docs/v1/spec/spec_ir.json", json.dumps({"features": [], "excluded": 3}))), 2,
                                           ["判定していない:", "が配列でない"], ["書いた:", "Traceback"]),
    "穴: 前の版の印の spec-loop の Issue も数える": (edit(lambda p: p.__setitem__("issues", [{"number": 8, "title": "機能 B", "body": "<!-- spec-loop-handoff: v2 -->\nx"},
                                                                                {"number": 9, "title": "他", "body": "<!-- spec-loop-handof: v3 -->"}])), 3,
                                           ["issue:#8  Issue #8（機能 B）: 開いている spec-loop の Issue"], ["issue:#9"]),
    "違反: 落ちた組を理由で残す": (edit(many(e2e_fail, holes({"suite:e2e": {"reason": "環境待ち"}, "case:F1-2": {"issue": 9}, "case:F1-3": {"issue": 9},
                                                          "screen:S-001": {"issue": 9}}))), 1, ["holes: suite:e2e: 仕様のケース・画面・落ちた組・暫定反映・確認中・開いている spec-loop の Issue の穴は理由で残せない"], ["書いた:"]),
    "違反: 落ちたケースを理由で残す": (edit(many(e2e_fail, holes({"suite:e2e": {"issue": 9}, "case:F1-2": {"reason": "x"}, "case:F1-3": {"issue": 9},
                                                            "screen:S-001": {"reason": "x"}}))), 1, ["holes: case:F1-2: 仕様のケース・画面・落ちた組", "holes: screen:S-001: 仕様のケース・画面・落ちた組"], ["書いた:"]),
    "違反: 暫定反映・確認中・開いている Issue を理由で残す": (edit(many(add_qa(qa_row("Q-R-004", "締めの日は", state="暫定反映")), add_qa(qa_row("Q-R-005", "上限は", state="確認中")),
        lambda p: p.__setitem__("issues", [{"number": 5, "title": "機能 A", "body": "<!-- spec-loop-handoff: v3 -->"}]),
        holes({"qa:Q-R-004": {"reason": "x"}, "qa:Q-R-005": {"reason": "x"}, "issue:#5": {"reason": "x"}}))), 1,
        ["holes: qa:Q-R-004: 仕様のケース・画面・落ちた組", "holes: qa:Q-R-005: 仕様のケース・画面・落ちた組", "holes: issue:#5: 仕様のケース・画面・落ちた組"], ["書いた:"]),
    "通る: . で始まる場所の組の下は探す": (edit(many(NO_F13, put(".hidden/t/test_h.py", "# F1-3\n"), put(".hidden/t/.cache/x.py", "# S-009\n"),
                                               lambda p: p["judgments"]["suites"].append({"name": "隠し", "command": "pytest .hidden/t", "paths": [".hidden/t/"], "result": "pass"}))), 0,
                                       [DONE, "| F1-3 | spec/order.md:9 | 0 | 1 | 確かめた |"], []),
    "holes: 理由つきの穴は開いた穴でない": (edit(many(qa_set("Q-R-003", {"class": "振る舞い"}), holes({"qa:Q-R-003": {"reason": "次の版で仕様に戻す"}}))), 0,
                                ["判定: 実装の完了", "| `qa:Q-R-003` | Q&A Q-R-003（旧データの移行は）: 振る舞いの決定が仕様に引かれていない | 理由つきで残す: 次の版で仕様に戻す |",
                                 "**残した穴**: Q&A Q-R-003（旧データの移行は）: 振る舞いの決定が仕様に引かれていない——次の版で仕様に戻す"], ["状態: 下書き"]),
    "通る: 振る舞い・見た目・流れは理由で残せる（陽性対照）": (edit(many(qa_set("Q-R-003", {"class": "振る舞い"}),
        jset("visual", [{"target": "S-001 注文", "against": "モック", "result": "違い（直す）"}]),
        jset("flow_errors", [{"scenario": "受注", "allowed": "数量の入れ忘れ", "defined": False}]),
        holes({"qa:Q-R-003": {"reason": "x"}, "visual:S-001 注文": {"reason": "x"}, "flow:受注": {"reason": "x"}}))), 0, [DONE], []),
    "違反: テストのないケースも理由で残せない": (edit(many(NO_F13, holes({"case:F1-3": {"reason": "期待が未定"}}))), 1, ["holes: case:F1-3: 仕様のケース・画面・落ちた組", "excluded"], ["書いた:"]),
    "違反: テストのない画面も理由で残せない": (edit(many(put("docs/v1/requirements/screens/data/screens.csv", "画面ID,画面名\nS-001,注文\nS-002,一覧\n"),
                                                holes({"screen:S-002": {"reason": "管理画面"}}))), 1, ["holes: screen:S-002: 仕様のケース・画面・落ちた組"], ["書いた:"]),
    "方向づけ: D- の形の仕様のケースの番号は置き換えない": (edit(many(put("docs/v1/spec/order.md", SPEC.replace("| F1-3 |", "| D-007 |").replace("| F1-2 |", "| D-002 |")),
                                                       put("tests/e2e/test_flow.py", "# D-002 と S-001 と D-007\n"))), 0,
        [DONE, "**e2e**（`pytest tests/e2e`）: 仕様のケース 2 件（D-002, D-007）"], ["guide:（内部の番号）"]),
    "方向づけ: excluded のケースは確かめた範囲に数えない": (edit(put("tests/e2e/test_flow.py", "# F1-2 と S-001 と（F1-3）と F1-4\n")), 0,
                                              [DONE, "**e2e**（`pytest tests/e2e`）: 仕様のケース 2 件（F1-2, F1-3）・画面 S-001", "| F1-4 | spec/order.md:10 | 0 | 1 | 外した（手で確かめる） |"], []),
    "方向づけ: コマンドのバッククォート": (edit(lambda p: p["judgments"]["suites"][1].__setitem__("command", "pytest `x` tests/e2e")), 0,
                               [DONE, "| e2e | ``pytest `x` tests/e2e`` |", "**e2e**（``pytest `x` tests/e2e``）"], []),
    "方向づけ: 改行を含む質問は 1 行に畳む": (edit(many(put("docs/v1/shared/qa.csv", QA_HEAD + qa_row("Q-R-001", "割引の率は", target="spec/order.md") + qa_row("Q-R-002", "稼働率は")
                                                    + qa_row("Q-R-003", '"一行目\n- [ ] #99 偽"')),
                                                qa_set("Q-R-003", {"class": "振る舞い"}), holes({"qa:Q-R-003": {"reason": "x"}}))), 0,
                                  [DONE, "**残した穴**: Q&A Q-R-003（一行目 - [ ] #99 偽）"], ["\n- [ ] #99"]),
    "チェックリスト: 内部の Q&A の番号を置き換える": (edit(many(put("docs/v1/spec/qa-dev.csv", QA_HEAD + qa_row("D-001", "索引の形は", state="確認中")),
                                                  holes({"qa:D-001": {"issue": 50}}))), 3,
                                       ["- [ ] #50 Q&A （内部の番号）（索引の形は）: 確認中（開いている差し戻し）"], ["- [ ] #50 Q&A D-001"]),
    "引用: paths の . でも正本と scaffold の生成物は探さない": (edit(many(NO_F13, put("scaffold/issues/order.md", "# F1-3\n"), put("scaffold/refs/x.md", "F1-3\n"),
                                                         lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["."]))), 3,
                                               ["case:F1-3  仕様のケース F1-3（spec/order.md:9）: テストが無い"], [DONE]),
    "引用: paths の . でも scaffold の tests は探す（陽性対照）": (edit(many(NO_F13, put("scaffold/tests/test_x.py", "# F1-3\n"),
                                                           lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["."]))), 0, [DONE], []),
    "引用: symlink の scaffold でも ref が当たる": (edit(many(drop_files("scaffold/tests/test_order.py"), put("build/scaffold/tests/test_order.py", "# Red テスト\n"),
                                                    lambda p: p.__setitem__("symlinks", {"scaffold": "build/scaffold"}))), 0,
                                         [DONE, "| F1-1 | spec/order.md:7 | 1 | 0 | 確かめた |"], []),
    "引用: symlink で正本を指す paths でも探さない": (edit(many(NO_F13, lambda p: p.__setitem__("symlinks", {"alias": "docs"}),
                                                        lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["alias"]))), 3,
                                             ["case:F1-3  仕様のケース F1-3（spec/order.md:9）: テストが無い"], [DONE]),
    "引用: 正本のファイルへの symlink でも探さない": (edit(many(NO_F13, lambda p: p.__setitem__("symlinks", {"tests/e2e/spec_link.md": "../../docs/v1/spec/order.md"}))), 3,
                                           ["case:F1-3  仕様のケース F1-3（spec/order.md:9）: テストが無い"], [DONE]),
    "引用: scaffold の perf は探す（陽性対照）": (edit(many(NO_F13, put("scaffold/perf/test_p.py", "# F1-3\n"),
                                                  lambda p: p["judgments"]["suites"].append({"name": "性能", "command": "pytest scaffold/perf", "paths": ["scaffold/perf"], "result": "pass"}))), 0, [DONE], []),
    "違反: symlink の後ろの ..": (edit(many(put("tests/other/x.py", "# x\n"), lambda p: p.__setitem__("symlinks", {"link": "tests/e2e"}),
                                          lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["link/../other"]))), 1,
                                ["suites[1]: paths の link/../other は symlink の後ろに .. があり"], ["書いた:", "Traceback"]),
    "判定しない: spec-loop の印に版が無い": (edit(lambda p: p.__setitem__("spec_marker", "<!-- spec-loop-handoff -->")), 2,
                                    ["判定していない:", "HANDOFF_MARKER の形が違う"], ["書いた:", "Traceback"]),
    "書かない: 読めない出力のディレクトリ": (edit(many(lambda p: p.__setitem__("out_pre", {".readiness": "x"}), lambda p: p.__setitem__("out_mode", 0o000))), 5,
                                 ["書かない:", "読めない"], ["Traceback"]),
    "違反: paths に NUL": (edit(lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["tests/e2e/\u0000"])), 1, ["suites[1]: paths の", "NUL がある"], ["書いた:", "Traceback"]),
    "書かない: 書けない出力のディレクトリ": (edit(many(lambda p: p.__setitem__("out_pre", {".readiness": "x"}), lambda p: p.__setitem__("out_ro", True))), 5,
                                 ["書かない:", "書けない"], ["Traceback"]),
    "違反: 振り分け漏れ": (edit(qa_del("Q-R-002")), 1, ["qa: 仕様に引かれていない決定 Q-R-002（稼働率は）を振り分けていない"], ["書いた:"]),
    "違反: 引かれた決定を振り分ける": (edit(qa_set("Q-R-001", {"class": "振る舞い"})), 1, ["qa: Q-R-001 は仕様に引かれていない決定に無い"], ["書いた:"]),
    "違反: 決まりの外の class": (edit(qa_set("Q-R-002", {"class": "性能"})), 1, ["qa: Q-R-002: class が 振る舞い・範囲の外・非機能・基盤 のどれでもない"], ["書いた:"]),
    "違反: 理由の無い範囲の外": (edit(qa_set("Q-R-003", {"class": "範囲の外"})), 1, ["qa: Q-R-003: class が 範囲の外 なら reason"], ["書いた:"]),
    "違反: 理由の無い非機能・基盤": (edit(qa_set("Q-R-002", {"class": "非機能・基盤", "reason": " "})), 1, ["qa: Q-R-002: class が 非機能・基盤 なら reason"], ["書いた:"]),
    "違反: visual が無い": (edit(lambda p: p["judgments"].pop("visual")), 1, ["visual: 無いか、配列でも"], ["書いた:"]),
    "違反: none の理由が空": (edit(jset("flow_errors", {"none": ""})), 1, ["flow_errors: none の理由が空か 1 行でない"], ["書いた:"]),
    "違反: 理由の無い違い（そのまま）": (edit(jset("visual", [{"target": "S-001", "against": "モック", "result": "違い（そのまま）"}])), 1,
                              ["visual[0]: result が 違い（そのまま） なら reason"], ["書いた:"]),
    "違反: defined が真偽でない": (edit(jset("flow_errors", [{"scenario": "受注", "allowed": "x", "defined": "yes"}])), 1, ["flow_errors[0]: defined が真偽でない"], ["書いた:"]),
    "違反: 今の穴に無い holes の鍵": (edit(holes({"case:F1-3": {"reason": "古い"}})), 1, ["holes: case:F1-3 は今の穴に無い"], ["書いた:"]),
    "違反: holes の値が両方": (edit(many(NO_F13, holes({"case:F1-3": {"reason": "x", "issue": 3}}))), 1, ["holes: case:F1-3: {\"reason\""], ["書いた:"]),
    "違反: holes の issue が真偽": (edit(many(NO_F13, holes({"case:F1-3": {"issue": True}}))), 1, ["holes: case:F1-3: {\"reason\""], ["書いた:"]),
    "違反: focus が空": (edit(jset("focus", [])), 1, ["focus（人に重点的に見てほしいこと）が 1 つ以上の配列でない"], ["書いた:"]),
    "違反: 決まりの外の最上位のキー": (edit(jset("ratio", 0.98)), 1, ["最上位に決まりの外のキー: ratio"], ["書いた:"]),
    "判定しない: suites が無い": (edit(lambda p: p["judgments"].pop("suites")), 2, ["判定していない: 判断のファイルに suites"], ["書いた:"]),
    "判定しない: scan でも suites が無い": (edit(many(lambda p: p["judgments"].pop("suites"), lambda p: p.__setitem__("cmd", "scan"))), 2, ["判定していない: 判断のファイルに suites"], []),
    "判定しない: --issues が無い": (edit(lambda p: p.__setitem__("issues", None)), 2, ["判定していない:", "Issue の一覧"], ["書いた:"]),
    "判定しない: 読めない判断のファイル": (edit(lambda p: p.__setitem__("judgments", "{")), 2, ["判定していない:", "JSON として読めない"], ["書いた:"]),
    "TypeScript: 本物の scaffold の Red テストで ref を数える": (real("TypeScript 5"), 0, ["ref（Red テスト）あり 2 件・引用あり 0 件"], ["case:F1-1", "case:F1-2"]),
    "TypeScript: Red テストを外すと ref が 0（陽性対照）": (real("TypeScript 5", drop_matching(".test.mts")), 0,
                                                    ["ref（Red テスト）あり 0 件", "case:F1-1  仕様のケース F1-1（spec/order.md:7）: テストが無い",
                                                     "case:F1-2  仕様のケース F1-2（spec/order.md:8）: テストが無い"], []),
    "TypeScript: 確認表で Red テストのケースを確かめた": (real("TypeScript 5", cmd="report"), 3,
                                                ["| F1-1 | spec/order.md:7 | 1 | 0 | 確かめた |", "| F1-2 | spec/order.md:8 | 1 | 0 | 確かめた |",
                                                 "`case:F1-3`", "`case:F1-4`"], ["`case:F1-1`", "`case:F1-2`"]),
    "TypeScript: 正本を別に渡しても（--canon）Red テストは製品のリポジトリで見る": (real("TypeScript 5", lambda p: p.__setitem__("canon", True)), 0,
                                                                ["ref（Red テスト）あり 2 件・引用あり 0 件"], ["case:F1-1", "case:F1-2"]),
    "TypeScript: spec-loop の置き場所が docs/_spec-loop でも ref を数える": (real("TypeScript 5", under_spec_loop_dir), 0,
                                                                ["ref（Red テスト）あり 2 件・引用あり 0 件"], ["case:F1-1", "case:F1-2"]),
    "Python: 本物の scaffold（言語 Python）の Red テストで ref を数える": (real("Python 3.12", suite=PY_SUITE), 0, ["ref（Red テスト）あり 2 件・引用あり 0 件"], ["case:F1-1", "case:F1-2"]),
    "Python: Red テストのファイルが無くても ref を数える（前のまま）": (real("Python 3.12", drop_matching(".py"), suite=PY_SUITE), 0,
                                                       ["ref（Red テスト）あり 2 件", "case:F1-1  仕様のケース F1-1（spec/order.md:7）: 結果が無い"], []),
    "生成器の無い言語: 置かれたファイルがあっても ref を数えない": (real("Go 1.22", put("scaffold/tests/test_f_001.py", "# 古い\n"), put("scaffold/tests/f_001.test.mts", "// 古い\n")), 0,
                                                     ["ref（Red テスト）あり 0 件", "case:F1-1  仕様のケース F1-1（spec/order.md:7）: テストが無い"], []),
    "判定しない: 言語の読み方を持たない spec-loop": (edit(lambda p: p.__setitem__("spec_edits", [("\ndef generator_for(", "\ndef generator_for_gone(")])), 2,
                                         ["spec-loop が古い（scaffold.py に generator_for が無い）"], ["書いた:"]),
    "判定しない: 生成器の test_file を持たない spec-loop": (edit(lambda p: p.__setitem__("spec_edits", [("\nGENERATORS = (PYTHON, TYPESCRIPT)\n", "\nGENERATORS = (PYTHON, TYPESCRIPT)\nPYTHON.test_file = None\n")])), 2,
                                                  ["scaffold.py の PYTHON に test_file が無い"], ["書いた:"]),
    "判定しない: 違う --spec-loop": (edit(lambda p: p.__setitem__("args", ["--spec-loop", "@nowhere"])), 2, ["判定していない:", "scripts/scaffold.py"], ["書いた:"]),
    "判定しない: 版が無い": (edit(lambda p: [p["files"].pop(k) for k in [k for k in p["files"] if k.startswith("docs/")]] and p["files"].__setitem__("docs/README.md", "x")), 2,
                       ["判定していない:", "版（v1 など）が 1 つも無い"], ["書いた:"]),
    "判定しない: 無いパスの組": (edit(lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["tests/none/"])), 1, ["suites[1]: paths の tests/none/ が無い"], ["書いた:"]),
    "書かない: 印の無い空でないディレクトリ": (edit(lambda p: p.__setitem__("out_pre", {"keep.txt": "x"})), 5, ["書かない:", "印 .readiness の無い"], ["書いた:"]),
    "書く: 印があれば作り直す": (edit(lambda p: p.__setitem__("out_pre", {".readiness": "x", "table.md": "古い"})), 0, [DONE, "# テストフェーズへの引き渡しの確認表"], ["古い"]),
    "scan: 振り分ける決定と穴の候補を出す": (edit(many(NO_F13, lambda p: p.__setitem__("cmd", "scan"))), 0,
                                ["仕様に引かれていない共有の Q&A の決定（judgments の qa に全部振り分ける）:", "  Q-R-002  稼働率は", "  Q-R-003  旧データの移行は",
                                 "  case:F1-3  仕様のケース F1-3（spec/order.md:9）: テストが無い"], ["qa:Q-R-002", "書いた:"]),
    "画面: Red テストが緑でも、画面のテストが無ければ穴": (edit(MARKED), 3,
        [NO_SCREEN, "判定: まだ（開いた穴 1 件）", "| F1-1 | spec/order.md:7 | 1 | 0 | 確かめた。画面はまだ（画面のテストが無い） |", "画面でも確かめるケース 1 件: 画面のテストで確かめた 0 件・まだ 1 件",
         "画面のテストと読んだ組: 無い（suites に screen が true の組が無い）", "| F1-1 | — | 画面のテストが無い |", "仕様のケース 0 件\n", "**画面ではまだ確かめていない**（上の件数に入れていない）: F1-1"], [DONE, "case:F1-1"]),
    "画面: scan も穴の候補に出す": (edit(many(MARKED, lambda p: p.__setitem__("cmd", "scan"))), 0, [NO_SCREEN, "まだ 1 件"], []),
    "画面: 画面のテストが緑なら穴は消える（陽性対照）": (marked(body="test('F1-1 左端の値')\n"), 0,
        [DONE, "画面でも確かめるケース 1 件: 画面のテストで確かめた 1 件・まだ 0 件", "画面のテストと読んだ組: e2e", "| F1-1 | tests/e2e/test_flow.py | 確かめた |",
         "| F1-1 | spec/order.md:7 | 1 | 1 | 確かめた |", "仕様のケース 1 件（F1-1）"], ["case-screen:", "画面はまだ", "画面ではまだ"]),
    "画面: 落ちた組では消えない": (marked(e2e_fail, body="F1-1\n"), 3, ["case-screen:F1-1  画面でも確かめるケース F1-1（spec/order.md:7）: 画面のテストが落ちた"], [DONE]),
    "画面: screen の無い組の引用では消えない": (edit(many(MARKED, flow("F1-1\n"))), 3, [NO_SCREEN], [DONE]),
    "画面: screen が false の組の引用では消えない": (marked(lambda p: p["judgments"]["suites"][1].__setitem__("screen", False), body="F1-1\n"), 3, [NO_SCREEN], [DONE]),
    "画面: screen の組の下でも Red テストは画面のテストでない": (marked(put("scaffold/tests/test_order.py", "# F1-1\n"), lambda p: p["judgments"]["suites"][1].__setitem__("paths", ["."])), 3,
                                                 [NO_SCREEN], [DONE]),
    "画面: 決定表の行と、表に無い番号": (edit(many(ir_with(cases=[{"id": "c1", "ref": "F1-1"}], tables=[{"rules": [{"ref": "F1-2", **MARK}, {"ref": "T-9", **MARK}, {"ref": "T-8"}]}]), screen_suite)), 3,
        ["case-screen:T-9  画面でも確かめるケース T-9（仕様のテストケースの表に無い番号）: 画面のテストが無い", "判定: まだ（開いた穴 1 件）", "| F1-2 | tests/e2e/test_flow.py | 確かめた |"], ["case-screen:F1-2", "T-8"]),
    "画面: トレースのケース": (edit(ir_with(cases=[{"id": "c1", "ref": "F1-1", "trace": [], **MARK}])), 3, [NO_SCREEN], [DONE]),
    "画面: 同じ ref のどれか 1 つに印があればよい": (edit(ir_with(cases=[{"id": "c1", "ref": "F1-1"}, {"id": "c2", "ref": "F1-1", **MARK}, {"id": "c3", "ref": "F1-1"}])), 3,
                                       [NO_SCREEN, "画面でも確かめるケース 1 件"], [DONE]),
    "画面: 飾りつき・全角の ref も同じ番号": (marked(ir_with(cases=[{"id": "c1", "ref": "F1-1"}, {"id": "c2", "ref": "`Ｆ１-１`", **MARK}]), body="F1-1\n"), 0, [DONE, "| F1-1 | tests/e2e/test_flow.py | 確かめた |"], []),
    "画面: excluded に挙げても印は消えない": (edit(many(MARKED, put("docs/v1/spec/spec_ir.json", json.dumps({**IR, "features": [{"id": "order", "cases": [{"id": "c1", "ref": "F1-1"}, {"id": "c4", "ref": "F1-4", **MARK}]}]})))), 3,
                                   ["case-screen:F1-4", "外した（手で確かめる）。画面はまだ"], [DONE]),
    "画面: 理由で残せない": (edit(many(MARKED, holes({"case-screen:F1-1": {"reason": "手で見る"}}))), 1, ["holes: case-screen:F1-1: 画面でも確かめるケースの穴は理由で残せない", "印が誤りなら spec-loop の周で印を外す"], ["書いた:", "excluded"]),
    "画面: Issue にできる": (edit(many(MARKED, holes({"case-screen:F1-1": {"issue": 77}}))), 3, ["- [ ] #77 画面でも確かめるケース F1-1（spec/order.md:7）: 画面のテストが無い"], [DONE]),
    **{f"画面: 範囲は数えない {t!r}": (marked(body=t + "\n"), 3, [NO_SCREEN + "（番号の範囲の引用だけ: tests/e2e/test_flow.py）"], [DONE]) for t in RANGES},
    **{f"画面: 範囲でない {t!r}": (marked(body=t + "\n"), 0, [DONE], ["case-screen:"]) for t in SINGLES},
    **{f"画面: 番号の形 {ref} {body!r}": (edit(many(ir_with(cases=[{"id": "c1", "ref": "F1-1"}], tables=[{"rules": [{"ref": ref, **MARK}]}]), screen_suite, flow(body + "\n"))), 0 if counted else 3,
                                       [DONE, f"| {ref} | tests/e2e/test_flow.py | 確かめた |"] if counted else [f"case-screen:{ref}  "], [] if counted else [DONE]) for ref, body, counted in FORMS},
    **{f"画面: 書いたままの綴りの番号 {ref} {body!r}": (edit(many(ir_with(cases=[{"id": "c1", "ref": "F1-1"}], tables=[{"rules": [{"ref": ref, **MARK}]}]), screen_suite, flow(body + "\n"))), 0, [DONE, "| tests/e2e/test_flow.py | 確かめた |"], ["case-screen:"])
       for ref, body in (("F1-①", "test('F1-①：3 件返す')"), ("画面A：1", "画面A:1 の値"), ("画面A：1", "画面A：1：2 件"), ("`①`", "「①」 在庫なし"), ("①a", "①a 左端"), ("①", "「①」 在庫なし"), ("①", "【1】 在庫なし"), ("F1-①", "test('F1-① 在庫なし')"), ("正常①", "正常① の値"), ("注文／取消", "注文／取消 の画面"), ("画面A：1", "画面A：1 の値"), ("F1①", "F1① の値"))},
    **{f"画面: 書いたままの綴りの範囲 {ref} {body!r}": (edit(many(ir_with(cases=[{"id": "c1", "ref": "F1-1"}], tables=[{"rules": [{"ref": ref, **MARK}]}]), screen_suite, flow(body + "\n"))), 3, ["画面のテストが無い（番号の範囲の引用だけ: tests/e2e/test_flow.py）"], [DONE])
       for ref, body in (("画面A：1", "画面A：1〜画面A：5 の画面"), ("画面A：1", "「画面A：1」〜「画面A：5」"), ("TC①", "TC① - TC③ の画面"), ("F1①", "F1③ - F1① の画面"), ("R-F10：2", "R-F10：1 - R-F10：2 の画面"), ("F1-a①", "F1-a①からF1-a③"), ("IPv4／IPv6", "IPv4/IPv6 - IPv4／IPv8"))},
    **{f"画面: 同じ番号の 2 つの綴り {'と'.join(refs)} {body!r}": (edit(many(ir_with(cases=[{"id": "c1", "ref": "F1-1"}], tables=[{"rules": [{"ref": r, **MARK} for r in refs]}]), screen_suite, flow(body + "\n"))), 0,
                                                       [DONE, "画面でも確かめるケース 1 件: 画面のテストで確かめた 1 件"], ["case-screen:"])
       for refs, body in ((("画面A:1", "画面A：1"), "画面A：1 の値"), (("画面A：1", "画面A:1"), "画面A:1 の値"), (("1", "①"), "「①」 手順"), (("①", "1"), "「①」 手順"), (("①", "1"), "【1】 手順"))},
    "画面: 裸の数字の番号には書き方を言う": (edit(many(ir_with(cases=[{"id": "c1", "ref": "F1-1"}], tables=[{"rules": [{"ref": "3", **MARK}]}]), screen_suite, flow("3\n"))), 3, ["英字と数字の組でない番号は 【3】 か 「3」 と書いたものだけを数える"], [DONE]),
    "画面: 印の無いケースは範囲の端も今までどおり数える": (edit(put("tests/e2e/test_flow.py", "# F1-2〜F1-3 と S-001\n")), 0, [DONE], ["画面でも確かめる"]),
    **{f"画面: 印の形の誤り {name}": (edit(ir_with(cases=[{"id": "c1", "ref": "F1-1"}, bad])), 2, ["判定していない:", "画面でも確かめる印の形が違う", "order.cases[1]"], ["書いた:", "Traceback"]) for name, bad in {
        "配列でない": {"ref": "F1-2", "also": "screen"}, "空": {"ref": "F1-2", "also": []}, "知らない値": {"ref": "F1-2", "also": ["Screen"]}, "重複": {"ref": "F1-2", "also": ["screen", "screen"]},
        "ref が無い": {"also": ["screen"]}, "ref が文字列でない": {"ref": 5, "also": ["screen"]}, "ref が空": {"ref": " ", "also": ["screen"]}}.items()},
    "画面: 印を読めない古い spec-loop に印": (edit(many(MARKED, lambda p: p.__setitem__("spec_edits", [("\ndef check_also(", "\ndef check_also_gone(")]))), 2,
                                   ["判定していない:", "spec-loop が古い（scaffold.py に check_also が無い）"], ["書いた:"]),
    "画面: 印の無い正本なら、印を読めない古い spec-loop でも今までどおり": (edit(lambda p: p.__setitem__("spec_edits", [("\ndef check_also(", "\ndef check_also_gone(")])), 0, [DONE], ["画面でも確かめる"]),
    **{f"画面: 印の無い正本では screen を読まない {v!r}": (edit(lambda p, v=v: p["judgments"]["suites"][1].__setitem__("screen", v)), 0, [DONE], ["screen", "画面でも確かめる"]) for v in ("yes", None, 1, True)},
    "画面: screen が真偽でない": (marked(lambda p: p["judgments"]["suites"][1].__setitem__("screen", "yes"), body="F1-1\n"), 1, ["suites[1]: screen が真偽でない"], ["書いた:"]),
    "画面: Red テストを作らない言語でも印を読む": (real("Go 1.22", real_mark, put("scaffold/tests/.keep", ""), mark=True), 0, ["ref（Red テスト）あり 0 件", "case-screen:F1-1"], []),
    "画面: 本物の scaffold の印つきの正本": (real("TypeScript 5", real_mark, mark=True), 0, ["ref（Red テスト）あり 2 件", NO_SCREEN], ["case:F1-1", "case-screen:F1-2"]),
    "正本を別に渡す（--canon）": (edit(lambda p: p.__setitem__("canon", True)), 0, [DONE], []),
}


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise AssertionError(f"{name}{(': ' + detail) if detail else ''}")


def snapshot(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(str(p.relative_to(root)).encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()


def run_one(plugins: Path, work: Path, build) -> tuple[int, str, bool, list[str]]:
    """(終了コード, 出力と書いた文書, 読むだけを守ったか, 書いた出力のファイル)。"""
    p = build()
    if work.exists():
        shutil.rmtree(work)
    repo, canon_root, out = work / "repo", work / "canon", work / "out"
    repo.mkdir(parents=True)
    tmp = Path(tempfile.gettempdir()).resolve()
    check(f"試料が一時ディレクトリの中: {work}", tmp in work.resolve().parents)
    for rel, body in p["files"].items():
        dest = (canon_root if p.get("canon") and rel.startswith("docs/") else repo) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body, encoding="utf-8")
    if p.get("canon"):
        canon_root.mkdir(exist_ok=True)
    for link, target in (p.get("symlinks") or {}).items():
        (repo / link).symlink_to(target)
    judgments = work / "judgments.json"
    judgments.write_text(p["judgments"] if isinstance(p["judgments"], str) else json.dumps(p["judgments"], ensure_ascii=False), encoding="utf-8")
    issues = work / "issues.json"
    if p["issues"] is not None:
        issues.write_text(json.dumps(p["issues"], ensure_ascii=False), encoding="utf-8")
    for rel, body in (p.get("out_pre") or {}).items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(body, encoding="utf-8")
    spec_loop = plugins / "spec-loop"
    if p.get("spec_marker") is not None or p.get("spec_edits"):
        # spec-loop の印の形・言語の読み方だけを変えた写し（作業のディレクトリの中。共有の写しは変えない）
        spec_loop = work / "alt-spec-loop"
        shutil.copytree(plugins / "spec-loop", spec_loop)
        source = spec_loop / "scripts" / "scaffold.py"
        text = source.read_text(encoding="utf-8")
        if p.get("spec_marker") is not None:
            line = next(l for l in text.splitlines() if l.startswith("HANDOFF_MARKER = "))
            text = text.replace(line, f"HANDOFF_MARKER = {p['spec_marker']!r}")
        for old, new in p.get("spec_edits") or []:
            check(f"spec-loop の写しの直す箇所がちょうど 1 回: {old!r}", text.count(old) == 1)
            text = text.replace(old, new)
        source.write_text(text, encoding="utf-8")
    extra = [str(work / a[1:]) if a.startswith("@") else a for a in p["args"]]
    argv = [p["cmd"], "--judgments", str(judgments), "--repo", str(repo)]
    if "--spec-loop" not in extra:
        argv += ["--spec-loop", str(spec_loop)]
    if p.get("canon"):
        argv += ["--canon", str(canon_root)]
    if p["cmd"] == "report":
        argv += ["--issues", str(issues), "--out", str(out)]
    before = (snapshot(repo), snapshot(canon_root) if canon_root.exists() else "", snapshot(plugins), snapshot(out) if out.exists() else "")
    script = plugins / "dev-loop" / "skills" / "readiness" / "scripts" / "readiness.py"
    if p.get("out_ro"):
        for f in out.iterdir():
            f.chmod(0o444)
        out.chmod(0o555)
    if p.get("out_mode") is not None:
        out.chmod(p["out_mode"])
    try:
        proc = subprocess.run([sys.executable, "-I", str(script), *argv, *extra], capture_output=True, text=True, cwd=work)
    finally:
        if p.get("out_ro") or p.get("out_mode") is not None:
            out.chmod(0o755)
    after = (snapshot(repo), snapshot(canon_root) if canon_root.exists() else "", snapshot(plugins))
    text = proc.stdout + proc.stderr
    written = sorted(f.name for f in out.iterdir()) if out.is_dir() else []
    for name in ("table.md", "guide.md"):
        if (out / name).is_file() and (out / name).read_text(encoding="utf-8") != (p.get("out_pre") or {}).get(name):
            text += f"\n==== {name}\n" + (out / name).read_text(encoding="utf-8")
    untouched = after == before[:3]
    if proc.returncode in (1, 2, 5):
        untouched = untouched and (snapshot(out) if out.exists() else "") == before[3]
    elif p["cmd"] == "report":
        untouched = untouched and written == sorted({".readiness", "table.md", "guide.md"} | set(p.get("out_pre") or {}))
    return proc.returncode, text, untouched, written


def absent(word: str, text: str) -> bool:
    """`guide:` で始まる語は方向づけの文書（guide.md）だけに当てる——確認表は内部の番号を出してよい。"""
    if word.startswith("guide:"):
        return word[len("guide:"):] not in (text.split("\n==== guide.md\n", 1)[1] if "\n==== guide.md\n" in text else "")
    return word not in text


def as_expected(case: tuple, result: tuple) -> bool:
    return result[0] == case[1] and all(w in result[1] for w in case[2]) and all(absent(w, result[1]) for w in case[3]) and result[2]


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("ref と引用を足して数える", "        rows.append((number, f\"{rel}:{line}\", len(refs), len(cites), state))\n",
     "        rows.append((number, f\"{rel}:{line}\", len(refs) + len(cites), len(cites), state))\n", "完了: 開いた穴が無い（陽性対照）"),
    ("ref を数えない", "                        self.refs.setdefault(normalize(case[\"ref\"]), set()).add(path)\n", "                        pass\n", "完了: 開いた穴が無い（陽性対照）"),
    ("excluded を穴にする", "        if number in facts.excluded:\n            continue\n        files =", "        files =", "完了: 開いた穴が無い（陽性対照）"),
    ("テストの無いケースを穴にしない", "        if outcome != \"確かめた\":\n            holes[f\"case:", "        if outcome == \"落ちた\":\n            holes[f\"case:", "穴: テストが無い"),
    ("結果が無いを確かめたと読む", "        return \"結果が無い\"\n", "        return \"確かめた\"\n", "穴: 結果が無い（Red テストがどの組にも無い）"),
    ("落ちた組の結果を通ったで上書きする", "self.file_results[rel] = FAIL if FAIL in (previous, suite[\"result\"]) else PASS", "self.file_results[rel] = suite[\"result\"]", "穴: 2 つの組に入るファイルはどちらかが落ちれば落ちた"),
    ("画面を穴にしない", "            holes[f\"screen:{ident}\"]", "            0 or {}[f\"screen:{ident}\"]", "穴: 画面にテストが無い"),
    ("境目の後ろを見ない", r'"(?![A-Za-z0-9_]|-[A-Za-z0-9])"', '""', "穴: 境目に当たる語は引用でない"),
    ("境目の前を見ない", r'r"(?<![A-Za-z0-9_-])" + ', "", "穴: 境目に当たる語は引用でない"),
    ("振り分け漏れを見ない", "    for number in sorted(set(facts.unreferenced) - set(qa_judged)):\n", "    for number in []:\n", "違反: 振り分け漏れ"),
    ("振り分けの外の番号を見ない", "    for number in sorted(set(qa_judged) - set(facts.unreferenced)):\n", "    for number in []:\n", "違反: 引かれた決定を振り分ける"),
    ("決まりの外の class を通す", "        if kind not in QA_CLASSES:\n", "        if False:\n", "違反: 決まりの外の class"),
    ("理由を求めない", "        elif kind in QA_NEEDS_REASON and not one_line(item.get(\"reason\")):\n", "        elif False:\n", "違反: 理由の無い範囲の外"),
    ("振る舞いを穴にしない", "        if (qa_judged.get(number) or {}).get(\"class\") == BEHAVIOR:\n", "        if False:\n", "穴: 振る舞いに振り分けた決定"),
    ("範囲の外も穴にする", "        if (qa_judged.get(number) or {}).get(\"class\") == BEHAVIOR:\n", "        if True:\n", "完了: 開いた穴が無い（陽性対照）"),
    ("暫定反映を穴にしない", "        holes[f\"qa:{number}\"] = f\"Q&A {number}（{question}）: 暫定反映のまま", "        {}[f\"qa:{number}\"] = f\"Q&A {number}（{question}）: 暫定反映のまま", "穴: 暫定反映と確認中（共有と内部）"),
    ("内部の表の確認中を見ない", ", (scaffold.versions.INTERNAL_QA_PATH, True)):\n", ",):\n", "穴: 暫定反映と確認中（共有と内部）"),
    ("visual が無くても通す", "        problems.append(f\"{what}: 無いか、配列でも {{\\\"none\\\": \\\"<理由>\\\"}} でもない\")\n", "        pass\n", "違反: visual が無い"),
    ("none の理由を見ない", "        if not one_line(value[\"none\"]):\n", "        if False:\n", "違反: none の理由が空"),
    ("違い（そのまま）の理由を求めない", "    elif result in VISUAL_NEEDS_REASON and not one_line(item.get(\"reason\")):\n", "    elif False:\n", "違反: 理由の無い違い（そのまま）"),
    ("defined の型を見ない", "    if not isinstance(item.get(\"defined\"), bool):\n", "    if False:\n", "違反: defined が真偽でない"),
    ("違い（直す）を穴にしない", "            if item.get(\"result\") == DIFF_FIX:\n", "            if False:\n", "穴: 違い（直す）と定義に無い異常"),
    ("定義に無い異常を穴にしない", "            if item.get(\"defined\") is False:\n", "            if False:\n", "穴: 違い（直す）と定義に無い異常"),
    ("落ちた組を穴にしない", "        if suite[\"result\"] == FAIL:\n", "        if False:\n", "穴: 全部落ちた"),
    ("印の無い Issue も数える", "        if str(item.get(\"body\") or \"\").lstrip(\"\\ufeff\").startswith(prefix):\n", "        if True:\n", "穴: 開いている spec-loop の Issue だけ"),
    ("閉じた Issue も数える", "        if str(item.get(\"state\", \"OPEN\")).upper() != \"OPEN\":\n", "        if False:\n", "穴: 開いている spec-loop の Issue だけ"),
    ("開いた穴が残っても 0", "        return 3\n", "        return 0\n", "穴: テストが無い"),
    ("理由つきの穴も開いた穴に数える", "    open_holes = [k for k in holes if \"reason\" not in (marks.get(k) or {})]\n", "    open_holes = list(holes)\n", "holes: 理由つきの穴は開いた穴でない"),
    ("Issue にした穴を開いた穴に数えない", "    open_holes = [k for k in holes if \"reason\" not in (marks.get(k) or {})]\n",
     "    open_holes = [k for k in holes if not marks.get(k)]\n", "holes: Issue にした穴はチェックリストの行で出る"),
    ("チェックリストの行を出さない", "    if checklist:\n        out +=", "    if False:\n        out +=", "holes: Issue にした穴はチェックリストの行で出る"),
    ("チェックリストの題を言い換えない", "append(checklist_title(holes[k], facts.internal))", "append(holes[k])", "holes: チェックリストの題に # と依存の語を残さない"),
    ("同じ Issue の穴を 2 行で出す", "            grouped.setdefault(marks[k][\"issue\"], []).append(checklist_title(holes[k], facts.internal))\n",
     "            grouped.setdefault(marks[k][\"issue\"] * 1000 + len(grouped), []).append(checklist_title(holes[k], facts.internal))\n", "holes: 同じ Issue にした穴は 1 行"),
    ("ケースの穴を理由で残せる", "            fixed_only.add(f\"case:{number}\")\n", "", "違反: テストのないケースも理由で残せない"),
    ("テストの無いケースだけ理由で残せる", "            fixed_only.add(f\"case:{number}\")\n", "            if outcome != \"テストが無い\":\n                fixed_only.add(f\"case:{number}\")\n", "違反: テストのないケースも理由で残せない"),
    ("画面の穴を理由で残せる", "            fixed_only.add(f\"screen:{ident}\")\n", "", "違反: テストのない画面も理由で残せない"),
    ("振る舞いの穴も理由で残せない", "        elif \"reason\" in item and key in fixed_only:\n", "        elif \"reason\" in item:\n", "通る: 振る舞い・見た目・流れは理由で残せる（陽性対照）"),
    ("全角の内部の番号を揃えない", "    shadow = \"\".join(n if len(n := unicodedata.normalize(\"NFKC\", c)) == 1 else c for c in text)\n", "    shadow = text\n", "方向づけ: 内部の Q&A の番号をどの欄から来ても出さない"),
    ("自由記述の改行を畳まない", "        return redact(facts.internal, \" \".join(value.split()))\n", "        return redact(facts.internal, value.strip())\n", "方向づけ: 改行を含む質問は 1 行に畳む"),
    ("自由記述の置き換えをしない", "        return redact(facts.internal, \" \".join(value.split()))\n", "        return \" \".join(value.split())\n", "方向づけ: 内部の Q&A の番号をどの欄から来ても出さない"),
    ("置き換えの境目に - を含める", r'self.internal = re.compile(r"(?<![A-Za-z0-9_])(?:"', r'self.internal = re.compile(r"(?<![A-Za-z0-9_-])(?:"', "方向づけ: 内部の Q&A の番号をどの欄から来ても出さない"),
    ("excluded のケースも確かめた範囲に数える", "            if number in facts.excluded:\n                continue  # テストにしないと決めたケースは節 3 に載る\n", "", "方向づけ: excluded のケースは確かめた範囲に数えない"),
    ("コマンドを 1 つのバッククォートで囲む", "    fence = \"`\" * (max((len(m) for m in re.findall(r\"`+\", value)), default=0) + 1)\n", "    fence = \"`\"\n", "方向づけ: コマンドのバッククォート"),
    ("チェックリストの題の内部の番号を置き換えない", "    text = redact(internal, text)\n", "", "チェックリスト: 内部の Q&A の番号を置き換える"),
    ("正本の文書も引用を探す", "        skipped = identities(canon / scaffold.DOCS, repo / scaffold.OUT_DIR)\n", "        skipped = identities(repo / scaffold.OUT_DIR)\n", "引用: paths の . でも正本と scaffold の生成物は探さない"),
    ("scaffold の生成物も引用を探す", "        skipped = identities(canon / scaffold.DOCS, repo / scaffold.OUT_DIR)\n", "        skipped = identities(canon / scaffold.DOCS)\n", "引用: paths の . でも正本と scaffold の生成物は探さない"),
    ("scaffold の tests も探さない", "        allowed = identities(repo / scaffold.OUT_DIR / \"tests\", repo / scaffold.OUT_DIR / \"perf\")\n", "        allowed = identities(repo / scaffold.OUT_DIR / \"perf\")\n", "引用: paths の . でも scaffold の tests は探す（陽性対照）"),
    ("scaffold の perf も探さない", "        allowed = identities(repo / scaffold.OUT_DIR / \"tests\", repo / scaffold.OUT_DIR / \"perf\")\n", "        allowed = identities(repo / scaffold.OUT_DIR / \"tests\")\n", "引用: scaffold の perf は探す（陽性対照）"),
    ("外す場所を文字列で比べる", "    for chain, stop in ((file.parents, repo), (file.resolve().parents, repo.resolve())):\n", "    for chain, stop in ((), ):\n", "引用: symlink で正本を指す paths でも探さない"),
    ("解いたパスの祖先を見ない", "    for chain, stop in ((file.parents, repo), (file.resolve().parents, repo.resolve())):\n", "    for chain, stop in ((file.parents, repo),):\n", "引用: 正本のファイルへの symlink でも探さない"),
    ("symlink の後ろの .. を見ない", "            elif Path(os.path.normpath(repo / p)).resolve() != target:\n", "            elif False:\n", "違反: symlink の後ろの .."),
    ("印の形を見ない", "    if not isinstance(marker, str) or \" v\" not in marker:\n", "    if False:\n", "判定しない: spec-loop の印に版が無い"),
    ("読めない出力を包まない", "    except OSError as exc:\n        raise Refused(f\"{out}: 読めない（", "    except ValueError as exc:\n        raise Refused(f\"{out}: 読めない（", "書かない: 読めない出力のディレクトリ"),
    ("paths の symlink を解く", "\"paths\": [Path(os.path.relpath(os.path.normpath(repo / p), repo)).as_posix() for p in s[\"paths\"]]",
     "\"paths\": [(repo / p).resolve().relative_to(repo.resolve()).as_posix() for p in s[\"paths\"]]", "引用: symlink の scaffold でも ref が当たる"),
    ("paths の NUL を見ない", "            if \"\\x00\" in p:\n", "            if False:\n", "違反: paths に NUL"),
    ("書けなくてもトレースバック", "    except OSError as exc:\n        raise Refused(f\"{out}: 書けない（", "    except ZeroDivisionError as exc:\n        raise Refused(f\"{out}: 書けない（", "書かない: 書けない出力のディレクトリ"),
    ("今の穴に無い鍵を通す", "        if key not in holes:\n", "        if False:\n", "違反: 今の穴に無い holes の鍵"),
    ("holes の値の形を見ない", "        elif not isinstance(item, dict) or len(item) != 1 or not (\n", "        elif False and (\n", "違反: holes の値が両方"),
    ("holes の issue に真偽を許す", " and not isinstance(item[\"issue\"], bool)", "", "違反: holes の issue が真偽"),
    ("focus の空を許す", "    if not isinstance(focus, list) or not focus:\n", "    if not isinstance(focus, list):\n", "違反: focus が空"),
    ("決まりの外の最上位のキーを通す", "    if unknown:\n", "    if False:\n", "違反: 決まりの外の最上位のキー"),
    ("下書きと書かない", "        out += [f\"状態: 下書き", "        out += [f\"状態: 実装の完了", "穴: テストが無い"),
    ("範囲の外の段階を書かない", "    out += [OUT_OF_STAGE, \"\", \"## 1.", "    out += [\"\", \"## 1.", "完了: 開いた穴が無い（陽性対照）"),
    ("既知の制約の節を書かない", "    out += [\"\", \"## 3. 既知の制約\", \"\"]\n", "", "完了: 開いた穴が無い（陽性対照）"),
    ("excluded の理由を置き換えない", "{t(reason) if reason else '理由なし'}", "{reason or '理由なし'}", "方向づけ: 内部の Q&A の番号をどの欄から来ても出さない"),
    ("文書全体を置き換える", "    return \"\\n\".join(out) + \"\\n\"\n\n\ndef in_suite", "    return t(\"\\n\".join(out)) + \"\\n\"\n\n\ndef in_suite", "方向づけ: D- の形の仕様のケースの番号は置き換えない"),
    ("paths を repo からの相対に揃えない", "\"paths\": [Path(os.path.relpath(os.path.normpath(repo / p), repo)).as_posix() for p in s[\"paths\"]]", "\"paths\": s[\"paths\"]", "方向づけ: ./ つきの paths でも確かめた範囲に数える"),
    ("中間表現の cases の形を見ない", "isinstance(f, dict) and not isinstance(f.get(\"cases\") or [], list) for f in features)", "False for f in features)", "判定しない: 中間表現の cases が配列でない"),
    ("中間表現の excluded の形を見ない", " or not isinstance(excluded, list) or any(", " or any(", "判定しない: 中間表現の excluded が配列でない"),
    ("印の版まで比べる", "    return marker[:marker.rindex(\" v\") + 2]\n", "    return marker\n", "穴: 前の版の印の spec-loop の Issue も数える"),
    ("暫定の判別を読み込まない", "                if qa.is_provisional(row):", "                if row.get(\"状態\") == \"暫定\":", "穴: 暫定反映と確認中（共有と内部）"),
    ("内部の番号の印つきの形を見ない", "qa.INTERNAL_NUMBER.pattern", "r\"D-[0-9]{3,}\"", "方向づけ: 内部の Q&A の番号をどの欄から来ても出さない"),
    ("落ちた組を理由で残せる", "            fixed_only.add(f\"suite:{suite['name']}\")\n", "", "違反: 落ちた組を理由で残す"),
    ("暫定反映を理由で残せる", "        fixed_only.add(f\"qa:{number}\")\n    for number, question in facts.open_rows:", "    for number, question in facts.open_rows:", "違反: 暫定反映・確認中・開いている Issue を理由で残す"),
    ("開いている Issue を理由で残せる", "        fixed_only.add(f\"issue:#{issue['number']}\")\n", "", "違反: 暫定反映・確認中・開いている Issue を理由で残す"),
    ("理由で残せない穴を見ない", "        elif \"reason\" in item and key in fixed_only:\n", "        elif False:\n", "違反: 落ちた組を理由で残す"),
    (". で始まる組の下を探さない", "for part in p.relative_to(target).parts))", "for part in p.relative_to(repo).parts))", "通る: . で始まる場所の組の下は探す"),
    ("印の無いディレクトリに書く", "    if out.is_dir() and any(out.iterdir()) and not (out / MARKER).is_file():\n", "    if False:\n", "書かない: 印の無い空でないディレクトリ"),
    ("印を書かない", "    (out / MARKER).write_text(", "    (out / 'marker').write_text(", "完了: 開いた穴が無い（陽性対照）"),
    ("違反でも書く", "        holes, marks = check_judgments(data, facts, suites, issues)\n",
     "        try:\n            holes, marks = check_judgments(data, facts, suites, issues)\n        except Violation:\n            write_out(args.out, 'x', 'x')\n            raise\n", "違反: 振り分け漏れ"),
    ("suites が無ければ 0 で抜ける", "        raise Unjudged(\"判断のファイルに suites", "        sys.exit(0)\n        raise Unjudged(\"判断のファイルに suites", "判定しない: suites が無い"),
    ("--issues が無ければ空とみなす", "    data = read_json(path, \"Issue の一覧", "    data = [] if not path.is_file() else read_json(path, \"Issue の一覧", "判定しない: --issues が無い"),
    ("無いパスの組を通す", "            elif not target.exists():\n", "            elif False:\n", "判定しない: 無いパスの組"),
    ("spec-loop に __pycache__ を書く", "    sys.dont_write_bytecode = True  # spec-loop のディレクトリに __pycache__ を書かない\n", "", "完了: 開いた穴が無い（陽性対照）"),
    ("正本に書く（読むだけの陽性対照）", "        rendered = merged(scaffold, canon, repo)\n", "        rendered = merged(scaffold, canon, repo)\n        (canon / 'written.out').write_text('x')\n", "完了: 開いた穴が無い（陽性対照）"),
    ("scan が振る舞いの候補を全部穴に出す", "    holes, _ = holes_of(facts, [], {}, None, None, None)\n",
     "    holes, _ = holes_of(facts, [], {n: {\"class\": BEHAVIOR} for n in facts.unreferenced}, None, None, None)\n", "scan: 振り分ける決定と穴の候補を出す"),
    ("言語の生成器で Red テストの名前を引かない", "        path = f\"{scaffold.OUT_DIR}/tests/{generator.test_file(feature)}\"\n",
     "        path = f\"{scaffold.OUT_DIR}/tests/{scaffold.test_file(feature)}\"\n", "TypeScript: 本物の scaffold の Red テストで ref を数える"),
    ("基盤要件の言語を読まない", "            language = scaffold.decided_language(rendered)\n", "            language = None\n", "TypeScript: 本物の scaffold の Red テストで ref を数える"),
    ("Python のほかの言語もファイルの有無を見ない", "                if generator is not scaffold.PYTHON and not (repo / path).is_file():\n", "                if False:\n",
     "TypeScript: Red テストを外すと ref が 0（陽性対照）"),
    ("Python もファイルの有無を見る", "                if generator is not scaffold.PYTHON and not (repo / path).is_file():\n", "                if not (repo / path).is_file():\n",
     "Python: Red テストのファイルが無くても ref を数える（前のまま）"),
    ("Red テストの有無を正本の根で見る", "                if generator is not scaffold.PYTHON and not (repo / path).is_file():\n",
     "                if generator is not scaffold.PYTHON and not (canon / path).is_file():\n", "TypeScript: 正本を別に渡しても（--canon）Red テストは製品のリポジトリで見る"),
    ("Red テストを spec-loop の置き場所で引かない", "        path = f\"{scaffold.OUT_DIR}/tests/{generator.test_file(feature)}\"\n",
     "        path = f\"scaffold/tests/{generator.test_file(feature)}\"\n", "TypeScript: spec-loop の置き場所が docs/_spec-loop でも ref を数える"),
    ("生成器の無い言語を Python で数える", " else scaffold.generator_for(language)\n", " else (scaffold.generator_for(language) or scaffold.PYTHON)\n",
     "生成器の無い言語: 置かれたファイルがあっても ref を数えない"),
    ("古い spec-loop の言語の読み方を確かめない", ",\n                                      \"decided_language\", \"generator_for\", \"PYTHON\")),", ")),",
     "判定しない: 言語の読み方を持たない spec-loop"),
    ("生成器の test_file を確かめない", "    if not callable(getattr(module.PYTHON, \"test_file\", None)):\n", "    if False:\n", "判定しない: 生成器の test_file を持たない spec-loop"),
    ("画面: 印を読まない", "            self.marked = screen_marked(scaffold, features)\n", "", "画面: Red テストが緑でも、画面のテストが無ければ穴"),
    ("画面: 決定表の行の印を読まない", "for i, t in enumerate(tables if isinstance(tables, list) else [])", "for i, t in enumerate([])", "画面: 決定表の行と、表に無い番号"),
    ("画面: 表に無い番号を落とす", "        if facts.screen_pending(number):\n            where", "        if number in facts.cases and facts.screen_pending(number):\n            where", "画面: 決定表の行と、表に無い番号"),
    ("画面: 番号の飾りを外さない", "numbers.setdefault(scaffold.bare_number(item[\"ref\"]), set())", "numbers.setdefault(item[\"ref\"], set())", "画面: 飾りつき・全角の ref も同じ番号"),
    ("画面: 組の screen を見ない", "                    if suite.get(\"screen\") and searched(", "                    if searched(", "画面: screen の無い組の引用では消えない"),
    ("画面: screen の鍵があるだけで数える", "                    if suite.get(\"screen\") and searched(", "                    if \"screen\" in suite and searched(", "画面: screen が false の組の引用では消えない"),
    ("画面: Red テストも画面のテストと読む", "suite.get(\"screen\") and searched(file, repo, generated, set())", "suite.get(\"screen\")", "画面: screen の組の下でも Red テストは画面のテストでない"),
    ("画面: 落ちた画面のテストを確かめたと読む", "        if outcome == \"落ちた\":\n            return SCREEN_FAILED\n", "        if outcome == \"落ちた\":\n            return \"確かめた\"\n", "画面: 落ちた組では消えない"),
    ("画面: 範囲も数える", "            found = \"range\"\n", "            return \"one\"\n", "画面: 範囲は数えない 'F1-1〜F1-76'"),
    ("画面: 範囲がある番号は 1 件ずつの引用も捨てる", "            found = \"range\"\n        else:\n            return \"one\"\n", "            return \"range\"\n        else:\n            found = \"one\"\n", "画面: 範囲でない 'F1-1〜F1-76 と F1-1'"),
    ("画面: ダッシュと件数を範囲と読む", "{WRAP}{dash}{WRAP}{peer}(?![A-Za-z0-9_])|", "{WRAP}{dash}{WRAP}[A-Za-z0-9]|", "画面: 範囲でない 'F1-1 - 2 件返す'"),
    ("画面: ダッシュの範囲を見ない", "{WRAP}{dash}{WRAP}{peer}(?![A-Za-z0-9_])|", "", "画面: 範囲は数えない 'F1-1 - F1-4'"),
    ("画面: 前のダッシュの範囲を見ない", "|(?<![A-Za-z0-9_-]){peer}{WRAP}{dash}{WRAP}\\Z\"", "\"", "画面: 範囲は数えない 'F1-0 – F1-1'"),
    ("画面: 空白の無い短い範囲を見ない", "|(?:–|\\.\\.)[0-9]\"", "\"", "画面: 範囲は数えない 'F1-1..76'"),
    ("画面: 挟んだ引用符を見ない", "WRAP = rf\"[ \\t`*\\\"'<>{BRACKETS}]*\"", "WRAP = r\"[ \\t]*\"", "画面: 範囲は数えない '`F1-1` 〜 `F1-76`'"),
    ("画面: 強調の印を挟んだ範囲を見ない", "WRAP = rf\"[ \\t`*", "WRAP = rf\"[ \\t`", "画面: 範囲は数えない '**F1-1** 〜 **F1-4**'"),
    ("画面: 向きのある引用符を見ない", "(\"Ps\", \"Pe\", \"Pi\", \"Pf\")", "(\"Ps\", \"Pe\")", "画面: 範囲は数えない '«F1-1»〜«F1-76»'"),
    ("画面: 範囲の後ろの端を見ない", " or before.search(plain(text[start:m.start()], written)):", ":", "画面: 範囲は数えない 'F1-0~F1-1'"),
    ("画面: 行をまたいで範囲と読む", "        start, stop = text.rfind(\"\\n\", 0, m.start()) + 1, text.find(\"\\n\", m.end())\n", "        start, stop, text = 0, -1, text.replace(\"\\n\", \" \")\n", "画面: 範囲でない '# F1-0\\n〜F1-1'"),
    ("画面: 別の番号の一部を数える", "        if re.compile(rf\"[./:]{SIGN}?[0-9]\").match(text, m.end()) or", "        if", "画面: 番号の形 R-F10 'R-F10.1 x'"),
    ("画面: 印の無いケースも範囲を数えない", "sorted(rel for rel, text in texts.items() if text and pattern.search(text))", "sorted(rel for rel, text in texts.items() if citation(text, ident, set()) == \"one\")", "画面: 印の無いケースは範囲の端も今までどおり数える"),
    ("画面: 記号に印を付けない", "        out.append(SIGN + c if c in \"：／\" or numeral and not previous else c)\n", "        out.append(c)\n", "画面: 番号の形 F1-11 'F1-1① 在庫なし'"),
    ("画面: 全角の区切りに印を付けない", "c in \"：／\" or numeral and not previous", "numeral and not previous", "画面: 番号の形 正常系 \"test('正常系：2 件返す')\""),
    ("画面: 数字の記号に印を付けない", "c in \"：／\" or numeral and not previous", "c in \"：／\"", "画面: 番号の形 1 \"test('「①」 手順')\""),
    ("画面: 続いた記号の間でも切る", "numeral and not previous", "numeral", "画面: 番号の形 F1-11 'F1-①① 左端'"),
    ("画面: 全角のピリオドにも印を付ける", "SIGN + c if c in \"：／\"", "SIGN + c if c in \"：／．\"", "画面: 番号の形 R-F10 'R-F10．1 境界'"),
    ("画面: ref の綴りを最初の 1 つだけ見る", ".setdefault(scaffold.bare_number(item[\"ref\"]), set()).add(scaffold.bare_number(screen_text(item[\"ref\"])))", ".setdefault(scaffold.bare_number(item[\"ref\"]), {scaffold.bare_number(screen_text(item[\"ref\"]))})", "画面: 同じ番号の 2 つの綴り 1と① '「①」 手順'"),
    ("画面: 英数字で終わらない番号の後ろの記号も続きと読まない", "else f\"(?!{SIGN}[0-9])\"", "else \"\"", "画面: 番号の形 正常系 '正常系①'"),
    ("画面: 番号の後ろの記号をいつも続きと読む", "    end = \"\" if re.match(r\"[A-Za-z0-9]\", ident[-1]) else f", "    end = f", "画面: 範囲でない 'F1-1① 在庫なし'"),
    ("画面: ハイフンの後ろの記号を見ない", "|-{SIGN}?[A-Za-z0-9])", "|-[A-Za-z0-9])", "画面: 番号の形 F1-1 'F1-1-① 左端'"),
    ("画面: ピリオドの後ろの記号を見ない", "[./:]{SIGN}?[0-9]", "[./:][0-9]", "画面: 番号の形 F1-1 'F1-1.① 左端'"),
    ("画面: 番号の中の全角の区切りを別の字と読む", "if c in \":/\" else after_word or", "if False else after_word or", "画面: 番号の形 IPv4/IPv6 \"test('IPv4／IPv6 の画面')\""),
    ("画面: 英数字と数字の間の全角の区切りも半角と読む", "after_word and re.match(r\"[0-9]\", ident[i + 1:]) if c", "False if c", "画面: 番号の形 R-F10:2 'R-F10：2 件返す'"),
    ("画面: 英数字のすぐ後ろの記号も数字と読む", "else after_word or ident.isdigit()", "else ident.isdigit()", "画面: 番号の形 F1-11 'F1-1① 在庫なし'"),
    ("画面: 数字だけの番号も記号と同じに読む", "after_word or ident.isdigit()", "after_word", "画面: 番号の形 1 \"test('「①」 手順')\""),
    ("画面: 番号の中の数字の記号を別の字と読む", "after_word or ident.isdigit()", "True", "画面: 範囲でない 'F1-① 在庫なし'"),
    ("画面: ref の記号の綴りを見ない", "if i in written or not ambiguous", "if not ambiguous", "画面: 書いたままの綴りの番号 ① '「①」 在庫なし'"),
    ("画面: ハイフンの後ろの記号から始まる番号を数える", "(?<![_-]{SIGN})", "", "画面: 番号の形 1a '在庫-①a 左端'"),
    ("画面: 範囲の後ろの相手の印を外さない", "after.match(plain(rest, written))", "after.match(rest)", "画面: 番号の形 F1-1 'F1-1〜④'"),
    ("画面: 範囲の前の相手の印を外さない", "before.search(plain(text[start:m.start()], written))", "before.search(text[start:m.start()])", "画面: 番号の形 F1-4 'F1-① - F1-④'"),
    ("画面: 範囲の相手の記号の前で切らない", "text if any(re.search(after_word, s) for s in written) else re.sub(after_word, \" \", text)", "text", "画面: 番号の形 F1-4 'F1-1① - F1-4 の画面'"),
    ("画面: 範囲を見るとき引用の綴りを見ない", "spellings | {m.group()}", "spellings", "画面: 番号の形 IPv4/IPv6 'IPv4／IPv6 - IPv4／IPv8 の画面'"),
    ("画面: 範囲を見るとき ref の綴りを見ない", "spellings | {m.group()}", "{m.group()}", "画面: 書いたままの綴りの範囲 IPv4／IPv6 'IPv4/IPv6 - IPv4／IPv8'"),
    ("画面: 番号の中の記号でも範囲の相手を切る", "text if any(re.search(after_word, s) for s in written) else re.sub(after_word, \" \", text)", "re.sub(after_word, \" \", text)", "画面: 書いたままの綴りの範囲 TC① 'TC① - TC③ の画面'"),
    ("画面: 元の中身の NUL を印と読む", "raw.replace(SIGN, \"\\1\")", "raw", "画面: 番号の形 画面A:甲 '画面A\\x00:甲'"),
    ("画面: 続けたダッシュを見ない", "[{DASHES}]+|", "[{DASHES}]|", "画面: 範囲は数えない 'F1-1 -- F1-4'"),
    ("画面: 別の接頭辞の番号を見ない", "(?:[A-Za-z_-]*[0-9]|{peer}{letter})", "(?:[0-9]|{peer}{letter})", "画面: 範囲は数えない 'F1-1〜R10'"),
    ("画面: 裸の小数を数える", "[0-9][0-9./:-]*|[A-Za-z]+", "[0-9]+|[A-Za-z]+", "画面: 番号の形 1.5 'expect(price).toBe(1.5)'"),
    ("画面: 隅付き括弧を見ない", "<>{BRACKETS}]*\"", "<>「」『』()]*\"", "画面: 範囲は数えない '【F1-1】〜【F1-76】'"),
    ("画面: ダッシュの種類を減らす", "DASHES = \"−\" + \"\".join(re.escape(c) for c in PUNCTUATION if unicodedata.category(c) == \"Pd\" and c not in WAVES)", "DASHES = r\"\\-–—\"", "画面: 範囲は数えない 'F1-1 ― F1-4'"),
    ("画面: 波線の種類を減らす", "WAVES = \"〜~〰∼\"", "WAVES = \"〜~〰\"", "画面: 範囲は数えない 'F1-1∼F1-4'"),
    ("画面: 相手の番号の前の境目を見ない", "\\Z|(?<![A-Za-z0-9_-]){peer}{WRAP}{dash}", "\\Z|{peer}{WRAP}{dash}", "画面: 範囲でない 'XF1-0 - F1-1'"),
    ("画面: 相手の番号の後ろの境目を見ない", "{peer}(?![A-Za-z0-9_])|(?:–", "{peer}|(?:–", "画面: 範囲でない 'F1-1 - F1-4_x'"),
    ("画面: 英字で終わる後ろの端を見ない", "(?:[0-9]|{peer}){WRAP}{wave}", "(?:[0-9]){WRAP}{wave}", "画面: 番号の形 F1-5f 'F1-5a〜F1-5f'"),
    ("画面: 英字だけの短い端を見ない", "{peer}{letter})", "{peer})", "画面: 番号の形 F1-5a 'F1-5a〜f'"),
    ("画面: 数字で始まる番号の前を見ない", " or ident[:1].isdigit() and re.search(r\"[A-Za-z0-9][./:]\\Z\", text[max(0, m.start() - 2):m.start()]):", ":", "画面: 番号の形 1a 'v1.1a'"),
    ("画面: 裸の数字を数える", "        if BARE.fullmatch(ident) and text[", "        if False and text[", "画面: 番号の形 3 'expect(rows).toHaveCount(3)'"),
    ("画面: 数字だけの番号の相手を裸でも範囲と読む", "        peer = r\"[「【][A-Za-z0-9./:-]+[」】]\"\n", "        peer = r\"[A-Za-z0-9]+\"\n", "画面: 番号の形 3 '「3」 - 2 件'"),
    ("画面: 確認表で確かめたとだけ出す", "            state += f\"。画面はまだ（{facts.screen_outcome(number)}）\"\n", "            pass\n", "画面: Red テストが緑でも、画面のテストが無ければ穴"),
    ("画面: 確かめた範囲に載せる", "            if facts.screen_pending(number):\n                continue  # 画面でまだ", "            if False:\n                continue  # 画面でまだ", "画面: Red テストが緑でも、画面のテストが無ければ穴"),
    ("画面: 印が無くても節を出す", "    if facts.marked:\n        names", "    if True:\n        names", "画面: 印の無い正本なら、印を読めない古い spec-loop でも今までどおり"),
    ("画面: 印の形の誤りを飛ばす", "    if problems:\n        raise Unjudged(f\"{scaffold.IR_PATH}: 画面でも", "    if False:\n        raise Unjudged(f\"{scaffold.IR_PATH}: 画面でも", "画面: 印の形の誤り 知らない値"),
    ("画面: ref の型を見ない", "        if not found and not (isinstance(item[\"ref\"], str) and scaffold.bare_number(item[\"ref\"])):\n", "        if False:\n", "画面: 印の形の誤り ref が空"),
    ("画面: 印の無い正本でも古い spec-loop を拒む", "    if not items:\n        return {}\n", "", "画面: 印の無い正本なら、印を読めない古い spec-loop でも今までどおり"),
    ("画面: 古い spec-loop を確かめない", "        if not hasattr(scaffold, name):\n            raise Unjudged(f\"中間表現に", "        if False:\n            raise Unjudged(f\"中間表現に", "画面: 印を読めない古い spec-loop に印"),
    ("画面: screen の型を見ない", "        if facts.marked:\n            check_screen(suites)\n", "", "画面: screen が真偽でない"),
    ("画面: 印の無い正本でも screen の型を見る", "        if facts.marked:\n            check_screen(suites)\n", "        check_screen(suites)\n", "画面: 印の無い正本では screen を読まない 'yes'"),
    ("画面: 理由で残せる", "key.startswith(\"case-screen:\")", "False", "画面: 理由で残せない"),
    ("--canon を見ない", "    canon = (args.canon or args.repo).resolve()\n", "    canon = args.repo.resolve()\n", "正本を別に渡す（--canon）"),
]


def promised_lines(source: str) -> int:
    body = source.split("**守ること**:", 1)[1].split("**守らないもの**:", 1)[0]
    return sum(1 for line in body.splitlines() if line.startswith("- "))


def parent_issue_accepts(text: str) -> list[dict]:
    """書いたチェックリストの行を、本物の cruise の parent-issue.py の parse に通す。"""
    spec = importlib.util.spec_from_file_location("parent_issue", PARENT_ISSUE)
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    if "==== table.md\n" in text:
        text = text.split("==== table.md\n", 1)[1].split("\n==== guide.md\n", 1)[0]
    lines = [ln for ln in text.splitlines() if ln.startswith("- [ ] #")]
    items, skipped, _, _ = mod.parse("\n".join(lines) + "\n", {})
    check("parent-issue.py が読み飛ばさない", not skipped, repr(skipped))
    return items


MUTANT_JOBS_MAX = max(1, min(4, os.cpu_count() or 1))  # 変異を同時に観測するプロセスの数の上限（test-ledger.py と同じ）
MUTANT_JOBS = MUTANT_JOBS_MAX
pool_sizes: list[int] = []


class _MutantPool(concurrent.futures.ProcessPoolExecutor):
    """変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（`--pool-size` が出す）。
    試料の組み立てが共有の状態を持っても混ざらないように、スレッドにしない。"""

    def __init__(self, max_workers, **kwargs):
        pool_sizes.append(max_workers)
        super().__init__(max_workers, **kwargs)


def _observe(job: tuple[str, str, str, str]) -> tuple[bool, bool, str]:
    """作業者で変異を 1 つ当てる。(変異の前は期待どおりか, 変異を殺したか, 変異の出力)。"""
    plugins, work, body, killer = Path(job[0]), Path(job[1]), job[2], job[3]
    mutated = work / "mutated"
    shutil.copytree(plugins, mutated)
    (mutated / "dev-loop" / "skills" / "readiness" / "scripts" / "readiness.py").write_text(body, encoding="utf-8")
    case = CASES[killer]
    original = run_one(plugins, work / "orig", case[0])
    result = run_one(mutated, work / "mut", case[0])
    shutil.rmtree(work)
    return as_expected(case, original), not as_expected(case, result), f"{result[0]} {result[1][-300:]!r}"


def observe_mutants(jobs: list[tuple[str, str, str, str]]) -> list[tuple[bool, bool, str]]:
    with _MutantPool(max_workers=MUTANT_JOBS, mp_context=multiprocessing.get_context("spawn")) as pool:
        return list(pool.map(_observe, jobs))


def check_pool_size() -> None:
    """自分を `--jobs N --pool-size` で起こし、プールに渡した作業者の数が `min(N, 上限)` かを見る
    （受けた `--jobs` を使わなくても、遅く・速くなるだけで緑のままなので。`test-ledger.py` の #762 と同じ形）。"""
    for asked in (1, 99):
        want = min(asked, MUTANT_JOBS_MAX)
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", str(asked), "--pool-size"],
                              capture_output=True, text=True, timeout=120)
        got = proc.stdout.strip()
        check(f"--jobs {asked} で変異のプールに渡す作業者は {want}（出力: {got or '空'}・終了コード {proc.returncode}）",
              proc.returncode == 0 and got == str(want))


def main() -> int:
    global MUTANT_JOBS
    parser = argparse.ArgumentParser(description="readiness.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=MUTANT_JOBS_MAX,
                        help=f"変異を同時に当てるプロセスの数（既定と上限: {MUTANT_JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true", help="変異のプールに渡す作業者の数を出して終わる（試料の中で使う）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    MUTANT_JOBS = min(opts.jobs, MUTANT_JOBS_MAX)
    if opts.pool_size:
        observe_mutants([])  # 変異を当てる経路そのものでプールを作る——変異が 0 件なので作業者は起きない
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    source = TARGET.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="readiness-test-") as tmp:
        root = Path(tmp)
        plugins = root / "plugins"
        shutil.copytree(SKILL, plugins / "dev-loop" / "skills" / "readiness", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SPEC_LOOP / "scripts", plugins / "spec-loop" / "scripts", ignore=shutil.ignore_patterns("__pycache__", "test_*"))
        print("試料")
        for i, (name, case) in enumerate(CASES.items()):
            result = run_one(plugins, root / f"c{i}", case[0])
            check(f"試料: {name}", as_expected(case, result), f"期待 {case[1]}・{case[2]!r}・{case[3]!r} / 実際 {result[0]}・読むだけ={result[2]}・{result[1][-1500:]!r}")
        print(f"  {len(CASES)} 件 OK")

        print("cruise の parent-issue.py との突き合わせ")
        for name in ("holes: Issue にした穴はチェックリストの行で出る", "holes: 同じ Issue にした穴は 1 行", "holes: チェックリストの題に # と依存の語を残さない"):
            result = run_one(plugins, root / "pi", CASES[name][0])
            items = parent_issue_accepts(result[1])
            want = 2 if name == "holes: 同じ Issue にした穴は 1 行" else 1
            check(f"チェックリストの行を Issue ごとに 1 件読む: {name}", len(items) == want and all(i["deps"] == [] for i in items), repr(items))
        raw = "- [ ] #88 Issue #5（#12 に依存する 機能）: 開いている spec-loop の Issue\n"
        try:
            parent_issue_accepts(raw)
            refused = False
        except Exception:
            refused = True
        check("言い換えない題は parent-issue.py が拒む（陽性対照）", refused)
        print("  OK")

        print("変異テスト")
        promised = promised_lines(source)
        check("変異の数が「守ること」の行の数以上", len(MUTATIONS) >= promised, f"変異 {len(MUTATIONS)}・守ること {promised}")
        check_pool_size()
        jobs = [(str(plugins), str(root / "equivalent"), source + "\n# 等価な変異\n", MUTATIONS[0][3])]
        for i, (name, before, after, killer) in enumerate(MUTATIONS):
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            jobs.append((str(plugins), str(root / f"m{i}"), source.replace(before, after), killer))
        same, *results = observe_mutants(jobs)
        check("陽性対照: 等価な変異（コメントだけ）は素通りと判定される", same[0] and not same[1], same[2])
        for (name, _, _, killer), (untouched, killed, detail) in zip(MUTATIONS, results, strict=True):
            check(f"変異の前は期待どおり: {name}", untouched)
            check(f"変異を殺す（期待から外れる）: {name} ← {killer}", killed, detail)
        print(f"  変異 {len(MUTATIONS)} 件 OK（守ること {promised} 行）")
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print(f"NG: {e}")
        sys.exit(1)
