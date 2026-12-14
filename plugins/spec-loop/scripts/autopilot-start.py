#!/usr/bin/env python3
r"""spec-loop の autopilot の外側のループ（`autopilot-loop.py`。#850）を、長期トークンと作り直した settings で起こす起動口（#1944）。

    python3 <spec-loop の根>/scripts/autopilot-start.py <版> [--account <名前>] [--no-long-token] [--resume] [--dry-run] \
        [--managed-settings <path>] [<autopilot-loop.py に渡す引数> …] [-- <claude に足す引数> …]
    python3 <…>/autopilot-start.py [--account <名前>] --store-token|--status|--check   # 長期トークンの起動口に渡す
    python3 <…>/autopilot-start.py --install-launcher [置く場所]                         # 版を含まない起動口 spec-loop-autopilot を置く

**正本リポジトリの中（メインの作業ツリーでも worktree でもよい）で打つ。** 置いた起動口なら `spec-loop-autopilot <版> --account <名前>` と同じ。

## なぜ在るのか（#1944）

外側のループを長期トークンで回すには、`autopilot-loop.py` と dev-loop の `launch-with-long-token.sh` を、どちらもプラグインの版を含むパスで書き、
`claude -p` に渡す settings の allow に spec-loop のスクリプトを版を含む絶対パスで 1 本ずつ書く必要があった。実案件では、その allow に spec-review が使う
スクリプトが足りず（点検の一覧にも無く、点検は通った）、周の途中で拒まれて止まり、利用者が settings を手で直して `--lines` と台帳の `set` を打ち直した。
この起動口は、**起動のたびに今の版のパスで settings を作り直して点検し、通ったときだけ外側のループを起こす**——プラグインを更新しても、打つコマンドも settings も書き直さない。

## 1 回の起動（`<版>`）

0. この起動口が、Claude Code が読み込む spec-loop（`installed_plugins.json` の `installPath`）の中に無ければ 4——作る settings のパスが、`claude -p` が打つスクリプトのパスと食い違う
   （周の途中で拒まれて止まる）。記録が無い・spec-loop を記録していなければ確かめない（プラグインで入れていない）。
1. 台帳（`autopilot-ledger.py status <版>`）を見る。`done` なら何もせず 0。台帳が無ければ 3（対話で `/spec-loop:autopilot <版>` を起動して線を確かめる）。
   `stopped` なら理由と頼むことを出し、**`--resume` が無ければ 3**。読めない台帳は 4。
2. 線（`autopilot-check.py lines <版>`）がそろっていなければ 3。
3. settings を作る（`autopilot-check.py settings <版>`。何を allow・deny に置くかはその docstring の「外側のループに渡す settings」を正とする）。
   **書く先は台帳の隣の `.claude/plans/spec-autopilot-v<版>-settings.json` で、毎回上書きする**——手で直さない。足したい許可は正本の `.claude/settings.local.json` に足す。
4. 作った settings を `autopilot-check.py check <版> --flag-settings <それ>` に当てる。要対処（1）なら 5、判定できない（4）なら 4 で止まり、外側のループを起こさない。
5. 長期トークンの起動口（dev-loop の `launch-with-long-token.sh`。下の「見つけ方」）を探し、`[--account <名前>] --check` を当てる。見つからない・0 でなければ 6。
   `--no-long-token` なら探さずに素の `claude` を使う（対話ログインのトークンは 8 時間で切れる——#584）。
6. `--resume` で台帳が `stopped` だったなら、ここで `autopilot-ledger.py set <版> status=running reason= next=` を打つ（**点検が通った後だけ**）。
7. メインの作業ツリーを cwd にして、`autopilot-loop.py <版> --claude "bash <起動口> [--account <名前>]" [<渡す引数> …] -- --settings <作った settings> [<claude に足す引数> …]` に置き換わる（exec）。
   `--dry-run` なら 6・7 をせずに、起こすコマンドを 1 行出して 0。

`--managed-settings <path>` は 4 の点検に渡す（既定は `autopilot-check.py` の既定の場所。テストが実機の managed の層を読まないための口でもある）。
`autopilot-loop.py` の引数（`--max-total-usd` など）はそのまま渡す。**`--claude` と `--settings` は渡せない**（この起動口が決める。2）——
`autopilot-loop.py` は argparse の略記を受ける（`--clau` を `--claude` と読む）ので、ループに渡す引数では `--claude` の頭の部分（`--c` 以上）も拒む。

### 長期トークンの起動口の見つけ方

環境変数 `SPEC_LOOP_LONG_TOKEN_LAUNCHER` があればそのファイル。無ければ `${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/cache/claude-code-setup/dev-loop/<版>/skills/dev-loop/scripts/launch-with-long-token.sh`
のうち版の数の並びがいちばん大きいもの。**dev-loop を写さない**——起動口はキーチェーンを読み、トークンを出力に出さない守りを持っている（その docstring を正とする）。
**spec-loop だけを入れた利用者は、dev-loop を入れるか `--no-long-token` で起こす**——見つからなければ、その 2 つを出して止まる。

## `--store-token`・`--status`・`--check`

長期トークンの起動口に `[--account <名前>] <それ>` を渡して置き換わる（exec）。登録・確かめ方・終了コードは起動口の docstring を正とする。見つからなければ 6。

## `--install-launcher [置く場所]`

版を含まない起動口 `spec-loop-autopilot` を置く（既定は `~/.local/bin`）。置いたものは呼ぶたびに、Claude Code が読み込む spec-loop
（`${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/installed_plugins.json` の `spec-loop@claude-code-setup` の `installPath`。1 つに決まるときだけ）の `scripts/autopilot-start.py` を、
決まらなければ `…/plugins/cache/claude-code-setup/spec-loop/*/scripts/autopilot-start.py` のうち `sort -V` でいちばん後ろのものを `python3` で呼ぶ
（キャッシュに在る最大の版が読み込まれる版とは限らない——リポジトリの `CLAUDE.md` の「キャッシュに在ることは、読み込まれることではない」）。
**置いた起動口でないファイル・シンボリックリンク・ディレクトリが同じ名前で在れば上書きせずに 2**。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 台帳が `done`・`--dry-run` で起こせる形がそろった・`--install-launcher` で置いた。起こしたら `autopilot-loop.py`（か起動口）の終了コードになる（exec） |
| 2 | 引数が違う（版の形・`--account` の名前・渡せない引数）・`--install-launcher` で置けない |
| 3 | 利用者の操作が要る——台帳が無い・線がそろっていない・`stopped` で `--resume` が無い |
| 4 | 判定できなかった——git の外・台帳が読めない・settings を作れない・書けない・点検が判定できない |
| 5 | 点検に要対処がある（作った settings でも）——外側のループを起こしていない |
| 6 | 長期トークンの起動口が見つからない・その `--check` が 0 でない |

## 何を守り、何を守らないか

守る:

- **点検に要対処・判定できないがあれば、外側のループを起こさない**（5・4）。
- **settings は起動のたびに作り直す**——前の版のパスの settings を使わない。
- **長期トークンの起動口が無ければ、素の `claude` に落ちずに止まる**（6）——落とすのは `--no-long-token` を渡したときだけ。
- **長期トークンの起動口の `--check` が 0 でなければ止まる**（6）——キーチェーンに無い・先に使われる認証が環境にある形を、外側のループの最初の起動の前に見せる。
- **`stopped` の台帳を、`--resume` が無ければ戻さない**（3）。
- **`--resume` でも、戻すのは点検と `--check` が通った後だけ**——要対処なら `stopped` のまま（5）。
- **台帳が無い・線がそろっていなければ起こさない**（3）——線は対話の起動時の確認でだけ書く。
- **`done` の台帳では何もしない**（0。settings も書かない）。
- **`--claude`・`--settings` を渡させない——ループに渡す引数では `--claude` の略した書き方（`--clau` など）も**（2）——この起動口の決めるものを黙って上書きさせない。
- **Claude Code が読み込む spec-loop の外の起動口では起こさない**（4）——settings のパスが外れて周の途中で拒まれる。
- **`--dry-run` は台帳を書かず、外側のループを起こさない。**
- **`--install-launcher` は、置いた起動口でないファイル・シンボリックリンク・ディレクトリを上書きしない**（2）。
- **`--install-launcher` は、読めないファイルを置いた起動口と見なさない**——上書きしない（2）。
- **置いた起動口は版を含まない**——呼ぶたびに `autopilot-start.py` を探す。
- **置いた起動口は、読み込まれる版の記録（`installPath`）が 1 つに決まればそれを、キャッシュの最大の版より先に使う。**

守らない:

- **トークンの値**——読まない。`--check` の出力は起動口のもの（値を出さない守りは起動口の docstring）。
- **記録の `installPath` が 1 つに決まらないとき（user と project の scope で違う版など）に、読み込まれる版を選ぶこと**——置いた起動口はキャッシュの最大の版に落ち、
  その版が記録のどれにも無ければ起動口が 4 で止まる（どれかにあれば起こす——その scope の版と食い違うことは確かめない）。
- **記録が読み込まれる版を決めていること**——リポジトリの `CLAUDE.md` の「キャッシュに在ることは、読み込まれることではない」が、記録を書き換えたときの挙動は測っていないと言う。
- **作った settings で Claude Code が実際に許可・拒否すること**——点検と同じ近似で作り、点検で確かめるだけ。
- **判定役が中で走らせる任意の `Bash`**——settings に入らない（`autopilot-check.py` の docstring の「守らない」）。
- **起こした後のこと**——外側のループの決まり（`autopilot-loop.py` の docstring）。
- **置いた起動口の PATH**——置く場所が PATH に無ければ、その旨を出すだけ。
"""

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "autopilot-ledger.py"
CHECK = HERE / "autopilot-check.py"
LOOP = HERE / "autopilot-loop.py"
LAUNCHER_NAME = "spec-loop-autopilot"
LAUNCHER_MARK = "# autopilot-start.py --install-launcher が置いた起動口"
LONG_TOKEN_ENV = "SPEC_LOOP_LONG_TOKEN_LAUNCHER"
LONG_TOKEN_REL = Path("skills") / "dev-loop" / "scripts" / "launch-with-long-token.sh"
ACCOUNT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
TOKEN_MODES = ("--store-token", "--status", "--check")
OWN_FLAGS = ("--no-long-token", "--resume", "--dry-run")
INSTALLED_KEY = "spec-loop@claude-code-setup"  # installed_plugins.json のプラグインの鍵（#1944。読み込まれる版の記録）

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_USER = 3
EXIT_UNKNOWN = 4
EXIT_ACTION = 5
EXIT_TOKEN = 6

