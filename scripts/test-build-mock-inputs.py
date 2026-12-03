#!/usr/bin/env python3
"""`build-mock.py` の入力の形（#1811）の回帰テスト。

    python3 scripts/test-build-mock-inputs.py              # CI で回す部分（埋め込み・印・置き場所・原本との一致・変異）
    python3 scripts/test-build-mock-inputs.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、ラジオボタンと選択を選ぶ）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`）。正本の試料は `test-build-mock.py` の `base_files()` の項目の表（v1・v2）に
入力の形と選択肢の列（`check-screens.py` の `INPUT_COLUMNS`）を足し、入力の項目 `I-020`（ラジオボタン。遷移の きっかけ）に選択肢を書き、
`I-017`（入口の画面のラジオボタン）・`I-024`（選択。例が空）・`I-025`（ラジオボタン。選択肢が未定）・`I-026`（選択。選択肢に `D-` の番号）・
`I-027`（ラジオボタン。空の選択肢と重なり）・`I-033`（表示の項目に書いた入力の形——描かない）を足したもの。
一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる（足場は `test-build-mock-samples.py` を読み込む）。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**——入力の形（項目の番号 → 形と選択肢）がテストの書いた期待のとおりに埋め込まれ、選択肢から `D-` が外れ、空の値と重なりが除かれ、
   未定の選択肢と入力でない項目は入らない。項目の行に `入力の形`・`選択肢` が入る。入力の形の描き方の JS・CSS が汎用の描き方の後ろ（外枠の描き方の前）に載り、
   外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **列を持たない案件・列が空の案件**——入力の形の JSON・JS・CSS が無い（列を持たない案件が前と同じバイトであることは差分テストが見る——計画ファイル `docs/plans/issue-1811.md`）。
3. **本体の定数が `references/mock.md` の「入力の形（#1811）」と一致する**（崩すと不一致になる陽性対照つき）。
4. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
ラジオボタン・選択の描き方と最初の選び・選ぶと入力の値になること・画面を移って戻っても選んだままのこと・「（選ぶ）」の選び直し・外枠のまとめ・見本の値・未定の選択肢・`?view=app`・
利用者の押下（CDP のマウス）を見る。本体を壊したモックで NG になる陽性対照も回す。道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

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


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_inputs")
TS = load(REAL_REPO / "scripts" / "test-build-mock-samples.py", "test_build_mock_samples_for_inputs")

DATA = "requirements/screens/data/"
EXTERNAL = TS.EXTERNAL
COLUMNS = ["入力の形", "選択肢"]

# 項目の番号 → (入力の形, 選択肢)。書かない項目は空のまま
FORMS = {"I-020": ("ラジオボタン", "山田、佐藤、鈴木")}
# v2 に足す項目（行の末尾に入力の形と選択肢）
V2_ADDED = ("I-017,S-001,絞り込み,7,表示件数,入力,一覧に出す件数,10,はい,,,,,F-001,ラジオボタン,10、50\n"
            "I-024,S-002,入力,5,経路,入力,通信の経路,,はい,,,,,F-002,選択,HTTP、MQTT\n"
            "I-025,S-002,入力,6,方式,入力,送る方式,,いいえ,,,,,F-002,ラジオボタン,未定（Q-R-003）\n"
            "I-026,S-002,入力,7,区分,入力,受注の区分,B,いいえ,,,,,F-002,選択,A（D-S-001）、B\n"
            "I-027,S-002,入力,8,地域,入力,届け先の地域,東,いいえ,,,,,F-002,ラジオボタン,東、、西、東\n"
            "I-028,S-002,入力,9,速さ,入力,届ける速さ,,いいえ,,,,,F-002,選択,速い、遅い\n"
            "I-033,S-003,概要,4,状態,表示,受注の状態,受付,,,,,,F-001,ラジオボタン,受付、出荷\n")
EXPECTED = {
    "radio": "ラジオボタン",
    "select": "選択",
    "placeholder": "（選ぶ）",
    "items": {
        "I-020": {"form": "ラジオボタン", "choices": ["山田", "佐藤", "鈴木"]},
        "I-017": {"form": "ラジオボタン", "choices": ["10", "50"]},
        "I-024": {"form": "選択", "choices": ["HTTP", "MQTT"]},
        "I-026": {"form": "選択", "choices": ["A", "B"]},
        "I-027": {"form": "ラジオボタン", "choices": ["東", "西"]},
        "I-028": {"form": "選択", "choices": ["速い", "遅い"]},
    },
}
MARKS = ('<style id="screen-spec-inputs">', "var P = DATA.inputs;", "#stage .mock-choices")
ABSENT_MARKS = ('"inputs"', "screen-spec-inputs", "mock-choices", "DATA.inputs", "（選ぶ）")
FRAME_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n外枠,入力\n"


def with_columns(text: str, forms: dict[str, tuple[str, str]]) -> str:
    """項目の表に入力の形と選択肢の列を足す（見出し行の core の列の直後＝最後）。"""
    rows = list(csv.reader(io.StringIO(text)))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(rows[0] + COLUMNS)
    for row in rows[1:]:
        writer.writerow(row + list(forms.get(row[0], ("", ""))))
    return out.getvalue()


def project_files(columns: bool = True, forms: bool = True) -> dict[str, str]:
    files = TB.base_files()
    if columns:
        for version in ("v1", "v2"):
            key = f"docs/{version}/{DATA}screen-items.csv"
            files[key] = with_columns(files[key], FORMS if forms else {})
        if forms:
            files[f"docs/v2/{DATA}screen-items.csv"] += V2_ADDED
    return files


def good_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    problems = []
    if data.get("inputs") != EXPECTED:
        problems.append(f"埋め込んだ入力の形が期待と違う: {json.dumps(data.get('inputs'), ensure_ascii=False)[:600]}")
    if "D-" in json.dumps(data.get("inputs"), ensure_ascii=False):
        problems.append("選択肢に D- の番号が残る")
    row = next((r for r in data.get("items", []) if r.get("番号") == "I-020"), {})
    if (row.get("入力の形"), row.get("選択肢")) != ("ラジオボタン", "山田、佐藤、鈴木"):
        problems.append(f"項目の行に入力の形と選択肢が入らない: {row}")
    for mark in MARKS:
        if mark not in page:
            problems.append(f"入力の形の描き方が載らない: {mark}")
    if "var P = DATA.inputs;" in page and page.index("var P = DATA.inputs;") < page.index("var RENDERERS = window.screenSpecRenderers"):
        problems.append("入力の形の描き方が汎用の描き方より前にある")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"書いたファイルが {result['built']}")
    if result["wrote_elsewhere"]:
        problems.append("出力のほかを書いた")
    return problems


def absent_problems(result: dict, rows_have_columns: bool) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    found = [mark for mark in ABSENT_MARKS if mark in page]
    problems = [f"入力の形を持たないのに入力の形の印がある: {found}"] if found else []
    row = next((r for r in TB.embedded(page).get("items", []) if r.get("番号") == "I-020"), {})
    if ("入力の形" in row) != rows_have_columns:
        problems.append(f"項目の行の入力の形の列が{'無い' if rows_have_columns else '在る'}: {row}")
    return problems


def frame_problems(result: dict) -> list[str]:
    """外枠を描く案件——入力の形の描き方は汎用の描き方の後ろ・外枠の描き方の前（外枠が行ごと動かす前に当てる）。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    marks = ("var RENDERERS = window.screenSpecRenderers", "var P = DATA.inputs;", "DATA.frame")
    at = [page.find(mark) for mark in marks]
    return [] if -1 not in at and at == sorted(at) else [f"描き方の並びが 汎用・入力の形・外枠 でない: {dict(zip(marks, at))}"]


