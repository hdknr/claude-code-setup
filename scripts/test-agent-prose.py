#!/usr/bin/env python3
"""spec-loop の判定役の指示文が、読む量と書き方の目安を守っているかのテスト（#1899）。

判定役（`plugins/spec-loop/agents/*.md`）は起動のたびに定義の全文を読む。Formal Checker の定義は、Issue ごとの例外の追記で
約 1.9 万字・400 字を超える行・3 段の括弧の入れ子まで膨らんでいた。細部を `references/formal-tlc.md`・`references/formal-calls.md` に分け、
目安を README に書いた。このテストは、その目安を機械で当て続ける。

見るもの（実物のファイルに当てる）:

1. **判定役の定義 1 つの文字数が、README の目安以下**——目安の値は `plugins/spec-loop/README.md` の行
   「判定役の定義（`agents/*.md`）は、毎回読む本体として 1 つ N 字まで」から読む（写さない）。全部の判定役に当てる。
2. **Formal Checker の定義と、そこから分けた 2 つの参照に、400 字を超える行が無い。**
3. **同じ 3 ファイルに Issue の経緯が無い**——語「パス目」が無く、1 文（`。` か改行まで）に Issue 番号（`#` と数字）は 1 つまで。
4. **同じ 3 ファイルで、括弧が入れ子にならない**——コードスパン（バッククォート）とコードブロックの外で、`（`・`(` の深さが 2 にならない。
   1 文に条件を重ねた形（括弧の中の括弧）の代わりに見る。1 文に条件が 1 つかは見ない（関門と人のレビューが読む）。
5. **定義の「読むもの」が、分けた参照を名指す**——`references/formal-tlc.md` の全部と、`references/formal-calls.md` の `##` の節の全部。
   見るのは「## 読むもの」の節の中だけで、本文のほかの場所（報告の形の表など）にある同じ指し先では通さない。

守らないもの:

- 行をまたぐもの。番号は 1 行の中の文ごとに数え、括弧の深さは行ごとに 0 に戻す——改行で続く文の番号や、行をまたいで開いた括弧の中の入れ子は見えない。
- 文の長さ・言い回し・決まりの中身。決まりが移す前と同じかは見ない（計画ファイルの対応の表と関門が見る）。
- 判定役が分けた参照を実際に読むか。指し先が在るかは `check-skill-pointers.py` が見る。
- ほかの指示文（スキルの `SKILL.md`・`references/` のほかのファイル）。

**変異テストを含む。** 実物の文面を 1 か所ずつ崩し（目安を超える本体・401 字の行・「パス目」・番号を 2 つ持つ文・入れ子の括弧・
読むものから消した節・README の目安の行を消す）、それぞれの検査が赤になることを確かめる。
境の陰性対照（ちょうど 400 字の行・コードスパンの中の括弧・別の文の番号）は赤にならないことも見る。

**このテストは実環境を書き換えない。** 読むだけで、崩した文面はメモリの中で作る。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "spec-loop"
README = PLUGIN / "README.md"
AGENTS = PLUGIN / "agents"
FORMAL = AGENTS / "formal-checker.md"
TLC = PLUGIN / "references" / "formal-tlc.md"
CALLS = PLUGIN / "references" / "formal-calls.md"

LINE_LIMIT = 400
LIMIT_LINE = re.compile(r"判定役の定義（`agents/\*\.md`）は、毎回読む本体として 1 つ ([0-9][0-9,]*) 字まで")
ISSUE = re.compile(r"#[0-9]+")
FENCE = re.compile(r"^(```|~~~)")

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  OK  {name}")
    else:
        print(f"  NG  {name}" + (f": {detail}" if detail else ""))
        failures.append(name)


def size_limit(readme: str) -> int | None:
    found = LIMIT_LINE.findall(readme)
    if len(found) != 1:
        return None
    return int(found[0].replace(",", ""))


def size_problems(text: str, limit: int) -> list[str]:
    return [f"{len(text)} 字（目安 {limit} 字）"] if len(text) > limit else []


def long_lines(text: str) -> list[str]:
    return [f"{i} 行目 {len(line)} 字" for i, line in enumerate(text.splitlines(), 1) if len(line) > LINE_LIMIT]


def prose_lines(text: str) -> list[tuple[int, str]]:
    """コードブロックの外の行を、コードスパンを空にして返す。"""
    out, inside = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line.lstrip()):
            inside = not inside
            continue
        if inside:
            continue
        out.append((i, re.sub(r"(`+)(.+?)\1", "", line)))
    return out


def history_problems(text: str) -> list[str]:
    problems = []
    for i, line in prose_lines(text):
        if "パス目" in line:
            problems.append(f"{i} 行目に「パス目」")
        for sentence in re.split(r"(?<=。)", line):
            numbers = set(ISSUE.findall(sentence))
            if len(numbers) > 1:
                problems.append(f"{i} 行目の 1 文に Issue 番号が {len(numbers)} つ: {sorted(numbers)}")
    return problems


def nesting_problems(text: str) -> list[str]:
    problems = []
    for i, line in prose_lines(text):
        depth = 0
        for ch in line:
            if ch in "（(":
                depth += 1
                if depth >= 2:
                    problems.append(f"{i} 行目で括弧が入れ子になる")
                    break
            elif ch in "）)":
                depth = max(0, depth - 1)
    return problems


def reading_section(agent: str) -> str:
    """定義の「## 読むもの」の節（次の ## の見出しの前まで）。無ければ空。"""
    m = re.search(r"^## 読むもの\n(.*?)(?=^## |\Z)", agent, re.M | re.S)
    return m.group(1) if m else ""


