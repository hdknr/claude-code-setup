#!/usr/bin/env python3
r"""cruise を、起動のときに確かめた後、端末から切り離した外側のループ（`outer-loop.py`）で回す起動口の本体（#2013。#2004 の前半）。

    python3 <このスキルの base ディレクトリ>/scripts/cruise-start.py --launcher <本体> [--account <名前>] <親> [--absent] [--no-timer] [--interval <分>] \
        [<outer-loop.py に渡す引数> …] [-- <claude に足す引数> …]          # 既定: 確かめて、切り離したループで回す
    python3 <…>/cruise-start.py --launcher <本体> [--account <名前>] <親> --interactive    # 今の形——対話の claude "/dev-loop:cruise <親>"
    python3 <…>/cruise-start.py --launcher <本体> <親> --status|--timer-remove|--stop     # 状態を見る・保険を外す・ループを止めて保険も外す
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

1. ループの引数を `outer-loop.py` の `build_parser` に当てる（`--claude`（省略形も）・`--absent` は起動口が決めるので渡せない）。読めなければ 2。
2. ロック（台帳の隣の `cruise-issue-<親>-run.lock`）を取る（ほかの起動口が確かめるために一瞬取るのと重なっても、1 秒まで取り直す）。
   同じ親のループ（か、ほかの端末の起動口の確かめ・`--interactive` の対話）が持っていれば、記録の pid を名指して 7——起こさない・止めない。
   打ち直す前の `--stop` の印はここで外す。打ち直した後（確かめの最中など）に打たれた印が残っていれば、6 の前に保険を張らずに 0 で止まる。
   **取ったロックは切り離した子に渡すまで持つ**——確かめの対話・保険の張り直しを 2 本目と重ねない（記述子は対話の `claude` に継がない）。
3. **台帳が無ければ**、対話の `bash <本体> [--account <名前>] "/dev-loop:cruise <親> --absent --launch"` を端末で起こして待つ（印 `--launch` は、cruise のスキルが
   起動時の問いを確かめて台帳を作ったら、周を始めずに止まる印——スキルの §3）。**終わった後に台帳が無ければ 3**（答えが無かった——起こさない）。
   台帳が在れば対話を起こさない（`--absent` の再開は訊かない）。
4. 台帳の `ledger.py status` を見る——5（済んだ）なら保険を外して 0、3（人待ち）なら 3、4 なら 4。0 のときだけ続ける。
5. トークンが使えるか（`bash <本体> [--account <名前>] --status`）——0 でなければ 6。
6. 保険を張る（下の「保険」。`--no-timer` なら張らず、張ってあれば外す）。張れなければ 4（置いた起動口が無ければ 3）——ループは起こさない。
   **確かめで「上限の後の起こし直し」を外した台帳**（台帳の隣の `cruise-issue-<親>-launch.choice` が `起こし直し=外す`。書くのは cruise の `parent-issue.py apply --unattended --drop 起こし直し`。#2014）**なら、
   `--no-timer` と同じく張らず、ループの引数の後ろに `--max-limit-wait 0` を足す**（上限に当たったら待たずに 10 で止まる）。ファイルが無い・`起こし直し=既定` なら今までどおり。
   読めない・ほかの値なら 4——起こさない。`--switch` も同じファイルを見る。足した `--max-limit-wait 0` は記録の引数に残さない（`--switch` が引き継がず、そのときのファイルで決め直す）。
7. 持っているロックごと、外側のループ `outer-loop.py <親> --absent --claude "bash <本体> [--account <名前>]" [<ループの引数>] [-- <claude の引数>]` を、
   **fork と setsid で端末から切り離して**起こし、起動口はすぐ 0 で返る。切り離した子がロックを持ち続け、記録（`cruise-issue-<親>-run.record`）に自分の pid・ループの引数と、ループの終わりを書く。
   子は、シグナルの受け口を置き、記録を書いてから `--stop` の印（`cruise-issue-<親>-run.stop`）を見て、印があれば起こさない。
   ループの出力は `cruise-issue-<親>-run.log` に足していく（`outer-loop.py` の起動ごとの出力は今までどおり `cruise-issue-<親>-loop/`）。

**台帳の隣に置くファイルを `.json` で終えない**——`merge-pr.py` は `.claude/plans/cruise-*.json` を全部台帳として読む。
**台帳の `timer` に書かない**——`timer` はセッションの中のタイマー（`CronCreate`）への利用者の答えで、`張った` と書くと `claude -p` の親が張り直しの規定で `CronCreate` しうる。

## 保険（OS のジョブ。macOS の launchd だけ）

ジョブの名前は `io.github.hdknr.dev-loop-cruise.<リポジトリの指紋 12 桁>.issue-<親>`、plist は `~/Library/LaunchAgents/<名前>.plist`、
`--interval` 分（既定 30。5〜59）おきに `/bin/bash <置いた起動口> [--account <名前>] <親> --tick [<ループの引数>] [-- <claude の引数>]` を打つ。
**打つのは版を含まない置いた起動口（形 4）**——プラグインを更新しても張り直さない。置いた起動口が無ければ張らずに 3（`launch-with-long-token.sh --install-launcher` で置く）。

`--tick`:
- 台帳が 5（済んだ）・3（人待ち）なら保険を外す（plist を消してから、自分のジョブを bootout する）。4 なら何もしない（4）。
- 張ってあるループの引数が今の `outer-loop.py` で読めなければ（プラグインの更新）、保険を外して 2。
- `--stop` の印があれば起こさず、自分の保険を外す——利用者が止めたループを保険が起こし直さない。
- ループがロックを持っていれば何もしない。
- 前のループの終わりの記録が、記録なし・終わりなし（落ちた）・中断（130）・シグナル・**利用上限で待たずに止まった（10）**のどれかなら、トークンの `--status` を見てから切り離して起こす。
  ほかの終わり（前進なし 6・起動の上限 7・`claude` の失敗 8・費用 11・12 など）は**ループが自分で止まった**ので起こさない（理由を片づけて打ち直す）。

## `--status`

台帳の `status` の行・ループが動いているか（ロック・記録の pid）・前のループの終わり・ループの出力の場所・保険（plist が在るか・launchctl が読み込んでいるか・打つコマンドのアカウント）・
確かめで選んだ上限の後の起こし直し（`launch.choice`。無ければ「既定」）を出す。
**キーチェーンにも台帳にも触れず、何も書かない。** 終了コードは台帳の `status` のもの（台帳が無ければ 3）。

## `--stop`

保険を外し、印（`cruise-issue-<親>-run.stop`。時刻）を書いてから、ループが動いていれば記録の pid に SIGTERM を送る。送るのは、記録の終わりが無く、
`ps` でその pid がこの親の `cruise-start.py` と見えるときだけ（使い回された pid に送らない）。起動口はループに渡し、**ループは走っている `claude` に SIGTERM を送り、
10 秒（`outer-loop.py` の `GRACE`）で終わらなければ SIGKILL する——周の途中で切れる**（続きは cruise の再開の規定で扱う）。印は打ち直す（既定の起動・`--switch`）まで残り、`--tick` は起こさない。
ロックを持つのが今の起動口と決められなければ（起こす途中・`--interactive` の対話・起動口が消えて残ったループ）、シグナルを送らずに 4——起こす途中なら印を見て起こさない。

## `--interactive`

ロックを取る（持たれていれば 7）。張ってある保険を外し、本体に `/dev-loop:cruise <親>` を渡して子として起こし、終わるまで待つ——
対話の `claude` が終わるまでこのプロセスがロックを持つので、その間に既定の起動・`--tick` が 2 本目を起こさない。記述子は子に継がない（claude の子孫が残ってもロックは残らない）。

## `--switch`（本体の `--switch` が、同じ親の cruise が `ps` に見えないこととトークンを確かめた後に渡す。`--switch --interactive` は本体が `--interactive` で渡す）

台帳が無ければ 3（切り替えは再開だけ）。ほかは既定の起動の 1・2・4〜7 と同じ——**保険は新しいアカウントで張り直す**（外してから張る）。
**ループの引数・claude の引数・`--interval` を 1 つも置かなければ、記録に残した前のループのもの（`args`）を引き継ぐ**——最初に付けた `--max-total-usd` などの上限が切り替えで落ちない
（`--no-timer` で起こしたループ・保険を外した後でも）。**前のループを `--no-timer` で起こしていれば（記録の `no_timer`）、それも引き継いで保険を張らない**（#2049）——
利用者が選んだ「保険を張らない」を切り替えで黙って覆さない。どれか 1 つでも置けば何も引き継がない（引数と同じ——張らないなら `--no-timer` も置く）。
記録に `no_timer` が無い（#2049 より前の起動口が書いた）なら張る側に読む。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 切り離して起こした・`--tick` が判断した（起こした・何もしない・外した）・`--status` で台帳が進められる・済んだ |
| 2 | 引数が違う（`--tick` は、張ってあるループの引数が読めなければ保険を外して 2） |
| 3 | 台帳が無い（確かめに答えが無かった・`--switch`）・人待ち・置いた起動口が無い |
| 4 | 判定できなかった（台帳の場所・読めない台帳・ロック・記録・保険・macOS でない・fork の失敗・`--stop` でロックを持つ起動口を決められない） |
| 130 | 確かめの対話の途中などで中断した（Ctrl-C）——起こしていない |
| 6 | トークンが使えない（`--status` が 0 でない）——起こしていない |
| 7 | 同じ親のループが動いている——起こしていない・止めていない |
| ほか | `--interactive` は対話の `claude` の終了コード |

## 何を守り、何を守らないか

守る:

- **同じ親のループがロックを持っていれば、既定・`--interactive`・`--switch` とも起こさずに 7**——止めない。既定と `--switch` は最初にロックを取り、確かめの対話と保険の張り直しの間も持つ。
  `--interactive` は対話の `claude` が終わるまで持つ（記述子は継がない）。ほかの起動口が確かめるために一瞬取るのと重なっても、1 秒まで取り直す。
- **台帳が無ければ、対話の確かめを起こし、終わった後も台帳が無ければループを起こさない（3）**——答えの無い cruise を無人で回さない。
- **台帳が在れば対話の確かめを起こさない。**
- **台帳の `status` が 0 のときだけループを起こす**——5 なら保険を外して 0、3 なら 3。
- **トークンの `--status` が 0 でなければ起こさない（6）。**
- **ループの引数を、切り離す前に `outer-loop.py` の引数の読み方に当てる**——読めなければ 2 で起こさない。`--claude`（argparse の省略形も）・`--absent` は渡せない。
- **ループを端末から切り離し（setsid）、起動口は返る。切り離した子がロックを持ち、ループの終わりを記録に書く。**
- **保険を張るのは置いた起動口（形 4）があるときだけ**——無ければ 3 でループも起こさない。`--no-timer` なら張らず、張ってあれば外す。
- **`--tick` は台帳が 5・3 なら保険を外し、ループが動いていれば何もせず、前のループが自分で止まっていない（記録なし・終わりなし・130・シグナル・10）ときだけ起こす——`--stop` の印があれば起こさない。** 張ってあるループの引数が読めなければ保険を外す。
- **`--stop` は保険を外し、印を書いてから、記録の pid がこの親の起動口と `ps` で見えるときだけ SIGTERM を送る。** 起こす途中の起動口は記録を書いた後に印を見て起こさない（印を書く・記録を読むの順と、記録を書く・印を見るの順で、どちらかが相手を見る）。
  印は打ち直すまで残る。`--interactive` は保険を外してから対話の cruise を起こす。
- **`--switch` は台帳が無ければ 3、在れば保険を新しいアカウントで張り直して起こす。ループの引数を置かなければ、記録に残した前のループの引数と間隔を引き継ぐ。**
  **前のループを `--no-timer` で起こしていれば、それも引き継いで保険を張らない（張ってあれば外す）**（#2049）。記録に残す `no_timer` は利用者が置いた（か引き継いだ）`--no-timer` だけ——起こし直しを外した台帳で張らなかったことは残さない。
- **`--status` は何も書かない・キーチェーンに触れない。**
- **確かめで起こし直しを外した台帳では保険を張らず、ループに `--max-limit-wait 0` を渡す**（#2014）——外した答えを、保険と上限の待ちで黙って覆さない。読めない選んだことでは起こさない（4）。
  足した待ちは記録の引数に残さない——作り直した台帳で `既定` に戻った後の `--switch` に、前の `外す` を引き継がせない。
- **`--tick` は、起こし直しを外した台帳では自分の保険を外して起こさない**（#2014）——保険を張った後に台帳を作り直して外したとき、起動口の前に残った保険が待つループを起こさない。
- **台帳の隣に置くファイルの名前を `.json` で終えない。台帳の `timer` に書かない。**

守らない:

- **本物の `claude` と launchd で、端末を閉じても回り続けること・ジョブが `--tick` を打つこと**——テストは偽の `launchctl`・`claude`・外側のループで、起動口が何を呼び何を書くかだけを見る（#2013 の実機確認）。
- **スキルが `--launch` の印に従って周を始めずに止まること**——本物の `claude` を起こさないと分からない。止まらずに周を始めたら、対話のセッションの cruise がそのまま回る（その間ループは起こさない——起動口は対話の終わりを待つ）。
- **ループの引数の値の範囲**——`build_parser` で読めるかだけを見る（上限が 1 未満などはループが 2 で止まり、`--status` の前のループの終わりに出る）。
- **`--stop` が送った後の周**——ループは走っている `claude` を 10 秒の猶予で止める。周の途中（マージの途中を含む）で切れうる。続きは cruise の再開の規定で扱う。
- **起動口が消えてロックを持ったまま残ったループ**（起動口だけを SIGKILL した）——`--stop` はシグナルを送らずに 4（印は置くので、ループが終われば `--tick` は起こさない）。止めるのは利用者。
- **`--interactive` の起動口だけに送った SIGTERM**——起動口は終わってロックを放すが、対話の `claude` は残る（端末を閉じる SIGHUP は前景のグループ全体に届く）。その間の既定の起動は 2 本目を起こしうる。
- **`--stop` の印と打ち直しの時刻の比べ方の窓**——打ち直しがロックを取る直前（時計の粒度の内）・印を確かめてから外すまでの間に打たれた印は、打ち直しが外しうる。
- **利用者が `--stop` を使わずに止めたループ**（pid に直に SIGTERM・`kill`・ログアウト）——中断（130）・シグナルとして `--tick` が起こし直す（落ちたのと見分けられない）。止めるなら `--stop`。
- **リポジトリを動かした・消した後の保険**——`--tick` は台帳の場所を決められずに 4 で終わり続け、保険を外せない（`launchctl bootout gui/<uid>/<名前>` と plist の削除は利用者）。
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
import time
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
MODES = ("--status", "--tick", "--timer-remove", "--interactive", "--stop")
TIMER_LABEL = "io.github.hdknr.dev-loop-cruise"
TIMER_PLATFORM_ENV = "DEV_LOOP_TIMER_PLATFORM"  # テストの口（darwin）。無ければ sys.platform
INTERVAL_DEFAULT = 30
GRACE = 10  # outer-loop.py の GRACE（中断のとき claude を待つ秒数）——案内に出すだけ
LOCK_WAIT = 1.0  # 秒。ほかの起動口がロックを確かめる一瞬と重なったときに取り直す
INTERVAL_MIN, INTERVAL_MAX = 5, 59
RESTART_CHOICE = "起こし直し"  # parent-issue.py の RESTART（台帳の隣の launch.choice の鍵。#2014）
NO_WAIT = ["--max-limit-wait", "0"]  # 起こし直しを外したとき、ループに上限で待たせない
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
    flags, interval, loop_args = set(), None, []  # 間隔は置いたときだけ値（--switch が置いたかを見る）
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
    if mode == "--interactive" and (flags or loop_args or extra or interval is not None):
        raise Stop(EXIT_USAGE, "--interactive の後ろには何も置かない（--absent とも一緒に使わない——今の対話の形は利用者が居る cruise）")
    if mode in ("--status", "--timer-remove", "--stop") and (flags or loop_args or extra or account or interval is not None):
        raise Stop(EXIT_USAGE, f"{mode} の後ろには何も置かない（--account も要らない）")
    return mode, parent, Path(launcher), account, flags, interval, loop_args, extra


def check_loop_args(parent, loop_args, extra):
    """ループの引数を outer-loop.py の読み方に当てる。読めなければ Stop(2)。"""
    spec = importlib.util.spec_from_file_location("cruise_outer_loop", LOOP)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:  # noqa: BLE001 — 読み込めなければ判定できない
        raise Stop(EXIT_UNKNOWN, f"外側のループ（{LOOP}）を読み込めない: {exc}") from exc
    parser = mod.build_parser()
    unset = object()
    parser.set_defaults(claude=unset)  # 置いたかを見る（既定と同じ値を置いても上書きになる）
    try:
        args = parser.parse_args([parent, "--absent", *loop_args])
    except SystemExit as exc:
        raise Stop(EXIT_USAGE, f"ループの引数が読めない（{shlex.join(loop_args)}）——outer-loop.py の引数を置く") from exc
    if args.claude is not unset:  # --claude も、argparse が --claude と読む省略形（--cla など）も
        raise Stop(EXIT_USAGE, f"--claude（省略形も）は渡せない——起動口が決める（長期トークンの本体。受け取った: {shlex.join(loop_args)}）")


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


def stop_path(plans, parent):
    return plans / f"cruise-issue-{parent}-run.stop"


def stop_mark(plans, parent):
    """--stop の印（時刻）。無ければ空。"""
    try:
        return stop_path(plans, parent).read_text(encoding="utf-8").strip() or "時刻なし"
    except FileNotFoundError:
        return ""
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"--stop の印を読めない: {stop_path(plans, parent)}: {exc}") from exc


def choice_path(plans, parent):
    return plans / f"cruise-issue-{parent}-launch.choice"


def restart_off(plans, parent):
    """確かめで上限の後の起こし直しを外したか（#2014）。ファイルが無ければ False。読めない・ほかの値なら Stop(4)。"""
    path = choice_path(plans, parent)
    try:
        text = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return False
    except (OSError, UnicodeDecodeError) as exc:
        raise Stop(EXIT_UNKNOWN, f"確かめで選んだことを読めない: {path}: {exc}") from exc
    if text not in (f"{RESTART_CHOICE}=既定", f"{RESTART_CHOICE}=外す"):
        raise Stop(EXIT_UNKNOWN, f"確かめで選んだことの形が違う（{text!r}）: {path}——起こさない")
    return text.endswith("=外す")


