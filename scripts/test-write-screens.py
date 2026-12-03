#!/usr/bin/env python3
"""`write-screens.py`（screen-spec の `init`・`add` のスキルが呼ぶ書き込み。#1093）と雛形の回帰テスト。

    python3 scripts/test-write-screens.py

**本体と雛形はプラグインの中にある**（`plugins/screen-spec/scripts/`・`plugins/screen-spec/templates/`）。
spec-loop のスクリプトを読み込むので、一時ディレクトリに `plugins/screen-spec/`（本体）と `plugins/spec-loop/`（本物の spec-loop の
`.claude-plugin/` と `scripts/` の写し）を並べ、**スキルの手順をスクリプトで再現する**（`hint` → `init` → `add` → `check-screens.py`）。

見るもの:

1. **#1093 の受入基準**——空の案件（`docs/v1/` だけ）に `init` → `add` した直後に `check-screens.py` が 0（U1）。
   `add`（と `init`）が Q&A 表を書き換えない——実行の前後で正本の全ファイルを比べ、変わったのが書くと決めたファイルだけ（U2）。
   表に置いた次元の節は表を出す印だけを持つ——雛形と、`add` が作った仕様書の両方で（U3）。
2. **採番**——前の版の画面・`removed.csv` で消した画面・項目の番号と重ねない。設定の接頭辞を使う。
3. **書けないときは 1 つも書かない**——置き済みの `init`・`init` の前の `add`・引数の誤り・版が無い・重ね合わせの違反・spec-loop の版の範囲の外。
4. **雛形が `references/prose.md` の「雛形」に合う**（節の名前と順・印・未決定の印と Q&A の番号と「決定」「確定」が無い・差し込み）。崩すと落ちることも見る。
5. **本体の定数が `references/tables.md` の原本と一致する**（写しのずれ。崩すと落ちることも見る）。
6. **リポジトリの外で単体で動く**——どの実行も `python3 -I`。spec-loop を隣に置かない形（`--spec-loop`）も当てる。
10. **デザインシステムと足した列（#1606）**——`init --design-system` → `add` → `check-screens.py` が 0（部品の `名前` と `ID` で 0、語彙の外で 1）、読めなければ `init` が 4 で何も書かない、
   外部の profile が足した列のある案件で `add` が足した列のセルを空で置いて 0（周の前は 3——変異が陽性対照）、名指さない案件の余分な列は今までどおり 3。
7. **profile（#1094）**——`init --profile web-spa` → `add --path` の直後に検査が 0（表の見出し行に profile の列・共通仕様と仕様書に profile の節）。
   `--path` の要る・要らない・形、`未設定` の案件で `--path` を受けないこと、profile の節の雛形（`profiles/web-spa/`）が決まりに合うこと（崩すと落ちることも見る）。
8. **基盤の profile から引く初期値（#1460）**——基盤の profile（`shared/platform/settings.csv`）の画面の層の `重ねる先` があれば、引数を省いた `init` が
   `profile` と外部の profile をそれにして足す列を見出し行に入れ、直後の検査が 0（A1）。名指しが無い・基盤の profile が無いなら今と同じ（A2）。
   明示の引数が勝つ（A3）。初期値を決められなければ 4 で何も書かない（A4）。profile のリポジトリは試料ごとに一時の git リポジトリで作る。
   **名指した画面の層の行が決まりに合わない（#1571・#1581 の形）とき、`hint` と引数なしの `init` は、同じ外部の profile を明示しても止まることと、
   外部の profile を直してタグを付け設定のタグをそれにするか `--profile web-spa --external なし` を渡す案内を出し、案内どおりに渡せば書けて検査が 0（#1582）**。
   **タグを変える道には、`shared/` の変更なので承認を取り直すことと、`shared/` を触らずに直したタグを `--external` で明示する道も添え、
   直したタグを明示すれば書けて検査が 0（陽性対照。#1590）**。**層のファイルの中身の欠陥（ID が 2 行。spec-loop の `LayerContent`）も同じに言い分ける（#1589）**。
   **profile の中身の欠陥（`profile.csv` の中身・画面の層の `ファイル` の当たり先・形式の版が読めない形か下限より下。spec-loop の `ProfileContent`）も同じに言い分け、`profile.csv` の欠陥では案内の `--profile` を `<画面の profile>` にする（#1597）**。
   読めないとき（clone・タグ・`profile.csv` がその時点に無い・形式の版が上限と同じか上）は今までどおり「読めない」。
   この言い分けは `check-screens.py` の `LayerRule` に乗るので、`check-screens.py` を壊す変異（`CHECK_MUTATIONS`）も当てる。
9. **platform-spec を読み込まない（#1460 の A5）**——試料の置き方に platform-spec は無く、プラグインの隣に**読み込まれたら印を書く偽の platform-spec**を置いて、
   どの試料の後にも印が無いことを見る。写した設定の置き場所・見出し・項目名が platform-spec の `check-infra-profile.py` の定数と一致すること（崩すと落ちることも）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE`・`GIT_*` を外す。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "screen-spec"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
PLATFORM_SPEC = REAL_REPO / "plugins" / "platform-spec"
TARGET = "write-screens.py"
CHECK = "check-screens.py"
REFS = PLUGIN / "references"

SD = "v1/requirements/screens/"
QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
S_HEAD = "画面ID,画面名,種別,親画面,主たる利用者,ステータス,参考資料,目的と背景,できること,機能,帳票,仕様書,根拠\n"
I_HEAD = "番号,画面ID,まとまり,並び順,項目名,種類,中身,例,必須,入力チェック,エラーメッセージ,並び替え,絞り込み,根拠\n"
I_INIT = I_HEAD.replace(",根拠\n", ",根拠,入力の形,選択肢,出す利用者\n")  # init が置く見出し行（入力の形と選択肢の列。#1811。出す利用者の列。#1813）
T_HEAD = "番号,遷移元,きっかけ,操作,条件,遷移先,結果,根拠\n"
T_INIT = T_HEAD.replace(",根拠\n", ",根拠,出すまとまり\n")  # init が置く見出し行（押すと出すまとまりの列。#1812）
SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n"
MARK = "<!-- screen-spec: 表 -->"
INIT_FILES = [SD + p for p in ("data/screens.csv", "data/screen-items.csv", "data/transitions.csv", "settings.csv", "common.md", "templates/spec.md")]
DIR = None  # 試料の値が DIR ならディレクトリだけを作る


def add(name: str = "受注一覧", kind: str = "top", **extra: str) -> list[str]:
    """`add` の引数。`path` は `--path`（profile web-spa のパス）。"""
    values = {"name": name, "kind": kind, "user": "担当者", "purpose": "受注を探す", "can": "一覧と絞り込み", "basis": "業務ルール: 担当者が受注を探す"}
    values.update(extra)
    argv = ["add"]
    for flag, value in values.items():
        argv += [f"--{flag}", value]
    return argv


def added(key: str, version: str = "v1") -> list[str]:
    root = f"{version}/requirements/screens/"
    return [root + "data/screens.csv", f"{root}{key}.md", f"{root}wireframes/{key}.drawio"]


def doc(key: str, name: str) -> str:
    """検査を通る仕様書（雛形の形）。"""
    text = (PLUGIN / "templates" / "spec.md").read_text(encoding="utf-8")
    return text.replace("{{画面ID}}", key).replace("{{画面名}}", name)


V1_TWO = {  # 手で置いた v1（画面 2 つ・項目と遷移つき）
    SD + "data/screens.csv": S_HEAD + "S-001,受注一覧,top,,担当者,記入中,,探す,一覧,,,S-001.md,業務\n"
                             + "S-002,受注登録,form,,担当者,記入中,,入れる,入力,,,S-002.md,業務\n",
    SD + "data/screen-items.csv": I_HEAD + "I-001,S-001,操作,1,新規,ボタン,,,,,,,,業務\n",
    SD + "data/transitions.csv": T_HEAD + "T-001,S-001,I-001,,,S-002,,業務\n",
    SD + "settings.csv": SETTINGS,
    SD + "S-001.md": doc("S-001", "受注一覧"),
    SD + "S-002.md": doc("S-002", "受注登録"),
}
V1_WEB_SPA = {  # 手で置いた v1（profile web-spa。案件の雛形は無い）
    SD + "data/screens.csv": S_HEAD.replace(",根拠\n", ",根拠,パス\n") + "S-001,受注一覧,top,,担当者,記入中,,探す,一覧,,,S-001.md,業務,/orders\n",
    SD + "data/screen-items.csv": I_HEAD,
    SD + "data/transitions.csv": T_HEAD.replace(",根拠\n", ",根拠,種類\n"),
    SD + "settings.csv": SETTINGS.replace("未設定", "web-spa"),
    SD + "S-001.md": doc("S-001", "受注一覧") + (PLUGIN / "profiles" / "web-spa" / "spec.md").read_text(encoding="utf-8"),
}
REMOVE_S002 = "種類,対象,理由\n画面,S-002,使わない\n遷移,T-001,使わない\n項目,I-001,使わない\nファイル,requirements/screens/S-002.md,使わない\n"
INFRA = "項目,決定,理由,費用への影響,水準,根拠,状態\nフロントエンド,React（SPA）,既存の資産,無し,,Q-F-001,決定\n"
QA = QA_HEAD + "Q-R-001,要求確定,質問,A: はい / B: いいえ,A,理由,未回答,—,確認中,\nQ-F-001,実現性・コスト,質問,A: はい / B: いいえ,A,理由,A,shared/infra.csv,反映済み,A は安い\n"
QA_DEV = QA_HEAD + "D-S-001,仕様レビュー,質問,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"

# ---- 基盤の profile（#1460）。profile のリポジトリ（org/guide）は試料ごとに一時の git リポジトリで作る（試料の 7 番目の要素 {"guide": {タグ: ファイル}, …}）
PLATFORM = "v1/shared/platform/settings.csv"
PLATFORM_SETTINGS = "項目,値\nリポジトリ,org/guide\nprofile,org\nタグ,v1\n"
GUIDE_DIR = "spec-profile/org"
GUIDE_PROFILE = "層,形式の版,ファイル,重ねる先\n基盤,1,infra.csv,\n画面,1,screens/*.csv,web-spa\n"
GUIDE_INFRA = "ID,要約,リンク,項目\nHOST-1,AWS（東京）,docs/guide.md#基盤,ホスティング環境\n"
GUIDE_LAYOUT = ("ID,要約,リンク,種類,表,列,種別,値\n"
                "L-COL,レイアウトの列,docs/guide.md#画面,列,screens.csv,レイアウト,,\n"
                "L-STD,標準のレイアウト,docs/guide.md#画面,語彙,screens.csv,レイアウト,,standard\n"
                "L-LIST,一覧は標準,docs/guide.md#画面,既定,screens.csv,レイアウト,list,standard\n"
                "N-COL,備考の列,docs/guide.md#画面,列,transitions.csv,備考,,\n")
GUIDE_MD = "# ガイド\n\n## 基盤\n\n## 画面\n"


def guide(profile: str = GUIDE_PROFILE) -> dict[str, dict[str, str]]:
    """{"guide": {タグ: profile のリポジトリのファイル}}——試料の 7 番目の要素。"""
    return {"guide": {"v1": {f"{GUIDE_DIR}/profile.csv": profile, f"{GUIDE_DIR}/infra.csv": GUIDE_INFRA,
                             f"{GUIDE_DIR}/screens/layout.csv": GUIDE_LAYOUT, "docs/guide.md": GUIDE_MD}}}


EXT_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,web-spa\n外部の profile,org/guide org v1\n"

# ---- デザインシステム（#1606）。索引（層 部品）を同じ org/guide のリポジトリの spec-profile/acme-ds/ に置き、タグ release-v1 で名指す
DS_VALUE = "org/guide acme-ds release-v1"
DS_FILES = {"spec-profile/acme-ds/profile.csv": "層,形式の版,ファイル,重ねる先\n部品,1,components.csv,\n",
            "spec-profile/acme-ds/components.csv": "ID,要約,リンク,名前,項目の種類\nCMP-001,ボタン,,Button,ボタン\nCMP-002,データの表,,DataTable,一覧\n"}
DS_ITEM = "I-001,S-001,上,1,受注日,表示,受注した日,,,,,,,業務ルール: 担当者が受注を探す,{}\n"
DS_INIT_ITEM = DS_ITEM.replace(",{}\n", ",,,,{}\n")  # init が置いた見出し行（入力の形と選択肢の列・出す利用者の列を持つ）の行
DS_V1_ITEMS = "番号,画面ID,まとまり,並び順,項目名,種類,中身,例,必須,入力チェック,エラーメッセージ,並び替え,絞り込み,根拠,部品\nI-001,S-001,操作,1,新規,ボタン,,,,,,,,業務,Button\n"


def ds_guide() -> dict[str, dict[str, str]]:
    return {"guide": {"release-v1": DS_FILES}}
EXT_S_HEAD = S_HEAD.replace(",根拠\n", ",根拠,パス,レイアウト\n")
EXT_T_HEAD = T_INIT.replace(",出すまとまり\n", ",出すまとまり,種類,備考\n")
BASE_INITIAL = "init の初期値（--profile と --external を省いたとき）: profile web-spa、外部の profile org/guide org v1"
# 画面の層の行が決まりに合わない基盤の profile（#1582）——#1571（既定が語彙の外）と #1581（ステータスの語彙が決まった値と重ならない）の形
GUIDE_WIDE = {"guide": {"v1": {**guide()["guide"]["v1"], f"{GUIDE_DIR}/screens/layout.csv": GUIDE_LAYOUT.replace("list,standard\n", "list,wide\n")}}}
GUIDE_STATUS = {"guide": {"v1": {**guide()["guide"]["v1"], f"{GUIDE_DIR}/screens/layout.csv": GUIDE_LAYOUT + "S-1,完了だけ,,語彙,screens.csv,ステータス,,完了\n"}}}
# 層のファイルの中身が決まりに合わない基盤の profile（#1589）——Issue の再現の形（画面の層に L-STD を 2 行）
GUIDE_DUP = {"guide": {"v1": {**guide()["guide"]["v1"], f"{GUIDE_DIR}/screens/layout.csv": GUIDE_LAYOUT + "L-STD,重なり,docs/guide.md#画面,語彙,screens.csv,レイアウト,,wide\n"}}}
LAYER_ADVICE = ("外部の profile を直してタグを付け、shared/platform/settings.csv の タグ をそれにする"
                "（shared/ の変更なので 2 つの承認を取り直し、基盤の層もそのタグの時点で読むことになる）か、"
                "shared/ を触らずに直したタグを --profile web-spa --external \"org/guide org <新しいタグ>\" で明示するか、"
                "--profile web-spa --external なし を渡す")
LAYER_HINT = f"——init の引数を省いても、同じ外部の profile を --external で明示して渡しても止まる（{LAYER_ADVICE}）"
LAYER_INIT = f"——同じ外部の profile を --external で明示して渡しても止まる（{LAYER_ADVICE}）——書いていない"
# profile.csv の中身の欠陥（#1597）——重ねる先が読めないので、案内の --profile は <画面の profile>
PROFILE_ADVICE = LAYER_ADVICE.replace("--profile web-spa", "--profile <画面の profile>")
PROFILE_HINT = f"——init の引数を省いても、同じ外部の profile を --external で明示して渡しても止まる（{PROFILE_ADVICE}）"
PROFILE_INIT = f"——同じ外部の profile を --external で明示して渡しても止まる（{PROFILE_ADVICE}）——書いていない"
GUIDE_LABEL = "外部の profile org/guide の org（タグ v1） を読めない: "
BASE_LABEL = "基盤の profile org/guide の org（タグ v1） を読めない: "


DS_WITH_GUIDE = {"guide": {"v1": {**guide()["guide"]["v1"], **DS_FILES}, "release-v1": {**guide()["guide"]["v1"], **DS_FILES}}}
DS_COMPONENT_LAYOUT = GUIDE_LAYOUT + "C-1,部品の列,docs/guide.md#画面,列,screen-items.csv,部品,,\n"
DS_WITH_COMPONENT_GUIDE = {"guide": {t: {**guide()["guide"]["v1"], f"{GUIDE_DIR}/screens/layout.csv": DS_COMPONENT_LAYOUT, **DS_FILES} for t in ("v1", "release-v1")}}


def dead_end(name: str, profile: str, reason: str, broken_profile_csv: bool = False) -> tuple:
    """#1597: 基盤の profile が名指す外部の profile の中身の欠陥で、hint と引数なしの init が「明示して渡す」だけの行き止まりを案内しない試料。

    Issue の再現の手順（hint → 引数なしの init は 4 → 同じ外部の profile を明示した init も 4）と、案内どおり --external なし を渡せば書けて検査が 0（陽性対照）。
    `broken_profile_csv` は profile.csv の中身の欠陥（base_initial の read_profile で止まる）——言い方と案内の --profile が変わる。
    """
    head = (f"基盤の profile: profile.csv が決まりに合わない（{BASE_LABEL}{reason}" if broken_profile_csv
            else f"基盤の profile: 画面の層が決まりに合わない（{GUIDE_LABEL}{reason}")
    return (name, {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, head),
        (["hint"], 0, PROFILE_HINT if broken_profile_csv else LAYER_HINT),
        (["init"], 4, PROFILE_INIT if broken_profile_csv else LAYER_INIT),
        (["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4, reason),
        (["init", "--profile", "web-spa", "--external", "なし"], 0, "profile: web-spa）"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES,
     {SD + "settings.csv": SETTINGS.replace("未設定", "web-spa"), SD + "data/screens.csv": S_HEAD.replace(",根拠\n", ",根拠,パス\n")}, guide(profile))

# (名前, 正本のファイル, 手順 [(write-screens の引数, 終了コード, 出力に在る文字列)], 検査（check-screens の終了コード, 出力に在る文字列）か None,
#  書いてよいファイル（全手順の後に変わったファイルの全部。None なら見ない）, 中身 {パス: 在る文字列}[, 基盤の profile のリポジトリ（guide()）])
# 手順の引数の "<alone>" は spec-loop を隣に置かずに `--spec-loop` で渡す、"<old>" は範囲の外の版の spec-loop を渡す
CASES: list[tuple] = [
    # ---- U1・U2・U3: 空の案件に init → add
    ("empty-init-add", {"v1": DIR}, [
        (["hint"], 0, "profile: web-spa"),
        (["init"], 0, "画面IDの接頭辞: S-、profile: 未設定"),
        (add(), 0, "画面ID: S-001"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件"), INIT_FILES + added("S-001")[1:],
     {SD + "data/screens.csv": "S-001,受注一覧,top,,担当者,下書き,,受注を探す,一覧と絞り込み,,,S-001.md,業務ルール: 担当者が受注を探す\n",
      SD + "settings.csv": SETTINGS, SD + "S-001.md": "# S-001 受注一覧\n"}),
    ("with-qa-features-infra", {"v1/shared/qa.csv": QA, "v1/spec/qa-dev.csv": QA_DEV, "v1/shared/infra.csv": INFRA,
                                "v1/requirements/features.csv": "id,名前,種類,関係\nF-001,受注一覧,画面,\n"}, [
        (["hint"], 0, "フロントエンド: React（SPA）（状態: 決定）"),
        (["init", "--prefix", "SCR-"], 0, "画面IDの接頭辞: SCR-"),
        (add(basis="Q-R-001、F-001", features="F-001"), 0, "画面ID: SCR-001"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES + added("SCR-001")[1:], {}),
    ("tab-with-parent", {"v1": DIR}, [
        (["init"], 0, ""), (add(), 0, "S-001"), (add("明細", "tab", parent="S-001"), 0, "画面ID: S-002"),
    ], (0, "違反 0 件"), INIT_FILES + added("S-001")[1:] + added("S-002")[1:], {}),
    ("second-screen-unreachable", {"v1": DIR}, [
        (["init"], 0, ""), (add(), 0, "S-001"), (add("受注登録", "form"), 0, "画面ID: S-002"),
    ], (1, "S-002: 入口の画面から遷移で辿れない"), None, {}),
    ("undecided-cell-is-candidate", {"v1": DIR}, [
        (["init"], 0, ""), (add(purpose="未定"), 0, "S-001"),
    ], (3, "起票の候補: requirements/screens/data/screens.csv S-001 目的と背景: 未定"), None, {}),
    ("plugin-template-when-none", {**V1_TWO}, [
        (add("設定", "setting"), 0, "仕様書の雛形: " + "<plugin>/templates/spec.md"),
    ], None, added("S-003")[:1] + added("S-003")[1:], {SD + "S-003.md": "# S-003 設定\n"}),
    ("project-template-used", {"v1": DIR}, [
        (["init"], 0, ""),
        (["<edit>", SD + "templates/spec.md", "# {{画面ID}} {{画面名}}\n", "# {{画面ID}} {{画面名}}\n\n案件の雛形の行\n"], 0, ""),
        (add(), 0, "仕様書の雛形: requirements/screens/templates/spec.md"),
    ], (0, "違反 0 件"), None, {SD + "S-001.md": "案件の雛形の行"}),
    ("escapes-drawio-and-csv", {"v1": DIR}, [
        (["init"], 0, ""), (add('A<&>"B, C'), 0, "S-001"),
    ], (0, "違反 0 件"), None, {SD + "wireframes/S-001.drawio": "<xml:S-001 A<&>\"B, C>", SD + "data/screens.csv": '"A<&>""B, C"'}),
    # ---- 採番
    ("numbering-v2-removed", {**V1_TWO, "v2/removed.csv": REMOVE_S002}, [
        (add("設定", "setting"), 0, "画面ID: S-003（版 v2"),
    ], None, ["v2/requirements/screens/data/screens.csv", "v2/requirements/screens/S-003.md", "v2/requirements/screens/wireframes/S-003.drawio"],
     {"v2/requirements/screens/data/screens.csv": S_HEAD + "S-003,設定,setting,"}),
    ("numbering-avoids-item-keys", {**V1_TWO, SD + "data/screen-items.csv": I_HEAD + "I-001,S-001,操作,1,新規,ボタン,,,,,,,,業務\n"
                                    + "S-007,S-001,表示,2,備考,表示,備考,,,,,,,業務\n"}, [
        (add("設定", "setting"), 0, "画面ID: S-008"),
    ], None, None, {}),
    ("numbering-appends-in-v2", {**V1_TWO, "v2/requirements/screens/data/screens.csv": S_HEAD + "S-009,一覧,setting,,担当者,記入中,,a,b,,,S-009.md,業務\n",
                                 "v2/requirements/screens/S-009.md": doc("S-009", "一覧")}, [
        (add("設定", "setting"), 0, "画面ID: S-010"),
    ], None, None, {"v2/requirements/screens/data/screens.csv": "S-009.md,業務\nS-010,設定,setting,"}),
    # ---- 書けないときは書かない
    ("init-twice", {"v1": DIR}, [(["init"], 0, ""), (["init"], 3, "置き済み——init は何も書かない")], None, INIT_FILES, {}),
    ("add-before-init", {"v1": DIR}, [(add(), 3, "requirements/screens/data/screens.csv が無い——先に init を走らせる")], None, [], {}),
    ("no-version", {}, [(["init"], 3, "版（v1 など）が 1 つも無い")], None, [], {}),
    ("broken-merge", {**V1_TWO, "v2/removed.csv": "種類,対象,理由\n画面,S-099,無い\n"}, [(add(), 1, "重ね合わせが決まりに反する")], None, [], {}),
    ("bad-kind", {"v1": DIR}, [(["init"], 0, ""), (add(kind="page"), 2, "種別 'page' は決まった値")], None, INIT_FILES, {}),
    ("tab-without-parent", {"v1": DIR}, [(["init"], 0, ""), (add(kind="tab"), 2, "種別 tab には親画面")], None, INIT_FILES, {}),
    ("parent-missing", {"v1": DIR}, [(["init"], 0, ""), (add(kind="dialog", parent="S-404"), 2, "親画面 S-404 が画面の表に無い")], None, INIT_FILES, {}),
    ("parent-on-top", {"v1": DIR}, [(["init"], 0, ""), (add(parent="S-001"), 2, "種別 top には親画面を書かない")], None, INIT_FILES, {}),
    ("empty-required", {"v1": DIR}, [(["init"], 0, ""), (add(purpose=" "), 2, "目的と背景 が空")], None, INIT_FILES, {}),
    ("missing-arg", {"v1": DIR}, [(["init"], 0, ""), (add()[:-2], 2, "add には --basis が要る")], None, INIT_FILES, {}),
    ("bad-prefix", {"v1": DIR}, [(["init", "--prefix", "s-"], 2, "画面IDの接頭辞 's-'")], None, [], {}),
    ("prefix-collides-feature", {"v1": DIR}, [(["init", "--prefix", "F-"], 2, "成果物の表の番号")], None, [], {}),
    ("prefix-looks-like-qa", {"v1": DIR}, [(["init", "--prefix", "Q-"], 2, "Q&A の番号の形になる"), (["init", "--prefix", "D-"], 2, "Q&A の番号の形になる")],
     None, [], {}),
    ("prefix-has-marker", {"v1": DIR}, [(["init", "--prefix", "TBD-"], 2, "未決定の印を含む"), (["init", "--prefix", "TODO-"], 2, "未決定の印を含む")],
     None, [], {}),
    ("settings-prefix-looks-like-qa", {**V1_TWO, SD + "settings.csv": "項目,値\n画面IDの接頭辞,Q-\nprofile,未設定\n"},
     [(add("設定", "setting"), 3, "Q&A の番号の形になる")], None, [], {}),
    ("bad-header-refused", {**V1_TWO, SD + "data/screens.csv": V1_TWO[SD + "data/screens.csv"].replace("画面ID,画面名,", "画面名,画面ID,", 1)},
     [(add("設定", "setting"), 3, "見出し行が決まり")], None, [], {}),
    ("unencodable-keeps-table", {"v1": DIR}, [(["init"], 0, ""), (add(), 0, "S-001"), (add("bad\udcffname", "setting"), 2, "UTF-8 にできない値")],
     None, INIT_FILES + added("S-001")[1:], {SD + "data/screens.csv": "S-001,受注一覧,top,"}),
    ("place-blocked-writes-nothing", {**V1_TWO, SD + "wireframes": "ファイル\n"},
     [(add("設定", "setting"), 3, "置き場所に書けない——何も書いていない")], None, [], {}),
    ("unknown-profile", {"v1": DIR}, [(["init", "--profile", "desktop"], 2, "profile 'desktop' はこのプラグインに無い")], None, [], {}),
    # ---- profile（#1094）
    ("web-spa-init-add", {"v1": DIR}, [
        (["init", "--profile", "web-spa"], 0, "profile: web-spa"),
        (add(path="/orders"), 0, "画面ID: S-001"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件"), INIT_FILES + added("S-001")[1:],
     {SD + "data/screens.csv": S_HEAD.replace(",根拠\n", ",根拠,パス\n") + "S-001,受注一覧,top,,担当者,下書き,,受注を探す,一覧と絞り込み,,,S-001.md,業務ルール: 担当者が受注を探す,/orders\n",
      SD + "data/transitions.csv": T_INIT.replace(",出すまとまり\n", ",出すまとまり,種類\n"),
      SD + "settings.csv": SETTINGS.replace("未設定", "web-spa"), SD + "common.md": "\n## 実現方式: web-spa\n",
      SD + "templates/spec.md": "## 未決の論点", SD + "S-001.md": "\n## 実現方式: web-spa\n"}),
    ("web-spa-add-without-path", {"v1": DIR}, [(["init", "--profile", "web-spa"], 0, ""), (add(), 2, "--path（パス）が要る")], None, INIT_FILES, {}),
    ("web-spa-add-tab-without-path", {"v1": DIR}, [
        (["init", "--profile", "web-spa"], 0, ""), (add(path="/orders"), 0, "S-001"), (add("明細", "tab", parent="S-001"), 0, "画面ID: S-002"),
    ], (0, "違反 0 件・必須の欄が空 0 件"), None, {SD + "data/screens.csv": "S-002,明細,tab,S-001,担当者,下書き,,受注を探す,一覧と絞り込み,,,S-002.md,業務ルール: 担当者が受注を探す,\n"}),
    ("web-spa-add-undecided-path", {"v1": DIR}, [(["init", "--profile", "web-spa"], 0, ""), (add(path="N/A。実現方式が未定"), 0, "S-001")],
     (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), None, {}),
    ("web-spa-add-bad-path", {"v1": DIR}, [(["init", "--profile", "web-spa"], 0, ""), (add(path="orders"), 2, "パス 'orders' は / で始まらない")], None, INIT_FILES, {}),
    ("unset-add-with-path", {"v1": DIR}, [(["init"], 0, ""), (add(path="/orders"), 2, "パスの列は無い")], None, INIT_FILES, {}),
    ("web-spa-plugin-template-when-none", {**V1_WEB_SPA}, [(add("設定", "setting", path="/settings"), 0, "<plugin>/templates/spec.md")],
     (1, "S-002: 入口の画面から遷移で辿れない"), None, {SD + "S-002.md": "\n## 実現方式: web-spa\n"}),
    ("settings-unknown-profile", {**V1_TWO, SD + "settings.csv": SETTINGS.replace("未設定", "desktop")}, [(add("設定", "setting"), 3, "profile 'desktop' はこのプラグインに無い")],
     None, [], {}),
    ("settings-bad-prefix", {**V1_TWO, SD + "settings.csv": "項目,値\n画面IDの接頭辞,x\nprofile,未設定\n"}, [(add(), 3, "settings.csv: 画面IDの接頭辞 'x'")], None, [], {}),
    ("spec-file-taken", {**V1_TWO, SD + "S-003.md": doc("S-003", "残り")}, [(add("設定", "setting"), 3, "雛形の置き場所が使われている")], None, [], {}),
    ("spec-loop-out-of-range", {"v1": DIR}, [(["init", "<old>"], 4, "対応の範囲")], None, [], {}),
    ("alone-with-spec-loop-arg", {"v1": DIR}, [(["init", "<alone>"], 0, ""), (add() + ["<alone>"], 0, "S-001")], None, INIT_FILES + added("S-001")[1:], {}),
    ("usage", {"v1": DIR}, [(["nothing"], 2, "usage: python3 write-screens.py hint")], None, [], {}),
    # ---- 基盤の profile から引く初期値（#1460）
    ("base-names-screen", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, BASE_INITIAL),
        (["init"], 0, "profile: web-spa、外部の profile: org/guide org v1"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件"), INIT_FILES,
     {SD + "settings.csv": EXT_SETTINGS, SD + "data/screens.csv": EXT_S_HEAD, SD + "data/transitions.csv": EXT_T_HEAD,
      SD + "data/screen-items.csv": I_INIT, SD + "common.md": "\n## 実現方式: web-spa\n",
      SD + "templates/spec.md": "\n## 実現方式: web-spa\n"}, guide()),
    # #1606: 外部の profile が足した列のある案件で add が断らず、足した列のセルを空で置く（周の前は 3 で断っていた——下の変異「足した列を受け付けない」が陽性対照）
    ("base-names-screen-then-add", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["init"], 0, "外部の profile: org/guide org v1"),
        (add(path="/orders"), 0, "画面ID: S-001"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES + added("S-001")[1:],
     {SD + "data/screens.csv": "S-001,受注一覧,top,,担当者,下書き,,受注を探す,一覧と絞り込み,,,S-001.md,業務ルール: 担当者が受注を探す,/orders,\n"}, guide()),
    ("base-no-screen-layer", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "に層 画面 が無い（画面の profile を名指していない）"),
        (["init"], 0, "画面IDの接頭辞: S-、profile: 未設定）"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES, {SD + "settings.csv": SETTINGS, SD + "data/screens.csv": S_HEAD},
     guide("層,形式の版,ファイル,重ねる先\n基盤,1,infra.csv,\n")),
    ("base-empty-overlay", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "の層 画面 の 重ねる先 が空（画面の profile を名指していない）"),
        (["init"], 0, "画面IDの接頭辞: S-、profile: 未設定）"),
    ], (0, "違反 0 件"), INIT_FILES, {SD + "settings.csv": SETTINGS}, guide(GUIDE_PROFILE.replace(",web-spa\n", ",\n"))),
    ("no-base-hint", {"v1": DIR}, [(["hint"], 0, "shared/platform/settings.csv が無い（基盤の profile から画面の profile を引かない）")], None, [], {}),
    ("explicit-unset-wins", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [(["init", "--profile", "未設定"], 0, "profile: 未設定）")],
     (0, "違反 0 件"), INIT_FILES, {SD + "settings.csv": SETTINGS}, guide()),
    ("explicit-web-spa-no-external", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [(["init", "--profile", "web-spa", "--external", "なし"], 0, "profile: web-spa）")],
     (0, "違反 0 件"), INIT_FILES, {SD + "settings.csv": SETTINGS.replace("未設定", "web-spa"), SD + "data/screens.csv": S_HEAD.replace(",根拠\n", ",根拠,パス\n")}, guide()),
    ("explicit-profile-skips-unreadable-base", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [(["init", "--profile", "web-spa"], 0, "profile: web-spa）")],
     (0, "違反 0 件"), INIT_FILES, {SD + "settings.csv": SETTINGS.replace("未設定", "web-spa")}),
    ("explicit-external", {"v1": DIR}, [(["init", "--profile", "web-spa", "--external", "org/guide org v1"], 0, "外部の profile: org/guide org v1")],
     (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES, {SD + "settings.csv": EXT_SETTINGS, SD + "data/screens.csv": EXT_S_HEAD}, guide()),
    ("explicit-external-bad-form", {"v1": DIR}, [(["init", "--profile", "web-spa", "--external", "org"], 2, "--external 'org' は")], None, [], {}),
    ("explicit-external-on-unset", {"v1": DIR}, [(["init", "--external", "org/guide org v1"], 4, "重ねる組み込みの profile が無い")], None, [], {}, guide()),
    # #1811: 外部の profile が screen-items.csv に入力の形・選択肢と同じ名前の列を足していれば、init は書く前に 4 で止める（任意の列の組と 2 つになる）。検査は止めない（test-check-screens.py の input-ext-adds-form）
    ("explicit-external-adds-input-column", {"v1": DIR}, [(["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4,
     "外部の profile が screen-items.csv に足す列 選択肢 が、core の任意の列（入力の形・選択肢）と重なる")], None, [], {},
     {"guide": {"v1": {**guide()["guide"]["v1"], f"{GUIDE_DIR}/screens/layout.csv": GUIDE_LAYOUT + "C-1,選択肢の列,docs/guide.md#画面,列,screen-items.csv,選択肢,,\n"}}}),
    # #1813: 出す利用者の列も同じ（検査は止めない——test-check-screens.py の viewer-ext-adds-column）
    ("explicit-external-adds-viewer-column", {"v1": DIR}, [(["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4,
     "外部の profile が screen-items.csv に足す列 出す利用者 が、core の任意の列（出す利用者）と重なる")], None, [], {},
     {"guide": {"v1": {**guide()["guide"]["v1"], f"{GUIDE_DIR}/screens/layout.csv": GUIDE_LAYOUT + "C-1,出す利用者の列,docs/guide.md#画面,列,screen-items.csv,出す利用者,,\n"}}}),
    # #1571: 既定がその列の語彙に無い画面の層は、init も書く前に 4 で止める（check-screens.py の load_external を共有する）
    ("explicit-external-default-outside-vocab", {"v1": DIR}, [(["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4,
     "種別 list の列 レイアウト の既定 'wide' が")], None, [], {}, GUIDE_WIDE),
    # #1582: 基盤の profile が名指す画面の層が行の決まりに合わないと、hint と引数なしの init は「明示して渡す」だけの行き止まりを案内しない。
    # Issue の再現の 4 手順（hint → 引数なしの init → 同じ外部の profile を明示した init は 4）と、案内どおり --external なし を渡せば書けて検査が 0（陽性対照）
    ("base-layer-default-outside-vocab", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "基盤の profile: 画面の層が決まりに合わない（外部の profile org/guide の org（タグ v1） の行 L-LIST: 種別 list の列 レイアウト の既定 'wide' が"),
        (["hint"], 0, LAYER_HINT),
        (["init"], 4, LAYER_INIT),
        (["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4, "種別 list の列 レイアウト の既定 'wide' が"),
        (["init", "--profile", "web-spa", "--external", "なし"], 0, "profile: web-spa）"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES,
     {SD + "settings.csv": SETTINGS.replace("未設定", "web-spa"), SD + "data/screens.csv": S_HEAD.replace(",根拠\n", ",根拠,パス\n")}, GUIDE_WIDE),
    # #1590: 案内の 2 つ目の道——shared/ を触らずに、直したタグを --external で明示すれば書ける（陽性対照。設定のタグは壊れた v1 のまま、直した v2 を名指す）
    ("base-layer-fixed-tag-explicit", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, LAYER_HINT),
        (["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4, "種別 list の列 レイアウト の既定 'wide' が"),
        (["init", "--profile", "web-spa", "--external", "org/guide org v2"], 0, "外部の profile: org/guide org v2"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES,
     {SD + "settings.csv": EXT_SETTINGS.replace("org/guide org v1", "org/guide org v2"), SD + "data/screens.csv": EXT_S_HEAD},
     {"guide": {**GUIDE_WIDE["guide"], "v2": guide()["guide"]["v1"]}}),
    # #1589: 層のファイルの中身の欠陥（ID が 2 行）でも、hint と引数なしの init は「明示して渡す」だけの行き止まりを案内しない（Issue の再現の 3 手順）。
    # 案内どおり --external なし を渡せば書けて検査が 0（陽性対照）
    ("base-layer-dup-id", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "基盤の profile: 画面の層が決まりに合わない（外部の profile org/guide の org（タグ v1） を読めない: 層 画面 に ID L-STD が 2 行ある"),
        (["hint"], 0, LAYER_HINT),
        (["init"], 4, LAYER_INIT),
        (["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4, "層 画面 に ID L-STD が 2 行ある"),
        (["init", "--profile", "web-spa", "--external", "なし"], 0, "profile: web-spa）"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES,
     {SD + "settings.csv": SETTINGS.replace("未設定", "web-spa"), SD + "data/screens.csv": S_HEAD.replace(",根拠\n", ",根拠,パス\n")}, GUIDE_DUP),
    # #1597: profile.csv の中身・画面の層の ファイル の当たり先・形式の版が読めない形か下限より下でも、同じに言い分ける
    dead_end("base-profile-dup-layer", GUIDE_PROFILE + "画面,1,screens/*.csv,web-spa\n", f"{GUIDE_DIR}/profile.csv に層 画面 が 2 行ある", True),
    dead_end("base-profile-bad-head", GUIDE_PROFILE.replace("層,形式の版,", "層,版,"), f"{GUIDE_DIR}/profile.csv の見出しが", True),
    dead_end("base-profile-utf8", GUIDE_PROFILE + "運用,1,ops.csv,\udcff\n", f"{GUIDE_DIR}/profile.csv が UTF-8 でない", True),
    dead_end("base-screen-file-missing", GUIDE_PROFILE.replace("screens/*.csv", "missing/*.csv"), "層 画面 の `ファイル` missing/*.csv に当たるファイルがその時点に無い"),
    dead_end("base-screen-file-outside", GUIDE_PROFILE.replace("screens/*.csv", "../x.csv"), "層 画面 の `ファイル` がリポジトリの profile の中を指していない"),
    dead_end("base-screen-version-low", GUIDE_PROFILE.replace("画面,1,", "画面,0.9,"), "層 画面 の形式の版 0.9 が、受け付ける範囲（1 以上 2 未満）の外"),
    dead_end("base-screen-version-unreadable", GUIDE_PROFILE.replace("画面,1,", "画面,1a,"), "形式の版が数字を `.` で区切った形でない: '1a'"),
    dead_end("base-screen-version-wide-digit", GUIDE_PROFILE.replace("画面,1,", "画面,１,"), "形式の版が数字を `.` で区切った形でない: '１'"),
    # #1597: profile.csv がその時点に無い（profile の名前が違う）のは今までどおり「読めない——明示して渡す」
    ("base-profile-missing", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS.replace("profile,org", "profile,other")}, [
        (["hint"], 0, "基盤の profile: 読めない（"),
        (["hint"], 0, "——init の引数を省くと止まる（--profile と --external を明示して渡す）"),
        (["init"], 4, "spec-profile/other/profile.csv がその時点に無い"),
    ], None, [], {}, guide()),
    ("base-layer-status-vocab-disjoint", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "基盤の profile: 画面の層が決まりに合わない（外部の profile org/guide の org（タグ v1） の行 S-1: 列 ステータス の語彙（完了）が決まった値"),
        (["hint"], 0, LAYER_HINT),
        (["init"], 4, LAYER_INIT),
    ], None, [], {}, GUIDE_STATUS),
    # #1581: ステータスの語彙が決まった値（下書き・記入中）と 1 つも重ならない画面の層も、init は書く前に 4 で止める（同じ load_external）
    ("explicit-external-status-vocab-disjoint", {"v1": DIR}, [(["init", "--profile", "web-spa", "--external", "org/guide org v1"], 4,
     "列 ステータス の語彙（完了）が決まった値（下書き・記入中）と 1 つも重ならない")], None, [], {}, GUIDE_STATUS),
    ("base-no-clone", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "基盤の profile: 読めない（"),
        (["init"], 4, "基盤の profile org/guide の org（タグ v1） を読めない"),
    ], None, [], {}),
    ("base-tag-missing", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS.replace("タグ,v1", "タグ,v9")}, [
        (["hint"], 0, "基盤の profile: 読めない（基盤の profile org/guide の org（タグ v9） を読めない: "),
        (["hint"], 0, "——init の引数を省くと止まる（--profile と --external を明示して渡す）"),
        (["init"], 4, "タグ v9 が無い"),
    ], None, [], {}, guide()),
    ("base-settings-missing-tag", {"v1": DIR, PLATFORM: "項目,値\nリポジトリ,org/guide\nprofile,org\n"}, [(["init"], 4, "項目 タグ の行が無い")], None, [], {}, guide()),
    ("base-settings-bad-header", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS.replace("項目,値", "名前,値")}, [(["init"], 4, "見出しの行が `項目,値` でない")], None, [], {}, guide()),
    ("base-overlay-unknown", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [(["init"], 4, "重ねる先 'desktop' はこのプラグインの profile でない")], None, [], {},
     guide(GUIDE_PROFILE.replace(",web-spa\n", ",desktop\n"))),
    ("base-old-spec-loop", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [(["init", "<noext>"], 4, "spec-loop に external-profile.py が無い")], None, [], {}, guide()),
    # /code-review 1 パス目 CR1-1・CR1-2: 行に写せない設定の値・init が拒む画面の層は初期値にしない（clone は環境変数で指す——設定のリポジトリの名前に依らず見つかる）
    ("base-repo-without-slash", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS.replace("リポジトリ,org/guide", "リポジトリ,guide")}, [
        (["hint"], 0, "基盤の profile: 読めない（"),
        (["init"], 4, "画面の profile を名指しているが、`外部の profile` の行"),
    ], None, [], {}, {**guide(), "env": True}),
    ("base-name-with-space", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS.replace("profile,org", "profile,my org")}, [
        (["init"], 4, "に写せない形"),
    ], None, [], {}, {"guide": {"v1": {k.replace(GUIDE_DIR, "spec-profile/my org"): v for k, v in guide()["guide"]["v1"].items()}}, "env": True}),
    # /code-review 2 パス目 CR2-1: 名指しが無ければ、行に写せない値でも今の初期値（周の base と同じ）
    ("base-no-screen-name-with-space", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS.replace("profile,org", "profile,my org")}, [
        (["init"], 0, "画面IDの接頭辞: S-、profile: 未設定）"),
    ], (0, "違反 0 件"), INIT_FILES, {SD + "settings.csv": SETTINGS},
     {"guide": {"v1": {"spec-profile/my org/profile.csv": "層,形式の版,ファイル,重ねる先\n基盤,1,infra.csv,\n", "spec-profile/my org/infra.csv": GUIDE_INFRA}}, "env": True}),
    ("base-screen-layer-version-out-of-range", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [
        (["hint"], 0, "基盤の profile: 読めない（"),
        (["hint"], 0, "——init の引数を省くと止まる（--profile と --external を明示して渡す）"),
        (["init"], 4, "形式の版 2"),
    ], None, [], {}, guide(GUIDE_PROFILE.replace("画面,1,", "画面,2,"))),
    ("base-alone", {"v1": DIR, PLATFORM: PLATFORM_SETTINGS}, [(["init", "<alone>"], 0, "外部の profile: org/guide org v1")], None, INIT_FILES,
     {SD + "settings.csv": EXT_SETTINGS}, guide()),
    # ---- デザインシステム（#1606）
    ("ds-init-add-check", {"v1": DIR}, [
        (["init", "--design-system", DS_VALUE], 0, f"デザインシステム: {DS_VALUE}"),
        (add(), 0, "画面ID: S-001"),
        (["<edit>", SD + "data/screen-items.csv", ",出す利用者,部品\n", ",出す利用者,部品\n" + DS_INIT_ITEM.format("Button")], 0, ""),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件"), [f for f in INIT_FILES if not f.endswith("screen-items.csv")] + added("S-001")[1:],
     {SD + "settings.csv": SETTINGS + f"デザインシステム,{DS_VALUE}\n", SD + "data/screen-items.csv": I_INIT.replace(",出す利用者\n", ",出す利用者,部品\n"),
      SD + "data/screens.csv": S_HEAD}, ds_guide()),
    ("ds-init-add-check-id", {"v1": DIR}, [
        (["init", "--design-system", DS_VALUE], 0, ""), (add(), 0, ""),
        (["<edit>", SD + "data/screen-items.csv", ",出す利用者,部品\n", ",出す利用者,部品\n" + DS_INIT_ITEM.format("CMP-002")], 0, ""),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), None, {}, ds_guide()),
    ("ds-init-add-check-outside", {"v1": DIR}, [
        (["init", "--design-system", DS_VALUE], 0, ""), (add(), 0, ""),
        (["<edit>", SD + "data/screen-items.csv", ",出す利用者,部品\n", ",出す利用者,部品\n" + DS_INIT_ITEM.format("DataGrid")], 0, ""),
    ], (1, "I-001 部品: 'DataGrid' は デザインシステム org/guide の acme-ds（タグ release-v1） の部品（ID か名前）に無い"), None, {}, ds_guide()),
    ("ds-init-unreadable", {"v1": DIR}, [(["init", "--design-system", "org/guide acme-ds release-v9"], 4, "タグ release-v9 が無い")], None, [], {}, ds_guide()),
    ("ds-init-no-layer", {"v1": DIR}, [(["init", "--design-system", "org/guide other release-v1"], 4, "デザインシステム org/guide の other（タグ release-v1） を読めない")],
     None, [], {}, ds_guide()),
    ("ds-init-bad-form", {"v1": DIR}, [(["init", "--design-system", "acme-ds"], 2, "--design-system 'acme-ds' は")], None, [], {}),
    ("ds-init-none", {"v1": DIR}, [(["init", "--design-system", "なし"], 0, "画面IDの接頭辞: S-、profile: 未設定）")], (0, "違反 0 件"), INIT_FILES,
     {SD + "settings.csv": SETTINGS, SD + "data/screen-items.csv": I_INIT}),
    ("ds-init-with-external", {"v1": DIR}, [
        (["init", "--profile", "web-spa", "--external", "org/guide org v1", "--design-system", DS_VALUE], 0, f"外部の profile: org/guide org v1、デザインシステム: {DS_VALUE}"),
        (add(path="/orders"), 0, "画面ID: S-001"),
    ], (0, "違反 0 件・必須の欄が空 0 件・未決定 0 件"), INIT_FILES + added("S-001")[1:],
     {SD + "settings.csv": EXT_SETTINGS + f"デザインシステム,{DS_VALUE}\n", SD + "data/screen-items.csv": I_INIT.replace(",出す利用者\n", ",出す利用者,部品\n"),
      SD + "data/screens.csv": EXT_S_HEAD}, DS_WITH_GUIDE),
    ("ds-init-external-adds-component", {"v1": DIR}, [
        (["init", "--profile", "web-spa", "--external", "org/guide org v1", "--design-system", DS_VALUE], 4, "外部の profile が screen-items.csv に列 部品 を足していて"),
    ], None, [], {}, DS_WITH_COMPONENT_GUIDE),
    ("ds-add-extra-screens-column", {**V1_TWO, SD + "settings.csv": SETTINGS + f"デザインシステム,{DS_VALUE}\n",
                                     SD + "data/screen-items.csv": DS_V1_ITEMS,
                                     SD + "data/screens.csv": V1_TWO[SD + "data/screens.csv"].replace(",根拠\n", ",根拠,レイアウト\n").replace(",業務\n", ",業務,\n")},
     [(add("設定", "setting"), 3, "data/screens.csv:1: 見出し行が決まり")], None, [], {}),
    ("ds-add-items-without-component", {**V1_TWO, SD + "settings.csv": SETTINGS + f"デザインシステム,{DS_VALUE}\n"},
     [(add("設定", "setting"), 3, "data/screen-items.csv:1: 見出し行が決まり")], None, [], {}),
    ("ds-add-not-named", {**V1_TWO, SD + "data/screen-items.csv": DS_V1_ITEMS}, [(add("設定", "setting"), 3, "data/screen-items.csv:1: 見出し行が決まり")], None, [], {}),
    ("ds-add-named", {**V1_TWO, SD + "settings.csv": SETTINGS + f"デザインシステム,{DS_VALUE}\n", SD + "data/screen-items.csv": DS_V1_ITEMS},
     [(add("設定", "setting"), 0, "画面ID: S-003")], None, added("S-003"), {SD + "data/screens.csv": "S-003,設定,setting,,担当者,下書き,"}),
]


failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def copy_spec_loop(dest: Path, version: str | None = None) -> Path:
    assert_in_tmp(dest)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    if version is not None:
        manifest = json.loads((dest / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        manifest["version"] = version
        (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return dest


def copy_plugin(dest: Path, source: Path = PLUGIN) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def build_profile_repo(root: Path, tags: dict[str, dict[str, str]], env: dict[str, str]) -> None:
    """外部の profile のリポジトリ（本物の git）。タグの順にファイルを全部置き直してコミットし、タグを付ける（test-check-screens.py と同じ形）。"""
    assert_in_tmp(root)
    git_env = {**env, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        "-c", "tag.gpgsign=false", *args], check=True, capture_output=True, env=git_env)

    root.mkdir(parents=True)
    git("init", "-q", "-b", "main")
    for tag, files in tags.items():
        for path in [p for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts]:
            path.unlink()
        for rel, body in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8", errors="surrogateescape")  # 試料の \udcff は UTF-8 でないバイト（#1597）
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", tag)
        git("tag", tag)


def git_state(root: Path, env: dict[str, str]) -> tuple[str, ...]:
    """clone の HEAD・参照・作業ツリーの状態（変えていないことを見る）。"""
    git_env = {**env, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    out = []
    for args in (["rev-parse", "HEAD"], ["symbolic-ref", "HEAD"], ["for-each-ref"], ["status", "--porcelain", "--ignored"]):
        out.append(subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=git_env).stdout)
    return tuple(out)


def install_trap(plugins: Path, marker: Path) -> None:
    """プラグインの隣に、読み込まれたら印を書く偽の platform-spec を置く（A5——screen-spec が platform-spec を読み込まない）。"""
    assert_in_tmp(plugins)
    trap = plugins / "platform-spec"
    (trap / ".claude-plugin").mkdir(parents=True)
    (trap / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "platform-spec", "version": "0.1.0"}), encoding="utf-8")
    (trap / "scripts").mkdir()
    body = f"from pathlib import Path\nPath({str(marker)!r}).write_text('読み込まれた', encoding='utf-8')\n"
    for name in ("check-infra-profile.py", "__init__.py"):
        (trap / "scripts" / name).write_text(body, encoding="utf-8")
    # #1606 の A10: design-system も読み込まない——読み込まれたら隣に `design-system-loaded` を書く偽の design-system
    (plugins / "design-system" / "scripts").mkdir(parents=True)
    for name in ("check-design-system.py", "build-outputs.py", "domain-rules.py", "design-sources.py"):
        (plugins / "design-system" / "scripts" / name).write_text(f"from pathlib import Path\nPath({str(marker.with_name('design-system-loaded'))!r}).write_text('読み込まれた', encoding='utf-8')\n", encoding="utf-8")


def platform_mismatches(module, platform) -> list[str]:
    """写した基盤の profile の設定（`PLATFORM_*`）と platform-spec の `check-infra-profile.py` の定数の食い違い。"""
    problems = []
    if module.PLATFORM_SETTINGS != platform.SETTINGS:
        problems.append(f"設定の置き場所 {module.PLATFORM_SETTINGS!r} が platform-spec の {platform.SETTINGS!r} と違う")
    if list(module.PLATFORM_SETTINGS_COLUMNS) != list(platform.SETTINGS_COLUMNS):
        problems.append(f"設定の見出し {module.PLATFORM_SETTINGS_COLUMNS} が platform-spec の {platform.SETTINGS_COLUMNS} と違う")
    if tuple(module.PLATFORM_KEYS) != tuple(platform.SETTING_KEYS):
        problems.append(f"設定の項目 {module.PLATFORM_KEYS} が platform-spec の {platform.SETTING_KEYS} と違う")
    return problems


def base_reference_mismatches(module, profiles_md: str, tables: str) -> list[str]:
    """基盤の profile から引く初期値（#1460）の原本（`profiles.md` の小節・`tables.md` の `init`）と本体の定数の食い違い。"""
    try:
        base = section_of(profiles_md, "### 基盤の profile から引く初期値")
        rules = section_of(tables, "## `init` と `add`")
    except ValueError as e:
        return [f"references の節が無い: {e}"]
    problems = []
    if f"（重ねた全体の `{module.PLATFORM_SETTINGS}`。" not in base:
        problems.append(f"基盤の profile の設定の置き場所 {module.PLATFORM_SETTINGS} が profiles.md に無い")
    if f"見出し行 `{','.join(module.PLATFORM_SETTINGS_COLUMNS)}`" not in base:
        problems.append("基盤の profile の設定の見出し行が profiles.md と違う")
    if f"項目 `{'`・`'.join(module.PLATFORM_KEYS)}`" not in base:
        problems.append("基盤の profile の設定の項目が profiles.md と違う")
    if f"`profile.csv` の層 `{module.checks.EXTERNAL_LAYER}` の `重ねる先`（" not in base:
        problems.append("名指しの層が profiles.md と違う")
    if f"`{module.EXTERNAL_NONE}` なら書かない" not in rules:
        problems.append(f"`--external {module.EXTERNAL_NONE}` が tables.md の init に無い")
    return problems


