#!/usr/bin/env python3
"""仕様のテストケースの番号を、消した後に別の中身で使い回していないかを、正本の履歴で確かめる（#2084。親 #1963 の 3）。

usage: python3 check-case-reuse.py <正本の根> [--since <基準コミット>]

**決まりの正は `references/spec-exit.md` の「テストケースの番号を使い回さない」である**（このプラグインの中にある）。
差分は番号で突き合わせる（同じ番号で中身が違えば変更、番号が無くなれば撤去）ので、消した番号を別の中身で使うと、
撤去と追加が「変更」に見える。**2 つの commit の比べ合いだけでは、同じ番号の置き換わりが「変更」と区別できない**ので、
履歴を順に見る——ある commit で全体から消えた番号が、後の commit（または作業ツリー）で**消す前と違う中身**で現れたら使い回しである。

- **見る範囲**: `<基準コミット>`（`--since`。含まない）から HEAD までの、正本のディレクトリ（`merge-versions.py` の `canon_dir`）を変えた commit
  （`git log --first-parent`）と、最後に作業ツリー。**基準コミットの時点の全体が出発点**（そこに既に在る番号は、消されるまで生きている）。
  `--since` を渡さなければ履歴の最初から（出発点は空）。PR の CI では `--since origin/main` のように渡し、**PR の先端の commit を checkout する**（merge ref の checkout では HEAD が merge commit で、`--first-parent` が PR の中の commit を歩かない）。
- **各時点の全体**は、その commit の正本のディレクトリを一時ディレクトリに取り出して `merge-versions.py` の `merge` で重ねたもの
  （後の版が同じファイルで置き換えた・`removed.csv` で消したケースも版の決まりのとおりに数える。`mock-review.py` の `merged_spec` と同じ）。
  **テストケースの数え方は `check-spec-exit.py` の `case_rows` と同じ**——読み込む、写さない。
- **使い回し**: 時点 A に在って次の時点 B に無い番号は「消した」（消す前の行を覚える）。後の時点で同じ番号が、**覚えた行と空白を畳んだ文字列で違う行**で
  現れたら 1。**同じ行で戻ってきたのは使い回しでない**（revert。覚えた行を忘れる）。現れた後はその番号を覚えていない（生きている）。
- **出力**: 使い回しごとに 1 行、番号・消した時点・使い回した時点・消す前と後の行。直し方は、使い回した側に新しい番号を振る。
- **終了コード**: 0 使い回しなし／1 使い回しあり／2 判定していない（git でない・`--since` が無い・正本のディレクトリが無い・最後の時点を重ねられない）。

## 守らないこと

- **同じ commit の中で、番号を消して別の中身を足した**のは「変更」と区別できず、見ない（その commit の前後で番号が在り続けるため）。
  **squash でマージした履歴は、1 つの PR の中の消して使い回しを 1 commit にまとめる**ので、PR の CI（`--since` に PR の基準）で見る。
- **`--first-parent` の線だけを歩く**——枝の中の commit は見ない（枝を main に取り込んだ merge commit の前後で比べる）。
- **途中の commit で版を重ねられなかったもの（決まりに反する正本）は飛ばす**——飛ばした commit の前後を直に比べるので、その commit で消した番号が見えず、使い回しを見逃しうる（出力に飛ばした数を出す）。最後の時点（作業ツリー）を重ねられなければ 2。
- **同じ番号を 2 つのファイルに置いてから片方を消す**ように番号が全体から消えない経路は見ない（番号の重複は条件 1 が最後の時点で言う）。
- **浅い clone（履歴が切れている）で `--since` が無いときは 2**——見えない履歴の使い回しを 0 と言わない。
- **番号の形に当たらない識別子と、テストケースの表の外の番号は見ない**（`check-spec-exit.py` の「読まないもの」と同じ）。
- **何も書かない**（正本・履歴・一時ディレクトリの外）。
"""
from __future__ import annotations

import importlib.util
import io
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC_PREFIX = "spec/"
EXIT_OK, EXIT_FAIL, EXIT_UNKNOWN = 0, 1, 2
WORKTREE = "作業ツリー"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mv = _load("merge_versions", "merge-versions.py")
se = _load("check_spec_exit", "check-spec-exit.py")


class Stop(Exception):
    """判定していない（終了コード 2）。"""


def git(top: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(top), *args], capture_output=True)


def git_text(top: Path, *args: str) -> str:
    proc = git(top, *args)
    if proc.returncode != 0:
        raise Stop(f"git {' '.join(args)} が失敗した: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace")


def normal(row: str) -> str:
    return " ".join(row.split())


def cases_of(whole: dict[str, bytes]) -> dict[str, str]:
    """{番号: 空白を畳んだ行の原文}。同じ番号が 2 度出たら最初の行（重複は条件 1 が言う）。"""
    cases: dict[str, str] = {}
    for rel in sorted(whole):
        parts = rel.split("/")
        if parts[0] + "/" != SPEC_PREFIX or not rel.endswith(".md") or any(p.startswith(".") for p in parts[1:]) or mv.is_formal(rel):
            continue
        try:
            text = whole[rel].decode("utf-8-sig")
        except UnicodeDecodeError:
            continue
        for _, number, row in se.case_rows(text):
            cases.setdefault(number, normal(row))
    return cases