def log_path(plans, parent):
    return plans / f"cruise-issue-{parent}-run.log"


def ledger_status(plans, parent):
    """(終了コード, 1 行)。台帳が無ければ (None, …)。"""
    if not ledger_path(plans, parent).exists():
        return None, "台帳が無い"
    code, out, err = run([sys.executable, str(LEDGER), "status", f"issue-{parent}"], project_of(plans))
    return code, (out or err).strip()


def take_lock(plans, parent, wait=LOCK_WAIT):
    """flock（排他）で取り、記述子を返す。ほかが持っていれば wait 秒まで取り直し、取れなければ None。
    取り直すのは、ほかの起動口が lock_held で一瞬取って離すのと重なっても、動いていると読み違えないため。"""
    end = time.monotonic() + wait
    while True:
        fd = try_lock(plans, parent)
        if fd is not None or time.monotonic() >= end:
            return fd
        time.sleep(0.05)


def try_lock(plans, parent):
    """flock（排他・待たない）で 1 回だけ取る。ほかが持っていれば None。"""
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
    fd = try_lock(plans, parent)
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
            f"{record.get('started') or '始めた時刻なし'}。ほかの端末の起動口が起動時の確かめの最中のこともある）——起こさない・止めない。"
            f"止めるなら {LAUNCHER_NAME} {parent} --stop（再開の保険も外す）")