BASE_REFERENCE_MUTATIONS = [  # (名前, ファイル, 壊す前, 壊した後)
    ("設定の置き場所", "profiles", "（重ねた全体の `shared/platform/settings.csv`。", "（重ねた全体の `shared/settings.csv`。"),
    ("設定の見出し行", "profiles", "見出し行 `項目,値`、", "見出し行 `名前,値`、"),
    ("設定の項目", "profiles", "項目 `リポジトリ`・`profile`・`タグ`", "項目 `リポジトリ`・`profile`・`版`"),
    ("名指しの層", "profiles", "`profile.csv` の層 `画面` の `重ねる先`（spec-loop", "`profile.csv` の層 `基盤` の `重ねる先`（spec-loop"),
    ("--external なし", "tables", "`なし` なら書かない", "`無し` なら書かない"),
]


PLATFORM_MUTATIONS = [  # (名前, 本体の壊す前, 壊した後)
    ("設定の置き場所", 'PLATFORM_SETTINGS = "shared/platform/settings.csv"', 'PLATFORM_SETTINGS = "shared/settings.csv"'),
    ("設定の見出し", 'PLATFORM_SETTINGS_COLUMNS = ["項目", "値"]', 'PLATFORM_SETTINGS_COLUMNS = ["項目", "設定"]'),
    ("設定の項目", 'PLATFORM_KEYS = ("リポジトリ", "profile", "タグ")', 'PLATFORM_KEYS = ("リポジトリ", "profile", "版")'),
]


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def changed(before: dict[str, bytes], after: dict[str, bytes]) -> list[str]:
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def drawio_title(text: str) -> str:
    root = ET.fromstring(text)
    cell = next(c for c in root.iter("mxCell") if c.get("id") == "title")
    return cell.get("value")