def test_cases(world, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        results["good"] = good_problems(world.run(world.project("good", project_files()), script))
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files(columns=False)), script), False)
    if want("free"):
        results["free"] = absent_problems(world.run(world.project("free", project_files(forms=False)), script), True)
    if want("frame"):
        files = project_files()
        files[TB.SETTINGS_V1] = FRAME_SETTINGS
        results["frame"] = frame_problems(world.run(world.project("frame", files), script))
    return results


def reference_mismatches(module, mock_md: str) -> list[str]:
    problems = []
    cells = TB.table_cells(TB.section(mock_md, "## 入力の形（#1811）"))

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("ラジオボタンで描く入力の形", f"`{module.screens_check.INPUT_FORMS[0]}`", cells.get("ラジオボタンで描く入力の形"))
    same("選択で描く入力の形", f"`{module.screens_check.INPUT_FORMS[1]}`", cells.get("選択（`<select>`）で描く入力の形"))
    same("選択の最初の選び", f"`{module.INPUT_PLACEHOLDER}`", cells.get("選択の最初の値が選択肢に無いときの選び"))
    shown = TB.table_cells(TB.section(mock_md, "## 共有の層だけを出す")).get("項目", "")
    same("項目の埋め込む列の入力の形と選択肢", module.SHOWN["items"][-3:-1], shown.replace("`", "").split("・")[-3:-1])  # 最後は 出す利用者（#1813）
    return problems


