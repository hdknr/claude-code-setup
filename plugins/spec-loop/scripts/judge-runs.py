#!/usr/bin/env python3
"""仕様レビューの判定役の起動ごとのモデルと費用を記録し、ときどきの対の実行で比べ、後で見つかった見落としを元の回に結んで数える（#1889・#1890）。

usage:
    python3 judge-runs.py plan <spec-review のディレクトリ> --writer <fable|opus|sonnet|haiku>
    python3 judge-runs.py usage <子の jsonl> …
    python3 judge-runs.py check <spec-review のディレクトリ>
    python3 judge-runs.py summary <spec-review のディレクトリ>
    python3 judge-runs.py blind <正本の根> <版> <回> <本番の報告> <影の報告> <書き出すディレクトリ>
    python3 judge-runs.py wait [--seconds <秒>] <報告のファイル> …
    python3 judge-runs.py report <報告のファイル>   # 標準入力の本文を書く
    python3 judge-runs.py recover <子の jsonl> <報告のファイル>

決まりの原本は `references/spec-exit.md` の「判定役の記録の表」「対の実行」「見落としを結ぶ」。ここに置くのはその写しで、テストが突き合わせる。

- `plan`——いまの回が対の実行かを決める。回の番号は、ディレクトリの全部の `v<n>.csv` の実行の行（`結果` が `抜けた`・`抜けていない`）の数に 1 を足したもの。
  **穴のパスの実行の行は数えない**（#2007。判定役の記録の表のその回の行がすべて `狭いパス`——1 回目のレビューを持たず、対の実行の影を足せない回）。
  **番号が 5 の倍数の回だけ対の実行で、影を足すのは 1 回目のレビューの Domain Checker だけ。** 本番と影のモデルは、書き手と違う 2 つのティア
  （`fable`・`opus`・`sonnet` の順で書き手を除いた 2 つ）を、対の実行の何回目か（番号 ÷ 5）の偶奇で交互に割り当てる。印 `A`・`B` は回の番号のハッシュで決める。
  書き手が 3 つの外（`haiku`）なら、`fable`・`opus` を使う。
- `usage`——子の jsonl（判定役のサブエージェントの記録）から、応答の記録に残ったモデル名・トークンの合計（`message.id` ごとに 1 度だけ、
  `input_tokens`＋`cache_creation_input_tokens`＋`cache_read_input_tokens`＋`output_tokens`）・出力トークン・秒（最初と最後の記録の時刻の差）を出す。モデル `<synthetic>` の行は数えない。
  **jsonl を 2 つ以上渡すと、1 つの行に足し合わせる**（トークン・出力トークン・秒は和、モデルは現れた順に重ねずに並べる）——Red Team の主の呼び出しと「性質の対応だけ」の呼び出しを、記録の表の 1 行にする（#1980）。
- `check`——`v<n>-judges.csv`（判定役の記録の表）と `v<n>-paired.csv`（対の実行の突き合わせの表）と `v<n>-missed.csv`（見落としの表。#1890）の形を見る。
- `summary`——検査に通った表から、モデル × 判定役ごとに、起動の数・採用（`確かめた` で `退ける` でない）・`判断が要る`・`結果が割れる`・`退ける`・トークンの合計と 1 起動あたりを出し、
  対の実行の突き合わせを印からモデルに戻して数える。**数とモデル・判定役の名前だけを出し、指摘の文面は出さない。**
  見落としの表の行は、`回`（欠陥が最初にあった回）から、見つかる前の同じ版の実行の行の全部に広げ（`参照` が同じ版の回なら、その回の前まで。ほかは `見つけた日付` 以前の日付の回）、
  各回の 1 回目のレビューの本番の行のモデルの `見落とし` に数える（判定役が `-` なら 3 体ぜんぶ）。対の実行の回なら、Domain Checker の本番と影の両方のモデルの「両方が見落とした」にも数える。
  **穴のパスの回は広げない**（1 回目のレビューが無いので、見落としたとは言えない。`回` が穴のパスの回なら、次の回から広げる。#2007）。
- `blind`——本番の振り分けを commit した後に、本番と影の報告を `A.md`・`B.md` に写す（モデル名を伏せ字にする）。**commit の前なら写さない。**
- `wait`——背景で同時に起こした判定役の報告のファイルを待つ（#1980）。判定役は報告をファイルに書き、最後の空でない行を終わりの印 `__SPEC_REVIEW_REPORT_DONE__` にする。
  **全部のファイルの最後の空でない行が印になったら直ちに 0**、区切りの時間（既定 100 秒。Bash の前景の既定の上限 120 秒に収める）が過ぎても印の無いファイルがあれば、その名前を出して 3。
  親は 0 になるまで前景で繰り返す——`claude -p` は親のターンが閉じると背景のサブエージェントを止めるので、前景で待ち続けて生かす（手元の `claude -p` で確かめた。`skills/spec-review/references/stage-review.md` の「判定役を同時に起こす」）。
  **どの体が終わったか・落ちたかは見ない**——印の無いまま体が終わった（通知が来た）ら、親が起こし直す。
- `report`——判定役が報告を書く口（#1980）。標準入力の本文をファイルに書き、最後の行を終わりの印にする。判定役は `report <ファイル> <<'EOF'` の 1 つのコマンドで書く
  （リダイレクト `>` も `;`・`&&` も要らない素の 1 コマンド。非対話の許可（autopilot の settings）に当たるかは本物の判定役で測っていない）。**既にあるファイルには書かない（2）**——前の試みの印で待ちが抜けないよう、親は在らない名前を渡す。本文が空なら書かずに 2。
  本文の `＼`・`｛`・`｝` は半角に戻して書く（#2177。理由は `formal-workdir.py` の docstring の「代わりの文字」）。
- `recover`——報告のファイルを書けなかった判定役の、最後の返事の全文を子の jsonl から取り出して報告のファイルに書く（#2177）。親が呼ぶ。
  取り出すのは、記録に `SubagentHandback` の呼び出しがあれば最後の呼び出しの `message`（引き渡した後に「報告は渡した」と短く答える体があるため）、無ければ最後の応答（`message.id` が同じ行の全部）の本文。頭に写したことの 1 行を足し、本文は変えず、最後の行を終わりの印にする。
  **jsonl の隣の `agent-<id>.meta.json` の `agentType` が spec-loop の判定役 3 体のどれかで、最後の応答が終わっているときだけ書く**——ほかは書かずに 2。**中身が報告か、途中経過（「終わるのを待つ」）かは見分けない**——字数と、引き渡しが無かったことを出すので、親が開いて見る。

守ること:

| 守ること | どこで |
| --- | --- |
| 回の番号は全部の版の記録の表の実行の行の数 + 1 で、`上限` などの実行でない行を数えない | `plan` |
| 対の実行は番号が 5 の倍数の回だけで、影は Domain Checker だけ | `plan` |
| 本番と影は書き手と違うティアで、対の実行ごとに入れ替わる | `plan` |
| トークンは `message.id` ごとに 1 度だけ（出力の最も大きい行を）数え、`<synthetic>` を除く | `usage` |
| 2 つ以上の jsonl はトークン・出力トークン・秒を足し、モデルを重ねずに並べる（#1980） | `usage` |
| 判定役の記録の表の `回` は記録の表の実行の行を指し、日付が同じ | `check` |
| 影の行は同じ回・同じ判定役の本番の行と組で、印もモデルも違う。印のある本番の行には影の行がある | `check` |
| 対の実行の表の回は影の行のある回で、出した報告の印はその回の印だけ | `check` |
| 検査に通らない表があれば数えない（2） | `summary` |
| 指摘の文面を出さない | `summary` |
| 対の実行の表のトークンは採点した回の印のある行だけを足し、指摘が 0 件のモデルも出す | `summary` |
| 見落としの表の `回` は記録の表の実行の行を指し（ASCII の数字だけ）、`見つけた日付` はその回の日付と、`仕様レビュー` の `参照` の回の日付より前でない | `check` |
| 見落としの表の `参照` は出どころの形（`仕様レビュー` は元の回より後の実行の行 `v<m>:<回>`・`仕様の穴` は Q&A の番号・`リリース後` は `#<番号>` か URL）で、`No` は重ならない | `check` |
| 見落としは元の回から見つかる前の同じ版の実行の行に広げ、見つけた回とその後・実行でない行・別の版の回には数えない | `summary` |
| 見落としのモデルは 1 回目のレビューの本番の行から引き、判定役 `-` は 3 体ぜんぶ・名指しはその判定役だけに数える | `summary` |
| 対の実行の回の見落としは、Domain Checker の本番と影の両方に数える（判定役が `domain-checker` か `-` のときだけ） | `summary` |
| 穴のパスの実行の行（判定役の記録の表のその回の行がすべて `狭いパス`）は、回の番号にも見落としの範囲にも数えない。1 回目の行もある回・判定役の行が無い回は穴のパスと見ない（#2007） | `plan`・`summary` |
| 穴のパスの回の判定役の行（`狭いパス`）は、ほかの行と同じく起動に数える | `summary` |
| 本番の振り分けの commit（HEAD の記録の表にその回の実行の行・`spec-review/`（spec-loop の置き場所の下。#1945）に commit していない変更が無い。BOM の付いた表も読む）より前は写さない | `blind` |
| 写した報告からモデル名の語と、記録の表のその回のモデル名（4 文字以上）を伏せる | `blind` |
| 書き出す先に既にファイルがあれば写さない | `blind` |
| 全部のファイルの最後の空でない行が終わりの印なら区切りの中でも直ちに 0、区切りが過ぎて印の無いファイルがあれば名前を出して 3。印が途中の行にあるだけ・印の後ろに行がある・ファイルが無いは印の無い側（#1980） | `wait` |
| 標準入力の本文の後に終わりの印の行を書き、既にあるファイル・空の本文には書かない（2）（#1980） | `report` |
| 本文の代わりの文字を半角に戻す（#2177） | `report` |
| 判定役 3 体の子の記録で、最後の応答が終わっている（道具の呼び出しの途中・`<synthetic>` の停止でない）ときだけ書く（#2177） | `recover` |
| 最後の `SubagentHandback` の `message` を、無ければ最後の応答の本文を、変えずに書き、終わりの印を足し、既にあるファイルには書かない（#2177） | `recover` |

守らないもの:

- 判定役の記録の表に、実行の行ごとに 3 体の本番の行が揃っていること（前の版の回は表が無い。揃いは spec-review の手順が求める）。
- 子の jsonl の置き場所と形がハーネスの版で変わらないこと（手元の記録で見た形。変われば `usage` が 2 で止まる）。
- 文体や言い回しからモデルを推せること（伏せるのはモデル名の語だけ）。
- `blind` が見る commit は `spec-review/` の表だけで、仕様（`docs/`）の直しが commit されたかは見ない。
- 同じモデルの書き方の揺れ（取れなかったときの `fable` と、取れたときの `claude-…`）を 1 つにまとめること——`summary` は書いたとおりの名前で分け、`check` の本番と影が同じモデルかの判定も文字列の一致だけで見る。
- 再実行で報告を返さなかった起動の費用（記録の表は回・レビュー・判定役・役ごとに最後の起動の 1 行だけを持つ）。
- 親が影の報告のファイルを開かないこと（手順の決まりで、スクリプトは見ない）。
- 見落としの表の `回`（最初にあった回）と `判定役`（受け持ち）が正しいこと——人が決める。結ぶ人がモデル名を知って偏らないかも見ない（見落としの表にモデルの列を置かないだけ）。
- 見落としの表の `参照` の Q&A の番号・Issue が実在すること（形だけを見る。Q&A 表と Issue は `spec-review/` の外にある）。
- 見つけた日付と同じ日付の回が、見つける前だったこと（記録の表は時刻を持たないので、`仕様レビュー` の出どころで同じ版の回を名指したときのほかは、同じ日付の回も見落としに数える）。
- 版をまたいだ見落とし（同じ版の回にだけ広げる）。
- `plan` が判定役の記録の表の読めなさ（空・UTF-8 でない）を言うこと（穴のパスを見分ける材料が無いだけとして、その版は穴のパス無しに数え、止めない。`check` が言う）。
- 判定役の記録を残していない回（#1889 より前）の穴のパスを見分けること（判定役の記録の表の行の種類で見分けるので、行が無い回は今までどおり `（記録なし）`）。
- scaffold が見つけた値の見落としを数える出どころ（見落としの表の `仕様の穴` に結ぶ。出どころの値は足さない）。
- 「両方が見落とした」の影が、その欠陥を本当に挙げなかったこと——影の報告は振り分けに使わず結ぶ側も開かないので、影が挙げて本番が採用しなかった欠陥も数える（対の実行の表の指摘とは結ばない）。採点していない対の実行の回も数える（同じ表のトークンは採点した回だけ）。
- `仕様の穴` の参照の起票元が `開発` であること（Q&A の番号の形だけを見る）。見落としの表の行の余ったセル（引用符の無いカンマ）——`read_table` はほかの表と同じく捨てる。

- 判定役の体がまだ生きていること・報告の中身が揃っていること（`wait` は印だけを見る）。

終了コード: 0 済んだ（`plan` は対の実行でなくても 0）／1 形の違反（`check`）・commit の前（`blind`）／2 読めない・引数の誤り・書き出す先が空でない／3 まだ印の無い報告がある（`wait`）。
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


findings = _load("check_findings_csv", "check-findings-csv.py")
qa = _load("check_qa_csv", "check-qa-csv.py")
mv = _load("merge_versions", "merge-versions.py")

JUDGES_COLUMNS = ["回", "日付", "レビュー", "判定役", "役", "印", "モデル", "トークン", "出力トークン", "秒"]
PAIRED_COLUMNS = ["回", "判定役", "出した報告", "採点", "指摘"]
ROLES = ("本番", "影")
LABELS = ("A", "B")
REPORTED = ("A", "B", "A・B")
SCORES = ("正しい", "誤り", "確かめられない")
INTERVAL = 5
SHADOW_JUDGE = "domain-checker"
# 仕様レビューの記録のフォルダの名前（spec-loop の置き場所の下。#1945——`blind` は `merge-versions.py` の `spec_loop_dir` で正本の根からのパスにする）
REVIEW_NAME = "spec-review"
TIERS = ("fable", "opus", "sonnet")
WRITERS = TIERS + ("haiku",)
ADOPTED_EXCLUDE = "退ける"
HOLE_REVIEW = "狭いパス"  # 穴のパスの行の `レビュー`（穴のパスだけの回は、判定役の記録の表の行がすべてこの値）
MASK = "<伏せた>"
MODEL_WORDS = re.compile(r"(?i)claude-[a-z0-9][a-z0-9.\-]*|(?<![a-z0-9])(?:fable|opus|sonnet|haiku)(?![a-z])")  # 後ろが日本語・数でも伏せる
JUDGES_NAME = re.compile(r"^v([0-9]+)-judges\.csv$")
PAIRED_NAME = re.compile(r"^v([0-9]+)-paired\.csv$")
RUNS_NAME = re.compile(r"^v([0-9]+)\.csv$")
FINDINGS_NAME = re.compile(r"^v([0-9]+)-findings\.csv$")
MISSED_COLUMNS = ["No", "回", "判定役", "出どころ", "参照", "見つけた日付", "指摘"]
MISSED_NAME = re.compile(r"^v([0-9]+)-missed\.csv$")
MISSED_NO = re.compile(r"^M-[0-9]{3,}$")
SOURCES = ("仕様レビュー", "仕様の穴", "リリース後")
ALL_JUDGES = "-"
DIGITS = re.compile(r"[0-9]+")
REF_RUN = re.compile(r"^v([0-9]+):([0-9]+)$")
REF_ISSUE = re.compile(r"^(?:#[0-9]+|https?://\S+)$")
USAGE = __doc__.split("決まりの原本", 1)[0].strip()
NO_RECORD = "（記録なし）"
REPORT_DONE = "__SPEC_REVIEW_REPORT_DONE__"  # 判定役の報告のファイルの終わりの印（#1980。skills/spec-review/references/stage-review.md と突き合わせる）
WAIT_SLICE = 100  # Bash の前景の既定の上限（120 秒）に収める
WAIT_POLL = 2.0
JUDGE_AGENTS = ("spec-loop:red-team", "spec-loop:domain-checker", "spec-loop:formal-checker")
HANDBACK = "SubagentHandback"
RECOVERED = "（報告のファイルが無かったので、親が判定役の記録の最後の返事から写した——judge-runs.py recover）"


class Bad(Exception):
    pass


def read_table(path: Path, what: str) -> tuple[list[str], list[dict]]:
    """表を読み、見出しの行と、行ごとの列の名前 → 値を返す（足りないセルは空）。"""
    rows = findings.read_csv(path, what)
    header = [h.strip() for h in rows[0]]
    body = []
    for row in rows[1:]:
        if not any(c.strip() for c in row):
            continue
        cells = [c.strip() for c in row] + [""] * (len(header) - len(row))
        body.append(dict(zip(header, cells)))
    return header, body


def number(text: str, what: str) -> int:
    if not re.fullmatch(r"[0-9]+", text or ""):
        raise Bad(f"{what} が数でない")
    return int(text)


def versions(folder: Path, pattern: re.Pattern) -> list[tuple[int, Path]]:
    out = []
    for path in folder.iterdir() if folder.is_dir() else []:
        m = pattern.match(path.name)
        if m:
            out.append((int(m.group(1)), path))
    return sorted(out)


def hole_pass_runs(rows: list[dict]) -> set[str]:
    """判定役の記録の表の行から、穴のパスの回（その回の行がすべて `狭いパス`——1 回目のレビューの行を持たない回）を返す（#2007）。

    穴のパスは scaffold から戻した穴の直しだけに絞ったレビューで、指摘と判定役の行は `レビュー` を `狭いパス` にして足す
    （`references/spec-exit.md` の「scaffold から戻した穴 — 穴のパス」）。記録の表に新しい列・値を足さず、この行の種類から見分ける。
    その回の行が判定役の記録の表に無い回（#1889 より前の回）は見分けられず、穴のパスに数えない。
    """
    kinds: dict[str, set[str]] = {}
    for r in rows:
        kinds.setdefault(r["回"], set()).add(r["レビュー"])
    return {k for k, reviews in kinds.items() if reviews == {HOLE_REVIEW}}


def judge_rows_of(folder: Path, version: int) -> list[dict]:
    """版の判定役の記録の表の行（表が無い・読めない・見出しが違うなら空。形の違反は `check` が言う。`plan` を新たに止めない——#2007）。"""
    path = folder / f"v{version}-judges.csv"
    if not path.is_file():
        return []
    try:
        header, rows = read_table(path, "判定役の記録の表")
    except findings.Unreadable:
        return []
    return rows if header == JUDGES_COLUMNS else []


