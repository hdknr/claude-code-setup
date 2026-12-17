#!/usr/bin/env python3
"""`launch-with-long-token.sh`（長期トークンの起動口。#584）の回帰テスト。

    python3 scripts/test-launch-with-long-token.py

**本体はプラグインの中にある**（`plugins/dev-loop/skills/dev-loop/scripts/`）——`test-check-unattended-env.py` と同じ形。

**このテストは本物のキーチェーンにも `claude` にも届かない。** `PATH` を偽の `security`・`claude`・`uname` と、
本体が使う道具（`grep`・`sed`・`date`）の symlink だけにする——**`/usr/bin` を入れない**ので、本物の `security` は呼べない
（偽の `security` が呼ばれた記録を陽性対照として見る）。`HOME` もテンポラリにする。トークンは偽の文字列である。

**標準入力が端末かどうかで分岐する部分（起動のときの登録。#1287）は、疑似端末（`pty`）を標準入力に渡して当てる**——
ほかのシナリオは標準入力を `/dev/null` にする（テストを端末から走らせても、登録に進む分岐に入らないように）。
**置いた起動口（`--install-launcher`）は、偽のプラグインのキャッシュ（版のディレクトリを複数並べる）を `HOME` の下に作って走らせる**——
本物の `~/.claude` は読まない。**子プロセスの cwd は一時ディレクトリ**（変異した本体が相対パスの置き場所を作っても、リポジトリを汚さない）。

**#1718 の分**: `--status`・`--check` の先に使われる認証（偽の値を環境と `HOME` の下のシェルの設定ファイルに置き、出力に値もその 4 文字以上の一部も出ないこと）と、
プラグインの SessionStart のフック（`--session-start-hook`。無い・在る・前の形・別のファイル・シンボリックリンク・無効・書けない・macOS でない）を、同じ偽の `HOME` で当てる。
**フックの登録（`plugins/dev-loop/hooks/hooks.json`）は形だけを見る**——本物の Claude Code が発火させるかは見ない。

**#1982 の分**: アカウントの切り替え（`--switch <親> [--absent]`）は、偽の `ps`（`ps.txt` の行を出し、`SELF` を呼んだ側の pid に置き換える——自分の行を数えないことを見る）と、
一時の git リポジトリに置いた台帳と run-serial の枠の記録で当てる。`switch-check.py` を呼ぶので、`PATH` に `python3` と `git` の symlink を足す。
**変異の本体はプラグインと同じ並び（`skills/dev-loop/scripts`・`skills/cruise/scripts`）の一時の木に写す**——`--switch` が `../../cruise/scripts/switch-check.py` を相対で呼ぶため。
`switch-check.py` の「守る」の各行にも変異を当てる（`CHECK_MUTATIONS`）。変異の観測は互いに独立なので、`JOBS` 本ずつ同時に当てる。

**#2013 の分**: `--cruise`（置いた起動口が番号を渡す形）と `--switch` の既定（切り離した外側のループ）は `cruise-start.py` に渡す（exec）ので、
**陽性対照も変異も一時の木に写して走らせ、木の `skills/cruise/scripts/cruise-start.py` を偽物（受けた引数とトークンが環境に有るかを記録して 8 で終わる）にする**——
本物の `cruise-start.py` は `scripts/test-cruise-start.py` が見る。ここで見るのは、渡す引数（このスクリプトの絶対パス・`--account`）と、キーチェーンを読まないこと・トークンを環境に残さないこと。

**変異テストを含む。** 本体の冒頭の「守る」の各行に変異を 1 つ以上当て、**壊したのに緑のままなら失格**とする。
**変異の前に、元の本体で全部緑であること（陽性対照）を見る。**
"""
import concurrent.futures
import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPT = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "launch-with-long-token.sh"
SWITCH_CHECK = REAL_REPO / "plugins" / "dev-loop" / "skills" / "cruise" / "scripts" / "switch-check.py"
LEDGER = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "ledger.py"
TOKEN = "fake-long-token-584-not-real"
# 先に使われる認証の偽の値（#1718）。出力に、これそのもの・その 4 文字以上の一部が出ないことを見る
VALUE = "Qx7Jz9Wv3Kp2Hm5R"

FAKE_SECURITY = r"""#!/bin/sh
printf '%s\n' "$*" >> "$FAKE_DIR/security.log"
case "$1" in
find-generic-password)
    if [ -f "$FAKE_DIR/stored" ] && [ "$FAKE_SEC" = missing ]; then FAKE_SEC=ok; fi
    case "$FAKE_SEC" in missing) exit 44 ;; locked) exit 36 ;; esac
    for a in "$@"; do
        if [ "$a" = "-w" ]; then
            case "$FAKE_SEC" in empty) printf '\n' ;; *) printf '%s\n' "$FAKE_TOKEN" ;; esac
            exit 0
        fi
    done
    printf 'keychain: "/x/login.keychain-db"\nattributes:\n    "icmt"<blob>="launch-with-long-token.sh --store-token 2026-10-29T00:00:00Z"\n    "svce"<blob>="claude-long-token"\n'
    exit 0 ;;
add-generic-password)
    if [ "${FAKE_ADD_RC:-0}" -eq 0 ]; then : > "$FAKE_DIR/stored"; fi
    exit "${FAKE_ADD_RC:-0}" ;;
esac
exit 1
"""

# 偽の ps（#1982）。ps.txt の行を出す（SELF は呼んだプロセス＝switch-check.py の pid に、PARENT はその親＝起動口の pid に置き換える——
# 親は本物の /bin/ps で引く）。FAKE_PS_RC があればその終了コード
FAKE_PS = r"""#!/bin/sh
printf '%s\n' "$*" >> "$FAKE_DIR/ps.log"
if [ -n "$FAKE_PS_RC" ]; then exit "$FAKE_PS_RC"; fi
pp=$(/bin/ps -o ppid= -p "$PPID")
pp=${pp##* }
if [ -f "$FAKE_DIR/ps.txt" ]; then sed "s/SELF/$PPID/; s/PARENT/$pp/g" "$FAKE_DIR/ps.txt"; fi
exit 0
"""

# 偽の cruise-start.py（#2013）。受けた引数と、トークンが環境に有るかを記録して 8 で終わる
FAKE_START = r"""import os, sys
with open(os.path.join(os.environ["FAKE_DIR"], "start.log"), "a") as f:
    f.write("token=%s\n" % ("yes" if "CLAUDE_CODE_OAUTH_TOKEN" in os.environ else "no"))
    for a in sys.argv[1:]:
        f.write("arg=[%s]\n" % a)
sys.exit(8)
"""

FAKE_CLAUDE = r"""#!/bin/sh
if [ "$CLAUDE_CODE_OAUTH_TOKEN" = "$FAKE_TOKEN" ]; then printf 'token=match\n' > "$FAKE_DIR/claude.log"
else printf 'token=mismatch\n' > "$FAKE_DIR/claude.log"; fi
for a in "$@"; do printf 'arg=[%s]\n' "$a" >> "$FAKE_DIR/claude.log"; done
exit 7
"""


def utf8_locale():
    """UTF-8 のロケールのうち、この機械の bash で「$名前（」の展開が壊れるもの（#1718）。無ければ None。

    壊れない機械（ロケールが無い・libc が先頭バイトを名前の文字と読まない）では、UTF-8 の試料は判別しないので、
    その変異は「当てられない」と言って数えない（緑とも赤とも言わない）。"""
    for loc in ("en_US.UTF-8", "C.UTF-8", "UTF-8"):
        try:
            out = subprocess.run(["/bin/bash", "-c", 'x=abc; printf "%s" "$x（"'], capture_output=True, timeout=10,
                                 env={"PATH": "/usr/bin:/bin", "LC_ALL": loc, "LANG": loc}).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        if out != "abc（".encode("utf-8"):
            return loc
    return None


UTF8 = utf8_locale()
# 変異を同時に当てる本数（check-all.py の中では入れ子になるので控えめに）
JOBS = max(1, min(4, os.cpu_count() or 1))


class Env:
    def __init__(self, base: Path, uname="Darwin", security=True):
        self.base = base
        self.bin = base / "bin"
        self.bin.mkdir()
        home = base / "home"
        home.mkdir()
        assert home.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
        for tool in ("grep", "sed", "date", "bash", "ls", "sort", "tail", "mkdir", "chmod", "cat"):
            real = shutil.which(tool, path="/usr/bin:/bin")
            (self.bin / tool).symlink_to(real)
        self.fake("uname", f"#!/bin/sh\nprintf '%s\\n' {uname}\n")
        if security:
            self.fake("security", FAKE_SECURITY)
        self.fake("claude", FAKE_CLAUDE)
        self.fake("ps", FAKE_PS)
        # --switch（#1982）が switch-check.py と ledger.py（git）を走らせる
        (self.bin / "python3").symlink_to(sys.executable)
        (self.bin / "git").symlink_to(shutil.which("git"))
        self.env = {"PATH": str(self.bin), "HOME": str(home), "USER": "tester",
                    "FAKE_DIR": str(base), "FAKE_TOKEN": TOKEN, "FAKE_SEC": "ok"}

    def fake(self, name, body):
        p = self.bin / name
        p.write_text(body, encoding="utf-8")
        p.chmod(0o755)

    def run(self, script, *args, **extra):
        env = {**self.env, **extra}
        # 標準入力は端末にしない（端末から走らせても「対話の端末」の分岐に入らない）
        proc = subprocess.run(["/bin/bash", str(script), *args], env=env, capture_output=True, text=True,
                              errors="replace", timeout=30, stdin=subprocess.DEVNULL, cwd=self.base)
        return proc.returncode, proc.stdout + proc.stderr

    def run_tty(self, script, *args, **extra):
        """標準入力を疑似端末にして走らせる（`[ -t 0 ]` が真になる）。"""
        env = {**self.env, **extra}
        master, slave = pty.openpty()
        try:
            proc = subprocess.Popen(["/bin/bash", str(script), *args], env=env, stdin=slave,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                                    cwd=self.base)
        finally:
            os.close(slave)
        try:
            out, _ = proc.communicate(timeout=30)
        finally:
            os.close(master)
        return proc.returncode, out

    def run_exec(self, program, *args, **extra):
        """置いた起動口のように、実行ファイルそのものを走らせる（実行ビットが要る）。"""
        env = {**self.env, **extra}
        try:
            proc = subprocess.run([str(program), *args], env=env, capture_output=True, text=True, errors="replace",
                                  timeout=30, stdin=subprocess.DEVNULL, cwd=self.base)
        except PermissionError:
            return 126, "実行できない（実行ビットが無い）"
        return proc.returncode, proc.stdout + proc.stderr

    def plugin(self, version):
        """偽のプラグインのキャッシュに、版ごとの起動口（呼ばれた版と引数を記録する）を置く。"""
        d = (self.base / "home" / ".claude" / "plugins" / "cache" / "claude-code-setup" / "dev-loop" / version
             / "skills" / "dev-loop" / "scripts")
        d.mkdir(parents=True, exist_ok=True)
        (d / "launch-with-long-token.sh").write_text(
            "#!/bin/sh\nprintf 'ver=%s\\n' \"" + version + "\" > \"$FAKE_DIR/launcher.log\"\n"
            "for a in \"$@\"; do printf 'arg=[%s]\\n' \"$a\" >> \"$FAKE_DIR/launcher.log\"; done\nexit 9\n",
            encoding="utf-8")

    def log(self, name):
        p = self.base / name
        return p.read_text(encoding="utf-8") if p.exists() else ""


