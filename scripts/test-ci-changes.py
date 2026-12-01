#!/usr/bin/env python3
"""`scripts/ci-changes.py`（CI の差分の分類器。#1785）の回帰テスト。

**本体は一時ディレクトリの git リポジトリに写して走らせる**——差分を取る `git diff` は写した先のリポジトリで走り、実リポジトリには触れない。
`audit` は合成のキャッシュの記録と合成の `plugins.yml` で当てる。

## 見ること

- 分類（`decide`）: 軽いパスだけなら飛ばしてよい、1 つでも外れれば全部、境界（`plugins/orca-x/`・`docs` という名前のファイル）、
  `pull_request` 以外のイベント・差分が取れない・空なら全部
- CLI: `GITHUB_OUTPUT` に `skip=` の行を 1 行書く（どの場合も）、本物の `git diff`（一時リポジトリ）で軽い差分と重い差分、base が解決できなければ全部
- `audit`: 条件つきのジョブのスクリプトの記録が軽いパスに当たれば 1 で名指し、当たらなければ 0、記録が無ければ 3
- **実リポジトリの静的の歯止め**（受入基準 5）: `plugins.yml` で `needs.changes.outputs.skip` の条件を持つジョブが走らせるスクリプトのソースに、
  軽いパスの名前（**本体の `LIGHT` から作る**——`plugins/<名前>/` のプラグインの名前と `scripts/<ファイル>` のファイルの名前）が無く、スクリプト自体も軽いパスでない。
  名前を作れない軽いパスは `DYNAMIC_ONLY` と一致する（足したらテストを直すまで赤）。陽性対照: `test-tab-match.py` を条件つきのジョブに戻す・
  軽いパスに重いプラグインや `scripts/` を足すと赤
- **写しの突き合わせ**: 本体の出力の名前が、`test-check-all.py` の決まった形（`ALLOWED_IF`）と実物の `plugins.yml` の条件に一致する。
  軽いパスが実在する
- **変異**: 本体の「守ること」の行ごとに 1 つ壊し、上の契約が破れること（壊さない写しの陰性対照つき）

## 守らないもの

- 重いジョブのテストが軽いパスを読まないことの証明ではない（静的の歯止めは名前の字句。`docs/` と `marketplace.json` は試料の名前として現れるので静的には見ない——`audit` が見る）
- 本物の GitHub Actions での SKIPPED の扱いは見ない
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

# 写した本体を読み込んでも一時リポジトリに `__pycache__` を書かない（書くと `git add -A` が差分に入れ、軽い差分が重く見える）
sys.dont_write_bytecode = True

REAL_REPO = Path(__file__).resolve().parent.parent
TARGET = REAL_REPO / "scripts" / "ci-changes.py"
CHECK_ALL_TEST = REAL_REPO / "scripts" / "test-check-all.py"
WORKFLOW = REAL_REPO / ".github" / "workflows" / "plugins.yml"

failures: list[str] = []


def check(name: str, ok: bool) -> None:
    print(f"  {'ok' if ok else 'NG'}   {name}")
    if not ok:
        failures.append(name)


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *args],
                   check=True, capture_output=True)


FAKE_WORKFLOW = """\
name: fake
on:
  pull_request:
  push:
jobs:
  changes:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/ci-changes.py --event x
  check:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/test-light-reader.py
  heavy:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/test-heavy-a.py
      # - run: python3 scripts/test-commented.py
      - run: python3 scripts/test-heavy-b.py --shard 1/2
