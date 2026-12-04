#!/usr/bin/env python3
"""`check-screens.py`（screen-spec の画面・項目・遷移の表と散文の仕様書の検査。#1092）の回帰テスト。

    python3 scripts/test-check-screens.py

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/`）。spec-loop のスクリプトを読み込むので、
一時ディレクトリに `plugins/screen-spec/`（本体）と `plugins/spec-loop/`（本物の spec-loop の `.claude-plugin/` と `scripts/` の写し）を並べて走らせる。

見るもの:

1. **#1092 の受入基準の陽性対照**——1 つずつ崩した正本で検査が非 0 で止まる: 表に無い画面を指す遷移・入口から辿れない画面・遷移の無いボタン・
   Q&A 表に無い根拠の番号・N/A の理由が無い節・`features.csv` に無い機能と `roles.csv` に無い操作・表に残った `未定`（`⚠️` だけは警告）・
   対応の範囲の外の spec-loop の版（起動のときに 4 で止まる）。
2. **陰性対照**——正しく書いた小さな例（v1 だけ・v2 で行を足した例・タブ・内部の Q&A）で 0。
3. **検査が Q&A の番号を振らない**——どの試料でも、実行の前後で正本のファイルのバイトが変わらず、出力の Q&A の番号はどれも正本に書いてある。
4. **ほかの検査**（表どうし・形・散文・重ね合わせ・spec-loop の見つけ方・引数と読めない入力の 2・`-OO`）。
5. **本体の定数が `plugins/screen-spec/references/` の原本と一致する**（写しのずれ。崩すと落ちることも見る）。
   profile の定数は `references/profiles.md` と、profile の名前は `profiles/` のディレクトリと突き合わせ、各項目を誰が決めるかが書いてあることも見る（#1094）。
7. **#1094 の受入基準**——profile が `web-spa` で `## 実現方式: web-spa` の節が無い仕様書を止める（1）・profile が `未設定` なら profile の節と列を求めない（0）・
   方式が未定で `N/A。実現方式が未定` と書いた節（とセル）を通す（0。未決定にも起票の候補にもしない）。profile の列と節のほかの検査も当てる。
8. **#1606 のデザインシステム**——一時の git リポジトリの索引（層 `部品`）を名指した案件で 0、語彙の外の部品で 1（`ID` と `名前` で通る陽性対照つき）、
   読めないとき 4・設定の行の形・タグの警告・見出し行の `部品`。定数は `references/design-system.md` と design-system の `build-outputs.py` の `LAYERS` と突き合わせる（崩す陽性対照つき）。
9. **#1612 の UI プロファイルとの組み合わせ**——一時の git リポジトリ（org/guide）に UI プロファイル（層 `画面` と任意の層 `デザインシステム`・`部品の対応`。タグ v1）と
   デザインシステム（層 `部品`・`パターン`。`release-v1`〜）を置き、範囲の中で 0・範囲の外とリポジトリ・名前・タグの形の違いで 4（範囲の中にする陽性対照つき）、
   部品の対応の照合と形、パターンが利用者の部分の既定の答えになること（パターンの層の無い試料で外部の profile の答えが出る陽性対照つき）、どちらかが名指さなければ今までと同じ。
   範囲の判定は `test_range_property_A1`（標準ライブラリの `random`。seed を出力に出す。境界と小さい値（下限 1〜6）を必ず含め、期待は直接の比較で作る。性質を破る変異で落ちる陽性対照つき）。
   定数は `references/design-system.md` の「UI プロファイルとの組み合わせ」と、パターンの層の後ろの列は design-system の `build-outputs.py` の `LAYERS` と突き合わせる（崩す陽性対照つき）。
6. **リポジトリの外で単体で動く**——プラグインを一時ディレクトリに写し、`python3 -I` で走らせる。プラグインのキャッシュの形
   （`installed_plugins.json` が名指しする spec-loop）も一時の設定のディレクトリに作って当てる。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP` を外す
（試料が名指すときだけ一時ディレクトリの値を渡す）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**名指しした試料が期待どおりでなくなること**を確かめる。
変異ごとに、**壊す箇所が本体にちょうど 1 回現れること**を先に確かめる。
"""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "screen-spec"
SPEC_LOOP = REAL_REPO / "plugins" / "spec-loop"
TARGET = "check-screens.py"
REFS = PLUGIN / "references"

S = "v1/requirements/screens/data/screens.csv"
I = "v1/requirements/screens/data/screen-items.csv"
T = "v1/requirements/screens/data/transitions.csv"
QA = "v1/shared/qa.csv"
QA_DEV = "v1/spec/qa-dev.csv"
FEATURES = "v1/requirements/features.csv"
ROLES = "v1/requirements/roles.csv"
LIST_MD = "v1/requirements/screens/order-list.md"
NEW_MD = "v1/requirements/screens/order-new.md"

QA_HEAD = "No,起票元,質問,選択肢,推奨,推奨の理由,回答,反映先,状態,費用への影響\n"
S_HEAD = "画面ID,画面名,種別,親画面,主たる利用者,ステータス,参考資料,目的と背景,できること,機能,帳票,仕様書,根拠\n"
I_HEAD = "番号,画面ID,まとまり,並び順,項目名,種類,中身,例,必須,入力チェック,エラーメッセージ,並び替え,絞り込み,根拠\n"
T_HEAD = "番号,遷移元,きっかけ,操作,条件,遷移先,結果,根拠\n"

S1 = "S-001,受注一覧,top,,担当者,記入中,,受注を探す,一覧と絞り込み,F-001,,order-list.md,Q-R-002\n"
S2 = "S-002,受注登録,form,,担当者,記入中,,受注を入れる,入力,F-002,,order-new.md,F-002\n"
I1 = "I-001,S-001,一覧,1,受注日,一覧の列,受注した日,2026/11/16,,,,はい,いいえ,Q-R-002\n"
I2 = "I-002,S-001,操作,2,新規,ボタン,,,,,,,,F-002\n"
I3 = "I-003,S-002,入力,1,顧客名,入力,顧客の名前,山田,はい,30 文字まで,30 文字までで入れてください,,,F-002\n"
I4 = "I-004,S-002,操作,2,保存,ボタン,,,,,,,,F-002\n"
T1 = "T-001,S-001,I-002,受注の登録,,S-002,,F-002\n"
T2 = "T-002,S-002,I-004,受注の登録,入力チェックが通ったとき,S-001,保存した,F-002\n"

SECTIONS = [("1. 基本情報", True), ("2. 画面概要", True), ("3. レイアウト", True), ("4. データ表示", True),
            ("5. 操作とアクション", True), ("6. 入力とバリデーション", True), ("7. 状態", False),
            ("8. 権限とデータの見える範囲", True), ("9. 他システム連携", False), ("10. 同時編集", False),
            ("11. 表示ルール", False), ("12. 一覧・表の能力", True), ("13. 画面遷移", True), ("未決の論点", False)]
MARK = "<!-- screen-spec: 表 -->"


def doc(key: str, name: str, bodies: dict[str, str] | None = None, order: list[str] | None = None, title: str | None = None) -> str:
    bodies = bodies or {}
    out = [title if title is not None else f"# {key} {name}", ""]
    for heading, tabled in SECTIONS if order is None else [(h, dict(SECTIONS)[h]) for h in order]:
        out += [f"## {heading}", "", bodies.get(heading, MARK if tabled else "N/A。この画面には無い"), ""]
    return "\n".join(out)


def qa_row(number: str, source: str, answer: str, target: str, state: str) -> str:
    return f"{number},{source},質問 {number},A: はい / B: いいえ,A,理由,{answer},{target},{state},\n"


def base() -> dict[str, object]:
    return {
        QA: QA_HEAD + qa_row("Q-R-001", "要求確定", "A（業務部が確認）", "requirements/screens/data/screen-items.csv", "反映済み")
        + qa_row("Q-R-002", "要求確定", "未回答", "—", "確認中")
        + qa_row("Q-R-003", "要求確定", "B（業務部 2026-11-10）", "—", "確認中"),
        QA_DEV: QA_HEAD + qa_row("D-S-001", "仕様レビュー", "未回答", "—", "確認中"),
        FEATURES: "id,名前,種類,関係\nF-001,受注一覧,画面,\nF-002,受注登録,画面,\n",
        ROLES: "操作,管理者,担当者\n受注の登録,可,可\n",
        S: S_HEAD + S1 + S2,
        I: I_HEAD + I1 + I2 + I3 + I4,
        T: T_HEAD + T1 + T2,
        LIST_MD: doc("S-001", "受注一覧"),
        NEW_MD: doc("S-002", "受注登録"),
    }


def good(**changes) -> dict[str, object]:
    files = base()
    for key, value in changes.items():
        path = {"S": S, "I": I, "T": T, "QA": QA, "FEATURES": FEATURES, "ROLES": ROLES, "LIST_MD": LIST_MD, "NEW_MD": NEW_MD}[key]
        if value is None:
            files.pop(path)
        else:
            files[path] = value
    return files


def with_files(files: dict[str, object], **extra: object) -> dict[str, object]:
    merged = dict(files)
    merged.update(extra)
    return merged


# ---- profile（#1094）
SETTINGS_CSV = "v1/requirements/screens/settings.csv"
COMMON_MD = "v1/requirements/screens/common.md"
WEB_SPA = "項目,値\n画面IDの接頭辞,S-\nprofile,web-spa\n"
UNSET_SETTINGS = "項目,値\n画面IDの接頭辞,S-\nprofile,未設定\n"
SUBSECTIONS = ["ディープリンク・別タブ", "戻る・進む・再読み込み", "ダイアログの実体", "一覧の送り方", "ファイル出力・印刷", "認証と権限の外れ"]
COMMON_SUBSECTIONS = ["アプリの外枠", "対象デバイスと画面幅"]
UNDECIDED = "N/A。実現方式が未定"
SW_HEAD = S_HEAD.replace(",根拠\n", ",根拠,パス\n")
TW_HEAD = T_HEAD.replace(",根拠\n", ",根拠,種類\n")


def subsections(names: list[str], bodies: dict[str, str] | None = None) -> str:
    bodies = bodies or {}
    return "\n".join(f"### {name}\n\n{bodies.get(name, 'N/A。この画面には無い')}\n" for name in names)


def profile_section(body: str | None = None) -> str:
    return "\n## 実現方式: web-spa\n\n" + (subsections(SUBSECTIONS) if body is None else body) + "\n"


def web_spa(**changes) -> dict[str, object]:
    """profile web-spa の正しい正本（列・仕様書の末尾の節・共通仕様の節）。"""
    files = base()
    files[SETTINGS_CSV] = WEB_SPA
    files[S] = SW_HEAD + S1.replace("\n", ",/orders\n") + S2.replace("\n", ",/orders/new\n")
    files[T] = TW_HEAD + T1.replace("\n", ",\n") + T2.replace("\n", ",同じタブ\n")
    files[LIST_MD] = doc("S-001", "受注一覧") + profile_section()
    files[NEW_MD] = doc("S-002", "受注登録") + profile_section()
    files[COMMON_MD] = "# 共通仕様\n\n## 用語\n\n" + profile_section(subsections(COMMON_SUBSECTIONS))
    for key, value in changes.items():
        path = {"S": S, "T": T, "LIST_MD": LIST_MD, "NEW_MD": NEW_MD, "COMMON": COMMON_MD, "SETTINGS": SETTINGS_CSV}[key]
        if value is None:
            files.pop(path)
        else:
            files[path] = value
    return files


WS1 = S1.replace("\n", ",/orders\n")
WS2 = S2.replace("\n", ",/orders/new\n")
WT1 = T1.replace("\n", ",\n")
WT2 = T2.replace("\n", ",同じタブ\n")

V2_S = "v2/requirements/screens/data/screens.csv"
V2_I = "v2/requirements/screens/data/screen-items.csv"
V2_T = "v2/requirements/screens/data/transitions.csv"
V2_REMOVED = "v2/removed.csv"
V3_T = "v3/requirements/screens/data/transitions.csv"
SETTING_MD = "v2/requirements/screens/setting.md"

# (名前, 正本のファイル, spec-loop の渡し方, 追加の引数, 終了コード, 出力に在る文字列, 出力に無い文字列)
# spec-loop の渡し方: None（隣の spec-loop）／ ("version", "<版>")・("name", "<名前>")（写しを --spec-loop で渡す）／
# ("env-name", "<名前>")（写しを環境変数で渡す）／ ("alone",)（隣に spec-loop を置かない）／ ("cache", "<版>")（プラグインのキャッシュの形）
CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- 陰性対照（U9）
    ("good", base(), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "違反:"),
    ("good-v2-adds-screen", with_files(
        base(),
        **{V2_S: S_HEAD + "S-003,設定,setting,,管理者,下書き,,設定を変える,既定の値を変える,,,setting.md,F-001\n",
           V2_I: I_HEAD + "I-005,S-001,操作,3,設定,ボタン,,,,,,,,F-001\n",
           V2_T: T_HEAD + "T-003,S-001,I-005,,,S-003,,F-001\n",
           SETTING_MD: doc("S-003", "設定")}), None, [], 0, "違反 0 件", "違反:"),
    ("good-tab-reached-by-parent", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の明細,tab,S-002,担当者,記入中,,明細を見る,明細の一覧,F-002,,order-tab.md,F-002\n"),
        **{"v1/requirements/screens/order-tab.md": doc("S-003", "受注の明細")}), None, [], 0, "違反 0 件", "辿れない"),
    ("good-internal-qa", good(S=S_HEAD + S1 + S2.replace(",F-002\n", ",F-002、D-S-001\n")), None, [], 0, "違反 0 件", "違反:"),
    ("no-tables", {QA: QA_HEAD}, None, [], 0, "画面の表が無い", "違反:"),
    ("heading-in-fence", good(LIST_MD=doc("S-001", "受注一覧", {"9. 他システム連携": "N/A。無い\n\n```text\n## 10. 同時編集\n```"})),
     None, [], 0, "違反 0 件", "2 つある"),
    ("upto-ignores-later", with_files(base(), **{V2_T: T_HEAD + "T-009,S-001,I-002,,,S-999,,F-002\n"}), None, ["--upto", "1"], 0, "違反 0 件", "S-999"),
    # ---- U1 表に無い画面を指す遷移・項目
    ("transition-to-missing", good(T=T_HEAD + T1 + T2 + "T-003,S-001,I-002,,,S-999,,F-002\n"), None, [], 1, "T-003 遷移先: S-999 が画面の表に無い", ""),
    ("transition-from-missing", good(T=T_HEAD + T1 + T2 + "T-003,S-998,I-002,,,S-001,,F-002\n"), None, [], 1, "T-003 遷移元: S-998 が画面の表に無い", ""),
    ("item-on-missing-screen", good(I=I_HEAD + I1 + I2 + I3 + I4 + "I-005,S-999,表示,1,備考,表示,備考,,,,,,,F-002\n"), None, [], 1,
     "I-005 画面ID: S-999 が画面の表に無い", ""),
    ("later-version-points-to-removed-screen", with_files(
        base(),
        **{V2_REMOVED: "種類,対象,理由\n画面,S-002,使わなくなった\n", V2_T: T_HEAD,
           "v2/requirements/screens/data/screens.csv": S_HEAD, V2_I: I_HEAD + "I-006,S-001,操作,3,削除,ボタン,,,,,,,,F-001\n",
           V3_T: T_HEAD + "T-010,S-001,I-006,,,S-002,,F-001\n"}), None, [], 1, "T-010 遷移先: S-002 が画面の表に無い", ""),
    # ---- U2 入口から辿れない画面
    ("unreachable-screen", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の詳細,detail,,担当者,記入中,,詳しく見る,詳細,F-001,,order-detail.md,F-001\n"),
        **{"v1/requirements/screens/order-detail.md": doc("S-003", "受注の詳細")}), None, [], 1, "S-003: 入口の画面から遷移で辿れない", ""),
    ("no-entry", good(S=S_HEAD + S1.replace(",top,", ",list,") + S2), None, [], 1, "入口の画面（種別 top）が無い", ""),
    ("dialog-needs-transition", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,確認,dialog,S-002,担当者,記入中,,確かめる,確認,F-002,,order-confirm.md,F-002\n"),
        **{"v1/requirements/screens/order-confirm.md": doc("S-003", "確認")}), None, [], 1, "S-003: 入口の画面から遷移で辿れない", ""),
    # ---- U3 遷移の無いボタン
    ("button-without-transition", good(I=I_HEAD + I1 + I2 + I3 + I4 + "I-005,S-002,操作,3,取消,ボタン,,,,,,,,F-002\n"), None, [], 1,
     "I-005: ボタン '取消' を きっかけ にする遷移が無い", ""),
    ("trigger-on-other-screen", good(T=T_HEAD + T1.replace(",I-002,", ",I-004,") + T2), None, [], 1,
     "T-001 きっかけ: 項目 I-004 は遷移元 S-001 の項目でない", ""),
    ("trigger-missing-item", good(T=T_HEAD + T1 + T2 + "T-003,S-001,I-099,,,S-002,,F-002\n"), None, [], 1, "T-003 きっかけ: I-099 が項目の表に無い", ""),
    # ---- U4 Q&A 表に無い根拠の番号
    ("qa-missing", good(S=S_HEAD + S1.replace(",Q-R-002\n", ",Q-R-099\n") + S2), None, [], 1, "Q&A Q-R-099 が Q&A 表に無い", ""),
    ("qa-missing-in-prose", good(LIST_MD=doc("S-001", "受注一覧", {"7. 状態": "空のときは何も出さない（Q-R-098）"})), None, [], 1,
     "order-list.md:", ""),
    ("qa-missing-internal", good(S=S_HEAD + S1 + S2.replace(",F-002\n", ",D-S-009\n")), None, [], 1, "Q&A D-S-009 が Q&A 表に無い", ""),
    ("qa-removed-warns", with_files(base(), **{V2_REMOVED: "種類,対象,理由\nQ&A,Q-R-002,取り下げた\n",
                                               V2_S: S_HEAD + S2.replace(",F-002\n", ",Q-R-002\n")}), None, [], 0,
     "removed.csv で消した Q&A Q-R-002 を指す（反映を確かめる）", "違反:"),
    ("qa-answered-warns", good(S=S_HEAD + S1 + S2.replace(",F-002\n", ",Q-R-003\n")), None, [], 0,
     "Q&A Q-R-003 は回答がある（反映を確かめる）", "違反:"),
    ("qa-reflected-warns", good(S=S_HEAD + S1 + S2.replace(",F-002\n", ",Q-R-001\n")), None, [], 0,
     "Q&A Q-R-001 は回答がある（反映を確かめる）", "違反:"),
    ("feature-number-in-basis-missing", good(T=T_HEAD + T1 + T2.replace(",F-002\n", ",F-009\n")), None, [], 1,
     "根拠: 機能 F-009 が requirements/features.csv に無い", ""),
    # ---- U5 散文
    ("prose-empty-section", good(LIST_MD=doc("S-001", "受注一覧", {"7. 状態": ""})), None, [], 1, "節 ## 7. 状態 が空", ""),
    ("prose-na-without-reason", good(LIST_MD=doc("S-001", "受注一覧", {"9. 他システム連携": "N/A。"})), None, [], 1,
     "節 ## 9. 他システム連携 が N/A だけで理由が無い", ""),
    ("prose-mark-in-prose-section", good(LIST_MD=doc("S-001", "受注一覧", {"10. 同時編集": MARK})), None, [], 1, "節 ## 10. 同時編集 が空", ""),
    ("prose-comment-only", good(LIST_MD=doc("S-001", "受注一覧", {"11. 表示ルール": "<!-- あとで -->"})), None, [], 1, "節 ## 11. 表示ルール が空", ""),
    ("prose-missing-section", good(LIST_MD=doc("S-001", "受注一覧", order=[h for h, _ in SECTIONS if h != "9. 他システム連携"])), None, [], 1,
     "節 ## 9. 他システム連携 が無い", ""),
    ("prose-order", good(LIST_MD=doc("S-001", "受注一覧", order=[h for h, _ in SECTIONS[:6]] + ["8. 権限とデータの見える範囲", "7. 状態"]
                                     + [h for h, _ in SECTIONS[8:]])), None, [], 1, "節の順が決まり", ""),
    ("prose-duplicate-section", good(LIST_MD=doc("S-001", "受注一覧") + "\n## 7. 状態\n\n二度目\n"), None, [], 1, "節 ## 7. 状態 が 2 つある", ""),
    ("prose-title-without-id", good(LIST_MD=doc("S-001", "受注一覧", title="# 受注一覧")), None, [], 1, "最初の # の見出しに画面ID S-001", ""),
    ("prose-file-missing", good(NEW_MD=None), None, [], 1, "仕様書: requirements/screens/order-new.md が無い", ""),
    ("prose-orphan", with_files(base(), **{"v1/requirements/screens/old.md": doc("S-009", "古い")}), None, [], 1,
     "requirements/screens/old.md: どの画面の 仕様書 からも指されていない", ""),
    ("prose-common-not-orphan", with_files(base(), **{"v1/requirements/screens/common.md": "# 共通仕様\n\n日付は YYYY/MM/DD（Q-R-001）\n"}), None, [], 0,
     "違反 0 件", "common.md: どの画面"),
    ("prose-common-missing-qa", with_files(base(), **{"v1/requirements/screens/common.md": "# 共通仕様\n\n日付（Q-R-097）\n"}), None, [], 1,
     "common.md:3: Q&A Q-R-097 が Q&A 表に無い", ""),
    ("doc-shared", good(S=S_HEAD + S1 + S2.replace("order-new.md", "order-list.md"), NEW_MD=None), None, [], 1,
     "仕様書: order-list.md を画面 S-001 も指している", ""),
    ("doc-not-plain-name", good(S=S_HEAD + S1 + S2.replace("order-new.md", "sub/order-new.md")), None, [], 1, "の直下の <slug>.md でない", ""),
    # ---- U6 成果物の表
    ("feature-missing", good(S=S_HEAD + S1.replace(",F-001,", ",F-001、F-009,") + S2), None, [], 1,
     "S-001 機能: 機能 F-009 が requirements/features.csv に無い", ""),
    ("features-absent", good(FEATURES=None), None, [], 1, "機能 F-001 を指すが requirements/features.csv が無い", ""),
    ("role-missing", good(T=T_HEAD + T1.replace(",受注の登録,", ",受注の削除,") + T2), None, [], 1,
     "T-001 操作: 操作 受注の削除 が requirements/roles.csv に無い", ""),
    ("roles-absent", good(ROLES=None), None, [], 1, "操作 受注の登録 を指すが requirements/roles.csv が無い", ""),
    ("report-missing", good(S=S_HEAD + S1 + S2.replace(",F-002,,", ",F-002,RP-001,")), None, [], 1,
     "帳票 RP-001 を指すが requirements/reports.csv が無い", ""),
    ("report-present", with_files(good(S=S_HEAD + S1 + S2.replace(",F-002,,", ",F-002,RP-001,")),
                                  **{"v1/requirements/reports.csv": "id,帳票名,順番,項目,意味,書式\nRP-001,受注票,1,受注日,受注した日,\n"}),
     None, [], 0, "違反 0 件", "違反:"),
    # ---- U7 未決定の印
    ("marker-in-table", good(S=S_HEAD + S1.replace(",受注を探す,", ",未定（Q-R-002）,") + S2), None, [], 3,
     "未決定: requirements/screens/data/screens.csv S-001 目的と背景: 未決定の印 '未定'", "起票の候補:"),
    ("marker-without-number", good(S=S_HEAD + S1.replace(",受注を探す,", ",未定,") + S2), None, [], 3,
     "起票の候補: requirements/screens/data/screens.csv S-001 目的と背景: 未定", ""),
    ("marker-fullwidth", good(S=S_HEAD + S1.replace(",受注を探す,", ",ＴＢＤ（Q-R-002）,") + S2), None, [], 3, "未決定の印 'TBD'", ""),
    ("warning-sign-only", good(S=S_HEAD + S1.replace(",受注を探す,", ",⚠️ 受注を探す,") + S2), None, [], 0,
     "警告: requirements/screens/data/screens.csv S-001 目的と背景: ⚠️ だけで未決定の印が無い", "違反:"),
    ("marker-in-prose", good(LIST_MD=doc("S-001", "受注一覧", {"7. 状態": "空のときの表示は TODO"})), None, [], 3,
     "起票の候補: requirements/screens/order-list.md:", ""),
    ("marker-skips-reference", good(T=T_HEAD + T1 + T2.replace(",S-001,保存した,", ",未定（Q-R-002）,保存した,")), None, [], 3,
     "未決定: requirements/screens/data/transitions.csv T-002 遷移先", "違反:"),
    ("marker-and-violation", good(S=S_HEAD + S1.replace(",受注を探す,", ",未定（Q-R-002）,") + S2,
                                  T=T_HEAD + T1 + T2 + "T-003,S-001,I-002,,,S-999,,F-002\n"), None, [], 1, "未決定: ", ""),
    ("marker-cell-bad-qa", good(S=S_HEAD + S1 + S2.replace(",F-002\n", ",未定（Q-R-999）\n")), None, [], 1,
     "S-002 根拠: Q&A Q-R-999 が Q&A 表に無い", ""),
    ("marker-on-reach-target", good(T=T_HEAD + T1.replace(",S-002,,", ",未定（Q-R-002）,,") + T2), None, [], 3,
     "S-002: 入口の画面から遷移で辿れないかもしれない", "違反:"),
    ("marker-on-reach-source", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の詳細,detail,,担当者,記入中,,詳しく見る,詳細,F-001,,order-detail.md,F-001\n",
             T=T_HEAD + T1 + T2 + "T-003,未定（Q-R-002）,I-002,,,S-003,,F-001\n"),
        **{"v1/requirements/screens/order-detail.md": doc("S-003", "受注の詳細")}), None, [], 3, "S-003: 入口の画面から遷移で辿れないかもしれない", "違反:"),
    ("marker-on-trigger", good(T=T_HEAD + T1.replace(",I-002,", ",未定（Q-R-002）,") + T2), None, [], 3,
     "ボタン '新規' を きっかけ にする遷移が無いかもしれない（きっかけが未決定", "違反:"),
    ("marker-on-entry-kind", good(S=S_HEAD + S1.replace(",top,", ",未定（Q-R-002）,") + S2), None, [], 3,
     "入口の画面（種別 top）が無いかもしれない（種別が未決定", "違反:"),
    ("marker-on-tab-parent", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の明細,tab,未定（Q-R-002）,担当者,記入中,,明細を見る,明細の一覧,F-002,,order-tab.md,F-002\n"),
        **{"v1/requirements/screens/order-tab.md": doc("S-003", "受注の明細")}), None, [], 3, "S-003: 入口の画面から遷移で辿れないかもしれない", "違反:"),
    ("prose-heading-in-comment", good(LIST_MD=doc("S-001", "受注一覧", order=[h for h, _ in SECTIONS if h != "9. 他システム連携"])
                                      + "\n<!--\n## 9. 他システム連携\n\nあとで\n-->\n"), None, [], 1, "節 ## 9. 他システム連携 が無い", ""),
    ("prose-subheading-only", good(LIST_MD=doc("S-001", "受注一覧", {"7. 状態": "### 補足"})), None, [], 1, "節 ## 7. 状態 が空", ""),
    ("prose-na-lowercase", good(LIST_MD=doc("S-001", "受注一覧", {"9. 他システム連携": "n/a"})), None, [], 1, "が N/A だけで理由が無い", ""),
    ("prose-na-decorated", good(LIST_MD=doc("S-001", "受注一覧", {"9. 他システム連携": "N/A -"})), None, [], 1, "が N/A だけで理由が無い", ""),
    ("reach-list-with-undecided-parent", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の詳細,list,未定（Q-R-002）,担当者,記入中,,詳しく見る,詳細,F-001,,order-detail.md,F-001\n"),
        **{"v1/requirements/screens/order-detail.md": doc("S-003", "受注の詳細")}), None, [], 1, "S-003: 入口の画面から遷移で辿れない\n", ""),
    ("reach-own-undecided-target", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の詳細,detail,,担当者,記入中,,詳しく見る,詳細,F-001,,order-detail.md,F-001\n",
             I=I_HEAD + I1 + I2 + I3 + I4 + "I-005,S-003,操作,1,戻る,ボタン,,,,,,,,F-001\n",
             T=T_HEAD + T1 + T2 + "T-003,S-003,I-005,,,未定（Q-R-002）,,F-001\n"),
        **{"v1/requirements/screens/order-detail.md": doc("S-003", "受注の詳細")}), None, [], 1, "S-003: 入口の画面から遷移で辿れない\n", ""),
    ("reach-undecided-propagates", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,受注の詳細,未定（Q-R-002）,,担当者,記入中,,詳しく見る,詳細,F-001,,order-detail.md,F-001\n"
             + "S-004,受注の履歴,list,,担当者,記入中,,履歴を見る,履歴,F-001,,order-history.md,F-001\n",
             I=I_HEAD + I1 + I2 + I3 + I4 + "I-005,S-003,操作,1,履歴,ボタン,,,,,,,,F-001\n",
             T=T_HEAD + T1 + T2 + "T-003,S-003,I-005,,,S-004,,F-001\n"),
        **{"v1/requirements/screens/order-detail.md": doc("S-003", "受注の詳細"),
           "v1/requirements/screens/order-history.md": doc("S-004", "受注の履歴")}), None, [], 3,
     "S-004: 入口の画面から遷移で辿れないかもしれない", "違反:"),
    ("button-more-than-undecided-triggers", good(
        I=I_HEAD + I1 + I2 + I3 + I4 + "I-020,S-001,操作,3,印刷,ボタン,,,,,,,,F-001\nI-021,S-001,操作,4,削除,ボタン,,,,,,,,F-001\n",
        T=T_HEAD + T1 + T2 + "T-020,S-001,未定（Q-R-002）,,,S-001,,F-001\n"), None, [], 1, "少なくとも 1 個は遷移が無い", ""),
    ("button-undecided-screen", good(I=I_HEAD + I1 + I2 + I3 + I4.replace(",S-002,", ",未定（Q-R-002）,"),
                                     T=T_HEAD + T1 + T2.replace(",I-004,", ",未定（Q-R-002）,")), None, [], 3,
     "ボタン '保存' を きっかけ にする遷移が無いかもしれない", "違反:"),
    ("parent-missing-undecided-kind", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,明細,未定（Q-R-002）,S-999,担当者,記入中,,明細を見る,明細,F-002,,order-tab.md,F-002\n"),
        **{"v1/requirements/screens/order-tab.md": doc("S-003", "明細")}), None, [], 1, "親画面: S-999 が画面の表に無い", ""),
    ("prose-na-emphasis", good(LIST_MD=doc("S-001", "受注一覧", {"9. 他システム連携": "**N/A**"})), None, [], 1, "が N/A だけで理由が無い", ""),
    ("prose-na-list-mark", good(LIST_MD=doc("S-001", "受注一覧", {"9. 他システム連携": "- N/A"})), None, [], 1, "が N/A だけで理由が無い", ""),
    ("prose-comment-open-in-fence", good(LIST_MD=doc("S-001", "受注一覧", {"3. レイアウト": MARK + "\n\n```html\n<!-- 例: ここに部品\n```",
                                                                         "11. 表示ルール": "日付は YYYY/MM/DD <!-- メモ -->"})),
     None, [], 0, "違反 0 件", "違反:"),
    ("prose-indented-heading", good(LIST_MD=doc("S-001", "受注一覧").replace("\n## 7. 状態\n", "\n  ## 7. 状態\n")), None, [], 0, "違反 0 件", "違反:"),
    # ---- U8 spec-loop の版
    ("spec-loop-too-old", base(), ("version", "0.92.9"), [], 4, "spec-loop の版 0.92.9", "違反"),
    ("spec-loop-too-new", base(), ("version", "1.0.0"), [], 4, "対応の範囲の外", "違反"),
    ("spec-loop-in-range-named", base(), ("version", "0.99.0"), [], 0, "spec-loop 0.99.0", "違反:"),
    ("spec-loop-version-unreadable", base(), ("version", "0.93"), [], 4, "spec-loop の版が読めない", ""),
    ("spec-loop-named-not-spec-loop", base(), ("name", "other"), [], 4, "--spec-loop が指す", ""),
    ("spec-loop-env-not-spec-loop", base(), ("env-name", "other"), [], 4, "SCREEN_SPEC_SPEC_LOOP が指す", ""),
    ("spec-loop-env-in-range", base(), ("env-name", "spec-loop"), [], 0, "違反 0 件", ""),
    ("spec-loop-not-found", base(), ("alone",), [], 4, "spec-loop が見つからない", ""),
    ("spec-loop-from-cache", base(), ("cache", "0.93.0"), [], 0, "違反 0 件", ""),
    ("spec-loop-from-cache-too-old", base(), ("cache", "0.90.0"), [], 4, "spec-loop の版 0.90.0", ""),
    # ---- 表どうし・形（A11）
    ("key-overlap", good(I=I_HEAD + I1 + I2 + I3 + I4 + "S-002,S-002,備考,3,備考,表示,備考,,,,,,,F-002\n"), None, [], 1,
     "画面と項目の番号 S-002 が重なる", ""),
    ("header-wrong", good(S=S_HEAD.replace(",根拠\n", ",根拠,備考\n") + S1.replace("\n", ",\n") + S2.replace("\n", ",\n")), None, [], 1,
     "見出し行が決まり", ""),
    ("table-missing", good(T=None), None, [], 1, "transitions.csv: 表が無い", ""),
    ("kind-invalid", good(S=S_HEAD + S1 + S2.replace(",form,", ",page,")), None, [], 1, "種別 'page' は決まった値", ""),
    ("status-invalid", good(S=S_HEAD + S1 + S2.replace(",記入中,", ",確定,")), None, [], 1, "ステータス '確定' は決まった値", ""),
    ("parent-on-top", good(S=S_HEAD + S1.replace(",top,,", ",top,S-002,") + S2), None, [], 1, "親画面: 種別 top の画面には書かない", ""),
    ("tab-without-parent", with_files(
        good(S=S_HEAD + S1 + S2 + "S-003,明細,tab,,担当者,記入中,,明細を見る,明細,F-002,,order-tab.md,F-002\n"),
        **{"v1/requirements/screens/order-tab.md": doc("S-003", "明細")}), None, [], 1, "必須の欄が空: requirements/screens/data/screens.csv S-003 親画面", ""),
    ("order-not-positive", good(I=I_HEAD + I1.replace(",1,受注日,", ",0,受注日,") + I2 + I3 + I4), None, [], 1, "並び順: '0' は正の整数でない", ""),
    ("required-on-display", good(I=I_HEAD + I1 + I2.replace(",ボタン,,,,", ",ボタン,,,はい,") + I3 + I4), None, [], 1,
     "I-002 必須: 種類 ボタン の項目には書かない", ""),
    ("error-message-on-button", good(I=I_HEAD + I1 + I2.replace(",ボタン,,,,,,,,F-002", ",ボタン,,,,,登録できなかった,,,F-002") + I3 + I4), None, [], 0, "", "エラーメッセージ"),
    ("error-message-on-display", good(I=I_HEAD + I1.replace(",2026/11/16,,,,はい,", ",2026/11/16,,,出せなかった,はい,") + I2 + I3 + I4), None, [], 1,
     "I-001 エラーメッセージ: 種類 一覧の列 の項目には書かない", ""),
    ("list-column-without-sort", good(I=I_HEAD + I1.replace(",はい,いいえ,", ",,いいえ,") + I2 + I3 + I4), None, [], 3,
     "必須の欄が空: requirements/screens/data/screen-items.csv I-001 並び替え", ""),
    ("required-empty", good(S=S_HEAD + S1.replace(",受注一覧,top,", ",,top,") + S2), None, [], 3,
     "必須の欄が空: requirements/screens/data/screens.csv S-001 画面名", ""),
    ("basis-empty", good(T=T_HEAD + T1 + T2.replace(",F-002\n", ",\n")), None, [], 3, "必須の欄が空: requirements/screens/data/transitions.csv T-002 根拠", ""),
    ("merge-header-differs", with_files(base(), **{V2_S: S_HEAD.replace(",根拠\n", ",根拠,備考\n")}), None, [], 1, "版の重ね合わせ: ", ""),
    # ---- 判定していない（2）
    # ---- profile（#1094）
    ("profile-unset-no-section", with_files(base(), **{SETTINGS_CSV: UNSET_SETTINGS}), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "実現方式"),
    ("web-spa-good", web_spa(), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "違反:"),
    ("web-spa-undecided-good", web_spa(S=SW_HEAD + S1.replace("\n", f",{UNDECIDED}\n") + WS2, T=TW_HEAD + WT1 + T2.replace("\n", f",{UNDECIDED}\n"),
                                       LIST_MD=doc("S-001", "受注一覧") + profile_section(UNDECIDED + "（Q-R-002 で決める）"),
                                       NEW_MD=doc("S-002", "受注登録") + profile_section(f"**{UNDECIDED}**"),
                                       COMMON="# 共通仕様\n\n" + profile_section(UNDECIDED)),
     None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "違反:"),
    ("web-spa-undecided-in-subsection", web_spa(NEW_MD=doc("S-002", "受注登録") + profile_section(
        f"### ディープリンク・別タブ\n\n{UNDECIDED}\n\n### 一覧の送り方\n\n")), None, [], 1, "に小見出し ### 認証と権限の外れ が無い", ""),
    ("web-spa-undecided-partial-emphasis", web_spa(S=SW_HEAD + S1.replace("\n", ",**N/A**。実現方式が未定\n") + WS2,
                                                   NEW_MD=doc("S-002", "受注登録") + profile_section("**N/A**。実現方式が未定")),
     None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "違反:"),
    ("web-spa-no-common-ok", web_spa(COMMON=None), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    ("web-spa-no-section", web_spa(NEW_MD=doc("S-002", "受注登録")), None, [], 1, "order-new.md: 節 ## 実現方式: web-spa が無い（profile web-spa）", ""),
    ("web-spa-section-in-comment", web_spa(NEW_MD=doc("S-002", "受注登録") + "\n<!--" + profile_section() + "-->\n"), None, [], 1,
     "order-new.md: 節 ## 実現方式: web-spa が無い", ""),
    ("web-spa-section-as-h3", web_spa(NEW_MD=doc("S-002", "受注登録") + profile_section().replace("## 実現方式", "### 実現方式")), None, [], 1,
     "order-new.md: 節 ## 実現方式: web-spa が無い", ""),
    ("web-spa-section-not-last", web_spa(NEW_MD=doc("S-002", "受注登録").replace("## 未決の論点", profile_section().lstrip("\n") + "\n## 未決の論点")),
     None, [], 1, "を末尾（## 未決の論点 の後ろ）に置いていない", ""),
    ("web-spa-section-twice", web_spa(NEW_MD=doc("S-002", "受注登録") + profile_section() + profile_section()), None, [], 1,
     "節 ## 実現方式: web-spa が 2 つある", ""),
    ("web-spa-subsection-missing", web_spa(NEW_MD=doc("S-002", "受注登録") + profile_section(subsections(SUBSECTIONS[:-1]))), None, [], 1,
     "に小見出し ### 認証と権限の外れ が無い", ""),
    ("web-spa-subsection-empty", web_spa(NEW_MD=doc("S-002", "受注登録") + profile_section(subsections(SUBSECTIONS, {"一覧の送り方": "<!-- あとで -->"}))),
     None, [], 1, "小見出し ### 一覧の送り方 が空", ""),
    ("web-spa-subsection-na-only", web_spa(NEW_MD=doc("S-002", "受注登録") + profile_section(subsections(SUBSECTIONS, {"ダイアログの実体": "N/A"}))),
     None, [], 1, "小見出し ### ダイアログの実体 が N/A だけで理由が無い", ""),
    ("web-spa-common-no-section", web_spa(COMMON="# 共通仕様\n\n## 用語\n"), None, [], 1, "common.md: 節 ## 実現方式: web-spa が無い", ""),
    ("web-spa-common-subsection-missing", web_spa(COMMON="# 共通仕様\n" + profile_section(subsections(COMMON_SUBSECTIONS[:1]))), None, [], 1,
     "に小見出し ### 対象デバイスと画面幅 が無い", ""),
    ("web-spa-header-core-only", web_spa(S=S_HEAD + S1 + S2), None, [], 1, "見出し行が決まり（profile web-spa の列を足した）", ""),
    ("unset-header-with-profile-column", with_files(web_spa(), **{SETTINGS_CSV: UNSET_SETTINGS}), None, [], 1, "screens.csv:1: 見出し行が決まり", ""),
    ("profile-unknown", web_spa(SETTINGS=WEB_SPA.replace("web-spa", "desktop")), None, [], 1, "'desktop' はこのプラグインの profile（web-spa）でも 未設定 でもない", ""),
    ("profile-twice", web_spa(SETTINGS=WEB_SPA + "profile,web-spa\n"), None, [], 1, "profile の行が 2 つある", ""),
    # 説明の既定（#1807。UI モックの見せ方）——値の誤りはモックを作る前に検査が違反にする。行が無い・空・開く・閉じるは何も言わない
    ("explain-closed-ok", web_spa(SETTINGS=WEB_SPA + "説明の既定,閉じる\n"), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "説明の既定"),
    ("explain-two-empty-ok", web_spa(SETTINGS=WEB_SPA + "説明の既定,\n説明の既定,\n"), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "説明の既定"),
    ("explain-unknown", web_spa(SETTINGS=WEB_SPA + "説明の既定,たたむ\n"), None, [], 1, "説明の既定: 'たたむ' は 開く・閉じる のどちらでもない", ""),
    ("explain-twice", web_spa(SETTINGS=WEB_SPA + "説明の既定,開く\n説明の既定,閉じる\n"), None, [], 1, "説明の既定: 行が 2 つある", ""),
    # 値の誤りがあっても表の検査は止めない（/code-review 2 パス目の 1 番目）——必須の欄の空も一緒に出る
    ("explain-unknown-tables-still-checked", web_spa(SETTINGS=WEB_SPA + "説明の既定,たたむ\n", S=SW_HEAD + S1.replace("\n", ",\n") + WS2), None, [], 1,
     "必須の欄が空: requirements/screens/data/screens.csv S-001 パス", ""),
    ("explain-empty-and-valued", web_spa(SETTINGS=WEB_SPA + "説明の既定,\n説明の既定,閉じる\n"), None, [], 1, "説明の既定: 行が 2 つある", ""),
    ("web-spa-path-empty", web_spa(S=SW_HEAD + S1.replace("\n", ",\n") + WS2), None, [], 3,
     "必須の欄が空: requirements/screens/data/screens.csv S-001 パス", ""),
    ("web-spa-tab-path-empty-ok", with_files(
        web_spa(S=SW_HEAD + WS1 + WS2 + "S-003,受注の明細,tab,S-002,担当者,記入中,,明細を見る,明細の一覧,F-002,,order-tab.md,F-002,\n"),
        **{"v1/requirements/screens/order-tab.md": doc("S-003", "受注の明細") + profile_section()}), None, [], 0, "違反 0 件・必須の欄が空 0 件", "違反:"),
    ("web-spa-path-not-slash", web_spa(S=SW_HEAD + WS1 + S2.replace("\n", ",orders/new\n")), None, [], 1, "S-002 パス: 'orders/new' は / で始まらない", ""),
    ("web-spa-path-marker", web_spa(S=SW_HEAD + WS1 + S2.replace("\n", ",未定（D-S-001）\n")), None, [], 3, "S-002 パス: 未決定の印 '未定'", "違反:"),
    ("web-spa-tab-kind-bad", web_spa(T=TW_HEAD + WT1 + T2.replace("\n", ",新しいタブ\n")), None, [], 1, "種類 '新しいタブ' は決まった値（同じタブ・別タブ）でない", ""),
    ("web-spa-v2-doc-without-section", with_files(
        web_spa(), **{"v2/requirements/screens/order-new.md": doc("S-002", "受注登録")}), None, [], 1,
     "order-new.md: 節 ## 実現方式: web-spa が無い", ""),
    ("no-args", {}, None, ["<none>"], 2, "usage:", "Traceback"),
    ("docs-missing", {}, None, ["<missing>"], 2, "ディレクトリが無い", ""),
    ("upto-bad", base(), None, ["--upto", "0"], 2, "--upto には", ""),
    ("upto-out-of-range", base(), None, ["--upto", "5"], 2, "判定していない", ""),
    ("features-not-utf8", good(FEATURES=b"id,\xff\n"), None, [], 2, "UTF-8 で読めない", ""),
]


