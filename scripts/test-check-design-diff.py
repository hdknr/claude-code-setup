#!/usr/bin/env python3
"""`check-design-diff.py`（screen-spec。案件が名指すデザインシステムの版を上げたときの起票の候補。#1608）の回帰テスト。

    python3 scripts/test-check-design-diff.py

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/check-design-diff.py`）。`check-screens.py` と spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/screen-spec/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べて `python3 -I` で走らせる。
正本の試料は `scripts/test-check-screens.py` の `base()`・`ds()` などを読み込み、デザインシステムの索引は一時の git リポジトリ（org/guide）にタグを付けて作る（ネットワークに出ない）。

見るもの:

1. **#1608 の受入基準**——2 つのタグで部品を 1 つ消した版を新しい版にすると、それを使う項目が `消えた` の候補として名指しされて 1、
   **陽性対照**: 消さない版では候補が出ずに 0。読むだけ——全部の試料で、実行の前後に正本・走らせた場所・clone（作業ツリー・`.git`）・読み込んだプラグインの写しのバイトが変わらない。
2. 変わった（名前・項目の種類）・リンクが切れた・指していない部品と足した部品は出さない・層ごと無い新しい版・パターンと規則（共有と内部の Q&A の `質問`）・語の区切り・
   比べる版の選び方（`release-v<n>` の n を数で比べる・索引の無いタグと形の違うタグを数えない・`--new`・`--old`・同じなら 0）・止まり方（0・1・2・4）・`--upto`。
3. **出力に正本に無い Q&A の番号を出さない。**
4. **本体の定数が `plugins/screen-spec/references/design-system.md` の「版を上げたとき」と一致し、層の後ろの列が design-system の `build-outputs.py` の `LAYERS` と一致する**（崩す陽性対照つき）。
5. **design-system のスクリプトを読み込まない**——プラグインの隣に、読み込まれたら印を書く偽の design-system を置く。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` と `GIT_` の変数を外す。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。
"""
from __future__ import annotations

import ast
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "screen-spec"
TARGET = "check-design-diff.py"
REFERENCE = PLUGIN / "references" / "design-system.md"
BUILD_OUTPUTS = REAL_REPO / "plugins" / "design-system" / "scripts" / "build-outputs.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sys.dont_write_bytecode = True
T = _load("test_check_screens_fixtures", REAL_REPO / "scripts" / "test-check-screens.py")

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


# ---- デザインシステムの索引（部品・パターン・規則）。リンクの先のファイルも置く——置かなければ新しい版で「リンクが切れた」になる
DS = T.DS_DIR
DATA = "design-system/v1/requirements/design/data/"
C_LINK, P_LINK, R_LINK = DATA + "components.csv", DATA + "patterns.csv", DATA + "rules.csv"
COMPONENTS = T.DS_ROWS + f"CMP-004,選択,{C_LINK},Select,入力\n"  # CMP-004 はどの項目も使わない
PATTERNS = T.PAT_ROWS
RULE_HEAD = "ID,要約,リンク,区分,対象\n"
RULES = f"RUL-001,ボタンは動詞で書く,{R_LINK},文言,CMP-001\nRUL-002,余白は 8 の倍数,{R_LINK},原則,全体\n"


def index(components: str | None = COMPONENTS, patterns: str | None = PATTERNS, rules: str | None = RULES,
          component_head: str = T.DS_HEAD, rule_head: str = RULE_HEAD) -> dict[str, str]:
    """デザインシステムの索引の全部のファイル。None の層は置かない。"""
    layers = "層,形式の版,ファイル,重ねる先\n"
    files = {C_LINK: "x\n", P_LINK: "x\n", R_LINK: "x\n"}
    if components is not None:
        layers += "部品,1,components.csv,\n"
        files[f"{DS}/components.csv"] = component_head + components
    if patterns is not None:
        layers += "パターン,1,patterns.csv,\n"
        files[f"{DS}/patterns.csv"] = T.PAT_HEAD + patterns
    if rules is not None:
        layers += "規則,1,rules.csv,\n"
        files[f"{DS}/rules.csv"] = rule_head + rules
    files[f"{DS}/profile.csv"] = layers
    return files


QA_PAT = "Q-R-004,要求確定,確認ダイアログ（PAT-001）をどうするか,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"
QA_PAT_LONG = "Q-R-005,要求確定,PAT-0010 と XPAT-001 は別の ID,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"
QA_RULE = "D-S-002,仕様レビュー,規則 RUL-001 に合わせるか,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"


