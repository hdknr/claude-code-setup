#!/usr/bin/env python3
"""`build-mock.py` のレビュー会の進め方の推奨の印の位置（#2072）の回帰テスト。

    python3 scripts/test-build-mock-agenda.py              # CI で回す部分（埋め込み・marked_option との突き合わせ・下位の無い案件・古い spec-loop・MkDocs のフック・原本との一致・変異）
    python3 scripts/test-build-mock-agenda.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、描いた一覧の選択肢の文を読む）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`）。正本の試料は `test-build-mock.py` の `base_files()` の共有の Q&A 表（v1）に、
`test-qa-to-pptx.py` の下位の選択肢を持つ行（`SUB_ROWS`。spec-loop の `references/qa-csv.md` の例の行 `Q-S-002`・入れ子の括弧・推奨でない下位・形に合わない括弧・
何を決めるかの括弧・入れ子の中の 2 つ目・ラベルの違う下位・下位の形が 2 組）と、選択肢に `D-` の注記を持つ下位の行 `Q-S-090` を足したもの。
期待の文は `test-qa-to-pptx.py` の `SUB_EXPECTED`（レビュー会の PPTX と同じ文）と、写した spec-loop の `marked_option` の返す文の両方——見分け方を写さないので、
モックの文がこの 2 つと同じであることで「`marked_option` と同じ結果」を突き合わせる。

一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる（足場は `test-build-mock-samples.py` を読み込む）。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**（`good`）——`agendaMarks` が、推奨の選択肢のうち印の位置が末尾でないものだけを、`SUB_EXPECTED` の文で持ち、全部の推奨の選択肢で
   埋め込んだ文（無ければ `<文>（推奨）`）が写した spec-loop の `marked_option` の返す文と同じ。`D-` が外れ、推奨でない選択肢・推奨が `なし` の質問は入らない。
   描き方の JS が描き方の最後（汎用・入力の形・出すまとまり・外枠の描き方の後ろ）に載り、外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **下位の無い案件**（`absent`: `base_files()` のまま。`unmarked`: 推奨の選択肢が下位を持たない・形に合わない行だけを足す）——`agendaMarks` の鍵も描き方も無く、警告も無い
   （下位の無い案件が前と同じバイトであることは差分テストが見る——計画ファイル `docs/plans/issue-2072.md`）。
3. **`marked_option` を持たない spec-loop**（`old`: 写した spec-loop の `qa-to-pptx.py` から `marked_option` を消す）——0 で作り、`agendaMarks` を埋め込まず、警告を出す。
   推奨の選択肢の無い案件（`old-quiet`）では警告しない。
4. **MkDocs のフック**——`write-screens.py mkdocs` で登録した正本のフックを偽の `File` で呼び、サイトのモックに `agendaMarks` と描き方が載る
   （`test-screen-spec-pages.py` の足場を読み込む）。
5. **本体の定数が `references/mock.md` の「レビュー会の進め方」の推奨の印の位置の表と一致する**（崩すと不一致になる陽性対照つき）。
6. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
レビュー会の進め方の一覧に描いた推奨の選択肢の文が埋め込みと同じ（下位の括弧の前に印・末尾の印が残らない・推奨でない選択肢に印が無い）ことと、`?view=app` を見る。
本体を壊したモックで NG になる陽性対照も回す。道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
TARGET = "build-mock.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_agenda")
TS = load(REAL_REPO / "scripts" / "test-build-mock-samples.py", "test_build_mock_samples_for_agenda")
TQ = load(REAL_REPO / "scripts" / "test-qa-to-pptx.py", "test_qa_to_pptx_for_agenda")
TP = TS.TP

QA_KEY = "docs/v1/shared/qa.csv"
EXTERNAL = TS.EXTERNAL
MARK = "（推奨）"
SEPARATOR = " / "
# 選択肢に D- の注記を持つ下位の行——印は D- を外した後の文の下位の括弧の前
DASH_ROW = ["Q-S-090", "仕様レビュー（Red Team）", "内部の番号の注記を持つ質問", "A: 出さない / C: 出す（D-S-001）（印の形: C1: 後ろ ／ C2: 前）",
            "C", "理由。C を選ぶなら C1: 崩れない", "未回答", "—", "確認中", ""]
DASH_EXPECTED = "C: 出す（推奨）（印の形: C1: 後ろ ／ C2: 前）"
# 推奨の選択肢が下位を持たない・形に合わない行（`unmarked`）——SUB_ROWS のうち期待の文が末尾の印のもの
def recommended_option(row: list[str]) -> str:
    return next(o for o in row[3].split(SEPARATOR) if o.startswith(row[4] + ":"))


UNMARKED_ROWS = [row for row, want in zip(TQ.SUB_ROWS, TQ.SUB_EXPECTED) if recommended_option(row) + MARK == want]
MARKS = ("var M = DATA.agendaMarks;",)
ABSENT_MARKS = ('"agendaMarks"', "DATA.agendaMarks")
WARNING = "marked_option が無い"


def rows_csv(rows: list[list[str]]) -> str:
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def project_files(rows: list[list[str]] | None = None) -> dict[str, str]:
    files = TB.base_files()
    if rows:
        files[QA_KEY] += rows_csv(rows)
    return files


def good_rows() -> list[list[str]]:
    return list(TQ.SUB_ROWS) + [DASH_ROW]


def expected_marks() -> dict[str, dict[str, str]]:
    """推奨の選択肢の文 → 期待の文（`SUB_EXPECTED`）のうち、末尾の印でないもの。"""
    marks: dict[str, dict[str, str]] = {}
    for row, want in list(zip(TQ.SUB_ROWS, TQ.SUB_EXPECTED)) + [(DASH_ROW, DASH_EXPECTED)]:
        option = recommended_option(row)
        if row is DASH_ROW:
            option = "C: 出す（印の形: C1: 後ろ ／ C2: 前）"  # D- を外した後の文
        if want != option + MARK:
            marks.setdefault(row[0], {})[option] = want
    return marks


def marked_option_of(spec_loop: Path):
    """写した spec-loop の `qa-to-pptx.py` の `marked_option`（テストの側で別に読み、モックの文と突き合わせる）。"""
    return load(spec_loop / "scripts" / "qa-to-pptx.py", f"qa_to_pptx_agenda_{abs(hash(str(spec_loop)))}").marked_option


def good_problems(result: dict, spec_loop: Path) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    got = data.get("agendaMarks")
    problems = []
    want = expected_marks()
    if got != want:
        problems.append(f"埋め込んだ印の位置が期待（SUB_EXPECTED）と違う: {json.dumps(got, ensure_ascii=False)[:800]}")
    # 全部の推奨の選択肢で、モックの文（埋め込みか末尾の印）が marked_option の返す文と同じ
    marked_option = marked_option_of(spec_loop)
    qa = {row["No"]: row for row in data.get("qa", [])}
    agenda = [a["No"] for a in data.get("agenda", [])]
    compared = 0
    for no in agenda:
        row = qa.get(no, {})
        if not row.get("推奨") or not row.get("選択肢"):
            continue
        for option in row["選択肢"].split(SEPARATOR):
            if option.startswith(row["推奨"] + ":"):
                compared += 1
                shown = (got or {}).get(no, {}).get(option, option + MARK)
                if shown != marked_option(option, row["推奨"]):
                    problems.append(f"{no} のモックの文 {shown!r} が marked_option の文 {marked_option(option, row['推奨'])!r} と違う")
    if compared < len(TQ.SUB_ROWS):
        problems.append(f"突き合わせた推奨の選択肢が {compared} 件（下位の行の数 {len(TQ.SUB_ROWS)} 件より少ない——試料が議題に載っていない）")
    if "D-" in json.dumps(got, ensure_ascii=False):
        problems.append("埋め込んだ印の位置に D- の番号が残る")
    for mark in MARKS:
        if mark not in page:
            problems.append(f"印の位置の描き方が載らない: {mark}")
    if MARKS[0] in page and page.index(MARKS[0]) < page.index("var RENDERERS = window.screenSpecRenderers"):
        problems.append("印の位置の描き方が汎用の描き方より前にある")
    if WARNING in result["out"]:
        problems.append(f"marked_option を持つ spec-loop で警告した: {result['out'][-300:]}")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"書いたファイルが {result['built']}")
    if result["wrote_elsewhere"]:
        problems.append("出力のほかを書いた")
    return problems


def absent_problems(result: dict, warned: bool = False) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    found = [mark for mark in ABSENT_MARKS if mark in result["page"]]
    problems = [f"印の位置を変える選択肢が無いのに印の位置の埋め込み・描き方がある: {found}"] if found else []
    if (WARNING in result["out"]) != warned:
        problems.append(f"警告が{'無い' if warned else '在る'}: {result['out'][-300:]}")
    return problems


def order_problems(result: dict) -> list[str]:
    """入力の形も持つ案件——描き方は 汎用・入力の形・印の位置 の順（印の位置の描き方は最後。ほかの描き方の並びを変えない）。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    marks = ("var RENDERERS = window.screenSpecRenderers", "var P = DATA.inputs;", MARKS[0])
    at = [page.find(mark) for mark in marks]
    return [] if -1 not in at and at == sorted(at) else [f"描き方の並びが 汎用・入力の形・印の位置 でない: {dict(zip(marks, at))}"]


