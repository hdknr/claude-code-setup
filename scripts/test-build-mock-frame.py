#!/usr/bin/env python3
"""`build-mock.py` の外枠（#1810）と、`check-screens.py` の外枠の設定と欠けの警告の回帰テスト。

    python3 scripts/test-build-mock-frame.py              # CI で回す部分（埋め込み・印・検査・フック・原本との一致・変異）
    python3 scripts/test-build-mock-frame.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、外枠の位置・並び・選択中を見る）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py` と `check-screens.py`）。正本の試料は `test-build-mock.py` の `base_files()` に、
外枠のまとまり `メニュー`（受注一覧・受注登録・テナント・選び直す・ログアウト）を外枠を描く画面（S-001・S-002・S-003・S-008・S-010）に足し（S-003 だけ受注登録が欠ける）、
中央のカードの画面 S-009（ログイン）と製品の画面 S-010 と、外枠の設定（`settings.csv`）を足したもの。
一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**——外枠の設定（メニューの並び・まとめ・下・主ボタン・カード・対応・製品名のどれからも `D-` を外したもの——試料は主ボタンと製品名に置く）がテストの書いた期待のとおりに埋め込まれ、
   外枠の描き方の JS・CSS が汎用の描き方（と見本・失敗・描画キットの描き方）の後ろに載り、外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **設定を置かない案件**——外枠の JSON・JS・CSS が無い（前と同じバイトは差分テストが見る——計画ファイル `docs/plans/issue-1810.md`）。
3. **形の誤り**——形ごとの設定で、検査が違反（終了コード 1）を出し、モックが 1 で止まって書かない（同じ `frame_setting` で読む）。
4. **欠けの警告**——検査が S-003 の受注登録だけを名指し（陽性対照: 欠けない正本では出ない）、外枠の設定を外した同じ正本と終了コードが同じ。
5. **MkDocs のフック**——`write-screens.py mkdocs` で登録した正本のフックを偽の `File` で呼び、サイトのモックに外枠の設定と描き方が載る（`test-screen-spec-pages.py` の足場を読み込む）。
6. **本体の定数が `references/mock.md` の「外枠（#1810）」と `references/tables.md` の「案件ごとの設定」と一致する**（崩すと不一致になる陽性対照つき）。
7. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
外枠の位置（左上の座標）がどの画面でも同じこと・メニューの並びと欠けの印・選択中（対応・ダイアログ・タブを含む）・まとめた部品と押したときの遷移・下に寄せた項目・
主ボタンの塗り（選択中かつ主ボタンの外枠の項目は選択中の背景——#1831。部品の印 `ds-part` には塗りを当てない——#1828）・中央のカード・製品の画面の注記（`?view=app` で隠れる）・利用者の押下（CDP のマウス）を見る。本体を壊したモックで NG になる陽性対照も回す。
道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
TARGET = "build-mock.py"
CHECKER = "check-screens.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_frame")
TS = load(REAL_REPO / "scripts" / "test-build-mock-samples.py", "test_build_mock_samples_for_frame")
TP = TS.TP

DATA = "requirements/screens/data/"
SETTINGS = "docs/v2/requirements/screens/settings.csv"
EXTERNAL = TS.EXTERNAL
MENU = "メニュー"
# 外枠を描く画面と、項目・遷移の番号の中の 1 桁
FRAMED = {"S-001": "1", "S-002": "2", "S-003": "3", "S-008": "8", "S-010": "0"}
# (項目名, 種類, 例, 行き先)——並び順は 10 から
MENU_ITEMS = [("受注一覧", "ボタン", "", "S-001"), ("受注登録", "ボタン", "", "S-002"), ("テナント", "表示", "山田商店", None),
              ("選び直す", "ボタン", "", "S-009"), ("ログアウト", "ボタン", "", "S-009")]
SETTINGS_TEXT = ("項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n外枠,メニュー\n外枠のまとめ,テナント+選び直す\n外枠の下,ログアウト\n"
                 "主ボタン,保存、ログイン（D-001）\n中央のカード,S-009\n選択中の対応,S-003=S-001\n製品の画面,S-010=Grafana（D-S-001）\n")
EXPECTED = {
    "sideLabel": "外枠", "mergedMark": " ▾", "missingNote": "この画面に無い外枠の項目（外枠はどの画面にも同じ項目を出す）",
    "productNote": "外部の製品の画面: ",
    "menu": [{"group": MENU, "names": ["受注一覧", "受注登録", "テナント", "選び直す", "ログアウト"]}],
    "merge": [["テナント", "選び直す"]], "bottom": ["ログアウト"], "primary": ["保存", "ログイン"], "card": ["S-009"],
    "selected": {"S-003": "S-001"}, "product": {"S-010": "Grafana"},
}
MARKS = ('<style id="screen-spec-frame">', "var R = DATA.frame;", "html.view-app #stage .product-note { display: none; }")
TENANT = ("テナント", "表示", "山田商店", None)
SAMPLE_TENANT = "鈴木商会"   # S-002 の見本のデータのテナントの値——まとめた部品のラベルになる
PRODUCT_ROW = "製品の画面,S-010=Grafana（D-S-001）"
PRIMARY_ROW = "主ボタン,保存、ログイン（D-001）"
TAB_PRODUCT = "S-005=Kibana"
LONG_NAME = "外部の製品のダッシュボード（売上と在庫と出荷の推移をまとめて見る画面）"   # 見出しが折り返す長さ——外枠の位置が見出しの長さに依らないこと


def frame_rows(missing: bool = True, pressed_only: bool = False) -> tuple[str, str]:
    items, transitions = "", ""
    for screen, digit in FRAMED.items():
        # 行は並び順の逆に書く——メニューの並びは表の行の順でなく並び順で決まる
        for k, (name, kind, example, to) in reversed(list(enumerate(MENU_ITEMS, start=1))):
            if missing and screen == "S-003" and name == "受注登録":
                continue
            if pressed_only and screen == "S-003" and name == "テナント":   # 組の押す項目だけがある画面
                continue
            no = f"1{digit}{k}"
            items += f"I-{no},{screen},{MENU},{9 + k},{name},{kind},,{example},,,,,,F-001\n"
            if to:
                transitions += f"T-{no},{screen},I-{no},,,{to},,F-001\n"
    return items, transitions


def project_files(frame: bool = True, missing: bool = True, settings: str | None = SETTINGS_TEXT, browser: bool = False) -> dict[str, str]:
    """`browser` はブラウザで踏む正本——S-003 から組の見せる項目（テナント）を外し、S-002 に見本のデータ（テナントの値）を置く。"""
    files = TB.base_files()
    if not frame:
        return files
    items, transitions = frame_rows(missing, pressed_only=browser)
    if browser:
        settings = (settings or "").replace(PRODUCT_ROW, PRODUCT_ROW + "、" + TAB_PRODUCT)   # タブの画面（S-005。根は S-003）も製品の画面
        if settings.count(PRIMARY_ROW + "\n") != 1:   # 黙って組を落とさない
            raise ValueError(f"ブラウザの試料の設定に {PRIMARY_ROW!r} の行がちょうど 1 つ無い")
        settings = settings.replace(PRIMARY_ROW + "\n", PRIMARY_ROW + "、受注登録\n")   # 外枠の項目にも主ボタン——選択中かつ主ボタンの組（#1831）
        files["docs/" + TS.SAMPLES + "S-002.csv"] = f"項目,値\nI-12{MENU_ITEMS.index(TENANT) + 1},{SAMPLE_TENANT}\n"
    files["docs/v2/" + DATA + "screens.csv"] += ("S-009,ログイン,form,,担当者,記入中,,入る,ログインする,F-001,,,F-001\n"
                                                 f"S-010,{LONG_NAME},static,,担当者,記入中,,売上を見る,ダッシュボードを見る,F-001,,,F-001\n")
    files["docs/v2/" + DATA + "screen-items.csv"] += items + ("I-191,S-009,入力,1,ユーザー名,入力,,,はい,,,,,F-001\n"
                                                              "I-192,S-009,操作,2,ログイン,ボタン,,,,,,,,F-001\n"
                                                              "I-196,S-010,本文,1,グラフ,表示,売上の推移,,,,,,,F-001\n")
    files["docs/v2/" + DATA + "transitions.csv"] += transitions + "T-192,S-009,I-192,,,S-001,,F-001\n"
    if settings is not None:
        files[SETTINGS] = settings
    return files


def frame_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    problems = []
    if data.get("frame") != EXPECTED:
        problems.append(f"埋め込んだ外枠が期待と違う: {json.dumps(data.get('frame'), ensure_ascii=False)[:700]}")
    if "D-" in json.dumps(data.get("frame"), ensure_ascii=False):
        problems.append("外枠の設定に D- の番号が残る")
    for mark in MARKS:
        if mark not in page:
            problems.append(f"外枠の描き方が載らない: {mark}")
    if "var R = DATA.frame;" in page and page.index("var R = DATA.frame;") < page.index("var RENDERERS = window.screenSpecRenderers"):
        problems.append("外枠の描き方が汎用の描き方より前にある（見本・描画キットの描き方より先に走る）")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"書いたファイルが {result['built']}")
    if result["wrote_elsewhere"]:
        problems.append("出力のほかを書いた")
    return problems


def absent_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    found = [mark for mark in ('"frame"', "screen-spec-frame", "DATA.frame", "frame-side", "product-note") if mark in page]
    return [f"外枠の設定を置かないのに外枠の印がある: {found}"] if found else []


def run_check(world, repo: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-I", str(world.screen_spec / "scripts" / CHECKER), str(repo / "docs")],
                          capture_output=True, text=True, cwd=repo.parent, env=world.env(repo.parent / "home"))
    return proc.returncode, proc.stdout + proc.stderr


MISSING_LINE = "警告: requirements/screens/data/screen-items.csv: 画面 {} に外枠 'メニュー' の項目 {!r} が無い"


def check_problems(world, name: str = "check") -> list[str]:
    """欠けの警告は S-003 の受注登録だけ（子の画面・カードの画面は数えない）。欠けない正本では出ない。設定を外した同じ正本と終了コードが同じ。"""
    problems = []
    code, out = run_check(world, world.project(name, project_files()))
    lines = sorted(line for line in out.splitlines() if "に外枠" in line)
    if lines != [MISSING_LINE.format("S-003", "受注登録") + "（外枠はどの画面にも同じ項目を出す——モックは欠けた位置に印を描く）"]:
        problems.append(f"欠けの警告が S-003 の受注登録だけでない: {lines}")
    if any("settings.csv" in line and "違反" in line for line in out.splitlines()):
        problems.append(f"正しい設定を違反にした: {[l for l in out.splitlines() if 'settings.csv' in l]}")
    # 組の片方（テナント）だけが無い画面（S-003）は数えない——モックは在るほう（選び直す）をその枠に描く
    _, pair_out = run_check(world, world.project(name + "-pair", project_files(browser=True)))
    pair_lines = sorted(line for line in pair_out.splitlines() if "に外枠" in line)
    if pair_lines != lines:
        problems.append(f"組の片方だけが無い画面を欠けに数える: {pair_lines}")
    # 並び順が `①`（isdigit で真・int で落ちる）でも、検査は違反（1）で、モックは書く（0）——例外で落ちない
    circled = project_files()
    circled["docs/v2/" + DATA + "screen-items.csv"] = circled["docs/v2/" + DATA + "screen-items.csv"].replace(f"I-111,S-001,{MENU},10,", f"I-111,S-001,{MENU},①,", 1)
    repo = world.project(name + "-circled", circled)
    circled_code, circled_out = run_check(world, repo)
    made = world.run(repo)
    if circled_code != 1 or made["code"] != 0:
        problems.append(f"並び順の ① で落ちる（検査 {circled_code}・モック {made['code']}）: {(circled_out + made['out'])[-300:]}")
    full_code, full_out = run_check(world, world.project(name + "-full", project_files(missing=False)))
    if any("に外枠" in line for line in full_out.splitlines()):
        problems.append("陽性対照: 欠けない正本で欠けの警告が出る")
    bare_code, _ = run_check(world, world.project(name + "-bare", project_files(settings=None)))
    if code != bare_code:
        problems.append(f"欠けの警告で終了コードが変わる（設定あり {code}・設定なし {bare_code}）")
    return problems


# 形の誤り（名前, settings.csv の外枠の行, 検査の出力に在る文字列）
BAD = [
    ("rows", "外枠,メニュー\n外枠,\n", "外枠: 行が 2 つある"),
    ("empty", "外枠,メニュー、\n", "外枠: 'メニュー、' に空の要素がある"),
    ("same", "外枠,メニュー\n主ボタン,保存、保存\n", "主ボタン: '保存、保存' に同じ要素が 2 つある"),
    ("pair", "外枠,メニュー\n外枠のまとめ,テナント\n", "外枠のまとめ: 'テナント' は `<左>+<右>`"),
    ("self", "外枠,メニュー\n選択中の対応,S-003=S-003\n", "選択中の対応: 'S-003=S-003' は `<左>=<右>`"),
    ("twice", "外枠,メニュー\n選択中の対応,S-003=S-001、S-003=S-002\n", "選択中の対応: 'S-003=S-001、S-003=S-002' で同じ画面IDが 2 つの組にある"),
    ("mergetwice", "外枠,メニュー\n外枠のまとめ,テナント+選び直す、テナント+ログアウト\n", "で同じ項目名が 2 つの組にある"),
    ("product", "外枠,メニュー\n製品の画面,S-010=\n", "製品の画面: 'S-010=' は `<左>=<右>`（左右は空でない）"),
    ("needs", "外枠の下,ログアウト\n選択中の対応,S-003=S-001\n", "外枠の下・選択中の対応: 外枠 の行が無い"),
]


def bad_problems(world, script: Path | None = None, only: list[str] | None = None) -> list[str]:
    problems = []
    for name, rows, text in BAD:
        if only is not None and name not in only:
            continue
        repo = world.project(f"bad-{name}", project_files(settings="項目,値\nprofile,未設定\n" + rows))
        got = world.run(repo, script)
        if got["code"] != 1 or got["page"] is not None or "外枠の設定が決まりに反する" not in got["out"] or text not in got["out"]:
            problems.append(f"{name}: モックが 1 で止めない（exit={got['code']}）: {got['out'][-300:]}")
        if script is None:
            code, out = run_check(world, repo)
            if code != 1 or not any(line.startswith("違反: requirements/screens/settings.csv") and text in line for line in out.splitlines()):
                problems.append(f"{name}: 検査が違反にしない（exit={code}）: {[l for l in out.splitlines() if 'settings.csv' in l]}")
    return problems


def hook_problems(world, work: Path) -> list[str]:
    """C9: 正本のフックが作るサイトのモックにも外枠が載る。"""
    files = TP.base_files()
    files["docs/v1/requirements/screens/settings.csv"] = "項目,値\nprofile,未設定\n外枠,操作\n主ボタン,新規\n"
    root, _, _, env = TP.project(work, world.screen_spec, files)
    pages = {"mocks.md": (root / "docs" / "mocks.md").read_text(encoding="utf-8")}
    _, _, warnings = TP.build(root, env, pages)
    problems = []
    for version in ("v1", "v2"):
        mock = root / "build" / "mkdocs" / "mock" / version / "index.html"
        if not mock.is_file():
            return [f"サイトのモック {version} が無い（警告: {warnings}）"]
        page = mock.read_text(encoding="utf-8")
        got = TB.embedded(page).get("frame") or {}
        if [g["group"] for g in got.get("menu", [])] != ["操作"] or got.get("primary") != ["新規"]:
            problems.append(f"サイトのモック {version} に外枠が載らない: {got}")
        if "var R = DATA.frame;" not in page:
            problems.append(f"サイトのモック {version} に外枠の描き方が載らない")
    return problems


def test_cases(world, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        results["good"] = frame_problems(world.run(world.project("good", project_files()), script))
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files(frame=False)), script))
    if want("bare"):   # 外枠の項目を置いても、設定が無ければ外枠の印は無い
        results["bare"] = absent_problems(world.run(world.project("bare", project_files(settings=None)), script))
    if want("bad"):
        results["bad"] = bad_problems(world, script)
    if want("check") and script is None:
        results["check"] = check_problems(world)
    return results


def reference_mismatches(module, mock_md: str, tables_md: str) -> list[str]:
    problems = []
    cells = TB.table_cells(TB.section(mock_md, "## 外枠（#1810）"))

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("外枠の名前", f"`{module.FRAME_SIDE_LABEL}`", cells.get("外枠の名前"))
    same("まとめた部品の印", f"`{module.FRAME_MERGED_MARK}`", cells.get("まとめた部品の印"))
    same("欠けた位置の印の説明", f"`{module.FRAME_MISSING_NOTE}`", cells.get("欠けた位置の印の説明"))
    same("製品の画面の注記の前置き", f"`{module.FRAME_PRODUCT_NOTE}`", cells.get("製品の画面の注記の前置き"))
    check = module.screens_check
    settings = TB.section(tables_md, "## 案件ごとの設定（`settings.csv`）")
    rows = re.findall(r"^\| `([^`]+)` \|", settings, flags=re.MULTILINE)
    frame_rows_in_md = [row for row in rows if row in check.FRAME_KEYS or row.startswith("外枠") or row in ("主ボタン", "中央のカード", "選択中の対応", "製品の画面")]
    same("案件ごとの設定の外枠の行", list(check.FRAME_KEYS), frame_rows_in_md)
    for key, mark in check.FRAME_PAIRS.items():
        line = next((l for l in settings.splitlines() if l.startswith(f"| `{key}` |")), "")
        if f"{mark}<" not in line:
            problems.append(f"案件ごとの設定の {key} の行に組の区切り {mark!r} が無い: {line[:120]}")
    return problems


REFERENCE_MUTATIONS = [
    ("mock", "| 外枠の名前 | `外枠` |", "| 外枠の名前 | `サイドメニュー` |"),
    ("mock", "| まとめた部品の印 | ` ▾` |", "| まとめた部品の印 | ` ▼` |"),
    ("mock", "| 製品の画面の注記の前置き | `外部の製品の画面: ` |", "| 製品の画面の注記の前置き | `製品: ` |"),
    ("tables", "| `外枠の下` |", "| `外枠の下に寄せる項目` |"),
    ("tables", "`<見せる項目名>+<押す項目名>`", "`<見せる項目名>／<押す項目名>`"),
]

# 本体の変異（名前, 壊すファイル, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("外枠の設定を読まない", TARGET, "    frame = frame_of(checker, whole)  # 外枠", "    frame = {}  # 外枠", "good"),
    ("設定の誤りで止めない", TARGET, "    if problems:\n        raise Refused(\"外枠の設定が", "    if False:\n        raise Refused(\"外枠の設定が", "bad"),
    ("設定の値から D- を外さない", TARGET, "out[name] = cleaned(frame[key], sharer)", "out[name] = frame[key]", "good"),
    ("設定の文字列から D- を外さない", TARGET, "        return sharer.clean(value)\n    if isinstance(value, dict)", "        return value\n    if isinstance(value, dict)", "good"),
    ("設定の無い案件にも CSS を載せる", TARGET, "    frame_style = f'\\n<style id=\"screen-spec-frame\">{FRAME_STYLE}</style>' if framed else \"\"\n",
     "    frame_style = f'\\n<style id=\"screen-spec-frame\">{FRAME_STYLE}</style>'\n", "absent"),
    ("外枠の描き方を汎用の描き方の前に置く", TARGET, "{kit_script}{sample_script}{failure_script}<script>{APP}</script>{input_script}{reveal_script}{frame_script}",
     "{frame_script}{kit_script}{sample_script}{failure_script}<script>{APP}</script>{input_script}{reveal_script}", "good"),
    ("メニューの名前を重ねる", CHECKER, "            if name and name not in names:\n", "            if name:\n", "good"),
    ("メニューを並び順で並べない", CHECKER, "        for _, row in sorted(members, key=place):\n", "        for _, row in members:\n", "good"),
    ("欠けを警告しない", CHECKER, "        for key, group, name in frame_missing(frame, screens, items):\n", "        for key, group, name in []:\n", "check"),
    ("子の画面も外枠に数える", CHECKER, "and (row.get(\"種別\") or \"\").strip() not in CHILD_KINDS and key not in card", "and key not in card", "check"),
    ("カードの画面も外枠に数える", CHECKER, "not in CHILD_KINDS and key not in card", "not in CHILD_KINDS", "check"),
    ("設定の誤りを違反に足さない", CHECKER, "            self.report.violations.extend(frame_problems)\n", "", "bad"),
    ("外枠の無い指定を見ない", CHECKER, "        if needs and FRAME_KEY not in frame", "        if False and needs and FRAME_KEY not in frame", "bad"),
    ("組の片方の欠けも警告する", CHECKER, "\n            and not (name in partner and partner[name] in names and (key, group, partner[name]) in have)]", "]", "check"),
    ("並び順を isdigit で読む", CHECKER, 're.fullmatch(r"[0-9]+", number)', "number.isdigit()", "check"),
    ("組の左右が同じでも通す", CHECKER, " or (key != PRODUCT_KEY and pair[0] == pair[1])", "", "bad"),
]


def mutation_results(world) -> list[tuple[str, bool, str]]:
    out = []
    for index, (name, target, before, after, case) in enumerate(MUTATIONS):
        source = (SCREEN_SPEC / "scripts" / target).read_text(encoding="utf-8")
        if source.count(before) != 1:
            out.append((name, False, f"壊す箇所が本体に {source.count(before)} 回現れる"))
            continue
        root = world.tmp / "mut" / str(index)
        shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
        (root / "screen-spec" / "scripts" / target).write_text(source.replace(before, after), encoding="utf-8")
        saved = world.screen_spec
        world.screen_spec = root / "screen-spec"
        try:
            if case == "check":
                problems = check_problems(world, f"mut{index}")
            elif case == "bad" and target == CHECKER:
                problems = bad_problems(world)
            else:
                problems = test_cases(world, root / "screen-spec" / "scripts" / TARGET, only=[case]).get(case, [])
        finally:
            world.screen_spec = saved
        out.append((name, bool(problems), problems[0] if problems else f"試料 {case} が緑のまま"))
    return out


# ---- 手元で回す部分

PAGE_PROBE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  const go = async (id) => { location.hash = '#'; await wait(); location.hash = '#screen=' + encodeURIComponent(id); await wait(); await wait(); };
  const visible = (n) => !!n && getComputedStyle(n).display !== 'none' && n.getClientRects().length > 0;
  const holder = () => stage.querySelector(':scope > [data-screen-root]');
  const side = () => stage.querySelector(':scope > [data-screen-root] > .frame-layout > nav.frame-side');
  const at = (n) => { if (!n) return null; const r = n.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top)]; };
  const out = { view: document.documentElement.classList.contains('view-app'), screens: {} };
  for (const id of ['S-001', 'S-002', 'S-003', 'S-010', 'S-004', 'S-005', 'S-008']) {
    await go(id);
    const s = side();
    const slots = s ? Array.from(s.querySelectorAll('[data-frame-slot]')) : [];
    const groupSlots = s ? Array.from(s.querySelectorAll('.frame-group [data-frame-slot]')) : [];
    const bottomSlots = s ? Array.from(s.querySelectorAll('.frame-bottom [data-frame-slot]')) : [];
    const lastGroup = groupSlots[groupSlots.length - 1];
    out.screens[id] = {
      side: at(s), sideVisible: visible(s),
      slots: slots.map((x) => x.getAttribute('data-frame-slot') + (x.hasAttribute('data-frame-missing') ? '（欠け）' : '')),
      selected: s ? Array.from(s.querySelectorAll('[aria-current="page"]')).map((x) => x.closest('[data-frame-slot]').getAttribute('data-frame-slot')) : null,
      menuFieldsets: stage.querySelectorAll('fieldset[data-group="メニュー"]').length,
      bottom: bottomSlots.map((x) => x.getAttribute('data-frame-slot')),
      bottomBelow: !!(bottomSlots[0] && lastGroup && bottomSlots[0].getBoundingClientRect().top >= lastGroup.getBoundingClientRect().bottom),
      note: (() => { const n = stage.querySelector('[data-product-note]'); return n ? { text: n.textContent, visible: visible(n),
        inHead: !!n.closest('.screen-head'), inFrame: !!n.closest('.frame-layout, .frame-card'),
        afterTitle: !!(n.previousElementSibling && n.previousElementSibling.getAttribute('data-role') === 'screen-name') } : null; })(),
      card: !!(holder() && holder().querySelector(':scope > [data-frame-card]')),
      tabNote: (() => { const n = stage.querySelector('[data-product-note="S-005"]'); return n ? { text: n.textContent, visible: visible(n),
        inHead: !!n.closest('.screen-head'), inFrame: !!n.closest('.frame-layout, .frame-card') } : null; })(),
      sampleBox: (() => { const b = stage.querySelector('[data-sample="content"]'); return b ? { inMain: !!b.closest('.frame-main') } : null; })(),
      tenantSlot: (() => { const m = s && s.querySelector('[data-frame-slot="テナント"] [data-item]'); return m ? { text: m.textContent, merged: m.hasAttribute('data-frame-merged') } : null; })(),
    };
  }
  // まとめた部品（テナント + 選び直す）——押すと選び直すの遷移（S-009）へ
  await go('S-001');
  const merged = stage.querySelector('[data-frame-slot="テナント"] [data-frame-merged]');
  out.merged = merged ? { text: merged.textContent, item: merged.getAttribute('data-item'), shows: merged.getAttribute('data-frame-merged'),
    tenantDrawn: !!stage.querySelector('[data-item="I-113"]'), slotChildren: merged.closest('[data-frame-slot]').querySelectorAll('[data-item]').length } : null;
  if (merged) { merged.click(); await wait(); await wait(); }
  out.afterMerged = { current: stage.getAttribute('data-current-screen'), side: !!side(), card: !!(holder() && holder().querySelector(':scope > [data-frame-card]')),
    cardHasLogin: !!stage.querySelector('[data-frame-card] [data-item="I-192"]') };
  const login = stage.querySelector('[data-item="I-192"]');
  out.loginPrimary = login ? { cls: login.classList.contains('frame-primary'), bg: getComputedStyle(login).backgroundColor } : null;
  // 主ボタン（保存）と、そうでないボタン（受注登録の画面の外の 新規）
  await go('S-002');
  const save = stage.querySelector('[data-item="I-021"]');
  out.savePrimary = save ? { cls: save.classList.contains('frame-primary'), bg: getComputedStyle(save).backgroundColor } : null;
  await go('S-001');
  const plain = stage.querySelector('[data-item="I-013"]');
  out.plain = plain ? { cls: plain.classList.contains('frame-primary'), bg: getComputedStyle(plain).backgroundColor } : null;
  // 主ボタンでもある外枠の項目（受注登録。ブラウザの試料だけ主ボタン——#1831）の背景を、選択中でない画面（S-001）・選択中の画面（S-002）・
  // ダイアログ（S-004。根は S-002）で見る。部品の印（ds-part）を付けたときの背景も見る（#1828——付けた印はその場で外す）
  const paint = () => {
    const b = stage.querySelector('[data-frame-slot="受注登録"] [data-item]');
    if (!b) return null;
    const got = { primary: b.classList.contains('frame-primary'), selected: b.getAttribute('aria-current') === 'page', bg: getComputedStyle(b).backgroundColor, fg: getComputedStyle(b).color };
    const had = b.classList.contains('ds-part');
    b.classList.add('ds-part'); got.dsBg = getComputedStyle(b).backgroundColor; if (!had) b.classList.remove('ds-part');
    return got;
  };
  out.orderPaint = {};
  for (const id of ['S-001', 'S-002', 'S-004']) { await go(id); out.orderPaint[id] = paint(); }
  await go('S-001');
  // 外枠のメニューの項目で遷移する（受注登録 → S-002）と、選択中が移る
  const order = stage.querySelector('[data-frame-slot="受注登録"] [data-item]');
  if (order) { order.click(); await wait(); await wait(); }
  out.followed = { current: stage.getAttribute('data-current-screen'),
    selected: side() ? Array.from(side().querySelectorAll('[aria-current="page"]')).map((x) => x.closest('[data-frame-slot]').getAttribute('data-frame-slot')) : null };
  return out;
}"""

