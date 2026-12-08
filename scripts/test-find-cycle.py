#!/usr/bin/env python3
"""`find-cycle.py` の回帰テスト。

    python3 scripts/test-find-cycle.py

**本体はプラグインの中にある**（`plugins/dev-loop/skills/dev-loop/scripts/`）。
`scripts/` ではない——**`dev-loop` はどのリポジトリでも使えるスキル**で、
**`scripts/find-cycle.py` は他のリポジトリには存在しない。**
**スキルが自分の base ディレクトリから呼べる場所に置く。**

**このテストは実環境を触らない。** 毎回テンポラリに偽のリポジトリを作り、そこだけを
対象にする（`assert_not_real_repo` がそれを担保する）。本体は cwd からリポジトリを
解決するので、**歯止めが無いと、テストがこのリポジトリ自身を探して通ってしまう**
——通っても「探索が効く」の証明にならない。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**壊したのに緑のままなら失格**とする。

**主張とテストを 1 対 1 にする。** 本体の docstring の「守る」の行数だけ変異を当てる。
行を足したら変異も足す（`test-collect-guard-rejections.py` と同じ形で、**テスト自身に
数えさせる**）。
"""
import importlib.util
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPT = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "find-cycle.py"

failures: list[str] = []


def load(script: Path = SCRIPT):
    spec = importlib.util.spec_from_file_location(f"fc_{id(script)}", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def assert_not_real_repo(root: Path) -> None:
    resolved = root.resolve()
    assert resolved != REAL_REPO, "テストが実リポジトリを対象にしている"
    assert not str(resolved).startswith(str(REAL_REPO) + os.sep), "対象が実リポジトリの内側にある"
    assert resolved.is_relative_to(Path(tempfile.gettempdir()).resolve()), "対象がテンポラリの外"


def check(name: str, cond: bool) -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name}")
        failures.append(name)


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)


def build_repo(root: Path, number="42") -> None:
    """偽のリポジトリ。**計画ファイルは番号をディレクトリ名の側に置く**
    ——`-name`（basename のみ）では当たらない配置で、#96 が実際に踏んだ形。"""
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "t")
    (root / "README.md").write_text("x\n", encoding="utf-8")
    plans = root / "docs" / "plans" / f"issue-{number}"
    plans.mkdir(parents=True)
    (plans / "plan.md").write_text("# 計画\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", f"feat: 何かする (#{number})")


def observe(mod, root: Path, number="42", script: Path = SCRIPT) -> dict:
    """出力・終了コード・**経路ごとの結果**をまとめて観測する。

    **出力の文字列だけで判定しない。** 経路 1 と経路 4 は**同じパス文字列を出す**ので、
    「`issue-42/plan.md` が出力に在るか」では**どちらが当てたか判別できない**
    （最初そう書いて、変異が 1 つ生き残った）。**経路 1 の戻り値を直接見る。**

    **`cwd` からの root 解決は、`report()` を呼ぶ限り 1 度も走らない**——
    あれは `main()` の中だけにある。**だからスクリプトを素で起動して別に観測する。**
    """
    import contextlib, io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mod.report(number, root)
    out = buf.getvalue()
    plans, _ = mod.find_plans(root, number)
    wt = mod.find_worktrees(root)
    wt_hits = (tuple(sorted(mod.worktree_hits(mod.worktree_entries(wt.text), number)))
               if wt.ok else None)
    proc = subprocess.run(["python3", str(script), number], cwd=root,
                          capture_output=True, text=True)
    return {
        "rc": rc,
        "経路 1 の当たり": tuple(plans),
        "経路 2 の当たり": wt_hits,
        "経路の見出し": sum(out.count(f"[{i}]") for i in range(1, 6)),
        "失敗の申告": "探せなかった" in out,
        "cwd から起動した rc": proc.returncode,
    }


