#!/usr/bin/env python3
"""`formal-baseline.py`（形式検査のモデルの書く場所と形の確かめ。#1031）の回帰テスト。

    python3 scripts/test-formal-baseline.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-check-frozen.py` と同じ形。

見るもの:

1. **`target`**: 作業中の版（番号が最大の版）の書く場所を出す。**作業中の版がリリース済みなら 3 で書く場所を出さない**。
   前の版だけがリリース済みなら書ける（陽性対照）。命名に合わないタグは数えない。版が無い・版の番号が欠ける・git でない・
   **浅い clone**（同じ元からの深い clone では判定できることを陽性対照にする）は 2。サブディレクトリから呼んでも根で決める。
2. **`check`**: 形どおりのディレクトリは 0（陽性対照）。**一覧に無いファイル（TLC の `states/` など）・一覧のファイルが無い・symlink・
   項目の欠け・空・2 行・`結果` が `判定できなかった`・`前回のモデル` の値・バッククォートの無い一覧・パスを含む名前・`README.md` を一覧に入れる・
   名前の形・置き場所**は 1。ディレクトリが無い・`README.md` が無いは 2。
3. **本体の記録の項目・`結果` と `前回のモデル` の値が `references/tree.md` の「形式検査のモデル」の表と一致する**（写しのずれ）。
4. **`check-findings-csv.py` が `モデルの保存` の行を実行の行と読まない**（`抜けた` の行は読む——陽性対照）。
5. **`cleanup`**（#1601）: 一時ディレクトリ（試料ごとに `TMPDIR` を差し替える）の下のディレクトリは消して 0（陽性対照）。**一時ディレクトリの外・そのもの・途中の symlink で外を指す先・
   相対パス・symlink・ファイル・リポジトリを含むもの・リポジトリの中（サブディレクトリから呼んでも根で決める）・`HOME` を含むもの・`HOME` の中**は消さずに名指しして 1、
   消さないパスが混ざってもほかは消す、消し切れない（書けない親）・在るのに辿れない（親が読めない）は名指しして 1、無いパス（途中が通常のファイルのパスを含む）は 0、パスを渡さなければ 2。**試料ごとに、走らせた後にどのパスが残ったかも突き合わせる**。
   **正本の根の `build/formal-*`（#1981）**: `--build` で掃いて・明示のパスで渡して消える（陽性対照）。`build/` のほかの名前・`build/formal`・ファイル・入れ子の `build/`・
   追跡されたファイルを含むもの・symlink・symlink の `build/`（明示のパスも）・git でない根は消さずに名指しして 1、`build/` が無ければ 0、サブディレクトリから呼んでも根の `build/` を掃く。
   `build/` の中を読めなくても、渡した一時ディレクトリの下のパスは消して 1。`build/` を辿れなければ子を `消せなかった:` で名指しして 1（「無かった」と言わない）。
   大文字小文字だけ違う綴りで渡された追跡されたディレクトリも消さない。
6. **想定外の例外は 2 で、トレースバックの 1 にしない。`-OO`（docstring が無い）で引数なしに呼んでも 2**（#286 と同じ形）。
7. **リポジトリの外で単体で動く**——プラグインの `scripts/` を一時ディレクトリに写し、`python3 -I` で走らせる（全部の試料がこの形で走る）。
8. **書く側が Formal Checker の作業場所を名指さない**（#2012）: spec-review・formal-baseline・autopilot の `SKILL.md` と `agents/*.md` に `build/formal-c<…`・`build/formal-c<数字>` の形が無く、
   置き場所を渡さない行・届かなかったレビューも掃く行・判定役が名指しに従わない行が在る。名指しを植える・行を消すと赤になる（陽性対照）。
   `cleanup --build` に掃く `build/formal-*` の子を渡すと 0 で全部消え、`--build` なしなら今までどおり 1、親が消えなければ 1、symlink の候補の子と、子を指す symlink そのものは受け持たない。
   既定の `$TMPDIR` の場所と、書けないときの `build/formal-<対象>-XXXXXX` を `--build` で渡すと 0。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに作り、`HOME` と `GIT_CONFIG_GLOBAL` を差し替えて利用者の git 設定を読まない。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめ、**壊す前の本体では同じ試料が期待どおりであること**（陽性対照）を全試料の回で見る。
変異の数は本体の docstring の「守ること」の行の数以上であることも見る。
"""
from __future__ import annotations

import importlib.util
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
TARGET = "formal-baseline.py"
REFERENCE = PLUGIN / "references" / "tree.md"

V1 = "docs/v1/shared/qa.csv"
V2 = "docs/v2/shared/qa.csv"
V3 = "docs/v3/shared/qa.csv"

# ---- target の試料。手順: ("w", パス, 中身) 書いて add／("c",) commit／("t", 名前) タグ／("shallow",)・("deep",) clone し直す／
# ("arg", 根からのパス) --repo に渡す。None なら git でないディレクトリ
Steps = list[tuple[str, ...]] | None
TARGET_CASES: list[tuple[str, Steps, int, str]] = [
    ("v1 が作業中", [("w", V1, "a\n"), ("c",)], 0, "書く場所: docs/v1/spec/formal/<対象>/"),
    ("v1 は保存したモデルも同じ場所", [("w", V1, "a\n"), ("c",)], 0, "保存したモデルを探す場所: docs/v1/spec/formal/"),
    ("リリース済みの v1", [("w", V1, "a\n"), ("c",), ("t", "release-v1")], 3, "作業中の版 v1 はリリース済み"),
    ("v2 が作業中", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("w", V2, "b\n"), ("c",)], 0,
     "書く場所: docs/v2/spec/formal/<対象>/"),
    ("v2 は重ね合わせた全体から探す", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("w", V2, "b\n"), ("c",)], 0,
     "build/merged/spec/formal/"),
    ("リリース済みの v2", [("w", V1, "a\n"), ("w", V2, "b\n"), ("c",), ("t", "release-v2")], 3, "次の版（docs/v3/）"),
    ("命名に合わないタグを数えない", [("w", V1, "a\n"), ("c",), ("t", "release-v01"), ("t", "release-v1-fix")], 0,
     "書く場所: docs/v1/"),
    ("サブディレクトリから", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("arg", "docs")], 3, "リリース済み"),
    ("版が無い", [("w", "docs/README.md", "a\n"), ("c",)], 2, "版（v<n>）が 1 つも無い"),
    ("docs が無い", [("w", "README.md", "a\n"), ("c",)], 2, "版（v<n>）が 1 つも無い"),
    ("版の番号が欠ける", [("w", V1, "a\n"), ("w", V3, "c\n"), ("c",)], 2, "版の決まりに反する"),
    ("浅い clone", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("shallow",)], 2, "浅い clone"),
    # 陽性対照: 同じ元から履歴とタグをすべて取った clone は判定できる
    ("深い clone", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("deep",)], 3, "リリース済み"),
    ("git でない", None, 2, "git の作業ツリーでない"),
    # タグを取っていない clone（--no-tags）・あとで付いて取っていないタグは、取り直してから見る（#1031 の 1 パス目）
    ("--no-tags の clone", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("notags",)], 3, "リリース済み"),
    ("取っていないタグ", [("w", V1, "a\n"), ("c",), ("deep",), ("ts", "release-v1")], 3, "リリース済み"),
    ("取り直せない", [("w", V1, "a\n"), ("c",), ("t", "release-v1"), ("deep",), ("rmsrc",)], 2, "のタグを読めない"),
    # 手元にだけあるタグを消さない——利用者の fetch.prune・fetch.pruneTags で fetch がタグを消す（#1031 の 2 パス目）
    ("prune の設定でも手元のタグを見る", [("w", V1, "a\n"), ("c",), ("deep",), ("prune",), ("t", "release-v1")], 3, "リリース済み"),
    # 陽性対照: 取っていないタグが無ければ、取り直しても書ける
    ("取り直しても書ける", [("w", V1, "a\n"), ("c",), ("deep",)], 0, "書く場所: docs/v1/"),
]

# ---- check の試料
ITEMS = {
    "対象": "`spec/order.md:12` の取り消しのフロー",
    "検査器": "TLC 2.19",
    "構成の大きさ": "書き手 2・利用者 1",
    "結果": "反例なし",
    "性質": "`NoDouble` `spec/order.md:12` 取り消しは、同じ注文に 2 回は効かない",
    "陽性対照": "排他を外すと 2 重の取り消しの反例が出た",
    "置いた前提": "なし",
    "前回のモデル": "無かった",
    "モデルのファイル": "`order.tla`・`order.cfg`",
    "残した回": "v1・2026-11-14・`モデルの保存`（回 3）",
}
MODEL_FILES = {"order.tla": "---- MODULE order ----\n====\n", "order.cfg": "INIT Init\nINVARIANT NoDouble\n"}
# 性質の根拠の仕様（#1949）——build_check が docs/v1/spec/order.md に置く（20 行）
SPEC_TEXT = "".join(f"仕様の {i} 行目\n" for i in range(1, 21))


SYNC_FILES = {"order.tla": "---- MODULE order ----\nCancel ==\n  x' = 1\nPay(o) == x' = o\n====\n", "order.cfg": "INIT Init\nINVARIANT NoDouble\n"}
MAPPING = "`Cancel` → `app/orders.py::cancel`、`Pay` → `app/pay.py::Payment.pay`"


def sync_rows(mapping: str, commit: str) -> str:
    return f"| 実装の対応 | {mapping} |\n| 対応を確かめたコミット | {commit} |\n"


def readme(drop: tuple[str, ...] = (), **over: str) -> str:
    rows = ["| 項目 | 記録 |", "| --- | --- |"]
    for item, value in ITEMS.items():
        if item in drop:
            continue
        rows.append(f"| {item} | {over.get(item, value)} |")
    if "環境の仮定" in over:  # 任意の項目（#1951）——ITEMS の試料には置かず、書くときだけ足す
        rows.append(f"| 環境の仮定 | {over['環境の仮定']} |")
    return "# order-cancel\n\n" + "\n".join(rows) + "\n"


def props(value: str, cfg: str = "INIT Init\nINVARIANT NoDouble\n", models: str = "`order.tla`・`order.cfg`", extra: dict[str, str] | None = None) -> dict[str, str | None]:
    """`性質` の行を `value` にした試料のファイル（#1949）。本体の設定は `cfg`。"""
    return {"README.md": readme(**{"性質": value, "モデルのファイル": models}), **MODEL_FILES, "order.cfg": cfg, **(extra or {})}


def reach(controls: str = "`broken.tla`・`broken.cfg`", reaches: str = "`reach.tla`・`reach.cfg`", extra: str = "") -> dict[str, str | None]:
    """陽性対照（`broken`）と到達の確かめ（`reach`）を持つ試料のファイル（#1949）。"""
    text = readme() + f"| 陽性対照のファイル | {controls} |\n| 到達の確かめのファイル | {reaches} |\n" + extra
    return {"README.md": text, **MODEL_FILES, "broken.tla": "x", "broken.cfg": "x", "reach.tla": "x", "reach.cfg": "x"}


def weight(value: str, models: str = "`order.tla`・`order.cfg`", extra: dict[str, str] | None = None) -> dict[str, str | None]:
    """陽性対照（`broken`）と `検査の重さ` の行を持つ試料のファイル（#1903）。"""
    text = readme(**{"モデルのファイル": models}) + "| 陽性対照のファイル | `broken.tla`・`broken.cfg` |\n" + f"| 検査の重さ | {value} |\n"
    return {"README.md": text, **MODEL_FILES, "broken.tla": "x", "broken.cfg": "x", **(extra or {})}