def run_count(folder: Path) -> int:
    """全部の版の記録の表の実行の行の数。穴のパスの実行の行は数えない（1 回目のレビューを持たず、対の実行の間隔に入れない。#2007）。"""
    total = 0
    for v, path in versions(folder, RUNS_NAME):
        runs = findings.run_rows(path)
        total += len(set(runs) - hole_pass_runs(judge_rows_of(folder, v)))
    return total


def assignment(k: int, writer: str) -> dict:
    """回の番号 k と書き手から、対の実行かと本番・影・印を決める。"""
    if k % INTERVAL != 0:
        return {"paired": False}
    pool = [t for t in TIERS if t != writer][:2]
    p = k // INTERVAL
    main, shadow = (pool[0], pool[1]) if p % 2 == 1 else (pool[1], pool[0])
    flip = hashlib.sha256(str(k).encode()).digest()[0] % 2
    main_label, shadow_label = ("A", "B") if flip == 0 else ("B", "A")
    return {"paired": True, "main": main, "shadow": shadow, "main_label": main_label, "shadow_label": shadow_label}


def cmd_plan(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] != "--writer" or argv[2] not in WRITERS:
        print(USAGE, file=sys.stderr)
        return 2
    folder = Path(argv[0])
    try:
        k = run_count(folder) + 1
    except findings.Unreadable as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2
    a = assignment(k, argv[2])
    print(f"回の番号: {k}")
    if not a["paired"]:
        print(f"対の実行: しない（{INTERVAL} の倍数の回だけ）")
        return 0
    print("対の実行: する（1 回目のレビューだけ）")
    print(f"影を足す判定役: {SHADOW_JUDGE}")
    print(f"本番のモデル: {a['main']}（印 {a['main_label']}）")
    print(f"影のモデル: {a['shadow']}（印 {a['shadow_label']}）")
    return 0


