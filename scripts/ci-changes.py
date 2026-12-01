#!/usr/bin/env python3
"""CI の差分から「重いジョブを飛ばしてよいか」を決める分類器（#1785）。

`.github/workflows/plugins.yml` の `changes` ジョブが走らせ、`GITHUB_OUTPUT` に `skip=true` か `skip=false` を書く。
`check`・`changes` 以外のジョブは `needs: changes` と `if: needs.changes.outputs.skip != 'true'` を持ち、`skip=true` なら SKIPPED になる
（この組だけを `scripts/test-check-all.py` の #931 の歯止めが無条件と数える——`gated_runs` の docstring）。
**条件は「`skip` が `true` でなければ走る」の向き**——出力が空でも（`outputs:` の写しを崩した・このスクリプトが書かなかった）全部走る側に倒れる。

## 分類の規則（ここが原本）

- **軽いパス**（重いジョブのテストが読まないもの）: `LIGHT` の一覧——葉のプラグイン（`plugins/orca/`・`plugins/cmux/`・`plugins/workspace-setup/`）・
  カタログ（`.claude-plugin/marketplace.json`）・`docs/`・葉のプラグインのテスト（`scripts/test-tab-match.py`。`check` ジョブで走る）。
  `/` で終わるものは配下すべて、そうでないものはそのパスだけ。
- **差分のファイルが全部軽いパスに当たるときだけ `skip=true`**。1 つでも外れれば `skip=false`——**表に無いパスは全部回す側に倒す**。
- **`pull_request` 以外のイベント（main への push など）は必ず `skip=false`**。
- **差分が取れない（git の失敗・base が解決できない）・差分が空なら `skip=false`**。
- **終了コードは引数の誤り（2）のほかは 0**——分類の失敗も `skip=false` に倒す。このスクリプトが例外で落ちて `changes` ジョブが FAILURE になると
  後ろのジョブは SKIPPED になるが、`changes` 自身が FAILURE として残る（`merge-pr.py` はそこで止まる）。

## 軽いパスに足すとき

足すパスを重いジョブのテストが読んでいないことを確かめてから足す——`audit`（下）で手元のトレースの記録を当て、
`scripts/test-ci-changes.py` の静的の歯止め（重いジョブのテストのソースに葉の名前が無いこと）を通す。

## 使い方

    python3 scripts/ci-changes.py --event <イベント名> --base <参照>                   # CI（changes ジョブ）
    python3 scripts/ci-changes.py --event pull_request --paths a b                     # 差分を渡して分類だけ
    python3 scripts/ci-changes.py audit [<check-all のキャッシュのディレクトリ>]         # 手元用。CI からは呼ばない

`audit` は `check-all.py` のキャッシュ（#1151。既定は `git rev-parse --git-common-dir` の下の `check-all-cache`）の記録を読み、
`plugins.yml` で `needs.changes.outputs.skip` の条件を持つジョブが走らせるスクリプトのうち、記録した入力が軽いパスに当たるものを名指して 1 を返す。
記録が 1 本も無ければ 3（判定できない）。記録の無いスクリプトは名前を出す（見ていない）。
**トレースの盲点（`os.stat`・hook の入らない子など）は `check-all.py` の docstring のとおり**。

## 守ること

- 軽いパスに当たらないファイルが 1 つでもあれば `skip=false`
- `pull_request` 以外のイベントは `skip=false`
- 差分が取れない・空なら `skip=false`
- 差分から捨てるのは空文字だけ（空白だけの名前のファイルは表に無いパス）
- `GITHUB_OUTPUT` があれば、どの場合も `skip=` の行を 1 行書く
- 差分のパスの前後の空白を外さない（` docs/x` は表に無いパス）
- 前方一致はパスの区切りで切る（`plugins/orca-x/` は `plugins/orca/` に当たらない。`docs` という名前のファイルは `docs/` に当たらない）
- `audit` は条件つきのジョブのスクリプトだけを見て、軽いパスを読んだものを名指して 1、記録が無ければ 3
- `audit` は今の形の記録（`<名前>/*.json`）だけを読み、前の形（`<名前>.json`。`check-all.py` が読まない）を数えない

## 守らないもの

- **重いジョブのテストが軽いパスを読まないことの証明ではない**——静的の歯止めは名前の字句、`audit` はトレースの記録のある範囲だけを見る
- `docs.yml`・`release.yml` は対象の外（このファイルが決めるのは `plugins.yml` のジョブだけ）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIGHT: tuple[str, ...] = (
    "plugins/orca/",
    "plugins/cmux/",
    "plugins/workspace-setup/",
    ".claude-plugin/marketplace.json",
    "docs/",
    "scripts/test-tab-match.py",
)
OUTPUT_NAME = "skip"
WORKFLOW = ROOT / ".github" / "workflows" / "plugins.yml"
GATE_MARK = f"needs.changes.outputs.{OUTPUT_NAME}"
NAME_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py)")


def is_light(path: str) -> bool:
    # **前後の空白を外さない**——` docs/x`（頭に空白のある最上位のディレクトリ）は表に無いパス（#1785 の 2 パス目）
    for p in LIGHT:
        if p.endswith("/"):
            if path.startswith(p):
                return True
        elif path == p:
            return True
    return False


def decide(event: str, paths: list[str] | None) -> tuple[bool, str]:
    """`(skip, 理由)` を返す——`skip` が真なのは、重いジョブを飛ばしてよいときだけ。"""
    if event != "pull_request":
        return False, f"イベントが pull_request でない（{event or '空'}）"
    if paths is None:
        return False, "差分が取れなかった"
    # **捨てるのは空文字だけ**——空白だけの名前（`' '`・`'\t'`）はファイルの名前として在りうるので、表に無いパスとして数える（#1791）
    paths = [p for p in paths if p != ""]
    if not paths:
        return False, "差分が空"
    heavy = [p for p in paths if not is_light(p)]
    if heavy:
        return False, f"軽いパスに当たらないファイルがある（{len(heavy)} 件。例: {heavy[0]}）"
    return True, f"差分の {len(paths)} 件が全部軽いパス"


def diff_paths(base: str) -> list[str] | None:
    try:
        proc = subprocess.run(
            ["git", "diff", "--name-only", "--no-renames", f"{base}...HEAD"],
            capture_output=True, text=True, check=False, cwd=ROOT,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.splitlines()


def write_output(skip: bool) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"{OUTPUT_NAME}={'true' if skip else 'false'}\n")


def gated_scripts(workflow: str) -> set[str]:
    """`plugins.yml` のうち `if:` に `needs.changes.outputs.skip` を持つジョブの、生きた `run:` に現れるスクリプトの名前。"""
    names: set[str] = set()
    job_lines: list[str] = []

    def flush() -> None:
        live = [l.split("#", 1)[0] for l in job_lines]
        if any(GATE_MARK in l and re.match(r"\s+if\s*:", l) for l in live):
            for l in live:
                if "run:" in l:
                    names.update(NAME_RE.findall(l))

    for line in workflow.split("\n"):
        if re.match(r"^  [A-Za-z0-9_-]+:\s*$", line) or re.match(r"^\S", line):
            flush()
            job_lines = []
        else:
            job_lines.append(line)
    flush()
    return names


def default_cache() -> Path | None:
    proc = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True, text=True, check=False, cwd=ROOT,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return Path(proc.stdout.strip()) / "check-all-cache"


def audit(cache: Path, scripts: set[str]) -> tuple[dict[str, set[str]], set[str]]:
    """`(スクリプト → 軽いパスに当たった入力, 記録のあったスクリプト)`。"""
    hits: dict[str, set[str]] = {}
    seen: set[str] = set()
    if not cache.is_dir():
        return hits, seen
    for entry in cache.iterdir():
        # **今の形（`<名前>/*.json`）だけを読む**——前の形（`<名前>.json`）は `check-all.py` が読まず、残っていても今の入力を表さない
        if not entry.is_dir() or entry.name not in scripts:
            continue
        name = entry.name
        for f in (q for q in entry.iterdir() if q.is_file() and q.suffix == ".json"):
            try:
                rec = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            deps = rec.get("deps") if isinstance(rec, dict) else None
            if not isinstance(deps, dict):
                continue
            seen.add(name)
            for k in ("files", "dirs", "coarse"):
                for d in deps.get(k) or []:
                    # 粗い単位（`plugins/orca` のようなディレクトリ）は `/` を付けて当てる
                    if isinstance(d, str) and (is_light(d) or is_light(d.rstrip("/") + "/")):
                        hits.setdefault(name, set()).add(d)
    return hits, seen


def run_audit(argv: list[str]) -> int:
    if len(argv) > 1:
        print("使い方: ci-changes.py audit [<キャッシュのディレクトリ>]", file=sys.stderr)
        return 2
    cache = Path(argv[0]) if argv else default_cache()
    if cache is None:
        print("キャッシュの置き場所を決められない（git のリポジトリでない）")
        return 3
    scripts = gated_scripts(WORKFLOW.read_text(encoding="utf-8"))
    hits, seen = audit(cache, scripts)
    print(f"条件つきのジョブのスクリプト: {len(scripts)} 本 / 記録のあったもの: {len(seen)} 本")
    missing = sorted(scripts - seen)
    if missing:
        print(f"記録の無いスクリプト（見ていない）: {', '.join(missing)}")
    if not seen:
        print("記録が 1 本も無い——判定できない（check-all.py を回してから）")
        return 3
    for name in sorted(hits):
        print(f"軽いパスを読んだ: {name}: {', '.join(sorted(hits[name]))}")
    if hits:
        print("**そのパスを軽いパスから外すか、そのテストを check ジョブへ移す。**")
        return 1
    print("軽いパスを読んだスクリプトは無い（記録のある範囲で）")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["audit"]:
        return run_audit(argv[1:])
    ap = argparse.ArgumentParser(description="CI の差分から重いジョブを飛ばしてよいかを決める（#1785）")
    ap.add_argument("--event", required=True)
    ap.add_argument("--base")
    ap.add_argument("--paths", nargs="*")
    args = ap.parse_args(argv)
    if args.paths is not None:
        paths: list[str] | None = args.paths
    elif args.event == "pull_request" and args.base:
        paths = diff_paths(args.base)
    else:
        paths = None
    skip, why = decide(args.event, paths)
    write_output(skip)
    print(f"{OUTPUT_NAME}={'true' if skip else 'false'}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