def suite(script: Path) -> list[str]:
    bad: list[str] = []

    def check(name, cond):
        if not cond:
            bad.append(name)

    def scenario(**kw):
        tmp = tempfile.TemporaryDirectory()
        return tmp, Env(Path(tmp.name), **kw)

    # 起動する: トークンを環境変数で渡し、引数をそのまま渡し、終了コードは claude のもの。値は出さない
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "a b", "--x", CLAUDE_CODE_OAUTH_TOKEN="old-token")
        claude = e.log("claude.log")
        check("陽性対照: 偽の security が呼ばれた", "find-generic-password" in e.log("security.log"))
        check("起動: claude の終了コードを返す", code == 7)
        check("起動: キーチェーンの値で上書きして渡す", "token=match" in claude)
        check("起動: 空白を含む引数を割らない", "arg=[a b]" in claude and "arg=[--x]" in claude)
        check("起動: トークンを出力に出さない", TOKEN not in out)
        check("起動: トークンを引数に載せない", TOKEN not in e.log("security.log") and TOKEN not in claude)
        code, out = e.run(script, SHELLOPTS="xtrace")
        check("起動: 受け継いだ xtrace でもトークンを出さない", code == 7 and TOKEN not in out)

    # 起動のときの登録（#1287）: 項目が無く・標準入力が端末で・Claude Code のセッションの外のときだけ、登録に進んでから起動する
    tmp, e = scenario()
    with tmp:
        code, out = e.run_tty(script, "a b", FAKE_SEC="missing")
        sec = e.log("security.log")
        add = [ln for ln in sec.splitlines() if ln.startswith("add-generic-password")]
        check("登録して起動: 登録に進み、そのまま claude を起動する（claude の終了コード）", code == 7 and len(add) == 1
              and "token=match" in e.log("claude.log") and "arg=[a b]" in e.log("claude.log"))
        check("登録して起動: 登録は --store-token と同じ呼び方（-U・-s claude-long-token・最後に -w）",
              bool(add) and " -U " in add[0] and "-s claude-long-token " in add[0] and add[0].endswith(" -w"))
        check("登録して起動: 登録の後で値を読み直して渡す", sec.rstrip().splitlines()[-1].startswith("find-generic-password")
              and "登録してから起動する" in out)
        check("登録して起動: claude setup-token は別のタブで走らせると案内する", "claude setup-token" in out and "別のタブ" in out)
        check("登録して起動: トークンを出力・引数・記録に出さない",
              TOKEN not in out and TOKEN not in sec and TOKEN not in e.log("claude.log").replace("token=match", ""))
        n = len(sec.splitlines())
        code, out = e.run_tty(script, "x", FAKE_SEC="ok")
        check("登録済み: 登録に進まず入力なしで起動する", code == 7 and "登録してから起動する" not in out
              and "add-generic-password" not in "\n".join(e.log("security.log").splitlines()[n:]))
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, FAKE_SEC="missing")
        check("非対話（標準入力が端末でない）: 項目が無ければ今までどおり 2 で止まり、登録に進まない",
              code == 2 and "add-generic-password" not in e.log("security.log") and e.log("claude.log") == "")
        code, out = e.run_tty(script, FAKE_SEC="missing", CLAUDECODE="1")
        check("Claude Code のセッションの中: 項目が無ければ 2 で止まり、登録に進まない",
              code == 2 and "add-generic-password" not in e.log("security.log") and e.log("claude.log") == "")
        code, out = e.run_tty(script, FAKE_SEC="locked")
        check("44 以外（ロック 36）の読めない理由: 端末でも登録に進まず、「読めなかった」と言って止まる",
              code == 2 and "add-generic-password" not in e.log("security.log") and "読めなかった" in out
              and e.log("claude.log") == "")
        code, out = e.run_tty(script, FAKE_SEC="missing", ANTHROPIC_API_KEY="fake-key")
        check("先に使われる認証が環境にあれば、登録に進む前に 3 で止まる",
              code == 3 and "add-generic-password" not in e.log("security.log"))
        code, out = e.run_tty(script, FAKE_SEC="missing", FAKE_ADD_RC="5")
        check("登録が失敗したら起動せずに 2 で止まり、終了コードを言う",
              code == 2 and e.log("claude.log") == "" and "入れられなかった" in out and "5" in out)
        before = len(e.log("security.log").splitlines())
        code, out = e.run_tty(script, "--account", "work", "x", FAKE_SEC="missing")
        add = [ln for ln in e.log("security.log").splitlines()[before:] if ln.startswith("add-generic-password")]
        check("--account: 登録も claude-long-token-work に入れて起動する", code == 7 and len(add) == 1
              and "-s claude-long-token-work " in add[-1] and "arg=[x]" in e.log("claude.log"))
    tmp, e = scenario()
    with tmp:
        code, out = e.run_tty(script, "--status", FAKE_SEC="missing")
        check("--status: 端末でも登録に進まない", code == 2 and "add-generic-password" not in e.log("security.log"))

    # --install-launcher（#1287）: 版を含まない起動口。呼ぶたびに最新の版を探す
    tmp, e = scenario()
    with tmp:
        for v in ("2.9.0", "2.12.0", "2.10.1"):
            e.plugin(v)
        target = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
        code, out = e.run(script, "--install-launcher")
        check("--install-launcher: ~/.local/bin/dev-loop-cruise を実行可能で置く", code == 0 and target.is_file()
              and os.access(target, os.X_OK) and str(target) in out)
        check("--install-launcher: 置く場所が PATH に無ければそう言う", "PATH" in out)
        check("--install-launcher: キーチェーンに触れない・トークンを書かない",
              e.log("security.log") == "" and TOKEN not in target.read_text(encoding="utf-8"))
        check("--install-launcher: 起動口に版を埋めない", all(v not in target.read_text(encoding="utf-8")
                                                          for v in ("2.9.0", "2.12.0", "2.10.1")))
        code, out = e.run_exec(target, "1290", "--absent")
        log = e.log("launcher.log")
        check("起動口: 最新の版（2.12.0。文字列順なら 2.9.0）の起動口に、番号を --cruise で渡す（形 4。#2013）",
              code == 9 and "ver=2.12.0" in log and log.splitlines()[1:] == ["arg=[--cruise]", "arg=[1290]", "arg=[--absent]"])
        code, out = e.run_exec(target, "--account", "work", "1290")
        log = e.log("launcher.log")
        check("起動口: --account は最初に置いて起動口へ渡す（--cruise の前）",
              log.splitlines()[1:] == ["arg=[--account]", "arg=[work]", "arg=[--cruise]", "arg=[1290]"])
        code, out = e.run_exec(target, "1290", "x y", "--max-launches", "3", "--", "-p")
        check("起動口: 番号の後ろはそのまま（割らずに）渡す——検めるのは cruise-start.py",
              e.log("launcher.log").splitlines()[1:] == ["arg=[--cruise]", "arg=[1290]", "arg=[x y]", "arg=[--max-launches]", "arg=[3]", "arg=[--]", "arg=[-p]"])
        for flag in ("--store-token", "--status"):
            code, out = e.run_exec(target, flag)
            check(f"起動口: {flag} は cruise の引数にせず起動口へ渡す", "arg=[" + flag + "]" in e.log("launcher.log")
                  and "dev-loop:cruise" not in e.log("launcher.log"))
        code, out = e.run_exec(target, "--account", "work", "--store-token")
        check("起動口: --account work --store-token", "arg=[--account]" in e.log("launcher.log")
              and "arg=[--store-token]" in e.log("launcher.log") and "dev-loop:cruise" not in e.log("launcher.log"))
        (e.base / "launcher.log").unlink(missing_ok=True)
        for late in (("--install-launcher",), ("1290 --account work",), ("1290 --store-token",), ("-p", "x"), ("foo",),
                     ("--account=work", "1290"), ("--absent", "1290")):
            code, out = e.run_exec(target, *late)
            check(f"起動口: {' '.join(late)}（最初が番号でも渡す形でもない）は 2 で止まり、本体を呼ばない",
                  code == 2 and e.log("launcher.log") == "" and e.log("claude.log") == "")
        code, out = e.run_exec(target)
        check("起動口: 引数が無ければ使い方を出して 1", code == 1 and "使い方" in out)
        code, out = e.run_exec(target, "--account")
        check("起動口: --account だけなら 2", code == 2)
        e.plugin("2.13.0")
        e.run_exec(target, "1")
        check("起動口: プラグインを更新しても（新しい版が入っても）置き直さずに新しい版を呼ぶ",
              "ver=2.13.0" in e.log("launcher.log"))
        code, out = e.run_exec(target, "1", CLAUDE_CONFIG_DIR=str(e.base / "nowhere"))
        check("起動口: プラグインが見つからなければ 2", code == 2 and "見つからない" in out)
        code, out = e.run(script, "--install-launcher")
        check("--install-launcher: 置いた起動口は置き直せる", code == 0)
        custom = e.base / "custom"
        code, out = e.run(script, "--install-launcher", str(custom))
        check("--install-launcher <場所>: その場所に置く", code == 0 and (custom / "dev-loop-cruise").is_file())
    tmp, e = scenario()
    with tmp:
        foreign = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
        foreign.parent.mkdir(parents=True)
        foreign.write_text("#!/bin/sh\necho mine\n", encoding="utf-8")
        code, out = e.run(script, "--install-launcher")
        check("--install-launcher: 置いた起動口でない同名のファイルは上書きせず 2",
              code == 2 and foreign.read_text(encoding="utf-8") == "#!/bin/sh\necho mine\n")
        victim = e.base / "victim" / "newfile"
        dangling = e.base / "custom2" / "dev-loop-cruise"
        dangling.parent.mkdir()
        victim.parent.mkdir()
        dangling.symlink_to(victim)
        marked = e.base / "marked" / "dev-loop-cruise"
        marked.parent.mkdir()
        e.run(script, "--install-launcher", str(marked.parent))
        marked_before = marked.read_text(encoding="utf-8") if marked.exists() else "（置けなかった）"
        link2 = e.base / "custom3" / "dev-loop-cruise"
        link2.parent.mkdir()
        link2.symlink_to(marked)
        code, out = e.run(script, "--install-launcher", str(dangling.parent))
        check("--install-launcher: 切れたシンボリックリンクも上書きせず（リンク先に書かず）2",
              code == 2 and not victim.exists())
        code, out = e.run(script, "--install-launcher", str(link2.parent))
        marked.parent.mkdir(exist_ok=True)
        marked.write_text(marked_before + "# 目印\n", encoding="utf-8")
        code, out = e.run(script, "--install-launcher", str(link2.parent))
        check("--install-launcher: 起動口へのシンボリックリンクも、リンク先に書かず 2",
              code == 2 and marked.read_text(encoding="utf-8") == marked_before + "# 目印\n")
        code, out = e.run(script, "--account", "work", "--install-launcher")
        check("--install-launcher: --account と一緒には使わない（2）", code == 2 and "--account" in out)
        code, out = e.run(script, "--install-launcher", "a", "b")
        check("--install-launcher: 後ろの引数が 2 つ以上なら 2", code == 2)
        check("--install-launcher: 止まったときも security を呼ばない", e.log("security.log") == "")

    # 止まる: 項目が無い・値が空・security が無い・macOS でない
    for name, kw, extra in (("項目が無い", {}, {"FAKE_SEC": "missing"}), ("値が空", {}, {"FAKE_SEC": "empty"}),
                            ("security が無い", {"security": False}, {}), ("macOS でない", {"uname": "Linux"}, {})):
        tmp, e = scenario(**kw)
        with tmp:
            code, out = e.run(script, **extra)
            check(f"止まる（{name}）: 2", code == 2)
            check(f"止まる（{name}）: claude を起動しない", e.log("claude.log") == "")
            check(f"止まる（{name}）: 理由と手順を出す", "claude を起動しない" in out and "cruise-long-lived-token" in out)
    # 項目が無い（44）とほかの理由（ロック 36 など）を分けて言う
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, FAKE_SEC="missing")
        check("44 は「無い」と入れ方を言う", "が無い" in out and "--store-token" in out)
        check("44 の案内は cruise の引数まで付けた形（素の claude を起こさせない）", '"/dev-loop:cruise <親> [--absent]"' in out)
        code, out = e.run(script, FAKE_SEC="locked")
        check("44 でなければ「読めなかった」と終了コードを言い、「無い」と言わない",
              code == 2 and "読めなかった" in out and "36" in out and "が無い" not in out
              and e.log("claude.log") == "")
        code, out = e.run(script, "--status", FAKE_SEC="locked")
        check("--status: 44 でなければ「読めなかった」", code == 2 and "読めなかった" in out and "が無い" not in out)
    tmp, e = scenario(security=False)
    with tmp:
        code, out = e.run(script)
        check("security が無い: その理由を名指しする", "security コマンドが無い" in out)
    tmp, e = scenario(uname="Linux")
    with tmp:
        e.run(script)
        check("macOS でなければ security を呼ばない", e.log("security.log") == "")

    # 長期トークンより先に使われる認証があれば止まる
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        tmp, e = scenario()
        with tmp:
            code, out = e.run(script, **{name: "fake-key"})
            check(f"{name}: 3 で止まる", code == 3 and e.log("claude.log") == "" and name in out)
            check(f"{name}: 値を出さない", "fake-key" not in out)

    # --store-token: セッションの中では止まる。外では -U・サービス名・最後に -w（値は引数に載せない）
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--store-token", CLAUDECODE="1")
        check("--store-token: セッションの中では 2 で止まり security を呼ばない",
              code == 2 and e.log("security.log") == "")
        code, out = e.run(script, "--store-token", FAKE_ADD_RC="5")
        check("--store-token: 端末でなくても（入れる操作なので）security に任せ、claude を起動しない",
              e.log("claude.log") == "")
        line = e.log("security.log").strip().splitlines()[-1] if e.log("security.log").strip() else ""
        check("--store-token: add-generic-password に -U と -s claude-long-token",
              line.startswith("add-generic-password") and " -U " in line and "-s claude-long-token " in line)
        check("--store-token: -w を最後に置く（プロンプトで入れる）", line.endswith(" -w"))
        check("--store-token: security の終了コードを返す", code == 5)
        check("--store-token: claude を起動しない", e.log("claude.log") == "")

    # --status: 値を読まない（-w を付けない）。在れば 0 と入れた記録、無ければ 2
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--status")
        check("--status: 在れば 0 と入れた記録", code == 0 and "2026-10-29T00:00:00Z" in out and "発行日・期限ではない" in out)
        check("--status: -w を付けない", " -w" not in e.log("security.log"))
        code, out = e.run(script, "--status", FAKE_SEC="missing")
        check("--status: 無ければ 2", code == 2 and "--store-token" in out)

    # --account: 別のサービス名。名前を検める。案内にも付ける
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--account", "work", "x")
        check("--account: claude-long-token-work を読む", "-s claude-long-token-work " in e.log("security.log")
              and code == 7 and "arg=[x]" in e.log("claude.log") and "arg=[--account]" not in e.log("claude.log"))
        code, out = e.run(script, "--account", "work", FAKE_SEC="missing")
        check("--account: 案内に --account を付ける", "--account work --store-token" in out)
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--account", "../x")
        check("--account: 不正な名前は 2 で、security を呼ばない", code == 2 and e.log("security.log") == "")
        for args in (("--account", "--store-token"), ("--account", "-x")):
            code, out = e.run(script, *args)
            check(f"--account: - で始まる名前（{args[1]}）は 2 で、security を呼ばない",
                  code == 2 and e.log("security.log") == "" and e.log("claude.log") == "")
        for args in (("--store-token", "--account", "work"), ("--status", "--account", "work"),
                     ("x", "--account", "work"), ("--store-token", "--account=work"), ("x", "--account=work")):
            code, out = e.run(script, *args)
            check(f"--account が最初に無い（{' '.join(args)}）と 2 で止まり、security も claude も呼ばない",
                  code == 2 and e.log("security.log") == "" and e.log("claude.log") == "")
        for args in (("--store-token", "work"), ("--status", "x")):
            code, out = e.run(script, *args)
            check(f"{args[0]} の後ろの引数は 2 で止まり、security を呼ばない",
                  code == 2 and "後ろに引数を置かない" in out and e.log("security.log") == "")
        code, out = e.run(script, "--account", "a\n-x", "--status")
        check("--account: 改行を含む名前は 2 で、security を呼ばない", code == 2 and e.log("security.log") == "")
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--account", "work", "--store-token")
        line = e.log("security.log").strip().splitlines()[-1] if e.log("security.log").strip() else ""
        check("--account work --store-token は claude-long-token-work に入れる",
              line.startswith("add-generic-password") and "-s claude-long-token-work " in line)
        code, out = e.run(script, "--account", "work", "--status")
        line = e.log("security.log").strip().splitlines()[-1]
        check("--account work --status は claude-long-token-work を見る",
              code == 0 and line == "find-generic-password -s claude-long-token-work" and "claude-long-token-work" in out)

    # #1718: 先に使われる認証を起動の前に分かるようにする（--status・--check・置いたときの点検）。値は出さない
    def leaks(out):
        """偽の値そのもの・その 4 文字以上の一部が出力に出ていれば真。"""
        return any(VALUE[i:i + 4] in out for i in range(len(VALUE) - 3))

    tmp, e = scenario()
    with tmp:
        home = e.base / "home"
        (home / ".zshrc").write_text(f"# export ANTHROPIC_API_KEY={VALUE}\nalias x=y\nexport ANTHROPIC_API_KEY=\"{VALUE}\"\n",
                                     encoding="utf-8")
        (home / ".bashrc").write_text(f"echo hi\n  ANTHROPIC_AUTH_TOKEN={VALUE}\n", encoding="utf-8")
        (home / ".profile").write_text("export FOO ANTHROPIC_API_KEY\n", encoding="utf-8")
        code, out = e.run(script, "--status", ANTHROPIC_API_KEY=VALUE)
        check("--status: 項目が在っても先に使われる認証があれば 3", code == 3)
        check("--status: 名前と、起動すると止まることと unset を出す",
              "ANTHROPIC_API_KEY" in out and "止まる" in out and "unset ANTHROPIC_API_KEY" in out)
        check("--status: 値・その一部を出さない", not leaks(out))
        check("--status: 設定ファイルの手がかりをファイルと行番号で出す（export・export の並び）",
              f"{home}/.zshrc:3" in out and f"{home}/.profile:1" in out)
        check("--status: コメントの行に当たらない", f"{home}/.zshrc:1" not in out)
        check("--status: 環境に無い名前の手がかりは出さない", ".bashrc:2" not in out and "ANTHROPIC_AUTH_TOKEN が環境" not in out)
        check("--status: 行の中身を出さない", "export ANTHROPIC_API_KEY" not in out and "alias" not in out)
        check("--status: 先に使われる認証があっても -w を付けない", " -w" not in e.log("security.log"))
        code, out = e.run(script, "--status", ANTHROPIC_AUTH_TOKEN=VALUE)
        check("--status: ANTHROPIC_AUTH_TOKEN も見る・代入の行にも当たる",
              code == 3 and "unset ANTHROPIC_AUTH_TOKEN" in out and f"{home}/.bashrc:2" in out and not leaks(out))
        code, out = e.run(script, "--status", ANTHROPIC_API_KEY=VALUE, FAKE_SEC="missing")
        check("--status: 項目が無ければ先に使われる認証があっても 2（認証も出す）",
              code == 2 and "ANTHROPIC_API_KEY が環境" in out and not leaks(out))
        code, out = e.run(script, "--status", ANTHROPIC_API_KEY="")
        check("--status: 空の値は無いのと同じ（起動も止まらない）", code == 0 and "ANTHROPIC_API_KEY が環境" not in out)
        code, out = e.run(script, "--check", ANTHROPIC_API_KEY=VALUE)
        check("--check: 先に使われる認証があれば 3・手がかりを出す・値を出さない",
              code == 3 and f"{home}/.zshrc:3" in out and not leaks(out) and "export ANTHROPIC_API_KEY" not in out)
        code, out = e.run(script, ANTHROPIC_API_KEY=VALUE)
        check("起動: 先に使われる認証で止まるときも値を出さない", code == 3 and not leaks(out))
        before = e.log("security.log")
        code, out = e.run(script, "--install-launcher", ANTHROPIC_API_KEY=VALUE)
        check("--install-launcher: 置いたときに先に使われる認証を名前で出す（値は出さない）",
              code == 0 and "点検" in out and "ANTHROPIC_API_KEY" in out and not leaks(out))
        check("--install-launcher: 置いたときの点検もキーチェーンに触れない", e.log("security.log") == before)
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--status", ANTHROPIC_API_KEY=VALUE)
        check("--status: 設定ファイルに無ければ「ほかの場所」", code == 3 and "ほかの場所" in out and not leaks(out))
        before = e.log("security.log")
        code, out = e.run(script, "--install-launcher")
        check("--install-launcher: 先に使われる認証が無ければそう出し、キーチェーンは見ていないと言う",
              code == 0 and "点検: 先に使われる認証は環境に無い" in out and "キーチェーンは見ていない" in out
              and e.log("security.log") == before)

    # --check: claude を起動せず、値を読まず、起動したときに最初に止まる理由の終了コード
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--check")
        sec = e.log("security.log")
        check("--check: 止まる理由が無ければ 0", code == 0 and "止まる理由: なし" in out)
        check("--check: キーチェーンの項目を見る（-w を付けない）", "find-generic-password -s claude-long-token" in sec and " -w" not in sec)
        check("--check: claude を起動しない", e.log("claude.log") == "")
        check("--check: セッションの外・PATH に無いことを言う", "セッションの外" in out and "PATH に無い" in out)
        code, out = e.run(script, "--check", CLAUDECODE="1")
        check("--check: セッションの中で点検したと言う（項目が在れば止まる理由にしない）", code == 0 and "セッションの中" in out)
        code, out = e.run(script, "--check", FAKE_SEC="missing")
        check("--check: 非対話で項目が無ければ 2", code == 2 and "が無い" in out and "add-generic-password" not in e.log("security.log"))
        code, out = e.run_tty(script, "--check", FAKE_SEC="missing")
        check("--check: 対話の端末（セッションの外）なら登録に進む見込みで止まる理由にしない・登録はしない",
              code == 0 and "登録" in out and "add-generic-password" not in e.log("security.log"))
        code, out = e.run_tty(script, "--check", FAKE_SEC="missing", CLAUDECODE="1")
        check("--check: セッションの中なら端末でも 2", code == 2)
        code, out = e.run(script, "--check", FAKE_SEC="locked")
        check("--check: 読めなければ 2 と終了コード", code == 2 and "読めなかった" in out and "36" in out)
        code, out = e.run(script, "--check", FAKE_SEC="missing", ANTHROPIC_AUTH_TOKEN=VALUE)
        check("--check: 理由を全部出し、終了コードは起動の順で最初のもの（認証の 3）",
              code == 3 and "止まる理由: 2 件" in out and "が無い" in out and "ANTHROPIC_AUTH_TOKEN" in out)
        e.fake("dev-loop-cruise", "#!/bin/sh\nexit 0\n")
        code, out = e.run(script, "--check")
        check("--check: 起動口が PATH にあればそう言う", code == 0 and "PATH にある" in out and "前の形" not in out)
        (e.bin / "dev-loop-cruise").unlink()
        code, out = e.run(script, "--install-launcher", str(e.bin))
        placed = e.bin / "dev-loop-cruise"
        check("試料: 今の形の起動口を PATH に置ける", code == 0 and placed.is_file())
        cur = placed.read_text(encoding="utf-8") if placed.is_file() else ""
        code, out = e.run(script, "--check")
        check("--check: 今の形の起動口なら ✓ で、前の形とは言わない", code == 0 and "✓ 起動口 dev-loop-cruise が PATH にある" in out
              and "前の形" not in out)
        (e.bin / "dev-loop-cruise").write_text(cur.replace("# 起動口の形: 4（番号は --cruise に渡す・--check・--switch を渡す）\n", ""), encoding="utf-8")
        code, out = e.run(script, "--check")
        check("--check: 前の形の起動口なら ✓ と言わず置き直しを言う（止まる理由には数えない）",
              code == 0 and "前の形" in out and "--install-launcher" in out and "✓ 起動口" not in out)
        code, out = e.run(script, "--check", "x")
        check("--check: 後ろの引数は 2", code == 2)
        code, out = e.run(script, "--account", "work", "--check")
        check("--check: --account の項目を見る", code == 0 and "-s claude-long-token-work" in e.log("security.log"))
        check("--check: どの形でも claude を起動しない", e.log("claude.log") == "")
    tmp, e = scenario(uname="Linux")
    with tmp:
        code, out = e.run(script, "--check", ANTHROPIC_API_KEY=VALUE)
        check("--check: macOS でなければ 2（最初の理由）で、security を呼ばず、認証も出す",
              code == 2 and e.log("security.log") == "" and "macOS でない" in out and "ANTHROPIC_API_KEY" in out)
    tmp, e = scenario(security=False)
    with tmp:
        code, out = e.run(script, "--check")
        check("--check: security が無ければ 2", code == 2 and "security コマンドが無い" in out)

    # --switch（#1982）: 同じ親の cruise が見えれば 7・トークンが使えなければ 6（登録に進まない）・通れば cruise を起こす
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--account", "work", "--switch", "1992", "--absent", "--max-launches", "5")
        start = e.log("start.log")
        check("--switch: 陽性対照——偽の ps が呼ばれた", "-A" in e.log("ps.log"))
        check("--switch: 既定は --account の項目を確かめてから cruise-start.py --switch に渡す（切り離した外側のループ。#2013）",
              code == 8 and e.log("claude.log") == "" and "-s claude-long-token-work " in e.log("security.log")
              and start.splitlines()[1:] == [f"arg=[--launcher]", f"arg=[{script.resolve()}]", "arg=[--account]", "arg=[work]",
                                             "arg=[--switch]", "arg=[1992]", "arg=[--max-launches]", "arg=[5]"])
        check("--switch: 既定ではトークンを環境に残さない（ループが起こす claude ごとに読む）", start.startswith("token=no\n"))
        check("--switch: トークンを出力・引数に出さない", TOKEN not in out and TOKEN not in start)
        (e.base / "start.log").unlink()
        (e.base / "security.log").write_text("", encoding="utf-8")
        code, out = e.run(script, "--account", "w2", "--switch", "1992", "--interactive")
        start = e.log("start.log")
        check("--switch --interactive: --account の項目を確かめてから cruise-start.py <親> --interactive に渡す（保険を外して今の形を起こす）",
              code == 8 and e.log("claude.log") == "" and "-s claude-long-token-w2 " in e.log("security.log")
              and start.splitlines()[1:] == ["arg=[--launcher]", f"arg=[{script.resolve()}]", "arg=[--account]", "arg=[w2]", "arg=[1992]", "arg=[--interactive]"])
        check("--switch --interactive: トークンを環境に残さず、出力に出さない", start.startswith("token=no\n") and TOKEN not in out)
        for name, lines, expect in (
                ("ほかの claude", "123 1 claude /dev-loop:cruise 1992 --absent\n", 7),
                ("外側のループ", "124 1 python3 /x/outer-loop.py 1992 --absent\n", 7),
                ("外側のループ（オプションが番号の前）", "127 1 python3 /x/outer-loop.py --max-launches 30 1992 --absent\n", 7),
                ("外側のループ（先頭の 0）", "128 1 python3 /x/outer-loop.py 01992\n", 7),
                ("上の祖先（同じ親の cruise の中から打った）",
                 "SELF PARENT python3 switch-check.py 1992\nPARENT 129 bash launch-with-long-token.sh --switch 1992\n129 1 claude /dev-loop:cruise 1992\n", 7),
                ("別の番号（後ろに数字）", "125 1 claude /dev-loop:cruise 19921\n126 1 python3 /x/outer-loop.py 19920\n", 0),
                ("自分", "SELF 1 python3 switch-check.py /dev-loop:cruise 1992\n", 0),
                ("起動口（直の親）", "SELF PARENT python3 switch-check.py 1992\nPARENT 1 bash -c claude /dev-loop:cruise 1992\n", 0)):
            (e.base / "ps.txt").write_text(lines, encoding="utf-8")
            (e.base / "security.log").write_text("", encoding="utf-8")
            (e.base / "claude.log").unlink(missing_ok=True)
            (e.base / "start.log").unlink(missing_ok=True)
            code, out = e.run(script, "--switch", "1992", "--absent")
            if expect == 7:
                check(f"--switch: 同じ親の cruise（{name}）が見えれば名指して 7・キーチェーンも claude もループも触れない",
                      code == 7 and e.log("claude.log") == "" and e.log("start.log") == "" and e.log("security.log") == ""
                      and "pid 12" in out and "止め" in out)
            else:
                check(f"--switch: {name}は数えずに起こす", code == 8 and "arg=[1992]" in e.log("start.log"))
        (e.base / "ps.txt").unlink()
        before = e.log("security.log")
        (e.base / "claude.log").unlink(missing_ok=True)
        code, out = e.run(script, "--switch", "1992", FAKE_PS_RC="1")
        check("--switch: ps が使えなければ 4 で、キーチェーンも claude も触れない",
              code == 4 and e.log("security.log") == before and e.log("claude.log") == "" and "判定できない" in out)
        for args in (("--switch",), ("--switch", "abc"), ("--switch", "01"), ("--switch", "1992", "--absent", "--absent"),
                     ("--switch", "1992", "--interactive", "--interactive"), ("--switch", "1992", "--interactive", "--absent"),
                     ("--switch", "1992", "--interactive", "--x"), ("--switch", "1992", "--cruise"), ("--switch", "1992", "--switch")):
            (e.base / "claude.log").unlink(missing_ok=True)
            (e.base / "start.log").unlink(missing_ok=True)
            n = len(e.log("ps.log").splitlines())
            code, out = e.run(script, *args)
            check(f"--switch: 引数が違えば（{' '.join(args)}）2 で、ps も claude もループも呼ばない",
                  code == 2 and e.log("claude.log") == "" and e.log("start.log") == "" and len(e.log("ps.log").splitlines()) == n)
    tmp, e = scenario()
    with tmp:
        for name, extra in (("項目が無い", {"FAKE_SEC": "missing"}), ("読めない", {"FAKE_SEC": "locked"}),
                            ("値が空", {"FAKE_SEC": "empty"}), ("先に使われる認証", {"ANTHROPIC_API_KEY": VALUE})):
            code, out = e.run_tty(script, "--switch", "1992", **extra)
            check(f"--switch: {name}なら対話の端末でも登録に進まず 6 で起こさない（値を出さない）",
                  code == 6 and e.log("claude.log") == "" and e.log("start.log") == "" and "add-generic-password" not in e.log("security.log") and not leaks(out))
        code, out = e.run_tty(script, "--account", "work", "--switch", "1992", FAKE_SEC="missing")
        check("--switch: 項目が無ければ --store-token を案内する", code == 6 and "--account work --store-token" in out)
        check("--switch: 止まった理由の「手順:」は切り替えの手順のページを指す", "\n  手順: https://hdknr.github.io/claude-code-setup/usage/switch-account/" in out)
    tmp, e = scenario(uname="Linux")
    with tmp:
        code, out = e.run(script, "--switch", "1992")
        check("--switch: macOS でなければ 6 で、security を呼ばない", code == 6 and e.log("security.log") == "" and e.log("claude.log") == ""
              and e.log("start.log") == "")
    # 残った背景の検査: 台帳の進行中の行の worktree を含む ps の行・run-serial の枠の記録・子の周を名指して、止めずに起こす
    tmp, e = scenario()
    with tmp:
        base = e.base.resolve()
        subprocess.run(["git", "init", "-q", str(base)], check=True, capture_output=True,
                       env={"PATH": os.environ.get("PATH", ""), "HOME": str(base / "home")})
        wt, done_wt = base / "wt-1", base / "wt-9"
        plans = base / ".claude" / "plans"
        plans.mkdir(parents=True)
        (plans / "cruise-issue-1992.json").write_text(json.dumps({"format": 1, "name": "issue-1992", "issues": [
            {"number": 1, "state": "gate", "worktree": str(wt)}, {"number": 9, "state": "merged", "worktree": str(done_wt)}]}),
            encoding="utf-8")
        slots = base / ".git" / "dev-loop-serial"
        slots.mkdir()
        (slots / "slot-0.lock").write_text(json.dumps({"pid": os.getpid(), "cwd": str(wt / "sub"), "command": "python3 scripts/check-all.py",
                                                         "started": "2026-12-16T00:00:00+0000"}), encoding="utf-8")
        (e.base / "ps.txt").write_text(f"555 1 bash -c cd {wt} && sleep 9\n556 1 claude -p x --name cruise-issue-1992-3\n"
                                       f"557 1 python3 {done_wt}/x.py\n558 1 python3 {wt}0/x.py\n"
                                       f"SELF PARENT python3 switch-check.py 1992\nPARENT 1 bash -c cd {wt} && dev-loop-cruise --switch 1992\n", encoding="utf-8")
        code, out = e.run(script, "--switch", "1992")
        check("--switch: 進行中の行の worktree を含む ps の行と子の周を名指す",
              "pid 555・#1 の worktree" in out and "pid 556・子の周" in out)
        check("--switch: run-serial の枠の記録（場所が worktree の下）を名指す", f"pid {os.getpid()}・#1 の worktree（run-serial の枠）" in out)
        check("--switch: 済んだ行の worktree・パスの続きが違うもの（wt-10）は名指さない", "557" not in out and "558" not in out)
        check("--switch: 自分と起動口（直の親）の行は、worktree のパスを含んでも名指さない", "dev-loop-cruise --switch" not in out and "switch-check.py" not in out)
        check("--switch: 残った背景の検査は止めずに起こす", code == 8 and "arg=[1992]" in e.log("start.log"))

    # --cruise（#2013）: 置いた起動口が番号を渡す形。キーチェーンを読まず、cruise-start.py にこのスクリプトの絶対パスと --account を添えて渡す
    tmp, e = scenario()
    with tmp:
        code, out = e.run(script, "--account", "w", "--cruise", "12", "--absent", "x y", "--", "-p")
        check("--cruise: cruise-start.py に --launcher（絶対パス）・--account と後ろをそのまま渡し、その終了コードを返す",
              code == 8 and e.log("start.log").splitlines()[1:] == ["arg=[--launcher]", f"arg=[{script.resolve()}]", "arg=[--account]", "arg=[w]",
                                                                    "arg=[12]", "arg=[--absent]", "arg=[x y]", "arg=[--]", "arg=[-p]"])
        check("--cruise: キーチェーンを読まず、claude を起こさず、トークンを環境に置かない",
              e.log("security.log") == "" and e.log("claude.log") == "" and e.log("start.log").startswith("token=no\n"))
        (e.base / "start.log").unlink()
        code, out = e.run(script, "--cruise", "12", "--interactive", ANTHROPIC_API_KEY=VALUE)
        check("--cruise: --account が無ければ渡さない・判定は cruise-start.py に任せる",
              code == 8 and e.log("start.log").splitlines()[1:] == ["arg=[--launcher]", f"arg=[{script.resolve()}]", "arg=[12]", "arg=[--interactive]"])

    # プラグインの SessionStart のフック（--session-start-hook）
    tmp, e = scenario()
    with tmp:
        target = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
        code, out = e.run(script, "--session-start-hook", ANTHROPIC_API_KEY=VALUE)
        check("フック: 無ければ ~/.local/bin/dev-loop-cruise を実行可能で置き、0", code == 0 and target.is_file()
              and os.access(target, os.X_OK) and "置いた" in out and str(target) in out)
        check("フック: 置いたときに PATH と先に使われる認証の点検を出す（値は出さない）",
              "PATH" in out and "点検" in out and "ANTHROPIC_API_KEY" in out and not leaks(out))
        check("フック: 無効にする方法を言う", "DEV_LOOP_LAUNCHER_HOOK=off" in out)
        check("フック: キーチェーンに触れない", e.log("security.log") == "")
        body = target.read_text(encoding="utf-8")
        st = target.stat()
        code, out = e.run(script, "--session-start-hook")
        check("フック: 在れば何もしない（出力なし・中身も時刻も変えない）", code == 0 and out == ""
              and target.read_text(encoding="utf-8") == body and target.stat().st_mtime_ns == st.st_mtime_ns)
        e.plugin("2.30.0")
        code, out = e.run_exec(target, "--check")
        check("フック: 置いた起動口は --check を本体へ渡す", "arg=[--check]" in e.log("launcher.log")
              and "dev-loop:cruise" not in e.log("launcher.log"))
        code, out = e.run_exec(target, "--account", "w", "--check")
        check("起動口: --account w --check", "arg=[--account]" in e.log("launcher.log") and "arg=[--check]" in e.log("launcher.log"))
        (e.base / "launcher.log").unlink(missing_ok=True)
        code, out = e.run_exec(target, "--account", "w", "--switch", "1992", "--absent")
        check("起動口: --account w --switch 1992 --absent を本体へそのまま渡す",
              e.log("launcher.log").splitlines()[1:] == ["arg=[--account]", "arg=[w]", "arg=[--switch]", "arg=[1992]", "arg=[--absent]"])
        (e.base / "launcher.log").unlink(missing_ok=True)
        old = body.replace("# 起動口の形: 4（番号は --cruise に渡す・--check・--switch を渡す）\n", "")
        target.write_text(old, encoding="utf-8")
        code, out = e.run(script, "--session-start-hook")
        check("フック: 前の形の起動口は書き直さず、1 行知らせる", code == 0 and target.read_text(encoding="utf-8") == old
              and len(out.strip().splitlines()) == 1 and "前の形" in out and "--install-launcher" in out)
        check("フック: どの形でもキーチェーンに触れない", e.log("security.log") == "")
        code, out = e.run(script, "--install-launcher")
        check("フック: --install-launcher で置いた起動口と同じ中身", target.read_text(encoding="utf-8") == body)
    tmp, e = scenario()
    with tmp:
        target = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
        target.parent.mkdir(parents=True)
        target.write_text("#!/bin/sh\necho mine\n", encoding="utf-8")
        code, out = e.run(script, "--session-start-hook")
        check("フック: 置いた起動口でない同名のファイルは上書きせず、1 行知らせて 0",
              code == 0 and target.read_text(encoding="utf-8") == "#!/bin/sh\necho mine\n"
              and len(out.strip().splitlines()) == 1 and "上書きしない" in out)
        target.unlink()
        victim = e.base / "victim"
        target.symlink_to(victim)
        code, out = e.run(script, "--session-start-hook")
        check("フック: 切れたシンボリックリンクは上書きせず（リンク先に書かず）、1 行知らせて 0",
              code == 0 and not victim.exists() and target.is_symlink() and len(out.strip().splitlines()) == 1)
        real = e.base / "real-launcher"
        e.run(script, "--install-launcher", str(e.base / "rl"))
        made = (e.base / "rl" / "dev-loop-cruise")
        check("試料: --install-launcher で起動口を置ける（リンク先の試料）", made.is_file())
        if made.is_file():
            made.rename(real)
        else:
            real.write_text("#!/bin/bash\n# launch-with-long-token.sh --install-launcher が置いた起動口\n", encoding="utf-8")
        rb = real.read_text(encoding="utf-8")
        target.unlink()
        target.symlink_to(real)
        code, out = e.run(script, "--session-start-hook")
        check("フック: 起動口へのシンボリックリンクも書き直さず（リンク先を変えず）、1 行知らせて 0",
              code == 0 and real.read_text(encoding="utf-8") == rb and len(out.strip().splitlines()) == 1)
        check("フック: 止まる形でもキーチェーンに触れない", e.log("security.log") == "")
    tmp, e = scenario()
    with tmp:
        target = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
        code, out = e.run(script, "--session-start-hook", DEV_LOOP_LAUNCHER_HOOK="off")
        check("フック: DEV_LOOP_LAUNCHER_HOOK=off なら何も書かず何も出さない", code == 0 and out == "" and not target.exists())
        local = e.base / "home" / ".local"
        if local.is_dir():
            shutil.rmtree(local)
        local.write_text("not a dir", encoding="utf-8")
        code, out = e.run(script, "--session-start-hook")
        check("フック: 置けない（書けない）ときもセッションを止めない（0）・置かなかったと言う",
              code == 0 and "置かなかった" in out and not target.exists())
    tmp, e = scenario(uname="Linux")
    with tmp:
        target = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
        code, out = e.run(script, "--session-start-hook")
        check("フック: macOS でなければ何もしない", code == 0 and out == "" and not target.exists())

    # UTF-8 のロケール（フックは利用者の LANG を受け継ぐ——#1718 の実機確認）で、変数の直後の全角文字が展開を壊さない
    if UTF8:
        loc = {"LC_ALL": UTF8, "LANG": UTF8}
        tmp, e = scenario()
        with tmp:
            target = e.base / "home" / ".local" / "bin" / "dev-loop-cruise"
            code, out = e.run(script, "--session-start-hook", **loc)
            check("UTF-8: フックが置いた場所を出す", code == 0 and f"置いた: {target}（" in out)
            e.fake("dev-loop-cruise", "#!/bin/sh\nexit 0\n")
            code, out = e.run(script, "--check", **loc)
            check("UTF-8: --check が PATH の起動口の場所を出す", f"（{e.bin / 'dev-loop-cruise'}）" in out)
            code, out = e.run(script, "--check", FAKE_SEC="locked", **loc)
            check("UTF-8: --check が読めなかった終了コードを出す", "終了コード 36——" in out)
            code, out = e.run(script, "--status", FAKE_SEC="locked", **loc)
            check("UTF-8: --status が読めなかった終了コードを出す", "終了コード 36——" in out)
            e.plugin("2.30.0")
            code, out = e.run_exec(target, "1", CLAUDE_CONFIG_DIR=str(e.base / "nowhere"), **loc)
            check("UTF-8: 起動口が探した場所を出す", f"（{e.base / 'nowhere'}/plugins/cache/claude-code-setup/dev-loop）" in out)
            code, out = e.run(script, FAKE_SEC="locked", **loc)
            check("UTF-8: 起動が読めなかった終了コードを出す", code == 2 and "終了コード 36——" in out)
            code, out = e.run_tty(script, FAKE_SEC="missing", FAKE_ADD_RC="5", **loc)
            check("UTF-8: 起動のときの登録の失敗の終了コードを出す", code == 2 and "終了コード 5）" in out)
    return bad


