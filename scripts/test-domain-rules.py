#!/usr/bin/env python3
"""design-system の `domain-rules.py`（索引の層 `規則` を、spec-review の Domain Checker の照合先の一覧にして出す。#1605）の回帰テスト。

    python3 scripts/test-domain-rules.py

**本体はプラグインの中にある**（`plugins/design-system/scripts/domain-rules.py`）。同じ場所の `check-design-system.py`（spec-loop の見つけ方）と、spec-loop の `external-profile.py`（外部の profile の読み方）を読み込むので、
**一時ディレクトリに design-system と本物の spec-loop の写し（`.claude-plugin/` と `scripts/`）を並べ、`python3 -I` で走らせる**（隣の `spec-loop` を見つける形）。

見るもの（計画ファイル `docs/plans/issue-1605.md` の受入基準 A1〜A6）:

1. **出すものの形**（A2）——一時の git リポジトリに作った profile（タグつき）から、`区分` の語彙の順の節・行ごとの ID・対象・要約・本文の参照・タグの時点を読むコマンド。
   **本物の生成器（`build-outputs.py`）で作った索引をコミットしてタグを付けた試料でも 0 で、表の規則の行が全部出る**。
2. **切れたリンク**（A3）——行に印を付けて残し 1。消さない同じ試料で 0（陽性対照。手で作った profile と本物の生成器の索引の両方）。
3. **形に反する層で止まる**（A4）——見出し・`区分`・`対象`・`要約`・改行・符号化した改行・形式の版で 4、層が無いは 3、clone・タグで 4、引数で 2。崩さない試料で 0（陽性対照）。
4. **読むだけ**（A5）——走らせた前後で、clone の `git status --porcelain`・HEAD・`git for-each-ref`、案件の根の全ファイル（中身まで）が変わらず、写したプラグインに `__pycache__` ができない。
5. **本体の定数が `references/outputs.md` の「規則の層（#1605）」と一致し、作る側（`build-outputs.py` の `LAYERS`・`FORMAT_VERSION`）と表の検査（`check-design-system.py` の `RULE_KINDS`・`WHOLE`・`SEPARATOR`）と、
   表の原本（`references/tree.md` の「規則」の `区分`）とも一致する**（A1。原本を崩すと不一致になる陽性対照つき）。
6. **依存の向き**（A6）——本体が読み込むのは `check-design-system.py` と spec-loop の `external-profile.py` だけ（platform-spec を読み込む行を植えた陽性対照で落ちる）。
7. **変異テスト**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなること。**変異の数は docstring の「守ること」の行の数以上**（手で数えない）。
   変異ごとに、壊す箇所が本体にちょうど 1 回現れることを先に確かめる。

**このテストは実環境を触らない。** `HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`DESIGN_SYSTEM_SPEC_LOOP`・`SPEC_PROFILE_CLONE`・`GIT_*` を子に渡さない。
git は `GIT_CONFIG_GLOBAL=/dev/null`・`GIT_CONFIG_NOSYSTEM=1` で走らせる。ネットワークには出ない。
"""
from __future__ import annotations

import importlib.util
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
TARGET = "domain-rules.py"
SOURCE = PLUGIN / "scripts" / TARGET
OUTPUTS_MD = PLUGIN / "references" / "outputs.md"
TREE_MD = PLUGIN / "references" / "tree.md"
REPO = "acme/guide"
NAME = "acme-ds"
CANON = "design-system"
TABLE = f"{CANON}/v1/requirements/design/data/rules.csv"
TMP_PREFIX = "domain-rules-test-"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load(REAL_REPO / "scripts" / "test-check-design-system.py", "test_check_design_system_for_domain_rules")


def clean_env(home: Path) -> dict[str, str]:
    drop = ("CLAUDE_CONFIG_DIR", "DESIGN_SYSTEM_SPEC_LOOP", "SPEC_PROFILE_CLONE", "PYTHONDONTWRITEBYTECODE")
    env = {k: v for k, v in os.environ.items() if k not in drop and not k.startswith("GIT_")}
    env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


def git(repo: Path, env: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                           "-c", "tag.gpgsign=false", *args], capture_output=True, text=True, env=env, timeout=60)