def tick_refusal(record, stopped=""):
    """--tick が起こさない理由（起こすなら空）。stopped は --stop の印。"""
    if stopped:
        return (f"利用者が --stop で止めた（{stopped}）——起こし直さない。続けるなら打ち直す（{LAUNCHER_NAME} <親>）")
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


def run_loop(command, plans, parent, lock, args):
    """ループを子として走らせ、終わるまでロックを持ち、終わりを記録して、その終了コードを返す。
    順: シグナルの受け口を置く → 記録（自分の pid）を書く → --stop の印を見る → 起こす。--stop は印を書いてから記録を読むので、
    どちらかが相手を見る（印を見て起こさないか、--stop がこの pid に SIGTERM を送る）。"""
    project = project_of(plans)
    started = now()
    state = {"child": None, "signal": None}

    def forward(signum, _frame):
        state["signal"] = signum
        if state["child"] is not None:
            try:
                state["child"].send_signal(signum)
            except OSError:
                pass

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signal.getsignal(sig) is not signal.SIG_IGN:
            signal.signal(sig, forward)
    base = {"pid": os.getpid(), "started": started, "args": args}
    write_record(plans, parent, {**base, "exit": None, "ended": ""})
    stopped = stop_mark(plans, parent)
    if stopped or state["signal"] is not None:
        code = 130 if stopped else -state["signal"]
        write_record(plans, parent, {**base, "exit": code, "ended": now(), **({"stop": stopped} if stopped else {})})
        say(f"外側のループを起こさない（{'--stop の印 ' + stopped if stopped else 'シグナルを受けた'}）")
        return 130 if stopped else 128 + state["signal"]
    try:
        state["child"] = subprocess.Popen(command, cwd=project, pass_fds=(lock,), preexec_fn=os.setpgrp)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        write_record(plans, parent, {**base, "exit": EXIT_UNKNOWN, "ended": now()})
        raise Stop(EXIT_UNKNOWN, f"外側のループを起こせない: {exc}") from exc
    if state["signal"] is not None:  # 起こす途中で受けた——起こしたループに渡す
        forward(state["signal"], None)
    code = state["child"].wait()
    final = {**base, "exit": code, "ended": now()}
    stopped = stop_mark(plans, parent)
    if stopped:
        final["stop"] = stopped
    write_record(plans, parent, final)
    say(f"外側のループが終わった（{code}）")
    return code if code >= 0 else 128 - code