MUTATIONS = {
    "macOS でなくても読む": ('\nif [ "$(uname -s)" != "Darwin" ]; then\n    stop 2', '\nif false; then\n    stop 2'),
    "先に使われる認証を見ない": ("for name in ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY; do", "for name in; do"),
    "API キーを見ない": ("for name in ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY; do", "for name in ANTHROPIC_AUTH_TOKEN; do"),
    "項目が無くても起動する": ('if [ "$rc" -eq 44 ]; then\n    stop 2', 'if false; then\n    stop 2'),
    "値が空でも起動する": ('if [ -z "$token" ]; then', "if false; then"),
    "security が無くても進む": ("\nif ! command -v security >/dev/null 2>&1; then", "\nif false; then"),
    "引数を割る": ('exec claude "$@"', "exec claude $*"),
    "トークンを出す": ('export CLAUDE_CODE_OAUTH_TOKEN="$token"', 'echo "$token" >&2\nexport CLAUDE_CODE_OAUTH_TOKEN="$token"'),
    "環境の古い値を残す": ('export CLAUDE_CODE_OAUTH_TOKEN="$token"',
                    'export CLAUDE_CODE_OAUTH_TOKEN="${CLAUDE_CODE_OAUTH_TOKEN:-$token}"'),
    "セッションの中でも入れる": ('    if [ "$CLAUDECODE" = "1" ]; then\n        # セッションの Bash', "    if false; then\n        # セッションの Bash"),
    "-w を最後に置かない": ('-j "launch-with-long-token.sh --store-token $(date -u +%Y-%m-%dT%H:%M:%SZ)" -w',
                      '-w -j "launch-with-long-token.sh --store-token $(date -u +%Y-%m-%dT%H:%M:%SZ)"'),
    "-U を付けない": ("security add-generic-password -U -a", "security add-generic-password -a"),
    "--status で値を読む": ('    attrs=$(security find-generic-password -s "$SERVICE" 2>/dev/null)',
                       '    attrs=$(security find-generic-password -s "$SERVICE" -w 2>/dev/null)'),
    "--account を無視する": ('    SERVICE="claude-long-token-$2"\n', '    SERVICE="claude-long-token"\n'),
    "--account の名前を検めない": ('if ! [[ "$2" =~', 'if false && [[ "$2" =~'),
    "- で始まる名前を通す": ('[[ "$2" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]', '[[ "$2" =~ ^[A-Za-z0-9._-]+$ ]]'),
    "名前を行ごとに照合する": ('if ! [[ "$2" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then',
                       "if ! printf '%s' \"$2\" | grep -Eq '^[A-Za-z0-9][A-Za-z0-9._-]*$'; then"),
    "xtrace を止めない": ("set +x\n", "\n"),
    "--account= の形を見ない": (' || [ "${arg#--account=}" != "$arg" ]', ""),
    "--store-token・--status の後ろの引数を捨てる": ("    if [ $# -gt 1 ]; then\n        # 後ろの引数", "    if false; then\n        # 後ろの引数"),
    "--store-token で --account を無視する": ('security add-generic-password -U -a "$USER" -s "$SERVICE"',
                                        'security add-generic-password -U -a "$USER" -s "claude-long-token"'),
    "--account を先頭でしか見ない": ('    if [ "$arg" = "--account" ] || [ "${arg#--account=}" != "$arg" ]; then', "    if false; then"),
    "読めなかったのを「無い」と言う": ('if [ "$rc" -eq 44 ]; then\n    stop 2', 'if [ "$rc" -ne 0 ]; then\n    stop 2'),
    "--status で読めなかったのを「無い」と言う": ('    if [ "$rc" -eq 44 ]; then\n        echo', '    if [ "$rc" -ne 0 ]; then\n        echo'),
    "44 でない失敗を見ない": ('elif [ "$rc" -ne 0 ]; then\n    # 44', 'elif false; then\n    # 44'),
    "対話の端末でなくても登録に進む": ('\nif [ "$rc" -eq 44 ] && [ -t 0 ] && [ "$CLAUDECODE" != "1" ]; then', '\nif [ "$rc" -eq 44 ] && [ "$CLAUDECODE" != "1" ]; then'),
    "セッションの中でも登録に進む": ('\nif [ "$rc" -eq 44 ] && [ -t 0 ] && [ "$CLAUDECODE" != "1" ]; then', '\nif [ "$rc" -eq 44 ] && [ -t 0 ]; then'),
    "44 以外でも登録に進む": ('\nif [ "$rc" -eq 44 ] && [ -t 0 ]', '\nif [ "$rc" -ne 0 ] && [ -t 0 ]'),
    "登録の失敗を言わない": ('if [ "$store_rc" -ne 0 ]; then', "if false; then"),
    "登録の後に読み直さない": ('    read_token\nfi\nif [ "$rc" -eq 44 ]; then', 'fi\nif [ "$rc" -eq 44 ]; then'),
    "登録に進む前に認証の衝突を見ない": ('for name in ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY; do\n    if [ -n', 'for name in ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY; do\n    if false && [ -n'),
    "起動口が文字列順で版を選ぶ": ("sort -V | tail -1", "sort | tail -1"),
    "起動口を実行可能にしない": ('    chmod +x "$target" || return 2\n', ""),
    "起動口が番号を --cruise で渡さない": ('exec bash "$script" "${account[@]}" --cruise "$@"', 'exec bash "$script" "${account[@]}" "/dev-loop:cruise $*"'),
    "起動口が番号の後ろを割る": ('exec bash "$script" "${account[@]}" --cruise "$@"', 'exec bash "$script" "${account[@]}" --cruise $*'),
    "起動口が --account を渡さない": ('account=(--account "$2")', "account=()"),
    "起動口が --store-token を cruise の引数にする": ('--store-token | --status | --check | --switch)\n    exec bash "$script"', '--never)\n    exec bash "$script"'),
    "起動口が引数なしで cruise を起こす": ('"")\n    echo "使い方:', '"x")\n    echo "使い方:'),
    "起動口の置き場所を無視する": ('dir="${2:-$HOME/.local/bin}"', 'dir="$HOME/.local/bin"'),
    "シンボリックリンクを上書きする": ('if [ -L "$target" ] || { [ -e "$target" ] && ! grep', 'if { [ -e "$target" ] && ! grep'),
    "起動口が親 Issue の番号を見ない": ('if ! [[ "$1" =~ ^[0-9]+$ ]]; then', 'if false; then'),
    "44 の案内に cruise の引数を付けない": ('bash $0 ${ACCT}\\"/dev-loop:cruise <親> [--absent]\\" を打てば', 'bash $0 ${ACCT}を打てば'),
    "同名の別ファイルを上書きする": ('{ [ -e "$target" ] && ! grep -qF', "{ false && ! grep -qF"),
    "--install-launcher が --account を無視する": ('    if [ -n "$ACCT" ]; then\n        echo "launch-with-long-token: --install-launcher', '    if false; then\n        echo "launch-with-long-token: --install-launcher'),
    "--install-launcher の余分な引数を捨てる": ('    if [ $# -gt 2 ]; then\n        echo "launch-with-long-token: --install-launcher', '    if false; then\n        echo "launch-with-long-token: --install-launcher'),
    "起動口の中の変数を置くときに展開する": ("cat >\"$target\" <<'LAUNCHER_EOF'", 'cat >"$target" <<LAUNCHER_EOF'),
    "案内に --account を付けない": ('    ACCT="--account $2 "\n', '    ACCT=""\n'),
    # #1718
    "認証の一覧から API キーを落とす": ('AUTH_NAMES="ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY"', 'AUTH_NAMES="ANTHROPIC_AUTH_TOKEN"'),
    "認証の名前でなく値を出す": ('echo "  ✗ $name が環境にある', 'echo "  ✗ ${!name} が環境にある'),
    "手がかりで行の中身を出す": ('echo "      手がかり: $path:$n"', 'echo "      手がかり: $path:$n $line"'),
    "手がかりがコメントの行にも当たる": ('local re="^[[:space:]]*((export', 'local re="((export'),
    "手がかりが export の並びを見ない": ('|| [[ "$line" =~ $re2 ]]', ''),
    "手がかりを探さない": ('        rc_hints "$name"\n', ''),
    "手がかりが無いとき「ほかの場所」と言わない": ('    if [ "$found" -eq 0 ]; then\n', '    if false; then\n'),
    "--status で先に使われる認証を見ない": ('    if [ -n "$AUTH_FOUND" ]; then\n        auth_report\n        if [ "$status"', '    if false; then\n        auth_report\n        if [ "$status"'),
    "--status で 3 にしない": ('            status=3\n', '            status=0\n'),
    "--status で項目が無いのを 3 に上書きする": ('if [ "$status" -eq 0 ]; then\n            status=3', 'if true; then\n            status=3'),
    "--check が claude を起動する": ('    exit "$first"\nfi', '    exec claude\nfi'),
    "--check の終了コードが最後の理由": ('        if [ "$first" -eq 0 ]; then first=$1; fi', '        first=$1'),
    "--check が登録に進む見込みを止まる理由にする": ('    elif [ "$rc" -eq 44 ] && [ -t 0 ] && [ "$CLAUDECODE" != "1" ]; then', '    elif false; then'),
    "--check がセッションの中でも登録に進むと言う": ('    elif [ "$rc" -eq 44 ] && [ -t 0 ] && [ "$CLAUDECODE" != "1" ]; then', '    elif [ "$rc" -eq 44 ] && [ -t 0 ]; then'),
    "--check が項目が無いのを止まる理由にしない": ('--store-token"\n            reason 2', '--store-token"'),
    "--check が読めないのを止まる理由にしない": ('など）——止まる（2）"\n            reason 2', 'など）——止まる（2）"'),
    "--check が macOS でなくても security を呼ぶ": ('    if [ "$platform" = ok ]; then', '    if true; then'),
    "--check が macOS を見ない": ('        platform=ng\n        reason 2\n    elif', '        platform=ng\n    elif'),
    "--check が先に使われる認証を見ない": ('    if [ -n "$AUTH_FOUND" ]; then\n        auth_report\n        reason 3', '    if false; then\n        auth_report\n        reason 3'),
    "--check が PATH を見ない": ('launcher=$(command -v dev-loop-cruise 2>/dev/null)', 'launcher='),
    "--check がセッションの中を言わない": ('    if [ "$CLAUDECODE" = "1" ]; then\n        echo "  - Claude Code のセッションの中で点検した', '    if false; then\n        echo "  - Claude Code のセッションの中で点検した'),
    "--check の後ろの引数を許す": ('    if [ $# -gt 1 ]; then\n        echo "launch-with-long-token: --check', '    if false; then\n        echo "launch-with-long-token: --check'),
    "--install-launcher で点検しない": ('--store-token）"\n    install_summary\n', '--store-token）"\n'),
    "フックで点検しない": ('    path_note "$dir"\n    install_summary\n    exit 0\nfi\n\nif [ "$1" = "--check" ]', '    path_note "$dir"\n    exit 0\nfi\n\nif [ "$1" = "--check" ]'),
    "置いたときの点検がキーチェーンを読む": ('        echo "  点検: 先に使われる認証は環境に無い', '        keychain_attrs\n        echo "  点検: 先に使われる認証は環境に無い'),
    "フックが off を見ない": ('[ "$DEV_LOOP_LAUNCHER_HOOK" = "off" ] || ', ''),
    "フックが macOS でなくても置く": (' || [ "$(uname -s 2>/dev/null)" != "Darwin" ]', ''),
    "フックが在る起動口を書き直す": ('        fi\n        exit 0\n    fi\n    if ! msg=', '        fi\n    fi\n    if ! msg='),
    "フックが前の形を知らせない": ('if ! grep -qF -- "$LAUNCHER_FORM"', 'if false && ! grep -qF -- "$LAUNCHER_FORM"'),
    "フックが置けないとき非 0 で終わる": ('DEV_LOOP_LAUNCHER_HOOK=off）"\n        exit 0\n    fi\n    echo "dev-loop: cruise の起動口を置いた', 'DEV_LOOP_LAUNCHER_HOOK=off）"\n        exit 2\n    fi\n    echo "dev-loop: cruise の起動口を置いた'),
    "フックが置けないとき黙る": ('        echo "dev-loop: cruise の起動口を置かなかった', '        : "dev-loop: cruise の起動口を置かなかった'),
    "フックが無効にする方法を言わない": ('置かせないなら DEV_LOOP_LAUNCHER_HOOK=off）"', '）"'),
    "フックがシンボリックリンクを起動口と読む": ('    if [ ! -L "$target" ] && [ -e "$target" ]', '    if [ -e "$target" ]'),
    "起動口が --check を渡さない": ('--store-token | --status | --check | --switch)\n    exec', '--store-token | --status | --switch)\n    exec'),
    "起動口に形の印を書かない": ('# 起動口の形: 4（番号は --cruise に渡す・--check・--switch を渡す）', '# 起動口の形: 3（--check・--switch を渡す）'),
    # UTF-8 のロケールでだけ判別する（LOCALE_MUTATIONS）
    "フックの置いた場所を UTF-8 で壊す": ('置いた: ${target}（使い方', '置いた: $target（使い方'),
    "--check の PATH の場所を UTF-8 で壊す": ('PATH にある（${launcher}）"', 'PATH にある（$launcher）"'),
    "--check の終了コードを UTF-8 で壊す": ('終了コード ${rc}——キーチェーンのロック・アクセスの拒否など）——止まる（2）"', '終了コード $rc——キーチェーンのロック・アクセスの拒否など）——止まる（2）"'),
    "--status の終了コードを UTF-8 で壊す": ('終了コード ${rc}——キーチェーンのロック・アクセスの拒否など）"\n        status=2', '終了コード $rc——キーチェーンのロック・アクセスの拒否など）"\n        status=2'),
    "起動口の探した場所を UTF-8 で壊す": ('見つからない（${base}）"', '見つからない（$base）"'),
    "起動の読めなかった終了コードを UTF-8 で壊す": ('終了コード ${rc}——キーチェーンのロック・アクセスの拒否など。security unlock-keychain', '終了コード $rc——キーチェーンのロック・アクセスの拒否など。security unlock-keychain'),
    "登録の失敗の終了コードを UTF-8 で壊す": ('終了コード ${store_rc}）"', '終了コード $store_rc）"'),
    "--check が前の形の起動口を見分けない": ('    if [ -n "$launcher" ] && grep -qF -- "$LAUNCHER_MARK" "$launcher" 2>/dev/null && ! grep', '    if false && grep -qF -- "$LAUNCHER_MARK" "$launcher" 2>/dev/null && ! grep'),
    # #1982
    "--switch が動いている cruise でも先へ進む": ('    if [ "$check_rc" -eq 7 ]; then\n        exit 7', '    if false; then\n        exit 7'),
    "--switch が判定できなくても起こす": ('    elif [ "$check_rc" -ne 0 ]; then\n        echo "launch-with-long-token: 同じ親', '    elif false; then\n        echo "launch-with-long-token: 同じ親'),
    "--switch が登録に進む": ('    read_token\n    if [ "$rc" -eq 44 ]; then\n        stop 6',
                         '    read_token\n    if [ "$rc" -eq 44 ] && [ -t 0 ]; then\n        security add-generic-password -U -a "$USER" -s "$SERVICE" -w\n        read_token\n    fi\n    if [ "$rc" -eq 44 ]; then\n        stop 6'),
    "--switch が先に使われる認証を見ない": ('    auth_in_env\n    if [ -n "$AUTH_FOUND" ]; then\n        auth_report >&2', '    auth_in_env\n    if false; then\n        auth_report >&2'),
    "--switch が macOS を見ない": ('    if [ "$(uname -s)" != "Darwin" ]; then\n        stop 6', '    if false; then\n        stop 6'),
    "--switch が空の値で起こす": ('    if [ -z "${token}" ]; then\n        stop 6', '    if false; then\n        stop 6'),
    "--switch が --absent のほかを通す": ('        if [ "$arg" = "--absent" ] && [ -z "$absent" ]; then', '        if true; then'),
    "--switch が親の番号を見ない": ('    if ! [[ "$1" =~ ^[1-9][0-9]*$ ]]; then\n        echo "launch-with-long-token: --switch', '    if false; then\n        echo "launch-with-long-token: --switch'),
    "--switch が既定で今の形を起こす": ('    if [ -n "$interactive" ]; then\n        # 今の形', '    if true; then\n        # 今の形'),
    "--switch が --interactive を既定に落とす": ('    if [ -n "$interactive" ]; then\n        # 今の形', '    if false; then\n        # 今の形'),
    "--switch がトークンを環境に残す": ('    unset token\n    here=$(cd "$here" && pwd -P) || exit 4', '    export CLAUDE_CODE_OAUTH_TOKEN="${token}"\n    here=$(cd "$here" && pwd -P) || exit 4'),
    "--switch が既定で --account を渡さない": ('"${ACCT_ARGS[@]}" --switch "$parent" "${rest[@]}"', '--switch "$parent" "${rest[@]}"'),
    "--switch が既定でループの引数を落とす": ('"${ACCT_ARGS[@]}" --switch "$parent" "${rest[@]}"', '"${ACCT_ARGS[@]}" --switch "$parent"'),
    "--switch が --interactive と後ろを一緒に通す": ('    if [ -n "$interactive" ] && { [ -n "$absent" ] || [ ${#rest[@]} -gt 0 ]; }; then', '    if false; then'),
    "--switch が --interactive に --account を渡さない": ('"${ACCT_ARGS[@]}" "$parent" --interactive', '"$parent" --interactive'),
    "--switch がモードを 2 度通す": ('[ "$arg" = "--switch" ] || [ "$arg" = "--cruise" ]; then', '[ "$arg" = "--never" ]; then'),
    "--cruise がキーチェーンを読む": ('キーチェーンはここで読まない\n    shift\n', 'キーチェーンはここで読まない\n    shift\n    read_token\n'),
    "--cruise が --account を渡さない": ('--launcher "$here/${0##*/}" "${ACCT_ARGS[@]}" "$@"', '--launcher "$here/${0##*/}" "$@"'),
    "--cruise が後ろを割る": ('--launcher "$here/${0##*/}" "${ACCT_ARGS[@]}" "$@"', '--launcher "$here/${0##*/}" "${ACCT_ARGS[@]}" $*'),
    "--switch が 4 のほかの終了コードで止まる": ('        exit 4\n    fi\n    if [ "$(uname -s)"', '        exit 2\n    fi\n    if [ "$(uname -s)"'),
    "--switch の止まる理由が切り替えの手順を指さない": ('    PAGE="$SWITCH_PAGE"', '    :'),
    "起動口が --switch を渡さない": ('--store-token | --status | --check | --switch)\n    exec', '--store-token | --status | --check)\n    exec'),
    "--check が前の形を止まる理由に数える": ('置き直す: bash $0 --install-launcher"\n    elif', '置き直す: bash $0 --install-launcher"\n        reason 2\n    elif'),
}
LOCALE_MUTATIONS = {k for k in MUTATIONS if k.endswith("を UTF-8 で壊す")}