def docs(items: str | None = None, settings: str | None = None, shared: str = QA_PAT, internal: str = QA_RULE, extra: dict | None = None) -> dict[str, object]:
    """デザインシステム（release-v1）を名指した正本。既定の答えから起票した共有の Q&A（PAT-001）と、規則を指す内部の Q&A（RUL-001）を持つ。"""
    files = T.ds(items, settings)
    files[T.QA] = files[T.QA] + shared
    files[T.QA_DEV] = files[T.QA_DEV] + internal
    files.update(extra or {})
    return files


def tags(**later: dict[str, str]) -> dict[str, dict[str, str]]:
    """release-v1 は既定の索引。後ろのタグは名前 → 索引（`_` は `-` に読み替えない——release_v2 → release-v2）。"""
    out = {"release-v1": index()}
    for name, files in later.items():
        out[name.replace("_", "-")] = files
    return out


L1 = "デザインシステム org/guide の acme-ds——タグ release-v1 → release-v2"
SEP = "（org/guide の acme-ds タグ release-v1 → release-v2）"
V2_SETTINGS = T.UNSET_SETTINGS + "デザインシステム,org/guide acme-ds release-v2\n"
V2_ITEMS = "v2/requirements/screens/data/screen-items.csv"
I5 = "I-005,S-002,入力,3,区分,入力,区分を選ぶ,一般,,,,,,F-002,Select\n"

