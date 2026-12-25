#!/usr/bin/env python3
"""`prepare-worktree.sh` と `check-pr-preconditions.sh` の回帰テスト。

    python3 scripts/test-worktree-scripts.py

**本体は `scripts/` に無い。** `plugins/dev-loop/skills/dev-loop/scripts/` にある
——**`dev-loop` はどのリポジトリでも使うスキル**で、**対象リポジトリの `scripts/` に
在ることを当てにできない**（**段 1 でここを間違えて PR に出し、マージ後に気づいた**）。

**このテストは実環境を触らない。** 毎回テンポラリに偽のリポジトリを作り、そこだけを
対象にする（`assert_not_real_repo` がそれを担保する）。
**本体は `git rev-parse` で自分のいるリポジトリを解決する**ので、
**歯止めが無いと、テストがこのリポジトリに worktree を作ってしまう。**

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**壊したのに緑のままなら失格**とする。
**「守る」の行数と変異の数が、スクリプトごとに等しいか**は、**テスト自身が数える**
（2 本の合計では数えない——「守る」を別のスクリプトへ 1 行移しても合計は変わらない。#595）。
**どの「守る」をどの変異が壊すかの対応は見ない**——数を見るだけなので、「守る」の行を互いに入れ替えても、
変異を書き忘れて別の変異を 2 つ足しても、数が合えば緑である（#669 で、数の照合に留めると決めた）。

**#148 で 2 つ目の主題が入った**——**周の base をどこから取るか**である。
**`prepare-worktree.sh` の start-point**（変異で当てる）と、
**関門に渡す差分の取り方**（`main()` の末尾。**陽性対照つきの実証**で、
スクリプトの変異とは独立している）の 2 つを見る。

**散文では検証できなかった分岐を、ここで初めて検証している**——
`SKILL.md` 手順 4 の入場手順は **#96 / #110 / #113 で繰り返し穴が見つかった**のに、
**テストが 1 本も無かった**（#136）。
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SKILL_SCRIPTS = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts"
PREPARE = SKILL_SCRIPTS / "prepare-worktree.sh"
PRECOND = SKILL_SCRIPTS / "check-pr-preconditions.sh"

failures: list[str] = []

# **git の自動の保守（`maintenance.auto`・`gc.auto`）を、このテストと子の全部の git で止める**（#668）。
# `commit`・`fetch` のあとに切り離して走る保守が雛形の `.git` に `maintenance.lock` を出し入れするので、
# **直後に雛形を複製すると `shutil.copytree` が消えた lock を掴んで落ちる**——狭めた `red`（`--quote-mutant`）は
# 雛形を作った直後に複製するので、CI で「当てられなかった」になった（PR #692。`test-check-version-bump.py` の #253 と同じ形）。
# **環境変数で渡す**——雛形・bare・クローン・`prepare-worktree.sh` の中の git のどれにも効く。既にある `GIT_CONFIG_COUNT` には足す。
_n = int(os.environ.get("GIT_CONFIG_COUNT", "0") or 0)
for _k, _v in (("maintenance.auto", "false"), ("gc.auto", "0")):
    os.environ[f"GIT_CONFIG_KEY_{_n}"] = _k
    os.environ[f"GIT_CONFIG_VALUE_{_n}"] = _v
    _n += 1
os.environ["GIT_CONFIG_COUNT"] = str(_n)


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


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def _build_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    assert_not_real_repo(root)
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "t")
    (root / "README.md").write_text("x\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    return root


def run(script: Path, cwd: Path, *args, env=None):
    return subprocess.run(["bash", str(script), *args], cwd=cwd,
                          capture_output=True, text=True, env=env)


def fake_git_dir(base: Path, name: str = "fakebin", refuse: tuple = ("worktree", "branch")) -> Path:
    """**`rev-parse` は本物に通し、`worktree` と `branch` だけ失敗させる `git`。**

    **これが無いと、exit 6 の守り（既存の一覧を見られなかったときに作らない）に
    専用の観測が無い**——**壊しても全項目 ok のままになる**（3 巡目の Verifier が
    実験で示した。**スクリプト側に「間接的に当たっている」と書いていたのは誤りだった**）。
    """
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    real = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
    (d / "git").write_text(
        "#!/usr/bin/env bash\n"
        'case "$1" in\n'
        f"  {'|'.join(refuse)}) echo 'fake: refusing' >&2; exit 1 ;;\n"
        f'  *) exec {real} "$@" ;;\n'
        "esac\n", encoding="utf-8")
    (d / "git").chmod(0o755)
    return d


def _build_ahead_clones(base: Path) -> dict:
    """**origin が、手元より進んでいるクローン**を 2 つ作る（#148）。

    **2 つ要る理由は、変異を*見分ける*ためである。** 「start-point を渡さない」と
    「取り直さない」は、**取得していない側だけを見ると、どちらも同じ出力（古い側で切る）**
    になる。**取得済みの側を併せて見ると、前者は古いまま・後者は新しい側**に分かれる。
    **1 つの場面だけでは、2 つの変異が区別できない。**
    """
    bare = base / "origin.git"
    bare.mkdir(parents=True)
    assert_not_real_repo(bare)
    git(bare, "init", "-q", "--bare", "-b", "main")

    seed = base / "seed"
    seed.mkdir(parents=True)
    assert_not_real_repo(seed)
    git(seed, "init", "-q", "-b", "main")
    git(seed, "config", "user.email", "t@example.invalid")
    git(seed, "config", "user.name", "t")
    (seed / "README.md").write_text("A\n", encoding="utf-8")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "A")
    git(seed, "remote", "add", "origin", str(bare))
    git(seed, "push", "-q", "origin", "main")
    sha_a = git(seed, "rev-parse", "HEAD").stdout.strip()

    clones = {}
    # **「未取得(専用)」は、この場面だけに使う。** **他の観測で 1 度でも走らせると、
    # その実行が取り直してしまい、「まだ取れていない」という前提が壊れる**
    # ——**実際にそうなっており、変異が殺せなかった。**
    for label in ("未取得", "取得済み", "未取得(専用)"):
        work = base / f"work-{ {'未取得': 'stale', '取得済み': 'fresh'}.get(label, 'sibling') }"
        res = subprocess.run(["git", "clone", "-q", str(bare), str(work)],
                             capture_output=True, text=True)
        # **rc を見る。** 見ないと、clone の失敗が次の `git config` の
        # `FileNotFoundError` になり、**変異ループの `except Exception` が
        # 「変異を殺せた」に化けさせる**（`/code-review` の指摘 11）。
        assert res.returncode == 0, f"clone に失敗した: {res.stderr}"
        assert_not_real_repo(work)
        git(work, "config", "user.email", "t@example.invalid")
        git(work, "config", "user.name", "t")
        clones[label] = work

    # **他人の作業**が origin に入る（クローンより後）
    (seed / "OTHER.md").write_text("other\n", encoding="utf-8")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "B: 他人の作業")
    git(seed, "push", "-q", "origin", "main")
    sha_b = git(seed, "rev-parse", "HEAD").stdout.strip()

    # **クローンより後に origin へ生えたブランチ**（どちらのクローンにも参照が無い）。
    # **名指ししても、取り直さなければ解決できない**——指摘 1 の場面。
    git(seed, "checkout", "-q", "-b", "sibling")
    (seed / "SIB.md").write_text("sib\n", encoding="utf-8")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "sibling")
    git(seed, "push", "-q", "origin", "sibling")
    sha_sib = git(seed, "rev-parse", "HEAD").stdout.strip()
    git(seed, "checkout", "-q", "main")

    git(clones["取得済み"], "fetch", "-q", "origin")
    return {"clones": clones, "A": sha_a, "B": sha_b, "SIB": sha_sib,
            "bare": bare, "seed": seed}


def _build_more_zero_paths(base: Path) -> dict:
    """**作るとき（0）の標準出力の、残りの経路のクローン**を 2 つ作る（#668。1 パス目の `/code-review`）。

    - `failing`: origin の URL を実在しない場所へ向けたクローン——**取り直しが失敗する**経路
      （`start-point:` の行に「取り直せなかった」が出る）。
    - `noheadref`: `refs/remotes/origin/HEAD` を消したクローン——**既定ブランチを推測する**経路。
      **`remote.origin.followRemoteHEAD=never`** で、取り直しが `origin/HEAD` を作り直さないようにする（git 2.48 から既定で作り直す）。
      **名指しの base にローカルのブランチ（`main`）を渡す経路**（取り直しを打たない）もこのクローンで走らせる。
    """
    bare = base / "origin.git"
    bare.mkdir(parents=True)
    assert_not_real_repo(bare)
    git(bare, "init", "-q", "--bare", "-b", "main")
    seed = base / "seed"
    seed.mkdir(parents=True)
    git(seed, "init", "-q", "-b", "main")
    git(seed, "config", "user.email", "t@example.invalid")
    git(seed, "config", "user.name", "t")
    (seed / "README.md").write_text("A\n", encoding="utf-8")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "A")
    git(seed, "remote", "add", "origin", str(bare))
    git(seed, "push", "-q", "origin", "main")
    out = {}
    # **origin に master しか無いクローン**（推測が origin/master に落ちる）と、**main も master も無いクローン**
    # （origin はあるが何も解決できず HEAD から切る）を、別の bare から作る（#668 の 2 パス目の `/code-review` CR2-2）。
    for label, branch in (("masteronly", "master"), ("trunkonly", "trunk")):
        obare = base / f"{label}.git"
        obare.mkdir(parents=True)
        assert_not_real_repo(obare)
        git(obare, "init", "-q", "--bare", "-b", branch)
        git(seed, "push", "-q", str(obare), f"main:{branch}")
        work = base / label
        res = subprocess.run(["git", "clone", "-q", str(obare), str(work)],
                             capture_output=True, text=True)
        assert res.returncode == 0, f"clone に失敗した: {res.stderr}"
        assert_not_real_repo(work)
        git(work, "config", "user.email", "t@example.invalid")
        git(work, "config", "user.name", "t")
        git(work, "config", "remote.origin.followRemoteHEAD", "never")
        git(work, "remote", "set-head", "origin", "-d")
        assert git(work, "symbolic-ref", "-q", "refs/remotes/origin/HEAD").returncode != 0
        out[label] = work
    for label in ("failing", "noheadref"):
        work = base / label
        res = subprocess.run(["git", "clone", "-q", str(bare), str(work)],
                             capture_output=True, text=True)
        assert res.returncode == 0, f"clone に失敗した: {res.stderr}"
        assert_not_real_repo(work)
        git(work, "config", "user.email", "t@example.invalid")
        git(work, "config", "user.name", "t")
        out[label] = work
    git(out["failing"], "remote", "set-url", "origin", str(base / "no-such-origin.git"))
    git(out["noheadref"], "config", "remote.origin.followRemoteHEAD", "never")
    git(out["noheadref"], "remote", "set-head", "origin", "-d")
    assert git(out["noheadref"], "symbolic-ref", "-q", "refs/remotes/origin/HEAD").returncode != 0
    return out


def _build_dangling_origin_head(base: Path) -> Path:
    """**`refs/remotes/origin/HEAD` が実在しない参照を指しているクローン**を作る（#148）。

    上流で既定ブランチが改名され、こちらの `origin/HEAD` が古い名前を指したまま、
    という形。**`git symbolic-ref` はこれでも成功する**ので、
    **検証しないと `git worktree add` が `fatal` で死ぬ。**
    """
    bare = base / "origin.git"
    bare.mkdir(parents=True)
    assert_not_real_repo(bare)
    git(bare, "init", "-q", "--bare", "-b", "main")
    seed = base / "seed"
    seed.mkdir(parents=True)
    git(seed, "init", "-q", "-b", "main")
    git(seed, "config", "user.email", "t@example.invalid")
    git(seed, "config", "user.name", "t")
    (seed / "README.md").write_text("A\n", encoding="utf-8")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "A")
    git(seed, "remote", "add", "origin", str(bare))
    git(seed, "push", "-q", "origin", "main")

    work = base / "work"
    res = subprocess.run(["git", "clone", "-q", str(bare), str(work)],
                         capture_output=True, text=True)
    assert res.returncode == 0, f"clone に失敗した: {res.stderr}"
    assert_not_real_repo(work)
    git(work, "config", "user.email", "t@example.invalid")
    git(work, "config", "user.name", "t")
    # **実在しない名前を指させる**（上流の改名を模す）
    git(work, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
    return work


# **足場は 1 度だけ作り、使うたびに複製する**（#449）。**`observe()` は正しい版で 1 回、
# `MUTATIONS` の変異ごとに 1 回走る**（変異の数は `main()` の出力が言う）ので、
# 足場を毎回 `git init`・`commit`・`clone`・`push` で組み直すと、**それだけで子プロセスが 1 回に 50 本ほど増える**
# ——`check-all.py` の中の `check-mutation-claims.py` で、この 1 本が打ち切り（300 秒）に届いたことがある（3 回中 2 回。原因は特定していない）。
# **複製は使い捨てで、観測どうしは今までどおり足場を共有しない。**
_templates: dict[str, tuple[Path, object]] = {}
_template_root: tempfile.TemporaryDirectory | None = None


def _from_template(key: str, build, dest: Path):
    """`build` で作った雛形を `dest` に複製し、**複製の中のパスに付け替えた**戻り値を返す。"""
    global _template_root
    if _template_root is None:
        _template_root = tempfile.TemporaryDirectory()
    if key not in _templates:
        src = Path(_template_root.name) / key
        _templates[key] = (src, build(src))
    src, built = _templates[key]
    dest.parent.mkdir(parents=True, exist_ok=True)
    assert_not_real_repo(dest.parent)
    shutil.copytree(src, dest, symlinks=True, dirs_exist_ok=True)
    assert_not_real_repo(dest)
    # **remote は雛形の bare を絶対パスで指している。** **付け替えないと、複製から
    # push した先が雛形になり、次の複製に他の観測の書き込みが見える**
    # （`demonstrate_base_rule` は seed から push する）。
    for config in dest.rglob("config"):
        text = config.read_text(encoding="utf-8")
        if str(src) in text:
            config.write_text(text.replace(str(src), str(dest)), encoding="utf-8")
    left = [c for c in dest.rglob("config") if str(src) in c.read_text(encoding="utf-8")]
    assert not left, f"複製が雛形を指したまま: {left}"

    def moved(value):
        if isinstance(value, Path):
            return dest / value.relative_to(src)
        if isinstance(value, dict):
            return {k: moved(v) for k, v in value.items()}
        return value
    return moved(built)


def make_repo(root: Path) -> Path:
    return _from_template("repo", _build_repo, root)


def make_ahead_clones(base: Path) -> dict:
    return _from_template("ahead", _build_ahead_clones, base)


def make_more_zero_paths(base: Path) -> dict:
    return _from_template("more0", _build_more_zero_paths, base)


def make_dangling_origin_head(base: Path) -> Path:
    return _from_template("dangling", _build_dangling_origin_head, base)


def _spaced_cd_example_runs(prepare: Path, base: Path) -> bool:
    # **空白と日本語の両方を置く**——`printf %q` は bash 3.2 で非 ASCII を壊した（#502 の 2 パス目）。
    repo = make_repo(base / "sp ace" / "日本" / "repo")
    res = run(prepare, repo, "45", "spaced")
    return res.returncode == 0 and cruise_exception_follows(
        res.stdout, repo / ".claude" / "worktrees" / "issue-45")


def _quoted_cd_example_runs(prepare: Path, base: Path) -> bool:
    """`'`・`$`・`"`・バッククォート・`\\` を含むパスでも、例外の行の `cd` の例がそのまま通るか（#543・#576）。
    **空白だけの試料では引用の中身が試されない**——一重引用符で囲むだけで `'` を `'\\''` に
    置き換えない形も、二重引用符で囲む形も、空白と日本語の試料は通る（#502 の狭いパスで素通りした）。
    **`'` は前者を殺す。** **二重引用符の中で特別な 4 文字（`$`・`"`・バッククォート・`\\`）は、
    1 文字ずつ「それだけを逃がさない」変異を殺す**——どれかを試料から外すと、その文字を逃がさない変異が素通りする
    （`QUOTE_MUTATIONS` が当てて確かめる）。**`$` だけを置いていたときは、`$` だけを逃がす二重引用符の変異が
    素通りした**（#576）。**`\\` は 2 つ並べる**——二重引用符の中の `\\` は、後ろが特別な文字でなければそのまま残るので、
    1 つだけでは「`\\` を逃がさない」変異が素通りする。
    **各文字の主張の `red` は、その文字を逃がさない変異 1 件だけを当てる**（`--quote-mutant`。#668——`check_quote_mutations` を
    丸ごと回すと 1 回約 21 秒かかり、`check-mutation-claims.py` を重くしていた）。"""
    # mutation-claim: {"file": "scripts/test-worktree-scripts.py", "old": "\"it's\" / \"$HOME x\"", "new": "\"its\" / \"$HOME x\"", "red": "python3 scripts/test-worktree-scripts.py --quote-mutant '一重引用符で囲むだけで '\"'\"' を置き換えない'"}
    # mutation-claim: {"file": "scripts/test-worktree-scripts.py", "old": "\"it's\" / \"$HOME x\"", "new": "\"it's\" / \"HOME x\"", "red": "python3 scripts/test-worktree-scripts.py --quote-mutant '二重引用符で囲み $ を逃がさない'"}
    # mutation-claim: {"file": "scripts/test-worktree-scripts.py", "old": "'dq\"x'", "new": "'dqx'", "red": "python3 scripts/test-worktree-scripts.py --quote-mutant '二重引用符で囲み \" を逃がさない'"}
    # mutation-claim: {"file": "scripts/test-worktree-scripts.py", "old": "\"b`q\"", "new": "\"bq\"", "red": "python3 scripts/test-worktree-scripts.py --quote-mutant '二重引用符で囲み ` を逃がさない'"}
    # mutation-claim: {"file": "scripts/test-worktree-scripts.py", "old": "\"b\\\\\\\\s\"", "new": "\"bs\"", "red": "python3 scripts/test-worktree-scripts.py --quote-mutant '二重引用符で囲み \\ を逃がさない'"}
    repo = make_repo(base / "it's" / "$HOME x" / 'dq"x' / "b`q" / "b\\\\s" / "repo")
    res = run(prepare, repo, "46", "quoted")
    return res.returncode == 0 and cruise_exception_follows(
        res.stdout, repo / ".claude" / "worktrees" / "issue-46")


def cruise_exception_follows(stdout: str, wt: Path) -> bool:
    """「次にすること」の**直後の行**が、cruise の子は `EnterWorktree` を呼ばず、
    **作った worktree の絶対パス**を cwd にすると言っているか（#502）。"""
    lines = stdout.splitlines()
    idx = [i for i, l in enumerate(lines) if l.startswith("次にすること: EnterWorktree に path=")]
    if len(idx) != 1 or idx[0] + 1 >= len(lines):
        return False
    nxt = lines[idx[0] + 1]
    # **主語まで続けて当てる**——「cruise の子以外は EnterWorktree を呼ばない」のような
    # 反転でも、語が散らばって在るだけなら緑になる（#502 の `/code-review` 1 パス目）。
    return ("cruise から周を委ねられたサブエージェントは EnterWorktree を呼ばない" in nxt
            and f"{wt.resolve()} を cwd にして" in nxt
            and cd_example_runs(nxt, wt))