def detach(command, plans, parent, lock, args):
    """端末から切り離して（fork して新しいセッションで）ループを起こし、自分はすぐ返る。
    記録は切り離した子だけが書く（親が書くと、すぐ終わった子の終わりの記録を上書きしうる）。--tick は先にロックを見るので、子が書く前の古い記録は読まない。"""
    log = log_path(plans, parent)
    sys.stdout.flush()
    sys.stderr.flush()
    try:
        pid = os.fork()
    except OSError as exc:
        os.close(lock)
        raise Stop(EXIT_UNKNOWN, f"切り離せない（fork が失敗した）: {exc}——ループを起こしていない") from exc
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
        code = run_loop(command, plans, parent, lock, args)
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
    plans = plans_dir(cwd)
    if mode == "--switch" and not loop_args and not extra and interval is None:
        prev = record_args(read_record(plans, parent))
        if prev:
            loop_args, extra, interval, no_timer = prev
            if no_timer:  # 利用者が選んだ「保険を張らない」を切り替えで覆さない（#2049）
                flags = {*flags, "--no-timer"}
            say(f"前のループの引数を引き継ぐ: {shlex.join([*loop_args, *(['--', *extra] if extra else [])]) or '（無し）'}"
                + ("・保険は張らない（--no-timer で起こしたループ）" if "--no-timer" in flags else f"・保険は {interval or INTERVAL_DEFAULT} 分おき"))
    check_loop_args(parent, loop_args, extra)
    # ロックは最初に取り、切り離した子に渡すまで持つ——確かめの対話・保険の張り直しを 2 本目と重ねない（記述子は子のプロセスに継がない）
    began = time.time_ns()  # これより前の --stop の印だけを外す（取った後に打たれた --stop は効かせる）
    lock = take_lock(plans, parent)
    if lock is None:
        raise Stop(EXIT_RUNNING, running_message(plans, parent))
    try:
        return start_locked(mode, parent, launcher, account, flags, interval, loop_args, extra, plans, lock, began)
    except BaseException:
        try:
            os.close(lock)
        except OSError:
            pass
        raise