def ordered_files() -> dict[str, str]:
    files = project_files(good_rows())
    for version in ("v1", "v2"):  # 入力の形（#1811）も持つ案件
        key = f"docs/{version}/requirements/screens/data/screen-items.csv"
        rows = list(csv.reader(io.StringIO(files[key])))
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(rows[0] + ["入力の形", "選択肢"])
        for row in rows[1:]:
            writer.writerow(row + (["ラジオボタン", "山田、佐藤"] if row[0] == "I-020" else ["", ""]))
        files[key] = out.getvalue()
    return files


def old_spec_loop(world, root: Path, script: Path | None = None) -> Path:
    """`marked_option` を消した spec-loop の写しと、その隣の screen-spec の写し。走らせる本体のパスを返す。"""
    shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
    if script is not None:
        shutil.copy2(script, root / "screen-spec" / "scripts" / TARGET)
    slides = root / "spec-loop" / "scripts" / "qa-to-pptx.py"
    source = slides.read_text(encoding="utf-8")
    before = "def marked_option(option: str, label: str) -> str:"
    if source.count(before) != 1:
        raise RuntimeError(f"写した qa-to-pptx.py に {before!r} がちょうど 1 回無い")
    slides.write_text(source.replace(before, "def _marked_option_gone(option: str, label: str) -> str:")
                      .replace("lines_of(marked_option(", "lines_of(_marked_option_gone("), encoding="utf-8")
    return root / "screen-spec" / "scripts" / TARGET


