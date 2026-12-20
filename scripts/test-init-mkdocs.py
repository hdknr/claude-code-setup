#!/usr/bin/env python3
"""spec-loop の MkDocs の雛形（`init-mkdocs.py` と、雛形のフック `spec_loop_pages.py`）の回帰テスト。

    python3 scripts/test-init-mkdocs.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/init-mkdocs.py` と `plugins/spec-loop/templates/mkdocs/`）。
ここで見るのは:

1. **写し方**——空の根には雛形をすべて（`gitignore` は `.gitignore` として）バイトどおりに写す。
   **`mkdocs.yml`・`mkdocs.yaml` が在れば何も写さない。** 在るファイル（シンボリックリンク・壊れたリンクを含む）は 1 バイトも変えず、
   `pyproject.toml`・`.gitignore` が在れば足りない依存・行を出力で示す。`--dry-run` は何も書かない。根がディレクトリでなければ 2。
   `mkdocs.yml` は最後に写す。行き先の親がファイルなら 2 で止まり（`mkdocs.yml` は書かない）、直して再実行すれば残りが写る。
   書き込みが途中で失敗しても（ファイルの大きさの上限で切る）切れたファイルも一時ファイルも残さず、再実行すれば残りが写る。
   **リンクを作れないとき**（`os.link` を差し替えて `ENOTSUP`（macOS）・`EPERM`（Linux の vfat）を出す——FAT32 のイメージを作れない CI でも回る）も雛形をすべて写し、
   確かめた後に作られたファイルは上書きせず、途中で書けなければ切れたファイルを残さない。それを消すのにも失敗したら
   （`Path.unlink` を差し替える）そう出力し、書けなかった理由のほうで 2。リンクと関係ない失敗（`EACCES`）は 2。
   写したファイルの権限は umask に従う（リンクの経路でも退路でも）。
   雛形の中の `__pycache__` は写さない。
   **想定外の例外**（`os.link` を差し替えて `ValueError`）も 2 で、トレースバックの 1 にせず何も残さない。`-OO`（docstring が無い）で
   引数なしに呼んでも写す（#286）。
2. **フックの描き方**——版ごとの節を番号の順（`v10` は `v2` の後）に、表の行をすべて、版をまたいで一意なアンカーで描く。
   セルの HTML と Markdown の記号（`&`・`\\`・`{` `}` を含む）・`|`・改行（`\\r` を含む）をエスケープする。
   アンカーに使えない文字（空白・`=`・`(`）は `-` にする（`No` の文字が見出しの属性にならない）。`qa.csv` の無い版は飛ばして次の版を描く。CSV の文字は表のセルにだけ置き、
   行頭の `!!! `・字下げ・`1. ` をブロックの記法にしない。空の `費用への影響` は行を出さない。
   BOM つきの表を読む。空白だけの行は読み飛ばし、列の足りない行は空で埋める。回答の `未回答 ` は未回答と数える。
   読めない表・見出しの違う表・知らない印は**警告**（`mkdocs` のロガー。`--strict` で落ちる）とページ上の注意書き。
   表が 1 つも無ければそう書き、警告は出さない。印の無いページは変えない。
   **本文の Q&A の番号**は、描いた後の HTML（`on_page_content`）で、`v1`〜ページの版のうちその番号を持つ最も新しい版の
   アンカーへのリンクにする（版の外のページはすべての版から。リンク先は `File.url_relative_to`——ここでは
   `use_directory_urls: false` の MkDocs と同じ値を返す偽物で当てる）。表のセルにも掛ける。見出し（容れ物の中・大文字の要素名も）・
   コード・リンク・`kbd`・`samp`・`script`・`style`・`textarea` の中と、属性（値の中の `>` を含む）・コメント・CDATA は変えない。
   変えない要素の後ろ・余分な閉じタグの後ろ・自己閉じの `<code/>` の後ろは置き換える。
   リンクにする版の表に無い番号はリンクにせず 1 度だけ警告し、警告は見た版の範囲を言う。読めない表があっても落ちず、他の版でリンクにする。
   空白つきの `No` はアンカーと合わないのでリンクにせず警告する。前後が英数字・`-`・`_` の `Q-` は番号でない。
   Q&A 表のページ（印を外せば掛かる）と、`qa.md` の無いサイトは変えない。
   **版の中の表は書いた綴りで探す**（#514）——綴りだけ違う名前（`v2/Shared/qa.csv`・`v1/shared/QA.csv`・`Shared/decision_table.csv`）で
   届く表は警告して描かず、その番号もリンクにしない。**試料はどちらのファイルシステムでも同じ答えを期待する**。
   区別する FS でだけ作れる試料（綴りどおりと綴り違いが並ぶ——綴りどおりを描く）と、片方の FS でしか前の振る舞いと見分けられない変異
   （`SENSITIVE_ONLY`・`FOLD_ONLY`）は、合わない FS では飛ばして数を出す。**CI では区別しない FS（ext4 の casefold）でももう 1 度回し、
   `MKDOCS_TEST_REQUIRE_CASE_FOLD=1` で一時ディレクトリが区別する FS なら赤にする**（`test-merge-versions.py` と同じ形。#571）。
3. **写しの突き合わせ**——フックの列名・状態・印は `check-qa-csv.py` の定数と同じ（フックは正本リポジトリへ写されて
   単独で動くので import できず、写しを持つ）。フックの `fold` は `merge-versions.py` の `fold` と同じ答えを返す（#514）。
   フックの下位の選択肢の見分け方（`sub_options_start`）は `qa-to-pptx.py` の `sub_options_start` の写しで、`test-qa-to-pptx.py` の試料と性質のテストの部品で作った
   同じ入力に同じ答えを返し、性質のテスト（I4・I1・I4 の近い形）を写しでも満たす（写しを崩す変異つき。seed は `QA_PPTX_PROPERTY_SEED`。#2071）。
   推奨の選択肢が下位を持つなら、詳細の表の「（推奨）」は親の文の直後・下位の括弧の前に付く（原本 `qa-csv.md` の「例」の行を本文から読む）。
4. **重ね合わせに混ざらない**——雛形を写した正本で `merge-versions.py` が通り、出力に表示用のファイルが入らない。
5. **決まりの原本（`references/tree.md`）の「ドキュメントのツール」の節が、写し方のコマンドを載せている。**
6. **ほかのプラグインのフックを登録する口**（#1098）——`--hook` は雛形を写してから登録し、設定が在る根でも登録だけをし、
   **登録した後に回し直しても（設定が在る・設定を消した・中身の違うファイル・`--dry-run`）登録は消えず、`mkdocs.yml` を書き換えない**（#1098 の受入基準 1）。
   受けない名前・読めないフック・同じ名前の 2 つは 2 で何も写さない。登録が在るのにフックが口を持たない・`mkdocs.yml` が指していないなら言う。
   **登録の口を使わない根の出す行は、今（#1098 の前）の行と同じ**（空の根・設定が在る根・`--dry-run`。受入基準 4）。
   フックは登録を名前の順に読み込み（`.`・`_` で始まる名前は読まない）、spec-loop の処理の後にイベントを渡し（返した値を次へ。`None` は受けた値のまま）、
   読み込めない登録は警告して飛ばす。登録したフックの `spec_loop_mocks` の行を、手で書いたモックと同じ版の節に足す。**登録が無ければ描くページは同じ。**
   init-mkdocs.py の `PLUGINS_DIR` はフックの `PLUGINS_DIR` の写しで、ここで突き合わせる。
   本文の番号の書き方は `references/qa-csv.md` の「本文での番号」にあり、`tree.md` がそこを指している。
7. **レビューの目次**（#1795）——雛形を写した正本の `docs/review.md`（`review` の印）を写したフックで描くと、Issue の並び（`REVIEW_ORDER`。本体の写しから作らない）の
   目次と、同じ順でアンカーの付いた項目の見出しが出る。表を置いていない出どころは「表が無い（未検討）」（種類ごとの名詞）と出て、置けば消える（陽性対照）。
   表示用のページが在ればリンクにして表を描かず、無ければ表を描く。図・文書・画面・業務フロー・モックは印のページからの相対のリンク。前の版からの変更は v2 以降に置いたものと
   その版の `removed.csv`。綴り違いは警告して未検討のまま。**本体の `REVIEW_ITEMS` が原本（`tree.md` の「レビューの目次」の表）と一致し、原本の並びが Issue の並びで、
   出どころのファイルの名前が冒頭のツリーに在ることも見る**（名前だけで、ツリーの中のディレクトリまでは突き合わせない。写しを崩す変異と、原本を崩す陽性対照つき）。

**`mkdocs build` は走らせない**（CI に MkDocs と Material の組を入れていない）。実際に組んで表が出ることは
dev-loop の検証で見る（#266 の計画ファイル）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書く。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
"""
from __future__ import annotations

import contextlib
import csv
import errno
import importlib.util
import io
import logging
import os
import posixpath
import random
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path
from types import SimpleNamespace

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
INIT = Path("scripts") / "init-mkdocs.py"
HOOK = Path("templates") / "mkdocs" / "hooks" / "spec_loop_pages.py"
# 空の根（直下に旧の置き場所のフォルダが無い）の spec-loop の置き場所の既定（#1945。`merge-versions.py` の `spec_loop_dir`）
SPOT = "docs/_spec-loop"
REFERENCE = PLUGIN / "references" / "tree.md"

