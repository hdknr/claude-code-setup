#!/usr/bin/env python3
r"""cruise・autopilot・CI の実行の記録を計測し、しきい値で判定し、超過した項目の Issue の下書きを作る（#2178）。

    python3 scripts/loop-doctor.py measure [cruise|autopilot|ci] [--since D] [--until D] [--repo S] [--report PATH]
    python3 scripts/loop-doctor.py draft <報告の JSON> <行の番号> --out <下書き.md>
    python3 scripts/loop-doctor.py check <下書き.md>
    python3 scripts/loop-doctor.py duplicates <下書き.md>

**CI からは呼ばない**（回帰テストは回す）——入力が `~/.claude/projects`・各リポジトリの `.claude/plans/`・GitHub にある。
**LLM は使わない。** 使う側の手順は `.claude/skills/loop-doctor/SKILL.md`。標準ライブラリのみ。

## 何を測るか

| 対象 | 単位（標本 1 つ） | 材料 |
| --- | --- | --- |
| cruise | 周（リポジトリ × Issue 番号）。型は `cruise` と `単独の周` に分ける | トランスクリプト（`token-metrics.py`・`collect-guard-rejections.py`・`count-usage-limit-resumes.py` の関数）と台帳 `cruise-issue-<n>.json` |
| autopilot | 外側のループの起動 1 回（段ごと）と、判定役の起動 1 回（役ごと） | `spec-autopilot-v<版>-loop/*.out`（stream-json）と `judge-runs.py` の `usage_of` |
| ci | `plugins.yml` の PR の run | `gh run list` と jobs API |

- **組**: 型（段・役）とスキルの版の組ごとに判定し、混ぜない。版は major、0.x は minor まで（0.x は minor で壊れる変更を入れる決まりのため）。
  1 つの周に 2 つ以上の版があれば `混在` の組にする。autopilot の段は、起動の**始め**に台帳を読んだ行（`段=…`）から取る——終わりの行は次の段を指す。
- **cruise の時間とトークンは、台帳の済んだ Issue 1 件あたり**——cruise は束ねた件数で重さが変わる。台帳が無い・済んだ件数が 0・
  進行中の行が残る cruise は、この 2 つの標本に入れない。
- **標本から外したものは、件数を注に出す**: 済んだ件数が 0 の cruise・番号の取れない／番号の混ざった記録のうち、どの周にもならなかったセッション・
  最後の記録から `ACTIVE_HOURS` 時間たっていない周（まだ続くかもしれない）・
  番号の混ざったセッションに同じ番号が出る周（その分の時間を割り振れない）・台帳の読めない cruise・`RUNNING_MINUTES` 分以内に書かれた結果の無い起動・
  途中で切れた起動（上限・エラー）の判定役と、時間の記録の読めない判定役・役の読めないサブエージェント（役が分からないので行は出せない）。
- **時間は人間待ちを除く**（`token-metrics.py` の `partition` の区分）。セッションが重なって合計が壁時計を超えたら壁時計で頭打ちにする。
- **停止**: 周は、最後のセッションが使用量の上限で止まったまま続かなかったもの（上限が解けた後に応答があれば、続いたと読む。応答が認証切れなどの API エラーだけなら、続いていない）と、
  cruise の台帳に `blocked`・`await` か進行中の行が残るもの。
  autopilot は、段を分けずに版ごとに数える（1 段あたりの起動が少なく、割合にならない）。結果の行が無いか、使用量の上限（429）でないエラーで終わった起動。
- **autopilot の時間**は結果の行の `duration_ms` の合計（ターンごとに 1 行出る）。時間・トークン・拒否・判定役は、最後まで終わった起動だけで数える。
- **ci**: 1 回目で成功した PR の run から、等間隔に最大 `JOB_SAMPLE` 本を取ってジョブを読む。半分より多くのジョブが skip された run は分け、時間の標本に入れない。
  失敗と再実行の割合は、取り消し以外の終わった PR の run の全部で数える（時間切れ・起動の失敗も失敗）。

## 判定

行（項目 × 組）ごとに 1 つ:

- 標本が `MIN_SAMPLES` 未満 → `判定できない`（**「異常なし」にしない**）。標本が全部外れた組も、標本 0 の行で出す。材料が読めない項目と、計測が例外で落ちた対象も同じ
- 値がしきい値を超える → `超過`
- どちらでもない → `異常なし`

**しきい値と根拠は `THRESHOLDS` の 1 箇所だけにある。**

## 情報の検査（`check`）の決まり（#2185。利用者の決定 2026-12-29）

- **見分けられない形は、止めも通しもせず「利用者に確かめる」に分ける。** 当たったところと行を全部出し、登録の承認のときに利用者が 1 件ずつ見る。
  種類ごとに分け、散文・式・名前と読める例外を型に足していかない（#2183 で 3 回足し、3 回とも別の止めすぎか漏れを残した）。
- **「止める」は、形だけで分かるものに限る。** 種類は `LEAKS`（止める）と `UNSURE`（確かめる）の 2 つの表にある。`UNSURE` の種類:
  頭の段が日本語の絶対パス（`資料 /顧客/見積` と散文の `申請 /承認/登録`）・`!` と数字（番号 `!45` と式の `a||!1`）・番号の語と数に「件」などが続くが数量と読み切れないもの（`Issue 3 件分だけ`）・
  日本語の番号の語と括弧の中の数（`課題（45）` と見出しの `課題（1）`）・名前と数にも読めるホスト（`db.local:5432` と `logger.local:42`）・`.` の無い名前の `//host/…`（`//TODO/fix`）。
- **受入の範囲は、挙げた例と `test-loop-doctor.py` の試料まで。** 例に無い書き方は、見つけても型をその場で足さず、下の「守らない」に書く。

## 終了コード

- `measure`: 0 全部「異常なし」／1 「超過」がある／3 「超過」は無いが「判定できない」がある／2 引数の誤り・報告を書けない・予期しない例外（どのサブコマンドも）
- `draft`: 0 書いた／3 その行は「超過」でない（書かない）／2 読めない・行が無い
- `check`: 0 通った／1 止める（出してはいけないものがある・書きかけの欄が残る）／3 利用者に確かめる（止めるものは無いが、見分けられない形がある）／2 検査できない（名前の一覧が空・読めない）
- `duplicates`: 0 見つからない／3 同じ項目・同じ組の開いた Issue がある（登録しない）／4 閉じた同じ項目か、言葉の近い Issue がある（読んで決める）／2 確かめられない

## 何を守り、何を守らないか

守る:

- 標本が少ない組を「異常なし」と出さない。
- 標本が全部外れた組の行を、黙って消さない。
- 「超過」でない行から下書きを書かない。
- 型と版を混ぜて判定しない（autopilot の停止の割合だけは段をまとめ、組の名前を「全段」と出す）。
- 1 つの周に 2 つの版があれば `混在` に分ける。
- skip の多い run を時間の標本に入れない。
- 期間より前に始まった周を、短い周として数えない。
- 台帳の読めない cruise を、停止の割合の分子にも分母にも入れない。
- 番号の混ざったセッションに出る周を、時間・トークン・停止の標本に入れない。
- autopilot の起動に、次の段の名前を付けない。
- いま走っている起動を、途中で終わった起動に数えない。
- 計測が落ちた対象を「異常なし」とも「超過」とも出さない。
- 名前の一覧が空なら検査を通さない。
- 非公開かもしれないリポジトリの名前を、大文字小文字・全角・区切り（`_`・`-`・`.`・空白・区切り無し）の違いによらず止める。
- 絶対パス・`//example.com/…`・`~/`・`$HOME/`・記録のディレクトリの名前を、日本語の文字の直後でも止める。
  頭の段が英数字と `_.-` だけでない絶対パスは、頭の段に日本語の字（ひらがな `ぁ-ん`・カタカナ `ァ-ヶ`・`ー`・漢字 `一-龥`・`々`・`〇`）があれば確かめ（`/顧客/見積`）、
  無ければ止める（`/@acme/clientx`。この範囲に無い `𠮷`・`ゝ`・`・` だけの段も止める）。
  この 2 つは、行の頭・空白と、`「`・`『`・`（`・`(`・`：`・`:`・`` ` ``・`"`・`'` の直後と、「場所は」のような語の直後だけで見る（「場所が」「場所を」の直後は、どちらも確かめる）。
- 見分けられない形（上の `UNSURE` の種類）だけの下書きは、当たったところと行を出して 3 で終わる。止めるものが 1 つでもあれば 1 で終わり、両方を出す。
  同じところ（確かめるものの全体が、`LEAKS` の当たりの 1 つに収まる）は、「止める」にだけ出す。はみ出すものは両方に出す。
  名前と書きかけの欄は `LEAKS` に無いので、その中にあっても両方に出す（`{{番号は !1 を書く}}`）。
- 文の終わりの全角の `！` を、番号の印の `!` と読まない（「完了！3 倍」）。番号の語の直後（`MR ！45`）だけは確かめる。
- このリポジトリと公開サイトのほかの URL とホスト（名前と数にも読めるホストは確かめる）、ほかのリポジトリの Issue の番号・課題キー、裸の `#N`・`Issue N` を止める。
- 数量（「PR 12 件以上」）・ファイル名の並び（`a.json/b.json`）・このリポジトリの計画ファイルの名前は止めない。
- 上限の後の応答が API エラーだけの周を、「続いた」と数えない。
- セッション ID とメールアドレスを止める。
- 書きかけの欄（`{{…}}`）が残る下書きを通さない。
- 同じ項目・同じ組の印を持つ開いた Issue があれば、番号を出して 3 で終わる。
- `gh` は読み取りの 3 つの形しか呼ばない——Issue を作る口を持たない。
- リポジトリの名前を、報告の行では `repo-N` に伏せる。

守らない:

- cruise の子プロセス（`claude -p`）の、ガード以外の権限の拒否（`collect-guard-rejections.py` はガードの拒否だけを拾う）。
- 「確かめる」に出したものが、漏れかどうか（利用者が見る）。
- 仕様の中身・業務の言葉が下書きに混ざること（機械では見分けられない。利用者が登録の前に読む）。
- 記録が手元に無いリポジトリの名前（一覧は手元の記録の cwd とリポジトリの origin、cwd の読めない記録はディレクトリ名から作る）。
  頭の段に日本語の字か記号のあるパスのうち、語の直後で「場所は」「場所が」「場所を」のような場所を表す語と助詞の後でないもの（`資料は/顧客/見積`・`記録/@acme/app`）と、
  上の「守る」に挙げた字のほかの記号の直後のもの（`資料、/顧客/見積`・`→/顧客/見積`・`[/顧客/見積]`・`【/顧客/見積】`・`“/顧客/見積”`・`**/顧客/見積**`）・
  番号の語の言い換えと、括弧の中で番号に語が続く形（`Issue（45・46）`）・ポートと scp の形のホストのうち、末尾が `HOST`・`INNER`・`WORDY` に無いもの・1 語の scp の形（`gitserver:grp/proj`）・1 語のホストのうち、4〜5 桁のポートと `/` の後に英字か `_` が続く形でないもの（`gitserver:8080`・`gitserver:443/x`・`gitserver:8080/顧客`・`db:5432/1x`）・2 段で末尾が `WORDY` のもの（`example.io:8443`）・
  `docs/plans/issue-N.md` が、このリポジトリでなく同じ置き方をするほかのリポジトリを指すこと・数量の形をした番号（「Issue 45 件の話」）・
  1 つの部分だけのパス（`/clientx`）・相対パス（`Projects/clientx/app`）・
  リポジトリの中のディレクトリの名前（`spec/formal` のような一般の語が多く、止めると下書きが通らない）と、略した名前・言い換えた名前。3 文字未満の名前と、`GENERIC` の語だけの名前（一覧から外したものは `check` が出す）。
- 言い換えただけの重複（`duplicates` は印と検索語で見る）。
- 記録の置き場所と形がハーネスの版で変わること（標本が減り、「判定できない」に倒れる）。
- `LOOKBACK_DAYS` より前に最後の記録があるセッションから続いた周（前半が見えず、短く出る）。
- `ACTIVE_HOURS` より長く止めてから続ける周（途中までで数える）。
- しきい値が今も妥当か（測った時点の分布で決めた。根拠の欄に期間を書く）。
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as futures
import datetime as dt
import importlib.util
import json
import math
import os
import re
import statistics
import subprocess
import sys
import traceback
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = "hdknr/claude-code-setup"  # 登録先。CI の対象もここ
WORKFLOW = "plugins.yml"
MIN_SAMPLES = 5
LOOKBACK_DAYS = 14
JOB_SAMPLE = 60
ACTIVE_HOURS = 24
RUNNING_MINUTES = 60
RUN_LIMIT = 1000  # `gh run list` が 1 回で返す上限
WORKERS = 8
TARGETS = ("cruise", "autopilot", "ci")
OK, OVER, UNKNOWN = "異常なし", "超過", "判定できない"
DONE_STATES = ("merged", "merged_unverified")
HELD_STATES = ("blocked", "await")
GOING_STATES = ("impl", "gate", "pr")
CRUISE, SINGLE = "cruise", "単独の周"
MIXED = "混在"
NO_STAGE = "段なし"

# しきい値の決まり: 既存の目標があればそれを使う。無ければ、2026-12-28 に測った分布の代表の値の 1.5 倍（端数は丸めた）。
# **見るのは「測った時点からの悪化」で、測った時点の値が良いとは言っていない。**
_CRUISE = "2026-11-14〜12-28 の版 2 の中央値（標本は、時間とトークンが cruise 17・単独の周 35、拒否が 26・40）"
_LAUNCH = "2026-12-01〜12-28 の起動 170 回の、始めの段ごとの中央値（標本 12〜28、段なしは 6）"
_CI = "2026-11-16〜12-13 の PR の run 478 本"
# 項目 → 名前・単位・しきい値（数か、組の型ごとの辞書）・根拠・重複を探す語。**しきい値はここにだけ書く**
THRESHOLDS: dict[str, dict] = {
    "cruise.minutes": {"name": "周の所要時間（人間待ちを除く。cruise は済んだ Issue 1 件あたり）", "unit": "分",
                       "limit": {CRUISE: 80, SINGLE: 135}, "basis": f"{_CRUISE}。cruise 53.1 分・単独の周 89.0 分の 1.5 倍",
                       "search": ["cruise 所要時間", "dev-loop 経過時間"]},
    "cruise.tokens": {"name": "周の加重トークン（cruise は済んだ Issue 1 件あたり）", "unit": "M",
                      "limit": {CRUISE: 20, SINGLE: 12.5}, "basis": f"{_CRUISE}。cruise 13.4M・単独の周 8.3Mの 1.5 倍",
                      "search": ["cruise トークン", "dev-loop トークン"]},
    "cruise.stops": {"name": "止まったまま終わった周の割合", "unit": "%", "limit": 10,
                     "basis": "2026-11-14〜12-28 の実測は組ごとに 0〜5.6%。10 周に 1 周を超えたら見る（測った値が 0 に近く、1.5 倍では 1 周で超えるため）",
                     "search": ["cruise 止まる", "cruise 使用量の上限"]},
    "cruise.denials": {"name": "worktree のガードの拒否（100 リクエストあたり）", "unit": "回",
                       "limit": {CRUISE: 1, SINGLE: 7}, "basis": f"{_CRUISE}。cruise 0 回・単独の周 4.8 回。単独の周は 1.5 倍、cruise は 0 なので 1 回",
                       "search": ["ガード 拒否", "worktree 拒否"]},
    "autopilot.minutes": {"name": "起動 1 回の所要時間", "unit": "分",
                          "limit": {"planner": 3.5, "round1": 49, "fix1": 6, "round2": 56, "narrow": 22, "judge": 6.5,
                                    "commit": 1.6, NO_STAGE: 0.7},
                          "basis": f"{_LAUNCH}の 1.5 倍", "search": ["autopilot 時間"]},
    "autopilot.tokens": {"name": "起動 1 回の加重トークン", "unit": "M",
                         "limit": {"planner": 0.84, "round1": 5.7, "fix1": 1.1, "round2": 6, "narrow": 2.7, "judge": 1.2,
                                   "commit": 0.29, NO_STAGE: 0.14},
                         "basis": f"{_LAUNCH}の 1.5 倍", "search": ["autopilot トークン"]},
    "autopilot.stops": {"name": "使用量の上限のほかで途中で終わった起動の割合", "unit": "%", "limit": 10,
                        "basis": "2026-12-01〜12-28 の実測は 170 回のうち 3 回。10 回に 1 回を超えたら見る",
                        "search": ["autopilot 止まる", "autopilot エラー"]},
    "autopilot.denials": {"name": "起動 1 回の権限の拒否", "unit": "回",
                          "limit": {"planner": 7.5, "round1": 46, "fix1": 7.5, "round2": 40, "narrow": 21, "judge": 7.5,
                                    "commit": 4.5, NO_STAGE: 5},
                          "basis": f"{_LAUNCH}の 1.5 倍", "search": ["autopilot 権限 拒否"]},
    "autopilot.judges": {"name": "判定役の起動 1 回の所要時間", "unit": "分",
                         "limit": {"formal-checker": 20, "red-team": 5.3, "domain-checker": 5.2},
                         "basis": "2026-12-01〜12-28 の、最後まで終わった起動の判定役の、役ごとの中央値（13.4・3.5・3.5 分。標本 49〜63）の 1.5 倍",
                         "search": ["判定役 時間", "Formal Checker 時間"]},
    "ci.wall": {"name": "PR の CI の壁時計時間の中央値", "unit": "分", "limit": 10,
                "basis": f"https://github.com/{REPO}/issues/929 の目標（10 分以内）", "search": ["CI plugins.yml 時間"]},
    "ci.slowest-job": {"name": "律速のジョブの実行時間の中央値", "unit": "分", "limit": 10,
                       "basis": f"https://github.com/{REPO}/issues/929 の目標（全体で 10 分以内）を 1 つのジョブが使い切る線",
                       "search": ["CI 律速 ジョブ"]},
    "ci.wait": {"name": "最後に終わったジョブの待ち時間の p90", "unit": "分", "limit": 2,
                "basis": "2026-12-14〜12-26 の PR の run 58 本の p90（1.2 分）の 1.5 倍", "search": ["CI ジョブ 待ち"]},
    "ci.failures": {"name": "失敗で終わった PR の run の割合", "unit": "%", "limit": 5.5,
                    "basis": f"{_CI}（3.6%）の 1.5 倍", "search": ["CI 失敗 不安定"]},
    "ci.reruns": {"name": "再実行された PR の run の割合", "unit": "%", "limit": 2.2,
                  "basis": f"{_CI}（1.5%）の 1.5 倍", "search": ["CI 再実行"]},
    "ci.trend": {"name": "壁時計時間の伸び（期間の後半 ÷ 前半）", "unit": "倍", "limit": 1.5,
                 "basis": "前半からの悪化を見る線として 1.5 倍（ほかの項目と同じ倍率）", "search": ["CI 伸びた 時間"]},
}


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def tools():
    """既存の計測のスクリプト。数え方を写さずに、関数を借りる。"""
    return (_load("ld_token_metrics", HERE / "token-metrics.py"),
            _load("ld_guard", HERE / "collect-guard-rejections.py"),
            _load("ld_limits", HERE / "count-usage-limit-resumes.py"))


# --- 判定 ---

def version_key(versions) -> str:
    keys = set()
    for v in versions:
        parts = v.split(".")
        keys.add(".".join(parts[:2]) if parts[0] == "0" else parts[0])
    if not keys:
        return "版不明"
    return keys.pop() if len(keys) == 1 else MIXED


def limit_of(item: str, kind: str):
    limit = THRESHOLDS[item]["limit"]
    return limit.get(kind) if isinstance(limit, dict) else limit


def verdict(value, n: int, limit) -> str:
    if value is None or limit is None or n < MIN_SAMPLES:
        return UNKNOWN
    return OVER if value > limit else OK


def row(item: str, kind: str, version: str, value, n: int, since: str, until: str, note: str = "") -> dict:
    limit = limit_of(item, kind)
    return {"item": item, "kind": kind, "version": version, "value": value, "n": n, "limit": limit,
            "since": since, "until": until, "note": note, "verdict": verdict(value, n, limit)}


def grouped(item: str, samples, since: str, until: str, stat, seen=()) -> list[dict]:
    """`samples` は `(型, 版, 値)`。組ごとに 1 行。`seen` は記録にあった組で、標本が残らなくても 0 の行を出す。"""
    groups = collections.defaultdict(list, {pair: [] for pair in seen})
    for kind, version, value in samples:
        groups[(kind, version)].append(value)
    if not groups:
        return [row(item, "–", "–", None, 0, since, until, "標本が無い")]
    return [row(item, k, v, stat(values) if values else None, len(values), since, until) for (k, v), values in sorted(groups.items())]


def share(values) -> float:
    return 100 * sum(1 for v in values if v) / len(values)


def p90(values) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.9 * len(ordered)) - 1)]


# --- リポジトリの場所 ---

def main_tree(cwd: str) -> Path:
    """記録の cwd から、メインの作業ツリーの場所を推す。無くなった場所は cwd のまま。"""
    base = Path(cwd.split("/.claude/worktrees/", 1)[0])
    for p in (base, *base.parents):
        if (p / ".git").exists():
            return p
    return base


def first_cwd(folder: Path) -> str | None:
    for path in sorted(folder.glob("*.jsonl")):
        try:
            with path.open(encoding="utf-8", errors="replace") as handle:
                for number, line in enumerate(handle):
                    if number > 200:
                        break
                    if '"cwd"' not in line:
                        continue
                    try:
                        cwd = json.loads(line).get("cwd")
                    except (ValueError, AttributeError):
                        continue
                    if isinstance(cwd, str) and cwd:
                        return cwd
        except OSError:
            continue
    return None


# --- cruise ---

SKILL_BASE = "Base directory for this skill:"
SKILL_NAME = re.compile(r"/skills/([\w-]+)/?\s")
SKILL_VERSION = re.compile(r"skill-version: (\d+\.\d+\.\d+)")


def skill_uses(tm, path: Path):
    """親の記録 1 本から、読み込まれたスキルの (名前, 版) と cwd を取る。"""
    found, cwd = [], None
    try:
        handle = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return found, cwd
    with handle:
        for line in handle:
            if SKILL_BASE not in line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict) or record.get("type") != "user":
                continue
            message = record.get("message")
            for text in tm.user_texts(message if isinstance(message, dict) else {}):
                if not text.lstrip().startswith(SKILL_BASE):
                    continue
                name, version = SKILL_NAME.search(text), SKILL_VERSION.search(text)
                if name:
                    found.append((name.group(1), version.group(1) if version else None))
                    cwd = cwd or record.get("cwd")
    return found, cwd


def halted(stop: dict, limits) -> bool:
    """上限で止まったまま続かなかったか。上限が解けた後（か、解ける前に人間が動かした後）の応答で決める。"""
    starts = [t for t in (limits.reset_of(stop), stop["resumer_ts"]) if t]
    after = [real for at, real in stop["replies"] if at and starts and at >= min(starts)]
    if after:  # API エラーだけなら、続いていない。窓を閉じた後（外した自動継続の後）に本物の応答があれば、続いた
        return not any(after) and not stop["later"]
    return stop["fate"] in (limits.FATE_NONE, limits.FATE_CANCELLED)


def scan_shard(projects: str, folders: list[str], since: str, until: str) -> list[dict]:
    """リポジトリの組 1 つ分の周を返す（子プロセスで走る）。"""
    tm, guard, limits = tools()
    root, names = Path(projects), set(folders)
    oldest = (dt.datetime.fromisoformat(since).replace(tzinfo=dt.timezone.utc)
              - dt.timedelta(days=LOOKBACK_DAYS)).timestamp()

    def keep(path: Path) -> bool:
        if path.relative_to(root).parts[0] not in names:
            return False
        try:
            return path.stat().st_mtime >= oldest
        except OSError:
            return False

    events, issues = {}, {}
    records, loops, _, _ = tm.scan(root, True, events, issues, keep=keep)
    sessions = {}
    for name in sorted(names):
        for path in sorted((root / name).glob("*.jsonl")):
            if keep(path):
                key = tm.session_of(path, root, True)[:2]
                uses, cwd = skill_uses(tm, path)
                sessions[key] = (uses, cwd)
    units, mixed, lost = {}, set(), []
    for key in loops:
        number = issues.get(key)
        several = tm.mixed_numbers(number) or ()
        mixed.update((key[0], n) for n in several)
        if not number or several or not events.get(key):
            lost.append((key, several))
            continue
        unit = units.setdefault((key[0], number), {"sessions": []})
        unit["sessions"].append(key)
    owner = {key: unit for unit, body in units.items() for key in body["sessions"]}

    weighted, requests = collections.Counter(), collections.Counter()
    for record in records:
        unit = owner.get((record.repo, record.session))
        if unit:
            weighted[unit] += record.weighted
            requests[unit] += 1
    refused, seen = collections.Counter(), set()
    for event in guard.collect(root, keep=keep)[0]:
        if event["uuid"] in seen:
            continue
        seen.add(event["uuid"])
        unit = owner.get(tm.session_of(Path(event["file"]), root, True)[:2])
        if unit:
            refused[unit] += 1
    stuck = {}
    for stop in limits.collect(root, keep=keep)[0]:
        stuck[stop["session"]] = halted(stop, limits)

    out = []
    for key, several in lost:  # 周にならなかったセッション。同じ番号の周があるものは、その周の側で数える
        day = min((e[0] for e in events.get(key) or ()), default="")[:10]
        if since <= day <= until and not any((key[0], n) in units for n in several):
            out.append({"lost": "番号の混ざったセッション" if several else "番号の取れないセッション", "repo": key[0], "sessions": [key[1]]})
    active = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=ACTIVE_HOURS)).isoformat()
    for unit, body in units.items():
        spans = [(min(e[0] for e in events[k]), max(e[0] for e in events[k]), k) for k in body["sessions"]]
        first, last = min(s[0] for s in spans), max(s[1] for s in spans)
        if first[:10] < since or first[:10] > until:
            continue
        busy = sum(v for k in body["sessions"] for c, v in tm.partition(events[k]).items() if c != "human")
        used = [u for k in body["sessions"] for u in sessions.get(k, ([], None))[0] if u[0] in ("cruise", "dev-loop")]
        cwd = next((sessions[k][1] for k in body["sessions"] if k in sessions and sessions[k][1]), None)
        out.append({
            "repo": unit[0], "issue": unit[1], "first": first, "cwd": cwd,
            "kind": CRUISE if any(u[0] == "cruise" for u in used) else SINGLE,
            "version": version_key({u[1] for u in used if u[1]}),
            "minutes": min(busy, tm._seconds(first, last)) / 60,
            "tokens": weighted[unit] / 1e6, "requests": requests[unit], "refused": refused[unit],
            "mixed": unit in mixed, "active": last[:19] > active[:19],
            "stuck": bool(stuck.get(max(spans, key=lambda s: s[1])[2][1])),
            "sessions": [k[1] for k in body["sessions"]],
        })
    return out


def shards(projects: Path, repo: str | None, since: str) -> list[list[str]]:
    """リポジトリ（worktree を寄せた名前）を割らずに、記録の大きさがそろうように分ける。"""
    marker = "--claude-worktrees-"
    sizes, members = collections.Counter(), collections.defaultdict(list)
    oldest = (dt.datetime.fromisoformat(since) - dt.timedelta(days=LOOKBACK_DAYS)).timestamp()
    for folder in projects.iterdir():
        if not folder.is_dir() or (repo and repo not in folder.name):
            continue
        base = folder.name.split(marker, 1)[0]
        members[base].append(folder.name)
        for path in folder.rglob("*.jsonl"):
            try:
                stat = path.stat()
            except OSError:
                continue
            if stat.st_mtime >= oldest:
                sizes[base] += stat.st_size
    bins = [[0, []] for _ in range(WORKERS)]
    for base, size in sizes.most_common():
        smallest = min(bins, key=lambda b: b[0])
        smallest[0] += size
        smallest[1].extend(members[base])
    return [names for _, names in bins if names]


def ledger_of(unit: dict) -> dict | None:
    if not unit["cwd"]:
        return None
    path = main_tree(unit["cwd"]) / ".claude" / "plans" / f"cruise-issue-{unit['issue']}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("issues"), list) else None


def cruise_rows(units: list[dict], since: str, until: str) -> list[dict]:
    minutes, tokens, stops, refusals, out = [], [], [], [], collections.Counter()
    for u in units:
        if "lost" in u:
            out["–", f"周にならなかった{u['lost']}"] += 1
            continue
        if u["active"]:
            out[u["kind"], f"{ACTIVE_HOURS} 時間以内に動いた周"] += 1
            continue
        key = (u["kind"], u["version"])
        done, held = 1, False
        if u["kind"] == CRUISE:
            ledger = ledger_of(u)
            states = [i.get("state") for i in ledger["issues"] if isinstance(i, dict)] if ledger else []
            going = any(s in GOING_STATES for s in states)
            done = 0 if going else sum(s in DONE_STATES for s in states)
            held = going or any(s in HELD_STATES for s in states)
            out[CRUISE, "済んだ件数が 0 の cruise"] += bool(ledger) and not going and not done
            out[CRUISE, "進行中の行が残る cruise"] += going
            out[CRUISE, "台帳が読めない cruise"] += ledger is None
        if u["requests"]:
            refusals.append((*key, 100 * u["refused"] / u["requests"]))
        if u["mixed"]:
            out[u["kind"], "番号の混ざったセッションを持つ周"] += 1
            continue
        if done:
            minutes.append((*key, u["minutes"] / done))
            if u["requests"]:
                tokens.append((*key, u["tokens"] / done))
        if u["kind"] == SINGLE or ledger:
            stops.append((*key, u["stuck"] or held))
    seen = {(u["kind"], u["version"]) for u in units if "lost" not in u}
    rows = (grouped("cruise.minutes", minutes, since, until, statistics.median, seen)
            + grouped("cruise.tokens", tokens, since, until, statistics.median, seen)
            + grouped("cruise.stops", stops, since, until, share, seen)
            + grouped("cruise.denials", refusals, since, until, statistics.median, seen))
    for r in rows:
        found = [f"{why} {n} 件" for (kind, why), n in sorted(out.items()) if n and (kind == "–" or r["kind"] in (kind, "–"))]
        if found:
            r["note"] = "・".join(filter(None, [r["note"], "外したもの（全部の版で）: " + "、".join(found)]))
    return rows


def measure_cruise(projects: Path, repo: str | None, since: str, until: str):
    parts = shards(projects, repo, since)
    units = []
    if parts:
        with futures.ProcessPoolExecutor(max_workers=min(WORKERS, os.cpu_count() or 1)) as pool:
            for found in pool.map(scan_shard, *zip(*((str(projects), p, since, until) for p in parts))):
                units += found
    return cruise_rows(units, since, until), units


# --- autopilot ---

# 始めの `status`・`show` は `周=N 段=X`、段を済ませた後の `progress` は `cycle=N stage=X`（次の段）
STAGE = re.compile(r"phase=\S+ 周=\d+ 段=(\w+|-)")
SPEC_VERSION = re.compile(r"/spec-loop/(\d+\.\d+\.\d+)/")
SESSION = re.compile(r'"session_id": ?"([^"]+)"')
STARTED = re.compile(r"-(\d{4})(\d\d)(\d\d)T\d{6}Z\.out$")


def read_launch(path: Path, weights: dict) -> dict | None:
    """起動 1 回の出力（stream-json）から、段・版・時間・トークン・拒否・終わり方を取る。"""
    stage = version = result = session = None
    denied = duration = 0
    ended = False  # 最後の行が結果か。途中のターンの結果の後に続きがあれば、まだ走っているかもしれない
    try:
        handle = path.open(encoding="utf-8", errors="replace")
        age = dt.datetime.now().timestamp() - path.stat().st_mtime
    except OSError:
        return None
    with handle:
        for line in handle:
            ended = ended and not line.strip()
            if stage is None and (m := STAGE.search(line)):
                stage = m.group(1)
            if version is None and (m := SPEC_VERSION.search(line)):
                version = m.group(1)
            if session is None and (m := SESSION.search(line)):  # 結果の行が無い起動でも、判定役の記録を引けるように
                session = m.group(1)
            if '"permission_denied"' not in line and '"result"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue
            if entry.get("type") == "system" and entry.get("subtype") == "permission_denied":
                denied += 1
            elif entry.get("type") == "result":
                result, ended = entry, True
                duration += entry.get("duration_ms") or 0
    names = {"inputTokens": "input_tokens", "cacheCreationInputTokens": "cache_creation_input_tokens",
             "cacheReadInputTokens": "cache_read_input_tokens", "outputTokens": "output_tokens"}
    usage = (result or {}).get("modelUsage")
    tokens = None
    if isinstance(usage, dict) and usage:
        tokens = sum(weights[names[k]] * (m.get(k) or 0) for m in usage.values() if isinstance(m, dict) for k in names) / 1e6
    limited = (result or {}).get("api_error_status") == 429
    return {"stage": NO_STAGE if stage in (None, "-") else stage, "version": version_key({version} if version else set()),
            "minutes": duration / 60000 if duration else None, "tokens": tokens,
            "denied": denied, "limited": limited, "running": not ended and age < RUNNING_MINUTES * 60,
            "broken": result is None or (bool(result.get("is_error")) and not limited), "session": session}


def judge_runs(projects: Path, session: str, judges) -> list[tuple[str | None, float | None]]:
    """起動 1 回の判定役の (役, 分)。役は `agent-*.meta.json` の `agentType` から取る。読めなければ役も分も None、時間の記録だけ読めなければ分が None。"""
    out = []
    for folder in sorted(projects.glob(f"*/{session}/subagents")):
        for name in sorted({p.name.split(".")[0] for p in (*folder.glob("*.meta.json"), *folder.glob("agent-*.jsonl"))}):
            try:
                kind = json.loads((folder / f"{name}.meta.json").read_text(encoding="utf-8")).get("agentType")
            except (OSError, ValueError, AttributeError):
                kind = None
            if not isinstance(kind, str):
                out.append((None, None))  # 判定役かどうかも分からない
                continue
            if not kind.startswith("spec-loop:"):
                continue
            try:
                minutes = judges.usage_of(folder / f"{name}.jsonl")["seconds"] / 60 or None  # 時刻が 1 つも読めなければ 0 になる
            except (OSError, ValueError, judges.Bad):
                minutes = None
            out.append((kind.split(":", 1)[1], minutes))
    return out


def measure_autopilot(projects: Path, repo: str | None, since: str, until: str):
    tm = tools()[0]
    judges = _load("ld_judge_runs", HERE.parent / "plugins" / "spec-loop" / "scripts" / "judge-runs.py")
    trees = {main_tree(c) for f in projects.iterdir() if f.is_dir() and (not repo or repo in f.name)
             for c in [first_cwd(f)] if c}
    launches = []
    for tree in sorted(trees):
        for path in sorted((tree / ".claude" / "plans").glob("spec-autopilot-v*-loop/*.out")):
            m = STARTED.search(path.name)
            if m and since <= "-".join(m.groups()) <= until:
                launches.append(path)
    with futures.ThreadPoolExecutor(WORKERS) as pool:
        found = [(p, r) for p, r in zip(launches, pool.map(lambda p: read_launch(p, tm.WEIGHTS), launches))]
    runs = [{**r, "path": str(p)} for p, r in found if r and not r["running"]]
    out = {"読めない起動": sum(r is None for _, r in found), "いま走っている起動": sum(bool(r and r["running"]) for _, r in found)}
    key = lambda r: (r["stage"], r["version"])  # noqa: E731
    # 上限で途中で切れた起動は、短く出るので時間とトークンの標本に入れない
    whole = [r for r in runs if not r["limited"] and not r["broken"]]
    seen = {key(r) for r in runs}
    judged, roles, lost = [], set(), collections.Counter()
    for r in runs:
        for role, minutes in judge_runs(projects, r["session"], judges) if r["session"] else ():
            if role is None:
                lost["役の読めないサブエージェント"] += 1
                continue
            roles.add((role, r["version"]))
            if r["limited"] or r["broken"]:
                lost["途中で切れた起動の判定役"] += 1
            elif minutes is None:
                lost["記録の読めない判定役"] += 1
            else:
                judged.append((role, r["version"], minutes))
    rows = (grouped("autopilot.minutes", [(*key(r), r["minutes"]) for r in whole if r["minutes"] is not None],
                    since, until, statistics.median, seen)
            + grouped("autopilot.tokens", [(*key(r), r["tokens"]) for r in whole if r["tokens"] is not None],
                      since, until, statistics.median, seen)
            + grouped("autopilot.stops", [("全段", r["version"], r["broken"]) for r in runs], since, until, share)
            + grouped("autopilot.denials", [(*key(r), r["denied"]) for r in whole], since, until, statistics.median, seen)
            + grouped("autopilot.judges", judged, since, until, statistics.median, roles))
    for r in rows:
        found = {**out, **lost} if r["item"] == "autopilot.judges" else out
        note = "、".join(f"{why} {n} 件" for why, n in found.items() if n)
        if note:
            r["note"] = "・".join(filter(None, [r["note"], f"外したもの（全部の段と版で）: {note}"]))
    return rows, runs


# --- ci ---

class GhFailed(Exception):
    pass


# **呼んでよい形はこの 3 つだけ**——Issue を作る口を持たない（A7）。
GH_READS = (("run", "list"), ("issue", "list"), ("api", f"repos/{REPO}/actions/runs/"))


def gh(*args: str) -> str:
    """`gh` の読み取りだけを通す。"""
    allowed = any(args[0] == a and (args[1] == b or (a == "api" and args[1].startswith(b) and len(args) == 2))
                  for a, b in GH_READS)
    if not allowed:
        raise GhFailed(f"読み取りでない gh の呼び出し: {args[:2]}")
    try:
        proc = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GhFailed(str(error)) from error
    if proc.returncode != 0:
        raise GhFailed(proc.stderr.strip()[:300])
    return proc.stdout


def at(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def spread(items: list, count: int) -> list:
    if len(items) <= count:
        return items
    return [items[i * len(items) // count] for i in range(count)]


def read_run(run: dict, jobs: list[dict]) -> dict:
    """run 1 本の壁時計時間・律速のジョブ・ジョブごとの実行の秒。"""
    skipped = sum(j.get("conclusion") == "skipped" for j in jobs)
    ran = [j for j in jobs if j.get("conclusion") not in ("skipped", None) and j.get("completed_at") and j.get("started_at")]
    if not ran:
        return {"light": True}
    last = max(ran, key=lambda j: j["completed_at"])
    return {"light": skipped * 2 > len(jobs), "day": run["createdAt"][:10],
            "wall": (at(last["completed_at"]) - at(run["startedAt"])).total_seconds(),
            "last": last["name"], "wait": (at(last["started_at"]) - at(last["created_at"])).total_seconds(),
            "jobs": {j["name"]: (at(j["completed_at"]) - at(j["started_at"])).total_seconds() for j in ran}}


def ci_rows(runs: list[dict], read: list[dict], since: str, until: str) -> list[dict]:
    ended = [r for r in runs if r["conclusion"] not in ("cancelled", "skipped", "", None)]
    full = [r for r in read if not r["light"]]
    light = len(read) - len(full)
    note = f"skip の多い run {light} 本を除いた" if light else ""
    one = lambda item, value, n, kind="PR の run", more=note: row(item, kind, "–", value, n, since, until, more)  # noqa: E731
    rows = [one("ci.wall", statistics.median(r["wall"] for r in full) / 60 if full else None, len(full))]
    if full:
        name, count = collections.Counter(r["last"] for r in full).most_common(1)[0]
        times = [r["jobs"][name] for r in full if name in r["jobs"]]
        rows.append(one("ci.slowest-job", statistics.median(times) / 60, len(times), name,
                        f"{len(full)} 本のうち {count} 本で最後に終わった"))
    else:
        rows.append(one("ci.slowest-job", None, 0))
    rows.append(one("ci.wait", p90([r["wait"] for r in full]) / 60 if full else None, len(full)))
    rows.append(one("ci.failures", share([r["conclusion"] != "success" for r in ended]) if ended else None, len(ended), more=""))
    rows.append(one("ci.reruns", share([r["attempt"] > 1 for r in ended]) if ended else None, len(ended), more=""))
    # 推移: 期間を半分に割り、後半の中央値 ÷ 前半の中央値
    middle = at(since + "T00:00:00Z") + (at(until + "T00:00:00Z") + dt.timedelta(days=1) - at(since + "T00:00:00Z")) / 2
    halves = [[r["wall"] for r in full if (at(r["day"] + "T00:00:00Z") >= middle) is late] for late in (False, True)]
    ratio = statistics.median(halves[1]) / statistics.median(halves[0]) if all(halves) else None
    rows.append(one("ci.trend", ratio, min(map(len, halves)),
                    more="前半 {}・後半 {} 本".format(*map(len, halves))))
    return rows


CI_ITEMS = ("ci.wall", "ci.slowest-job", "ci.wait", "ci.failures", "ci.reruns", "ci.trend")


def list_runs(since: str, until: str) -> list[dict]:
    """PR の run の一覧。上限で切れたら期間を割って取り直す——古い側が黙って落ちるため。"""
    runs = json.loads(gh("run", "list", "--repo", REPO, "--workflow", WORKFLOW, "--event", "pull_request",
                         "--created", f"{since}..{until}", "--limit", str(RUN_LIMIT),
                         "--json", "databaseId,attempt,conclusion,createdAt,startedAt"))
    if len(runs) < RUN_LIMIT:
        return runs
    first, last = dt.date.fromisoformat(since), dt.date.fromisoformat(until)
    if first == last:
        raise GhFailed(f"{since} の run が {RUN_LIMIT} 本を超え、全部は取れない")
    middle = first + (last - first) // 2
    return list_runs(since, middle.isoformat()) + list_runs((middle + dt.timedelta(days=1)).isoformat(), until)


def measure_ci(since: str, until: str):
    try:
        runs = list_runs(since, until)
        good = sorted((r for r in runs if r["conclusion"] == "success" and r["attempt"] == 1), key=lambda r: r["createdAt"])
        chosen = spread(good, JOB_SAMPLE)

        def jobs(run):
            return json.loads(gh("api", f"repos/{REPO}/actions/runs/{run['databaseId']}/jobs?per_page=100"))["jobs"]

        with futures.ThreadPoolExecutor(WORKERS) as pool:
            read = [read_run(r, j) for r, j in zip(chosen, pool.map(jobs, chosen))]
    except (GhFailed, ValueError, KeyError) as error:
        return [row(i, "–", "–", None, 0, since, until, f"GitHub から読めない: {error}") for i in CI_ITEMS], []
    return ci_rows(runs, read, since, until), read


# --- 報告 ---

def shown(value) -> str:
    return "–" if value is None else f"{value:.2f}"


def render(rows: list[dict], since: str, until: str) -> str:
    """「判定できない」組は項目ごとに 1 行へ畳む。番号は報告の JSON の並び（`draft` に渡す）。"""
    lines = [f"期間: {since} 〜 {until}（UTC）", "",
             "| 番号 | 項目 | 組 | 版 | 判定 | 値 | しきい値 | 標本 | 注 |", "| --- " * 9 + "|"]
    folded = collections.OrderedDict()
    for number, r in sorted(enumerate(rows), key=lambda pair: pair[1]["verdict"] != OVER):  # 超過を先に
        spec = THRESHOLDS[r["item"]]
        if r["verdict"] == UNKNOWN:
            folded.setdefault(r["item"], []).append(r)
            continue
        lines.append(f"| {number} | {spec['name']} | {r['kind']} | {r['version']} | {r['verdict']} | {shown(r['value'])} {spec['unit']} "
                     f"| {r['limit']} | {r['n']} | {r['note']} |")
    for item, group in folded.items():
        sizes = [r["n"] for r in group]
        notes = "・".join(sorted({r["note"] for r in group if r["note"]}))
        values = [r["value"] for r in group if r["value"] is not None]
        value = f"{shown(min(values))}〜{shown(max(values))} {THRESHOLDS[item]['unit']}" if values else "–"
        lines.append(f"| – | {THRESHOLDS[item]['name']} | {len(group)} 組 | – | {UNKNOWN} | {value} | – "
                     f"| {min(sizes)}〜{max(sizes)} | {notes} |")
    return "\n".join(lines) + "\n"


def aliases(names) -> dict[str, str]:
    return {name: f"repo-{i}" for i, name in enumerate(sorted(set(names)), 1)}


def cmd_measure(args) -> int:
    today = dt.datetime.now(dt.timezone.utc).date()
    until = args.until or today.isoformat()
    try:
        end = dt.date.fromisoformat(until)
        since = args.since or (end - dt.timedelta(days=30)).isoformat()
        if dt.date.fromisoformat(since) > end:
            raise ValueError("--since が --until より後")
        # 後の比較は文字列の順なので、`20261205` のような書き方をそろえる
        since, until = dt.date.fromisoformat(since).isoformat(), end.isoformat()
    except ValueError as error:
        print(f"期間が読めない: {error}", file=sys.stderr)
        return 2
    if args.report:  # 途中で落ちたとき、前回の報告から下書きを作らせない
        try:
            args.report.unlink(missing_ok=True)
        except OSError as error:
            print(f"前の報告を消せない: {error}", file=sys.stderr)
            return 2
    projects = args.projects
    wanted = [args.target] if args.target else list(TARGETS)
    rows, sources = [], {}

    def unknown(target, why):
        return [row(i, "–", "–", None, 0, since, until, why) for i in THRESHOLDS if i.startswith(target + ".")], []

    def one(target):
        try:
            if target == "ci":
                return measure_ci(since, until)
            if not projects.is_dir():
                return unknown(target, "記録の置き場所が無い")
            return (measure_cruise if target == "cruise" else measure_autopilot)(projects, args.repo, since, until)
        except Exception as error:  # noqa: BLE001 — 1 つの対象が落ちても、ほかの対象は出す
            traceback.print_exc()
            return unknown(target, f"計測が落ちた: {type(error).__name__}")

    with futures.ThreadPoolExecutor(len(wanted)) as pool:  # 3 つの対象は材料が別なので同時に測る
        for target, (found, detail) in zip(wanted, pool.map(one, wanted)):
            rows += found
            sources[target] = detail
    masked = aliases(u["repo"] for u in sources.get("cruise", []) if "lost" not in u)
    print(render(rows, since, until), end="")
    if masked:
        counts = collections.Counter((masked[u["repo"]], u["kind"]) for u in sources["cruise"] if "lost" not in u)
        print("\n周の内訳: " + "・".join(f"{r} {k} {n}" for (r, k), n in sorted(counts.items())))
    if args.report:
        try:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(
                {"since": since, "until": until, "rows": rows,
                 "local_only": {"note": "手元の調査用。下書きに写さない", "sources": sources}},
                ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError as error:
            print(f"報告を書けない: {error}", file=sys.stderr)
            return 2
        print(f"報告: {args.report}")
    kinds = {r["verdict"] for r in rows}
    return 1 if OVER in kinds else 3 if UNKNOWN in kinds else 0


# --- 下書き ---

MARK = "<!-- loop-doctor: {} / {} -->"  # 項目と組（版は入れない——版が進んでも同じ問題）
MARK_RE = re.compile(r"<!-- loop-doctor: ([a-z.-]+) / (.+?) -->")
BLANK = re.compile(r"\{\{.*?\}\}", re.S)


def draft_text(r: dict) -> str:
    spec = THRESHOLDS[r["item"]]
    group = "" if r["kind"] == "–" else f"（{r['kind']}{'' if r['version'] == '–' else '・版 ' + r['version']}）"
    return f"""# {spec['name']}がしきい値を超えている{group}