def test_cases(world, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}
    spec_loop = (script.parent.parent.parent if script else world.plugins) / "spec-loop"

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        results["good"] = good_problems(world.run(world.project("good", project_files(good_rows())), script), spec_loop)
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files()), script))
    if want("unmarked"):
        results["unmarked"] = (["試料: 末尾に印の付く下位の行が 3 件より少ない"] if len(UNMARKED_ROWS) < 3 else []) + absent_problems(
            world.run(world.project("unmarked", project_files(UNMARKED_ROWS)), script))
    if want("order"):
        results["order"] = order_problems(world.run(world.project("order", ordered_files()), script))
    if want("old") or want("old-quiet"):
        base = world.tmp / "old" / str(world.count)
        old = old_spec_loop(world, base, script)
        if want("old"):
            results["old"] = absent_problems(world.run(world.project("old", project_files(good_rows())), old), warned=True)
        if want("old-quiet"):
            quiet = TB.base_files()
            quiet[QA_KEY] = TB.QA_HEAD + "Q-R-005,要求確定,顧客名の長さ,A: 30 文字 / B: 60 文字,なし,理由,未回答,—,確認中,\n"
            results["old-quiet"] = absent_problems(world.run(world.project("old-quiet", quiet), old))
    return results


def hook_problems(world, work: Path) -> list[str]:
    """正本のフックが作るサイトのモックにも印の位置が載る。"""
    files = TP.base_files()
    files[QA_KEY] += rows_csv([TQ.SUB_ROWS[0]])
    root, _, _, env = TP.project(work, world.screen_spec, files)
    pages = {"mocks.md": (root / "docs" / "mocks.md").read_text(encoding="utf-8"), **TP.spec_pages(root)}
    _, _, warnings = TP.build(root, env, pages)
    problems = [f"警告: {warnings}"] if warnings else []
    option = recommended_option(TQ.SUB_ROWS[0])
    mock = root / "build" / "mkdocs" / "mock" / "v1" / "index.html"
    if not mock.is_file():
        return problems + ["サイトのモック v1 が無い"]
    page = mock.read_text(encoding="utf-8")
    got = TB.embedded(page).get("agendaMarks")
    if got != {TQ.SUB_ROWS[0][0]: {option: TQ.SUB_EXPECTED[0]}}:
        problems.append(f"サイトのモックに印の位置が載らない: {got}")
    if MARKS[0] not in page:
        problems.append("サイトのモックに印の位置の描き方が載らない")
    return problems


