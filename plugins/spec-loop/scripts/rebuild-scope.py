#!/usr/bin/env python3
"""仮回答と推奨で決めた事項の台帳から、利用者が確かめたときに作り直す範囲を引く（#875）。

usage: python3 rebuild-scope.py --issues <Issue の一覧の JSON> [<Q&A の No> | #<Issue の番号>]...
       python3 rebuild-scope.py --issues <Issue の一覧の JSON> --changed
       python3 rebuild-scope.py --issues <Issue の一覧の JSON> --draft <Q&A の No | #<確認の Issue の番号>>
       python3 rebuild-scope.py --issues <Issue の一覧の JSON> --drafts
       python3 rebuild-scope.py --issues <Issue の一覧の JSON> --registered <scaffold の索引 issues.json | partners.json> [--bodies <本文のディレクトリ>]

**台帳は、登録した Issue の本文そのものである**（新しいファイルを持たない）。入力は開発のリポジトリ（Issue を登録した先）の
Issue の一覧で、決まった 1 行で取る（**このスクリプトは `gh` を呼ばない**）:

```bash
gh issue list --repo <開発のリポジトリ> --state all --limit 1000 --json number,title,state,body,comments > issues.json
```

読むのは 2 種類の Issue である:

- **spec-loop から渡した Issue**（本文の先頭が `<!-- spec-loop-handoff: v`）——受入基準の表の `Q&A` の列と `## Q&A の回答` の No が、
  その Issue が根拠にした Q&A である（`## 受入基準` は `### 画面でも確かめる受入基準`（#2141）と `### Red テストにしない受入基準` の、先に出るほうの手前まで読む——小見出しの下は仕様の行の原文で、Red テストのケースではない。#1318）。`## 仕様` の `- 仮回答: ` の行と表の `（暫定）` が仮回答の印（`--provisional` で作った本文だけ。
  形の正は `references/handoff-issue.md` の「仮回答の印」で、印の定数は `scaffold.py` のものを読む——写さない）。
  **まとめた本文**（2 行目が `<!-- spec-loop-bundle: … -->`。#876）は、機能の印の行で機能ごとの部分に分け、部分ごとに同じく読む
  （部分は機能 1 件の本文と同じ節を持つ。`references/handoff-issue.md` の「まとめた本文」）。
- **確認の Issue**（dev-loop が推奨で決めて進めた判断を、利用者に確かめてもらう Issue）——本文に印 `<!-- cruise-decision: #<親> -->` があるか、
  題が `要確認: ` で始まるもの。本文の行頭の `決めた値: ` と `影響する Issue: ` の 2 行（形の正は dev-loop の
  `references/absent-lines.md` の「確認の Issue の書き方」。下の定数はその写しで、`scripts/test-rebuild-scope.py` が突き合わせる）。
  **閉じたときの結果**は、コメントの行頭の `確認の結果: 推奨のまま` か `確認の結果: 変えた: <新しい値>`（#884。形の正は同じファイルの
  「閉じるときの結果の 1 行」で、定数は同じく写し）。**コメントの最後の結果の行を採る**（開き直して変えたときは後のコメント）。本文の中の行は読まない。

引き方:

- **引数なし**: 台帳の一覧——仮回答の印を持つ Q&A ごとに、依存する Issue とケース。続けて確認の Issue ごとに、決めた値と影響する Issue。
- **`<Q&A の No>`**（`Q-R-002`・`D-S-001`）: その No を根拠にした spec-loop の Issue（閉じたものも。**撤去の Issue は数えない**——作るものが無い）と、その受入基準のうちその No を根拠にする
  ケース——**ケースに無ければ「機能全体」**（機能の `qa` だけが指している）。どれかの本文が仮回答の印を付けていれば、そう言う。
- **`#<番号>`**: 確認の Issue なら、確認の結果（推奨のまま・変えた・結果なし）と、決めた値と影響する Issue（題と状態を添える）。
  引数なしの一覧も、確認の Issue ごとに確認の結果を出す。
- **`--changed`**（No・番号と一緒には渡せない）: 確認の結果が `変えた` の確認の Issue だけ——決めた値・新しい値・影響する Issue（作り直す範囲）。
  **閉じたのに結果の行が無い確認の Issue**（この決まりより前に閉じた・添え忘れ）は変えたかを読めないので名指しする。
- **`--draft <No か #番号>`**（No・番号の引数・`--changed` とは一緒に渡せない。元は 1 つ）: 作り直しの Issue の本文の下書き（#885）——
  **先頭の行が作り直しの元の印**（`作り直しの元: Q-R-002`・`作り直しの元: #881`。形の正は `references/handoff-issue.md` の「作り直しの元の印」で、
  下の定数 `ORIGIN` はその写し。dev-loop の `spec-gap.md` の「作り直しの周」も写しを持ち、`scripts/test-rebuild-scope.py` が 3 つを突き合わせる）で、
  その後ろに作り直す範囲を並べる（No の下書きは範囲の記録で、作り直しは要求側の `req-loop` → `spec-review` → `scaffold` が受け持つ。確認の Issue の下書きは実装の Issue の本文の元で、立てる人が受入基準を足す）——No なら上の No の引きと同じ Issue とケース、確認の Issue なら推奨で決めた値・新しい値（結果の行がまだ無ければそう書く）・影響する Issue。
  **下書きの中の値は箇条書きにし、行頭を台帳の 2 行・結果の行の頭にしない**（下書きから立てた Issue を確認の Issue と読み違えないため）。
  **引けなければ下書きを出さない**——範囲が空の No・推奨のまま確かめた確認の Issue（作り直すものが無い）・推奨のままかを読めない確認の Issue
  （入力に `comments` が無い・開いている（`state` が `OPEN`）と読めないのに結果の行が無い。開いていて結果の行がまだ無いものは下書きを出す）と、上の `#<番号>` の引きが 1 になる確認の Issue。
  `--draft` は 1 回だけ渡す（2 回なら 2）。
- **`--drafts`**（No・番号・`--changed`・`--draft` とは一緒に渡せない。#2085。機能は機能の印か `- 機能: ` の行（連携先の本文）から、土台の本文は基準コミットの行が無いので基準コミットを「なし」と出す）: **草案の Issue**——`scaffold.py --draft` で、仕様レビューを抜けていない仕様から作った本文——を並べる。
  本文の `## 仕様` の `- 草案: ` の行（形の正は `references/handoff-issue.md` の「草案の印」。定数は `scaffold.py` のものを読む）を持つ Issue（機能・連携先・土台の本文。
  まとめた本文は機能ごとの部分）を、Issue の番号・題・状態・機能・仕様レビューの周（`回 <N>` か `なし`）・基準コミットで出す。**仕様レビューを抜けたら、ここに挙がった Issue が作り直す範囲である**
  （基準コミットと収束した仕様を比べて、作り直すか変更の Issue を足すか決める）。**撤去の本文も挙げる**（草案で消した機能も、収束した仕様で消えるとは限らない）。
  草案の Issue が無ければ「草案の Issue は無い」と出して 0（引けないものを名指す 1 は無い）。
- **`--registered <索引>`**（No・番号・`--changed`・`--draft`・`--drafts` とは一緒に渡せない。#2087。#1963 の 6）: **scaffold が作った索引（`issues.json`・連携先の `partners.json`）の項目ごとに、既に登録した Issue があるかを引き、登録するかしないかを出す**——
  手で起こした Issue と旗（`--draft`）で作った Issue を、scaffold の Issue と同じ機能として扱い、**同じ機能を二重に登録しない**ための引き。
  本文の印は `references/handoff-issue.md` の「手で起こした Issue の印」を正とする（`<!-- spec-loop-feature: <機能の id> -->` の行と `<!-- spec-loop-hand: <基準コミット 40 桁> -->` の行。定数は `scaffold.py` のものを読む）。
  **`add`（と土台）は、機能の印（連携先は `spec-loop-partner-of: <機能の id>@<連携先>`、土台は土台の印）の行を持つ Issue が 1 件でもあれば登録しない**（閉じたものも。本文を上書きするか・古い Issue を閉じるかは利用者が決める）。
  **`modify`・`remove` は、前の版の Issue（同じ機能の印）が当たっても止まらず、当たった本文の（まとめた本文なら機能の部分の）変化の印が、索引の本文の変化の印（変化と前の版まで同じ）と同じものがあるときだけ登録しない**。
  **まとめた項目（`features`）の一部の機能だけが当たったときは「一部だけ登録済み」と、当たった機能と無い機能を名指す**（登録する・しないを決めない）。連携先の項目は登録先 `repo` を添える。印の行は前後の空白を無視して読む。
  当たった Issue の種類を添える（手で起こした・草案・scaffold の本文・機能の印だけ）。本文は `--bodies`（既定は索引のあるディレクトリ）から読む。登録する・しないを出すだけで、判断（上書き・閉じる）は利用者がする。

終了コード:

- 0: 引けた（引数なしなら一覧を出した）。`--registered` では、全項目を登録する・しない・一部だけ登録済みに分けた（登録しない項目があっても 0）
- 1: 引けない番号がある——その No を根拠にした spec-loop の Issue が無い（中間表現の `provisional_unaffecting` に挙げた行もここに入る——
  挙げた版で作った本文には現れないので。出力は、挙げた行なら作り直す Issue は無い・挙げていたかに依らず入力の取り方（前の版の本文も入るか）と打ち間違いを確かめる、と添える。#1991）・その番号の Issue が入力に無い・確認の Issue でない・
  確認の Issue に台帳の 2 行が無い（この決まりより前の書き方。`## 出所` を人が読む）・`影響する Issue: ` の行が決まりの形でない・
  影響する Issue が入力に無い（範囲を引ききれていない）・確認の結果の行が決まりの形でない。`--changed` では、入力に `comments` の鍵が無い
  確認の Issue（結果を読んでいない）・結果の行が決まりの形でない確認の Issue・閉じたのに結果の行が無い確認の Issue・変えた確認の Issue のうち
  台帳の行が無い／形に反する／影響する Issue が入力に無いものがあれば 1。`--draft` では、上の「引けなければ下書きを出さない」に当たれば 1（下書きは出さない）。
  引けたものは出力し、引けないものを名指しする
- 2: 判定していない——引数の誤り・入力が読めない（JSON でない・`number`・`title`・`body` の形が違う・`comments` が本文を持つコメントの配列でない）

**`comments` の鍵は任意**——無い入力（この決まりより前の取り方）でも台帳は引け、確認の結果は「読んでいない」と出る（「結果なし」とは言わない）。

対象リポジトリで単体で動くよう、**標準ライブラリだけ**を使う（同じ `scripts/` の `scaffold.py` を読み込む）。

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **本文の印が、いまの Q&A 表の状態と同じか** | 本文は生成した時点の写し。利用者が確かめた後も印は残る——いまの状態の正は Q&A 表（`暫定反映` が残っているか） |
| **No が中間表現の `provisional_unaffecting` に挙げた行か**（#1991） | 入力は Issue の本文だけで、中間表現を読まない。挙げた版で作った本文には現れない（`references/spec-ir.md` の「Issue に効かない暫定の行」）ので 1 になり、出力が挙げていた時点の中間表現で確かめるよう添える。利用者が行を確かめると挙げた行から消す（同じ節）ので、後から当てた中間表現は台帳にならない。**前の版で機能がその No を指していたなら、そのとき作った本文は残り、入力に含めればそれを範囲として出す**（挙げた版で効かなくなったことは本文から分からない） |
| **中間表現が指し漏らした機能を挙げるか** | 本文に No が無ければ引けない。指しているかは書き起こしの判断（`scaffold.py` の docstring） |
| **入力が全部の Issue を含むか** | `--limit` を超えた Issue・取った後に登録した Issue は見えない。取り方の 1 行の `--limit` を Issue の数より大きくする |
| **確認の Issue の 2 行が、本文の推奨・選んでほしいことと同じか** | 書いた側が揃える（`absent-lines.md`）。ここは行を読むだけ |
| **機能の `qa` とケースの `qa` の両方が指す No で、機能全体が作り直しになるか** | 本文の `## Q&A の回答` は両方を合わせて持つので見分けられない。ケースが指していればケースを挙げる——Issue は挙がるので、範囲を広げるかは読む人が本文で決める |
| **まとめた本文の部分が、機能 1 件の本文と同じ形か** | 部分の頭の機能の印の行で分けるだけ。同じ Issue の部分は、作り直す範囲の行に部分ごとに（機能の id を添えて）出る |
| **本文を手で直した Issue** | 本文は手で直さない決まり（`handoff-issue.md`）。直されていれば、読めた分だけを引く |
| **`--registered` が、機能の印を持つ Issue を scaffold が作った本文と信じるか**（#2087） | 入力の本文の行を読むだけ。コードフェンスの中・引用に印の行があっても数える。手で起こした Issue の本文の中身（機能の仕様と合っているか）は見ない——利用者が上書きか閉じるかを決める |
| **`--registered` が、別の連携先のリポジトリの Issue を見分けるか** | 入力は 1 つのリポジトリの一覧。連携先の項目は、登録先 `repo` ごとに取った一覧で引く（`repo` を読んで一覧を選ぶのは SKILL の手順） |
| **確認の結果の行を誰が書いたか・閉じたかと結果の行が合っているか** | 行を読むだけ。開いたままの Issue に結果の行があれば、そのまま出す（状態は題の後ろに添える）。利用者が閉じたかは cruise の `SKILL.md` §6 の閉じ方の判定が見る |
| **装飾を付けた・文の途中の結果の行** | 行頭が `確認の結果: ` の行だけを読む（台帳の 2 行と同じ決まり）。それ以外は「結果なし」と出る |
| **`gh` が返さなかったコメント** | 入力にあるコメントだけを読む。コメントの多い Issue で `gh issue list` が全部を返すかは確かめていない |
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scaffold = _load("scaffold", "scaffold.py")
qa = scaffold.qa

# 確認の Issue の台帳の 2 行の頭（dev-loop の `references/absent-lines.md` の「確認の Issue の書き方」の写し）と、その Issue の見分け方
DECIDED = "決めた値: "
AFFECTS = "影響する Issue: "
DECISION_MARKER = re.compile(r"<!-- cruise-decision: #[0-9]+ -->")
DECISION_TITLE = "要確認: "
NONE = "なし"
AFFECTS_LIST = re.compile(r"#[1-9][0-9]*(?:, #[1-9][0-9]*)*")
# 閉じるときの結果の 1 行の頭と値（同じ「確認の Issue の書き方」の「閉じるときの結果の 1 行」の写し。#884）
RESULT = "確認の結果: "
KEPT = "推奨のまま"
CHANGED = "変えた: "
# 作り直しの元の印の頭（`references/handoff-issue.md` の「作り直しの元の印」の写し。dev-loop の `spec-gap.md` の「作り直しの周」も写しを持つ。#885）
ORIGIN = "作り直しの元: "
# 本文に無い No に添える案内（#1991）——中間表現の `provisional_unaffecting` に挙げた行は、挙げた版で作った本文には現れない（キーの名前は `scaffold.py` のものを読む——写さない）
# 確かめた後の中間表現からは挙げた行が消える（同じ節）ので、確かめる先は挙げていた時点のもの（scaffold の報告・作った時点の正本のコミット）にする
UNAFFECTING_HINT = (f"中間表現の {scaffold.UNAFFECTING} に挙げた行なら、どの機能の振る舞いにも効かないと決めた行で、"
                    "作り直す Issue は無い——挙げていた時点の中間表現（scaffold の報告・作った時点の正本のコミット）で確かめる"
                    "（references/spec-ir.md の「Issue に効かない暫定の行」）。挙げていたかに依らず、入力の取り方（--limit・--state all。前の版で作った本文も入るか）と"
                    "No の打ち間違いを確かめる")

HAND_PREFIX = scaffold.HAND_MARKER.split("{}", 1)[0]
HAND = re.compile("^" + re.escape(scaffold.HAND_MARKER).replace(r"\{\}", "([0-9a-f]{40})") + r"\r?$", re.M)
CHANGE_LINE = re.compile("^" + re.escape(scaffold.CHANGE_MARKER).replace(r"\{\}", "[^;]+", 1).replace(r"\{\}", "[^ >]+", 1) + r"\r?$", re.M)
HANDOFF_PREFIX = scaffold.HANDOFF_MARKER.split(": v", 1)[0] + ": v"  # 前の形（v2・v1）も読む
FEATURE = re.compile(re.escape(scaffold.FEATURE_MARKER).replace(r"\{\}", r"(F-[0-9]+)"))
# まとめた本文の印（2 行目）と、部分の頭の機能の印の行——印の定数は `scaffold.py` のものを読む（写さない）
BUNDLE = re.compile(re.escape(scaffold.BUNDLE_MARKER).replace(r"\{\}", r"F-[0-9]+(?:・F-[0-9]+)+"))
FEATURE_LINE = re.compile(r"^[ \t]*" + FEATURE.pattern + r"[ \t]*\r?$", re.M)  # 手で書いた印の前後の空白も読む（#2087）
REMOVAL = re.compile(re.escape(scaffold.CHANGE_MARKER).replace(r"\{\}", scaffold.REMOVE, 1).replace(r"\{\}", r"[^ >]*", 1))
ROW = re.compile(r"^\| `([^`]+)` \|.*\| ([^|]*) \|$")
QA_ROW = re.compile(r"^\| ([QD]-[^ |]+) \|")


class Bad(Exception):
    """判定していない（2）。"""


def section(body: str, heading: str) -> str:
    """`heading` の節の中身（次の `## ` まで）。無ければ空。"""
    lines = body.splitlines()
    try:
        start = lines.index(heading)
    except ValueError:
        return ""
    out = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        out.append(line)
    return "\n".join(out)


def is_number(text: str) -> bool:
    return bool(qa.NUMBER.fullmatch(text) or qa.is_internal_number(text))


def parts(body: str) -> list[str]:
    """機能ごとの部分。まとめた本文（#876。2 行目が `scaffold.BUNDLE_MARKER` の印）なら機能の印の行ごとに分け、そうでなければ本文 1 つ。

    部分は機能 1 件の本文から 1 行目を外したもので、同じ節を持つ（`references/handoff-issue.md` の「まとめた本文」）。
    """
    lines = body.splitlines()  # 改行が `\r\n` でも分ける（GitHub が改行を `\r\n` にして返しうる）
    if len(lines) < 2 or not BUNDLE.fullmatch(lines[1]):
        return [body]
    starts = [m.start() for m in FEATURE_LINE.finditer(body)]
    return [body[a:b] for a, b in zip(starts, starts[1:] + [len(body)])] or [body]


def red_test_lines(body: str) -> list[str]:
    """`## 受入基準` の節の、Red テストのケースの表の行（小見出し——`### 画面でも確かめる受入基準`（#2141）・`### Red テストにしない受入基準`——の手前まで。#1318）。

    小見出しの下は仕様の行の原文（表の行なら先頭のセルを等幅にした行もある）で、Red テストのケースではない。`also` も `acceptance` も書かない本文にはどちらの小見出しも無く、節の全部を読む。"""
    lines = section(body, scaffold.SECTIONS[1]).splitlines()
    ends = [index for index, line in enumerate(lines) if line in (scaffold.SCREEN_HEADING, scaffold.ACCEPTANCE_HEADING)]
    return lines[:ends[0]] if ends else lines


class Handoff:
    """spec-loop から渡した Issue の、機能 1 件分（まとめた本文なら部分 1 つ）の Q&A への依存。"""

    def __init__(self, issue: dict, body: str | None = None) -> None:
        body = issue["body"] if body is None else body
        found = FEATURE.search(body)
        self.issue = issue
        self.feature = found.group(1) if found else "?"
        self.cases: dict[str, list[str]] = {}  # No → それを根拠にするケース
        self.held: set[str] = set()  # 仮回答の印を付けた No
        for line in red_test_lines(body):
            row = ROW.match(line)
            if not row:
                continue
            for raw in row.group(2).split("・"):
                text = raw.strip()
                if text.endswith(scaffold.PROVISIONAL_CELL):
                    text = text[: -len(scaffold.PROVISIONAL_CELL)]
                    self.held.add(text)
                if is_number(text):
                    self.cases.setdefault(text, []).append(row.group(1))
        for line in section(body, scaffold.SECTIONS[0]).splitlines():
            if line.startswith(scaffold.PROVISIONAL_LINE):
                listed = line[len(scaffold.PROVISIONAL_LINE):].split("（", 1)[0]
                self.held |= {no.strip() for no in listed.split("・") if is_number(no.strip())}
        self.refs = {m.group(1) for line in section(body, scaffold.SECTIONS[3]).splitlines()
                     if (m := QA_ROW.match(line)) and is_number(m.group(1))}
        self.refs |= set(self.cases) | self.held


class Decision:
    """確認の Issue 1 件の、台帳の 2 行。"""

    def __init__(self, issue: dict) -> None:
        self.issue = issue
        self.value: str | None = None
        self.affects: list[int] | None = None
        self.malformed: str | None = None  # 台帳の行が決まりの形でない（その行の中身。空の行も形に反する）
        for line in issue["body"].splitlines():
            if line.startswith(DECIDED) and self.value is None and self.malformed is None:
                self.value = line[len(DECIDED):].strip()
                if not self.value:
                    self.value, self.malformed = None, line  # 空の行は「無い」ではなく形に反する（2 パス目の指摘）
            elif line.startswith(AFFECTS) and self.affects is None and self.malformed is None:
                rest = line[len(AFFECTS):].strip()
                # 番号だけを `, ` で並べる（説明を添えない）か `なし`——説明の中の番号を影響する Issue に数えない（1 パス目の指摘）
                if rest == NONE:
                    self.affects = []
                elif AFFECTS_LIST.fullmatch(rest):
                    self.affects = [int(n) for n in re.findall(r"#([0-9]+)", rest)]
                else:
                    self.malformed = line
        # 閉じのコメントの結果の行（#884）。コメントの最後の結果の行を採る——開き直して変えたら後のコメントが上書きする
        self.result: str | None = None  # `推奨のまま` か `変えた: <値>`。None は結果なし
        self.result_malformed: str | None = None  # 最後の結果の行が決まりの形でない（その行）
        comments = issue.get("comments")
        self.comments_read = comments is not None  # 鍵が無ければ読んでいない（「結果なし」と言わない）
        for comment in comments or []:
            for line in comment["body"].splitlines():
                if not line.startswith(RESULT.rstrip()):  # 頭の後ろの空白が無い行（`確認の結果:変えた: X`）も、形に反する行として拾う（2 パス目の指摘）
                    continue
                rest = line[len(RESULT):].strip() if line.startswith(RESULT) else ""
                value = rest[len(CHANGED):]
                # 空の `変えた: ` は strip で `変えた:` になり、形に反する。写す前の `<新しい値>` のままの行も形に反する（2 パス目の指摘）
                if rest == KEPT or (rest.startswith(CHANGED) and not (value.startswith("<") and value.endswith(">"))):
                    self.result, self.result_malformed = rest, None
                else:
                    self.result, self.result_malformed = None, line

    def changed(self) -> bool:
        return self.result is not None and self.result.startswith(CHANGED)

    def outcome(self) -> str:
        """確認の結果を 1 句で。"""
        if not self.comments_read:
            return "読んでいない（入力に comments が無い——取り方の 1 行に comments を足す）"
        if self.result_malformed is not None:
            return f"結果の行が決まりの形でない（{self.result_malformed!r}）"
        return self.result or "結果なし（まだ確かめていないか、結果の行を残さずに閉じた）"


def is_decision(issue: dict) -> bool:
    return bool(DECISION_MARKER.search(issue["body"])) or issue["title"].startswith(DECISION_TITLE)


def read_issues(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Bad(f"{path}: 読めない（{exc.__class__.__name__}: {exc}）")
    if not isinstance(data, list):
        raise Bad(f"{path}: Issue の配列でない（gh issue list --json number,title,state,body,comments の出力を渡す）")
    for index, issue in enumerate(data):
        if not (isinstance(issue, dict) and type(issue.get("number")) is int and isinstance(issue.get("title"), str)
                and isinstance(issue.get("body"), str) and isinstance(issue.get("state", ""), str)):
            raise Bad(f"{path}: {index} 番目が Issue の形でない（number・title・body・state を取る）")
        comments = issue.get("comments", [])
        if not (isinstance(comments, list) and all(isinstance(c, dict) and isinstance(c.get("body"), str) for c in comments)):
            raise Bad(f"{path}: {index} 番目の comments が、本文（body）を持つコメントの配列でない")
    return data


def label(issue: dict) -> str:
    state = issue.get("state") or "状態不明"
    return f"#{issue['number']} {issue['title']} [{state}]"


def where(h: Handoff, no: str) -> str:
    """その No を根拠にするケース。ケースに無ければ機能全体。"""
    cases = h.cases.get(no)
    return "受入基準 " + "・".join(f"`{c}`" for c in cases) if cases else "ケースに無い（機能全体）"


def by_qa(no: str, handoffs: list[Handoff]) -> tuple[bool, list[str]]:
    hits = [h for h in handoffs if no in h.refs]
    if not hits:
        return False, [f"{no}: 根拠にした spec-loop の Issue が無い（入力の Issue の本文のどれも、この No を挙げていない）。{UNAFFECTING_HINT}"]
    held = any(no in h.held for h in hits)
    out = [f"{no}{'（仮回答——本文に印がある）' if held else ''}: 作り直す範囲 {len(hits)} 件"]
    for h in sorted(hits, key=lambda h: h.issue["number"]):
        out.append(f"  - {label(h.issue)}（{h.feature}）——{where(h, no)}")
    return True, out


def by_issue(number: int, issues: dict[int, dict]) -> tuple[bool, list[str]]:
    issue = issues.get(number)
    if issue is None:
        return False, [f"#{number}: 入力に無い（取り方の --limit・--state all を確かめる）"]
    if not is_decision(issue):
        return False, [f"#{number}: 確認の Issue でない（印 <!-- cruise-decision: #<親> --> も、題の {DECISION_TITLE!r} も無い）"]
    d = Decision(issue)
    out = [label(issue), f"  {RESULT}{d.outcome()}"]
    if d.malformed is not None:
        return False, out + [f"  台帳の行が決まりの形でない（{d.malformed!r}）——`{DECIDED}<値>` と、`{AFFECTS}` には"
                             f" `#<番号>, #<番号>` か `{NONE}` だけを書く"]
    if d.value is None or d.affects is None:
        missing = "・".join(t.strip() for t, v in ((DECIDED, d.value), (AFFECTS, d.affects)) if v is None)
        return False, out + [f"  台帳の行（{missing}）が無い——この決まりより前の書き方。本文の ## 出所 を人が読む"]
    out.append(f"  {DECIDED}{d.value}")
    out.append(f"  {AFFECTS}" + ("なし" if not d.affects else f"{len(d.affects)} 件（作り直す範囲）"))
    absent = [n for n in d.affects if n not in issues]
    for n in d.affects:
        target = issues.get(n)
        out.append(f"  - {label(target) if target else f'#{n}（入力に無い——取り方の --limit・--state all を確かめる）'}")
    # 影響する Issue が入力に無ければ、範囲を引ききれていない（1 パス目の指摘）。結果の行が形に反するなら、結果を引けていない
    return not absent and d.result_malformed is None, out


def ledger(handoffs: list[Handoff], decisions: list[Decision]) -> list[str]:
    held: dict[str, list[Handoff]] = {}
    for h in handoffs:
        for no in h.held:
            held.setdefault(no, []).append(h)
    out = [f"仮回答（本文に仮回答の印がある Q&A）: {len(held)} 件"]
    for no in sorted(held, key=lambda n: qa.number_order(n) if is_number(n) else (True, 99, 0)):
        out.append(f"  {no}: " + "、".join(f"#{h.issue['number']}（{h.feature}）" for h in
                                            sorted(held[no], key=lambda h: h.issue["number"])))
    opened = sum(1 for d in decisions if (d.issue.get("state") or "").upper() == "OPEN")
    out.append(f"推奨で決めた事項（確認の Issue）: {len(decisions)} 件（開いているもの {opened} 件・変えたもの "
               f"{sum(1 for d in decisions if d.changed())} 件）")
    for d in sorted(decisions, key=lambda d: d.issue["number"]):
        out.append(f"  {label(d.issue)}——{entry(d)}／{RESULT}{d.outcome()}")
    return out


def entry(d: Decision) -> str:
    """台帳の 2 行を 1 句で。"""
    if d.malformed is not None:
        return "台帳の行が決まりの形でない"
    if d.value is None or d.affects is None:
        return "台帳の行が無い（前の書き方）"
    return f"{DECIDED}{d.value}／{AFFECTS}" + ("、".join(f"#{n}" for n in d.affects) or "なし")


def changed(decisions: list[Decision], issues: dict[int, dict]) -> tuple[bool, list[str], list[str]]:
    """確認の結果が `変えた` の確認の Issue だけ。引ききれない確認の Issue は名指しする（引けたか, 出力, 名指し）。

    名指しするのは、結果を読んでいない・結果の行が形に反する・閉じたのに結果の行が無い（変えたかもしれない）確認の Issue と、
    変えた確認の Issue のうち台帳の行が無い・形に反する・影響する Issue が入力に無いもの（作り直す範囲を引ききれていない。1 パス目の指摘）。
    """
    ordered = sorted(decisions, key=lambda d: d.issue["number"])
    hits = [d for d in ordered if d.changed()]
    out = [f"変わった確認（{RESULT}{CHANGED.rstrip(': ')}）: {len(hits)} 件"]
    for d in hits:
        out.append(f"  {label(d.issue)}——{entry(d)}／{RESULT}{d.result}")
    bad = []
    for d in ordered:
        closed = (d.issue.get("state") or "").upper() == "CLOSED"
        if not d.comments_read or d.result_malformed is not None:
            bad.append(f"{label(d.issue)}: {RESULT}{d.outcome()}")
        elif closed and d.result is None:
            bad.append(f"{label(d.issue)}: 閉じたが {RESULT}の行が無い（変えたかを読めない）")
        elif d.changed() and (d.malformed is not None or d.value is None or d.affects is None):
            bad.append(f"{label(d.issue)}: {entry(d)}（作り直す範囲を引けない）")
        elif d.changed() and (absent := [n for n in d.affects if n not in issues]):
            bad.append(f"{label(d.issue)}: 影響する Issue " + "・".join(f"#{n}" for n in absent) + " が入力に無い（取り方の --limit・--state all を確かめる）")
    return not bad, out, bad


def draft_qa(no: str, handoffs: list[Handoff]) -> tuple[bool, list[str]]:
    """Q&A の No を元にした作り直しの Issue の本文の下書き（#885）。引けなければ（False, 名指し）。"""
    hits = sorted((h for h in handoffs if no in h.refs), key=lambda h: h.issue["number"])
    if not hits:
        return False, [f"{no}: 根拠にした spec-loop の Issue が無い——作り直す範囲が空なので下書きを出さない。{UNAFFECTING_HINT}"]
    out = [f"{ORIGIN}{no}", "",
           f"Q&A の {no} の回答が変わったので、下の Issue とケースを作り直す。範囲は rebuild-scope.py が登録した Issue の本文から引いた"
           "（いまの回答の正は Q&A 表）。作り直しの周は、上の 1 行を PR の本文に写す。", "", "## 作り直す範囲", ""]
    for h in hits:
        out.append(f"- {label(h.issue)}（{h.feature}）——{where(h, no)}")
    return True, out