def stage(tmp: Path, script: str | None = None) -> Path:
    plugins = tmp / "plugins"
    shutil.copytree(PLUGIN, plugins / "design-system", ignore=shutil.ignore_patterns("__pycache__"))
    (plugins / "spec-loop").mkdir(parents=True)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, plugins / "spec-loop" / part, ignore=shutil.ignore_patterns("__pycache__"))
    if script is not None:
        (plugins / "design-system" / "scripts" / TARGET).write_text(script, encoding="utf-8")
    return plugins


# ---- 手で作る profile（タグごとに中身を替える）

PROFILE_OK = "層,形式の版,ファイル,重ねる先\n規則,1,rules.csv,\n"
HEAD = "ID,要約,リンク,区分,対象\n"
# 層の行の順は 文言 → 原則 → アクセシビリティ（節は語彙の順に並べ替わる）
ROWS = [
    f"RUL-002,エラーの文言は直し方まで書く,{TABLE},文言,CMP-001、PAT-001",
    f"RUL-001,1 画面に主ボタンは 1 つまで,{TABLE},原則,全体",
    f"RUL-003,フォーカスを見えるようにする,{TABLE},アクセシビリティ,CMP-001",
]


def rules(*rows: str, head: str = HEAD) -> str:
    return head + "".join(r + "\n" for r in rows)


# タグ → profile の中で変えるファイル（`profile.csv`・`rules.csv`）と、リポジトリの根に足すファイル
TAGS: dict[str, dict[str, str]] = {
    "ok": {},
    "broken": {"rules.csv": rules(ROWS[0].replace(TABLE, f"{CANON}/v9/requirements/design/data/rules.csv"), *ROWS[1:])},
    "head": {"rules.csv": "ID,要約,リンク,区分\n" + "".join(",".join(r.split(",")[:4]) + "\n" for r in ROWS)},
    "blankhead": {"rules.csv": "\n\n" + rules(*ROWS)},
    "kind": {"rules.csv": rules(ROWS[0].replace(",文言,", ",デザイン,"), *ROWS[1:])},
    "target": {"rules.csv": rules(ROWS[0].replace(",CMP-001、PAT-001", ",、"), *ROWS[1:])},
    "summary": {"rules.csv": rules(ROWS[0].replace("エラーの文言は直し方まで書く", " "), *ROWS[1:])},
    "newline": {"rules.csv": rules(ROWS[0].replace("直し方まで", "直し方 まで"), *ROWS[1:])},
    "encnl": {"rules.csv": rules(ROWS[0].replace(TABLE, TABLE + "%0A"), *ROWS[1:])},
    "fmt2": {"profile.csv": PROFILE_OK.replace("規則,1,", "規則,2,")},
    "nolayer": {"profile.csv": "層,形式の版,ファイル,重ねる先\n部品,1,rules.csv,\n"},
    "encoded": {"rules.csv": rules(*ROWS, "RUL-004,画面の名前は名詞にする,design-system/a%20b.md#%E6%89%8B%E9%A0%86,文言,全体"),
                "@design-system/a b.md": "# 手順\n"},
    "dotted": {"rules.csv": rules(*ROWS, f"RUL-004,画面の名前は名詞にする,{CANON}/x/../v1/requirements/design/data/rules.csv,文言,全体")},
}


def make_guide(tmp: Path, env: dict) -> Path:
    repo = tmp / "guide"
    repo.mkdir()
    for args in (("init", "-q"),):
        git(repo, env, *args)
    for tag, changes in TAGS.items():
        for p in list(repo.iterdir()):
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        files = {f"spec-profile/{NAME}/profile.csv": PROFILE_OK, f"spec-profile/{NAME}/rules.csv": rules(*ROWS),
                 TABLE: "規則ID,区分,対象,規則,確かめ方,根拠\n"}
        for key, text in changes.items():
            files[key[1:] if key.startswith("@") else f"spec-profile/{NAME}/{key}"] = text
        for rel, text in files.items():
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        for args in (("add", "-A"), ("commit", "-q", "--allow-empty", "-m", tag), ("tag", tag)):
            r = git(repo, env, *args)
            if r.returncode != 0:
                raise RuntimeError(f"git {args}: {r.stderr}")
    return repo


