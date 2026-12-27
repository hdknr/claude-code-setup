#!/usr/bin/env python3
"""`check-all.py` の回帰テスト。

    python3 scripts/test-check-all.py

**このテストは実環境を書き換えない。** 集約の挙動はテンポラリに作った偽スクリプトだけを
対象にする（`assert_not_real_repo` がそれを担保する）。**収録漏れの検査だけは実リポジトリを
読む**——**そこが検査の対象そのもの**だからで、**読むだけで書かない。**

**変異テストを含む。** 形は「**契約**を 1 組の表明として書き、**本体を 1 箇所ずつ壊して、
その契約が破れることを要求する**」。**壊したのに契約が保たれるなら、その契約は
その箇所を見ていない**ので失格とする。

**この runner の壊れ方は「落とす」である**——登録から 1 本落とす・落ちたのに数えない・
飛ばしたのに黙っている。**契約はその 3 つに対応させてある。**
**並列にしてから（#430）は、壊れ方がもう 3 つ増えた**——並列にならない・`--jobs 1` でも
並列になる・出力が宣言順でなくなる。**契約の 5) 〜 8) がそれに対応する。**
**契約の 10) は #509**——並列で、打ち切られた子（シグナルで止まり、終了コードが負）を表示と集計の両方で
失敗に数え、FAIL の行の数と「失敗 N」が一致することを見る。
**契約の 11) と 6) の末尾は #1040**——1 本ごとの所要時間が `OK` と `FAIL` の行に出て `SKIP` の行に出ないこと、
集計の上位（長い順・本数・`OK` と `FAIL` の両方・行の値と一致）と全体の壁時計が出ること、
`--jobs 1` で後ろの 1 本が前の 1 本の時間を背負わない（順番待ちを測らない）こと。
**契約 6 の所要時間は論理時計（`fake_clock`）で見る**（#1526）——壁時計で比べると、負荷で起動の遅れが揺れて落ちた。契約 11 は `base_resolves` を差し替えて、壁時計から git の起動を外す（仮説に基づく対策。612 は直す前に再現しなかった）。
**時間を出しても判定が変わらないことは、契約 1〜10 を期待値を変えずに通すことで見る**（11 も rc と「失敗 1」を見る）。
**契約の 12) も #1040**——回した本が上位の本数より少なく `SKIP` がある回で、見出しの本数と、`SKIP` を上位に入れないことを見る
（11 だけでは回した本が多く、`SKIP` を 0 秒で足しても上位の外に隠れた）。
**契約の 13) は #1556（変異の間引き）**——実物の `TESTS` のまま起動の引数を記録し、既定では間引くテスト（`THINNED`）に `--shard 1/4` だけを渡し、
`--all-mutants` では何も渡さず、ほかの回帰テストの引数はどちらでも変わらないこと、間引いた回だけが間引いたことを見出しと集計に出すことを見る。
キャッシュの契約は、間引いた回の記録が `--all-mutants` の回に当たらないこと（キーに `--shard` が入る）を、収録の確かめ（`--part registry`）は、
間引くテストが収録されていて・CI が全シャードを回し・ソースに `--shard` の字句があることを見る（**テストが本当に `--shard` を受けるかは字句でしか見ない**）。

**キャッシュ（#1151）の契約は `--part cache`**——**偽のリポジトリ（`git init` した一時ディレクトリ）に本体と hook を写し、子プロセスとして十数回起こす**
（既存の契約はこのプロセスの中で本体を回し `sys.stdout` を差し替えるので、並列にできない）。入力の種類ごと（中身・一覧・無いファイル・
hook の入る子・`-I` の子・Python でない子・環境を組み直した子・git・配置だけの rev-parse・import の列挙）に「変えたものだけが回る」を見て、
集計（`CACHED` を `OK` に数えない）・落ちた回・回している間の変化・壊れた記録・キー・`--no-cache`・歯止めを見る。
`CACHE_MUTANTS` は本体と hook の両方に当て、**最初に破れた段を出力に名指しする**（狙った段の手前で別の理由で破れていないかを読めるように）。
**既存の契約 1〜12 は git のリポジトリでない一時ディレクトリで回るので、キャッシュは使われない**（今までと同じ全部回す経路）。

**`MUTANTS` の観測は、最初に破れた表明で止める**（#1560。`contract_steps` が段ごとに表明を出し、`run_mutants` は破れた 1 つを見たら残りの段を回さない）——
変異は表明の 1 つでも破れれば捕まえているので、判定は全部回したときと変わらない。破れない変異は全部の段を回す。**本体そのままの契約は止めずに全部を回す。**
`CACHE_MUTANTS` は前から最初に破れた段で止めている（#1151）。

**変異は 3 組ある**——`MUTANTS` は `check-all.py`（集約）に、`SCAN_MUTANTS` は
**このファイルの中の判別**（CI の yaml の読み方）に当てる。**後者は自分自身を壊す。**
`CACHE_MUTANTS` は `check-all.py` のキャッシュと hook に当てる（上の段落）。

## CI の走査が、何を守り、何を守らないか（#155）

守る:

- **`check-all.py` に収録したスクリプトが、CI の yaml に `run:` として書かれているか。**
- **コメントアウトされたステップを「走っている」と数えない**——
  **`# - run: …` も `"run:" in l` を満たすので、素の行走査では素通しだった。**
- **「そもそも無い」と「コメントアウトされている」を分けて報告する**
  ——**どちらも「CI では走らない」だが、ステップを足すのと `#` を外すのでは直し方が違う。**
  **分けられるのは、コメントの側に `run:` と名前が*揃っている*ときだけ**（下の「守らない」）。
- **行末コメントの中の名前を、生きた名前として数えない。**
- **`check-X.py` が `test-check-X.py` に覆い隠されない**（#136 で 6 本が隠れていた）。
- **ワークフローファイルごと消しても気づく。** **ファイルの存在を見ているのではなく、
  そこにあったステップの名前がどこにも現れなくなる**ので、
  **結果として「そもそも無い」側に出る**（実測: `plugins.yml` を消すと 12 本が並んで赤）。
  **ここは別の保証ではなく、上の「`run:` として書かれているか」から出る帰結である**
  ——**一度「見ていない」と書いて、`/code-review` の 3 パス目に実測で反証された。**
- **引用された値の中の `#` で切らない**——切ると、その後ろの名前が落ちて「無い」と誤報する。
- **引用された値と見なすのは、*値の先頭に立ち、同じ行で閉じた*引用符だけ。**
  **それ以外の引用符は 1 つも数えない。** この 1 行が、**同じ向きの偽陰性を 3 つ塞いでいる**
  ——**語の途中のアポストロフィ**（`echo don't`。1 パス目の HIGH）、
  **値の途中の引用符でパリティが反転する形**（`--sep=", "`。2 パス目の HIGH）、
  **退避した引用符で反転する形**（`--m "a\\" b "`。2 パス目の MEDIUM）。
  **3 つとも、コメントが丸ごと「生きている」側に入って黙って緑になっていた**
  ——**#155 の欠陥と同じ向きである。** **どちらの穴も、歯止めを足した当人が作った。**
- **閉じない引用符を信じない**（`run: "unterminated  # …`）。
  **信じると行末までが「値」になってコメントを飲み込む。**
  **信じない側に倒すと向きは偽陽性**（在るのに「無い」）——**倒れてよいのはこちら。**
- **収録した回帰テストを、CI が引数なしで（全部を）回しているか**（#687。`full_runs`）——狭める口（`--part` など。#494）を
  CI のステップに書くと、`run:` には在るので上の検査は「走っている」と数えるが、走るのは一部だけである。
  **全部に数えないもの**: 引数が 1 つでもある行・次の行へ折り返した値（**空行を挟んでも**。#752）・
  **`run:` から名前までのあいだに `名前=` の字句がある行**（環境変数で狭める形——`PART=scan python3 …`・`export PART=scan && …`。#750）。
  **深い字下げのコメントの行は続きと読まない**（#753）。**例外はシャード**（#1475）——名前の後ろが `--shard K/N` だけの行が、同じ N で K=1..N を全部覆えば全部に数える。
  詳細は `full_runs` の docstring を正とする。
- **収録したスクリプトの生きた `run:` が、GitHub が無条件に走らせる位置に 1 つはあるか**（#931。`gated_runs`）——
  `jobs:` の下のジョブの `steps:` の下にあり、そのジョブが**ジョブ単位の `if:`・`needs:`** を持たず（`steps:` の後ろに書いても）、
  鍵が重なっていないこと。**ジョブを SKIPPED にしても `run:` の行は残るので、上の検査は緑のままで、`merge-pr.py` は SKIPPED を通過と読む**
  （#930 の `/code-review` が複製で示した）。**ジョブの見出しの字下げを崩した形**（深くして前のジョブの鍵になる・浅くして `jobs:` の外に出る）も赤にする。
  **「そもそも無い」「コメントアウト」とは別の行で、理由（ジョブの `if:`・`needs:`・`steps:` の外・ジョブの外・鍵の重なり）を名指しする。**
  **コンパクトな列**（`steps:` と同じ字下げの `- run:`）も `steps:` の下と読む（#944。#931 では偽の赤だった）。
  **例外は決まった形の skip だけ**（#1785）——`needs: changes` と `if: needs.changes.outputs.skip != 'true'` の組を持つジョブは、同じ `jobs:` の下に
  無条件の `changes` ジョブが `scripts/ci-changes.py` を走らせていれば無条件に数える（差分の分類器の出力だけで飛ぶ。規則の原本は `ci-changes.py` の docstring）。
  形の読み方は `classified_skip` の docstring を正とする。
- **収録した回帰テストを、無条件に走るジョブの*同じ `run:` の行*で引数なしで回しているか**（#945。`full_ungated_runs`）——
  上の 2 つ（`full_runs`・`gated_runs`）は別々に見るので、**無条件のジョブでは狭め、全部を回す行は条件つきのジョブにだけ置く形**は
  両方とも緑になる（無条件に全部を回す行は 1 本も無い）。2 つの判定を行の番号で突き合わせて赤にする。上の 2 つで赤になった名前は重ねて出さない。
- **上の無条件の位置の `run:`（回帰テストは無条件・引数なしの `run:`）が、PR と main への push で起動するワークフローにあるか**（#946。`trigger_reasons`・
  `untriggered_runs`）——`on:` を消す・`pull_request` を外す・`paths:` で狭めると、ワークフローごと PR で起動しないのに、`run:` の行もジョブも残るので
  上の検査は全部緑だった。**ファイルごとに `on:` を読み**、起動しないファイルにしか無い名前を、理由（ファイルの名前と `on:` のどこか）を添えて赤にする。
  **読む範囲**: `on:` のイベントに `pull_request` と `push` の両方があること、その下に `branches:` 以外の鍵（`paths:`・`paths-ignore:`・
  `branches-ignore:`・`types:`・`tags:` など）が無いこと、`branches:` があれば `main` を文字どおり含むこと。**値まで読むのは `branches:` だけ**
  ——ほかの鍵は値を読まずに、あれば赤（理由は `trigger_reasons` の docstring）。読む書き方（フロー列・ブロックの列・引用符つきの `"on":` など）も同じ docstring。

守らない:

- **「CI で実際に走った」の証明ではない。** 見ているのは**記述**だけで、
  **ステップの `if:` 条件・`continue-on-error`・ステップ内での失敗握り潰し**は
  見ていない。**言えるのは「走る形で書かれている」まで。** **ジョブ単位の `if:`・`needs:` は見る**（上の #931）が、
  **YAML のアンカー（`&`・`*`・`<<`）・複合の鍵・フロー形式のジョブ・再利用のワークフロー（`uses:` のジョブ）**は行の読み方の外にあり、
  **タブで始まる行・必ず走る `if:`** は偽の赤になる（`gated_runs` の docstring）。
- **コメントの側に `run:` が無い無効化は、コメント側として拾えない。**
  3 つの形がある——**(a)** `# run:` の次の行に `#   python3 scripts/x.py` と割った形、
  **(b)** コメントアウトした `run: |` のブロック、
  **(c)** **行末で殺した形**（`run: echo skip  # python3 scripts/x.py`。
  `run:` が生きている側に残る）。
  **いずれも「そもそも無い」側に出るので赤にはなるが、案内する直し方が
  「ステップを足す」になる**——**`#` を外せば済むのに。**
  **(c) を「コメントアウト」と数えないのは意図的である**——
  **行末の注記に名前が出ているだけの行と、構文で区別できない**
  （上の「行末コメントの中の名前を、生きた名前として数えない」と同じ行の形）。
- **`run: |` `run: >-` のブロック本文で呼ばれたスクリプトは拾わない**（`run:` を含む行だけを見るため）。
  **向きは偽陽性**（在るのに「無い」と言う）で、**黙って素通しする #155 の欠陥とは逆**。
  **該当は現在 0 件。**
- **`full_runs`（引数なしで回しているか。#687）の守らないもの**——
  **`|| true`**（落ちても通る形。「全部を回している」には数えるが、落ちたことは CI に出ない）、
  **`run:` の行の外で置いた環境変数**（ステップ・ジョブの `env:`・前のステップが `$GITHUB_ENV` に書いた値。全部に数える——**黙って素通しする向き**）、
  **`run:` の行の上でも `名前=` の字句を使わずに読み込む形**（`set -a && . ./env && …`・`--env-file`。同じく全部に数える）、
  **引用した値**（`run: "python3 scripts/x.py"`。引数が無くても「狭めた」と誤って赤）、
  **環境変数の判定の偽陽性**（狭めない変数・変数でない字句——`echo a=b && …`・`-X utf8=1`——でも「狭めた」と数える）、
  **#754 で受け入れた 2 つの偽陽性**（`- run:` の次の行に深い字下げの `name:` を書く形・`&&` で終わる行。どちらも全部を回していても
  「狭めた」と誤って赤にする——黙って素通しはしない）、**`run:` の行より浅い継続行**（PyYAML 6.0.3 では YAML として読めなかった）。
  **`full_ungated_runs`（#945）は 2 つの判定を同じ行で重ねたものなので、両方の守らないものをそのまま持つ**——たとえばステップの `env:` で狭めた行は、
  無条件のジョブにあれば「無条件に全部を回している」に数える（黙って素通しする向き）。
- **`on:` の値の中身**（#946）——**鍵の有無と `branches:` の値だけを見る**ので、**GitHub が実際に起動するかは見ていない。**
  外れる向きは**偽の赤**: `types:` に `synchronize` を含めた・`paths:` が全部に当たる・`branches:` を glob（`'**'`）で書いた、などの
  起動する形も赤にする。**フロー形式のマッピング**（`on: {…}`・`push: {branches: [main]}`）・**読めない行**・**タブで字下げした行**・**YAML のアンカー**・
  **重なる鍵**（`on:`・イベント・`branches:`）・**値と子が両方ある `on:`**・**列とマッピングが混ざる `on:`**・**`branches:` の `!` の除外**・
  **`branches:` の下の、値が空の `branches:` の後ろに 1 つの字下げで並ぶ `- <スカラー>` でない行**（継続行・項より深い行など）も
  読まずに赤で、`pull_request_target`・`workflow_call` などほかのイベントは起動に数えない（これも偽の赤の向き）。
  **黙って素通しする向きに残るもの**: **ワークフロー単位の `concurrency:`（`cancel-in-progress`）で run を止める形**。
- **`*.yaml`（拡張子違い）は読まない。**
- **引用された値の中の `\\"` のような退避は解さない**——そこで閉じたと見なすので、
  **`run: "a \\" b # scripts/x.py"` の後半が値ではなくコメントとして切れる。**
  **向きは偽陽性**（在るのに「無い」と言う）なので、**黙って素通しはしない。**
  **素の値の中に引用符が出てくる形**（`run: echo "a # scripts/x.py"`）**は、
  そもそも引用された値として扱わない**——**yaml 自身がそこで切る**ので、
  **名前を「走っている」と数えないのが正しい。**
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import os
import re
import subprocess
import sys
import tempfile
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "scripts"
TARGET = SCRIPTS / "check-all.py"

failures: list[str] = []


def check(name: str, cond: bool) -> None:
    print(f"  {'ok  ' if cond else 'FAIL'} {name}")
    if not cond:
        failures.append(name)


def assert_not_real_repo(root: Path) -> None:
    assert root.resolve() != REAL_REPO, "テストが実リポジトリを対象にしている"
    assert not str(root.resolve()).startswith(str(REAL_REPO) + os.sep), (
        "テストの対象が実リポジトリの内側にある"
    )
    tmp_root = Path(tempfile.gettempdir()).resolve()
    assert root.resolve().is_relative_to(tmp_root), "テストの対象がテンポラリの外にある"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_main(mod, argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    old = sys.argv
    sys.argv = ["check-all.py", *argv]
    try:
        with contextlib.redirect_stdout(buf):
            rc = mod.main()
    finally:
        sys.argv = old
    return rc, buf.getvalue()


# ------------------------------------------------------------- 偽の scripts/
FLAGS = "flags"
# **待ち合わせの時間切れ（秒）は 2 つある**（#687）。
# - `BARRIER_WAIT`——**作業者が複数のとき**。同時に走るはずなので、相手が来ないのは起動の遅れである。
#   **長く取る**——0.5 秒だった頃、負荷 50 の `check-all.py` の中で、変異の前の本体の「--jobs 2 で同時に走る」が
#   時間切れで落ちた（#494 の周）。**相手が来れば即座に抜けるので、通る回の所要時間には効かない。**
# - `BARRIER_SERIAL_WAIT`——**作業者が 1 つのとき**（偽のプールが `SERIAL` の印を置く。`record_pools`）。
#   同時に走らないはずなので、待つのは「印に反して相手が来るか」を見る間だけで、**毎回ここまで待ち切る**
#   （本体の契約 6 と、直列に戻す変異のたび）。2 秒から縮めた値（#434）のまま。
BARRIER_WAIT = 30.0
BARRIER_SERIAL_WAIT = 0.5
SERIAL = "serial"
# 契約 10 の「遅れて落ちる歯止め」が、打ち切られる子の起動を待つ上限（秒）。通る回は印を見て即座に抜ける。
KILLED_WAIT = 0.2
# 契約 11 の「遅く通る回帰テスト」が眠る秒数（#1040）。所要時間がこれ以上と出ることを見る——0 にする変異を捕まえる。
SLOW_OK = 0.3
# **契約 11 の遅い 4 本は、速い 4 本が終わってから眠る**（#1474）——眠りの差（0.15〜0.3 秒）だけで「遅い」を作ると、
# 負荷で速い子の起動が遅れたときに順位が入れ替わる（`check-all.py --no-cache` 2 本の並走で 200 回に 34 回。速い子が 0.5〜1.1 秒になった）。
# - `TIMED`——契約 11 が置く印。中身は、全部を同時に走らせるのに要る作業者の数と、待つ相手（速い 4 本）の名前。
#   **印が無い契約（slow-bad を使う契約 10 など）では待たない。**
# - `WORKERS`——`record_pools` のプールが置く、作業者の数の印。**作業者が全部を同時に走らせる数に足りなければ待たない**
#   ——足りないと遅い 4 本が作業者をふさぎ、速い子が走れずに上限まで待ち切る（`--jobs を無視する` の変異を cpu 4 の機械で回すと、
#   1 回に約 30 秒延びた。#1474 の 1 パス目の Verifier と /code-review）。作業者が 1 つの回（`SERIAL`）もここに入る。
# - `DONE`——速い子が終わりに置く印の頭（`done-<名前>`）。どの契約でも置く（出力は変えない）。
# - `SAW`——遅い子が、待つ相手の印を全部見てから置く印の頭（`saw-<名前>`）。契約 11 はこれで「待った」ことを見る。
# - `TIMED_WAIT`——待ちの上限（秒）。速い子が走らない変異で止まらないため。**`BARRIER_WAIT` と同じ長さに取る**——
#   同時に起きるはずの相手が来ないのは起動の遅れである。5 秒だった版は、重い負荷の下で `--part contract` 30 回に 2 回、
#   `saw-` が置かれずに落ちた（#1474 の周。待ち切ったと推したが、確かめた回では再現しなかった）。
#   相手が来れば即座に抜けるので、通る回の所要時間には効かない。
TIMED = "timed"
WORKERS = "workers"
DONE = "done-"
SAW = "saw-"
TIMED_WAIT = BARRIER_WAIT


def done_mark(name: str) -> str:
    """速い子の終わりに足す行。終わった印 `done-<名前>` を置く（#1474）。"""
    return (f"import pathlib; _d = pathlib.Path('{FLAGS}'); _d.mkdir(exist_ok=True); "
            f"(_d / '{DONE}{name}').touch()\n")


def wait_fast(me: str) -> str:
    """遅い子の頭に置く行（#1474）。印 `timed` があり、作業者（印 `workers`）が `timed` の数以上なら、
    名前の全部の `done-` を待ち、見たら `saw-<me>` を置く。"""
    return (
        "import pathlib, time\n"
        f"_d = pathlib.Path('{FLAGS}')\n"
        f"_t, _w = _d / '{TIMED}', _d / '{WORKERS}'\n"
        "_need, *_names = _t.read_text().split() if _t.exists() else ['0']\n"
        "if _t.exists() and _w.exists() and _w.read_text().isdigit() and int(_w.read_text()) >= int(_need):\n"
        f"    _done = lambda: all((_d / ('{DONE}' + n)).exists() for n in _names)\n"
        f"    _end = time.time() + {TIMED_WAIT}\n"
        "    while not _done() and time.time() < _end:\n"
        "        time.sleep(0.005)\n"
        "    if _done():\n"
        f"        (_d / '{SAW}{me}').touch()\n")
BARRIER = """\
import pathlib, sys, time
d = pathlib.Path("{flags}")
d.mkdir(exist_ok=True)
(d / "{{me}}").touch()
end = time.time() + ({serial_wait} if (d / "{serial}").exists() else {wait})
while not (d / "{{other}}").exists():
    if time.time() > end:
        print("相手が来ない——同時に走っていない")
        sys.exit(1)
    time.sleep(0.02)
""".format(flags=FLAGS, wait=BARRIER_WAIT, serial_wait=BARRIER_SERIAL_WAIT, serial=SERIAL)


def clear_flags(root: Path) -> None:
    assert_not_real_repo(root)
    d = root / FLAGS
    if d.exists():
        for f in d.iterdir():
            f.unlink()


# `OK` / `FAIL` の行の末尾の所要時間（#1040）。名前は最初の語。
TIMED_LINE = re.compile(r"^  (?:OK  |FAIL) (\S+)\s.*?(\d+\.\d) 秒$")
# 集計の上位の行。`  OK  ` などで始まらない（`order` と FAIL の行の数え方に混ざらない）。
TOP_LINE = re.compile(r"^\s+(\d+\.\d) 秒  (\S+?)(（FAIL）)?$")
TOP_HEADER = "所要時間の長い順"
WALL_LINE = re.compile(r"^全体: (\d+\.\d) 秒（壁時計）$", re.M)


def times(out: str) -> dict[str, float]:
    """`OK` / `FAIL` の行から、名前 → 所要秒。時間の欄が無い行は入れない。"""
    got = {}
    for l in out.splitlines():
        m = TIMED_LINE.match(l)
        if m:
            got[m.group(1)] = float(m.group(2))
    return got


def top_entries(out: str) -> list[tuple[float, str, bool]]:
    """集計の上位を (秒, 名前, FAIL か) で、出た順に返す。見出しが無ければ空。"""
    lines = out.splitlines()
    idx = [i for i, l in enumerate(lines) if l.startswith(TOP_HEADER)]
    if len(idx) != 1:
        return []
    got = []
    for l in lines[idx[0] + 1:]:
        m = TOP_LINE.match(l)
        if not m:
            break
        got.append((float(m.group(1)), m.group(2), bool(m.group(3))))
    return got


def order(out: str) -> list[str]:
    """OK/FAIL/SKIP の行に出た名前を、出た順に返す。"""
    return [l.split()[1] for l in out.splitlines()
            if l.startswith(("  OK  ", "  FAIL", "  SKIP"))]


def build_fake(root: Path) -> Path:
    """偽の scripts/ を作り、そこに置いた check-all.py のパスを返す。"""
    assert_not_real_repo(root)
    scripts = root / "scripts"
    scripts.mkdir(parents=True)
    # **宣言の先頭を遅らせる。** 終わった順に出す本体だと、後ろの行が先に出る（契約 1 の順序）。
    # 速い 4 本は終わりに `done-<名前>` の印を置く（#1474。契約 11 の遅い子が待つ相手）。
    (scripts / "ok-a.py").write_text("import time; time.sleep(0.05); print('a ok')\n" + done_mark("ok-a.py"))
    (scripts / "ok-b.py").write_text("print('b ok')\n" + done_mark("ok-b.py"))
    # 回帰テストの側の先頭。**順序を見る契約 1 では、遅延ではなく `hold_head_test` が後に終わらせる**（#437）。
    (scripts / "ok-t.py").write_text("import time; time.sleep(0.05); print('t ok')\n" + done_mark("ok-t.py"))
    (scripts / "ok-c.py").write_text("print('c ok')\n" + done_mark("ok-c.py"))
    # 契約 11 の遅く通る 1 本（#1040）。
    # 3 本——並列のとき、1 本ごとの合計が壁時計より丸めの誤差を越えて長くなるように（#1040 の 2 パス目）。
    # **契約 11 では速い 4 本の終わりを待ってから眠る**（#1474。`wait_fast`）。
    for slow in ("slow-ok.py", "slow-ok2.py", "slow-ok3.py"):
        (scripts / slow).write_text(wait_fast(slow) + f"time.sleep({SLOW_OK}); print('slow ok')\n")
    (scripts / "bad.py").write_text("import sys; print('BOOM-GUARD'); sys.exit(1)\n")
    (scripts / "bad-test.py").write_text("import sys; print('BOOM-TEST'); sys.exit(1)\n")
    (scripts / "needs-base.py").write_text("print('base ok')\n")
    # **#509: 遅れて落ちる歯止めと、シグナルで止まる子。** 打ち切られた子（SIGKILL）は終了コードが負になる。
    # **「遅れて」は時間ではなく印で作る**（#687）——歯止めは、打ち切られる子が起動した印を見てから落ちる。
    # 0.2 秒の眠りだった頃は、契約 10 を回すたびに（本体と変異の数だけ）0.2 秒ずつ足していた。
    # 同時に起動しない（作業者が 1 つの）変異では印が来ないので、`KILLED_WAIT` で待ちを切ってから落ちる。
    # **契約 11（`killed` の印が無い）では、速い 4 本の終わりを待ってから `KILLED_WAIT` 待つ**（#1474。`wait_fast`。契約 10 では待たない）。
    (scripts / "slow-bad.py").write_text(
        wait_fast("slow-bad.py") +
        "import pathlib, sys, time\n"
        f"end = time.time() + {KILLED_WAIT}\n"
        f"while not pathlib.Path('{FLAGS}', 'killed').exists() and time.time() < end:\n"
        "    time.sleep(0.005)\n"
        "print('BOOM-SLOW'); sys.exit(1)\n")
    (scripts / "killed.py").write_text(
        "import os, pathlib, signal\n"
        f"pathlib.Path('{FLAGS}').mkdir(exist_ok=True); pathlib.Path('{FLAGS}', 'killed').touch()\n"
        "print('KILLED', flush=True); os.kill(os.getpid(), signal.SIGKILL)\n")
    # **互いの開始を待ち合わせる 2 本。** 同時に走らなければ、片方が時間切れで落ちる。
    for me, other in (("a", "b"), ("b", "a")):
        (scripts / f"par-{me}.py").write_text(BARRIER.format(me=me, other=other))
    target = scripts / "check-all.py"
    target.write_text(TARGET.read_text())
    return target


def wire(mod, root: Path, *, bad_guard: bool, bad_test: bool) -> None:
    mod.SCRIPTS = root / "scripts"
    mod.GUARDS = [("ok-a.py", [], False), ("ok-c.py", [], False),
                  ("needs-base.py", [], True)]
    mod.TESTS = ["ok-t.py", "ok-b.py"]
    if bad_guard:
        # **ok-c.py より前**に挟む。後ろに通る歯止めが無いと、
        # 契約 2 は「最初の失敗で止める」変異を捕まえられない（実際に一度そうなった）。
        # **#1040 から、この置き場所はその変異を捕まえる唯一の手ではない**——契約 6 の直列の回（落ちた par-a の後の
        # par-b の所要時間）と契約 11（落ちる slow-bad の後ろの ok-c）も捕まえる。だから、ここを後ろに回しても
        # この回帰テストは赤にならない（#151 の機械の当て `mutation-claim` は、#1040 の `check-mutation-claims.py` が
        # 「当てられなかった」と出したので外した）。契約 2 の「後続の歯止めを回す」を判別するために、置き場所はこのまま。
        mod.GUARDS.insert(1, ("bad.py", [], False))
    if bad_test:
        mod.TESTS.append("bad-test.py")


class RecordingPool(ThreadPoolExecutor):
    """本体の `ThreadPoolExecutor` の代わり。作業者の数と、名前ごとの future を覚える。"""

    def __init__(self, max_workers=None, *args, **kwargs):
        super().__init__(max_workers, *args, **kwargs)
        self.workers = max_workers
        self.futures: dict[str, object] = {}

    def submit(self, fn, /, *args, **kwargs):
        fut = super().submit(fn, *args, **kwargs)
        self.futures[args[0]] = fut
        return fut