def run_case(plugin: Path, case_dir: Path, case) -> tuple[bool, str]:
    """(期待どおりか, 説明)。"""
    name, files, steps, final, allowed, contents, *rest = case
    options = rest[0] if rest else {}
    assert_in_tmp(case_dir)
    docs = case_dir / "docs"
    docs.mkdir(parents=True)
    for rel, body in files.items():
        path = docs / rel
        if body is DIR:
            path.mkdir(parents=True, exist_ok=True)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    home = case_dir / "home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE")
           and not k.startswith("GIT_")}
    env["HOME"] = str(home)
    guide_before = None
    if "guide" in options:  # 基盤の profile のリポジトリ（#1460）。案件の根（docs の親）の CLAUDE.md の行で探させる
        build_profile_repo(case_dir / "guide", options["guide"], env)
        (case_dir / "CLAUDE.md").write_text("# 案件\n\n外部の profile の clone: org/guide guide\n", encoding="utf-8")
        if options.get("env"):
            env["SPEC_PROFILE_CLONE"] = str(case_dir / "guide")
        guide_before = git_state(case_dir / "guide", env)
    alone = None
    start = snapshot(docs)
    watched = plugin.parent  # 読み込んだプラグインに `__pycache__` を書かない
    plugins_before = snapshot(watched)
    for argv, code, text in steps:
        if argv[0] == "<edit>":
            path = docs / argv[1]
            text = path.read_text(encoding="utf-8")
            if text.count(argv[2]) != 1:  # 直す箇所が無いまま進むと、手で直したつもりの試料が直していない形で通る
                return False, f"{argv[1]}: 手で直す箇所 {argv[2]!r} が {text.count(argv[2])} 回現れる"
            path.write_text(text.replace(argv[2], argv[3]), encoding="utf-8")
            start = {**start, argv[1]: path.read_bytes()}  # 手で直したのは書いたファイルに数えない
            continue
        script = plugin / "scripts" / TARGET
        extra: list[str] = []
        args = [a for a in argv if a not in ("<alone>", "<old>", "<noext>")]
        if "<alone>" in argv:
            if alone is None:
                alone = copy_plugin(case_dir / "alone" / "screen-spec", plugin)
                copy_spec_loop(case_dir / "elsewhere" / "spec-loop")
            script = alone / "scripts" / TARGET
            extra = ["--spec-loop", str(case_dir / "elsewhere" / "spec-loop")]
        if "<old>" in argv:
            extra = ["--spec-loop", str(copy_spec_loop(case_dir / "old" / "spec-loop", version="0.92.0"))]
        if "<noext>" in argv:  # 外部の profile を読む部分（external-profile.py）の無い spec-loop
            noext = copy_spec_loop(case_dir / "noext" / "spec-loop")
            (noext / "scripts" / "external-profile.py").unlink()
            extra = ["--spec-loop", str(noext)]
        command = args[:1] + ([str(docs)] if args[0] in ("hint", "init", "add") else []) + args[1:] + extra
        before = snapshot(docs)
        proc = subprocess.run([sys.executable, "-I", str(script), *command], capture_output=True, text=True, cwd=case_dir, env=env)
        out = proc.stdout + proc.stderr
        for where in sorted({str(p) for p in (plugin, plugin.resolve(), *(() if alone is None else (alone, alone.resolve())))}, key=len, reverse=True):
            out = out.replace(where, "<plugin>")
        if "Traceback" in out:
            return False, f"{argv[:2]}: Traceback {out[-400:]}"
        if proc.returncode != code or text not in out:
            return False, f"{argv[:2]}: exit={proc.returncode}（期待 {code}）{out[-400:]}"
        if code != 0 and snapshot(docs) != before:
            return False, f"{argv[:2]}: 0 以外なのに正本を書いた: {changed(before, snapshot(docs))}"
    if snapshot(watched) != plugins_before:
        return False, f"読み込んだプラグインにファイルを書いた: {changed(plugins_before, snapshot(watched))}"
    if guide_before is not None and git_state(case_dir / "guide", env) != guide_before:
        return False, "profile の clone（作業ツリー・HEAD・参照）を変えた"
    after = snapshot(docs)
    if allowed is not None and changed(start, after) != sorted(allowed):
        return False, f"書いたファイルが決めたものと違う: {changed(start, after)}"
    for rel, needle in contents.items():
        body = after.get(rel, b"").decode("utf-8")
        if needle.startswith("<xml:"):
            try:
                ok = drawio_title(body) == needle[len("<xml:"):-1]
            except (ET.ParseError, StopIteration):
                ok = False
            if not ok:
                return False, f"{rel}: drawio の見出しが {needle!r} でない"
        elif needle not in body:
            return False, f"{rel}: {needle!r} が無い"
    for rel in after:
        if rel.endswith(".md") and "/requirements/screens/" in rel and rel not in start and Path(rel).name not in ("common.md", "spec.md"):
            problems = section_problems(after[rel].decode("utf-8"))
            if problems:
                return False, f"{rel}: 作った仕様書が雛形の決まりに合わない: {problems}"
    if final is not None:
        proc = subprocess.run([sys.executable, "-I", str(plugin / "scripts" / CHECK), str(docs)], capture_output=True, text=True, cwd=case_dir, env=env)
        out = proc.stdout + proc.stderr
        if proc.returncode != final[0] or final[1] not in out:
            return False, f"check-screens: exit={proc.returncode}（期待 {final[0]}）{out[-400:]}"
    return True, ""