# switch-check.py（#1982）の「守る」の各行に 1 つ以上
CHECK_MUTATIONS = {
    "別の番号（後ろに数字）も数える": ('r"/dev-loop:cruise\\s+" + p + r"(?![0-9])', 'r"/dev-loop:cruise\\s+" + p + r"'),
    "外側のループを見ない": ('|outer-loop\\.py(?:', '|outer-loop\\.pyX(?:'),
    "外側のループで番号の前のオプションを見ない": ('outer-loop\\.py(?:\\s+\\S+)*?\\s+', 'outer-loop\\.py\\s+'),
    "外側のループで先頭の 0 を見ない": ('\\s+0*" + p', '\\s+" + p'),
    "自分と起動口も数える": ("if pid not in mine and pattern.search(cmd)", "if pattern.search(cmd)"),
    "起動口を数える": ("mine = {os.getpid(), os.getppid()}", "mine = {os.getpid()}"),
    "上の祖先も除く": ("    mine = {os.getpid(), os.getppid()}",
                  "    mine = set()\n    _p, _up = os.getpid(), {a: b for a, b, _c in rows}\n    while _p and _p not in mine:\n        mine.add(_p)\n        _p = _up.get(_p)"),
    "自分と起動口を残った背景の検査に名指す": ("    seen = set(mine)  #", "    seen = set()  #"),
    "残った背景の検査で止まる": ('        say("  名指すだけで止めない', '        return EXIT_RUNNING\n        say("  名指すだけで止めない'),
    "ps が使えなくても進む": ("        return EXIT_UNKNOWN\n    mine", "        rows = []\n    mine"),
    "枠の記録を見ない": ("        for info in slot_holders():", "        for info in []:"),
    "パスの続きに当たる": ('r"(?=/|\\s|$|[\'\\"])"', 'r""'),
    "済んだ行の worktree も見る": ('and r.get("state") in ACTIVE]', ']'),
}


