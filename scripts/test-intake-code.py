#!/usr/bin/env python3
"""`intake-code.py`（spec-loop の、持ち込まれた動くコードから要求の候補を起こす取り込みの段。#998）の回帰テスト。

    python3 scripts/test-intake-code.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-infra-csv.py` と同じ形。

**このテストは実環境を触らない。** 正本・取り込む元・`origin`（bare）はすべて一時ディレクトリに本物の git リポジトリで作り
（PR は bare の `origin` の `refs/pull/7/head` に置く）、`HOME`・`GIT_CONFIG_GLOBAL` を一時ディレクトリに差し替える——本物の GitHub には届かない。
**プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる**（正本リポジトリで単体で動くこと）。
足した表には、写した**本物の `check-qa-csv.py`** を CLI で走らせる。

**守ること**（各行に変異が 1 つ以上ある——下の `MUTATIONS`）:

- `snapshot` は PR（`refs/pull/<n>/head`）・ブランチ・ディレクトリのどれも写し、写した前後で正本の参照・HEAD・`git status` が変わらない（マージしない）
- `snapshot` はディレクトリの `.git` を写さない
- `snapshot` は出力先が正本の中（`build/` の下でない・`build/` が `.gitignore` に外されていない）か空でなければ 2 で止まり、何も写さない
- `snapshot` は `--remote` の `-` で始まる名前を断り、設定の refspec があっても正本の参照を作らない
- `snapshot` は持ち込んだ側の `.gitattributes` を効かせずに木を写し、シンボリックリンクは写さずに名前を出す
- `snapshot` は木の `.git`・根の出所の印と同じ名前・大文字小文字だけ違う名前を写さずに名前を出し、ディレクトリのシンボリックリンクをたどって正本に書かない
- `rows` の行は `確認中`・`未回答`・`—` で、回答・状態・反映先の鍵を書いた JSON は 1 で何も書かない
- `rows` の行の質問には「コードではこうなっていた」と該当箇所（パス:行）が付き、在らないファイル・範囲の外の行・途中のシンボリックリンクでスナップショットの外へ出るパスは 1
- `rows` の起票元は `要求確定（取り込み・<種類>。<出所>）`
- `rows` の番号は `Q-R-` の、全部の版を通した最大の次（ほかの印は数えない）で、作業中の版の表に書く
- `rows` が書いた表は本物の `check-qa-csv.py` を通る。`--dry-run` は書かない
- `rows` は同じ候補の JSON で当て直しても（`code_behavior` を直して前の版の行と比べても、`code_behavior` が添え書きの頭を含んでも、それを直して当て直しても）同じ質問を重ねて足さず、1 で何も書かない
- `rows` は既にある表の BOM と改行（CRLF・LF）を保ち、既にある行のバイトを変えずに足す（末尾に改行の無い表も同じ改行で足す。足す行が無ければ書かない）
- スキルが書いた食い違いは、正本のファイルに在る引用だけを通す（無い引用・無いファイルは 1）
- 基盤要件のホスティング環境・DBMS・言語は、決定と違う種類の目印があれば食い違い（3）、同じ種類だけなら 0 件（0）。言語は決定の言語のファイルより多いほかの言語を出す（同じ数なら出さない）。読み飛ばすディレクトリ（`node_modules`）は照らさない
- `形式検査の対象`（#1900）の行は、質問の文に `` `<パス>::<関数>`:<行> `` と対象の種類・壊れたときの害・既存のテストが付き、起票元が `要求確定（取り込み・形式検査の対象。<出所>）` で、本物の `check-qa-csv.py` を通る
- `形式検査の対象` の候補は、`aspect`・`harm`・`tests`・`code` の `function` の欠け・`harm`・`tests` の空と改行・種類の外の `aspect`・`実装の対応` に書けない `path::function`・コミットの無い取り込む元（`dir:`）・欄のバッククォートで 1 で何も書かず、ほかの種類の候補がその鍵を書いても 1
- `targets` は `反映済み` の行だけを「組んでよい」とし（`確認中`・`暫定反映` は「組まない」）、手元で引ける出所のコミットを全桁で、`実装の対応` に書ける `<パス>::<関数>` を出し、形の崩れた行（対象の種類が読めない行も）は 1。形式検査の対象の行が無ければ 0
- `targets` は対象の種類と検査器を出し、2 行（`実装の対応`・`対応を確かめたコミット`）を案内するのは TLC の対象だけ。写すコマンドは空白のあるパスでもそのまま走る。パスに `:` を含む該当箇所は `rows` が 1
- 通しの試料（#1900）: 取り込み → 回答を反映 → `targets` の値で書いた記録が本物の `formal-baseline.py check` を通り、本物の dev-loop の `formal-sync.py drift` がそのモデルを `ずれなし`（0）に、対応の外のファイルを変えても `ずれなし`、対応のファイルを変えたコミットの後は `ずれの候補`（3）に出す

**変異テストを含む。** 写した本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import ast
import csv
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REAL_REPO / "plugins" / "spec-loop" / "scripts"
DEV_LOOP_SCRIPTS = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts"
TARGET = "intake-code.py"
HEADER = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
QA_V1 = HEADER + "Q-R-004,要求確定,既存の質問ですか？,A: はい / B: いいえ,A,理由,A（業務部が回答）,決定表 1 行目,反映済み,\n" \
                 "Q-S-009,仕様レビュー,別の印の質問ですか？,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"
INFRA = "項目,決定,理由,費用への影響,水準,根拠,状態\n言語,{lang},保守,なし,,Q-R-004,決定\nDBMS,{db},費用,なし,,Q-R-004,決定\n" \
        "ホスティング環境,{host},既存,なし,,Q-R-004,決定\n"
DECISION = "会員,金額,割引\nゴールド,10000 円以上,5%\n"
MAIN_PY = 'import boto3\nimport psycopg2\n\ndef discount(member, amount):\n    if member == "gold" and amount >= 5000:\n        return 0.05\n    return 0\n'

GOOD = {
    "candidates": [{
        "kind": "業務ルール", "question": "ゴールド会員の割引は、いくら以上の注文から付けますか？", "options": ["5000 円以上", "10000 円以上"],
        "recommend": "B", "reason": "正本の決定表が 10000 円以上", "code_behavior": "5000 円以上で 5% 割引していた",
        "code": [{"path": "app/main.py", "line": 5}]}],
    "findings": [{
        "summary": "ゴールド会員の割引の下限が違う", "canon": "shared/decision_table.csv", "canon_quote": "ゴールド,10000 円以上",
        "code_behavior": "5000 円以上で割引", "code": [{"path": "app/main.py", "line": 5}]}],
}


FORMAL = {
    "kind": "形式検査の対象", "question": "割引を計算している途中で会員の区分が変わったとき、守ることはどれですか？",
    "options": ["計算を始めた時点の区分で割り引く", "確定する時点の区分で割り引く"], "recommend": "なし", "reason": "どちらも業務の判断で、提案側に推す根拠が無い",
    "code_behavior": "区分を読んでから金額を確かめるまでの間に、区分の変更を止めていなかった", "code": [{"path": "app/main.py", "line": 4, "function": "discount"}],
    "aspect": "並行・リトライ・取り消し", "harm": "降格した会員に割引が付く", "tests": "届かない（並行の試験が無い）",
}


def formal(**change) -> dict:
    c = json.loads(json.dumps(FORMAL))
    for key, value in change.items():
        if value is None:
            c.pop(key, None)
        else:
            c[key] = value
    return {"candidates": [c], "findings": []}


def variant(**change) -> dict:
    data = json.loads(json.dumps(GOOD))
    for key, value in change.items():
        if key.startswith("c_"):
            data["candidates"][0][key[2:]] = value
        elif key.startswith("f_"):
            data["findings"][0][key[2:]] = value
        else:
            data[key] = value
    return data


failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


class Env:
    def __init__(self, work: Path, scripts: Path):
        self.work, self.scripts = work, scripts
        home = work / "home"
        home.mkdir(exist_ok=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update({"HOME": str(home), "GIT_CONFIG_GLOBAL": str(home / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
                         "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                         "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})
        (home / "gitconfig").write_text("[init]\n\tdefaultBranch = main\n", encoding="utf-8")
        self.n = 0

    def git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=self.env)
        if proc.returncode != 0:
            raise RuntimeError(f"git {args}: {proc.stderr}")
        return proc.stdout

    def git_in(self, cwd: Path, text: str, *args: str) -> str:
        proc = subprocess.run(["git", "-C", str(cwd), *args], input=text, capture_output=True, text=True, env=self.env)
        if proc.returncode != 0:
            raise RuntimeError(f"git {args}: {proc.stderr}")
        return proc.stdout.strip()

    def run(self, *args: str) -> tuple[int, str]:
        proc = subprocess.run([sys.executable, "-I", str(self.scripts / TARGET), *args], capture_output=True, text=True,
                              env=self.env, cwd=self.work)
        return proc.returncode, proc.stdout + proc.stderr

    def fresh(self, name: str) -> Path:
        self.n += 1
        return self.work / f"{name}-{self.n}"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_fixtures(e: Env) -> dict[str, Path]:
    """取り込む元（proto。node_modules は commit しない）・bare の origin（refs/pull/7/head・feature/x）・正本の雛形。"""
    proto = e.work / "proto"
    write(proto / "app" / "main.py", MAIN_PY)
    write(proto / ".gitignore", "node_modules/\n")
    e.git(proto.parent, "init", "-q", str(proto))
    e.git(proto, "add", "-A")
    e.git(proto, "commit", "-qm", "proto")
    write(proto / "node_modules" / "@google-cloud" / "storage" / "index.js", "require('@google-cloud/storage')\n")
    origin = e.work / "origin.git"
    e.git(e.work, "init", "-q", "--bare", str(origin))
    e.git(proto, "push", "-q", str(origin), "HEAD:refs/pull/7/head", "HEAD:refs/heads/feature/x")
    # PR #8: 持ち込んだ側の .gitattributes が rules.py を archive から外し、絶対パスのシンボリックリンクを持つ
    write(proto / "app" / "rules.py", "LIMIT = 5000\n")
    write(proto / ".gitattributes", "app/rules.py export-ignore\n")
    os.symlink("/etc", proto / "evil")
    e.git(proto, "add", "-A")
    e.git(proto, "commit", "-qm", "attributes")
    e.git(proto, "push", "-q", str(origin), "HEAD:refs/pull/8/head")
    # 手で組んだ木（git の checkout は拒むが ls-tree には出る）: .git/config・大文字小文字だけ違う名前・根の出所の印と同じ名前のディレクトリ
    blob = lambda text: e.git_in(proto, text, "hash-object", "-w", "--stdin")
    git_dir = e.git_in(proto, f"100644 blob {blob('[core]\n\tfsmonitor = touch PWNED\n')}\tconfig\n", "mktree")
    meta_dir = e.git_in(proto, f"100644 blob {blob('x\n')}\tk\n", "mktree")
    app = e.git_in(proto, f"100644 blob {blob('A = 1\n')}\tConfig.py\n100644 blob {blob('B = 2\n')}\tconfig.py\n", "mktree")
    top = e.git_in(proto, f"040000 tree {git_dir}\t.git\n040000 tree {meta_dir}\t.intake-source.json\n040000 tree {app}\tapp\n", "mktree")
    crafted = e.git_in(proto, "", "commit-tree", top, "-m", "crafted")
    e.git(proto, "push", "-q", str(origin), f"{crafted}:refs/heads/crafted")
    canon = e.work / "canon"
    write(canon / ".gitignore", "build/\n")
    write(canon / "docs" / "v1" / "shared" / "qa.csv", QA_V1)
    write(canon / "docs" / "v1" / "shared" / "infra.csv", INFRA.format(lang="Python 3.12", db="PostgreSQL 16", host="Google Cloud（東京）"))
    write(canon / "docs" / "v1" / "shared" / "decision_table.csv", DECISION)
    e.git(canon.parent, "init", "-q", str(canon))
    e.git(canon, "add", "-A")
    e.git(canon, "commit", "-qm", "canon")
    e.git(canon, "remote", "add", "origin", str(origin))
    e.git(canon, "push", "-q", "origin", "main")
    e.git(canon, "fetch", "-q", "origin")
    return {"proto": proto, "canon": canon}


def state(e: Env, repo: Path) -> str:
    return "\n".join([e.git(repo, "for-each-ref"), e.git(repo, "rev-parse", "HEAD"), e.git(repo, "symbolic-ref", "HEAD"),
                      e.git(repo, "status", "--porcelain", "--untracked-files=all")])


def canon_copy(e: Env, fx: dict[str, Path], infra: dict[str, str] | None = None, v2: str | None = None) -> Path:
    canon = e.fresh("canon")
    shutil.copytree(fx["canon"], canon, symlinks=True)
    if infra is not None:
        write(canon / "docs" / "v1" / "shared" / "infra.csv", INFRA.format(**infra))
    if v2 is not None:
        write(canon / "docs" / "v2" / "shared" / "qa.csv", v2)
    return canon


def snap_of(e: Env, fx: dict[str, Path], source: str = "pr:7") -> Path:
    out = e.fresh("snap")
    code, text = e.run("snapshot", str(fx["canon"]), source, str(out))
    if code != 0:
        raise RuntimeError(f"試料の snapshot が失敗した: {text}")
    return out


def rows_case(e: Env, fx: dict[str, Path], data, *, infra=None, v2=None, source="pr:7", dry=False, snap=None):
    canon = canon_copy(e, fx, infra, v2)
    snap = snap or snap_of(e, fx, source)
    path = e.fresh("c").with_suffix(".json")
    path.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), encoding="utf-8")
    target = canon / "docs" / ("v2" if v2 is not None else "v1") / "shared" / "qa.csv"
    before = target.read_text(encoding="utf-8")
    code, out = e.run("rows", str(canon), str(path), str(snap), *(["--dry-run"] if dry else []))
    after = target.read_text(encoding="utf-8")
    added = [r for r in csv.DictReader(io.StringIO(after)) if r["No"] not in {x["No"] for x in csv.DictReader(io.StringIO(before))}]
    return code, out, before, after, added, target


def qa_check(e: Env, target: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-I", str(e.scripts / "check-qa-csv.py"), str(target)], capture_output=True, text=True, env=e.env)
    return proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------- 試料（問題があれば文字列を返す）

def case_snapshot_pr(e, fx):
    out = e.fresh("snap")
    before = state(e, fx["canon"])
    code, text = e.run("snapshot", str(fx["canon"]), "pr:7", str(out))
    if code != 0:
        return f"exit={code}: {text}"
    if state(e, fx["canon"]) != before:
        return "正本の参照・HEAD・status が変わった"
    meta = json.loads((out / ".intake-source.json").read_text(encoding="utf-8"))
    if not (out / "app" / "main.py").is_file() or not meta["label"].startswith("PR #7（"):
        return f"写せていない: {sorted(p.name for p in out.iterdir())} {meta}"
    if (out / "node_modules").exists():
        return "commit していない node_modules が PR の写しにある"
    return None


def case_snapshot_branch(e, fx):
    out = e.fresh("snap")
    before = state(e, fx["canon"])
    code, text = e.run("snapshot", str(fx["canon"]), "branch:origin/feature/x", str(out))
    if code != 0:
        return f"exit={code}: {text}"
    if state(e, fx["canon"]) != before:
        return "正本の参照・HEAD・status が変わった"
    meta = json.loads((out / ".intake-source.json").read_text(encoding="utf-8"))
    return None if (out / "app" / "main.py").is_file() and meta["label"].startswith("ブランチ origin/feature/x（") else f"写せていない: {meta}"


def case_snapshot_dir(e, fx):
    out = e.fresh("snap")
    before = state(e, fx["canon"])
    code, text = e.run("snapshot", str(fx["canon"]), f"dir:{fx['proto']}", str(out))
    if code != 0:
        return f"exit={code}: {text}"
    if state(e, fx["canon"]) != before:
        return "正本の参照・HEAD・status が変わった"
    if (out / ".git").exists():
        return ".git を写した"
    return None if (out / "app" / "main.py").is_file() else "写せていない"


def case_snapshot_build(e, fx):
    canon = canon_copy(e, fx)
    out = canon / "build" / "intake" / "x"
    code, text = e.run("snapshot", str(canon), "pr:7", str(out))
    return None if code == 0 and (out / "app" / "main.py").is_file() else f"exit={code}: {text}"


def case_snapshot_not_ignored(e, fx):
    canon = canon_copy(e, fx)
    write(canon / ".gitignore", "site/\n")
    out = canon / "build" / "intake" / "x"
    code, text = e.run("snapshot", str(canon), "pr:7", str(out))
    return None if code == 2 and not out.exists() and ".gitignore が build/ を外していない" in text else f"exit={code}: {text}"


def case_snapshot_remote_option(e, fx):
    mark = e.fresh("PWNED")
    code, text = e.run("snapshot", str(fx["canon"]), "pr:7", str(e.fresh("snap")), "--remote", f"--upload-pack=touch {mark}")
    return None if code == 2 and not mark.exists() and "`-` で始まる" in text else f"exit={code}・走った={mark.exists()}: {text}"


def case_snapshot_refmap(e, fx):
    """refs/pull/* を追跡する設定の正本でも、参照を作らない。"""
    canon = canon_copy(e, fx)
    e.git(canon, "config", "--add", "remote.origin.fetch", "+refs/pull/*/head:refs/remotes/origin/pr/*")
    before = state(e, canon)
    code, text = e.run("snapshot", str(canon), "pr:7", str(e.fresh("snap")))
    if code != 0:
        return f"exit={code}: {text}"
    return None if state(e, canon) == before else "設定の refspec で参照が増えた"


def case_snapshot_attributes(e, fx):
    """持ち込んだ側の export-ignore を効かせず、シンボリックリンクは写さずに名前を出す。"""
    out = e.fresh("snap")
    code, text = e.run("snapshot", str(fx["canon"]), "pr:8", str(out))
    if code != 0:
        return f"exit={code}: {text}"
    if not (out / "app" / "rules.py").is_file():
        return "export-ignore のファイルが写っていない"
    if (out / "evil").exists() or (out / "evil").is_symlink():
        return "シンボリックリンクを写した"
    return None if "写していない（" in text and "evil" in text.split("写していない（", 1)[1] else text


def case_snapshot_crafted_tree(e, fx):
    out = e.fresh("snap")
    code, text = e.run("snapshot", str(fx["canon"]), "branch:origin/crafted", str(out))
    if code != 0:
        return f"exit={code}: {text}"
    if (out / ".git").exists():
        return "木の .git を写した"
    meta = json.loads((out / ".intake-source.json").read_text(encoding="utf-8"))
    if meta.get("kind") != "branch":
        return f"出所の印が {meta}"
    written = sorted(p.name for p in (out / "app").iterdir())
    if len(written) != 1:
        return f"大文字小文字だけ違う名前を両方書いた: {written}"
    for name in (".git/config", ".intake-source.json/k", "app/config.py"):
        if name not in text:
            return f"写していないものに {name} が無い: {text}"
    return None


def case_snapshot_dir_symlink(e, fx):
    """取り込む元のディレクトリの出所の印の名前のシンボリックリンクが正本のファイルを指していても、正本に書かない。"""
    canon = canon_copy(e, fx)
    target = canon / "docs" / "v1" / "shared" / "qa.csv"
    src = e.fresh("src")
    write(src / "app" / "main.py", MAIN_PY)
    os.symlink(target, src / ".intake-source.json")
    os.symlink("/etc", src / "evil")
    before = state(e, canon), target.read_text(encoding="utf-8")
    out = e.fresh("snap")
    code, text = e.run("snapshot", str(canon), f"dir:{src}", str(out))
    if code != 0:
        return f"exit={code}: {text}"
    if (state(e, canon), target.read_text(encoding="utf-8")) != before:
        return "正本のファイルを書き換えた"
    if (out / "evil").is_symlink() or (out / ".intake-source.json").is_symlink():
        return "シンボリックリンクを写した"
    return None if "evil" in text and ".intake-source.json" in text.split("写していない", 1)[-1] else text


def case_rows_language_equal(e, fx):
    """Python の試作に静的な JS が 1 本——同じ数なら言語の食い違いにしない。"""
    src = e.fresh("src")
    write(src / "app" / "main.py", MAIN_PY)
    write(src / "static" / "main.js", "console.log(1)\n")
    snap = e.fresh("snap")
    code, text = e.run("snapshot", str(fx["canon"]), f"dir:{src}", str(snap))
    if code != 0:
        return f"snapshot exit={code}: {text}"
    code, out, *_ = rows_case(e, fx, variant(findings=[]), infra={"lang": "Python 3.12", "db": "PostgreSQL 16", "host": "AWS"}, snap=snap)
    return None if code == 0 and "食い違い: 0 件" in out else f"exit={code}: {out}"


def case_snapshot_into_docs(e, fx):
    canon = canon_copy(e, fx)
    out = canon / "docs" / "v1" / "intake"
    code, text = e.run("snapshot", str(canon), "pr:7", str(out))
    if code != 2 or out.exists():
        return f"exit={code}・作った={out.exists()}: {text}"
    return None if "正本の中に置かない" in text else text


def case_snapshot_nonempty(e, fx):
    out = e.fresh("snap")
    write(out / "old.txt", "前の取り込み\n")
    code, text = e.run("snapshot", str(fx["canon"]), "pr:7", str(out))
    if code != 2 or (out / "app").exists():
        return f"exit={code}: {text}"
    return None if "空でない" in text else text


def case_snapshot_bad_source(e, fx):
    for source in ("pr:abc", "branch:-x", "zip:a", "pr:"):
        code, text = e.run("snapshot", str(fx["canon"]), source, str(e.fresh("snap")))
        if code != 2:
            return f"{source}: exit={code}: {text}"
    return None


def case_rows_good(e, fx):
    code, out, before, after, added, target = rows_case(e, fx, GOOD)
    if code != 3:
        return f"exit={code}（期待 3）: {out}"
    if len(added) != 1:
        return f"足した行が {len(added)}: {after}"
    row = added[0]
    expect = {"No": "Q-R-005", "回答": "未回答", "反映先": "—", "状態": "確認中", "推奨": "B",
              "選択肢": "A: 5000 円以上 / B: 10000 円以上"}
    for k, v in expect.items():
        if row[k] != v:
            return f"{k} が {row[k]!r}（期待 {v!r}）"
    if not row["起票元"].startswith("要求確定（取り込み・業務ルール。PR #7（") or not row["起票元"].endswith("））"):
        return f"起票元が {row['起票元']!r}"
    if "（コードではこうなっていた: 5000 円以上で 5% 割引していた。app/main.py:5）" not in row["質問"]:
        return f"質問が {row['質問']!r}"
    rc, text = qa_check(e, target)
    if rc != 0:
        return f"check-qa-csv.py が通らない: {text}"
    for needle in ("食い違い: 2 件", "持ち込まれたコードは AWS を前提にしている（boto3: app/main.py:1）",
                   "正本 shared/decision_table.csv「ゴールド,10000 円以上」"):
        if needle not in out:
            return f"出力に {needle!r} が無い: {out}"
    return None


def case_rows_control(e, fx):
    """陽性対照の相手: 基盤要件がコードと同じ種類で、スキルの食い違いも無ければ 0 件。ディレクトリの写しの node_modules も照らさない。"""
    snap = snap_of(e, fx, f"dir:{fx['proto']}")
    code, out, *_ = rows_case(e, fx, variant(findings=[]), infra={"lang": "Python 3.12", "db": "PostgreSQL 16", "host": "AWS（東京）"}, snap=snap)
    if code != 0 or "食い違い: 0 件" not in out:
        return f"exit={code}（期待 0）: {out}"
    return None


def case_rows_db(e, fx):
    code, out, *_ = rows_case(e, fx, variant(findings=[]), infra={"lang": "Python 3.12", "db": "MySQL 8", "host": "AWS"})
    return None if code == 3 and "基盤要件のDBMS: 正本は「MySQL 8」" in out and "PostgreSQL を前提" in out else f"exit={code}: {out}"


def case_rows_language(e, fx):
    code, out, *_ = rows_case(e, fx, variant(findings=[]), infra={"lang": "Ruby 3.3", "db": "PostgreSQL 16", "host": "AWS"})
    return None if code == 3 and "基盤要件の言語: 正本は「Ruby 3.3」" in out and "Python で書かれている" in out else f"exit={code}: {out}"


def case_rows_unreadable_value(e, fx):
    code, out, *_ = rows_case(e, fx, variant(findings=[]), infra={"lang": "Python", "db": "PostgreSQL", "host": "自社のデータセンター"})
    return None if code == 0 and "「自社のデータセンター」から種類を読めない——照らしていない" in out else f"exit={code}: {out}"


def case_rows_answer(e, fx):
    for key in ("answer", "状態", "反映先"):
        code, out, before, after, *_ = rows_case(e, fx, variant(**{f"c_{key}": "B"}))
        if code != 1 or before != after or "書けない" not in out:
            return f"{key}: exit={code}・書いた={before != after}: {out}"
    return None


def case_rows_bad_code(e, fx):
    for loc, needle in (({"path": "app/none.py", "line": 1}, "スナップショットに無いファイル"),
                        ({"path": "app/main.py", "line": 99}, "は 7 行しかない"),
                        ({"path": "../canon/docs/v1/shared/qa.csv", "line": 1}, "`..` を使わない")):
        code, out, before, after, *_ = rows_case(e, fx, variant(c_code=[loc]))
        if code != 1 or before != after or needle not in out:
            return f"{loc}: exit={code}: {out}"
    code, out, *_ = rows_case(e, fx, variant(c_code=[]))
    return None if code == 1 and "1 つも無い" in out else f"code が空: exit={code}: {out}"


def case_rows_symlink_dir(e, fx):
    src = e.fresh("src")
    outside = e.fresh("outside")
    write(outside / "s.txt", "a\nb\nc\n")
    write(src / "app" / "main.py", MAIN_PY)
    snap = e.fresh("snap")
    code, text = e.run("snapshot", str(fx["canon"]), f"dir:{src}", str(snap))
    if code != 0:
        return f"snapshot exit={code}: {text}"
    # snapshot はシンボリックリンクを写さないので、写した後に手で置く（写した先を後から書き換えられた形）
    os.symlink(outside, snap / "linkdir")
    code, out, before, after, *_ = rows_case(e, fx, variant(c_code=[{"path": "linkdir/s.txt", "line": 2}], findings=[]), snap=snap)
    return None if code == 1 and before == after and "スナップショットの外を指す" in out else f"exit={code}: {out}"


def case_rows_language_majority(e, fx):
    """決定は Python・コードは TypeScript が多数で、補助の .py が 1 本だけ——言語の食い違いを出す。"""
    src = e.fresh("src")
    write(src / "app" / "main.py", MAIN_PY)
    for i in range(3):
        write(src / "web" / f"page{i}.ts", "export const x = 1;\n")
    snap = e.fresh("snap")
    code, text = e.run("snapshot", str(fx["canon"]), f"dir:{src}", str(snap))
    if code != 0:
        return f"snapshot exit={code}: {text}"
    code, out, *_ = rows_case(e, fx, variant(findings=[]), infra={"lang": "Python 3.12", "db": "PostgreSQL 16", "host": "AWS"}, snap=snap)
    return None if code == 3 and "持ち込まれたコードは TypeScript で書かれている" in out and "Python で書かれている" not in out else f"exit={code}: {out}"


def case_rows_bad_finding(e, fx):
    code, out, before, after, *_ = rows_case(e, fx, variant(f_canon_quote="ゴールド,3000 円以上"))
    if code != 1 or before != after or "`canon_quote` が shared/decision_table.csv に無い" not in out:
        return f"引用: exit={code}: {out}"
    code, out, *_ = rows_case(e, fx, variant(f_canon="shared/none.csv"))
    return None if code == 1 and "正本（重ね合わせた全体）に無いファイル" in out else f"ファイル: exit={code}: {out}"


def case_rows_bad_option(e, fx):
    code, out, before, after, *_ = rows_case(e, fx, variant(c_options=["5000 円 / 以上", "10000 円以上"]))
    return None if code == 1 and before == after and "` / ` を含めない" in out else f"exit={code}: {out}"


def case_rows_duplicate(e, fx):
    code, out, *_ = rows_case(e, fx, variant(c_question="既存の質問ですか？"))
    return None if code == 1 and "同じ質問が既にある" in out else f"exit={code}: {out}"


def case_rows_rerun(e, fx):
    """同じ候補の JSON で 2 回走らせる——2 回目は「同じ質問が既にある」の 1 で、表を変えない（#1005）。"""
    code, out, _, after, added, target = rows_case(e, fx, variant(findings=[]))
    if code != 3 or len(added) != 1:
        return f"1 回目: exit={code}・足した={len(added)}: {out}"
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(variant(findings=[]), ensure_ascii=False), encoding="utf-8")
    canon = target.parents[3]
    code2, out2 = e.run("rows", str(canon), str(path), str(snap_of(e, fx)))
    again = target.read_text(encoding="utf-8")
    if code2 != 1 or "同じ質問が既にある" not in out2 or again != after:
        return f"2 回目: exit={code2}（期待 1）・表が{'変わらない' if again == after else '変わった'}: {out2}"
    return None


def case_rows_rerun_note_in_behavior(e, fx):
    """`code_behavior` が添え書きの頭を含む候補で 2 回走らせる——2 回目は 1 で、表を変えない（#1005 の /code-review CR1-2）。"""
    data = variant(findings=[], c_code_behavior="「（コードではこうなっていた: X）」と画面に出していた")
    code, out, _, after, added, target = rows_case(e, fx, data)
    if code != 3 or len(added) != 1:
        return f"1 回目: exit={code}・足した={len(added)}: {out}"
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code2, out2 = e.run("rows", str(target.parents[3]), str(path), str(snap_of(e, fx)))
    if code2 != 1 or "同じ質問が既にある" not in out2 or target.read_text(encoding="utf-8") != after:
        return f"2 回目: exit={code2}（期待 1）: {out2}"
    return None


def case_rows_empty_keeps_bytes(e, fx):
    """候補が 0 件なら表を書かない——末尾に改行の無い CRLF の表の最後の行のバイトも変えない（#1005 の /code-review CR1-4）。"""
    canon = canon_copy(e, fx)
    target = canon / "docs" / "v1" / "shared" / "qa.csv"
    body = ("\ufeff" + QA_V1.replace("\n", "\r\n")).encode("utf-8")[:-2]
    target.write_bytes(body)
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps({"candidates": [], "findings": []}), encoding="utf-8")
    code, out = e.run("rows", str(canon), str(path), str(snap_of(e, fx)))
    if code not in (0, 3) or target.read_bytes() != body or "書いていない" not in out:
        return f"exit={code}・表が{'変わらない' if target.read_bytes() == body else '変わった'}: {out}"
    return None


def case_rows_rerun_note_then_edited(e, fx):
    """1 回目の `code_behavior` が添え書きの頭を含み、2 回目に `code_behavior` を直して当て直す——1 で、表を変えない（#1005 の /code-review CR2-1）。"""
    first = variant(findings=[], c_code_behavior="「（コードではこうなっていた: X）」と画面に出していた")
    code, out, _, after, added, target = rows_case(e, fx, first)
    if code != 3 or len(added) != 1:
        return f"1 回目: exit={code}・足した={len(added)}: {out}"
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(variant(findings=[]), ensure_ascii=False), encoding="utf-8")
    code2, out2 = e.run("rows", str(target.parents[3]), str(path), str(snap_of(e, fx)))
    if code2 != 1 or "同じ質問が既にある" not in out2 or target.read_text(encoding="utf-8") != after:
        return f"2 回目: exit={code2}（期待 1）: {out2}"
    return None


def case_rows_rerun_edited(e, fx):
    """前の版に取り込んだ行（添え書きつき）があり、`code_behavior` と該当箇所を直した同じ質問を v2 で当て直す——1 で、何も書かない（#1005）。"""
    old = "Q-R-005,要求確定（取り込み・業務ルール。PR #7（abc1234））,ゴールド会員の割引は、いくら以上の注文から付けますか？（コードではこうなっていた: 古い説明。app/main.py:4）," \
          "A: 5000 円以上 / B: 10000 円以上,B,理由,未回答,—,確認中,\n"
    canon = canon_copy(e, fx, v2=HEADER + "Q-R-006,要求確定,v2 の質問ですか？,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n")
    write(canon / "docs" / "v1" / "shared" / "qa.csv", QA_V1 + old)
    target = canon / "docs" / "v2" / "shared" / "qa.csv"
    before = target.read_text(encoding="utf-8")
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(variant(findings=[]), ensure_ascii=False), encoding="utf-8")
    code, out = e.run("rows", str(canon), str(path), str(snap_of(e, fx)))
    if code != 1 or "同じ質問が既にある" not in out or target.read_text(encoding="utf-8") != before:
        return f"exit={code}（期待 1）: {out}"
    return None


def case_rows_bom_crlf(e, fx):
    """既にある表の BOM と改行を保つ（Excel が書く BOM・CRLF ほか）。既にある行のバイトはそのまま、足した行も同じ改行（#1005）。"""
    forms = {"BOM・CRLF": ("\ufeff", "\r\n", True), "CRLF": ("", "\r\n", True), "BOM・LF": ("\ufeff", "\n", True),
             "CRLF・末尾の改行なし": ("\ufeff", "\r\n", False)}
    for name, (bom, eol, tail) in forms.items():
        canon = canon_copy(e, fx)
        target = canon / "docs" / "v1" / "shared" / "qa.csv"
        body = (bom + QA_V1.replace("\n", eol)).encode("utf-8")
        if not tail:
            body = body[: -len(eol.encode())]
        target.write_bytes(body)
        path = e.fresh("c").with_suffix(".json")
        path.write_text(json.dumps(variant(findings=[]), ensure_ascii=False), encoding="utf-8")
        code, out = e.run("rows", str(canon), str(path), str(snap_of(e, fx)))
        if code != 3:
            return f"{name}: exit={code}（期待 3）: {out}"
        after = target.read_bytes()
        if not after.startswith(body):
            return f"{name}: 既にある行のバイトが変わった: {after[:80]!r}"
        added = after[len(body):].decode("utf-8")
        expect_head = "" if tail else eol
        if not added.startswith(expect_head + "Q-R-005,") or not added.endswith(eol) or added.replace(eol, "").count("\n") or \
                (eol == "\n" and "\r" in added):
            return f"{name}: 足した行の改行が違う: {added!r}"
        rc, text = qa_check(e, target)
        if rc != 0:
            return f"{name}: check-qa-csv.py が通らない: {text}"
    return None


def case_rows_duplicate_in_json(e, fx):
    """同じ JSON の中の 2 候補が同じ質問——1 で何も書かない。"""
    data = variant(findings=[])
    data["candidates"].append(dict(data["candidates"][0], code_behavior="別の説明"))
    code, out, before, after, *_ = rows_case(e, fx, data)
    return None if code == 1 and before == after and "candidates[1]: 同じ質問が既にある" in out else f"exit={code}: {out}"


def case_rows_dry(e, fx):
    code, out, before, after, *_ = rows_case(e, fx, GOOD, dry=True)
    return None if code == 3 and before == after and "書いていない（--dry-run）" in out and "Q-R-005" in out else f"exit={code}: {out}"


def case_rows_v2(e, fx):
    code, out, before, after, added, target = rows_case(
        e, fx, variant(findings=[]), v2=HEADER + "Q-R-002,要求確定,v2 の質問ですか？,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n")
    if code != 3 or [r["No"] for r in added] != ["Q-R-005"]:
        return f"exit={code}・足した={[r['No'] for r in added]}: {out}"
    return None if qa_check(e, target)[0] == 0 else "check-qa-csv.py が通らない"


def case_rows_broken_table(e, fx):
    canon = canon_copy(e, fx)
    write(canon / "docs" / "v1" / "shared" / "qa.csv", HEADER + "Q-R-001,要求確定,壊れた行,A のみ,A,理由,未回答,—,確認中,\n")
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(GOOD, ensure_ascii=False), encoding="utf-8")
    code, out = e.run("rows", str(canon), str(path), str(snap_of(e, fx)))
    # 壊れた表は版の重ね合わせ（merge-versions.py）か、作業中の版の表の検査のどちらかが止める——どちらでも 2 で何も書かない
    return None if code == 2 and "選択肢が 2 つ未満" in out and "何も書いていない" in out else f"exit={code}: {out}"


def case_rows_not_snapshot(e, fx):
    code, out, *_ = rows_case(e, fx, GOOD, snap=fx["proto"])
    return None if code == 2 and "スナップショットでない" in out else f"exit={code}: {out}"


def case_rows_formal(e, fx):
    code, out, before, after, added, target = rows_case(e, fx, formal())
    if code != 3 or len(added) != 1:
        return f"exit={code}・足した行 {len(added)}: {out}"
    row = added[0]
    if not row["起票元"].startswith("要求確定（取り込み・形式検査の対象。PR #7（") or (row["回答"], row["反映先"], row["状態"]) != ("未回答", "—", "確認中"):
        return f"行が {row}"
    for needle in ("（コードではこうなっていた: 区分を読んでから", "。`app/main.py::discount`:4。対象の種類: 並行・リトライ・取り消し。",
                   "壊れたときの害: 降格した会員に割引が付く。既存のテスト: 届かない（並行の試験が無い））"):
        if needle not in row["質問"]:
            return f"質問に {needle!r} が無い: {row['質問']!r}"
    rc, text = qa_check(e, target)
    return None if rc == 0 else f"check-qa-csv.py が通らない: {text}"


def case_rows_formal_missing(e, fx):
    for change, needle in (({"harm": None}, "鍵が足りない: harm"), ({"tests": None}, "鍵が足りない: tests"), ({"aspect": None}, "鍵が足りない: aspect"),
                           ({"aspect": "画面"}, "`aspect` が"), ({"code": [{"path": "app/main.py", "line": 4}]}, "`function` の 3 つの鍵で書く")):
        code, out, before, after, *_ = rows_case(e, fx, formal(**change))
        if code != 1 or before != after or needle not in out:
            return f"{change}: exit={code}・書いた={before != after}: {out}"
    return None


def case_rows_formal_bad_function(e, fx):
    for loc in ({"path": "app/main.py", "line": 4, "function": "dis count"}, {"path": "./app/main.py", "line": 4, "function": "discount"}):
        code, out, before, after, *_ = rows_case(e, fx, formal(code=[loc]))
        if code != 1 or before != after or "`実装の対応` に書けない形" not in out:
            return f"{loc}: exit={code}: {out}"
    return None


def case_rows_formal_colon_path(e, fx):
    # パスに `::` を含むファイルは parse_mapping が通しても、`実装の対応` を読むときに境を誤る（2 パス目の Verifier R2-1）
    snap = snap_of(e, fx)
    write(snap / "app" / "a::b.py", "def f():\n    return 1\n")
    code, out, before, after, *_ = rows_case(e, fx, formal(code=[{"path": "app/a::b.py", "line": 1, "function": "f"}]), snap=snap)
    if code != 1 or before != after or "`実装の対応` に書けない形" not in out:
        return f"exit={code}: {out}"
    # 陽性対照: 関数の `::` は書ける
    code, out, *_ = rows_case(e, fx, formal(code=[{"path": "app/main.py", "line": 4, "function": "Mod::discount"}]))
    return None if code == 3 else f"関数の `::`: exit={code}: {out}"


def case_rows_formal_dir(e, fx):
    snap = snap_of(e, fx, f"dir:{fx['proto']}")
    code, out, before, after, *_ = rows_case(e, fx, formal(), snap=snap)
    if code != 1 or before != after or "コミットの無い取り込む元" not in out:
        return f"exit={code}: {out}"
    # 陽性対照: 同じ候補をブランチから写せば足せる
    code, out, *_ = rows_case(e, fx, formal(), source="branch:origin/feature/x")
    return None if code == 3 else f"ブランチから: exit={code}: {out}"


def case_rows_formal_backtick(e, fx):
    for key in ("question", "code_behavior", "harm", "tests"):
        code, out, before, after, *_ = rows_case(e, fx, formal(**{key: FORMAL[key] + "`app/x.py::f`:1"}))
        if code != 1 or before != after or f"形式検査の対象の `{key}` にバッククォートを入れない" not in out:
            return f"{key}: exit={code}: {out}"
    return None


def case_rows_formal_empty(e, fx):
    for key, value in (("harm", ""), ("tests", "  "), ("harm", "1 行目\n2 行目"), ("tests", 3)):
        code, out, before, after, *_ = rows_case(e, fx, formal(**{key: value}))
        if code != 1 or before != after or f"`{key}` が空か文字列でない" not in out and f"`{key}` に改行を入れない" not in out:
            return f"{key}={value!r}: exit={code}: {out}"
    return None


def case_rows_formal_keys_on_other(e, fx):
    code, out, before, after, *_ = rows_case(e, fx, variant(c_harm="害"))
    return None if code == 1 and before == after and "知らない鍵: harm" in out else f"exit={code}: {out}"


def formal_canon(e, fx, states: dict[str, str], edits: dict[int, dict[str, str]] | None = None,
                 aspects: dict[int, str] | None = None, canon: Path | None = None) -> tuple[Path, list[dict[str, str]]]:
    """形式検査の対象の行を 3 つ足した正本を作り、行ごとに状態を差し替える（キーは足した順の番号 0・1・2）。`edits` は足した順の番号ごとに列を書き換え、`aspects` は候補の対象の種類を変える。"""
    canon = canon or canon_copy(e, fx)
    snap = snap_of(e, fx)
    data = {"candidates": [dict(FORMAL, question=f"{FORMAL['question']}{i}", aspect=(aspects or {}).get(i, FORMAL["aspect"])) for i in range(3)], "findings": []}
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code, out = e.run("rows", str(canon), str(path), str(snap))
    if code not in (0, 3):
        raise RuntimeError(f"試料の rows が失敗した: {out}")
    target = canon / "docs" / "v1" / "shared" / "qa.csv"
    rows_ = list(csv.DictReader(io.StringIO(target.read_text(encoding="utf-8"))))
    added = [r for r in rows_ if "形式検査の対象" in r["起票元"]]
    for i, state in states.items():
        added[int(i)]["状態"] = state
        if state in ("反映済み", "暫定反映"):
            added[int(i)]["回答"], added[int(i)]["反映先"] = "A（業務部が回答）", "requirements/rules.md"
    for i, change in (edits or {}).items():
        added[i].update(change)
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows_[0].keys()), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows_)
    target.write_text(buffer.getvalue(), encoding="utf-8")
    return canon, added


def case_targets(e, fx):
    canon, added = formal_canon(e, fx, {"0": "反映済み", "1": "暫定反映"})
    code, out = e.run("targets", str(canon))
    if code != 0:
        return f"exit={code}: {out}"
    no = [r["No"] for r in added]
    for needle in (f"{no[0]}: 組んでよい（反映済み。", f"{no[1]}: 組まない（暫定反映", f"{no[2]}: 組まない（確認中", "組んでよい対象: 1 件",
                   "実装の対応に書ける関数: `app/main.py::discount`"):
        if needle not in out:
            return f"出力に {needle!r} が無い: {out}"
    if "Q-R-004" in out:
        return f"形式検査の対象でない行を出した: {out}"
    sha = re.search(r"対応を確かめたコミットに書く: ([0-9a-f]+)", out)
    if not sha or len(sha.group(1)) != 40:
        return f"出所のコミットを全桁で出していない: {out}"
    if f"branch:{sha.group(1)}" not in out:
        return f"写すコマンドが無い: {out}"
    return None


def case_targets_broken(e, fx):
    canon, added = formal_canon(e, fx, {"2": "反映済み"}, {0: {"質問": FORMAL["question"] + "0（コードではこうなっていた: x。app/main.py:4）"},
                                            1: {"起票元": "要求確定（取り込み・形式検査の対象。ディレクトリ proto）"},
                                            2: {"質問": FORMAL["question"] + "2（コードではこうなっていた: x。`./app/main.py::discount`:4）"}})
    first, second = added[0], added[1]
    code, out = e.run("targets", str(canon))
    if code != 1:
        return f"exit={code}（期待 1）: {out}"
    for needle in (f"{first['No']}: 形式検査の対象の行の形が崩れている（質問の文に該当箇所", f"{second['No']}: 形式検査の対象の行の形が崩れている（出所にコミットが無い）",
                   f"{added[2]['No']}: 形式検査の対象の行の形が崩れている（`実装の対応` に書けない該当箇所: `./app/main.py::discount`）"):
        if needle not in out:
            return f"出力に {needle!r} が無い: {out}"
    return None


def case_targets_checker(e, fx):
    """対象の種類と検査器を出し、TLC の対象にだけ 2 行を案内する。対象の種類が読めない行は崩れた行。写すコマンドは空白のあるパスでもそのまま走る。"""
    spaced = e.work / f"canon with space-{e.n}"
    shutil.copytree(fx["canon"], spaced, symlinks=True)
    canon, added = formal_canon(e, fx, {"0": "反映済み", "2": "反映済み"}, {1: {"質問": FORMAL["question"] + "1（コードではこうなっていた: x。`app/main.py::discount`:4。壊れたときの害: y。既存のテスト: z）"}},
                                aspects={0: "認可の判定"}, canon=spaced)
    code, out = e.run("targets", str(canon))
    no = [r["No"] for r in added]
    if code != 1:
        return f"exit={code}（期待 1）: {out}"
    alloy = out.split(f"{no[0]}: ", 1)[1].split("\nQ-", 1)[0]
    for needle in ("対象の種類: 認可の判定（検査器: Alloy）", "Alloy の対象なので、記録に `実装の対応`・`対応を確かめたコミット` を書かない"):
        if needle not in alloy:
            return f"Alloy の行に {needle!r} が無い: {alloy}"
    if "対応を確かめたコミットに書く" in alloy or "実装の対応に書ける関数" in alloy:
        return f"Alloy の対象に 2 行を案内した: {alloy}"
    if f"{no[1]}: 形式検査の対象の行の形が崩れている（質問の文の対象の種類が読めない）" not in out:
        return f"対象の種類の読めない行を名指していない: {out}"
    tlc = out.split(f"{no[2]}: ", 1)[1]
    if "対象の種類: 並行・リトライ・取り消し（検査器: TLC）" not in tlc or "対応を確かめたコミットに書く: " not in tlc:
        return f"TLC の行が {tlc}"
    line = next(l for l in out.splitlines() if l.strip().startswith("写す: "))
    argv = shlex.split(line.strip()[len("写す: "):].split(" <", 1)[0]) + [str(e.fresh("copied"))]
    argv[0] = sys.executable
    proc = subprocess.run(argv, capture_output=True, text=True, env=e.env, cwd=e.work)
    return None if proc.returncode == 0 else f"写すコマンドが走らない: {argv}: {proc.stdout}{proc.stderr}"


def case_targets_none(e, fx):
    code, out = e.run("targets", str(canon_copy(e, fx)))
    return None if code == 0 and "形式検査の対象の取り込みの行は無い" in out else f"exit={code}: {out}"


MODEL_TLA = "---- MODULE Discount ----\nVARIABLE x\nInit == x = 0\nApply == x' = 1\nNext == Apply\nSafe == x <= 1\n====\n"
MODEL_CFG = "INIT Init\nNEXT Next\nINVARIANT Safe\n"


def case_formal_end_to_end(e, fx):
    """取り込み → 回答を反映 → targets → 記録 → formal-baseline.py check → formal-sync.py drift（#1900 の受入基準 3〜5）。正本と実装が同じリポジトリの形。"""
    repo = e.fresh("system")
    write(repo / ".gitignore", "build/\n")
    write(repo / "app" / "main.py", MAIN_PY)
    write(repo / "docs" / "v1" / "shared" / "qa.csv", QA_V1)
    e.git(repo.parent, "init", "-q", str(repo))
    e.git(repo, "add", "-A")
    e.git(repo, "commit", "-qm", "system")
    head = e.git(repo, "rev-parse", "HEAD").strip()
    snap = repo / "build" / "intake" / "main"
    code, out = e.run("snapshot", str(repo), "branch:main", str(snap))
    if code != 0:
        return f"snapshot: exit={code}: {out}"
    path = e.fresh("c").with_suffix(".json")
    path.write_text(json.dumps(formal(), ensure_ascii=False), encoding="utf-8")
    code, out = e.run("rows", str(repo), str(path), str(snap))
    if code != 0:
        return f"rows: exit={code}: {out}"
    qa_path = repo / "docs" / "v1" / "shared" / "qa.csv"
    rows_ = list(csv.DictReader(io.StringIO(qa_path.read_text(encoding="utf-8"))))
    rows_[-1].update({"回答": "A（業務部が回答）", "反映先": "requirements/rules.md", "状態": "反映済み"})
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows_[0].keys()), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows_)
    qa_path.write_text(buffer.getvalue(), encoding="utf-8")
    code, out = e.run("targets", str(repo))
    m = re.search(r"対応を確かめたコミットに書く: ([0-9a-f]+)", out)
    f = re.search(r"実装の対応に書ける関数: `([^`]+)`", out)
    if code != 0 or "組んでよい（反映済み" not in out or not m or not f:
        return f"targets: exit={code}: {out}"
    if m.group(1) != head:
        return f"出所のコミットが {m.group(1)}（期待 {head}）"
    model = repo / "docs" / "v1" / "spec" / "formal" / "discount"
    records = {"対象": "`requirements/rules.md:1` の割引の計算（取り込みの " + rows_[-1]["No"] + "）", "検査器": "TLC 2.19", "構成の大きさ": "会員 1",
               "結果": "反例なし", "性質": "`Safe` `requirements/rules.md:1` 割引は 1 回までしか効かない",  # 性質と根拠の行（#1949）
               "陽性対照": "Safe を x <= 0 にすると反例", "置いた前提": "なし", "前回のモデル": "無かった",
               "モデルのファイル": "`Discount.tla`・`Discount.cfg`", "実装の対応": f"`Apply` → `{f.group(1)}`", "対応を確かめたコミット": m.group(1),
               "残した回": "v1・2026-12-10・`モデルの保存`（回 1）"}
    write(model / "README.md", "# discount\n\n| 項目 | 記録 |\n| --- | --- |\n" + "".join(f"| {k} | {v} |\n" for k, v in records.items()))
    rules = repo / "docs" / "v1" / "requirements" / "rules.md"
    if not rules.exists():
        write(rules, "# 割引\n\n割引は 1 回までしか効かない。\n")
    write(model / "Discount.tla", MODEL_TLA)
    write(model / "Discount.cfg", MODEL_CFG)
    proc = subprocess.run([sys.executable, "-I", str(e.scripts / "formal-baseline.py"), "check", str(model)], capture_output=True, text=True, env=e.env, cwd=repo)
    if proc.returncode != 0:
        return f"formal-baseline.py check: exit={proc.returncode}: {proc.stdout}{proc.stderr}"
    e.git(repo, "add", "-A")
    e.git(repo, "commit", "-qm", "model")
    sync = [sys.executable, "-I", str(e.work / "dev-loop-scripts" / "formal-sync.py"), "drift", "--spec-loop", str(e.scripts.parent)]
    proc = subprocess.run(sync, capture_output=True, text=True, env=e.env, cwd=repo)
    if proc.returncode != 0 or "ずれなし: discount" not in proc.stdout:
        return f"drift（変えていない）: exit={proc.returncode}: {proc.stdout}{proc.stderr}"
    # 対照: 対応の外のファイルを変えても、ずれの候補にならない
    write(repo / "app" / "other.py", "X = 1\n")
    e.git(repo, "add", "-A")
    e.git(repo, "commit", "-qm", "other")
    proc = subprocess.run(sync, capture_output=True, text=True, env=e.env, cwd=repo)
    if proc.returncode != 0 or "ずれなし: discount" not in proc.stdout:
        return f"drift（対応の外を変えた）: exit={proc.returncode}: {proc.stdout}{proc.stderr}"
    write(repo / "app" / "main.py", MAIN_PY.replace("5000", "3000"))
    e.git(repo, "commit", "-qam", "hotfix")
    proc = subprocess.run(sync, capture_output=True, text=True, env=e.env, cwd=repo)
    if proc.returncode != 3 or "ずれの候補: discount" not in proc.stdout:
        return f"drift（変えた後）: exit={proc.returncode}: {proc.stdout}{proc.stderr}"
    return None


CASES = {f.__name__[5:]: f for f in [
    case_snapshot_pr, case_snapshot_branch, case_snapshot_dir, case_snapshot_build, case_snapshot_into_docs, case_snapshot_nonempty,
    case_snapshot_not_ignored, case_snapshot_remote_option, case_snapshot_refmap, case_snapshot_attributes, case_rows_symlink_dir,
    case_rows_language_majority, case_snapshot_crafted_tree, case_snapshot_dir_symlink, case_rows_language_equal,
    case_snapshot_bad_source, case_rows_good, case_rows_control, case_rows_db, case_rows_language, case_rows_unreadable_value,
    case_rows_answer, case_rows_bad_code, case_rows_bad_finding, case_rows_bad_option, case_rows_duplicate, case_rows_duplicate_in_json, case_rows_dry,
    case_rows_rerun, case_rows_rerun_edited, case_rows_rerun_note_in_behavior, case_rows_rerun_note_then_edited, case_rows_bom_crlf, case_rows_empty_keeps_bytes, case_rows_v2, case_rows_broken_table, case_rows_not_snapshot,
    case_rows_formal, case_rows_formal_missing, case_rows_formal_bad_function, case_rows_formal_colon_path, case_rows_formal_dir, case_rows_formal_backtick, case_rows_formal_empty, case_rows_formal_keys_on_other,
    case_targets, case_targets_broken, case_targets_checker, case_targets_none, case_formal_end_to_end,
]}

# (名前, 壊す箇所, 置き換え, 落ちるはずの試料)
MUTATIONS = [
    ("PR を正本のブランチにして取る", 'f"refs/pull/{ref}/head")', 'f"refs/pull/{ref}/head:refs/heads/pr-{ref}")', "snapshot_pr"),
    ("設定の refspec で参照を更新させる", '"--refmap=", ', "", "snapshot_refmap"),
    ("--remote の - を見ない", '    if remote.startswith("-"):', "    if False:", "snapshot_remote_option"),
    ("build/ が外されているかを見ない", "        if ignored.returncode != 0:", "        if False:", "snapshot_not_ignored"),
    ("シンボリックリンクも写す", 'if kind != "blob" or mode == "120000" or', 'if kind != "blob" or', "snapshot_attributes"),
    ("git archive で写す", "            skipped = extract_tree(root, meta[\"commit\"], out)",
     "            import tarfile; tarfile.open(fileobj=io.BytesIO(git(root, \"archive\", \"--format=tar\", meta[\"commit\"], binary=True).stdout)).extractall(out, filter=\"tar\")",
     "snapshot_attributes"),
    ("途中のシンボリックリンクを見ない", "        if not inside(path.resolve(), snap.resolve()):", "        if False:", "rows_symlink_dir"),
    ("言語は決定の言語が 1 本も無いときだけ", "if ext != mine[0] and found and len(found) > own:", "if ext != mine[0] and found and own == 0:", "rows_language_majority"),
    ("同じ数の言語も食い違いにする", "if ext != mine[0] and found and len(found) > own:", "if ext != mine[0] and found and len(found) >= own:", "rows_language_equal"),
    ("木の .git も写す", '    return ".git" in folded or (bool(folded) and folded[0] == SOURCE_FILE.casefold())',
     '    return bool(folded) and folded[0] == SOURCE_FILE.casefold()', "snapshot_crafted_tree"),
    ("根の出所の印の名前も写す", '    return ".git" in folded or (bool(folded) and folded[0] == SOURCE_FILE.casefold())',
     '    return ".git" in folded', "snapshot_crafted_tree"),
    ("大文字小文字だけ違う名前も写す", "        if key in seen_files or key in seen_dirs or prefixes & seen_files:", "        if False:", "snapshot_crafted_tree"),
    ("ディレクトリのシンボリックリンクも写す", "            if (Path(directory) / name).is_symlink() or unsafe_name(rel.parts):",
     "            if unsafe_name(rel.parts):", "snapshot_dir_symlink"),
    ("ディレクトリの .git も写す", " or unsafe_name(rel.parts):", ":", "snapshot_dir"),
    ("正本の中にも写す", "        if not inside(out, root / BUILD):\n            raise Stop(", "        if False:\n            raise Stop(", "snapshot_into_docs"),
    ("build/ の下も断る", "        if not inside(out, root / BUILD):\n            raise Stop(", "        if True:\n            raise Stop(", "snapshot_build"),
    ("空でなくても写す", "if out.exists() and (not out.is_dir() or any(out.iterdir())):", "if False:", "snapshot_nonempty"),
    ("行を反映済みにする", '"状態": PENDING', '"状態": "反映済み"', "rows_good"),
    ("推奨を回答に写す", '"回答": qa.NO_ANSWER', '"回答": recommend', "rows_good"),
    ("回答の鍵を黙って受ける", "    confirming = sorted(k for k in obj if k in CONFIRMING)", "    confirming = []", "rows_answer"),
    ("質問に該当箇所を足さない", '"質問": f"{question}（コードではこうなっていた: {behavior}。{\'、\'.join(places)}{note}）"', '"質問": question', "rows_good"),
    ("無いファイルを見ない", "        if path.is_symlink() or not path.is_file():", "        if False:", "rows_bad_code"),
    ("行の範囲を見ない", "        if line > len(lines):", "        if False:", "rows_bad_code"),
    ("起票元に取り込みと書かない", 'f"{SOURCE_NAME}（取り込み・{kind}。{label}）"', "SOURCE_NAME", "rows_good"),
    ("ほかの印の番号も数える", 'if m and m["mark"] == MARK:', "if m:", "rows_good"),
    ("作業中の版だけ数える", "    for _, root in versions:", "    for _, root in versions[-1:]:", "rows_v2"),
    ("--dry-run でも書く", "    if dry_run:", "    if False:", "rows_dry"),
    ("引用を確かめない", "    elif quote and squash(quote) not in squash(canon[path].decode(\"utf-8\", \"replace\")):", "    elif False:", "rows_bad_finding"),
    ("正本に無いファイルを見ない", "    if not isinstance(path, str) or path not in canon:", "    if False:", "rows_bad_finding"),
    ("選択肢の区切りを見ない", ' or qa.OPTION_SEPARATOR in option:', ":", "rows_bad_option"),
    ("重複を見ない", "                if already_asked(c[\"question\"], asked):", "                if False:", "rows_duplicate"),
    ("決定と同じ種類も食い違いにする", "            if name == mine[0]:\n                continue\n", "", "rows_control"),
    ("決定の値を読まずに AWS とする", "mine = [name for name, word, _ in families if word.search(value)]", "mine = [families[0][0]]", "rows_good"),
    ("node_modules も照らす", 'if d not in SKIP_DIRS and not d.startswith(".")', 'if not d.startswith(".")', "rows_control"),
    ("言語を照らさない", "            own = sum(1 for rel in files if rel.suffix in mine[0])", "            own = 10 ** 9", "rows_language"),
    ("食い違いがあっても 0", "    return (3 if findings else 0), report", "    return 0, report", "rows_db"),
    ("DBMS の目印を持たない", '         re.compile(r"\\bpsycopg2?\\b|\\basyncpg\\b|', '         re.compile(r"\\bnever-matches\\b|', "rows_db"),
    ("添え書きを外さずに照らす", '    return any(q == whole or (q.startswith(head) and q.endswith("）")) for q in existing)', '    return any(q == whole for q in existing)', "rows_rerun_edited"),
    ("添え書きの頭で前方一致しない（rfind で切る前の形）", "    return any(q == whole or (q.startswith(head) and q.endswith(\"）\")) for q in existing)", "    return any((q[:q.rfind(\"（コードではこうなっていた: \")] if q.rfind(\"（コードではこうなっていた: \") > 0 else q) == whole for q in existing)", "rows_rerun_note_then_edited"),
    ("BOM を落として読む", '        existing = target.read_bytes().decode("utf-8")', '        existing = target.read_bytes().decode("utf-8-sig")', "rows_bom_crlf"),
    ("改行を揃えて読む", '        existing = target.read_bytes().decode("utf-8")', '        existing = target.read_text(encoding="utf-8")', "rows_bom_crlf"),
    ("足した行を LF で書く", '    eol = "\\r\\n" if existing.split("\\n", 1)[0].endswith("\\r") else "\\n"', '    eol = "\\n"', "rows_bom_crlf"),
    ("末尾に改行の無い表に LF を足す", '    text = existing if existing.endswith("\\n") else existing + eol', '    text = existing if existing.endswith("\\n") else existing + "\\n"', "rows_bom_crlf"),
    ("足した行を同じ JSON の後の候補と照らさない", "                asked.append(squash(row[\"質問\"]))", "                pass", "rows_duplicate_in_json"),
    ("足す行が無くても書く", "    elif not new_rows:\n", "    elif False:\n", "rows_empty_keeps_bytes"),
    ("出所の印が無くても読む", '        raise Stop(f"{snap}: スナップショットでない（{SOURCE_FILE} が読めない——snapshot で作る）") from None', '        label = "?"', "rows_not_snapshot"),
    ("形式検査の対象の種類を見ない", "        if aspect not in FORMAL_ASPECTS:", "        if False:", "rows_formal_missing"),
    ("該当箇所に function を求めない", '    keys = FORMAL_CODE_KEYS if formal else {"path", "line"}', '    keys = {"path", "line"}', "rows_formal_missing"),
    ("関数の形を見ない", 'if not isinstance(function, str) or ":" in rel or fb.parse_mapping(f"`A` → `{rel}::{function}`") is None:', "if False:", "rows_formal_bad_function"),
    ("dir: からも起こす", '        if not meta.get("commit"):', "        if False:", "rows_formal_dir"),
    ("欄のバッククォートを見ない", '            if "`" in value:', "            if False:", "rows_formal_backtick"),
    ("害の欄だけバッククォートを見る", '        for key, value in (("question", question), ("code_behavior", behavior), ("harm", harm), ("tests", tests)):', '        for key, value in (("harm", harm),):', "rows_formal_backtick"),
    ("害を空でも通す", '        harm = text_field(c, "harm", where, problems)', '        harm = str(c["harm"])', "rows_formal_empty"),
    ("テストを空でも通す", '        tests = text_field(c, "tests", where, problems)', '        tests = str(c["tests"])', "rows_formal_empty"),
    ("パスの : を見ない", '            if not isinstance(function, str) or ":" in rel or fb.parse_mapping', '            if not isinstance(function, str) or fb.parse_mapping', "rows_formal_colon_path"),
    ("対象の種類が読めなくても組む", "        if not commit or not places or wrong or not checker:", '        checker = checker or "TLC"\n        if not commit or not places or wrong:', "targets_checker"),
    ("Alloy にも 2 行を案内する", '        if checker == "TLC":', "        if True:", "targets_checker"),
    ("写すコマンドを引用しない", '        report.append("  写す: " + shlex.join(', '        report.append("  写す: " + " ".join(', "targets_checker"),
    ("書けない該当箇所を見ない", '        wrong = [f"`{path}::{function}`" for path, function, _ in places if fb.parse_mapping(f"`A` → `{path}::{function}`") is None]', "        wrong = []", "targets_broken"),
    ("ほかの種類にも形式検査の鍵を許す", "    extra = FORMAL_KEYS if formal else set()", "    extra = FORMAL_KEYS", "rows_formal_keys_on_other"),
    ("質問に対象の種類と害を足さない", "{'、'.join(places)}{note}）\"", "{'、'.join(places)}）\"", "rows_formal"),
    ("該当箇所に関数を書かない", '            places.append(f"`{rel}::{function}`:{line}")', '            places.append(f"{rel}:{line}")', "rows_formal"),
    ("反映済みでなくても組んでよい", "        if state == READY:", "        if True:", "targets"),
    ("暫定反映も組んでよい", "        if state == READY:", '        if state in (READY, "暫定反映"):', "targets"),
    ("崩れた行を見ない", "        if not commit or not places or wrong or not checker:", "        if False:", "targets_broken"),
    ("出所のコミットを全桁に引かない", '        sha = full.stdout.strip() if full.returncode == 0 and full.stdout.strip() else short', "        sha = short", "targets"),
    ("形式検査の対象でない行も出す", '        if not m:\n            continue\n        number, state', '        if not m:\n            m = {"label": "x（abcdef0）"}\n        number, state', "targets"),
]


def docstring_rules() -> int:
    doc = ast.get_docstring(ast.parse(Path(__file__).read_text(encoding="utf-8"))) or ""
    block = doc.split("**守ること**", 1)[1].split("\n\n", 1)[1].split("\n\n", 1)[0]
    return sum(1 for line in block.splitlines() if line.startswith("- "))


def main() -> int:
    if shutil.which("git") is None:
        print("git が無い——判定していない", file=sys.stderr)
        return 2
    work = Path(tempfile.mkdtemp(prefix="test-intake-code-")).resolve()
    assert REAL_REPO not in work.parents
    real_state = subprocess.run(["git", "-C", str(REAL_REPO), "status", "--porcelain"], capture_output=True, text=True).stdout
    try:
        scripts = work / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(DEV_LOOP_SCRIPTS, work / "dev-loop-scripts", ignore=shutil.ignore_patterns("__pycache__"))
        e = Env(work, scripts)
        fx = build_fixtures(e)

        print("正しい本体")
        for name, case in CASES.items():
            try:
                problem = case(e, fx)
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
                    problem = CASES[target](e, fx)
                except Exception as ex:  # noqa: BLE001
                    problem = f"例外: {ex}"
            finally:
                (scripts / TARGET).write_text(pristine, encoding="utf-8")
            check(f"変異が素通りした: {name}（試料: {target}）", problem is not None)
        rules = docstring_rules()
        check("docstring の「守ること」の各行に変異がある（変異の数 ≥ 行の数）", len(MUTATIONS) >= rules, f"変異 {len(MUTATIONS)}・行 {rules}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    after = subprocess.run(["git", "-C", str(REAL_REPO), "status", "--porcelain"], capture_output=True, text=True).stdout
    check("このリポジトリの作業ツリーを変えていない", real_state == after)

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for line in failures:
            print(f"  - {line}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
