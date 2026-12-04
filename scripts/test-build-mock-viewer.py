#!/usr/bin/env python3
"""`build-mock.py` の見ている利用者（#1813）の回帰テスト。

    python3 scripts/test-build-mock-viewer.py              # CI で回す部分（埋め込み・印・置き場所・MkDocs のフック・原本との一致・変異）
    python3 scripts/test-build-mock-viewer.py --browser    # 手元で回す部分（ヘッドレスの Chrome で `?viewer=` を付けて開き、隠れた項目と遷移を見る）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`。権限一覧の読み方は `check-screens.py` の `role_matrix`）。
正本の試料は `test-build-mock.py` の `base_files()` に次を足したもの:

- 権限一覧（`roles.csv`）のロールを `担当者`・`閲覧者` にし、操作 `受注の登録` を `閲覧者` に `不可` にする（遷移 `T-001`・`T-003` が `閲覧者` に隠れる）。
- 項目の表（v1・v2）に出す利用者の列（`check-screens.py` の `VIEWER_COLUMN`）を足し、一覧 `I-010` を `担当者` だけ（`閲覧者` には一覧の列 `I-011`・`I-012` と、
  それらをきっかけにする遷移 `T-002`・`T-012` も隠れる）、表示 `I-032` を `閲覧者` だけ、表示 `I-030` を `未定（Q-R-003）`（隠さない）にする。
- ボタン `I-013` は遷移が `T-001` だけ——`閲覧者` には行ける遷移が無くなるので隠れる。ボタン `I-021` は `T-003`（隠れる）と `T-004` を持つので隠れない。

一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる（足場は `test-build-mock-samples.py` を読み込む）。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**——ロールごとに隠す項目と遷移がテストの書いた期待のとおりに埋め込まれ（未定のセル・遷移の無いボタンは隠さない）、項目の行に `出す利用者` が入る。
   選びが道具の帯に、描き方の JS が埋め込んだ表の直後（どの描き方よりも前）に載り、外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **隠すものの無い案件**——列を持たず `不可` も無い・列が空で `不可` も無い・権限一覧が無い案件は、見ている利用者の JSON・JS・選びが無い
   （列を持たず `不可` も無い案件が前と同じバイトであることは差分テストが見る——計画ファイル `docs/plans/issue-1813.md`）。列を持たなくても `不可` があれば遷移だけを隠す。
3. **MkDocs のフック**——`write-screens.py mkdocs` で登録した正本のフックを偽の `File` で呼び、サイトのモックに見ている利用者が載り、節 `3. レイアウト` の `種類` の後ろに列が出る
   （`test-screen-spec-pages.py` の足場を読み込む）。
4. **本体の定数が `references/mock.md` の「見ている利用者（#1813）」と一致する**（崩すと不一致になる陽性対照つき）。
5. **見本のデータの列**（#1847）——一覧 `I-010` を見せたまま、その列 `I-012`（顧客名）と NFD の名前の列 `I-016` を `担当者` だけにし、見本の一覧（`<docs>/screen-spec/samples/I-010.csv`）に
   同じ名前の列を置くと、`閲覧者` に外す見本の列が埋め込まれ、外す JS が見ている利用者の描き方の直後に載る。隠した列の名前に前後の空白があっても外し、1 列目（行の名前）が隠れる一覧では行ごとの見本を埋め込んだまま 1 列目を外す列に挙げる。
   同じ名前の見える列でも、汎用の描き方が一覧に描かない（まとまりに空白）・見本の描き方がその見出しで描かない（名前に空白）・別の画面の一覧の列なら外す。
   一覧そのものを隠す・同じ名前の見える列がある（NFD の名前でも）・一覧と同じ名前のまとまりの一覧の列でない項目を隠す・見本に同じ名前の列が無い案件は、外す列も JS も無い。
6. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
選ばない（既定）ときは全部が出ること・`?viewer=閲覧者` で開くと隠す項目が画面に無く、分岐の欄に `閲覧者` の遷移だけが出ること・`?viewer=担当者`・一覧に無い値・
`?view=app&viewer=閲覧者`・画面だけで開くリンクが同じ利用者を持つこと・選びを変えると問い合わせを変えて開き直すこと、
見本のデータの一覧で `閲覧者` に隠した列の見出しと値が出ず（選ばない・`担当者`・一覧に無い値では出る）、1 列目が隠れる一覧の行を押しても行き先に行の名前と行ごとの見本が出ないこと（#1847）を見る。本体を壊したモックで NG になる陽性対照も回す。
道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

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
import unicodedata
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


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_viewer")
TS = load(REAL_REPO / "scripts" / "test-build-mock-samples.py", "test_build_mock_samples_for_viewer")
TP = TS.TP

DATA = "requirements/screens/data/"
ROLES = "docs/v1/requirements/roles.csv"
EXTERNAL = TS.EXTERNAL
COLUMN = "出す利用者"
VIEWER = "閲覧者"
ROLES_DENIED = "操作,担当者,閲覧者\n受注の登録,可,不可\n"
ROLES_ALLOWED = "操作,担当者,閲覧者\n受注の登録,可,可\n"
VALUES = {"I-010": " 担当者 ", "I-032": "閲覧者", "I-030": "未定（Q-R-003）"}
EXPECTED_ITEMS = {"担当者": ["I-032"], VIEWER: ["I-010", "I-011", "I-012", "I-013"]}
EXPECTED_TRANSITIONS = {VIEWER: ["T-001", "T-002", "T-003", "T-012"]}
MARKS = ("var V = DATA.viewers;", 'id="viewer-picker"')
SAMPLE_MARK = "var drop = role ? (DATA.viewers.samples || {})[role] : null;"   # 外す見本の列の JS（#1847）
SAMPLES = "docs/screen-spec/samples/"
NFD_COLUMN = unicodedata.normalize("NFD", "がっこう")
SAMPLE_VALUES = {"I-012": "担当者", "I-016": "担当者"}   # 一覧 I-010 は見せたまま、その列だけを 閲覧者 に隠す
SAMPLE_LIST = "受注日,顧客名,がっこう,金額\n2026/11/01,丸山商店,秘密A,1000\n2026/11/02,川田商会,秘密B,2000\n"
SAMPLE_NAMED = "顧客名,受注日,金額\n丸山商店,2026/11/01,1000\n川田商会,2026/11/02,2000\n"   # 1 列目（行の名前）が隠れる
SAMPLE_BY_ROW = {"S-003--I-010--丸山商店.csv": "項目,値\nI-030,丸山の番号\n"}
EXPECTED_SAMPLES = {VIEWER: {"I-010": ["顧客名", "がっこう"]}}
ABSENT_MARKS = ('"viewers"', "DATA.viewers", "viewer-picker", "data-viewer")


def with_column(text: str, values: dict[str, str] | None = None) -> str:
    """項目の表に出す利用者の列を足す（見出し行の core の列の直後＝最後）。"""
    rows = list(csv.reader(io.StringIO(text)))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(rows[0] + [COLUMN])
    for row in rows[1:]:
        writer.writerow(row + [(values or {}).get(row[0], "")])
    return out.getvalue()


def project_files(column: bool = True, values: bool = True, denied: bool = True, roles: bool = True,
                  mapping: dict[str, str] | None = None, samples: dict[str, str] | None = None, extra_items: str = "") -> dict[str, str]:
    files = TB.base_files()
    files[f"docs/v1/{DATA}screen-items.csv"] += extra_items
    if column:
        for version in ("v1", "v2"):
            key = f"docs/{version}/{DATA}screen-items.csv"
            files[key] = with_column(files[key], (mapping or VALUES) if values else None)
    for name, body in (samples or {}).items():
        files[SAMPLES + name] = body
    files[ROLES] = ROLES_DENIED if denied else ROLES_ALLOWED
    if not roles:
        files.pop(ROLES)
    return files


def sorted_lists(mapping: object) -> object:
    return {key: sorted(value) for key, value in mapping.items()} if isinstance(mapping, dict) else mapping


def good_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    viewers = data.get("viewers") or {}
    problems = []
    if viewers.get("roles") != ["担当者", VIEWER]:
        problems.append(f"埋め込んだロールが期待と違う: {viewers.get('roles')}")
    if sorted_lists(viewers.get("items")) != EXPECTED_ITEMS:
        problems.append(f"埋め込んだ隠す項目が期待と違う: {json.dumps(viewers.get('items'), ensure_ascii=False)}")
    if sorted_lists(viewers.get("transitions")) != EXPECTED_TRANSITIONS:
        problems.append(f"埋め込んだ隠す遷移が期待と違う: {json.dumps(viewers.get('transitions'), ensure_ascii=False)}")
    row = next((r for r in data.get("items", []) if r.get("番号") == "I-032"), {})
    if row.get(COLUMN) != VIEWER:
        problems.append(f"項目の行に出す利用者が入らない: {row}")
    for mark in MARKS:
        if mark not in page:
            problems.append(f"見ている利用者の描き方・選びが載らない: {mark}")
    if "samples" in viewers or SAMPLE_MARK in page:
        problems.append("見本のデータの無い案件に、外す見本の列か JS がある")
    if MARKS[0] in page:
        at = page.index(MARKS[0])
        if not page.index('id="screen-spec-data"') < at < page.index("window.screenSpecRenderers = {};"):
            problems.append("見ている利用者の描き方が、埋め込んだ表の直後（描き方の差し替えより前）にない")
    if MARKS[1] in page and page.index(MARKS[1]) > page.index('id="app-view-link"'):
        problems.append("選びが道具の帯の「画面だけを新しいタブで開く」の前にない")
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
    problems = [f"隠すものの無い案件なのに見ている利用者の印がある: {found}"] if found else []
    row = next((r for r in TB.embedded(page).get("items", []) if r.get("番号") == "I-010"), {})
    if (COLUMN in row) != rows_have_column:
        problems.append(f"項目の行の出す利用者の列が{'無い' if rows_have_column else '在る'}: {row}")
    return problems


def denied_only_problems(result: dict) -> list[str]:
    """列を持たず、権限一覧に `不可` だけがある案件——遷移だけを隠す（列は要らない）。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    viewers = TB.embedded(result["page"]).get("viewers") or {}
    problems = []
    if sorted_lists(viewers.get("transitions")) != {VIEWER: ["T-001", "T-003"]}:
        problems.append(f"不可の遷移だけを隠さない: {json.dumps(viewers.get('transitions'), ensure_ascii=False)}")
    if sorted_lists(viewers.get("items")) != {VIEWER: ["I-013"]}:
        problems.append(f"行ける遷移の無くなったボタンだけを隠さない: {json.dumps(viewers.get('items'), ensure_ascii=False)}")
    return problems


