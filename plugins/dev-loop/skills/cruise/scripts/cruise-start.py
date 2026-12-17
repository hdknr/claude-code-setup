#!/usr/bin/env python3
r"""cruise を、起動のときに確かめた後、端末から切り離した外側のループ（`outer-loop.py`）で回す起動口の本体（#2013。#2004 の前半）。

    python3 <このスキルの base ディレクトリ>/scripts/cruise-start.py --launcher <本体> [--account <名前>] <親> [--absent] [--no-timer] [--interval <分>] \
        [<outer-loop.py に渡す引数> …] [-- <claude に足す引数> …]          # 既定: 確かめて、切り離したループで回す
    python3 <…>/cruise-start.py --launcher <本体> [--account <名前>] <親> --interactive    # 今の形——対話の claude "/dev-loop:cruise <親>"
    python3 <…>/cruise-start.py --launcher <本体> <親> --status|--timer-remove            # 状態を見る・保険を外す
    python3 <…>/cruise-start.py --launcher <本体> [--account <名前>] <親> --tick [<ループの引数> …]   # 保険（OS のジョブ）が打つ形
    python3 <…>/cruise-start.py --launcher <本体> [--account <名前>] --switch <親> [--absent] [<ループの引数> …]   # 本体の --switch が渡す

**ふだんは直に打たない**——置いた起動口 `dev-loop-cruise <親> …` と本体 `launch-with-long-token.sh --cruise …` がここへ渡す
（`<本体>` はその `launch-with-long-token.sh` の絶対パス）。**対象リポジトリの中（メインの作業ツリーでも worktree でもよい）で打つ**——台帳の場所は
dev-loop の `ledger.py path` が決める。使い方の案内は公開ページ https://hdknr.github.io/claude-code-setup/plugins/dev-loop-cruise/ を正とする。

## なぜ在るのか（#2004・#2013）

対話のセッションで回す cruise は、利用上限で止まっても自分で戻れず（自動継続しない例・タイマーが発火しない例。cruise の `references/usage-limit.md`）、
端末を閉じれば止まる。外側のループ（`outer-loop.py` + `claude -p`）は上限を読んで待ち、端末に依らずに回せるが、利用者が自分で組む必要があった。
この起動口は、**起動のときだけ対話で確かめ、あとは切り離したループと OS のジョブ（launchd）の保険で回す**のを既定にする。spec-loop の `autopilot-start.py`（#1944・#1948）と同じ形
（ロック・終わりの記録・fork と setsid・launchd の `--tick`）で、**読み込まない**（プラグインをまたいで読まない）。

## 既定の起動（`<親>`。`--absent` は別名）

1. ループの引数を `outer-loop.py` の `build_parser` に当てる（`--claude`・`--absent` は起動口が決めるので渡せない）。読めなければ 2。
2. 同じ親のループがロック（台帳の隣の `cruise-issue-<親>-run.lock`）を持っていれば、記録の pid を名指して 7——起こさない・止めない。
3. **台帳が無ければ**、対話の `bash <本体> [--account <名前>] "/dev-loop:cruise <親> --absent --launch"` を端末で起こして待つ（印 `--launch` は、cruise のスキルが
   起動時の問いを確かめて台帳を作ったら、周を始めずに止まる印——スキルの §3）。**終わった後に台帳が無ければ 3**（答えが無かった——起こさない）。
   台帳が在れば対話を起こさない（`--absent` の再開は訊かない）。
4. 台帳の `ledger.py status` を見る——5（済んだ）なら保険を外して 0、3（人待ち）なら 3、4 なら 4。0 のときだけ続ける。
5. トークンが使えるか（`bash <本体> [--account <名前>] --status`）——0 でなければ 6。
6. 保険を張る（下の「保険」。`--no-timer` なら張らず、張ってあれば外す）。張れなければ 4（置いた起動口が無ければ 3）——ループは起こさない。
7. ロックを取り、外側のループ `outer-loop.py <親> --absent --claude "bash <本体> [--account <名前>]" [<ループの引数>] [-- <claude の引数>]` を、
   **fork と setsid で端末から切り離して**起こし、起動口はすぐ 0 で返る。切り離した子がロックを持ち続け、ループの終わりを記録（`cruise-issue-<親>-run.record`）に書く。
   ループの出力は `cruise-issue-<親>-run.log` に足していく（`outer-loop.py` の起動ごとの出力は今までどおり `cruise-issue-<親>-loop/`）。

**台帳の隣に置くファイルを `.json` で終えない**——`merge-pr.py` は `.claude/plans/cruise-*.json` を全部台帳として読む。
**台帳の `timer` に書かない**——`timer` はセッションの中のタイマー（`CronCreate`）への利用者の答えで、`張った` と書くと `claude -p` の親が張り直しの規定で `CronCreate` しうる。

## 保険（OS のジョブ。macOS の launchd だけ）

ジョブの名前は `io.github.hdknr.dev-loop-cruise.<リポジトリの指紋 12 桁>.issue-<親>`、plist は `~/Library/LaunchAgents/<名前>.plist`、
`--interval` 分（既定 30。5〜59）おきに `/bin/bash <置いた起動口> [--account <名前>] <親> --tick [<ループの引数>] [-- <claude の引数>]` を打つ。
**打つのは版を含まない置いた起動口（形 4）**——プラグインを更新しても張り直さない。置いた起動口が無ければ張らずに 3（`launch-with-long-token.sh --install-launcher` で置く）。

`--tick`:
- 台帳が 5（済んだ）・3（人待ち）なら保険を外す（plist を消してから、自分のジョブを bootout する）。4 なら何もしない（4）。
- ループがロックを持っていれば何もしない。
- 前のループの終わりの記録が、記録なし・終わりなし（落ちた）・中断（130）・シグナル・**利用上限で待たずに止まった（10）**のどれかなら、トークンの `--status` を見てから切り離して起こす。
  ほかの終わり（前進なし 6・起動の上限 7・`claude` の失敗 8・費用 11・12 など）は**ループが自分で止まった**ので起こさない（理由を片づけて打ち直す）。

## `--status`

台帳の `status` の行・ループが動いているか（ロック・記録の pid）・前のループの終わり・ループの出力の場所・保険（plist が在るか・launchctl が読み込んでいるか・打つコマンドのアカウント）を出す。
**キーチェーンにも台帳にも触れず、何も書かない。** 終了コードは台帳の `status` のもの（台帳が無ければ 3）。

## `--switch`（本体の `--switch` が、同じ親の cruise が `ps` に見えないこととトークンを確かめた後に渡す）

台帳が無ければ 3（切り替えは再開だけ）。ほかは既定の起動の 1・2・4〜7 と同じ——**保険は新しいアカウントで張り直す**（外してから張る）。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 切り離して起こした・`--tick` が判断した（起こした・何もしない・外した）・`--status` で台帳が進められる・済んだ |
| 2 | 引数が違う |
| 3 | 台帳が無い（確かめに答えが無かった・`--switch`）・人待ち・置いた起動口が無い |
| 4 | 判定できなかった（台帳の場所・読めない台帳・ロック・記録・保険・macOS でない） |
| 6 | トークンが使えない（`--status` が 0 でない）——起こしていない |
| 7 | 同じ親のループが動いている——起こしていない・止めていない |
| ほか | `--interactive` は本体を exec するので `claude` の終了コード |

## 何を守り、何を守らないか

守る:

- **同じ親のループがロックを持っていれば、既定・`--interactive`・`--switch` とも起こさずに 7**——止めない。
- **台帳が無ければ、対話の確かめを起こし、終わった後も台帳が無ければループを起こさない（3）**——答えの無い cruise を無人で回さない。
- **台帳が在れば対話の確かめを起こさない。**
- **台帳の `status` が 0 のときだけループを起こす**——5 なら保険を外して 0、3 なら 3。
- **トークンの `--status` が 0 でなければ起こさない（6）。**
- **ループの引数を、切り離す前に `outer-loop.py` の引数の読み方に当てる**——読めなければ 2 で起こさない。`--claude`・`--absent` は渡せない。
- **ループを端末から切り離し（setsid）、起動口は返る。切り離した子がロックを持ち、ループの終わりを記録に書く。**
- **保険を張るのは置いた起動口（形 4）があるときだけ**——無ければ 3 でループも起こさない。`--no-timer` なら張らず、張ってあれば外す。
- **`--tick` は台帳が 5・3 なら保険を外し、ループが動いていれば何もせず、前のループが自分で止まっていない（記録なし・終わりなし・130・シグナル・10）ときだけ起こす。**
- **`--switch` は台帳が無ければ 3、在れば保険を新しいアカウントで張り直して起こす。**
- **`--status` は何も書かない・キーチェーンに触れない。**
- **台帳の隣に置くファイルの名前を `.json` で終えない。台帳の `timer` に書かない。**

守らない:

- **本物の `claude` と launchd で、端末を閉じても回り続けること・ジョブが `--tick` を打つこと**——テストは偽の `launchctl`・`claude`・外側のループで、起動口が何を呼び何を書くかだけを見る（#2013 の実機確認）。
- **スキルが `--launch` の印に従って周を始めずに止まること**——本物の `claude` を起こさないと分からない。止まらずに周を始めたら、対話のセッションの cruise がそのまま回る（その間ループは起こさない——起動口は対話の終わりを待つ）。
- **ループの引数の値の範囲**——`build_parser` で読めるかだけを見る（上限が 1 未満などはループが 2 で止まり、`--status` の前のループの終わりに出る）。
- **`ps` に見えるだけでロックを持たない cruise**（対話のセッションの cruise・手で起こした `outer-loop.py`）——既定の起動は見ない（`--switch` だけが本体の `switch-check.py` で見る）。
- **Linux・Windows の保険**——launchd だけ（長期トークンの起動口が macOS のキーチェーンだけを読む）。
- **launchd が眠っている間のジョブ・ログインしていないときのジョブ**——launchd の決まりのまま。
"""
import datetime
import fcntl
import hashlib
import importlib.util
import json
import os
import plistlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent.parent / "dev-loop" / "scripts" / "ledger.py"
LOOP = HERE / "outer-loop.py"
LAUNCHER_NAME = "dev-loop-cruise"
LAUNCHER_MARK = "# launch-with-long-token.sh --install-launcher が置いた起動口"
LAUNCHER_FORM = "# 起動口の形: 4"
LAUNCH_MARK = "--launch"  # cruise のスキルが「確かめて台帳を作ったら周を始めずに止まる」印
ACCOUNT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
PARENT_RE = re.compile(r"[1-9][0-9]*")
MODES = ("--status", "--tick", "--timer-remove", "--interactive")
TIMER_LABEL = "io.github.hdknr.dev-loop-cruise"
TIMER_PLATFORM_ENV = "DEV_LOOP_TIMER_PLATFORM"  # テストの口（darwin）。無ければ sys.platform
INTERVAL_DEFAULT = 30
INTERVAL_MIN, INTERVAL_MAX = 5, 59
RESTART_CODES = (130, 10)  # 中断・利用上限で待たずに止まった（outer-loop.py の終了コード）

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_USER = 3
EXIT_UNKNOWN = 4
EXIT_TOKEN = 6
EXIT_RUNNING = 7


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def say(message, err=False):
    print(message, file=sys.stderr if err else sys.stdout, flush=True)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(argv, cwd):
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def parse(argv):
    """(モード, 親, launcher, account, 自分のフラグ, 間隔, ループの引数, claude に足す引数)。"""
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    head = argv[:argv.index("--")] if "--" in argv else list(argv)
    launcher = account = None
    switch = False
    while head and head[0] in ("--launcher", "--account", "--switch"):
        key = head.pop(0)
        if key == "--switch":
            switch = True
            continue
        if not head:
            raise Stop(EXIT_USAGE, f"{key} の後ろに値を置く")
        value = head.pop(0)
        if key == "--launcher":
            launcher = value
        else:
            if not ACCOUNT_RE.fullmatch(value):
                raise Stop(EXIT_USAGE, f"--account の名前は英数字で始め、英数字と . _ - だけ（受け取った: {value!r}）")
            account = value
    if not launcher:
        raise Stop(EXIT_USAGE, "--launcher <launch-with-long-token.sh の絶対パス> を最初に置く（ふだんは起動口 dev-loop-cruise が渡す）")
    if not head or not PARENT_RE.fullmatch(head[0]):
        raise Stop(EXIT_USAGE, f"親 Issue の番号を置く（例: dev-loop-cruise 2018。受け取った: {head[0] if head else '（無し）'!r}）")
    parent = head.pop(0)
    modes = [a for a in head if a in MODES]
    if len(modes) > 1 or (switch and modes):
        raise Stop(EXIT_USAGE, f"モードは 1 つだけ（{' '.join(['--switch'] if switch else [])} {' '.join(modes)}）")
    mode = "--switch" if switch else (modes[0] if modes else "start")
    flags, interval, loop_args = set(), INTERVAL_DEFAULT, []
    i = 0
    rest = [a for a in head if a not in MODES]
    while i < len(rest):
        a = rest[i]
        if a in ("--absent", "--no-timer"):
            flags.add(a)
        elif a == "--interval":
            if i + 1 >= len(rest) or not rest[i + 1].isascii() or not rest[i + 1].isdigit() \
                    or not INTERVAL_MIN <= int(rest[i + 1]) <= INTERVAL_MAX:
                raise Stop(EXIT_USAGE, f"--interval の後ろに分を 1 つ置く（{INTERVAL_MIN}〜{INTERVAL_MAX}）")
            interval = int(rest[i + 1])
            i += 1
        else:
            loop_args.append(a)
        i += 1
    if mode == "--interactive" and (flags or loop_args or extra or interval != INTERVAL_DEFAULT):
        raise Stop(EXIT_USAGE, "--interactive の後ろには何も置かない（--absent とも一緒に使わない——今の対話の形は利用者が居る cruise）")
    if mode in ("--status", "--timer-remove") and (flags or loop_args or extra or account or interval != INTERVAL_DEFAULT):
        raise Stop(EXIT_USAGE, f"{mode} の後ろには何も置かない（--account も要らない）")
    return mode, parent, Path(launcher), account, flags, interval, loop_args, extra