def run_cases(plugin: Path, work: Path, only: str | None = None) -> dict[str, tuple[bool, str]]:
    return {case[0]: run_case(plugin, work / f"case{i}", case) for i, case in enumerate(CASES) if only is None or case[0] == only}


# ---- 雛形の決まり（`references/prose.md` の「雛形」）


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sys.dont_write_bytecode = True
CHECKS = load("check_screens_for_test", PLUGIN / "scripts" / CHECK)
SPEC_EXIT = load("check_spec_exit_for_test", SPEC_LOOP / "scripts" / "check-spec-exit.py")
QA_NUMBER = re.compile(r"(?<![A-Za-z0-9-])[QD]-(?:[A-Z]-)?[0-9]{3,}")


def sections(text: str) -> list[tuple[str, list[str]]]:
    """(`## ` の見出し, 中身の行) の並び。"""
    out: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out:
            out[-1][1].append(line)
    return out


def section_problems(text: str) -> list[str]:
    """節の名前と順・表で持つ節は印だけ・散文の節は空でない。"""
    found = [(h, lines) for h, lines in sections(text) if not h.startswith(CHECKS.PROFILE_SECTION)]  # profile の節は profile_template_problems
    problems = []
    if [h for h, _ in found] != [h for h, _ in CHECKS.SECTIONS]:
        problems.append(f"節が {[h for h, _ in found]}")
    tabled = dict(CHECKS.SECTIONS)
    for heading, lines in found:
        body = [line.strip() for line in lines if line.strip()]
        if tabled.get(heading):
            if body != [MARK]:
                problems.append(f"表で持つ節 {heading} が印だけでない: {body}")
        elif not CHECKS.COMMENT.sub("", "\n".join(lines)).strip():
            problems.append(f"散文の節 {heading} が空")
    return problems