LAUNCHER_BODY = """#!/bin/bash
{mark}（書き直すなら --install-launcher を打ち直す）
#
#     {name} <版> [--account <名前>] [--resume] [--dry-run] [autopilot-loop.py の引数 …] [-- claude に足す引数 …]
#     {name} [--account <名前>] --store-token|--status|--check
#
# 版を含まない。呼ぶたびに、入っている spec-loop プラグインのいちばん新しい版の autopilot-start.py を探して呼ぶ。
# Claude Code が読み込む版（installed_plugins.json の installPath。1 つに決まるときだけ）を先に使い、無ければキャッシュのいちばん新しい版。
config="${{CLAUDE_CONFIG_DIR:-$HOME/.claude}}"
base="$config/plugins/cache/claude-code-setup/spec-loop"
script=$(python3 -c 'import json,os,sys
try:
    e=json.load(open(sys.argv[1]))["plugins"]["{key}"]
    s={{os.path.join(x["installPath"],"scripts","autopilot-start.py") for x in e if x.get("installPath")}}
    s={{p for p in s if os.path.isfile(p)}}
    print(s.pop() if len(s)==1 else "")
except Exception:
    print("")' "$config/plugins/installed_plugins.json" 2>/dev/null)
[ -n "$script" ] || script=$(ls -d "$base"/*/scripts/autopilot-start.py 2>/dev/null | sort -V | tail -1)
if [ -z "$script" ]; then
    echo "{name}: spec-loop プラグインの autopilot-start.py が見つからない（${{base}}）" >&2
    exit 2
fi
exec python3 "$script" "$@"
"""