def check_loop_args(parent, loop_args, extra):
    """ループの引数を outer-loop.py の読み方に当てる。読めなければ Stop(2)。"""
    for a in loop_args:
        if a == "--claude" or a.startswith("--claude=") or a == "--absent":
            raise Stop(EXIT_USAGE, f"{a} は渡せない——起動口が決める（--claude は長期トークンの本体、--absent は常に付ける）")
    spec = importlib.util.spec_from_file_location("cruise_outer_loop", LOOP)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:  # noqa: BLE001 — 読み込めなければ判定できない
        raise Stop(EXIT_UNKNOWN, f"外側のループ（{LOOP}）を読み込めない: {exc}") from exc
    try:
        mod.build_parser().parse_args([parent, "--absent", *loop_args])
    except SystemExit as exc:
        raise Stop(EXIT_USAGE, f"ループの引数が読めない（{shlex.join(loop_args)}）——outer-loop.py の引数を置く") from exc


def plans_dir(cwd):
    code, out, err = run([sys.executable, str(LEDGER), "path", "issue-1"], cwd)
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳の場所を決められない: {(err or out).strip()}")
    return Path(out.strip()).parent


def ledger_path(plans, parent):
    return plans / f"cruise-issue-{parent}.json"


def project_of(plans):
    return plans.parent.parent


