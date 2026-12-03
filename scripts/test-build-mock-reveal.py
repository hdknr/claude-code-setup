#!/usr/bin/env python3
"""`build-mock.py` の押すと出すまとまり（#1812）の回帰テスト。

    python3 scripts/test-build-mock-reveal.py              # CI で回す部分（埋め込み・印・置き場所・MkDocs のフック・原本との一致・変異）
    python3 scripts/test-build-mock-reveal.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、ボタンを押してまとまりを出す）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`）。正本の試料は `test-build-mock.py` の `base_files()` の遷移の表（v1・v2）に
押すと出すまとまりの列（`check-screens.py` の `REVEAL_COLUMN`）を足し、v2 に次を足したもの:

- 画面 `S-002`（form）に、まとまり `詳細` の入力 `I-023` と、それを出すボタン `I-022`（遷移 `T-020`。遷移元と遷移先が `S-002`。セルに `D-` の注記）と、
  同じ画面に留まるだけのボタン `I-029`（遷移 `T-023`。出すまとまりは空）。
- タブの画面 `S-005`（`S-003` のタブ）に、まとまり `補足` の表示 `I-051` と、それを出すボタン `I-052`（遷移 `T-021`）。
- 画面 `S-003` に、まとまり `未定の詳細` の表示 `I-054` と、ボタン `I-053`（遷移 `T-022`。出すまとまりが `未定（Q-R-003）`——隠さない）。
- 遷移元と遷移先が違う遷移 `T-024`（`S-001` → `S-008`。出すまとまり `操作`——同じ画面に留まらないので出さない）。
- 入口の画面 `S-001` に、まとまり `絞り込みの詳細` の表示 `I-016` と、それを出すボタン `I-018`（遷移 `T-025`）——置いた時点の画面（入口）でも隠すことを見る。

一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる（足場は `test-build-mock-samples.py` を読み込む）。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**——出すまとまり（遷移の番号 → まとまり・画面 → 押すまで隠すまとまり）がテストの書いた期待のとおりに埋め込まれ、`D-` が外れ、空の値と重なりが除かれ、
   未定のセルと遷移元と遷移先が違う遷移は入らない。遷移の行に `出すまとまり` が入る。描き方の JS が汎用の描き方・入力の形の描き方の後ろ（外枠の描き方の前）に載り、
   外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **列を持たない案件・列が空の案件**——出すまとまりの JSON・JS が無い（列を持たない案件が前と同じバイトであることは差分テストが見る——計画ファイル `docs/plans/issue-1812.md`）。
3. **MkDocs のフック**——`write-screens.py mkdocs` で登録した正本のフックを偽の `File` で呼び、サイトのモックに出すまとまりと描き方が載り、節 `5. 操作とアクション` の `結果` の後ろに列が出る
   （`test-screen-spec-pages.py` の足場を読み込む）。
4. **本体の定数が `references/mock.md` の「押すと出すまとまり（#1812）」と一致する**（崩すと不一致になる陽性対照つき）。
5. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
押すまで隠れること・押すと出ること・同じ画面に留まる遷移の描き直しで出したままのこと・ほかの画面へ移って戻ると（遷移でも `#screen=` でも）また隠れること・タブの画面・
未定のセルのまとまりは隠さないこと・`?view=app`・利用者の押下（CDP のマウス）を見る。本体を壊したモックで NG になる陽性対照も回す。道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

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


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_reveal")
TS = load(REAL_REPO / "scripts" / "test-build-mock-samples.py", "test_build_mock_samples_for_reveal")
TP = TS.TP

DATA = "requirements/screens/data/"
EXTERNAL = TS.EXTERNAL
COLUMN = "出すまとまり"

# v2 に足す項目と遷移（遷移の行の末尾に出すまとまり）
V2_ITEMS = ("I-022,S-002,操作,3,詳しく入れる,ボタン,,,,,,,,F-002\n"
            "I-023,S-002,詳細,1,備考,入力,備考の欄,なし,いいえ,,,,,F-002\n"
            "I-029,S-002,操作,4,下書き,ボタン,,,,,,,,F-002\n"
            "I-051,S-005,補足,2,注記,表示,明細の注記,注記の例,,,,,,F-001\n"
            "I-052,S-005,操作,3,補足を出す,ボタン,,,,,,,,F-001\n"
            "I-053,S-003,操作,4,未定の詳細を出す,ボタン,,,,,,,,F-001\n"
            "I-054,S-003,未定の詳細,5,未定の注記,表示,注記,未定の注記の例,,,,,,F-001\n"
            "I-016,S-001,絞り込みの詳細,7,詳しい条件,表示,条件の説明,条件の例,,,,,,F-001\n"
            "I-018,S-001,操作,8,条件を出す,ボタン,,,,,,,,F-001\n")
V2_TRANSITIONS = ("T-020,S-002,I-022,,,S-002,,F-002,詳細（D-S-001）、、詳細\n"
                  "T-021,S-005,I-052,,,S-005,,F-001,補足\n"
                  "T-022,S-003,I-053,,,S-003,,F-001,未定（Q-R-003）\n"
                  "T-023,S-002,I-029,,,S-002,下書きを保存した,F-002,\n"
                  "T-024,S-001,I-014,,,S-008,,F-001,操作\n"
                  "T-025,S-001,I-018,,,S-001,,F-001,絞り込みの詳細\n")
EXPECTED = {"transitions": {"T-020": ["詳細"], "T-021": ["補足"], "T-025": ["絞り込みの詳細"]},
            "screens": {"S-002": ["詳細"], "S-005": ["補足"], "S-001": ["絞り込みの詳細"]}}
MARKS = ("var V = DATA.reveals;",)
ABSENT_MARKS = ('"reveals"', "DATA.reveals", "data-reveal")
FRAME_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n外枠,入力\n"


def with_column(text: str, values: dict[str, str] | None = None) -> str:
    """遷移の表に押すと出すまとまりの列を足す（見出し行の core の列の直後＝最後）。"""
    rows = list(csv.reader(io.StringIO(text)))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(rows[0] + [COLUMN])
    for row in rows[1:]:
        writer.writerow(row + [(values or {}).get(row[0], "")])
    return out.getvalue()


def project_files(column: bool = True, reveals: bool = True) -> dict[str, str]:
    files = TB.base_files()
    if column:
        for version in ("v1", "v2"):
            key = f"docs/{version}/{DATA}transitions.csv"
            files[key] = with_column(files[key])
        if reveals:
            files[f"docs/v2/{DATA}transitions.csv"] += V2_TRANSITIONS
    if reveals:
        files[f"docs/v2/{DATA}screen-items.csv"] += V2_ITEMS
    return files


def good_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    problems = []
    if data.get("reveals") != EXPECTED:
        problems.append(f"埋め込んだ出すまとまりが期待と違う: {json.dumps(data.get('reveals'), ensure_ascii=False)[:600]}")
    row = next((r for r in data.get("transitions", []) if r.get("番号") == "T-021"), {})
    if row.get(COLUMN) != "補足":
        problems.append(f"遷移の行に出すまとまりが入らない: {row}")
    if any("D-" in r.get(COLUMN, "") for r in data.get("transitions", [])):
        problems.append("遷移の行の出すまとまりに D- の番号が残る")
    for mark in MARKS:
        if mark not in page:
            problems.append(f"出すまとまりの描き方が載らない: {mark}")
    if MARKS[0] in page and page.index(MARKS[0]) < page.index("var RENDERERS = window.screenSpecRenderers"):
        problems.append("出すまとまりの描き方が汎用の描き方より前にある")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"書いたファイルが {result['built']}")
    if result["wrote_elsewhere"]:
        problems.append("出力のほかを書いた")
    return problems


def absent_problems(result: dict, rows_have_column: bool) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    found = [mark for mark in ABSENT_MARKS if mark in page]
    problems = [f"出すまとまりを持たないのに出すまとまりの印がある: {found}"] if found else []
    row = next((r for r in TB.embedded(page).get("transitions", []) if r.get("番号") == "T-001"), {})
    if (COLUMN in row) != rows_have_column:
        problems.append(f"遷移の行の出すまとまりの列が{'無い' if rows_have_column else '在る'}: {row}")
    return problems


def order_problems(result: dict) -> list[str]:
    """入力の形と外枠を持つ案件——描き方は 汎用・入力の形・出すまとまり・外枠 の順（外枠が行ごと動かす前に、まとまりの画面を決める）。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    marks = ("var RENDERERS = window.screenSpecRenderers", "var P = DATA.inputs;", MARKS[0], "DATA.frame")
    at = [page.find(mark) for mark in marks]
    return [] if -1 not in at and at == sorted(at) else [f"描き方の並びが 汎用・入力の形・出すまとまり・外枠 でない: {dict(zip(marks, at))}"]