def state_at(top: Path, tree: str) -> dict[str, str] | None:
    """`tree`（`<commit>:<正本のディレクトリのパス>`）の時点の全体のテストケース。正本のディレクトリが無ければ空。重ねられなければ None。"""
    if git(top, "cat-file", "-e", tree).returncode != 0:
        return {}  # その commit に正本のディレクトリが無い（git の別の失敗は下の archive で None＝飛ばす）
    proc = git(top, "archive", "--format=tar", tree)
    if proc.returncode != 0:
        return None
    work = Path(tempfile.mkdtemp(prefix="check-case-reuse-"))
    try:
        docs = work / "docs"
        docs.mkdir()
        try:
            with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as tar:
                try:
                    tar.extractall(docs, filter="data")
                except TypeError:  # filter を持たない古い Python（git archive の出力なので中身は信頼できる）
                    tar.extractall(docs)
        except tarfile.TarError:
            return None  # 外を指す symlink など。この commit は飛ばす
        try:
            problems, _, _, whole = mv.merge(docs)
        except mv.Unreadable:
            return None
        return None if problems else cases_of(whole)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def reuses(states: list[tuple[str, dict[str, str]]]) -> list[str]:
    """時点の並び [(名前, {番号: 行})] から、使い回しの行を出す。純粋な関数（テストが直に当てる）。"""
    problems = []
    removed: dict[str, tuple[str, str]] = {}  # 番号 → (消した時点, 消す前の行)
    for (_, before), (name, after) in zip(states, states[1:]):
        for number, row in after.items():
            if number in before or number not in removed:
                continue
            when, old = removed.pop(number)
            if row != old:
                problems.append(f"テストケースの番号 {number} を使い回している——{when} で消した行（{old}）と別の中身で、{name} に現れた（{row}）"
                                "。使い回した側に新しい番号を振る（references/spec-exit.md の「テストケースの番号を使い回さない」）")
        for number, row in before.items():
            if number not in after:
                removed[number] = (name, row)
    return problems


def check(root: Path, since: str | None) -> tuple[int, list[str]]:
    if not root.is_dir():
        raise Stop(f"{root}: 正本の根が無い")
    try:
        name = mv.canon_dir(root)
    except mv.CanonDirError as e:
        raise Stop(str(e)) from None
    docs = root / name
    if not docs.is_dir():
        raise Stop(f"{docs}: 正本の {name}/ が無い")
    top = Path(git_text(root, "rev-parse", "--show-toplevel").strip())
    if since is None and git_text(top, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise Stop("浅い clone で履歴が切れている（--since を渡すか、履歴を取り直す）")
    path = git_text(root, "rev-parse", "--show-prefix").strip() + name
    states: list[tuple[str, dict[str, str]]] = []
    skipped = 0
    if since is not None:
        sha = git_text(top, "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}").strip()
        first = state_at(top, f"{sha}:{path}")
        if first is None:
            raise Stop(f"基準コミット {since} の時点の版を重ねられない")
        states.append((f"{sha[:8]}（基準）", first))
        rng = [f"{sha}..HEAD"]
    else:
        states.append(("最初", {}))
        rng = ["HEAD"]
    for sha in git_text(top, "log", "--first-parent", "--reverse", "--format=%H", *rng, "--", path).split():
        found = state_at(top, f"{sha}:{path}")
        if found is None:
            skipped += 1
            continue
        states.append((sha[:8], found))
    try:
        problems, _, _, whole = mv.merge(docs)
    except mv.Unreadable as e:
        raise Stop(f"作業ツリーの版を重ねられない: {e}") from None
    if problems:
        raise Stop("作業ツリーの版を重ねられない:\n" + "\n".join(f"  {p}" for p in problems))
    states.append((WORKTREE, cases_of(whole)))
    found = reuses(states)
    note = f"見た時点 {len(states)} 件（重ねられずに飛ばした commit {skipped} 件）"
    if found:
        return EXIT_FAIL, found + [note, "テストケースの番号を使い回している"]
    return EXIT_OK, [note, "テストケースの番号の使い回しは無い"]


def main(argv: list[str]) -> int:
    args = list(argv)
    since = None
    if "--since" in args:
        at = args.index("--since")
        if at + 1 >= len(args):
            print("--since には基準コミットを 1 つ渡す", file=sys.stderr)
            return EXIT_UNKNOWN
        since = args[at + 1]
        del args[at:at + 2]
    if len(args) != 1 or args[0].startswith("--"):
        print(__doc__.splitlines()[2] if __doc__ else "usage: python3 check-case-reuse.py <正本の根> [--since <基準コミット>]", file=sys.stderr)
        return EXIT_UNKNOWN
    try:
        code, lines = check(Path(args[0]), since)
    except Stop as e:
        print(f"{e}。判定していない", file=sys.stderr)
        return EXIT_UNKNOWN
    for line in lines:
        print(line, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）。トレースバックの 1（違反）に化けさせない
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