def lock_path(plans, parent):
    return plans / f"cruise-issue-{parent}-run.lock"


def record_path(plans, parent):
    return plans / f"cruise-issue-{parent}-run.record"


def log_path(plans, parent):
    return plans / f"cruise-issue-{parent}-run.log"


def ledger_status(plans, parent):
    """(終了コード, 1 行)。台帳が無ければ (None, …)。"""
    if not ledger_path(plans, parent).exists():
        return None, "台帳が無い"
    code, out, err = run([sys.executable, str(LEDGER), "status", f"issue-{parent}"], project_of(plans))
    return code, (out or err).strip()


def take_lock(plans, parent):
    """flock（排他・待たない）で取り、記述子を返す。ほかが持っていれば None。"""
    path = lock_path(plans, parent)
    try:
        plans.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"ロックのファイルを開けない: {path}: {exc}") from exc
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except OSError as exc:
        os.close(fd)
        raise Stop(EXIT_UNKNOWN, f"ロックを取れない: {path}: {exc}") from exc
    return fd


def lock_held(plans, parent):
    """ループが動いているか（ロックを取れないか）。ロックのファイルが無ければ作らずに False。"""
    if not lock_path(plans, parent).exists():
        return False
    fd = take_lock(plans, parent)
    if fd is None:
        return True
    os.close(fd)
    return False