class Stop(Exception):
    """起動口を止める（終了コードと理由）。"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def say(message, err=False):
    print(message, file=sys.stderr if err else sys.stdout, flush=True)


def run(argv, cwd):
    """子のプロセスを走らせ、(終了コード, 標準出力, 標準エラー)。"""
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def version_key(path):
    """キャッシュの版のディレクトリの名前を、数の並びで比べる鍵にする（数でない部分は 0 より前）。"""
    return [(1, int(p)) if p.isdigit() else (0, p) for p in re.split(r"[.\-]", path.name)]


def find_long_token():
    """長期トークンの起動口のパス（無ければ None）。見つけ方は docstring。"""
    named = os.environ.get(LONG_TOKEN_ENV)
    if named:
        return Path(named) if Path(named).is_file() else None
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "cache" / "claude-code-setup" / "dev-loop"
    try:
        found = [d for d in base.iterdir() if (d / LONG_TOKEN_REL).is_file()]
    except OSError:
        return None
    return (max(found, key=version_key) / LONG_TOKEN_REL) if found else None


def token_missing_message():
    return ("長期トークンの起動口（dev-loop の launch-with-long-token.sh）が見つからない——dev-loop プラグインを入れる"
            f"（`claude plugin install dev-loop@claude-code-setup`）か、{LONG_TOKEN_ENV} で起動口のパスを渡す。"
            "対話ログインのまま回すなら --no-long-token（トークンは 8 時間で切れる）")


def parse(argv):
    """(モード, 版 or None, account, 自分のフラグの集合, ループの引数, claude に足す引数, 置く場所)。"""
    if "--" in argv:
        cut = argv.index("--")
        argv, extra = argv[:cut], argv[cut + 1:]
    else:
        extra = []
    account = None
    managed = None
    rest = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--account":
            if i + 1 >= len(argv) or not ACCOUNT_RE.fullmatch(argv[i + 1]):
                raise Stop(EXIT_USAGE, "--account の後ろに名前を置く（英数字で始め、英数字と . _ - だけ）")
            if account is not None:
                raise Stop(EXIT_USAGE, "--account が 2 つある")
            account = argv[i + 1]
            i += 2
            continue
        if arg == "--managed-settings":
            if i + 1 >= len(argv) or managed is not None:
                raise Stop(EXIT_USAGE, "--managed-settings の後ろにパスを 1 つ置く")
            managed = argv[i + 1]
            i += 2
            continue
        if arg.startswith("--account="):
            raise Stop(EXIT_USAGE, "--account <名前> の形で渡す（= でつながない）")
        rest.append(arg)
        i += 1
    if managed is not None and rest and rest[0] in ("--install-launcher",) + TOKEN_MODES:
        raise Stop(EXIT_USAGE, f"--managed-settings は {rest[0]} と一緒に渡さない")
    if rest and rest[0] == "--install-launcher":
        if account is not None or extra or len(rest) > 2:
            raise Stop(EXIT_USAGE, "--install-launcher の後ろは置く場所 1 つだけ（--account は実行するときに渡す）")
        return "install", None, None, set(), [], [], (rest[1] if len(rest) == 2 else None)
    if rest and rest[0] in TOKEN_MODES:
        if len(rest) > 1 or extra:
            raise Stop(EXIT_USAGE, f"{rest[0]} の後ろに引数を置かない（--account <名前> は置ける）")
        return rest[0], None, account, set(), [], [], None
    if not rest:
        raise Stop(EXIT_USAGE, f"使い方: {LAUNCHER_NAME} <版> [--account <名前>] [--resume] [--dry-run] ／ "
                               f"{LAUNCHER_NAME} [--account <名前>] --store-token|--status|--check ／ --install-launcher [置く場所]")
    version = rest[0]
    if not re.fullmatch(r"[1-9][0-9]*", version):
        raise Stop(EXIT_USAGE, f"最初の引数は版の番号（正の整数。先頭に 0 を付けない。受け取った: {version!r}）")
    flags = {a for a in rest[1:] if a in OWN_FLAGS}
    loop_args = [a for a in rest[1:] if a not in OWN_FLAGS]
    for arg in loop_args + extra:
        if forbidden(arg, abbrev=arg in loop_args):
            raise Stop(EXIT_USAGE, f"{arg.split('=')[0]} は渡せない——この起動口が決める（`--claude` は略した書き方も）")
    return "run", version, account, flags, loop_args, extra, managed


def forbidden(arg, abbrev):
    """この起動口が決める引数か。`autopilot-loop.py` は argparse の略記（`--clau` を `--claude` と読む）を受けるので、
    ループに渡す引数では `--claude` の頭の部分（`--c` 以上）も拒む（#1944）。`claude` に渡す引数（`--` の後ろ）は略記を読まないので、完全な名前だけ。"""
    name = arg.split("=")[0]
    if name == "--settings":
        return True
    if abbrev:
        return len(name) >= 3 and "--claude".startswith(name)
    return name == "--claude"