def parse_time(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def usage_of(path: Path) -> dict:
    best: dict[str, list[int]] = {}
    models: list[str] = []
    times: list[datetime] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as e:
            raise Bad(f"JSON でない行: {e}") from e
        if not isinstance(entry, dict):
            continue
        if isinstance(entry.get("timestamp"), str):
            try:
                times.append(parse_time(entry["timestamp"]))
            except ValueError:
                pass
        message = entry.get("message")
        if entry.get("type") != "assistant" or not isinstance(message, dict):
            continue
        model = message.get("model")
        if not isinstance(model, str) or model == "<synthetic>":
            continue
        key = message.get("id")
        if not isinstance(key, str):
            continue
        if model not in models:
            models.append(model)
        u = message.get("usage") or {}
        parts = [u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")]
        if not all(isinstance(x, int) for x in parts):
            raise Bad(f"usage が数でない: {key}")
        # 同じ応答が複数の行に書かれ、出力トークンが行ごとに育つことがある——id ごとに出力の最も大きい行を採る（token-metrics.py と同じ）
        if key not in best or parts[3] > best[key][3]:
            best[key] = parts
    total = sum(sum(v) for v in best.values())
    output = sum(v[3] for v in best.values())
    if not models:
        raise Bad("応答の記録（assistant の行）が無い")
    seconds = int((max(times) - min(times)).total_seconds()) if times else 0
    return {"model": "・".join(models), "tokens": total, "output": output, "seconds": seconds}


def cmd_usage(argv: list[str]) -> int:
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        parts = [usage_of(Path(a)) for a in argv]
    except (OSError, UnicodeDecodeError, Bad) as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2
    # 2 つ以上の呼び出し（Red Team の主と「性質の対応だけ」）を記録の表の 1 行に足し合わせる（#1980）
    models: list[str] = []
    for p in parts:
        for m in p["model"].split("・"):
            if m not in models:
                models.append(m)
    u = {"model": "・".join(models), "tokens": sum(p["tokens"] for p in parts),
         "output": sum(p["output"] for p in parts), "seconds": sum(p["seconds"] for p in parts)}
    print(f"モデル: {u['model']}")
    print(f"トークン: {u['tokens']}")
    print(f"出力トークン: {u['output']}")
    print(f"秒: {u['seconds']}")
    return 0


def check_judges(path: Path) -> tuple[list[str], list[dict]]:
    header, rows = read_table(path, "判定役の記録の表")
    problems: list[str] = []
    if header != JUDGES_COLUMNS:
        return [f"{path.name}: 見出しの行が {','.join(JUDGES_COLUMNS)} でない"], []
    runs = findings.run_rows(path.with_name(re.sub(r"-judges\.csv$", ".csv", path.name)))
    keys = set()
    for i, r in enumerate(rows, start=2):
        where = f"{path.name}:{i}"
        if r["回"] not in runs:
            problems.append(f"{where}: 回 {r['回']} が記録の表の実行の行に無い")
        elif runs[r["回"]] != r["日付"]:
            problems.append(f"{where}: 日付が記録の表の実行の行と違う")
        if r["レビュー"] not in findings.REVIEWS:
            problems.append(f"{where}: レビューが {'/'.join(findings.REVIEWS)} でない")
        if r["判定役"] not in findings.JUDGES:
            problems.append(f"{where}: 判定役が {'/'.join(findings.JUDGES)} でない")
        if r["役"] not in ROLES:
            problems.append(f"{where}: 役が {'/'.join(ROLES)} でない")
        if r["印"] not in LABELS + ("-",):
            problems.append(f"{where}: 印が A/B/- でない")
        if r["役"] == "影" and r["印"] == "-":
            problems.append(f"{where}: 影の行に印が無い")
        if not r["モデル"].strip():
            problems.append(f"{where}: モデルが空")
        for col in ("トークン", "出力トークン", "秒"):
            if r[col] != "-" and not re.fullmatch(r"[0-9]+", r[col]):
                problems.append(f"{where}: {col} が数か - でない")
        key = (r["回"], r["レビュー"], r["判定役"], r["役"])
        if key in keys:
            problems.append(f"{where}: 同じ回・レビュー・判定役・役の行が 2 つある")
        keys.add(key)
    for r in rows:
        if r["役"] == "本番" and r["印"] in LABELS and not any(
                s["役"] == "影" and (s["回"], s["レビュー"], s["判定役"]) == (r["回"], r["レビュー"], r["判定役"]) for s in rows):
            problems.append(f"{path.name}: 回 {r['回']} の {r['レビュー']} の {r['判定役']} の本番に印があるのに影の行が無い——対の実行をやめた回は印を - にする")
        if r["役"] != "影":
            continue
        mains = [m for m in rows if m["役"] == "本番" and (m["回"], m["レビュー"], m["判定役"]) == (r["回"], r["レビュー"], r["判定役"])]
        if not mains:
            problems.append(f"{path.name}: 回 {r['回']} の {r['判定役']} の影に本番の行が無い")
        elif mains[0]["印"] == "-" or mains[0]["印"] == r["印"]:
            problems.append(f"{path.name}: 回 {r['回']} の {r['判定役']} の本番と影の印が組になっていない")
        elif mains[0]["モデル"] == r["モデル"]:
            problems.append(f"{path.name}: 回 {r['回']} の {r['判定役']} の本番と影が同じモデル——対の実行に使えない（影の行を消す）")
    return problems, rows


def check_paired(path: Path, judges: list[dict]) -> list[str]:
    header, rows = read_table(path, "対の実行の表")
    if header != PAIRED_COLUMNS:
        return [f"{path.name}: 見出しの行が {','.join(PAIRED_COLUMNS)} でない"]
    problems = []
    for i, r in enumerate(rows, start=2):
        where = f"{path.name}:{i}"
        labels = {j["印"] for j in judges if j["回"] == r["回"] and j["判定役"] == r["判定役"] and j["印"] in LABELS}
        if not any(j["役"] == "影" and j["回"] == r["回"] and j["判定役"] == r["判定役"] for j in judges):
            problems.append(f"{where}: 回 {r['回']} の {r['判定役']} に影の行が無い")
        if r["出した報告"] not in REPORTED:
            problems.append(f"{where}: 出した報告が {'/'.join(REPORTED)} でない")
        elif not set(r["出した報告"].split("・")) <= labels:
            problems.append(f"{where}: 出した報告の印がその回の印でない")
        if r["採点"] not in SCORES:
            problems.append(f"{where}: 採点が {'/'.join(SCORES)} でない")
    return problems


def is_run(text: str) -> bool:
    """`回` が ASCII の数字だけか（`str.isdigit` は `²` も真にし、`int` で落ちる）。"""
    return DIGITS.fullmatch(text) is not None


def runs_of(folder: Path, version: int, cache: dict) -> dict[str, str]:
    """版の記録の表の実行の行の `回` → `日付`（表が無ければ空）。"""
    if version not in cache:
        path = folder / f"v{version}.csv"
        cache[version] = findings.run_rows(path) if path.is_file() else {}
    return cache[version]


def check_missed(path: Path, version: int, folder: Path, cache: dict) -> tuple[list[str], list[dict]]:
    header, rows = read_table(path, "見落としの表")
    if header != MISSED_COLUMNS:
        return [f"{path.name}: 見出しの行が {','.join(MISSED_COLUMNS)} でない"], []
    runs = runs_of(folder, version, cache)
    problems: list[str] = []
    seen: set[str] = set()
    for i, r in enumerate(rows, start=2):
        where = f"{path.name}:{i}"
        if not MISSED_NO.fullmatch(r["No"]):
            problems.append(f"{where}: No が M- と 3 桁以上の数でない")
        elif r["No"] in seen:
            problems.append(f"{where}: No {r['No']} が 2 つある")
        seen.add(r["No"])
        if not is_run(r["回"]) or r["回"] not in runs:
            problems.append(f"{where}: 回 {r['回']} が記録の表の実行の行に無い")
        if r["判定役"] not in findings.JUDGES + (ALL_JUDGES,):
            problems.append(f"{where}: 判定役が {'/'.join(findings.JUDGES)}/{ALL_JUDGES} でない")
        if not findings.valid_date(r["見つけた日付"]):
            problems.append(f"{where}: 見つけた日付が YYYY-MM-DD でない")
        elif r["回"] in runs and r["見つけた日付"] < runs[r["回"]]:
            problems.append(f"{where}: 見つけた日付が回 {r['回']} の日付より前")
        if r["出どころ"] not in SOURCES:
            problems.append(f"{where}: 出どころが {'/'.join(SOURCES)} でない")
        elif r["出どころ"] == "仕様レビュー":
            m = REF_RUN.fullmatch(r["参照"])
            if not m:
                problems.append(f"{where}: 参照が v<版>:<回> でない")
            elif m.group(2) not in runs_of(folder, int(m.group(1)), cache):
                problems.append(f"{where}: 参照 {r['参照']} が記録の表の実行の行に無い")
            elif int(m.group(1)) < version or (int(m.group(1)) == version and is_run(r["回"]) and int(m.group(2)) <= int(r["回"])):
                problems.append(f"{where}: 参照 {r['参照']} が元の回より後の回でない")
            elif findings.valid_date(r["見つけた日付"]) and r["見つけた日付"] < runs_of(folder, int(m.group(1)), cache)[m.group(2)]:
                problems.append(f"{where}: 見つけた日付が参照 {r['参照']} の回の日付より前")
        elif r["出どころ"] == "仕様の穴":
            if not (qa.NUMBER.fullmatch(r["参照"]) or qa.INTERNAL_NUMBER.fullmatch(r["参照"])):
                problems.append(f"{where}: 参照が Q&A の番号でない")
        elif not REF_ISSUE.fullmatch(r["参照"]):
            problems.append(f"{where}: 参照が #<番号> か URL でない")
        if not r["指摘"]:
            problems.append(f"{where}: 指摘が空")
    return problems, rows


def missed_runs(version: int, row: dict, runs: dict[str, str], holes: set[str] = frozenset()) -> list[str]:
    """見落としの行を、元の回から見つかる前の同じ版の実行の行に広げる。穴のパスの回（`holes`）は 1 回目のレビューが無いので外す（#2007）。"""
    start = int(row["回"])
    ref = REF_RUN.fullmatch(row["参照"]) if row["出どころ"] == "仕様レビュー" else None
    out = []
    for k, d in runs.items():
        if not is_run(k) or int(k) < start or k in holes:
            continue
        if ref and int(ref.group(1)) == version:
            if int(k) < int(ref.group(2)):
                out.append(k)
        elif d <= row["見つけた日付"]:
            out.append(k)
    return out


def check_folder(folder: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    tables: dict = {"judges": {}, "paired": {}, "missed": {}, "runs": {}}
    for v, path in versions(folder, JUDGES_NAME):
        p, rows = check_judges(path)
        problems += p
        tables["judges"][v] = rows
    for v, path in versions(folder, PAIRED_NAME):
        problems += check_paired(path, tables["judges"].get(v, []))
        tables["paired"][v] = read_table(path, "対の実行の表")[1]
    for v, path in versions(folder, MISSED_NAME):
        p, rows = check_missed(path, v, folder, tables["runs"])
        problems += p
        tables["missed"][v] = rows
    return problems, tables


def cmd_check(argv: list[str]) -> int:
    if len(argv) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        problems, tables = check_folder(Path(argv[0]))
    except findings.Unreadable as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2
    if not tables["judges"]:
        print("判定役の記録の表（v<n>-judges.csv）が無い", file=sys.stderr)
        return 2
    for p in problems:
        print(p)
    if problems:
        return 1
    print(f"OK: 判定役の記録の表 {len(tables['judges'])} 件・対の実行の表 {len(tables['paired'])} 件・見落としの表 {len(tables['missed'])} 件")
    return 0


def tokens(text: str) -> int:
    return int(text) if re.fullmatch(r"[0-9]+", text) else 0


def cmd_summary(argv: list[str]) -> int:
    if len(argv) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    folder = Path(argv[0])
    try:
        problems, tables = check_folder(folder)
        if not tables["judges"]:
            print("判定役の記録の表（v<n>-judges.csv）が無いので数えていない", file=sys.stderr)
            return 2
        if problems:
            print(f"判定役の記録の表・対の実行の表・見落としの表のどれかが検査に通らないので数えていない——python3 judge-runs.py check {folder} で見る", file=sys.stderr)
            return 2
        stats: dict[tuple[str, str], dict] = {}

        def slot(model: str, judge: str) -> dict:
            return stats.setdefault((model, judge), {"起動": 0, "採用": 0, "判断が要る": 0, "結果が割れる": 0, "退ける": 0, "見落とし": 0, "トークン": 0, "測れなかった": 0})

        model_of: dict[tuple, str] = {}
        for v, rows in tables["judges"].items():
            for r in rows:
                if r["役"] != "本番":
                    continue
                s = slot(r["モデル"], r["判定役"])
                s["起動"] += 1
                s["トークン"] += tokens(r["トークン"])
                s["測れなかった"] += r["トークン"] == "-"
                model_of[(v, r["回"], r["レビュー"], r["判定役"])] = r["モデル"]
        for v, path in versions(folder, FINDINGS_NAME):
            code, _ = findings.check(path)
            if code != 0:
                print(f"{path.name} が check-findings-csv.py の検査に通らないので数えていない", file=sys.stderr)
                return 2
            for r in read_table(path, "指摘の表")[1]:
                model = model_of.get((v, r["回"], r["レビュー"], r["判定役"]), NO_RECORD)
                s = slot(model, r["判定役"])
                if r["確かめたか"] == "確かめた" and r["振り分け"] != ADOPTED_EXCLUDE:
                    s["採用"] += 1
                if r["振り分け"] == ADOPTED_EXCLUDE:
                    s["退ける"] += 1
                if r["重さ"] in ("判断が要る", "結果が割れる"):
                    s[r["重さ"]] += 1
        missed: list[tuple[int, str, str]] = []  # (版, 回, 判定役)——見落とした回ごと
        for v, rows in tables["missed"].items():
            for r in rows:
                for k in missed_runs(v, r, tables["runs"][v], hole_pass_runs(tables["judges"].get(v, []))):
                    for judge in (findings.JUDGES if r["判定役"] == ALL_JUDGES else (r["判定役"],)):
                        missed.append((v, k, judge))
                        slot(model_of.get((v, k, "1回目", judge), NO_RECORD), judge)["見落とし"] += 1
    except findings.Unreadable as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2
    print("| モデル | 判定役 | 起動 | 採用 | 判断が要る | 結果が割れる | 退ける | 見落とし | トークン | 1 起動あたりの採用 | 1 起動あたりのトークン |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for (model, judge), s in sorted(stats.items()):
        n = s["起動"]
        per_a = f"{s['採用'] / n:.2f}" if n else "-"
        per_t = str(s["トークン"] // (n - s["測れなかった"])) if n - s["測れなかった"] > 0 else "-"
        print(f"| {model} | {judge} | {n} | {s['採用']} | {s['判断が要る']} | {s['結果が割れる']} | {s['退ける']} | {s['見落とし']} | {s['トークン']} | {per_a} | {per_t} |")
    pair: dict[str, dict] = {}
    scored: set[tuple] = set()

    def pslot(model: str) -> dict:
        return pair.setdefault(model, {"正しい": 0, "そのモデルだけ正しい": 0, "誤り": 0, "確かめられない": 0, "トークン": 0, "両方が見落とした": 0})

    for v, rows in tables["paired"].items():
        for r in rows:
            scored.add((v, r["回"], r["判定役"]))
            label_model = {j["印"]: j["モデル"] for j in tables["judges"][v] if j["回"] == r["回"] and j["判定役"] == r["判定役"] and j["印"] in LABELS}
            labels = r["出した報告"].split("・")
            for label in labels:
                p = pslot(label_model[label])
                p[r["採点"]] += 1
                if r["採点"] == "正しい" and len(labels) == 1:
                    p["そのモデルだけ正しい"] += 1
    for v, rows in tables["judges"].items():
        for j in rows:  # 採点した対の実行の回の本番と影（印のある行）は同じ入力なので、費用もここで比べる。採点していない回は数えない
            if j["印"] in LABELS and (v, j["回"], j["判定役"]) in scored:
                pslot(j["モデル"])["トークン"] += tokens(j["トークン"])
    for v, k, judge in missed:  # 対の実行の回（影の行のある 1 回目の Domain Checker）の見落としは、本番と影の両方が見落とした
        if judge != SHADOW_JUDGE:
            continue
        for j in tables["judges"].get(v, []):
            if j["回"] == k and j["判定役"] == SHADOW_JUDGE and j["レビュー"] == "1回目" and j["印"] in LABELS:
                pslot(j["モデル"])["両方が見落とした"] += 1
    if pair:
        print()
        print("| モデル（対の実行） | 正しい | そのモデルだけ正しい | 誤り | 確かめられない | トークン | 両方が見落とした |")
        print("| --- | --- | --- | --- | --- | --- | --- |")
        for model, p in sorted(pair.items()):
            print(f"| {model} | {p['正しい']} | {p['そのモデルだけ正しい']} | {p['誤り']} | {p['確かめられない']} | {p['トークン']} | {p['両方が見落とした']} |")
    return 0


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def cmd_blind(argv: list[str]) -> int:
    if len(argv) != 6 or not re.fullmatch(r"[0-9]+", argv[1]) or not re.fullmatch(r"[0-9]+", argv[2]):
        print(USAGE, file=sys.stderr)
        return 2
    root, version, run = Path(argv[0]), argv[1], argv[2]
    main_report, shadow_report, out = Path(argv[3]), Path(argv[4]), Path(argv[5])
    try:
        review_dir = mv.spec_loop_join(mv.spec_loop_dir(root), REVIEW_NAME)  # spec-loop の置き場所（#1945）
    except mv.CanonDirError as e:
        print(f"{e}。判定していない", file=sys.stderr)
        return 2
    runs_rel = f"{review_dir}/v{version}.csv"
    shown = git(root, "show", f"HEAD:{runs_rel}")
    if shown.returncode != 0:
        print(f"commit の前なので写さない: HEAD に {runs_rel} が無い", file=sys.stderr)
        return 1
    reader = csv.DictReader(shown.stdout.lstrip("\ufeff").splitlines())
    if not any((r.get("回") or "").strip() == run and (r.get("結果") or "").strip() in findings.RUN_RESULTS for r in reader):
        print(f"commit の前なので写さない: HEAD の {runs_rel} に回 {run} の実行の行が無い", file=sys.stderr)
        return 1
    status = git(root, "status", "--porcelain", "--", review_dir)
    if status.returncode != 0 or status.stdout.strip():
        print(f"commit の前なので写さない: {review_dir}/ に commit していない変更がある", file=sys.stderr)
        return 1
    try:
        _, rows = read_table(root / review_dir / f"v{version}-judges.csv", "判定役の記録の表")
    except findings.Unreadable as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2
    labels = {r["役"]: r["印"] for r in rows if r["回"] == run and r["判定役"] == SHADOW_JUDGE and r["レビュー"] == "1回目"}
    if labels.get("本番") not in LABELS or labels.get("影") not in LABELS or labels["本番"] == labels["影"]:
        print(f"判定役の記録の表に回 {run} の {SHADOW_JUDGE} の本番と影の印が無い", file=sys.stderr)
        return 2
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        print(f"書き出す先が空でないので写さない: {out}", file=sys.stderr)
        return 2
    models = {r["モデル"] for r in rows if r["回"] == run and r["判定役"] == SHADOW_JUDGE}
    try:
        texts = {labels["本番"]: main_report.read_text(encoding="utf-8"), labels["影"]: shadow_report.read_text(encoding="utf-8")}
    except (OSError, UnicodeDecodeError) as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    for label, text in sorted(texts.items()):
        for m in sorted(models, key=len, reverse=True):
            if len(m.strip()) >= 4:  # 短い値（`m` など）で文面の一部を潰さない
                text = text.replace(m, MASK)
        text = MODEL_WORDS.sub(MASK, text)
        (out / f"{label}.md").write_text(text, encoding="utf-8")
    print(f"写した: {out / 'A.md'}・{out / 'B.md'}（どちらが本番かは判定役の記録の表の印にだけある）")
    return 0


def finished(path: Path) -> bool:
    """報告のファイルの最後の空でない行が終わりの印か（#1980）。無い・読めないは False。"""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return bool(lines) and lines[-1] == REPORT_DONE


def cmd_wait(argv: list[str]) -> int:
    seconds = WAIT_SLICE
    if argv[:1] == ["--seconds"]:
        if len(argv) < 2 or not argv[1].isdigit() or not 1 <= int(argv[1]) <= 600:
            print("--seconds は 1〜600 の整数", file=sys.stderr)
            return 2
        seconds, argv = int(argv[1]), argv[2:]
    if not argv or any(a.startswith("-") for a in argv):
        print(USAGE, file=sys.stderr)
        return 2
    paths = [Path(a) for a in argv]
    end = time.monotonic() + seconds
    while True:
        left = [p for p in paths if not finished(p)]
        if not left or time.monotonic() >= end:
            break
        time.sleep(min(WAIT_POLL, max(0.0, end - time.monotonic())))
    if not left:
        print(f"待ち: {len(paths)} 本とも終わりの印がある")
        return 0
    for p in left:
        print(f"まだ: {p}（{'無い' if not p.exists() else '終わりの印が無い'}）")
    print(f"待ち: {seconds} 秒のあいだに {len(left)}/{len(paths)} 本の印が無い——同じコマンドを繰り返す")
    return 3


def cmd_report(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0].startswith("-"):
        print(USAGE, file=sys.stderr)
        return 2
    body = _load("formal_workdir", "formal-workdir.py").decode(sys.stdin.read())
    return write_report(Path(argv[0]), body.rstrip())


def write_report(path: Path, body: str) -> int:
    if not body:
        print("本文が空——書かない", file=sys.stderr)
        return 2
    try:
        with path.open("x", encoding="utf-8") as f:  # 既にあるファイルには書かない（前の試みの印で待ちが抜けないように）
            f.write(f"{body}\n{REPORT_DONE}\n")
    except FileExistsError:
        print(f"既にある——書かない: {path}（親に在らない名前をもらう）", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"書けない: {e}", file=sys.stderr)
        return 2
    print(f"書いた: {path}")
    return 0


def last_reply(path: Path) -> tuple[str, bool]:
    """子の jsonl の最後の引き渡し（`SubagentHandback`）の本文か、無ければ最後の応答の本文と、引き渡しか。終わっていなければ Bad。"""
    handed = None
    replies: dict[str, list[dict]] = {}
    last = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as e:
            raise Bad(f"JSON でない行: {e}") from e
        message = entry.get("message") if isinstance(entry, dict) else None
        if entry.get("type") != "assistant" or not isinstance(message, dict) or not isinstance(message.get("content"), list):
            continue
        last = message.get("id")
        replies.setdefault(last, []).append(message)
        for b in message["content"]:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == HANDBACK:
                handed = (b.get("input") or {}).get("message")
    if last is None:
        raise Bad("応答の記録（assistant の行）が無い")
    messages = replies[last]
    if any(m.get("model") == "<synthetic>" for m in messages):
        raise Bad("判定役は途中で止められた（利用上限・エラーの文面で終わっている）")
    blocks = [b for m in messages for b in m["content"] if isinstance(b, dict)]
    calls = [b for b in blocks if b.get("type") == "tool_use"]
    if calls:
        if calls[-1].get("name") != HANDBACK:
            raise Bad("判定役は終わっていない（最後の応答が道具の呼び出し）")
    elif messages[-1].get("stop_reason") != "end_turn":
        raise Bad(f"判定役は終わっていない（stop_reason: {messages[-1].get('stop_reason')}）")
    text = handed
    if handed is None:
        text = "".join(b["text"] for b in blocks if b.get("type") == "text" and isinstance(b.get("text"), str))
    if not isinstance(text, str) or not text.strip():
        raise Bad("最後の返事に本文が無い")
    return text, handed is not None


def cmd_recover(argv: list[str]) -> int:
    if len(argv) != 2 or any(a.startswith("-") for a in argv):
        print(USAGE, file=sys.stderr)
        return 2
    source, target = Path(argv[0]), Path(argv[1])
    try:
        meta = json.loads(source.with_suffix(".meta.json").read_text(encoding="utf-8"))
        kind = meta.get("agentType") if isinstance(meta, dict) else None
        if kind not in JUDGE_AGENTS:
            raise Bad(f"spec-loop の判定役の記録でない（agentType: {kind}）")
        text, handed = last_reply(source)
    except (OSError, ValueError, Bad) as e:
        print(f"取り出せない——書かない: {e}", file=sys.stderr)
        return 2
    code = write_report(target, f"{RECOVERED}\n\n{text.rstrip()}")
    if code == 0:
        print(f"字数: {len(text)}（報告の全文かを開いて確かめる——要約・途中経過なら起こし直す）")
        if not handed:
            print("引き渡しの記録が無い——最後の返事を写した。「終わるのを待つ」などの途中経過でないかを見る")
    return code


COMMANDS = {"plan": cmd_plan, "usage": cmd_usage, "check": cmd_check, "summary": cmd_summary, "blind": cmd_blind, "wait": cmd_wait,
            "report": cmd_report, "recover": cmd_recover}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in COMMANDS:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        return COMMANDS[argv[0]](argv[1:])
    except Bad as e:
        print(f"読めない: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