def read_record(plans, parent):
    try:
        data = json.loads(record_path(plans, parent).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_record(plans, parent, data):
    path = record_path(plans, parent)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"ループの終わりの記録を書けない: {path}: {exc}") from exc


def running_message(plans, parent):
    record = read_record(plans, parent) or {}
    return (f"同じ親（#{parent}）の外側のループが動いている（ロック {lock_path(plans, parent)}・起動口の pid {record.get('pid', '不明')}・"
            f"{record.get('started') or '始めた時刻なし'}）——起こさない・止めない。止めるならその pid に SIGTERM を送る（ループにも渡る）")


def tick_refusal(record):
    """--tick が起こさない理由（起こすなら空）。"""
    if record is None or record.get("exit") is None:
        return ""  # 記録が無い・終わりが無い（落ちた）
    code = record["exit"]
    if not isinstance(code, int) or isinstance(code, bool):
        return f"前のループの終わりの記録が読めない（exit={code!r}）"
    if code < 0 or code in RESTART_CODES:
        return ""
    return (f"前のループが {code} で止まった（{record.get('ended') or '時刻なし'}）——ループが自分で止まったので起こし直さない。"
            f"理由を片づけたら打ち直す（{LAUNCHER_NAME} <親>）")


# ---- 保険（launchd） ----

