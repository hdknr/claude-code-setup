#!/usr/bin/env python3
"""`build-mock.py` の失敗の分岐（#1815）の回帰テスト。

    python3 scripts/test-build-mock-failures.py              # CI で回す部分（埋め込み・印・検査・フック・原本との一致・変異）
    python3 scripts/test-build-mock-failures.py --browser    # 手元で回す部分（ヘッドレスの Chrome で開き、失敗を選ぶ）

**本体はプラグインの中にある**（`plugins/screen-spec/scripts/build-mock.py`）。正本の試料は `test-build-mock.py` の `base_files()` に、
種類 `ボタン` の項目の `エラーメッセージ`（遷移 1 つの `I-013`・条件で分かれる `I-021`（未定）・遷移の無い `I-022`・行き先が表に無い遷移の `I-023`・
ダイアログの `I-040`・タブの `I-050`・描き方の差し替えの `I-080`）と、失敗を持たない条件で分かれるボタン `I-016` を足したもの。
一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、`python3 -I` で走らせる。

**CI で回す部分**（引数なし）が見るもの:

1. **埋め込み**——失敗（ボタンの番号 → 文と未決定の印）がテストの書いた期待のとおりに埋め込まれ、文から `D-` が外れ、入力の項目の `エラーメッセージ` は失敗にならない。
   失敗の描き方の JS・CSS が載り、外を指す読み込みが無く、書くのは出力の 1 ファイル。
2. **失敗を持たない案件**——失敗の JSON・JS・CSS が無い（前と同じバイトは差分テストが見る——計画ファイル `docs/plans/issue-1815.md`）。
3. **検査**——同じ正本に `check-screens.py` を当てても、ボタンの `エラーメッセージ` を違反に挙げない。
4. **MkDocs のフック**——`write-screens.py mkdocs` で登録した正本のフックを偽の `File` で呼び、サイトのモックに失敗と失敗の描き方が載る（`test-screen-spec-pages.py` の足場を読み込む）。
5. **本体の定数が `references/mock.md` の「失敗の分岐（#1815）」と一致する**（崩すと不一致になる陽性対照つき）。
6. **変異**——本体を 1 箇所ずつ壊し、名指しした試料が期待どおりでなくなる（壊す箇所が本体にちょうど 1 回現れることを先に確かめる）。

**手元で回す部分**（`--browser`）は、`test-build-mock.py` と同じヘッドレスの Chrome と `node` で、ネットワークを切ってモックを `file://` で開き、
失敗を持つボタンを押すと `#stage` の外の欄に遷移と失敗が並ぶこと・失敗を選ぶと画面が移らずにボタンの直後にエラーが出ること（未定なら印）・遷移の選び・
閉じ方とフォーカス・ダイアログとタブと描き方の差し替えの画面・`?view=app`・利用者の押下（CDP のマウス）を見る。本体を壊したモックで NG になる陽性対照も回す。
道具が無ければ 3 で終わる（回せなかったことを緑にしない）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、`HOME` を一時ディレクトリにし、`CLAUDE_CONFIG_DIR`・`SCREEN_SPEC_SPEC_LOOP`・`SPEC_PROFILE_CLONE` を外す。
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REAL_REPO = Path(__file__).resolve().parent.parent
SCREEN_SPEC = REAL_REPO / "plugins" / "screen-spec"
TARGET = "build-mock.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TB = load(REAL_REPO / "scripts" / "test-build-mock.py", "test_build_mock_for_failures")
TS = load(REAL_REPO / "scripts" / "test-build-mock-samples.py", "test_build_mock_samples_for_failures")
TP = TS.TP

DATA = "requirements/screens/data/"
EXTERNAL = TS.EXTERNAL

# v2 の項目（同じ番号は v1 の行を置き換える）と遷移
ITEMS = ("I-013,S-001,操作,4,新規,ボタン,,,,,登録できなかった（D-S-001）,,,F-002\n"
         "I-016,S-001,操作,8,印刷,ボタン,,,,,,,,F-001\n"
         "I-021,S-002,操作,2,保存,ボタン,,,,,未定（Q-R-003）,,,F-002\n"
         "I-022,S-002,操作,3,下書き,ボタン,,,,,下書きを保存できなかった,,,F-002\n"
         "I-023,S-002,操作,4,送信,ボタン,,,,,送れなかった,,,F-002\n"
         "I-040,S-004,操作,1,閉じる,ボタン,,,,,閉じられなかった,,,F-002\n"
         "I-050,S-005,操作,1,履歴へ,ボタン,,,,,履歴を開けなかった,,,F-001\n"
         )
TRANSITIONS = ("T-020,S-001,I-016,,一覧から印刷するとき,S-003,,F-001\n"
               "T-021,S-001,I-016,,登録から印刷するとき,S-002,,F-001\n"
               "T-022,S-002,I-023,,送るとき,S-404,,F-002\n")   # 行き先が画面の表に無い
EXPECTED = {
    "heading": " の遷移と失敗",
    "prefix": "失敗（画面は移らない）: ",
    "items": {
        "I-013": {"message": "登録できなかった", "undecided": False},
        "I-021": {"message": "未定（Q-R-003）", "undecided": True},
        "I-022": {"message": "下書きを保存できなかった", "undecided": False},
        "I-023": {"message": "送れなかった", "undecided": False},
        "I-040": {"message": "閉じられなかった", "undecided": False},
        "I-050": {"message": "履歴を開けなかった", "undecided": False},
        "I-080": {"message": "戻れなかった", "undecided": False},
    },
}
MARKS = ('<style id="screen-spec-failures">', "var F = DATA.failures;", "#stage .mock-error[data-undecided]")


def project_files(failures: bool = True) -> dict[str, str]:
    files = TB.base_files()
    if failures:
        key = "docs/v2/" + DATA + "screen-items.csv"
        files[key] = files[key].replace("I-080,S-008,操作,1,一覧へ戻る,ボタン,,,,,,,,F-001\n",
                                        "I-080,S-008,操作,1,一覧へ戻る,ボタン,,,,,戻れなかった,,,F-001\n") + ITEMS   # v2 の行を書き換える
        assert "戻れなかった" in files[key]
        files["docs/v2/" + DATA + "transitions.csv"] += TRANSITIONS
    return files


def failure_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    data = TB.embedded(page)
    problems = []
    if data.get("failures") != EXPECTED:
        problems.append(f"埋め込んだ失敗が期待と違う: {json.dumps(data.get('failures'), ensure_ascii=False)[:600]}")
    if "D-" in json.dumps(data.get("failures"), ensure_ascii=False):
        problems.append("失敗の文に D- の番号が残る")
    for mark in MARKS:
        if mark not in page:
            problems.append(f"失敗の描き方が載らない: {mark}")
    if "var F = DATA.failures;" in page and page.index("var F = DATA.failures;") > page.index("var RENDERERS = window.screenSpecRenderers"):
        problems.append("失敗の描き方が汎用の描き方より後ろにある")
    if EXTERNAL.search(page):
        problems.append(f"外を指す読み込みがある: {EXTERNAL.search(page).group(0)}")
    if result["built"] != ["mock/v2/index.html"]:
        problems.append(f"書いたファイルが {result['built']}")
    if result["wrote_elsewhere"]:
        problems.append("出力のほかを書いた")
    return problems


def absent_problems(result: dict) -> list[str]:
    if result["code"] != 0 or result["page"] is None:
        return [f"exit={result['code']}: {result['out'][-500:]}"]
    page = result["page"]
    found = [mark for mark in ('"failures"', "screen-spec-failures", "mock-error", "DATA.failures", " の遷移と失敗") if mark in page]
    return [f"失敗を持たないのに失敗の印がある: {found}"] if found else []


def check_problems(world, repo: Path) -> list[str]:
    """同じ正本に検査を当てても、ボタンのエラーメッセージを違反に挙げない（陽性対照: 表示の項目に書けば挙げる）。"""
    proc = subprocess.run([sys.executable, "-I", str(world.screen_spec / "scripts" / "check-screens.py"), str(repo / "docs")],
                          capture_output=True, text=True, cwd=repo.parent, env=world.env(repo.parent / "home"))
    # 未定（Q-R-003）は未決定として挙がる（違反ではない）——種類に合わない列の違反（「…の項目には書かない」）だけを見る
    lines = [line for line in (proc.stdout + proc.stderr).splitlines() if "エラーメッセージ" in line and "には書かない" in line]
    problems = [f"ボタンのエラーメッセージを検査が挙げる: {lines}"] if lines else []
    # 遷移の無いボタンは、失敗を持っても違反のまま（`references/mock.md` の「失敗の分岐（#1815）」）
    if "I-022" in (repo / "docs" / "v2" / DATA / "screen-items.csv").read_text(encoding="utf-8") and \
            "I-022: ボタン '下書き' を きっかけ にする遷移が無い" not in proc.stdout + proc.stderr:
        problems.append("失敗だけを持つ遷移の無いボタン（I-022）を検査が違反にしない")
    return problems


def hook_problems(world, work: Path) -> list[str]:
    """C5: 正本のフックが作るサイトのモックにも失敗が載る。"""
    files = TP.base_files()
    key = "docs/v1/" + DATA + "screen-items.csv"
    files[key] = files[key].replace("I-013,S-001,操作,4,新規,ボタン,,,,,,,,F-002\n", "I-013,S-001,操作,4,新規,ボタン,,,,,登録できなかった（D-S-001）,,,F-002\n")
    root, _, _, env = TP.project(work, world.screen_spec, files)
    pages = {"mocks.md": (root / "docs" / "mocks.md").read_text(encoding="utf-8")}
    _, _, warnings = TP.build(root, env, pages)
    problems = []
    for version in ("v1", "v2"):
        mock = root / "build" / "mkdocs" / "mock" / version / "index.html"
        if not mock.is_file():
            return [f"サイトのモック {version} が無い（警告: {warnings}）"]
        page = mock.read_text(encoding="utf-8")
        got = TB.embedded(page).get("failures", {}).get("items")
        if got != {"I-013": {"message": "登録できなかった", "undecided": False}}:
            problems.append(f"サイトのモック {version} に失敗が載らない: {got}")
        if "var F = DATA.failures;" not in page:
            problems.append(f"サイトのモック {version} に失敗の描き方が載らない")
    return problems


def test_cases(world, script: Path | None = None, only: list[str] | None = None) -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}

    def want(name: str) -> bool:
        return only is None or name in only

    if want("good"):
        repo = world.project("good", project_files())
        results["good"] = failure_problems(world.run(repo, script))
        results["check"] = check_problems(world, repo)
    if want("absent"):
        results["absent"] = absent_problems(world.run(world.project("absent", project_files(False)), script))
    if want("samples"):   # 見本のデータを置いた案件でも、失敗と見本の描き方が両方載る
        files = project_files()
        files["docs/screen-spec/samples/S-002.csv"] = "項目,値\nI-020,田中\n"
        got = world.run(world.project("samples", files), script)
        problems = failure_problems(got)
        if got["page"] and "var S = DATA.samples;" not in got["page"]:
            problems.append("見本の描き方が載らない")
        results["samples"] = problems
    return results


def reference_mismatches(module, mock_md: str) -> list[str]:
    problems = []
    text = TB.section(mock_md, "## 失敗の分岐（#1815）")
    cells = TB.table_cells(text)

    def same(what: str, ours, theirs) -> None:
        if ours != theirs:
            problems.append(f"{what}: 本体 {ours!r} ／ references {theirs!r}")

    same("失敗を引く列", f"種類 `{module.screens_check.BUTTON}` の `{module.FAILURE_COLUMN}`", cells.get("失敗を引く列"))
    same("欄の見出しの後ろ", f"`{module.FAILURE_HEADING}`", cells.get("欄の見出しの後ろ"))
    same("失敗の選びの前置き", f"`{module.FAILURE_PREFIX}`", cells.get("失敗の選びの前置き"))
    return problems


REFERENCE_MUTATIONS = [
    ("| 失敗を引く列 | 種類 `ボタン` の `エラーメッセージ` |", "| 失敗を引く列 | 種類 `入力` の `エラーメッセージ` |"),
    ("| 欄の見出しの後ろ | ` の遷移と失敗` |", "| 欄の見出しの後ろ | ` の遷移` |"),
    ("| 失敗の選びの前置き | `失敗（画面は移らない）: ` |", "| 失敗の選びの前置き | `失敗: ` |"),
]

# 本体の変異（名前, 壊す前, 壊した後, 落ちるはずの試料）
MUTATIONS = [
    ("入力の項目も失敗にする", "        if item.get(\"種類\") == screens_check.BUTTON and message:\n", "        if message:\n", "good"),
    ("未決定の印を見ない", '"undecided": bool(checker.find_markers(screens_check.mask_undecided(message)))}',
     '"undecided": False}', "good"),
    ("D- を外す前の行から引く", "    failures = failures_of(data[\"items\"], checker)", "    failures = failures_of(list(items_raw.values()), checker)", "good"),
    ("失敗を埋め込まない", "    if failures:\n        data[\"failures\"]", "    if False:\n        data[\"failures\"]", "good"),
    ("失敗の描き方を載せない", '    failure_script = f"<script>{FAILURE_APP}</script>\\n" if failures else ""\n', '    failure_script = ""\n', "good"),
    ("失敗の無い案件にも CSS を載せる", '    failure_style = f\'\\n<style id="screen-spec-failures">{FAILURE_STYLE}</style>\' if failures else ""\n',
     '    failure_style = f\'\\n<style id="screen-spec-failures">{FAILURE_STYLE}</style>\'\n', "absent"),
    ("失敗の描き方を汎用の描き方の後ろに置く", "{kit_script}{sample_script}{failure_script}<script>{APP}</script>",
     "{kit_script}{sample_script}<script>{APP}</script>{failure_script}", "good"),
]
CHECK_MUTATION = ("ボタンのエラーメッセージを違反にする", '                    if name == "エラーメッセージ" and kind == BUTTON:\n',
                  '                    if False:\n', "check")


def mutation_results(world) -> list[tuple[str, bool, str]]:
    out = []
    for index, (name, before, after, case) in enumerate(MUTATIONS + [CHECK_MUTATION]):
        target = "check-screens.py" if (name, before, after, case) == CHECK_MUTATION else TARGET
        source = (SCREEN_SPEC / "scripts" / target).read_text(encoding="utf-8")
        if source.count(before) != 1:
            out.append((name, False, f"壊す箇所が本体に {source.count(before)} 回現れる"))
            continue
        root = world.tmp / "mut" / str(index)
        shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
        (root / "screen-spec" / "scripts" / target).write_text(source.replace(before, after), encoding="utf-8")
        if target == TARGET:
            problems = test_cases(world, root / "screen-spec" / "scripts" / TARGET, only=[case]).get(case, [])
        else:
            saved = world.screen_spec
            world.screen_spec = root / "screen-spec"
            try:
                problems = check_problems(world, world.project("check-mut", project_files()))
            finally:
                world.screen_spec = saved
        out.append((name, bool(problems), problems[0] if problems else f"試料 {case} が緑のまま"))
    return out


# ---- 手元で回す部分

PAGE_PROBE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  const panel = document.getElementById('chooser-panel');
  const go = async (id) => { location.hash = '#'; await wait(); location.hash = '#screen=' + encodeURIComponent(id); await wait(); await wait(); };
  const visible = (n) => !!n && getComputedStyle(n).display !== 'none' && n.getClientRects().length > 0;
  const btn = (no) => stage.querySelector(`[data-role="button"][data-item="${no}"]`);
  const options = () => panel.hidden ? null : Array.from(panel.querySelectorAll('#chooser-body button')).map((b) =>
    [b.getAttribute('data-transition') || ('失敗:' + b.getAttribute('data-failure')), b.textContent]);
  const heading = () => { const h = panel.querySelector('#chooser-body .chooser > div'); return h ? h.textContent : null; };
  const errors = () => Array.from(stage.querySelectorAll('[data-role="failure"]')).map((e) => ({
    no: e.getAttribute('data-failure'), text: e.textContent, role: e.getAttribute('role'), undecided: e.hasAttribute('data-undecided'),
    afterButton: !!(e.previousElementSibling && e.previousElementSibling.getAttribute('data-item') === e.getAttribute('data-failure')),
    visible: visible(e), dashed: getComputedStyle(e).borderTopStyle }));
  const state = () => ({ hash: location.hash, current: stage.getAttribute('data-current-screen'), first: stage.firstElementChild });
  const press = async (no) => { const b = btn(no); if (!b) return false; b.click(); await wait(); return true; };
  const pick = async (kind) => {
    const b = panel.hidden ? null : panel.querySelector(kind.startsWith('T-') ? `#chooser-body button[data-transition="${kind}"]` : '#chooser-body button[data-failure]');
    if (!b) return false; b.click(); await wait(); await wait(); return true;
  };
  const focused = () => document.activeElement ? (document.activeElement.getAttribute('data-item') || document.activeElement.getAttribute('data-failure')
    && ('失敗:' + document.activeElement.getAttribute('data-failure')) || document.activeElement.getAttribute('data-transition') || document.activeElement.tagName) : null;
  const explainText = () => (document.getElementById('explain') || {}).textContent || '';
  const escape = async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await wait(); };
  const out = { view: document.documentElement.classList.contains('view-app') };

  // 遷移 1 つのボタン（I-013）——欄に遷移と失敗。失敗を選ぶと画面は移らずにエラー
  await go('S-001');
  await press('I-013');
  out.oneOptions = options(); out.oneHeading = heading(); out.oneFocus = focused();
  out.panelOutside = !stage.contains(panel) && visible(panel);
  const before = state();
  await pick('failure');
  const after = state();
  out.oneFail = { sameHash: before.hash === after.hash, sameScreen: before.current === after.current && after.current === 'S-001',
    sameElement: before.first === after.first, panelHidden: panel.hidden, errors: errors(), focus: focused(), message: document.getElementById('message').textContent };
  // 同じボタンで遷移を選ぶと遷移し、エラーは消える
  await press('I-013');
  await pick('T-001');
  out.oneFollow = { current: stage.getAttribute('data-current-screen'), panelHidden: panel.hidden, errors: errors() };

  // 条件で分かれるボタン（I-021。未定）・遷移の無いボタン（I-022）・行き先が表に無い遷移（I-023）
  await go('S-002');
  await press('I-021');
  out.twoOptions = options();
  await pick('failure');
  out.twoFail = { current: stage.getAttribute('data-current-screen'), errors: errors() };
  await press('I-022');
  out.noneOptions = options();
  await pick('failure');
  out.replaced = errors();
  await press('I-023');
  await pick('T-022');
  out.missing = { current: stage.getAttribute('data-current-screen'), panelHidden: panel.hidden, message: document.getElementById('message').textContent };
  await press('I-022');
  await pick('failure');
  out.messageAfterFail = document.getElementById('message').textContent;
  out.aria = { failing: btn('I-022') && btn('I-022').getAttribute('aria-disabled'), failingGray: btn('I-022') && btn('I-022').classList.contains('no-transition'),
    cursor: btn('I-022') && getComputedStyle(btn('I-022')).cursor };
  // 失敗の欄どうしの入れ替え——前のボタン（I-021）にフォーカスを戻さない（戻すと説明の欄が I-021 の遷移になる）
  await go('S-002');
  await press('I-021');
  await press('I-022');
  out.ownSwitch = { options: options(), explain: explainText() };
  await escape();
  out.formValue = (stage.querySelector('[data-item="I-020"]') || {}).value;

  // 閉じ方——Escape・「閉じる」はボタンにフォーカスを戻す
  await press('I-021');
  await escape();
  out.escape = { panelHidden: panel.hidden, focus: focused() };
  await press('I-022');
  document.getElementById('chooser-close').click(); await wait();
  out.close = { panelHidden: panel.hidden, focus: focused() };
  // 欄を開いたまま描き直すと閉じる
  await press('I-021');
  await go('S-003');
  out.rerender = { panelHidden: panel.hidden };

  // 失敗を持たない条件で分かれるボタン（I-016）の欄を開いてから失敗を持つボタン（I-013）を押し、「閉じる」——フォーカスは I-013 に戻る
  await go('S-001');
  await press('I-016');
  out.plainOptions = options();
  await press('I-013');
  out.switchedOptions = options();
  out.switchedExplain = explainText();
  document.getElementById('chooser-close').click(); await wait();
  out.switchedClose = { panelHidden: panel.hidden, focus: focused() };
  // 逆——失敗の欄を開いてから I-016 を押すと汎用の欄に入れ替わり、Escape で I-016 に戻る
  await press('I-013');
  await press('I-016');
  out.backOptions = options();
  await escape();
  out.backEscape = { panelHidden: panel.hidden, focus: focused() };
  // 失敗を持たないボタン（I-031。遷移 1 つ）は今までどおり押すとすぐ遷移する
  await go('S-003');
  await press('I-031');
  out.plainFollow = { current: stage.getAttribute('data-current-screen'), panelHidden: panel.hidden };

  // 失敗を持たない遷移の無いボタン（S-006 の I-060）は今までどおり押せないと読ませる
  await go('S-006');
  out.plainDisabled = btn('I-060') && btn('I-060').getAttribute('aria-disabled');
  out.plainCursor = btn('I-060') && getComputedStyle(btn('I-060')).cursor;

  // ダイアログ・タブ・描き方の差し替えの画面
  for (const [screen, no, key] of [['S-004', 'I-040', 'dialog'], ['S-005', 'I-050', 'tab'], ['S-008', 'I-080', 'renderer']]) {
    await go(screen);
    const s0 = state();
    await press(no);
    const opts = options();
    await pick('failure');
    const s1 = state();
    out[key] = { options: opts, sameHash: s0.hash === s1.hash, current: s1.current, sameElement: s0.first === s1.first, errors: errors() };
  }
  return out;
}"""

