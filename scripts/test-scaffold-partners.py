#!/usr/bin/env python3
"""`scaffold.py` の連携先のリポジトリの Issue（#1979。中間表現の最上位の `partner_issues`）の回帰テスト。

    python3 scripts/test-scaffold-partners.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/scaffold.py`）。正本の試料（中間表現・Q&A 表・基盤要件の表・版の重ね合わせ）は
`scripts/test-scaffold.py` を読み込んで使い（試料の形を写さない）、仕様に「連携先が守ること」の節を足す。

見るもの（`scaffold.py` の docstring の「守ること」の行ごと）:

1. **本文と索引**——連携先の項目ごとに本文 `partner-<機能>-<連携先>.md` と `partners.json`（登録先 `repo`・題・変化・本文）ができ、本文は印・原文の行（原文のまま）・
   基準コミット・連携先の指紋・Q&A の回答・仕様の穴の戻し方を持つ。**開発のリポジトリの本文（`F-*.md`）と `issues.json` は、`partner_issues` を書いても書かなくても同じバイト**
   （連携先の項目は機能のオブジェクトの外）。`partner_issues` が無ければ `partners.json` も作らない。
2. **形と照合**——`feature` が機能の id・`partner` の形・`repo` が `owner/repo`・`lines` が機能の `source` の仕様の原文に原文のまま在る・`(feature, partner)` の重複・同じ連携先が別の `repo` を指す・
   未知のキーを 1 で止める。
3. **仮回答**——`qa` が `暫定反映` の行を指すと、`--provisional` なしは 1、あれば通して本文の仮回答の行と `partners.json` の `provisional` で名指す
   （連携先の `qa` だけが指す行は、`cited_qa` が数えるので「指していない」で止まらない）。
4. **版の差分**——v2 で連携先が守ることを直した項目だけが `modify`、変えなかった項目は本文を作らない、`partner_issues: []` で外した項目は `remove`。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が赤になることを確かめる。壊す箇所が本体にちょうど 1 回現れることを先に確かめる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、走らせる環境は `test-scaffold.py` の `hermetic_env` を使う。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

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
SCRIPTS = base.SCRIPTS
ISSUES = base.ISSUES

PARTNER_ROWS = ("| 1 | 受注番号は連携先で重複させない |", "| 2 | 取り消しは 24 時間以内に反映する |")
PARTNER_FREE = "- 連携先は発送の通知を 1 回だけ送る"
PARTNER_SPEC = ("# 注文\n\n割引と取り消し。\n\n## 連携先が守ること\n\n| 項 | 決まり |\n| --- | --- |\n"
                + "\n".join(PARTNER_ROWS) + "\n\n" + PARTNER_FREE + "\n")
FILES = {"order.md": PARTNER_SPEC}


def entry(**changes) -> dict:
    item = {"feature": "F-001", "partner": "wms", "repo": "acme/wms", "title": "倉庫システムが守ること",
            "lines": [PARTNER_ROWS[0], PARTNER_FREE]}
    item.update(changes)
    return item


def partnered(items, **top) -> Callable[[dict], dict]:
    def apply(ir: dict) -> None:
        ir["partner_issues"] = items
        ir.update(top)
    return base.edit(apply)


def read(repo: Path, name: str) -> str:
    return (repo / ISSUES / name).read_text(encoding="utf-8")


def index(repo: Path) -> list[dict]:
    return json.loads(read(repo, "partners.json"))


def basic(repo: Path) -> str | None:
    entries = index(repo)
    if [(e["feature"], e["partner"], e["repo"], e["change"], e["body"]) for e in entries] != [
            ("F-001", "wms", "acme/wms", "add", "partner-F-001-wms.md"), ("F-002", "logi", "acme/logi", "add", "partner-F-002-logi.md")]:
        return f"partners.json の項目が違う: {entries}"
    if any("provisional" in e for e in entries):
        return "仮回答に依存しない項目に provisional がある"
    if entries[0]["title"] != "連携先 wms: F-001 倉庫システムが守ること":
        return f"題が違う: {entries[0]['title']!r}"
    body = read(repo, "partner-F-001-wms.md")
    for needle in ("<!-- spec-loop-partner: v1 -->", "<!-- spec-loop-partner-of: F-001@wms -->", "<!-- spec-loop-change: add; base=none -->",
                   "`wms`（登録先 `acme/wms`）", "- 基準コミット: ", "- 連携先の指紋: `", "- [ ] " + PARTNER_ROWS[0], "- [ ] " + PARTNER_FREE,
                   "## 仕様の穴を見つけたら", "起票元 `開発`"):
        if needle not in body:
            return f"連携先の本文に {needle!r} が無い:\n{body}"
    if PARTNER_ROWS[1] in body:
        return "挙げていない行が本文にある"
    if "<!-- spec-loop-handoff" in body or "<!-- spec-loop-feature" in body:
        return "連携先の本文が開発のリポジトリの Issue の印を持つ（dev-loop が取り違える）"
    return None


def apart(repo: Path) -> str | None:
    """連携先の項目は機能のオブジェクトの外——`F-*.md` と `issues.json` は、`partner_issues` を消して作り直しても同じバイト。"""
    problem = basic(repo)
    if problem:
        return problem
    before = {p.name: p.read_bytes() for p in sorted((repo / ISSUES).iterdir()) if p.name.startswith("F-") or p.name == "issues.json"}
    if any(b"partner" in data for data in before.values()):
        return "開発のリポジトリの本文か issues.json が連携先を名指している"
    ir_path = repo / base.V1 / "spec" / "spec_ir.json"
    ir = json.loads(ir_path.read_text(encoding="utf-8"))
    del ir["partner_issues"]
    ir_path.write_text(json.dumps(ir, ensure_ascii=False, indent=2), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo)], capture_output=True, text=True,
                          env=base.hermetic_env())
    if proc.returncode != 0:
        return f"partner_issues を消した生成が通らない: {proc.stdout}{proc.stderr}"
    after = {p.name: p.read_bytes() for p in sorted((repo / ISSUES).iterdir()) if p.name.startswith("F-") or p.name == "issues.json"}
    if before != after:
        return "partner_issues の有無で F-*.md か issues.json のバイトが違う"
    left = sorted(p.name for p in (repo / ISSUES).iterdir() if "partner" in p.name)
    return f"partner_issues を消したのに連携先のファイルが残る: {left}" if left else None


def provisional(repo: Path) -> str | None:
    entries = index(repo)
    if [e.get("provisional") for e in entries] != [["Q-004"]]:
        return f"provisional が違う: {entries}"
    body = read(repo, "partner-F-001-wms.md")
    if "| Q-004 |" not in body or "`build/merged/docs/v1/shared/qa.csv`" in body or "build/merged/" not in body:
        return f"本文の Q&A の節が Q-004 の行か写した元を欠く:\n{body}"
    if "- 仮回答: Q-004" not in body or "連携先は合意の相手" not in body:
        return f"本文に仮回答の行が無い:\n{body}"
    return None


def v2_modified(repo: Path) -> str | None:
    entries = index(repo)
    if [(e["feature"], e["partner"], e["change"]) for e in entries] != [("F-001", "wms", "modify")]:
        return f"変えた項目だけが modify になるはず: {entries}"
    body = read(repo, "partner-F-001-wms.md")
    if "<!-- spec-loop-change: modify; base=v1 -->" not in body or PARTNER_ROWS[1] not in body or entries[0]["title"].endswith("（v2 で変更）") is False:
        return f"modify の本文が違う:\n{body}"
    return None


def v2_moved(repo: Path) -> str | None:
    entries = index(repo)
    if [(e["change"], e["repo"], e.get("moved_from")) for e in entries] != [("modify", "acme/wms2", "acme/wms")]:
        return f"登録先だけが替わった項目は modify で moved_from を持つはず: {entries}"
    body = read(repo, "partner-F-001-wms.md")
    if "登録先が前の版の `acme/wms` から替わった" not in body:
        return f"本文が前の登録先を名指さない:\n{body}"
    return None


def v2_removed(repo: Path) -> str | None:
    entries = index(repo)
    if [(e["feature"], e["partner"], e["change"]) for e in entries] != [("F-001", "wms", "remove")]:
        return f"外した項目が remove になるはず: {entries}"
    body = read(repo, "partner-F-001-wms.md")
    if "<!-- spec-loop-change: remove; base=v1 -->" not in body or "もう求めない" not in body or "- [ ] " in body:
        return f"remove の本文が違う:\n{body}"
    return None


def v2_nothing(repo: Path) -> str | None:
    return None if not any("partner" in p.name for p in (repo / ISSUES).iterdir()) else "変わっていない連携先の項目の本文を作った"


def none_written(repo: Path) -> str | None:
    left = sorted(p.name for p in (repo / ISSUES).iterdir() if "partner" in p.name)
    return f"partner_issues を書かないのに連携先のファイルがある: {left}" if left else None


def dry(repo: Path) -> str | None:
    left = sorted(p.name for p in (repo / ISSUES).iterdir()) if (repo / ISSUES).exists() else []
    return f"--dry-run が本文を書いた: {left}" if left else None


V1_ITEMS = [entry(), entry(feature="F-002", partner="logi", repo="acme/logi", title="物流が守ること", lines=[PARTNER_ROWS[1]])]
V2_FEATURES: list[dict] = []
V2_SPEC = {"return.md": base.RETURN_SPEC}
TWO_REPOS = [entry(), entry(feature="F-002", partner="wms", repo="acme/other", lines=[PARTNER_ROWS[1]])]
PROVISIONAL_QA = base.HEADER + base.QA_DONE + base.QA_DONE2 + base.QA_PROVISIONAL_UNCITED

CASES: list[base.Case] = [
    base.Case("連携先の本文と索引", 0, "連携先の Issue の本文 2 件（acme/logi 1 件・acme/wms 1 件）", ir=partnered(V1_ITEMS), spec=FILES, post=apart),
    base.Case("partner_issues が無ければ何も作らない", 0, "作った", spec=FILES, post=none_written, absent="連携先の Issue"),
    base.Case("--dry-run は書かない", 0, "連携先の Issue の本文 2 件", ir=partnered(V1_ITEMS), spec=FILES, args=("--dry-run",), post=dry),
    base.Case("仮回答は --provisional なしで止める", 1, "Q-004: 状態が 暫定反映", ir=partnered([entry(qa=["Q-004"])]), spec=FILES, qa=PROVISIONAL_QA),
    base.Case("連携先だけが指す仮回答は --provisional で通す", 0, "仮回答（暫定反映）に依存する連携先の本文 1 件（F-001@wms）",
              ir=partnered([entry(qa=["Q-004"])]), spec=FILES, qa=PROVISIONAL_QA, args=("--provisional",), post=provisional),
    base.Case("行が原文に無い", 1, "partner_issues[0].lines: 機能の source の仕様の原文に、この行が原文のまま無い",
              ir=partnered([entry(lines=["| 9 | 書いていない |"])]), spec=FILES),
    base.Case("表の見出しの行は挙げられない", 1, "原文のまま無い", ir=partnered([entry(lines=["| 項 | 決まり |"])]), spec=FILES),
    base.Case("題が空", 1, "partner_issues[0].title", ir=partnered([entry(title="")]), spec=FILES),
    base.Case("行が空", 1, "連携先が守ることの行の原文の 1 つ以上の配列でない", ir=partnered([entry(lines=[])]), spec=FILES),
    base.Case("機能が無い", 1, "partner_issues[0].feature: 中間表現の機能の id でない", ir=partnered([entry(feature="F-099")]), spec=FILES),
    base.Case("repo の形", 1, "partner_issues[0].repo: `owner/repo` の形に反する", ir=partnered([entry(repo="https://github.com/acme/wms")]), spec=FILES),
    base.Case("連携先の名前の形", 1, "partner_issues[0].partner: 連携先の名前の形", ir=partnered([entry(partner="WMS/1")]), spec=FILES),
    base.Case("組の重複", 1, "機能 F-001 と連携先 wms の組が重複している", ir=partnered([entry(), entry(lines=[PARTNER_ROWS[1]])]), spec=FILES),
    base.Case("同じ連携先が別の repo を指す", 1, "連携先 wms が別のリポジトリ（acme/wms）も指している", ir=partnered(TWO_REPOS), spec=FILES),
    base.Case("未知のキー", 1, "partner_issues[0]", ir=partnered([entry(extra=1)]), spec=FILES),
    base.Case("配列でない", 1, "連携先の Issue の配列でない", ir=partnered(entry()), spec=FILES),
    base.Case("qa が表に無い", 1, "Q-777 は Q&A 表に無い", ir=partnered([entry(qa=["Q-777"])]), spec=FILES),
    base.Case("v2 で連携先が守ることを直した項目だけ modify", 0, "連携先の Issue の本文 1 件", ir=partnered(V1_ITEMS), spec=FILES,
              extra=base.v2(V2_FEATURES, spec=V2_SPEC, top={"partner_issues": [entry(lines=[PARTNER_ROWS[0], PARTNER_ROWS[1]]), V1_ITEMS[1]]}),
              post=v2_modified),
    base.Case("内部の層の行は連携先に載せない", 1, "D-001 は内部の層（開発者の決定）の行", ir=partnered([entry(qa=["D-001"])]), spec=FILES),
    base.Case("内部の層の行は lines にも載せない", 1, "lines[0]: 内部の層（開発者の決定。`D-`）の行", ir=partnered([entry(lines=["D-001,保存先は,B"])]),
              spec={"order.md": PARTNER_SPEC + "\nD-001,保存先は,B\n"}),
    base.Case("内部の層の行は表の形でも載せない", 1, "lines[0]: 内部の層", ir=partnered([entry(lines=["| D-001 | 保存先は B |"])]),
              spec={"order.md": PARTNER_SPEC + "\n| D-001 | 保存先は B |\n"}),
    base.Case("内部の層の行は 2 行目でも載せない", 1, "lines[1]: 内部の層", ir=partnered([entry(lines=[PARTNER_ROWS[0], "D-001,保存先は,B"])]),
              spec={"order.md": PARTNER_SPEC + "\nD-001,保存先は,B\n"}),
    base.Case("内部の層の行は印つきの番号でも載せない", 1, "lines[0]: 内部の層", ir=partnered([entry(lines=["D-S-001,保存先は,B"])]),
              spec={"order.md": PARTNER_SPEC + "\nD-S-001,保存先は,B\n"}),
    base.Case("v2 で登録先だけが替わったら前の登録先を名指す", 0, "連携先の Issue の本文 1 件", ir=partnered(V1_ITEMS[:1]), spec=FILES,
              extra=base.v2(V2_FEATURES, spec=V2_SPEC, top={"partner_issues": [entry(repo="acme/wms2")]}), post=v2_moved),
    base.Case("v2 で外した項目は remove", 0, "連携先の Issue の本文 1 件", ir=partnered(V1_ITEMS[:1]), spec=FILES,
              extra=base.v2(V2_FEATURES, spec=V2_SPEC, top={"partner_issues": []}), post=v2_removed),
    base.Case("v2 で変えなければ本文を作らない", 0, "作った", ir=partnered(V1_ITEMS), spec=FILES,
              extra=base.v2(V2_FEATURES, spec=V2_SPEC, top={"partner_issues": V1_ITEMS}), post=v2_nothing, absent="連携先の Issue の本文"),
]

# 本体を 1 箇所ずつ壊す（名前、壊す箇所、置き換え、赤になるはずの試料）
MUTATIONS = [
    ("lines の内部の行を通す", "for n, row in enumerate(item[\"lines\"]) if isinstance(row, str) and qa.is_internal_number(", "for n, row in enumerate(item[\"lines\"]) if False and qa.is_internal_number(",
     "内部の層の行は lines にも載せない"),
    ("題の形を見ない", '        if not one_line(item["title"]):', "        if False:", "題が空"),
    ("Q&A の節を書かない", 'lines += ["", SECTIONS[3], ""] + qa_rows(refs, answered,', 'lines += ["", SECTIONS[3], ""]; qa_rows(refs, answered,',
     "連携先だけが指す仮回答は --provisional で通す"),
    ("内部の行を連携先に通す", "for no in item[\"qa\"] if isinstance(no, str) and qa.is_internal_number(no)]", "for no in item[\"qa\"] if False]",
     "内部の層の行は連携先に載せない"),
    ("登録先の変更を名指さない", "    return old[\"repo\"] if old and old[\"repo\"] != item[\"repo\"] else \"\"", "    return \"\"",
     "v2 で登録先だけが替わったら前の登録先を名指す"),
    ("連携先の qa を根拠に数えない", "    return {no for f in features_of(ir) for no in feature_qa(f)} | partner_qa(ir)\n",
     "    return {no for f in features_of(ir) for no in feature_qa(f)}\n", "連携先だけが指す仮回答は --provisional で通す"),
    ("原文の照合をしない", '        problems += check_acceptance(f"{at}.lines", item["lines"], sources, whole, "連携先が守ること")\n',
     "        pass\n", "行が原文に無い"),
    ("同じ連携先の別の repo を通す", "            if repos.setdefault(partner, repo) != repo:", "            if False:", "同じ連携先が別の repo を指す"),
    ("組の重複を通す", "            if (feature, partner) in seen:", "            if False:", "組の重複"),
    ("repo の形を見ない", 'PARTNER_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*")', 'PARTNER_REPO = re.compile(r".+")', "repo の形"),
    ("連携先の名前の形を見ない", 'PARTNER_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")', 'PARTNER_NAME = re.compile(r".+")', "連携先の名前の形"),
    ("未知のキーを通す", 'PARTNER_KEYS = {"feature", "partner", "repo", "title", "lines"}', 'PARTNER_KEYS = {"feature", "partner", "repo", "title", "lines", "extra"}',
     "未知のキー"),
    ("機能の id を照らさない", '        if not isinstance(feature, str) or feature not in by_id:', "        if False:", "機能が無い"),
    ("撤去の本文を作らない", "        elif key not in now:\n            changes.append((REMOVE, old[key]))\n", "        elif key not in now:\n            pass\n",
     "v2 で外した項目は remove"),
    ("変えていない項目も変更にする", "        elif now[key] != old[key]:\n", "        else:\n", "v2 で変えなければ本文を作らない"),
    ("前の版と比べず全部を追加にする", "    old = {(i[\"feature\"], i[\"partner\"]): i for i in before.ir.get(PARTNERS, [])} if before.trusted and loaded.number > 1 else {}",
     "    old = {}", "v2 で連携先が守ることを直した項目だけ modify"),
    ("仮回答の名指しを索引に書かない", '        if held:\n            entry["provisional"] = held\n', "        if False:\n            entry[\"provisional\"] = held\n",
     "連携先だけが指す仮回答は --provisional で通す"),
    ("連携先の本文を書かない", "    issues.update(partners)  #", "    pass  #", "連携先の本文と索引"),
    ("原文の行をチェックボックスにしない", '    lines += [f"- [ ] {row}" if kind != REMOVE else f"- {row}" for row in item["lines"]]',
     '    lines += [f"- {row}" for row in item["lines"]]', "連携先の本文と索引"),
    ("開発のリポジトリの印を付ける", "        PARTNER_MARKER,\n        PARTNER_OF_MARKER.format(item[\"feature\"], item[\"partner\"]),",
     "        HANDOFF_MARKER,\n        PARTNER_OF_MARKER.format(item[\"feature\"], item[\"partner\"]),", "連携先の本文と索引"),
    ("機能の本文に連携先を混ぜる", "    return {c.feature[\"id\"]: issue_body(c, loaded, contract, before, base) for c in changes}",
     "    return {c.feature[\"id\"]: issue_body(c, loaded, contract, before, base) + \"partner\\n\" for c in changes}", "連携先の本文と索引"),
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
    with tempfile.TemporaryDirectory(prefix="scaffold-partners-") as tmp:
        tmp_path = Path(tmp)
        scripts = base.copy_scripts(tmp_path / "scripts")
        for index, case in enumerate(CASES):
            ok, detail = run(scripts, tmp_path / f"case{index}", copy.copy(case))
            if not ok:
                failures.append(f"試料が期待どおりでない: {case.name}: {detail}")
        by_name = {case.name: case for case in CASES}
        for index, (name, old, new, case_name) in enumerate(MUTATIONS):
            if source.count(old) != 1:
                failures.append(f"変異が届いていない: {name}（壊す箇所が {source.count(old)} 回現れる）")
                continue
            mutated = base.copy_scripts(tmp_path / f"m{index}" / "scripts", source.replace(old, new))
            ok, _ = run(mutated, tmp_path / f"m{index}" / "work", copy.copy(by_name[case_name]))
            if ok:
                failures.append(f"変異が生き残った: {name}（{case_name} が緑のまま）")
    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message[:600]}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
