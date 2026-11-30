#!/usr/bin/env python3
"""`handoff.py`（design-system の UI プロファイルへの引き渡しの本文の生成器。#1622）の回帰テスト。

    python3 scripts/test-handoff.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/handoff.py`）。検査（`check-design-system.py`）・生成器（`build-outputs.py`）・
読み出し（`build-site.py` の `extract`）と spec-loop のスクリプトを読み込むので、一時ディレクトリに `plugins/design-system/`（本体）と
`plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べ、`python3 -I` で走らせる。
試料の表は `test-check-design-system.py` の `base()` を読み込んで使う（写さない）。ガイドのリポジトリと UI プロファイルは一時の git リポジトリにタグを付けて作る（ネットワークに出ない）。

見るもの（計画ファイル `docs/plans/issue-1622.md` の受入基準 A1〜A8）:

1. **単位**——v2 で別名の先の色だけ変えるとトークンと部品の 2 件・部品の仕様の行だけ変えると部品の 1 件・パターンと規則を変えるとパターンの 1 件（規則を並べる）・規則だけなら 3 で書かない・前のリリースが無ければ全部が追加（A1）。
2. **別名を解いた値**——別名の先の値の変更で部品が出る、解いた値が同じ置き換えでは部品が出ない（陽性対照と陰性対照の組）、合成の型の中の別名・モードの行でも出る（A2）。
3. **本文の形**——印・節の順・部品の仕様の行ごとの受入基準・撤去・`D-` を出さない・コードスパン（A3）。
4. **タグの時点**——タグの後の作業ツリーの変更と未追跡の版が入らない。タグが無ければ 2（A4）。
5. **UI プロファイル**——名前で引く対応・対応が無い部品の受入基準の先頭・範囲の外の注記と、形ごとの 4（A5）。
6. **書く場所**——置き場所のほかを変えない・印の無いディレクトリで 5・印があれば作り直す・違反（1）で書かない（A6）。
7. **原本と写し**——本体の定数が `references/handoff.md` と screen-spec の `references/design-system.md` と一致する（崩すと落ちる陽性対照。A8）。
8. **変異テスト**——本体を 1 箇所ずつ壊し、名指しした試料が落ちること。**変異の数は docstring の「守ること」の行の数以上**。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_*`・`SPEC_PROFILE_CLONE` を外す。
git は `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で走らせる。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "design-system"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
SOURCE = PLUGIN / "scripts" / "handoff.py"
HANDOFF_MD = PLUGIN / "references" / "handoff.md"
SCREEN_DS_MD = REAL_REPO / "plugins" / "screen-spec" / "references" / "design-system.md"
CANON = "design-system"
REPO = "acme/guide"
OUT = "build/design-system-handoff"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load(REAL_REPO / "scripts" / "test-check-design-system.py", "test_check_design_system_handoff")
V2 = "v2/requirements/design/data/"
LINE = "color.line,基本,color,#cccccc,線の色,Q-001"
BORDER = 'border.button,部品,border,"{""color"": ""{color.line}"", ""width"": ""1px"", ""style"": ""solid""}",主ボタンの枠,Q-001'
CS_BORDER = "CS-001,CMP-001,primary,通常,color.button.fg,color.button.bg,border.button,space.2,Enter・Space で押す,button,Q-001"
CMP2 = "CMP-002,Link,リンク,表示,移る,本文の中,操作,Q-001"
CS4 = "CS-004,CMP-002,default,通常,color.gray.900,color.white,,,Enter で移る,link,Q-001"
CS5 = "CS-005,CMP-002,default,フォーカス,color.gray.900,color.white,,,Enter で移る,link,Q-001"
CS6 = "CS-006,CMP-002,default,無効,color.gray.900,color.white,,,なし,link,Q-001"


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "DESIGN_SYSTEM_PLUGIN", "DESIGN_SYSTEM_PAGES", "DESIGN_SYSTEM_AT", "SPEC_PROFILE_CLONE",
            "PYTHONDONTWRITEBYTECODE", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


class Case:
    """1 つの試料——プラグインの写しと、git のガイドのリポジトリ（版ごとにコミットしてタグを付ける）。"""

    def __init__(self, script: str | None, versions: list[dict[str, str]], *, tags: bool = True) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.dir.name)
        self.plugins = self.tmp / "plugins"
        shutil.copytree(PLUGIN, self.plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
        (self.plugins / "spec-loop").mkdir(parents=True)
        for part in (".claude-plugin", "scripts"):
            shutil.copytree(SPEC_LOOP / part, self.plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
        if script is not None:
            (self.plugins / "design-system" / "scripts" / "handoff.py").write_text(script, encoding="utf-8")
        self.repo = self.tmp / "repo"
        self.canon = self.repo / CANON
        self.canon.mkdir(parents=True)
        self.env = clean_env(self.tmp)
        (self.repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
        self.git(self.repo, "init", "-q")
        for i, files in enumerate(versions, start=1):
            self.put(files)
            self.commit(self.repo, f"v{i}")
            if tags:
                self.git(self.repo, "tag", f"release-v{i}")

    def put(self, files: dict[str, str], base: Path | None = None) -> None:
        for path, text in files.items():
            target = (base or self.canon) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

    def git(self, where: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, env=self.env, timeout=60)

    def commit(self, where: Path, message: str) -> None:
        self.git(where, "add", "-A")
        self.git(where, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", message)

    def profile(self, files: dict[str, str], tag: str = "ui-v1") -> Path:
        """UI プロファイルのリポジトリ（`spec-profile/ui-acme/`）を一時の git リポジトリに作ってタグを付ける。"""
        clone = self.tmp / "ui"
        clone.mkdir(exist_ok=True)
        self.git(clone, "init", "-q")
        self.put({f"spec-profile/ui-acme/{k}": v for k, v in files.items()} | {"README.md": "# UI\n"}, clone)
        self.commit(clone, "ui")
        self.git(clone, "tag", tag)
        return clone

    def run(self, n: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-I", str(self.plugins / "design-system" / "scripts" / "handoff.py"), str(self.canon), n,
                               "--repo", REPO, *args], capture_output=True, text=True, env=self.env, timeout=240)

    def out(self, n: int, sub: str = "_") -> Path:
        return self.repo / OUT / f"release-v{n}" / sub

    def issues(self, n: int, sub: str = "_") -> list[dict]:
        path = self.out(n, sub) / "issues.json"
        if not path.is_file():
            return []
        index = json.loads(path.read_text(encoding="utf-8"))
        for item in index:
            item["body"] = (self.out(n, sub) / item["file"]).read_text(encoding="utf-8")
        return index

    def close(self) -> None:
        self.dir.cleanup()


def say(proc: subprocess.CompletedProcess) -> str:
    return f"{proc.returncode} {(proc.stdout + proc.stderr)[-500:]}"


def keys(issues: list[dict]) -> list[str]:
    return [f"{i['kind']}:{i['key']}" for i in issues]


def body(issues: list[dict], key: str) -> str:
    return next((i["body"] for i in issues if i["key"] == key), "")


def first_criterion(text: str) -> str:
    """`## 受入基準` の最初のチェックリストの行（無ければ空）。"""
    lines = text.split("## 受入基準", 1)[-1].splitlines() if "## 受入基準" in text else []
    return next((line for line in lines if line.startswith("- [ ]")), "")


def v1(**over) -> dict[str, str]:
    return T.base(**over)


PROFILE_CSV = "層,形式の版,ファイル,重ねる先\nデザインシステム,1,design-system.csv,\n部品の対応,1,component-map.csv,\n"
DS_ROW = "DS-1,ACME の部品,README.md,acme/guide,acme-ds,1,2\n"
DS_HEAD = "ID,要約,リンク,リポジトリ,名前,下限,上限\n"
MAP_HEAD = "ID,要約,リンク,部品,パッケージ,名前\n"


def ui_files(*, profile: str = PROFILE_CSV, ds: str | None = DS_HEAD + DS_ROW, mapping: str | None = MAP_HEAD + "MAP-1,ボタン,README.md,Button,@acme/ui,AcmeButton\n") -> dict[str, str]:
    files = {"profile.csv": profile}
    if ds is not None:
        files["design-system.csv"] = ds
    if mapping is not None:
        files["component-map.csv"] = mapping
    return files


# ---- 試料（名前 → 本体の写しを受けて、期待どおりでない点を返す）

def s_alias(script):
    """v2 で color.white だけ変える——color.button.fg が 2 段の別名で指す。トークンと部品 CMP-001 の 2 件。"""
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,#fefefe,白,Q-001\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        out = []
        if p.returncode != 0 or keys(got) != ["トークン:tokens", "部品:CMP-001"]:
            out.append(f"別名の先の変更: {keys(got)} {say(p)}")
        b = body(got, "CMP-001")
        if "`color.button.fg`" not in b or "`color #ffffff` → `color #fefefe`" not in b:
            out.append("別名の先の変更: 部品の本文に解いた値の前と後が無い")
        if "対応があるかを確かめ、無ければ足す" not in first_criterion(b):
            out.append("別名の先の変更: UI プロファイルを名指さないときの対応の行が受入基準の先頭に無い")
        return out
    finally:
        c.close()


def s_same(script):
    """解いた値が同じ置き換え——color.text.on-primary を {color.white} から同じ値の {color.paper} に。部品は出ない（陰性対照）。"""
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "color.paper,基本,color,#ffffff,紙,Q-001\n"
                             "color.text.on-primary,意味,color,{color.paper},主ボタンの文字,Q-001\n"}])
    try:
        p = c.run("2")
        got = keys(c.issues(2))
        return [] if p.returncode == 0 and got == ["トークン:tokens"] else [f"解いた値が同じ: {got} {say(p)}"]
    finally:
        c.close()


def s_composite(script):
    """合成の型（border）の中の別名の先 color.line だけ変える——部品 CMP-001 が出る。"""
    first = v1(TOK=T.tokens(LINE, BORDER), CS=T.specs(replace={"CS-001": CS_BORDER}))
    c = Case(script, [first, {V2 + "tokens.csv": T.TOK_HEAD + "color.line,基本,color,#999999,線の色,Q-001\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        b = body(got, "CMP-001")
        return [] if p.returncode == 0 and "部品:CMP-001" in keys(got) and "`border.button`" in b else [f"合成の型の中の別名: {keys(got)} {say(p)}"]
    finally:
        c.close()


def s_mode(script):
    """モードの行 color.white@ダーク だけ変える——部品 CMP-001 が出て、モードを名指す。"""
    first = v1(SET=T.DARK, TOK=T.tokens("color.white@ダーク,基本,color,#000000,黒,Q-001"))
    c = Case(script, [first, {V2 + "tokens.csv": T.TOK_HEAD + "color.white@ダーク,基本,color,#0a0a0a,黒,Q-001\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        b = body(got, "CMP-001")
        ok = p.returncode == 0 and "部品:CMP-001" in keys(got) and "（モード `ダーク`）" in b and "acme-ds.ダーク.tokens.json" in body(got, "tokens")
        return [] if ok else [f"モードの行: {keys(got)} {say(p)}"]
    finally:
        c.close()


def s_spec_row(script):
    """部品の仕様の行 CS-002 だけ変える——部品 CMP-001 の 1 件。"""
    row = "CS-002,CMP-001,primary,フォーカス,color.button.fg,color.button.bg,,space.2,Enter・Space で押す（変えた）,button,Q-001"
    c = Case(script, [v1(), {V2 + "component-specs.csv": T.CS_HEAD + row + "\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        b = body(got, "CMP-001")
        ok = p.returncode == 0 and keys(got) == ["部品:CMP-001"] and "部品の仕様 `CS-002`" in b
        return [] if ok else [f"部品の仕様の行: {keys(got)} {say(p)}"]
    finally:
        c.close()


def s_pattern(script):
    """パターンと規則を変える——パターン PAT-001 の 1 件で、本文に変わった規則を並べる。"""
    c = Case(script, [v1(), {V2 + "patterns.csv": T.PAT_HEAD + "PAT-001,確認ダイアログ,消す前,CMP-001,モーダル。Esc と外の押下で閉じる,ダイアログの実体,Q-001\n",
                             V2 + "rules.csv": T.RUL_HEAD + "RUL-001,アクセシビリティ,全体,文字と背景のコントラストを 4.5 以上に保つ,機械:コントラスト比,Q-001\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        b = body(got, "PAT-001")
        ok = (p.returncode == 0 and keys(got) == ["パターン:PAT-001"] and "変更 規則 `RUL-001`" in b
              and "- [ ] 実装のパターンの振る舞いがパターン `PAT-001` の行と合う" in b)
        return [] if ok else [f"パターンと規則: {keys(got)} {say(p)}"]
    finally:
        c.close()


def s_rules_only(script):
    """規則だけ変える——3 で、何も書かない。"""
    c = Case(script, [v1(), {V2 + "rules.csv": T.RUL_HEAD + "RUL-001,アクセシビリティ,全体,文字と背景のコントラストを保つ（言い換え）,機械:コントラスト比,Q-001\n"}])
    try:
        p = c.run("2")
        return [] if p.returncode == 3 and not (c.repo / OUT).exists() else [f"規則だけ: {say(p)}"]
    finally:
        c.close()


def s_v1(script):
    """前のリリースが無い——全部が追加。印・節の順・部品の仕様の行ごとの受入基準。"""
    c = Case(script, [v1()])
    try:
        p = c.run("1")
        got = c.issues(1)
        out = []
        if p.returncode != 0 or keys(got) != ["トークン:tokens", "部品:CMP-001", "パターン:PAT-001"]:
            out.append(f"v1: {keys(got)} {say(p)}")
        b = body(got, "CMP-001")
        if not b.startswith("<!-- design-system-handoff: v1 -->\n"):
            out.append("v1: 先頭の行が印でない")
        heads = [line for line in b.splitlines() if line.startswith("## ")]
        if heads != ["## デザインシステム", "## 変わったもの", "## 受入基準", "## 参考資料", "## 実装との対応"]:
            out.append(f"v1: 節の順が違う: {heads}")
        if "前のリリース: なし（全部が追加）" not in b:
            out.append("v1: 前のリリースが無いことを書いていない")
        rows = [line for line in b.splitlines() if line.startswith("- [ ] 実装の見た目")]
        if len(rows) != 3:
            out.append(f"v1: 部品の仕様の行ごとの受入基準が 3 行でない（{len(rows)}）")
        if [i["status"] for i in got[1:]] != ["追加", "追加"]:
            out.append(f"v1: 追加でない: {[i['status'] for i in got]}")
        return out
    finally:
        c.close()


def s_removed(script):
    """v2 で部品 CMP-002 を消す（部品の仕様の行は連鎖で消える）——撤去の 1 行。"""
    first = v1(CMP=T.csv_of(T.CMP_HEAD, T.COMPONENTS + [CMP2]), CS=T.specs(CS4, CS5, CS6))
    c = Case(script, [first, {"v2/removed.csv": "種類,対象,理由\n部品,CMP-002,使わなくなった\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        b = body(got, "CMP-002")
        ok = (p.returncode == 0 and keys(got) == ["部品:CMP-002"] and "- [ ] 実装から部品 `CMP-002`（`Link`）を撤去する" in b
              and "実装の見た目" not in b and "対応を確かめ" not in b and got[0]["title"].endswith("の撤去"))
        return [] if ok else [f"消した部品: {keys(got)} {say(p)}"]
    finally:
        c.close()


def s_internal(script):
    """根拠に D- を持つ行を変える——本文に D-001 を出さず、Q-003 を出す。"""
    row = "CMP-001,Button,ボタン,ボタン,操作を起こす（変えた）,主操作,画面の移動,Q-003、D-001"
    c = Case(script, [v1(), {V2 + "components.csv": T.CMP_HEAD + row + "\n"}])
    try:
        p = c.run("2")
        b = body(c.issues(2), "CMP-001")
        ok = p.returncode == 0 and "D-001" not in b and "根拠の Q&A: Q-003" in b
        return [] if ok else [f"内部の層: {say(p)} {'D-001' in b}"]
    finally:
        c.close()


TRICKY = "@octocat <!-- x --> `a`"


def s_codespan(script):
    """表の値に @・HTML コメント・バッククォート——コードスパンに入る。"""
    row = f"CMP-001,Button,ボタン,ボタン,{TRICKY},主操作,画面の移動,Q-001"
    c = Case(script, [v1(), {V2 + "components.csv": T.CMP_HEAD + row + "\n"}])
    try:
        p = c.run("2")
        b = body(c.issues(2), "CMP-001")
        want = "`` " + TRICKY + " ``"
        return [] if p.returncode == 0 and want in b else [f"コードスパン: {say(p)}"]
    finally:
        c.close()


def s_tag(script):
    """タグの後に作業ツリーで値を変え、未追跡の v3 を置く——本文はタグの時点のまま。タグの無い版は 2。"""
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,#fefefe,白,Q-001\n"}])
    try:
        c.put({V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,#abcdef,白,Q-001\n",
               "v3/requirements/design/data/patterns.csv": T.PAT_HEAD})
        p = c.run("2")
        b = body(c.issues(2), "CMP-001")
        out = [] if p.returncode == 0 and "#fefefe" in b and "#abcdef" not in b else [f"タグの時点: {say(p)}"]
        q = c.run("3")
        if q.returncode != 2:
            out.append(f"タグの無い版: {say(q)}")
        return out
    finally:
        c.close()


def s_ui(script):
    """UI プロファイルを名指す——名前（Button）で引いた対応・対応の無い部品は先頭に足す行・範囲の外の注記。"""
    first = v1(CMP=T.csv_of(T.CMP_HEAD, T.COMPONENTS + [CMP2]), CS=T.specs(CS4, CS5, CS6))
    c = Case(script, [first, {V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,#fefefe,白,Q-001\n"}])
    try:
        clone = c.profile(ui_files())
        p = c.run("2", "--ui-profile", "acme/ui", "ui-acme", "ui-v1", "--clone", str(clone))
        got = c.issues(2, "ui-acme")
        out = []
        if p.returncode != 0 or keys(got) != ["トークン:tokens", "部品:CMP-001", "部品:CMP-002"]:
            return [f"UI プロファイル: {keys(got)} {say(p)}"]
        b1, b2 = body(got, "CMP-001"), body(got, "CMP-002")
        if "`@acme/ui` の `AcmeButton`" not in b1 or "対応を足す" in b1:
            out.append("UI プロファイル: 名前で引いた対応が本文に無い")
        head = first_criterion(b2)
        if "UI プロファイル `ui-acme` の層 `部品の対応` に部品 `CMP-002`" not in head:
            out.append(f"UI プロファイル: 対応の無い部品の受入基準の先頭が対応の行でない: {head}")
        if "`release-v2` を含まない" not in b1:
            out.append("UI プロファイル: 範囲の外を本文に書いていない")
        return out
    finally:
        c.close()


def s_ui_id(script):
    """対応の `部品` を ID（CMP-001）で書く——同じく引ける。"""
    c = Case(script, [v1()])
    try:
        clone = c.profile(ui_files(mapping=MAP_HEAD + "MAP-1,ボタン,README.md,CMP-001,@acme/ui,AcmeButton\n"))
        p = c.run("1", "--ui-profile", "acme/ui", "ui-acme", "ui-v1", "--clone", str(clone))
        b = body(c.issues(1, "ui-acme"), "CMP-001")
        return [] if p.returncode == 0 and "`AcmeButton`" in b else [f"ID で引く対応: {say(p)}"]
    finally:
        c.close()


UI_STOPS = {
    "リポジトリが違う": ui_files(ds=DS_HEAD + "DS-1,x,README.md,acme/other,acme-ds,1,\n"),
    "名前が違う": ui_files(ds=DS_HEAD + "DS-1,x,README.md,acme/guide,other-ds,1,\n"),
    "デザインシステムが 2 行": ui_files(ds=DS_HEAD + DS_ROW + "DS-2,y,README.md,acme/guide,acme-ds,1,\n"),
    "部品の対応だけ": ui_files(profile="層,形式の版,ファイル,重ねる先\n部品の対応,1,component-map.csv,\n", ds=None),
    "後ろの列が違う": ui_files(mapping="ID,要約,リンク,部品,名前\nMAP-1,x,README.md,Button,AcmeButton\n"),
    "形式の版が範囲の外": ui_files(profile="層,形式の版,ファイル,重ねる先\nデザインシステム,2,design-system.csv,\n部品の対応,1,component-map.csv,\n"),
    "範囲の書き方": ui_files(ds=DS_HEAD + "DS-1,x,README.md,acme/guide,acme-ds,3,2\n"),
}


def s_ui_stop(script, which: tuple[str, ...] = tuple(UI_STOPS)):
    out = []
    for name in which:
        c = Case(script, [v1()])
        try:
            clone = c.profile(UI_STOPS[name])
            p = c.run("1", "--ui-profile", "acme/ui", "ui-acme", "ui-v1", "--clone", str(clone))
            if p.returncode != 4 or (c.repo / OUT).exists():
                out.append(f"UI プロファイルの {name}: {say(p)}")
        finally:
            c.close()
    return out


def snapshot(root: Path, skip: str) -> dict[str, str]:
    out = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_file() and not rel.startswith(skip) and not rel.startswith(".git/"):
            out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def s_place(script):
    """書く場所——置き場所のほか（正本・ガイドの build/design-system/・UI プロファイルの clone）を変えない。印の無いディレクトリで 5、印があれば作り直す。"""
    c = Case(script, [v1()])
    try:
        out = []
        clone = c.profile(ui_files())
        c.put({"build/design-system/.design-system-site": "印\n", "build/design-system/index.md": "頁\n"}, c.repo)
        before, ui_before = snapshot(c.repo, OUT), snapshot(clone, "~")
        ui_head = c.git(clone, "rev-parse", "HEAD").stdout
        p = c.run("1", "--ui-profile", "acme/ui", "ui-acme", "ui-v1", "--clone", str(clone))
        if p.returncode != 0 or snapshot(c.repo, OUT) != before or snapshot(clone, "~") != ui_before or c.git(clone, "rev-parse", "HEAD").stdout != ui_head:
            out.append(f"置き場所のほかを変えた: {say(p)}")
        target = c.out(1)
        target.mkdir(parents=True)
        (target / "手で置いた.md").write_text("消さない\n", encoding="utf-8")
        q = c.run("1")
        if q.returncode != 5 or (target / "手で置いた.md").read_text(encoding="utf-8") != "消さない\n" or (target / "issues.json").exists():
            out.append(f"印の無いディレクトリ: {say(q)}")
        (target / ".design-system-handoff").write_text("印\n", encoding="utf-8")
        r = c.run("1")
        if r.returncode != 0 or (target / "手で置いた.md").exists() or not (target / "issues.json").is_file():
            out.append(f"印のあるディレクトリを作り直さない: {say(r)}")
        return out
    finally:
        c.close()


def s_violation(script):
    """検査の違反（部品の仕様が無いトークンを指す）——1 で、何も書かない。"""
    bad = "CS-001,CMP-001,primary,通常,color.nothing,color.button.bg,,space.2,Enter・Space で押す,button,Q-001"
    c = Case(script, [v1(CS=T.specs(replace={"CS-001": bad}))])
    try:
        p = c.run("1")
        return [] if p.returncode == 1 and not (c.repo / OUT).exists() else [f"検査の違反: {say(p)}"]
    finally:
        c.close()


def s_hex_case(script):
    """同じ色の表記ゆれ（#ffffff → #FFFFFF）——解いた値は同じなので部品は出ない（トークンは出る）。"""
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,#FFFFFF,白,Q-001\n"}])
    try:
        p = c.run("2")
        got = keys(c.issues(2))
        return [] if p.returncode == 0 and got == ["トークン:tokens"] else [f"表記ゆれ: {got} {say(p)}"]
    finally:
        c.close()