# (名前, 正本, タグ → 索引, 引数, 終了コード, 出力に在る, 出力に無い, 設定)
CASES: list[tuple] = [
    # ---- 受入基準 1: 部品を 1 つ消した版で、それを使う項目が名指される。消さない版では出ない（陽性対照）
    ("removed", docs(), tags(release_v2=index(COMPONENTS.replace(T.DS_ROWS.splitlines(keepends=True)[1], ""))), [], 1,
     f"起票の候補: requirements/screens/data/screen-items.csv I-001 部品 DataTable: 層 部品 の CMP-002: 消えた{SEP}——値 'DataTable' は新しい版の部品の ID・名前に無い",
     "I-002", {}),
    ("unchanged", docs(), tags(release_v2=index()), [], 0, f"{L1}", "起票の候補: ", {}),
    ("unchanged-count", docs(), tags(release_v2=index()), [], 0, "起票の候補 0 件", "違反", {}),
    # ---- 変わった・リンクが切れた
    ("renamed", docs(), tags(release_v2=index(COMPONENTS.replace(",DataTable,", ",Table,"))), [], 1,
     f"I-001 部品 DataTable: 層 部品 の CMP-002: 変わった{SEP}——列: 名前・値 'DataTable' は新しい版の部品の ID・名前に無い", "消えた", {}),
    ("kind-changed", docs(), tags(release_v2=index(COMPONENTS.replace(",TextField,入力", ",TextField,入力、表示"))), [], 1,
     f"I-003 部品 CMP-003: 層 部品 の CMP-003: 変わった{SEP}——列: 項目の種類\n", "新しい版の部品の ID・名前に無い", {}),
    ("broken-link", docs(), tags(release_v2={**index(), f"{DS}/components.csv": T.DS_HEAD + COMPONENTS.replace(f"CMP-001,ボタン,{C_LINK}", "CMP-001,ボタン,gone.md")}),
     [], 1, f"I-004 部品 Button: 層 部品 の CMP-001: リンクが切れた{SEP}——gone.md（ファイルがその時点に無い）", "", {}),
    ("broken-link-both-items", docs(), tags(release_v2={**index(), f"{DS}/components.csv": T.DS_HEAD + COMPONENTS.replace(f"CMP-001,ボタン,{C_LINK}", "CMP-001,ボタン,gone.md")}),
     [], 1, "I-002 部品 Button: 層 部品 の CMP-001: 変わった", "", {}),
    ("unreferenced-changed", docs(), tags(release_v2=index(COMPONENTS.replace(",Select,入力", ",Choice,入力"))), [], 0, "起票の候補 0 件", "CMP-004", {}),
    ("added", docs(), tags(release_v2=index(COMPONENTS + f"CMP-005,日付,{C_LINK},DatePicker,入力\n")), [], 0, "起票の候補 0 件", "CMP-005", {}),
    ("new-layer-missing", docs(), tags(release_v2=index(None)), [], 1, "I-003 部品 CMP-003: 層 部品 の CMP-003: 消えた", "止めた", {}),
    ("new-layer-missing-note", docs(), tags(release_v2=index(None)), [], 1, "release-v2 に層 部品 が無い", "止めた", {}),
    ("marker-cell", docs(T.ds_items(("未定（Q-R-002）", "Button", "CMP-003", "Button"))), tags(release_v2=index(COMPONENTS.replace(",DataTable,", ",Table,"))),
     [], 0, "起票の候補 0 件", "違反", {}),
    # ---- パターン・規則（Q&A の 質問）
    ("pattern-changed", docs(), tags(release_v2=index(patterns=PATTERNS.replace("確認ダイアログ", "確認の小窓"))), [], 1,
     f"起票の候補: shared/qa.csv Q-R-004 質問: 層 パターン の PAT-001: 変わった{SEP}——列: 要約", "PAT-002", {}),
    ("pattern-removed", docs(), tags(release_v2=index(patterns=PATTERNS.splitlines(keepends=True)[1] + PATTERNS.splitlines(keepends=True)[2])), [], 1,
     "shared/qa.csv Q-R-004 質問: 層 パターン の PAT-001: 消えた", "", {}),
    ("pattern-layer-gone", docs(), tags(release_v2=index(patterns=None)), [], 1, "shared/qa.csv Q-R-004 質問: 層 パターン の PAT-001: 消えた", "止めた", {}),
    ("pattern-old-absent", docs(), {"release-v1": index(patterns=None), "release-v2": index()}, [], 0, "起票の候補 0 件", "PAT-001", {}),
    ("pattern-unreferenced", docs(), tags(release_v2=index(patterns=PATTERNS.replace("入力ダイアログ", "入力の小窓"))), [], 0, "起票の候補 0 件", "PAT-002", {}),
    ("pattern-word-boundary", docs(shared=QA_PAT_LONG), tags(release_v2=index(patterns=PATTERNS.replace("確認ダイアログ", "確認の小窓"))), [], 0,
     "起票の候補 0 件", "Q-R-005", {}),
    ("rule-internal", docs(), tags(release_v2=index(rules=RULES.replace("ボタンは動詞で書く", "ボタンは動詞 1 語"))), [], 1,
     f"起票の候補: spec/qa-dev.csv D-S-002 質問: 層 規則 の RUL-001: 変わった{SEP}——列: 要約", "RUL-002", {}),
    ("rule-unreferenced", docs(), tags(release_v2=index(rules=RULES.replace("余白は 8 の倍数", "余白は 4 の倍数"))), [], 0, "起票の候補 0 件", "RUL-002", {}),
    # ---- 比べる版
    ("newest-numeric", docs(), {"release-v1": index(), "release-v2": index(), "release-v9": index(),
                                "release-v10": index(COMPONENTS.replace(",DataTable,", ",Table,"))}, [], 1,
     "タグ release-v1 → release-v10", "→ release-v9", {}),
    ("newest-needs-index", docs(), {"release-v1": index(), "release-v2": index(COMPONENTS.replace(",DataTable,", ",Table,")),
                                    "release-v11": {"README.md": "索引なし\n"}, "v99": index(None)}, [], 1, "タグ release-v1 → release-v2", "release-v11", {}),
    ("same-version", docs(), tags(), [], 0, "release-v1 より大きい release-v<n> のタグが無い", "起票の候補", {}),
    ("explicit-new", docs(), {"release-v1": index(), "release-v2": index(COMPONENTS.replace(",DataTable,", ",Table,")), "release-v3": index()},
     ["--new", "release-v2"], 1, "タグ release-v1 → release-v2", "release-v3", {}),
    ("explicit-new-same", docs(), tags(release_v2=index()), ["--new", "release-v1"], 0, "新しい版 release-v1 は古い版と同じ", "起票の候補: ", {}),
    ("explicit-old", docs(settings=V2_SETTINGS), tags(release_v2=index(COMPONENTS.replace(",DataTable,", ",Table,"))), ["--old", "release-v1"], 1,
     "タグ release-v1 → release-v2", "", {}),
    ("settings-old-already-raised", docs(settings=V2_SETTINGS), tags(release_v2=index(COMPONENTS.replace(",DataTable,", ",Table,"))), [], 1,
     "古い版の部品（ID か名前）に無い", "", {}),
    # ---- 止まり方
    ("no-setting", T.base(), tags(release_v2=index(None)), [], 0, "デザインシステム を名指していない——比べるものが無い", "止めた", {"claude_md": False}),
    ("bad-setting", docs(settings=T.UNSET_SETTINGS + "デザインシステム,acme-ds release-v1\n"), tags(), [], 1,
     "違反: requirements/screens/settings.csv デザインシステム: 'acme-ds release-v1' は", "止めた", {}),
    ("bad-settings-header", docs(settings="項目,値,メモ\n画面IDの接頭辞,S-,\nprofile,未設定,\nデザインシステム,org/guide acme-ds release-v1,\n"),
     tags(release_v2=index(COMPONENTS.replace(T.DS_ROWS.splitlines(keepends=True)[1], ""))), [], 1,
     "違反: requirements/screens/settings.csv:1: 見出し行が決まり（項目,値）と違う", "→", {}),
    ("profile-violation-not-named", T.with_files(T.good(), **{T.SETTINGS_CSV: "項目,値\n画面IDの接頭辞,S-\nprofile,foo\n"}), tags(), [], 0, "デザインシステム を名指していない——比べるものが無い", "違反", {}),
    ("profile-violation-named", docs(settings=T.UNSET_SETTINGS + "profile,web-spa\n" + T.DS_SETTING),
     tags(release_v2=index(COMPONENTS.replace(T.DS_ROWS.splitlines(keepends=True)[1], ""))), [], 1,
     "I-001 部品 DataTable: 層 部品 の CMP-002: 消えた", "違反", {}),
    ("item-not-in-old", docs(T.ds_items(("DataGrid", "Button", "CMP-003", "Button"))), tags(release_v2=index()), [], 1,
     "違反: requirements/screens/data/screen-items.csv I-001 部品: 'DataGrid' は古い版の部品（ID か名前）に無い", "", {}),
    ("item-not-in-old-same", docs(T.ds_items(("DataGrid", "Button", "CMP-003", "Button"))), tags(), [], 1, "'DataGrid' は古い版の部品", "", {}),
    ("old-layer-missing", docs(), {"release-v1": index(None), "release-v2": index()}, [], 4, "止めた: デザインシステム acme-ds（タグ release-v1） を読めない", "Traceback", {}),
    ("bad-tail", docs(), tags(release_v2=index(rules="".join(r.rsplit(",", 1)[0] + "\n" for r in RULES.splitlines()), rule_head="ID,要約,リンク,区分\n")), [], 4,
     "の先頭の 3 列の後ろが `区分,対象` でない", "Traceback", {}),
    ("bad-tail-component", docs(), {"release-v1": index(component_head="ID,要約,リンク,名前,種類\n")}, [], 4, "の先頭の 3 列の後ろが `名前,項目の種類` でない", "", {}),
    ("format-out", docs(), tags(release_v2={**index(), f"{DS}/profile.csv": index()[f"{DS}/profile.csv"].replace("規則,1,", "規則,2,")}), [], 4,
     "範囲（1 以上 2 未満）の外", "", {}),
    ("no-clone", docs(), tags(release_v2=index()), [], 4, "止めた: デザインシステム org/guide の acme-ds を読めない", "", {"claude_md": False}),
    ("tag-missing", docs(), tags(), ["--new", "release-v9"], 4, "タグ release-v9 が無い", "", {}),
    ("usage", docs(), tags(), ["<none>"], 2, "usage: python3 check-design-diff.py", "", {}),
    ("bad-upto", docs(), tags(), ["--upto", "0"], 2, "--upto には 1 以上の整数を 1 つ渡す", "", {}),
    ("dup-new", docs(), tags(), ["--new", "release-v1", "--new", "release-v2"], 2, "--new には値を 1 つ渡す", "", {}),
    ("missing-docs", docs(), tags(), ["<missing>"], 2, "ディレクトリが無い", "", {}),
    # ---- --upto: v2 で足した項目（Select）は v1 の時点では読まない
    ("upto-reads-v2", docs(extra={V2_ITEMS: T.ds_items(()).splitlines(keepends=True)[0] + I5}), tags(release_v2=index(COMPONENTS.replace(",Select,", ",Choice,"))),
     [], 1, "I-005 部品 Select: 層 部品 の CMP-004: 変わった", "", {}),
    ("upto-1", docs(extra={V2_ITEMS: T.ds_items(()).splitlines(keepends=True)[0] + I5}), tags(release_v2=index(COMPONENTS.replace(",Select,", ",Choice,"))),
     ["--upto", "1"], 0, "起票の候補 0 件", "I-005", {}),
]


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def run_one(plugin: Path, case_dir: Path, case) -> tuple[int, str]:
    name, files, tagged, args, _, _, _, options = case
    T.assert_in_tmp(case_dir)
    root = case_dir / "docs"
    root.mkdir(parents=True)
    for rel, body in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    home = case_dir / "home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE") and not k.startswith("GIT_")}
    env["HOME"] = str(home)
    T.build_profile_repo(case_dir / "guide", tagged, env)
    if options.get("claude_md", True):
        (case_dir / "CLAUDE.md").write_text("# 案件\n\n外部の profile の clone: org/guide guide\n", encoding="utf-8")
    cwd = case_dir / "elsewhere"
    cwd.mkdir()
    if args == ["<none>"]:
        argv: list[str] = []
    elif args == ["<missing>"]:
        argv = [str(case_dir / "nowhere")]
    else:
        argv = [str(root), *args]
    watched = (case_dir, plugin.parent)
    before = [snapshot(r) for r in watched]
    proc = subprocess.run([sys.executable, "-I", str(plugin / "scripts" / TARGET), *argv], capture_output=True, text=True, cwd=cwd, env=env)
    out = proc.stdout + proc.stderr
    if [snapshot(r) for r in watched] != before:
        out += "\n<<正本か clone か走らせた場所か読み込んだプラグインにファイルを書いた>>"
    written = "".join(b.decode("utf-8", "replace") if isinstance(b, bytes) else b for b in files.values())
    invented = sorted({n for n in T.NUMBER.findall(out) if n not in written})
    if invented:
        out += f"\n<<正本に無い Q&A の番号を出した: {invented}>>"
    return proc.returncode, out


