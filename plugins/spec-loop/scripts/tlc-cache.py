#!/usr/bin/env python3
"""TLC の検査の結果を、入力の指紋でキャッシュする（#1881）。変わっていないモデルを走らせ直さない。

usage（判定役が TLC を直に走らせる回）:
    python3 tlc-cache.py <作業ディレクトリ> <名前> --call '<呼び方と足したオプション>' [--timeout <秒>]

`<作業ディレクトリ>` で `<呼び方と足したオプション> <名前>.tla` を `sh` に渡す（`check-tlc.py` の `run_model` と同じ）。
**指紋が前に記録した回と同じなら TLC を起こさず**、記録した出力と終了コードと、その回が作業ディレクトリに書いたファイル（`-dump` の状態グラフなど）を返す。
出力の最後の行は `__TLC_CACHE__ <注記>` で、キャッシュから返したか（指紋・記録した日時・記録した回の検査の秒）・走らせて記録したか・使わなかったか（理由）を言う。
終了コードは TLC の終了コード（キャッシュから返した回は記録した値）。走りきらなかった（時間切れ・起動できない）回は 125、引数が違えば 2、信号で止められたら 128+信号の番号。

同梱の `check-formal-rerun.py` と `formal-statechart.py` は `--cache` を付けたときだけ、ここの `run` を読み込んで使う（付けなければ前と同じ——記録も読みもしない）。
dev-loop の `formal-sync.py`・正本の CI の雛形・`check-tlc.py` の確かめは使わない。

## 何を使ってよく、何に使わないか（ここが原本）

| 回 | キャッシュ |
| --- | --- |
| 判定だけが要る回——保存したモデルの走らせ直し（本体・陽性対照・到達の確かめ。`check-formal-rerun.py --cache`）、判定役が本体・陽性対照・到達の確かめを走らせる回 | 使ってよい |
| 状態グラフの回（`-dump dot,actionlabels <作業ディレクトリの直下の名前>`。`formal-statechart.py --cache`・判定役の図の対応の確かめ） | 使ってよい——書いた `.dot` も記録して返す |
| **反例のトレースの回**（`-dumpTrace` を含む呼び方。判定役が反例を取り直す回） | **使わない**——呼び方に `-dumpTrace` の語があれば記録も読みもしない（モデルを直した回にしか出ないので、効果が小さい） |
| 時間切れ・起動できない・信号で止められた回 | 記録しない（次の回は走らせる） |

**判定は今までどおり道具の出力で決まる**——返すのは、同じ入力で TLC が実際に出した出力をそのまま記録したものである。

## 指紋

sha256 で、次を全部混ぜる:

1. 形式の版（`spec-loop-tlc-cache 1`）
2. **走らせるコマンドの文字列**（呼び方・足したオプション・`<名前>.tla`）——オプションを 1 つ変えれば当たらない
3. **TLC のファイル**——コマンドを `shlex` で分けた語のうち、ファイルを指すもの（`/` を含み、作業ディレクトリから見て在る通常のファイル。`~`・`$変数` は展開する。
   `-cp`・`-classpath` の値と `:` を含む語は `:` で分ける）のパスとバイトの sha256。**先頭の語が `/` を含まなければ `PATH` で探したファイル**（`java`・`tlc`）も混ぜる。
   jar を差し替える・版を上げると当たらない。**1 つも決められなければキャッシュを使わない**（版の変わったことに気づけないので）
4. **作業ディレクトリの直下の `.tla`・`.cfg` の全部**の名前とバイトの sha256（コメントを含む。モデルが読まないものも入る——当たりにくくなるだけ）

置き場所は**正本の外**: 環境変数 `SPEC_LOOP_TLC_CACHE` のディレクトリ、無ければ `$XDG_CACHE_HOME/spec-loop/tlc`、それも無ければ `~/.cache/spec-loop/tlc`。
指紋ごとに `<指紋>/entry.json`（コマンド・終了コード・出力・記録した日時・秒）と `<指紋>/files/`（書いたファイル）。
**書いたファイル**は、走らせる前に無かったか中身の違う、作業ディレクトリの直下の通常のファイルのうち、`.tla`・`.cfg` でも `.` で始まる名前でもないもの。
書くときは一時の名前で作ってから名前を変える（途中で止まっても半端な記録を読まない）。30 日使わなかった記録は、記録するときに消す。

## 何を守り、何を守らないか

守る:

| 守ること | 破る形 |
| --- | --- |
| 指紋が同じなら TLC を起こさず、記録した終了コード・出力・書いたファイルを返し、キャッシュから返したこと（指紋・記録した日時）を言う | 変わっていないモデルを毎回走らせ直す（#1881 の 12〜17 分）・キャッシュの結果を走らせた結果と見分けられない |
| `.tla`・`.cfg` のバイト・コマンド（オプション）・呼び方に名の出る TLC のファイルのバイトのどれかが変われば当たらない | 直したモデル・上げた TLC の版・変えたオプションで、古い結果を返す |
| `-dumpTrace` を含む回は記録も読みもしない | 反例のトレース（Red テストになる）を取り直したつもりで古いものを返す |
| 時間切れ・起動できない回・信号で止められた回は記録しない | 走りきらなかった結果を次の回に返す |
| `-dump` の書く先が作業ディレクトリの直下の名前でなければ使わない | キャッシュから返した回で、外に書くはずの状態グラフが書かれない |
| TLC のファイルを 1 つも決められない呼び方では使わず、そう言う | 版の変わったことに気づけないまま返す |
| 記録が読めない・形が違う・コマンドが食い違う・書いたファイルが欠けていれば使わずに走らせ、記録し直す | 壊れた記録から誤った結果を返す |
| 記録の置き場所を作れない・書けなくても、走らせた結果は変えない | キャッシュの不具合で判定が変わる |
| 正本・作業ツリーに書かない（作業ディレクトリに書くのは、記録した回が書いたファイルを戻すときだけ） | 正本に記録が入り、`formal-baseline.py check` が落ちる・commit に混ざる |

守らない:

| 守らないもの | なぜ |
| --- | --- |
| **呼び方に名の出ないファイル**（ラッパーのスクリプトが中で読む jar・JDK・`EXTENDS` で作業ディレクトリの外から読むモジュール） | 呼び方から決められない。ラッパーを使う案件で TLC を上げたら、記録の置き場所を消すか、`--cache` を付けない |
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
TRACE_OPTION = "-dumpTrace"
DUMP_OPTION = "-dump"
CLASSPATH_OPTIONS = ("-cp", "-classpath", "--class-path")
MODEL_SUFFIXES = (".tla", ".cfg")
PRUNE_SECONDS = 30 * 24 * 3600
SAFE_NAME = re.compile(r"[^/\x00]+")
TIMEOUT = 600

EXIT_USAGE = 2
EXIT_INCOMPLETE = 125


class Uncacheable(Exception):
    """この回はキャッシュを使わない（理由）。"""


def root() -> Path:
    """記録の置き場所。"""
    if os.environ.get(ENV):
        return Path(os.environ[ENV])
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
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


def tool_files(words: list[str], workdir: Path) -> list[Path]:
    """コマンドの語のうち、ファイルを指すもの（TLC の jar・スクリプト）。先頭の語が `/` を含まなければ `PATH` で探す。"""
    found: list[Path] = []
    for i, word in enumerate(words):
        parts = word.split(":") if (i > 0 and words[i - 1] in CLASSPATH_OPTIONS) or ":" in word else [word]
        for part in parts:
            text = os.path.expanduser(os.path.expandvars(part))
            if not text:
                continue
            if "/" not in text:
                if i == 0:
                    which = shutil.which(text)
                    if which:
                        found.append(Path(which))
                continue
            path = Path(text) if os.path.isabs(text) else workdir / text
            if path.is_file():
                found.append(path)
    return list(dict.fromkeys(found))


def dump_target(words: list[str]) -> str | None:
    """`-dump [dot[,…]] <ファイル>` の書く先（無ければ None）。"""
    if DUMP_OPTION not in words:
        return None
    i = words.index(DUMP_OPTION) + 1
    if i < len(words) and words[i].split(",")[0] == "dot":
        i += 1
    return words[i] if i < len(words) else ""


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
    if target is not None and (not target or "/" in target):
        raise Uncacheable(f"{DUMP_OPTION} の書く先が作業ディレクトリの直下の名前でない（{target or '無い'}）")
    tools = tool_files(words, workdir)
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


def outputs(workdir: Path) -> dict[str, str]:
    """作業ディレクトリの直下の、記録の対象になりうるファイル（名前 → sha256）。"""
    seen: dict[str, str] = {}
    for path in workdir.iterdir():
        if path.suffix in MODEL_SUFFIXES or path.name.startswith(".") or path.is_symlink() or not path.is_file():
            continue
        seen[path.name] = digest(path)
    return seen


def lookup(fp: str, command: str, workdir: Path) -> tuple[int, str, str] | None:
    """記録があれば、書いたファイルを作業ディレクトリへ戻して (終了コード, 出力, 注記)。無い・使えなければ None。"""
    entry_dir = root() / fp
    try:
        entry = json.loads((entry_dir / ENTRY).read_text(encoding="utf-8"))
        if not (isinstance(entry, dict) and entry.get("format") == FORMAT and entry.get("fingerprint") == fp
                and entry.get("command") == command and isinstance(entry.get("rc"), int) and isinstance(entry.get("out"), str)
                and isinstance(entry.get("files"), list) and all(isinstance(n, str) and SAFE_NAME.fullmatch(n)
                                                                 and n not in (".", "..") for n in entry["files"])):
            return None
        sources = [entry_dir / FILES / n for n in entry["files"]]
        if not all(p.is_file() and not p.is_symlink() for p in sources):
            return None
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


def store(fp: str, command: str, rc: int, out: str, seconds: float, workdir: Path, before: dict[str, str]) -> str:
    """記録して注記を返す。書けなくても例外にしない。"""
    base = root()
    try:
        base.mkdir(parents=True, exist_ok=True)
        prune(base, time.time())
        written = [n for n, d in outputs(workdir).items() if before.get(n) != d]
        tmp = Path(tempfile.mkdtemp(prefix=".tmp-", dir=base))
        try:
            (tmp / FILES).mkdir()
            for n in written:
                shutil.copyfile(workdir / n, tmp / FILES / n)
            entry = {"format": FORMAT, "fingerprint": fp, "command": command, "rc": rc, "out": out, "seconds": round(seconds, 1),
                     "recorded": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": sorted(written)}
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


def run(call: str, workdir, name: str, timeout: int, started=None) -> tuple[int | None, str, str]:
    """`check-tlc.py` の `run_model` と同じ (終了コード, 出力) に、キャッシュの注記を足して返す。"""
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
    before = outputs(workdir)
    begun = time.monotonic()
    rc, out = tlc.run_model(call, str(workdir), name, timeout, started=started)
    if rc is None:
        return rc, out, "記録しない（走りきらなかった）"
    return rc, out, store(fp, command, rc, out, time.monotonic() - begun, workdir, before)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="TLC の検査の結果を入力の指紋でキャッシュして走らせる")
    parser.add_argument("workdir", type=Path, help="モデルの作業ディレクトリ（ここで走らせる）")
    parser.add_argument("name", help="モデルの名前（拡張子なし）")
    parser.add_argument("--call", required=True, help="呼び方と足したオプション（モデルのファイルの前まで）")
    parser.add_argument("--timeout", default=str(TIMEOUT), help=f"上限の秒（既定 {TIMEOUT}）")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else EXIT_USAGE
    if not args.timeout.isdigit() or int(args.timeout) < 1:
        print(f"--timeout は 1 以上の整数: {args.timeout!r}", file=sys.stderr)
        return EXIT_USAGE
    if not args.workdir.is_dir() or not args.name or "/" in args.name:
        print(f"作業ディレクトリが無いか、名前が違う: {args.workdir} {args.name!r}", file=sys.stderr)
        return EXIT_USAGE
    saved = tlc.current_signals()
    try:
        tlc.catch_signals(saved)
        try:
            rc, out, note = run(args.call, args.workdir, args.name, int(args.timeout))
        finally:
            tlc.restore_signals(saved)
    except tlc.Interrupted as stop:
        tlc.say(f"{MARK} 止められた（信号 {stop.signum}。TLC を止めた。記録していない）")
        return 128 + stop.signum
    sys.stdout.write(out if out.endswith("\n") or not out else out + "\n")
    print(f"{MARK} {note}")
    return EXIT_INCOMPLETE if rc is None else rc


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も 2
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）", file=sys.stderr)
        sys.exit(EXIT_USAGE)