def s_drift_basis(script):
    """別名の先 color.white を根拠 Q-003 で変える——部品の本文の根拠は Q-003（辿った先の変わった行）。"""
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,#fefefe,白,Q-003\n"}])
    try:
        p = c.run("2")
        b = body(c.issues(2), "CMP-001")
        return [] if p.returncode == 0 and "根拠の Q&A: Q-003" in b else [f"別名の先の根拠: {say(p)} {[l for l in b.splitlines() if l.startswith('根拠')]}"]
    finally:
        c.close()


def s_undecided_name(script):
    """部品の名前が未決定のセル（D- と $( を含む）——題と本文に D-001 も表の文字列も出ない。"""
    row = "CMP-001,未定 $(touch x)（D-001）,ボタン,ボタン,操作を起こす,主操作,画面の移動,Q-001"
    c = Case(script, [v1(), {V2 + "components.csv": T.CMP_HEAD + row + "\n"}])
    try:
        p = c.run("2")
        got = c.issues(2)
        item = next((i for i in got if i["key"] == "CMP-001"), None)
        if p.returncode != 0 or item is None:
            return [f"未決定の名前: {keys(got)} {say(p)}"]
        out = []
        if "D-001" in item["body"] or "D-001" in item["title"]:
            out.append("未決定の名前: D-001 が出た")
        if "$(" in item["title"] or "未定" in item["title"]:
            out.append(f"未決定の名前: 題に表の文字列が入った: {item['title']}")
        return out
    finally:
        c.close()


