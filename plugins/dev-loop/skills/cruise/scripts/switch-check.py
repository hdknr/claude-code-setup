#!/usr/bin/env python3
r"""cruise のアカウントの切り替え（`launch-with-long-token.sh --switch`。#1982）の前に、同じ親の cruise と、残った背景の検査を名指す。

    python3 <このスキルの base ディレクトリ>/scripts/switch-check.py <親 Issue の番号>

**読むだけで、何も止めない・何も書かない。** 長期トークンの起動口の `--switch` が、キーチェーンを読む前に呼ぶ。手順の原本は公開ページ
https://hdknr.github.io/claude-code-setup/usage/switch-account/ を正とする。

## 見るもの

1. **同じ親の cruise がほかで動いているか**——`ps -A -o pid=,ppid=,command=` の行のうち、
   `/dev-loop:cruise <親>`（番号の後ろが数字でない）を含むものと、`outer-loop.py` の後ろの語に `<親>` があるもの（オプションを番号の前に置いた
   `outer-loop.py --max-launches 30 <親>` も）。**自分と祖先（この検査を呼んだ起動口）は数えない。**
   1 つでもあれば名指して 7——**止めない**（止めるかは利用者が名指しを見て決める。#1982 の仕様の穴 1）。
2. **進行中の行の worktree に残った背景の検査**——台帳（`../dev-loop/scripts/ledger.py path issue-<親>`）の `state` が `impl`・`gate`・`pr` の行の `worktree` について、
   `ps` の行にそのパスを含むもの（1 に当たったものと自分・祖先は除く）と、run-serial の枠の記録（共通ディレクトリの `dev-loop-serial/slot-<k>.lock`）のうち、
   記録の pid が生きていて場所（`cwd`）がその worktree の下のもの。子の周（`--name cruise-issue-<親>-<番号>` の `claude -p`）も `ps` の行で数える。
   **名指すだけで、終了コードに数えない**（0 のまま）——止めるかは利用者か、起こした cruise の親（`parallel.md` の「止まっている枠の持ち主」）が決める。
   台帳が無ければ見ない（新しい cruise）。台帳の場所を決められない・読めなければ、そう言って見ない（終了コードに数えない）。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 同じ親の cruise は見えない（残った背景の検査は名指したかもしれない） |
| 2 | 引数が違う |
| 4 | 判定できなかった——`ps` が使えない・0 でない |
| 7 | 同じ親の cruise がほかで動いている（`ps` に見える）——起こさない |

## 何を守り、何を守らないか

守る:

- **同じ親の cruise が `ps` に見えれば 7**——別の番号（`/dev-loop:cruise 19921` に対する `1992`）は数えない。外側のループはオプションを番号の前に置いても数える。
- **自分と祖先の行は数えない**——起動口そのものを「ほかの cruise」と読まない。
- **残った背景の検査は名指すだけで、終了コードに数えない。**
- **`ps` が使えなければ 4**——見えないことを「動いていない」と読まない。
- **何も止めず、何も書かない。**

守らない:

- **`ps` の行に親の番号が出ない cruise**——対話の `claude` を起こしてから `/dev-loop:cruise <親>` を打ったセッションは見えない（原本に「前のセッションを閉じてから打つ」と書く）。
- **ほかの利用者・ほかのリポジトリの同じ番号の cruise**——`ps` の行だけで見るので、同じ番号なら数える（7 で止まる側に倒れる）。
  `outer-loop.py` のオプションの値が親の番号と同じ語（`--max-launches 1992`）も数える（同じく止まる側）。
- **worktree のパスを含まない背景の検査**——相対パスで走り、run-serial を通らない検査は見えない。
- **名指した後の状態**——検査が終わる・新しく起きることは見ない。
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent.parent / "dev-loop" / "scripts" / "ledger.py"
ACTIVE = ("impl", "gate", "pr")
SLOT = re.compile(r"slot-([0-9]+)\.lock")

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_UNKNOWN = 4
EXIT_RUNNING = 7


def say(message):
    print(message, flush=True)


def processes():
    """(pid, ppid, コマンドの行) の一覧。`ps` が使えなければ RuntimeError。"""
    try:
        proc = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,command="], capture_output=True, text=True, check=False)
    except OSError as exc:
        raise RuntimeError(f"ps を起こせない（{exc}）") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"ps が {proc.returncode}: {proc.stderr.strip()}")
    rows = []
    for line in proc.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
            continue
        rows.append((int(parts[0]), int(parts[1]), parts[2] if len(parts) == 3 else ""))
    return rows


def lineage(rows, start):
    """start（自分）とその祖先の pid。"""
    parent = {pid: ppid for pid, ppid, _ in rows}
    seen = set()
    pid = start
    while pid and pid not in seen:
        seen.add(pid)
        pid = parent.get(pid)
    return seen


def same_parent(parent):
    p = re.escape(parent)
    # outer-loop.py は argparse なので、オプションを親の番号の前に置ける——後ろの語のどれかが番号なら数える（止まる側に倒れる）
    return re.compile(r"/dev-loop:cruise\s+" + p + r"(?![0-9])|outer-loop\.py(?:\s+\S+)*?\s+" + p + r"(?=\s|$)")


def ledger_worktrees(parent):
    """(進行中の行の [(番号, worktree)], 見なかった理由)。台帳が無ければ ([], "")。"""
    try:
        proc = subprocess.run([sys.executable, str(LEDGER), "path", f"issue-{parent}"], capture_output=True, text=True, check=False)
    except OSError as exc:
        return [], f"台帳の場所を決められない（{exc}）"
    if proc.returncode != 0:
        said = (proc.stderr or proc.stdout).strip().splitlines()
        return [], f"台帳の場所を決められない（{said[0] if said else proc.returncode}）"
    path = Path(proc.stdout.strip())
    if not path.exists():
        return [], ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = [(r.get("number"), r.get("worktree") or "") for r in data.get("issues", [])
                if isinstance(r, dict) and r.get("state") in ACTIVE]
    except (OSError, ValueError, AttributeError) as exc:
        return [], f"台帳を読めない（{path}: {exc}）"
    return [(n, w) for n, w in rows if w], ""


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def slot_holders():
    """run-serial の枠の記録（pid が生きているもの）。共通ディレクトリを決められなければ []。"""
    try:
        proc = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True, check=False)
    except OSError:
        return []
    if proc.returncode != 0 or not proc.stdout.strip():
        return []
    lockdir = Path(proc.stdout.strip()) / "dev-loop-serial"
    try:
        names = sorted(os.listdir(lockdir))
    except OSError:
        return []
    found = []
    for name in names:
        if not SLOT.fullmatch(name):
            continue
        try:
            info = json.loads((lockdir / name).read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError):
            continue
        pid = info.get("pid") if isinstance(info, dict) else None
        if type(pid) is int and pid > 0 and alive(pid):
            found.append(info)
    return found


def mentions(cmd, path):
    """コマンドの行がそのパスを含むか（パスの後ろが `/`・空白・引用符・行末——`issue-19` で `issue-198` に当たらない）。"""
    return re.search(re.escape(path) + r"(?=/|\s|$|['\"])", cmd) is not None


def under(path, root):
    try:
        return Path(path).resolve().is_relative_to(Path(root).resolve())
    except (OSError, ValueError, TypeError):
        return False


def main(argv):
    if len(argv) != 1 or not re.fullmatch(r"[1-9][0-9]*", argv[0]):
        print("使い方: switch-check.py <親 Issue の番号>", file=sys.stderr)
        return EXIT_USAGE
    parent = argv[0]
    try:
        rows = processes()
    except RuntimeError as exc:
        say(f"✗ 動いているプロセスを見られない——{exc}。判定できないので起こさない（4）")
        return EXIT_UNKNOWN
    mine = lineage(rows, os.getpid())
    pattern = same_parent(parent)
    running = [(pid, cmd) for pid, _ppid, cmd in rows if pid not in mine and pattern.search(cmd)]
    for pid, cmd in running:
        say(f"✗ 同じ親（#{parent}）の cruise がほかで動いている: pid {pid}・{cmd}")
    if running:
        say("  起こさない（7）。止めるかは利用者が決める——前のセッションを閉じるか、名指した pid を止めてから打ち直す（この起動口は止めない）")
        return EXIT_RUNNING
    say(f"✓ 同じ親（#{parent}）の cruise は ps に見えない（対話で /dev-loop:cruise を打ったセッションは見えない——閉じてから打つ）")

    worktrees, why = ledger_worktrees(parent)
    if why:
        say(f"- 残った背景の検査は見ていない——{why}")
    leftovers = []
    seen = set(mine)  # 同じ親の cruise があれば上で 7 に終わっている
    child = re.compile(r"--name\s+cruise-issue-" + re.escape(parent) + r"-[0-9]+")
    for pid, _ppid, cmd in rows:
        if pid in seen:
            continue
        hit = [n for n, w in worktrees if mentions(cmd, w)]
        if hit or child.search(cmd):
            seen.add(pid)
            where = f"#{hit[0]} の worktree" if hit else "子の周"
            leftovers.append(f"pid {pid}・{where}・{cmd}")
    if worktrees:
        for info in slot_holders():
            pid = info.get("pid")
            hit = [n for n, w in worktrees if under(info.get("cwd"), w)]
            if hit and pid not in seen:
                seen.add(pid)
                leftovers.append(f"pid {pid}・#{hit[0]} の worktree（run-serial の枠）・{info.get('command')}")
    for line in leftovers:
        say(f"- 残った背景の検査: {line}")
    if leftovers:
        say("  名指すだけで止めない（起こした cruise の親が扱う——止めるなら利用者が名指した pid を止める）")
    elif worktrees:
        say("✓ 進行中の行の worktree に残った背景の検査は見えない")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