def reading_problems(agent_text: str, calls: str) -> list[str]:
    """「読むもの」の節の中だけを見る——本文のほかの場所（報告の形など）にある同じ指し先では通さない。"""
    problems = []
    agent = reading_section(agent_text)
    if not agent:
        problems.append("定義に「## 読むもの」の節が無い")
    if "`references/formal-tlc.md` の全部" not in agent:
        problems.append("読むものが references/formal-tlc.md を名指さない")
    sections = re.findall(r"^## (.+)$", calls, re.M)
    if not sections:
        problems.append("references/formal-calls.md に ## の節が無い")
    for name in sections:
        if f"`references/formal-calls.md` の「{name}」" not in agent:
            problems.append(f"読むものが references/formal-calls.md の「{name}」を名指さない")
    return problems


def all_problems(readme: str, agents: dict[str, str], formal: dict[str, str]) -> dict[str, list[str]]:
    """検査ごとの問題。agents は判定役の定義の名前 → 中身、formal は Formal Checker の 3 ファイルの名前 → 中身。"""
    limit = size_limit(readme)
    result: dict[str, list[str]] = {}
    result["目安の行"] = [] if limit is not None else ["README に目安の行がちょうど 1 本ない"]
    result["文字数"] = [f"{name}: {p}" for name, text in agents.items() for p in size_problems(text, limit or 0)] if limit else []
    result["400 字の行"] = [f"{name}: {p}" for name, text in formal.items() for p in long_lines(text)]
    result["経緯"] = [f"{name}: {p}" for name, text in formal.items() for p in history_problems(text)]
    result["括弧の入れ子"] = [f"{name}: {p}" for name, text in formal.items() for p in nesting_problems(text)]
    result["読むもの"] = reading_problems(formal["formal-checker.md"], formal["formal-calls.md"])
    return result