class World:
    """手で作った profile の clone と、案件の根（`CLAUDE.md` に clone の行）を一度だけ作る。"""

    def __init__(self) -> None:
        self.dir = tempfile.TemporaryDirectory(prefix=TMP_PREFIX)
        self.tmp = Path(self.dir.name)
        self.env = clean_env(self.tmp)
        self.guide = make_guide(self.tmp, self.env)
        self.project = self.tmp / "project"
        self.project.mkdir()
        (self.project / "CLAUDE.md").write_text(f"# 案件\n\n外部の profile の clone: {REPO} {self.guide}\n", encoding="utf-8")
        self.bare = self.tmp / "bare"  # clone の行を持たない案件の根
        self.bare.mkdir()

    def run(self, plugins: Path, args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
        args = [a.replace("{clone}", str(self.guide)).replace("{project}", str(self.project)).replace("{bare}", str(self.bare)) for a in args]
        return subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), *args],
                              capture_output=True, text=True, env=self.env, cwd=str(cwd or self.tmp), timeout=120)

    def close(self) -> None:
        self.dir.cleanup()


def P(tag: str) -> list[str]:
    """案件の根の CLAUDE.md の行で clone を探す形の引数。"""
    return [REPO, NAME, tag, "--project", "{project}"]


LINE_002 = f"- RUL-002（文言・対象: CMP-001、PAT-001）: エラーの文言は直し方まで書く——本文: {REPO}@ok:{TABLE}"
SECTIONS = ("## 原則\n\n- RUL-001（原則・対象: 全体）: 1 画面に主ボタンは 1 つまで——本文: " + f"{REPO}@ok:{TABLE}" + "\n\n## 文言\n\n" + LINE_002
            + "\n\n## アクセシビリティ\n\n- RUL-003（アクセシビリティ・対象: CMP-001）: フォーカスを見えるようにする")

# (名前, 引数, 期待する終了コード, 含むべき文字列（標準出力と標準エラー）, 標準出力に含んではならない文字列, cwd を案件の根にするか)
CASES: list[tuple[str, list[str], int, str, str, bool]] = [
    ("照合先の一覧", P("ok"), 0, LINE_002, "切れている", False),
    ("節の順", P("ok"), 0, SECTIONS, "", False),
    ("読み方", P("ok"), 0, "本文は手元の clone のタグの時点を読む: `git -C ", "", False),
    ("見出しの前の空の行", P("blankhead"), 0, LINE_002.replace("@ok:", "@blankhead:"), "", False),
    ("切れたリンク", P("broken"), 1, "（リンクが切れている: ファイルがその時点に無い）", "", False),
    ("見出し", P("head"), 4, "形式の版 1 の `ID,要約,リンク,区分,対象` でない", "RUL-", False),
    ("区分の語彙", P("kind"), 4, "RUL-002 の 区分 'デザイン' は語彙の外", "RUL-", False),
    ("対象が空", P("target"), 4, "RUL-002 の 対象 が空", "RUL-", False),
    ("要約が空", P("summary"), 4, "RUL-002 の 要約 が空", "RUL-", False),
    ("行の区切りの文字", P("newline"), 4, "RUL-002 の 要約 が改行を含む", "RUL-", False),
    ("符号化した改行", P("encnl"), 4, "RUL-002 の リンク が百分率で符号化した改行を含む", "RUL-", False),
    ("形式の版が範囲の外", P("fmt2"), 4, "受け付ける範囲（1 以上 2 未満）の外", "RUL-", False),
    ("層が無い", P("nolayer"), 3, "規則の層が無い", "RUL-", False),
    ("符号化したリンク", P("encoded"), 0, f"- RUL-004（文言・対象: 全体）: 画面の名前は名詞にする——本文: {REPO}@encoded:design-system/a b.md#手順", "a%20b", False),
    ("正規化したリンク", P("dotted"), 0, f"- RUL-004（文言・対象: 全体）: 画面の名前は名詞にする——本文: {REPO}@dotted:{TABLE}", "x/..", False),
    ("タグが無い", P("v9"), 4, "タグ v9 が無い", "RUL-", False),
    ("引数の clone", [REPO, NAME, "ok", "--clone", "{clone}", "--project", "{bare}"], 0, "出所: 引数 --clone", "", False),
    ("clone が見つからない", [REPO, NAME, "ok", "--project", "{bare}"], 4, "手元の clone が見つからない", "RUL-", False),
    ("案件の根の既定は今のディレクトリ", [REPO, NAME, "ok"], 0, "CLAUDE.md の `外部の profile の clone:` の行", "", True),
    ("案件の根を名指す", [REPO, NAME, "ok", "--project", "{project}"], 0, "CLAUDE.md の `外部の profile の clone:` の行", "", False),
    ("リポジトリの形", ["guide", NAME, "ok"], 2, "`<持ち主>/<リポジトリ>` の形", "", False),
    ("名前の形", [REPO, "a/b", "ok", "--project", "{project}"], 2, "デザインシステムの名前は", "", False),
    ("名前が ..", [REPO, "..", "ok", "--project", "{project}"], 2, "デザインシステムの名前は", "", False),
    ("タグの形", [REPO, NAME, "a..b", "--project", "{project}"], 2, "タグの名前が git の参照の名前に使えない形", "", False),
    ("引数が足りない", [REPO, NAME], 2, "usage:", "", False),
]