# (名前, 対象のディレクトリの根からのパス, {ディレクトリからの相対パス: 中身（None なら order.tla への symlink）}, 期待する終了コード, 出力の文字列)
GOOD_DIR = "docs/v1/spec/formal/order-cancel"
CheckCase = tuple[str, str, dict[str, str | None] | None, int, str]
CHECK_CASES: list[CheckCase] = [
    ("形どおり", GOOD_DIR, {"README.md": readme(), **MODEL_FILES}, 0, "形どおり（モデルのファイル 2 件・陽性対照のファイル 0 件・到達の確かめのファイル 0 件・図の対応のファイル 0 件・状態遷移図のファイル 0 件）"),
    # 陽性対照のファイル（#1044。任意の項目）
    ("陽性対照のファイルの行が無い", GOOD_DIR, {"README.md": readme(), **MODEL_FILES}, 0, "陽性対照のファイル 0 件"),
    ("陽性対照のファイルが残る", GOOD_DIR, {"README.md": readme() + "| 陽性対照のファイル | `broken.tla`・`broken.cfg` |\n", **MODEL_FILES,
                                         "broken.tla": "x", "broken.cfg": "x"}, 0, "形どおり（モデルのファイル 2 件・陽性対照のファイル 2 件・"),
    # 環境の仮定（#1951）——任意。行があれば `なし` か `<種類>` <1 文> の並び
    ("環境の仮定の行が無い", GOOD_DIR, {"README.md": readme(), **MODEL_FILES}, 0, "形どおり"),
    ("環境の仮定が なし", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "なし"}), **MODEL_FILES}, 0, "形どおり"),
    ("環境の仮定が 4 種類", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "`原子性` 確認と引き当ては 1 つのトランザクション、`並行の数` 書き手は 2 まで、`失敗のしかた` 途中で落ちない、`順序` 届いた順に処理する"}), **MODEL_FILES}, 0, "形どおり"),
    ("環境の仮定の 1 文の中の読点", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "`原子性` 確認、引き当て、確定は 1 つのトランザクション"}), **MODEL_FILES}, 0, "形どおり"),
    ("環境の仮定の種類が外", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "`速度` 速い"}), **MODEL_FILES}, 1, "環境の仮定が `なし` か"),
    ("環境の仮定の文が無い", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "`原子性`"}), **MODEL_FILES}, 1, "環境の仮定が `なし` か"),
    ("環境の仮定を地の文で書く", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "原子的であること"}), **MODEL_FILES}, 1, "環境の仮定が `なし` か"),
    ("環境の仮定の同じ項が 2 回", GOOD_DIR, {"README.md": readme(**{"環境の仮定": "`原子性` 同じ、`原子性` 同じ"}), **MODEL_FILES}, 1, "環境の仮定が `なし` か"),
    # 性質（#1949）——名前・根拠の `ファイル:行`・1 文。根拠は版のディレクトリからの相対パスで、作業中の版から前の版へ探す
    ("性質の行が無い", GOOD_DIR, {"README.md": readme(drop=("性質",)), **MODEL_FILES}, 1, "項目「性質」の行が無い"),
    ("性質の形が違う", GOOD_DIR, props("`NoDouble` spec/order.md:12 取り消しは 1 回"), 1, "性質の項が `<名前>` `<ファイル>:<行>` <1 文> の形でない"),
    ("性質の 1 文が無い", GOOD_DIR, props("`NoDouble` `spec/order.md:12`"), 1, "の形でない"),
    ("性質の根拠のファイルが無い", GOOD_DIR, props("`NoDouble` `spec/missing.md:3` 取り消しは 1 回"), 1, "根拠 spec/missing.md:3 のファイルが無い"),
    ("性質の根拠の行が無い", GOOD_DIR, props("`NoDouble` `spec/order.md:21` 取り消しは 1 回"), 1, "根拠 spec/order.md:21 の行が無い（order.md は 20 行）"),
    ("性質の根拠の最後の行", GOOD_DIR, props("`NoDouble` `spec/order.md:20` 取り消しは 1 回"), 0, "形どおり"),
    ("性質の根拠がモデルの置き場所", GOOD_DIR, props("`NoDouble` `spec/formal/order-cancel/order.tla:1` 取り消しは 1 回"), 1, "モデルの置き場所（spec/formal/）の中"),
    ("性質の根拠が正規の相対パスでない", GOOD_DIR, props("`NoDouble` `spec/./order.md:12` 取り消しは 1 回"), 1, "正規の相対パスでない"),
    ("性質の根拠は前の版でもよい", "docs/v2/spec/formal/order-cancel", {"README.md": readme(), **MODEL_FILES}, 0, "形どおり"),
    ("性質が 2 回", GOOD_DIR, props("`NoDouble` `spec/order.md:12` 取り消しは 1 回、`NoDouble` `spec/order.md:13` もう 1 回"), 1, "性質に「NoDouble」が 2 回ある"),
    ("設定が検査する性質が記録に無い（欠け）", GOOD_DIR, props("`NoDouble` `spec/order.md:12` 取り消しは 1 回", cfg="INIT Init\nINVARIANTS NoDouble Trivial\n"), 1,
     "本体の設定（.cfg）が検査する性質「Trivial」が性質の行に無い"),
    ("記録の性質を設定が検査しない", GOOD_DIR, props("`NoDouble` `spec/order.md:12` 取り消しは 1 回、`Extra` `spec/order.md:13` 足した"), 1,
     "性質「Extra」を本体の設定（.cfg）が検査していない"),
    ("1 文の中の読点で割らない", GOOD_DIR, props("`NoDouble` `spec/order.md:12` 取り消しは、同じ注文に、2 回は効かない"), 0, "形どおり"),
    ("時相の性質も照らす", GOOD_DIR, props("`NoDouble` `spec/order.md:12` 1 回、`Done` `spec/order.md:14` いつか終わる",
                                       cfg="SPECIFICATION Spec\nINVARIANT NoDouble\nPROPERTY Done\n"), 0, "形どおり"),
    ("注釈の中の性質は数えない", GOOD_DIR, props("`NoDouble` `spec/order.md:12` 1 回", cfg="INIT Init\nINVARIANT NoDouble \\* Trivial\n(* INVARIANT Old *)\n"), 0, "形どおり"),
    ("TLC でない対象は設定と照らさない", GOOD_DIR, {"README.md": readme(**{"性質": "`CanDelete` `spec/order.md:5` 管理者だけが消せる", "モデルのファイル": "`perm.als`"}),
                                       "perm.als": "sig A {}"}, 0, "形どおり"),
    # 到達の確かめのファイル（#1949。任意の項目）——陽性対照の一覧と分ける
    ("到達の確かめのファイルが残る", GOOD_DIR, reach(), 0, "陽性対照のファイル 2 件・到達の確かめのファイル 2 件・"),
    ("到達の確かめを陽性対照にも書く", GOOD_DIR, reach(controls="`broken.tla`・`broken.cfg`・`reach.tla`・`reach.cfg`"), 1,
     "「reach.tla」が到達の確かめのファイルと陽性対照のファイルの両方にある"),
    ("到達の確かめを本体にも書く", GOOD_DIR, {**reach(), "README.md": reach()["README.md"].replace("| `order.tla`・`order.cfg` |", "| `order.tla`・`order.cfg`・`reach.tla`・`reach.cfg` |")}, 1,
     "「reach.cfg」が到達の確かめのファイルとモデルのファイルの両方にある"),
    ("検査の重さに到達の確かめ", GOOD_DIR, reach(extra="| 検査の重さ | `order.tla` 12 状態・1 秒、`broken.tla` 3 状態・1 秒、`reach.tla` 2 状態・1 秒 |\n"), 0, "形どおり"),
    ("検査の重さに到達の確かめが無い", GOOD_DIR, reach(extra="| 検査の重さ | `order.tla` 12 状態・1 秒、`broken.tla` 3 状態・1 秒 |\n"), 1, "検査の重さに TLC の「reach.tla」が無い"),
    # 図の対応と状態遷移図（#1177。任意の項目）
    ("図の対応と状態遷移図が残る", GOOD_DIR, {"README.md": readme() + "| 図の対応のファイル | `view.json` |\n| 状態遷移図のファイル | `statechart.md` |\n",
                                       **MODEL_FILES, "view.json": "{}", "statechart.md": "x"}, 0,
     "形どおり（モデルのファイル 2 件・陽性対照のファイル 0 件・到達の確かめのファイル 0 件・図の対応のファイル 1 件・状態遷移図のファイル 1 件）"),
    ("状態遷移図のファイルが無い", GOOD_DIR, {"README.md": readme() + "| 図の対応のファイル | `view.json` |\n| 状態遷移図のファイル | `statechart.md` |\n",
                                       **MODEL_FILES, "view.json": "{}"}, 1, "状態遷移図のファイル「statechart.md」がこのディレクトリの通常のファイルとして無い"),
    ("一覧に無い状態遷移図", GOOD_DIR, {"README.md": readme(), **MODEL_FILES, "statechart.md": "x"}, 1, "statechart.md: モデルのファイルの一覧に無い"),
    # 検査の重さ（#1903。任意の項目）——上限は check-formal-rerun.py の TIMEOUT（600）の半分の 300 秒
    ("検査の重さが形どおり", GOOD_DIR, weight("`order.tla` 12,480 状態・41 秒、`broken.tla` 310 状態・3 秒"), 0, "形どおり（モデルのファイル 2 件・陽性対照のファイル 2 件・"),
    ("検査の重さがちょうど半分", GOOD_DIR, weight("`order.tla` 159,600,000 状態・300 秒、`broken.tla` 310 状態・300.0 秒"), 0, "形どおり"),
    ("本体が半分を超える", GOOD_DIR, weight("`order.tla` 136,700,000 状態・300.5 秒、`broken.tla` 310 状態・3 秒"), 1,
     ("検査の重さの「order.tla」が 300.5 秒で、走らせ直しの既定の上限（check-formal-rerun.py の --timeout の既定 600 秒）の半分 300 秒を超える",)),
    ("陽性対照が半分を超える", GOOD_DIR, weight("`order.tla` 12,480 状態・41 秒、`broken.tla` 310 状態・301 秒"), 1, "検査の重さの「broken.tla」が 301 秒で"),
    ("検査の重さに本体が無い", GOOD_DIR, weight("`broken.tla` 310 状態・3 秒"), 1, "検査の重さに TLC の「order.tla」が無い"),
    ("検査の重さに一覧に無い名前", GOOD_DIR, weight("`order.tla` 12,480 状態・41 秒、`broken.tla` 310 状態・3 秒、`other.tla` 5 状態・1 秒"), 1,
     "検査の重さの「other.tla」は TLC の本体・陽性対照・到達の確かめでない"),
    ("検査の重さに .cfg の無い .tla", GOOD_DIR, weight("`order.tla` 12,480 状態・41 秒、`broken.tla` 310 状態・3 秒、`helper.tla` 5 状態・1 秒",
                                                  models="`order.tla`・`order.cfg`・`helper.tla`", extra={"helper.tla": "x"}), 1,
     "検査の重さの「helper.tla」は TLC の本体・陽性対照・到達の確かめでない"),
    ("検査の重さに 2 回", GOOD_DIR, weight("`order.tla` 12,480 状態・41 秒、`broken.tla` 310 状態・3 秒、`order.tla` 12,480 状態・41 秒"), 1,
     "検査の重さに「order.tla」が 2 回ある"),
    ("検査の重さの形が違う", GOOD_DIR, weight("`order.tla` 41 秒、`broken.tla` 310 状態・3 秒"), 1, "検査の重さの項が `<名前>.tla` <状態数> 状態・<秒> 秒 の形でない: '`order.tla` 41 秒'"),
    ("陽性対照のファイルが無い", GOOD_DIR, {"README.md": readme() + "| 陽性対照のファイル | `broken.tla`・`broken.cfg` |\n", **MODEL_FILES,
                                         "broken.tla": "x"}, 1, "陽性対照のファイル「broken.cfg」がこのディレクトリの通常のファイルとして無い"),
    ("陽性対照のファイルが空", GOOD_DIR, {"README.md": readme() + "| 陽性対照のファイル |  |\n", **MODEL_FILES}, 1, "項目「陽性対照のファイル」の記録が空"),
    ("states が残る", GOOD_DIR, {"README.md": readme(), **MODEL_FILES, "states/x.st": "x"}, 1, "states: モデルのファイルの一覧に無い"),
    ("出力のファイルが残る", GOOD_DIR, {"README.md": readme(), **MODEL_FILES, "tlc.out": "x"}, 1, "tlc.out: モデルのファイルの一覧に無い"),
    ("一覧のファイルが無い", GOOD_DIR, {"README.md": readme(), "order.tla": "x"}, 1, "「order.cfg」がこのディレクトリの通常のファイルとして無い"),
    ("一覧のファイルが symlink", GOOD_DIR, {"README.md": readme(), "order.tla": "x", "order.cfg": None}, 1,
     "「order.cfg」がこのディレクトリの通常のファイルとして無い"),
    ("陽性対照の行が無い", GOOD_DIR, {"README.md": readme(drop=("陽性対照",)), **MODEL_FILES}, 1, "項目「陽性対照」の行が無い"),
    ("置いた前提が空", GOOD_DIR, {"README.md": readme(置いた前提=""), **MODEL_FILES}, 1, "項目「置いた前提」の記録が空"),
    ("結果が 2 行", GOOD_DIR, {"README.md": readme() + "| 結果 | 反例あり |\n", **MODEL_FILES}, 1, "項目「結果」が 2 行ある"),
    ("結果が判定できなかった", GOOD_DIR, {"README.md": readme(結果="判定できなかった"), **MODEL_FILES}, 1, "結果が 反例なし／反例あり のどちらでもない"),
    ("結果の後ろに判定できなかった", GOOD_DIR, {"README.md": readme(結果="反例なしかは判定できなかった"), **MODEL_FILES}, 1,
     "結果が 反例なし／反例あり のどちらでもない"),
    ("前回のモデルの後ろに別の語", GOOD_DIR, {"README.md": readme(前回のモデル="直さず使ったかは不明"), **MODEL_FILES}, 1, "前回のモデルが"),
    ("前回のモデルに要約", GOOD_DIR, {"README.md": readme(前回のモデル="直して使った（排他を足した）"), **MODEL_FILES}, 0, "形どおり"),
    ("結果の要約の後ろに判定できなかった", GOOD_DIR, {"README.md": readme(結果="反例なし（N=3）かは判定できなかった"), **MODEL_FILES}, 1,
     "結果が 反例なし／反例あり のどちらでもない"),
    ("結果の要約が閉じない", GOOD_DIR, {"README.md": readme(結果="反例あり（2 重の取り消し"), **MODEL_FILES}, 1, "結果が 反例なし／反例あり のどちらでもない"),
    ("結果の要約が空", GOOD_DIR, {"README.md": readme(結果="反例あり（）"), **MODEL_FILES}, 1, "結果が 反例なし／反例あり のどちらでもない"),
    ("結果の要約に入れ子", GOOD_DIR, {"README.md": readme(結果="反例あり（2 重の取り消し（A と B））"), **MODEL_FILES}, 0, "形どおり"),
    ("結果が反例あり", GOOD_DIR, {"README.md": readme(結果="反例あり（2 重の取り消し）"), **MODEL_FILES}, 0, "形どおり"),
    ("前回のモデルが違う値", GOOD_DIR, {"README.md": readme(前回のモデル="新しく作った"), **MODEL_FILES}, 1, "前回のモデルが"),
    ("一覧にバッククォートが無い", GOOD_DIR, {"README.md": readme(モデルのファイル="order.tla・order.cfg"), **MODEL_FILES}, 1,
     "バッククォートで囲んだ名前が 1 つも無い"),
    ("一覧の名前にパス", GOOD_DIR, {"README.md": readme(モデルのファイル="`sub/order.tla`"), "sub/order.tla": "x"}, 1,
     "「sub/order.tla」はこのディレクトリのファイルの名前でない"),
    ("README を一覧に入れる", GOOD_DIR, {"README.md": readme(モデルのファイル="`README.md`")}, 1,
     "「README.md」はこのディレクトリのファイルの名前でない"),
    ("名前に大文字", "docs/v1/spec/formal/Order", {"README.md": readme(), **MODEL_FILES}, 1, "英小文字・数字・ハイフンだけでない"),
    ("置き場所が違う", "docs/v1/spec/models/order-cancel", {"README.md": readme(), **MODEL_FILES}, 1, "置き場所が spec/formal/<対象>/ でない"),
    # 実装との対応（#1178。任意の 2 行）
    ("対応が未実装", GOOD_DIR, {"README.md": readme() + sync_rows("未実装", "未実装"), **SYNC_FILES}, 0, "形どおり"),
    ("対応とコミット", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING, "abc1234"), **SYNC_FILES}, 0, "形どおり"),
    ("対応だけでコミットが無い", GOOD_DIR, {"README.md": readme() + "| 実装の対応 | 未実装 |\n", **SYNC_FILES}, 1,
     "「実装の対応」があるのに「対応を確かめたコミット」の行が無い"),
    ("片方だけ未実装", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING, "未実装"), **SYNC_FILES}, 1, "片方だけが「未実装」"),
    ("対応の形が違う", GOOD_DIR, {"README.md": readme() + sync_rows("Cancel → app/orders.py", "abc1234"), **SYNC_FILES}, 1,
     "を「、」で区切った形でもない"),
    ("本体が定義しない行為", GOOD_DIR, {"README.md": readme() + sync_rows("`Refund` → `app/refund.py::refund`", "abc1234"), **SYNC_FILES}, 1,
     "行為「Refund」を、モデルのファイルの本体（.tla）が定義していない"),
    # 両方の一覧に書いた陽性対照は本体に数えない（check-formal-rerun.py と同じ）
    ("陽性対照だけが定義する行為", GOOD_DIR, {"README.md": readme(モデルのファイル="`order.tla`・`order.cfg`・`broken.tla`・`broken.cfg`") + "| 陽性対照のファイル | `broken.tla`・`broken.cfg` |\n"
                                         + sync_rows("`Refund` → `app/refund.py::refund`", "abc1234"),
                                         **SYNC_FILES, "broken.tla": "Refund == TRUE\n", "broken.cfg": "x"}, 1,
     "行為「Refund」を、モデルのファイルの本体（.tla）が定義していない"),
    ("コミットが SHA でない", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING, "main"), **SYNC_FILES}, 1, "7〜40 桁の小文字の 16 進でもない"),
    ("行為が 2 回", GOOD_DIR, {"README.md": readme() + sync_rows("`Cancel` → `a.py::f`、`Cancel` → `b.py::g`", "abc1234"), **SYNC_FILES}, 1,
     "行為「Cancel」が 2 回ある"),
    # 1 パス目の指摘: パスの正規形・LOCAL の定義・設定が名指す名前
    ("対応のパスが正規でない", GOOD_DIR, {"README.md": readme() + sync_rows("`Cancel` → `./app/orders.py::cancel`", "abc1234"), **SYNC_FILES}, 1,
     "を「、」で区切った形でもない"),
    ("対応のパスに 2 重の区切り", GOOD_DIR, {"README.md": readme() + sync_rows("`Cancel` → `app//orders.py::cancel`", "abc1234"), **SYNC_FILES}, 1,
     "を「、」で区切った形でもない"),
    ("LOCAL の行為", GOOD_DIR, {"README.md": readme() + sync_rows("`Hidden` → `app/h.py::hidden`", "abc1234"),
                              **SYNC_FILES, "order.tla": SYNC_FILES["order.tla"].replace("====", "LOCAL Hidden == x' = 0\n====")}, 0, "形どおり"),
    ("設定が名指す名前を対応に挙げる", GOOD_DIR, {"README.md": readme() + sync_rows("`Init` → `app/orders.py::init`", "abc1234"),
                                      **SYNC_FILES, "order.tla": SYNC_FILES["order.tla"].replace("====", "Init == x = 0\n====")}, 1,
     "設定（.cfg）が名指す定義"),
    ("対応が空", GOOD_DIR, {"README.md": readme() + sync_rows("", "abc1234"), **SYNC_FILES}, 1, "項目「実装の対応」の記録が空"),
    # 2 パス目の反証: SPECIFICATION 形の設定で Spec が直に使う定義
    ("SPECIFICATION が使う Next を対応に挙げる", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING + "、`Next` → `app/orders.py::step`", "abc1234"),
                                                **SYNC_FILES, "order.cfg": "SPECIFICATION Spec\n",
                                                "order.tla": SYNC_FILES["order.tla"].replace("====", "Next == Cancel\nSpec == x = 0 /\\ [][Next]_x /\\ WF_x(Pay(1))\n====")}, 1,
     "SPECIFICATION が直に使う定義"),
    ("SPECIFICATION の公平性の行為を対応に挙げる", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING, "abc1234"),
                                                **SYNC_FILES, "order.cfg": "SPECIFICATION Spec\nINVARIANT NoDouble\n",
                                                "order.tla": SYNC_FILES["order.tla"].replace("====", "Next == Cancel\nSpec == x = 0 /\\ [][Next]_x /\\ WF_x(Pay(1))\n====")}, 0,
     "形どおり"),
    # 2 パス目の指摘: 注釈の中の定義・名前を読まない
    ("注釈の中だけで定義した行為", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING + "、`Refund` → `app/r.py::refund`", "abc1234"),
                                    **SYNC_FILES, "order.tla": SYNC_FILES["order.tla"].replace("====", "(*\nRefund == x' = 0\n*)\n====")}, 1,
     "行為「Refund」を、モデルのファイルの本体（.tla）が定義していない"),
    ("設定の注釈に行為の名前", GOOD_DIR, {"README.md": readme() + sync_rows(MAPPING, "abc1234"),
                                  **SYNC_FILES, "order.cfg": "\\* Cancel を回す\nINIT Init\nINVARIANT NoDouble\n"}, 0, "形どおり"),
    ("ディレクトリが無い", GOOD_DIR, None, 2, "ディレクトリでない"),
    ("README が無い", GOOD_DIR, dict(MODEL_FILES), 2, "README.md: 無い"),
]