def draft_issue(number: int, issues: dict[int, dict]) -> tuple[bool, list[str]]:
    """確認の Issue を元にした作り直しの Issue の本文の下書き（#885）。引けなければ（False, 名指し）。

    下書きの中の値は箇条書きにし、行頭を台帳の 2 行・結果の行の頭にしない——下書きから立てた Issue を確認の Issue と読み違えないため。
    """
    ok, lines = by_issue(number, issues)
    if not ok:
        return False, lines + ["  ——引ききれないので下書きを出さない"]
    d = Decision(issues[number])
    if d.result == KEPT:
        return False, [f"{label(d.issue)}: {RESULT}{KEPT}——作り直すものが無いので下書きを出さない"]
    # 推奨のままかを読めない確認の Issue は、作り直すかを決められない（1 パス目の指摘。`--changed` と同じ扱い）
    if not d.comments_read:
        return False, [f"{label(d.issue)}: {RESULT}{d.outcome()}——推奨のままかを読めないので下書きを出さない"]
    # 結果の行がまだ無くて下書きを出すのは、開いていると読めるときだけ——閉じた・状態が入力に無いなら変えたかを読めない（2 パス目の指摘）
    if (d.issue.get("state") or "").upper() != "OPEN" and d.result is None:
        return False, [f"{label(d.issue)}: 開いていると読めないのに {RESULT}の行が無い——変えたかを読めないので下書きを出さない"]
    new = d.result[len(CHANGED):] if d.changed() else f"まだ無い（{d.outcome()}）"
    out = [f"{ORIGIN}#{number}", "",
           f"確認の Issue #{number} で推奨で決めた値を別の値に変えるので、下の Issue を作り直す。範囲は rebuild-scope.py が確認の Issue の"
           " `影響する Issue` から引いた。作り直しの周は、上の 1 行を PR の本文に写す。", "",
           f"- 推奨で決めた値: {d.value}", f"- 新しい値: {new}", "", "## 作り直す範囲", ""]
    out += [f"- {label(issues[n])}" for n in d.affects] or ["- なし（確認の Issue の影響する Issue が無い）"]
    return True, out