def check_case(world: World, plugins: Path, case) -> str | None:
    name, args, code, want, forbid, in_project = case
    proc = world.run(plugins, args, world.project if in_project else None)
    out = proc.stdout + proc.stderr
    if proc.returncode != code or want not in out or (forbid and forbid in proc.stdout):
        return f"{name}: 終了コード {proc.returncode}（期待 {code}）。出力の末尾: {out[-600:]!r}"
    if code != 0 and code != 1 and proc.stdout:
        return f"{name}: 止めたのに標準出力に出した: {proc.stdout[:200]!r}"
    return None


def test_cases(world: World) -> list[str]:
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        plugins = stage(Path(d))
        failures = [f for f in (check_case(world, plugins, c) for c in CASES) if f]
    print(f"  試料: {len(CASES)} 件")
    return failures


# ---- 本物の生成器の索引

def test_real_index() -> list[str]:
    """build-outputs.py で作った索引をコミットしてタグを付け、照合先の一覧が全部の規則の行を出す（A2）。散文・表を消すと 1（A3 の陽性対照）。"""
    failures = []
    rules_rows = ["RUL-001,アクセシビリティ,全体,文字と背景のコントラストを保つ,機械:コントラスト比,Q-001",
                  "RUL-002,文言,CMP-001、PAT-001,エラーの文言は直し方まで書く,判定役,Q-001",
                  "RUL-003,使い方,PAT-001,消す前に確認ダイアログを出す,人,Q-001"]
    files = T.base(RUL=T.csv_of(T.RUL_HEAD, rules_rows))
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        env = clean_env(tmp)
        plugins = stage(tmp)
        repo = tmp / "repo"
        canon = repo / CANON
        canon.mkdir(parents=True)
        (repo / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
        for rel, text in files.items():
            target = canon / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        built = subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / "build-outputs.py"), str(canon)],
                               capture_output=True, text=True, env=env, timeout=180)
        if built.returncode != 0:
            return [f"本物の生成器: {built.returncode} {(built.stdout + built.stderr)[-500:]}"]
        for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "v1"), ("tag", "release-v1")):
            r = git(repo, env, *args)
            if r.returncode != 0:
                return [f"git {args}: {r.stderr[-300:]}"]

        def run(tag: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / TARGET), REPO, NAME, tag, "--clone", str(repo),
                                   "--project", str(tmp)], capture_output=True, text=True, env=env, timeout=120)
        good = run("release-v1")
        want = [f"- RUL-001（アクセシビリティ・対象: 全体）: 文字と背景のコントラストを保つ——本文: {REPO}@release-v1:{TABLE}",
                f"- RUL-002（文言・対象: CMP-001、PAT-001）: エラーの文言は直し方まで書く——本文: {REPO}@release-v1:{TABLE}",
                f"- RUL-003（使い方・対象: PAT-001）: 消す前に確認ダイアログを出す——本文: {REPO}@release-v1:{TABLE}"]
        if good.returncode != 0 or any(w not in good.stdout for w in want):
            failures.append(f"本物の生成器の索引: {good.returncode} {(good.stdout + good.stderr)[-700:]!r}")
        elif not (good.stdout.index("## 使い方") < good.stdout.index("## 文言") < good.stdout.index("## アクセシビリティ")):
            failures.append(f"本物の生成器の索引: 節が語彙の順でない: {good.stdout!r}")
        # 陽性対照: 索引が指す表を消すと、切れたリンクで 1
        for args in (("rm", "-q", TABLE), ("commit", "-q", "-m", "drop"), ("tag", "release-v2")):
            git(repo, env, *args)
        broken = run("release-v2")
        if broken.returncode != 1 or broken.stdout.count("（リンクが切れている: ファイルがその時点に無い）") != 3:
            failures.append(f"本物の生成器の索引の陽性対照（表を消す）: {broken.returncode} {(broken.stdout + broken.stderr)[-500:]!r}（期待 1 と 3 行の印）")
    # 作る側が原本の「改行を含めない」を守る: 改行を含む規則の文では表の検査が違反にし、生成器は作らない（1）
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        tmp = Path(d)
        env = clean_env(tmp)
        plugins = stage(tmp)
        canon = tmp / "repo" / CANON
        canon.mkdir(parents=True)
        (canon.parent / "CLAUDE.md").write_text(f"# ガイド\n\n正本のディレクトリ: {CANON}\n", encoding="utf-8")
        # 読む側が 4 にする形を 1 つずつ作る側に入れる（途中・末尾・先頭の改行、区分の改行、印のあるセルの改行、区切りだけの対象）
        for label, row, want in (("途中の改行", 'RUL-004,文言,全体,"エラーの文言は\n直し方まで書く",人,Q-001', "RUL-004 規則: 改行を含む"),
                                 ("末尾の改行", 'RUL-004,文言,全体,"直し方まで書く\n",人,Q-001', "RUL-004 規則: 改行を含む"),
                                 ("先頭の改行", 'RUL-004,文言,全体,"\u2028直し方まで書く",人,Q-001', "RUL-004 規則: 改行を含む"),
                                 ("区分の改行", 'RUL-004,"文言\n",全体,直し方まで書く,人,Q-001', "RUL-004 区分: 改行を含む"),
                                 ("印のあるセルの改行", 'RUL-004,文言,全体,"未定（Q-002）\nあとで",人,Q-001', "RUL-004 規則: 改行を含む"),
                                 ("区切りだけの対象", "RUL-004,文言,、,直し方まで書く,人,Q-001", "RUL-004 対象: 区切り")):
            shutil.rmtree(canon)
            canon.mkdir()
            for rel, text in T.base(RUL=T.csv_of(T.RUL_HEAD, rules_rows + [row])).items():
                target = canon / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            built = subprocess.run([sys.executable, "-I", str(plugins / "design-system" / "scripts" / "build-outputs.py"), str(canon)],
                                   capture_output=True, text=True, env=env, timeout=180)
            if built.returncode != 1 or want not in built.stdout + built.stderr or (canon.parent / "spec-profile").exists():
                failures.append(f"作る側が読む側の拒む行（{label}）で止まらない: {built.returncode} {(built.stdout + built.stderr)[-400:]!r}")
    print("  本物の生成器の索引: release-v1・release-v2")
    return failures


