#!/usr/bin/env python3
"""モックレビュー（`/spec-loop:mock-review`。#1808）の、機械で決まる部分——記録の書き込みと検査・確かめ中か・確かめの間の変更・モックの生成。

usage:
  python3 mock-review.py start   <正本の根> [--date <YYYY-MM-DD>]
  python3 mock-review.py add     <正本の根> --finding <指摘> --triage <振り分け> [--target <対象>] [--record <記録>] [--date <YYYY-MM-DD>]
  python3 mock-review.py status  <正本の根>
  python3 mock-review.py check   <正本の根>
  python3 mock-review.py changes <正本の根>
  python3 mock-review.py finish  <正本の根> [--date <YYYY-MM-DD>]
  python3 mock-review.py mock    <正本の根> [--screen-spec <screen-spec のプラグインの根>]

**決まりの正は `references/tree.md` の「モックレビューの記録」である**（このプラグインの中にある）。下の定数（置き場所・列・種類・振り分け・
起票元の詳細）はそこに書いた決まりの写しで、写しがずれていないかは、このプラグインを置いているリポジトリ（hdknr/claude-code-setup）のテスト
test-mock-review.py が突き合わせる。

記録は spec-loop の置き場所（`references/versions.md` の「spec-loop の置き場所」。#1945。直下の形なら正本の根の直下）の `mock-review/v<n>.csv`（`n` は作業中の版——正本のディレクトリの版で番号が最大のもの。ただし前の版の記録に確かめ中のものがあれば、
終えるまでそちらを使う）。口:

- **`start`**——確かめを始める。`開始` の行（日付と、いまの `HEAD` のコミット）を足す。記録が無い（空のファイルも）なら見出しから作る。
- **`add`**——利用者の指摘を 1 件、振り分けと一緒に `指摘` の行として足す。
- **`status`**——確かめ中か（最後の `開始` の後に `終了` が無い）を終了コードで返し、振り分けごとの件数を出す。**何も書かない**。
- **`check`**——記録を検査する。**何も書かない**。
- **`changes`**——最後の `開始` のコミットから、`終了` のコミット（確かめ中なら作業ツリー）までに、正本のディレクトリの下で足した・変えた・消したファイルと、
  重ね合わせた全体の `spec/` のテストケースの番号（`check-spec-exit.py` の `case_rows`）の足した・変えた・消したを出す。**何も書かない**。
- **`finish`**——確かめを終える。`終了` の行（日付と `HEAD`）を足し、`changes` と同じものを仕様レビューの対象として出す。
- **`mock`**——画面の表があれば、screen-spec の `build-mock.py` を子のプロセスで呼んでモックを作る（確かめ中なら `--since <開始のコミット>`）。

**守ること**:

- 記録の見出しは `COLUMNS` と同じ文字列・同じ順。`種類` は `開始`・`指摘`・`終了`、`日付` は `YYYY-MM-DD`。どのセルも改行を含まない。反すれば 1
- `指摘` の行は `指摘` を空にせず、`振り分け` は `モックだけ直す`・`起票`・`見た目` のどれか。`モックだけ直す` は `記録`（直した場所）を空にしない。反すれば 1
- `起票` の `記録` は共有の層の Q&A の番号を 1 つ以上だけ並べ（`、`・`,`・空白で区切る）、どれも重ね合わせた全体の共有の表に在る。内部の層の番号・表に無い番号・番号でない語は 1
- `開始`・`終了` の行は `対象`・`指摘`・`振り分け` を空にし、`記録` はこの正本の git に在るコミットの 40 桁の SHA。反すれば 1
- 順の決まり——`指摘` と `終了` は確かめ中にだけ、`開始` は確かめ中でないときだけ置ける。反すれば 1
- `start`・`add`・`finish` は、足した後の記録全体を検査に当て、通らなければ書かない（1）。確かめ中に `start`、確かめ中でないときの `add`・`finish` は 1 で書かない
- `start`・`finish` は正本のディレクトリに commit していない変更（追跡していないファイルを含む）があれば 1 で書かない（spec-loop の置き場所が正本のディレクトリの下なら、その下の変更は数えない——#1945）
- 前の版の記録に確かめ中のものがあれば、作業中の版が進んでもそれを読み書きする。確かめ中の記録が 2 つ以上なら 1。前の版の記録は見出しと確かめ中か（開始・終了の並び）だけを見て、使う記録だけを全部検査する（前の版の記録の見出しが違えば 1）。空白と改行だけの記録のファイルは無いのと同じで、見出しから書く
- `status` は確かめ中なら 3、そうでなければ 0（記録が無いときも 0）。確かめ中の出力は、仕様レビューと scaffold を勧めない行を含む
- `changes` と `finish` が出すのは、最後の `開始` のコミットからの正本のディレクトリの下の変更だけ（開始より前の変更・正本のディレクトリの外は出さない。spec-loop の置き場所が正本のディレクトリの下なら、その下も出さない——#1945）。確かめ中は commit していない変更と追跡していないファイルも出す
- `mock` は、画面の表が無ければ screen-spec を探さずに 3、見つからなければ 4、見つかれば `build-mock.py <docs> --spec-loop <このプラグインの根>`（確かめ中なら `--since <開始のコミット>`）の終了コードをそのまま返す
- 書くのは記録のファイルだけで、`start`・`add`・`finish` のときだけ（`status`・`check`・`changes`・`mock` は正本を書かない。`__pycache__` も書かない）。既にある記録の BOM と改行（CRLF か LF）を保って行を足す

終了コード:

- 0: 書いた・出した。`status` は確かめ中でない
- 1: 記録が決まりに反する・口の前提に反する（確かめ中でない `add` など）・`finish` の前に commit していない。何も書いていない
- 2: 判定していない——引数の誤り・正本や版が読めない・git でない・コミットを読めない・書けない・想定外の例外
- 3: `status` は確かめ中。`mock` は画面の表が無い（手で書いたモック `requirements/mocks/` を開く）
- 4: `mock` で、画面の表があるのに screen-spec が見つからない

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリと `git` だけ**を使う。版の重ね合わせと正本のディレクトリの名前は `merge-versions.py`、
テストケースの番号は `check-spec-exit.py`、画面の表が在るかと screen-spec の見つけ方は `screen-gate.py` を読む（写さない）。

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **振り分けが正しいか**（見た目でない指摘を `見た目` にする・仕様に関わる直しを `モックだけ直す` にする） | 判断であって一意に決まらない。スキルが利用者と決める |
| **`モックだけ直す` の `記録` の場所に、本当に直しが入ったか** | 場所の文字列を写すだけ。直したものは確かめの間の変更（`changes`）と利用者の目で見る |
| **`起票` の番号が、その指摘から起票した行か** | 番号が共有の表に在ることだけを見る |
| **確かめの間に、正本のディレクトリの外（`screen-spec/samples/` などの版の外の見本・描き方の差し替え）で変えたもの** | 仕様レビューの対象ではない（仕様でない）。`モックだけ直す` の `記録` に残る |
| **spec-review・scaffold・autopilot を、確かめ中に止めること** | 決まりは「勧めない」で、利用者が直に呼んだときは止めない（`references/tree.md` の「モックレビューの記録」） |
| **記録を git の履歴で書き換えたこと**（commit した記録の行を後から消す） | 見るのはいまの記録だけ |
"""
from __future__ import annotations