def s_parent_file(script):
    """置き場所の親（build）が普通のファイル——5 で、何も書かない。"""
    c = Case(script, [v1()])
    try:
        (c.repo / "build").write_text("ファイル\n", encoding="utf-8")
        p = c.run("1")
        return [] if p.returncode == 5 and (c.repo / "build").read_text(encoding="utf-8") == "ファイル\n" else [f"親がファイル: {say(p)}"]
    finally:
        c.close()


def s_number_form(script):
    """数の書き方だけ違う（space.2 を 8px → 8.0px）——解いた値は同じなので部品は出ない。"""
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "space.2,基本,dimension,8.0px,余白,Q-001\n"}])
    try:
        p = c.run("2")
        got = keys(c.issues(2))
        return [] if p.returncode == 0 and got == ["トークン:tokens"] else [f"数の書き方: {got} {say(p)}"]
    finally:
        c.close()


def s_undecided_value(script):
    """別名の先の値を未決定のセル（D- つき）にする——部品は出て、解いた値の行に D-001 が出ない。
    合成の型のセルを未決定から別の未決定に変えると、部品が出る（読めないセル同士を同じと読まない）。"""
    out = []
    c = Case(script, [v1(), {V2 + "tokens.csv": T.TOK_HEAD + "color.white,基本,color,未定（D-001）,白,Q-001\n"}])
    try:
        p = c.run("2")
        b = body(c.issues(2), "CMP-001")
        if p.returncode not in (0,) or not b or "D-001" in b:
            out.append(f"未決定の値: {say(p)} {'D-001' in b}")
    finally:
        c.close()
    first = v1(TOK=T.tokens(LINE, 'border.button,部品,border,未定（Q-002）,主ボタンの枠,Q-001'), CS=T.specs(replace={"CS-001": CS_BORDER}))
    c = Case(script, [first, {V2 + "tokens.csv": T.TOK_HEAD + "border.button,部品,border,未定（Q-003）,主ボタンの枠,Q-001\n"}])
    try:
        p = c.run("2")
        got = keys(c.issues(2))
        if p.returncode != 0 or "部品:CMP-001" not in got:
            out.append(f"読めない合成の型の値の変更: {got} {say(p)}")
    finally:
        c.close()
    return out


