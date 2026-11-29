#!/usr/bin/env python3
"""`build-outputs.py`（design-system の生成器——索引・DTCG のトークン・描画キット。#1619）の回帰テスト。

    python3 scripts/test-build-outputs.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/build-outputs.py`）。検査（`check-design-system.py`）と spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/design-system/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べ、`python3 -I` で走らせる。
試料の表は `test-check-design-system.py` の `base()` を読み込んで使う（写さない）。

見るもの（計画ファイル `docs/plans/issue-1619.md` の受入基準 A1〜A14）:

1. **作る・`--check`**——書いたもの（10 個）・書いた直後の `--check` が 0・作り直して同じバイト・DTCG（2025.10 の形・入れ子・別名・モードごとのファイル）・CSS（モードごとの全部の宣言・typography の分け方）・索引の中身（A2・A3・A7）。
2. **検査の違反（1）では書かず比べない・未決定（3）では作る**（A1）、**未決定のセルの出し方**（A8）。
3. **置き場所の印**——印の無い同じ名前のディレクトリ・印に無い同じ名前のファイル・シンボリックリンク・印の中身の誤りで 5、1 つも書かない。空のディレクトリは作る（A4）。
4. **古い生成物**——表を変える・生成物を変える・消す・余分なファイル・モードを減らす で `--check` が 3、作り直せば 0 で古いものが消える（A3）。
5. **リンクの版**（v1・v2）と、**本物の spec-loop の `external-profile.py check`** がタグの時点で 4 層とも 0（リンクを切った陽性対照で 1）（A5・A6）。
6. **終了コード**（A13）、**描画キット**の文字列の約束と、`node` があれば偽の DOM で走らせた振る舞い（A9。無ければ「走らせていない」と言い、その変異は数えない）。
7. **本体の定数が `references/outputs.md` と一致する**（崩すと落ちる。A11）、生成器が書くのは生成物だけ（A12）。
8. **同じ入力から同じバイトと DTCG の往復**——標準ライブラリの `random` で生成した表（Hypothesis は依存に無い——計画ファイルの表の代替の記録）。seed は毎回変え、出力に出す（A2・A7・A14）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。
git は `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で走らせる。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなることを確かめる（壊す箇所が本体にちょうど 1 回現れることを先に見る）。
"""
from __future__ import annotations

import csv
import importlib.util
import io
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
PLUGIN = REAL_REPO / "plugins" / "design-system"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
TARGET = "build-outputs.py"
CANON = "design-system"
OUTPUTS_MD = PLUGIN / "references" / "outputs.md"
NODE = shutil.which("node")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load(REAL_REPO / "scripts" / "test-check-design-system.py", "test_check_design_system_t")


def row(*cells) -> str:
    buffer = io.StringIO()
    csv.writer(buffer, lineterminator="").writerow([c if isinstance(c, str) else json.dumps(c, ensure_ascii=False) for c in cells])
    return buffer.getvalue()


EXTRA = [
    row("border.default", "基本", "border", {"color": "{color.gray.900}", "width": "1px", "style": "solid"}, "枠", "Q-001"),
    row("shadow.card", "基本", "shadow", [{"color": "#00000033", "offsetX": "0px", "offsetY": "2px", "blur": "4px", "spread": "0px"}], "影", "Q-001"),
    row("type.body", "基本", "typography", {"fontFamily": "\"Noto Sans JP\", sans-serif", "fontSize": "16px", "fontWeight": "regular",
                                          "letterSpacing": "0px", "lineHeight": 1.5}, "本文", "Q-001"),
    row("color.gray.900@ダーク", "基本", "color", "#eeeeee", "濃い灰（ダーク）", "Q-001"),
    row("color.undecided", "基本", "color", "未定（Q-002）", "決めていない色", "Q-001"),
]
SAMPLE = T.base(TOK=T.tokens(*EXTRA), SET=T.DARK)
NAME = "acme-ds"
GEN = f"spec-profile/{NAME}/"
EXPECTED = sorted([GEN + f for f in (".design-system", "profile.csv", "components.csv", "patterns.csv", "rules.csv", "references.csv")]
                  + [f"tokens/{NAME}.tokens.json", f"tokens/{NAME}.ダーク.tokens.json", "kit/kit.css", "kit/kit.js"])


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "SPEC_PROFILE_CLONE", "PYTHONDONTWRITEBYTECODE", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


def stage(tmp: Path, script: str | None = None) -> Path:
    plugins = tmp / "plugins"
    shutil.copytree(PLUGIN, plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
    (plugins / "spec-loop").mkdir(parents=True)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
    if script is not None:
        (plugins / "design-system" / "scripts" / TARGET).write_text(script, encoding="utf-8")
    return plugins


def write_repo(tmp: Path, files: dict[str, str], line: bool = True) -> Path:
    repo = tmp / "repo"
    canon = repo / CANON
    canon.mkdir(parents=True)
    if line:
        (repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
    for path, text in files.items():
        target = canon / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return canon


def snapshot(root: Path) -> dict[str, bytes | None]:
    return {str(p.relative_to(root)): (p.read_bytes() if p.is_file() and not p.is_symlink() else None) for p in sorted(root.rglob("*"))}


def outputs_of(repo: Path) -> dict[str, bytes]:
    found = {}
    for top in ("spec-profile", "tokens", "kit"):
        for p in sorted((repo / top).rglob("*")) if (repo / top).is_dir() else []:
            if p.is_file():
                found[p.relative_to(repo).as_posix()] = p.read_bytes()
    return found


def run(plugins: Path, canon: Path, args: tuple = (), env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), str(canon), *args],
                          capture_output=True, text=True, env=env, timeout=180)


class Case:
    """1 つの試料の一時ディレクトリ。"""

    def __init__(self, script: str | None, files: dict[str, str], line: bool = True) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.dir.name)
        self.plugins = stage(self.tmp, script)
        self.canon = write_repo(self.tmp, files, line)
        self.repo = self.canon.parent
        self.env = clean_env(self.tmp)

    def run(self, *args: str) -> subprocess.CompletedProcess:
        return run(self.plugins, self.canon, args, self.env)

    def close(self) -> None:
        self.dir.cleanup()


def say(proc: subprocess.CompletedProcess) -> str:
    return f"{proc.returncode} {(proc.stdout + proc.stderr)[-700:]}"


def tokens_json(repo: Path, mode: str | None = None) -> dict:
    name = f"{NAME}.{mode}" if mode else NAME
    return json.loads((repo / "tokens" / f"{name}.tokens.json").read_text(encoding="utf-8"))


def at(tree: dict, dotted: str) -> dict | None:
    node = tree
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


# ---- 試料