def record_args(record):
    """記録に残したループの引数 (ループの引数, claude の引数, 間隔か None, --no-timer で起こしたか)。読めなければ None。
    --no-timer の印（`no_timer`）が無い・真偽でない記録（#2049 より前の起動口が書いたもの）は、張る側（False）に読む。"""
    args = (record or {}).get("args")
    if not isinstance(args, dict):
        return None
    loop, extra, interval = args.get("loop"), args.get("extra"), args.get("interval")
    if not all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in (loop, extra)):
        return None
    if not (interval is None or (isinstance(interval, int) and not isinstance(interval, bool) and INTERVAL_MIN <= interval <= INTERVAL_MAX)):
        interval = None
    return loop, extra, interval, args.get("no_timer") is True


def start_locked(mode, parent, launcher, account, flags, interval, loop_args, extra, plans, lock, began):
    project = project_of(plans)
    try:  # 打ち直した——打ち直す前の --stop の印を外す（打ち直した後に打たれた印は残し、下で止まる）
        if stop_path(plans, parent).stat().st_mtime_ns < began:
            stop_path(plans, parent).unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"--stop の印を外せない: {stop_path(plans, parent)}: {exc}") from exc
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
        os.close(lock)
        return EXIT_OK
    if code == 3:
        raise Stop(EXIT_USER, f"台帳: {line}——人を待つ周だけなので起こさない（判断・操作を片づけてから打ち直す）")
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳を読めない（ledger.py status が {code}）: {line}")
    say(f"台帳: {line}")
    if not token_ok(launcher, account, project):
        os.close(lock)
        return EXIT_TOKEN
    stopped = stop_mark(plans, parent)
    if stopped:  # 確かめの最中などに、ほかの端末から --stop が打たれた
        os.close(lock)
        say(f"起動の途中で --stop が打たれた（{stopped}）——保険を張らず、ループを起こさない")
        return EXIT_OK
    no_restart = restart_off(plans, parent)
    run_args = loop_args  # 記録には利用者の引数だけを残す——足した待ちを --switch に引き継がせない（毎回ファイルから決め直す）
    if no_restart:
        say("上限の後の起こし直し: 起動の確かめで外した——保険を張らず、ループは上限で待たずに止まる（--max-limit-wait 0）")
        if loop_args[-2:] != NO_WAIT:
            run_args = [*loop_args, *NO_WAIT]
    if no_restart:
        if on_darwin():
            remove_timer(plans, parent, "起こし直しを外した")
        say("再開の保険: 張らない（起こし直しを外した）")
    elif "--no-timer" in flags:
        if on_darwin():
            remove_timer(plans, parent, "--no-timer で起動した")
        say("再開の保険: 張らない（--no-timer）")
    else:
        install_timer(plans, parent, account, interval or INTERVAL_DEFAULT, loop_args, extra)
    # --no-timer は利用者が置いた（か --switch が引き継いだ）ものだけを残す——起こし直しを外した台帳で張らないのは、そのときのファイルで決め直す
    args = {"loop": loop_args, "extra": extra, "interval": interval, "no_timer": "--no-timer" in flags}
    return detach(loop_command(launcher, parent, account, run_args, extra), plans, parent, lock, args)