def main() -> int:
    readme = README.read_text(encoding="utf-8")
    agents = {p.name: p.read_text(encoding="utf-8") for p in sorted(AGENTS.glob("*.md"))}
    formal = {p.name: p.read_text(encoding="utf-8") for p in (FORMAL, TLC, CALLS)}

    print("実物")
    check("判定役の定義を読めた（全部に当てる）", bool(agents) and "formal-checker.md" in agents, str(sorted(agents)))
    limit = size_limit(readme)
    check("README の目安を読める", limit is not None)
    if limit is not None:
        for name, text in agents.items():
            check(f"{name} は {len(text)} 字（目安 {limit} 字）", len(text) <= limit)
    real = all_problems(readme, agents, formal)
    for name, problems in real.items():
        check(f"実物: {name}", not problems, "・".join(problems[:5]))

    print("\n変異テスト（崩した文面で、その検査が赤になる）")
    body = formal["formal-checker.md"]
    mutants: dict[str, tuple[str, str, dict[str, str], dict[str, str]]] = {
        "目安を超える本体": ("文字数", readme, {**agents, "formal-checker.md": body + "あ" * ((limit or 0) + 1 - len(body))}, formal),
        "ほかの判定役が目安を超える": ("文字数", readme, {**agents, "red-team.md": agents["red-team.md"] + "あ" * (limit or 0)}, formal),
        "README の目安の行を消す": ("目安の行", LIMIT_LINE.sub("", readme), agents, formal),
        "401 字の行（本体）": ("400 字の行", readme, agents, {**formal, "formal-checker.md": body + "\n" + "あ" * 401 + "\n"}),
        "401 字の行（TLC の参照）": ("400 字の行", readme, agents, {**formal, "formal-tlc.md": formal["formal-tlc.md"] + "\n" + "い" * 401 + "\n"}),
        "「パス目」の経緯": ("経緯", readme, agents, {**formal, "formal-calls.md": formal["formal-calls.md"] + "\n- #1339 の 2 パス目で足した。\n"}),
        "1 文に番号が 2 つ": ("経緯", readme, agents, {**formal, "formal-checker.md": body + "\n- 足した（#1044・#1178）。\n"}),
        "入れ子の括弧（全角）": ("括弧の入れ子", readme, agents, {**formal, "formal-checker.md": body + "\n- 値（版（設定）など）が変わる。\n"}),
        "入れ子の括弧（半角が中）": ("括弧の入れ子", readme, agents, {**formal, "formal-tlc.md": formal["formal-tlc.md"] + "\n- 値（版 (設定) など）が変わる。\n"}),
        "読むものから節を消す": ("読むもの", readme, agents, {**formal, "formal-checker.md": body.replace("`references/formal-calls.md` の「狭いパスで呼ばれたら」", "狭いパスの決まり")}),
        "読むものの表から、本文のほかにも指し先がある行を消す": ("読むもの", readme, agents, {**formal, "formal-checker.md": re.sub(r"\n\| コードから始めた対象を渡された \|[^\n]*", "", body, count=1)}),
        "読むものから TLC の参照を消す": ("読むもの", readme, agents, {**formal, "formal-checker.md": body.replace("`references/formal-tlc.md` の全部", "TLC の決まり")}),
        "参照に節を足して名指さない": ("読むもの", readme, agents, {**formal, "formal-calls.md": formal["formal-calls.md"] + "\n## 新しい呼ばれ方\n\n- 足した。\n"}),
    }
    for name, (kind, r, a, f) in mutants.items():
        changed = (r, a, f) != (readme, agents, formal)
        problems = all_problems(r, a, f)
        check(f"変異を当てた: {name}", changed)
        check(f"変異で赤: {name}（{kind}）", bool(problems[kind]), "崩しても問題が出ない")

    print("\n陰性対照（境と、数えないもの）")
    negatives = {
        "ちょうど 400 字の行": ("400 字の行", {**formal, "formal-checker.md": body + "\n" + "あ" * 400 + "\n"}),
        "コードスパンの中の括弧": ("括弧の入れ子", {**formal, "formal-checker.md": body + "\n- 形は（`( … ) &` で包まない）。\n"}),
        "別の文の番号": ("経緯", {**formal, "formal-checker.md": body + "\n- 足した（#1044）。直した（#1178）。\n"}),
        "コードブロックの中の「パス目」": ("経緯", {**formal, "formal-calls.md": formal["formal-calls.md"] + "\n```text\n2 パス目（#1・#2（x））\n```\n"}),
    }
    for name, (kind, f) in negatives.items():
        check(f"陰性対照: {name}（{kind}）", not all_problems(readme, agents, f)[kind], "・".join(all_problems(readme, agents, f)[kind]))

    if failures:
        print(f"\n{len(failures)} 件の失敗")
        return 1
    print("\n判定役の指示文の目安のテスト: すべて合格")
    return 0


if __name__ == "__main__":
    sys.exit(main())