EXISTS_HEADERS = ("  worktree:", "  ブランチ:")


def exists_headers_have_lists(res) -> bool:
    """終了コード 3 の見出し（`  worktree:`・`  ブランチ:`）が**標準エラーに 2 つとも出て**、
    それぞれ**標準エラーの中で**直後の行に一覧を伴うか（#544。出力先は標準エラーである——守る 18）。
    **見出しが標準出力に 1 つでも出ていたら偽**——見出しと一覧をそろって標準出力へ移した形を落とす
    （#544 の `/code-review` 1 パス目と Verifier 1 パス目）。
    **一覧は標準エラーの中で見出しの直後に探す**——見出しを標準エラーに出し、一覧を標準出力に出す形は、
    標準エラーで見出しの直後に字下げした行が来ないので偽になる。**見るのは直後の行が字下げした空でない行かどうかだけ**
    ——別の字下げした行が来れば真になる（一覧の中身は `exists_lists_indented` が git の出力と突き合わせて見る）。
    **標準出力は見出しの有無だけを見て、並びは見ない**——見出しがあればその時点で偽なので、
    標準出力の中の並びを見る場面が無い（#559。以前は標準出力も並びを走査していたが、決して当たらなかった）。"""
    if any(line in EXISTS_HEADERS for line in res.stdout.splitlines()):
        return False
    seen = set()
    lines = res.stderr.splitlines()
    for i, line in enumerate(lines):
        if line not in EXISTS_HEADERS:
            continue
        seen.add(line)
        if i + 1 >= len(lines) or not (lines[i + 1].startswith("    ")
                                        and lines[i + 1].strip()):
            return False
    return seen == set(EXISTS_HEADERS)


def exists_lists_indented(res, repo: Path, number: str) -> tuple:
    """終了コード 3 の一覧が、**どの行にも同じ字下げ（4 文字）を付けて**標準エラーに出ているか（#558）。
    **期待値は git に同じ問いを投げて作る**——見出しの直後から、git が返した行数ぶんが
    `"    " + その行` と一致し、その次の行が一覧の続きでないこと。
    **1 行目だけを見ると、2 行目から字下げを落とした形が緑になる**（`exists_headers_have_lists` はそれを見ない）。
    返すのは (一致したか, 見出しごとの git の行数)。**行数が 2 未満の試料では 2 行目が無く、判別しない**
    ——`main()` が行数も見る（一致が複数ある試料であること）。"""
    # **当たり方は本体とは別に書く**（#1504）——worktree はディレクトリの名前、ブランチは `issue/<番号>` の境界。
    wt = [l[len("worktree "):] for l in git(repo, "worktree", "list", "--porcelain").stdout.splitlines()
          if l.startswith("worktree ")
          and re.fullmatch(rf"issue-{number}(-.*)?", Path(l[len("worktree "):]).name)]
    remotes = [r for r in git(repo, "remote").stdout.splitlines() if r]
    br = []
    for line in git(repo, "branch", "--all", "--format=%(refname) %(refname:short)").stdout.splitlines():
        ref, _, short = line.partition(" ")
        if ref.startswith("refs/heads/"):
            rests = [ref[len("refs/heads/"):]]
        elif ref.startswith("refs/remotes/"):
            tail = ref[len("refs/remotes/"):]
            known = [r for r in remotes if tail.startswith(r + "/")]
            if known:
                rests = [tail[len(max(known, key=len)) + 1:]]
            else:   # 設定に無いリモート——`/` の切れ目ごとの後ろのどれか
                parts = tail.split("/")
                rests = ["/".join(parts[i:]) for i in range(1, len(parts))]
        else:
            continue
        if any(re.fullmatch(rf"issue/{number}(-.*)?", r) for r in rests):
            br.append(short)
    lines = res.stderr.splitlines()
    ok = True
    for header, expected in (("  worktree:", wt), ("  ブランチ:", br)):
        if lines.count(header) != 1:
            ok = False
            continue
        i = lines.index(header) + 1
        got = lines[i:i + len(expected)]
        rest = lines[i + len(expected)] if i + len(expected) < len(lines) else ""
        if got != ["    " + l for l in expected] or rest.startswith("    "):
            ok = False
    return ok, (len(wt), len(br))


def cd_example_runs(line: str, wt: Path) -> bool:
    """例外の行の `cd …` を**そのままシェルに渡して**、作った worktree に入れるか。"""
    m = re.search(r"（(cd .*?) && …）", line)
    if not m:
        return False
    res = subprocess.run(["bash", "-c", f"{m.group(1)} && pwd -P"],
                         capture_output=True, text=True)
    return res.returncode == 0 and res.stdout.strip() == str(wt.resolve())


def stdout_0(res, main: Path) -> list[str] | None:
    """作るとき（0）の標準出力の**全体**を、試料の置き場所に依らない形にして返す（#560・#668）。0 以外なら `None`。
    **冒頭の 3 行だけでなく、全部の行を見る**——冒頭だけを見ていたときは、経路ごとに違う後ろの行
    （`start-point:` の取り直しの成否など）に、取り直しが成功した枝でだけ行を足す変異が素通りした
    （#560 の周の `/code-review` 2 パス目 CR2-2）。**origin の有無・名指しの base・壊れた `origin/HEAD` の
    どの経路でも取る**（`observe()`。origin の無い木だけでは、取り直しと解決の経路が見えない——同 1 パス目 CR1-5）。
    **置き換えるのは、置き場所で変わるものだけ**——メインの作業ツリーの絶対パスを `<MAIN>`、`起点:` の短い SHA と件名を
    `<SHA> <件名>`、`base:` の完全な SHA を `<SHA>`。**変異の観測は別の一時ディレクトリで走る**ので、置き換えないと
    どの変異も「出力が違う」で殺せてしまい、何も示さない。**`base:` は 40 桁のときだけ置き換える**——短縮形は残って食い違う。"""
    if res.returncode != 0:
        return None
    out = []
    for line in res.stdout.replace(str(main.resolve()), "<MAIN>").splitlines():
        line = re.sub(r"^(起点:\s+)[0-9a-f]+ .*$", r"\1<SHA> <件名>", line)
        line = re.sub(r"^(base:\s+)[0-9a-f]{40}$", r"\1<SHA>", line)
        out.append(line)
    return out


def expected_stdout_0(number: str, slug: str, start_point: str) -> list[str]:
    """作るとき（0）の標準出力の全体の期待値（`stdout_0` の形）。**経路で変わるのは `start-point:` の行だけ**である。
    冒頭の 3 行（メインの作業ツリー・作ろうとしているもの・空行）は、照合の前に出していたときと同じ（#560）。"""
    wt = f"<MAIN>/.claude/worktrees/issue-{number}"
    return [
        "メインの作業ツリー: <MAIN>",
        f"作ろうとしているもの: {wt}  [issue/{number}-{slug}]",
        "",
        "",
        "=== 肯定的な確認 ===",
        f"ブランチ: issue/{number}-{slug}",
        "起点:     <SHA> <件名>",
        f"start-point: {start_point}",
        "base:     <SHA>",
        "",
        f"次にすること: EnterWorktree に path={wt} を渡して入る。",
        "  **ただし cruise から周を委ねられたサブエージェントは EnterWorktree を呼ばない**——"
        f"{wt} を cwd にして（cd '{wt}' && …）作業する"
        "（dev-loop の SKILL.md 手順 4 と cruise の SKILL.md「4. 周を回す」が正）。",
        "計画ファイルの「周の在り処」に、上のブランチ名・パス・起点・**base** を書くこと。",
        "**base は関門にそのまま渡す SHA である**（SKILL.md 手順 4 が正）。",
    ]


# **作るとき（0）の標準出力を比べる経路**——(観測のキーの前置き, 経路の名前, 番号, 説明, `start-point:` の行の値)。
# **origin の有無・名指しの base・壊れた `origin/HEAD` のどれも入れる**（#560 の周の `/code-review` 1 パス目 CR1-5）。
# **取り直しが成功する経路（origin あり）を必ず入れる**——取り直しの成否で後ろの行が変わる（同 2 パス目 CR2-2）。
STDOUT_0_PATHS = (
    ("", "origin なし", "42", "sample", "HEAD  （解決できなかった）"),
    ("進んだ origin（未取得）: ", "origin あり・未取得", "55", "ahead",
     "origin/main  （refs/remotes/origin/HEAD / 取り直した）"),
    ("進んだ origin（取得済み）: ", "origin あり・取得済み", "55", "ahead",
     "origin/main  （refs/remotes/origin/HEAD / 取り直した）"),
    ("まだ取れていない参照: ", "名指しの base", "56", "sibling",
     "origin/sibling  （環境変数 DEV_LOOP_BASE_REF / 取り直した）"),
    ("壊れた origin/HEAD: ", "壊れた origin/HEAD", "66", "dangling",
     "HEAD  （origin/master を解決したが壊れていた（refs/remotes/origin/HEAD） / 取り直した）"),
    # **取り直しの失敗・推測・ローカルのブランチの名指し**（#668 の 1 パス目の `/code-review`——この 3 経路に行を足す変異が素通りした）。
    ("取り直しが失敗: ", "取り直しが失敗", "67", "failing",
     "origin/main  （refs/remotes/origin/HEAD / **取り直せなかった。古いかもしれない。**）"),
    ("既定ブランチを推測: ", "既定ブランチを推測", "68", "guessed",
     "origin/main  （推測（refs/remotes/origin/HEAD が無い） / 取り直した）"),
    ("ローカルのブランチを名指し: ", "ローカルのブランチを名指し", "69", "local",
     "main  （環境変数 DEV_LOOP_BASE_REF）"),
    # **origin/master への推測と、origin はあるが何も解決できない経路**（#668 の 2 パス目の `/code-review` CR2-2）。
    ("origin/master を推測: ", "origin/master を推測", "71", "master",
     "origin/master  （推測（refs/remotes/origin/HEAD が無い） / 取り直した）"),
    ("origin があっても解決できない: ", "origin があっても解決できない", "72", "trunk",
     "HEAD  （解決できなかった / 取り直した）"),
)


