#!/usr/bin/env python3
"""spec-loop の置き場所（#1945。正本の `CLAUDE.md` の `spec-loop の置き場所: <値>`。既定は旧の置き場所の印で直下か `<正本のディレクトリ>/_spec-loop`）の回帰テスト。

    python3 scripts/test-spec-loop-dir.py

**本体はプラグインの中にある**——原本は spec-loop の `scripts/merge-versions.py` の `spec_loop_dir`、写しは dev-loop の
`skills/dev-loop/scripts/check-spec-writeback.py` の `spec_loop_dir`。決まりの原本は spec-loop の `references/versions.md` の「spec-loop の置き場所」。

見るもの:

1. **読み方**——行が無ければ旧の置き場所の印（直下の `spec-review/`・`reviews/`・`mock-review/`・`scaffold/`・`hooks/spec_loop_pages.py`）で直下か既定、
   行の `.` で直下、行の値（正本のディレクトリの下・版の外）でその下。値の形が違う・`..`・絶対パス・正本のディレクトリの外・正本のディレクトリそのもの・
   版のディレクトリの中・symlink を経る・行が 2 本・旧と新の両方に記録がある、は拒否（黙って直下を読まない）。
2. **写しの突き合わせ**——上の全部の試料で、dev-loop の写しが原本と同じ結果（置き場所か拒否）を返す。**陽性対照: 写しの版のディレクトリの判定を外すと食い違いが見つかる。**
3. **値の性質（プロパティテスト。標準ライブラリの `random`、seed は出力に出す）**——生成した行の値について、原本が通すのは「`.`」か
   「各部分が名前の形・先頭が正本のディレクトリ・2 つ以上の部分・2 つ目が版の形でない」ときだけ（I5）で、写しも同じ結果（I9）。
   **陽性対照: 原本の版の形の判定を外すと反例が出る。**
4. **双子の正本**——同じ中身を直下に置いた正本（旧の置き場所の印つき）と、行で `docs/spec-loop-records` に置いた正本で、置き場所を自分で決める入口
   （spec-loop の `scaffold.py` の書く生成・`--check`・`--red-check`、`green-list.py record`・`check`、`review-meeting.py notes`、`mock-review.py start`・`status`、
   `judge-runs.py blind`、`merge-versions.py --spec-loop-dir`、dev-loop の `check-spec-writeback.py --spec-loop-dir`）が、置き場所のパスを読み替えれば同じ終了コードと出力を返し、
   scaffold の生成物・Issue の本文が置き場所の下にあって直下に作らない。行も旧の印も無い正本は既定の `docs/_spec-loop` に置く（AC 2）。
   **陽性対照: 行を外した正本（対照）では、scaffold が置き場所の記録を見つけず違う結果になる。**
5. **拒否は入口まで届く**——版のディレクトリの中を指す行の正本と、旧と新の両方に記録がある正本で、上の入口と `init-mkdocs.py`・`render-diagrams.py` が 0 以外で終わり、
   `spec-loop の置き場所` を名指す。
6. **`init-mkdocs.py`**——空の根にはフックを `docs/_spec-loop/hooks/` に写し、`mkdocs.yml` の `hooks:` と `exclude_docs` を置き場所に合わせる。行の `.` の根は雛形と同じバイト。
7. **正本のディレクトリの下の置き場所が混ざらない**——`render-diagrams.py --check` は置き場所の下の図をたどらず（置き場所の外の図は拾う陽性対照つき）、
   screen-spec の `build-mock.py` の表の出どころは置き場所の下の未コミットの変更を数えない（版の下の変更は数える陽性対照つき）。
8. **readiness**——正本と製品のリポジトリが別のとき、製品のリポジトリの置き場所の `scaffold/` を読む。

**このテストは実環境を触らない。** spec-loop・screen-spec・dev-loop のスクリプトを一時ディレクトリに写して走らせ、試料の正本は一時ディレクトリの git リポジトリに作る
（`HOME`・`GIT_CONFIG_GLOBAL` を一時ディレクトリに差し替え、`CLAUDE_CONFIG_DIR`・`SPEC_LOOP_SCREEN_SPEC`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す）。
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

REAL_REPO = Path(__file__).resolve().parent.parent
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
DEV_LOOP = REAL_REPO / "plugins" / "dev-loop"
DEV_LOOP_SCRIPTS = DEV_LOOP / "skills" / "dev-loop" / "scripts"
PLACE = "docs/spec-loop-records"
DEFAULT = "docs/_spec-loop"
LINE = f"spec-loop の置き場所: {PLACE}\n"

sys.dont_write_bytecode = True
failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def write(path: Path, data: str | bytes) -> None:
    assert_in_tmp(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


# ---- 1・2. 読み方と写しの突き合わせ

# (試料の名前, CLAUDE.md の中身（None は置かない）, 置くもの（根からのパス。末尾が / ならディレクトリ、"->x" で終わればシンボリックリンク）, 期待（置き場所か "拒否"）)
SAMPLES: list[tuple[str, object, list[str], str]] = [
    ("行も旧の印も無ければ既定", None, [], DEFAULT),
    ("CLAUDE.md に行が無くても既定", "# 正本\n", [], DEFAULT),
    ("直下の spec-review は旧の印", None, ["spec-review/"], "."),
    ("直下の reviews は旧の印", None, ["reviews/"], "."),
    ("直下の mock-review は旧の印", None, ["mock-review/"], "."),
    ("直下の scaffold は旧の印", None, ["scaffold/"], "."),
    ("直下の spec-loop のフックは旧の印", None, ["hooks/spec_loop_pages.py"], "."),
    ("直下の hooks だけでは旧の印にならない", None, ["hooks/other.py"], DEFAULT),
    ("壊れたリンクも在るとみなす", None, ["spec-review->nowhere"], "."),
    ("行の . で直下", "spec-loop の置き場所: .\n", [], "."),
    ("行の値でその下", LINE, [], PLACE),
    ("全角のコロン", "spec-loop の置き場所： docs/x\n", [], "docs/x"),
    ("末尾の / は外す", "spec-loop の置き場所: docs/x/\n", [], "docs/x"),
    ("深い置き場所", "spec-loop の置き場所: docs/a/b\n", [], "docs/a/b"),
    ("_ で始まる名前", "spec-loop の置き場所: docs/_x\n", [], "docs/_x"),
    ("フェンスの中の行は読まない", "```\n" + LINE + "```\n", [], DEFAULT),
    ("行頭でなければ読まない", "- " + LINE, [], DEFAULT),
    ("正本のディレクトリの名前に従う", "正本のディレクトリ: guide\nspec-loop の置き場所: guide/sl\n", [], "guide/sl"),
    ("名前を変えた正本の既定", "正本のディレクトリ: guide\n", [], "guide/_spec-loop"),
    ("2 本は拒否", LINE + LINE, [], "拒否"),
    ("版のディレクトリの中は拒否", "spec-loop の置き場所: docs/v1/x\n", [], "拒否"),
    ("版のディレクトリそのものも拒否", "spec-loop の置き場所: docs/v2\n", [], "拒否"),
    ("大文字の版も拒否", "spec-loop の置き場所: docs/V1\n", [], "拒否"),
    ("正本のディレクトリの外は拒否", "spec-loop の置き場所: other/x\n", [], "拒否"),
    ("正本のディレクトリそのものは拒否", "spec-loop の置き場所: docs\n", [], "拒否"),
    (".. は拒否", "spec-loop の置き場所: docs/../x\n", [], "拒否"),
    ("根の外は拒否", "spec-loop の置き場所: ../x\n", [], "拒否"),
    ("絶対パスは拒否", "spec-loop の置き場所: /docs/x\n", [], "拒否"),
    ("バックスラッシュは拒否", "spec-loop の置き場所: docs\\x\n", [], "拒否"),
    ("空白は拒否", "spec-loop の置き場所: docs/a b\n", [], "拒否"),
    ("空は拒否", "spec-loop の置き場所:\n", [], "拒否"),
    ("./ は拒否", "spec-loop の置き場所: ./\n", [], "拒否"),
    ("symlink を経る値は拒否", LINE, ["docs/spec-loop-records->/tmp"], "拒否"),
    ("UTF-8 で読めず行があれば拒否", b"# Caf\xe9\n" + LINE.encode("utf-8"), [], "拒否"),
    ("旧と新の両方に記録があれば拒否（行なし）", None, ["scaffold/", f"{DEFAULT}/spec-review/"], "拒否"),
    ("旧と新の両方に記録があれば拒否（行あり）", LINE, ["scaffold/openapi.json", f"{PLACE}/reviews/"], "拒否"),
    ("旧と既定の両方に記録があれば行の . でも拒否", "spec-loop の置き場所: .\n", ["spec-review/", f"{DEFAULT}/mock-review/"], "拒否"),
    ("新の置き場所にだけ記録があれば読む", LINE, [f"{PLACE}/scaffold/"], PLACE),
    ("既定の置き場所にだけ記録があれば既定", None, [f"{DEFAULT}/scaffold/"], DEFAULT),
    # 関門 1 パス目の指摘（#1945）: 行のある正本で記録が行の指さない側にだけ在れば止める・登録だけ在る直下・綴りの違う名前・既定の置き場所の symlink
    ("行の値なのに記録は直下にだけ在れば拒否", LINE, ["mock-review/v1.csv"], "拒否"),
    # 関門 2 パス目の指摘（#1945）: 行の値が既定でなく、記録が既定の置き場所にだけ在れば止める・行のある正本の直下は記録の形で読む
    ("行の値なのに記録は既定の置き場所にだけ在れば拒否", LINE, [f"{DEFAULT}/spec-review/"], "拒否"),
    ("行のある正本で直下の同じ名前の別のフォルダでは止めない", LINE, ["reviews/app.py", "scaffold/README.md", "spec-review/notes.txt"], PLACE),
    ("行のある正本で直下の記録の形なら止める（spec-review）", LINE, ["spec-review/v2-findings.csv"], "拒否"),
    ("行のある正本で直下の記録の形なら止める（reviews）", LINE, ["reviews/2026-01-02/"], "拒否"),
    ("行のある正本で直下の登録は名前だけで止める", LINE, ["hooks/spec_loop_plugins/"], "拒否"),
    # 狭いパスの指摘（#1945 の R1）: scaffold の記録の形の枝を 1 つずつ踏む（原本と写しの食い違いも突き合わせが拾う）
    ("行のある正本で直下の記録の形なら止める（scaffold/tests）", LINE, ["scaffold/tests/t.py"], "拒否"),
    ("行のある正本で直下の記録の形なら止める（scaffold/types.py）", LINE, ["scaffold/types.py"], "拒否"),
    ("行の . なのに記録は既定の置き場所にだけ在れば拒否", "spec-loop の置き場所: .\n", [f"{DEFAULT}/mock-review/"], "拒否"),
    ("行の . で記録が直下にだけ在れば直下", "spec-loop の置き場所: .\n", ["reviews/2026-01-02/"], "."),
    ("登録だけ在る直下は直下", None, ["hooks/spec_loop_plugins/"], "."),
    ("ほかの道具の hooks/ では直下に倒さない", None, ["hooks/other.py"], DEFAULT),
    ("綴りの違う名前では直下に倒さない", None, ["Reviews/", "Scaffold/"], DEFAULT),
    ("既定の置き場所が symlink なら拒否", None, [f"{DEFAULT}->/tmp"], "拒否"),
    ("正本のディレクトリが symlink なら既定も拒否", None, ["docs->/tmp"], "拒否"),
]


def lay(root: Path, body: object, entries: list[str]) -> None:
    root.mkdir(parents=True)
    if body is not None:
        write(root / "CLAUDE.md", body)
    for entry in entries:
        if "->" in entry:
            rel, target = entry.split("->", 1)
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).symlink_to(target)
        elif entry.endswith("/"):
            (root / entry).mkdir(parents=True, exist_ok=True)
        else:
            write(root / entry, "x\n")


def outcome(module, root: Path) -> str:
    try:
        return module.spec_loop_dir(root)
    except module.CanonDirError:
        return "拒否"


def check_reading(tmp: Path, original, copy, label: str = "") -> list[str]:
    differ = []
    for index, (name, body, entries, want) in enumerate(SAMPLES):
        root = tmp / f"read{label}{index}"
        lay(root, body, entries)
        got = outcome(original, root)
        if not label:
            check(f"読み方が期待どおりでない: {name}", got == want, f"{got!r} ≠ {want!r}")
        if outcome(copy, root) != got:
            differ.append(name)
    # 関門 2 パス目の指摘（#1945）: 在りもしない根で既定を出さない
    missing = tmp / f"read{label}-missing"
    if not label:
        check("在りもしない根で置き場所を出した", outcome(original, missing) == "拒否", outcome(original, missing))
    if outcome(copy, missing) != outcome(original, missing):
        differ.append("在りもしない根")
    return differ


# ---- 3. 値の性質

PART_CHOICES = ["", ".", "..", "v1", "V2", "v10x", "_x", "-x", "a b", "a\\b", "日本", "docs", "records", "x.y", "x_y-z", "0a", "v", "va"]


def expected_ok(value: str, canon: str = "docs") -> bool:
    """テストの側で別に書いた判定——原本の実装を写さない。"""
    if value == ".":
        return True
    if value.startswith("/") or "\\" in value:
        return False
    parts = value[:-1].split("/") if value.endswith("/") and len(value) > 1 else value.split("/")
    for part in parts:
        if not part or part in (".", ".."):
            return False
        if not (part[0].isascii() and (part[0].isalnum() or part[0] == "_")):
            return False
        if not all(c.isascii() and (c.isalnum() or c in "._-") for c in part):
            return False
    if parts[0] != canon or len(parts) < 2:
        return False
    second = parts[1].lower()
    return not (len(second) >= 2 and second[0] == "v" and second[1].isdigit())


def property_values(seed: int, count: int = 400) -> list[str]:
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        n = rng.randint(1, 4)
        parts = [rng.choice(PART_CHOICES) for _ in range(n)]
        if rng.random() < 0.6:
            parts[0] = "docs"
        value = "/".join(parts)
        if rng.random() < 0.1:
            value = "/" + value
        if rng.random() < 0.1:
            value += "/"
        if rng.random() < 0.05:
            value = "."
        out.append(value)
    return out


def check_property(tmp: Path, original, copy, seed: int, label: str = "") -> tuple[list[str], list[str]]:
    """(原本の反例, 写しの食い違い)。"""
    wrong, differ = [], []
    for index, value in enumerate(property_values(seed)):
        root = tmp / f"prop{label}{index}"
        lay(root, f"spec-loop の置き場所: {value}\n", [])
        got = outcome(original, root)
        if (got != "拒否") != expected_ok(value.strip()):
            wrong.append(value)
        if outcome(copy, root) != got:
            differ.append(value)
    return wrong, differ


def test_value_property_I5(tmp: Path, original, copy, seed: int) -> None:
    wrong, _ = check_property(tmp, original, copy, seed, label="-I5")
    check(f"性質 I5: 原本の判定がテストの判定と違う（seed {seed}）", not wrong, ", ".join(repr(v) for v in wrong[:5]))


def test_copy_property_I9(tmp: Path, original, copy, seed: int) -> None:
    _, differ = check_property(tmp, original, copy, seed, label="-I9")
    check(f"性質 I9: 写しが原本と違う（seed {seed}）", not differ, ", ".join(repr(v) for v in differ[:5]))


# ---- 4〜8. 入口

def git_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_CONFIG_DIR", "SPEC_LOOP_SCREEN_SPEC", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE", "PYTHONDONTWRITEBYTECODE",
                        "PYTHONPATH", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GITHUB_HEAD_REF", "GITHUB_REF_NAME")}
    gitconfig = home / ".gitconfig"
    write(gitconfig, "[user]\n\tname = test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n[commit]\n\tgpgSign = false\n")
    env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(gitconfig), GIT_CONFIG_NOSYSTEM="1", DRAWIO="false", SPEC_LOOP_DRAWIO_DEFAULT="",
               BPMN_RENDER="false")
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
    assert proc.returncode == 0, f"git {' '.join(args)}: {proc.stderr}"
    return proc.stdout.strip()


def run(argv: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-B", *argv], capture_output=True, text=True, cwd=cwd, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def copy_plugins(dest: Path) -> tuple[Path, Path, Path, Path]:
    assert_in_tmp(dest)
    spec_loop = dest / "plugins" / "spec-loop"
    for part in (".claude-plugin", "scripts", "templates"):
        shutil.copytree(SPEC_LOOP / part, spec_loop / part, ignore=shutil.ignore_patterns("__pycache__"))
    screen = dest / "plugins" / "screen-spec"
    shutil.copytree(REAL_REPO / "plugins" / "screen-spec", screen, ignore=shutil.ignore_patterns("__pycache__"))
    dev = dest / "plugins" / "dev-loop" / "skills"
    shutil.copytree(DEV_LOOP / "skills" / "dev-loop" / "scripts", dev / "dev-loop" / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(DEV_LOOP / "skills" / "readiness" / "scripts", dev / "readiness" / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    return spec_loop, spec_loop / "scripts", screen / "scripts", dev


scaffold_screens = load(REAL_REPO / "scripts" / "test-scaffold-screens.py", "test_scaffold_screens_for_spec_loop_dir")
NOTES = "種類,No,対象,メモ,発言者\n指摘,,S-001,一覧に列を足したい,\n"
RUNS = "回,日付,結果,条件2〜4,要求の行,決定表の行,テストケース,仕様の行,判断,機能\n1,2026-11-02,抜けた,満たす,10,5,9,44,-,-\n"


def make_canon(root: Path, env: dict[str, str], place: str | None, claude_md: str | None, legacy_marker: bool) -> None:
    """正本（scaffold の試料）を作る。記録（仕様レビューの記録）は `place`（None なら直下）の下に置く。"""
    assert_in_tmp(root)
    for rel, body in scaffold_screens.base().items():
        write(root / "docs" / rel, body if isinstance(body, (str, bytes)) else json.dumps(body, ensure_ascii=False))
    base = root if place is None else root / place
    write(base / "spec-review" / "v1.csv", RUNS)
    if legacy_marker:
        write(root / "hooks" / "spec_loop_pages.py", "# 旧の置き場所のフック\n")
    if claude_md is not None:
        write(root / "CLAUDE.md", claude_md)
    git(root, env, "init", "-q")
    git(root, env, "add", "-A")
    git(root, env, "commit", "-q", "-m", "v1")


def normalized(out: str, root: Path, place: str | None) -> str:
    out = out.replace(str(root.resolve()), "<根>").replace(str(root), "<根>")
    if place is not None:
        out = out.replace(place + "/", "")
    # 生成した時点の HEAD の日時（双子で違う）。UTC で作ったコミットは git が `Z` で出す（CI の Linux。#1945）
    out = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})", "<日時>", out)
    out = re.sub(r"\b[0-9a-f]{64}\b", "<sha256>", out)  # 生成したモックの sha256（モックは表の出どころのコミットを持つ）
    return re.sub(r"\b[0-9a-f]{7,40}\b", "<sha>", out)


def tree_under(base: Path) -> dict[str, bytes]:
    if not base.is_dir():
        return {}
    return {p.relative_to(base).as_posix(): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def entry_results(root: Path, env: dict[str, str], scripts: Path, dev: Path, place: str | None) -> dict[str, object]:
    """入口を順に走らせた結果（正規化した出力）と、置き場所の下・直下の生成物。"""
    got: dict[str, object] = {}
    base = root if place is None else root / place
    code, out = run([str(scripts / "merge-versions.py"), "--spec-loop-dir", str(root)], root, env)
    got["merge-versions --spec-loop-dir"] = (code, out.strip())
    code, out = run([str(dev / "dev-loop" / "scripts" / "check-spec-writeback.py"), "--spec-loop-dir", str(root)], root, env)
    got["check-spec-writeback --spec-loop-dir"] = (code, out.strip())
    for name, args in (("scaffold 書く生成", []), ("scaffold --check", ["--check"]), ("scaffold --red-check", ["--red-check"])):
        code, out = run([str(scripts / "scaffold.py"), "--repo", str(root), *args], root, env)
        got[name] = (code, normalized(out, root, place))
    got["scaffold/ の中身"] = {k: normalized(v.decode("utf-8", "replace"), root, place) for k, v in tree_under(base / "scaffold").items()}
    got["Issue の本文"] = {k: normalized(v.decode("utf-8", "replace"), root, place) for k, v in tree_under(root / "build" / "scaffold" / "issues").items()}
    got["直下の scaffold/ が在る"] = place is not None and (root / "scaffold").exists()
    for name, args in (("green-list record", ["record"]), ("green-list check", ["check"])):
        code, out = run([str(scripts / "green-list.py"), *args, "--repo", str(root)], root, env)
        got[name] = (code, normalized(out, root, place))
    write(base / "reviews" / "2026-01-01" / "notes.csv", NOTES)
    code, out = run([str(scripts / "review-meeting.py"), "notes", str(root), str(base / "reviews" / "2026-01-01")], root, env)
    got["review-meeting notes"] = (code, normalized(out, root, place))
    git(root, env, "add", "-A")
    git(root, env, "commit", "-q", "-m", "生成と記録")
    code, out = run([str(scripts / "mock-review.py"), "start", str(root), "--date", "2026-01-02"], root, env)
    got["mock-review start"] = (code, normalized(out, root, place))
    got["mock-review の記録が置き場所に在る"] = (base / "mock-review" / "v1.csv").is_file()
    code, out = run([str(scripts / "mock-review.py"), "status", str(root)], root, env)
    got["mock-review status"] = (code, normalized(out, root, place))
    write(base / "spec-review" / "v1-findings.csv", "x\n")  # commit していない変更
    code, out = run([str(scripts / "judge-runs.py"), "blind", str(root), "1", "1", str(root / "a.md"), str(root / "b.md"), str(root / "out")], root, env)
    got["judge-runs blind"] = (code, normalized(out, root, place))
    return got


def check_twins(tmp: Path, env: dict[str, str], scripts: Path, dev: Path) -> None:
    layouts = {
        "直下": (None, None, True),
        "行あり": (PLACE, LINE, False),
        "既定": (DEFAULT, None, False),
        "対照": (PLACE, None, False),  # 行を外した正本——記録は PLACE に在るが、置き場所は既定の docs/_spec-loop
    }
    results = {}
    for label, (place, claude_md, legacy) in layouts.items():
        root = tmp / f"twin-{label}"
        make_canon(root, env, place, claude_md, legacy)
        results[label] = entry_results(root, env, scripts, dev, place)
    root_r, line_r, default_r, control_r = results["直下"], results["行あり"], results["既定"], results["対照"]
    check("直下の正本の置き場所が . でない", root_r["merge-versions --spec-loop-dir"] == (0, "."), repr(root_r["merge-versions --spec-loop-dir"]))
    check("行の正本の置き場所が行の値でない", line_r["merge-versions --spec-loop-dir"] == (0, PLACE), repr(line_r["merge-versions --spec-loop-dir"]))
    check("既定の正本の置き場所が docs/_spec-loop でない", default_r["merge-versions --spec-loop-dir"] == (0, DEFAULT), repr(default_r["merge-versions --spec-loop-dir"]))
    for label, got in results.items():
        check(f"dev-loop の写しの口が原本の口と違う: {label}", got["check-spec-writeback --spec-loop-dir"] == got["merge-versions --spec-loop-dir"],
              f"{got['check-spec-writeback --spec-loop-dir']!r} / {got['merge-versions --spec-loop-dir']!r}")
    check("scaffold の書く生成が直下の正本で通らない（試料が働いていない）", root_r["scaffold 書く生成"][0] == 0, repr(root_r["scaffold 書く生成"])[-400:])
    check("scaffold/ の生成物が作られていない（試料が働いていない）", bool(root_r["scaffold/ の中身"]) and bool(root_r["Issue の本文"]))
    check("mock-review の記録が置き場所に無い（直下）", root_r["mock-review の記録が置き場所に在る"])
    skip = {"merge-versions --spec-loop-dir", "check-spec-writeback --spec-loop-dir"}
    for name in root_r:
        if name in skip:
            continue
        check(f"双子の正本で入口の結果が違う（行あり）: {name}", root_r[name] == line_r[name],
              f"直下={str(root_r[name])[-300:]!r} / 行あり={str(line_r[name])[-300:]!r}")
        check(f"双子の正本で入口の結果が違う（既定）: {name}", root_r[name] == default_r[name],
              f"直下={str(root_r[name])[-300:]!r} / 既定={str(default_r[name])[-300:]!r}")
    check("行の正本で直下に scaffold/ を作った", not line_r["直下の scaffold/ が在る"] and not default_r["直下の scaffold/ が在る"])
    body = "\n".join((tmp / "twin-行あり" / "build" / "scaffold" / "issues" / name).read_text(encoding="utf-8")
                     for name in sorted(os.listdir(tmp / "twin-行あり" / "build" / "scaffold" / "issues")) if name.endswith(".md"))
    check("Issue の本文のパスが置き場所の下でない", f"{PLACE}/scaffold/tests" in body and "-s scaffold/tests" not in body, body[:300])
    check("陽性対照: 行を外した正本でも scaffold が同じ結果（置き場所を読んでいない）", control_r["scaffold 書く生成"] != root_r["scaffold 書く生成"],
          repr(control_r["scaffold 書く生成"])[-300:])


# ---- 5. 拒否は入口まで届く

def check_refusals(tmp: Path, env: dict[str, str], scripts: Path, dev: Path) -> None:
    cases = {
        "版のディレクトリの中": ("spec-loop の置き場所: docs/v1/records\n", []),
        "旧と新の両方": (None, ["scaffold/", f"{DEFAULT}/spec-review/"]),
    }
    for label, (claude_md, entries) in cases.items():
        root = tmp / f"refuse-{label}"
        make_canon(root, env, None, claude_md, False)
        for entry in entries:
            (root / entry).mkdir(parents=True, exist_ok=True)
        write(root / "reviews-x" / "notes.csv", NOTES)
        calls = {
            "merge-versions --spec-loop-dir": [str(scripts / "merge-versions.py"), "--spec-loop-dir", str(root)],
            "check-spec-writeback --spec-loop-dir": [str(dev / "dev-loop" / "scripts" / "check-spec-writeback.py"), "--spec-loop-dir", str(root)],
            "scaffold --dry-run": [str(scripts / "scaffold.py"), "--repo", str(root), "--dry-run"],
            "green-list check": [str(scripts / "green-list.py"), "check", "--repo", str(root)],
            "review-meeting notes": [str(scripts / "review-meeting.py"), "notes", str(root), str(root / "reviews" / "2026-01-01")],
            "mock-review status": [str(scripts / "mock-review.py"), "status", str(root)],
            "judge-runs blind": [str(scripts / "judge-runs.py"), "blind", str(root), "1", "1", "a", "b", str(root / "out")],
            "init-mkdocs --dry-run": [str(scripts / "init-mkdocs.py"), str(root), "--dry-run"],
            "render-diagrams --check": [str(scripts / "render-diagrams.py"), str(root), "--check"],
        }
        for name, argv in calls.items():
            code, out = run(argv, root, env)
            check(f"拒否が入口に届かない（{label}）: {name}", code != 0 and "spec-loop の" in out and ("置き場所" in out or "両方" in out),
                  f"{code} {out[-300:]!r}")


# ---- 6. init-mkdocs

def check_init_mkdocs(tmp: Path, env: dict[str, str], scripts: Path) -> None:
    template = SPEC_LOOP / "templates" / "mkdocs"
    fresh = tmp / "mk-fresh"
    fresh.mkdir()
    code, out = run([str(scripts / "init-mkdocs.py"), str(fresh)], fresh, env)
    config = (fresh / "mkdocs.yml").read_text(encoding="utf-8") if (fresh / "mkdocs.yml").is_file() else ""
    want = (template / "mkdocs.yml").read_text(encoding="utf-8")
    want = want.replace("  - hooks/spec_loop_pages.py\n", f"  - {DEFAULT}/hooks/spec_loop_pages.py\n", 1)
    want = want.replace("  /screen-spec/renderers/\n", "  /screen-spec/renderers/\n  /_spec-loop/\n", 1)
    check("空の根の mkdocs.yml が置き場所に合っていない", code == 0 and config == want, out[-300:])
    check("空の根のフックが置き場所の下に無い", (fresh / DEFAULT / "hooks" / "spec_loop_pages.py").is_file() and not (fresh / "hooks").exists())
    hook = tmp / "hook" / "x_pages.py"
    write(hook, "X = 1\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(fresh), "--hook", str(hook)], fresh, env)
    check("登録が置き場所の下に無い", code == 0 and (fresh / DEFAULT / "hooks" / "spec_loop_plugins" / "x_pages.py").is_file()
          and "注意:" not in out and (fresh / "mkdocs.yml").read_text(encoding="utf-8") == want, out[-300:])
    dot = tmp / "mk-dot"
    dot.mkdir()
    write(dot / "CLAUDE.md", "spec-loop の置き場所: .\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(dot)], dot, env)
    check("行の . の根が雛形と同じバイトでない", code == 0 and (dot / "mkdocs.yml").read_bytes() == (template / "mkdocs.yml").read_bytes()
          and (dot / "hooks" / "spec_loop_pages.py").is_file(), out[-300:])
    legacy = tmp / "mk-legacy"
    write(legacy / "hooks" / "spec_loop_pages.py", "# 旧\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(legacy)], legacy, env)
    check("直下にフックが在る根が雛形の mkdocs.yml と同じバイトでない", code == 0
          and (legacy / "mkdocs.yml").read_bytes() == (template / "mkdocs.yml").read_bytes(), out[-300:])
    named = tmp / "mk-line"
    named.mkdir()
    write(named / "CLAUDE.md", LINE)
    run([str(scripts / "init-mkdocs.py"), str(named)], named, env)
    config = (named / "mkdocs.yml").read_text(encoding="utf-8") if (named / "mkdocs.yml").is_file() else ""
    check("行の根の mkdocs.yml の hooks と exclude_docs が置き場所でない",
          f"  - {PLACE}/hooks/spec_loop_pages.py\n" in config and "  /spec-loop-records/\n" in config, config[-400:])
    exists = tmp / "mk-exists"
    write(exists / "mkdocs.yml", "site_name: 既存\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(exists), "--hook", str(hook)], exists, env)
    check("在る mkdocs.yml を書き換えた", (exists / "mkdocs.yml").read_text(encoding="utf-8") == "site_name: 既存\n"
          and (exists / DEFAULT / "hooks" / "spec_loop_plugins" / "x_pages.py").is_file(), out[-300:])
    # 関門 1 パス目の指摘（#1945）: フックを置き場所へ移したのに mkdocs.yml が直下の hooks/ を指したままなら言う（名前だけで照らさない）
    stale = tmp / "mk-stale"
    write(stale / "mkdocs.yml", "site_name: 古い\nhooks:\n  - hooks/spec_loop_pages.py\n")
    write(stale / DEFAULT / "hooks" / "spec_loop_pages.py", (SPEC_LOOP / "templates" / "mkdocs" / "hooks" / "spec_loop_pages.py").read_text(encoding="utf-8"))
    code, out = run([str(scripts / "init-mkdocs.py"), str(stale), "--hook", str(hook)], stale, env)
    check("直下の hooks/ を指したままの mkdocs.yml を言わない", code == 0 and "指していない" in out and f"{DEFAULT}/hooks/spec_loop_pages.py" in out, out[-300:])
    write(stale / "mkdocs.yml", f"site_name: 新しい\nhooks:\n  - {DEFAULT}/hooks/spec_loop_pages.py\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(stale), "--hook", str(hook)], stale, env)
    check("置き場所のフックを指す mkdocs.yml を言った（陽性対照）", code == 0 and "指していない" not in out, out[-300:])
    # 関門 2 パス目の指摘（#1945）: 在る mkdocs.yml の exclude_docs に置き場所が無ければ言う・フックの項目は部分文字列で当てない
    check("在る mkdocs.yml の exclude_docs に置き場所が無いのを言わない", "exclude_docs に /_spec-loop/ が無い" in out, out[-300:])
    write(stale / "mkdocs.yml", f"site_name: 新しい\nhooks:\n  - {DEFAULT}/hooks/spec_loop_pages.py\nexclude_docs: |\n  /_spec-loop/\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(stale), "--hook", str(hook)], stale, env)
    check("exclude_docs に置き場所の在る mkdocs.yml で言った（陽性対照）", code == 0 and "exclude_docs" not in out and "注意:" not in out, out[-300:])
    rooted = tmp / "mk-rooted"
    write(rooted / "hooks" / "spec_loop_pages.py", (SPEC_LOOP / "templates" / "mkdocs" / "hooks" / "spec_loop_pages.py").read_text(encoding="utf-8"))
    write(rooted / "mkdocs.yml", f"site_name: 先に直した\nhooks:\n  - {DEFAULT}/hooks/spec_loop_pages.py\n")
    code, out = run([str(scripts / "init-mkdocs.py"), str(rooted), "--hook", str(hook)], rooted, env)
    check("直下の形で、置き場所のフックを指す mkdocs.yml を部分文字列で通した", code == 0 and "指していない" in out, out[-300:])


# ---- 7. 正本のディレクトリの下の置き場所が混ざらない

def check_not_mixed(tmp: Path, env: dict[str, str], scripts: Path, screen_scripts: Path, spec_loop: Path) -> None:
    root = tmp / "mixed"
    write(root / "docs" / "v1" / "shared" / "x.md", "# x\n")
    write(root / DEFAULT / "scaffold" / "refs" / "flow.drawio", "<mxfile/>\n")
    code, out = run([str(scripts / "render-diagrams.py"), str(root), "--check"], root, env)
    check("render-diagrams が置き場所の下の図をたどった", code == 0 and "0 件" in out, f"{code} {out[-300:]!r}")
    write(root / "docs" / "v1" / "requirements" / "flow.drawio", "<mxfile/>\n")
    code, out = run([str(scripts / "render-diagrams.py"), str(root), "--check"], root, env)
    check("陽性対照: render-diagrams が置き場所の外の図を拾わない", code == 1 and "flow.svg" in out, f"{code} {out[-300:]!r}")

    repo = tmp / "mixed-git"
    write(repo / "docs" / "v1" / "shared" / "x.md", "# x\n")
    git(repo, env, "init", "-q")
    git(repo, env, "add", "-A")
    git(repo, env, "commit", "-q", "-m", "x")
    write(repo / DEFAULT / "mock-review" / "v1.csv", "x\n")
    mock = load(screen_scripts / "build-mock.py", "build_mock_for_spec_loop_dir")
    versions = load(spec_loop / "scripts" / "merge-versions.py", "merge_versions_for_build_mock")
    saved = dict(os.environ)
    try:
        os.environ.clear()
        os.environ.update(env)
        clean = mock.source_of_tables(repo / "docs", versions)
        write(repo / "docs" / "v1" / "shared" / "y.md", "# y\n")
        dirty = mock.source_of_tables(repo / "docs", versions)
    finally:
        os.environ.clear()
        os.environ.update(saved)
    check("build-mock が置き場所の下の未コミットの変更を docs の変更に数えた", "未コミット" not in clean, clean)
    check("陽性対照: build-mock が版の下の未コミットの変更を数えない", "docs に未コミットの変更あり" in dirty, dirty)


def check_old_spec_loop(tmp: Path, env: dict[str, str], spec_loop: Path, screen_scripts: Path) -> None:
    """狭いパスの指摘（#1945 の R2）: 置き場所を読めない古い spec-loop では、screen-spec がフックを登録せずに 2 で止まる。"""
    old = tmp / "old-spec-loop"
    shutil.copytree(spec_loop, old, ignore=shutil.ignore_patterns("__pycache__"))
    versions = old / "scripts" / "merge-versions.py"
    body = versions.read_text(encoding="utf-8")
    assert body.count("def spec_loop_dir(") == 1
    # 関数は残したまま名前の目印だけを消す（古い版の代わり。ほかのスクリプトの読み込みは壊さない）
    versions.write_text(body.replace("def spec_loop_dir(", "def _spec_loop_dir_old(") + "\nspec_loop_dir = _spec_loop_dir_old\n", encoding="utf-8")
    for name, plugin, expected in (("old", old, 2), ("new", spec_loop, 0)):
        root = tmp / f"register-{name}"
        write(root / "docs" / "v1" / "shared" / "x.md", "# x\n")
        code, out = run([str(screen_scripts / "write-screens.py"), "mkdocs", str(root / "docs"), "--spec-loop", str(plugin)], root, env)
        made = sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file() and "docs/v1" not in str(path.relative_to(root)))
        if expected == 2:
            check("古い spec-loop でも screen-spec がフックを登録した", code == 2 and "登録していない" in out and made == [], f"{code} {made} {out[-300:]!r}")
        else:
            check("陽性対照: 今の spec-loop で screen-spec がフックを登録しない", code == 0 and any("screen_spec_pages.py" in m for m in made), f"{code} {made} {out[-300:]!r}")