def s_basic(script: str | None = None) -> list[str]:
    """作る・--check・作り直し・DTCG・CSS・索引（A2・A3・A7・A8・A12）。"""
    p: list[str] = []
    c = Case(script, SAMPLE)
    try:
        plugin_before = snapshot(c.plugins)
        canon_before = snapshot(c.canon)
        proc = c.run()
        if proc.returncode != 0 or "未決定 1 件" not in proc.stdout:
            return [f"作る: {say(proc)}（期待 0 と未決定 1 件）"]
        written = outputs_of(c.repo)
        if sorted(written) != EXPECTED:
            p.append(f"書いたもの {sorted(written)}（期待 {EXPECTED}）")
        if snapshot(c.plugins) != plugin_before or snapshot(c.canon) != canon_before:
            p.append("プラグインか正本が変わった（__pycache__ を含む）")
        if [x for x in c.tmp.rglob("__pycache__")]:
            p.append("__pycache__ を書いた")
        check = c.run("--check")
        if check.returncode != 0:
            p.append(f"書いた直後の --check: {say(check)}")
        again = c.run()
        if again.returncode != 0 or outputs_of(c.repo) != written or "書き換えた 0" not in again.stdout:
            p.append(f"作り直しが同じバイトでない: {say(again)}")
        light, dark = tokens_json(c.repo), tokens_json(c.repo, "ダーク")
        blue = at(light, "color.blue.600")
        if blue != {"$type": "color", "$value": {"colorSpace": "srgb", "components": [0, 0.3333, 1], "alpha": 1, "hex": "#0055ff"}, "$description": "主の青"}:
            p.append(f"color.blue.600: {blue}")
        if at(light, "space.2") != {"$type": "dimension", "$value": {"value": 8, "unit": "px"}, "$description": "余白"}:
            p.append(f"space.2: {at(light, 'space.2')}")
        if (at(light, "motion.fast") or {}).get("$value") != {"value": 150, "unit": "ms"}:
            p.append(f"motion.fast: {at(light, 'motion.fast')}")
        if (at(light, "ease.out") or {}).get("$value") != [0, 0, 0.58, 1] or (at(light, "font.bold") or {}).get("$value") != 700:
            p.append("cubicBezier か fontWeight の $value")
        if (at(light, "color.button.fg") or {}).get("$value") != "{color.text.on-primary}":
            p.append("別名が {…} のままでない")
        body = (at(light, "type.body") or {}).get("$value")
        if body != {"fontFamily": ["Noto Sans JP", "sans-serif"], "fontSize": {"value": 16, "unit": "px"}, "fontWeight": "regular",
                    "letterSpacing": {"value": 0, "unit": "px"}, "lineHeight": 1.5}:
            p.append(f"typography: {body}")
        border = (at(light, "border.default") or {}).get("$value")
        if border != {"color": "{color.gray.900}", "width": {"value": 1, "unit": "px"}, "style": "solid"}:
            p.append(f"border: {border}")
        shadow = (at(light, "shadow.card") or {}).get("$value")
        if not isinstance(shadow, list) or shadow[0]["color"]["alpha"] != 0.2 or shadow[0]["offsetY"] != {"value": 2, "unit": "px"}:
            p.append(f"shadow: {shadow}")
        if (at(light, "color.gray.900") or {}).get("$value", {}).get("hex") != "#111111" or (at(dark, "color.gray.900") or {}).get("$value", {}).get("hex") != "#eeeeee":
            p.append("モードのファイルでモードの行が置き換わらない")
        if (at(dark, "color.gray.900") or {}).get("$description") != "濃い灰（ダーク）" or at(dark, "color.blue.600") != blue:
            p.append("モードのファイルが全部のトークンを持たないか、説明を置き換えない")
        undecided = at(light, "color.undecided")
        if undecided != {"$type": "color", "$value": "未定（Q-002）", "$description": "決めていない色", "$extensions": {"design-system": {"未決定": ["値"]}}}:
            p.append(f"未決定のトークン: {undecided}")
        css = (c.repo / "kit/kit.css").read_text(encoding="utf-8")
        blocks = css.split("[data-ds-mode=\"ダーク\"] {")
        if len(blocks) != 2 or ":root, [data-ds-mode=\"ライト\"] {" not in blocks[0]:
            p.append("CSS のモードの選択子")
        else:
            if "--color-gray-900: #111111;" not in blocks[0] or "--color-gray-900: #eeeeee;" not in blocks[1]:
                p.append("CSS のモードの値")
            if "--color-button-fg: var(--color-text-on-primary);" not in blocks[1]:
                p.append("CSS の既定でないモードが全部の宣言を持たない")
        for line in ("--type-body-font-family: \"Noto Sans JP\", sans-serif;", "--type-body-font-weight: 400;", "--type-body-line-height: 1.5;",
                     "--border-default: 1px solid var(--color-gray-900);", "--shadow-card: 0px 2px 4px 0px #00000033;",
                     "--ease-out: cubic-bezier(0, 0, 0.58, 1);", "/* --color-undecided: 未決定（tokens.csv の 値） */"):
            if line not in css:
                p.append(f"CSS に {line!r} が無い")
        if "Q-002" in css or "--color-undecided:" in css.replace("/* --color-undecided:", ""):
            p.append("CSS に未決定のセルの値を書いた")
        comps = (c.repo / GEN / "components.csv").read_text(encoding="utf-8")
        if comps != "ID,要約,リンク,名前,項目の種類\nCMP-001,ボタン,design-system/v1/requirements/design/data/components.csv,Button,ボタン\n":
            p.append(f"索引の部品: {comps!r}")
        refs = (c.repo / GEN / "references.csv").read_text(encoding="utf-8")
        for want in (f"tokens,DTCG のトークン（既定のモード ライト）,tokens/{NAME}.tokens.json", f"tokens@ダーク,DTCG のトークン（モード ダーク）,tokens/{NAME}.ダーク.tokens.json",
                     "kit-css,描画キットの CSS,kit/kit.css", "kit-js,描画キットの描き方,kit/kit.js"):
            if want not in refs:
                p.append(f"索引の参照に {want!r} が無い")
        profile = (c.repo / GEN / "profile.csv").read_text(encoding="utf-8")
        if profile != "層,形式の版,ファイル,重ねる先\n部品,1,components.csv,\nパターン,1,patterns.csv,\n規則,1,rules.csv,\n参照,1,references.csv,\n":
            p.append(f"profile.csv: {profile!r}")
        marker = (c.repo / GEN / ".design-system").read_text(encoding="utf-8").splitlines()
        if [m for m in marker if not m.startswith("#")] != sorted(e for e in EXPECTED if not e.startswith(GEN)):
            p.append(f"印の中身: {marker}")
    finally:
        c.close()
    return p


def s_violation(script: str | None = None) -> list[str]:
    """検査の違反では書かず比べない（A1）。未決定（3）だけなら作る（A1）。"""
    p = []
    for label, files in (("表が 1 つ無い", T.base(PAT=None)), ("合成の型が JSON でない", T.base(TOK=T.tokens("border.bad,基本,border,1px solid #000,枠,Q-001")))):
        c = Case(script, files)
        try:
            before = snapshot(c.tmp)
            for args in ((), ("--check",)):
                proc = c.run(*args)
                if proc.returncode != 1 or "作らない" not in proc.stdout:
                    p.append(f"{label} {args}: {say(proc)}（期待 1）")
            if snapshot(c.tmp) != before:
                p.append(f"{label}: 違反なのに書いた")
        finally:
            c.close()
    c = Case(script, T.base(CMP=T.csv_of(T.CMP_HEAD, ["CMP-001,Button,未定（Q-002）,ボタン,操作を起こす,主操作,画面の移動,Q-001"])))
    try:
        proc = c.run()
        comps = (c.repo / GEN / "components.csv").read_text(encoding="utf-8") if (c.repo / GEN / "components.csv").is_file() else ""
        if proc.returncode != 0 or "CMP-001,未定（Q-002）," not in comps:
            p.append(f"未決定（3）で作らないか、索引にセルをそのまま写さない: {say(proc)} {comps!r}")
    finally:
        c.close()
    return p