# ---- 読むだけ

def tree_state(root: Path) -> dict[str, bytes | None]:
    return {str(p.relative_to(root)): (p.read_bytes() if p.is_file() else None) for p in sorted(root.rglob("*")) if ".git" not in p.relative_to(root).parts}


def clone_state(world: World) -> tuple:
    return tuple(git(world.guide, world.env, *a).stdout for a in (("status", "--porcelain"), ("rev-parse", "HEAD"), ("for-each-ref",)))


def test_read_only(world: World, script: str | None = None) -> list[str]:
    failures = []
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        plugins = stage(Path(d), script)
        before = (clone_state(world), tree_state(world.guide), tree_state(world.project))
        for args in (P("ok"), P("broken"), P("kind"), [REPO, NAME, "ok", "--clone", "{clone}", "--project", "{bare}"]):
            world.run(plugins, args)
        after = (clone_state(world), tree_state(world.guide), tree_state(world.project))
        if before != after:
            failures.append("読むだけ: clone か案件の根が変わった")
        caches = sorted(str(p.relative_to(plugins)) for p in plugins.rglob("__pycache__"))
        if caches:
            failures.append(f"読むだけ: 写したプラグインに __pycache__ ができた: {caches}")
    return failures


# ---- 原本と写し

def section(text: str, heading: str) -> str:
    start = text.index(heading)
    rest = text[start + len(heading):]
    m = re.search(r"\n#{1,3} ", rest)
    return rest[: m.start()] if m else rest