import argparse
import csv
import datetime
import importlib.util
import io
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # 読み込む spec-loop のスクリプトの `__pycache__` を書かない
PLUGIN_ROOT = HERE.parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mv = _load("merge_versions", "merge-versions.py")
se = _load("check_spec_exit", "check-spec-exit.py")
sg = _load("screen_gate", "screen-gate.py")

# ---- `references/tree.md` の「モックレビューの記録」の写し
RECORD_DIR = "mock-review"
RECORD_NAME = "v{n}.csv"
COLUMNS = ["種類", "日付", "対象", "指摘", "振り分け", "記録"]
KIND_START, KIND_FINDING, KIND_END = "開始", "指摘", "終了"
KINDS = (KIND_START, KIND_FINDING, KIND_END)
TRIAGE_MOCK, TRIAGE_ASK, TRIAGE_LOOK = "モックだけ直す", "起票", "見た目"
TRIAGES = (TRIAGE_MOCK, TRIAGE_ASK, TRIAGE_LOOK)
SOURCE_DETAIL = "要求確定（モックレビュー {date}）"
# ---- 写しここまで

DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
SHA = re.compile(r"[0-9a-f]{40}")
SEPARATORS = re.compile(r"[、,\s]+")
QA_PATH = "shared/qa.csv"
SPEC_PREFIX = "spec/"
EXIT_OK, EXIT_FAIL, EXIT_UNJUDGED, EXIT_PENDING, EXIT_STOPPED = 0, 1, 2, 3, 4