NFD_ITEM = (f"I-016,S-001,受注の一覧,4,{NFD_COLUMN},一覧の列,,,,,,,,Q-R-001\n"   # NFD の名前の一覧の列（見本の見出しは NFC にそろう）
            "I-019,S-001,空の一覧,1,顧客名,一覧の列,,,,,,,,F-001\n")   # ほかの一覧の、同じ名前の見える列（I-010 の見本の列は外す）


def sample_problems(result: dict) -> list[str]:
    """見本の一覧の列のうち、隠した一覧の列と同じ名前の列を、ロールごとに外す（#1847）。外す JS は見ている利用者の描き方の直後。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    viewers = TB.embedded(page).get("viewers") or {}
    problems = []
    if viewers.get("samples") != EXPECTED_SAMPLES:
        problems.append(f"埋め込んだ外す見本の列が期待と違う: {json.dumps(viewers.get('samples'), ensure_ascii=False)}")
    if sorted_lists(viewers.get("items")) != {VIEWER: ["I-012", "I-013", "I-016"]}:
        problems.append(f"埋め込んだ隠す項目が期待と違う: {json.dumps(viewers.get('items'), ensure_ascii=False)}")
    if SAMPLE_MARK not in page:
        problems.append("外す見本の列の JS が載らない")
    elif not page.index(MARKS[0]) < page.index(SAMPLE_MARK) < page.index("window.screenSpecRenderers = {};"):
        problems.append("外す見本の列の JS が、見ている利用者の描き方の直後（描き方の差し替えより前）にない")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"] or result["wrote_elsewhere"]:
        problems.append(f"出力のほかを書いた: {result['built']}")
    return problems


def sample_lists_problems(result: dict, expected: dict, by_row: bool = False) -> list[str]:
    """外す見本の列を、期待のとおりに埋め込む（#1847 の 1 パス目の指摘 1・6）。`by_row` なら行ごとの見本（S-003 の一覧 I-010）も埋め込まれている——1 列目を外す道（行ごとの見本を外す JS）が当たる前提。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = TB.embedded(result["page"])
    got = (page.get("viewers") or {}).get("samples")
    problems = [] if got == expected else [f"埋め込んだ外す見本の列が期待と違う: {json.dumps(got, ensure_ascii=False)}（期待 {json.dumps(expected, ensure_ascii=False)}）"]
    if SAMPLE_MARK not in result["page"]:
        problems.append("外す見本の列の JS が載らない")
    if by_row and "I-010" not in (((page.get("samples") or {}).get("screens") or {}).get("S-003") or {}).get("byRow", {}):
        problems.append("行ごとの見本が埋め込まれない（試料の前提が崩れた）")
    return problems