def template_problems(spec: str, common: str) -> list[str]:
    problems = section_problems(spec)
    if not spec.startswith("# {{画面ID}} {{画面名}}\n"):
        problems.append("仕様書の雛形の最初の見出しが # {{画面ID}} {{画面名}} でない")
    if "[TOC]" not in spec:
        problems.append("仕様書の雛形に目次（[TOC]）が無い")
    for label, text in (("仕様書", spec), ("共通仕様", common)):
        if SPEC_EXIT.find_markers(text):
            problems.append(f"{label}の雛形に未決定の印がある: {SPEC_EXIT.find_markers(text)}")
        if QA_NUMBER.search(text):
            problems.append(f"{label}の雛形に Q&A の番号がある")
        for word in ("決定", "確定"):
            if word in text:
                problems.append(f"{label}の雛形に「{word}」がある")
    names = [line[3:].strip() for line in common.splitlines() if line.startswith("## ")]
    prose = (REFS / "prose.md").read_text(encoding="utf-8")
    listed = re.search(r"- 節は、(.+?)。案件で要る節を足してよい", prose)
    if listed is None or names != listed.group(1).split("・"):
        problems.append(f"共通仕様の雛形の節 {names} が references/prose.md の「共通仕様」と違う")
    return problems


def profile_template_problems(fragments: dict[str, str]) -> list[str]:
    """profile の節の雛形（`profiles/<profile>/`）——節の見出し・方式が未定の言い回し・方式が決まったら書く小見出しの一覧・印と番号と語（#1094）。"""
    problems = []
    for profile, parts in sorted(fragments.items()):
        for name, text in sorted(parts.items()):
            label = f"profiles/{profile}/{name}"
            if not text.startswith(f"\n## {CHECKS.PROFILE_SECTION}{profile}\n"):
                problems.append(f"{label} が空行と ## {CHECKS.PROFILE_SECTION}{profile} で始まらない")
            lines = CHECKS.Checker.without_comments(text)
            body = "\n".join(line for line in lines if not line.startswith("## ")).strip()
            if not CHECKS.undecided_profile(body):
                problems.append(f"{label} の中身が N/A。実現方式が未定 でない: {body!r}")
            want = CHECKS.PROFILES.get(profile, {}).get("screen" if name == "spec.md" else "common", None)
            listed = re.findall(r"^### (.+)$", "\n".join(CHECKS.COMMENT.findall(text)), flags=re.MULTILINE)
            if want is None or listed != want:
                problems.append(f"{label} の書く小見出しの一覧 {listed} が check-screens.py の PROFILES と違う")
            if SPEC_EXIT.find_markers(CHECKS.mask_undecided(text)):
                problems.append(f"{label} に未決定の印がある")
            if QA_NUMBER.search(text):
                problems.append(f"{label} に Q&A の番号がある")
            for word in ("決定", "確定"):
                if word in text:
                    problems.append(f"{label} に「{word}」がある")
    return problems


