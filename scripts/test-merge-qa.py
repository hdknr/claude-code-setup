#!/usr/bin/env python3
"""merge-qa.py（#2089）の回帰テスト（変異テストを含む）。

本体は `plugins/spec-loop/scripts/merge-qa.py`。一時ディレクトリに本物の git リポジトリ（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）を作り、
**本物の `git merge` で 2 つの枝が同じ表に追記・書き換えをして衝突する**ところから、
`resolve`（衝突の後に解く）と `driver`（マージドライバとして呼び、衝突させない）が解くことを見る。
陽性対照: 何も設定しない `git merge` は同じ試料で衝突する（試料が衝突を作れていること）。
守ること（本体の docstring の「守ること」の行）: 片側だけの変更を採る・同じ変更を 1 つにする・別のセルはセルごとに合わせる・同じセルは衝突（1）・
開発の印の番号の取り合いだけ ours を振り直す・それ以外の印は衝突・消した行と変えた行は衝突・衝突なら書かない・変えない行は元のまま・
見出しが違う・衝突中でない・同じ番号が 2 度は 2・並びは番号の順（base が順なら）・BOM と CRLF を保つ。
変異: 本体の判定を壊した写しで、上の試料のどれかが赤になる。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "spec-loop" / "scripts"
FAILS: list[str] = []
HEADER = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
SOURCE = {"R": "要求確定", "S": "仕様レビュー", "F": "実現性・コスト", "D": "開発（#1）"}
QA = "docs/v1/shared/qa.csv"


def expect(ok: bool, what: str) -> None:
    if not ok:
        FAILS.append(what)
        print(f"NG: {what}")


def row(no: str, q: str = "質問", answer: str = "未回答", target: str = "—", state: str = "確認中", reason: str = "理由") -> str:
    mark = no.split("-")[1] if no.count("-") == 2 else "D"
    src = SOURCE[mark]
    return f"{no},{src},{q},A: はい / B: いいえ,A,{reason},{answer},{target},{state},\n"


def sh(args: list[str], env: dict[str, str], cwd: Path | None = None, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(args, env=env, cwd=cwd, capture_output=True, text=True, **kw)


class Repo:
    def __init__(self, base: Path, scripts: Path, driver: bool):
        self.root = base / "repo"
        self.root.mkdir()
        self.scripts = scripts
        self.env = dict(os.environ, HOME=str(base), GIT_CONFIG_GLOBAL=str(base / "gitconfig"), GIT_CONFIG_SYSTEM="/dev/null")
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            self.env.pop(k, None)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")
        if driver:
            self.write(".gitattributes", "docs/v*/shared/qa.csv merge=qa\n")
            self.git("config", "merge.qa.driver", f"{sys.executable} -I {scripts / 'merge-qa.py'} driver %O %A %B")

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        proc = sh(["git", "-C", str(self.root), *args], self.env)
        if check and proc.returncode != 0:
            raise RuntimeError(f"git {args}: {proc.stderr}")
        return proc

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self, rel: str = QA) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def tool(self, *args: str) -> subprocess.CompletedProcess:
        return sh([sys.executable, "-I", str(self.scripts / "merge-qa.py"), *args], self.env, cwd=self.root)

    def check(self, rel: str = QA) -> int:
        return sh([sys.executable, "-I", str(self.scripts / "check-qa-csv.py"), str(self.root / rel)], self.env).returncode

    def fork(self, base_text: str, main_text: str, branch_text: str, rel: str = QA) -> subprocess.CompletedProcess:
        """base から main と枝が別々に表を書き換え、main を枝に取り込む（枝が ours）。"""
        self.write(rel, base_text)
        self.commit("base")
        self.git("checkout", "-q", "-b", "dev")
        self.write(rel, branch_text)
        self.commit("開発の起票")
        self.git("checkout", "-q", "main")
        self.write(rel, main_text)
        self.commit("仕様レビューの書き換え")
        self.git("checkout", "-q", "dev")
        return self.git("merge", "--no-edit", "main", check=False)


def nos(text: str) -> list[str]:
    return [line.split(",")[0] for line in text.splitlines()[1:] if line]


def scenarios(scripts: Path) -> dict[str, bool]:
    out: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        n = 0

        def fresh(driver: bool = False) -> Repo:
            nonlocal n
            n += 1
            d = t / f"r{n}"
            d.mkdir()
            return Repo(d, scripts, driver)

        base = HEADER + row("Q-R-001") + row("Q-S-001")
        # 1. 末尾に開発の起票と仕様レビューの追記が並ぶ（D の段が空）
        tail = (base, base + row("Q-S-002"), base + row("Q-D-001"))
        r = fresh()
        proc = r.fork(*tail)
        out["陽性対照: 何も設定しない git merge は末尾の追記どうしで衝突する"] = proc.returncode != 0
        res = r.tool("resolve", QA)
        out["resolve が衝突を解き、両方の行が番号の順に残り、検査が通る"] = (
            res.returncode == 0 and nos(r.read()) == ["Q-R-001", "Q-S-001", "Q-S-002", "Q-D-001"] and r.check() == 0)
        r = fresh(driver=True)
        proc = r.fork(*tail)
        out["ドライバを置けば git merge が衝突せず、検査が通る"] = (
            proc.returncode == 0 and nos(r.read()) == ["Q-R-001", "Q-S-001", "Q-S-002", "Q-D-001"] and r.check() == 0)

        # 2. 仕様レビューが末尾の行を書き換え、開発が直後に追記する
        answered = HEADER + row("Q-R-001") + row("Q-S-001", answer="A（業務部が回答）", target="決定表 1 行目", state="反映済み")
        edit = (base, answered, base + row("Q-D-001"))
        r = fresh()
        out["陽性対照: 末尾の行の書き換えと直後の追記も衝突する"] = r.fork(*edit).returncode != 0
        out["resolve が書き換えと追記の両方を残す"] = r.tool("resolve", QA).returncode == 0 and "決定表 1 行目" in r.read() and nos(r.read())[-1] == "Q-D-001"
        r = fresh(driver=True)
        out["ドライバで書き換えと追記が衝突しない"] = r.fork(*edit).returncode == 0 and "決定表 1 行目" in r.read() and r.check() == 0

        # 3. 開発の番号の取り合いは ours を振り直す
        r = fresh(driver=True)
        proc = r.fork(base, base + row("Q-D-001", "main の質問") + row("Q-D-002", "main の 2 つ目"), base + row("Q-D-001", "枝の質問"))
        text = r.read()
        out["開発の番号の取り合いは ours の行を theirs の最大の次へ振り直す"] = (
            proc.returncode == 0 and nos(text) == ["Q-R-001", "Q-S-001", "Q-D-001", "Q-D-002", "Q-D-003"]
            and "main の質問" in text.split("Q-D-001")[1].split("Q-D-002")[0] and "枝の質問" in text.split("Q-D-003")[1] and r.check() == 0)
        # 直接の呼び出しで標準エラーを見る
        bf, of, tf = (r.root / "b.csv"), (r.root / "o.csv"), (r.root / "t.csv")
        bf.write_text(base, encoding="utf-8")
        of.write_text(base + row("Q-D-001", "枝"), encoding="utf-8")
        tf.write_text(base + row("Q-D-001", "main"), encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["振り直した番号を標準エラーに出す"] = res.returncode == 0 and "Q-D-001 を Q-D-002 に振り直した" in res.stderr
        # 内部の表（D-D-）も同じ
        ib = HEADER
        of.write_text(ib + row("D-D-001", "枝"), encoding="utf-8")
        tf.write_text(ib + row("D-D-001", "main"), encoding="utf-8")
        bf.write_text(ib, encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["内部の表の開発の番号（D-D-）も振り直す"] = res.returncode == 0 and nos(res.stdout) == ["D-D-001", "D-D-002"]
        # 開発の印でない番号の取り合いは衝突
        of.write_text(base + row("Q-S-002", "枝"), encoding="utf-8")
        tf.write_text(base + row("Q-S-002", "main"), encoding="utf-8")
        bf.write_text(base, encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["開発の印でない番号の取り合いは振り直さず衝突（1）"] = res.returncode == 1 and "Q-S-002" in res.stderr and res.stdout == ""

        # 4. 同じ行の別のセルはセルごとに、同じセルは衝突
        cells = fresh(driver=True)
        proc = cells.fork(base, HEADER + row("Q-R-001") + row("Q-S-001", answer="A（業務部が回答）", target="決定表", state="反映済み"),
                          HEADER + row("Q-R-001") + row("Q-S-001", reason="枝が直した理由"))
        text = cells.read()
        out["別のセルの変更はセルごとに合わせる"] = proc.returncode == 0 and "枝が直した理由" in text and "決定表" in text and cells.check() == 0
        same = fresh(driver=True)
        proc = same.fork(base, HEADER + row("Q-R-001") + row("Q-S-001", answer="A（甲が回答）", target="x", state="反映済み"),
                         HEADER + row("Q-R-001") + row("Q-S-001", answer="B（乙が回答）", target="x", state="反映済み"))
        out["同じセルを別の値に変えたら、ドライバが衝突の印を入れ、両方の値が残る（git add で相手の値が黙って消えない）"] = (
            proc.returncode != 0 and same.git("ls-files", "-u").stdout.strip() != "" and "<<<<<<<" in same.read()
            and "A（甲が回答）" in same.read() and "B（乙が回答）" in same.read() and same.check() != 0)
        bf.write_text(base, encoding="utf-8")
        of.write_text(HEADER + row("Q-R-001") + row("Q-S-001", answer="A（甲が回答）", target="x", state="反映済み"), encoding="utf-8")
        tf.write_text(HEADER + row("Q-R-001") + row("Q-S-001", answer="B（乙が回答）", target="x", state="反映済み"), encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["同じセルの衝突は列を名指して 1 で、標準出力に何も出さない"] = res.returncode == 1 and "回答" in res.stderr and res.stdout == ""
        res = r.tool("driver", str(bf), str(of), str(tf))
        mixed = of.read_text(encoding="utf-8")
        out["driver は衝突なら <%A> に印を入れ、両方の値を残す"] = res.returncode == 1 and "<<<<<<<" in mixed and "甲" in mixed and "乙" in mixed

        # 5. 消した行と変えた行
        two = base + row("Q-S-002")
        bf.write_text(two, encoding="utf-8")
        of.write_text(base, encoding="utf-8")  # ours が Q-S-002 を消す
        tf.write_text(base + row("Q-S-002", answer="A（甲が回答）", target="x", state="反映済み"), encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["消した行を相手が変えていたら衝突（1）"] = res.returncode == 1 and "Q-S-002" in res.stderr
        tf.write_text(two, encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["消した行を相手が変えていなければ消える"] = res.returncode == 0 and nos(res.stdout) == ["Q-R-001", "Q-S-001"]

        # 5b. 消した向きの逆・同じ行を両方が足した・単独の CR
        bf.write_text(two, encoding="utf-8")
        of.write_text(two.replace("決定", "決定"), encoding="utf-8")
        of.write_text(base + row("Q-S-002", answer="A（甲が回答）", target="x", state="反映済み"), encoding="utf-8")
        tf.write_text(base, encoding="utf-8")  # theirs が消す
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["theirs が消した行を ours が変えていたら衝突（1）"] = res.returncode == 1 and "Q-S-002" in res.stderr
        bf.write_text(base, encoding="utf-8")
        of.write_text(base + row("Q-D-001"), encoding="utf-8")
        tf.write_text(base + row("Q-D-001"), encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["両方が同じ行を足したら 1 つにする（振り直さない）"] = res.returncode == 0 and nos(res.stdout) == ["Q-R-001", "Q-S-001", "Q-D-001"] and res.stderr == ""
        cr = HEADER + '"Q-R-001",要求確定,"行1\r続き",A: はい / B: いいえ,A,理由,未回答,—,確認中,\n' + row("Q-S-001")
        bf.write_text(cr, encoding="utf-8", newline="")
        of.write_text(cr + row("Q-D-001"), encoding="utf-8", newline="")
        tf.write_text(cr + row("Q-S-002"), encoding="utf-8", newline="")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["引用の中の単独の CR で行の切り出しがずれず、相手の行が消えない"] = res.returncode == 0 and [n.strip('"') for n in nos(res.stdout.replace("\n続き", ""))] == ["Q-R-001", "Q-S-001", "Q-S-002", "Q-D-001"]
        # theirs だけが CRLF
        bf.write_text(base, encoding="utf-8")
        of.write_text(base + row("Q-D-001"), encoding="utf-8")
        tf.write_bytes((base + row("Q-S-002")).replace("\n", "\r\n").encode("utf-8"))
        res = r.tool("merge", str(bf), str(of), str(tf), "-o", str(r.root / "out2.csv"))
        out["theirs だけが CRLF でも、出力の行の終わりが混ざらない"] = res.returncode == 0 and b"\r" not in (r.root / "out2.csv").read_bytes()
        # --later theirs
        bf.write_text(base, encoding="utf-8")
        of.write_text(base + row("Q-D-001", "ours"), encoding="utf-8")
        tf.write_text(base + row("Q-D-001", "theirs"), encoding="utf-8")
        res = r.tool("--later", "theirs", "merge", str(bf), str(of), str(tf))
        out["--later theirs は theirs の行を振り直す"] = res.returncode == 0 and nos(res.stdout) == ["Q-R-001", "Q-S-001", "Q-D-001", "Q-D-002"] and res.stdout.index("ours") < res.stdout.index("theirs")
        out["--later に変な値は 2"] = r.tool("--later", "x", "merge", str(bf), str(of), str(tf)).returncode == 2
        # rebase の最中は、先に入っている main の行を振り直さない
        rb = fresh(driver=True)
        rb.write(QA, base)
        rb.commit("base")
        rb.git("checkout", "-q", "-b", "dev")
        rb.write(QA, base + row("Q-D-001", "DEVROW"))
        rb.commit("dev")
        rb.git("checkout", "-q", "main")
        rb.write(QA, base + row("Q-D-001", "MAINROW"))
        rb.commit("main")
        rb.git("checkout", "-q", "dev")
        proc = rb.git("rebase", "main", check=False)
        text = rb.read()
        out["rebase の最中は main にある番号を振り直さず、当て直す側の行を振り直す"] = (
            proc.returncode == 0  and text.split("Q-D-001")[1].startswith(",開発（#1）,MAINROW") and "DEVROW" in text.split("Q-D-002")[1])

        # 5c. ドライバの印（読めない表・行のマージでは衝突しない意味の衝突）
        bf.write_text(base, encoding="utf-8")
        of.write_text(base + row("Q-S-002", "ours側"), encoding="utf-8")
        tf.write_text(HEADER.replace("質問", "問い") + row("Q-R-001") + row("Q-S-001", "theirs側"), encoding="utf-8")
        res = r.tool("driver", str(bf), str(of), str(tf))
        mixed = of.read_text(encoding="utf-8")
        out["driver は読めない表（見出しが違う）でも 1 で終わり、印と両方の行を残す"] = res.returncode == 1 and "<<<<<<<" in mixed and "ours側" in mixed and "theirs側" in mixed
        mid = HEADER + row("Q-R-001") + row("Q-S-001") + row("Q-F-001")
        bf.write_text(mid, encoding="utf-8")
        of.write_text(HEADER + row("Q-R-001") + row("Q-S-001") + row("Q-S-002", "ours側") + row("Q-F-001"), encoding="utf-8")
        tf.write_text(mid + row("Q-S-002", "theirs側"), encoding="utf-8")
        text_merge = subprocess.run(["git", "merge-file", "-p", str(of), str(bf), str(tf)], capture_output=True, text=True)
        res = r.tool("driver", str(bf), str(of), str(tf))
        mixed = of.read_text(encoding="utf-8")
        out["陽性対照: 行のマージだけでは、この試料は衝突せずに同じ番号が 2 行になる"] = text_merge.returncode == 0 and text_merge.stdout.count("Q-S-002") == 2
        out["driver は行のマージで衝突しない意味の衝突にも印を入れる"] = res.returncode == 1 and "<<<<<<<" in mixed and "ours側" in mixed and "theirs側" in mixed

        # 5d. cherry-pick・rebase（--apply）・止まった rebase の resolve・サブディレクトリ
        for kind in ("cherry-pick", "rebase-apply", "rebase-resolve"):
            rb = fresh(driver=kind == "rebase-apply")
            rb.write(QA, base)
            rb.commit("base")
            rb.git("checkout", "-q", "-b", "dev")
            rb.write(QA, base + row("Q-D-001", "DEVROW"))
            rb.commit("dev")
            rb.git("checkout", "-q", "main")
            rb.write(QA, base + row("Q-D-001", "MAINROW"))
            rb.commit("main")
            if kind == "cherry-pick":
                rb.git("cherry-pick", "dev", check=False)
            else:
                rb.git("checkout", "-q", "dev")
                rb.git("rebase", *(["--apply"] if kind == "rebase-apply" else []), "main", check=False)
                if kind == "rebase-resolve":
                    sub = rb.root / "docs" / "v1" / "shared"
                    res = sh([sys.executable, "-I", str(scripts / "merge-qa.py"), "resolve", "qa.csv"], rb.env, cwd=sub)
                    out["止まった rebase でも、サブディレクトリから resolve が当て直す側を振り直す"] = res.returncode == 0
            if kind == "cherry-pick":
                out["cherry-pick が衝突で止まる（ドライバ無し）"] = rb.git("ls-files", "-u").stdout.strip() != ""
                out["cherry-pick の resolve が成功する"] = rb.tool("resolve", QA).returncode == 0
            text = rb.read()
            out[f"{kind}: 先に入っている main の番号を振り直さず、取る側の行を振り直す"] = (
                text.split("Q-D-001")[1].startswith(",開発（#1）,MAINROW") and "DEVROW" in text.split("Q-D-002")[1])

        # 5e. 番号の順でない表で --later theirs でも相手の行が消えない
        un = HEADER + row("Q-S-001") + row("Q-R-001")
        bf.write_text(un, encoding="utf-8")
        of.write_text(un + row("Q-D-001", "OURS"), encoding="utf-8")
        tf.write_text(un + row("Q-D-001", "THEIRS"), encoding="utf-8")
        res = r.tool("--later", "theirs", "merge", str(bf), str(of), str(tf))
        out["番号の順でない表で --later theirs でも、振り直した行が残る"] = res.returncode == 0 and "OURS" in res.stdout and "THEIRS" in res.stdout and nos(res.stdout).count("Q-D-002") == 1

        # 5f. LF の表の引用の中の CRLF
        lf = HEADER + '"Q-R-001",要求確定,"一行目\r\n二行目",A: はい / B: いいえ,A,理由,未回答,—,確認中,\n' + row("Q-S-001")
        bf.write_text(lf, encoding="utf-8", newline="")
        of.write_text(lf + row("Q-D-001"), encoding="utf-8", newline="")
        tf.write_text(lf + row("Q-S-002"), encoding="utf-8", newline="")
        res = r.tool("merge", str(bf), str(of), str(tf), "-o", str(r.root / "out3.csv"))
        data = (r.root / "out3.csv").read_bytes()
        out["LF の表の引用の中の CRLF で、表全体を CRLF にしない"] = res.returncode == 0 and data.splitlines(True)[0].endswith(b"\n") and not data.splitlines(True)[0].endswith(b"\r\n")

        # 6. 変えていない行は元のまま（不要な引用も残す）、BOM と CRLF
        quoted = HEADER + '"Q-R-001",要求確定,"質問",A: はい / B: いいえ,A,理由,未回答,—,確認中,\n' + row("Q-S-001")
        bf.write_text(quoted, encoding="utf-8")
        of.write_text(quoted + row("Q-D-001"), encoding="utf-8")
        tf.write_text(quoted + row("Q-S-002"), encoding="utf-8")
        res = r.tool("merge", str(bf), str(of), str(tf))
        out["変えていない行は引用の付け方も元のまま"] = res.returncode == 0 and res.stdout.splitlines()[1].startswith('"Q-R-001",要求確定,"質問"')
        crlf = lambda s: "\ufeff" + s.replace("\n", "\r\n")
        bf.write_bytes(crlf(base).encode("utf-8"))
        of.write_bytes(crlf(base + row("Q-D-001")).encode("utf-8"))
        tf.write_bytes(crlf(base + row("Q-S-002")).encode("utf-8"))
        res = r.tool("merge", str(bf), str(of), str(tf), "-o", str(r.root / "out.csv"))
        data = (r.root / "out.csv").read_bytes()
        out["BOM と CRLF を保ち、行の終わりが混ざらない"] = (
            res.returncode == 0 and data.startswith("\ufeff".encode()) and data.count(b"\r\n") == data.count(b"\n") == 5)

        # 7. 並び
        bf.write_text(base, encoding="utf-8")
        of.write_text(base + row("Q-S-002"), encoding="utf-8")
        tf.write_text(base + row("Q-S-003"), encoding="utf-8")
        out["base が番号の順なら結果も番号の順（取り込む側の行が後ろに回らない）"] = nos(r.tool("merge", str(bf), str(of), str(tf)).stdout)[-2:] == ["Q-S-002", "Q-S-003"]
        # tf を ours と読むと逆の並びでも順になる
        out["どちらを ours にしても番号の順になる"] = nos(r.tool("merge", str(bf), str(tf), str(of)).stdout)[-2:] == ["Q-S-002", "Q-S-003"]
        unsorted = HEADER + row("Q-S-001") + row("Q-R-001")
        bf.write_text(unsorted, encoding="utf-8")
        of.write_text(unsorted + row("Q-D-001"), encoding="utf-8")
        tf.write_text(HEADER + row("Q-S-001") + row("Q-S-002") + row("Q-R-001"), encoding="utf-8")
        out["base が番号の順でない表は並べ替えず、足した行を直前の行の後ろへ入れる"] = nos(r.tool("merge", str(bf), str(of), str(tf)).stdout) == ["Q-S-001", "Q-S-002", "Q-R-001", "Q-D-001"]

        # 8. 読めないもの
        bf.write_text(base, encoding="utf-8")
        of.write_text(HEADER.replace("質問", "問い") + row("Q-R-001"), encoding="utf-8")
        tf.write_text(base, encoding="utf-8")
        out["見出し行が違えば 2"] = r.tool("merge", str(bf), str(of), str(tf)).returncode == 2
        of.write_text(base + row("Q-R-001"), encoding="utf-8")
        out["同じ番号が 1 つの表に 2 度あれば 2"] = r.tool("merge", str(bf), str(of), str(tf)).returncode == 2
        of.write_bytes(b"\xff\xfe")
        out["UTF-8 でなければ 2"] = r.tool("merge", str(bf), str(of), str(tf)).returncode == 2
        clean = fresh()
        clean.write(QA, base)
        clean.commit("x")
        out["衝突中でないファイルへの resolve は 2"] = clean.tool("resolve", QA).returncode == 2
        out["引数が違えば 2"] = clean.tool("merge", "a").returncode == 2
    return out


# 変異: (名前, 置き換える前, 後)。どれも本体の判定を壊す
MUTATIONS = [
    ("開発の番号を振り直さない", "            if is_dev_number(key):\n", "            if False:\n"),
    ("どの番号も振り直す", "            if is_dev_number(key):\n", "            if True:\n"),
    ("同じセルの衝突を ours で黙らせる", "            if bad:\n", "            if False:\n"),
    ("消した行と変えた行の衝突を黙って落とす", "conflicts.append(f\"{key}: ours が消した行を theirs が変えた\")", "pass"),
    ("theirs だけの変更を採らない", "rows[key], raw[key] = t, traw(key)\n        else:", "rows[key], raw[key] = o, ours.raw[key]\n        else:"),
    ("番号の順に並べ直さない", "order = sorted(rows, key=qa.number_order)", "order = _anchored(theirs, ours, rows, renumbered)"),
    ("振り直しの番号が theirs を見ない", "taken = set(base.rows) | set(ours.rows) | set(theirs.rows)", "taken = set(base.rows) | set(ours.rows)"),
    ("変えていない行も書き直す", "rows[key], raw[key] = b, ours.raw[key]", "rows[key], raw[key] = b, fmt(b)"),
    ("BOM を落とす", "header, ours.bom, ours.crlf", "header, False, ours.crlf"),
    ("見出しの違いを許す", "if len(headers) > 1:", "if False:"),
    ("衝突の印を入れない", "            mark_conflict(base, ours, theirs)\n", "            pass\n"),
    ("rebase を見分けない", "later or (\"theirs\" if in_rebase(Path.cwd()) else \"ours\")", "later or \"ours\""),
    ("単独の CR で行を割らない", "[^\\r\\n]*(?:\\r\\n|\\r|\\n)|[^\\r\\n]+", "[^\\n]*\\n|[^\\n]+"),
    ("同じ行の足しも振り直す", "if b is None and o is not None and t is not None and o != t:", "if b is None and o is not None and t is not None:"),
    ("theirs が消した行の衝突を落とす", "conflicts.append(f\"{key}: theirs が消した行を ours が変えた\")", "pass"),
    ("theirs の改行を揃えない", "return theirs.raw[key] if theirs.crlf == ours.crlf else fmt(theirs.rows[key])", "return theirs.raw[key]"),
    ("later を無視する", "if later == \"ours\":\n                    rows[new]", "if True:\n                    rows[new]"),
    ("読めない表では印を入れない", "            mark_conflict(base, ours, theirs)\n            return 1\n        return 2", "            return 1\n        return 2"),
    ("cherry-pick を見分けない", '"CHERRY_PICK_HEAD", ', ""),
    ("rebase-apply を見分けない", '"rebase-apply", ', ""),
    ("振り直した行を theirs の並びに入れない", 'his = renumbered if later == "theirs" else {}', "his = {}"),
    ("予備の印を入れない", '    t = theirs.read_bytes()\n    ours.write_bytes(b"<<<<<<< ours', '    return\n    t = theirs.read_bytes()\n    ours.write_bytes(b"<<<<<<< ours'),
    ("行の終わりを全文の CRLF の有無で決める", 'self.crlf = text.split("\\n", 1)[0].endswith("\\r")', 'self.crlf = "\\r\\n" in text'),
    ("衝突があっても書く", "    if conflicts:\n        return None, conflicts, notes\n", "    if conflicts and False:\n        return None, conflicts, notes\n"),
    ("衝突中でなくても解く", "    if not {2, 3} <= stages:", "    if False:"),
]


def main() -> int:
    results = scenarios(SCRIPTS)
    for what, ok in results.items():
        expect(ok, what)
    base = (SCRIPTS / "merge-qa.py").read_text(encoding="utf-8")
    for name, old, new in MUTATIONS:
        expect(old in base, f"変異の対象が本体に無い: {name}")
        with tempfile.TemporaryDirectory() as tmp:
            mutated = Path(tmp) / "scripts"
            shutil.copytree(SCRIPTS, mutated, ignore=shutil.ignore_patterns("__pycache__"))
            (mutated / "merge-qa.py").write_text(base.replace(old, new, 1), encoding="utf-8")
            try:
                killed = not all(scenarios(mutated).values())
            except Exception:  # 壊した本体で試料が組めないのも、赤になったと数える
                killed = True
        expect(killed, f"変異が生き残った: {name}")
    if FAILS:
        print(f"{len(FAILS)} 件 NG")
        return 1
    print(f"OK（試料 {len(results)} 件・変異 {len(MUTATIONS)} 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