CASES = {
    "別名の先": s_alias, "解いた値が同じ": s_same, "合成の型": s_composite, "モード": s_mode, "部品の仕様の行": s_spec_row,
    "パターンと規則": s_pattern, "規則だけ": s_rules_only, "v1": s_v1, "消した部品": s_removed, "内部の層": s_internal,
    "コードスパン": s_codespan, "タグの時点": s_tag, "UI プロファイル": s_ui, "ID で引く": s_ui_id, "UI プロファイルで止まる": s_ui_stop,
    "書く場所": s_place, "検査の違反": s_violation, "表記ゆれ": s_hex_case, "別名の先の根拠": s_drift_basis, "未決定の名前": s_undecided_name,
    "親がファイル": s_parent_file, "数の書き方": s_number_form, "未決定の値": s_undecided_value,
}


def run_cases(script: str | None, names) -> list[str]:
    failures = []
    for name in names:
        try:
            found = CASES[name](script)
        except Exception as e:  # noqa: BLE001 — 壊した本体で試料が崩れたら、落ちたと数える
            found = [f"試料が例外で崩れた: {type(e).__name__}: {e}"]
        failures += [f"{name}: {f}" for f in found]
    return failures


# ---- 原本と写し

def md_table(text: str, after: str) -> list[list[str]]:
    rows, started = [], False
    for line in text.split(after, 1)[1].splitlines():
        if line.startswith("|"):
            started = True
            rows.append([cell.strip() for cell in line.strip("|").split("|")])
        elif started:
            break
    return rows[2:]