"""


def make_repo(root: Path, source: str) -> Path:
    """本体の写し（`source`）と合成の `plugins.yml` を置いた一時の git リポジトリ。main に 1 コミット。"""
    repo = root / "repo"
    assert REAL_REPO not in repo.resolve().parents, "実リポジトリの中に作ろうとした"
    (repo / "scripts").mkdir(parents=True)
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / "scripts" / "ci-changes.py").write_text(source, encoding="utf-8")
    (repo / ".github" / "workflows" / "plugins.yml").write_text(FAKE_WORKFLOW, encoding="utf-8")
    (repo / "README").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    return repo


def run(repo: Path, args: list[str], out: Path | None = None) -> tuple[int, str, str]:
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if out is not None:
        env["GITHUB_OUTPUT"] = str(out)
    p = subprocess.run([sys.executable, str(repo / "scripts" / "ci-changes.py"), *args],
                       capture_output=True, text=True, cwd=repo, env=env)
    written = out.read_text(encoding="utf-8") if out is not None and out.exists() else ""
    return p.returncode, p.stdout, written


def write_record(cache: Path, name: str, deps: dict) -> None:
    d = cache / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{len(list(d.iterdir()))}.json").write_text(json.dumps({"format": 2, "deps": deps}), encoding="utf-8")


def contract(source: str, root: Path) -> list[tuple[str, bool]]:
    """本体の写し `source` を一時リポジトリに置いて当てる契約。"""
    rows: list[tuple[str, bool]] = []
    repo = make_repo(root, source)
    mod = load(repo / "scripts" / "ci-changes.py", f"ci_changes_{abs(hash(str(root)))}")
    d = mod.decide
    rows += [
        ("葉のプラグイン・カタログ・docs/・test-tab-match.py だけなら飛ばしてよい",
         d("pull_request", ["plugins/orca/skills/orca/SKILL.md", "plugins/cmux/README.md", "plugins/workspace-setup/x",
                            ".claude-plugin/marketplace.json", "docs/plans/issue-1.md", "scripts/test-tab-match.py"])[0] is True),
        ("重いプラグインを 1 つでも含めば全部回す",
         d("pull_request", ["plugins/orca/README.md", "plugins/spec-loop/scripts/x.py"])[0] is False),
        ("scripts/ の別のファイル・.github/・表に無いパスは全部回す",
         all(d("pull_request", [p])[0] is False for p in
             ("scripts/check-all.py", ".github/workflows/plugins.yml", "CLAUDE.md", "plugins/new-plugin/x", ".claude-plugin/other.json"))),
        ("前方一致はパスの区切りで切る（plugins/orca-x/・docs という名前のファイル・docsx/）",
         all(d("pull_request", [p])[0] is False for p in ("plugins/orca-x/a", "docs", "docsx/a", "scripts/test-tab-match.py.bak",
                                                          " docs/evil.py", " plugins/orca/x"))),
        ("pull_request 以外のイベントは全部回す",
         all(d(e, ["docs/a.md"])[0] is False for e in ("push", "", "workflow_dispatch"))),
        ("差分が取れない・空なら全部回す", d("pull_request", None)[0] is False and d("pull_request", [])[0] is False
         and d("pull_request", ["", ""])[0] is False),
        # #1791: 空白だけの名前のファイルは表に無いパス（捨てない）
        ("空白だけの名前のファイルを含む差分は全部回す",
         all(d("pull_request", ["docs/a.md", p])[0] is False for p in (" ", "\t", "  ")) and d("pull_request", [" "])[0] is False),
    ]
    out = root / "out1"
    rc, _, w = run(repo, ["--event", "pull_request", "--paths", "docs/a.md"], out)
    rows.append(("軽い差分で GITHUB_OUTPUT に skip=true を 1 行書く", rc == 0 and w == "skip=true\n"))
    out = root / "out2"
    rc, _, w = run(repo, ["--event", "push", "--base", "origin/main"], out)
    rows.append(("push で GITHUB_OUTPUT に skip=false を 1 行書く", rc == 0 and w == "skip=false\n"))
    out = root / "out3"
    rc, _, w = run(repo, ["--event", "pull_request"], out)
    rows.append(("base を渡さない pull_request は skip=false", rc == 0 and w == "skip=false\n"))
    # 本物の git diff（一時リポジトリ）
    git(repo, "checkout", "-q", "-b", "light")
    (repo / "docs").mkdir()
    (repo / "docs" / "a.md").write_text("a\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "light")
    out = root / "out4"
    rc, _, w = run(repo, ["--event", "pull_request", "--base", "main"], out)
    rows.append(("本物の差分（docs/ だけ）で skip=true", rc == 0 and w == "skip=true\n"))
    (repo / "scripts" / "new.py").write_text("x\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "heavy")
    out = root / "out5"
    rc, _, w = run(repo, ["--event", "pull_request", "--base", "main"], out)
    rows.append(("本物の差分（scripts/ を含む）で skip=false", rc == 0 and w == "skip=false\n"))
    out = root / "out6"
    rc, _, w = run(repo, ["--event", "pull_request", "--base", "origin/no-such"], out)
    rows.append(("base が解決できなければ skip=false（終了コード 0）", rc == 0 and w == "skip=false\n"))
    # audit
    rows.append(("条件つきのジョブのスクリプトを集める（コメントアウトと check の行は除く）",
                 mod.gated_scripts(FAKE_WORKFLOW) == {"test-heavy-a.py", "test-heavy-b.py"}))
    cache = root / "cache-hit"
    write_record(cache, "test-heavy-a.py", {"files": ["scripts/test-heavy-a.py", "plugins/orca/skills/orca/SKILL.md"], "coarse": []})
    write_record(cache, "test-heavy-b.py", {"files": ["scripts/test-heavy-b.py"], "coarse": ["plugins/spec-loop"]})
    write_record(cache, "test-light-reader.py", {"files": ["docs/x.md"]})
    rc, so, _ = run(repo, ["audit", str(cache)])
    rows.append(("audit: 軽いパスを読んだ条件つきのスクリプトを名指して 1（check のスクリプトは名指さない）",
                 rc == 1 and "test-heavy-a.py" in so and "plugins/orca/skills/orca/SKILL.md" in so
                 and "test-light-reader.py" not in so and "軽いパスを読んだ: test-heavy-b.py" not in so))
    cache = root / "cache-coarse"
    write_record(cache, "test-heavy-a.py", {"files": [], "coarse": ["plugins/cmux"]})
    rc, so, _ = run(repo, ["audit", str(cache)])
    rows.append(("audit: 粗い単位（plugins/cmux）も軽いパスに当てる", rc == 1 and "plugins/cmux" in so))
    cache = root / "cache-clean"
    write_record(cache, "test-heavy-a.py", {"files": ["scripts/test-heavy-a.py"]})
    # 前の形の記録（`<名前>.json`。check-all.py が読まない）は数えない——軽いパスを読んだ記録でも当たりにせず、記録の無いスクリプトに名指す
    (cache / "test-heavy-b.py.json").write_text(json.dumps({"format": 1, "deps": {"files": ["plugins/orca/x"]}}), encoding="utf-8")
    rc, so, _ = run(repo, ["audit", str(cache)])
    rows.append(("audit: 当たらなければ 0、記録の無いスクリプトを名指す（前の形の記録は数えない）",
                 rc == 0 and "記録の無いスクリプト（見ていない）: test-heavy-b.py" in so))
    rc, so, _ = run(repo, ["audit", str(root / "cache-none")])
    rows.append(("audit: 記録が 1 本も無ければ 3", rc == 3))
    return rows


# 静的には見られない軽いパス（重いテストに試料の名前として現れる）——`audit` のトレースだけが見る。
# **軽いパスの一覧に、プラグインのディレクトリと `scripts/` のファイルのほかを足したら、ここに足すまで赤になる**（黙って静的の外に出さない）。
DYNAMIC_ONLY = {"docs/", ".claude-plugin/marketplace.json"}


def light_tokens(light) -> tuple[dict[str, str], set[str]]:
    """軽いパスから、重いテストのソースで探す名前（`{名前: 軽いパス}`）と、名前を作れない軽いパスを返す。

    `plugins/<名前>/` はプラグインの名前、`scripts/<ファイル>` は拡張子を除いたファイルの名前。**名前は `LIGHT` から作る**——
    直書きすると、軽いパスを広げたときに新しいパスを照合しない（#1785 の 1 パス目の /code-review）。
    """
    tokens: dict[str, str] = {}
    rest: set[str] = set()
    for p in light:
        m = re.fullmatch(r"plugins/([A-Za-z0-9_.-]+)/", p) or re.fullmatch(r"scripts/([A-Za-z0-9_.-]+)\.py", p)
        if m:
            tokens[m.group(1)] = p
        else:
            rest.add(p)
    return tokens, rest


def static_guard(workflow: str, mod, light=None) -> list[str]:
    """条件つきのジョブのスクリプトのうち、ソースに軽いパスの名前があるもの・それ自体が軽いパスのもの。"""
    tokens, _ = light_tokens(mod.LIGHT if light is None else light)
    # プラグインの名前は語の区切りで探す。`scripts/` のファイルは**文字列のパスの形**（`"…/x.py"`・`"x.py"`）だけ——
    # 開くなら文字列で名指すので。docstring の参照（「`x.py` と同じ形」）は数えない
    pats = [re.compile(rf"(?<=[\"'/]){re.escape(t)}\.py(?=[\"'])") if tokens[t].startswith("scripts/")
            else re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(t)}(?![A-Za-z0-9_])") for t in tokens]
    hits = []
    for name in sorted(mod.gated_scripts(workflow)):
        p = REAL_REPO / "scripts" / name
        rel = f"scripts/{name}"
        light_self = any(rel == q or (q.endswith("/") and rel.startswith(q)) for q in (mod.LIGHT if light is None else light))
        if light_self or (p.is_file() and any(r.search(p.read_text(encoding="utf-8")) for r in pats)):
            hits.append(name)
    return hits


def real_repo_checks() -> None:
    print("実リポジトリ（読むだけ）:")
    mod = load(TARGET, "ci_changes_real")
    wf = WORKFLOW.read_text(encoding="utf-8")
    gated = mod.gated_scripts(wf)
    check(f"条件つきのジョブのスクリプトが空でない（{len(gated)} 本。空振りしない）", len(gated) > 10)
    hits = static_guard(wf, mod)
    check("条件つきのジョブのスクリプトのソースに葉のプラグインの名前が無い（受入基準 5）", not hits)
    if hits:
        print(f"       {hits} — そのテストを check ジョブへ移すか、葉のパスを ci-changes.py の LIGHT から外す")
    # 陽性対照: test-tab-match.py を条件つきのジョブ（dev-loop）に戻すと赤
    anchor = "      - name: worktree スクリプトのテスト（#136 段 3）\n"
    planted = wf.replace(anchor, "      - run: python3 scripts/test-tab-match.py\n" + anchor, 1)
    check("陽性対照: test-tab-match.py を条件つきのジョブに戻した plugins.yml では歯止めが赤",
          planted != wf and "test-tab-match.py" in static_guard(planted, mod))
    check("test-tab-match.py は条件つきのジョブに無い（check で走る）", "test-tab-match.py" not in gated
          and "run: python3 scripts/test-tab-match.py" in wf)
    # 名前は LIGHT から作る（#1785 の 1 パス目）——重いプラグイン・scripts/ を軽いパスに足すと赤
    for extra in ("plugins/dev-loop/", "plugins/design-system/", "plugins/spec-loop/", "scripts/", "scripts/test-ledger.py"):
        check(f"陽性対照: 軽いパスに {extra} を足すと歯止めが赤", bool(static_guard(wf, mod, mod.LIGHT + (extra,))))
    _, rest = light_tokens(mod.LIGHT)
    check("名前を作れない軽いパスは、静的の外と決めたものだけ（足したらここを直すまで赤）", rest == DYNAMIC_ONLY)
    _, rest2 = light_tokens(mod.LIGHT + ("README.md",))
    check("陽性対照: 名前を作れない軽いパスを足すと上が赤", rest2 != DYNAMIC_ONLY)
    # 写しの突き合わせ
    cat = load(CHECK_ALL_TEST, "test_check_all_for_ci_changes")
    check("出力の名前が test-check-all.py の決まった形と一致する",
          cat.CLASSIFIER_OUTPUT == mod.OUTPUT_NAME and cat.CLASSIFIER_SCRIPT == TARGET.name
          and cat.ALLOWED_IF == f"needs.changes.outputs.{mod.OUTPUT_NAME} != 'true'")
    conds = re.findall(r"^    if:\s*(.+)$", wf, re.M)
    check(f"実物の plugins.yml の条件が全部決まった形（{len(conds)} 本）",
          len(conds) > 10 and all(c.strip() == cat.ALLOWED_IF for c in conds))
    check("changes ジョブの outputs が分類器の出力を写す",
          f"{mod.OUTPUT_NAME}: ${{{{ steps.classify.outputs.{mod.OUTPUT_NAME} }}}}" in wf)
    missing = [p for p in mod.LIGHT if not (REAL_REPO / p.rstrip("/")).exists()]
    check("軽いパスが実在する", not missing)
    if missing:
        print(f"       無い: {missing}")


MUTANTS = {
    "軽いパスに当たらないファイルを見ない": ("    if heavy:\n", "    if False:\n"),
    "pull_request 以外のイベントでも分類する": ('    if event != "pull_request":\n', "    if False:\n"),
    "差分が取れないと飛ばしてよいにする": ('        return False, "差分が取れなかった"', '        return True, "差分が取れなかった"'),
    "差分が空なら飛ばしてよいにする": ("    if not paths:\n", "    if False:\n"),
    "空白だけの名前のパスを捨てる（#1791 の前に戻す）": ('    paths = [p for p in paths if p != ""]', "    paths = [p for p in paths if p.strip()]"),
    "GITHUB_OUTPUT に書かない": ("    write_output(skip)\n", ""),
    "前方一致をパスの区切りで切らない": ("            if path.startswith(p):", '            if path.startswith(p.rstrip("/")):'),
    "audit が当たりを数えない": ("                        hits.setdefault(name, set()).add(d)", "                        pass"),
    "audit が記録の無いことを見ない": ("    if not seen:\n", "    if False:\n"),
    "差分のパスの前後の空白を外す": (
        "（頭に空白のある最上位のディレクトリ）は表に無いパス（#1785 の 2 パス目）\n",
        "（頭に空白のある最上位のディレクトリ）は表に無いパス（#1785 の 2 パス目）\n    path = path.strip()\n"),
    "audit が前の形の記録も読む": (
        '        if not entry.is_dir() or entry.name not in scripts:\n            continue\n        name = entry.name\n'
        '        for f in (q for q in entry.iterdir() if q.is_file() and q.suffix == ".json"):',
        '        name = entry.name[:-5] if entry.name.endswith(".json") else entry.name\n        if name not in scripts:\n            continue\n'
        '        for f in ([entry] if entry.is_file() else [q for q in entry.iterdir() if q.is_file()]):'),
}


def main() -> int:
    real_repo_checks()
    src = TARGET.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        print("契約（本体そのまま——全部通らなければならない）:")
        for name, ok in contract(src, root / "real"):
            check(name, ok)
        print("変異（1 箇所ずつ壊す——契約が破れなければ失格）:")
        check(f"変異の数（{len(MUTANTS)}）が本体の docstring の「守ること」の行の数以上",
              len(MUTANTS) >= len(re.findall(r"^- ", src.split("## 守ること", 1)[1].split("## 守らないもの", 1)[0], re.M)))
        for i, (name, (old, new)) in enumerate(MUTANTS.items()):
            if src.count(old) != 1:
                check(f"変異 `{name}` の当て先が 1 箇所", False)
                continue
            try:
                broken = [n for n, ok in contract(src.replace(old, new, 1), root / f"m{i}") if not ok]
            except Exception as e:  # 壊した本体が落ちた——契約は破れている
                broken = [f"例外: {e!r}"]
            check(f"変異 `{name}` を契約が捕まえる", bool(broken))
    if failures:
        print(f"\n{len(failures)} 件失敗: {failures}")
        return 1
    print("\nすべて通った")
    return 0


if __name__ == "__main__":
    sys.exit(main())