def sample_kept_problems(result: dict) -> list[str]:
    """外す見本の列の無い案件——見ている利用者はあるが、`samples` も外す JS も無い（#1847）。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    viewers = TB.embedded(page).get("viewers") or {}
    problems = [] if viewers else ["見ている利用者が埋め込まれない（試料の前提が崩れた）"]
    if "samples" not in TB.embedded(page):
        problems.append("見本のデータが埋め込まれない（試料の前提が崩れた）")
    if "samples" in viewers or SAMPLE_MARK in page:
        problems.append(f"外す見本の列の無い案件に、外す見本の列か JS がある: {json.dumps(viewers.get('samples'), ensure_ascii=False)}")
    return problems


def unreadable_problems(result: dict) -> list[str]:
    """権限一覧が UTF-8 で読めない案件——モックは作り（表の検査の結果に依らず作る）、切り替えを載せずに警告する（#1813 の 1 パス目の指摘 1）。"""
    if result["code"] != 0 or result["page"] is None:
        return [f"読めない権限一覧でモックを作らない: exit={result['code']}: {result['out'][-300:]}"]
    found = [mark for mark in ABSENT_MARKS if mark in result["page"]]
    problems = [f"読めない権限一覧なのに見ている利用者の印がある: {found}"] if found else []
    if "見ている利用者を切り替えずに作った" not in result["out"]:
        problems.append(f"読めない権限一覧を警告しない: {result['out'][-300:]}")
    return problems


def menu_problems(module) -> list[str]:
    """外枠のメニューから外す項目名（`viewer_menu`）の照らし方が、メニューの並び（`frame_menu`）と同じこと——前後の空白を外し、外枠を描く画面の項目だけを数える
    （#1813 の 1 パス目の指摘 2）。陽性対照: 外枠を描く画面に見える項目が残れば外さない。
    外枠を描く画面は `D-` を外した設定で決める（#1849）——`中央のカード` のセルが `S-003（D-001）` なら、カードの画面 S-003 の見える項目を数えない。
    陽性対照: 同じ項目で `中央のカード` を置かなければ、S-003 の見える項目が残って外さない（試料「残る」）。"""
    check = module.screens_check
    sharer = module.Sharer(load(REAL_REPO / "plugins" / "spec-loop" / "scripts" / "check-qa-csv.py", f"qa_for_viewer_menu_{id(module)}"))
    frame = {check.FRAME_KEY: ["メニュー"]}
    carded = {check.FRAME_KEY: ["メニュー"], check.CARD_KEY: ["S-003（D-001）"]}   # 設定のセルに内部の層の番号を並べた中央のカード
    screens = [{"画面ID": "S-001", "種別": "list"}, {"画面ID": "S-002", "種別": "dialog"}, {"画面ID": "S-003", "種別": "detail"}]
    menu = {"menu": [{"group": "メニュー", "names": ["受注登録"]}]}
    seen = [{"番号": "I-1", "画面ID": "S-001", "まとまり": "メニュー", "項目名": "受注登録"},
            {"番号": "I-3", "画面ID": "S-003", "まとまり": "メニュー", "項目名": "受注登録"}]
    cases = {  # 名前: (項目, 外枠の設定, 期待)
        "空白": ([{"番号": "I-1", "画面ID": " S-001", "まとまり": " メニュー", "項目名": "受注登録 "}], frame, {"閲覧者": {"メニュー": ["受注登録"]}}),
        "ダイアログ": ([{"番号": "I-1", "画面ID": "S-001", "まとまり": "メニュー", "項目名": "受注登録"},
                     {"番号": "I-2", "画面ID": "S-002", "まとまり": "メニュー", "項目名": "受注登録"}], frame, {"閲覧者": {"メニュー": ["受注登録"]}}),
        "残る": (seen, frame, {}),
        "カードの D-": (seen, carded, {"閲覧者": {"メニュー": ["受注登録"]}}),
    }
    problems = []
    for name, (items, setting, expected) in cases.items():
        got = module.viewer_menu({"items": {"閲覧者": ["I-1"]}}, {"screens": screens, "items": items, "frame": menu}, setting, sharer)
        if got != expected:
            problems.append(f"外枠のメニューから外す項目名（{name}）が期待と違う: {got}（期待 {expected}）")
    return problems