def timer_label(plans, parent):
    key = hashlib.sha256(str(project_of(plans)).encode("utf-8")).hexdigest()[:12]
    return f"{TIMER_LABEL}.{key}.issue-{parent}"


def platform_name():
    return os.environ.get(TIMER_PLATFORM_ENV) or sys.platform


def on_darwin():
    return platform_name().startswith("darwin")


def check_platform():
    name = platform_name()
    if not on_darwin():
        raise Stop(EXIT_UNKNOWN, f"保険を張れる OS ではない（{name}）——macOS（launchd）だけ。張らずに回すなら --no-timer")


def plist_path(label):
    return Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"


def domain():
    return f"gui/{os.getuid()}"


def launchd_loaded(cwd, label):
    try:
        code, _out, _err = run(["launchctl", "print", f"{domain()}/{label}"], cwd)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"launchctl を起こせない: {exc}") from exc
    return code == 0


def remove_timer(plans, parent, reason, own_job=False):
    """この親の保険を外す（無ければ何もしない）。外したかを返す。
    `--tick` が自分のジョブを外すとき（own_job）は plist を消してから bootout する（bootout で止められても外れている）。
    ほかは先に bootout し、失敗なら Stop(4)。"""
    label = timer_label(plans, parent)
    project = project_of(plans)
    plist = plist_path(label)
    existed = plist.exists()
    loaded = launchd_loaded(project, label)
    if loaded and not own_job:
        code, out, err = run(["launchctl", "bootout", f"{domain()}/{label}"], project)
        if code != 0:
            raise Stop(EXIT_UNKNOWN, f"launchctl bootout が {code}: {(err or out).strip()}——保険は外れていない")
    if existed:
        try:
            plist.unlink()
        except OSError as exc:
            raise Stop(EXIT_UNKNOWN, f"plist を消せない: {plist}: {exc}") from exc
    if existed or loaded:
        say(f"再開の保険を外した: launchd {label}（{reason}）")
    if loaded and own_job:
        run(["launchctl", "bootout", f"{domain()}/{label}"], project)
    return existed or loaded