# ---- 外部の profile（#1458）。profile のリポジトリは試料ごとに一時の git リポジトリで作る（`run_one` の ("profile", …)）
GUIDE_DIR = "spec-profile/org"
GUIDE_PROFILE = "層,形式の版,ファイル,重ねる先\n画面,1,screens/*.csv,web-spa\n"
L_HEAD = "ID,要約,リンク,種類,表,列,種別,値\n"
L_COL = "L-COL,レイアウトの列,docs/guide.md#レイアウト,列,screens.csv,レイアウト,,\n"
L_STD = "L-STD,標準のレイアウト,docs/guide.md#標準,語彙,screens.csv,レイアウト,,standard\n"
L_MODAL = "L-MODAL,モーダル,docs/guide.md#モーダル,語彙,screens.csv,レイアウト,,modal\n"
L_LIST = "L-LIST,一覧は標準,docs/guide.md#種別ごと,既定,screens.csv,レイアウト,list,standard\n"
L_FORM = "L-FORM,入力は標準,docs/guide.md#種別ごと,既定,screens.csv,レイアウト,form,standard\n"
R_ROWS = "R-1,担当者,,語彙,screens.csv,主たる利用者,,担当者\nR-2,管理者,,語彙,screens.csv,主たる利用者,,管理者\n"
L_ROWS = L_COL + L_STD + L_MODAL + L_LIST + L_FORM + R_ROWS
BODY_MARK = "ガイドの本文の目印-7f3a"  # リンク先の本文。検査の出力に出てはならない（B9）
GUIDE_MD = f"# ガイド\n\n## レイアウト\n\n{BODY_MARK}\n\n## 標準\n\n## モーダル\n\n## 種別ごと\n"
# Issue #1571 の再現の値（語彙 L-001〜L-008・既定 form → L-008）
ISSUE_L_VALUES = [f"L-{n:03d}" for n in range(1, 9)]
ISSUE_L_COL = "F-COL,レイアウトの列,,列,screens.csv,レイアウト,,\n"
ISSUE_L_VOCAB = "".join(f"V-{n},レイアウト {n},,語彙,screens.csv,レイアウト,,{v}\n" for n, v in enumerate(ISSUE_L_VALUES, 1))
ISSUE_L_FORM = "F-FORM,入力は L-008,,既定,screens.csv,レイアウト,form,L-008\n"
EXT_LABEL = "外部の profile org/guide の org（タグ v1）"
# Issue #1581 の再現の行（ステータスの語彙が 完了 だけ——決まった値（下書き・記入中）と共通の値が無い）
ISSUE_S_DONE = "S-1,完了だけ,,語彙,screens.csv,ステータス,,完了\n"


def guide(profile: str = GUIDE_PROFILE, rows: str = L_ROWS, head: str = L_HEAD, md: str = GUIDE_MD) -> dict[str, str]:
    return {f"{GUIDE_DIR}/profile.csv": profile, f"{GUIDE_DIR}/screens/layout.csv": head + rows, "docs/guide.md": md}


def prof(tags: dict | None = None, **options) -> tuple:
    """("profile", 設定)。tags はタグ → profile のリポジトリのファイル（全部）。既定は v1 に guide()。"""
    return ("profile", {"tags": tags if tags is not None else {"v1": guide()}, **options})


EXT_SETTINGS = WEB_SPA + "外部の profile,org/guide org v1\n"
SE_HEAD = SW_HEAD.replace(",パス\n", ",パス,レイアウト\n")
# 入口（top）の画面は既定の無い種別で modal——根拠に Q&A の番号が無くても通る（種別で既定を引くことを見る）
ES1 = WS1.replace(",Q-R-002,/orders\n", ",F-001,/orders,modal\n")
ES2 = WS2.replace("\n", ",standard\n")


def ext(**changes) -> dict[str, object]:
    """外部の profile を web-spa に重ねた正しい正本。"""
    files = web_spa()
    files[SETTINGS_CSV] = EXT_SETTINGS
    files[S] = SE_HEAD + ES1 + ES2
    for key, value in changes.items():
        path = {"S": S, "I": I, "T": T, "SETTINGS": SETTINGS_CSV}[key]
        if value is None:
            files.pop(path)
        else:
            files[path] = value
    return files


def es2(layout: str, basis: str = "F-002") -> str:
    return WS2.replace(",F-002,/orders/new\n", f",{basis},/orders/new,{layout}\n")