PROFILE_TEMPLATE_MUTATIONS = [
    ("見出しを変える", "spec.md", "## 実現方式: web-spa\n", "## 方式: web-spa\n"),
    ("言い回しを変える", "spec.md", "\nN/A。実現方式が未定\n", "\nN/A。あとで\n"),
    ("小見出しを落とす", "spec.md", "### 一覧の送り方\n", ""),
    ("共通仕様の小見出しを変える", "common.md", "### アプリの外枠\n", "### 外枠\n"),
    ("未決定の印を置く", "common.md", "\nN/A。実現方式が未定\n", "\nN/A。実現方式が未定\nTBD\n"),
]


# (名前, 雛形, 壊す前, 壊した後)
TEMPLATE_MUTATIONS = [
    ("表で持つ節に散文を書く", "spec", "## 3. レイアウト\n\n<!-- screen-spec: 表 -->\n", "## 3. レイアウト\n\n<!-- screen-spec: 表 -->\n画面の上に検索\n"),
    ("表で持つ節から印を外す", "spec", "## 4. データ表示\n\n<!-- screen-spec: 表 -->\n", "## 4. データ表示\n\n一覧の列\n"),
    ("節を落とす", "spec", "## 9. 他システム連携\n", "## 9. ほか\n"),
    ("散文の節を空にする", "spec", "N/A。この画面は他のシステムとやりとりしない。\n", "\n"),
    ("未決定の印を置く", "spec", "N/A。この画面に未決の論点は無い。", "未定"),
    ("「確定」を置く", "spec", "N/A。この画面に未決の論点は無い。", "確定した。"),
    ("Q&A の番号を置く", "common", "## 用語\n", "## 用語\n\nQ-R-001\n"),
    ("共通仕様の節を落とす", "common", "## 用語\n", "## ことば\n"),
    ("差し込みを外す", "spec", "# {{画面ID}} {{画面名}}\n", "# 画面\n"),
]


# ---- 本体の定数と `references/tables.md`


def section_of(markdown: str, heading: str) -> str:
    start = markdown.index(heading)
    rest = markdown[start + len(heading):]
    found = re.search(r"^#{1,2} ", rest, flags=re.MULTILINE)
    return rest[:found.start()] if found else rest


def reference_mismatches(module, tables: str) -> list[str]:
    problems = []
    try:
        settings = section_of(tables, "## 案件ごとの設定（`settings.csv`）")
        rules = section_of(tables, "## `init` と `add`")
        tree = section_of(tables, "## 置き場所")
    except ValueError as e:
        return [f"references/tables.md の節が無い: {e}"]
    rows = {m.group(1): m.group(2) for m in re.finditer(r"^\| `([^`]+)` \|.*\| `([^`]+)` \|$", settings, flags=re.MULTILINE)}
    if rows != {module.PREFIX_KEY: module.DEFAULT_PREFIX, module.PROFILE_KEY: module.UNSET}:
        problems.append(f"設定の項目と既定 {rows} が本体と違う")
    if f"見出し行は `{','.join(module.SETTINGS_COLUMNS)}`" not in settings:
        problems.append("設定の見出し行が本体と違う")
    for path, where in ((module.SETTINGS, tree), (module.SPEC_TEMPLATE, tree)):
        if Path(path).name not in where:
            problems.append(f"{path} が置き場所に無い")
    if f"`requirements/screens/{Path(module.SETTINGS).name}`" not in settings:
        problems.append("設定のファイルの置き場所が本体と違う")
    if f"{module.ID_DIGITS} 桁以上の 0 埋め" not in rules:
        problems.append("採番の桁が本体と違う")
    if f"`ステータス` は `{module.DRAFT}`" not in rules:
        problems.append("足した行のステータスが本体と違う")
    if "`wireframes/<画面ID>.drawio`" not in rules or module.WIREFRAMES != CHECKS.SCREENS_DIR + "wireframes/":
        problems.append("ワイヤーフレームの置き場所が本体と違う")
    if f"`{'`・`'.join(module.FRONTEND)}`" not in tables:
        problems.append("フロントエンドの行の綴りが本体と違う")
    return problems