HOOKS = REAL_REPO / "plugins" / "dev-loop" / "hooks" / "hooks.json"


def hooks_json() -> list[str]:
    """プラグインのフックの登録（#1718）。本物の Claude Code が発火させるかはここでは見ない（公開ページの「確かめていないこと」）。"""
    bad = []
    try:
        data = json.loads(HOOKS.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"hooks.json を読めない（{exc}）"]
    entries = data.get("hooks", {}).get("SessionStart", []) if isinstance(data, dict) else []
    cmds = [h.get("command", "") for ent in entries if isinstance(ent, dict) and ent.get("matcher") == "startup"
            for h in ent.get("hooks", []) if isinstance(h, dict) and h.get("type") == "command"]
    rel = "skills/dev-loop/scripts/launch-with-long-token.sh"
    if len(cmds) != 1:
        bad.append(f"hooks.json: SessionStart（matcher startup）の command がちょうど 1 つでない（{len(cmds)}）")
    for c in cmds:
        if '"${CLAUDE_PLUGIN_ROOT}/' + rel + '"' not in c or not c.rstrip().endswith("--session-start-hook"):
            bad.append(f"hooks.json: command が本体を ${{CLAUDE_PLUGIN_ROOT}} から --session-start-hook で呼ばない（{c}）")
    if not (HOOKS.parent.parent / rel).is_file() or (HOOKS.parent.parent / rel).resolve() != SCRIPT.resolve():
        bad.append("hooks.json: ${CLAUDE_PLUGIN_ROOT} の先に本体が無い")
    other = [k for k in (data.get("hooks", {}) if isinstance(data, dict) else {}) if k != "SessionStart"]
    if other:
        bad.append(f"hooks.json: SessionStart のほかのフックがある（{other}）")
    return bad


