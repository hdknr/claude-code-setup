#!/usr/bin/env python3
"""`build-site.py`（design-system のサイトの頁の生成器と MkDocs のフックの本体。#1611）と、ガイドに写す薄いフックの回帰テスト。

    python3 scripts/test-build-site.py                    # CI で回す部分（MkDocs は使わない）
    python3 scripts/test-build-site.py --mkdocs <mkdocs>  # 手元で回す部分（本物の `mkdocs build --strict`。CI からは呼ばない）

**本体はプラグインの中にある**（`plugins/design-system/scripts/build-site.py`・`plugins/design-system/templates/mkdocs/design_system_pages.py`）。
検査（`check-design-system.py`）・生成器（`build-outputs.py`）と spec-loop のスクリプトを読み込むので、一時ディレクトリに `plugins/design-system/`（本体）と
`plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べ、`python3 -I` で走らせる。
試料の表は `test-check-design-system.py` の `base()` を読み込んで使う（写さない）。

見るもの（計画ファイル `docs/plans/issue-1611.md` の受入基準 A1〜A14）:

1. **頁と値**——作った頁の一覧・トークンの頁の値（値を変えると頁が変わる陽性対照）・全部の頁の頭の版と出どころと生成器の版（A1・A11）。
2. **変更の印**——v2 で変えたトークン・部品に印と根拠の Q&A の番号、変えていない行に無い。同じ表を v1 だけに置くと印が無い（陽性対照。A2）。
3. **未決定と未反映**——`⚠️ ` のセルと頁の頭の一覧、未決定の無い試料で出ない（A3）。`D-` の番号と行が出ない（A12）。
4. **3 つの版と状態**——v3 を重ねた全体と作業中、`release-v3` でリリース済み（A4）。**変更履歴**——追加・変更・削除と消した理由（A5）。
5. **タグの時点**——`--at` の頁に作業ツリーの変更と未追跡の版が入らない（`--at` なしの頁に入る陽性対照。A6）。
6. **書く場所**——`build/design-system/` のほかを変えない・印の無いディレクトリで 5（A10）。
7. **手で書く profile**——系列のタグでの状態・宣言なし・切れたリンクの印・後ろの列（A14）。
8. **フック**——偽の MkDocs の `File` で本体と薄いフックを呼ぶ: 既定で差し込む・`gh-deploy` で差し込まない・`public` で差し込む・`off` で差し込まない・
   ガイドのファイルとぶつかれば差し込まない・プラグインが見つからなければ警告（A8）。**id の照合**（日本語の見出しの id が無い HTML で警告——A9 の CI の部分）。
9. **本体と薄いフックの定数が `references/outputs.md` と一致する**（崩すと落ちる。A13）。本体にデプロイ・送信の呼び出しが無い（A8）。
10. `--mkdocs`: 本物の `mkdocs build --strict` が通り（A1）、作った HTML の相対の `href`・`src` が全部 `site/` の中のファイルに当たり（A7）、
    既定の slugify では日本語の見出しへのリンクで警告して落ち、`pymdownx.slugs.slugify(case="lower")` で通る（A9）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_*` を外す。
git は `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で走らせる。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が落ちることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に見る）。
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
import types
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "design-system"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
TARGET = "build-site.py"
TEMPLATE = PLUGIN / "templates" / "mkdocs" / "design_system_pages.py"
OUTPUTS_MD = PLUGIN / "references" / "outputs.md"
CANON = "design-system"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load(REAL_REPO / "scripts" / "test-check-design-system.py", "test_check_design_system_site")
V2 = "v2/requirements/design/data/"
V3 = "v3/requirements/design/data/"
UNDECIDED = "color.undecided,基本,color,未定（Q-002）,決めていない色,Q-001"


def v1_files(**over) -> dict[str, str]:
    files = T.base(**{"TOK": T.tokens(UNDECIDED), "SET": T.DARK, **over})
    files["v1/requirements/design/CMP-001.md"] = "# ボタン\n\n押すもの（Q-001・D-001）\n"
    return files


def v2_changes() -> dict[str, str]:
    """v2: トークン color.blue.600 と部品 CMP-001 を変える（根拠 Q-003。CMP-001 は D-001 も持つ）。"""
    return {V2 + "tokens.csv": T.TOK_HEAD + "color.blue.600,基本,color,#0044ee,主の青（変えた）,Q-003\n",
            V2 + "components.csv": T.CMP_HEAD + "CMP-001,Button,ボタン,ボタン,操作を起こす（変えた）,主操作,画面の移動,Q-003、D-001\n"}


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "DESIGN_SYSTEM_PLUGIN", "DESIGN_SYSTEM_PAGES", "DESIGN_SYSTEM_AT", "SPEC_PROFILE_CLONE",
            "PYTHONDONTWRITEBYTECODE", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


class Case:
    """1 つの試料の一時ディレクトリ（プラグインの写しと、git のガイドのリポジトリ）。"""

    def __init__(self, script: str | None, files: dict[str, str], *, line: bool = True, commit: bool = True) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.dir.name)
        self.plugins = self.tmp / "plugins"
        shutil.copytree(PLUGIN, self.plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
        (self.plugins / "spec-loop").mkdir(parents=True)
        for part in (".claude-plugin", "scripts"):
            shutil.copytree(SPEC_LOOP / part, self.plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
        if script is not None:
            (self.plugins / "design-system" / "scripts" / TARGET).write_text(script, encoding="utf-8")
        self.repo = self.tmp / "repo"
        self.canon = self.repo / CANON
        self.canon.mkdir(parents=True)
        self.env = clean_env(self.tmp)
        if line:
            (self.repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
        self.put(files)
        self.git("init", "-q")
        if commit:
            self.commit("v1")

    def put(self, files: dict[str, str], base: Path | None = None) -> None:
        for path, text in files.items():
            target = (base or self.canon) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

    def git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, env=self.env, timeout=60)

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", message)

    def run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-I", str(self.plugins / "design-system" / "scripts" / TARGET), str(self.canon), *args],
                              capture_output=True, text=True, env=self.env, timeout=240)

    def pages(self) -> dict[str, str]:
        out = self.repo / "build" / "design-system"
        return {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in sorted(out.rglob("*.md"))} if out.is_dir() else {}

    def close(self) -> None:
        self.dir.cleanup()


def say(proc: subprocess.CompletedProcess) -> str:
    return f"{proc.returncode} {(proc.stdout + proc.stderr)[-600:]}"


def row_of(page: str, key: str) -> str:
    return next((line for line in page.splitlines() if line.startswith("|") and f"`{key}`" in line), "")


# ---- 試料

def s_basic(script: str | None = None) -> list[str]:
    """頁・値・印・未決定・未反映・D-・頭（A1・A2・A3・A11・A12）。"""
    failures = []
    case = Case(script, {**v1_files(), **v2_changes()})
    try:
        proc = case.run()
        if proc.returncode != 0:
            return [f"作れない: {say(proc)}"]
        pages = case.pages()
        expected = {"index.md", "tokens.md", "components.md", "components/CMP-001.md", "patterns.md", "patterns/PAT-001.md", "rules.md", "changes.md", "qa.md"}
        if set(pages) != expected:
            failures.append(f"頁の一覧が違う: {sorted(pages)}")
        if not (case.repo / "build/design-system/kit/kit.js").is_file() or not (case.repo / "build/design-system/kit/kit.css").is_file():
            failures.append("描画キットを頁の隣に置いていない")
        version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        for name, text in pages.items():
            if "**v2（作業中）**" not in text or "表の出どころ: 作業ツリー（HEAD " not in text or f"design-system {version}" not in text:
                failures.append(f"{name}: 頭に版・状態・出どころ・生成器の版が無い")
            if "D-001" in text:
                failures.append(f"{name}: 内部の層の番号 D-001 が出た")
        tokens = pages.get("tokens.md", "")
        blue = row_of(tokens, "color.blue.600")
        if "#0044ee" not in blue or "🔶 v2 で変更" not in blue or "[Q-003](qa.md#Q-003)" not in blue:
            failures.append(f"変えたトークンに値・印・根拠の番号が無い: {blue}")
        if "⚠️ 未反映" not in blue:
            failures.append("回答があって反映していない Q-003 の行に未反映の印が無い")
        if "🔶" in row_of(tokens, "color.white") or "🔶" in row_of(tokens, "color.button.bg"):
            failures.append("変えていないトークンに印が付いた")
        if "background:#0044ee" not in row_of(tokens, "color.button.bg"):
            failures.append("別名のトークンの見本が解いた値で描かれていない")
        undecided = row_of(tokens, "color.undecided")
        if "⚠️ 未定" not in undecided or "background:" in undecided:
            failures.append(f"未決定のセルに ⚠️ が無いか、見本を描いた: {undecided}")
        if "未決定のセルが 1 個ある" not in tokens:
            failures.append("トークンの頁の頭に未決定の一覧が無い")
        components = pages.get("components.md", "")
        if "🔶 v2 で変更（根拠: [Q-003](qa.md#Q-003)）" not in components:
            failures.append("変えた部品に印と根拠の番号が無い")
        page = pages.get("components/CMP-001.md", "")
        if "data-ds-sample=\"Button\"" not in page or "../kit/kit.js" not in page or "data-ds-mode=\"ダーク\"" not in page:
            failures.append("部品の頁に描画キットの見本が無い")
        if "押すもの（Q-001）" not in page:
            failures.append("部品の頁に散文が無いか、D- の番号を外した後の区切りが残る")
        if "🔶" in pages.get("patterns.md", "") or "🔶" in pages.get("rules.md", ""):
            failures.append("変えていないパターン・規則に印が付いた")
        qa = pages.get("qa.md", "")
        if '<a id="Q-001"></a>Q-001' not in qa or "D-001" in qa:
            failures.append("Q&A の頁に共有の行の錨が無いか、内部の層が出た")
        # 陽性対照: 値を変えるとトークンの頁が変わる
        case.put({V2 + "tokens.csv": T.TOK_HEAD + "color.blue.600,基本,color,#0033dd,主の青（変えた）,Q-003\n"})
        proc = case.run()
        again = case.pages().get("tokens.md", "")
        if proc.returncode != 0 or "#0033dd" not in row_of(again, "color.blue.600") or "#0044ee" in again:
            failures.append(f"表の値を変えてもトークンの頁が変わらない: {say(proc)}")
    finally:
        case.close()
    # 陽性対照: 同じ表を v1 だけに置くと印が無い（印は内容ではなく差分から付く）
    flat = v1_files(TOK=T.tokens(UNDECIDED, replace={"color.blue.600": "color.blue.600,基本,color,#0044ee,主の青（変えた）,Q-003"}))
    case = Case(script, flat)
    try:
        proc = case.run()
        pages = case.pages()
        if proc.returncode != 0 or any("🔶" in t for t in pages.values()):
            failures.append(f"v1 だけの正本で変更の印が付いた: {say(proc)}")
    finally:
        case.close()
    # 未決定の無い試料では ⚠️ の一覧が出ない
    case = Case(script, v1_files(TOK=T.tokens()))
    try:
        proc = case.run()
        if proc.returncode != 0 or "未決定のセルが" in case.pages().get("tokens.md", "x"):
            failures.append(f"未決定の無い表で未決定の一覧が出た: {say(proc)}")
    finally:
        case.close()
    return failures


def s_three(script: str | None = None) -> list[str]:
    """v1・v2・作業中の v3 の重ねた全体と状態（A4）。"""
    failures = []
    v3 = {V3 + "components.csv": T.CMP_HEAD + "CMP-002,TextField,入力欄,入力,文字を入れる,入力,表示,Q-001\n"}
    case = Case(script, {**v1_files(), **v2_changes(), **v3})
    try:
        proc = case.run()
        pages = case.pages()
        if proc.returncode != 0:
            return [f"作れない: {say(proc)}"]
        if "components/CMP-002.md" not in pages or "#0044ee" not in pages.get("tokens.md", ""):
            failures.append("v3 を重ねた全体（v2 の値と v3 の行）になっていない")
        if not all("**v3（作業中）**" in t for t in pages.values()):
            failures.append("作業中と示さない頁がある")
        case.git("tag", "release-v3")
        proc = case.run()
        pages = case.pages()
        if proc.returncode != 0 or not all("**v3（リリース済み）**" in t and "`release-v3` のタグがある" in t for t in pages.values()):
            failures.append(f"release-v3 を付けてもリリース済みと示さない頁がある: {say(proc)}")
    finally:
        case.close()
    return failures


def s_changes(script: str | None = None) -> list[str]:
    """変更履歴の追加・変更・削除と理由（A5）。"""
    failures = []
    v2 = {**v2_changes(), V2 + "patterns.csv": T.PAT_HEAD + "PAT-002,入力の確かめ,入れた後,CMP-001,すぐ出す,ダイアログの実体,Q-001\n",
          "v2/removed.csv": "種類,対象,理由\n規則,RUL-002,別の規則にまとめた\n"}
    case = Case(script, {**v1_files(RUL=T.csv_of(T.RUL_HEAD, T.RULES + ["RUL-002,原則,全体,主ボタンは 1 つ,人,Q-001"])), **v2})
    try:
        proc = case.run()
        page = case.pages().get("changes.md", "")
        if proc.returncode != 0:
            return [f"作れない: {say(proc)}"]
        section = page.split("## v2", 1)[-1].split("## v1", 1)[0]
        for want in ("- 追加 `PAT-002` 入力の確かめ", "- 変更 `color.blue.600`", "- 変更 `CMP-001`", "- 削除 `RUL-002`", "（理由: 別の規則にまとめた）"):
            if want not in section:
                failures.append(f"v2 の変更履歴に {want} が無い")
        if "## v1（前の版が無い）" not in page or "- 追加 `RUL-001`" not in page.split("## v1", 1)[-1]:
            failures.append("v1 の変更履歴（全部が追加）が無い")
    finally:
        case.close()
    return failures


def s_at(script: str | None = None) -> list[str]:
    """サインオフのタグの時点から作ると作業ツリーの変更が入らない（A6）。"""
    failures = []
    case = Case(script, {**v1_files(), **v2_changes()})
    try:
        case.git("tag", "signoff/v2/req-1")
        case.put({V2 + "tokens.csv": T.TOK_HEAD + "color.blue.600,基本,color,#abcdef,主の青（作業ツリー）,Q-003\n",
                  V3 + "components.csv": T.CMP_HEAD + "CMP-009,Untracked,未追跡,ボタン,未追跡の行,主操作,表示,Q-001\n"})
        proc = case.run("--at", "signoff/v2/req-1")
        pages = case.pages()
        joined = "\n".join(pages.values())
        if proc.returncode != 0:
            return [f"--at で作れない: {say(proc)}"]
        if "#abcdef" in joined or "CMP-009" in joined or "**v3" in joined:
            failures.append("タグの時点の頁に作業ツリーの変更か未追跡の版が入った")
        if "#0044ee" not in pages.get("tokens.md", "") or not all("`signoff/v2/req-1`（" in t for t in pages.values()):
            failures.append("タグの時点の値か、出どころの参照が頁に無い")
        proc = case.run()
        joined = "\n".join(case.pages().values())
        if proc.returncode != 0 or "#abcdef" not in joined or "CMP-009" not in joined:
            failures.append(f"陽性対照: --at なしの頁に作業ツリーの変更が出ない: {say(proc)}")
        # タグの後に作業ツリーで正本のディレクトリの名前を変えても、--at はその時点の名前で作る
        renamed = case.repo / "ds2"
        case.canon.rename(renamed)
        (case.repo / "CLAUDE.md").write_text("# ガイド\n\n正本のディレクトリ: ds2\n", encoding="utf-8")
        case.canon = renamed
        proc = case.run("--at", "signoff/v2/req-1")
        if proc.returncode != 0 or "#0044ee" not in case.pages().get("tokens.md", ""):
            failures.append(f"タグの後に作業ツリーの正本のディレクトリの名前を変えると、--at で作れない（A6）: {say(proc)}")
        (case.repo / "CLAUDE.md").write_text("# ガイド\n\n正本のディレクトリ: ds2\n正本のディレクトリ: ds3\n", encoding="utf-8")
        proc = case.run("--at", "signoff/v2/req-1")
        if proc.returncode != 0 or "#0044ee" not in case.pages().get("tokens.md", ""):
            failures.append(f"作業ツリーの CLAUDE.md の行が 2 本だと --at で作れない（A6）: {say(proc)}")
    finally:
        case.close()
    return failures


def snapshot(root: Path) -> dict[str, bytes | None]:
    return {p.relative_to(root).as_posix(): (p.read_bytes() if p.is_file() and not p.is_symlink() else None)
            for p in sorted(root.rglob("*")) if ".git" not in p.relative_to(root).parts}


def s_protect(script: str | None = None) -> list[str]:
    """書くのは build/design-system/ だけ・印の無いディレクトリで 5（A10）。"""
    failures = []
    case = Case(script, {**v1_files(), **v2_changes()})
    try:
        before = snapshot(case.repo)
        proc = case.run()
        after = {k: v for k, v in snapshot(case.repo).items() if not (k == "build" or k.startswith("build/"))}
        if proc.returncode != 0 or after != before:
            failures.append(f"build/design-system/ のほかを変えた: {sorted(set(after) ^ set(before))[:5]} {say(proc)}")
        if not (case.repo / "build/design-system/.design-system-site").is_file():
            failures.append("印を書いていない")
        proc = case.run()
        if proc.returncode != 0:
            failures.append(f"印のあるディレクトリに作り直せない: {say(proc)}")
    finally:
        case.close()
    case = Case(script, {**v1_files(), **v2_changes()})
    try:
        hand = case.repo / "build" / "design-system" / "hand.md"
        hand.parent.mkdir(parents=True)
        hand.write_text("手で置いた\n", encoding="utf-8")
        proc = case.run()
        if proc.returncode != 5 or hand.read_text(encoding="utf-8") != "手で置いた\n" or (hand.parent / "index.md").exists():
            failures.append(f"印の無いディレクトリに書いた・5 でない: {say(proc)}")
    finally:
        case.close()
    return failures


def s_profiles(script: str | None = None) -> list[str]:
    """手で書く profile の層の表の頁（A14）と、表示名・見本のラベル・profile の頁の D-（A12）。"""
    failures = []
    labeled = {**v1_files(SET=T.DARK.replace("表示名,ACME", "表示名,ACME（D-001）")), **v2_changes()}
    labeled[V2 + "components.csv"] = T.CMP_HEAD + "CMP-001,Button,ボタン（D-001）,ボタン,操作を起こす（変えた）,主操作,画面の移動,Q-003\n"
    case = Case(script, labeled)
    try:
        case.put({"docs/guide/ui.md": "# 画面\n\n## 確認ダイアログ\n\n消す前。\n",
                  "spec-profile/acme-ui/profile.csv": "層,形式の版,ファイル,重ねる先\n画面（D-001）,1,screens.csv,web-spa（D-002）\n",
                  "spec-profile/acme-ui/screens.csv": "ID,要約,リンク,既定（D-003）\nUI-001,確認,docs/guide/ui.md#確認ダイアログ,モーダル\n"
                                                      "UI-002,切れ,docs/guide/none.md,\nUI-003,節が無い,docs/guide/ui.md#無い節,\n"
                                                      "UI-004,内部（D-001 で決めた）,docs/guide/ui.md,D-001\n"},
                 base=case.repo)
        (case.repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\nprofile のタグ: acme-ui ui-v\n", encoding="utf-8")
        case.commit("profile")
        case.git("tag", "ui-v1")
        proc = case.run()
        pages = case.pages()
        if proc.returncode != 0:
            return [f"作れない: {say(proc)}"]
        index, layer = pages.get("profiles/acme-ui/index.md", ""), pages.get("profiles/acme-ui/layer-1.md", "")
        if "`ui-v1` の時点" not in index or "| ID | 要約 | リンク | 既定 |" not in layer or "モーダル" not in layer or "の層 画面\n" not in layer:
            failures.append("profile の頁の状態か、層の表の列が違う")
        if "[docs/guide/ui.md#確認ダイアログ](../../../guide/ui.md#確認ダイアログ)" not in layer:
            failures.append("ガイドの文書へのリンクがサイトの頁を指していない")
        if "⚠️ 切れたリンク `docs/guide/none.md`（ファイルがその時点に無い）" not in layer or "⚠️ 切れたリンク `docs/guide/ui.md#無い節`" not in layer:
            failures.append("切れたリンク（ファイル・節）に印が無い")
        if "D-00" in layer or "D-00" in index or "内部" not in layer or "[画面](layer-1.md)" not in index:
            failures.append("手で書く profile の頁（入口の表・層の題・見出し・行）に D- の番号が出た（A12）")
        leaked = [name for name, text in pages.items() if "D-001" in text]
        if leaked or "# ACME のデザインシステム" not in pages.get("index.md", "") or 'data-ds-label="ボタン"' not in pages.get("components/CMP-001.md", ""):
            failures.append(f"表示名・見本のラベルに D- の番号が出た（A12）: {leaked}")
        if "acme-ui" not in pages.get("index.md", ""):
            failures.append("入口の頁に手で書く profile が無い")
        if "spec-profile/acme-ds" in "\n".join(pages):
            failures.append("生成した索引を手で書く profile として描いた")
        case.put({"spec-profile/acme-ui/screens.csv": "ID,要約,リンク,既定\nUI-001,確認（変えた）,docs/guide/ui.md#確認ダイアログ,モーダル\n"}, base=case.repo)
        proc = case.run()
        if proc.returncode != 0 or "作業中（`ui-v1` から変えた）" not in case.pages().get("profiles/acme-ui/index.md", ""):
            failures.append(f"系列のタグから変えた profile を作業中と示さない: {say(proc)}")
        examples = {"3 本の柵": "```text\nprofile のタグ: acme-ui ui-v\n```\n",
                    "入れ子の柵": "````markdown\n```text\nprofile のタグ: acme-ui ui-v\n```\n````\n",
                    "情報文字列つきの行": "```\n```text\nprofile のタグ: acme-ui ui-v\n```\n",
                    "HTML コメント": "<!--\nprofile のタグ: acme-ui ui-v\n-->\n",
                    # #1687: 段落の行・リストの項目の途中で開いて次の行以降に続くコメントの中の例も宣言でない
                    "段落の途中で開く HTML コメント": "メモ <!--\nprofile のタグ: acme-ui ui-v\n-->\n",
                    "リストの項目で開く HTML コメント": "- <!--\n  profile のタグ: acme-ui ui-v\n  -->\n",
                    "閉じた後に同じ行で開き直す HTML コメント": "メモ <!-- a --> と <!--\nprofile のタグ: acme-ui ui-v\n-->\n"}
        # 陽性対照: 行の途中のインラインコードの `<!--` は HTML コメントを開かず、後ろの本物の宣言を読む
        (case.repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n\nメモ `<!--` は注釈\nprofile のタグ: acme-ui ui-v\n", encoding="utf-8")
        proc = case.run()
        if proc.returncode != 0 or "作業中（`ui-v1` から変えた）" not in case.pages().get("profiles/acme-ui/index.md", ""):
            failures.append(f"インラインコードの <!-- の後ろの本物の宣言を読まない（A14）: {say(proc)}")
        for label, example in examples.items():
            (case.repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n\n例:\n\n{example}", encoding="utf-8")
            proc = case.run()
            if proc.returncode != 0 or "タグの系列が宣言されていない" not in case.pages().get("profiles/acme-ui/index.md", ""):
                failures.append(f"系列の宣言が無い（{label}の中の例だけ）ことを書かない: {say(proc)}")
    finally:
        case.close()
    return failures


SERIES_DECL = "profile のタグ: acme-ui ui-v"
SERIES_READ = {"acme-ui": "ui-v"}
# (名前, CLAUDE.md の本文, 期待)——Markdown で描くと見えない行の宣言は読まず、見える行の宣言は読む（#1687。描き方は CommonMark）
SERIES_CASES = [
    ("段落の途中で開くコメント", f"メモ <!--\n{SERIES_DECL}\n-->\n", {}),
    ("リストの項目で開くコメント", f"- <!--\n  {SERIES_DECL}\n  -->\n", {}),
    ("番号つきのリストの項目で開くコメント", f"1. <!--\n   {SERIES_DECL}\n   -->\n", {}),
    ("リストの項目のコメントが空行をまたぐ", f"- <!--\n\n  {SERIES_DECL}\n  -->\n", {}),
    ("閉じた後に同じ行で開き直すコメント", f"メモ <!-- a --> と <!--\n{SERIES_DECL}\n-->\n", {}),
    ("行頭のコメントが空行をまたぐ", f"<!--\n\n{SERIES_DECL}\n-->\n", {}),
    ("長さの揃わないバッククォートの後ろの <!--", f"メモ ``<!--` x\n{SERIES_DECL}\n-->\n", {}),
    ("段落の続きの 4 文字の字下げ", f"メモ <!--\n    続き\n{SERIES_DECL}\n-->\n", {}),
    # 2 パス目（#1687）: HTML のブロック（行頭・リストの項目の頭・引用の頭）の `<!--` は生のまま描かれ、ブラウザは `-->` までをコメントにする
    ("リストの項目が終わってもコメントは続く", f"- <!--\n\n{SERIES_DECL}\n-->\n", {}),
    ("引用の頭で開くコメント", f"> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("引用の中の段落で開くコメント（遅延の続き）", f"> メモ <!--\n{SERIES_DECL}\n-->\n", {}),
    ("引用の中の段落で開くコメントが > の行をまたぐ", f"> メモ <!--\n> 続き\n{SERIES_DECL}\n-->\n", {}),
    ("情報文字列にバッククォートのある柵もどきは段落を切らない", f"メモ <!--\n``` a`b\n{SERIES_DECL}\n-->\n", {}),
    # 狭いパスの指摘の直し（#1687）: 番号が 1 でないリストの項目・種類 7 の HTML のタグは段落を切らない
    ("番号が 2 のリストの項目は段落を切らない", f"メモ <!--\n2. x\n{SERIES_DECL}\n-->\n", {}),
    ("<span> の行は段落を切らない", f"メモ <!--\n<span>x</span>\n{SERIES_DECL}\n-->\n", {}),
    # 陽性対照: 同じ <!-- でも、描くと見える行の宣言は読む
    ("インラインコードの <!--（1 本）", f"メモ `<!--` は注釈\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("インラインコードの <!--（2 本）", f"メモ ``<!--`` は注釈\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("同じ行で閉じるコメント", f"メモ <!-- a -->\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の途中の <!-- が空行の前に閉じない", f"メモ <!-- x\n\n{SERIES_DECL}\n\n-->\n", SERIES_READ),
    ("段落の途中の <!-- がどこでも閉じない", f"メモ <!-- x\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の途中の <!-- の後ろで見出しが段落を切る", f"メモ <!--\n# 見出し\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("閉じの --> がバッククォートの中（行頭のコメント）", f"<!-- 閉じは `-->`\n{SERIES_DECL}\n", SERIES_READ),
    ("閉じの --> がバッククォートの中（段落の途中）", f"メモ <!-- 閉じは `-->`\n{SERIES_DECL}\n", SERIES_READ),
    ("字下げのコードの中の <!--", f"例:\n\n    <!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("エスケープした \\<!--", f"メモ \\<!-- は字面\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("空のコメント <!-->", f"メモ <!--> x\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("見出しの行の <!--", f"# 見出し <!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("setext の下線で段落が切れる", f"メモ <!--\n===\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("リストの項目で段落が切れる", f"メモ <!--\n- 項目\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("区切りの線（***）で段落が切れる", f"メモ <!--\n***\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<div> の行で段落が切れる", f"メモ <!--\n<div>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("1 行で閉じるコメントの後の字下げのコード", f"<!-- a -->\n    <!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("ブロックのコメントが閉じた後の字下げのコード", f"<!--\nx\n-->\n    <!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("段落の途中のコメントが閉じた次の行", f"メモ <!--\n-->\n{SERIES_DECL}\n", SERIES_READ),
    ("生の HTML のタグの属性の <!--", f"メモ <a title=\"<!--\">x</a>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("情報文字列にバッククォートのある柵もどきの後ろ", f"``` a`b\n{SERIES_DECL}\n", SERIES_READ),
    # #1721: 行をまたぐ生の HTML のタグ（段落の中は CommonMark、HTML のブロックの中はブラウザが読む）・空白入りのダッシュの区切りの線・種類 1 と 6 の HTML のブロックの始まり。
    # 期待は pandoc（-f commonmark）で描いた HTML で確かめた
    ("行をまたぐタグの属性の <!--（#1721 N2c）", f"メモ <a\ntitle=\"<!--\">\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("空白入りのダッシュの区切りの線（-- -）", f"メモ <!--\n-- -\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("空白入りのダッシュの区切りの線（--- -）", f"メモ <!--\n--- -\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<pre/> の行は段落を切らない", f"メモ <!--\n<pre/>\n{SERIES_DECL}\n-->\n", {}),
    ("行末で終わる <div の後ろの行はタグの中", f"メモ <!--\n<div\n{SERIES_DECL}\n-->\n", {}),
    ("行をまたぐタグを閉じた行の後ろで開くコメント", f"メモ <a\ntitle=\"x\"> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックのタグを閉じた行の後ろで開くコメント", f"<div\nx=\"1\"> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("段落の中で閉じない行をまたぐタグもどき", f"メモ <a\n{SERIES_DECL}\n", SERIES_READ),
    ("空行の後ろでは段落をまたぐタグにならない", f"メモ <a\n\ntitle=\"<!--\">\n{SERIES_DECL}\n-->\n", {}),
    ("</pre> の行は段落を切らない", f"メモ <!--\n</pre>\n{SERIES_DECL}\n-->\n", {}),
    ("<pre> の行で段落が切れる", f"メモ <!--\n<pre>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<div/> の行で段落が切れる", f"メモ <!--\n<div/>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("setext の下線（--）で段落が切れる", f"メモ <!--\n--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("先頭に 0 のある番号 1 のリストの項目で段落が切れる", f"メモ <!--\n01. x\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("大文字のタグの行で段落が切れる", f"メモ <!--\n<DIV>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("区切りの線（___）で段落が切れる", f"メモ <!--\n___\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<p> の行で段落が切れる", f"メモ <!--\n<p>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("閉じタグ </div> の行で段落が切れる", f"メモ <!--\n</div>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<hr/> の行で段落が切れる", f"メモ <!--\n<hr/>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<h2> の行で段落が切れる", f"メモ <!--\n<h2>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("3 文字の字下げの <div> の行で段落が切れる", f"メモ <!--\n   <div>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("4 文字の字下げの <div> の行は段落を切らない", f"メモ <!--\n    <div>\n{SERIES_DECL}\n-->\n", {}),
    ("引用の行で段落が切れる", f"メモ <!--\n> q\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("+ のリストの項目で段落が切れる", f"メモ <!--\n+ x\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("見出しの行の <!-- の後ろの字下げのコード", f"# 見出し <!--\n    <!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    # 1 パス目の指摘の直し（#1721）: HTML のブロックを始める行・タグを閉じた行の残りの <!-- は生のコメント、閉じないタグはブロックの終わりまで
    ("HTML のブロックのタグを閉じた行の後ろで開いて閉じないコメント", f"<div\n> <!--\n{SERIES_DECL}\n", {}),
    ("HTML のブロックを始める行で開いて空行をまたぐコメント", f"<div> <!--\n\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックを始める行のタグがブロックの中で閉じない", f"<h2\n<!--\n<a b=\"\n</div>\n{SERIES_DECL}\n", {}),
    ("HTML のブロックを始める行のタグの引用符の値が閉じない", f"<p\n<!--\n\" c=\">\n<h2\n{SERIES_DECL}\n", {}),
    ("HTML のブロックを始める行の閉じないタグは空行で終わる", f"<div\nfoo\n\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグが見出しの形の行で閉じた後ろのコメント", f"<div\n# x> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックのタグが字下げの行で閉じた後ろのコメント", f"<div\n    title=\"x\"> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックのタグを閉じる行の宣言の形", f"<div\n{SERIES_DECL}>\n", {}),
    ("引用の中で 2 度続けて行をまたぐタグ", f"> メモ <a\n> b=\"c\"> x <a\n> title=\"<!--\">\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("HTML のブロックのタグの引用符の値の中の >", f"<div title=\"a>b\nc\"> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックを始める行のコメントがリストの形の行をまたぐ", f"<div> <!--\n- item\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックを始める行の閉じないタグの属性が多い（読みが遅くならない）", "<div" + " a=\"b\"" * 16 + f"\n{SERIES_DECL}\n", {}),
    ("HTML のブロックのタグの属性の名前の後ろの閉じない引用符の値", f"<p\n\" c=\">\n{SERIES_DECL}\n", {}),
    ("HTML のブロックのタグを閉じた行は柵でない", f"<div\n```>\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグを <!-- の形の行で閉じた後ろの字下げの行", f"<div\n<!-- x>\n    <!--\n{SERIES_DECL}\n-->\n", {}),
    # 2 パス目の指摘の直し（#1721）: <script>・<style>・<textarea> の中身は文字・ブラウザの属性の名前と値・閉じタグは属性を持たない
    ("<textarea> の行の <!-- は文字", f"<textarea> <!--\n{SERIES_DECL}\n</textarea>\n", SERIES_READ),
    ("<style> の行の <!-- は文字（ブロックの後ろの宣言）", f"<style> <!--\n</style>\n{SERIES_DECL}\n", SERIES_READ),
    ("<script> の行の <!-- は文字（ブロックの後ろの宣言）", f"<script> <!--\n</script>\n{SERIES_DECL}\n", SERIES_READ),
    ("<pre> の行の <!-- はコメント", f"<pre> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("見出しの行の <a は後ろの行へまたがない", f"# 見出し <a\ntitle=\"<!--\">\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックのタグの閉じない一重引用符の値", f"<p a='x\n{SERIES_DECL}\n", {}),
    ("HTML のブロックのタグの名前の位置の = は値を始めない", f"<div =\"> x\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグの引用符の値の直後の = は値を始めない", f"<div a=\"x\"=\"> y\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグの名前は / で終わる", f"<div> <b/a=\"x> y\n{SERIES_DECL}\n\">\n", {}),
    ("段落の閉じタグもどきは属性を持たない", f"メモ </a\ntitle=\"<!--\">\n{SERIES_DECL}\n-->\n", {}),
    ("引用の中のタグを閉じた行の位置に引用の頭を足す", f"> メモ <a\n   > b=\"x`\"> <!-- `\n{SERIES_DECL}\n-->\n", {}),
    # 狭いパスの指摘の直し（#1721）: 中身が文字の HTML のブロック・ブラウザのタグの読み方の各分岐
    ("<iframe> の行の <!-- は文字（ブロックの後ろの宣言）", f"<iframe> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("<title> の行の <!-- は文字（ブロックの後ろの宣言）", f"<title> <!--\n</title>\n{SERIES_DECL}\n", SERIES_READ),
    ("<noframes> の行の <!-- は文字（ブロックの後ろの宣言）", f"<noframes> <!--\n</noframes>\n{SERIES_DECL}\n", SERIES_READ),
    ("3 文字の字下げの <textarea> の行の <!-- は文字", f"   <textarea> <!--\n</textarea>\n{SERIES_DECL}\n", SERIES_READ),
    ("大文字の <TEXTAREA> の行の <!-- は文字", f"<TEXTAREA> <!--\n</TEXTAREA>\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグの属性の名前と = の間の空白", f"<div a =\"x>\n{SERIES_DECL}\n", {}),
    ("HTML のブロックのタグの引用符の無い値は > で終わる", f"<p a=b> x\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックを閉じタグもどきで始めて行をまたぐ", f"<div>\n</p\n{SERIES_DECL}\n>\n", {}),
    ("HTML のブロックのタグのタブの後ろの属性", f"<p\ta=\">\"\n{SERIES_DECL}\n", {}),
    ("HTML のブロックのタグの属性の間の /", f"<div / =\"x>\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグの一重引用符の値の中の >", f"<p a='x> <!--'>\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックのタグの = と値の間の空白", f"<p a= \"x>\n{SERIES_DECL}\n", {}),
    ("行頭の <!-- で段落が切れる", f"メモ <!--\n<!-- a -->\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("行末で終わる大文字の <DIV の後ろの行はタグの中", f"メモ <!--\n<DIV\n{SERIES_DECL}\n-->\n", {}),
    ("HTML のブロックのタグは見出しの形の行をまたぐ", f"<div\n# x\n{SERIES_DECL}\n>\n", {}),
    ("引用の中の行をまたぐタグを閉じた行の後ろで開くコメント", f"> メモ <a\n> title=\"x\"> <!--\n> 続き\n{SERIES_DECL}\n-->\n", {}),
    # #1759: HTML のブロックを始める行の途中で開く中身が文字のタグの中の <!-- は文字（#1721 の後退。main の 4e2d6a4b は読んでいた）
    ("行の途中の <iframe> の中の <!-- は文字（#1759）", f"<div> <iframe> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("<p> の直後の <iframe> の中の <!-- は文字（#1759）", f"<p><iframe> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の <title> の中の <!-- は文字（#1759）", f"<div> <title> <!--\n</title>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の <noframes> の中の <!-- は文字（#1759）", f"<div> <noframes> <!--\n</noframes>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の <textarea> の中の <!-- は文字（#1759）", f"<div> <textarea> <!--\n</textarea>\n{SERIES_DECL}\n", SERIES_READ),
    ("<p> の直後の <script> の中の <!-- は文字（#1759）", f"<p><script> <!--\n</script>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の <style> の中の <!-- は文字（#1759）", f"<div> <style> <!--\n</style>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の大文字の <TITLE> の中の <!-- は文字（#1759）", f"<div> <TITLE> <!--\n</TITLE>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の属性つきの <iframe src=x> の中の <!-- は文字（#1759）", f"<div> <iframe src=x> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の <textarea> の中の --> の後ろの <!-- は文字（#1759）", f"<div> <textarea> a --> <!--\n</textarea>\n{SERIES_DECL}\n", SERIES_READ),
    ("行頭の大文字の <TITLE> の行の <!-- は文字（#1759）", f"<TITLE> <!--\n</TITLE>\n{SERIES_DECL}\n", SERIES_READ),
    ("行頭の属性つきの <iframe src=x> の行の <!-- は文字（#1759）", f"<iframe src=x> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("行頭の <textarea> の中の --> の後ろの <!-- は文字（#1759）", f"<textarea> a --> <!--\n</textarea>\n{SERIES_DECL}\n", SERIES_READ),
    ("閉じタグの名前が違えば中身が文字のまま（#1759）", f"<div> <iframe>x</iframex> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("/> で閉じた形の <iframe/> も中身が文字（#1759）", f"<div> <iframe/> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("タグを閉じた行の残りで開く <iframe> の中の <!-- は文字（#1759）", f"<div\nx=\"1\"> <iframe> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    # 開きのタグが行をまたぐ中身が文字のタグ（行頭でも行の途中でも、閉じタグまでは中身。#1759）
    ("行頭の行をまたぐ <iframe> の中の <!-- は文字（#1759）", f"<iframe title=\"a\nb\"> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("行頭の行をまたぐ <style> の中の <!-- は文字（#1759）", f"<style title=\"a\nb\"> <!--\n</style>\n{SERIES_DECL}\n", SERIES_READ),
    ("3 文字の字下げの行をまたぐ <title> の中の <!-- は文字（#1759）", f"   <title title=\"a\nb\"> <!--\n</title>\n{SERIES_DECL}\n", SERIES_READ),
    ("行頭の行をまたぐ大文字の <IFRAME> の中の <!-- は文字（#1759）", f"<IFRAME title=\"a\nb\"> <!--\n</IFRAME>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の行をまたぐ <iframe> の中の <!-- は文字（#1759）", f"<div> <iframe title=\"a\nb\"> <!--\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("行の途中の行をまたぐ <textarea> の属性の <!-- は開かない（#1759）", f"<div> <textarea\nx=\"<!--\">\n{SERIES_DECL}\n-->\n", SERIES_READ),
    # 1 パス目の指摘の直し（#1759）: 中身が文字のタグの中（閉じタグまで）の行は見えない（<textarea> の中は見える）・外来の要素の中の <title>・<style> は中身が文字でない
    ("同じ行で閉じない <iframe> の中の行は見えない（#1759）", f"<div> <iframe> <!--\n{SERIES_DECL}\n</iframe>\n", {}),
    ("同じ行で閉じない <style> の中の行は見えない（#1759）", f"<p><style> <!--\n{SERIES_DECL}\n</style>\n", {}),
    ("<!-- の無い <iframe> の中の行も見えない（#1759）", f"<div> <iframe> x\n{SERIES_DECL}\n</iframe>\n", {}),
    ("行末で開いた <iframe> の中の行は見えない（#1759）", f"<div> <iframe>\n{SERIES_DECL}\n</iframe>\n", {}),
    ("行頭の <script> の中の行は見えない（#1759）", f"<script>\n{SERIES_DECL}\n</script>\n", {}),
    ("HTML のブロックの中で閉じない <iframe> の後ろの行は見えない（#1759）", f"<div> <iframe> <!--\n{SERIES_DECL}\n", {}),
    ("<iframe> を閉じた行の後ろの <!-- はコメント（#1759）", f"<div> <iframe> <!--\nx\n</iframe> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("<iframe> を閉じた行の後ろの行は見える（#1759）", f"<div> <iframe> <!--\nx\n</iframe> y\n{SERIES_DECL}\n", SERIES_READ),
    ("同じ行で閉じない <textarea> の中の行は見える（#1759）", f"<div> <textarea> <!--\n{SERIES_DECL}\n</textarea>\n", SERIES_READ),
    ("行末で開いた <textarea> の中の行は見える（#1759）", f"<div> <textarea>\n{SERIES_DECL}\n</textarea>\n", SERIES_READ),
    ("<svg> の中の <title> の <!-- はコメント（#1759）", f"<div> <svg><title> <!--\n</title>\n{SERIES_DECL}\n-->\n", {}),
    ("<math> の中の <style> の <!-- はコメント（#1759）", f"<div> <math><style> <!--\n</style>\n{SERIES_DECL}\n-->\n", {}),
    ("大文字の <SVG> の中の <title> の <!-- はコメント（#1759）", f"<div> <SVG><title> <!--\n</title>\n{SERIES_DECL}\n-->\n", {}),
    ("<svg/> の後ろの <title> の中の <!-- は文字（#1759）", f"<div> <svg/><title> <!--\n</title>\n{SERIES_DECL}\n", SERIES_READ),
    ("</svg> で閉じた後ろの <title> の中の <!-- は文字（#1759）", f"<div> <svg></svg><title> <!--\n</title>\n{SERIES_DECL}\n", SERIES_READ),
    # 2 パス目の指摘の直し（#1759）: 中身が文字のタグの閉じタグは空行の後ろも探す・外来の要素は深さで数える
    ("空行の後ろも閉じない <iframe> の中（#1759）", f"<div> <iframe> <!--\n\n{SERIES_DECL}\n", {}),
    ("空行をまたいで閉じる <iframe> の中の宣言は見えない（#1759）", f"<div> <iframe> <!--\nx\n\n{SERIES_DECL}\n-->\n</iframe>\n", {}),
    ("空行の後ろで閉じた <iframe> の後ろの宣言は見える（#1759）", f"<div> <iframe> <!--\n\n</iframe>\n\n{SERIES_DECL}\n", SERIES_READ),
    ("空行の後ろの段落で閉じた <iframe> の後ろの <!-- は段落の読み方（#1759）", f"<div> <iframe> <!--\n\nx </iframe> <!--\n\n{SERIES_DECL}\n\n-->\n", SERIES_READ),
    ("入れ子の <svg/> の後ろも外側の <svg> の中（#1759）", f"<div> <svg><svg/><title> <!--\n</title>\n{SERIES_DECL}\n-->\n", {}),
    ("入れ子の </svg> の後ろも外側の <svg> の中（#1759）", f"<div> <svg><svg></svg><title> <!--\n</title>\n{SERIES_DECL}\n-->\n", {}),
    # 狭いパスの指摘の直し（#1759）: 空行の後ろで閉じた行の読み方はその行のブロックで決める・外来の要素は開いた名前で数える
    ("空行の後ろの HTML のブロックで閉じた <style> の後ろの <!-- はコメント（#1759）", f"<div> <style>\n\n<div> </style> <!--\n{SERIES_DECL}\n", {}),
    ("空行の後ろの HTML のブロックの続きの行で閉じた <style> の後ろの <!-- はコメント（#1759）", f"<div> <style>\n\n<div>\nfoo </style> <!--\n{SERIES_DECL}\n", {}),
    ("空行の後ろの段落で閉じた <style> の後ろの <!-- は段落の文字（#1759）", f"<div> <style>\n\n</style> <!--\n{SERIES_DECL}\n", SERIES_READ),
    ("<math> の中の </svg> は外来の要素を閉じない（#1759）", f"<div> <math> </svg> <title>\n\n{SERIES_DECL}\n", SERIES_READ),
    ("<math> を </math> で閉じた後ろの <title> は中身が文字（#1759）", f"<div> <math></math><title>\n\n{SERIES_DECL}\n", {}),
    # 陽性対照（#1759）: 中身が文字のタグを同じ行で閉じた後ろ・中身が文字でないタグ・閉じタグだけ・コメントの中の <iframe> の後ろの <!-- は生のコメント
    ("同じ行で閉じた <iframe> の後ろの <!-- はコメント（#1759）", f"<div> <iframe></iframe> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("<iframe> の中の <!-- の後ろで閉じてから開き直す <!-- はコメント（#1759）", f"<div> <iframe> <!-- </iframe> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("大文字と空白の閉じタグで閉じた <iframe> の後ろの <!-- はコメント（#1759）", f"<div> <iframe>x</IFRAME > <!--\n</iframe>\n{SERIES_DECL}\n-->\n", {}),
    ("名前の似た <iframex> の後ろの <!-- はコメント（#1759）", f"<div> <iframex> <!--\n</iframe>\n{SERIES_DECL}\n-->\n", {}),
    ("閉じタグ </iframe> だけの後ろの <!-- はコメント（#1759）", f"<div> </iframe> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("コメントの中の <iframe> の後ろで開く <!-- はコメント（#1759）", f"<div> <!-- <iframe> --> <!--\n{SERIES_DECL}\n-->\n", {}),
    # #1760（#1721 の A5 の穴）: <pre> は種類 1 の HTML のブロックを始めるが中身は文字でない——中の <!-- はコメントで、中の行は見える
    ("<pre> の行で開いて </pre> の後ろまで閉じないコメント（#1760）", f"<pre> <!--\n{SERIES_DECL}\n</pre>\n", {}),
    ("<pre> の中の行は見える（#1760）", f"<pre>\n{SERIES_DECL}\n</pre>\n", SERIES_READ),
    ("<pre> の行で閉じたコメントの後ろの行は見える（#1760）", f"<pre> <!-- -->\n{SERIES_DECL}\n</pre>\n", SERIES_READ),
    ("行の途中の <pre> の中の行は見える（#1760）", f"<div> <pre>\n{SERIES_DECL}\n</pre>\n", SERIES_READ),
    ("行をまたいで開く <style> の中の閉じない <!-- の後ろは読まない（#1759）", f"<div> <style\nx=\"1\"> <!--\n{SERIES_DECL}\n", {}),
    # #1786: 前の行で開いたままの <textarea> と外来の要素を次の行へ持ち越す（#1759 の後退 R1・R2）。期待はどれも pandoc（commonmark+raw_html）で描いた HTML を
    # ヘッドレスの Chrome で開き、宣言の文字が描かれるか（テキストノードの矩形・<textarea> の値）で決めた
    ("R1: 開いたままの <textarea> の後ろの行頭の <script> も中身（#1786）", f"<div> <textarea>\n<script>\n{SERIES_DECL}\n", SERIES_READ),
    ("R1: 行頭の <textarea> の後ろの行頭の <script> も中身（#1786）", f"<div>\n<textarea>\n<script>\n{SERIES_DECL}\n", SERIES_READ),
    ("開いたままの <textarea> の中は空行の後ろのコメントも文字（#1786）", f"<div> <textarea>\n\n<!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("開いたままの <textarea> の中は空行の後ろの柵も文字（#1786）", f"<div> <textarea>\n\n```\n{SERIES_DECL}\n```\n", SERIES_READ),
    ("段落の中で開く <textarea> の中の <!-- は文字（#1786）", f"text <textarea> <!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<textarea> を閉じた行の残りの <!-- はコメント（#1786）", f"<div> <textarea>\nx </textarea> <!--\n{SERIES_DECL}\n-->\n", {}),
    ("空行の後ろの段落で <textarea> を閉じた行の閉じない <!-- は段落の文字（#1786）", f"<div> <textarea>\n\nx </textarea> <!--\n{SERIES_DECL}\n", SERIES_READ),
    ("見出しで <textarea> を閉じた行の <svg> は見出しの終わりで閉じる（#1786）", f"text <textarea>\n# </textarea> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("行をまたいで開く <textarea> の属性の行は見えない（#1786）", f"<div> <textarea\n{SERIES_DECL}\nx>\n</textarea>\n", {}),
    # R2 の入力そのもの: 空行の後ろの段落の <p> は SVG の <title>（HTML に戻る入り口）の中に入り、描かれない——Issue の「ブラウザでは見える」は誤り（#1786）
    ("R2: 前の行の <svg> の中の <title> の後ろの段落は <title> の中（#1786）", f"<svg>\n<title> x\n\n{SERIES_DECL}\n", {}),
    ("R2: 行の途中の <svg> の中の <title> の後ろの段落も <title> の中（#1786）", f"<div> <svg>\n<title> x\n\n{SERIES_DECL}\n", {}),
    ("R2 の直し: 前の行の <svg> の中の <style> は中身が文字でない（#1786）", f"<svg>\n<style> x\n\n{SERIES_DECL}\n", SERIES_READ),
    ("R2 の直し: 行の途中の <svg> の中の <style> も中身が文字でない（#1786）", f"<div> <svg>\n<style> x\n\n{SERIES_DECL}\n", SERIES_READ),
    ("前の行の <svg> の中で閉じた <title> の後ろの段落は見える（#1786）", f"<svg>\n<title> x </title>\n\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の <svg> は段落を切る <title> の行で閉じる（#1786）", f"text <svg>\n<title> x\n\n{SERIES_DECL}\n", {}),
    ("<svg> の直下の文字は描かれない（#1786）", f"<svg>\n{SERIES_DECL}\n", {}),
    ("<svg> の <text> の中の文字は描かれる（#1786）", f"<div> <svg><text>\n{SERIES_DECL}\n</text></svg>\n", SERIES_READ),
    ("<math> の <mtext> の中の文字は描かれる（#1786）", f"<div> <math><mtext>\n{SERIES_DECL}\n</mtext></math>\n", SERIES_READ),
    ("<math> の中の <svg> の中の <mtext> も MathML（#1786）", f"<div> <math>\n<svg>\n<mtext>\n{SERIES_DECL}\n", SERIES_READ),
    ("<math> の中の <style> の後ろの文字は描かれない（#1786）", f"<math>\n<style> </textarea>\n{SERIES_DECL}\n", {}),
    ("<p> は前の行の外来の要素を閉じる（#1786）", f"<div> <svg>\n<p> <title> <!--\n</title>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("<p> で外来の要素を閉じた後ろの <iframe> は中身が文字（#1786）", f"<p><svg> <math>\n<p><iframe> </math>\n{SERIES_DECL}\n", {}),
    ("<foreignObject> の中の <style> は中身が文字（#1786）", f"<div> <svg><foreignObject> <style>\n{SERIES_DECL}\n</style>\n", {}),
    ("<svg> の <title> の中の <style> は中身が文字（#1786）", f"<div> <svg><title> <style>\n{SERIES_DECL}\n</style>\n", {}),
    ("空行の後ろの段落は外来の要素を閉じる（#1786）", f"<svg>\n\n{SERIES_DECL}\n", SERIES_READ),
    ("空行の後ろの段落も <title> の中は閉じない（#1786）", f"<div> <svg><title>\n\n{SERIES_DECL}\n", {}),
    ("空行の後ろの段落も <mi> の中は閉じず、描かれる（#1786）", f"<div> <math><mi>\n\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の閉じは外来の要素を閉じる（#1786）", f"text <style> </style> <math>\n\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックの後ろの HTML のブロックは外来の要素の中（#1786）", f"<div> <svg>\n\n<title> x\n\n{SERIES_DECL}\n", {}),
    ("リストの項目の中身の HTML のブロックの <svg> は項目の終わりで閉じる（#1786）", f"- <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <svg> の後ろのインラインコードは <svg> を閉じる（段落の中では外来の要素を数えない。#1786）", f"x <svg> `c`\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <svg> の後ろの強調も <svg> を閉じる（#1786）", f"x <svg> *a*\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <svg> の後ろの改行も <svg> を閉じる（#1786）", f"x <svg>  \n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <svg> の後ろの画像も <svg> を閉じる（#1786）", f"x <svg> ![i](y)\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックの中のバッククォートは <svg> を閉じない（#1786）", f"<div> <svg> `c`\n<style> x\n\n{SERIES_DECL}\n", SERIES_READ),
    ("1 行で閉じたコメントの HTML のブロックの後ろの行は新しいブロック（#1786）", f"<!-- a --> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("1 行で閉じた <?…?> の HTML のブロックの後ろの行も新しいブロック（#1786）", f"<?x ?> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("1 行で閉じた <!DOCTYPE> の HTML のブロックの後ろの行も新しいブロック（#1786）", f"<!DOCTYPE x> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("1 行で閉じた CDATA の HTML のブロックの後ろの行も新しいブロック（#1786）", f"<![CDATA[x]]> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("行をまたぐコメントの HTML のブロックの後ろの段落は HTML のブロックでない（#1786）", f"<!--\nx\n-->\nfoo <svg> `c`\n{SERIES_DECL}\n", SERIES_READ),
    ("引用の中身の HTML のブロックの <svg> は引用の終わりで閉じる（#1786）", f"> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("見出しの <svg> は見出しの終わりで閉じる（#1786）", f"# <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("閉じタグで終わった種類 1 の HTML のブロックの <svg> は次の段落で閉じる（#1786）", f"<script> </script> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <style> の中の <svg> は数えない（#1786）", f"text <style>\n<SVG>\ntext </style>\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <style> の後ろの <textarea> は開かない（#1786）", f"text <style> <textarea>\n<!--\n{SERIES_DECL}\n-->\n", {}),
    ("段落の中の <style> の続きの行の <textarea> も開かない（#1786）", f"text <style>\nx <textarea>\n<!--\n{SERIES_DECL}\n-->\n", {}),
    ("リストの項目の HTML のブロックの <svg> は空行の後ろで閉じる（#1786）", f"- <svg>\n\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ("リストの項目の HTML のブロックの字下げの続きは <svg> の中（#1786）", f"- <svg>\n  <style> x\n\n{SERIES_DECL}\n", SERIES_READ),
    # R4（#1759 の当て直しの試料の穴）: 外来の要素の閉じタグの大文字小文字・空白だけの行・積み上げの最後の同名
    ("閉じタグの大文字の </SVG> も <svg> を閉じる（#1786）", f"<div> <svg> </SVG> <title> <!--\n</title>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("大文字の <SVG> も小文字の </svg> で閉じる（#1786）", f"<div> <SVG> </svg> <title> <!--\n</title>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("空白だけの行の後ろで閉じた <iframe> の行は HTML のブロックの読み方（#1786）", f"<div> <iframe>\n  \n<div> </iframe> <!--\n{SERIES_DECL}\n", {}),
    ("タブだけの行の後ろで閉じた <iframe> の行も HTML のブロックの読み方（#1786）", f"<div> <iframe>\n\t\n<div> </iframe> <!--\n{SERIES_DECL}\n", {}),
    ("</svg> は <math> を越えて <svg> まで閉じる（#1786）", f"<div> <svg> <math> </svg> <title> <!--\n</title>\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("</svg> は積み上げの最後の <svg> だけを閉じる（#1786）", f"<div> <svg> <svg> </svg> <title> <!--\n</title>\n{SERIES_DECL}\n-->\n", {}),
    # 1 パス目の関門の指摘の直し（#1786）
    ("段落の中の <math> の後ろのインラインコードも <math> を閉じる（#1786）", f"text <math> `a`\n{SERIES_DECL}\n", SERIES_READ),
    ("SVG の <title> の中で開いた <textarea> の後ろの行は描かれない（#1786）", f"<svg>\n<title><textarea>\n{SERIES_DECL}\n", {}),
    ("行の途中の SVG の <title> の中で開いた <textarea> も描かれない（#1786）", f"<div> <svg><title><textarea>\n{SERIES_DECL}\n", {}),
    ("行をまたぐコメントを閉じた行の残りの <img> は外来の要素を閉じる（#1786）", f"<svg>\n<!--\n--><img>\n{SERIES_DECL}\n", SERIES_READ),
    ("行をまたぐコメントを閉じた行の残りの <text> は積む（#1786）", f"<svg>\n<!-- a\n--> <text>\n{SERIES_DECL}\n", SERIES_READ),
    ("空行をまたいで続いた種類 1 の HTML のブロックの後ろは新しいブロック（#1786）", f"<script>\nvar a;\n\n</script> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("種類 1 の HTML のブロックは空行をまたいで続く（#1786）", f"<pre><svg>\n<noframes>\n\n{SERIES_DECL}\n", {}),
    ("段落を切る HTML のブロックで <textarea> を閉じた行の残りは HTML のブロックの読み方（#1786）", f"x <textarea>\n<div></textarea> <!--\n{SERIES_DECL}\n", {}),
    ("段落を切る HTML のブロックで <textarea> を閉じた行の <script> は中身が文字（#1786）", f"x <textarea>\n<div></textarea> <script>\n{SERIES_DECL}\n", {}),
    ("見出しの中の <iframe> の後ろの HTML のブロックの <textarea> は開かない（#1786）", f"#<iframe>\n<TEXTAREA>\n<!--\n  {SERIES_DECL}\n", {}),
    ("属性つきの <font> は外来の要素を閉じる（#1786）", f"<svg>\n<font color=red>\n{SERIES_DECL}\n", SERIES_READ),
    # 2 パス目の関門の指摘の直し（#1786）
    ("段落の中の閉じない <!-- の後ろの <b> も外来の要素を閉じる（#1786）", f"x <svg> <!-- <b>\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の閉じない <!-- の後ろの </svg> も <svg> を閉じる（#1786）", f"x <svg> <!-- </svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("リストの項目の中身の見出しの <svg> は見出しの終わりで閉じる（#1786）", f"- # h <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("リストの項目の中身の柵の情報文字列は HTML でない（#1786）", f"- ~~~ <math>\n{SERIES_DECL}\n", SERIES_READ),
    ("段落の中の <xmp> の中の <math> は数えない（#1786）", f"<xmp> <math>\n{SERIES_DECL}\n", SERIES_READ),
    ("HTML のブロックの中の <xmp> の中の <math> も数えない（#1786）", f"<div> <xmp> <math>\n{SERIES_DECL}\n", SERIES_READ),
    ("リストの項目の中身の 1 行のコメントの HTML のブロックは項目で終わる（#1786）", f"- <!-- a --> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("引用の中身の HTML のブロックは字下げの行に続かない（#1786）", f"> <svg>\n  {SERIES_DECL}\n", SERIES_READ),
    ("段落は <!DOCTYPE> の HTML のブロックで切れる（#1786）", f"x <svg>\n<!DOCTYPE x>\n{SERIES_DECL}\n", SERIES_READ),
    ("種類 1 の <textarea> のブロックは空行をまたいで閉じた行で終わる（#1786）", f"<textarea> a\n\n</textarea> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("引用の中身の HTML のブロックの <!-- はコメント（#1786）", f"> <div> <!--\n<textarea>\n<!--\n  {SERIES_DECL}\n", {}),
    ("段落の中の閉じる側の無い * は強調でない（#1786）", f"x <svg> a*b\n{SERIES_DECL}\n", {}),
    ("段落の中の ]( の無い ![ は画像でない（#1786）", f"x <svg> ![\n{SERIES_DECL}\n", {}),
    # 狭いパスの指摘の直し（#1786）: <noembed>・<noscript> の中身は描かれない・<xmp>・<plaintext> は <textarea> と同じに見える文字を持ち越す
    ("<noembed> の中の <math> は数える（中身は描かれない。#1786）", f"<noembed> <math>\n{SERIES_DECL}\n", {}),
    ("<noscript> の後ろの行の <math> も数える（#1786）", f"<noscript>\n<math>\n{SERIES_DECL}\n", {}),
    ("<xmp> の中のリストの項目の <title> は文字（#1786）", f"x<xmp>\n- <title>\n{SERIES_DECL}\n", SERIES_READ),
    ("<plaintext> の中の柵も文字（#1786）", f"<plaintext> <textarea> \n``` \n{SERIES_DECL}\n", SERIES_READ),
    ("<plaintext> は閉じタグでも閉じない（#1786）", f"<plaintext> x </plaintext> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("持ち越した <plaintext> も閉じタグで閉じない（#1786）", f"<plaintext>\nx </plaintext> <svg>\n{SERIES_DECL}\n", SERIES_READ),
    ("<plaintext> の中の <math> も文字（#1786）", f"<plaintext> <math>\n{SERIES_DECL}\n", SERIES_READ),
    ("大文字の <XMP> の中の <math> も文字（#1786）", f"<XMP> <math>\n{SERIES_DECL}\n", SERIES_READ),
    ("<xmp> の中は空行の後ろのコメントも文字（#1786）", f"x <xmp>\n\n<!--\n{SERIES_DECL}\n-->\n", SERIES_READ),
    ("同じ行で閉じた <xmp> の後ろの <svg> は数える（#1786）", f"<xmp>a</xmp> <svg>\n{SERIES_DECL}\n", {}),
    ("語の中の _ は強調を開かない（#1786）", f"x <svg> snake_case_name\n{SERIES_DECL}\n", {}),
    ("空白の後ろの * は強調を閉じない（#1786）", f"x <svg> *a *\n{SERIES_DECL}\n", {}),
    ("( の無い ![a] は画像でない（#1786）", f"x <svg> ![a]\n{SERIES_DECL}\n", {}),
    # #1800: <noembed>・<noscript>・<template> の中は閉じタグまで描かれない（RF1・F7）・リンク先の <…> はタグでない（F5）・RF2 の試料の穴（試料の期待はブラウザの oracle で確かめた）
    ('<noembed> の中の <xmp>・<!-- を開かず、中の行は描かれない（RF1。#1800）', f'<noembed>\n<xmp>\n<!--\n{SERIES_DECL}\n', {}),
    ('<noembed> の中の <svg> は数えず、閉じた後ろの行は読む（RF1。#1800）', f'<noembed> <svg>\n</noembed>\n{SERIES_DECL}\n', SERIES_READ),
    ('<noscript> の中の <xmp>・<!-- を開かず、中の行は描かれない（RF1。#1800）', f'<noscript>\n<xmp>\n<!--\n{SERIES_DECL}\n', {}),
    ('<noscript> の中の <svg> は数えず、閉じた後ろの行は読む（RF1。#1800）', f'<noscript> <svg>\n</noscript>\n{SERIES_DECL}\n', SERIES_READ),
    ('<template> の中の <textarea>・<noframes> を開かず、中の行は描かれない（F7。#1800）', f'<template> <textarea>\n<noframes>\n{SERIES_DECL}\n', {}),
    ('HTML のブロックの中の <noembed> の中の行も描かれない（#1800）', f'<div> <noembed>\n{SERIES_DECL}\n', {}),
    ('HTML のブロックの中で同じ行で閉じた <noembed> の後ろの <svg> は数える（#1800）', f'<div> <noembed> x </noembed> <svg>\n{SERIES_DECL}\n', {}),
    ('HTML のブロックの中の同じ行の <noembed> の中の <svg> は数えない（#1800）', f'<div> <noembed> <svg> </noembed>\n{SERIES_DECL}\n', SERIES_READ),
    ('段落の中の同じ行の <noembed> の中の <svg> は数えない（#1800）', f'x <noembed> <svg> </noembed>\n{SERIES_DECL}\n', SERIES_READ),
    ('大文字の <NOEMBED> の中も描かれない（#1800）', f'x <NOEMBED>\n{SERIES_DECL}\n', {}),
    ('<noembedx> は描かれない範囲を開かない（#1800）', f'x <noembedx>\n{SERIES_DECL}\n', SERIES_READ),
    ('閉じた <template> の後ろの行は読む（#1800）', f'x <template>\n</template>\n{SERIES_DECL}\n', SERIES_READ),
    ('<template> の中は空行の後ろも描かれない（#1800）', f'x <template>\n\n{SERIES_DECL}\n', {}),
    ('リンク先の <svg> はタグでない（F5。#1800）', f'[a](<svg>)\n{SERIES_DECL}\n', SERIES_READ),
    ('画像のリンク先の <svg> もタグでない（#1800）', f'![i](<svg>)\n{SERIES_DECL}\n', SERIES_READ),
    ('題つきのリンクのリンク先の <svg> もタグでない（#1800）', f'[a](<svg> "t")\n{SERIES_DECL}\n', SERIES_READ),
    ('題の無いリンク先の後ろに空白を置いた ](<svg> ) もリンク（CommonMark。pandoc 3.11 はリンクと読まない。#1800）', f'[a](<svg> )\n{SERIES_DECL}\n', SERIES_READ),
    ('[ の無い ](<svg>) はリンクでない（#1800）', f'x ](<svg>)\n{SERIES_DECL}\n', {}),
    ('HTML のブロックの中の [a](<svg>) はリンクでない（#1800）', f'<div> [a](<svg>)\n{SERIES_DECL}\n', {}),
    ('</xmpx> は <xmp> を閉じない（RF2。#1800）', f'x <xmp> </xmpx> <svg>\n{SERIES_DECL}\n', SERIES_READ),
    ('持ち越した <xmp> も </xmpx> では閉じない（RF2。#1800）', f'x <xmp>\n</xmpx> <svg>\n{SERIES_DECL}\n', SERIES_READ),
    ('大文字の </XMP> も <xmp> を閉じる（RF2。#1800）', f'x <xmp> </XMP> <svg>\n{SERIES_DECL}\n', {}),
    ('持ち越した <xmp> も大文字の </XMP> で閉じる（RF2。#1800）', f'x <xmp>\n</XMP> <svg>\n{SERIES_DECL}\n', {}),
    ('大文字の <PLAINTEXT> も閉じタグで閉じない（RF2。#1800）', f'x <PLAINTEXT> </plaintext> <svg>\n{SERIES_DECL}\n', SERIES_READ),
    ('HTML のブロックの中の大文字の <PLAINTEXT> も閉じタグで閉じない（RF2。#1800）', f'<div> <PLAINTEXT> </plaintext> <svg>\n{SERIES_DECL}\n', SERIES_READ),
    ('持ち越した大文字の <PLAINTEXT> も閉じタグで閉じない（RF2。#1800）', f'x <PLAINTEXT>\n</plaintext> <svg>\n{SERIES_DECL}\n', SERIES_READ),
    ('同じ行で閉じた後に開き直した <xmp> を持ち越す（RF2。#1800）', f'x <xmp> a </xmp> <xmp>\n<!--\n{SERIES_DECL}\n', SERIES_READ),
    ('持ち越した <xmp> を閉じた行で開き直した <xmp> を持ち越す（RF2。#1800）', f'x <xmp>\n</xmp> <xmp>\n<!--\n{SERIES_DECL}\n', SERIES_READ),
    ('段落の中の <script> の中の行は描かれない（#1800）', f"x <script>\n{SERIES_DECL}\n", {}),
    ('段落の中の <title> の中は空行の後ろも描かれない（#1800）', f"x <title>\n\n{SERIES_DECL}\n", {}),
    ('段落の中の <iframe> を閉じた後ろの行は読む（#1800）', f"x <iframe>\n</iframe>\n{SERIES_DECL}\n", SERIES_READ),
    ('見出しの中の <style> の中の行も描かれない（#1800）', f"# <style>\n{SERIES_DECL}\n", {}),
    ('コメントを閉じた行の残りで開いた <script> の中の行も描かれない（#1800）', f"x <!-- a\n--> <script>\n{SERIES_DECL}\n", {}),
    ('コメントを閉じた行の残りで開いた <script> を閉じた後ろの行は読む（#1800）', f"x <!-- a\n--> <script>\n</script>\n{SERIES_DECL}\n", SERIES_READ),
    ('エスケープした \\[ の後ろの ](<svg>) はリンクでない（#1800）', f"\\[a](<svg>)\n{SERIES_DECL}\n", {}),
    ('コードの中の [ の後ろの ](<svg>) はリンクでない（#1800）', f"`[` ](<svg>)\n{SERIES_DECL}\n", {}),
    ('閉じた [x] の後ろの ](<svg>) はリンクでない（#1800）', f"[x] y ](<svg>)\n{SERIES_DECL}\n", {}),
    ('閉じたリンクの後ろの ](<svg>) はリンクでない（#1800）', f"[a](b) ](<svg>)\n{SERIES_DECL}\n", {}),
    ('タグの属性の中の [ の後ろの ](<svg>) はリンクでない（#1800）', f"x <span title=\"[\">](<svg>)\n{SERIES_DECL}\n", {}),
    ('入れ子の角括弧のリンクのリンク先もタグでない（#1800）', f"[[a]](<svg>)\n{SERIES_DECL}\n", SERIES_READ),
    ("引用符 ' の題のリンクのリンク先もタグでない（#1800）", f"[a](<svg> 't')\n{SERIES_DECL}\n", SERIES_READ),
    ('括弧の題のリンクのリンク先もタグでない（#1800）', f"[a](<svg> (t))\n{SERIES_DECL}\n", SERIES_READ),
    ('リンクの中のリンクの外側の ](<svg>) はリンクでない（#1800）', f"[[a](b)](<svg>)\n{SERIES_DECL}\n", {}),
    ('中でリンクを作った [ の後ろの ](<svg>) はリンクでない（#1800）', f"[a [b](c) d](<svg>)\n{SERIES_DECL}\n", {}),
    ('自動リンクの中の [ は数えない（#1800）', f"<http://x[>](<svg>)\n{SERIES_DECL}\n", {}),
    ('画像の中のリンクは画像の [ を無効にしない（#1800）', f"![[a](b)](<svg>)\n{SERIES_DECL}\n", SERIES_READ),
    ('裸のリンク先の中の <svg> もタグでない（#1800）', f"[a](x<svg>)\n{SERIES_DECL}\n", SERIES_READ),
    ('題の中の <svg> もタグでない（#1800）', f"[a](x \"<svg>\")\n{SERIES_DECL}\n", SERIES_READ),
    ('文字のままの <!-- の後ろで開いた <textarea> の中の行を読む（#1800）', f"x <svg><title><textarea>\n</textarea></title></svg>\n\nx <!-- <textarea>\n{SERIES_DECL}\n", SERIES_READ),
]


def s_series(script: str | None = None) -> list[str]:
    """`Site.series()` を本文ごとに直に呼ぶ（#1687。頁を作る経路は s_profiles が見る）。"""
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / TARGET
        path.write_text(script if script is not None else (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8"), encoding="utf-8")
        module = load(path, "build_site_series")
        for label, body, expected in SERIES_CASES:
            (Path(tmp) / "CLAUDE.md").write_text(body, encoding="utf-8")
            got = module.Site.series(types.SimpleNamespace(src_root=Path(tmp)))
            if got != expected:
                failures.append(f"{label}: {got}（期待 {expected}）")
    return failures


def s_codes(script: str | None = None) -> list[str]:
    """終了コード（1・2・4）。"""
    failures = []
    bad = v1_files(CMP=T.csv_of(T.CMP_HEAD, ["CMP-001,Button,ボタン,ボタン,操作を起こす,主操作,画面の移動,Q-999"]))
    case = Case(script, bad)
    try:
        proc = case.run()
        if proc.returncode != 1 or (case.repo / "build").exists():
            failures.append(f"検査の違反で 1 でないか、書いた: {say(proc)}")
        proc = case.run("--at", "no-such-tag")
        if proc.returncode != 2:
            failures.append(f"解決できない参照で 2 でない: {say(proc)}")
        env = dict(case.env)
        shutil.rmtree(case.plugins / "spec-loop")
        proc = case.run()
        if proc.returncode != 4:
            failures.append(f"spec-loop が無くて 4 でない: {say(proc)}")
    finally:
        case.close()
    case = Case(script, v1_files(), line=False)
    try:
        proc = case.run()
        if proc.returncode != 2:
            failures.append(f"正本のディレクトリの名前が CLAUDE.md の行と違って 2 でない: {say(proc)}")
    finally:
        case.close()
    return failures


FAKE_MKDOCS = '''
import os
class File:
    def __init__(self, path, src_dir, dest_dir, use_directory_urls):
        self.src_uri = path
        self.abs_src_path = os.path.join(src_dir, path) if src_dir else None
        self.abs_dest_path = os.path.join(dest_dir, path[:-3] + ".html" if path.endswith(".md") else path)
    @classmethod
    def generated(cls, config, src_uri, content=None, **kw):
        f = cls(src_uri, "", config["site_dir"], config["use_directory_urls"])
        f.content = content
        return f
'''

DRIVER = r'''
import importlib.util, json, logging, os, sys
sys.path.insert(0, sys.argv[1])
sys.dont_write_bytecode = True
class Files(list):
    def get_file_from_path(self, path):
        return next((f for f in self if f.src_uri == path), None)
from mkdocs.structure.files import File
warnings = []
class H(logging.Handler):
    def emit(self, record):
        if record.levelno >= logging.WARNING:
            warnings.append(record.getMessage())
logging.getLogger("mkdocs").addHandler(H())
logging.getLogger("mkdocs").setLevel(logging.INFO)
spec = importlib.util.spec_from_file_location("hook", sys.argv[2])
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
root = sys.argv[3]
config = {"config_file_path": os.path.join(root, "mkdocs.yml"), "docs_dir": os.path.join(root, "docs"), "site_dir": os.path.join(root, "site"),
          "use_directory_urls": False}
files = Files([File(p, os.path.join(root, "docs"), config["site_dir"], False) for p in sys.argv[5:]])
if hasattr(hook, "on_startup"):
    hook.on_startup(command=sys.argv[4], dirty=False)
    out = hook.on_files(files, config=config)
else:
    out = hook.on_files(files, config=config, command=sys.argv[4])
print(json.dumps({"added": [f.src_uri for f in out if f.src_uri.startswith("design-system/")],
                  "notice": [getattr(f, "content", None) for f in out if getattr(f, "content", None)], "warnings": warnings}, ensure_ascii=False))
'''


def drive(case: Case, hook: Path, command: str, extra_env: dict[str, str], guide_files: tuple[str, ...] = ()) -> dict:
    fake = case.tmp / "fake"
    (fake / "mkdocs" / "structure").mkdir(parents=True, exist_ok=True)
    for init in (fake / "mkdocs" / "__init__.py", fake / "mkdocs" / "structure" / "__init__.py"):
        init.write_text("", encoding="utf-8")
    (fake / "mkdocs" / "structure" / "files.py").write_text(FAKE_MKDOCS, encoding="utf-8")
    (case.tmp / "driver.py").write_text(DRIVER, encoding="utf-8")
    env = {**case.env, "DESIGN_SYSTEM_SPEC_LOOP": str(case.plugins / "spec-loop"), **extra_env}
    proc = subprocess.run([sys.executable, "-I", str(case.tmp / "driver.py"), str(fake), str(hook), str(case.repo), command, *guide_files],
                          capture_output=True, text=True, env=env, timeout=240)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": say(proc)}


def s_hook(script: str | None = None) -> list[str]:
    """フックの差し込み・既定は非公開・ぶつかり・見つからない（A8）。"""
    failures = []
    case = Case(script, {**v1_files(), **v2_changes()})
    try:
        body = case.plugins / "design-system" / "scripts" / TARGET
        got = drive(case, body, "build", {})
        if "design-system/index.md" not in got.get("added", []) or "design-system/kit/kit.js" not in got.get("added", []) or got.get("warnings"):
            failures.append(f"build で差し込まない: {got}")
        got = drive(case, body, "serve", {})
        if "design-system/tokens.md" not in got.get("added", []):
            failures.append(f"serve で差し込まない: {got}")
        got = drive(case, body, "gh-deploy", {})
        if got.get("added") != [] or "error" in got:
            failures.append(f"gh-deploy で差し込んだ（既定は非公開）: {got}")
        got = drive(case, body, "gh-deploy", {"DESIGN_SYSTEM_PAGES": "public"})
        if "design-system/index.md" not in got.get("added", []):
            failures.append(f"DESIGN_SYSTEM_PAGES=public の gh-deploy で差し込まない: {got}")
        got = drive(case, body, "build", {"DESIGN_SYSTEM_PAGES": "off"})
        if got.get("added") != [] or "error" in got:
            failures.append(f"DESIGN_SYSTEM_PAGES=off で差し込んだ: {got}")
        got = drive(case, body, "build", {}, ("design-system/index.md",))
        if got.get("added") != ["design-system/index.md"] or not got.get("warnings"):
            failures.append(f"ガイドのファイルとぶつかっても差し込んだか、警告しない: {got}")
        thin = TEMPLATE
        got = drive(case, thin, "build", {"DESIGN_SYSTEM_PLUGIN": str(case.plugins / "design-system")})
        if "design-system/index.md" not in got.get("added", []):
            failures.append(f"薄いフックが本体に渡さない: {got}")
        got = drive(case, thin, "gh-deploy", {"DESIGN_SYSTEM_PLUGIN": str(case.plugins / "design-system")})
        if got.get("added") != []:
            failures.append(f"薄いフックが gh-deploy の命令を本体に渡さない: {got}")
        got = drive(case, thin, "build", {"DESIGN_SYSTEM_PLUGIN": str(case.plugins / "spec-loop")})
        if got.get("added") != [] or not any("design-system のプラグインの根でない" in w for w in got.get("warnings", [])):
            failures.append(f"薄いフックが design-system でない根を名指されて警告しない: {got}")
        case.put({V2 + "components.csv": T.CMP_HEAD + "CMP-001,Button,ボタン,ボタン,操作を起こす,主操作,画面の移動,Q-999\n"})
        got = drive(case, body, "build", {})
        if not got.get("warnings") or not got.get("notice"):
            failures.append(f"作れないときに警告と注意書きの頁を出さない: {got}")
    finally:
        case.close()
    return failures


def s_anchors(script: str | None = None) -> list[str]:
    """id の照合（A9 の CI の部分）。"""
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / TARGET
        path.write_text(script if script is not None else (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8"), encoding="utf-8")
        mod = load(path, "build_site_anchors")
    checks = [("p の UI-001", "docs/guide/ui.md#確認ダイアログ", "guide/ui.md", "確認ダイアログ"),
              ("p の UI-002", "docs/guide/ui.md#%E7%A2%BA%E8%AA%8D", "guide/ui.md", "%E7%A2%BA%E8%AA%8D")]
    github = '<h2 id="確認ダイアログ">確認ダイアログ</h2><h2 id="確認">確認</h2>'
    default = '<h2 id="_1">確認ダイアログ</h2><h2 id="_2">確認</h2>'
    if mod.missing_anchors(checks, {"guide/ui.md": github}):
        failures.append("GitHub と同じ id の頁で警告した")
    problems = mod.missing_anchors(checks, {"guide/ui.md": default})
    if len(problems) != 2 or "slugify" not in problems[0]:
        failures.append(f"既定の slugify の id の頁で警告しない（陽性対照）: {problems}")
    if len(mod.missing_anchors(checks, {"guide/ui.md": None})) != 2:
        failures.append("頁が無いのに警告しない")
    return failures


def section(text: str, heading: str) -> str:
    at = text.find(heading)
    if at < 0:
        return ""
    rest = text[at + len(heading):]
    end = re.search(r"^## ", rest, re.MULTILINE)
    return rest[:end.start()] if end else rest


def copy_failures(text: str) -> list[str]:
    failures = []
    mod = load(PLUGIN / "scripts" / TARGET, "build_site_copies")
    hook = load(TEMPLATE, "design_system_pages_copies")
    values = {"SITE_DIR": mod.SITE_DIR, "WORK_DIR": mod.WORK_DIR, "SITE_MARKER": mod.SITE_MARKER, "ENV_PAGES": mod.ENV_PAGES, "ENV_AT": mod.ENV_AT,
              "TAG_SERIES_KEY": mod.TAG_SERIES_KEY, "PAGES_OFF": mod.PAGES_OFF, "PAGES_PUBLIC": mod.PAGES_PUBLIC, "ENV(フック)": hook.ENV,
              "IMPL(フック)": hook.IMPL, "INDEX": mod.INDEX_PAGE, "TOKENS": mod.TOKENS_PAGE, "COMPONENTS": mod.COMPONENTS_PAGE, "PATTERNS": mod.PATTERNS_PAGE,
              "RULES": mod.RULES_PAGE, "CHANGES": mod.CHANGES_PAGE, "QA": mod.QA_PAGE, "PROFILES": mod.PROFILES_DIR, "COMPONENT_DIR": mod.COMPONENT_DIR + "/<部品ID>.md",
              "PATTERN_DIR": mod.PATTERN_DIR + "/<パターンID>.md", "DEPLOY": mod.DEPLOY_COMMANDS[0], "UNREFLECTED": mod.UNREFLECTED_MARK}
    for label, value in values.items():
        if f"`{value}`" not in text and f"`{value}/`" not in text and f"`mkdocs {value}`" not in text:
            failures.append(f"原本の「ドキュメントのサイト」に {label} の `{value}` が無い（写しがずれた）")
    if f"`{mod.RELEASE_TAG.format('<n>')}`" not in text or f"`{mod.CHANGED_MARK} v<n> で変更`" not in text:
        failures.append("原本に release-v<n> か変更の印が無い")
    if hook.NAME != "design-system" or hook.IMPL != f"scripts/{TARGET}":
        failures.append("薄いフックの名前か本体の場所が違う")
    return failures


def test_copies() -> list[str]:
    """本体と薄いフックの定数が `references/outputs.md` の「ドキュメントのサイト」と一致する（A13）。本体にデプロイ・送信が無い（A8）。"""
    text = section(OUTPUTS_MD.read_text(encoding="utf-8"), "## ドキュメントのサイト")
    failures = copy_failures(text)
    mod = load(PLUGIN / "scripts" / TARGET, "build_site_copies2")
    if not copy_failures(text.replace(f"`{mod.SITE_MARKER}`", "")):
        failures.append("陽性対照: 原本から印の名前を消しても突き合わせが落ちない")
    for path in (PLUGIN / "scripts" / TARGET, TEMPLATE):
        source = path.read_text(encoding="utf-8")
        for word in ("urllib.request", "http.client", "import socket", "ghp_import", "ghp-import", '"push"', "gh_deploy"):
            if word in source:
                failures.append(f"{path.name} がデプロイ・送信の手段 {word} を持つ")
    return failures


# ---- 手元の本物の MkDocs

MKDOCS_YML = """site_name: ガイド
use_directory_urls: false
theme:
  name: mkdocs
plugins:
  - search
{slug}hooks:
  - hooks/design_system_pages.py
"""
SLUG = "markdown_extensions:\n  - toc:\n      slugify: !!python/object/apply:pymdownx.slugs.slugify {kwds: {case: lower}}\n"


def relative_refs(site: Path, pages: list[Path]) -> list[str]:
    broken = []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        for ref in re.findall(r'(?:href|src)="([^"#?]+)', text):
            if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", ref) or ref.startswith("/"):
                continue
            target = (page.parent / ref).resolve()
            if not target.exists() or site.resolve() not in [target, *target.parents]:
                broken.append(f"{page.relative_to(site)} → {ref}")
    return broken


def real_mkdocs(mkdocs: str) -> int:
    failures = []
    case = Case(None, {**v1_files(), **v2_changes()})
    try:
        case.put({"docs/index.md": "# ガイド\n\n[デザインシステム](design-system/index.md)\n",
                  "docs/guide/ui.md": "# 画面\n\n## 確認ダイアログ\n\n消す前。\n\n## Button の使い方\n\n主操作。\n",
                  "spec-profile/acme-ui/profile.csv": "層,形式の版,ファイル,重ねる先\n画面,1,screens.csv,web-spa\n",
                  "spec-profile/acme-ui/screens.csv": "ID,要約,リンク\nUI-001,確認,docs/guide/ui.md#確認ダイアログ\nUI-002,ボタン,docs/guide/ui.md#button-の使い方\n"},
                 base=case.repo)
        (case.repo / "hooks").mkdir()
        shutil.copy(TEMPLATE, case.repo / "hooks" / TEMPLATE.name)
        env = {**case.env, "DESIGN_SYSTEM_PLUGIN": str(case.plugins / "design-system"), "DESIGN_SYSTEM_SPEC_LOOP": str(case.plugins / "spec-loop")}
        out_index = subprocess.run([sys.executable, "-I", str(case.plugins / "design-system" / "scripts" / "build-outputs.py"), str(case.canon)],
                                   capture_output=True, text=True, env=env, timeout=240)
        if out_index.returncode != 0:
            failures.append(f"索引を作れない: {say(out_index)}")
        for slug, expect in ((SLUG, 0), ("", 1)):
            (case.repo / "mkdocs.yml").write_text(MKDOCS_YML.format(slug=slug), encoding="utf-8")
            proc = subprocess.run([mkdocs, "build", "--strict"], cwd=case.repo, capture_output=True, text=True, env=env, timeout=600)
            log = proc.stdout + proc.stderr
            label = "pymdownx の slugify" if slug else "既定の slugify"
            if (proc.returncode == 0) != (expect == 0):
                failures.append(f"{label}: mkdocs build --strict の終了 {proc.returncode}（期待 {'0' if expect == 0 else '非 0'}）: {log[-800:]}")
                continue
            if expect:
                if "確認ダイアログ" not in log or "slugify" not in log:
                    failures.append(f"{label}: 落ちた理由が見出しの id の食い違いでない: {log[-800:]}")
                print(f"  --mkdocs: {label} は落ちた（陽性対照）")
                continue
            site = case.repo / "site"
            pages = sorted((site / "design-system").rglob("*.html"))
            if len(pages) < 9:
                failures.append(f"{label}: 差し込んだ頁が足りない（{len(pages)}）")
            broken = relative_refs(site, pages)
            if broken:
                failures.append(f"{label}: file:// で辿れない相対の参照: {broken[:5]}")
            tokens = (site / "design-system" / "tokens.html").read_text(encoding="utf-8")
            if "#0044ee" not in tokens:
                failures.append(f"{label}: トークンの頁に表の値が無い")
            print(f"  --mkdocs: {label} で通った（頁 {len(pages)}・相対の参照の切れ {len(broken)}）")
    finally:
        case.close()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: 本物の mkdocs build --strict（手元）")
    return 0


# ---- 変異

SCENARIOS = {"basic": s_basic, "three": s_three, "changes": s_changes, "at": s_at, "protect": s_protect, "profiles": s_profiles,
             "series": s_series, "codes": s_codes, "hook": s_hook, "anchors": s_anchors}
MUTATIONS = [
    ("変えた行に印を付けない", "        if status:\n            basis =", "        if False:\n            basis =", ["basic"]),
    ("v1 だけでも印を付ける", "        latest = self.diffs[self.n] if self.n > 1 else None", "        latest = self.diffs[self.n]", ["basic"]),
    ("未決定のセルに ⚠️ を付けない", "        return f\"{UNDECIDED_MARK} {out}\" if marked else out", "        return out", ["basic"]),
    ("D- の番号を外さない", "        if not self.internal_re.search(text):\n            return text.strip()", "        if True:\n            return text.strip()", ["basic"]),
    ("未反映を付けない", "        if late:\n", "        if False:\n", ["basic"]),
    ("--at でも作業ツリーから作る", "            src_root, at_info = tmp, (at, sha)", "            src_root, at_info = root, (at, sha)", ["at"]),
    ("リリースのタグを見ない", "        if proc.returncode == 0:\n            return True", "        if False:\n            return True", ["three"]),
    ("変更履歴に削除を出さない", "                for c in changes:\n                    text", "                for c in [c for c in changes if c.status != self.dv.REMOVED]:\n                    text", ["changes"]),
    ("印の無いディレクトリに書く", "        if any(out.iterdir()) and not (out / SITE_MARKER).is_file():", "        if False:", ["protect"]),
    ("gh-deploy でも差し込む", "    if command in DEPLOY_COMMANDS and switch != PAGES_PUBLIC:", "    if False:", ["hook"]),
    ("off でも差し込む", "    if switch == PAGES_OFF:", "    if False:", ["hook"]),
    ("ぶつかっても差し込む", "    if taken:\n", "    if False:\n", ["hook"]),
    ("系列のタグから変えたかを見ない", "        return f\"作業中（`{tag}` から変えた）\" if changed else f\"`{tag}` の時点\"", "        return f\"`{tag}` の時点\"", ["profiles"]),
    ("切れたリンクに印を付けない", "        if broken:\n            return", "        if False:\n            return", ["profiles"]),
    ("見出しの id を照らさない", "        if anchor and not ({anchor, unquote(anchor)} & html_ids(page)):", "        if False:", ["anchors"]),
    ("--at でも作業ツリーの CLAUDE.md で名前を決める", "                name = vm.canon_dir(src_root)  # その時点", "                name = vm.canon_dir(root)  # その時点", ["at"]),
    ("profile の頁で D- を外さない", "                body.append([esc(self.clean(rid)), esc(self.clean(row[1]))", "                body.append([esc(rid), esc(row[1])", ["profiles"]),
    ("フェンスの中の宣言を読む", "                continue  # コードフェンスの中の例は宣言でない", "                pass  # コードフェンスの中の例は宣言でない", ["profiles"]),
    ("入口の題で D- を外さない", "        lines = self.head(f\"{esc(self.clean(self.display))} のデザインシステム\")", "        lines = self.head(f\"{esc(self.display)} のデザインシステム\")", ["profiles"]),
    ("見本のラベルで D- を外さない", "        label = self.clean(component.get(\"表示名\", \"\")) or name", "        label = component.get(\"表示名\", \"\").strip() or name", ["profiles"]),
    ("profile の入口の表で D- を外さない", "f\"[{esc(self.clean(layer))}]({rel(sub, page)})\"", "f\"[{esc(layer)}]({rel(sub, page)})\"", ["profiles"]),
    ("柵の長さを見ない", "and len(close.group(1)) >= fence[1] and not close.group(2).strip():", ":", ["profiles"]),
    ("HTML コメントを飛ばさない", "                    comment, para = (\"block\", 0), False", "                    para = False", ["profiles"]),
    ("インラインコードの <!-- でもコメントを開く", "            close = re.compile(rf\"(?<!`)`{{{run}}}(?!`)\").search(line, i + run)", "            close = None", ["series"]),
    ("行頭の <!-- だけでコメントを開く（#1687）", "                for j, _, nxt in cont:", "                for j, _, nxt in []:", ["series"]),
    ("最初の <!-- で閉じを見る（#1687）", "            i = end + 3", "            return i, i", ["series"]),
    ("段落の終わりを見ずにコメントを開く（#1687）", "        if not nxt.strip() or not block and (fence_mark(nxt) or PARAGRAPH_BREAK.match(nxt)):", "        if False:", ["series"]),
    ("どの番号のリストの項目でも段落を切る（#1687）", "|0{0,8}1[.)][ \\t]+\\S|", "|[0-9]{1,9}[.)][ \\t]+\\S|", ["series"]),
    ("区切りの線で段落を切らない（#1687）", "|(\\*[ \\t]*){3,}$|(_[ \\t]*){3,}$|", "|", ["series"]),
    ("HTML のブロックで段落を切らない（#1687）", "|<!--|\" + HTML_BLOCK + \")\", re.IGNORECASE)", "|<!--)\")", ["series"]),
    ("段落を切る行を見ない（#1687）", "(fence_mark(nxt) or PARAGRAPH_BREAK.match(nxt)):", "(fence_mark(nxt)):", ["series"]),
    ("リストの項目・引用の頭のコメントを段落の途中と読む（#1687）", "(?:(?:[-*+]|[0-9]{1,9}[.)]) +|> ?)?(?=<!--)", "(?=<!--)", ["series"]),
    ("コメントの中のバッククォートをコードと読む（#1687）", "            end = line.find(\"-->\", i + 2)", "            end = re.sub(r\"`[^`]*`\", lambda x: \" \" * len(x.group()), line).find(\"-->\", i + 2)", ["series"]),
    ("エスケープを見ない（#1687）", "        if line[i] == \"\\\\\" and i + 1 < len(line)", "        if False and i + 1 < len(line)", ["series"]),
    ("字下げのコードでもコメントを開く（#1687）", "            if not start and not para and len(line) - len(line.lstrip(\" \")) >= 4:", "            if not start and False:", ["series"]),
    ("見出しの行でもコメントを開く（#1687）", "            if opener is not None and not heading:", "            if opener is not None:", ["series"]),
    ("HTML のブロックの後を段落と数える（#1687）", "            para = not heading and not block\n", "            para = not heading\n", ["series"]),
    ("段落の途中のコメントの閉じの次の行も飛ばす（#1687）", "                if kind == \"upto\" and i == n or", "                if kind == \"upto\" and i == n + 1 or", ["series"]),
    ("生の HTML のタグを飛ばさない（#1687）", "            i = raw.end()  # 生の HTML のタグ", "            i += 1  # 生の HTML のタグ", ["series"]),
    ("段落の先読みで柵の情報文字列を見ない（#1687）", "    return mark if mark and not (mark.group(1)[0] == \"`\" and \"`\" in mark.group(2)) else None", "    return mark", ["series"]),
    ("引用の中の段落の先読みで > を外さない（#1687）", "        head = re.match(r\" {0,3}> ?\", lines[j]) if quote else None", "        head = None", ["series"]),
    # #1721: 段落を切る行の各項（#1687 の R3）と、行をまたぐ生の HTML のタグ
    ("空白入りのダッシュの区切りの線で段落を切らない（#1721）", "|(-[ \\t]*){3,}$|", "|", ["series"]),
    ("2 本のダッシュの setext の下線で段落を切らない（#1721）", "|-+\\s*$|", "|", ["series"]),
    ("= の setext の下線で段落を切らない（#1721）", "|=+\\s*$|", "|", ["series"]),
    ("見出しで段落を切らない（#1721）", "(#{1,6}(\\s|$)|=+", "(=+", ["series"]),
    ("___ で段落を切らない（#1721）", "|(_[ \\t]*){3,}$|", "|", ["series"]),
    ("+ のリストの項目で段落を切らない（#1721）", "|[-*+][ \\t]+\\S|", "|[-*][ \\t]+\\S|", ["series"]),
    ("番号の先頭の 0 を見ない（#1721）", "|0{0,8}1[.)][ \\t]+\\S|", "|1[.)][ \\t]+\\S|", ["series"]),
    ("引用で段落を切らない（#1721）", "|>|<!--|", "|<!--|", ["series"]),
    ("段落を切る行の大文字を見ない（#1721）", "|<!--|\" + HTML_BLOCK + \")\", re.IGNORECASE)", "|<!--|\" + HTML_BLOCK + \")\")", ["series"]),
    ("HTML のブロックの始まりの大文字を見ない（#1721）", "HTML_BLOCK_START = re.compile(r\" {0,3}(?:\" + HTML_BLOCK + \")\", re.IGNORECASE)", "HTML_BLOCK_START = re.compile(r\" {0,3}(?:\" + HTML_BLOCK + \")\")", ["series"]),
    ("段落を切る行の字下げを見ない（#1721）", "PARAGRAPH_BREAK = re.compile(r\" {0,3}(", "PARAGRAPH_BREAK = re.compile(r\" *(", ["series"]),
    ("段落を切る行の字下げを許さない（#1721）", "PARAGRAPH_BREAK = re.compile(r\" {0,3}(", "PARAGRAPH_BREAK = re.compile(r\"(", ["series"]),
    ("<p> で段落を切らない（#1721）", "|option|p|param|", "|option|param|", ["series"]),
    ("<h1>〜<h6> で段落を切らない（#1721）", "|h[1-6]|head|", "|head|", ["series"]),
    ("種類 6 の閉じタグで段落を切らない（#1721）", "|</?(?:\" + HTML_BLOCK_TAGS", "|<(?:\" + HTML_BLOCK_TAGS", ["series"]),
    ("種類 6 の /> で段落を切らない（#1721）", "(?:[ \\t>]|/>|$)\"", "(?:[ \\t>]|$)\"", ["series"]),
    ("種類 1 で段落を切らない（#1721）", "r\"<(?:script|pre|style|textarea)(?:[ \\t>]|$)|", "r\"", ["series"]),
    ("種類 1 の閉じタグでも段落を切る（#1721）", "r\"<(?:script|pre|style|textarea)", "r\"</?(?:script|pre|style|textarea)", ["series"]),
    ("種類 1 の /> でも段落を切る（#1721）", "(?:script|pre|style|textarea)(?:[ \\t>]|$)", "(?:script|pre|style|textarea)(?:[ \\t/>]|$)", ["series"]),
    ("タグを後ろの行へまたがせない（#1721）", "    text = f\"{line}\\n{rest}\" if rest else line", "    text = line", ["series"]),
    ("タグを閉じた行の後ろを読まない（#1721）", "                if i < tag[0]:", "                if i <= tag[0]:", ["series"]),
    ("HTML のブロックの中のタグもブラウザの読み方で読まない（#1721）", "BROWSER_TAG if raw else HTML_TAG", "HTML_TAG", ["series"]),
    ("HTML のブロックの始まりを見ない（#1721）", "            raw = raw or not start and bool(HTML_BLOCK_START.match(line))", "            raw = raw", ["series"]),
    ("HTML のブロックの中の閉じないタグを読み飛ばさない（#1721）", "        return _TagEnd(n)  # タグが閉じない", "        return None  # タグが閉じない", ["series"]),
    ("HTML のブロックの中の閉じない引用符の値を読み飛ばさない（#1721）", "return _TagEnd(n)  # 引用符の値が閉じない", "return None  # 引用符の値が閉じない", ["series"]),
    ("HTML のブロックの中のタグの引用符の値の中の > で閉じる（#1721）", "                if k < n and text[k] in \"\\\"'\":", "                if False:", ["series"]),
    ("HTML のブロックの中のタグの名前の位置の = で値を始める（#1721）", "            j += 1  # 属性の名前の 1 文字目", "            pass  # 属性の名前の 1 文字目", ["series"]),
    ("HTML のブロックの中のタグの名前を / で切らない（#1721）", "while j < n and text[j] not in self.SPACE + \"/>\":  # タグの名前", "while j < n and text[j] not in self.SPACE + \">\":  # タグの名前", ["series"]),
    ("段落の閉じタグもどきに属性を許す（#1721）", "HTML_TAG = re.compile(r\"</[A-Za-z][A-Za-z0-9-]*\\s*>|<[A-Za-z]", "HTML_TAG = re.compile(r\"</?[A-Za-z]", ["series"]),
    ("タグを閉じた行の位置に引用の頭を足さない（#1721）", "tag = (j, head + stop, raw, quote)", "tag = (j, stop, raw, quote)", ["series"]),
    ("見出しの行のタグも後ろの行へまたがせる（#1721）", "if \"<\" in line[start:] and not heading else []", "if \"<\" in line[start:] else []", ["series"]),
    ("HTML のブロックの中のタグの属性の名前と = の間の空白を飛ばさない（#1721）", "            k = j\n            while k < n and text[k] in self.SPACE:\n                k += 1\n            if k < n and text[k] == \"=\":", "            k = j\n            if k < n and text[k] == \"=\":", ["series"]),
    ("HTML のブロックの中のタグの引用符の無い値が > で終わらない（#1721）", "                    while k < n and text[k] not in self.SPACE + \">\":", "                    while k < n and text[k] not in self.SPACE:", ["series"]),
    ("HTML のブロックの中の閉じタグを見ない（#1721）", "    START = re.compile(r\"</?[A-Za-z]\")", "    START = re.compile(r\"<[A-Za-z]\")", ["series"]),
    ("HTML のブロックの中のタグの区切りにタブを数えない（#1721）", "    SPACE = \" \\t\\n\\f\"", "    SPACE = \" \\n\\f\"", ["series"]),
    ("HTML のブロックの中のタグの属性の間の / を飛ばさない（#1721）", "            if text[j] in self.SPACE + \"/\":\n                j += 1\n                continue", "            if text[j] in self.SPACE:\n                j += 1\n                continue", ["series"]),
    ("HTML のブロックの中のタグの一重引用符の値を読まない（#1721）", "                if k < n and text[k] in \"\\\"'\":", "                if k < n and text[k] in \"\\\"\":", ["series"]),
    ("HTML のブロックの中のタグの = と値の間の空白を飛ばさない（#1721）", "                k += 1\n                while k < n and text[k] in self.SPACE:\n                    k += 1\n                if k < n and text[k] in", "                k += 1\n                if k < n and text[k] in", ["series"]),
    ("HTML のブロックを始める行のコメントを段落の中と読む（#1721）", "                if block and opener == block.end() or raw:", "                if block and opener == block.end():", ["series"]),
    ("タグを閉じた行の位置を行の頭から数える（#1721）", "stop -= len(line) - start + 1", "stop -= len(line) + 1", ["series"]),
    ("タグを閉じた行の残りも柵と読む（#1721）", "mark = fence_mark(line) if not start else None", "mark = fence_mark(line)", ["series"]),
    ("タグを閉じた行の残りも見出しと読む（#1721）", "heading = re.match(r\" {0,3}#{1,6}(\\s|$)\", line) if not start else None", "heading = re.match(r\" {0,3}#{1,6}(\\s|$)\", line)", ["series"]),
    ("タグを閉じた行の残りも行頭のコメントと読む（#1721）", "(?=<!--)\", line) if not start else None", "(?=<!--)\", line)", ["series"]),
    ("タグを閉じた行も宣言と読む（#1721）", "            if start:\n                continue  # タグを閉じた行", "            if False:\n                continue  # タグを閉じた行", ["series"]),
    ("HTML のブロックの中のタグも段落を切る行の前で止める（#1721）", "if not nxt.strip() or not block and (", "if not nxt.strip() or (", ["series"]),
    # #1759: 中身が文字のタグの中の <!-- を開かない
    ("中身が文字のタグの中の <!-- も開く（#1759）", "            if close is not None:\n                i = close  # 中身が文字のタグ", "            if False:\n                i = close  # 中身が文字のタグ", ["series"]),
    ("同じ行で閉じない中身が文字のタグの後ろの行を読む（#1759）", "        return found.start() if found else len(text)", "        return found.start() if found else n", ["series"]),
    ("同じ行で閉じない中身が文字のタグの中を文字と読まない（#1759）", "        return found.start() if found else len(text)", "        return None", ["series"]),
    ("<textarea> の中の行も見えないと読む（#1759）", "        if name.group(1).lower() == \"textarea\":", "        if False:", ["series"]),
    ("<textarea> の閉じタグを後ろの行にも探す（#1759）", "found = close.search(text, end, n)", "found = close.search(text, end)", ["series"]),
    ("行をまたぐ <textarea> の開きのタグの終わりを忘れる（#1759）", "return found.start() if found else max(n, end)", "return found.start() if found else n", ["series"]),
    ("外来の要素の中の <title> も中身が文字と読む（#1759）", "close = None if tag.in_foreign(outer) else tag.raw_text_end(", "close = None if False else tag.raw_text_end(", ["series"]),
    ("外来の要素に <svg> を数えない（#1759）", "FOREIGN = re.compile(r\"<(/?)(svg|math)", "FOREIGN = re.compile(r\"<(/?)(math)", ["series"]),
    ("外来の要素に <math> を数えない（#1759）", "FOREIGN = re.compile(r\"<(/?)(svg|math)", "FOREIGN = re.compile(r\"<(/?)(svg)", ["series"]),
    ("外来の要素の大文字を見ない（#1759）", "(svg|math)(?=[ \\t\\n\\f/>]|$)\", re.IGNORECASE)", "(svg|math)(?=[ \\t\\n\\f/>]|$)\")", ["series"]),
    ("<svg/> も外来の要素を開くと読む（#1759）", "if tag is None or text.startswith(\"/>\", end - 2):", "if tag is None:", ["series"]),
    ("外来の要素を入れ子で数えない（#1759）", "return opened[:len(opened) - 1 - opened[::-1].index(name)] if name in opened else opened", "return []", ["series"]),
    ("積み上げに無い外来の要素の閉じタグでも下ろす（#1759）", "return opened[:len(opened) - 1 - opened[::-1].index(name)] if name in opened else opened", "return opened[:-1]", ["series"]),
    ("外来の要素の閉じタグの名前を見ない（#1759）", "        name = tag.group(2).lower()\n", "        name = \"svg\"\n", ["series"]),
    ("中身が文字のタグの閉じタグを空行の後ろに探さない（#1759）", "                                            \"\\n\".join(nxt for _, _, nxt in tail))", "                                            \"\")", ["series"]),
    ("空行の後ろで閉じた行の残りも HTML のブロックの読み方（#1759）", "tag = (j, stop, bool(HTML_BLOCK_START.match(lines[first])), False)", "tag = (j, stop, True, False)", ["series"]),
    ("空行の後ろで閉じた行の残りを段落の読み方だけで読む（#1759）", "tag = (j, stop, bool(HTML_BLOCK_START.match(lines[first])), False)", "tag = (j, stop, False, False)", ["series"]),
    ("空行の後ろで閉じた行のブロックの始まりを探さない（#1759）", "                            while first > i + 1 and lines[first - 1].strip():\n", "                            while False:\n", ["series"]),
    ("</svg> も外来の要素を開くと読む（#1759）", "        if not tag.group(1):\n            return [*opened, name]", "        if True:\n            return [*opened, name]", ["series"]),
    ("中身が文字のタグの閉じタグの大文字を見ない（#1759）", "(?=[ \\t\\n\\f/>]|$)\", re.IGNORECASE)\n        if name", "(?=[ \\t\\n\\f/>]|$)\")\n        if name", ["series"]),
    ("中身が文字のタグの閉じタグの名前の終わりを見ない（#1759）", "rf\"</{name.group(1)}(?=[ \\t\\n\\f/>]|$)\"", "rf\"</{name.group(1)}\"", ["series"]),
    ("中身が文字のタグの名前の終わりを見ない（#1759）", "|noframes)(?=[ \\t\\n\\f/>]|$)\", re.IGNORECASE)\n", "|noframes)\", re.IGNORECASE)\n", ["series"]),
    ("中身が文字のタグの大文字を見ない（#1759）", "|noframes)(?=[ \\t\\n\\f/>]|$)\", re.IGNORECASE)\n", "|noframes)(?=[ \\t\\n\\f/>]|$)\")\n", ["series"]),
    ("中身が文字のタグに script を数えない（#1759）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(style|textarea|iframe|title|noframes)", ["series"]),
    ("中身が文字のタグに style を数えない（#1759）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(script|textarea|iframe|title|noframes)", ["series"]),
    ("中身が文字のタグに textarea を数えない（#1759）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(script|style|iframe|title|noframes)", ["series"]),
    ("中身が文字のタグに iframe を数えない（#1759）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(script|style|textarea|title|noframes)", ["series"]),
    ("中身が文字のタグに title を数えない（#1759）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|noframes)", ["series"]),
    ("中身が文字のタグに noframes を数えない（#1759）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title)", ["series"]),
    ("中身が文字のタグに pre を足す（#1760）", "RAW_TEXT = re.compile(r\"<(script|style|textarea|iframe|title|noframes)", "RAW_TEXT = re.compile(r\"<(pre|script|style|textarea|iframe|title|noframes)", ["series"]),
    # #1786: 開いたままの <textarea> と外来の要素を次の行へ持ち越す
    ("開いたままの <textarea> を次の行へ持ち越さない（#1786）", "            if carry.textarea:  # 前の行で開いたままの", "            if False:  # 前の行で開いたままの", ["series"]),
    ("HTML のブロックの中の <textarea> が開いたままかを書かない（#1786）", "                    textarea = \"textarea\" if close is not None and close >= len(line) and", "                    textarea = \"\" if close is not None and close >= len(line) and", ["series"]),
    ("<textarea> を閉じた行の残りをいつも開いた行の読み方で読む（#1786）", "                for k in range(since[0] + 1, i + 1) if closer is None else ():", "                for k in range(0) if closer is None else ():", ["series"]),
    ("前の行の外来の要素を持ち越さない（#1786）", "    i, foreign, textarea = 0, list(carry.foreign) if carry else [], \"\"", "    i, foreign, textarea = 0, [], \"\"", ["series"]),
    ("段落の読み方のタグで外来の要素を数えない（#1786）", "                foreign = BROWSER_TAG.foreign(text, opened, i, foreign)  # 段落の読み方のタグも", "                pass  # 段落の読み方のタグも", ["series"]),
    ("段落の中のインラインコードで外来の要素を閉じない（#1786）", "            if close and markdown:\n", "            if False:\n", ["series"]),
    ("段落の中の強調で外来の要素を閉じない（#1786）", "(emphasis_opens(line, i) or", "(False or", ["series"]),
    ("段落の中の画像で外来の要素を閉じない（#1786）", " or IMAGE.match(line, i)):", "):", ["series"]),
    ("属性で HTML に戻す <font> で外来の要素を閉じない（#1786）", " or self.FONT.match(text, i, end)):", "):", ["series"]),
    ("段落の中の改行で外来の要素を閉じない（#1786）", "    if markdown and re.search(", "    if False and re.search(", ["series"]),
    ("HTML のブロックの中でもインラインの Markdown で外来の要素を閉じる（#1786）", "    markdown = carry is not None and not carry.html", "    markdown = carry is not None", ["series"]),
    ("<textarea> を閉じた見出しの行を見出しと読まない（#1786）", "                    shape = \"single\"  # 閉じた行が見出しなら", "                    pass  # 閉じた行が見出しなら", ["series"]),
    ("種類 2 の HTML のブロックをコメントの閉じで終えない（#1786）", "                    if closer is COMMENT_END:", "                    if False:", ["series"]),
    ("種類 2〜5 の HTML のブロックを HTML のブロックと読まない（#1786）", "                    html = bool(HTML_BLOCK_START.match(line) or block_end(line) or", "                    html = bool(HTML_BLOCK_START.match(line) or", ["series"]),

    ("外来の要素の直下の文字も描かれると読む（#1786）", "            if BROWSER_TAG.shows_text(carry.foreign):", "            if True:", ["series"]),
    ("HTML に戻すタグで外来の要素を閉じない（#1786）", "        if opened[-1] not in self.INTEGRATION and (self.BREAKOUT.match(text, i) or", "        if False and (", ["series"]),
    ("外来の要素の中の文字を描く要素を積まない（#1786）", "            return opened if opened[-1] in self.INTEGRATION or (low in self.SVG_NAMES) != (self.space(opened) == \"svg\") else [*opened, low]", "            return opened", ["series"]),
    ("外来の要素の中で開いた <svg> を SVG と読む（#1786）", "!= (self.space(opened) == \"svg\")", "!= (opened[-1] == \"svg\")", ["series"]),
    ("HTML に戻る入り口の直下の中身が文字のタグも文字と読まない（#1786）", "        return bool(opened) and opened[-1] not in self.INTEGRATION", "        return bool(opened)", ["series"]),
    ("段落の閉じで外来の要素を閉じない（#1786）", "                if shape not in (\"html\", \"end\"):\n                    carry.breakout()", "                if False:\n                    carry.breakout()", ["series"]),
    ("Markdown のブロックの始まりで外来の要素を閉じない（#1786）", "                    if shape in (\"single\", \"para\", \"item\") or not html:\n                        carry.breakout()", "                    if False:\n                        carry.breakout()", ["series"]),
    ("HTML に戻すタグで入り口まで閉じずに全部閉じる（#1786）", "        while opened and opened[-1] not in self.INTEGRATION:", "        while opened:", ["series"]),
    ("リストの項目の中身の HTML のブロックを段落と読む（#1786）", "                    shape, indent = \"item\", -1 if", "                    indent = -1 if", ["series"]),
    ("種類 1〜5 の HTML のブロックの終わりを見ない（#1786）", "            if closer is not None and closer.search(line):  # 種類 1〜5", "            if False:  # 種類 1〜5", ["series"]),
    ("種類 7 の HTML のブロックを段落と読む（#1786）", " or shape != \"para\" and HTML_BLOCK_TYPE7.fullmatch(line))", ")", ["series"]),
    ("SVG の <title> の中で開いた <textarea> の中も読む（#1786）", "                    if not start and since[2] and", "                    if not start and", ["series"]),
    ('コメントを閉じた行の残りで外来の要素を数えない（#1786）', '                    carry.foreign = rest_carry.foreign\n', '                    pass\n', ['series']),
    ("空行をまたいだ種類 1 の HTML のブロックを閉じた行を段落と読む（#1786）", "                            if closer is not None and closer.search(lines[j]):  # 空行をまたいで", "                            if False:  # 空行をまたいで", ["series"]),
    ("種類 1〜5 の HTML のブロックを空行で終える（#1786）", "                if closer is not None:\n                    continue  # 種類 1〜5", "                if False:\n                    continue  # 種類 1〜5", ["series"]),
    ("タグを閉じた行頭をブロックの始まりと読む（#1786）", "(_, start, raw, quoted), tag, rest = tag, None, True", "(_, start, raw, quoted), tag, rest = tag, None, False", ["series"]),
    ("段落の中の閉じない <!-- の後ろのタグを数えない（#1786）", "                while comment is None and pos is not None:", "                while False:", ["series"]),
    ("リストの項目の中身の種類 2〜5 の HTML のブロックを項目と読まない（#1786）", " or block_end(line[item.end():])):", "):", ["series"]),
    ("引用の中身の HTML のブロックを字下げで続ける（#1786）", "-1 if line.lstrip(\" \").startswith(\">\") else item.end()", "item.end()", ["series"]),
    ("段落を種類 2〜5 の HTML のブロックで切らない（#1786）", "(PARAGRAPH_BREAK.match(line) or block_end(line))", "(PARAGRAPH_BREAK.match(line))", ["series"]),
    ("<textarea> の種類 1 のブロックを空行で終える（#1786）", "                for k in range(since[0] + 1, i + 1) if closer is None else ():", "                for k in range(since[0] + 1, i + 1):", ["series"]),
    ("リストの項目・引用の中身の HTML のブロックを段落の読み方で読む（#1786）", "            raw = raw or shape == \"item\" and item_raw", "            raw = raw", ["series"]),
    ("強調の閉じる側を探さない（#1786）", "    return re.compile(rf\"(?<=[^\\s{re.escape(line[i])}]){re.escape(line[i])}\").search(line, run.end()) is not None", "    return True", ["series"]),
    ("リストの項目の中身の見出しと柵を段落と読む（#1786）", "(re.match(r\"#{1,6}(\\s|$)\", line[item.end():]) or fence_mark(line[item.end():]))", "(False)", ["series"]),
    ('段落の中の <xmp>・<plaintext> を持ち越さない（#1786）', '(vis := BROWSER_TAG.VISIBLE_RAW.match(text, opened) or BROWSER_TAG.HIDDEN', '(vis := BROWSER_TAG.HIDDEN', ['series']),
    ("HTML のブロックの中の <xmp>・<plaintext> を持ち越さない（#1786）", '                if not tag.in_foreign(outer) and (vis := tag.VISIBLE_RAW.match(text, opened) or tag.HIDDEN.match(text, opened)):', "                if False:", ["series"]),
    ("持ち越した <plaintext> も閉じタグで閉じる（#1786）", "shut = None if carry.textarea == \"plaintext\" else", "shut = None if False else", ["series"]),
    ("<plaintext> も閉じタグで閉じる（#1786）", "        found = None if name == \"plaintext\" else", "        found = None if False else", ["series"]),
    ("<xmp> の閉じタグを見ない（#1786）", "        return (found.start(), \"\") if found else (max(n, end), name)", "        return (max(n, end), name)", ["series"]),
    ("<xmp>・<plaintext> の大文字を見ない（#1786）", "    VISIBLE_RAW = re.compile(r\"<(xmp|plaintext)(?=[ \\t\\n\\f/>]|$)\", re.IGNORECASE)", "    VISIBLE_RAW = re.compile(r\"<(xmp|plaintext)(?=[ \\t\\n\\f/>]|$)\")", ["series"]),
    ('段落の中の描かれない範囲を開かない（#1800）', ' or BROWSER_TAG.HIDDEN.match(text, opened)\n', '\n', ['series']),
    ('HTML のブロックの中の描かれない範囲を開かない（#1800）', '(vis := tag.VISIBLE_RAW.match(text, opened) or tag.HIDDEN.match(text, opened))', '(vis := tag.VISIBLE_RAW.match(text, opened))', ["series"]),
    ('持ち越した描かれない範囲の行を読む（#1800）', 'since[2] and carry.textarea in BROWSER_TAG.SHOWN_NAMES', 'since[2]', ['series']),
    ('描かれない範囲のタグの大文字を見ない（#1800）', 'HIDDEN = re.compile(r"<(noembed|noscript|template)(?=[ \\t\\n\\f/>]|$)", re.IGNORECASE)', 'HIDDEN = re.compile(r"<(noembed|noscript|template)(?=[ \\t\\n\\f/>]|$)")', ["series"]),
    ('描かれない範囲のタグの名前の境目を見ない（#1800）', 'HIDDEN = re.compile(r"<(noembed|noscript|template)(?=[ \\t\\n\\f/>]|$)", re.IGNORECASE)', 'HIDDEN = re.compile(r"<(noembed|noscript|template)", re.IGNORECASE)', ["series"]),
    ('リンク先の <…> をタグと読む（#1800）', '            i = link.end() if link else i + 1', '            i = i + 1', ['series']),
    ('HTML のブロックの中もリンクと読む（#1800）', '        elif markdown and line[i] == "[":\n            openers.append("image" if line.startswith("!", i - 1) and not line.startswith("\\\\", i - 2) else "link")\n            i += 1\n        elif markdown and line[i] == "]" and openers:', '        elif line[i] == "[":\n            openers.append("image" if line.startswith("!", i - 1) and not line.startswith("\\\\", i - 2) else "link")\n            i += 1\n        elif line[i] == "]" and openers:', ['series']),
    ('リンクの題を読まない（#1800）', '(?:[ \\t]+(?:\\"(?:', '(?:[ \\t]+(?:\\"x(?:', ['series']),
    ('<xmp> の閉じタグの名前の境目を見ない（#1800）', 'found = None if name == "plaintext" else re.compile(rf"</{name}(?=[ \\t\\n\\f/>]|$)", re.IGNORECASE)', 'found = None if name == "plaintext" else re.compile(rf"</{name}", re.IGNORECASE)', ["series"]),
    ('<xmp> の閉じタグの大文字を見ない（#1800）', 'found = None if name == "plaintext" else re.compile(rf"</{name}(?=[ \\t\\n\\f/>]|$)", re.IGNORECASE)', 'found = None if name == "plaintext" else re.compile(rf"</{name}(?=[ \\t\\n\\f/>]|$)")', ["series"]),
    ('持ち越した <xmp> の閉じタグの名前の境目を見ない（#1800）', 're.compile(rf"</{carry.textarea}(?=[ \\t\\n\\f/>]|$)", re.IGNORECASE)', 're.compile(rf"</{carry.textarea}", re.IGNORECASE)', ["series"]),
    ('持ち越した <xmp> の閉じタグの大文字を見ない（#1800）', 're.compile(rf"</{carry.textarea}(?=[ \\t\\n\\f/>]|$)", re.IGNORECASE)', 're.compile(rf"</{carry.textarea}(?=[ \\t\\n\\f/>]|$)")', ["series"]),
    ('段落の中の <PLAINTEXT> の名前を小文字にしない（#1800）', 'BROWSER_TAG.visible_end(text, len(line), vis.group(1).lower(), i)', 'BROWSER_TAG.visible_end(text, len(line), vis.group(1), i)', ["series"]),
    ('HTML のブロックの中の <PLAINTEXT> の名前を小文字にしない（#1800）', '= tag.visible_end(text, len(line), vis.group(1).lower(), i)', '= tag.visible_end(text, len(line), vis.group(1), i)', ["series"]),
    ('持ち越した <xmp> を閉じた行の残りを読まない（#1800）', 'start, carry.textarea, rest = shut.start(), "", True', 'start, carry.textarea, rest = len(line), "", True', ["series"]),
    ('同じ行で閉じた <xmp> の後ろを読まない（#1800）', 'return (found.start(), "") if found else', 'return (n, "") if found else', ["series"]),
    ('段落の中の中身が文字のタグを持ち越さない（#1800）', '\n                                                          or BROWSER_TAG.RAW_TEXT.match(text, opened)):', '):', ["series"]),
    ('コメントを閉じた行の残りで開いた描かれない範囲を持ち越さない（#1800）', 'carry.textarea, since = rest_carry.textarea, (i, rest_carry.html, True)', 'pass', ["series"]),
    ('段落の中の [ を数えない（#1800）', '            openers.append("image" if line.startswith("!", i - 1) and not line.startswith("\\\\", i - 2) else "link")\n', '            pass\n', ['series']),
    ('開いていない ] もリンクと読む（#1800）', '        elif markdown and line[i] == "]" and openers:\n            kind = openers.pop()', '        elif markdown and line[i] == "]":\n            kind = openers.pop() if openers else "link"', ['series']),
    ('閉じた [ を数え続ける（#1800）', '            kind = openers.pop()\n', '            kind = openers[-1]\n', ['series']),
    ("引用符 ' の題を読まない（#1800）", "|'(?:[^'\\n\\\\]|\\\\.)*'", '', ['series']),
    ('括弧の題を読まない（#1800）', '|\\((?:[^()\\n\\\\]|\\\\.)*\\)))?', '))?', ['series']),
    ('中でリンクを作った [ を無効にしない（#1800）', '                openers = ["dead" if k == "link" else k for k in openers]\n', '                pass\n', ["series"]),
    ('無効になった [ もリンクを作る（#1800）', 'link = None if kind == "dead" else LINK_DEST.match(line, i)', 'link = LINK_DEST.match(line, i)', ["series"]),
    ('画像の [ をリンクの [ と読む（#1800）', '"image" if line.startswith("!", i - 1)', '"link" if line.startswith("!", i - 1)', ["series"]),
    ('自動リンクを読み飛ばさない（#1800）', '        elif markdown and (auto := AUTOLINK.match(line, i)):\n', '        elif False and (auto := AUTOLINK.match(line, i)):\n', ["series"]),
    ('裸のリンク先を読まない（#1800）', '|(?:(?:[^\\s()<\\\\]|', '|(?:(?:[^\\s\\S]|', ["series"]),
    ('題の無いリンク先の後ろの空白を許さない（#1800）', ')))?[ \\t]*\\)")\n', ')))?\\)")\n', ["series"]),
    ('文字のままの <!-- の後ろで開いたときに since を書かない（#1800）', '                if carry.textarea:  # 文字のままの', '                if False:  # 文字のままの', ["series"]),
    # R4（#1759 の当て直しの試料の穴）
    ("外来の要素の閉じタグの大文字小文字を見る（#1786）", "        name = tag.group(2).lower()\n", "        name = tag.group(2)\n", ["series"]),
    ("空白だけの行を空行と読まない（#1786）", "while first > i + 1 and lines[first - 1].strip():", "while first > i + 1 and lines[first - 1]:", ["series"]),
    ("閉じタグで積み上げの最初の同名まで下ろす（#1786）", "opened[:len(opened) - 1 - opened[::-1].index(name)]", "opened[:opened.index(name)]", ["series"]),
    ("タグを閉じた行で引用を忘れる（#1721）", "            quote = quoted or not start and", "            quote = not start and", ["series"]),
    ("--at でも作業ツリーの CLAUDE.md を読む", "    if not at:  # --at では", "    if True:  # --at では", ["at"]),
    ("違反でも作る", "        if code == 1:\n            raise Stop(1,", "        if code == 99:\n            raise Stop(1,", ["codes"]),
]


def test_mutations() -> list[str]:
    failures = []
    source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
    for label, old, new, names in MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        mutated = source.replace(old, new)
        if not any(SCENARIOS[n](mutated) for n in names):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    print(f"  変異: {len(MUTATIONS)} 本")
    return failures


def main(argv: list[str]) -> int:
    if argv[:1] == ["--mkdocs"]:
        if len(argv) != 2:
            print("usage: python3 scripts/test-build-site.py --mkdocs <mkdocs の実行ファイル>", file=sys.stderr)
            return 2
        if shutil.which(argv[1]) is None and not Path(argv[1]).is_file():
            print(f"手元で回せない（mkdocs: {argv[1]} が無い）——回していない")
            return 3
        return real_mkdocs(argv[1])
    if argv:
        print(__doc__.splitlines()[2] if __doc__ else "usage", file=sys.stderr)
        return 2
    failures = []
    for name, scenario in SCENARIOS.items():
        found = scenario()
        failures += [f"{name}: {f}" for f in found]
        print(f"  試料 {name}: {'OK' if not found else f'NG {len(found)} 件'}")
    failures += test_copies()
    failures += test_mutations()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: build-site.py とガイドに写す薄いフックの回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