SPEC_LOOP_PREFIX = "<!-- spec-loop-"  # 機能・連携先・土台の本文の 1 行目の印の頭（`scaffold.py` の `*_MARKER`）
ROUND = re.compile(re.escape(scaffold.DRAFT_ROUND) + r"(回 [0-9]+|" + re.escape(scaffold.DRAFT_NO_ROUND) + ")")
BASE = re.compile("^" + re.escape(scaffold.BASE_COMMIT) + r"(`[0-9a-f]{40}`|" + re.escape(scaffold.BASE_UNRECORDED) + ")", re.M)


SPEC_FEATURE = re.compile(r"^- 機能: `(F-[0-9]+)`", re.M)


def drafts(issues: list[dict]) -> list[str]:
    """草案の Issue（#2085）の一覧の行。`## 仕様` の草案の行を持つ本文（まとめた本文は部分ごと）を、番号の順に。"""
    out = []
    for issue in sorted(issues, key=lambda i: i["number"]):
        if not issue["body"].startswith(SPEC_LOOP_PREFIX):
            continue
        for part in parts(issue["body"]):
            spec = section(part, scaffold.SECTIONS[0])
            line = next((l for l in spec.splitlines() if l.startswith(scaffold.DRAFT_LINE)), None)
            if line is None:
                continue
            found, base = ROUND.search(line), BASE.search(spec)
            what = FEATURE.search(part) or SPEC_FEATURE.search(spec)  # 連携先の本文は機能の印を持たず、`- 機能: ` の行で名指す
            has_base = any(l.startswith(scaffold.BASE_COMMIT) for l in spec.splitlines())
            base_text = base.group(1).strip("`") if base else ("読めない" if has_base else "なし（土台の本文には基準コミットの行が無い）")
            out.append(f"- {label(issue)}（{what.group(1) if what else '機能の印なし'}）——{scaffold.DRAFT_ROUND}{found.group(1) if found else '読めない'}"
                       f"・基準コミット {base_text}")
    return out