REAL_SETUP = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  location.hash = '#screen=S-002'; await wait(); await wait();
  const b = document.querySelector('#stage [data-frame-slot="テナント"] [data-frame-merged]');
  if (!b) return { error: 'まとめた部品が無い' };
  b.scrollIntoView({ block: 'center' }); await wait();
  const r = b.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}"""
REAL_CHECK = r"""async function () {
  await new Promise((r) => setTimeout(r, 120));
  return { hash: location.hash, current: document.getElementById('stage').getAttribute('data-current-screen') };
}"""

SLOTS = ["受注一覧", "受注登録", "テナント", "ログアウト"]
BLUE = "rgb(31, 95, 191)"
SELECTED_BG = "rgb(221, 232, 248)"   # 選択中の背景（#dde8f8）


def browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    repo = world.project(f"{tag}-browser", project_files(browser=True))
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "page", "path": path}, {"name": "app", "path": path, "query": "?view=app"}],
                                "probe": PAGE_PROBE,
                                "realClicks": [{"name": "merged", "path": path, "setup": REAL_SETUP, "check": REAL_CHECK}]},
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
        rows.append((what, bool(ok), json.dumps(detail, ensure_ascii=False)[:400] if not isinstance(detail, str) else detail[:400]))

    for label in ("page", "app"):
        p = out["results"][label]
        tagged = "?view=app で" if label == "app" else ""
        if label == "app":
            row("?view=app で開いている", p.get("view") is True, p.get("view"))
        sc = p.get("screens") or {}
        framed = ["S-001", "S-002", "S-003", "S-010", "S-004", "S-005", "S-008"]
        places = {k: (sc.get(k) or {}).get("side") for k in framed}
        row(f"{tagged}外枠は、外枠を描く画面（S-001・S-002・S-003・見出しの長い S-010・ダイアログの S-004・タブの S-005・描き方の差し替えの S-008）のどれでも同じ左上の座標に出る",
            all(v is not None for v in places.values()) and len({tuple(v) for v in places.values()}) == 1
            and all((sc.get(k) or {}).get("sideVisible") for k in framed), places)
        row(f"{tagged}外枠のまとまり（メニュー）の fieldset は、どの画面の中身にも残らない",
            all((sc.get(k) or {}).get("menuFieldsets") == 0 for k in framed), {k: (sc.get(k) or {}).get("menuFieldsets") for k in framed})
        expect_slots = {k: list(SLOTS) for k in framed}
        expect_slots["S-003"] = ["受注一覧", "受注登録（欠け）", "テナント", "ログアウト"]   # テナントの枠には押す項目（選び直す）だけ
        expect_slots["S-005"] = expect_slots["S-003"]   # タブの画面は根の画面（S-003）の外枠
        expect_slots["S-008"] = [s + "（欠け）" for s in SLOTS]   # 描き方の差し替えが外枠の項目を描かない
        row(f"{tagged}外枠のメニューはどの画面でも同じ項目を同じ順に出し、欠けた項目（S-003 の受注登録）は印の枠になる",
            all((sc.get(k) or {}).get("slots") == expect_slots[k] for k in framed), {k: (sc.get(k) or {}).get("slots") for k in framed})
        expect_selected = {"S-001": ["受注一覧"], "S-002": ["受注登録"], "S-003": ["受注一覧"], "S-010": [], "S-004": ["受注登録"],
                           "S-005": ["受注一覧"], "S-008": []}
        row(f"{tagged}いまの画面を行き先にする項目が選択中（S-001 受注一覧・S-002 受注登録）で、対応（S-003=S-001）・ダイアログ（S-004 は根の S-002）・タブ（S-005 は根の S-003 の対応）でも決まる",
            all((sc.get(k) or {}).get("selected") == expect_selected[k] for k in framed), {k: (sc.get(k) or {}).get("selected") for k in framed})
        row(f"{tagged}外枠の下（ログアウト）は外枠の下に寄り、ほかのメニューの項目より下に出る",
            all((sc.get(k) or {}).get("bottom") == ["ログアウト"] and (sc.get(k) or {}).get("bottomBelow") for k in framed),
            {k: [(sc.get(k) or {}).get("bottom"), (sc.get(k) or {}).get("bottomBelow")] for k in framed})
        note = (sc.get("S-010") or {}).get("note") or {}
        others = [k for k in framed if k not in ("S-010", "S-005", "S-003") and (sc.get(k) or {}).get("note")]   # S-003 はタブの S-005 を描きうる
        tab = (sc.get("S-005") or {}).get("tabNote") or {}
        if label == "page":
            row("タブの製品の画面（S-005。根は S-003）の注記は根の画面の見出しに出て、外枠と画面の中身の中には出ない",
                tab.get("text") == "外部の製品の画面: Kibana" and tab.get("visible") and tab.get("inHead") and not tab.get("inFrame"), tab)
        else:
            row("?view=app ではタブの製品の画面の注記も隠れる", tab.get("text") == "外部の製品の画面: Kibana" and tab.get("visible") is False, tab)
        if label == "page":
            row("製品の画面（S-010）には見出しの横（見出しの h1 の直後）に注記が出て、外枠と画面の中身（外枠の右）の中には出ない。ほかの画面には出ない",
                note.get("text") == "外部の製品の画面: Grafana" and note.get("visible") and note.get("inHead") and not note.get("inFrame")
                and note.get("afterTitle") and not others, {"note": note, "others": others})
        else:
            row("?view=app では製品の画面の注記が隠れる", note.get("text") == "外部の製品の画面: Grafana" and note.get("visible") is False, note)
        row(f"{tagged}見本のデータを置いた画面（S-002）では、見本の中身の箱が外枠の右の中身に入る（外枠の位置は上の行で同じ）",
            ((sc.get("S-002") or {}).get("sampleBox") or {}).get("inMain") is True, (sc.get("S-002") or {}).get("sampleBox"))
        row(f"{tagged}まとめた部品のラベルは、見本の値を当てた画面（S-002）では見本の値（{SAMPLE_TENANT} ▾）",
            (sc.get("S-002") or {}).get("tenantSlot") == {"text": SAMPLE_TENANT + " ▾", "merged": True}, (sc.get("S-002") or {}).get("tenantSlot"))
        row(f"{tagged}組の押す項目だけがある画面（S-003・タブの S-005）は、押す項目をそのまま描く（ラベルを変えない）",
            all((sc.get(k) or {}).get("tenantSlot") == {"text": "選び直す", "merged": False} for k in ("S-003", "S-005")),
            {k: (sc.get(k) or {}).get("tenantSlot") for k in ("S-003", "S-005")})
        mg = p.get("merged") or {}
        row(f"{tagged}まとめた 2 項目（テナント + 選び直す）は 1 つの部品（「山田商店 ▾」。押す項目 I-114 のまま）に描かれ、テナントの表示は残らない",
            mg.get("text") == "山田商店 ▾" and mg.get("item") == "I-114" and mg.get("shows") == "I-113" and mg.get("tenantDrawn") is False
            and mg.get("slotChildren") == 1, mg)
        am = p.get("afterMerged") or {}
        row(f"{tagged}まとめた部品を押すと選び直すの遷移（S-009）に進み、S-009 は外枠なしで中央のカードに描かれる",
            am.get("current") == "S-009" and am.get("side") is False and am.get("card") and am.get("cardHasLogin"), am)
        lp, sp, pl = p.get("loginPrimary") or {}, p.get("savePrimary") or {}, p.get("plain") or {}
        row(f"{tagged}主ボタン（ログイン・保存）は塗りで描かれ、主ボタンでないボタン（新規）は塗らない",
            lp.get("cls") and lp.get("bg") == BLUE and sp.get("cls") and sp.get("bg") == BLUE and pl.get("cls") is False and pl.get("bg") != BLUE,
            {"login": lp, "save": sp, "plain": pl})
        op = p.get("orderPaint") or {}
        o1, o2, o4 = op.get("S-001") or {}, op.get("S-002") or {}, op.get("S-004") or {}
        row(f"{tagged}選択中かつ主ボタンの外枠の項目（受注登録。S-002 と、根が S-002 のダイアログ S-004）は選択中の背景とほかの選択中の項目と同じ文字色（var(--accent)）で描かれ、"
            "主ボタンでも選択中でない画面（S-001）では主ボタンの塗りで描かれる（#1831）",
            all(o.get("primary") and o.get("selected") and o.get("bg") == SELECTED_BG and o.get("fg") == BLUE for o in (o2, o4))
            and o1.get("primary") and o1.get("selected") is False and o1.get("bg") == BLUE, op)
        row(f"{tagged}部品の印（ds-part）を付けた主ボタンの外枠の項目は、選択中でなければ主ボタンの塗りを当てず（#1828）、選択中なら選択中の背景で描かれる",
            o1.get("primary") and o1.get("dsBg") not in (BLUE, SELECTED_BG, None)
            and all(o.get("dsBg") == SELECTED_BG for o in (o2, o4)), {k: (op.get(k) or {}).get("dsBg") for k in ("S-001", "S-002", "S-004")})
        fo = p.get("followed") or {}
        row(f"{tagged}外枠のメニューの項目（受注登録）を押すと遷移し、選択中が移る", fo.get("current") == "S-002" and fo.get("selected") == ["受注登録"], fo)
    rm = out["results"].get("merged") or {}
    row("利用者の押下（CDP のマウス）でまとめた部品を押すと、選び直すの遷移（S-009）に進む", rm.get("hash") == "#screen=S-009" and rm.get("current") == "S-009", rm)
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 3 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 3,
        "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("対応で選択中を決めない", "    [current, root].forEach(function (k) { if (own(R.selected, k)) targets.push(R.selected[k]); });\n", "", "対応（S-003=S-001）"),
    ("欠けた項目の枠を置かない", '        if (!drawn) {  // 欠けた項目', '        if (false) {  // 欠けた項目', "欠けた項目（S-003 の受注登録）"),
    ("外枠の下に寄せない", "        (has(R.bottom, name) ? bottom : box).appendChild(slot);\n", "        box.appendChild(slot);\n", "外枠の下（ログアウト）"),
    ("まとめた部品のラベルを変えない", "            target.textContent = (value && value.hasAttribute", "            target.textContent; (value && value.hasAttribute", "1 つの部品"),
    ("見せる項目を外さない", "            if (shown) shown.parentNode.removeChild(shown);\n", "", "1 つの部品"),
    ("見本の値をラベルにしない", "(value && value.hasAttribute(\"data-sample\")", "(false && value.hasAttribute(\"data-sample\")", "見本の値"),
    ("押す項目だけの画面でもラベルを変える", "          if (drawn && it) {", "          if (drawn && (it = it || other)) {", "押す項目だけ"),
    ("外枠の描き方を見本の描き方の前に置く", "{kit_script}{sample_script}{failure_script}<script>{APP}</script>{input_script}{reveal_script}{frame_script}",
     "{frame_script}{kit_script}{sample_script}{failure_script}<script>{APP}</script>{input_script}{reveal_script}", "見本の中身の箱"),
    ("中央のカードにしない", "    if (has(R.card, root)) card(holder);\n", "    if (false) card(holder);\n", "中央のカード"),
    ("空の fieldset を外さない", '      if (has(groups, f.getAttribute("data-group")) && !f.querySelector(":scope > :not(legend)")) f.parentNode.removeChild(f);\n', "", "fieldset"),
    ("見出しの高さを揃えない", '"#stage .frame-on > .screen-head { flex-wrap: nowrap; white-space: nowrap; height: 40px; overflow-x: auto; overflow-y: hidden; }\\n"',
     '"#stage .frame-on > .screen-head { }\\n"', "同じ左上の座標"),
    ("製品の注記を ?view=app で隠さない", '"html.view-app #stage .product-note { display: none; }\\n"', '""', "注記が隠れる"),
    ("主ボタンを塗らない", '"#stage button.mock-button.frame-primary:not(.no-transition):not(.ds-part) { background: var(--accent) !important; color: #fff !important; }\\n"', '""', "主ボタン"),
    ("製品の注記を見出しの外に出す",   # 画面の根の末尾に 1 つだけ足す（外枠の後ろ）
     "        heads[i].parentNode.insertBefore(el(\"span\", {\"class\": \"product-note\", \"data-product-note\": id}, R.productNote + R.product[id]), next);\n",
     "        var m = heads[i].closest(\"[data-screen-root]\"); if (m && !m.querySelector(\":scope > [data-product-note]\")) m.appendChild(el(\"span\", {\"class\": \"product-note\", \"data-product-note\": id}, R.productNote + R.product[id]));\n",
     "見出しの横"),
    ("タブの製品の注記を中身の中に出す", "      var top = inner ? inner.closest(\"[data-screen-root]\").querySelector(\":scope > .screen-head\") : null;\n",
     "      var top = null;\n", "タブの製品の画面"),
    ("選択中を付けない", '    target.setAttribute("aria-current", "page");\n', "", "選択中"),
    ("部品の印にも主ボタンの塗りを当てる（#1828）", "frame-primary:not(.no-transition):not(.ds-part) {", "frame-primary:not(.no-transition) {", "部品の印"),
]
# 選択中かつ主ボタンの規則を主ボタンの規則の前に戻す（#1831 の直す前の順。詳細度が同じなので、後ろの主ボタンの塗りが勝つ）
_PRIMARY_RULE = '               "#stage button.mock-button.frame-primary:not(.no-transition):not(.ds-part) { background: var(--accent) !important; color: #fff !important; }\\n"\n'
_SELECTED_PRIMARY_RULE = '               "#stage .frame-slot button.mock-button.frame-selected.frame-primary { background: #dde8f8 !important; color: var(--accent) !important; }\\n"\n'
BROWSER_MUTATIONS.append(("選択中かつ主ボタンの規則を主ボタンの規則の前に置く（#1831）", _PRIMARY_RULE + _SELECTED_PRIMARY_RULE,
                          _SELECTED_PRIMARY_RULE + _PRIMARY_RULE, "選択中かつ主ボタン"))
# 選択中かつ主ボタンの項目の文字色を外枠から継ぐ（#1831 の 1 パス目の前の形。ほかの選択中の項目と文字色が違う）
BROWSER_MUTATIONS.append(("選択中かつ主ボタンの文字色を外枠から継ぐ（#1831）", "frame-selected.frame-primary { background: #dde8f8 !important; color: var(--accent) !important; }",
                          "frame-selected.frame-primary { background: #dde8f8 !important; color: inherit !important; }", "選択中かつ主ボタン"))


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-frame-browser-") as tmp:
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
    with tempfile.TemporaryDirectory(prefix="build-mock-frame-test-") as tmp:
        world = TS.World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "absent", "bare", "bad", "check"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        work = world.tmp / "hook"
        failures += [f"MkDocs のフック: {p}" for p in hook_problems(world, work)]
        if (world.plugins / "design-system-loaded").exists() or (work / "plugins" / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_frame_reference")
        mock_md = (SCREEN_SPEC / "references" / "mock.md").read_text(encoding="utf-8")
        tables_md = (SCREEN_SPEC / "references" / "tables.md").read_text(encoding="utf-8")
        failures += [f"原本と食い違う: {p}" for p in reference_mismatches(module, mock_md, tables_md)]
        for which, before, after in REFERENCE_MUTATIONS:
            text = mock_md if which == "mock" else tables_md
            if text.count(before) != 1:
                failures.append(f"原本の変異の箇所が {which} にちょうど 1 回無い: {before!r}")
                continue
            broken = text.replace(before, after)
            if not reference_mismatches(module, broken if which == "mock" else mock_md, broken if which == "tables" else tables_md):
                failures.append(f"{which} を崩しても食い違いが出ない: {before!r}")
        for name, caught, detail in mutation_results(world):
            if not caught:
                failures.append(f"変異「{name}」を捕まえられない: {detail}")
    print(f"試料 {len(results)} 件（形の誤り {len(BAD)} 件）・フック 1 件・変異 {len(MUTATIONS)} 件・原本の変異 {len(REFERENCE_MUTATIONS)} 件")
    if failures:
        print("\n".join(f"NG: {f}" for f in failures))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