def test_cases(world, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        results["good"] = good_problems(world.run(world.project("good", project_files()), script))
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files(column=False, denied=False)), script), False)
    if want("empty"):
        results["empty"] = absent_problems(world.run(world.project("empty", project_files(values=False, denied=False)), script), True)
    if want("no-roles"):
        results["no-roles"] = absent_problems(world.run(world.project("no-roles", project_files(roles=False)), script), True)
    if want("denied-only"):
        results["denied-only"] = denied_only_problems(world.run(world.project("denied-only", project_files(column=False)), script))
    if want("unreadable"):
        raw = {ROLES: ROLES_DENIED.encode("cp932")}
        results["unreadable"] = unreadable_problems(world.run(world.project("unreadable", project_files(column=False, denied=False), raw), script))
    if want("samples"):
        files = project_files(mapping=SAMPLE_VALUES, samples={"I-010.csv": SAMPLE_LIST}, extra_items=NFD_ITEM)
        results["samples"] = sample_problems(world.run(world.project("samples", files), script))
    if want("samples-spaces"):  # 隠した列の名前に前後の空白がある——検査は空白を外して読むので、見本の同じ名前の列を外す
        spaced = "I-017,S-001,受注の一覧,5, 金額 ,一覧の列,,,,,,,,Q-R-001\n"
        files = project_files(mapping={"I-017": "担当者"}, samples={"I-010.csv": SAMPLE_LIST}, extra_items=spaced)
        results["samples-spaces"] = sample_lists_problems(world.run(world.project("samples-spaces", files), script), {VIEWER: {"I-010": ["金額"]}})
    if want("samples-named"):  # 1 列目（行の名前）が隠れる一覧——行ごとの見本を埋め込み、外す列が 1 列目を指す
        files = project_files(mapping={"I-012": "担当者"}, samples={"I-010.csv": SAMPLE_NAMED, **SAMPLE_BY_ROW})
        results["samples-named"] = sample_lists_problems(world.run(world.project("samples-named", files), script), {VIEWER: {"I-010": ["顧客名"]}}, by_row=True)
    for name, extra in (("samples-visible-group", "I-018,S-001,受注の一覧 ,5,顧客名,一覧の列,,,,,,,,Q-R-001\n"),   # 汎用の描き方は一覧に描かない（まとまりに空白）
                        ("samples-visible-name", "I-018,S-001,受注の一覧,5, 顧客名 ,一覧の列,,,,,,,,Q-R-001\n"),    # 見本の描き方はその見出しで描かない（名前に空白）
                        ("samples-other-screen", "I-090,S-003,一覧,2,受注の一覧,一覧,,,,,,,,F-001\n"
                                                 "I-091,S-003,受注の一覧,1,顧客名,一覧の列,,,,,,,,F-001\n")):   # 別の画面の同じ名前の一覧の見える列
        if want(name):  # 同じ名前の見える列が、見本の描き方がその見出しで描く列ではない——外す（#1847 の 2 パス目の指摘）
            files = project_files(mapping={"I-012": "担当者"}, samples={"I-010.csv": SAMPLE_LIST}, extra_items=extra)
            results[name] = sample_lists_problems(world.run(world.project(name, files), script), {VIEWER: {"I-010": ["顧客名"]}})
    if want("samples-other-list"):  # 同じ画面のほかの一覧の、同じ名前の列を隠す——一覧 I-010 の列ではないので、見本の列は外さない
        files = project_files(mapping={"I-012": "担当者", "I-092": "担当者"}, samples={"I-010.csv": SAMPLE_LIST},
                              extra_items="I-092,S-001,空の一覧,2,金額,一覧の列,,,,,,,,F-001\n")
        results["samples-other-list"] = sample_lists_problems(world.run(world.project("samples-other-list", files), script), {VIEWER: {"I-010": ["顧客名"]}})
    if want("samples-list-hidden"):  # 一覧そのものを隠す——一覧ごと出ないので見本の列は外さない
        files = project_files(samples={"I-010.csv": SAMPLE_LIST})
        results["samples-list-hidden"] = sample_kept_problems(world.run(world.project("samples-list-hidden", files), script))
    if want("samples-same-name"):  # 同じ一覧に同じ名前の見える列がある——見本はその見出しで描くので外さない
        same = "I-018,S-001,受注の一覧,5,顧客名,一覧の列,,,,,,,,Q-R-001\n"
        files = project_files(mapping={"I-012": "担当者"}, samples={"I-010.csv": SAMPLE_NAMED}, extra_items=same)
        results["samples-same-name"] = sample_kept_problems(world.run(world.project("samples-same-name", files), script))
    if want("samples-same-nfd"):  # 隠した列と見える列が同じ NFD の名前——見本の描き方は見える列の見出しで描くので外さない
        same = f"I-018,S-001,受注の一覧,5,{NFD_COLUMN},一覧の列,,,,,,,,Q-R-001\n"
        files = project_files(mapping={"I-016": "担当者"}, samples={"I-010.csv": SAMPLE_LIST}, extra_items=NFD_ITEM + same)
        results["samples-same-nfd"] = sample_kept_problems(world.run(world.project("samples-same-nfd", files), script))
    if want("samples-button"):  # 一覧と同じ名前のまとまりの、一覧の列でない項目（ボタン）を隠す——一覧の列ではないので見本の列は外さない
        button = "I-018,S-001,受注の一覧,5,金額,ボタン,,,,,,,,F-002\n"
        files = project_files(mapping={"I-018": "担当者"}, samples={"I-010.csv": SAMPLE_LIST}, extra_items=button)
        results["samples-button"] = sample_kept_problems(world.run(world.project("samples-button", files), script))
    if want("samples-other"):  # 見本に、隠した列と同じ名前の列が無い
        files = project_files(mapping=SAMPLE_VALUES, samples={"I-010.csv": "受注日,金額\n2026/11/01,1000\n"}, extra_items=NFD_ITEM)
        results["samples-other"] = sample_kept_problems(world.run(world.project("samples-other", files), script))
    if want("menu"):
        results["menu"] = menu_problems(load(script or SCREEN_SPEC / "scripts" / TARGET, f"bm_viewer_menu_{world.count}_{len(results)}"))
    return results