def ordered_files() -> dict[str, str]:
    files = project_files()
    files[TB.SETTINGS_V1] = FRAME_SETTINGS
    for version in ("v1", "v2"):  # 入力の形（#1811）も持つ案件
        key = f"docs/{version}/{DATA}screen-items.csv"
        rows = list(csv.reader(io.StringIO(files[key])))
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(rows[0] + ["入力の形", "選択肢"])
        for row in rows[1:]:
            writer.writerow(row + (["ラジオボタン", "山田、佐藤"] if row[0] == "I-020" else ["", ""]))
        files[key] = out.getvalue()
    return files


def test_cases(world, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        results["good"] = good_problems(world.run(world.project("good", project_files()), script))
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files(column=False, reveals=False)), script), False)
    if want("empty"):
        results["empty"] = absent_problems(world.run(world.project("empty", project_files(reveals=False)), script), True)
    if want("order"):
        results["order"] = order_problems(world.run(world.project("order", ordered_files()), script))
    return results


def hook_problems(world, work: Path) -> list[str]:
    """正本のフックが作るサイトのモックにも出すまとまりが載り、節 5 に列が出る。"""
    files = TP.base_files()
    key = "docs/v1/" + DATA + "transitions.csv"
    files[key] = with_column(files[key])
    files[key] += "T-004,S-002,I-022,,,S-002,,F-002,詳細（D-S-001）\n"
    items = "docs/v1/" + DATA + "screen-items.csv"
    files[items] += "I-022,S-002,操作,3,詳しく入れる,ボタン,,,,,,,,F-002\nI-023,S-002,詳細,4,備考,入力,備考の欄,なし,いいえ,,,,,F-002\n"
    root, _, _, env = TP.project(work, world.screen_spec, files)
    pages = {"mocks.md": (root / "docs" / "mocks.md").read_text(encoding="utf-8"), **TP.spec_pages(root)}
    _, out, warnings = TP.build(root, env, pages)
    problems = [f"警告: {warnings}"] if warnings else []
    for version in ("v1", "v2"):
        mock = root / "build" / "mkdocs" / "mock" / version / "index.html"
        if not mock.is_file():
            return problems + [f"サイトのモック {version} が無い"]
        page = mock.read_text(encoding="utf-8")
        got = TB.embedded(page).get("reveals")
        if got != {"transitions": {"T-004": ["詳細"]}, "screens": {"S-002": ["詳細"]}}:
            problems.append(f"サイトのモック {version} に出すまとまりが載らない: {got}")
        if MARKS[0] not in page:
            problems.append(f"サイトのモック {version} に出すまとまりの描き方が載らない")
    s5 = TP.section(out.get(f"v1/{TP.SD}order-new.md", ""), "5. 操作とアクション")
    if "| 番号 | きっかけ | 操作 | 条件 | 遷移先 | 結果 | 出すまとまり | 根拠 |" not in s5 or "| T-004 | I-022 |  |  | S-002 |  | 詳細 | F-002 |" not in s5:
        problems.append(f"節 5 の 結果 の後ろに出すまとまりの列が出ない（D- を外す）: {s5[:400]}")
    return problems