def record_pools(mod) -> list[RecordingPool]:
    """本体が作るプールを `RecordingPool` に差し替え、作られたものを返すリストを渡す。

    **作業者が 1 つのプールなら、待ち合わせの `SERIAL` の印を置く**（#687）——待ち合わせる子は、印があれば
    `BARRIER_SERIAL_WAIT` だけ、無ければ `BARRIER_WAIT` だけ相手を待つ。印はプールを作った時点で置くので、
    子の起動より前にある。**`clear_flags` の後で本体を走らせる**（前の回の印を持ち越さない）。"""
    pools: list[RecordingPool] = []

    class Pool(RecordingPool):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            pools.append(self)
            flags = Path(mod.SCRIPTS).parent / FLAGS
            assert_not_real_repo(flags)
            flags.mkdir(exist_ok=True)
            (flags / WORKERS).write_text(str(self.workers))  # 契約 11 の遅い子が読む（#1474）
            if self.workers is not None and self.workers < 2:
                (flags / SERIAL).touch()

    mod.ThreadPoolExecutor = Pool
    return pools


def fake_clock(mod, spans: dict[str, float]) -> None:
    """本体の `time.monotonic` を論理時計に差し替え、`run` が 1 本終わるたびに `spans[名前]` だけ進める（#1526）。

    **所要時間を壁時計で比べる表明は、負荷で起動の遅れが揺れると落ちる**——`check-all.py --no-cache` を 3 本並走させた
    `--part contract` 30 回で、契約 6 の「後ろの 1 本は前の 1 本の時間を背負わない」が 4/30 で落ちた（par-a は 0.5 秒待つ側、
    par-b は印を見て即座に通る側なので、起動の遅れの差が 0.5 秒を越すと順位が入れ替わった）。
    **論理時計にすると、報告される所要時間は「`timed` がどこから測ったか」だけで決まる**——子は本物のまま走らせる
    （落ちる・通る・作業者の数は変わらない）。直列で順番待ちを含めて測る変異は、前の本の `spans` を背負って長くなる。
    **`time` の差し替えは `monotonic` だけ**（ほかの属性は本物へ渡す）。"""
    real_time, real_run = mod.time, mod.run
    lock = threading.Lock()
    now = [0.0]

    class Clock:
        def __getattr__(self, name):
            return getattr(real_time, name)

        def monotonic(self) -> float:
            with lock:
                return now[0]

    def run(name, args, *rest, **kw):
        res = real_run(name, args, *rest, **kw)
        with lock:
            now[0] += spans.get(name, 0.0)
        return res

    mod.time = Clock()
    mod.run = run


TESTS_HEADER = "=== 回帰テスト ==="
# **同期が成り立たないとき（本体の形が変わった・作業者が 1 つ）に、待ちを打ち切る秒数。**
# 打ち切っても本体の出力は変わらない——**順序を壊す変異を捕まえる確かさが、時間の競争に戻るだけ。**
HOLD_LIMIT = 5.0


def main_waits(ident: int) -> bool:
    """スレッド `ident` が `threading` の `wait`（`Future.result`・`as_completed` の中）で止まっているか。"""
    frame = sys._current_frames().get(ident)
    return (frame is not None and frame.f_code.co_name == "wait"
            and frame.f_code.co_filename.endswith("threading.py"))


def hold_head_test(mod, pools: list[RecordingPool], head: str, after: str) -> None:
    """回帰テストの先頭 `head` の結果を、次の 3 つが揃うまで返さない（#437）。

    1. `after` の future が終わっている
    2. 本体が回帰テストの見出しを出した（歯止めの結果を待ち終えた）
    3. 本体のスレッドが待ちに入った

    **終わった順に出す変異（`as_completed`）は、歯止めを待ち終えてから回帰テストに入る。**
    **そこで回帰テストが 2 本とも終わっていると、終わった順ではなく集合の順に出て、宣言順と偶然揃う**
    ——先頭を遅い試料（0.3 秒）にしても、`test-check-all.py` を同時に 30 本 × 3 回走らせると 90 回中 6 回
    取りこぼした（歯止めの起動の遅れが、試料の遅延に勝つ）。**時間で競わず、同期で決める**:
    待ちに入った時点で `head` はまだ終わっておらず、`after` は終わっているので、
    `as_completed` は必ず `after` を先に出す。宣言順に待つ本体は `head` を待つので、宣言順のまま出る。
    """
    ident = threading.get_ident()
    real_run = mod.run

    def run(name: str, args: list[str]) -> tuple[bool, str]:
        res = real_run(name, args)
        # **作業者が 1 つなら `after` は `head` の後ろに並ぶ**——待つと詰まるので待たない
        # （そのとき終わった順は宣言順と同じで、順序を壊す変異はもともと判別できない）。
        if name != head or not pools or (pools[0].workers or 0) < 2:
            return res
        end = time.monotonic() + HOLD_LIMIT
        while time.monotonic() < end:
            fut = pools[0].futures.get(after)
            # **`redirect_stdout` は `sys.stdout` を差し替えるので、作業者のスレッドからも本体の出力が見える。**
            out = getattr(sys.stdout, "getvalue", lambda: "")()
            if fut is not None and fut.done() and TESTS_HEADER in out and main_waits(ident):
                break
            time.sleep(0.005)
        return res

    mod.run = run


# ------------------------------------------------------------------- 契約
# **本体を壊したときに、少なくとも 1 つが破れなければならない。**
def contract_steps(target: Path, root: Path, tag: str):
    """契約を 1 つずつ `(名前, 通ったか)` で出す（#1560）。**段は前から順に回り、出した後に次の段を回す**——
    変異の観測（`run_mutants`）は最初に破れた表明で止める。本体そのままの契約（`contract`）は全部を回す。"""

    # 1) 全部通る。base は解決できない → base を要する 1 本は SKIP。
    mod = load(target, f"{tag}_pass")
    wire(mod, root, bad_guard=False, bad_test=False)
    hold_head_test(mod, record_pools(mod), "ok-t.py", after="ok-b.py")
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz"])
    yield from [
        ("全部通れば rc=0", rc == 0),
        ("飛ばしたものを数えて出す", "飛ばし 1" in out),
        ("飛ばしたことを黙らない", "飛ばしたものは回していない" in out),
        ("SKIP でも残りは回る", "OK   ok-b.py" in out),
        # **歯止めの先頭（ok-a.py）は遅く終わり**（build_fake）、**回帰テストの先頭（ok-t.py）は
        # ok-b.py より後に終わる**（hold_head_test）ので、終わった順に出すと崩れる。
        ("出力は宣言順",
         order(out) == ["ok-a.py", "ok-c.py", "needs-base.py", "ok-t.py", "ok-b.py"]),
    ]

    # 2) 歯止めだけが落ちる
    mod = load(target, f"{tag}_badguard")
    wire(mod, root, bad_guard=True, bad_test=False)
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz"])
    yield from [
        ("歯止めが落ちたら rc=1", rc == 1),
        ("歯止めの失敗を名指しする", "落ちたもの: bad.py" in out),
        ("歯止めが落ちても後続の歯止めを回す", "OK   ok-c.py" in out),
        ("歯止めが落ちても回帰テストを回す", "OK   ok-b.py" in out),
        ("歯止めの失敗の出力を見せる", "BOOM-GUARD" in out),
    ]

    # 3) 回帰テストだけが落ちる（歯止めとは別の経路で数えている）
    mod = load(target, f"{tag}_badtest")
    wire(mod, root, bad_guard=False, bad_test=True)
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz"])
    yield from [
        ("回帰テストが落ちたら rc=1", rc == 1),
        ("回帰テストの失敗を名指しする", "落ちたもの: bad-test.py" in out),
        ("回帰テストの失敗の出力を見せる", "BOOM-TEST" in out),
        ("回帰テストの失敗を 1 件と数える", "失敗 1" in out),
    ]

    # 4) --guards-only は回帰テストを飛ばし、そのことを出す
    mod = load(target, f"{tag}_guardsonly")
    wire(mod, root, bad_guard=False, bad_test=False)
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--guards-only"])
    yield from [
        ("--guards-only で回帰テストを回さない", "OK   ok-b.py" not in out),
        ("--guards-only でも飛ばしたことを出す", "飛ばしたものは回していない" in out),
    ]

    # 5) --jobs 2 なら同時に走る（待ち合わせる 2 本が両方通る）
    mod = load(target, f"{tag}_par")
    mod.SCRIPTS = root / "scripts"
    mod.GUARDS = [("par-a.py", [], False), ("par-b.py", [], False)]
    mod.TESTS = []
    record_pools(mod)  # 作業者が 1 つになる変異（直列に戻す）は、待ち合わせを短く切る（#687）
    clear_flags(root)
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", "2"])
    yield ("--jobs 2 で同時に走る", rc == 0)

    # 6) --jobs 1 なら同時に走らない（待ち合わせる 2 本の先の 1 本が、相手を待って時間切れで落ちる）
    #    **区間の重なりでは見ない**（#431）——**0.1 秒の区間は起動の遅れに負ける。**
    #    `test-check-all.py` を同時に 30 本 × 2 回走らせると、60 回中 7 回、2 本が同時に起動しても
    #    区間が重ならず、「--jobs を無視する」変異を取りこぼした（`check-all.py` の中でも 1 回踏んだ）。
    #    **待ち合わせは相手を待つ**ので、同時に起動していれば、遅れても出会う。
    #    **ただし待ち合わせは「同時に走る」側を時間に依らずには示せない**——相手の起動が待ちの上限より
    #    遅れると、同時に投げても時間切れで落ちる。上限が 0.5 秒だった頃、30 本 × 3 回で 90 回中 2 回、「--jobs を無視する」変異を
    #    取りこぼした（#437）。**だから作業者の数も見る**——時間に依らない。
    #    **いまは上限を作業者の数で分ける**（#687。`BARRIER` の上）——本体（作業者 1）は印を見て `BARRIER_SERIAL_WAIT` で切り、
    #    「--jobs を無視する」変異（作業者 2 以上）は `BARRIER_WAIT` まで待つので、相手の起動の遅れでは取りこぼさない。
    mod = load(target, f"{tag}_ser")
    mod.SCRIPTS = root / "scripts"
    mod.GUARDS = [("par-a.py", [], False), ("par-b.py", [], False)]
    mod.TESTS = []
    pools = record_pools(mod)
    clear_flags(root)
    fake_clock(mod, {"par-a.py": 10.0, "par-b.py": 1.0})  # 所要時間は論理時計で見る（#1526。負荷で起動の遅れが揺れても動かない）
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", "1"])
    yield ("--jobs 1 で同時に走らない", rc != 0 and "相手が来ない" in out)
    yield ("--jobs 1 で作業者を 1 つにする", [p.workers for p in pools] == [1])
    # **順番待ちを測らない**（#1040）——直列では par-a が相手を待って時間切れで落ちてから par-b が起き、par-b は印を見て即座に通る。
    # 投げた時点から測ると、par-b が par-a の時間を背負って長くなる。
    # **壁時計では比べない**（#1526）——論理時計で、par-a は 10 秒・par-b は 1 秒と進める。背負えば par-b は 11 秒になる。
    t = times(out)
    yield ("--jobs 1 で後ろの 1 本は前の 1 本の時間を背負わない（#1040）",
           {"par-a.py", "par-b.py"} <= set(t) and t["par-a.py"] == 10.0 and t["par-b.py"] == 1.0)

    # 7) 既定（--jobs を渡さない）でも同時に走る——既定が直列なら速くならない。
    #    **区間の重なりではなく待ち合わせで見る**——重なりは起動の遅れに負けるが、
    #    待ち合わせは時間切れまで待つので、負荷の高いとき（check-all.py の中）でも揺れない。
    #    **CPU が 1 つの機械では既定が 1 なので、この表明は成り立たない**（そのときは見ない）。
    if (os.cpu_count() or 1) > 1:
        mod = load(target, f"{tag}_default")
        mod.SCRIPTS = root / "scripts"
        mod.GUARDS = [("par-a.py", [], False), ("par-b.py", [], False)]
        mod.TESTS = []
        record_pools(mod)  # 既定を直列にする変異は、待ち合わせを短く切る（#687）
        clear_flags(root)
        rc, out = run_main(mod, ["--base", "no-such-ref-xyz"])
        yield ("既定で同時に走る", rc == 0)

    # 8) --jobs 0 は回さずに断る（argparse の誤り＝終了コード 2）
    mod = load(target, f"{tag}_zero")
    wire(mod, root, bad_guard=False, bad_test=False)
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", "0"])
        refused = False
    except SystemExit as exc:
        refused = exc.code == 2
    except Exception:  # noqa: BLE001 — 断らずに別の形で落ちたら、それも失格
        refused = False
    yield ("--jobs 0 を断る", refused)

    # 9) 入れ子の並列を絞る（#460）——`check-mutation-claims.py` に、親より少ない `--jobs` を渡す。
    #    **実物の `GUARDS` のまま、起動の引数だけを記録する**（`run` を差し替えるので何も走らない）。
    #    **値そのものは見ない**——見るのは「渡すこと」「親が 1 なら 1」「親が 2 以上なら親より少ない」。
    #    **回帰テストのうち変異を同時に当てる 13 本にも渡す**（#748・#749・#1021・#1049・#1051・#1050・#1052・#1361・#1555・#2179 の 4 本）——実物の `TESTS` のまま、渡さないものには何も足さない。
    recorded: dict[tuple[str, ...], list[tuple[str, list[str]]]] = {}
    outputs: dict[tuple[str, ...], str] = {}

    def nested_args(jobs: str, script: str = "check-mutation-claims.py", *extra: str) -> list[list[str]]:
        key = (jobs, *extra)
        if key not in recorded:  # 引数の組ごとに 1 回だけ回し、記録を名前で引く
            mod = load(target, f"{tag}_nested{'_'.join(key).replace('-', '')}")
            calls: list[tuple[str, list[str]]] = []
            mod.run = lambda name, args: (calls.append((name, list(args))), (True, ""))[1]
            _, outputs[key] = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", jobs, *extra])
            recorded[key] = calls
        return [args for name, args in recorded[key] if name == script]

    def inner(args: list[list[str]]) -> int | None:
        if len(args) != 1 or args[0][:-1] != ["--jobs"] or not args[0][-1].isdigit():
            return None
        return int(args[0][-1])

    one, four = inner(nested_args("1")), inner(nested_args("4"))
    yield ("--jobs 1 なら入れ子も --jobs 1", one == 1)
    yield ("--jobs 4 なら入れ子は 1 以上 4 未満", four is not None and 1 <= four < 4)
    nested_tests = ("test-check-unattended-env.py", "test-ledger.py", "test-check-deps-declared.py",
                    "test-check-spec-writeback.py", "test-run-serial.py", "test-parallel-stop.py", "test-outer-loop.py",
                    "test-scaffold.py", "test-build-proposal.py", "test-autopilot-start.py", "test-cruise-start.py", "test-tlc-cache.py",
                    "test-readiness.py")
    yield ("--jobs 1 なら変異を同時に当てる回帰テストにも --jobs 1（#749）",
           all(inner(nested_args("1", t)) == 1 for t in nested_tests))
    yield ("--jobs 4 なら変異を同時に当てる回帰テストは 1 以上 4 未満（#749）",
           all(1 <= (inner(nested_args("4", t)) or 0) < 4 for t in nested_tests))
    # **`TESTS` から `NESTED` と間引くテスト（#1556）を除いた全部を見る**（#749 の 2 パス目）——1 本だけでは、ほかのテストに渡す変異が素通りする
    thinned_tests = ("test-autopilot-loop.py", "test-line-effects.py")  # 本体の `THINNED` の写し——宣言の側は下の収録の確かめが見る
    others = [t for t in load(target, f"{tag}_tests").TESTS if t not in nested_tests and t not in thinned_tests]
    yield ("--jobs を受けない回帰テストには何も渡さない（#749）",
           bool(others) and all(nested_args("1", t) == [[]] for t in others))
    # 13) 変異の間引き（#1556）——既定では間引くテストに `--shard 1/4` だけを渡し、`--all-mutants` では何も渡さない。
    #     ほかの回帰テストの引数は `--all-mutants` でも変わらない（入れ子は `--jobs` だけ、ほかは無し）。
    # **`--jobs` の 1 と 2 以上の両方で見る**（#1556 の 2 パス目の /code-review——`--jobs 1` だけでは、並列のときだけ間引かない変異が契約を通った）。
    yield ("既定では間引くテストに --shard 1/4 だけを渡す（--jobs 1 と 4。#1556）",
           all(nested_args(j, t) == [["--shard", "1/4"]] for j in ("1", "4") for t in thinned_tests))
    yield ("--all-mutants では間引くテストに何も渡さない（--jobs 1 と 4。#1556）",
           all(nested_args(j, t, "--all-mutants") == [[]] for j in ("1", "4") for t in thinned_tests))
    yield ("--all-mutants でも、ほかの回帰テストの引数は変わらない（#1556）",
           all(nested_args("1", t, "--all-mutants") == nested_args("1", t) for t in [*others, *nested_tests]))
    thin_names = ", ".join(t for t in load(target, f"{tag}_thin").TESTS if t in thinned_tests)  # 出すのは `TESTS` の順
    yield ("間引いた回は、間引くテストを見出しに出す（#1556）",
           f"変異を間引く: {thin_names} に --shard 1/4（#1556）" in outputs[("1",)])
    yield ("間引いた回は、手元の緑が変異の全部でないことと全部を回す口を集計に出す（#1556）",
           f"変異を間引いた: {thin_names} は変異をシャード 1/4 に間引いた" in outputs[("1",)]
           and "**手元の緑は変異の全部ではない**" in outputs[("1",)] and "`--all-mutants`" in outputs[("1",)]
           and "全部は PR 側の CI が全シャードで回す" in outputs[("1",)])
    nested_args("1", "check-mutation-claims.py", "--guards-only")
    yield ("--all-mutants と --guards-only の回は、間引いたと言わない（#1556）",
           all("変異を間引" not in outputs[k] for k in (("1", "--all-mutants"), ("1", "--guards-only"))))

    # 10) 並列で、遅れて落ちる子とシグナルで止まった子（打ち切り）を、表示と集計の両方で失敗に数える（#509）。
    #     **FAIL の行の数と「失敗 N」が一致する**ことを見る——表示と集計が別の経路で決まると、ここが割れる。
    mod = load(target, f"{tag}_killed")
    mod.SCRIPTS = root / "scripts"
    mod.GUARDS = [("slow-bad.py", [], False), ("ok-c.py", [], False)]
    mod.TESTS = ["killed.py", "ok-b.py"]
    clear_flags(root)
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", "4"])
    fail_lines = [l for l in out.splitlines() if l.startswith("  FAIL")]
    yield from [
        ("打ち切られた子（SIGKILL）を失敗に数える", "  FAIL killed.py" in out),
        ("遅れて落ちた子と打ち切られた子で rc=1", rc == 1),
        ("FAIL の行の数と「失敗 N」が一致する（#509）",
         len(fail_lines) == 2 and "（失敗 2 /" in out),
        ("打ち切られた子も名指しする", "落ちたもの: slow-bad.py, killed.py" in out),
    ]

    # 11) 所要時間（#1040）。遅く通る回帰テスト（slow-ok）と遅れて落ちる歯止め（slow-bad。印が無いので KILLED_WAIT 待つ）を含む 8 本と SKIP 1 本。
    #     **遅い 4 本は、速い 4 本（ok-*）が終わった印を見てから眠る**（#1474。`wait_fast`）——眠りの差だけでは、負荷で速い子の起動が遅れると順位が入れ替わった。
    #     **上位の本数（TOP）より多く回す**——本数を絞らない変異を捕まえるため。
    #     **遅く通る回帰テストは 3 本で、全部を同時に起こす（--jobs 8）**——合計と壁時計の差を、丸めの誤差より大きくする（下の合計の表明）。
    mod = load(target, f"{tag}_timed")
    mod.SCRIPTS = root / "scripts"
    mod.GUARDS = [("ok-a.py", [], False), ("slow-bad.py", [], False), ("ok-c.py", [], False),
                  ("needs-base.py", [], True)]
    mod.TESTS = ["slow-ok.py", "slow-ok2.py", "slow-ok3.py", "ok-t.py", "ok-b.py"]
    top_n = load(TARGET, f"{tag}_topn").TOP  # 本数は本体の宣言を正とする（変異の側の値ではなく）
    clear_flags(root)  # 契約 10 が置いた killed の印を消す——残っていると slow-bad が待たずに落ちる
    # **遅い 4 本に、速い 4 本の終わりを待たせる**（#1474）——待つ相手は宣言から引く（手で写さない）。
    # 作業者が 8 本を同時に走らせる数に足りない変異（直列に戻す・cpu の少ない機械での `--jobs を無視する`）は、
    # `record_pools` が置く作業者の数の印で待たない。
    record_pools(mod)
    # **壁時計から git の起動を外す**（#1526。**仮説に基づく対策で、効いたとは確かめていない**——直す前の版で 612 は今回の負荷では再現しなかった）。
    # `base_resolves` は本体の `git rev-parse` で、負荷の下で遅れれば壁時計だけを長くし、下の「全体は壁時計で、1 本ごとの合計ではない」の余裕を食いうる。
    # この契約の base は解決できない参照なので、偽は偽を返す。**`base_resolves` そのものは契約 1 と「base が解決できれば飛ばさない」が見る**。
    mod.base_resolves = lambda ref: False
    slow = [n for n, *_ in mod.GUARDS if n.startswith("slow-")] + [n for n in mod.TESTS if n.startswith("slow-")]
    fast = [n for n, *_ in mod.GUARDS if n.startswith("ok-")] + [n for n in mod.TESTS if n.startswith("ok-")]
    flags = root / FLAGS
    flags.mkdir(exist_ok=True)
    (flags / TIMED).write_text(" ".join([str(len(fast) + len(slow)), *fast]))
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", "8"])
    saw = sorted(n for n in slow if (flags / f"{SAW}{n}").exists())
    (flags / TIMED).unlink()  # 後ろの契約（12）と次の回に持ち越さない
    status = [l for l in out.splitlines() if l.startswith(("  OK  ", "  FAIL"))]
    t = times(out)
    top = top_entries(out)
    wall = WALL_LINE.search(out)
    yield from [
        # **遅い 4 本が速い 4 本の終わりを見てから眠った**（#1474）——待ちを外すと、負荷が無くてもここで赤になる。
        ("遅い 4 本は速い 4 本が終わってから眠る（#1474）",
         len(slow) == 4 and len(fast) == 4 and saw == sorted(slow)),
        ("OK と FAIL の全部の行に所要時間が出る（#1040）",
         len(status) == 8 and len(t) == 8 and all(TIMED_LINE.match(l) for l in status)),
        ("FAIL の行にも所要時間が出る（#1040）", "slow-bad.py" in t),
        ("SKIP の行には所要時間を出さない（#1040）",
         any(l.startswith("  SKIP needs-base.py") and "秒" not in l for l in out.splitlines())),
        ("所要時間はその 1 本の壁時計（眠った秒以上。#1040）", t.get("slow-ok.py", 0.0) >= SLOW_OK),
        ("上位は TOP 本（回したのが多いとき。#1040）", top_n == 5 and len(top) == top_n),
        ("上位は長い順（#1040）", bool(top) and [x[0] for x in top] == sorted((x[0] for x in top), reverse=True)),
        ("上位の先頭は行の最大と一致（#1040）", bool(top) and bool(t) and top[0][0] == max(t.values())),
        ("上位の値は行の値と一致（#1040）", bool(top) and all(t.get(n) == v for v, n, _ in top)),
        ("上位に遅い歯止め（FAIL）と遅い回帰テストが入る（#1040）",
         {"slow-ok.py", "slow-bad.py"} <= {n for _, n, _ in top}
         and all(f == (n == "slow-bad.py") for _, n, f in top)),
        ("全体の壁時計が出て、1 本の最大以上（#1040）",
         wall is not None and bool(t) and float(wall.group(1)) >= max(t.values())),
        # **並列（--jobs 8）なので、壁時計は 1 本ごとの合計より短い**——合計を全体と称する変異を捕まえる（#1040 の 1 パス目）。
        # 合計は遅い 4 本（速い 4 本の終わりまでの待ちに SLOW_OK × 3 と KILLED_WAIT を足したもの。#1474）と 8 本ぶんの起動を足したもの、
        # 壁時計はほぼ最も遅い 1 本と base の解決。
        # **丸めの誤差ぶんの余裕を取る**（#1040 の 2 パス目）——行の値は 0.1 秒に丸めるので、行の合計は本当の合計より最大 0.05 × 本数だけ大きい。
        # 余裕なしの `<` では、負荷の下で軽い本が 0.1 に切り上がり、合計を全体と称する変異が 4 回に 1 回ほど素通りした（/code-review の実測）。
        ("全体は壁時計で、1 本ごとの合計ではない（並列。#1040）",
         wall is not None and bool(t) and float(wall.group(1)) + 0.05 * (len(t) + 1) < sum(t.values())),
        ("所要時間を出しても判定は変わらない（rc=1・失敗 1・飛ばし 1。#1040）",
         rc == 1 and "（失敗 1 / 飛ばし 1）" in out and "落ちたもの: slow-bad.py" in out),
    ]

    # 12) 回した本が TOP より少なく、SKIP がある回（#1040 の 1 パス目）。契約 11 は回した本が TOP より多いので、
    #     0.0 秒の SKIP を上位に足す変異も、見出しの本数を TOP に固定する変異も、見えないところに隠れて通った。
    mod = load(target, f"{tag}_fewtimed")
    mod.SCRIPTS = root / "scripts"
    mod.GUARDS = [("ok-c.py", [], False), ("needs-base.py", [], True)]
    mod.TESTS = ["ok-b.py"]
    rc, out = run_main(mod, ["--base", "no-such-ref-xyz", "--jobs", "2"])
    t = times(out)
    top = top_entries(out)
    yield from [
        ("回した本が TOP より少なければ、見出しはその本数（#1040）", "所要時間の長い順（上位 2 本）:" in out),
        ("上位は回した本だけで、SKIP を入れない（#1040）",
         sorted(n for _, n, _ in top) == ["ok-b.py", "ok-c.py"] and set(t) == {"ok-b.py", "ok-c.py"}),
        ("SKIP があっても判定は変わらない（rc=0・飛ばし 1。#1040）", rc == 0 and "（失敗 0 / 飛ばし 1）" in out),
    ]


def contract(target: Path, root: Path, tag: str) -> list[tuple[str, bool]]:
    """契約を全部回して並べる（本体そのまま——全部通らなければならない）。"""
    return list(contract_steps(target, root, tag))


def contract_with_base(target: Path, root: Path, tag: str) -> list[tuple[str, bool]]:
    """base が解決できるなら、base を要する検査も回る。"""
    mod = load(target, f"{tag}_base")
    wire(mod, root, bad_guard=False, bad_test=False)
    rc, out = run_main(mod, ["--base", "HEAD"])
    return [
        ("base が解決できれば飛ばさない", "飛ばし 0" in out),
        ("base を要する検査が回る", "OK   needs-base.py" in out),
        ("base ありでも全部通れば rc=0", rc == 0),
    ]


# ---------------------------------------------------------------- 収録漏れ
def load_target():
    """`check-all.py` をモジュールとして読む。**宣言そのものを見るため。**"""
    spec = importlib.util.spec_from_file_location("check_all_target", TARGET)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_registry_covers_every_script() -> None:
    """実リポジトリを読む。`scripts/` に検査を足して登録し忘れたら落とす。"""
    src = TARGET.read_text()
    guards = sorted(
        p.name for p in SCRIPTS.glob("check-*.py") if p.name != "check-all.py"
    ) + ["skill-metrics.py"]
    tests = sorted(
        p.name for p in SCRIPTS.glob("test-*.py") if p.name != "test-check-all.py"
    )
    missing_g = [n for n in guards if f'"{n}"' not in src]
    missing_t = [n for n in tests if f'"{n}"' not in src]
    check(f"歯止めを全部収録している（{len(guards)} 本）", not missing_g)
    if missing_g:
        print(f"       収録漏れ: {missing_g}")
    check(f"回帰テストを全部収録している（{len(tests)} 本）", not missing_t)
    if missing_t:
        print(f"       収録漏れ: {missing_t}")


# ------------------------------------------------------ yaml のコメント判別
NAME_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py)")


# **値の先頭に立つ引用符**——行頭（空白を除く）か、`- ` の後ろか、`key: ` の後ろ。
VALUE_QUOTE_RE = re.compile(r"""\s*(?:-\s+)?(?:[^\s:#]+:\s+)?(["'])""")


def quoted_span(line: str) -> tuple[int, int] | None:
    """**値の先頭に立つ引用符**が張る範囲 `(開き, 閉じ)` を返す。無ければ `None`。

    **引用符を、行のどこにあっても数えてはならない**——**パリティが途中で反転する。**
    `run: echo skip --sep=", "  # python3 scripts/x.py` では、**`=` の後ろの `"` は開かず、
    空白の後ろの閉じ `"` のほうが「開き」と読まれて**、そこから行末までが「値」になり、
    **コメントが丸ごと「生きている」側に入った**（**偽陰性**。#155 と同じ向き）。
    **`/code-review` の 2 パス目が、実物の `plugins.yml` で rc=0 のままになることを示した**
    ——**1 パス目の修正（語の先頭でだけ開く）では届いていなかった。**

    **同じ行の中で閉じない引用符は信じない**（`None` を返す）。
    **信じると、そこから行末までが「値」になってコメントを飲み込む。**
    **返さなければ `#` の規則がそのまま働き、向きは偽陽性**（在るのに「無い」と言う）
    ——**宣言どおり、倒れてよいのはこちら側である。**
    """
    m = VALUE_QUOTE_RE.match(line)
    if not m:
        return None
    open_i = m.end() - 1
    close_i = line.find(m.group(1), open_i + 1)
    if close_i == -1:
        return None
    return open_i, close_i