def hook_problems(world, work: Path) -> list[str]:
    """正本のフックが作るサイトのモックにも見ている利用者が載り、節 3 に列が出る。"""
    files = TP.base_files()
    key = "docs/v1/" + DATA + "screen-items.csv"
    files[key] = with_column(files[key], {"I-022": "担当者"})
    files[key] += "I-022,S-002,操作,3,取り消す,ボタン,,,,,,,,F-002,担当者\n"
    transitions = "docs/v1/" + DATA + "transitions.csv"
    files[transitions] += "T-004,S-002,I-022,,,S-002,,F-002\n"
    files["docs/v1/requirements/roles.csv"] = "操作,担当者,閲覧者\n受注の登録,可,可\n"
    root, _, _, env = TP.project(work, world.screen_spec, files)
    pages = {"mocks.md": (root / "docs" / "mocks.md").read_text(encoding="utf-8"), **TP.spec_pages(root)}
    _, out, warnings = TP.build(root, env, pages)
    problems = [f"警告: {warnings}"] if warnings else []
    mock = root / "build" / "mkdocs" / "mock" / "v1" / "index.html"
    if not mock.is_file():
        return problems + ["サイトのモック v1 が無い"]
    page = mock.read_text(encoding="utf-8")
    got = sorted_lists((TB.embedded(page).get("viewers") or {}).get("items"))
    if got != {VIEWER: ["I-022"]}:
        problems.append(f"サイトのモックに見ている利用者が載らない: {got}")
    if MARKS[0] not in page:
        problems.append("サイトのモックに見ている利用者の描き方が載らない")
    s3 = TP.section(out.get(f"v1/{TP.SD}order-new.md", ""), "3. レイアウト")
    if "| まとまり | 並び順 | 番号 | 項目名 | 種類 | 出す利用者 |" not in s3 or "| 操作 | 3 | I-022 | 取り消す | ボタン | 担当者 |" not in s3:
        problems.append(f"節 3 の 種類 の後ろに出す利用者の列が出ない: {s3[:400]}")
    return problems


def reference_mismatches(module, mock_md: str) -> list[str]:
    problems = []
    cells = TB.table_cells(TB.section(mock_md, "## 見ている利用者（#1813）"))

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("問い合わせ", f"`{module.VIEWER_PARAM}`", cells.get("問い合わせ"))
    same("選びの名前", f"`{module.VIEWER_LABEL}`", cells.get("選びの名前"))
    same("選ばない値の文言", f"`{module.VIEWER_NONE}`", cells.get("選ばない値の文言"))
    same("選んだ印", '`<html data-viewer="<ロール>">`' if 'document.documentElement.setAttribute("data-viewer", role);' in module.VIEWER_APP else None,
         cells.get("選んだ印"))
    shown = TB.table_cells(TB.section(mock_md, "## 共有の層だけを出す")).get("項目", "")
    same("項目の埋め込む列の最後", module.SHOWN["items"][-1:], shown.replace("`", "").split("・")[-1:])
    return problems


REFERENCE_MUTATIONS = [
    ("| 問い合わせ | `viewer` |", "| 問い合わせ | `as` |"),
    ("| 選びの名前 | `見ている利用者` |", "| 選びの名前 | `利用者` |"),
    ("| 選ばない値の文言 | `（選ばない——全部を出す）` |", "| 選ばない値の文言 | `全員` |"),
    ("| 選んだ印 | `<html data-viewer=\"<ロール>\">` |", "| 選んだ印 | `data-role` |"),
    ("`入力の形`・`選択肢`・`出す利用者` |", "`入力の形`・`選択肢` |"),
]