REFERENCE_MUTATIONS = [
    ("| ラジオボタンで描く入力の形 | `ラジオボタン` |", "| ラジオボタンで描く入力の形 | `ラジオ` |"),
    ("| 選択（`<select>`）で描く入力の形 | `選択` |", "| 選択（`<select>`）で描く入力の形 | `プルダウン` |"),
    ("| 選択の最初の値が選択肢に無いときの選び | `（選ぶ）` |", "| 選択の最初の値が選択肢に無いときの選び | `（選んでください）` |"),
    ("`絞り込み`・`根拠`・`入力の形`・`選択肢`・`出す利用者` |", "`絞り込み`・`根拠`・`出す利用者` |"),
]

# 本体の変異（名前, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("入力の形を埋め込まない", "    if inputs:\n        data[\"inputs\"]", "    if False:\n        data[\"inputs\"]", "good"),
    ("入力の形の描き方を載せない", '    input_script = f"<script>{INPUT_APP}</script>\\n" if picked else ""\n', '    input_script = ""\n', "good"),
    ("入力の形の無い案件にも CSS を載せる", '    input_style = f\'\\n<style id="screen-spec-inputs">{INPUT_STYLE}</style>\' if picked else ""\n',
     '    input_style = f\'\\n<style id="screen-spec-inputs">{INPUT_STYLE}</style>\'\n', "absent"),
    ("入力の形の描き方を汎用の描き方の前に置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}", "{input_script}<script>{APP}</script>{reveal_script}{frame_script}", "good"),
    ("入力の形の描き方を外枠の描き方の後ろに置く", "<script>{APP}</script>{input_script}{reveal_script}{frame_script}", "<script>{APP}</script>{reveal_script}{frame_script}{input_script}", "frame"),
    ("未定の選択肢も選ぶ形にする", " or checker.find_markers(screens_check.mask_undecided(choices)):", ":", "good"),
    ("空の選択肢と重なりを除かない", "            if value and value not in values:\n", "            if True:\n", "good"),
    ("D- を外す前の行から引く", "    inputs = inputs_of(data[\"items\"], checker)", "    inputs = inputs_of(list(items_raw.values()), checker)", "good"),
    ("入力でない項目も選ぶ形にする", "        if item.get(\"種類\") != screens_check.INPUT:\n            continue\n        form",
     "        if False:\n            continue\n        form", "good"),
    ("項目の行に列を埋め込まない", '"並び替え", "絞り込み", "根拠", "入力の形", "選択肢", "出す利用者"],', '"並び替え", "絞り込み", "根拠", "出す利用者"],', "good"),
    ("入力の形の列を持たない案件にも空の一覧を埋め込む", "    if inputs:\n        data[\"inputs\"]", "    if True:\n        data[\"inputs\"]", "free"),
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
  const input = (no) => stage.querySelector(`input[type="text"][data-item="${no}"]`);
  const holder = (no) => stage.querySelector(`[data-choices-for="${no}"]`);
  const shape = (no) => {
    const h = holder(no), i = input(no);
    if (!h) return { none: true, inputVisible: visible(i), value: i ? i.value : null };
    const radios = Array.from(h.querySelectorAll('input[type="radio"]'));
    return { tag: h.tagName, role: h.getAttribute('role'), label: h.getAttribute('aria-label'), visible: visible(h), sameRow: !!i && h.parentNode === i.parentNode,
      inputVisible: visible(i), value: i ? i.value : null, itemNodes: stage.querySelectorAll(`[data-item="${no}"]`).length,
      radios: radios.map((r) => [r.value, r.checked]), names: Array.from(new Set(radios.map((r) => r.name))).length,
      options: h.tagName === 'SELECT' ? Array.from(h.options).map((o) => [o.value, o.textContent, o.selected]) : null };
  };
  const out = { view: document.documentElement.classList.contains('view-app') };
  out.initial = shape('I-017');   // 置いた時点の画面（入口）——見本の値 50 が最初の選び
  await go('S-002');
  out.radio = shape('I-020');
  out.follow = !!stage.querySelector('[data-trigger="I-020"]') || !!Array.from(stage.querySelectorAll('button')).find((b) => b.textContent === '→ 顧客名');
  const r = holder('I-020') && holder('I-020').querySelector('input[type="radio"][value="佐藤"]');
  if (r) { r.click(); await wait(); }
  out.radioChosen = shape('I-020');
  await go('S-001'); await go('S-002');
  out.radioBack = shape('I-020');
  out.select = shape('I-024');      // 見本の値 MQTT
  const s = holder('I-024');
  if (s) { s.value = 'HTTP'; s.dispatchEvent(new Event('change', { bubbles: true })); await wait(); }
  out.selectChosen = shape('I-024');
  await go('S-001'); await go('S-002');
  out.selectBack = shape('I-024');
  out.placeholder = shape('I-028');
  const ph = holder('I-028');   // 選んでから「（選ぶ）」を選び直すと、入力の値は空になり、画面を移って戻っても選んでいない
  if (ph) { ph.value = '速い'; ph.dispatchEvent(new Event('change', { bubbles: true })); await wait();
            ph.value = ''; ph.dispatchEvent(new Event('change', { bubbles: true })); await wait(); }
  out.placeholderAgain = shape('I-028');
  await go('S-001'); await go('S-002');
  out.placeholderBack = shape('I-028');
  out.undecided = shape('I-025');
  out.cleaned = shape('I-026');
  out.deduped = shape('I-027');
  return out;
}"""
# 外枠のまとめ（#1810）の押す項目が入力の形を持つ入力（遷移の きっかけ）——まとめた部品にするとき、入力欄と一緒に選ぶ形も外す
FRAME_MERGE_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n外枠,入力\n外枠のまとめ,経路+顧客名\n"
FRAME_PROBE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  location.hash = '#screen=S-002'; await wait(); await wait();
  const g = stage.querySelector('[data-choices-for="I-020"]');
  const merged = stage.querySelector('[data-frame-merged]');
  return { choices: !!g, merged: merged ? merged.getAttribute('data-frame-merged') : null };
}"""
REAL_SETUP = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  location.hash = '#screen=S-002'; await wait(); await wait();
  const r = document.querySelector('#stage [data-choices-for="I-020"] input[type="radio"][value="鈴木"]');
  if (!r) return { error: 'ラジオボタンが無い' };
  const label = r.parentNode;
  label.scrollIntoView({ block: 'center' }); await wait();
  const b = label.getBoundingClientRect();
  return { x: b.left + b.width - 4, y: b.top + b.height / 2 };
}"""
REAL_CHECK = r"""async function () {
  await new Promise((r) => setTimeout(r, 60));
  const i = document.querySelector('#stage input[type="text"][data-item="I-020"]');
  const c = document.querySelector('#stage [data-choices-for="I-020"] input[type="radio"]:checked');
  return { value: i ? i.value : null, checked: c ? c.value : null, hash: location.hash };
}"""


def browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    files = project_files()
    files["docs/screen-spec/samples/S-002.csv"] = "項目,値\nI-024,MQTT\n"   # 見本の値（選択肢の中）
    files["docs/screen-spec/samples/S-001.csv"] = "項目,値\nI-017,50\n"    # 入口の画面——置いた時点の画面に見本の値を当ててから描く
    repo = world.project(f"{tag}-browser", files)
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "page", "path": path}, {"name": "app", "path": path, "query": "?view=app"}],
                                "probe": PAGE_PROBE,
                                "realClicks": [{"name": "radio", "path": path, "setup": REAL_SETUP, "check": REAL_CHECK}]},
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

    for label in ("page", "app"):
        p = out["results"][label]
        tagged = "?view=app で" if label == "app" else ""
        if label == "app":
            row("?view=app で開いている", p.get("view") is True, p.get("view"))
        ini = p.get("initial") or {}
        row(f"{tagged}置いた時点の画面（入口 S-001）のラジオボタン（I-017）も描かれ、最初の選びは見本の値（50）", ini.get("radios") == [["10", False], ["50", True]], ini)
        ra = p.get("radio") or {}
        row(f"{tagged}入力の形が ラジオボタン の項目（I-020）は、選択肢の順のラジオボタンの組（role=radiogroup・項目名の読み上げ名）で同じ行に描かれ、入力欄は隠れる",
            ra.get("tag") == "SPAN" and ra.get("role") == "radiogroup" and ra.get("label") == "顧客名" and ra.get("visible") and ra.get("sameRow")
            and not ra.get("inputVisible") and ra.get("names") == 1 and ra.get("itemNodes") == 1, ra)
        row(f"{tagged}ラジオボタンの最初の選びは入力の値（例 山田）", ra.get("radios") == [["山田", True], ["佐藤", False], ["鈴木", False]], ra.get("radios"))
        row(f"{tagged}入力の項目を きっかけ にする遷移の「→ 顧客名」は残る", p.get("follow") is True, p.get("follow"))
        rc, rb = p.get("radioChosen") or {}, p.get("radioBack") or {}
        row(f"{tagged}ラジオボタンで選ぶと、選んだ値（佐藤）が入力の値になる", rc.get("value") == "佐藤" and rc.get("radios") == [["山田", False], ["佐藤", True], ["鈴木", False]], rc)
        row(f"{tagged}画面を移って戻っても、ラジオボタンは選んだまま（佐藤）", rb.get("value") == "佐藤" and rb.get("radios") == [["山田", False], ["佐藤", True], ["鈴木", False]], rb)
        se = p.get("select") or {}
        row(f"{tagged}入力の形が 選択 の項目（I-024）は選択肢の選択（select・項目名の読み上げ名）で描かれ、最初の選びは見本の値（MQTT）",
            se.get("tag") == "SELECT" and se.get("label") == "経路" and se.get("visible") and se.get("sameRow") and not se.get("inputVisible")
            and se.get("options") == [["HTTP", "HTTP", False], ["MQTT", "MQTT", True]], se)
        sc, sb = p.get("selectChosen") or {}, p.get("selectBack") or {}
        row(f"{tagged}選択で選ぶと選んだ値（HTTP）が入力の値になり、画面を移って戻っても選んだまま",
            sc.get("value") == "HTTP" and sb.get("value") == "HTTP" and [o[2] for o in sb.get("options") or []] == [True, False], {"chosen": sc, "back": sb})
        ph = p.get("placeholder") or {}
        row(f"{tagged}最初の値が選択肢に無い選択（I-028。例が空）は「（選ぶ）」を先頭に選んでいない", ph.get("options") == [["", "（選ぶ）", True], ["速い", "速い", False], ["遅い", "遅い", False]], ph)
        un = p.get("undecided") or {}
        row(f"{tagged}選択肢が未定（I-025）なら、入力欄のまま描く", un.get("none") is True and un.get("inputVisible") is True, un)
        cl, de = p.get("cleaned") or {}, p.get("deduped") or {}
        row(f"{tagged}選択肢から D- を外し（I-026）、空の値と重なりを描かない（I-027）",
            [o[0] for o in cl.get("options") or []] == ["A", "B"] and [o[2] for o in cl.get("options") or []] == [False, True]
            and de.get("radios") == [["東", True], ["西", False]], {"cleaned": cl, "deduped": de})
    rr = out["results"].get("radio") or {}
    row("利用者の押下（CDP のマウス）でラジオボタンの文字（鈴木）を押すと、鈴木を選び入力の値になる（画面は移らない）",
        rr.get("value") == "鈴木" and rr.get("checked") == "鈴木" and rr.get("hash") == "#screen=S-002", rr)
    ph, pa, pb = (out["results"]["page"].get(k) or {} for k in ("placeholder", "placeholderAgain", "placeholderBack"))
    row("選択（I-028）で選んでから「（選ぶ）」を選び直すと、入力の値は空になり、画面を移って戻っても選んでいない",
        pa.get("value") == "" and pb.get("value") == "" and [o[2] for o in pb.get("options") or []] == [True, False, False], {"again": pa, "back": pb})
    frame_files = project_files()
    frame_files[TB.SETTINGS_V1] = FRAME_MERGE_SETTINGS
    frame_repo = world.project(f"{tag}-frame", frame_files)
    framed = world.run(frame_repo, script)
    if framed["code"] != 0:
        return None, f"外枠のモックを作れない: {framed['out'][-300:]}"
    fplan = world.tmp / f"{tag}-frame-plan.json"
    fplan.write_text(json.dumps({"mocks": [{"name": "page", "path": str(frame_repo / "build" / "mock" / "v2" / "index.html")}], "probe": FRAME_PROBE},
                                ensure_ascii=False), encoding="utf-8")
    fresult = world.tmp / f"{tag}-frame-result.json"
    proc = subprocess.run([node, str(probe), chrome, str(fplan), str(fresult)], capture_output=True, text=True, timeout=150)
    if proc.returncode != 0 or not fresult.is_file():
        return None, f"node が失敗した（外枠）: {proc.returncode} {(proc.stdout + proc.stderr)[-300:]}"
    fp = json.loads(fresult.read_text(encoding="utf-8"))["results"]["page"]
    row("外枠のまとめの押す項目が入力の形を持つ入力（I-020）なら、まとめた部品にしたとき選ぶ形も外す（ラジオボタンの組が残らない）",
        fp.get("choices") is False and fp.get("merged") == "I-024", fp)
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 3 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 3,
        "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("選んだ値を入力の値にしない", "    input.value = value;\n    input.dispatchEvent", "    input.dispatchEvent", "選んだ値（佐藤）が入力の値"),
    ("input の出来事を送らない", '    input.dispatchEvent(new Event("input", {bubbles: true}));\n', "", "画面を移って戻っても、ラジオボタンは選んだまま"),
    ("ラジオボタンの最初の選びを入力の値にしない", "      r.checked = input.value === c;\n", "      r.checked = false;\n", "ラジオボタンの最初の選びは入力の値"),
    ("選択の最初の選びを入力の値にしない", '    s.value = known ? input.value : "";\n', '    s.value = p.choices[0];\n', "選択（select・項目名の読み上げ名）"),
    ("置いた時点の画面に当てない", "  draw();  // 置いた時点の画面\n", "", "置いた時点の画面"),
    ("入力欄を隠さない", '      input.hidden = true;\n      input.style.display = "none";', "      void 0;", "入力欄は隠れる"),
    ("選ぶ形を別の行に置く", "      input.parentNode.insertBefore(shape, input.nextSibling);", "      stage.insertBefore(shape, null);", "同じ行に描かれ"),
    ("ラジオボタンと選択を取り違える", "p.form === P.radio ? radios(input, no, p) : select(input, no, p)", "p.form === P.radio ? select(input, no, p) : radios(input, no, p)",
     "選択肢の順のラジオボタンの組"),
    ("「（選ぶ）」を選び直しても入力の値を空にしない", 'choose(input, p.choices.indexOf(s.value) >= 0 ? s.value : "")',
     'if (p.choices.indexOf(s.value) >= 0) choose(input, s.value)', "「（選ぶ）」を選び直すと"),
    ("入力欄を外された選ぶ形を残す", "held[j].parentNode.removeChild(held[j]);", "void 0;", "選ぶ形も外す"),
    ("選択肢に無い最初の値で「（選ぶ）」を置かない", "    if (!known) s.appendChild(", "    if (false) s.appendChild(", "（選ぶ）"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-inputs-browser-") as tmp:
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
    with tempfile.TemporaryDirectory(prefix="build-mock-inputs-test-") as tmp:
        world = TS.World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "absent", "free", "frame"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        if (world.plugins / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_inputs_reference")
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