EXT_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- 陰性対照（B2・B3・B7・B9）
    ("ext-good", ext(), prof(), [], 0, f"{EXT_LABEL}（", BODY_MARK),
    ("ext-good-quiet", ext(), prof(), [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", BODY_MARK),
    ("ext-good-from-env", ext(), prof(env=True, claude_md=False), [], 0, "環境変数 SPEC_PROFILE_CLONE", "違反:"),
    ("ext-vocab-after-add", ext(), prof({"v1": guide(rows=L_STD + L_MODAL + L_COL + L_LIST + L_FORM + R_ROWS)}), [], 0, "違反 0 件", "止めた"),
    ("ext-default-with-basis", ext(S=SE_HEAD + ES1 + es2("modal", "F-002、Q-R-002")), prof(), [], 0, "違反 0 件", "既定"),
    ("ext-vocab-marker-skip", ext(S=SE_HEAD + ES1 + es2("未定（Q-R-002）")), prof(), [], 3, "S-002 レイアウト: 未決定の印", "語彙"),
    ("ext-vocab-undecided-na", ext(S=SE_HEAD + ES1 + es2(UNDECIDED)), prof(), [], 0, "違反 0 件", "語彙"),
    ("ext-vocab-empty", ext(S=SE_HEAD + ES1 + es2("")), prof(), [], 0, "違反 0 件", "語彙"),
    ("ext-setting-empty", with_files(web_spa(), **{SETTINGS_CSV: WEB_SPA + "外部の profile,\n"}), prof(), [], 0, "違反 0 件", "外部の profile org"),
    # ---- B1: 外部の profile の無い案件は、外部の profile を読む部分の無い spec-loop でも今までどおり
    ("ext-none-old-spec-loop", web_spa(), prof(drop_ext=True), [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "違反:"),
    # ---- B2 語彙の外の値
    ("ext-vocab-outside", ext(S=SE_HEAD + ES1 + es2("wide")), prof(), [], 1,
     f"S-002 レイアウト: 'wide' は {EXT_LABEL} の語彙（standard・modal）に無い", ""),
    ("ext-vocab-core-column", ext(S=SE_HEAD + ES1.replace(",担当者,", ",経理,") + ES2), prof(), [], 1,
     f"S-001 主たる利用者: '経理' は {EXT_LABEL} の語彙（担当者・管理者）に無い", ""),
    ("ext-vocab-items", ext(), prof({"v1": guide(rows=L_ROWS + "M-1,一覧,,語彙,screen-items.csv,まとまり,,一覧\n")}), [], 1,
     f"I-002 まとまり: '操作' は {EXT_LABEL} の語彙（一覧）に無い", ""),
    ("ext-tag-v2-vocab", ext(SETTINGS=WEB_SPA + "外部の profile,org/guide org v2\n"),
     prof({"v1": guide(), "v2": guide(rows=L_COL + L_STD + L_LIST + L_FORM + R_ROWS)}), [], 1,
     "S-001 レイアウト: 'modal' は 外部の profile org/guide の org（タグ v2） の語彙（standard）に無い", ""),
    # ---- B3 既定と違う値の根拠
    ("ext-default-no-basis", ext(S=SE_HEAD + ES1 + es2("modal")), prof(), [], 1,
     f"S-002 レイアウト: 種別 form の既定 'standard'（{EXT_LABEL} の行 L-FORM）と違う 'modal' の根拠に Q&A の番号が無い", ""),
    # ---- B4 重ねる先
    ("ext-base-mismatch", ext(), prof({"v1": guide(profile=GUIDE_PROFILE.replace(",web-spa\n", ",desktop\n"))}), [], 4,
     "重ねる先 'desktop' が requirements/screens/settings.csv の profile 'web-spa' と食い違う", "未設定"),
    ("ext-base-unset", ext(SETTINGS=UNSET_SETTINGS + "外部の profile,org/guide org v1\n"), prof(), [], 4,
     "requirements/screens/settings.csv の profile が '未設定' で、重ねる組み込みの profile が無い（未設定 には重ねられない）", "違反"),
    ("ext-base-unset-both", ext(SETTINGS=UNSET_SETTINGS + "外部の profile,org/guide org v1\n"),
     prof({"v1": guide(profile=GUIDE_PROFILE.replace(",web-spa\n", ",未設定\n"))}), [], 4,
     "requirements/screens/settings.csv の profile が '未設定' で、重ねる組み込みの profile が無い（未設定 には重ねられない）", "食い違う"),
    # ---- B5 形式の版
    ("ext-version-out", ext(), prof({"v1": guide(profile=GUIDE_PROFILE.replace("画面,1,", "画面,2,"))}), [], 4, "範囲（1 以上 2 未満）の外", "違反"),
    # ---- B6 読めない
    ("ext-no-clone", ext(), prof(claude_md=False), [], 4, "の手元の clone が見つからない", "違反"),
    # #1589: 層のファイルの中身の欠陥（ID が 2 行）は LayerRule になるが、検査の出力（4 と「を読めない: …」）は今までと同じ
    ("ext-layer-dup-id", ext(), prof({"v1": guide(rows=L_ROWS + L_STD.replace("standard", "wide"))}), [], 4,
     f"止めた: {EXT_LABEL} を読めない: 層 画面 に ID L-STD が 2 行ある", "違反"),
    # #1597: profile の中身の欠陥（profile.csv の中身・ファイルの当たり先・形式の版の下限より下）も LayerRule になるが、検査の出力（4 と「を読めない: …」）は今までと同じ
    ("ext-profile-dup-layer", ext(), prof({"v1": guide(profile=GUIDE_PROFILE + "画面,1,screens/*.csv,web-spa\n")}), [], 4,
     f"止めた: {EXT_LABEL} を読めない: {GUIDE_DIR}/profile.csv に層 画面 が 2 行ある", "違反"),
    ("ext-file-missing", ext(), prof({"v1": guide(profile=GUIDE_PROFILE.replace("screens/*.csv", "missing/*.csv"))}), [], 4,
     f"止めた: {EXT_LABEL} を読めない: 層 画面 の `ファイル` missing/*.csv に当たるファイルがその時点に無い", "違反"),
    ("ext-version-low", ext(), prof({"v1": guide(profile=GUIDE_PROFILE.replace("画面,1,", "画面,0.9,"))}), [], 4,
     f"止めた: {EXT_LABEL} を読めない: 層 画面 の形式の版 0.9 が、受け付ける範囲（1 以上 2 未満）の外", "違反"),
    ("ext-tag-missing", ext(SETTINGS=WEB_SPA + "外部の profile,org/guide org v9\n"), prof(), [], 4, "タグ v9 が無い", "違反"),
    ("ext-layer-missing", ext(), prof({"v1": {f"{GUIDE_DIR}/profile.csv": "層,形式の版,ファイル,重ねる先\n基盤,1,infra.csv,\n",
                                              f"{GUIDE_DIR}/infra.csv": "ID,要約,リンク\n"}}), [], 4, "層 画面 が", "違反"),
    ("ext-old-spec-loop", ext(), prof(drop_ext=True), [], 4, "spec-loop に external-profile.py が無い", "違反"),
    ("ext-bad-tail-columns", ext(), prof({"v1": guide(head="ID,要約,リンク,種類,表,列,種別\n",
                                                       rows="".join(r.rsplit(",", 1)[0] + "\n" for r in L_ROWS.splitlines(keepends=True)))}),
     [], 4, "先頭の 3 列の後ろが `種類,表,列,種別,値` でない", "違反"),
    ("ext-bad-kind", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,語い,screens.csv,レイアウト,,x\n")}), [], 4, "種類 '語い' は", "違反"),
    ("ext-bad-table", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,語彙,foo.csv,レイアウト,,x\n")}), [], 4, "表 'foo.csv' は", "違反"),
    ("ext-empty-column", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,語彙,screens.csv,,,x\n")}), [], 4, "行 X-1: 列が空", "違反"),
    ("ext-add-existing", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,列,screens.csv,パス,,\n")}), [], 4, "列 パス は screens.csv に既に在る", "違反"),
    ("ext-vocab-empty-value", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,語彙,screens.csv,レイアウト,,\n")}), [], 4, "語彙の値が空", "違反"),
    ("ext-vocab-unknown-column", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,語彙,screens.csv,色,,赤\n")}), [], 4,
     "行 X-1: 列 色 は screens.csv に無い", "違反"),
    ("ext-default-not-screens", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,transitions.csv,操作,list,x\n")}), [], 4,
     "既定は screens.csv の列にだけ書く", "違反"),
    ("ext-default-bad-kind", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,screens.csv,レイアウト,grid,standard\n")}), [], 4,
     "種別 'grid' は決まった種別", "違反"),
    ("ext-default-empty-value", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,screens.csv,レイアウト,detail,\n")}), [], 4, "既定の値が空", "違反"),
    ("ext-default-duplicate", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,screens.csv,レイアウト,form,modal\n")}), [], 4,
     "種別 form の列 レイアウト の既定が 2 行ある", "違反"),
    # ---- 既定の値がその列に書けない値なら止める（#1571）。Issue の再現の 2 形（既定を語彙の外に・語彙の行を差し替え）
    ("ext-default-outside-vocab", ext(), prof({"v1": guide(rows=L_COL + L_STD + L_MODAL + L_LIST + L_FORM.replace(",standard\n", ",wide\n") + R_ROWS)}), [], 4,
     f"行 L-FORM: 種別 form の列 レイアウト の既定 'wide' が {EXT_LABEL} の語彙（standard・modal）に無い", "違反"),
    ("ext-default-vocab-renamed", ext(), prof({"v1": guide(rows=L_COL + L_STD.replace(",standard\n", ",std\n") + L_MODAL + L_LIST + L_FORM + R_ROWS)}), [], 4,
     f"行 L-LIST: 種別 list の列 レイアウト の既定 'standard' が {EXT_LABEL} の語彙（std・modal）に無い", "違反"),
    # 語彙の行が既定の行より後ろでも通る（全部を読んでから照らす）
    ("ext-vocab-after-default", ext(), prof({"v1": guide(rows=L_COL + L_LIST + L_FORM + L_STD + L_MODAL + R_ROWS)}), [], 0, "違反 0 件", "止めた"),
    # 語彙の行が既定の行より後ろで、既定が語彙の外でも止まる（既定を読んだ時点の語彙で照らす形を判別する）
    ("ext-vocab-after-default-outside", ext(), prof({"v1": guide(rows=L_COL + L_LIST + L_FORM.replace(",standard\n", ",wide\n") + L_STD + L_MODAL + R_ROWS)}), [], 4,
     f"行 L-FORM: 種別 form の列 レイアウト の既定 'wide' が {EXT_LABEL} の語彙（standard・modal）に無い", "違反"),
    # Issue の再現の値そのまま（語彙 L-001〜L-008・既定 form → L-008 を L-080 に／語彙の L-008 を L-009 に）
    ("ext-issue-default-L080", ext(), prof({"v1": guide(rows=ISSUE_L_COL + ISSUE_L_VOCAB + ISSUE_L_FORM.replace(",L-008\n", ",L-080\n") + R_ROWS)}), [], 4,
     f"行 F-FORM: 種別 form の列 レイアウト の既定 'L-080' が {EXT_LABEL} の語彙（{'・'.join(ISSUE_L_VALUES)}）に無い", "違反"),
    ("ext-issue-vocab-L009", ext(), prof({"v1": guide(rows=ISSUE_L_COL + ISSUE_L_VOCAB.replace(",L-008\n", ",L-009\n") + ISSUE_L_FORM + R_ROWS)}), [], 4,
     f"行 F-FORM: 種別 form の列 レイアウト の既定 'L-008' が {EXT_LABEL} の語彙（{'・'.join(ISSUE_L_VALUES[:-1] + ['L-009'])}）に無い", "違反"),
    # 語彙も決まった値も無い列（足した列）の既定は照らさない
    ("ext-default-no-vocab-column", ext(S=SE_HEAD.replace("\n", ",サイズ\n") + ES1.replace("\n", ",\n") + ES2.replace("\n", ",\n")),
     prof({"v1": guide(rows=L_ROWS + "A-COL2,サイズの列,,列,screens.csv,サイズ,,\nA-SIZE,入力は大,,既定,screens.csv,サイズ,form,big\n")}), [], 0, "違反 0 件", "止めた"),
    # core の決まった値の列
    ("ext-default-status-outside", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,screens.csv,ステータス,detail,完了\n")}), [], 4,
     "行 X-1: 種別 detail の列 ステータス の既定 '完了' が決まった値（下書き・記入中）に無い", "違反"),
    # 語彙と決まった値が同じ列に在るときは、語彙の中でも決まった値の外なら止まる（両方に在ること）
    ("ext-default-status-vocab-outside-fixed", ext(), prof({"v1": guide(rows=L_ROWS + "S-1,下書き,,語彙,screens.csv,ステータス,,下書き\nS-2,完了,,語彙,screens.csv,ステータス,,完了\n"
                                                                     "X-1,誤り,,既定,screens.csv,ステータス,detail,完了\n")}), [], 4,
     "行 X-1: 種別 detail の列 ステータス の既定 '完了' が決まった値（下書き・記入中）に無い", "違反"),
    ("ext-default-status-good", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,詳細は下書き,,既定,screens.csv,ステータス,detail,下書き\n")}), [], 0, "違反 0 件", "止めた"),
    ("ext-default-kind-outside", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,screens.csv,種別,detail,grid\n")}), [], 4,
     "行 X-1: 種別 detail の列 種別 の既定 'grid' が決まった値（top・", "違反"),
    ("ext-default-kind-mismatch", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,誤り,,既定,screens.csv,種別,detail,list\n")}), [], 4,
     "行 X-1: 種別 detail の列 種別 の既定 'list' が種別と違う", "違反"),
    ("ext-default-kind-same", ext(), prof({"v1": guide(rows=L_ROWS + "X-1,詳細は詳細,,既定,screens.csv,種別,detail,detail\n")}), [], 0, "違反 0 件", "止めた"),
    # ---- 決まった値の列の外部の語彙と決まった値の共通部分が空なら止める（#1581）。Issue の再現の行（S-1 完了だけ）そのまま、表の値が 記入中 でも 完了 でも
    ("ext-status-vocab-disjoint", ext(), prof({"v1": guide(rows=L_ROWS + ISSUE_S_DONE)}), [], 4,
     f"{EXT_LABEL} の行 S-1: 列 ステータス の語彙（完了）が決まった値（下書き・記入中）と 1 つも重ならない", "違反"),
    ("ext-status-vocab-disjoint-done", ext(S=SE_HEAD + ES1.replace(",記入中,", ",完了,") + ES2.replace(",記入中,", ",完了,")),
     prof({"v1": guide(rows=L_ROWS + ISSUE_S_DONE)}), [], 4, "列 ステータス の語彙（完了）が決まった値（下書き・記入中）と 1 つも重ならない", "違反"),
    # 語彙の行が 2 つでも、どちらも決まった値の外なら止まり、行の ID を全部名指す。語彙の行が層の先頭にあっても同じ（全部を読んでから照らす）
    ("ext-status-vocab-disjoint-two", ext(), prof({"v1": guide(rows=ISSUE_S_DONE + "S-2,確定だけ,,語彙,screens.csv,ステータス,,確定\n" + L_ROWS)}), [], 4,
     f"{EXT_LABEL} の行 S-1・S-2: 列 ステータス の語彙（完了・確定）が決まった値（下書き・記入中）と 1 つも重ならない", "違反"),
    ("ext-kind-vocab-disjoint", ext(), prof({"v1": guide(rows=L_ROWS + "K-1,格子だけ,,語彙,screens.csv,種別,,grid\n")}), [], 4,
     f"{EXT_LABEL} の行 K-1: 列 種別 の語彙（grid）が決まった値（top・", "違反"),
    # 共通部分が 1 つでもあれば止めない——共通の値（下書き）を書けば通る（陰性対照）
    ("ext-status-vocab-overlap", ext(S=SE_HEAD + ES1.replace(",記入中,", ",下書き,") + ES2.replace(",記入中,", ",下書き,")),
     prof({"v1": guide(rows=L_ROWS + "S-1,下書き,,語彙,screens.csv,ステータス,,下書き\n" + ISSUE_S_DONE.replace("S-1,", "S-2,"))}), [], 0, "違反 0 件", "止めた"),
    # 重ならない語彙の行が重なる行より先にあっても止めない（語彙の行を読むたびに照らす形を判別する。/code-review 1 パス目の CR1-3）
    ("ext-status-vocab-overlap-disjoint-first", ext(S=SE_HEAD + ES1.replace(",記入中,", ",下書き,") + ES2.replace(",記入中,", ",下書き,")),
     prof({"v1": guide(rows=ISSUE_S_DONE + "S-2,下書き,,語彙,screens.csv,ステータス,,下書き\n" + L_ROWS)}), [], 0, "違反 0 件", "止めた"),
    # ---- B7 足した列は宣言の順（層のファイルの名前の順・ファイルの中の行の順）に見出し行に入る
    ("ext-two-columns-order", ext(S=SE_HEAD.replace("\n", ",サイズ\n") + ES1.replace("\n", ",\n") + ES2.replace("\n", ",\n")),
     prof({"v1": {**guide(), f"{GUIDE_DIR}/screens/zz.csv": L_HEAD + "A-COL2,サイズの列,,列,screens.csv,サイズ,,\n"}}), [], 0, "違反 0 件", "見出し行"),
    ("ext-two-columns-order-in-file", ext(S=SE_HEAD.replace("\n", ",サイズ\n") + ES1.replace("\n", ",\n") + ES2.replace("\n", ",\n")),
     prof({"v1": guide(rows=L_COL + "A-COL2,サイズの列,,列,screens.csv,サイズ,,\n" + L_STD + L_MODAL + L_LIST + L_FORM + R_ROWS)}), [], 0, "違反 0 件", "見出し行"),
    # ---- B7 足した列の無い見出し行
    ("ext-header-without-column", ext(S=SW_HEAD + WS1 + WS2), prof(), [], 1,
     f"見出し行が決まり（profile web-spa の列・{EXT_LABEL} の列を足した）", ""),
    # ---- B8 設定の行
    ("ext-setting-malformed", ext(SETTINGS=WEB_SPA + "外部の profile,org/guide org\n"), prof(), [], 1,
     "外部の profile: 'org/guide org' は `<持ち主>/<リポジトリ> <名前> <タグ>` の形でない", ""),
    ("ext-setting-bad-repo", ext(SETTINGS=WEB_SPA + "外部の profile,guide org v1\n"), prof(), [], 1, "の形でない", ""),
    ("ext-setting-empty-and-valued", ext(SETTINGS=EXT_SETTINGS + "外部の profile,\n"), prof(), [], 1, "外部の profile: 行が 2 つある", ""),
    ("ext-setting-two-empty", with_files(web_spa(), **{SETTINGS_CSV: WEB_SPA + "外部の profile,\n外部の profile,\n"}), prof(), [], 0,
     "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "外部の profile"),
    ("ext-setting-two", ext(SETTINGS=EXT_SETTINGS + "外部の profile,org/guide org v1\n"), prof(), [], 1, "外部の profile: 行が 2 つある", ""),
    ("ext-setting-valued-after-empty", ext(SETTINGS=WEB_SPA + "外部の profile,\n外部の profile,org/guide org v1\n"), prof(), [], 1,
     "外部の profile: 行が 2 つある", ""),
]
CASES += EXT_CASES

# ---- 既定の答え（#1459）: 画面の層の種類 `答え` の行を、誰が決めるかで内部・共有の起票の候補に出す
A_LIST = "A-LIST,ページ番号で送る,docs/guide.md#一覧,答え,仕様書,一覧の送り方,,\n"  # 利用者 → 共有
A_PATH = "A-PATH,パスは名詞の複数形,docs/guide.md#パス,答え,screens.csv,パス,,\n"  # 開発者 → 内部
A_FILE = "A-FILE,署名付き URL で配る,docs/guide.md#ファイル,答え,仕様書,ファイル出力・印刷,,開発者\n"  # 2 人のうち開発者の部分だけ
A_DIALOG = "A-DIALOG,モーダルにする,docs/guide.md#ダイアログ,答え,仕様書,ダイアログの実体,,\n"  # 2 人 → 両方
A_FRAME = "A-FRAME,標準の外枠,docs/guide.md#外枠,答え,共通仕様,アプリの外枠,,\n"  # 共通仕様の小見出し → 共有
A_TAB = "A-TAB,同じタブで開く,docs/guide.md#タブ,答え,transitions.csv,種類,,\n"  # 遷移の列 → 共有
A_ROWS = A_LIST + A_PATH + A_FILE + A_DIALOG + A_FRAME + A_TAB
ANSWER_MARK = "既定の答えの本文の目印-91c2"  # リンク先の本文。出力に出てはならない（C3）
ANSWER_MD = GUIDE_MD + f"\n## 一覧\n\n{ANSWER_MARK}\n\n## パス\n\n## ファイル\n\n## ダイアログ\n\n## 外枠\n\n## タブ\n"
ANSWER_LIST = (f"起票の候補: shared/qa.csv: 一覧の送り方（利用者が決める）——推奨: ページ番号で送る（{EXT_LABEL} の行 A-LIST・docs/guide.md#一覧）。"
               "起票するなら質問に A-LIST を書く")
ANSWER_PATH = (f"起票の候補: spec/qa-dev.csv: パス（開発者が決める）——{EXT_LABEL} の既定を採る: パスは名詞の複数形（行 A-PATH・docs/guide.md#パス）。"
               "起票するなら質問に A-PATH を書く")
ANSWER_TALLY = "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 {} 件"


def ans(rows: str = A_ROWS) -> tuple:
    return prof({"v1": guide(rows=L_ROWS + rows, md=ANSWER_MD)})


def ans_qa(shared: str = "", internal: str = "") -> dict[str, object]:
    """外部の profile を重ねた正本の Q&A 表に行を足す（起票した跡）。"""
    files = ext()
    files[QA] = files[QA] + shared
    files[QA_DEV] = files[QA_DEV] + internal
    return files


ANSWER_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- 誰が決めるかで分かれる（C1）。終了コードは候補の無い同じ正本と同じ 0（C6）。本文を出さない（C3）
    ("ans-shared", ext(), ans(), [], 0, ANSWER_LIST, ANSWER_MARK),
    ("ans-internal", ext(), ans(), [], 0, ANSWER_PATH, "shared/qa.csv: パス"),
    ("ans-narrowed", ext(), ans(), [], 0, "起票の候補: spec/qa-dev.csv: ファイル出力・印刷（開発者が決める）", "shared/qa.csv: ファイル出力・印刷"),
    ("ans-both-shared", ext(), ans(), [], 0, "起票の候補: shared/qa.csv: ダイアログの実体（利用者が決める）——推奨: モーダルにする", "spec/qa-dev.csv: 一覧の送り方"),
    ("ans-both-internal", ext(), ans(), [], 0, "起票の候補: spec/qa-dev.csv: ダイアログの実体（開発者が決める）", "spec/qa-dev.csv: アプリの外枠"),
    ("ans-common", ext(), ans(), [], 0, "起票の候補: shared/qa.csv: アプリの外枠（利用者が決める）——推奨: 標準の外枠", "spec/qa-dev.csv: 種類"),
    ("ans-transition", ext(), ans(), [], 0, "起票の候補: shared/qa.csv: 種類（利用者が決める）——推奨: 同じタブで開く", "止めた"),
    ("ans-tally", ext(), ans(), [], 0, ANSWER_TALLY.format(7), "違反:"),
    ("ans-split-ok", ext(), ans(A_DIALOG.replace(",,\n", ",,利用者\n") + A_DIALOG.replace("A-DIALOG,", "A-DIALOG2,").replace(",,\n", ",,開発者\n")), [], 0,
     "spec/qa-dev.csv: ダイアログの実体（開発者が決める）——" + EXT_LABEL + " の既定を採る: モーダルにする（行 A-DIALOG2", "止めた"),
    # 陽性対照（C3）: 同じ目印を要約に置けば出力に出る——出力の見張りが目印を判別している
    ("ans-summary-shown", ext(), ans(A_LIST.replace("ページ番号で送る", ANSWER_MARK)), [], 0, f"推奨: {ANSWER_MARK}", "止めた"),
    # ---- 起票した跡で消える（C4）
    ("ans-suppressed-shared", ans_qa(shared="Q-R-004,要求確定,一覧の送り方（A-LIST）をどうするか,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"), ans(), [], 0,
     ANSWER_TALLY.format(6), "shared/qa.csv: 一覧の送り方"),
    ("ans-suppressed-internal", ans_qa(internal="D-S-002,仕様レビュー,パスの形（A-PATH）,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"), ans(), [], 0,
     ANSWER_TALLY.format(6), "spec/qa-dev.csv: パス"),
    ("ans-suppressed-other-table", ans_qa(internal="D-S-002,仕様レビュー,一覧の送り方（A-LIST）,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"), ans(), [], 0,
     ANSWER_LIST, "止めた"),
    ("ans-suppressed-other-table-internal", ans_qa(shared="Q-R-004,要求確定,パス（A-PATH）の話,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"), ans(), [], 0,
     ANSWER_PATH, "止めた"),
    ("ans-id-in-answer", ans_qa(shared="Q-R-004,要求確定,一覧の送り方をどうするか,A: はい / B: いいえ,A,A-LIST に合わせる,未回答,—,確認中,\n"), ans(), [], 0, ANSWER_LIST, "止めた"),
    ("ans-id-boundary", ans_qa(shared="Q-R-004,要求確定,別の行 A-LISTX のこと,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"), ans(), [], 0, ANSWER_LIST, "止めた"),
    # ---- 答えの行が決まりに合わなければ 4（C5）
    ("ans-bad-table", ext(), ans(A_LIST.replace(",仕様書,", ",画面,")), [], 4, "行 A-LIST: 答えの表 '画面' は", "違反"),
    ("ans-not-item", ext(), ans(A_TAB.replace(",transitions.csv,", ",screen-items.csv,")), [], 4,
     "行 A-TAB: screen-items.csv の '種類' は profile web-spa の誰が決めるかの項目でない", "違反"),
    ("ans-wrong-place", ext(), ans(A_FRAME.replace(",共通仕様,", ",仕様書,")), [], 4, "行 A-FRAME: 仕様書 の 'アプリの外枠' は profile web-spa の誰が決めるかの項目でない", "違反"),
    ("ans-empty-item", ext(), ans(A_LIST.replace(",一覧の送り方,", ",,")), [], 4, "行 A-LIST: 列が空", "違反"),
    ("ans-empty-summary", ext(), ans(A_LIST.replace(",ページ番号で送る,", ",,")), [], 4, "行 A-LIST: 要約が空", "違反"),
    ("ans-empty-link", ext(), ans(A_LIST.replace(",docs/guide.md#一覧,", ",,")), [], 4, "行 A-LIST: リンクが空", "違反"),
    ("ans-bad-value", ext(), ans(A_LIST.replace(",,\n", ",,管理者\n")), [], 4, "行 A-LIST: 答えの値 '管理者' は", "違反"),
    ("ans-value-not-decider", ext(), ans(A_LIST.replace(",,\n", ",,開発者\n")), [], 4, "行 A-LIST: 一覧の送り方 を決めるのは 利用者 で、開発者 ではない", "違反"),
    # 候補の行にそのまま出す欄（1 パス目の指摘対応）: 改行は出力の行を割り、Q&A の番号の形は振っていない番号を出す
    ("ans-newline-summary", ext(), ans(A_LIST.replace(",ページ番号で送る,", ',"一行目\n違反: 注入された行",')), [], 4, "行 A-LIST: 要約 に改行か制御文字がある", "違反: 注入"),
    ("ans-newline-link", ext(), ans(A_LIST.replace(",docs/guide.md#一覧,", ',"docs/guide.md#一覧\r\n起票の候補: 偽",')), [], 4, "行 A-LIST: リンク に改行か制御文字がある", "起票の候補: 偽"),
    ("ans-linesep-summary", ext(), ans(A_LIST.replace(",ページ番号で送る,", ",一行目\u2028違反: 注入された行,")), [], 4, "行 A-LIST: 要約 に改行か制御文字がある", "違反: 注入"),
    ("ans-linesep-link", ext(), ans(A_LIST.replace(",docs/guide.md#一覧,", ",docs/guide.md#一覧\u2029起票の候補: 偽,")), [], 4, "行 A-LIST: リンク に改行か制御文字がある", "起票の候補: 偽"),
    ("ans-newline-id", ext(), ans(A_LIST.replace("A-LIST,", '"D-S-778\nx",')), [], 4, "の答えの行: ID に改行か制御文字がある", "違反"),
    ("ans-qa-number-value", ext(), ans(A_LIST.replace(",,\n", ",,Q-R-999\n")), [], 4, "行 A-LIST: 値 に Q&A の番号の形がある", "違反"),
    ("ans-qa-number-table", ext(), ans(A_LIST.replace(",仕様書,", ",Q-R-998,")), [], 4, "行 A-LIST: 表 に Q&A の番号の形がある", "違反"),
    ("ans-qa-number-item", ext(), ans(A_LIST.replace(",一覧の送り方,", ",Q-R-997,")), [], 4, "行 A-LIST: 列 に Q&A の番号の形がある", "違反"),
    ("ans-qa-number-summary", ext(), ans(A_LIST.replace(",ページ番号で送る,", ",Q-R-002 と同じにする,")), [], 4, "行 A-LIST: 要約 に Q&A の番号の形がある", "違反"),
    ("ans-qa-number-id", ext(), ans(A_LIST.replace("A-LIST,", "D-S-777,")), [], 4, "の答えの行: ID に Q&A の番号の形がある", "違反"),
    ("ans-duplicate", ext(), ans(A_LIST + A_LIST.replace("A-LIST,", "A-LIST2,")), [], 4,
     "行 A-LIST2: 一覧の送り方 の利用者が決める部分の答えが 2 行ある（A-LIST と）", "違反"),
    ("ans-duplicate-part", ext(), ans(A_DIALOG + A_DIALOG.replace("A-DIALOG,", "A-DIALOG2,").replace(",,\n", ",,開発者\n")), [], 4,
     "行 A-DIALOG2: ダイアログの実体 の開発者が決める部分の答えが 2 行ある（A-DIALOG と）", "違反"),
]
CASES += ANSWER_CASES

# ---- デザインシステム（#1606）。索引は外部の profile の形——一時の git リポジトリ（org/guide）の spec-profile/acme-ds/ に置き、タグ release-v1 で名指す
DS_DIR = "spec-profile/acme-ds"
DS_PROFILE = "層,形式の版,ファイル,重ねる先\n部品,1,components.csv,\n"
DS_HEAD = "ID,要約,リンク,名前,項目の種類\n"
DS_ROWS = ("CMP-001,ボタン,design-system/v1/requirements/design/data/components.csv,Button,ボタン\n"
           "CMP-002,データの表,design-system/v1/requirements/design/data/components.csv,DataTable,一覧、一覧の列\n"
           "CMP-003,テキストの入力,design-system/v1/requirements/design/data/components.csv,TextField,入力\n")
DS_LABEL = "デザインシステム org/guide の acme-ds（タグ release-v1）"
DS_SETTING = "デザインシステム,org/guide acme-ds release-v1\n"


def ds_guide(profile: str = DS_PROFILE, rows: str = DS_ROWS, head: str = DS_HEAD) -> dict[str, str]:
    return {f"{DS_DIR}/profile.csv": profile, f"{DS_DIR}/components.csv": head + rows}


def ds_items(values: tuple[str, str, str, str] = ("DataTable", "Button", "CMP-003", "Button"), head: str = I_HEAD) -> str:
    return head.replace(",根拠\n", ",根拠,部品\n") + "".join(r.replace("\n", f",{v}\n") for r, v in zip((I1, I2, I3, I4), values))


DS_EXT_COL = "C-2,まとめの列,,列,screen-items.csv,まとめ,,\n"


def DS_EXT_ITEMS(head_tail: str, row_tail: str) -> str:  # noqa: N802 — 外部の profile が screen-items.csv に まとめ を足した案件の項目の表
    return I_HEAD.replace(",根拠\n", head_tail) + "".join(r.replace("\n", row_tail.format(v)) for r, v in zip((I1, I2, I3, I4), ("DataTable", "Button", "CMP-003", "Button")))


def ds(items: str | None = None, settings: str | None = None) -> dict[str, object]:
    """デザインシステムを名指した正しい正本（profile は 未設定）。"""
    files = base()
    files[SETTINGS_CSV] = settings if settings is not None else UNSET_SETTINGS + DS_SETTING
    files[I] = items if items is not None else ds_items()
    return files


def dsp(tags: dict | None = None, **options) -> tuple:
    return prof(tags if tags is not None else {"release-v1": ds_guide()}, **options)


DS_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- A1・A2 陰性対照: ID でも名前でも通る。空と印のセルは当てない
    ("ds-good", ds(), dsp(), [], 0, f"{DS_LABEL}（", "違反:"),
    ("ds-good-quiet", ds(), dsp(), [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "警告:"),
    ("ds-empty-cell", ds(ds_items(("", "Button", "", "CMP-001"))), dsp(), [], 0, "違反 0 件", "違反:"),
    ("ds-marker-cell", ds(ds_items(("未定（Q-R-002）", "Button", "CMP-003", "Button"))), dsp(), [], 3, "I-001 部品: 未決定の印", "違反:"),
    # ---- A2 陽性対照: 語彙の外の部品で 1
    ("ds-outside", ds(ds_items(("DataGrid", "Button", "CMP-003", "Button"))), dsp(), [], 1,
     f"I-001 部品: 'DataGrid' は {DS_LABEL} の部品（ID か名前）に無い", ""),
    ("ds-outside-id", ds(ds_items(("DataTable", "CMP-009", "CMP-003", "Button"))), dsp(), [], 1,
     f"I-002 部品: 'CMP-009' は {DS_LABEL} の部品（ID か名前）に無い", ""),
    ("ds-summary-not-vocab", ds(ds_items(("データの表", "Button", "CMP-003", "Button"))), dsp(), [], 1, "I-001 部品: 'データの表'", ""),
    ("ds-tag-v2-vocab", ds(settings=UNSET_SETTINGS + "デザインシステム,org/guide acme-ds release-v2\n"),
     dsp({"release-v1": ds_guide(), "release-v2": ds_guide(rows=DS_ROWS.replace("DataTable", "Table"))}), [], 1,
     "I-001 部品: 'DataTable' は デザインシステム org/guide の acme-ds（タグ release-v2） の部品", ""),
    # ---- A5 読めないときは検査の前に止める（4）
    ("ds-no-clone", ds(), dsp(claude_md=False), [], 4, f"止めた: {DS_LABEL} を読めない:", "違反"),
    ("ds-tag-missing", ds(settings=UNSET_SETTINGS + "デザインシステム,org/guide acme-ds release-v9\n"), dsp(), [], 4, "タグ release-v9 が無い", "違反"),
    ("ds-layer-missing", ds(), dsp({"release-v1": {f"{DS_DIR}/profile.csv": "層,形式の版,ファイル,重ねる先\n規則,1,rules.csv,\n",
                                                   f"{DS_DIR}/rules.csv": "ID,要約,リンク\n"}}), [], 4, "層 部品 が", "違反"),
    ("ds-version-out", ds(), dsp({"release-v1": ds_guide(profile=DS_PROFILE.replace("部品,1,", "部品,2,"))}), [], 4, "範囲（1 以上 2 未満）の外", "違反"),
    ("ds-bad-tail", ds(), dsp({"release-v1": ds_guide(head="ID,要約,リンク,名前\n", rows="".join(r.rsplit(",", 1)[0] + "\n" for r in DS_ROWS.splitlines(keepends=True)))}),
     [], 4, "の先頭の 3 列の後ろが `名前,項目の種類` でない", "違反"),
    ("ds-bad-tail-no-rows", ds(), dsp({"release-v1": ds_guide(head="ID,要約,リンク,名前,種類\n", rows="")}), [], 4, "の先頭の 3 列の後ろが `名前,項目の種類` でない", "違反"),
    ("ds-blank-first-line", ds(), dsp({"release-v1": {f"{DS_DIR}/profile.csv": DS_PROFILE, f"{DS_DIR}/components.csv": "\n" + DS_HEAD + DS_ROWS}}), [], 0,
     "違反 0 件", "止めた"),  # spec-loop の read_layer は空の行を飛ばして読む——同じ読み方で見出しを照らす（#1606 の 1 パス目 CR1-1）
    ("ds-dup-id", ds(), dsp({"release-v1": ds_guide(rows=DS_ROWS + DS_ROWS.splitlines(keepends=True)[0])}), [], 4, "ID CMP-001 が 2 行ある", "違反"),
    ("ds-old-spec-loop", ds(), dsp(drop_ext=True), [], 4, "requirements/screens/settings.csv がデザインシステムを名指しているが、spec-loop に external-profile.py が無い", "違反"),
    ("ds-none-old-spec-loop", good(), dsp(drop_ext=True), [], 0, "違反 0 件", "デザインシステム"),
    # ---- A6 設定の行の形・タグの形
    ("ds-setting-two", ds(settings=UNSET_SETTINGS + DS_SETTING + DS_SETTING), dsp(), [], 1, "requirements/screens/settings.csv デザインシステム: 行が 2 つある", ""),
    ("ds-setting-bad", ds(settings=UNSET_SETTINGS + "デザインシステム,acme-ds release-v1\n"), dsp(), [], 1,
     "デザインシステム: 'acme-ds release-v1' は `<持ち主>/<リポジトリ> <名前> <タグ>` の形でない", ""),
    ("ds-setting-empty", good(), dsp(), [], 0, "違反 0 件", "デザインシステム org"),
    ("ds-setting-empty-row", with_files(good(), **{SETTINGS_CSV: UNSET_SETTINGS + "デザインシステム,\n"}), dsp(), [], 0, "違反 0 件", "照らす"),
    ("ds-tag-not-release", ds(settings=UNSET_SETTINGS + "デザインシステム,org/guide acme-ds v1\n"), dsp({"v1": ds_guide()}), [], 0,
     "警告: requirements/screens/settings.csv デザインシステム: タグ 'v1' は release-v<n> の形でない", "違反:"),
    # ---- A7 見出し行
    ("ds-header-missing", ds(I_HEAD + I1 + I2 + I3 + I4), dsp(), [], 1, f"見出し行が決まり（{DS_LABEL} の列 部品を足した）", ""),
    ("ds-header-not-named", good(I=ds_items()), dsp(), [], 1, "screen-items.csv:1: 見出し行が決まり（番号,", ""),
    ("ds-ext-adds-component", with_files(ext(), **{SETTINGS_CSV: EXT_SETTINGS + DS_SETTING, I: ds_items()}),
     prof({"v1": guide(rows=L_ROWS + "C-1,部品の列,,列,screen-items.csv,部品,,\n"), "release-v1": {**guide(rows=L_ROWS + "C-1,部品の列,,列,screen-items.csv,部品,,\n"), **ds_guide()}}),
     [], 4, "外部の profile が screen-items.csv に列 部品 を足していて", "違反"),
    ("ds-with-ext", with_files(ext(), **{SETTINGS_CSV: EXT_SETTINGS + DS_SETTING, I: ds_items()}),
     prof({"v1": {**guide(), **ds_guide()}, "release-v1": {**guide(), **ds_guide()}}), [], 0, "違反 0 件", "違反:"),
    ("ds-with-ext-added", with_files(ext(), **{SETTINGS_CSV: EXT_SETTINGS + DS_SETTING, I: DS_EXT_ITEMS(",根拠,まとめ,部品\n", ",,{}\n")}),
     prof({"v1": {**guide(rows=L_ROWS + DS_EXT_COL), **ds_guide()}, "release-v1": {**guide(rows=L_ROWS + DS_EXT_COL), **ds_guide()}}), [], 0, "違反 0 件", "違反:"),
    ("ds-with-ext-order", with_files(ext(), **{SETTINGS_CSV: EXT_SETTINGS + DS_SETTING, I: DS_EXT_ITEMS(",根拠,部品,まとめ\n", ",{},\n")}),
     prof({"v1": {**guide(rows=L_ROWS + DS_EXT_COL), **ds_guide()}, "release-v1": {**guide(rows=L_ROWS + DS_EXT_COL), **ds_guide()}}), [], 1,
     "screen-items.csv:1: 見出し行が決まり（外部の profile org/guide の org（タグ v1） の列・デザインシステム", ""),
]
CASES += DS_CASES

# ---- UI プロファイルとの組み合わせ（#1612）。UI プロファイル（spec-profile/org/。タグ v1）とデザインシステム（spec-profile/acme-ds/。release-v<n>）を同じリポジトリ org/guide に置く
UI_PAIR_HEAD = "ID,要約,リンク,リポジトリ,名前,下限,上限\n"
UI_PAIR = "UD-1,acme-ds を実装する,docs/guide.md#レイアウト,org/guide,acme-ds,1,3\n"
UI_MAP_HEAD = "ID,要約,リンク,部品,パッケージ,名前\n"
UI_MAP = "M-1,データの表,docs/guide.md#標準,DataTable,@acme/ui,Table\nM-2,ボタン,docs/guide.md#標準,CMP-001,@acme/ui,Button\n"
PAT_HEAD = "ID,要約,リンク,screen-spec の項目\n"
PAT_LINK = "design-system/v1/requirements/design/data/patterns.csv"
PAT_ROWS = (f"PAT-001,確認ダイアログ,{PAT_LINK},ダイアログの実体\n"
            f"PAT-002,入力ダイアログ,{PAT_LINK},ダイアログの実体\n"
            f"PAT-003,余白の取り方,{PAT_LINK},\n")
DSL2 = "デザインシステム org/guide の acme-ds（タグ release-v2）"
PAIR_TAGS = ("release-v1", "release-v2", "release-v3", "release-v9")


def ui_guide(pair: str | None = UI_PAIR, mapping: str | None = UI_MAP, rows: str = L_ROWS, md: str = GUIDE_MD,
             pair_head: str = UI_PAIR_HEAD, map_head: str = UI_MAP_HEAD, pair_version: str = "1") -> dict[str, str]:
    """UI プロファイル（画面の層＋任意の層 デザインシステム・部品の対応）。None の層は置かない。"""
    files = guide(rows=rows, md=md)
    layers = ""
    if pair is not None:
        layers += f"デザインシステム,{pair_version},ds.csv,\n"
        files[f"{GUIDE_DIR}/ds.csv"] = pair_head + pair
    if mapping is not None:
        layers += "部品の対応,1,mapping.csv,\n"
        files[f"{GUIDE_DIR}/mapping.csv"] = map_head + mapping
    files[f"{GUIDE_DIR}/profile.csv"] = GUIDE_PROFILE + layers
    return files


def ds_full(patterns: str | None = None, pat_head: str = PAT_HEAD) -> dict[str, str]:
    """デザインシステムの索引（部品＋任意の層 パターン）。"""
    files = ds_guide()
    if patterns is not None:
        files[f"{DS_DIR}/profile.csv"] = DS_PROFILE + "パターン,1,patterns.csv,\n"
        files[f"{DS_DIR}/patterns.csv"] = pat_head + patterns
    return files


def pair(ui: dict | None = None, design: dict | None = None) -> tuple:
    both = {**(ui if ui is not None else ui_guide()), **(design if design is not None else ds_full())}
    return prof({"v1": both, **{tag: both for tag in PAIR_TAGS}})


def pcase(tag: str = "release-v2", shared: str = "", internal: str = "") -> dict[str, object]:
    """外部の profile とデザインシステムを両方名指した正本（項目に部品の列）。"""
    files = with_files(ext(), **{SETTINGS_CSV: EXT_SETTINGS + f"デザインシステム,org/guide acme-ds {tag}\n", I: ds_items()})
    files[QA] = files[QA] + shared
    files[QA_DEV] = files[QA_DEV] + internal
    return files


def pat(rows: str = PAT_ROWS, ui_rows: str = L_ROWS + A_ROWS, pat_head: str = PAT_HEAD) -> tuple:
    """パターンを持つデザインシステムと、既定の答えを持つ UI プロファイル。"""
    return pair(ui_guide(rows=ui_rows, md=ANSWER_MD), ds_full(rows, pat_head))


def pat_candidate(pid: str, summary: str) -> str:
    return (f"起票の候補: shared/qa.csv: ダイアログの実体（利用者が決める）——推奨: {summary}（{DSL2} のパターン {pid}・{PAT_LINK}）。"
            f"起票するなら質問に {pid} を書く")


PAIR_OK = f"{EXT_LABEL} は {DSL2} を実装する（範囲 release-v1 以上 release-v3 未満）"
DIALOG_EXT = "起票の候補: shared/qa.csv: ダイアログの実体（利用者が決める）——推奨: モーダルにする"
QA_PAT1 = "Q-R-004,要求確定,確認ダイアログ（PAT-001）をどうするか,A: はい / B: いいえ,A,理由,未回答,—,確認中,\n"

PAIR_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- A1 組み合わせ: 範囲の中で 0（下限を含む）。範囲の外・リポジトリ・名前・タグの形の違いで検査の前に 4
    ("pair-good", pcase(), pair(), [], 0, PAIR_OK, "違反:"),
    ("pair-good-quiet", pcase(), pair(), [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "警告:"),
    ("pair-low-edge", pcase("release-v1"), pair(), [], 0, "違反 0 件", "止めた"),
    ("pair-below", pcase("release-v1"), pair(ui_guide(UI_PAIR.replace(",1,3\n", ",2,3\n"))), [], 4,
     "止めた: デザインシステム org/guide の acme-ds（タグ release-v1） は 外部の profile org/guide の org（タグ v1） の層 デザインシステム の行 UD-1 の範囲（release-v2 以上 release-v3 未満）の外", "違反"),
    ("pair-at-upper", pcase("release-v3"), pair(), [], 4, "（タグ release-v3） は 外部の profile org/guide の org（タグ v1） の層 デザインシステム の行 UD-1 の範囲（release-v1 以上 release-v3 未満）の外", "違反"),
    ("pair-above", pcase("release-v9"), pair(), [], 4, "範囲（release-v1 以上 release-v3 未満）の外", "違反"),
    ("pair-no-upper", pcase("release-v9"), pair(ui_guide(UI_PAIR.replace(",1,3\n", ",1,\n"))), [], 0, "（範囲 release-v1 以上（上限なし））", "止めた"),
    ("pair-repo-differs", pcase(), pair(ui_guide(UI_PAIR.replace(",org/guide,", ",org/other,"))), [], 4,
     "が実装するのはデザインシステム org/other の acme-ds で、requirements/screens/settings.csv の デザインシステム（org/guide の acme-ds）と違う", "違反"),
    ("pair-name-differs", pcase(), pair(ui_guide(UI_PAIR.replace(",acme-ds,", ",beta-ds,"))), [], 4, "が実装するのはデザインシステム org/guide の beta-ds", "違反"),
    ("pair-tag-not-release", pcase("v1"), pair(), [], 4, "（タグ v1）: タグ 'v1' が release-v<n> の形でなく", "違反"),
    ("pair-bad-low", pcase(), pair(ui_guide(UI_PAIR.replace(",1,3\n", ",0,3\n"))), [], 4, "下限 '0'・上限 '3' は正の整数でない", "違反"),
    ("pair-bad-high", pcase(), pair(ui_guide(UI_PAIR.replace(",1,3\n", ",1,x\n"))), [], 4, "下限 '1'・上限 'x' は正の整数でない", "違反"),
    ("pair-low-not-below", pcase(), pair(ui_guide(UI_PAIR.replace(",1,3\n", ",3,3\n"))), [], 4, "下限 3 が上限 3 より小さくない", "違反"),
    ("pair-two-rows", pcase(), pair(ui_guide(UI_PAIR + UI_PAIR.replace("UD-1,", "UD-2,"))), [], 4, "の層 デザインシステム の行が 2 行ある（1 行ちょうど）", "違反"),
    ("pair-zero-rows", pcase(), pair(ui_guide("")), [], 4, "の層 デザインシステム の行が 0 行ある（1 行ちょうど）", "違反"),
    ("pair-bad-tail", pcase(), pair(ui_guide("UD-1,x,,org/guide,acme-ds,1\n", pair_head="ID,要約,リンク,リポジトリ,名前,下限\n")), [], 4,
     "の先頭の 3 列の後ろが `リポジトリ,名前,下限,上限` でない", "違反"),
    ("pair-version-out", pcase(), pair(ui_guide(pair_version="2")), [], 4, "層 デザインシステム の形式の版 2 が、受け付ける範囲（1 以上 2 未満）の外", "違反"),
    ("pair-no-mapping", pcase(), pair(ui_guide(mapping=None)), [], 0, PAIR_OK, "止めた"),
    # ---- A2 どちらかが名指さなければ今までと同じ（新しい層もパターンの層も読まない）
    ("pair-ext-only", ext(), pair(ui_guide(rows=L_ROWS + A_ROWS, md=ANSWER_MD), ds_full(PAT_ROWS)), [], 0, ANSWER_TALLY.format(7), "実装する"),
    ("pair-ext-only-bad-layers", ext(), pair(ui_guide(UI_PAIR.replace(",org/guide,", ",org/other,"), UI_MAP.replace("DataTable", "Nope"))), [], 0,
     "違反 0 件", "実装する"),
    ("pair-ds-only", ds(), pair(design=ds_full(PAT_ROWS)), [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件・起票の候補 0 件", "実装する"),
    ("pair-no-layers", pcase(), pair(ui_guide(None, None, rows=L_ROWS + A_ROWS, md=ANSWER_MD), ds_full(PAT_ROWS)), [], 0, DIALOG_EXT, "PAT-001"),
    # ---- A3 部品の対応
    ("map-missing-id", pcase(), pair(ui_guide(mapping=UI_MAP.replace(",CMP-001,", ",CMP-009,"))), [], 4,
     f"の層 部品の対応 の行 M-2: 部品 'CMP-009' は {DSL2} の部品（ID か名前）に無い", "違反"),
    ("map-one-to-two", pcase(), pair(ui_guide(mapping=UI_MAP + "M-3,データの表,,DataTable,@acme/grid,Grid\n")), [], 0, PAIR_OK, "止めた"),
    ("map-two-to-one", pcase(), pair(ui_guide(mapping="M-1,入力,,CMP-003,@acme/ui,Control\nM-2,ボタン,,Button,@acme/ui,Control\n")), [], 0, PAIR_OK, "止めた"),
    ("map-empty-cell", pcase(), pair(ui_guide(mapping=UI_MAP.replace(",@acme/ui,Button", ",,Button"))), [], 4,
     "の層 部品の対応 の行 M-2: 部品・パッケージ・名前 のどれかが空", "違反"),
    ("map-empty-component", pcase(), pair(ui_guide(mapping=UI_MAP.replace(",CMP-001,", ",,"))), [], 4, "の行 M-2: 部品・パッケージ・名前 のどれかが空", "違反"),
    ("map-dup", pcase(), pair(ui_guide(mapping=UI_MAP + UI_MAP.splitlines(keepends=True)[0].replace("M-1,", "M-9,"))), [], 4,
     "の行 M-9: 同じ組（DataTable,@acme/ui,Table）が 2 行ある", "違反"),
    ("map-bad-tail", pcase(), pair(ui_guide(mapping="M-1,x,,DataTable,Table\n", map_head="ID,要約,リンク,部品,実装\n")), [], 4,
     "の先頭の 3 列の後ろが `部品,パッケージ,名前` でない", "違反"),
    ("map-without-pair", pcase(), pair(ui_guide(pair=None)), [], 4, "に層 部品の対応 があるのに層 デザインシステム が無い", "違反"),
    # ---- A4 既定の答えの出どころ: 利用者の部分はパターン、開発者の部分は外部の profile
    ("pat-candidate", pcase(), pat(), [], 0, pat_candidate("PAT-001", "確認ダイアログ"), "違反:"),
    ("pat-second", pcase(), pat(), [], 0, pat_candidate("PAT-002", "入力ダイアログ"), "止めた"),
    ("pat-warning", pcase(), pat(), [], 0,
     f"警告: ダイアログの実体 の利用者が決める部分は {DSL2} のパターン PAT-001・PAT-002 が答える——{EXT_LABEL} の行 A-DIALOG の答えは候補に出さない", "止めた"),
    ("pat-user-suppressed", pcase(), pat(), [], 0, "違反 0 件", DIALOG_EXT),
    ("pat-dev-kept", pcase(), pat(), [], 0, "起票の候補: spec/qa-dev.csv: ダイアログの実体（開発者が決める）", "止めた"),
    ("pat-other-kept", pcase(), pat(), [], 0, ANSWER_LIST, "止めた"),
    ("pat-empty-item", pcase(), pat(), [], 0, ANSWER_TALLY.replace("警告 0 件", "警告 1 件").format(8), "PAT-003"),
    ("pat-no-layer", pcase(), pair(ui_guide(rows=L_ROWS + A_ROWS, md=ANSWER_MD)), [], 0, DIALOG_EXT, "PAT-001"),
    ("pat-suppressed", pcase(shared=QA_PAT1), pat(), [], 0, pat_candidate("PAT-002", "入力ダイアログ"), f"パターン PAT-001・{PAT_LINK}"),
    ("pat-suppressed-internal-only", pcase(internal=QA_PAT1.replace("Q-R-004,要求確定", "D-S-002,仕様レビュー")), pat(), [], 0, pat_candidate("PAT-001", "確認ダイアログ"), "止めた"),
    ("pat-not-item", pcase(), pat(f"PAT-001,色,{PAT_LINK},画面の色\n"), [], 4, f"{DSL2} のパターン PAT-001: screen-spec の項目 '画面の色' は profile web-spa の誰が決めるかの項目でない", "違反"),
    ("pat-not-user", pcase(), pat(f"PAT-001,パスの形,{PAT_LINK},パス\n"), [], 4, "のパターン PAT-001: パス を決めるのは 開発者 で、利用者ではない", "違反"),
    ("pat-newline-summary", pcase(), pat(f'PAT-001,"一行目\n違反: 注入された行",{PAT_LINK},ダイアログの実体\n'), [], 4, "のパターン PAT-001: 要約 に改行か制御文字がある", "違反: 注入"),
    ("pat-linesep-link", pcase(), pat(f"PAT-001,確認,{PAT_LINK}\u2028起票の候補: 偽,ダイアログの実体\n"), [], 4, "のパターン PAT-001: リンク に改行か制御文字がある", "起票の候補: 偽"),
    ("pat-newline-item", pcase(), pat(f'PAT-001,確認,{PAT_LINK},"ダイアログの実体\nx"\n'), [], 4, "のパターン PAT-001: screen-spec の項目 に改行か制御文字がある", "違反"),
    ("pat-qa-number-summary", pcase(), pat(f"PAT-001,Q-R-002 と同じ,{PAT_LINK},ダイアログの実体\n"), [], 4, "のパターン PAT-001: 要約 に Q&A の番号の形がある", "違反"),
    ("pat-qa-number-id", pcase(), pat(f"D-S-777,確認,{PAT_LINK},ダイアログの実体\n"), [], 4, f"{DSL2} のパターンの行: ID に Q&A の番号の形がある", "違反"),
    ("pat-newline-id", pcase(), pat(f'"PAT-001\nx",確認,{PAT_LINK},ダイアログの実体\n'), [], 4, f"{DSL2} のパターンの行: ID に改行か制御文字がある", "違反"),
    ("pat-empty-summary", pcase(), pat(f"PAT-001,,{PAT_LINK},ダイアログの実体\n"), [], 4, "のパターン PAT-001: 要約が空", "違反"),
    ("pat-empty-link", pcase(), pat("PAT-001,確認,,ダイアログの実体\n"), [], 4, "のパターン PAT-001: リンクが空", "違反"),
    ("pat-bad-tail", pcase(), pat(f"PAT-001,確認,{PAT_LINK},ダイアログの実体,x\n", pat_head=PAT_HEAD.replace("\n", ",場面\n")), [], 4,
     "の先頭の 3 列の後ろが `screen-spec の項目` でない", "違反"),
]
CASES += PAIR_CASES

# ---- 入力の形と選択肢（#1811）——任意の列の組（core の列の直後）
IN_HEAD = I_HEAD.replace(",根拠\n", ",根拠,入力の形,選択肢\n")


def inputs(i1: str = ",,", i2: str = ",,", i3: str = ",,", example: str = "山田") -> dict[str, object]:
    """入力の形と選択肢の列を持つ項目の表（行の末尾に `,<入力の形>,<選択肢>`）。I3 は種類 入力（例は `example`）、I1 は一覧の列、I2 はボタン。"""
    rows = [r.replace("\n", tail + "\n") for r, tail in ((I1, i1), (I2, i2), (I3.replace(",山田,", f",{example},"), i3), (I4, ",,"))]
    return good(I=IN_HEAD + "".join(rows))


INPUT_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- 陰性対照: 列を持つ表も通る（A4）
    ("input-columns-free", inputs(), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    ("input-radio", inputs(i3=",ラジオボタン,山田、佐藤"), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    ("input-select", inputs(i3=",選択, 山田 、佐藤"), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    ("input-radio-no-example", inputs(i3=",ラジオボタン,佐藤、鈴木", example=""), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    ("input-web-spa", with_files(web_spa(), **{I: inputs(i3=",選択,山田、佐藤")[I]}), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    ("input-with-design", ds(items=IN_HEAD.replace(",選択肢\n", ",選択肢,部品\n") + "".join(
        r.replace("\n", f"{t},{v}\n") for r, t, v in zip((I1, I2, I3, I4), (",,", ",,", ",ラジオボタン,山田、佐藤", ",,"), ("DataTable", "Button", "CMP-003", "Button")))),
     dsp(), [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    # ---- 陽性対照: 語彙の外・入力でない項目（A2）
    ("input-form-outside", inputs(i3=",テキスト,"), None, [], 1, "I-003 入力の形: 入力の形 'テキスト' は決まった値（ラジオボタン・選択）でない", ""),
    ("input-form-on-list-column", inputs(i1=",ラジオボタン,はい、いいえ"), None, [], 1, "I-001 入力の形: 種類 一覧の列 の項目には書かない", ""),
    ("input-choices-on-button", inputs(i2=",,保存、取消"), None, [], 1, "I-002 選択肢: 種類 ボタン の項目には書かない", ""),
    ("input-choices-without-form", inputs(i3=",,山田、佐藤"), None, [], 1, "I-003 選択肢: 入力の形 が空（自由に入れる欄）の項目には書かない", ""),
    ("input-choices-empty-element", inputs(i3=",ラジオボタン,山田、、佐藤"), None, [], 1, "I-003 選択肢: 空の選択肢がある", ""),
    ("input-choices-duplicate", inputs(i3=",選択,山田、佐藤、山田"), None, [], 1, "I-003 選択肢: 同じ選択肢が 2 つある（山田）", ""),
    ("input-example-not-choice", inputs(i3=",ラジオボタン,佐藤、鈴木"), None, [], 1, "I-003 例: '山田' は 選択肢 に無い", ""),
    ("input-choices-empty", inputs(i3=",ラジオボタン,"), None, [], 3, "I-003 選択肢（入力の形 が ラジオボタン の項目は書く）", "違反:"),
    ("input-choices-undecided", inputs(i3=",ラジオボタン,未定（Q-R-002）"), None, [], 3, "未決定 1 件", "違反:"),
    ("input-form-undecided", inputs(i3=",未定（Q-R-002）,山田、佐藤"), None, [], 3, "未決定 1 件", "違反:"),
    # ---- 見出し行: 置き場所（core の列の直後に 2 つ続けて）
    ("input-columns-swapped", good(I=I_HEAD.replace(",根拠\n", ",根拠,選択肢,入力の形\n") + "".join(r.replace("\n", ",,\n") for r in (I1, I2, I3, I4))),
     None, [], 1, "screen-items.csv:1: 見出し行が決まり", ""),
    ("input-columns-one", good(I=I_HEAD.replace(",根拠\n", ",根拠,入力の形\n") + "".join(r.replace("\n", ",\n") for r in (I1, I2, I3, I4))),
     None, [], 1, "screen-items.csv:1: 見出し行が決まり", ""),
    ("input-columns-after-component", ds(items=I_HEAD.replace(",根拠\n", ",根拠,部品,入力の形,選択肢\n") + "".join(
        r.replace("\n", f",{v},,\n") for r, v in zip((I1, I2, I3, I4), ("DataTable", "Button", "CMP-003", "Button")))),
     dsp(), [], 1, "screen-items.csv:1: 見出し行が決まり", ""),
    # 外部の profile が同じ名前の列を足す（#1811 より前からありうる）——その列は外部の profile の列で、入力の形と選択肢の検査を当てない（周の前と同じ 0）。
    # 列の位置は core の任意の列の組と同じ（core の列の直後に 入力の形・選択肢）で、一覧の列の行に ラジオボタン を書く——core の組と読めば違反になる
    ("input-ext-adds-form", with_files(ext(), **{I: IN_HEAD + "".join(r.replace("\n", t + "\n") for r, t in zip((I1, I2, I3, I4), (",ラジオボタン,はい、いいえ", ",,", ",テキスト,", ",,")))}),
     prof({"v1": guide(rows=L_ROWS + "C-3,入力の形の列,,列,screen-items.csv,入力の形,,\nC-4,選択肢の列,,列,screen-items.csv,選択肢,,\n")}), [], 0,
     "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
]
CASES += INPUT_CASES

# ---- 押すと出すまとまり（#1812）——遷移の表の任意の列（core の列の直後）
TR_HEAD = T_HEAD.replace(",根拠\n", ",根拠,出すまとまり\n")
I5 = "I-005,S-002,詳細,3,備考,入力,備考の欄,なし,いいえ,,,,,F-002\n"
I6 = "I-006,S-002,操作,4,詳しく入れる,ボタン,,,,,,,,F-002\n"


def reveals(value: str = "詳細", t3: str | None = None, items: str = "") -> dict[str, object]:
    """押すと出すまとまりの列を持つ遷移の表。S-002 のボタン I-006 の遷移 T-003（S-002 → S-002）が `value` を出す。I-005 はまとまり 詳細 の入力。"""
    row = t3 if t3 is not None else f"T-003,S-002,I-006,,,S-002,,F-002,{value}\n"
    return good(I=I_HEAD + I1 + I2 + I3 + I4 + I5 + I6 + items, T=TR_HEAD + T1.replace("\n", ",\n") + T2.replace("\n", ",\n") + row)


LIST_ITEMS = ("I-007,S-002,明細,5,明細の一覧,一覧,明細の並び,,,,,,,F-002\n"
              "I-008,S-002,明細の一覧,6,品名,一覧の列,品の名前,ねじ,,,,いいえ,いいえ,F-002\n")
REVEAL_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- 陰性対照: 列を持つ表も通る（A4）
    ("reveal-good", reveals(), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("reveal-two-groups", reveals("詳細、 明細 ", items=LIST_ITEMS), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("reveal-column-empty", good(T=TR_HEAD + T1.replace("\n", ",\n") + T2.replace("\n", ",\n")), None, [], 0,
     "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("reveal-web-spa", with_files(web_spa(), **{I: I_HEAD + I1 + I2 + I3 + I4 + I5 + I6,
                                                 T: TR_HEAD.replace(",出すまとまり\n", ",出すまとまり,種類\n") + T1.replace("\n", ",,\n")
                                                 + T2.replace("\n", ",,同じタブ\n") + "T-003,S-002,I-006,,,S-002,,F-002,詳細,\n"}),
     None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    # ---- 陽性対照: 無いまとまり・ボタン（A2）
    ("reveal-group-missing", reveals("無いもの"), None, [], 1, "T-003 出すまとまり: まとまり '無いもの' が遷移元 S-002 の項目に無い", ""),
    ("reveal-group-on-other-screen", reveals("一覧"), None, [], 1, "T-003 出すまとまり: まとまり '一覧' が遷移元 S-002 の項目に無い", ""),
    ("reveal-list-column-group", reveals("明細の一覧", items=LIST_ITEMS), None, [], 1, "T-003 出すまとまり: まとまり '明細の一覧' が遷移元 S-002 の項目に無い", ""),
    ("reveal-other-target", reveals(t3="T-003,S-002,I-006,,,S-001,,F-002,詳細\n"), None, [], 1,
     "T-003 出すまとまり: 遷移元 S-002 と遷移先 S-001 が違う遷移には書かない", ""),
    ("reveal-trigger-not-button", reveals(t3="T-003,S-002,I-003,,,S-002,,F-002,詳細\nT-004,S-002,I-006,,,S-002,,F-002,\n"), None, [], 1,
     "T-003 出すまとまり: きっかけ I-003 は種類 入力 の項目", ""),
    ("reveal-trigger-missing", reveals(t3="T-003,S-002,I-009,,,S-002,,F-002,詳細\nT-004,S-002,I-006,,,S-002,,F-002,\n"), None, [], 1,
     "T-003 きっかけ: I-009 が項目の表に無い", "T-003 出すまとまり: きっかけ"),
    ("reveal-includes-trigger", reveals("操作"), None, [], 1, "T-003 出すまとまり: まとまり '操作' はきっかけのボタン I-006 を含む", ""),
    ("reveal-empty-element", reveals("詳細、"), None, [], 1, "T-003 出すまとまり: 空のまとまりがある", ""),
    ("reveal-duplicate", reveals("詳細、詳細"), None, [], 1, "T-003 出すまとまり: 同じまとまりが 2 つある（詳細）", ""),
    # ---- 未決定
    ("reveal-undecided", reveals("未定（Q-R-002）"), None, [], 3, "未決定 1 件", "違反:"),
    ("reveal-group-undecided", with_files(reveals("詳細"), **{I: I_HEAD + I1 + I2 + I3 + I4 + I5.replace(",詳細,", ",未定（Q-R-002）,") + I6}), None, [], 3,
     "T-003 出すまとまり: まとまり '詳細' が遷移元 S-002 の項目に無いかもしれない", "違反:"),
    # ---- 見出し行: 置き場所（core の列の直後。profile の列の前）
    ("reveal-column-after-type", with_files(web_spa(), **{T: TW_HEAD.replace(",種類\n", ",種類,出すまとまり\n") + T1.replace("\n", ",,\n")
                                                          + T2.replace("\n", ",同じタブ,\n")}),
     None, [], 1, "transitions.csv:1: 見出し行が決まり", ""),
    # 外部の profile が同じ名前の列を足す——その列は外部の profile の列で、押すと出すまとまりの検査を当てない（無いまとまりを書いても 0）
    ("reveal-ext-adds-column", ext(T=TW_HEAD.replace(",種類\n", ",種類,出すまとまり\n") + WT1.replace("\n", ",\n") + WT2.replace("\n", ",無いもの\n")),
     prof({"v1": guide(rows=L_ROWS + "C-5,出すまとまりの列,,列,transitions.csv,出すまとまり,,\n")}), [], 0,
     "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
]
CASES += REVEAL_CASES

# ---- 出す利用者（#1813）——項目の表の任意の列（core の列と入力の形・選択肢の組の後ろ）。照らし先は roles.csv の見出しのロール（試料は 管理者・担当者）
VI_HEAD = I_HEAD.replace(",根拠\n", ",根拠,出す利用者\n")


def viewers(i3: str = "管理者", head: str = VI_HEAD, before: str = "") -> dict[str, object]:
    """出す利用者の列を持つ項目の表。I-003（S-002 の入力）の `出す利用者` が `i3`、ほかの項目は空（だれにも見せる）。`before` は `出す利用者` の前に足すセル。"""
    rows = [r.replace("\n", f",{before}{v}\n") for r, v in ((I1, ""), (I2, ""), (I3, i3), (I4, ""))]
    return good(I=head + "".join(rows))


def viewers_kind(kind: str, i3: str) -> dict[str, object]:
    """`viewers(i3)` の I-003 の `種類`（`入力`）を `kind` にしたもの（#1848）。I-003 のまとまりも `入力` なので、項目名の後ろの `種類` だけを替える。"""
    files = viewers(i3)
    assert files[I].count("顧客名,入力,") == 1
    return {**files, I: files[I].replace("顧客名,入力,", f"顧客名,{kind},")}


VIEWER_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # ---- 陰性対照: 列を持つ表も通る（A4）
    ("viewer-good", viewers(), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("viewer-two", viewers(" 管理者 、担当者"), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("viewer-column-empty", viewers(""), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("viewer-with-inputs", viewers(head=IN_HEAD.replace(",選択肢\n", ",選択肢,出す利用者\n"), before=",,"), None, [], 0,
     "違反 0 件・必須の欄が空 0 件・未決定 0 件・警告 0 件", "違反:"),
    ("viewer-web-spa", with_files(web_spa(), **{I: viewers()[I]}), None, [], 0, "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    # ---- 陽性対照: 一覧に無い利用者（A2）
    ("viewer-missing", viewers("経理"), None, [], 1, "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無い", ""),
    ("viewer-missing-one-of-two", viewers("管理者、経理"), None, [], 1, "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無い", "利用者 管理者"),
    ("viewer-operation-name", viewers("受注の登録"), None, [], 1, "I-003 出す利用者: 利用者 受注の登録 が requirements/roles.csv の見出しのロールに無い", ""),
    # 権限一覧が無い（遷移の 操作 は空にして、遷移の 操作 の違反と分ける）
    ("viewer-roles-absent", {k: v for k, v in with_files(viewers(), **{T: T_HEAD + T1.replace("受注の登録", "") + T2.replace("受注の登録", "")}).items() if k != ROLES},
     None, [], 1, "I-003 出す利用者: 利用者 管理者 を指すが requirements/roles.csv が無い", ""),
    ("viewer-empty-element", viewers("管理者、"), None, [], 1, "I-003 出す利用者: 空の利用者がある", ""),
    ("viewer-duplicate", viewers("管理者、管理者"), None, [], 1, "I-003 出す利用者: 同じ利用者が 2 つある（管理者）", ""),
    # ---- 未決定
    ("viewer-undecided", viewers("未定（Q-R-002）"), None, [], 3, "未決定 1 件", "違反:"),
    ("viewer-role-undecided", with_files(viewers("経理"), **{ROLES: "操作,管理者,未定（Q-R-002）\n受注の登録,可,可\n"}), None, [], 0,
     "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無いかもしれない", "違反:"),
    # ---- 見出し行: 置き場所（入力の形・選択肢の組の後ろ）
    ("viewer-before-inputs", good(I=I_HEAD.replace(",根拠\n", ",根拠,出す利用者,入力の形,選択肢\n") + "".join(r.replace("\n", ",,,\n") for r in (I1, I2, I3, I4))), None, [], 1,
     "screen-items.csv:1: 見出し行が決まり", ""),
    # 外部の profile が同じ名前の列を足す——その列は外部の profile の列で、出す利用者の検査を当てない（一覧に無い利用者を書いても 0）
    ("viewer-ext-adds-column", with_files(ext(), **{I: VI_HEAD + "".join(r.replace("\n", f",{v}\n") for r, v in ((I1, ""), (I2, ""), (I3, "経理"), (I4, "")))}),
     prof({"v1": guide(rows=L_ROWS + "C-6,出す利用者の列,,列,screen-items.csv,出す利用者,,\n")}), [], 0,
     "違反 0 件・必須の欄が空 0 件・未決定 0 件", "違反:"),
    # 決まった行の報告の並び（#1848）——出す利用者の違反は、種類で決まる列（必須）の違反の後ろに出る（種類が決まらない行の呼び出しを足しても変えない）
    ("viewer-order-decided", good(I=VI_HEAD + "".join(r.replace("\n", f",{v}\n") for r, v in (
        (I1, ""), (I2, ""), (I3.replace(",山田,はい,", ",山田,たぶん,"), "経理"), (I4, "")))), None, [], 1,
     "I-003 必須: 必須 'たぶん' は決まった値（はい・いいえ）でない\n違反: requirements/screens/data/screen-items.csv I-003 出す利用者: 利用者 経理 が", ""),
    # ---- 種類が決まらない行（#1848）——出す利用者は種類に依らないので、種類が未決定（印）・空・語彙の外でも当てる
    ("viewer-missing-kind-undecided", viewers_kind("未定（Q-R-002）", "経理"), None, [], 1,
     "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無い", ""),
    ("viewer-missing-kind-empty", viewers_kind("", "経理"), None, [], 1,
     "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無い", ""),
    ("viewer-missing-kind-unknown", viewers_kind("テキスト", "経理"), None, [], 1,
     "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無い", ""),
    ("viewer-empty-element-kind-undecided", viewers_kind("未定（Q-R-002）", "管理者、"), None, [], 1, "I-003 出す利用者: 空の利用者がある", ""),
    ("viewer-duplicate-kind-undecided", viewers_kind("未定（Q-R-002）", "管理者、管理者"), None, [], 1, "I-003 出す利用者: 同じ利用者が 2 つある（管理者）", ""),
    ("viewer-roles-absent-kind-undecided",
     {k: v for k, v in with_files(viewers_kind("未定（Q-R-002）", "管理者"), **{T: T_HEAD + T1.replace("受注の登録", "") + T2.replace("受注の登録", "")}).items() if k != ROLES},
     None, [], 1, "I-003 出す利用者: 利用者 管理者 を指すが requirements/roles.csv が無い", ""),
    # 陰性対照: 正しい出す利用者は、種類が決まらなくても違反にしない（未決定の種類だけが残る）
    ("viewer-good-kind-undecided", viewers_kind("未定（Q-R-002）", "管理者"), None, [], 3, "未決定 1 件", "出す利用者"),
    # 種類が空・語彙の外でも、正しい出す利用者は違反にしない（A2 の残りの 2 つの形。/code-review 2 パス目）
    ("viewer-good-kind-empty", viewers_kind("", "管理者"), None, [], 3, "必須の欄が空: requirements/screens/data/screen-items.csv I-003 種類", "出す利用者"),
    ("viewer-good-kind-unknown", viewers_kind("テキスト", "管理者"), None, [], 1, "I-003 種類: 種類 'テキスト'", "出す利用者"),
    ("viewer-role-undecided-kind-undecided", with_files(viewers_kind("未定（Q-R-002）", "経理"), **{ROLES: "操作,管理者,未定（Q-R-002）\n受注の登録,可,可\n"}), None, [], 3,
     "I-003 出す利用者: 利用者 経理 が requirements/roles.csv の見出しのロールに無いかもしれない", "違反:"),
    # 外部の profile が同じ名前の列を足す——種類が決まらない行にも当てない
    ("viewer-ext-adds-column-kind-undecided", with_files(ext(), **{I: VI_HEAD + "".join(r.replace("\n", f",{v}\n") for r, v in (
        (I1, ""), (I2, ""), (I3.replace("顧客名,入力,", "顧客名,未定（Q-R-002）,"), "経理"), (I4, "")))}),
     prof({"v1": guide(rows=L_ROWS + "C-6,出す利用者の列,,列,screen-items.csv,出す利用者,,\n")}), [], 3,
     "未決定 1 件", "出す利用者"),
]
CASES += VIEWER_CASES

# ---- 親を指すだけの子の画面（#1603）。警告だけで止めない
CHILD_MD = "v1/requirements/screens/order-tab.md"
TAB_ROW = "S-003,受注の明細,tab,S-002,担当者,記入中,,明細を見る,明細の一覧,F-002,,order-tab.md,F-002\n"
PARENT_ONLY = "種別 tab の画面 S-003 の節が親の画面 S-002 の仕様書を指すだけで"
POINT_ID = {h: f"S-002 の仕様書の {h} のとおり" for h in ("7. 状態", "9. 他システム連携", "10. 同時編集", "11. 表示ルール")}


def child(bodies: dict[str, str], row: str = TAB_ROW, **extra: object) -> dict[str, object]:
    return with_files(good(S=S_HEAD + S1 + S2 + row), **{CHILD_MD: doc("S-003", "受注の明細", bodies)}, **extra)


def dialog_child(bodies: dict[str, str]) -> dict[str, object]:
    return with_files(good(S=S_HEAD + S1 + S2 + TAB_ROW.replace(",tab,", ",dialog,"),
                           I=I_HEAD + I1 + I2 + I3 + I4 + "I-005,S-002,操作,3,明細,ボタン,,,,,,,,F-002\n",
                           T=T_HEAD + T1 + T2 + "T-003,S-002,I-005,,,S-003,,F-002\n"),
                      **{CHILD_MD: doc("S-003", "受注の明細", bodies)})


PARENT_ONLY_CASES: list[tuple[str, dict, object, list[str], int, str, str]] = [
    # 陽性対照: 親を指す文の形 3 つ（画面ID・仕様書のファイル名のリンク・`N/A。` の後ろ）と、dialog
    ("parent-only-tab-id", child(POINT_ID), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-tab-link", child({**POINT_ID, "7. 状態": "- **[受注登録](order-new.md#7-状態) と同じ**",
                                    "10. 同時編集": "受注登録（order-new.md）の 10. 同時編集 のとおり．"}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-tab-na", child({**POINT_ID, "9. 他システム連携": "N/A。S-002 のとおり"}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-dialog", dialog_child(POINT_ID), None, [], 0,
     "種別 dialog の画面 S-003 の節が親の画面 S-002 の仕様書を指すだけで", "違反:"),
    # 陰性対照: この画面だけの文がある・論点がある・子の種別でない・指す節が無い・指す先が親でない・終わりが違う
    ("parent-only-own-section", child({**POINT_ID, "7. 状態": "明細の行が無いときは「明細はありません」と出す"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-own-sentence", child({**POINT_ID, "7. 状態": "S-002 のとおり。明細の行が無いときは空の表を出す"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-open-qa", child({**POINT_ID, "未決の論点": "- 確認の本文（Q-R-002）"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-open-marker", child({**POINT_ID, "未決の論点": "- 確認の本文は 未定"}), None, [], 3, "未決定", PARENT_ONLY),
    ("parent-only-not-child", child(POINT_ID, row=TAB_ROW.replace(",tab,", ",detail,")), None, [], 1, "S-003", "の節が親の画面"),
    ("parent-only-template", child({}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-other-screen", child({**POINT_ID, "11. 表示ルール": "S-001 のとおり"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-id-boundary", child({**POINT_ID, "11. 表示ルール": "S-0020 のとおり"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-other-ending", child({**POINT_ID, "11. 表示ルール": "S-002 を見る"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    # 1 パス目の指摘の形（#1603）: Issue の書き方（ID もファイル名も無い）・`_` のあるファイル名・括弧・全角・名前の前後の境目・`。` で分けた文・小見出し
    ("parent-only-issue-form", child({h: f"親の画面の仕様書の {h} のとおり" for h in POINT_ID}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-underscore", with_files(
        good(S=S_HEAD + S1 + S2.replace("order-new.md", "order_new.md") + TAB_ROW, NEW_MD=None),
        **{"v1/requirements/screens/order_new.md": doc("S-002", "受注登録"),
           CHILD_MD: doc("S-003", "受注の明細", {h: f"[受注登録](order_new.md) と同じ" for h in POINT_ID})}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-paren", child({**POINT_ID, "7. 状態": "（S-002 のとおり）"}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-fullwidth", child({**POINT_ID, "7. 状態": "Ｓ－００２ のとおり"}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-subheading", child({**POINT_ID, "7. 状態": "### 補足\n\nS-002 のとおり"}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-dash-suffix", child({**POINT_ID, "11. 表示ルール": "S-002-1 のとおり"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-prefix", child({**POINT_ID, "11. 表示ルール": "XS-002 のとおり"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-split", child({**POINT_ID, "7. 状態": "題は「出力の確認」。S-002 のとおり"}), None, [], 0, "警告 0 件", PARENT_ONLY),
    # 2 パス目の指摘の形（#1603）: 親を指す言葉は仕様書まで言う形だけ・`N/A（…）`・コメントの中の印・全角の番号・指す節が無い
    ("parent-only-child-sentence", child({h: "閉じると親の画面に戻り、表示は開く前と同じ" for h in POINT_ID}), None, [], 0, "警告 0 件", PARENT_ONLY),
    ("parent-only-na-paren", child({**POINT_ID, "7. 状態": "N/A（S-002 のとおり）"}), None, [], 0, PARENT_ONLY, "違反:"),
    ("parent-only-comment-marker", child({**POINT_ID, "未決の論点": "<!-- 未定 -->\nN/A。無い"}), None, [], 3, "未決定", PARENT_ONLY),
    ("parent-only-fullwidth-qa", child({**POINT_ID, "未決の論点": "- 確認の本文（Ｑ－Ｒ－００２）"}), None, [], 0, "", PARENT_ONLY),
    ("parent-only-no-pointing", child({h: MARK for h in POINT_ID}), None, [], 1, "が空", PARENT_ONLY),
]
CASES += PARENT_ONLY_CASES


failures: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if not cond:
        failures.append(f"{name}{': ' + detail if detail else ''}")


def assert_in_tmp(path: Path) -> None:
    resolved = path.resolve()
    assert REAL_REPO not in resolved.parents and resolved != REAL_REPO, f"実リポジトリの中を触ろうとした: {path}"


def copy_spec_loop(dest: Path, name: str = "spec-loop", version: str | None = None) -> Path:
    assert_in_tmp(dest)
    for part in (".claude-plugin", "scripts"):
        shutil.copytree(SPEC_LOOP / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
    manifest = json.loads((dest / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    manifest["name"] = name
    if version is not None:
        manifest["version"] = version
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return dest


def copy_plugin(source: Path, dest: Path) -> Path:
    assert_in_tmp(dest)
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


def build_profile_repo(root: Path, tags: dict[str, dict[str, str]], env: dict[str, str]) -> None:
    """外部の profile のリポジトリ（本物の git）。タグの順にファイルを全部置き直してコミットし、タグを付ける。"""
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
            path.write_text(body, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", tag)
        git("tag", tag)


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


NUMBER = re.compile(r"(?<![A-Za-z0-9-])[QD]-(?:[RSFD]-)?[0-9]{3,}")


def run_one(plugin: Path, sibling: Path, case_dir: Path, case) -> tuple[int, str]:
    name, files, how, args, _, _, _ = case
    assert_in_tmp(case_dir)
    docs = case_dir / "docs"
    docs.mkdir(parents=True)
    for rel, body in files.items():
        path = docs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    home = case_dir / "home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "SCREEN_SPEC_SPEC_LOOP", "SPEC_PROFILE_CLONE")
           and not k.startswith("GIT_")}
    env["HOME"] = str(home)
    script = plugin / "scripts" / TARGET
    extra: list[str] = []
    cwd = case_dir
    if how is not None:
        kind = how[0]
        if kind == "profile":
            # 外部の profile のリポジトリ（#1458）。タグごとにファイルを全部置き直してコミットし、タグを付ける。
            # 走らせる場所（cwd）は案件の根（docs の親）と別にする——`CLAUDE.md` を docs の親で探すことを見る
            options = how[1]
            guide_repo = case_dir / "guide"
            build_profile_repo(guide_repo, options["tags"], env)
            if options.get("claude_md", True):
                (case_dir / "CLAUDE.md").write_text("# 案件\n\n外部の profile の clone: org/guide guide\n", encoding="utf-8")
            if options.get("env"):
                env["SPEC_PROFILE_CLONE"] = str(guide_repo)
            if options.get("drop_ext"):
                old = copy_spec_loop(case_dir / "old-spec-loop")
                (old / "scripts" / "external-profile.py").unlink()
                extra = ["--spec-loop", str(old)]
            cwd = case_dir / "elsewhere"
            cwd.mkdir()
        elif kind == "version":
            extra = ["--spec-loop", str(copy_spec_loop(case_dir / "alt-spec-loop", version=how[1]))]
        elif kind == "name":
            extra = ["--spec-loop", str(copy_spec_loop(case_dir / "alt-spec-loop", name=how[1]))]
        elif kind == "env-name":
            env["SCREEN_SPEC_SPEC_LOOP"] = str(copy_spec_loop(case_dir / "alt-spec-loop", name=how[1]))
        elif kind == "alone":
            script = copy_plugin(plugin, case_dir / "alone" / "screen-spec") / "scripts" / TARGET
        elif kind == "cache":
            config = case_dir / "config"
            cache = config / "plugins" / "cache" / "market"
            script = copy_plugin(plugin, cache / "screen-spec" / "0.1.0") / "scripts" / TARGET
            installed = copy_spec_loop(cache / "spec-loop" / how[1], version=how[1])
            copy_spec_loop(cache / "spec-loop" / "0.99.9", version="0.99.9")  # 名指されていない版（積み上がったキャッシュ）
            (config / "plugins" / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {
                "spec-loop@market": [{"scope": "user", "installPath": str(installed), "version": how[1]}],
                "spec-loop@other-market": [{"scope": "user", "installPath": str(cache / "spec-loop" / "0.99.9"), "version": "0.99.9"}],
            }}), encoding="utf-8")
            env["CLAUDE_CONFIG_DIR"] = str(config)
    if args == ["<none>"]:
        argv: list[str] = []
    elif args == ["<missing>"]:
        argv = [str(case_dir / "nowhere")]
    else:
        argv = [str(docs), *args]
    # design-system を読み込まないこと（#1606 の A10）——プラグインの隣に、読み込まれたら印を書く偽の design-system を置く。
    # 印は下の「書かない」の確かめ（読み込んだプラグインの写しのスナップショット）が拾う
    trap = sibling.parent / "design-system" / "scripts"
    if not trap.is_dir():
        trap.mkdir(parents=True)
        for name in ("check-design-system.py", "build-outputs.py", "domain-rules.py", "design-sources.py"):
            (trap / name).write_text("from pathlib import Path\n(Path(__file__).resolve().parents[2] / 'design-system-loaded').write_text('x')\n", encoding="utf-8")
    # 書かないことは、正本だけでなく走らせた場所（cwd）と、読み込む spec-loop・screen-spec の写し（`__pycache__`）でも見る
    watched = (case_dir, sibling.parent)
    before = [snapshot(root) for root in watched]
    proc = subprocess.run([sys.executable, "-I", str(script), *argv, *extra], capture_output=True, text=True, cwd=cwd, env=env)
    out = proc.stdout + proc.stderr
    if [snapshot(root) for root in watched] != before:
        out += "\n<<正本か走らせた場所か読み込んだプラグインにファイルを書いた>>"
    written = "".join(b.decode("utf-8", "replace") if isinstance(b, bytes) else b for b in files.values())
    invented = sorted({n for n in NUMBER.findall(out) if n not in written})
    if invented:
        out += f"\n<<正本に無い Q&A の番号を出した: {invented}>>"
    return proc.returncode, out


def as_expected(case, result: tuple[int, str]) -> bool:
    _, _, _, _, code, text, absent = case
    return (result[0] == code and text in result[1] and not (absent and absent in result[1])
            and "Traceback" not in result[1] and "<<" not in result[1])


def run_cases(plugin: Path, sibling: Path, work: Path, only: str | None = None) -> dict[str, tuple[int, str]]:
    return {case[0]: run_one(plugin, sibling, work / f"case{i}", case) for i, case in enumerate(CASES) if only is None or case[0] == only}


# (名前, 壊す前, 壊した後, 殺す試料)
MUTATIONS: list[tuple[str, str, str, str]] = [
    ("辿り始めを全部の画面にする", "reached = walk(entries)", "reached = set(screens)", "unreachable-screen"),
    ("入口が無いのを見ない", "        if not entries:\n", "        if False:\n", "no-entry"),
    ("タブを親から辿らない", "edges.get(here, []) + children.get(here, [])", "edges.get(here, [])", "good-tab-reached-by-parent"),
    ("遷移の無いボタンを見ない", "if row.get(\"種類\") == BUTTON and key not in triggered:", "if False:", "button-without-transition"),
    ("きっかけの画面を見ない", "elif row.get(\"遷移元\") and items[trigger].get(\"画面ID\") not in (None, row[\"遷移元\"]):", "elif False:",
     "trigger-on-other-screen"),
    ("きっかけの項目が在るかを見ない", "if trigger not in items:", "if False:", "trigger-missing-item"),
    ("遷移が指す画面を見ない", "if value and value not in screens:", "if False:", "transition-to-missing"),
    ("説明の既定を見ない", "            if explain_problem:\n", "            if False:\n", "explain-unknown"),
    ("説明の既定の違反で表の検査を止める", "        _, explain_problem = self.explain_setting(whole)\n",
     "        _, explain_problem = self.explain_setting(whole)\n        if explain_problem:\n            self.report.violations.append(explain_problem)\n            explain_problem = None\n",
     "explain-unknown-tables-still-checked"),
    ("説明の既定の値を見ない", "        if values[0] not in EXPLAIN_VALUES:\n", "        if False:\n", "explain-unknown"),
    ("説明の既定の空の行を数えない", "        if len(values) >= 2 and any(values):\n            return None, f", "        if len([v for v in values if v]) >= 2:\n            return None, f", "explain-empty-and-valued"),
    ("説明の既定の空の行だけでも止める", "        if len(values) >= 2 and any(values):\n            return None, f", "        if len(values) >= 2:\n            return None, f", "explain-two-empty-ok"),
    ("項目が指す画面を見ない", "if screen and screen not in screens:", "if False:", "item-on-missing-screen"),
    ("表に無い Q&A を警告にする", "self.report.violations.append(f\"{where}: Q&A {number} が Q&A 表に無い\")",
     "self.report.warnings.append(f\"{where}: Q&A {number} が Q&A 表に無い\")", "qa-missing"),
    ("消した Q&A を違反にする", "if number in self.removed:", "if False:", "qa-removed-warns"),
    ("回答のある行を警告しない", "elif row.get(\"回答\") != self.qa.NO_ANSWER:", "elif False:", "qa-reflected-warns"),
    ("内部の Q&A 表を引かない", "self.all_qa = {**whole.qa, **whole.internal}", "self.all_qa = dict(whole.qa)", "good-internal-qa"),
    ("散文の Q&A の番号を見ない", "            self.references(where, line)\n", "            pass\n", "qa-missing-in-prose"),
    ("根拠の機能の番号を見ない", "for match in self.feature_number.finditer(decided[\"根拠\"]):", "for match in []:", "feature-number-in-basis-missing"),
    ("成果物の表に在るかを見ない", "elif value not in known:", "elif False:", "feature-missing"),
    ("成果物の表が無いのを見ない", "if known is None:", "if False:", "features-absent"),
    ("遷移の操作を見ない", "            if operation:\n", "            if False:\n", "role-missing"),
    ("帳票を見ない", "for value in self.split(row.get(\"帳票\")):", "for value in []:", "report-missing"),
    ("未決定の印を数えない", "        if hits:\n", "        if False:\n", "marker-in-table"),
    ("起票の候補を出さない", "if not self.qa_number.search(value):", "if False:", "marker-without-number"),
    ("⚠️ だけを警告しない", "if any(sign in value for sign in WARNING_SIGNS):", "if False:", "warning-sign-only"),
    ("印のあるセルも値の決まりに当てる", "                self.undecided_cells.add((path, key, name))\n                continue\n",
     "                self.undecided_cells.add((path, key, name))\n", "marker-skips-reference"),
    ("散文の未決定の印を見ない", "            self.marked(where, line)\n", "            pass\n", "marker-in-prose"),
    ("空の節を見ない", "self.report.violations.append(f\"{path}:{at + 1}: 節 ## {heading} が空", "None and (f\"{path}:{at + 1}: 節 ## {heading} が空", "prose-empty-section"),
    ("理由の無い N/A を見ない", "self.report.violations.append(f\"{path}:{at + 1}: 節 ## {heading} が N/A だけ", "None and (f\"{path}:{at + 1}: 節 ## {heading} が N/A だけ",
     "prose-na-without-reason"),
    ("N/A の強調を理由に数える", "DECORATION.sub(\"\", LIST_MARK.sub(\"\", content))", "LIST_MARK.sub(\"\", content)", "prose-na-emphasis"),
    ("N/A の箇条書きの印を理由に数える", "DECORATION.sub(\"\", LIST_MARK.sub(\"\", content))", "DECORATION.sub(\"\", content)", "prose-na-list-mark"),
    ("散文の節の表を出す印を中身に数える", "if tabled and TABLE_MARK in body:", "if TABLE_MARK in body:", "prose-mark-in-prose-section"),
    ("散文の節の表を出す印を中身に数える（コメントを外さない）", "HEADING_LINE.sub(\"\", COMMENT.sub(\"\", body))", "HEADING_LINE.sub(\"\", body)",
     "prose-mark-in-prose-section"),
    ("無い節を見ない", "            if name not in found:\n", "            if False:\n", "prose-missing-section"),
    ("節の順を見ない", "if [found[name] for name in order] != sorted(found[name] for name in order):", "if False:", "prose-order"),
    ("重なる節を見ない", "            if heading in found:\n", "            if False:\n", "prose-duplicate-section"),
    ("コードブロックの中の見出しを数える", "opened = FENCE.match(line.lstrip())\n            if fence is not None:\n", "opened = None\n            if fence is not None:\n", "heading-in-fence"),
    ("最初の見出しの画面ID を見ない", "if title is None or key not in title[2]:", "if title is None:", "prose-title-without-id"),
    ("無い仕様書を見ない", "self.report.violations.append(f\"{SCREENS} {key} 仕様書: {path} が無い\")", "pass", "prose-file-missing"),
    # ---- 外部の profile（#1458）
    ("語彙の外の値を見ない", "                    if value not in values:\n", "                    if False:\n", "ext-vocab-outside"),
    ("語彙を N/A。実現方式が未定 のセルにも当てる", "                    if not value or undecided_profile(value):\n                        continue\n",
     "                    if not value:\n                        continue\n", "ext-vocab-undecided-na"),
    ("語彙を項目の表に当てない", "{SCREENS: screens, ITEMS: items, TRANSITIONS: transitions}", "{SCREENS: screens, ITEMS: {}, TRANSITIONS: transitions}", "ext-vocab-items"),
    ("既定と違う値の根拠を見ない", "if not self.qa_number.search(whole.tables[SCREENS][key].get(\"根拠\", \"\")):", "if False:", "ext-default-no-basis"),
    ("既定と違う値は根拠があっても違反にする", "if not self.qa_number.search(whole.tables[SCREENS][key].get(\"根拠\", \"\")):", "if True:", "ext-default-with-basis"),
    ("既定と同じ値も違反にする", "if not value or undecided_profile(value) or value == default:", "if not value or undecided_profile(value):", "ext-good"),
    ("既定を種別で引かない", "                if row.get(\"種別\") != kind:\n", "                if False:\n", "ext-good"),
    ("重ねる先を照らさない", "        if layer.base != self.profile:\n", "        if False:\n", "ext-base-mismatch"),
    ("未設定 に重ねさせる", "        if self.profile not in PROFILES:\n            raise Stop(", "        if False:\n            raise Stop(", "ext-base-unset-both"),
    ("足す列を行の ID の順にする", "        for target, column, rid in uses:\n",
     "        ids = {(tables.get(row[\"表\"].strip()), row[\"列\"].strip()): r for r, row in layer.rows.items()}\n"
     "        for t in external.columns:\n            external.columns[t].sort(key=lambda c: ids.get((t, c), \"\"))\n"
     "        for target, column, rid in uses:\n", "ext-two-columns-order"),
    ("足す列を行の ID の順にする（ファイルの中）", "        for target, column, rid in uses:\n",
     "        ids = {(tables.get(row[\"表\"].strip()), row[\"列\"].strip()): r for r, row in layer.rows.items()}\n"
     "        for t in external.columns:\n            external.columns[t].sort(key=lambda c: ids.get((t, c), \"\"))\n"
     "        for target, column, rid in uses:\n", "ext-two-columns-order-in-file"),
    ("空の値の行を数えない", "== key]\n        if not values:", "== key]\n        values = [v for v in values if v]\n        if not values:", "ext-setting-empty-and-valued"),
    ("足す列を宣言の逆の順にする", "external.columns[target].append(column)", "external.columns[target].insert(0, column)", "ext-two-columns-order"),
    ("足す列を名前の順にする", " + added.get(path, [])\n                        for path in TABLES}", " + sorted(added.get(path, []))\n                        for path in TABLES}", "ext-two-columns-order-in-file"),
    ("足す列を見出し行に求めない", " + added.get(path, [])", "", "ext-good"),
    ("案件の根を docs の親にしない", "clone, source = ext.find_clone(repo, project=self.docs.resolve().parent)", "clone, source = ext.find_clone(repo, project=None)", "ext-good"),
    ("形式の版の範囲を変える", "EXTERNAL_RANGE = (\"1\", \"2\")", "EXTERNAL_RANGE = (\"1\", \"3\")", "ext-version-out"),
    ("設定の行が 2 つあっても通す", "        if len(values) >= 2 and any(values):  #", "        if False:  #", "ext-setting-two"),
    ("設定の行の形を見ない", "if len(parts) != 3 or not EXTERNAL_REPO.fullmatch(parts[0]):", "if len(parts) != 3:", "ext-setting-bad-repo"),
    ("空の行だけが 2 つでも違反にする", "        if len(values) >= 2 and any(values):  #", "        if len(values) >= 2:  #", "ext-setting-two-empty"),
    ("空の行が先だと値つきの行を数えない", "        if len(values) >= 2 and any(values):  #", "        if len(values) >= 2 and bool(values[0]):  #", "ext-setting-valued-after-empty"),
    ("設定の空の値を外さない", "        if not values[0]:\n            return None\n", "", "ext-setting-empty"),
    ("spec-loop に読む部分が無いのを見ない", "        if not path.is_file():\n", "        if False:\n", "ext-old-spec-loop"),
    ("検査の中で止めたのを 4 にしない", "    except Stop as e:\n        print(f\"止めた: {e}\", file=sys.stderr)\n        return 4\n    except Unreadable as e:",
     "    except Unreadable as e:", "ext-base-mismatch"),
    ("画面の層の後ろの列を見ない", "            if tuple(row)[len(ext.LAYER_HEAD):] != EXTERNAL_COLUMNS:\n", "            if False:\n", "ext-bad-tail-columns"),
    ("画面の層の表を見ない", "            if table not in tables:\n", "            if False:\n", "ext-bad-table"),
    ("画面の層の空の列を見ない", "            if not column:\n", "            if False:\n", "ext-empty-column"),
    ("既に在る列を足させる", "                if column in COLUMNS[target] + builtin.get(target, []) + external.columns[target]:\n", "                if False:\n", "ext-add-existing"),
    ("語彙の空の値を見ない", "                if not value:\n                    raise Stop(f\"{where}: 語彙の値が空\")", "                if False:\n                    raise Stop(f\"{where}: 語彙の値が空\")",
     "ext-vocab-empty-value"),
    ("既定を screens.csv のほかにも書かせる", "                if target != SCREENS:\n", "                if False:\n", "ext-default-not-screens"),
    ("既定の種別を見ない", "                if screen_kind not in SCREEN_KINDS:\n", "                if False:\n", "ext-default-bad-kind"),
    ("既定の空の値を見ない", "                if not value:\n                    raise Stop(f\"{where}: 既定の値が空\")", "                if False:\n                    raise Stop(f\"{where}: 既定の値が空\")",
     "ext-default-empty-value"),
    ("既定の重なりを見ない", "                if (column, screen_kind) in external.defaults:\n", "                if False:\n", "ext-default-duplicate"),
    # ---- 既定の値がその列に書けない値（#1571）
    ("既定を語彙に照らさない", "if vocab is not None and value not in vocab:", "if False:", "ext-default-outside-vocab"),
    ("語彙の無い列の既定も語彙で止める", "if vocab is not None and value not in vocab:", "if value not in (vocab or ()):", "ext-default-no-vocab-column"),
    ("既定を決まった値に照らさない", "if fixed is not None and value not in fixed:", "if False:", "ext-default-status-outside"),
    ("決まった値の無い列の既定も止める", "if fixed is not None and value not in fixed:", "if value not in (fixed or ()):", "ext-default-no-vocab-column"),
    ("語彙の在る列の既定を決まった値に照らさない", "if fixed is not None and value not in fixed:", "if fixed is not None and vocab is None and value not in fixed:",
     "ext-default-status-vocab-outside-fixed"),
    ("既定を読んだ行より前の語彙だけで照らす", "            vocab = external.vocab.get(SCREENS, {}).get(column)\n",
     "            vocab = [r[\"値\"].strip() for k, r in layer.rows.items() if list(layer.rows).index(k) < list(layer.rows).index(rid)"
     " and r[\"種類\"].strip() == EXTERNAL_VOCAB and r[\"表\"].strip() == \"screens.csv\" and r[\"列\"].strip() == column] or None\n",
     "ext-vocab-after-default-outside"),
    # ---- 決まった値の列の語彙と決まった値の共通部分が空（#1581）
    ("語彙と決まった値の共通部分を見ない", "if values is not None and not set(values) & set(fixed):", "if False:", "ext-status-vocab-disjoint"),
    ("語彙の全部が決まった値に在ることを求める", "if values is not None and not set(values) & set(fixed):",
     "if values is not None and not set(values) <= set(fixed):", "ext-status-vocab-overlap"),
    ("語彙の無い決まった値の列も止める", "if values is not None and not set(values) & set(fixed):", "if not set(values or ()) & set(fixed):", "ext-good"),
    ("語彙の行を読むたびに共通部分を照らす", "external.vocab.setdefault(target, {}).setdefault(column, []).append(value)\n",
     "external.vocab.setdefault(target, {}).setdefault(column, []).append(value)\n"
     "                if target == SCREENS and column in SCREEN_FIXED and not set(external.vocab[target][column]) & set(SCREEN_FIXED[column]):\n"
     "                    raise Stop(\"早すぎる照合\")\n", "ext-status-vocab-overlap-disjoint-first"),
    ("種別の列の語彙を照らさない", "        for column, fixed in SCREEN_FIXED.items():\n", "        for column, fixed in [(\"ステータス\", STATUSES)]:\n", "ext-kind-vocab-disjoint"),
    ("語彙の行の ID を 1 つだけ名指す", " and tables.get(row[\"表\"].strip()) == SCREENS and row[\"列\"].strip() == column)",
     " and tables.get(row[\"表\"].strip()) == SCREENS and row[\"列\"].strip() == column and r == \"S-1\")", "ext-status-vocab-disjoint-two"),
    ("種別の列の既定を種別と比べない", "if column == \"種別\" and value != screen_kind:", "if False:", "ext-default-kind-mismatch"),
    ("種別の列の既定が種別と同じでも止める", "if column == \"種別\" and value != screen_kind:", "if column == \"種別\":", "ext-default-kind-same"),
    ("決まりに無い種類を通す", "raise Stop(f\"{where}: 種類 {kind!r}", "None and (f\"{where}: 種類 {kind!r}", "ext-bad-kind"),
    ("どこにも無い列の語彙を通す", "            if column not in COLUMNS[target] + builtin.get(target, []) + external.columns[target]:\n", "            if False:\n", "ext-vocab-unknown-column"),
    ("足した列を全部読む前に語彙の列を照らす", "                uses.append((target, column, rid))\n            elif kind == EXTERNAL_DEFAULT:",
     "                if column not in COLUMNS[target] + builtin.get(target, []) + external.columns[target]:\n                    raise Stop(\"早すぎる照合\")\n                uses.append((target, column, rid))\n            elif kind == EXTERNAL_DEFAULT:",
     "ext-vocab-after-add"),
    # ---- デザインシステム（#1606）
    ("見出しの空の行を飛ばさない", 'next((r for r in csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline="")) if r), [])',
     'next(csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline="")), [])', "ds-blank-first-line"),
    ("design-system のスクリプトを読み込む", '        ext = self.external_module("デザインシステムを")\n',
     '        ext = self.external_module("デザインシステムを")\n        _load("ds_trap", PLUGIN_ROOT.parent / "design-system" / "scripts" / "check-design-system.py")\n', "ds-good"),
    ("デザインシステムを読まない", "        design = self.read_design(whole)\n", "        design = None\n", "ds-outside"),
    ("部品の語彙を照らさない", "            if value and value not in design.ids and value not in design.names:\n", "            if False:\n", "ds-outside"),
    ("部品の ID を受けない", "            if value and value not in design.ids and value not in design.names:\n",
     "            if value and value not in design.names:\n", "ds-good"),
    ("部品の名前を受けない", "            if value and value not in design.ids and value not in design.names:\n",
     "            if value and value not in design.ids:\n", "ds-good"),
    ("部品の名前に要約を入れる", "            if row[DESIGN_NAME].strip():\n                design.names.add(row[DESIGN_NAME].strip())\n",
     "            design.names.add(row[\"要約\"].strip())\n            if row[DESIGN_NAME].strip():\n                design.names.add(row[DESIGN_NAME].strip())\n", "ds-summary-not-vocab"),
    ("部品の列を見出し行に求めない", "        added[ITEMS].append(COMPONENT_COLUMN)\n    return added", "    return added", "ds-header-missing"),
    ("部品の列を名指さなくても求める", "    if design:\n        if COMPONENT_COLUMN in added[ITEMS]:", "    if True:\n        if COMPONENT_COLUMN in added[ITEMS]:", "good"),
    ("外部の profile の部品の列との重なりを見ない", "        if COMPONENT_COLUMN in added[ITEMS]:\n", "        if False:\n", "ds-ext-adds-component"),
    ("デザインシステムの層の後ろの列を見ない", "            if tuple(head[len(ext.LAYER_HEAD):]) != DESIGN_COLUMNS:\n", "            if False:\n", "ds-bad-tail-no-rows"),
    ("デザインシステムを読めないのを止めない", "            raise Stop(f\"{design.label} を読めない: {e}\") from None\n        except Exception as e:",
     "            return design\n        except Exception as e:", "ds-tag-missing"),
    ("デザインシステムの層の名前を変える", "DESIGN_LAYER = \"部品\"", "DESIGN_LAYER = \"画面\"", "ds-good"),
    ("デザインシステムの形式の版の範囲を変える", "DESIGN_RANGE = (\"1\", \"2\")", "DESIGN_RANGE = (\"1\", \"3\")", "ds-version-out"),
    ("デザインシステムの案件の根を docs の親にしない", "clone, design.source = ext.find_clone(repo, project=self.docs.resolve().parent)",
     "clone, design.source = ext.find_clone(repo, project=None)", "ds-good"),
    ("タグの形を警告しない", "        if not RELEASE_TAG.fullmatch(design.tag):\n", "        if False:\n", "ds-tag-not-release"),
    ("release のタグも警告する", "        if not RELEASE_TAG.fullmatch(design.tag):\n", "        if True:\n", "ds-good-quiet"),
    # ---- 既定の答え（#1459）
    ("答えの行を種類として読まない", "            if kind == EXTERNAL_ANSWER:\n                self.read_answer(external, rid, row, where)\n                continue\n", "", "ans-shared"),
    ("答えを候補に出さない", "        self.answer_candidates(external, whole)\n", "", "ans-shared"),
    ("共有の候補にリンクを付けない", "text = f\"推奨: {summary}（{external.label} の行 {rid}・{link}）\"", "text = f\"推奨: {summary}（{external.label} の行 {rid}）\"", "ans-shared"),
    ("決める人で分けない", "        targets = builtin[\"deciders\"][item]\n", "        targets = (SHARED_QA,)\n", "ans-internal"),
    ("決める人の部分で絞らない", "            targets = tuple(t for t in targets if DECIDED_BY[t] == value)\n", "", "ans-narrowed"),
    ("決める人が 2 人の項目を片方にする", "        targets = builtin[\"deciders\"][item]\n", "        targets = builtin[\"deciders\"][item][:1]\n", "ans-both-internal"),
    ("共有と内部の Q&A 表を取り違える", "rows = whole.qa if target == SHARED_QA else whole.internal", "rows = whole.internal if target == SHARED_QA else whole.qa", "ans-suppressed-other-table"),
    ("起票した跡を見ない", "            if any(mention.search(r.get(\"質問\") or \"\") for r in rows.values()):\n", "            if False:\n", "ans-suppressed-shared"),
    ("内部の起票した跡を見ない", "rows = whole.qa if target == SHARED_QA else whole.internal", "rows = whole.qa", "ans-suppressed-internal"),
    ("行の ID の境目を見ない", "mention = re.compile(rf\"(?<![A-Za-z0-9_-]){re.escape(rid)}(?![A-Za-z0-9_-])\")", "mention = re.compile(re.escape(rid))", "ans-id-boundary"),
    ("答えの表を見ない", "        if table not in places:\n", "        if False:\n", "ans-bad-table"),
    ("答えの項目を見ない", "        if item not in places[table]:\n", "        if False:\n", "ans-not-item"),
    ("小見出しの置き場所を見ない", "places.update({place: builtin[part] for place, part in ANSWER_PLACES.items()})",
     "places.update({place: builtin[\"screen\"] + builtin[\"common\"] for place in ANSWER_PLACES})", "ans-wrong-place"),
    ("答えの空の列を見ない", "        if not item:\n            raise Stop(f\"{where}: 列が空\")", "        if False:\n            raise Stop(f\"{where}: 列が空\")", "ans-empty-item"),
    ("答えの空の要約を見ない", "        if not summary:\n", "        if False:\n", "ans-empty-summary"),
    ("答えの空のリンクを見ない", "        if not link:\n", "        if False:\n", "ans-empty-link"),
    ("決まりに無い答えの値を通す", "            if value not in DECIDED_BY.values():\n", "            if False:\n", "ans-bad-value"),
    ("決めない人の値を通す", "            if not targets:\n", "            if False:\n", "ans-value-not-decider"),
    ("内部の候補にもう一方の表の跡も当てる", "rows = whole.qa if target == SHARED_QA else whole.internal", "rows = whole.qa if target == SHARED_QA else {**whole.qa, **whole.internal}",
     "ans-suppressed-other-table-internal"),
    ("答えの欄の制御文字を見ない", "            if any(unicodedata.category(ch).startswith(\"C\") or unicodedata.category(ch) in LINE_BREAKING for ch in text):\n", "            if False:\n", "ans-newline-summary"),
    ("行の区切りの文字を通す", "LINE_BREAKING = (\"Zl\", \"Zp\")", "LINE_BREAKING = ()", "ans-linesep-summary"),
    ("リンクの行の区切りを通す", "LINE_BREAKING = (\"Zl\", \"Zp\")", "LINE_BREAKING = (\"Zl\",)", "ans-linesep-link"),
    ("ID の制御文字を見ない", "            if any(unicodedata.category(ch).startswith(\"C\") or unicodedata.category(ch) in LINE_BREAKING for ch in text):\n",
     "            if name != \"ID\" and any(unicodedata.category(ch).startswith(\"C\") for ch in text):\n", "ans-newline-id"),
    ("表・列・値の番号の形を見ない", "(\"表\", table), (\"列\", item), (\"値\", value)):", "):", "ans-qa-number-value"),
    ("表の番号の形を見ない", "(\"表\", table), (\"列\", item)", "(\"列\", item)", "ans-qa-number-table"),
    ("列の番号の形を見ない", "(\"表\", table), (\"列\", item)", "(\"表\", table)", "ans-qa-number-item"),
    ("起票した跡を質問のほかの欄でも見る", "if any(mention.search(r.get(\"質問\") or \"\") for r in rows.values()):", "if any(mention.search(\" \".join(str(v) for v in r.values())) for r in rows.values()):", "ans-id-in-answer"),
    ("答えの欄の Q&A の番号の形を見ない", "            if self.qa_number.search(text):\n", "            if False:\n", "ans-qa-number-summary"),
    ("答えの ID の番号の形を出す", "at = f\"{external.label} の答えの行\" if name == \"ID\" else where", "at = where", "ans-qa-number-id"),
    ("答えの重なりを見ない", "            if (item, target) in external.answers:\n", "            if False:\n", "ans-duplicate"),
    ("答えの重なりを項目だけで見る", "            if (item, target) in external.answers:\n", "            if any(k[0] == item for k in external.answers):\n", "ans-split-ok"),
    ("表から指されない仕様書を見ない", "elif name not in referenced:", "elif False:", "prose-orphan"),
    ("common.md を表から指されない仕様書に数える", "            if name == COMMON:\n", "            if False:\n", "prose-common-not-orphan"),
    ("仕様書を 2 つの画面が指すのを見ない", "elif document in documents:", "elif False:", "doc-shared"),
    ("版の範囲を見ない", "if not (SPEC_LOOP_MIN <= version < SPEC_LOOP_BELOW):", "if False:", "spec-loop-too-old"),
    ("上限を含める", "SPEC_LOOP_MIN <= version < SPEC_LOOP_BELOW", "SPEC_LOOP_MIN <= version <= SPEC_LOOP_BELOW", "spec-loop-too-new"),
    ("名指しが spec-loop かを見ない", "if not is_spec_loop(root):", "if False:", "spec-loop-named-not-spec-loop"),
    ("環境変数を読まない", "(SPEC_LOOP_ENV, os.environ.get(SPEC_LOOP_ENV) or None)", "(SPEC_LOOP_ENV, None)", "spec-loop-env-not-spec-loop"),
    ("隣の spec-loop を探さない", "    if is_spec_loop(sibling):\n", "    if False:\n", "good"),
    ("キャッシュの記録を読まない", "chosen = project if project else user", "chosen = []", "spec-loop-from-cache"),
    ("キャッシュのマーケットプレイスを見ない", "f\"{SPEC_LOOP_NAME}@{market}\"", "f\"{SPEC_LOOP_NAME}@other-market\"", "spec-loop-from-cache-too-old"),
    ("表をまたいだ番号の重なりを見ない", "for key in sorted(set(keys_a) & set(keys_b)):", "for key in []:", "key-overlap"),
    ("見出し行を見ない", "elif whole.headers[path] != self.columns[path]:", "elif False:", "header-wrong"),
    ("揃っていない表を見ない", "self.report.violations.append(f\"{path}: 表が無い（3 つの表は揃えて置く。行が無くても見出し行は置く）\")", "pass", "table-missing"),
    ("種別を見ない", "self.one_of(f\"{where} 種別\", kind, SCREEN_KINDS, \"種別\")", "None", "kind-invalid"),
    ("ステータスを見ない", "self.one_of(f\"{where} ステータス\", row.get(\"ステータス\"), STATUSES, \"ステータス\")", "None", "status-invalid"),
    ("親画面を書いてはならない種別を見ない", "self.must_be_empty(f\"{where} 親画面\", parent, f\"種別 {kind} の画面\")", "None", "parent-on-top"),
    ("タブの親画面の空を見ない", "self.report.empty.append(f\"{where} 親画面（種別 {kind} の画面は親画面を書く）\")", "pass", "tab-without-parent"),
    ("並び順を見ない", "if order and not re.fullmatch(r\"[1-9][0-9]{0,8}\", order):", "if False:", "order-not-positive"),
    ("種類に合わない列を見ない", "self.must_be_empty(f\"{where} {name}\", row.get(name), f\"種類 {kind} の項目\")\n            if not self.inputs_taken:",
     "None\n            if not self.inputs_taken:", "required-on-display"),
    # 入力の形と選択肢（#1811）
    ("入力でない項目の入力の形と選択肢を見ない", "        if kind != INPUT:\n            for name, value in ((INPUT_FORM, form), (CHOICES, choices)):",
     "        if False:\n            for name, value in ((INPUT_FORM, form), (CHOICES, choices)):", "input-form-on-list-column"),
    ("入力の形の語彙を見ない", "            self.one_of(f\"{where} {INPUT_FORM}\", form, INPUT_FORMS, INPUT_FORM)\n", "            pass\n", "input-form-outside"),
    ("選ぶ形の空の選択肢を必須の欄の空にしない", "        if picks and choices == \"\":", "        if False:", "input-choices-empty"),
    ("入力の形が空の項目の選択肢を見ない", "        if form == \"\":\n            self.report.violations", "        if False:\n            self.report.violations", "input-choices-without-form"),
    ("空の選択肢を見ない", "        if \"\" in values:", "        if False:", "input-choices-empty-element"),
    ("同じ選択肢を見ない", "        if doubled:", "        if False:", "input-choices-duplicate"),
    ("選択肢に無い例を見ない", "        if picks and example and example not in values:", "        if False:", "input-example-not-choice"),
    ("入力の形と選択肢を検査しない", "            self.check_input_form(where, kind, row)\n", "", "input-form-outside"),
    ("任意の列の組を受けない", "        if not any(name in taken for name in group) and header[len(out):len(out) + len(group)] == group:",
     "        if False:", "input-radio"),
    ("外部の profile の入力の形の列を core の組と読む", "core_columns(path, whole.headers.get(path), external.columns.get(path, []) if external else ())",
     "core_columns(path, whole.headers.get(path))", "input-ext-adds-form"),
    # 押すと出すまとまり（#1812）
    ("遷移の任意の列を受けない", "OPTIONAL_GROUPS = {ITEMS: [INPUT_COLUMNS, [VIEWER_COLUMN]], TRANSITIONS: [[REVEAL_COLUMN]]}",
     "OPTIONAL_GROUPS = {ITEMS: [INPUT_COLUMNS, [VIEWER_COLUMN]]}", "reveal-good"),
    # 出す利用者（#1813）
    ("出す利用者の組を受けない", "OPTIONAL_GROUPS = {ITEMS: [INPUT_COLUMNS, [VIEWER_COLUMN]], TRANSITIONS: [[REVEAL_COLUMN]]}",
     "OPTIONAL_GROUPS = {ITEMS: [INPUT_COLUMNS], TRANSITIONS: [[REVEAL_COLUMN]]}", "viewer-good"),
    ("組を飛ばせない（入力の形の組が無いと出す利用者を受けない）", "        if not any(name in taken for name in group) and header[len(out):len(out) + len(group)] == group:\n            out += group\n",
     "        if not any(name in taken for name in group) and header[len(out):len(out) + len(group)] == group:\n            out += group\n        else:\n            break\n", "viewer-good"),
    ("出す利用者を検査しない", "\n                self.check_viewers(where, row)\n", "\n                pass\n", "viewer-missing"),
    # 種類が決まらない行（#1848）——種類の関門の分岐でも当てる
    ("種類が決まらない行に出す利用者を当てない", "                if not self.viewer_taken:\n                    self.check_viewers(where, row)\n                continue\n",
     "                continue\n", "viewer-missing-kind-undecided"),
    ("語彙の外の種類の行に出す利用者を当てない", "                if not self.viewer_taken:\n                    self.check_viewers(where, row)\n                continue\n",
     "                if kind and kind not in ITEM_KINDS:\n                    continue\n                if not self.viewer_taken:\n                    self.check_viewers(where, row)\n                continue\n",
     "viewer-missing-kind-unknown"),
    # 決まった行は今の位置で呼ぶ（報告の並びを変えない。#1848 の 1 パス目の Verifier の反証）——関門の直後へ動かすと並びが変わる
    ("決まった行の出す利用者を種類の関門の直後で呼ぶ（報告の並びが変わる）", '                continue\n            if kind != BUTTON and row.get("中身") == "":\n                self.report.empty.append(f"{where} 中身")\n            if kind == INPUT:\n                if row.get("必須") == "":\n                    self.report.empty.append(f"{where} 必須（種類 {INPUT} の項目は書く）")\n                self.one_of(f"{where} 必須", row.get("必須"), YES_NO, "必須")\n            else:\n                for name in ("必須", "入力チェック", "エラーメッセージ"):\n                    if name == "エラーメッセージ" and kind == BUTTON:\n                        continue  # ボタンを押した操作が失敗したときのエラー（#1815。モックの失敗の分岐）\n                    self.must_be_empty(f"{where} {name}", row.get(name), f"種類 {kind} の項目")\n            if not self.inputs_taken:  # 同じ名前の列が外部の profile の列なら当てない\n                self.check_input_form(where, kind, row)\n            if not self.viewer_taken:\n                self.check_viewers(where, row)\n',
     '                continue\n            if not self.viewer_taken:\n                self.check_viewers(where, row)\n            if kind != BUTTON and row.get("中身") == "":\n                self.report.empty.append(f"{where} 中身")\n            if kind == INPUT:\n                if row.get("必須") == "":\n                    self.report.empty.append(f"{where} 必須（種類 {INPUT} の項目は書く）")\n                self.one_of(f"{where} 必須", row.get("必須"), YES_NO, "必須")\n            else:\n                for name in ("必須", "入力チェック", "エラーメッセージ"):\n                    if name == "エラーメッセージ" and kind == BUTTON:\n                        continue  # ボタンを押した操作が失敗したときのエラー（#1815。モックの失敗の分岐）\n                    self.must_be_empty(f"{where} {name}", row.get(name), f"種類 {kind} の項目")\n            if not self.inputs_taken:  # 同じ名前の列が外部の profile の列なら当てない\n                self.check_input_form(where, kind, row)\n', "viewer-order-decided"),
    ("種類が決まらない行でも外部の profile の出す利用者の列に検査を当てる", "                if not self.viewer_taken:\n                    self.check_viewers",
     "                if True:\n                    self.check_viewers", "viewer-ext-adds-column-kind-undecided"),
    ("空の利用者を見ない", "        if \"\" in names:", "        if False:", "viewer-empty-element"),
    ("同じ利用者を見ない", "        if repeated_names:", "        if False:", "viewer-duplicate"),
    ("権限一覧に無い利用者を通す", "            elif name not in matrix.roles:", "            elif False:", "viewer-missing"),
    ("権限一覧が無いのを通す", "        self.viewers = self.role_matrix(whole)", "        self.viewers = self.role_matrix(whole) or RoleMatrix([], {}, True)", "viewer-roles-absent"),
    ("見出しの未決定のロールでも違反にする", "                if matrix.unsure:", "                if False:", "viewer-role-undecided"),
    ("印のある見出しのロールも利用者に数える", "            if self.find_markers(name):\n                unsure = True\n                continue\n", "", "viewer-role-undecided"),
    ("外部の profile の出す利用者の列にも検査を当てる", "\n            if not self.viewer_taken:\n", "\n            if True:\n", "viewer-ext-adds-column"),
    ("外部の profile の出す利用者の列で検査も止める", "    clash = viewer_column_taken(external) if init else []", "    clash = viewer_column_taken(external)", "viewer-ext-adds-column"),
    ("押すと出すまとまりを検査しない", "                self.check_reveal(where, row, items)\n", "                pass\n", "reveal-group-missing"),
    ("外部の profile の出すまとまりの列にも検査を当てる", "            if not self.reveal_taken:  # 同じ名前の列", "            if True:  # 同じ名前の列", "reveal-ext-adds-column"),
    ("外部の profile の出すまとまりの列を外部の列と読まない", "        self.reveal_taken = bool(external and reveal_column_taken(external.columns))",
     "        self.reveal_taken = False", "reveal-ext-adds-column"),
    ("空のまとまりを見ない", "        if \"\" in groups:", "        if False:", "reveal-empty-element"),
    ("同じまとまりを見ない", "        repeated = sorted({group for group in groups if group and groups.count(group) > 1})",
     "        repeated = []", "reveal-duplicate"),
    ("遷移元と遷移先が違う遷移を見ない", "        if source and target and source != target:", "        if False:", "reveal-other-target"),
    ("ボタンでないきっかけを見ない", "        if button is not None and button.get(\"種類\") is not None and button.get(\"種類\") != BUTTON:", "        if False:", "reveal-trigger-not-button"),
    ("一覧の列のまとまりも数える", " and not (item.get(\"種類\") == LIST_COLUMN and item.get(\"まとまり\") in lists)", "", "reveal-list-column-group"),
    ("ほかの画面のまとまりも数える", "            if item.get(\"画面ID\") != source:\n                unsure = unsure or cell(\"画面ID\")\n                continue\n",
     "            if item.get(\"画面ID\") != source:\n                unsure = unsure or cell(\"画面ID\")\n", "reveal-group-on-other-screen"),
    ("無いまとまりを違反にしない", "                    self.report.violations.append(message)\n        if button is not None and button.get(\"画面ID\") == source",
     "                    pass\n        if button is not None and button.get(\"画面ID\") == source", "reveal-group-missing"),
    ("未決定で決められないまとまりも違反にする", "            if cell(\"まとまり\") or cell(\"種類\"):\n                unsure = True",
     "            if False:\n                unsure = True", "reveal-group-undecided"),
    ("きっかけのボタンを含むまとまりを見ない", "        if button is not None and button.get(\"画面ID\") == source and button.get(\"まとまり\") in groups:",
     "        if False:", "reveal-includes-trigger"),
    ("外部の profile の入力の形の列にも入力の形の検査を当てる", "            if not self.inputs_taken:  # 同じ名前の列", "            if True:  # 同じ名前の列", "input-ext-adds-form"),
    ("外部の profile の入力の形の列で検査も止める", "    clash = input_columns_taken(external) if init else []", "    clash = input_columns_taken(external)", "input-ext-adds-form"),
    ("ボタンのエラーメッセージを違反にする", '                    if name == "エラーメッセージ" and kind == BUTTON:\n', "                    if False:\n", "error-message-on-button"),
    ("一覧の列の並び替えの空を見ない", "self.report.empty.append(f\"{where} {name}（種類 {LIST_COLUMN} の項目は書く）\")", "pass", "list-column-without-sort"),
    ("必須の欄の空を見ない", "if not decided[name] and name not in MAY_BE_EMPTY[path] and name in COLUMNS[path]:", "if False:", "required-empty"),
    ("重ね合わせの違反を見ない", "        if problems:\n            for problem in problems:", "        if False:\n            for problem in problems:",
     "merge-header-differs"),
    ("--upto を渡さない", "self.versions.merge(self.docs, self.upto)", "self.versions.merge(self.docs, None)", "upto-ignores-later"),
    ("印のあるセルの Q&A の番号を見ない", "                self.references(where, value)  # 印に添えた", "                pass  # 印に添えた", "marker-cell-bad-qa"),
    ("未決定の遷移先でも辿れないを違反にする", "if anywhere or key in maybe:", "if key in maybe:", "marker-on-reach-target"),
    ("遷移元が辿れない未決定の遷移先でも警告にする", "and (row.get(\"遷移元\") in maybe or undecided(TRANSITIONS, key, \"遷移元\"))", "", "reach-own-undecided-target"),
    ("未決定の遷移元の遷移先を辿らない", "seeds += [row[\"遷移先\"]", "seeds += [][:0] and [row[\"遷移先\"]", "marker-on-reach-source"),
    ("未決定の親画面を辿らない", "or (undecided(SCREENS, key, \"親画面\") and row.get(\"種別\") in REACHED_WITH_PARENT)]", "]", "marker-on-tab-parent"),
    ("未決定の親画面をどの種別でも警告にする", "and row.get(\"種別\") in REACHED_WITH_PARENT)]", ")]", "reach-list-with-undecided-parent"),
    ("未決定を先へ伝えない", "maybe = walk(set(seeds) | reached)", "maybe = set(seeds) | reached", "reach-undecided-propagates"),
    ("未決定のきっかけでもボタンを違反にする", "if len(keys) <= room:", "if False:", "marker-on-trigger"),
    ("指しうる数より多いボタンを警告にする", "if len(keys) <= room:", "if room:", "button-more-than-undecided-triggers"),
    ("画面ID が未決定のボタンを指しうる数を数えない", "room = sum(open_by_source.values()) if screen is None else", "room = 0 if screen is None else", "button-undecided-screen"),
    ("未決定の種別でも入口が無いを違反にする", "if any(undecided(SCREENS, key, \"種別\") for key in screens):", "if False:", "marker-on-entry-kind"),
    ("種別が未決定の画面の親画面を見ない", "            elif parent and parent not in screens:\n", "            elif False:\n", "parent-missing-undecided-kind"),
    ("コメントの中の見出しを数える", "        lines = self.without_comments(text)\n", "        lines = text.splitlines()\n", "prose-heading-in-comment"),
    ("コードブロックの中の <!-- をコメントに数える", "            if fence is not None or opened:\n", "            if False:\n", "prose-comment-open-in-fence"),
    ("字下げした見出しを見ない", "HEADING = re.compile(r\" {0,3}(#{1,6})", "HEADING = re.compile(r\"(#{1,6})", "prose-indented-heading"),
    ("小見出しを中身に数える", "HEADING_LINE.sub(\"\", COMMENT.sub(\"\", body))", "COMMENT.sub(\"\", body)", "prose-subheading-only"),
    ("N/A の大文字小文字を区別する", "、\\-－—–()（）\\[\\]「」]*\", re.IGNORECASE)", "、\\-－—–()（）\\[\\]「」]*\")", "prose-na-lowercase"),
    ("N/A の飾りを理由に数える", "、\\-－—–()（）\\[\\]「」]*", "、]*", "prose-na-decorated"),
    ("__pycache__ を書く", "sys.dont_write_bytecode = True", "sys.dont_write_bytecode = False", "good"),
    # ---- profile（#1094）
    ("設定の profile を読まない", "self.profile = self.read_profile(whole)", "self.profile = UNSET", "web-spa-no-section"),
    ("profile の列を求めない", "extra = PROFILES[self.profile][\"columns\"] if self.profile in PROFILES else {}", "extra = {}", "web-spa-good"),
    ("知らない profile を通す", "if values[0] != UNSET and values[0] not in PROFILES:", "if False:", "profile-unknown"),
    ("profile の行の重なりを見ない", "        if len(values) > 1:\n", "        if False:\n", "profile-twice"),
    ("仕様書の profile の節を見ない", "        if self.profile in PROFILES:\n            last = names[-1]", "        if False:\n            last = names[-1]", "web-spa-no-section"),
    ("profile の節が無いのを見ない", "self.report.violations.append(f\"{path}: 節 ## {name} が無い（profile {self.profile}）\")", "pass", "web-spa-no-section"),
    ("2 つある profile の節を見ない", "for index in places[1:]:", "for index in []:", "web-spa-section-twice"),
    ("profile の節が末尾かを見ない", "if after is not None and at < after:", "if False:", "web-spa-section-not-last"),
    ("方式が未定でも小見出しを求める", "        if undecided_profile(COMMENT.sub(", "        if False and undecided_profile(COMMENT.sub(", "web-spa-undecided-good"),
    ("小見出しの中の言い回しで節ごと通す", "undecided_profile(COMMENT.sub(\"\", \"\\n\".join(lines[at + 1:lead])))",
     "undecided_profile(HEADING_LINE.sub(\"\", COMMENT.sub(\"\", \"\\n\".join(lines[at + 1:end]))))", "web-spa-undecided-in-subsection"),
    ("字の間の強調を言い回しに数えない", "r\"[*_`~]*\".join(map(re.escape, PROFILE_UNDECIDED_TEXT))", "re.escape(PROFILE_UNDECIDED_TEXT)", "web-spa-undecided-partial-emphasis"),
    ("無い小見出しを見ない", "            if found is None:\n", "            if False:\n", "web-spa-subsection-missing"),
    ("空の小見出しを見ない", "self.report.violations.append(f\"{path}:{sub_at + 1}: 小見出し ### {subsection} が空", "None and (f\"{path}:{sub_at + 1}: 小見出し ### {subsection} が空",
     "web-spa-subsection-empty"),
    ("理由の無い N/A の小見出しを見ない", "self.report.violations.append(f\"{path}:{sub_at + 1}: 小見出し ### {subsection} が N/A だけ", "None and (f\"{path}:{sub_at + 1}: 小見出し ### {subsection} が N/A だけ",
     "web-spa-subsection-na-only"),
    ("共通仕様の profile の節を見ない", "                if self.profile in PROFILES:\n                    lines = self.without_comments(common)",
     "                if False:\n                    lines = self.without_comments(common)", "web-spa-common-no-section"),
    ("言い回しを未決定の印に数える", "hits = self.find_markers(mask_undecided(value))", "hits = self.find_markers(value)", "web-spa-undecided-good"),
    ("パスの空を見ない", "                    if row.get(\"種別\") not in CHILD_KINDS:", "                    if False:", "web-spa-path-empty"),
    ("tab のパスの空も求める", "                    if row.get(\"種別\") not in CHILD_KINDS:", "                    if True:", "web-spa-tab-path-empty-ok"),
    ("パスの形を見ない", "elif not value.startswith(\"/\"):", "elif False:", "web-spa-path-not-slash"),
    ("言い回しのパスを値の決まりに当てる", "if value is None or undecided_profile(value):", "if value is None:", "web-spa-undecided-good"),
    ("遷移の種類の値を見ない", "                if value and not undecided_profile(value):", "                if False:", "web-spa-tab-kind-bad"),
    ("言い回しの種類を値の決まりに当てる", "                if value and not undecided_profile(value):", "                if value:", "web-spa-undecided-good"),
    ("profile の列を必須の欄の空に数える", " and name in COLUMNS[path]:", ":", "web-spa-good"),
    ("未決定を 0 にする", "return 3 if self.undecided or self.empty else 0", "return 0", "marker-in-table"),
]
# UI プロファイルとの組み合わせ（#1612）。docstring の「守ること」の #1612 の行ごとに本体を壊す
MUTATIONS += [
    ("組み合わせを確かめない", "        if external and design:\n            self.check_pairing(external, design)\n", "", "pair-below"),
    ("片方だけでも組み合わせの層を読む（外部の profile だけで読む）", "        if external and design:\n", "        if external and (design or True):\n", "pair-ext-only"),
    ("無い層を止める", "        except ext.LayerMissing:\n            return None\n", "        except ext.LayerMissing as e:\n            raise Stop(str(e)) from None\n", "pair-no-mapping"),
    ("層の行の数を見ない", "        if len(named.rows) != 1:\n", "        if False:\n", "pair-two-rows"),
    ("下限の形を見ない", "if not BOUND.fullmatch(low) or (high and not BOUND.fullmatch(high)):", "if high and not BOUND.fullmatch(high):", "pair-bad-low"),
    ("上限の形を見ない", "if not BOUND.fullmatch(low) or (high and not BOUND.fullmatch(high)):", "if not BOUND.fullmatch(low):", "pair-bad-high"),
    ("下限が上限より小さいかを見ない", "        if high_n is not None and low_n >= high_n:\n", "        if False:\n", "pair-low-not-below"),
    ("リポジトリ・名前を照らさない", "        if (repo, ds_name) != (design.repo, design.name):\n", "        if False:\n", "pair-repo-differs"),
    ("名前を照らさない", "if (repo, ds_name) != (design.repo, design.name):", "if repo != design.repo:", "pair-name-differs"),
    ("タグの形を見ない", "        if RELEASE_TAG.fullmatch(design.tag) is None:\n", "        if False:\n", "pair-tag-not-release"),
    ("範囲を見ない", "        if not in_release_range(", "        if False and not in_release_range(", "pair-below"),
    ("上限を含める", "return low <= n and (high is None or n < high)", "return low <= n and (high is None or n <= high)", "pair-at-upper"),
    ("下限を含めない", "return low <= n and (high is None or n < high)", "return low < n and (high is None or n < high)", "pair-low-edge"),
    ("上限なしを範囲なしにする", "return low <= n and (high is None or n < high)", "return low <= n and (high is not None and n < high)", "pair-no-upper"),
    ("デザインシステムの層の無い対応を通す", "            if mapping is not None:\n                raise LayerRule", "            if False:\n                raise LayerRule", "map-without-pair"),
    ("対応の空のセルを見ない", "            if not all(pair):\n", "            if False:\n", "map-empty-cell"),
    ("同じ組を見ない", "            if pair in seen:\n", "            if False:\n", "map-dup"),
    ("対応の部品を照らさない", "            if pair[0] not in design.ids and pair[0] not in design.names:\n", "            if False:\n", "map-missing-id"),
    ("対応の部品を ID だけで照らす", "            if pair[0] not in design.ids and pair[0] not in design.names:\n", "            if pair[0] not in design.ids:\n", "pair-good"),
    ("対応の部品を名前だけで照らす", "            if pair[0] not in design.ids and pair[0] not in design.names:\n", "            if pair[0] not in design.names:\n", "pair-good"),
    ("任意の層の後ろの列を見ない", "            if tuple(head[len(ext.LAYER_HEAD):]) != columns:\n", "            if False:\n", "pair-bad-tail"),
    ("パターンを読まない", "        self.read_patterns(ext, design)\n", "", "pat-candidate"),
    ("項目の空のパターンも答えにする", "            if not item:\n                continue\n", "", "pat-candidate"),
    ("パターンの欄の改行を見ない", "                if breaks_line(text):\n", "                if False:\n", "pat-newline-summary"),
    ("パターンの欄の行の区切りを見ない", "unicodedata.category(ch)[0] == \"C\" or unicodedata.category(ch) in LINE_BREAKING", "unicodedata.category(ch)[0] == \"C\"", "pat-linesep-link"),
    ("パターンの欄の番号の形を見ない", "                if self.qa_number.search(text) is not None:\n", "                if False:\n", "pat-qa-number-summary"),
    ("パターンの ID を止めた理由に出す", "place = f\"{design.label} のパターンの行\" if name == \"ID\" else where", "place = where", "pat-qa-number-id"),
    ("誰が決めるかに無い項目を通す", "            if item not in deciders:\n", "            if False:\n", "pat-not-item"),
    ("利用者が決めない項目を通す", "            if SHARED_QA not in deciders[item]:\n", "            if False:\n", "pat-not-user"),
    ("パターンの空の要約を通す", "            if summary == \"\":\n", "            if False:\n", "pat-empty-summary"),
    ("パターンの空のリンクを通す", "            if link == \"\":\n", "            if False:\n", "pat-empty-link"),
    ("外部の profile の利用者の部分を消さない", "            if target == SHARED_QA and item in answered:\n", "            if False:\n", "pat-user-suppressed"),
    ("外部の profile の開発者の部分も消す", "            if target == SHARED_QA and item in answered:\n", "            if item in answered:\n", "pat-dev-kept"),
    ("消した外部の profile の行を警告しない", "pids = \"・\".join(p for i, p, *_ in self.patterns if i == item)\n                self.report.warnings.append(",
     "pids = \"・\".join(p for i, p, *_ in self.patterns if i == item)\n                list(", "pat-warning"),
    ("パターンの起票した跡を見ない", "            if any(asked.search(r.get(\"質問\") or \"\") for r in whole.qa.values()):\n", "            if False:\n", "pat-suppressed"),
    ("パターンの起票した跡を内部の表で見る", "for r in whole.qa.values()):", "for r in whole.internal.values()):", "pat-suppressed-internal-only"),
]


def test_range_property_A1(module, seed: int, count: int = 400) -> list[str]:
    """不変条件 A1（範囲の判定）: 任意の n・下限・上限（空を含む）で、`release-v<n>` が範囲に入る ⇔ 下限 ≤ n かつ（上限が空 か n < 上限）。

    期待はここで直接の比較で作り、本体の `in_release_range` と比べる。境界（n = 下限・下限 − 1・上限 − 1・上限）を必ず含める。食い違いを返す。
    小さい値（下限 1〜6・上限は空か下限 + 1〜10・n は 1〜12）は seed に依らず全部を当てる——乱数の範囲では小さい上限が薄く、
    小さい値でだけ性質を破る変異が seed 次第で素通りした（#1612 の 1 パス目の Verifier。`RANGE_MUTATIONS` の「小さい上限を見ない」）。
    """
    rng = random.Random(seed)
    problems = []
    cases: list[tuple[int, int | None, set[int]]] = [
        (low, high, set(range(1, 13))) for low in range(1, 7) for high in [None, *range(low + 1, 11)]]
    for _ in range(count):
        low = rng.randint(1, 60)
        high = None if rng.random() < 0.25 else rng.randint(low + 1, low + 60)
        cases.append((low, high, {low, low - 1, rng.randint(1, 200)} | ({high - 1, high} if high is not None else {low + 1000})))
    for low, high, ns in cases:
        for n in sorted(x for x in ns if x >= 1):
            expected = (n >= low) and (high is None or n < high)
            got = module.in_release_range(n, low, high)
            if got != expected:
                problems.append(f"n={n} 下限={low} 上限={high}: 本体 {got} ／ 期待 {expected}")
    return problems


RANGE_MUTATIONS = [
    ("上限を含める", "return low <= n and (high is None or n < high)", "return low <= n and (high is None or n <= high)"),
    ("下限を含めない", "return low <= n and (high is None or n < high)", "return low < n and (high is None or n < high)"),
    ("上限なしを範囲なしにする", "return low <= n and (high is None or n < high)", "return low <= n and (high is not None and n < high)"),
    ("小さい上限を見ない", "return low <= n and (high is None or n < high)", "return low <= n and (high is None or high <= 3 or n < high)"),
]


def pairing_mismatches(module, design: str, build_outputs: str) -> list[str]:
    """UI プロファイルとの組み合わせの定数と `references/design-system.md` の「UI プロファイルとの組み合わせ」、パターンの層と作る側（design-system の `build-outputs.py` の `LAYERS`）（#1612）。"""
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ 原本 {theirs!r}")

    try:
        whole = section(design, "## UI プロファイルとの組み合わせ")
        layers = [(module.PAIR_LAYER, module.PAIR_COLUMNS, module.PAIR_RANGE, "### 層 `デザインシステム`"),
                  (module.MAPPING_LAYER, module.MAPPING_COLUMNS, module.MAPPING_RANGE, "### 層 `部品の対応`"),
                  (module.PATTERN_LAYER, module.PATTERN_COLUMNS, module.PATTERN_RANGE, "#### 層 `パターン`")]
        parts = [(name, columns, rng, heading, section(whole, heading)) for name, columns, rng, heading in layers]
    except ValueError as e:
        return [f"references の節が無い: {e}"]
    same("層の名前", [module.PAIR_LAYER, module.MAPPING_LAYER], re.findall(r"^### 層 `([^`]+)`$", whole, flags=re.MULTILINE))
    same("パターンの層の名前", [module.PATTERN_LAYER], re.findall(r"^#### 層 `([^`]+)`$", whole, flags=re.MULTILINE))
    for name, columns, rng, heading, text in parts:
        sub = "\n" + "#" * (heading.count("#") + 1) + " "
        listed = [ticked(r[0])[0] for r in rows_of(text.split(sub)[0])]
        same(f"{name} の先頭の 3 列", ["ID", "要約", "リンク"], listed[:3])
        same(f"{name} の後ろの列", list(columns), listed[3:])
        found = re.search(r"\| `([0-9.]+)` \| `([0-9.]+)` \|", text.split(sub, 1)[1] if sub in text else "")
        same(f"{name} の形式の版の範囲", rng, (found.group(1), found.group(2)) if found else None)
    made = re.search(r'\("パターン", "[^"]+", "[^"]+", "([^"]+)", \[([^\]]*)\]\)', build_outputs)
    same("作る側のパターンの後ろの列", list(module.PATTERN_COLUMNS), re.findall(r'"([^"]+)"', made.group(2)) if made else None)
    return problems


PAIRING_MUTATIONS = [
    ("層の名前を変える", "design", "### 層 `デザインシステム`", "### 層 `実装するデザインシステム`"),
    ("範囲の列の名前を変える", "design", "| `上限` | 範囲の上限", "| `最大` | 範囲の上限"),
    ("対応の列を足す", "design", "| `名前` | 実装の部品の名前（`Table` など） |", "| `名前` | 実装の部品の名前（`Table` など） |\n| `版` | 実装の版 |"),
    ("対応の層の名前を変える", "design", "### 層 `部品の対応`", "### 層 `部品と実装の対応`"),
    ("パターンの列を変える", "design", "| `screen-spec の項目` | このパターンが既定の答えを持つ", "| `項目` | このパターンが既定の答えを持つ"),
    ("パターンの形式の版の上限を変える", "design", "##### 受け付ける形式の版\n\n| 下限（この版を含む） | 上限（この版を含まない） |\n| --- | --- |\n| `1` | `2` |",
     "##### 受け付ける形式の版\n\n| 下限（この版を含む） | 上限（この版を含まない） |\n| --- | --- |\n| `1` | `3` |"),
    ("作る側のパターンの後ろの列を変える", "build", '("パターン", "patterns.csv", "patterns.csv", "名前", ["screen-spec の項目"])',
     '("パターン", "patterns.csv", "patterns.csv", "名前", ["screen-spec の項目", "場面"])'),
]

OO_MUTATIONS = [("-OO で docstring が無いと落ちる", "__doc__.splitlines()[2] if __doc__ else", "__doc__.splitlines()[2] if True else")]


def oo_problems(plugin: Path, cwd: Path) -> list[str]:
    proc = subprocess.run([sys.executable, "-I", "-OO", str(plugin / "scripts" / TARGET)], capture_output=True, text=True, cwd=cwd)
    if proc.returncode != 2 or "usage:" not in proc.stderr or "Traceback" in proc.stderr:
        return [f"-OO の引数なし: 終了 {proc.returncode}: {proc.stderr[-300:]!r}"]
    return []


# ---- references との突き合わせ

def section(markdown: str, heading: str) -> str:
    level = len(heading) - len(heading.lstrip("#"))
    start = markdown.index(heading)
    rest = markdown[start + len(heading):]
    found = re.search(rf"^#{{1,{level}}} ", rest, flags=re.MULTILINE)
    return rest[:found.start()] if found else rest


def rows_of(text: str) -> list[list[str]]:
    return [[cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in text.splitlines() if re.match(r"^\| `[^`]+` \|", line)]


def ticked(cell: str) -> list[str]:
    return re.findall(r"`([^`]+)`", cell)


def profile_mismatches(module, profiles: str, directories: list[str]) -> list[str]:
    """profile の定数と `references/profiles.md`・`profiles/` のディレクトリ（#1094）。"""
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    try:
        listed = [ticked(r[0])[0] for r in rows_of(section(profiles, "## profile の一覧"))]
        spa = section(profiles, "## `web-spa`")
        columns = rows_of(section(spa, "### 表の列"))
        screen = [ticked(r[0])[0] for r in rows_of(section(spa, "### 仕様書の小見出し"))]
        common = [ticked(r[0])[0] for r in rows_of(section(spa, "### 共通仕様の小見出し"))]
        deciders = {ticked(r[0])[0]: r for r in rows_of(section(spa, "### 誰が決めるか"))}
        choose = section(profiles, "## 選び方")
        undecided = section(profiles, "## 方式が未定のとき")
        adds = section(profiles, "## 足すもの")
    except ValueError as e:
        return [f"references/profiles.md の節が無い: {e}"]
    same("profile の名前", sorted(module.PROFILES), sorted(listed))
    same("profiles/ のディレクトリ", sorted(module.PROFILES), sorted(directories))
    tables = {"screens.csv": module.SCREENS, "transitions.csv": module.TRANSITIONS}
    ours = {path: names for path, names in module.PROFILES["web-spa"]["columns"].items()}
    theirs: dict[str, list[str]] = {}
    for row in columns:
        theirs.setdefault(tables.get(ticked(row[0])[0], ticked(row[0])[0]), []).append(ticked(row[1])[0])
    same("web-spa の列", ours, theirs)
    by_name = {ticked(r[1])[0]: r for r in columns}
    same("パスの列", module.PATH_COLUMN in by_name and ticked(by_name[module.PATH_COLUMN][0])[0] == "screens.csv", True)
    same("パスを空にしてよい種別", list(module.CHILD_KINDS), ticked(by_name.get(module.PATH_COLUMN, ["", "", "", ""])[3]))
    same("種類の列", module.TAB_COLUMN in by_name and ticked(by_name[module.TAB_COLUMN][0])[0] == "transitions.csv", True)
    same("種類の値", list(module.TAB_KINDS), ticked(by_name.get(module.TAB_COLUMN, ["", "", ""])[2]))
    same("パスは / で始まる", "（`/` で始まる）" in by_name.get(module.PATH_COLUMN, ["", "", ""])[2], True)
    same("仕様書の小見出し", module.PROFILES["web-spa"]["screen"], screen)
    same("共通仕様の小見出し", module.PROFILES["web-spa"]["common"], common)
    same("節の名前", [module.PROFILE_SECTION + "<profile>"], sorted(set(re.findall(r"`## ([^`]+: <profile>)`", adds))))
    same("方式が未定の言い回し", [module.PROFILE_UNDECIDED_TEXT], sorted(set(re.findall(r"`(N/A。[^`]+)`", undecided))))
    same("未設定", [module.UNSET], re.findall(r"\*\*`([^`]+)` なら、profile の列と節を求めない", choose))
    # 各項目を誰が決めるか（共有の Q&A 表か spec/qa-dev.csv か）が書いてある
    items = [n for names in module.PROFILES["web-spa"]["columns"].values() for n in names] + screen + common
    same("誰が決めるかの項目", sorted(items), sorted(deciders))
    # 起票する表の写し（既定の答えの候補の行き先。#1459）——順も見る（決める人が 2 人の項目は候補をこの順に出す）
    same("誰が決めるかの起票する表", {k: list(v) for k, v in module.PROFILES["web-spa"]["deciders"].items()},
         {name: ticked(row[-1]) for name, row in deciders.items()})
    for name, row in deciders.items():
        if not re.fullmatch(r"(`shared/qa\.csv`|`spec/qa-dev\.csv`)(・(`shared/qa\.csv`|`spec/qa-dev\.csv`))*", row[-1]):
            problems.append(f"誰が決めるか: {name} の起票する表 {row[-1]!r} が共有の Q&A 表か spec/qa-dev.csv でない")
    return problems


def external_mismatches(module, profiles: str, tables: str) -> list[str]:
    """外部の profile の定数と `references/profiles.md` の「外部の profile」・`references/tables.md` の設定の行（#1458）。"""
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    try:
        part = section(profiles, "## 外部の profile")
        setting = section(part, "### 設定の行")
        layer = section(part, "### 画面の層")
        kinds = section(layer, "#### 行の種類")
        answer = section(layer, "#### 既定の答え")
        accepted = section(part, "### 受け付ける形式の版")
        settings = section(tables, "## 案件ごとの設定（`settings.csv`）")
    except ValueError as e:
        return [f"references の節が無い: {e}"]
    columns = rows_of(layer.split("\n#### ")[0])
    same("画面の層の後ろの列", list(module.EXTERNAL_COLUMNS), [ticked(r[0])[0] for r in columns])
    by_name = {ticked(r[0])[0]: r for r in columns}
    same("画面の層の表", [p.rsplit("/", 1)[1] for p in module.TABLES], ticked(by_name.get("表", ["", ""])[1]))
    same("行の種類", list(module.EXTERNAL_KINDS), [ticked(r[0])[0] for r in rows_of(kinds)])
    same("足す・語彙・既定・答え", [module.EXTERNAL_ADD, module.EXTERNAL_VOCAB, module.EXTERNAL_DEFAULT, module.EXTERNAL_ANSWER], [ticked(r[0])[0] for r in rows_of(kinds)])
    # 既定の答え（#1459）
    named = {"screen": "仕様書", "common": "共通仕様"}
    same("答えの小見出しの表", [(k, named[v]) for k, v in module.ANSWER_PLACES.items()], re.findall(r"`([^`]+)`（(仕様書|共通仕様)の小見出し）", answer))
    answer_rows = {ticked(r[0])[0]: r for r in rows_of(answer)}
    same("答えの値", list(module.DECIDED_BY.values()), ticked(answer_rows.get("値", ["", ""])[1]))
    same("候補の行き先", [(module.SHARED_QA, "共有"), (module.INTERNAL_QA, "内部")], re.findall(r"起票する表が `([^`]+)` の部分——\*\*(共有|内部)の Q&A 表の候補", answer))
    same("層の名前", [module.EXTERNAL_LAYER], re.findall(r"`profile\.csv` の層 `([^`]+)` の表", layer))
    found = re.search(r"\| `([0-9.]+)` \| `([0-9.]+)` \|", accepted)
    same("形式の版の範囲", module.EXTERNAL_RANGE, (found.group(1), found.group(2)) if found else None)
    same("設定の行の形", [module.EXTERNAL_KEY], re.findall(r"^([^,\n`]+),<持ち主>/<リポジトリ> <名前> <タグ>$", setting, flags=re.MULTILINE))
    same("設定の表の行", [module.EXTERNAL_KEY], re.findall(r"^\| `(外部の[^`]*)` \|", settings, flags=re.MULTILINE))
    return problems


DESIGN_SYSTEM = REAL_REPO / "plugins" / "design-system"


def design_mismatches(module, design: str, tables: str, build_outputs: str) -> list[str]:
    """デザインシステムの定数と `references/design-system.md`・`references/tables.md` の設定の行と、作る側（design-system の `build-outputs.py` の `LAYERS`）（#1606）。

    design-system のスクリプトは読み込まない（本体と同じく）——作る側の定数は文字列として読む。
    """
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ 原本 {theirs!r}")

    try:
        setting = section(design, "## 設定の行")
        layer = section(design, "## 部品の層")
        accepted = section(layer, "### 受け付ける形式の版")
        items = section(design, "## 項目の部品")
        settings = section(tables, "## 案件ごとの設定（`settings.csv`）")
    except ValueError as e:
        return [f"references の節が無い: {e}"]
    same("設定の行の形", [module.DESIGN_KEY], re.findall(r"^([^,\n`]+),<持ち主>/<リポジトリ> <名前> <タグ>$", setting, flags=re.MULTILINE))
    same("設定の表の行", [module.DESIGN_KEY], re.findall(r"^\| `(デザイン[^`]*)` \|", settings, flags=re.MULTILINE))
    same("層の名前", [module.DESIGN_LAYER], re.findall(r"索引の層 `([^`]+)`", layer))
    columns = [ticked(r[0])[0] for r in rows_of(layer.split("\n### ")[0])]
    same("層の先頭の 3 列", ["ID", "要約", "リンク"], columns[:3])
    same("層の後ろの列", list(module.DESIGN_COLUMNS), columns[3:])
    same("名前の列", module.DESIGN_NAME, module.DESIGN_COLUMNS[0])
    found = re.search(r"\| `([0-9.]+)` \| `([0-9.]+)` \|", accepted)
    same("形式の版の範囲", module.DESIGN_RANGE, (found.group(1), found.group(2)) if found else None)
    same("足す列", [module.COMPONENT_COLUMN], re.findall(r"見出し行の\*\*最後\*\*に列 `([^`]+)` を置く", items))
    same("タグの形", ["release-v<n>"], re.findall(r"\*\*タグは `([^`]+)`\*\*", setting))
    same("タグの形の判定", (True, True, False, False, False),
         tuple(bool(module.RELEASE_TAG.fullmatch(t)) for t in ("release-v1", "release-v12", "v1", "release-v0", "release-v1a")))
    made = re.search(r'\("部品", "[^"]+", "[^"]+", "([^"]+)", \[([^\]]*)\]\)', build_outputs)
    same("作る側の後ろの列", list(module.DESIGN_COLUMNS), re.findall(r'"([^"]+)"', made.group(2)) if made else None)
    version = re.search(r'^FORMAT_VERSION = "([0-9.]+)"$', build_outputs, flags=re.MULTILINE)
    def parts(text: str) -> tuple[int, ...]:  # 桁ごとの数（spec-loop の external-profile.py の比べ方。足りない桁は 0）
        return tuple(int(x) for x in text.split("."))

    def padded(a: tuple[int, ...], n: int) -> tuple[int, ...]:
        return a + (0,) * (n - len(a))
    if version:
        n = max(len(parts(version.group(1))), *(len(parts(v)) for v in module.DESIGN_RANGE))
        low, made, high = (padded(parts(v), n) for v in (module.DESIGN_RANGE[0], version.group(1), module.DESIGN_RANGE[1]))
    same("作る側の形式の版が範囲の中", True, bool(version) and low <= made < high)
    return problems


DESIGN_MUTATIONS = [
    ("設定の行の名前を変える", "design", "デザインシステム,<持ち主>/<リポジトリ> <名前> <タグ>", "デザイン,<持ち主>/<リポジトリ> <名前> <タグ>"),
    ("設定の表の行を消す", "tables", "| `デザインシステム` | 項目の部品を照らすデザインシステム。", "| デザインシステム | 項目の部品を照らすデザインシステム。"),
    ("層の後ろの列の名前を変える", "design", "| `名前` | 英字で始まる英数字の識別名", "| `識別名` | 英字で始まる英数字の識別名"),
    ("層の名前を変える", "design", "索引の層 `部品`", "索引の層 `components`"),
    ("形式の版の上限を変える", "design", "\n### 受け付ける形式の版\n\n| 下限（この版を含む） | 上限（この版を含まない） |\n| --- | --- |\n| `1` | `2` |",
     "\n### 受け付ける形式の版\n\n| 下限（この版を含む） | 上限（この版を含まない） |\n| --- | --- |\n| `1` | `3` |"),
    ("足す列の名前を変える", "design", "見出し行の**最後**に列 `部品` を置く", "見出し行の**最後**に列 `部品名` を置く"),
    ("タグの形を変える", "design", "**タグは `release-v<n>`**", "**タグは `v<n>`**"),
    ("作る側の後ろの列を変える", "build", '("部品", "components.csv", "components.csv", "表示名", ["名前", "項目の種類"])',
     '("部品", "components.csv", "components.csv", "表示名", ["名前", "項目の種類", "目的"])'),
    ("作る側の形式の版を上げる", "build", 'FORMAT_VERSION = "1"', 'FORMAT_VERSION = "2"'),
    ("作る側の形式の版を 10 にする（文字列で比べると範囲の中に見える）", "build", 'FORMAT_VERSION = "1"', 'FORMAT_VERSION = "10"'),
]


EXTERNAL_MUTATIONS = [
    ("後ろの列の名前を変える", "profiles", "| `種別` | `種類` が `既定` のとき", "| `画面の種別` | `種類` が `既定` のとき"),
    ("掛ける表を減らす", "profiles", "——`screens.csv`・`screen-items.csv`・`transitions.csv` |", "——`screens.csv`・`transitions.csv` |"),
    ("行の種類を変える", "profiles", "| `語彙` | 列の値の語彙を 1 つ足す。", "| `値の一覧` | 列の値の語彙を 1 つ足す。"),
    ("層の名前を変える", "profiles", "`profile.csv` の層 `画面` の表", "`profile.csv` の層 `screens` の表"),
    ("形式の版の上限を変える", "profiles", "| `1` | `2` |", "| `1` | `3` |"),
    ("設定の行の名前を変える", "profiles", "外部の profile,<持ち主>/<リポジトリ> <名前> <タグ>", "外部 profile,<持ち主>/<リポジトリ> <名前> <タグ>"),
    ("答えの種類を消す", "profiles", "| `答え` | 組み込みの profile の項目の既定の答え。", "| 答え | 組み込みの profile の項目の既定の答え。"),
    ("答えの小見出しの表の名前を変える", "profiles", "`仕様書`（仕様書の小見出し）", "`画面の仕様書`（仕様書の小見出し）"),
    ("答えの値を変える", "profiles", "| `値` | 空か、`利用者`・`開発者` のどちらか。", "| `値` | 空か、`利用者`・`開発者`・`管理者` のどれか。"),
    ("候補の行き先を入れ替える", "profiles", "起票する表が `shared/qa.csv` の部分——**共有", "起票する表が `spec/qa-dev.csv` の部分——**共有"),
    ("設定の表の行を消す", "tables", "| `外部の profile` | 組み込みの profile の上に重ねる外部の profile。", "| 外部の profile | 組み込みの profile の上に重ねる外部の profile。"),
]


# 親を指すだけの子の画面（#1603）。判定の条件を 1 つずつ外す
MUTATIONS += [
    ("親を指すだけの警告を出さない", "        if pointing:\n            self.report.warnings.append(", "        if False:\n            self.report.warnings.append(", "parent-only-tab-id"),
    ("子の画面の種別を見ない", "if kind not in CHILD_KINDS or parent not in screens:", "if parent not in screens:", "parent-only-not-child"),
    ("親の画面ID で指す文を数えない", '(parent, screens[parent].get("仕様書"), *PARENT_WORDS)', '(screens[parent].get("仕様書"), *PARENT_WORDS)', "parent-only-tab-id"),
    ("仕様書のファイル名で指す文を数えない", '(parent, screens[parent].get("仕様書"), *PARENT_WORDS)', "(parent, *PARENT_WORDS)", "parent-only-tab-link"),
    ("親を指す言葉を数えない", '(parent, screens[parent].get("仕様書"), *PARENT_WORDS)', '(parent, screens[parent].get("仕様書"))', "parent-only-issue-form"),
    ("名前の側を NFKC にして飾りを外さない", 'names = [DECORATION.sub("", unicodedata.normalize("NFKC", name))', "names = [name", "parent-only-underscore"),
    ("括弧で包んだ文を外さない", '    if plain.startswith("(") and plain.endswith(")"):', "    if False:", "parent-only-paren"),
    ("節の文を NFKC にしない", 'content = unicodedata.normalize("NFKC", COMMENT.sub("", HEADING_LINE.sub("", body)))', 'content = COMMENT.sub("", HEADING_LINE.sub("", body))', "parent-only-fullwidth"),
    ("小見出しの行を文に数える", 'COMMENT.sub("", HEADING_LINE.sub("", body))', 'COMMENT.sub("", body)', "parent-only-subheading"),
    ("コメントを文に数える", 'COMMENT.sub("", HEADING_LINE.sub("", body))', 'HEADING_LINE.sub("", body)', "parent-only-tab-id"),
    ("文を `。` で分けない", 're.split(r"[。\\n]", content)', 're.split(r"[\\n]", content)', "parent-only-split"),
    ("名前の後ろの `-` を境目にしない", '(?![A-Za-z0-9-])", sentence)', '(?![A-Za-z0-9])", sentence)', "parent-only-dash-suffix"),
    ("親を指す言葉を仕様書まで言わない形に広げる", 'PARENT_WORDS = ("親の画面の仕様書", "親画面の仕様書")', 'PARENT_WORDS = ("親の画面", "親画面")', "parent-only-child-sentence"),
    ("`N/A（…）` の閉じ括弧を外さない", '        if head.group(0).rstrip().endswith("(") and plain.endswith(")"):', "        if False:", "parent-only-na-paren"),
    ("未決の論点のコメントの中の印を数えない", 'raw = "\\n".join(text.splitlines()[at + 1:end])', "raw = body", "parent-only-comment-marker"),
    ("未決の論点の番号を NFKC にしない", 'self.qa_number.search(unicodedata.normalize("NFKC", raw))', "self.qa_number.search(raw)", "parent-only-fullwidth-qa"),
    ("指す節が無くても警告する", "        if pointing:\n            self.report.warnings.append(", "        if True:\n            self.report.warnings.append(", "parent-only-no-pointing"),
    ("名前の前の境目を見ない", 'rf"(?<![A-Za-z0-9-]){re.escape(name)}', 'rf"{re.escape(name)}', "parent-only-prefix"),
    ("未決の論点の未決定の印を見ない", 'if self.find_markers(mask_undecided(raw)) or self.qa_number.search(unicodedata.normalize("NFKC", raw)):', 'if self.qa_number.search(unicodedata.normalize("NFKC", raw)):', "parent-only-open-marker"),
    ("未決の論点の Q&A の番号を見ない", 'if self.find_markers(mask_undecided(raw)) or self.qa_number.search(unicodedata.normalize("NFKC", raw)):', "if self.find_markers(mask_undecided(raw)):", "parent-only-open-qa"),
    ("1 つの文が指せば節を指すとみなす", "if not all(points_to(sentence, names) for sentence in sentences):", "if not any(points_to(sentence, names) for sentence in sentences):", "parent-only-own-sentence"),
    ("文の終わりを見ない", "return sentence.endswith(POINTER_ENDINGS) and any(", "return any(", "parent-only-other-ending"),
    ("名前の後ろの境目を見ない", '(?![A-Za-z0-9-])", sentence)', '", sentence)', "parent-only-id-boundary"),
    ("頭の N/A を外さない", "        plain = plain[head.end():]\n", "", "parent-only-tab-na"),
    ("箇条書き・強調の印を外さない", 'plain = DECORATION.sub("", LIST_MARK.sub("", text)).strip()', "plain = text.strip()", "parent-only-tab-link"),
    ("終わりの句読点を外さない", 'plain = plain.strip().rstrip(".．:：、 \\t").strip()', "plain = plain.strip()", "parent-only-tab-link"),
]


def reference_mismatches(module, tables: str, prose: str, boundary: str) -> list[str]:
    problems = []

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    for path, heading in ((module.SCREENS, "## 画面（`screens.csv`）"), (module.ITEMS, "## 項目（`screen-items.csv`）"),
                          (module.TRANSITIONS, "## 遷移（`transitions.csv`）")):
        if heading not in tables:
            problems.append(f"{heading} が無い")
            continue
        rows = rows_of(section(tables, heading).split("\n### ")[0])
        same(f"{path} の列", module.COLUMNS[path], [ticked(r[0])[0] for r in rows])
        same(f"{path} の空でよい列", module.MAY_BE_EMPTY[path], {ticked(r[0])[0] for r in rows if r[-1] != "いいえ"})
        same(f"{path} の置き場所", path.rsplit("/", 1)[1] in section(tables, "## 置き場所"), True)
    same("置き場所の根", module.SCREENS_DIR in tables, True)
    same("種別", list(module.SCREEN_KINDS), [ticked(r[0])[0] for r in rows_of(section(tables, "### 種別"))])
    same("入口の種別", module.ENTRY_KIND, next((ticked(r[0])[0] for r in rows_of(section(tables, "### 種別")) if "入口" in r[1]), None))
    same("項目の種類", list(module.ITEM_KINDS), [ticked(r[0])[0] for r in rows_of(section(tables, "### 項目の種類"))])
    screens = {ticked(r[0])[0]: r for r in rows_of(section(tables, "## 画面（`screens.csv`）").split("\n### ")[0])}
    same("ステータス", list(module.STATUSES), ticked(screens.get("ステータス", ["", ""])[1]))
    same("親画面を持つ種別", list(module.CHILD_KINDS), [v for v in ticked(screens.get("親画面", ["", ""])[1]) if v in module.SCREEN_KINDS])
    same("親から辿れる種別", list(module.REACHED_WITH_PARENT), re.findall(r"`(\w+)` は親の画面が辿れれば辿れる", tables))
    same("区切り", [module.SEPARATOR], re.findall(r"値を `(.)` で区切る", tables))
    items = {ticked(r[0])[0]: r for r in rows_of(section(tables, "## 項目（`screen-items.csv`）").split("\n### ")[0])}
    same("はいといいえ", list(module.YES_NO), ticked(items.get("必須", ["", ""])[1])[1:])
    same("ボタン・入力・一覧の列", [module.BUTTON, module.INPUT, module.LIST_COLUMN],
         [ticked(items.get("中身", ["", ""])[2])[0:1] and ticked(items.get("中身", ["", ""])[2])[0],
          ticked(items.get("必須", ["", ""])[1])[0:1] and ticked(items.get("必須", ["", ""])[1])[0],
          ticked(items.get("並び替え", ["", ""])[1])[0:1] and ticked(items.get("並び替え", ["", ""])[1])[0]])
    prose_rows = [r for r in rows_of(section(prose, "## 節")) if r[0].startswith("`## ")]
    same("散文の節", module.SECTIONS, [(ticked(r[0])[0][3:], r[1] == "表で持つ") for r in prose_rows])
    same("表を出す印", [module.TABLE_MARK], re.findall(r"表を出す印 `([^`]+)`", prose))
    same("共通仕様のファイル", module.COMMON in prose and module.COMMON in tables, True)
    found = re.search(r"\| `([0-9.]+)` \| `([0-9.]+)` \|", boundary)
    same("spec-loop の版の範囲", (module.SPEC_LOOP_MIN, module.SPEC_LOOP_BELOW),
         (tuple(map(int, found.group(1).split("."))), tuple(map(int, found.group(2).split(".")))) if found else None)
    same("環境変数", [module.SPEC_LOOP_ENV], re.findall(r"環境変数 `([A-Z_]+)`", boundary))
    same("記録のファイル", module.INSTALLED.split("/")[-1] in boundary, True)
    settings = section(tables, "## 案件ごとの設定（`settings.csv`）")
    same("設定のファイル", f"`{module.SETTINGS}`" in settings, True)
    same("設定の見出し行", f"見出し行は `{','.join(module.SETTINGS_COLUMNS)}`" in settings, True)
    same("設定の profile", re.findall(r"^\| `(profile)` \|.*\| `([^`]+)` \|$", settings, flags=re.MULTILINE), [(module.PROFILE_KEY, module.UNSET)])
    heading = "### 入力の形と選択肢（任意の列。#1811）"
    if heading in tables:
        input_rows = {ticked(r[0])[0]: r for r in rows_of(section(tables, heading))}
        same("入力の形と選択肢の列", module.INPUT_COLUMNS, list(input_rows))
        same("入力の形の語彙", list(module.INPUT_FORMS), ticked(input_rows.get(module.INPUT_FORM, ["", ""])[1])[1:])
    else:
        problems.append(f"{heading} が無い")
    heading = "### 押すと出すまとまり（任意の列。#1812）"
    if heading in tables:
        same("押すと出すまとまりの列", [module.REVEAL_COLUMN], [ticked(r[0])[0] for r in rows_of(section(tables, heading))])
        same("遷移の任意の列", module.OPTIONAL_COLUMNS[module.TRANSITIONS], [module.REVEAL_COLUMN])
    else:
        problems.append(f"{heading} が無い")
    heading = "### 出す利用者（任意の列。#1813）"
    if heading in tables:
        same("出す利用者の列", [module.VIEWER_COLUMN], [ticked(r[0])[0] for r in rows_of(section(tables, heading))])
        same("項目の任意の列の組", module.OPTIONAL_GROUPS[module.ITEMS], [module.INPUT_COLUMNS, [module.VIEWER_COLUMN]])
        same("組の順（入力の形と選択肢の組の後ろ）", "入力の形と選択肢の組を置くならその後ろ" in section(tables, heading), True)
    else:
        problems.append(f"{heading} が無い")
    pointer = re.search(r"^親を指す文の終わり: (.+)$", prose, flags=re.MULTILINE)
    same("親を指す文の終わり（#1603）", list(module.POINTER_ENDINGS), re.findall(r"`([^`]+)`", pointer.group(1)) if pointer else None)
    words = re.search(r"^親を指す言葉: (.+)$", prose, flags=re.MULTILINE)
    same("親を指す言葉（#1603）", list(module.PARENT_WORDS), re.findall(r"`([^`]+)`", words.group(1)) if words else None)
    explain = re.search(r"^\| `([^`]+)` \| [^|]*`([^`]+)` か `([^`]+)`（案件に 1 つまで", settings, flags=re.MULTILINE)
    same("設定の説明の既定", explain.groups() if explain else None, (module.EXPLAIN_KEY, *module.EXPLAIN_VALUES))
    return problems


REFERENCE_MUTATIONS = [
    ("入力の形の語彙を増やす", "tables", "`ラジオボタン`・`選択` のどれか。ほかの種類では空", "`ラジオボタン`・`選択`・`チェックボックス` のどれか。ほかの種類では空"),
    ("任意の列の名前を変える", "tables", "| `選択肢` | 入力の形が", "| `選べる値` | 入力の形が"),
    ("任意の列の小見出しを消す", "tables", "### 入力の形と選択肢（任意の列。#1811）", "### 入力の形と選択肢"),
    ("出すまとまりの列の名前を変える", "tables", "| `出すまとまり` | 遷移元と遷移先が", "| `出すもの` | 遷移元と遷移先が"),
    ("出すまとまりの小見出しを消す", "tables", "### 押すと出すまとまり（任意の列。#1812）", "### 押すと出すまとまり"),
    ("出す利用者の列の名前を変える", "tables", "| `出す利用者` | その項目を見せる利用者", "| `見せる相手` | その項目を見せる利用者"),
    ("出す利用者の小見出しを消す", "tables", "### 出す利用者（任意の列。#1813）", "### 出す利用者"),
    ("出す利用者の組の順を変える", "tables", "入力の形と選択肢の組を置くならその後ろ", "入力の形と選択肢の組を置くならその前"),
    ("画面の列の名前を変える", "tables", "| `ステータス` | `下書き`・`記入中` のどちらか | いいえ |", "| `状態` | `下書き`・`記入中` のどちらか | いいえ |"),
    ("画面の列を空でよいにする", "tables", "| `主たる利用者` | 主に使う人（ロール） | いいえ |", "| `主たる利用者` | 主に使う人（ロール） | はい |"),
    ("ステータスを増やす", "tables", "`下書き`・`記入中` のどちらか", "`下書き`・`記入中`・`確定` のどれか"),
    ("種別を減らす", "tables", "| `static` | 中身の決まった表示（ヘルプ・規約） |\n", ""),
    ("入口の種別を変える", "tables", "| `top` | 入口の画面。検査はここから遷移で辿る |", "| `top` | トップの画面 |"),
    ("項目の種類を変える", "tables", "| `一覧の列` | 一覧の列。", "| `列` | 一覧の列。"),
    ("遷移の列を足す", "tables", "| `結果` | ステータスの遷移・完了の知らせ | はい |", "| `結果` | ステータスの遷移・完了の知らせ | はい |\n| `種類` | 別タブ | はい |"),
    ("区切りを変える", "tables", "値を `、` で区切る", "値を `;` で区切る"),
    ("タブを親から辿らない", "tables", "（`tab` は親の画面が辿れれば辿れる）", "（タブも遷移で辿る）"),
    ("親を指す言葉を減らす", "prose", "親を指す言葉: `親の画面の仕様書`・`親画面の仕様書`", "親を指す言葉: `親の画面の仕様書`"),
    ("親を指す文の終わりを増やす", "prose", "親を指す文の終わり: `とおり`・`通り`・`と同じ`", "親を指す文の終わり: `とおり`・`通り`・`と同じ`・`参照`"),
    ("散文の節を表で持つにする", "prose", "| `## 7. 状態` | 散文 |", "| `## 7. 状態` | 表で持つ |"),
    ("散文の節の順を変える", "prose", "| `## 10. 同時編集` | 散文 |\n| `## 11. 表示ルール` | 散文 |", "| `## 11. 表示ルール` | 散文 |\n| `## 10. 同時編集` | 散文 |"),
    ("表を出す印を変える", "prose", "表を出す印 `<!-- screen-spec: 表 -->`", "表を出す印 `<!-- table -->`"),
    ("版の下限を変える", "boundary", "| `0.93.0` | `1.0.0` |", "| `0.94.0` | `1.0.0` |"),
    ("版の上限を変える", "boundary", "| `0.93.0` | `1.0.0` |", "| `0.93.0` | `0.94.0` |"),
    ("環境変数の名前を変える", "boundary", "環境変数 `SCREEN_SPEC_SPEC_LOOP`", "環境変数 `SPEC_LOOP_DIR`"),
    ("設定の profile の既定を変える", "tables", "か `未設定` | `未設定` |", "か `未設定` | `なし` |"),
    ("設定の説明の既定の値を変える", "tables", "`開く` か `閉じる`（案件に 1 つまで", "`開く` か `たたむ`（案件に 1 つまで"),
]
PROFILE_MUTATIONS = [
    ("profile を足す", "| `web-spa` | `profiles/web-spa/` |", "| `web-spa` | `profiles/web-spa/` |\n| `desktop` | `profiles/desktop/` |"),
    ("列の名前を変える", "| `screens.csv` | `パス` |", "| `screens.csv` | `ルート` |"),
    ("列の表を変える", "| `transitions.csv` | `種類` |", "| `screens.csv` | `種類` |"),
    ("種類の値を変える", "`同じタブ`・`別タブ` のどちらで", "`同じタブ`・`別タブ`・`窓` のどれで"),
    ("パスを空にしてよい種別を変える", "種別が `tab`・`dialog` のときだけ空でよい", "種別が `tab` のときだけ空でよい"),
    ("小見出しを落とす", "| `一覧の送り方` | ページ番号か", "| `送り方` | ページ番号か"),
    ("共通仕様の小見出しを変える", "| `アプリの外枠` | 共通ヘッダー", "| `外枠` | 共通ヘッダー"),
    ("言い回しを変える", "`N/A。実現方式が未定` と書いておける", "`N/A。方式が未定` と書いておける"),
    ("誰が決めるかを落とす", "| `一覧の送り方` | 利用者 | `shared/qa.csv` |\n", ""),
    ("起票する表を変える", "| `パス` | 開発者 | `spec/qa-dev.csv` |", "| `パス` | 開発者 | 開発者が決める |"),
    ("起票する表を入れ替える", "| `パス` | 開発者 | `spec/qa-dev.csv` |", "| `パス` | 開発者 | `shared/qa.csv` |"),
    ("起票する表の順を変える", "| 見た目と閉じ方は利用者、URL は開発者 | `shared/qa.csv`・`spec/qa-dev.csv` |", "| 見た目と閉じ方は利用者、URL は開発者 | `spec/qa-dev.csv`・`shared/qa.csv` |"),
    ("節の名前を変える", "`## 実現方式: <profile>` を 1 つ置き、下の「仕様書の小見出し」", "`## 方式: <profile>` を 1 つ置き、下の「仕様書の小見出し」"),
]


def load(path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_screens_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    names = [case[0] for case in CASES]
    assert len(names) == len(set(names)), "試料の名前が重複している"
    killers = {killer for *_, killer in MUTATIONS}
    assert killers <= set(names), f"変異の殺す試料が無い: {killers - set(names)}"
    with tempfile.TemporaryDirectory(prefix="check-screens-test-") as tmp:
        tmp_path = Path(tmp)
        plugins = tmp_path / "plugins"
        plugin = copy_plugin(PLUGIN, plugins / "screen-spec")
        sibling = copy_spec_loop(plugins / "spec-loop")
        results = run_cases(plugin, sibling, tmp_path / "work")
        for case in CASES:
            result = results[case[0]]
            check(f"試料が期待どおりでない: {case[0]}", as_expected(case, result), f"exit={result[0]} {result[1][-500:]}")

        module = load(plugin / "scripts" / TARGET)
        docs = {"tables": (REFS / "tables.md").read_text(encoding="utf-8"), "prose": (REFS / "prose.md").read_text(encoding="utf-8"),
                "boundary": (REFS / "spec-loop.md").read_text(encoding="utf-8")}
        problems = reference_mismatches(module, docs["tables"], docs["prose"], docs["boundary"])
        check("本体の定数が references と一致しない", not problems, "; ".join(problems))
        profiles_md = (REFS / "profiles.md").read_text(encoding="utf-8")
        directories = sorted(d.name for d in (PLUGIN / "profiles").iterdir() if d.is_dir())
        problems = profile_mismatches(module, profiles_md, directories)
        check("本体の profile の定数が references/profiles.md・profiles/ と一致しない", not problems, "; ".join(problems))
        check("崩すと不一致になる: profiles/ のディレクトリを足す", bool(profile_mismatches(module, profiles_md, directories + ["desktop"])))
        problems = external_mismatches(module, profiles_md, docs["tables"])
        check("本体の外部の profile の定数が references と一致しない", not problems, "; ".join(problems))
        design_md = (REFS / "design-system.md").read_text(encoding="utf-8")
        build_outputs = (DESIGN_SYSTEM / "scripts" / "build-outputs.py").read_text(encoding="utf-8")
        problems = design_mismatches(module, design_md, docs["tables"], build_outputs)
        check("本体のデザインシステムの定数が references・design-system の build-outputs.py と一致しない", not problems, "; ".join(problems))
        for name, which, before, after in DESIGN_MUTATIONS:
            texts = {"design": design_md, "tables": docs["tables"], "build": build_outputs}
            if texts[which].count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {texts[which].count(before)} 回現れる")
                continue
            texts[which] = texts[which].replace(before, after)
            check(f"崩すと不一致になる: {name}", bool(design_mismatches(module, texts["design"], texts["tables"], texts["build"])))
        problems = pairing_mismatches(module, design_md, build_outputs)
        check("本体の UI プロファイルとの組み合わせの定数が references・design-system の build-outputs.py と一致しない", not problems, "; ".join(problems))
        for name, which, before, after in PAIRING_MUTATIONS:
            texts = {"design": design_md, "build": build_outputs}
            if texts[which].count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {texts[which].count(before)} 回現れる")
                continue
            texts[which] = texts[which].replace(before, after)
            check(f"崩すと不一致になる: {name}", bool(pairing_mismatches(module, texts["design"], texts["build"])))
        seed = int(os.environ.get("CHECK_SCREENS_SEED") or random.SystemRandom().randrange(2 ** 32))
        print(f"test_range_property_A1: seed={seed}")
        problems = test_range_property_A1(module, seed)
        check(f"test_range_property_A1（seed={seed}）", not problems, "; ".join(problems[:5]))
        source_text = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after) in enumerate(RANGE_MUTATIONS):
            if source_text.count(before) != 1:
                check(f"変異が届いていない（性質）: {name}", False, f"壊す箇所が {source_text.count(before)} 回現れる")
                continue
            broken = tmp_path / f"range-mut{index}.py"
            broken.write_text(source_text.replace(before, after), encoding="utf-8")
            check(f"性質を破る変異が test_range_property_A1 を生き残った: {name}（seed={seed}）", bool(test_range_property_A1(load(broken), seed)))
        for name, which, before, after in EXTERNAL_MUTATIONS:
            text = profiles_md if which == "profiles" else docs["tables"]
            if text.count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {text.count(before)} 回現れる")
                continue
            broken = text.replace(before, after)
            args = (broken, docs["tables"]) if which == "profiles" else (profiles_md, broken)
            check(f"崩すと不一致になる: {name}", bool(external_mismatches(module, *args)))
        for name, before, after in PROFILE_MUTATIONS:
            if profiles_md.count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {profiles_md.count(before)} 回現れる")
                continue
            check(f"崩すと不一致になる: {name}", bool(profile_mismatches(module, profiles_md.replace(before, after), directories)))
        for name, which, before, after in REFERENCE_MUTATIONS:
            if docs[which].count(before) != 1:
                check(f"崩すと不一致になる: {name}", False, f"崩す箇所が {docs[which].count(before)} 回現れる")
                continue
            broken = dict(docs)
            broken[which] = docs[which].replace(before, after)
            check(f"崩すと不一致になる: {name}", bool(reference_mismatches(module, broken["tables"], broken["prose"], broken["boundary"])))

        source = (PLUGIN / "scripts" / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {count} 回現れる")
                continue
            root = tmp_path / f"mut{index}" / "plugins"
            mutated = copy_plugin(PLUGIN, root / "screen-spec")
            copy_spec_loop(root / "spec-loop")
            (mutated / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            case = next(c for c in CASES if c[0] == killer)
            result = run_cases(mutated, root / "spec-loop", tmp_path / f"mutwork{index}", only=killer)[killer]
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", not as_expected(case, result), result[1][-300:])

        problems = oo_problems(plugin, tmp_path)
        check("-OO の引数なしで使い方の誤り（2）にならない", not problems, "; ".join(problems))
        for index, (name, before, after) in enumerate(OO_MUTATIONS):
            if source.count(before) != 1:
                check(f"変異が届いていない: {name}", False, f"壊す箇所が {source.count(before)} 回現れる")
                continue
            mutated = copy_plugin(PLUGIN, tmp_path / f"oo-mut{index}" / "screen-spec")
            (mutated / "scripts" / TARGET).write_text(source.replace(before, after), encoding="utf-8")
            check(f"変異が生き残った: {name}", bool(oo_problems(mutated, tmp_path)))

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(CASES)} 件・変異 {len(MUTATIONS) + len(OO_MUTATIONS)} 件・references の崩し {len(REFERENCE_MUTATIONS) + len(PROFILE_MUTATIONS) + len(EXTERNAL_MUTATIONS) + len(DESIGN_MUTATIONS) + len(PAIRING_MUTATIONS) + 1} 件・"
          f"性質の変異 {len(RANGE_MUTATIONS)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