def comment_at(line: str, start: int) -> int:
    """`#` が**コメントを始める**位置を `start` 以降から探す。無ければ `-1`。

    **`#` がコメントを始めるのは、行頭か、直前が空白のときだけ**（`a#b` は値の一部）。
    """
    for i in range(start, len(line)):
        if line[i] == "#" and (i == 0 or line[i - 1] in " \t"):
            return i
    return -1


def split_comment(line: str) -> tuple[str, str]:
    """yaml の 1 行を「生きている部分」と「コメントの部分」に割る。

    **引用された値の中の `#` はコメントではない**——そこで切ると、**後ろに書かれた
    スクリプト名が落ちて「CI に無い」と誤報する**（偽陽性）。
    **見るのは「値の先頭に立ち、同じ行で閉じた引用符」だけ**で、
    **それ以外の引用符は 1 つも数えない**（`quoted_span` の docstring が理由を持つ）。
    """
    span = quoted_span(line)
    start = 0
    while True:
        i = comment_at(line, start)
        if i == -1:
            return line, ""
        if span and span[0] < i < span[1]:
            start = span[1] + 1  # 引用された値の中——その先を探す
            continue
        return line[:i], line[i:]


def scan_ci_runs(ci: str) -> tuple[set[str], set[str]]:
    """CI の yaml から `run:` に現れるスクリプト名を拾い、**2 つに分けて**返す。

    返すのは `(生きている, コメントアウトされている)`。**分けるのが要点**で、
    「**そもそも無い**」と「**コメントアウトされている**」は**直し方が違う**
    ——前者はステップを足す、後者は `#` を外す。**どちらも「CI では走らない」。**

    **`run:` を含む行だけを見る**のは元のままで（`- name:` のラベルに名前が出ているだけの
    行を数えないため）、**判定をその行の*生きている部分*に限る**のが #155 の修正である。
    """
    live: set[str] = set()
    commented: set[str] = set()
    for raw in ci.split("\n"):
        code, comment = split_comment(raw)
        if "run:" in code:
            live |= set(NAME_RE.findall(code))
        if "run:" in comment:
            commented |= set(NAME_RE.findall(comment))
    return live, commented


# **引数を付けずに呼んでいる**——名前の後ろが行末か、シェルのつなぎ（`&&`・`||`・`;`・`|`）だけ。
FULL_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py)(?=\s*(?:$|&&|\|\||;|\|))")
# **環境変数を置いて狭める**——`run:` から名前までのあいだに `名前=` の字句がある（#750）。前置き（`PART=scan python3 …`・
# `env PART=scan …`）も、前のコマンドで書き出す形（`export PART=scan && python3 …`）も当たる。
ENV_RE = re.compile(r"(?:^|\s)[A-Za-z_][A-Za-z0-9_]*=")
# **シャードで分けて全部を回す行**（#1475）——名前の後ろが `--shard K/N` だけ。同じ名前の行が K=1..N を全部覆えば全部に数える（`covered_shards`）。
SHARD_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py) --shard ([1-9][0-9]*)/([1-9][0-9]*)(?=\s*(?:$|&&|\|\||;|\|))")


def full_runs(ci: str) -> set[str]:
    """CI の yaml の**生きている** `run:` の行で、**引数を付けずに**呼んでいるスクリプト名（#687）。

    **回帰テストは引数なしで回さなければ全部を回したことにならない**——`test-check-all.py --part scan` のような
    狭める口（#494）を CI のステップに書くと、`scan_ci_runs` は「走っている」と数えるが、走るのは一部だけである。
    **歯止め（`GUARDS`）には引数が要るものがある**（`skill-metrics.py --check`・base を渡す 3 本）ので、これは回帰テストにだけ掛ける。
    **全部に数えないもの**（どれも「走っているが、全部ではない」側。向きは偽陽性——黙って素通しはしない）:

    - **引数が 1 つでもある**——中身は見ない。
    - **次の行へ折り返した値**（`run:` の行より深く字下げした継続行。YAML では同じ値の続き）——引数が続くものとして数える
      （#687 の 2 パス目の `/code-review`——継続行に `--part scan` を書くと、行だけを見ていた形は「全部」に数えた）。
      **空行を挟んでも続き**と読む（YAML でも続き。#752）。**深い字下げのコメントの行は続きと読まない**（YAML でもコメント。#753）。
    - **`run:` から名前までのあいだに `名前=` の字句がある**——環境変数で狭める形（`PART=scan python3 scripts/x.py`・`env …`・
      `export PART=scan && …`。#750）。**狭めない変数でも、変数でない字句（`echo a=b && …`・`-X utf8=1`）でも当たる。**

    **例外: シャードで分けて全部を回す形**（#1475）——名前の後ろが `--shard K/N` **だけ**の行（`SHARD_RE`。続きの行・環境変数の読み方は上と同じ）を集め、
    **同じ名前・同じ N の行の K が 1..N をちょうど覆えば**、その名前を全部に数える（`covered_shards`）。覆わないもの——K が欠ける・N の違う行を
    合わせてやっと覆う・K が N より大きい行が混ざる・`--shard` の後ろに別の引数がある——は全部に数えない（向きは今までと同じ偽陽性）。
    **見るのは CI の行が 1..N を書いていることまで**で、テストの側の割り当てが全件をちょうど 1 度ずつ覆うかは、そのテスト自身が見る
    （`test-autopilot-loop.py` の `partition_holes`）。**空白を 2 つ置いた `--shard  1/2` は数えない**（誤って赤）。

    **守らないもの**: `|| true`（落ちても通る）は見ない。**`run:` の行の外で置いた環境変数**——ステップ・ジョブの `env:`・
    前のステップが `$GITHUB_ENV` に書いた値——は見ない（`run:` の行だけを読むので、全部に数える。黙って素通しする向き）。
    **`run:` の行の上でも、`名前=` の字句を使わずに読み込む形**（`set -a && . ./env && …`・`uv run --env-file .env …`）は見ない（全部に数える。同じ向き）。
    **引用した値**（`run: "python3 scripts/x.py"`）は引数が無くても全部に数えない（名前の後ろが閉じ引用符で、`FULL_RE` が当たらない。誤って赤）。**深い字下げの次の行が値の続きでなく別の鍵**（`- run:` の次の行の `name:`）と
    **`&&` で終わる行**（続きを次の行に書く）は、全部を回していても「全部」に数えない（誤って赤——#754 で受け入れた）。
    **`run:` の行より浅い継続行**は見ない（PyYAML 6.0.3 では YAML として読めなかった。GitHub の読み方は確かめていない）。
    **その行がどのジョブにあるかは見ない**——条件つきのジョブ（`if:`・`needs:`）にしか引数なしの行が無くても「全部」に数える。
    **無条件のジョブで全部を回しているかは `full_ungated_runs` が見る**（#945）。
    """
    return set().union(*full_lines(ci).values()) | covered_shards(s for ss in shard_lines(ci).values() for s in ss)


def full_lines(ci: str) -> dict[int, set[str]]:
    """`full_runs` の行ごとの形（#945）——行の番号（`ci.split("\\n")` の 0 始まり）から、その行で引数なしで呼んでいる名前へ。

    判定は `full_runs` の docstring を正とする。`full_ungated_runs` が `gate_records` と同じ行の番号で突き合わせるために分けた。
    """
    full: dict[int, set[str]] = {}
    for i, m in run_matches(ci, FULL_RE):
        full.setdefault(i, set()).add(m.group(1))
    return full


def shard_lines(ci: str) -> dict[int, set[tuple[str, int, int]]]:
    """シャードの行（#1475）——行の番号から、その行で `--shard K/N` だけを付けて呼んでいる `(名前, K, N)` へ。

    読み方（続きの行・環境変数・コメント）は `full_lines` と同じ（`run_matches`）。名前の後ろが `--shard K/N` のほかに何かあれば数えない。
    """
    out: dict[int, set[tuple[str, int, int]]] = {}
    for i, m in run_matches(ci, SHARD_RE):
        out.setdefault(i, set()).add((m.group(1), int(m.group(2)), int(m.group(3))))
    return out


def covered_shards(entries) -> set[str]:
    """`(名前, K, N)` の並びから、**同じ N の K が 1..N をちょうど覆う**名前（#1475）。K が N より大きい行が混ざれば、その N は覆わない。"""
    by: dict[tuple[str, int], set[int]] = {}
    for name, k, n in entries:
        by.setdefault((name, n), set()).add(k)
    return {name for (name, n), ks in by.items() if ks == set(range(1, n + 1))}


def run_matches(ci: str, pattern: re.Pattern):
    """生きている `run:` の行で、`pattern` が当たったところを `(行の番号, 当たり)` で出す——`full_lines`・`shard_lines` の共通の読み方。

    次の行へ折り返した値の行は飛ばし、`run:` から当たりまでのあいだに `名前=` の字句があれば数えない（判定は `full_runs` の docstring を正とする）。
    """
    lines = ci.split("\n")
    for i, raw in enumerate(lines):
        alive, _ = split_comment(raw)
        if "run:" not in alive:
            continue
        indent = len(raw) - len(raw.lstrip())
        nxt = next((l for l in lines[i + 1:] if l.strip()), "")
        if len(nxt) - len(nxt.lstrip()) > indent and not nxt.lstrip().startswith("#"):
            continue  # 次の行に値が続く——その行に引数がありうる
        head = alive.index("run:") + len("run:")
        for m in pattern.finditer(alive.rstrip()):
            if ENV_RE.search(alive[head:m.start()]):
                continue  # 環境変数を置いて狭めている（#750）
            yield i, m


# **鍵の行**——行の頭の `名前:` の後ろが空か空白（`run: x` も `steps:` も当たる。`- name: x` は `-` で始まるので当たらない）。
# **引用符で囲んだ鍵も、コロンの前に空白を置いた鍵も鍵である**（`"if": false`・`if : false` は YAML で `if` の鍵
# ——読まないと無条件と数える偽の緑。#931 の 1・2 パス目）。
KEY_RE = re.compile(r"""(?:"([^"]*)"|'([^']*)'|([^\s:#'"-][^\s:]*))\s*:(?:\s|$)""")
# **列の項の行**——`- ` か、`-` だけの行（#944。コンパクトな列を見分ける）。`-x` や `--` は列の項ではない。
SEQ_RE = re.compile(r"-(?:\s|$)")
# **ジョブを走らなくする、ジョブ単位の鍵**（#931）——値に依らない。
GATE_KEYS = ("if", "needs")


def key_of(text: str) -> str | None:
    """行の頭の鍵の名前（引用符は外す）。鍵の行でなければ `None`。"""
    m = KEY_RE.match(text)
    if not m:
        return None
    return next(g for g in m.groups() if g is not None)


def gated_runs(ci: str) -> tuple[set[str], dict[str, set[str]]]:
    """CI の yaml の**生きている** `run:` の行を、**GitHub が無条件に走らせる位置にあるか**で分ける（#931）。

    返すのは `(無条件, 理由)`——**無条件**は、`jobs:` の下のジョブの `steps:` の下にあり、そのジョブがジョブ単位の
    `if:`・`needs:` を持たず、鍵が重なっていない `run:` の行に現れる名前。**理由**は、そうでない行に現れる名前ごとの理由の集合。
    **ジョブ単位の `if:` を足すとジョブは SKIPPED になり、`merge-pr.py` は SKIPPED を通過と読む**——`run:` の行は残るので
    `scan_ci_runs` は「走っている」と数え、どこも赤にならなかった（#930 の `/code-review`）。

    **例外は決まった形の skip**（#1785）——ジョブ単位の `if:`・`needs:` が `classified_skip` の組で、**同じ `jobs:` の下に分類のジョブ**
    （名前が `changes`・重なった鍵を持たない・`steps:` の下の生きた `run:` で `scripts/ci-changes.py` を走らせ、
    **形が `classifier_shape` のとおり**——鍵の許可リスト（ジョブ単位の `if:`・`needs:` も無い）・`run:` は分類器の 1 本だけで引数も決まった形・
    `outputs:` の子はその step の `skip` の写しの 1 行だけ）があり、**どのファイルにも最上位の `env:`・`defaults:` が無ければ**無条件に数える。組なのに分類のジョブが無ければ、その理由で条件つきに数える。**組を許す理由**: そのジョブが飛ぶのは
    分類器（テストつき・分からない差分は全部回す側）が飛ばしてよいと出したときだけで、条件は出力が空でも走る向き（`!= 'true'`）なので、
    分類のジョブの `outputs:` を崩しても黙って飛ばない。分類のジョブ自身が落ちれば FAILURE が残る（`merge-pr.py` はそこで止まる）。
    **`actions/checkout` 自身の振る舞いは見ない**（`classifier_shape` の docstring）。

    **YAML の読み方**——標準ライブラリだけで、行のインデントを数える:

    - **インデント 0 の行**で区切る。`jobs:` の下だけがジョブで、ほかの最上位の鍵（`on:`・`concurrency:`）の下の `run:` は「ジョブの外」。
      ファイルを繋いだ文字列でも、次のファイルの最上位の鍵で区切れる。
    - **`jobs:` の最初の子のインデントがジョブの見出しの段**、**見出しの最初の子の段がジョブ単位の鍵の段**である。
      見出しの段より浅い行が来たら、そこからは「ジョブの外」（YAML としても読めない形）。
    - **`run:` の行は、その手前で最後に出たジョブ単位の鍵が `steps` のときだけ `steps:` の下にある**——見出しを深くすると、
      そのジョブは前のジョブの鍵になり、その `run:` は `steps` 以外の鍵の下に入る（ジョブごと深くした形）か、
      前のジョブの鍵が重なる（見出しだけ深くした形——`runs-on:`・`steps:` が 2 つになる）。
    - **ジョブ単位の `if:`・`needs:` は `steps:` の後ろに書いても効く**ので、ジョブ全体の鍵を集めてから決める。
    - 空行とコメントだけの行は飛ばす（`split_comment` の生きている部分で決める）。ブロックの本文（`run: |` の下）は鍵の段より深いので、鍵とは読まない。

    - **鍵は引用符で囲んでも、コロンの前に空白を置いても鍵と読む**（`"if": false`・`if : false`。#931 の 1・2 パス目）。
    - **鍵の段と同じ字下げの `- ` で始まる行（コンパクトな列）は、前の鍵の値の続きと読む**（#944）——YAML のブロックの列は親の鍵と
      同じ字下げに置ける（`steps:` の次の行の `- run:`）。鍵を読み直さず、鍵の一覧にも足さない（`needs:` の下の `- plain` を重なりに数えない）。
      **前の鍵が `steps` でなければ `steps:` の外のまま**で、**鍵の段より浅い `- `** は今までどおり鍵の段でない行と読む。

    **守らないもの**: ステップ単位の `if:`（PR 限定の歯止めが正しく使っている）・`continue-on-error`・ジョブの `strategy`・
    ワークフローの `on:`（ファイルごとに `trigger_reasons` が見る——ここは繋いだ文字列を読むので見ない。#946）・
    YAML のアンカー（`&`・`*`・`<<`）・複合の鍵（`? if`）・フロー形式で書いたジョブ（`jobs: {a: …}`）・再利用のワークフロー（`uses:` のジョブ）。
    **偽の赤になる書き方**——**タブで始まる行**は字下げ 0 の最上位と読み、そこから先をジョブの外に数える（YAML はタブの字下げを許さない）。
    **値を読まない**ので、必ず走る `if: always()` も、`needs:` も、ジョブ単位にあれば赤にする。
    **その行が引数を付けて狭めているかは見ない**——無条件の位置の行が狭めていても「無条件」に数える。
    **無条件のジョブで全部を回しているかは `full_ungated_runs` が見る**（#945）。
    """
    ok: set[str] = set()
    why: dict[str, set[str]] = {}
    for _, names, reasons in gate_records(ci):
        for n in names:
            if reasons:
                why.setdefault(n, set()).update(reasons)
            else:
                ok.add(n)
    return ok, why


def gate_records(ci: str) -> list[tuple[int, set[str], set[str]]]:
    """`gated_runs` の行ごとの形（#945）——生きている `run:` の行ごとに `(行の番号, 名前, 理由)`。理由が空なら無条件の位置。

    行の番号は `ci.split("\\n")` の 0 始まりで、`full_lines` と同じ。読み方は `gated_runs` の docstring を正とする。
    """
    records: list[tuple[int, set[str], str | None, str | None]] = []
    keys: dict[str, list[str]] = {}
    # ジョブ単位の鍵の値（`if`・`needs` の決まった形を見分ける。#1785）と、ジョブの名前・どの `jobs:` の下か
    values: dict[str, dict[str, str]] = {}
    meta: dict[str, tuple[int, str | None]] = {}
    lines_of: dict[str, list[str]] = {}  # ジョブの見出しより深い生きた行（分類のジョブの形を見る。#1785）
    wide = False  # 最上位の `env:`・`defaults:` があったか（分類のジョブを認めない。#1785 の 2 パス目）
    seg = 0
    in_jobs = False
    job_indent: int | None = None
    key_indent: int | None = None
    job: str | None = None
    key: str | None = None
    for i, raw in enumerate(ci.split("\n")):
        code, _ = split_comment(raw)
        if not code.strip():
            continue
        indent = len(code) - len(code.lstrip(" "))
        head = key_of(code.strip())
        if indent == 0:
            in_jobs = head == "jobs"
            if in_jobs:
                seg += 1
            if head in WORKFLOW_WIDE_KEYS:
                wide = True
            job_indent = key_indent = None
            job = key = None
        elif in_jobs:
            if job_indent is None:
                job_indent = indent
            if indent < job_indent:
                in_jobs = False  # 見出しの段より浅い——ここから先はジョブの外
                job = key = None
            elif indent == job_indent:
                # **ファイルを繋いでも、同じ名前のジョブを別のジョブとして数える**（連番を付ける）
                job = f"{len(keys)}:{head if head is not None else code.strip()}"
                keys[job] = []
                key_indent = None
                key = None
                values[job] = {}
                meta[job] = (seg, head)
                lines_of[job] = []
            elif job is not None:
                if key_indent is None:
                    key_indent = indent
                if indent == key_indent and SEQ_RE.match(code.lstrip(" ")):
                    pass  # コンパクトな列——前の鍵の値の続き（#944）
                elif indent <= key_indent:
                    key = head if (head is not None and indent == key_indent) else None
                    if key is not None:
                        keys[job].append(key)
                        m = KEY_RE.match(code.strip())
                        values[job][key] = code.strip()[m.end():].strip() if m else ""
            if job is not None and in_jobs and indent > job_indent:
                lines_of[job].append(code.strip())
        names = set(NAME_RE.findall(code)) if "run:" in code else set()
        if names:
            records.append((i, names, job if in_jobs else None, key if in_jobs else None))
    # **分類のジョブ**（#1785）——`jobs:` ごとに、名前が `changes` で、ジョブ単位の `if:`・`needs:` も重なった鍵も持たず、
    # `steps:` の下の生きた `run:` で `scripts/ci-changes.py` を走らせるジョブがあるか。
    classifier: set[int] = set()
    for i, names, j, k in records:
        if j is None or k != "steps" or CLASSIFIER_SCRIPT not in names:
            continue
        s, name = meta[j]
        # ジョブ単位の `if:`・`needs:` は `classifier_shape` の鍵の許可リストに無いので、それで断る
        if name == CLASSIFIER_JOB and len(keys[j]) == len(set(keys[j])) and classifier_shape(lines_of[j]) and not wide:
            classifier.add(s)
    out: list[tuple[int, set[str], set[str]]] = []
    for i, names, j, k in records:
        reasons: set[str] = set()
        if j is None:
            reasons.add("ジョブの外")
        else:
            if k != "steps":
                reasons.add(f"`steps:` の外（{k}）")
            gates = [g for g in GATE_KEYS if g in keys[j]]
            if gates and not classified_skip(keys[j], values[j]):
                for g in gates:
                    reasons.add(f"ジョブの `{g}:`")
            elif gates and meta[j][0] not in classifier:
                reasons.add(f"ジョブの `needs: {CLASSIFIER_JOB}` の先に、無条件に `scripts/{CLASSIFIER_SCRIPT}` を走らせる"
                            f" `{CLASSIFIER_JOB}` ジョブが無い")
            dup = sorted({x for x in keys[j] if keys[j].count(x) > 1})
            if dup:
                reasons.add(f"ジョブの鍵が重なる（{', '.join(dup)}）")
        out.append((i, names, reasons))
    return out


# **決まった形の skip**（#1785）——差分の分類器（`scripts/ci-changes.py`）の出力だけで飛ぶジョブ。
# 条件は「`skip` が `true` でなければ走る」の向きだけを許す——出力が空（分類のジョブの `outputs:` を崩した）でも全部走る。
CLASSIFIER_JOB = "changes"
CLASSIFIER_SCRIPT = "ci-changes.py"
CLASSIFIER_OUTPUT = "skip"
ALLOWED_IF = f"needs.{CLASSIFIER_JOB}.outputs.{CLASSIFIER_OUTPUT} != 'true'"
ALLOWED_NEEDS_RE = re.compile(rf"\[\s*{CLASSIFIER_JOB}\s*\]|{CLASSIFIER_JOB}")
# 分類のジョブの形（#1785 の 1 パス目）——差分を見ずに `skip=true` を出す形（`--paths` の直書き・`--event` の直書き・
# 出力を固定値にする・`skip=true` を書くステップを足す）を通さないため、`run:` の行と `outputs:` の写しを文字どおりに決める。
CLASSIFIER_RUN = f'run: python3 scripts/{CLASSIFIER_SCRIPT} --event "${{{{ github.event_name }}}}" --base "origin/${{{{ github.base_ref }}}}"'
# 分類のジョブに置ける鍵と、その値の形（#1791）——`run` と写しの `skip` のほかは、この表に無い鍵を `classifier_shape` が断る。
# 入れ子を持つ鍵（`outputs`・`steps`・`with`）の値は空（ブロック形式の子だけ）。`uses:` は `actions/checkout` の版の付いた形だけ。
CLASSIFIER_VALUES = {
    "runs-on": r"[A-Za-z0-9._-]+",
    "outputs": r"",  # `outputs:` は下で行ごと文字どおりに照らすので、この値の形が決め手になることは無い（表に置くのは許可リストのため）
    "steps": r"",
    "with": r"",
    "uses": r"actions/checkout@v\d+(?:\.\d+)*",
    "fetch-depth": r"0",
    "name": r"(?![{\[*&!|>%@`'\"])[^$]*",
    "id": r"[A-Za-z0-9_-]+",
}
# ワークフロー全体で、分類のジョブの走り方を変えうる最上位の鍵——どのファイルにあっても、分類のジョブを認めない
WORKFLOW_WIDE_KEYS = {"env", "defaults"}
CLASSIFIER_OUTPUT_RE = re.compile(rf"{CLASSIFIER_OUTPUT}:\s*\$\{{\{{\s*steps\.([A-Za-z0-9_-]+)\.outputs\.{CLASSIFIER_OUTPUT}\s*\}}\}}")


def classifier_shape(lines: list[str]) -> bool:
    """分類のジョブの生きた行（字下げを外した形）が決まった形か（#1785 の 1 パス目）。

    **真の条件**: `run:` と写しの `skip:` のほかの行の鍵が `CLASSIFIER_VALUES` の表に在り（ジョブ単位の `if:`・`needs:`、`shell:`・`env:`・`working-directory:`・`container:` などは無い）、
    その値が表の形（`uses:` は `actions/checkout@v<版>` だけ・`with:` などの入れ子の鍵は空——
    フロー形式・別名・アンカー・タグ・ブロックの値・式を断る。#1791）、`run:` の行がちょうど 1 本で `CLASSIFIER_RUN` と文字どおり同じ（`- run:` の列の形も可）、
    `outputs:` の直後の 1 行が写しの行（`skip: ${{ steps.<id>.outputs.skip }}`）でその次が `steps:`、`skip:` の鍵の行はその 1 本だけ、
    その `<id>` の `id:` の行がちょうど 1 本ある。最上位の `env:`・`defaults:` は呼ぶ側（`gate_records`）が見る。
    **守らないもの**: `actions/checkout` 自身の振る舞い・`run: |` のブロックの本文（ブロックの `run:` 行そのものは `CLASSIFIER_RUN` と違うので通らない）。
    """
    plain = [l[2:].strip() if SEQ_RE.match(l) else l for l in lines]
    # **鍵の許可リスト**（#1785 の 2 パス目）——`run:` の行を変えずに走るものを変える形を通さない。`uses:` は checkout だけ（ほかの action は出力ファイルに書ける）。
    for l in plain:
        k = key_of(l)
        if k is None:
            return False
        if k in ("run", CLASSIFIER_OUTPUT):
            continue  # 下で文字どおりに照らす
        # **鍵の許可リストと値の形は 1 つの表**（#1791）——表に無い鍵（`shell:`・`env:`・`working-directory:`・`container:`・
        # `continue-on-error:` など）は断り、表の鍵も値の形で照らす。フロー形式（`{…}`・`[…]`）・別名（`*x`）・アンカー（`&x`）・
        # タグ（`!x`）・ブロックの値（`|`・`>`）・式（`${{ }}`）で、ブロック形式なら断る鍵や値を 1 行に隠す形を通さない。
        if k not in CLASSIFIER_VALUES or not re.fullmatch(CLASSIFIER_VALUES[k], l[KEY_RE.match(l).end():].strip()):
            return False
    runs = [l for l in plain if key_of(l) == "run"]
    if len(runs) != 1 or runs[0] != CLASSIFIER_RUN:
        return False
    # **`outputs:` の子は写しの 1 行だけ**（2 パス目）——写しの形の行をほかの場所（おとり）に置いて、`outputs:` を固定値にする形を通さない
    outs_at = [i for i, l in enumerate(plain) if l == "outputs:"]
    if len(outs_at) != 1 or outs_at[0] + 2 >= len(plain) or plain[outs_at[0] + 2] != "steps:":
        return False
    m = CLASSIFIER_OUTPUT_RE.fullmatch(plain[outs_at[0] + 1])
    if not m or sum(1 for l in plain if key_of(l) == CLASSIFIER_OUTPUT) != 1:
        return False
    sid = m.group(1)
    ids = [l for l in plain if re.fullmatch(rf"id:\s*{re.escape(sid)}", l)]
    return len(ids) == 1


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1].strip()
    return v


def classified_skip(job_keys: list[str], job_values: dict[str, str]) -> bool:
    """ジョブ単位の `if:`・`needs:` が、決まった形の skip の組（#1785）か。

    **組でなければ偽**——`if:` と `needs:` が 1 つずつあり、`needs:` の値が `changes` か `[changes]`（引用符で囲んでもよい）、
    `if:` の値が `needs.changes.outputs.skip != 'true'`（引用符・`${{ }}` で包んでもよい。空白の数は問わない）のときだけ真。
    **値の部分一致は見ない**（`... != 'true' || false` のような足し算を通さない）。分類のジョブが無条件かは呼ぶ側が見る。
    """
    if job_keys.count("if") != 1 or job_keys.count("needs") != 1:
        return False
    needs = _unquote(job_values.get("needs", ""))
    if not ALLOWED_NEEDS_RE.fullmatch(needs):
        return False
    cond = _unquote(job_values.get("if", ""))
    if cond.startswith("${{") and cond.endswith("}}"):
        cond = cond[3:-2]
    return " ".join(cond.split()) == ALLOWED_IF


def full_ungated_runs(ci: str) -> set[str]:
    """**同じ `run:` の行で**、無条件に走るジョブの `steps:` の下にあり、かつ引数なしで呼んでいる名前（#945）。

    `full_runs`（引数なしの行が 1 つはある）と `gated_runs`（無条件の位置に行が 1 つはある）は**別々に見る**ので、
    **無条件のジョブでは狭め、全部を回す行は条件つきのジョブ（`if:`・`needs:`）にだけ置く形**は両方とも緑になる
    ——無条件に全部を回している行は 1 本も無いのに（#942 の `/code-review` C1）。だから 2 つの判定を**行の番号で突き合わせる**。
    名前ごとの集合の積（`full_runs(ci) & gated_runs(ci)[0]`）では、その形が積に入って緑のまま。

    判定の中身（引数・続きの行・環境変数・ジョブの位置）と守らないものは `full_runs` と `gated_runs` の docstring を正とする。
    """
    full = full_lines(ci)
    shards = shard_lines(ci)
    records = gate_records(ci)
    whole = {n for i, names, reasons in records if not reasons for n in names & full.get(i, set())}
    return whole | covered_shards(s for i, _, reasons in records if not reasons for s in shards.get(i, set()))


# **PR と main への push で起動させる、ワークフローの `on:` のイベント**（#946）——両方要る。
TRIGGER_EVENTS = ("pull_request", "push")
# **イベントの値で、狭めていないと読むもの**——空・`null`・`~`・`{}`。
OPEN_VALUES = ("", "null", "~", "{}")


def scalar(text: str) -> str:
    """スカラーの値（前後の空白と、両端の同じ引用符を外す）。"""
    t = text.strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'":
        return t[1:-1]
    return t


def inline_value(code: str) -> str:
    """鍵の行の、コロンの後ろの値（生きている部分を渡す）。鍵の行でなければ空。"""
    t = code.strip()
    m = KEY_RE.match(t)
    return t[m.end():].strip() if m else ""


def seq_items(value: str) -> list[str]:
    """値を項の並びに読む——フロー形式の列（`[a, "b"]`）は項ごとに、ほかのスカラーは 1 項に。空なら空。"""
    if value.startswith("[") and value.endswith("]"):
        return [scalar(x) for x in value[1:-1].split(",") if x.strip()]
    return [scalar(value)] if value else []