{MARK.format(r['item'], r['kind'])}

## 観測したこと

`loop-doctor` の計測（{r['since']} 〜 {r['until']}、UTC）。

| 項目 | 値 | しきい値 | 標本 |
| --- | --- | --- | --- |
| {spec['name']}{group} | {shown(r['value'])} {spec['unit']} | {r['limit']} {spec['unit']} | {r['n']} |

しきい値の根拠: {spec['basis']}
{'補足: ' + r['note'] if r['note'] else ''}

## 原因

{{{{調べて分かったこと。確かめていないことは「確かめていない」と書く}}}}

## 直す案

{{{{案と、効いたかを確かめる方法}}}}
"""


def cmd_draft(args) -> int:
    try:
        rows = json.loads(args.report.read_text(encoding="utf-8"))["rows"]
        if args.number < 0:
            raise IndexError(args.number)
        chosen = rows[args.number]
        text = draft_text(chosen) if chosen["verdict"] == OVER else None
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        print(f"報告の行が読めない: {error!r}", file=sys.stderr)
        return 2
    if text is None:
        print(f"この行は「{chosen['verdict']}」なので、下書きを作らない")
        return 3
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    except OSError as error:
        print(f"下書きを書けない: {error}", file=sys.stderr)
        return 2
    print(f"下書き: {args.out}")
    return 0


# --- 情報の検査 ---

GENERIC = {"projects", "project", "src", "work", "repos", "repo", "dev", "code", "git", "github", "tmp", "private", "var",
           "users", "home", "documents", "desktop", "downloads", "docs", "scripts", "plugins", "claude", "worktrees",
           "app", "web", "api", "test", "tests", "main", "folders", "volumes", "library"}
PUBLIC = {"hdknr", "claude-code-setup"}
ORIGIN = re.compile(r"url\s*=\s*\S*?[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?\s*$", re.M)
TICKET = r"(?!(?:UTF|SHA|ISO|RFC|MD)-)[A-Z][A-Z0-9_]+-\d+"  # Backlog・Jira の課題キー
SITE = REPO.replace("/", ".github.io/")
OURS = rf"(?:github\.com/{re.escape(REPO)}|{re.escape(SITE)})(?![a-z0-9_.-])"
NOUN = r"(?<![A-Za-z])(?:Issues?|PRs?|MRs?|プルリク(?:エスト)?|課題|チケット)"
# 番号の後に数える語が続けば、数量。漢字が続くときは、ここに挙げた語だけを数量と読む。読み切れないもの（「本文」「件分だけ」）は確かめる
COUNTED = (r"(?![\d ]*(?:[本件回](?![一-龥])|%)|\d*(?:[~〜–-]\d+)? *(?:[本件回個](?:以上|以下|以内|未満|前後|程度|[分中](?=[のをはがにで、。)\s\d]|$)|(?![一-龥]))"
           r"|つ(?=まで|[のをはがにで、。)\s]|$)))")
UNCOUNTED = r"(?![\d ]*(?:[~〜–-]\d+)? *[本件回個つ%])"
NAMED = r"(?:番号[はがの]?|No\.?|number)"
ENGLISH, NATIVE = r"(?<![A-Za-z])(?:Issues?|PRs?|MRs?)", r"(?:プルリク(?:エスト)?|課題|チケット)"
NUMBERED = rf"{NOUN}(?:/|[ :-]*(?:{NAMED}[ :]*)?)\d+"
# ポートと scp の形だけで使う末尾。HOST は止める。INNER（内部の名前）は 2 段から、WORDY（語でもある）は 3 段から確かめる——「logger.info:42」は通す
HOST = "com|net|org|jp"
INNER = "local|internal|intra|lan|corp"
WORDY = "io|dev|app|co|info|biz|cloud|example|test"
HEAD = rf"(?<![A-Za-z0-9_./@-])(?!github\.com:{re.escape(REPO)}(?![a-z0-9_.-]))"
PORT = r":(?:\d{2,5}(?!\d)|[a-z0-9_.~-]+/[a-z0-9_.-]+)"
# パスの前に許す字と、日本語の語にじかに続くときの場所を表す語。頭の段に日本語の字が無いパスは、この後なら記号が混ざっても止める（`/@acme/clientx`）
OPEN = r"(?<![^\s「『（(:`\"'])"
PLACE = "(?:場所|パス|保存先|置き場|フォルダ|ディレクトリ)"
FOREIGN = r"/(?![A-Za-z0-9_.-]+/)[^\s/`ぁ-んァ-ヶー一-龥々〇]+/[^\s`]*"
NETWORK = rf"(?<![A-Za-z0-9/])(?<![A-Za-z0-9+.-]:)//(?!{OURS})"
NUMBER, NUMBER_PATH, URL, JAPANESE = "裸の番号（このリポジトリなら URL で書く）", "番号のパス", "ほかの URL", "絶対パス（日本語の段）"
# 形だけで分かるもの。止める
# 境界は ASCII で書く——`\w` と `\b` は日本語の文字も語に数え、「場所は/Users/…」を素通りさせる
LEAKS = (
    ("絶対パス", re.compile(r"(?<![A-Za-z0-9_./~}])/[A-Za-z0-9_.-]+/[^\s`]*")),
    ("絶対パス", re.compile(rf"(?:{OPEN}|{PLACE}は){FOREIGN}")),
    ("ネットワークのパス", re.compile(rf"{NETWORK}[A-Za-z0-9][A-Za-z0-9_:-]*\.[A-Za-z0-9_.:-]*/[^\s`]*", re.I)),
    ("ホームのパス", re.compile(r"(?:(?<![A-Za-z0-9_])~[A-Za-z0-9_-]*|\$\{?[A-Za-z_]+\}?)/[^\s`]*")),
    ("記録のディレクトリ名", re.compile(r"-(?:Users|home)-[\w-]+")),
    ("Windows のパス", re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:\\[^\s`]+")),
    ("セッション ID", re.compile(r"(?<![0-9a-z])[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?![0-9a-z])", re.I)),
    ("メールアドレス", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    (URL, re.compile(rf"[a-z][a-z0-9+.-]*://(?!{OURS})[^\s`)]*", re.I)),
    (URL, re.compile(rf"(?<![a-z0-9_./@-])(?!{OURS})(?:[a-z0-9-]+\.)+[a-z]{{2,}}/[^\s`)]*", re.I)),
    ("ほかのホスト", re.compile(rf"{HEAD}(?:[a-z0-9-]+\.)+(?:{HOST}){PORT}", re.I)),
    ("ほかのホスト", re.compile(r"(?<![A-Za-z0-9_./@-])(?!127\.0\.0\.1:|0\.0\.0\.0:)\d{1,3}(?:\.\d{1,3}){3}:\d+")),
    ("ほかのリポジトリの場所", re.compile(rf"github\.com[/:](?!{re.escape(REPO)}(?![a-z0-9_.-]))[a-z0-9_.-]+(?:/[a-z0-9_.-]+)?", re.I)),
    ("リポジトリつきの番号", re.compile(rf"(?<![a-z0-9_./-])(?!{re.escape(REPO)}#)[a-z0-9_.-]+/[a-z0-9_.-]+#\d+", re.I)),
    (NUMBER, re.compile(rf"(?<!{re.escape(REPO)})#\d+|{NUMBERED}{UNCOUNTED}|{ENGLISH} ?\( ?(?:{NAMED} ?)?\d+ ?[),、]", re.I)),
    (NUMBER_PATH, re.compile(rf"(?<!{re.escape(REPO)}/)(?<![A-Za-z])(?:issues|pulls?|merge_requests)/\d+", re.I)),
    ("課題キー", re.compile(rf"(?<![A-Za-z0-9_-]){TICKET}")),
)
# 散文・式・名前と見分けられないもの。利用者に確かめる。全体が、止めるものの 1 つに収まれば出さない（括弧で囲んだ組があれば、その頭から見る）
UNSURE = (
    (JAPANESE, re.compile(rf"{OPEN}/[^\s/`]+/[^\s`]*")),
    # 日本語の語にじかに続くもの。場所を表す語と助詞の後だけ——「済/未/外」「フォルダの/作成/削除」は通す
    (JAPANESE, re.compile(rf"{PLACE}[はがを](/[^\s/`]+/[^\s`]*)")),
    ("ネットワークのパス", re.compile(rf"{NETWORK}[A-Za-z0-9][A-Za-z0-9_.:-]*/[^\s`]*", re.I)),
    ("ほかのホスト", re.compile(rf"{HEAD}(?:(?:[a-z0-9-]+\.)+(?:{INNER})|(?:[a-z0-9-]+\.){{2,}}(?:{WORDY})){PORT}", re.I)),
    ("ほかのホスト", re.compile(r"(?<![A-Za-z0-9_./@-])(?!localhost:)[a-z][a-z0-9-]*:\d{4,5}/(?=[a-z_])", re.I)),
    (NUMBER, re.compile(rf"{NUMBERED}{COUNTED}|{NATIVE} ?\( ?(?:{NAMED} ?)?\d+ ?[),、]", re.I)),
    (NUMBER, re.compile(r"![1-9]\d*")),
)
EXT = r"\.(?:jsonl?|ya?ml|toml|csv|txt|html?|css|m?js|jsx|tsx?|svg|png|drawio|lock|cfg|ini|log)"
FILE = rf"(?:[A-Za-z0-9_-]+{EXT}|[A-Z][A-Z0-9_-]*\.md)"  # `.md`・`.sh`・`.rs`・`.py` はホストの末尾でもある
# 上の型に当たっても止めないもの: 当たったところの頭が左の場所の中にあり、場所の外へはみ出した分に英数字も `/` も無いとき
SPARED = (
    # このリポジトリの URL の中。番号のページは番号で終える——後ろにつないだ、ほかの番号まで許さない
    ({NUMBER, NUMBER_PATH}, re.compile(rf"(?<![A-Za-z0-9_-])(?:{re.escape(REPO)}|{re.escape(SITE)})/(?:(?:issues|pulls?)/\d+"
                                       r"|[A-Za-z0-9_./%~?=&-]*(?:#[A-Za-z][A-Za-z0-9_-]*)?)", re.I)),
    ({NUMBER}, re.compile(r"(?<![A-Za-z0-9_./~}-])docs/plans/issue-\d+\.md(?![A-Za-z0-9])")),  # このリポジトリの計画ファイル
    ({URL}, re.compile(rf"(?<![A-Za-z0-9_./@~}}-]){FILE}(?:/{FILE})+(?![A-Za-z0-9_-])")),  # ファイル名の並び
)


def normal(text: str) -> str:
    return re.sub(r"[-_.\s]+", "-", unicodedata.normalize("NFKC", text).lower())


def private_names(projects: Path) -> tuple[set[str], set[str]]:
    """(照らす名前, 一般の語なので外した名前)。手元の記録の cwd と、そのリポジトリの origin から作る。"""
    raw = set()
    home = Path.home()
    folders = {f.name: first_cwd(f) for f in projects.iterdir() if f.is_dir()} if projects.is_dir() else {}
    encoded = lambda p: re.sub(r"[^A-Za-z0-9]", "-", str(p))  # noqa: E731 — 記録のディレクトリ名の付け方
    parents = {encoded(home)}
    for cwd in filter(None, folders.values()):
        tree, base = main_tree(cwd), Path(cwd.split("/.claude/worktrees/", 1)[0])
        if base != tree and not base.exists():  # 消えて、上の階層のリポジトリに吸われた場所の名前
            raw.update(base.relative_to(tree).parts)
        parents.update(encoded(p) for p in tree.parents if p != Path(p.anchor))
        raw.update((tree.relative_to(home) if tree.is_relative_to(home) else tree).parts)
        try:
            raw.update(n for pair in ORIGIN.findall((tree / ".git" / "config").read_text(encoding="utf-8")) for n in pair)
        except OSError:
            pass
    for name in (n.split("--claude-worktrees-")[0] for n, cwd in folders.items() if not cwd):
        parent = max((p for p in parents if name.startswith(p + "-")), key=len, default="")
        raw.add(name[len(parent):])
        if parent in ("", encoded(home)):  # 親を推せない。どこまでが場所の名前か分からないので、部分ごとにも照らす
            raw.update(name[len(parent):].split("-"))
    names = {normal(n).strip("-/") for n in raw} - PUBLIC - {normal(p) for p in home.parts}
    names.discard("")
    dropped = {n for n in names if len(n) < 3 or n in GENERIC}
    return names - dropped, dropped


def leaks(text: str, names: set[str]) -> tuple[list[str], list[str]]:
    """(止めるもの, 利用者に確かめるもの)。"""
    lines = text.split("\n")
    # 正規化すると、文の終わりの全角の `！` が番号の印の `!` と同じ字になるので、先に目印の字に替える
    text = unicodedata.normalize("NFKC", text.replace("！", "\ue000"))
    text = re.sub(rf"({NOUN} ?)\ue000(?=\d)", r"\1!", text, flags=re.I).replace("\ue000", "。")

    def hits(table):
        for label, pattern in table:
            spans = [m.span() for labels, spared in SPARED if label in labels for m in spared.finditer(text)]
            for m in pattern.finditer(text):
                if not any(start <= m.start() < end and not re.search(r"[A-Za-z0-9/]", text[end:m.end()]) for start, end in spans):
                    yield label, m

    sure = list(hits(LEAKS))
    found = [f"{label}: {m.group(0)}" for label, m in sure]
    plain = normal(text)
    for name in sorted(names):
        if re.search(rf"(?<![a-z0-9]){'-?'.join(map(re.escape, name.replace('-', '') if len(name) > 4 else name))}(?![a-z0-9])", plain):
            found.append(f"手元のリポジトリか組織の名前: {name}")
    unsure = []
    for label, m in hits(UNSURE):
        start = m.start(m.lastindex or 0)
        if not any(s.start() <= start and m.end() <= s.end() for _, s in sure):
            number = text.count("\n", 0, m.start())
            unsure.append(f"{label}: {m.group(0)}（{number + 1} 行目: {lines[number].strip()}）")
    return found, unsure


def cmd_check(args) -> int:
    try:
        text = args.draft.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"下書きが読めない: {error}", file=sys.stderr)
        return 2
    names, dropped = private_names(args.projects)
    if not names:
        print("検査できない: 照らす名前が 1 つも無い（記録の置き場所を確かめる）", file=sys.stderr)
        return 2
    found, unsure = leaks(text, names)
    found += [f"書きかけの欄: {m.group(0)[:40]}" for m in BLANK.finditer(text)]
    if not text.startswith("# ") or not MARK_RE.search(text):
        found.append("1 行目の題（`# `）か、項目の印が無い")
    print(f"照らした名前: {len(names)} 件・一般の語なので外した名前: {'・'.join(sorted(dropped)) or 'なし'}")
    if found:
        print("**止める**——次を直してから、もう一度当てる:")
        for line in found:
            print(f"- {line}")
    if unsure:
        print("**利用者に確かめる**——機械では見分けられない。漏れなら書き直し、残すなら承認のときに全部見せる:")
        for line in unsure:
            print(f"- {line}")
    if found or unsure:
        return 1 if found else 3
    print("通った。仕様の中身・業務の言葉は見ていない——登録の前に利用者が読む")
    return 0


# --- 重複 ---

def cmd_duplicates(args) -> int:
    try:
        marked = MARK_RE.search(args.draft.read_text(encoding="utf-8"))
        item, kind = marked.groups() if marked else (None, None)
        spec = THRESHOLDS[item]
    except (OSError, UnicodeDecodeError, KeyError) as error:
        print(f"下書きの項目の印が読めない: {error!r}", file=sys.stderr)
        return 2
    same, near = {}, {}
    try:
        for query in (f'"loop-doctor: {item}" in:body', *(f"{words} in:title,body" for words in spec["search"])):
            for issue in json.loads(gh("issue", "list", "--repo", REPO, "--state", "all", "--search", query,
                                       "--limit", "20", "--json", "number,title,state,body")):
                hit = MARK.format(item, kind) in (issue["body"] or "")
                bucket = same if hit and issue["state"] == "OPEN" else near
                bucket[issue["number"]] = (f"#{issue['number']} {issue['state']} {issue['title']}"
                                           + ("（同じ項目・同じ組。再発かを見る）" if hit and bucket is near else ""))
    except (GhFailed, ValueError, KeyError) as error:
        print(f"確かめられない: {error}", file=sys.stderr)
        return 2
    if same:
        print("**同じ項目・同じ組の開いた Issue がある——新しく登録しない:**")
        print("\n".join(same[n] for n in sorted(same)))
        return 3
    if near:
        print("閉じた同じ項目か、言葉の近い Issue——読んで、同じ問題なら登録せずに番号を示す:")
        print("\n".join(near[n] for n in sorted(near)))
        return 4
    print("見つからない")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--projects", type=Path, default=Path.home() / ".claude" / "projects", help="記録の置き場所")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("measure")
    p.add_argument("target", nargs="?", choices=TARGETS)
    p.add_argument("--since", help="この日から（YYYY-MM-DD・UTC。既定は --until の 30 日前）")
    p.add_argument("--until", help="この日まで（既定は今日）")
    p.add_argument("--repo", help="記録のディレクトリ名にこの文字列を含むリポジトリだけ（cruise・autopilot）")
    p.add_argument("--report", type=Path, help="報告の JSON を書く場所（手元の調査用の場所を含む）")
    p.set_defaults(run=cmd_measure)
    p = sub.add_parser("draft")
    p.add_argument("report", type=Path)
    p.add_argument("number", type=int)
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=cmd_draft)
    for name, run in (("check", cmd_check), ("duplicates", cmd_duplicates)):
        p = sub.add_parser(name)
        p.add_argument("draft", type=Path)
        p.set_defaults(run=run)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except Exception:  # noqa: BLE001 — Python の既定の 1 は「超過」「止める」と同じ値になる
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
