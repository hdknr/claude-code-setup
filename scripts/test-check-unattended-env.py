#!/usr/bin/env python3
"""`check-unattended-env.py` の回帰テスト。

    python3 scripts/test-check-unattended-env.py
    python3 scripts/test-check-unattended-env.py --jobs 1   # 変異を 1 つずつ当てる（check-all.py --jobs 1 が渡す）
    python3 scripts/test-check-unattended-env.py --check-pool   # 受けた --jobs を変異のプールが使うかだけを見る（#761）

**本体はプラグインの中にある**（`plugins/dev-loop/skills/dev-loop/scripts/`）——
`test-find-cycle.py` と同じ形で、**`dev-loop` はどのリポジトリでも使えるスキル**なので。

**このテストは実環境を読まない・書かない。** 毎回テンポラリに偽の `HOME` とプロジェクトを作り、
`pmset`・`ps` は `PATH` の先頭に置いた偽物で答える（`assert_not_real_home` が担保する）。
**実 `HOME` を読むと、利用者の設定でテストの結果が変わる**——通っても何の証明にもならない。

**変異テストを含む。** 本体の docstring の「守る」の各行に変異を 1 つ以上当て、
**壊したのに緑のままなら失格**とする。**変異の前に、元の本体で全部緑であること（陽性対照）を見る。**
"""
import argparse
import builtins
import concurrent.futures
import contextlib
import importlib.util
import io
import json
import multiprocessing
import shutil
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPT = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "check-unattended-env.py"
COMMANDS = ("git push", "gh pr merge")
FAKE_TOKEN = "fake-token-not-real-584"  # 本物のトークンではない。出力に出ないことを見る印
SESSION_ENV = {"CLAUDECODE": "1", "CLAUDE_CODE_OAUTH_TOKEN": FAKE_TOKEN}  # 長期トークンで起動したセッション

failures: list[str] = []