def s_protect(script: str | None = None) -> list[str]:
    """置き場所の印（A4）。"""
    p = []

    def expect5(label: str, prepare) -> None:
        c = Case(script, SAMPLE)
        try:
            prepare(c)
            before = snapshot(c.tmp)
            for args in ((), ("--check",)):
                proc = c.run(*args)
                if proc.returncode != 5:
                    p.append(f"{label} {args}: {say(proc)}（期待 5）")
            if snapshot(c.tmp) != before:
                p.append(f"{label}: 5 なのに書いた・消した")
        finally:
            c.close()

    def hand_profile(c):
        (c.repo / GEN).mkdir(parents=True)
        (c.repo / GEN / "profile.csv").write_text("層,形式の版,ファイル,重ねる先\n画面,1,screens/*.csv,web-spa\n", encoding="utf-8")

    def hand_kit(c):
        (c.repo / "kit").mkdir()
        (c.repo / "kit/kit.css").write_text("/* 手で書いた */\n", encoding="utf-8")

    def built_then(change):
        def prepare(c):
            proc = c.run()
            if proc.returncode != 0:
                p.append(f"準備の作る: {say(proc)}")
            change(c)
        return prepare

    def bad_marker(c):
        path = c.repo / GEN / ".design-system"
        path.write_text(path.read_text(encoding="utf-8") + "CLAUDE.md\n", encoding="utf-8")

    def link_tokens(c):
        (c.tmp / "elsewhere").mkdir()
        os.symlink(c.tmp / "elsewhere", c.repo / "tokens")

    def drop_marker(c):
        (c.repo / GEN / ".design-system").unlink()

    def hand_mode_file(c):
        (c.repo / "tokens" / f"{NAME}.夜.tokens.json").write_text("{}\n", encoding="utf-8")
        path = c.repo / GEN / ".design-system"  # 印には並ばない手のファイルを、モードを足して作らせる
        settings = c.canon / "v1/requirements/design/settings.csv"
        settings.write_text(settings.read_text(encoding="utf-8").replace("ライト、ダーク", "ライト、ダーク、夜"), encoding="utf-8")
        assert path.is_file()

    expect5("印の無い同じ名前のディレクトリ", hand_profile)
    expect5("印に無い同じ名前のファイル", hand_kit)
    expect5("印の中身にほかの行", built_then(bad_marker))
    expect5("置き場所がシンボリックリンク", link_tokens)
    expect5("印を消した生成器のディレクトリ", built_then(drop_marker))
    expect5("印に並ばない手のファイルと同じ名前を作る", built_then(hand_mode_file))
    c = Case(script, SAMPLE)
    try:
        (c.repo / GEN).mkdir(parents=True)
        (c.repo / "tokens").mkdir()
        (c.repo / "tokens" / "other.json").write_text("手\n", encoding="utf-8")
        proc = c.run()
        if proc.returncode != 0:
            p.append(f"空のディレクトリで作らない: {say(proc)}")
        if (c.repo / "tokens" / "other.json").read_text(encoding="utf-8") != "手\n":
            p.append("印に無いほかのファイルを変えた")
    finally:
        c.close()
    return p


def s_stale(script: str | None = None) -> list[str]:
    """古い生成物（A3）。"""
    p = []

    def stale(label: str, change, mention: str) -> None:
        c = Case(script, SAMPLE)
        try:
            proc = c.run()
            if proc.returncode != 0:
                p.append(f"{label} 準備: {say(proc)}")
                return
            change(c)
            check = c.run("--check")
            if check.returncode != 3 or mention not in check.stdout:
                p.append(f"{label}: --check {say(check)}（期待 3 と {mention!r}）")
            fix = c.run()
            again = c.run("--check")
            if fix.returncode != 0 or again.returncode != 0:
                p.append(f"{label}: 作り直した後の --check {say(again)}")
            if sorted(outputs_of(c.repo)) != sorted(set(EXPECTED) - ({f"tokens/{NAME}.ダーク.tokens.json"} if "モード" in label else set())):
                p.append(f"{label}: 作り直した後のファイル {sorted(outputs_of(c.repo))}")
        finally:
            c.close()

    def edit_table(c):
        path = c.canon / "v1/requirements/design/data/tokens.csv"
        path.write_text(path.read_text(encoding="utf-8").replace("#0055ff", "#0044ee"), encoding="utf-8")

    def edit_output(c):
        (c.repo / "kit/kit.css").write_text("/* 手で直した */\n", encoding="utf-8")

    def remove_output(c):
        (c.repo / GEN / "rules.csv").unlink()

    def extra_file(c):
        (c.repo / GEN / "old.csv").write_text("ID,要約,リンク\n", encoding="utf-8")

    def fewer_modes(c):
        settings = c.canon / "v1/requirements/design/settings.csv"
        settings.write_text(settings.read_text(encoding="utf-8").replace("ライト、ダーク", "ライト"), encoding="utf-8")
        tokens = c.canon / "v1/requirements/design/data/tokens.csv"
        tokens.write_text("".join(l for l in tokens.read_text(encoding="utf-8").splitlines(keepends=True) if "@ダーク" not in l), encoding="utf-8")

    stale("表を変える", edit_table, f"tokens/{NAME}.tokens.json: 今の表から作るものと違う")
    stale("生成物を手で変える", edit_output, "kit/kit.css: 今の表から作るものと違う")
    stale("生成物を消す", remove_output, f"{GEN}rules.csv: 無い")
    stale("生成器のディレクトリに余分なファイル", extra_file, f"{GEN}old.csv: 生成器のディレクトリの中の作らないもの")
    stale("モードを減らす", fewer_modes, f"tokens/{NAME}.ダーク.tokens.json: 前の印が並べたが、今は作らない")
    return p


V2_FILES = T.base(**{
    "v1/requirements/design/CMP-001.md": "# ボタン\n\n主ボタン（Q-001）\n",
    T.CMP: T.csv_of(T.CMP_HEAD, T.COMPONENTS + ["CMP-002,Link,リンク,ボタン,移る,移動,,Q-001"]),
    T.PAT: T.csv_of(T.PAT_HEAD, ["PAT-001,確認ダイアログ,消す前,CMP-001・CMP-002,モーダル。Esc で閉じる,ダイアログの実体,Q-001".replace("・", "、")]),
    "v2/requirements/design/data/components.csv": T.csv_of(T.CMP_HEAD, ["CMP-001,Button,主ボタン,ボタン,操作を起こす,主操作,画面の移動,Q-001",
                                                                       "CMP-003,Chip,チップ,表示,選ぶ,絞り込み,,Q-001"]),
})


