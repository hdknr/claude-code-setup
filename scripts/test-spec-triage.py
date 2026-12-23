#!/usr/bin/env python3
"""spec-triage.py と `scaffold.py --since --issues`（#2088。版の中の差分を Issue の状態で振り分ける）の回帰テスト（変異テストを含む）。

本体は `plugins/spec-loop/scripts/spec-triage.py`（と、それを呼ぶ `scaffold.py` の旗）。一時ディレクトリに本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）を作り、
`gh issue list`・`gh pr list` の出力を真似た JSON を渡して `python3 -I` で本体を走らせる（`gh` は呼ばない）。試料の正本は `test-spec-since.py` の足場を読み込む。守ること（`spec-triage.py` の docstring の行ごと）:

1. まだ着手していない Issue は `rebuild`、周の途中（台帳・開いた PR）は `change-after-cycle`、マージ済み（閉じた Issue・マージした PR・`Refs`・台帳）は `change`、Issue が無ければ `register`。
2. 周の途中を先に読む（マージ済みの PR と開いた PR が両方あれば周の途中）。複数の Issue があれば番号の最も大きいもので決める。
3. 確認の Issue・`NOT_PLANNED` で閉じた Issue は数えない。機能の印は手で起こした Issue・草案・scaffold の本文のどれでも読む。
4. 撤去された機能は、着手前なら `withdraw`・周の途中なら `change-after-cycle`・マージ済みなら `change`（機能の撤去の受入基準つき）・Issue が無ければ `none`。基準コミットが既に `--to` なら `none`。
5. 回答だけが変わった機能（ケースの差が無い）も振り分ける（理由に No）。機能単位で突き合わせられないものは振り分けずに 3。
6. 変更の Issue の案は機能の印と手で起こした印（`--to` の SHA）を持つ。作業ツリーを `--to` にすると印を付けない。
7. 入力の形の違い・git の誤りは 2。読むだけ。`scaffold.py` の旗の組み合わせ（`--issues` は `--since` と、`--prs`・`--ledger` は `--issues` と）。

**変異**: 本体の判定を 1 箇所ずつ壊した写しで、名指しした試料が赤になる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。
**このテストは実環境を触らない。** 試料は一時ディレクトリに書く。
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "spec-loop" / "scripts"
TARGET = "spec-triage.py"
sys.dont_write_bytecode = True
FAKE = importlib.util.spec_from_file_location("test_spec_since", ROOT / "scripts" / "test-spec-since.py")
ts = importlib.util.module_from_spec(FAKE)
FAKE.loader.exec_module(ts)
ts.TARGET = TARGET
FAILS: list[str] = []
expect = ts.expect


def body(fid: str, base: str | None = None, extra: str = "") -> str:
    hand = f"<!-- spec-loop-hand: {base} -->\n" if base else ""
    return f"<!-- spec-loop-feature: {fid} -->\n{hand}手で起こした本文\n{extra}"


def scaffold_body(fid: str, base: str) -> str:
    return f"<!-- spec-loop-handoff: v3 -->\n<!-- spec-loop-feature: {fid} -->\n# {fid}\n\n## 仕様\n\n- 基準コミット: `{base}`\n\n## 受入基準\n"


def issue(number: int, text: str, state: str = "OPEN", reason: str | None = None, title: str | None = None) -> dict:
    out = {"number": number, "title": title or f"Issue {number}", "state": state, "body": text}
    if reason:
        out["stateReason"] = reason
    return out


def pr(number: int, text: str = "", state: str = "OPEN", closing: tuple[int, ...] = ()) -> dict:
    return {"number": number, "title": f"PR {number}", "state": state, "body": text, "closingIssuesReferences": [{"number": n} for n in closing],
            **({"mergedAt": "2026-12-01T00:00:00Z"} if state == "MERGED" else {})}


def plan_of(data: dict) -> dict[str, dict]:
    return {p["feature"]: p for p in data.get("plan", [])}


def scenarios(scripts: Path, only: set[str] | None = None) -> dict[str, bool]:
    out = ts.Out()
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)

        def fresh(name: str) -> ts.Repo:
            d = t / name
            d.mkdir()
            return ts.Repo(d, scripts)

        def put(r: ts.Repo, name: str, data) -> str:
            path = r.root.parent / name
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return str(path)

        def block_states() -> None:
            r = fresh("states")
            feats = [("F-001", "着手前"), ("F-002", "周の途中"), ("F-003", "マージ済み"), ("F-004", "Issue 無し"), ("F-008", "台帳の周の途中"),
                     ("F-012", "開いた PR とマージした PR"), ("F-013", "Refs でマージ"), ("F-014", "古い Issue と新しい Issue"), ("F-015", "確認の Issue だけ"),
                     ("F-016", "計画外で閉じた"), ("F-017", "closing だけで指す"), ("F-018", "台帳が merged_unverified"),
                     ("F-019", "重複で閉じた"), ("F-020", "台帳が gate"), ("F-021", "Closes の開いた PR"), ("F-022", "scaffold 本文が --to"), ("F-023", "台帳が dropped"),
                     ("F-024", "新しい順の一覧"), ("F-025", "手で起こした変更の案"), ("F-026", "閉じた PR"), ("F-027", "Resolves の開いた PR"), ("F-028", "gh の形の OPEN")]
            r.write(ts.SPEC, ts.table(*[(f"F{int(fid[2:])}-1", "a") for fid, _ in feats]))
            r.write(ts.IR, ts.ir(*[ts.feature(fid, title, [f"F{int(fid[2:])}-1"]) for fid, title in feats]))
            base = r.commit("基準")
            r.write(ts.SPEC, ts.table(*[(f"F{int(fid[2:])}-1", "b") for fid, _ in feats]))
            to = r.commit("収束")
            issues = [
                issue(11, body("F-001", base)),
                issue(12, body("F-002", base)),
                issue(13, body("F-003", base), state="CLOSED", reason="COMPLETED"),
                issue(18, body("F-008", base)),
                issue(21, body("F-012", base)),
                issue(22, body("F-013", base)),
                issue(30, body("F-014", base), state="CLOSED", reason="COMPLETED"),
                issue(31, body("F-014", base)),
                issue(40, "<!-- cruise-decision: #9 -->\n" + body("F-015", base), title="要確認: x"),
                issue(41, body("F-016", base), state="CLOSED", reason="NOT_PLANNED"),
                issue(42, body("F-017", base)),
                issue(43, body("F-018", base)),
                issue(44, body("F-019", base), state="CLOSED", reason="DUPLICATE"),
                issue(45, body("F-020", base)),
                issue(46, body("F-021", base)),
                issue(47, scaffold_body("F-022", to)),
                issue(48, body("F-023", base)),
                issue(60, body("F-024", base)),
                issue(50, body("F-024", base), state="CLOSED", reason="COMPLETED"),
                issue(51, body("F-025", base)),
                issue(52, body("F-026", base)),
                issue(53, body("F-027", base)),
                {**issue(54, body("F-028", base)), "stateReason": ""},
            ]
            issues.sort(key=lambda i: -i["number"])  # gh は新しい順に返す
            prs = [pr(100, "Fixes #12"), pr(101, "Fixes #21", state="MERGED"), pr(102, "Fixes #21"), pr(103, "Refs #22", state="MERGED"), pr(104, "", closing=(42,)), pr(105, "Closes #46"), pr(106, "Fixes #52", state="CLOSED"), pr(107, "Resolves #53")]
            ledger = {"issues": [{"number": 18, "state": "impl"}, {"number": 43, "state": "merged_unverified"}, {"number": 45, "state": "gate"}, {"number": 48, "state": "dropped"}]}
            args = ("--since", base, "--to", to, "--issues", put(r, "i.json", issues), "--prs", put(r, "p.json", prs), "--ledger", put(r, "l.json", ledger))
            code, data = r.data(*args)
            plan = plan_of(data)

            def act(fid: str) -> tuple[str, str]:
                return plan.get(fid, {}).get("action", "?"), plan.get(fid, {}).get("state", "?")

            out["着手前の Issue は作り直す"] = code == 0 and act("F-001") == ("rebuild", "not-started")
            out["開いた PR の Issue は周の途中で、次の変更の Issue の案を出す"] = act("F-002") == ("change-after-cycle", "in-cycle") and plan["F-002"]["draft"] is not None
            out["閉じた Issue はマージ済みで、変更の Issue の案を出す"] = act("F-003") == ("change", "merged") and plan["F-003"]["draft"] is not None
            out["Issue が無ければ登録する"] = act("F-004") == ("register", "none") and plan["F-004"]["latest"] is None
            out["台帳が impl なら PR が無くても周の途中"] = act("F-008") == ("change-after-cycle", "in-cycle")
            out["周の途中を先に読む（マージした PR と開いた PR）"] = act("F-012") == ("change-after-cycle", "in-cycle")
            out["Refs でマージした PR の Issue はマージ済み"] = act("F-013") == ("change", "merged")
            out["複数の Issue は番号の最も大きいもので決める"] = act("F-014") == ("rebuild", "not-started") and plan["F-014"]["latest"] == 31 and [i["number"] for i in plan["F-014"]["issues"]] == [30, 31]
            out["確認の Issue は数えない"] = act("F-015") == ("register", "none")
            out["計画外で閉じた Issue は数えない"] = act("F-016") == ("register", "none")
            out["closingIssuesReferences だけで指した開いた PR も周の途中"] = act("F-017") == ("change-after-cycle", "in-cycle")
            out["台帳が merged_unverified ならマージ済み"] = act("F-018") == ("change", "merged")
            out["重複で閉じた Issue は数えない"] = act("F-019") == ("register", "none")
            out["台帳が gate なら周の途中"] = act("F-020") == ("change-after-cycle", "in-cycle")
            out["Closes で書いた開いた PR も周の途中"] = act("F-021") == ("change-after-cycle", "in-cycle")
            out["scaffold の本文の基準コミットも読む（--to と同じなら何もしない）"] = act("F-022")[0] == "none"
            out["台帳が dropped の Issue は数えない"] = act("F-023") == ("register", "none")
            out["新しい順の一覧でも番号の最も大きいもので決める"] = act("F-024") == ("rebuild", "not-started") and plan["F-024"]["latest"] == 60
            out["手で起こした本文を作り直すときは上書きを利用者が決めると添える"] = "手で起こした本文" in plan.get("F-025", {}).get("note", "")
            out["案の 1 行目は cruise の印の頭を使わない"] = not (plan.get("F-003", {}).get("draft") or {}).get("body", "").startswith("<!-- dev-loop")
            out["閉じた（マージしていない）PR は周の途中にも数えない"] = act("F-026") == ("rebuild", "not-started")
            out["Resolves で書いた開いた PR も周の途中"] = act("F-027") == ("change-after-cycle", "in-cycle")
            out["gh の形（OPEN の stateReason が空文字）を拒まず着手前と読む"] = act("F-028") == ("rebuild", "not-started")
            draft = plan.get("F-003", {}).get("draft") or {}
            text = draft.get("body", "")
            out["変更の案は機能の印と手で起こした印（--to の SHA）を持ち、handoff の印を持たない"] = (
                "<!-- spec-loop-feature: F-003 -->" in text and f"<!-- spec-loop-hand: {to} -->" in text and "spec-loop-handoff" not in text
                and f"- 変更の元: #13" in text and "変えたケース（F3-1）" in text and "回帰として緑のまま" in text)
            before = r.git("status", "--porcelain")
            r.run(*args)
            out["読むだけ（作業ツリーも履歴も変えない）"] = r.git("status", "--porcelain") == before and r.git("rev-parse", "HEAD") == to
            code, text = r.run(*args)
            out["文章の出力は振り分けと差を並べる"] = code == 0 and "本文の作り直し 6 件" in text and "F-003" in text and "---" in text
            code, data = r.data("--since", base, "--to", to, "--issues", args[5], "--prs", args[7], "--ledger", args[9], via_scaffold=True)
            out["scaffold.py --since --issues は同じ結果"] = code == 0 and plan_of(data) == plan
            code, data = r.data("--since", base, "--to", to, "--issues", args[5])
            out["台帳と PR が無ければ Issue の状態だけで決める"] = code == 0 and plan_of(data)["F-002"]["action"] == "rebuild" and plan_of(data)["F-003"]["action"] == "change"

        def block_remove() -> None:
            r = fresh("remove")
            r.write(ts.SPEC, ts.table(("F1-1", "a"), ("F2-1", "b"), ("F3-1", "c"), ("F4-1", "d"), ("F5-1", "e")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "残る", ["F1-1"]), ts.feature("F-002", "撤去 着手前", ["F2-1"]), ts.feature("F-003", "撤去 Issue 無し", ["F3-1"]),
                                 ts.feature("F-004", "撤去 マージ済み", ["F4-1"]), ts.feature("F-005", "撤去 周の途中", ["F5-1"])))
            base = r.commit("基準")
            r.write(ts.SPEC, ts.table(("F1-1", "a")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "残る", ["F1-1"])))
            to = r.commit("収束")
            issues = [issue(12, body("F-002", base)), issue(14, body("F-004", base), state="CLOSED", reason="COMPLETED"), issue(15, body("F-005", base))]
            prs = [pr(50, "Fixes #15")]
            code, data = r.data("--since", base, "--to", to, "--issues", put(r, "i.json", issues), "--prs", put(r, "p.json", prs))
            plan = plan_of(data)
            out["撤去: 着手前は withdraw"] = plan.get("F-002", {}).get("action") == "withdraw" and plan["F-002"]["draft"] is None
            out["撤去: Issue が無ければ何もしない"] = plan.get("F-003", {}).get("action") == "none"
            out["撤去: マージ済みは撤去の変更の Issue の案（機能の撤去とテストを消す受入基準）"] = (
                plan.get("F-004", {}).get("action") == "change" and "機能 `F-004` を撤去する" in plan["F-004"]["draft"]["body"]
                and "撤去したケース（F4-1）のテストを消す" in plan["F-004"]["draft"]["body"] and plan["F-004"]["draft"]["title"].startswith("F-004 撤去 マージ済み: 撤去"))
            out["撤去の案は変わらないケースの回帰を書かない"] = "回帰として緑のまま" not in plan.get("F-004", {}).get("draft", {}).get("body", "回帰として緑のまま")
            out["撤去: マージ済みの note も機能の撤去と言い、回帰を言わない"] = "機能が撤去された" in plan.get("F-004", {}).get("note", "") and "回帰" not in plan.get("F-004", {}).get("note", "")
            out["撤去: 周の途中は次の変更の Issue"] = plan.get("F-005", {}).get("action") == "change-after-cycle"
            out["差の無い機能は振り分けない"] = "F-001" not in plan

        def block_added_uptodate() -> None:
            r = fresh("added")
            r.write(ts.SPEC, ts.table(("F1-1", "a")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1"])))
            base = r.commit("基準")
            r.write(ts.SPEC, ts.table(("F1-1", "a2"), ("F2-1", "n")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1"]), ts.feature("F-002", "新機能", ["F2-1"])))
            to = r.commit("収束")
            issues = [issue(5, body("F-001", to)), issue(6, body("F-002", base))]
            code, data = r.data("--since", base, "--to", to, "--issues", put(r, "i.json", issues))
            plan = plan_of(data)
            out["基準コミットが既に --to の commit なら何もしない"] = plan.get("F-001", {}).get("action") == "none"
            out["新しい機能に既に Issue があれば利用者が確かめると添える"] = plan.get("F-002", {}).get("action") == "rebuild" and "既に Issue がある" in plan["F-002"]["note"]
            out["新しい機能で Issue が無ければ登録する"] = plan_of(r.data("--since", base, "--to", to, "--issues", put(r, "i2.json", []))[1]).get("F-002", {}).get("action") == "register"
            # 作業ツリーを --to にすると手で起こした印を付けない
            r.write(ts.SPEC, ts.table(("F1-1", "a3"), ("F2-1", "n")))
            issues = [issue(5, body("F-001", base), state="CLOSED", reason="COMPLETED")]
            code, data = r.data("--since", base, "--issues", put(r, "i3.json", issues))
            draft = plan_of(data).get("F-001", {}).get("draft") or {}
            out["作業ツリーが --to なら手で起こした印を付けず commit してからと書く"] = (code == 0 and data.get("to_sha") is None and "spec-loop-hand" not in draft.get("body", "")
                                                          and "作業ツリー——commit してから" in draft.get("body", ""))

        def block_qa() -> None:
            r = fresh("qa")
            r.write(ts.SPEC, ts.table(("F1-1", "a")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1"], qa=["Q-R-001"])))
            r.write(ts.QA, ts.qa_csv(("Q-R-001", "未回答")))
            base = r.commit("基準")
            r.write(ts.QA, ts.qa_csv(("Q-R-001", "A")))
            to = r.commit("収束")
            for name, state, action in (("着手前", "OPEN", "rebuild"), ("マージ済み", "CLOSED", "change")):
                code, data = r.data("--since", base, "--to", to, "--issues", put(r, f"i-{name}.json", [issue(5, body("F-001", base), state=state, reason="COMPLETED" if state == "CLOSED" else None)]))
                entry = plan_of(data).get("F-001", {})
                out[f"回答だけが変わった機能も振り分ける（{name}）"] = code == 0 and entry.get("action") == action and entry.get("qa") == ["Q-R-001"] and "Q-R-001" in entry.get("note", "")
            code, data = r.data("--since", base, "--to", to, "--issues", put(r, "i-m.json", [issue(5, body("F-001", base), state="CLOSED", reason="COMPLETED")]))
            out["回答の No は変更の案の受入基準に入る"] = "回答が変わった Q&A（Q-R-001）" in (plan_of(data).get("F-001", {}).get("draft") or {}).get("body", "")

        def block_unmatched() -> None:
            r = fresh("unmatched")
            r.write(ts.SPEC, ts.table(("F1-1", "a"), ("F1-2", "b"), ("F3-1", "c")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1", "F1-2"], qa=["Q-R-001"]), ts.feature("F-003", "取消", ["F3-1"])))
            r.write(ts.QA, ts.qa_csv(("Q-R-001", "未回答")))
            base = r.commit("基準")
            r.write(ts.SPEC, ts.table(("F1-1", "a"), ("F1-2", "b"), ("F3-1", "c2")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1"], qa=["Q-R-001"]), ts.feature("F-002", "分かれた", ["F1-2"]), ts.feature("F-003", "取消", ["F3-1"])))
            r.write(ts.QA, ts.qa_csv(("Q-R-001", "A")))
            to = r.commit("収束")
            issues = [issue(5, body("F-001", base)), issue(6, body("F-003", base))]
            code, data = r.data("--since", base, "--to", to, "--issues", put(r, "i.json", issues))
            plan = plan_of(data)
            out["機能が分かれたら振り分けず名指しして 3"] = code == 3 and data.get("unmatched") and "F-001" not in plan and "F-002" not in plan
            out["組み替わっていない機能は振り分ける"] = plan.get("F-003", {}).get("action") == "rebuild"
            code, text = r.run("--since", base, "--to", to, "--issues", put(r, "i.json", issues))
            out["文章の出力でも 3 で、機能単位で突き合わせられないと名指す"] = code == 3 and "分かれた" in text

        def block_noir() -> None:
            r = fresh("noir")
            r.write(ts.SPEC, ts.table(("F1-1", "a")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1"], qa=["Q-R-001"])))
            r.write(ts.QA, ts.qa_csv(("Q-R-001", "未回答")))
            base = r.commit("基準")
            (r.root / ts.IR).unlink()
            r.write(ts.QA, ts.qa_csv(("Q-R-001", "A")))
            to = r.commit("収束")
            code, data = r.data("--since", base, "--to", to, "--issues", put(r, "i.json", [issue(5, body("F-001", base))]))
            out["中間表現が無い時点があれば振り分けず 3"] = code == 3 and data.get("plan") == [] and bool(data.get("unmatched"))

        def block_errors() -> None:
            r = fresh("errors")
            r.write(ts.SPEC, ts.table(("F1-1", "a")))
            r.write(ts.IR, ts.ir(ts.feature("F-001", "割引", ["F1-1"])))
            base = r.commit("基準")
            good = put(r, "good.json", [])
            bad = r.root.parent / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            shape = put(r, "shape.json", [{"number": "x"}])
            prs_bad = put(r, "prs-bad.json", [{"number": 1, "closingIssuesReferences": "x"}])
            ledger_bad = put(r, "ledger-bad.json", {"issues": [{"number": 1}]})
            out["Issue の一覧が JSON でなければ 2"] = r.run("--since", base, "--issues", str(bad))[0] == 2
            out["Issue の形が違えば 2"] = r.run("--since", base, "--issues", shape)[0] == 2
            out["PR の形が違えば 2"] = r.run("--since", base, "--issues", good, "--prs", prs_bad)[0] == 2
            out["台帳の形が違えば 2"] = r.run("--since", base, "--issues", good, "--ledger", ledger_bad)[0] == 2
            out["Issue に state が無ければ 2"] = r.run("--since", base, "--issues", put(r, "nostate.json", [{"number": 1, "title": "t", "body": "b"}]))[0] == 2
            out["閉じた Issue に stateReason が無ければ 2"] = r.run("--since", base, "--issues", put(r, "noreason.json", [issue(1, "b", state="CLOSED")]))[0] == 2
            out["PR に state が無ければ 2"] = r.run("--since", base, "--issues", good, "--prs", put(r, "nopr.json", [{"number": 1, "body": "Fixes #5"}]))[0] == 2
            out["Issue の一覧が無ければ 2"] = r.run("--since", base, "--issues", str(r.root.parent / "none.json"))[0] == 2
            out["--issues が無ければ 2"] = r.run("--since", base)[0] == 2
            out["基準コミットが無ければ 2"] = r.run("--since", "0" * 40, "--issues", good)[0] == 2
            out["scaffold.py の旗の省略形は効かない"] = r.run("--since", base, "--iss", good, via_scaffold=True)[0] == 2
            out["--prs は --issues なしでは 2（scaffold.py）"] = r.run("--since", base, "--prs", good, via_scaffold=True)[0] == 2
            out["--ledger は --issues なしでは 2（scaffold.py）"] = r.run("--since", base, "--ledger", good, via_scaffold=True)[0] == 2
            code, text = r.run("--issues", good, via_scaffold=True)
            out["--issues は --since なしでは 2（scaffold.py）"] = code == 2 and "--issues は --since と一緒にだけ" in text
            out["scaffold.py --since --issues は --dry-run と組めない"] = r.run("--since", base, "--issues", good, "--dry-run", via_scaffold=True)[0] == 2
            out["差が無ければ振り分けは空で 0"] = r.run("--since", base, "--to", base, "--issues", good)[0] == 0

        for name, block in (("states", block_states), ("remove", block_remove), ("added", block_added_uptodate), ("qa", block_qa), ("unmatched", block_unmatched), ("noir", block_noir), ("errors", block_errors)):
            if only is None or name in only:
                out.current = name
                block()
    return out


# 変異: (名前, 置き換える前, 後, 赤になるはずの試料)
MUTATIONS = [
    ("周の途中を読まない", '    if ledger.get(number) in IN_CYCLE_LEDGER or any(pr.get("state") == "OPEN" for pr in mine):\n        return IN_CYCLE',
     '    if False:\n        return IN_CYCLE', "開いた PR の Issue は周の途中で、次の変更の Issue の案を出す"),
    ("台帳を読まない", "    if ledger.get(number) in IN_CYCLE_LEDGER or any(", "    if any(", "台帳が impl なら PR が無くても周の途中"),
    ("周の途中を後に読む", '    if ledger.get(number) in IN_CYCLE_LEDGER or any(pr.get("state") == "OPEN" for pr in mine):\n        return IN_CYCLE\n    if ledger.get(number) in MERGED_LEDGER',
     '    if ledger.get(number) in MERGED_LEDGER', "周の途中を先に読む（マージした PR と開いた PR）"),
    ("閉じた Issue をマージ済みに数えない", ' or issue.get("state") == "CLOSED":', ":", "閉じた Issue はマージ済みで、変更の Issue の案を出す"),
    ("マージした PR を数えない", "any(merged_pr(pr) for pr in mine)", "False", "Refs でマージした PR の Issue はマージ済み"),
    ("台帳の merged を読まない", 'ledger.get(number) in MERGED_LEDGER or ', "", "台帳が merged_unverified ならマージ済み"),
    ("closingIssuesReferences を読まない", 'numbers = {r["number"] for r in pr.get("closingIssuesReferences", [])}', "numbers = set()", "closingIssuesReferences だけで指した開いた PR も周の途中"),
    ("Refs を読まない", "|refs?)", ")", "Refs でマージした PR の Issue はマージ済み"),
    ("重複で閉じた Issue を数える", 'in NOT_DONE)', 'in ("NOT_PLANNED",))', "重複で閉じた Issue は数えない"),
    ("台帳の dropped を数える", ' or ledger.get(issue["number"]) == "dropped"', "", "台帳が dropped の Issue は数えない"),
    ("台帳の gate を周の途中に数えない", 'IN_CYCLE_LEDGER = {"impl", "gate", "pr", "blocked", "await"}', 'IN_CYCLE_LEDGER = {"impl", "pr", "blocked", "await"}', "台帳が gate なら周の途中"),
    ("Closes を読まない", "close[sd]?|", "", "Closes で書いた開いた PR も周の途中"),
    ("草案・scaffold の基準コミットを読まない", "drafted.group(1).strip(\"`\") if drafted and", "None if True or", "scaffold の本文の基準コミットも読む（--to と同じなら何もしない）"),
    ("番号で並べない", 'for issue in sorted(issues, key=lambda i: i["number"]):', "for issue in issues:", "新しい順の一覧でも番号の最も大きいもので決める"),
    ("手で起こした本文の注記を付けない", '        if action == REBUILD and not latest["kind"]', '        if False and not latest["kind"]', "手で起こした本文を作り直すときは上書きを利用者が決めると添える"),
    ("案に dev-loop の印を使う", "<!-- spec-triage: 変更の Issue の案 -->", "<!-- dev-loop: 変更の Issue の案 -->", "案の 1 行目は cruise の印の頭を使わない"),
    ("撤去の案にも回帰を書く", "    if not removed:\n        lines.append(\"- [ ] 変わらない", "    if True:\n        lines.append(\"- [ ] 変わらない", "撤去の案は変わらないケースの回帰を書かない"),
    ("no-ir でも振り分ける", 'if any(u["kind"] == "no-ir" for u in result["unmatched"]):', "if False:", "中間表現が無い時点があれば振り分けず 3"),
    ("state の欠けを許す", 'if not isinstance(one.get("state"), str) or (', "if False and (", "Issue に state が無ければ 2"),
    ("stateReason の欠けを許す", ' and "stateReason" not in one):', ' and False):', "閉じた Issue に stateReason が無ければ 2"),
    ("閉じた PR も周の途中に数える", 'any(pr.get("state") == "OPEN" for pr in mine)', 'any(pr.get("state") in ("OPEN", "CLOSED") for pr in mine)', "閉じた（マージしていない）PR は周の途中にも数えない"),
    ("Resolves を読まない", "|resolve[sd]?", "", "Resolves で書いた開いた PR も周の途中"),
    ("OPEN の空の stateReason を拒む", '(one["state"] == "CLOSED" and "stateReason" not in one)', '(not one.get("stateReason", "x"))', "gh の形（OPEN の stateReason が空文字）を拒まず着手前と読む"),
    ("撤去の note に回帰を書く", '"マージ済み——機能が撤去された。', '"マージ済み——機能が撤去された（回帰）。', "撤去: マージ済みの note も機能の撤去と言い、回帰を言わない"),
    ("最古の Issue で決める", "latest = hits[-1] if hits else None", "latest = hits[0] if hits else None", "複数の Issue は番号の最も大きいもので決める"),
    ("確認の Issue を数える", "        if rs.is_decision(issue) or (", "        if (", "確認の Issue は数えない"),
    ("計画外で閉じた Issue を数える", '(issue.get("state") == "CLOSED" and issue.get("stateReason") in NOT_DONE) or ', "", "計画外で閉じた Issue は数えない"),
    ("作り直し済みを見ない", 'elif to_sha and latest["base"] == to_sha:', "elif False:", "基準コミットが既に --to の commit なら何もしない"),
    ("撤去を withdraw にしない", "action = WITHDRAW if removed else REBUILD", "action = REBUILD", "撤去: 着手前は withdraw"),
    ("Issue の無い撤去を登録にする", "action = NONE if removed else REGISTER", "action = REGISTER", "撤去: Issue が無ければ何もしない"),
    ("手で起こした印を付けない", "        lines.append(scaffold.HAND_MARKER.format(to_sha))", "        pass", "変更の案は機能の印と手で起こした印（--to の SHA）を持ち、handoff の印を持たない"),
    ("撤去の受入基準を書かない", "    if removed:\n", "    if False:\n", "撤去: マージ済みは撤去の変更の Issue の案（機能の撤去とテストを消す受入基準）"),
    ("回答だけの機能を拾わない", "for fid in sorted(set(by_id) | set(qa_by_feature)):", "for fid in sorted(set(by_id)):", "回答だけが変わった機能も振り分ける（着手前）"),
    ("回答の No を案に書かない", "    if qa_nos:\n        lines.append", "    if False:\n        lines.append", "回答の No は変更の案の受入基準に入る"),
    ("組み替わった機能も振り分ける", "        if fid in involved:\n            continue", "        pass", "機能が分かれたら振り分けず名指しして 3"),
    ("組み替わりでも 0 を返す", "    return EXIT_UNMATCHED if result[\"unmatched\"] else EXIT_OK", "    return EXIT_OK", "機能が分かれたら振り分けず名指しして 3"),
    ("新しい機能の既存の Issue を添えない", '        if status == "add" and latest is not None and action != NONE:', "        if False:", "新しい機能に既に Issue があれば利用者が確かめると添える"),
    ("作業ツリーでも印を付ける", "    if to_sha:\n        lines.append(scaffold.HAND_MARKER.format(to_sha))", "    if True:\n        lines.append(scaffold.HAND_MARKER.format(to_sha or '0' * 40))", "作業ツリーが --to なら手で起こした印を付けず commit してからと書く"),
]

SCAFFOLD_MUTATIONS = [
    ("省略形の旗を許す", "argparse.ArgumentParser(add_help=True, allow_abbrev=False)", "argparse.ArgumentParser(add_help=True)", "scaffold.py の旗の省略形は効かない"),
    ("--prs が --issues なしで通る", "    if (args.prs is not None or args.ledger is not None) and args.issues is None:", "    if False:", "--prs は --issues なしでは 2（scaffold.py）"),
    ("--ledger が --issues なしで通る", "    if (args.prs is not None or args.ledger is not None) and args.issues is None:", "    if args.prs is not None and args.issues is None:", "--ledger は --issues なしでは 2（scaffold.py）"),
    ("--issues が --since なしで通る", "    if args.issues is not None and args.since is None:", "    if False:", "--issues は --since なしでは 2（scaffold.py）"),
    ("--issues を無視する", "        if args.issues is not None:  # 差分を Issue", "        if False:  # 差分を Issue", "scaffold.py --since --issues は同じ結果"),
]


def killed(job: tuple[str, str, str, str, str, str, set[str]]) -> str | None:
    """変異を 1 つ当てる。生き残ったら理由の行、赤になれば None。"""
    name, old, new, sample, source, filename, groups = job
    with tempfile.TemporaryDirectory() as tmp:
        mutated = Path(tmp) / "scripts"
        shutil.copytree(SCRIPTS, mutated, ignore=shutil.ignore_patterns("__pycache__"))
        (mutated / filename).write_text(source.replace(old, new, 1), encoding="utf-8")
        result = scenarios(mutated, groups)
    return None if sample in result and not result[sample] else f"変異が生き残った: {name}（{sample} が緑のまま）"


def main() -> int:
    found = scenarios(SCRIPTS)
    for what, ok in found.items():
        expect(bool(ok), what)
    expected = len(found)
    sources = {TARGET: (SCRIPTS / TARGET).read_text(encoding="utf-8"), "scaffold.py": (SCRIPTS / "scaffold.py").read_text(encoding="utf-8")}
    jobs = []
    for filename, muts in ((TARGET, MUTATIONS), ("scaffold.py", SCAFFOLD_MUTATIONS)):
        source = sources[filename]
        for name, old, new, sample in muts:
            if source.count(old) != 1:
                expect(False, f"変異の壊す箇所が {filename} にちょうど 1 回現れない: {name}（{source.count(old)} 回）")
                continue
            if sample not in found.group:
                expect(False, f"変異が名指す試料が無い: {name}（{sample}）")
                continue
            jobs.append((name, old, new, sample, source, filename, {found.group[sample]}))
    with ThreadPoolExecutor(max_workers=4) as pool:
        for survived in pool.map(killed, jobs):
            if survived:
                expect(False, survived)
    if FAILS or ts.FAILS:
        print(f"{len(FAILS) + len(ts.FAILS)} 件 NG")
        return 1
    print(f"OK（試料 {expected} 件・変異 {len(MUTATIONS) + len(SCAFFOLD_MUTATIONS)} 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