def main() -> int:
    failures = []
    print("フックの登録（hooks.json）")
    hb = hooks_json()
    for name in hb:
        print(f"  FAIL {name}")
    if not hb:
        print("  ok   SessionStart（startup）が本体を --session-start-hook で呼ぶ")
    failures += hb
    src = SCRIPT.read_text(encoding="utf-8")
    check_src = SWITCH_CHECK.read_text(encoding="utf-8")

    def tree(root, launcher, checker):
        """プラグインと同じ並び（skills/dev-loop/scripts・skills/cruise/scripts）で写す——--switch が ../../cruise/scripts/switch-check.py を呼ぶ。"""
        d = Path(root) / "skills" / "dev-loop" / "scripts"
        c = Path(root) / "skills" / "cruise" / "scripts"
        d.mkdir(parents=True, exist_ok=True)
        c.mkdir(parents=True, exist_ok=True)
        (d / "launch-with-long-token.sh").write_text(launcher, encoding="utf-8")
        shutil.copy(LEDGER, d / "ledger.py")
        (c / "switch-check.py").write_text(checker, encoding="utf-8")
        (c / "cruise-start.py").write_text(FAKE_START, encoding="utf-8")
        return d / "launch-with-long-token.sh"

    print("陽性対照（元の本体）")
    with tempfile.TemporaryDirectory() as orig:
        bad = suite(tree(orig, src, check_src))
    for name in bad:
        print(f"  FAIL {name}")
    failures += bad
    if not bad:
        print("  ok   全シナリオ")
    print("変異テスト")
    # 変異の観測は互いに独立（変異ごとに別の木・試料ごとに別の一時ディレクトリ）なので、同時に当てる（#1982 で試料が増え、直列では 15 分を超えた）。
    # 出力の並びは変異の並びのまま
    jobs = []
    for name, (old, new) in CHECK_MUTATIONS.items():
        if check_src.count(old) != 1:
            jobs.append((name, "（switch-check.py）", None, f"変異「{name}」（switch-check.py）の置換元が本体に 1 つだけ無い"))
        else:
            jobs.append((name, "（switch-check.py）", (src, check_src.replace(old, new)), None))
    for name, (old, new) in MUTATIONS.items():
        if name in LOCALE_MUTATIONS and not UTF8:
            jobs.append((name, "", None, ""))
        elif src.count(old) != 1:
            jobs.append((name, "", None, f"変異「{name}」の置換元が本体に 1 つだけ無い"))
        else:
            jobs.append((name, "", (src.replace(old, new), check_src), None))

    def observe(job, root):
        name, where, bodies, _ = job
        try:
            return bool(suite(tree(root, *bodies))), ""
        except Exception as exc:  # 変異が試料の前提を壊して、シナリオが途中で倒れた——緑ではない（陽性対照では例外を許さない）
            return True, f"（シナリオが例外で倒れた: {type(exc).__name__}）"

    with tempfile.TemporaryDirectory() as tmp:
        runnable = [(i, job) for i, job in enumerate(jobs) if job[2] is not None]
        with concurrent.futures.ThreadPoolExecutor(max_workers=JOBS) as pool:
            futures = {i: pool.submit(observe, job, Path(tmp) / f"m{i}") for i, job in runnable}
            results = {i: f.result() for i, f in futures.items()}
    for i, (name, where, bodies, problem) in enumerate(jobs):
        if bodies is None:
            if problem:
                print(f"  FAIL {problem}")
                failures.append(name)
            else:
                print(f"  --   変異「{name}」は当てられない（この機械の bash は UTF-8 で展開が壊れない——判別しない）")
            continue
        killed, how = results[i]
        print(f"  {'ok  ' if killed else 'FAIL'} 変異「{name}」{where}が{'赤になる' if killed else '緑のまま'}{how}")
        if not killed:
            failures.append(name)
    print()
    print("FAIL" if failures else "OK", f"（失敗 {len(failures)} 件）")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