def load(script: Path = SCRIPT):
    spec = importlib.util.spec_from_file_location(f"cue_{id(script)}", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def assert_not_real_home(path: Path) -> None:
    resolved = path.resolve()
    assert resolved != Path.home().resolve(), "テストが実 HOME を対象にしている"
    assert resolved.is_relative_to(Path(tempfile.gettempdir()).resolve()), "対象がテンポラリの外"


def check(name: str, cond: bool, sink: list) -> None:
    if not cond:
        sink.append(name)


class Env:
    """偽の HOME・プロジェクト・`pmset`・`ps`。"""

    def __init__(self, base: Path):
        self.home = base / "home"
        self.project = base / "project"
        self.bin = base / "bin"
        for d in (self.home / ".claude", self.project / ".claude", self.bin):
            d.mkdir(parents=True, exist_ok=True)
        assert_not_real_home(self.home)
        self.sleep(0)
        self.parent_env = None
        self.processes(["/usr/bin/caffeinate -i -t 300"])

    def write(self, path: Path, data) -> Path:
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return path

    def user(self, data):
        return self.write(self.home / ".claude" / "settings.json", data)

    def project_settings(self, data):
        return self.write(self.project / ".claude" / "settings.json", data)

    def local(self, data):
        return self.write(self.project / ".claude" / "settings.local.json", data)

    def global_config(self, data):
        return self.write(self.home / ".claude.json", data)

    def fake(self, name, body):
        p = self.bin / name
        p.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        p.chmod(0o755)

    def sleep(self, minutes, fail=False):
        if fail:
            self.fake("pmset", "exit 1\n")
            return
        self.fake("pmset", f"""case "$2" in
custom) printf 'Battery Power:\\n sleep                1\\nAC Power:\\n sleep                {minutes}\\n' ;;
batt) printf "Now drawing from 'AC Power'\\n" ;;
esac
""")

    def claude_parent(self, env_words):
        """このプロセスの親（`os.getppid()`）を、環境に `env_words` を持つ偽の `claude` にする。
        本番の経路（`main` → `launcher_auth_names()`）を、本物のプロセスを読まずに当てる（#584）。"""
        self.parent_env = env_words
        self.processes(self.lines)

    def processes(self, lines):
        self.lines = lines
        text = "\\n".join(lines)
        parent = ""
        if self.parent_env is not None:
            ppid = os.getppid()
            parent = (f"*\"eww -o command= -p {ppid}\") printf '/Users/x/.local/bin/claude --session-id pp {self.parent_env}\\n' ;;\n"
                      f"*\"ww -o command= -p {ppid}\") printf '/Users/x/.local/bin/claude --session-id pp\\n' ;;\n"
                      f"*\"-p {ppid}\") printf '    1 /Users/x/.local/bin/claude --session-id pp\\n' ;;\n")
        # 認証（#584）: 起動した claude の環境。eww（環境つき）の形を、引数だけの ww の形・祖先を辿る形より先に置く。
        # pid は末尾で照合する（`-p 910"`）——前方一致だと、本物の親の pid（`os.getppid()`。例: 91012）が試料の pid に当たる
        self.fake("ps", f"""case "$*" in
{parent}*"eww -o command= -p 900") printf '/Users/x/.local/bin/claude --session-id t PATH=/bin HOME=/h CLAUDE_CODE_OAUTH_TOKEN={FAKE_TOKEN}\\n' ;;
*"ww -o command= -p 900") printf '/Users/x/.local/bin/claude --session-id t\\n' ;;
*"-p 900") printf '  400 /Users/x/.local/bin/claude --session-id t\\n' ;;
*"-p 950") printf '  900 /bin/zsh -c x\\n' ;;
*"eww -o command= -p 970") printf '/Users/x/.local/bin/claude -p inner PATH=/bin HOME=/h\\n' ;;
*"ww -o command= -p 970") printf '/Users/x/.local/bin/claude -p inner\\n' ;;
*"-p 970") printf '  900 /Users/x/.local/bin/claude -p inner\\n' ;;
*"-p 975") printf '  970 /bin/zsh -c x\\n' ;;
*"eww -o command= -p 910") printf '/Users/x/.local/bin/claude --session-id n PATH=/bin HOME=/h CLAUDE_CODE_OAUTH_TOKEN= OTHER=1\\n' ;;
*"ww -o command= -p 910") printf '/Users/x/.local/bin/claude --session-id n\\n' ;;
*"-p 910") printf '  400 /Users/x/.local/bin/claude --session-id n\\n' ;;
*"eww -o command= -p 911") printf '/Users/x/.local/bin/claude --session-id k PATH=/bin HOME=/h ANTHROPIC_API_KEY=fake-key-584 CLAUDE_CODE_OAUTH_TOKEN={FAKE_TOKEN}\\n' ;;
*"ww -o command= -p 911") printf '/Users/x/.local/bin/claude --session-id k\\n' ;;
*"-p 911") printf '  400 /Users/x/.local/bin/claude --session-id k\\n' ;;
*"eww -o command= -p 920") printf '/Users/x/.local/bin/claude --session-id h\\n' ;;
*"ww -o command= -p 920") printf '/Users/x/.local/bin/claude --session-id h\\n' ;;
*"-p 920") printf '  400 /Users/x/.local/bin/claude --session-id h\\n' ;;
*"eww -o command= -p 930") printf '/p/claude x PATH=/bin HOME=/h CLAUDE_CODE_OAUTH_TOKEN={FAKE_TOKEN}\\n' ;;
*"ww -o command= -p 930") printf '/o/claude x\\n' ;;
*"eww -o command= -p 960") printf '/Users/x/.local/bin/claude f PATH=/bin HOME=/h CLAUDE_CODE_OAUTH_TOKEN={FAKE_TOKEN}\\n'; exit 1 ;;
*"ww -o command= -p 960") printf '/Users/x/.local/bin/claude f\\n' ;;
*"-p 960") printf '  400 /Users/x/.local/bin/claude f\\n' ;;
*"-p 930") printf '  400 /Users/x/.local/bin/claude --session-id e\\n' ;;
*"eww -o command= -p 940") printf '/Users/x/.local/bin/claude -p CLAUDE_CODE_OAUTH_TOKEN=arg PATH=/bin HOME=/h\\n' ;;
*"ww -o command= -p 940") printf '/Users/x/.local/bin/claude -p CLAUDE_CODE_OAUTH_TOKEN=arg\\n' ;;
*"-p 940") printf '  400 /Users/x/.local/bin/claude -p CLAUDE_CODE_OAUTH_TOKEN=arg\\n' ;;
*"eww -o command= -p 810") printf 'claude bg-spare --bg-spare /tmp/claim.sock PATH=/bin HOME=/h CLAUDE_CODE_OAUTH_TOKEN={FAKE_TOKEN}\\n' ;;
*"ww -o command= -p 810") printf 'claude bg-spare --bg-spare /tmp/claim.sock\\n' ;;
*-axo*) printf '{text}\\n' ;;
*"-p 500") printf '  400 /Users/x/.local/bin/claude --session-id s --settings /tmp/flag.json\\n' ;;
*"-p 400") printf '    1 /sbin/launchd\\n' ;;
*"-p 600") printf '    1 /opt/claude --settings=/tmp/eq.json -p\\n' ;;
*"-p 700") printf '  500 /Users/x/.local/bin/claude --session-id inner\\n' ;;
*"-p 800") printf '  400 /Users/x/.local/share/claude/versions/2.1.310 --session-id v --settings /tmp/v.json\\n' ;;
*"-p 810") printf '  400 claude bg-spare --bg-spare /tmp/claim.sock\\n' ;;
*) exit 1 ;;
esac
""")

    def all_good(self):
        """要対処の無い状態。ここから 1 つずつ崩す。"""
        self.user({"permissions": {"allow": ["Bash(git push:*)", "Bash(gh pr merge *)"]},
                   "autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "10m"})
        self.global_config({"agentPushNotifEnabled": True, "inputNeededNotifEnabled": True})
        return self


PATH_READS = ("read_text", "read_bytes", "open", "stat", "exists", "is_file", "is_dir", "iterdir", "glob", "rglob")
READ_ENTRIES = ([(Path, n) for n in PATH_READS]
                + [(builtins, "open"), (subprocess, "run"), (subprocess, "Popen")])


@contextlib.contextmanager
def recording_reads():
    """OS への読む入口を呼ばれた順に記録する（呼び出しはそのまま通す）。

    **関数名ではなく OS への入口で見る**——本体の読む入口は道具関数に散っており
    （`read_json`・`run`・`managed_dropins`・`global_config_path`）、関数名でフックすると
    入口を足すたびに素通りする（#424 の N2: `check_notifications` を呼ぶ変異が素通りした）。
    **記録するのは `READ_ENTRIES` だけで、ほかは素通りする**——`Path` の他のメソッド（`resolve` など。
    3.14 では `lstat`・`is_symlink` も `stat` を経由しない）・`os` の直呼び（`os.stat`・`os.listdir`・
    `os.scandir`・`os.lstat`・`os.path.*`・`os.open`・`os.system`）・`io.open`・import 時に束ねた名前
    （`from subprocess import run`）・環境変数の読み取り。本体は `--push-result` の分岐でどれも使っていない
    （環境変数は全点検の側で読む）。
    **`os.stat`・`os.path.*` を差し替えないのは、argparse が gettext 経由で `os.stat` を呼ぶから**——記録が本体の読みでなくなる。
    **ほかの `os` の直呼びと `io.open` は、差し替えても `--push-result` の記録は汚れない（#424 の 2 パス目で測った）が、
    足していないだけである**——だから 3.14 の `lstat`・`is_symlink` を呼ぶ変異は、ローカル（3.14）では素通りする
    （CI の 3.12 では `stat` を経由するので捕まる）。
    **記録名には持ち主を付ける**（`Path.open` と `builtins.open` を分ける）——同じ名前だと、陽性対照の
    「`Path` の読みを拾う」が `builtins.open` だけで満たされ、`Path` の差し替えが死んでいても緑になる。
    **記録器が効いていることは、使う側が陽性対照で見る。**"""
    reads: list[str] = []
    originals = [(owner, name, getattr(owner, name)) for owner, name in READ_ENTRIES]

    def wrap(name, f):
        def recorded(*a, **k):
            reads.append(name)
            return f(*a, **k)
        return recorded

    for owner, name, f in originals:
        setattr(owner, name, wrap(f"{owner.__name__}.{name}", f))
    try:
        yield reads
    finally:
        for owner, name, f in originals:
            setattr(owner, name, f)


@contextlib.contextmanager
def scenario(mod_path: Path):
    with tempfile.TemporaryDirectory() as tmp:
        env = Env(Path(tmp))
        old = os.environ["PATH"]
        os.environ["PATH"] = f"{env.bin}{os.pathsep}{old}"
        try:
            yield env
        finally:
            os.environ["PATH"] = old


def no_ancestor_token():
    """起動した claude の環境に認証の変数が無い（#584）。既定でこれを渡す——本物の祖先のプロセスを読まない。"""
    return frozenset(), None


def run(mod, env, flag=None, managed=None, platform="darwin", environ=None, flag_note=None, ancestor=no_ancestor_token):
    # environ は既定で空——実環境の CLAUDE_CONFIG_DIR を読むと、実 HOME の外の利用者の設定を読む
    stack, items = mod.gather(env.project, COMMANDS, flag, managed, env.home, platform, flag_note,
                              env=environ if environ is not None else dict(SESSION_ENV), ancestor=ancestor)
    buf = io.StringIO()
    code = mod.report(stack, items, out=buf)
    return code, items, buf.getvalue()


def run_cruise(mod, env, present=True, cwd=None, environ=None, ancestor=no_ancestor_token):
    stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None,
                              env=environ if environ is not None else dict(SESSION_ENV),
                              cruise=True, present=present, cwd=cwd, ancestor=ancestor)
    buf = io.StringIO()
    code = mod.report(stack, items, out=buf)
    return code, items, buf.getvalue()


def git(cwd: Path, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   cwd=cwd, check=True, capture_output=True)


MARKED = "利用者の確認（再開時・2026-10-28T23:56:17Z、配布を見せて確かめた）"


def row(number, state, deps=(), pr="", note="", group=""):
    return {"number": number, "title": "", "deps": list(deps), "state": state, "pr": pr, "branch": "", "worktree": "",
            "agent": "", "base": "", "note": note, "decisions": "", "origin": "", "group": group, "updated": "x"}


def cruise_ledger(env, rows, merge="関門を通ればマージ", source="利用者の確認（起動時・2026-10-27T09:07:27Z）",
                  user_ops=None, name="issue-1", decision=None):
    """一時のリポジトリ（env.project）に台帳を書く。**実際の台帳は読まない・書かない。**
    `decision` は確かめた線の `マージ前の判断` の値（None なら書かない。#1242）。"""
    if not (env.project / ".git").exists():
        git(env.project, "init", "-q")
    data = {"format": 1, "name": name, "issues": rows}
    if merge is not None or decision is not None:
        values = {"マージ": merge} if merge is not None else {}
        if decision is not None:
            values["マージ前の判断"] = decision
        data["lines"] = {"values": values, "source": source, "updated": "x"}
    if user_ops:
        data["user_ops"] = {"commands": list(user_ops), "source": "利用者の確認", "updated": "x"}
    plans = env.project / ".claude" / "plans"
    plans.mkdir(parents=True, exist_ok=True)
    assert_not_real_home(plans)
    return env.write(plans / f"cruise-{name}.json", data)


def fake_gh(env, prs):
    """`gh pr view <番号> --json …` に、番号ごとの JSON（None なら失敗）で答える偽物。"""
    cases = "".join(f"{n}) printf '%s' '{json.dumps(v)}' ;;\n" if v is not None else f"{n}) exit 1 ;;\n"
                    for n, v in prs.items())
    env.fake("gh", f'case "$3" in\n{cases}*) exit 1 ;;\nesac\n')


def pr_json(state="OPEN", mergeable="MERGEABLE", files=()):
    return {"state": state, "mergeable": mergeable, "files": [{"path": f} for f in files]}


def run_reach(mod, env, present=False, name="issue-1"):
    stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None,
                              env=dict(SESSION_ENV), cruise=True, present=present, cwd=env.project, ledger=name)
    return [it for it in items if it[1].startswith(("到達", "マージの線", "マージ前の判断の線"))]


def detail_of(items, label_part):
    return " / ".join(d for _s, label, d, _f in items if label_part in label)


def fix_of(items, label_part):
    return " / ".join(f for _s, label, _d, f in items if label_part in label)


def status_of(items, label_part):
    return [s for s, label, *_ in items if label_part in label]


class _Killed(BaseException):
    """変異を当てた本体で、最初の表明が落ちた（#494）。

    **`Exception` の子にしない**（#687）——シナリオの途中に `except Exception` が 1 つでも入ると、そこで飲まれて
    「最初の失敗で止める」が止まらず、飲んだ先の振る舞いしだいでは落ちた表明が `bad` に残らない。受けるのは作業者の `_mutant_killed` の `except _Killed` だけである。
    **いまのシナリオの経路に `except Exception` は無い**——だからこれは将来への備えで、`main` の冒頭の表明が、親を `BaseException` のほかに替えると（`Exception`・`KeyboardInterrupt` の子など）赤にする（#749）。
    """


class _FirstFailure(list):
    """**最初の失敗で止める受け皿**（#494）。変異で知りたいのは「どれか 1 つでも落ちるか」だけなので、
    1 つ落ちたら残りのシナリオを回さない。**陽性対照（元の本体）には使わない**——そこでは落ちた表明を全部名指しする。"""

    def append(self, name: str) -> None:
        super().append(name)
        raise _Killed(name)


def suite(script: Path, first_failure: bool = False) -> list[str]:
    """全シナリオ。失敗した名前を返す。`first_failure` なら最初の失敗で `_Killed` を投げて止める。"""
    mod = load(script)
    bad: list[str] = _FirstFailure() if first_failure else []

    # 陽性の基準: 全部良い → 0、人が見るは 3 件出る
    with scenario(script) as env:
        env.all_good()
        code, items, out = run(mod, env)
        check("全部良ければ 0", code == 0, bad)
        check("人が見るを毎回出す", sum(1 for s, *_ in items if s == mod.HUMAN) == 3, bad)
        check("人が見るは出力にも出る", "[人が見る] モバイルの登録" in out, bad)

    # 認証（#584）: 長期トークン／8 時間のトークン／先に使われる認証／判定できない。値は出さない
    with scenario(script) as env:
        env.all_good()
        code, items, out = run(mod, env)
        check("認証: 長期トークンは良い", status_of(items, "認証") == [mod.GOOD], bad)
        check("認証: 長期トークンでは使えない機能と表を添える",
              "Remote Control" in fix_of(items, "認証") and mod.TOKEN_PAGE in fix_of(items, "認証"), bad)
        check("認証: トークンの値を出さない", FAKE_TOKEN not in out, bad)
        code, items, out = run(mod, env, environ={"CLAUDECODE": "1"})
        check("認証: どれも無ければ 8 時間のトークンで要対処", status_of(items, "認証") == [mod.ACTION]
              and "8 時間" in detail_of(items, "認証") and code == 1, bad)
        check("認証: 直し方に起動口の絶対パスと、登録してから起動する 1 本のコマンド（#1287）", str(mod.LAUNCHER) in fix_of(items, "認証")
              and mod.LAUNCHER.is_absolute() and '"/dev-loop:cruise <親> [--absent]"' in fix_of(items, "認証")
              and "登録してから起動する" in fix_of(items, "認証") and "--install-launcher" in fix_of(items, "認証")
              and "別の端末で" not in fix_of(items, "認証") and "--store-token" in fix_of(items, "認証"), bad)
        check("認証: 起動口は本体と同じ場所の実在するファイル",
              (SCRIPT.parent / mod.LAUNCHER.name).is_file(), bad)
        _, items, _ = run(mod, env, environ={"CLAUDECODE": "1", "CLAUDE_CODE_OAUTH_TOKEN": "  "})
        check("認証: 空白だけのトークンは長期トークンではない", status_of(items, "認証") == [mod.ACTION], bad)
        _, items, _ = run(mod, env, environ={"CLAUDE_CODE_OAUTH_TOKEN": FAKE_TOKEN})
        check("認証: セッションの外は判定できない", status_of(items, "認証") == [mod.UNKNOWN], bad)
        _, items, _ = run(mod, env, environ={**SESSION_ENV, "CLAUDECODE": "0"})
        check("認証: CLAUDECODE が 1 でなければ判定できない", status_of(items, "認証") == [mod.UNKNOWN], bad)
        for extra, want, name in (({"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}, mod.UNKNOWN, "消去が真"),
                                  ({"GITHUB_ACTIONS": "true"}, mod.UNKNOWN, "GITHUB_ACTIONS が真"),
                                  ({"GITHUB_ACTIONS": "true", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "0"}, mod.GOOD,
                                   "GITHUB_ACTIONS が真でも消去が偽"),
                                  ({"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "off"}, mod.GOOD, "消去が偽")):
            _, items, _ = run(mod, env, environ={**SESSION_ENV, **extra})
            check(f"認証: {name}", status_of(items, "認証") == [want], bad)
        for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
            _, items, out = run(mod, env, environ={**SESSION_ENV, name: "fake-key-584"})
            check(f"認証: {name} があれば人が見る", status_of(items, "認証") == [mod.HUMAN]
                  and name in detail_of(items, "認証"), bad)
            check(f"認証: {name} の値を出さない", "fake-key-584" not in out and FAKE_TOKEN not in out, bad)
        _, items, _ = run(mod, env, environ={**SESSION_ENV, "ANTHROPIC_API_KEY": " "})
        check("認証: 空白だけの API キーは数えない", status_of(items, "認証") == [mod.GOOD], bad)
        env.user({"apiKeyHelper": "/bin/echo", "permissions": {"allow": ["Bash(git push:*)", "Bash(gh pr merge *)"]}})
        _, items, _ = run(mod, env)
        check("認証: apiKeyHelper があれば人が見る", status_of(items, "認証") == [mod.HUMAN]
              and "apiKeyHelper（user）" in detail_of(items, "認証"), bad)
    with scenario(script) as env:
        env.all_good()
        env.local("{ broken")
        _, items, _ = run(mod, env)
        check("認証: apiKeyHelper を読めない層があれば判定できない", status_of(items, "認証") == [mod.UNKNOWN], bad)
    with scenario(script) as env:
        env.all_good()
        _, items, _ = run_cruise(mod, env, present=True, environ={"CLAUDECODE": "1"})
        check("認証: 居る cruise でも出し、8 時間のトークンは人が見る", status_of(items, "認証") == [mod.HUMAN]
              and "--store-token" in fix_of(items, "認証"), bad)
        _, items, _ = run_cruise(mod, env, present=True)
        check("認証: 居る cruise でも長期トークンは良い", status_of(items, "認証") == [mod.GOOD], bad)

    # 認証（#584 の続き）: この Bash の環境に長期トークンが無くても、起動した claude（最寄りの祖先）の環境を見る。
    # 祖先は偽の ps で答える——本物のプロセス・本物のトークンには届かない
    with scenario(script) as env:
        env.all_good()
        login = {"CLAUDECODE": "1"}  # Claude Code 2.1.316 の Bash の環境: CLAUDE_CODE_OAUTH_TOKEN が外されている

        def via(pid):
            return lambda: mod.launcher_auth_names(pid)

        names, why = mod.launcher_auth_names(950)
        check("認証（祖先）: 親の zsh を越えて最寄りの claude の環境の名前を返す",
              names == frozenset({"CLAUDE_CODE_OAUTH_TOKEN"}) and why is None, bad)
        check("認証（祖先）: 返すのは名前だけで値を含まない",
              all(FAKE_TOKEN not in n for n in (names or ())), bad)
        code, items, out = run(mod, env, environ=login, ancestor=via(950))
        check("認証（祖先）: Bash の環境に無くても祖先の claude にあれば長期トークン",
              status_of(items, "認証") == [mod.GOOD] and "起動した claude の環境" in detail_of(items, "認証")
              and "Remote Control" in fix_of(items, "認証") and code == 0, bad)
        check("認証（祖先）: 祖先の環境のトークンの値を出さない", FAKE_TOKEN not in out, bad)
        _, items, _ = run_cruise(mod, env, present=True, environ=login, ancestor=via(950))
        check("認証（祖先）: 居る cruise でも祖先の長期トークンは良い", status_of(items, "認証") == [mod.GOOD], bad)
        code, items, _ = run(mod, env, environ=login, ancestor=via(910))
        check("認証（祖先）: 祖先にも無ければ（空の値は数えない）8 時間で要対処",
              status_of(items, "認証") == [mod.ACTION] and "8 時間" in detail_of(items, "認証") and code == 1, bad)
        _, items, _ = run(mod, env, environ=login, ancestor=via(975))
        check("認証（祖先）: 最寄りの claude で止まり、外側の claude の長期トークンを拾わない",
              status_of(items, "認証") == [mod.ACTION], bad)
        _, items, _ = run(mod, env, environ=login, ancestor=via(940))
        check("認証（祖先）: 引数に書かれた CLAUDE_CODE_OAUTH_TOKEN= を環境と読まない",
              status_of(items, "認証") == [mod.ACTION], bad)
        _, items, out = run(mod, env, environ=login, ancestor=via(911))
        check("認証（祖先）: 祖先に先に使われうる認証があれば人が見る",
              status_of(items, "認証") == [mod.HUMAN] and "ANTHROPIC_API_KEY" in detail_of(items, "認証"), bad)
        check("認証（祖先）: 祖先の API キーの値を出さない", "fake-key-584" not in out and FAKE_TOKEN not in out, bad)
        for pid, name in ((999, "ps が読めない"), (400, "祖先に claude が無い"), (810, "最寄りの claude が spare"),
                          (920, "環境が見えない"), (930, "引数と環境を切り分けられない"),
                          (960, "環境を出す ps が失敗した")):
            code, items, out = run(mod, env, environ=login, ancestor=via(pid))
            check(f"認証（祖先）: {name}なら判定できない（8 時間と言わない）",
                  status_of(items, "認証") == [mod.UNKNOWN] and "8 時間" not in detail_of(items, "認証") and code == 2, bad)
            check(f"認証（祖先）: {name}ときも値を出さない", FAKE_TOKEN not in out, bad)
        _, items, _ = run(mod, env, environ={**login, "CLAUDE_CODE_OAUTH_TOKEN": FAKE_TOKEN}, ancestor=via(999))
        check("認証（祖先）: 自分の環境に長期トークンがあれば祖先を見ない", status_of(items, "認証") == [mod.GOOD], bad)

    # 認証の本番の経路（env を渡さない main → os.environ）を、flag・managed を読める形で最後の分岐まで当てる（#584 の CR2-3）
    with scenario(script) as env:
        env.all_good()
        flag = env.write(env.project / "flag.json", {})
        managed = env.write(env.project / "managed.json", {})
        auth_keys = ("HOME", "CLAUDE_CONFIG_DIR", "CLAUDECODE", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY",
                     "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", "GITHUB_ACTIONS")
        saved = {k: os.environ.get(k) for k in auth_keys}
        outs = {}
        try:
            for name, extra, parent in (("token", {}, None), ("apikey", {"ANTHROPIC_API_KEY": "fake-key-584"}, None),
                                        ("scrub", {"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}, None),
                                        ("login", {"CLAUDE_CODE_OAUTH_TOKEN": ""}, "PATH=/bin HOME=/h"),
                                        # 2.1.316 の形: Bash の環境には無く、起動した claude（偽の親）の環境にある（#584）
                                        ("parent", {"CLAUDE_CODE_OAUTH_TOKEN": ""},
                                         f"PATH=/bin HOME=/h CLAUDE_CODE_OAUTH_TOKEN={FAKE_TOKEN}"),
                                        ("noparent", {"CLAUDE_CODE_OAUTH_TOKEN": ""}, None)):
                env.claude_parent(parent)
                for k in auth_keys:
                    os.environ.pop(k, None)
                os.environ.update({"HOME": str(env.home), **SESSION_ENV, **extra})
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    mod.main(["--project", str(env.project), "--flag-settings", str(flag),
                              "--managed-settings", str(managed)])
                outs[name] = buf.getvalue()
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        check("認証（main）: 長期トークンは良い", "[良い] 認証" in outs["token"] and FAKE_TOKEN not in outs["token"], bad)
        check("認証（main）: API キーがあれば人が見る", "[人が見る] 認証" in outs["apikey"]
              and "fake-key-584" not in outs["apikey"], bad)
        check("認証（main）: 消去が真なら判定できない", "[判定できない] 認証" in outs["scrub"], bad)
        check("認証（main）: トークンが無ければ要対処", "[要対処] 認証" in outs["login"], bad)
        check("認証（main）: Bash の環境に無くても、起動した claude（親）の環境にあれば良い",
              "[良い] 認証" in outs["parent"] and FAKE_TOKEN not in outs["parent"], bad)
        check("認証（main）: 親の環境を読めなければ判定できない", "[判定できない] 認証" in outs["noparent"], bad)

    # 守る: 読めなかったものを良いに混ぜない
    with scenario(script) as env:
        env.all_good()
        env.local("{ broken")
        code, items, _ = run(mod, env)
        check("壊れた JSON は判定できない", status_of(items, "設定（local）") == [mod.UNKNOWN], bad)
        check("判定できないだけなら 2", code == 2, bad)
        check("自動継続を読まない local が壊れていても、自動継続は user で決まる",
              status_of(items, "自動継続") == [mod.GOOD], bad)
        check("読めない層があれば allow だけで許可を良いにしない",
              status_of(items, "`git push`") == [mod.UNKNOWN], bad)
        env.user({"permissions": {"deny": ["Bash(git push:*)"]}})
        _, items, _ = run(mod, env)
        check("読めない層があっても deny に当たれば要対処", status_of(items, "`git push`") == [mod.ACTION], bad)
    with scenario(script) as env:
        env.all_good()
        _, items, _ = run(mod, env, flag=env.write(env.project / "flag.json", "{ broken"))
        check("読めない上の層を飛ばして下の層の true を良いにしない",
              status_of(items, "自動継続") == [mod.UNKNOWN], bad)
        check("読めない上の層があれば質問の待ちも判定できない",
              status_of(items, "質問の待ち") == [mod.UNKNOWN], bad)
    with scenario(script) as env:
        env.all_good()
        _, items, _ = run(mod, env, flag_note="ps が pid 1 を読めなかった")
        check("祖先を読めなければ flag の層は判定できない", status_of(items, "設定（flag）") == [mod.UNKNOWN], bad)
        check("祖先を読めなければ自動継続も判定できない", status_of(items, "自動継続") == [mod.UNKNOWN], bad)
        check("祖先を読めなければ allow だけで許可を良いにしない",
              status_of(items, "`git push`") == [mod.UNKNOWN], bad)
    # 親ディレクトリを読めないファイルは「無い」ではない（exists() は PermissionError を飲む）
    with tempfile.TemporaryDirectory() as tmp:
        locked = Path(tmp) / "locked"
        locked.mkdir()
        target = locked / "settings.json"
        target.write_text("{}", encoding="utf-8")
        locked.chmod(0)
        try:
            check("親ディレクトリを読めなければ判定できない", isinstance(mod.read_json(target), mod.Unreadable), bad)
        finally:
            locked.chmod(0o755)
        check("無いファイルは未設定", mod.read_json(Path(tmp) / "nope.json") is None, bad)
        binary = Path(tmp) / "binary.json"
        binary.write_bytes(b"\xff\xfe{")
        try:
            check("UTF-8 として読めなければ判定できない", isinstance(mod.read_json(binary), mod.Unreadable), bad)
        except ValueError:
            check("UTF-8 として読めないファイルで例外を投げない", False, bad)
    with scenario(script) as env:
        env.all_good()
        _, items, _ = run(mod, env, flag=env.project / "no-such-flag.json")
        check("flag のパスが無ければ判定できない", status_of(items, "設定（flag）") == [mod.UNKNOWN], bad)
        check("flag のパスが無ければ自動継続も判定できない", status_of(items, "自動継続") == [mod.UNKNOWN], bad)
    with scenario(script) as env:
        env.all_good()
        env.global_config("[1]")
        code, items, _ = run(mod, env)
        check("~/.claude.json が壊れていれば通知は判定できない",
              status_of(items, "agentPushNotifEnabled") == [mod.UNKNOWN], bad)
    # ファイルが無いのは失敗ではない
    with scenario(script) as env:
        code, items, _ = run(mod, env)
        check("ファイルが無ければ判定できないを出さない",
              mod.UNKNOWN not in {s for s, *_ in items}, bad)
        check("ファイルが無ければ自動継続は要対処", status_of(items, "自動継続") == [mod.ACTION], bad)
        check("要対処があれば 1", code == 1, bad)

    # 守る: 層の優先順位
    with scenario(script) as env:
        env.all_good()
        flag = env.write(env.project / "flag.json", {"autoContinueAtUsageLimit": False})
        _, items, _ = run(mod, env, flag=flag)
        check("flag の false が user の true を打ち消す", status_of(items, "自動継続") == [mod.ACTION], bad)
        env.user({"permissions": {"allow": ["Bash(git push:*)", "Bash(gh pr merge *)"]},
                  "autoContinueAtUsageLimit": False, "askUserQuestionTimeout": "10m"})
        flag = env.write(env.project / "flag.json", {"autoContinueAtUsageLimit": True})
        _, items, _ = run(mod, env, flag=flag)
        check("flag の true が user の false に勝つ", status_of(items, "自動継続") == [mod.GOOD], bad)
        managed = env.write(env.project / "managed.json", {"askUserQuestionTimeout": "never"})
        _, items, _ = run(mod, env, flag=flag, managed=managed)
        check("managed の never が user の 10m に勝つ", status_of(items, "質問の待ち") == [mod.ACTION], bad)

        check("managed の false が flag の true に勝つ",
              status_of(run(mod, env, flag=flag, managed=env.write(
                  env.project / "managed.json", {"autoContinueAtUsageLimit": False}))[1], "自動継続")
              == [mod.ACTION], bad)
    # 自動継続・質問の待ちは project・local から読まない（2.1.310 の EM() は policy・flag・user だけ）
    with scenario(script) as env:
        env.global_config({"agentPushNotifEnabled": True, "inputNeededNotifEnabled": True})
        env.local({"autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "10m"})
        env.project_settings({"autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "10m"})
        _, items, _ = run(mod, env)
        check("local・project の true は自動継続に効かない", status_of(items, "自動継続") == [mod.ACTION], bad)
        check("local・project の 10m は質問の待ちに効かない", status_of(items, "質問の待ち") == [mod.ACTION], bad)
    # project と local の並び（許可の defaultMode で当てる）
    with scenario(script) as env:
        env.all_good()
        env.user({"autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "10m"})
        env.project_settings({"permissions": {"defaultMode": "auto"}})
        env.local({"permissions": {"defaultMode": "bypassPermissions"}})
        _, items, _ = run(mod, env)
        check("local の defaultMode が project に勝つ", status_of(items, "`git push`") == [mod.GOOD], bad)
        env.project_settings({"permissions": {"defaultMode": "bypassPermissions"}})
        env.local({"permissions": {"defaultMode": "auto"}})
        _, items, _ = run(mod, env)
        check("local の auto が project の bypass を打ち消す", status_of(items, "`git push`") == [mod.ACTION], bad)
    # managed-settings.d は managed の上に重なる
    with scenario(script) as env:
        env.all_good()
        mdir = env.project / "managed"
        (mdir / "managed-settings.d").mkdir(parents=True)
        env.write(mdir / "managed-settings.d" / "10.json", {"askUserQuestionTimeout": "never"})
        _, items, _ = run(mod, env, managed=mdir / "managed-settings.json")
        check("managed-settings.d の never が user の 10m に勝つ", status_of(items, "質問の待ち") == [mod.ACTION], bad)
        env.write(mdir / "managed-settings.d" / "20.json", "{ broken")
        _, items, _ = run(mod, env, managed=mdir / "managed-settings.json")
        check("managed-settings.d の壊れたファイルは判定できない",
              status_of(items, "設定（managed.d）") == [mod.UNKNOWN], bad)
    # CLAUDE_CONFIG_DIR
    with scenario(script) as env:
        alt = env.home.parent / "alt"
        alt.mkdir()
        assert_not_real_home(alt)
        env.write(alt / "settings.json", {"autoContinueAtUsageLimit": True})
        env.write(alt / ".claude.json", {"agentPushNotifEnabled": True})
        _, items, _ = run(mod, env, environ={"CLAUDE_CONFIG_DIR": str(alt)})
        check("CLAUDE_CONFIG_DIR の settings.json を user の層にする", status_of(items, "自動継続") == [mod.GOOD], bad)
        check("CLAUDE_CONFIG_DIR の .claude.json を通知に読む",
              status_of(items, "agentPushNotifEnabled") == [mod.GOOD], bad)

    # グローバル設定は <設定のディレクトリ>/.config.json が在って空でなければそれ（2.1.310 の y_()）
    with scenario(script) as env:
        env.all_good()
        env.write(env.home / ".claude" / ".config.json",
                  {"agentPushNotifEnabled": False, "inputNeededNotifEnabled": True})
        _, items, _ = run(mod, env)
        check(".config.json が在ればそちらを通知に読む", status_of(items, "agentPushNotifEnabled") == [mod.ACTION], bad)
        env.write(env.home / ".claude" / ".config.json", "")
        _, items, _ = run(mod, env)
        check("空の .config.json は飛ばして .claude.json を読む",
              status_of(items, "agentPushNotifEnabled") == [mod.GOOD], bad)

    # 通知の値も厳密に
    with scenario(script) as env:
        env.all_good()
        env.global_config({"agentPushNotifEnabled": False, "inputNeededNotifEnabled": "true"})
        _, items, _ = run(mod, env)
        check("通知の false は要対処", status_of(items, "agentPushNotifEnabled") == [mod.ACTION], bad)
        check("通知の文字列 \"true\" は良いにしない",
              status_of(items, "inputNeededNotifEnabled") == [mod.ACTION], bad)

    notification_layer_scenarios(mod, bad)

    # 値の検査は厳密に
    with scenario(script) as env:
        env.all_good()
        env.user({"permissions": {"allow": ["Bash(git push:*)", "Bash(gh pr merge *)"]},
                  "autoContinueAtUsageLimit": "true", "askUserQuestionTimeout": "15m"})
        _, items, _ = run(mod, env)
        check("文字列の \"true\" は良いにしない", status_of(items, "自動継続") == [mod.ACTION], bad)
        check("列挙に無い値は良いにしない", status_of(items, "質問の待ち") == [mod.ACTION], bad)

    # 守る: deny は allow より強い（層をまたいでも）
    with scenario(script) as env:
        env.all_good()
        env.local({"permissions": {"deny": ["Bash(git push:*)"]}})
        _, items, _ = run(mod, env)
        check("deny は allow に勝つ", status_of(items, "`git push`") == [mod.ACTION], bad)
        check("deny は他のコマンドに漏れない", status_of(items, "`gh pr merge`") == [mod.GOOD], bad)
    with scenario(script) as env:
        env.all_good()
        env.local({"permissions": {"ask": ["Bash(git push:*)"]}})
        _, items, _ = run(mod, env)
        check("ask は allow に勝つ", status_of(items, "`git push`") == [mod.ACTION], bad)
        check("ask は他のコマンドに漏れない", status_of(items, "`gh pr merge`") == [mod.GOOD], bad)
    # 規則の書式
    for rule, cmd, want in (("Bash", "git push", True), ("Bash(*)", "git push", True),
                            ("Bash(git:*)", "git push", True), ("Bash(git push *)", "git push", True),
                            ("Bash(git push)", "git push", True), ("Bash(gh pr:*)", "git push", False),
                            ("Bash(git push:*)", "git pushx", False), ("Read", "git push", False)):
        check(f"規則 {rule} と {cmd} → {want}", mod.rule_matches(rule, cmd) is want, bad)
    with scenario(script) as env:
        env.all_good()
        env.user({"permissions": {"allow": ["Bash(git push)", "Bash(gh pr merge:*)"]},
                  "autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "10m"})
        _, items, _ = run(mod, env)
        check("引数の無い Bash(git push) は引数つきの git push を覆わない",
              status_of(items, "`git push`") == [mod.ACTION], bad)
        check("Bash(gh pr merge:*) は覆う", status_of(items, "`gh pr merge`") == [mod.GOOD], bad)
    with scenario(script) as env:
        env.all_good()
        managed = env.write(env.project / "managed.json", {"allowManagedPermissionRulesOnly": True,
                                                           "permissions": {"allow": ["Bash(gh pr merge:*)"]}})
        _, items, _ = run(mod, env, managed=managed)
        check("allowManagedPermissionRulesOnly なら user の allow は効かない",
              status_of(items, "`git push`") == [mod.ACTION], bad)
        check("allowManagedPermissionRulesOnly でも managed の allow は効く",
              status_of(items, "`gh pr merge`") == [mod.GOOD], bad)
    with scenario(script) as env:
        env.all_good()
        env.user({"permissions": {"defaultMode": "bypassPermissions"},
                  "autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "5m"})
        code, items, _ = run(mod, env)
        check("bypassPermissions なら許可は良い", status_of(items, "`git push`") == [mod.GOOD], bad)
        env.local({"permissions": {"defaultMode": "auto"}})
        _, items, _ = run(mod, env)
        check("上の層の defaultMode が勝つ", status_of(items, "`git push`") == [mod.ACTION], bad)
        env.local({})
        managed = env.write(env.project / "managed.json",
                            {"permissions": {"disableBypassPermissionsMode": "disable"}})
        _, items, _ = run(mod, env, managed=managed)
        check("disableBypassPermissionsMode があれば bypass を良いにしない",
              status_of(items, "`git push`") == [mod.ACTION], bad)

    # 守る: Claude 自身の caffeinate -t を根拠にしない
    with scenario(script) as env:
        env.all_good()
        env.sleep(10)
        code, items, _ = run(mod, env)
        check("caffeinate -t 300 だけならスリープは要対処", status_of(items, "スリープ") == [mod.ACTION], bad)
        env.processes(["/usr/bin/caffeinate -i -t 300", "caffeinate -i"])
        _, items, _ = run(mod, env)
        check("-t の無い caffeinate があれば良い", status_of(items, "スリープ") == [mod.GOOD], bad)
        for line in ("caffeinate -it 300", "caffeinate -t300 -i", "caffeinate -i -w 123"):
            env.processes(["/usr/bin/caffeinate -i -t 300", line])
            _, items, _ = run(mod, env)
            check(f"{line} は時限として数える", status_of(items, "スリープ") == [mod.ACTION], bad)
        env.processes(["caffeinate -di"])
        _, items, _ = run(mod, env)
        check("caffeinate -di は時限でない", status_of(items, "スリープ") == [mod.GOOD], bad)
        for line in ("caffeinate -m", "caffeinate -u", "caffeinate -mu"):
            env.processes(["/usr/bin/caffeinate -i -t 300", line])
            _, items, _ = run(mod, env)
            check(f"{line} は system の idle sleep を防がない", status_of(items, "スリープ") == [mod.ACTION], bad)
        env.processes(["/usr/bin/caffeinate"])
        _, items, _ = run(mod, env)
        check("フラグの無い caffeinate は idle sleep を防ぐ", status_of(items, "スリープ") == [mod.GOOD], bad)
        env.sleep(0, fail=True)
        _, items, _ = run(mod, env)
        check("pmset が失敗すれば判定できない", status_of(items, "スリープ") == [mod.UNKNOWN], bad)
        _, items, _ = run(mod, env, platform="linux")
        check("macOS 以外は判定できない", status_of(items, "スリープ") == [mod.UNKNOWN], bad)

    # flag 層を祖先の claude から拾う
    with scenario(script) as env:
        path, note = mod.find_flag_settings(500)
        check("祖先の --settings を拾う", path == "/tmp/flag.json" and note is None, bad)
        path, note = mod.find_flag_settings(999)
        check("ps が読めなければ理由を返す", path is None and note, bad)
        path, note = mod.find_flag_settings(600)
        check("--settings=<file> の形も拾う", path == "/tmp/eq.json" and note is None, bad)
        path, note = mod.find_flag_settings(700)
        check("最寄りの claude で止まり、外側の --settings を拾わない", path is None and note is None, bad)
        path, note = mod.find_flag_settings(800)
        check("versions/<版> で走る本体を claude と見る", path == "/tmp/v.json" and note is None, bad)
        path, note = mod.find_flag_settings(810)
        check("spare のセッションは判定できない理由を返す", path is None and note, bad)

    # 通知の試験: 返り値は本体（2.1.310）の文字列と一字一句同じものを当てる。端末の通知あり・なしの 2 形ずつ
    push = {
        "Push not sent — mobile push is disabled in /config.": mod.ACTION,
        "Not sent — this terminal is active, so your output here already reaches the user; "
        "a separate notification would be redundant.": mod.RETRY,
        "Terminal notification sent. Mobile push not sent (Remote Control inactive).": mod.ACTION,
        "Mobile push not sent (Remote Control inactive).": mod.ACTION,
        "Terminal notification sent. Mobile push requested.": mod.HUMAN,
        "Mobile push requested.": mod.HUMAN,
        "": mod.UNKNOWN,
        "Notification delivered.": mod.UNKNOWN,
    }
    for text, want in push.items():
        items = mod.check_push_result(text)
        check(f"返り値 {text!r} は {want}", [s for s, *_ in items] == [want], bad)
    active = mod.check_push_result("Not sent — this terminal is active, so ...")
    check("使用中で省かれたのは失敗（1）ではなく 2", mod.exit_code(active) == 2, bad)
    check("使用中の対処は送り直す", "送り直す" in active[0][3] and "失敗ではない" in active[0][3], bad)
    check("使用中の対処は端末を前面から外す（フォーカスが分かれば 60 秒は効かない）", "前面から外し" in active[0][3], bad)
    unknown = mod.check_push_result("Notification delivered.")
    check("知らない返り値も 2 だが、ラベルで使用中と分かれる",
          mod.exit_code(unknown) == 2 and unknown[0][0] != active[0][0], bad)
    check("知らない返り値は送り直させない", "送り直さない" in unknown[0][3] and "前面から外し" not in unknown[0][3], bad)
    buf = io.StringIO()
    mod.report_push(active, out=buf)
    check("使用中は [やり直す] と出し、[判定できない] と出さない",
          "[やり直す]" in buf.getvalue() and "[判定できない]" not in buf.getvalue(), bad)
    buf = io.StringIO()
    code = mod.report_push(mod.check_push_result("Terminal notification sent. Mobile push requested."), out=buf)
    check("送信の要求は 0 で、届いたかを人が見る", code == 0 and "[人が見る]" in buf.getvalue()
          and "iPhone に届いたか" in buf.getvalue(), bad)
    check("Remote Control が切れていれば /remote-control を案内する",
          "/remote-control" in mod.check_push_result("Mobile push not sent (Remote Control inactive).")[0][3], bad)
    # 原因と対処は行ごとに見る——判定だけ見ると、原因・対処を別の行と入れ替えても緑になる
    for text, cause, fix in (
            ("Push not sent — mobile push is disabled in /config.", "agentPushNotifEnabled", "/config でオン"),
            ("Mobile push not sent (Remote Control inactive).", "Remote Control につながっていない", "/remote-control"),
            ("Mobile push requested.", "要求しただけ", "iPhone に届いたか")):
        (_, _, got_cause, got_fix), = mod.check_push_result(text)
        check(f"返り値 {text!r} の原因と対処", cause in got_cause and fix in got_fix, bad)
    check("知らない返り値は、その文字列を原因に出す", "'Notification delivered.'" in unknown[0][2], bad)
    check("使用中の原因はフォーカスと 60 秒を言う（本体の Ins() と P3e=60000）",
          "フォーカス" in active[0][2] and "から 60 秒以内" in active[0][2], bad)
    with scenario(script) as env:
        env.all_good()
        before = {p: p.read_bytes() for p in Path(env.home).parent.rglob("*") if p.is_file()}
        # 変異で判定の分岐が外れても実環境を読まないよう、HOME・project・managed・flag をテンポラリに向ける
        # 認証は本番の経路（env=None → os.environ）で読む——実環境の値を読まないよう、偽のセッションの環境に差し替える（#584 の CR9）
        auth_keys = ("CLAUDECODE", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
                     "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", "GITHUB_ACTIONS")
        saved = {k: os.environ.get(k) for k in ("HOME", "CLAUDE_CONFIG_DIR", *auth_keys)}
        os.environ["HOME"] = str(env.home)
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        for k in auth_keys:
            os.environ.pop(k, None)
        os.environ.update(SESSION_ENV)
        paths = ["--project", str(env.project),
                 "--managed-settings", str(env.project / "no-managed.json"),
                 "--flag-settings", str(env.project / "no-flag.json")]
        runs = {}
        try:
            # 読まないことは、OS への入口が呼ばれないことで見る——出力に出さずに読む変異は出力では見えない
            for key, argv in (("config_off", ["--push-result", "Push not sent — mobile push is disabled in /config."]),
                              ("empty", ["--push-result", ""]),
                              ("full", []),
                              ("cruise_ledger", ["--cruise", "--present", "--ledger", "nosuch"])):
                buf = io.StringIO()
                with recording_reads() as reads, contextlib.redirect_stdout(buf):
                    code = mod.main(argv + paths)
                runs[key] = (code, buf.getvalue(), list(reads))
            # --ledger だけ（--cruise なし）は 2——HOME などを差し替えたまま回す（変異で全点検に落ちても実環境を読まない）
            try:
                with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                    runs["ledger_alone"] = ("返した", mod.main(["--ledger", "x"] + paths))
            except SystemExit as exc:
                runs["ledger_alone"] = ("止めた", exc.code)
            # 陽性対照のもう半分: 本体の run() から subprocess に届くこと（Linux の全点検はコマンドを走らせない）。
            # 走らせるのは偽の ps——本物のコマンドを起こすと、テストが実環境を読む
            with recording_reads() as reads:
                patched = all(getattr(o, n).__name__ == "recorded" for o, n in READ_ENTRIES)
                ran, _ = mod.run([str(env.bin / "ps"), "-p", "500"])
            runs["cmd"] = (patched and ran, list(reads))
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        after = {p: p.read_bytes() for p in Path(env.home).parent.rglob("*") if p.is_file()}
        check("認証: 本番の経路（env を渡さない main）でも os.environ から読む",
              # この全点検は flag の層を読めない形なので、認証は apiKeyHelper のところで「判定できない」になる。
              # 見分けるのは、os.environ を読まなかったときの「セッションの外」が出ないこと
              "] 認証: " in runs["full"][1] and "セッションの外" not in runs["full"][1]
              and FAKE_TOKEN not in runs["full"][1], bad)
        check("main: --ledger を到達の点検に渡す（台帳を名指しして読めなかったと言う）",
              "台帳 nosuch を読めなかった" in runs["cruise_ledger"][1], bad)
        check("main: --ledger は --cruise と一緒にだけ（2）", runs["ledger_alone"] == ("止めた", 2), bad)
        code, out, reads = runs["config_off"]
        check("--push-result は判定だけを出して 1 を返す", code == 1 and "設定の層" not in out
              and "[要対処] 通知の試験" in out, bad)
        check("--push-result は設定もファイルもコマンドも読まない", reads == [], bad)
        code, out, reads = runs["empty"]
        check("空の --push-result も判定に回り、全点検に落ちない（2）",
              code == 2 and "[判定できない] 通知の試験" in out and "設定の層" not in out and reads == [], bad)
        # 陽性対照: 同じ記録器が全点検の読みを拾う——拾わなければ上の「読まない」は何も証明しない。
        # 「何か 1 つ拾った」では足りない（コマンドだけ拾って Path の差し替えが死んでいても緑になる）ので、入口の種類ごとに見る
        check("記録器は全点検の Path の読みを拾う（陽性対照）",
              any(r.startswith("Path.") for r in runs["full"][2]) and "設定の層" in runs["full"][1], bad)
        patched, cmd_reads = runs["cmd"]
        check("記録器は全部の入口を差し替え、本体の run() のコマンドを拾う（陽性対照）",
              patched and "subprocess.run" in cmd_reads, bad)
        check("--push-result は何も書かない", before == after, bad)

    # 人が見る: Remote Control は claude rc との違い、モバイルの登録は通知の試験を指す
    with scenario(script) as env:
        env.all_good()
        _, _, out = run(mod, env)
        check("Remote Control の項が claude rc の待ち受けと区別する", "claude rc" in out and "/remote-control" in out, bad)
        check("モバイルの登録の項が --push-result を指す", "--push-result" in out, bad)

    # 守る: 何も書かない
    with scenario(script) as env:
        env.all_good()
        env.local({"permissions": {"defaultMode": "auto"}})
        before = {p: p.read_bytes() for p in Path(env.home).parent.rglob("*") if p.is_file()}
        run(mod, env)
        after = {p: p.read_bytes() for p in Path(env.home).parent.rglob("*") if p.is_file()}
        check("ファイルを書かない・増やさない", before == after, bad)

    # cruise の起動時（#466）: 宣言した操作を点検に足す・フェンスの中は宣言にしない
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md",
                  "# 追補\n\ncruise の操作: gh workflow run infra-apply.yml\n"
                  "```\ncruise の操作: aws ecs run-task\n```\n")
        code, items, out = run_cruise(mod, env, present=True)
        check("cruise: 宣言した操作の許可を点検する（allow に無いので要対処）",
              status_of(items, "`gh workflow run infra-apply.yml`") == [mod.ACTION], bad)
        check("cruise: フェンスの中の行は宣言にしない", not status_of(items, "aws ecs run-task")
              and "aws ecs run-task" not in out, bad)
        check("cruise: 宣言は良い（件数つき）", status_of(items, "周で使う操作の宣言") == [mod.GOOD]
              and "1 件" in detail_of(items, "周で使う操作の宣言"), bad)
        check("cruise: 止まりうる操作は既定・宣言を全部並べる（良いと出た操作も）",
              status_of(items, "止まりうる操作") == [mod.HUMAN]
              and all(f"`{c}`" in detail_of(items, "止まりうる操作")
                      for c in (*COMMANDS, "gh workflow run infra-apply.yml")), bad)
        check("cruise: 止まりうる操作の選び方 (a)(b)(c) を添える",
              all(k in out for k in ("(a) 許可を足す", "(b) その操作だけ利用者が打つ", "(c) その周を cruise の外に出す")), bad)
        check("present: 許可の項目は落とさない（既定の 2 つは良い）",
              status_of(items, "`git push`") == [mod.GOOD] and status_of(items, "`gh pr merge`") == [mod.GOOD], bad)
        check("present: 不在に限る項目を出さない",
              not any(status_of(items, k) for k in ("自動継続", "質問の待ち", "通知", "スリープ", "モバイルの登録")), bad)
        check("present: 要対処の文言は「確認で周が止まる」", "確認で周が止まる" in detail_of(items, "infra-apply"), bad)
        check("present: 要対処があれば 1", code == 1, bad)
        code, items, out = run_cruise(mod, env, present=False)
        check("不在の cruise は不在の項目も出す", bool(status_of(items, "自動継続")) and bool(status_of(items, "スリープ"))
              and "答える人がいない" in detail_of(items, "infra-apply"), bad)
        # 宣言が無ければ人が見る・値の無い行は要対処
        env.write(env.project / ".claude" / "dev-loop.md", "# 追補\n")
        code, items, out = run_cruise(mod, env)
        check("cruise: 宣言が無ければ人が見る（既定だけを見た）",
              status_of(items, "周で使う操作の宣言") == [mod.HUMAN], bad)
        env.write(env.project / ".claude" / "dev-loop.md", "cruise の操作:   \n")
        code, items, out = run_cruise(mod, env)
        check("cruise: 値の無い宣言の行は要対処", mod.ACTION in status_of(items, "周で使う操作の宣言"), bad)
        # 種類の違うフェンスでは閉じない（~~~ の中の ``` で閉じたと読むと、中を読み外を落とす）
        env.write(env.project / ".claude" / "dev-loop.md",
                  "~~~\n```\ncruise の操作: gh inside\n~~~\ncruise の操作: gh after\n"
                  "````\n```\ncruise の操作: gh inside2\n````\n")
        code, items, out = run_cruise(mod, env)
        check("cruise: 種類の違うフェンスの記号では閉じない（中を読まず、外を落とさない）",
              status_of(items, "`gh after`") == [mod.ACTION]
              and not status_of(items, "gh inside") and "gh inside" not in out, bad)
        # 宣言の形に届かなかった行は黙って読み飛ばさない（有効な行が他にあっても）
        env.write(env.project / ".claude" / "dev-loop.md",
                  "cruise の操作: gh ok\ncruise の操作： gh fullwidth\n  cruise の操作: gh indented\n"
                  "- cruise の操作: gh listed\n本文で cruise の操作 に触れる行\n")
        code, items, out = run_cruise(mod, env)
        check("cruise: 崩れた宣言の行（全角コロン・字下げ・箇条書き）は要対処で本数を出す",
              mod.ACTION in status_of(items, "周で使う操作の宣言")
              and "3 本" in detail_of(items, "周で使う操作の宣言"), bad)
        # BOM 付きのファイルでも先頭行の宣言を読む（行頭に BOM が残ると、宣言にも崩れた行にも当たらない）
        (env.project / ".claude" / "dev-loop.md").write_bytes("﻿cruise の操作: gh bom\n".encode("utf-8"))
        code, items, out = run_cruise(mod, env)
        check("cruise: BOM 付きのファイルの先頭行の宣言を読む", status_of(items, "`gh bom`") == [mod.ACTION], bad)
        # HTML コメントの中の宣言は無効にしたものとして読まない（複数行・1 行とも）。コメントの外は読む
        env.write(env.project / ".claude" / "dev-loop.md",
                  "<!--\ncruise の操作: gh disabled\n-->\n<!-- cruise の操作: gh inline -->\n"
                  "cruise の操作: gh after-comment\n")
        code, items, out = run_cruise(mod, env)
        check("cruise: HTML コメントの中の宣言は読まず、外は読む",
              "gh disabled" not in out and "gh inline" not in out
              and status_of(items, "`gh after-comment`") == [mod.ACTION], bad)
        # 情報文字列に ` を含む ``` の行はインラインコードで、フェンスを開かない（開くと後ろの宣言を全部落とす）
        env.write(env.project / ".claude" / "dev-loop.md", "``` `x` ```\ncruise の操作: gh after-code\n")
        code, items, out = run_cruise(mod, env)
        check("cruise: ` を含む情報文字列の行はフェンスを開かない",
              status_of(items, "`gh after-code`") == [mod.ACTION], bad)
        # cruise でなければ足さない（不在の周の既存の点検を変えない）
        code, items, out = run(mod, env)
        check("cruise でなければ、止まりうる操作・起動場所・宣言を出さない",
              not any(status_of(items, k) for k in ("止まりうる操作", "親の起動場所", "周で使う操作の宣言")), bad)

    # cruise の起動時（#466）: 親の起動場所
    with scenario(script) as env:
        env.all_good()
        repo = env.project.parent / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "commit", "-q", "--allow-empty", "-m", "x")
        git(repo, "worktree", "add", "-q", str(repo / ".claude" / "worktrees" / "w"))
        outside = env.project.parent / "outside"
        outside.mkdir()
        check("起動場所: メインの作業ツリーは良い",
              status_of(run_cruise(mod, env, cwd=repo)[1], "親の起動場所") == [mod.GOOD], bad)
        r = run_cruise(mod, env, cwd=repo / ".claude" / "worktrees" / "w")
        check("起動場所: worktree の中は要対処で、案内がメインの作業ツリーを示す",
              status_of(r[1], "親の起動場所") == [mod.ACTION]
              and f"メインの作業ツリー（{repo.resolve()}）" in fix_of(r[1], "親の起動場所"), bad)
        check("起動場所: git の外は判定できない",
              status_of(run_cruise(mod, env, cwd=outside)[1], "親の起動場所") == [mod.UNKNOWN], bad)

    # cruise の起動時（#2081）: PR 側の CI
    with scenario(script) as env:
        env.all_good()
        wf = env.project / ".github" / "workflows"

        def ci(files, present=False):
            shutil.rmtree(env.project / ".github", ignore_errors=True)
            if files is not None:
                wf.mkdir(parents=True)
                for name, body in files.items():
                    (wf / name).write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
            return status_of(run_cruise(mod, env, present=present)[1], "PR 側の CI"), run_cruise(mod, env, present=present)[1]

        check("PR 側の CI: ワークフローが 1 本も無ければ要対処（不在）・人が見る（居る cruise）",
              ci(None)[0] == [mod.ACTION] and ci({}, present=True)[0] == [mod.HUMAN], bad)
        st, items = ci(None)
        check("PR 側の CI: 名指しは「PR 側の CI が無いのでマージまで進めない」と直し方",
              "PR 側の CI が無いので" in detail_of(items, "PR 側の CI") and "マージ" in fix_of(items, "PR 側の CI"), bad)
        check("PR 側の CI: pull_request を書いたワークフローがあれば良い（yaml 拡張子も）",
              ci({"ci.yml": "on:\n  pull_request:\n    branches: [main]\n"})[0] == [mod.GOOD]
              and ci({"a.yaml": "on: [push, pull_request_target]\n"})[0] == [mod.GOOD], bad)
        check("PR 側の CI: push だけ・コメントの中の pull_request・yml でないファイルは PR で走るとは言わない",
              ci({"push.yml": "on: push\n"})[0] == [mod.ACTION]
              and ci({"c.yml": "on: push  # pull_request は使わない\n"})[0] == [mod.ACTION]
              and ci({"README.md": "pull_request\n"})[0] == [mod.ACTION], bad)
        check("PR 側の CI: 読めなければ判定できない（良いとも無いとも言わない）",
              ci({"bad.yml": b"\xff\xfe\x00"})[0] == [mod.UNKNOWN], bad)
        shutil.rmtree(env.project / ".github", ignore_errors=True)
        code, items, out = run(mod, env)
        check("PR 側の CI: cruise でなければ出さない", not status_of(items, "PR 側の CI"), bad)

    # ---- 到達できる範囲（#490）----
    def at(items, label):
        """ラベルが一致する項目の (状態, 詳細)。無ければ (None, "")。"""
        return next(((s, d) for s, lab, d, _f in items if lab == label), (None, ""))

    # #474 の 2026-10-28 の再開を再構成した試料（#490 の受入基準 1）: 1〜4 がすべて出る
    with scenario(script) as env:
        env.all_good()
        cruise_ledger(env, [row(440, "merged"), row(476, "merged"),
                            row(375, "pr", pr="479"), row(376, "pr", pr="481"),
                            row(465, "pr", pr="483", note="利用者の判断待ち: P1 はマージ前に人間が判断"),
                            row(442, "pr", deps=[440], pr="485"), row(286, "pr", pr="#486"),
                            row(276, "todo", deps=[286]), row(291, "todo", deps=[286]),
                            row(441, "todo", deps=[440]), row(484, "todo"), row(489, "todo")])
        (env.project / ".claude-plugin").mkdir()
        env.write(env.project / ".claude-plugin" / "marketplace.json", {"plugins": []})
        fake_gh(env, {479: pr_json(mergeable="CONFLICTING"), 481: pr_json(mergeable="CONFLICTING"),
                      483: pr_json(mergeable="CONFLICTING"), 485: pr_json(), 486: pr_json()})
        items = run_reach(mod, env)
        merge = at(items, "マージの線")
        check("到達(#474): 1 マージの線がこのリポジトリでは効かない（カタログがあり配布の宣言が無い）",
              merge[0] == mod.ACTION and "marketplace.json" in merge[1], bad)
        check("到達(#474): 1 マージ待ちの PR は PR で止まる",
              all(at(items, f"到達 #{n}")[0] == mod.ACTION and "PR で止まる" in at(items, f"到達 #{n}")[1]
                  for n in (442, 286)), bad)
        check("到達(#474): 2 #286 のマージ待ちに依存する #276・#291 は始まらない",
              all(at(items, f"到達 #{n}")[0] == mod.ACTION and "始まらない" in at(items, f"到達 #{n}")[1]
                  and "#286" in at(items, f"到達 #{n}")[1] for n in (276, 291)), bad)
        check("到達(#474): 2 着手できる周も PR で止まる（進むのは PR まで）",
              all(at(items, f"到達 #{n}")[0] == mod.ACTION and "着手できる" in at(items, f"到達 #{n}")[1]
                  and "PR で止まる" in at(items, f"到達 #{n}")[1] for n in (441, 484, 489)), bad)
        check("到達(#474): 3 衝突している PR（#479・#481）を名指しする",
              all(at(items, f"到達 #{n}")[0] == mod.ACTION and "衝突" in at(items, f"到達 #{n}")[1]
                  for n in (375, 376)), bad)
        check("到達(#474): 4 マージの前の判断待ち（#483）を名指しする",
              at(items, "到達 #465")[0] == mod.ACTION and "利用者の判断待ち" in at(items, "到達 #465")[1], bad)
        check("到達(#474): マージ済みの周は出さない", at(items, "到達 #440")[0] is None, bad)
        check("到達(#474): まとめの行が止まる周を並べる",
              "止まる: #375, #376, #465, #442, #286, #276, #291, #441, #484, #489" in at(items, "到達できる範囲")[1], bad)

    # #634: 実機確認待ち（merged_unverified）は到達に出さず、依存先として済んだと読む
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, [row(1, "merged_unverified", note="実機確認待ち（Refs）"), row(2, "todo", deps=[1])])
        fake_gh(env, {})
        items = run_reach(mod, env)
        check("到達: 実機確認待ちの行は出さない", at(items, "到達 #1")[0] is None, bad)
        check("到達: 実機確認待ちに依存する周は着手できる",
              at(items, "到達 #2")[0] == mod.GOOD and "着手できる" in at(items, "到達 #2")[1], bad)

    # 偽陽性が無い（#490 の受入基準 2）: マージの線が効き、衝突・判断待ちが無ければ止まる要因を出さない
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, [row(1, "merged"), row(2, "pr", pr="10"), row(3, "todo", deps=[2]),
                            row(4, "impl"), row(5, "todo", deps=[1]), row(6, "dropped"),
                            row(7, "gate", pr="11", note="P1 を直した")])
        fake_gh(env, {10: pr_json(files=("a.py",)), 11: pr_json(files=("b.py",))})
        items = run_reach(mod, env)
        check("到達: 止まる要因が無ければ要対処・判定できないを出さない",
              not [s for s, *_ in items if s in (mod.ACTION, mod.UNKNOWN)], bad)
        check("到達: マージの線は効く（照合は各周と添える）",
              at(items, "マージの線")[0] == mod.GOOD and "照合" in at(items, "マージの線")[1], bad)
        check("到達: 依存のマージの後に着手する周と、いま着手できる周を分ける",
              "依存のマージの後に着手" in at(items, "到達 #3")[1] and "着手できる" in at(items, "到達 #5")[1], bad)
        check("到達: 取り下げた周は出さない", at(items, "到達 #6")[0] is None, bad)

    # PR の状態（#490 の受入基準 3）: UNKNOWN・gh の失敗は判定できない。閉じた PR は止まる
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, [row(1, "pr", pr="10"), row(2, "pr", pr="11"), row(3, "pr", pr="12"),
                            row(4, "pr", pr="13"), row(5, "todo", deps=[1]), row(6, "pr", pr="PR いち"),
                            row(7, "pr")])
        fake_gh(env, {10: pr_json(mergeable="UNKNOWN"), 11: None, 12: pr_json(state="CLOSED"),
                      13: pr_json(state="MERGED", mergeable="UNKNOWN")})
        items = run_reach(mod, env)
        check("到達: mergeable が UNKNOWN なら判定できない", at(items, "到達 #1")[0] == mod.UNKNOWN
              and "UNKNOWN" in at(items, "到達 #1")[1], bad)
        check("到達: gh が失敗したら判定できない", at(items, "到達 #2")[0] == mod.UNKNOWN, bad)
        check("到達: 閉じた PR は止まる", at(items, "到達 #3")[0] == mod.ACTION, bad)
        check("到達: マージ済みの PR は進む（台帳を直すと添える）", at(items, "到達 #4")[0] == mod.GOOD
              and "台帳" in at(items, "到達 #4")[1], bad)
        check("到達: 判定できない周に依存する周も判定できない", at(items, "到達 #5")[0] == mod.UNKNOWN, bad)
        check("到達: 番号でない PR の欄・番号の無い pr の行は判定できない",
              at(items, "到達 #6")[0] == mod.UNKNOWN and at(items, "到達 #7")[0] == mod.UNKNOWN, bad)

    # 版の取り合い: 同じ plugin.json を上げる開いた PR が 2 本なら止まる。まとめの 1 本の PR は取り合わない
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        manifest = "plugins/x/.claude-plugin/plugin.json"
        cruise_ledger(env, [row(1, "pr", pr="10"), row(2, "pr", pr="11"), row(3, "pr", pr="12", group="3"),
                            row(4, "pr", pr="12", group="3"), row(5, "pr", pr="13")])
        fake_gh(env, {10: pr_json(files=(manifest, "a.py")), 11: pr_json(files=(manifest,)),
                      12: pr_json(files=("plugins/y/.claude-plugin/plugin.json",)), 13: pr_json(files=("b.py",))})
        items = run_reach(mod, env)
        check("到達: 同じ版のファイルを上げる PR 2 本は版の取り合い（どれが先かは決まらないので判定できない）",
              all(at(items, f"到達 #{n}")[0] == mod.UNKNOWN and "#10・#11" in at(items, f"到達 #{n}")[1]
                  for n in (1, 2)), bad)
        check("到達: まとめの行が同じ 1 本の PR を持っても取り合いにしない",
              at(items, "到達 #3")[0] == mod.GOOD and at(items, "到達 #4")[0] == mod.GOOD, bad)
        check("到達: 版のファイルを触らない PR は取り合わない", at(items, "到達 #5")[0] == mod.GOOD, bad)
        cruise_ledger(env, [row(1, "await", pr="10"), row(2, "pr", pr="11"), row(3, "pr", pr="12"), row(4, "pr", pr="13")])
        fake_gh(env, {10: pr_json(files=(manifest,)), 11: pr_json(files=(manifest,)),
                      12: pr_json(state="MERGED", files=("plugins/z/.claude-plugin/plugin.json",)),
                      13: pr_json(files=("plugins/z/.claude-plugin/plugin.json",))})
        items = run_reach(mod, env)
        check("到達: 操作待ちの行の PR は不在の間にマージされないので、版の取り合いに数えない",
              at(items, "到達 #2")[0] == mod.GOOD, bad)
        check("到達: マージ済みの PR は版の取り合いに数えない", at(items, "到達 #4")[0] == mod.GOOD, bad)
        # 版の取り合いの数え方の残りの試料（#736・#738）: 閉じた PR・blocked の行の PR は数えない・空白で囲んだ PR の欄は番号として数える。
        # 空白だけの PR の欄の進行中の行は PR がまだ無いと読む。blocked のコロンの無い「利用者の判断待ち…」は印にせず「止まっている」と出す
        a, b, c = (f"plugins/{p}/.claude-plugin/plugin.json" for p in ("a", "b", "c"))
        cruise_ledger(env, [row(1, "pr", pr="14"), row(2, "pr", pr="15"), row(3, "blocked", pr="16", note="BLOCKED: x"),
                            row(4, "pr", pr="17"), row(5, "pr", pr=" 18 "), row(6, "pr", pr="19"), row(7, "impl", pr="   "),
                            row(8, "blocked", note="利用者の判断待ちは解消した（承認）")])
        fake_gh(env, {14: pr_json(state="CLOSED", files=(a,)), 15: pr_json(files=(a,)), 16: pr_json(files=(b,)),
                      17: pr_json(files=(b,)), 18: pr_json(files=(c,)), 19: pr_json(files=(c,))})
        items = run_reach(mod, env)
        check("到達: 閉じた PR は版の取り合いに数えない（同じ版のファイルを上げる開いた PR は進む）",
              at(items, "到達 #2")[0] == mod.GOOD, bad)
        check("到達: blocked の行の PR は版の取り合いに数えない", at(items, "到達 #4")[0] == mod.GOOD, bad)
        check("到達: 空白で囲んだ PR の欄も番号として版の取り合いに数える",
              at(items, "到達 #6")[0] == mod.UNKNOWN and "#18・#19" in at(items, "到達 #6")[1], bad)
        check("到達: 空白だけの PR の欄の進行中の行は、PR をまだ作っていないと読む",
              at(items, "到達 #7")[0] == mod.GOOD and "続けて PR を作り" in at(items, "到達 #7")[1], bad)
        check("到達: blocked のコロンの無い「利用者の判断待ち…」は印にせず「止まっている」と出す",
              at(items, "到達 #8")[0] == mod.ACTION and at(items, "到達 #8")[1].startswith("止まっている: 利用者の判断待ち"), bad)
        # 判断待ちの印: まとめの代表にだけ書かれても全行で止まる・マージ済みなら進む・コロンの無い文は印にしない
        cruise_ledger(env, [row(1, "pr", pr="20", group="1", note="利用者の判断待ち: P1"), row(2, "pr", pr="20", group="1"),
                            row(3, "todo", deps=[2]), row(4, "pr", pr="21", note="利用者の判断待ち: P2"),
                            row(5, "todo", deps=[4]), row(6, "pr", pr="22", note="利用者の判断待ちは解消した（承認）"),
                            row(7, "pr", pr="23", note="利用者の判断待ち：全角")])
        fake_gh(env, {20: pr_json(), 21: pr_json(state="MERGED"), 22: pr_json(), 23: pr_json()})
        items = run_reach(mod, env)
        check("到達: まとめの代表の判断待ちで、同じ PR の行も依存する周も止まる",
              at(items, "到達 #2")[0] == mod.ACTION and at(items, "到達 #3")[0] == mod.ACTION, bad)
        check("到達: 判断待ちの印があっても PR がマージ済みなら進む",
              at(items, "到達 #4")[0] == mod.GOOD and at(items, "到達 #5")[0] == mod.GOOD, bad)
        check("到達: コロンの無い「利用者の判断待ち…」は印にしない", at(items, "到達 #6")[0] == mod.GOOD, bad)
        check("到達: 全角のコロンの印も読む", at(items, "到達 #7")[0] == mod.ACTION, bad)
        # 衝突と判断待ちが重なれば両方を出す・blocked のまとめは代表の印を読む・番号でない PR の欄の進行中の行は判定できない
        cruise_ledger(env, [row(1, "pr", pr="30", note="利用者の判断待ち: P1"), row(2, "pr", pr="31", note="利用者の判断待ち: P2"),
                            row(3, "blocked", group="3", note="利用者の判断待ち: Q"), row(4, "blocked", group="3"),
                            row(5, "impl", pr="https://github.com/o/r/pull/11")])
        fake_gh(env, {30: pr_json(mergeable="CONFLICTING"), 31: pr_json(state="CLOSED")})
        items = run_reach(mod, env)
        check("到達: 衝突と判断待ちが重なれば両方を出す", "衝突" in at(items, "到達 #1")[1]
              and "利用者の判断待ち" in at(items, "到達 #1")[1], bad)
        check("到達: 閉じた PR と判断待ちが重なれば両方を出す", "閉じている" in at(items, "到達 #2")[1]
              and "利用者の判断待ち" in at(items, "到達 #2")[1], bad)
        check("到達: blocked のまとめの別の行も代表の判断待ちを出す", at(items, "到達 #4")[1].startswith("利用者の判断待ち"), bad)
        check("到達: 番号でない PR の欄の進行中の行は判定できない", at(items, "到達 #5")[0] == mod.UNKNOWN, bad)

    # マージの線の判定（#490 の受入基準 1 の「マージの線」）
    with scenario(script) as env:
        env.all_good()
        rows = [row(1, "pr", pr="10")]
        fake_gh(env, {10: pr_json()})
        cases = []
        dist = "マージの反映: ドキュメントとプラグインの配布\n"
        for label, md, kwargs, want in (
                ("配布の宣言で印あり", dist, {"source": MARKED}, mod.GOOD),
                ("配布の宣言で印なし", dist, {}, mod.ACTION),
                ("配布の宣言で、線が .claude/dev-loop.md にだけある", dist + "不在の線: マージ = 関門を通ればマージ\n",
                 {"merge": None, "source": MARKED}, mod.ACTION),
                ("台帳の線が止まる（.claude/dev-loop.md より先に読む）",
                 "マージの反映: ドキュメントのみ\n不在の線: マージ = 関門を通ればマージ\n", {"merge": "止まる"}, mod.ACTION),
                ("台帳に線が無く .claude/dev-loop.md に 1 本", "マージの反映: ドキュメントのみ\n不在の線: マージ = 関門を通ればマージ\n",
                 {"merge": None}, mod.GOOD),
                ("台帳に線が無く .claude/dev-loop.md に 2 本",
                 "マージの反映: ドキュメントのみ\n不在の線: マージ = 関門を通ればマージ\n不在の線: マージ = 関門を通ればマージ\n",
                 {"merge": None}, mod.ACTION),
                ("宣言が無くカタログも無い", "", {}, mod.UNKNOWN),
                ("宣言が 2 本", "マージの反映: ドキュメントのみ\nマージの反映: ドキュメントのみ\n", {}, mod.UNKNOWN),
                ("フェンスの中の宣言は読まない", "```\nマージの反映: ドキュメントのみ\n```\n", {}, mod.UNKNOWN),
                ("マージを利用者が打つ（user_ops）", "マージの反映: ドキュメントのみ\n",
                 {"user_ops": ["python3 /x/merge-pr.py"]}, mod.ACTION)):
            env.write(env.project / ".claude" / "dev-loop.md", md)
            cruise_ledger(env, rows, **kwargs)
            items = run_reach(mod, env)
            cases.append((label, at(items, "マージの線")[0], want, at(items, "到達 #1")[0]))
        for label, got, want, row_status in cases:
            check(f"マージの線: {label}", got == want, bad)
            check(f"マージの線: {label}——PR の周の到達も同じ向き",
                  row_status == {mod.GOOD: mod.GOOD, mod.ACTION: mod.ACTION, mod.UNKNOWN: mod.UNKNOWN}[want], bad)
        # 居る cruise: マージは利用者が承認する——要対処にせず、人が見る
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, rows + [row(2, "todo", deps=[1]), row(3, "todo", deps=[4], group="3"),
                                   row(4, "todo", group="3")])
        items = run_reach(mod, env, present=True)
        check("居る cruise: まとめの中の依存は待たない（代表も着手できる）", at(items, "到達 #3")[1].startswith("着手できる"), bad)
        check("居る cruise: マージの線は人が見る", at(items, "マージの線")[0] == mod.HUMAN, bad)
        check("居る cruise: PR の周と依存する周は人が見る（承認を待つ）",
              at(items, "到達 #1")[0] == mod.HUMAN and at(items, "到達 #2")[0] == mod.HUMAN
              and "依存先のマージを待つ" in at(items, "到達 #2")[1], bad)

    # マージ前の判断の線の古い値を名指しする（#1242 の受入基準 1）。陽性対照: 新しい値・止まる・線が無い・居る・マージの線が効かないでは出さない
    with scenario(script) as env:
        env.all_good()
        rows = [row(1, "pr", pr="10"), row(2, "todo", deps=[1])]
        fake_gh(env, {10: pr_json()})
        docs = "マージの反映: ドキュメントのみ\n"
        old, new = "推奨で決めて起票", "推奨で決めて起票（後退・未達を含む）"
        results = {}
        for label, md, kwargs, present in (
                ("古い値・マージの線が効く", docs, {"decision": old}, False),
                ("古い値・マージの線が判定できない", "", {"decision": old}, False),
                ("新しい値", docs, {"decision": new}, False),
                ("止まる", docs, {"decision": "止まる"}, False),
                ("線が無い", docs, {}, False),
                ("古い値・居る cruise", docs, {"decision": old}, True),
                ("古い値・マージの線が止まる", docs, {"decision": old, "merge": "止まる"}, False),
                ("古い値・マージを利用者が打つ", docs, {"decision": old, "user_ops": ["gh pr merge 10"]}, False)):
            env.write(env.project / ".claude" / "dev-loop.md", md)
            ledger = cruise_ledger(env, rows, **kwargs)
            before = ledger.read_bytes()
            items = run_reach(mod, env, present=present)
            results[label] = (at(items, "マージ前の判断の線"), at(items, "到達 #1"), ledger.read_bytes() == before,
                              mod.exit_code(items))
        named, _row, kept, _code = results["古い値・マージの線が効く"]
        check("マージ前の判断の線: 古い値で名指しする（人が見る）", named[0] == mod.HUMAN, bad)
        check("マージ前の判断の線: 新しい値と止まる場面を名指しする",
              "推奨で決めて起票（後退・未達を含む）" in named[1] and "後退の分け方の 3" in named[1]
              and "と満たしていない受入基準では" in named[1], bad)
        check("マージ前の判断の線: 満たしていない受入基準は周が直さなかったものだけ止まると言う（#1332・#1335）",
              "周が直さなかったものと、当て直しで後退が残った・出たものが止まる" in named[1], bad)
        check("マージ前の判断の線: 当て直しの後に残った後退でない指摘は古い値でも推奨に回ると言う（#1335）",
              "古い値でも推奨に回る" in named[1] and "当て直しの後に残った指摘" in named[1], bad)
        check("マージ前の判断の線: 新しい値でも「止める」の判断は止まると言う（約束しすぎない）",
              "新しい値でも止まる" in named[1] and "CI が緑でない" in named[1], bad)
        check("マージ前の判断の線: 台帳を書き換えない", all(r[2] for r in results.values()), bad)
        check("マージ前の判断の線: 周の到達は変えない（マージまで進む見込みのまま）", _row[0] == mod.GOOD, bad)
        check("マージ前の判断の線: 要対処にしない（終了コード 0 のまま）", _code == 0, bad)
        check("マージ前の判断の線: マージの線が判定できなくても名指しする",
              results["古い値・マージの線が判定できない"][0][0] == mod.HUMAN, bad)
        for label in ("新しい値", "止まる", "線が無い", "古い値・居る cruise", "古い値・マージの線が止まる", "古い値・マージを利用者が打つ"):
            check(f"マージ前の判断の線: {label}では名指ししない", results[label][0][0] is None, bad)

    # 依存を辿る・止まっている周（#490 の 2・4）
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, [row(1, "await", note="gh workflow run x を打つ" + "。打った後に周が続ける" * 10), row(2, "todo", deps=[1]),
                            row(3, "todo", deps=[2]), row(4, "blocked", note="利用者の判断待ち: 直すか"),
                            row(5, "blocked", note="BLOCKED: 実機"), row(6, "dropped"), row(7, "todo", deps=[6]),
                            row(8, "merged", note="落ちた: 別のファイル", group="9"), row(9, "merged", group="9"),
                            row(10, "todo", deps=[8]), row(11, "todo", deps=[12], group="11"),
                            row(12, "todo", group="11"), row(13, "todo", deps=[4, 1]),
                            row(14, "todo", deps=[9, 4]), row(21, "todo", group="21"),
                            row(22, "todo", deps=[4], group="21")])
        items = run_reach(mod, env)
        check("到達: 利用者の操作待ちは止まる", at(items, "到達 #1")[0] == mod.ACTION
              and "利用者の操作待ち" in at(items, "到達 #1")[1], bad)
        check("到達: 依存の依存が止まれば始まらず、止まる元を名指しする",
              at(items, "到達 #3")[0] == mod.ACTION and "#2" in at(items, "到達 #3")[1]
              and "元: #1" in at(items, "到達 #3")[1], bad)
        check("到達: 利用者の判断待ち（blocked）は印のまま出す", at(items, "到達 #4")[1].startswith("利用者の判断待ち"), bad)
        check("到達: ほかの blocked は止まっている", at(items, "到達 #5")[0] == mod.ACTION
              and "止まっている" in at(items, "到達 #5")[1], bad)
        check("到達: 取り下げに依存する周は始まらない", at(items, "到達 #7")[0] == mod.ACTION
              and "取り下げ" in at(items, "到達 #7")[1], bad)
        check("到達: 取り残された行を名指しし、依存する周は始まらない",
              at(items, "到達 #8")[0] == mod.ACTION and at(items, "到達 #10")[0] == mod.ACTION, bad)
        check("到達: まとめの中の依存は済んだと読む", at(items, "到達 #11")[0] == mod.GOOD, bad)
        check("到達: 依存先の 1 つが止まれば、ほかが進んでも始まらない",
              at(items, "到達 #13")[0] == mod.ACTION and "#4" in at(items, "到達 #13")[1], bad)
        check("到達: マージ済みと止まる依存先が混ざれば、止まるほうで始まらない",
              at(items, "到達 #14")[0] == mod.ACTION and "#4" in at(items, "到達 #14")[1], bad)
        check("到達: まとめの行は、まとめの別の行の外への依存が止まれば始まらない",
              at(items, "到達 #21")[0] == mod.ACTION and "#4" in at(items, "到達 #21")[1], bad)
        check("到達: 長い note は切って出す",
              len(at(items, "到達 #1")[1]) <= len("利用者の操作待ち: ") + mod.NOTE_WIDTH + 1, bad)

    # 台帳を渡していない・読めない・何も書かない
    with scenario(script) as env:
        env.all_good()
        stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None,
                                  env=dict(SESSION_ENV), cruise=True, present=True, cwd=env.project)
        check("到達: 台帳を渡さなければ判定できない（通過と読まない）",
              status_of(items, "到達できる範囲") == [mod.UNKNOWN], bad)
        git(env.project, "init", "-q")
        check("到達: 台帳が無ければ判定できない",
              [s for s, *_ in run_reach(mod, env, name="nosuch")] == [mod.UNKNOWN], bad)
        check("到達: 名前の形が違えば判定できない",
              [s for s, *_ in run_reach(mod, env, name="../x")] == [mod.UNKNOWN], bad)
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, [row(1, "pr", pr="10"), row(2, "todo", deps=[1])])
        fake_gh(env, {10: pr_json()})
        before = {p: p.read_bytes() for p in Path(env.home).parent.rglob("*") if p.is_file() and ".git" not in p.parts}
        run_reach(mod, env)
        after = {p: p.read_bytes() for p in Path(env.home).parent.rglob("*") if p.is_file() and ".git" not in p.parts}
        check("到達: 台帳もほかのファイルも書かない", before == after, bad)

    # 輪のある台帳（#761）——#736 で `outcome` の輪の守りを外したので、安全は `ledger.load`（`validate`）だけに乗っている。
    # 行ごとの輪（1 → 2 → 1）と、まとめ越しの輪（まとめ {1, 2} → 3 → 2。行ごとには輪が無い）を、どちらも「読めなかった」の 1 項目にする
    cycles = {
        "cyc-row": [row(1, "todo", deps=[2]), row(2, "todo", deps=[1])],
        "cyc-group": [row(1, "todo", deps=[3], group="1"), row(2, "todo", group="1"), row(3, "todo", deps=[2])],
    }
    with scenario(script) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        for name, rows in cycles.items():
            cruise_ledger(env, rows, name=name)
        # **陽性対照**: `load` の `validate` を外した `ledger.py` の写しでは、同じ試料が 1 項目にならない
        # （`outcome` が輪を辿って `RecursionError`）——試料が輪を判別していることを、毎回ここで見る
        unguarded = env.home.parent / "unguarded"
        unguarded.mkdir()
        assert_not_real_home(unguarded)
        lsrc = (script.parent / "ledger.py").read_text(encoding="utf-8")
        call = "    try:\n        validate(data)\n    except Refused as exc:\n        raise Unknown(f\"台帳の中身"
        check("到達: 輪の陽性対照——ledger.py の load に validate の呼び出しが 1 つだけある", lsrc.count(call) == 1, bad)
        (unguarded / "ledger.py").write_text(lsrc.replace(call, call.replace("validate(data)", "pass")), encoding="utf-8")
        (unguarded / script.name).write_bytes(script.read_bytes())
        unguarded_mod = load(unguarded / script.name)

        def reach_or_error(m, name):
            try:
                return run_reach(m, env, name=name)
            except RecursionError:
                return "RecursionError"

        for name in cycles:
            got = reach_or_error(mod, name)
            one = (isinstance(got, list) and len(got) == 1 and got[0][:2] == (mod.UNKNOWN, mod.REACH_SUMMARY)
                   and f"台帳 {name} を読めなかった" in got[0][2] and "循環" in got[0][2])
            check(f"到達: 輪のある台帳（{name}）は「台帳を読めなかった」の 1 項目だけ", one, bad)
            check(f"到達: 輪の陽性対照——validate を外した ledger.py では {name} が 1 項目にならない",
                  reach_or_error(unguarded_mod, name) != got, bad)

    noninteractive_scenarios(mod, bad)
    since_last_scenarios(mod, script, bad)
    dependency_path_scenarios(mod, bad)
    return bad


def dependency_path_scenarios(mod, bad):
    """依存の取得経路（#996）: 設定が無ければ要対処・読めなければ判定できない・見つかっても人が見る。「良い」は出さない。"""
    seen = []

    def dep(env, **files):
        for rel, body in files.items():
            f = env.project / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            (f.write_bytes if isinstance(body, bytes) else f.write_text)(body)

    def items_of(env):
        code, items, out = run(mod, env)
        got = [(st, n, d) for st, n, d, *_ in items if n.startswith(mod.DEPENDENCY_PATH)]
        seen.extend(got)
        return code, got

    with scenario(SCRIPT) as env:
        env.all_good()
        code, got = items_of(env)
        check("依存: 依存の定義が無ければ項目を出さず、終了コードは変えない", got == [] and code == 0, bad)
        locked = env.project / "locked"
        locked.mkdir()
        locked.chmod(0)
        try:
            code, got = items_of(env)
        finally:
            locked.chmod(0o755)
        check("依存: 依存の定義が無ければ、走査に失敗しても出さない", got == [] and code == 0, bad)
        dep(env, **{"node_modules/x/package.json": "{}", ".hidden/package.json": "{}"})
        code, got = items_of(env)
        check("依存: node_modules と . で始まるディレクトリには入らない", got == [] and code == 0, bad)
    with scenario(SCRIPT) as env:
        env.all_good()
        dep(env, **{"package.json": "{}"})
        code, got = items_of(env)
        check("依存: npm の定義があり設定が無ければ要対処", [g[0] for g in got] == [mod.ACTION] and code == 1
              and "npm 系" in got[0][1], bad)
        dep(env, **{".npmrc": "registry=https://registry.npmjs.org/\n"})
        code, got = items_of(env)
        check("依存: 既定のレジストリはプロキシに数えない", [g[0] for g in got] == [mod.ACTION], bad)
        dep(env, **{".npmrc": "registry=https://proxy.example.invalid/npm/\n"})
        code, got = items_of(env)
        check("依存: プロキシの registry があれば人が見る（良いにしない）",
              [g[0] for g in got] == [mod.HUMAN] and "registry" in got[0][2] and code == 0, bad)
        dep(env, **{".npmrc": "ignore-scripts=true\n", "bunfig.toml": "[install]\nregistry = \"https://registry.npmjs.org/\"\n"})
        code, got = items_of(env)
        check("依存: ignore-scripts=true も設定に数える", [g[0] for g in got] == [mod.HUMAN], bad)
        dep(env, **{".npmrc": b"\xff\xfe registry=x"})
        code, got = items_of(env)
        check("依存: 設定を読めなければ判定できない", [g[0] for g in got] == [mod.UNKNOWN] and code == 2, bad)
    with scenario(SCRIPT) as env:
        env.all_good()
        dep(env, **{"package.json": "{}", "bunfig.toml": "[install]\nregistry = \"https://registry.npmjs.org/\"\n"})
        code, got = items_of(env)
        check("依存: bunfig.toml の既定のレジストリはプロキシに数えない", [g[0] for g in got] == [mod.ACTION], bad)
    with scenario(SCRIPT) as env:
        env.all_good()
        dep(env, **{"web/package.json": "{}", "web/.npmrc": "before=2026-01-01\n"})
        code, got = items_of(env)
        check("依存: 下の階層の定義は、その場所の設定で人が見る", [g[0] for g in got] == [mod.HUMAN], bad)
        dep(env, **{"api/package.json": "{}"})
        code, got = items_of(env)
        check("依存: 設定の無い場所が 1 つでもあれば要対処で、その場所を名指す",
              [g[0] for g in got] == [mod.ACTION] and "api" in got[0][2] and "web" not in got[0][2], bad)
        dep(env, **{".npmrc": "registry=https://proxy.example.invalid/\n"})
        code, got = items_of(env)
        check("依存: 根の設定は下の階層にも数える", [g[0] for g in got] == [mod.HUMAN], bad)
    with scenario(SCRIPT) as env:
        env.all_good()
        dep(env, **{"pyproject.toml": "[project]\nname = 'x'\n"})
        code, got = items_of(env)
        check("依存: Python の定義があり設定が無ければ要対処", [g[0] for g in got] == [mod.ACTION] and "Python" in got[0][1], bad)
        dep(env, **{"uv.toml": "index-url = \"https://pypi.org/simple\"\n[[index]]\nurl = \"https://download.pytorch.org/whl/cpu\"\n"})
        code, got = items_of(env)
        check("依存: 既定の PyPI と追加の index は設定に数えない", [g[0] for g in got] == [mod.ACTION], bad)
        (env.project / "uv.toml").unlink()
        dep(env, **{"requirements/base.txt": "x\n"})
        code, got = items_of(env)
        check("依存: requirements/ の下も依存の定義に数える", [g[0] for g in got] == [mod.ACTION] and "requirements" in got[0][2], bad)
        (env.project / "requirements" / "base.txt").unlink()
        dep(env, **{"pip.conf": "[global]\nindex-url = https://proxy.example.invalid/simple\n"})
        code, got = items_of(env)
        check("依存: プロジェクトの pip.conf は設定に数えない（pip が読まない）", [g[0] for g in got] == [mod.ACTION], bad)
        (env.project / "pip.conf").unlink()
        dep(env, **{"pyproject.toml": "[project]\nname = 'x'\n[tool.uv]\nexclude-newer = \"2026-01-01T00:00:00Z\"\n"})
        code, got = items_of(env)
        check("依存: exclude-newer があれば人が見る", [g[0] for g in got] == [mod.HUMAN] and "exclude-newer" in got[0][2], bad)
    with scenario(SCRIPT) as env:
        env.all_good()
        dep(env, **{"go.mod": "module x\n"})
        code, got = items_of(env)
        check("依存: 設定を読まない生態系は人が見る", [g[0] for g in got] == [mod.HUMAN] and "go" in got[0][2] and code == 0, bad)
        locked = env.project / "locked"
        locked.mkdir()
        locked.chmod(0)
        try:
            code, got = items_of(env)
        finally:
            locked.chmod(0o755)
        check("依存: 依存の定義があって走査に失敗したら判定できない", mod.UNKNOWN in [g[0] for g in got] and code == 2, bad)
        _, items = run_cruise(mod, env, present=True)[:2]
        check("依存: --present では出さない", not [n for _s, n, *_ in items if n.startswith(mod.DEPENDENCY_PATH)], bad)
    check("依存: どの場合も「良い」を出さない", seen and all(st != mod.GOOD for st, *_ in seen), bad)
    check("依存: 依存のファイルの一覧を写さない（check-deps-declared.py を読む）",
          "package-lock.json" not in SCRIPT.read_text(encoding="utf-8"), bad)


def notification_layer_scenarios(mod, bad):
    """通知の 2 キーを settings の層から読み、無いときだけグローバル設定に落とす（#822。本体 2.1.318 の gi() の順）。"""
    base = {"permissions": {"allow": ["Bash(git push:*)", "Bash(gh pr merge *)"]},
            "autoContinueAtUsageLimit": True, "askUserQuestionTimeout": "10m"}
    on = {"agentPushNotifEnabled": True, "inputNeededNotifEnabled": True}
    off = {"agentPushNotifEnabled": False, "inputNeededNotifEnabled": False}
    agent = "agentPushNotifEnabled"
    with scenario(SCRIPT) as env:
        # Issue の症状: /config が user の settings に true を書き、グローバル設定にはキーが無い
        env.user({**base, **on})
        env.global_config({})
        code, items, _ = run(mod, env)
        check("通知: user の settings の true を良いと読む",
              status_of(items, "通知（") == [mod.GOOD, mod.GOOD] and "（user）" in detail_of(items, agent), bad)
        # settings の層に値があれば、グローバル設定は判定に使わない
        env.global_config(off)
        _, items, _ = run(mod, env)
        check("通知: user の true がグローバル設定の false に勝つ", status_of(items, agent) == [mod.GOOD], bad)
        env.global_config("{ 壊れた")
        _, items, _ = run(mod, env)
        check("通知: user に値があれば、壊れたグローバル設定で判定できないにしない", status_of(items, agent) == [mod.GOOD], bad)
        env.user({**base, **off})
        env.global_config(on)
        _, items, _ = run(mod, env)
        check("通知: user の false がグローバル設定の true に勝つ（要対処）", status_of(items, agent) == [mod.ACTION], bad)
        # どの層にも無ければグローバル設定に落とす
        env.user(base)
        _, items, _ = run(mod, env)
        check("通知: settings に無ければグローバル設定の true を読む",
              status_of(items, agent) == [mod.GOOD] and "グローバル設定" in detail_of(items, agent), bad)
        # どこにも無ければ要対処で、既定がオフだと言う
        env.global_config({})
        code, items, _ = run(mod, env)
        check("通知: どこにも無ければ要対処で、既定はオフと言う",
              status_of(items, "通知（") == [mod.ACTION, mod.ACTION] and "既定はオフ" in detail_of(items, agent) and code == 1, bad)
        # 層の順（本体の gi() は project・local も読む——自動継続の EM() とは違う）
        env.project_settings(on)
        _, items, _ = run(mod, env)
        check("通知: project の settings の true を読む", status_of(items, agent) == [mod.GOOD], bad)
        env.local(off)
        _, items, _ = run(mod, env)
        check("通知: local の false が project の true に勝つ", status_of(items, agent) == [mod.ACTION], bad)
        flag = env.write(env.project / "flag.json", on)
        _, items, _ = run(mod, env, flag=flag)
        check("通知: flag の true が local の false に勝つ", status_of(items, agent) == [mod.GOOD], bad)
        managed = env.write(env.project / "managed.json", off)
        _, items, _ = run(mod, env, flag=flag, managed=managed)
        check("通知: managed の false が flag の true に勝つ", status_of(items, agent) == [mod.ACTION], bad)
        (env.project / "managed-settings.d").mkdir()
        env.write(env.project / "managed-settings.d" / "10.json", on)
        _, items, _ = run(mod, env, flag=flag, managed=managed)
        check("通知: managed-settings.d の true が managed の false に勝つ", status_of(items, agent) == [mod.GOOD], bad)
    with scenario(SCRIPT) as env:
        # project・local は user より上（本体の ri の並び）——user だけを入れ替えた順では落ちる
        env.user({**base, **off})
        env.project_settings(on)
        _, items, _ = run(mod, env)
        check("通知: project の true が user の false に勝つ", status_of(items, agent) == [mod.GOOD], bad)
        env.user({**base, **on})
        env.project_settings({})
        env.local(off)
        _, items, _ = run(mod, env)
        check("通知: local の false が user の true に勝つ", status_of(items, agent) == [mod.ACTION], bad)
    with scenario(SCRIPT) as env:
        # 値を見つける前に読めない層を通ったら判定できない
        env.user({**base, **on})
        _, items, _ = run(mod, env, flag=env.project / "no-such-flag.json")
        check("通知: 読めない flag の層を通ったら、user の true でも判定できない", status_of(items, agent) == [mod.UNKNOWN], bad)
        env.user("{ 壊れた")
        env.global_config(on)
        _, items, _ = run(mod, env)
        check("通知: 壊れた user の settings を通ったら、グローバル設定の true でも判定できない",
              status_of(items, agent) == [mod.UNKNOWN], bad)
        env.local(on)
        _, items, _ = run(mod, env)
        check("通知: 読めない層が値のある層より下なら判定に使わない（local の true は良い）",
              status_of(items, agent) == [mod.GOOD], bad)
        env.local({})
        # 厳密に
        env.user({**base, "agentPushNotifEnabled": "true", "inputNeededNotifEnabled": 1})
        _, items, _ = run(mod, env)
        check("通知: settings の文字列 \"true\"・1 は良いにしない", status_of(items, "通知（") == [mod.ACTION, mod.ACTION], bad)
        # CLAUDE_CONFIG_DIR の settings.json も user の層
        alt = env.home.parent / "alt"
        alt.mkdir()
        assert_not_real_home(alt)
        env.write(alt / "settings.json", {**base, **on})
        _, items, _ = run(mod, env, environ={**SESSION_ENV, "CLAUDE_CONFIG_DIR": str(alt)})
        check("通知: CLAUDE_CONFIG_DIR の settings.json の true を読む", status_of(items, "通知（") == [mod.GOOD, mod.GOOD], bad)
        # 非対話の起動でも、添える値は settings の層から解決した値
        env.user({**base, **on})
        env.global_config({})
        code, items, _ = run(mod, env, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})
        check("通知: 非対話でも settings の層の値を添える",
              status_of(items, "通知") == [mod.HUMAN] and "agentPushNotifEnabled: true（user）" in detail_of(items, "通知"), bad)


def noninteractive_scenarios(mod, bad):
    """非対話の起動（#635）: 通知の 2 項目を人が見る 1 行にする。対話・変数なし・ほかの値は今までどおり。"""
    with scenario(SCRIPT) as env:
        env.all_good()
        env.global_config({})  # 通知の 2 つとも未設定——対話なら要対処
        for entry in ("sdk-cli", "sdk-ts", "sdk-py"):
            code, items, out = run(mod, env, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": entry})
            check(f"非対話（{entry}）: 通知は人が見る 1 行", status_of(items, "通知") == [mod.HUMAN], bad)
            check(f"非対話（{entry}）: 通知で終了コードが上がらない", code == 0, bad)
            check(f"非対話（{entry}）: 非対話であることと値を言う",
                  entry in detail_of(items, "通知") and "agentPushNotifEnabled: 未設定" in detail_of(items, "通知")
                  and "inputNeededNotifEnabled: 未設定" in detail_of(items, "通知"), bad)
        env.global_config({"agentPushNotifEnabled": False, "inputNeededNotifEnabled": "yes"})
        code, items, _ = run(mod, env, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})
        check("非対話: false・真偽値でない値も人が見るで、値を添える",
              status_of(items, "通知") == [mod.HUMAN] and code == 0
              and "agentPushNotifEnabled: false" in detail_of(items, "通知") and '"yes"' in detail_of(items, "通知"), bad)
        env.global_config("{ 壊れた")
        code, items, _ = run(mod, env, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})
        check("非対話: 読めないグローバル設定も人が見る（決め手にならない）で、読めなかったと言う",
              status_of(items, "通知") == [mod.HUMAN] and code == 0 and "読めなかった" in detail_of(items, "通知"), bad)
        code, items, _ = run(mod, env, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "cli"})
        check("対話（cli）: 読めないグローバル設定は今までどおり判定できない", mod.UNKNOWN in status_of(items, "通知") and code == 2, bad)
        env.global_config({})
        for environ, name in (({**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "cli"}, "cli"), (dict(SESSION_ENV), "変数なし"),
                              ({**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "claude-vscode"}, "claude-vscode")):
            code, items, _ = run(mod, env, environ=environ)
            check(f"対話（{name}）: 未設定の通知は今までどおり 2 項目の要対処",
                  status_of(items, "通知") == [mod.ACTION, mod.ACTION] and code == 1, bad)
        code, items, _ = run_cruise(mod, env, present=True, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})
        check("非対話: --present は今までどおり通知を出さない", status_of(items, "通知") == [], bad)


def since_last_scenarios(mod, script, bad):
    """`--since-last`（#635）: 前回の記録と同じ項目を 1 行に縮め、台帳の隣にだけ書く。"""
    def cycle(env, environ=None):
        stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None,
                                  env=environ if environ is not None else dict(SESSION_ENV), cruise=True, present=False,
                                  cwd=env.project, ledger="issue-1", pr_view=lambda n: pr_json())
        plain = io.StringIO()
        plain_code = mod.report(stack, items, out=plain)
        try:
            previous, notes = mod.since_last(env.project, "issue-1", stack, items)
        except OSError as exc:  # 書けなかったことを例外で投げた——振る舞いの誤り
            return None, None, f"例外: {exc}", items
        buf = io.StringIO()
        code = mod.report(stack, items, out=buf, previous=previous, notes=notes)
        return code, plain_code, buf.getvalue(), items

    def files(root):
        return sorted(str(p.relative_to(root)) for p in root.rglob("*") if ".git" not in p.parts)

    with scenario(SCRIPT) as env:
        env.all_good()
        env.global_config({})  # 要対処の項目を作る（終了コードを縮めた出力から決めないかを見る）
        (env.project / ".github" / "workflows").mkdir(parents=True)  # PR 側の CI（#2081）が要対処を増やさないように
        (env.project / ".github" / "workflows" / "ci.yml").write_text("on: pull_request\n", encoding="utf-8")
        ledger = cruise_ledger(env, [row(1, "todo")])
        record = ledger.with_name("cruise-issue-1.env-check")
        before = ledger.read_bytes()
        stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None, env=dict(SESSION_ENV),
                                  cruise=True, present=False, cwd=env.project, ledger="issue-1")
        listed = files(env.project)
        mod.report(stack, items, out=io.StringIO())
        check("--since-last 無し: どこにも書かない", files(env.project) == listed and not record.exists(), bad)

        code, plain_code, out, _ = cycle(env)
        check("--since-last 初回: 全文を出し、前回の記録が無いと言う",
              "前回の記録が無い" in out and "[前回と同じ]" not in out and "[要対処] 通知（agentPushNotifEnabled）" in out, bad)
        check("--since-last 初回: 台帳の隣に記録を書く", record.exists(), bad)
        check("--since-last: 台帳を書かない", ledger.read_bytes() == before, bad)
        check("--since-last: 書くのは記録の 1 ファイルだけ",
              files(env.project) == sorted(listed + [str(record.relative_to(env.project))]), bad)

        first_updated = json.loads(record.read_text(encoding="utf-8"))["updated"]
        record.write_text(record.read_text(encoding="utf-8").replace(first_updated, "2000-01-01T00:00:00Z"), encoding="utf-8")
        code, plain_code, out, items = cycle(env)
        check("--since-last 2 回目: 同じ項目を 1 行に縮める",
              f"[前回と同じ] {len(items)} 項目" in out and "[要対処] 通知（agentPushNotifEnabled）" not in out
              and "[人が見る] モバイルの登録" not in out, bad)
        check("--since-last 2 回目: 区分ごとの数を出す", f"{mod.ACTION} 2" in out, bad)
        check("--since-last 2 回目: 縮めた要対処の名前を出す",
              f"。{mod.ACTION}: 通知（agentPushNotifEnabled）・通知（inputNeededNotifEnabled）" in out, bad)
        check("--since-last 2 回目: 前回の時刻を出す",
              "。前回 2000-01-01T00:00:00Z" in out, bad)
        check("--since-last 2 回目: 設定の層も 1 行", "設定の層: 前回と同じ" in out and "設定の層（低 → 高）" not in out, bad)
        check("--since-last: 終了コードは縮めない出力と同じ", code == plain_code == 1, bad)

        env.global_config({"agentPushNotifEnabled": True})  # 1 項目だけ変わり、1 項目が良いに変わる
        code, plain_code, out, items = cycle(env)
        check("--since-last: 変わった項目は全文で出す",
              "[良い] 通知（agentPushNotifEnabled）" in out and "[要対処] 通知（inputNeededNotifEnabled）" not in out
              and f"[前回と同じ] {len(items) - 1} 項目" in out, bad)

        env.local({})  # 設定の層の一覧だけが変わる（local が「無い」→「在る」）
        code, plain_code, out, _ = cycle(env)
        check("--since-last: 設定の層の一覧が変われば全文", "設定の層（低 → 高）" in out and "設定の層: 前回と同じ" not in out, bad)

        env.global_config({})  # 前回は良い、今回は要対処——中身と区分が変われば縮めない
        code, plain_code, out, _ = cycle(env, environ={**SESSION_ENV, "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})
        check("--since-last: 前回あって今回は名前ごと無い項目を出す",
              "[前回から消えた] 2 項目: 通知（agentPushNotifEnabled）・通知（inputNeededNotifEnabled）" in out
              and "[人が見る] 通知: 非対話の起動" in out, bad)

        # 中身だけが変わる（区分・名前・直し方は同じ）——縮めない
        stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None, env=dict(SESSION_ENV),
                                  cruise=True, present=False, cwd=env.project, ledger="issue-1")
        mod.write_record(record, stack, items)
        changed = [(s, l, d + "（変わった）", f) if l == items[0][1] else (s, l, d, f) for s, l, d, f in items]
        buf = io.StringIO()
        mod.report(stack, changed, out=buf, previous=json.loads(record.read_text(encoding="utf-8")))
        check("--since-last: 中身だけ変わった項目は全文で出す",
              f"[{items[0][0]}] {items[0][1]}: {items[0][2]}（変わった）" in buf.getvalue(), bad)

        for broken in ({"format": 1, "updated": "x", "stack": "y", "items": [{"label": "x"}]},
                       {"format": 1, "updated": "x", "items": []},
                       {"format": 1, "updated": "x", "stack": "y", "items": [{"key": "k"}]}):
            record.write_text(json.dumps(broken), encoding="utf-8")
            try:
                code, plain_code, out, _ = cycle(env)
                ok = "形が違う" in out and "[前回と同じ]" not in out
            except Exception:  # 鍵の欠けた記録で落ちる
                ok = False
            check(f"--since-last: 鍵の欠けた記録では縮めない（{sorted(broken)}・{broken.get('items')}）", ok, bad)

        # 縮めた判定できないの名前・消えた項目は名前で選ぶ（#635 の 2 パス目）
        prev = {"format": 1, "updated": "2000-01-01T00:00:00Z", "stack": mod.fingerprint("\n".join(mod.stack_lines(stack))),
                "items": [{"key": mod.item_key(it), "status": it[0], "label": it[1]} for it in items]
                + [{"key": "gone", "status": mod.HUMAN, "label": "消えた項目"}]}
        extra = [(mod.UNKNOWN, "判定の項目", "読めなかった", "")]
        prev["items"].append({"key": mod.item_key(extra[0]), "status": mod.UNKNOWN, "label": "判定の項目"})
        changed = [(s, l, d + "（変わった）", f) if l == items[0][1] else (s, l, d, f) for s, l, d, f in items] + extra
        buf = io.StringIO()
        mod.report(stack, changed, out=buf, previous=prev)
        text = buf.getvalue()
        same_line = next((ln for ln in text.splitlines() if ln.startswith("[前回と同じ]")), "")
        check("--since-last: 縮めた判定できないの名前を出す",
              f"。{mod.UNKNOWN}: " in same_line and "判定の項目" in same_line.split(f"。{mod.UNKNOWN}: ", 1)[-1], bad)
        check("--since-last: 消えた項目は名前で選ぶ（中身だけ変わった項目は消えたに出さない）",
              "[前回から消えた] 1 項目: 消えた項目" in text, bad)

        for broken in ({"format": 1, "stack": "y", "items": []}, {"format": 1, "updated": "x", "stack": "y"},
                       {"format": 1, "updated": 5, "stack": "y", "items": []}):
            record.write_text(json.dumps(broken), encoding="utf-8")
            try:
                code, plain_code, out, _ = cycle(env)
                ok = "形が違う" in out
            except Exception:
                ok = False
            check(f"--since-last: updated・items の欠けた記録では縮めない（{sorted(broken)}）", ok, bad)

        record.write_text("{ 壊れた", encoding="utf-8")
        code, plain_code, out, _ = cycle(env)
        check("--since-last: 読めない記録では縮めず、読めなかったと言う",
              "前回の記録を読めなかった" in out and "[前回と同じ]" not in out and code == plain_code, bad)
        code, plain_code, out, items = cycle(env)
        data = json.loads(record.read_text(encoding="utf-8"))
        data["format"] = 99
        record.write_text(json.dumps(data), encoding="utf-8")
        code, plain_code, out, _ = cycle(env)
        check("--since-last: 形の違う記録では縮めない", "形が違う" in out and "[前回と同じ]" not in out, bad)

        plans = record.parent
        plans.chmod(0o500)  # 一時ファイルも置き換えも書けない
        try:
            code, plain_code, out, _ = cycle(env)
        finally:
            plans.chmod(0o700)
        check("--since-last: 書けなければそう言い、終了コードは変えない",
              "今回の結果を記録できなかった" in out and code == plain_code, bad)

    # --absent の再開（--since-last）でも、古い値の名指しは出る——2 回目は縮むが名前は残る（#1242）
    with scenario(SCRIPT) as env:
        env.all_good()
        env.write(env.project / ".claude" / "dev-loop.md", "マージの反映: ドキュメントのみ\n")
        cruise_ledger(env, [row(1, "todo")], decision="推奨で決めて起票")
        code, plain_code, out, _ = cycle(env)
        check("--since-last 初回: マージ前の判断の線の名指しを全文で出す",
              "[人が見る] マージ前の判断の線: 台帳の確かめた線は `マージ前の判断 = 推奨で決めて起票`（古い値）" in out, bad)
        record = env.project / ".claude" / "plans" / "cruise-issue-1.env-check"
        rec = json.loads(record.read_text(encoding="utf-8"))
        record.write_text(json.dumps({**rec, "updated": "2000-01-01T00:00:00Z"}), encoding="utf-8")
        code, plain_code, out, _ = cycle(env)
        same_line = next((ln for ln in out.splitlines() if ln.startswith("[前回と同じ]")), "")
        check("--since-last 2 回目: マージ前の判断の線は縮めても名前を出す", "マージ前の判断の線" in same_line, bad)

    check("指紋: pid の数字だけの違いは同じ", mod.item_key(("a", "b", "最寄りの claude（pid 123）", "")) ==
          mod.item_key(("a", "b", "最寄りの claude（pid 456）", "")), bad)
    check("指紋: 直し方が変われば違う", mod.item_key(("a", "b", "c", "x")) != mod.item_key(("a", "b", "c", "y")), bad)

    # 本番の経路（main）——gather を差し替え、実 HOME を読まない
    with scenario(SCRIPT) as env:
        ledger = cruise_ledger(env, [row(1, "todo")])
        record = ledger.with_name("cruise-issue-1.env-check")
        main_mod = load(script)
        main_mod.gather = lambda *a, **k: ([], [(main_mod.ACTION, "x", "y", "")])
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(io.StringIO()):
            code = main_mod.main(["--cruise", "--ledger", "issue-1", "--project", str(env.project), "--flag-settings", "/x"])
        check("main: --since-last 無しは記録を書かない", code == 1 and not record.exists(), bad)
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(io.StringIO()):
            code = main_mod.main(["--cruise", "--ledger", "issue-1", "--project", str(env.project), "--flag-settings", "/x",
                                  "--since-last"])
        check("main: --since-last は記録を書き、終了コードは同じ", code == 1 and record.exists(), bad)

        def refused():
            main_mod.gather = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("gather に届いた"))
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    main_mod.main(["--cruise", "--since-last", "--project", str(env.project), "--flag-settings", "/x"])
            except SystemExit as exc:
                return exc.code
            except RuntimeError:
                return "届いた"
            return None
        check("main: --ledger の無い --since-last は使い方の誤り（2）で、点検に進まない", refused() == 2, bad)

    # 記録の場所が別の台帳と重ならない（台帳 issue-1-env-check を上書きしない。#635 の 2 パス目）
    with scenario(SCRIPT) as env:
        cruise_ledger(env, [row(1, "todo")])
        other = cruise_ledger(env, [row(2, "todo")], name="issue-1-env-check")
        kept = other.read_bytes()
        stack, items = mod.gather(env.project, COMMANDS, None, None, env.home, "darwin", None, env=dict(SESSION_ENV),
                                  cruise=True, present=False, cwd=env.project, ledger="issue-1")
        mod.since_last(env.project, "issue-1", stack, items)
        check("記録の場所: 別の台帳（<名前>-env-check）を上書きしない", other.read_bytes() == kept, bad)

    # 記録の場所: worktree の中から回しても、メインの作業ツリーの台帳の隣
    with scenario(SCRIPT) as env:
        cruise_ledger(env, [row(1, "todo")])
        git(env.project, "commit", "-q", "--allow-empty", "-m", "x")
        tree = env.project.parent / "wt"
        git(env.project, "worktree", "add", "-q", str(tree))
        check("記録の場所: worktree からでもメインの作業ツリー",
              mod.record_path(tree, "issue-1") == (env.project / ".claude" / "plans" / "cruise-issue-1.env-check").resolve()
              or mod.record_path(tree, "issue-1") == env.project / ".claude" / "plans" / "cruise-issue-1.env-check", bad)


MUTATIONS = {
    # PR 側の CI（#2081）
    "PR 側の CI: ワークフローが無くても出さない": (
        "    if not files:\n        return [(kind, PR_CI,", "    if not files:\n        return [(GOOD, PR_CI,"),
    "PR 側の CI: コメントの中の pull_request を数える": (
        "PR_TRIGGER.search(line.split(\"#\", 1)[0])", "PR_TRIGGER.search(line)"),
    # マージ前の判断の線の古い値の名指し（#1242）
    "マージ前の判断の線: 名指しを出さない": (
        "    items = [merge_item] + decision_items(data, present, merge_kind, lg)\n",
        "    items = [merge_item]\n"),
    "マージ前の判断の線: どの値でも名指しする": (
        "    if data.get(\"lines\", {}).get(\"values\", {}).get(DECISION_KEY) != DECISION_OLD:\n",
        "    if False:\n"),
    "マージ前の判断の線: 居る cruise・マージの線が効かない周でも名指しする": (
        "    if present or merge_kind not in (\"merge\", \"unknown\"):\n",
        "    if False:\n"),
    "マージ前の判断の線: 居る cruise でも名指しする": (
        "    if present or merge_kind not in (\"merge\", \"unknown\"):\n",
        "    if merge_kind not in (\"merge\", \"unknown\", \"user\"):\n"),
    "マージ前の判断の線: マージの線が判定できないときは名指ししない": (
        "    if present or merge_kind not in (\"merge\", \"unknown\"):\n",
        "    if present or merge_kind != \"merge\":\n"),
    "マージ前の判断の線: 要対処にする": (
        "    return [(HUMAN, DECISION_LINE,\n",
        "    return [(ACTION, DECISION_LINE,\n"),
    "マージ前の判断の線: --since-last で縮めたときに名前を落とす": (
        "            named += f\"。{HUMAN}: \" + \"・\".join(kept) if kept else \"\"\n",
        "\n"),
    "マージ前の判断の線: 新しい値でも止まるものを言わない": (
        "             \"（推奨が「止める」・推奨が無い判断と、CI が緑でない・影響範囲・宣言の外の反映・依存の表などほかの止まる条件は、新しい値でも止まる。\"\n",
        "             \"（\"\n"),
    "マージ前の判断の線: 止まる場面を名指ししない": (
        "             \"（当て直しで残った後退・直していない後退など、1・2 に当たらない後退すべて）と満たしていない受入基準では、その周がマージの前で止まる\"\n",
        "             \"では、その周がマージの前で止まる\"\n"),
    "マージ前の判断の線: 満たしていない受入基準を直さなかったものに絞らない（#1332・#1335）": (
        "             \"——満たしていない受入基準は、周がまず直して 1 回当て直し、周が直さなかったものと、当て直しで後退が残った・出たものが止まる\"\n",
        "\n"),
    "マージ前の判断の線: 当て直しの後に残ったものが推奨に回ると言わない（#1335）": (
        "             \"古い値でも推奨に回る——references/absent-lines.md の「当て直しの後に残った指摘」）。\"",
        "             \"）。\""),
    # 通知の 2 キーの層（#822）
    "通知を settings の層から読まない（グローバル設定だけ）": (
        "    value, layer = effective(stack, key)\n    if layer is not None:\n        return value, layer\n",
        "\n"),
    "通知で user を project・local より上に置く": (
        "    value, layer = effective(stack, key)\n",
        "    value, layer = effective([x for x in stack if x[0] in ('project', 'local')] + [x for x in stack if x[0] == 'user']\n"
        "                             + [x for x in stack if x[0] not in ('user', 'project', 'local')], key)\n"),
    "通知で読めない層がどこかにあれば判定できないにする": (
        "    value, layer = effective(stack, key)\n",
        "    for _n, _p, _d in stack:\n        if isinstance(_d, Unreadable):\n            return _d, _n\n"
        "    value, layer = effective(stack, key)\n"),
    "通知を自動継続と同じ層（policy・flag・user）だけから読む": (
        "    value, layer = effective(stack, key)\n",
        "    value, layer = effective(stack, key, SESSION_LAYERS)\n"),
    "通知で読めない層を飛ばしてグローバル設定に落とす": (
        "    if layer is not None:\n        return value, layer\n",
        "    if layer is not None and not isinstance(value, Unreadable):\n        return value, layer\n"),
    "settings に値があっても壊れたグローバル設定を判定に使う": (
        "    value, layer = effective(stack, key)\n",
        "    if isinstance(read_json(global_config_path(home, env)), Unreadable):\n"
        "        return read_json(global_config_path(home, env)), \"グローバル設定\"\n"
        "    value, layer = effective(stack, key)\n"),
    "どこにも無い通知を良いにする": (
        "        elif value is True:\n",
        "        elif value is True or source is None:\n"),
    "非対話で解決した値の出所を添えない": (
        'f"{json.dumps(value)}（{source}）")\n                         for key',
        'json.dumps(value))\n                         for key'),
    # 非対話の起動（#635）
    "非対話の起動でも通知を要対処にする": (
        "    entry = non_interactive(env)\n    if entry:\n",
        "    entry = non_interactive(env)\n    if False:\n"),
    "対話（cli）も非対話と読む": (
        'NON_INTERACTIVE = ("sdk-cli", "sdk-ts", "sdk-py")',
        'NON_INTERACTIVE = ("sdk-cli", "sdk-ts", "sdk-py", "cli")'),
    "非対話の見分けで sdk-ts を落とす": (
        'NON_INTERACTIVE = ("sdk-cli", "sdk-ts", "sdk-py")',
        'NON_INTERACTIVE = ("sdk-cli", "sdk-py")'),
    "非対話で読めない設定を判定できないにする": (
        '        return [(HUMAN, "通知", f"非対話',
        '        return [(UNKNOWN if any(isinstance(v, Unreadable) for _k, _u, v, _s in found) else HUMAN, "通知", f"非対話'),
    "非対話で設定の値を添えない": (
        "通知の設定は人を呼ぶ経路の決め手にならない（{shown}）",
        "通知の設定は人を呼ぶ経路の決め手にならない"),
    # --since-last（#635）
    "縮めた項目を終了コードに数えない": (
        "    code = exit_code(items)\n    print(file=out)\n",
        "    code = exit_code(shown)\n    print(file=out)\n"),
    "中身が変わっても名前が同じなら縮める": (
        '    return fingerprint("\\0".join(item))\n',
        "    return fingerprint(item[1])\n"),
    "pid の数字も指紋に入れる": (
        'PID.sub("pid N", text)',
        "text"),
    "形の違う記録でも縮める": (
        'data.get("format") == RECORD_FORMAT\n',
        "True\n"),
    "読めない記録を黙って前回なしにする": (
        '        return None, f"{path} を読めなかった: {exc}"\n',
        "        return None, None\n"),
    "書けないと例外で落ちる": (
        '    except OSError as exc:\n        return f"{path} に書けなかった: {exc}"\n',
        '    except ZeroDivisionError as exc:\n        return f"{path} に書けなかった: {exc}"\n'),
    "記録を台帳に書く": (
        '.with_name(f"cruise-{name}.env-check")',
        ""),
    "--since-last 無しでも記録する": (
        "    if args.since_last:\n        previous, notes = since_last(",
        "    if args.ledger:\n        previous, notes = since_last("),
    "--ledger の無い --since-last を受ける": (
        "    if args.since_last and args.ledger is None:\n",
        "    if False:\n"),
    "前回から消えた項目を出さない": (
        "        if gone:\n",
        "        if False:\n"),
    "縮めた要対処の名前を出さない": (
        "            print(f\"[前回と同じ] {len(same)} 項目（{counts}。前回 {previous['updated']}{named}）\"",
        "            print(f\"[前回と同じ] {len(same)} 項目（{counts}。前回 {previous['updated']}）\""),
    "前回の時刻を出さない": (
        "。前回 {previous['updated']}{named}）",
        "{named}）"),
    "中身を指紋に入れない": (
        '    return fingerprint("\\0".join(item))\n',
        '    return fingerprint("\\0".join(item[:2] + item[3:]))\n'),
    "記録の項目の鍵を見ない": (
        "            and all(isinstance(i, dict) and isinstance(i.get(\"key\"), str) and isinstance(i.get(\"label\"), str)\n                    for i in data[\"items\"])",
        "            and True"),
    "記録の設定の層の指紋を見ない": (
        ' and isinstance(data.get("stack"), str)\n',
        "\n"),
    "記録の名前を台帳と同じ拡張子にする": (
        '.with_name(f"cruise-{name}.env-check")',
        '.with_name(f"cruise-{name}-env-check.json")'),
    "縮めた判定できないの名前を出さない": (
        "                            for s in (ACTION, UNKNOWN) if any(it[0] == s for it in same))",
        "                            for s in (ACTION,) if any(it[0] == s for it in same))"),
    "前回の時刻の代わりに今の時刻を出す": (
        "。前回 {previous['updated']}{named}）",
        "。前回 {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}{named}）"),
    "記録の updated の型を見ない": (
        '            and isinstance(data.get("updated"), str)',
        "            and True"),
    "記録の items が list かを見ない": (
        '            and isinstance(data.get("items"), list)\n',
        "\n"),
    "消えた項目を指紋で選ぶ": (
        '        gone = [i["label"] for i in previous["items"] if i["label"] not in now]',
        '        gone = [i["label"] for i in previous["items"] if i["key"] not in {item_key(x) for x in items}]'),
    "設定の層を前回と比べずに縮める": (
        '    if previous is not None and fingerprint("\\n".join(stack_lines(stack))) == previous["stack"]:\n',
        "    if previous is not None:\n"),
    "宣言した操作を点検に足さない": (
        "        commands = tuple(commands) + tuple(c for c in declared if c not in commands)\n",
        "        commands = tuple(commands)\n"),
    "フェンスの中の行も宣言にする": (
        "        if fence:\n            if closes(line, *fence):",
        "        if False:\n            if closes(line, *fence):"),
    "種類の違うフェンスの記号でも閉じる": (
        "    run = len(body) - len(body.lstrip(char))\n",
        "    run = len(body) - len(body.lstrip(\"`~\"))\n"),
    "BOM を行頭に残す": (
        '.read_text(encoding="utf-8-sig")  # BOM を行頭に残さない',
        '.read_text(encoding="utf-8")'),
    "HTML コメントを除かない": (
        "                    kept, comment, rest = kept + rest[:start], True, rest[start + 4:]\n",
        "                    kept, rest = kept + rest, \"\"\n"),
    "` を含む情報文字列でもフェンスを開く": (
        '    if mark[0] == "`" and "`" in line[opened.end():]:\n',
        "    if False:\n"),
    "崩れた宣言の行を見ない": (
        "    if broken:\n",
        "    if False:\n"),
    "起動場所の案内を .git にする": (
        "{common.parent if common.name == '.git' else common}",
        "{common}"),
    "値の無い宣言の行を見ない": (
        "    if empty:\n",
        "    if False:\n"),
    "止まりうる操作から宣言した操作を落とす": (
        "        items += stoppable_items(commands)\n",
        "        items += stoppable_items(commands[:2])\n"),
    "worktree の中からの起動を良いにする": (
        "    if git_dir != common:\n",
        "    if False:\n"),
    "起動場所を判定できないとき良いにする": (
        '        return [(UNKNOWN, label, "git で worktree の中かを判定できなかった", "")]',
        '        return [(GOOD, label, "git で worktree の中かを判定できなかった", "")]'),
    "--present で許可の項目を落とす": (
        "    items += check_permissions(stack, commands, present)\n",
        "    items += [] if present else check_permissions(stack, commands, present)\n"),
    "--present でも不在の項目を出す": (
        "    if not present:\n        items += check_auto_continue(stack)\n",
        "    if True:\n        items += check_auto_continue(stack)\n"),
    "読めなかったものを空として扱う": (
        "    except ValueError as e:\n        return Unreadable(p, str(e))",
        "    except ValueError as e:\n        return {}"),
    "exists() のように読めない親を無いとする": (
        "    except (FileNotFoundError, NotADirectoryError):\n        return None\n"
        "    except (OSError, ValueError) as e:\n",
        "    except (FileNotFoundError, NotADirectoryError, OSError):\n        return None\n"
        "    except ValueError as e:\n"),
    "読めない文字コードで例外を投げる": (
        "    except (OSError, ValueError) as e:\n        # ValueError",
        "    except OSError as e:\n        # ValueError"),
    "層を低い順に見る": (
        "    for name, _path, data in reversed(stack):\n        if only is not None",
        "    for name, _path, data in stack:\n        if only is not None"),
    "自動継続を全層から読む": (
        'effective(stack, "autoContinueAtUsageLimit", SESSION_LAYERS)',
        'effective(stack, "autoContinueAtUsageLimit")'),
    "質問の待ちを全層から読む": (
        'effective(stack, "askUserQuestionTimeout", SESSION_LAYERS)',
        'effective(stack, "askUserQuestionTimeout")'),
    "managed 以外の規則も数える": (
        "    managed_only = managed_rules_only(stack)\n",
        "    managed_only = False\n"),
    "引数なしの規則で覆ったとする": (
        '        call = command + " <引数>"\n',
        "        call = command\n"),
    "ps の失敗で flag の層を積まない": (
        "    elif flag_note:\n",
        "    elif False:\n"),
    ".config.json を見ない": (
        '    candidate = config_dir(home, env) / ".config.json"\n',
        "    return legacy\n"),
    "versions の本体を claude と見ない": (
        'return p.name == "claude" or (',
        'return p.name == "claude" and ('),
    "spare を見ない": (
        '    if "--bg-spare" in argv:\n        return None, f"最寄りの claude（pid {pid}）',
        '    if False:\n        return None, f"最寄りの claude（pid {pid}）'),
    "-m・-u もスリープ防止と数える": (
        "                and prevents_idle_sleep(argv)):",
        "                and True):"),
    "読めない上の層を飛ばす": (
        "        if isinstance(data, Unreadable):\n            return data, name\n        if isinstance(data, dict) and key in data:",
        "        if isinstance(data, dict) and key in data:"),
    "読めない層があっても allow で良いにする": (
        "        elif broken:\n",
        "        elif False:\n"),
    "ask を読まない": (
        "        elif asked:\n",
        "        elif False:\n"),
    "flag のパスが無ければ未設定とする": (
        'Unreadable(path, "ファイルが無い") if data is None else data',
        "data"),
    "--settings= を拾わない": (
        '        if arg.startswith("--settings="):',
        '        if False:'),
    "最寄りの claude で止まらない": (
        "            break  # 最寄りの claude で止める",
        "            pass  # 最寄りの claude で止める"),
    "managed-settings.d を読まない": (
        "        for dropin in managed_dropins(managed_path):",
        "        for dropin in []:"),
    "disableBypassPermissionsMode を見ない": (
        'bypass_off not in ("disable", True)',
        "True"),
    "CLAUDE_CONFIG_DIR を見ない": (
        '    value = env.get("CLAUDE_CONFIG_DIR")\n',
        "    value = None\n"),
    "project と local の並びを入れ替える": (
        '    stack.append(("project", project / ".claude" / "settings.json"))\n'
        '    stack.append(("local", project / ".claude" / "settings.local.json"))\n',
        '    stack.append(("local", project / ".claude" / "settings.local.json"))\n'
        '    stack.append(("project", project / ".claude" / "settings.json"))\n'),
    "managed を flag より下に置く": (
        "    if flag_path:\n",
        "    if managed_path:\n"
        "        stack.append((\"managed\", Path(managed_path), read_json(managed_path)))\n"
        "        managed_path = None\n    if flag_path:\n"),
    "通知を truthy で見る": (
        "        elif value is True:\n",
        "        elif value:\n"),
    "まとめた caffeinate -it を数えない": (
        'r"-[dimsutw]*[tw][dimsutw]*\\d*"',
        'r"-[tw]"'),
    "allow を deny より先に見る": (
        "        if denied:\n",
        "        if denied and not allowed:\n"),
    "caffeinate -t を数える": (
        'Path(argv[0]).name == "caffeinate" and not timed_caffeinate(argv)',
        'Path(argv[0]).name == "caffeinate"'),
    "人が見るを出さない": (
        "    items += human_items(stack)\n",
        "\n"),
    "判定できないを 0 にする": (
        "    if UNKNOWN in statuses or RETRY in statuses:\n        return 2",
        "    if UNKNOWN in statuses or RETRY in statuses:\n        return 0"),
    "設定を書く": (
        "    stack = layers(project, flag_path, managed_path, home, env, flag_note)\n",
        "    stack = layers(project, flag_path, managed_path, home, env, flag_note)\n"
        "    (home / '.claude.json').write_text('{}')\n"),
    "使用中で省かれたのを要対処にする": (
        '    ("this terminal is active", RETRY,',
        '    ("this terminal is active", ACTION,'),
    "使用中を判定できないにする": (
        '    ("this terminal is active", RETRY,',
        '    ("this terminal is active", UNKNOWN,'),
    "知らない返り値を送り直させる": (
        '"送り直さない——PushNotification の返り値を言い換えずにそのまま渡し直す。それでも知らないなら版が違う"',
        '"失敗ではない。遅らせて、端末を前面から外し（別のアプリを前面に）、端末にも iPhone にも触らずに送り直す"'),
    "使用中の対処が画面ロックだけ": (
        '"失敗ではない。遅らせて、端末を前面から外し（別のアプリを前面に）、端末にも iPhone にも触らずに送り直す"),',
        '"失敗ではない。遅らせて、画面をロックし、端末からも iPhone からも離れてから送り直す"),'),
    "--push-result のあとも設定を読んで点検を出す": (
        "        return report_push(check_push_result(args.push_result))\n",
        "        push_code = report_push(check_push_result(args.push_result))\n"
        "        report(*gather(args.project or default_project(), tuple(DEFAULT_COMMANDS), args.flag_settings,\n"
        "                       args.managed_settings, Path.home(), sys.platform))\n"
        "        return push_code\n"),
    "空の --push-result を見ない": (
        "    if args.push_result is not None:\n",
        "    if args.push_result:\n"),
    "--push-result で通知の設定を読むが出さない": (
        "        return report_push(check_push_result(args.push_result))\n",
        "        check_notifications([], Path.home())\n"
        "        return report_push(check_push_result(args.push_result))\n"),
    "--push-result でスリープを見るが出さない": (
        "        return report_push(check_push_result(args.push_result))\n",
        "        check_sleep('darwin')\n"  # sys.platform を渡すと Linux の CI では何も読まずに返り、素通りする
        "        return report_push(check_push_result(args.push_result))\n"),
    "使用中の 60 秒を 30 秒にする": (
        "分からなければ最後の操作から 60 秒以内）\",",
        "分からなければ最後の操作から 30 秒以内）\","),
    "使用中の 60 秒を 160 秒にする": (  # 「60 秒以内」の部分一致では素通りする
        "分からなければ最後の操作から 60 秒以内）\",",
        "分からなければ最後の操作から 160 秒以内）\","),
    "--push-result のあと設定を読むが出さない": (
        "        return report_push(check_push_result(args.push_result))\n",
        "        gather(args.project or default_project(), tuple(DEFAULT_COMMANDS), args.flag_settings,\n"
        "               args.managed_settings, Path.home(), sys.platform)\n"
        "        return report_push(check_push_result(args.push_result))\n"),
    "/config のオフの対処を Remote Control にする": (
        '"「Push when Claude decides」（agentPushNotifEnabled）がオフ", "/config でオン"),',
        '"「Push when Claude decides」（agentPushNotifEnabled）がオフ", "作業中のセッションで /remote-control"),'),
    "Remote Control が切れた原因を /config にする": (
        '"いまのセッションが Remote Control につながっていない", "作業中のセッションで /remote-control"),',
        '"「Push when Claude decides」（agentPushNotifEnabled）がオフ", "作業中のセッションで /remote-control"),'),
    "知らない返り値を原因に出さない": (
        'f"知らない返り値: {text!r}"',
        '"知らない返り値"'),
    "送信の要求を良いにする": (
        '    ("Mobile push requested", HUMAN,',
        '    ("Mobile push requested", GOOD,'),
    "Remote Control が切れていても見ない": (
        '    ("Remote Control inactive", ACTION,',
        '    ("Remote Control inactive", HUMAN,'),
    "/config のオフを見ない": (
        '    ("mobile push is disabled in /config", ACTION,',
        '    ("mobile push is disabled in /config", GOOD,'),
    "知らない返り値を良いにする": (
        '    return [(UNKNOWN, "通知の試験", f"知らない返り値',
        '    return [(GOOD, "通知の試験", f"知らない返り値'),
    "--push-result を見ない": (
        "    if args.push_result is not None:\n",
        "    if False:\n"),
    "人が見るの Remote Control が claude rc を言わない": (
        '         "作業中のセッションで /remote-control——claude rc の待ち受けは別のセッションを起こす。"\n',
        '         "作業中のセッションで /remote-control。"\n'),
    "認証: セッションの外を判定できないにしない": (
        '    if env.get("CLAUDECODE") != "1":\n',
        "    if False:\n"),
    "認証: 消去の設定を見ない": (
        "    if env_scrubbed(env):\n",
        "    if False:\n"),
    "認証: GITHUB_ACTIONS を見ない": (
        '    return truthy(scrub) or (truthy(env.get("GITHUB_ACTIONS")) and not off)',
        "    return truthy(scrub)"),
    "認証: 消去が偽でも GITHUB_ACTIONS で消すとする": (
        '(truthy(env.get("GITHUB_ACTIONS")) and not off)',
        'truthy(env.get("GITHUB_ACTIONS"))'),
    "認証: 先に使われる認証を見ない": (
        "    if ahead:\n        return [(HUMAN, label, \", \".join(ahead) + \" がある",
        "    if False:\n        return [(HUMAN, label, \", \".join(ahead) + \" がある"),
    "認証: API キーを見ない": (
        'AHEAD_OF_TOKEN = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY")',
        'AHEAD_OF_TOKEN = ("ANTHROPIC_AUTH_TOKEN",)'),
    "認証: ANTHROPIC_AUTH_TOKEN を見ない": (
        'AHEAD_OF_TOKEN = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY")',
        'AHEAD_OF_TOKEN = ("ANTHROPIC_API_KEY",)'),
    "認証: 空白だけの API キーを数える": (
        'ahead = [name for name in AHEAD_OF_TOKEN if str(env.get(name) or "").strip()]',
        "ahead = [name for name in AHEAD_OF_TOKEN if env.get(name)]"),
    "認証: API キーの値を出す": (
        'ahead = [name for name in AHEAD_OF_TOKEN if str(env.get(name) or "").strip()]',
        'ahead = [name + "=" + str(env.get(name)) for name in AHEAD_OF_TOKEN if str(env.get(name) or "").strip()]'),
    "認証: apiKeyHelper を見ない": (
        "    if helper is not None:\n        ahead.append",
        "    if False:\n        ahead.append"),
    "認証: apiKeyHelper の読めない層を飛ばす": (
        "    if isinstance(helper, Unreadable):\n        return [unknown_item(label, helper, layer)]",
        "    if isinstance(helper, Unreadable):\n        helper = None"),
    "認証: 空白だけのトークンを長期トークンとする": (
        'if str(env.get("CLAUDE_CODE_OAUTH_TOKEN") or "").strip():',
        'if env.get("CLAUDE_CODE_OAUTH_TOKEN") is not None:'),
    "認証: トークンの値を出す": (
        '(GOOD, label, "長期トークン（CLAUDE_CODE_OAUTH_TOKEN）で起動している',
        '(GOOD, label, env["CLAUDE_CODE_OAUTH_TOKEN"] + "長期トークン（CLAUDE_CODE_OAUTH_TOKEN）で起動している'),
    "認証: 8 時間のトークンを良いにする": (
        "    return [(HUMAN if present else ACTION, label,",
        "    return [(GOOD, label,"),
    "認証: 居ても 8 時間のトークンを要対処にする": (
        "    return [(HUMAN if present else ACTION, label,",
        "    return [(ACTION, label,"),
    "認証: 起動口を案内しない": (
        ' bash {LAUNCHER} \\"/dev-loop:cruise <親> [--absent]\\" と打って起動し直す"',
        ' claude setup-token と打って起動し直す"'),
    "認証: 登録してから起動すると案内しない": (
        "（キーチェーンに未登録なら、別のタブで claude setup-token を走らせ、その場の入力に表示されたトークンを貼る——登録してから起動する。",
        "（"),
    "認証: 起動口の名前を違えるz": (
        'LAUNCHER = Path(__file__).resolve().parent / "launch-with-long-token.sh"',
        'LAUNCHER = Path(__file__).resolve().parent / "launch-long-token.sh"'),
    "認証: 使えない機能を添えない": (
        '"長期トークンでは claude.ai のコネクタ・claude.ai から届くスキル・Remote Control・Claude in Chrome が使えない（エラーは出ず黙って無い）"',
        '"長期トークン"'),
    "認証: 居る cruise で認証を出さない": (
        "    items += check_auth(stack, os.environ if env is None else env, present, ancestor)\n",
        "    items += [] if present else check_auth(stack, os.environ if env is None else env, present, ancestor)\n"),
    "認証: 認証を出さない": (
        "    items += check_auth(stack, os.environ if env is None else env, present, ancestor)\n",
        "\n"),
    "認証: 本番の経路で os.environ を読まない": (
        "    items += check_auth(stack, os.environ if env is None else env, present, ancestor)\n",
        "    items += check_auth(stack, {} if env is None else env, present, ancestor)\n"),
    "認証: 本番の経路で CLAUDECODE しか読まない": (
        "    items += check_auth(stack, os.environ if env is None else env, present, ancestor)\n",
        "    items += check_auth(stack, {k: os.environ[k] for k in ('CLAUDECODE',) if k in os.environ}"
        " if env is None else env, present, ancestor)\n"),
    "認証: Bash の環境に無ければ起動した claude の環境を見ない": (
        "    names, why = (ancestor or launcher_auth_names)()\n",
        "    names, why = frozenset(), None\n"),
    "認証: 本番の経路で起動した claude の環境を見ない": (
        "    names, why = (ancestor or launcher_auth_names)()\n",
        "    names, why = (ancestor or (lambda: (frozenset(), None)))()\n"),
    "認証: 起動した claude の環境を読めなければ 8 時間とする": (
        "    if why is not None:\n        return [(UNKNOWN, label, \"この Bash の環境に",
        "    if False:\n        return [(UNKNOWN, label, \"この Bash の環境に"),
    "認証: 祖先に claude が無ければ 8 時間とする": (
        '        return None, "祖先に claude のプロセスが見つからなかった"',
        "        return frozenset(), None"),
    "認証: spare の環境を起動した環境とする": (
        '    if "--bg-spare" in argv:\n        return None, f"最寄りの claude（pid {cpid}）は spare',
        '    if False:\n        return None, f"最寄りの claude（pid {cpid}）は spare'),
    "認証: ps の失敗を飛ばす": (
        "    if not (ok_bare and ok_full) or not bare.strip() or not full.startswith(bare):\n",
        "    if not bare.strip() or not full.startswith(bare):\n"),
    "認証: 見えない環境を空とする": (
        "    if not any(w.startswith(ENV_SEEN) for w in words):\n",
        "    if False:\n"),
    "認証: 外側の claude の環境を見る": (
        "    cpid, argv, why = nearest_claude(pid)\n    if why:\n        return None, why\n    if cpid is None:\n        return None, \"祖先に",
        "    cpid, argv, why = nearest_claude(pid)\n    while cpid and not why:\n        outer = nearest_claude(int(run(['ps', '-o', 'ppid=', '-p', str(cpid)])[1].split()[0]))\n"
        "        if outer[0] is None:\n            break\n        cpid, argv, why = outer\n    if why:\n        return None, why\n    if cpid is None:\n        return None, \"祖先に"),
    "認証: 引数を環境と読む": (
        "    words = full[len(bare):].split()\n",
        "    words = full.split()\n"),
    "認証: 引数と環境を切り分けられなくても読む": (
        "or not full.startswith(bare):\n",
        ":\n"),
    "認証: 起動した claude の環境の空の値を数える": (
        "if n in AUTH_NAMES and v}, None",
        "if n in AUTH_NAMES}, None"),
    "認証: 起動した claude の環境の先に使われる認証を見ない": (
        "    ahead = [name for name in AHEAD_OF_TOKEN if name in names]\n",
        "    ahead = []\n"),
    "認証: 起動した claude の環境を読めなかった理由に環境の文字列を入れる": (
        '        return None, f"ps が claude（pid {cpid}）の環境を読めなかった"',
        '        return None, f"ps が claude（pid {cpid}）の環境を読めなかった: {full}"'),
    "到達: 台帳を渡さなくても人が見るにする": (
        '        items += (reach_items(project, ledger, present, pr_view) if ledger else\n'
        '                  [(UNKNOWN, REACH_SUMMARY,',
        '        items += (reach_items(project, ledger, present, pr_view) if ledger else\n'
        '                  [(HUMAN, REACH_SUMMARY,'),
    "到達: main が --ledger を渡さない": (
        "cruise=args.cruise, present=args.present, ledger=args.ledger)",
        "cruise=args.cruise, present=args.present, ledger=None)"),
    "到達: --ledger を --cruise なしでも受ける": (
        "    if args.ledger is not None and not args.cruise:\n",
        "    if False:\n"),
    "到達: 衝突を止まる要因にしない": (
        '        if isinstance(info, dict) and info.get("mergeable") == "CONFLICTING":\n',
        '        if False:\n'),
    "到達: mergeable が UNKNOWN でも進むと読む": (
        '            if info.get("mergeable") != "MERGEABLE":\n',
        '            if False:\n'),
    "到達: gh の失敗を進むと読む": (
        '                return "unknown", f"PR #{n} の状態を読めなかった',
        '                return "merge", f"PR #{n} の状態を読めなかった'),
    "到達: 閉じた PR を止めない": (
        '        if isinstance(info, dict) and info.get("state") == "CLOSED":\n',
        '        if False:\n'),
    "到達: 判断待ちの印のある PR を進むと読む": (
        '        if wait:\n            return "stop", wait\n',
        '        if False:\n            return "stop", wait\n'),
    "到達: 版の取り合いを見ない": (
        "for path, prs in manifests.items() if len(prs) > 1 for n in prs}",
        "for path, prs in manifests.items() if len(prs) > 99 for n in prs}"),
    "到達: 依存を辿らない": (
        '            deps = [(d, outcome(d)) for d in dict.fromkeys(d for r in members(issue) for d in r["deps"])\n',
        '            deps = [(d, outcome(d)) for d in []\n'),
    "到達: まとめの中の依存も待つ": (
        '                    if not (issue.get("group") and rows[d].get("group") == issue["group"])]\n',
        '                    if True]\n'),
    "到達: 取り残された行を済んだと読む": (
        '        elif issue["state"] in lg.MERGED and not lg.is_stranded(issue):\n',
        '        elif issue["state"] in lg.MERGED:\n'),
    "到達: 止まる元を名指ししない": (
        'memo[number] = (worst, f"{lead}——依存先 #{d}（元: #{root} {why}）" if root != d',
        'memo[number] = (worst, f"{lead}——依存先 #{d}（{why}）" if root != d'),
    "マージの線: 台帳の線より宣言を先に読む": (
        '    if "マージ" in values:\n',
        '    if False:\n'),
    "マージの線: 線が無くても効くと読む": (
        "    if line != lg.DIST_MERGE:\n",
        "    if False:\n"),
    "マージの線: 配布の印を見ない": (
        'if origin == "台帳の確かめた線" and lg.has_dist_mark(confirmed.get("source", "")):',
        'if origin == "台帳の確かめた線":'),
    "マージの線: カタログを見ない": (
        "    if catalog:\n",
        "    if False:\n"),
    "マージの線: 宣言の無いリポジトリを効くと読む": (
        '    return "unknown", (UNKNOWN, MERGE_LINE, "`マージの反映:` の宣言が無い',
        '    return "merge", (GOOD, MERGE_LINE, "`マージの反映:` の宣言が無い'),
    "マージの線: 宣言を 2 本でも読む": (
        "reflects[0] if len(reflects) == 1 and reflects[0] in (REFLECT_DOCS, REFLECT_DIST) else None",
        "reflects[0] if reflects and reflects[0] in (REFLECT_DOCS, REFLECT_DIST) else None"),
    "マージの線: 不在の線を 2 本でも読む": (
        "(decl[0] if len(decl) == 1 else None)",
        "(decl[0] if decl else None)"),
    "マージの線: フェンスの中の宣言も読む": (
        "        lines = list(visible_lines(read_dev_loop_md(project)))\n",
        "        lines = read_dev_loop_md(project).splitlines()\n"),
    "マージの線: マージを利用者が打つ操作を見ない": (
        "    if ops:\n",
        "    if False:\n"),
    "マージの線: 居る cruise を不在と同じに読む": (
        "    if present:\n        return \"user\"",
        "    if False:\n        return \"user\""),
    "到達: まとめの行を自分の依存だけで決める": (
        'for d in dict.fromkeys(d for r in members(issue) for d in r["deps"])',
        'for d in dict.fromkeys(d for r in [issue] for d in r["deps"])'),
    "到達: 判断待ちの印をまとめの自分の行だけで見る": (
        'for r in members(issue) if r.get("note", "").startswith(JUDGE_MARKS)',
        'for r in [issue] if r.get("note", "").startswith(JUDGE_MARKS)'),
    "到達: 版の取り合いに操作待ちの行の PR も数える": (
        '        if i["state"] in IN_PROGRESS and n and n not in infos:',
        '        if i["state"] not in ("merged", "dropped") and n and n not in infos:'),
    "到達: 版の取り合いを止まると言う": (
        '                return "unknown", (f"PR {\'・\'.join(',
        '                return "stop", (f"PR {\'・\'.join('),
    "到達: 番号でない PR の欄の進行中の行を進むと読む": (
        '        if state in IN_PROGRESS and issue.get("pr", "").strip() and not n:\n',
        '        if False:\n'),
    "到達: 判断待ちの印で衝突・閉じた PR を隠す": (
        '        also = f"（ほかに: {wait}）" if wait else ""\n',
        '        also = f"（ほかに: {wait}）" if wait else ""\n        if wait:\n            return "stop", wait\n'),
    "到達: 衝突・閉じた PR に判断待ちを添えない": (
        '        also = f"（ほかに: {wait}）" if wait else ""\n',
        '        also = ""\n'),
    "到達: マージ済みの PR より判断待ちの印を先に見る": (
        '        if isinstance(info, dict) and info.get("state") == "MERGED":\n',
        '        if False:\n'),
    "到達: 判断待ちの印をコロン無しでも読む": (
        'JUDGE_MARKS = ("利用者の判断待ち:", "利用者の判断待ち：")',
        'JUDGE_MARKS = ("利用者の判断待ち",)'),
    "到達: 依存先の優先順を逆にする": (
        'KIND_ORDER = ("stop", "unknown", "user", "merge")',
        'KIND_ORDER = ("merge", "user", "unknown", "stop")'),
    # 以下 5 つは #736（#490 の 2 パス目と最後の検証で素通りした変異）
    "到達: blocked の分岐だけ判断待ちの印をコロン無しでも読む": (
        "            mark = judged(issue)  # まとめなら代表の印も読む",
        '            mark = next((r.get("note", "") for r in members(issue) if r.get("note", "").startswith("利用者の判断待ち")), "")  #'),
    "到達: 閉じた PR も版の取り合いに数える": (
        '        if isinstance(info, dict) and info.get("state") == "OPEN":\n',
        '        if isinstance(info, dict) and info.get("state") != "MERGED":\n'),
    "到達: 版の取り合いに blocked の行の PR も数える": (
        '        if i["state"] in IN_PROGRESS and n and n not in infos:',
        '        if i["state"] in (*IN_PROGRESS, "blocked") and n and n not in infos:'),
    "到達: PR の欄の前後の空白を取らずに番号を読む": (
        '        m = PR_NUMBER.fullmatch(issue.get("pr", "").strip())\n',
        '        m = PR_NUMBER.fullmatch(issue.get("pr", ""))\n'),
    "到達: 空白だけの PR の欄を番号でないと読む": (
        '        if state in IN_PROGRESS and issue.get("pr", "").strip() and not n:\n',
        '        if state in IN_PROGRESS and issue.get("pr", "") and not n:\n'),
    "到達: 閉じた・マージ済みの PR も版の取り合いに数える": (
        '        if isinstance(info, dict) and info.get("state") == "OPEN":\n',
        '        if isinstance(info, dict):\n'),
    "到達: note を切らない": (
        '    return text if len(text) <= width else text[:width] + "…"',
        "    return text"),
    # 依存の取得経路（#996）
    "依存: 見つけた設定を良いにする": (
        '            items.append((HUMAN, name, "見つけた設定: "', '            items.append((GOOD, name, "見つけた設定: "'),
    "依存: 設定が無くても人が見る": ("            items.append((ACTION, name,\n", "            items.append((HUMAN, name,\n"),
    "依存: 読めない設定を無視する": ("        if errors:\n            items.append((UNKNOWN, name,", "        if False:\n            items.append((UNKNOWN, name,"),
    "依存: 走査の失敗を無視する": ("    if walk_errors and found:\n", "    if False:\n"),
    "依存: 依存の定義が無くても走査の失敗を出す": ("    if walk_errors and found:\n", "    if walk_errors:\n"),
    "依存: 既定の PyPI をプロキシと読む": (
        r"""    ("python", "uv.toml", r"^\s*index-url\s*=\s*(?![\"']?https?://pypi\.org/simple/?[\"']?\s*$)\S", "レジストリのプロキシ（uv.toml の index-url）"),""",
        r"""    ("python", "uv.toml", r"^\s*index-url\s*=\s*\S", "レジストリのプロキシ（uv.toml の index-url）"),"""),
    "依存: --present でも出す": ("    items += check_auth(stack, os.environ if env is None else env, present, ancestor)\n",
                                "    items += check_auth(stack, os.environ if env is None else env, present, ancestor)\n"
                                "    items += check_dependency_path(project) if present else []\n"),
    "依存: 既定のレジストリをプロキシと読む": (
        r"""    ("npm", ".npmrc", r"^\s*registry\s*=\s*(?![\"']?https?://registry\.npmjs\.org/?[\"']?\s*$)\S", "レジストリのプロキシ（registry）"),""",
        r"""    ("npm", ".npmrc", r"^\s*registry\s*=\s*\S", "レジストリのプロキシ（registry）"),"""),
    "依存: bunfig.toml の既定のレジストリをプロキシと読む": (
        r"""    ("npm", "bunfig.toml", r"^\s*registry\s*=\s*(?![\"']?https?://registry\.npmjs\.org/?[\"']?\s*$)\S", "レジストリのプロキシ（bunfig.toml）"),""",
        r"""    ("npm", "bunfig.toml", r"^\s*registry\s*=\s*\S", "レジストリのプロキシ（bunfig.toml）"),"""),
    "依存: node_modules に入る": ('DEPS_SKIP_DIRS = ("node_modules", "vendor", "venv", "__pycache__")', "DEPS_SKIP_DIRS = ()"),
    "依存: 設定の無い下の階層を見逃す": ("            if not hits and not root_hits:\n", "            if False:\n"),
    "依存: 下の階層の設定を見ない": ("            hits, errs = ([], []) if d == project else guards_in(d, eco)\n",
                                    "            hits, errs = ([], [])\n"),
    "文字列の true を受ける": (
        "    if value is True:",
        "    if value:"),
}


# 変異を同時に当てるプロセスの数の上限（#494）。直列の 1 回は 405 秒（2026-10-31、負荷 3〜5 の 10 コアの macOS）だった。
# **`--jobs N` で絞る**（#749）——`check-all.py` が入れ子として親の半分を渡すので、`check-all.py --jobs 1` なら変異も 1 つずつ当てる。
# 渡された値もこの上限で切る（入れ子の値が 4 を超えても、#494 で決めた重さを超えない）。
MUTANT_JOBS_MAX = max(1, min(4, os.cpu_count() or 1))
# 変異のプールに渡す作業者の数。`main` が受けた `--jobs` で書き換える（`test-ledger.py` と同じ形——呼び出しの引数にしない。
# 引数にすると `--pool-size` の呼び出しと全部の回の呼び出しが別の行になり、後者の引数を替えても試料が見ない。#761 の 1 パス目）
MUTANT_JOBS = MUTANT_JOBS_MAX

# **受けた `--jobs` をプールが使うかを、テスト自身が見る**（#761）——プールが上限（`MUTANT_JOBS_MAX`）を使っても、
# `--jobs 1` の回の変異は 4 並列のまま走って緑になる（遅くなる・速くなるだけ）。見るのは**プールに渡した作業者の数**（設定）で、
# 実際に起きた作業者の数ではない——後者は時間で変わる。`run_mutants` がプールを作るたびに、渡した数をここに残す。
# `--pool-size` はそれを出して終わり、`check_pool_size` が自分を `--jobs` 付きで起こして突き合わせる（CI は引数なしで回すので、
# 自分で付けないと判別しない。`test-ledger.py` と同じ形——#762）:
# mutation-claim: {"file": "scripts/test-check-unattended-env.py", "old": "            max_workers=MUTANT_JOBS, mp_context", "new": "            max_workers=MUTANT_JOBS_MAX, mp_context", "red": "python3 scripts/test-check-unattended-env.py --check-pool"}
# mutation-claim: {"file": "scripts/test-check-unattended-env.py", "old": "    MUTANT_JOBS = min(opts.jobs, MUTANT_JOBS_MAX)\n", "new": "    MUTANT_JOBS = opts.jobs\n", "red": "python3 scripts/test-check-unattended-env.py --check-pool"}
pool_sizes: list[int] = []


class _MutantPool(concurrent.futures.ProcessPoolExecutor):
    """変異の作業者のプール。**渡された作業者の数を `pool_sizes` に残す**（#761）。"""

    def __init__(self, max_workers, **kwargs):
        pool_sizes.append(max_workers)
        super().__init__(max_workers, **kwargs)


def run_mutants(mutants: list[Path]) -> list[bool]:
    """変異を `MUTANT_JOBS` 人の作業者で当て、赤になったかを宣言順に返す。**`--pool-size` もここを通る**——プールを作る経路を 2 つにしない。

    **変異は別々のプロセスで同時に当てる**（#494）——シナリオは `os.environ["PATH"]` を差し替えるので、スレッドでは混ざる。
    出力は変異の宣言順（終わった順ではない）。作業者は環境を親から受け継ぐ（`main` の冒頭で `GIT_*` を外した後）。"""
    with _MutantPool(
            max_workers=MUTANT_JOBS, mp_context=multiprocessing.get_context("spawn")) as pool:
        return list(pool.map(_mutant_killed, mutants))


def check_pool_size() -> None:
    """自分を `--jobs N --pool-size` で起こし、プールに渡した作業者の数が `min(N, 上限)` かを見る（#761）。

    `--jobs 1` は「受けた値を使う」を、`--jobs 99` は「上限で切る」を判別する。**上限が 1 の環境（1 コア）では `--jobs 1` の回が判別しない**。"""
    for asked in (1, 99):
        want = min(asked, MUTANT_JOBS_MAX)
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--jobs", str(asked), "--pool-size"],
                              capture_output=True, text=True, timeout=120)
        got = proc.stdout.strip()
        ok = proc.returncode == 0 and got == str(want)
        print(f"  {'ok  ' if ok else 'FAIL'} --jobs {asked} で変異のプールに渡す作業者は {want}（出力: {got or '空'}・終了コード {proc.returncode}）")
        if not ok:
            failures.append(f"--jobs {asked} のプールの作業者")


def _mutant_killed(mutant: Path) -> bool:
    """作業者で 1 件の変異を当て、赤になったかを返す。**最初の失敗で止める**（#494）——赤かどうかは 1 つ目で決まる。
    **緑のままの変異は全シナリオを回し切る。**"""
    try:
        return bool(suite(mutant, first_failure=True))
    except _Killed:
        return True
    except RecursionError:
        # 依存を辿る変異（「まとめの中の依存も待つ」）は、まとめの行が自分のまとめの行に依存すると止まらずに辿る——
        # 本体は依存の輪の守りを持たない（`ledger.load` が輪を拒むので、正しい本体では届かない。#736）。止まらないのは壊れた振る舞いなので赤に数える
        return True


def main() -> int:
    global MUTANT_JOBS
    parser = argparse.ArgumentParser(description="check-unattended-env.py の回帰テスト")
    parser.add_argument("--jobs", type=int, default=MUTANT_JOBS_MAX,
                        help=f"変異を同時に当てるプロセスの数（既定と上限: {MUTANT_JOBS_MAX}。1 で 1 つずつ）")
    parser.add_argument("--pool-size", action="store_true",
                        help="変異のプールに渡す作業者の数を出して終わる（試料の中で使う。#761）")
    parser.add_argument("--check-pool", action="store_true",
                        help="受けた --jobs をプールが使うかだけを見る（#761。全部の回でも見る）")
    opts = parser.parse_args()
    if opts.jobs < 1:
        parser.error(f"--jobs は 1 以上: {opts.jobs}")
    MUTANT_JOBS = min(opts.jobs, MUTANT_JOBS_MAX)
    if opts.pool_size:
        run_mutants([])  # 変異が 0 件なので作業者は起きない
        print(pool_sizes[-1] if pool_sizes else "")
        return 0
    print("変異の作業者の数（#761——受けた --jobs をプールが使う）")
    check_pool_size()
    if opts.check_pool:
        return report()
    # 起動場所のテストが本物の git を走らせる——GIT_DIR などが他のリポジトリを指す環境で、そちらを読まない
    for key in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[key]
    # **`_Killed` は `BaseException` の直接の子にする**（#687・#749）——いまの経路には飲む `except Exception` が無いので、
    # `Exception` の子に戻しても他の表明は緑のまま。`KeyboardInterrupt` などの子にしても同じなので、親そのものを見る
    if _Killed.__bases__ != (BaseException,):
        print(f"  FAIL _Killed の親が BaseException だけでない（{', '.join(b.__name__ for b in _Killed.__bases__)}）")
        failures.append("_Killed は BaseException の直接の子")
    print("陽性対照（元の本体）")
    bad = suite(SCRIPT)
    for name in bad:
        print(f"  FAIL {name}")
        failures.append(name)
    if not bad:
        print("  ok   全シナリオ")

    print(f"変異テスト（{MUTANT_JOBS} 並列）")
    src = SCRIPT.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        # 本体は同じ場所の ledger.py を読む（台帳の読み方を 2 箇所に置かない）——変異の隣にも置く
        (Path(tmp) / "ledger.py").write_bytes((SCRIPT.parent / "ledger.py").read_bytes())
        # 依存の取得経路（#996）も同じ場所の check-deps-declared.py を読む
        (Path(tmp) / "check-deps-declared.py").write_bytes((SCRIPT.parent / "check-deps-declared.py").read_bytes())
        order, mutants = [], []  # order: (変異の名前, mutants の番号。置換元が 1 つでなければ None)——結果は宣言順に出す
        for i, (name, (old, new)) in enumerate(MUTATIONS.items()):
            if src.count(old) != 1:
                order.append((name, None))
                continue
            # 名前の `hash` はプロセスごとに違うので使わない——宣言順の番号で分ける
            mutant = Path(tmp) / f"m{i}.py"
            mutant.write_text(src.replace(old, new), encoding="utf-8")
            order.append((name, len(mutants)))
            mutants.append(mutant)
        verdicts = run_mutants(mutants)
        for name, k in order:
            if k is None:
                print(f"  FAIL 変異「{name}」の置換元が本体に 1 つだけ無い")
                failures.append(name)
                continue
            killed = verdicts[k]
            print(f"  {'ok  ' if killed else 'FAIL'} 変異「{name}」が{'赤になる' if killed else '緑のまま'}")
            if not killed:
                failures.append(name)

    return report()


def report() -> int:
    print()
    print("FAIL" if failures else "OK", f"（失敗 {len(failures)} 件）")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