# ---- cleanup の試料（#1601）。試料ごとの場所 K の下に tmp/（TMPDIR）・out/（一時ディレクトリの外）・repo/（git。既定の cwd）を作る。
# 鍵: make 作るディレクトリ・files 作るファイル・links (リンク, 先)・cwd（K からの相対。git init する場所は repo）・home（HOME を差し替える）・
# locked 書けなくするディレクトリ・args（`{K}` は K の絶対パス）・watch 走らせた後に在るかを見るパス。期待の文字列は全部が出力に含まれること。
CLEANUP_CASES: list[tuple[str, dict, int, tuple[str, ...]]] = [
    ("消せる", {"files": ["tmp/m1/states/x.st", "tmp/m2/tlc.out"], "args": ["{K}/tmp/m1", "{K}/tmp/m2"], "watch": ["tmp/m1", "tmp/m2"]}, 0,
     ("消した: {K}/tmp/m1", "消した: {K}/tmp/m2", "[在る] なし")),
    ("外のディレクトリ", {"make": ["out/m"], "args": ["{K}/out/m"], "watch": ["out/m"]}, 1,
     ("消さなかった: {K}/out/m（一時ディレクトリ（", "[在る] out/m")),
    ("一時ディレクトリそのもの", {"args": ["{K}/tmp"], "watch": ["tmp"]}, 1, ("消さなかった: {K}/tmp（一時ディレクトリそのものである）", "[在る] tmp")),
    ("途中の symlink で外を指す", {"make": ["out/sub"], "links": [("tmp/l", "out")], "args": ["{K}/tmp/l/sub"], "watch": ["out/sub"]}, 1,
     ("消さなかった: {K}/tmp/l/sub（一時ディレクトリ（", "[在る] out/sub")),
    ("相対パス", {"make": ["repo/rel"], "args": ["rel"], "watch": ["repo/rel"]}, 1, ("消さなかった: rel（絶対パスでない）", "[在る] repo/rel")),
    ("symlink", {"files": ["tmp/real/x"], "links": [("tmp/ln", "tmp/real")], "args": ["{K}/tmp/ln"], "watch": ["tmp/real", "tmp/ln"]}, 1,
     ("消さなかった: {K}/tmp/ln（symlink である）", "[在る] tmp/real,tmp/ln")),
    ("ファイル", {"files": ["tmp/f"], "args": ["{K}/tmp/f"], "watch": ["tmp/f"]}, 1, ("消さなかった: {K}/tmp/f（ディレクトリでない）", "[在る] tmp/f")),
    ("リポジトリを含む", {"git": "tmp/r/repo", "cwd": "tmp/r/repo", "args": ["{K}/tmp/r"], "watch": ["tmp/r/repo"]}, 1,
     ("消さなかった: {K}/tmp/r（リポジトリ（", "[在る] tmp/r/repo")),
    ("リポジトリの中", {"git": "tmp/r/repo", "cwd": "tmp/r/repo", "make": ["tmp/r/repo/sub"], "args": ["{K}/tmp/r/repo/sub"], "watch": ["tmp/r/repo/sub"]}, 1,
     ("消さなかった: {K}/tmp/r/repo/sub（リポジトリ（", "[在る] tmp/r/repo/sub")),
    ("サブディレクトリから呼んでも根を守る", {"git": "tmp/r/repo", "make": ["tmp/r/repo/a", "tmp/r/repo/b"], "cwd": "tmp/r/repo/a", "args": ["{K}/tmp/r/repo/b"],
                         "watch": ["tmp/r/repo/b"]}, 1, ("消さなかった: {K}/tmp/r/repo/b（リポジトリ（", "[在る] tmp/r/repo/b")),
    ("HOME を含む", {"make": ["tmp/h/home"], "home": "tmp/h/home", "args": ["{K}/tmp/h"], "watch": ["tmp/h/home"]}, 1,
     ("消さなかった: {K}/tmp/h（HOME（", "[在る] tmp/h/home")),
    ("HOME の中", {"make": ["tmp/h/docs"], "home": "tmp/h", "args": ["{K}/tmp/h/docs"], "watch": ["tmp/h/docs"]}, 1,
     ("消さなかった: {K}/tmp/h/docs（HOME（", "[在る] tmp/h/docs")),
    ("無いパス", {"args": ["{K}/tmp/gone"], "watch": []}, 0, ("無かった: {K}/tmp/gone",)),
    ("混ざる", {"make": ["out/m", "tmp/m"], "args": ["{K}/out/m", "{K}/tmp/m"], "watch": ["out/m", "tmp/m"]}, 1,
     ("消さなかった: {K}/out/m", "消した: {K}/tmp/m", "[在る] out/m")),
    ("消せない", {"files": ["tmp/m/locked/x"], "locked": "tmp/m/locked", "args": ["{K}/tmp/m"], "watch": ["tmp/m/locked/x"]}, 1,
     ("消せなかった: {K}/tmp/m（", "[在る] tmp/m/locked/x")),
    ("辿れない", {"files": ["tmp/p/m/states/x.st"], "locked": "tmp/p", "locked_mode": 0o000, "args": ["{K}/tmp/p/m"], "watch": ["tmp/p/m"]}, 1,
     ("消せなかった: {K}/tmp/p/m（", "[在る] tmp/p/m")),
    ("ファイルの下のパス", {"files": ["tmp/file"], "args": ["{K}/tmp/file/m"], "watch": ["tmp/file"]}, 0, ("無かった: {K}/tmp/file/m", "[在る] tmp/file")),
    ("パスが無い", {"args": [], "watch": []}, 2, ("the following arguments are required",)),
    # 正本の根の build/formal-*（#1981）。repo/ が根で、既定の cwd
    ("build を掃く", {"files": ["repo/build/formal-c1r1/states/x.st", "repo/build/formal-a-xyz/m.tla", "repo/build/spec-review/r1.md",
                              "repo/build/formal/keep", "repo/build/merged/a", "repo/build/formal-log.txt"], "args": ["--build"],
                    "watch": ["repo/build/formal-c1r1", "repo/build/formal-a-xyz", "repo/build/spec-review", "repo/build/formal", "repo/build/merged",
                              "repo/build/formal-log.txt"]}, 0,
     ("消した: {K}/repo/build/formal-a-xyz", "消した: {K}/repo/build/formal-c1r1",
      "[在る] repo/build/spec-review,repo/build/formal,repo/build/merged,repo/build/formal-log.txt")),
    ("build の明示のパス", {"files": ["repo/build/formal-m/x"], "args": ["{K}/repo/build/formal-m"], "watch": ["repo/build/formal-m"]}, 0,
     ("消した: {K}/repo/build/formal-m", "[在る] なし")),
    ("build のほかの名前を明示", {"files": ["repo/build/spec-review/r.md"], "args": ["{K}/repo/build/spec-review"], "watch": ["repo/build/spec-review"]}, 1,
     ("消さなかった: {K}/repo/build/spec-review（一時ディレクトリ（", "[在る] repo/build/spec-review")),
    ("build のファイル", {"files": ["repo/build/formal-file"], "args": ["{K}/repo/build/formal-file"], "watch": ["repo/build/formal-file"]}, 1,
     ("消さなかった: {K}/repo/build/formal-file（ディレクトリでない）", "[在る] repo/build/formal-file")),
    ("build の追跡されたもの", {"files": ["repo/build/formal-t/x", "repo/build/formal-u/y"], "tracked": ["build/formal-t/x"], "args": ["--build"],
                             "watch": ["repo/build/formal-t", "repo/build/formal-u"]}, 1,
     ("消さなかった: {K}/repo/build/formal-t（追跡されたファイルを含む）", "消した: {K}/repo/build/formal-u", "[在る] repo/build/formal-t")),
    ("build の symlink", {"make": ["out/o", "repo/build"], "links": [("repo/build/formal-l", "out/o")], "args": ["--build"], "watch": ["out/o", "repo/build/formal-l"]}, 1,
     ("消さなかった: {K}/repo/build/formal-l（symlink である）", "[在る] out/o,repo/build/formal-l")),
    ("build が symlink", {"make": ["out/b/formal-z"], "links": [("repo/build", "out/b")], "args": ["--build"], "watch": ["out/b/formal-z"]}, 1,
     ("消さなかった: {K}/repo/build（symlink である——掃かない）", "[在る] out/b/formal-z")),
    ("symlink の build の明示のパス", {"make": ["out/b/formal-z"], "links": [("repo/build", "out/b")], "args": ["{K}/repo/build/formal-z"], "watch": ["out/b/formal-z"]}, 1,
     ("消さなかった: {K}/repo/build/formal-z（一時ディレクトリ（", "[在る] out/b/formal-z")),
    ("build が無い", {"args": ["--build"], "watch": []}, 0, ("無かった: {K}/repo/build/formal-*",)),
    ("サブディレクトリから呼んでも根の build を掃く", {"files": ["repo/a/build/formal-x/f", "repo/build/formal-y/f"], "cwd": "repo/a", "args": ["--build"],
                                       "watch": ["repo/a/build/formal-x", "repo/build/formal-y"]}, 0,
     ("消した: {K}/repo/build/formal-y", "[在る] repo/a/build/formal-x")),
    ("入れ子の build の明示", {"files": ["repo/a/build/formal-x/f"], "args": ["{K}/repo/a/build/formal-x"], "watch": ["repo/a/build/formal-x"]}, 1,
     ("消さなかった: {K}/repo/a/build/formal-x（一時ディレクトリ（", "[在る] repo/a/build/formal-x")),
    ("build を読めなくても渡したパスは消す", {"files": ["repo/build/formal-z/f", "tmp/formal-m/states/x.st"], "locked": "repo/build", "locked_mode": 0o000,
                                  "args": ["--build", "{K}/tmp/formal-m"], "watch": ["tmp/formal-m", "repo/build/formal-z"]}, 1,
     ("消せなかった: {K}/repo/build（中を読めない——PermissionError）", "消した: {K}/tmp/formal-m", "[在る] repo/build/formal-z")),
    # 大文字小文字を区別しない FS（macOS）では formal-T は formal-t そのもの、区別する FS では別のディレクトリ——どちらでも追跡を見て断る
    ("大文字違いの追跡されたもの", {"files": ["repo/build/formal-t/x", "repo/build/formal-T/y"], "tracked": ["build/formal-t/x"],
                                "args": ["{K}/repo/build/formal-T"], "watch": ["repo/build/formal-t/x"]}, 1,
     ("消さなかった: {K}/repo/build/formal-T（追跡されたファイルを含む）", "[在る] repo/build/formal-t/x")),
    ("build を辿れない", {"files": ["repo/build/formal-c/f"], "locked": "repo/build", "locked_mode": 0o644, "args": ["--build"],
                        "watch": ["repo/build/formal-c"]}, 1,
     ("消せなかった: {K}/repo/build/formal-c（辿れない: ", "[在る] repo/build/formal-c")),
    ("git でない根", {"files": ["out/build/formal-q/f"], "cwd": "out", "args": ["--build"], "watch": ["out/build/formal-q"]}, 1,
     ("消さなかった: {K}/out/build/formal-q（git で追跡を確かめられない）", "[在る] out/build/formal-q")),
    # 掃きが受け持つ build/formal-* の子（#2012。#2003 の観測の形——書く側が作った場所の下に対象ごとのディレクトリ）
    ("build の子を --build で渡す", {"files": ["repo/build/formal-w/cloud-flow/states/x.st", "repo/build/formal-w/pc-flow/m.tla"],
                                  "args": ["--build", "{K}/repo/build/formal-w/cloud-flow", "{K}/repo/build/formal-w/pc-flow"],
                                  "watch": ["repo/build/formal-w"]}, 0,
     ("消した: {K}/repo/build/formal-w/cloud-flow（掃きで {K}/repo/build/formal-w ごと）",
      "消した: {K}/repo/build/formal-w/pc-flow（掃きで {K}/repo/build/formal-w ごと）", "消した: {K}/repo/build/formal-w", "[在る] なし")),
    ("build の子を --build なしで渡す", {"files": ["repo/build/formal-w/cloud-flow/states/x.st"], "args": ["{K}/repo/build/formal-w/cloud-flow"],
                                    "watch": ["repo/build/formal-w/cloud-flow"]}, 1,
     ("消さなかった: {K}/repo/build/formal-w/cloud-flow（一時ディレクトリ（", "[在る] repo/build/formal-w/cloud-flow")),
    ("build の子の親が追跡されている", {"files": ["repo/build/formal-t/x", "repo/build/formal-t/sub/y"], "tracked": ["build/formal-t/x"],
                                    "args": ["--build", "{K}/repo/build/formal-t/sub"], "watch": ["repo/build/formal-t/sub"]}, 1,
     ("消さなかった: {K}/repo/build/formal-t（追跡されたファイルを含む）", "消せなかった: {K}/repo/build/formal-t/sub（掃きの {K}/repo/build/formal-t が消えていない）",
      "[在る] repo/build/formal-t/sub")),
    ("build の symlink の子は受け持たない", {"make": ["out/o/sub", "repo/build"], "links": [("repo/build/formal-l", "out/o")],
                                      "args": ["--build", "{K}/repo/build/formal-l/sub"], "watch": ["out/o/sub"]}, 1,
     ("消さなかった: {K}/repo/build/formal-l（symlink である）", "消さなかった: {K}/repo/build/formal-l/sub（一時ディレクトリ（", "[在る] out/o/sub")),
    ("build の子を指す symlink は受け持たない", {"files": ["repo/build/formal-w/sub/x"], "links": [("tmp/link", "repo/build/formal-w/sub")],
                                           "args": ["--build", "{K}/tmp/link"], "watch": ["tmp/link", "repo/build/formal-w"]}, 1,
     ("消した: {K}/repo/build/formal-w\n", "消さなかった: {K}/tmp/link（symlink である）", "[在る] tmp/link")),
    # 判定役の既定の形（$TMPDIR に書ける）——正本の build/ に formal-* は無く、0 で消える（#2012）
    ("既定の TMPDIR の場所を --build で渡す", {"files": ["tmp/formal-pc-flow-Ab12Cd/states/x.st", "repo/build/spec-review/r1.md"],
                                         "args": ["--build", "{K}/tmp/formal-pc-flow-Ab12Cd"], "watch": ["tmp/formal-pc-flow-Ab12Cd", "repo/build/spec-review"]}, 0,
     ("消した: {K}/tmp/formal-pc-flow-Ab12Cd", "無かった: {K}/repo/build/formal-*", "[在る] repo/build/spec-review")),
    # 書けないときの判定役の形（#1981）を報告の場所として --build で渡す
    ("書けないときの場所を --build で渡す", {"files": ["repo/build/formal-pc-flow-Ab12Cd/states/x.st"],
                                       "args": ["--build", "{K}/repo/build/formal-pc-flow-Ab12Cd"], "watch": ["repo/build/formal-pc-flow-Ab12Cd"]}, 0,
     ("消した: {K}/repo/build/formal-pc-flow-Ab12Cd", "[在る] なし")),
]