def installed_paths():
    """Claude Code が読み込む spec-loop の場所（installed_plugins.json の `installPath`。#120・#1944）。
    記録が無い・spec-loop が無ければ None（プラグインで入れていない——確かめない）。読めなければ Stop(4)。"""
    path = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "installed_plugins.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise Stop(EXIT_UNKNOWN, f"読み込まれる版の記録を読めない: {path}: {exc}") from exc
    try:
        entries = data.get("plugins", {}).get(INSTALLED_KEY) or []
        paths = [Path(e["installPath"]) for e in entries if isinstance(e, dict) and e.get("installPath")]
    except (AttributeError, TypeError) as exc:
        raise Stop(EXIT_UNKNOWN, f"読み込まれる版の記録の形が違う: {path}") from exc
    return paths or None


def check_installed():
    """この起動口が、Claude Code が読み込む spec-loop の中にあるか。違えば作る settings のパスが外れる（周の途中で拒まれる）。"""
    paths = installed_paths()
    if paths is None:
        return
    here = HERE.parent.resolve()
    if here not in {p.resolve() for p in paths}:
        names = "・".join(str(p) for p in paths)
        raise Stop(EXIT_UNKNOWN, f"この起動口は {here} にあるが、Claude Code が読み込む spec-loop は {names}——作る settings のパスが外れる。"
                                 f"`claude plugin update spec-loop@claude-code-setup` で揃えるか、読み込まれる版の scripts/autopilot-start.py を使う"
                                 f"（置いた起動口は記録の installPath を先に使う）")


