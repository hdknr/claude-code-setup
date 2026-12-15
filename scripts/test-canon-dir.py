#!/usr/bin/env python3
"""正本のディレクトリの名前（#1620。正本の `CLAUDE.md` の `正本のディレクトリ: <名前>`。既定 `docs`）の回帰テスト。

    python3 scripts/test-canon-dir.py

**本体はプラグインの中にある**——原本は spec-loop の `scripts/merge-versions.py` の `canon_dir`、写しは dev-loop の
`skills/dev-loop/scripts/check-spec-writeback.py` の `canon_dir`（`formal-sync.py` はそれを読む）。決まりの原本は spec-loop の `references/versions.md` の「正本のディレクトリ」。

見るもの:

1. **読み方**——行が無い・`CLAUDE.md` が無いなら `docs`、行（コロンは全角も）があればその名前、コードフェンスの中の行は読まない、
   行が 2 本以上・名前の形が違う（英数字で始まり英数字・`.`・`_`・`-` だけ、でない）・UTF-8 で読めないのに行があるなら拒否（黙って `docs` にしない）。
   `CLAUDE.md` がディレクトリ・UTF-8 で読めないが行が無いなら `docs`（spec-loop を使わないリポジトリで止めない——#1620 の /code-review 1 パス目）。
2. **写しの突き合わせ**——上の全部の試料で、dev-loop の写しが原本と同じ結果（名前か拒否）を返す。**陽性対照: 写しの全角のコロンの読み方を外すと食い違いが見つかる。**
3. **双子の正本**——同じ中身を `docs/`（行なし）と `design-system/`（行あり）に置き、正本のディレクトリを自分で決める入口の全部
   （spec-loop の `check-signoff.py`・`build-proposal.py`・`check-frozen.py`・`formal-baseline.py target`・`scaffold.py --dry-run`・`scaffold-estimate.py list`・
   `autopilot-check.py` の画面の表の点検・`intake-code.py rows`・`review-meeting.py notes`・`render-diagrams.py --check`・`rework-metrics.py`・`init-mkdocs.py --dry-run`、
   dev-loop の `check-spec-writeback.py`・`formal-sync.py` の `find_models`・`base_models`、scaffold のデザインの正本の参照（`set_root`・`design_source`）・`autopilot-check.py ops`）が、名前を `docs` に置き換えれば同じ終了コードと出力を返す。
   **陽性対照: 行を外した `design-system/` の正本（対照）では、どの入口も双子と違う結果になる**（黙って `docs` を探し、正本を「無い」と読む形が、この周の前の振る舞い）。
4. **拒否は入口まで届く**——行を 2 本書いた `design-system/` の正本で、どの CLI の入口も 0 以外で終わり、`正本のディレクトリ:` の行を名指す。
5. **`init-mkdocs.py` が名前を変えた正本に写す**——`mkdocs.yml` の `docs_dir` が名前になり、雛形の `docs/` の下のファイルが名前の下に写る。行の無い正本では雛形と同じバイト。

**このテストは実環境を触らない。** spec-loop と dev-loop のスクリプトを一時ディレクトリに写して `-B` で走らせ、試料の正本は一時ディレクトリの git リポジトリに作る
（`HOME`・`GIT_CONFIG_GLOBAL` を一時ディレクトリに差し替え、`CLAUDE_CONFIG_DIR`・`SPEC_LOOP_SCREEN_SPEC`・`SPEC_PROFILE_CLONE` を外す）。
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
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
DEV_LOOP_SCRIPTS = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts"
NAME = "design-system"
LINE = f"正本のディレクトリ: {NAME}\n"

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


# ---- 1・2. 読み方と写しの突き合わせ

# (試料の名前, CLAUDE.md の中身（None は置かない・"<dir>" はディレクトリ・bytes はそのまま）, 期待（名前か "拒否"）)
SAMPLES: list[tuple[str, object, str]] = [
    ("CLAUDE.md が無い", None, "docs"),
    ("行が無い", "# 正本\n\nTLC の呼び方: tlc\n", "docs"),
    ("行がある", "# 正本\n\n" + LINE, NAME),
    ("全角のコロン", "正本のディレクトリ： guide-ds\n", "guide-ds"),
    ("前後の空白は外す", "正本のディレクトリ:   ds  \n", "ds"),
    ("BOM つき", "\ufeff" + LINE, NAME),
    ("フェンスの中の行は読まない", "```\n" + LINE + "```\n", "docs"),
    ("チルダのフェンスの中も読まない", "~~~text\n" + LINE + "~~~\n", "docs"),
    ("フェンスを閉じた後の行は読む", "```\nx\n```\n" + LINE, NAME),
    ("行頭でなければ読まない", "- " + LINE, "docs"),
    ("2 本は拒否", LINE + LINE, "拒否"),
    ("違う値の 2 本も拒否", LINE + "正本のディレクトリ: docs\n", "拒否"),
    ("入れ子のパスは拒否", "正本のディレクトリ: a/b\n", "拒否"),
    ("バックスラッシュは拒否", "正本のディレクトリ: a\\b\n", "拒否"),
    ("空白を含む名前は拒否", "正本のディレクトリ: a b\n", "拒否"),
    ("空は拒否", "正本のディレクトリ:\n", "拒否"),
    (". は拒否", "正本のディレクトリ: .\n", "拒否"),
    (".. は拒否", "正本のディレクトリ: ..\n", "拒否"),
    ("UTF-8 で読めず行があれば拒否", b"# Caf\xe9\n" + LINE.encode("utf-8"), "拒否"),
    ("UTF-8 で読めなくても行が無ければ docs", "# Caf".encode("utf-8") + b"\xe9\n", "docs"),
    ("cp932 で書いた行は拒否（UTF-8 で読めず、鍵がありうる）", "# 正本\n正本のディレクトリ: ds\n".encode("cp932"), "拒否"),
    ("UTF-16 で書いた行は拒否", "正本のディレクトリ: ds\n".encode("utf-16"), "拒否"),
    ("EUC-JP で書いた行は拒否", "正本のディレクトリ: ds\n".encode("euc_jp"), "拒否"),
    ("cp932 で鍵の無い CLAUDE.md は docs", "# 正本\nTLC の呼び方: tlc\n".encode("cp932"), "docs"),
    ("cp932 の行の後に UTF-8 が混ざっても拒否", "# 正本\n正本のディレクトリ: ds\n".encode("cp932") + "一覧です。\n".encode("utf-8"), "拒否"),
    ("EUC-JP の行の後に UTF-8 が混ざっても拒否", "正本のディレクトリ: ds\n".encode("euc_jp") + "一覧です。\n".encode("utf-8"), "拒否"),
    ("BOM の無い UTF-16-BE の行も拒否", "正本のディレクトリ: ds\n".encode("utf-16-be"), "拒否"),
    ("BOM つき UTF-16 の末尾に 1 バイト足しても拒否", "正本のディレクトリ: ds\n".encode("utf-16") + b"\x00", "拒否"),
    ("CLAUDE.md がディレクトリなら docs", "<dir>", "docs"),
    ("# で始まる名前は拒否（YAML のコメントになる）", "正本のディレクトリ: #ds\n", "拒否"),
    ("glob の文字は拒否", "正本のディレクトリ: ds[1]\n", "拒否"),
    ("* は拒否", "正本のディレクトリ: d*\n", "拒否"),
    (": で始まる名前は拒否（pathspec の magic）", "正本のディレクトリ: :ds\n", "拒否"),
    (". で始まる名前は拒否", "正本のディレクトリ: .ds\n", "拒否"),
    ("英数字と . _ - は受ける", "正本のディレクトリ: guide_ds.v-2\n", "guide_ds.v-2"),
]


def place_claude_md(root: Path, body: object) -> None:
    target = root / "CLAUDE.md"
    if body is None:
        return
    if body == "<dir>":
        target.mkdir()
    elif isinstance(body, bytes):
        target.write_bytes(body)
    else:
        target.write_text(body, encoding="utf-8")


def outcome(module, root: Path) -> str:
    try:
        return module.canon_dir(root)
    except module.CanonDirError:
        return "拒否"


def check_reading(tmp: Path, original, copy, label: str = "") -> list[str]:
    """原本と写しの食い違い（試料の名前）。原本が期待どおりでなければ失敗に足す。"""
    differ = []
    for index, (name, body, want) in enumerate(SAMPLES):
        root = tmp / f"read{label}{index}"
        root.mkdir(parents=True)
        place_claude_md(root, body)
        got = outcome(original, root)
        if not label:
            check(f"読み方が期待どおりでない: {name}", got == want, f"{got!r} ≠ {want!r}")
        if outcome(copy, root) != got:
            differ.append(name)
    return differ


# ---- 3. 双子の正本

def git_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_CONFIG_DIR", "SPEC_LOOP_SCREEN_SPEC", "SPEC_PROFILE_CLONE", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
                        "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GITHUB_HEAD_REF", "GITHUB_REF_NAME")}
    gitconfig = home / ".gitconfig"
    gitconfig.write_text("[user]\n\tname = test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n[tag]\n\tgpgSign = false\n"
                         "[commit]\n\tgpgSign = false\n", encoding="utf-8")
    env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(gitconfig), GIT_CONFIG_NOSYSTEM="1")
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
    assert proc.returncode == 0, f"git {' '.join(args)}: {proc.stderr}"
    return proc.stdout.strip()


screen_gate_test = load(REAL_REPO / "scripts" / "test-screen-gate.py", "test_screen_gate_for_canon_dir")


def canon_files() -> dict[str, str]:
    """正本の版の中身（版のディレクトリからのパス → 中身）。画面の表・Q&A・仕様のケース・形式検査のモデルの記録・図を持つ。"""
    files = {k: v for k, v in screen_gate_test.reflected().items() if isinstance(v, str)}
    files["v1/spec/order.md"] = ("# 注文\n\n## テストケース\n\n| テストケース | 入力 | 期待 |\n| --- | --- | --- |\n"
                                 "| F1-1 | 1 | 2 |\n| F1-2 | 2 | 3 |\n")
    files["v1/spec/formal/order/README.md"] = "# 形式検査のモデル（注文）\n"
    files["v1/requirements/flow.drawio"] = "<mxfile><diagram>flow</diagram></mxfile>\n"
    return files


def make_canon(root: Path, env: dict[str, str], directory: str, claude_md: str | None) -> str:
    """`root` に正本の git リポジトリを作り、タグを付けて、v1 を 1 か所直してコミットする。base（最初のコミット）の SHA を返す。"""
    assert_in_tmp(root)
    root.mkdir(parents=True)
    for rel, body in canon_files().items():
        path = root / directory / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    if claude_md is not None:
        (root / "CLAUDE.md").write_text(claude_md, encoding="utf-8")
    # デザインの正本の参照（版の外。`<正本のディレクトリ>/design/sources.csv`——scaffold の `design_source` が読む。#1620 の Verifier 1 パス目）
    (root / directory / "design").mkdir(parents=True, exist_ok=True)
    (root / directory / "design" / "sources.csv").write_text("対象,参照,メモ\n全体,https://example.com/ds,試料\n", encoding="utf-8")
    (root / "docs" if directory != "docs" else root / "guide").mkdir(exist_ok=True)  # 名前を変えた正本の隣の docs/ はガイドの文書（版を持たない）
    (root / ("docs" if directory != "docs" else "guide") / "index.md").write_text("# ガイド\n", encoding="utf-8")
    plan = root / "docs" / "plans" if directory == "docs" else root / "plans"
    plan.mkdir(parents=True, exist_ok=True)
    (plan / "issue-1.md").write_text("# 計画\n\n仕様の振る舞い: 変えない\n", encoding="utf-8")
    git(root, env, "init", "-q")
    git(root, env, "add", "-A")
    git(root, env, "commit", "-q", "-m", "v1")
    base = git(root, env, "rev-parse", "HEAD")
    for tag in ("signoff/v1/req-1", "signoff/v1/budget-1", "release-v1"):
        git(root, env, "tag", tag)
    qa = root / directory / "v1" / "shared" / "qa.csv"
    qa.write_text(qa.read_text(encoding="utf-8").replace("業務部", "営業部", 1), encoding="utf-8")
    git(root, env, "commit", "-q", "-am", "v1 を直す")
    # 取り込みの段（`intake-code.py rows`）が正本を重ねるところまで進むための、空の候補とスナップショットの印（追跡しない）
    (root / "candidates.json").write_text('{"candidates": [], "findings": []}', encoding="utf-8")
    (root / "build" / "snap").mkdir(parents=True)
    (root / "build" / "snap" / ".intake-source.json").write_text('{"label": "試料"}', encoding="utf-8")
    return base


def copy_plugins(dest: Path) -> tuple[Path, Path]:
    assert_in_tmp(dest)
    spec_loop = dest / "plugins" / "spec-loop"
    for part in (".claude-plugin", "scripts", "templates"):
        shutil.copytree(SPEC_LOOP / part, spec_loop / part, ignore=shutil.ignore_patterns("__pycache__"))
    # screen-spec も隣に置く——画面の表のある正本で screen-spec を見つける入口（autopilot-check.py ops）が、名前を変えた正本でも画面の表を見るかを判別できるように
    shutil.copytree(REAL_REPO / "plugins" / "screen-spec", dest / "plugins" / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
    dev = dest / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts"
    shutil.copytree(DEV_LOOP_SCRIPTS, dev, ignore=shutil.ignore_patterns("__pycache__"))
    return spec_loop / "scripts", dev


def entries(scripts: Path, dev: Path) -> list[tuple[str, callable]]:
    """(入口の名前, 正本の根と base から argv と cwd を作る関数)。"""
    py = [sys.executable, "-B"]

    def inline(code: str):
        return lambda root, base: (py + ["-c", code, str(root), base, str(scripts), str(dev)], root)

    autopilot = ("import importlib.util,sys;from pathlib import Path\n"
                 "s=importlib.util.spec_from_file_location('a',Path(sys.argv[3])/'autopilot-check.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
                 "state=m.screen_spec_state(sys.argv[1]);print('画面の表', state[0]);print(state[2])")
    formal = ("import importlib.util,sys,os;from pathlib import Path\n"
              "s=importlib.util.spec_from_file_location('f',Path(sys.argv[4])/'formal-sync.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
              "os.chdir(sys.argv[1])\n"
              "try:\n print('今', sorted(m.find_models(Path(sys.argv[1]))));print('base', m.base_models(sys.argv[2], None))\n"
              "except m.Unjudged as e:\n print('判定できない', e);sys.exit(2)")
    design = ("import importlib.util,sys;from pathlib import Path\n"
              "s=importlib.util.spec_from_file_location('scaffold',Path(sys.argv[3])/'scaffold.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
              "r=Path(sys.argv[1])\n"
              "try:\n m.set_root(r)\nexcept m.Unjudged as e:\n print('判定していない', e);sys.exit(2)\n"
              "print(m.design_source(r))")
    ops = ("import importlib.util,sys;from pathlib import Path\n"
           "s=importlib.util.spec_from_file_location('a',Path(sys.argv[3])/'autopilot-check.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
           "vals={'止まる地点':'spec-review の後','commit':'しない'}\n"
           "m.read_lines=lambda lg,v,cwd:(vals,'試料')\n"
           "sys.exit(m.main(['ops','1'],cwd=sys.argv[1]))")
    return [
        ("check-signoff.py", lambda root, base: (py + [str(scripts / "check-signoff.py"), "--repo", str(root)], root)),
        ("build-proposal.py", lambda root, base: (py + [str(scripts / "build-proposal.py"), "--repo", str(root), "--out", str(root / "build" / "p.md")], root)),
        ("check-frozen.py", lambda root, base: (py + [str(scripts / "check-frozen.py"), "--repo", str(root)], root)),
        ("formal-baseline.py target", lambda root, base: (py + [str(scripts / "formal-baseline.py"), "target", "--repo", str(root)], root)),
        ("scaffold.py --dry-run", lambda root, base: (py + [str(scripts / "scaffold.py"), "--repo", str(root), "--dry-run"], root)),
        ("scaffold-estimate.py list", lambda root, base: (py + [str(scripts / "scaffold-estimate.py"), "list", "--repo", str(root)], root)),
        ("autopilot-check.py の画面の表の点検", inline(autopilot)),
        ("intake-code.py rows", lambda root, base: (py + [str(scripts / "intake-code.py"), "rows", str(root), str(root / "candidates.json"),
                                                         str(root / "build" / "snap"), "--dry-run"], root)),
        ("review-meeting.py notes", lambda root, base: (py + [str(scripts / "review-meeting.py"), "notes", str(root),
                                                             str(root / "reviews" / "2026-01-01")], root)),
        ("render-diagrams.py --check", lambda root, base: (py + [str(scripts / "render-diagrams.py"), str(root), "--check"], root)),
        ("rework-metrics.py", lambda root, base: (py + [str(scripts / "rework-metrics.py"), "--issues", str(root.parent / "empty.json"),
                                                       "--prs", str(root.parent / "empty.json"), "--spec-repo", str(root)], root)),
        ("init-mkdocs.py --dry-run", lambda root, base: (py + [str(scripts / "init-mkdocs.py"), str(root), "--dry-run"], root)),
        ("check-spec-writeback.py", lambda root, base: (py + [str(dev / "check-spec-writeback.py"), base, "--plan",
                                                             str(next(root.rglob("issue-1.md")))], root)),
        ("formal-sync.py の find_models・base_models", inline(formal)),
        ("scaffold.py のデザインの正本の参照（set_root・design_source）", inline(design)),
        ("autopilot-check.py ops", inline(ops)),
    ]


def run(argv_cwd: tuple[list[str], Path], env: dict[str, str]) -> tuple[int, str]:
    argv, cwd = argv_cwd
    env = dict(env, DRAWIO="false", SPEC_LOOP_DRAWIO_DEFAULT="", BPMN_RENDER="false")
    proc = subprocess.run(argv, capture_output=True, text=True, cwd=cwd, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def normalized(out: str, root: Path, directory: str) -> str:
    """出力から、正本の根のパスと正本のディレクトリの名前を置き換える（双子の比較のため）。git の SHA も伏せる。"""
    out = out.replace(str(root.resolve()), "<根>").replace(str(root), "<根>")
    if directory != "docs":
        out = re.sub(rf"(?<![\w-]){re.escape(directory)}(?![\w-])", "docs", out)
    out = out.replace("<根>/plans/issue-1.md", "<根>/docs/plans/issue-1.md")
    return re.sub(r"\b[0-9a-f]{7,40}\b", "<sha>", out)


def check_twins(tmp: Path, scripts: Path, dev: Path, env: dict[str, str]) -> None:
    (tmp / "empty.json").write_text("[]", encoding="utf-8")
    roots = {}
    for label, directory, claude_md in (("docs", "docs", None), ("named", NAME, LINE), ("control", NAME, None),
                                        ("broken", NAME, LINE + LINE)):
        root = tmp / f"canon-{label}"
        roots[label] = (root, directory, make_canon(root, env, directory, claude_md))
    for name, build in entries(scripts, dev):
        results = {}
        for label, (root, directory, base) in roots.items():
            code, out = run(build(root, base), env)
            results[label] = (code, normalized(out, root, directory))
        check(f"双子の正本で入口の結果が違う: {name}", results["docs"] == results["named"],
              f"docs={results['docs'][0]} {results['docs'][1][-400:]!r} / {NAME}={results['named'][0]} {results['named'][1][-400:]!r}")
        check(f"陽性対照: 行を外した {NAME}/ の正本でも同じ結果（入口が正本のディレクトリを読んでいない）: {name}",
              results["control"] != results["docs"], f"{results['control'][0]} {results['control'][1][-300:]!r}")
        if not name.startswith(("autopilot-check.py の画面", "formal-sync")):
            code, out = results["broken"]
            check(f"行を 2 本書いた正本で、入口が拒否を名指さない: {name}", code != 0 and "正本のディレクトリ:" in out, f"{code} {out[-300:]!r}")
        else:
            code, out = results["broken"]
            check(f"行を 2 本書いた正本で、入口が拒否を返さない: {name}", "行が 2 本ある" in out, f"{code} {out[-300:]!r}")


# ---- 5. init-mkdocs.py が写すもの

def check_init_mkdocs(tmp: Path, scripts: Path, env: dict[str, str]) -> None:
    template = SPEC_LOOP / "templates" / "mkdocs"
    named = tmp / "mk-named"
    named.mkdir()
    # spec-loop の置き場所は直下にする（#1945。置き場所の写し方は test-spec-loop-dir.py が見る——ここは正本のディレクトリの名前だけを見る）
    (named / "CLAUDE.md").write_text(LINE + "spec-loop の置き場所: .\n", encoding="utf-8")
    code, out = run(([sys.executable, "-B", str(scripts / "init-mkdocs.py"), str(named)], named), env)
    config = (named / "mkdocs.yml").read_text(encoding="utf-8") if (named / "mkdocs.yml").is_file() else ""
    want = (template / "mkdocs.yml").read_text(encoding="utf-8").replace("docs_dir: docs\n", f"docs_dir: {NAME}\n", 1)
    check("名前を変えた正本の mkdocs.yml の docs_dir が名前でない（ほかの行は雛形のまま）", code == 0 and config == want, out[-300:])
    pages = sorted(p.relative_to(template / "docs").as_posix() for p in (template / "docs").rglob("*") if p.is_file())
    check("雛形の docs/ の下のファイルが名前の下に写らない",
          all((named / NAME / page).is_file() for page in pages) and not (named / "docs").exists(), out[-300:])
    plain = tmp / "mk-plain"
    plain.mkdir()
    (plain / "CLAUDE.md").write_text("spec-loop の置き場所: .\n", encoding="utf-8")
    code, out = run(([sys.executable, "-B", str(scripts / "init-mkdocs.py"), str(plain)], plain), env)
    check("正本のディレクトリの行が無く置き場所が直下の正本の mkdocs.yml が雛形と同じバイトでない",
          code == 0 and (plain / "mkdocs.yml").read_bytes() == (template / "mkdocs.yml").read_bytes()
          and all((plain / "docs" / page).read_bytes() == (template / "docs" / page).read_bytes() for page in pages), out[-300:])


def main() -> int:
    original = load(SPEC_LOOP / "scripts" / "merge-versions.py", "merge_versions_canon_dir")
    copy = load(DEV_LOOP_SCRIPTS / "check-spec-writeback.py", "check_spec_writeback_canon_dir")
    with tempfile.TemporaryDirectory(prefix="canon-dir-test-") as tmp:
        tmp_path = Path(tmp)
        differ = check_reading(tmp_path, original, copy)
        check("dev-loop の写しの読み方が原本と食い違う", not differ, ", ".join(differ))
        # 陽性対照: 写しの全角のコロンの読み方を外すと、突き合わせが食い違いを見つける
        source = (DEV_LOOP_SCRIPTS / "check-spec-writeback.py").read_text(encoding="utf-8")
        before = 'for key in (CANON_DIR_KEY, CANON_DIR_KEY[:-1] + "："):'
        if source.count(before) != 1:
            check("陽性対照が届いていない: 写しの全角のコロン", False, f"{source.count(before)} 回")
        else:
            broken = tmp_path / "broken-copy.py"
            broken.write_text(source.replace(before, "for key in (CANON_DIR_KEY,):"), encoding="utf-8")
            differ = check_reading(tmp_path, original, load(broken, "broken_copy"), label="-mut")
            check("陽性対照: 写しを崩しても突き合わせが食い違いを見つけない", differ == ["全角のコロン"], ", ".join(differ))

        home = tmp_path / "home"
        home.mkdir()
        env = git_env(home)
        scripts, dev = copy_plugins(tmp_path / "work")
        check_twins(tmp_path, scripts, dev, env)
        check_init_mkdocs(tmp_path, scripts, env)

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 読み方の試料 {len(SAMPLES)} 件・双子の入口 16 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