# 本体の変異（名前, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("見ている利用者を埋め込まない", "    if viewers:\n        menu = viewer_menu", "    if False:\n        menu = viewer_menu", "good"),
    ("描き方を載せない", '    viewer_script = f"<script>{VIEWER_APP}</script>\\n" if viewed else ""\n', '    viewer_script = ""\n', "good"),
    ("選びを載せない", "{toggle}</button>{viewer_picker}<a id=", "{toggle}</button><a id=", "good"),
    ("隠すものの無い案件にも描き方を載せる", '    viewer_script = f"<script>{VIEWER_APP}</script>\\n" if viewed else ""\n',
     '    viewer_script = f"<script>{VIEWER_APP}</script>\\n"\n', "absent"),
    ("描き方を汎用の描き方の後ろに置く", "{json_for_script(data)}</script>\n{viewer_script}{renderer_script}", "{json_for_script(data)}</script>\n{renderer_script}{viewer_script}", "good"),
    ("隠すものが無くても埋め込む", "    if not hidden_items and not hidden_transitions:\n        return {}\n", "", "empty"),
    ("権限一覧が無くても埋め込む", "    if matrix is None or not matrix.roles:\n        return {}\n",
     "    if matrix is None:\n        from types import SimpleNamespace\n        matrix = SimpleNamespace(roles=[\"担当者\"], denied={})\n", "no-roles"),
    ("出す利用者を読まない", "            if names and not undecided(value) and role not in names:", "            if False:", "good"),
    ("未定のセルも隠す", "            if names and not undecided(value) and role not in names:", "            if names and role not in names:", "good"),
    ("前後の空白を外さない", "            names = {name.strip() for name in value.split(screens_check.SEPARATOR) if name.strip()}",
     "            names = {name for name in value.split(screens_check.SEPARATOR) if name}", "good"),
    ("隠した一覧の列を隠さない", "        hidden += [item[\"番号\"] for item in items if item[\"番号\"] not in hidden and item.get(\"種類\") == screens_check.LIST_COLUMN",
     "        hidden += [item[\"番号\"] for item in items if False and item.get(\"種類\") == screens_check.LIST_COLUMN", "good"),
    ("不可の遷移を隠さない", "            if role in matrix.denied.get(operation, ()) or (row.get(\"きっかけ\") or \"\") in hidden:",
     "            if (row.get(\"きっかけ\") or \"\") in hidden:", "denied-only"),
    ("隠した項目をきっかけにする遷移を隠さない", "            if role in matrix.denied.get(operation, ()) or (row.get(\"きっかけ\") or \"\") in hidden:",
     "            if role in matrix.denied.get(operation, ()):", "good"),
    ("行ける遷移の無くなったボタンを隠さない", "            if item.get(\"種類\") == screens_check.BUTTON and item[\"番号\"] not in hidden and mine and all(no in gone for no in mine):",
     "            if False:", "denied-only"),
    ("遷移の一部だけ隠れたボタンも隠す", "and mine and all(no in gone for no in mine):", "and mine and any(no in gone for no in mine):", "good"),
    ("不可でない値も隠す", "row[index].strip() == ROLE_DENIED}", "row[index].strip() != \"\"}", "good"),
    ("読めない権限一覧でモックを止める", "    except screens_check.Unreadable as e:  # 読めない権限一覧", "    except ZeroDivisionError as e:  # 読めない権限一覧", "unreadable"),
    ("メニューの照らし方で空白を外さない", 'trim = lambda item, key: (item.get(key) or "").strip()', 'trim = lambda item, key: item.get(key) or ""', "menu"),
    ("メニューにダイアログの項目も数える", 'if trim(item, "画面ID") in drawn\n', 'if True\n', "menu"),
    ("メニューの画面を D- を外さない設定で数える", "frame_screens(cleaned(frame, sharer), data[", "frame_screens(frame, data[", "menu"),
    ("項目の行に列を埋め込まない", '"入力の形", "選択肢", "出す利用者"],', '"入力の形", "選択肢"],', "good"),
    ("外す見本の列を埋め込まない", "            if columns:\n                hidden_samples[role] = columns", "            if False:\n                hidden_samples[role] = columns", "samples"),
    ("外す見本の列の JS を載せない", '        viewer_script += f"<script>{VIEWER_SAMPLE_APP}</script>\\n"', '        viewer_script += ""', "samples"),
    ("外す見本の列が無くても JS を載せる", '    if viewed and "samples" in data["viewers"]:', "    if viewed:", "good"),
    ("一覧を隠しても見本の列を外す", "        if own is None or no in hidden:", "        if own is None:", "samples-list-hidden"),
    ("同じ名前の見える列があっても外す", "        gone -= {nfc(", "        gone |= {nfc(", "samples-same-name"),
    ("一覧の列の名前を NFC にそろえない", '        gone = {nfc(trimmed(item, "項目名"))', '        gone = {(trimmed(item, "項目名"))', "samples"),
    ("隠した列の名前の空白を外さない", '        gone = {nfc(trimmed(item, "項目名"))', '        gone = {nfc(item.get("項目名") or "")', "samples-spaces"),
    ("見える列の名前を NFC にそろえない", '        gone -= {nfc(item.get("項目名") or "")', '        gone -= {(item.get("項目名") or "")', "samples-same-nfd"),
    ("一覧の列でない項目も数える", 'trimmed(item, "種類") == screens_check.LIST_COLUMN', 'True', "samples-button"),
    ("ほかの一覧の列も数える", ' and trimmed(item, "まとまり") == trimmed(own, "項目名")}', '}', "samples-other-list"),
    ("見える列にほかの一覧の列も数える", ' and item.get("まとまり") == own.get("項目名")}', '}', "samples"),
    ("見える列も空白を外して絞る", ' item.get("まとまり") == own.get("項目名")}', ' trimmed(item, "まとまり") == trimmed(own, "項目名")}', "samples-visible-group"),
    ("見える列の名前も空白を外す", '        gone -= {nfc(item.get("項目名") or "")', '        gone -= {nfc(trimmed(item, "項目名"))', "samples-visible-name"),
    ("見える列を画面ID で絞らない", '                 and item.get("画面ID") == own.get("画面ID") and item.get("まとまり")', '                 and item.get("まとまり")', "samples-other-screen"),
    ("外さない案件にも外す見本の列を埋め込む", "    if hidden_samples:  # 外す見本の列", "    if True:  # 外す見本の列", "samples-other"),
]
CHECK_SCREENS_MUTATIONS = {"不可でない値も隠す"}  # 権限一覧の読み方は check-screens.py の role_matrix にある


def mutation_results(world) -> list[tuple[str, bool, str]]:
    out = []
    sources = {name: (SCREEN_SPEC / "scripts" / name).read_text(encoding="utf-8") for name in (TARGET, "check-screens.py")}
    for index, (name, before, after, case) in enumerate(MUTATIONS):
        file = "check-screens.py" if name in CHECK_SCREENS_MUTATIONS else TARGET
        source = sources[file]
        if source.count(before) != 1:
            out.append((name, False, f"壊す箇所が {file} に {source.count(before)} 回現れる"))
            continue
        root = world.tmp / "mut" / str(index)
        shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
        (root / "screen-spec" / "scripts" / file).write_text(source.replace(before, after), encoding="utf-8")
        problems = test_cases(world, root / "screen-spec" / "scripts" / TARGET, only=[case]).get(case, [])
        out.append((name, bool(problems), problems[0] if problems else f"試料 {case} が緑のまま"))
    return out


# ---- 手元で回す部分