def refs_of(outputs: str, tree: str) -> dict:
    sec = section(outputs, "### 規則の層（#1605）")
    table = [line for line in sec.splitlines() if line.startswith("| `")]
    columns = [re.match(r"\| `([^`]+)`", line).group(1) for line in table if not line.startswith("| `規則` |")]
    kinds_cell = next(line for line in table if line.startswith("| `区分` |")).split("|")[2]
    kinds = tuple(re.findall(r"`([^`]+)`", kinds_cell.split("のどれか")[0]))
    target_cell = next(line for line in table if line.startswith("| `対象` |")).split("|")[2]
    whole = re.match(r"\s*`([^`]+)`", target_cell).group(1)
    sep = re.search(r"複数なら `([^`]+)` で区切る", target_cell).group(1)
    rng = next(line for line in table if line.startswith("| `規則` |")).split("|")
    low, high = re.search(r"`([^`]+)`", rng[2]).group(1), re.search(r"`([^`]+)`", rng[3]).group(1)
    tree_rules = section(tree, "### 規則（`rules.csv`）")
    tree_kinds_cell = next(line for line in tree_rules.splitlines() if line.startswith("| `区分` |")).split("|")[2]
    tree_kinds = tuple(re.findall(r"`([^`]+)`", tree_kinds_cell))
    return {"columns": columns, "kinds": kinds, "whole": whole, "sep": sep, "range": (low, high), "tree_kinds": tree_kinds}


def compare(refs: dict, mod, build, chk) -> list[str]:
    p = []
    if refs["columns"] != mod.COLUMNS:
        p.append(f"列: 原本 {refs['columns']} / 本体 {mod.COLUMNS}")
    if refs["kinds"] != mod.KINDS:
        p.append(f"区分: 原本 {refs['kinds']} / 本体 {mod.KINDS}")
    if refs["tree_kinds"] != mod.KINDS:
        p.append(f"区分: tree.md の「規則」 {refs['tree_kinds']} / 本体 {mod.KINDS}")
    if refs["whole"] != mod.WHOLE or refs["sep"] != mod.SEPARATOR:
        p.append(f"対象: 原本 {refs['whole']!r}・{refs['sep']!r} / 本体 {mod.WHOLE!r}・{mod.SEPARATOR!r}")
    if refs["range"] != mod.FORMAT_RANGE:
        p.append(f"形式の版の範囲: 原本 {refs['range']} / 本体 {mod.FORMAT_RANGE}")
    made = [entry for entry in build.LAYERS if entry[0] == mod.LAYER]
    if len(made) != 1 or build.HEAD3 + made[0][4] != mod.COLUMNS:
        p.append(f"作る側の層 {mod.LAYER} の列 {made} / 本体 {mod.COLUMNS}")
    low, high = mod.FORMAT_RANGE
    if build.FORMAT_VERSION != low or low == high:
        p.append(f"作る側の形式の版 {build.FORMAT_VERSION} が範囲 {mod.FORMAT_RANGE} の下限でない")
    if len(made) == 1 and set(chk.RULE_INDEX_COLUMNS) != {"規則ID", made[0][3], *made[0][4]}:
        p.append(f"表の検査が改行を見る列 {chk.RULE_INDEX_COLUMNS} / 作る側が索引に出す列 規則ID・{made[0][3]}・{made[0][4]}")
    if tuple(chk.RULE_KINDS) != mod.KINDS or chk.WHOLE != mod.WHOLE or chk.SEPARATOR != mod.SEPARATOR:
        p.append(f"表の検査の語彙 {chk.RULE_KINDS}・{chk.WHOLE!r}・{chk.SEPARATOR!r} / 本体 {mod.KINDS}・{mod.WHOLE!r}・{mod.SEPARATOR!r}")
    return p