# (名前, 壊す前, 壊した後, 殺すはずの試料の名前)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("環境の仮定の形を見ない", "    problems += check_assumptions(records)\n", "", "環境の仮定の種類が外"),
    ("環境の仮定の種類を問わない", 'ENV_ENTRY = re.compile(r"`(" + "|".join(ENV_KINDS) + r")`', 'ENV_ENTRY = re.compile(r"`([^`]+)`', "環境の仮定の種類が外"),
    ("環境の仮定の同じ項を通す", "        if entry in entries:\n            return None\n", "", "環境の仮定の同じ項が 2 回"),
    ("環境の仮定の読点で割る", 'ENV_SPLIT = re.compile(r"、\\s*(?=`(?:" + "|".join(ENV_KINDS) + r")`)")', 'ENV_SPLIT = re.compile(r"、")', "環境の仮定の 1 文の中の読点"),
    ("リリース済みでも書く", "    if number in released:\n", "    if False:\n", "リリース済みの v1"),
    # 性質（#1949）
    ("性質を記録の項目から外す", '"結果", "性質", "陽性対照"', '"結果", "陽性対照"', "性質の行が無い"),
    ("性質の形を見ない", "        match = PROPERTY_ENTRY.fullmatch(part.strip())\n        if not match:\n", "        match = PROPERTY_ENTRY.fullmatch(part.strip()) or re.match(r'`(\\w+)`\\s*(\\S+):(\\d+)\\s*(.*)', part.strip())\n        if not match:\n",
     "性質の形が違う"),
    ("根拠のファイルが無くても通す", '    return "のファイルが無い（作業中の版と前の版のどれにも）"', "    return None", "性質の根拠のファイルが無い"),
    ("根拠の行を見ない", "return None if line <= count else", "return None if True else", "性質の根拠の行が無い"),
    ("根拠の行を 1 つ少なく数える", "return None if line <= count else", "return None if line < count else", "性質の根拠の最後の行"),
    ("モデルの置き場所を根拠に通す", "    if path.startswith(versions.FORMAL_DIR):\n", "    if False:\n", "性質の根拠がモデルの置き場所"),
    ("正規でない根拠のパスを通す", "    if not normal_path(path):\n        return \"が正規", "    if False:\n        return \"が正規", "性質の根拠が正規の相対パスでない"),
    ("前の版を探さない", "range(int(number.group(1)), 0, -1)", "range(int(number.group(1)), int(number.group(1)) - 1, -1)", "性質の根拠は前の版でもよい"),
    ("2 回書いた性質を通す", "        if name in names:\n", "        if False:\n", "性質が 2 回"),
    ("設定の性質の欠けを通す", "        if name not in names:\n            problems.append(f\"{README}: 本体の設定", "        if False:\n            problems.append(f\"{README}: 本体の設定",
     "設定が検査する性質が記録に無い（欠け）"),
    ("設定が検査しない性質を通す", "            if name not in checked:\n", "            if False:\n", "記録の性質を設定が検査しない"),
    ("1 文の中の読点で割る", 'PROPERTY_SPLIT = re.compile(r"、\\s*(?=`)")', 'PROPERTY_SPLIT = re.compile(r"、")', "1 文の中の読点で割らない"),
    ("時相の性質を数えない", 'else temporal if word.startswith("PROPERT") else None', 'else None', "時相の性質も照らす"),
    ("設定の注釈の中の性質も数える", "strip_comments(cfg)):", "cfg):", "注釈の中の性質は数えない"),
    ("TLC でない対象も設定と照らす", "    if bodies:\n        for name in names:\n", "    if True:\n        for name in names:\n", "TLC でない対象は設定と照らさない"),
    # 到達の確かめ（#1949）
    ("到達の確かめと陽性対照の重なりを通す", '    for item in ("モデルのファイル", "陽性対照のファイル"):\n', "    for item in ():\n", "到達の確かめを陽性対照にも書く"),
    ("到達の確かめを一覧のファイルに数えない", 'LISTS = ("モデルのファイル", "陽性対照のファイル", "到達の確かめのファイル",', 'LISTS = ("モデルのファイル", "陽性対照のファイル",', "到達の確かめのファイルが残る"),
    ("検査の重さに到達の確かめを入れない", "    expected = {f\"{n}.tla\" for n in bodies + controls + rerun.tlc_reaches(records)}\n", "    expected = {f\"{n}.tla\" for n in bodies + controls}\n", "検査の重さに到達の確かめ"),
    ("最初の版に書く", "number = found[-1][0]", "number = found[0][0]", "v2 が作業中"),
    ("版の決まりの違反を通す", "    if problems:\n        return 2, problems + [", "    if False:\n        return 2, problems + [", "版の番号が欠ける"),
    ("版が無いのを通す", "    if not found:\n        return 2, [f\"{docs}", "    if False:\n        return 2, [f\"{docs}", "版が無い"),
    ("浅い clone を通す", 'if shallow.returncode != 0 or shallow.stdout.strip() == "true":', "if shallow.returncode != 0:", "浅い clone"),
    ("一覧に無いファイルを通す", "        if entry != README and entry not in listed:\n", "        if False:\n", "states が残る"),
    ("一覧のファイルが無いのを通す", "elif path.is_symlink() or not path.is_file():", "elif path.is_symlink():", "一覧のファイルが無い"),
    ("symlink を通す", "elif path.is_symlink() or not path.is_file():", "elif not path.is_file():", "一覧のファイルが symlink"),
    ("項目の欠けを通す", "        if item not in records:\n            if item not in OPTIONAL:\n", "        if item not in records:\n            if False:\n", "陽性対照の行が無い"),
    # 任意の項目（#1044）: 行が無いのは通し、書いた一覧のファイルは見る
    ("任意の項目も欠けを落とす", "            if item not in OPTIONAL:\n", "            if True:\n", "陽性対照のファイルの行が無い"),
    ("空の記録を通す", "        elif not records[item]:\n", "        elif False:\n", "置いた前提が空"),
    ("2 行ある項目を通す", '            problems.append(f"{readme}: 項目「{item}」が 2 行ある")\n', "            pass\n", "結果が 2 行"),
    ("判定できなかったを通す", "    if result and not one_of(result, RESULTS):\n", "    if False:\n", "結果が判定できなかった"),
    ("前回のモデルの値を通す", "    if previous and not one_of(previous, PREVIOUS):\n", "    if False:\n", "前回のモデルが違う値"),
    ("前方一致に戻す", "    for a in allowed:\n        if value == a:", "    for a in allowed:\n        if value.startswith(a):",
     "結果の後ろに判定できなかった"),
    ("閉じた後ろの語を通す", 'summary[0] == "（" and closes_at_end(summary)', 'summary[0] == "（"', "結果の要約の後ろに判定できなかった"),
    ("閉じない要約を通す", "            return i == len(summary) - 1\n    return False", "            return i == len(summary) - 1\n    return True",
     "結果の要約が閉じない"),
    ("空の要約を通す", "if len(summary) > 2 and", "if len(summary) > 1 and", "結果の要約が空"),
    ("入れ子の要約を通さない", '        depth += {"（": 1, "）": -1}.get(ch, 0)', '        depth = 0 if ch == "）" else 1', "結果の要約に入れ子"),
    ("リモートのタグを訊かない", "    for remote in remotes.stdout.split():\n", "    for remote in []:\n", "取っていないタグ"),
    ("訊けなくても続ける", "        if asked.returncode != 0:\n", "        if False:\n", "取り直せない"),
    # 1 パス目の本体の形（タグを読む前に fetch --all --tags）を戻す
    ("fetch に戻す", '    listed = frozen.git(root, "tag", "--list")\n',
     '    subprocess.run(["git", "-C", str(root), "fetch", "--all", "--tags", "--quiet"], capture_output=True)\n'
     '    listed = frozen.git(root, "tag", "--list")\n', "prune の設定でも手元のタグを見る"),
    ("図の対応・状態遷移図を一覧に数えない", 'LISTS = ("モデルのファイル", "陽性対照のファイル", "到達の確かめのファイル", "図の対応のファイル", "状態遷移図のファイル")',
     'LISTS = ("モデルのファイル", "陽性対照のファイル", "到達の確かめのファイル")', "図の対応と状態遷移図が残る"),
    ("図の対応・状態遷移図の行の欠けを落とす", 'OPTIONAL = ("環境の仮定", "陽性対照のファイル", "到達の確かめのファイル", "図の対応のファイル", "状態遷移図のファイル",',
     'OPTIONAL = ("環境の仮定", "陽性対照のファイル", "到達の確かめのファイル",', "形どおり"),
    # 実装との対応（#1178）
    ("片方だけの対応を通す", "    if len(present) == 1:\n", "    if False:\n", "対応だけでコミットが無い"),
    ("未実装の食い違いを通す", "    if (mapping_value == UNIMPLEMENTED) != (commit_value == UNIMPLEMENTED):\n", "    if False:\n", "片方だけ未実装"),
    ("SHA でないコミットを通す", "    elif commit_value != UNIMPLEMENTED and not COMMIT.fullmatch(commit_value):\n", "    elif False:\n", "コミットが SHA でない"),
    ("対応の形を見ない", "    if mapping is None:\n", "    if False:\n", "対応の形が違う"),
    ("定義しない行為を通す", "            if texts and not any(defines(t, action) for t in texts):\n", "            if False:\n", "本体が定義しない行為"),
    ("陽性対照も本体に数える", 'n.endswith(".tla") and n not in controls]', 'n.endswith(".tla")]', "陽性対照だけが定義する行為"),
    ("2 回の行為を通す", "            if action in seen:\n", "            if False:\n", "行為が 2 回"),
    ("対応の 2 行を必須にする", '"検査の重さ", "実装の対応", "対応を確かめたコミット")\n# 実装との対応', '"検査の重さ")\n# 実装との対応', "形どおり"),
    # 検査の重さ（#1903）
    ("検査の重さの行の欠けを落とす", '"状態遷移図のファイル", "検査の重さ", "実装の対応", "対応を確かめたコミット")', '"状態遷移図のファイル", "実装の対応", "対応を確かめたコミット")', "形どおり"),
    ("検査の重さを見ない", "    problems += check_weight(records)\n", "", "本体が半分を超える"),
    ("上限を超えても通す", "        elif seconds > limit:\n", "        elif False:\n", "本体が半分を超える"),
    ("ちょうど半分で落とす", "        elif seconds > limit:\n", "        elif seconds >= limit:\n", "検査の重さがちょうど半分"),
    ("上限を半分にしない", "    limit = rerun.TIMEOUT / 2\n", "    limit = rerun.TIMEOUT\n", "本体が半分を超える"),
    ("陽性対照の重さを見ない", '    expected = {f"{n}.tla" for n in bodies + controls + rerun.tlc_reaches(records)}\n', '    expected = {f"{n}.tla" for n in bodies + rerun.tlc_reaches(records)}\n', "陽性対照が半分を超える"),
    ("重さの書き漏れを通す", "    for name in sorted(expected - seen):\n", "    for name in []:\n", "検査の重さに本体が無い"),
    ("本体でない名前を通す", "        if name not in expected:\n", "        if False:\n", "検査の重さに一覧に無い名前"),
    (".cfg の無い .tla も数える", '    expected = {f"{n}.tla" for n in bodies + controls + rerun.tlc_reaches(records)}\n',
     '    expected = {f"{n}.tla" for n in bodies + controls + rerun.tlc_reaches(records)} | {n for n in FILE.findall(records.get("モデルのファイル", "")) if n.endswith(".tla")}\n',
     "検査の重さに .cfg の無い .tla"),
    ("重さの 2 回を通す", "        if name in seen:\n", "        if False:\n", "検査の重さに 2 回"),
    ("重さの形の違いを通す", "        if not match:\n            problems.append(f\"{README}: {WEIGHT}", "        if not match:\n            0 and problems.append(f\"{README}: {WEIGHT}", "検査の重さの形が違う"),
    ("対応を確かめない", "    problems += check_sync(directory, records)\n", "", "片方だけ未実装"),
    ("引数つきの定義を読まない", r'\s*(\([^)]*\))?\s*==', r'\s*==', "対応とコミット"),
    ("正規でないパスを通す", "        if not m or not normal_path(m.group(2)):\n", "        if not m:\n", "対応のパスが正規でない"),
    ("LOCAL を読まない", r'rf"^(?:LOCAL\s+)?{re.escape(action)}', r'rf"^{re.escape(action)}', "LOCAL の行為"),
    ("Spec が直に使う定義を通す", "            elif action in spec_direct:\n", "            elif False:\n", "SPECIFICATION が使う Next を対応に挙げる"),
    ("公平性の中も Spec が使うと読む", "        if m and (i == 0 or", "        if False and (i == 0 or", "SPECIFICATION の公平性の行為を対応に挙げる"),
    ("注釈の中の定義を読む", 'strip_comments(text), re.MULTILINE) is not None', 'text, re.MULTILINE) is not None', "注釈の中だけで定義した行為"),
    ("設定の注釈を読む", 'named += strip_comments((directory / name).read_text(encoding="utf-8")) + "\\n"',
     'named += (directory / name).read_text(encoding="utf-8") + "\\n"', "設定の注釈に行為の名前"),
    ("設定が名指す名前を通す", '            if re.search(rf"\\b{re.escape(action)}\\b", named):\n', "            if False:\n", "設定が名指す名前を対応に挙げる"),
    ("バッククォートの無い一覧を通す", '        if records.get(item) and not names:\n', "        if False:\n", "一覧にバッククォートが無い"),
    ("陽性対照のファイルを一覧に足さない", "        listed += names\n", '        listed += names if item == "モデルのファイル" else []\n', "陽性対照のファイルが残る"),
    ("パスを含む名前を通す", 'if "/" in name or name in (README, ".", ".."):', 'if name in (README, ".", ".."):', "一覧の名前にパス"),
    ("README を一覧に入れるのを通す", 'if "/" in name or name in (README, ".", ".."):', 'if "/" in name:', "README を一覧に入れる"),
    ("名前の形を見ない", "    if not NAME.fullmatch(resolved.name):\n", "    if False:\n", "名前に大文字"),
    ("置き場所を見ない", '    if f"{resolved.parent.parent.name}/{resolved.parent.name}/" != versions.FORMAL_DIR:\n', "    if False:\n",
     "置き場所が違う"),
    ("ディレクトリでないのを 2 にしない", "    if not directory.is_dir():\n        return 2", "    if False:\n        return 2", "ディレクトリが無い"),
    ("README が無いのを 2 にしない", '    except FileNotFoundError:\n        raise Unjudged(f"{readme}: 無い")',
     "    except FileNotFoundError:\n        return {}, []", "README が無い"),
    # cleanup（#1601）
    ("一時ディレクトリの外を消す", "    if temp not in real.parents:\n", "    if False:\n", "外のディレクトリ"),
    ("一時ディレクトリそのものを消す", "    if temp not in real.parents:\n", "    if temp not in real.parents and real != temp:\n", "一時ディレクトリそのもの"),
    ("実体のパスで判定しない", "    real = Path(os.path.realpath(path))\n", "    real = Path(os.path.abspath(path))\n", "途中の symlink で外を指す"),
    ("相対パスを通す", "        if not path.is_absolute():\n", "        if False:\n", "相対パス"),
    ("symlink を辿る", '    if path.is_symlink():\n        return "symlink である"\n    if not path.is_dir():\n        return "ディレクトリでない"\n    real =',
     '    if not path.is_dir():\n        return "ディレクトリでない"\n    real =', "symlink"),
    ("ファイルを通す", '        return "ディレクトリでない"\n    real =', '        pass\n    real =', "ファイル"),
    ("リポジトリを含むものを消す", "_contains(real, repo_real) or _contains(repo_real, real)", "_contains(repo_real, real)", "リポジトリを含む"),
    ("リポジトリの中を消す", "_contains(real, repo_real) or _contains(repo_real, real)", "_contains(real, repo_real)", "リポジトリの中"),
    ("リポジトリの根を見ない", "        root = top.stdout.strip() if top.returncode == 0 and top.stdout.strip() else str(repo)\n",
     "        root = str(repo)\n", "サブディレクトリから呼んでも根を守る"),
    ("HOME を含むものを消す", "if _contains(real, home_real) or _contains(home_real, real):", "if _contains(home_real, real):", "HOME を含む"),
    ("HOME の中を消す", "if _contains(real, home_real) or _contains(home_real, real):", "if _contains(real, home_real):", "HOME の中"),
    ("消し切れないのを 0 にする", "        except OSError as e:\n            code = 1\n", "        except OSError as e:\n            code = 0\n", "消せない"),
    ("無いパスで止まる", '            lines.append(f"無かった: {raw}")\n', '            code = 1\n            lines.append(f"無かった: {raw}")\n', "無いパス"),
    ("辿れないのを無かったにする", "                absent = _absent(path)\n            except OSError as e:", "                absent = not os.path.lexists(path)\n            except OSError as e:", "辿れない"),
    ("ファイルの下のパスを辿れないにする", "    except (FileNotFoundError, NotADirectoryError):\n        return True", "    except FileNotFoundError:\n        return True", "ファイルの下のパス"),
    # build/formal-*（#1981）
    ("build を掃かない", "    if sweep:\n", "    if False:\n", "build を掃く"),
    ("掃くとき名前を問わない", "    if not child.name.startswith(BUILD_PREFIX):\n        return False\n", "", "build を掃く"),
    ("辿れない子を候補にしない", "    except OSError:  # 辿れない", "    except OSError:\n        return False  # 辿れない", "build を辿れない"),
    ("追跡を綴りのまま引く", '"ls-files", "--", f":(icase){rel}")', '"ls-files", "--", rel)', "大文字違いの追跡されたもの"),
    ("build の明示のパスを受けない", "            if build_target(path, build_real):\n", "            if False:\n", "build の明示のパス"),
    ("明示のパスの名前を問わない", "    return (build_real is not None and path.name.startswith(BUILD_PREFIX)\n",
     "    return (build_real is not None\n", "build のほかの名前を明示"),
    ("build のファイルを通す", '        return "ディレクトリでない"\n    try:\n', '        pass\n    try:\n', "build のファイル"),
    ("追跡を見ない", '    if tracked.stdout.strip():\n        return "追跡されたファイルを含む"\n', "", "build の追跡されたもの"),
    ("git で確かめられなくても消す", '    if tracked.returncode != 0:\n        return "git で追跡を確かめられない"\n', "", "git でない根"),
    ("build の symlink を辿る", '    if path.is_symlink():\n        return "symlink である"\n    if not path.is_dir():\n        return "ディレクトリでない"\n    try:',
     '    if not path.is_dir():\n        return "ディレクトリでない"\n    try:', "build の symlink"),
    ("symlink の build を掃く", "        if build.is_symlink():\n            code = 1\n", "        if False:\n            code = 1\n", "build が symlink"),
    ("symlink の build を実体と読む", "    if not build.is_symlink() and build.is_dir():\n", "    if build.is_dir():\n", "symlink の build の明示のパス"),
    ("build が無いのを 1 にする", '            lines.append(f"無かった: {build}/{BUILD_PREFIX}*")\n        else:\n',
     '            code = 1\n            lines.append(f"無かった: {build}/{BUILD_PREFIX}*")\n        else:\n', "build が無い"),
    ("cwd の build を掃く", "    build = Path(os.path.abspath(root)) / BUILD_DIR\n", '    build = Path(os.path.abspath(".")) / BUILD_DIR\n',
     "サブディレクトリから呼んでも根の build を掃く"),
    ("build を読めないと止まる", "            except OSError as e:\n", "            except FileNotFoundError as e:\n", "build を読めなくても渡したパスは消す"),
    ("パスも --build も無くても通す", "        if not args.paths and not args.build:\n", "        if False:\n", "パスが無い"),
    # 掃きが受け持つ子（#2012）
    ("掃きの子を受け持たない", "            owner = swept_owner(path, swept)\n", "            owner = None\n", "build の子を --build で渡す"),
    ("--build なしでも子を受け持つ", "    swept: set[str] = set()\n",
     "    swept: set[str] = {str(build / n) for n in os.listdir(build)} if build_real else set()\n", "build の子を --build なしで渡す"),
    ("掃いた後を確かめない", "        if gone:\n            lines.append(f\"消した: {raw}（掃きで {owner} ごと）\")",
     "        if True:\n            lines.append(f\"消した: {raw}（掃きで {owner} ごと）\")", "build の子の親が追跡されている"),
    ("symlink の候補も受け持つ", "        if not top.is_symlink() and Path(os.path.realpath(top)) in inner.parents:",
     "        if Path(os.path.realpath(top)) in inner.parents:", "build の symlink の子は受け持たない"),
    ("渡した symlink を受け持つ", "    if path.is_symlink():\n        return None\n    inner", "    inner", "build の子を指す symlink は受け持たない"),
    ("消さないパスで打ち切る", '            lines.append(f"消さなかった: {raw}（{reason}）")\n            continue\n',
     '            lines.append(f"消さなかった: {raw}（{reason}）")\n            break\n', "混ざる"),
]