def tick(parent, launcher, account, loop_args, extra, cwd):
    plans = plans_dir(cwd)
    project = project_of(plans)
    try:
        check_loop_args(parent, loop_args, extra)
    except Stop as exc:
        if exc.code == EXIT_USAGE:  # プラグインの更新で読めなくなった——打ち続けても 2 なので外す
            remove_timer(plans, parent, "保険のループの引数が今の outer-loop.py で読めない", own_job=True)
        raise
    say(f"--- {now()} --tick（#{parent}）")
    code, line = ledger_status(plans, parent)
    if code in (3, 5) or code is None:
        say(f"台帳: {line}——保険を外す")
        remove_timer(plans, parent, "台帳が済んだ・人待ち" if code is not None else "台帳が無い", own_job=True)
        return EXIT_OK
    if code != 0:
        say(f"台帳を読めない（{code}）: {line}——何もしない", err=True)
        return EXIT_UNKNOWN
    if restart_off(plans, parent):  # 張った後に台帳を作り直して起こし直しを外した——残った保険は起こさない
        say("確かめで起こし直しを外した台帳——保険を外し、起こさない")
        remove_timer(plans, parent, "起こし直しを外した", own_job=True)
        return EXIT_OK
    lock = take_lock(plans, parent)
    if lock is None:
        say("ループが動いている——何もしない")
        return EXIT_OK
    record = read_record(plans, parent)
    stopped = stop_mark(plans, parent)
    refusal = tick_refusal(record, stopped)
    if refusal:
        os.close(lock)
        say(refusal)
        if stopped:  # 印の後に張られた保険（--stop と起動が重なった）を残さない
            remove_timer(plans, parent, "--stop の印がある", own_job=True)
        return EXIT_OK
    if not token_ok(launcher, account, project):
        os.close(lock)
        return EXIT_TOKEN
    prev = record_args(record)
    args = {"loop": loop_args, "extra": extra, "interval": prev[2] if prev else None, "no_timer": False}  # 保険が打った——張ってある
    return detach(loop_command(launcher, parent, account, loop_args, extra), plans, parent, lock, args)