def s_links(script: str | None = None) -> list[str]:
    """リンクの版（A6）と、本物の spec-loop の external-profile.py（A5）。"""
    p = []
    c = Case(script, V2_FILES)
    try:
        proc = c.run()
        if proc.returncode != 0:
            return [f"作る: {say(proc)}"]
        rows = list(csv.DictReader(io.StringIO((c.repo / GEN / "components.csv").read_text(encoding="utf-8"))))
        links = {r["ID"]: r["リンク"] for r in rows}
        want = {"CMP-001": f"{CANON}/v1/requirements/design/CMP-001.md", "CMP-002": f"{CANON}/v1/requirements/design/data/components.csv",
                "CMP-003": f"{CANON}/v2/requirements/design/data/components.csv"}
        if links != want:
            p.append(f"部品のリンク {links}（期待 {want}）")
        if [r["要約"] for r in rows] != ["主ボタン", "リンク", "チップ"]:
            p.append(f"要約が重ねた全体の値でない: {[r['要約'] for r in rows]}")
        for key, link in links.items():
            target = c.repo / link
            if not target.is_file() or (link.endswith(".csv") and f"\n{key}," not in target.read_text(encoding="utf-8")):
                p.append(f"{key} のリンク先 {link} にその行が無い")
        rules = list(csv.DictReader(io.StringIO((c.repo / GEN / "rules.csv").read_text(encoding="utf-8"))))
        if [r["リンク"] for r in rules] != [f"{CANON}/v1/requirements/design/data/rules.csv"]:
            p.append(f"規則のリンク: {rules}")
        env = c.env
        git = lambda *a: subprocess.run(["git", "-C", str(c.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                                         "-c", "tag.gpgsign=false", *a], capture_output=True, text=True, env=env, timeout=60)
        for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "v1"), ("tag", "release-v1")):
            r = git(*args)
            if r.returncode != 0:
                return p + [f"git {args}: {r.stderr[-300:]}"]
        layers = [a for layer in ("部品", "パターン", "規則", "参照") for a in ("--layer", f"{layer}=1,2")]
        ext = SPEC_LOOP / "scripts" / "external-profile.py"

        def check(tag: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, "-I", str(c.plugins / "spec-loop" / "scripts" / ext.name), "check", "--repo", "acme/guide", "--clone", str(c.repo),
                                   "--profile", NAME, "--tag", tag, *layers], capture_output=True, text=True, env=env, timeout=120)
        good = check("release-v1")
        if good.returncode != 0:
            p.append(f"external-profile.py check（release-v1）: {say(good)}（期待 0）")
        # 陽性対照: 索引が指す散文を消すと、切れたリンクで 1
        for args in (("rm", "-q", f"{CANON}/v1/requirements/design/CMP-001.md"), ("commit", "-q", "-m", "drop"), ("tag", "release-v2")):
            git(*args)
        broken = check("release-v2")
        if broken.returncode != 1 or "CMP-001" not in broken.stdout:
            p.append(f"陽性対照（散文を消す）: external-profile.py が {say(broken)}（期待 1 と CMP-001）")
    finally:
        c.close()
    return p


def s_codes(script: str | None = None) -> list[str]:
    """終了コード（A13）。"""
    p = []
    cases = [
        ("デザインの表が無い: 1", T.base(TOK=None, CMP=None, CS=None, PAT=None, RUL=None, SET=None, PRO=None), True, (), 1, "作るものが無い"),
        ("名前が未定: 1", T.base(SET="項目,値\n名前,未定（Q-002）\n表示名,ACME\n"), True, (), 1, "名前 が決まっていない"),
        ("正本のディレクトリの行が無い: 2", SAMPLE, False, (), 2, "CLAUDE.md の行（docs）と違う"),
        ("引数が多い: 2", SAMPLE, True, ("extra",), 2, "usage"),
        ("--check が 2 つ: 2", SAMPLE, True, ("--check", "--check"), 2, "--check は 1 つ"),
        ("spec-loop でないものを名指す: 4", SAMPLE, True, ("--spec-loop", "/"), 4, "spec-loop のプラグインの根でない"),
    ]
    for label, files, line, args, code, mention in cases:
        c = Case(script, files, line)
        try:
            before = snapshot(c.tmp)
            proc = c.run(*args)
            if proc.returncode != code or mention not in proc.stdout + proc.stderr:
                p.append(f"{label}: {say(proc)}")
            if snapshot(c.tmp) != before:
                p.append(f"{label}: 書いた")
        finally:
            c.close()
    with tempfile.TemporaryDirectory() as t:
        plugins = stage(Path(t), script)
        proc = run(plugins, Path(t) / "nope", (), clean_env(Path(t)))
        if proc.returncode != 2:
            p.append(f"正本のディレクトリが無い: {say(proc)}")
    return p


KIT_FILES = T.base(
    TOK=T.tokens(EXTRA[0], EXTRA[1], row("font.weird", "基本", "fontFamily", "</style><script>x", "閉じを試す", "Q-001")),
    CS=T.specs("CS-004,CMP-001,</script><b>,通常,color.button.fg,color.button.bg,border.default,shadow.card,Enter で押す,button,Q-001",
               "CS-005,CMP-001,primary,選択,未定（Q-002）,color.button.bg,,,Enter で押す,button,Q-001"),
)
NODE_HARNESS = r"""
const fs = require("fs"), vm = require("vm");
const code = fs.readFileSync(process.argv[2], "utf8");
function el(doc, tag) {
  return {tag, ownerDocument: doc, attrs: {}, children: [], className: "", textContent: "",
          style: {props: {}, setProperty(k, v) { this.props[k] = v; }},
          setAttribute(k, v) { this.attrs[k] = String(v); }, appendChild(c) { this.children.push(c); }};
}
const doc = {createElement(tag) { return el(doc, tag); }};
const ctx = vm.createContext({});
vm.runInContext(code, ctx);
const kit = ctx.DesignSystemKit, target = doc.createElement("div");
const pick = e => ({cls: e.className, attrs: e.attrs, style: e.style.props, text: e.textContent});
const out = {globals: Object.keys(ctx), components: kit.components(),
  focus: pick(kit.render(target, "Button", {variation: "primary", state: "フォーカス"})),
  byId: pick(kit.render(target, "CMP-001", {label: "押す"})),
  unknown: pick(kit.render(target, "Nope")),
  noState: pick(kit.render(target, "Button", {variation: "primary", state: "ホバー"})),
  undecided: pick(kit.render(target, "Button", {variation: "primary", state: "選択"})),
  framed: pick(kit.render(target, "Button", {variation: "</script><b>"})),
  children: target.children.length};
process.stdout.write(JSON.stringify(out));
"""