def reference_mismatches(module, mock_md: str) -> list[str]:
    problems = []
    cells = TB.table_cells(TB.section(mock_md, "## 押すと出すまとまり（#1812）"))

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("列", f"`{module.screens_check.REVEAL_COLUMN}`", cells.get("列"))
    same("出したまとまりの印", "`data-reveal=\"shown\"`" if 'box.setAttribute("data-reveal", open ? "shown" : "hidden");' in module.REVEAL_APP else None,
         cells.get("出したまとまりの印"))
    same("隠したまとまりの印", "`data-reveal=\"hidden\"`" if 'box.setAttribute("data-reveal", open ? "shown" : "hidden");' in module.REVEAL_APP else None,
         cells.get("隠したまとまりの印"))
    shown = TB.table_cells(TB.section(mock_md, "## 共有の層だけを出す")).get("遷移", "")
    same("遷移の埋め込む列の最後", module.SHOWN["transitions"][-1:], shown.replace("`", "").split("・")[-1:])
    return problems


REFERENCE_MUTATIONS = [
    ("| 列 | `出すまとまり` |", "| 列 | `出すもの` |"),
    ("| 出したまとまりの印 | `data-reveal=\"shown\"` |", "| 出したまとまりの印 | `data-shown` |"),
    ("| 隠したまとまりの印 | `data-reveal=\"hidden\"` |", "| 隠したまとまりの印 | `hidden` |"),
    ("`結果`・`根拠`・`出すまとまり` |", "`結果`・`根拠` |"),
]