def as_expected(case, result: tuple[int, str]) -> bool:
    _, _, _, _, code, text, absent, _ = case
    return (result[0] == code and text in result[1] and not (absent and absent in result[1])
            and "Traceback" not in result[1] and "<<" not in result[1])


def prepare(tmp: Path) -> Path:
    plugins = tmp / "plugins"
    plugin = T.copy_plugin(PLUGIN, plugins / "screen-spec")
    T.copy_spec_loop(plugins / "spec-loop")
    # design-system を読み込まないこと——隣に、読み込まれたら印を書く偽の design-system を置く（印は上の「書いた」の確かめが拾う）
    trap = plugins / "design-system" / "scripts"
    trap.mkdir(parents=True)
    for script in ("check-design-system.py", "build-outputs.py", "domain-rules.py", "design-sources.py", "build-site.py"):
        (trap / script).write_text("from pathlib import Path\n(Path(__file__).resolve().parents[2] / 'design-system-loaded').write_text('x')\n", encoding="utf-8")
    return plugin


def run_cases(plugin: Path, work: Path, only: str | None = None) -> dict[str, tuple[int, str]]:
    return {case[0]: run_one(plugin, work / f"case{i}", case) for i, case in enumerate(CASES) if only is None or case[0] == only}


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("消えたを出さない", "        return [(KIND_REMOVED, \"\")]\n", "        return []\n", "removed"),
    ("変わったを出さない", "    if changed:\n", "    if False:\n", "renamed"),
    ("切れたリンクを出さない", "        if brid == rid:\n", "        if False:\n", "broken-link"),
    ("語彙の外を書かない", "if value is not None and value not in vocab:", "if False:", "removed"),
    ("名前で古い版の行を引かない", "(r.get(cs.DESIGN_NAME) or \"\").strip() == value), None)", "False), None)", "renamed"),
    ("未決定の印のセルも指したと読む", "if not value or self.find_markers(cs.mask_undecided(value)):", "if not value:", "marker-cell"),
    ("語の区切りを見ない", "return re.compile(r\"(?<![0-9A-Za-z_-])\" + re.escape(rid) + r\"(?![0-9A-Za-z_-])\")", "return re.compile(re.escape(rid))",
     "pattern-word-boundary"),
    ("内部の Q&A を見ない", "((cs.SHARED_QA, whole.qa), (cs.INTERNAL_QA, whole.internal))", "((cs.SHARED_QA, whole.qa),)", "rule-internal"),
    ("共有の Q&A を見ない", "((cs.SHARED_QA, whole.qa), (cs.INTERNAL_QA, whole.internal))", "((cs.INTERNAL_QA, whole.internal),)", "pattern-changed"),
    ("n を文字で比べる", "n = int(tag[len(RELEASE_PREFIX):])", "n = tag[len(RELEASE_PREFIX):]", "newest-numeric"),
    ("索引の無いタグも数える", "if want in ext.list_files(clone, commit):", "if True:", "newest-needs-index"),
    ("形の違うタグも数える", "if cs.RELEASE_TAG.fullmatch(tag) is None:\n                continue", "if not tag[-1:].isdigit():\n                continue", "newest-needs-index"),
    ("--new を使わない", "new = self.new if self.new is not None else self.newest(ext, clone, name, old)", "new = self.newest(ext, clone, name, old)", "explicit-new"),
    ("--old を使わない", "old = self.old if self.old is not None else tag", "old = tag", "explicit-old"),
    ("同じ版でも比べる", "            if new == old:\n", "            if False:\n", "same-version"),
    ("古い版に部品の層が無くても進む", "missing_ok=not spec[3]", "missing_ok=True", "old-layer-missing"),
    ("新しい版に層が無ければ止める", "new_layer = self.layer(ext, clone, new_commit, name, new, spec, missing_ok=True)",
     "new_layer = self.layer(ext, clone, new_commit, name, new, spec, missing_ok=False)", "new-layer-missing"),
    ("後ろの列を見ない", "                if tuple(head[len(ext.LAYER_HEAD):]) != columns:\n", "                if False:\n", "bad-tail"),
    ("古い版に無い値を違反にしない", "            if rid is None:\n", "            if rid is None and False:\n", "item-not-in-old"),
    ("候補で 1 にしない", "return 1 if self.report.violations or self.found else 0", "return 1 if self.report.violations else 0", "removed"),
    ("同じ版で古い版の照合をしない", "        refs = {LAYERS[0][0]:", "        refs = {} if self.new == self.old else {LAYERS[0][0]:", "item-not-in-old-same"),
    ("設定の見出し行を見ない", "            if not rows or [cell.strip() for cell in rows[0]] != cs.SETTINGS_COLUMNS:", "            if False:", "bad-settings-header"),
    ("設定の profile の行も見る", "        setting = self.named_setting(whole, cs.DESIGN_KEY)\n", "        self.read_profile(whole)\n        if self.report.violations:\n            return self.finish()\n        setting = self.named_setting(whole, cs.DESIGN_KEY)\n", "profile-violation-named"),
    ("設定が無いのに比べに進む", "        if setting is None:\n", "        if False:\n", "no-setting"),
    ("--upto を渡さない", "differ = Differ(spec_loop, docs, upto, named[\"--old\"], named[\"--new\"])", "differ = Differ(spec_loop, docs, None, named[\"--old\"], named[\"--new\"])", "upto-1"),
]