def s_kit(script: str | None = None) -> list[str]:
    """描画キットの約束（A9）。"""
    p = []
    c = Case(script, KIT_FILES)
    try:
        proc = c.run()
        if proc.returncode != 0:
            return [f"作る: {say(proc)}"]
        css = (c.repo / "kit/kit.css").read_text(encoding="utf-8")
        js = (c.repo / "kit/kit.js").read_text(encoding="utf-8")
        for text, name in ((css, "kit.css"), (js, "kit.js")):
            for bad in ("url(", "@import", "http:", "https:", "fetch(", "XMLHttpRequest", "import(", "require(", "document", "window"):
                if bad in text:
                    p.append(f"{name} に {bad!r}（外を読む・大域を触る）")
        if "</style" in css.lower() or "</script" in js.lower() or "\u2028" in js:
            p.append("HTML に埋め込むと閉じる文字列がある")
        if '--font-weird: "\\3c /style>\\3c script>x";' not in css:
            p.append("fontFamily の < を CSS の文字列でたどれる形にしていない")
        if js.count("root.DesignSystemKit =") != 1 or re.search(r"\broot\.(?!DesignSystemKit\b)", js):
            p.append("大域に置く名前が DesignSystemKit の 1 つでない")
        if not NODE:
            print("  描画キット: node が無い——走らせていない（文字列の約束だけ見た）")
            return p
        harness = c.tmp / "harness.js"
        harness.write_text(NODE_HARNESS, encoding="utf-8")
        r = subprocess.run([NODE, str(harness), str(c.repo / "kit/kit.js")], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return p + [f"node: {r.stderr[-500:]}"]
        out = json.loads(r.stdout)
        if out["globals"] != ["DesignSystemKit"]:
            p.append(f"大域の名前: {out['globals']}")
        if out["components"] != ["Button"] or out["children"] != 6:
            p.append(f"components()・描く先: {out['components']} {out['children']}")
        focus = out["focus"]
        if focus["cls"] != "ds-part" or focus["attrs"] != {"data-ds-component": "Button", "data-ds-variation": "primary", "data-ds-state": "フォーカス"} \
                or focus["style"] != {"color": "var(--color-button-fg)", "background-color": "var(--color-button-bg)"} or focus["text"] != "Button":
            p.append(f"描いた要素: {focus}")
        if out["byId"]["attrs"].get("data-ds-state") != "通常" or out["byId"]["text"] != "押す":
            p.append(f"部品ID・既定の状態・label: {out['byId']}")
        for key in ("unknown", "noState"):
            if out[key]["cls"] != "ds-part ds-error" or "data-ds-error" not in out[key]["attrs"]:
                p.append(f"表に無いものに誤りの要素を返さない（{key}）: {out[key]}")
        und = out["undecided"]
        if und["attrs"].get("data-ds-undecided") != "文字色" or "color" in und["style"] or und["style"].get("background-color") != "var(--color-button-bg)":
            p.append(f"未決定の列: {und}")
        framed = out["framed"]
        if framed["style"].get("border") != "var(--border-default)" or framed["style"].get("box-shadow") != "var(--shadow-card)" \
                or framed["attrs"].get("data-ds-variation") != "</script><b>":
            p.append(f"枠線・ほかのトークン・< を含むバリエーション: {framed}")
    finally:
        c.close()
    return p


MORE_FILES = T.base(
    TOK=T.tokens(row("n.tiny", "基本", "number", "0.00004", "小さい数", "Q-001"), row("d.half", "基本", "dimension", "0.03125rem", "半分", "Q-001"),
                 row("color.undecided", "基本", "color", "未定（Q-002）", "決めていない色", "Q-001"), row("color.nodesc", "基本", "color", "#123456", "", "Q-001"),
                 row("color.via", "基本", "color", "{color.undecided}", "未定を指す", "Q-001"),
                 row("font.quoted", "基本", "fontFamily", "\"A, B\", serif", "引用符の中の ,", "Q-001")),
    CS=T.specs("CS-004,CMP-001,primary,選択,color.via,color.button.bg,,,Enter で押す,button,Q-001"),
    **{"v1/requirements/design/RUL-001.md": "# 規則の頁\n\n本文（Q-001）\n"},
)


def kit_data(repo: Path) -> dict:
    text = (repo / "kit/kit.js").read_text(encoding="utf-8")
    return json.loads(re.search(r"^  var DATA = (.*);$", text, re.M).group(1))


def s_more(script: str | None = None) -> list[str]:
    """1 パス目の関門の指摘（#1619）: 数を丸めない・空の説明・未決定を指すトークン・規則の散文・引用符の中の ,。"""
    p = []
    c = Case(script, MORE_FILES)
    try:
        proc = c.run()
        if proc.returncode != 0:
            return [f"作る: {say(proc)}"]
        light = tokens_json(c.repo)
        if (at(light, "n.tiny") or {}).get("$value") != 4e-05 or (at(light, "d.half") or {}).get("$value") != {"value": 0.03125, "unit": "rem"}:
            p.append(f"数を丸めた: {at(light, 'n.tiny')} {at(light, 'd.half')}")
        css = (c.repo / "kit/kit.css").read_text(encoding="utf-8")
        if "--n-tiny: 0.00004;" not in css or "--d-half: 0.03125rem;" not in css or '--font-quoted: "A, B", serif;' not in css:
            p.append("CSS の数か fontFamily がセルと違う")
        if (at(light, "font.quoted") or {}).get("$value") != ["A, B", "serif"]:
            p.append(f"引用符の中の , で割った: {at(light, 'font.quoted')}")
        nodesc = at(light, "color.nodesc") or {}
        if "$description" in nodesc or nodesc.get("$extensions") != {"design-system": {"未決定": ["説明"]}}:
            p.append(f"空の説明を未決定に並べない: {nodesc}")
        spec = next((s for s in kit_data(c.repo)["specs"] if s["state"] == "選択"), {})
        if "文字色" not in spec.get("undecided", []) or any(prop == "color" for prop, _ in spec.get("styles", [])):
            p.append(f"未決定のトークンを指す列に見た目を当てた: {spec}")
        rules = (c.repo / GEN / "rules.csv").read_text(encoding="utf-8")
        if f"{CANON}/v1/requirements/design/data/rules.csv" not in rules or "RUL-001.md" in rules:
            p.append(f"規則の行が散文を指した: {rules!r}")
    finally:
        c.close()
    return p


PASS2_FILES = T.base(
    TOK=T.tokens(row("n.zeros", "基本", "number", "0" * 4400 + "1", "先頭の 0", "Q-001"),
                 row("color.undecided", "基本", "color", "未定（Q-002）", "決めていない色", "Q-001"),
                 row("font.undecided", "基本", "fontFamily", "未定（Q-002）", "決めていない字", "Q-001"),
                 row("border.u", "基本", "border", {"color": "{color.undecided}", "width": "1px", "style": "solid"}, "未定を中で指す枠", "Q-001"),
                 row("type.u", "基本", "typography", {"fontFamily": "{font.undecided}", "fontSize": "16px", "fontWeight": 400, "letterSpacing": "0px", "lineHeight": 1.5}, "未定を中で指す字", "Q-001"),
                 EXTRA[1]),
    CS=T.specs("CS-004,CMP-001,primary,選択,color.button.fg,color.button.bg,border.u,shadow.card、type.u,Enter で押す,button,Q-001"),
)


def s_pass2(script: str | None = None) -> list[str]:
    """2 パス目の関門の指摘（#1619）: 先頭に 0 を並べた長い数・合成の型の中の未決定・ほかのトークンの列の全部を外す・モードの大文字小文字を変える。"""
    p = []
    c = Case(script, PASS2_FILES)
    try:
        proc = c.run()
        if proc.returncode != 0:
            return [f"作る: {say(proc)}"]
        if (at(tokens_json(c.repo), "n.zeros") or {}).get("$value") != 1:
            p.append(f"先頭の 0 の数: {at(tokens_json(c.repo), 'n.zeros')}")
        spec = next((s for s in kit_data(c.repo)["specs"] if s["state"] == "選択"), {})
        props = [prop for prop, _ in spec.get("styles", [])]
        if not {"枠線", "ほかのトークン"} <= set(spec.get("undecided", [])) or "border" in props or "box-shadow" in props or "font-family" in props:
            p.append(f"合成の型の中の未決定を辿らないか、ほかのトークンの列の一部に見た目を当てた: {spec}")
    finally:
        c.close()
    c = Case(script, T.base(TOK=T.tokens(row("color.gray.900@Dark", "基本", "color", "#eeeeee", "濃い灰（ダーク）", "Q-001")),
                            SET=T.DARK.replace("ライト、ダーク", "ライト、Dark")))
    try:
        first = c.run()
        settings = c.canon / "v1/requirements/design/settings.csv"
        settings.write_text(settings.read_text(encoding="utf-8").replace("ライト、Dark", "ライト、dark"), encoding="utf-8")
        tokens = c.canon / "v1/requirements/design/data/tokens.csv"
        tokens.write_text(tokens.read_text(encoding="utf-8").replace("@Dark", "@dark"), encoding="utf-8")
        second, check = c.run(), c.run("--check")
        if first.returncode != 0 or second.returncode != 0 or check.returncode != 0:
            p.append(f"モードの大文字小文字を変えて作り直す: {first.returncode} {say(second)} / --check {say(check)}")
        names = sorted(x.name for x in (c.repo / "tokens").iterdir())
        if names != sorted([f"{NAME}.dark.tokens.json", f"{NAME}.tokens.json"]):  # 大文字小文字まで今の名前（区別しない FS でも前の `Dark` を残さない）
            p.append(f"モードの大文字小文字を変えた後の tokens/: {names}")
    finally:
        c.close()
    p += case_sensitive_hand_file(script)
    return p


def case_insensitive_fs() -> bool:
    """一時ディレクトリの FS が大文字小文字を区別しないか（`a` を書いて `A` で開けるか）。"""
    probe = Path(tempfile.mkdtemp())
    try:
        (probe / "a").write_text("1", encoding="utf-8")
        return (probe / "A").exists()
    finally:
        shutil.rmtree(probe)


def case_sensitive_hand_file(script: str | None) -> list[str]:
    """大文字小文字を区別する FS（CI の Linux）で、印が `Dark` を並べていても、手で書いた `dark` のファイルは上書きせずに 5。区別しない FS では同じファイルなので走らせない。"""
    if case_insensitive_fs():
        print("  大文字小文字を区別する FS の手のファイル: この FS は区別しない——走らせていない（CI の Linux で回る）")
        return []
    p = []
    c = Case(script, T.base(TOK=T.tokens(row("color.gray.900@Dark", "基本", "color", "#eeeeee", "濃い灰（ダーク）", "Q-001")),
                            SET=T.DARK.replace("ライト、ダーク", "ライト、Dark")))
    try:
        c.run()
        hand = c.repo / "tokens" / f"{NAME}.dark.tokens.json"
        hand.write_text("手\n", encoding="utf-8")
        settings = c.canon / "v1/requirements/design/settings.csv"
        settings.write_text(settings.read_text(encoding="utf-8").replace("ライト、Dark", "ライト、dark"), encoding="utf-8")
        tokens = c.canon / "v1/requirements/design/data/tokens.csv"
        tokens.write_text(tokens.read_text(encoding="utf-8").replace("@Dark", "@dark"), encoding="utf-8")
        proc = c.run()
        if proc.returncode != 5 or hand.read_text(encoding="utf-8") != "手\n":
            p.append(f"区別する FS で手の dark のファイルを上書きした: {say(proc)}")
    finally:
        c.close()
    return p


# ---- 原本との突き合わせ（A11）

def compare_refs(text: str, mod, chk) -> list[str]:
    problems = []
    for value in (mod.MARKER, mod.PROFILE_CSV, mod.REFERENCE_FILE, mod.GLOBAL, mod.MODE_ATTR, mod.EXTENSION, mod.UNDECIDED, mod.KIT_CSS, mod.KIT_JS,
                  mod.REF_TOKENS, mod.REF_KIT_CSS, mod.REF_KIT_JS, f"{mod.REF_TOKENS}@<モード>", "ds-part", "ds-error", mod.DEFAULT_STATE,
                  f"{mod.PROFILE_DIR}/<名前>/{mod.MARKER}", f"{mod.TOKENS_DIR}/<名前>{mod.TOKENS_SUFFIX}", f"{mod.TOKENS_DIR}/<名前>.<モード>{mod.TOKENS_SUFFIX}"):
        if f"`{value}`" not in text:
            problems.append(f"原本に `{value}` が無い")
    for layer, filename, source, summary, extra in mod.LAYERS:
        key = chk.KEY_COLUMNS[chk.DATA_DIR + source]
        line = f"| `{layer}` | `{filename}` | `{source}` | `{key}` | `{summary}` | {'・'.join(f'`{e}`' for e in extra)} |"
        if line not in text:
            problems.append(f"原本の索引の表に {line} が無い")
    if f"| `{mod.REFERENCE_LAYER}` | `{mod.REFERENCE_FILE}` |" not in text:
        problems.append("原本の索引の表に層 参照 が無い")
    if f"**DTCG の版は {mod.DTCG_VERSION}**" not in text:
        problems.append("DTCG の版が原本と違う")
    if f"`profile.csv` の層と形式の版（`{mod.FORMAT_VERSION}`）" not in text:
        problems.append("形式の版が原本と違う")
    if tuple(mod.TYPOGRAPHY_CSS.values()) != chk.TYPOGRAPHY_CSS or list(mod.TYPOGRAPHY_CSS) != list(chk.COMPOSITE_KEYS["typography"]):
        problems.append("typography の CSS の名前が検査の写しと違う")
    codes = re.findall(r"^\| ([0-9]) \|", section(text, "## 生成器"), re.M)
    if codes != ["0", "1", "2", "3", "4", "5"]:
        problems.append(f"原本の終了コード: {codes}")
    return problems


def section(text: str, heading: str) -> str:
    start = text.index(heading)
    level = heading.split(" ")[0]
    rest = text[start + len(heading):]
    stop = re.search(rf"^#{{1,{len(level)}}} ", rest, re.M)
    return rest[:stop.start()] if stop else rest


def test_copies() -> list[str]:
    mod = load(PLUGIN / "scripts" / TARGET, "build_outputs_t")
    chk = load(PLUGIN / "scripts" / "check-design-system.py", "check_design_system_c")
    text = OUTPUTS_MD.read_text(encoding="utf-8")
    failures = compare_refs(text, mod, chk)
    for broken, label in ((text.replace("`.design-system`", "`.ds`"), "印の名前"),
                          (text.replace("| `規則` | `rules.csv` | `rules.csv` | `規則ID` | `規則` | `区分`・`対象` |", "| `規則` | `rules.csv` | `rules.csv` | `規則ID` | `規則` | `区分` |"), "索引の列"),
                          (text.replace("**DTCG の版は 2025.10**", "**DTCG の版は 2024**"), "DTCG の版"),
                          (text.replace("`DesignSystemKit`", "`Kit`"), "大域の名前")):
        if broken == text or not compare_refs(broken, mod, chk):
            failures.append(f"原本の{label}を崩しても突き合わせが落ちない")
    return failures


# ---- 同じ入力から同じバイトと DTCG の往復（A2・A7。標準ライブラリの random）

SEGMENTS = ["a", "b", "c", "x1", "ui", "fg", "bg", "s-m", "lg", "2"]
FONT_WORDS = ["Noto Sans JP", "Hiragino \"Kaku\"", "sans-serif", "serif", "M PLUS 1p", "游ゴシック"]


def rand_simple(rng: random.Random, kind: str) -> str:
    if kind == "color":
        n = rng.choice([3, 4, 6, 8])
        return "#" + "".join(rng.choice("0123456789abcdefABCDEF") for _ in range(n))
    if kind == "dimension":
        return rng.choice(["0", "1", "16", "0.5", ".25", "-2", "1.125"]) + rng.choice(["px", "rem"])
    if kind == "duration":
        return rng.choice(["0", "150", "0.2", "1"]) + rng.choice(["ms", "s"])
    if kind == "number":
        return rng.choice(["0", "1", "1.5", "-3", "0.0001", "42"])
    if kind == "fontWeight":
        return rng.choice(["1", "400", "700", "1000", "bold", "semi-bold", "regular"])
    if kind == "fontFamily":
        return ", ".join(rng.sample(FONT_WORDS, rng.randint(1, 3)))
    return f"[{rng.choice(['0', '0.25', '1'])}, {rng.choice(['-1', '0', '2'])}, {rng.choice(['0', '0.58', '1'])}, {rng.choice(['0', '1', '1.5'])}]"


def json_simple(rng: random.Random, kind: str):
    if kind == "number":
        return rng.choice([0, 1, 1.5, 0.25])
    if kind == "cubicBezier":
        return [rng.choice([0, 0.4]), 0, rng.choice([0.2, 1]), 1]
    if kind == "fontWeight":
        return rng.choice([400, 700, "bold"])
    return rand_simple(rng, kind)


def rand_composite(rng: random.Random, kind: str, chk):
    if kind == "strokeStyle":
        return rng.choice(["solid", "dashed", {"dashArray": ["2px", "4px"], "lineCap": "round"}])
    if kind == "gradient":
        return [{"color": rand_simple(rng, "color"), "position": rng.choice([0, 0.5, 1])} for _ in range(rng.randint(1, 3))]
    data = {key: (rand_composite(rng, sub, chk) if sub == "strokeStyle" else json_simple(rng, sub)) for key, sub in chk.COMPOSITE_KEYS[kind].items()}
    if kind == "shadow" and rng.random() < 0.5:
        data["inset"] = rng.random() < 0.5
        return [data, dict(data)]
    return data


def random_files(rng: random.Random, chk) -> tuple[dict[str, str], dict[str, tuple[str, str]], list[str], dict]:
    """(正本のファイル, トークン → (種類, 既定のモードのセル), モード, (モード, トークン) → そのモードの行のセル)。
    どの例にも成分が 128 を超える色（`r.fixed`）を 1 つ置く——成分の割り方を誤る変異が、例の色の偶然に依らず見えるように。"""
    names: list[str] = []
    size = rng.randint(3, 14)
    while len(names) < size:
        name = "r." + ".".join(rng.choice(SEGMENTS) for _ in range(rng.randint(1, 3)))
        flat = name.replace(".", "-")
        if name in names or any(n.startswith(name + ".") or name.startswith(n + ".") for n in names) \
                or any(n.replace(".", "-") == flat or flat.startswith(n.replace(".", "-") + "-font") for n in names):
            continue
        names.append(name)
    modes = rng.choice([[], ["ライト", "ダーク"], ["既定", "夜", "高コントラスト"]])
    names = ["r.fixed"] + [n for n in names if n != "r.fixed" and not n.startswith("r.fixed.")]
    rows, cells, mode_cells = [], {}, {}
    for i, name in enumerate(names):
        kind = "color" if name == "r.fixed" else rng.choice(chk.SIMPLE_TYPES + chk.COMPOSITE_TYPES)
        same = [n for n in names[:i] if cells[n][0] == kind]
        if name == "r.fixed":
            value = "#80ff7f"
        elif same and rng.random() < 0.35:
            value = "{" + rng.choice(same) + "}"
        elif kind in chk.COMPOSITE_TYPES:
            data = rand_composite(rng, kind, chk)
            value = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        else:
            value = rand_simple(rng, kind)
        cells[name] = (kind, value)
        rows.append(row(name, "基本", kind, value, rng.choice(["説明", "説明, 「引用」\"と\"", "Ünïcødé ✓"]), "Q-001"))
        for mode in modes[1:]:
            if kind == "color" and rng.random() < 0.5:
                mode_cells[(mode, name)] = rand_simple(rng, kind)
                rows.append(row(f"{name}@{mode}", "基本", kind, mode_cells[(mode, name)], f"{mode}の値", "Q-001"))
    settings = "項目,値\n名前,acme-ds\n表示名,ACME\n" + (f"モード,{'、'.join(modes)}\n" if modes else "") + "コントラスト比の基準,4.5\n"
    return T.base(TOK=T.tokens(*rows), SET=settings), cells, modes, mode_cells


def components_of(cell: str) -> list:
    """16 進のセルから、DTCG の `components` と `alpha` を本体とは別に作る（0〜1 を小数 4 桁。整数なら int）。"""
    digits = cell[1:].lower()
    if len(digits) in (3, 4):
        digits = "".join(ch * 2 for ch in digits)
    digits += "ff" if len(digits) == 6 else ""

    def four(c: int):
        text = f"{c / 255:.4f}".rstrip("0").rstrip(".")
        return int(text) if "." not in text else float(text)
    channels = [int(digits[i:i + 2], 16) for i in range(0, 8, 2)]
    return [[four(c) for c in channels[:3]], four(channels[3])]


def hex_back(value: dict) -> tuple[str, int]:
    r, g, b = (round(c * 255) for c in value["components"])
    return "#%02x%02x%02x" % (r, g, b), round(value["alpha"] * 255)


def expand(cell: str) -> tuple[str, int]:
    digits = cell[1:].lower()
    if len(digits) in (3, 4):
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits[:6], int(digits[6:8], 16) if len(digits) == 8 else 255


def test_properties(script: str | None = None, seed: int | None = None, examples: int = 25) -> list[str]:
    seed = random.randrange(1 << 30) if seed is None else seed
    rng = random.Random(seed)
    chk = load(PLUGIN / "scripts" / "check-design-system.py", "check_design_system_r")
    failures = []
    for n in range(examples):
        files, cells, modes, mode_cells = random_files(rng, chk)
        first = Case(script, files)
        second = Case(script, files)
        try:
            a = first.run()
            if a.returncode != 0:
                failures.append(f"例 {n}（seed {seed}）: 作る {say(a)}")
                break
            built = outputs_of(first.repo)
            check, again, other = first.run("--check"), first.run(), second.run()
            if check.returncode != 0 or outputs_of(first.repo) != built or other.returncode != 0 or outputs_of(second.repo) != built:
                failures.append(f"test_idempotent_A2 例 {n}（seed {seed}）: --check {check.returncode}・作り直しか別の場所で違うバイト")
                break
            for mode in [None] + modes[1:]:
                tree = tokens_json(first.repo, mode)
                for name, (kind, cell) in cells.items():
                    token = at(tree, name)
                    if not token or "$value" not in token or token.get("$type") != kind:
                        failures.append(f"test_dtcg_roundtrip_A7 例 {n}（seed {seed}）: {name} が無いか型が違う")
                        break
                    value = token["$value"]
                    if isinstance(value, str) and value.startswith("{"):
                        if "$value" not in (at(tree, value[1:-1]) or {}):
                            failures.append(f"test_dtcg_roundtrip_A7 例 {n}（seed {seed}）: {name} の別名 {value} がファイルの中で解けない")
                    elif kind == "color":
                        cell = mode_cells.get((mode, name), cell)
                        want = components_of(cell)
                        if hex_back(value) != expand(cell) or value["hex"] != expand(cell)[0] or [value["components"], value["alpha"]] != want:
                            failures.append(f"test_dtcg_roundtrip_A7 例 {n}（seed {seed}）: {name}（モード {mode}） {cell} → {value}（成分の期待 {want}）")
                if failures:
                    break
            if failures:
                break
        finally:
            first.close()
            second.close()
    print(f"  同じバイトと DTCG の往復: seed {seed}・{examples} 例")
    return failures


# ---- 変異

SCENARIOS = {"basic": s_basic, "violation": s_violation, "protect": s_protect, "stale": s_stale, "links": s_links, "codes": s_codes, "kit": s_kit,
             "more": s_more, "pass2": s_pass2}
MUTATIONS = [
    ("違反でも作る", "    if code == 1:\n        print(\"検査の違反がある", "    if code == 99:\n        print(\"検査の違反がある", ["violation"]),
    ("印の無いディレクトリに書く", "            if entries:\n                raise Stop(", "            if False:\n                raise Stop(", ["protect"]),
    ("印に無いファイルに書く", "        if path.exists() and rel not in listed and not ours_by_case(out_root, rel, listed):", "        if False:", ["protect"]),
    ("印の中身を確かめない", "        if not OUTSIDE.fullmatch(line):", "        if False:", ["protect"]),
    ("シンボリックリンクに書く", "        if path.is_symlink() or (path.exists() and not path.is_dir()):\n            raise Stop(f\"{path}: ディレクトリでない",
     "        if False:\n            raise Stop(f\"{path}: ディレクトリでない", ["protect"]),
    ("余分なファイルを古いと言わない", "    stale += [f\"{rel}: 生成器のディレクトリの中の作らないもの\" for rel in extra]", "    stale += []", ["stale"]),
    ("前の印のファイルを古いと言わない", "    stale += [f\"{rel}: 前の印が並べたが、今は作らない\" for rel in listed\n", "    stale += [f\"{rel}: 前の印が並べたが、今は作らない\" for rel in []\n", ["stale"]),
    ("表のリンクを表のファイルの最後の版にする", "        return f\"{self.docs.name}/v{rows_last[(table, key)]}/{table}\"", "        return f\"{self.docs.name}/v{files_last[table]}/{table}\"", ["links"]),
    ("散文の頁を指さない", "        if self.chk.PROSE_ID.fullmatch(key) and prose in self.whole.files and prose in files_last:", "        if False:", ["links"]),
    ("モードの行で置き換えない", "                chosen = f\"{key}{mark}{mode}\"", "                chosen = key", ["basic"]),
    ("未決定の列を並べない", "                token[\"$extensions\"] = {EXTENSION: {UNDECIDED: open_columns}}", "                pass", ["basic"]),
    ("CSS の既定でないモードを違う値だけにする", "            out += self.css_block(mode)", "            out += [l for l in self.css_block(mode) if l not in self.css_block(self.default_mode)]", ["basic"]),
    ("JS の < を埋め込みのまま", "    return text.replace(\"<\", \"\\\\u003c\")", "    return text.replace(\"<\", \"<\")", ["kit"]),
    ("CSS の文字列の < を埋め込みのまま", ".replace(\"<\", \"\\\\3c \")", ".replace(\"<\", \"<\")", ["kit"]),
    ("dimension の単位を落とす", "            return {\"value\": exact(match.group(1)), \"unit\": match.group(2)}", "            return {\"value\": exact(match.group(1))}", ["basic"]),
    ("名前が未定でも作る", "    if not builder.name:", "    if False:", ["codes"]),
    ("正本のディレクトリの名前を見ない", "    if canon != docs.name:", "    if False:", ["codes"]),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True  # 検査と", "sys.dont_write_bytecode = False  # 検査と", ["basic"]),
    ("数を色の成分と同じく丸める", "            return {\"value\": exact(match.group(1)), \"unit\": match.group(2)}", "            return {\"value\": component(exact(match.group(1))), \"unit\": match.group(2)}", ["more"]),
    ("空の説明を未決定に並べない", "            open_columns = open_cells(decided, (\"種類\", \"値\", \"説明\"))", "            open_columns = open_cells(decided, (\"種類\", \"値\"))", ["more"]),
    ("未決定のトークンを指す列に見た目を当てる", "            if self.token_open(token):", "            if False:", ["more"]),
    ("先頭の 0 の長い数を int で読む", "    return int(Decimal(text)) if re.fullmatch(", "    return int(text) if re.fullmatch(", ["pass2"]),
    ("合成の型の中の別名を辿らない", "                    todo += [t for t, _ in aliases]", "                    pass", ["pass2"]),
    ("ほかのトークンの列の一部に見た目を当てる", "            others = []\n", "            pass\n", ["pass2"]),
    ("規則の行も散文を指す", "        if self.chk.PROSE_ID.fullmatch(key) and prose in self.whole.files", "        if prose in self.whole.files", ["more"]),
]
# 大文字小文字を区別しない FS（macOS の既定）でだけ振る舞いが変わる変異——区別する FS（CI の Linux）では等価
FOLD_MUTATIONS = [
    ("印と大文字小文字を畳まずに照らす", "        if path.exists() and rel not in listed and not ours_by_case(out_root, rel, listed):", "        if path.exists() and rel not in listed:", ["pass2"]),
    ("前の大文字小文字の名前を残す", "        recase(out_root, rel, listed)\n", "", ["pass2"]),
]
# 区別する FS でだけ振る舞いが変わる変異——区別しない FS では 2 つの名前が同じファイルなので等価
SENSITIVE_MUTATIONS = [
    ("印のファイルと同じファイルかを見ない", "                if os.path.samefile(out_root / other, out_root / rel):\n                    return True",
     "                return True", ["pass2"]),
]
NODE_MUTATIONS = [
    ("表に無い部品の仕様を既定で描く", "    if (spec === null) {", "    if (false) {", ["kit"]),
    ("未決定の列の見た目を当てる", "    if (spec.undecided.length) { el.setAttribute(", "    if (false) { el.setAttribute(", ["kit"]),
]
PROPERTY_MUTATIONS = [
    ("作るたびに違うバイト", "    return (json.dumps(data, ensure_ascii=False, indent=2) + \"\\n\").encode(\"utf-8\")",
     "    return (json.dumps(data, ensure_ascii=False, indent=2) + str(os.getpid()) + \"\\n\").encode(\"utf-8\")"),
    ("色の成分の割り方を誤る", "component(g / 255)", "component(g / 256)"),
]


def test_mutations() -> list[str]:
    failures = []
    source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
    insensitive = case_insensitive_fs()
    mutations = MUTATIONS + (NODE_MUTATIONS if NODE else []) + (FOLD_MUTATIONS if insensitive else SENSITIVE_MUTATIONS)
    if not NODE:
        print(f"  変異: node が無いので描画キットの振る舞いの変異 {len(NODE_MUTATIONS)} 本は当てていない")
    skipped = SENSITIVE_MUTATIONS if insensitive else FOLD_MUTATIONS
    print(f"  変異: この FS は大文字小文字を{'区別しない' if insensitive else '区別する'}——そこで等価な変異 {len(skipped)} 本（{'・'.join(m[0] for m in skipped)}）は当てていない")
    for label, old, new, names in mutations:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        mutated = source.replace(old, new)
        if not any(SCENARIOS[n](mutated) for n in names):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    for label, old, new in PROPERTY_MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        if not test_properties(source.replace(old, new), examples=6):
            failures.append(f"変異 {label}: 同じバイトと DTCG の往復のテストが落ちない")
    print(f"  変異: {len(mutations) + len(PROPERTY_MUTATIONS)} 本")
    return failures


def main() -> int:
    failures = []
    for name, scenario in SCENARIOS.items():
        found = scenario()
        failures += [f"{name}: {f}" for f in found]
        print(f"  試料 {name}: {'OK' if not found else f'NG {len(found)} 件'}")
    failures += test_copies()
    failures += test_properties()
    failures += test_mutations()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: build-outputs.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