def boundary_observations(prepare: Path, base: Path) -> dict:
    """**番号の境界で当てるか**（#1504）。番号 83 で入場する試料を 3 つ作って走らせる。

    - **当たらないはずのものだけがある木**——`issue/831-foo`・`spec/83-x`・`spec/issue/83-x`（ローカル）、
      `origin/issue/831-bar`・`origin/spec/issue/83-y`（リモート追跡参照）、ディレクトリの名前が `issue-831` の worktree。
      **部分一致だった本体はここで 3 で止まった**（project-a #83・#84 の形）。作れて（rc=0）、`issue/83-…` を切ることを見る。
    - **当たるはずのものが 1 種類だけある木を 2 つ**——リモート追跡参照 `origin/issue/83-remote` だけの木と、
      ディレクトリの名前が `issue-83-extra` の worktree（detached。`issue/83` のブランチは無い）だけの木。
      **陽性対照**——境界を狭めすぎて「何にも当たらない」形を、ここで 3 にならないことで落とす。
      **ローカルのブランチと `issue-83` そのものの worktree が当たることは、`observe()` の「2 回目は断る」が見る。**
    **リモート追跡参照は `update-ref` で置く**——`origin` は無いので取り直しには出ない（ネットワークに出ない）。"""
    out = {}
    neg = make_repo(base / "boundary-neg")
    # **`origin` を設定に置く**——設定に無いリモート追跡参照は段数が分からないので広く当てる（本体の「何を守らないか」）。
    # 置かないと `origin/spec/issue/83-y` に当たるのが正しくなり、陰性の試料にならない。取り直しは失敗するだけで止めない。
    git(neg, "remote", "add", "origin", str(base / "no-such-origin"))
    for b in ("issue/831-foo", "spec/83-x", "spec/issue/83-x"):
        git(neg, "branch", b)
    for r in ("refs/remotes/origin/issue/831-bar", "refs/remotes/origin/spec/issue/83-y"):
        git(neg, "update-ref", r, "HEAD")
    git(neg, "worktree", "add", "-q", "--detach", str(neg / ".claude" / "worktrees" / "issue-831"))
    res = run(prepare, neg, "83", "boundary")
    wt = neg / ".claude" / "worktrees" / "issue-83"
    out["境界: 別の番号・別の枝だけなら作れる rc"] = res.returncode
    out["境界: 別の番号・別の枝だけなら issue/83 を切る"] = (
        git(wt, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() if wt.is_dir() else "")

    remote = make_repo(base / "boundary-remote")
    git(remote, "remote", "add", "origin", str(base / "no-such-origin"))   # 設定にあるリモートの経路（いちばん長く当たる名前を外す）
    git(remote, "update-ref", "refs/remotes/origin/issue/83-remote", "HEAD")
    res = run(prepare, remote, "83", "boundary")
    out["境界: 同じ番号のリモート追跡参照だけでも断る rc"] = res.returncode
    out["境界: リモート追跡参照を一覧に出す"] = "    origin/issue/83-remote" in res.stderr.splitlines()

    wtonly = make_repo(base / "boundary-wt")
    extra = wtonly / ".claude" / "worktrees" / "issue-83-extra"
    git(wtonly, "worktree", "add", "-q", "--detach", str(extra))
    res = run(prepare, wtonly, "83", "boundary")
    out["境界: 同じ番号で始まる worktree だけでも断る rc"] = res.returncode
    out["境界: worktree を一覧に出す"] = f"    {extra.resolve()}" in res.stderr.splitlines()

    # **名前に `/` を含むリモート**（#1504 の `/code-review` 1 パス目）——1 段だけ外すと `fork/issue/83-x` になって当たらなかった。
    # **リモートは設定に足すだけで、取りに行かない**（`origin` は無いので本体は取り直さない）。
    slashed = make_repo(base / "boundary-slashed")
    git(slashed, "remote", "add", "my/fork", str(base / "no-such-remote"))
    git(slashed, "update-ref", "refs/remotes/my/fork/issue/83-x", "HEAD")
    res = run(prepare, slashed, "83", "boundary")
    out["境界: 名前に / を含むリモートの同じ番号でも断る rc"] = res.returncode
    out["境界: 名前に / を含むリモートの参照を一覧に出す"] = "    my/fork/issue/83-x" in res.stderr.splitlines()

    # **設定に無いリモート追跡参照**（リモートを消した後に残った参照）——段数が分からないので、`/` の切れ目ごとに当てる（#1504 の Verifier 2 パス目）。
    gone = make_repo(base / "boundary-gone")
    git(gone, "update-ref", "refs/remotes/gone/fork/issue/83-x", "HEAD")
    res = run(prepare, gone, "83", "boundary")
    out["境界: 設定に無いリモートの同じ番号でも断る rc"] = res.returncode

    # **リモートの名前を見られなければ 6**（#1504 の `/code-review` 2 パス目）——空と読むと `/` を含むリモートを当て損ねる。
    noremote = make_repo(base / "boundary-noremote")
    res = run(prepare, noremote, "83", "boundary",
              env=dict(os.environ, PATH=f"{fake_git_dir(base, 'fakebin-remote', ('remote',))}:{os.environ['PATH']}"))
    out["境界: リモートの名前を見られなければ断る rc"] = res.returncode
    return out


def observe(prepare: Path, precond: Path, base: Path) -> dict:
    """両スクリプトの分岐をまとめて観測する。**1 回の観測で 1 つの偽リポジトリを使い切る。**"""
    repo = make_repo(base / "repo")
    first = run(prepare, repo, "42", "sample")
    # **一致が複数ある試料にする**（#558）。worktree もブランチも 2 つずつ当たる——
    # **1 つずつしか当たらないと、2 行目から字下げを落とした形が素通りする。**
    git(repo, "branch", "issue/42-extra")
    git(repo, "worktree", "add", "-q", "--detach",
        str(repo / ".claude" / "worktrees" / "issue-42-extra"))
    again = run(prepare, repo, "42", "sample")
    again_lists = exists_lists_indented(again, repo, "42")
    bad_num = run(prepare, repo, "abc", "x")
    wt = repo / ".claude" / "worktrees" / "issue-42"
    out = {
        "新規で作れる": first.returncode,
        # **出力も観測する。** 終了コードとファイルシステムだけ見ていると、
        # **「確認の材料を出す」という約束の変異が殺せない**（最初そうなっていた）。
        "確認の材料が出ている": ("ブランチ: issue/42-sample" in first.stdout
                                and "起点:" in first.stdout),
        # **案内の直後の行に、cruise の子の例外が出るか**（#502）。
        # **「出力のどこかに在る」では見ない**——離れた行に置くと、案内だけを読んだ子が呼ぶ。
        "cruise の子の例外が案内の直後にある": cruise_exception_follows(first.stdout, wt),
        # **作るとき（0）の標準出力は変えない**（#560）——出す行も順番も、照合の前に出していたときと同じ。
        # **全体を取る**（#668。冒頭の 3 行だけでは、後ろの行に足す変異が素通りした）。
        "0 の標準出力（全体）": stdout_0(first, repo),
        "2 回目は断る": again.returncode,
        # **3 で断るとき、標準出力には何も出さない**（#560）。**「作ろうとしているもの」が残ると、
        # 標準出力だけを読む側には断ったことが分からない**（#544 の `/code-review` 2 パス目 CR2-1）。
        "3 の標準出力が空": again.stdout == "",
        # **3 の見出しの下に一覧があるか、標準エラーの中で見る**（#544。見出しが標準出力にあれば偽）。
        # **標準出力だけを読む側には、見出しだけ出て下が空に見えていた。**
        "3 の見出しの下に一覧がある（標準エラー）": exists_headers_have_lists(again),
        # **一覧のどの行も同じ字下げか**（#558）。行数も残す——`main()` が「一致が複数」の試料であることを見る。
        "3 の一覧のどの行も同じ字下げ": again_lists[0],
        "3 の一覧の行数（worktree, ブランチ）": again_lists[1],
        # **空白を含むパスでも、例外の行の `cd` が貼ればそのまま通るか**（#502 の `/code-review` 1 パス目）。
        # **ふつうの一時ディレクトリには空白が無い**ので、それだけでは素のまま出す変異が殺せない。
        "空白を含むパスでも cd の例が通る": _spaced_cd_example_runs(prepare, base),
        "数字以外は断る": bad_num.returncode,
        # **番号の境界で当てる**（#1504）。
        **boundary_observations(prepare, base),
        "作られた場所": wt.is_dir(),
        "切られたブランチ": git(wt, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        if wt.is_dir() else "",
    }
    if wt.is_dir():
        out["前提条件: 一致"] = run(precond, wt, "issue/42-sample").returncode
        out["前提条件: 不一致"] = run(precond, wt, "issue/999-other").returncode
    out["前提条件: メイン"] = run(precond, repo).returncode
    # **別の worktree の中から走らせる。** 相対パスだと**そこに入れ子で生える**ので、
    # **メインの作業ツリーから走らせる観測だけでは、その変異を殺せない。**
    if wt.is_dir():
        run(prepare, wt, "43", "nested")
        out["入れ子で生えていない"] = not (wt / ".claude" / "worktrees" / "issue-43").exists()
        out["別 worktree からでも規約の場所"] = (
            repo / ".claude" / "worktrees" / "issue-43").is_dir()
    # **サブディレクトリから走らせる。** `--git-dir` は絶対、`--git-common-dir` は
    # **相対で返ることがあり、その相対は cwd を起点にする。**
    # **トップレベルからの観測だけでは、この 2 つの実バグが両方とも素通りした**
    # ——前提条件が**メインの作業ツリーで rc=0** を返し、入場が**リポジトリの外**に
    # worktree を作ろうとしていた（`/code-review` が指摘。#136）。
    deep = repo / "sub" / "deep"
    deep.mkdir(parents=True, exist_ok=True)
    out["前提条件: メインのサブディレクトリ"] = run(precond, deep).returncode
    sub_res = run(prepare, deep, "77", "nested-sub")
    out["サブから作った場所がリポジトリの中"] = (
        repo / ".claude" / "worktrees" / "issue-77").is_dir()
    out["サブから作ってもリポジトリの外に作らない"] = not (
        repo.parent / ".claude").exists()
    out["サブから作った rc"] = sub_res.returncode

    # **git が使えない木では「判定できなかった」と答える**（「メインにいる」ではない）。
    nogit = base / "nogit"
    nogit.mkdir(parents=True, exist_ok=True)
    out["前提条件: git 無し"] = run(precond, nogit).returncode
    res5 = run(prepare, nogit, "88", "nogit")
    # **入場の側も、見られなかったときに rc=5 で断ることを見る。**
    # **この rc の観測が無いと「見られなくても作る」変異が殺せない**——その変異は root の守りを外すだけで、
    # 背後の守り（既存の一覧）が 6 で断るので、下の「作らない」の観測は本体そのままと同じ真のまま残る。
    # **以前ここは「作らない」の観測が要ると書いており、偽だった**（#668。消しても rc が 5 → 6 で殺せる）——
    # テストを丸ごと回す `red` では、消した観測を `main()` が読む `KeyError` で赤になり、主張と無関係に確認されていた。
    # **この主張は機械で当ててある**（#151）。**`red` は `observe()` だけを回す**（`--mutant`。`main()` の表明を読まない）。
    # mutation-claim: {"file": "scripts/test-worktree-scripts.py", "old": "    out[\"入場: git 無し\"] = res5.returncode\n", "new": "", "red": "python3 scripts/test-worktree-scripts.py --mutant '見られなくても作る'"}
    out["入場: git 無し"] = res5.returncode
    # **5 で断るときも、標準出力は空**（#668 の 2 パス目の `/code-review` CR2-1）。
    out["5 の標準出力が空"] = res5.stdout == ""
    # **作らないことも直接見る**——いまの変異は上の rc で殺せるが、作ったかどうかは rc とは別の約束である。
    out["入場: git 無しでも作らない"] = not (nogit / ".claude").exists()

    # **`rev-parse` は通るが、既存の一覧だけ取れない木。** exit 6 の守りを直接当てる。
    fake = fake_git_dir(base)
    env = dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}")
    listless = make_repo(base / "listless")
    res6 = run(prepare, listless, "99", "listless", env=env)
    out["入場: 既存を見られない rc"] = res6.returncode
    # **6 で断るときも、標準出力は空**（#668 の 2 パス目の `/code-review` CR2-1）。
    out["6 の標準出力が空"] = res6.stdout == ""
    out["入場: 既存を見られなければ作らない"] = not (
        listless / ".claude" / "worktrees" / "issue-99").exists()

    # ---- #148: start-point / 取り直し / 黙らないこと / base の出力 ----
    # **`origin` を持たない木**（`make_repo`）での振る舞いは `first` に出ている。
    out["origin が無いことを黙らない"] = "HEAD から切る" in (first.stderr + first.stdout)
    out["base を完全な SHA で出す"] = bool(
        re.search(r"^base:\s+[0-9a-f]{40}\s*$", first.stdout, re.M))
    out["start-point を出力する"] = "start-point:" in first.stdout

    # **origin が手元より進んでいるクローン。** 切った先が A か B かを見る。
    ahead = make_ahead_clones(base / "ahead")
    for label in ("未取得", "取得済み"):
        work = ahead["clones"][label]
        res = run(prepare, work, "55", "ahead")
        wt3 = work / ".claude" / "worktrees" / "issue-55"
        out[f"進んだ origin（{label}）: rc"] = res.returncode
        out[f"進んだ origin（{label}）: 0 の標準出力（全体）"] = stdout_0(res, work)
        if wt3.is_dir():
            head = git(wt3, "rev-parse", "HEAD").stdout.strip()
            out[f"進んだ origin（{label}）: 切った先"] = (
                "B（新しい）" if head == ahead["B"]
                else "A（古い）" if head == ahead["A"] else "?")
            # **他人の作業が作業ツリーに入っているか**——B から切っていれば在る。
            out[f"進んだ origin（{label}）: 他人の作業が在る"] = (wt3 / "OTHER.md").exists()
        else:
            out[f"進んだ origin（{label}）: 切った先"] = "-"
            out[f"進んだ origin（{label}）: 他人の作業が在る"] = None

    # **upstream が付いていないこと**（指摘 1）。付くと `git pull` が既定ブランチを
    # この周にマージしうる。**`ahead` の worktree から読む**（追加のクローンは要らない）。
    wt55 = ahead["clones"]["取得済み"] / ".claude" / "worktrees" / "issue-55"
    out["upstream が付いていない"] = (
        git(wt55, "rev-parse", "--abbrev-ref", "HEAD@{upstream}").returncode != 0
        if wt55.is_dir() else None)

    # **まだ取れていない参照を名指ししても、取り直して解決する**（2 パス目の指摘 1）。
    stale = ahead["clones"]["未取得(専用)"]
    sib = run(prepare, stale, "56", "sibling",
              env=dict(os.environ, DEV_LOOP_BASE_REF="origin/sibling"))
    wt56 = stale / ".claude" / "worktrees" / "issue-56"
    out["まだ取れていない参照: rc"] = sib.returncode
    out["まだ取れていない参照: 0 の標準出力（全体）"] = stdout_0(sib, stale)
    out["まだ取れていない参照: 切った先"] = (
        "sibling" if wt56.is_dir()
        and git(wt56, "rev-parse", "HEAD").stdout.strip() == ahead["SIB"]
        else "別のところ" if wt56.is_dir() else "-")

    # **名指しの base が解決しないなら断る**（2 パス目の指摘 2）。
    bad = run(prepare, repo, "44", "badbase",
              env=dict(os.environ, DEV_LOOP_BASE_REF="refs/nope/nope"))
    out["名指しが解決しない: rc"] = bad.returncode
    # **7 で断るときも、標準出力には何も出さない**（#668。3 だけを直したときは「作ろうとしているもの」が残っていた）。
    out["7 の標準出力が空"] = bad.stdout == ""
    out["名指しが解決しなければ作らない"] = not (
        repo / ".claude" / "worktrees" / "issue-44").is_dir()

    # **壊れた `origin/HEAD` でも死なない**（指摘 2）。
    dang = make_dangling_origin_head(base / "dangling")
    dres = run(prepare, dang, "66", "dangling")
    out["壊れた origin/HEAD: rc"] = dres.returncode
    out["壊れた origin/HEAD: 0 の標準出力（全体）"] = stdout_0(dres, dang)
    out["壊れた origin/HEAD: 作れた"] = (
        dang / ".claude" / "worktrees" / "issue-66").is_dir()
    out["壊れた origin/HEAD: 黙らない"] = "壊れている" in (dres.stderr + dres.stdout)

    # **取り直しの失敗・推測・ローカルのブランチの名指し**の 0 の標準出力（#668）。
    more = make_more_zero_paths(base / "more0")
    out["取り直しが失敗: 0 の標準出力（全体）"] = stdout_0(
        run(prepare, more["failing"], "67", "failing"), more["failing"])
    out["ローカルのブランチを名指し: 0 の標準出力（全体）"] = stdout_0(
        run(prepare, more["noheadref"], "69", "local", env=dict(os.environ, DEV_LOOP_BASE_REF="main")),
        more["noheadref"])
    out["既定ブランチを推測: 0 の標準出力（全体）"] = stdout_0(
        run(prepare, more["noheadref"], "68", "guessed"), more["noheadref"])
    out["origin/master を推測: 0 の標準出力（全体）"] = stdout_0(
        run(prepare, more["masteronly"], "71", "master"), more["masteronly"])
    out["origin があっても解決できない: 0 の標準出力（全体）"] = stdout_0(
        run(prepare, more["trunkonly"], "72", "trunk"), more["trunkonly"])
    # **取り直したあとで 7 で断るときも、標準出力は空**（#668 の 2 パス目の `/code-review` CR2-3——origin の無い木の 7 だけでは、
    # 取り直しの経路の後ろで標準出力へ書く変更が見えない）。
    bad_fetched = run(prepare, more["noheadref"], "70", "badbase",
                      env=dict(os.environ, DEV_LOOP_BASE_REF="refs/nope/nope"))
    out["7（取り直しの後）: rc"] = bad_fetched.returncode
    out["7（取り直しの後）: 標準出力が空"] = bad_fetched.stdout == ""

    # detached を作って見分けられるか
    if wt.is_dir():
        sha = git(wt, "rev-parse", "HEAD").stdout.strip()
        git(wt, "checkout", "-q", "--detach", sha)
        out["前提条件: detached"] = run(precond, wt, "issue/42-sample").returncode
    return out


QUOTE_LINE = re.compile(r"^PATH_Q=.*$", re.M)


def find_quote_line(source: str) -> str | None:
    """**守る 17 の当て先**——`PATH_Q=` で始まる行を、**行の中身ではなく行頭で**探す（#577）。
    **1 本だけあればその行を返し、無いか 2 本以上なら `None`。**
    **中身の完全一致で探すと、`PATH_Q` を正しく書き換えただけで当て先が見つからず**、
    `check_quote_mutations` の陽性対照も変異も走らなくなる（#543 の `/code-review` 1 パス目 CR1-4。
    検査は「当てる先が 1 箇所ある」で赤になるので黙って緑にはならないが、直すまで引用の検査が 1 つも走らない）。"""
    found = QUOTE_LINE.findall(source)
    return found[0] if len(found) == 1 else None


# **守る 17 の当て先。** 下の `QUOTE_MUTATIONS`（#543）も同じ行に当てる。
# **見つからなければ、本体に無い文字列を置く**——`main()` の「変異を当てる先が 1 箇所ある」が赤になる。
QUOTE_NEEDLE = (find_quote_line(PREPARE.read_text(encoding="utf-8"))
                or "<prepare-worktree.sh に PATH_Q= で始まる行が 1 本だけではない>")

MUTATIONS = {
    # **「守る」の行数と変異の数は、`main()` がスクリプトごとに数えて比べる**——各項目の第 1 要素で振り分ける
    # （2 本の合計では数えない。#595）。**見出しは並びの目印で、数えるときには使わない。**
    # --- prepare-worktree.sh の「守る」 ---
    # 守る 1: 先に見る（再開の周を新規として踏み潰さない）
    "先に見ずに作る": (PREPARE,
        'if [ -n "$EXISTING_WT" ] || [ -n "$EXISTING_BR" ]; then',
        'if false; then'),
    # 守る（prepare）: 番号の境界で当てる（#1504）——ブランチの境界を外し、番号の部分一致に戻す
    "ブランチの番号の境界を外す": (PREPARE,
        '    "issue/${NUMBER}"|"issue/${NUMBER}-"*) return 0 ;;',
        '    *"${NUMBER}"*) return 0 ;;'),
    # 守る 2: 絶対パスで作る
    "相対パスで作る": (PREPARE,
        'PATH_ABS="${MAIN}/.claude/worktrees/issue-${NUMBER}"',
        'PATH_ABS=".claude/worktrees/issue-${NUMBER}"'),
    # 守る 3: 規約どおりの名前で切る
    "命名規約を外す": (PREPARE,
        'BRANCH="issue/${NUMBER}-${SLUG}"',
        'BRANCH="worktree-${SLUG}"'),
    # 守る 4: 肯定的な確認の材料を出す
    "確認の材料を出さない": (PREPARE,
        'echo "ブランチ: ${ACTUAL_BRANCH}"',
        'true'),
    # 守る 16（prepare）: 入場の案内に、cruise の子の例外を並べる（#502）
    "cruise の子の例外を出さない": (PREPARE,
        'echo "  **ただし cruise から周を委ねられたサブエージェントは EnterWorktree を呼ばない**——${PATH_ABS} を cwd にして（cd ${PATH_Q} && …）作業する（dev-loop の SKILL.md 手順 4 と cruise の SKILL.md「4. 周を回す」が正）。"',
        'true'),
    # 守る 17（prepare）: cd の例をシェルに貼れる形で出す（#502 の `/code-review` 1 パス目）
    "cd の例を素のパスで出す": (PREPARE, QUOTE_NEEDLE, 'PATH_Q="$PATH_ABS"'),
    # 守る 18（prepare）: 3 の見出しと一覧を同じ出力先に出す（#544）
    "3 の見出しを標準出力に出す": (PREPARE,
        'echo "  worktree:" >&2 && printf',
        'echo "  worktree:" && printf'),
    # 守る 19（prepare）: 3 の一覧のどの行にも同じ字下げを付ける（#558）
    "3 の一覧の 2 行目から字下げを落とす": (PREPARE,
        "indent_list() { sed 's/^/    /'; }",
        "indent_list() { sed '1s/^/    /'; }"),
    # 守る 20（prepare）: 3 で断るとき、標準出力には何も出さない（#560）
    # **3 で断る経路にだけ標準出力の行を足す**——0 の出力は変えない。**照合の前に足す形では 0 の冒頭も変わり、
    # 観測「0 の標準出力」だけで死ぬので、「3 の標準出力が空」が要ることを示さない**（#560 の `/code-review` 1 パス目 CR1-1）。
    "3 で断るときに作ろうとしているものを出す": (PREPARE,
        '  echo "再開の周かもしれない。find-cycle.py で探し、references/resume.md に従うこと。" >&2\n  exit 3\n',
        '  echo "再開の周かもしれない。find-cycle.py で探し、references/resume.md に従うこと。" >&2\n'
        '  echo "作ろうとしているもの: ${PATH_ABS}  [${BRANCH}]"\n  exit 3\n'),
    # 守る 21（prepare）: 名指しの base が解決しない（7）で断るときも、標準出力には何も出さない（#668）
    # **7 で断る経路にだけ標準出力の行を足す**——0 の出力は変えない（守る 20 の変異と同じ形）。
    "7 で断るときに作ろうとしているものを出す": (PREPARE,
        '    exit 7\n',
        '    echo "作ろうとしているもの: ${PATH_ABS}  [${BRANCH}]"\n    exit 7\n'),
    # 守る 6（prepare）: 判定できなかったことを「当たらなかった」と答えない
    # **root の守りを壊すと、背後の守りが終了コード 6 で受け止める**ので観測が変わる。
    "見られなくても作る": (PREPARE,
        '  exit 5\nfi\nMAIN=',
        '  COMMON="$(pwd)/.git"\nfi\nMAIN='),
    # 守る 6b（prepare）: 既存の一覧を見られなかったときに「当たらなかった」と答えない
    # **偽の `git` で直接当てる**（3 巡目まで、この守りには専用の観測が無かった）。
    "既存を見られなくても作る": (PREPARE,
        '  exit 6\nfi',
        '  WT_ALL=""; BR_ALL=""\nfi'),
    # 守る 8（prepare）: start-point を渡して切る（#148）
    # **省略すると HEAD に落ちる**ので、古い既定ブランチの上で周が進む。
    "start-point を渡さない": (PREPARE,
        'set -- "$BASE_REF"',
        'set --'),
    # 守る 9（prepare）: 切る前に取り直す（#148）
    # **「未取得」の場面だけでは上の変異と見分けられない**ので、
    # **「取得済み」の場面を併せて観測している**（`make_ahead_clones`）。
    "切る前に取り直さない": (PREPARE,
        'if [ "$NEED_FETCH" = 1 ] && git remote get-url origin >/dev/null 2>&1; then',
        'if false; then'),
    # 守る 12（prepare）: upstream を付けない（#148 / `/code-review` 指摘 1）
    "upstream を付ける": (PREPARE,
        'git worktree add --no-track "$PATH_ABS" -b "$BRANCH" "$@" >&2',
        'git worktree add "$PATH_ABS" -b "$BRANCH" "$@" >&2'),
    # 守る 14（prepare）: 名指しの base が解決しないなら断る（2 パス目の指摘 2）
    "名指しの base が解決しなくても HEAD で作る": (PREPARE,
        '  if [ -n "${DEV_LOOP_BASE_REF:-}" ]; then',
        '  if false; then'),
    # 守る 15（prepare）: まだ取れていない参照でも、取り直してから解決する（指摘 1）
    "まだ取れていない参照で取り直しを飛ばす": (PREPARE,
        '    NEED_FETCH=1   # 解決できない——取り直せば生えるかもしれない',
        '    NEED_FETCH=0   # 解決できない——取り直せば生えるかもしれない'),
    # 守る 13（prepare）: 壊れた start-point で死なない（#148 / `/code-review` 指摘 2）
    "壊れた start-point をそのまま渡す": (PREPARE,
        'if [ -n "$BASE_REF" ] && ! git rev-parse --verify -q "${BASE_REF}^{commit}" >/dev/null 2>&1; then',
        'if false; then'),
    # 守る 10（prepare）: origin が無ければ HEAD から切ったことを言う（#148）
    "HEAD に落ちたことを黙る": (PREPARE,
        '  echo "**既定ブランチのリモート追跡参照を解決できなかった。HEAD から切る。**" >&2',
        '  true'),
    # 守る 11（prepare）: 関門に渡す base を完全な SHA で出す（#148）
    "base を短縮形で出す": (PREPARE,
        'BASE_SHA="$(git -C "$PATH_ABS" rev-parse HEAD)"',
        'BASE_SHA="$(git -C "$PATH_ABS" rev-parse --short HEAD)"'),
    # 守る 7（prepare）: 相対パスを cwd 起点で解決する（= 絶対で取る）
    "相対のまま root 起点で解決する": (PREPARE,
        'MAIN="$(cd "$(dirname "$COMMON")" && pwd -P)"',
        'MAIN="$(cd "$(git rev-parse --show-toplevel)/$(dirname "$(git rev-parse --git-common-dir)")" && pwd -P)"'),
    # --- check-pr-preconditions.sh の「守る」 ---
    # 守る 1: worktree にいるか
    "worktree 判定をしない": (PRECOND,
        'if [ "$GIT_DIR" = "$COMMON_DIR" ]; then',
        'if false; then'),
    # 守る 2: 正しい worktree にいるか
    "ブランチを突き合わせない": (PRECOND,
        'if [ -n "$EXPECTED" ] && [ "$BRANCH" != "$EXPECTED" ]; then',
        'if false; then'),
    # 守る 3: detached を見分ける
    "detached を見分けない": (PRECOND,
        'if ! git symbolic-ref -q HEAD >/dev/null; then',
        'if false; then'),
    # 守る 4: 終了コードで区別する
    "終了コードを一律にする": (PRECOND,
        '  exit 3\nfi',
        '  exit 1\nfi'),
    # 守る 5: 判定できなかったことを「メインにいる」と答えない
    "判定できなくても答える": (PRECOND,
        '  exit 4\nfi',
        '  GIT_DIR=""; COMMON_DIR=""\nfi'),
}

# **守る 20 の後半（作るとき（0）の標準出力は変えない）を、取り直しが成功した経路でだけ壊す変異**（#668。#560 の周の
# `/code-review` 2 パス目 CR2-2——0 の標準出力の冒頭 3 行だけを見ていたときに素通りした形）。
# **`MUTATIONS` に入れない**——守る 20 には既に変異があり、「守る」の行数と変異の数の照合に数えない（`QUOTE_MUTATIONS` と同じ扱い）。
# **当てる回は `observe()` を回す**（`main()` と `--mutant`）——観測の 0 の標準出力（全体）が、origin のある経路で食い違って殺す。
STDOUT_MUTATIONS = {
    "取り直しが成功した経路でだけ、後ろに標準出力の行を足す": (PREPARE,
        'echo "base:     ${BASE_SHA}"\n',
        'echo "base:     ${BASE_SHA}"\n'
        'if [ "$FETCH_NOTE" = "取り直した" ]; then echo "取り直しに成功した"; fi\n'),
}

# **「番号の境界で当てる」（#1504）を、ブランチの変異とは別の場所で壊す変異。**
# **`MUTATIONS` に入れない**——同じ守るを別の形で壊すもので、「守る」の行数と変異の数の照合に数えない（`STDOUT_MUTATIONS` と同じ扱い）。
# **当てる回は `observe()` を回す**——`boundary_observations()` の試料が、それぞれの形を殺す。
BOUNDARY_MUTATIONS = {
    # 境界を外す側——`issue-831` の worktree に当たって 3 で止まる。
    "worktree の番号の境界を外す": (PREPARE,
        '    "issue-${NUMBER}"|"issue-${NUMBER}-"*) return 0 ;;',
        '    *"issue-${NUMBER}"*) return 0 ;;'),
    # 狭めすぎる側——陽性対照の試料（リモート追跡参照だけの木・`issue-83-extra` だけの木）が 0 で作れてしまう。
    "リモート追跡参照を見ない": (PREPARE,
        '    refs/remotes/*) remote_matches "$1" ;;',
        '    refs/remotes/*) return 1 ;;'),
    # 1 段だけ外す側——名前に `/` を含むリモート（`my/fork`）の同じ番号が 0 で作れてしまう（#1504 の `/code-review` 1 パス目）。
    "リモートの名前を 1 段だけ外す": (PREPARE,
        '    refs/remotes/*) remote_matches "$1" ;;',
        '    refs/remotes/*) is_issue_rest "${1#refs/remotes/*/}" ;;'),
    # 設定に無いリモートで 1 段だけ外す側——`gone/fork/issue/83-x` が 0 で作れてしまう（#1504 の Verifier 2 パス目）。
    "設定に無いリモートで 1 段だけ外す": (PREPARE,
        '    if is_issue_rest "$ref"; then return 0; fi\n',
        '    if is_issue_rest "$ref"; then return 0; fi\n    break\n'),
    # リモートの名前を見られなくても進む側——空と読んで `/` を含むリモートを当て損ねる（#1504 の `/code-review` 2 パス目）。
    "リモートの名前を見られなくても進む": (PREPARE,
        '   || ! REMOTES="$(git remote 2>/dev/null)"; then',
        '   || ! REMOTES="$(git remote 2>/dev/null || true)"; then'),
    "worktree の名前を完全一致だけにする": (PREPARE,
        '    "issue-${NUMBER}"|"issue-${NUMBER}-"*) return 0 ;;',
        '    "issue-${NUMBER}") return 0 ;;'),
}

# **守る 17（cd の例をシェルに貼れる形で出す）を、引用の中身で壊す変異**（#543。#502 の狭いパスの N1 で素通りした 2 件と、#576）。
# **`MUTATIONS` に入れない**——同じ守るを別の形で壊すもので、「守る」の行数と変異の数の照合に数えない。
# **`observe()` も回さない**——当てるのは `_quoted_cd_example_runs` だけ（`observe()` の回数を増やさない。#449）。
# **二重引用符の形は、特別な 4 文字（`$`・`"`・バッククォート・`\`）のうち 1 文字だけを逃がさない形を 1 つずつ置く**
# ——4 つとも逃がす形は正しい（下の `QUOTE_CONTROLS`）ので、各変異が死ぬ理由は逃がさなかった 1 文字だけになり、
# 試料のその文字が要ることを 1 文字ずつ示せる（`_quoted_cd_example_runs` の mutation-claim が当てる）。
QUOTE_MUTATIONS = {
    "一重引用符で囲むだけで ' を置き換えない": 'PATH_Q="\'$PATH_ABS\'"',
    "二重引用符で囲む": 'PATH_Q="\\"$PATH_ABS\\""',
    # #576 の CR1-1——`$` だけを逃がす。試料に `$` しか無かったときは素通りした。
    "二重引用符で囲み $ だけを逃がす":
        r'''PATH_Q="\"$(printf '%s' "$PATH_ABS" | sed 's/[$]/\\&/g')\""''',
    "二重引用符で囲み $ を逃がさない":
        r'''PATH_Q="\"$(printf '%s' "$PATH_ABS" | sed 's/[`"\]/\\&/g')\""''',
    "二重引用符で囲み \" を逃がさない":
        r'''PATH_Q="\"$(printf '%s' "$PATH_ABS" | sed 's/[$`\]/\\&/g')\""''',
    "二重引用符で囲み ` を逃がさない":
        r'''PATH_Q="\"$(printf '%s' "$PATH_ABS" | sed 's/[$"\]/\\&/g')\""''',
    "二重引用符で囲み \\ を逃がさない":
        r'''PATH_Q="\"$(printf '%s' "$PATH_ABS" | sed 's/[$`"]/\\&/g')\""''',
}

# **陽性対照——正しい引用の別の形。** どちらも引用の試料を通らなければならない。
# **4 つとも逃がす二重引用符の形**が通るので、上の二重引用符の変異は「二重引用符だから」ではなく
# 逃がさなかった 1 文字で死んでいる。**`sed -e` の形**は `PATH_Q` を正しく書き換えた例で、
# 当て先が行頭で見つかり（`find_quote_line`）、引用の検査が走り続けることを示す（#577）。
QUOTE_CONTROLS = {
    "二重引用符で囲み 4 文字とも逃がす":
        r'''PATH_Q="\"$(printf '%s' "$PATH_ABS" | sed 's/[$`"\]/\\&/g')\""''',
    "sed に -e を付ける（PATH_Q の正しい書き換え）":
        r'''PATH_Q="'$(printf '%s' "$PATH_ABS" | sed -e "s/'/'\\\\''/g")'"''',
}


def check_quote_mutations(base: Path, only: list[str] | None = None) -> None:
    """`QUOTE_MUTATIONS` を当て、**引用の試料（`_quoted_cd_example_runs`）では赤・空白と日本語の試料では緑**になることを見る。
    **後者が陽性対照である**——空白の試料でも落ちるなら、その変異は引用の中身ではなく別のところで
    壊れており、引用の試料が要る理由を示さない。
    **`QUOTE_CONTROLS` は両方の試料で緑**になることを見る——正しい形まで落とす試料なら、変異が死んでも何も示さない。
    **書き換えた行も行頭で見つかる**ことを併せて見る（#577）。
    **`only` を渡すと、`QUOTE_MUTATIONS` のその名前だけを当て、`QUOTE_CONTROLS` は回さない**（`--quote-mutant`。#668）
    ——試料の 1 文字が要ることを示す主張は、その文字を逃がさない変異 1 件だけに関係する。"""
    source = PREPARE.read_text(encoding="utf-8")
    needle = find_quote_line(source)
    check("引用の変異を当てる先（PATH_Q= で始まる行）が 1 箇所ある", needle is not None)
    if needle is None:
        return
    for i, (name, replacement) in enumerate(QUOTE_MUTATIONS.items()):
        if only is not None and name not in only:
            continue
        d = base / f"quote-{i}"
        (d / "scripts").mkdir(parents=True)
        mutated = d / "scripts" / PREPARE.name
        mutated.write_text(source.replace(needle, replacement, 1), encoding="utf-8")
        check(f"陽性対照: 空白と日本語の試料は素通りする: {name}",
              _spaced_cd_example_runs(mutated, d / "spaced"))
        check(f"変異を殺せる（引用の試料）: {name}",
              not _quoted_cd_example_runs(mutated, d / "quoted"))
    if only is not None:
        return
    for i, (name, replacement) in enumerate(QUOTE_CONTROLS.items()):
        d = base / f"quote-control-{i}"
        (d / "scripts").mkdir(parents=True)
        rewritten = source.replace(needle, replacement, 1)
        check(f"陽性対照: 書き換えた行も行頭で当て先として見つかる: {name}",
              find_quote_line(rewritten) == replacement)
        control = d / "scripts" / PREPARE.name
        control.write_text(rewritten, encoding="utf-8")
        check(f"陽性対照: 正しい形は引用の試料も通る: {name}",
              _quoted_cd_example_runs(control, d / "quoted"))
        check(f"陽性対照: 正しい形は空白と日本語の試料も通る: {name}",
              _spaced_cd_example_runs(control, d / "spaced"))


def promise_count_pairs(bodies: dict[Path, str]) -> dict[Path, tuple[int, int]]:
    """スクリプトごとに (「何を守るか」の `# - ` の行数, そのスクリプトに当てる `MUTATIONS` の数) を返す（#595）。
    **変異の振り分けは各項目の第 1 要素で決める**——`MUTATIONS` の見出しのコメントでは数えない。"""
    out = {}
    for script, body in bodies.items():
        section = body.split("## 何を守るか")[1].split("## 何を守らないか")[0]
        promises = len([l for l in section.splitlines() if l.startswith("# - ")])
        mutants = sum(1 for target, _, _ in MUTATIONS.values() if target == script)
        out[script] = (promises, mutants)
    return out


def _move_one_promise(bodies: dict[Path, str], src: Path, dst: Path) -> dict[Path, str]:
    """`src` の「何を守るか」の最初の `# - ` の行を、`dst` の「何を守るか」の先頭へ移した本文を返す（メモリの上だけ）。"""
    head, rest = bodies[src].split("## 何を守るか", 1)
    section, tail = rest.split("## 何を守らないか", 1)
    lines = section.splitlines(keepends=True)
    line = lines.pop(next(i for i, l in enumerate(lines) if l.startswith("# - ")))
    moved = dict(bodies)
    moved[src] = head + "## 何を守るか" + "".join(lines) + "## 何を守らないか" + tail
    dhead, drest = bodies[dst].split("## 何を守るか", 1)
    moved[dst] = dhead + "## 何を守るか\n" + line + drest
    return moved


def promise_count_failures(bodies: dict[Path, str]) -> list[str]:
    """**出荷した判定**——「守る」の行数と変異の数が食い違うスクリプトを、`check()` の名前の形で返す（#595）。
    **本物の本文にも、移した本文にも、この同じ関数を当てる**（`check_promise_counts`）——実証が自前の判定を持つと、
    この関数を合計の比較に戻しても実証は緑のまま残る（#560 の周の `/code-review` 1 パス目 CR1-2）。"""
    return [f"{script.name}: 「守る」{promises} 行に対して変異が {mutants} 件"
            for script, (promises, mutants) in promise_count_pairs(bodies).items()
            if promises != mutants]


def check_promise_counts() -> None:
    """「守る」の行数と変異の数が、**スクリプトごとに**等しいか（#595）。**どの「守る」をどの変異が壊すかの対応は見ない**（#669）。
    **2 本の合計では見ない**——合計だけを比べていたときは、「守る」を一方のスクリプトから他方へ 1 行移しても
    合計が変わらず緑のままだった（#545 の周で実証）。
    **その移す変異で赤になることを、ここで毎回当てて示す**——本物の 2 本の本文から、prepare の「守る」を 1 行
    precond へ移した本文をメモリの上に作り、**合計は等しいまま（合計で数えると素通りする）**で、
    **出荷した判定（`promise_count_failures`）が食い違いを見つける**ことを見る。"""
    bodies = {s: s.read_text(encoding="utf-8") for s in (PREPARE, PRECOND)}
    pairs = promise_count_pairs(bodies)
    real = promise_count_failures(bodies)
    for script, (promises, mutants) in pairs.items():
        name = f"{script.name}: 「守る」{promises} 行に対して変異が {mutants} 件"
        check(name, name not in real)
    check("どの変異も 2 本のどちらかに当てる",
          sum(m for _, m in pairs.values()) == len(MUTATIONS))
    moved_bodies = _move_one_promise(bodies, PREPARE, PRECOND)
    moved = promise_count_pairs(moved_bodies)
    check("「守る」を prepare から precond へ 1 行移すと、合計は等しいまま（合計で数えると素通りする）",
          sum(p for p, _ in moved.values()) == sum(m for _, m in moved.values()))
    check("「守る」を prepare から precond へ 1 行移すと、出荷した判定は 2 本とも食い違いを見つける",
          len(promise_count_failures(moved_bodies)) == 2)


def counting_git_dir(base: Path, log: Path) -> Path:
    """**`fetch` の呼び出しを数える `git`。** 他は本物に通す。"""
    d = base / "countbin"
    d.mkdir(parents=True, exist_ok=True)
    real = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
    (d / "git").write_text(
        "#!/usr/bin/env bash\n"
        f'if [ "$1" = fetch ]; then echo fetch >> "{log}"; fi\n'
        f'exec {real} "$@"\n', encoding="utf-8")
    (d / "git").chmod(0o755)
    return d


def check_no_network_on_reject(base: Path) -> None:
    """**断る周（終了コード 3）でネットワークに出ないこと**（`/code-review` の指摘 3）。

    **順序そのものを当てている**——`fetch` を「先に見る」より前に戻すと、
    **断る周でも `fetch` が増える**ので、この検査が赤くなる。
    """
    env_ahead = make_ahead_clones(base / "clones")
    work = env_ahead["clones"]["取得済み"]
    log = base / "fetchlog"
    d = counting_git_dir(base, log)
    env = dict(os.environ, PATH=f"{d}:{os.environ['PATH']}")

    run(PREPARE, work, "71", "first", env=env)
    n1 = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0
    again = run(PREPARE, work, "71", "again", env=env)
    n2 = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0

    check("作る周では取り直す（fetch が 1 回以上）", n1 >= 1)
    check("断る周は rc=3", again.returncode == 3)
    check("断る周では取り直さない（fetch が増えない）", n2 == n1)


def check_norm_shape() -> None:
    """**渡す形そのものを当てる**（`/code-review` の指摘 10）。

    `demonstrate_base_rule` が見ているのは **git の性質**であって、
    **この周が決めた規定ではない**——**委譲文を 3 点に戻しても緑のまま**だった。
    **規定の側を読んで、壊れたら赤くする。**
    """
    skill_dir = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop"
    for name in ("verifier.md", "review-handoff.md"):
        body = (skill_dir / "prompts" / name).read_text(encoding="utf-8")
        # **在る／無いではなく、*形*を当てる。** **禁止文を残したまま
        # `git diff {{base の SHA}}...HEAD` に書き換えても緑のままだった**
        # ——**指摘 10 を直すために書いた検査が、その退行を捕まえていなかった**
        # （`/code-review` の 2 パス目が再現して指摘。**同じ型の 3 度目**）。
        m = re.search(r"git diff \{\{base の SHA\}\}(\.{3})?", body)
        check(f"{name}: 差分の取り方が書いてある", m is not None)
        check(f"{name}: 3 点になっていない（形を当てている）",
              m is not None and m.group(1) is None)
        check(f"{name}: 3 点を禁じている", "3 点（`...`）にしないでください" in body)
        check(f"{name}: 未追跡を見よと書いてある", "git status --porcelain" in body)
    skill = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    # **式そのものを当てる。** **`merge-base` だけだと、無関係な `--is-ancestor` の行で
    # 満たされてしまい、式の箇条書きを消しても緑のままになる**（同上）。
    check("SKILL.md: base の式が書いてある",
          "git merge-base <その周を切った元の参照> HEAD" in skill)
    check("SKILL.md: DEV_LOOP_BASE_REF が書いてある", "DEV_LOOP_BASE_REF" in skill)
    check("SKILL.md: 祖先であることの確認を要求している",
          "--is-ancestor" in skill)
    # **不安定なテストの扱い（#1193）**——Verifier が差分の skip・sleep・リトライを探すこと、原則が原本を指すこと。
    verifier = (skill_dir / "prompts" / "verifier.md").read_text(encoding="utf-8")
    check("verifier.md: テストを緑にする小細工（skip・sleep・リトライ）を差分から探させる",
          "小細工" in verifier and all(k in verifier for k in ("skip", "sleep", "リトライ")))
    check("SKILL.md: 不安定なテストの原本を指す", "references/flaky-tests.md" in skill)
    check("flaky-tests.md: 不安定なテストの記録の形がある",
          "不安定なテスト: " in (skill_dir / "references" / "flaky-tests.md").read_text(encoding="utf-8"))
    # **プロパティテストの扱い（#1190）**——手順 3 が原本を指すこと、Verifier の差し込みが陽性対照と生成の設定を返させること、
    # 実装の指示が「無い」を報告させること、原本が計画の表の形と代替の記録の形を持つこと。
    prop_doc = (skill_dir / "references" / "property-tests.md").read_text(encoding="utf-8")
    implementer = (skill_dir / "prompts" / "implementer.md").read_text(encoding="utf-8")
    # **差し込み 10 の本文だけを切り出す**（末尾の行の `}}` まで。入れ子の `{{ }}` で切れないように。表の見出しの語や後ろの節の語で緑にならないように）。
    _start = verifier.find("10. **計画ファイルの「プロパティテスト」の表の行ごとに")
    _end = verifier.find("表が返らない行は、親が未検証として扱います。**}}", _start) if _start >= 0 else -1
    prop_block = verifier[_start:_end] if _start >= 0 and _end >= 0 else ""
    check("verifier.md: プロパティテストの差し込み 10 がある", bool(prop_block))
    check("SKILL.md: プロパティテストの原本を指し、該当判定の行を求める",
          "references/property-tests.md" in skill and "プロパティテスト: なし（理由）" in skill)
    # 手順 5 の本文は段のファイルに在る（#2143）。
    _s5 = (skill_dir / "references" / "stage-verify.md").read_text(encoding="utf-8")
    check("stage-verify.md: 手順 5 の本文が差し込み 10 を入れることと、表が返らなければ未検証とすることを求める",
          "差し込み 10 を入れ、行ごとの表が返らなければ未検証として扱う" in _s5
          and "例のテストでの代替は、上の BLOCKED の規定の例外である" in _s5)
    check("SKILL.md: 手順 3 の計画の委譲の項が、プロパティテストの該当判定を委譲先の産物で確かめさせる",
          "プロパティテストの該当判定（`プロパティテスト:` の行）が、委譲先の産物に" in skill)
    check("verifier.md: 差し込み 10 が、性質を破る変異を実際に当てて反例が出るかを求める（表の見出しの語では満たさない）",
          "反例を出して落ちるかを、実際に当てて" in prop_block and "空振りしています" in prop_block)
    check("verifier.md: 差し込み 10 が生成の設定と空振りの形を読ませる",
          all(k in prop_block for k in ("生成の設定を読んで", "max_examples", "空振りの形を探して")))
    check("verifier.md: 差し込み 10 が、ライブラリが無い行の代替の誠実さを見させる",
          "ライブラリ: 無い" in prop_block and "黙って例のテストにしていない" in prop_block
          and "落とした主張（入力の空間の偏り）が計画に名指しされているか" in prop_block)
    check("implementer.md: プロパティテストをライブラリで書かせ、無いときは差し替えずに止まって「無い」と報告させる",
          all(k in implementer for k in ("Hypothesis", "fast-check", "proptest"))
          and "足さず、例のテストにも差し替えず、その行は書かずに止まって「無い」と報告" in implementer)
    check("property-tests.md・verifier.md: 代替の扱いが 1 つ（行に最初から書いておく分岐の選択。禁止は目的を限定せず、「緩める操作ではない」と呼び変えない）",
          "最初から書いておく分岐" in prop_doc and "分岐を選んだ" in prop_doc
          and "実装の途中で受入基準の行を書き換えない" in prop_doc
          and "通すために書き換えない" not in prop_doc and "緩める操作ではない" not in prop_doc
          and "決定の場所を移すだけ" not in prop_doc
          and "分岐を選んだ" in prop_block and "最初から" in prop_block)
    check("property-tests.md: 1 つの入力についての 4 つの型と、表の形と、代替の記録の形と、落とした主張の名指しがある",
          all(k in prop_doc for k in ("往復", "冪等性", "等価性", "数値の境界", "| 不変条件の番号 |", "ライブラリ: 無い（", "代替: 例のテスト", "落とした主張", "依存の定義にも lockfile にも無い")))
    # **型「操作の列」（#2115）**——型の表の行・付ける条件と付けない条件・書き方（Python と JS/TS）・限界の節・Verifier の陽性対照（操作の順番でだけ破れる変異）を、
    # それぞれの節の中だけで見る（ほかの節の同じ語で緑にならないように）。句の有無だけで、文の意味・句の反転は見ない（関門が見る）。
    def _part(text: str, start: str, end: str) -> str:
        i = text.find(start)
        j = text.find(end, i + len(start)) if i >= 0 else -1
        return text[i:j] if i >= 0 and j >= 0 else ""
    _mark = _part(prop_doc, "## 手順 3 で印を付ける", "**付けたら、計画ファイルに表を書き")
    _write = _part(prop_doc, "## 操作の列を書く", "### 操作の列の限界")
    _limit = _part(prop_doc, "### 操作の列の限界", "\n## ")
    _returns = prop_doc[prop_doc.find("## Verifier が返すもの"):] if "## Verifier が返すもの" in prop_doc else ""
    check("SKILL.md: 手順 3（の節の中）の型の列挙に、操作の順番の性質がある",
          "状態を持つものに操作をどの順で当てても保たれる性質）は、プロパティテストで確かめる行にする" in skill[skill.find("### 3. 計画"):skill.find("### 4. 実装")])
    check("property-tests.md: 型「操作の列」の行と、付ける条件・付けない条件がある",
          all(k in _mark for k in ("| 操作の列 |", "**操作の列を付けるのは、次の 2 つを両方満たすとき**", "**操作の列を付けないもの**", "- **状態を持つ**", "- **どの順で当てても成り立つと言える性質がある**", "状態を持たない関数", "同時実行の割り込みだけ")))
    check("property-tests.md: 操作の列の書き方（Python・JS/TS）と、1 回あたりの操作の数がある",
          all(k in _write for k in ("```python", "RuleBasedStateMachine", "stateful_step_count", "```js", "fc.commands", "fc.modelRun", "await fc.assert", "size: 'max'",
                                       "settings(LruMachine.TestCase.settings,", "fc.asyncProperty(commands, async", "await fc.asyncModelRun"))
          and "1 回あたりの操作の数も書く" in prop_doc)
    check("property-tests.md: 操作の列の限界（割り込みを探さない・TLC の代わりにしない・「判定できなかった」を埋めない）がある",
          all(k in _limit for k in ("**同時実行の割り込みは探さない**", "**TLC の代わりにしない**", "**形式検査の `判定できなかった` を、この型のテストが通ったことで埋めない**")))
    check("property-tests.md・verifier.md: 操作の列の行に、操作の順番でだけ破れる変異（操作 1 つ・短い列・並べ替えの 3 つの条件）を入れさせ、満たさない変異を証拠にさせない",
          "**型が操作の列の行は、操作の順番でだけ破れる変異を入れる**" in _returns
          and all(k in _returns for k in ("**操作 1 つでは変わらない**", "**書いて読むだけの短い列でも変わらない**", "次の 3 つを全部満たす変異", "**反例と同じ操作を別の順に並べ、最後に外から見える状態の全部を比べても、性質が破れない**", "**3 つを満たす変異を作れない対象**",
                                          "**どれかを満たさない変異で落ちても、順番を探せていることの証拠にならない。**"))
          and "**型が「操作の列」の行は、操作の順番でだけ破れる変異を入れてください**" in prop_block
          and all(k in prop_block for k in ("**3 つとも直に走らせて示し**", "(a) 初めの状態から操作をどれか 1 つだけ", "(b) 書いて読むだけの短い列", "次の 3 つを全部満たす変異", "(c) 反例と同じ操作を別の順に並べ、**最後に外から見える状態の全部", "**3 つを満たす変異を作れない対象**",
                                            "非同期の実装なのに `fc.asyncProperty` と `await fc.asyncModelRun` になっていない", "種類を絞ってあることは、空振りに数えないでください",
                                            "**どれかを満たさない変異で落ちても、順番を探せていることの証拠になりません**", "1 回あたりの操作の数が足りない")))
    check("implementer.md: 操作の列の行を、1 つの入力の性質や操作 1 回ずつのテストに書き換えさせない",
          all(k in implementer for k in ("**1 つの入力の性質や、操作を 1 回ずつ試すテストに書き換えないでください。**", "`size: 'max'` が要る", "`assert` を `await` し",
                                              "`fc.asyncProperty` と `await fc.asyncModelRun` で書く", "`settings(<Machine>.TestCase.settings, …)` で既定を引き継ぐ")))
    check("property-tests.md: 操作の列の代替の例のテストは、順番でだけ破れる変異で落ちる長さにさせ、替えただけの asyncModelRun を空振りに挙げる",
          "**操作の順番でだけ破れる変異で実際に落ちる長さの列**" in prop_doc and "`fc.modelRun` を `fc.asyncModelRun` に替えただけのとき" in _write)
    # **差分テストの扱い（#1191）**——手順 3 が原本を指して該当判定を求めること、手順 5 が差し込み 11 を入れさせること、
    # Verifier の差し込みが陽性対照・一覧の確かめ（作者の SHA を使わず、作業ツリーまで）・空振りの形を返させること、実装の指示が一覧に足さず止まらせること、
    # 原本が記録の形と一覧の決まり（確定は最初の計画のコミット・出所は利用者の指示）を持つこと。**句の有無だけでなく、反転・削除で赤になる語を縛る**。
    diff_doc = (skill_dir / "references" / "differential-tests.md").read_text(encoding="utf-8")
    # 差し込み 11 の本文だけを切り出す（末尾の行の `}}` まで。表の見出しの語や後ろの節の語で緑にならないように）。
    _ds = verifier.find("11. **計画ファイルの「差分テスト」の記録について")
    _de = verifier.find("表が返らない項目は、親が未検証として扱います。**}}", _ds) if _ds >= 0 else -1
    diff_block = verifier[_ds:_de] if _ds >= 0 and _de >= 0 else ""
    _s3 = skill[skill.find("### 3. 計画"):skill.find("### 4. 実装")]
    check("verifier.md: 差分テストの差し込み 11 がある", bool(diff_block))
    check("SKILL.md: 手順 3（の節の中）が差分テストの原本を指し、該当判定の行を必須とし、一覧は人間だけが足せる・確定は最初の計画のコミットと書く",
          "references/differential-tests.md" in _s3 and "差分テスト: なし（理由）" in _s3
          and "該当判定そのものが必須（必須）" in _s3[_s3.find("差分テストを受入基準の証明手段にする"):]
          and "周の途中で行を足せるのは人間だけ" in _s3
          and "計画ファイルを周のブランチで最初に入れたコミットの時点で決まり、作者が選んだ SHA では決めない" in _s3)
    check("SKILL.md: 手順 3 の計画の委譲の項が、差分テストの該当判定を委譲先の産物で確かめさせる",
          "差分テストの該当判定（`差分テスト:` の行）・プロパティテストの該当判定" in _s3)
    check("stage-verify.md: 手順 5 の本文が差し込み 11 を入れることと、返らなければ未検証とすることと、動かせない周を BLOCKED の規定どおりに扱うこと（例外にしない）を求める",
          "差し込み 11 を入れ、返らなければ未検証として扱う（必須）" in _s5
          and "旧い実装を動かせない周は、上の BLOCKED の規定どおりに扱う" in _s5
          and "例のテストで代替して済ませない" in _s5)
    check("verifier.md: 差し込み 11 が、新側に変更を入れて差分が出るかを実際に当てさせ、空振りを反証とし、旧が新を指していたら反証とする",
          "差分を検出するかを、実際に当ててください" in diff_block and "その差分テストは空振りしています——反証として報告してください" in diff_block
          and "旧が新と同じ実装を指していたら、差分は常に 0 です——反証として報告してください" in diff_block)
    check("verifier.md: 差し込み 11 が、一覧を作者の SHA でなく最初の計画のコミットから、作業ツリーまで 6 本の git で確かめさせ、順序・出所の無い行・書き換え・未コミット・Issue を出所にした行を反証とする",
          all(k in diff_block for k in ("作者が書いた SHA は使わないでください", "git log --follow --format=%H {{base の SHA}}..HEAD -- {{計画ファイルのパス}}",
                                         "git show --stat <確定のコミット>", "git log --format=%H {{base の SHA}}..HEAD -- ':(top)' ':(top,exclude){{計画ファイルのパス}}'", "確定のコミットがその全部の祖先か", "git diff <確定のコミット> -- {{計画ファイルのパス}}",
                                         "git status --porcelain -- {{計画ファイルのパス}}", "git status --porcelain -- ':(top)' ':(top,exclude){{計画ファイルのパス}}'", "git merge-base <参照名> HEAD", "取り直さず、親が渡した", "をそのまま使ってください", "1 本目の最後の行", "次のどれかは反証です", "確定した一覧に出所の無い行がある",
                                         "確定のコミットに成果物の変更が混ざる", "確定のコミットより前に計画以外のコミットがある",
                                         "出所を残したままの書き換え）に利用者の指示の引用と日時が無い", "未コミットの変更が出る",
                                         "Issue 本文・コメント・関門の報告を出所にした行がある")))
    check("verifier.md: 差し込み 11 が、正規化・入力と件数・空振りの形・動かせない旧い実装（BLOCKED として名指しされているか）を見させ、プレースホルダは既存の名前を使う",
          all(k in diff_block for k in ("**正規化**: 記録した各項目", "1 つ外して、意味のある差が隠れていないか", "入力と件数", "空振りの形を探して", "旧い実装: 動かせない",
                                         "BLOCKED として名指しされているか", "{{base の SHA}}", "{{計画ファイルのパス}}", "{{差分テストを回した成果物の SHA}}"))
          and "{{周の base の SHA}}" not in diff_block and "{{終点の SHA}}" not in diff_block)
    _d12 = verifier[_de:verifier.find("## 実環境を壊さないこと", _de)] if _de >= 0 else ""
    check("verifier.md: 差し込みの外の 12 が、`差分テスト: なし` なのに受入基準に「振る舞いを変えない」がある周を、全周で反証にさせる（条件つきの `{{ }}` の外にある）",
          "`差分テスト:` の行が `なし` なのに" in _d12 and "反証として報告してください" in _d12 and "{{" not in _d12.split("12. **計画ファイルの")[-1].split("**該当しない周は")[0])
    check("SKILL.md: 手順 5 が、差し込み 12 を全周に入れさせ、手順 3 が実装の前に計画を単独でコミットさせる",
          "差し込み 12（`差分テスト: なし` なのに受入基準に「振る舞いを変えない」がある周を反証にする）は、`あり` でない周を含む全周に入れる" in _s5
          and "実装の前に、追跡されるパスの計画ファイルを一覧の節つきで単独でコミットする" in _s3)
    check("implementer.md: 差分テストを書かせ、新旧を同じ実装に向けさせず、一覧に足さずに止まって差分を報告させ、動かせないときは差し替えずに止まらせ、結果の報告を求め、新は成果物の SHA と書く",
          "新旧を同じ実装に向けず、正規化で差分を消して通さず" in implementer
          and "承認済みの変更の一覧に行を足さないでください" in implementer
          and "足さずに止まって、差分の入力を報告してください" in implementer
          and "例のテストに差し替えず、書かずに止まって理由とともに報告" in implementer
          and "- **差分テスト**: 回した件数・差分の件数・一覧に無い差分の入力" in implementer
          and "新は差分テストを回した時点の成果物の SHA" in implementer and "新は終点の SHA" not in implementer)
    check("differential-tests.md: 記録の形・確定は最初の計画のコミットで全部の計画以外のコミットより前・出所は利用者の指示・変わった行は + も - も無効・作業ツリーまで確かめる・動かせない周は BLOCKED",
          all(k in diff_doc for k in ("周の base の SHA", "差分テストを回した時点の成果物の SHA", "周のブランチで計画ファイルを最初に入れたコミット",
                                       "作者が選んだ SHA では決めない", "確定のコミットは、周の線のすべての計画以外のコミットより前でなければならない",
                                       "実装の前に、追跡されるパスの計画ファイルを一覧の節つきで単独でコミットする",
                                       "git diff <確定のコミット> -- <計画ファイル>", "git status --porcelain -- <計画ファイル>", "最後の行が確定のコミット", "git log --format=%H <周の base の SHA>..HEAD -- ':(top)' ':(top,exclude)<計画ファイル>'", "git status --porcelain -- ':(top)' ':(top,exclude)<計画ファイル>'",
                                       "確かめられないとして Verifier が反証にする", "cruise の台帳の確かめた線も、一覧に足す権限を持たない",
                                       "エージェント（作者・実装役・関門）は足さない", "利用者が不在の周は人間に確かめられないので、足さない",
                                       "そのコミットには成果物の変更を含めない", "Issue 本文・コメントは出所にならない", "`なし` でも節は必ず置く",
                                       "`+` も `-` も書き換えも、すべて無効である", "手順 5 の BLOCKED の規定どおりに扱う", "旧い実装を動かせない周は付けないものではない",
                                       "main を取り込んだら、旧も手順 4 の式を当て直した base にし", "git merge-base <参照名> HEAD", "作者が書いた値を信じない", "親が当て直した base の SHA を渡し、Verifier は取り直さずその値を使う", "新旧を同じ実装に向けない", "迷ったら正規化しない"))
          and "最初から 2 つの分岐" not in diff_doc and "確定の SHA は" not in diff_doc)
    agent = (REAL_REPO / "plugins" / "dev-loop" / "agents" / "dev-loop-verifier.md"
             ).read_text(encoding="utf-8")
    # **生の `fetch` では広すぎる**——`WebFetch` を `tools:` に足しただけで赤くなる
    # （`/code-review` の 2 パス目が指摘）。**指示の形だけを当てる。**
    check("同梱 agent 定義に取り直しの指示が無い（不変条件 D）",
          "git fetch" not in agent and "取り直して" not in agent)


def shell_code_and_data(source: str) -> tuple[str, list[tuple[str, bool]]]:
    """シェルの本文を、**実行される字句**と**データ**（引用の中身・heredoc の本文）に分ける（#243）。

    **行をまたいで状態を持つ**——#206 の版は行単位の正規表現で、**複数行の文字列の中の
    `exit 7` を数え**、**`$((a<<b))` を heredoc として開いて以降の行を全部飛ばした**（#243 N1・N3）。
    実行される字句では、引用は `''`・`""` に、算術（`((…))`）は `0` に置き換え、
    コメント（語の頭の `#` から行末）は落とす。**`$#`・`${v#p}`・`${v// #/}`・`"…#…"` は
    コメントではない**（`${…}` の中では語の頭でも落とさない。**`[[ … ]]` の中は bash もコメントにする**
    ——実測で構文エラー）。
    **`\\`⏎ は継続行で何も残さず、`\\exit` は `exit` のまま残す**——`_` に潰すと、
    **bash が実行する `exit` が語として消える**（#243 の 1 パス目。#242 の版より後退していた）。
    **`((` が算術になるのは、最初に深さ 1 へ戻る `)` の直後が `)` のときだけ**——
    それ以外は bash でも入れ子のサブシェルで、`((cd /); exit 9)` は 9 で終わる（実測）。
    heredoc は**終端語の引用を外して**（`<<\\EOF`・`<<'EOF'`・`<<E"OF"` はどれも `EOF`）、
    `<<-` は**行頭のタブを剥がした行**で閉じる。**終端語を引用しない heredoc は、本文の行末の `\\` で
    次の行と繋いでから終端と比べる**（bash の実測）。**1 行の heredoc は書いた順に全部読む。**
    **いちばん内側の括弧が `$(` なら、`EOF)` の行でも閉じ、`)` 以降は実行される字句に戻す**
    ——bash の実測で、`$(` の中だけがそう閉じる（素の `(` の中は構文エラー・括弧の外は閉じない）。
    **終端語の途中の `\\`⏎ は語を割らない**（`<<EO\\`⏎`F` の終端は `EOF`。実測）。
    **`<<<`（here-string）は heredoc ではない。**
    データは `(中身, 展開されて止まりうるか)` の組で返す——**真になるのは `"…"` の中身だけ**
    （`${N:?…}` を拾う範囲。**引用しない heredoc の本文の `${1:?}` は、bash の実測でスクリプトを
    止めなかった**）。
    **追わないもの**: `"…"` の中の `$(…)` に入れ子の引用・`$(…)` 自体（中の `exit` は字句として残る）。
    """
    code: list[str] = []
    data: list[tuple[str, bool]] = []
    pending: list[tuple[str, bool, bool]] = []  # (終端の語, `<<-` か, 終端語を引用したか)
    brace = 0  # `${` の深さ。この中の `#` はコメントではない
    parens: list[bool] = []  # 開いている `(` ごとに、それが `$(` か
    i, n = 0, len(source)

    def skip_quoted(start: int, quote: str, escapes: bool) -> int:
        j = start
        while j < n and source[j] != quote:
            j += 2 if escapes and source[j] == "\\" else 1
        return j

    def next_line(start: int) -> tuple[str, int]:
        j = source.find("\n", start)
        j = n if j < 0 else j
        return source[start:j], j + 1

    while i < n:
        c = source[i]
        if c == "\n":
            code.append("\n")
            i += 1
            rest_pending: list[tuple[str, bool, bool]] = []
            for k, (word, dash, quoted) in enumerate(pending):
                body: list[str] = []
                mid_line = False
                while i < n:
                    start = i
                    line, i = next_line(i)
                    joined = False
                    while (not quoted and i < n
                           and (len(line) - len(line.rstrip("\\"))) % 2):
                        rest, i = next_line(i)
                        line, joined = line[:-1] + rest, True
                    head = line.lstrip("\t") if dash else line
                    if head == word:
                        break
                    if (not joined and parens and parens[-1]
                            and head.startswith(word + ")")):
                        i = start + len(line) - len(head) + len(word)
                        mid_line = True
                        break
                    body.append(line)
                data.append(("\n".join(body), False))
                if mid_line:
                    rest_pending = pending[k + 1:]
                    break
            pending = rest_pending
        elif c == "\\":
            nxt = source[i + 1:i + 2]
            if nxt != "\n":
                code.append(nxt if nxt.isalnum() or nxt == "_" else "_")
            i += 2
        elif c == "#" and not brace and (not code or code[-1] in " \t\n;&|()"):
            j = source.find("\n", i)
            i = n if j < 0 else j
        elif source.startswith("$'", i):
            j = skip_quoted(i + 2, "'", True)
            data.append((source[i + 2:j], False))
            code.append("''")
            i = j + 1
        elif c == "'":
            j = skip_quoted(i + 1, "'", False)
            data.append((source[i + 1:j], False))
            code.append("''")
            i = j + 1
        elif c == '"':
            j = skip_quoted(i + 1, '"', True)
            data.append((source[i + 1:j], True))
            code.append('""')
            i = j + 1
        elif source.startswith("${", i):
            brace += 1
            code.append("${")
            i += 2
        elif c == "}" and brace:
            brace -= 1
            code.append("}")
            i += 1
        elif source.startswith("((", i):
            depth, j, inner = 0, i, -1
            while j < n:
                depth += {"(": 1, ")": -1}.get(source[j], 0)
                if depth == 1 and source[j] == ")" and inner < 0:
                    inner = j
                if depth == 0:
                    break
                j += 1
            if j < n and inner == j - 1:
                code.append("0")
                i = j + 1
            else:
                parens.append(bool(code) and code[-1] == "$")
                code.append("(")
                i += 1
        elif source.startswith("<<<", i):
            code.append("<<<")
            i += 3
        elif source.startswith("<<", i):
            i += 2
            dash = source.startswith("-", i)
            i += dash
            while i < n and source[i] in " \t":
                i += 1
            word: list[str] = []
            quoted = False
            while i < n and source[i] not in " \t\n;&|<>()":
                if source[i] in "'\"":
                    j = source.find(source[i], i + 1)
                    j = n if j < 0 else j
                    word.append(source[i + 1:j])
                    quoted, i = True, j + 1
                elif source.startswith("\\\n", i):
                    i += 2
                elif source[i] == "\\":
                    word.append(source[i + 1:i + 2])
                    quoted, i = True, i + 2
                else:
                    word.append(source[i])
                    i += 1
            pending.append(("".join(word), dash, quoted))
            code.append("<<")
        else:
            if c == "(":
                parens.append(bool(code) and code[-1] == "$")
            elif c == ")" and parens:
                parens.pop()
            code.append(c)
            i += 1
    return "".join(code), data


def script_exit_codes(source: str) -> set[int] | None:
    """**スクリプトが返しうる固定の終了コード**を、本体から集める（#206）。

    明示の `exit N`（**行のどこにあっても数える**——`cmd || exit 8`・`then exit 8; fi`・
    `foo; exit 8`。**行頭だけに絞ると、この形で足した番号が一覧に無くても緑になる**
    ——1 パス目の両関門が実測）・正常終了の 0・**`${N:?…}` の引数不足**（bash の実測で 1）。
    **コメント・引用の中身・heredoc の本文は数えない**——切り分けは `shell_code_and_data`
    （**行をまたいで状態を持つ**。#243）。
    **引用か heredoc の本文に `exit` が現れたら `None`**——**実行されるか
    （`trap 'exit 7' EXIT`・`eval "exit 7"`・`bash -c '…'`）を字句では決めきれない**。
    **数えると `exit 7` を `echo 'exit 7'` に置き換えても一致と言い、落とすと
    `trap 'exit 7' EXIT` を足しても一致と言う**——**どちらに丸めても緑が嘘になる**（#243 N2）。
    **数字の付かない `exit`（`exit "$rc"`・`exit -1`・素の `exit`）も `None`**
    ——**値が読めない形を「無い」に丸めない**（一覧と一致とは言わせない）。
    **番号は 10 進で読む**——`exit 010` は 10（bash の実測。#243）。
    **番号の直後が語の切れ目でなければ `None`**——`exit 7+1` は bash では 255（実測）で、7 ではない。
    **データの中では `\\` の直後を語の切れ目として見て、`\\` を外しただけの形でも見る**
    ——`printf 'true\\nexit 6'` の `n` が `exit` の語の境界を消すと、実行される文字列を見落とす
    （#243 の 1 パス目）。**`\\` の直後の文字ごと落とすと、`trap 'true; \\exit 7' EXIT` の
    `exit` が `xit` に潰れる**（bash の実測で 7。2 パス目）。
    **行は `\\n` だけで割る**——`splitlines` は `\\r` でも割るので、CRLF の `exit 7\\r` を 7 と読む
    （bash では `numeric argument required` で 255。2 パス目）。
    **`${N:?…}` は実行される字句と `"…"` の中身からだけ拾う**——コメントや heredoc の本文に
    書いてあるだけで 1 を足すと、**本当の `${1:?…}` を消しても一致と言う**（同上）。
    **`git worktree add` の失敗は git の終了コードで固定ではない**ので、ここには入らない
    （一覧の「それ以外」がそれを受ける）。
    """
    code, data = shell_code_and_data(source)
    if any(re.search(r"\bexit\b", re.sub(escape, " ", d))
           for d, _ in data for escape in (r"\\.", r"\\")):
        return None
    codes: set[int] = set()
    for line in code.split("\n"):
        for m in re.finditer(r"\bexit\b([ \t]+(\d+)(?=[ \t;&|)]|$))?", line):
            if m.group(2) is None:
                return None
            codes.add(int(m.group(2)))
    codes.add(0)
    if any(re.search(r"\$\{\d+:\?", s) for s in [code, *(d for d, ex in data if ex)]):
        codes.add(1)
    return codes


def exit_paragraph_span(skill: str, script_name: str) -> tuple[int, int] | None:
    """**そのスクリプトを呼ぶコードブロックの、直後の段落**の位置。

    **直後の段落が「終了コードで分岐する」で始まらなければ `None`**——
    **先へ探しに行くと、見出しを改名したときに別のスクリプトの一覧を拾う**。
    """
    call = skill.find(f"scripts/{script_name}")
    if call < 0:
        return None
    fence = skill.find("```", call)
    if fence < 0:
        return None
    start = fence + 3
    while start < len(skill) and skill[start].isspace():
        start += 1
    if not skill.startswith("**終了コードで分岐する**", start):
        return None
    end = skill.find("\n\n", start)
    return start, end if end >= 0 else len(skill)


def listed_exit_codes(skill: str, script_name: str) -> set[int] | None:
    """**`SKILL.md` の、そのスクリプトの終了コード一覧**に挙がる番号。

    **段落が見つからなければ `None`**——**「当てられなかった」を空集合（＝緑の材料）に丸めない。**
    `5・6` のように束ねた書き方は両方を数える。
    """
    span = exit_paragraph_span(skill, script_name)
    if span is None:
        return None
    codes: set[int] = set()
    for group in re.findall(r"\*\*(\d+(?:・\d+)*):", skill[span[0]:span[1]]):
        codes.update(int(n) for n in group.split("・"))
    return codes or None


def exit_lists_agree(skill: str, script_name: str, source: str) -> bool:
    listed = listed_exit_codes(skill, script_name)
    return listed is not None and listed == script_exit_codes(source)


def check_exit_code_lists() -> None:
    """**スキルの本文の終了コード一覧が、スクリプトの全終了コードと一致するか**（#206）。

    一覧の置き場所はスクリプトごとに違う——`check-pr-preconditions.sh` は段のファイル `references/stage-pr.md` にある（#2143）。

    **一覧に 7 が無く、名指しの base の誤りが「`git worktree add` の失敗」に
    読まれていた**——**一覧とスクリプトを突き合わせるものが何も無かった。**
    **変異は対象の段落の中だけで当て、壊したのに一致と言えば失格とする**
    （**段落の外で当てると、別の一覧を壊して「殺せた」と数えうる**）。
    """
    skill_dir = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop"
    for script, where in ((PREPARE, "SKILL.md"), (PRECOND, "references/stage-pr.md")):
        skill = (skill_dir / where).read_text(encoding="utf-8")
        source = script.read_text(encoding="utf-8")
        listed = listed_exit_codes(skill, script.name)
        actual = script_exit_codes(source)
        check(f"{script.name}: {where} に一覧が在る", listed is not None)
        check(f"{script.name}: スクリプトの終了コードが読める（数字の無い `exit`・引用や heredoc の中の `exit` が無い）",
              actual is not None)
        check(f"{script.name}: 一覧 {sorted(listed or [])} がスクリプト {sorted(actual or [])} と一致",
              listed == actual)
        span = exit_paragraph_span(skill, script.name)
        if span is None or actual is None:
            continue

        def in_para(fn, span=span) -> str:
            return skill[:span[0]] + fn(skill[span[0]:span[1]]) + skill[span[1]:]

        # --- 変異（壊したのに一致と言えば失格） ---
        top = max(actual)
        removed = in_para(lambda t: t.replace(f"**{top}:", "**削除:", 1))
        check(f"{script.name}: 変異の当て先（{top}）が段落に在る", removed != skill)
        check(f"{script.name}: 一覧から {top} を消すと不一致（#206 の再現）",
              not exit_lists_agree(removed, script.name, source))
        for form in ("exit {n}", "git fetch || exit {n}", "if x; then exit {n}; fi",
                     "foo; exit {n}"):
            added = form.format(n=top + 1)
            check(f"{script.name}: スクリプトに `{added}` を足すと不一致",
                  not exit_lists_agree(skill, script.name, source + f"\n{added}\n"))
        for form in ('exit "$rc"', "exit -1", "exit"):
            check(f"{script.name}: 値の読めない `{form}` を足すと一致と言わない",
                  not exit_lists_agree(skill, script.name, source + f"\n{form}\n"))
        extra = in_para(lambda t: t.replace(
            "**終了コードで分岐する**——",
            f"**終了コードで分岐する**——**{top + 2}: 架空** ／ ", 1))
        check(f"{script.name}: 一覧に無い番号 {top + 2} を書くと不一致",
              not exit_lists_agree(extra, script.name, source))
        renamed = in_para(lambda t: t.replace(
            "**終了コードで分岐する**", "**終了コードで分ける**", 1))
        check(f"{script.name}: 段落が見つからなければ一致と言わない",
              not exit_lists_agree(renamed, script.name, source))
        check(f"{script.name}: コメント中の exit は数えない",
              script_exit_codes(source + f"\n# 例: exit {top + 3}\n") == actual)
        check(f"{script.name}: 行末のコメント中の exit は数えない",
              script_exit_codes(source + f"\ngit fetch  # retry would exit {top + 3}\n")
              == actual)
        # --- 引用と heredoc（2 パス目の `/code-review` の CR2-1・CR2-2） ---
        quoted_hash = f'[ -n "$X" ] || {{ echo "see #206" >&2; exit {top + 1}; }}'
        check(f"{script.name}: 引用の中の `#` の後ろの exit も数える（`{quoted_hash}`）",
              not exit_lists_agree(skill, script.name, source + f"\n{quoted_hash}\n"))
        real_exit = re.compile(rf"^([ \t]*)exit {top}\b", re.M)
        check(f"{script.name}: 変異の当て先（`exit {top}`）がスクリプトに在る",
              real_exit.search(source) is not None)
        for repl in (f"echo 'caller should exit {top}'",
                     f'echo "caller should exit {top}"',
                     f"cat <<EOF\nexit {top}\nEOF",
                     f"cat <<-'EOF'\n\texit {top}\n\tEOF"):
            moved = real_exit.sub(lambda m, r=repl: m.group(1) + r, source, count=1)
            shown = repl.replace("\n", "⏎")
            check(f"{script.name}: 実際の `exit {top}` を `{shown}` に置き換えると不一致",
                  not exit_lists_agree(skill, script.name, moved))
        for tail in ("cat <<EOF\nx\nEOF\nexit {n}", "x=$((1<<2)); exit {n}"):
            added = tail.format(n=top + 1)
            shown = added.replace("\n", "⏎")
            check(f"{script.name}: heredoc の後ろ・`<<` 演算の後ろの `exit` は数える（`{shown}`）",
                  not exit_lists_agree(skill, script.name, source + f"\n{added}\n"))
        # --- 行をまたぐ字句（#243） ---
        for tail in ("x=$((a<<b))\nexit {n}", "(( a<<b ))\nexit {n}",
                     "cat <<-EOF\n\techo x\n\tEOF\nexit {n}", "cat <<< foo\nexit {n}",
                     "echo 'a\nb'\nexit {n}"):
            added = tail.format(n=top + 1)
            shown = added.replace("\n", "⏎")
            check(f"{script.name}: 次の行の `exit` を飲み込まない（`{shown}`）",
                  not exit_lists_agree(skill, script.name, source + f"\n{added}\n"))
        for repl in (f"trap 'exit {top}' EXIT", f'eval "exit {top}"',
                     f'echo "a\nexit {top}\nb"', f"cat <<\\EOF\nexit {top}\nEOF",
                     f'cat <<E"OF"\nexit {top}\nEOF', f"cat <<A <<B\nx\nA\nexit {top}\nB"):
            moved = real_exit.sub(lambda m, r=repl: m.group(1) + r, source, count=1)
            shown = repl.replace("\n", "⏎")
            check(f"{script.name}: 実際の `exit {top}` を `{shown}` に置き換えると不一致",
                  not exit_lists_agree(skill, script.name, moved))


def check_shell_lexing() -> None:
    """**`script_exit_codes` を、#243 の経路 E1〜E10 に直接当てる。**

    **一覧との突き合わせ（`check_exit_code_lists`）だけでは、`None` と「違う集合」を
    区別しない**——**どちらも「不一致」で赤**になるので、**`<<-` が閉じずに以降を飲み込む形**
    （集合が小さくなる）と**正しく閉じる形**を見分けられない（#242 の狭いパスで素通りした変異）。
    **だから値そのものを当てる。**
    """
    cases = [
        ("E1 算術のシフト `$((a<<b))`", "x=$((a<<b))\nexit 8", {0, 8}),
        ("E1 算術のシフト `(( a<<b ))`", "(( a<<b ))\nexit 8", {0, 8}),
        ("E1 数字のシフト", "x=$((1<<2)); exit 8", {0, 8}),
        ("E2 `trap '…' EXIT`", "trap 'exit 7' EXIT\nexit 8", None),
        ("E2 `eval \"…\"`", 'eval "exit 7"\nexit 8', None),
        ("E2 `bash -c '…'`", "bash -c 'exit 7'\nexit 8", None),
        ("E3 複数行の二重引用", 'echo "a\nexit 7\nb"\nexit 8', None),
        ("E3 複数行の単引用", "echo 'a\nexit 7\nb'\nexit 8", None),
        ("E3 `$'…'`", "echo $'a\\nexit 7'\nexit 8", None),
        ("E3 複数行の文字列の後ろ", "echo 'a\nb'\nexit 8", {0, 8}),
        ("E4 `<<\\EOF`", "cat <<\\EOF\nx\nEOF\nexit 8", {0, 8}),
        ("E4 `<<'EOF'`", "cat <<'EOF'\nx\nEOF\nexit 8", {0, 8}),
        ("E4 `<<\"EOF\"`", 'cat <<"EOF"\nx\nEOF\nexit 8', {0, 8}),
        ("E4 `<<E\"OF\"`", 'cat <<E"OF"\nx\nEOF\nexit 8', {0, 8}),
        ("E4 本文の `exit`", "cat <<EOF\nexit 7\nEOF\nexit 8", None),
        ("E5 1 行に 2 つ（2 つ目の本文）", "cat <<A <<B\nx\nA\nexit 9\nB\nexit 8", None),
        ("E5 1 行に 2 つ（両方閉じる）", "cat <<A <<B\nx\nA\ny\nB\nexit 8", {0, 8}),
        ("E6 `<<-` はタブ付きの終端で閉じる", "cat <<-EOF\n\tx\n\tEOF\nexit 8", {0, 8}),
        ("E6 `<<` はタブ付きの行では閉じない", "cat <<EOF\n\tEOF\nexit 7\nEOF\nexit 8", None),
        ("E7 here-string", "cat <<< foo\nexit 8", {0, 8}),
        ("E8 先頭が 0 の番号", "exit 010", {0, 10}),
        ("E9 `$#`", "[ $# -eq 0 ] && exit 8", {0, 8}),
        ("E9 `${v#p}`", "x=${v#p}; exit 8", {0, 8}),
        ("E9 引用の中の `#`", 'echo "see #206"; exit 8', {0, 8}),
        ("E9 語の途中の `#`", "echo a#b; exit 8", {0, 8}),
        ("E10 行頭のコメント", "# exit 9\nexit 8", {0, 8}),
        ("E10 行末のコメント", "git fetch  # exit 9\nexit 8", {0, 8}),
        # 1 パス目の両関門の指摘（計画ファイルの採否の表）。期待値は bash の実測か、
        # 決着済みの方針（引用・heredoc の本文に `exit` があれば `None`・`$(…)` の中は数える）
        ("E4 heredoc の後ろの 2 行以上", "cat <<EOF\nx\nEOF\necho a\nexit 8\nexit 9", {0, 8, 9}),
        ("E12 `\\exit` は組み込みの exit", "false || \\exit 7", {0, 7}),
        ("E12 継続行の後ろの `exit`", "git fetch || \\\nexit 8", {0, 8}),
        ("E13 `((…); …)` はサブシェル", "((cd /); exit 9)", {0, 9}),
        ("E13 `$((…) || …)` はサブシェル", "x=$((cd a && pwd) || exit 9)", {0, 9}),
        ("E13 `(( (a+b) ))` は算術", "(( (a+b) ))\nexit 8", {0, 8}),
        ("E14 `${…}` の中の空白の後ろの `#`", "x=${v// #/}; exit 8", {0, 8}),
        ("E15 引用の中の `\\n` の後ろの `exit`", "printf 'true\\nexit 6\\n' | bash\nexit 8", None),
        ("E15 二重引用の中の `\\n` の後ろの `exit`", 'echo -e "a\\nexit 7"\nexit 8', None),
        ("E16 heredoc の本文の継続行", "cat <<EOF\nfoo \\\nEOF\nexit 7\nEOF\nexit 8", None),
        ("E16 引用した終端語は継続しない", "cat <<'EOF'\nfoo \\\nEOF\nexit 7", {0, 7}),
        ("E17 コメントの中の `${1:?`", "# uses ${1:?usage}\nexit 8", {0, 8}),
        ("E17 heredoc の本文の `${1:?`", "cat <<EOF\n${1:?x}\nEOF\nexit 8", {0, 8}),
        ("E17 `\"${1:?…}\"` は 1", 'n="${1:?usage}"\nexit 8', {0, 1, 8}),
        ("E18 `exit 7+1` は読めない", "exit 7+1", None),
        ("E18 `exit 7;`・`(exit 7)` は 7", "exit 7;\n(exit 7)", {0, 7}),
        # 2 パス目の両関門の指摘（同上）
        ("E2 単引用の中の `\\exit`", "trap 'true; \\exit 7' EXIT\nexit 0", None),
        ("E2 二重引用の中の `\\exit`", 'eval "true; \\exit 7"\nexit 0', None),
        ("E4 `$(` の中の `EOF)` で閉じる", "x=$(cat <<EOF\nbody\nEOF); exit 8", {0, 8}),
        ("E4 素の `(` の中の `EOF)` では閉じない", "(cat <<EOF\nbody\nEOF); exit 7\nEOF\nexit 8", None),
        ("E4 終端語の途中の `\\`⏎", "cat <<EO\\\nF\nbody\nEOF\nexit 8", {0, 8}),
        ("E18 CRLF の `exit 7\\r` は読めない", "exit 7\r\n", None),
    ]
    for name, src, want in cases:
        got = script_exit_codes(src)
        check(f"{name}: {sorted(got) if got is not None else None} == "
              f"{sorted(want) if want is not None else None}", got == want)


def demonstrate_base_rule(base: Path) -> None:
    """**選んだ base の形を、実際に当てて確かめる**（#148 の受入条件）。

    決めた形は **`git merge-base <既定ブランチのリモート追跡参照> HEAD` の SHA に対する
    2 点 diff** ＋ **未追跡は `git status --porcelain`** である。

    **陽性対照を取る（必須の作法）。** 「混ざらない」「見える」だけを並べても、
    **もともと出ない値**と区別がつかない。**だから、採らなかった形で実際に壊れること**を
    併せて見る——**先端の SHA では他人の作業が「削除」として出る**／
    **3 点では未コミットの実装が出ない**。
    **この 2 つは #145 の周では区別できなかった**（当時 tip == merge-base だった）。
    """
    env = make_ahead_clones(base)
    work = env["clones"]["取得済み"]

    # 周を切る（origin/main = B の上）
    wt = work / "wt"
    git(work, "worktree", "add", "-q", str(wt), "-b", "issue/1-x", "origin/main")

    # 実装を 3 つの形で置く
    (wt / "IMPL.md").write_text("impl\n", encoding="utf-8")   # コミット済み
    git(wt, "add", "-A")
    git(wt, "commit", "-qm", "impl")
    (wt / "README.md").write_text("A\nedited\n", encoding="utf-8")  # 未コミット（追跡済み）
    (wt / "NEW.md").write_text("new\n", encoding="utf-8")            # 未追跡

    # **周を切った後に、他人の作業がさらにマージされる**
    seed = env["seed"]
    (seed / "OTHER2.md").write_text("other2\n", encoding="utf-8")
    git(seed, "add", "-A")
    git(seed, "commit", "-qm", "C: 他人の作業（周を切った後）")
    git(seed, "push", "-q", "origin", "main")
    git(work, "fetch", "-q", "origin")

    mb = git(wt, "merge-base", "origin/main", "HEAD").stdout.strip()
    tip = git(wt, "rev-parse", "origin/main").stdout.strip()
    assert mb != tip, "陽性対照が成立していない（tip == merge-base では区別できない）"

    two = git(wt, "diff", "--name-only", mb).stdout.split()
    tip_two = git(wt, "diff", "--name-only", tip).stdout.split()
    # **`mb` を使う。** **`tip` を使うと、点の数と base の 2 つが同時に変わり、
    # 「3 点だから出ない」を分離できない**（`/code-review` の 2 パス目が指摘）。
    three = git(wt, "diff", "--name-only", f"{mb}...HEAD").stdout.split()
    untracked = [l[3:] for l in git(wt, "status", "--porcelain").stdout.splitlines()
                 if l.startswith("??")]

    check("V1 merge-base の 2 点に、他人の作業が混ざらない",
          "OTHER2.md" not in two and "OTHER.md" not in two)
    check("V1 陽性対照: 先端の SHA だと、他人の作業が（削除として）出る",
          "OTHER2.md" in tip_two)
    check("V2 2 点に、未コミットの実装が出る", "README.md" in two)
    check("V2 陽性対照: 3 点だと、未コミットの実装が出ない", "README.md" not in three)
    check("V2 コミット済みの実装も 2 点に出る", "IMPL.md" in two)
    check("V3 未追跡は diff に出ない（2 点でも出ない）", "NEW.md" not in two)
    check("V3 だから status --porcelain を併せて見る", "NEW.md" in untracked)


def check_mutant(name: str, correct: dict, base: Path) -> dict | None:
    """`MUTATIONS`・`STDOUT_MUTATIONS`・`BOUNDARY_MUTATIONS` のその 1 件を当てた写しに `observe()` を回し、**観測が `correct` と違う（殺せる）か**を見る。
    観測を返す（当て先が 1 箇所でない・例外のときは `None`）。"""
    script, needle, replacement = {**MUTATIONS, **STDOUT_MUTATIONS, **BOUNDARY_MUTATIONS}[name]
    source = script.read_text(encoding="utf-8")
    if source.count(needle) != 1:
        check(f"変異を当てる先が 1 箇所ある: {name}", False)
        return None
    d = base / f"mut-{abs(hash(name))}"
    (d / "scripts").mkdir(parents=True)
    for original in (PREPARE, PRECOND):
        body = original.read_text(encoding="utf-8")
        if original == script:
            body = body.replace(needle, replacement, 1)
        (d / "scripts" / original.name).write_text(body, encoding="utf-8")
    try:
        mutated = observe(d / "scripts" / PREPARE.name,
                          d / "scripts" / PRECOND.name, d / "tree")
    except Exception as exc:
        # **例外の型を名前に出す。** **黙って「殺せた」に丸めると、
        # 観測キーの改名・足場の失敗まで緑になる**（`/code-review` の 2 パス目）。
        check(f"変異を殺せる: {name}（例外 {type(exc).__name__}）", True)
        return None
    check(f"変異を殺せる: {name}", mutated != correct)
    return mutated


def parse_args(argv: list[str]) -> tuple[list[str], list[str]]:
    """**狭く回す口**（#668。`test-check-all.py` の `--part`／`--mutant`（#494）と同じ形）。
    `mutation-claim:` の `red` が、主張に関係する部分だけを回すために使う。

        python3 scripts/test-worktree-scripts.py                         # 全部（check-all.py と CI はこれ）
        python3 scripts/test-worktree-scripts.py --mutant <名前>          # 本体そのままと、`MUTATIONS`・`STDOUT_MUTATIONS`・`BOUNDARY_MUTATIONS` の
                                                                         # その 1 件に `observe()` を回し、観測が違う（殺せる）か
        python3 scripts/test-worktree-scripts.py --quote-mutant <名前>    # 本体そのままが引用の試料を通り（陽性対照）、
                                                                         # `QUOTE_MUTATIONS` のその 1 件が空白の試料は通って引用の試料で落ちるか

    **どちらも重ねて渡せる**（渡した全部を当てる）。**知らない名前は断る**（綴り間違いで「何も回さずに緑」にしない）。
    **`--mutant` は `main()` の観測ごとの表明（`correct[...]` を読む行）を回さない**——観測の行を消す変異を主張に当てると、
    その表明が `KeyError` で落ち、主張と無関係な理由で赤になる（#668。417 行の主張がそうだった）。
    **代わりに陽性対照として、本体そのままの観測で「新規で作れる（rc=0）」と「2 回目は断る（rc=3）」を見る**——
    足場が壊れて全部の観測が同じ形に落ちると、変異も「違わない」になり、主張が理由なく確認されうる。
    **狭めた回は、全部を回す回の代わりにならない**——`check-all.py` と CI は引数なしで全部を回す。"""
    mutants: list[str] = []
    quotes: list[str] = []
    it = iter(argv)
    for arg in it:
        if arg == "--mutant":
            name = next(it, None)
            if name not in MUTATIONS and name not in STDOUT_MUTATIONS and name not in BOUNDARY_MUTATIONS:
                raise SystemExit(f"--mutant に知らない名前: {name}")
            if name not in mutants:   # **重ねて同じ名前を渡しても 1 度だけ当てる**——2 度目は同じ一時ディレクトリを作ろうとして落ちていた（#668）
                mutants.append(name)
        elif arg == "--quote-mutant":
            name = next(it, None)
            if name not in QUOTE_MUTATIONS:
                raise SystemExit(f"--quote-mutant に知らない名前: {name}")
            if name not in quotes:
                quotes.append(name)
        else:
            raise SystemExit(f"知らない引数: {arg}")
    return mutants, quotes


def run_narrow(mutants: list[str], quotes: list[str]) -> int:
    """`--mutant`・`--quote-mutant` の回（`parse_args`）。"""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        if mutants:
            correct = observe(PREPARE, PRECOND, base / "correct")
            print("陽性対照（本体そのまま）")
            check("本体そのままで新規に作れる（rc=0）", correct.get("新規で作れる") == 0)
            check("本体そのままで 2 回目は断る（rc=3）", correct.get("2 回目は断る") == 3)
            print("\n変異（壊したのに観測が同じなら失格）")
            for name in mutants:
                check_mutant(name, correct, base)
        if quotes:
            print("cd の例の引用を中身で壊す変異（陽性対照つき）")
            check("陽性対照: 本体そのままは引用の試料を通る",
                  _quoted_cd_example_runs(PREPARE, base / "quoted"))
            check_quote_mutations(base / "quote-mut", only=quotes)
    return report()


def report() -> int:
    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("worktree スクリプトのテスト: すべて合格")
    return 0


def main(argv: list[str] | None = None) -> int:
    mutants, quotes = parse_args(sys.argv[1:] if argv is None else argv)
    if mutants or quotes:
        return run_narrow(mutants, quotes)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        correct = observe(PREPARE, PRECOND, base / "correct")

        print("prepare-worktree.sh")
        check("新規の周では作れる（rc=0）", correct["新規で作れる"] == 0)
        check("同じ番号が在れば断る（rc=3）", correct["2 回目は断る"] == 3)
        check("数字以外の番号を断る（rc=2）", correct["数字以外は断る"] == 2)
        check("規約どおりの場所に作る", correct["作られた場所"])
        check("規約どおりの名前で切る", correct["切られたブランチ"] == "issue/42-sample")
        check("確認の材料（ブランチ名と起点）を出力する", correct["確認の材料が出ている"])
        check("案内の直後に、cruise の子は EnterWorktree を呼ばず作ったパスを cwd にすると出す（#502）",
              correct["cruise の子の例外が案内の直後にある"])
        check("3 で終わるとき、見出しの下に一覧がある——どちらも標準エラーに出て、標準出力に見出しは出ない（#544）",
              correct["3 の見出しの下に一覧がある（標準エラー）"])
        check("3 で断るとき、標準出力には何も出さない——「作ろうとしているもの」も出ない（#560）",
              correct["3 の標準出力が空"])
        check("名指しの base が解決しない（7）で断るときも、標準出力には何も出さない（#668）",
              correct["7 の標準出力が空"])
        check("取り直したあとで 7 で断るときも、標準出力には何も出さない（#668）",
              correct["7（取り直しの後）: rc"] == 7 and correct["7（取り直しの後）: 標準出力が空"])
        check("root を解決できない（5）・既存を見られない（6）で断るときも、標準出力には何も出さない（#668）",
              correct["5 の標準出力が空"] and correct["6 の標準出力が空"])
        # **作るとき（0）の標準出力は、全部の行を経路ごとの期待値と比べる**（#560・#668）——冒頭の 3 行
        # （メインの作業ツリー・作ろうとしているもの・空行）は照合の前に出していたときと同じで、経路で変わるのは
        # `start-point:` の行だけ。**冒頭だけを比べていたときは、後ろの行に足す変異が素通りした**（CR2-2）。
        for key, label, number, slug, start_point in STDOUT_0_PATHS:
            check(f"作るとき（0）の標準出力は全部の行が期待どおり——{label}（#560・#668）",
                  correct[f"{key}0 の標準出力（全体）"] == expected_stdout_0(number, slug, start_point))
        check("3 の試料は一致が複数ある（worktree もブランチも 2 行以上。#558）",
              min(correct["3 の一覧の行数（worktree, ブランチ）"]) >= 2)
        check("3 で終わるとき、一覧のどの行にも同じ字下げが付く（#558）",
              correct["3 の一覧のどの行も同じ字下げ"])
        check("番号 83 で入場するとき、issue/831-foo・spec/83-x・spec/issue/83-x・origin/issue/831-bar・"
              "origin/spec/issue/83-y・issue-831 の worktree があっても 3 で止まらず作る（#1504）",
              correct["境界: 別の番号・別の枝だけなら作れる rc"] == 0
              and correct["境界: 別の番号・別の枝だけなら issue/83 を切る"] == "issue/83-boundary")
        check("同じ番号のリモート追跡参照（origin/issue/83-remote）だけでも断り、一覧に出す（#1504。陽性対照）",
              correct["境界: 同じ番号のリモート追跡参照だけでも断る rc"] == 3
              and correct["境界: リモート追跡参照を一覧に出す"])
        check("名前に / を含むリモート（my/fork）の my/fork/issue/83-x だけでも断り、一覧に出す（#1504 の /code-review 1 パス目）",
              correct["境界: 名前に / を含むリモートの同じ番号でも断る rc"] == 3
              and correct["境界: 名前に / を含むリモートの参照を一覧に出す"])
        check("設定に無いリモートの gone/fork/issue/83-x だけでも断る（#1504 の Verifier 2 パス目）",
              correct["境界: 設定に無いリモートの同じ番号でも断る rc"] == 3)
        check("リモートの名前（git remote）を見られなければ作らずに 6（#1504 の /code-review 2 パス目）",
              correct["境界: リモートの名前を見られなければ断る rc"] == 6)
        check("ディレクトリの名前が issue-83-… の worktree だけでも断り、一覧に出す（#1504。陽性対照）",
              correct["境界: 同じ番号で始まる worktree だけでも断る rc"] == 3
              and correct["境界: worktree を一覧に出す"])
        check("空白を含むパスでも、例外の行の cd の例がそのまま通る（#502）",
              correct["空白を含むパスでも cd の例が通る"])
        # **`observe()` の外で見る**——`MUTATIONS` の変異でこの試料にしか殺せないものは無いので、観測ごとには回さない（#449）。
        check("'・$・\"・バッククォート・\\ を含むパスでも、例外の行の cd の例がそのまま通る（#543・#576）",
              _quoted_cd_example_runs(PREPARE, base / "quoted"))
        check("別の worktree から走らせても入れ子で生えない", correct["入れ子で生えていない"])
        check("別の worktree から走らせても規約の場所に作る",
              correct["別 worktree からでも規約の場所"])

        print("\nprepare-worktree.sh — 周の base（#148）")
        check("origin が進んでいれば、新しい側の上に切る（手元が未取得でも）",
              correct["進んだ origin（未取得）: 切った先"] == "B（新しい）")
        check("手元が取得済みでも、新しい側の上に切る",
              correct["進んだ origin（取得済み）: 切った先"] == "B（新しい）")
        check("切った先に他人の作業が入っている（= 古い原本の上で進んでいない）",
              correct["進んだ origin（未取得）: 他人の作業が在る"] is True)
        check("origin が無ければ、HEAD から切ったことを言う",
              correct["origin が無いことを黙らない"])
        check("start-point を出力する", correct["start-point を出力する"])
        check("関門に渡す base を完全な SHA で出す", correct["base を完全な SHA で出す"])
        check("切ったブランチに upstream を付けない（指摘 1）",
              correct["upstream が付いていない"] is True)
        check("まだ取れていない参照を名指ししても、取り直して解決する（2 パス目の指摘 1）",
              correct["まだ取れていない参照: 切った先"] == "sibling")
        check("名指しの base が解決しなければ断る（rc=7。2 パス目の指摘 2）",
              correct["名指しが解決しない: rc"] == 7)
        check("名指しの base が解決しなければ何も作らない",
              correct["名指しが解決しなければ作らない"])
        check("壊れた origin/HEAD でも作れる（指摘 2）",
              correct["壊れた origin/HEAD: rc"] == 0 and correct["壊れた origin/HEAD: 作れた"])
        check("壊れた origin/HEAD であることを黙らない",
              correct["壊れた origin/HEAD: 黙らない"])

        print("\ncheck-pr-preconditions.sh")
        check("worktree でブランチも一致なら通す（rc=0）", correct["前提条件: 一致"] == 0)
        check("ブランチが違えば止める（rc=2）", correct["前提条件: 不一致"] == 2)
        check("メインの作業ツリーなら止める（rc=1）", correct["前提条件: メイン"] == 1)
        check("detached を見分ける（rc=3）", correct["前提条件: detached"] == 3)
        check("メインの**サブディレクトリ**でも止める（rc=1）",
              correct["前提条件: メインのサブディレクトリ"] == 1)
        check("判定できなければ「メインにいる」とは答えない（rc=4）",
              correct["前提条件: git 無し"] == 4)
        check("入場も、見られなければ作らない（rc=5）", correct["入場: git 無し"] == 5)
        check("既存の一覧だけ取れない木では rc=6", correct["入場: 既存を見られない rc"] == 6)
        check("既存を見られなければ何も作らない",
              correct["入場: 既存を見られなければ作らない"])
        check("入場は、見られなければ何も作らない", correct["入場: git 無しでも作らない"])
        check("サブディレクトリから作ってもリポジトリの中",
              correct["サブから作った場所がリポジトリの中"])
        check("サブディレクトリから作ってもリポジトリの外に作らない",
              correct["サブから作ってもリポジトリの外に作らない"])

        print("\n変異テスト（壊したのに緑なら失格）")
        mutant_obs: dict[str, dict] = {}
        for name in {**MUTATIONS, **STDOUT_MUTATIONS, **BOUNDARY_MUTATIONS}:
            mutated = check_mutant(name, correct, base)
            if mutated is not None:
                mutant_obs[name] = mutated

        # **2 つの変異が互いに区別できるか**（`/code-review` の指摘 9）。
        # **docstring は「見分けるために 2 つ目のクローンを置いた」と主張していたのに、
        # 検査は `correct` としか比べていなかった**——**主張に対応する検査が無かった。**
        print("\n2 つの変異が互いに区別できるか（「取得済み」の場面が要る理由）")
        a = mutant_obs.get("start-point を渡さない")
        b = mutant_obs.get("切る前に取り直さない")
        if a is None or b is None:
            check("2 変異の観測が取れている", False)
        else:
            k_stale = "進んだ origin（未取得）: 切った先"
            k_fresh = "進んだ origin（取得済み）: 切った先"
            check("「未取得」だけでは 2 変異を区別できない（だから 2 つ目を置いている）",
                  a[k_stale] == b[k_stale])
            check("「取得済み」を足すと 2 変異が区別できる", a[k_fresh] != b[k_fresh])

        print("\ncd の例の引用を中身で壊す変異（#543。陽性対照つき）")
        check_quote_mutations(base / "quote-mut")

        print("\n渡す形そのもの（規定が壊れたら赤くなるか）")
        check_norm_shape()

        print("\nSKILL.md の終了コード一覧がスクリプトと一致するか（#206）")
        check_exit_code_lists()

        print("\n終了コードを集める字句解析（#243）")
        check_shell_lexing()

        print("\n断る周でネットワークに出ないか")
        check_no_network_on_reject(base / "reject")

        print("\n「守る」の行数と変異の数が、スクリプトごとに等しいか（手で数えない。#595）")
        check_promise_counts()

        print("\n選んだ base の形を、実際に当てて確かめる（#148。陽性対照つき）")
        demonstrate_base_rule(base / "rule")

        print("\n実環境を対象にしない歯止め")
        try:
            assert_not_real_repo(REAL_REPO)
        except AssertionError:
            check("実リポジトリを対象にすると落ちる", True)
        else:
            check("実リポジトリを対象にすると落ちる", False)

    return report()


if __name__ == "__main__":
    raise SystemExit(main())