# ---- 8. readiness

def check_readiness(tmp: Path, env: dict[str, str], spec_loop: Path, dev: Path) -> None:
    readiness = load(dev / "readiness" / "scripts" / "readiness.py", "readiness_for_spec_loop_dir")
    scaffold = readiness.load_spec_loop(spec_loop)
    canon = tmp / "ready-canon"
    for rel, body in scaffold_screens.base().items():
        write(canon / "docs" / rel, body if isinstance(body, (str, bytes)) else json.dumps(body, ensure_ascii=False))
    write(canon / "spec-review" / "v1.csv", RUNS)
    product = tmp / "ready-product"
    write(product / "CLAUDE.md", LINE.replace(PLACE, "docs/sl"))
    (product / "docs" / "sl" / "scaffold" / "tests").mkdir(parents=True)
    readiness.merged(scaffold, canon, product)
    check("readiness が製品のリポジトリの置き場所の scaffold/ を読まない", scaffold.OUT_DIR == "docs/sl/scaffold", scaffold.OUT_DIR)
    readiness.merged(scaffold, canon, canon)
    check("readiness が同じリポジトリの置き場所を読まない", scaffold.OUT_DIR == "scaffold", scaffold.OUT_DIR)


def main() -> int:
    original = load(SPEC_LOOP / "scripts" / "merge-versions.py", "merge_versions_spec_loop_dir")
    copy = load(DEV_LOOP_SCRIPTS / "check-spec-writeback.py", "check_spec_writeback_spec_loop_dir")
    seed = int(os.environ.get("SPEC_LOOP_DIR_SEED") or random.SystemRandom().randrange(1 << 30))
    print(f"seed: {seed}")
    with tempfile.TemporaryDirectory(prefix="spec-loop-dir-test-") as tmp:
        tmp_path = Path(tmp)
        differ = check_reading(tmp_path, original, copy)
        check("dev-loop の写しの読み方が原本と食い違う", not differ, ", ".join(differ))
        # 陽性対照: 写しの版のディレクトリの判定を外すと、突き合わせが食い違いを見つける
        source = (DEV_LOOP_SCRIPTS / "check-spec-writeback.py").read_text(encoding="utf-8")
        before = "        if SPEC_LOOP_VERSION_LIKE.match(parts[1].lower()):\n"
        if source.count(before) != 1:
            check("陽性対照が届いていない: 写しの版の判定", False, f"{source.count(before)} 回")
        else:
            broken = tmp_path / "broken-copy.py"
            broken.write_text(source.replace(before, "        if False:\n"), encoding="utf-8")
            broken_copy = load(broken, "broken_copy_spec_loop_dir")
            differ = check_reading(tmp_path, original, broken_copy, label="-mut")
            check("陽性対照: 写しを崩しても突き合わせが食い違いを見つけない", sorted(differ) == sorted(
                ["版のディレクトリの中は拒否", "版のディレクトリそのものも拒否", "大文字の版も拒否"]), ", ".join(differ))

        test_value_property_I5(tmp_path, original, copy, seed)
        test_copy_property_I9(tmp_path, original, copy, seed)
        # 陽性対照: 原本の版の形の判定を外すと、性質の反例が出る
        msource = (SPEC_LOOP / "scripts" / "merge-versions.py").read_text(encoding="utf-8")
        mbefore = "    if VERSION_LIKE.match(parts[1].lower()):\n"
        if msource.count(mbefore) != 1:
            check("陽性対照が届いていない: 原本の版の判定", False, f"{msource.count(mbefore)} 回")
        else:
            folder = tmp_path / "broken-scripts"
            shutil.copytree(SPEC_LOOP / "scripts", folder, ignore=shutil.ignore_patterns("__pycache__"))
            mutated = folder / "merge-versions.py"
            mutated.write_text(msource.replace(mbefore, "    if False:\n"), encoding="utf-8")
            wrong, _ = check_property(tmp_path, load(mutated, "broken_original_spec_loop_dir"), copy, seed, label="-mut")
            check(f"陽性対照: 原本の版の判定を外しても性質の反例が出ない（seed {seed}）", bool(wrong))

        home = tmp_path / "home"
        home.mkdir()
        env = git_env(home)
        spec_loop, scripts, screen_scripts, dev = copy_plugins(tmp_path / "work")
        check_twins(tmp_path, env, scripts, dev)
        check_refusals(tmp_path, env, scripts, dev)
        check_init_mkdocs(tmp_path, env, scripts)
        check_not_mixed(tmp_path, env, scripts, screen_scripts, spec_loop)
        check_old_spec_loop(tmp_path, env, spec_loop, screen_scripts)
        check_readiness(tmp_path, env, spec_loop, dev)

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 読み方の試料 {len(SAMPLES)} 件・性質の例 {len(property_values(seed))} 件・双子の正本と入口")
    return 0


if __name__ == "__main__":
    sys.exit(main())