def event_filter_reasons(ev: str, sub: list[tuple[int, str]]) -> set[str]:
    """`on:` のイベント `ev` の下の行（字下げ・生きている部分）から、狭めている理由を返す（#946）。

    **値まで読むのは `branches:` だけ**で、`main` を文字どおり含まなければ赤。**ほかの鍵は値を読まずに、あれば赤**
    （`paths:`・`paths-ignore:`・`branches-ignore:`・`types:`・`tags:` など）。`branches:` の項は、フロー形式の列・
    より深い `- `・`branches:` と同じ字下げの `- `（コンパクトな列）のどれでも読む。
    **`branches:` の下で受け取るのは、値が空の `branches:` の後ろに 1 つの字下げで並ぶ `- <スカラー>` の項だけ**（#946 の 2 パス目）——
    値のある `branches:` の下の行（`branches: main` の継続行は YAML では `main dev` という 1 つの値になる）・項より深い行
    （`- dev` の下の `- main` は `dev - main` になる）・字下げの揃わない項・`- x: y` や `- [a]` の項は読まずに赤。
    """
    out: set[str] = set()
    level = sub[0][0] if sub else None
    key: str | None = None
    branches: list[str] = []
    has_branches = False
    seen: list[str] = []
    inline = ""
    item_level: int | None = None
    for ind, c in sub:
        item = SEQ_RE.match(c) is not None
        if level is not None and ind < level:
            out.add(f"`{ev}` の下の字下げを読めない")
            key = None
        elif ind == level and not (key == "branches" and item and not inline):
            key = key_of(c)
            if key in seen:
                out.add(f"`{ev}` の `{key}:` が重なる")
            if key is not None:
                seen.append(key)
            if key is None:
                out.add(f"`{ev}` の下の行を読めない（`{c}`）")
            elif key == "branches":
                has_branches = True
                inline = inline_value(c)
                item_level = None
                branches += seq_items(inline)
            else:
                out.add(f"`{ev}` の `{key}:` で狭めている")
        elif key == "branches":
            name = c[1:].strip() if item else ""
            if (inline or not item or (item_level is not None and ind != item_level)
                    or not name or name[:1] in "[{" or ": " in name or name.endswith(":")):
                out.add(f"`{ev}` の `branches:` の下の行を読めない（`{c}`）")
            else:
                item_level = ind
                branches.append(scalar(name))
    if has_branches and "main" not in branches:
        out.add(f"`{ev}` の `branches:` に `main` が無い")
    if any(b.startswith("!") for b in branches):
        out.add(f"`{ev}` の `branches:` に `!` の除外がある")
    return out


def trigger_reasons(text: str) -> set[str]:
    """ワークフローの yaml **1 ファイル**の `on:` から、**PR と main への push で起動しない理由**を返す。空なら起動する（#946）。

    **要るもの**——`on:` のイベントに `pull_request` と `push` の両方があり、それぞれの下に `branches:` 以外の鍵が無く、
    `branches:` があれば `main` を文字どおり含むこと（`push` に `branches:` が無ければ全部の branch で起動する）。
    **読み方**——字下げ 0 の `on:` の行を探し（引用符つきの `"on":` も読む）、その値か、次の字下げ 0 の行までの子を読む。
    値は、フロー形式の列（`[pull_request, push]`）・スカラー（`push`）を読み、フロー形式のマッピング（`{…}`）は読まずに赤。
    子は、ブロックのマッピング（鍵がイベント）とブロックの列（`- push`）を読む。イベントの値は空・`null`・`~`・`{}` だけを
    「狭めていない」と読み、ほかの値（`{branches: [main]}` など）は読まずに赤。**読めない形はどれも赤**——読めない行・
    子より浅い行（`on:` の下でもイベントの下でも）・列の項の下の行・フロー列の `{…}`・`[…]` の項・タブで字下げした行（ファイルのどこでも）・
    2 つ目の `on:`・重なるイベント・イベントの下で重なる鍵（`branches:` を 2 つ）・値と子が両方ある `on:`・列とマッピングが混ざる `on:`・
    `branches:` の下の、項として読めない行（`event_filter_reasons` の docstring）。
    `branches:` に `!` で始まる項（除外）があれば、`main` を含んでいても赤（後ろの `!` が `main` を外しうる——値の照合はしない）。
    コメントは `split_comment` で切ってから読む。

    **値を読まない理由**——`paths:` が変更に当たるか・`types:` に `synchronize` が入るか・glob が `main` に当たるかを決めるのは
    GitHub の照合規則の写しになり、写し損ねると黙って緑になる向きに外れる。鍵があるだけで赤にすれば、外れる向きは
    **偽の赤**（`types: [opened, synchronize, reopened]`・`branches: ['**']` など、起動するのに赤）だけになる。
    **偽の赤になる書き方**: `pull_request_target`・`workflow_call` などほかのイベント（起動の代わりに数えない）・YAML のアンカー
    （`on: *x` はイベントの名前 `*x` に、`<<: *x` は鍵の名前 `<<` に読む——イベントの下なら狭める鍵）・複数行に折ったフロー列。
    **見ないもの**: ワークフロー単位の `concurrency:`（走っている run を止めうる。黙って素通しする向き）。
    **GitHub が実際に起動するかは主張しない**——書いてある `on:` の形だけを見る。
    """
    lines: list[tuple[int, str]] = []
    reasons: set[str] = set()
    for raw in text.split("\n"):
        code, _ = split_comment(raw)
        if code.strip():
            if "\t" in code[:len(code) - len(code.lstrip())]:
                reasons.add("タブで字下げした行がある")
            lines.append((len(code) - len(code.lstrip(" ")), code.strip()))
    starts = [i for i, (ind, c) in enumerate(lines) if ind == 0 and key_of(c) == "on"]
    if not starts:
        return reasons | {"`on:` が無い"}
    if len(starts) > 1:
        reasons.add("`on:` が重なる")
    start = starts[0]
    events: dict[str, tuple[str, list[tuple[int, str]]]] = {}
    value = inline_value(lines[start][1])
    if value.startswith("{"):
        return reasons | {"`on:` の値を読めない（フロー形式のマッピング）"}
    for name in seq_items(value):
        if name[:1] in "{[":
            reasons.add(f"`on:` の項を読めない（`{name}`）")
        events[name] = ("", [])
    body: list[tuple[int, str]] = []
    for ind, c in lines[start + 1:]:
        if ind == 0:
            break
        body.append((ind, c))
    if value and body:
        reasons.add("`on:` に値と子が両方ある")
    level = body[0][0] if body else 0
    cur: str | None = None
    kinds: set[str] = set()
    for ind, c in body:
        if ind < level:
            reasons.add("`on:` の字下げを読めない")
            cur = None
        elif ind == level:
            if SEQ_RE.match(c):
                kinds.add("列")
                name = scalar(c[1:])
                if name in events:
                    reasons.add(f"`on:` の `{name}` が重なる")
                events[name] = ("", [])
                cur = "- "
            else:
                kinds.add("マッピング")
                cur = key_of(c)
                if cur is None:
                    reasons.add(f"`on:` の行を読めない（`{c}`）")
                else:
                    if cur in events:
                        reasons.add(f"`on:` の `{cur}:` が重なる")
                    events[cur] = (inline_value(c), [])
        elif cur == "- ":
            reasons.add(f"`on:` の列の項の下の行を読めない（`{c}`）")
        elif cur is not None:
            events[cur][1].append((ind, c))
    if len(kinds) > 1:
        reasons.add("`on:` に列とマッピングが混ざる")
    for ev in TRIGGER_EVENTS:
        if ev not in events:
            reasons.add(f"`{ev}` で起動しない")
            continue
        val, sub = events[ev]
        if val not in OPEN_VALUES:
            reasons.add(f"`{ev}` の値を読めない（`{val}`）")
        else:
            reasons |= event_filter_reasons(ev, sub)
    return reasons


def untriggered_runs(files: list[str]) -> tuple[set[str], set[str]]:
    """ワークフローの yaml（1 ファイル 1 項）から、**PR と main への push で起動するファイルに無い**名前を 2 つ返す（#946）。

    返すのは `(無条件の位置, 無条件・引数なし)`——**全部を繋いだ文字列では `gated_runs` の無条件（・`full_ungated_runs`）に入るのに、
    起動するファイル（`trigger_reasons` が空）だけを繋いだ文字列では入らない名前**。ファイルを繋いだ文字列には `on:` の境界が
    残らないので、ファイルごとに決めてから繋ぎ直す。**起動しないファイルにだけ全部を回す行を置き、起動するファイルでは狭める形**も、
    後ろの集合で赤になる（#945 の組と同じ形）。
    """
    ci = "\n".join(files)
    live_ci = "\n".join(t for t in files if not trigger_reasons(t))
    return (gated_runs(ci)[0] - gated_runs(live_ci)[0],
            full_ungated_runs(ci) - full_ungated_runs(live_ci))


def test_ci_runs_every_registered_script() -> None:
    """実リポジトリを読む。**`check-all.py` に在るのに CI の yaml に無い**なら落とす。

    **`check-all.py` は CI から呼ばない**（`CLAUDE.md` のとおり、どれが落ちたか UI に
    出すため各スクリプトを個別ステップにしている）。**だから収録と CI 登録は別の作業**で、
    **片方だけ済ませると、そのテストは手元でしか走らない。**

    **照合は名前単位で行う（必須の注意）。** **素の部分文字列一致では、`check-X.py` が
    `test-check-X.py` に覆い隠される**——**最初そう書いて、2 パス目の Verifier に
    「6 本が隠れる」と反証された。** **歯止めを足した当人が、同じ型の盲点を作っていた。**

    **上の `test_registry_covers_every_script` はこの向きを見ていなかった**——
    「`scripts/` に在るのに `check-all.py` に無い」は見るが、
    「`check-all.py` に在るのに CI に無い」は見ない。**実際に 2 本が漏れていた**
    （`test-find-cycle.py` は #136 段 1 から、`test-collect-guard-rejections.py` は
    #122 から。**どちらも手元では緑、CI では 1 度も走っていなかった**）。
    **手順 5 の Verifier が見つけた**（#136 の全段に掛けた回）。

    **コメントアウトされたステップを「走っている」と数えない（#155）。**
    元の実装は `"run:" in l` を満たす行から名前を拾っていたので、
    **`# - run: python3 scripts/check-foo.py` も条件を満たしていた**
    ——**CI のステップをコメントアウトしても、この検査は緑のまま**だった。
    **コメントアウトは、上の 2 本が出荷された状態に戻る最短経路である。**

    **この主張は、実際に当てて確かめる**——`plugins.yml` の生きたステップを 1 つ
    コメントアウトすると、このテストが赤になる（**陽性対照は、変異の前に緑であることで取る**）:

    mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "        run: python3 scripts/check-duplicate-counts.py", "new": "        # run: python3 scripts/check-duplicate-counts.py", "red": "python3 scripts/test-check-all.py --part registry"}
    """
    workflows = REAL_REPO / ".github" / "workflows"
    # **ファイルの境界に改行を挟む。** **素の連結では、末尾に改行の無い yaml が
    # 1 本混ざった時点で、そのファイルの最終行と次のファイルの先頭行が 1 行に繋がる**
    # ——**判別は行単位なので、繋がった側のコメントが生きた側を飲み込む。**
    # **いまは全ファイルが改行で終わっているので実害は無い**（手順 5 の Verifier が確認）。
    texts = {f.name: f.read_text() for f in sorted(workflows.glob("*.yml"))}
    ci = "\n".join(texts.values())
    # **正規表現でソースから拾わない。** **名前に数字や下線が入る・引用符が変わる・
    # 変数から組み立てる**といった変更で `registered` が静かに空になり、
    # **「0 本を検査して OK」**になる（`/code-review` が指摘。#136）。
    # **モジュールを読んで、宣言そのものを見る。**
    mod = load_target()
    registered = sorted({name for name, _, _ in mod.GUARDS} | set(mod.TESTS))
    check("収録の一覧が空でない（空振りしない）", len(registered) > 0)
    # **素の部分文字列一致にしない。** `check-X.py` は **`test-check-X.py` の部分文字列**
    # なので、**`check-X.py` の CI ステップを消しても、`test-` 版が残っていれば隠れる**
    # ——**実測で 6 本が覆い隠されていた**（#136 の 2 パス目で Verifier が指摘）。
    # **`scripts/` の直後から行末・空白までを 1 つの名前として照合する**（`NAME_RE`）。
    live, commented = scan_ci_runs(ci)
    # **2 つに分けて報告する（#155）。** どちらも「CI では走らない」だが、
    # **ステップを足すのと `#` を外すのでは直し方が違う。**
    absent = [n for n in registered if n not in live and n not in commented]
    disabled = [n for n in registered if n not in live and n in commented]
    check(f"収録したものが CI の yaml に在る（{len(registered)} 本）", not absent)
    if absent:
        print(f"       CI の yaml に無い: {absent}")
        print("       **ステップを足す。** 手元では緑でも、CI では 1 度も走らない。")
    check("収録したものの CI ステップが生きている（コメントアウトされていない）", not disabled)
    if disabled:
        print(f"       コメントアウトされている: {disabled}")
        print("       **`#` を外す。** 手元では緑でも、CI では 1 度も走らない。")
    # **ジョブ単位の `if:`・`needs:` で走らなくしたジョブ**（#931）——`run:` の行は生きているので上の 2 つは緑のまま。
    # ジョブは SKIPPED になり、`merge-pr.py` は SKIPPED を通過と読む。実物の `plugins.yml` で当てる——ジョブに `if: false` を足すと赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "  cruise-run-serial:\n    runs-on: ubuntu-latest\n", "new": "  cruise-run-serial:\n    if: false\n    runs-on: ubuntu-latest\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # `needs:` を足しても赤（前のジョブが落ちると SKIPPED になる）:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "  cruise-loops:\n    runs-on: ubuntu-latest\n", "new": "  cruise-loops:\n    runs-on: ubuntu-latest\n    needs: [check]\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # ジョブの見出しを深くすると（前のジョブの鍵になる）赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "\n  dev-loop:\n", "new": "\n    dev-loop:\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # ジョブの見出しを最上位に出すと（`jobs:` の外になる）赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "\n  spec-loop-autopilot-loop-1:\n", "new": "\nspec-loop-autopilot-loop-1:\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # **決まった形の skip**（#1785）だけは無条件に数える。分類のジョブを条件つきにすると赤（後ろのジョブが黙って全部 SKIPPED になる）:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "  changes:\n    runs-on: ubuntu-latest\n", "new": "  changes:\n    if: false\n    runs-on: ubuntu-latest\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # 条件の向きを変える（出力が空なら飛ぶ形）と赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "  cruise-run-serial:\n    runs-on: ubuntu-latest\n    needs: changes\n    if: needs.changes.outputs.skip != 'true'\n", "new": "  cruise-run-serial:\n    runs-on: ubuntu-latest\n    needs: changes\n    if: needs.changes.outputs.skip == 'false'\n", "red": "python3 scripts/test-check-all.py --part registry"}
    ok, why = gated_runs(ci)
    gated = [n for n in registered if n in live and n not in ok]
    check("収録したものの CI ステップが、無条件に走るジョブの `steps:` の下にある（#931）", not gated)
    if gated:
        for n in gated:
            print(f"       {n}: {'・'.join(sorted(why.get(n, {'(理由なし)'})))}")
        print("       **ジョブ単位の `if:`・`needs:` を外し、ジョブの字下げを直す。** SKIPPED は失敗に数えられない。")
    # **回帰テストは引数なしで回す**（#687）——狭める口を付けたステップは、テストの一部しか回さない。
    # 実物の `plugins.yml` で当てる——狭める引数を足すと、このテストが赤になる:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "        run: python3 scripts/test-check-duplicate-counts.py\n", "new": "        run: python3 scripts/test-check-duplicate-counts.py --only-scan\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # **シャード**（#1475）——無条件のジョブの `--shard K/N` が 1..N を覆えば全部に数える。実物で 1 本のシャードを外すと赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "        run: python3 scripts/test-autopilot-loop.py --shard 3/4\n", "new": "        run: python3 scripts/test-autopilot-loop.py --shard 2/4\n", "red": "python3 scripts/test-check-all.py --part registry"}
    full = full_runs(ci)
    narrowed = [n for n in sorted(mod.TESTS) if n in live and n not in full]
    check("収録した回帰テストを CI が引数なしで回している（狭めていない）", not narrowed)
    if narrowed:
        print(f"       引数を付けて回している: {narrowed}")
        print("       **引数を外す。** 狭めた回は、全部を回す回の代わりにならない。")
    # **無条件のジョブで、引数なしで回しているか**（#945）——上の 2 つ（ジョブの位置・引数）は別々に見るので、無条件のジョブでは狭め、
    # 全部を回す行は条件つきのジョブにだけ置く形は両方とも緑になる。上の 2 つのどちらかで赤になった名前はここに重ねて出さない。
    # 実物の `plugins.yml` で当てる——無条件のジョブの行を狭め、全部を回す行を `if: false` のジョブにだけ置くと赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "        run: python3 scripts/test-run-serial.py\n\n", "new": "        run: python3 scripts/test-run-serial.py --narrow\n\n  run-serial-whole:\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 scripts/test-run-serial.py\n\n", "red": "python3 scripts/test-check-all.py --part registry"}
    both = full_ungated_runs(ci)
    split = [n for n in sorted(mod.TESTS) if n in full and n in ok and n not in both]
    check("収録した回帰テストを、無条件に走るジョブの同じ `run:` の行で引数なしで回している（#945）", not split)
    if split:
        print(f"       無条件のジョブでは狭め、全部を回す行は条件つきのジョブにだけある: {split}")
        print("       **引数なしの `run:` を無条件のジョブに置く。** 条件つきのジョブは SKIPPED になりうる。")
    # **ワークフローの `on:`**（#946）——`on:` を消す・`pull_request` を外す・`paths:` で狭めると、ワークフローごと PR で起動しないのに、
    # `run:` の行もジョブも残るので上の検査は全部緑のまま。起動しないファイルにだけある名前を赤にする（上で赤の名前は重ねて出さない）。
    # 実物の `plugins.yml` で当てる——`pull_request:` を外すと赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "on:\n  pull_request:\n  push:\n", "new": "on:\n  push:\n", "red": "python3 scripts/test-check-all.py --part registry"}
    # `paths:` で狭めても赤:
    # mutation-claim: {"file": ".github/workflows/plugins.yml", "old": "on:\n  pull_request:\n  push:\n", "new": "on:\n  pull_request:\n    paths:\n      - docs/**\n  push:\n", "red": "python3 scripts/test-check-all.py --part registry"}
    idle_ok, idle_full = untriggered_runs(list(texts.values()))
    idle = [n for n in registered if n in idle_ok]
    idle += [n for n in sorted(mod.TESTS) if n in idle_full and n not in idle]
    check("収録したものの無条件の `run:` が、PR と main への push で起動するワークフローにある（#946）", not idle)
    if idle:
        for fname, text in texts.items():
            reasons = trigger_reasons(text)
            hit = sorted(set(idle) & gated_runs(text)[0])
            if reasons and hit:
                print(f"       {fname}: {'・'.join(sorted(reasons))} — {hit}")
        print("       **`on:` に `pull_request:` と `push:`（`branches:` に `main`）を置いて狭める鍵を外すか、その `run:`（全部を回す行）を起動するワークフローに移す。**"
              " 起動しないワークフローは PR に検査を出さない。")
    # **変異を間引くテスト**（#1556）——`check-all.py` が手元で `--shard` を渡して変異を間引くテストは、PR 側の CI が全部（全シャード）を回す砦になる。
    # 収録していて・CI が全部に数え（上の `both`——無条件のジョブで、シャードの行が 1..N を覆う——で、起動しないワークフローにだけあるのでもない）・テストのソースに `--shard` の字句があるものだけを入れる。
    # **テストが本当に `--shard` を受けるかは字句でしか見ない**（#1556 の 1 パス目の /code-review）——受けないテストを入れても、ここは緑のままでありうる。
    # 引数を弾くテストなら既定の回が引数の誤り（2）で落ちるが、引数を読まないテストは `--shard` を黙って無視して全件を回し、集計は間引いたと言う（2 パス目の /code-review）。
    # 実物の CI で 1 本のシャードを外すと、上の「引数なしで回している」と一緒にここも赤になる（上の mutation-claim と同じ当て方）。
    thinned = list(getattr(mod, "THINNED", ()))
    check("変異を間引くテストが 1 本以上ある（空振りしない。#1556）", len(thinned) > 0)
    bad_thin = [n for n in thinned
                if n not in mod.TESTS or n not in both or n in idle or "--shard" not in (SCRIPTS / n).read_text()]
    check("変異を間引くテストは、収録していて・CI が全シャードを回し・ソースに --shard の字句がある（#1556。受けるかは字句でしか見ない）", not bad_thin)
    if bad_thin:
        print(f"       間引けないもの: {bad_thin}——`THINNED` から外すか、テストに `--shard` を足して CI を全シャードにする")
    m = re.fullmatch(r"([1-9][0-9]*)/([1-9][0-9]*)", str(getattr(mod, "THIN_SHARD", "")))
    check("間引きのシャードは K/N（1 ≤ K ≤ N）の形（#1556）", m is not None and int(m.group(1)) <= int(m.group(2)))


# ------------------------------------------------------------------ 変異
MUTANTS = {
    "歯止めが落ちても failed に積まない": (
        "            failed.append(label)\n", "            pass\n"),
    "回帰テストが落ちても failed に積まない": (
        "                failed.append(name)\n", "                pass\n"),
    "失敗があっても 0 を返す": ("        return 1\n", "        return 0\n"),
    "落ちたものの出力を見せない": (
        "        print(out.rstrip())\n", "        pass\n"),
    "飛ばしたことを黙る": (
        '        print("**飛ばしたものは回していない。** '
        '手元の緑をそのまま「全部緑」と報告しない。")\n',
        "        pass\n"),
    "最初の失敗で止める": ("                logs.append((label, out))\n",
                           "                logs.append((label, out))\n                break\n"),
    # 以下は #430（並列）
    "直列に戻す": ("ThreadPoolExecutor(max_workers=opts.jobs)",
                   "ThreadPoolExecutor(max_workers=1)"),
    "--jobs を無視する": ("ThreadPoolExecutor(max_workers=opts.jobs)",
                          "ThreadPoolExecutor(max_workers=os.cpu_count())"),
    "既定を直列にする": ("default=os.cpu_count() or 1,", "default=1,"),
    "宣言順に出さない": ("        for label, fut in guard_runs:\n",
                         "        for label, fut in reversed(guard_runs):\n"),
    "回帰テストを宣言順に出さない": ("            for name, fut in test_runs:\n",
                                     "            for name, fut in reversed(test_runs):\n"),
    "--jobs 0 を通す": ("    if opts.jobs < 1:\n", "    if False:\n"),
    # 以下は #509（打ち切られた子を集計で失敗に数える）
    "シグナルで止まった子を通ったと数える": (
        "    return proc.returncode == 0, (out + err)\n",
        "    return proc.returncode <= 0, (out + err)\n"),
    # **FAIL の行が集計と別の経路で増える**（#509 の症状——FAIL の行と「失敗 N」が食い違う——の形）。
    # **これを捕まえるのは契約 10 の「FAIL の行の数と『失敗 N』が一致する」だけ**である（#687。ほかの変異は
    # どれも、その表明のほかに別の表明も破る——表明ごとに破れた変異を数えて確かめた）。
    "落ちたものの出力の見出しを FAIL の行の形で出す": (
        '        print(f"\\n----- {label} の出力 -----")\n',
        '        print(f"  FAIL {label}")\n'),
    # 以下は #460（入れ子の並列）
    "入れ子に --jobs を渡さない": ('                args = [*args, "--jobs", str(nested_jobs(opts.jobs))]\n',
                                   "                pass\n"),
    "回帰テストの入れ子に --jobs を渡さない（#749）": (
        '    return [*args, "--jobs", str(nested_jobs(jobs))] if name in NESTED else args\n',
        '    return args\n'),
    "--jobs を受けない回帰テストの 1 本にも --jobs を渡す（#749 の 2 パス目）": (
        '    return [*args, "--jobs", str(nested_jobs(jobs))] if name in NESTED else args\n',
        '    return [*args, "--jobs", str(nested_jobs(jobs))] if name in NESTED or name == "test-check-all.py" else args\n'),
    "回帰テストの全部に --jobs を渡す（#749）": (
        '    return [*args, "--jobs", str(nested_jobs(jobs))] if name in NESTED else args\n',
        '    return [*args, "--jobs", str(nested_jobs(jobs))]\n'),
    # 以下は #1556（変異の間引き）
    "間引くテストに --shard を渡さない（#1556）": (
        '    args = ["--shard", THIN_SHARD] if name in THINNED and not all_mutants else []\n',
        '    args = []\n'),
    "--all-mutants でも間引く（#1556）": (
        '    args = ["--shard", THIN_SHARD] if name in THINNED and not all_mutants else []\n',
        '    args = ["--shard", THIN_SHARD] if name in THINNED else []\n'),
    "間引かないテストにも --shard を渡す（#1556）": (
        '    args = ["--shard", THIN_SHARD] if name in THINNED and not all_mutants else []\n',
        '    args = ["--shard", THIN_SHARD] if not all_mutants else []\n'),
    "間引く回の見出しを出さない（#1556）": (
        '                print(f"変異を間引く: {\', \'.join(thinned)} に --shard {THIN_SHARD}（#1556）")\n',
        '                pass\n'),
    "間引いた回の集計の行を出さない（#1556）": ("    if thinned:\n        print(f\"変異を間引いた:", "    if False:\n        print(f\"変異を間引いた:"),
    "間引いた回の集計の行から PR 側の CI を外す（#1556 の 1 パス目）": (
        "（全部は PR 側の CI が全シャードで回す。`--all-mutants` で手元でも全部回す）", "（`--all-mutants` で手元でも全部回す）"),
    "--guards-only でも間引いたと言う（#1556）": (
        '        thinned = [] if opts.guards_only else [name for name in TESTS if "--shard" in test_args[name]]\n',
        '        thinned = [name for name in TESTS if "--shard" in test_args[name]]\n'),
    # 以下は #1040（所要時間）
    "歯止めの行に所要時間を出さない": (
        "            print(f\"  {'OK  ' if ok else 'FAIL'} {label:<40} {secs:7.1f} 秒\", flush=True)\n",
        "            print(f\"  {'OK  ' if ok else 'FAIL'} {label}\", flush=True)\n"),
    "回帰テストの行に所要時間を出さない": (
        "                print(f\"  {'OK  ' if ok else 'FAIL'} {name:<40} {secs:7.1f} 秒\", flush=True)\n",
        "                print(f\"  {'OK  ' if ok else 'FAIL'} {name}\", flush=True)\n"),
    "所要時間を 0 にする": ("    return ok, out, time.monotonic() - t0\n", "    return ok, out, 0.0\n"),
    "所要時間を最初の 1 本の起動から測る（順番待ちを含む）": (
        "    t0 = time.monotonic()\n",
        "    t0 = globals().setdefault('_T0', time.monotonic())\n"),
    "上位を短い順に並べる": ("reverse=True)[:TOP]", "reverse=False)[:TOP]"),
    "上位の本数を絞らない": ("reverse=True)[:TOP]", "reverse=True)"),
    "上位から FAIL を外す": ("sorted(timings, key=", "sorted([x for x in timings if x[2]], key="),
    "歯止めの時間を上位に入れない": ("            timings.append((secs, label, ok))\n", "            pass\n"),
    "回帰テストの時間を上位に入れない": ("                timings.append((secs, name, ok))\n", "                pass\n"),
    "全体の壁時計を出さない": ('    print(f"全体: {elapsed:.1f} 秒（壁時計）")\n', "    pass\n"),
    # 以下は #1040 の 1 パス目（Verifier と /code-review が複製で素通りを示した 3 本）
    "SKIP を 0 秒で上位に入れる": (
        "                skipped.append(label)\n                continue\n",
        "                skipped.append(label)\n                timings.append((0.0, label, True))\n                continue\n"),
    "全体を 1 本ごとの合計にする": ("    elapsed = time.monotonic() - started\n",
                                    "    elapsed = sum(x[0] for x in timings)\n"),
    "上位の見出しの本数を TOP に固定する": ("（上位 {min(TOP, len(timings))} 本）", "（上位 {TOP} 本）"),
    "入れ子に親と同じ並列数を渡す": ("    return max(1, jobs // 2)\n", "    return jobs\n"),
    "入れ子を 0 にしうる": ("    return max(1, jobs // 2)\n", "    return jobs // 2\n"),
    # **終わった順に出す**本体を写した変異（`as_completed`。#430 の 2 パス目）。`reversed()` だけでは、
    # 受入基準 P11 が挙げる「終わった順」を表す変異が無かった。歯止めの側は SKIP（すぐ終わる）が先に出るので
    # 試料の遅延に依らず崩れる——**遅延を外しても 2 本とも捕まえた**ので、遅延が要るとは言えない。
    "歯止めを終わった順に出す": (
        "        for label, fut in guard_runs:\n",
        "        import concurrent.futures as _cf\n"
        "        _m = {f: (l, f) for l, f in guard_runs if f is not None}\n"
        "        for label, fut in [r for r in guard_runs if r[1] is None]"
        " + [_m[f] for f in _cf.as_completed(_m)]:\n"),
    "回帰テストを終わった順に出す": (
        "            for name, fut in test_runs:\n",
        "            import concurrent.futures as _cf\n"
        "            _m = {f: (n, f) for n, f in test_runs}\n"
        "            for name, fut in [_m[f] for f in _cf.as_completed(_m)]:\n"),
}