class Stop(Exception):
    """判定していない（終了コード 2）。"""


# ---------------------------------------------------------------- 共通

def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    except OSError as e:
        raise Stop(f"git を起動できない（{e}）") from None


def git_text(root: Path, *args: str) -> str:
    proc = git(root, *args)
    if proc.returncode != 0:
        raise Stop(f"git {' '.join(args)} が失敗した: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace")


class Canon:
    """正本の根・正本のディレクトリ・作業中の版・重ね合わせた全体の共有の Q&A の番号。"""

    def __init__(self, root: Path):
        if not root.is_dir():
            raise Stop(f"{root}: 正本の根が無い")
        self.root = root
        try:
            self.name = mv.canon_dir(root)
            self.place = mv.spec_loop_dir(root)  # spec-loop の置き場所（#1945）
        except mv.CanonDirError as e:
            raise Stop(str(e)) from None
        self.record_dir = mv.spec_loop_join(self.place, RECORD_DIR)
        self.docs = root / self.name
        if not self.docs.is_dir():
            raise Stop(f"{self.docs}: 正本の {self.name}/ が無い")
        try:
            problems, versions, _, canon = mv.merge(self.docs)
        except mv.Unreadable as e:
            raise Stop(str(e)) from None
        if problems:
            raise Stop("版を重ねられない:\n" + "\n".join(f"  {p}" for p in problems))
        self.version = max(n for n, _ in versions)
        self.canon = canon
        self.record_version = self.version
        self.record = root / self.record_dir / RECORD_NAME.format(n=self.version)
        rows = list(csv.DictReader(io.StringIO(canon.get(QA_PATH, b"").decode("utf-8-sig"), newline="")))
        self.shared = {(r.get("No") or "").strip() for r in rows}

    def rel(self) -> str:
        return f"{self.record_dir}/{RECORD_NAME.format(n=self.record_version)}"

    def use(self, version: int) -> None:
        self.record_version = version
        self.record = self.root / self.record_dir / RECORD_NAME.format(n=version)

    def pathspec(self) -> list[str]:
        """正本のディレクトリの下の変更を見るパス。spec-loop の置き場所が正本のディレクトリの下なら、その下（記録と道具）を外す（#1945）。"""
        spec = [self.name + "/"]
        if mv.spec_loop_in_canon(self.place, self.name) is not None:
            spec.append(f":(exclude){self.place}")
        return spec


def read_record(canon: Canon) -> tuple[bytes | None, list[str] | None, list[dict[str, str]]]:
    """(元のバイト, 見出し, 行)。ファイルが無ければ (None, None, [])。空行は飛ばす。"""
    try:
        data = canon.record.read_bytes()
    except FileNotFoundError:
        return None, None, []
    except OSError as e:
        raise Stop(f"{canon.record}: 読めない（{e.strerror}）") from None
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Stop(f"{canon.record}: UTF-8 で読めない") from None
    if not text.strip():  # 空白と改行だけのファイルは、記録が無いのと同じ（足すときは見出しから書く）
        return data, None, []
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader, None)
    rows = []
    for fields in reader:
        if not any(f.strip() for f in fields):
            continue
        rows.append({column: (fields[i] if i < len(fields) else "") for i, column in enumerate(header or [])}
                    | ({"__extra__": "1"} if header is not None and len(fields) > len(header) else {}))
    return data, header, rows


def commit_exists(canon: Canon, sha: str) -> bool:
    return git(canon.root, "cat-file", "-e", f"{sha}^{{commit}}").returncode == 0


def numbers_in(text: str) -> list[str]:
    return [word for word in SEPARATORS.split(text.strip()) if word]