def placed_launcher():
    """置いた起動口（形 4）のパス。無ければ None。"""
    for candidate in (shutil.which(LAUNCHER_NAME), Path.home() / ".local" / "bin" / LAUNCHER_NAME):
        if not candidate:
            continue
        path = Path(candidate)
        try:
            body = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        except OSError:
            body = ""
        if LAUNCHER_MARK in body and LAUNCHER_FORM in body:
            return path.resolve()
    return None


def install_timer(plans, parent, account, interval, loop_args, extra):
    check_platform()
    launcher = placed_launcher()
    if launcher is None:
        raise Stop(EXIT_USER, f"置いた起動口 {LAUNCHER_NAME}（形 4）が無い——保険のジョブは版を含まない起動口を打つ。"
                              "先に `bash <dev-loop の launch-with-long-token.sh> --install-launcher` で置き直す（張らずに回すなら --no-timer）")
    project = project_of(plans)
    command = ["/bin/bash", str(launcher), *(["--account", account] if account else []), parent, "--tick",
               *loop_args, *(["--", *extra] if extra else [])]
    label = timer_label(plans, parent)
    log = plans / f"cruise-issue-{parent}-timer.log"
    remove_timer(plans, parent, "張り直す")
    plist = plist_path(label)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        env["CLAUDE_CONFIG_DIR"] = os.environ["CLAUDE_CONFIG_DIR"]
    body = {"Label": label, "ProgramArguments": command, "WorkingDirectory": str(project),
            "StartInterval": interval * 60, "RunAtLoad": False, "AbandonProcessGroup": True,
            "StandardOutPath": str(log), "StandardErrorPath": str(log), "EnvironmentVariables": env}
    try:
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_bytes(plistlib.dumps(body))
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"plist を置けない: {plist}: {exc}") from exc
    try:
        code, out, err = run(["launchctl", "bootstrap", domain(), str(plist)], project)
    except OSError as exc:
        plist.unlink(missing_ok=True)
        raise Stop(EXIT_UNKNOWN, f"launchctl を起こせない: {exc}") from exc
    if code != 0:
        plist.unlink(missing_ok=True)
        raise Stop(EXIT_UNKNOWN, f"launchctl bootstrap が {code}: {(err or out).strip()}（plist は消した）")
    say(f"再開の保険を張った: launchd {label}・{interval} 分おき（{plist}）")
    say(f"  打つもの: {shlex.join(command)}（出力: {log}）")
    say(f"  外し方: {LAUNCHER_NAME} {parent} --timer-remove・状態: {LAUNCHER_NAME} {parent} --status")


