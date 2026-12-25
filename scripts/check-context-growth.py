#!/usr/bin/env python3
"""使うたびに全文が文脈に載る文（`SKILL.md`・`CLAUDE.md`・`agents/`・`prompts/`）が、理由なく増えた差分と、上限を超えたファイルを落とす（#2154・#2144）。

usage: python3 scripts/check-context-growth.py <base-ref>

CI（.github/workflows/plugins.yml）が PR で呼ぶ。ローカルでも実行できる: `python3 scripts/check-context-growth.py origin/main`

なぜ必要か: 「条件つきの節は `references/` に出す」という決まりは前からあったが、文だけでは増え続けた（#2154 の表）。

## 判定

base との分岐点と HEAD（コミット済みの中身）で、対象の字数の合計を**組ごと**に比べる。組は、プラグイン 1 つずつと、根の `CLAUDE.md`。
**合計が 1 字でも増えた組があれば 1**——増えたファイルと字数を名指しする。

- **ファイルごとに見ない**——`SKILL.md` から `prompts/` へ移す整理まで落とすため。
- **全部の合計で見ない**——読む場面の違う別のプラグインを減らしても、増えた側は軽くならないため。
- **`SKILL.md` の版の 2 行（`skill-version` の印と「このスキルの版」）は数えない**——版を上げるだけで `0.9.0` → `0.10.0` のように字数が動くため。

**増やすしかないとき**は、コミットメッセージの最後の段落（`Co-Authored-By:` と同じ段落）に理由を書く。通して、理由を出力に出す:

    Context-growth: 新しいスキルを足した

**`LIMITS` のファイルは、HEAD の字数（版の 2 行を含む。`wc -m` と同じ数）が上限を超えたら 1**——増えたかに依らず、`Context-growth` の理由があっても通さない。
上限は利用者が決めた値である（dev-loop の `SKILL.md` の 4 万字は #2144）。

## 終了コード

- 0: どの組も増えていない・増えたが理由がある。上限を超えたファイルも無い
- 1: 増えて、理由が無い。または上限を超えた
- 2: 判定できない（引数の誤り・base が読めない・分岐点が無い・git の失敗・対象が 1 つも無い・上限のファイルが HEAD で消えた）——通ったことにしない

## 守らないもの

| 守らないもの | なぜ |
| --- | --- |
| `references/` の字数 | 細部の移し先なので数えない。段ごとに読む量が増えても通る |
| `commands/`・JSON の `description`・hook の出力 | 対象の 4 種類の外 |
| 理由の中身 | 空でないことだけを見る。妥当かはレビューする人が見る |
| 理由を書いた後の、同じ PR での増加 | 理由は PR の全部に効く。どの増加への理由かは結び付けない |
| 実際のトークン | 字数だけを見る。やり取りの回数や判定役の数で増える分は `token-metrics.py` で測る |
| 上限の内の PR 2 本を続けてマージして、main で上限を超えること | CI が走った時点の main と合わせた結果だけを見て、その後に main が進んだ分は見ない。マージの直前に main を取り込んで CI を見る決まり（CLAUDE.md）に頼る。超えたら次の PR で赤になる |
| 必須の規範を削って減らすこと | 減ったことしか分からない |
"""

from __future__ import annotations

import re
import subprocess
import sys

TRAILER_KEY = "Context-growth"
LIMITS = {"plugins/dev-loop/skills/dev-loop/SKILL.md": 40_000}
ROOT_GROUP = "CLAUDE.md"
TARGETS = re.compile(r"plugins/([^/]+)/(?:skills/(?:.+/)?SKILL\.md|agents/.+\.md|skills/(?:.+/)?prompts/.+\.md)")
VERSION_LINE = re.compile(r"^(?:<!-- skill-version: .* -->|> \*\*このスキルの版: .*)\n?", re.MULTILINE)


class Undecided(Exception):
    """判定できない（終了コード 2）。"""


def git(*args: str) -> str:
    proc = subprocess.run(["git", *args], capture_output=True, check=False)
    if proc.returncode != 0:
        raise Undecided(f"git {args[0]} が失敗: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace")


def group_of(path: str) -> str | None:
    if path == "CLAUDE.md":
        return ROOT_GROUP
    found = TARGETS.fullmatch(path)
    return found.group(1) if found else None


def sizes(ref: str) -> dict[str, int]:
    """対象のパス → 字数（版の行を除く）。"""
    paths = [p for p in git("ls-tree", "-r", "-z", "--full-tree", "--name-only", ref).split("\0") if group_of(p)]
    return {path: len(VERSION_LINE.sub("", git("show", f"{ref}:{path}"))) for path in paths}


def reasons(base: str) -> list[str]:
    out = git("log", f"--format=%(trailers:key={TRAILER_KEY},valueonly,unfold)", f"{base}..HEAD")
    return [line.strip() for line in out.splitlines() if line.strip()]


def over_limit(before: dict[str, int], after: dict[str, int]) -> bool:
    """上限を超えたファイルを名指しして出力し、1 つでもあれば True。"""
    over = False
    for path, limit in LIMITS.items():
        if path in before and path not in after:
            raise Undecided(f"上限を決めたファイルが無くなった: {path}（移したなら LIMITS のパスも直す）")
        size = len(git("show", f"HEAD:{path}")) if path in after else 0
        if size > limit:
            print(f"::error::{path} が {size:,} 字で、上限の {limit:,} 字を超えた。その段でしか要らない本文を `references/` へ移す（理由を書いても通らない）")
            over = True
    return over


def judge(ref: str) -> int:
    git("rev-parse", "--verify", f"{ref}^{{commit}}")
    base = git("merge-base", ref, "HEAD").strip()
    before, after = sizes(base), sizes("HEAD")
    if not before and not after:
        raise Undecided("対象のファイルが 1 つも無い")
    return max(int(over_limit(before, after)), growth(base, before, after))


def growth(base: str, before: dict[str, int], after: dict[str, int]) -> int:
    grown = []
    for group in sorted({group_of(p) for p in (*before, *after)}):
        moved = {p: after.get(p, 0) - before.get(p, 0) for p in sorted({*before, *after}) if group_of(p) == group}
        total = sum(moved.values())
        if total:
            print(f"{group}: {total:+,} 字")
        if total > 0:
            grown.append(f"{group}: 毎回読み込む文が {total:,} 字増えた（"
                         + "・".join(f"{p} {n:+,}" for p, n in moved.items() if n) + "）")
    if not grown:
        print("毎回読み込む文の増加: なし")
        return 0

    why = reasons(base)
    for message in grown:
        print(f"::{'warning' if why else 'error'}::{message}")
    if why:
        print(f"{TRAILER_KEY} の理由がある: " + " / ".join(why))
        return 0
    print("\n同じ PR で減らす: 重複を削る・その段でしか要らない細部を `references/` へ移す（必須の規範は削らない）。\n"
          f"増やすしかなければ、コミットメッセージの最後の段落に `{TRAILER_KEY}: <理由>` を書く。")
    return 1


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    try:
        return judge(sys.argv[1])
    except Undecided as e:
        print(f"::error::判定できない: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