def copies(handoff_md: str, screen_md: str) -> list[str]:
    h = load(SOURCE, "handoff_copy")
    out = []
    if f"`{h.MARKER_LINE}`" not in handoff_md:
        out.append("印が handoff.md に無い")
    sections = [row[0].strip("`") for row in md_table(handoff_md, "本文の節（この順）:")]
    if tuple(sections) != h.SECTIONS:
        out.append(f"節が handoff.md の表と違う: {sections}")
    for text in (f"`{h.WORK_DIR}/release-v<n>/<UI プロファイルの名前>/`", f"`{h.NO_PROFILE_DIR}/`", f"`{h.OUT_MARKER}`", f"`{h.INDEX_FILE}`",
                 f"`{h.FORMAT_RANGE[0]}` 以上 `{h.FORMAT_RANGE[1]}` 未満"):
        if text not in handoff_md:
            out.append(f"{text} が handoff.md に無い")
    ds = [row[0].strip("`") for row in md_table(screen_md, "### 層 `デザインシステム`")][3:]
    mp = [row[0].strip("`") for row in md_table(screen_md, "### 層 `部品の対応`")][3:]
    if ds != h.DS_COLUMNS:
        out.append(f"層 デザインシステム の後ろの列が screen-spec の原本と違う: {ds}")
    if mp != h.MAP_COLUMNS:
        out.append(f"層 部品の対応 の後ろの列が screen-spec の原本と違う: {mp}")
    return out