def reference_mismatches(module, mock_md: str) -> list[str]:
    problems = []
    section = TB.section(mock_md, "## レビュー会の進め方")
    cells = TB.table_cells(section)

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("推奨の印", f"`{module.AGENDA_MARK}`", cells.get("推奨の印"))
    same("汎用の描き方の印", True, f'"{module.AGENDA_MARK}"' in module.APP)
    same("埋め込みの鍵", "`agendaMarks`" in (cells.get("埋め込み") or ""), 'data["agendaMarks"]' in Path(module.__file__).read_text(encoding="utf-8"))
    same("見分け方", "`marked_option`" in (cells.get("見分け方") or ""), True)
    same("下位を持つ選択肢の位置", "下位の括弧の前" in (cells.get("下位の選択肢を持つ推奨の選択肢") or ""), True)
    return problems


REFERENCE_MUTATIONS = [
    ("| 推奨の印 | `（推奨）` |", "| 推奨の印 | `［推奨］` |"),
    ("| 埋め込み | 印の位置が末尾でない選択肢だけ、`agendaMarks`", "| 埋め込み | 印の位置が末尾でない選択肢だけ、`marks`"),
    ("spec-loop の `qa-to-pptx.py` の `marked_option`（レビュー会の PPTX と同じ。", "spec-loop の `qa-to-pptx.py`（レビュー会の PPTX と同じ。"),
    ("印を親の選択肢の文の直後・下位の括弧の前に 1 つ付ける", "印を末尾に 1 つ付ける"),
]

# 本体の変異（名前, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("印の位置を埋め込まない", "    if marks:\n        data[\"agendaMarks\"] = marks", "    if False:\n        data[\"agendaMarks\"] = marks", "good"),
    ("印の位置の描き方を載せない", '    mark_script = f"<script>{AGENDA_MARK_APP}</script>\\n" if marked else ""\n', '    mark_script = ""\n', "good"),
    ("印の位置を変える選択肢の無い案件にも描き方を載せる", '    mark_script = f"<script>{AGENDA_MARK_APP}</script>\\n" if marked else ""\n',
     '    mark_script = f"<script>{AGENDA_MARK_APP}</script>\\n"\n', "absent"),
    ("空の印の位置も埋め込む", "    if marks:\n        data[\"agendaMarks\"] = marks", "    if True:\n        data[\"agendaMarks\"] = marks", "unmarked"),
    ("末尾の印の選択肢も埋め込む", "        if marked != option + AGENDA_MARK:\n", "        if True:\n", "unmarked"),
    ("印の位置の描き方を汎用の描き方の前に置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}{mark_script}\n",
     "{mark_script}<script>{APP}</script>{input_script}{reveal_script}{frame_script}\n", "good"),
    ("印の位置の描き方を入力の形の描き方の前に置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}{mark_script}\n",
     "<script>{APP}</script>{mark_script}{input_script}{reveal_script}{frame_script}\n", "order"),
    ("D- を外す前の行から引く", '    marks = agenda_marks(data["qa"], agenda_numbers,', '    marks = agenda_marks([dict(r, No=n) for n, r in shared.items()], agenda_numbers,', "good"),
    ("推奨でない選択肢にも付ける", '(no, option, by_no[no]["推奨"]) for no in agenda if no in by_no and by_no[no].get("推奨") and by_no[no].get("選択肢")\n'
     '              for option in by_no[no]["選択肢"].split(separator) if option.startswith(by_no[no]["推奨"] + ":")]',
     '(no, option, option.split(":")[0]) for no in agenda if no in by_no and by_no[no].get("推奨") and by_no[no].get("選択肢")\n'
     '              for option in by_no[no]["選択肢"].split(separator)]', "good"),
    ("見分け方を写す（最後の括弧の前に置く）", "        marked = marked_option(option, label)\n",
     "        marked = option[:option.rfind(\"（\")] + AGENDA_MARK + option[option.rfind(\"（\"):] if \"（\" in option else option + AGENDA_MARK\n", "good"),
    ("marked_option が無ければ止まる", '    marked_option = getattr(load_qa_slides(spec_loop), "marked_option", None)\n',
     '    marked_option = load_qa_slides(spec_loop).marked_option\n', "old"),
    ("marked_option が無くても警告しない", "    if marked_option is None:\n        warnings.append(", "    if marked_option is None:\n        (", "old"),
    ("推奨の選択肢が無くても qa-to-pptx を読んで警告する", "    if not picked:\n        return {}\n", "", "old-quiet"),
]