REFERENCE_MUTATIONS = [
    ("接頭辞の既定", "| `S-` |", "| `A-` |"),
    ("profile の既定", "| `未設定` |", "| `なし` |"),
    ("設定の見出し行", "見出し行は `項目,値`", "見出し行は `名前,値`"),
    ("採番の桁", "3 桁以上の 0 埋め", "4 桁以上の 0 埋め"),
    ("足した行のステータス", "`ステータス` は `下書き`", "`ステータス` は `記入中`"),
    ("フロントエンドの綴り", "`frontend`・`フロントエンド`", "`front`・`フロントエンド`"),
]


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    # ---- #1606: 足した列を受け付ける・デザインシステムを書く
    ("足した列を受け付けない", "        if not checks.header_accepts(path, docs.whole.headers[path], profile, *named):\n",
     "        if docs.whole.headers[path] != columns(path, profile):\n", "base-names-screen-then-add"),
    ("外部の profile の名指しを見ない", "named = (bool(settings.get(EXTERNAL_KEY)), bool(settings.get(DESIGN_KEY)))",
     "named = (False, bool(settings.get(DESIGN_KEY)))", "base-names-screen-then-add"),
    ("デザインシステムの名指しを見ない", "named = (bool(settings.get(EXTERNAL_KEY)), bool(settings.get(DESIGN_KEY)))",
     "named = (bool(settings.get(EXTERNAL_KEY)), False)", "ds-init-add-check"),
    ("名指さなくても足した列を受け付ける", "named = (bool(settings.get(EXTERNAL_KEY)), bool(settings.get(DESIGN_KEY)))", "named = (True, True)", "ds-add-not-named"),
    ("足した列を空で置かない", "    header = docs.whole.headers[checks.SCREENS]  #", "    header = columns(checks.SCREENS, profile)  #", "base-names-screen-then-add"),
    ("デザインシステムの行を書かない", "    settings += [[DESIGN_KEY, \" \".join(design_setting)]] if design_setting else []\n", "", "ds-init-add-check"),
    ("デザインシステムを読まずに書く", "design = checker.load_design(*design_setting) if design_setting else None",
     "design = checks.Design(*design_setting, \"\") if design_setting else None", "ds-init-unreadable"),
    ("デザインシステムの部品の列を足さない", "added = checks.added_columns(checker.load_external(*external).columns if external else None, design, init=True)",
     "added = checks.added_columns(checker.load_external(*external).columns if external else None, None, init=True)", "ds-init-add-check"),
    ("外部の profile の足す列を読まない（デザインシステムのとき）", "added = checks.added_columns(checker.load_external(*external).columns if external else None, design, init=True)",
     "added = checks.added_columns(None, design, init=True)", "ds-init-with-external"),
    ("最大の番号の次でなく最大を採る", "max(numbers, default=0) + 1", "max(numbers, default=0)", "numbering-v2-removed"),
    ("項目と遷移の表の鍵を数えない", "            for path in checks.TABLES:\n                file = root / path",
     "            for path in checks.TABLES[:1]:\n                file = root / path", "numbering-avoids-item-keys"),
    ("作業中の版の表に足さず置き直す", "    if own.is_file():", "    if False:", "numbering-appends-in-v2"),
    ("置き済みでも init が書く", "    if there:\n        raise Refused(\"置き済み", "    if False:\n        raise Refused(\"置き済み", "init-twice"),
    ("種別を確かめない", "    if kind not in checks.SCREEN_KINDS:", "    if False:", "bad-kind"),
    ("tab に親画面を求めない", "        if not parent:\n", "        if False:\n", "tab-without-parent"),
    ("親画面が表に在るかを見ない", "        if parent not in screens:", "        if False:", "parent-missing"),
    ("必須の欄の空を見ない", "        if not values[column].strip():", "        if False:", "empty-required"),
    ("ステータスを下書きにしない", '"ステータス": DRAFT,', '"ステータス": "記入中",', "empty-init-add"),
    ("案件の雛形を使わない", "    template = docs.text(SPEC_TEMPLATE)", "    template = None", "project-template-used"),
    ("drawio に差し込む値を XML にしない", "escape(name, {'\"': \"&quot;\"})", "name", "escapes-drawio-and-csv"),
    ("接頭辞の形を見ない", "    if not PREFIX.fullmatch(prefix):", "    if False:", "bad-prefix"),
    ("Q&A の番号の形を見ない", "    if any(shape.fullmatch(sample) for shape in (qa.NUMBER, qa.INTERNAL_NUMBER)):", "    if False:", "prefix-looks-like-qa"),
    ("未決定の印を見ない", "    if docs.design.spec_exit.find_markers(sample):", "    if False:", "prefix-has-marker"),
    ("書けない置き場所を書く前に見ない", "        if blocked:\n", "        if False:\n", "place-blocked-writes-nothing"),
    ("表の見出し行を見ない", "        if not checks.header_accepts(path, docs.whole.headers[path], profile, *named):", "        if False:", "bad-header-refused"),
    ("書く前に符号にしない", "            data = {path: text.encode(\"utf-8\") for path, text in files.items()}", "            data = {path: text for path, text in files.items()}", "unencodable-keeps-table"),
    ("成果物の表の番号と重ねてよい", "    if prefix in taken:", "    if False:", "prefix-collides-feature"),
    ("profile を確かめない", "    if profile != UNSET and (profile not in profiles() or profile not in checks.PROFILES):", "    if False:", "unknown-profile"),
    # ---- profile（#1094）
    ("profile の列を見出し行に入れない", "files = {path: table(columns(path, profile) + added.get(path, []), []) for path in checks.TABLES}",
     "files = {path: table(checks.COLUMNS[path] + added.get(path, []), []) for path in checks.TABLES}", "web-spa-init-add"),
    ("共通仕様に profile の節を足さない", "files[COMMON] = with_profile((TEMPLATES / \"common.md\").read_text(encoding=\"utf-8\"), profile, \"common.md\")",
     "files[COMMON] = (TEMPLATES / \"common.md\").read_text(encoding=\"utf-8\")", "web-spa-init-add"),
    ("案件の雛形に profile の節を足さない", "files[SPEC_TEMPLATE] = with_profile((TEMPLATES / \"spec.md\").read_text(encoding=\"utf-8\"), profile, \"spec.md\")",
     "files[SPEC_TEMPLATE] = (TEMPLATES / \"spec.md\").read_text(encoding=\"utf-8\")", "web-spa-init-add"),
    ("プラグインの雛形に profile の節を足さない", "        template = with_profile((TEMPLATES / \"spec.md\").read_text(encoding=\"utf-8\"), profile, \"spec.md\")",
     "        template = (TEMPLATES / \"spec.md\").read_text(encoding=\"utf-8\")", "web-spa-plugin-template-when-none"),
    ("パスを求めない", "        if not path_value and kind not in checks.CHILD_KINDS:", "        if False:", "web-spa-add-without-path"),
    ("tab にもパスを求める", "        if not path_value and kind not in checks.CHILD_KINDS:", "        if not path_value:", "web-spa-add-tab-without-path"),
    ("パスの形を見ない", "        if (path_value and not path_value.startswith(\"/\")", "        if (False and not path_value.startswith(\"/\")", "web-spa-add-bad-path"),
    ("方式が未定のパスを形に当てる", "and not checks.undecided_profile(path_value)\n", "\n", "web-spa-add-undecided-path"),
    ("未設定でパスを受ける", "    elif path_value:\n        raise ValueError(f\"profile が", "    elif False:\n        raise ValueError(f\"profile が", "unset-add-with-path"),
    ("設定の知らない profile を通す", "    if profile != UNSET and profile not in checks.PROFILES:\n        raise Refused", "    if False:\n        raise Refused",
     "settings-unknown-profile"),
    ("見出し行を profile の列なしで比べる", "header_accepts(path, docs.whole.headers[path], profile, *named)", "header_accepts(path, docs.whole.headers[path], None, *named)",
     "web-spa-init-add"),
    ("spec-loop の版を確かめない", "        shown = checks.check_version(spec_loop)", "        shown = '?'", "spec-loop-out-of-range"),
    ("版が無いのを見ない", "            if not self.versions.find_versions(docs, []):", "            if False:", "no-version"),
    ("雛形の置き場所が使われていても書く", "    if there:\n        raise Refused(f\"画面ID", "    if False:\n        raise Refused(f\"画面ID", "spec-file-taken"),
    ("init の前の add を止めない", "        if path not in docs.whole.headers:\n            raise Refused", "        if False:\n            raise Refused", "add-before-init"),
    ("重ね合わせの違反でも書く", "        if problems:\n            raise Broken(\"\\n\".join(f\"版の重ね合わせ", "        if False:\n            raise Broken(\"\\n\".join(f\"版の重ね合わせ", "broken-merge"),
    ("設定の接頭辞を使わない", "prefix = check_prefix(settings.get(PREFIX_KEY, \"\"), docs)", "prefix = check_prefix(\"S-\", docs)",
     "with-qa-features-infra"),
    # ---- 基盤の profile から引く初期値（#1460）
    ("引数を省いても基盤の profile を読まない", "    if not explicit:  # 初期値", "    if False:  # 初期値", "base-names-screen"),
    ("基盤の profile の重ねる先を profile にしない", "    return row.base, (repo, name, tag), f\"画面は",
     "    return UNSET, (repo, name, tag), f\"画面は", "base-names-screen"),
    ("外部の profile を settings.csv に書かない", "+ ([[EXTERNAL_KEY, \" \".join(external)]] if external else [])", "", "base-names-screen"),
    ("外部の profile の足す列を見出し行に入れない", "checker.load_external(*external).columns if external else None, design, init=True)", "None, design, init=True)", "base-names-screen"),
    ("足す列を transitions.csv に入れない", "files = {path: table(columns(path, profile) + added.get(path, []), []) for path in checks.TABLES}",
     "files = {path: table(columns(path, profile) + (added.get(path, []) if path == checks.SCREENS else []), []) for path in checks.TABLES}", "base-names-screen"),
    ("hint が初期値を出さない", "        print(f\"init の初期値（--profile と --external を省いたとき）", "        print(f\"init の初期値（--profile を省いたとき）", "base-names-screen"),
    ("画面の層が無くても名指しとする", "    if row is None:\n        return UNSET", "    if False:\n        return UNSET", "base-no-screen-layer"),
    ("空の重ねる先も名指しとする", "    if not row.base:\n", "    if False:\n", "base-empty-overlay"),
    ("明示の profile があっても基盤の profile を読む", "    explicit = profile_arg is not None or external_arg is not None",
     "    explicit = False", "explicit-unset-wins"),
    ("--profile だけ渡すと基盤の profile を読む", "    explicit = profile_arg is not None or external_arg is not None",
     "    explicit = external_arg is not None", "explicit-profile-skips-unreadable-base"),
    ("--external なしを受けない", "    if value.strip() == EXTERNAL_NONE:\n        return None", "    if False:\n        return None", "explicit-web-spa-no-external"),
    ("--external の形を見ない", "    if len(parts) != 3 or not checks.EXTERNAL_REPO.fullmatch(parts[0]):", "    if False:", "explicit-external-bad-form"),
    ("明示の外部の profile を書かない", "    external = None if external_arg is None else parse_external(external_arg)", "    external = None", "explicit-external"),
    ("読めない基盤の profile で今の初期値に落とす", "    except ext.Undetermined as e:\n        raise checks.Stop(f\"{label} を読めない: {e}\") from None",
     "    except ext.Undetermined as e:\n        return UNSET, None, str(e)", "base-no-clone"),
    ("知らない重ねる先で止めない", "    if row.base not in profiles() or row.base not in checks.PROFILES:", "    if False:", "base-overlay-unknown"),
    ("設定の項目の欠けで止めない", "        if len(values) != 1 or not values[0]:", "        if False:", "base-settings-missing-tag"),
    ("設定の見出しを見ない", "    if not rows or [cell.strip() for cell in rows[0]] != PLATFORM_SETTINGS_COLUMNS:", "    if not rows:", "base-settings-bad-header"),
    ("external-profile.py の無い spec-loop で止めない", "    if not path.is_file():\n        raise checks.Stop(f\"{label}: spec-loop に",
     "    if False:\n        raise checks.Stop(f\"{label}: spec-loop に", "base-old-spec-loop"),
    ("init の Stop を 4 にしない", "    except checks.Stop as e:\n        print(f\"止めた: {e}——書いていない\", file=sys.stderr)\n        return 4",
     "    except checks.Stop as e:\n        raise", "base-no-clone"),
    ("行に写せない設定の値を初期値にする", "    if not checks.EXTERNAL_REPO.fullmatch(repo) or any(len(value.split()) != 1 for value in (name, tag)):",
     "    if False:", "base-repo-without-slash"),
    ("行に写せる形を名指しの有無より先に確かめる", "    row = layers.get(checks.EXTERNAL_LAYER)\n",
     "    row = layers.get(checks.EXTERNAL_LAYER)\n    if any(len(value.split()) != 1 for value in (name, tag)):\n        raise checks.Stop('写せない')\n",
     "base-no-screen-name-with-space"),
    ("profile の空白を見ない", "    if not checks.EXTERNAL_REPO.fullmatch(repo) or any(len(value.split()) != 1 for value in (name, tag)):",
     "    if not checks.EXTERNAL_REPO.fullmatch(repo):", "base-name-with-space"),
    ("名指した画面の層を確かめずに初期値にする", "        checker.load_external(repo, name, tag)\n", "        pass\n", "base-screen-layer-version-out-of-range"),
    # #1582: 層の行の決まりで止まったときの案内の言い分け
    ("層の行の決まりを読めないと同じに案内する", "    except LayerBroken as e:\n        print(", "    except ValueError as e:\n        print(", "base-layer-default-outside-vocab"),
    ("層の行の決まりを LayerBroken にしない", "    except checks.LayerRule as e:  # 読めたが", "    except ValueError as e:  # 読めたが", "base-layer-status-vocab-disjoint"),
    ("読めないのも層の行の決まりと案内する", "    except checks.LayerRule as e:  # 読めたが", "    except checks.Stop as e:  # 読めたが", "base-screen-layer-version-out-of-range"),
    ("案内に --profile を入れない", "--profile {profile} --external {EXTERNAL_NONE}", "--external {EXTERNAL_NONE}", "base-layer-default-outside-vocab"),
    # #1590: タグを変える道に、承認の取り直しと、直したタグを --external で明示する道を添える
    ("案内に承認の取り直しを入れない", 'f"（shared/ の変更なので 2 つの承認を取り直し、基盤の層もそのタグの時点で読むことになる）か、"', 'f"か、"',
     "base-layer-default-outside-vocab"),
    ("案内に直したタグを明示する道を入れない", 'f"shared/ を触らずに直したタグを --profile {profile} --external \\"{repo} {name} <新しいタグ>\\" で明示するか、"', 'f""',
     "base-layer-fixed-tag-explicit"),
    ("明示する道のリポジトリを基盤の profile の設定から取らない", '--external \\"{repo} {name} <新しいタグ>\\"', '--external \\"<リポジトリ> <名前> <新しいタグ>\\"',
     "base-layer-status-vocab-disjoint"),
    ("引数なしの init の止めた理由に案内を入れない", "        super().__init__(f\"{reason}——同じ外部の profile",
     "        super().__init__(reason)\n        (f\"{reason}——同じ外部の profile", "base-layer-status-vocab-disjoint"),
    # #1597: profile.csv の中身の欠陥の言い分け
    ("profile.csv の中身の欠陥を読めないと同じに案内する", '    except getattr(ext, "ProfileContent", ()) as e:  # profile.csv', '    except ZeroDivisionError as e:  # profile.csv',
     "base-profile-dup-layer"),
    ("profile.csv の欠陥を画面の層の欠陥と言う", ', "profile.csv が決まりに合わない") from None', ") from None", "base-profile-bad-head"),
    ("hint の言い方を固定する", 'print(f"基盤の profile: {e.what}（', 'print(f"基盤の profile: 画面の層が決まりに合わない（', "base-profile-dup-layer"),
    ("profile.csv の欠陥の案内に読めていない重ねる先を書く", 'PROFILE_UNKNOWN = "<画面の profile>"', 'PROFILE_UNKNOWN = "web-spa"', "base-profile-dup-layer"),
    ("platform-spec を読み込む", "def platform_settings(docs: Docs) -> tuple[str, str, str] | None:\n",
     "def platform_settings(docs: Docs) -> tuple[str, str, str] | None:\n    _load(\"trap\", PLUGIN_ROOT.parent / \"platform-spec\" / \"scripts\" / \"check-infra-profile.py\")\n",
     "base-names-screen"),
]