def has_line(body: str, line: str) -> bool:
    return any(l.strip() == line for l in body.splitlines())  # splitlines が `\r\n` も分ける。末尾・先頭の空白は無視する


def part_with(body: str, line: str) -> str | None:
    """`line` を持つ部分（まとめた本文なら機能の部分、そうでなければ本文 1 つ）。無ければ None。"""
    return next((p for p in parts(body) if has_line(p, line)), None)


def hit_kind(body: str, part: str) -> str:
    """当たった Issue の本文の種類（#2087）。`body` は Issue の本文の全体、`part` は当たった部分。
    scaffold が作った本文は 1 行目が handoff・連携先・土台の印（機能の印だけで始まる本文は手で起こしたもの）。"""
    body = "\n".join(l.strip() for l in body.splitlines())  # 印の行の前後の空白を無視する（`has_line` と同じ）
    if any(l.startswith(HAND_PREFIX) for l in body.splitlines()):
        found = HAND.search(body)
        return f"手で起こした（基準コミット {found.group(1)}）" if found else f"手で起こした（{HAND_PREFIX}…の印の形が違う）"
    if body.startswith((HANDOFF_PREFIX, scaffold.PARTNER_MARKER, scaffold.FOUNDATION_MARKER)):
        spec = section(part, scaffold.SECTIONS[0])
        drafted = any(l.startswith(scaffold.DRAFT_LINE) for l in spec.splitlines())
        return "旗で作った草案（--draft）" if drafted else "scaffold が作った本文"
    return "機能の印だけ（手で起こした）"


