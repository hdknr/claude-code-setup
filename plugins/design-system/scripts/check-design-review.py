#!/usr/bin/env python3
"""デザインシステムのレビューの記録（実行の記録と指摘の表）の形を検査し、レビューを抜ける条件を判定する（#1621）。

usage: python3 check-design-review.py {check|exit} <正本のディレクトリ> [--version <n>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/review.md` の「判定役」「レビューの記録」「レビューを抜ける条件」「スクリプト」である**（このプラグインの中にある）。
列・判定役の名前・振り分けの値・記録の置き場所は `check-design-system.py` の定数（`REVIEW_DIR`・`RUN_COLUMNS`・`FINDINGS_COLUMNS`・`JUDGES` ほか）を読み込む——写さない。
**写し（`check-design-system.py` の定数）が原本とずれていないかは、このプラグインを置いているリポジトリの `scripts/test-check-design-review.py` が突き合わせる。**

- 記録はガイドのリポジトリの根の `design-review/`（正本のディレクトリの隣）——作業中の版（`--version` で名指しもできる）の `v<n>.csv`（実行の記録）と `v<n>-findings.csv`（指摘の表）。
- `check`——2 つの表の形を見る。`exit`——形に加えて、`check-design-system.py` を読み込んでいまの表に当て直し、抜ける条件を全部見る。
- 作業中の版は、正本のディレクトリの版のうち番号が最大のもの。版の名前は git の index の綴りで読む（`check-design-system.py` の `Checker.placed()`・spec-loop の `merge-versions.py` と同じ）。
- spec-loop は `check-design-system.py` と同じ順で見つけ、版の範囲を確かめる（Q&A の番号の形・反映した状態・版の見つけ方を spec-loop から読む）。
- **ファイルを 1 つも書かない。Q&A の番号を振らない**（spec-loop を読み込むときの `__pycache__` も書かない）。標準ライブラリだけを使う。

終了コード:

- `check`: 0 違反なし（指摘の表が無いのも 0——指摘の無い回だけのとき）・1 違反がある（全部を出す）・2 判定していない（実行の記録が無い・読めない・版が無い・引数の誤り・想定外の例外）・
  4 検査の前に止めた（spec-loop が見つからない・版が範囲の外）
- `exit`: 0 抜けた・3 抜けていない（満たさない条件を全部出す。実行の記録が無い——まだ回していない——とき、機械の検査が 1・3 のときも）・1 記録の形の違反・
  2 判定していない（記録が読めない・版が無い・機械の検査が判定していない・引数の誤り・想定外の例外）・4 検査の前に止めた

**守ること**:

- 行番号は、レコードが始まる物理的な行（セルの中の改行で数えずれない）。どのセルも空白だけの行（空行）は飛ばす（spec-loop の `merge-versions.py` と同じ。読み方は `check-design-system.py` の `csv_records`）
- 実行の記録: 見出し行が決まり（`RUN_COLUMNS`）と同じ・行の列の数が見出しと同じ・`回` が 1 から 1 ずつ上がる整数（先頭に 0 を付けない）・`日付` が在る日の `YYYY-MM-DD`・
  `機械の検査` が `0`〜`4` のどれか・`判定役` が `、` で区切った判定役の名前（`JUDGES`）で、空でなく同じ名前を 2 度書かない。外れれば違反
- 指摘の表（無ければ見ない）: 見出し行・列の数・`回` が実行の記録に在る・`判定役` が判定役の名前で、その回の実行の記録の `判定役` に並ぶ・`確かめたか` が `確かめた`／`確かめられない`・
  `振り分け` が決まった値（`TRIAGES`）で、`-` は `確かめられない` の行だけ・`確かめられない` の行は `-`・`指摘`・`根拠` が空でない・`案` が空でなく、`-` の行は `-`、ほかの行は `-` でない・
  `Q&A` は候補の行にだけ書き、共有の候補は spec-loop の `NUMBER`（`Q-`）、内部の候補は `INTERNAL_NUMBER`（`D-`）の形。外れれば違反
- `exit` の抜ける条件（`references/review.md` の「レビューを抜ける条件」）: いまの表に当てた機械の検査が 0・記録の形の違反が無い・実行の記録に行があり、最後の回の `判定役` に 3 つが全部並び、
  最後の回の指摘に `確かめられない` が無い・候補の行（どの回でも）の `Q&A` に番号があり、重ねた Q&A 表（共有と内部）に在って、`状態` が反映した状態（spec-loop の `REFLECTED`）。
  満たさない条件は全部出す（1 つで止めない）。機械の検査の出力は `機械の検査| ` を前に付けて写す
- デザインの表が無い（機械の検査が何も検査しない）なら、`exit` は抜けていない（3）——レビューするものが無い
- 機械の検査が表を読めずに止まった（表の形の違反・重ね合わせの違反）なら、候補の Q&A を Q&A 表に照らさず、照らしていないことを抜けていない理由に出す

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **最後の回の後に表を変えたか**（回答を反映した後にレビューを回し直したか） | 記録は回ごとの行で、表の版の中のどの時点に当てたかを持たない。機械の検査は判定のたびに当て直すので、形と未決定は見える。回し直すかは人が決める |
| **指摘の中身・振り分けが正しいか**（退けるべきでない指摘を退けた、など） | 判断であって一意に決まらない |
| **判定役の報告の全行を指摘の表に足したか**（行の落とし） | 報告は会話にしか無く、比べる相手が無い。指摘の無い回もあるので、行の無い回を落としとは決められない |
| **判定役が本当に別のティアで動いたか・本当にその判定役が報告したか** | 記録は名前を持つだけで、呼び出しの記録を持たない |
| **`Q&A` の番号の Q&A 表の行が、その指摘から起票されたものか** | Q&A 表の行は指摘の表を指さない。番号が在って反映した状態かだけを見る |
| **作業中でない版の記録**（`--version` で名指さない古い版） | 抜ける条件は作業中の版の記録だけで決まる |
"""