def mutation_results(world) -> list[tuple[str, bool, str]]:
    out = []
    source = (SCREEN_SPEC / "scripts" / TARGET).read_text(encoding="utf-8")
    for index, (name, before, after, case) in enumerate(MUTATIONS):
        if source.count(before) != 1:
            out.append((name, False, f"壊す箇所が本体に {source.count(before)} 回現れる"))
            continue
        root = world.tmp / "mut" / str(index)
        shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
        (root / "screen-spec" / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
        problems = test_cases(world, root / "screen-spec" / "scripts" / TARGET, only=[case]).get(case, [])
        out.append((name, bool(problems), problems[0] if problems else f"試料 {case} が緑のまま"))
    return out


# ---- 手元で回す部分

PAGE_PROBE = r"""async function () {
  await new Promise((r) => setTimeout(r, 120));
  const out = { view: document.documentElement.classList.contains('view-app'), lists: {} };
  document.querySelectorAll('#agenda-list > li').forEach((li) => {
    out.lists[li.getAttribute('data-agenda')] = Array.from(li.querySelectorAll('ul.options > li')).map((o) => o.textContent);
  });
  return out;
}"""


def browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    repo = world.project(f"{tag}-browser", project_files(good_rows()))
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "page", "path": path}, {"name": "app", "path": path, "query": "?view=app"}],
                                "probe": PAGE_PROBE, "realClicks": []}, ensure_ascii=False), encoding="utf-8")
    probe = world.tmp / f"{tag}-probe.mjs"
    probe.write_text(TS.PROBE, encoding="utf-8")
    result = world.tmp / f"{tag}-result.json"
    proc = subprocess.run([node, str(probe), chrome, str(plan), str(result)], capture_output=True, text=True, timeout=150)
    if proc.returncode != 0 or not result.is_file():
        return None, f"node が失敗した: {proc.returncode} {(proc.stdout + proc.stderr)[-300:]}"
    out = json.loads(result.read_text(encoding="utf-8"))
    if "error" in out:
        return None, out["error"]
    rows: list[tuple[str, bool, str]] = []

    def row(what: str, ok: bool, detail: object = "") -> None:
        rows.append((what, bool(ok), json.dumps(detail, ensure_ascii=False)[:300] if not isinstance(detail, str) else detail[:300]))

    want = expected_marks()
    for label in ("page", "app"):
        p = out["results"][label]
        tagged = "?view=app で" if label == "app" else ""
        if label == "app":
            row("?view=app で開いている", p.get("view") is True, p.get("view"))
        lists = p.get("lists", {})
        for row_ in good_rows():
            no, rec = row_[0], row_[4]
            shown = lists.get(no)
            if shown is None:
                row(f"{tagged}{no} がレビュー会の進め方に載る", False, sorted(lists))
                continue
            expected = []
            shared = next(r for r in TB.embedded(got["page"])["qa"] if r["No"] == no)  # D- を外した後の選択肢
            for option in shared["選択肢"].split(SEPARATOR):
                if option.startswith(rec + ":"):
                    expected.append(want.get(no, {}).get(option, option + MARK))
                else:
                    expected.append(option)
            row(f"{tagged}{no} の選択肢の文が、推奨の選択肢だけ marked_option の位置に印を付けた文", shown == expected, {"shown": shown, "expected": expected})
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 2 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 2,
        "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("置き換えない", "          if (o.textContent === option + ", "          if (false && o.textContent === option + ", "の選択肢の文が"),
    ("質問の番号を取り違える", '      if (li.getAttribute("data-agenda") !== no) return;', '      if (li.getAttribute("data-agenda") === no) return;', "の選択肢の文が"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-agenda-browser-") as tmp:
        world = TS.World(Path(tmp))
        rows, why = browser_rows(world, chrome, node)
        if rows is None:
            print(why)
            return 3
        controls = []
        source = (SCREEN_SPEC / "scripts" / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after, expect) in enumerate(BROWSER_MUTATIONS):
            if source.count(before) != 1:
                controls.append((name, False, f"壊す箇所が {source.count(before)} 回現れる"))
                continue
            root = world.tmp / "bmut" / str(index)
            shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
            script = root / "screen-spec" / "scripts" / TARGET
            script.write_text(source.replace(before, after), encoding="utf-8")
            got, why = browser_rows(world, chrome, node, script)
            if got is None:
                controls.append((name, False, why))
                continue
            caught = [what for what, ok, _ in got if not ok and expect in what]
            controls.append((name, bool(caught), caught[0] if caught else "NG にならなかった"))
    print("| 確かめたこと | 結果 |")
    print("| --- | --- |")
    for what, ok, detail in rows:
        print(f"| {what} | {'OK' if ok else 'NG: ' + detail} |")
    print("\n陽性対照（本体を壊したモックでは、その行が NG になる）:\n")
    print("| 壊し方 | 結果 |")
    print("| --- | --- |")
    for name, ok, detail in controls:
        print(f"| {name} | {'NG になった（' + detail + '）' if ok else '捕まえられなかった: ' + detail} |")
    bad = [r for r in rows if not r[1]] + [c for c in controls if not c[1]]
    print(f"\n{len(rows)} 項目・陽性対照 {len(controls)} 件・失敗 {len(bad)} 件（Chrome: {chrome}・node: {node}）")
    return 1 if bad else 0


# ---- 本体

def main() -> int:
    if sys.argv[1:] == ["--browser"]:
        return browser()
    if sys.argv[1:]:
        print(__doc__.splitlines()[2] if __doc__ else "usage", file=sys.stderr)
        return 2
    failures: list[str] = []
    if not isinstance(TQ.SUB_EXAMPLE, tuple):
        failures.append(f"原本の例の行を読めない（test-qa-to-pptx.py の SUB_EXAMPLE）: {TQ.SUB_EXAMPLE}")
    with tempfile.TemporaryDirectory(prefix="build-mock-agenda-test-") as tmp:
        world = TS.World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "absent", "unmarked", "order", "old", "old-quiet"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        work = world.tmp / "hook"
        failures += [f"MkDocs のフック: {p}" for p in hook_problems(world, work)]
        if (world.plugins / "design-system-loaded").exists() or (work / "plugins" / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_agenda_reference")
        mock_md = (SCREEN_SPEC / "references" / "mock.md").read_text(encoding="utf-8")
        failures += [f"原本と食い違う: {p}" for p in reference_mismatches(module, mock_md)]
        for before, after in REFERENCE_MUTATIONS:
            if mock_md.count(before) != 1:
                failures.append(f"原本の変異の箇所が mock.md にちょうど 1 回無い: {before!r}")
            elif not reference_mismatches(module, mock_md.replace(before, after)):
                failures.append(f"mock.md を崩しても食い違いが出ない: {before!r}")
        for name, caught, detail in mutation_results(world):
            if not caught:
                failures.append(f"変異「{name}」を捕まえられない: {detail}")
    print(f"試料 {len(results)} 件・変異 {len(MUTATIONS)} 件・原本の変異 {len(REFERENCE_MUTATIONS)} 件")
    if failures:
        print("\n".join(f"NG: {f}" for f in failures))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
