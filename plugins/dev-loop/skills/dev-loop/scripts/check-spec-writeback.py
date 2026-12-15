#!/usr/bin/env python3
"""spec-loop の正本があるリポジトリで、仕様にある振る舞いを変える周が、申告と正本への戻しを残しているかを見る（#1001）。

    python3 <このスキルの base ディレクトリ>/scripts/check-spec-writeback.py <base> [--plan <計画ファイル>]
    python3 <このスキルの base ディレクトリ>/scripts/check-spec-writeback.py --spec-loop-dir [<リポジトリの根>]

2 つ目の形は **spec-loop の置き場所**（`scaffold/`・`spec-review/` などを置くディレクトリ。直下なら `.`。#1945）を出すだけ——`references/spec-gap.md` の比べ方のコマンドが読む。
読み方は spec-loop の `scripts/merge-versions.py` の `spec_loop_dir` の写しの `spec_loop_dir`（決まりの原本は spec-loop の `references/versions.md` の「spec-loop の置き場所」）。決められなければ 2。

**周が PR を作る前に、worktree を cwd にして素の 1 行で呼ぶ**（`SKILL.md` 手順 6。終了コードで分岐する）。
`<base>` は周の base（計画ファイルの「周の在り処」の SHA）。**main を取り込んだ後は、`SKILL.md` 手順 4 の式を当て直した SHA を渡す**
——記録した古い SHA のままだと、main が変えた緑のケースの一覧がこの周の変更に見える。
**規定（いつ申告するか・値の意味・変える周が残すもの・赤になったときにどうするか）の原本は `references/spec-writeback.md`**。

## なぜ要るか

spec-loop → dev-loop は仕様からコードへの向きのずれを何重にも見ているが、**コードから仕様への向き**——spec-loop から来ていない周
（障害の修正・小さな改修）が、仕様にある機能の利用者に見える振る舞いを変えた——を正本に戻す道が無かった。
**周に申告させ、変える周には正本に起票する行を残させ、申告漏れの一部（緑のケースの一覧から載った行を外した・指紋を変えた）を赤くする。**

## 読むもの

- **正本の有無**（どれも無ければ 0。申告も計画も求めない）:
    - **同じリポジトリ**: `docs/v<数字>/` の下に `shared/`・`requirements/`・`spec/` のどれかがあり、**どれかの版の `shared/qa.csv` の見出しの行が
      spec-loop の Q&A 表の形（`COLUMNS` の先頭 3 つで始まる）**——版ごとの API 仕様（`docs/v1/spec/openapi.yaml`）だけのリポジトリを正本と取り違えない。
      **作業中の版は番号が最大のもの**（`spec-gap.md` の「差し戻す」と同じ。出力に名前を出すだけ）。
      **`docs` は正本のディレクトリの既定の名前**——リポジトリの根の `CLAUDE.md` の `正本のディレクトリ: <名前>` の行があれば、その名前の下を見る（#1620。
      読み方は spec-loop の `scripts/merge-versions.py` の `canon_dir` の写しの `canon_dir`。行が 2 本以上・名前の形が違う・`CLAUDE.md` が権限で読めない・UTF-8 で読めないのに行があれば 2。行が無ければ、UTF-8 で読めない `CLAUDE.md` でも `docs`）。
    - **別のリポジトリ**: `.claude/dev-loop.md` の行頭の `仕様の正本: <owner>/<repo>`（コードフェンスと HTML コメントの中は数えない。
      読み方は同じ場所の `check-unattended-env.py` の `visible_lines`・`read_dev_loop_md` を読み込む——写さない）か、
      リポジトリの根の `scaffold-source.txt`（spec-loop プラグインの `tree.md` の「Red テストを CI で走らせ続ける」。写した元の正本を名指す）。
      **同じリポジトリの正本があれば、そちらを採る。**
- **差分**: `git diff --name-only --no-renames <base>`（**2 点**——未コミットの変更・消したファイルも入る）。緑のケースの一覧を見つけるためだけに使う。
- **計画ファイル**: `--plan`、無ければブランチ名 `issue/<n>-…` から `docs/plans/issue-<n>.md`・`.claude/plans/issue-<n>.md`。
  CI の detached HEAD では `GITHUB_HEAD_REF`・`GITHUB_REF_NAME` を先に見る。**Issue の番号**は、ブランチ名か計画ファイルの名前（`issue-<n>.md`）から取る。
- **申告**: 計画ファイルの行頭の `仕様の振る舞い: <値>`（箇条書きの `- ` は前に置いてよい。コードフェンスの中は数えない）。値は `VALUES` のどれか。
- **変える周が残すもの**（正本が同じリポジトリでも別のリポジトリでも同じ）: 計画ファイルの行頭の `正本に起票する行: <CSV の 1 行>`
  （Q&A 表の列の順。`No` は空でよい。コードフェンスの中は数えない）で、列の数が `COLUMNS` と同じで、
  起票元が `開発（#<n>）`・回答が `未回答`・状態が `確認中` のもの。**正本の Q&A 表は読まない**——周は正本の表に書かない（`references/spec-writeback.md`）。
  **計画ファイルが git に載っている（`git ls-files` に出る）こと**も見る——gitignore した `.claude/plans/` の計画に書いた行は、worktree と一緒に消える。
- **緑のケースの一覧**: 差分にある、名前が `scaffold-green.txt` のファイル（置き場所は問わない）。base の時点と今の、
  `#` で始まらない行の（ケースの名前, 指紋）の組を比べる——base の組が今の一覧に無ければ「減った」（行を外した・指紋を変えた）。

## 終了コード

- **0**: 正本が無い。または、申告が 1 本で値が決まったもので、`変える` なら残すものがあり、緑のケースの一覧から載った行が減っていない（値が `spec-loop の Issue` なら減っていてもよい）
- **1**: 正本があるのに——申告が無い・2 本以上・値が決まったものでない／`変える` なのに残すものが無い／`spec-loop の Issue` 以外の値で、緑のケースの一覧から載った組が減った
- **2**: 判定できない——git が失敗した・正本があるのに計画ファイルが見つからない・読めない・`変える` なのに Issue の番号が取れない・正本のディレクトリの名前を決められない（**緑ではない**）

## 何を守り、何を守らないか

守る:

- **正本があれば、申告が 1 本で決まった値でない限り 0 にしない**——行が無い・別の値・2 本以上・フェンスの中だけ、のどれも 1
- **正本があるのに計画が見つからなければ 0 にしない**（2）
- **正本のディレクトリの名前を変えた正本（`正本のディレクトリ: <名前>`）を「正本が無い」と読まない**——名前を決められなければ 0 にしない（2）
- **正本が無ければ、申告の有無に依らず 0**——`docs/` があるだけ・`docs/v1-notes/` のような名前・版のディレクトリに `shared/`・`requirements/`・`spec/` が無い・
  どの版にも spec-loop の形の `shared/qa.csv` が無い（`docs/v1/spec/openapi.yaml` だけ）・`.claude/dev-loop.md` の HTML コメントの中の `仕様の正本:`、は正本ではない
- **`変える` の周は、計画の `正本に起票する行:` が無いか、列の数・起票元 `開発（#<この Issue>）`・回答 `未回答`・状態 `確認中` のどれかで合わなければ 1**——
  正本の表に直接足しただけ、も 1（周は正本の表に書かない）。計画ファイルが git に載っていなければ、行があっても 1
- **緑のケースの一覧から載った組（名前と指紋）が減ったら、値が `spec-loop の Issue` でない限り 1**——一覧ごと消した・`--accept-changed` で外した・
  Red テストを直して `record` し直した（名前は同じで指紋が変わった）、も減ったに数える
- **未コミットの変更・消した一覧・下の階層の一覧を落とさない**

守らない:

- **申告の真偽**——`変えない` と書けば、一覧の行を減らさない限り通る。仕様にある振る舞いを変えたかは、緑のケースの一覧が覆う範囲だけを
  spec-loop の `green-list.py check`（製品の CI）が見る。Red テストの無い振る舞い（仕様の原文にしかない振る舞い）の申告漏れは見えない
- **`spec-loop の Issue` の真偽**——Issue の本文（`spec-loop-handoff` の印）は読まない（`gh` を呼ばない）
- **計画の行の中身**——質問が利用者の言葉か・選択肢が 2 つ以上か（このスクリプトは列の数と値 3 つだけを見る）
- **正本の表に実際に足されたか**——周は正本の表に書かない。足すのは人である（`references/spec-writeback.md`）
- **`scaffold-green.txt` でない名前の一覧**（spec-loop の `green-list.py --list <別のパス>`）——比べない
- **一覧を別の場所へ移した周**——差分は改名を追わない（`--no-renames`）ので、移す前の一覧の組が全部「減った」と出る（赤の側に倒れる）

標準ライブラリのみ。
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

# 申告の値（原本は `references/spec-writeback.md` の「申告」。テストが突き合わせる）
CHANGE = "変える"
NO_CHANGE = "変えない"
FROM_SPEC_LOOP = "spec-loop の Issue"
VALUES = (CHANGE, NO_CHANGE, FROM_SPEC_LOOP)

# Q&A 表の列（spec-loop の `check-qa-csv.py` の `COLUMNS` の写し——dev-loop から spec-loop を相対パスで指せない。テストが突き合わせる）
COLUMNS = ["No", "起票元", "質問", "選択肢", "推奨", "推奨の理由", "回答", "反映先", "状態", "費用への影響"]
NO_ANSWER = "未回答"
OPEN_STATE = "確認中"

DECLARE = re.compile(r"^(?:[-*]\s+)?仕様の振る舞い:\s*(.*?)\s*$")
ROW_LINE = re.compile(r"^(?:[-*]\s+)?正本に起票する行:\s*(.*?)\s*$")
CANONICAL_DECL = re.compile(r"^(?:[-*]\s+)?仕様の正本:\s*(.*?)\s*$")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
VERSION_DIR = re.compile(r"^v([0-9]+)$")
CANONICAL_PARTS = ("shared", "requirements", "spec")
GREEN_LIST = "scaffold-green.txt"
SCAFFOLD_SOURCE = "scaffold-source.txt"
PLAN_TEMPLATES = ("docs/plans/issue-{}.md", ".claude/plans/issue-{}.md")
HERE = Path(__file__).resolve().parent


def scan(text: str, pattern: re.Pattern) -> list[str]:
    """行頭の `pattern` の値を、出てきた順に返す。**コードフェンスの中は数えない。**"""
    values: list[str] = []
    fence = None
    for line in text.splitlines():
        m = FENCE.match(line)
        if m:
            mark = m.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence) and not line.strip()[len(mark):].strip():
                fence = None
            continue
        if fence is not None:
            continue
        d = pattern.match(line)
        if d:
            values.append(d.group(1))
    return values


def is_qa_table(path: Path) -> bool:
    """spec-loop の Q&A 表の見出しの行か（`COLUMNS` の先頭 3 つで始まる）。"""
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            head = next(csv.reader(f), [])
    except (OSError, UnicodeDecodeError, csv.Error):
        return False
    return [c.strip() for c in head[:3]] == COLUMNS[:3]


# 正本のディレクトリの名前（#1620）——spec-loop の `scripts/merge-versions.py` の `canon_dir` の写し（dev-loop から spec-loop を相対パスで
# 指せないので写す。このリポジトリの `scripts/test-canon-dir.py` が同じ試料で原本と突き合わせる。`formal-sync.py` はこの写しを読む）
CANON_DIR_DEFAULT = "docs"
CANON_DIR_KEY = "正本のディレクトリ:"
CANON_DIR_FILE = "CLAUDE.md"
CANON_DIR_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CANON_DIR_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class CanonDirError(Exception):
    """正本のディレクトリの名前を決められない（`CLAUDE.md` が読めない・UTF-8 で読めないのに行がある・行が 2 本以上・名前の形が違う）。黙って `docs` を読まない。
    `CLAUDE.md` が無い・ディレクトリ・UTF-8 で読めないが行が無いときは `docs`（拒否しない）。"""


# UTF-8 で読めない `CLAUDE.md` に鍵がありうるかを見る符号化（日本語の文書で使われるもの）。ファイル全体を読めなくても（符号化が混ざっていても）
# 見つかるように、鍵の語をそれぞれの符号化にしたバイト列がファイルのどこかにあるかで見る（#1620 の /code-review 2 パス目）
CANON_DIR_OTHER_ENCODINGS = ("utf-8", "cp932", "euc_jp", "utf-16-le", "utf-16-be")


def key_bytes_present(data: bytes) -> bool:
    """`data` のどこかに、鍵の語（`正本のディレクトリ`）をどれかの符号化にしたバイト列があるか。"""
    word = CANON_DIR_KEY[:-1]
    return any(word.encode(encoding) in data for encoding in CANON_DIR_OTHER_ENCODINGS)


def canon_dir(repo: Path) -> str:
    """リポジトリの根 `repo` の、正本のディレクトリの名前。`CLAUDE.md` が無いか行が無ければ `docs`。決められなければ `CanonDirError`。"""
    path = Path(repo) / CANON_DIR_FILE
    try:
        data = path.read_bytes()
    except (FileNotFoundError, IsADirectoryError):
        return CANON_DIR_DEFAULT
    except OSError as e:
        raise CanonDirError(f"{path}: 読めない（{e.strerror}）——正本のディレクトリの名前（`{CANON_DIR_KEY}` の行）を決められない") from None
    # UTF-8 で読めない `CLAUDE.md` は、行があるときだけ止める——行が無ければ既定（spec-loop を使わないリポジトリの `CLAUDE.md` で止めない。#1620 の /code-review 1 パス目）
    try:
        text, undecodable = data.decode("utf-8-sig"), False
    except UnicodeDecodeError:
        text, undecodable = data.decode("utf-8-sig", errors="replace"), True
    values = []
    fence = None
    for line in text.splitlines():
        m = CANON_DIR_FENCE.fullmatch(line)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = (m.group(1)[0], len(m.group(1)))
                continue
        else:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
                fence = None
            continue
        for key in (CANON_DIR_KEY, CANON_DIR_KEY[:-1] + "："):
            if line.startswith(key):
                values.append(line[len(key):].strip())
                break
    if undecodable and (values or key_bytes_present(data)):
        # UTF-8 で読めず、鍵がありうる（UTF-8 の行か、どれかの符号化の鍵の語のバイト列）——黙って `docs` を読まない（#1620 の 2 パス目）
        raise CanonDirError(f"{path}: UTF-8 として読めない（`{CANON_DIR_KEY}` の行がありうる）——正本のディレクトリの名前を決められない。UTF-8 で書き直す")
    if not values:
        return CANON_DIR_DEFAULT
    if len(values) >= 2:
        raise CanonDirError(f"{path}: `{CANON_DIR_KEY}` の行が {len(values)} 本ある——1 本だけ書く（spec-loop の references/versions.md の「正本のディレクトリ」）")
    name = values[0]
    if not CANON_DIR_NAME.fullmatch(name):
        raise CanonDirError(f"{path}: `{CANON_DIR_KEY} {name}` は正本のディレクトリの名前にならない——リポジトリの根の直下の 1 つのディレクトリの名前"
                            "（英数字で始まり、英数字・`.`・`_`・`-` だけ）を書く（spec-loop の references/versions.md の「正本のディレクトリ」）")
    return name


# spec-loop の置き場所（#1945）——spec-loop の `scripts/merge-versions.py` の `spec_loop_dir` の写し（同じ理由で写す。`scripts/test-spec-loop-dir.py` が
# 同じ試料で原本と突き合わせる）。`spec-gap.md` の比べ方のコマンドが `--spec-loop-dir` で読み、`scaffold/` などの置き場所を決める
SPEC_LOOP_DIR_KEY = "spec-loop の置き場所:"
SPEC_LOOP_DIR_ROOT = "."
SPEC_LOOP_DIR_DEFAULT = "_spec-loop"
SPEC_LOOP_ENTRIES = ("spec-review", "reviews", "mock-review", "scaffold", "hooks/spec_loop_pages.py", "hooks/spec_loop_plugins")
SPEC_LOOP_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")
SPEC_LOOP_RECORDS = {
    "spec-review": re.compile(r"v[0-9]+(-[a-z]+)?\.csv"),
    "reviews": re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}"),
    "mock-review": re.compile(r"v[0-9]+\.csv"),
    "scaffold": re.compile(r"openapi\.json|types\.py|tests"),
}
SPEC_LOOP_VERSION_LIKE = re.compile(r"v[0-9]")


class SpecLoopDirError(CanonDirError):
    """spec-loop の置き場所を決められない。黙って直下を読まない。"""


def line_values(repo: Path, key: str, what: str, error=None) -> list[str]:
    """`CLAUDE.md` のコードフェンスの外の行頭の `key`（コロンは全角も）の値の一覧（原本の `line_values` の写し）。"""
    error = error or CanonDirError
    path = Path(repo) / CANON_DIR_FILE
    try:
        data = path.read_bytes()
    except (FileNotFoundError, IsADirectoryError):
        return []
    except OSError as e:
        raise error(f"{path}: 読めない（{e.strerror}）——{what}（`{key}` の行）を決められない") from None
    try:
        text, undecodable = data.decode("utf-8-sig"), False
    except UnicodeDecodeError:
        text, undecodable = data.decode("utf-8-sig", errors="replace"), True
    values = []
    fence = None
    for line in text.splitlines():
        m = CANON_DIR_FENCE.fullmatch(line)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = (m.group(1)[0], len(m.group(1)))
                continue
        else:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
                fence = None
            continue
        for k in (key, key[:-1] + "："):
            if line.startswith(k):
                values.append(line[len(k):].strip())
                break
    if undecodable and (values or any(key[:-1].encode(enc) in data for enc in CANON_DIR_OTHER_ENCODINGS)):
        raise error(f"{path}: UTF-8 として読めない（`{key}` の行がありうる）——{what}を決められない。UTF-8 で書き直す")
    return values


def spec_loop_entries(base: Path) -> list[str]:
    found = []
    for name in SPEC_LOOP_ENTRIES:
        current = Path(base)
        for part in name.split("/"):
            try:
                if part not in os.listdir(current):
                    break
            except OSError:
                break
            current = current / part
        else:
            found.append(name)
    return found


def spec_loop_records(base: Path) -> list[str]:
    found = []
    for name in spec_loop_entries(base):
        pattern = SPEC_LOOP_RECORDS.get(name)
        try:
            if pattern is None or any(pattern.fullmatch(child) for child in os.listdir(Path(base) / name)):
                found.append(name)
        except OSError:
            continue
    return found


def spec_loop_dir(repo: Path) -> str:
    """リポジトリの根 `repo` からの、spec-loop の置き場所の相対パス（直下なら `.`）。決められなければ `SpecLoopDirError`（か `CanonDirError`）。"""
    repo = Path(repo)
    if not repo.is_dir():
        raise SpecLoopDirError(f"{repo}: ディレクトリでない——spec-loop の置き場所を決められない")
    canon = canon_dir(repo)
    default = f"{canon}/{SPEC_LOOP_DIR_DEFAULT}"
    path = repo / CANON_DIR_FILE
    where = "（spec-loop の references/versions.md の「spec-loop の置き場所」）"
    values = line_values(repo, SPEC_LOOP_DIR_KEY, "spec-loop の置き場所", SpecLoopDirError)
    legacy = spec_loop_entries(repo)
    if len(values) >= 2:
        raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY}` の行が {len(values)} 本ある——1 本だけ書く{where}")
    if not values and legacy:
        place = SPEC_LOOP_DIR_ROOT
    elif not values:
        current = repo
        for part in default.split("/"):
            current = current / part
            if current.is_symlink():
                raise SpecLoopDirError(f"{repo}: 既定の spec-loop の置き場所 `{default}` はシンボリックリンク（{current}）を経る{where}")
        place = default
    elif values[0] == SPEC_LOOP_DIR_ROOT:
        place = SPEC_LOOP_DIR_ROOT
    else:
        value = values[0]
        parts = value[:-1].split("/") if value.endswith("/") and len(value) > 1 else value.split("/")
        if "\\" in value or value.startswith("/") or not all(SPEC_LOOP_PART.fullmatch(part) for part in parts):
            raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY} {value}` は置き場所にならない{where}")
        if parts[0] != canon:
            raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY} {value}` は正本のディレクトリ（`{canon}/`）の下でない{where}")
        if len(parts) < 2:
            raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY} {value}` は正本のディレクトリそのもの{where}")
        if SPEC_LOOP_VERSION_LIKE.match(parts[1].lower()):
            raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY} {value}` は版のディレクトリの中{where}")
        current = repo
        for part in parts:
            current = current / part
            if current.is_symlink():
                raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY} {value}` はシンボリックリンク（{current}）を経る{where}")
        place = "/".join(parts)
    rootside = spec_loop_records(repo) if values else legacy
    label = {SPEC_LOOP_DIR_ROOT: "直下"}
    chosen = rootside if place == SPEC_LOOP_DIR_ROOT else spec_loop_entries(repo / place)
    opposite = []
    for side in (SPEC_LOOP_DIR_ROOT, default):
        if side != place:
            found = rootside if side == SPEC_LOOP_DIR_ROOT else spec_loop_entries(repo / side)
            if found:
                opposite.append(f"{label.get(side, f'`{side}/`')}（{'・'.join(found)}）")
    if opposite and chosen:
        raise SpecLoopDirError(f"{repo}: spec-loop の記録が{label.get(place, f'`{place}/`')}（{'・'.join(chosen)}）と{'・'.join(opposite)}の両方に在る——どちらを読むか決められない{where}")
    if opposite and values:
        raise SpecLoopDirError(f"{path}: `{SPEC_LOOP_DIR_KEY} {values[0]}` の行は置き場所を `{place}` にするのに、spec-loop の記録は{'・'.join(opposite)}にだけ在る{where}")
    return place


def working_version(root: Path) -> int | None:
    """同じリポジトリの正本の作業中の版（番号が最大のもの）。正本でなければ None。正本のディレクトリの名前を決められなければ `CanonDirError`。"""
    docs = root / canon_dir(root)
    if not docs.is_dir():
        return None
    found = []
    for child in docs.iterdir():
        m = VERSION_DIR.match(child.name)
        if m and child.is_dir() and any((child / part).is_dir() for part in CANONICAL_PARTS):
            found.append((int(m.group(1)), child))
    if not any(is_qa_table(child / "shared" / "qa.csv") for _, child in found):
        return None
    return max(n for n, _ in found)


def dev_loop_md_lines(root: Path) -> list[str]:
    """`.claude/dev-loop.md` の、フェンスと HTML コメントの外の行（同じ場所の `check-unattended-env.py` を読み込む——写さない）。"""
    spec = importlib.util.spec_from_file_location("check_unattended_env", HERE / "check-unattended-env.py")
    env = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env)
    try:
        text = env.read_dev_loop_md(root)
    except (OSError, UnicodeDecodeError):
        return []
    return list(env.visible_lines(text)) if text else []


def separate_canonical(root: Path) -> str | None:
    """別のリポジトリの正本の名前（宣言か `scaffold-source.txt`）。無ければ None。"""
    values = [m.group(1) for m in map(CANONICAL_DECL.match, dev_loop_md_lines(root)) if m and m.group(1)]
    if values:
        return values[0]
    src = root / SCAFFOLD_SOURCE
    if src.is_file():
        try:
            line = src.read_text(encoding="utf-8").strip().splitlines()
        except (OSError, UnicodeDecodeError):
            line = []
        name = line[0].split("@")[0].strip() if line else ""
        return name or SCAFFOLD_SOURCE
    return None


def writeback_ok(fields: dict[str, str], issue: str) -> bool:
    return (fields.get("起票元", "").strip() == f"開発（#{issue}）"
            and fields.get("回答", "").strip() == NO_ANSWER
            and fields.get("状態", "").strip() == OPEN_STATE)


def plan_rows(plan_text: str) -> list[dict[str, str]]:
    rows = []
    for value in scan(plan_text, ROW_LINE):
        try:
            cells = next(csv.reader([value]))
        except (csv.Error, StopIteration):
            continue
        if len(cells) == len(COLUMNS):
            rows.append(dict(zip(COLUMNS, cells)))
    return rows


def green_pairs(text: str | None) -> set[tuple[str, str]]:
    """緑のケースの一覧の (ケースの名前, 指紋) の組。"""
    pairs = set()
    for line in (text or "").splitlines():
        cells = line.split()
        if cells and not cells[0].startswith("#"):
            pairs.add((cells[0], cells[1] if len(cells) > 1 else ""))
    return pairs


def judge(*, version: int | None, separate: str | None, plan_text: str | None, issue: str | None,
          green: list[tuple[str, str | None, str | None]], plan_tracked: bool = True) -> tuple[int, str]:
    """(終了コード, 理由)。`green` は (一覧のパス, base の中身, 今の中身)。"""
    if version is None and separate is None:
        return 0, "spec-loop の正本が無い（docs/v<n>/ も `仕様の正本:` の宣言も scaffold-source.txt も無い）——該当なし"
    if plan_text is None:
        return 2, "正本があるのに計画ファイルが見つからない——申告を判定できない（緑ではない）"
    values = scan(plan_text, DECLARE)
    if not values:
        return 1, "計画に `仕様の振る舞い:` の行が無い"
    if len(values) > 1:
        return 1, f"計画に `仕様の振る舞い:` の行が {len(values)} 本ある（1 本だけ置く）"
    value = values[0]
    if value not in VALUES:
        return 1, f"計画の申告の値が決まったものでない（`{value}`。{' / '.join(VALUES)} のどれか）"
    if value != FROM_SPEC_LOOP:
        removed = sorted({f"{path}: {name}" for path, old, now in green for name, _ in green_pairs(old) - green_pairs(now)})
        if removed:
            return 1, ("緑のケースの一覧から載った行が減ったか指紋が変わった（" + "、".join(removed) + "）——Red テストが覆う仕様の振る舞いを外している。"
                       "一覧から外さず、references/spec-writeback.md の「Red テストが赤になったら」に従う")
    if value != CHANGE:
        return 0, f"申告は `{value}`"
    if issue is None:
        return 2, "申告が `変える` なのに Issue の番号が取れない（ブランチ名 issue/<n>-… か計画ファイルの名前 issue-<n>.md）——判定していない（緑ではない）"
    where = f"docs/v{version}/" if version is not None else separate
    if not plan_tracked:
        return 1, ("申告が `変える` なのに、計画ファイルが git に載っていない（gitignore した `.claude/plans/` など）——計画の行が worktree と一緒に消える。"
                   "`docs/plans/` のような commit する場所に置く")
    if any(writeback_ok(r, issue) for r in plan_rows(plan_text)):
        return 0, f"申告は `変える`。正本（{where}）に起票する行が計画にある"
    return 1, (f"申告が `変える` なのに、計画に正本（{where}）に起票する `正本に起票する行:` の行"
               f"（列 {len(COLUMNS)} 個・起票元 `開発（#{issue}）`・回答 `{NO_ANSWER}`・状態 `{OPEN_STATE}`）が無い")


def git(*args: str) -> tuple[int, str]:
    # core.quotePath=false: 非 ASCII のパスを "\343…" と引用符で包ませない
    proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout


def changed_paths(base: str) -> list[str] | None:
    rc, diff = git("diff", "--name-only", "--no-renames", base)
    if rc != 0:
        return None
    return [line for line in diff.splitlines() if line.strip()]


def at_base(base: str, path: str) -> str | None:
    rc, out = git("show", f"{base}:{path}")
    return out if rc == 0 else None


def read_now(root: Path, path: str) -> str | None:
    f = root / path
    try:
        return f.read_text(encoding="utf-8") if f.is_file() else None
    except (OSError, UnicodeDecodeError):
        return None


def branch_name() -> str:
    for env in ("GITHUB_HEAD_REF", "GITHUB_REF_NAME"):
        v = os.environ.get(env, "").strip()
        if v and v != "HEAD":
            return v
    rc, out = git("rev-parse", "--abbrev-ref", "HEAD")
    name = out.strip() if rc == 0 else ""
    return "" if name == "HEAD" else name


def issue_number(plan: Path | None) -> str | None:
    m = re.match(r"^issue/(\d+)", branch_name())
    if m:
        return m.group(1)
    if plan is not None:
        m = re.match(r"^issue-(\d+)\.md$", plan.name)
        if m:
            return m.group(1)
    return None


def find_plan(root: Path, explicit: str | None) -> Path | None:
    if explicit:
        p = Path(explicit)
        if not p.is_absolute():
            p = root / p
        return p if p.is_file() else None
    m = re.match(r"^issue/(\d+)", branch_name())
    if not m:
        return None
    for template in PLAN_TEMPLATES:
        p = root / template.format(m.group(1))
        if p.is_file():
            return p
    return None


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["--spec-loop-dir"]:
        # spec-loop の置き場所を出すだけ（#1945。`spec-gap.md` の比べ方のコマンドが読む）。根を省くと git の作業ツリーの根
        if len(args) > 2:
            print("usage: check-spec-writeback.py --spec-loop-dir [<リポジトリの根>]", file=sys.stderr)
            return 2
        if len(args) == 2:
            where = Path(args[1])
        else:
            rc, top = git("rev-parse", "--show-toplevel")
            if rc != 0:
                print("git の作業ツリーの根を決められない——判定していない", file=sys.stderr)
                return 2
            where = Path(top.strip())
        try:
            print(spec_loop_dir(where))
        except CanonDirError as e:
            print(f"{e}——判定していない", file=sys.stderr)
            return 2
        return 0
    ap = argparse.ArgumentParser(description="仕様にある振る舞いを変える周が、申告と正本への戻しを残しているか（#1001）")
    ap.add_argument("base", help="周の base（SHA か参照）")
    ap.add_argument("--plan", help="計画ファイル（既定: ブランチ名 issue/<n>-… から引く）")
    opts = ap.parse_args(argv)

    rc, top = git("rev-parse", "--show-toplevel")
    paths = changed_paths(opts.base) if rc == 0 else None
    if paths is None:
        print(f"git で差分を取れなかった（base: {opts.base}）——判定していない（緑ではない）。")
        return 2
    root = Path(top.strip())
    try:
        name = canon_dir(root)
        version = working_version(root)
    except CanonDirError as e:
        print(f"{e}——判定していない（緑ではない）。")
        return 2
    separate = None if version is not None else separate_canonical(root)
    plan = find_plan(root, opts.plan)
    plan_text = None
    if plan is not None:
        try:
            plan_text = plan.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"計画ファイル {plan} を読めなかった: {e}——判定していない（緑ではない）。")
            return 2
    green = [(p, at_base(opts.base, p), read_now(root, p)) for p in paths if p.split("/")[-1] == GREEN_LIST]
    tracked = plan is not None and git("ls-files", "--error-unmatch", "--", str(plan))[0] == 0
    code, reason = judge(version=version, separate=separate, plan_text=plan_text, issue=issue_number(plan),
                         green=green, plan_tracked=tracked)
    where = f"同じリポジトリ（{name}/v{version}/）" if version is not None else (f"別のリポジトリ（{separate}）" if separate else "無い")
    print(f"正本: {where} / 計画: {plan if plan else '(見つからない)'} / 差分: {len(paths)} ファイル")
    print(reason)
    if code == 1:
        print("書き方と、振る舞いを変える周が正本に残すものは references/spec-writeback.md を正とする。")
    return code


if __name__ == "__main__":
    sys.exit(main())