# 見本のテストの足場（Chrome を CDP で動かす）に、フォーカスの再現を足す——ヘッドレスの Chrome はページにフォーカスが無く、
# `focus()` で focus の受け手が走らない（利用者のウィンドウでは走る）。走らないと、前のきっかけにフォーカスが戻って説明の欄が書き換わる形を見られない
FOCUS = "await send('Page.enable');\n"
assert TS.PROBE.count(FOCUS) == 1
PROBE = TS.PROBE.replace(FOCUS, FOCUS + "await send('Emulation.setFocusEmulationEnabled', { enabled: true });\n")

# 利用者の押下（CDP のマウス）——ボタンを押して欄を開き、失敗の選びを押す
REAL_SETUP_BUTTON = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  location.hash = '#screen=S-001'; await wait(); await wait();
  const b = document.querySelector('#stage [data-role="button"][data-item="I-013"]');
  if (!b) return { error: 'ボタンが無い' };
  b.scrollIntoView({ block: 'center' }); await wait();
  const r = b.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}"""
REAL_CHECK_BUTTON = r"""async function () {
  await new Promise((r) => setTimeout(r, 60));
  const panel = document.getElementById('chooser-panel');
  return { hash: location.hash, panelOpen: !panel.hidden,
    options: Array.from(panel.querySelectorAll('#chooser-body button')).map((b) => b.getAttribute('data-transition') || 'failure') };
}"""
REAL_SETUP_FAILURE = r"""async function () {
  const wait = () => new Promise((r) => setTimeout(r, 60));
  location.hash = '#screen=S-001'; await wait(); await wait();
  window.__first = document.getElementById('stage').firstElementChild;
  document.querySelector('#stage [data-role="button"][data-item="I-013"]').click(); await wait();
  const b = document.querySelector('#chooser-panel:not([hidden]) button[data-failure]');
  if (!b) return { error: '欄に失敗が無い' };
  b.scrollIntoView({ block: 'center' }); await wait();
  const r = b.getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}"""
REAL_CHECK_FAILURE = r"""async function () {
  await new Promise((r) => setTimeout(r, 60));
  const stage = document.getElementById('stage');
  return { hash: location.hash, sameElement: stage.firstElementChild === window.__first,
    errors: Array.from(stage.querySelectorAll('[data-role="failure"]')).map((e) => e.textContent),
    panelHidden: document.getElementById('chooser-panel').hidden };
}"""


def browser_rows(world, chrome: str, node: str, script: Path | None = None) -> tuple[list[tuple[str, bool, str]] | None, str]:
    tag = f"b{world.count}"
    files = project_files()
    files["docs/screen-spec/samples/S-002.csv"] = "項目,値\nI-020,田中\n"   # 見本のデータを置いた案件でも動く
    repo = world.project(f"{tag}-browser", files)
    got = world.run(repo, script)
    if got["code"] != 0:
        return None, f"モックを作れない: {got['out'][-300:]}"
    path = str(repo / "build" / "mock" / "v2" / "index.html")
    plan = world.tmp / f"{tag}-plan.json"
    plan.write_text(json.dumps({"mocks": [{"name": "page", "path": path}, {"name": "app", "path": path, "query": "?view=app"}],
                                "probe": PAGE_PROBE,
                                "realClicks": [{"name": "button", "path": path, "setup": REAL_SETUP_BUTTON, "check": REAL_CHECK_BUTTON},
                                               {"name": "failure", "path": path, "setup": REAL_SETUP_FAILURE, "check": REAL_CHECK_FAILURE}]},
                               ensure_ascii=False), encoding="utf-8")
    probe = world.tmp / f"{tag}-probe.mjs"
    probe.write_text(PROBE, encoding="utf-8")
    result = world.tmp / f"{tag}-result.json"
    proc = subprocess.run([node, str(probe), chrome, str(plan), str(result)], capture_output=True, text=True, timeout=150)
    if proc.returncode != 0 or not result.is_file():
        return None, f"node が失敗した: {proc.returncode} {(proc.stdout + proc.stderr)[-300:]}"
    out = json.loads(result.read_text(encoding="utf-8"))
    if "error" in out:
        return None, out["error"]
    rows: list[tuple[str, bool, str]] = []

    def row(what: str, ok: bool, detail: object = "") -> None:
        rows.append((what, bool(ok), json.dumps(detail, ensure_ascii=False)[:300] if not isinstance(detail, str) else detail[:300]))

    for label in ("page", "app"):
        p = out["results"][label]
        tagged = "?view=app で" if label == "app" else ""
        if label == "app":
            row("?view=app で開いている", p.get("view") is True, p.get("view"))
        row(f"{tagged}遷移 1 つのボタン（I-013）を押すと、#stage の外の欄に「新規 の遷移と失敗」・遷移 T-001・失敗が並び、最初の選びにフォーカスが移る",
            p.get("oneOptions") == [["T-001", "T-001: 条件なし → 受注登録"], ["失敗:I-013", "失敗（画面は移らない）: 登録できなかった"]]
            and p.get("oneHeading") == "新規 の遷移と失敗" and p.get("panelOutside") and p.get("oneFocus") == "T-001",
            {"options": p.get("oneOptions"), "heading": p.get("oneHeading"), "outside": p.get("panelOutside"), "focus": p.get("oneFocus")})
        f1 = p.get("oneFail") or {}
        row(f"{tagged}失敗を選ぶと画面は移らず（#screen=・data-current-screen・画面の要素が同じ）、ボタンの直後にエラー（role=alert）が出て、欄が閉じ、ボタンにフォーカスが戻る",
            f1.get("sameHash") and f1.get("sameScreen") and f1.get("sameElement") and f1.get("panelHidden")
            and f1.get("errors") == [{"no": "I-013", "text": "登録できなかった", "role": "alert", "undecided": False, "afterButton": True, "visible": True, "dashed": "solid"}]
            and f1.get("focus") == "I-013" and f1.get("message") == "", f1)
        ff = p.get("oneFollow") or {}
        row(f"{tagged}同じボタンで遷移（T-001）を選ぶと今までどおり遷移し、エラーは消える", ff.get("current") == "S-002" and ff.get("panelHidden") and ff.get("errors") == [], ff)
        t2 = p.get("twoFail") or {}
        row(f"{tagged}条件で分かれるボタン（I-021）は遷移 2 つと失敗を並べ、出し方が未定の失敗は未定の印（未定（Q-R-003））と data-undecided の破線で出る",
            [o[0] for o in p.get("twoOptions") or []] == ["T-003", "T-004", "失敗:I-021"] and t2.get("current") == "S-002"
            and t2.get("errors") == [{"no": "I-021", "text": "未定（Q-R-003）", "role": "alert", "undecided": True, "afterButton": True, "visible": True, "dashed": "dashed"}],
            {"options": p.get("twoOptions"), "fail": t2})
        row(f"{tagged}遷移の無いボタン（I-022）は失敗だけを並べ、選ぶと前のエラー（I-021）と入れ替わる（画面の中に 1 つ）",
            p.get("noneOptions") == [["失敗:I-022", "失敗（画面は移らない）: 下書きを保存できなかった"]]
            and [e["no"] for e in p.get("replaced") or []] == ["I-022"], {"options": p.get("noneOptions"), "errors": p.get("replaced")})
        ms = p.get("missing") or {}
        row(f"{tagged}欄の遷移の行き先が画面の表に無い（T-022）なら、移らずに欄を閉じ「画面の表に無い」と出す",
            ms.get("current") == "S-002" and ms.get("panelHidden") and "S-404" in (ms.get("message") or ""), ms)
        row(f"{tagged}見本のデータを置いた案件でも、入力の項目（I-020）は見本の値のまま", p.get("formValue") == "田中", p.get("formValue"))
        row(f"{tagged}失敗を選ぶと、前の操作の知らせ（「…が画面の表に無い」）は消える", p.get("messageAfterFail") == "", p.get("messageAfterFail"))
        ar = p.get("aria") or {}
        row(f"{tagged}遷移の無いボタンも失敗を持てば灰色のまま aria-disabled=false・カーソルは pointer（押せると見せる）。失敗を持たない遷移の無いボタン（I-060）は aria-disabled=true・not-allowed のまま",
            ar.get("failing") == "false" and ar.get("failingGray") is True and ar.get("cursor") == "pointer"
            and p.get("plainDisabled") == "true" and p.get("plainCursor") == "not-allowed", {"aria": ar, "plain": [p.get("plainDisabled"), p.get("plainCursor")]})
        os_ = p.get("ownSwitch") or {}
        row(f"{tagged}失敗の欄（I-021）を開いたまま別の失敗を持つボタン（I-022）を押すと欄が入れ替わり、前のボタンにフォーカスを戻さない（説明の欄が I-021 の遷移にならない）",
            [o[0] for o in os_.get("options") or []] == ["失敗:I-022"] and "T-003" not in (os_.get("explain") or ""), os_)
        es, cl, rr = p.get("escape") or {}, p.get("close") or {}, p.get("rerender") or {}
        row(f"{tagged}Escape・「閉じる」で欄が閉じ、押したボタンにフォーカスが戻る。描き直すと欄は閉じる",
            es.get("panelHidden") and es.get("focus") == "I-021" and cl.get("panelHidden") and cl.get("focus") == "I-022" and rr.get("panelHidden"),
            {"escape": es, "close": cl, "rerender": rr})
        sc = p.get("switchedClose") or {}
        row(f"{tagged}汎用の欄（I-016）を開いたまま失敗を持つボタン（I-013）を押すと欄が入れ替わり、「閉じる」でフォーカスは I-013 に戻る",
            [o[0] for o in p.get("plainOptions") or []] == ["T-020", "T-021"] and [o[0] for o in p.get("switchedOptions") or []] == ["T-001", "失敗:I-013"]
            and sc.get("panelHidden") and sc.get("focus") == "I-013", {"plain": p.get("plainOptions"), "switched": p.get("switchedOptions"), "close": sc})
        se = p.get("switchedExplain") or ""
        row(f"{tagged}汎用の欄（I-016）から失敗を持つボタン（I-013）に入れ替えると、説明の欄は I-013 の遷移（T-001）になり、I-016 の遷移（T-020）は出ない",
            "T-001" in se and "T-020" not in se, se[:200])
        be = p.get("backEscape") or {}
        row(f"{tagged}失敗の欄を開いたまま失敗を持たないボタン（I-016）を押すと汎用の欄に入れ替わり、Escape でフォーカスは I-016 に戻る",
            [o[0] for o in p.get("backOptions") or []] == ["T-020", "T-021"] and be.get("panelHidden") and be.get("focus") == "I-016",
            {"options": p.get("backOptions"), "escape": be})
        pf = p.get("plainFollow") or {}
        row(f"{tagged}失敗を持たない遷移 1 つのボタン（I-031）は、今までどおり押すとすぐ遷移する", pf.get("current") == "S-001" and pf.get("panelHidden"), pf)
        for key, screen, no, text in (("dialog", "S-004", "I-040", "閉じられなかった"), ("tab", "S-005", "I-050", "履歴を開けなかった"),
                                      ("renderer", "S-008", "I-080", "戻れなかった")):
            d = p.get(key) or {}
            row(f"{tagged}{ {'dialog': 'ダイアログ', 'tab': 'タブ', 'renderer': '描き方の差し替え'}[key]}の画面 {screen} のボタン（{no}）でも、失敗を選ぶと画面は移らずにエラーが出る",
                (d.get("options") or [[None]])[-1][0] == f"失敗:{no}" and d.get("sameHash") and d.get("current") == screen and d.get("sameElement")
                and [(e["no"], e["text"], e["afterButton"]) for e in d.get("errors") or []] == [(no, text, True)], d)
    rb, rf = out["results"].get("button") or {}, out["results"].get("failure") or {}
    row("利用者の押下（CDP のマウス）でボタン（I-013）を押すと、遷移せずに欄が開く",
        rb.get("hash") == "#screen=S-001" and rb.get("panelOpen") and rb.get("options") == ["T-001", "failure"], rb)
    row("利用者の押下で失敗の選びを押すと、画面は移らずにエラーが出る",
        rf.get("hash") == "#screen=S-001" and rf.get("sameElement") and rf.get("errors") == ["登録できなかった"] and rf.get("panelHidden"), rf)
    outside = [u for u in out["requests"] if not u.startswith("file:")]
    row("file: のほかの要求が 0 件", not outside, outside)
    others = [e for e in out["errors"] if "SyntaxError" not in e]
    row("構文の誤りのある描き方（試料の S-005。読み込んだページごとに 1 つまで——ページは 4 つ）のほかに、ページの例外が 0 件", not others and len(out["errors"]) <= 4,
        "; ".join(out["errors"]))
    return rows, ""


BROWSER_MUTATIONS = [
    ("捕捉の段で受けない", "    box.querySelector(\"button\").focus();\n  }, true);", "    box.querySelector(\"button\").focus();\n  }, false);",
     "失敗を選ぶと画面は移らず"),
    ("失敗の後にボタンにフォーカスを戻さない", "node.parentNode.insertBefore(box, node.nextSibling); node.focus(); }", "node.parentNode.insertBefore(box, node.nextSibling); }",
     "失敗を選ぶと画面は移らず"),
    ("未定の印を付けない", '    if (f.undecided) box.setAttribute("data-undecided", "");\n', "", "出し方が未定の失敗"),
    ("前のエラーを消さない", "    for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);\n", "", "前のエラー（I-021）と入れ替わる"),
    ("Escape でフォーカスを戻さない", '  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && showing()) close(true); });',
     '  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && showing()) close(false); });', "Escape・「閉じる」"),
    ("汎用の欄の戻す先を残す", "      closer.click();\n", "      body.textContent = \"\"; panel.hidden = true;\n", "「閉じる」でフォーカスは I-013"),
    ("遷移の選びで遷移しない", '      b.addEventListener("click", function () { if (!window.screenSpecMock.follow(t["番号"])) close(false); });',
     '      b.addEventListener("click", function () { close(false); });', "同じボタンで遷移（T-001）"),
    ("行き先が表に無い選びで欄を閉じない", "if (!window.screenSpecMock.follow(t[\"番号\"])) close(false); });", "window.screenSpecMock.follow(t[\"番号\"]); });",
     "行き先が画面の表に無い"),
    ("未定を破線にしない", "                 \"#stage .mock-error[data-undecided] { border-style: dashed; }\")", "                 \"\")", "出し方が未定の失敗"),
    ("遷移の無いボタンのカーソルを押せる形にしない", '      nodes[i].style.cursor = "pointer";', "      void 0;", "カーソルは pointer"),
    ("前の知らせを消さない", '    document.getElementById("message").textContent = "";  // 前の操作の知らせ', '    void 0;  // 前の操作の知らせ', "前の操作の知らせ"),
    ("遷移の無いボタンの aria-disabled を外さない", 'nodes[i].setAttribute("aria-disabled", "false");', "void 0;", "aria-disabled=false"),
    ("説明の欄を押したボタンのものに描き直さない", '      node.dispatchEvent(new Event("mouseleave"));  // 説明の欄を、押したボタンのものに描き直す（汎用の描き方の受け手）\n      node.dispatchEvent(new Event("focus"));\n', "", "説明の欄は I-013 の遷移"),
    ("前の失敗の欄でフォーカスを前のボタンに戻す", "    if (showing()) close(false);  // 前の失敗の欄", "    if (showing()) close(true);  // 前の失敗の欄", "前のボタンにフォーカスを戻さない"),
    ("失敗を欄に並べない", "    b.addEventListener(\"click\", function () { fail(no, node); });\n    box.appendChild(b);\n",
     "    b.addEventListener(\"click\", function () { fail(no, node); });\n", "遷移 1 つのボタン（I-013）を押すと"),
]


def browser() -> int:
    chrome = TB.find_chrome()
    node = shutil.which("node")
    if not chrome or not node:
        print(f"手元で回せない（Chrome: {chrome or '無い'}・node: {node or '無い'}）——回していない")
        return 3
    with tempfile.TemporaryDirectory(prefix="build-mock-failures-browser-") as tmp:
        world = TS.World(Path(tmp))
        rows, why = browser_rows(world, chrome, node)
        if rows is None:
            print(why)
            return 3
        controls = []
        source = (SCREEN_SPEC / "scripts" / TARGET).read_text(encoding="utf-8")
        for index, (name, before, after, expect) in enumerate(BROWSER_MUTATIONS):
            if source.count(before) != 1:
                controls.append((name, False, f"壊す箇所が {source.count(before)} 回現れる"))
                continue
            root = world.tmp / "bmut" / str(index)
            shutil.copytree(world.screen_spec, root / "screen-spec", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(world.plugins / "spec-loop", root / "spec-loop")
            script = root / "screen-spec" / "scripts" / TARGET
            script.write_text(source.replace(before, after), encoding="utf-8")
            got, why = browser_rows(world, chrome, node, script)
            if got is None:
                controls.append((name, False, why))
                continue
            caught = [what for what, ok, _ in got if not ok and expect in what]
            controls.append((name, bool(caught), caught[0] if caught else "NG にならなかった"))
    print("| 確かめたこと | 結果 |")
    print("| --- | --- |")
    for what, ok, detail in rows:
        print(f"| {what} | {'OK' if ok else 'NG: ' + detail} |")
    print("\n陽性対照（本体を壊したモックでは、その行が NG になる）:\n")
    print("| 壊し方 | 結果 |")
    print("| --- | --- |")
    for name, ok, detail in controls:
        print(f"| {name} | {'NG になった（' + detail + '）' if ok else '捕まえられなかった: ' + detail} |")
    bad = [r for r in rows if not r[1]] + [c for c in controls if not c[1]]
    print(f"\n{len(rows)} 項目・陽性対照 {len(controls)} 件・失敗 {len(bad)} 件（Chrome: {chrome}・node: {node}）")
    return 1 if bad else 0


# ---- 本体

def main() -> int:
    if sys.argv[1:] == ["--browser"]:
        return browser()
    if sys.argv[1:]:
        print(__doc__.splitlines()[2] if __doc__ else "usage", file=sys.stderr)
        return 2
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="build-mock-failures-test-") as tmp:
        world = TS.World(Path(tmp))
        results = test_cases(world)
        expected = {"good", "check", "absent", "samples"}
        if set(results) != expected:
            failures.append(f"回った試料が {sorted(results)}（期待 {sorted(expected)}）")
        for name, problems in results.items():
            failures += [f"試料 {name}: {p}" for p in problems]
        # 陽性対照: 表示の項目にエラーメッセージを書くと検査が挙げる
        files = project_files()
        files["docs/v2/" + DATA + "screen-items.csv"] += "I-030,S-003,概要,1,受注番号,表示,受注の番号,A-0001,,,出せなかった,,,F-001\n"
        if not check_problems(world, world.project("check-display", files)):
            failures.append("陽性対照: 表示の項目のエラーメッセージを検査が挙げない")
        work = world.tmp / "hook"
        failures += [f"MkDocs のフック: {p}" for p in hook_problems(world, work)]
        if (world.plugins / "design-system-loaded").exists() or (work / "plugins" / "design-system-loaded").exists():
            failures.append("design-system を読み込んだ")
        module = load(SCREEN_SPEC / "scripts" / TARGET, "bm_failures_reference")
        mock_md = (SCREEN_SPEC / "references" / "mock.md").read_text(encoding="utf-8")
        failures += [f"原本と食い違う: {p}" for p in reference_mismatches(module, mock_md)]
        for before, after in REFERENCE_MUTATIONS:
            if mock_md.count(before) != 1:
                failures.append(f"原本の変異の箇所が mock.md にちょうど 1 回無い: {before!r}")
            elif not reference_mismatches(module, mock_md.replace(before, after)):
                failures.append(f"mock.md を崩しても食い違いが出ない: {before!r}")
        for name, caught, detail in mutation_results(world):
            if not caught:
                failures.append(f"変異「{name}」を捕まえられない: {detail}")
    print(f"試料 {len(results)} 件・検査の陽性対照 1 件・フック 1 件・変異 {len(MUTATIONS) + 1} 件・原本の変異 {len(REFERENCE_MUTATIONS)} 件")
    if failures:
        print("\n".join(f"NG: {f}" for f in failures))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