# ---- 定数と原本の突き合わせ（`references/design-system.md` の「版を上げたとき」）
def section(markdown: str, heading: str) -> str:
    at = markdown.index(heading)
    rest = markdown[at + len(heading):]
    end = re.search(r"^## ", rest, re.M)
    return rest[:end.start()] if end else rest


def rows_of(text: str) -> list[list[str]]:
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines() if line.startswith("|") and not re.match(r"\|\s*-", line)]


def reference_mismatches(module, markdown: str, build_outputs: str) -> list[str]:
    problems = []
    try:
        body = section(markdown, "## 版を上げたとき（#1608）")
    except ValueError:
        return ["references/design-system.md に「## 版を上げたとき（#1608）」が無い"]
    tables = [rows_of(t) for t in re.split(r"\n\s*\n", body) if t.strip().startswith("|")]
    layers = next((t for t in tables if t and t[0][:1] == ["層"]), None)
    kinds = next((t for t in tables if t and t[0][:1] == ["種類"]), None)
    if layers is None or kinds is None:
        return ["層の表か種類の表が無い"]
    want = {r[0].strip("`"): (tuple(c.strip() for c in r[2].strip("`").split(",")), (r[3].strip("`"), r[4].strip("`"))) for r in layers[1:]}
    got = {name: (tuple(cols), tuple(rng)) for name, rng, cols, _ in module.LAYERS}
    if want != got:
        problems.append(f"層の表 {want} と本体の LAYERS {got} が違う")
    if [name for name, *_ in module.LAYERS][:1] != [module.cs.DESIGN_LAYER] or not module.LAYERS[0][3] or any(spec[3] for spec in module.LAYERS[1:]):
        problems.append("古い版に要る層は 部品 だけ（原本の「層 `部品` は古い版に要る」）")
    if "**層 `部品` は古い版に要る**" not in body:
        problems.append("原本に「層 `部品` は古い版に要る」が無い")
    want_kinds = [r[0].strip("`") for r in kinds[1:]]
    got_kinds = [module.KIND_CHANGED, module.KIND_REMOVED, module.KIND_BROKEN]
    if want_kinds != got_kinds:
        problems.append(f"種類の表 {want_kinds} と本体 {got_kinds} が違う")
    if f"`{module.CANDIDATE}`" not in body:
        problems.append(f"候補の印 `{module.CANDIDATE}` が原本に無い")
    # 作る側（design-system の build-outputs.py の LAYERS）の後ろの列と同じ
    tree = ast.parse(build_outputs)
    made = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "LAYERS" for t in node.targets):
            made = {e.elts[0].value: tuple(x.value for x in e.elts[4].elts) for e in node.value.elts}
    if made is None:
        problems.append("design-system の build-outputs.py に LAYERS が無い")
    else:
        for name, _, cols, _ in module.LAYERS:
            if made.get(name) != tuple(cols):
                problems.append(f"層 {name} の後ろの列 {cols} が design-system の build-outputs.py の {made.get(name)} と違う")
    return problems


