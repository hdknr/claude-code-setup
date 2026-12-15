#!/usr/bin/env python3
"""`mock-review.py`（spec-loop の、モックレビューの記録と状態の口。#1808）の回帰テスト。

    python3 scripts/test-mock-review.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-review-meeting.py` と同じ形。

**このテストは実環境を触らない。** 正本は試料ごとに一時ディレクトリに本物の git リポジトリで作り（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）、
**プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる**（正本リポジトリで単体で動くこと）。
`mock` の口は、受けた引数を書いて決めた終了コードで終わる偽の screen-spec を `--screen-spec` で名指して当てる（本物の screen-spec は走らせない）。

**守ること**（各行に変異が 1 つ以上ある——下の `MUTATIONS`）:

- 記録の見出し・種類・日付・改行の決まりに反する記録は 1（`check`）
- 空の指摘・振り分けの外・`モックだけ直す` の空の記録は 1。書く口（`add`）は 1 で記録のバイトを変えない
- `起票` の記録は重ね合わせた全体（前の版を含む）の共有の Q&A の番号だけを通し、番号の無い・表に無い・内部の層・番号でない語は 1
- `開始`・`終了` の行の空でない列・40 桁でない SHA（在るコミットの短い SHA も）・この正本に無いコミットは 1
- 順の決まり（確かめ中の `開始`・確かめ中でない `指摘`・`終了`）に反する記録は 1。確かめ中の `start`・確かめ中でない `add`・`finish` は 1 で書かない
- `finish` は正本のディレクトリに commit していない変更があれば 1 で書かない
- `status` は確かめ中なら 3 で、仕様レビューと scaffold を勧めない行を出す。そうでなければ 0（記録が無いときも）
- `changes`・`finish` は開始のコミットからの正本のディレクトリの下の変更だけを出し（開始より前・外は出さない）、確かめ中は追跡していないファイルも出し、テストケースの足した・変えた・消したを出す。名前を変えた正本のディレクトリでも同じ
- `mock` は画面の表が無ければ screen-spec を探さずに 3、名指したものが screen-spec でなければ 4、在れば `build-mock.py` を確かめ中なら `--since <開始のコミット>` つきで呼んで終了コードを返す
- 書くのは記録だけで、`status`・`check`・`changes`・`mock` は正本を書かない（`__pycache__` も）。既にある記録の BOM と CRLF を保つ
- 本体の定数が `references/tree.md` の「モックレビューの記録」の表と一致する（崩した表で食い違いを出す陽性対照つき）

**変異テストを含む。** 写した本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
TREE = PLUGIN / "references" / "tree.md"
TARGET = "mock-review.py"
HEADER = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響"
SPEC_V2 = "# 仕様\n\n| テストケース | 内容 |\n| --- | --- |\n| TC-001 | 一つ目 |\n| TC-003 | 三つ目 |\n"


def qa_row(no: str, question: str) -> str:
    return f"{no},要求確定,{question},A: はい / B: いいえ,A,理由,未回答,—,確認中,"


failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def write(path: Path, text: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))


class Env:
    def __init__(self, work: Path, scripts: Path):
        self.work, self.scripts, self.n, self.canons = work, scripts, 0, {}
        home = work / "home"
        home.mkdir(exist_ok=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in ("SPEC_LOOP_SCREEN_SPEC", "CLAUDE_CONFIG_DIR")}
        self.env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": str(home / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
                         "CLAUDE_CONFIG_DIR": str(work / "no-config")})
        write(home / "gitconfig", "[user]\n\tname = t\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n")

    def run(self, *args: str) -> tuple[int, str]:
        proc = subprocess.run([sys.executable, "-I", str(self.scripts / TARGET), *args], capture_output=True, text=True,
                              env=self.env, cwd=self.work)
        return proc.returncode, proc.stdout + proc.stderr

    def git(self, root: Path, *args: str) -> str:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=self.env, check=True)
        return proc.stdout.strip()

    def repo(self, canon: str = "docs", screens: bool = False) -> Path:
        self.n += 1
        root = self.work / f"canon-{self.n}"
        self.canons[root] = canon
        write(root / f"{canon}/v1/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-001", "一覧の列は？")]) + "\n")
        write(root / f"{canon}/v2/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-002", "失敗の出し方は？")]) + "\n")
        write(root / f"{canon}/v2/spec/a.md", SPEC_V2)
        if canon != "docs":
            write(root / "CLAUDE.md", f"正本のディレクトリ: {canon}\n")
        if screens:
            write(root / f"{canon}/v1/requirements/screens/data/screens.csv", "画面ID,画面名,種別\nS-001,一覧,top\n")
        self.git(root, "init", "-q")
        self.git(root, "add", "-A")
        self.git(root, "commit", "-qm", "init")
        return root

    def record(self, root: Path, version: int = 2) -> Path:
        # 試料の正本は直下に旧の置き場所のフォルダを持たないので、記録は spec-loop の置き場所の既定（<正本のディレクトリ>/_spec-loop）の下（#1945）
        return root / self.canons.get(root, "docs") / "_spec-loop" / "mock-review" / f"v{version}.csv"


def tree_files(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.relative_to(root).parts}


def head(e: Env, root: Path) -> str:
    return e.git(root, "rev-parse", "HEAD")


def started(e: Env) -> tuple[Path, str]:
    root = e.repo()
    code, out = e.run("start", str(root), "--date", "2026-12-03")
    assert code == 0, out
    return root, head(e, root)


REC_HEAD = "種類,日付,対象,指摘,振り分け,記録\n"


# ---------------------------------------------------------------- 試料

def case_empty(e: Env) -> str | None:
    root = e.repo()
    before = tree_files(root)
    for command in ("status", "check", "changes"):
        code, out = e.run(command, str(root))
        if code != 0 or "確かめの記録: なし" not in out:
            return f"{command}: 終了 {code}: {out}"
    if tree_files(root) != before:
        return "記録が無いときの口が何かを書いた"
    return None


def case_flow(e: Env) -> str | None:
    root = e.repo()
    start_sha = head(e, root)
    code, out = e.run("start", str(root), "--date", "2026-12-03")
    if code != 0 or "起票するときの起票元: 要求確定（モックレビュー 2026-12-03）" not in out:
        return f"start: 終了 {code}: {out}"
    code, out = e.run("status", str(root))
    if code != 3 or "確かめ中（開始 2026-12-03" not in out or "仕様レビュー（spec-review）と scaffold は勧めない" not in out:
        return f"確かめ中の status: 終了 {code}: {out}"
    code, out = e.run("start", str(root))
    if code != 1 or "もう確かめ中" not in out:
        return f"確かめ中の start が 1 でない: {code}: {out}"
    for args in (["--finding", "一覧に列が無い", "--triage", "起票", "--record", "Q-R-001、Q-R-002", "--target", "S-001", "--date", "2026-12-03"],
                 ["--finding", "見本の行が無い", "--triage", "モックだけ直す", "--record", "screen-spec/samples/S-001.csv", "--date", "2026-12-03"],
                 ["--finding", "色が薄い", "--triage", "見た目", "--date", "2026-12-03"]):
        code, out = e.run("add", str(root), *args)
        if code != 0:
            return f"add {args}: 終了 {code}: {out}"
    code, out = e.run("status", str(root))
    if code != 3 or "指摘 3 件（モックだけ直す 1・起票 1・見た目 1）" not in out:
        return f"件数: {code}: {out}"
    code, out = e.run("finish", str(root), "--date", "2026-12-04")
    if code != 0:
        return f"finish: 終了 {code}: {out}"
    want = (REC_HEAD + f"開始,2026-12-03,,,,{start_sha}\n"
            "指摘,2026-12-03,S-001,一覧に列が無い,起票,Q-R-001、Q-R-002\n"
            "指摘,2026-12-03,,見本の行が無い,モックだけ直す,screen-spec/samples/S-001.csv\n"
            "指摘,2026-12-03,,色が薄い,見た目,\n"
            f"終了,2026-12-04,,,,{head(e, root)}\n")
    got = e.record(root).read_text(encoding="utf-8")
    if got != want:
        return f"記録が違う:\n{got}"
    code, out = e.run("status", str(root))
    if code != 0 or "確かめを終えた" not in out:
        return f"終えた status: {code}: {out}"
    for command, args in (("add", ["--finding", "x", "--triage", "見た目"]), ("finish", [])):
        code, out = e.run(command, str(root), *args)
        if code != 1 or "確かめ中でない（" not in out:
            return f"終えた後の {command} が 1 でない: {code}: {out}"
    if e.record(root).read_text(encoding="utf-8") != want:
        return "終えた後の add・finish が書いた"
    return None


BAD_ADDS = {
    "振り分けの外": ["--finding", "x", "--triage", "好み"],
    "空の指摘": ["--finding", " ", "--triage", "見た目"],
    "直した場所が空": ["--finding", "x", "--triage", "モックだけ直す"],
    "番号が無い": ["--finding", "x", "--triage", "起票", "--record", " "],
    "表に無い番号": ["--finding", "x", "--triage", "起票", "--record", "Q-R-099"],
    "内部の層": ["--finding", "x", "--triage", "起票", "--record", "D-R-001"],
    "番号でない語": ["--finding", "x", "--triage", "起票", "--record", "Q-R-001 あと"],
    "改行": ["--finding", "x", "--triage", "見た目", "--target", "S-001\nS-002"],
}


def case_bad_add(e: Env) -> str | None:
    root, _ = started(e)
    before = e.record(root).read_bytes()
    for name, args in BAD_ADDS.items():
        code, out = e.run("add", str(root), *args)
        if code != 1:
            return f"{name}: 終了 {code}: {out}"
        if e.record(root).read_bytes() != before:
            return f"{name}: 記録を書いた"
    return None


def case_not_open(e: Env) -> str | None:
    root = e.repo()
    for command, args in (("add", ["--finding", "x", "--triage", "見た目"]), ("finish", [])):
        code, out = e.run(command, str(root), *args)
        if code != 1 or "確かめ中でない（" not in out:
            return f"{command}: 終了 {code}: {out}"
    if e.record(root).exists():
        return "確かめ中でないのに記録を作った"
    return None


def bad_records(sha: str) -> dict[str, str]:
    s = f"開始,2026-12-03,,,,{sha}\n"
    return {
        "見出し": "種類,日付,指摘,対象,振り分け,記録\n" + s,
        "種類": REC_HEAD + s + "謎,2026-12-03,,指摘の文,見た目,\n",
        "日付": REC_HEAD + f"開始,2026/12/03,,,,{sha}\n",
        "開始の行の列": REC_HEAD + f"開始,2026-12-03,,指摘の文,,{sha}\n",
        "短い SHA": REC_HEAD + f"開始,2026-12-03,,,,{sha[:12]}\n",
        "無いコミット": REC_HEAD + f"開始,2026-12-03,,,,{'0' * 40}\n",
        "確かめ中の開始": REC_HEAD + s + s,
        "確かめ中でない終了": REC_HEAD + f"終了,2026-12-03,,,,{sha}\n",
        "確かめ中でない指摘": REC_HEAD + "指摘,2026-12-03,,指摘の文,見た目,\n" + s,
        "列が多い": REC_HEAD + s + "指摘,2026-12-03,,指摘の文,見た目,,余り\n",
        "改行": REC_HEAD + s + '指摘,2026-12-03,"S-001\nS-002",指摘の文,見た目,\n',
    }


def case_bad_record(e: Env) -> str | None:
    root = e.repo()
    sha = head(e, root)
    for name, text in bad_records(sha).items():
        write(e.record(root), text)
        code, out = e.run("check", str(root))
        if code != 1:
            return f"{name}: 終了 {code}: {out}"
    write(e.record(root), REC_HEAD + f"開始,2026-12-03,,,,{sha}\n")
    code, out = e.run("check", str(root))
    if code != 0:
        return f"正しい記録で {code}: {out}"
    return None


def case_changes(e: Env, canon: str = "docs") -> str | None:
    root = e.repo(canon)
    write(root / f"{canon}/v2/requirements/pre.md", "開始より前\n")
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "pre")
    code, out = e.run("start", str(root))
    if code != 0:
        return f"start: {code}: {out}"
    start_sha = head(e, root)
    write(root / f"{canon}/v2/spec/a.md", "# 仕様\n\n| テストケース | 内容 |\n| --- | --- |\n| TC-001 | 一つ目（直した） |\n| TC-002 | 二つ目 |\n")
    write(root / "other/outside.md", "正本のディレクトリの外\n")
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "during")
    write(root / f"{canon}/v2/requirements/new.md", "追跡していない\n")
    before = tree_files(root)
    code, out = e.run("changes", str(root))
    if code != 0:
        return f"changes: {code}: {out}"
    if tree_files(root) != before:
        return "changes が書いた"
    for want in (f"M\t{canon}/v2/spec/a.md", f"A\t{canon}/v2/requirements/new.md（追跡していない）",
                 f"足したテストケース: TC-002（重ね合わせた全体の spec/a.md）", f"変えたテストケース: TC-001（重ね合わせた全体の spec/a.md）",
                 f"消したテストケース: TC-003（重ね合わせた全体の spec/a.md）", f"{start_sha[:8]} から作業ツリーまで"):
        if want not in out:
            return f"changes に {want!r} が無い: {out}"
    for unwanted in ("pre.md", "outside.md"):
        if unwanted in out:
            return f"changes に {unwanted} が出た（開始より前・正本のディレクトリの外）: {out}"
    record_before = e.record(root).read_bytes()
    code, out = e.run("finish", str(root))
    if code != 1 or "commit していない変更" not in out or e.record(root).read_bytes() != record_before:
        return f"commit していない変更があるのに finish: {code}: {out}"
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "untracked")
    code, out = e.run("finish", str(root))
    end_sha = head(e, root)
    if code != 0 or f"{start_sha[:8]} から {end_sha[:8]} まで" not in out or f"A\t{canon}/v2/requirements/new.md" not in out \
            or "（追跡していない）" in out or "TC-002" not in out:
        return f"finish: {code}: {out}"
    return None


def case_canon_dir(e: Env) -> str | None:
    return case_changes(e, "design-docs")


def case_start_dirty(e: Env) -> str | None:
    root = e.repo()
    write(root / "docs/v2/requirements/pre.md", "開始より前の commit していない変更\n")
    code, out = e.run("start", str(root))
    if code != 1 or "commit していない変更" not in out or e.record(root).exists():
        return f"commit していない変更があるのに start: {code}: {out}"
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "pre")
    code, out = e.run("start", str(root))
    if code != 0:
        return f"commit した後の start: {code}: {out}"
    code, out = e.run("changes", str(root))
    if code != 0 or "pre.md" in out:
        return f"開始より前の変更が出た: {code}: {out}"
    return None


def case_empty_record(e: Env) -> str | None:
    for original, bom in ((b"", b""), (b"\n", b""), (b"  \r\n\r\n", b""), (b"\xef\xbb\xbf", b"\xef\xbb\xbf")):
        root = e.repo()
        write(e.record(root), original)
        code, out = e.run("status", str(root))
        if code != 0:
            return f"空の記録 {original!r} の status: {code}: {out}"
        code, out = e.run("start", str(root), "--date", "2026-12-03")
        if code != 0:
            return f"空の記録 {original!r} に start: {code}: {out}"
        want = bom + (REC_HEAD + f"開始,2026-12-03,,,,{head(e, root)}\n").encode("utf-8")
        if e.record(root).read_bytes() != want:
            return f"空の記録 {original!r} に見出しを書いていない: {e.record(root).read_bytes()!r}"
        code, out = e.run("status", str(root))
        if code != 3:
            return f"書いた後の status: {code}: {out}"
    return None


def case_next_version(e: Env) -> str | None:
    root, _ = started(e)
    write(root / "docs/v3/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-003", "次の版の質問")]) + "\n")
    write(root / "docs/v2/spec/a.md", SPEC_V2.replace("一つ目", "一つ目（直した）"))
    code, out = e.run("changes", str(root))
    if code != 0 or "変えたテストケース: TC-001（重ね合わせた全体の spec/a.md）" not in out:
        return f"始めた版の spec/ の変更を落とした: {code}: {out}"
    code, out = e.run("status", str(root))
    if code != 3 or "確かめ中" not in out:
        return f"次の版のディレクトリを作った後に確かめ中を見失った: {code}: {out}"
    code, out = e.run("add", str(root), "--finding", "x", "--triage", "起票", "--record", "Q-R-003")
    if code != 0 or "mock-review/v2.csv" not in out or e.record(root, 3).exists():
        return f"次の版の後の add が始めた版の記録に書かない: {code}: {out}"
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "v3")
    code, out = e.run("finish", str(root))
    if code != 0 or "mock-review/v2.csv" not in out or e.record(root, 3).exists():
        return f"次の版の後の finish: {code}: {out}"
    code, out = e.run("status", str(root))
    if code != 0:
        return f"終えた後の status: {code}: {out}"
    # 確かめ中の記録が 2 つ
    sha = head(e, root)
    write(e.record(root, 3), REC_HEAD + f"開始,2026-12-03,,,,{sha}\n")
    write(e.record(root, 2), e.record(root, 2).read_text(encoding="utf-8") + f"開始,2026-12-03,,,,{sha}\n")
    code, out = e.run("status", str(root))
    if code != 1 or "確かめ中の記録が 2 つ以上" not in out:
        return f"確かめ中の記録が 2 つで {code}: {out}"
    return None


def case_replaced(e: Env) -> str | None:
    """確かめ中に後の版が同じパスで spec/ のファイルを置き換えた・removed.csv で消したテストケースも数える（版の決まりのとおり）。"""
    root, _ = started(e)
    write(root / "docs/v3/spec/a.md", SPEC_V2.replace("一つ目", "一つ目（v3 で直した）").replace("| TC-003 | 三つ目 |\n", ""))
    write(root / "docs/v3/spec/b.md", "# 仕様\n\n| テストケース | 内容 |\n| --- | --- |\n| TC-005 | 五つ目 |\n")
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "v3")
    code, out = e.run("changes", str(root))
    for want in ("変えたテストケース: TC-001（重ね合わせた全体の spec/a.md）", "消したテストケース: TC-003（重ね合わせた全体の spec/a.md）",
                 "足したテストケース: TC-005（重ね合わせた全体の spec/b.md）"):
        if code != 0 or want not in out:
            return f"後の版の置き換えで {want!r} が無い: {code}: {out}"
    write(root / "docs/v4/removed.csv", "種類,対象,理由\nファイル,spec/b.md,要らなくなった\n")
    write(root / "docs/v4/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-004", "四つ目")]) + "\n")
    code, out = e.run("changes", str(root))
    if code != 0 or "TC-005" in out:
        return f"removed.csv で消したファイルのケースが出た（足して消したので出ない）: {code}: {out}"
    return None


def case_old_header(e: Env) -> str | None:
    """前の版の記録の見出しが決まりに反していたら、確かめ中を黙って見失わずに 1。"""
    root, _ = started(e)
    record = e.record(root)
    record.write_text(record.read_text(encoding="utf-8").replace("種類,日付", "区分,日付", 1), encoding="utf-8")
    write(root / "docs/v3/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-003", "次の版の質問")]) + "\n")
    code, out = e.run("status", str(root))
    if code != 1 or "mock-review/v2.csv" not in out:
        return f"前の版の記録の見出しの誤りで {code}: {out}"
    return None


def case_removed_later(e: Env) -> str | None:
    """終えた前の版の記録で起票した Q&A の行を後の版で消しても、口は止まらない（前の版の記録は確かめ中かだけを見る）。"""
    root, _ = started(e)
    code, out = e.run("add", str(root), "--finding", "x", "--triage", "起票", "--record", "Q-R-002")
    code2, out2 = e.run("finish", str(root))
    if code or code2:
        return f"add・finish: {code} {code2}: {out}{out2}"
    write(root / "docs/v3/removed.csv", "種類,対象,理由\nQ&A,Q-R-002,要らなくなった\n")
    e.git(root, "add", "-A")
    e.git(root, "commit", "-qm", "v3")
    code, out = e.run("status", str(root))
    if code != 0:
        return f"後の版で Q&A の行を消した後の status: {code}: {out}"
    code, out = e.run("start", str(root))
    if code != 0 or "mock-review/v3.csv" not in out:
        return f"後の版で Q&A の行を消した後の start: {code}: {out}"
    return None


def case_subdir(e: Env) -> str | None:
    """正本の根が git のトップレベルでないときも、正本の根からのパスで出す。"""
    e.n += 1
    top = e.work / f"mono-{e.n}"
    root = top / "proj"
    write(root / "docs/v1/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-001", "一覧の列は？")]) + "\n")
    write(top / "other.md", "正本の外\n")
    e.git(top, "init", "-q")
    e.git(top, "add", "-A")
    e.git(top, "commit", "-qm", "init")
    code, out = e.run("start", str(root))
    if code != 0:
        return f"start: {code}: {out}"
    write(root / "docs/v1/shared/qa.csv", "\n".join([HEADER, qa_row("Q-R-001", "一覧の列は？（直した）")]) + "\n")
    write(top / "other.md", "正本の外（直した）\n")
    e.git(top, "add", "-A")
    e.git(top, "commit", "-qm", "during")
    code, out = e.run("changes", str(root))
    if code != 0 or "M\tdocs/v1/shared/qa.csv" not in out or "proj/" in out or "other.md" in out:
        return f"正本の根からのパスで出していない: {code}: {out}"
    return None


def case_crlf_bom(e: Env) -> str | None:
    root = e.repo()
    sha = head(e, root)
    original = ("\ufeff" + REC_HEAD + f"開始,2026-12-03,,,,{sha}\n").replace("\n", "\r\n").encode("utf-8")
    write(e.record(root), original)
    code, out = e.run("add", str(root), "--finding", "色", "--triage", "見た目", "--date", "2026-12-03")
    if code != 0:
        return f"add: {code}: {out}"
    want = original + "指摘,2026-12-03,,色,見た目,\r\n".encode("utf-8")
    got = e.record(root).read_bytes()
    if got != want:
        return f"BOM と CRLF を保っていない: {got!r}"
    return None


def fake_screen_spec(e: Env, exit_code: int = 5) -> tuple[Path, Path]:
    root = e.work / "fake-screen-spec"
    log = e.work / "fake-build-mock.log"
    if not root.exists():
        write(root / ".claude-plugin/plugin.json", '{"name": "screen-spec", "version": "0.0.0"}\n')
        write(root / "scripts/check-screens.py", "import sys\nsys.exit(0)\n")
        write(root / "scripts/build-mock.py",
              f"import sys\nopen({str(log)!r}, 'a', encoding='utf-8').write(repr(sys.argv[1:]) + '\\n')\n"
              f"print('偽の build-mock')\nsys.exit({exit_code})\n")
    return root, log


def case_mock_none(e: Env) -> str | None:
    root = e.repo()
    bogus = e.work / "not-screen-spec"
    bogus.mkdir(exist_ok=True)
    before = tree_files(root)
    code, out = e.run("mock", str(root), "--screen-spec", str(bogus))
    if code != 3 or "画面の表が無い" not in out:
        return f"画面の表が無いのに {code}: {out}"
    if tree_files(root) != before:
        return "mock が書いた"
    return None


def case_mock(e: Env) -> str | None:
    root = e.repo(screens=True)
    fake, log = fake_screen_spec(e)
    if log.exists():
        log.unlink()
    bogus = e.work / "not-screen-spec"
    bogus.mkdir(exist_ok=True)
    code, out = e.run("mock", str(root), "--screen-spec", str(bogus))
    if code != 4:
        return f"screen-spec でないものを名指して {code}: {out}"
    before = tree_files(root)
    code, out = e.run("mock", str(root), "--screen-spec", str(fake))
    if code != 5 or "偽の build-mock" not in out:
        return f"確かめ中でない mock: {code}: {out}"
    if tree_files(root) != before:
        return "mock が書いた"
    code, out = e.run("start", str(root))
    sha = head(e, root)
    code, out = e.run("mock", str(root), "--screen-spec", str(fake))
    if code != 5:
        return f"確かめ中の mock: {code}: {out}"
    calls = log.read_text(encoding="utf-8").splitlines()
    if len(calls) != 2 or "--since" in calls[0] or f"'--since', '{sha}'" not in calls[1] or "'--spec-loop'" not in calls[1] \
            or f"{root / 'docs'}" not in calls[1]:
        return f"build-mock の引数が違う: {calls}"
    return None


def case_no_bytecode(e: Env) -> str | None:
    root, _ = started(e)
    for command in ("status", "check", "changes"):
        e.run(command, str(root))
    found = [str(p) for p in e.scripts.rglob("__pycache__")]
    return f"__pycache__ を書いた: {found}" if found else None


def tree_table(text: str) -> dict[str, str]:
    section = text.split("\n## モックレビューの記録\n", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        m = re.match(r"\| (置き場所|記録の列|記録の種類|振り分け|起票元の詳細) \| (.+) \|$", line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


def constants_problems(e: Env, text: str) -> list[str]:
    import importlib.util
    spec = importlib.util.spec_from_file_location("mock_review_copy", e.scripts / TARGET)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    table = tree_table(text)
    ticks = lambda values: "・".join(f"`{v}`" for v in values)  # noqa: E731
    want = {
        "置き場所": f"`{module.RECORD_DIR}/{module.RECORD_NAME.replace('{n}', '<n>')}`（spec-loop の置き場所の下——`versions.md` の「spec-loop の置き場所」。`n` は作業中の版）",
        "記録の列": ticks(module.COLUMNS),
        "記録の種類": ticks(module.KINDS),
        "振り分け": ticks(module.TRIAGES),
        "起票元の詳細": f"`{module.SOURCE_DETAIL.replace('{date}', '<日付>')}`",
    }
    return [f"{key}: references は {table.get(key)!r}・本体は {value!r}" for key, value in want.items() if table.get(key) != value]


def case_constants(e: Env) -> str | None:
    text = TREE.read_text(encoding="utf-8")
    problems = constants_problems(e, text)
    if problems:
        return "本体の定数と references が食い違う: " + "; ".join(problems)
    broken = text.replace("| 振り分け | `モックだけ直す`・`起票`・`見た目` |", "| 振り分け | `モックだけ直す`・`起票` |")
    if broken == text or not constants_problems(e, broken):
        return "陽性対照: 崩した references で食い違いが出ない"
    return None


CASES = {
    "empty": case_empty,
    "flow": case_flow,
    "bad_add": case_bad_add,
    "not_open": case_not_open,
    "bad_record": case_bad_record,
    "changes": case_changes,
    "canon_dir": case_canon_dir,
    "start_dirty": case_start_dirty,
    "empty_record": case_empty_record,
    "next_version": case_next_version,
    "removed_later": case_removed_later,
    "replaced": case_replaced,
    "old_header": case_old_header,
    "subdir": case_subdir,
    "crlf_bom": case_crlf_bom,
    "mock_none": case_mock_none,
    "mock": case_mock,
    "no_bytecode": case_no_bytecode,
    "constants": case_constants,
}

MUTATIONS = [
    # 記録の決まり
    ("見出しを見ない", "    if header is not None and header != COLUMNS:\n        problems.append(", "    if False:\n        problems.append(", "bad_record"),
    ("種類を見ない", "        if kind not in KINDS:", "        if False:", "bad_record"),
    ("日付を見ない", '        if not DATE.fullmatch(row.get("日付", "").strip()):', "        if False:", "bad_record"),
    ("改行を通す", '            if "\\n" in value or "\\r" in value:', "            if False:", "bad_add"),
    ("列の多い行を通す", '        if row.get("__extra__"):', "        if False:", "bad_record"),
    ("空の指摘を通す", '        if not row.get("指摘", "").strip():', "        if False:", "bad_add"),
    ("振り分けを見ない", "        if triage not in TRIAGES:", "        if False:", "bad_add"),
    ("直した場所の空を通す", "        elif triage == TRIAGE_MOCK and not record:", "        elif False:", "bad_add"),
    ("番号の無い起票を通す", "            if not words:", "            if False:", "bad_add"),
    ("表に無い番号を通す", "                if word not in canon.shared:", "                if False:", "bad_add"),
    ("前の版の番号を読まない", "        self.canon = canon\n", "        self.canon = canon\n        canon = {QA_PATH: (self.docs / f'v{self.version}' / QA_PATH).read_bytes()}\n", "flow"),
    ("開始の行の列を見ない", '                if row.get(column, "").strip():', "                if False:", "bad_record"),
    ("SHA の形を見ない", "            if not SHA.fullmatch(sha):", "            if False:", "bad_record"),
    ("無いコミットを通す", "            elif not commit_exists(canon, sha):", "            elif False:", "bad_record"),
    # 順の決まり
    ("確かめ中の開始を通す", "                if opened:\n", "                if False:\n", "bad_record"),
    ("確かめ中でない終了を通す", "                if not opened:\n", "                if False:\n", "bad_record"),
    ("確かめ中でない指摘を通す", "        if not opened:\n            problems.append(", "        if False:\n            problems.append(", "bad_record"),
    ("書く前に検査しない", "    problems, _ = validate(canon, COLUMNS, rows + [new])\n    if problems:", "    problems, _ = validate(canon, COLUMNS, rows + [new])\n    if False:", "bad_add"),
    ("確かめ中の start を断らない", '    if state is not None and state["open"]:\n        return EXIT_FAIL', '    if False:\n        return EXIT_FAIL', "flow"),
    ("確かめ中でない add を断らない", '    if state is None or not state["open"]:\n        return EXIT_FAIL, [f"確かめ中でない（{canon.rel()}）——start',
     '    if False:\n        return EXIT_FAIL, [f"確かめ中でない（{canon.rel()}）——start', "not_open"),
    ("確かめ中でない finish を断らない", '    if state is None or not state["open"]:\n        return EXIT_FAIL, [f"確かめ中でない（{canon.rel()}）"]',
     '    if False:\n        return EXIT_FAIL, [f"確かめ中でない（{canon.rel()}）"]', "not_open"),
    # finish
    ("commit していない変更で終える", "    dirty = uncommitted(canon)\n    if dirty:\n        return EXIT_FAIL, [f\"{canon.name}/ に commit していない変更がある——確かめの間",
     "    dirty = uncommitted(canon)\n    if False:\n        return EXIT_FAIL, [f\"{canon.name}/ に commit していない変更がある——確かめの間", "changes"),
    ("commit していない変更で始める", "    dirty = uncommitted(canon)\n    if dirty:\n        return EXIT_FAIL, [f\"{canon.name}/ に commit していない変更がある——始める",
     "    dirty = uncommitted(canon)\n    if False:\n        return EXIT_FAIL, [f\"{canon.name}/ に commit していない変更がある——始める", "start_dirty"),
    ("空の記録に見出しを書かない", '    if data is None or not data.decode("utf-8-sig").strip():', "    if data is None:", "empty_record"),
    ("前の版の確かめ中を追わない", "    canon.use(opened[0] if opened else canon.version)", "    canon.use(canon.version)", "next_version"),
    ("確かめ中の記録が 2 つを通す", "    if len(opened) > 1:", "    if False:", "next_version"),
    ("空白だけの記録を空と読まない", "    if not text.strip():  # 空白と改行だけ", "    if not text:  # 空白と改行だけ", "empty_record"),
    ("空の記録の BOM を落とす", '        out = (b"\\xef\\xbb\\xbf" if bom else b"") + (head.getvalue() + line)', '        out = (head.getvalue() + line)', "empty_record"),
    ("前の版の記録も全部検査する", "        if version == canon.version:\n", "        if True:\n", "removed_later"),
    ("前の版の確かめ中を見ない", "            is_open = bool(kinds) and kinds[-1] == KIND_START", "            is_open = False", "next_version"),
    ("開始の時点を重ね合わせない", "    before = spec_cases(merged_spec(canon, start))", "    before = spec_cases(merged_spec(canon, None))", "next_version"),
    ("後の版の置き換えを見ない", '            if path.startswith(SPEC_PREFIX) and path.endswith(".md")}', '            if path.startswith(SPEC_PREFIX) and path.endswith(".md") and False}', "replaced"),
    ("前の版の記録の見出しを見ない", "            if header is not None and header != COLUMNS:\n                raise Violation", "            if False:\n                raise Violation", "old_header"),
    ("開始の時点をトップレベルで取り出さない", '        proc = git(top, "archive",', '        proc = git(canon.root, "archive",', "subdir"),
    ("正本の根からのパスにしない", '"diff", "--relative", ', '"diff", ', "subdir"),
    # status
    ("確かめ中を 0 にする", "        return EXIT_PENDING, lines", "        return EXIT_OK, lines", "flow"),
    ("勧めない行を出さない", '        lines.append("確かめを終えるまで、仕様レビュー（spec-review）と scaffold は勧めない——終えるときは finish")\n', "", "flow"),
    # changes
    ("開始より前の変更も出す", '"--no-renames", start,', '"--no-renames", start + "~1",', "changes"),
    ("正本のディレクトリの外も出す", "    path = canon.pathspec()", '    path = ["."]', "changes"),
    ("正本のディレクトリの名前を読まない", "            self.name = mv.canon_dir(root)", '            self.name = "docs"', "canon_dir"),
    ("追跡していないファイルを出さない", '        lines += [f"A\\t{p}（追跡していない）" for p in others.splitlines() if p.strip()]', "        lines += []", "changes"),
    ("変えたテストケースを出さない", "    changed = [n for n in after if n in before and after[n][1] != before[n][1]]", "    changed = []", "changes"),
    ("消したテストケースを出さない", "    removed = [n for n in before if n not in after]", "    removed = []", "changes"),
    ("終えた後も作業ツリーと比べる", '    end = None if state["open"] else state["end"]["記録"].strip()', "    end = None", "changes"),
    # mock
    ("画面の表が無くても探す", "    if not sg.placed(canon.docs, None):", "    if False:", "mock_none"),
    ("名指しが screen-spec でなくても進む", "    except sg.NotFound as e:\n        return EXIT_STOPPED, [str(e)]",
     "    except sg.NotFound as e:\n        screen_spec = Path(named)", "mock"),
    ("--since を渡さない", '        command += ["--since", state["start"]["記録"].strip()]', "        pass", "mock"),
    ("生成器の終了コードを返さない", "    return proc.returncode, ", "    return 0, ", "mock"),
    # 書き方
    ("BOM を落とす", '        out = (b"\\xef\\xbb\\xbf" if bom else b"") + text.encode("utf-8")', '        out = text.encode("utf-8")', "crlf_bom"),
    ("CRLF を保たない", '        text += line.replace("\\n", newline)', "        text += line", "crlf_bom"),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True  # 読み込む", "sys.dont_write_bytecode = False  # 読み込む", "no_bytecode"),
    # 定数
    ("起票元の写しがずれる", 'SOURCE_DETAIL = "要求確定（モックレビュー {date}）"', 'SOURCE_DETAIL = "要求確定（モック {date}）"', "constants"),
    ("振り分けの写しがずれる", 'TRIAGE_MOCK, TRIAGE_ASK, TRIAGE_LOOK = "モックだけ直す", "起票", "見た目"',
     'TRIAGE_MOCK, TRIAGE_ASK, TRIAGE_LOOK = "モックだけ直す", "起票", "見かけ"', "constants"),
]


def docstring_rules() -> int:
    doc = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8").split('"""', 2)[1]
    part = doc.split("**守ること**:", 1)[1].split("終了コード:", 1)[0]
    return sum(1 for line in part.splitlines() if line.startswith("- "))


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="test-mock-review-")).resolve()
    assert REAL_REPO not in work.parents
    try:
        plugin = work / "spec-loop"
        shutil.copytree(PLUGIN / "scripts", plugin / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(PLUGIN / ".claude-plugin", plugin / ".claude-plugin")
        scripts = plugin / "scripts"
        e = Env(work, scripts)

        print("正しい本体")
        for name, case in CASES.items():
            try:
                problem = case(e)
            except Exception as ex:  # noqa: BLE001
                problem = f"例外: {type(ex).__name__}: {ex}"
            check(f"試料: {name}", problem is None, problem or "")

        print("変異テスト")
        pristine = (scripts / TARGET).read_text(encoding="utf-8")
        for name, old, new, target in MUTATIONS:
            count = pristine.count(old)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            (scripts / TARGET).write_text(pristine.replace(old, new), encoding="utf-8")
            try:
                try:
                    problem = CASES[target](e)
                except Exception as ex:  # noqa: BLE001
                    problem = f"例外: {ex}"
            finally:
                (scripts / TARGET).write_text(pristine, encoding="utf-8")
                shutil.rmtree(scripts / "__pycache__", ignore_errors=True)
            check(f"変異が素通りした: {name}（試料: {target}）", problem is not None)
        rules = docstring_rules()
        check("docstring の「守ること」の各行に変異がある（変異の数 ≥ 行の数）", len(MUTATIONS) >= rules, f"変異 {len(MUTATIONS)}・行 {rules}")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for line in failures:
            print(f"  - {line}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