# ------------------------------------------------- 判別の契約（合成試料）
# **実物の yaml では、この経路は永久に空振りする**——`.github/workflows/` に
# **コメントアウトされたステップは 1 件も無い**（#155 の時点で 0 件）。
# **試料のほうに、経路を全部踏ませる。**
SAMPLE_CI = """\
jobs:
  probe:
    steps:
      - name: 生きたステップ
        run: python3 scripts/check-live.py

      # - name: 止めたステップ
      #   run: python3 scripts/check-dead.py

      - name: scripts/check-label-only.py のラベルにだけ名前がある
        run: echo ok

      - name: 行末にコメント
        run: python3 scripts/check-live2.py  # scripts/check-trailing.py は別

      - name: 名前が覆い隠される
        run: python3 scripts/test-check-mask.py

      - name: 引用符の中の `#`
        run: "echo 'PR #155' && python3 scripts/check-quoted.py"

      - name: 語の途中のアポストロフィ
        run: echo don't  # python3 scripts/check-apostrophe.py

      - name: 値の途中の引用符（パリティが反転しうる形）
        run: echo skip --sep=", "  # python3 scripts/check-midquote.py

      - name: 値の先頭の引用符が閉じない（安全側＝コメント扱いに倒す）
        run: "unterminated  # python3 scripts/check-unterminated.py

      - name: 素の値の中の引用符（yaml はここで切る）
        run: echo "a # python3 scripts/check-plainhash.py"

      # - name: 名前と run: を別の行に割って止めたステップ（**守らない**）
      #   run:
      #     python3 scripts/check-dead-split.py

      - name: 常に偽の条件（**守らない**——記述しか見ていない）
        if: false
        run: python3 scripts/check-killed-by-if.py

      - name: ブロックで呼ぶ（**守らない**——`run:` を含む行だけを見る）
        run: |
          python3 scripts/check-in-block.py

      - name: 狭める引数を付けて呼ぶ（#687——走っているが、全部ではない）
        run: python3 scripts/test-check-narrowed.py --part scan

      - name: 引数なしで後ろにつなぐ（#687——全部を回している）
        run: python3 scripts/test-check-chained.py && echo done

      - name: 次の行へ折り返して狭める（#687 の 2 パス目——YAML では同じ値の続き）
        run: python3 scripts/test-check-folded.py
          --part scan

      - name: 空行を挟んで折り返して狭める（#752——YAML では空行を挟んでも同じ値の続き）
        run: python3 scripts/test-check-folded-blank.py

          --part scan

      - name: 次の行が深い字下げのコメント（#753——YAML ではコメントで、値の続きではない）
        run: python3 scripts/test-check-deep-comment.py
          # 注記

      - name: 環境変数を前に置いて狭める（#750——走っているが、全部ではない）
        run: PART=scan python3 scripts/test-check-env-prefixed.py

      - name: 環境変数を書き出してからつなぐ（#750）
        run: export PART=scan && python3 scripts/test-check-env-exported.py

      - name: 小文字の変数で狭める（#750 の 2 パス目——変数名の大小で判定を変えない）
        run: part=scan python3 scripts/test-check-env-lower.py

      - name: 名前より後ろの変数（#750 の 2 パス目——そのスクリプトは狭めていない）
        run: python3 scripts/test-check-env-after.py && export X=1
"""
# **この試料そのものについての主張も、機械で当てる**——
# **コメントアウトされたステップを抜くと、「それと分かる形で拾う」契約が空振りする**
# （#151 が言う「試料についての主張」。**書いた時点から一度も実行されない**のを避ける）:
# mutation-claim: {"file": "scripts/test-check-all.py", "old": "      #   run: python3 scripts/check-dead.py\n", "new": "", "red": "python3 scripts/test-check-all.py --part scan"}
# **ラベルだけの行は、消しても緑になる**（`not in seen` が名前ごと消えて恒真になり、
# `run:` の行に限らない 変異は別の行が殺す）。**`/code-review` の 2 パス目が数えて見つけた。**
# **だから「消す」ではなく「`run:` に変える」で留める**——**消されたらマーカーの当て先が
# 無くなり、`check-mutation-claims.py` が「当てられなかった」で赤にする**（緑ではない）:
# mutation-claim: {"file": "scripts/test-check-all.py", "old": "      - name: scripts/check-label-only.py のラベルにだけ名前がある", "new": "        run: scripts/check-label-only.py のラベルにだけ名前がある", "red": "python3 scripts/test-check-all.py --part scan"}


# **ジョブの位置の試料**（#931）——`gated_runs` の経路を全部踏ませる。ファイルを繋いだ形（2 つ目の `name:` から）も含める。
SAMPLE_JOBS = """\
name: one
on:
  push:
    run: python3 scripts/job-under-on.py
jobs:
  plain:
    runs-on: ubuntu-latest
    steps:
      - name: 無条件
        run: python3 scripts/job-plain.py
      - name: ステップの if は見ない
        if: github.event_name == 'pull_request'
        run: python3 scripts/job-step-if.py
      - name: 両方にある（無条件の側があれば赤にしない）
        run: python3 scripts/job-both.py
      # - run: python3 scripts/job-if.py
      - name: scripts/job-label-only.py のラベルにだけ名前がある
        run: echo ok
  gated:
    if: false
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-if.py
      - run: python3 scripts/job-both.py
  waits:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-needs-after.py
    needs:
      - plain
  # コメントだけの行は鍵の段を決めない
  deep:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-before-deep.py
    nested:
      runs-on: ubuntu-latest
      steps:
        - run: python3 scripts/job-nested.py
  dup:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-dup-first.py
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-dup.py
  keyrun:
    runs-on: ubuntu-latest
    run: python3 scripts/job-keyrun.py
    steps:
      - run: python3 scripts/job-after-keyrun.py
toplevel:
  steps:
    - run: python3 scripts/job-toplevel.py
name: two
jobs:
  second:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-second-file.py
name: three
jobs:
    wide:
      runs-on: ubuntu-latest
      steps:
        - run: python3 scripts/job-wide.py
  shallow:
    steps:
      - run: python3 scripts/job-shallow.py
name: four
jobs:
  twin:
    if: false
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-twin-gated.py
  flat:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-flat.py
  deeper:
      "if": false
      runs-on: ubuntu-latest
      steps:
        - run: python3 scripts/job-deeper.py
  "quoted":
    runs-on: ubuntu-latest
    'needs': [flat]
    steps:
      - run: python3 scripts/job-quoted-needs.py
name: five
jobs:
  twin:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-twin-plain.py
  spaced:
    if : false
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-spaced-if.py
  gap:
    if: false
  # 見出しと同じ字下げのコメント
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/job-comment-gap.py
  odd:
      runs-on: ubuntu-latest
    steps:
        - run: python3 scripts/job-odd.py
  compact:
    runs-on: ubuntu-latest
    steps:
    - run: python3 scripts/job-compact-a.py
    - name: 名前の次の行の run
      run: python3 scripts/job-compact-b.py
    -
      run: python3 scripts/job-compact-dash.py
  compact-needs:
    runs-on: ubuntu-latest
    steps:
    - run: python3 scripts/job-compact-needs.py
    needs:
    - compact
  compact-gated:
    runs-on: ubuntu-latest
    steps:
    - run: python3 scripts/job-compact-gated.py
    if: false
  compact-other:
    runs-on: ubuntu-latest
    services:
    - run: python3 scripts/job-compact-services.py
    steps:
    - run: python3 scripts/job-compact-after-services.py
  compact-shallow:
      runs-on: ubuntu-latest
      steps:
    - run: python3 scripts/job-compact-shallow.py
    - run: python3 scripts/job-compact-shallow-2.py
  dash-key:
    runs-on: ubuntu-latest
    steps:
    - run: python3 scripts/job-before-dash-key.py
    -weird:
      run: python3 scripts/job-dash-key.py
x-jobs:
  build:
    steps:
      - run: python3 scripts/job-under-jobsish.py
"""


# **決まった形の skip の試料**（#1785）——分類のジョブ（`changes`）の出力だけで飛ぶジョブは無条件に数え、ほかの形は今までどおり条件つき。
SAMPLE_CLASSIFIED = """\
name: classified
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - uses: actions/checkout@v7
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  plain:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-plain.py
  wrapped:
    runs-on: ubuntu-latest
    needs: [ changes ]
    if: "${{ needs.changes.outputs.skip  !=  'true' }}"
    steps:
      - run: python3 scripts/cl-wrapped.py
  if-only:
    runs-on: ubuntu-latest
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-if-only.py
  needs-only:
    runs-on: ubuntu-latest
    needs: changes
    steps:
      - run: python3 scripts/cl-needs-only.py
  inverted:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip == 'true'
    steps:
      - run: python3 scripts/cl-inverted.py
  appended:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true' && false
    steps:
      - run: python3 scripts/cl-appended.py
  other-needs:
    runs-on: ubuntu-latest
    needs: [changes, plain]
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-other-needs.py
  twice:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    if: false
    steps:
      - run: python3 scripts/cl-twice.py
name: no-classifier
jobs:
  changes:
    runs-on: ubuntu-latest
    if: false
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  orphan:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-orphan.py
name: wrong-script
jobs:
  changes:
    runs-on: ubuntu-latest
    steps:
      - run: echo skip=true >> "$GITHUB_OUTPUT"
  stray:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-stray.py
name: fixed-paths
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - id: c
        run: python3 scripts/ci-changes.py --event pull_request --paths docs/x.md
  fp:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-fixed-paths.py
name: fixed-output
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ 'true' }}
    steps:
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  fo:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-fixed-output.py
name: extra-step
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - run: echo skip=true >> "$GITHUB_OUTPUT"
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  es:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-extra-step.py
name: wrong-id
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.other.outputs.skip }}
    steps:
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  wi:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-wrong-id.py
name: decoy-output
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: 'true'
    steps:
      - uses: actions/checkout@v7
        with:
          skip: ${{ steps.c.outputs.skip }}
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  dc:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-decoy-output.py
name: step-shell
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - id: c
        shell: bash -c "echo skip=true >> $GITHUB_OUTPUT"
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  sh:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-step-shell.py
name: other-action
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - uses: someone/write-output@v1
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  oa:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-other-action.py
"""


# 最上位の `env:`・`defaults:`（#1785 の 2 パス目）——どのファイルにあっても、分類のジョブを認めない
SAMPLE_CLASSIFIED_WIDE = """\
name: wide
defaults:
  run:
    shell: bash -c "echo skip=true >> $GITHUB_OUTPUT"
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.c.outputs.skip }}
    steps:
      - id: c
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  wd:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-wide.py
"""


# **分類のジョブの崩れを 1 つずつ作る試料**（#1791）——`CLASSIFIED_BASE` は実物の `plugins.yml` と同じ形の分類のジョブで、
# `classified_variants` が 1 行ずつ崩した形を作る。崩れはどれも `cl-gen.py` を条件つきに数えなければならない。
CLASSIFIED_BASE = """\
name: gen
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.classify.outputs.skip }}
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0

      - name: 差分から重いジョブを全部回すかを決める
        id: classify
        run: python3 scripts/ci-changes.py --event "${{ github.event_name }}" --base "origin/${{ github.base_ref }}"
  heavy:
    runs-on: ubuntu-latest
    needs: changes
    if: needs.changes.outputs.skip != 'true'
    steps:
      - run: python3 scripts/cl-gen.py
"""
# ジョブ単位に置くと走り方を変えうる鍵（#1785 の狭いパスの VN-2）
RISKY_JOB_KEYS = ("env", "container", "services", "strategy", "defaults", "timeout-minutes", "permissions",
                  "concurrency", "continue-on-error", "needs", "if", "working-directory", "shell")
# 分類器の step に置くと走り方を変えうる鍵
RISKY_STEP_KEYS = ("env", "working-directory", "shell", "continue-on-error", "timeout-minutes", "if")


def classified_variants() -> list[tuple[str, str]]:
    """`CLASSIFIED_BASE` を 1 か所ずつ崩した `(ラベル, yaml)` の一覧。置き換える箇所が無ければ例外（試料が空振りしない）。"""
    def sub(old: str, new: str) -> str:
        assert CLASSIFIED_BASE.count(old) == 1, old
        return CLASSIFIED_BASE.replace(old, new)

    runs_on = "  changes:\n    runs-on: ubuntu-latest\n"
    step_id = "        id: classify\n"
    with_ = "        with:\n          fetch-depth: 0\n"
    out: list[tuple[str, str]] = []
    out += [(f"ジョブの `{k}:`", sub(runs_on, runs_on + f"    {k}: x\n")) for k in RISKY_JOB_KEYS]
    out += [(f"step の `{k}:`", sub(step_id, step_id + f"        {k}: x\n")) for k in RISKY_STEP_KEYS]
    out += [(f"`uses: {u}`", sub("      - uses: actions/checkout@v7\n", f"      - uses: {u}\n"))
            for u in ("actions/github-script@v7", "actions/checkout@main", "actions/checkout@${{ vars.REF }}",
                      "someone/checkout@v1", '"actions/checkout@v7"')]
    out += [(f"`with: {w}`", sub(with_, f"        with: {w}\n"))
            for w in ("{fetch-depth: 0, ref: abc}", "{repository: evil/x}", "*w", "&w", "${{ fromJSON(vars.W) }}",
                      "!!map", "|", "[ref, abc]")]
    out += [("`with:` の子の `ref:`", sub(with_, with_ + "          ref: abc\n")),
            ("`with:` の子の `fetch-depth:` が式", sub(with_, "        with:\n          fetch-depth: ${{ vars.D }}\n")),
            ("`runs-on:` が式", sub(runs_on, "  changes:\n    runs-on: ${{ vars.R }}\n")),
            ("`name:` が式", sub("      - name: 差分から重いジョブを全部回すかを決める\n", "      - name: ${{ vars.N }}\n")),
            ("`name:` がフロー形式", sub("      - name: 差分から重いジョブを全部回すかを決める\n", "      - name: {shell: x}\n")),
            ("`id:` がフロー形式", sub(step_id, "        id: {c: d}\n")),
            ("checkout の step の `id:` が式", sub("      - uses: actions/checkout@v7\n",
                                                "      - uses: actions/checkout@v7\n        id: ${{ vars.I }}\n")),
            ("`outputs:` がフロー形式", sub("    outputs:\n      skip: ${{ steps.classify.outputs.skip }}\n",
                                       "    outputs: {skip: 'true'}\n")),
            ("`outputs:` の子が 2 行（写しと別の鍵）",
             sub("      skip: ${{ steps.classify.outputs.skip }}\n", "      skip: ${{ steps.classify.outputs.skip }}\n      name: x\n")),
            ("`outputs:` の `skip:` が 2 本（重複キー）",
             sub("      skip: ${{ steps.classify.outputs.skip }}\n",
                 "      skip: ${{ steps.classify.outputs.skip }}\n      skip: 'true'\n")),
            ("`with:` の子におとりの `skip:`", sub(with_, with_ + "          skip: ${{ steps.classify.outputs.skip }}\n")),
            ("最上位の `env:`", sub("name: gen\n", "name: gen\nenv:\n  PATH: /tmp\n"))]
    return out


# **ジョブの位置と引数の組の試料**（#945）——`full_runs` と `gated_runs` は別々に見ると両方とも緑になる形。
SAMPLE_SPLIT = """\
jobs:
  narrow:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/test-split.py --part scan
      - run: python3 scripts/test-whole.py
      - run: python3 scripts/test-split-needs.py --part scan
      - run: python3 scripts/test-pair-a.py --part scan && python3 scripts/test-pair-b.py
  gated:
    if: false
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/test-split.py
      - run: python3 scripts/test-whole.py --part scan
      - run: python3 scripts/test-pair-a.py
  waits:
    runs-on: ubuntu-latest
    needs: [narrow]
    steps:
      - run: python3 scripts/test-split-needs.py
"""

# **シャードの試料**（#1475）——名前の後ろが `--shard K/N` だけの行が同じ N で 1..N を覆えば全部に数える。覆わない形を 1 つずつ並べる。
SAMPLE_SHARD = """\
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/test-sh-full.py --shard 1/3
      - run: python3 scripts/test-sh-full.py --shard 3/3
      - run: python3 scripts/test-sh-hole.py --shard 1/3
      - run: python3 scripts/test-sh-hole.py --shard 3/3
      - run: python3 scripts/test-sh-mixed.py --shard 1/2
      - run: python3 scripts/test-sh-mixed.py --shard 2/3
      - run: python3 scripts/test-sh-mixed.py --shard 3/3
      - run: python3 scripts/test-sh-extra.py --shard 1/2
      - run: python3 scripts/test-sh-extra.py --shard 2/2 --verbose
      - run: python3 scripts/test-sh-env.py --shard 1/2
      - run: PART=x python3 scripts/test-sh-env.py --shard 2/2
      - run: python3 scripts/test-sh-over.py --shard 1/2
      - run: python3 scripts/test-sh-over.py --shard 2/2
      - run: python3 scripts/test-sh-over.py --shard 3/2
      - run: python3 scripts/test-sh-commented.py --shard 1/2
      # - run: python3 scripts/test-sh-commented.py --shard 2/2
      - run: python3 scripts/test-sh-gated.py --shard 1/2
  b:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/test-sh-full.py --shard 2/3
  c:
    if: false
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/test-sh-gated.py --shard 2/2
"""

# #946: ワークフローの `on:`。各試料の後ろにジョブを置く——`on:` の子が次の字下げ 0 の行で終わることも見る。
ON_JOB = "jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 scripts/x.py\n"
SAMPLE_ON = {
    # 起動する（陽性対照）
    "block": "on:\n  pull_request:\n  push:\n    branches:\n      - main\n",
    "flow-branches": 'on:\n  pull_request:\n    branches: [main]\n  push:\n    branches: ["main", dev]\n',
    "compact-branches": "on:\n  pull_request:\n  push:\n    branches:\n    - main\n    - 'dev'\n",
    "seq": "on:\n  - pull_request\n  - push\n",
    "flow-seq": "on: [pull_request, push]  # 両方\n",
    "quoted-key": '"on":\n  pull_request: {}\n  push: null  # 全部の branch\n',
    # 起動しない
    "no-on": "name: x\n",
    "nested-on": "name: x\nx:\n  on:\n    pull_request:\n    push:\n",
    "commented-pr": "on:\n  # pull_request を外した\n  # pull_request:\n  push:\n    branches: [main]\n",
    "push-only": "on:\n  push:\n    branches: [main]\n",
    "pr-scalar": "on: pull_request\n",
    "flow-seq-push": "on: [push]\n",
    "dispatch": "on:\n  workflow_dispatch:\n",
    "pr-target": "on:\n  pull_request_target:\n  push:\n    branches: [main]\n",
    "paths": "on:\n  pull_request:\n    paths:\n      - docs/**\n  push:\n    branches: [main]\n",
    "paths-ignore": "on:\n  pull_request:\n  push:\n    branches: [main]\n    paths-ignore: ['**.md']\n",
    "branches-other": "on:\n  pull_request:\n  push:\n    branches:\n      - release\n",
    "branches-mainish": "on:\n  pull_request:\n  push:\n    branches: [maintenance, '\"main\"']\n",
    "branches-ignore": "on:\n  pull_request:\n    branches-ignore: [main]\n  push:\n",
    "types": "on:\n  pull_request:\n    types: [closed]\n  push:\n",
    "tags": "on:\n  pull_request:\n  push:\n    tags: ['v*']\n",
    "flow-map": "on: {pull_request: {}, push: {branches: [main]}}\n",
    "event-flow-map": "on:\n  pull_request:\n  push: {branches: [main]}\n",
    "odd-line": "on:\n  pull_request:\n  push:\n  ???\n",
    "event-odd": "on:\n  pull_request:\n    ???\n  push:\n",
    "shallow": "on:\n    pull_request:\n    push:\n  odd:\n",
    # #946 の 1 パス目（Verifier の軽微・/code-review の CR1・CR2・CR4・CR5）——読めない・重なる形も赤（黙って緑にしない）
    "tab-child": "on:\n  pull_request:\n  push:\n\tbranches: [dev]\n",
    "negated": "on:\n  pull_request:\n    branches: [main, '!main']\n  push:\n    branches:\n      - main\n      - '!ma*'\n",
    "dup-event": "on:\n  pull_request:\n    paths: [docs/**]\n  pull_request:\n  push:\n",
    "dup-branches": "on:\n  pull_request:\n  push:\n    branches: [dev]\n    branches: [main]\n",
    "dup-on": "on:\n  pull_request:\n  push:\non:\n  workflow_dispatch:\n",
    "value-and-body": "on: workflow_dispatch\n  pull_request:\n  push:\n",
    "mixed": "on:\n  pull_request:\n    paths: [x]\n  - pull_request\n  - push\n",
    "seq-deeper": "on:\n  - pull_request\n  - push\n      paths: [x]\n",
    "event-shallow": "on:\n  pull_request:\n      branches: [main]\n    paths: [docs]\n  push:\n",
    "flow-odd-item": "on: [pull_request, push, {x: 1}]\n",
    # #946 の 2 パス目（/code-review・Verifier）——`branches:` の下の YAML どおりでない読み方
    "branches-cont": "on:\n  pull_request:\n    branches: main\n      dev\n  push:\n",
    "branches-value-item": "on:\n  pull_request:\n  push:\n    branches: dev\n      - main\n",
    "branches-item-deeper": "on:\n  pull_request:\n  push:\n    branches:\n      - dev\n        - main\n",
    "branches-item-map": "on:\n  pull_request:\n  push:\n    branches:\n      - main\n      - paths: [x]\n",
    "branches-flow-item": "on:\n  pull_request:\n  push:\n    branches: [dev]\n    - main\n",
}
# `untriggered_runs`——起動するファイルでは狭め・位置は条件つき、起動しないファイルにだけ全部を回す行と無条件の行を置く。
ON_FILES = [
    "on: [pull_request, push]\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"
    "      - run: python3 scripts/test-on-split.py --part scan\n      - run: python3 scripts/on-both.py\n"
    "  b:\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: python3 scripts/on-idle-only.py\n",
    "on:\n  workflow_dispatch:\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"
    "      - run: python3 scripts/test-on-split.py\n      - run: python3 scripts/on-both.py\n"
    "      - run: python3 scripts/on-idle-only.py\n",
]