def main_worktree(cwd):
    code, out, err = run([sys.executable, str(LEDGER), "path", "1"], cwd)
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳の場所を決められない: {(err or out).strip()}")
    # path は <メインの作業ツリー>/.claude/plans/spec-autopilot-v1.json
    return Path(out.strip()).parent.parent.parent


def start(version, account, flags, loop_args, extra, cwd, managed=None):
    check_installed()
    project = main_worktree(cwd)
    code, out, err = run([sys.executable, str(LEDGER), "status", version], project)
    stopped = False
    if code == 5:
        say(f"台帳は done——何もしない（{out.strip()}）")
        return EXIT_OK
    if code == 3:
        say(out.strip())
        if "--resume" not in flags:
            say(f"台帳は stopped——上の「頼むこと」を済ませたら `{LAUNCHER_NAME} {version} --resume` で戻して起こす"
                "（戻すのは点検が通った後）", err=True)
            return EXIT_USER
        stopped = True
    elif code == 4:
        ledger = project / ".claude" / "plans" / f"spec-autopilot-v{version}.json"
        if not ledger.exists():
            say(f"台帳が無い（{ledger}）——先に対話のセッションで `/spec-loop:autopilot {version}` を起動して線を確かめる", err=True)
            return EXIT_USER
        raise Stop(EXIT_UNKNOWN, f"台帳を読めない: {(err or out).strip()}")
    elif code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳の status が 0・3・5 でない（{code}）: {(err or out).strip()}")

    code, out, err = run([sys.executable, str(CHECK), "lines", version], project)
    if code == 3:
        say(err.strip(), err=True)
        say(f"線がそろっていない——対話のセッションで `/spec-loop:autopilot {version} --lines` を起動して確かめ直す", err=True)
        return EXIT_USER
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"線を確かめられない（{code}）: {(err or out).strip()}")

    code, out, err = run([sys.executable, str(CHECK), "settings", version, "--project", str(project)], project)
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"settings を作れない（{code}）: {(err or out).strip()}")
    settings = project / ".claude" / "plans" / f"spec-autopilot-v{version}-settings.json"
    try:
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(out, encoding="utf-8")
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"settings を書けない: {settings}: {exc}") from exc
    say(f"settings を作り直した: {settings}")

    check = [sys.executable, str(CHECK), "check", version, "--project", str(project), "--flag-settings", str(settings)]
    code, out, err = run(check + (["--managed-settings", managed] if managed else []), project)
    say(out.rstrip())
    if code == 1:
        say("点検に要対処がある——外側のループを起こさない。上の → を済ませてから起動し直す"
            "（正本の層に足すなら .claude/settings.local.json。作った settings は毎回上書きする）", err=True)
        return EXIT_ACTION
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"点検が判定できない（{code}）: {err.strip()}")

    if "--no-long-token" in flags:
        claude = ["claude"]
        say("長期トークンを使わない（--no-long-token）——対話ログインのトークンは 8 時間で切れる")
    else:
        launcher = find_long_token()
        if launcher is None:
            say(token_missing_message(), err=True)
            return EXIT_TOKEN
        claude = ["bash", str(launcher)] + (["--account", account] if account else [])
        code, out, err = run(claude + ["--check"], project)
        say((out + err).rstrip())
        if code != 0:
            say(f"長期トークンの起動口の --check が {code}——上の理由を直してから起動し直す"
                f"（登録は `{LAUNCHER_NAME}{' --account ' + account if account else ''} --store-token`）", err=True)
            return EXIT_TOKEN

    command = [sys.executable, str(LOOP), version, "--claude", shlex.join(claude), *loop_args, "--", "--settings", str(settings), *extra]
    if "--dry-run" in flags:
        say("起こすコマンド（--dry-run。台帳は書かず、起こさない）:")
        say(shlex.join(command))
        return EXIT_OK
    if stopped:
        code, out, err = run([sys.executable, str(LEDGER), "set", version, "status=running", "reason=", "next="], project)
        if code != 0:
            raise Stop(EXIT_UNKNOWN, f"台帳を running に戻せない（{code}）: {(err or out).strip()}")
        say("台帳を running に戻した（--resume）")
    say(f"外側のループを起こす: {shlex.join(command)}")
    os.chdir(project)
    os.execv(sys.executable, command)
    return EXIT_UNKNOWN  # 届かない