def status(parent, cwd):
    plans = plans_dir(cwd)
    code, line = ledger_status(plans, parent)
    say(f"台帳: {ledger_path(plans, parent)}——{line}")
    running = lock_held(plans, parent)
    record = read_record(plans, parent)
    say(f"ループ: {'動いている' if running else '動いていない'}（ロック {lock_path(plans, parent)}）")
    say(f"前のループの記録: {json.dumps(record, ensure_ascii=False) if record else '無い'}")
    stopped = stop_mark(plans, parent)
    if stopped:
        say(f"--stop の印: {stopped}（--tick は起こさない。打ち直すと外れる）")
    say(f"ループの出力: {log_path(plans, parent)}")
    try:
        say("上限の後の起こし直し: " + ("外した（確かめで選んだ）" if restart_off(plans, parent) else "既定"))
    except Stop as exc:
        say(f"上限の後の起こし直し: {exc}")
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


def is_launcher(pid, parent, cwd):
    """pid がこの親の起動口（cruise-start.py）か——記録の pid が使い回された別のプロセスなら送らない。"""
    code, out, _err = run(["ps", "-o", "command=", "-p", str(pid)], cwd)
    words = out.split()
    return code == 0 and any(w.endswith("/cruise-start.py") for w in words) and parent in words


def stop(parent, cwd):
    plans = plans_dir(cwd)
    if on_darwin():
        remove_timer(plans, parent, "利用者が --stop")
    try:  # 印を先に書く——起こす途中の起動口は、記録を書いた後にこれを見て起こさない
        plans.mkdir(parents=True, exist_ok=True)
        stop_path(plans, parent).write_text(now() + "\n", encoding="utf-8")
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"--stop の印を書けない: {stop_path(plans, parent)}: {exc}") from exc
    if not lock_held(plans, parent):
        say(f"外側のループは動いていない（ロック {lock_path(plans, parent)}）——印を置いた: --tick は起こさない")
        return EXIT_OK
    record = read_record(plans, parent) or {}
    pid = record.get("pid")
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 1 or record.get("exit") is not None \
            or not is_launcher(pid, parent, project_of(plans)):
        raise Stop(EXIT_UNKNOWN, f"ロックは持たれているが、記録（{json.dumps(record, ensure_ascii=False)}）の pid は今の起動口でない——シグナルを送っていない。"
                                 "印は置いたので、起こす途中の起動口ならループを起こさずに終わる。"
                                 "対話の cruise（--interactive）か、起動口が消えて残ったループなら、そのプロセスを利用者が止める")
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        raise Stop(EXIT_UNKNOWN, f"起動口の pid {pid} は無いが、ロックは持たれている——残ったループのプロセスを利用者が止める") from None
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"pid {pid} に SIGTERM を送れない: {exc}") from exc
    say(f"起動口の pid {pid} に SIGTERM を送った——ループが走っている claude に SIGTERM を送り、{GRACE} 秒で終わらなければ SIGKILL で止める"
        "（周の途中で切れる——続きは cruise の再開の規定で扱う）。--tick は起こし直さない")
    return EXIT_OK


