#!/usr/bin/env python3
"""版の中の差分（`spec-since.py`）を、機能ごとの Issue の状態で振り分け、「本文の作り直し」か「変更の Issue」の案を出す（#2088。親 #1963 の 5）。

usage: python3 spec-triage.py <正本の根> --since <基準コミット> [--to <commit>] --issues <gh issue list の出力> [--prs <gh pr list の出力>] [--ledger <cruise の台帳>] [--json]
       python3 scaffold.py --repo <正本の根> --since <基準コミット> [--to <commit>] --issues <…> [--prs <…>] [--ledger <…>] [--json]   （同じもの）

仕様レビューを抜けるのを待たずに開発を始めた案件で、収束した仕様（`--to`。無ければ作業ツリー）と基準コミットの差を、**同じ機能の Issue がいまどの状態か**で振り分ける。
**読むだけ**——Issue も本文も台帳も書かず、`gh` も呼ばない（入力は決まった 1 行で取った JSON。下）。登録・上書き・閉じるかは利用者が決める。
**決まりの正は `references/handoff-issue.md` の「差分の振り分け（--since と --issues）」である**（このプラグインの中にある）。

入力（`gh` を呼ばず、決まった 1 行で取る）:

```bash
gh issue list --repo <開発のリポジトリ> --state all --limit 1000 --json number,title,state,stateReason,body > issues.json
gh pr list    --repo <開発のリポジトリ> --state all --limit 1000 --json number,title,state,mergedAt,body,closingIssuesReferences > prs.json   # 任意
```

- 差は `spec-since.py` の `compare`（機能ごとのテストケースの追加・変更・撤去と、回答が変わった Q&A の行の機能）。機能単位で突き合わせられないもの（`unmatched`）は**振り分けず**名指しして 3。
- **機能の Issue** は、本文に機能の印（`<!-- spec-loop-feature: <id> -->`。scaffold の本文・旗 `--draft` の草案・手で起こした Issue のどれも。まとめた本文は機能の部分）を持つもの。
  確認の Issue（`cruise-decision`・題 `要確認: `）と、`NOT_PLANNED`・`DUPLICATE` で閉じたもの・台帳が `dropped` の行は数えない。複数あれば**番号の最も大きいもの**（最後に起こした Issue）で状態を決める。
- **Issue の状態**（その Issue 1 件の）: **周の途中** = 台帳が `impl`・`gate`・`pr`・`blocked`・`await`、または Issue に書いた PR（`Fixes`・`Closes`・`Resolves`・`Refs` の後の `#番号`、PR の `closingIssuesReferences`）が開いている／
  **マージ済み** = 台帳が `merged`・`merged_unverified`、または書いた PR がマージされた、または Issue が閉じている（完了）／**まだ着手していない** = それ以外（開いていて PR も台帳の着手も無い）。**周の途中を先に読む**（前の PR がマージ済みでも、次の変更が進んでいれば周の途中）。
- **振り分け**（機能ごと。差のある機能と、回答が変わった Q&A を根拠にする機能）:

| 機能の Issue が | 取る手（`action`） |
| --- | --- |
| まだ着手していない | `rebuild`——本文を新しい基準コミットで作り直す（新しい Issue は立てない）。撤去された機能は `withdraw`（作るものが無い。閉じるかは利用者が決める） |
| 周の途中 | `change-after-cycle`——その周はいまの受入基準で終え、差分を次の「変更」の Issue にする |
| マージ済み | `change`——差分だけの「変更」の Issue を立てる（追加・変更のケース、撤去したケースのテストを消すこと、変わらないケースは回帰として緑のまま。**機能が撤去されたなら、機能とテストを消す撤去の変更の Issue**） |
| 無い（登録していない） | `register`——scaffold で登録する（`rebuild-scope.py --registered` の引きに従う）。撤去された機能は `none` |
| 基準コミットが既に `--to` の commit | `none`——作り直し済み |

  **手で起こした本文を `rebuild` と読んだときは、scaffold の本文で上書きすると受入基準が変わると添える**（利用者が決める）。**台帳の `blocked` は周の途中と読む**（着手前に `blocked` で足した行も）。
  **差が回答だけ**（ケースの差が無く、Q&A の回答が変わった）の機能も同じ振り分けで、理由に回答が変わった No を添える（本文の `## Q&A の回答` が古い）。
  **変更の Issue の本文の案**（`change`・`change-after-cycle`）は、機能の印と手で起こした印（`<!-- spec-loop-hand: <`--to` の SHA 40 桁> -->`。作業ツリーなら commit してから——印を付けない）を持つ**手で起こす本文の案**——
  scaffold の本文ではない（handoff の印・指紋・Red テストを持たない）。立てる前に利用者が受入基準を足す。**作り直し（`rebuild`）の本文は scaffold が作る**（このスクリプトは作らない）。
- **出力**: 既定は読める文章（振り分けの後ろに `spec-since.py` の差を添える）。`--json` は 1 つの JSON（`since`・`to`・`since_sha`・`to_sha`・`plan`・`unmatched`・`unattached`・`qa`。`plan` は下）。
- **終了コード**: 0 振り分けを出した／3 振り分けを出したが機能単位で突き合わせられないものがある（人が見る）／2 判定していない（入力が読めない・形が違う・`spec-since.py` が判定していない・引数の誤り）。

## JSON の `plan`

`{"feature", "title", "status": "add" | "remove" | "same", "action", "state": "none" | "not-started" | "in-cycle" | "merged", "issues": [{"number", "title", "state"（振り分けの状態。`not-started`・`in-cycle`・`merged`）, "issue_state"（GitHub の `OPEN`・`CLOSED`）, "kind", "base"}], "latest", "cases": {"added", "changed", "removed"}, "qa": [No...], "note", "draft"}`。
`draft` は `{"title", "body"}`（`change`・`change-after-cycle` のとき）か `null`。`latest` は状態を決めた Issue の番号（無ければ `null`）。

## cruise の台帳に入れる口

**新しい口は足さない**——既存の `ledger.py` で足りる。`rebuild` は行が既に台帳にあり（台帳は本文を持たない）、本文を作り直しても行は `todo` のまま回る。
`change`・`change-after-cycle` の変更の Issue は、登録した後に `ledger.py add <名前> <新しい番号> --deps <元の Issue の番号> --origin "#<元の Issue> 差分の振り分け" --title <題>` で足す（周の途中の課題の行と同じ扱い。
足せる件数の上限・世代の扱いは dev-loop の `references/found-lines.md`・`ledger.py` の docstring を正とする）。上限に達したら、変更の Issue を子にした新しい親 Issue のチェックリストを作って別の cruise にする。

## 守らないこと

- **Issue の本文の中身が機能の仕様と合っているか**は見ない（機能の印の行だけ）。**PR の本文の `Fixes` が正しいか**も見ない。
- **台帳が無ければ、Issue と PR だけで決める**——台帳のほうが新しいことがある（`impl` の周が PR を出す前）。cruise で回しているなら `--ledger` を渡す。
- **機能のオブジェクトの変更・連携先・土台は見ない**（`spec-since.py` と同じ）。
- **変更の Issue を立てない・台帳に足さない・本文を上書きしない**。案を出すだけ。
- **入力のキー**: Issue は `state`（閉じていれば `stateReason` も）、PR は `state` を取る（無ければ 2——黙って誤った状態に読まない）。**中間表現が無い時点があれば（`no-ir`）振り分けない**（機能に分けられず、まだ在る機能が決まらない）。
- **`--limit 1000` を超えた Issue は見えない**——古い機能の Issue が無いと読んで `register` になる。取り方の `--limit` を Issue の数より大きくする。
- **同じ機能に複数の Issue があるとき**は最新の 1 件で決める（古い Issue の状態は `issues` に並べるだけ）。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXIT_OK, EXIT_UNMATCHED, EXIT_UNKNOWN = 0, 3, 2


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ss = _load("spec_since", "spec-since.py")
rs = _load("rebuild_scope", "rebuild-scope.py")
scaffold = rs.scaffold

REGISTER, REBUILD, WITHDRAW, CHANGE, CHANGE_NEXT, NONE = "register", "rebuild", "withdraw", "change", "change-after-cycle", "none"
NOT_STARTED, IN_CYCLE, MERGED, NO_ISSUE = "not-started", "in-cycle", "merged", "none"
NOT_DONE = ("NOT_PLANNED", "DUPLICATE")  # 閉じた理由が、作業をしていないもの
IN_CYCLE_LEDGER = {"impl", "gate", "pr", "blocked", "await"}
MERGED_LEDGER = {"merged", "merged_unverified"}
REF = re.compile(r"(?i)\b(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?|refs?)\s*:?\s+#([1-9][0-9]*)\b")
SHA = re.compile(r"[0-9a-f]{40}")


class Stop(Exception):
    """判定していない（終了コード 2）。"""


def read_json_list(path: Path, what: str) -> list:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Stop(f"{path}: 読めない（{exc.__class__.__name__}: {exc}）") from None
    if not isinstance(data, list):
        raise Stop(f"{path}: {what}の配列でない")
    return data


def read_prs(path: Path) -> list[dict]:
    data = read_json_list(path, "PR")
    for index, pr in enumerate(data):
        refs = pr.get("closingIssuesReferences", []) if isinstance(pr, dict) else None
        if not (isinstance(pr, dict) and type(pr.get("number")) is int and isinstance(pr.get("state"), str) and isinstance(pr.get("body") or "", str)
                and isinstance(refs, list) and all(isinstance(r, dict) and type(r.get("number")) is int for r in refs)):
            raise Stop(f"{path}: {index} 番目が PR の形でない（number・state・body を取る。--json number,title,state,mergedAt,body,closingIssuesReferences）")
    return data


def read_ledger(path: Path) -> dict[int, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Stop(f"{path}: 読めない（{exc.__class__.__name__}: {exc}）") from None
    rows = data.get("issues") if isinstance(data, dict) else None
    if not (isinstance(rows, list) and all(isinstance(r, dict) and type(r.get("number")) is int and isinstance(r.get("state"), str) for r in rows)):
        raise Stop(f"{path}: cruise の台帳の形でない（issues の各行に number と state。ledger.py の台帳を渡す）")
    return {r["number"]: r["state"] for r in rows}


def pr_refs(prs: list[dict]) -> dict[int, list[dict]]:
    """Issue の番号 → その Issue を指す PR（`closingIssuesReferences` と本文の `Fixes #N` などの行）。"""
    out: dict[int, list[dict]] = {}
    for pr in prs:
        numbers = {r["number"] for r in pr.get("closingIssuesReferences", [])}
        numbers |= {int(n) for n in REF.findall(pr.get("body") or "")}
        for number in numbers:
            out.setdefault(number, []).append(pr)
    return out


def merged_pr(pr: dict) -> bool:
    return pr.get("state") == "MERGED" or bool(pr.get("mergedAt"))


def issue_state(issue: dict, refs: dict[int, list[dict]], ledger: dict[int, str]) -> str:
    """Issue 1 件の状態。周の途中を先に読む（前の PR がマージ済みでも、次の変更が進んでいれば周の途中）。"""
    number = issue["number"]
    mine = refs.get(number, [])
    if ledger.get(number) in IN_CYCLE_LEDGER or any(pr.get("state") == "OPEN" for pr in mine):
        return IN_CYCLE
    if ledger.get(number) in MERGED_LEDGER or any(merged_pr(pr) for pr in mine) or issue.get("state") == "CLOSED":
        return MERGED
    return NOT_STARTED


def hits_for(fid: str, issues: list[dict], refs: dict[int, list[dict]], ledger: dict[int, str]) -> list[dict]:
    marker = scaffold.FEATURE_MARKER.format(fid)
    out = []
    for issue in sorted(issues, key=lambda i: i["number"]):
        if rs.is_decision(issue) or (issue.get("state") == "CLOSED" and issue.get("stateReason") in NOT_DONE) or ledger.get(issue["number"]) == "dropped":
            continue
        part = rs.part_with(issue["body"], marker)
        if part is None:
            continue
        stripped = "\n".join(l.strip() for l in issue["body"].splitlines())
        found = rs.HAND.search(stripped)
        spec = rs.section(part, scaffold.SECTIONS[0])
        drafted = rs.BASE.search(spec)
        base = found.group(1) if found else (drafted.group(1).strip("`") if drafted and SHA.fullmatch(drafted.group(1).strip("`")) else None)
        out.append({"number": issue["number"], "title": issue["title"], "state": issue_state(issue, refs, ledger),
                    "issue_state": issue.get("state") or "状態不明", "kind": rs.hit_kind(issue["body"], part), "base": base})
    return out


def draft_for(fid: str, title: str, cases: dict, qa_nos: list[str], latest: dict, since_sha: str, to_sha: str | None, removed: bool, since8: str) -> dict:
    """変更の Issue の本文の案（手で起こす本文。scaffold の本文ではない）。"""
    to8 = to_sha[:8] if to_sha else "作業ツリー"
    lines = [f"<!-- spec-triage: 変更の Issue の案 -->", scaffold.FEATURE_MARKER.format(fid)]
    if to_sha:
        lines.append(scaffold.HAND_MARKER.format(to_sha))
    lines += ["", f"## 仕様", "", f"- 機能: `{fid}` {title}".rstrip(),
              f"- 基準コミット: `{to_sha}`" if to_sha else "- 基準コミット: （作業ツリー——commit してから、その SHA を印と、この行に書く）",
              f"- 前の基準コミット: `{since_sha}`", f"- 変更の元: #{latest['number']} {latest['title']}", "", "## 受入基準", ""]
    for key, text in (("added", "追加したケース"), ("changed", "変えたケース")):
        if cases.get(key):
            lines.append(f"- [ ] {text}（{'・'.join(cases[key])}）を、基準コミット {to8} の仕様の行のとおりに満たす（Red テストを足す・直す）")
    if cases.get("removed"):
        lines.append(f"- [ ] 撤去したケース（{'・'.join(cases['removed'])}）のテストを消す")
    if removed:
        lines.append(f"- [ ] 機能 `{fid}` を撤去する（実装・契約・テスト）")
    if not removed:
        lines.append("- [ ] 変わらないケースは回帰として緑のまま")
    if qa_nos:
        lines.append(f"- [ ] 回答が変わった Q&A（{'・'.join(qa_nos)}）の回答のとおり、本文の `## Q&A の回答` と実装を合わせる")
    suffix = "撤去" if removed else "変更"
    return {"title": f"{fid} {title}: {suffix}（{since8} → {to8}）".replace("  ", " "), "body": "\n".join(lines) + "\n"}


def triage(result: dict, since_sha: str, to_sha: str | None, issues: list[dict], prs: list[dict], ledger: dict[int, str]) -> list[dict]:
    refs = pr_refs(prs)
    involved = {fid for u in result["unmatched"] for fid in u["base"] + u["now"]}
    by_id = {f["id"]: f for f in result["features"]}
    qa_by_feature: dict[str, list[str]] = {}
    for row in result["qa"]:
        for fid in row["features"]:
            qa_by_feature.setdefault(fid, []).append(row["no"])
    if any(u["kind"] == "no-ir" for u in result["unmatched"]):
        return []  # 機能に分けられない時点がある——どの機能がまだ在るかが決まらないので、振り分けない
    plan = []
    for fid in sorted(set(by_id) | set(qa_by_feature)):
        if fid in involved:
            continue
        feature = by_id.get(fid)
        status = feature["status"] if feature else "same"
        title = feature["title"] if feature else ""
        cases = feature["cases"] if feature else {"added": [], "changed": [], "removed": []}
        qa_nos = sorted(set(qa_by_feature.get(fid, [])))
        hits = hits_for(fid, issues, refs, ledger)
        latest = hits[-1] if hits else None
        state = latest["state"] if latest else NO_ISSUE
        title = title or (latest["title"] if latest else "")
        draft, note = None, ""
        removed = status == "remove"
        if latest is None:
            action = NONE if removed else REGISTER
            note = "作ったものが無いので撤去も要らない" if removed else "同じ機能の Issue が無い——scaffold で登録する（`rebuild-scope.py --registered` で二重を確かめる）"
        elif to_sha and latest["base"] == to_sha:
            action, note = NONE, f"基準コミットが既に `--to` の commit（{to_sha[:8]}）——作り直し済み"
        elif state == NOT_STARTED:
            action = WITHDRAW if removed else REBUILD
            note = ("機能が撤去された——作るものが無い（Issue を閉じるかは利用者が決める）" if removed
                    else "まだ着手していない——本文を新しい基準コミットで作り直す（新しい Issue は立てない。作り直しの本文は scaffold が作る）")
        elif state == IN_CYCLE:
            action = CHANGE_NEXT
            note = "周の途中——その周はいまの受入基準で終え、差分を次の「変更」の Issue にする"
        else:
            action = CHANGE
            note = ("マージ済み——機能が撤去された。撤去の「変更」の Issue を立てる（機能と、撤去したケースのテストを消す）" if removed
                    else "マージ済み——差分だけの「変更」の Issue を立てる（変わらないケースは回帰として緑のまま）")
        if action in (CHANGE, CHANGE_NEXT):
            draft = draft_for(fid, title, cases, qa_nos, latest, since_sha, to_sha, removed, since_sha[:8])
        if action == REBUILD and not latest["kind"].startswith(("scaffold", "旗で作った")):
            note += "。ただし手で起こした本文（変更の Issue の案から立てたものを含む）は、scaffold の本文で上書きすると受入基準が変わる——手で直すか上書きするかは利用者が決める"
        if qa_nos and not any(cases.values()) and action != NONE:
            note += f"（ケースの差は無い。回答が変わった {'・'.join(qa_nos)} だけ）"
        if status == "add" and latest is not None and action != NONE:
            note += "（新しい機能に既に Issue がある——利用者が確かめる）"
        plan.append({"feature": fid, "title": title, "status": status, "action": action, "state": state,
                     "issues": [{k: h[k] for k in ("number", "title", "issue_state", "kind", "base")} | {"state": h["state"]} for h in hits],
                     "latest": latest["number"] if latest else None, "cases": cases, "qa": qa_nos, "note": note, "draft": draft})
    return plan


def render(plan: list[dict], data: dict) -> list[str]:
    count: dict[str, int] = {}
    for p in plan:
        count[p["action"]] = count.get(p["action"], 0) + 1
    names = {REBUILD: "本文の作り直し", CHANGE: "変更の Issue", CHANGE_NEXT: "次の変更の Issue（周の途中）", REGISTER: "登録", WITHDRAW: "撤去（閉じるか）", NONE: "何もしない"}
    lines = [f"差分の振り分け（基準コミット {data['since']} → {data['to']}）: " + ("・".join(f"{names[a]} {count[a]} 件" for a in names if a in count) or "振り分ける機能は無い")]
    for p in plan:
        cases = "・".join(f"{label} {'・'.join(p['cases'][key])}" for key, label in (("added", "追加"), ("changed", "変更"), ("removed", "撤去")) if p["cases"][key])
        who = f"（Issue {'・'.join('#' + str(i['number']) + ' ' + i['kind'] for i in p['issues'])}。最新 #{p['latest']}）" if p["issues"] else ""
        lines.append(f"- {p['feature']} {p['title']}: {names[p['action']]}——{p['note']}{who}" + (f"。ケース: {cases}" if cases else ""))
        if p["draft"]:
            lines.append(f"  変更の Issue の案: 題 `{p['draft']['title']}`（本文は --json の draft）")
    return lines


def full_sha(root: Path, ref: str) -> str:
    top = Path(ss.git_text(root, "rev-parse", "--show-toplevel").strip())
    proc = ss.git(top, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return proc.stdout.decode().strip() if proc.returncode == 0 else ""


def run(root: Path, since: str, to: str | None, issues_path: Path, prs_path: Path | None, ledger_path: Path | None, as_json: bool) -> int:
    try:
        issues = rs.read_issues(issues_path)
    except rs.Bad as exc:
        raise Stop(str(exc)) from None
    for index, one in enumerate(issues):
        if not isinstance(one.get("state"), str) or (one["state"] == "CLOSED" and "stateReason" not in one):
            raise Stop(f"{issues_path}: {index} 番目に state（閉じた Issue は stateReason も）が無い（--json number,title,state,stateReason,body で取る）")
    prs = read_prs(prs_path) if prs_path else []
    ledger = read_ledger(ledger_path) if ledger_path else {}
    before, now, base_label, to_label = ss.resolve_sides(root, since, to)
    result = ss.compare(before, now)
    since_sha = full_sha(root, since)
    to_sha = full_sha(root, to) if to is not None else None
    plan = triage(result, since_sha, to_sha, issues, prs, ledger)
    data = {"since": base_label, "to": to_label, "since_sha": since_sha, "to_sha": to_sha}
    if as_json:
        print(json.dumps({**data, "plan": plan, "unmatched": result["unmatched"], "unattached": result["unattached"], "qa": result["qa"]}, ensure_ascii=False, indent=2))
    else:
        for line in render(plan, data):
            print(line)
        print("---")
        for line in ss.render(result, base_label, to_label):
            print(line)
    return EXIT_UNMATCHED if result["unmatched"] else EXIT_OK


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("root")
    parser.add_argument("--since", required=True)
    parser.add_argument("--to")
    parser.add_argument("--issues", required=True)
    parser.add_argument("--prs")
    parser.add_argument("--ledger")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else EXIT_UNKNOWN
    try:
        return run(Path(args.root), args.since, args.to, Path(args.issues), Path(args.prs) if args.prs else None,
                   Path(args.ledger) if args.ledger else None, args.json)
    except (Stop, ss.Stop) as exc:
        print(f"{exc}。判定していない", file=sys.stderr)
        return EXIT_UNKNOWN


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:  # 想定外の例外も「判定していない」（2）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(exc).__name__}: {exc}）。判定していない", file=sys.stderr)
        sys.exit(2)
