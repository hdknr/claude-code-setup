#!/usr/bin/env python3
"""TLC の検査の結果を、入力の指紋でキャッシュする（#1881）。変わっていないモデルを走らせ直さない。

usage（判定役が TLC を直に走らせる回）:
    python3 tlc-cache.py <作業ディレクトリ> <名前> --call '<呼び方と足したオプション>' [--timeout <秒>] [--report <報告のファイル>] [--no-cache --no-cache-reason <理由>]

`<作業ディレクトリ>` で `<呼び方と足したオプション> <名前>.tla` を `sh` に渡す（`check-tlc.py` の `run_model` と同じ）。
**指紋が前に記録した回と同じなら TLC を起こさず**、記録した出力と終了コードと、その回が書いた `-dump` の状態グラフを返す。
出力の最後の行は `__TLC_CACHE__ <注記>` で、キャッシュから返したか（指紋・記録した日時・記録した回の検査の秒）・走らせて記録したか・使わなかったか（理由）を言う。
終了コードは TLC の終了コード（キャッシュから返した回は記録した値）。走りきらなかった（時間切れ・起動できない）回は 125、引数が違えば 2、信号で止められたら（TLC が外から信号で殺された回も）128+信号の番号。

同梱の `check-formal-rerun.py` と `formal-statechart.py` は `--cache` を付けたときだけ、ここの `run` を読み込んで使う（付けなければ前と同じ——記録も読みもしない）。
**環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT` が `1` なら、2 つは `--cache` を付けなくても付けたのと同じにし、`--no-cache` で外す**（#1980。判定はここの `wanted`。autopilot の外側のループが起こす `claude` に渡す）。
dev-loop の `formal-sync.py`・正本の CI の雛形（`--no-cache` を付ける）・`check-tlc.py` の確かめは使わない。

- **`--no-cache`**（CLI。#1980）——記録も読みもせずに走らせる（反例を取り直す回など）。最後の行は `__TLC_CACHE__ キャッシュを使わない（--no-cache）`。
  **環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` の下では、`--no-cache-reason <理由>` の無い `--no-cache` を 2 で断る**（#2177。判定は `no_cache_refusal`。`check-formal-rerun.py`・`formal-statechart.py` も同じ）——
  判定役が、記録で全部合格した直後に自分の判断で全部走らせ直して約 28 分使った。CI（環境変数 `CI` が在る）では求めない。理由は出力に残す。
- **`--report <ファイル>`**（CLI。#1980）——出力を報告のファイルに書き、1 行目に `__FORMAL_RERUN_PID__ <pid>`、最後に `__FORMAL_RERUN_DONE__ exit=<終了コード>` を書く
  （`check-formal-rerun.py --report` と同じ印。`check-formal-rerun.py --wait <ファイル>` で待てる）。**既にあるファイルには書かずに 2**——前の回の報告（終わった・止まった）なら `check-formal-rerun.py --report` と同じく別の名前へ移し、同じ名前の `--wait` が前の印で 0 を返さないようにする。
  判定役が TLC を背景で走らせる回の、`;`・`>>` を並べたシェルの 1 行の代わりに、素の 1 行で起こすため（非対話の許可に当たる形。`references/formal-tlc.md` の「長く走る検査を待つ」）。

## 時間切れを覚える（`remember_timeout`。#1980）

`run(..., remember_timeout=True)` の回は、**時間切れで走りきらなかった指紋と秒を `<指紋>/timeout.json` に覚え、同じ指紋で `--timeout` が覚えた秒以下なら TLC を起こさずに時間切れを返す**
（出力の終わりに `（<秒> 秒で時間切れ）`、注記 `前の回に時間切れ（指紋 …・記録 …・<秒> 秒）——入力が同じなので試さない`）。モデル・呼び方・TLC のファイルのどれかが変われば指紋が変わり、試す。秒を延ばせば試す。
**使うのは `formal-statechart.py` だけ**——状態遷移図は判定に数えず（図を作れないことは抜ける条件に数えない）、600 秒で描けないモデルを毎回試して 10 分ずつ失っていた（#1980）。
**判定の回（`check-formal-rerun.py`）は使わない**——判定できなかった回は次の回に走らせ直す。時間切れでない失敗（起動できない・信号）は覚えない。

## 何を使ってよく、何に使わないか（ここが原本）

| 回 | キャッシュ |
| --- | --- |
| 判定だけが要る回——保存したモデルの走らせ直し（本体・陽性対照・到達の確かめ。`check-formal-rerun.py --cache`） | 使ってよい——当たるのは、前に同じ `check-formal-rerun.py --cache` が同じ入力で記録した回だけ（判定役が直に走らせる判定の回は `tlc-cache.py` を通さず、呼び方と作業ディレクトリのファイルの組も違う） |
| 状態グラフの回（`-dump dot,actionlabels <作業ディレクトリの直下の名前>`。`formal-statechart.py --cache`・判定役の図の対応の確かめ） | 使ってよい——書いた `.dot` も記録して返す |
| **反例のトレースの回**（`-dumpTrace` を含む呼び方。判定役が反例を取り直す回） | **使わない**——呼び方に `-dumpTrace` の語があれば記録も読みもしない（モデルを直した回にしか出ないので、効果が小さい） |
| 時間切れ・起動できない・信号で止められた回（TLC が外から殺された回も）・判定の印（`No error has been found`・違反の印）か走りきった印（`Finished in`）の無い回（構文の誤り・メモリ切れ・例外。違反を出した後に落ちた `-continue` の回も） | 記録しない（次の回は走らせる） |

**判定は今までどおり道具の出力で決まる**——返すのは、同じ入力で TLC が実際に出した出力をそのまま記録したものである。

## 指紋

sha256 で、次を全部混ぜる:

1. 形式の版（`spec-loop-tlc-cache 1`）
2. **走らせるコマンドの文字列**（呼び方・足したオプション・`<名前>.tla`）——オプションを 1 つ変えれば当たらない
3. **TLC のファイル**——コマンドを `shlex` で分けた語のうち、作業ディレクトリから見て在る通常のファイル（`.tla`・`.cfg` を除く。`~`・`$変数` は展開する。
   `-cp`・`-classpath` の値と `:` を含む語は `:` で分ける。`sh tlc.sh`・`-jar tla2tools.jar` の相対の名前も入る）のパスとバイトの sha256。**`/` を含まず作業ディレクトリにも無い語は `PATH` で探したファイル**（`java`・`tlc`。`env tlc`・`nice tlc` の後ろのコマンドも）を混ぜる。
   jar を差し替える・版を上げると当たらない。**1 つも決められなければキャッシュを使わない**（版の変わったことに気づけないので）。
   **`-cp` の値に通常のファイルでないもの（ディレクトリ・`*`・展開できない変数・無いパス）がある・`java` を引いたのに jar が 1 つも無い（CLASSPATH で読む）呼び方でも使わない**——`java` だけを混ぜて TLC 本体のバイトが入らない。
   `-dump` の書く先（前の回の出力）は混ぜない
4. **作業ディレクトリの直下の `.tla`・`.cfg` の全部**の名前とバイトの sha256（コメントを含む。モデルが読まないものも入る——当たりにくくなるだけ）

置き場所は**正本の外**: 環境変数 `SPEC_LOOP_TLC_CACHE` のディレクトリ、無ければ `$XDG_CACHE_HOME/spec-loop/tlc`、それも無ければ `~/.cache/spec-loop/tlc`。**相対パスの値は使わない**（cwd——正本の根でありうる——に作らない）。
指紋ごとに `<指紋>/entry.json`（コマンド・終了コード・出力・記録した日時・秒）と `<指紋>/files/`（書いたファイル）。
**書いたファイル**は `-dump` の書く先だけ（dot の書く先に `.dot` が無ければ TLC が足すので、足した名前。dot でない `-dump` は名前の規則を確かめていないので使わない）。
走らせる前に書く先を消し、走った後に無ければ記録しない。記録にファイルごとの sha256 を書き、読むときに照らす。`-dump` の回で書く先の無い記録は使わない。
TLC がほかに書くもの（`<名前>.dump_liveness.dot`・`states/`）は記録しない——`formal-statechart.py` が消すもの（#1594）。
書くときは一時の名前で作ってから名前を変える（途中で止まっても半端な記録を読まない）。30 日使わなかった記録は、記録するときに消す。

## 何を守り、何を守らないか

守る:

| 守ること | 破る形 |
| --- | --- |
| 指紋が同じなら TLC を起こさず、記録した終了コード・出力・書いたファイルを返し、キャッシュから返したこと（指紋・記録した日時）を言う | 変わっていないモデルを毎回走らせ直す（#1881 の 12〜17 分）・キャッシュの結果を走らせた結果と見分けられない |
| `.tla`・`.cfg` のバイト・コマンド（オプション）・呼び方に名の出る TLC のファイルのバイトのどれかが変われば当たらない | 直したモデル・上げた TLC の版・変えたオプションで、古い結果を返す |
| `-dumpTrace` を含む回は記録も読みもしない | 反例のトレース（Red テストになる）を取り直したつもりで古いものを返す |
| 時間切れ・起動できない回・信号で止められた回（負の終了コードと、`sh` が返す 128+信号——Linux の dash）・判定の印か走りきった印の無い回は記録しない | 走りきらなかった結果・一過性の失敗（メモリ切れ・`makeMetaDir`）を次の回からずっと返す |
| `-dump` の書く先が作業ディレクトリの直下の名前でなければ使わない | キャッシュから返した回で、外に書くはずの状態グラフが書かれない |
| TLC のファイルを 1 つも決められない呼び方・`-cp` に通常のファイルでないものがある呼び方・jar の無い `java` の呼び方では使わず、そう言う | 版の変わったことに気づけないまま返す |
| 記録が読めない・形が違う・コマンドが食い違う・書いたファイルが欠けた・中身が記録の sha256 と違えば使わずに走らせ、記録し直す | 壊れた記録から誤った結果を返す |
| 記録するファイルは `-dump` の書く先だけで、`-dump` の回は書く先を必ず記録して返す | 数 GB になりうる `dump_liveness.dot` を置き場所に溜める（#1594 の使い切りを `~/.cache` に移す） |
| 記録の置き場所を作れない・書けなくても、走らせた結果は変えない | キャッシュの不具合で判定が変わる |
| 正本・作業ツリーに書かない（作業ディレクトリに書くのは、記録した回が書いたファイルを戻すときだけ） | 正本に記録が入り、`formal-baseline.py check` が落ちる・commit に混ざる |
| `remember_timeout` の回だけ時間切れの指紋と秒を覚え、同じ指紋で秒が覚えた秒以下なら TLC を起こさず時間切れ（`None`）を返してそう言う。秒を延ばす・入力が変わると試す（#1980） | 600 秒で描けない状態遷移図を毎回試す・延ばしても試さない・判定の回が判定できなかった回を走らせ直さない |
| 時間切れでない走りきらなかった回（起動できない・信号）は覚えない | 一過性の失敗で、図をずっと試さない |
| 環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` の下では、理由の無い `--no-cache` を TLC を起こさずに 2 で断る。CI では断らない（#2177） | 判定役が理由なしに全部を走らせ直す・正本の CI の雛形が止まる |
| 環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` を `wanted` が既定の使うに読み、`--no-cache` はそれに依らず使わない（#1980） | autopilot で付け忘れた走らせ直しを毎回 TLC で走らせる・外したい回に外せない |
| CLI の `--report` は既にあるファイルに書かず（前の回の報告は脇へ移す）、1 行目に PID の行・最後に終わりの印（終了コード）を書く（#1980） | 前の回の印で待ちが 0 を返す・`--wait` が読めない形 |

守らない:

| 守らないもの | なぜ |
| --- | --- |
| **呼び方に名の出ないファイル**（ラッパーのスクリプトが中で読む jar・JDK・`EXTENDS` で作業ディレクトリの外から読むモジュール・作業ディレクトリの下の入れ子のディレクトリのファイル——TLC は入れ子を探さない） | 呼び方から決められない。ラッパーを使う案件で TLC を上げたら、記録の置き場所を消すか、`--cache` を付けない |
| **TLC の結果が入力のほかで変わる形**（メモリ・時間で結果の変わる検査） | 判定と全部をたどった回の状態数はワーカーの数で変わらないことは `check-tlc.py` の「ワーカーの数と指紋」で確かめた。反例で止まった回の状態数・`-workers auto` の反例の経路は回ごとに変わるが、記録した 1 回のものを返す（判定には使わない） |
| **記録の置き場所の大きさ** | 状態グラフは数百 MB になりうる。30 日使わなかったものだけを消す。要らなければ置き場所ごと消してよい |
| **同時に同じ指紋を記録する 2 つの回** | 後から名前を変えたほうは捨てる（どちらも同じ入力の結果） |

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tlc = _load("check_tlc", "check-tlc.py")

FORMAT = "spec-loop-tlc-cache 1"
ENV = "SPEC_LOOP_TLC_CACHE"
ENTRY = "entry.json"
FILES = "files"
MARK = "__TLC_CACHE__"
TIMEOUT_ENTRY = "timeout.json"  # 時間切れを覚える記録（#1980。`remember_timeout` の回だけ）
DEFAULT_ENV = "SPEC_LOOP_TLC_CACHE_DEFAULT"  # `1` なら check-formal-rerun.py・formal-statechart.py の既定を「使う」にする（#1980）
TIMED_OUT = re.compile(r"\n（([0-9]+) 秒で時間切れ）$")  # `check-tlc.py` の `run_model` が時間切れの回の出力の終わりに足す行
TRACE_OPTION = "-dumpTrace"
NOT_DOT = "\x00not-dot"  # dot でない `-dump` の印（名前としては現れない）
DUMP_OPTION = "-dump"
CLASSPATH_OPTIONS = ("-cp", "-classpath", "--class-path")
MODEL_SUFFIXES = (".tla", ".cfg")
PRUNE_SECONDS = 30 * 24 * 3600
SAFE_NAME = re.compile(r"[^/\x00]+")
TIMEOUT = 600
# 判定を出して終わった回の印（`check-formal-rerun.py` の判定と同じ文字列）。どれも無い回は記録しない
VERDICT_MARKS = (tlc.GOOD_MARK, tlc.BROKEN_MARK, *tlc.TEMPORAL_MARKS, "Deadlock reached")
# 走りきった回の印——違反を出した後にメモリ切れ・例外で落ちた回（`-continue`）には出ない。本物の TLC 2.19 は違反・行き止まり・`-continue` の回にも出す
FINISHED_MARK = "Finished in"
# `sh` が子の信号を返す 128+信号の範囲（1〜31）
SHELL_SIGNAL_LOW, SHELL_SIGNAL_HIGH = 128, 160

EXIT_USAGE = 2
EXIT_INCOMPLETE = 125


def wanted(cache: bool, no_cache: bool) -> bool:
    """CLI の `--cache`・`--no-cache` と環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT` から、キャッシュを使うか（#1980）。"""
    if no_cache:
        return False
    return cache or os.environ.get(DEFAULT_ENV) == "1"


def no_cache_refusal(no_cache: bool, reason: str | None) -> str | None:
    """理由の無い `--no-cache` を断る文（断らなければ None。#2177）。autopilot の外側のループの中だけで求め、CI では求めない。"""
    if reason is not None and not no_cache:
        return "--no-cache-reason は --no-cache と一緒に付ける"
    if not no_cache or os.environ.get(DEFAULT_ENV) != "1" or os.environ.get("CI"):
        return None
    if reason is None or not reason.strip():
        return ("--no-cache には理由が要る（--no-cache-reason <理由>）——入力の指紋が同じなら、記録は同じ入力で TLC が出した出力である。"
                "確かめ直すためだけに外さない")
    return None


def no_cache_note(reason: str | None) -> str:
    return "キャッシュを使わない（--no-cache" + (f"。理由: {reason.strip()}" if reason and reason.strip() else "") + "）"


class Uncacheable(Exception):
    """この回はキャッシュを使わない（理由）。"""


def root() -> Path:
    """記録の置き場所。"""
    if os.path.isabs(os.environ.get(ENV, "")):
        return Path(os.environ[ENV])
    xdg = os.environ.get("XDG_CACHE_HOME", "")
    base = xdg if os.path.isabs(xdg) else os.path.join(os.path.expanduser("~"), ".cache")  # 相対パスの値は使わない——cwd（正本の根でありうる）に記録を作らない
    return Path(base) / "spec-loop" / "tlc"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def command_of(call: str, name: str) -> str:
    """`check-tlc.py` の `run_model` が `sh` に渡すコマンドと同じ文字列。"""
    return f"{call} {name}.tla"


def tool_files(words: list[str], workdir: Path, target: str | None = None) -> list[Path]:
    """コマンドの語のうち、ファイルを指すもの（TLC の jar・スクリプト）。`/` を含まず作業ディレクトリにも無い語は `PATH` で探す。

    `-cp` の値に、バイトを混ぜられないもの（ディレクトリ・ワイルドカード・展開できない変数・無いパス）があれば Uncacheable。
    """
    found: list[Path] = []
    for i, word in enumerate(words):
        classpath = i > 0 and words[i - 1] in CLASSPATH_OPTIONS
        parts = word.split(":") if classpath or ":" in word else [word]
        for part in parts:
            text = os.path.expanduser(os.path.expandvars(part))
            if not text:
                continue
            path = Path(text) if os.path.isabs(text) else workdir / text
            if classpath and ("*" in text or "$" in text or not path.is_file()):
                raise Uncacheable(f"-cp の値 {part!r} が通常のファイルでない（ディレクトリ・ワイルドカード・変数・無いパス）——TLC の版が変わっても気づけない")
            if "/" not in text and not (workdir / text).is_file():
                which = shutil.which(text)  # 起動の語（`env`・`nice`・`time`）の後ろのコマンドも引く
                if which:
                    found.append(Path(which))
                continue
            if path.is_file() and path.suffix not in MODEL_SUFFIXES and text != target:  # `-dump` の書く先は前の回の出力
                found.append(path)
    found = list(dict.fromkeys(found))
    if any(p.name == "java" for p in found) and not any(p.suffix == ".jar" for p in found):
        raise Uncacheable("`java` で走らせるのに呼び方に jar が無い（CLASSPATH などで読む）——TLC の版が変わっても気づけない")
    return found


def dump_target(words: list[str]) -> str | None:
    """`-dump [dot[,…]] <ファイル>` の書く先（`-dump` が無ければ None・名前が無ければ空・dot でなければ NOT_DOT）。"""
    if DUMP_OPTION not in words:
        return None
    i = words.index(DUMP_OPTION) + 1
    if i < len(words) and words[i].split(",")[0] == "dot":
        name = words[i + 1] if i + 1 < len(words) else ""
        # TLC は dot の書く先に `.dot` が無ければ足す（本物の TLC 2.19 で `-dump dot,actionlabels Gx` が `Gx.dot` を書いた）
        return name if not name or name.endswith(".dot") else name + ".dot"
    return "" if i >= len(words) else NOT_DOT


def model_files(workdir: Path) -> list[Path]:
    return sorted(p for p in workdir.iterdir() if p.suffix in MODEL_SUFFIXES and p.is_file())


def fingerprint(call: str, workdir: Path, name: str) -> str:
    """この回の指紋。キャッシュを使えない回は Uncacheable。"""
    command = command_of(call, name)
    try:
        words = shlex.split(command)
    except ValueError as e:
        raise Uncacheable(f"呼び方を語に分けられない（{e}）")
    if TRACE_OPTION in words:
        raise Uncacheable(f"反例のトレースの回（{TRACE_OPTION}）は記録しない")
    target = dump_target(words)
    if target is NOT_DOT:
        raise Uncacheable(f"dot でない {DUMP_OPTION} は書く先の名前の規則を確かめていない")
    if target is not None and (not target or "/" in target):
        raise Uncacheable(f"{DUMP_OPTION} の書く先が作業ディレクトリの直下の名前でない（{target or '無い'}）")
    tools = tool_files(words, workdir, target)
    if not tools:
        raise Uncacheable("呼び方から TLC のファイル（jar・スクリプト）を決められない——版が変わっても気づけない")
    h = hashlib.sha256()

    def feed(*items: str) -> None:
        for item in items:
            data = item.encode("utf-8", "surrogateescape")
            h.update(len(data).to_bytes(8, "big") + data)

    feed(FORMAT, command)
    for path in tools:
        feed("tool", str(path), digest(path))
    for path in model_files(workdir):
        feed("model", path.name, digest(path))
    return h.hexdigest()


def written_file(workdir: Path, target: str | None) -> dict[str, str]:
    """記録の対象になるファイル——`-dump` の書く先だけ（名前 → sha256。無ければ空）。

    ほかに TLC が書くもの（`<名前>.dump_liveness.dot`・`states/`）は記録しない——#1594 で呼ぶ側が消すもの。
    """
    if not target:
        return {}
    path = workdir / target
    if path.is_symlink() or not path.is_file():
        return {}
    return {target: digest(path)}


def judged(out: str) -> bool:
    """TLC が判定を出して終わったか（判定の印か違反の印がある）。"""
    return FINISHED_MARK in out and any(mark in out for mark in VERDICT_MARKS)


def lookup(fp: str, command: str, workdir: Path) -> tuple[int, str, str] | None:
    """記録があれば、書いたファイルを作業ディレクトリへ戻して (終了コード, 出力, 注記)。無い・使えなければ None。"""
    entry_dir = root() / fp
    try:
        entry = json.loads((entry_dir / ENTRY).read_text(encoding="utf-8"))
        if not (isinstance(entry, dict) and entry.get("format") == FORMAT and entry.get("fingerprint") == fp
                and entry.get("command") == command and isinstance(entry.get("rc"), int) and isinstance(entry.get("out"), str)
                and isinstance(entry.get("files"), dict) and all(isinstance(n, str) and SAFE_NAME.fullmatch(n) and n not in (".", "..")
                                                                 and isinstance(d, str) for n, d in entry["files"].items())):
            return None
        target = dump_target(shlex.split(command))
        if target and target not in entry["files"]:
            return None  # `-dump` の回なのに状態グラフの無い記録
        sources = [entry_dir / FILES / n for n in entry["files"]]
        if not all(p.is_file() and not p.is_symlink() and digest(p) == entry["files"][p.name] for p in sources):
            return None  # 欠けた・中身の変わった記録
        for source in sources:
            shutil.copyfile(source, workdir / source.name)
        os.utime(entry_dir)  # 使った——30 日の片付けで消さない
    except (OSError, ValueError):
        return None
    seconds = entry.get("seconds")
    took = f"・記録した回の検査 {seconds:.1f} 秒" if isinstance(seconds, (int, float)) else ""
    return entry["rc"], entry["out"], f"キャッシュから（指紋 {fp[:16]}・記録 {entry.get('recorded', '不明')}{took}）"


def prune(base: Path, now: float) -> None:
    for path in base.iterdir():
        try:
            if path.is_dir() and not path.is_symlink() and now - path.stat().st_mtime > PRUNE_SECONDS:
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            pass


def store(fp: str, command: str, rc: int, out: str, seconds: float, workdir: Path, target: str | None) -> str:
    """記録して注記を返す。書けなくても例外にしない。"""
    base = root()
    try:
        base.mkdir(parents=True, exist_ok=True)
        prune(base, time.time())
        written = written_file(workdir, target)  # 走らせる前から同じ中身があっても記録する——当たった回に戻せるように
        tmp = Path(tempfile.mkdtemp(prefix=".tmp-", dir=base))
        try:
            (tmp / FILES).mkdir()
            for n in written:
                shutil.copyfile(workdir / n, tmp / FILES / n)
            entry = {"format": FORMAT, "fingerprint": fp, "command": command, "rc": rc, "out": out, "seconds": round(seconds, 1),
                     "recorded": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": dict(sorted(written.items()))}
            (tmp / ENTRY).write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
            target = base / fp
            if target.exists():  # 使えなかった（壊れた・食い違う）記録——走らせ直した結果で置き換える
                shutil.rmtree(target, ignore_errors=True)
            try:
                os.rename(tmp, target)
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True)  # 同時に記録した回が先にあった——同じ入力の結果なので捨てる
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
    except OSError as e:
        return f"記録できなかった（{e}。結果は変えていない）"
    return f"走らせて記録した（指紋 {fp[:16]}）"


def timed_out_before(fp: str, timeout: int) -> str | None:
    """同じ指紋で、覚えた秒以上の `timeout` で時間切れになった記録があれば、その注記（#1980）。"""
    path = root() / fp / TIMEOUT_ENTRY
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))
        seconds = entry.get("timeout") if isinstance(entry, dict) and entry.get("fingerprint") == fp else None
        if not isinstance(seconds, int) or isinstance(seconds, bool) or timeout > seconds:
            return None
        os.utime(path.parent)  # 使った——30 日の片付けで消さない
    except (OSError, ValueError):
        return None
    return f"前の回に時間切れ（指紋 {fp[:16]}・記録 {entry.get('recorded', '不明')}・{seconds} 秒）——入力が同じなので試さない"


def remember(fp: str, timeout: int) -> str:
    """時間切れの指紋と秒を覚えて注記を返す。書けなくても例外にしない（#1980）。"""
    base = root()
    try:
        base.mkdir(parents=True, exist_ok=True)
        prune(base, time.time())
        entry_dir = base / fp
        entry_dir.mkdir(exist_ok=True)
        tmp = entry_dir / f".{TIMEOUT_ENTRY}.{os.getpid()}"
        tmp.write_text(json.dumps({"format": FORMAT, "fingerprint": fp, "timeout": timeout,
                                   "recorded": datetime.now(timezone.utc).isoformat(timespec="seconds")}), encoding="utf-8")
        os.replace(tmp, entry_dir / TIMEOUT_ENTRY)
    except OSError as e:
        return f"記録しない（走りきらなかった。時間切れを覚えられなかった: {e}）"
    return f"記録しない（走りきらなかった）。時間切れを覚えた（指紋 {fp[:16]}・{timeout} 秒）——入力が同じなら次から試さない"


def run(call: str, workdir, name: str, timeout: int, started=None, remember_timeout: bool = False) -> tuple[int | None, str, str]:
    """`check-tlc.py` の `run_model` と同じ (終了コード, 出力) に、キャッシュの注記を足して返す。
    `remember_timeout` なら時間切れを覚え、覚えた指紋は秒が覚えた秒以下のあいだ試さない（#1980。`formal-statechart.py` だけ）。"""
    workdir = Path(workdir)
    command = command_of(call, name)
    try:
        fp = fingerprint(call, workdir, name)
    except Uncacheable as e:
        rc, out = tlc.run_model(call, str(workdir), name, timeout, started=started)
        return rc, out, f"キャッシュを使わない（{e}）"
    except OSError as e:
        rc, out = tlc.run_model(call, str(workdir), name, timeout, started=started)
        return rc, out, f"キャッシュを使わない（指紋を取れない: {e}）"
    hit = lookup(fp, command, workdir)
    if hit is not None:
        return hit
    if remember_timeout:
        before = timed_out_before(fp, timeout)
        if before is not None:
            return None, f"\n（{timeout} 秒で時間切れ）", before
    target = dump_target(shlex.split(command))
    if target:
        (workdir / target).unlink(missing_ok=True)  # 前の回の残りを、この回が書いたものと読まない
    begun = time.monotonic()
    rc, out = tlc.run_model(call, str(workdir), name, timeout, started=started)
    if rc is None:
        if remember_timeout and TIMED_OUT.search(out):
            return rc, out, remember(fp, timeout)
        return rc, out, "記録しない（走りきらなかった）"
    if rc < 0 or SHELL_SIGNAL_LOW < rc < SHELL_SIGNAL_HIGH:
        # 負は `sh` が TLC を exec した形（bash）、128+信号は `sh` が子として待った形（dash。Linux の `/bin/sh`）。
        # 128+信号と重なる TLC のエラーの終了コード（150〜153）は判定の印を出さないので、どのみち記録しない
        return rc, out, f"記録しない（TLC が信号で止まった・終了コード {rc}）"
    if not judged(out):
        return rc, out, "記録しない（判定の印が無い——TLC が判定を出さずに終わった）"
    if target and not written_file(workdir, target):
        return rc, out, f"記録しない（{DUMP_OPTION} の書く先 {target} が書かれていない）"
    return rc, out, store(fp, command, rc, out, time.monotonic() - begun, workdir, target)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="TLC の検査の結果を入力の指紋でキャッシュして走らせる")
    parser.add_argument("workdir", type=Path, help="モデルの作業ディレクトリ（ここで走らせる）")
    parser.add_argument("name", help="モデルの名前（拡張子なし）")
    parser.add_argument("--call", required=True, help="呼び方と足したオプション（モデルのファイルの前まで）")
    parser.add_argument("--timeout", default=str(TIMEOUT), help=f"上限の秒（既定 {TIMEOUT}）")
    parser.add_argument("--report", type=Path, help="出力と印を書く報告のファイル（新しく作る。check-formal-rerun.py --wait で待つ。#1980）")
    parser.add_argument("--no-cache", action="store_true", help="記録も読みもせずに走らせる（#1980）")
    parser.add_argument("--no-cache-reason", help="--no-cache の理由（#2177）")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else EXIT_USAGE
    if not args.timeout.isdigit() or int(args.timeout) < 1:
        print(f"--timeout は 1 以上の整数: {args.timeout!r}", file=sys.stderr)
        return EXIT_USAGE
    refusal = no_cache_refusal(args.no_cache, args.no_cache_reason)
    if refusal:
        print(refusal, file=sys.stderr)
        return EXIT_USAGE
    if not args.workdir.is_dir() or not args.name or "/" in args.name:
        print(f"作業ディレクトリが無いか、名前が違う: {args.workdir} {args.name!r}", file=sys.stderr)
        return EXIT_USAGE
    if args.report is None:
        return checked(args)
    return reported(args)


def checked(args: argparse.Namespace) -> int:
    saved = tlc.current_signals()
    try:
        tlc.catch_signals(saved)
        try:
            if args.no_cache:
                rc, out = tlc.run_model(args.call, str(args.workdir), args.name, int(args.timeout))
                note = no_cache_note(args.no_cache_reason)
            else:
                rc, out, note = run(args.call, args.workdir, args.name, int(args.timeout))
        finally:
            tlc.restore_signals(saved)
    except tlc.Interrupted as stop:
        tlc.say(f"{MARK} 止められた（信号 {stop.signum}。TLC を止めた。記録していない）")
        return 128 + stop.signum
    sys.stdout.write(out if out.endswith("\n") or not out else out + "\n")
    print(f"{MARK} {note}")
    if rc is None:
        return EXIT_INCOMPLETE
    return 128 - rc if rc < 0 else rc


def reported(args: argparse.Namespace) -> int:
    """`--report` の回（#1980）。印の書き方は `check-formal-rerun.py` の `--report` の部品を読み込んで使う——写さない。"""
    rerun = _load("check_formal_rerun", "check-formal-rerun.py")
    import signal
    try:
        fd = rerun.open_report(args.report)
    except FileExistsError:
        # 前の回の印を同じ名前の --wait が読んで 0 を返さないよう、check-formal-rerun.py の --report と同じく脇へ移す（#1980 の 2 パス目）
        aside = rerun.set_aside(args.report)
        moved = f"前の回の報告は {aside} へ移した——同じ名前の --wait は 6（起動していない）になる" if aside else "前の回の報告ではないか、まだ走っているので動かしていない"
        print(f"報告のファイルが既にある——書かない（{moved}。起こすたびに新しい名前にする）: {args.report}", file=sys.stderr)
        return EXIT_USAGE
    except OSError as e:
        print(f"報告のファイルを作れない: {args.report}（{e}）", file=sys.stderr)
        return EXIT_USAGE
    try:
        code = checked(args)
    except Exception as e:  # 想定外の例外でも終わりの印を書く——待つ側を待たせ続けない
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）", file=sys.stderr)
        code = EXIT_USAGE
    signal.pthread_sigmask(signal.SIG_BLOCK, tlc.SIGNALS)  # 印を書く間の信号は待たせ、書いた後は捨てる——印と終了コードを食い違わせない
    rerun.close_report(fd, code)
    for sig in tlc.SIGNALS:
        signal.signal(sig, signal.SIG_IGN)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も 2
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）", file=sys.stderr)
        sys.exit(EXIT_USAGE)
