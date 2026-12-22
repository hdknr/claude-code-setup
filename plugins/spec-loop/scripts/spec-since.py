#!/usr/bin/env python3
"""版の中の 2 つの commit の仕様を、機能ごとのテストケースの追加・変更・撤去と、回答が変わった Q&A の行に分けて出す（#2086。親 #1963 の 3）。

usage: python3 spec-since.py <正本の根> --since <基準コミット> [--to <commit>] [--json]
       python3 scaffold.py --repo <正本の根> --since <基準コミット> [--to <commit>] [--json]   （同じもの。`scaffold.py` の読むだけのモード）

仕様レビューを抜けるのを待たずに開発を始めた案件では、開発に渡した時点（基準コミット）の仕様と、収束した仕様（`--to`。無ければ作業ツリー）が、**同じ版の中で**違う。
`scaffold.py` の追加・変更・削除は版と版の比較で、同じ版の 2 つの commit は比べられない——これが、その差分を人に見せる道具である。
**読むだけ**——正本・履歴・一時ディレクトリの外に何も書かず、Issue も作らない。Issue の状態による振り分け（本文の作り直しか変更の Issue か）は #2088 が、この出力（`--json`）を読んで決める。

**決まりの正は `references/handoff-issue.md` の「版の中の差分（--since）」である**（このプラグインの中にある）。

- **2 つの時点の全体**: 基準コミット（と `--to` の commit）の正本のディレクトリ（`merge-versions.py` の `canon_dir`）を一時ディレクトリに取り出し、`merge-versions.py` の `merge` で版を重ねたもの。
  `--to` が無ければ作業ツリーの正本のディレクトリ（commit していない変更を含む）。基準と同じ commit を渡せば差分は無い。
- **テストケース**: 重ねた全体の仕様のテストケースの表の行（番号 → 行の原文。数え方は `check-spec-exit.py` の `case_rows`——条件 1・`check-case-reuse.py` と同じ。読み込む、写さない）。
  **番号で突き合わせる**——番号が基準に無ければ追加・`--to` に無ければ撤去・両方にあって行が（空白を畳んで）違えば変更。同じ番号を使い回さない決まりは `check-case-reuse.py` が見る。
- **機能ごと**: 中間表現（`spec/spec_ir.json`）の機能の `id` で分ける。**ケースの持ち主**は、機能のケースの `ref`・決定表（`tables`）の行の `ref`・`acceptance` に並べた行の先頭の番号
  （`scaffold.py` の内訳と同じ結び方）。**機能の `id` で両側を突き合わせる**。
- **Q&A**: 共有の表と内部の表の行を No で比べ、`回答` の列が違う行（回答が変わった・付いた・消えた。`未回答` と空は回答が無い）を出し、**その行を根拠にする（`qa` に挙げる）機能とケース**を両側の中間表現から引く。
- **機能単位で突き合わせられないもの**は、自動で分けずに名指しする（`unmatched`）: ケースの持ち主が機能の間で移った（**分かれた・まとまった・組み替わった**。ケースごとに持ち主を比べる）・
  同じ `id` で題（`title`）が変わった・`id` が違うが題が同じ機能が撤去と追加に出た・どちらかの時点に中間表現が無い／読めない（機能に分けられない）。
  **これらの機能は、機能ごとの追加・変更・撤去に出さない**（ケースの追加・変更・撤去は、突き合わせられない理由の下に番号だけを添える）。
- **機能に結べないケース**（`unattached`）: 追加・変更・撤去のうち、中間表現のどの機能にも結ばれていないもの（中間表現が仕様より古いか、仕様のケースを Red テストにも受入基準にもしていない）。名指しするだけで、終了コードには数えない。
- **出力**: 既定は読める文章。`--json` は 1 つの JSON（`since`・`to`・`features`・`unmatched`・`unattached`・`qa`。キーと値は下の「JSON」）。
- **終了コード**: 0 差分を出した（機能単位で突き合わせられないものは無い）／3 差分を出したが機能単位で突き合わせられないものがある（人が見る）／
  2 判定していない（git でない・基準コミットが無い・正本のディレクトリが無い・どちらかの時点の版を重ねられない・引数の誤り）。

## JSON

`{"since": "<基準の SHA>", "to": "<SHA か 作業ツリー>", "features": [...], "unmatched": [...], "unattached": [...], "qa": [...]}`

- `features`: `{"id", "title", "status": "add" | "remove" | "same", "cases": {"added": [番号...], "changed": [...], "removed": [...]}}`。
  `add` は `--to` にだけ在る機能、`remove` は基準にだけ在る機能、`same` は両方に在り、ケースに差のあるもの（差の無い機能は載せない）。題は `--to` の題（`remove` は基準の題）。
- `unmatched`: `{"kind": "reorganized" | "retitled" | "renamed-id" | "no-ir", "label": "分かれた" など, "base": [機能の id...], "now": [...], "numbers": {"added": [...], "changed": [...], "removed": [...], "moved": [...]}, "reason": "<1 行>"}`。
- `unattached`: `{"number", "status": "added" | "changed" | "removed", "file", "line"}`。
- `qa`: `{"no", "change": "changed" | "answered" | "cleared", "before", "after", "features": [機能の id...], "cases": ["<ケースの id>（<ref>）"...]}`。

## 守らないこと

- **機能のオブジェクトの変更**（入出力の型・エンドポイント・`acceptance` の並びなど）は見ない——テストケースの表の差と Q&A の回答だけを見る。
  機能の定義の変更は、版と版の比較（`scaffold.py` の追加・変更・削除）が見る。
- **連携先（`partners`）・土台の本文は見ない**——機能の差分だけ。
- **持ち主の結びは中間表現を信じる**——`ref` が仕様に無い番号を指していても、仕様のケースに無い番号は数えない。中間表現が仕様より古いかは、`scaffold.py` の内訳（どちらにも無いケース）が見る。
- **同じ番号を使い回したものは「変更」に見える**——`check-case-reuse.py` が履歴で見る。
- **`--first-parent` などの履歴の歩きはしない**——2 つの時点を直に比べる（間の commit は見ない）。
- **回答の中身の意味は比べない**——`回答` の列を空白を畳んだ文字列で比べる（選択肢のラベルでの比べは `rework-metrics.py`）。
- **何も書かない**（正本・履歴・一時ディレクトリの外）。
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXIT_OK, EXIT_UNMATCHED, EXIT_UNKNOWN = 0, 3, 2
SPEC_DIR = "spec"
IR_PATH = "spec/spec_ir.json"
QA_PATH = "shared/qa.csv"
WORKTREE = "作業ツリー"
NO_ANSWER = ("", "未回答")


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mv = _load("merge_versions", "merge-versions.py")
se = _load("check_spec_exit", "check-spec-exit.py")
qa = se.pptx.qa


class Stop(Exception):
    """判定していない（終了コード 2）。"""


def git(top: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(top), *args], capture_output=True)


def git_text(top: Path, *args: str) -> str:
    proc = git(top, *args)
    if proc.returncode != 0:
        raise Stop(f"git {' '.join(args)} が失敗した: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace")


def normal(text: str) -> str:
    return " ".join(text.split())


def number_of(text: str) -> str:
    return unicodedata.normalize("NFKC", text).strip()


def whole_from_tree(top: Path, tree: str, what: str) -> dict[str, bytes]:
    """`tree`（`<commit>:<正本のディレクトリのパス>`）の時点の、版を重ねた全体（根からのパス → バイト）。"""
    if git(top, "cat-file", "-e", tree).returncode != 0:
        raise Stop(f"{what} の時点に正本のディレクトリが無い")
    proc = git(top, "archive", "--format=tar", tree)
    if proc.returncode != 0:
        raise Stop(f"{what} の時点の正本を取り出せない: {proc.stderr.decode('utf-8', 'replace').strip()}")
    work = Path(tempfile.mkdtemp(prefix="spec-since-"))
    try:
        docs = work / "docs"
        docs.mkdir()
        try:
            with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as tar:
                try:
                    tar.extractall(docs, filter="data")
                except TypeError:  # filter を持たない古い Python（git archive の出力なので中身は信頼できる）
                    tar.extractall(docs)
        except tarfile.TarError as exc:
            raise Stop(f"{what} の時点の正本を展開できない（{exc}）") from None
        return merged(docs, what)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def merged(docs: Path, what: str) -> dict[str, bytes]:
    try:
        problems, _, _, whole = mv.merge(docs)
    except mv.Unreadable as exc:
        raise Stop(f"{what} の時点の版を重ねられない: {exc}") from None
    if problems:
        raise Stop(f"{what} の時点の版を重ねられない:\n" + "\n".join(f"  {p}" for p in problems))
    return whole


class Side:
    """1 つの時点の、仕様のテストケースと中間表現と Q&A。"""

    def __init__(self, name: str, whole: dict[str, bytes]) -> None:
        self.name = name
        self.cases: dict[str, tuple[str, int, str]] = {}  # 番号 → (ファイル, 行番号, 空白を畳んだ行)
        for rel in sorted(whole):
            parts = rel.split("/")
            if parts[0] != SPEC_DIR or not rel.endswith(".md") or any(p.startswith(".") for p in parts[1:]) or mv.is_formal(rel):
                continue
            try:
                text = whole[rel].decode("utf-8-sig")
            except UnicodeDecodeError:
                continue
            for line, number, row in se.case_rows(text):
                self.cases.setdefault(number, (rel, line, normal(row)))
        self.ir, self.ir_problem = self.read_ir(whole.get(IR_PATH))
        self.features: dict[str, dict] = {}
        if self.ir is not None:
            self.features = {f["id"]: f for f in self.ir["features"]}
        self.owners = self.owners_of(self.ir)
        self.answers = self.read_qa(whole)

    @staticmethod
    def read_ir(raw: bytes | None) -> tuple[dict | None, str | None]:
        if raw is None:
            return None, "中間表現（spec/spec_ir.json）が無い"
        try:
            ir = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None, "中間表現を読めない"
        feats = ir.get("features") if isinstance(ir, dict) else None
        if not isinstance(feats, list) or not all(isinstance(f, dict) and isinstance(f.get("id"), str) for f in feats):
            return None, "中間表現の機能の形が読めない"
        return ir, None

    def owners_of(self, ir: dict | None) -> dict[str, list[str]]:
        """番号 → それを結んだ機能の id の並び（`scaffold.py` の内訳と同じ結び方）。"""
        owners: dict[str, set[str]] = {}
        if ir is None:
            return {}
        by_row: dict[str, list[str]] = {}
        for number, (_, _, row) in self.cases.items():
            by_row.setdefault(row, []).append(number)
        for feature in ir["features"]:
            fid = feature["id"]
            refs = [c.get("ref") for c in feature.get("cases", []) if isinstance(c, dict)]
            for table in feature.get("tables", []) or []:
                refs += [r.get("ref") for r in table.get("rules", []) if isinstance(r, dict)] if isinstance(table, dict) else []
            for ref in refs:
                if isinstance(ref, str):
                    owners.setdefault(number_of(ref), set()).add(fid)
            for text in feature.get("acceptance", []) or []:
                if isinstance(text, str):
                    for number in by_row.get(normal(text), []):
                        owners.setdefault(number, set()).add(fid)
        return {number: sorted(ids) for number, ids in owners.items()}

    @staticmethod
    def read_qa(whole: dict[str, bytes]) -> dict[str, str]:
        """Q&A の No → 回答（空白を畳む）。共有の表と内部の表。"""
        answers: dict[str, str] = {}
        for path in (QA_PATH, mv.INTERNAL_QA_PATH):
            raw = whole.get(path)
            if raw is None:
                continue
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                continue
            reader = csv.reader(io.StringIO(text, newline=""))
            if next(reader, None) is None:
                continue
            for fields in reader:
                if any(f.strip() for f in fields):
                    row = dict(zip(qa.COLUMNS, fields))
                    answers[row["No"].strip()] = normal(row.get("回答", ""))
        return answers

    def cited(self, no: str) -> tuple[list[str], list[str]]:
        """Q&A の No を `qa` に挙げる機能の id と、ケースの `<id>（<ref>）`。"""
        features: set[str] = set()
        cases: set[str] = set()
        if self.ir is None:
            return [], []
        for feature in self.ir["features"]:
            if no in (feature.get("qa") or []):
                features.add(feature["id"])
            for case in feature.get("cases", []) or []:
                if isinstance(case, dict) and no in (case.get("qa") or []):
                    cases.add(case.get("id", "?") + (f"（{case['ref']}）" if isinstance(case.get("ref"), str) else ""))
            for table in feature.get("tables", []) or []:
                for rule in table.get("rules", []) if isinstance(table, dict) else []:
                    if isinstance(rule, dict) and no in (rule.get("qa") or []):
                        cases.add(f"{feature['id']} の決定表 {rule.get('ref', '?')}")
        return sorted(features), sorted(cases)


def status_of(before: Side, now: Side) -> dict[str, str]:
    """番号 → added / changed / removed（差のある番号だけ）。"""
    found = {}
    for number in sorted(set(before.cases) | set(now.cases)):
        if number not in before.cases:
            found[number] = "added"
        elif number not in now.cases:
            found[number] = "removed"
        elif before.cases[number][2] != now.cases[number][2]:
            found[number] = "changed"
    return found


def groups_of(pairs: list[tuple[set[str], set[str], str]]) -> list[tuple[set[str], set[str], list[str]]]:
    """(基準の持ち主, 今の持ち主, 番号) を、持ち主が重なるもの同士でまとめる。"""
    groups: list[tuple[set[str], set[str], list[str]]] = []
    for gone, came, number in pairs:
        merged_base, merged_now, numbers = set(gone), set(came), [number]
        rest = []
        for g_base, g_now, g_numbers in groups:
            if (g_base | g_now) & (merged_base | merged_now):
                merged_base |= g_base
                merged_now |= g_now
                numbers += g_numbers
            else:
                rest.append((g_base, g_now, g_numbers))
        groups = rest + [(merged_base, merged_now, numbers)]
    return groups


def compare(before: Side, now: Side) -> dict:
    status = status_of(before, now)
    result = {"features": [], "unmatched": [], "unattached": [], "qa": []}
    unmatched = result["unmatched"]

    def numbers_of(ids: set[str], among: dict[str, str] | None = None) -> dict[str, list[str]]:
        out = {"added": [], "changed": [], "removed": [], "moved": []}
        for number, kind in sorted((among if among is not None else status).items()):
            owners = set(before.owners.get(number, [])) | set(now.owners.get(number, []))
            if owners & ids:
                out[kind].append(number)
        return out

    if before.ir is None or now.ir is None:
        why = "・".join(f"{side.name}: {side.ir_problem}" for side in (before, now) if side.ir is None)
        unmatched.append({"kind": "no-ir", "label": "機能に分けられない", "base": [], "now": [],
                          "numbers": {"added": [n for n, k in status.items() if k == "added"], "changed": [n for n, k in status.items() if k == "changed"],
                                      "removed": [n for n, k in status.items() if k == "removed"], "moved": []},
                          "reason": f"機能単位で突き合わせられない（{why}）"})
    else:
        # ケースの持ち主が機能の間で移った——分かれた・まとまった・組み替わった
        moved = []
        for number in sorted(set(before.cases) & set(now.cases)):
            was, is_ = set(before.owners.get(number, [])), set(now.owners.get(number, []))
            if was and is_ and was != is_:
                moved.append((was - is_, is_ - was, number))
        involved: set[str] = set()
        for gone, came, numbers in groups_of(moved):
            involved |= gone | came
            # 持ち主が移った機能の、基準と今での数で言い分ける（1 つが 2 つ以上に・2 つ以上が 1 つに）
            was = {f for f in gone | came if f in before.features}
            is_ = {f for f in gone | came if f in now.features}
            label = "分かれた" if len(is_) > len(was) else "まとまった" if len(was) > len(is_) else "組み替わった"
            kinds = {n: status[n] for n in numbers if n in status}
            counted = {"added": [n for n, k in kinds.items() if k == "added"], "changed": [n for n, k in kinds.items() if k == "changed"],
                       "removed": [n for n, k in kinds.items() if k == "removed"], "moved": sorted(numbers)}
            unmatched.append({"kind": "reorganized", "label": label, "base": sorted(gone), "now": sorted(came), "numbers": counted,
                              "reason": f"ケース {'・'.join(sorted(numbers))} の持ち主が {'・'.join(sorted(gone)) or '（なし）'} から {'・'.join(sorted(came)) or '（なし）'} に移った"
                                        f"——機能の節が{label}"})
        for fid in sorted(set(before.features) & set(now.features)):
            old, new = before.features[fid].get("title"), now.features[fid].get("title")
            if normal(str(old)) != normal(str(new)):
                involved.add(fid)
                unmatched.append({"kind": "retitled", "label": "題が変わった", "base": [fid], "now": [fid], "numbers": numbers_of({fid}) | {"moved": []},
                                  "reason": f"{fid} の題が「{old}」から「{new}」に変わった——同じ機能として突き合わせてよいか人が決める"})
        gone_ids, new_ids = set(before.features) - set(now.features), set(now.features) - set(before.features)
        for gid in sorted(gone_ids - involved):
            for nid in sorted(new_ids - involved):
                title = before.features[gid].get("title")
                if normal(str(title)) == normal(str(now.features[nid].get("title"))):
                    involved |= {gid, nid}
                    unmatched.append({"kind": "renamed-id", "label": "id が変わった", "base": [gid], "now": [nid], "numbers": numbers_of({gid, nid}) | {"moved": []},
                                      "reason": f"{gid} が撤去され、題が同じ {nid} が追加された（「{title}」）——id を付け直しただけか人が決める"})
        for fid in sorted(set(before.features) | set(now.features)):
            if fid in involved:
                continue
            in_before, in_now = fid in before.features, fid in now.features
            found = numbers_of({fid})
            found.pop("moved")
            word = "same" if in_before and in_now else "add" if in_now else "remove"
            if word == "same" and not any(found.values()):
                continue
            cases = {"added": found["added"], "changed": found["changed"], "removed": found["removed"]}
            if word == "add" and not any(cases.values()):
                cases = {"added": [], "changed": [], "removed": []}
            title = (now.features if in_now else before.features)[fid].get("title")
            result["features"].append({"id": fid, "title": title, "status": word, "cases": cases})
    # どの機能にも結ばれていないケースの差
    handled = {n for u in unmatched for n in u["numbers"]["added"] + u["numbers"]["changed"] + u["numbers"]["removed"]}
    for number, kind in sorted(status.items()):
        if number in handled:
            continue
        side = now if kind != "removed" else before
        if not side.owners.get(number):
            file, line, _ = side.cases[number]
            result["unattached"].append({"number": number, "status": kind, "file": file, "line": line})
    # Q&A の回答が変わった行
    for no in sorted(set(before.answers) | set(now.answers)):
        was, is_ = before.answers.get(no, ""), now.answers.get(no, "")
        if normal(was) == normal(is_):
            continue
        no_was, no_is = was in NO_ANSWER, is_ in NO_ANSWER
        if no_was and no_is:
            continue
        change = "answered" if no_was else "cleared" if no_is else "changed"
        features_b, cases_b = before.cited(no)
        features_n, cases_n = now.cited(no)
        result["qa"].append({"no": no, "change": change, "before": was, "after": is_,
                             "features": sorted(set(features_b) | set(features_n)), "cases": sorted(set(cases_b) | set(cases_n))})
    return result


CHANGE_WORDS = {"changed": "回答が変わった", "answered": "回答が付いた", "cleared": "回答が消えた"}
STATUS_WORDS = {"added": "追加", "changed": "変更", "removed": "撤去"}


def render(result: dict, since: str, to: str) -> list[str]:
    lines = [f"基準 {since} → {to}"]
    features = result["features"]
    if features:
        lines.append("機能ごとのテストケースの差:")
        for item in features:
            head = {"add": "（機能が追加された）", "remove": "（機能が撤去された）", "same": ""}[item["status"]]
            lines.append(f"  {item['id']} {item['title']}{head}")
            for key, word in (("added", "追加"), ("changed", "変更"), ("removed", "撤去")):
                if item["cases"][key]:
                    lines.append(f"    {word}: {'・'.join(item['cases'][key])}")
    else:
        lines.append("機能ごとのテストケースの差: なし")
    if result["unmatched"]:
        lines.append(f"機能単位で突き合わせられない（{len(result['unmatched'])} 件。自動で追加・変更・撤去に分けていない。人が見る）:")
        for item in result["unmatched"]:
            lines.append(f"  [{item['label']}] {item['reason']}")
            numbers = item["numbers"]
            for key in ("added", "changed", "removed"):
                if numbers[key]:
                    lines.append(f"    ケースの{STATUS_WORDS[key]}: {'・'.join(numbers[key])}")
    if result["unattached"]:
        lines.append(f"機能に結べないケースの差（{len(result['unattached'])} 件。中間表現のどの機能にも結ばれていない）:")
        for item in result["unattached"]:
            lines.append(f"  {item['number']}（{STATUS_WORDS[item['status']]}。{item['file']}:{item['line']}）")
    if result["qa"]:
        lines.append(f"回答が変わった Q&A（{len(result['qa'])} 行）:")
        for item in result["qa"]:
            lines.append(f"  {item['no']}: {CHANGE_WORDS[item['change']]}（{item['before'] or '回答なし'} → {item['after'] or '回答なし'}）")
            lines.append(f"    根拠にする機能: {'・'.join(item['features']) or 'なし'}")
            lines.append(f"    根拠にするケース: {'・'.join(item['cases']) or 'なし'}")
    else:
        lines.append("回答が変わった Q&A: なし")
    return lines


def resolve_sides(root: Path, since: str, to: str | None) -> tuple[Side, Side, str, str]:
    if not root.is_dir():
        raise Stop(f"{root}: 正本の根が無い")
    try:
        name = mv.canon_dir(root)
    except mv.CanonDirError as exc:
        raise Stop(str(exc)) from None
    docs = root / name
    top = Path(git_text(root, "rev-parse", "--show-toplevel").strip())
    path = git_text(root, "rev-parse", "--show-prefix").strip() + name

    def commit_of(ref: str, what: str) -> str:
        proc = git(top, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        if proc.returncode != 0:
            raise Stop(f"{what}（{ref}）が commit として解決できない")
        return proc.stdout.decode().strip()

    base_sha = commit_of(since, "基準コミット")
    before = Side(f"基準コミット {base_sha[:8]}", whole_from_tree(top, f"{base_sha}:{path}", f"基準コミット {base_sha[:8]}"))
    if to is None:
        if not docs.is_dir():
            raise Stop(f"{docs}: 正本のディレクトリが無い")
        now = Side(WORKTREE, merged(docs, WORKTREE))
        return before, now, base_sha[:8], WORKTREE
    to_sha = commit_of(to, "--to")
    now = Side(f"{to_sha[:8]}", whole_from_tree(top, f"{to_sha}:{path}", f"--to {to_sha[:8]}"))
    return before, now, base_sha[:8], to_sha[:8]


def run(root: Path, since: str, to: str | None, as_json: bool) -> int:
    before, now, base_label, to_label = resolve_sides(root, since, to)
    result = compare(before, now)
    if as_json:
        print(json.dumps({"since": base_label, "to": to_label, **result}, ensure_ascii=False, indent=2))
    else:
        for line in render(result, base_label, to_label):
            print(line)
    return EXIT_UNMATCHED if result["unmatched"] else EXIT_OK


def main(argv: list[str]) -> int:
    args = list(argv)
    as_json = "--json" in args
    if as_json:
        args.remove("--json")
    values: dict[str, str] = {}
    for flag in ("--since", "--to"):
        if flag in args:
            at = args.index(flag)
            if at + 1 >= len(args) or args[at + 1].startswith("--"):
                print(f"{flag} には commit を 1 つ渡す", file=sys.stderr)
                return EXIT_UNKNOWN
            values[flag] = args[at + 1]
            del args[at:at + 2]
    if "--since" not in values or len(args) != 1 or args[0].startswith("--"):
        print("usage: python3 spec-since.py <正本の根> --since <基準コミット> [--to <commit>] [--json]", file=sys.stderr)
        return EXIT_UNKNOWN
    try:
        return run(Path(args[0]), values["--since"], values.get("--to"), as_json)
    except Stop as exc:
        print(f"{exc}。判定していない", file=sys.stderr)
        return EXIT_UNKNOWN


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:  # 想定外の例外も「判定していない」（2）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(exc).__name__}: {exc}）。判定していない", file=sys.stderr)
        sys.exit(2)
