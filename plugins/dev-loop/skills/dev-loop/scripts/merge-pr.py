#!/usr/bin/env python3
"""PR をマージする手続きを 1 本にする——CI を待ち、worktree を点検し、squash し、後を片付けて確かめる。

    python3 <このスキルの base ディレクトリ>/scripts/merge-pr.py <PR 番号> [--plan 計画ファイル] [--absent] [--interval 秒] [--timeout 秒] [--no-checks-wait 秒] [--no-workflow-wait 秒] [--settle 秒]

**マージすると決めた後の手続きだけ**を担う（#389）。**マージしてよいかは決めない**
——承認は人間か、人間が許した範囲の判断である（`SKILL.md` 手順 7）。
**ただし関門を通ったかの照合は、ここで必ず通す**（#1043）——`gh pr merge` の前に、同じ場所の `check-gates.py` に
計画ファイルと確かめた head の SHA を渡し、0 でなければマージしない。照合の中身は `check-gates.py` の docstring を正とする。
計画ファイルは `--plan` で渡すか、head ブランチ（`issue/<番号>-…`）の worktree の `docs/plans/issue-<番号>.md`・
`.claude/plans/issue-<番号>.md` の順に探す。**`--absent`** は不在の周のマージとして照合させる（`check-gates.py --absent`）。
cwd のリポジトリに対して走る（`gh` も `git` も cwd から解決する）。**メインの作業ツリーから呼ぶ。**

## なぜスクリプトなのか

**#389 の周で、親が手で書いたマージのスクリプトが 2 つの罠を踏んだ**:

- **別の PR をマージした直後、`mergeable` が `UNKNOWN` を返した**（GitHub が計算し直している間の値）。
  **即時判定のスクリプトはそこで止まった（2 回）。** 待って読み直せば `MERGEABLE` になる。
- **`Agent` の `isolation: worktree` が作る worktree はロックされている。**
  `git worktree remove` が `locked working tree … claude agent …` で失敗し、
  未コミット・push を確かめてから `git worktree unlock` が要った。

## 何を守るか

- **`UNKNOWN` で止まらない**——`mergeable` が `UNKNOWN` の間は、期限まで待って読み直す。
- **CI が全部通るまでマージしない**——走っている検査があれば待つ。**検査が 0 本なら通過と読まない**
  （`CONFLICTING` の PR は `no checks reported` で CI が 1 本も走っていなかった。`CLAUDE.md`）。
- **検査が 0 本のまま `--no-checks-wait`（既定 300 秒）続いたら、`--timeout` を待たずに 5 で止まり、「検査が 0 本のまま」と名指す**——
  CI の無いリポジトリで 1 時間待たせず、親が待ちかねて本スクリプトを止めて `gh pr merge` を直に打つ形（#2080）を作らないため。
  **5 は親が利用者の判断待ちにする——このスクリプトを経ずにマージしない**（cruise の `SKILL.md` §4 の 4）。
- **ワークフローが 1 本も定義されていないと判定できれば、検査が 0 本のまま `--no-workflow-wait`（既定 60 秒）続けば、`--no-checks-wait` を待たずに 5 で止まり、「PR 側の CI が無い」と名指す**（#2081。最初の読みでは止めない——Actions 以外の CI は少し遅れて付く）——
  `gh api repos/{owner}/{repo}/actions/workflows` の `total_count` が 0 で、この PR が `.github/workflows/` を触らない（最初のワークフローを足す PR は
  「無い」と言わない）ときだけ。**判定できなければ（`gh` の失敗・100 件で切れた PR の差分など）今までどおり待つ**——`--no-checks-wait` が止める。
  起動時の点検（`check-unattended-env.py --cruise`）がこの形を前もって名指す。
- **検査が現れたら、0 本の計時を数え直す**——遅れて登録された CI が走り始めたあと、一瞬 0 本に見えても、前の 0 本の分を足して打ち切らない。
- **失敗した検査があれば、期限を待たずに止める**——`CheckRun` は `conclusion`、`StatusContext` は `state` で読む。
- **衝突していればマージしない**——`CONFLICTING` は待っても直らない。
- **下の周がマージされたのに、base が下のブランチのままの PR をマージしない**——積んだ周（stacked）の PR は
  下の周のブランチを base にしている。下を squash してもそのブランチは残る（下の「ブランチを消さない」）ので、
  **載せ替えずにマージすると上の変更は既定ブランチではなく下のブランチへ入り、止まらない**（#392。載せ替えは
  `references/stacked.md`）。**見分け方**: base が既定ブランチでなく、base を head とする**マージ済みの PR** があり、
  **その PR の head** がその PR のマージコミット（`mergeCommit`）に入っていない（compare の `ahead_by` が 1 以上——
  squash・rebase でマージした）。**base の先端では比べない**——`develop` は既定ブランチへ出した後も先へ進むので、
  先端で比べると `develop` へ出す PR が全部止まる（#426 の 1 パス目）。**その PR の base の名前でも比べない**——
  リリースのブランチのように後で消えると、compare が読めず止まり続ける（#426 の 2 パス目）。
- **下の周を merge commit でマージしてブランチを残しても、上の PR をマージしない**——下の head は既定ブランチに入るので
  上の見分け方では見えない。**見分け方**: base の先端が、base を head とするマージ済みの PR の head から進んでいない
  （compare の `ahead_by` が 0）。
- **待っている間に下の周がマージされても、マージしない**——base の名前も head も変わらないので、マージの直前に見直す。
- **積んでいない PR を、base が既定ブランチでないことだけで止めない**——`develop` へ出す PR は積んだ周ではない（#426）。
- **base が付け替わっても、載せ替えていない PR をマージしない**——下の PR をマージして head を消すと
  （「Automatically delete head branches」）、GitHub は上の PR の base を付け替える。**head は
  下の元のコミットを持ったまま**である（#427 で本物の GitHub で確かめた——確かめたのは下を既定ブランチへ出した形で、
  上の base は既定ブランチへ付け替わった。下を別のブランチへ出した形は確かめていない）。**見分け方**: timeline に
  付け替えがあり、PR の commits に、同じ base へマージ済みの PR（作成日の新しい順に 30 件）の commits が入っている。
- **付け替えていない PR を、マージ済みの PR とコミットを共有することだけで止めない**——squash した後に同じブランチで
  続けて出した PR・`develop` を squash で既定ブランチへ出すリリースの PR は、前の PR の元のコミットを持つ（#426 の 2 パス目）。
- **base を付け替えた後に届いていない head の検査を、通過と読まない**——既定の型の `pull_request:` は付け替え
  （`edited`）では回り直さず、**検査の再実行も前の base のまま回る**（どちらも #427 で確かめた）ので、緑は前の base と
  比べた結果のままである。**head が最後の付け替え（timeline の `base_ref_changed`・`automatic_base_change_succeeded`）
  より前に届いていれば、待たずに止める**——回り直す契機は push しかない。**検査の開始時刻では比べない**
  ——付け替えの前の push で起動された検査が、付け替えの後に始まった（#427。`stale_head` の docstring）。
- **見ていないコミットをマージしない**——待って確かめた head の SHA を `--match-head-commit` に渡す。
- **未コミットの変更を持つ worktree のブランチをマージしない**——撤去で失う。
  未追跡は `status.showUntrackedFiles` の設定に依らず見る（`no` だと見落とし、撤去で黙って消える）。
- **push していない worktree のブランチをマージしない**——worktree の HEAD と PR の head の SHA を突き合わせる。
- **自分が中にいる worktree を撤去しようとしない**——cwd がその worktree の中なら、マージの前に止める。
- **ロックされた worktree も撤去できる**——unlock してから `git worktree remove`（**`--force` は使わない**）。
- **`MERGED` を確かめるまで worktree を残す**——撤去はその後に置く（点検はマージの前に済ませる）。
  `gh pr merge` が 0 で終わっても `MERGED` とは限らない（マージキューに入っただけのことがある）。
- **関門の照合（`check-gates.py`）が 0 でなければマージしない**（#1043）——照合を通らない・記録の形が違うなら 13。
  照合は確かめた head の SHA（`--match-head-commit` に渡すもの）に当てる。
- **計画ファイルが見つからなければマージしない**（13）——照合する相手が無い。`--plan` に渡したファイルが無いときも 13。
- **照合が判定できなければマージしない**（7）——`check-gates.py` が 0・2・3 のどれでもない（既定ブランチの追跡参照が無い、など）。
- **cruise の台帳で利用者の判断を待っている行の PR をマージしない**（#631）——メインの作業ツリーの `.claude/plans/cruise-*.json` を全部読み、
  その PR を `pr` に持つ行が `blocked` か、`note` が `利用者の判断待ち:` で始まるなら（`ledger.py` の判断待ちの印）、12 で止める。
  **読むのは `gh pr merge` の直前**——CI を待つ間に親がその行を判断待ちにしても止まり、OPEN でない・draft の PR は今までどおり 2 になる。
  `.claude/plans` が在るのに読めなければ 7（判定できなかった）。
  **判断は行に閉じる**——利用者がその行について判断したら、親がその行の `note` を書き換えて（`利用者の判断（<日時>）: <判断>`）から呼ぶ
  （cruise の `SKILL.md` §4 の 4）。#2427 では、利用者が 1 行に下した判断を親が前例にして、狭いパスの指摘が残る別の行の PR をマージした。
- **この PR を持たない行の判断待ちでは止めない**——見るのは `pr` がこの PR の番号（`42`・`#42`。数で比べる——引数 `042` も 42）の行だけである。
- **閉じるはずの Issue が閉じたかを確かめる**——`closingIssuesReferences` の各 Issue が `CLOSED` になるまで待つ。
- **判定できなかったことを、通った・時間切れ・閉じないと答えない**——`gh` や `git` が失敗した・
  出力の形が読めないなら、**マージの前でも後でも** 7 で止める。
- **7 で止めても、済んでいないことを黙らない**——それまでに積んだ撤去の失敗などは、7 の出力にも出す。

## 終了コード

- **0**: マージした（worktree を撤去し、閉じるはずの Issue が閉じた）
- **1**: 引数の誤り
- **2**: PR が `OPEN` でない・draft である（何もしていない）
- **3**: 失敗した検査がある（マージしていない）
- **4**: 衝突している（マージしていない）
- **5**: 時間切れ——期限までに CI が通りきらない・`UNKNOWN` のまま・検査が 0 本のまま `--no-checks-wait` 続いた・ワークフローが 1 本も無い（マージしていない）
- **6**: worktree が撤去できる状態にない——未コミット・push していない・cwd がその中（マージしていない）
- **7**: 判定できなかった——`gh` や `git` が失敗した・出力が読めない（**どの段かと、マージ・撤去が
  済んだかは出力が言う**。`MERGED` を確かめられないまま 7 になったときは worktree を残している）
- **8**: マージできなかった——`gh pr merge` が失敗した・0 で終わったのに期限までに `MERGED` にならない
  （worktree は残っている）
- **9**: **マージはした**（`MERGED` を確かめた）が、後片付けか確かめが済んでいない——
  worktree を撤去できなかった・閉じるはずの Issue が閉じない
- **10**: 積んだ周を載せ替えていない——base が下のブランチのまま・base は付け替わったが head に下の元のコミットがある
  （マージしていない。`references/stacked.md` の「下の周がマージされたら」）
- **11**: head が最後の base の付け替えより前に届いている——検査は前の base と比べた結果（マージしていない。新しいコミットを push する）
- **12**: cruise の台帳で、この PR を持つ行が利用者の判断を待っている（`blocked`・`note` が `利用者の判断待ち:`）——マージしていない。
  台帳が読めない・形が違うときは 7（判定できなかった）
- **13**: 関門の照合を通らない・記録の形が違う・計画ファイルが見つからない（マージしていない。`check-gates.py` の出力をそのまま出す。
  照合が判定できなかったときは 7）

## 何を守らないか

- **ブランチを消さない**——squash したブランチは git から見て未マージなので `git branch -d` が通らず、
  `-D` は破壊的である。ローカルもリモートも残す。
- **本物の `gh` の出力形はテストしていない**——テストは偽の `gh` で当てる（形は gh 2.92.0 の
  `gh pr view --json` で 1 度見ただけ）。
- **必須の検査と任意の検査を分けない**——`statusCheckRollup` の全部を見る。任意の検査が落ちても止まる。
- **`Refs` で開けたままにした Issue は確かめない**——閉じるはずのもの（`closingIssuesReferences`）だけ。
- **head ブランチがメインの作業ツリーにあるときは撤去しない**——点検（未コミット・push）だけ当てる。
- **ignore されたファイルは点検しない**——撤去で失う（`.env` など）。見ると `.venv` や `__pycache__` を
  持つふつうの worktree が撤去できなくなる。
- **呼んだ側のセッションの cwd は見ない**——見るのはこのスクリプトの cwd だけ。`cd` してから呼べば素通りする。
- **下の PR がまだ開いている間は、上の PR を止めない**——下のブランチへマージする。`develop`→`main` の PR が
  開いている間に `develop` へ出す PR と、GitHub 上で形が区別できない（`stacked.md` は、下がマージされるまで上を手順 7 に進めない）。
- **`develop` を squash で既定ブランチへ出す運用では、`develop` へ出す PR も 10 で止まる**——下の周の squash と形が同じ。
- **`develop` を merge commit で既定ブランチへ出した直後、`develop` に 1 つもコミットが入るまでは、`develop` へ出す PR も
  10 で止まる**——下の周を merge commit でマージしてブランチを残した形と同じ（#426 の 1 パス目で利用者が選んだ）。
- **下の周を merge commit でマージしてブランチを残した後、下のブランチにコミットが足されると、上の PR を止めない**
  ——下のブランチへマージする。`develop` を merge commit で出した後に `develop` が先へ進んだ形と区別できない（#426 の 2 パス目）。
- **base へマージ済みの PR は、作成日の新しい順に 30 件しか見ない**（`gh pr list` はマージ日ではなく作成日の順に返す）
  ——それより前に作られた PR の元のコミットを持つ head は、その PR が最近マージされたものでも素通りする。
- **force push でない push の時刻は読めない**——commit の `committedDate` で代える。付け替えの前に作って後で
  push したコミットは止まる（**新しいコミットを** push すれば通る——同じコミットを push し直しても、timeline にも
  `committedDate` にも何も残らないので 11 のまま。#426 の 2 パス目）。**未来の日付を付けたコミットは素通りする。** 同じ秒は付け替えの前と読む。
- **付け替えの後に回る型（`edited`）の検査だけで緑になっていても止まる**——どの base と比べた検査かは見ない。
- **台帳の `note` を書き換えれば 12 を通る**——利用者がその行について判断したかは見られない（書き換えてよいときは
  `references/absent-lines.md` の「`マージ = 関門を通ればマージ`」を正とする）。**台帳の外にだけ書いた判断待ち**（PR コメント・計画ファイル）も見ない。
- **`await`（利用者の操作待ち）の状態だけでは止めない**——操作待ちの周では、親が `merge-pr.py` を呼ばない（cruise の `SKILL.md` §4 の 5）。
  **`note` が判断待ちの印で始まれば、状態に依らず止める**（`ledger.py` の `judging()` は進行中の行だけを数えるので、`await` の行では食い違う）。
- **読めない台帳が 1 つでもあると、その台帳に無い PR も 7 で止まる**——読めない台帳にその PR があるかを決められないので、通過と読まない。
- **台帳は呼んだ cwd のリポジトリのメインの作業ツリーの `.claude/plans/` だけを見る**——`ledger.py` が台帳を置く場所である。
  **bare リポジトリ（の worktree）は台帳なし**と読む——メインの作業ツリーが無く、`ledger.py` もそこには台帳を置けない。
  **ほかの理由でメインの作業ツリーを決められないとき**（`--separate-git-dir` のリポジトリの worktree・git が使えない）は 7——台帳が在るかを決められない。
- **隣に `ledger.py` が無い置き方では、台帳の無いリポジトリでも 7 で止まる**——プラグインは 2 つを同じ場所に置く。
- **`pr` を `PR #42`・URL の形で書いた行には当たらない**——cruise の台帳は番号の形で書く。
- **最後に読んでから `gh pr merge` までの間の付け替えは見ない**——`--match-head-commit` は head しか固定しない。
- **照合が見ないものは見ない**——記録が本当か・狭いパスの指摘の振り分け・PR コメントの推奨（`check-gates.py` の「守らない」）。
- **計画ファイルを head のコミットからは探さない**——worktree の作業ファイルを読む（`merge-pr.py` は未コミットと push していない worktree を止めるので、
  worktree があればその中身が head と同じである）。worktree の無い PR・head ブランチが `issue/<番号>-` で始まらない PR は `--plan` で渡す（渡さなければ 13）。
- **`--absent` を渡し忘れると、居る周として照合する**——不在の周で線で決めた判断（`BLOCKED`）が通らず 13 で止まる（止まる側に倒れる）。
  **ただし影響範囲（`check-gates.py` の「何を照合するか」の 5。#1047）は `--absent` が無いと見ない**——渡し忘れると、宣言した範囲・戻した範囲に触れる PR も通る（通る側に倒れる）。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PR_FIELDS = "state,isDraft,baseRefName,mergeable,headRefName,headRefOid,closingIssuesReferences,statusCheckRollup"

CHECK_PASS = {"SUCCESS", "NEUTRAL", "SKIPPED"}
STATUS_PENDING = {"PENDING", "EXPECTED"}
MERGED_LOOKBACK = 30  # GraphQL の上限: commits 込みで 50 件は「505,050 nodes」で断られた（#427）
BASE_CHANGES = ("base_ref_changed", "automatic_base_change_succeeded")
FORCE_PUSHED = "head_ref_force_pushed"
HOLD_STATES = ("blocked",)  # 台帳の行のうち、利用者の判断を待っている状態（#631）。判断待ちの印は ledger.py の JUDGE_NOTE


class Undetermined(Exception):
    """`gh` や `git` が失敗した・出力が読めない。"""


def run(cmd: list[str], cwd: str | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    except OSError as e:
        raise Undetermined(f"{cmd[0]} を起動できなかった: {e}") from e


def gh_json(args: list[str]) -> dict:
    res = run(["gh", *args])
    if res.returncode != 0:
        raise Undetermined(f"gh {' '.join(args)} が失敗した（rc={res.returncode}）: {res.stderr.strip()}")
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError as e:
        raise Undetermined(f"gh {' '.join(args)} の出力が JSON として読めない: {e}") from e
    if not isinstance(data, dict):
        raise Undetermined(f"gh {' '.join(args)} の出力がオブジェクトでない")
    return data


def gh_list(args: list[str]) -> list:
    res = run(["gh", *args])
    if res.returncode != 0:
        raise Undetermined(f"gh {' '.join(args)} が失敗した（rc={res.returncode}）: {res.stderr.strip()}")
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError as e:
        raise Undetermined(f"gh {' '.join(args)} の出力が JSON として読めない: {e}") from e
    if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
        raise Undetermined(f"gh {' '.join(args)} の出力がオブジェクトの配列でない")
    return data


def git(args: list[str], cwd: str | None = None) -> str:
    res = run(["git", *args], cwd=cwd)
    if res.returncode != 0:
        raise Undetermined(f"git {' '.join(args)} が失敗した（rc={res.returncode}）: {res.stderr.strip()}")
    return res.stdout


def view_pr(number: str) -> dict:
    return gh_json(["pr", "view", number, "--json", PR_FIELDS])


def default_branch() -> str:
    data = gh_json(["repo", "view", "--json", "defaultBranchRef"])
    ref = data.get("defaultBranchRef")
    name = ref.get("name") if isinstance(ref, dict) else None
    if not isinstance(name, str) or not name:
        raise Undetermined(f"既定ブランチが読めない: {ref!r}")
    return name


def oids(commits) -> set[str]:
    if not isinstance(commits, list):
        raise Undetermined(f"commits が配列でない: {commits!r}")
    out = set()
    for c in commits:
        oid = c.get("oid") if isinstance(c, dict) else None
        if not isinstance(oid, str) or not oid:
            raise Undetermined(f"commit の oid が読めない: {c!r}")
        out.add(oid)
    return out


def ahead_by(left: str, right: str) -> int:
    """`right` が `left` より先に持つコミットの数（compare の `ahead_by`）。"""
    ahead = gh_json(["api", f"repos/{{owner}}/{{repo}}/compare/{left}...{right}"]).get("ahead_by")
    if not isinstance(ahead, int):
        raise Undetermined(f"compare の ahead_by が読めない: {ahead!r}")
    return ahead


def unrebased(number: str, base: str, default: str) -> str | None:
    """積んだ周を載せ替えていないなら、その理由。そうでなければ None。"""
    if base != default:
        lowers = gh_list(["pr", "list", "--head", base, "--state", "merged", "--limit", "10",
                          "--json", "number,baseRefName,headRefOid,isCrossRepository,mergeCommit"])
        for lower in lowers:
            n, lower_base, lower_head = lower.get("number"), lower.get("baseRefName"), lower.get("headRefOid")
            cross, merge = lower.get("isCrossRepository"), lower.get("mergeCommit")
            merge_oid = merge.get("oid") if isinstance(merge, dict) else None
            if (not isinstance(n, int) or not isinstance(lower_base, str) or not lower_base
                    or not isinstance(lower_head, str) or not lower_head or not isinstance(cross, bool)
                    or not isinstance(merge_oid, str) or not merge_oid):
                raise Undetermined(f"マージ済みの PR の形が読めない: {lower!r}")
            if cross:
                continue  # fork の同名ブランチ。base のブランチではない
            # 比べるのは base の先端ではなく、マージした PR の head——develop は先に進む（#426）。
            # 相手はその PR の base の名前ではなくマージコミット——リリースのブランチは後で消える（#426 の 2 パス目）
            if ahead_by(merge_oid, lower_head) > 0:
                return (f"base の {base} は、{lower_base} へ squash／rebase でマージ済みの PR #{n} の head で、"
                        f"その head は {lower_base} に入っていない（下の周がマージされたのに載せ替えていない）")
            if ahead_by(lower_head, base) == 0:
                return (f"base の {base} は、{lower_base} へマージ済みの PR #{n} の head から進んでいない"
                        "（下の周がマージされたのに載せ替えていない）")
    if not base_events(number, "")[0]:
        return None  # 付け替えていない PR は、コミットを共有するだけでは止めない（#426 の 2 パス目）
    own = oids(gh_json(["pr", "view", number, "--json", "commits"]).get("commits"))
    merged = gh_list(["pr", "list", "--state", "merged", "--base", base, "--limit", str(MERGED_LOOKBACK),
                      "--json", "number,commits"])
    for other in merged:
        n = other.get("number")
        if not isinstance(n, int):
            raise Undetermined(f"マージ済みの PR の番号が読めない: {other!r}")
        if str(n) == number:
            continue
        shared = own & oids(other.get("commits"))
        if shared:
            return (f"head に、{base} へマージ済みの PR #{n} の元のコミット（{min(shared)[:12]}）が入っている"
                    "（base は付け替わったが載せ替えていない）")
    return None


def parse_time(value, what: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as e:
        raise Undetermined(f"{what}の時刻が読めない: {value!r}") from e


def base_events(number: str, head_sha: str) -> tuple[list[datetime], list[datetime]]:
    """timeline の (base の付け替えの時刻, `head_sha` への force push の時刻)。"""
    events = BASE_CHANGES + (FORCE_PUSHED,)
    jq = " or ".join(f'.event == "{e}"' for e in events)
    res = run(["gh", "api", "--paginate", f"repos/{{owner}}/{{repo}}/issues/{number}/timeline",
               "--jq", f'.[] | select({jq}) | [.event, .created_at, (.commit_id // "")] | @tsv'])
    if res.returncode != 0:
        raise Undetermined(f"timeline が読めない（rc={res.returncode}）: {res.stderr.strip()}")
    changes, arrivals = [], []
    for line in res.stdout.splitlines():
        if not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) != 3 or fields[0] not in events:
            raise Undetermined(f"timeline の行が読めない: {line!r}")
        event, at, commit = fields
        if event == FORCE_PUSHED:
            if commit == head_sha:
                arrivals.append(parse_time(at, "force push"))
        else:
            changes.append(parse_time(at, "base の付け替え"))
    return changes, arrivals


def stale_head(number: str, head_sha: str) -> str | None:
    """head が最後の base の付け替えより前に届いていれば、その説明。付け替えが無い・後に届いたなら None。

    **検査の開始時刻では比べない**——付け替えの前の push で起動された検査が、付け替えの後に始まることがある
    （#427 で本物の GitHub で見た。`base_ref` は前の base のまま）。検査の再実行も前の base のまま回る（同じく見た）。
    head が届いた時刻は、force push なら timeline の `head_ref_force_pushed`、そうでなければ commit の `committedDate`。
    """
    changes, arrivals = base_events(number, head_sha)
    if not changes:
        return None
    commits = gh_json(["pr", "view", number, "--json", "commits"]).get("commits")
    oids(commits)  # 形を確かめる
    dates = [c.get("committedDate") for c in commits if c.get("oid") == head_sha]
    if not dates:
        raise Undetermined(f"head {head_sha[:12]} が PR の commits に無い")
    arrivals.append(parse_time(dates[0], "head の commit"))
    if max(arrivals) <= max(changes):  # 同じ秒は前と読む
        return (f"head（{head_sha[:12]}）は最後の base の付け替え（{max(changes).isoformat()}）より前に届いており、"
                "検査は前の base と比べた結果である")
    return None


def classify_checks(rollup) -> tuple[str, list[str]]:
    """検査を `pass` / `pending` / `fail` / `none` に分ける。2 つ目は名指しする検査。"""
    if not isinstance(rollup, list):
        raise Undetermined("statusCheckRollup が配列でない")
    if not rollup:
        return "none", []
    failed, pending = [], []
    for c in rollup:
        if not isinstance(c, dict):
            raise Undetermined(f"検査の形が読めない: {c!r}")
        kind = c.get("__typename")
        name = c.get("name") or c.get("context") or "(名前なし)"
        if kind == "CheckRun":
            if not isinstance(c.get("status"), str):
                raise Undetermined(f"検査の status が読めない: {c!r}")
            if c.get("status") != "COMPLETED":
                pending.append(name)
            elif not isinstance(c.get("conclusion"), str):
                raise Undetermined(f"検査の conclusion が読めない: {c!r}")
            elif c.get("conclusion") not in CHECK_PASS:
                failed.append(f"{name}（{c.get('conclusion')}）")
        elif kind == "StatusContext":
            state = c.get("state")
            if not isinstance(state, str):
                raise Undetermined(f"検査の state が読めない: {c!r}")
            if state in STATUS_PENDING:
                pending.append(name)
            elif state != "SUCCESS":
                failed.append(f"{name}（{state}）")
        else:
            raise Undetermined(f"検査の型が読めない: {kind!r}")
    if failed:
        return "fail", failed
    if pending:
        return "pending", pending
    return "pass", []


def workflowless(number: str) -> str | None:
    """リポジトリにワークフローが 1 本も定義されておらず、この PR も足さないと判定できるなら、その理由。判定できなければ None。

    **失敗は例外にしない**——判定できなければ今までどおり待つ（#2081）。API の一覧は既定ブランチの定義なので、
    この PR が `.github/workflows/` を触る（最初のワークフローを足す）ときは「無い」と言わない。"""
    try:
        total = gh_json(["api", "repos/{owner}/{repo}/actions/workflows?per_page=1"]).get("total_count")
        if not isinstance(total, int) or isinstance(total, bool) or total != 0:
            return None
        files = gh_json(["pr", "view", number, "--json", "files"]).get("files")
    except Undetermined:
        return None
    if not isinstance(files, list) or len(files) >= 100:  # 100 件で切れるので、全部を見たと言えない
        return None
    for f in files:
        path = f.get("path") if isinstance(f, dict) else None
        if not isinstance(path, str) or path.startswith(".github/workflows/"):
            return None
    return "リポジトリにワークフローが 1 本も定義されていない（PR 側の CI が無い）"


def wait_until_ready(number: str, default: str, interval: float, timeout: float,
                     no_checks_wait: float = float("inf"), no_workflow_wait: float = float("inf")) -> tuple[int, dict]:
    """CI が全部通り、`MERGEABLE` になるまで待つ。(終了コード, 最後に読んだ PR)。0 なら進んでよい。"""
    deadline = time.monotonic() + timeout
    seen = None
    none_since = None  # 検査が 0 本になった最初の時刻（検査が現れたら戻す）
    none_head = None  # 0 本の計時を数えている head
    nowf = None  # ワークフローが無いと判定できたときの理由
    wf_checked = None  # ワークフローの有無を見た head（同じ head では 1 度だけ。push があれば見直す）
    while True:
        pr = view_pr(number)
        if not isinstance(pr.get("state"), str) or not isinstance(pr.get("isDraft"), bool):
            raise Undetermined(f"state・isDraft が読めない: {pr.get('state')!r}・{pr.get('isDraft')!r}")
        if pr.get("state") != "OPEN":
            print(f"PR #{number} は {pr.get('state')} である。何もしない。", file=sys.stderr)
            return 2, pr
        if pr.get("isDraft"):
            print(f"PR #{number} は draft である。何もしない。", file=sys.stderr)
            return 2, pr
        base = pr.get("baseRefName")
        if not isinstance(base, str) or not base:
            raise Undetermined(f"baseRefName が読めない: {base!r}")
        fresh = (base, pr.get("headRefOid")) != seen  # base か head が動いたときだけ引き直す
        if fresh:
            reason = unrebased(number, base, default)
            if reason:
                print(f"PR #{number}: {reason}。マージしない。", file=sys.stderr)
                return 10, pr
            seen = (base, pr.get("headRefOid"))
        mergeable = pr.get("mergeable")
        checks, names = classify_checks(pr.get("statusCheckRollup"))
        if checks == "fail":
            print(f"失敗した検査がある: {', '.join(names)}。マージしない。", file=sys.stderr)
            return 3, pr
        if mergeable == "CONFLICTING":
            print("衝突している（CONFLICTING）。マージしない。", file=sys.stderr)
            return 4, pr
        if mergeable not in ("MERGEABLE", "UNKNOWN"):
            raise Undetermined(f"mergeable が読めない: {mergeable!r}")
        if checks == "pass" and mergeable == "MERGEABLE":
            stale = stale_head(number, pr.get("headRefOid") or "")
            if stale:
                print(f"PR #{number}: {stale}。新しいコミットを push する（同じコミットの push し直しも検査の再実行も、"
                      "前の base のままで変わらない）。マージしない。",
                      file=sys.stderr)
                return 11, pr
            # 待っている間に下の周がマージされても、base の名前も head も変わらない——マージの直前に見直す
            reason = None if fresh else unrebased(number, base, default)
            if reason:
                print(f"PR #{number}: {reason}。マージしない。", file=sys.stderr)
                return 10, pr
            return 0, pr
        waiting = []
        if mergeable == "UNKNOWN":
            waiting.append("mergeable が UNKNOWN（計算中）")
        if checks == "pending":
            waiting.append(f"走っている検査: {', '.join(names)}")
        if checks == "none":
            waiting.append("検査が 0 本（まだ始まっていないか、走っていない）")
            if pr.get("headRefOid") != none_head:  # push があれば、新しい head の 0 本は数え直す（外部の CI は head ごとに遅れて付く）
                none_head, none_since = pr.get("headRefOid"), None
            none_since = none_since if none_since is not None else time.monotonic()
            if wf_checked != pr.get("headRefOid"):
                wf_checked = pr.get("headRefOid")
                nowf = workflowless(number)
            if nowf and time.monotonic() - none_since >= no_workflow_wait:
                # Actions 以外の CI（外部の check・status）は少し遅れて付くことがあるので、最初の読みでは止めず、短く待つ
                print(f"{nowf}。検査が 0 本のまま {no_workflow_wait:g} 秒たった。マージしない。"
                      "このスクリプトを止めて gh pr merge を直に打たない——利用者の判断を待つ。", file=sys.stderr)
                return 5, pr
            if time.monotonic() - none_since >= no_checks_wait:
                print(f"検査が 0 本のまま {no_checks_wait:g} 秒たった（CI が無いか、走っていない）。マージしない。"
                      "このスクリプトを止めて gh pr merge を直に打たない——利用者の判断を待つ。", file=sys.stderr)
                return 5, pr
        else:
            none_since = None
        if time.monotonic() >= deadline:
            print(f"時間切れ（{timeout:g} 秒）: {' / '.join(waiting)}。マージしない。", file=sys.stderr)
            return 5, pr
        print(f"待つ: {' / '.join(waiting)}")
        time.sleep(interval)


def find_worktree(branch: str) -> dict | None:
    """head ブランチを持つ worktree。`main` はメインの作業ツリーかどうか。"""
    out = git(["worktree", "list", "--porcelain"])
    blocks, cur = [], {}
    for line in out.splitlines():
        if not line:
            if cur:
                blocks.append(cur)
            cur = {}
            continue
        key, _, value = line.partition(" ")
        cur[key] = value
    if cur:
        blocks.append(cur)
    for i, b in enumerate(blocks):
        if b.get("branch") == f"refs/heads/{branch}":
            if "worktree" not in b:
                raise Undetermined("git worktree list の出力に worktree の行が無い")
            return {"path": b["worktree"], "head": b.get("HEAD", ""),
                    "locked": "locked" in b, "main": i == 0}
    return None


def inspect_worktree(wt: dict, head_sha: str) -> list[str]:
    """マージの前の点検。撤去できない理由の一覧（空なら撤去できる）。"""
    reasons = []
    path = Path(wt["path"])
    if not path.is_dir():
        raise Undetermined(f"worktree のディレクトリが無い: {path}（git worktree prune を検討）")
    if git(["status", "--porcelain", "--untracked-files=all"], cwd=str(path)).strip():
        reasons.append(f"未コミットの変更がある: {path}")
    local = git(["rev-parse", "HEAD"], cwd=str(path)).strip()
    if local != head_sha:
        reasons.append(f"worktree の HEAD {local[:12]} が PR の head {head_sha[:12]} と違う（push していないか、古い）")
    if not wt["main"]:
        here = Path(git(["rev-parse", "--show-toplevel"]).strip()).resolve()
        if here == path.resolve():
            reasons.append(f"cwd が撤去する worktree の中にある: {path}（メインの作業ツリーから呼ぶ）")
    return reasons


def remove_worktree(wt: dict) -> str | None:
    """撤去する。失敗の理由（成功なら None）。"""
    path = wt["path"]
    if wt["locked"]:
        res = run(["git", "worktree", "unlock", path])
        if res.returncode != 0:
            return f"unlock に失敗した: {res.stderr.strip()}"
    res = run(["git", "worktree", "remove", path])
    if res.returncode != 0:
        return f"git worktree remove に失敗した: {res.stderr.strip()}"
    return None


def wait_for(fn, interval: float, timeout: float) -> bool:
    """`fn` が真になるまで待つ。期限の最後の読みが `Undetermined` なら、偽ではなくそれを投げる。"""
    deadline = time.monotonic() + timeout
    while True:
        try:
            if fn():
                return True
            err = None
        except Undetermined as e:
            err = e
        if time.monotonic() >= deadline:
            if err:
                raise err
            return False
        time.sleep(interval)


def find_plan(branch: str, wt: dict | None) -> Path | None:
    """head ブランチの worktree にある計画ファイル（`issue/<番号>-…` から決める）。"""
    m = re.match(r"^issue/(\d+)-", branch)
    if not wt or not m:
        return None
    for rel in (f"docs/plans/issue-{m.group(1)}.md", f".claude/plans/issue-{m.group(1)}.md"):
        path = Path(wt["path"]) / rel
        if path.is_file():
            return path
    return None


def gates(plan: Path, head_sha: str, absent: bool) -> tuple[int, str]:
    """同じ場所の `check-gates.py` で照合する。(終了コード, 出力)。"""
    script = Path(__file__).resolve().parent / "check-gates.py"
    res = run([sys.executable, str(script), str(plan), "--head", head_sha, *(["--absent"] if absent else [])])
    return res.returncode, (res.stdout + res.stderr).strip()


def ledger_holds(number: str) -> list[str]:
    """cruise の台帳で、この PR を持つ行が利用者の判断を待っているなら、行ごとの理由（#631）。

    台帳は同じ場所の `ledger.py` で読む——場所（メインの作業ツリー）・形・判断待ちの印の写しを作らない。
    """
    path = Path(__file__).resolve().parent / "ledger.py"
    try:
        spec = importlib.util.spec_from_file_location("dev_loop_ledger", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except (OSError, ImportError, SyntaxError, AttributeError) as e:
        raise Undetermined(f"台帳を読む ledger.py を読み込めない（{path}）: {e}") from e
    holds = []
    try:
        try:
            main = mod.main_worktree()
        except mod.Unknown as e:
            if str(e).startswith("bare リポジトリ"):
                return []  # bare にはメインの作業ツリーが無く、ledger.py も台帳を置けない
            raise
        plans = main / ".claude" / "plans"
        if not mod.exists(plans):  # Path.exists は 3.14 で権限の誤りを「無い」と答える（ledger.py の exists）
            return []
        names = sorted(n for n in os.listdir(plans) if n.startswith("cruise-") and n.endswith(".json"))
        for ledger in (plans / n for n in names):
            for issue in mod.load(ledger)["issues"]:
                pr_ = issue.get("pr", "").strip().lstrip("#")
                if not (pr_.isascii() and pr_.isdigit() and int(pr_) == int(number)):
                    continue
                note = issue.get("note", "")
                if issue["state"] in HOLD_STATES or note.startswith(mod.JUDGE_NOTE):
                    holds.append(f"{ledger.name} の #{issue['number']}（{issue['state']}）: {note or '（note なし）'}")
    except mod.Unknown as e:
        raise Undetermined(f"cruise の台帳を読めない: {e}") from e
    except OSError as e:
        raise Undetermined(f"cruise の台帳の場所を読めない: {e}") from e
    return holds


def closing_refs(pr: dict) -> list[str]:
    """閉じるはずの Issue。形が読めなければ、マージの前に `Undetermined`。"""
    closing = pr.get("closingIssuesReferences")
    if not isinstance(closing, list):
        raise Undetermined(f"closingIssuesReferences が配列でない: {closing!r}")
    refs = []
    for issue in closing:
        ref = (issue.get("url") or issue.get("number")) if isinstance(issue, dict) else None
        if not ref:
            raise Undetermined(f"closingIssuesReferences の要素が読めない: {issue!r}")
        refs.append(str(ref))
    return refs


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"引数の誤り: {message}", file=sys.stderr)
        sys.exit(1)


def main(argv: list[str]) -> int:
    p = Parser(description="PR を待ってから squash マージし、worktree を片付けて確かめる。")
    p.add_argument("number", help="PR 番号")
    p.add_argument("--interval", type=float, default=30, help="読み直す間隔（秒）")
    p.add_argument("--timeout", type=float, default=3600, help="CI と mergeable を待つ期限（秒）")
    p.add_argument("--no-checks-wait", type=float, default=300,
                   help="検査が 0 本のまま続いたら 5 で止める秒数（--timeout より短いとき、それより前に止まる。CI の無い PR を待ち続けない）")
    p.add_argument("--no-workflow-wait", type=float, default=60,
                   help="ワークフローが 1 本も無く、検査が 0 本のまま続いたら 5 で止める秒数（外部の CI が遅れて付くのを少し待つ）")
    p.add_argument("--settle", type=float, default=300, help="マージの後、MERGED と Issue の CLOSED を待つ期限（秒）")
    p.add_argument("--plan", help="関門の照合に渡す計画ファイル（既定は head ブランチの worktree から探す）")
    p.add_argument("--absent", action="store_true", help="不在の周のマージとして照合する（check-gates.py --absent）")
    a = p.parse_args(argv)
    if not a.number.isdigit():
        p.error(f"PR 番号が数字でない: {a.number!r}")

    done = []  # 判定できなかったときに、どこまで済んだかを言う
    problems = []  # 同じく、済んでいないことを言う
    try:
        rc, pr = wait_until_ready(a.number, default_branch(), a.interval, a.timeout, a.no_checks_wait, a.no_workflow_wait)
        if rc:
            return rc
        head_sha = pr.get("headRefOid") or ""
        branch = pr.get("headRefName") or ""
        if not head_sha or not branch:
            raise Undetermined("headRefOid / headRefName が読めない")
        closing = closing_refs(pr)
        print(f"CI は全部通り、MERGEABLE である。head: {branch} @ {head_sha[:12]}")

        wt = find_worktree(branch)
        if wt:
            reasons = inspect_worktree(wt, head_sha)
            if reasons:
                for r in reasons:
                    print(f"**撤去できない**: {r}", file=sys.stderr)
                print("マージしない。", file=sys.stderr)
                return 6
            where = "メインの作業ツリー（撤去しない）" if wt["main"] else wt["path"]
            print(f"worktree を点検した: {where}{'（ロックされている）' if wt['locked'] else ''}")
        else:
            print(f"ブランチ {branch} を持つ worktree は無い。")

        plan = Path(a.plan) if a.plan else find_plan(branch, wt)
        if not plan or not plan.is_file():
            print(f"**計画ファイルが見つからない**（{plan or f'ブランチ {branch} の worktree の docs/plans・.claude/plans'}）。"
                  "--plan で渡す。マージしない。", file=sys.stderr)
            return 13
        grc, gout = gates(plan, head_sha, a.absent)
        if grc in (2, 3):
            print(gout, file=sys.stderr)
            print(f"**関門の照合を通らない**（{plan}）。マージしない。", file=sys.stderr)
            return 13
        if grc != 0:
            raise Undetermined(f"関門の照合が判定できなかった（rc={grc}）: {gout}")
        print(f"関門の照合を通った: {plan}")
        for line in gout.splitlines()[1:]:  # 照合の補足（判断の記録で通した基準・照らしていない記録など。#1365）
            print(line)

        holds = ledger_holds(a.number)  # マージの直前に読む——待つ間に判断待ちにした行も止める
        if holds:
            for h in holds:
                print(f"**cruise の台帳が、この PR について利用者の判断を待っている**: {h}", file=sys.stderr)
            print("マージしない。判断はその行の利用者が決める——別の行の判断を前例にしない"
                  "（references/absent-lines.md の「マージ = 関門を通ればマージ」）。", file=sys.stderr)
            return 12
        res = run(["gh", "pr", "merge", a.number, "--squash", "--match-head-commit", head_sha])
        if res.returncode != 0:
            print(f"マージに失敗した（rc={res.returncode}）: {res.stderr.strip()}", file=sys.stderr)
            print("worktree は残してある。", file=sys.stderr)
            return 8
        done.append(f"gh pr merge は 0 で終わった（{head_sha[:12]}）が、MERGED はまだ確かめていない。worktree は残してある")

        def merged() -> bool:
            return gh_json(["pr", "view", a.number, "--json", "state"]).get("state") == "MERGED"

        if not wait_for(merged, a.interval, a.settle):
            print(f"gh pr merge は 0 で終わったが、PR #{a.number} が {a.settle:g} 秒で MERGED にならない"
                  "（マージキューに入っただけかもしれない）。worktree は残してある。", file=sys.stderr)
            return 8
        done[-1] = f"PR #{a.number} を squash マージした（{head_sha[:12]}・MERGED を確かめた）"
        print(f"{done[-1]}。")

        if wt and not wt["main"]:
            err = remove_worktree(wt)
            if err:
                problems.append(f"worktree を撤去できなかった（{wt['path']}）: {err}")
            else:
                done.append(f"worktree を撤去した: {wt['path']}")
                print(done[-1])
        print(f"ブランチ {branch} は消していない（squash したブランチは git branch -d が通らない）。")

        if not closing:
            print("閉じるはずの Issue は無い（closingIssuesReferences が空）。")
        for ref in closing:
            def closed(ref=ref) -> bool:
                return gh_json(["issue", "view", ref, "--json", "state"]).get("state") == "CLOSED"

            if wait_for(closed, a.interval, a.settle):
                print(f"Issue が閉じた: {ref}")
            else:
                problems.append(f"Issue が閉じない（{a.settle:g} 秒）: {ref}")
    except Undetermined as e:
        print(f"**判定できなかった**: {e}", file=sys.stderr)
        for d in done:
            print(f"  済んだこと: {d}", file=sys.stderr)
        for pr_ in problems:
            print(f"  済んでいないこと: {pr_}", file=sys.stderr)
        return 7

    if problems:
        print("**マージはした**が、済んでいないことがある:", file=sys.stderr)
        for pr_ in problems:
            print(f"  - {pr_}", file=sys.stderr)
        return 9
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