def main() -> int:
    names = [case[0] for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    killers = {killer for *_, killer in MUTATIONS}
    assert killers <= set(names), f"変異の殺す試料が無い: {killers - set(names)}"
    only = sys.argv[1] if len(sys.argv) > 1 else None
    with tempfile.TemporaryDirectory(prefix="check-design-diff-test-") as tmp:
        tmp_path = Path(tmp)
        plugin = prepare(tmp_path)
        results = run_cases(plugin, tmp_path / "work", only)
        for case in CASES:
            if case[0] in results:
                result = results[case[0]]
                check(f"試料が期待どおりでない: {case[0]}", as_expected(case, result), f"exit={result[0]} {result[1][-700:]}")
        if only:
            print("\n".join(failures) or "OK")
            for name, (code, out) in results.items():
                print(f"--- {name} exit={code}\n{out}")
            return 1 if failures else 0

        module = _load("check_design_diff_under_test", plugin / "scripts" / TARGET)
        markdown = REFERENCE.read_text(encoding="utf-8")
        build = BUILD_OUTPUTS.read_text(encoding="utf-8")
        problems = reference_mismatches(module, markdown, build)
        check("本体の定数が references/design-system.md の「版を上げたとき」・build-outputs.py と一致しない", not problems, "; ".join(problems))
        check("崩すと不一致になる: 原本の規則の後ろの列", bool(reference_mismatches(module, markdown.replace("| `区分,対象` |", "| `区分` |"), build)))
        check("崩すと不一致になる: 原本の種類の順", bool(reference_mismatches(module, markdown.replace("| `消えた` |", "| `なくなった` |"), build)))
        check("崩すと不一致になる: 原本の形式の版", bool(reference_mismatches(module, markdown.replace("| `screen-spec の項目` | `1` | `2` |", "| `screen-spec の項目` | `1` | `3` |"), build)))
        check("崩すと不一致になる: 作る側の後ろの列", bool(reference_mismatches(module, markdown, build.replace('["区分", "対象"]', '["区分"]'))))

        source = (plugin / "scripts" / TARGET).read_text(encoding="utf-8")
        killed = 0
        for label, before, after, killer in MUTATIONS:
            count = source.count(before)
            if count != 1:
                check(f"変異の壊す箇所が本体にちょうど 1 回ない: {label}", False, f"{count} 回")
                continue
            (plugin / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            try:
                case = next(c for c in CASES if c[0] == killer)
                mutated = run_one(plugin, tmp_path / "mut" / re.sub(r"\W", "_", label), case)
            finally:
                (plugin / "scripts" / TARGET).write_text(source, encoding="utf-8")
            if as_expected(case, mutated):
                check(f"変異が殺されない: {label}（試料 {killer}）", False, mutated[1][-300:])
            else:
                killed += 1
        print(f"試料 {len(CASES)} 件・変異 {killed}/{len(MUTATIONS)} 件を殺した")
    if failures:
        print("\n".join(failures))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