# 本体の変異（名前, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("出すまとまりを埋め込まない", "    if reveals:\n        data[\"reveals\"]", "    if False:\n        data[\"reveals\"]", "good"),
    ("出すまとまりの描き方を載せない", '    reveal_script = f"<script>{REVEAL_APP}</script>\\n" if revealed else ""\n', '    reveal_script = ""\n', "good"),
    ("出すまとまりの無い案件にも描き方を載せる", '    reveal_script = f"<script>{REVEAL_APP}</script>\\n" if revealed else ""\n',
     '    reveal_script = f"<script>{REVEAL_APP}</script>\\n"\n', "absent"),
    ("出すまとまりの描き方を汎用の描き方の前に置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}",
     "{reveal_script}<script>{APP}</script>{input_script}{frame_script}", "good"),
    ("出すまとまりの描き方を外枠の描き方の後ろに置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}",
     "<script>{APP}</script>{input_script}{frame_script}{reveal_script}", "order"),
    ("出すまとまりの描き方を入力の形の描き方の前に置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}",
     "<script>{APP}</script>{reveal_script}{input_script}{frame_script}", "order"),
    ("未定のセルも出すまとまりにする", "\\\n                or checker.find_markers(screens_check.mask_undecided(value)):", ":", "good"),
    ("遷移元と遷移先が違う遷移も出すまとまりにする", " or source != (row.get(\"遷移先\") or \"\").strip()", "", "good"),
    ("空の値と重なりを除かない", "            if group and group not in groups:\n", "            if True:\n", "good"),
    ("D- を外す前の行から引く", "    reveals = reveals_of(data[\"transitions\"], checker)", "    reveals = reveals_of(list(transitions_raw.values()), checker)", "good"),
    ("遷移の行に列を埋め込まない", '"結果", "根拠", "出すまとまり"],', '"結果", "根拠"],', "good"),
    ("列が空の案件にも空の一覧を埋め込む", "    return {\"transitions\": by_transition, \"screens\": by_screen} if by_transition else {}",
     "    return {\"transitions\": by_transition, \"screens\": by_screen}", "empty"),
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
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  const go = async (id) => { location.hash = '#'; await wait(); location.hash = '#screen=' + encodeURIComponent(id); await wait(); await wait(); };
  const visible = (n) => !!n && getComputedStyle(n).display !== 'none' && n.getClientRects().length > 0;
  const box = (g) => stage.querySelector(`fieldset[data-group="${g}"]`);
  const state = (g) => { const b = box(g); return b ? { mark: b.getAttribute('data-reveal'), visible: visible(b), hidden: b.hidden } : null; };
  const press = async (no) => { const b = stage.querySelector(`button[data-item="${no}"]`); if (b) b.click(); await wait(); await wait(); return !!b; };
  const follow = async (no) => { window.screenSpecMock.follow(no); await wait(); await wait(); };
  const out = { view: document.documentElement.classList.contains('view-app') };
  out.initial = state('絞り込みの詳細');     // 置いた時点の画面（入口）——描き方を置く前に描いた画面にも当てる
  await go('S-002');
  out.before = state('詳細');
  out.other = state('入力');                 // 押すまで隠すまとまりでない——印も無く見える
  out.pressed = await press('I-022');
  out.after = state('詳細');
  out.screen = stage.getAttribute('data-current-screen');
  await press('I-029');                      // 同じ画面に留まる遷移（出すまとまりは空）——描き直しても出したまま
  out.rerender = state('詳細');
  await follow('T-011'); await follow('T-001');   // 遷移でほかの画面へ移って戻る
  out.backByFollow = state('詳細');
  await press('I-022');
  await go('S-001'); await go('S-002');      // #screen= でほかの画面へ移って戻る
  out.backByHash = state('詳細');
  await go('S-005');                         // タブの画面のまとまり
  out.tabBefore = state('補足');
  await press('I-052');
  out.tabAfter = state('補足');
  out.tabScreen = stage.getAttribute('data-current-screen');
  const other = stage.querySelector('button[data-tab="S-006"]');
  if (other) { other.click(); await wait(); await wait(); }
  const back = stage.querySelector('button[data-tab="S-005"]');
  if (back) { back.click(); await wait(); await wait(); }
  out.tabBack = state('補足');
  await go('S-003');
  out.undecided = state('未定の詳細');       // 出すまとまりが未定——隠さない
  return out;
}"""
REAL_SETUP = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  location.hash = '#screen=S-002'; await wait(); await wait();
  const b = document.querySelector('#stage button[data-item="I-022"]');
  if (!b) return { error: 'ボタンが無い' };
  b.scrollIntoView({ block: 'center' }); await wait();
  const r = b.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}"""
REAL_CHECK = r"""async function () {
  await new Promise((r) => setTimeout(r, 120));
  const b = document.querySelector('#stage fieldset[data-group="詳細"]');
  return { mark: b ? b.getAttribute('data-reveal') : null, visible: !!b && getComputedStyle(b).display !== 'none', hash: location.hash };
}"""


def browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    repo = world.project(f"{tag}-browser", project_files())
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "page", "path": path}, {"name": "app", "path": path, "query": "?view=app"}],
                                "probe": PAGE_PROBE,
                                "realClicks": [{"name": "press", "path": path, "setup": REAL_SETUP, "check": REAL_CHECK}]},
                               ensure_ascii=False), encoding="utf-8")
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

    hidden = {"mark": "hidden", "visible": False, "hidden": True}
    shown = {"mark": "shown", "visible": True, "hidden": False}
    for label in ("page", "app"):
        p = out["results"][label]
        tagged = "?view=app で" if label == "app" else ""
        if label == "app":
            row("?view=app で開いている", p.get("view") is True, p.get("view"))
        row(f"{tagged}置いた時点の画面（入口 S-001）の出すまとまり（絞り込みの詳細）も隠れる", p.get("initial") == hidden, p.get("initial"))
        row(f"{tagged}出すまとまり（S-002 の 詳細）は、ボタンを押すまで隠れる", p.get("before") == hidden, p.get("before"))
        row(f"{tagged}出すまとまりでないまとまり（入力）は印も無く見える", p.get("other") == {"mark": None, "visible": True, "hidden": False}, p.get("other"))
        row(f"{tagged}ボタン（I-022）を押すと、同じ画面のまま出すまとまりが出る",
            p.get("pressed") is True and p.get("after") == shown and p.get("screen") == "S-002", {"after": p.get("after"), "screen": p.get("screen")})
        row(f"{tagged}同じ画面に留まるほかの遷移（I-029）で描き直しても、出したまま", p.get("rerender") == shown, p.get("rerender"))
        row(f"{tagged}遷移でほかの画面へ移って戻ると、また隠れる", p.get("backByFollow") == hidden, p.get("backByFollow"))
        row(f"{tagged}#screen= でほかの画面へ移って戻ると、また隠れる", p.get("backByHash") == hidden, p.get("backByHash"))
        row(f"{tagged}タブの画面（S-005）の出すまとまりも、押すまで隠れ、押すと出る",
            p.get("tabBefore") == hidden and p.get("tabAfter") == shown and p.get("tabScreen") == "S-005", {k: p.get(k) for k in ("tabBefore", "tabAfter", "tabScreen")})
        row(f"{tagged}ほかのタブへ移って戻ると、タブの画面の出すまとまりはまた隠れる", p.get("tabBack") == hidden, p.get("tabBack"))
        row(f"{tagged}出すまとまりのセルが未定（T-022）なら、まとまりを隠さない", p.get("undecided") == {"mark": None, "visible": True, "hidden": False}, p.get("undecided"))
    rr = out["results"].get("press") or {}
    row("利用者の押下（CDP のマウス）でボタン（I-022）を押すと、同じ画面のまま出すまとまりが出る",
        rr.get("mark") == "shown" and rr.get("visible") is True and rr.get("hash") == "#screen=S-002", rr)
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 3 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 3,
        "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("押した遷移でまとまりを出さない", '        V.transitions[t["番号"]].forEach(function (g) { shown[last + "\\n" + g] = true; });\n', "", "を押すと、同じ画面のまま"),
    ("隠さない", '      box.hidden = !open;\n      box.style.display = open ? "" : "none";', "      void 0;", "ボタンを押すまで隠れる"),
    ("ほかの画面へ移っても出したまま", '      if (t["遷移先"] !== last) { shown = {}; last = t["遷移先"]; }', '      last = t["遷移先"];', "遷移でほかの画面へ移って戻ると"),
    ("遷移を通らずに移っても出したまま", '    if (now !== last) { shown = {}; last = now; }', '    last = now;', "#screen= でほかの画面へ移って戻ると"),
    ("置いた時点の画面に当てない", "  sync();  // 置いた時点の画面\n", "", "置いた時点の画面"),
    ("タブの画面を根の画面と取り違える", 'box.closest("[data-tab-panel], [data-dialog], [data-screen-root]")', 'box.closest("[data-screen-root]")', "タブの画面（S-005）"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-reveal-browser-") as tmp:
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
    with tempfile.TemporaryDirectory(prefix="build-mock-reveal-test-") as tmp:
        world = TS.World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "absent", "empty", "order"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        work = world.tmp / "hook"
        failures += [f"MkDocs のフック: {p}" for p in hook_problems(world, work)]
        if (world.plugins / "design-system-loaded").exists() or (work / "plugins" / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_reveal_reference")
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