def interactive(parent, launcher, account, cwd):
    plans = plans_dir(cwd)
    lock = take_lock(plans, parent)
    if lock is None:
        raise Stop(EXIT_RUNNING, running_message(plans, parent))
    if on_darwin():  # 対話の cruise の間に --tick が外側のループを起こさないように
        remove_timer(plans, parent, "--interactive で対話の cruise を起こす")
    argv = ["bash", str(launcher), *(["--account", account] if account else []), f"/dev-loop:cruise {parent}"]
    sys.stdout.flush()
    # 子として起こし、終わるまでこのプロセスがロックを持つ——記述子は継がない（claude の子孫が残ってもロックが残らない）。
    # Ctrl-C は対話の claude のもの: 待つ間このプロセスは無視し、子では既定に戻す
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        proc = subprocess.run(argv, cwd=cwd, check=False, close_fds=True,
                              preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
    finally:
        signal.signal(signal.SIGINT, previous)
        os.close(lock)
    return proc.returncode if proc.returncode >= 0 else 128 - proc.returncode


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
        if mode == "--stop":
            return stop(parent, cwd)
        if mode == "--tick":
            return tick(parent, launcher, account, loop_args, extra, cwd)
        return start(mode, parent, launcher, account, flags, interval, loop_args, extra, cwd)
    except Stop as exc:
        say(f"{LAUNCHER_NAME}: {exc}", err=True)
        return exc.code
    except KeyboardInterrupt:
        say(f"{LAUNCHER_NAME}: 中断した——外側のループを起こしていない", err=True)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