def test_copies() -> list[str]:
    mod = load(SOURCE, "domain_rules_under_test")
    build = load(PLUGIN / "scripts" / "build-outputs.py", "build_outputs_for_domain_rules")
    chk = load(PLUGIN / "scripts" / "check-design-system.py", "check_design_system_for_domain_rules_test")
    outputs, tree = OUTPUTS_MD.read_text(encoding="utf-8"), TREE_MD.read_text(encoding="utf-8")
    failures = compare(refs_of(outputs, tree), mod, build, chk)
    # 陽性対照: 原本を崩すと不一致になる
    for label, old, new in (("区分の語彙", "| `区分` | `原則`・`使い方`・`文言`・`アクセシビリティ`", "| `区分` | `原則`・`使い方`・`文章`・`アクセシビリティ`"),
                            ("列", "| `対象` | `全体` か", "| `対象群` | `全体` か"),
                            ("形式の版", "| `規則` | `1` | `2` |", "| `規則` | `1` | `3` |")):
        if outputs.count(old) != 1:
            failures.append(f"陽性対照（{label}）: 崩す箇所が原本に {outputs.count(old)} 回")
            continue
        try:
            broken = compare(refs_of(outputs.replace(old, new), tree), mod, build, chk)
        except (StopIteration, AttributeError, ValueError):
            broken = ["読めない"]
        if not broken:
            failures.append(f"陽性対照（{label}）: 原本を崩しても一致と言う")
    return failures


# ---- 依存の向き

LOAD_RE = re.compile(r"_load\(\s*\"[^\"]+\",\s*([^)]+)\)")


def loaded(source: str) -> set[str]:
    return {re.findall(r"\"([^\"]+\.py)\"", arg)[-1] if re.findall(r"\"([^\"]+\.py)\"", arg) else arg.strip() for arg in LOAD_RE.findall(source)}


def test_dependency() -> list[str]:
    source = SOURCE.read_text(encoding="utf-8")
    want = {"check-design-system.py", "external-profile.py"}
    failures = []
    if loaded(source) != want:
        failures.append(f"依存の向き: 読み込む先 {loaded(source)}（期待 {want}）")
    for word in ("platform-spec", "screen-spec"):
        if word in source.split('"""', 2)[2]:
            failures.append(f"依存の向き: 本体（docstring の外）が {word} の名前を持つ")
    planted = source + '\nx = _load("p", HERE.parent.parent / "platform-spec" / "scripts" / "profile-layers.py")\n'
    if loaded(planted) == want:
        failures.append("依存の向きの陽性対照: platform-spec を読み込む行を植えても見つけない")
    return failures


# ---- 変異

def caught(world: World, mutated: str, names: list[str]) -> bool:
    if names == ["読むだけ"]:
        return bool(test_read_only(world, mutated))
    with tempfile.TemporaryDirectory(prefix=TMP_PREFIX) as d:
        plugins = stage(Path(d), mutated)
        by_name = {c[0]: c for c in CASES}
        return any(check_case(world, plugins, by_name[n]) for n in names)