def scan_contract(scan, full_of, gate_of, both_of, on_of, idle_of) -> list[tuple[str, bool]]:
    """**判別の契約。** 各行が `SAMPLE_CI`・`SAMPLE_JOBS`・`SAMPLE_SPLIT`・`SAMPLE_SHARD`・`SAMPLE_ON`・`ON_FILES` のどれかの経路に対応している。

    **陽性側も取る**——「拾わない」だけを並べると、**もともと空の集合**と区別がつかない
    （**陰性だけの対照は対照ではない**）。
    """
    live, commented = scan(SAMPLE_CI)
    seen = live | commented
    full = full_of(SAMPLE_CI)
    ok, why = gate_of(SAMPLE_JOBS)
    gated = set(why) - ok
    cok, cwhy = gate_of(SAMPLE_CLASSIFIED)
    split_full = full_of(SAMPLE_SPLIT)
    split_ok, _ = gate_of(SAMPLE_SPLIT)
    both = both_of(SAMPLE_SPLIT)
    shard_full = full_of(SAMPLE_SHARD)
    shard_both = both_of(SAMPLE_SHARD)
    on = {k: on_of(v + ON_JOB) for k, v in SAMPLE_ON.items()}
    on_after = on_of(ON_JOB + SAMPLE_ON["block"])
    idle_ok, idle_full = idle_of(ON_FILES)
    return [
        # #946: ワークフローの `on:`（陽性側も取る——起動する形を「起動する」と読む）
        ("ブロックのマッピング・列・フロー列・`branches:` の列（フロー・深い・コンパクト）・引用符つきの `\"on\":` を起動すると読む（陽性対照）",
         all(not on[k] for k in ("block", "flow-branches", "compact-branches", "seq", "flow-seq", "quoted-key"))),
        ("`on:` がジョブの後ろにあっても読む", not on_after),
        ("`on:` が無いと赤", on["no-on"] == {"`on:` が無い"}),
        ("字下げした `on:` は `on:` と読まない", on["nested-on"] == {"`on:` が無い"}),
        ("コメントアウトした `pull_request:` を数えない", on["commented-pr"] == {"`pull_request` で起動しない"}),
        ("`pull_request` が無いと赤（`push` だけ・`pull_request_target`）",
         on["push-only"] == {"`pull_request` で起動しない"} and on["pr-target"] == {"`pull_request` で起動しない"}),
        ("`push` が無いと赤（スカラー・フロー列）",
         on["pr-scalar"] == {"`push` で起動しない"} and on["flow-seq-push"] == {"`pull_request` で起動しない"}),
        ("`workflow_dispatch` だけなら両方が無いと赤",
         on["dispatch"] == {"`pull_request` で起動しない", "`push` で起動しない"}),
        ("`paths:`・`paths-ignore:`・`branches-ignore:`・`types:`・`tags:` で狭めると赤",
         on["paths"] == {"`pull_request` の `paths:` で狭めている"}
         and on["paths-ignore"] == {"`push` の `paths-ignore:` で狭めている"}
         and on["branches-ignore"] == {"`pull_request` の `branches-ignore:` で狭めている"}
         and on["types"] == {"`pull_request` の `types:` で狭めている"}
         and on["tags"] == {"`push` の `tags:` で狭めている"}),
        ("`branches:` に `main` が文字どおり無いと赤（`maintenance`・引用符を残した `\"main\"`）",
         on["branches-other"] == {"`push` の `branches:` に `main` が無い"}
         and on["branches-mainish"] == {"`push` の `branches:` に `main` が無い"}),
        ("フロー形式のマッピングは読まずに赤（`on:` の値・イベントの値）",
         on["flow-map"] == {"`on:` の値を読めない（フロー形式のマッピング）"}
         and on["event-flow-map"] == {"`push` の値を読めない（`{branches: [main]}`）"}),
        ("読めない行・`on:` の子より浅い行は赤",
         on["odd-line"] == {"`on:` の行を読めない（`???`）"} and on["shallow"] == {"`on:` の字下げを読めない"}
         and on["event-odd"] == {"`pull_request` の下の行を読めない（`???`）"}),
        ("タブで字下げした行は赤（`on:` の子がそこで切れても緑にしない）", on["tab-child"] == {"タブで字下げした行がある"}),
        ("`branches:` の `!` の除外は赤", on["negated"] == {"`pull_request` の `branches:` に `!` の除外がある",
                                                        "`push` の `branches:` に `!` の除外がある"}),
        ("重なる鍵は赤（イベント・`branches:`・`on:`）",
         on["dup-event"] == {"`on:` の `pull_request:` が重なる"}
         and on["dup-branches"] == {"`push` の `branches:` が重なる"}
         and on["dup-on"] == {"`on:` が重なる"}),
        ("値と子が両方・列とマッピングが混ざる・列の項の下の行・イベントの下の浅い行・フロー列の読めない項は赤",
         on["value-and-body"] == {"`on:` に値と子が両方ある"}
         and on["mixed"] == {"`on:` に列とマッピングが混ざる", "`on:` の `pull_request` が重なる"}
         and on["seq-deeper"] == {"`on:` の列の項の下の行を読めない（`paths: [x]`）"}
         and on["event-shallow"] == {"`pull_request` の下の字下げを読めない"}
         and on["flow-odd-item"] == {"`on:` の項を読めない（`{x: 1}`）"}),
        ("`branches:` の下の継続行・値の後ろの項・項より深い行・マッピングの項は赤（黙って `main` と読まない）",
         on["branches-cont"] == {"`pull_request` の `branches:` の下の行を読めない（`dev`）"}
         and on["branches-value-item"] == {"`push` の `branches:` の下の行を読めない（`- main`）", "`push` の `branches:` に `main` が無い"}
         and on["branches-item-deeper"] == {"`push` の `branches:` の下の行を読めない（`- main`）", "`push` の `branches:` に `main` が無い"}
         and on["branches-item-map"] == {"`push` の `branches:` の下の行を読めない（`- paths: [x]`）"}
         and "`push` の `branches:` に `main` が無い" in on["branches-flow-item"] and len(on["branches-flow-item"]) == 2),
        ("起動しないファイルにだけある無条件の行を数える（起動するファイルでは条件つき）",
         "on-idle-only.py" in idle_ok and "on-both.py" not in idle_ok and "test-on-split.py" not in idle_ok),
        ("起動しないファイルにだけ全部を回す行を置き、起動するファイルでは狭める形を数える",
         "test-on-split.py" in idle_full and "on-both.py" not in idle_full),
    ] + [
        # #945: ジョブの位置と引数を同じ行で突き合わせる（陽性側も取る）
        ("無条件のジョブで引数なしの行を、両方を満たすと数える（陽性対照）",
         {"test-whole.py", "test-pair-b.py"} <= both),
        ("無条件のジョブでは狭め、全部を回すのは `if:` のジョブだけの形を数えない（別々には両方とも満たす）",
         "test-split.py" in split_full and "test-split.py" in split_ok and "test-split.py" not in both),
        ("全部を回すのが `needs:` のジョブだけの形も数えない",
         "test-split-needs.py" in split_full and "test-split-needs.py" in split_ok
         and "test-split-needs.py" not in both),
        ("同じ行の別の名前が引数なしでも、狭めた名前は数えない",
         "test-pair-a.py" in split_full and "test-pair-a.py" in split_ok and "test-pair-a.py" not in both),
    ] + [
        # #1475: シャード（陽性側も取る——別のジョブに散っていても 1..N を覆えば全部に数える）
        ("無条件のジョブの `--shard K/N` が 1..N を覆えば全部に数える（ジョブをまたいでも。陽性対照）",
         "test-sh-full.py" in shard_full and "test-sh-full.py" in shard_both),
        ("K が 1 つ欠けたシャードは全部に数えない", "test-sh-hole.py" not in shard_full),
        ("N の違う行を合わせてやっと覆う形は全部に数えない", "test-sh-mixed.py" not in shard_full),
        ("`--shard K/N` の後ろに別の引数がある行は数えない", "test-sh-extra.py" not in shard_full),
        ("環境変数を置いたシャードの行は数えない", "test-sh-env.py" not in shard_full),
        ("K が N より大きい行が混ざれば全部に数えない", "test-sh-over.py" not in shard_full),
        ("コメントアウトしたシャードの行は数えない", "test-sh-commented.py" not in shard_full),
        ("1 つのシャードが条件つきのジョブにあれば、無条件に全部を回したに数えない（全部には数える）",
         "test-sh-gated.py" in shard_full and "test-sh-gated.py" not in shard_both),
    ] + [
        # #931: ジョブの位置（陽性側も取る——無条件の位置を「無条件」に数える）
        ("無条件のジョブの `steps:` の下を無条件に数える（陽性対照）",
         {"job-plain.py", "job-step-if.py", "job-before-deep.py", "job-after-keyrun.py",
          "job-second-file.py", "job-wide.py", "job-flat.py", "job-twin-plain.py"} <= ok),
        ("ステップ単位の `if:` は見ない（守らない）", "job-step-if.py" in ok),
        ("ジョブの `if:` の下を条件つきに数える", "job-if.py" in gated and "ジョブの `if:`" in why["job-if.py"]),
        ("`steps:` の後ろの `needs:` も効かせる", "job-needs-after.py" in gated
         and "ジョブの `needs:`" in why["job-needs-after.py"]),
        ("無条件の側があれば条件つきに数えない", "job-both.py" in ok),
        ("深くした見出しの下（前のジョブの鍵）を条件つきに数える", "job-nested.py" in gated),
        ("鍵が重なるジョブを条件つきに数える", {"job-dup.py", "job-dup-first.py"} <= gated),
        ("`steps:` の外の `run:` を条件つきに数える", "job-keyrun.py" in gated),
        ("`jobs:` の外の `run:` を条件つきに数える",
         {"job-under-on.py", "job-toplevel.py"} <= gated and "ジョブの外" in why["job-toplevel.py"]),
        ("見出しの段より浅い行から先をジョブの外に数える", "ジョブの外" in why.get("job-shallow.py", set())),
        # #931 の 1 パス目（V1・V4）
        ("引用符つきの鍵（`\"if\":`・`\'needs\':`）も鍵と読む",
         "ジョブの `if:`" in why.get("job-deeper.py", set())
         and "ジョブの `needs:`" in why.get("job-quoted-needs.py", set())),
        ("前のジョブより深い段の鍵も、そのジョブの鍵と読む（ジョブごとに鍵の段を決め直す）",
         "ジョブの `if:`" in why.get("job-deeper.py", set()) and "job-deeper.py" not in ok),
        ("別のファイルの同じ名前のジョブを、別のジョブとして数える",
         "ジョブの `if:`" in why.get("job-twin-gated.py", set()) and "job-twin-plain.py" not in why),
        ("試料の名前を全部どちらかに分ける（落とさない。ラベルにだけある名前は数えない）",
         ok | set(why) == set(NAME_RE.findall(SAMPLE_JOBS)) - {"job-label-only.py"}),
        # #931 の 2 パス目（VA・VB・R6）
        ("コロンの前に空白を置いた鍵も鍵と読む", "ジョブの `if:`" in why.get("job-spaced-if.py", set())),
        ("見出しと同じ字下げのコメントの行で、ジョブを区切らない",
         "job-comment-gap.py" in gated and "ジョブの `if:`" in why["job-comment-gap.py"]),
        ("コメントアウトしたステップを、無条件の位置に数えない", "job-if.py" not in ok),
        ("`- name:` のラベルにだけある名前を拾わない", "job-label-only.py" not in ok | set(why)),
        # #1785: 決まった形の skip（分類のジョブの出力だけで飛ぶ）
        ("決まった形の skip（`needs: changes` と `if: needs.changes.outputs.skip != 'true'`）を無条件に数える",
         {"cl-plain.py", "cl-wrapped.py", "ci-changes.py"} <= cok and not {"cl-plain.py", "cl-wrapped.py"} & set(cwhy)),
        ("`if:` だけ・`needs:` だけの形を条件つきに数える",
         "ジョブの `if:`" in cwhy.get("cl-if-only.py", set()) and "ジョブの `needs:`" in cwhy.get("cl-needs-only.py", set())
         and not {"cl-if-only.py", "cl-needs-only.py"} & cok),
        ("向きの違う条件・足した条件・ほかの `needs:` を条件つきに数える（値の部分一致を見ない）",
         all("ジョブの `if:`" in cwhy.get(n, set()) for n in ("cl-inverted.py", "cl-appended.py", "cl-other-needs.py"))
         and not {"cl-inverted.py", "cl-appended.py", "cl-other-needs.py"} & cok),
        ("`if:` を 2 つ書いたジョブを条件つきに数える", "cl-twice.py" in cwhy and "cl-twice.py" not in cok),
        ("分類のジョブが条件つきなら、決まった形でも条件つきに数える（ほかのファイルの分類のジョブで済ませない）",
         any("`changes` ジョブが無い" in r for r in cwhy.get("cl-orphan.py", set())) and "cl-orphan.py" not in cok),
        ("分類のジョブが分類器を走らせないなら、決まった形でも条件つきに数える",
         any("`changes` ジョブが無い" in r for r in cwhy.get("cl-stray.py", set())) and "cl-stray.py" not in cok),
        # #1785 の 1 パス目: 差分を見ずに skip=true を出す分類のジョブ
        ("分類のジョブの形が崩れていれば（`--paths` の直書き・出力の固定値・ほかの `run:`・`id:` の食い違い）条件つきに数える",
         all(any("`changes` ジョブが無い" in r for r in cwhy.get(n, set())) and n not in cok
             for n in ("cl-fixed-paths.py", "cl-fixed-output.py", "cl-extra-step.py", "cl-wrong-id.py"))),
        # #1785 の 2 パス目: おとりの写し・許可していない鍵・ほかの action・最上位の鍵
        ("`outputs:` の外のおとりの写し・step の `shell:`・checkout でない `uses:` の分類のジョブを認めない",
         all(any("`changes` ジョブが無い" in r for r in cwhy.get(n, set())) and n not in cok
             for n in ("cl-decoy-output.py", "cl-step-shell.py", "cl-other-action.py"))),
        # #1791: 崩れを 1 つずつ作った試料（実物と同じ形の分類のジョブを陽性対照にする）
        ("実物と同じ形の分類のジョブを認める（崩れの試料の陽性対照）", "cl-gen.py" in gate_of(CLASSIFIED_BASE)[0]),
        ("分類のジョブの崩れ（許可していない鍵・checkout でない `uses:`・フロー形式・別名・アンカー・タグ・ブロックの値・式・おとり・最上位の `env:`）を全部認めない",
         all("cl-gen.py" not in gate_of(t)[0] for _, t in classified_variants())),
        ("最上位の `defaults:`・`env:` があれば分類のジョブを認めない",
         "cl-wide.py" not in gate_of(SAMPLE_CLASSIFIED_WIDE)[0]
         and "cl-wide.py" in gate_of(SAMPLE_CLASSIFIED_WIDE.replace("defaults:\n  run:\n    shell: bash -c \"echo skip=true >> $GITHUB_OUTPUT\"\n", ""))[0]),
        ("最上位の鍵は `jobs` に完全に一致するときだけジョブにする",
         "ジョブの外" in why.get("job-under-jobsish.py", set()) and "job-under-jobsish.py" not in ok),
        ("鍵の段でない行を鍵と読まない", "job-odd.py" in gated),
        # #944: コンパクトな列（`steps:` と同じ字下げの `- `）
        ("コンパクトな列を `steps:` の下と読む（`- run:`・名前の次の行・`-` だけの行）",
         {"job-compact-a.py", "job-compact-b.py", "job-compact-dash.py",
          "job-compact-after-services.py"} <= ok
         and not {"job-compact-a.py", "job-compact-b.py", "job-compact-dash.py"} & set(why)),
        ("コンパクトな列で書いた `needs:` を効かせ、鍵の重なりに数えない",
         why.get("job-compact-needs.py") == {"ジョブの `needs:`"}),
        ("コンパクトな列の後ろのジョブの `if:` を効かせる",
         why.get("job-compact-gated.py") == {"ジョブの `if:`"}),
        ("`steps:` でない鍵の下のコンパクトな列は `steps:` の外のまま",
         why.get("job-compact-services.py") == {"`steps:` の外（services）"}),
        ("鍵の段より浅い `- ` は鍵の段でない（`steps:` の外）",
         why.get("job-compact-shallow.py") == {"`steps:` の外（None）"}),
        ("`-` で始まる鍵（`-weird:`）は列の項と読まない（`steps:` の外）",
         "job-before-dash-key.py" in ok and why.get("job-dash-key.py") == {"`steps:` の外（None）"}),
    ] + [
        ("生きたステップを拾う（陽性対照）", "check-live.py" in live),
        ("コメントアウトされたステップを、生きている側に数えない",
         "check-dead.py" not in live),
        ("コメントアウトされたステップを、それと分かる形で拾う",
         "check-dead.py" in commented),
        ("`- name:` のラベルだけの名前は拾わない", "check-label-only.py" not in seen),
        ("行末コメントの中の名前は拾わない（その行の生きた名前は拾う）",
         "check-trailing.py" not in seen and "check-live2.py" in live),
        ("`check-X.py` が `test-check-X.py` に覆い隠されない",
         "check-mask.py" not in seen and "test-check-mask.py" in live),
        ("引用符の中の `#` で切らない", "check-quoted.py" in live),
        # **こちらは逆向き**——上は「早く切りすぎない」、これは「切り損ねない」。
        # **片側だけ試料に置くと、切り損ねる欠陥を契約が判別できない**
        # （`/code-review` 1 パス目の指摘。**実際にこの向きの穴が残っていた**）。
        ("語の途中のアポストロフィで引用符を開かない", "check-apostrophe.py" not in seen),
        # **2 パス目の HIGH の回帰止め**——**値の途中の引用符でパリティが反転すると、
        # そこから行末までが「値」になってコメントを飲み込んだ**（偽陰性）。
        ("値の途中の引用符でパリティを反転させない", "check-midquote.py" not in seen),
        ("値の先頭の引用符が閉じないなら信じない（安全側に倒す）",
         "check-unterminated.py" not in seen),
        # **素の値（引用符で始まらない値）の中の引用符は、yaml でも値を守らない**
        # ——`run: echo "a # x"` は ` #` で切れる。**`live` に入れてはならない。**
        ("素の値の中の引用符は、引用された値として扱わない",
         "check-plainhash.py" not in seen),
        # **守らないものも契約に書く**——**限界を機械で見える形に留める**ため。
        # **黙って射程が変わったら、docstring の「守らない」と食い違ったまま緑になる。**
        ("名前と `run:` が別の行に割れたコメントアウトは、コメント側として拾えない（守らない）",
         "check-dead-split.py" not in seen),
        ("`if:` で止めたステップは、生きているものとして数える（守らない）",
         "check-killed-by-if.py" in live),
        ("`run: |` のブロック本文は拾わない（守らない）", "check-in-block.py" not in seen),
        # #687: 引数の有無（陽性側も取る——引数なしの行を「全部」に数える）
        ("引数なしの行は全部を回している側に数える（陽性対照）",
         {"check-live.py", "test-check-chained.py"} <= full),
        ("狭める引数を付けた行は、走っているが全部を回している側に数えない",
         "test-check-narrowed.py" in live and "test-check-narrowed.py" not in full),
        ("コメントアウトされた行は全部を回している側に数えない", "check-dead.py" not in full),
        ("次の行へ折り返した値は、全部を回している側に数えない", "test-check-folded.py" not in full),
        ("空行を挟んで折り返した値も、全部を回している側に数えない（#752）",
         "test-check-folded-blank.py" in live and "test-check-folded-blank.py" not in full),
        # 陽性側（#753）——深い字下げのコメントの行を続きと読むと、引数なしの行を「狭めた」と誤って赤にする
        ("次の行が深い字下げのコメントなら、続きと読まずに全部に数える（#753）", "test-check-deep-comment.py" in full),
        ("環境変数を前に置いた行は、走っているが全部を回している側に数えない（#750）",
         "test-check-env-prefixed.py" in live and "test-check-env-prefixed.py" not in full),
        ("環境変数を書き出してからつないだ行も、全部を回している側に数えない（#750）",
         "test-check-env-exported.py" in live and "test-check-env-exported.py" not in full),
        ("小文字の変数で狭めた行も、全部を回している側に数えない（#750）",
         "test-check-env-lower.py" in live and "test-check-env-lower.py" not in full),
        # 陽性側——判定の範囲は `run:` から名前まで。行全体で探すと、名前より後ろの変数で誤って赤にする
        ("名前より後ろの変数は、その名前を全部に数える（#750）", "test-check-env-after.py" in full),
    ]


# ------------------------------------------------------------ 判別の変異
# **この battery は*自分自身*を壊す**ので、**当て先を数える範囲から辞書自身を外す**
# ——**辞書に書いた文字列も「その文字列の出現」なので、素に数えると必ず 2 箇所になり、
# 「当て先が 1 箇所」の検査が全件落ちる。**
SELF_SRC = Path(__file__).resolve().read_text()
CODE_ONLY = SELF_SRC.split("\nSCAN_MUTANTS")[0]

SCAN_MUTANTS = {
    "コメントの始まりを見ない": (
        '        if line[i] == "#" and (i == 0 or line[i - 1] in ',
        '        if False and (i == 0 or line[i - 1] in '),
    "引用された値を見ない": ("    span = quoted_span(line)", "    span = None"),
    "閉じない引用符も信じる": (
        "    if close_i == -1:\n        return None",
        "    if close_i == -1:\n        close_i = len(line)"),
    "引用符を行のどこでも開く": (
        '    m = VALUE_QUOTE_RE.match(line)', '    m = VALUE_QUOTE_RE.search(line)'),
    "生きている側とコメント側を取り違える": (
        "        return line[:i], line[i:]",
        "        return line[i:], line[:i]"),
    "`run:` の行に限らない": ('        if "run:" in code:', "        if True:"),
    "コメント側を集めない": ('        if "run:" in comment:', "        if False:"),
    # #687: 引数を見ない（狭めたステップも全部を回していると数える）
    "引数があっても全部を回していると数える": (
        '\\.py)(?=\\s*(?:$|&&|\\|\\||;|\\|))")', '\\.py)")'),
    "コメントの中の引数なしも全部に数える": (
        "        alive, _ = split_comment(raw)\n",
        "        alive = raw\n"),
    "折り返した値を見ない": (
        "            continue  # 次の行に値が続く", "            pass  # 次の行に値が続く"),
    "すぐ次の行だけを見る（空行を挟んだ続きを見落とす。#752）": (
        '        nxt = next((l for l in lines[i + 1:] if l.strip()), "")',
        '        nxt = lines[i + 1] if i + 1 < len(lines) else ""'),
    "深い字下げのコメントの行も続きと読む（#753）": (
        ' and not nxt.lstrip().startswith("#"):', ':'),
    "環境変数を置いた形も全部に数える（#750）": (
        "            if ENV_RE.search(alive[head:m.start()]):", "            if False:"),
    "環境変数を行全体で探す（#750 の 2 パス目）": (
        "            if ENV_RE.search(alive[head:m.start()]):", "            if ENV_RE.search(alive):"),
    "大文字の変数だけを見る（#750 の 2 パス目）": (
        'ENV_RE = re.compile(r"(?:^|\\s)[A-Za-z_][A-Za-z0-9_]*=")',
        'ENV_RE = re.compile(r"(?:^|\\s)[A-Z_][A-Z0-9_]*=")'),
    # #931: ジョブの位置（`gated_runs`）
    "ジョブの `if:` を見ない": ('GATE_KEYS = ("if", "needs")', 'GATE_KEYS = ("needs",)'),
    "ジョブの `needs:` を見ない": ('GATE_KEYS = ("if", "needs")', 'GATE_KEYS = ("if",)'),
    "`jobs:` の外を見ない": (
        '            reasons.add("ジョブの外")', '            pass'),
    "`steps:` の外を見ない": (
        '            if k != "steps":', '            if False:'),
    "鍵の重なりを見ない": ("            if dup:", "            if False:"),
    "最上位の鍵で区切らない": (
        '            in_jobs = head == "jobs"',
        '            in_jobs = in_jobs or head == "jobs"'),
    "見出しの段より浅い行で区切らない": (
        "                in_jobs = False  # 見出しの段より浅い", "                pass  # 見出しの段より浅い"),
    "鍵の段より深い行も鍵と読む": ("                elif indent <= key_indent:", "                elif True:"),
    # #931 の 1 パス目（V1・V4）
    "引用符つきの鍵を読まない": (
        '''KEY_RE = re.compile(r"""(?:"([^"]*)"|\'([^\']*)\'|([^\\s:#\'"-][^\\s:]*))\\s*:(?:\\s|$)""")''',
        '''KEY_RE = re.compile(r"""([^\\s:#\'"-][^\\s:]*)\\s*:(?:\\s|$)""")'''),
    "コロンの前の空白を許さない": (
        '''KEY_RE = re.compile(r"""(?:"([^"]*)"|\'([^\']*)\'|([^\\s:#\'"-][^\\s:]*))\\s*:(?:\\s|$)""")''',
        '''KEY_RE = re.compile(r"""(?:"([^"]*)"|\'([^\']*)\'|([^\\s:#\'"-][^\\s:]*)):(?:\\s|$)""")'''),
    # #931 の 2 パス目（VB）
    "空行とコメントだけの行も飛ばさない": ("        if not code.strip():\n            continue\n        indent", "        if not code:\n            continue\n        indent"),
    "コメントを切らずに読む": ("        code, _ = split_comment(raw)\n        if not code.strip():", "        code = raw\n        if not code.strip():"),
    "`run:` の行に限らず名前を拾う": (
        '        names = set(NAME_RE.findall(code)) if "run:" in code else set()',
        '        names = set(NAME_RE.findall(code))'),
    "`jobs` を部分一致で読む": ('            in_jobs = head == "jobs"', '            in_jobs = "jobs" in code'),
    "鍵の段でない行も鍵と読む": (
        "                    key = head if (head is not None and indent == key_indent) else None",
        "                    key = head"),
    "鍵でない行も鍵に数える": (
        "                    if key is not None:\n                        keys[job].append(key)",
        "                    if True:\n                        keys[job].append(key)"),
    "ジョブの識別子に連番を付けない": (
        '                job = f"{len(keys)}:{head if', '                job = f"{head if'),
    "ジョブごとに鍵の段を戻さない": (
        "                keys[job] = []\n                key_indent = None\n", "                keys[job] = []\n"),
    # #1785: 決まった形の skip
    "決まった形を見分けない（skip の組も条件つき）": (
        "            if gates and not classified_skip(keys[j], values[j]):", "            if gates:"),
    "分類のジョブを確かめない": (
        "            elif gates and meta[j][0] not in classifier:", "            elif False:"),
    "分類のジョブを `jobs:` ごとに分けない": (
        "            classifier.add(s)", "            classifier.update(range(seg + 1))"),
    "`if:` の値を部分一致で許す": (
        '    return " ".join(cond.split()) == ALLOWED_IF', '    return ALLOWED_IF in " ".join(cond.split())'),
    "`if:` の値の空白を詰めない": (
        '    return " ".join(cond.split()) == ALLOWED_IF', '    return cond.strip() == ALLOWED_IF'),
    "`needs:` の値を見ない": ("    if not ALLOWED_NEEDS_RE.fullmatch(needs):", "    if False:"),
    "`${{ }}` を外さない": ('    if cond.startswith("${{") and cond.endswith("}}"):', "    if False:"),
    "分類のジョブの形を見ない": (
        " and classifier_shape(lines_of[j]) and not wide:", " and not wide:"),
    "分類のジョブの `run:` の引数を見ない": (
        "    if len(runs) != 1 or runs[0] != CLASSIFIER_RUN:", "    if len(runs) != 1:"),
    "分類のジョブのほかの `run:` を見ない": (
        "    if len(runs) != 1 or runs[0] != CLASSIFIER_RUN:", "    if CLASSIFIER_RUN not in runs:"),
    "分類のジョブの `outputs:` の写しを見ない": (
        "    if not m or sum(1 for l in plain if key_of(l) == CLASSIFIER_OUTPUT) != 1:\n        return False\n    sid",
        "    if not m:\n        return True\n    sid"),
    "分類のジョブの `id:` を見ない": ("    return len(ids) == 1", "    return True"),
    # #1791: 鍵の許可リストと値の形の表
    "分類のジョブの鍵の許可リストを見ない（表に無い鍵を通す）": (
        "        if k not in CLASSIFIER_VALUES or not re.fullmatch(", "        if k in CLASSIFIER_VALUES and not re.fullmatch("),
    "分類のジョブの値の形を見ない": (
        "        if k not in CLASSIFIER_VALUES or not re.fullmatch(CLASSIFIER_VALUES[k], l[KEY_RE.match(l).end():].strip()):",
        "        if k not in CLASSIFIER_VALUES:"),
    "`with:` の値を何でも通す（フロー形式・別名・式）": ('    "with": r"",', '    "with": r".*",'),
    "`uses:` を checkout の前方一致にする": (r'    "uses": r"actions/checkout@v\d+(?:\.\d+)*",', '    "uses": r"actions/checkout@.*",'),
    "`uses:` を `actions/` の前方一致にする": (r'    "uses": r"actions/checkout@v\d+(?:\.\d+)*",', '    "uses": r"actions/.*",'),
    "`fetch-depth:` の値を何でも通す": ('    "fetch-depth": r"0",', '    "fetch-depth": r".*",'),
    "`runs-on:` の値を何でも通す": ('    "runs-on": r"[A-Za-z0-9._-]+",', '    "runs-on": r".*",'),
    "`name:` の値を何でも通す": ("    \"name\": r\"(?![{\\[*&!|>%@`'\\\"])[^$]*\",", '    "name": r".*",'),
    "`id:` の値を何でも通す": ('    "id": r"[A-Za-z0-9_-]+",', '    "id": r".*",'),
    "最上位の `env:` を見ない（`defaults:` だけ見る）": ('WORKFLOW_WIDE_KEYS = {"env", "defaults"}', 'WORKFLOW_WIDE_KEYS = {"defaults"}'),
    "`skip:` の鍵の数を見ない": (
        "    if not m or sum(1 for l in plain if key_of(l) == CLASSIFIER_OUTPUT) != 1:", "    if not m:"),
    "`outputs:` の子が 1 行かを見ない": (
        '    if len(outs_at) != 1 or outs_at[0] + 2 >= len(plain) or plain[outs_at[0] + 2] != "steps:":',
        "    if len(outs_at) != 1 or outs_at[0] + 1 >= len(plain):"),
    "`outputs:` の子の位置を見ない（おとりを通す）": (
        "    m = CLASSIFIER_OUTPUT_RE.fullmatch(plain[outs_at[0] + 1])\n    if not m or sum(1 for l in plain if key_of(l) == CLASSIFIER_OUTPUT) != 1:",
        "    m = next(filter(None, (CLASSIFIER_OUTPUT_RE.fullmatch(l) for l in plain)), None)\n    if not m:"),
    "最上位の `env:`・`defaults:` を見ない": ("            if head in WORKFLOW_WIDE_KEYS:\n                wide = True", "            if False:\n                wide = True"),
    "値の引用符を外さない": ('''    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\\"'":''', "    if False:"),
    # #944: コンパクトな列
    "コンパクトな列を `steps:` の外と読む（#944 の前に戻す）": (
        '                if indent == key_indent and SEQ_RE.match(code.lstrip(" ")):',
        '                if False:'),
    "コンパクトな列を `steps` と決め打ちする": (
        "                    pass  # コンパクトな列——前の鍵の値の続き（#944）",
        '                    key = "steps"  # コンパクトな列——前の鍵の値の続き（#944）'),
    "コンパクトな列を字下げに依らず続きと読む": (
        '                if indent == key_indent and SEQ_RE.match(code.lstrip(" ")):',
        '                if indent <= key_indent and SEQ_RE.match(code.lstrip(" ")):'),
    "コンパクトな列を鍵の一覧に足す": (
        "                    pass  # コンパクトな列——前の鍵の値の続き（#944）",
        "                    keys[job].append(key)  # コンパクトな列——前の鍵の値の続き（#944）"),
    "`-` だけの行を列の項と読まない": ('SEQ_RE = re.compile(r"-(?:\\s|$)")', 'SEQ_RE = re.compile(r"-\\s")'),
    "`-x` も列の項と読む": ('SEQ_RE = re.compile(r"-(?:\\s|$)")', 'SEQ_RE = re.compile(r"-")'),
    # #945: ジョブの位置と引数を同じ行で突き合わせる（`full_ungated_runs`）
    "名前ごとの集合の積で決める（#945 の前の 2 つの検査に戻す）": (
        "    whole = {n for i, names, reasons in records if not reasons for n in names & full.get(i, set())}",
        "    whole = full_runs(ci) & gated_runs(ci)[0]"),
    "条件つきの位置の行も数える": (" if not reasons for n in names & full", " for n in names & full"),
    "狭めた行も数える": ("for n in names & full.get(i, set())}", "for n in names}"),
    # #1475: シャード（`shard_lines`・`covered_shards`）
    "シャードが欠けても全部に数える": ("if ks == set(range(1, n + 1))}", "if ks}"),
    "N を見ずに名前で束ねる": ("        by.setdefault((name, n), set()).add(k)", "        by.setdefault((name, 3), set()).add(k)"),
    "条件つきの位置のシャードも数える": (
        "covered_shards(s for i, _, reasons in records if not reasons for s in", "covered_shards(s for i, _, reasons in records for s in"),
    "シャードの行の後ろの引数を見ない": (
        r'SHARD_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py) --shard ([1-9][0-9]*)/([1-9][0-9]*)(?=\s*(?:$|&&|\|\||;|\|))")',
        r'SHARD_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py) --shard ([1-9][0-9]*)/([1-9][0-9]*)")'),
    "シャードを全部に数えない（#1475 の前に戻す）": (
        "    return set().union(*full_lines(ci).values()) | covered_shards(s for ss in shard_lines(ci).values() for s in ss)",
        "    return set().union(*full_lines(ci).values())"),
    # #946: ワークフローの `on:`（`trigger_reasons`・`untriggered_runs`）
    "`pull_request` を要らない側にする": ('TRIGGER_EVENTS = ("pull_request", "push")', 'TRIGGER_EVENTS = ("push",)'),
    "`push` を要らない側にする": ('TRIGGER_EVENTS = ("pull_request", "push")', 'TRIGGER_EVENTS = ("pull_request",)'),
    "`branches:` 以外の鍵で狭めても見ない": (
        '                out.add(f"`{ev}` の `{key}:` で狭めている")', '                pass'),
    "`branches:` の `main` を見ない": ('    if has_branches and "main" not in branches:', '    if False:'),
    "`main` を部分一致で見る": (
        '    if has_branches and "main" not in branches:',
        '    if has_branches and not any("main" in b for b in branches):'),
    "引用符を外さない": ("        return t[1:-1]\n    return t", "        return t\n    return t"),
    "コンパクトな列を `branches:` の項と読まない": (
        '        elif ind == level and not (key == "branches" and item and not inline):', '        elif ind == level:'),
    "深い `- ` を `branches:` の項と読まない": (
        "                item_level = ind\n                branches.append(scalar(name))",
        "                item_level = ind"),
    "`branches:` の下の読めない行を飛ばす（#946 の 2 パス目）": (
        '                out.add(f"`{ev}` の `branches:` の下の行を読めない（`{c}`）")', '                pass'),
    "値のある `branches:` の下の行も項と読む": (
        "            if (inline or not item or (item_level", "            if (not item or (item_level"),
    "項の字下げの揃いを見ない": (" or (item_level is not None and ind != item_level)", ""),
    "マッピング・列の項も `branches:` の項と読む": (
        ' or name[:1] in "[{" or ": " in name or name.endswith(":")):', "):"),
    "`branches:` のフロー列を読まない": ("                branches += seq_items(inline)", "                pass"),
    "イベントの下の読めない行を飛ばす": (
        '                out.add(f"`{ev}` の下の行を読めない（`{c}`）")', '                pass'),
    "字下げ 0 でない `on:` も読む": ('if ind == 0 and key_of(c) == "on"]', 'if key_of(c) == "on"]'),
    "`on:` の子を字下げ 0 の行で切らない": (
        "        if ind == 0:\n            break\n        body.append", "        if False:\n            break\n        body.append"),
    "コメントを切らずに `on:` を読む": (
        "        code, _ = split_comment(raw)\n        if code.strip():\n            if \"\\t\"",
        "        code = raw\n        if code.strip():\n            if \"\\t\""),
    "フロー列を読まない": ('    if value.startswith("[") and value.endswith("]"):', '    if False:'),
    "フロー形式のマッピングを読んだことにする": (
        '        return reasons | {"`on:` の値を読めない（フロー形式のマッピング）"}', '        pass'),
    "イベントの値を何でも狭めていないと読む": ("        if val not in OPEN_VALUES:", "        if False:"),
    "イベントの値に `{}`・`null` を許さない": ('OPEN_VALUES = ("", "null", "~", "{}")', 'OPEN_VALUES = ("",)'),
    "読めない `on:` の行を飛ばす": ('                    reasons.add(f"`on:` の行を読めない（`{c}`）")', '                    pass'),
    "`on:` の子より浅い行を飛ばす": ('            reasons.add("`on:` の字下げを読めない")', '            pass'),
    "起動するかを見ずに全部を繋ぐ": (
        '    live_ci = "\\n".join(t for t in files if not trigger_reasons(t))', '    live_ci = "\\n".join(files)'),
    "全部を回す行の側を見ない": ("            full_ungated_runs(ci) - full_ungated_runs(live_ci))", "            set())"),
    # #946 の 1 パス目
    "タブの字下げを見ない": ('                reasons.add("タブで字下げした行がある")', '                pass'),
    "`!` の除外を見ない": ('    if any(b.startswith("!") for b in branches):', '    if False:'),
    "イベントの下の重なる鍵を見ない": ('            if key in seen:', '            if False:'),
    "重なるイベントを見ない": ('                    if cur in events:', '                    if False:'),
    "2 つ目の `on:` を見ない": ('    if len(starts) > 1:', '    if False:'),
    "値と子が両方でも見ない": ('    if value and body:', '    if False:'),
    "列とマッピングが混ざっても見ない": ('    if len(kinds) > 1:', '    if False:'),
    "列の項の下の行を飛ばす": (
        '            reasons.add(f"`on:` の列の項の下の行を読めない（`{c}`）")', '            pass'),
    "イベントの下の浅い行を飛ばす": ('        if level is not None and ind < level:', '        if False:'),
    "フロー列の読めない項を見ない": ('        if name[:1] in "{[":', '        if False:'),
    "`test-` を剥がして照合する（覆い隠しが戻る）": (
        r'NAME_RE = re.compile(r"scripts/([A-Za-z0-9_.-]+\.py)")',
        r'NAME_RE = re.compile(r"scripts/(?:test-)?([A-Za-z0-9_.-]+\.py)")'),
}