def read_index(path: Path, bodies: Path) -> list[dict]:
    """scaffold の索引（`issues.json`・`partners.json`）の項目と本文。形が違えば Bad。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Bad(f"{path}: 読めない（{exc.__class__.__name__}: {exc}）")
    if not isinstance(data, list):
        raise Bad(f"{path}: 索引の配列でない（scaffold の issues.json・partners.json を渡す）")
    items = []
    for index, entry in enumerate(data):
        if not (isinstance(entry, dict) and entry.get("change") in (scaffold.ADD, scaffold.MODIFY, scaffold.REMOVE) and isinstance(entry.get("body"), str)):
            raise Bad(f"{path}: {index} 番目が索引の項目の形でない（change・body を取る）")
        ids = entry.get("features") if "features" in entry else [entry.get("feature")]
        foundation = entry.get("foundation") is True
        partner = entry.get("partner")
        if not foundation and not (isinstance(ids, list) and ids and all(isinstance(i, str) for i in ids)):
            raise Bad(f"{path}: {index} 番目に機能の id（feature・features）が無い")
        if partner is not None and not isinstance(partner, str):
            raise Bad(f"{path}: {index} 番目の partner が文字列でない")
        try:
            text = (bodies / entry["body"]).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise Bad(f"{bodies / entry['body']}: 本文を読めない（{exc.__class__.__name__}）")
        items.append({"entry": entry, "ids": ids, "foundation": foundation, "partner": partner, "text": text})
    return items


def registered(items: list[dict], issues: list[dict]) -> list[str]:
    """索引の項目ごとの行（#2087）——登録する・しない。"""
    out, new, held, partial = [], 0, 0, 0
    ordered = sorted(issues, key=lambda i: i["number"])
    for item in items:
        entry, change = item["entry"], item["entry"]["change"]
        if item["foundation"]:
            targets = [("土台", scaffold.FOUNDATION_MARKER, None)]
        elif item["partner"] is not None:
            targets = [(f"{item['ids'][0]}@{item['partner']}", scaffold.PARTNER_OF_MARKER.format(item["ids"][0], item["partner"]), None)]
        else:
            targets = [(fid, scaffold.FEATURE_MARKER.format(fid), fid) for fid in item["ids"]]
        name = "・".join(t[0] for t in targets)
        if item["partner"] is not None:
            name += f"（登録先 {entry.get('repo', '不明')}）"
        same, prior, hit_tags = [], [], set()
        for tag, marker, _fid in targets:
            mine = part_with(item["text"], marker) or item["text"]
            expected = CHANGE_LINE.search(mine)
            for issue in ordered:
                part = part_with(issue["body"], marker)
                if part is None:
                    continue
                text = f"{label(issue)}（{hit_kind(issue['body'], part)}）"
                if change == scaffold.ADD or item["foundation"]:
                    same.append(text)
                    hit_tags.add(tag)
                elif expected is not None and has_line(part, expected.group(0)):
                    same.append(text)
                    hit_tags.add(tag)
                else:
                    prior.append(text)
        shown = f"{name}（{change}）"
        if same and len(hit_tags) < len(targets):
            partial += 1
            missing = "・".join(t[0] for t in targets if t[0] not in hit_tags)
            out.append(f"- {shown}: 一部だけ登録済み——{'・'.join(sorted(hit_tags))} は既に {'・'.join(dict.fromkeys(same))} が在り、{missing} は無い"
                       + (f"（同じ機能の前の Issue: {'・'.join(dict.fromkeys(prior))}）" if prior else "")
                       + "（束ねた本文を丸ごと登録すると二重になり、丸ごと見送ると落ちる。機能を分けて登録するかは利用者が決める）")
        elif same:
            held += 1
            out.append(f"- {shown}: 登録しない——既に {'・'.join(dict.fromkeys(same))} が在る（本文を上書きするか・古い Issue を閉じるかは利用者が決める）")
        else:
            new += 1
            note = f"（同じ機能の前の Issue: {'・'.join(dict.fromkeys(prior))}。同じ変化の印は無い）" if prior else "（同じ機能の Issue は無い）"
            out.append(f"- {shown}: 登録する——{note}")
    return [f"登録の確かめ: {len(items)} 件のうち、登録する {new} 件・登録しない {held} 件・一部だけ登録済み {partial} 件"] + out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--issues", required=True)
    parser.add_argument("--changed", action="store_true")
    parser.add_argument("--draft", action="append")  # 2 回渡したら黙って後を採らず 2（1 パス目の指摘）
    parser.add_argument("--drafts", action="store_true")
    parser.add_argument("--registered")
    parser.add_argument("--bodies")
    parser.add_argument("keys", nargs="*")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    keys = []
    if args.draft is not None and len(args.draft) > 1:
        print("--draft は 1 回だけ渡す（下書きは元 1 つごと）。判定していない", file=sys.stderr)
        return 2
    for key in args.keys + (args.draft or []):
        if is_number(key):
            keys.append(key)
        elif re.fullmatch(r"#?[1-9][0-9]*", key):
            keys.append(int(key.lstrip("#")))
        else:
            print(f"{key!r}: Q&A の No（Q-R-002・D-S-001）か Issue の番号（#12）でない。判定していない", file=sys.stderr)
            return 2
    if args.changed and args.keys:
        print("--changed は Q&A の No・Issue の番号と一緒には渡せない。判定していない", file=sys.stderr)
        return 2
    if args.draft is not None and (args.keys or args.changed):
        print("--draft は Q&A の No・Issue の番号・--changed と一緒には渡せない（下書きは元 1 つごと）。判定していない", file=sys.stderr)
        return 2
    if args.drafts and (args.keys or args.changed or args.draft is not None):
        print("--drafts は Q&A の No・Issue の番号・--changed・--draft と一緒には渡せない。判定していない", file=sys.stderr)
        return 2
    if args.registered is not None and (args.keys or args.changed or args.draft is not None or args.drafts):
        print("--registered は Q&A の No・Issue の番号・--changed・--draft・--drafts と一緒には渡せない。判定していない", file=sys.stderr)
        return 2
    if args.bodies is not None and args.registered is None:
        print("--bodies は --registered と一緒に渡す。判定していない", file=sys.stderr)
        return 2
    try:
        issues = read_issues(Path(args.issues))
        items = read_index(Path(args.registered), Path(args.bodies) if args.bodies else Path(args.registered).parent) if args.registered is not None else None
    except Bad as exc:
        print(f"{exc}。判定していない", file=sys.stderr)
        return 2
    if items is not None:
        for line in registered(items, issues):
            print(line)
        return 0
    if args.drafts:
        found = drafts(issues)
        print("草案の Issue（`scaffold.py --draft` で、仕様レビューを抜けていない仕様から作った。抜けたら、基準コミットと収束した仕様を比べて作り直す）:"
              if found else "草案の Issue は無い")
        for line in found:
            print(line)
        return 0
    # 撤去の Issue は作り直す範囲に数えない——作るものが無い（2 パス目の指摘）
    handoffs = [Handoff(i, part) for i in issues if i["body"].startswith(HANDOFF_PREFIX) and not REMOVAL.search(i["body"])
                for part in parts(i["body"])]
    decisions = [Decision(i) for i in issues if is_decision(i)]
    if args.draft is not None:
        key = keys[0]
        ok, lines = draft_qa(key, handoffs) if isinstance(key, str) else draft_issue(key, {i["number"]: i for i in issues})
        for line in lines:
            print(line, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    if args.changed:
        ok, out, bad = changed(decisions, {i["number"]: i for i in issues})
        for line in out:
            print(line)
        for line in bad:
            print(f"引けない——{line}", file=sys.stderr)
        return 0 if ok else 1
    if not keys:
        for line in ledger(handoffs, decisions):
            print(line)
        return 0
    by_number = {i["number"]: i for i in issues}
    code = 0
    for key in keys:
        ok, lines = by_qa(key, handoffs) if isinstance(key, str) else by_issue(key, by_number)
        for line in lines:
            print(line, file=sys.stdout if ok else sys.stderr)
        code = code or (0 if ok else 1)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
