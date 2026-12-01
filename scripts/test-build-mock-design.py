#!/usr/bin/env python3
"""`build-mock.py` がデザインシステムの描画キットで UI モックを描く部分（#1614）の回帰テスト。

    python3 scripts/test-build-mock-design.py              # CI で回す部分（埋め込み・印・注記・止まること・原本との一致・変異）
    python3 scripts/test-build-mock-design.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、描いた要素の印と計算した色を見る）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`）。デザインシステムは**一時の git リポジトリのガイド**に、
**本物の design-system の `build-outputs.py`** で索引・トークン・描画キットを作り、コミットしてタグ `release-v1` を付けて置く（ネットワークに出ない）。
案件は `test-build-mock.py` の正本の試料に、`settings.csv` の `デザインシステム` の行と `screen-items.csv` の最後の列 `部品` を足したもので、
案件の根の `CLAUDE.md` の `外部の profile の clone:` の行でガイドの clone を指す（`SPEC_PROFILE_CLONE` は外す）。

**CI で回す部分**（引数なし）が見るもの:

1. **#1614 の受入基準のうち、文字列で決まるもの**——描画キットの `kit.css`・`kit.js` をタグの時点のバイトのまま（閉じる並びだけ崩して）埋め込む・
   埋め込んだ表の項目に `部品` が載り、種類 → 部品の引き当て（`項目の種類` を挙げる最初の部品）が載る・外を指す読み込みが無い・同じ入力から同じバイト・
   何で作ったかの印（見える文字と `<meta>`）にリポジトリ・名前・タグ・タグのコミット・見出しの注記に出どころ・標準出力の `見た目の出どころ:` の行・
   **描画キットを変える（トークンの値を変えたガイド）と出力が変わる**（陽性対照）。
2. **読めないときは書かずに 4**——clone が無い・タグが無い・層 `参照` が無い・行 `kit-js` が無い・リンクがリポジトリの外・キットのファイルがその時点に無い・
   UTF-8 でない・設定の行の形が違う。前に書いた出力のファイルも変えない。
3. **名指さない案件**——描画キット・描き方の JS・印が入らず、注記は今の文のまま（前と同じバイトは差分テストが見る——計画ファイル `docs/plans/issue-1614.md`）。
4. **読むだけ・読み込みの向き**——実行の前後でガイドの clone・案件の正本（`build/` の外）・プラグインが変わらない。隣に、読み込まれたら印を書く偽の design-system を置き、印が出ない。
5. **本体の定数が原本と一致する**——`references/mock.md`・`references/design-system.md`・spec-loop の `references/spec-scope.md`・`qa-to-pptx.py`・
   design-system の `build-outputs.py`（`REF_KIT_CSS`・`REF_KIT_JS`・`GLOBAL`）。崩すと不一致になる陽性対照つき。
6. **埋め込みのプロパティテスト**（`test_embed_property_A3`。標準ライブラリの `random`。seed を出力に出す）——任意の文字列を `<style>`・`<script>` に置く形にしても
   閉じる並び（`</style`・`</script`・`<!--`）が残らず、字句として同じ意味に戻せる。性質を破る変異で落ちる陽性対照つき。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome（`SCREEN_SPEC_CHROME`、無ければ macOS の既定の場所か `PATH`）と `node` で、
ネットワークを切ってモックを `file://` で開き、`部品` のある項目（名前・ID・ボタン・入力・一覧の列・差し替えの `ctx.button`）に描画キットの印と計算した色が出ること、
部品の無い項目に種類の部品の色が出ること（部品の無い種類は汎用のまま）、表に無い部品で描画キットの誤りの要素が見えること、遷移と入力のふるまいが変わらないこと、
キットを変えたモックで色が変わることを見る。部品のある一覧の列の見出しが表のセルのまま（計算した `display` と、見出しごとの x 座標・幅が同じ列の td と同じ）、
表に無い部品の一覧の列の誤りの要素が見出しのセルの中に入って見出しの行の子が th だけのまま、部品のある一覧の包みが `display: block` のこと、
描き方の差し替え（S-007）が作る td でも同じこと（部品のある td・部品のある一覧の `data-list` を持つ td が表のセルのまま・表に無い部品の td の誤りの要素がセルの中）も見る（#1766）。本体を壊したモックで NG になる陽性対照も回す。道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。

**変異テストを含む**（CI で回す部分）。本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなることを確かめる。壊す箇所が本体にちょうど 1 回現れることを先に確かめる。
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
DESIGN = REAL_REPO / "plugins" / "design-system"
TARGET = "build-mock.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_design")
TD = load(REAL_REPO / "scripts" / "test-check-design-system.py", "test_check_design_system_for_mock")

GUIDE_REPO = "org/guide"
DS_NAME = "acme-ds"
TAG = "release-v1"
CANON = "design-system"
SETTINGS_PATH = "docs/v1/requirements/screens/settings.csv"
SETTINGS = f"項目,値\n画面IDの接頭辞,S-\nprofile,未設定\nデザインシステム,{GUIDE_REPO} {DS_NAME} {TAG}\n"
BLUE, RED = "#0055ff", "#ff0000"

# 項目 → 部品（名前でも ID でも。表に無い部品も 1 つ）。空の項目は種類の部品の見た目か汎用
PARTS = {"I-013": "Button", "I-020": " CMP-002 ", "I-011": "TextField", "I-060": "Nope", "I-080": "Button",
         "I-031": "未定（Q-R-005）",
         "I-012": "Nope", "I-015": "TextField"}  # 表に無い部品の一覧の列（見出しの th）・部品のある一覧の包み（#1766）  # 前後に空白のある値・未決定の印のあるセル（部品の無い項目として描く——検査の cells と同じ読み方。#1614 の 1 パス目 CR-2）
EMBEDDED_PARTS = {"I-013": "Button", "I-020": "CMP-002", "I-011": "TextField", "I-060": "Nope", "I-080": "Button", "I-031": "",
                  "I-012": "Nope", "I-015": "TextField"}
# デザインシステムの部品: Button（ボタン）・TextField（入力、表示、一覧の列）。一覧を描く部品は無い（I-010 は汎用のまま）
TEXTFIELD = "CMP-002,TextField,入力欄,入力、表示、一覧の列,値を入れる,入力,—,Q-001"
TEXTFIELD_SPEC = "CS-004,CMP-002,default,通常,color.gray.900,color.white,color.blue.600,,文字を入れる,textbox,Q-001"
# 同じ種類（ボタン）を挙げる 2 つ目の部品——部品の無いボタンは、層の順で最初の部品（Button）の見た目で描く
ICON = "CMP-003,IconButton,アイコンのボタン,ボタン,小さい操作,道具の並び,—,Q-001"
ICON_SPEC = "CS-005,CMP-003,icon,通常,color.gray.900,color.white,,,Enter で押す,button,Q-001"
# 描画キットの CSS・JS の注釈に、HTML を閉じる並びを置く（埋め込みで崩すこと——崩さなければ埋め込んだ CSS・JS が途中で閉じる）
CSS_CLOSER = "/* </style><script>window.closedByKit = 1;</script> */\n"
JS_CLOSER = "/* </script><!-- --> */\n"
# 字句の列挙をすり抜けて外を読む描画キット（実行のときに URL を組み立てる）——CSP が止める（#1614 の 2 パス目 V2-1）
SNEAKY_JS = ('(function () { var l = document.createElement("link"); l.rel = "stylesheet";'
             ' l.setAttribute("href", "ht" + "tps:/" + "/example.invalid/x.css"); document.head.appendChild(l); })();\n')
CSP = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
BY_KIND = {"ボタン": "Button", "入力": "TextField", "表示": "TextField", "一覧の列": "TextField"}


def guide_files(blue: str = BLUE) -> dict[str, str]:
    tokens = TD.tokens(replace={"color.blue.600": f"color.blue.600,基本,color,{blue},主の青,Q-001"})
    return TD.base(TOK=tokens, CMP=TD.csv_of(TD.CMP_HEAD, TD.COMPONENTS + [TEXTFIELD, ICON]), CS=TD.specs(TEXTFIELD_SPEC, ICON_SPEC))


def closers(repo: Path) -> None:
    """タグの前に、描画キットの注釈に閉じる並びを足す（生成器の鮮度は見ない——案件はタグの時点のファイルを読むだけ）。"""
    for name, extra in (("kit.css", CSS_CLOSER), ("kit.js", JS_CLOSER)):
        path = repo / "kit" / name
        path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE", "DESIGN_SYSTEM_SPEC_LOOP", "PYTHONDONTWRITEBYTECODE")
    env = {k: v for k, v in os.environ.items() if k not in drop and not k.startswith("GIT_")}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


def git(repo: Path, env: dict, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                           "-c", "tag.gpgsign=false", *args], capture_output=True, text=True, env=env, timeout=60)
    if proc.returncode != 0:
        raise RuntimeError(f"git {args}: {proc.stderr[-300:]}")
    return proc.stdout.strip()


def make_guide(root: Path, tools: Path, env: dict, files: dict[str, str], after=None) -> Path:
    """本物の build-outputs.py でガイドの生成物を作り、コミットしてタグを付ける。`after(repo)` で、タグの前に生成物を崩せる。"""
    repo = root / "guide"
    canon = repo / CANON
    canon.mkdir(parents=True)
    (repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
    for rel, text in files.items():
        target = canon / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    built = subprocess.run([sys.executable, "-I", str(tools / "design-system" / "scripts" / "build-outputs.py"), str(canon)],
                           capture_output=True, text=True, env=env, timeout=180)
    if built.returncode != 0:
        raise RuntimeError(f"本物の生成器が作れない: {built.returncode} {(built.stdout + built.stderr)[-600:]}")
    if after:
        after(repo)
    git(repo, env, "init", "-q")
    git(repo, env, "add", "-A")
    git(repo, env, "commit", "-q", "-m", "v1")
    git(repo, env, "tag", TAG)
    return repo


def with_parts(text: str) -> str:
    """項目の表の最後に 部品 の列を足す（PARTS の値。無い項目は空）。"""
    out = []
    for i, line in enumerate(text.split("\n")):
        if not line:
            out.append(line)
            continue
        out.append(line + "," + ("部品" if i == 0 else PARTS.get(line.split(",", 1)[0], "")))
    return "\n".join(out)


# 描き方の差し替え（S-007）が作る表（#1766 の 1 パス目 CR-1）——data-item を持つ td に部品（I-011 = TextField）と表に無い部品（I-012 = Nope）。
# 3 つ目のセルには部品のある一覧（I-015 = TextField）の data-list を付ける（#1766 の 2 パス目 CR-1）。
# 汎用の描き方の一覧の本体の td は data-item を持たないので、td に部品を移すのはこの経路だけ。
# S-008 の描き方は test-build-mock.py の make_repo がコミットの後に書き直すので、ほかの画面（S-006 のタブ S-007）に置く
TD_TABLE = """var table = document.createElement("table");
table.className = "custom-cells";
var top = table.insertRow();
["I-011", "I-012", ""].forEach(function (n) { var c = top.insertCell(); if (n) c.setAttribute("data-item", n); c.textContent = n || "後ろの列"; });
top.cells[2].setAttribute("data-list", "I-015");  // 部品のある一覧の番号を持つセル——包みの規則（block）が当たらず表のセルのまま（#1766 の 2 パス目 CR-1）
var below = table.insertRow();
["一", "二", "三"].forEach(function (t) { below.insertCell().textContent = t; });
ctx.root.appendChild(table);
"""


def project_files(settings: str | None = SETTINGS) -> dict[str, str]:
    files = TB.base_files()
    files["screen-spec/renderers/S-007.js"] = TD_TABLE
    data = "docs/{v}/" + TB.DATA + "screen-items.csv"
    if settings is not None:
        files[SETTINGS_PATH] = settings
        files[data.format(v="v1")] = with_parts(TB.V1_ITEMS)
        files[data.format(v="v2")] = with_parts(TB.V2_ITEMS)
    return files


def stage(tmp: Path) -> tuple[Path, Path]:
    """(build-mock を走らせる screen-spec の根, ガイドを作る道具の根)。走らせる側の design-system は、読み込まれたら印を書く偽物。"""
    run = tmp / "run" / "plugins"
    shutil.copytree(SCREEN_SPEC, run / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
    TB.copy_spec_loop(run / "spec-loop")
    trap = run / "design-system" / "scripts"
    trap.mkdir(parents=True)
    for name in ("check-design-system.py", "build-outputs.py", "build-site.py", "domain-rules.py", "design-sources.py"):
        (trap / name).write_text("from pathlib import Path\n(Path(__file__).resolve().parents[2] / 'design-system-loaded').write_text('x')\n",
                                 encoding="utf-8")
    tools = tmp / "tools" / "plugins"
    shutil.copytree(DESIGN, tools / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
    TB.copy_spec_loop(tools / "spec-loop")
    return run / "screen-spec", tools


def snapshot(root: Path, skip: str | None = None) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and not (skip and p.relative_to(root).as_posix().startswith(skip))}


class World:
    def __init__(self, tmp: Path, screen_spec: Path, tools: Path) -> None:
        self.tmp = tmp
        self.screen_spec = screen_spec
        self.tools = tools
        self.env = clean_env(tmp / "home")
        (tmp / "home").mkdir(exist_ok=True)
        self.guides: dict[str, Path] = {}

    def guide(self, key: str, files: dict[str, str] | None = None, after=None) -> Path:
        if key not in self.guides:
            self.guides[key] = make_guide(self.tmp / "guides" / key, self.tools, self.env, files or guide_files(), after or closers)
        return self.guides[key]

    def project(self, name: str, files: dict[str, str], guide: Path | None) -> Path:
        self.count = getattr(self, "count", 0) + 1
        case = self.tmp / "cases" / f"{self.count:03d}-{name}"
        case.mkdir(parents=True)
        if guide is not None:
            files = dict(files, **{"CLAUDE.md": f"# 案件\n\n外部の profile の clone: {GUIDE_REPO} {guide}\n"})
        return TB.make_repo(case, files, "git")

    def run(self, repo: Path, *args: str, script: Path | None = None) -> dict:
        script = script or self.screen_spec / "scripts" / TARGET
        plugins = script.parents[2]
        guides = [snapshot(g) for g in self.guides.values()]
        before = (snapshot(plugins), snapshot(repo, skip="build/"), guides)
        proc = subprocess.run([sys.executable, "-I", str(script), str(repo / "docs"), *args], capture_output=True, text=True,
                              cwd=self.tmp, env=self.env, timeout=180)
        after = (snapshot(plugins), snapshot(repo, skip="build/"), [snapshot(g) for g in self.guides.values()])
        out = repo / "build" / "mock" / "v2" / "index.html"
        return {"code": proc.returncode, "stdout": proc.stdout, "out": proc.stdout + proc.stderr,
                "page": out.read_text(encoding="utf-8") if out.is_file() else None, "touched": before != after,
                "loaded": (plugins / "design-system-loaded").exists(), "built": sorted(snapshot(repo / "build")) if (repo / "build").is_dir() else []}


def kit_of(guide: Path) -> tuple[str, str]:
    return ((guide / "kit" / "kit.css").read_text(encoding="utf-8"), (guide / "kit" / "kit.js").read_text(encoding="utf-8"))


def style_block(page: str) -> str | None:
    found = re.search(r'<style id="design-system-kit">(.*?)</style>', page, re.S)
    return found.group(1) if found else None


def meta(page: str) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in re.finditer(r'<meta name="screen-spec-([a-z-]+)" content="([^"]*)">', page)}


EXTERNAL = re.compile(r"<script[^>]*\bsrc=|<link\b|<img\b|url\(|@import|https?://", re.I)


# ---- 試料と期待

def good_problems(world: World, result: dict, guide: Path, module) -> list[str]:
    problems = []
    page = result["page"]
    if result["code"] != 0 or page is None:
        return [f"終了コード {result['code']}: {result['out'][-400:]}"]
    css, js = kit_of(guide)
    if style_block(page) != module.style_safe(css):
        problems.append("描画キットの CSS がタグの時点のバイトのまま埋め込まれていない")
    if f"<script>\n{module.script_safe(js)}\n</script>" not in page:
        problems.append("描画キットの JS がタグの時点のバイトのまま、別の <script> に埋め込まれていない")
    if f'</style>\n<style id="design-system-cells">{module.DESIGN_STYLE}</style>\n</head>' not in page:
        problems.append("表のセルと一覧の包みの CSS（#1766）が描画キットの CSS の直後に無い（キットの .ds-part の inline-block で一覧の見出しがずれる）")
    if page.find('<style id="design-system-kit">') < page.find("<style>"):
        problems.append("描画キットの CSS が汎用の CSS より前にある（トークンの名前がモックの変数と重なると、部品の見た目が変わる）")
    if not (page.find(module.DESIGN_APP) < page.find(module.APP) and module.DESIGN_APP in page):
        problems.append("デザインシステムで描く JS が汎用の描き方の JS より前に無い")
    data = TB.embedded(page)
    items = {it["番号"]: it for it in data.get("items", [])}
    for number, part in EMBEDDED_PARTS.items():
        if items.get(number, {}).get("部品") != part:
            problems.append(f"項目 {number} の 部品 が {items.get(number, {}).get('部品')!r}（期待 {part!r}）")
    if items.get("I-021", {}).get("部品") != "":
        problems.append("部品の無い項目の 部品 が空でない")
    design = data.get("design", {})
    source = f"デザインシステム {GUIDE_REPO}@{TAG}（{DS_NAME}）"
    if design.get("byKind") != BY_KIND:
        problems.append(f"種類 → 部品 が {design.get('byKind')!r}（期待 {BY_KIND!r}）")
    if design.get("source") != source:
        problems.append(f"出どころが {design.get('source')!r}")
    commit = git(guide, world.env, "rev-parse", f"{TAG}^{{commit}}")
    want = f"{GUIDE_REPO} の {DS_NAME}（タグ {TAG}・コミット {commit}）"
    if meta(page).get("design-system") != want:
        problems.append(f"<meta> の印が {meta(page).get('design-system')!r}（期待 {want!r}）")
    if f"<dt>デザインシステム</dt><dd>{want}</dd>" not in page:
        problems.append("見える文字の印にデザインシステムが無い")
    note = module.APPEARANCE_FROM_NOTE.format(source)
    if f"受入基準ではない）。{note}</span>" not in page or module.APPEARANCE_NOTE in page:
        problems.append("見出しの注記が出どころを名指す文になっていない")
    if f"見た目の出どころ: {source}" not in result["stdout"].splitlines():
        problems.append("標準出力に 見た目の出どころ の行が無い")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)!r}")
    if CSS_CLOSER.strip() not in css or JS_CLOSER.strip() not in js:
        problems.append("試料のガイドの描画キットに閉じる並びが無い（試料の誤り）")
    if "</style><script>window.closedByKit" in page or "</script><!-- -->" in page:
        problems.append("描画キットの閉じる並びをそのまま埋め込んだ（HTML が途中で閉じる）")
    if f'<meta http-equiv="Content-Security-Policy" content="{CSP.replace(chr(39), "&#x27;")}">' not in page.split("<style>", 1)[0]:
        problems.append("デザインシステムで描くモックの頭に、外への要求を止める CSP の <meta> が無い")
    if result["touched"]:
        problems.append("ガイドの clone・正本・プラグインのどれかが変わった（書くのは出力の 1 ファイルだけ）")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"build/ に書いたもの: {result['built']}")
    if result["loaded"]:
        problems.append("design-system のスクリプトを読み込んだ")
    return problems


STOPS = [
    # (名前, 準備, 標準エラーに在る文字列)
    ("no-clone", "no-clone", "を読めない"),
    ("no-tag", "no-tag", "タグ release-v9 が無い"),
    ("no-reference-layer", "no-reference-layer", "層 参照"),
    ("no-kit-js-row", "no-kit-js-row", "行 kit-js が無い"),
    ("link-outside", "link-outside", "リポジトリの中のファイルを指していない"),
    ("kit-file-missing", "kit-file-missing", "kit/kit.js を読めない"),
    ("kit-not-utf8", "kit-not-utf8", "UTF-8 でない"),
    ("kit-css-external", "kit-css-external", "外を読む書き方"),   # #1614 の 1 パス目 CR-8・V1-1
    ("kit-js-external", "kit-js-external", "外を読む書き方"),
    # 2 パス目（V2-1）で足した書き方——1 つの試料に 1 つの書き方
    ("kit-css-image-set", "kit-css-image-set", "外を読む書き方"),
    ("kit-css-protocol-relative", "kit-css-protocol-relative", "外を読む書き方"),
    ("kit-js-protocol-relative", "kit-js-protocol-relative", "外を読む書き方"),
    ("kit-js-websocket", "kit-js-websocket", "外を読む書き方"),
    ("settings-shape", "settings-shape", "の行を読めない"),
]


def stop_world(world: World, kind: str) -> tuple[Path, Path | None]:
    files = project_files()
    guide: Path | None = world.guide("good")
    if kind == "no-clone":
        guide = None
    elif kind == "no-tag":
        files[SETTINGS_PATH] = SETTINGS.replace(TAG, "release-v9")
    elif kind == "settings-shape":
        files[SETTINGS_PATH] = SETTINGS.replace(f"{GUIDE_REPO} {DS_NAME} {TAG}", f"{GUIDE_REPO} {DS_NAME}")
    else:
        def broken(repo: Path) -> None:
            profile = repo / "spec-profile" / DS_NAME / "profile.csv"
            refs = repo / "spec-profile" / DS_NAME / "references.csv"
            if kind == "no-reference-layer":
                profile.write_text("".join(l for l in profile.read_text(encoding="utf-8").splitlines(True) if not l.startswith("参照,")), encoding="utf-8")
            elif kind == "no-kit-js-row":
                refs.write_text("".join(l for l in refs.read_text(encoding="utf-8").splitlines(True) if not l.startswith("kit-js,")), encoding="utf-8")
            elif kind == "link-outside":
                refs.write_text(refs.read_text(encoding="utf-8").replace(",kit/kit.js", ",../kit/kit.js"), encoding="utf-8")
            elif kind == "kit-file-missing":
                (repo / "kit" / "kit.js").unlink()
            elif kind == "kit-not-utf8":
                (repo / "kit" / "kit.css").write_bytes(b"/* \xff\xfe */\n")
            elif kind == "kit-css-external":
                path = repo / "kit" / "kit.css"
                path.write_text("@import url(https://example.invalid/x.css);\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
            elif kind in ("kit-css-image-set", "kit-css-protocol-relative"):
                path = repo / "kit" / "kit.css"
                extra = ('.x { background-image: image-set("a.png" 1x); }\n' if kind == "kit-css-image-set"
                         else '.x { background: "//example.invalid/a.png"; }\n')
                path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")
            elif kind in ("kit-js-protocol-relative", "kit-js-websocket"):
                path = repo / "kit" / "kit.js"
                extra = 'var u = "//example.invalid/x";\n' if kind == "kit-js-protocol-relative" else "var w = WebSocket;\n"
                path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")
            elif kind == "kit-js-external":
                path = repo / "kit" / "kit.js"
                path.write_text(path.read_text(encoding="utf-8") + "fetch(\"https://example.invalid/x\");\n", encoding="utf-8")
        guide = world.guide(kind, after=broken)
    return world.project(kind, files, guide), guide


def test_cases(world: World, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    """試料の名前 → 問題（空なら期待どおり）。"""
    module = load(script or world.screen_spec / "scripts" / TARGET, f"bm_{abs(hash(str(script)))}")
    out: dict[str, list[str]] = {}
    want = (lambda n: only is None or n in only)
    if want("good") or want("same-bytes") or want("kit-changed"):
        repo = world.project(f"good-{len(os.listdir(world.tmp / 'cases')) if (world.tmp / 'cases').is_dir() else 0}", project_files(), world.guide("good"))
        first = world.run(repo, script=script)
        out["good"] = good_problems(world, first, world.guide("good"), module)
        if want("same-bytes"):
            second = world.run(repo, script=script)
            out["same-bytes"] = [] if first["page"] is not None and first["page"] == second["page"] else ["2 回作ると違うバイト"]
        if want("kit-changed"):
            other = world.project(f"red-{len(os.listdir(world.tmp / 'cases'))}", project_files(), world.guide("red", guide_files(RED)))
            changed = world.run(other, script=script)
            problems = []
            if changed["code"] != 0 or changed["page"] is None:
                problems.append(f"終了コード {changed['code']}")
            elif changed["page"] == first["page"]:
                problems.append("描画キット（トークンの値）を変えても出力が変わらない")
            elif RED not in (style_block(changed["page"]) or "") or RED in (style_block(first["page"] or "") or ""):
                problems.append("変えたトークンの値が埋め込んだ CSS に出ない")
            out["kit-changed"] = problems
    if want("not-named"):
        repo = world.project(f"plain-{len(os.listdir(world.tmp / 'cases'))}", project_files(settings=None), None)
        got = world.run(repo, script=script)
        page = got["page"] or ""
        problems = [] if got["code"] == 0 else [f"終了コード {got['code']}"]
        for word in ('id="design-system-kit"', 'id="design-system-cells"', "DesignSystemKit", "screen-spec-design-system", "見た目の出どころ", '"design"', "data-ds-",
                     "Content-Security-Policy"):
            if word in page or word in got["stdout"]:
                problems.append(f"名指さない案件に {word} が出る")
        if module.APPEARANCE_NOTE not in page:
            problems.append("名指さない案件の注記が今の文でない")
        out["not-named"] = problems
    for name, kind, expect in STOPS:
        if not want(name):
            continue
        repo, _ = stop_world(world, kind)
        sentinel = repo / "build" / "mock" / "v2" / "index.html"
        sentinel.parent.mkdir(parents=True)
        sentinel.write_text("前の出力\n", encoding="utf-8")
        got = world.run(repo, script=script)
        problems = []
        if got["code"] != 4:
            problems.append(f"終了コード {got['code']}（期待 4）: {got['out'][-300:]}")
        if expect not in got["out"]:
            problems.append(f"出力に {expect!r} が無い: {got['out'][-300:]}")
        if sentinel.read_text(encoding="utf-8") != "前の出力\n":
            problems.append("止めたのに出力のファイルを書き換えた")
        out[name] = problems
    return out


# ---- 原本との一致

def section(markdown: str, heading: str) -> str:
    return TB.section(markdown, heading)


def reference_mismatches(module, mock_md: str, design_md: str, scope_md: str, pptx_note: str, outputs_mod) -> list[str]:
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ 原本 {theirs!r}")

    kit = TB.table_cells(section(design_md, "## 描画キット"))
    same("層", f"`{module.KIT_LAYER}`", kit.get("層"))
    same("行", f"`{module.KIT_CSS_ROW}`・`{module.KIT_JS_ROW}`", kit.get("行"))
    same("大域の名前", f"`{module.KIT_GLOBAL}`", kit.get("大域の名前"))
    same("種類の列", f"`{module.KINDS_COLUMN}`", kit.get("部品の無い項目の見た目"))
    rng = re.findall(r"^\| `([0-9]+)` \| `([0-9]+)` \|", section(design_md, "## 描画キット"), flags=re.M)
    same("層 参照 の形式の版", [module.KIT_RANGE], rng)
    output = TB.table_cells(section(mock_md, "## 出力"))
    same("見出しの注記（デザインシステム）", f"`{module.APPEARANCE_FROM_NOTE.format('<出どころ>')}`", output.get("見出しの注記（デザインシステムで描いたとき）"))
    same("出どころ", f"`{module.DESIGN_SOURCE.format(repo='<持ち主>/<リポジトリ>', tag='<タグ>', name='<名前>')}`", output.get("見た目の出どころ"))
    same("spec-scope.md の注記", True, f"「{module.APPEARANCE_FROM_NOTE.format('<出どころ>')}」" in scope_md)
    same("qa-to-pptx.py の注記", module.APPEARANCE_FROM_NOTE, pptx_note)
    same("作る側の行の ID", (module.KIT_CSS_ROW, module.KIT_JS_ROW), (outputs_mod.REF_KIT_CSS, outputs_mod.REF_KIT_JS))
    same("作る側の大域の名前", module.KIT_GLOBAL, outputs_mod.GLOBAL)
    same("作る側の層の名前", module.KIT_LAYER, outputs_mod.REFERENCE_LAYER)
    same("表のセルと一覧の包みの CSS（#1766）", True, all(f"`{rule}`" in mock_md for rule in module.DESIGN_STYLE.split("\n")))
    return problems


def references() -> tuple[str, str, str, str]:
    return ((SCREEN_SPEC / "references" / "mock.md").read_text(encoding="utf-8"),
            (SCREEN_SPEC / "references" / "design-system.md").read_text(encoding="utf-8"),
            (SPEC_LOOP / "references" / "spec-scope.md").read_text(encoding="utf-8"),
            load(SPEC_LOOP / "scripts" / "qa-to-pptx.py", "qa_to_pptx_for_mock").APPEARANCE_FROM_NOTE)


REFERENCE_MUTATIONS = [
    ("design-system.md", "| 層 | `参照` |", "| 層 | `索引` |"),
    ("design-system.md", "| 行 | `kit-css`・`kit-js` |", "| 行 | `kit-css` |"),
    ("design-system.md", "| 大域の名前 | `DesignSystemKit` |", "| 大域の名前 | `Kit` |"),
    ("mock.md", "| 見出しの注記（デザインシステムで描いたとき） | `見た目は<出どころ>のもの", "| 見出しの注記（デザインシステムで描いたとき） | `見た目は<出どころ>の"),
    ("spec-scope.md", "「見た目は<出どころ>のもの（見た目の指摘はそちらへ）。確かめるのは項目・操作・遷移」", "「見た目は<出どころ>のもの」"),
    ("mock.md", "`#stage [data-list].ds-part:not(th):not(td) { display: block; }`", "`#stage [data-list].ds-part:not(th):not(td) { display: inline; }`"),
]


# ---- 埋め込みのプロパティテスト（A3）

CLOSERS = re.compile(r"</style|</script|<!--", re.I)


def test_embed_property_A3(module, seed: int | None = None, count: int = 1000) -> tuple[list[str], int]:
    """任意の文字列 x について、置く形にした x が閉じる並びを含まず、字句として同じ意味に戻せる（CSS・JS の `\\` に続く 16 進でない字はその字）。"""
    seed = random.randrange(1 << 30) if seed is None else seed
    rng = random.Random(seed)
    alphabet = list("<>/!-sStTyYlLeEcCrRiIpP \\\"'x") + ["style", "STYLE", "script", "Script", "<!--", "</", "<\\/"]
    samples = ["</style>", "</STYLE ", "</script>", "<!--", "a</ScRiPt>b<!--c</sTyLe>"]
    samples += ["".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 24))) for _ in range(count)]
    problems = []

    def unescape_css(text: str) -> str:
        return re.sub(r"<\\(/style)", r"<\1", text, flags=re.I)

    def unescape_js(text: str) -> str:
        return re.sub(r"<\\(/script|!--)", r"<\1", text, flags=re.I)

    for x in samples:
        css, js = module.style_safe(x), module.script_safe(x)
        if re.search(r"</style", css, re.I):
            problems.append(f"<style> に置く形に </style が残る: {x!r} → {css!r}")
        if re.search(r"</script|<!--", js, re.I):
            problems.append(f"<script> に置く形に閉じる並びが残る: {x!r} → {js!r}")
        if unescape_css(css) != unescape_css(x):
            problems.append(f"<style> に置く形が別の意味になる: {x!r} → {css!r}")
        if unescape_js(js) != unescape_js(x):
            problems.append(f"<script> に置く形が別の意味になる: {x!r} → {js!r}")
        if len(problems) > 3:
            break
    return problems, seed


EMBED_MUTATIONS = [
    ("大文字の </STYLE を崩さない", 'return re.sub(r"</(style)", lambda m: "<\\\\/" + m.group(1), text, flags=re.IGNORECASE)',
     'return re.sub(r"</(style)", lambda m: "<\\\\/" + m.group(1), text)'),
    ("</style を崩さない", 'return re.sub(r"</(style)", lambda m: "<\\\\/" + m.group(1), text, flags=re.IGNORECASE)', "return text"),
    ("崩すときに字を落とす", 'return re.sub(r"</(style)", lambda m: "<\\\\/" + m.group(1), text, flags=re.IGNORECASE)',
     'return re.sub(r"</(style)", lambda m: "<\\\\/", text, flags=re.IGNORECASE)'),
]


# ---- 変異（CI の部分）。壊す箇所・壊した形・捕まえる試料

MUTATIONS = [
    ("描画キットを読まない", "    kit = read_kit(checker, whole)\n", "    kit = None\n", "good"),
    ("読めなくても汎用で描く", "    except screens_check.Stop:\n        raise\n", "    except screens_check.Stop:\n        return None\n", "no-kit-js-row"),
    ("リンクの外を見ない", '    if norm in (".", "..") or norm.startswith("../"):\n        return None\n', "", "link-outside"),
    ("UTF-8 でなくても読む", '                texts[rid] = raw.decode("utf-8")\n', '                texts[rid] = raw.decode("utf-8", "replace")\n', "kit-not-utf8"),
    ("CSS を閉じる並びを崩さない", "{style_safe(kit.css)}", "{kit.css}", "good"),
    ("CSS を汎用の CSS より前に置く", "<style>{STYLE}</style>{kit_style}", "{kit_style}<style>{STYLE}</style>", "good"),
    ("表のセルと一覧の包みの CSS を置かない（#1766）", "        kit_style += f'\\n<style id=\"design-system-cells\">{DESIGN_STYLE}</style>'\n", "        pass\n", "good"),
    ("部品の列を埋め込まない", '    added = {"items": [screens_check.COMPONENT_COLUMN]} if kit else None\n', "    added = None\n", "good"),
    ("種類の最初の部品でなく最後の部品", "            if kind and kind not in by_kind:\n", "            if kind:\n", "good"),
    ("印にデザインシステムを書かない", '        provenance["デザインシステム"] = kit.provenance\n', '        provenance["デザインシステム"] = ""\n', "good"),
    ("注記を変えない", "    note = APPEARANCE_FROM_NOTE.format(kit.source) if kit else APPEARANCE_NOTE\n", "    note = APPEARANCE_NOTE\n", "good"),
    ("出どころを標準出力に出さない", '        print(f"見た目の出どころ: {info[\'見た目の出どころ\']}")\n', "        pass\n", "good"),
    ("名指さなくても描画キットの口を置く", "    kit_style = f'\\n<style id=\"design-system-kit\">{style_safe(kit.css)}</style>' if kit else \"\"\n",
     "    kit_style = f'\\n<style id=\"design-system-kit\">{style_safe(kit.css)}</style>' if kit else '<style id=\"design-system-kit\"></style>'\n", "not-named"),
    ("キットの CSS の外を読む書き方を見ない", 'KIT_EXTERNAL = {KIT_CSS_ROW: re.compile(r"url\\(|@import|image-set\\(|[\\"\']//", re.I),', 'KIT_EXTERNAL = {KIT_CSS_ROW: re.compile(r"(?!x)x", re.I),', "kit-css-external"),
    ("キットの JS の外を読む書き方を見ない", "            if found:  # 埋め込むとモックが外を読む", "            if found and False:  # 埋め込むとモックが外を読む", "kit-js-external"),
    ("未決定の印の部品も部品として描く", '"" if checker.find_markers(screens_check.mask_undecided(value)) else value', "value", "good"),
    ("部品の前後の空白を残す", '            value = (item.get(screens_check.COMPONENT_COLUMN) or "").strip()\n',
     '            value = item.get(screens_check.COMPONENT_COLUMN) or ""\n', "good"),
    ("CSP を置かない", "    csp = f'\\n<meta http-equiv=\"Content-Security-Policy\" content=\"{html.escape(KIT_CSP, quote=True)}\">' if kit else \"\"\n",
     '    csp = ""\n', "good"),
    ("image-set を見ない", 'KIT_EXTERNAL = {KIT_CSS_ROW: re.compile(r"url\\(|@import|image-set\\(|', 'KIT_EXTERNAL = {KIT_CSS_ROW: re.compile(r"url\\(|@import|', "kit-css-image-set"),
    ("JS の WebSocket を見ない", "|Worker\\(|WebSocket|EventSource|sendBeacon", "|Worker\\(|EventSource|sendBeacon", "kit-js-websocket"),
    ("設定の形が違っても名指さないと読む", "    if not isinstance(setting, tuple):\n        raise", "    if not isinstance(setting, tuple):\n        return None\n        raise", "settings-shape"),
]


def mutation_results(world: World) -> list[tuple[str, bool, str]]:
    source = (SCREEN_SPEC / "scripts" / TARGET).read_text(encoding="utf-8")
    results = []
    for index, (name, before, after, killer) in enumerate(MUTATIONS):
        if source.count(before) != 1:
            results.append((name, False, f"壊す箇所が本体に {source.count(before)} 回現れる"))
            continue
        root = world.tmp / "mutants" / str(index)
        shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(world.screen_spec.parent / "spec-loop", root / "spec-loop")
        script = root / "screen-spec" / "scripts" / TARGET
        script.write_text(source.replace(before, after), encoding="utf-8")
        got = test_cases(world, script=script, only=[killer]).get(killer, ["試料が回らなかった"])
        results.append((name, bool(got), got[0] if got else "素通りした"))
    return results


# ---- 手元で回す部分（ヘッドレスの Chrome）

PROBE = r"""
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [chrome, planPath, outPath] = process.argv.slice(2);
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const profile = mkdtempSync(join(tmpdir(), 'mock-design-'));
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
const urls = new Map();
const blocked = {};  // URL → 止めた理由（Chrome の blockedReason。CSP で止めたものは 'csp'）
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); return; }
  if (msg.method === 'Network.requestWillBeSent') { requests.push(msg.params.request.url); urls.set(msg.params.requestId, msg.params.request.url); }
  if (msg.method === 'Network.loadingFailed' && urls.has(msg.params.requestId)) blocked[urls.get(msg.params.requestId)] = msg.params.blockedReason || msg.params.errorText;
  if (msg.method === 'Runtime.exceptionThrown') errors.push(JSON.stringify(msg.params.exceptionDetails).slice(0, 2000));
};
const send = (method, params = {}) => new Promise((resolve) => { const id = ++seq; pending.set(id, resolve); ws.send(JSON.stringify({ id, method, params })); });
await send('Network.enable');
await send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
await send('Runtime.enable');
await send('Page.enable');
const results = {};
for (const mock of plan.mocks) {
  await send('Page.navigate', { url: pathToFileURL(mock.path).href });
  await sleep(800);
  const r = await send('Runtime.evaluate', { expression: `(${plan.probe})(${JSON.stringify(mock.steps)})`, awaitPromise: true, returnByValue: true });
  results[mock.name] = r.result && r.result.result ? r.result.result.value : { error: JSON.stringify(r).slice(0, 300) };
}
await sleep(300);
finish({ results, requests, errors, blocked }, 0);
"""

# ページの中で走らせる。steps: [{screen, item}] ごとに、その項目の要素の印と計算した色と、ふるまいを返す
PAGE_PROBE = r"""async function (steps) {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const out = { items: {}, errors: [], design: null };
  out.designError = document.querySelector('[data-role=design-error]') ? document.querySelector('[data-role=design-error]').textContent : null;
  for (const s of steps) {
    location.hash = '#'; await wait();
    location.hash = '#screen=' + encodeURIComponent(s.screen); await wait(); await wait();
    const stage = document.getElementById('stage');
    const node = stage.querySelector(`[data-list="${s.item}"]`) || stage.querySelector(`[data-item="${s.item}"]`);
    if (!node) { out.items[s.key || s.item] = { found: false }; continue; }
    const cs = getComputedStyle(node);
    const info = { found: true, tag: node.tagName, drawn: node.getAttribute('data-ds-drawn'), component: node.getAttribute('data-ds-component'),
      tokensOf: node.getAttribute('data-ds-tokens-of'), part: node.classList.contains('ds-part'), color: cs.color, background: cs.backgroundColor,
      border: cs.borderTopColor, inline: node.getAttribute('style') || '' };
    info.errorPart = node.previousElementSibling && node.previousElementSibling.classList.contains('ds-error') ? node.previousElementSibling.textContent : null;
    info.display = cs.display;
    info.errorChild = node.firstElementChild && node.firstElementChild.classList.contains('ds-error') ? node.firstElementChild.textContent : null;
    if (node.tagName === 'TH' || node.tagName === 'TD') {  // 表のセル: その行の子と、セルごとの x 座標・幅と次の行の同じ列のセルの x 座標・幅（#1766）
      const row = node.parentElement, table = node.closest('table');
      const other = table.rows[row.rowIndex + 1];
      const box = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left * 10) / 10, Math.round(r.width * 10) / 10]; };
      info.headTags = Array.from(row.children).map((e) => e.tagName);
      info.heads = Array.from(row.children).map((e) => [e.getAttribute('data-item'), getComputedStyle(e).display].concat(box(e)));
      info.cells = other ? Array.from(other.children).map(box) : [];
    }
    if (s.click) {
      const app = document.getElementById('app');
      node.click(); await wait(); await wait();
      info.after = app.getAttribute('data-current');
      info.message = document.getElementById('message').textContent;
    }
    if (s.type) {
      node.value = s.type; node.dispatchEvent(new Event('input')); await wait();
      info.value = node.value;
    }
    out.items[s.key || s.item] = info;
  }
  return out;
}"""

STEPS = [
    {"screen": "S-001", "item": "I-013", "click": True},   # 部品の名前（Button）のボタン。押すと遷移 T-001（→ S-002）
    {"screen": "S-002", "item": "I-020", "type": "入れた"},  # 部品の ID（CMP-002 = TextField）の入力
    {"screen": "S-002", "item": "I-021"},                  # 部品の無いボタン——種類の部品（Button）の見た目
    {"screen": "S-003", "item": "I-030"},                  # 部品の無い表示——種類の部品（TextField）の見た目
    {"screen": "S-001", "item": "I-010"},                  # 部品の無い一覧——一覧を描く部品が無いので汎用
    {"screen": "S-001", "item": "I-011"},                  # 部品のある一覧の列（見出し）
    {"screen": "S-006", "item": "I-060"},                  # 表に無い部品——描画キットの誤りの要素
    {"screen": "S-008", "item": "I-080", "click": True},   # 描き方の差し替えの ctx.button の要素（部品 Button）。押すと遷移 T-009（→ S-001）
    {"screen": "S-003", "item": "I-031"},                  # 部品のセルが未決定の印——部品の無いボタンとして種類の部品（Button）の見た目
    {"screen": "S-001", "item": "I-012"},                  # 表に無い部品の一覧の列（見出しの th）——誤りの要素はセルの中（#1766）
    {"screen": "S-001", "item": "I-015"},                  # 部品のある一覧の包み（data-list）——display: block（#1766）
    {"screen": "S-007", "item": "I-011", "key": "td-I-011"},  # 描き方の差し替えが作る部品のある td（#1766 の 1 パス目 CR-1）
    {"screen": "S-007", "item": "I-012", "key": "td-I-012"},  # 描き方の差し替えが作る表に無い部品の td——誤りの要素はセルの中
]


def rgb(hex_color: str) -> str:
    return "rgb({}, {}, {})".format(*(int(hex_color[i:i + 2], 16) for i in (1, 3, 5)))


def browser_rows(world: World, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{len(os.listdir(world.tmp / 'cases')) if (world.tmp / 'cases').is_dir() else 0}"
    mocks = []
    pages = {}
    def sneaky(repo: Path) -> None:
        closers(repo)
        path = repo / "kit" / "kit.js"
        path.write_text(path.read_text(encoding="utf-8") + SNEAKY_JS, encoding="utf-8")
    for name, guide in (("blue", world.guide("good")), ("red", world.guide("red", guide_files(RED))), ("sneaky", world.guide("sneaky", after=sneaky))):
        repo = world.project(f"{tag}-{name}", project_files(), guide)
        got = world.run(repo, script=script)
        if got["code"] != 0:
            return None, f"モックを作れない（{name}）: {got['out'][-300:]}"
        pages[name] = repo / "build" / "mock" / "v2" / "index.html"
        mocks.append({"name": name, "path": str(pages[name]), "steps": STEPS})
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": mocks, "probe": PAGE_PROBE}, ensure_ascii=False), encoding="utf-8")
    probe = world.tmp / f"{tag}-probe.mjs"
    probe.write_text(PROBE, encoding="utf-8")
    result = world.tmp / f"{tag}-result.json"
    proc = subprocess.run([node, str(probe), chrome, str(plan), str(result)], capture_output=True, text=True, timeout=150)
    if proc.returncode != 0 or not result.is_file():
        return None, f"node が失敗した: {proc.returncode} {(proc.stdout + proc.stderr)[-300:]}"
    out = json.loads(result.read_text(encoding="utf-8"))
    if "error" in out:
        return None, out["error"]
    blue, red = out["results"]["blue"], out["results"]["red"]
    rows: list[tuple[str, bool, str]] = []

    def row(what: str, ok: bool, detail: object = "") -> None:
        rows.append((what, bool(ok), json.dumps(detail, ensure_ascii=False)[:300] if not isinstance(detail, str) else detail[:300]))

    items = blue.get("items", {})
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求は、どれも CSP が止めた（ネットワークを切って開いた。実行のときに URL を組み立てて link を足す描画キットのモックで 1 件起き、Chrome の blockedReason が csp）",
        len(outside) == 1 and all(out["blocked"].get(u) == "csp" for u in outside), {u: out["blocked"].get(u) for u in outside})
    row("描画キットを読み込めないという印が出ない", blue.get("designError") is None and red.get("designError") is None, blue.get("designError") or "")
    b = items.get("I-013", {})
    row("部品の名前（Button）のボタン I-013 が描画キットの部品の印と色で描かれ、押すと遷移する（→ S-002）",
        b.get("part") and b.get("component") == "Button" and b.get("background") == rgb(BLUE) and b.get("color") == rgb("#ffffff")
        and b.get("after") == "S-002", b)
    t = items.get("I-020", {})
    row("部品の ID（CMP-002）の入力 I-020 が TextField の印と枠線の色で描かれ、値を入れられる",
        t.get("part") and t.get("component") == "TextField" and t.get("border") == rgb(BLUE) and t.get("color") == rgb("#111111")
        and t.get("value") == "入れた" and t.get("tag") == "INPUT", t)
    s = items.get("I-021", {})
    row("部品の無いボタン I-021 は、形は汎用のまま（ds-part でない）種類の部品 Button の色で描かれる",
        not s.get("part") and s.get("tokensOf") == "Button" and s.get("background") == rgb(BLUE) and s.get("tag") == "BUTTON", s)
    d = items.get("I-030", {})
    row("部品の無い表示 I-030 は、種類の部品 TextField の色で描かれる", not d.get("part") and d.get("tokensOf") == "TextField"
        and d.get("border") == rgb(BLUE) and d.get("background") == rgb("#ffffff"), d)
    g = items.get("I-010", {})
    row("一覧を描く部品の無い一覧 I-010 は汎用のまま（見た目を当てない）", g.get("drawn") == "generic" and not g.get("inline") and not g.get("part"), g)
    c = items.get("I-011", {})
    row("部品のある一覧の列 I-011 の見出しが TextField の印で描かれる", c.get("part") and c.get("component") == "TextField" and c.get("tag") == "TH", c)
    e = items.get("I-060", {})
    row("表に無い部品（Nope）の項目 I-060 の前に、描画キットの誤りの要素が見える", e.get("drawn") == "error" and "Nope" in (e.get("errorPart") or ""), e)
    heads, cells = c.get("heads") or [], c.get("cells") or []
    row("部品のある一覧の列 I-011 の見出しが表のセル（display: table-cell）として並び、見出しごとの x 座標と幅が同じ列の td と同じ（#1766）",
        c.get("display") == "table-cell" and len(heads) == len(cells) == 2
        and all(h[1] == "table-cell" and abs(h[2] - x) < 0.5 and abs(h[3] - w) < 0.5 for h, (x, w) in zip(heads, cells)), {"heads": heads, "cells": cells})
    n = items.get("I-012", {})
    row("表に無い部品（Nope）の一覧の列 I-012 は、誤りの要素が見出しのセルの中の先頭に入り、見出しの行の子がどれも th のまま（#1766）",
        n.get("drawn") == "error" and "Nope" in (n.get("errorChild") or "") and not n.get("errorPart") and n.get("headTags") == ["TH", "TH"], n)
    tc = items.get("td-I-011", {})
    theads, tcells = tc.get("heads") or [], tc.get("cells") or []
    row("描き方の差し替えが作る部品のある td（S-007 の I-011）が表のセル（display: table-cell）のまま、行のセルごとの x 座標と幅が次の行の同じ列と同じ（#1766）",
        tc.get("tag") == "TD" and tc.get("part") and tc.get("display") == "table-cell" and len(theads) == len(tcells) == 3
        and all(h[1] == "table-cell" and abs(h[2] - x) < 0.5 and abs(h[3] - w) < 0.5 for h, (x, w) in zip(theads, tcells)), {"heads": theads, "cells": tcells})
    te = items.get("td-I-012", {})
    row("描き方の差し替えが作る表に無い部品の td（S-007 の I-012）は、誤りの要素がセルの中の先頭に入り、行の子がどれも td のまま（#1766）",
        te.get("tag") == "TD" and te.get("drawn") == "error" and "Nope" in (te.get("errorChild") or "") and not te.get("errorPart")
        and te.get("headTags") == ["TD", "TD", "TD"], te)
    f = items.get("I-015", {})
    row("部品のある一覧 I-015 の包みが部品の印のまま display: block（#1766）", f.get("part") and f.get("component") == "TextField" and f.get("display") == "block", f)
    r = items.get("I-080", {})
    row("描き方の差し替えの ctx.button の要素 I-080 も部品 Button で描かれ、押すと遷移する（→ S-001）",
        r.get("part") and r.get("component") == "Button" and r.get("after") == "S-001", r)
    u = items.get("I-031", {})
    row("部品のセルが未決定の印の項目 I-031 は、誤りの要素を出さず、部品の無いボタンとして種類の部品 Button の色で描かれる",
        u.get("drawn") == "tokens" and u.get("tokensOf") == "Button" and not u.get("errorPart") and u.get("background") == rgb(BLUE), u)
    rb = red.get("items", {}).get("I-013", {})
    row("描画キットを変えた（主の青を赤にした）モックでは、同じボタンの色が変わる", rb.get("background") == rgb(RED) and b.get("background") == rgb(BLUE),
        {"blue": b.get("background"), "red": rb.get("background")})
    rs = red.get("items", {}).get("I-021", {})
    row("描画キットを変えたモックでは、部品の無いボタンの色も変わる", rs.get("background") == rgb(RED), rs)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。モックごとに 1 つ）のほかに、ページの例外が 0 件",
        not others and len(out["errors"]) <= len(mocks), "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("デザインシステムで描く JS を置かない", 'f"<script>\\n{script_safe(kit.js)}\\n</script>\\n<script>{DESIGN_APP}</script>\\n" if kit else ""',
     'f"<script>\\n{script_safe(kit.js)}\\n</script>\\n" if kit else ""', "部品の名前（Button）のボタン"),
    ("部品の無い項目に種類の部品の見た目を当てない", '    var name = D.byKind[it["種類"]];\n', '    var name = null;\n', "部品の無いボタン I-021"),
    ("部品の印を移さない", '    node.className = (node.className ? node.className + " " : "") + "ds-part";\n', "", "部品の ID（CMP-002）の入力"),
    ("誤りの要素を見せない", "      else node.parentNode.insertBefore(part, node);\n", "", "表に無い部品（Nope）の項目 I-060"),
    ("一覧の見出しを表のセルに戻さない（#1766）", "#stage th.ds-part, #stage td.ds-part { display: table-cell; }", "", "I-011 の見出しが表のセル"),
    ("一覧の包みを block に戻さない（#1766）", "#stage [data-list].ds-part:not(th):not(td) { display: block; }", "", "包みが部品の印のまま display: block"),
    ("包みの規則を表のセルにも当てる（#1766 の 2 パス目 CR-1）", "#stage [data-list].ds-part:not(th):not(td) {", "#stage [data-list].ds-part {", "td（S-007 の I-011）"),
    ("表のセルの誤りの要素をセルの前に出す（#1766）", "node.insertBefore(part, node.firstChild)", "node.parentNode.insertBefore(part, node)", "一覧の列 I-012"),
    ("td の誤りの要素をセルの前に出す（#1766 の 1 パス目 CR-1）", 'node.tagName === "TH" || node.tagName === "TD"', 'node.tagName === "TH"', "td（S-007 の I-012）"),
    ("td を表のセルに戻さない（#1766 の 1 パス目 CR-1）", "#stage th.ds-part, #stage td.ds-part {", "#stage th.ds-part {", "td（S-007 の I-011）"),
    ("見た目を移さない", "    if (from.style.cssText) to.style.cssText", "    if (false) to.style.cssText", "描画キットを変えた（主の青を赤にした）"),
    ("CSP を置かない", "    csp = f'\\n<meta http-equiv=\"Content-Security-Policy\" content=\"{html.escape(KIT_CSP, quote=True)}\">' if kit else \"\"\n",
     '    csp = ""\n', "file: のほかの要求は、どれも CSP が止めた"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-design-browser-") as tmp:
        world = World(Path(tmp), *stage(Path(tmp)))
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
            shutil.copytree(world.screen_spec.parent / "spec-loop", root / "spec-loop")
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
    with tempfile.TemporaryDirectory(prefix="build-mock-design-test-") as tmp:
        world = World(Path(tmp), *stage(Path(tmp)))
        results = test_cases(world)
        for name, problems in results.items():
            for p in problems:
                failures.append(f"試料 {name}: {p}")
        expected = {"good", "same-bytes", "kit-changed", "not-named", *(n for n, *_ in STOPS)}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        # 原本との一致と、崩すと不一致になる陽性対照
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_reference")
        outputs_mod = load(DESIGN / "scripts" / "build-outputs.py", "ds_build_outputs_for_mock")
        docs = list(references())
        for problem in reference_mismatches(module, *docs, outputs_mod):
            failures.append(f"原本と食い違う: {problem}")
        index = {"mock.md": 0, "design-system.md": 1, "spec-scope.md": 2}
        for file, before, after in REFERENCE_MUTATIONS:
            broken = list(docs)
            if broken[index[file]].count(before) != 1:
                failures.append(f"原本の変異の箇所が {file} にちょうど 1 回無い: {before!r}")
                continue
            broken[index[file]] = broken[index[file]].replace(before, after)
            if not reference_mismatches(module, *broken, outputs_mod):
                failures.append(f"{file} を崩しても食い違いが出ない: {before!r}")
        # 埋め込みのプロパティテスト
        problems, seed = test_embed_property_A3(module)
        print(f"埋め込みのプロパティテスト（A3）: seed {seed}")
        failures += [f"埋め込みのプロパティテスト（seed {seed}）: {p}" for p in problems]
        source = (SCREEN_SPEC / "scripts" / TARGET).read_text(encoding="utf-8")
        for name, before, after in EMBED_MUTATIONS:
            if source.count(before) != 1:
                failures.append(f"埋め込みの変異の箇所が本体にちょうど 1 回無い: {name}")
                continue
            root = world.tmp / "embed" / str(abs(hash(name)))
            shutil.copytree(world.screen_spec / "scripts", root, ignore=shutil.ignore_patterns("__pycache__"))
            mutated = root / TARGET
            mutated.write_text(source.replace(before, after), encoding="utf-8")
            caught, _ = test_embed_property_A3(load(mutated, f"bm_embed_{abs(hash(name))}"), seed=seed)
            if not caught:
                failures.append(f"埋め込みの変異「{name}」でプロパティテストが落ちない（seed {seed}）")
        # 本体の変異
        for name, caught, detail in mutation_results(world):
            if not caught:
                failures.append(f"変異「{name}」を捕まえられない: {detail}")
    print(f"試料 {len(results)} 件・変異 {len(MUTATIONS)} 件・原本の変異 {len(REFERENCE_MUTATIONS)} 件・埋め込みの変異 {len(EMBED_MUTATIONS)} 件")
    if failures:
        print("\n".join(f"NG: {f}" for f in failures))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