# 想定外の例外は 2・-OO（docstring が無い）で引数なしに呼んでも想定外の例外にならない（#286）。(名前, 壊す前, 壊した後)
OO_MUTATIONS = [
    ("想定外の例外を 2 に寄せない", "    except Exception as e:  # 想定外の例外も「判定していない」（2）",
     "    except ImportError as e:  # 想定外の例外も「判定していない」（2）"),
    ("-OO で docstring が無いと落ちる", "description=__doc__.splitlines()[0] if __doc__ else None",
     "description=__doc__.splitlines()[0] if True else None"),
]
UNEXPECTED_RUNNER = """
import runpy, subprocess, sys
def run(*args, **kwargs):
    raise ValueError("試料")
subprocess.run = run
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""

failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def sandbox_env(home: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    return env


def run_git(repo: Path, env: dict[str, str], *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                   check=True, capture_output=True, env=env)


def build_target(root: Path, steps: Steps, env: dict[str, str]) -> list[str]:
    assert_in_tmp(root)
    root.mkdir(parents=True)
    repo_arg = root
    if steps is None:
        return ["target", "--repo", str(root)]
    run_git(root, env, "init", "-q", "-b", "main")
    for step in steps:
        kind = step[0]
        if kind == "w":
            path = root / step[1]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(step[2], encoding="utf-8")
            run_git(root, env, "add", "-A")
        elif kind == "c":
            run_git(root, env, "commit", "-q", "-m", "step")
        elif kind == "t":
            run_git(root, env, "tag", step[1])
        elif kind in ("shallow", "deep", "notags"):
            source = root.with_name(root.name + "-src")
            root.rename(source)
            options = {"shallow": ["--depth=1", "--no-tags"], "notags": ["--no-tags"], "deep": []}[kind]
            subprocess.run(["git", "clone", "-q", *options, f"file://{source}", str(root)],
                           check=True, capture_output=True, env=env)
        elif kind == "ts":  # clone した元にだけタグを付ける（取っていないタグ）
            run_git(root.with_name(root.name + "-src"), env, "tag", step[1])
        elif kind == "prune":  # 利用者の設定で fetch がタグを刈り込む clone
            run_git(root, env, "config", "fetch.prune", "true")
            run_git(root, env, "config", "fetch.pruneTags", "true")
        elif kind == "rmsrc":  # clone した元を消す（取り直せない）
            shutil.rmtree(root.with_name(root.name + "-src"))
        elif kind == "arg":
            repo_arg = root / step[1]
    return ["target", "--repo", str(repo_arg)]


def build_check(root: Path, directory: str, files: dict[str, str | None] | None) -> list[str]:
    assert_in_tmp(root)
    target = root / directory
    if files is not None:
        target.mkdir(parents=True)
        for name, content in files.items():
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                path.symlink_to(target / "order.tla")
            else:
                path.write_text(content, encoding="utf-8")
        spec = root / "docs" / "v1" / "spec" / "order.md"
        if not spec.exists():
            spec.parent.mkdir(parents=True, exist_ok=True)
            spec.write_text(SPEC_TEXT, encoding="utf-8")
    else:
        root.mkdir(parents=True)
    return ["check", str(target)]


def build_cleanup(root: Path, spec: dict, env: dict[str, str]) -> tuple[list[str], Path, dict[str, str]]:
    """cleanup の試料を root の下に作り、(引数, cwd, 環境) を返す。"""
    assert_in_tmp(root)
    for name in ("tmp", "out", "repo"):
        (root / name).mkdir(parents=True)
    run_git(root / "repo", env, "init", "-q")
    for name in spec.get("make", []):
        (root / name).mkdir(parents=True, exist_ok=True)
    for name in spec.get("files", []):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x", encoding="utf-8")
    for link, dest in spec.get("links", []):
        (root / link).symlink_to(root / dest)
    if spec.get("tracked"):
        run_git(root / "repo", env, "add", "-f", *spec["tracked"])
    if "git" in spec:
        (root / spec["git"]).mkdir(parents=True, exist_ok=True)
        run_git(root / spec["git"], env, "init", "-q")
    cwd = root / spec.get("cwd", "repo")
    cwd.mkdir(parents=True, exist_ok=True)
    if "locked" in spec:
        (root / spec["locked"]).chmod(spec.get("locked_mode", 0o500))
    case_env = dict(env, TMPDIR=str(root / "tmp"))
    if "home" in spec:
        case_env["HOME"] = str(root / spec["home"])
    # {K} は実体のパスで渡す——一時ディレクトリが symlink（macOS の /var）の下でも、途中の symlink の試料が実体での判定を判別するように
    return ["cleanup", *(a.replace("{K}", os.path.realpath(root)) for a in spec["args"])], cwd, case_env


def all_cases() -> list[tuple[str, int, str | tuple[str, ...]]]:
    return ([(c[0], c[2], c[3]) for c in TARGET_CASES] + [(c[0], c[3], c[4]) for c in CHECK_CASES]
            + [(c[0], c[2], c[3]) for c in CLEANUP_CASES])


def run_all(scripts: Path, work: Path, env: dict[str, str], only: str | None = None) -> dict[str, tuple[int, str]]:
    results = {}
    for index, (name, steps, _, _) in enumerate(TARGET_CASES):
        if only is not None and name != only:
            continue
        args = build_target(work / f"t{index}", steps, env)
        proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), *args],
                              capture_output=True, text=True, cwd=work, env=env)
        results[name] = (proc.returncode, proc.stdout + proc.stderr)
    for index, (name, directory, files, _, _) in enumerate(CHECK_CASES):
        if only is not None and name != only:
            continue
        args = build_check(work / f"c{index}", directory, files)
        proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), *args],
                              capture_output=True, text=True, cwd=work, env=env)
        results[name] = (proc.returncode, proc.stdout + proc.stderr)
    for index, (name, spec, _, _) in enumerate(CLEANUP_CASES):
        if only is not None and name != only:
            continue
        root = work / f"k{index}"
        args, cwd, case_env = build_cleanup(root, spec, env)
        try:
            proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), *args],
                                  capture_output=True, text=True, cwd=cwd, env=case_env)
        finally:
            if "locked" in spec and os.path.lexists(root / spec["locked"]):
                (root / spec["locked"]).chmod(0o700)  # 試料の後片付けのため
        output = proc.stdout + proc.stderr
        for form in (os.path.realpath(root), str(root)):
            output = output.replace(form, "{K}")
        present = [w for w in spec["watch"] if os.path.lexists(root / w)]
        results[name] = (proc.returncode, output + f"\n[在る] {','.join(present) or 'なし'}\n")
    return results


def as_expected(name: str, result: tuple[int, str]) -> bool:
    _, code, text = next(case for case in all_cases() if case[0] == name)
    texts = text if isinstance(text, tuple) else (text,)
    return result[0] == code and all(t in result[1] for t in texts)


def reference_mismatches(source: str, markdown: str) -> list[str]:
    """`tree.md` の「形式検査のモデル」の記録の表の項目・`結果`・`前回のモデル` の値が、本体の定数と合うか。"""
    problems = []
    section = re.search(r"^## 形式検査のモデル.*?(?=^## )", markdown, flags=re.MULTILINE | re.DOTALL)
    if section is None:
        return ["tree.md に「形式検査のモデル」の節が無い"]
    table = re.search(r"^\| 項目 \| 書くもの \|\n\| --- \| --- \|\n((?:\|.*\|\n)+)", section.group(0), flags=re.MULTILINE)
    if table is None:
        return ["「形式検査のモデル」に項目の表が無い"]
    rows = {}
    for line in table.group(1).splitlines():
        item, _, value = line.strip()[1:-1].partition("|")
        rows[item.strip()] = value.strip()
    code_items = re.search(r"^ITEMS = \((.*)\)$", source, flags=re.MULTILINE)
    items = re.findall(r'"([^"]+)"', code_items.group(1)) if code_items else []
    if list(rows) != items:
        problems.append(f"記録の項目 {list(rows)} ≠ 本体 {items}")
    for item, constant in (("結果", "RESULTS"), ("前回のモデル", "PREVIOUS")):
        code = re.search(rf"^{constant} = \((.*)\)$", source, flags=re.MULTILINE)
        values = re.findall(r'"([^"]+)"', code.group(1)) if code else []
        written = re.findall(r"`([^`]+)`", rows.get(item, ""))
        if written != values:
            problems.append(f"{item} の値 {written} ≠ 本体 {constant} {values}")
    return problems


REFERENCE_MUTATIONS: list[tuple[str, str, str]] = [
    ("項目の名前", "| 陽性対照 | わざと壊した箇所", "| 対照 | わざと壊した箇所"),
    ("結果の値", "| 結果 | `反例なし`／`反例あり`", "| 結果 | `反例なし`／`反例あり`／`判定できなかった`"),
    ("前回のモデルの値", "`直さず使った`／`直して使った`", "`直さず使った`"),
]


def findings_problems() -> list[str]:
    """`check-findings-csv.py` の `run_rows` が `モデルの保存` の行を実行の行と読まないか（`抜けた` は読む——陽性対照）。"""
    spec = importlib.util.spec_from_file_location("check_findings_csv", SCRIPTS / "check-findings-csv.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "v1.csv"
        path.write_text("回,日付,結果,条件2〜4,要求の行,決定表の行,テストケース,仕様の行,判断,機能\n"
                        "1,2026-11-01,抜けた,満たす,10,0,5,20,-,-\n"
                        "2,2026-11-14,モデルの保存,-,-,-,-,-,-,-\n", encoding="utf-8")
        runs = module.run_rows(path)
    problems = []
    if "1" not in runs:
        problems.append(f"陽性対照: `抜けた` の行を実行の行と読まない: {runs}")
    if "2" in runs:
        problems.append(f"`モデルの保存` の行を実行の行と読んだ: {runs}")
    return problems


def oo_problems(scripts: Path, cwd: Path, env: dict[str, str]) -> list[str]:
    problems = []
    proc = subprocess.run([sys.executable, "-I", "-OO", str(scripts / TARGET)], capture_output=True, text=True,
                          cwd=cwd, env=env)
    output = proc.stdout + proc.stderr
    if proc.returncode != 2 or "想定外の例外" in output or "Traceback" in output:
        problems.append(f"-OO の引数なし: 終了 {proc.returncode}: {output[-300:]!r}")
    proc = subprocess.run([sys.executable, "-I", "-c", UNEXPECTED_RUNNER, str(scripts / TARGET), "target", "--repo", str(cwd)],
                          capture_output=True, text=True, cwd=cwd, env=env)
    output = proc.stdout + proc.stderr
    if proc.returncode != 2 or "想定外の例外で止まった（ValueError: 試料）" not in output or "Traceback" in output:
        problems.append(f"想定外の例外: 終了 {proc.returncode}: {output[-300:]!r}")
    return problems


# 上限を写さず check-formal-rerun.py の TIMEOUT から読むこと（#1903）——写しの TIMEOUT を 1000 に書き換え、半分の 500 秒の境の両側を当てる
TIMEOUT_CASES = [
    ("上限を変えるとちょうど半分は通る", "`order.tla` 12,480 状態・500 秒、`broken.tla` 310 状態・3 秒", 0, "形どおり"),
    ("上限を変えると半分を超えて止まる", "`order.tla` 12,480 状態・501 秒、`broken.tla` 310 状態・3 秒", 1, "「order.tla」が 501 秒で、走らせ直しの既定の上限（check-formal-rerun.py の --timeout の既定 1000 秒）の半分 500 秒を超える"),
]
TIMEOUT_MUTATIONS = [
    ("上限の値を写す", "    limit = rerun.TIMEOUT / 2\n", "    limit = 300\n"),
]


def timeout_problems(scripts: Path, work: Path, env: dict[str, str]) -> list[str]:
    """写しの check-formal-rerun.py の TIMEOUT を 1000 にして、上限がそれに付いて動くかを見る。"""
    rerun = scripts / "check-formal-rerun.py"
    text = rerun.read_text(encoding="utf-8")
    if text.count("TIMEOUT = 600\n") != 1:
        return ["check-formal-rerun.py に `TIMEOUT = 600` の行が 1 つ無い（書き換えられない）"]
    rerun.write_text(text.replace("TIMEOUT = 600\n", "TIMEOUT = 1000\n"), encoding="utf-8")
    problems = []
    for index, (name, value, code, text_) in enumerate(TIMEOUT_CASES):
        args = build_check(work / f"to{index}", GOOD_DIR, weight(value))
        proc = subprocess.run([sys.executable, "-I", str(scripts / TARGET), *args], capture_output=True, text=True, cwd=work, env=env)
        out = proc.stdout + proc.stderr
        if proc.returncode != code or text_ not in out:
            problems.append(f"{name}: 期待 {code}・{text_!r} / 実際 {proc.returncode}・{out[-300:]!r}")
    return problems


# 書く側が Formal Checker の作業場所を名指さない（#2012）。見る文書と、文書ごとに在るべき文言
# spec-review の手順の本文は段のファイルと判定役への渡し文に分かれているので、ディレクトリの Markdown を全部見る
SPEC_REVIEW_DIR = PLUGIN / "skills" / "spec-review"
NAMING_DOCS = (*(str(p.relative_to(PLUGIN)) for p in sorted(SPEC_REVIEW_DIR.rglob("*.md"))), "skills/formal-baseline/SKILL.md", "skills/autopilot/SKILL.md")
NAMING = re.compile(r"build/formal-c(?:<|\d|\{)")
REQUIRED = {
    "skills/spec-review/references/stage-review.md": ("**Formal Checker には、モデルの置き場所を渡さない**",),
    "skills/spec-review/references/stage-review-formal.md": ("**5 を走らせないままレビューを終えるなら**",
                                                             "**受け取れなかったなら、判定役が終わったと分かってから掃く**"),
    "skills/formal-baseline/SKILL.md": ("「Formal Checker には、モデルの置き場所を渡さない」",),
    "skills/autopilot/SKILL.md": ("「Formal Checker には、モデルの置き場所を渡さない」", "**Formal Checker の作業場所もその段の中で片付ける**"),
    "agents/formal-checker.md": ("ほかに作らない（呼び出し元が名指した場所にも）",),
}


def naming_docs() -> dict[str, str]:
    names = [*NAMING_DOCS, *(f"agents/{p.name}" for p in sorted((PLUGIN / "agents").glob("*.md")))]
    return {name: (PLUGIN / name).read_text(encoding="utf-8") for name in names}


def naming_problems(docs: dict[str, str]) -> list[str]:
    """spec-review・formal-baseline・autopilot の本文と判定役の定義が、作業場所を `build/formal-c…` と名指さず、
    置き場所を渡さない・届かなかったレビューも掃く・判定役が名指しに従わない、の文言を持つか（#2012）。"""
    problems = []
    for name, text in docs.items():
        for match in NAMING.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            problems.append(f"{name}:{line} が作業場所を `{match.group(0)}…` と名指す")
    for name, phrases in REQUIRED.items():
        for phrase in phrases:
            if phrase not in docs.get(name, ""):
                problems.append(f"{name} に {phrase!r} が無い")
    return problems