# ------------------------------------------------------ キャッシュ（#1151）
# **偽のリポジトリ（`git init` した一時ディレクトリ）に `check-all.py` と hook を写し、子プロセスとして回す。**
# 既存の契約は `run_main` で `sys.stdout` を差し替えて本体をこのプロセスの中で回すので、並列にできない——
# キャッシュの契約は 1 回に本体を十数回起こすので、変異ごとに別のプロセス・別のリポジトリで並列に当てる。
# **偽の `GUARDS`・`TESTS`・`NESTED` は、写した本体の末尾（`if __name__` の前）で上書きする**——`main` は呼ばれた時点の大域を読む。
HOOK = SCRIPTS / "check_all_trace" / "usercustomize.py"
CACHE_HOOK_REL = "scripts/check_all_trace/usercustomize.py"
CACHE_TESTS = ["t-file.py", "t-list.py", "t-absent.py", "t-child.py", "t-iso.py", "t-sh.py",
               "t-git.py", "t-layout.py", "t-flaky.py", "t-edit.py", "t-import.py", "t-nested.py", "t-fresh.py",
               "t-gittmp.py", "t-strip.py", "t-nous.py", "t-relcwd.py", "t-shell.py", "t-wopt.py", "t-del.py", "t-slow.py", "t-hooked.py", "t-exe.py", "t-rmdir.py", "t-mkd.py", "t-two.py", "t-shard.py"]
CACHE_OVERRIDE = (
    'GUARDS = [("g.py", [], False)]\n'
    f"TESTS = {CACHE_TESTS!r}\n"
    'NESTED = ("t-nested.py",)\n'
    'THINNED = ("t-shard.py",)\n'  # 変異を間引くテスト（#1556）。既定では `--shard THIN_SHARD` を受ける
    'CACHE_KEEP = 3\n'  # 上限で古い記録が消えることを、少ない状態で見るため（#1517）
)
# 偽の回帰テスト。名前 → 中身。**どれも作業ツリーの中の何かを、違う経路で読む。**
CACHE_FAKES = {
    "g.py": "print('guard ok')\n",
    # 中身を読む（ファイル）
    "t-file.py": "open('data/a.txt').read()\n",
    # ディレクトリの名前の一覧
    "t-list.py": "import os; os.listdir('data/d')\n",
    # 無いファイルを開こうとする（無いことも入力）
    "t-absent.py": "import contextlib\nwith contextlib.suppress(FileNotFoundError):\n    open('data/maybe.txt').read()\n",
    # 環境を引き継いだ子の Python が読む（hook が入る）
    "t-child.py": "import subprocess, sys\n"
                  "subprocess.run([sys.executable, '-c', 'open(\"data/c.txt\").read()'], check=True)\n",
    # `-I` の子が、引数に無い隣のファイルを読む（hook が入らない——プラグインの全体で数える）
    "t-iso.py": "import subprocess, sys\n"
                "subprocess.run([sys.executable, '-I', 'plugins/p/s.py'], check=True)\n",
    # Python でない子が、引数に無いファイルを読む（同じく粗い単位）
    "t-sh.py": "import subprocess\nsubprocess.run(['sh', 'plugins/q/run.sh'], check=True, capture_output=True)\n",
    # 作業ツリーに git を当てる（git の状態が入力）
    "t-git.py": "import subprocess\nsubprocess.run(['git', 'log', '-1', '--format=%H'], check=True, capture_output=True)\n",
    # 配置だけを訊く rev-parse（git の状態を入力にしない）
    "t-layout.py": "import subprocess\n"
                   "subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--show-toplevel'], check=True, capture_output=True)\n",
    # 環境変数で落ちる（入力が同じでも落ちる回を作る）
    # 落とせる。入力のファイルも読む——落ちた回が、別の入力の状態の記録まで消さないことを見るため（#1517）
    "t-flaky.py": "import os, sys\nopen('data/f.txt').read()\nsys.exit(1 if os.environ.get('CACHE_T_FAIL') else 0)\n",
    # 回している間に自分の入力を書き換える
    # 書き換えたうえで落ちることもできる（`CACHE_T_EDITFAIL`。落ちた回の途中で入力が変わる形——#1517）
    "t-edit.py": "import os, sys\nopen('data/e.txt').read()\n"
                 "if os.environ.get('CACHE_T_EDIT'):\n    open('data/e.txt', 'a').write('x')\n"
                 # 中身を変えずに書き直す（mtime だけ動く——#1517 の R2-1）
                 "if os.environ.get('CACHE_T_TOUCH'):\n    b = open('data/e.txt').read()\n    open('data/e.txt', 'w').write(b)\n"
                 "sys.exit(1 if os.environ.get('CACHE_T_EDITFAIL') else 0)\n",
    # 2 つのファイルを読む。`CACHE_T_TWOFAIL` なら、1 つ目を読んだところで 2 つ目が外から書き換えられ、落ちる——落ちた回が依存の一部しか読まない形
    # （#1517 の R2-2）。**書き換えはテストの外の利用者の代わり**なので、hook に見えない形（パスを引数に出さない `sh`）で書く——
    # `open(…, 'w')` で書くと、hook がそれを読んだと数えて依存に入り、筋書きが変わる。
    "t-two.py": "import os, subprocess, sys\nopen('data/t1.txt').read()\n"
                "if os.environ.get('CACHE_T_TWOFAIL'):\n"
                "    subprocess.run(['sh', '-c', 'printf \"b1\\\\n\" > \"$T2\"'], env={**os.environ, 'T2': 'data/t2.txt'}, check=True)\n"
                "    sys.exit(1)\n"
                "open('data/t2.txt').read()\n",
    # 隣のモジュールを import する（import の仕組みの列挙を入力にしない）
    "t-import.py": "import sys; sys.path.insert(0, 'scripts'); import helpmod\n",
    # 間引きの `--shard` を受ける（#1556。`--shard` はキーに入れる——間引いた回の記録を `--all-mutants` の回に当てない）。
    # 受けた引数が既定の間引きか、何も無い（`--all-mutants`）のどちらかでなければ落ちる。
    "t-shard.py": "import sys\nassert sys.argv[1:] in (['--shard', '1/4'], []), sys.argv\nopen('data/sh.txt').read()\n",
    # `--jobs` を受ける（`--jobs` はキーに入れない）
    "t-nested.py": "import sys\nassert sys.argv[1] == '--jobs'\nopen('data/a2.txt').read()\n",
    # 環境を組み直した子の Python（hook が入らない）が、引数に無いファイルを読む
    "t-fresh.py": "import os, subprocess, sys\n"
                  "subprocess.run([sys.executable, 'plugins/r/read.py'], check=True, env={'PATH': os.environ['PATH']})\n",
    # 一時ディレクトリのリポジトリに git を当てる。**引数（`data/a.txt`）は作業ツリーにも同じ名前で在る**——
    # `-C` の先ではなく cwd で解決すると、作業ツリーを読んだことになり、どのファイルを変えても回る（#1151 の実走で test-scaffold.py）。
    "t-gittmp.py": "import os, subprocess, tempfile\n"
                   "d = tempfile.mkdtemp()\n"
                   "subprocess.run(['git', 'init', '-q', d], check=True)\n"
                   "os.makedirs(os.path.join(d, 'data'))\n"
                   "open(os.path.join(d, 'data', 'a.txt'), 'w').write('t')\n"
                   "subprocess.run(['git', '-C', d, 'add', 'data/a.txt'], check=True)\n",
    # 書く先の変数は残したまま `PYTHONPATH` だけ外した子（hook は入らない——粗い単位。#1151 の 1 パス目）
    "t-strip.py": "import os, subprocess, sys\n"
                  "env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}\n"
                  "subprocess.run([sys.executable, 'plugins/s/read.py'], check=True, env=env)\n",
    # `PYTHONNOUSERSITE` を足した子（`usercustomize` を読まない——粗い単位）
    "t-nous.py": "import os, subprocess, sys\n"
                 "subprocess.run([sys.executable, 'plugins/n/read.py'], check=True, env=dict(os.environ, PYTHONNOUSERSITE='1'))\n",
    # 相対の cwd で起こした Python でない子（引数は子の cwd で解決する）
    "t-relcwd.py": "import subprocess\nsubprocess.run(['cat', 'x.txt'], cwd='plugins/u', check=True, capture_output=True)\n",
    # シェルの文字列の中のパス（`shell=True`）
    "t-shell.py": "import subprocess\nsubprocess.run('cat plugins/v/y.txt', shell=True, check=True, capture_output=True)\n",
    # 値を取る `-W` の後ろの `-I`（`ignore` をスクリプトの名前と読まない）
    "t-wopt.py": "import subprocess, sys\n"
                 "subprocess.run([sys.executable, '-W', 'ignore', '-I', 'plugins/w/s.py'], check=True)\n",
    # 回している間に自分の入力を消す
    "t-del.py": "import contextlib, os\n"
                "with contextlib.suppress(FileNotFoundError):\n    open('data/del.txt').read()\n"
                "if os.environ.get('CACHE_T_DEL'):\n    os.remove('data/del.txt')\n",
    # 合図の変数があれば、始まったことを書いて眠る（中断の段で止められる）
    "t-slow.py": "import os, time\nopen('data/slow.txt').read()\n"
                 "m = os.environ.get('CACHE_T_SLOW')\n"
                 "if m:\n    open(m, 'w').write('started')\n    time.sleep(60)\n",
    # 環境を引き継いだ子の Python がスクリプトを走らせる（hook が入る——読んだファイルだけが入力で、プラグインの全体ではない）
    "t-hooked.py": "import subprocess, sys\nsubprocess.run([sys.executable, 'plugins/h/read.py'], check=True)\n",
    # 作業ツリーの中のスクリプトを、引数つきで直に起こす（先頭の語も粗い単位にする）
    "t-exe.py": "import subprocess\nsubprocess.run(['plugins/x/run.sh', 'arg'], check=True, capture_output=True)\n",
    # 回している間に、自分の入力を親のディレクトリごと消す
    "t-rmdir.py": "import contextlib, os, shutil\n"
                  "with contextlib.suppress(FileNotFoundError):\n    open('data/sub/x.txt').read()\n"
                  "if os.environ.get('CACHE_T_DEL'):\n    shutil.rmtree('data/sub')\n",
    # 一覧を取り、回している間にその中にサブディレクトリを作る
    "t-mkd.py": "import os\nos.listdir('data/m')\n"
                "if os.environ.get('CACHE_T_EDIT'):\n    os.makedirs('data/m/sub', exist_ok=True)\n",
    "helpmod.py": "X = 1\n",
}
CACHE_DATA = {
    "data/a.txt": "a\n", "data/a2.txt": "a2\n", "data/c.txt": "c\n", "data/e.txt": "e\n", "data/f.txt": "f\n", "data/t1.txt": "a\n", "data/t2.txt": "b0\n",
    "data/d/one.txt": "1\n", "data/g.txt": "g\n",
    "plugins/p/s.py": "open('plugins/p/side.txt').read()\n", "plugins/p/side.txt": "side\n",
    "plugins/q/run.sh": "cat plugins/q/other.txt\n", "plugins/q/other.txt": "other\n",
    "plugins/r/read.py": "open('plugins/r/x.txt').read()\n", "plugins/r/x.txt": "x\n",
    "plugins/s/read.py": "open('plugins/s/x.txt').read()\n", "plugins/s/x.txt": "x\n",
    "plugins/n/read.py": "open('plugins/n/x.txt').read()\n", "plugins/n/x.txt": "x\n",
    "plugins/u/x.txt": "x\n", "plugins/v/y.txt": "y\n",
    "plugins/w/s.py": "open('plugins/w/side.txt').read()\n", "plugins/w/side.txt": "side\n",
    "plugins/h/read.py": "open('plugins/h/a.txt').read()\n", "plugins/h/a.txt": "a\n", "plugins/h/b.txt": "b\n",
    "plugins/x/run.sh": "#!/bin/sh\ncat plugins/x/other.txt\n", "plugins/x/other.txt": "o\n",
    "data/sub/x.txt": "x\n", "data/m/one.txt": "1\n",
    "data/del.txt": "del\n", "data/slow.txt": "slow\n", "data/sh.txt": "sh\n",
}
GIT_ID = ["-c", "user.email=t@t", "-c", "user.name=t"]


def build_cache_repo(root: Path, src: str, hook_src: str) -> Path:
    """偽のリポジトリを作り、本体（`src`）と hook（`hook_src`）を写して 1 度コミットする。"""
    assert_not_real_repo(root)
    scripts = root / "scripts"
    (scripts / "check_all_trace").mkdir(parents=True)
    head, sep, tail = src.rpartition('\nif __name__ == "__main__":')
    assert sep, "本体の末尾の `if __name__` が見つからない"
    (scripts / "check-all.py").write_text(head + "\n" + CACHE_OVERRIDE + sep + tail)
    (scripts / "check_all_trace" / "usercustomize.py").write_text(hook_src)
    for name, body in CACHE_FAKES.items():
        (scripts / name).write_text(body)
    for rel, body in CACHE_DATA.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body)
    (root / "plugins" / "x" / "run.sh").chmod(0o755)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), *GIT_ID, "commit", "-q", "-m", "init"], check=True)
    return root


def cache_env(fail: bool = False, edit: bool = False, delete: bool = False, nousersite: bool = False,
              editfail: bool = False, touch: bool = False, twofail: bool = False) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("CHECK_ALL_TRACE")}
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONNOUSERSITE", None)
    for flag, key in ((fail, "CACHE_T_FAIL"), (edit, "CACHE_T_EDIT"), (delete, "CACHE_T_DEL"), (nousersite, "PYTHONNOUSERSITE"),
                      (editfail, "CACHE_T_EDITFAIL"), (touch, "CACHE_T_TOUCH"), (twofail, "CACHE_T_TWOFAIL")):
        if flag:
            env[key] = "1"
    return env


def cache_run(root: Path, *args: str, **flags: bool) -> tuple[int, str]:
    """偽のリポジトリで本体を回す。`base` は無いので PR 限定の歯止めは無い（偽の歯止めは base を要しない）。"""
    assert_not_real_repo(root)
    proc = subprocess.run([sys.executable, str(root / "scripts" / "check-all.py"), "--jobs", "4", *args],
                          capture_output=True, text=True, cwd=root, env=cache_env(**flags), timeout=300)
    return proc.returncode, proc.stdout + proc.stderr


# SIGINT の扱いを決めてから、残りの引数でそのまま起こし直す（`exec` なので pid は変わらない——`send_signal` が届く）。
# `preexec_fn` や自分の SIGINT の書き換えは使わない——この関数は変異の段で作業者のスレッドから呼ばれ、
# `signal.signal` はメインスレッドでしか呼べず、`preexec_fn` はスレッドと組み合わせて安全でない。
_SIGINT_EXEC = ("import os, signal, sys\n"
                "signal.signal(signal.SIGINT, signal.{handler})\n"
                "os.execv(sys.executable, [sys.executable, *sys.argv[1:]])")


# 中断を待つ秒数。**本体が止まるのは普通 1 秒ほど（`GRACE` 3 秒が上限）だが、負荷の高い機械では桁で伸びる**（#1288。
# 回帰テストの所要時間が 10 倍以上に伸びる負荷が実測された）——`cache_run` の時間切れ（300 秒）に揃える。
INTERRUPT_WAIT = 300


def cache_interrupt_run(root: Path, parent_ignores_sigint: bool = False) -> tuple[bool, int]:
    """`--no-cache` で回し、`t-slow.py` が眠り始めたら本体に SIGINT を送る。(眠りに入ったのを見られたか, 終了コード)。

    **本体の SIGINT は起こす側が既定に戻す**（#1288）。SIGINT が無視された環境（バックグラウンドで起こされた親・
    その子）から回すと、無視は exec をまたいで子に残り、Python は KeyboardInterrupt を受けなくなる——
    本体は SIGINT を受けても中断せず、`t-slow.py` の眠り（60 秒）と残りの回帰テストを走り切る。
    すると 60 秒の待ちが負荷で足りず、時間切れになった。**終了コードで見分ける**——中断されれば非 0、走り切れば 0
    （時間で見分けると、負荷で偽の失敗が出る）。**この段が確かめるのは中断の契約で、
    起こされた環境の SIGINT の扱いではない**ので、扱いを揃えてから起こす。
    `parent_ignores_sigint` は、その環境を作る（陽性対照）——本体の手前に SIGINT を無視する 1 段を挟む。"""
    assert_not_real_repo(root)
    marker = root.parent / f"{root.name}-slow-started"
    marker.unlink(missing_ok=True)  # 前の呼び出しの印が残っていると、起動の前に SIGINT を送ってしまう（本体の準備の前に届き、無視される）
    env = cache_env()
    env["CACHE_T_SLOW"] = str(marker)
    cmd = [sys.executable, "-c", _SIGINT_EXEC.format(handler="SIG_DFL"),
           str(root / "scripts" / "check-all.py"), "--jobs", "4", "--no-cache"]
    if parent_ignores_sigint:
        cmd = [sys.executable, "-c", _SIGINT_EXEC.format(handler="SIG_IGN"), "-c", cmd[2], *cmd[3:]]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=root, env=env)
    try:
        deadline = time.time() + 120
        while time.time() < deadline and not marker.exists() and proc.poll() is None:
            time.sleep(0.05)
        seen = marker.exists()
        proc.send_signal(signal.SIGINT)
        return seen, proc.wait(timeout=INTERRUPT_WAIT)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def cache_interrupt(root: Path) -> bool:
    return cache_interrupt_run(root)[0]


def ran_tests(out: str) -> set[str]:
    """回した回帰テスト（OK・FAIL の行の名前のうち `t-` で始まるもの）。"""
    return {l.split()[1] for l in out.splitlines()
            if l.startswith(("  OK  ", "  FAIL")) and l.split()[1].startswith("t-")}


def cached_tests(out: str) -> set[str]:
    return {l.split()[1] for l in out.splitlines() if l.startswith("  CACHED ")}


