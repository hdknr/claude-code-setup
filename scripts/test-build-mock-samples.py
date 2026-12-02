#!/usr/bin/env python3
"""`build-mock.py` が見本のデータ（#1814）でモックを描く部分の回帰テスト。

    python3 scripts/test-build-mock-samples.py              # CI で回す部分（埋め込み・印・止まること・照合に入らないこと・フック・原本との一致・変異）
    python3 scripts/test-build-mock-samples.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、見本の行を押し比べる）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`）。正本の試料は `test-build-mock.py` の `base_files()` に、
項目を持たない画面 `S-009`・条件で分かれる一覧の遷移 `T-016`（`I-015` → `S-005`）と、版の外の `<docs>/screen-spec/samples/` の見本を足したもの。
一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**——見本（一覧の行・画面の中身の表・`項目,値`・押した行ごとの中身）がテストの書いた期待のとおりに埋め込まれ、どのセル（見出し・行の名前・ファイル名）からも `D-` が外れ、
   NFD のファイル名の行が NFC の行の名前に当たる。見本の描き方の JS・CSS と `<meta name="screen-spec-samples">`・何で作ったかの `見本のデータ` が載る。外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **警告して読まない**——名前の形・表に無い画面・一覧でない項目・`.csv` でない・見出しが無い・画面に無い項目・同じ項目を 2 度・一覧の見本に無い行（0 のまま）。
3. **置き場所**——`docs/` の下と根の直下のどちらでも読み、両方に在れば 1 で書かない。UTF-8 でなければ 2 で書かない。版の中の見本は読まない。
4. **見本を置かない案件**——見本の JSON・JS・CSS・印が無い（前と同じバイトは差分テストが見る——計画ファイル `docs/plans/issue-1814.md`）。空のディレクトリも同じ。
5. **照合に入らない**——spec-loop の `check-signoff.py` が、見本だけが違う 2 つのタグで 0。陽性対照: 同じ CSV を版の `requirements/` に置くと照合が違いを拾う。
6. **MkDocs のフック**——`write-screens.py mkdocs` で登録した正本のフックを偽の `File` で呼び、サイトのモックに見本と見本の描き方が載る（`test-screen-spec-pages.py` の足場を読み込む）。
7. **本体の定数が `references/mock.md` の「見本のデータ（#1814）」と一致する**（崩すと不一致になる陽性対照つき）。
8. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
一覧の見本の列と行と注記・同じ名前の列の見出しを使うこと・見本の行を押すと例の行と同じ遷移が起き、行き先の中身と見出しの行の名前が押した行で変わること（2 つの行を押し比べる）・
その行の見本が無い行は画面の見本で描くこと・条件で分かれる行は分岐の欄から選べ、タブの中身にも見本が当たること・項目を持たない画面とダイアログと描き方の差し替えの画面に中身の表が出ること・
`?view=app` で注記が隠れることを見る。本体を壊したモックで NG になる陽性対照も回す。道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
TARGET = "build-mock.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_samples")
TP = load(REAL_REPO / "scripts" / "test-screen-spec-pages.py", "test_screen_spec_pages_for_samples")

DATA = "requirements/screens/data/"
SAMPLES = "screen-spec/samples/"
NOTE = "見本（架空。列は仕様ではない）"
NFD_NAME = unicodedata.normalize("NFD", "がっこう")
EXTERNAL = re.compile(r"<script[^>]*\bsrc=|<link\b|<img\b|url\(|@import|https?://", re.I)

# 見本（`docs/screen-spec/samples/` からの相対の名前 → 中身）
GOOD = {
    "I-010.csv": "顧客名,受注日,金額\n山田商店,2026/11/01,1000\n鈴木商会,2026/11/02,2000 D-S-001\n佐藤,2026/11/03,3000\n",
    "I-015.csv": "﻿名前,メモ\nがっこう,学校\nほか,—\n",   # BOM つき。列の無い一覧
    "S-003.csv": "項目,値\nI-030,共通の番号\n",
    "S-003--I-010--山田商店.csv": "項目,値\n受注番号,A-0001\nI-032,山田の補足\n",   # 項目名でも番号でも引く
    "S-003--I-010--鈴木商会.csv": "明細 D-S-002,数量\nボルト,5\nナット,8\n",            # 中身の表（見出しから D- を外す）
    f"S-005--I-015--{NFD_NAME}.csv": "品名,数量\nえんぴつ,3\n",                       # NFD のファイル名（タブの中身）
    "S-009.csv": "日付,出来事\n2026/11/01,受け付けた\n2026/11/02,送った\n",          # 項目を持たない画面
    "S-004.csv": "確かめること\n数量\n",                                             # ダイアログ
    "S-008.csv": "機器,場所\nA,1F\n",                                                 # 描き方の差し替えの画面
    "I-061.csv": "版\n初版\n二版\n",
    "I-017.csv": "名前\nどれか\n",                                                  # 遷移の無い一覧（タブ S-006 の中）
    "S-003--I-061--初版.csv": "項目,値\nI-030,押せない行の値\n",                       # 押せない行で決まってはいけない見本
}
# 警告して読まないもの（ファイル名 → 警告に出る語）
SKIPPED = {
    "S-999.csv": "のどれでもない",
    "I-011.csv": "のどれでもない",                     # 一覧の列（一覧ではない）
    "S-003--I-011--x.csv": "一覧の項目でない",
    "S-003--I-010.csv": "のどれでもない",              # `--` の数
    "notes.txt": "でないので読まない",
    "S-006.csv": "見出しの行が無い",
    "S-003--I-010--いない人.csv": "行 'いない人' が無い",
    "S-007.csv": "読める行が無い",                     # 項目,値 の行が全部読めない
}
PARTIAL = {"S-002.csv": ("項目,値\nI-020,田中\nI-999,x\n顧客名,二度目\n保存,押す\n",
                         ["項目 'I-999' が画面 S-002 に無い", "項目 I-020 を 2 度指す", "項目 I-021 の種類が 表示・入力 でない"])}

EXPECTED = {
    "note": NOTE,
    "lists": {
        "I-010": {"columns": ["顧客名", "受注日", "金額"],
                  "rows": [["山田商店", "2026/11/01", "1000"], ["鈴木商会", "2026/11/02", "2000"], ["佐藤", "2026/11/03", "3000"]]},
        "I-015": {"columns": ["名前", "メモ"], "rows": [["がっこう", "学校"], ["ほか", "—"]]},
        "I-061": {"columns": ["版"], "rows": [["初版"], ["二版"]]},
        "I-017": {"columns": ["名前"], "rows": [["どれか"]]},
    },
    "screens": {
        "S-002": {"base": {"kind": "values", "values": {"I-020": "田中"}}, "byRow": {}},
        "S-003": {"base": {"kind": "values", "values": {"I-030": "共通の番号"}},
                  "byRow": {"I-010": {"山田商店": {"kind": "values", "values": {"I-030": "A-0001", "I-032": "山田の補足"}},
                                      "鈴木商会": {"kind": "table", "columns": ["明細", "数量"], "rows": [["ボルト", "5"], ["ナット", "8"]]}},
                             "I-061": {"初版": {"kind": "values", "values": {"I-030": "押せない行の値"}}}}},
        "S-004": {"base": {"kind": "table", "columns": ["確かめること"], "rows": [["数量"]]}, "byRow": {}},
        "S-005": {"base": None, "byRow": {"I-015": {"がっこう": {"kind": "table", "columns": ["品名", "数量"], "rows": [["えんぴつ", "3"]]}}}},
        "S-008": {"base": {"kind": "table", "columns": ["機器", "場所"], "rows": [["A", "1F"]]}, "byRow": {}},
        "S-009": {"base": {"kind": "table", "columns": ["日付", "出来事"], "rows": [["2026/11/01", "受け付けた"], ["2026/11/02", "送った"]]}, "byRow": {}},
    },
}


def project_files(samples: dict[str, str] | None = None, where: str = "docs/") -> dict[str, str]:
    """正本（`test-build-mock.py` の試料に、項目を持たない画面と条件で分かれる一覧の遷移を足す）と見本。"""
    files = TB.base_files()
    files["docs/v2/" + DATA + "screens.csv"] += "S-009,出来事の時系列,detail,,担当者,記入中,,経緯を見る,時系列を見る,F-001,,timeline.md,F-001\n"
    files["docs/v2/requirements/screens/timeline.md"] = TB.doc("S-009")
    files["docs/v2/" + DATA + "screen-items.csv"] += ("I-061,S-006,一覧,2,版の一覧,一覧,,,,,,,,F-001\n"   # 遷移の無い一覧
                                                     "I-017,S-001,一覧,7,遷移の無い一覧,一覧,,,,,,,,F-001\n")  # 分岐の欄と同じ画面の、遷移の無い一覧
    files["docs/v2/" + DATA + "transitions.csv"] += ("T-016,S-001,I-015,,明細から見るとき,S-005,,F-001\n"
                                                     "T-017,S-001,I-015,,消えた画面へ,S-404,,F-001\n"   # 行き先が画面の表に無い
                                                     "T-018,S-001,I-015,,もう一度見るとき,S-001,,F-001\n")   # いまの画面と同じ画面へ
    files["docs/v2/" + DATA + "transitions.csv"] = files["docs/v2/" + DATA + "transitions.csv"].replace(
        "T-007,", "T-014,S-001,I-015,,詳細から見るとき,S-003,,F-001\nT-007,", 1)   # T-014 に条件を足し、I-015 の行を分岐にする
    for name, body in (samples or {}).items():
        files[where + SAMPLES + name] = body
    return files


def all_samples() -> dict[str, str]:
    out = dict(GOOD)
    out.update({name: "a,b\n1,2\n" for name in SKIPPED})
    out["S-006.csv"] = "\n\n"
    out["S-007.csv"] = "項目,値\nI-999,x\n"
    out.update({name: body for name, (body, _) in PARTIAL.items()})
    return out


class World:
    def __init__(self, tmp: Path, plugin: Path = SCREEN_SPEC) -> None:
        self.tmp = tmp
        self.plugins = tmp / "plugins"
        self.screen_spec = TB.copy_plugin(plugin, self.plugins / "screen-spec")
        TB.copy_spec_loop(self.plugins / "spec-loop")
        trap = self.plugins / "design-system" / "scripts"
        trap.mkdir(parents=True)
        for name in ("check-design-system.py", "build-outputs.py"):
            (trap / name).write_text("from pathlib import Path\n(Path(__file__).resolve().parents[2] / 'design-system-loaded').write_text('x')\n", encoding="utf-8")
        self.count = 0

    def env(self, home: Path) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE")}
        env["HOME"] = str(home)
        return env

    def project(self, name: str, files: dict[str, str], raw: dict[str, bytes] | None = None) -> Path:
        self.count += 1
        case = self.tmp / "cases" / f"{self.count}-{name}"
        case.mkdir(parents=True)
        repo = TB.make_repo(case, files, "git")
        for rel, body in (raw or {}).items():
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        return repo

    def run(self, repo: Path, script: Path | None = None) -> dict:
        script = script or self.screen_spec / "scripts" / TARGET
        home = repo.parent / "home"
        home.mkdir(exist_ok=True)
        before = (TB.snapshot(self.plugins), TB.snapshot(repo, skip="build/"))
        proc = subprocess.run([sys.executable, "-I", str(script), str(repo / "docs")], capture_output=True, text=True,
                              cwd=repo.parent, env=self.env(home))
        after = (TB.snapshot(self.plugins), TB.snapshot(repo, skip="build/"))
        out_file = repo / "build" / "mock" / "v2" / "index.html"
        page = out_file.read_text(encoding="utf-8") if out_file.is_file() else None
        built = sorted(TB.snapshot(repo / "build")) if (repo / "build").is_dir() else []
        return {"code": proc.returncode, "out": proc.stdout + proc.stderr, "page": page, "built": built, "wrote_elsewhere": before != after}


def meta(page: str) -> dict[str, str]:
    return dict(re.findall(r'<meta name="screen-spec-([a-z-]+)" content="([^"]*)">', page))


def good_problems(result: dict, root_label: str) -> list[str]:
    problems = []
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    if data.get("samples") != EXPECTED:
        problems.append(f"埋め込んだ見本が期待と違う: {json.dumps(data.get('samples'), ensure_ascii=False)[:600]}")
    if "D-" in json.dumps(data.get("samples"), ensure_ascii=False):
        problems.append("見本に D- の番号が残る")
    if not str(data.get("provenance", {}).get("見本のデータ", "")).startswith("コミット "):
        problems.append(f"何で作ったかに見本のデータのコミットが無い: {data.get('provenance')}")
    if not meta(page).get("samples", "").startswith("コミット "):
        problems.append("<meta name=\"screen-spec-samples\"> が無い")
    for mark in ('<style id="screen-spec-samples">', "html.view-app .sample-note { display: none; }", "var S = DATA.samples;"):
        if mark not in page:
            problems.append(f"見本の描き方が載らない: {mark}")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"書いたファイルが {result['built']}")
    if result["wrote_elsewhere"]:
        problems.append("出力のほかを書いた")
    for name, word in SKIPPED.items():
        if not any(name in line and word in line for line in result["out"].splitlines()):
            problems.append(f"{name} を読まない警告（{word}）が無い")
    for name, (_, words) in PARTIAL.items():
        for word in words:
            if word not in result["out"]:
                problems.append(f"{name} の行の警告（{word}）が無い")
    if root_label not in result["out"] or "警告" not in result["out"]:
        problems.append(f"警告が見本の置き場所（{root_label}）を名指さない")
    return problems


def absent_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    found = [mark for mark in ('"samples"', "screen-spec-samples", "sample-note", "DATA.samples", "見本のデータ") if mark in page]
    return [f"見本を置かないのに見本の印がある: {found}"] if found else []


def signoff_problems(world: World, where: str) -> list[str]:
    """B5: 見本だけが違う 2 つのタグで照合が 0。`where` を版の中（陽性対照）にすると 1 になる。"""
    repo = world.project(f"signoff-{where.strip('/').replace('/', '-')}", project_files())
    env = world.env(repo.parent / "home")
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    TB.git(repo, "tag", "signoff/v2/req-9")
    for name, body in GOOD.items():
        path = repo / where / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    TB.git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "add", "-A")
    TB.git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "見本")
    TB.git(repo, "tag", "signoff/v2/budget-9")
    proc = subprocess.run([sys.executable, "-I", str(world.plugins / "spec-loop" / "scripts" / "check-signoff.py"), "--repo", str(repo),
                           "--version", "2", "--req", "signoff/v2/req-9", "--budget", "signoff/v2/budget-9"],
                          capture_output=True, text=True, env=env, cwd=repo.parent)
    return [f"exit={proc.returncode}: {(proc.stdout + proc.stderr)[-400:]}"] if proc.returncode != 0 else []


def hook_problems(world: World, work: Path) -> list[str]:
    """B6: 正本のフックが作るサイトのモックにも見本が載る。"""
    files = TP.base_files()
    files["docs/" + SAMPLES + "S-001.csv"] = "日付,出来事\n2026/11/01,受け付けた D-S-001\n"
    root, _, _, env = TP.project(work, world.screen_spec, files)
    pages = {"mocks.md": (root / "docs" / "mocks.md").read_text(encoding="utf-8")}
    _, _, warnings = TP.build(root, env, pages)
    mock = root / "build" / "mkdocs" / "mock" / "v1" / "index.html"
    if not mock.is_file():
        return [f"サイトのモックが無い（警告: {warnings}）"]
    page = mock.read_text(encoding="utf-8")
    samples = TB.embedded(page).get("samples", {})
    want = {"kind": "table", "columns": ["日付", "出来事"], "rows": [["2026/11/01", "受け付けた"]]}
    problems = []
    if samples.get("screens", {}).get("S-001", {}).get("base") != want:
        problems.append(f"サイトのモックに見本が載らない: {samples}")
    if "var S = DATA.samples;" not in page:
        problems.append("サイトのモックに見本の描き方が載らない")
    return problems


def test_cases(world: World, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        repo = world.project("good", project_files(all_samples()))
        results["good"] = good_problems(world.run(repo, script), "docs/screen-spec/samples")
    if want("root"):
        repo = world.project("root", project_files(GOOD, where=""))
        got = world.run(repo, script)
        samples = TB.embedded(got["page"]).get("samples") if got["page"] else None
        results["root"] = [] if got["code"] == 0 and samples == {**EXPECTED, "screens": {k: v for k, v in EXPECTED["screens"].items() if k != "S-002"}} \
            else [f"根の直下の見本を読まない: exit={got['code']} {got['out'][-300:]}"]
    if want("both"):
        files = project_files(GOOD)
        files.update({SAMPLES + "S-009.csv": GOOD["S-009.csv"]})
        got = world.run(world.project("both", files), script)
        results["both"] = [] if got["code"] == 1 and not got["built"] and "見本のデータのディレクトリが 2 つある" in got["out"] \
            else [f"両方に在るのに exit={got['code']} built={got['built']}: {got['out'][-300:]}"]
    if want("not-utf8"):
        repo = world.project("not-utf8", project_files(GOOD), raw={"docs/" + SAMPLES + "I-010.csv": "顧客名\n山田\n".encode("cp932")})
        got = world.run(repo, script)
        results["not-utf8"] = [] if got["code"] == 2 and not got["built"] and "I-010.csv" in got["out"] \
            else [f"UTF-8 でないのに exit={got['code']} built={got['built']}: {got['out'][-300:]}"]
    if want("csv-error"):
        repo = world.project("csv-error", project_files({**GOOD, "S-009.csv": "日付,出来事\n1,\"" + "x" * 200000 + "\"\n"}))
        got = world.run(repo, script)
        results["csv-error"] = [] if got["code"] == 2 and not got["built"] and "CSV として読めない" in got["out"] \
            else [f"CSV として読めないのに exit={got['code']} built={got['built']}: {got['out'][-300:]}"]
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files()), script))
    if want("empty-dir"):
        repo = world.project("empty-dir", project_files({"README.md": "メモ\n"}))
        (repo / "docs" / SAMPLES / "README.md").unlink()
        results["empty-dir"] = absent_problems(world.run(repo, script))
    if want("only-skipped"):
        results["only-skipped"] = absent_problems(world.run(world.project("only-skipped", project_files({"S-999.csv": "a\n1\n", "S-007.csv": "項目,値\nI-999,x\n"})), script))
    if want("in-version"):
        results["in-version"] = absent_problems(world.run(world.project("in-version", project_files(GOOD, where="docs/v2/")), script))
    return results


def section(markdown: str, heading: str) -> str:
    return TB.section(markdown, heading)


def reference_mismatches(module, mock_md: str) -> list[str]:
    problems = []
    cells = TB.table_cells(section(mock_md, "## 見本のデータ（#1814）"))

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("置き場所", f"`<docs の親>/{module.SAMPLES}/`（版の外）", cells.get("置き場所"))
    same("見本の注記", f"`{module.SAMPLE_NOTE}`", cells.get("見本の注記"))
    same("値の見出し", f"`{','.join(module.SAMPLE_VALUES_HEADER)}`", cells.get("値の見出し"))
    same("名前の区切り", f"`{module.SAMPLE_KEY_SEPARATOR}`", cells.get("名前の区切り"))
    same("値を置き換える項目の種類", "・".join(f"`{k}`" for k in module.SAMPLE_VALUE_KINDS), cells.get("値を置き換える項目の種類"))
    same("ファイルの拡張子", module.SAMPLE_SUFFIX, ".csv" if "`<画面ID>.csv`" in section(mock_md, "## 見本のデータ（#1814）") else None)
    return problems


REFERENCE_MUTATIONS = [
    ("| 置き場所 | `<docs の親>/screen-spec/samples/`（版の外） |", "| 置き場所 | `<docs の親>/screen-spec/sample/`（版の外） |"),
    ("| 見本の注記 | `見本（架空。列は仕様ではない）` |", "| 見本の注記 | `見本` |"),
    ("| 値の見出し | `項目,値` |", "| 値の見出し | `番号,値` |"),
    ("| 名前の区切り | `--` |", "| 名前の区切り | `__` |"),
    ("| 値を置き換える項目の種類 | `表示`・`入力` |", "| 値を置き換える項目の種類 | `表示` |"),
]

# 本体の変異（名前, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("D- を外さない", "        return nfc(sharer.clean(value.strip()))\n", "        return nfc(value.strip())\n", "good"),
    ("NFC にそろえない", '    return unicodedata.normalize("NFC", text)\n', "    return text\n", "good"),
    ("両方に在っても止めない", "    if len(found) > 1:  # 描き方の", "    if False:  # 描き方の", "both"),
    ("docs の下を探さない", "    inside, root = docs / SAMPLES, docs.resolve().parent / SAMPLES\n",
     "    inside, root = docs / 'nowhere', docs.resolve().parent / SAMPLES\n", "good"),
    ("UTF-8 でないものを置き換えて読む", '            text = path.read_text(encoding="utf-8-sig")\n',
     '            text = path.read_text(encoding="utf-8-sig", errors="replace")\n', "not-utf8"),
    ("読んだ見本が無くても埋め込む", "    if not used:\n        return None, [], warnings\n", "    if not used:\n        return {\"note\": SAMPLE_NOTE, \"lists\": {}, \"screens\": {}}, [], warnings\n", "only-skipped"),
    ("一覧の見本に無い行も読む", "        if name not in names:\n", "        if False:\n", "good"),
    ("同じ項目の 2 度目も読む", "                if found in values:\n", "                if False:\n", "good"),
    ("見本の描き方を載せない", '    sample_script = f"<script>{SAMPLE_APP}</script>\\n" if samples else ""\n', '    sample_script = ""\n', "good"),
    ("見本の無い案件にも描き方を載せる", '    sample_style = f\'\\n<style id="screen-spec-samples">{SAMPLE_STYLE}</style>\' if samples else ""\n',
     '    sample_style = f\'\\n<style id="screen-spec-samples">{SAMPLE_STYLE}</style>\'\n', "absent"),
    ("CSV の誤りを受けない", '            raise screens_check.Unreadable(f"{path}: CSV として読めない（{e}）") from None\n', "            raise\n", "csv-error"),
    ("読める行の無い値の見本も読む", '            if not values:\n                warnings.append(f"{path}: 読める行が無いので読まない")\n                continue\n', "", "only-skipped"),
    ("項目の種類を見ない", '                if items[found].get("種類") not in SAMPLE_VALUE_KINDS:\n', "                if False:\n", "good"),
    ("何で作ったかに見本を書かない", '        provenance["見本のデータ"] = source_of_renderers(sample_dir, sample_files)\n',
     '        provenance["見本のデータ"] = "書かない"\n', "good"),
]


def mutation_results(world: World) -> list[tuple[str, bool, str]]:
    source = (SCREEN_SPEC / "scripts" / TARGET).read_text(encoding="utf-8")
    out = []
    for index, (name, before, after, case) in enumerate(MUTATIONS):
        if source.count(before) != 1:
            out.append((name, False, f"壊す箇所が本体に {source.count(before)} 回現れる"))
            continue
        root = world.tmp / "mut" / str(index)
        shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
        script = root / "screen-spec" / "scripts" / TARGET
        script.write_text(source.replace(before, after), encoding="utf-8")
        problems = test_cases(world, script, only=[case]).get(case, [])
        out.append((name, bool(problems), problems[0] if problems else f"試料 {case} が緑のまま"))
    return out


# ---- 手元で回す部分

PROBE = r"""
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [chrome, planPath, outPath] = process.argv.slice(2);
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const profile = mkdtempSync(join(tmpdir(), 'mock-samples-'));
const proc = spawn(chrome, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function finish(result, code) {
  writeFileSync(outPath, JSON.stringify(result, null, 1));
  try { proc.kill('SIGKILL'); } catch (e) { /* 止まっている */ }
  try { rmSync(profile, { recursive: true, force: true }); } catch (e) { /* 結果は書いた */ }
  process.exit(code);
}
setTimeout(() => finish({ error: '時間切れ（90 秒）' }, 3), 90000);
let port = null;
for (let i = 0; i < 150 && port === null; i++) {
  const file = join(profile, 'DevToolsActivePort');
  if (existsSync(file)) port = readFileSync(file, 'utf8').split('\n')[0].trim() || null;
  if (port === null) await sleep(100);
}
if (port === null) finish({ error: 'Chrome の DevTools の口が開かない' }, 3);
const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = targets.find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
let seq = 0;
const pending = new Map();
const requests = [];
const errors = [];
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); return; }
  if (msg.method === 'Network.requestWillBeSent') requests.push(msg.params.request.url);
  if (msg.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(msg.params.exceptionDetails).slice(0, 2000));
};
const send = (method, params = {}) => new Promise((resolve) => { const id = ++seq; pending.set(id, resolve); ws.send(JSON.stringify({ id, method, params })); });
await send('Network.enable');
await send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
await send('Runtime.enable');
await send('Page.enable');
const results = {};
for (const mock of plan.mocks) {
  await send('Page.navigate', { url: pathToFileURL(mock.path).href + (mock.query || '') });
  await sleep(800);
  const r = await send('Runtime.evaluate', { expression: `(${plan.probe})()`, awaitPromise: true, returnByValue: true });
  results[mock.name] = r.result && r.result.result ? r.result.result.value : { error: JSON.stringify(r).slice(0, 300) };
}
// 利用者の押下（script の click() ではリスナーの間にマイクロタスクが走らず、描き直しの順が変わる）——新しく読み込んだページで
for (const real of plan.realClicks || []) {
  await send('Page.navigate', { url: pathToFileURL(real.path).href + '?real' });
  await sleep(800);
  const at = await send('Runtime.evaluate', { expression: `(${real.setup})()`, awaitPromise: true, returnByValue: true });
  const xy = at.result && at.result.result ? at.result.result.value : null;
  if (!xy || typeof xy.x !== 'number') { results[real.name] = { error: 'setup: ' + JSON.stringify(at).slice(0, 300) }; continue; }
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) {
    await send('Input.dispatchMouseEvent', { type, x: xy.x, y: xy.y, button: 'left', clickCount: type === 'mouseMoved' ? 0 : 1 });
  }
  await sleep(300);
  const r = await send('Runtime.evaluate', { expression: `(${real.check})()`, awaitPromise: true, returnByValue: true });
  results[real.name] = r.result && r.result.result ? r.result.result.value : { error: JSON.stringify(r).slice(0, 300) };
}
await sleep(300);
finish({ results, requests, errors }, 0);
"""

# ページの中で走らせる。見本の一覧・行の押下・行き先の中身を読んで返す
PAGE_PROBE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  const app = document.getElementById('app');
  const go = async (id) => { location.hash = '#'; await wait(); location.hash = '#screen=' + encodeURIComponent(id); await wait(); await wait(); };
  const visible = (n) => !!n && getComputedStyle(n).display !== 'none' && n.getClientRects().length > 0;
  const list = (no) => {
    const wrap = stage.querySelector(`[data-list="${no}"]`);
    if (!wrap) return null;
    const table = wrap.querySelector('table');
    const rows = Array.from(table.rows);
    return { sample: wrap.getAttribute('data-sample'), note: visible(wrap.querySelector('[data-role=sample-note]')),
      heads: Array.from(rows[0].cells).map((c) => [c.textContent, c.getAttribute('data-item')]),
      rows: rows.slice(1).map((r) => Array.from(r.cells).map((c) => c.textContent)),
      clickable: rows.slice(1).map((r) => r.classList.contains('clickable')) };
  };
  const screenOf = (id) => {
    const h1 = stage.querySelector(`[data-role="screen-name"][data-screen="${id}"]`);
    if (!h1) return { found: false };
    const box = stage.querySelector(`[data-sample="content"][data-sample-screen="${id}"]`);
    const named = h1.querySelector('[data-role=sample-selected]');
    const out = { found: true, title: h1.textContent, selected: named ? named.textContent : null, current: app.getAttribute('data-current'),
      table: box && box.querySelector('table') ? Array.from(box.querySelector('table').rows).map((r) => Array.from(r.cells).map((c) => c.textContent)) : null,
      note: box ? visible(box.querySelector('[data-role=sample-note]')) : null, values: {} };
    stage.querySelectorAll('[data-sample="value"]').forEach((n) => { out.values[n.getAttribute('data-item')] = n.tagName === 'INPUT' ? n.value : n.textContent; });
    return out;
  };
  const press = async (no, name) => {
    const tr = stage.querySelector(`[data-list="${no}"] tr[data-sample-name="${name}"]`);
    if (!tr) return false;
    tr.click(); await wait(); await wait();
    return true;
  };
  const chooser = () => Array.from(document.querySelectorAll('#chooser-panel:not([hidden]) button[data-transition]')).map((b) => b.getAttribute("data-transition"));
  const out = { view: document.documentElement.classList.contains('view-app') };
  await go('S-001');
  out.listI010 = list('I-010');
  out.listI015 = list('I-015');
  out.yamada = await press('I-010', '山田商店') ? screenOf('S-003') : null;
  out.selectedRow = stage.querySelector('tr.sample-selected') ? 'none-after-move' : 'none';
  await go('S-001');
  out.selectedMark = Array.from(stage.querySelectorAll('[data-list="I-010"] tr.sample-selected')).map((r) => r.getAttribute('data-sample-name'));
  out.suzuki = await press('I-010', '鈴木商会') ? screenOf('S-003') : null;
  await go('S-001');
  out.sato = await press('I-010', '佐藤') ? screenOf('S-003') : null;
  await go('S-006');
  const fixed = stage.querySelector('[data-list="I-061"] tr[data-sample-name="初版"]');
  out.unclickable = fixed ? { clickable: fixed.classList.contains('clickable') } : null;
  if (fixed) { fixed.click(); await wait(); await wait(); out.unclickable.current = app.getAttribute('data-current'); }
  await go('S-003');
  out.afterUnclickable = screenOf('S-003');
  await go('S-001');
  if (await press('I-015', 'がっこう')) {
    out.closedChoices = chooser();
    const close = document.getElementById('chooser-close');
    if (close) { close.click(); await wait(); }
  }
  await go('S-005');
  out.afterClose = screenOf('S-005');
  await go('S-001');
  if (await press('I-015', 'がっこう')) {
    const gone = document.querySelector('#chooser-panel:not([hidden]) button[data-transition="T-017"]');
    if (gone) { gone.click(); await wait(); await wait(); }
    out.missingCurrent = app.getAttribute('data-current');
  }
  await go('S-005');
  out.afterMissing = screenOf('S-005');
  await go('S-001');
  const pressed = await press('I-015', 'がっこう');
  out.choices = pressed ? chooser() : null;
  await press('I-017', 'どれか');   // 欄を開いたまま、遷移の無い一覧の行を押す（欄は開いたまま）
  const heading = document.querySelector('#chooser-body .chooser > div');
  if (heading) { heading.click(); await wait(); }   // 欄の中の選びでないところを押す
  const choice = document.querySelector('#chooser-panel:not([hidden]) button[data-transition="T-016"]');
  if (choice) { choice.click(); await wait(); await wait(); }
  out.tab = screenOf('S-005');
  out.tabParent = screenOf('S-003');
  await go('S-001');
  await press('I-010', '鈴木商会');   // 一覧 I-010 の行で詳細へ
  await go('S-001');
  if (await press('I-015', 'がっこう')) {   // 別の一覧 I-015 の行でタブへ
    const tabChoice = document.querySelector('#chooser-panel:not([hidden]) button[data-transition="T-016"]');
    if (tabChoice) { tabChoice.click(); await wait(); await wait(); }
  }
  out.otherList = screenOf('S-005');
  await go('S-003');
  out.backToDetail = screenOf('S-003');
  await go('S-009');
  out.timeline = screenOf('S-009');
  await go('S-004');
  out.dialog = screenOf('S-004');
  await go('S-008');
  out.renderer = screenOf('S-008');
  await go('S-002');
  out.form = screenOf('S-002');
  return out;
}"""