def test_copies() -> list[str]:
    handoff_md, screen_md = HANDOFF_MD.read_text(encoding="utf-8"), SCREEN_DS_MD.read_text(encoding="utf-8")
    out = copies(handoff_md, screen_md)
    # 陽性対照: 原本を崩すと食い違いを言う
    if not copies(handoff_md.replace("| `## 参考資料` |", "| `## 資料` |"), screen_md):
        out.append("陽性対照: 節を崩した handoff.md で食い違いを言わない")
    if not copies(handoff_md, screen_md.replace("| `パッケージ` |", "| `包み` |")):
        out.append("陽性対照: 列を崩した screen-spec の原本で食い違いを言わない")
    return out


# ---- 変異

# (名前, 壊す前, 壊した後, 殺すはずの試料の名前)。docstring の「守ること」の行と同じ順（1 行に 2 本のものもある）
MUTATIONS = [
    ("部品の仕様の行の変更を見ない", "if not own and not specs and not drift:", "if not own and not drift:", ["部品の仕様の行"]),
    ("指すトークンの値を見ない", "drift, drift_rows = self.token_drift(refs) if after_row", "drift, drift_rows = ([], []) if after_row", ["別名の先"]),
    ("別名の道筋を比べる", "            return self.resolve(table, target, mode, seen + (name,), visited)\n        if kind in",
     "            k2, v2 = self.resolve(table, target, mode, seen + (name,), visited)\n            return (k2, f\"{target} {v2}\")\n        if kind in", ["解いた値が同じ"]),
    ("合成の型の中の別名をたどらない", "if isinstance(item, str) and chk.ALIAS.fullmatch(item):", "if False:", ["合成の型"]),
    ("トークンの本文を作らない", "if self.changes[chk.TOKENS]:", "if False:", ["別名の先"]),
    ("パターンの本文を作らない", "for change in self.changes[chk.PATTERNS]:", "for change in self.changes[chk.PATTERNS][:0]:", ["パターンと規則"]),
    ("規則を並べない", "        if not rules:\n            return []", "        if True:\n            return []", ["パターンと規則"]),
    ("引き渡すものが無くても書く", "    if not issues:\n        raise Stop(3", "    if False:\n        raise Stop(3", ["規則だけ"]),
    ("前のリリースが無いと自分と比べる", "return max(lower) if lower else None", "return max(lower) if lower else n", ["v1"]),
    ("印を置かない", "lines = [MARKER_LINE, \"\", SECTIONS[0]", "lines = [\"\", SECTIONS[0]", ["v1"]),
    ("節の順を変える", "lines += self.references(refs)\n        lines += [\"\", SECTIONS[4], \"\"]",
     "lines += [\"\", SECTIONS[4], \"\"]\n        lines += self.references(refs)", ["v1"]),
    ("仕様の行を 1 つだけ", "for skey, srow in self.spec_rows(self.after, key).items():", "for skey, srow in list(self.spec_rows(self.after, key).items())[:1]:", ["v1"]),
    ("消えた部品を撤去にしない", "        if comp[\"status\"] == dv.REMOVED:\n            criteria.append", "        if False:\n            criteria.append", ["消した部品"]),
    ("対応の行を先頭に置かない", "if not mapped and comp[\"status\"] != dv.REMOVED:", "if False:", ["別名の先", "UI プロファイル"]),
    ("対応を ID だけで引く", "names = {key, row.get(\"名前\", \"\").strip()}", "names = {key}", ["UI プロファイル"]),
    ("D- を外さない", "        if not self.internal_re.search(text):\n            return text.strip()", "        if True:\n            return text.strip()", ["内部の層"]),
    ("根拠の番号を出さない", "for no in self.shared_re.findall((row or {}).get(\"根拠\", \"\")):", "for no in []:", ["内部の層"]),
    ("コードスパンの区切りを伸ばさない", "    fence = \"`\" * (max(", "    fence = \"`\" * 0 + \"`\" or (max(", ["コードスパン"]),
    ("別のデザインシステムでも止めない", "!= ds_repo or ds.get(\"名前\", \"\").strip() != ds_name:", "!= ds_repo and ds.get(\"名前\", \"\").strip() != ds_name:",
     ["UI プロファイルで止まる"]),
    ("2 行でも止めない", "if len(layers[LAYER_DS]) != 1:", "if len(layers[LAYER_DS]) < 1:", ["UI プロファイルで止まる"]),
    ("部品の対応だけでも止めない", "        if layers[LAYER_MAP] is not None:\n            raise Stop(4", "        if False:\n            raise Stop(4", ["UI プロファイルで止まる"]),
    ("後ろの列を見ない", "if head[3:] != columns:", "if False:", ["UI プロファイルで止まる"]),
    ("形式の版の範囲を広げる", "FORMAT_RANGE = (\"1\", \"2\")", "FORMAT_RANGE = (\"1\", \"3\")", ["UI プロファイルで止まる"]),
    ("範囲の外を書かない", "inside = int(ds[\"下限\"]) <= self.n and", "inside = True or", ["UI プロファイル"]),
    ("作業ツリーを読む", "src_canon = tmp / name", "src_canon = root / name", ["タグの時点"]),
    ("印の無いディレクトリに書く", "if any(out.iterdir()) and not (out / OUT_MARKER).is_file():", "if False:", ["書く場所"]),
    ("印のあるディレクトリを消さない", "    if out.exists():\n        shutil.rmtree(out)\n    out.mkdir(parents=True)",
     "    out.mkdir(parents=True, exist_ok=True)", ["書く場所"]),
    ("検査の違反でも作る", "if result == 1:", "if result == 99:", ["検査の違反"]),
    ("表記ゆれを直さずに比べる", "if self.canonical(kb, vb) == self.canonical(ka, va):", "if (kb, vb) == (ka, va):", ["表記ゆれ"]),
    ("辿った行の根拠を出さない", "                                 + comp[\"drift_rows\"])", "                                 + [])", ["別名の先の根拠"]),
    ("題に生の名前を入れる", "label = f\"{titled}（{key}）\" if titled else key", "label = f\"{name}（{key}）\"", ["未決定の名前"]),
    ("名前の D- を外さない", "name = self.clean(row.get(\"名前\", \"\"))", "name = row.get(\"名前\", \"\").strip()", ["未決定の名前"]),
    ("数の書き方を揃えない", "        return json.dumps([kind, numbers(norm)], ensure_ascii=False, sort_keys=True)",
     "        return json.dumps([kind, norm], ensure_ascii=False, sort_keys=True)", ["数の書き方"]),
    ("解いた値の行の D- を外さない", "{code(self.clean(before))} → {code(self.clean(after))}", "{code(before)} → {code(after)}", ["未決定の値"]),
    ("読めない合成の型のセルを直して比べる", "        if kind in self.chk.COMPOSITE_TYPES and isinstance(data, str):\n            norm = data",
     "        if False:\n            norm = data", ["未決定の値"]),
    ("親がファイルでも通す", "if parent != out and parent.exists() and not parent.is_dir():", "if False:", ["親がファイル"]),
]


def guard_lines(source: str) -> int:
    doc = source.split('"""', 2)[1]
    block = doc.split("**守ること**:", 1)[1].split("**守らないもの**", 1)[0]
    return sum(1 for line in block.splitlines() if line.startswith("- "))


def test_mutations() -> list[str]:
    source = SOURCE.read_text(encoding="utf-8")
    failures = []
    if len(MUTATIONS) < guard_lines(source):
        failures.append(f"変異 {len(MUTATIONS)} 本が docstring の「守ること」の行 {guard_lines(source)} より少ない")
    for label, old, new, names in MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        if not run_cases(source.replace(old, new), names):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    print(f"  変異: {len(MUTATIONS)} 本（「守ること」の行 {guard_lines(source)}）")
    return failures


def main() -> int:
    failures: list[str] = []
    for label, fn in (("試料", lambda: run_cases(None, CASES)), ("原本と写し", test_copies), ("変異", test_mutations)):
        found = fn()
        failures += [f"{label}: {f}" for f in found]
        print(f"  {label}: {'OK' if not found else f'NG {len(found)} 件'}")
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: handoff.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
