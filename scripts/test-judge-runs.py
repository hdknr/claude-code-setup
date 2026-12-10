#!/usr/bin/env python3
"""`judge-runs.py`（仕様レビューの判定役の起動ごとのモデルと費用の記録と、対の実行。#1889）の回帰テスト。

    python3 scripts/test-judge-runs.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-findings-by-feature.py` と同じ形。

見るもの:

1. **`plan`**——回の番号（全部の版の記録の表の実行の行 + 1。実行でない行を数えない）・5 の倍数の回だけ対の実行・本番と影が書き手と違い、対の実行ごとに入れ替わること
   （回の番号 1〜40 と書き手 4 つを全部当てる）。
2. **`usage`**——`message.id` ごとに 1 度だけ足す・`<synthetic>` を除く・出力トークン・秒・モデル名・読めない形は 2。
3. **`check`**——判定役の記録の表と対の実行の表の列・値・回と日付・影と本番の組・出した報告の印。
4. **`summary`**——モデル × 判定役ごとの件数とトークン、対の実行の突き合わせ。**指摘の文面（目印）を出さない**（陽性対照: 目印は試料の表に在る）。検査に通らない表で 2。
5. **`blind`**——本番の振り分けの commit の前（HEAD に回の実行の行が無い・`spec-review/` に commit していない変更）は写さない（1）。commit の後は `A.md`・`B.md` に写し、モデル名を伏せる。
6. **原本との突き合わせ**——本体の列と値が `references/spec-exit.md` の「判定役の記録の表」「対の実行」と一致し、spec-review の `SKILL.md` が対の実行・影の報告・振り分けとの分け方を書く（崩す陽性対照つき）。
7. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書く（`blind` の git も一時ディレクトリの中で、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、名指しした試料が期待から外れることを確かめる。
変異ごとに、壊す箇所が本体にちょうど 1 回現れることと、変異の前は期待どおりであることを先に確かめる。
変異の数は docstring の「守ること」の行の数以上。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
SCRIPTS = PLUGIN / "scripts"
TARGET = "judge-runs.py"
SPEC_EXIT = PLUGIN / "references" / "spec-exit.md"
SKILL = PLUGIN / "skills" / "spec-review" / "SKILL.md"

RUN_HEAD = "回,日付,結果,条件2〜4,要求の行,決定表の行,テストケース,仕様の行,判断,機能\n"
J_HEAD = "回,日付,レビュー,判定役,役,印,モデル,トークン,出力トークン,秒\n"
P_HEAD = "回,判定役,出した報告,採点,指摘\n"
F_HEAD = "回,日付,レビュー,判定役,重さ,確かめたか,振り分け,指摘,根拠,結果\n"
SECRET = "秘密の文面"


def runs(n: int, extra: str = "") -> str:
    return RUN_HEAD + "".join(f"{i},2026-11-{i:02d},抜けていない,満たさない,1,1,1,1,-,-\n" for i in range(1, n + 1)) + extra


def j(no: int, judge: str, role: str, label: str, model: str, tok: str = "1000", out: str = "100", sec: str = "60", review: str = "1回目") -> str:
    return f"{no},2026-11-{no:02d},{review},{judge},{role},{label},{model},{tok},{out},{sec}\n"


def fr(no: int, judge: str, weight: str, confirmed: str, category: str) -> str:
    result = "-" if confirmed == "確かめられない" else f"{SECRET}の結果"
    return f"{no},2026-11-{no:02d},1回目,{judge},{weight},{confirmed},{category},（機能: 注文）{SECRET},spec/a.md:1,{result}\n"


def entry(mid: str, model: str, inp: int, out: int, ts: str, cc: int = 0, cr: int = 0) -> str:
    return json.dumps({"type": "assistant", "timestamp": ts, "message": {"id": mid, "model": model, "usage": {
        "input_tokens": inp, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr, "output_tokens": out}}}) + "\n"


JSONL = (json.dumps({"type": "user", "timestamp": "2026-12-10T00:00:00Z", "message": {"role": "user", "content": "x"}}) + "\n"
         + entry("m1", "claude-fable-1", 10, 5, "2026-12-10T00:00:10Z", cc=100, cr=1000)
         + entry("m1", "claude-fable-1", 10, 5, "2026-12-10T00:00:11Z", cc=100, cr=1000)
         + entry("s1", "<synthetic>", 999, 999, "2026-12-10T00:00:20Z")
         + entry("m2", "claude-fable-1", 1, 2, "2026-12-10T00:01:40Z", cr=7))

PAIRED_JUDGES = (J_HEAD + j(5, "domain-checker", "本番", "B", "claude-fable-1") + j(5, "domain-checker", "影", "A", "claude-sonnet-5", "500", "50", "30")
                 + j(5, "red-team", "本番", "-", "claude-sonnet-5", "-", "-", "-"))
FINDINGS = (F_HEAD + fr(5, "domain-checker", "判断が要る", "確かめた", "共有の Q&A 表に起票する") + fr(5, "domain-checker", "補い", "確かめた", "退ける")
            + fr(5, "domain-checker", "結果が割れる", "確かめた", "仕様を直す") + fr(5, "red-team", "-", "確かめられない", "-"))
PAIRED = P_HEAD + f"5,domain-checker,A・B,正しい,{SECRET}\n5,domain-checker,A,正しい,{SECRET}\n5,domain-checker,B,誤り,{SECRET}\n"
BASE = {"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": PAIRED_JUDGES}
REPORTS = {"main.md": "本番は fable で、claude-fable-1 が書いた。指摘 X\n", "shadow.md": "影は Sonnet の claude-sonnet-5。指摘 Y\n"}

SUMMARY_FABLE = "| claude-fable-1 | domain-checker | 1 | 2 | 1 | 1 | 1 | 1000 | 2.00 | 1000 |"
SUMMARY_SONNET = "| claude-sonnet-5 | red-team | 1 | 0 | 0 | 0 | 0 | 0 | 0.00 | - |"
PAIR_FABLE = "| claude-fable-1 | 1 | 0 | 1 | 0 | 1000 |"
PAIR_SONNET = "| claude-sonnet-5 | 2 | 1 | 0 | 0 | 500 |"

# 名前 → dict(files, argv, code, has, hasnt, commit, after)
CASES: dict[str, dict] = {
    "plan: 5 の倍数の回は対の実行（陽性対照）": dict(files={"spec-review/v1.csv": runs(4)}, argv=["plan", "spec-review", "--writer", "opus"], code=0,
                                         has=["回の番号: 5", "対の実行: する", "影を足す判定役: domain-checker", "本番のモデル: fable（印 B）", "影のモデル: sonnet（印 A）"]),
    "plan: 5 の倍数でない回は対の実行でない": dict(files={"spec-review/v1.csv": runs(5)}, argv=["plan", "spec-review", "--writer", "opus"], code=0,
                                       has=["回の番号: 6", "対の実行: しない"], hasnt=["影を足す"]),
    "plan: 全部の版の実行の行を数える": dict(files={"spec-review/v1.csv": runs(2), "spec-review/v2.csv": runs(2)}, argv=["plan", "spec-review", "--writer", "opus"],
                                   code=0, has=["回の番号: 5", "対の実行: する"]),
    "plan: 実行でない行を数えない": dict(files={"spec-review/v1.csv": runs(4, "5,2026-11-05,上限,-,-,-,-,-,続ける,-\n")}, argv=["plan", "spec-review", "--writer", "opus"],
                                 code=0, has=["回の番号: 5"]),
    "plan: 10 回目は入れ替わる": dict(files={"spec-review/v1.csv": runs(9)}, argv=["plan", "spec-review", "--writer", "opus"], code=0,
                               has=["本番のモデル: sonnet", "影のモデル: fable"]),
    "plan: 書き手が fable なら fable を使わない": dict(files={"spec-review/v1.csv": runs(4)}, argv=["plan", "spec-review", "--writer", "fable"], code=0,
                                             has=["本番のモデル: opus", "影のモデル: sonnet"], hasnt=["fable"]),
    "plan: 記録の表が無ければ 1 回目": dict(files={"spec-review/x.txt": "x"}, argv=["plan", "spec-review", "--writer", "opus"], code=0, has=["回の番号: 1"]),
    "plan: 書き手の誤り": dict(files={"spec-review/v1.csv": runs(4)}, argv=["plan", "spec-review", "--writer", "gpt"], code=2, has=["usage"]),
    "usage: id ごとに 1 度・synthetic を除く": dict(files={"a.jsonl": JSONL}, argv=["usage", "a.jsonl"], code=0,
                                               has=["モデル: claude-fable-1", "トークン: 1125", "出力トークン: 7", "秒: 100"], hasnt=["<synthetic>", "2124"]),
    "usage: 育つ出力は最も大きい行を採る": dict(files={"a.jsonl": entry("g1", "claude-fable-1", 1, 3, "2026-12-10T00:00:00Z") + entry("g1", "claude-fable-1", 1, 3477, "2026-12-10T00:00:05Z")},
                                         argv=["usage", "a.jsonl"], code=0, has=["トークン: 3478", "出力トークン: 3477"]),
    "usage: 応答の無い記録は 2": dict(files={"a.jsonl": entry("s1", "<synthetic>", 1, 1, "2026-12-10T00:00:00Z")}, argv=["usage", "a.jsonl"], code=2, has=["読めない"]),
    "usage: JSON でない行は 2": dict(files={"a.jsonl": "{x\n"}, argv=["usage", "a.jsonl"], code=2, has=["JSON でない"]),
    "usage: 無いファイルは 2": dict(files={}, argv=["usage", "a.jsonl"], code=2, has=["読めない"]),
    "check: 形の通る表は 0（陽性対照）": dict(files={**BASE, "spec-review/v1-paired.csv": PAIRED}, argv=["check", "spec-review"], code=0, has=["OK"]),
    "check: 回が実行の行に無い": dict(files={"spec-review/v1.csv": runs(4), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "m")},
                                argv=["check", "spec-review"], code=1, has=["実行の行に無い"]),
    "check: 日付が違う": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "m").replace("2026-11-05", "2026-11-06")},
                          argv=["check", "spec-review"], code=1, has=["日付"]),
    "check: 見出しが違う": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD.replace(",秒", ",時間")},
                           argv=["check", "spec-review"], code=1, has=["見出しの行"]),
    "check: 判定役と役と印の値": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "planner", "主", "C", "m")},
                               argv=["check", "spec-review"], code=1, has=["判定役が", "役が", "印が"]),
    "check: レビューの値": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "m", review="3回目")},
                           argv=["check", "spec-review"], code=1, has=["レビューが"]),
    "check: トークンが数でない": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "m", tok="1k")},
                                argv=["check", "spec-review"], code=1, has=["トークン が数か - でない"]),
    "check: モデルが空": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "")},
                          argv=["check", "spec-review"], code=1, has=["モデルが空"]),
    "check: 同じ行が 2 つ": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "m") * 2},
                            argv=["check", "spec-review"], code=1, has=["2 つある"]),
    "check: 影に印が無い": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "A", "m") + j(5, "domain-checker", "影", "-", "n")},
                           argv=["check", "spec-review"], code=1, has=["影の行に印が無い"]),
    "check: 影に本番が無い": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "影", "A", "n")},
                            argv=["check", "spec-review"], code=1, has=["本番の行が無い"]),
    "check: 本番と影の印が同じ": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "A", "m") + j(5, "domain-checker", "影", "A", "n")},
                               argv=["check", "spec-review"], code=1, has=["組になっていない"]),
    "check: 本番と影が同じモデル": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "A", "m") + j(5, "domain-checker", "影", "B", "m")},
                                 argv=["check", "spec-review"], code=1, has=["同じモデル"]),
    "check: 対の実行の表の回に影が無い": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "-", "m"),
                                            "spec-review/v1-paired.csv": P_HEAD + "5,domain-checker,A,正しい,x\n"}, argv=["check", "spec-review"], code=1, has=["影の行が無い"]),
    "check: 出した報告と採点の値": dict(files={**BASE, "spec-review/v1-paired.csv": P_HEAD + "5,domain-checker,C,たぶん,x\n"},
                                 argv=["check", "spec-review"], code=1, has=["出した報告が", "採点が"]),
    "check: 判定役の記録の表が無ければ 2": dict(files={"spec-review/v1.csv": runs(5)}, argv=["check", "spec-review"], code=2, has=["無い"]),
    "summary: 数える（陽性対照: 目印は表に在る）": dict(files={**BASE, "spec-review/v1-findings.csv": FINDINGS, "spec-review/v1-paired.csv": PAIRED},
                                              argv=["summary", "spec-review"], code=0, has=[SUMMARY_FABLE, SUMMARY_SONNET, PAIR_FABLE, PAIR_SONNET],
                                              hasnt=[SECRET, "注文", "spec/a.md"]),
    "summary: 採点していない回のトークンを足さず、指摘 0 件のモデルも出す": dict(files={"spec-review/v1.csv": runs(10), "spec-review/v1-judges.csv": PAIRED_JUDGES
                                                         + j(10, "domain-checker", "本番", "A", "claude-sonnet-5", "90000") + j(10, "domain-checker", "影", "B", "claude-fable-1", "80000")
                                                         + j(10, "red-team", "本番", "-", "claude-fable-1", "7")
                                                         + j(5, "domain-checker", "本番", "-", "claude-sonnet-5", "9", review="2回目"),
                                                         "spec-review/v1-paired.csv": P_HEAD + "5,domain-checker,A,正しい,x\n"}, argv=["summary", "spec-review"], code=0,
                                           has=["| claude-sonnet-5 | 1 | 1 | 0 | 0 | 500 |", "| claude-fable-1 | 0 | 0 | 0 | 0 | 1000 |"]),
    "check: 印のある本番に影が無い": dict(files={"spec-review/v1.csv": runs(10), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "A", "m")
                                                  + j(5, "domain-checker", "影", "B", "n") + j(5, "red-team", "本番", "A", "m") + j(10, "domain-checker", "本番", "A", "m")
                                                  + j(5, "domain-checker", "本番", "A", "m", review="2回目")},
                                  argv=["check", "spec-review"], code=1, has=["回 10 の 1回目 の domain-checker の本番に印があるのに", "回 5 の 1回目 の red-team の本番に印があるのに",
                                                                               "回 5 の 2回目 の domain-checker の本番に印があるのに"], hasnt=["回 5 の 1回目 の domain-checker の本番に印"]),
    "summary: 記録の無い指摘は（記録なし）": dict(files={**BASE, "spec-review/v1-findings.csv": F_HEAD + fr(5, "formal-checker", "補い", "確かめた", "仕様を直す")},
                                           argv=["summary", "spec-review"], code=0, has=["| （記録なし） | formal-checker | 0 | 1 |"]),
    "summary: 指摘の表が検査に通らなければ 2": dict(files={**BASE, "spec-review/v1-findings.csv": F_HEAD + fr(5, "red-team", "補い", "確かめた", "直す")},
                                             argv=["summary", "spec-review"], code=2, has=["検査に通らない"], hasnt=["| claude"]),
    "summary: 判定役の記録の表が検査に通らなければ 2": dict(files={"spec-review/v1.csv": runs(4), "spec-review/v1-judges.csv": J_HEAD + j(5, "red-team", "本番", "-", "m")},
                                                  argv=["summary", "spec-review"], code=2, has=["検査に通らない"], hasnt=["| m |"]),
    "blind: commit の後は写して伏せる（陽性対照）": dict(files={**BASE, **REPORTS}, commit=True, argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=0,
                                              has=["写した"], out={"B.md": ["本番は <伏せた> で、<伏せた> が書いた。指摘 X"], "A.md": ["影は <伏せた> の <伏せた>。指摘 Y"]}),
    "blind: 記録のモデル名をそのまま伏せる": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "A", "us.anthropic.claude-fable-1-v1:0")
                                                     + j(5, "domain-checker", "影", "B", "m"), "main.md": "us.anthropic.claude-fable-1-v1:0 が書いた\n", "shadow.md": "x\n"},
                                          commit=True, argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=0, has=["写した"], out={"A.md": ["<伏せた> が書いた"]}),
    "blind: BOM の付いた記録の表も読む": dict(files={**BASE, **REPORTS, "spec-review/v1.csv": "\ufeff" + runs(5)}, commit=True,
                                         argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=0, has=["写した"], out={"A.md": ["<伏せた>"]}),
    "blind: 日本語と数に続くモデル名も伏せ、短い記録の名前では潰さない": dict(files={"spec-review/v1.csv": runs(5), "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "A", "m")
                                                     + j(5, "domain-checker", "影", "B", "n"), "main.md": "Fableの判定と sonnet4 と Opusで呼んだ。本番fableが書いた。mmm\n", "shadow.md": "x\n"},
                                          commit=True, argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=0, has=["写した"],
                                          out={"A.md": ["<伏せた>の判定と <伏せた>4 と <伏せた>で呼んだ。本番<伏せた>が書いた。mmm"]}),
    "blind: HEAD に回の実行の行が無ければ写さない": dict(files={**BASE, **REPORTS, "spec-review/v1.csv": runs(4)}, commit=True,
                                               argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=1,
                                               has=["commit の前"], absent=["out"]),
    "blind: commit していない変更があれば写さない": dict(files={**BASE, **REPORTS}, commit=True, after={"spec-review/v1-findings.csv": FINDINGS},
                                               argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=1, has=["commit していない"], absent=["out"]),
    "blind: commit が無ければ写さない": dict(files={**BASE, **REPORTS}, commit=False, git=True, argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=1,
                                       has=["commit の前"], absent=["out"]),
    "blind: 書き出す先が空でなければ写さない": dict(files={**BASE, **REPORTS, "out/A.md": "前の"}, commit=True,
                                           argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=2, has=["空でない"], out={"A.md": ["前の"]}),
    "blind: 印の無い回は 2": dict(files={**BASE, **REPORTS, "spec-review/v1-judges.csv": J_HEAD + j(5, "domain-checker", "本番", "-", "m")}, commit=True,
                               argv=["blind", ".", "1", "5", "main.md", "shadow.md", "out"], code=2, has=["印が無い"], absent=["out"]),
    "引数なし": dict(files={}, argv=[], code=2, has=["usage"]),
}

# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("回の番号に 1 を足さない", "run_count(folder) + 1", "run_count(folder)", "plan: 5 の倍数の回は対の実行（陽性対照）"),
    ("実行でない行も数える", "    return sum(len(findings.run_rows(path)) for _, path in versions(folder, RUNS_NAME))",
     "    return sum(len(read_table(path, 'x')[1]) for _, path in versions(folder, RUNS_NAME))", "plan: 実行でない行を数えない"),
    ("1 つ目の版だけ数える", "for _, path in versions(folder, RUNS_NAME))", "for _, path in versions(folder, RUNS_NAME)[:1])", "plan: 全部の版の実行の行を数える"),
    ("間隔を 4 にする", "INTERVAL = 5", "INTERVAL = 4", "plan: 5 の倍数の回は対の実行（陽性対照）"),
    ("書き手を除かない", "pool = [t for t in TIERS if t != writer][:2]", "pool = list(TIERS)[:2]", "plan: 書き手が fable なら fable を使わない"),
    ("入れ替えない", "if p % 2 == 1 else", "if True else", "plan: 10 回目は入れ替わる"),
    ("同じ id を 2 度数える", "            best[key] = parts\n", "            best[key + str(len(best))] = parts\n", "usage: id ごとに 1 度・synthetic を除く"),
    ("最初の行を採る", "if key not in best or parts[3] > best[key][3]:", "if key not in best:", "usage: 育つ出力は最も大きい行を採る"),
    ("本番と影のモデルを比べない", '        elif mains[0]["モデル"] == r["モデル"]:\n', "        elif False:\n", "check: 本番と影が同じモデル"),
    ("BOM を外さない", 'shown.stdout.lstrip("\\ufeff")', "shown.stdout", "blind: BOM の付いた記録の表も読む"),
    ("日本語の前の境で止める", "(?![a-z])", "\\b", "blind: 日本語と数に続くモデル名も伏せ、短い記録の名前では潰さない"),
    ("短い記録の名前も伏せる", "if len(m.strip()) >= 4:", "if m.strip():", "blind: 日本語と数に続くモデル名も伏せ、短い記録の名前では潰さない"),
    ("採点していない回のトークンも足す", 'if j["印"] in LABELS and (v, j["回"], j["判定役"]) in scored:', 'if j["印"] in LABELS and j["モデル"] in pair:',
     "summary: 採点していない回のトークンを足さず、指摘 0 件のモデルも出す"),
    ("印のない行のトークンも足す", 'if j["印"] in LABELS and (v, j["回"], j["判定役"]) in scored:', 'if (v, j["回"], j["判定役"]) in scored:',
     "summary: 採点していない回のトークンを足さず、指摘 0 件のモデルも出す"),
    ("影の照合で回を見ない", 's["役"] == "影" and (s["回"], s["レビュー"], s["判定役"]) == (r["回"], r["レビュー"], r["判定役"]) for s in rows):',
     's["役"] == "影" and (s["レビュー"], s["判定役"]) == (r["レビュー"], r["判定役"]) for s in rows):', "check: 印のある本番に影が無い"),
    ("影の照合で判定役を見ない", 's["役"] == "影" and (s["回"], s["レビュー"], s["判定役"]) == (r["回"], r["レビュー"], r["判定役"]) for s in rows):',
     's["役"] == "影" and (s["回"], s["レビュー"]) == (r["回"], r["レビュー"]) for s in rows):', "check: 印のある本番に影が無い"),
    ("影の照合でレビューを見ない", 's["役"] == "影" and (s["回"], s["レビュー"], s["判定役"]) == (r["回"], r["レビュー"], r["判定役"]) for s in rows):',
     's["役"] == "影" and (s["回"], s["判定役"]) == (r["回"], r["判定役"]) for s in rows):', "check: 印のある本番に影が無い"),
    ("影の無い印つきの本番を見ない", '        if r["役"] == "本番" and r["印"] in LABELS and not any(\n', "        if False and not any(\n", "check: 印のある本番に影が無い"),
    ("前の境を語の文字にする", "(?<![a-z0-9])", "(?<!\\w)", "blind: 日本語と数に続くモデル名も伏せ、短い記録の名前では潰さない"),
    ("対の実行のトークンを数えない", '                pslot(j["モデル"])["トークン"] += tokens(j["トークン"])\n', "                pass\n", "summary: 数える（陽性対照: 目印は表に在る）"),
    ("synthetic を数える", 'if not isinstance(model, str) or model == "<synthetic>":', "if not isinstance(model, str):", "usage: id ごとに 1 度・synthetic を除く"),
    ("cache_read を数えない", '"cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")]',
     '"cache_creation_input_tokens", "output_tokens", "output_tokens")]', "usage: id ごとに 1 度・synthetic を除く"),
    ("日付を見ない", '        elif runs[r["回"]] != r["日付"]:\n', "        elif False:\n", "check: 日付が違う"),
    ("回を見ない", '        if r["回"] not in runs:\n            problems.append(f"{where}: 回 {r[\'回\']} が記録の表の実行の行に無い")\n        elif',
     "        if False:\n            pass\n        elif", "check: 回が実行の行に無い"),
    ("影の印を見ない", '        if r["役"] == "影" and r["印"] == "-":\n', "        if False:\n", "check: 影に印が無い"),
    ("影の本番を見ない", "        if not mains:\n", "        if False:\n", "check: 影に本番が無い"),
    ("印の組を見ない", 'elif mains[0]["印"] == "-" or mains[0]["印"] == r["印"]:', "elif False:", "check: 本番と影の印が同じ"),
    ("2 度の行を見ない", "        if key in keys:\n", "        if False:\n", "check: 同じ行が 2 つ"),
    ("対の実行の回の影を見ない", '        if not any(j["役"] == "影" and j["回"] == r["回"] and j["判定役"] == r["判定役"] for j in judges):\n', "        if False:\n",
     "check: 対の実行の表の回に影が無い"),
    ("採点の値を見ない", '        if r["採点"] not in SCORES:\n', "        if False:\n", "check: 出した報告と採点の値"),
    ("検査に通らない指摘の表を数える", "            if code != 0:\n", "            if False:\n", "summary: 指摘の表が検査に通らなければ 2"),
    ("検査に通らない記録の表を数える", "        if problems:\n            print(f\"判定役の記録の表か", "        if False:\n            print(f\"判定役の記録の表か",
     "summary: 判定役の記録の表が検査に通らなければ 2"),
    ("退けた行も採用に数える", 'if r["確かめたか"] == "確かめた" and r["振り分け"] != ADOPTED_EXCLUDE:', 'if r["確かめたか"] == "確かめた":', "summary: 数える（陽性対照: 目印は表に在る）"),
    ("影も起動に数える", '                if r["役"] != "本番":\n                    continue\n                s = slot', "                s = slot", "summary: 数える（陽性対照: 目印は表に在る）"),
    ("1 つだけの報告を数えない", 'if r["採点"] == "正しい" and len(labels) == 1:', 'if r["採点"] == "正しい" and len(labels) == 2:', "summary: 数える（陽性対照: 目印は表に在る）"),
    ("指摘の文面を出す", '    if pair:\n        print()\n', '    print(SECRET_LEAK)\n    if pair:\n        print()\n', "summary: 数える（陽性対照: 目印は表に在る）"),
    ("commit を見ない", '    if not any((r.get("回") or "").strip() == run and (r.get("結果") or "").strip() in findings.RUN_RESULTS for r in reader):\n', "    if False:\n",
     "blind: HEAD に回の実行の行が無ければ写さない"),
    ("commit していない変更を見ない", "    if status.returncode != 0 or status.stdout.strip():\n", "    if False:\n", "blind: commit していない変更があれば写さない"),
    ("モデル名を伏せない", "        text = MODEL_WORDS.sub(MASK, text)\n", "", "blind: commit の後は写して伏せる（陽性対照）"),
    ("記録のモデル名を伏せない", "                text = text.replace(m, MASK)\n", "                pass\n", "blind: 記録のモデル名をそのまま伏せる"),
    ("書き出す先の中身を見ない", "    if out.exists() and (not out.is_dir() or any(out.iterdir())):\n", "    if False:\n", "blind: 書き出す先が空でなければ写さない"),
]


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        raise AssertionError(f"{name}{(': ' + detail) if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    tmp = Path(tempfile.gettempdir()).resolve()
    check(f"試料が一時ディレクトリの中: {path}", tmp in path.resolve().parents)


def write(work: Path, files: dict[str, str]) -> None:
    for rel, body in files.items():
        p = work / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")


def run_one(script: Path, work: Path, case: dict, env: dict) -> tuple[int, str, dict]:
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    assert_in_tmp(work)
    write(work, case["files"])
    if case.get("commit") or case.get("git"):
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(g + ["init", "-q"], cwd=work, check=True, env=env)
        if case.get("commit"):
            subprocess.run(g + ["add", "-A"], cwd=work, check=True, env=env)
            subprocess.run(g + ["commit", "-qm", "x"], cwd=work, check=True, env=env)
    write(work, case.get("after", {}))
    argv = case["argv"]
    proc = subprocess.run([sys.executable, "-I", str(script), *argv], capture_output=True, text=True, cwd=work, env=env)
    outs = {}
    for name in case.get("out", {}):
        p = work / "out" / name
        outs[name] = p.read_text(encoding="utf-8") if p.is_file() else None
    absent_ok = all(not (work / a).exists() for a in case.get("absent", []))
    return proc.returncode, proc.stdout + proc.stderr, {"outs": outs, "absent_ok": absent_ok}


def as_expected(case: dict, result: tuple) -> bool:
    code, text, extra = result
    if code != case["code"] or not all(w in text for w in case["has"]) or any(w in text for w in case.get("hasnt", [])):
        return False
    for name, words in case.get("out", {}).items():
        body = extra["outs"].get(name)
        if body is None or not all(w in body for w in words):
            return False
    return extra["absent_ok"]


def plan_property(script: Path, root: Path, env: dict) -> list[str]:
    """回の番号 1〜40 と書き手 4 つの全部で、対の実行の性質を当てる。"""
    problems = []
    tiers = ("fable", "opus", "sonnet")
    for writer in tiers + ("haiku",):
        last = None
        for k in range(1, 41):
            work = root / "prop"
            if work.exists():
                shutil.rmtree(work)
            write(work, {"spec-review/v1.csv": runs(k - 1)})
            proc = subprocess.run([sys.executable, "-I", str(script), "plan", "spec-review", "--writer", writer], capture_output=True, text=True, cwd=work, env=env)
            text = proc.stdout
            paired = "対の実行: する" in text
            if f"回の番号: {k}\n" not in text or paired != (k % 5 == 0) or proc.returncode != 0:
                problems.append(f"{writer} の回 {k}: {text!r}")
                continue
            if not paired:
                continue
            main = re.search(r"本番のモデル: (\S+)（印 ([AB])）", text)
            shadow = re.search(r"影のモデル: (\S+)（印 ([AB])）", text)
            if not main or not shadow or main.group(1) == shadow.group(1) or writer in (main.group(1), shadow.group(1)) \
                    or main.group(2) == shadow.group(2) or main.group(1) not in tiers or shadow.group(1) not in tiers:
                problems.append(f"{writer} の回 {k}: 本番と影 {text!r}")
                continue
            if last is not None and last == main.group(1):
                problems.append(f"{writer} の回 {k}: 前の対の実行と同じ本番 {last}")
            last = main.group(1)
    return problems


def reference_problems(source: str, spec_exit: str, skill: str) -> list[str]:
    problems = []
    ns: dict = {}
    for name in ("JUDGES_COLUMNS", "PAIRED_COLUMNS", "ROLES", "REPORTED", "SCORES", "INTERVAL", "SHADOW_JUDGE"):
        m = re.search(rf"^{name} = (.+)$", source, re.M)
        if not m:
            problems.append(f"本体に {name} が無い")
            continue
        ns[name] = eval(m.group(1), {})  # 本体の定数の行（リテラル）だけを読む
    section = spec_exit.split("### 判定役の記録の表", 1)[-1].split("\n## ", 1)[0] if "### 判定役の記録の表" in spec_exit else ""
    if not section:
        problems.append("spec-exit.md に「判定役の記録の表」の節が無い")
    for key in ("JUDGES_COLUMNS", "PAIRED_COLUMNS"):
        if key in ns and f"`{','.join(ns[key])}`" not in section:
            problems.append(f"spec-exit.md の節に {key} の見出しの行が無い")
    for key in ("ROLES", "REPORTED", "SCORES"):
        for v in ns.get(key, ()):
            if f"`{v}`" not in section:
                problems.append(f"spec-exit.md の節に {key} の値 `{v}` が無い")
    if "INTERVAL" in ns and f"{ns['INTERVAL']} の倍数" not in section:
        problems.append("spec-exit.md の節に対の実行の間隔が無い")
    if "SHADOW_JUDGE" in ns and f"`{ns['SHADOW_JUDGE']}`" not in section:
        problems.append("spec-exit.md の節に影を足す判定役が無い")
    if "`judge-runs.py`" not in section:
        problems.append("spec-exit.md の節が本体を指さない")
    for phrase, what in (("judge-runs.py plan", "対の実行の回の決め方"), ("hand-back は 1 行", "影の報告の書き方"),
                         ("影の報告を開かない", "本番の振り分けとの分け方"), ("judge-runs.py blind", "commit の後の突き合わせ"),
                         ("judge-runs.py usage", "モデルとトークンの記録")):
        if phrase not in skill:
            problems.append(f"spec-review の SKILL.md に{what}（{phrase}）が無い")
    return problems


def main() -> int:
    source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="judge-runs-test-") as tmp:
        root = Path(tmp)
        home = root / "home"
        home.mkdir()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
        scripts = root / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        print("試料")
        for i, (name, case) in enumerate(CASES.items()):
            result = run_one(scripts / TARGET, root / f"c{i}", case, env)
            check(f"試料: {name}", as_expected(case, result), f"期待 {case['code']}・{case['has']!r} / 実際 {result[0]}・{result[1][-600:]!r}・{result[2]!r}")
        print(f"  {len(CASES)} 件 OK")

        print("対の実行の性質（回 1〜40・書き手 4 つ）")
        problems = plan_property(scripts / TARGET, root, env)
        check("性質が成り立つ", not problems, "; ".join(problems[:5]))
        broken = root / "broken"
        shutil.copytree(scripts, broken)
        (broken / TARGET).write_text(source.replace("if p % 2 == 1 else", "if True else", 1), encoding="utf-8")
        check("入れ替えない本体で性質が破れる（陽性対照）", plan_property(broken / TARGET, root, env) != [])
        print("  OK")

        print("原本との突き合わせ")
        spec_exit = SPEC_EXIT.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        problems = reference_problems(source, spec_exit, skill)
        check("本体と references・SKILL.md が一致する", not problems, "; ".join(problems))
        check("崩した見出しで突き合わせが落ちる（陽性対照）",
              reference_problems(source.replace('"出力トークン", "秒"]', '"出力トークン", "時間"]', 1), spec_exit, skill) != [])
        check("SKILL.md から影の分け方を消すと落ちる（陽性対照）", reference_problems(source, spec_exit, skill.replace("影の報告を開かない", "")) != [])
        print("  OK")

        print("変異テスト")
        rows = source.split("守ること:", 1)[1].split("守らないもの:", 1)[0]
        promised = len([l for l in rows.splitlines() if l.startswith("| ") and not l.startswith("| 守ること") and not l.startswith("| ---")])
        check(f"変異の数（{len(MUTATIONS)}）が守ることの行の数（{promised}）以上", len(MUTATIONS) >= promised)
        for name, before, after, killer in MUTATIONS:
            check(f"壊す箇所がちょうど 1 回: {name}", source.count(before) == 1, f"{source.count(before)} 回: {before!r}")
            mutated = root / "mutated"
            if mutated.exists():
                shutil.rmtree(mutated)
            shutil.copytree(scripts, mutated)
            text = source.replace(before, after)
            if "SECRET_LEAK" in after:
                text = text.replace("NO_RECORD = ", f"SECRET_LEAK = {SECRET!r}\nNO_RECORD = ", 1)
            (mutated / TARGET).write_text(text, encoding="utf-8")
            case = CASES[killer]
            original = run_one(scripts / TARGET, root / "orig", case, env)
            result = run_one(mutated / TARGET, root / "mut", case, env)
            check(f"変異の前は期待どおり: {name}", as_expected(case, original))
            check(f"変異を殺す（期待から外れる）: {name} ← {killer}", not as_expected(case, result), f"{result[0]} {result[1][-300:]!r}")
        print(f"  変異 {len(MUTATIONS)} 件 OK")
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print(f"NG: {e}")
        sys.exit(1)