from __future__ import annotations

import contextlib
import csv
import importlib.util
import io
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
# spec-loop と検査を読み込むときに `__pycache__` を書かない（このスクリプトはファイルを 1 つも書かない。`-I` では環境変数が効かない）
sys.dont_write_bytecode = True

USAGE = "usage: python3 check-design-review.py {check|exit} <正本のディレクトリ> [--version <n>] [--spec-loop <spec-loop のプラグインの根>]"
COMMANDS = ("check", "exit")
NUMBER = re.compile(r"[1-9][0-9]*")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ECHO = "機械の検査| "


class Unreadable(Exception):
    """判定していない（2）。"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_table(path: Path, shown: str, records) -> list[tuple[int, list[str]]]:
    try:
        data = path.read_bytes()
    except OSError as e:
        raise Unreadable(f"{shown}: 読めない（{e}）") from None
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Unreadable(f"{shown}: UTF-8 で読めない") from None
    try:
        rows = records(text)
    except csv.Error as e:
        raise Unreadable(f"{shown}: CSV として読めない（{e}）") from None
    if not rows:
        raise Unreadable(f"{shown}: 空のファイル（見出し行も無い。空行だけのときも）")
    return rows


def real_date(value: str) -> bool:
    if not DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


class Review:
    def __init__(self, chk, qa, docs: Path, version: int) -> None:
        self.chk = chk
        self.qa = qa
        self.version = version
        self.runs_path, self.findings_path = chk.review_paths(docs, version)
        self.runs_shown = f"{chk.REVIEW_DIR}/{self.runs_path.name}"
        self.findings_shown = f"{chk.REVIEW_DIR}/{self.findings_path.name}"
        self.violations: list[str] = []
        self.runs: list[tuple[str, list[str]]] = []  # (回, 判定役)
        self.findings: list[tuple[int, dict[str, str]]] = []  # (行, セル)

    def table(self, path: Path, shown: str, columns: list[str]) -> list[tuple[int, dict[str, str]]] | None:
        rows = read_table(path, shown, self.chk.csv_records)
        head_line, head = rows[0]
        if head != columns:
            self.violations.append(f"{shown}:{head_line}: 見出し行が決まり（{','.join(columns)}）と違う: {','.join(head)}")
            return None
        out = []
        for line, row in rows[1:]:
            if len(row) != len(columns):
                self.violations.append(f"{shown}:{line}: 列の数（{len(row)}）が見出し（{len(columns)}）と違う")
                continue
            out.append((line, {name: value.strip() for name, value in zip(columns, row)}))
        return out

    def check_runs(self) -> None:
        chk = self.chk
        rows = self.table(self.runs_path, self.runs_shown, chk.RUN_COLUMNS)
        if rows is None:
            return
        for expected, (line, cell) in enumerate(rows, start=1):
            where = f"{self.runs_shown}:{line}"
            if not NUMBER.fullmatch(cell["回"]) or int(cell["回"]) != expected:
                self.violations.append(f"{where}: 回 {cell['回']!r} は 1 から 1 ずつ上げる（ここは {expected}）")
            if not real_date(cell["日付"]):
                self.violations.append(f"{where}: 日付 {cell['日付']!r} は在る日の YYYY-MM-DD")
            if cell["機械の検査"] not in chk.CHECK_CODES:
                self.violations.append(f"{where}: 機械の検査 {cell['機械の検査']!r} は check-design-system.py の終了コード（{'・'.join(chk.CHECK_CODES)}）")
            judges = [name.strip() for name in cell["判定役"].split(chk.SEPARATOR)] if cell["判定役"] else []
            if not judges:
                self.violations.append(f"{where}: 判定役が空（報告を返した判定役の名前を {chk.SEPARATOR} で区切る）")
            for name in judges:
                if name not in chk.JUDGES:
                    self.violations.append(f"{where}: 判定役 {name!r} は判定役の名前（{'・'.join(chk.JUDGES)}）でない")
            if len(set(judges)) != len(judges):
                self.violations.append(f"{where}: 判定役に同じ名前を 2 度書いている")
            self.runs.append((cell["回"], judges))

    def check_findings(self) -> None:
        chk = self.chk
        if not self.findings_path.exists():
            return
        rows = self.table(self.findings_path, self.findings_shown, chk.FINDINGS_COLUMNS)
        if rows is None:
            return
        runs = dict(self.runs)
        for line, cell in rows:
            where = f"{self.findings_shown}:{line}"
            self.findings.append((line, cell))
            if cell["回"] not in runs:
                self.violations.append(f"{where}: 回 {cell['回']!r} が実行の記録（{self.runs_shown}）に無い")
            if cell["判定役"] not in chk.JUDGES:
                self.violations.append(f"{where}: 判定役 {cell['判定役']!r} は判定役の名前（{'・'.join(chk.JUDGES)}）でない")
            elif cell["回"] in runs and cell["判定役"] not in runs[cell["回"]]:
                self.violations.append(f"{where}: 判定役 {cell['判定役']} がその回の実行の記録の判定役に並んでいない")
            confirmed = cell["確かめたか"]
            if confirmed not in (chk.CONFIRMED, chk.UNCONFIRMED):
                self.violations.append(f"{where}: 確かめたか {confirmed!r} は {chk.CONFIRMED}・{chk.UNCONFIRMED} のどちらか")
            triage = cell["振り分け"]
            if triage not in chk.TRIAGES:
                self.violations.append(f"{where}: 振り分け {triage!r} は決まった値（{'・'.join(chk.TRIAGES)}）でない")
            elif (triage == chk.NO_TRIAGE) != (confirmed == chk.UNCONFIRMED) and confirmed in (chk.CONFIRMED, chk.UNCONFIRMED):
                self.violations.append(f"{where}: 振り分けの {chk.NO_TRIAGE} は確かめたかが {chk.UNCONFIRMED} の行だけで、その行は必ず {chk.NO_TRIAGE}")
            for name in ("指摘", "根拠"):
                if not cell[name]:
                    self.violations.append(f"{where}: {name}が空")
            plan = cell["案"]
            if not plan:
                self.violations.append(f"{where}: 案が空（候補は質問の案・退けるは理由・- の行は -）")
            elif triage == chk.NO_TRIAGE and plan != chk.NO_TRIAGE:
                self.violations.append(f"{where}: 振り分けが {chk.NO_TRIAGE} の行の案は {chk.NO_TRIAGE}")
            elif triage in chk.TRIAGES and triage != chk.NO_TRIAGE and plan == chk.NO_TRIAGE:
                self.violations.append(f"{where}: 振り分けが {triage} の行の案に {chk.NO_TRIAGE} と書いている（候補は質問の案・退けるは理由）")
            number = cell["Q&A"]
            if number and triage not in chk.CANDIDATES:
                self.violations.append(f"{where}: Q&A の列は候補の行にだけ書く（振り分け {triage!r}）")
            elif number and triage == chk.SHARED_CANDIDATE and not self.qa.NUMBER.fullmatch(number):
                self.violations.append(f"{where}: Q&A {number!r} は共有の Q&A 表の番号の形（Q-001 など）でない")
            elif number and triage == chk.INTERNAL_CANDIDATE and not self.qa.INTERNAL_NUMBER.fullmatch(number):
                self.violations.append(f"{where}: Q&A {number!r} は内部の Q&A 表の番号の形（D-001 など）でない")

    def check(self) -> None:
        if not self.runs_path.exists():
            raise Unreadable(f"{self.runs_shown}: 実行の記録が無い")
        self.check_runs()
        self.check_findings()


def machine_check(checker) -> tuple[int, list[str]]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = checker.check()
    return code, out.getvalue().splitlines()


def exit_reasons(review: Review, checker, code: int) -> list[str]:
    chk = review.chk
    reasons = []
    if checker.whole is None and code == 0:
        reasons.append("デザインの表が無い——レビューするものが無い")
    elif code != 0:
        reasons.append(f"機械の検査が {code}（0 でない——違反・未決定・必須の欄の空を直す）")
    if not review.runs:
        reasons.append(f"{review.runs_shown}: 実行の記録に行が無い——判定役のレビューをまだ回していない")
    else:
        last, judges = review.runs[-1]
        missing = [name for name in chk.JUDGES if name not in judges]
        if missing:
            reasons.append(f"最後の回（{last}）で報告を返していない判定役がいる: {'・'.join(missing)}")
        for line, cell in review.findings:
            if cell["回"] == last and cell["確かめたか"] == chk.UNCONFIRMED:
                reasons.append(f"{review.findings_shown}:{line}: 最後の回（{last}）の指摘を {cell['判定役']} が確かめられていない")
    reflected = review.qa.REFLECTED
    for line, cell in review.findings:
        if cell["振り分け"] not in chk.CANDIDATES:
            continue
        where = f"{review.findings_shown}:{line}"
        number = cell["Q&A"]
        if not number:
            reasons.append(f"{where}: 候補をまだ起票していない（Q&A の列が空——req-loop が起票して番号を書く）")
        elif checker.whole is None:
            reasons.append(f"{where}: 機械の検査が表を読めなかったので、Q&A {number} を Q&A 表に照らしていない")
        elif number not in checker.all_qa:
            reasons.append(f"{where}: Q&A {number} が重ねた Q&A 表に無い")
        elif checker.all_qa[number].get("状態") not in reflected:
            reasons.append(f"{where}: Q&A {number} はまだ反映していない（状態 {checker.all_qa[number].get('状態')}。{'・'.join(reflected)} で抜ける）")
    return reasons


def parse(argv: list[str]) -> tuple[str, Path, int | None, str | None]:
    args = list(argv)
    named = None
    version = None
    while "--spec-loop" in args:
        at = args.index("--spec-loop")
        if at + 1 >= len(args) or named is not None:
            raise ValueError("--spec-loop には spec-loop のプラグインの根を 1 つ渡す")
        named = args[at + 1]
        del args[at:at + 2]
    while "--version" in args:
        at = args.index("--version")
        if at + 1 >= len(args) or version is not None or not NUMBER.fullmatch(args[at + 1]):
            raise ValueError("--version には 1 以上の整数を 1 つ渡す")
        version = int(args[at + 1])
        del args[at:at + 2]
    if len(args) != 2 or args[0] not in COMMANDS or args[1].startswith("-"):
        raise ValueError(USAGE)
    return args[0], Path(args[1]), version, named


def main(argv: list[str]) -> int:
    try:
        command, docs, version, named = parse(argv)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if not docs.is_dir():
        print(f"{docs}: ディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    chk = _load("check_design_system", HERE / "check-design-system.py")
    try:
        spec_loop = chk.find_spec_loop(named, docs)
        shown = chk.check_version(spec_loop)
        checker = chk.Checker(spec_loop, docs, None)
    except chk.Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    problems: list[str] = []
    try:
        # 版の名前は git の index の綴りで読む（`Checker.placed()`・spec-loop の `merge-versions.py` と同じ。#276）——
        # 大文字小文字を区別しない FS でディスクの上だけ `V2/` になった版を数え落とさない
        found = checker.versions.tracked(docs)
        index = None if found is None else found[0].get((), set())
        versions = checker.versions.find_versions(docs, problems, index)
    except checker.versions.Unreadable as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2
    if problems or not versions:
        for problem in problems or [f"{docs}: 版（v1 など）が 1 つも無い"]:
            print(problem, file=sys.stderr)
        print("版を決められない——判定していない", file=sys.stderr)
        return 2
    numbers = [number for number, _ in versions]
    if version is None:
        version = numbers[-1]
    elif version not in numbers:
        print(f"--version {version}: 版 v{version} が無い（在るのは {'・'.join(f'v{n}' for n in numbers)}）——判定していない", file=sys.stderr)
        return 2
    print(f"spec-loop {shown}（{spec_loop}）の決まりで、v{version} のレビューの記録を見る")
    review = Review(chk, checker.qa, docs, version)
    if command == "exit" and not review.runs_path.exists():
        code, lines = run_machine(checker, version)
        if code is None:
            return 2
        for line in lines:
            print(ECHO + line)
        reasons = exit_reasons(review, checker, code)
        return report_exit(reasons)
    try:
        review.check()
    except Unreadable as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2
    for violation in review.violations:
        print(f"違反: {violation}")
    print(f"記録の形の違反 {len(review.violations)} 件（実行の記録 {len(review.runs)} 回・指摘 {len(review.findings)} 件）")
    if review.violations:
        return 1
    if command == "check":
        return 0
    code, lines = run_machine(checker, version)
    if code is None:
        return 2
    for line in lines:
        print(ECHO + line)
    return report_exit(exit_reasons(review, checker, code))


def run_machine(checker, version: int) -> tuple[int | None, list[str]]:
    checker.upto = version
    try:
        return machine_check(checker)
    except Exception as e:  # noqa: BLE001 — 検査の Unreadable（2）も想定外の例外も、判定していないにする
        print(f"機械の検査が判定していない（{type(e).__name__}: {e}）", file=sys.stderr)
        return None, []


def report_exit(reasons: list[str]) -> int:
    for reason in reasons:
        print(f"抜けていない: {reason}")
    if reasons:
        print(f"レビューを抜けていない（満たさない条件 {len(reasons)} 件）")
        return 3
    print("レビューを抜けた（references/review.md の「レビューを抜ける条件」を全部満たす）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
