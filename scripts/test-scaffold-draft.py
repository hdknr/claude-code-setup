#!/usr/bin/env python3
"""`scaffold.py` の `--draft`（#2085。仕様レビューを抜けていない仕様から、利用者の指示で Issue の本文を作る）の回帰テスト。

    python3 scripts/test-scaffold-draft.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/scaffold.py`）。正本の試料（中間表現・Q&A 表・基盤要件の表・版の重ね合わせ）は
`scripts/test-scaffold.py` を読み込んで使い（試料の形を写さない）、連携先の試料は `scripts/test-scaffold-partners.py` を読み込む。

見るもの（`scaffold.py` の docstring の「草案」の行ごと）:

1. **既定は止める・旗で通す**——最後の実行の行が `抜けていない`・記録が無い・実行の行が無いとき、旗が無ければ 1、`--draft` なら通して全部の本文に草案の行を付ける
   （`- 基準コミット: ` の行の直後。回は最後の実行の行の回。実行の行が無ければ「なし」）。`issues.json` の項目に `draft` を持たせる。
2. **旗が無い周は変わらない**——仕様レビューを抜けていれば、旗を付けても草案にせず（印を付けない）、旗が無い生成と本文・索引が同じバイト。
3. **ゆるめるのは記録の関門だけ**——記録が読めない（2）・条件 1 を満たさない Q&A（1）は旗があっても止める。抜けた後の変更（指紋の不一致）は草案として通す。
4. **付けられない場所**——`--check`・`--red-check`・`--upto` と一緒には 2。
5. **全部の本文**——連携先の本文と `partners.json`・土台の本文・まとめた本文の部分・v2 の記録の回。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が赤になることを確かめる。壊す箇所が本体にちょうど 1 回現れることを先に確かめる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、走らせる環境は `test-scaffold.py` の `hermetic_env` を使う。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
TARGET = "scaffold.py"
sys.dont_write_bytecode = True


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


base = load(REAL_REPO / "scripts" / "test-scaffold.py", "test_scaffold_base")
partners = load(REAL_REPO / "scripts" / "test-scaffold-partners.py", "test_scaffold_partners")
SCRIPTS = base.SCRIPTS
ISSUES = base.ISSUES

NOT_PASSED = base.RECORD_HEAD + "1,2026-11-01,抜けていない,満たさない,10,5,8,40,-,注文\n2,2026-11-02,抜けていない,満たさない,10,5,9,44,-,注文\n"
NO_RUN = base.RECORD_HEAD + "1,2026-11-01,モデルの保存,-,-,-,-,-,-,-\n"
DRAFT = ("--draft",)
LINE = "- 草案: 仕様レビューを抜けていない仕様から作った（`--draft`。利用者の指示）。仕様レビューの周: "


def read(repo: Path, name: str) -> str:
    return (repo / ISSUES / name).read_text(encoding="utf-8")


def feature_bodies(repo: Path) -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted((repo / ISSUES).glob("F-*.md"))}


def index(repo: Path, name: str = "issues.json") -> list[dict]:
    return json.loads(read(repo, name))


def drafted(round_text: str, round_value):
    """全部の機能の本文が、基準コミットの行の直後に草案の行（周の番号 `round_text`）を持ち、`issues.json` の項目が `draft` を持つ。"""
    def post(repo: Path) -> str | None:
        found = feature_bodies(repo)
        if not found:
            return "機能の本文を作っていない"
        for fid, body in found.items():
            lines = body.splitlines()
            at = next((i for i, line in enumerate(lines) if line.startswith("- 基準コミット: ")), None)
            if at is None or at + 1 >= len(lines) or not lines[at + 1].startswith(LINE + round_text + "。"):
                return f"{fid} の本文の基準コミットの行の直後が草案の行（{round_text}）でない:\n{body[:900]}"
            if body.count("- 草案: ") != 1:
                return f"{fid} の本文に草案の行が 1 本でない"
            section = body.split("## 仕様")[1].split("## ")[0]
            if "- 草案: " not in section:
                return f"{fid} の草案の行が `## 仕様` の中に無い"
        entries = index(repo)
        if any(e.get("draft") != {"round": round_value} for e in entries):
            return f"issues.json の項目の draft が違う: {entries}"
        return None
    return post


def undrafted(repo: Path) -> str | None:
    for name in sorted(p.name for p in (repo / ISSUES).iterdir()):
        if "草案" in read(repo, name) or '"draft"' in read(repo, name):
            return f"草案でないのに {name} が草案の印を持つ"
    return None


def same_as_without_flag(repo: Path) -> str | None:
    """旗を付けたが草案にならなかった周——同じ正本を旗なしで作り直しても、本文・索引が同じバイト。"""
    problem = undrafted(repo)
    if problem:
        return problem
    before = {p.name: p.read_bytes() for p in sorted((repo / ISSUES).iterdir())}
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)], capture_output=True, text=True,
                          env=base.hermetic_env())
    if proc.returncode != 0:
        return f"旗なしの生成が通らない: {proc.stdout}{proc.stderr}"
    after = {p.name: p.read_bytes() for p in sorted((repo / ISSUES).iterdir())}
    return None if before == after else "旗を付けた周と旗なしの周で、本文か索引のバイトが違う"


def nothing(repo: Path) -> str | None:
    left = sorted(p.name for p in (repo / ISSUES).iterdir()) if (repo / ISSUES).exists() else []
    return f"止めたのに本文を書いた: {left}" if left else None


def partner_drafted(repo: Path) -> str | None:
    body = read(repo, "partner-F-001-wms.md")
    lines = body.splitlines()
    at = next((i for i, line in enumerate(lines) if line.startswith("- 基準コミット: ")), None)
    if at is None or not lines[at + 1].startswith(LINE + "回 2。"):
        return f"連携先の本文の基準コミットの行の直後が草案の行でない:\n{body[:900]}"
    entries = index(repo, "partners.json")
    if any(e.get("draft") != {"round": 2} for e in entries):
        return f"partners.json の項目の draft が違う: {entries}"
    return None


def foundation_drafted(repo: Path) -> str | None:
    body = read(repo, "foundation.md")
    if LINE + "回 2。" not in body or "## 仕様" not in body or body.index("- 草案: ") < body.index("## 仕様") or body.index("- 草案: ") > body.index("## 作るもの"):
        return f"土台の本文の `## 仕様` に草案の行が無い:\n{body[:1200]}"
    entry = index(repo)[0]
    return None if entry.get("foundation") is True and entry.get("draft") == {"round": 2} else f"土台の項目に draft が無い: {entry}"


def bundled(repo: Path) -> str | None:
    names = [p.name for p in (repo / ISSUES).glob("bundle-*.md")]
    if len(names) != 1:
        return f"まとめた本文が 1 件でない: {names}"
    body = read(repo, names[0])
    if body.count(LINE + "回 2。") != 2:
        return f"まとめた本文の部分ごとに草案の行が無い（{body.count('- 草案: ')} 本）"
    entry = next((e for e in index(repo) if e.get("features") == ["F-001", "F-002"]), None)
    return None if entry and entry.get("draft") == {"round": 2} else f"まとめた本文の索引の項目に draft が無い: {entry}"


def v2_round(repo: Path) -> str | None:
    found = feature_bodies(repo)
    return None if found and all(LINE + "回 5。" in body for body in found.values()) else "v2 の本文の周の番号が v2 の記録の最後の実行の回（5）でない"


def stamped_then_changed(repo: Path) -> None:
    base.stamp(repo)
    base.put(base.SCREENS_COMMON, "検索はキーワード\n更新した\n")(repo)


def v2_record(repo: Path) -> None:
    (repo / "spec-review" / "v2.csv").write_text(
        base.RECORD_HEAD + "4,2026-11-03,抜けていない,満たさない,10,5,9,44,-,注文\n5,2026-11-04,抜けていない,満たさない,10,5,9,44,-,注文\n", encoding="utf-8")


def doc_matches(repo: Path) -> str | None:
    """文書（handoff-issue.md の「草案の印」）が実装の草案の行と同じ文言を持つ（受入基準 5）。"""
    doc = (REAL_REPO / "plugins" / "spec-loop" / "references" / "handoff-issue.md").read_text(encoding="utf-8")
    section = doc.split("## 草案の印\n", 1)[1].split("\n## ", 1)[0]
    line = load(SCRIPTS / "scaffold.py", "scaffold_under_test").draft_line({"round": 0}).replace("回 0。", "回 <N>。")
    return None if f"``{line}``" in section else f"文書の草案の行が実装の文言と違う:\n{line}"


def removed_drafted(repo: Path) -> str | None:
    body = feature_bodies(repo).get("F-002", "")
    lines = body.splitlines()
    at = next((i for i, line in enumerate(lines) if line.startswith("- 基準コミット: ")), None)
    if at is None or not lines[at + 1].startswith(LINE + "回 5。"):
        return f"撤去の本文の基準コミットの行の直後が草案の行でない:\n{body[:900]}"
    return None


V2_FEATURES = [{**copy.deepcopy(base.IR["features"][0]), "title": "割引額を計算する（v2）"}]

CASES: list[base.Case] = [
    base.Case("既定は止める（旗なし）", 1, "仕様レビューを抜けていない", record=NOT_PASSED, post=nothing),
    base.Case("旗で通す: 抜けていない", 0, "草案（--draft。仕様レビューの周: 回 2）", record=NOT_PASSED, args=DRAFT, post=drafted("回 2", 2)),
    base.Case("旗で通す: 記録が無い", 0, "草案（--draft。仕様レビューの周: なし（実行の行が無い））", record=None, args=DRAFT, post=drafted("なし（実行の行が無い）", None)),
    base.Case("旗で通す: 実行の行が無い", 0, "草案（--draft。", record=NO_RUN, args=DRAFT, post=drafted("なし（実行の行が無い）", None)),
    base.Case("旗で通す: --dry-run も", 0, "作れる", record=NOT_PASSED, args=("--dry-run",) + DRAFT, post=nothing),
    base.Case("通常の理由を出力に残す", 0, "通常は止める理由: ", record=NOT_PASSED, args=DRAFT),
    base.Case("抜けていれば旗があっても草案にしない", 0, "草案にしない", args=DRAFT, post=same_as_without_flag),
    base.Case("抜けた後の変更は草案として通す", 0, "草案（--draft。仕様レビューの周: 回 2）", args=DRAFT, extra={base.SCREENS_COMMON: "検索はキーワード\n"},
              pre=stamped_then_changed, post=drafted("回 2", 2)),
    base.Case("抜けた後の変更は旗なしなら止める（対照）", 1, "が変わった", extra={base.SCREENS_COMMON: "検索はキーワード\n"}, pre=stamped_then_changed),
    base.Case("記録が読めなければ旗があっても止める", 2, "実行の記録の見出しに 結果 が無い", record=base.RECORD_HEAD.replace(",結果,", ",出来事,"), args=DRAFT,
              post=nothing),
    base.Case("指紋の形が崩れていれば旗があっても止める", 2, "sha256:<64 桁の 16 進> でない", record=base.fp_record("sha256:xyz"), args=DRAFT, post=nothing),
    base.Case("条件 1 は旗でゆるめない", 1, "Q-004: 状態が 暫定反映", qa=partners.PROVISIONAL_QA, record=NOT_PASSED, args=DRAFT,
              ir=partners.partnered([partners.entry(qa=["Q-004"])]), spec=partners.FILES, post=nothing),
    base.Case("--provisional と併せて通す", 0, "草案（--draft。", qa=partners.PROVISIONAL_QA, record=NOT_PASSED, args=DRAFT + ("--provisional",),
              ir=partners.partnered([partners.entry(qa=["Q-004"])]), spec=partners.FILES),
    base.Case("--check と一緒には使えない", 2, "--draft は書く生成か --dry-run", args=DRAFT + ("--check",), record=NOT_PASSED),
    base.Case("--red-check と一緒には使えない", 2, "--draft は書く生成か --dry-run", args=DRAFT + ("--red-check",), record=NOT_PASSED),
    base.Case("--upto と一緒には使えない", 2, "--draft は書く生成か --dry-run", args=DRAFT + ("--dry-run", "--upto", "1"), record=NOT_PASSED),
    base.Case("連携先の本文と索引にも付く", 0, "連携先の Issue の本文 2 件", record=NOT_PASSED, args=DRAFT, ir=partners.partnered(partners.V1_ITEMS), spec=partners.FILES,
              post=partner_drafted),
    base.Case("土台の本文にも付く", 0, "草案（--draft。", record=NOT_PASSED, args=DRAFT + ("--foundation",), ir=base.doc_ir(), post=foundation_drafted),
    base.Case("まとめた本文の部分ごとに付く", 0, "草案（--draft。", record=NOT_PASSED, args=DRAFT + ("--bundle", "F-001,F-002"), ir=base.THREE, post=bundled),
    base.Case("文書の草案の行が実装と同じ", 0, "草案（--draft。", record=NOT_PASSED, args=DRAFT, post=doc_matches),
    base.Case("撤去の本文にも付く", 0, "草案（--draft。仕様レビューの周: 回 5）", args=DRAFT, extra=base.v2([], removed="機能,F-002,取り消しはやめる\n"),
              pre=v2_record, post=removed_drafted),
    base.Case("v2 は作業中の版の記録の回", 0, "草案（--draft。仕様レビューの周: 回 5）", args=DRAFT, extra=base.v2(V2_FEATURES), pre=v2_record, post=v2_round),
]

# 本体を 1 箇所ずつ壊す（名前、壊す箇所、置き換え、赤になるはずの試料）
MUTATIONS = [
    ("旗が無くても通す", "            if code != 1 or not args.draft:\n", "            if code != 1:\n", "既定は止める（旗なし）"),
    ("記録が読めなくても通す", "            if code != 1 or not args.draft:\n", "            if not args.draft:\n", "記録が読めなければ旗があっても止める"),
    ("機能の本文に付けない", "        *draft_lines(loaded),\n", "", "旗で通す: 抜けていない"),
    ("連携先の草案の行を付けない", '    return "\\n" + draft_line(loaded.draft) if loaded.draft else ""\n', '    return ""\n', "連携先の本文と索引にも付く"),
    ("連携先の本文に付けない", '"\\n" + base_line + draft_suffix(loaded),', '"\\n" + base_line,', "連携先の本文と索引にも付く"),
    ("土台の本文に付けない", "        *([draft_line(loaded.draft)] if loaded.draft else []),\n", "", "土台の本文にも付く"),
    ("機能の索引に draft を書かない", '            entry["draft"] = loaded.draft  # 草案（#2085）——旗が無い周の索引は変えない\n', "            pass\n", "旗で通す: 抜けていない"),
    ("土台の索引に draft を書かない", '            index[-1]["draft"] = loaded.draft\n', "            pass\n", "土台の本文にも付く"),
    ("連携先の索引に draft を書かない", '            entry["draft"] = loaded.draft  # 草案（#2085）\n', "            pass\n", "連携先の本文と索引にも付く"),
    ("抜けていても草案にする", '            print("--draft: 仕様レビューを抜けていて', '            loaded.draft = {"round": None}\n            print("--draft: 仕様レビューを抜けていて', "抜けていれば旗があっても草案にしない"),
    ("周の番号を書かない", '    shown = f"回 {draft[\'round\']}" if draft["round"] is not None else DRAFT_NO_ROUND\n    return (f"{DRAFT_LINE}',
     '    shown = DRAFT_NO_ROUND\n    return (f"{DRAFT_LINE}', "旗で通す: 抜けていない"),
    ("実行の行が無い周の番号を 0 にする", "    if not path.exists():\n        return None\n    try:\n        last = review.last_run(path)",
     "    if not path.exists():\n        return 0\n    try:\n        last = review.last_run(path)", "旗で通す: 記録が無い"),
    ("撤去の本文に付けない", "        *draft_lines(loaded),\n    ]\n    if neutral:", "    ]\n    if neutral:", "撤去の本文にも付く"),
    ("まとめた本文の索引に draft を書かない", '            entry["draft"] = loaded.draft  # 草案（#2085）——旗が無い周の索引は変えない\n', '            if not entry.get("features"):\n                entry["draft"] = loaded.draft\n', "まとめた本文の部分ごとに付く"),
    ("--check に付けられる", "    if args.draft and (args.check or args.red_check or args.upto is not None):", "    if args.draft and (args.red_check or args.upto is not None):",
     "--check と一緒には使えない"),
    ("--red-check に付けられる", "    if args.draft and (args.check or args.red_check or args.upto is not None):", "    if args.draft and (args.check or args.upto is not None):",
     "--red-check と一緒には使えない"),
    ("--upto に付けられる", "    if args.draft and (args.check or args.red_check or args.upto is not None):", "    if args.draft and (args.check or args.red_check):",
     "--upto と一緒には使えない"),
]


def run(scripts: Path, work: Path, case: base.Case) -> tuple[bool, str]:
    try:
        return base.run_case(scripts, work, case)
    except Exception as exc:  # noqa: BLE001 —— 壊した本体で後検査が落ちるのは赤（試料が期待どおりでない）
        return False, f"例外 {exc!r}"


def main() -> int:
    failures: list[str] = []
    names = [case.name for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="scaffold-draft-") as tmp:
        tmp_path = Path(tmp)
        scripts = base.copy_scripts(tmp_path / "scripts")
        for index_, case in enumerate(CASES):
            ok, detail = run(scripts, tmp_path / f"case{index_}", copy.copy(case))
            if not ok:
                failures.append(f"試料が期待どおりでない: {case.name}: {detail}")
        by_name = {case.name: case for case in CASES}
        for index_, (name, old, new, case_name) in enumerate(MUTATIONS):
            if source.count(old) != 1:
                failures.append(f"変異が届いていない: {name}（壊す箇所が {source.count(old)} 回現れる）")
                continue
            mutated = base.copy_scripts(tmp_path / f"m{index_}" / "scripts", source.replace(old, new))
            ok, _ = run(mutated, tmp_path / f"m{index_}" / "work", copy.copy(by_name[case_name]))
            if ok:
                failures.append(f"変異が生き残った: {name}（{case_name} が緑のまま）")
    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message[:700]}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