MUTATIONS = {
    # 守る 1: 5 本を必ず全部走らせる
    "1 本当たったら打ち切る": (
        "    plans, missing_dirs = find_plans(root, number)",
        "    plans, missing_dirs = find_plans(root, number)\n    if plans:\n        return 1"),
    # 守る 2: 部分一致の広さを隠さない（basename だけで照合すると取り逃す）
    "basename だけで照合する": (
        "            if path.is_file() and number in str(path.relative_to(root)):",
        "            if path.is_file() and number in path.name:"),
    # 守る 3: リポジトリの root を自分で解決する
    "root を cwd で代用する": (
        '    out = run(["git", "rev-parse", "--show-toplevel"], cwd=start)',
        '    out = Result(False, "")\n    _ = start'),
    # 守る 4: 空と失敗を区別する
    "失敗を空として扱う": (
        '    if proc.returncode != 0:\n        return Result(False, proc.stdout, proc.stderr.strip() or f"終了コード {proc.returncode}")',
        '    if proc.returncode != 0:\n        return Result(True, "")'),
    # 守る 5: 経路 2 の当たりに HEAD の SHA を使わない（#1886）
    "SHA も照合する": (
        "    fields = (branch_of(entry), worktree_name(entry, main))",
        '    fields = (branch_of(entry), worktree_name(entry, main), entry.get("HEAD", ""))'),
    # 守る 6: 経路 2 の当たりにメインの作業ツリーより上のディレクトリを使わない（#1886）
    "絶対パスで照合する": (
        '    path = Path(os.path.realpath(entry.get("worktree", "")))\n    if path == main:',
        '    path = Path(os.path.realpath(entry.get("worktree", "")))\n    return str(path)\n    if path == main:'),
}

MUTATION_PROBE = {
    # cwd 解決の変異は `--root` を渡さない経路でしか効かない
    "root を cwd で代用する": "main",
    # 失敗の申告は、git を壊した木でしか効かない
    "失敗を空として扱う": "brokengit",
    # SHA の偶然は、SHA に番号の並びが出た木でしか効かない
    "SHA も照合する": "shahit",
    # 親ディレクトリの偶然は、番号を含む親の下の木でしか効かない
    "絶対パスで照合する": "anchit",
}


def worktree_add(repo: Path, path: Path, *args) -> None:
    subprocess.run(["git", "worktree", "add", "-q", *args, str(path)], cwd=repo,
                   capture_output=True, text=True, check=True)


def build_sha_probe(root: Path) -> str:
    """短い SHA（先頭 7 文字。`git worktree list` がいつも出す長さ）に 3 桁の数字の並びが出るまで
    コミットし、その並びを番号として返す。

    **SHA は時刻で変わるので、偶然に頼らず、偶然を作ってから当てる**（#1886 の再現）。
    **先頭 7 文字に限るのは、直す前の本体が人向けの行（短い SHA）を照合していたから**——
    40 文字のどこかで取ると、直す前の本体でも当たらず、再現にならない（陽性対照で確かめた）。
    ほかの経路（計画ファイル `issue-7`・`#7` のコミット・ブランチ）には当たらない並びを選ぶ。
    """
    build_repo(root, number="7")
    for i in range(500):
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                              capture_output=True, text=True).stdout.strip()
        m = re.search(r"\d{3}", head[:7])
        if m:
            return m.group(0)
        git(root, "commit", "-q", "--allow-empty", "-m", f"c{i}")
    raise AssertionError("SHA に 3 桁の数字の並びが出なかった")


def rand_text(rng, alphabet, n, avoid):
    while True:
        t = "".join(rng.choice(alphabet) for _ in range(n))
        if not avoid or avoid not in t:
            return t