PAGE_PROBE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  const app = document.getElementById('app');
  const go = async (id) => { location.hash = '#'; await wait(); location.hash = '#screen=' + encodeURIComponent(id); await wait(); await wait(); };
  const has = (no) => !!stage.querySelector(`[data-item="${no}"]`);
  const chooser = () => Array.from(document.querySelectorAll('#chooser-panel:not([hidden]) button[data-transition]')).map((b) => b.getAttribute('data-transition'));
  const picker = document.getElementById('viewer-picker');
  const out = { view: document.documentElement.classList.contains('view-app'), viewer: document.documentElement.getAttribute('data-viewer'),
    options: picker ? Array.from(picker.options).map((o) => o.value) : null, picked: picker ? picker.value : null };
  await go('S-001');
  out.s001 = { I010: has('I-010'), I012: has('I-012'), I013: has('I-013'), I014: has('I-014') };
  await go('S-003');
  out.s003 = { I030: has('I-030'), I032: has('I-032') };
  await go('S-002');
  const save = stage.querySelector('button[data-item="I-021"]');
  if (save) { save.click(); await wait(); await wait(); }
  out.save = { found: !!save, choices: chooser(), current: app.getAttribute('data-current') };
  const close = document.getElementById('chooser-close');
  if (close && chooser().length) { close.click(); await wait(); }
  await go('S-002');
  const link = document.getElementById('app-view-link');
  out.link = link ? link.getAttribute('href') : null;
  return out;
}"""
# 選びを変えると、問い合わせを変えて開き直す——新しいページで確かめる（押下は害の無い帯の文字の上）
PICK_SETUP = r"""async function () {
  const picker = document.getElementById('viewer-picker');
  if (!picker) return { error: '選びが無い' };
  location.hash = '#screen=S-002';
  await new Promise((r) => setTimeout(r, 60));
  picker.value = '閲覧者';
  picker.dispatchEvent(new Event('change', { bubbles: true }));
  return { x: 5, y: 5 };
}"""
PICK_CHECK = r"""async function () {
  await new Promise((r) => setTimeout(r, 400));
  return { search: decodeURIComponent(location.search), hash: location.hash, viewer: document.documentElement.getAttribute('data-viewer'),
    I013: !!document.querySelector('#stage [data-item="I-013"]') };
}"""


def browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    repo = world.project(f"{tag}-browser", project_files())
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "none", "path": path},
                                          {"name": "viewer", "path": path, "query": "?viewer=" + VIEWER},
                                          {"name": "staff", "path": path, "query": "?viewer=担当者"},
                                          {"name": "unknown", "path": path, "query": "?viewer=経理"},
                                          {"name": "app", "path": path, "query": "?view=app&viewer=" + VIEWER}],
                                "probe": PAGE_PROBE,
                                "realClicks": [{"name": "pick", "path": path, "setup": PICK_SETUP, "check": PICK_CHECK}]},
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

    every = {"I010": True, "I012": True, "I013": True, "I014": True}
    r = out["results"]
    none, viewer, staff, unknown, app = (r.get(k) or {} for k in ("none", "viewer", "staff", "unknown", "app"))
    row("選びに 選ばない・担当者・閲覧者 が並ぶ", none.get("options") == ["", "担当者", VIEWER], none.get("options"))
    row("選ばない（既定）ときは、印が無く全部の項目が出る", none.get("viewer") is None and none.get("s001") == every
        and none.get("s003") == {"I030": True, "I032": True}, {k: none.get(k) for k in ("viewer", "s001", "s003")})
    row("選ばないときは、保存（I-021）を押すと分岐の欄に T-003・T-004 の 2 つが出る", sorted(none.get("save", {}).get("choices") or []) == ["T-003", "T-004"], none.get("save"))
    for label, p, tagged in (("viewer", viewer, ""), ("app", app, "?view=app で")):
        if label == "app":
            row("?view=app で開いている", p.get("view") is True, p.get("view"))
        row(f"{tagged}?viewer=閲覧者 で開くと印が付き、選びが 閲覧者 を指す", p.get("viewer") == VIEWER and p.get("picked") == VIEWER, {k: p.get(k) for k in ("viewer", "picked")})
        row(f"{tagged}閲覧者 には一覧（I-010）とその列（I-012）・行ける遷移の無くなったボタン（I-013）が出ず、ほかのボタン（I-014）は出る",
            p.get("s001") == {"I010": False, "I012": False, "I013": False, "I014": True}, p.get("s001"))
        row(f"{tagged}出す利用者が未定のセルの項目（I-030）は隠さない・閲覧者 だけに見せる項目（I-032）は出る",
            p.get("s003") == {"I030": True, "I032": True}, p.get("s003"))
        row(f"{tagged}保存（I-021）を押すと、閲覧者 の遷移（T-004）だけで分岐の欄を出さずに S-004 へ移る",
            p.get("save", {}).get("choices") == [] and p.get("save", {}).get("current") == "S-004", p.get("save"))
    row("画面だけを新しいタブで開くリンクが同じ利用者を持つ", (viewer.get("link") or "").startswith("?view=app&viewer=%E9%96%B2%E8%A6%A7%E8%80%85#screen="), viewer.get("link"))
    row("?viewer=担当者 では 閲覧者 だけに見せる項目（I-032）が出ず、遷移は全部出る",
        staff.get("s003") == {"I030": True, "I032": False} and staff.get("s001") == every and sorted(staff.get("save", {}).get("choices") or []) == ["T-003", "T-004"],
        {k: staff.get(k) for k in ("s003", "s001", "save")})
    row("一覧に無い値（?viewer=経理）は選ばないのと同じ", unknown.get("viewer") is None and unknown.get("picked") == "" and unknown.get("s001") == every,
        {k: unknown.get(k) for k in ("viewer", "picked", "s001")})
    pick = r.get("pick") or {}
    row("選びを 閲覧者 に変えると、問い合わせに viewer=閲覧者 を足して同じ画面で開き直す",
        "viewer=" + VIEWER in (pick.get("search") or "") and pick.get("hash") == "#screen=S-002" and pick.get("viewer") == VIEWER, pick)
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 7 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 7,
        "; ".join(out["errors"]))
    return rows, ""


# 見本のデータの一覧（#1847）——S-001 の一覧 I-010 の見出しと見本の行の値を読み、1 行目を押して行き先（S-003）の見出しの行の名前と I-030 を読む
SAMPLE_PROBE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  const app = document.getElementById('app');
  location.hash = '#'; await wait(); location.hash = '#screen=S-001'; await wait(); await wait();
  const wrap = stage.querySelector('[data-list="I-010"]');
  const table = wrap ? wrap.querySelector('table') : null;
  const out = { viewer: document.documentElement.getAttribute('data-viewer'), found: !!table };
  if (!table) return out;
  out.heads = Array.from(table.rows[0].cells).map((c) => c.textContent);
  out.cells = Array.from(table.querySelectorAll('tr[data-sample="row"] td')).map((c) => c.textContent);
  out.text = stage.textContent;
  const first = table.querySelector('tr[data-sample="row"]');
  if (first) { first.click(); await wait(); await wait(); }
  out.current = app.getAttribute('data-current');
  const picked = stage.querySelector('[data-role="sample-selected"]');
  out.selected = picked ? picked.textContent : null;
  const shown = stage.querySelector('[data-item="I-030"]');
  out.I030 = shown ? shown.textContent : null;
  return out;
}"""