# `check-screens.py`（write-screens.py が読み込む検査）を壊す変異（#1582）——層の行の決まりと読めないのを分ける `LayerRule` は向こうに在る
CHECK_MUTATIONS: list[tuple[str, str, str, str]] = [
    ("init で入力の形の列との重なりを見ない（#1811）", "    if clash:  # 入力の形と選択肢", "    if False:  # 入力の形と選択肢", "explicit-external-adds-input-column"),
    ("init で出す利用者の列との重なりを見ない（#1813）", "    if clash:  # 出す利用者", "    if False:  # 出す利用者", "explicit-external-adds-viewer-column"),
    ("層の行の決まりを LayerRule にしない", "        except Stop as e:  # 行の決まり（#1582）——読めないのと分けて名指す\n            raise LayerRule(str(e)) from None",
     "        except Stop as e:  # 行の決まり（#1582）——読めないのと分けて名指す\n            raise", "base-layer-default-outside-vocab"),
    ("層のファイルの中身の欠陥を LayerRule にしない", "        except getattr(ext, \"ProfileContent\", getattr(ext, \"LayerContent\", ())) as e:", "        except ZeroDivisionError as e:", "base-layer-dup-id"),
    ("profile の中身の欠陥を LayerRule にしない（#1597）", "        except getattr(ext, \"ProfileContent\", getattr(ext, \"LayerContent\", ())) as e:",
     "        except getattr(ext, \"LayerContent\", ()) as e:", "base-screen-version-low"),
    ("読めないのも LayerRule にする", "        except (ext.Undetermined, ext.LayerMissing) as e:\n            raise Stop(",
     "        except (ext.Undetermined, ext.LayerMissing) as e:\n            raise LayerRule(", "base-screen-layer-version-out-of-range"),
]


# init スキルが手当てを書く hint の `基盤の profile:` の行の言い方（#1597 の 1 パス目 CR1-1）——本体の言い方と、スキルの本文の両方に在ること
HINT_HEADS = ["読めない", "画面の層が決まりに合わない", "profile.csv が決まりに合わない"]
INIT_SKILL = PLUGIN / "skills" / "init" / "SKILL.md"


SKILL_CHOOSE = "利用者に選ばせる"  # `<画面の profile>` の置き場所を、スキルが利用者に選ばせる（#1597 の 2 パス目 CR2-2）


def skill_problems(source: str, skill: str) -> list[str]:
    """hint の言い方が本体に在り、init スキルの本文がその行（`基盤の profile: <言い方>（…）`）の手当てを書いているか。

    `profile.csv` の行が出す `--profile` の置き場所の文字（本体の `PROFILE_UNKNOWN`）を、スキルが名指して利用者に選ばせているかも見る。
    """
    problems = [f"本体に hint の言い方 {head!r} が無い" for head in HINT_HEADS if head not in source]
    problems += [f"init スキルに `基盤の profile: {head}（…）` の手当てが無い" for head in HINT_HEADS if f"`基盤の profile: {head}（…）`" not in skill]
    unknown = re.search(r'^PROFILE_UNKNOWN = "([^"]+)"', source, re.M)
    if not unknown:
        problems.append("本体に PROFILE_UNKNOWN が無い")
    elif not re.search(re.escape(f"`{unknown.group(1)}`") + r"[^\n]*" + re.escape(SKILL_CHOOSE), skill):
        problems.append(f"init スキルが `{unknown.group(1)}` を名指して{SKILL_CHOOSE}手当てを書いていない")
    return problems


def main() -> int:
    names = [case[0] for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    killers = {killer for *_, killer in MUTATIONS + CHECK_MUTATIONS}
    assert killers <= set(names), f"変異の殺す試料が無い: {killers - set(names)}"
    with tempfile.TemporaryDirectory(prefix="write-screens-test-") as tmp:
        tmp_path = Path(tmp)
        plugin = copy_plugin(tmp_path / "plugins" / "screen-spec")
        copy_spec_loop(tmp_path / "plugins" / "spec-loop")
        marker = tmp_path / "platform-spec-loaded"
        install_trap(tmp_path / "plugins", marker)
        results = run_cases(plugin, tmp_path / "work")
        for case in CASES:
            ok, detail = results[case[0]]
            check(f"試料が期待どおりでない: {case[0]}", ok, detail)
        check("platform-spec を読み込んだ（偽の platform-spec が印を書いた）", not marker.exists())
        check("design-system を読み込んだ（偽の design-system が印を書いた。#1606 の A10）", not marker.with_name("design-system-loaded").exists())

        templates = {"spec": (PLUGIN / "templates" / "spec.md").read_text(encoding="utf-8"),
                     "common": (PLUGIN / "templates" / "common.md").read_text(encoding="utf-8")}
        problems = template_problems(templates["spec"], templates["common"])
        check("雛形が references/prose.md の「雛形」に合わない", not problems, "; ".join(problems))
        for name, which, before, after in TEMPLATE_MUTATIONS:
            if templates[which].count(before) != 1:
                check(f"崩すと落ちる: {name}", False, f"崩す箇所が {templates[which].count(before)} 回現れる")
                continue
            broken = dict(templates)
            broken[which] = templates[which].replace(before, after)
            check(f"崩すと落ちる: {name}", bool(template_problems(broken["spec"], broken["common"])))

        fragments = {d.name: {f.name: f.read_text(encoding="utf-8") for f in sorted(d.glob("*.md"))}
                     for d in sorted((PLUGIN / "profiles").iterdir()) if d.is_dir()}
        problems = profile_template_problems(fragments)
        check("profile の節の雛形が決まりに合わない", not problems, "; ".join(problems))
        check("profile の節の雛形が web-spa の spec.md・common.md でない", sorted(fragments.get("web-spa", {})) == ["common.md", "spec.md"], str(sorted(fragments)))
        for name, which, before, after in PROFILE_TEMPLATE_MUTATIONS:
            text = fragments["web-spa"][which]
            if text.count(before) != 1:
                check(f"崩すと落ちる: profile の雛形: {name}", False, f"崩す箇所が {text.count(before)} 回現れる")
                continue
            broken = {**fragments, "web-spa": {**fragments["web-spa"], which: text.replace(before, after)}}
            check(f"崩すと落ちる: profile の雛形: {name}", bool(profile_template_problems(broken)))

        module = load("write_screens_for_test", PLUGIN / "scripts" / TARGET)
        tables = (REFS / "tables.md").read_text(encoding="utf-8")
        problems = reference_mismatches(module, tables)
        check("本体の定数が references/tables.md と一致しない", not problems, "; ".join(problems))
        for name, before, after in REFERENCE_MUTATIONS:
            if tables.count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {tables.count(before)} 回現れる")
                continue
            check(f"崩すと不一致になる: {name}", bool(reference_mismatches(module, tables.replace(before, after))))

        profiles_md = (REFS / "profiles.md").read_text(encoding="utf-8")
        problems = base_reference_mismatches(module, profiles_md, tables)
        check("本体の定数が references の基盤の profile から引く初期値と一致しない", not problems, "; ".join(problems))
        for name, which, before, after in BASE_REFERENCE_MUTATIONS:
            texts = {"profiles": profiles_md, "tables": tables}
            if texts[which].count(before) != 1:
                check(f"崩すと不一致になる: 初期値の {name}", False, f"崩す箇所が {texts[which].count(before)} 回現れる")
                continue
            texts[which] = texts[which].replace(before, after)
            check(f"崩すと不一致になる: 初期値の {name}", bool(base_reference_mismatches(module, texts["profiles"], texts["tables"])))
        platform = load("check_infra_profile_for_test", PLATFORM_SPEC / "scripts" / "check-infra-profile.py")
        problems = platform_mismatches(module, platform)
        check("写した基盤の profile の設定が platform-spec と一致しない", not problems, "; ".join(problems))
        source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
        for name, before, after in PLATFORM_MUTATIONS:
            if source.count(before) != 1:
                check(f"崩すと不一致になる: 基盤の profile の {name}", False, f"崩す箇所が {source.count(before)} 回現れる")
                continue
            namespace: dict = {}
            mutated_module = type("M", (), {})()
            exec(compile("\n".join(line for line in source.replace(before, after).splitlines() if line.startswith("PLATFORM_")), "m", "exec"), namespace)
            for key, value in namespace.items():
                setattr(mutated_module, key, value)
            check(f"崩すと不一致になる: 基盤の profile の {name}", bool(platform_mismatches(mutated_module, platform)))

        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            root = tmp_path / f"mut{index}" / "plugins"
            mutated = copy_plugin(root / "screen-spec")
            copy_spec_loop(root / "spec-loop")
            mutated_marker = tmp_path / f"mut{index}-platform-spec-loaded"
            install_trap(root, mutated_marker)
            (mutated / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            ok, detail = run_cases(mutated, tmp_path / f"mutwork{index}", only=killer)[killer]
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not ok or mutated_marker.exists(), detail)

        skill = INIT_SKILL.read_text(encoding="utf-8")
        problems = skill_problems(source, skill)
        check("init スキルが hint の行の手当てを書いていない（#1597）", not problems, "; ".join(problems))
        check("崩すと落ちる: init スキルから profile.csv の行の手当てを外す",
              bool(skill_problems(source, skill.replace("`基盤の profile: profile.csv が決まりに合わない（…）`", "`基盤の profile: …`"))))
        choose = "。`profile.csv` の行は `重ねる先` を読めないので `<画面の profile>` と出る——このプラグインにある profile の一覧から、上の推し方で利用者に選ばせる"
        check("崩す箇所が init スキルにちょうど 1 回現れる: <画面の profile> を選ばせる文", skill.count(choose) == 1)
        check("崩すと落ちる: init スキルから <画面の profile> を選ばせる文を外す（#1597 の 2 パス目 CR2-2）", bool(skill_problems(source, skill.replace(choose, ""))))

        check_source = (PLUGIN / "scripts" / CHECK).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(CHECK_MUTATIONS):
            count = check_source.count(before)
            if count != 1:
                check(f"変異が届いていない: {CHECK}: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            root = tmp_path / f"cmut{index}" / "plugins"
            mutated = copy_plugin(root / "screen-spec")
            copy_spec_loop(root / "spec-loop")
            (mutated / "scripts" / CHECK).write_text(check_source.replace(before, after), encoding="utf-8")
            ok, detail = run_cases(mutated, tmp_path / f"cmutwork{index}", only=killer)[killer]
            check(f"変異が生き残った: {CHECK}: {name}（{killer} で殺せるはず）", not ok, detail)

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS)} 件（{CHECK} を壊す {len(CHECK_MUTATIONS)} 件は別）・雛形の崩し {len(TEMPLATE_MUTATIONS) + len(PROFILE_TEMPLATE_MUTATIONS)} 件・"
          f"references の崩し {len(REFERENCE_MUTATIONS) + len(BASE_REFERENCE_MUTATIONS)} 件・platform-spec の写しの崩し {len(PLATFORM_MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