# (名前, 文書, 壊す前, 壊した後)。壊す前の文字列が無い・2 回以上なら、変異が届いていない
NAMING_MUTATIONS = [
    ("spec-review に経緯の名前を戻す", "skills/spec-review/references/stage-review-formal.md", "#1980 では判定役の外で手で作った作業場所が残り",
     "#1980 では手で作った `build/formal-c<周>r<回>/` が残り"),
    ("autopilot で名指す", "skills/autopilot/SKILL.md", "**Formal Checker の作業場所もその段の中で片付ける**",
     "**Formal Checker の作業場所もその段の中で片付ける**（`build/formal-c20r1/` に作らせる）"),
    ("判定役の定義で名指す", "agents/formal-checker.md", "ほかに作らない（呼び出し元が名指した場所にも）。",
     "ほかに作らない（呼び出し元が名指した場所にも）。spec-review の回は `build/formal-c{周}r{回}` を使う。"),
    ("置き場所を渡さない行を消す", "skills/spec-review/references/stage-review.md", "**Formal Checker には、モデルの置き場所を渡さない**", "**Formal Checker には**"),
    ("届かなかったレビューの掃きを消す", "skills/spec-review/references/stage-review-formal.md", "**5 を走らせないままレビューを終えるなら**", "**5 を走らせないままなら**"),
    ("formal-baseline が指さない", "skills/formal-baseline/SKILL.md", "「Formal Checker には、モデルの置き場所を渡さない」", "上の決まり"),
    ("判定役が名指しに従う", "agents/formal-checker.md", "ほかに作らない（呼び出し元が名指した場所にも）。", "ほかに作らない。"),
]