def sample_browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    """見本のデータの一覧で、見ている利用者に隠した列が出ないこと（#1847）。"""
    tag = f"s{world.count}"
    plain = world.project(f"{tag}-samples", project_files(mapping=SAMPLE_VALUES, samples={"I-010.csv": SAMPLE_LIST}, extra_items=NFD_ITEM))
    named = world.project(f"{tag}-named", project_files(mapping={"I-012": "担当者"}, samples={"I-010.csv": SAMPLE_NAMED, **SAMPLE_BY_ROW}))
    for repo in (plain, named):
        got = world.run(repo, script)
        if got["code"] != 0:
            return None, f"モックを作れない: {got['out'][-300:]}"
    path = lambda repo: str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "none", "path": path(plain)},
                                          {"name": "viewer", "path": path(plain), "query": "?viewer=" + VIEWER},
                                          {"name": "staff", "path": path(plain), "query": "?viewer=担当者"},
                                          {"name": "unknown", "path": path(plain), "query": "?viewer=" + "存在しない利用者"},
                                          {"name": "app", "path": path(plain), "query": "?view=app&viewer=" + VIEWER},
                                          {"name": "named-none", "path": path(named)},
                                          {"name": "named-viewer", "path": path(named), "query": "?viewer=" + VIEWER}],
                                "probe": SAMPLE_PROBE}, ensure_ascii=False), encoding="utf-8")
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

    r = out["results"]
    secret = ("丸山商店", "川田商会", "秘密A", "秘密B")
    has_head = lambda p, name: any(name in unicodedata.normalize("NFC", h) for h in (p.get("heads") or []))   # 見える列の見出しは項目名のまま（NFD もある）
    for label, p in (("選ばない", r.get("none") or {}), ("?viewer=担当者", r.get("staff") or {}), ("一覧に無い値（?viewer=存在しない利用者）の", r.get("unknown") or {})):
        row(f"見本: {label}ときは、隠す列（顧客名・がっこう）の見出しと値が出る",
            p.get("found") and has_head(p, "顧客名") and has_head(p, "がっこう") and all(v in (p.get("cells") or []) for v in secret),
            {k: p.get(k) for k in ("found", "heads", "cells")})
    for label, p in (("?viewer=閲覧者", r.get("viewer") or {}), ("?view=app&viewer=閲覧者", r.get("app") or {})):
        row(f"見本: {label} では、隠した列（顧客名・がっこう）の見出しも値も一覧に出ず、ほかの列（受注日・金額）は出る",
            p.get("found") and not has_head(p, "顧客名") and not has_head(p, "がっこう") and has_head(p, "受注日") and has_head(p, "金額")
            and not any(v in (p.get("text") or "") for v in secret) and "2026/11/01" in (p.get("cells") or []),
            {k: p.get(k) for k in ("viewer", "found", "heads", "cells")})
    none, viewer = r.get("named-none") or {}, r.get("named-viewer") or {}
    row("見本: 選ばないときは、1 行目を押すと行き先（S-003）に行の名前と行ごとの見本が出る",
        none.get("current") == "S-003" and none.get("selected") == "（丸山商店）" and none.get("I030") == "丸山の番号",
        {k: none.get(k) for k in ("current", "selected", "I030")})
    row("見本: 1 列目（行の名前）が隠れる一覧は、?viewer=閲覧者 で行の名前が一覧に出ず、行を押しても行き先に行の名前と行ごとの見本が出ない",
        viewer.get("found") and not has_head(viewer, "顧客名") and not any(v in (viewer.get("text") or "") for v in secret)
        and viewer.get("current") == "S-003" and viewer.get("selected") is None and viewer.get("I030") != "丸山の番号",
        {k: viewer.get(k) for k in ("heads", "current", "selected", "I030")})
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("見本: file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("見本: 構文の誤りのある描き方（試料の S-005）のほかに、ページの例外が 0 件", not others, "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("表から外さない", '  DATA.items = DATA.items.filter(function (row) { return !items[row["番号"]]; });\n', "", "には一覧（I-010）"),
    ("遷移を表から外さない", '  DATA.transitions = DATA.transitions.filter(function (row) { return !transitions[row["番号"]]; });\n', "", "の遷移（T-004）だけで"),
    ("書き戻さない", "  holder.textContent = JSON.stringify(DATA);\n", "", "には一覧（I-010）"),
    ("画面だけのリンクに利用者を足さない", '  DATA.appView = DATA.appView + "&"', '  void ("&"', "同じ利用者を持つ"),
    ("一覧に無い値も選ぶ", "  if (V.roles.indexOf(role) < 0) role = null;", "", "一覧に無い値"),
    ("選び直しで開き直さない", "      location.href = location.pathname", "      void location.pathname", "開き直す"),
    ("見本の列を外さない", "    DATA.samples.lists[no] = {columns: keep.map", "    void ({columns: keep.map", "隠した列（顧客名・がっこう）の見出しも値も"),
    ("1 列目が隠れても行ごとの見本を使う", "    if (keep[0] !== 0) Object.keys(DATA.samples.screens)", "    if (false) Object.keys(DATA.samples.screens)", "行の名前と行ごとの見本が出ない"),
    ("外したものを書き戻さない", "  if (!drop || !DATA.samples) return;", "  return;", "隠した列（顧客名・がっこう）の見出しも値も"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-viewer-browser-") as tmp:
        world = TS.World(Path(tmp))
        rows, why = browser_rows(world, chrome, node)
        more, why2 = sample_browser_rows(world, chrome, node)
        if rows is None or more is None:
            print(why or why2)
            return 3
        rows += more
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
            more, why2 = sample_browser_rows(world, chrome, node, script)
            got, why = (got + more, "") if got is not None and more is not None else (None, why or why2)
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
    with tempfile.TemporaryDirectory(prefix="build-mock-viewer-test-") as tmp:
        world = TS.World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "absent", "empty", "no-roles", "denied-only", "unreadable", "menu",
                    "samples", "samples-spaces", "samples-named", "samples-list-hidden", "samples-same-name", "samples-same-nfd",
                    "samples-button", "samples-visible-group", "samples-visible-name", "samples-other-screen", "samples-other-list",
                    "samples-other"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        work = world.tmp / "hook"
        failures += [f"MkDocs のフック: {p}" for p in hook_problems(world, work)]
        if (world.plugins / "design-system-loaded").exists() or (work / "plugins" / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_viewer_reference")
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