# 利用者の押下で、分岐の欄からいまの画面と同じ画面（T-018）を選ぶ。行の押下は script でよい（例の行の押下が押下の処理の中なので順は変わらない）
REAL_SETUP = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  location.hash = '#screen=S-001'; await wait(); await wait();
  const tr = document.querySelector('#stage [data-list="I-015"] tr[data-sample-name="がっこう"]');
  if (!tr) return { error: '行が無い' };
  tr.click(); await wait(); await wait();
  const b = document.querySelector('#chooser-panel:not([hidden]) button[data-transition="T-018"]');
  if (!b) return { error: '欄に T-018 が無い' };
  b.scrollIntoView({ block: 'center' }); await wait();
  const r = b.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}"""
REAL_CHECK = r"""async function () {
  await new Promise((r) => setTimeout(r, 60));
  return { current: document.getElementById('app').getAttribute('data-current'),
    marked: Array.from(document.querySelectorAll('#stage [data-list="I-015"] tr.sample-selected')).map((r) => r.getAttribute('data-sample-name')) };
}"""


def browser_rows(world: World, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    repo = world.project(f"{tag}-browser", project_files(GOOD | {"S-002.csv": "項目,値\nI-020,田中\n"}))
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "page", "path": path}, {"name": "app", "path": path, "query": "?view=app"}],
                                "probe": PAGE_PROBE,
                                "realClicks": [{"name": "same", "path": path, "setup": REAL_SETUP, "check": REAL_CHECK}]},
                               ensure_ascii=False), encoding="utf-8")
    probe = world.tmp / f"{tag}-probe.mjs"
    probe.write_text(PROBE, encoding="utf-8")
    result = world.tmp / f"{tag}-result.json"
    proc = subprocess.run([node, str(probe), chrome, str(plan), str(result)], capture_output=True, text=True, timeout=150)
    if proc.returncode != 0 or not result.is_file():
        return None, f"node が失敗した: {proc.returncode} {(proc.stdout + proc.stderr)[-300:]}"
    out = json.loads(result.read_text(encoding="utf-8"))
    if "error" in out:
        return None, out["error"]
    p, a, same = out["results"]["page"], out["results"]["app"], out["results"].get("same") or {}
    rows: list[tuple[str, bool, str]] = []

    def row(what: str, ok: bool, detail: object = "") -> None:
        rows.append((what, bool(ok), json.dumps(detail, ensure_ascii=False)[:300] if not isinstance(detail, str) else detail[:300]))

    l10 = p.get("listI010") or {}
    row("列のある一覧 I-010 が見本の列と行で描かれ、注記が見え、同じ名前の列（受注日・顧客名）は表の列の見出しのまま、見本に無い列は無い",
        l10.get("sample") == "list" and l10.get("note") and l10.get("rows") == [["山田商店", "2026/11/01", "1000"], ["鈴木商会", "2026/11/02", "2000"], ["佐藤", "2026/11/03", "3000"]]
        and l10.get("heads") == [["顧客名", "I-012"], ["受注日 ⇅", "I-011"], ["金額", None]] and l10.get("clickable") == [True, True, True], l10)
    l15 = p.get("listI015") or {}
    row("列の無い一覧 I-015 が見本の列と行で描かれ、注記が見える", l15.get("sample") == "list" and l15.get("note")
        and l15.get("rows") == [["がっこう", "学校"], ["ほか", "—"]] and l15.get("heads") == [["名前", None], ["メモ", None]], l15)
    y, s, t = p.get("yamada") or {}, p.get("suzuki") or {}, p.get("sato") or {}
    row("見本の行（山田商店）を押すと例の行と同じ遷移（T-002 → S-003）が起き、中身がその行の見本の値になり、見出しに行の名前が出る",
        y.get("current") == "S-003" and y.get("selected") == "（山田商店）" and y.get("values") == {"I-030": "A-0001", "I-032": "山田の補足"}, y)
    row("別の行（鈴木商会）を押すと中身がその行の見本の表に変わり、見出しの行の名前も変わる",
        s.get("current") == "S-003" and s.get("selected") == "（鈴木商会）" and s.get("table") == [["明細", "数量"], ["ボルト", "5"], ["ナット", "8"]]
        and s.get("note") and s.get("values", {}).get("I-030") != "A-0001", s)
    row("その行の見本が無い行（佐藤）は画面の見本で描き、行の名前は出す", t.get("current") == "S-003" and t.get("selected") == "（佐藤）"
        and t.get("values") == {"I-030": "共通の番号"} and t.get("table") is None, t)
    u, au = p.get("unclickable") or {}, p.get("afterUnclickable") or {}
    row("遷移の無い一覧（I-061）の見本の行は押せる印を持たず、押しても遷移せず、選んだ行も前に押して遷移した行（佐藤）のまま変わらない",
        u.get("clickable") is False and u.get("current") == "S-006" and au.get("values", {}).get("I-030") == "共通の番号" and au.get("selected") == "（佐藤）",
        {"row": u, "S-003": au})
    ac = p.get("afterClose") or {}
    am = p.get("afterMissing") or {}
    row("分岐の欄で行き先が画面の表に無い選び（T-017）を押した行（がっこう）は、選んだ行として残らない",
        p.get("missingCurrent") == "S-001" and am.get("selected") is None and am.get("table") is None, {"current": p.get("missingCurrent"), "S-005": am})
    row("分岐の欄を開いて「閉じる」で閉じた行（がっこう）は、選んだ行として残らない",
        p.get("closedChoices") == ["T-014", "T-016", "T-017", "T-018"] and ac.get("selected") is None and ac.get("table") is None, {"choices": p.get("closedChoices"), "S-005": ac})
    row("一覧に戻ると、最後に押した行に印が付く", p.get("selectedMark") == ["山田商店"], p.get("selectedMark"))
    row("利用者の押下で分岐の欄からいまの画面と同じ画面への遷移（T-018）を選ぶと、描き直した一覧で押した行（がっこう）に印が付く",
        same.get("current") == "S-001" and same.get("marked") == ["がっこう"], same)
    tab, parent = p.get("tab") or {}, p.get("tabParent") or {}
    row("条件で分かれる行（I-015 の がっこう）は分岐の欄を出し、欄を開いたまま遷移の無い一覧の行や欄の見出しを押してから選んでも、行き先のタブ S-005 の中身が NFD のファイル名の行の見本になる",
        p.get("choices") == ["T-014", "T-016", "T-017", "T-018"] and tab.get("current") == "S-005" and tab.get("selected") == "（がっこう）"
        and tab.get("table") == [["品名", "数量"], ["えんぴつ", "3"]], {"choices": p.get("choices"), "tab": tab})
    row("タブの親 S-003 は、押した一覧（I-015）に掛かる見本を持たないので、一覧 I-010 で最後に押して遷移した行（佐藤。行の見本は無い）の名前と画面の見本で描く",
        parent.get("selected") == "（佐藤）" and parent.get("values", {}).get("I-030") == "共通の番号", parent)
    ol, bd = p.get("otherList") or {}, p.get("backToDetail") or {}
    row("一覧 I-010 の行（鈴木商会）で詳細へ行き、別の一覧 I-015 の行（がっこう）でタブへ行った後に詳細に戻ると、詳細は一覧 I-010 の行（鈴木商会）の見本で描く",
        ol.get("selected") == "（がっこう）" and bd.get("selected") == "（鈴木商会）" and bd.get("table") == [["明細", "数量"], ["ボルト", "5"], ["ナット", "8"]],
        {"S-005": ol, "S-003": bd})
    tl = p.get("timeline") or {}
    row("項目を持たない画面 S-009 に、見出しの下の中身の表と注記が出る", tl.get("table") == [["日付", "出来事"], ["2026/11/01", "受け付けた"], ["2026/11/02", "送った"]]
        and tl.get("note"), tl)
    dg = p.get("dialog") or {}
    row("ダイアログ S-004 にも中身の表が出る", dg.get("table") == [["確かめること"], ["数量"]], dg)
    rd = p.get("renderer") or {}
    row("描き方の差し替えの画面 S-008 にも中身の表が出る", rd.get("table") == [["機器", "場所"], ["A", "1F"]], rd)
    fm = p.get("form") or {}
    row("入力の項目 I-020 の初めの値が見本の値（田中）になる", fm.get("values", {}).get("I-020") == "田中", fm)
    av = a.get("listI010") or {}
    at = a.get("timeline") or {}
    row("?view=app で開くと、見本の一覧と中身は描かれ、注記は隠れる", a.get("view") and av.get("sample") == "list" and av.get("note") is False
        and at.get("table") and at.get("note") is False, {"list": av, "timeline": at})
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 3 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 3, "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("押した行を覚えない", "        if (moved(hash, before)) choose(row);", "        if (false) choose(row);", "見本の行（山田商店）を押すと"),
    ("遷移しなくても行を決める", "        if (moved(hash, before)) choose(row);", "        choose(row);", "遷移の無い一覧（I-061）"),
    ("分岐の欄を開いただけで行を決める", "        else if (chooserBody.firstChild && chooserBody.firstChild !== box) choice = {row: row, box: chooserBody.firstChild};",
     "        else if (chooserBody.firstChild && chooserBody.firstChild !== box) choose(row);", "「閉じる」で閉じた行"),
    ("前から開いていた欄にも行を結ぶ", "        else if (chooserBody.firstChild && chooserBody.firstChild !== box) choice",
     "        else if (chooserBody.firstChild) choice", "条件で分かれる行（I-015 の がっこう）"),
    ("行き先が表に無い選びでも行を決める", "    if (picking && !moved(picking.hash, picking.before)) { if (picking.prev) chosen[picking.row.list] = picking.prev; else delete chosen[picking.row.list]; }\n", "", "行き先が画面の表に無い選び"),
    ("ほかの押下で欄の行を忘れる", "    picking = b && choice", "    if (!b) choice = null;\n    picking = b && choice", "条件で分かれる行（I-015 の がっこう）"),
    ("分岐の欄の選びで行を決めない", "    if (picking) choose(picking.row);\n", "", "条件で分かれる行（I-015 の がっこう）"),
    ("選びの後で行を決める（2 パス目の F1 の前の形）",
     "    if (picking) choose(picking.row);\n  }, true);\n  document.addEventListener(\"click\", function () {  // 浮上の段——選びの処理の後。遷移しなかった（行き先が表に無い）なら仮に決めた行を戻す\n"
     "    if (picking && !moved(picking.hash, picking.before)) { if (picking.prev) chosen[picking.row.list] = picking.prev; else delete chosen[picking.row.list]; }",
     "  }, true);\n  document.addEventListener(\"click\", function () {\n    if (picking && moved(picking.hash, picking.before)) choose(picking.row);",
     "いまの画面と同じ画面への遷移（T-018）"),
    ("例の行の動きを起こさない", "        example.click();  //", "        void 0;  //", "見本の行（山田商店）を押すと"),
    ("一覧を見本で描き直さない", "    if (!sample || !table || table.rows.length < 2) return;\n", "    return;\n", "列のある一覧 I-010"),
    ("同じ名前の列の見出しを使わない", "      var th = byName[c] && usedHeads.indexOf(byName[c]) < 0 ? byName[c] : null;\n", "      var th = null;\n", "列のある一覧 I-010"),
    ("一覧ごとに覚えない（2 パス目の前の形）", "  function choose(row) { chosen[row.list] =", "  function choose(row) { chosen = {}; chosen[row.list] =",
     "詳細に戻ると"),
    ("行の見本が無ければ画面の見本に落とさない", "    var content = (pick && s.byRow[pick.list][pick.name]) || s.base;\n", "    var content = pick ? s.byRow[pick.list][pick.name] : s.base;\n", "その行の見本が無い行（佐藤）"),
    ("中身の注記を出さない", "    box.appendChild(note(content.kind));\n", "", "項目を持たない画面 S-009"),
    ("?view=app で注記を隠さない", '                "html.view-app .sample-note { display: none; }")', '                "")', "?view=app で開くと"),
    ("入力の初めの値を見本にしない", '        if (node.tagName === "INPUT") { if (node.value', '        if (node.tagName === "INPUT") { if (false && node.value', "入力の項目 I-020"),
    ("NFC にそろえない", '    return unicodedata.normalize("NFC", text)\n', "    return text\n", "NFD のファイル名"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-samples-browser-") as tmp:
        world = World(Path(tmp))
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
    with tempfile.TemporaryDirectory(prefix="build-mock-samples-test-") as tmp:
        world = World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "root", "both", "not-utf8", "csv-error", "absent", "empty-dir", "only-skipped", "in-version"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        # B5: 照合に入らない（陽性対照: 版の requirements/ に置くと拾う）
        failures += [f"照合（版の外の見本）: {p}" for p in signoff_problems(world, "docs/" + SAMPLES)]
        failures += [f"照合（根の直下の見本）: {p}" for p in signoff_problems(world, SAMPLES)]
        if not signoff_problems(world, "docs/v2/requirements/samples/"):
            failures.append("陽性対照: 版の requirements/ に置いた見本の違いを照合が拾わない")
        # B6: MkDocs のフック
        work = world.tmp / "hook"
        failures += [f"MkDocs のフック: {p}" for p in hook_problems(world, work)]
        if (world.plugins / "design-system-loaded").exists() or (work / "plugins" / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        # B9: 原本との一致と、崩すと不一致になる陽性対照
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_samples_reference")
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
    print(f"試料 {len(results)} 件・照合 3 件・フック 1 件・変異 {len(MUTATIONS)} 件・原本の変異 {len(REFERENCE_MUTATIONS)} 件")
    if failures:
        print("\n".join(f"NG: {f}" for f in failures))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