def test_accidental_hit_I1(mod) -> None:
    """性質 I1: ブランチと worktree の名前に番号を含まない項目は、HEAD の SHA と親ディレクトリに
    番号を含めても当たらず、ブランチか名前に番号を入れた同じ項目は当たる。標準ライブラリの `random`。"""
    seed = random.randrange(2**32)
    rng = random.Random(seed)
    print(f"  （seed {seed}）")
    hexd = "0123456789abcdef"
    alnum = "abcdefghijklmnopqrstuvwxyz0123456789-"
    bad = []
    for _ in range(500):
        number = str(rng.randrange(1, 10 ** rng.randint(1, 6)))
        anc = rand_text(rng, alnum, rng.randint(0, 6), "") + number + rand_text(rng, alnum, rng.randint(0, 6), "")
        main = f"/zz-fc-{anc}/{rand_text(rng, alnum, rng.randint(1, 8), number)}"

        def head():
            h = rand_text(rng, hexd, 40 - len(number), "")
            k = rng.randint(0, len(h))
            return h[:k] + number + h[k:]

        def name():
            return rand_text(rng, alnum, rng.randint(1, 10), number)

        def mk(path, branch=None, detached=False):
            e = {"worktree": path, "HEAD": head()}
            if detached:
                e["detached"] = ""
            else:
                e["branch"] = f"refs/heads/{branch}"
            return e

        inside = f"{main}/.claude/worktrees/{name()}"
        sibling = f"{main}-{name()}"
        entries = [mk(main, name()), mk(inside, name()), mk(sibling, name()),
                   mk(f"{main}/.claude/worktrees/{name()}", detached=True)]
        if any(number in e["worktree"].replace(f"/zz-fc-{anc}", "") for e in entries[1:]):
            continue
        if mod.worktree_hits(entries, number):
            bad.append(("偶然の当たり", number, main))
        # 陽性: ブランチに入れる・中の名前に入れる・兄弟の名前に入れる
        pos = [
            [dict(entries[0], branch=f"refs/heads/x{number}y")] + entries[1:],
            [entries[0], dict(entries[1], worktree=f"{inside}{number}")] + entries[2:],
            entries[:2] + [dict(entries[2], worktree=f"{sibling}{number}")] + entries[3:],
        ]
        for variant in pos:
            if len(mod.worktree_hits(variant, number)) != 1:
                bad.append(("当たるはずが当たらない", number, main))
    check("偶然の文字列（SHA・親ディレクトリ）では当たらず、名前とブランチでは当たる（I1）", not bad)
    for b in bad[:3]:
        print(f"       反例: {b}")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        repo = tmpdir / "repo"
        assert_not_real_repo(repo)
        build_repo(repo)

        mod = load()
        correct = observe(mod, repo)

        print("正しい入力での探索")
        check("番号がディレクトリ名の側にある計画ファイルに当たる",
              correct["経路 1 の当たり"] == ("docs/plans/issue-42/plan.md",))
        check("cwd からリポジトリの root を解決して起動できる",
              correct["cwd から起動した rc"] == 1)
        check("5 本の経路をすべて出す", correct["経路の見出し"] == 5)
        check("当たったので rc=1", correct["rc"] == 1)
        check("失敗の申告は出ていない", not correct["失敗の申告"])

        print("\n当たらない周は新規と答える")
        empty = tmpdir / "empty"
        assert_not_real_repo(empty)
        build_repo(empty, number="7")
        got = observe(mod, empty, "999")
        check("1 件も当たらなければ rc=0", got["rc"] == 0)
        check("それでも 5 本すべてを出す", got["経路の見出し"] == 5)

        print("\n経路 2 は偶然の文字列で当たらない（#1886）")
        shahit = tmpdir / "shahit"
        assert_not_real_repo(shahit)
        sha_number = build_sha_probe(shahit)
        got = observe(mod, shahit, sha_number)
        check(f"HEAD の SHA に番号（{sha_number}）が含まれても経路 2 は当たらない",
              got["経路 2 の当たり"] == ())
        check("SHA にだけ番号がある周は rc=0", got["rc"] == 0)

        anc = tmpdir / "anc-42-x"
        anchit = anc / "repo"
        assert_not_real_repo(anchit)
        build_repo(anchit, number="7")
        worktree_add(anchit, anchit / ".claude" / "worktrees" / "wt-a", "-b", "wt-a")
        worktree_add(anchit, anc / "repo-side", "-b", "side")
        got = observe(mod, anchit, "42")
        check("親ディレクトリに番号があっても経路 2 は当たらない", got["経路 2 の当たり"] == ())
        check("親ディレクトリにだけ番号がある周は rc=0", got["rc"] == 0)

        print("\n経路 2 の正当な当たりは残る（陽性対照）")
        live = tmpdir / "live"
        assert_not_real_repo(live)
        build_repo(live, number="7")
        git(live, "branch", "issue/42-main")
        git(live, "checkout", "-q", "issue/42-main")
        worktree_add(live, live / ".claude" / "worktrees" / "issue-42", "-b", "rnd-a")
        worktree_add(live, live / ".claude" / "worktrees" / "rnd-b", "-b", "issue/42-fix")
        worktree_add(live, tmpdir / "live-issue-42", "-b", "rnd-c")
        worktree_add(live, live / ".claude" / "worktrees" / "rnd-d", "-b", "rnd-d")
        worktree_add(live, live / ".claude" / "worktrees" / "rnd-e", "--detach")
        # 注記の試料: lock した worktree と、ディレクトリを消した（prunable の）worktree
        worktree_add(live, live / ".claude" / "worktrees" / "rnd-f", "-b", "rnd-f")
        git(live, "worktree", "lock", str(live / ".claude" / "worktrees" / "rnd-f"))
        worktree_add(live, live / ".claude" / "worktrees" / "rnd-g", "-b", "rnd-g")
        import shutil
        shutil.rmtree(live / ".claude" / "worktrees" / "rnd-g")
        got = observe(mod, live, "42")
        hits = got["経路 2 の当たり"] or ()
        def hit(fragment):
            return any(fragment in h for h in hits)
        check("中の worktree の名前（.claude/worktrees/issue-42）に当たる", hit("/issue-42 "))
        check("ブランチ（issue/42-fix）に当たる", hit("[issue/42-fix]"))
        check("兄弟の worktree の名前（live-issue-42）に当たる", hit("live-issue-42 "))
        check("メインの作業ツリーで checkout した周のブランチに当たる", hit("[issue/42-main]"))
        check("当たりはちょうど 4 件（rnd-d と detached は当たらない）", len(hits) == 4)
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            mod.report("42", live)
        out = buf.getvalue()
        check("表示は全件のまま（当たらない worktree と detached も出す）",
              all(f in out for f in ("/rnd-d ", "[rnd-d]", "/rnd-e ", "(detached HEAD)")))
        check("lock した worktree の行に locked の注記を残す（git worktree list と同じ）",
              "[rnd-f] locked" in out)
        check("ディレクトリを消した worktree の行に prunable の注記を残す（git worktree list と同じ）",
              "[rnd-g] prunable" in out)
        check("当たった行にだけ ← が付く", out.count(" ←") == 4)

        print("\n性質のテスト")
        test_accidental_hit_I1(mod)

        print("\n探せなかった経路があれば「新規」と答えない")
        broken = tmpdir / "brokengit"
        broken.mkdir()
        (broken / "docs").mkdir()
        assert_not_real_repo(broken)
        got = observe(mod, broken, "42")
        check("git が使えない木では rc=2", got["rc"] == 2)
        check("探せなかったことを申告する", got["失敗の申告"])

        print("\n引数の検査")
        check("数字以外の Issue 番号は rc=2", mod.main(["abc"]) == 2)

        print("\n変異テスト（壊したのに緑なら失格）")
        source = SCRIPT.read_text(encoding="utf-8")
        probes = {"main": repo, "brokengit": broken, "shahit": shahit, "anchit": anchit}
        numbers = {"shahit": sha_number}
        for name, (needle, replacement) in MUTATIONS.items():
            if needle not in source:
                check(f"変異を当てる先がある: {name}", False)
                continue
            d = tmpdir / f"mut-{abs(hash(name))}"
            d.mkdir()
            broken_script = d / "find-cycle.py"
            broken_script.write_text(source.replace(needle, replacement, 1), encoding="utf-8")
            key = MUTATION_PROBE.get(name, "main")
            target = probes.get(key, repo)
            number = numbers.get(key, "42")
            base = correct if target is repo else observe(mod, target, number)
            try:
                # **素起動も変異したスクリプトで行う**——既定のままだと本体を起動して
                # しまい、`cwd` からの root 解決の変異が観測に現れない。
                mutated = observe(load(broken_script), target, number, script=broken_script)
            except Exception:
                check(f"変異を殺せる: {name}", True)
                continue
            check(f"変異を殺せる: {name}", mutated != base)

        print("\n「守る」の行数と変異の数が 1 対 1 か（手で数えない）")
        body = source.split("守る:")[1].split("守らない:")[0]
        promises = [l for l in body.splitlines() if l.startswith("- ")]
        check(f"本体の「守る」{len(promises)} 行に対して変異が {len(MUTATIONS)} 件",
              len(promises) == len(MUTATIONS))

        print("\n実環境を対象にしない歯止め")
        try:
            assert_not_real_repo(REAL_REPO)
        except AssertionError:
            check("実リポジトリを対象にすると落ちる", True)
        else:
            check("実リポジトリを対象にすると落ちる", False)

    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("周の探索のテスト: すべて合格")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