# docstring の「守ること」の行と同じ順の変異（1 行に 2 本のものもある）。(名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, list[str]]] = [
    ("層が無いのを 4 にする", '        raise Missing(f"デザインシステム {name}', '        raise Stop(f"デザインシステム {name}', ["層が無い"]),
    ("見出しを見ない", "            if head != COLUMNS:", "            if False:", ["見出し"]),
    ("見出しの前の空の行を飛ばさない", "if any(cell.strip() for cell in row)), [])", "if True), [])", ["見出しの前の空の行"]),
    ("区分の語彙を見ない", '        if row["区分"].strip() not in KINDS:', "        if False:", ["区分の語彙"]),
    ("対象の空を通す", '        if not targets(row["対象"]):', "        if False:", ["対象が空"]),
    ("要約の空を通す", '        if not row["要約"].strip():', "        if False:", ["要約が空"]),
    ("改行を \\n と \\r だけで見る", '    return len((value + "x").splitlines()) > 1', '    return "\\n" in value or "\\r" in value', ["行の区切りの文字"]),
    ("符号化した改行を通す", '            if column == "リンク" and has_newline(unquote(value)):', "            if False:", ["符号化した改行"]),
    ("形式の版の範囲を広げる", 'FORMAT_RANGE = ("1", "2")', 'FORMAT_RANGE = ("1", "3")', ["形式の版が範囲の外"]),
    ("節を語彙の順にしない", "    for kind in KINDS:", "    for kind in reversed(KINDS):", ["節の順"]),
    ("行に対象を載せない", "・対象: {SEPARATOR.join(targets(row['対象']))}）", "）", ["照合先の一覧"]),
    ("行に区分を載せない", "（{kind}・対象: ", "（対象: ", ["照合先の一覧"]),
    ("読み方を載せない", 'f"本文は手元の clone のタグの時点を読む: `git -C {shlex.quote(str(clone))} show {commit}:<パス>`（タグ {tag} のコミット）。",', "", ["読み方"]),
    ("正規化しない", '    raw, sharp, anchor = link.partition("#")', '    raw, sharp, anchor = link.partition("#"); safe_rel = (lambda path: path)', ["正規化したリンク"]),
    ("符号化を戻さない", "            path = decoded", "            pass", ["符号化したリンク"]),
    ("切れたリンクの印を付けない", "            if rid in broken:\n", "            if False:\n", ["切れたリンク"]),
    ("切れたリンクで 0", "    return 1 if broken else 0", "    return 0", ["切れたリンク"]),
    ("名前の形を見ない", "        if not NAME_RE.fullmatch(args[1]) or args[1] in (\".\", \"..\"):", "        if False:", ["名前の形", "名前が .."]),
    ("タグの形を見ない", "        if subprocess.run([\"git\", \"check-ref-format\"", "        if False and subprocess.run([\"git\", \"check-ref-format\"", ["タグの形"]),
    ("引数の clone を渡さない", "ext.find_clone(repo, clone_arg, project)", "ext.find_clone(repo, None, project)", ["引数の clone"]),
    ("案件の根を渡さない", "ext.find_clone(repo, clone_arg, project)", "ext.find_clone(repo, clone_arg, None)", ["案件の根を名指す"]),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True  # 読み込む", "sys.dont_write_bytecode = False  # 読み込む", ["読むだけ"]),
]


def guard_lines(source: str) -> int:
    doc = source.split('"""', 2)[1]
    block = doc.split("**守ること**:", 1)[1].split("**守らないもの**", 1)[0]
    return sum(1 for line in block.splitlines() if line.startswith("- "))


def test_mutations(world: World) -> list[str]:
    source = SOURCE.read_text(encoding="utf-8")
    failures = []
    if len(MUTATIONS) < guard_lines(source):
        failures.append(f"変異 {len(MUTATIONS)} 本が docstring の「守ること」の行 {guard_lines(source)} より少ない")
    # 陰性対照: 壊さない写しは全部の試料で期待どおり
    if caught(world, source, [c[0] for c in CASES]) or test_read_only(world, source):
        failures.append("陰性対照: 壊さない写しで期待どおりでない試料がある")
    for label, old, new, names in MUTATIONS:
        if source.count(old) != 1:
            failures.append(f"変異 {label}: 壊す箇所が本体に {source.count(old)} 回")
            continue
        if not caught(world, source.replace(old, new), names):
            failures.append(f"変異 {label}: 名指しした試料（{'・'.join(names)}）がどれも落ちない")
    print(f"  変異: {len(MUTATIONS)} 本（「守ること」の行 {guard_lines(source)}）")
    return failures


def main() -> int:
    failures: list[str] = []
    world = World()
    try:
        for label, fn in (("試料", lambda: test_cases(world)), ("本物の生成器", test_real_index), ("読むだけ", lambda: test_read_only(world)),
                          ("原本と写し", test_copies), ("依存の向き", test_dependency), ("変異", lambda: test_mutations(world))):
            found = fn()
            failures += [f"{label}: {f}" for f in found]
            print(f"  {label}: {'OK' if not found else f'NG {len(found)} 件'}")
    finally:
        world.close()
    if failures:
        print(f"NG: {len(failures)} 件")
        for f in failures:
            print(f"- {f}")
        return 1
    print("OK: domain-rules.py の回帰テスト")
    return 0


if __name__ == "__main__":
    sys.exit(main())