def cache_contract(root: Path):
    """キャッシュの契約。**段ごとに (名前, 通ったか) を 1 つずつ出す**——変異は最初に破れた段で止める。"""
    every = set(CACHE_TESTS)

    def touch(rel: str, body: str) -> None:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)

    def only(out: str, want: set[str]) -> bool:
        return ran_tests(out) == want and cached_tests(out) == every - want

    def dirty(*names: str) -> set[str]:
        """作業ツリーを変えた段で回るもの。**git を作業ツリーに当てた `t-git.py` は、どのファイルを変えても回る**
        （git の状態は HEAD のコミットと `git status` に出たパスの中身）。"""
        return {*names, "t-git.py"}

    # 1) 記録が無ければ全部回り、全部緑。
    rc, out = cache_run(root)
    yield "記録が無い回は全部回し、全部緑（A2）", rc == 0 and ran_tests(out) == every and not cached_tests(out)
    # 2) 何も変えなければ、回帰テストは全部 CACHED。歯止めは回す。
    rc, out = cache_run(root)
    yield "何も変えなければ回帰テストは全部 CACHED（A1）", rc == 0 and only(out, set())
    yield "歯止めは毎回回す（A8）", "  OK   g.py" in out
    total = 1 + len(CACHE_TESTS)
    yield "CACHED を回したに数えない（A4）", f"1/{total} 本を回した（失敗 0 / 飛ばし 0）" in out
    yield "CACHED の本数を集計に出す（A4）", f"キャッシュ: {len(CACHE_TESTS)} 本" in out
    tops = top_entries(out)
    yield "CACHED を上位に入れない（A4）", [n for _, n, _ in tops] == ["g.py"]
    yield "CACHED の行に所要時間を出さない（A4）", not any(n.startswith("t-") for n in times(out))
    # 3) 入力の種類ごとに、変えたテストだけが回る。
    touch("data/a.txt", "a changed\n")
    rc, out = cache_run(root)
    yield "読んだファイルの中身を変えると、それだけ回る（A2）", rc == 0 and only(out, dirty("t-file.py"))
    touch("data/d/two.txt", "2\n")
    rc, out = cache_run(root)
    yield "列挙したディレクトリに名前が増えると、それだけ回る（A2）", rc == 0 and only(out, dirty("t-list.py"))
    touch("data/d/one.txt", "1 changed\n")
    rc, out = cache_run(root)
    yield "列挙しただけのディレクトリの中身が変わっても回さない（A2）", rc == 0 and only(out, dirty())
    touch("data/maybe.txt", "now\n")
    rc, out = cache_run(root)
    yield "無かったファイルが現れると回る（A2）", rc == 0 and only(out, dirty("t-absent.py"))
    # **記録は入力の状態ごとに残る**（#1517）——消すと、段 1 で緑にした「無かった」状態に戻り、その記録に当たる（正しい当たり。
    # git の状態も同じく戻るので `t-git.py` も当たる）。消えたことを見分けるには、`t-absent.py` の記録を除いて「在る」状態だけを記録し直してから消す。
    for rec in (root / ".git" / "check-all-cache" / "t-absent.py").glob("*.json"):
        rec.unlink()
    rc0, out0 = cache_run(root)
    (root / "data" / "maybe.txt").unlink()
    rc, out = cache_run(root)
    yield "在ったファイルが消えると回る（A2）", (
        rc0 == 0 and only(out0, {"t-absent.py"}) and rc == 0 and only(out, {"t-absent.py"}))
    touch("data/c.txt", "c changed\n")
    rc, out = cache_run(root)
    yield "hook の入る子の Python が読んだファイルを変えると回る（A2）", rc == 0 and only(out, dirty("t-child.py"))
    touch("plugins/p/side.txt", "side changed\n")
    rc, out = cache_run(root)
    yield "`-I` の子が読む隣のファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-iso.py"))
    touch("plugins/q/other.txt", "other changed\n")
    rc, out = cache_run(root)
    yield "Python でない子が読むファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-sh.py"))
    touch("plugins/r/x.txt", "x changed\n")
    rc, out = cache_run(root)
    yield "環境を組み直した子が読むファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-fresh.py"))
    touch("scripts/zzz-new.txt", "new\n")
    rc, out = cache_run(root)
    yield "import の仕組みの列挙を入力にしない（scripts/ に足しても回さない）", rc == 0 and only(out, dirty())
    touch("data/a2.txt", "a2 changed\n")
    rc, out = cache_run(root, "--jobs", "2")
    yield "`--jobs` を受けるテストも、入力が変われば回る", rc == 0 and only(out, dirty("t-nested.py"))
    # 入れ子に渡るのは親の半分（`nested_jobs`）——2 と 3 はどちらも 1 になるので、1 と 3 になる 2 と 6 で比べる。
    rc, out = cache_run(root, "--jobs", "6")
    yield "`--jobs` の値が違っても当たる（キーに入れない）", rc == 0 and only(out, set())
    # 間引き（#1556）——`--shard` はキーに入る。ここまでの回は全部間引いた回（既定）。
    rc, out = cache_run(root, "--all-mutants")
    yield "間引いた回の緑の記録は `--all-mutants` の回に当たらない（#1556）", rc == 0 and only(out, {"t-shard.py"})
    rc, out = cache_run(root, "--all-mutants")
    yield "`--all-mutants` の回も自分の記録には当たる（#1556）", rc == 0 and only(out, set())
    rc, out = cache_run(root)
    yield "`--all-mutants` の記録を足しても、間引いた回の記録は残って当たる（#1556）", rc == 0 and only(out, set())
    touch("plugins/h/b.txt", "b changed\n")
    rc, out = cache_run(root)
    yield "hook の入る子は粗い単位にしない（同じプラグインの読んでいないファイルを変えても回さない）", rc == 0 and only(out, dirty())
    touch("plugins/h/a.txt", "a changed\n")
    rc, out = cache_run(root)
    yield "hook の入る子がスクリプトとして読んだファイルを変えると回る（A2）", rc == 0 and only(out, dirty("t-hooked.py"))
    touch("plugins/s/x.txt", "x changed\n")
    rc, out = cache_run(root)
    yield "書く先の変数を残して PYTHONPATH を外した子が読むファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-strip.py"))
    touch("plugins/n/x.txt", "x changed\n")
    rc, out = cache_run(root)
    yield "PYTHONNOUSERSITE の子が読むファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-nous.py"))
    touch("plugins/u/x.txt", "x changed\n")
    rc, out = cache_run(root)
    yield "相対の cwd で起こした子が読むファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-relcwd.py"))
    touch("plugins/v/y.txt", "y changed\n")
    rc, out = cache_run(root)
    yield "シェルの文字列の中のパスを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-shell.py"))
    touch("plugins/w/side.txt", "side changed\n")
    rc, out = cache_run(root)
    yield "-W の値の後ろの -I の子が読む隣のファイルを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-wopt.py"))
    # 回している間に消えた入力。消した回は記録せず、次も回る（消えたことを「無い」の指紋で記録しない）。
    touch("data/del.txt", "del changed\n")
    rc, out = cache_run(root, delete=True)
    rc2, out2 = cache_run(root)
    yield "回している間に入力が消えたら記録せず、次も回る（A6）", (
        rc == 0 and "記録しなかった: t-del.py" in out and rc2 == 0 and only(out2, dirty("t-del.py")))
    touch("data/sub/x.txt", "x changed\n")
    rc, out = cache_run(root, delete=True)
    rc2, out2 = cache_run(root)
    yield "回している間に入力が親のディレクトリごと消えたら記録せず、次も回る（A6）", (
        rc == 0 and "記録しなかった: t-rmdir.py" in out and rc2 == 0 and only(out2, dirty("t-rmdir.py")))
    touch("data/m/two.txt", "2\n")
    rc, out = cache_run(root, edit=True)
    rc2, out2 = cache_run(root)
    yield "回している間に一覧の中にサブディレクトリが作られたら記録せず、次も回る（A6）", (
        # 空のディレクトリは `git status` に出ない——次の回に回るのは t-mkd.py だけ（t-git.py は前の回で記録した）。
        rc == 0 and "記録しなかった: t-mkd.py" in out and rc2 == 0 and only(out2, {"t-mkd.py"}))
    touch("plugins/x/run.sh", "#!/bin/sh\ncat plugins/x/other.txt\necho changed\n")
    rc, out = cache_run(root)
    yield "引数つきで直に起こした作業ツリーの中のスクリプトを変えると回る（粗い単位。A3）", rc == 0 and only(out, dirty("t-exe.py"))
    # 中断した回は記録を消さない（入力が同じなら、次は当たる）。
    rc, out = cache_run(root)
    seen = cache_interrupt(root)
    rc2, out2 = cache_run(root)
    yield "中断した回は記録を書きも消しもしない（A5）", seen and rc2 == 0 and "t-slow.py" in cached_tests(out2) and "t-slow.py" not in ran_tests(out2)
    # SIGINT を無視した親から回しても、中断の段は届く（#1288。起こす側が本体の SIGINT を既定に戻さないと、本体は止まらず走り切って 0 で終わる）。
    seen2, rc_ignored = cache_interrupt_run(root, parent_ignores_sigint=True)
    yield "SIGINT を無視した親から起こしても、本体は中断される（走り切らず非 0。#1288）", seen2 and rc_ignored != 0
    # 4) git の状態。コミットすると、git を当てたテストだけが回る（配置だけを訊くものは回らない）。
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), *GIT_ID, "commit", "-q", "-m", "c2"], check=True)
    rc, out = cache_run(root)
    yield "コミットすると git を当てたテストが回り、配置だけの rev-parse は回らない（A2）", rc == 0 and only(out, {"t-git.py"})
    # 木の変わらないコミット（空のコミット）でも、`git log` を読むテストは回る。
    subprocess.run(["git", "-C", str(root), *GIT_ID, "commit", "-q", "--allow-empty", "-m", "empty"], check=True)
    rc, out = cache_run(root)
    yield "木の変わらないコミットでも git を当てたテストが回る（A2）", rc == 0 and only(out, {"t-git.py"})
    # 5) 落ちた回は記録を消す（入力が同じでも、次は回る）。
    rc, out = cache_run(root, "--no-cache", fail=True)
    yield "--no-cache は記録を読まずに全部回す（A7）", rc == 1 and ran_tests(out) == every
    rc, out = cache_run(root)
    yield "落ちた回は記録を消し、入力が同じでも次は回る（A5）", rc == 0 and only(out, {"t-flaky.py"})
    # 6) 回している間に入力が変わったら記録しない。
    touch("data/e.txt", "e changed\n")
    rc, out = cache_run(root, edit=True)
    rc2, out2 = cache_run(root)
    yield "回している間に入力が変わったら記録せず、次も回る（A6）", (
        rc == 0 and "記録しなかった: t-edit.py" in out and rc2 == 0 and only(out2, dirty("t-edit.py")))
    # 7) 壊れた記録は「無い」と扱う。
    # **記録は 1 本につき入力の状態ごとに複数ある**（#1517）——全部を壊す。壊すものが 1 つも無ければ、この段は何も判別しない。
    store = root / ".git" / "check-all-cache"
    broken = sorted((store / "t-file.py").glob("*.json"))
    for rec in broken:
        rec.write_text("{壊れた")
    rc, out = cache_run(root)
    yield "壊れた記録は無いと扱って回す（A12）", (
        bool(broken) and rc == 0 and "t-file.py" in ran_tests(out) and "Traceback" not in out)
    # 8) 集め方・比べ方を直したら全部回る（キー）。**直す前に記録が揃っていることを確かめる**——
    # 記録が無ければ、キーを見なくても全部回る（それでは A11 を判別しない）。
    hook = root / "scripts" / "check_all_trace" / "usercustomize.py"
    rc, out = cache_run(root)
    hook.write_text(hook.read_text() + "\n# 直した\n")
    rc2, out2 = cache_run(root)
    yield "hook を直すと全部回る（A11）", rc == 0 and only(out, set()) and rc2 == 0 and ran_tests(out2) == every
    # hook が入らない回は記録しない。**直した直後で記録が全部古い状態から**——ここで何かが記録されれば、次の回に当たる。
    hook.write_text(hook.read_text() + "\n# もう 1 度直した\n")
    rc, out = cache_run(root, nousersite=True)
    rc2, out2 = cache_run(root, nousersite=True)
    yield "hook が入らなかった回は記録せず、次も全部回る（A2）", (
        rc == 0 and ran_tests(out) == every and "記録しなかった: t-file.py" in out
        and rc2 == 0 and ran_tests(out2) == every)
    rc, out = cache_run(root)  # 記録を作り直す（次の段の当たりの前提）
    # この回は `__pycache__/helpmod.*.pyc` が在る——import は `.py` を開かない。
    touch("scripts/helpmod.py", "X = 2\n")
    rc, out = cache_run(root)
    yield "`.pyc` から import したモジュールの `.py` を変えると回る（A2）", rc == 0 and only(out, dirty("t-import.py"))
    me = root / "scripts" / "check-all.py"
    me.write_text(me.read_text() + "\n# 直した\n")
    rc, out = cache_run(root)
    yield "check-all.py を直すと全部回る（A11）", rc == 0 and ran_tests(out) == every
    # 9) 入力の状態を行き来しても、前に緑で記録した状態に戻れば当たる（#1517 の C1）——前は 1 本につき 1 つで、
    #    別の状態で回すと上書きされ、戻ると回り直していた（並行する worktree が互いの記録を消す形）。
    a = root / "data" / "a.txt"
    orig = a.read_text()
    touch("data/a.txt", "a other\n")
    rc, out = cache_run(root)
    touch("data/a.txt", orig)
    rc2, out2 = cache_run(root)
    yield "別の状態で回した後に元の状態へ戻すと、何も回らない（#1517 の C1）", (
        rc == 0 and only(out, dirty("t-file.py")) and rc2 == 0 and only(out2, set()))
    # 10) 落ちた回は、今の入力で当たる記録だけを消す——ほかの状態の記録は残す（#1517 の C4）。
    touch("data/f.txt", "f other\n")
    rc, out = cache_run(root)
    rc2, out2 = cache_run(root, "--no-cache", fail=True)
    touch("data/f.txt", "f\n")
    rc3, out3 = cache_run(root)
    touch("data/f.txt", "f other\n")
    rc4, out4 = cache_run(root)
    yield "落ちた回は別の状態の記録を消さず、落ちた状態だけが次に回る（#1517 の C4）", (
        rc == 0 and only(out, dirty("t-flaky.py")) and rc2 == 1 and rc3 == 0 and only(out3, set())
        and rc4 == 0 and only(out4, {"t-flaky.py"}))
    # 11) 1 本の記録は `CACHE_KEEP`（偽のリポジトリでは 3）個まで。超えたら古いものから消え、消えた状態に戻ると回る（#1517 の C2）。
    for body in ("a v1\n", "a v2\n", "a v3\n"):
        touch("data/a.txt", body)
        cache_run(root)
    kept = len(list((store / "t-file.py").glob("*.json")))
    touch("data/a.txt", orig)
    rc, out = cache_run(root)
    yield "記録は上限まで残り、上限を超えて古い状態に戻ると回る（#1517 の C2）", (
        kept == 3 and rc == 0 and only(out, dirty("t-file.py")))
    # 12) hook が入らずに記録しない回は、今の入力で当たる記録を消す（#1517 の C3）——`--no-cache` でなければ当たる記録のある
    #     テストは回らないので、消すかどうかは `--no-cache` の回でだけ差が出る。
    rc, out = cache_run(root, "--no-cache", nousersite=True)
    rc2, out2 = cache_run(root)
    yield "hook が入らなかった回は、今の入力で当たる記録を消し、次は全部回る（#1517 の C3）", (
        rc == 0 and ran_tests(out) == every and rc2 == 0 and ran_tests(out2) == every)
    # 13) 回している間に入力が変わって記録しない回は、終わった時点の入力で当たる記録を消す（#1517 の C3）——
    #     終わった時点の状態を前に緑で記録しておき、`--no-cache` で回している間にその状態へ変わる形にする。
    touch("data/e.txt", "m\nx")
    rc, out = cache_run(root)
    touch("data/e.txt", "m\n")
    rc2, out2 = cache_run(root, "--no-cache", edit=True)
    rc3, out3 = cache_run(root)
    yield "回している間に入力が変わった回は、終わった時点の入力で当たる記録を消す（#1517 の C3）", (
        rc == 0 and rc2 == 0 and "記録しなかった: t-edit.py" in out2 and (root / "data" / "e.txt").read_text() == "m\nx"
        and rc3 == 0 and "t-edit.py" in ran_tests(out3))
    #     **`t-edit.py` が回るかだけを見る**——`--no-cache` の回の途中で `t-edit.py` が書き換えると、同じ時に走っていたほかのテスト
    #     （`t-git.py`・`t-mkd.py` など）も「回している間に入力が変わった」に当たることがあり、どれが当たるかは走る順で変わる。
    # 14) 落ちた回の途中で入力が変わったら、どの状態で落ちたかが決まらない——そのテストの記録を全部消す（#1517 の C3。
    #     走り始めた状態の緑の記録を残すと、その状態に戻したときに、落ちたテストが CACHED になる）。
    touch("data/e.txt", "n\n")
    rc, out = cache_run(root)
    rc2, out2 = cache_run(root, "--no-cache", edit=True, editfail=True)
    touch("data/e.txt", "n\n")
    rc3, out3 = cache_run(root)
    yield "落ちた回の途中で入力が変わったら、走り始めた状態の記録も消し、戻すと回る（#1517 の C3）", (
        rc == 0 and rc2 == 1 and rc3 == 0 and "t-edit.py" in ran_tests(out3))
    #     **`t-edit.py` が回るかだけを見る**（段 13 と同じ理由）。直す前の本体では、ここで何も回らなかった（再現は計画ファイル）。
    # 15) 落ちた回の途中で mtime だけが動いても（中身は同じ）、別の状態の記録は消さない（#1517 の R2-1・C4）——
    #     状態 B の緑の記録を置き、状態 A で「中身を変えずに書き直して落ちる」回を回し、B に戻すと当たる。
    touch("data/e.txt", "B\n")
    rc, out = cache_run(root)
    touch("data/e.txt", "A\n")
    rc2, out2 = cache_run(root)
    rc3, out3 = cache_run(root, "--no-cache", touch=True, editfail=True)
    touch("data/e.txt", "B\n")
    rc4, out4 = cache_run(root)
    yield "落ちた回の途中で mtime だけ動いても、別の状態の記録を消さない（#1517 の R2-1・C4）", (
        rc == 0 and rc2 == 0 and rc3 == 1 and rc4 == 0 and "t-edit.py" not in ran_tests(out4))
    # 16) 落ちた回が依存の一部しか読まずに止まり、読まなかった依存が変わっても、走り始めた状態の記録を消す（#1517 の R2-2・C3）——
    #     (t1=a, t2=b0) の緑の記録を置き、t1 を読んだところで t2 を b1 に変えて落ちる回を回し、t2 を b0 に戻すと回る。
    rc, out = cache_run(root, "--no-cache", twofail=True)
    touch("data/t2.txt", "b0\n")
    rc2, out2 = cache_run(root)
    yield "落ちた回が依存の一部しか読まなくても、走り始めた状態の記録を消し、戻すと回る（#1517 の R2-2・C3）", (
        rc == 1 and rc2 == 0 and "t-two.py" in ran_tests(out2))
    # 17) 追い出しは最後に当たった時刻の順（LRU。#1541）——`t-file.py` の記録を [元, v6, v7] にし（元が最も古い）、元で当ててから
    #     v8 を足すと、消えるのは元ではなく v6。**陽性対照**: v6 に戻すと回る（上限で実際に追い出していて、追い出したのが v6）。
    #     書いた時刻の順のままなら、v8 で元が消え、元に戻すと回る。
    for body in ("a v6\n", "a v7\n"):
        touch("data/a.txt", body)
        cache_run(root)
    touch("data/a.txt", orig)
    rc, out = cache_run(root)
    touch("data/a.txt", "a v8\n")
    rc2, out2 = cache_run(root)
    kept = len(list((store / "t-file.py").glob("*.json")))
    touch("data/a.txt", orig)
    rc3, out3 = cache_run(root)
    touch("data/a.txt", "a v6\n")
    rc4, out4 = cache_run(root)
    yield "当たった記録は追い出しで後に回り、当たっていない古い記録が先に消える（#1541）", (
        rc == 0 and "t-file.py" in cached_tests(out) and rc2 == 0 and "t-file.py" in ran_tests(out2) and kept == 3
        and rc3 == 0 and "t-file.py" in cached_tests(out3) and rc4 == 0 and "t-file.py" in ran_tests(out4))
    # 18) 当たった記録の時刻を新しくするときに、その記録が消えていても（並行する回が消した直後）落ちず、当たりは変わらない（#1541）——
    #     写した本体を読み込み、`os.utime` が `FileNotFoundError` を出す形で `is_cached` を呼ぶ。直前の段で `t-file.py` は v6 で緑。
    probe = ("import importlib.util, os, sys\nfrom pathlib import Path\n"
             "spec = importlib.util.spec_from_file_location('ca', sys.argv[1]); m = importlib.util.module_from_spec(spec)\n"
             "spec.loader.exec_module(m)\n"
             "def gone(*a, **k):\n    raise FileNotFoundError(a[0])\n"
             "os.utime = gone\n"
             "repo = Path(sys.argv[2])\n"
             "print('hit' if m.is_cached(m.cache_root(repo), 't-file.py', [], m.Hasher(repo)) else 'miss')\n")
    proc = subprocess.run([sys.executable, "-c", probe, str(root / "scripts" / "check-all.py"), str(root)],
                          capture_output=True, text=True, cwd=root, env=cache_env(), timeout=120)
    yield "当たった記録が触る前に消えていても落ちず、当たりのまま（#1541）", (
        proc.returncode == 0 and proc.stdout.strip() == "hit")


def cache_contract_list(root: Path, src: str, hook_src: str, stop_first: bool) -> list[tuple[str, bool]]:
    build_cache_repo(root, src, hook_src)
    got = []
    for name, ok in cache_contract(root):
        got.append((name, ok))
        if stop_first and not ok:
            break
    return got


# 本体（`check-all.py`）と hook に当てる変異。(当てるファイル, 壊す前, 壊した後)。
CACHE_MUTANTS = {
    "当たったものを OK の行で出す": ("check-all", 'print(f"  CACHED {name}", flush=True)', 'print(f"  OK   {name}", flush=True)'),
    "当たったものを回したに数える": ("check-all", "    ran = total - len(skipped) - len(cached)\n", "    ran = total - len(skipped)\n"),
    "当たったものを上位に入れる": ("check-all", "                    cached.append(name)\n",
                                     "                    cached.append(name)\n                    timings.append((0.0, name, True))\n"),
    "当たりの本数を集計に出さない": ("check-all", "    if cached:\n        print(", "    if False:\n        print("),
    "記録を読まない": ("check-all", "                hits = {name for name in TESTS if is_cached(store, name, test_args[name], hasher)}\n",
                       "                hits = set()\n"),
    "--no-cache を無視する": ("check-all", "            if not opts.no_cache:\n", "            if True:\n"),
    "キーから --shard を落とす（#1556）": ("check-all", '        if a == "--jobs":\n', '        if a in ("--jobs", "--shard"):\n'),
    "歯止めを回さない": ("check-all", "            guard_runs.append((label, pool.submit(timed, name, args)))\n",
                         "            guard_runs.append((label, None if store is not None else pool.submit(timed, name, args)))\n"),
    "一覧を入力に数えない": ("check-all", "            dirs.add(val)\n", "            pass\n"),
    "無いファイルを入力に数えない": ("check-all", "            files.add(val)\n", "            files.add(val) if (repo / val).exists() else None\n"),
    "一覧の中身の変化を一覧の変化と数える": ("check-all", "        return hashlib.sha256(\"\\0\".join(names).encode()).hexdigest()\n",
                                             "        return self.unit(rel)\n"),
    "hook の入らない子を数えない": ("check-all", "                    coarse.add(coarse_unit(rel))\n", "                    pass\n"),
    "粗い単位を引数のパスだけにする": ("check-all", '        return "/".join(parts[:2])\n', "        return rel\n"),
    "`-I` の子にも hook が入ると見なす": ("check-all", '        if any(ch in a[1:] for ch in "IEsS"):\n', "        if False:\n"),
    "git を入力に数えない": ("check-all", "                git = git or _git_reads_repo(repo, argv, cwd)\n", "                git = False\n"),
    "配置だけの rev-parse も git の状態にする": ("check-all", '    if sub == "rev-parse" and rest and all(r in GIT_LAYOUT_ARGS for r in rest):\n', "    if False:\n"),
    "落ちた回の記録を消さない": ("check-all", "        drop_record(ctx[\"root\"], name, args, Hasher(ctx[\"repo\"]), also=before)\n",
                                 "        pass\n"),
    "落ちた回に、走り始めた時点で当たっていた記録を残す（#1517）": ("check-all", "also=before)\n", "also=frozenset())\n"),
    "記録を 1 本につき 1 つしか残さない（#1517）": ("check-all", "    for _, _, path in sorted(stamped, reverse=True)[CACHE_KEEP:]:\n",
                                                    "    for _, _, path in sorted(stamped, reverse=True)[1:]:\n"),
    "別の状態の記録を同じファイルに書く（#1517）": ("check-all", '        os.replace(tmp, d / f"{record_id(rec)}.json")\n',
                                                    '        os.replace(tmp, d / "r.json")\n'),
    "上限で古い記録を消さない（#1517）": ("check-all", "    for _, _, path in sorted(stamped, reverse=True)[CACHE_KEEP:]:\n",
                                          "    for _, _, path in sorted(stamped, reverse=True)[len(stamped):]:\n"),
    "当たっても記録の時刻を新しくしない（#1541）": ("check-all", "                os.utime(path)\n", "                pass\n"),
    "当たった記録が消えていると落ちる（#1541）": ("check-all", "            with contextlib.suppress(OSError):\n                os.utime(path)\n",
                                                  "            if True:\n                os.utime(path)\n"),
    "当たった記録を消えたら当たらないことにする（#1541）": ("check-all", "            hit = True\n            with contextlib.suppress(OSError):\n                os.utime(path)\n",
                                                            "            try:\n                os.utime(path)\n                hit = True\n            except OSError:\n                pass\n"),
    "上限で新しいほうを消す（#1517）":("check-all", "    for _, _, path in sorted(stamped, reverse=True)[CACHE_KEEP:]:\n",
                                        "    for _, _, path in sorted(stamped)[CACHE_KEEP:]:\n"),
    "hook が入らない回の記録を消さない（#1517）": ("check-all", "        drop_record(ctx[\"root\"], name, args, Hasher(ctx[\"repo\"]))\n        ctx[\"unrecorded\"].append((name, \"読んだものを集められなかった（hook が入っていない）\"))\n",
                                                   "        ctx[\"unrecorded\"].append((name, \"読んだものを集められなかった（hook が入っていない）\"))\n"),
    "回している間に入力が変わった回の記録を消さない（#1517）": ("check-all", "        drop_record(ctx[\"root\"], name, args, Hasher(ctx[\"repo\"]))\n        ctx[\"unrecorded\"].append((name, \"回している間に入力が変わった: \"",
                                                               "        ctx[\"unrecorded\"].append((name, \"回している間に入力が変わった: \""),
    "落ちた回に別の状態の記録まで消す（#1517）": ("check-all", "        if path in also or matches(rec, name, args, hasher):\n            with contextlib.suppress(OSError):\n                path.unlink()\n",
                                                  "        if True:\n            with contextlib.suppress(OSError):\n                path.unlink()\n"),
    "回している間の変化を見ない": ("check-all", "            if os.stat(p).st_mtime_ns >= since_ns:\n", "            if False:\n"),
    "壊れた記録で落ちる": ("check-all", "        except (OSError, ValueError):\n            continue\n", "        except OSError:\n            continue\n"),
    "キーに check-all.py を入れない": ("check-all", '    for f in (SCRIPTS / "check-all.py", SCRIPTS / TRACE_DIRNAME / "usercustomize.py"):\n',
                                         '    for f in (SCRIPTS / TRACE_DIRNAME / "usercustomize.py",):\n'),
    "キーに hook を入れない": ("check-all", '    for f in (SCRIPTS / "check-all.py", SCRIPTS / TRACE_DIRNAME / "usercustomize.py"):\n',
                               '    for f in (SCRIPTS / "check-all.py",):\n'),
    "キーに --jobs の値を入れる": ("check-all", '        if a == "--jobs":\n', "        if False:\n"),
    "git の引数を -C の先ではなく cwd で解決する": (
        "check-all", "        if a and _rel(repo, a, where) is not None and os.path.exists(os.path.join(where, a)):\n",
        "        if a and _rel(repo, a, cwd) is not None and os.path.exists(os.path.join(cwd, a)):\n"),
    "hook が import の仕組みの列挙も数える": ("hook", '        return "_bootstrap_external" in caller.f_code.co_filename\n', "        return False\n"),
    "hook が子を記録しない": ("hook", "                spawn(argv, cwd, env)\n", "                pass\n"),
    "hook が環境を組み直した子も hook が入ると書く": ("hook", "            env_ok = hooked(os.environ if env is None else env)\n",
                                                     "            env_ok = True\n"),
    "hook が環境を引き継いだ子も hook が入らないと書く": ("hook", "            env_ok = hooked(os.environ if env is None else env)\n",
                                                         "            env_ok = False\n"),
    "hook が PYTHONPATH の外れた子も hook が入ると書く": ("hook", "        return any(p and os.path.abspath(p) == here for p in paths)\n",
                                                         "        return True\n"),
    "hook が PYTHONNOUSERSITE の子も hook が入ると書く": ("hook", '        if env_get(env, "PYTHONNOUSERSITE"):\n            return False\n', ""),
    "hook が相対の cwd をそのまま書く": ("hook", "        where = os.getcwd() if cwd is None else os.path.join(os.getcwd(), text(cwd))\n",
                                         "        where = os.getcwd() if cwd is None else text(cwd)\n"),
    "`.pyc` を元の `.py` に戻さない": ("check-all", "            src = pyc_source(val)\n", "            src = None\n"),
    "シェルの文字列を語に割らない": ("check-all", "                if any(ch.isspace() for ch in w):\n", "                if False:\n"),
    "`-W` の値をスクリプトの名前と読む": ("check-all", "        if a in PYTHON_VALUE_OPTS:\n", "        if False:\n"),
    "消えた入力を変化と見ない": ("check-all", "                if os.stat(up).st_mtime_ns >= since_ns:\n", "                if False:\n"),
    "テスト自身を読んだ跡が無くても記録する": ("check-all", '    if f"scripts/{name}" not in deps["files"]:\n', "    if False:\n"),
    "git の状態を HEAD の木で見る": ("check-all", '            tree = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, check=False, cwd=self.repo)\n',
                                      '            tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], capture_output=True, check=False, cwd=self.repo)\n'),
    "hook の入らない子の先頭の語を見ない": ("check-all", "            words = argv  #", "            words = argv[1:] if len(argv) > 1 else argv  #"),
    "消えた入力の親だけを見る": ("check-all", "            while up != repo and not up.exists() and repo in up.parents:\n", "            while False:\n"),
    "一覧の中のサブディレクトリを見ない": ("check-all", "            if p.is_dir() and rel not in entries:\n", "            if p.is_dir():\n"),
    "中断した回の記録を消す": ("check-all", '    if ctx["stopping"]():\n        return ok, out, secs', '    if False:\n        return ok, out, secs'),
}


# 変異を同時に当てる本数。1 本の変異は本体を十数回起こすだけなので、CPU の数まで広げない。
CACHE_MUTANT_JOBS = 4


def run_cache(root: Path) -> None:
    print("キャッシュの契約（#1151。本体そのまま——全部通らなければならない）:")
    src, hook_src = TARGET.read_text(), HOOK.read_text()
    for name, ok in cache_contract_list(root / "cache-real", src, hook_src, stop_first=False):
        check(name, ok)
    print("キャッシュの変異（1 箇所ずつ壊す——契約が破れなければ失格。並列に当て、最初に破れた段で止める）:")

    def one(i: int, name: str, where: str, old: str, new: str) -> tuple[str, str]:
        base = src if where == "check-all" else hook_src
        if base.count(old) != 1:
            return name, ""
        s2, h2 = (src.replace(old, new), hook_src) if where == "check-all" else (src, hook_src.replace(old, new))
        got = cache_contract_list(root / f"cache-m{i}", s2, h2, stop_first=True)
        broken = [n for n, ok in got if not ok]
        return name, (f"" if not broken else broken[0]) if broken else None

    with ThreadPoolExecutor(max_workers=CACHE_MUTANT_JOBS) as ex:
        futs = [ex.submit(one, i, n, *spec) for i, (n, spec) in enumerate(CACHE_MUTANTS.items())]
        for f in futs:
            name, first = f.result()
            # **最初に破れた段を名指しする**——狙った段の手前で別の理由で破れていないかを、読む側が確かめられるように。
            check(f"変異 `{name}` を契約が捕まえる" + (f"（{first}）" if first else ""), bool(first))
            if not first:
                print("       壊したのに契約が全部通った" if first is None else "       当て先が 1 箇所でない")


PARTS = ("registry", "contract", "scan", "mutants", "cache")


def parse_args(argv: list[str]) -> tuple[set[str], set[str] | None]:
    """**狭く回す口**（#494）。`mutation-claim:` の `red` が、主張に関係する部分だけを回すために使う。

        python3 scripts/test-check-all.py                      # 全部（check-all.py と CI はこれ）
        python3 scripts/test-check-all.py --part registry      # 収録漏れと CI の走査だけ
        python3 scripts/test-check-all.py --part scan          # CI の yaml の判別（合成試料と SCAN_MUTANTS）だけ
        python3 scripts/test-check-all.py --part contract      # 本体そのままの契約（base ありの契約を含む）だけ
        python3 scripts/test-check-all.py --part mutants       # 本体そのままの契約と、`MUTANTS` の全部
        python3 scripts/test-check-all.py --mutant <名前>      # 本体そのままの契約と、`MUTANTS` のその 1 件を契約が捕まえるか
                                                               # （--mutant は重ねて渡せる。渡した全部を当てる）

    **変異を当てる回（`--part mutants`・`--mutant`）は、いつも本体そのままの契約も回して、通ることを要求する**（陽性対照）——回さないと、負荷で待ち合わせが
    時間切れになったとき「契約が破れた＝捕まえた」と数え、主張の変異を当てた後も緑になる（#494 の 1 パス目の `/code-review`）。

    **狭めた回は、全部を回す回の代わりにならない**——`check-all.py` と CI は引数なしで全部を回す
    （CI のステップに引数を付けていないことは `test_ci_runs_every_registered_script` が見る。#687）。
    **知らない部分・知らない変異の名前は断る**（綴り間違いで「何も回さずに緑」にしない）——`argparse` の `choices` で断り、
    終了コードは 2（#687。手書きの読み取りだった頃は 1）。
    """
    parser = argparse.ArgumentParser(allow_abbrev=False, add_help=False, prog="test-check-all.py", description="check-all.py の回帰テスト（引数なしで全部）")
    parser.add_argument("--part", action="append", choices=PARTS, default=[],
                        help="回す部分（重ねて渡せる）")
    parser.add_argument("--mutant", action="append", choices=list(MUTANTS), default=[],
                        help="当てる MUTANTS の名前（重ねて渡せる。本体そのままの契約も回す）")
    opts = parser.parse_args(argv)
    parts, mutants = set(opts.part), set(opts.mutant)
    if mutants and "mutants" in parts:
        parser.error("--part mutants（全部）と --mutant（一部）は一緒に渡せない")
    if mutants:
        return parts | {"mutants"}, mutants
    return (parts or set(PARTS)), None


def main(argv: list[str] | None = None) -> int:
    parts, only_mutant = parse_args(sys.argv[1:] if argv is None else argv)
    if "registry" in parts:
        print("収録漏れ（実リポジトリを読むだけ）:")
        test_registry_covers_every_script()
        test_ci_runs_every_registered_script()

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        # **変異を当てる回は、いつも本体そのままの契約も回す**（陽性対照。`--part mutants` でも `--mutant` でも）。
        if parts & {"contract", "mutants"}:
            print("契約（本体そのまま——全部通らなければならない）:")
            target = build_fake(root / "real")
            for name, ok in contract(target, root / "real", "real"):
                check(name, ok)
        if "contract" in parts:
            run_contract_with_base(root)
        if "scan" in parts:
            run_scan(root)
        if "mutants" in parts:
            run_mutants(root, only_mutant)
        if "cache" in parts:
            run_cache(root)

    if failures:
        print(f"\n{len(failures)} 件失敗: {failures}")
        return 1
    print("\nすべて通った")
    return 0


def run_contract_with_base(root: Path) -> None:
    repo = root / "withbase"
    target = build_fake(repo)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t",
         "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    for name, ok in contract_with_base(target, repo, "wb"):
        check(name, ok)


def run_scan(root: Path) -> None:
    print("判別（合成試料——全部通らなければならない）:")
    for name, ok in scan_contract(scan_ci_runs, full_runs, gated_runs, full_ungated_runs,
                                  trigger_reasons, untriggered_runs):
        check(name, ok)

    print("判別の変異（1 箇所ずつ壊す——契約が破れなければ失格）:")
    # **切れていなければ、当て先は必ず 2 箇所になって全件落ちる。**
    # **6 件の「当て先が 1 箇所」より、切れていないことを 1 行で言うほうが速い。**
    check("当て先を数える範囲が、辞書の手前で切れている", CODE_ONLY != SELF_SRC)
    for i, (name, (old, new)) in enumerate(SCAN_MUTANTS.items()):
        if CODE_ONLY.count(old) != 1:
            check(f"変異 `{name}` の当て先が 1 箇所", False)
            continue
        d = root / f"scan{i}"
        assert_not_real_repo(d)
        d.mkdir()
        p = d / "scanned.py"
        # **辞書より前に 1 箇所しか無いことを上で確かめてある**ので、
        # **最初の 1 件だけ置き換えれば、当たるのは判別の本体である。**
        p.write_text(SELF_SRC.replace(old, new, 1))
        scanned = load(p, f"scanned{i}")
        try:
            broken = [n for n, ok in scan_contract(scanned.scan_ci_runs, scanned.full_runs,
                                                   scanned.gated_runs, scanned.full_ungated_runs,
                                                   scanned.trigger_reasons, scanned.untriggered_runs)
                      if not ok]
        except Exception as e:  # 壊した判別が落ちた——契約は破れている（緑ではない）
            broken = [f"例外: {e!r}"]
        check(f"変異 `{name}` を契約が捕まえる", bool(broken))
        if not broken:
            print("       壊したのに契約が全部通った")


def run_mutants(root: Path, only: set[str] | None) -> None:
    print("変異（1 箇所ずつ壊す——契約が破れなければ失格）:")
    src = TARGET.read_text()
    for i, (name, (old, new)) in enumerate(MUTANTS.items()):
        if only is not None and name not in only:
            continue
        if src.count(old) != 1:
            check(f"変異 `{name}` の当て先が 1 箇所", False)
            continue
        d = root / f"mut{i}"
        t = build_fake(d)
        t.write_text(src.replace(old, new))
        # **最初に破れた表明で止める**（#1560）——変異は表明の 1 つでも破れれば捕まえているので、残りの段を回しても判定は変わらない。
        # 破れない変異（素通り）は全部の段を回す。本体そのままの契約（`main`）は止めずに全部を回す。
        broken = next(([n] for n, ok in contract_steps(t, d, f"m{i}") if not ok), [])
        check(f"変異 `{name}` を契約が捕まえる", bool(broken))
        if not broken:
            print("       壊したのに契約が全部通った")


if __name__ == "__main__":
    sys.exit(main())
