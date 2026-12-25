#!/usr/bin/env python3
"""scripts/check-context-growth.py の回帰テスト（#2154・#2144）。

    python3 scripts/test-check-context-growth.py

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が赤になることを確かめる。壊す箇所が本体にちょうど 1 回現れることを先に確かめる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリの使い捨ての git リポジトリで、git の利用者の設定も読まない。
標準ライブラリのみ。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check-context-growth.py"
SKILL = "plugins/demo/skills/demo/SKILL.md"
PROMPT = "plugins/demo/skills/demo/prompts/verifier.md"
AGENT = "plugins/demo/agents/checker.md"
REFERENCE = "plugins/demo/skills/demo/references/detail.md"
OTHER = "plugins/other/skills/other/SKILL.md"
LIMITED = "plugins/dev-loop/skills/dev-loop/SKILL.md"
LIMIT = 40_000


def skill(body: str, version: str = "0.9.0") -> str:
    return f"# demo\n\n<!-- skill-version: {version} -->\n> **このスキルの版: {version}**\n\n{body}\n"


def sized(total: int) -> str:
    """版の 2 行を含めて、ちょうど total 字の `SKILL.md`。"""
    return skill("あ" * (total - len(skill(""))))


BASE = {SKILL: skill("あ" * 100), PROMPT: "い" * 50, AGENT: "う" * 50, REFERENCE: "え" * 50, OTHER: skill("お" * 100), "CLAUDE.md": "か" * 100}
WHY = "直した\n\nContext-growth: 新しい段を足した\nCo-Authored-By: a <a@example.com>"

# 名前 → (HEAD で変えるファイル（None は削除）, コミットメッセージ, 終了コード, 出力に要る文言, 出力に在ってはならない文言)
CASES: dict[str, tuple[dict[str, str | None], str, int, str, str]] = {
    "SKILL.md が増えた": ({SKILL: skill("あ" * 107)}, "x", 1, f"demo: 毎回読み込む文が 7 字増えた（{SKILL} +7）", "Context-growth の理由"),
    "agents が増えた": ({AGENT: "う" * 51}, "x", 1, f"{AGENT} +1", ""),
    "prompts が増えた": ({PROMPT: "い" * 51}, "x", 1, f"{PROMPT} +1", ""),
    "CLAUDE.md が増えた": ({"CLAUDE.md": "か" * 101}, "x", 1, "CLAUDE.md: 毎回読み込む文が 1 字増えた", ""),
    "新しい SKILL.md": ({"plugins/new/skills/new/SKILL.md": skill("き")}, "x", 1, "new: 毎回読み込む文が", ""),
    "減らした": ({SKILL: skill("あ" * 90)}, "x", 0, "demo: -10 字", "::error::"),
    "対象の外だけ": ({REFERENCE: "え" * 900, "README.md": "く" * 900}, "x", 0, "増加: なし", "::"),
    "references へ移した": ({SKILL: skill("あ" * 40), REFERENCE: "え" * 110}, "x", 0, "増加: なし", "::"),
    "prompts へ移した": ({SKILL: skill("あ" * 40), PROMPT: "い" * 110}, "x", 0, "増加: なし", "::"),
    "ほかのプラグインの削減では相殺しない": ({SKILL: skill("あ" * 110), OTHER: skill("お")}, "x", 1, "demo: 毎回読み込む文が 10 字増えた", "::error::other"),
    "版の行だけ伸びた": ({SKILL: skill("あ" * 100, "0.10.0")}, "x", 0, "増加: なし", "::"),
    "理由がある": ({SKILL: skill("あ" * 107)}, WHY, 0, "Context-growth の理由がある: 新しい段を足した", "::error::"),
    "理由が空": ({SKILL: skill("あ" * 107)}, "直した\n\nContext-growth:\nCo-Authored-By: a <a@example.com>", 1, "::error::", "理由がある"),
    "理由が最後の段落に無い": ({SKILL: skill("あ" * 107)}, "直した\n\nContext-growth: 引用\n\n本文の続き", 1, "::error::", "理由がある"),
    "上限ちょうど": ({LIMITED: sized(LIMIT)}, WHY, 0, "理由がある", "上限の"),
    "上限を 1 字超えた": ({LIMITED: sized(LIMIT + 1)}, WHY, 1, f"{LIMITED} が 40,001 字で、上限の 40,000 字を超えた", "::error::dev-loop"),
    "対象を消した": ({PROMPT: None}, "x", 0, "demo: -50 字", "::"),
}

MUTANTS = [
    ("増えても通す", "if total > 0:", "if False:", "SKILL.md が増えた"),
    ("CLAUDE.md を見ない", 'if path == "CLAUDE.md":', 'if path == "":', "CLAUDE.md が増えた"),
    ("agents を見ない", r"|agents/.+\.md|", "|", "agents が増えた"),
    ("prompts を見ない", r"|skills/(?:.+/)?prompts/.+\.md)", ")", "prompts が増えた"),
    ("組に分けない", "return found.group(1) if found else None", 'return "all" if found else None', "ほかのプラグインの削減では相殺しない"),
    ("版の行を数える", 'VERSION_LINE.sub("", git("show", f"{ref}:{path}"))', 'git("show", f"{ref}:{path}")', "版の行だけ伸びた"),
    ("理由を見ない", "    why = reasons(base)", "    why = []", "理由がある"),
    ("空の理由を数える", "for line in out.splitlines() if line.strip()]", "for line in out.splitlines()]", "理由が空"),
    ("先端どうしで比べる", 'git("merge-base", ref, "HEAD").strip()', 'git("rev-parse", ref).strip()', "main が先に減らした"),
    ("判定できないのに通す", '        print(f"::error::判定できない: {e}")\n        return 2', "        return 0", "base が無い"),
    ("上限を見ない", "return max(int(over_limit(before, after)), growth(base, before, after))", "return growth(base, before, after)", "上限を 1 字超えた"),
    ("増えたときだけ上限を見る", "if path in after else 0", "if after.get(path, 0) > before.get(path, 0) else 0", "減らしたが上限を超えたまま"),
    ("上限ちょうどを落とす", "if size > limit:", "if size >= limit:", "上限ちょうど"),
    ("版の行を引いて上限を見る", 'size = len(git("show", f"HEAD:{path}"))', "size = after[path]", "上限を 1 字超えた"),
    ("上限のファイルが消えても通す", "if path in before and path not in after:", "if False:", "上限のファイルが消えた"),
    ("対象が無いのに通す", "if not before and not after:", "if False:", "対象が 1 つも無い"),
]


def git(repo: Path, *args: str) -> None:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    for name in ("AUTHOR", "COMMITTER"):
        env.update({f"GIT_{name}_NAME": "t", f"GIT_{name}_EMAIL": "t@example.com"})
    subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)


def commit(repo: Path, files: dict[str, str | None], message: str) -> None:
    for rel, body in files.items():
        path = repo / rel
        if body is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)


def start(repo: Path, files: dict[str, str | None]) -> None:
    git(repo, "init", "-q", "-b", "main")
    commit(repo, files, "base")
    git(repo, "checkout", "-q", "-b", "work")


def run_case(name: str, script: Path) -> str | None:
    """試料 1 つ。期待どおりなら None、違えばその中身。"""
    with tempfile.TemporaryDirectory(prefix="context-growth-") as tmp:
        repo, base = Path(tmp), "main"
        if name == "main が先に減らした":
            # 分岐した後に main が減らしても、この枝が増やしたことにはならない
            start(repo, BASE)
            commit(repo, {"README.md": "x"}, "x")
            git(repo, "checkout", "-q", "main")
            commit(repo, {SKILL: skill("あ")}, "shrink")
            git(repo, "checkout", "-q", "work")
            code, needle, absent = 0, "増加: なし", "::"
        elif name == "減らしたが上限を超えたまま":
            start(repo, {**BASE, LIMITED: sized(LIMIT + 9)})
            commit(repo, {LIMITED: sized(LIMIT + 5)}, "x")
            code, needle, absent = 1, "上限の 40,000 字を超えた", "判定できない"
        elif name == "上限のファイルが消えた":
            start(repo, {**BASE, LIMITED: sized(LIMIT)})
            commit(repo, {LIMITED: None}, "x")
            code, needle, absent = 2, "上限を決めたファイルが無くなった", "増加: なし"
        elif name == "base が無い":
            start(repo, BASE)
            base, code, needle, absent = "no-such-ref", 2, "判定できない", "増加: なし"
        elif name == "対象が 1 つも無い":
            start(repo, {"README.md": "x"})
            code, needle, absent = 2, "対象のファイルが 1 つも無い", "増加: なし"
        else:
            files, message, code, needle, absent = CASES[name]
            start(repo, BASE)
            commit(repo, files, message)
        proc = subprocess.run([sys.executable, "-I", str(script), base], cwd=repo, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    if proc.returncode != code or needle not in out or (absent and absent in out):
        return f"exit={proc.returncode}（期待 {code}）\n{out}"
    return None


NAMES = [*CASES, "減らしたが上限を超えたまま", "上限のファイルが消えた", "main が先に減らした", "base が無い", "対象が 1 つも無い"]


def run_mutant(mutant: tuple[str, str, str, str]) -> str | None:
    label, old, new, case = mutant
    source = SCRIPT.read_text(encoding="utf-8")
    if source.count(old) != 1:
        return f"変異「{label}」の壊す箇所が本体に {source.count(old)} 回現れる"
    with tempfile.TemporaryDirectory(prefix="context-growth-mutant-") as tmp:
        broken = Path(tmp) / SCRIPT.name
        broken.write_text(source.replace(old, new), encoding="utf-8")
        return None if run_case(case, broken) else f"変異「{label}」で、試料「{case}」が赤にならない"


def main() -> int:
    with ThreadPoolExecutor(4) as pool:
        failures = [f"{n}: {p}" for n, p in zip(NAMES, pool.map(lambda n: run_case(n, SCRIPT), NAMES)) if p]
        failures += [p for p in pool.map(run_mutant, MUTANTS) if p]
    for failure in failures:
        print(f"NG {failure}")
    if failures:
        return 1
    print(f"check-context-growth.py のテスト: 試料 {len(NAMES)} 件・変異 {len(MUTANTS)} 件すべて合格")
    return 0


if __name__ == "__main__":
    sys.exit(main())