def validate(canon: Canon, header: list[str] | None, rows: list[dict[str, str]]) -> tuple[list[str], dict | None]:
    """(決まりに反する点, 最後の確かめの状態)。状態は {"open": bool, "start": 開始の行, "end": 終了の行か None, "findings": [行]}。"""
    problems: list[str] = []
    where = canon.rel()
    if header is not None and header != COLUMNS:
        problems.append(f"{where}: 見出しが {','.join(COLUMNS)} でない（{','.join(header)}）")
        return problems, None
    state = None
    opened = False
    for line, row in enumerate(rows, 1):
        at = f"{where} の {line} 行目"
        if row.get("__extra__"):
            problems.append(f"{at}: 列が見出しより多い")
        for column in COLUMNS:
            value = row.get(column, "")
            if "\n" in value or "\r" in value:
                problems.append(f"{at}: {column} に改行がある")
        kind = row.get("種類", "").strip()
        if kind not in KINDS:
            problems.append(f"{at}: 種類 {kind!r} は {'・'.join(KINDS)} のどれでもない")
            continue
        if not DATE.fullmatch(row.get("日付", "").strip()):
            problems.append(f"{at}: 日付は YYYY-MM-DD")
        if kind in (KIND_START, KIND_END):
            for column in ("対象", "指摘", "振り分け"):
                if row.get(column, "").strip():
                    problems.append(f"{at}: {kind} の行の {column} は空にする")
            sha = row.get("記録", "").strip()
            if not SHA.fullmatch(sha):
                problems.append(f"{at}: {kind} の行の記録は 40 桁のコミットの SHA")
            elif not commit_exists(canon, sha):
                problems.append(f"{at}: {kind} の行の記録 {sha} はこの正本の git に無いコミット")
            if kind == KIND_START:
                if opened:
                    problems.append(f"{at}: 確かめ中に {KIND_START} は置けない（前の確かめを {KIND_END} で終えていない）")
                opened = True
                state = {"open": True, "start": row, "end": None, "findings": []}
            else:
                if not opened:
                    problems.append(f"{at}: 確かめ中でないのに {KIND_END} がある")
                opened = False
                if state is not None:
                    state["open"], state["end"] = False, row
            continue
        # 指摘
        if not opened:
            problems.append(f"{at}: 確かめ中でないのに {KIND_FINDING} がある（{KIND_START} の後に置く）")
        if not row.get("指摘", "").strip():
            problems.append(f"{at}: 指摘が空")
        triage = row.get("振り分け", "").strip()
        record = row.get("記録", "").strip()
        if triage not in TRIAGES:
            problems.append(f"{at}: 振り分け {triage!r} は {'・'.join(TRIAGES)} のどれでもない")
        elif triage == TRIAGE_MOCK and not record:
            problems.append(f"{at}: {TRIAGE_MOCK} の記録（直した場所）が空")
        elif triage == TRIAGE_ASK:
            words = numbers_in(record)
            if not words:
                problems.append(f"{at}: {TRIAGE_ASK} の記録に Q&A の番号が無い")
            for word in words:
                if word not in canon.shared:
                    problems.append(f"{at}: {TRIAGE_ASK} の記録の {word!r} は重ね合わせた全体の共有の Q&A 表の番号でない"
                                    "（内部の層の番号・表に無い番号・番号でない語は書けない）")
        if state is not None and opened:
            state["findings"].append(row)
    return problems, state


def load(canon: Canon) -> tuple[bytes | None, list[dict[str, str]], dict | None]:
    """作業中の版の記録を読む。ただし前の版の記録に確かめ中のものがあれば、そちらを読む
    （確かめ中に次の版のディレクトリを作っても、開いた確かめを見失わない）。確かめ中の記録が 2 つ以上なら 1。"""
    opened = []
    for version in range(1, canon.version + 1):
        canon.use(version)
        if not canon.record.is_file():
            continue
        _, header, rows = read_record(canon)
        if version == canon.version:
            problems, state = validate(canon, header, rows)
            if problems:
                raise Violation(problems)
            is_open = state is not None and state["open"]
        else:
            # 前の版の記録は確かめ中か（最後の開始・終了の種類）だけを見る——終えた記録の番号やコミットを
            # いまの全体と git に照らし直すと、版が進んで消した Q&A の行・書き換えた履歴で、全部の口が止まる
            if header is not None and header != COLUMNS:
                raise Violation([f"{canon.rel()}: 見出しが {','.join(COLUMNS)} でない（{','.join(header)}）——確かめ中かを読めない"])
            kinds = [r.get("種類", "").strip() for r in rows if r.get("種類", "").strip() in (KIND_START, KIND_END)]
            is_open = bool(kinds) and kinds[-1] == KIND_START
        if is_open:
            opened.append(version)
    if len(opened) > 1:
        raise Violation([f"確かめ中の記録が 2 つ以上ある: " + "・".join(f"{canon.record_dir}/{RECORD_NAME.format(n=v)}" for v in opened)])
    canon.use(opened[0] if opened else canon.version)
    data, header, rows = read_record(canon)
    problems, state = validate(canon, header, rows)
    if problems:
        raise Violation(problems)
    return data, rows, state