HEADER = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
# 前の形（spec-loop 0.17.0 まで）の見出し——推奨の 2 列が無い
OLD_HEADER = "No,起票元,質問,選択肢,回答,反映先,状態,費用への影響\n"
QA_V1 = HEADER + (
    "Q-001,要求確定,割引は <b>A</b> | B？,A: なし / B: 3%,A,理由,A（業務部）,決定表 4 行目,反映済み,\n"
    "Q-002,実現性・コスト,夜間は？,A: 止める / B: 24 時間,A,理由,未回答,—,確認中,B は月額 2 倍\n"
)
QA_V2 = HEADER + (
    "Q-002,実現性・コスト,夜間は（問い直し）？,A: 止める / B: 24 時間,A,理由,B（部長）,—,確認中,B は月額 2 倍\n"
    '"Q-003",要求確定,"1 行目\n2 行目 *強調* `x` [y](z)",A: はい / B: いいえ,A,理由,未回答,—,確認中,\n'
    # 暫定の回答で反映した行（#325）——確認中にも「回答あり・未反映」にも数えない
    "Q-004,要求確定,上限は？,A: なし / B: 5000 円,A,理由,A（暫定で採用。業務部 2026-10-21 の指示）,決定表 7 行目,暫定反映,\n"
)
QA_V10 = HEADER + "Q-010,要求確定,十番目,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def copy_plugin(dest: Path) -> Path:
    assert_in_tmp(dest)
    for part in ("scripts", "templates"):
        shutil.copytree(PLUGIN / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def write(root: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")


def snapshot(root: Path) -> dict[str, bytes | str]:
    """根の中身（リンクは指し先の文字列）。"""
    out: dict[str, bytes | str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                out[rel] = "->" + os.readlink(path)
            elif path.is_file():
                out[rel] = path.read_bytes()
    return out


def run_init(plugin: Path, root: Path, *extra: str) -> tuple[int, str]:
    assert_in_tmp(root)
    proc = subprocess.run([sys.executable, "-I", str(plugin / INIT), str(root), *extra],
                          capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout + proc.stderr


# os.link を差し替えて本体を走らせる。{err} は errno の名前、{race} は真なら失敗の前に行き先を作る（確かめた後に作られた形）、
# {cut} は真なら、512 バイトを超えるファイルで失敗の前に大きさの上限を 512 バイトにする（一時ファイルは書けたあと、退路の書き込みで切れる。
# 小さいファイルでは上限を掛けない——掛けると次のファイルの一時ファイルが先に切れて、退路まで届かない）。
# {stuck} は真なら Path.unlink を EROFS で失敗させる（書きかけを消せない形。一時ファイルは os.unlink で消すので当たらない）。
# {unexpected} は真なら OSError でなく ValueError を投げる（想定外の例外。#286）
NO_LINK_RUNNER = """
import errno, os, pathlib, resource, runpy, sys
def unlink(self, missing_ok=False):
    raise OSError(errno.EROFS, os.strerror(errno.EROFS))
if {stuck}:
    pathlib.Path.unlink = unlink
def link(src, dst):
    if {race}:
        with open(dst, "x", encoding="utf-8") as f:
            f.write("他人\\n")
    if {cut} and os.path.getsize(src) > 512:
        resource.setrlimit(resource.RLIMIT_FSIZE, (512, resource.RLIM_INFINITY))
    if {unexpected}:
        raise ValueError("試料")
    raise OSError(errno.{err}, os.strerror(errno.{err}))
os.link = link
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def run_init_no_link(plugin: Path, root: Path, err: str = "ENOTSUP", race: bool = False, cut: bool = False,
                     stuck: bool = False, unexpected: bool = False) -> tuple[int, str]:
    assert_in_tmp(root)
    code = NO_LINK_RUNNER.format(err=err, race=race, cut=cut, stuck=stuck, unexpected=unexpected)
    proc = subprocess.run([sys.executable, "-I", "-c", code, str(plugin / INIT), str(root)],
                          capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout + proc.stderr


def modes_follow_umask(root: Path) -> bool:
    umask = os.umask(0)
    os.umask(umask)
    files = [path for path in root.rglob("*") if path.is_file() and not path.is_symlink()]
    return bool(files) and all(path.stat().st_mode & 0o777 == 0o666 & ~umask for path in files)


def template_map(plugin: Path, spot: str = SPOT) -> dict[str, bytes]:
    """空の根に写る中身。空の根の spec-loop の置き場所は既定の `docs/_spec-loop`（#1945）——雛形の `hooks/` はその下に写り、
    `mkdocs.yml` はフックの行が置き場所の下を指し、`exclude_docs` に置き場所の行が足される（テストの側で別に組む）。`spot` が `.` なら雛形のまま。"""
    base = plugin / "templates" / "mkdocs"
    out = {}
    for path in base.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            rel = path.relative_to(base).as_posix()
            data = path.read_bytes()
            if spot != "." and rel.startswith("hooks/"):
                rel = f"{spot}/{rel}"
            if spot != "." and rel == "mkdocs.yml":
                data = data.replace(b"  - hooks/spec_loop_pages.py\n", f"  - {spot}/hooks/spec_loop_pages.py\n".encode())
                data = data.replace(b"  /screen-spec/renderers/\n", b"  /screen-spec/renderers/\n  /" + spot.split("/", 1)[1].encode() + b"/\n")
            out[".gitignore" if rel == "gitignore" else rel] = data
    return out


# ---- 写し方の試料（plugin, 作業場所）→ 期待どおりか ----

def init_empty(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    # 雛形の中に __pycache__ が在っても写さない（copy_plugin は落とすので、ここで置く）
    cache = plugin / "templates" / "mkdocs" / "hooks" / "__pycache__"
    assert_in_tmp(cache)
    cache.mkdir(exist_ok=True)
    (cache / "spec_loop_pages.cpython-312.pyc").write_bytes(b"\0")
    code, _ = run_init(plugin, root)
    expected = template_map(plugin)
    got = {k: v for k, v in snapshot(root).items() if isinstance(v, bytes)}
    return code == 0 and got == expected and len(expected) >= 6 and modes_follow_umask(root)


def init_config_exists(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    write(root, {"mkdocs.yml": "site_name: 既存\n"})
    before = snapshot(root)
    code, out = run_init(plugin, root)
    return code == 0 and snapshot(root) == before and "何も写さない" in out


def init_config_yaml(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    write(root, {"mkdocs.yaml": "site_name: 既存\n"})
    before = snapshot(root)
    code, out = run_init(plugin, root)
    return code == 0 and snapshot(root) == before and "何も写さない" in out


def init_config_last(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, out = run_init(plugin, root, "--dry-run")
    listed = [line for line in out.splitlines() if line.startswith("写す")]
    return code == 0 and len(listed) >= 6 and listed[-1].endswith(": mkdocs.yml")


def init_parent_is_file(plugin: Path, work: Path) -> bool:
    # 空の根の spec-loop の置き場所は既定の docs/_spec-loop（#1945）——フックはその下の hooks/ に写す
    root = work / "repo"
    write(root, {f"{SPOT}/hooks": "ファイル\n"})
    code, out = run_init(plugin, root)
    stopped = code == 2 and not (root / "mkdocs.yml").exists() and (root / SPOT / "hooks").read_text(encoding="utf-8") == "ファイル\n"
    (root / SPOT / "hooks").unlink()
    code2, _ = run_init(plugin, root)
    return (stopped and "既にあるので触らない: hooks" not in out
            and code2 == 0 and (root / "mkdocs.yml").is_file() and (root / SPOT / "hooks" / "spec_loop_pages.py").is_file())


def init_cut_off(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    assert_in_tmp(root)
    # ファイルの大きさの上限で、512 バイトを超える雛形の書き込みを途中で失敗させる（Python は SIGXFSZ を無視するので EFBIG になる）
    proc = subprocess.run([sys.executable, "-I", str(plugin / INIT), str(root)], capture_output=True, text=True, check=False,
                          preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (512, resource.RLIM_INFINITY)))
    big = [rel for rel, data in template_map(plugin).items() if len(data) > 512]
    after = snapshot(root)
    stopped = (proc.returncode == 2 and big and not any(rel in after for rel in big)
               and not any(Path(rel).name.startswith(".") and rel != ".gitignore" for rel in after))
    code, _ = run_init(plugin, root)
    return bool(stopped) and code == 0 and snapshot(root) == template_map(plugin)


def init_no_link(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, _ = run_init_no_link(plugin, root)
    return code == 0 and snapshot(root) == template_map(plugin) and modes_follow_umask(root)


def init_no_link_race(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, out = run_init_no_link(plugin, root, race=True)
    after = snapshot(root)
    others = [rel for rel in template_map(plugin)]
    return (code == 0 and set(after) == set(others) and all(after[rel] == "他人\n".encode("utf-8") for rel in others)
            and "既にあるので触らない: mkdocs.yml" in out)


def init_no_link_cut_off(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, _ = run_init_no_link(plugin, root, cut=True)
    big = [rel for rel, data in template_map(plugin).items() if len(data) > 512]
    after = snapshot(root)
    stopped = (code == 2 and big and not any(rel in after for rel in big)
               and not any(Path(rel).name.startswith(".") and rel != ".gitignore" for rel in after))
    code2, _ = run_init_no_link(plugin, root)
    return bool(stopped) and code2 == 0 and snapshot(root) == template_map(plugin)


def init_no_link_eperm(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, _ = run_init_no_link(plugin, root, err="EPERM")
    return code == 0 and snapshot(root) == template_map(plugin)


def init_no_link_stuck(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, out = run_init_no_link(plugin, root, cut=True, stuck=True)
    reason = [line for line in out.splitlines() if "書けない" in line]
    return (code == 2 and "書きかけを消せなかった" in out and len(reason) == 1
            and os.strerror(errno.EROFS) not in reason[0])


def init_link_other_error(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, out = run_init_no_link(plugin, root, err="EACCES")
    return code == 2 and snapshot(root) == {} and "書けない" in out


def init_unexpected(plugin: Path, work: Path) -> bool:
    """想定外の例外（`os.link` が ValueError）も 2 で、トレースバックの 1 にせず、切れたファイルも一時ファイルも残さない（#286）。"""
    root = work / "repo"
    root.mkdir(parents=True)
    code, out = run_init_no_link(plugin, root, unexpected=True)
    return code == 2 and snapshot(root) == {} and "想定外の例外で止まった（ValueError: 試料）" in out and "Traceback" not in out


def init_optimized(plugin: Path, work: Path) -> bool:
    """`-OO`（docstring が無い）で引数なしに呼んでも、トレースバックにならず今のディレクトリに写す（#286）。"""
    root = work / "repo"
    root.mkdir(parents=True)
    assert_in_tmp(root)
    proc = subprocess.run([sys.executable, "-I", "-OO", str(plugin / INIT)], capture_output=True, text=True, check=False,
                          cwd=root)
    output = proc.stdout + proc.stderr
    return proc.returncode == 0 and "Traceback" not in output and (root / "mkdocs.yml").is_file()


def init_keeps_existing(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    write(root, {"pyproject.toml": '[project]\nname = "x"\ndependencies = ["requests"]\n',
                 ".gitignore": "site/\n", "docs/index.md": "# 既存の表紙\n"})
    before = snapshot(root)
    code, out = run_init(plugin, root)
    after = snapshot(root)
    kept = all(after[k] == v for k, v in before.items())
    wrote = {"mkdocs.yml", "docs/qa.md", f"{SPOT}/hooks/spec_loop_pages.py"} <= set(after)
    return (code == 0 and kept and wrote and "既にあるので触らない: pyproject.toml" in out
            and "mkdocs mkdocs-material" in out and "build/ .venv/ __pycache__/" in out
            and "site/" not in out.split(".gitignore に無い行", 1)[-1].split("\n", 1)[0])


def init_symlink(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "qa.md").symlink_to(work / "nowhere.md")
    code, _ = run_init(plugin, root)
    return (code == 0 and (root / "docs" / "qa.md").is_symlink()
            and not (work / "nowhere.md").exists() and (root / "mkdocs.yml").is_file())


def init_dry_run(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    root.mkdir(parents=True)
    code, out = run_init(plugin, root, "--dry-run")
    return code == 0 and snapshot(root) == {} and "mkdocs.yml" in out


def init_not_dir(plugin: Path, work: Path) -> bool:
    work.mkdir(parents=True)
    code, out = run_init(plugin, work / "missing")
    # 本体自身が根を確かめる（置き場所の読み方も在りもしない根で止まるので、終了コードだけでは本体の確かめを見分けられない——#1945）
    return code == 2 and f"{work / 'missing'}: ディレクトリでない" in out.splitlines()


# ---- フックの試料 ----

def load_hook(plugin: Path):
    spec = importlib.util.spec_from_file_location(f"hook_{abs(hash(str(plugin)))}", plugin / HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def warnings_of():
    """`mkdocs` のロガーに出た警告を集める。"""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    logger = logging.getLogger("mkdocs")
    logger.addHandler(handler)
    logger.setLevel(logging.WARNING)
    try:
        yield stream
    finally:
        logger.removeHandler(handler)


def render(plugin: Path, docs: Path, markdown: str, src: str = "qa.md", renderers: dict | None = None) -> tuple[str, list[str]]:
    hook = load_hook(plugin)
    hook.RENDERERS.update(renderers or {})
    with warnings_of() as stream:
        page = SimpleNamespace(file=SimpleNamespace(src_path=src))
        out = hook.on_page_markdown(markdown, page, {"docs_dir": str(docs)}, None)
    return out, [line for line in stream.getvalue().splitlines() if line]


def hook_versions(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/shared/qa.csv": QA_V2})
    out, warnings = render(plugin, docs, "# Q&A\n\n<!-- spec-loop: qa -->\n")
    v1, v2 = out.index("## v1"), out.index("## v2")
    return (not warnings and out.startswith("# Q&A\n\n") and v1 < v2
            and "(#v1-q-001)" in out and "{#v1-q-002}" in out and "{#v2-q-002}" in out and "{#v2-q-003}" in out
            and "確認中 1 件（うち回答あり・未反映 0 件）・暫定反映 0 件・反映済み 1 件" in out[v1:v2]
            and "確認中 2 件（うち回答あり・未反映 1 件）・暫定反映 1 件・反映済み 0 件" in out[v2:]
            and "| 選択肢 | **A: 止める**（推奨）<br>B: 24 時間 |" in out
            and "<!-- spec-loop" not in out)


def hook_numeric_order(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    files = {f"v{n}/shared/qa.csv": HEADER for n in range(1, 10)}
    files["v10/shared/qa.csv"] = QA_V10
    files["v02/shared/qa.csv"] = QA_V10
    write(docs, files)
    out, _ = render(plugin, docs, "<!-- spec-loop: qa -->")
    return out.index("## v9") < out.index("## v10") and "{#v2-q-010}" not in out and "{#v10-q-010}" in out


def hook_escape(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/shared/qa.csv": QA_V2})
    out, _ = render(plugin, docs, "<!-- spec-loop: qa -->")
    return ("&lt;b&gt;A&lt;/b&gt; \\| B？" in out and "<b>" not in out
            and "1 行目<br>2 行目 \\*強調\\* \\`x\\` \\[y\\](z)" in out)


def hook_escape_more(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    (docs / "v1" / "shared").mkdir(parents=True)
    (docs / "v1" / "shared" / "qa.csv").write_bytes(
        (HEADER + 'Q-001,要求確定,"C:\\dir\\|x & y\r\n次\r三",A: x / B: y,A,理由,未回答,—,確認中,\n').encode("utf-8"))
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return not warnings and "C:\\\\dir\\\\\\|x &amp; y<br>次<br>三" in out and "\r" not in out


def hook_anchor(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": HEADER + "q-001 onclick=alert(1),要求確定,何？,A: x / B: y,A,理由,未回答,—,確認中,\n"})
    out, _ = render(plugin, docs, "<!-- spec-loop: qa -->")
    return ("{#v1-q-001-onclick-alert-1-}" in out and "(#v1-q-001-onclick-alert-1-)" in out
            and "{#v1-q-001 " not in out and "(#v1-q-001 " not in out)


def hook_skips_missing(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/requirements/a.md": "# a\n", "v3/shared/qa.csv": QA_V10})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return not warnings and "## v1" in out and "## v2" not in out and "{#v3-q-010}" in out


def hook_cost(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1})
    out, _ = render(plugin, docs, "<!-- spec-loop: qa -->")
    return out.count("| 費用への影響 |") == 1 and "nan" not in out and "| 費用への影響 | B は月額 2 倍 |" in out


def hook_block_syntax(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": HEADER + (
        "Q-001,要求確定,!!! note 注意,A: x / B: y,A,理由,未回答,—,確認中,\n"
        'Q-002,要求確定,"    字下げ",1. 一つ目 / 2. 二つ目,A,理由,未回答,—,確認中,\n'
        "Q-003,要求確定,1. 割引は？,A: x / B: y,A,理由,未回答,—,確認中,!!! warning 高い\n"
        "Q-004,要求確定,末尾 {: #evil },A: x / B: y,A,理由,未回答,—,確認中,\n")})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    # 表のセル（| で始まる行）と見出し・件数の行のほかに、CSV の文字が出てこない
    stray = [line for line in out.splitlines()
             if line and not line.startswith(("|", "## ", "### ", "確認中 "))]
    return (not warnings and not stray and "| 質問 | !!! note 注意 |" in out
            and "| 選択肢 | 1. 一つ目<br>2. 二つ目 |" in out and "| 費用への影響 | !!! warning 高い |" in out
            and "末尾 \\{: \\#evil \\}" in out)


def hook_bom(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    (docs / "v1" / "shared").mkdir(parents=True)
    (docs / "v1" / "shared" / "qa.csv").write_bytes(b"\xef\xbb\xbf" + QA_V1.encode("utf-8"))
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return not warnings and "{#v1-q-001}" in out and "{#v1-q-002}" in out


def hook_blank_rows(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1 + ",,,,,,,,,\n , ,\n\nQ-004,要求確定,短い？,A: x / B: y,A,理由,未回答 ,—,確認中\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return (not warnings and "{#v1-q-004}" in out and "{#v1-}" not in out and out.count("### ") == 3
            and "確認中 2 件（うち回答あり・未反映 0 件）・暫定反映 0 件・反映済み 1 件" in out)


def hook_state_spaces(plugin: Path, work: Path) -> bool:
    # 状態の前後の空白は、3 つの件数のどれでも同じに落とす——暫定だけ落とすと件数が食い違う（#404）
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": HEADER + (
        "Q-001,要求確定,一？,A: x / B: y,A,理由,A（業務部）,決定表 1 行目, 反映済み ,\n"
        "Q-002,要求確定,二？,A: x / B: y,A,理由,A（暫定で採用。業務部の指示）,決定表 2 行目, 暫定反映 ,\n"
        "Q-003,要求確定,三？,A: x / B: y,A,理由,B（部長）,—,確認中 ,\n")})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return not warnings and "確認中 1 件（うち回答あり・未反映 1 件）・暫定反映 1 件・反映済み 1 件" in out


def hook_worded_rows(plugin: Path, work: Path) -> bool:
    # 暫定は状態だけで決まる——`回答` に「暫定で採用」と書いた `反映済み`（#366 の形）・`確認中` の行は暫定に数えない（#404 の 2 パス目）
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": HEADER + (
        "Q-001,要求確定,一？,A: x / B: y,A,理由,A（推奨案を暫定で採用。開発側の指示）,決定表 1 行目,反映済み,\n"
        "Q-002,要求確定,二？,A: x / B: y,A,理由,A（業務部 2026-10-21 の指示）,決定表 2 行目,暫定反映,\n"
        "Q-003,要求確定,三？,A: x / B: y,A,理由,B（暫定で採用の予定）,—,確認中,\n")})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return not warnings and "確認中 1 件（うち回答あり・未反映 1 件）・暫定反映 1 件・反映済み 1 件" in out


def hook_recommendation(plugin: Path, work: Path) -> bool:
    """推奨の選択肢だけを太字にして「（推奨）」を添え、理由（推奨しないなら「推奨なし」）を出す。一覧に推奨の列（#267）。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": HEADER + "Q-001,要求確定,どちら？,A: 甲 / B: 乙,B,乙が安い,未回答,—,確認中,\n"
                 "Q-002,要求確定,誰が？,A: 広報 / B: 各部,なし,事実の確認,未回答,—,確認中,\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return (not warnings and "| 選択肢 | A: 甲<br>**B: 乙**（推奨） |" in out and "| 推奨の理由 | 乙が安い |" in out
            and "| 選択肢 | A: 広報<br>B: 各部 |" in out and "| 推奨なし | 事実の確認 |" in out
            and "| No | 質問 | 推奨 | 回答 | 状態 |" in out and "| どちら？ | B | 未回答 |" in out
            and out.count("（推奨）") == 1)


# 下位の選択肢を持つ推奨の選択肢（#2071）——原本（`references/qa-csv.md`）の「例」の下位を持つ行は本文から読む（Issue が示した失敗の行）。
# 期待の文は原本の行から作るが、下位の括弧の何を決めるかの語 `印の形` は決め打ち——原本の例の語を変えたら、ここも変える
# （変えなければこの試料が落ちる）
QA_CSV_MD = PLUGIN / "references" / "qa-csv.md"


def sub_example() -> tuple[str, str] | None:
    """原本の「例」の行（Q-S-002）の CSV の 1 行と、その推奨の選択肢を描いたセル（期待）。読めなければ None。"""
    lines = [line for line in QA_CSV_MD.read_text(encoding="utf-8").splitlines() if line.startswith("Q-S-002,")]
    if len(lines) != 1:
        return None
    row = next(csv.reader([lines[0] + "\n"]))
    option = next((o for o in row[3].split(" / ") if o.startswith(f"{row[4]}: ")), None)
    if option is None or "（印の形: " not in option:
        return None
    parent, subs = option.split("（印の形: ", 1)
    return lines[0], f"**{parent}**（推奨）**（印の形: {subs}**"


def hook_recommendation_sub(plugin: Path, work: Path) -> bool:
    """推奨の選択肢が下位の選択肢を持つなら、「（推奨）」は親の文の直後・下位の括弧の前に 1 つだけ付き、下位の括弧も太字（#2071）。
    下位の形に合わない選択肢（下位が 1 つ・ラベルが親のラベルでない・入れ子の中だけ）は今までどおり末尾。推奨しない選択肢には付かない。"""
    example = sub_example()
    if example is None:
        return False
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": HEADER + example[0] + "\n"
                 "Q-S-010,仕様レビュー,入れ子？,A: いまのまま / B: 名前の後ろに「（停止）」を添える（置き場所: B1: 一覧（左） ／ B2: 詳細（右（下）））,B,理由,未回答,—,確認中,\n"
                 "Q-S-011,仕様レビュー,推奨でない？,A: 出さない / C: 印を添えて出す（印の形: C1: 後ろ ／ C2: 前）,A,理由,未回答,—,確認中,\n"
                 "Q-S-012,仕様レビュー,下位が 1 つ？,A: 印を添える（形: A1: 後ろ） / B: 棚,A,理由,未回答,—,確認中,\n"
                 "Q-S-013,仕様レビュー,ラベル違い？,A: 出さない / C: 親（形: A1: a ／ C2: b）,C,理由,未回答,—,確認中,\n"
                 "Q-S-014,仕様レビュー,入れ子の中？,A: 出さない / C: 親（印の形: C1: x（y ／ C2: z））,C,理由,未回答,—,確認中,\n"
                 "Q-S-015,仕様レビュー,記号？,A: 出さない / C: *親* | x（印の形: C1: a_b ／ C2: [c]）,C,理由,未回答,—,確認中,\n"
                 # 後ろの空白（半角・全角）と前の空白——太字の `**` の内側に空白を残すと Python-Markdown が太字に読まない
                 "Q-S-016,仕様レビュー,後ろの空白？,A: 出さない / C: 親2（印の形: C1: a ／ C2: b） ,C,理由,未回答,—,確認中,\n"
                 "Q-S-017,仕様レビュー,全角の空白？,A: 出さない / C: 親3（印の形: C1: a ／ C2: b）\u3000,C,理由,未回答,—,確認中,\n"
                 "Q-S-018,仕様レビュー,前の空白？,A: 出さない /  C: 親4（印の形: C1: a ／ C2: b）,C,理由,未回答,—,確認中,\n"
                 "Q-S-019,仕様レビュー,前の全角の空白？,A: 出さない / \u3000C: 親5（印の形: C1: a ／ C2: b）,C,理由,未回答,—,確認中,\n"
                 # 下位を持たない推奨は前と同じ文字列——後ろの空白を太字の中に残す（受入基準 4）
                 "Q-S-020,仕様レビュー,下位なしの空白？,A: 出さない / C: 文6 ,C,理由,未回答,—,確認中,\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    expected = [example[1],
                "**B: 名前の後ろに「（停止）」を添える**（推奨）**（置き場所: B1: 一覧（左） ／ B2: 詳細（右（下）））**",
                "| 選択肢 | **A: 出さない**（推奨）<br>C: 印を添えて出す（印の形: C1: 後ろ ／ C2: 前） |",
                "| 選択肢 | **A: 印を添える（形: A1: 後ろ）**（推奨）<br>B: 棚 |",
                "**C: 親（形: A1: a ／ C2: b）**（推奨） |",
                "**C: 親（印の形: C1: x（y ／ C2: z））**（推奨） |",
                "**C: \\*親\\* \\| x**（推奨）**（印の形: C1: a\\_b ／ C2: \\[c\\]）** |",
                "| 選択肢 | A: 出さない<br>**C: 親2**（推奨）**（印の形: C1: a ／ C2: b）** |",
                "| 選択肢 | A: 出さない<br>**C: 親3**（推奨）**（印の形: C1: a ／ C2: b）** |",
                "| 選択肢 | A: 出さない<br>**C: 親4**（推奨）**（印の形: C1: a ／ C2: b）** |",
                "| 選択肢 | A: 出さない<br>**C: 親5**（推奨）**（印の形: C1: a ／ C2: b）** |",
                "| 選択肢 | A: 出さない<br>**C: 文6 **（推奨） |"]
    return not warnings and all(e in out for e in expected) and out.count("（推奨）") == 12


def hook_old_header(plugin: Path, work: Path) -> bool:
    """前の形（推奨の列が無い）の表は警告し、移す手順を指す（#337）。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": OLD_HEADER + "Q-001,要求確定,何？,A: x / B: y,未回答,—,確認中,\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return (len(warnings) == 1 and "references/tree.md の「Q&A 表を移す」" in warnings[0] and "表示できない" in out)


def hook_bad_header(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": "No,質問\nQ-001,何？\n", "v2/shared/qa.csv": QA_V2})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return len(warnings) == 1 and "v1/shared/qa.csv" in warnings[0] and "表示できない" in out and "## v2" in out


def hook_undecodable(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    (docs / "v1" / "shared").mkdir(parents=True)
    (docs / "v1" / "shared" / "qa.csv").write_bytes(HEADER.encode("utf-8") + b"\xff\xfe\n")
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return len(warnings) == 1 and "表示できない" in out


def hook_no_table(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/requirements/a.md": "# a\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return not warnings and "まだ無い" in out


def hook_unknown_marker(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    docs.mkdir(parents=True)
    out, warnings = render(plugin, docs, "<!-- spec-loop: nfr -->")
    return len(warnings) == 1 and "nfr" in warnings[0] and "表示できない" in out


def hook_no_marker(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1})
    text = "# 表紙\n\n<!-- ふつうのコメント -->\n"
    out, warnings = render(plugin, docs, text)
    return out == text and not warnings


# 綴り違いの試料（#514）。どちらの FS でも同じ答えを期待する
REQUIRE_CASE_FOLD = "MKDOCS_TEST_REQUIRE_CASE_FOLD"
FS: dict[str, bool] = {}
SPELLING = "と大文字小文字・Unicode の正規化だけ違う名前なので読まない"


def case_sensitive(work: Path) -> bool:
    """一時ディレクトリが大文字小文字を区別するか（最初に測った値を覚える）。"""
    if "sensitive" not in FS:
        work.mkdir(parents=True, exist_ok=True)
        (work / "case-probe").write_text("x", encoding="utf-8")
        FS["sensitive"] = not (work / "CASE-PROBE").exists()
    return FS["sensitive"]


def hook_misspelled_qa(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/Shared/qa.csv": QA_V2, "v3/shared/QA.csv": QA_V10})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    return (len(warnings) == 2 and "v2/Shared/qa.csv: shared/qa.csv " + SPELLING in warnings[0]
            and "v3/shared/QA.csv: shared/qa.csv " + SPELLING in warnings[1]
            and "versions.md の「綴りの誤りの移行」" in warnings[0]
            and out.count("表示できない") == 2 and "## v1" in out and "## v2" not in out and "## v3" not in out
            and "{#v2-q-003}" not in out and "{#v3-q-010}" not in out)


def hook_misspelled_decision_table(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/decision_table.csv": "条件,結果\nA,B\n", "v2/Shared/decision_table.csv": "列,値\nx,y\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: decision_table -->", src="decision-table.md")
    return (len(warnings) == 1 and "v2/Shared/decision_table.csv: shared/decision_table.csv " + SPELLING in warnings[0]
            and "| 条件 | 結果 |" in out and "| 列 | 値 |" not in out and "## v2" not in out)


def hook_links_misspelled(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/Shared/qa.csv": QA_V2, "qa.md": "<!-- spec-loop: qa -->\n"})
    out, warnings = link(plugin, docs, "<p>Q-001 と Q-003</p>\n", "index.md")
    return (out == f"<p>{a('Q-001', 'qa.html#v1-q-001')} と Q-003</p>\n"
            and len(warnings) == 1 and "Q-003 は どの版の Q&A 表にも無い" in warnings[0])


def hook_both_spellings(plugin: Path, work: Path) -> bool:
    """区別する FS で綴りどおりと綴り違いが並ぶなら、綴りどおりを描き、綴り違いを警告する（区別しない FS では作れないので通す）。"""
    if not case_sensitive(work):
        return True
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v1/Shared/qa.csv": QA_V10})
    out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    numbers = qa_numbers_of(plugin, docs)
    return (len(warnings) == 1 and "v1/Shared/qa.csv" in warnings[0] and "{#v1-q-001}" in out and "{#v1-q-010}" not in out
            and numbers == [(1, {"Q-001", "Q-002"})])


def hook_unlisted(plugin: Path, work: Path) -> bool:
    """一覧を読めない版のフォルダ（実行の権限だけ）を通して綴りどおりの表に届くなら、警告して描かない（2 パス目の P2-1）。
    黙って描かないと、区別する FS でも綴りどおりの表が消える。CLI（`check-qa-csv.py` の `misspelled`）と同じく止める側。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/shared/qa.csv": QA_V2})
    (docs / "v2").chmod(0o311)
    try:
        out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
    finally:
        (docs / "v2").chmod(0o755)
    return (len(warnings) == 1 and "v2: 一覧を読めないので、shared/qa.csv の綴りを確かめられず読まない" in warnings[0]
            and "## v1" in out and "{#v2-q-003}" not in out)


def hook_unreachable(plugin: Path, work: Path) -> bool:
    """権限の無い版のフォルダ（0o000）の下は、綴りも在るかも確かめられないので、警告して描かない——例外で落ちない（#514 の狭いパスの F1）。
    陽性対照: 直す前のフックは `Path.is_file` で、Python 3.12 では `PermissionError` で落ち、3.14 では黙って飛ばした——どちらもこの試料で赤。
    Q&A 表のページと、本文の番号のリンク（`qa_numbers`）の両方を通す。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/shared/qa.csv": QA_V2, "qa.md": "<!-- spec-loop: qa -->\n"})
    (docs / "v2").chmod(0)
    try:
        out, warnings = render(plugin, docs, "<!-- spec-loop: qa -->")
        linked, link_warnings = link(plugin, docs, "<p>Q-001</p>\n", "index.md")
    finally:
        (docs / "v2").chmod(0o755)
    return (len(warnings) == 1 and "v2: 一覧を読めないので、shared/qa.csv の綴りを確かめられず読まない" in warnings[0]
            and "## v1" in out and "{#v2-q-003}" not in out
            and linked == f"<p>{a('Q-001', 'qa.html#v1-q-001')}</p>\n")


def hook_unlisted_decision_table(plugin: Path, work: Path) -> bool:
    """決定表のページも、一覧を読めない版のフォルダ（0o311）を通る表は警告して描かない（#514 の狭いパスの M3）。"""
    docs = work / "docs"
    write(docs, {"v1/shared/decision_table.csv": "条件,結果\nA,B\n", "v2/shared/decision_table.csv": "列,値\nx,y\n"})
    (docs / "v2").chmod(0o311)
    try:
        out, warnings = render(plugin, docs, "<!-- spec-loop: decision_table -->", src="decision-table.md")
    finally:
        (docs / "v2").chmod(0o755)
    return (len(warnings) == 1 and "v2: 一覧を読めないので、shared/decision_table.csv の綴りを確かめられず読まない" in warnings[0]
            and "| 条件 | 結果 |" in out and "| 列 | 値 |" not in out)


def qa_numbers_of(plugin: Path, docs: Path):
    return load_hook(plugin).qa_numbers(docs)


def link_site(work: Path) -> Path:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/shared/qa.csv": QA_V2, "v3/requirements/a.md": "# a\n",
                 "qa.md": "<!-- spec-loop: qa -->\n"})
    return docs


def site_files(docs: Path) -> SimpleNamespace:
    """MkDocs の `Files` の代わり。`qa.md` の `url_relative_to` は `use_directory_urls: false` の MkDocs と同じ値を返す
    （実際の MkDocs で同じになることは dev-loop の検証で見る——#324 の計画ファイル）。"""
    qa = SimpleNamespace(url="qa.html", url_relative_to=lambda other: posixpath.relpath(
        "qa.html", posixpath.dirname(other.src_path) or "."))
    return SimpleNamespace(get_file_from_path=lambda path: qa if path == "qa.md" and (docs / path).is_file() else None)


def link(plugin: Path, docs: Path, content: str, src: str, markdown: str = "本文\n", hook=None) -> tuple[str, list[str]]:
    """`on_page_markdown` に `markdown` を通してから、描いた HTML に見立てた `content` を `on_page_content` に通す。"""
    hook = hook or load_hook(plugin)
    page = SimpleNamespace(file=SimpleNamespace(src_path=src))
    config = {"docs_dir": str(docs)}
    with warnings_of() as stream:
        hook.on_page_markdown(markdown, page, config, None)
        out = hook.on_page_content(content, page, config, site_files(docs))
    return out, [line for line in stream.getvalue().splitlines() if line]


def a(number: str, href: str) -> str:
    return f'<a href="{href}">{number}</a>'


def hook_links(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    v2, w2 = link(plugin, docs, "<p>決定（Q-001）と Q-002・Q-003。</p>\n", "v2/requirements/a.md")
    v1, w1 = link(plugin, docs, "<p>Q-001 と Q-002。</p>\n", "v1/a.md")
    v3, w3 = link(plugin, docs, "<p>Q-002</p>\n", "v3/requirements/a.md")
    top, w0 = link(plugin, docs, "<p>Q-001 と Q-002</p>\n", "index.md")
    return (not (w2 or w1 or w3 or w0)
            and v2 == f"<p>決定（{a('Q-001', '../../qa.html#v1-q-001')}）と {a('Q-002', '../../qa.html#v2-q-002')}・"
                      f"{a('Q-003', '../../qa.html#v2-q-003')}。</p>\n"
            and v1 == f"<p>{a('Q-001', '../qa.html#v1-q-001')} と {a('Q-002', '../qa.html#v1-q-002')}。</p>\n"
            and v3 == f"<p>{a('Q-002', '../../qa.html#v2-q-002')}</p>\n"
            and top == f"<p>{a('Q-001', 'qa.html#v1-q-001')} と {a('Q-002', 'qa.html#v2-q-002')}</p>\n")


def hook_links_older_version(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    out, warnings = link(plugin, docs, "<p>Q-003</p>\n", "v1/a.md")
    return out == "<p>Q-003</p>\n" and len(warnings) == 1 and "Q-003" in warnings[0] and "v1〜v1" in warnings[0]


# 見出し（容れ物の中・大文字の要素名を含む）・コード・リンク・属性（値の中の > を含む）・コメント・CDATA・script などの中
LEFT_ALONE = """<h1 id="x">見出し Q-001</h1>
<H2>Q-002</H2>
<h6>Q-001</h6>
<div class="admonition note"><h3 id="q-001">Q-001 の決定</h3></div>
<blockquote><h2>Q-001</h2></blockquote>
<pre><code>Q-001
<span class="err">Q-002</span>
</code></pre>
<p><code>Q-001</code> と <a href="qa.html#v1-q-001">Q-001</a> と <a href="b.md">決定（<em>Q-002</em>）</a> と <img alt="Q-001" src="Q-001.png" /></p>
<p><kbd>Q-001</kbd> <samp>Q-002</samp> <textarea>Q-001</textarea></p>
<p title="Q-001 > Q-002" data-x='a > Q-002'>段落</p>
<!-- a > Q-001 -->
<![CDATA[ a > Q-001 ]]>
<script>var s = "<p>Q-001</p>";</script>
<style>/* Q-001 */</style>
"""


def hook_links_left_alone(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    out, warnings = link(plugin, docs, LEFT_ALONE, "index.md")
    return out == LEFT_ALONE and not warnings


def hook_links_after_left_alone(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    page = ("<h1>Q-001</h1>\n<p>Q-001</p>\n<pre><code>Q-001</code></pre>Q-002<a href=\"#\">x</a> Q-001<br/>Q-002"
            "<p></code>Q-001</p><code/>Q-002\n")
    out, warnings = link(plugin, docs, page, "index.md")
    q1, q2 = a("Q-001", "qa.html#v1-q-001"), a("Q-002", "qa.html#v2-q-002")
    return not warnings and out == (
        f"<h1>Q-001</h1>\n<p>{q1}</p>\n<pre><code>Q-001</code></pre>{q2}<a href=\"#\">x</a> {q1}<br/>{q2}"
        f"<p></code>{q1}</p><code/>{q2}\n")


def hook_links_unreadable(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    write(docs, {"v2/shared/qa.csv": "No,質問\nQ-003,x\n"})
    out, warnings = link(plugin, docs, "<p>Q-001 と Q-003</p>\n", "index.md")
    return (out == f"<p>{a('Q-001', 'qa.html#v1-q-001')} と Q-003</p>\n" and len(warnings) == 1
            and "Q-003" in warnings[0] and "読めない表は数えない" in warnings[0])


def hook_links_spaced_number(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    write(docs, {"v2/shared/qa.csv": QA_V2 + " Q-005,要求確定,空白,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"})
    out, warnings = link(plugin, docs, "<p>Q-005</p>\n", "index.md")
    return out == "<p>Q-005</p>\n" and len(warnings) == 1 and "Q-005" in warnings[0]


def hook_links_unknown(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    out, warnings = link(plugin, docs, "<p>Q-099 と Q-099 と Q-001</p>\n", "index.md")
    return (out == f"<p>Q-099 と Q-099 と {a('Q-001', 'qa.html#v1-q-001')}</p>\n" and len(warnings) == 1
            and "Q-099" in warnings[0] and "index.md" in warnings[0])


def hook_links_shape(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    write(docs, {"v4/shared/qa.csv": HEADER + "Q-0012,要求確定,四桁,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"
                 # 起票したループの印つきの番号（#278）
                 + "Q-S-012,仕様レビュー,印つき,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"})
    out, warnings = link(plugin, docs, "<p>XQ-001 Q-01 Q-001x Q-001-a Q-001_x Q-0012 a-Q-001 (Q-001)"
                         " Q-S-012 Q-X-001 Q-S012 Q-s-012 XQ-S-012 Q-S-012-a</p>\n", "index.md")
    return not warnings and out == (
        f"<p>XQ-001 Q-01 Q-001x Q-001-a Q-001_x {a('Q-0012', 'qa.html#v4-q-0012')} a-Q-001 ({a('Q-001', 'qa.html#v1-q-001')})"
        f" {a('Q-S-012', 'qa.html#v4-q-s-012')} Q-X-001 Q-S012 Q-s-012 XQ-S-012 Q-S-012-a</p>\n")


def hook_links_not_qa_page(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    hook = load_hook(plugin)
    qa, warnings = link(plugin, docs, "<p>Q-001 と Q-099</p>\n", "qa.md", "<!-- spec-loop: qa -->\n", hook)
    # 同じページから印を外したら掛かる（`mkdocs serve` で組み直したとき、前に記録した Q&A 表のページを覚えたままにしない）
    again, more = link(plugin, docs, "<p>Q-001</p>\n", "qa.md", hook=hook)
    return (not warnings and qa == "<p>Q-001 と Q-099</p>\n"
            and not more and again == f"<p>{a('Q-001', 'qa.html#v1-q-001')}</p>\n")


def hook_links_rendered(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    out, warnings = link(plugin, docs, "<table><tr><td>会員</td><td>Q-002</td></tr></table>\n", "v1/decision.md")
    return not warnings and out == f"<table><tr><td>会員</td><td>{a('Q-002', '../qa.html#v1-q-002')}</td></tr></table>\n"


def hook_links_no_qa_page(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1})
    out, warnings = link(plugin, docs, "<p>Q-001 と Q-099</p>\n", "index.md")
    return out == "<p>Q-001 と Q-099</p>\n" and not warnings


def merge_ignores_pages(plugin: Path, work: Path) -> bool:
    root = work / "repo"
    write(root / "docs", {"v1/shared/qa.csv": QA_V1})
    code, _ = run_init(plugin, root)
    proc = subprocess.run([sys.executable, "-I", str(plugin / "scripts" / "merge-versions.py"),
                           str(root / "docs"), str(work / "merged")], capture_output=True, text=True, check=False)
    merged = set(snapshot(work / "merged"))
    return code == 0 and proc.returncode == 0 and "shared/qa.csv" in merged and not any(
        name.endswith(("qa.md", "index.md")) for name in merged)



# 素の本文の URL の中の番号は変えない（#341）。`/`・`?id=`・`#` の前置き、日本語の直後の URL も。地の文の番号は変える（陽性対照）
BARE_URLS = ("https://ex.com/Q-001 と http://h/docs/Q-001.md と https://ex.com/?id=Q-001 と https://ex.com/#Q-001 と "
             "www.ex.com/Q-002 と 参照https://ex.com/a/Q-002 と")


# URL の後ろの全角の句読点・閉じ括弧・描いた HTML の実体参照で URL を終える。URL の直前の番号も URL に入れない（#376 の 1 パス目）
AFTER_URLS = ("（https://ex.com/a）。{q}で 、https://ex.com/b、{q} &lt;https://ex.com/c&gt;{q} https://ex.com/d&quot;{q} "
              "{q}https://ex.com/e https://ex.com/f. {q} https://ex.com/g\"{q} https://ex.com/h'{q} https://ex.com/i&#39;{q} "
              "「https://ex.com/j」{q} https://ex.com/k，{q} https://ex.com/l：{q} 【https://ex.com/m】{q} "
              "（https://ex.com/n）、https://ex.com/o/Q-002 と （https://ex.com/r）{q}")
# URL の中の全角の丸括弧（対）と、文字の区間の終わりの URL（#376 の 2 パス目）
INSIDE_URLS = ("https://ja.wikipedia.org/wiki/仕様（改訂）/Q-001 と https://ex.com/p/Q-001")


def hook_links_bare_url(plugin: Path, work: Path) -> bool:
    docs = link_site(work)
    out, warnings = link(plugin, docs, f"<p>{BARE_URLS}（Q-001）</p>\n", "index.md")
    after, warned = link(plugin, docs, f"<p>{AFTER_URLS.format(q='Q-001')}</p>\n", "index.md")
    inside, warned2 = link(plugin, docs, f"<p>{INSIDE_URLS}</p>\n<li>https://ex.com/q/Q-001</li>\n", "index.md")
    return (not warnings and out == f"<p>{BARE_URLS}（{a('Q-001', 'qa.html#v1-q-001')}）</p>\n"
            and not warned and after == f"<p>{AFTER_URLS.format(q=a('Q-001', 'qa.html#v1-q-001'))}</p>\n"
            and not warned2 and inside == f"<p>{INSIDE_URLS}</p>\n<li>https://ex.com/q/Q-001</li>\n")


def hook_decision_table(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/decision_table.csv": "\ufeff条件,結果\nA|x,<b>y</b>\n\n , \n",
                 "v2/requirements/a.md": "# a\n",
                 "v3/shared/decision_table.csv": "列1,列2,列3\n1,2\n4,5,6,7\n"})
    out, warnings = render(plugin, docs, "# 決定表\n\n<!-- spec-loop: decision_table -->\n", src="decision-table.md")
    v1, v3 = out.index("## v1"), out.index("## v3")
    return (not warnings and v1 < v3 and "## v2" not in out
            and "| 条件 | 結果 |\n| --- | --- |\n| A\\|x | &lt;b&gt;y&lt;/b&gt; |\n\n## v3" in out
            and "| 列1 | 列2 | 列3 |  |\n| --- | --- | --- | --- |\n| 1 | 2 |  |  |\n| 4 | 5 | 6 | 7 |\n" in out[v3:]
            and "<!-- spec-loop" not in out)


def hook_infra(plugin: Path, work: Path) -> bool:
    """基盤要件の表（#950）を、決定表と同じく版ごとに見出しの行どおりに描く。表の無い版は飛ばし、決定表は描かない。"""
    docs = work / "docs"
    write(docs, {"v1/shared/infra.csv": "\ufeff項目,決定,状態\n言語,Python 3.12,決定\nDBMS,<b>x</b>,未決定\n",
                 "v1/shared/decision_table.csv": "条件,結果\nA,B\n",
                 "v2/requirements/a.md": "# a\n"})
    out, warnings = render(plugin, docs, "# 基盤要件\n\n<!-- spec-loop: infra -->\n", src="infra.md")
    return (not warnings and "## v2" not in out and "| 条件 | 結果 |" not in out
            and "## v1\n\n| 項目 | 決定 | 状態 |\n| --- | --- | --- |\n| 言語 | Python 3.12 | 決定 |\n| DBMS | &lt;b&gt;x&lt;/b&gt; | 未決定 |\n" in out
            and "<!-- spec-loop" not in out)


def hook_infra_none(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/decision_table.csv": "条件,結果\nA,B\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: infra -->", src="infra.md")
    return not warnings and "基盤要件の表（`docs/v<n>/shared/infra.csv`）はまだ無い" in out and "| 条件 |" not in out


def hook_misspelled_infra(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/infra.csv": "項目,決定\n言語,Python\n", "v2/Shared/infra.csv": "列,値\nx,y\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: infra -->", src="infra.md")
    return (len(warnings) == 1 and "v2/Shared/infra.csv: shared/infra.csv " + SPELLING in warnings[0]
            and "| 項目 | 決定 |" in out and "| 列 | 値 |" not in out and "## v2" not in out)


# 雛形の基盤要件のページ（#950）——在って、印を持ち、空の根に写る
def init_infra_page(plugin: Path, work: Path) -> bool:
    page = plugin / "templates" / "mkdocs" / "docs" / "infra.md"
    if not page.is_file() or "<!-- spec-loop: infra -->" not in page.read_text(encoding="utf-8"):
        return False
    root = work / "root"
    root.mkdir(parents=True)
    code, _ = run_init(plugin, root)
    copied = root / "docs" / "infra.md"
    return code == 0 and copied.is_file() and copied.read_bytes() == page.read_bytes()


def hook_glossary(plugin: Path, work: Path) -> bool:
    """用語集（#1164）を、決定表と同じく版ごとに見出しの行どおりに描く。表の無い版は飛ばし、基盤要件の表は描かない。"""
    docs = work / "docs"
    write(docs, {"v1/shared/glossary.csv": "\ufeff用語,意味,使わない言い方,決めた人,決めた日\n受注,<b>注文</b>を受けたもの,注文・オーダー,業務部長,2026-11-01\n",
                 "v1/shared/infra.csv": "項目,決定,状態\n言語,Python,決定\n",
                 "v2/requirements/a.md": "# a\n"})
    out, warnings = render(plugin, docs, "# 用語集\n\n<!-- spec-loop: glossary -->\n", src="glossary.md")
    return (not warnings and "## v2" not in out and "| 項目 | 決定 | 状態 |" not in out
            and "## v1\n\n| 用語 | 意味 | 使わない言い方 | 決めた人 | 決めた日 |\n| --- | --- | --- | --- | --- |\n"
                "| 受注 | &lt;b&gt;注文&lt;/b&gt;を受けたもの | 注文・オーダー | 業務部長 | 2026-11-01 |\n" in out
            and "<!-- spec-loop" not in out)


def hook_glossary_none(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/infra.csv": "項目,決定\n言語,Python\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: glossary -->", src="glossary.md")
    return not warnings and "用語集（`docs/v<n>/shared/glossary.csv`）はまだ無い" in out and "| 項目 |" not in out


def hook_misspelled_glossary(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/glossary.csv": "用語,意味\n受注,a\n", "v2/Shared/glossary.csv": "列,値\nx,y\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: glossary -->", src="glossary.md")
    return (len(warnings) == 1 and "v2/Shared/glossary.csv: shared/glossary.csv " + SPELLING in warnings[0]
            and "| 用語 | 意味 |" in out and "| 列 | 値 |" not in out and "## v2" not in out)


# 雛形の用語集のページ（#1164）——在って、印を持ち、空の根に写る
def init_glossary_page(plugin: Path, work: Path) -> bool:
    page = plugin / "templates" / "mkdocs" / "docs" / "glossary.md"
    if not page.is_file() or "<!-- spec-loop: glossary -->" not in page.read_text(encoding="utf-8"):
        return False
    root = work / "root"
    root.mkdir(parents=True)
    code, _ = run_init(plugin, root)
    copied = root / "docs" / "glossary.md"
    return code == 0 and copied.is_file() and copied.read_bytes() == page.read_bytes()


# UI モック（#952）——各版の requirements/mocks/ の HTML と React の入口へのリンクを、版ごとの節に描く
MOCK_HTML = "v1/requirements/mocks/受注 入力.html"
MOCK_REACT = "v1/requirements/mocks/在庫/index.html"


def mock_link(target: str) -> str:
    return urllib.parse.quote(target)


def hook_mocks(plugin: Path, work: Path) -> bool:
    """HTML（1 ファイル）と React（入口の index.html）を版ごとに描く。`.` で始まる名前は読まず、モックの無い版は飛ばす。名前は URL に符号化する。"""
    docs = work / "docs"
    write(docs, {MOCK_HTML: "<p>受注</p>\n", MOCK_REACT: "<div id=root></div>\n", "v1/requirements/mocks/在庫/App.jsx": "x\n",
                 "v1/requirements/mocks/.DS_Store": "x", "v1/requirements/mocks/.draft/index.html": "x\n",
                 "v1/requirements/mocks/消した/.DS_Store": "x",  # モックを消した跡（macOS）は無いのと同じ——警告しない
                 "v1/requirements/mocks/消した/components/.DS_Store": "x",  # 下のフォルダの跡も同じ（2 パス目の CR2-1）
                 "v1/requirements/mocks/部品だけ/components/Row.jsx": "x\n",  # 下に実物があれば、入口が無いと警告する
                 "v2/requirements/mocks/在庫/index.html": "v2\n", "v2/requirements/mocks/在庫/App.jsx": "v2\n",
                 "v3/requirements/a.md": "# a\n"})
    out, warnings = render(plugin, docs, "# UI モック\n\n<!-- spec-loop: mocks -->\n", src="mocks.md")
    v2 = out.find("## v2")
    return (len(warnings) == 1 and "v1/requirements/mocks/部品だけ: 入口の index.html が無い" in warnings[0] and "## v3" not in out and v2 > out.find("## v1") >= 0
            and f"| [受注 入力]({mock_link(MOCK_HTML)}) | HTML |" in out[:v2]
            and f"| [在庫]({mock_link(MOCK_REACT)}) | React（ディレクトリ） |" in out[:v2]
            and f"| [在庫]({mock_link('v2/requirements/mocks/在庫/index.html')}) | React（ディレクトリ） |" in out[v2:]
            and "受注" not in out[v2:] and "DS_Store" not in out and "消した" not in out and "draft" not in out and "App.jsx" not in out
            and "<!-- spec-loop" not in out)


def hook_mocks_subdir_page(plugin: Path, work: Path) -> bool:
    """印を版の外の下のページ（sub/page.md）に書いても、リンクはそのページからの相対になる。"""
    docs = work / "docs"
    write(docs, {MOCK_HTML: "<p>受注</p>\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: mocks -->", src="sub/page.md")
    return not warnings and f"| [受注 入力]({mock_link('../' + MOCK_HTML)}) | HTML |" in out


def hook_mocks_none(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/requirements/a.md": "# a\n", "v1/requirements/flows/受注.svg": "<svg/>\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: mocks -->", src="mocks.md")
    return not warnings and "UI モック（`docs/v<n>/requirements/mocks/`）はまだ無い" in out and "| モック |" not in out


def hook_mocks_problems(plugin: Path, work: Path) -> bool:
    """入口の index.html が無い React のディレクトリ（綴りだけ違う Index.html も）・.html でないファイルは、警告してリンクにしない。正しいモックは描く。"""
    docs = work / "docs"
    write(docs, {"v1/requirements/mocks/a.html": "<p>a</p>\n", "v1/requirements/mocks/在庫/App.jsx": "x\n",
                 "v1/requirements/mocks/注文/Index.html": "x\n", "v1/requirements/mocks/画面.png": "x"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: mocks -->", src="mocks.md")
    return (len(warnings) == 3 and sum("入口の index.html が無い" in w for w in warnings) == 2
            and any("v1/requirements/mocks/画面.png: UI モックの形でない" in w for w in warnings)
            and f"| [a]({mock_link('v1/requirements/mocks/a.html')}) | HTML |" in out
            and "[在庫]" not in out and "[注文]" not in out and "[画面]" not in out)


def hook_misspelled_mocks(plugin: Path, work: Path) -> bool:
    """綴りだけ違う `Requirements/mocks/` は警告して描かない。綴りどおりの版は描く。"""
    docs = work / "docs"
    write(docs, {MOCK_HTML: "<p>受注</p>\n", "v2/Requirements/mocks/b.html": "<p>b</p>\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: mocks -->", src="mocks.md")
    return (len(warnings) == 1 and "v2/Requirements/mocks: requirements/mocks " + SPELLING in warnings[0]
            and "[受注 入力]" in out and "[b]" not in out and "## v2" not in out)


# 雛形の UI モックのページ（#952）——在って、印を持ち、空の根に写る
def init_mocks_page(plugin: Path, work: Path) -> bool:
    page = plugin / "templates" / "mkdocs" / "docs" / "mocks.md"
    if not page.is_file() or "<!-- spec-loop: mocks -->" not in page.read_text(encoding="utf-8"):
        return False
    root = work / "root"
    root.mkdir(parents=True)
    code, _ = run_init(plugin, root)
    copied = root / "docs" / "mocks.md"
    return code == 0 and copied.is_file() and copied.read_bytes() == page.read_bytes()


def hook_decision_table_none(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1})
    out, warnings = render(plugin, docs, "<!-- spec-loop: decision_table -->")
    return not warnings and "決定表（`docs/v<n>/shared/decision_table.csv`）はまだ無い" in out


def hook_decision_table_unreadable(plugin: Path, work: Path) -> bool:
    docs = work / "docs"
    (docs / "v1" / "shared").mkdir(parents=True)
    (docs / "v1" / "shared" / "decision_table.csv").write_bytes(b"\xff\xfe")
    (docs / "v2" / "shared").mkdir(parents=True)
    (docs / "v2" / "shared" / "decision_table.csv").write_text(" , \n条件,結果\nA,B\n", encoding="utf-8")
    (docs / "v3" / "shared").mkdir(parents=True)
    (docs / "v3" / "shared" / "decision_table.csv").write_text("", encoding="utf-8")
    out, warnings = render(plugin, docs, "<!-- spec-loop: decision_table -->")
    return (len(warnings) == 3 and "v1/shared/decision_table.csv" in warnings[0]
            and "v2/shared/decision_table.csv: 見出しの行が無い" in warnings[1]
            and "v3/shared/decision_table.csv: 見出しの行が無い" in warnings[2]
            and out.count("表示できない") == 3 and "| 条件 | 結果 |" not in out)


# 雛形の決定表のページ（I4）——在って、印を持ち、空の根に写る（#376 の 1 パス目）
def init_decision_table_page(plugin: Path, work: Path) -> bool:
    page = plugin / "templates" / "mkdocs" / "docs" / "decision-table.md"
    if not page.is_file() or "<!-- spec-loop: decision_table -->" not in page.read_text(encoding="utf-8"):
        return False
    root = work / "root"
    root.mkdir(parents=True)
    code, _ = run_init(plugin, root)
    copied = root / "docs" / "decision-table.md"
    return code == 0 and copied.is_file() and copied.read_bytes() == page.read_bytes()


# ---- レビューの目次（#1795）----

# Issue #1795 と親 #1633 の「レビュー成果物」の 2 の並び（本体の REVIEW_ITEMS と別に書く——本体の写しから作らない）
REVIEW_ORDER = ["概要", "機能", "UI とモック", "データ構造", "権限", "外部連携", "業務フロー", "運用フロー", "システム構成",
                "移行", "受入", "範囲の外", "費用とスケジュール", "前の版からの変更"]
NOT_YET = "表が無い（未検討）"


def section_of(out: str, title: str) -> str:
    """レビューの目次の出力から、項目 `title` の節（次の項目の見出しの手前まで）を切り出す。"""
    start = out.index(f"\n## {title} {{#")
    following = out.find("\n## ", start + 1)
    return out[start:following if following >= 0 else len(out)]


def review_from_template(plugin: Path, work: Path) -> bool:
    """雛形を写した正本で、並びの目次が出る（A1）——空の根に init-mkdocs.py で写し、写した docs/review.md を写したフックで描く。
    目次の 14 項目がこの順で、目次の各リンクのアンカーが同じ順の見出しに付いている。表紙から目次へリンクする。"""
    root = work / "repo"
    root.mkdir(parents=True)
    code, _ = run_init(plugin, root)
    page = root / "docs" / "review.md"
    if code != 0 or not page.is_file() or "(review.md)" not in (root / "docs" / "index.md").read_text(encoding="utf-8"):
        return False
    write(root / "docs", {"v1/requirements/roles.csv": "ロール,操作\n担当,登録\n"})
    hook = copy_plugin(work / "copied-hook")
    shutil.copyfile(root / SPOT / "hooks" / "spec_loop_pages.py", hook / HOOK)  # 写した正本のフックで描く（置き場所は既定の docs/_spec-loop。#1945）
    out, warnings = render(hook, root / "docs", page.read_text(encoding="utf-8"), src="review.md")
    toc = [line for line in out.splitlines() if line[:1].isdigit() and ". [" in line]
    titles = [line.split(". [", 1)[1].split("](", 1)[0] for line in toc]
    anchors = [line.rsplit("](#", 1)[1].rstrip(")") for line in toc]
    headings = [line for line in out.splitlines() if line.startswith("## ")]
    return (not warnings and titles == REVIEW_ORDER and len(set(anchors)) == len(REVIEW_ORDER)
            and headings == [f"## {title} {{#{anchor}}}" for title, anchor in zip(REVIEW_ORDER, anchors)]
            and out.index(toc[-1]) < out.index(headings[0]) and "<!-- spec-loop" not in out)


def review_not_yet(plugin: Path, work: Path) -> bool:
    """表を置いていない項目は「表が無い（未検討）」と出る（A2）。陽性対照: 同じ項目に表を置くと消え、表が出る。"""
    bare = work / "bare" / "docs"
    write(bare, {"v1/spec/x.md": "# x\n"})
    out, warnings = render(plugin, bare, "<!-- spec-loop: review -->", src="review.md")
    placed = work / "placed" / "docs"
    write(placed, {"v1/spec/x.md": "# x\n", "v1/requirements/roles.csv": "ロール,操作\n担当,<b>登録</b>\n"})
    out2, warnings2 = render(plugin, placed, "<!-- spec-loop: review -->", src="review.md")
    roles, roles2 = section_of(out, "権限"), section_of(out2, "権限")
    tables = [title for title in REVIEW_ORDER if title not in ("UI とモック", "業務フロー", "範囲の外", "前の版からの変更")]
    return (not warnings and not warnings2 and all(NOT_YET in section_of(out, title) for title in tables)
            and "### `requirements/roles.csv`\n\n" + NOT_YET in roles and "| ロール |" not in roles
            and NOT_YET not in roles2 and "#### v1\n\n| ロール | 操作 |\n| --- | --- |\n| 担当 | &lt;b&gt;登録&lt;/b&gt; |" in roles2
            and section_of(out2, "移行").count(NOT_YET) == 1
            and "画面の表が無い（未検討）" in section_of(out, "UI とモック") and "モックが無い（未検討）" in section_of(out, "UI とモック")
            and "図が無い（未検討）" in section_of(out, "業務フロー") and "文書が無い（未検討）" in section_of(out, "範囲の外")
            and "前の版が無い（v1 だけ）" in section_of(out, "前の版からの変更"))


def review_pages(plugin: Path, work: Path) -> bool:
    """表示用のページを持つ表は、ページがサイトに在ればリンクにし（表は描かない）、無ければ表を描く。リンクは印のページからの相対。"""
    with_page = work / "with" / "docs"
    write(with_page, {"v1/shared/glossary.csv": "用語,意味\n受注,a\n", "glossary.md": "<!-- spec-loop: glossary -->\n"})
    out, warnings = render(plugin, with_page, "<!-- spec-loop: review -->", src="sub/review.md")
    without = work / "without" / "docs"
    write(without, {"v1/shared/glossary.csv": "用語,意味\n受注,a\n"})
    out2, warnings2 = render(plugin, without, "<!-- spec-loop: review -->", src="review.md")
    overview, overview2 = section_of(out, "概要"), section_of(out2, "概要")
    return (not warnings and not warnings2 and "[表示用のページ](../glossary.md)" in overview and "| 用語 |" not in overview
            and "| 用語 | 意味 |" in overview2 and "表示用のページ" not in overview2
            and "[表示用のページ]" not in section_of(out, "機能"))


def review_links(plugin: Path, work: Path) -> bool:
    """図・文書・画面の仕様書・業務フローの書き出しは、在る版ごとにページからの相対のリンクにする。書き出しの無い .bpmn は名指す。
    モックは、手で書いたモックか画面の表があればモックのページへリンクし、ページが無ければそう書く。"""
    docs = work / "docs"
    write(docs, {"v2/requirements/er.svg": "<svg/>\n", "v1/spec/scope.md": "# 範囲\n",
                 "v1/requirements/flows/受注.bpmn": "x", "v1/requirements/flows/受注.svg": "<svg/>\n",
                 "v1/requirements/flows/出荷.bpmn": "x", "v1/requirements/flows/.DS_Store": "x",
                 "v1/requirements/screens/S01.md": "# S01\n", "v1/requirements/screens/data/screens.csv": "画面ID\n",
                 "v1/requirements/screens/templates/spec.md": "# t\n", "mocks.md": "<!-- spec-loop: mocks -->\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: review -->", src="sub/review.md")
    nomock = work / "nomock" / "docs"
    write(nomock, {"v1/requirements/mocks/a.html": "<p>a</p>\n"})
    out2, warnings2 = render(plugin, nomock, "<!-- spec-loop: review -->", src="review.md")
    ui = section_of(out, "UI とモック")
    return (not warnings and not warnings2
            and "[v2](../v2/requirements/er.svg)" in section_of(out, "データ構造") and "[v1](../v1/spec/scope.md)" in section_of(out, "範囲の外")
            and f"[受注]({mock_link('../v1/requirements/flows/受注.svg')})・出荷.bpmn（書き出しの `.svg` が無い）" in section_of(out, "業務フロー")
            and "DS_Store" not in out
            and "- v1: [S01](../v1/requirements/screens/S01.md)\n" in ui and "spec" not in ui.split("S01.md)", 1)[1].split("###", 1)[0]
            and "[UI モックのページ](../mocks.md)" in ui
            and "UI モックのページ（`mocks.md`）がサイトに無い" in section_of(out2, "UI とモック")
            and "モックが無い" not in section_of(out2, "UI とモック"))


def review_changes(plugin: Path, work: Path) -> bool:
    """前の版からの変更——v2 以降の版ごとに置いたものの一覧と removed.csv の表。v1 は数えない。陽性対照: v1 だけなら「前の版が無い」。"""
    docs = work / "docs"
    write(docs, {"v1/requirements/features.csv": "id\nF1\n", "v2/requirements/features.csv": "id\nF2\n",
                 "v2/spec/scope.md": "# s\n", "v2/.DS_Store": "x", "v2/removed.csv": "種類,対象\n機能,F9\n",
                 "v3/shared/qa.csv": HEADER, "v3/removed.csv": "種類,対象\n機能,F8\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: review -->", src="review.md")
    changes = section_of(out, "前の版からの変更")
    v2, v3 = changes.find("### v2"), changes.find("### v3")
    return (not warnings and "### v1" not in changes and 0 <= v2 < v3
            and "置いたもの（足した・変えたもの）: 2 件\n\n- `requirements/features.csv`\n- `spec/scope.md`\n" in changes[v2:v3]
            and "| 種類 | 対象 |\n| --- | --- |\n| 機能 | F9 |" in changes[v2:v3] and "DS_Store" not in changes
            and "置いたもの（足した・変えたもの）: 1 件\n\n- `shared/qa.csv`\n" in changes[v3:] and "F8" not in changes[v2:v3]
            and "| 機能 | F8 |" in changes[v3:] and "F9" not in changes[v3:]
            and "前の版が無い" not in changes)


def review_misspelled(plugin: Path, work: Path) -> bool:
    """綴りだけ違う名前で届く表は、警告して「表が無い（未検討）」のままにする（黙って描かない・黙って未検討にしない）。綴りどおりの表は描く。"""
    docs = work / "docs"
    write(docs, {"v1/Shared/nfr.csv": "No,種類\n1,性能\n", "v1/requirements/roles.csv": "ロール\n担当\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: review -->", src="review.md")
    system = section_of(out, "システム構成")
    return (len(warnings) == 1 and "v1/Shared/nfr.csv: shared/nfr.csv " + SPELLING in warnings[0]
            and "### `shared/nfr.csv`\n\n!!! warning" in system and system.split("### `shared/nfr.csv`", 1)[1].count(NOT_YET) == 1
            and "| No | 種類 |" not in system and "| ロール |" in section_of(out, "権限"))


def review_misspelled_mocks(plugin: Path, work: Path) -> bool:
    """UI モックの出どころでも、綴りだけ違う `Requirements/mocks/` は警告する（黙って「モックが無い」と読まない。#1795 の 1 パス目 CR1-2）。"""
    docs = work / "docs"
    write(docs, {"v1/Requirements/mocks/a.html": "<p>a</p>\n"})
    out, warnings = render(plugin, docs, "<!-- spec-loop: review -->", src="review.md")
    return (len(warnings) == 1 and "v1/Requirements/mocks: requirements/mocks " + SPELLING in warnings[0]
            and "!!! warning" in section_of(out, "UI とモック"))


# 雛形のレビューの目次のページ（#1795）——在って、印を持ち、空の根に写る
def init_review_page(plugin: Path, work: Path) -> bool:
    page = plugin / "templates" / "mkdocs" / "docs" / "review.md"
    if not page.is_file() or "<!-- spec-loop: review -->" not in page.read_text(encoding="utf-8"):
        return False
    root = work / "root"
    root.mkdir(parents=True)
    code, _ = run_init(plugin, root)
    copied = root / "docs" / "review.md"
    return code == 0 and copied.is_file() and copied.read_bytes() == page.read_bytes()


# ---- ほかのプラグインのフックを登録する口（#1098）----

PLUGIN_HOOK = "spec_loop_plugins"
REGISTERED = "hooks/spec_loop_plugins/"
# 空の根では spec-loop の置き場所の既定の下（#1945）。直下に spec-loop のフックが在る根（旧の置き場所）は REGISTERED のまま
NEW_REGISTERED = f"{SPOT}/{REGISTERED}"
# 登録の口を使わない空の根で、今（#1098 の前）の init-mkdocs.py が出す行（受入基準 4。写すファイルの一覧が変われば変わる）
EXPECTED_EMPTY = ["写した: docs/decision-table.md", "写した: docs/glossary.md", "写した: docs/index.md", "写した: docs/infra.md", "写した: docs/mocks.md",
                  "写した: docs/qa.md", "写した: docs/review.md", "写した: .gitignore", f"写した: {SPOT}/hooks/spec_loop_pages.py", "写した: pyproject.toml", "写した: mkdocs.yml"]


def hook_file(work: Path, name: str, body: str) -> Path:
    path = work / "plugin-hooks" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def lines_of(out: str, root: Path) -> list[str]:
    return [line.replace(str(root), "ROOT") for line in out.splitlines() if line]


def init_unregistered_output(plugin: Path, work: Path) -> bool:
    """登録の口を使わない根で、出す行と写すファイルが今と同じ（受入基準 4）——空の根・設定が在る根・--dry-run。"""
    empty = work / "empty"
    empty.mkdir(parents=True)
    code, out = run_init(plugin, empty)
    config = work / "config"
    write(config, {"mkdocs.yml": "site_name: 既存\n"})
    code2, out2 = run_init(plugin, config)
    dry = work / "dry"
    dry.mkdir()
    code3, out3 = run_init(plugin, dry, "--dry-run")
    return (code == code2 == code3 == 0 and lines_of(out, empty) == EXPECTED_EMPTY
            and lines_of(out2, config) == ["ROOT/mkdocs.yml が既にある。何も写さない（プロジェクトの設定に従う）"]
            and lines_of(out3, dry) == [line.replace("写した: ", "写す（--dry-run なので書かない）: ") for line in EXPECTED_EMPTY]
            and sorted(snapshot(empty)) == sorted(set(snapshot(empty)) - {NEW_REGISTERED.rstrip("/")}) and not (empty / NEW_REGISTERED).exists())


def init_hook_register(plugin: Path, work: Path) -> bool:
    """空の根に --hook を渡すと、雛形を写してから登録する（バイトどおり）。"""
    root = work / "repo"
    root.mkdir(parents=True)
    hook = hook_file(work, "screen_spec_pages.py", "X = 1\n")
    code, out = run_init(plugin, root, "--hook", str(hook))
    return (code == 0 and (root / NEW_REGISTERED / hook.name).read_bytes() == hook.read_bytes() and (root / "mkdocs.yml").is_file()
            and f"登録した: {NEW_REGISTERED}{hook.name}" in out and "注意:" not in out)


def init_hook_config_exists(plugin: Path, work: Path) -> bool:
    """設定が在る根でも登録だけはする。mkdocs.yml・在るファイルは変えない。"""
    root = work / "repo"
    write(root, {"mkdocs.yml": "site_name: 既存\nhooks:\n  - hooks/spec_loop_pages.py\n"})
    (root / "hooks").mkdir()
    shutil.copyfile(plugin / HOOK, root / "hooks" / "spec_loop_pages.py")
    before = snapshot(root)
    hook = hook_file(work, "screen_spec_pages.py", "X = 1\n")
    code, out = run_init(plugin, root, "--hook", str(hook))
    after = snapshot(root)
    added = set(after) - set(before)
    return (code == 0 and all(after[k] == v for k, v in before.items()) and added == {REGISTERED + hook.name}
            and "雛形は写さない" in out and "注意:" not in out)


def init_hook_rerun_keeps(plugin: Path, work: Path) -> bool:
    """登録した後に init-mkdocs.py を回し直しても登録は消えない（受入基準 1）——設定が在る根・設定を消した根（雛形を写し直す）・
    中身の違うファイルを --hook・--dry-run。mkdocs.yml を書き換えない。"""
    root = work / "repo"
    root.mkdir(parents=True)
    hook = hook_file(work, "screen_spec_pages.py", "X = 1\n")
    code, _ = run_init(plugin, root, "--hook", str(hook))
    registered = root / NEW_REGISTERED / hook.name
    kept = registered.read_bytes()
    config = (root / "mkdocs.yml").read_bytes()
    results = [code == 0]
    code, _ = run_init(plugin, root)
    results.append(code == 0 and registered.read_bytes() == kept and (root / "mkdocs.yml").read_bytes() == config)
    other = hook_file(work / "other", "screen_spec_pages.py", "X = 2\n")
    code, out = run_init(plugin, root, "--hook", str(other))
    results.append(code == 0 and registered.read_bytes() == kept and "中身が" in out and (root / "mkdocs.yml").read_bytes() == config)
    code, _ = run_init(plugin, root, "--dry-run", "--hook", str(other))
    results.append(code == 0 and registered.read_bytes() == kept)
    (root / "mkdocs.yml").unlink()
    code, out = run_init(plugin, root)
    results.append(code == 0 and registered.read_bytes() == kept and "写した: mkdocs.yml" in out)
    return all(results)


def init_hook_refused(plugin: Path, work: Path) -> bool:
    """受けない名前・読めないフック・同じ名前の 2 つは 2 で、何も写さない。"""
    results = []
    for index, (name, body) in enumerate((("screen-spec.py", "X = 1\n"), ("_hidden.py", "X = 1\n"), ("hook.txt", "X\n"))):
        root = work / f"r{index}"
        root.mkdir(parents=True)
        code, _ = run_init(plugin, root, "--hook", str(hook_file(work / f"h{index}", name, body)))
        results.append(code == 2 and snapshot(root) == {})
    root = work / "missing"
    root.mkdir()
    code, _ = run_init(plugin, root, "--hook", str(work / "nope.py"))
    results.append(code == 2 and snapshot(root) == {})
    root = work / "twice"
    root.mkdir()
    code, _ = run_init(plugin, root, "--hook", str(hook_file(work / "a", "x.py", "X\n")), "--hook", str(hook_file(work / "b", "x.py", "Y\n")))
    results.append(code == 2 and snapshot(root) == {})
    return all(results)


def init_hook_old_port(plugin: Path, work: Path) -> bool:
    """登録が在るのに、正本のフックが口を持たない・mkdocs.yml がフックを指していないなら言う（直さない）。登録の無い根では言わない。"""
    root = work / "repo"
    old = (plugin / HOOK).read_text(encoding="utf-8").replace(PLUGIN_HOOK, "nothing_here")
    write(root, {"mkdocs.yml": "site_name: 既存\n", "hooks/spec_loop_pages.py": old})
    code0, out0 = run_init(plugin, root)
    hook = hook_file(work, "screen_spec_pages.py", "X = 1\n")
    code, out = run_init(plugin, root, "--hook", str(hook))
    code2, out2 = run_init(plugin, root)
    return (code0 == code == code2 == 0 and "注意:" not in out0 and "登録の口を持たない" in out and "指していない" in out
            and "登録の口を持たない" in out2 and (root / "hooks" / "spec_loop_pages.py").read_text(encoding="utf-8") == old)


def project_hook(plugin: Path, root: Path, registered: dict[str, str] | None = None):
    """正本の根に雛形のフックを写し（init-mkdocs.py の形）、登録のファイルを置いて、正本のフックを読み込む。"""
    (root / "hooks").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(plugin / HOOK, root / "hooks" / "spec_loop_pages.py")
    for name, body in (registered or {}).items():
        write(root / "hooks" / PLUGIN_HOOK, {name: body})
    spec = importlib.util.spec_from_file_location(f"project_hook_{abs(hash(str(root)))}", root / "hooks" / "spec_loop_pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PLUGIN_A = """
def on_page_markdown(markdown, page, config, files):
    return markdown + "\\nA:" + page.file.src_path
def on_files(files, config):
    return files + ["A"]
def on_page_content(html, page, config, files):
    return html + "<A>"
def on_post_build(config):
    config["calls"].append("A")
"""
PLUGIN_B = """
def on_page_markdown(markdown, page, config, files):
    return markdown + "\\nB"
def on_files(files, config):
    return None  # 受けた値のまま
def on_post_build(config):
    config["calls"].append("B")
"""


def hook_port_dispatch(plugin: Path, work: Path) -> bool:
    """登録したフックに、spec-loop の処理の後で、名前の順にイベントを渡す（返した値を次へ。None は受けた値のまま）。mkdocs.yml を書かない。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1})
    hook = project_hook(plugin, work, {"b_second.py": PLUGIN_B, "a_first.py": PLUGIN_A, "_skip.py": "raise RuntimeError(\"読んではならない\")", "note.txt": "x"})
    config = {"docs_dir": str(docs), "calls": []}
    page = SimpleNamespace(file=SimpleNamespace(src_path="qa.md"))
    with warnings_of() as stream:
        out = hook.on_page_markdown("<!-- spec-loop: qa -->\n", page, config, None)
        files = hook.on_files(["x"], config=config)
        hook.on_post_build(config=config)
    return (out.endswith("\nA:qa.md\nB") and "## v1" in out and "Q-001" in out and files == ["x", "A"] and config["calls"] == ["A", "B"]
            and not stream.getvalue() and not (work / "mkdocs.yml").exists())


def hook_port_broken(plugin: Path, work: Path) -> bool:
    """読み込めない登録は警告して飛ばし、ほかの登録と spec-loop の印は描く。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1})
    hook = project_hook(plugin, work, {"a_broken.py": "def on_page_markdown(:\n", "b_ok.py": PLUGIN_B})
    page = SimpleNamespace(file=SimpleNamespace(src_path="qa.md"))
    with warnings_of() as stream:
        out = hook.on_page_markdown("<!-- spec-loop: qa -->\n", page, {"docs_dir": str(docs)}, None)
    warnings = [line for line in stream.getvalue().splitlines() if line]
    return len(warnings) == 1 and "a_broken.py: 読み込めないので飛ばす" in warnings[0] and out.endswith("\nB") and "## v1" in out


PLUGIN_MOCKS = """
def spec_loop_mocks(docs_dir):
    return [{"version": 1, "name": "画面モック（生成）", "path": "mock/v1/index.html", "kind": "生成"},
            {"version": 2, "problem": "作れない理由"},
            {"version": 3, "name": "画面", "path": "mock/v3/index.html", "kind": "生成"},
            {"version": 1, "name": "外", "path": "../x.html", "kind": "生成"},
            {"name": "版が無い"}]
"""


def hook_port_mocks(plugin: Path, work: Path) -> bool:
    """登録したフックの spec_loop_mocks の行を、手で書いたモックと同じ版の節に足す（受入基準 2 の spec-loop の側）。
    作れなかった理由・形の違う行・docs に無い版は警告と注意書き。"""
    docs = work / "docs"
    write(docs, {MOCK_HTML: "<p>受注</p>\n", "v2/requirements/a.md": "# a\n"})
    hook = project_hook(plugin, work, {"screen.py": PLUGIN_MOCKS})
    with warnings_of() as stream:
        page = SimpleNamespace(file=SimpleNamespace(src_path="sub/mocks.md"))
        out = hook.on_page_markdown("<!-- spec-loop: mocks -->\n", page, {"docs_dir": str(docs)}, None)
    warnings = [line for line in stream.getvalue().splitlines() if line]
    v1, v2 = out.find("## v1"), out.find("## v2")
    return (0 <= v1 < v2 and "| [画面モック（生成）](../mock/v1/index.html) | 生成 |" in out[v1:v2]
            and f"| [受注 入力]({urllib.parse.quote('../' + MOCK_HTML)}) | HTML |" in out[v1:v2]
            and "作れない理由" in out[v2:] and "../x.html" in out and "docs/v3/ が無い" in out and len(warnings) == 4
            and "版の番号（version）が無い" in out)


def hook_port_none(plugin: Path, work: Path) -> bool:
    """登録が無ければ（ディレクトリが無い・空）、描くページは雛形のフックをそのまま読み込んだときと同じ（受入基準 4 のページの側）。"""
    docs = work / "docs"
    write(docs, {"v1/shared/qa.csv": QA_V1, "v2/shared/qa.csv": QA_V2, MOCK_HTML: "<p>x</p>\n"})
    page = SimpleNamespace(file=SimpleNamespace(src_path="mocks.md"))
    markdown = "<!-- spec-loop: qa -->\n<!-- spec-loop: mocks -->\n"
    base = load_hook(plugin).on_page_markdown(markdown, page, {"docs_dir": str(docs)}, None)
    absent = project_hook(plugin, work / "absent").on_page_markdown(markdown, page, {"docs_dir": str(docs)}, None)
    (work / "empty" / "hooks" / PLUGIN_HOOK).mkdir(parents=True)
    empty = project_hook(plugin, work / "empty").on_page_markdown(markdown, page, {"docs_dir": str(docs)}, None)
    files = project_hook(plugin, work / "files").on_files(["x"], config={})
    return base == absent == empty and "## v2" in base and files == ["x"]


CASES = {
    "空の根には雛形をすべて写す": init_empty,
    "mkdocs.yml が在れば何も写さない": init_config_exists,
    "mkdocs.yaml が在っても何も写さない": init_config_yaml,
    "mkdocs.yml は最後に写す": init_config_last,
    "親がファイルなら 2 で止まり、直せば残りが写る": init_parent_is_file,
    "途中で書けなくても切れたファイルを残さず、直せば残りが写る": init_cut_off,
    "リンクを作れなくても雛形をすべて写す": init_no_link,
    "リンクを作れないとき、確かめた後に作られたファイルは上書きしない": init_no_link_race,
    "リンクを作れないとき、途中で書けなくても切れたファイルを残さない": init_no_link_cut_off,
    "EPERM（Linux の vfat）でも退路に入る": init_no_link_eperm,
    "書きかけを消せなければそう言い、書けなかった理由で 2": init_no_link_stuck,
    "リンクと関係ない失敗は 2": init_link_other_error,
    "想定外の例外は 2 で、切れたファイルを残さない": init_unexpected,
    "-OO の引数なしでも写す": init_optimized,
    "在るファイルは変えず、足りないものを示す": init_keeps_existing,
    "壊れたリンクも在るとみなす": init_symlink,
    "--dry-run は書かない": init_dry_run,
    "根がディレクトリでなければ 2": init_not_dir,
    "版ごとの節・アンカー・件数": hook_versions,
    "版は番号の順・形に合わない名前は読まない": hook_numeric_order,
    "セルをエスケープする": hook_escape,
    "& と \\ と \\r もエスケープする": hook_escape_more,
    "アンカーに使えない文字を置き換える": hook_anchor,
    "qa.csv の無い版は飛ばして次の版を描く": hook_skips_missing,
    "費用への影響は空なら出さない": hook_cost,
    "CSV の文字をブロックの記法にしない": hook_block_syntax,
    "BOM つきの表を読む": hook_bom,
    "空白だけの行は読み飛ばし、短い行は埋める": hook_blank_rows,
    "状態の前後の空白は件数のどれでも落とす": hook_state_spaces,
    "回答の文言では暫定に数えない": hook_worded_rows,
    "見出しの違う表は警告": hook_bad_header,
    "推奨を目立たせる": hook_recommendation,
    "下位の選択肢を持つ推奨は下位の括弧の前に印": hook_recommendation_sub,
    "前の形の表は移す手順を指す": hook_old_header,
    "読めない表は警告": hook_undecodable,
    "表が無ければそう書く": hook_no_table,
    "知らない印は警告": hook_unknown_marker,
    "印の無いページは変えない": hook_no_marker,
    "本文の番号を版のアンカーへの相対リンクにする": hook_links,
    "ページの版より新しい版の番号はリンクにしない": hook_links_older_version,
    "見出し・コード・リンク・属性・コメントの中は変えない": hook_links_left_alone,
    "変えない要素の後ろは置き換える": hook_links_after_left_alone,
    "読めない表があっても他の版でリンクにする": hook_links_unreadable,
    "空白つきの No はリンクにせず警告": hook_links_spaced_number,
    "どの版にも無い番号は警告": hook_links_unknown,
    "番号の形": hook_links_shape,
    "Q&A 表のページは変えない": hook_links_not_qa_page,
    "描画した表のセルも置き換える": hook_links_rendered,
    "qa.md が無ければ変えない": hook_links_no_qa_page,
    "素の URL の中の番号は変えない": hook_links_bare_url,
    "決定表を版ごとに見出しの行どおりに描く": hook_decision_table,
    "決定表が無ければそう書く": hook_decision_table_none,
    "読めない・見出しの無い決定表は警告": hook_decision_table_unreadable,
    "雛形の決定表のページは印を持ち、空の根に写る": init_decision_table_page,
    "基盤要件の表を版ごとに見出しの行どおりに描く": hook_infra,
    "基盤要件の表が無ければそう書く": hook_infra_none,
    "綴り違いの基盤要件の表は警告して描かない": hook_misspelled_infra,
    "雛形の基盤要件のページは印を持ち、空の根に写る": init_infra_page,
    "用語集を版ごとに見出しの行どおりに描く": hook_glossary,
    "用語集が無ければそう書く": hook_glossary_none,
    "綴り違いの用語集は警告して描かない": hook_misspelled_glossary,
    "雛形の用語集のページは印を持ち、空の根に写る": init_glossary_page,
    "UI モックを版ごとに HTML と React の入口へのリンクで描く": hook_mocks,
    "UI モックのリンクは印のページからの相対": hook_mocks_subdir_page,
    "UI モックが無ければそう書く": hook_mocks_none,
    "入口の無いディレクトリと HTML でないファイルは警告してリンクにしない": hook_mocks_problems,
    "綴り違いの requirements の UI モックは警告して描かない": hook_misspelled_mocks,
    "雛形の UI モックのページは印を持ち、空の根に写る": init_mocks_page,
    "雛形を写した正本でレビューの目次が並びの順に出る": review_from_template,
    "表を置いていない項目は表が無い（未検討）と出て、置けば消える": review_not_yet,
    "表示用のページが在ればリンクにし、無ければ表を描く": review_pages,
    "図・文書・画面・業務フロー・モックを相対のリンクにする": review_links,
    "前の版からの変更は v2 以降に置いたものと removed.csv": review_changes,
    "綴り違いの表は警告して未検討のままにする": review_misspelled,
    "UI モックの綴り違いも警告する": review_misspelled_mocks,
    "雛形のレビューの目次のページは印を持ち、空の根に写る": init_review_page,
    "綴り違いの Q&A 表は警告して描かない": hook_misspelled_qa,
    "綴り違いの決定表は警告して描かない": hook_misspelled_decision_table,
    "綴り違いの表の番号はリンクにしない": hook_links_misspelled,
    "一覧を読めない版のフォルダの表は警告して描かない": hook_unlisted,
    "権限の無い版のフォルダは警告して描かず、例外で落ちない": hook_unreachable,
    "一覧を読めない版のフォルダの決定表は警告して描かない": hook_unlisted_decision_table,
    "区別する FS で綴りどおりと綴り違いが並ぶなら綴りどおりを描く": hook_both_spellings,
    "重ね合わせに表示用のファイルが混ざらない": merge_ignores_pages,
    "登録の口を使わない根の出力は今と同じ": init_unregistered_output,
    "--hook で雛形を写してから登録する": init_hook_register,
    "設定が在る根でも --hook で登録だけする": init_hook_config_exists,
    "登録した後に回し直しても登録は消えない": init_hook_rerun_keeps,
    "受けない名前・読めないフックは 2 で何も写さない": init_hook_refused,
    "登録が在るのにフックが口を持たなければ言う": init_hook_old_port,
    "登録したフックに名前の順にイベントを渡す": hook_port_dispatch,
    "読み込めない登録は警告して飛ばす": hook_port_broken,
    "登録したフックのモックの行を版の節に足す": hook_port_mocks,
    "登録が無ければ描くページは同じ": hook_port_none,
}

# (名前, 壊す対象, 壊す前, 壊した後, 殺すはずの試料の名前)。2 箇所を壊すときは (壊す前, 壊した後) の列を渡す
MUTATIONS: list[tuple] = [
    ("登録で在るファイルを上書きする", INIT, [("        if os.path.lexists(root / rel):  # リンク（壊れていても）も在るとみなす\n", "        if False:\n"),
                                           ("os.link(tmp, dest)", '__import__("shutil").copyfile(tmp, dest)')],
     "登録した後に回し直しても登録は消えない"),
    ("設定が在れば登録しない", INIT, "            return register(root, hooks, args.dry_run, spot)\n", "            return 0\n",
     "設定が在る根でも --hook で登録だけする"),
    ("登録の無い根でも前と違う行を出す", INIT, '                print(f"{root / name} が既にある。何も写さない（プロジェクトの設定に従う）")',
     '                print(f"{root / name} が既にある。雛形は写さない（プロジェクトの設定に従う）")', "登録の口を使わない根の出力は今と同じ"),
    ("口を持たないフックを言わない", INIT, "        for message in port_problems(root, spot):", "        for message in []:",
     "登録が在るのにフックが口を持たなければ言う"),
    ("登録の名前を見ない", INIT, "        if not HOOK_NAME.fullmatch(source.name):", "        if False:",
     "受けない名前・読めないフックは 2 で何も写さない"),
    ("同じ名前の 2 つを止めない", INIT, "        if any(source.name == other.name for other, _ in hooks):", "        if False:",
     "受けない名前・読めないフックは 2 で何も写さない"),
    ("登録の後は雛形を写さない", INIT, '    if not wrote:\n        print("写すものは無かった")\n    return register(root, hooks, args.dry_run, spot)',
     '    if not wrote:\n        print("写すものは無かった")\n    return 0', "--hook で雛形を写してから登録する"),
    ("返した値を次へ渡さない", HOOK, "        if first and result is not None:\n            item = result\n", "        if first and result is not None:\n            pass\n",
     "登録したフックに名前の順にイベントを渡す"),
    ("None を受けた値のままにしない", HOOK, "        if first and result is not None:\n", "        if first:\n",
     "登録したフックに名前の順にイベントを渡す"),
    ("登録を名前の逆順に読む", HOOK, "        names = sorted(os.listdir(directory))\n", "        names = sorted(os.listdir(directory), reverse=True)\n",
     "登録したフックに名前の順にイベントを渡す"),
    ("_ で始まる登録も読む", HOOK, '        if name.startswith((".", "_")) or not name.endswith(".py") or not path.is_file():',
     '        if name.startswith(".") or not name.endswith(".py") or not path.is_file():', "登録したフックに名前の順にイベントを渡す"),
    ("on_files を渡さない", HOOK, '    return dispatch("on_files", files, config=config)', "    return files",
     "登録したフックに名前の順にイベントを渡す"),
    ("on_post_build を渡さない", HOOK, '    dispatch("on_post_build", None, config=config)', "    pass",
     "登録したフックに名前の順にイベントを渡す"),
    ("読み込めない登録で止まる", HOOK, "        except Exception as e:  # noqa: BLE001 — 登録したフックの誤りで spec-loop のページまで止めない",
     "        except ImportError as e:  # noqa: BLE001 — 登録したフックの誤りで spec-loop のページまで止めない", "読み込めない登録は警告して飛ばす"),
    ("登録したモックの行を足さない", HOOK, "        rows += added\n", "        rows += []\n", "登録したフックのモックの行を版の節に足す"),
    ("登録したモックの理由を出さない", HOOK, "        problems += added_problems\n", "        problems += []\n", "登録したフックのモックの行を版の節に足す"),
    ("登録したモックの場所を確かめない", HOOK, ' and ".." not in path.split("/")', "", "登録したフックのモックの行を版の節に足す"),
    ("登録したモックだけの版を飛ばす", HOOK, "        if mocks is None and not added and not added_problems:  # モックの無い版は飛ばす",
     "        if mocks is None:  # モックの無い版は飛ばす", "登録したフックのモックの行を版の節に足す"),
    ("想定外の例外を 2 に寄せない", INIT, "    except Exception as e:  # 想定外の例外も「判定していない」（2）",
     "    except ImportError as e:  # 想定外の例外も「判定していない」（2）", "想定外の例外は 2 で、切れたファイルを残さない"),
    ("素の URL の中も書き換える", HOOK, "            parts += [QA_NUMBER.sub(link, between[start:url.start()]), between[url.start():end]]",
     "            parts += [QA_NUMBER.sub(link, between[start:url.start()]), QA_NUMBER.sub(link, between[url.start():end])]",
     "素の URL の中の番号は変えない"),
    ("URL を見ない", HOOK, "        while (url := URL.search(between, start)) is not None:", "        while (url := None) is not None:",
     "素の URL の中の番号は変えない"),
    ("www. の URL を見ない", HOOK, 'URL = re.compile(r"(?:[A-Za-z]+://|www\\.)', 'URL = re.compile(r"(?:[A-Za-z]+://)',
     "素の URL の中の番号は変えない"),
    ("URL の後ろを書き換えない", HOOK, 'return "".join(parts + [QA_NUMBER.sub(link, between[start:])])',
     'return "".join(parts + [between[start:]])', "素の URL の中の番号は変えない"),
    ("決定表を描かない", HOOK, '    "decision_table": render_decision_table,\n', "", "決定表を版ごとに見出しの行どおりに描く"),
    ("基盤要件の表を描かない", HOOK, '    "infra": render_infra,\n', "", "基盤要件の表を版ごとに見出しの行どおりに描く"),
    ("基盤要件の印で決定表を描く", HOOK, '    return render_shared_table(docs_dir, INFRA_TABLE, "基盤要件の表")',
     '    return render_shared_table(docs_dir, DECISION_TABLE, "基盤要件の表")', "基盤要件の表を版ごとに見出しの行どおりに描く"),
    ("基盤要件の表が無いと書かない", HOOK, '        return f"{title}（`docs/v<n>/{SHARED}/{name}`）はまだ無い。\\n"',
     '        return ""', "基盤要件の表が無ければそう書く"),
    ("決定表の見出しを描かない", HOOK, '"| " + " | ".join(text(cell) for cell in header) + " |",',
     '"| " + " | ".join("" for cell in header) + " |",', "決定表を版ごとに見出しの行どおりに描く"),
    ("決定表をエスケープしない", HOOK, '" | ".join(text(cell) for cell in row + [""]', '" | ".join(cell for cell in row + [""]',
     "決定表を版ごとに見出しの行どおりに描く"),
    ("決定表の短い行を埋めない", HOOK, "for cell in row + [\"\"] * (width - len(row))) + \" |\"", "for cell in row) + \" |\"",
     "決定表を版ごとに見出しの行どおりに描く"),
    ("決定表の長い行を切る", HOOK, "        width = max([len(header)] + [len(row) for row in body])", "        width = len(header)",
     "決定表を版ごとに見出しの行どおりに描く"),
    ("決定表の BOM を読まない", HOOK, 'with path.open(newline="", encoding="utf-8-sig") as f:',
     'with path.open(newline="", encoding="utf-8") as f:', "決定表を版ごとに見出しの行どおりに描く"),
    ("決定表の空白だけの行も描く", HOOK, 'body = [row for row in reader if "".join(row).strip()]',
     "body = [row for row in reader if row]", "決定表を版ごとに見出しの行どおりに描く"),
    ("見出しの無い決定表を黙る", HOOK, "            if not any(cell.strip() for cell in header):  # 最初の行が見出し",
     "            if not header:  # 最初の行が見出し", "読めない・見出しの無い決定表は警告"),
    ("空の見出しの次の行を繰り上げる", HOOK, "                header = next(reader, [])\n",
     "                header = next((row for row in reader if any(cell.strip() for cell in row)), [])\n",
     "読めない・見出しの無い決定表は警告"),
    ("URL を全角の句読点で終えない", HOOK, 'URL_STOP = set("。、，．：；！？「」『』【】〈〉《》")', 'URL_STOP = set()',
     "素の URL の中の番号は変えない"),
    ("URL の全角の丸括弧を対で数えない", HOOK, '        if char == "（":\n            depth += 1\n', '        if char == "（":\n            pass\n',
     "素の URL の中の番号は変えない"),
    ("URL を対の無い閉じ丸括弧で終えない", HOOK, "            if depth == 0:\n                return index\n", "            if depth == 0:\n                continue\n",
     "素の URL の中の番号は変えない"),
    ("URL を引用符で終えない", HOOK, "(?=[\\s<>\\\"']|", "(?=[\\s<>]|", "素の URL の中の番号は変えない"),
    ("URL を文字の区間の終わりで終えない", HOOK, "#x27);|$)", "#x27);)", "素の URL の中の番号は変えない"),
    ("URL の残りの次の URL を見ない", HOOK, "            start = end\n", "            start = url.end()\n", "素の URL の中の番号は変えない"),
    ("URL を実体参照で終えない", HOOK, "|&(?:lt|gt|quot|#39|#x27);|$)", "|$)", "素の URL の中の番号は変えない"),
    ("スキームに数字と記号を許す", HOOK, '(?:[A-Za-z]+://|www', '(?:[A-Za-z][A-Za-z0-9+.-]*://|www', "素の URL の中の番号は変えない"),
    ("雛形の決定表のページに印が無い", "templates/mkdocs/docs/decision-table.md", "<!-- spec-loop: decision_table -->", "",
     "雛形の決定表のページは印を持ち、空の根に写る"),
    ("雛形の基盤要件のページに印が無い", "templates/mkdocs/docs/infra.md", "<!-- spec-loop: infra -->", "",
     "雛形の基盤要件のページは印を持ち、空の根に写る"),
    ("用語集を描かない", HOOK, '    "glossary": render_glossary,\n', "", "用語集を版ごとに見出しの行どおりに描く"),
    ("用語集の印で基盤要件の表を描く", HOOK, '    return render_shared_table(docs_dir, GLOSSARY_TABLE, "用語集")',
     '    return render_shared_table(docs_dir, INFRA_TABLE, "用語集")', "用語集を版ごとに見出しの行どおりに描く"),
    ("雛形の用語集のページに印が無い", "templates/mkdocs/docs/glossary.md", "<!-- spec-loop: glossary -->", "",
     "雛形の用語集のページは印を持ち、空の根に写る"),
    ("UI モックを描かない", HOOK, '    "mocks": render_mocks,\n', "", "UI モックを版ごとに HTML と React の入口へのリンクで描く"),
    ("ドットで始まる名前も読む", HOOK, '            if name.startswith("."):  # 重ね合わせが読まない名前（.DS_Store など）\n                continue\n', "",
     "UI モックを版ごとに HTML と React の入口へのリンクで描く"),
    ("モックの名前を URL に符号化しない", HOOK, "({quote(target)})", "({target})", "UI モックを版ごとに HTML と React の入口へのリンクで描く"),
    ("リンクをページからの相対にしない", HOOK, 'target = posixpath.relpath(path, posixpath.dirname(src) or ".")', 'target = posixpath.relpath(path, ".")',
     "UI モックのリンクは印のページからの相対"),
    ("ドットの名前だけのフォルダも警告する", HOOK, "                if not has_content(path):\n",
     "                if False:\n", "UI モックを版ごとに HTML と React の入口へのリンクで描く"),
    ("下のフォルダを辿らない", HOOK, "        if not path.is_dir() or path.is_symlink() or has_content(path):\n            return True\n    return False\n\n\ndef render_mocks",
     "        if not path.is_dir() or path.is_symlink():\n            return True\n    return False\n\n\ndef render_mocks",
     "UI モックを版ごとに HTML と React の入口へのリンクで描く"),
    ("下のフォルダを中身とみなす", HOOK, "        if not path.is_dir() or path.is_symlink() or has_content(path):\n            return True\n    return False\n\n\ndef render_mocks",
     "        if True:\n            return True\n    return False\n\n\ndef render_mocks",
     "UI モックを版ごとに HTML と React の入口へのリンクで描く"),
    ("入口の無いディレクトリも描く", HOOK, "                if MOCK_ENTRY in inside and (path / MOCK_ENTRY).is_file():",
     "                if True:", "入口の無いディレクトリと HTML でないファイルは警告してリンクにしない"),
    ("入口の綴りを見ない", HOOK, "                if MOCK_ENTRY in inside and (path / MOCK_ENTRY).is_file():",
     "                if (path / MOCK_ENTRY).is_file():", "入口の無いディレクトリと HTML でないファイルは警告してリンクにしない"),
    ("HTML でないファイルも黙って飛ばす", HOOK, "            else:\n                problems.append(problem(f\"{path.relative_to(docs_dir)}: UI モックの形でない",
     "            elif False:\n                problems.append(problem(f\"{path.relative_to(docs_dir)}: UI モックの形でない",
     "入口の無いディレクトリと HTML でないファイルは警告してリンクにしない"),
    ("綴り違いの requirements も読む", HOOK, "            step += [(directory / entry, spelled and entry == part) for entry in entries\n                     if fold(entry) == fold(part) and (directory / entry).is_dir()]",
     "            step += [(directory / entry, spelled) for entry in entries\n                     if fold(entry) == fold(part) and (directory / entry).is_dir()]",
     "綴り違いの requirements の UI モックは警告して描かない"),
    ("雛形の UI モックのページに印が無い", "templates/mkdocs/docs/mocks.md", "<!-- spec-loop: mocks -->", "",
     "雛形の UI モックのページは印を持ち、空の根に写る"),
    ("mkdocs.yml が在っても写す", INIT, "        if os.path.lexists(root / name):\n", "        if False:\n",
     "mkdocs.yml が在れば何も写さない"),
    ("mkdocs.yaml を設定とみなさない", INIT, 'CONFIG_NAMES = ("mkdocs.yml", "mkdocs.yaml")', 'CONFIG_NAMES = ("mkdocs.yml",)',
     "mkdocs.yaml が在っても何も写さない"),
    ("mkdocs.yml を名前の順に写す", INIT, "    return sorted(files, key=lambda item: item[1] == CONFIG)", "    return files",
     "mkdocs.yml は最後に写す"),
    ("親が作れないのを「既にある」と読む", INIT, "                dest.parent.mkdir(parents=True, exist_ok=True)\n",
     "                try:\n                    dest.parent.mkdir(parents=True, exist_ok=True)\n"
     "                except FileExistsError:\n                    kept.append(rel)\n                    continue\n",
     "親がファイルなら 2 で止まり、直せば残りが写る"),
    ("書けなくても 0 で続ける", INIT, "file=sys.stderr)\n                return 2\n", "file=sys.stderr)\n                continue\n",
     "親がファイルなら 2 で止まり、直せば残りが写る"),
    ("在って触らないものを示さない", INIT, '        print(f"既にあるので触らない: {rel}")\n', "",
     "在るファイルは変えず、足りないものを示す"),
    ("雛形の __pycache__ も写す", INIT, 'if path.is_dir() or "__pycache__" in path.parts:', "if path.is_dir():",
     "空の根には雛形をすべて写す"),
    # 在るかの確認と排他的な作成は二重の守りなので、片方だけ壊しても挙動は変わらない（等価変異）。両方を壊す。
    ("在るファイルを上書きする", INIT, [("        if os.path.lexists(dest):\n", "        if False:\n"),
                                       ("os.link(tmp, dest)", '__import__("shutil").copyfile(tmp, dest)')],
     "在るファイルは変えず、足りないものを示す"),
    ("リンクを辿って在るかを見る", INIT, [("        if os.path.lexists(dest):\n", "        if dest.exists():\n"),
                                         ("os.link(tmp, dest)", '__import__("shutil").copyfile(tmp, dest)')],
     "壊れたリンクも在るとみなす"),
    ("--dry-run でも書く", INIT, "        if not args.dry_run:\n", "        if True:\n", "--dry-run は書かない"),
    ("gitignore の名前を変えない", INIT, 'RENAMES = {"gitignore": ".gitignore"}', "RENAMES = {}",
     "空の根には雛形をすべて写す"),
    ("足りない依存を示さない", INIT, "            if names:\n", "            if False:\n",
     "在るファイルは変えず、足りないものを示す"),
    ("根を確かめない", INIT, "    if not root.is_dir():\n", "    if False:\n", "根がディレクトリでなければ 2"),
    ("版を名前の順に並べる", HOOK, "    return sorted(found)\n", "    return sorted(found, key=lambda item: item[1].name)\n",
     "版は番号の順・形に合わない名前は読まない"),
    ("版の形を見ない", HOOK, "VERSION.fullmatch(entry.name) and ", "entry.name.startswith('v') and ",
     "版は番号の順・形に合わない名前は読まない"),
    ("アンカーに版を入れない", HOOK, 'return f"v{version}-" + ANCHOR_UNSAFE', "return ANCHOR_UNSAFE",
     "版ごとの節・アンカー・件数"),
    ("アンカーの文字を置き換えない", HOOK, 'ANCHOR_UNSAFE.sub("-", number.lower())', "number.lower()",
     "アンカーに使えない文字を置き換える"),
    ("HTML をエスケープしない", HOOK, [("html.escape(value.replace", "(value.replace"), (", quote=False)", ")")],
     "セルをエスケープする"),
    ("& をエスケープしない", HOOK, r'MARKDOWN_SPECIAL.sub(r"\\\1", escaped)', r'MARKDOWN_SPECIAL.sub(r"\\\1", escaped.replace("&amp;", "&"))',
     "& と \\ と \\r もエスケープする"),
    ("\\ をエスケープしない", HOOK, r'MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]{}#|])")',
     r'MARKDOWN_SPECIAL = re.compile(r"([`*_\[\]{}#|])")', "& と \\ と \\r もエスケープする"),
    ("\\r を改行にしない", HOOK, '.replace("\\r", "\\n")', "", "& と \\ と \\r もエスケープする"),
    ("qa.csv の無い版で止まる", HOOK, "        if path is None:\n            continue\n",
     "        if path is None:\n            break\n", "qa.csv の無い版は飛ばして次の版を描く"),
    ("一時ファイルを残す", INIT, "        os.unlink(tmp)\n", "        pass\n", "空の根には雛形をすべて写す"),
    ("行き先へ直に書く", INIT, '        with os.fdopen(fd, "wb") as f:\n            f.write(data)\n',
     '        with os.fdopen(fd, "wb") as f, open(dest, "xb") as g:\n            g.write(data)\n            f.write(data)\n',
     "途中で書けなくても切れたファイルを残さず、直せば残りが写る"),
    ("一時ファイルの権限を直さない", INIT, "        os.chmod(tmp, 0o666 & ~UMASK)", "        pass", "空の根には雛形をすべて写す"),
    ("リンクを作れないと止まる", INIT,
     "            if e.errno not in NO_LINK:\n                raise\n            return place_directly(dest, data)\n",
     "            raise\n", "リンクを作れなくても雛形をすべて写す"),
    ("ENOTSUP を退路に入れない", INIT, "errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP,", "errno.EPERM,",
     "リンクを作れなくても雛形をすべて写す"),
    ("どの失敗でも退路に入る", INIT, "            if e.errno not in NO_LINK:\n", "            if False:\n",
     "リンクと関係ない失敗は 2"),
    ("退路で上書きする", INIT, '        f = dest.open("xb")', '        f = dest.open("wb")',
     "リンクを作れないとき、確かめた後に作られたファイルは上書きしない"),
    ("退路で切れたファイルを残す", INIT, "            dest.unlink()  #", "            pass  #",
     "リンクを作れないとき、途中で書けなくても切れたファイルを残さない"),
    ("EPERM を退路に入れない", INIT, "{errno.EPERM, errno.ENOTSUP,", "{errno.ENOTSUP,",
     "EPERM（Linux の vfat）でも退路に入る"),
    ("書きかけを消せなくても言わない", INIT,
     '            print(f"{dest}: 書きかけを消せなかった（{e.strerror}）。消してから再実行する", file=sys.stderr)\n',
     "            pass\n", "書きかけを消せなければそう言い、書けなかった理由で 2"),
    ("消せなかった理由で止まる", INIT, "        except OSError as e:\n            print(f\"{dest}: 書きかけ",
     "        except OSError as e:\n            raise\n            print(f\"{dest}: 書きかけ", "書きかけを消せなければそう言い、書けなかった理由で 2"),
    ("| をエスケープしない", HOOK, r'MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]{}#|])")',
     r'MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]{}#])")', "セルをエスケープする"),
    ("{} をエスケープしない", HOOK, r'MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]{}#|])")',
     r'MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]#|])")', "CSV の文字をブロックの記法にしない"),
    ("質問を段落に置く", HOOK, "\"| 項目 | 内容 |\", \"| --- | --- |\", f\"| 質問 | {text(row['質問'])} |\"",
     "text(row['質問']), \"\", \"| 項目 | 内容 |\", \"| --- | --- |\"", "CSV の文字をブロックの記法にしない"),
    ("推奨を太字にしない", HOOK, '    if start is None:\n        return f"**{text(option)}**（推奨）"\n', '    if start is None:\n        return text(option)\n',
     "推奨を目立たせる"),
    ("推奨しないのを理由と書く", HOOK, 'reason = "推奨なし" if recommended == QA_NO_RECOMMENDATION else "推奨の理由"',
     'reason = "推奨の理由"', "推奨を目立たせる"),
    ("一覧に推奨を出さない", HOOK, "f\"| {text(row['推奨'])} | {text(row['回答'])} |", "f\"| {text(row['回答'])} |", "推奨を目立たせる"),
    ("前の形の表で手順を指さない", HOOK, 'if header and "推奨" not in header else ""', 'if False else ""', "前の形の表は移す手順を指す"),
    ("選択肢を箇条書きにする", HOOK, 'options = "<br>".join(', 'options = "\\n- ".join(',
     "CSV の文字をブロックの記法にしない"),
    ("BOM を読まない", HOOK, 'path.open(encoding="utf-8-sig"', 'path.open(encoding="utf-8"', "BOM つきの表を読む"),
    ("空白だけの行も描く", HOOK, "for row in reader if any(cell.strip() for cell in row)]", "for row in reader if row]",
     "空白だけの行は読み飛ばし、短い行は埋める"),
    ("短い行を埋めない", HOOK, 'row + [""] * (len(QA_COLUMNS) - len(row))', "row",
     "空白だけの行は読み飛ばし、短い行は埋める"),
    ("未回答の空白を落とさない", HOOK, 'row["回答"].strip() not in', 'row["回答"] not in',
     "空白だけの行は読み飛ばし、短い行は埋める"),
    ("改行を残す", HOOK, '.replace("\\n", "<br>")', '.replace("\\n", " ")', "セルをエスケープする"),
    ("空の費用にも注記を出す", HOOK, '        if row["費用への影響"].strip():\n', "        if True:\n",
     "費用への影響は空なら出さない"),
    ("見出しを見ない", HOOK, "        if header != QA_COLUMNS:\n", "        if False:\n", "見出しの違う表は警告"),
    # UnicodeDecodeError は ValueError の子なので、それだけ外しても等価。両方を外す。
    ("読めない表で落ちる", HOOK, "except (OSError, UnicodeDecodeError, csv.Error, ValueError)",
     "except (OSError, csv.Error)", "読めない表は警告"),
    ("警告を出さない", HOOK, '    log.warning("spec-loop: %s", message)\n', "", "見出しの違う表は警告"),
    ("知らない印を消す", HOOK, "        if renderer is None:\n            return problem(",
     "        if renderer is None:\n            return (", "知らない印は警告"),
    ("暫定反映を確認中に数える", HOOK, "    pending = len(rows) - done - provisional\n", "    pending = len(rows) - done\n",
     "版ごとの節・アンカー・件数"),
    ("暫定反映を回答あり未反映に数える", HOOK, 'row["状態"].strip() != QA_DONE and not qa_is_provisional(row) and',
     'row["状態"].strip() != QA_DONE and', "版ごとの節・アンカー・件数"),
    ("件数で文言も暫定に数える", HOOK, "    provisional = sum(qa_is_provisional(row) for row in rows)\n",
     '    provisional = sum(qa_is_provisional(row) or "暫定で採用" in row["回答"] for row in rows)\n',
     "回答の文言では暫定に数えない"),
    ("文言で暫定の反映済みを反映済みに数えない", HOOK, '    done = sum(row["状態"].strip() == QA_DONE for row in rows)\n',
     '    done = sum(row["状態"].strip() == QA_DONE and "暫定" not in row["回答"] for row in rows)\n',
     "回答の文言では暫定に数えない"),
    ("反映済みの空白を落とさない", HOOK, '    done = sum(row["状態"].strip() == QA_DONE for row in rows)\n',
     '    done = sum(row["状態"] == QA_DONE for row in rows)\n', "状態の前後の空白は件数のどれでも落とす"),
    ("回答あり未反映で空白を落とさない", HOOK, 'row["状態"].strip() != QA_DONE and not qa_is_provisional(row) and',
     'row["状態"] != QA_DONE and not qa_is_provisional(row) and', "状態の前後の空白は件数のどれでも落とす"),
    ("回答あり未反映を数えない", HOOK, ' and row["回答"].strip() not in ("", QA_NO_ANSWER)\n',
     " and False\n",
     "版ごとの節・アンカー・件数"),
    ("ページの版を上限にしない", HOOK, " if limit is None or version <= limit]", "]",
     "ページの版より新しい版の番号はリンクにしない"),
    ("最も古い版を指す", HOOK, "for version, numbers in reversed(tables) if", "for version, numbers in tables if",
     "本文の番号を版のアンカーへの相対リンクにする"),
    ("リンク先を相対パスにしない", HOOK, "qa.url_relative_to(page.file)", "qa.url",
     "本文の番号を版のアンカーへの相対リンクにする"),
    ("版の下のページを版の外とみなす", HOOK, 'limit = int(top[1:]) if VERSION.fullmatch(top) and "/" in src_path else None',
     "limit = None", "本文の番号を版のアンカーへの相対リンクにする"),
    ("見出しの中を変える", HOOK, '"textarea", "title", "h1", "h2", "h3", "h4", "h5", "h6"}', '"textarea", "title"}',
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("コードの中を変える", HOOK, 'UNLINKED = {"a", "code", "pre", ', 'UNLINKED = {"a", ',
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("リンクの中を変える", HOOK, 'UNLINKED = {"a", ', "UNLINKED = {",
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("kbd・samp・script・style・textarea の中を変える", HOOK, '"kbd", "samp", "script", "style", "textarea", ', "",
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("要素名の大文字を区別する", HOOK, '(match.group(2) or "").lower()', '(match.group(2) or "")',
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("属性の値の中の > で切る", HOOK, r'''(?:\"[^\"]*\"|'[^']*'|[^'\">])*>"''', '''[^>]*>"''',
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("コメントを > で切る", HOOK, 'MARKUP = re.compile(r"<!--.*?-->|', 'MARKUP = re.compile(r"',
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("CDATA を > で切る", HOOK, r'|<!\[CDATA\[.*?\]\]>|', "|",
     "見出し・コード・リンク・属性・コメントの中は変えない"),
    ("閉じても戻らない", HOOK, "max(inside[name] - 1, 0) if match.group(1) else", "inside[name] if match.group(1) else",
     "変えない要素の後ろは置き換える"),
    ("余分な閉じで数を負にする", HOOK, "max(inside[name] - 1, 0)", "inside[name] - 1",
     "変えない要素の後ろは置き換える"),
    ("自己閉じを開きとみなす", HOOK, ' and not match.group(0).endswith("/>"):', ":",
     "変えない要素の後ろは置き換える"),
    ("読めない表で落ちる", HOOK, "            except (OSError, ValueError, csv.Error):  #", "            except ZeroDivisionError:  #",
     "読めない表があっても他の版でリンクにする"),
    ("No の空白を落とす", HOOK, '{row["No"] for row in read_qa(path)}', '{row["No"].strip() for row in read_qa(path)}',
     "空白つきの No はリンクにせず警告"),
    ("警告が見た版の範囲を言わない", HOOK, '    scope = (f"v1〜v{limit} のどの版" if limit is not None else "どの版")',
     '    scope = ("どの版")', "ページの版より新しい版の番号はリンクにしない"),
    ("知らない番号を警告しない", HOOK, '        log.warning("spec-loop: %s: %s は %sにも', '        str("spec-loop: %s: %s は %sにも',
     "どの版にも無い番号は警告"),
    ("知らない番号を何度も警告する", HOOK, "            if number not in unknown:\n                unknown.append(number)\n",
     "            unknown.append(number)\n", "どの版にも無い番号は警告"),
    ("番号の前を見ない", HOOK, r'QA_NUMBER = re.compile(rf"(?<![A-Za-z0-9_-])Q-', r'QA_NUMBER = re.compile(rf"Q-', "番号の形"),
    ("番号の後を見ない", HOOK, r'[0-9]{{3,}}(?![A-Za-z0-9_-])")', r'[0-9]{{3,}})")', "番号の形"),
    ("番号の後の - を見ない", HOOK, r'[0-9]{{3,}}(?![A-Za-z0-9_-])")', r'[0-9]{{3,}}(?![A-Za-z0-9_])")', "番号の形"),
    ("番号を 3 桁に限る", HOOK, r'[0-9]{{3,}}(?!', r'[0-9]{{3}}(?!', "番号の形"),
    # 印つきの番号（#278）をリンクにしない・印の無い前の形をリンクにしない
    ("印を見ない", HOOK, r'Q-(?:[{QA_MARKS}]-)?[0-9]', r'Q-[0-9]', "番号の形"),
    ("印を省けなくする", HOOK, r'Q-(?:[{QA_MARKS}]-)?[0-9]', r'Q-[{QA_MARKS}]-[0-9]', "番号の形"),
    ("印に他の英字を許す", HOOK, 'QA_MARKS = "RSFD"', 'QA_MARKS = "A-Z"', "番号の形"),
    ("Q&A 表のページにも掛ける", HOOK, "    if src_path in qa_pages or qa is None:", "    if qa is None:",
     "Q&A 表のページは変えない"),
    ("Q&A 表のページの記録を消さない", HOOK, "    else:\n        qa_pages.discard(page_path(page))\n", "",
     "Q&A 表のページは変えない"),
    ("表のセルの中を変えない", HOOK, '"textarea", "title", ', '"textarea", "title", "td", ',
     "描画した表のセルも置き換える"),
    ("qa.md が無くても掛ける", HOOK, " or qa is None:", ":",
     "qa.md が無ければ変えない"),
    # 版の中の表を書いた綴りで探す（#514）
    ("Q&A 表をパスを組み立てて開く", HOOK, "        path, wrong, unverified = lookup(root, SHARED, QA_TABLE)\n",
     "        path, wrong, unverified = (root / SHARED / QA_TABLE if (root / SHARED / QA_TABLE).is_file() else None), [], []\n",
     "綴り違いの Q&A 表は警告して描かない"),
    ("番号をパスを組み立てて読む", HOOK, "        path, _, _ = lookup(root, SHARED, QA_TABLE)\n",
     "        path = root / SHARED / QA_TABLE if (root / SHARED / QA_TABLE).is_file() else None\n",
     "綴り違いの表の番号はリンクにしない"),
    ("決定表をパスを組み立てて開く", HOOK, "        path, wrong, unverified = lookup(root, *parts)\n",
     "        path, wrong, unverified = (root.joinpath(*parts) if root.joinpath(*parts).is_file() else None), [], []\n",
     "綴り違いの決定表は警告して描かない"),
    ("綴り違いを警告しない", HOOK, "            for path in wrong]", "            for path in wrong if False]", "綴り違いの Q&A 表は警告して描かない"),
    ("綴りが違っても綴りどおりと読む", HOOK, "(directory / entry, spelled and entry == part, ())", "(directory / entry, spelled, ())",
     "綴り違いの Q&A 表は警告して描かない"),
    ("フックの綴りを大文字小文字で畳まない", HOOK, '    return unicodedata.normalize("NFC", name).casefold()',
     '    return unicodedata.normalize("NFC", name)', "綴り違いの Q&A 表は警告して描かない"),
    ("一覧を読めないフォルダを黙って飛ばす", HOOK, "                if spelled and maybe_file(directory.joinpath(*parts[index:])):\n",
     "                if False:\n", "一覧を読めない版のフォルダの表は警告して描かない"),
    # #514 の狭いパスの F1・M3
    # 直す前の形（陽性対照）——Python 3.12 では PermissionError で落ち、3.14 では黙って飛ばす。どちらでも試料が赤
    ("届くかを Path.is_file で見る", HOOK, "                if spelled and maybe_file(directory.joinpath(*parts[index:])):\n",
     "                if spelled and directory.joinpath(*parts[index:]).is_file():\n", "権限の無い版のフォルダは警告して描かず、例外で落ちない"),
    ("確かめられない形を無いと読む", HOOK, "    except OSError:\n        return True\n", "    except OSError:\n        return False\n",
     "権限の無い版のフォルダは警告して描かず、例外で落ちない"),
    ("決定表で確かめられないフォルダを警告しない", HOOK,
     'for warning in misspelled_problems(docs_dir, wrong, "/".join(parts), unverified):',
     'for warning in misspelled_problems(docs_dir, wrong, "/".join(parts)):', "一覧を読めない版のフォルダの決定表は警告して描かない"),
    ("区別する FS で綴り違いのほうを読む", HOOK, "    return (next((path for path, spelled in files if spelled), None),",
     "    return (next((path for path, spelled in files), None),", "区別する FS で綴りどおりと綴り違いが並ぶなら綴りどおりを描く"),
    # レビューの目次（#1795）
    ("目次の並びを入れ替える", HOOK, '    ("migration", "移行", [("表", "requirements/migration.csv", None)]),\n    ("acceptance", "受入", [("表", "requirements/acceptance.csv", None)]),\n',
     '    ("acceptance", "受入", [("表", "requirements/acceptance.csv", None)]),\n    ("migration", "移行", [("表", "requirements/migration.csv", None)]),\n',
     "雛形を写した正本でレビューの目次が並びの順に出る"),
    ("見出しにアンカーを付けない", HOOK, 'out += [f"## {text(title)} {{#{REVIEW_ANCHOR}{name}}}", ""]', 'out += [f"## {text(title)}", ""]',
     "雛形を写した正本でレビューの目次が並びの順に出る"),
    ("review の印を描かない", HOOK, '    "review": render_review,\n', "", "雛形を写した正本でレビューの目次が並びの順に出る"),
    ("未検討を書かない", HOOK, '            out += body if present else body + [REVIEW_KINDS[kind], ""]\n', "            out += body\n",
     "表を置いていない項目は表が無い（未検討）と出て、置けば消える"),
    ("在っても未検討と書く", HOOK, '            out += body if present else body + [REVIEW_KINDS[kind], ""]\n',
     '            out += body + [REVIEW_KINDS[kind], ""]\n', "表を置いていない項目は表が無い（未検討）と出て、置けば消える"),
    ("ページが在っても表を描く", HOOK, "                if present and page is not None and (docs_dir / page).is_file():",
     "                if False:", "表示用のページが在ればリンクにし、無ければ表を描く"),
    ("ページが無くてもリンクにする", HOOK, "                if present and page is not None and (docs_dir / page).is_file():",
     "                if present and page is not None:", "表示用のページが在ればリンクにし、無ければ表を描く"),
    ("目次のリンクをページからの相対にしない", HOOK, 'return quote(posixpath.relpath(path, posixpath.dirname(src) or "."))', "return quote(path)",
     "図・文書・画面・業務フロー・モックを相対のリンクにする"),
    ("書き出しの無い bpmn を名指さない", HOOK, ' + [f"{text(name)}（書き出しの `.svg` が無い）" for name in missing]', "",
     "図・文書・画面・業務フロー・モックを相対のリンクにする"),
    ("画面の表からのモックを数えない", HOOK, "        for parts in ((REQUIREMENTS, MOCKS), (REQUIREMENTS, SCREENS)):",
     "        for parts in ((REQUIREMENTS, MOCKS),):", "図・文書・画面・業務フロー・モックを相対のリンクにする"),
    ("モックのページが無くてもリンクにする", HOOK, "    if (docs_dir / page).is_file():\n        return out + [f\"[UI モックのページ]",
     "    if True:\n        return out + [f\"[UI モックのページ]", "図・文書・画面・業務フロー・モックを相対のリンクにする"),
    ("v1 も前の版からの変更に数える", HOOK, "if version >= 2]", "if version >= 1]", "前の版からの変更は v2 以降に置いたものと removed.csv"),
    ("removed.csv を描かない", HOOK, '            out += table_sections(docs_dir, (REMOVED,), "####", only=version)\n', "",
     "前の版からの変更は v2 以降に置いたものと removed.csv"),
    ("removed.csv をほかの版からも描く", HOOK, '            out += table_sections(docs_dir, (REMOVED,), "####", only=version)\n',
     '            out += table_sections(docs_dir, (REMOVED,), "####")\n', "前の版からの変更は v2 以降に置いたものと removed.csv"),
    (". で始まる名前も数える", HOOK, '    return sorted(name for name in os.listdir(directory) if not name.startswith("."))',
     "    return sorted(os.listdir(directory))", "前の版からの変更は v2 以降に置いたものと removed.csv"),
    ("目次で綴り違いを在ると読む", HOOK, "                present = any(lookup(root, *parts)[0] is not None for _, root in versions(docs_dir))\n",
     "                present = any(lookup(root, *parts)[0] is not None or lookup(root, *parts)[1] for _, root in versions(docs_dir))\n",
     "綴り違いの表は警告して未検討のままにする"),
    ("目次でモックの綴り違いを警告しない", HOOK,
     '            out += [line for warning in misspelled_problems(docs_dir, wrong, "/".join(parts), unverified) for line in (warning, "")]\n            present = present or',
     "            present = present or", "UI モックの綴り違いも警告する"),
    ("推奨の印をいつも末尾に付ける（#2071 の前）", HOOK, "        options = \"<br>\".join(recommended_option(option, recommended) if",
     "        options = \"<br>\".join(f\"**{text(option)}**（推奨）\" if", "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("下位の括弧を太字にしない", HOOK, '    return f"**{text(option[:start].lstrip())}**（推奨）**{text(option[start:].rstrip())}**"',
     '    return f"**{text(option[:start].lstrip())}**（推奨）{text(option[start:].rstrip())}"', "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("下位の括弧をエスケープしない", HOOK, '    return f"**{text(option[:start].lstrip())}**（推奨）**{text(option[start:].rstrip())}**"',
     '    return f"**{text(option[:start].lstrip())}**（推奨）**{option[start:].rstrip()}**"', "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("下位の括弧の後ろの空白を太字の中に残す", HOOK, '    return f"**{text(option[:start].lstrip())}**（推奨）**{text(option[start:].rstrip())}**"',
     '    return f"**{text(option[:start].lstrip())}**（推奨）**{text(option[start:])}**"', "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("親の文の前の空白を半角だけ落とす", HOOK, '    return f"**{text(option[:start].lstrip())}**（推奨）**{text(option[start:].rstrip())}**"',
     '    return f"**{text(option[:start].lstrip(\" \"))}**（推奨）**{text(option[start:].rstrip())}**"', "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("下位を持たない推奨の空白も落とす", HOOK, '        return f"**{text(option)}**（推奨）"',
     '        return f"**{text(option.strip())}**（推奨）"', "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("親の文の前の空白を太字の中に残す", HOOK, '    return f"**{text(option[:start].lstrip())}**（推奨）**{text(option[start:].rstrip())}**"',
     '    return f"**{text(option[:start])}**（推奨）**{text(option[start:].rstrip())}**"', "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("下位の 2 つ目を見ない", HOOK, "            if (m := head.match(top)) and second in top[m.end():]:\n",
     "            if head.match(top):\n", "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("入れ子の括弧の中を伏せない", HOOK, "            masked.append(ch if depth == 1 else SUB_OPTIONS_MASKED)\n",
     "            masked.append(ch)\n", "下位の選択肢を持つ推奨は下位の括弧の前に印"),
    ("雛形のレビューの目次のページに印が無い", "templates/mkdocs/docs/review.md", "<!-- spec-loop: review -->", "",
     "雛形のレビューの目次のページは印を持ち、空の根に写る"),
    ("表紙から目次へリンクしない", "templates/mkdocs/docs/index.md", "- [レビューの目次](review.md)", "- レビューの目次",
     "雛形を写した正本でレビューの目次が並びの順に出る"),
]
# 片方の FS でしか前の振る舞いと見分けられない変異——区別する FS では、前の振る舞いも綴り違いを開けず黙って飛ばすので、
# 番号を読む側の変異は見分けられない。綴りどおりと綴り違いが並ぶ試料は区別する FS でしか作れない
FOLD_ONLY = {"番号をパスを組み立てて読む", "入口の綴りを見ない"}
SENSITIVE_ONLY = {"区別する FS で綴り違いのほうを読む"}


def check_copies() -> None:
    """フックの写しが check-qa-csv.py の定数と同じか。"""
    hook = load_hook(PLUGIN)
    spec = importlib.util.spec_from_file_location("check_qa_csv", PLUGIN / "scripts" / "check-qa-csv.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    for name, theirs in (("QA_COLUMNS", checker.COLUMNS), ("QA_DONE", checker.DONE), ("QA_PROVISIONAL", checker.PROVISIONAL),
                         ("QA_NO_ANSWER", checker.NO_ANSWER), ("QA_OPTION_SEPARATOR", checker.OPTION_SEPARATOR),
                         ("QA_NO_RECOMMENDATION", checker.NO_RECOMMENDATION),
                         ("QA_MARKS", "".join(checker.MARKS.values()))):
        check(f"フックの {name} が check-qa-csv.py と違う", getattr(hook, name) == theirs, f"{getattr(hook, name)!r} != {theirs!r}")
    page = (PLUGIN / "templates" / "mkdocs" / "docs" / "qa.md").read_text(encoding="utf-8")
    check("雛形の docs/qa.md に qa の印が無い", "<!-- spec-loop: qa -->" in page)
    config = (PLUGIN / "templates" / "mkdocs" / "mkdocs.yml").read_text(encoding="utf-8")
    check("雛形の mkdocs.yml がフックを指していない", f"  - {HOOK.relative_to('templates/mkdocs').as_posix()}\n" in config)
    spec = importlib.util.spec_from_file_location("merge_versions_fold", PLUGIN / "scripts" / "merge-versions.py")
    merge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(merge)
    samples = ["shared", "Shared", "ＳＨＡＲＥＤ", "ſhared", "Straße", "STRASSE", "İ", "i̇", "\u304b\u3099", "\u304c", "ΣΑΣ", "σας"]
    wrong = [f"{x!r}: {hook.fold(x)!r} != {merge.fold(x)!r}" for x in samples if hook.fold(x) != merge.fold(x)]
    check("フックの fold が merge-versions.py の fold と違う", not wrong, "; ".join(wrong))
    init = importlib.util.spec_from_file_location("init_mkdocs_copy", PLUGIN / INIT)
    init_module = importlib.util.module_from_spec(init)
    init.loader.exec_module(init_module)
    check("init-mkdocs.py の PLUGINS_DIR がフックの PLUGINS_DIR と違う",
          init_module.PLUGINS_DIR == f"{Path(init_module.HOOK).parent.as_posix()}/{hook.PLUGINS_DIR}" and hook.PLUGINS_DIR == PLUGIN_HOOK,
          f"{init_module.PLUGINS_DIR!r} / {hook.PLUGINS_DIR!r}")
    check("init-mkdocs.py の HOOK が雛形のフックの場所と違う", init_module.HOOK == HOOK.relative_to("templates/mkdocs").as_posix())
    check("雛形の pyproject.toml が mkdocs を 2 未満に留めていない",
          '"mkdocs>=1.6,<2"' in (PLUGIN / "templates" / "mkdocs" / "pyproject.toml").read_text(encoding="utf-8"))


# 暫定の判別の写し（フックの `qa_is_provisional`）と本体（`check-qa-csv.py` の `is_provisional`）を同じ行に当てる（#404）。
# 本体は `状態` だけで決める——`回答` の書き方（#403 の否定・#366 の実データの形）で答えが変わらない
JUDGE_ROWS = [("暫定反映", "A（業務部 2026-10-21 の指示）"), (" 暫定反映 ", "A"),
              ("反映済み", "A（推奨案を暫定で採用。開発側の指示）"), ("反映済み", "A（暫定で採用していない）"),
              ("反映済み", "A（業務部が回答）"), ("確認中", "B（暫定で採用の予定）"), ("確認中", "未回答")]
JUDGE_MUTATIONS = [
    ("写しで暫定を見ない", '    return row["状態"].strip() == QA_PROVISIONAL\n', "    return False\n"),
    ("写しを文言の一致に戻す", '    return row["状態"].strip() == QA_PROVISIONAL\n',
     '    return row["状態"].strip() == QA_PROVISIONAL or (row["状態"].strip() == QA_DONE and "暫定で採用" in row["回答"])\n'),
    ("写しで状態の空白を落とさない", '    return row["状態"].strip() == QA_PROVISIONAL\n', '    return row["状態"] == QA_PROVISIONAL\n'),
]


def judge_mismatches(hook, checker) -> list[str]:
    rows = [{"状態": state, "回答": answer} for state, answer in JUDGE_ROWS]
    return [f"{row} → フック {hook.qa_is_provisional(row)}・本体 {checker.is_provisional(row)}"
            for row in rows if hook.qa_is_provisional(row) != checker.is_provisional(row)]


def check_judge_copy() -> None:
    """フックの暫定の判別の写しが、本体と同じ行に同じ答えを出すか（写しなので、テストが試料で突き合わせる）。"""
    spec = importlib.util.spec_from_file_location("check_qa_csv_judge", PLUGIN / "scripts" / "check-qa-csv.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    problems = judge_mismatches(load_hook(PLUGIN), checker)
    check("フックの qa_is_provisional が check-qa-csv.py の is_provisional と違う", not problems, "; ".join(problems))
    source = (PLUGIN / HOOK).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="init-mkdocs-judge-") as tmp:
        for index, (name, before, after) in enumerate(JUDGE_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_plugin(Path(tmp) / f"judge{index}")
            (mutated / HOOK).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（判別の突き合わせで殺せるはず）", bool(judge_mismatches(load_hook(mutated), checker)))


# 下位の選択肢の見分け方の写し（フックの `sub_options_start`）と原本（`qa-to-pptx.py` の `sub_options_start`）を同じ入力に当てる（#2071）。
# 入力は `test-qa-to-pptx.py` の性質のテストの生成器と試料から作る（読み込む——写さない）。seed はその `PROPERTY_SEED`
# （環境変数 `QA_PPTX_PROPERTY_SEED` で渡せる）で、落ちたら出力に出す
SUB_COPY_CASES = 2000
SUB_COPY_MUTATIONS = [
    ("写しで 2 つ目の下位を見ない", "            if (m := head.match(top)) and second in top[m.end():]:\n", "            if head.match(top):\n"),
    ("写しで 2 つ目を 1 つ目の前でも数える", "            if (m := head.match(top)) and second in top[m.end():]:\n",
     "            if (m := head.match(top)) and second in top:\n"),
    ("写しで入れ子の括弧の中を伏せない", "            masked.append(ch if depth == 1 else SUB_OPTIONS_MASKED)\n", "            masked.append(ch)\n"),
    ("写しで親のラベルを見ない", '    head = re.compile(rf"(?:[^{SUB_OPTIONS_OPEN}{SUB_OPTIONS_CLOSE}]*?: )?{re.escape(label)}1: ")\n',
     '    head = re.compile(rf"(?:[^{SUB_OPTIONS_OPEN}{SUB_OPTIONS_CLOSE}]*?: )?[A-Z]1: ")\n'),
    ("写しで何を決めるかを許さない", '    head = re.compile(rf"(?:[^{SUB_OPTIONS_OPEN}{SUB_OPTIONS_CLOSE}]*?: )?{re.escape(label)}1: ")\n',
     '    head = re.compile(rf"{re.escape(label)}1: ")\n'),
    ("写しで区切りの空白を見ない", 'SUB_OPTIONS_SEPARATOR = " ／ "\n', 'SUB_OPTIONS_SEPARATOR = "／"\n'),
]


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sub_inputs(tests) -> list[tuple[str, str]]:
    """突き合わせる (選択肢の文, ラベル) の並び——原本のテストの試料の選択肢と、性質のテストと同じ部品で作った文。"""
    inputs = [(o.strip(), o.strip().split(":", 1)[0]) for row in tests.SUB_ROWS for o in row[3].split(" / ")]
    rng = random.Random(tests.PROPERTY_SEED + 7)
    subs = ["a", "停止", "（左）", "「（停止）」", "（右（下））", " ", "é"]
    for _ in range(SUB_COPY_CASES):
        label = rng.choice("ABC")
        other = rng.choice([c for c in "ABCD" if c != label])
        parent = f"{label}: " + "".join(rng.choice(tests.PROPERTY_TOKENS + tests.PARENT_TOKENS) for _ in range(rng.randint(1, 12)))
        shape = rng.randrange(3)
        if shape == 0:
            what = rng.choice(["", "印の形: ", "x: y: ", "印の形（文字）: ", "（左（右））: "])
            tail = f"（{what}" + " ／ ".join(f"{label}{i}: " + "".join(rng.choice(subs) for _ in range(rng.randint(0, 4)))
                                           for i in range(1, rng.randint(1, 4) + 1)) + rng.choice(["）", "", "））"])
        elif shape == 1:
            tail = rng.choice(tests.NEAR_MISSES)(label, other)
        else:
            tail = ""
        inputs.append((parent + tail + "".join(rng.choice(["", "後", "（停止）", " ", "）"]) for _ in range(rng.randint(0, 2))), label))
    return inputs


def sub_mismatches(hook, pptx, inputs) -> list[str]:
    return [f"{text!r}（{label}）→ フック {hook.sub_options_start(text, label)}・原本 {pptx.sub_options_start(text, label)}"
            for text, label in inputs if hook.sub_options_start(text, label) != pptx.sub_options_start(text, label)]


# check_sub_options_copy が test-qa-to-pptx.py から読む名前
SUB_TEST_NAMES = ("PROPERTY_SEED", "SUB_ROWS", "PROPERTY_TOKENS", "PARENT_TOKENS", "NEAR_MISSES",
                  "property_I4", "property_I1", "property_I4_near")


def check_sub_options_copy() -> None:
    """フックの下位の選択肢の見分け方の写しが、原本（qa-to-pptx.py）と同じ入力に同じ答えを出すか（#2071）。"""
    hook = load_hook(PLUGIN)
    pptx = load_module(PLUGIN / "scripts" / "qa-to-pptx.py", "qa_to_pptx_sub")
    tests = load_module(REAL_REPO / "scripts" / "test-qa-to-pptx.py", "test_qa_to_pptx_sub")
    # 原本のテストの中の名前に依る——改名・削除されたら、トレースバックではなく名指しして突き合わせを飛ばす
    missing = [name for name in SUB_TEST_NAMES if not hasattr(tests, name)]
    if missing or not all(hasattr(pptx, name) for name in ("SUB_OPTIONS_OPEN", "SUB_OPTIONS_CLOSE", "SUB_OPTIONS_SEPARATOR",
                                                           "MASKED", "sub_options_start")):
        check("下位の見分け方の突き合わせが読む名前が原本・原本のテストに無い", False,
              f"test-qa-to-pptx.py に無い: {missing}" if missing else "qa-to-pptx.py の定数か sub_options_start が無い")
        return
    seed = f"seed {tests.PROPERTY_SEED}（QA_PPTX_PROPERTY_SEED で渡せる）"
    for name, theirs in (("SUB_OPTIONS_OPEN", pptx.SUB_OPTIONS_OPEN), ("SUB_OPTIONS_CLOSE", pptx.SUB_OPTIONS_CLOSE),
                         ("SUB_OPTIONS_SEPARATOR", pptx.SUB_OPTIONS_SEPARATOR), ("SUB_OPTIONS_MASKED", pptx.MASKED)):
        check(f"フックの {name} が qa-to-pptx.py と違う", getattr(hook, name) == theirs, f"{getattr(hook, name)!r} != {theirs!r}")
    inputs = sub_inputs(tests)
    found = sum(pptx.sub_options_start(text, label) is not None for text, label in inputs)
    # 陽性対照: 入力に下位と読む文も読まない文も十分ある（片方だけなら、見分け方の違いが出ない）
    check(f"突き合わせの入力に下位と読む文と読まない文が両方ない（{found}/{len(inputs)}。{seed}）", 100 <= found <= len(inputs) - 100)
    problems = sub_mismatches(hook, pptx, inputs)
    check(f"フックの sub_options_start が qa-to-pptx.py と違う（{seed}）", not problems, "; ".join(problems[:3]))
    # 性質のテスト（原本のテストの I4・I1・I4 の近い形）を、フックの写しで描く印の位置に当てる
    marked = SimpleNamespace(marked_option=lambda text, label: (
        f"{text}（推奨）" if (start := hook.sub_options_start(text, label)) is None else f"{text[:start]}（推奨）{text[start:]}"))
    for prop in (tests.property_I4, tests.property_I1, tests.property_I4_near):
        result = prop(marked)
        check(f"フックの写しが {prop.__name__} を破る（{seed}）", result is True, repr(result))
    source = (PLUGIN / HOOK).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="init-mkdocs-sub-") as tmp:
        for index, (name, before, after) in enumerate(SUB_COPY_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_plugin(Path(tmp) / f"sub{index}")
            (mutated / HOOK).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（下位の見分け方の突き合わせで殺せるはず。{seed}）",
                  bool(sub_mismatches(load_hook(mutated), pptx, inputs)))


REVIEW_ROW = re.compile(r"^(\S+) `([^`]+)`(?:（`docs/([^`]+)`）)?$")


def review_rows(text: str) -> list[tuple]:
    """`tree.md` の「ドキュメントのツール」の「レビューの目次」の表を (アンカー, 項目, [(種類, パス, ページ)]) の列にする。"""
    section = text.split("\n## ドキュメントのツール\n", 1)[-1].split("\n## ", 1)[0]
    rows, inside = [], False
    for line in section.splitlines():
        line = line.strip()
        if line == "| 項目 | アンカー | 出どころ |":
            inside = True
            continue
        if not inside or line.startswith("| ---"):
            continue
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        sources = []
        for part in cells[2].split("・"):
            match = REVIEW_ROW.match(part.strip())
            sources.append((match.group(1), match.group(2), match.group(3)) if match else ("?", part, None))
        rows.append((cells[1].strip("`"), cells[0], sources))
    return rows


def review_copy_mismatches(hook, text: str) -> list[str]:
    """フックの REVIEW_ITEMS（写し）と `tree.md` の表（原本）の食い違い。ディレクトリの種類は原本で `/` で終わる。"""
    copy = [(hook.REVIEW_ANCHOR + name, title, [(kind, path + ("/" if kind in hook.REVIEW_DIRS else ""), page) for kind, path, page in sources])
            for name, title, sources in hook.REVIEW_ITEMS]
    rows = review_rows(text)
    problems = [] if copy == rows else [f"写し {copy!r} != 原本 {rows!r}"]
    if [title for _, title, _ in rows] != REVIEW_ORDER:
        problems.append(f"原本の並び {[title for _, title, _ in rows]} が Issue の並びと違う")
    section = text.split("\n## ドキュメントのツール\n", 1)[-1].split("\n## ", 1)[0]
    problems += [f"原本に種類 {kind} の文「{words}」が無い" for kind, words in hook.REVIEW_KINDS.items() if f"「{words}」" not in section]
    problems += [f"原本の表の種類 {kind} を本体が知らない" for _, _, sources in rows for kind, _, _ in sources if kind not in hook.REVIEW_KINDS]
    head = text.split("\n## ", 1)[0]  # 冒頭のツリー
    problems += [f"出どころ {path} が冒頭のツリーに無い" for _, _, sources in rows for _, path, _ in sources
                 if path.rstrip("/").rsplit("/", 1)[-1] not in head]
    return problems


REVIEW_COPY_MUTATIONS = [
    ("写しの出どころのパスを変える", '("表", "shared/nfr.csv", None)', '("表", "shared/nfrs.csv", None)'),
    ("写しの表示用のページを落とす", '("表", "shared/infra.csv", "infra.md")', '("表", "shared/infra.csv", None)'),
    ("写しの未検討の文を変える", 'REVIEW_KINDS = {"表": "表が無い（未検討）"', 'REVIEW_KINDS = {"表": "表が無い"'),
]


def check_review_copy() -> None:
    """レビューの目次の並びと出どころ（#1795）——フックの写しが原本（`tree.md`）と一致し、原本の並びが Issue の並びで、出どころが冒頭のツリーに在るか。"""
    text = REFERENCE.read_text(encoding="utf-8")
    problems = review_copy_mismatches(load_hook(PLUGIN), text)
    check("フックの REVIEW_ITEMS が references/tree.md の「レビューの目次」と違う", not problems, "; ".join(problems))
    swapped = text.replace("  | 移行 | `review-migration` |", "  | 移行 | `review-migrate` |")
    check("原本を崩しても突き合わせが食い違いを言わない（陽性対照）", swapped != text and bool(review_copy_mismatches(load_hook(PLUGIN), swapped)))
    source = (PLUGIN / HOOK).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="init-mkdocs-review-") as tmp:
        for index, (name, before, after) in enumerate(REVIEW_COPY_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_plugin(Path(tmp) / f"review{index}")
            (mutated / HOOK).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}（原本との突き合わせで殺せるはず）", bool(review_copy_mismatches(load_hook(mutated), text)))


def check_reference() -> None:
    text = REFERENCE.read_text(encoding="utf-8")
    check("references/tree.md に「ドキュメントのツール」の節が無い", "\n## ドキュメントのツール\n" in text)
    section = text.split("\n## ドキュメントのツール\n", 1)[-1].split("\n## ", 1)[0]
    for word in ("scripts/init-mkdocs.py", "mkdocs.yml", "docs/qa.md", "docs/decision-table.md", "docs/infra.md", "docs/glossary.md", "`glossary` の印", "docs/mocks.md", "`mocks` の印", "shared/",
                 "`qa-csv.md` の「本文での番号」", "CSV へ直接リンクしない",
                 "spec-loop 0.31.0 で、フックは素の本文の URL の中の番号を書き換えなくなり",
                 "`hooks/spec_loop_plugins/<名前>.py`", "`init-mkdocs.py --hook <ファイル>`", "`spec_loop_mocks(docs_dir)`",
                 "どちらのプラグインも `mkdocs.yml` を書き換えない", "spec-loop 0.99.0 で、フックはほかのプラグインのフックを登録する口",
                 "docs/review.md", "`review` の印", "spec-loop 0.150.0 で、フックは `review` の印", "表が無い（未検討）",
                 "spec-review の回の終わりの報告で、追従した成果物を挙げるときは",
                 "spec-loop 0.185.1 で、フックは推奨の選択肢が下位の選択肢"):
        check(f"references/tree.md の「ドキュメントのツール」に {word} が無い", word in section)
    qa = (PLUGIN / "references" / "qa-csv.md").read_text(encoding="utf-8")
    check("references/qa-csv.md に「本文での番号」の節が無い", "\n## 本文での番号\n" in qa)


def main() -> int:
    # umask を mkstemp の 0600 にならない値に固定する（077 だと 0o666 & ~077 == 0600 で、権限を直さない変異が殺せない）
    os.umask(0o022)
    with tempfile.TemporaryDirectory(prefix="init-mkdocs-test-") as tmp:
        tmp_path = Path(tmp)
        plugin = copy_plugin(tmp_path / "plugin")
        sensitive = case_sensitive(tmp_path / "fs-probe")
        print(f"一時ディレクトリの FS: {'大文字小文字を区別する' if sensitive else '区別しない'}（{tmp_path}）")
        if os.environ.get(REQUIRE_CASE_FOLD) == "1" and sensitive:
            check(f"{REQUIRE_CASE_FOLD}=1 なのに一時ディレクトリ（{tmp_path}）が大文字小文字を区別する（区別しない FS の試料を走らせていない）", False)
        skipped = []
        for index, (name, case) in enumerate(CASES.items()):
            check(f"試料が期待どおりでない: {name}", case(plugin, tmp_path / f"case{index}"))

        for index, (name, target, *edits, killer) in enumerate(MUTATIONS):
            if (name in FOLD_ONLY and sensitive) or (name in SENSITIVE_ONLY and not sensitive):
                skipped.append(name)
                continue
            pairs = edits[0] if len(edits) == 1 else [tuple(edits)]
            source = (PLUGIN / target).read_text(encoding="utf-8")
            counts = [source.count(before) for before, _ in pairs]
            if counts != [1] * len(pairs):
                check(f"変異が届いていない: {name}", False, f"壊す箇所の出現回数が {counts}")
                continue
            for before, after in pairs:
                source = source.replace(before, after)
            mutated = copy_plugin(tmp_path / f"mut{index}")
            (mutated / target).write_text(source, encoding="utf-8")
            try:
                survived = CASES[killer](mutated, tmp_path / f"mutwork{index}")
            except Exception:  # 壊した本体が例外で落ちるのも「期待どおりでない」
                survived = False
            finally:
                # 変異ごとの写しを残さない——CI の大文字小文字を区別しない FS（512M）は、写しを全部残すと埋まる（#2071 で変異が 187 本になって埋まった）
                shutil.rmtree(mutated, ignore_errors=True)
                shutil.rmtree(tmp_path / f"mutwork{index}", ignore_errors=True)
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not survived)
    check_copies()
    check_judge_copy()
    check_sub_options_copy()
    check_review_copy()
    check_reference()

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS) - len(skipped)} 件・写しと原本の照合"
          + (f"（この FS では見分けられない変異 {len(skipped)} 件を飛ばした: {', '.join(skipped)}）" if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