def copy_scripts(dest: Path) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(SCRIPTS, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def guard_rows(source: str) -> int:
    """本体の docstring の「守ること」の表のデータの行数。"""
    block = source.split("**守ること**:", 1)[1].split("**守らないもの**", 1)[0]
    return sum(1 for line in block.splitlines() if line.startswith("| ") and not line.startswith("| 守ること") and "---" not in line)


def main() -> int:
    if shutil.which("git") is None:
        print("git が無いので走らせていない（緑ではない）", file=sys.stderr)
        return 2
    source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    reference = REFERENCE.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        home = base / "home"
        home.mkdir()
        env = sandbox_env(home)

        # 1・2・6: 全部の試料を、写したスクリプトで（リポジトリの外で単体で）回す
        scripts = copy_scripts(base / "scripts")
        work = base / "work"
        work.mkdir()
        results = run_all(scripts, work, env)
        for name, code, text in all_cases():
            got = results.get(name)
            check(f"試料: {name}", got is not None and as_expected(name, got),
                  f"期待 {code}・{text!r} / 実際 {got and got[0]}・{got and got[1][-400:]!r}")

        # 3: 写しのずれ
        for problem in reference_mismatches(source, reference):
            check("tree.md と本体の写し", False, problem)
        for name, before, after in REFERENCE_MUTATIONS:
            if reference.count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {reference.count(before)} 回現れる")
                continue
            check(f"崩すと不一致になる: {name}", bool(reference_mismatches(source, reference.replace(before, after))))

        # 8: 書く側が作業場所を名指さない（#2012）
        docs = naming_docs()
        for problem in naming_problems(docs):
            check("作業場所を名指さない", False, problem)
        for name, doc, before, after in NAMING_MUTATIONS:
            text = docs.get(doc, "")
            if text.count(before) != 1:
                check(f"名指しの変異が届いていない: {name}", False, f"壊す箇所が {text.count(before)} 回現れる")
                continue
            check(f"名指しを植えると赤になる: {name}", bool(naming_problems({**docs, doc: text.replace(before, after)})))

        # 4: 記録の表の行
        for problem in findings_problems():
            check("check-findings-csv.py の実行の行", False, problem)

        # 5: 想定外の例外と -OO
        for problem in oo_problems(scripts, work, env):
            check("想定外の例外・-OO", False, problem)

        # 上限を TIMEOUT から読む（#1903）
        twork = base / "timeout-work"
        twork.mkdir()
        for problem in timeout_problems(copy_scripts(base / "timeout"), twork, env):
            check("上限は check-formal-rerun.py の TIMEOUT に付いて動く", False, problem)
        for index, (name, before, after) in enumerate(TIMEOUT_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_scripts(base / f"tm{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            mwork = base / f"tmw{index}"
            mwork.mkdir()
            check(f"変異が殺されない: {name}", bool(timeout_problems(mutated, mwork, env)))

        # 変異
        rows = guard_rows(source)
        check("変異の数が「守ること」の行の数以上", len(MUTATIONS) >= rows, f"変異 {len(MUTATIONS)} < 行 {rows}")
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            if not as_expected(killer, results.get(killer, (-1, ""))):
                check(f"変異の陽性対照: {name}", False, f"壊す前に試料「{killer}」が期待どおりでない")
                continue
            mutated = copy_scripts(base / f"m{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            mwork = base / f"mw{index}"
            mwork.mkdir()
            got = run_all(mutated, mwork, env, only=killer)[killer]
            check(f"変異が殺されない: {name}", not as_expected(killer, got), f"試料「{killer}」が期待どおりのまま")
        for index, (name, before, after) in enumerate(OO_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_scripts(base / f"o{index}")
            (mutated / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が殺されない: {name}", bool(oo_problems(mutated, work, env)))

    if failures:
        for failure in failures:
            print(f"NG: {failure}", file=sys.stderr)
        print(f"失敗 {len(failures)} 件", file=sys.stderr)
        return 1
    print(f"OK: 試料 {len(all_cases()) + len(TIMEOUT_CASES)} 件・変異 {len(MUTATIONS) + len(OO_MUTATIONS) + len(REFERENCE_MUTATIONS) + len(TIMEOUT_MUTATIONS) + len(NAMING_MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