class Violation(Exception):
    """記録が決まりに反する（終了コード 1）。"""

    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


def append(canon: Canon, data: bytes | None, rows: list[dict[str, str]], new: dict[str, str]) -> None:
    """`new` を足した記録全体を検査し、通れば書く。既にある記録の BOM と改行を保つ。"""
    header = COLUMNS
    problems, _ = validate(canon, COLUMNS, rows + [new])
    if problems:
        raise Violation(problems)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow([new.get(column, "") for column in COLUMNS])
    line = buffer.getvalue()
    if data is None or not data.decode("utf-8-sig").strip():
        head = io.StringIO()
        csv.writer(head, lineterminator="\n").writerow(header)
        bom = data is not None and data.startswith(b"\xef\xbb\xbf")
        out = (b"\xef\xbb\xbf" if bom else b"") + (head.getvalue() + line).encode("utf-8")
    else:
        text = data.decode("utf-8-sig")
        bom = data.startswith(b"\xef\xbb\xbf")
        newline = "\r\n" if "\r\n" in text.split("\n", 1)[0] + "\n" else "\n"
        if text and not text.endswith("\n"):
            text += newline
        text += line.replace("\n", newline)
        out = (b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8")
    try:
        canon.record.parent.mkdir(parents=True, exist_ok=True)
        canon.record.write_bytes(out)
    except OSError as e:
        raise Stop(f"{canon.record}: 書けない（{e.strerror}）") from None


def today(value: str | None) -> str:
    if value is None:
        return datetime.date.today().isoformat()
    if not DATE.fullmatch(value):
        raise Stop(f"--date {value!r} は YYYY-MM-DD でない")
    return value


def head_sha(canon: Canon) -> str:
    sha = git_text(canon.root, "rev-parse", "--verify", "HEAD^{commit}").strip()
    if not SHA.fullmatch(sha):
        raise Stop(f"HEAD のコミットを読めない（{sha!r}）")
    return sha


def summary(state: dict | None) -> list[str]:
    if state is None:
        return ["確かめの記録: なし"]
    findings = state["findings"]
    counts = "・".join(f"{t} {sum(1 for r in findings if r.get('振り分け', '').strip() == t)}" for t in TRIAGES)
    start = state["start"]
    head = (f"確かめ中（開始 {start['日付'].strip()}・{start['記録'].strip()[:8]}）" if state["open"]
            else f"確かめを終えた（開始 {start['日付'].strip()}・終了 {state['end']['日付'].strip()}）")
    return [head, f"指摘 {len(findings)} 件（{counts}）"]


# ---------------------------------------------------------------- 確かめの間の変更

def spec_cases(files: dict[str, str]) -> dict[str, tuple[str, str]]:
    """{テストケースの番号: (ファイル, 行の原文)}。同じ番号が 2 度出たら後ろを捨てない（最初のもの）——重複は抜ける条件 1 が言う。"""
    cases: dict[str, tuple[str, str]] = {}
    for rel in sorted(files):
        for _, number, row in se.case_rows(files[rel]):
            cases.setdefault(number, (rel, row))
    return cases


def merged_spec(canon: Canon, sha: str | None) -> dict[str, str]:
    """重ね合わせた全体の `spec/` の Markdown（{`spec/` からのパス: 本文}）。`sha` が None なら作業ツリーの全体（`canon.canon`）、
    あればそのコミットの正本のディレクトリを一時ディレクトリに取り出して `merge-versions.py` の `merge` で重ねる——
    後の版が同じパスのファイルで置き換えた・`removed.csv` で消したテストケースも、版の決まりのとおりに数える。"""
    if sha is None:
        whole = canon.canon
    else:
        # 正本の根が git のトップレベルでないときも同じ木を取る——archive は走らせた場所の下に絞るので、トップレベルで走らせる
        prefix = git_text(canon.root, "rev-parse", "--show-prefix").strip()
        top = Path(git_text(canon.root, "rev-parse", "--show-toplevel").strip())
        proc = git(top, "archive", "--format=tar", f"{sha}:{prefix}{canon.name}")
        if proc.returncode != 0:
            raise Stop(f"{sha[:8]} の {canon.name}/ を取り出せない: {proc.stderr.decode('utf-8', 'replace').strip()}")
        work = Path(tempfile.mkdtemp(prefix="mock-review-"))
        try:
            docs = work / "docs"
            docs.mkdir()
            with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as tar:
                try:
                    tar.extractall(docs, filter="data")
                except TypeError:  # filter を持たない古い Python（git archive の出力なので中身は信頼できる）
                    tar.extractall(docs)
            try:
                problems, _, _, whole = mv.merge(docs)
            except mv.Unreadable as e:
                raise Stop(f"{sha[:8]} の版を重ねられない: {e}") from None
            if problems:
                raise Stop(f"{sha[:8]} の版を重ねられない:\n" + "\n".join(f"  {p}" for p in problems))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    return {path: data.decode("utf-8-sig", "replace") for path, data in whole.items()
            if path.startswith(SPEC_PREFIX) and path.endswith(".md")}


def changes(canon: Canon, state: dict) -> list[str]:
    start = state["start"]["記録"].strip()
    end = None if state["open"] else state["end"]["記録"].strip()
    path = canon.pathspec()
    status = git_text(canon.root, "diff", "--relative", "--name-status", "--no-renames", start, *([end] if end else []), "--", *path)
    lines = [line for line in status.splitlines() if line.strip()]
    if end is None:
        others = git_text(canon.root, "ls-files", "--others", "--exclude-standard", "--", *path)
        lines += [f"A\t{p}（追跡していない）" for p in others.splitlines() if p.strip()]
    # 重ね合わせた全体どうしで比べる（確かめ中に作業中の版が進んでも、後の版が同じパスで置き換えても・消しても数える）
    before = spec_cases(merged_spec(canon, start))
    after = spec_cases(merged_spec(canon, end))
    added = [n for n in after if n not in before]
    changed = [n for n in after if n in before and after[n][1] != before[n][1]]
    removed = [n for n in before if n not in after]
    out = [f"仕様レビューの対象（確かめの間の変更。{start[:8]} から{'作業ツリー' if end is None else ' ' + end[:8] + ' '}まで）:"]
    if not lines:
        out.append("  変えたファイル: なし")
    else:
        out.append(f"  変えたファイル（{len(lines)} 件）:")
        out += [f"    {line}" for line in lines]
    for label, numbers, table in (("足したテストケース", added, after), ("変えたテストケース", changed, after),
                                  ("消したテストケース", removed, before)):
        if numbers:
            out.append(f"  {label}: " + "、".join(f"{n}（重ね合わせた全体の {table[n][0]}）" for n in numbers))
        else:
            out.append(f"  {label}: なし")
    return out


# ---------------------------------------------------------------- 口

def uncommitted(canon: Canon) -> list[str]:
    status = git_text(canon.root, "status", "--porcelain", "--untracked-files=all", "--", *canon.pathspec())
    return [f"  {line}" for line in status.splitlines() if line.strip()]


def cmd_start(canon: Canon, date: str | None) -> tuple[int, list[str]]:
    data, rows, state = load(canon)
    if state is not None and state["open"]:
        return EXIT_FAIL, [f"もう確かめ中である（{canon.rel()}）——続けるなら add、終えるなら finish"]
    dirty = uncommitted(canon)
    if dirty:
        return EXIT_FAIL, [f"{canon.name}/ に commit していない変更がある——始める前の変更を commit してから始める"
                           "（開始のコミットより前の変更を、確かめの間の変更に混ぜないため）:"] + dirty
    sha, date = head_sha(canon), today(date)
    append(canon, data, rows, {"種類": KIND_START, "日付": date, "記録": sha})
    return EXIT_OK, [f"書いた: {canon.rel()}（{KIND_START} {sha[:8]}。作業中の版 v{canon.version}）",
                     f"起票するときの起票元: {SOURCE_DETAIL.format(date=date)}"]


def cmd_add(canon: Canon, args) -> tuple[int, list[str]]:
    data, rows, state = load(canon)
    if state is None or not state["open"]:
        return EXIT_FAIL, [f"確かめ中でない（{canon.rel()}）——start で始めてから足す"]
    new = {"種類": KIND_FINDING, "日付": today(args.date), "対象": args.target or "", "指摘": args.finding,
           "振り分け": args.triage, "記録": args.record or ""}
    append(canon, data, rows, new)
    return EXIT_OK, [f"書いた: {canon.rel()}（{KIND_FINDING}: {args.triage}）"]


def cmd_status(canon: Canon) -> tuple[int, list[str]]:
    _, _, state = load(canon)
    lines = summary(state)
    if state is not None and state["open"]:
        lines.append("確かめを終えるまで、仕様レビュー（spec-review）と scaffold は勧めない——終えるときは finish")
        return EXIT_PENDING, lines
    return EXIT_OK, lines


def cmd_check(canon: Canon) -> tuple[int, list[str]]:
    _, _, state = load(canon)
    return EXIT_OK, [f"記録は決まりどおり（{canon.rel()}）"] + summary(state)


def cmd_changes(canon: Canon) -> tuple[int, list[str]]:
    _, _, state = load(canon)
    if state is None:
        return EXIT_OK, ["確かめの記録: なし"]
    return EXIT_OK, summary(state) + changes(canon, state)


def cmd_finish(canon: Canon, date: str | None) -> tuple[int, list[str]]:
    data, rows, state = load(canon)
    if state is None or not state["open"]:
        return EXIT_FAIL, [f"確かめ中でない（{canon.rel()}）"]
    dirty = uncommitted(canon)
    if dirty:
        return EXIT_FAIL, [f"{canon.name}/ に commit していない変更がある——確かめの間の変更を commit してから終える:"] + dirty
    sha = head_sha(canon)
    end = {"種類": KIND_END, "日付": today(date), "記録": sha}
    append(canon, data, rows, end)
    state = dict(state, open=False, end=end)
    return EXIT_OK, [f"書いた: {canon.rel()}（{KIND_END} {sha[:8]}）"] + summary(state) + changes(canon, state)


def cmd_mock(canon: Canon, named: str | None) -> tuple[int, list[str]]:
    _, _, state = load(canon)
    if not sg.placed(canon.docs, None):
        return EXIT_PENDING, ["画面の表が無い——手で書いたモック（作業中の版までの requirements/mocks/）を開く"]
    try:
        screen_spec = sg.find_screen_spec(named, canon.docs)
    except sg.NotFound as e:
        return EXIT_STOPPED, [str(e)]
    command = [sys.executable, str(screen_spec / "scripts" / "build-mock.py"), str(canon.docs), "--spec-loop", str(PLUGIN_ROOT)]
    if state is not None and state["open"]:
        command += ["--since", state["start"]["記録"].strip()]
    try:
        proc = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError as e:
        raise Stop(f"build-mock.py を起動できない（{e}）") from None
    return proc.returncode, (proc.stdout + proc.stderr).splitlines() + [f"build-mock.py の終了コード: {proc.returncode}"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="mock-review.py", description="モックレビューの記録と状態（#1808）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "status", "check", "changes", "finish", "mock"):
        p = sub.add_parser(name)
        p.add_argument("root")
        if name in ("start", "finish"):
            p.add_argument("--date")
        if name == "mock":
            p.add_argument("--screen-spec")
    p = sub.add_parser("add")
    p.add_argument("root")
    p.add_argument("--finding", required=True)
    p.add_argument("--triage", required=True)
    p.add_argument("--target")
    p.add_argument("--record")
    p.add_argument("--date")
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return EXIT_UNJUDGED if e.code else EXIT_OK
    try:
        canon = Canon(Path(args.root))
        if args.command == "start":
            code, lines = cmd_start(canon, args.date)
        elif args.command == "add":
            code, lines = cmd_add(canon, args)
        elif args.command == "status":
            code, lines = cmd_status(canon)
        elif args.command == "check":
            code, lines = cmd_check(canon)
        elif args.command == "changes":
            code, lines = cmd_changes(canon)
        elif args.command == "finish":
            code, lines = cmd_finish(canon, args.date)
        else:
            code, lines = cmd_mock(canon, args.screen_spec)
    except Violation as e:
        print(f"記録が決まりに反する（{len(e.problems)} 件）:")
        for problem in e.problems:
            print(f"  {problem}")
        return EXIT_FAIL
    except Stop as e:
        print(f"判定していない: {e}")
        return EXIT_UNJUDGED
    except Exception as e:  # noqa: BLE001
        print(f"判定していない: 想定外の例外 {type(e).__name__}: {e}")
        return EXIT_UNJUDGED
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