def token_mode(mode, account, cwd):
    launcher = find_long_token()
    if launcher is None:
        say(token_missing_message(), err=True)
        return EXIT_TOKEN
    argv = ["bash", str(launcher)] + (["--account", account] if account else []) + [mode]
    os.execvp("bash", argv)
    return EXIT_UNKNOWN  # 届かない


def placed_by_us(target):
    try:
        return LAUNCHER_MARK in target.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def install(place):
    directory = Path(place) if place else Path.home() / ".local" / "bin"
    target = directory / LAUNCHER_NAME
    if target.is_symlink() or (target.exists() and (not target.is_file() or not placed_by_us(target))):
        say(f"{target} がシンボリックリンク・ディレクトリか、読めないか、この起動口が置いたファイルではない——上書きしない（置く場所を変えるか、消してから）", err=True)
        return EXIT_USAGE
    try:
        directory.mkdir(parents=True, exist_ok=True)
        target.write_text(LAUNCHER_BODY.format(mark=LAUNCHER_MARK, name=LAUNCHER_NAME, key=INSTALLED_KEY), encoding="utf-8")
        target.chmod(0o755)
    except OSError as exc:
        say(f"置けない: {target}: {exc}", err=True)
        return EXIT_USAGE
    say(f"置いた: {target}")
    if str(directory.resolve()) not in [str(Path(p).resolve()) for p in os.environ.get("PATH", "").split(os.pathsep) if p]:
        say(f"  {directory} は PATH に無い——.zshrc などで PATH に足すか、{target} を絶対パスで呼ぶ")
    say(f"  使い方: {LAUNCHER_NAME} <版> [--account <名前>]（正本リポジトリの中で。トークンの登録は {LAUNCHER_NAME} [--account <名前>] --store-token）")
    return EXIT_OK


def main(argv=None, cwd=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        mode, version, account, flags, loop_args, extra, place = parse(argv)
        if mode == "install":
            return install(place)
        if mode in TOKEN_MODES:
            return token_mode(mode, account, cwd)
        return start(version, account, flags, loop_args, extra, cwd or os.getcwd(), managed=place)
    except Stop as exc:
        say(f"{LAUNCHER_NAME}: {exc}", err=True)
        return exc.code


if __name__ == "__main__":
    raise SystemExit(main())