def timer_account(plist):
    """張ってある保険の --account（無ければ既定）。読めなければ None。"""
    try:
        args = list(plistlib.loads(plist.read_bytes())["ProgramArguments"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, plistlib.InvalidFileException):
        return None
    return args[args.index("--account") + 1] if "--account" in args[:4] else "既定"


# ---- ループ ----

def loop_command(launcher, parent, account, loop_args, extra):
    claude = shlex.join(["bash", str(launcher), *(["--account", account] if account else [])])
    return [sys.executable, str(LOOP), parent, "--absent", "--claude", claude, *loop_args, *(["--", *extra] if extra else [])]


def run_loop(command, plans, parent, lock):
    """ループを子として走らせ、終わるまでロックを持ち、終わりを記録して、その終了コードを返す。"""
    project = project_of(plans)
    started = now()
    write_record(plans, parent, {"pid": os.getpid(), "started": started, "exit": None, "ended": ""})
    try:
        child = subprocess.Popen(command, cwd=project, pass_fds=(lock,), preexec_fn=os.setpgrp)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        write_record(plans, parent, {"pid": os.getpid(), "started": started, "exit": EXIT_UNKNOWN, "ended": now()})
        raise Stop(EXIT_UNKNOWN, f"外側のループを起こせない: {exc}") from exc

    def forward(signum, _frame):
        try:
            child.send_signal(signum)
        except OSError:
            pass

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signal.getsignal(sig) is not signal.SIG_IGN:
            signal.signal(sig, forward)
    code = child.wait()
    write_record(plans, parent, {"pid": os.getpid(), "started": started, "exit": code, "ended": now()})
    say(f"外側のループが終わった（{code}）")
    return code if code >= 0 else 128 - code


def detach(command, plans, parent, lock):
    """端末から切り離して（fork して新しいセッションで）ループを起こし、自分はすぐ返る。"""
    # 返る前に終わりの無い記録を置く（切り離した子が書く前に返っても、--tick・--status が前の終わりを読まない）
    write_record(plans, parent, {"pid": os.getpid(), "started": now(), "exit": None, "ended": ""})
    log = log_path(plans, parent)
    sys.stdout.flush()
    sys.stderr.flush()
    pid = os.fork()
    if pid:
        os.close(lock)
        say(f"外側のループを端末から切り離して起こした（起動口の pid {pid}）——この端末を閉じても回る")
        say(f"  出力: {log}・状態: {LAUNCHER_NAME} {parent} --status")
        return EXIT_OK
    code = EXIT_UNKNOWN
    try:
        os.setsid()
        devnull = os.open(os.devnull, os.O_RDONLY)
        os.dup2(devnull, 0)
        out = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        os.dup2(out, 1)
        os.dup2(out, 2)
        say(f"--- {now()} 外側のループを起こす: {shlex.join(command)}")
        code = run_loop(command, plans, parent, lock)
    except Stop as exc:
        say(f"{LAUNCHER_NAME}: {exc}", err=True)
        code = exc.code
    except BaseException as exc:  # 子のプロセスから main() に戻らない
        say(f"{LAUNCHER_NAME}: 切り離した起動口で予期しない例外: {exc!r}", err=True)
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(code)


def token_ok(launcher, account, cwd):
    code, out, err = run(["bash", str(launcher), *(["--account", account] if account else []), "--status"], cwd)
    if code != 0:
        say((out + err).strip(), err=True)
        say(f"トークンが使えない（本体の --status が {code}）——ループを起こさない。入れるなら Claude Code の外の端末で "
            f"{LAUNCHER_NAME} {'--account ' + account + ' ' if account else ''}--store-token", err=True)
    return code == 0


# ---- モード ----

def start(mode, parent, launcher, account, flags, interval, loop_args, extra, cwd):
    check_loop_args(parent, loop_args, extra)
    plans = plans_dir(cwd)
    project = project_of(plans)
    if lock_held(plans, parent):
        raise Stop(EXIT_RUNNING, running_message(plans, parent))
    if not ledger_path(plans, parent).exists():
        if mode == "--switch":
            raise Stop(EXIT_USER, f"台帳（{ledger_path(plans, parent)}）が無い——--switch は再開だけ。新しく始めるなら {LAUNCHER_NAME} {parent}")
        say(f"台帳が無い——対話の claude で起動時の問いを確かめる（答えて台帳ができたら /exit。この起動口が外側のループを切り離して起こす）")
        prompt = f"/dev-loop:cruise {parent} --absent {LAUNCH_MARK}"
        subprocess.run(["bash", str(launcher), *(["--account", account] if account else []), prompt], cwd=project, check=False)
        if not ledger_path(plans, parent).exists():
            raise Stop(EXIT_USER, "確かめた後も台帳が無い（答えが無かった・止めた）——外側のループを起こさない。打ち直せば確かめからやり直す")
    code, line = ledger_status(plans, parent)
    if code == 5:
        say(f"台帳: {line}——済んでいるので起こさない")
        if on_darwin():
            remove_timer(plans, parent, "台帳が済んだ")
        return EXIT_OK
    if code == 3:
        raise Stop(EXIT_USER, f"台帳: {line}——人を待つ周だけなので起こさない（判断・操作を片づけてから打ち直す）")
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳を読めない（ledger.py status が {code}）: {line}")
    say(f"台帳: {line}")
    if not token_ok(launcher, account, project):
        return EXIT_TOKEN
    if "--no-timer" in flags:
        if on_darwin():
            remove_timer(plans, parent, "--no-timer で起動した")
        say("再開の保険: 張らない（--no-timer）")
    else:
        install_timer(plans, parent, account, interval, loop_args, extra)
    lock = take_lock(plans, parent)
    if lock is None:
        raise Stop(EXIT_RUNNING, running_message(plans, parent))
    return detach(loop_command(launcher, parent, account, loop_args, extra), plans, parent, lock)


def tick(parent, launcher, account, loop_args, extra, cwd):
    check_loop_args(parent, loop_args, extra)
    plans = plans_dir(cwd)
    project = project_of(plans)
    say(f"--- {now()} --tick（#{parent}）")
    code, line = ledger_status(plans, parent)
    if code in (3, 5) or code is None:
        say(f"台帳: {line}——保険を外す")
        remove_timer(plans, parent, "台帳が済んだ・人待ち" if code is not None else "台帳が無い", own_job=True)
        return EXIT_OK
    if code != 0:
        say(f"台帳を読めない（{code}）: {line}——何もしない", err=True)
        return EXIT_UNKNOWN
    lock = take_lock(plans, parent)
    if lock is None:
        say("ループが動いている——何もしない")
        return EXIT_OK
    refusal = tick_refusal(read_record(plans, parent))
    if refusal:
        os.close(lock)
        say(refusal)
        return EXIT_OK
    if not token_ok(launcher, account, project):
        os.close(lock)
        return EXIT_TOKEN
    return detach(loop_command(launcher, parent, account, loop_args, extra), plans, parent, lock)


def status(parent, cwd):
    plans = plans_dir(cwd)
    code, line = ledger_status(plans, parent)
    say(f"台帳: {ledger_path(plans, parent)}——{line}")
    running = lock_held(plans, parent)
    record = read_record(plans, parent)
    say(f"ループ: {'動いている' if running else '動いていない'}（ロック {lock_path(plans, parent)}）")
    say(f"前のループの記録: {json.dumps(record, ensure_ascii=False) if record else '無い'}")
    say(f"ループの出力: {log_path(plans, parent)}")
    label = timer_label(plans, parent)
    plist = plist_path(label)
    if on_darwin():
        loaded = launchd_loaded(project_of(plans), label)
        account = timer_account(plist) if plist.exists() else None
        say(f"再開の保険: launchd {label}——plist {'在る' if plist.exists() else '無い'}・launchctl {'読み込み済み' if loaded else '読み込まれていない'}"
            + (f"・アカウント {account}" if account else ""))
    else:
        say(f"再開の保険: 張れない OS（{platform_name()}）")
    if code is None:
        return EXIT_USER
    return code if code in (0, 3, 4, 5) else EXIT_UNKNOWN


def timer_remove(parent, cwd):
    check_platform()
    plans = plans_dir(cwd)
    if not remove_timer(plans, parent, "利用者が --timer-remove"):
        say(f"再開の保険は張っていない（launchd {timer_label(plans, parent)}）")
    return EXIT_OK


def interactive(parent, launcher, account, cwd):
    plans = plans_dir(cwd)
    if lock_held(plans, parent):
        raise Stop(EXIT_RUNNING, running_message(plans, parent))
    argv = ["bash", str(launcher), *(["--account", account] if account else []), f"/dev-loop:cruise {parent}"]
    sys.stdout.flush()
    os.execvp("bash", argv)


def main(argv=None, cwd=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cwd = cwd or os.getcwd()
    try:
        mode, parent, launcher, account, flags, interval, loop_args, extra = parse(argv)
        if mode == "--status":
            return status(parent, cwd)
        if mode == "--timer-remove":
            return timer_remove(parent, cwd)
        if mode == "--interactive":
            return interactive(parent, launcher, account, cwd)
        if mode == "--tick":
            return tick(parent, launcher, account, loop_args, extra, cwd)
        return start(mode, parent, launcher, account, flags, interval, loop_args, extra, cwd)
    except Stop as exc:
        say(f"{LAUNCHER_NAME}: {exc}", err=True)
        return exc.code


if __name__ == "__main__":
    raise SystemExit(main())
