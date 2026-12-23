#!/usr/bin/env python3
"""spec-since.py と `scaffold.py --since`（#2086。版の中の 2 つの commit の差分）の回帰テスト（変異テストを含む）。

本体は `plugins/spec-loop/scripts/spec-since.py`（と、それを呼ぶ `scaffold.py` の旗）。一時ディレクトリに本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）を作り、
`python3 -I` で本体を走らせる。守ること（`spec-since.py` の docstring の行ごと）:

1. テストケースの追加・変更・撤去を番号で突き合わせ、機能（中間表現の `id`）ごとに出す。機能が増えた・減った・差の無い機能。`ref`・決定表の行・`acceptance` の行で結ぶ。
2. 機能の節が分かれた・まとまった・題が変わった・id が付け直された・中間表現が無い、は自動で分けずに名指しして 3。機能ごとの一覧にそれらの機能を出さない。
3. 機能に結べないケースの差は名指しだけで 0。
4. Q&A の回答が変わった・付いた・消えた行を出し、その行を `qa` に挙げる機能とケースを両側から引く。回答の無いままの行・同じ回答の行は出さない。
5. `--to` の commit・作業ツリー・同じ commit・`--json`・引数と git の誤り（2）。読むだけ（作業ツリーが変わらない）。
6. `scaffold.py --since` は同じ結果を返し、ほかのモードの旗とは組めず（2）、`--to`・`--json` は `--since` なしでは 2。

**変異**: 本体の判定を 1 箇所ずつ壊した写しで、名指しした試料が赤になる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。
**このテストは実環境を触らない。** 試料は一時ディレクトリに書く。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "spec-loop" / "scripts"
TARGET = "spec-since.py"
sys.dont_write_bytecode = True
FAILS: list[str] = []
QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
SPEC = "docs/v1/spec/f.md"
IR = "docs/v1/spec/spec_ir.json"
QA = "docs/v1/shared/qa.csv"
QA_DEV = "docs/v1/spec/qa-dev.csv"


class Out(dict):
    """試料の結果（名前 → 期待どおりか）。どの塊が出した試料かも覚える（変異は、その試料の塊だけを回す）。"""

    current = ""

    def __init__(self) -> None:
        super().__init__()
        self.group: dict[str, str] = {}

    def __setitem__(self, key, value) -> None:
        super().__setitem__(key, value)
        self.group[key] = self.current


def expect(ok: bool, what: str) -> None:
    if not ok:
        FAILS.append(what)
        print(f"NG: {what}")


def table(*rows: tuple[str, str]) -> str:
    return "# 仕様\n\n## テストケース\n\n| テストケース | 内容 |\n| --- | --- |\n" + "".join(f"| {n} | {c} |\n" for n, c in rows)


def feature(fid: str, title: str, refs=(), qa=(), case_qa=None, acceptance=(), tables=()) -> dict:
    cases = [{"id": f"{fid}-C{i}", "title": "x", "ref": ref, **({"qa": list(case_qa[ref])} if case_qa and ref in case_qa else {})} for i, ref in enumerate(refs, 1)]
    out = {"id": fid, "title": title, "source": ["spec/f.md"], "qa": list(qa), "cases": cases}
    if acceptance:
        out["acceptance"] = list(acceptance)
    if tables:
        out["tables"] = [{"base": cases[0]["id"] if cases else "", "rules": [{"ref": ref, **({"qa": list(q)} if q else {})} for ref, q in tables]}]
    return out


def ir(*features: dict) -> str:
    return json.dumps({"version": 1, "features": list(features)}, ensure_ascii=False)


def qa_csv(*rows: tuple[str, str]) -> str:
    """行の形は Q&A 表の検査（版を重ねるときに当たる）を通る形——回答があれば `反映済み`、`未回答` なら `確認中`。"""
    out = QA_HEAD
    for no, answer in rows:
        origin = "仕様レビュー（Red Team）" if no.startswith("D-") else "要求確定（決定表）"
        out += (f"{no},{origin},質問,A: 割引なし / B: 3% 割引,A,理由,未回答,—,確認中,\n" if answer == "未回答"
                else f"{no},{origin},質問,A: 割引なし / B: 3% 割引,A,理由,{answer},spec/f.md,反映済み,\n")
    return out


class Repo:
    def __init__(self, base: Path, scripts: Path):
        self.root = base / "repo"
        self.root.mkdir()
        self.scripts = scripts
        self.env = dict(os.environ, HOME=str(base), GIT_CONFIG_GLOBAL=str(base / "gitconfig"), GIT_CONFIG_SYSTEM="/dev/null")
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            self.env.pop(k, None)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.root), *args], env=self.env, capture_output=True, text=True, check=True).stdout.strip()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str = "c") -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run(self, *extra: str, via_scaffold: bool = False) -> tuple[int, str]:
        if via_scaffold:
            cmd = [sys.executable, "-I", str(self.scripts / "scaffold.py"), "--repo", str(self.root), *extra]
        else:
            cmd = [sys.executable, "-I", str(self.scripts / TARGET), str(self.root), *extra]
        proc = subprocess.run(cmd, env=self.env, capture_output=True, text=True)
        return proc.returncode, proc.stdout + proc.stderr

    def data(self, *extra: str, via_scaffold: bool = False) -> tuple[int, dict]:
        code, text = self.run(*extra, "--json", via_scaffold=via_scaffold)
        try:
            return code, json.loads(text)
        except ValueError:
            return code, {}


def feats(data: dict) -> dict[str, dict]:
    return {f["id"]: f for f in data.get("features", [])}


def scenarios(scripts: Path, only: set[str] | None = None) -> dict[str, bool]:
    out = Out()
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)

        def fresh(name: str) -> Repo:
            d = t / name
            d.mkdir()
            return Repo(d, scripts)

        def block_basic() -> None:
            # 1. 追加・変更・撤去
            r = fresh("basic")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b"), ("F2-1", "z")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"]), feature("F-002", "取消", ["F2-1"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a  変更"), ("F1-3", "c"), ("F2-1", "z")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-3"]), feature("F-002", "取消", ["F2-1"])))
            code, data = r.data("--since", base)
            f1 = feats(data).get("F-001", {})
            out["追加・変更・撤去を機能ごとに番号で出す"] = (code == 0 and f1.get("cases") == {"added": ["F1-3"], "changed": ["F1-1"], "removed": ["F1-2"]}
                                                and f1.get("status") == "same")
            # 撤去 F1-2 は IR の ref が今は無いので基準側の持ち主 F-001 に結ぶ
            out["差の無い機能は出さない"] = "F-002" not in feats(data)
            code, text = r.run("--since", base)
            out["文章の出力は番号と機能を名指す"] = code == 0 and "F-001 割引" in text and "追加: F1-3" in text and "変更: F1-1" in text and "撤去: F1-2" in text
            c2 = r.commit("収束")
            code, data = r.data("--since", base, "--to", c2)
            out["--to の commit も同じ差を出す"] = code == 0 and feats(data).get("F-001", {}).get("cases", {}).get("added") == ["F1-3"] and data["to"] == c2[:8]
            r.write(SPEC, table(("F1-1", "a 変更"), ("F1-3", "c"), ("F2-1", "z")))
            code, data = r.data("--since", c2)
            out["空白の数だけの違いは変更にしない"] = code == 0 and data.get("features") == []
            r.write(SPEC, table(("F1-1", "a  変更"), ("F1-3", "c"), ("F2-1", "z")))
            code, text = r.run("--since", c2, "--to", c2)
            out["同じ commit は差なし"] = code == 0 and "機能ごとのテストケースの差: なし" in text and "回答が変わった Q&A: なし" in text
            before = r.git("status", "--porcelain")
            r.write(SPEC, table(("F1-1", "作業ツリーだけ")))
            dirty = r.git("status", "--porcelain")
            code, data = r.data("--since", c2)
            out["作業ツリーの未コミットの変更を --to なしで見る"] = (code == 0 and data.get("to") == "作業ツリー"
                                              and feats(data).get("F-001", {}).get("cases", {}).get("changed") == ["F1-1"])
            r.run("--since", c2)
            out["読むだけ（作業ツリーも履歴も変えない）"] = r.git("status", "--porcelain") == dirty and before == "" and r.git("rev-parse", "HEAD") == c2

        def block_addrem() -> None:
            r = fresh("addrem")
            r.write(SPEC, table(("F1-1", "a"), ("F2-1", "z")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"]), feature("F-002", "取消", ["F2-1"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a"), ("F3-1", "n")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"]), feature("F-003", "新機能", ["F3-1"])))
            code, data = r.data("--since", base)
            fs = feats(data)
            out["機能が増えた・減った"] = (code == 0 and fs.get("F-003", {}).get("status") == "add" and fs["F-003"]["cases"]["added"] == ["F3-1"]
                                     and fs.get("F-002", {}).get("status") == "remove" and fs["F-002"]["cases"]["removed"] == ["F2-1"] and "F-001" not in fs)

        def block_owners() -> None:
            r = fresh("owners")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "画面で押す"), ("R-F1", "表の行")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"], acceptance=["| F1-2 | 画面で押す |"], tables=[("R-F1", ())])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "画面で押す（変更）"), ("R-F1", "表の行（変更）")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"], acceptance=["| F1-2 | 画面で押す（変更） |"], tables=[("R-F1", ())])))
            code, data = r.data("--since", base)
            out["acceptance の行と決定表の行の番号も持ち主に結ぶ"] = code == 0 and feats(data).get("F-001", {}).get("cases", {}).get("changed") == ["F1-2", "R-F1"] and not data["unattached"]

        def block_split() -> None:
            r = fresh("split")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b"), ("F1-9", "c")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a2"), ("F1-2", "b2"), ("F1-8", "d"), ("F1-9", "c")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"]), feature("F-002", "値引き", ["F1-2", "F1-8"])))
            code, data = r.data("--since", base)
            item = (data.get("unmatched") or [{}])[0]
            out["機能が分かれたら名指しして 3"] = (code == 3 and item.get("label") == "分かれた" and item.get("base") == ["F-001"] and item.get("now") == ["F-002"]
                                           and item["numbers"]["moved"] == ["F1-2"] and "F1-2" in item["numbers"]["changed"])
            out["分かれた機能の移っていないケースの追加・変更も番号で添える"] = (item.get("numbers", {}).get("changed") == ["F1-1", "F1-2"]
                                                              and item.get("numbers", {}).get("added") == ["F1-8"])
            out["分かれた機能は機能ごとの一覧に出さない"] = "F-001" not in feats(data) and "F-002" not in feats(data)
            code, text = r.run("--since", base)
            out["文章の出力が名指しの下に番号を添える"] = "F1-8" in text and "F1-1" in text
            out["文章の出力が名指す"] = code == 3 and "機能単位で突き合わせられない" in text and "[分かれた]" in text and "自動で追加・変更・撤去に分けていない" in text

        def block_fullsplit() -> None:
            r = fresh("fullsplit")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"])))
            base = r.commit("基準")
            r.write(IR, ir(feature("F-002", "値引き", ["F1-1"]), feature("F-003", "割戻し", ["F1-2"])))
            code, data = r.data("--since", base)
            labels = [u.get("label") for u in data.get("unmatched", [])]
            out["1 つが 2 つ以上に分かれたら 1 件にまとめて分かれたと言う"] = code == 3 and labels == ["分かれた"] and data["unmatched"][0]["now"] == ["F-002", "F-003"]

        def block_join() -> None:
            r = fresh("join")
            r.write(SPEC, table(("F1-1", "a"), ("F2-1", "b")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"]), feature("F-002", "値引き", ["F2-1"])))
            base = r.commit("基準")
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F2-1"])))
            code, data = r.data("--since", base)
            item = (data.get("unmatched") or [{}])[0]
            out["機能がまとまったら名指しして 3"] = code == 3 and item.get("label") == "まとまった" and item.get("base") == ["F-002"] and item.get("now") == ["F-001"]

        def block_retitle() -> None:
            r = fresh("retitle")
            r.write(SPEC, table(("F1-1", "a")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a2")))
            r.write(IR, ir(feature("F-001", "別の機能", ["F1-1"])))
            code, data = r.data("--since", base)
            item = (data.get("unmatched") or [{}])[0]
            out["題が変わったら名指しして 3（ケースの差は添える）"] = code == 3 and item.get("kind") == "retitled" and item["numbers"]["changed"] == ["F1-1"] and "F-001" not in feats(data)
            r.write(IR, ir(feature("F-001", "割引  ", ["F1-1"])))
            out["題の空白だけの違いは題の変更にしない"] = r.data("--since", base)[0] == 0

        def block_rename() -> None:
            r = fresh("rename")
            r.write(SPEC, table(("F1-1", "a")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F9-1", "a")))
            r.write(IR, ir(feature("F-007", "割引", ["F9-1"])))
            code, data = r.data("--since", base)
            item = (data.get("unmatched") or [{}])[0]
            out["id が違い題が同じ撤去と追加は名指しして 3"] = code == 3 and item.get("kind") == "renamed-id" and item.get("base") == ["F-001"] and item.get("now") == ["F-007"] and item["numbers"]["added"] == ["F9-1"] and item["numbers"]["removed"] == ["F1-1"]
            r.write(IR, ir(feature("F-007", "別の題", ["F9-1"])))
            code, data = r.data("--since", base)
            out["題の違う撤去と追加は組み替えにしない（陰性対照）"] = code == 0 and not data["unmatched"] and feats(data).get("F-001", {}).get("status") == "remove"

        def block_noir() -> None:
            r = fresh("noir")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a2"), ("F1-3", "c")))
            (r.root / IR).unlink()
            code, data = r.data("--since", base)
            item = (data.get("unmatched") or [{}])[0]
            out["中間表現が無い時点があれば機能に分けず 3"] = (code == 3 and item.get("kind") == "no-ir" and item["numbers"]["added"] == ["F1-3"] and item["numbers"]["changed"] == ["F1-1"] and item["numbers"]["removed"] == ["F1-2"]
                                                 and data["features"] == [])
            r.write(IR, "{ 読めない")
            out["版を重ねられない（中間表現が JSON でない）なら 2"] = r.run("--since", base)[0] == 2

        def block_unattached() -> None:
            r = fresh("unattached")
            r.write(SPEC, table(("F1-1", "a"), ("F9-1", "結ばれていない")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a"), ("F9-1", "結ばれていない（変更）"), ("F9-2", "追加")))
            code, data = r.data("--since", base)
            un = {u["number"]: u for u in data.get("unattached", [])}
            out["機能に結べないケースは名指しだけで 0"] = code == 0 and set(un) == {"F9-1", "F9-2"} and un["F9-1"]["status"] == "changed" and un["F9-2"]["status"] == "added" and un["F9-2"]["file"] == "spec/f.md"
            code, text = r.run("--since", base)
            out["文章の出力が結べないケースを言う"] = "機能に結べないケースの差（2 件" in text

        def block_qa() -> None:
            r = fresh("qa")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"], qa=["Q-001"], case_qa={"F1-2": ["Q-002"]})))
            r.write(QA, qa_csv(("Q-001", "A（業務部）"), ("Q-002", "未回答"), ("Q-003", "A"), ("Q-004", "B"), ("Q-005", "未回答")))
            r.write(QA_DEV, qa_csv(("D-001", "A（開発）")))
            base = r.commit("基準")
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"], qa=["Q-001"], case_qa={"F1-2": ["Q-002"]}), feature("F-009", "別", [], qa=["Q-003"])))
            r.write(QA, qa_csv(("Q-001", "B（業務部が変更）"), ("Q-002", "A（回答が付いた）"), ("Q-003", "未回答"), ("Q-004", "B"), ("Q-005", "未回答"), ("Q-006", "A"), ("Q-007", "未回答")))
            r.write(QA_DEV, qa_csv(("D-001", "B（開発が変更）")))
            code, data = r.data("--since", base)
            q = {x["no"]: x for x in data.get("qa", [])}
            out["JSON に基準を載せる"] = bool(data.get("since")) and base[:7] in str(data.get("since"))
            out["回答が変わった行を出す"] = q.get("Q-001", {}).get("change") == "changed" and q["Q-001"]["before"] == "A（業務部）" and q["Q-001"]["after"] == "B（業務部が変更）"
            out["根拠にする機能を引く"] = q.get("Q-001", {}).get("features") == ["F-001"] and q.get("Q-003", {}).get("features") == ["F-009"]
            out["根拠にするケースを引く"] = q.get("Q-002", {}).get("cases") == ["F-001-C2（F1-2）"]
            out["回答が付いた行・消えた行を分ける"] = q.get("Q-002", {}).get("change") == "answered" and q.get("Q-003", {}).get("change") == "cleared" and q.get("Q-006", {}).get("change") == "answered"
            out["同じ回答・回答の無いままの行は出さない"] = "Q-004" not in q and "Q-005" not in q and "Q-007" not in q
            out["内部の表の行も見る"] = q.get("D-001", {}).get("change") == "changed"
            code, text = r.run("--since", base)
            out["文章の出力が Q&A と根拠を言う"] = "Q-001: 回答が変わった" in text and "根拠にする機能: F-001" in text and "根拠にするケース: F-001-C2（F1-2）" in text
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"]), feature("F-001x", "x", []), ))
            code, data = r.data("--since", base)
            q = {x["no"]: x for x in data.get("qa", [])}
            out["基準側の中間表現の根拠も引く（今の側が外していても）"] = q.get("Q-001", {}).get("features") == ["F-001"]

        def block_tableqa() -> None:
            r = fresh("tableqa")
            r.write(SPEC, table(("F1-1", "a")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"], tables=[("R-1", ["Q-002"])])))
            r.write(QA, qa_csv(("Q-002", "未回答")))
            base = r.commit("基準")
            r.write(QA, qa_csv(("Q-002", "A（回答が付いた）")))
            code, data = r.data("--since", base)
            q = {x["no"]: x for x in data.get("qa", [])}
            out["決定表の行の根拠も引く"] = q.get("Q-002", {}).get("cases") == ["F-001 の決定表 R-1"]

        def block_nfkc() -> None:
            r = fresh("nfkc")
            r.write(SPEC, table(("F1-1", "a")))
            r.write(IR, ir(feature("F-001", "割引", ["Ｆ１-１"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a2")))
            code, data = r.data("--since", base)
            out["全角の ref も同じ番号に結ぶ"] = code == 0 and feats(data).get("F-001", {}).get("cases", {}).get("changed") == ["F1-1"] and not data["unattached"]

        def block_errors() -> None:
            r = fresh("errors")
            r.write(SPEC, table(("F1-1", "a")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1"])))
            c1 = r.commit("基準")
            out["基準コミットが無ければ 2"] = r.run("--since", "deadbeef")[0] == 2
            out["--to が無い commit なら 2"] = r.run("--since", c1, "--to", "deadbeef")[0] == 2
            out["--since を渡さなければ 2"] = r.run()[0] == 2
            out["--since に値が無ければ 2"] = r.run("--since")[0] == 2
            shutil.rmtree(r.root / "docs")
            out["今の正本が無ければ 2"] = r.run("--since", c1)[0] == 2
            r.commit("正本を消す")
            gone = r.git("rev-parse", "HEAD")
            code, text = r.run("--since", gone, "--to", c1)
            out["基準の時点に正本が無ければ 2"] = code == 2 and "基準コミット" in text and "正本のディレクトリが無い" in text
            code, text = r.run("--since", c1, "--to", gone)
            out["--to の時点に正本が無ければ 2"] = code == 2 and "--to" in text and "正本のディレクトリが無い" in text
            plain = t / "nogit"
            (plain / "docs" / "v1").mkdir(parents=True)
            proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), str(plain), "--since", "HEAD"], capture_output=True, text=True,
                                  env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(t)))
            out["git でなければ 2"] = proc.returncode == 2

        def block_viascaffold() -> None:
            r = fresh("viascaffold")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2"])))
            base = r.commit("基準")
            r.write(SPEC, table(("F1-1", "a"), ("F1-2", "b"), ("F1-3", "c")))
            r.write(IR, ir(feature("F-001", "割引", ["F1-1", "F1-2", "F1-3"])))
            direct = r.data("--since", base)
            code, via = r.data("--since", base, via_scaffold=True)
            out["scaffold.py --since は spec-since.py と同じ結果"] = code == 0 and via == direct[1] and (via.get("features") or [{}])[0].get("cases", {}).get("added") == ["F1-3"]
            out["scaffold.py --since --to も通る"] = r.run("--since", base, "--to", base, via_scaffold=True)[0] == 0
            wrote = r.git("status", "--porcelain")
            out["scaffold.py --since は scaffold/ も build/ も書かない"] = not (r.root / "build").exists() and not (r.root / "docs" / "scaffold").exists() and wrote == r.git("status", "--porcelain")
            for flag in (("--dry-run",), ("--check",), ("--red-check",), ("--draft",), ("--provisional",), ("--foundation",), ("--bundle", "F-001,F-002"), ("--upto", "1"), ("--in-progress",)):
                code, text = r.run("--since", base, *flag, via_scaffold=True)
                out[f"scaffold.py --since は {flag[0]} と組めない"] = code == 2 and "一緒には使えない" in text and flag[0] in text
            code, text = r.run("--to", base, via_scaffold=True)
            out["--to は --since なしでは 2"] = code == 2 and "--since と一緒にだけ" in text
            code, text = r.run("--json", via_scaffold=True)
            out["--json は --since なしでは 2"] = code == 2 and "--since と一緒にだけ" in text
            code, text = r.run("--since", base, via_scaffold=True)
            out["scaffold.py の --since は差が無ければ 0"] = code == 0
            r.write(IR, ir(feature("F-001", "別題", ["F1-1", "F1-2", "F1-3"])))
            out["scaffold.py --since は 3 も返す"] = r.run("--since", base, via_scaffold=True)[0] == 3

        for name, block in (("basic", block_basic), ("addrem", block_addrem), ("owners", block_owners), ("split", block_split), ("fullsplit", block_fullsplit), ("tableqa", block_tableqa), ("nfkc", block_nfkc), ("join", block_join), ("retitle", block_retitle), ("rename", block_rename), ("noir", block_noir), ("unattached", block_unattached), ("qa", block_qa), ("errors", block_errors), ("viascaffold", block_viascaffold)):
            if only is None or name in only:
                out.current = name
                block()
    return out


# 変異: (名前, 置き換える前, 後, 赤になるはずの試料)
MUTATIONS = [
    ("追加を数えない", '            found[number] = "added"', '            pass', "追加・変更・撤去を機能ごとに番号で出す"),
    ("撤去を数えない", '            found[number] = "removed"', '            pass', "追加・変更・撤去を機能ごとに番号で出す"),
    ("変更を数えない", '            found[number] = "changed"', '            pass', "追加・変更・撤去を機能ごとに番号で出す"),
    ("空白を畳まない", 'return " ".join(text.split())', 'return text', "空白の数だけの違いは変更にしない"),
    ("acceptance の行を持ち主に結ばない", "            for text in feature.get(\"acceptance\", []) or []:", "            for text in []:", "acceptance の行と決定表の行の番号も持ち主に結ぶ"),
    ("決定表の行を持ち主に結ばない", '            for table in feature.get("tables", []) or []:\n                refs +=', '            for table in []:\n                refs +=', "acceptance の行と決定表の行の番号も持ち主に結ぶ"),
    ("差の無い機能も出す", '            if word == "same" and not any(found.values()):\n                continue', '            pass', "差の無い機能は出さない"),
    ("組み替えの番号を移ったケースだけにする", "            counted = numbers_of(gone | came)\n", "            counted = {k: [n for n in v if n in numbers] for k, v in numbers_of(gone | came).items()}\n", "分かれた機能の移っていないケースの追加・変更も番号で添える"),
    ("組み替わった機能も機能ごとの一覧に出す", "            if fid in involved:\n                continue", "            pass", "分かれた機能は機能ごとの一覧に出さない"),
    ("持ち主の移りを見ない", "            if was and is_ and was != is_:", "            if False:", "機能が分かれたら名指しして 3"),
    ("まとまったを分かれたと言う", 'label = "分かれた" if len(is_) > len(was) else "まとまった" if len(was) > len(is_) else "組み替わった"',
     'label = "分かれた"', "機能がまとまったら名指しして 3"),
    ("分かれたをまとまったと言う", 'label = "分かれた" if len(is_) > len(was) else "まとまった" if len(was) > len(is_) else "組み替わった"',
     'label = "まとまった"', "機能が分かれたら名指しして 3"),
    ("題の変更を見ない", "            if normal(str(old)) != normal(str(new)):", "            if False:", "題が変わったら名指しして 3（ケースの差は添える）"),
    ("題の空白を畳まない", "            if normal(str(old)) != normal(str(new)):", "            if str(old) != str(new):", "題の空白だけの違いは題の変更にしない"),
    ("id の付け直しを見ない", "                if normal(str(title)) == normal(str(now.features[nid].get(\"title\"))):", "                if False:", "id が違い題が同じ撤去と追加は名指しして 3"),
    ("題が違っても付け直しにする", "                if normal(str(title)) == normal(str(now.features[nid].get(\"title\"))):", "                if True:", "題の違う撤去と追加は組み替えにしない（陰性対照）"),
    ("中間表現が無くても機能に分ける", "    if before.ir is None or now.ir is None:", "    if False:", "中間表現が無い時点があれば機能に分けず 3"),
    ("結べないケースを出さない", "        if not side.owners.get(number):", "        if False:", "機能に結べないケースは名指しだけで 0"),
    ("結べないケースを 3 に数える", "    return EXIT_UNMATCHED if result[\"unmatched\"] else EXIT_OK", "    return EXIT_UNMATCHED if result[\"unmatched\"] or result[\"unattached\"] else EXIT_OK", "機能に結べないケースは名指しだけで 0"),
    ("回答が同じ行も出す", "        if normal(was) == normal(is_):\n            continue", "        pass", "同じ回答・回答の無いままの行は出さない"),
    ("回答の無いままの行も出す", "        if no_was and no_is:\n            continue", "        pass", "同じ回答・回答の無いままの行は出さない"),
    ("根拠のケースを引かない", '                if isinstance(case, dict) and no in (case.get("qa") or []):', "                if False:", "根拠にするケースを引く"),
    ("根拠の機能を引かない", '            if no in (feature.get("qa") or []):', "            if False:", "根拠にする機能を引く"),
    ("基準側の根拠を引かない", "        features_b, cases_b = before.cited(no)", "        features_b, cases_b = [], []", "基準側の中間表現の根拠も引く（今の側が外していても）"),
    ("内部の表を読まない", "        for path in (QA_PATH, mv.INTERNAL_QA_PATH):", "        for path in (QA_PATH,):", "内部の表の行も見る"),
    ("回答が付いたを変わったと言う", '        change = "answered" if no_was else "cleared" if no_is else "changed"', '        change = "changed"', "回答が付いた行・消えた行を分ける"),
    ("作業ツリーを基準の時点で読む", "        now = Side(WORKTREE, merged(docs, WORKTREE))", "        now = before", "作業ツリーの未コミットの変更を --to なしで見る"),
    ("--to を無視する", "    to_sha = commit_of(to, \"--to\")", "    to_sha = commit_of(since, \"--to\")", "--to の commit も同じ差を出す"),
    ("基準コミットを見ずに HEAD にする", '    base_sha = commit_of(since, "基準コミット")', '    base_sha = commit_of("HEAD", "基準コミット")', "基準コミットが無ければ 2"),
    ("組み替わりでも 0 を返す", "    return EXIT_UNMATCHED if result[\"unmatched\"] else EXIT_OK", "    return EXIT_OK", "機能が分かれたら名指しして 3"),
    ("JSON に to を書かない", '{"since": base_label, "to": to_label, **result}', '{"since": base_label, "to": "", **result}', "作業ツリーの未コミットの変更を --to なしで見る"),
]

SCAFFOLD_MUTATIONS = [
    ("--since を無視する", "    if args.since is not None:\n        # 版の中の差分", "    if False:\n        # 版の中の差分", "scaffold.py --since は spec-since.py と同じ結果"),
    ("ほかの旗と組める", "        if others:\n            print(f\"--since は", "        if False:\n            print(f\"--since は", "scaffold.py --since は --dry-run と組めない"),
    ("--to が --since なしで通る", "    if (args.to is not None or args.json) and args.since is None:", "    if args.json and args.since is None:", "--to は --since なしでは 2"),
    ("--json が --since なしで通る", "    if (args.to is not None or args.json) and args.since is None:", "    if args.to is not None and args.since is None:", "--json は --since なしでは 2"),
    ("--upto と組める", '("--foundation", args.foundation), ("--upto", args.upto is not None)) if on]', '("--foundation", args.foundation)) if on]', "scaffold.py --since は --upto と組めない"),
]


def killed(job: tuple[str, str, str, str, str, str, set[str]]) -> str | None:
    """変異を 1 つ当てる。生き残ったら理由の行、赤になれば None。"""
    name, old, new, sample, source, filename, groups = job
    with tempfile.TemporaryDirectory() as tmp:
        mutated = Path(tmp) / "scripts"
        shutil.copytree(SCRIPTS, mutated, ignore=shutil.ignore_patterns("__pycache__"))
        (mutated / filename).write_text(source.replace(old, new, 1), encoding="utf-8")
        result = scenarios(mutated, groups)  # 試料を出す塊だけ回す
    return None if sample in result and not result[sample] else f"変異が生き残った: {name}（{sample} が緑のまま）"


def main() -> int:
    found = scenarios(SCRIPTS)
    for what, ok in found.items():
        expect(ok, what)
    expected = len(found)
    target = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    scaffold = (SCRIPTS / "scaffold.py").read_text(encoding="utf-8")
    jobs = []
    for source, filename, muts in ((target, TARGET, MUTATIONS), (scaffold, "scaffold.py", SCAFFOLD_MUTATIONS)):
        for name, old, new, sample in muts:
            if source.count(old) != 1:
                expect(False, f"変異の壊す箇所が {filename} にちょうど 1 回現れない: {name}（{source.count(old)} 回）")
                continue
            if sample not in found.group:
                expect(False, f"変異が名指す試料が無い: {name}（{sample}）")
                continue
            jobs.append((name, old, new, sample, source, filename, {found.group[sample]}))
    with ThreadPoolExecutor(max_workers=4) as pool:  # 試料は子プロセスで走るので、スレッドで足りる（一時ディレクトリは変異ごとに別）
        for found in pool.map(killed, jobs):
            if found:
                expect(False, found)
    if FAILS:
        print(f"{len(FAILS)} 件 NG")
        return 1
    print(f"OK（試料 {expected} 件・変異 {len(MUTATIONS) + len(SCAFFOLD_MUTATIONS)} 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
