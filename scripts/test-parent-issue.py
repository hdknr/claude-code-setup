#!/usr/bin/env python3
"""`parent-issue.py`（親 Issue の一覧から台帳を作る）の回帰テスト。

    python3 scripts/test-parent-issue.py

**本体はプラグインの中にある**（`plugins/dev-loop/skills/cruise/scripts/`）。
`test-ledger.py` と同じ形——**`dev-loop` はどのリポジトリでも使えるプラグイン**なので、
本体は対象リポジトリの `scripts/` に在ることを当てにできない。

**このテストは実環境を触らない。** 毎回テンポラリに本物の git リポジトリを作り、そこだけを対象にする
（`assert_not_real_repo` がそれを担保する）。本体は台帳を cwd のメインの作業ツリーの `.claude/plans/` に書くので、
**歯止めが無いと、テストがこのリポジトリ自身に台帳を書く。** 本文は `--body-file` で渡し、
`gh` を通る経路は `PATH` の先頭に置いた偽の `gh` で当てる——**本物の GitHub には届かない。**
台帳は**本物の `ledger.py`** を子プロセスで呼んで作る（台帳の形を写さない）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**壊したのに緑のままなら失格**とする。
**陽性対照**: 壊さない本体で全試料が緑であること。本体の docstring の「守る」の行数だけ変異を当て
（**テスト自身に数えさせる**）、終了コードも docstring の表と突き合わせる。
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
SCRIPT = REAL_REPO / "plugins" / "dev-loop" / "skills" / "cruise" / "scripts" / "parent-issue.py"
LEDGER = REAL_REPO / "plugins" / "dev-loop" / "skills" / "dev-loop" / "scripts" / "ledger.py"
CRUISE_SKILL = REAL_REPO / "plugins" / "dev-loop" / "skills" / "cruise" / "SKILL.md"
CRUISE_PAGE = REAL_REPO / "docs" / "plugins" / "dev-loop-cruise.md"
# 書いていない `周の途中の課題` の既定と、そのとき起きること（#1914）。show・問いの画面・公開ページが同じ文で言う
FOUND_DEFAULT = "直すべき課題は台帳に足さず、この cruise では回らない（起票の候補として PR コメントに残る）"

failures: list[str] = []

BASIC = """説明の段落（ここは読まない）。
- [ ] #14 (depends: #12, #13)
- [ ] #13 ログイン画面 (depends: #12)
* [ ] #12
- [x] #11
+ [ ] #15 (depends: #11)
- [ ] 受入基準: 依存の順に回る
- [ ] 16 (depends: #12)
- [ ] #0

```markdown
- [ ] #77
```
"""

# 拒む形（C3・C4）。どれも 3 で、台帳を作らない
REJECTED = {
    "依存の中身が #番号 でない": "- [ ] #12\n- [ ] #13 (depends: 12)\n",
    "依存の中身が空": "- [ ] #12\n- [ ] #13 (depends: )\n",
    "(depends:) が 2 つ": "- [ ] #12\n- [ ] #14\n- [ ] #13 (depends: #12) (depends: #14)\n",
    "同じ番号が 2 行": "- [ ] #12\n- [ ] #12\n",
    "未チェックと済みで同じ番号": "- [ ] #12\n- [x] #12\n",
    "自己依存": "- [ ] #12 (depends: #12)\n",
    "一覧に無い依存先": "- [ ] #13 (depends: #12)\n",
    "循環": "- [ ] #12 (depends: #13)\n- [ ] #13 (depends: #12)\n",
    "未チェックが 0 件": "- [x] #12\n本文だけ\n",
    "チェックリストの行が無い": "本文だけ\n- 箇条書き\n",
    "線の項目が一覧に無い": "- [ ] #12\ncruise: 速さ = 速い\n",
    "線の値が一覧に無い": "- [ ] #12\ncruise: 仕様の穴 = 決める\n",
    "線の値が空": "- [ ] #12\ncruise: 直す線 =\n",
    "同じ線が 2 行": "- [ ] #12\ncruise: 直す線 = 既定\ncruise: 直す線 = 広げる\n",
    "depends（括弧なし）": "- [ ] #12\n- [ ] #13 depends #12\n",
    "依存:（日本語）": "- [ ] #12\n- [ ] #13 依存: #12\n",
    "Depends（大文字）": "- [ ] #12\n- [ ] #13 (Depends: #12)\n",
    "依存の語だけ（#番号 なし）": "- [ ] #12\n- [ ] #13 ログイン画面に依存する\n",
    "題に #番号（blocked by）": "- [ ] #12\n- [ ] #13 (blocked by #12)\n",
    "閉じていないコードフェンス": "- [ ] #12\n```\n- [ ] #13\n",
    "閉じていない HTML コメント": "- [ ] #12\n<!--\n- [ ] #13\n",
}

# 線（C13・#458）。フェンス・コメントの中は読まない。引用・形の違う行は読み飛ばした行に出る
LINED = """cruise: 仕様の穴 = 推奨で決めて起票
  cruise: 直す線 = 既定
cruise: 本番反映 = する
> cruise: マージ = 関門を通ればマージ
- cruise: 実機確認 = Refs でマージ
Cruise: マージ
```
cruise: マージ = 関門を通ればマージ
```
<!--
cruise: 実機確認 = Refs でマージ
-->
"""

# フェンスの読み方（#760。run-serial.py と同じ形——3 つの写しの突き合わせは scripts/test-fence-copies.py）:
# 1 行目の BOM の後ろの行を読む・\x0b の後ろで閉じない・後ろに全角の空白のある印で閉じない・全角の空白で字下げした印で開かない
FENCE760 = "\ufeff- [ ] #30\n```\n```\x0b\n- [ ] #91\n```\n```\n```\u3000\n- [ ] #90\n```\n\u3000```\n- [ ] #31\n\u3000```\n"

# 読む範囲（C3・C5）: 違う印で閉じないフェンス・インデントされたフェンス・長いフェンスの中の短い印・
# 番号つきリスト・引用・HTML コメント・- で始まる題
EXTRA = """```
~~~
- [ ] #99
```
- [ ] #12
- 例:
    ```
    - [ ] #98
    ```
````markdown
```
- [ ] #97
```
````
1. [ ] #13 (depends: #12)
> - [ ] #96
<!--
- [ ] #95
-->
- [ ] #14 -wip <!-- - [ ] #94 -->
```markdown
    ```
    - [ ] #93
    ```
```
```gh``` を使う
- [ ] #15
```
- [ ] #92
```
- [ ] #16 `<!--` と `-->`
- [ ] #17
- [ ] #19 a <!-- b
```<!--
x
```
- [ ] #20
<!--
- [ ] #91
-->
```
- [ ] #90
\t```
- [ ] #89
```
<!-->
- [ ] #22
<!--
`-->`
- [ ] #23
"""


def load(script: Path = SCRIPT):
    spec = importlib.util.spec_from_file_location(f"parent_{id(script)}_{script.stat().st_mtime_ns}", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def assert_not_real_repo(root: Path) -> None:
    resolved = root.resolve()
    assert resolved != REAL_REPO, "テストが実リポジトリを対象にしている"
    assert not str(resolved).startswith(str(REAL_REPO) + os.sep), "対象が実リポジトリの内側にある"
    assert resolved.is_relative_to(Path(tempfile.gettempdir()).resolve()), "対象がテンポラリの外"


def found_default_missing(skill: str, page: str, unwritten: str) -> list[str]:
    """`周の途中の課題` の既定（外に出す）とそのとき起きることを、言うべき場所のうち言っていないものを返す（#1914）。"""
    missing = []
    section = skill.split("\n## 2. ")[1].split("\n## 3. ")[0] if "\n## 2. " in skill else ""
    if f"答えが無ければ既定の `外に出す`（{FOUND_DEFAULT}）" not in section:
        missing.append("SKILL.md §2 の 1 の説明")
    if f"答えが無ければ（親 Issue に書かなければ）`外に出す`——{FOUND_DEFAULT}" not in section:
        missing.append("SKILL.md §2 の問いの画面")
    if f"`外に出す`——{FOUND_DEFAULT}。回したいなら `台帳に足して直す` を選ぶ」" not in section:
        missing.append("SKILL.md §2 の問いの画面の回し方")
    if "**`周の途中の課題` も同じで、本文に行が無くても台帳に値があれば、`show` の「書いていない（既定: 外に出す…）」を見せずに台帳の値で言い直して見せる**" not in section:
        missing.append("SKILL.md §2 の再開の言い直し")
    if "**この問いは新規の起動でだけ出る——再開（`--absent` の有無・`--timer` の起動に依らない）では出ない**" not in section:
        missing.append("SKILL.md §2 の問いが出る起動")
    if f"書かず・答えなければ `外に出す` です——{FOUND_DEFAULT}" not in page:
        missing.append("公開ページ")
    if "その課題を同じ cruise で直したいなら、親 Issue に `cruise: 周の途中の課題 = 台帳に足して直す` を書くか、起動時の問いで選びます" not in page:
        missing.append("公開ページの回し方")
    if "この問いは新規の起動でだけ出ます（再開では出ません）" not in page:
        missing.append("公開ページの問いが出る起動")
    if not unwritten.startswith(f"既定: 外に出す——{FOUND_DEFAULT}。新規の起動で 1 度だけ訊き、答えは台帳に残って既定より効く（再開では台帳の値を見る）。"):
        missing.append("show の説明")
    return missing


def check(name: str, cond: bool) -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name}")
        failures.append(name)


def isolate_env(home: Path) -> None:
    """`GIT_*` を外し、`HOME` と git の設定を差し替える（`test-ledger.py` と同じ理由）。
    偽の `gh` を置く `bin` を `PATH` の先頭に足す——**本物の `gh` には届かない。**"""
    for key in [k for k in os.environ if k.startswith("GIT_")]:
        del os.environ[key]
    home.mkdir()
    (home / "gitconfig").write_text("[user]\n\temail = t@example.invalid\n\tname = t\n", encoding="utf-8")
    (home / "bin").mkdir()
    os.environ.update(HOME=str(home), GIT_CONFIG_GLOBAL=str(home / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
                      PATH=f"{home / 'bin'}{os.pathsep}{os.environ['PATH']}")
    # show は子 Issue の本文も gh で取る（#470）——`--body-file` の試料でも、最初から偽の gh を置いておく
    (home / "gh-bodies").mkdir()
    (home / "gh-api").mkdir()
    api_set(home, UNPROTECTED)
    fake_gh(home, "")


def api_name(path: str) -> str:
    """偽の `gh api <path>` が読むファイルの名前（`/`・`{`・`}` を `_` に）。"""
    return path.translate(str.maketrans("/{}", "___"))


# 偽の `gh api` の応答（#2014）。値が None のパスは 404（本文つき）、文字列 "失敗" のパスは 404 でない失敗
REPO = "repos/{owner}/{repo}"
PLAN_403 = "Upgrade to GitHub Pro or make this repository public to enable this feature."  # 無料プランの非公開リポジトリの 403（#2082）
UNPROTECTED = {REPO: {"default_branch": "main"}, f"{REPO}/rules/branches/main": [],
               f"{REPO}/branches/main": {"protected": False}}


def api_set(home: Path, answers: dict) -> None:
    d = home / "gh-api"
    for f in d.iterdir():
        f.unlink()
    for path, value in answers.items():
        name = d / api_name(path)
        if value == "失敗":
            continue
        if isinstance(value, dict) and value.get("__403__"):  # HTTP 403（本文の message と、stderr に出す文言）
            (d / (name.name + ".403")).write_text(json.dumps({"message": value["__403__"], "status": "403"}), encoding="utf-8")
            (d / (name.name + ".403msg")).write_text(value["__403__"], encoding="utf-8")
            continue
        if isinstance(value, dict) and value.get("__404__"):
            (d / (name.name + ".404")).write_text(json.dumps({"message": value["__404__"], "status": "404"}), encoding="utf-8")
            continue
        name.write_text(json.dumps(value), encoding="utf-8")


def fake_gh(home: Path, body: str | None) -> None:
    """偽の `gh`。`body` が None なら失敗し、そうでなければ受けた引数を 1 行ずつ足して記録し、本文を出す。

    `gh issue view <番号>` の番号ごとに、`gh-bodies/<番号>` があればそれを出し、`gh-bodies/<番号>.fail` があれば失敗する
    （子 Issue の本文。#470）。どちらも無ければ `body` を出す。"""
    gh = home / "bin" / "gh"
    (home / "gh-args").unlink(missing_ok=True)
    if body is None:
        gh.write_text("#!/bin/sh\necho 'gh: 偽の失敗' >&2\nexit 1\n", encoding="utf-8")
    else:
        (home / "gh-body").write_text(body, encoding="utf-8")
        d = home / "gh-bodies"
        a = home / "gh-api"
        gh.write_text(f'#!/bin/sh\necho "$@" >> "{home}/gh-args"\n'
                      f'if [ "$1" = "api" ]; then f="{a}/$(printf %s "$2" | tr "/{{}}" "___")"\n'
                      f'  if [ -f "$f.403" ]; then cat "$f.403"; echo "gh: $(cat "$f.403msg") (HTTP 403)" >&2; exit 1; fi\n'
                      f'  if [ -f "$f.404" ]; then cat "$f.404"; echo "gh: Not Found (HTTP 404)" >&2; exit 1; fi\n'
                      f'  if [ -f "$f" ]; then cat "$f"; exit 0; fi\n'
                      f'  echo "gh: 偽の api の失敗 $2" >&2; exit 1\nfi\n'
                      f'if [ -f "{d}/$3.fail" ]; then echo "gh: #$3 を取れなかった" >&2; exit 1; fi\n'
                      f'if [ -f "{d}/$3" ]; then cat "{d}/$3"; else cat "{home}/gh-body"; fi\n', encoding="utf-8")
    gh.chmod(0o755)


def run(mod, argv, cwd, ledger_script=LEDGER):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = mod.main(argv, cwd=str(cwd), ledger_script=ledger_script)
        except Exception as exc:  # 変異で落ちたら、それも「違う挙動」として観測する
            return ("例外", type(exc).__name__, "")
    return (rc, out.getvalue(), err.getvalue())


def ledger(cwd, *args):
    proc = subprocess.run([sys.executable, str(LEDGER), *args], cwd=cwd, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout.split()


class _Diverged(BaseException):
    """変異を当てた本体の観測が、正しい本体の観測と食い違った（#494）。投げるのは `Observations.__setitem__`
    （`scenario` の `o[...] = …`）、受けるのは変異の回の `except _Diverged` だけ。

    **`Exception` の子にしない**——将来 `o[...]` の書き込みを `except Exception` で囲むと、そこで飲まれて止まらない
    （`test-ledger.py` の `_Diverged` と同じ将来への備え）。`main` の冒頭が親を表明する。"""


class Observations(dict):
    """`scenario` の観測。**正しい本体の観測 `ref` を渡すと、食い違った鍵を書いた時点で `_Diverged` を投げて止める**（#494。
    `test-ledger.py` の `Observations` と同じ形）。

    **早く止めても判定は変わらない**——判定は `got != o`（観測の辞書がどこか 1 つでも違う）で、食い違った鍵を書いた時点で
    それは決まっている。**前提は 2 つ**: 同じ鍵を 2 度書かない・書いた値を後で変えない。**どちらも正しい本体の回で確かめる**
    （`unchanged`。`main` が表明する）——崩れると、途中の値の食い違いを「殺せた」と数えうる。
    2026-11-01 の測定で、`scenario` 1 回は約 2.8 秒で、変異 35 件の回が直列の 1 回 131 秒の大半を占めていた。"""

    def __init__(self, ref: dict | None = None):
        super().__init__()
        self._ref = ref
        self._written: dict = {}
        self.twice: list[str] = []

    def __setitem__(self, key, value):
        if key in self:
            self.twice.append(key)
        super().__setitem__(key, value)
        self._written[key] = copy.deepcopy(value)
        if self._ref is not None and (key not in self._ref or self._ref[key] != value):
            raise _Diverged(key)

    def unchanged(self) -> bool:
        """同じ鍵を 2 度書いておらず、書いた値が後で変わっていないか。"""
        return not self.twice and dict(self) == self._written


def scenario(mod, tmp: Path, tag: str, ref: dict | None = None) -> Observations:
    """全試料を 1 本のリポジトリで走らせ、観測を辞書で返す。**変異の前後で同じ関数を使う。**

    `ref`（正しい本体の観測）を渡すと、食い違った時点で `_Diverged` を投げて止める（`Observations`）。"""
    home = tmp / "home"
    root = tmp / f"repo-{tag}"
    assert_not_real_repo(root)
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    plans = root / ".claude" / "plans"
    o = Observations(ref)

    def body(name, text):
        p = tmp / f"{tag}-{name}.md"
        p.write_text(text, encoding="utf-8")
        return str(p)

    def show(name, text):
        rc, out, err = run(mod, ["show", "50", "--body-file", body(name, text)], root)
        m = re.search(r"^指紋: ([0-9a-f]+)$", str(out), re.M)
        return rc, out, m.group(1) if m else ""

    def ledgers():
        return sorted(p.name for p in plans.glob("*")) if plans.is_dir() else []

    # C1・C2・C5: 取り出し
    rc, out, dig = show("basic", BASIC)
    o["show"] = (rc, out)
    o["指紋"] = dig

    # C3・C4: 拒む形。show も apply も 3 で、台帳を作らない。**apply は書式で拒んだこと**を見る
    # ——指紋は 0…0 なので、書式を通してしまっても指紋の不一致で 3 になる（それと見分ける）
    for name, text in REJECTED.items():
        rc_show = show(name, text)[0]
        rc_apply, _, err = run(mod, ["apply", "51", "--body-file", body(name, text), "--digest", "0" * 12], root)
        o[f"拒む {name}"] = (rc_show, rc_apply, "指紋が違う" in str(err), ledgers())

    # C3・C5: 読む範囲。apply で台帳の題まで見る（- で始まる題が ledger.py に値として届く）
    rc, out, dig_extra = show("extra", EXTRA)
    o["読む範囲"] = (rc, re.findall(r"^#(\d+)\t依存: ([^\t]*)\t(.*)$", str(out), re.M),
                   str(out).split("読み飛ばした行（#番号 で始まらない）:\n")[-1].split("線（cruise: の行）:")[0].strip())
    o["読む範囲の apply"] = run(mod, ["apply", "53", "--body-file", body("extra2", EXTRA), "--digest", dig_extra],
                              root)[0]
    # フェンスの読み方（#760）: 改行でだけ分ける・BOM を 1 つ外す・字下げは空白とタブだけ・閉じの後ろは空白とタブだけ
    rc, out, _ = show("fence760", FENCE760)
    o["フェンスの読み方"] = (rc, re.findall(r"^#(\d+)\t依存: ([^\t]*)\t(.*)$", str(out), re.M))
    try:
        data = json.loads((plans / "cruise-issue-53.json").read_text(encoding="utf-8"))
        o["読む範囲の台帳"] = [(i["number"], i["deps"], i["title"]) for i in data["issues"]]
    except (OSError, ValueError, KeyError):
        o["読む範囲の台帳"] = None
    (plans / "cruise-issue-53.json").unlink(missing_ok=True)

    # C6: 指紋が違えば作らない（show の後に本文を書き換えた）
    changed = BASIC.replace("#13 ログイン画面", "#13 書き換えた題")
    o["指紋の不一致"] = (run(mod, ["apply", "50", "--body-file", body("changed", changed), "--digest", dig], root)[0],
                       ledgers())

    # C8: 作った台帳に ledger.py が依存どおりに答える。本文の順は依存先が後（#14 が先頭）
    o["apply"] = run(mod, ["apply", "50", "--body-file", body("basic2", BASIC), "--digest", dig], root)[0]
    o["台帳"] = ledgers()
    o["next(初め)"] = ledger(root, "next", "issue-50")
    ledger(root, "set", "issue-50", "12", "state=merged")
    o["next(#12 がマージ済み)"] = ledger(root, "next", "issue-50")
    try:
        data = json.loads((plans / "cruise-issue-50.json").read_text(encoding="utf-8"))
        o["台帳の中身"] = [(i["number"], i["deps"], i["title"]) for i in data["issues"]]
    except (OSError, ValueError, KeyError):
        o["台帳の中身"] = None

    # C7: 2 度目は作り直さず、親 Issue にあって台帳に無いものを名指しする
    before = (plans / "cruise-issue-50.json").read_bytes() if o["台帳"] else None
    grown = BASIC + "- [ ] #16 (depends: #15)\n"
    _, _, dig2 = show("grown", grown)
    rc, _, err = run(mod, ["apply", "50", "--body-file", body("grown2", grown), "--digest", dig2], root)
    o["2 度目"] = (rc, "#16" in str(err), before is not None and (plans / "cruise-issue-50.json").read_bytes() == before)

    # C9: ledger.py が add で失敗したら、作った台帳を消す（path と init は本物に任せる）
    fake = tmp / f"{tag}-ledger.py"
    fake.write_text(
        "import importlib.util, subprocess, sys\n"
        f"spec = importlib.util.spec_from_file_location('real_ledger', {str(LEDGER)!r})\n"
        "real = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(real)\nLINES = real.LINES\n"
        "if __name__ == '__main__':\n"
        "    if sys.argv[1] == 'add' and sys.argv[3] == '13':\n        sys.exit(1)\n"
        f"    sys.exit(subprocess.run([sys.executable, {str(LEDGER)!r}, *sys.argv[1:]]).returncode)\n",
        encoding="utf-8")
    o["add の失敗"] = (run(mod, ["apply", "52", "--body-file", body("basic3", BASIC), "--digest", dig], root,
                          ledger_script=fake)[0],
                      "cruise-issue-52.json" in ledgers())

    # C13（#458）: 線。show に出る・指紋に入る・apply で台帳に残る・本番反映は無視・形の違う行は読み飛ばす
    lined = BASIC + LINED
    rc, out, dig_l = show("lined", lined)
    o["線の show"] = (rc, [l.strip() for l in str(out).split("線（cruise: の行）:\n")[-1].split("spec-loop から来た Issue")[0].splitlines()
                          if l.strip()],
                    str(out).split("読み飛ばした行（#番号 で始まらない）:\n")[-1].split("線（cruise: の行）:")[0].strip())
    o["線は指紋に入る"] = dig_l != dig
    flipped = lined.replace("仕様の穴 = 推奨で決めて起票", "仕様の穴 = 止まる")
    o["線だけ書き換えた apply"] = (run(mod, ["apply", "54", "--body-file", body("flipped", flipped), "--digest", dig_l],
                                     root)[0], "cruise-issue-54.json" in ledgers())
    o["線の apply"] = run(mod, ["apply", "54", "--body-file", body("lined2", lined), "--digest", dig_l], root)[0]
    try:
        data = json.loads((plans / "cruise-issue-54.json").read_text(encoding="utf-8"))
        o["線の台帳"] = (data.get("lines", {}).get("values"), "指紋 " + dig_l in data.get("lines", {}).get("source", ""))
    except (OSError, ValueError, KeyError):
        o["線の台帳"] = None
    o["線なしの台帳"] = "lines" in json.loads((plans / "cruise-issue-50.json").read_text(encoding="utf-8")) \
        if (plans / "cruise-issue-50.json").is_file() else None
    # 2 度目: 本文の線が台帳と違えば名指しし、台帳は変えない
    before = (plans / "cruise-issue-54.json").read_bytes() if (plans / "cruise-issue-54.json").is_file() else None
    _, _, dig_f = show("flipped2", flipped)
    rc, _, err = run(mod, ["apply", "54", "--body-file", body("flipped3", flipped), "--digest", dig_f], root)
    o["線の 2 度目"] = (rc, "仕様の穴 = 止まる（台帳: 推奨で決めて起票）" in str(err),
                     before is not None and (plans / "cruise-issue-54.json").read_bytes() == before)
    rc, _, err = run(mod, ["apply", "54", "--body-file", body("lined3", lined), "--digest", dig_l], root)
    o["線が同じ 2 度目"] = (rc, "線が台帳の確かめた線と違う" in str(err))
    # チェックリストが無い・全部済み は別の言葉
    o["空の言い分け"] = (run(mod, ["show", "55", "--body-file", body("none", REJECTED["チェックリストの行が無い"])], root)[2],
                       run(mod, ["show", "55", "--body-file", body("alldone", REJECTED["未チェックが 0 件"])], root)[2])

    # C14（#470）: spec-loop から来た子 Issue を名指しし、仕様の穴の線が効くかを本文の線の値で分ける。
    # 1 行目の印だけを見る（BOM は外す・2 行目の印は数えない）・取れない子は判定できなかったと名指しして続ける・指紋は変えない
    bodies = home / "gh-bodies"
    (bodies / "12").write_text("<!-- spec-loop-handoff: v3 -->\n# 機能\n", encoding="utf-8")
    (bodies / "13").write_text("\ufeff  <!-- spec-loop-handoff: v1 -->\r\n本文\n", encoding="utf-8")
    (bodies / "14").write_text("本文\n<!-- spec-loop-handoff: v3 -->\n", encoding="utf-8")
    (bodies / "15.fail").write_text("", encoding="utf-8")

    def origins(text):
        rc, out, d = show("origin", text)
        sect = str(out).split("spec-loop から来た Issue（本文の 1 行目が <!-- spec-loop-handoff: v）:\n")
        return rc, [l.strip() for l in sect[-1].split("指紋:")[0].splitlines() if l.strip()] if len(sect) == 2 else None, d

    o["子の印（線なし）"] = origins(BASIC)[:2]
    o["子の印（推奨で決めて起票）"] = origins(BASIC + "cruise: 仕様の穴 = 推奨で決めて起票\n")[:2]
    rc, got, d_all = origins(BASIC + "cruise: 仕様の穴 = 推奨で決めて起票（spec-loop の Issue を含む）\n")
    o["子の印（spec-loop を含む）"] = (rc, got)
    o["spec-loop を含む値の apply"] = run(mod, ["apply", "56", "--body-file",
                                           body("all2", BASIC + "cruise: 仕様の穴 = 推奨で決めて起票（spec-loop の Issue を含む）\n"),
                                           "--digest", d_all], root)[0]
    o["子の印は指紋に入らない"] = origins(BASIC)[2] == dig
    for f in ("12", "13", "14", "15.fail"):
        (bodies / f).unlink()
    o["子の印（無い）"] = origins(BASIC)[:2]

    # C15（#2014）: 無人の既定。親 Issue に線が無くても既定を書く・本文の行に従う・外す・マージが効かない・配布の印・選んだこと
    def unat_lines(n):
        try:
            data = json.loads((plans / f"cruise-issue-{n}.json").read_text(encoding="utf-8"))
            return data.get("lines", {}).get("values"), data.get("lines", {}).get("source", "")
        except (OSError, ValueError, KeyError):
            return None, ""

    def choice(n):
        f = plans / f"cruise-issue-{n}-launch.choice"
        return f.read_text(encoding="utf-8") if f.is_file() else None

    def unat_show(text):
        rc, out, err = run(mod, ["show", "60", "--body-file", body("unat", text), "--unattended"], root)
        sect = str(out).split("無人の既定（起動口の確かめ。書いていない線だけに効く。外すなら apply の --drop に項目の名前）:\n")
        return rc, ([l.strip() for l in sect[-1].split("spec-loop から来た Issue")[0].splitlines() if l.strip()]
                    if len(sect) == 2 else None)

    def unat_apply(n, text, *extra):
        rc_s, out, d = show(f"unat{n}", text)
        r = run(mod, ["apply", str(n), "--body-file", body(f"unat{n}b", text), "--digest", d, "--unattended", *extra], root)
        values, source = unat_lines(n)
        return r[0], values, source, choice(n)

    o["無人の show"] = unat_show(BASIC)
    rc, out, _ = run(mod, ["show", "60", "--body-file", body("unat-plain", BASIC)], root)
    o["無人でない show"] = (rc, "無人の既定" in str(out), "既定: 外に出す" in str(out))
    rc, out, _ = run(mod, ["show", "60", "--body-file", body("unat-lines", BASIC), "--unattended"], root)
    o["無人の show の線"] = [l.strip() for l in str(out).split("線（cruise: の行）:\n")[-1].split("無人の既定（起動口の確かめ")[0].splitlines() if l.strip()]
    rc, values, source, ch = unat_apply(61, BASIC)
    o["無人の apply"] = (rc, values, bool(re.fullmatch(r"利用者の確認（起動口の無人の既定・\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ）", source)), ch)
    written = BASIC + "cruise: マージ = 止まる\ncruise: 周の途中の課題 = 外に出す\n"
    rc, values, source, ch = unat_apply(62, written)
    o["本文の行に従う"] = (rc, values, source.startswith("利用者の確認（親 Issue #62 の cruise: の行・指紋 ") and "＋利用者の確認（起動口の無人の既定" not in source)
    o["本文の行に従う show"] = unat_show(written)
    rc, values, source, ch = unat_apply(63, BASIC + "cruise: 仕様の穴 = 止まる\n", "--drop", "自律マージ,起こし直し")
    o["外す（自律マージ・起こし直し）"] = (rc, values, ch, "＋利用者の確認（起動口の無人の既定" in source)
    rc, values, source, ch = unat_apply(64, BASIC, "--drop", "周の途中の課題", "--drop", "自律マージ")
    o["外す（全部の線）"] = (rc, values, source, ch)
    rc, values, source, ch = unat_apply(65, BASIC, "--dist-confirmed")
    o["配布の印"] = (rc, source.endswith("、配布を見せて確かめた）"), ledger(root, "show", "issue-65")[1].count("配布の確認（マージの線の出所の印"))
    shown = subprocess.run([sys.executable, str(LEDGER), "show", "issue-65"], cwd=root, capture_output=True, text=True).stdout
    o["配布の印の show"] = "配布の確認（マージの線の出所の印 `配布を見せて確かめた`）: あり" in shown
    rc, values, source, ch = unat_apply(66, BASIC, "--drop", "自律マージ", "--dist-confirmed")
    o["マージの無い配布の印"] = (rc, values, "cruise-issue-66.json" in ledgers(), ch)
    # マージが効かないリポジトリ: ルールセットの必須のレビュー・マージキュー・保護の必須のレビュー・判定できない（失敗・管理者でない 404）
    blocked = {
        "ルールセットのレビュー": {**UNPROTECTED, f"{REPO}/rules/branches/main": [
            {"type": "required_status_checks", "parameters": {}}, {"type": "pull_request", "parameters": {"required_approving_review_count": 1}}]},
        "マージキュー": {**UNPROTECTED, f"{REPO}/rules/branches/main": [{"type": "merge_queue", "parameters": {}}]},
        "保護のレビュー": {**UNPROTECTED, f"{REPO}/branches/main": {"protected": True},
                         f"{REPO}/branches/main/protection/required_pull_request_reviews": {"required_approving_review_count": 2}},
        "保護の 404（管理者でない）": {**UNPROTECTED, f"{REPO}/branches/main": {"protected": True},
                                  f"{REPO}/branches/main/protection/required_pull_request_reviews": {"__404__": "Not Found"}},
        "ルールセットを取れない": {**UNPROTECTED, f"{REPO}/rules/branches/main": "失敗"},
        "既定のブランチを取れない": {**UNPROTECTED, REPO: "失敗"},
        "別の 403（権限）": {**UNPROTECTED, f"{REPO}/rules/branches/main": {"__403__": "Resource not accessible by integration"}},
        "別の 403（ブランチ）": {**UNPROTECTED, f"{REPO}/rules/branches/main": {"__403__": PLAN_403},
                              f"{REPO}/branches/main": {"__403__": "API rate limit exceeded"}},
        "保護の必須のレビューがプランの 403": {**UNPROTECTED, f"{REPO}/branches/main": {"protected": True},
                                  f"{REPO}/branches/main/protection/required_pull_request_reviews": {"__403__": PLAN_403}},
    }
    for i, (name, answers) in enumerate(blocked.items()):
        api_set(home, answers)
        got = unat_show(BASIC)
        rc, values, source, ch = unat_apply(70 + i, BASIC)
        o[f"マージが効かない {name}"] = (got[0], got[1][0] if got[1] else None, rc, values)
    # 効く: 保護はあるが必須のレビューが無い（404 の not enabled）・承認 0 人・必須のステータスチェックだけ
    effective = {
        "保護のレビューが無い": {**UNPROTECTED, f"{REPO}/branches/main": {"protected": True},
                             f"{REPO}/branches/main/protection/required_pull_request_reviews": {"__404__": "Required pull request reviews not enabled."}},
        "承認 0 人": {**UNPROTECTED, f"{REPO}/rules/branches/main": [{"type": "pull_request", "parameters": {"required_approving_review_count": 0}}]},
        "ステータスチェックだけ": {**UNPROTECTED, f"{REPO}/rules/branches/main": [{"type": "required_status_checks", "parameters": {}}]},
        "無料プランの 403（ルールセット）": {**UNPROTECTED, f"{REPO}/rules/branches/main": {"__403__": PLAN_403}},
        "無料プランの 403（ルールセットとブランチ）": {**UNPROTECTED, f"{REPO}/rules/branches/main": {"__403__": PLAN_403},
                                       f"{REPO}/branches/main": {"__403__": PLAN_403}},
    }
    for i, (name, answers) in enumerate(effective.items()):
        api_set(home, answers)
        rc, values, source, ch = unat_apply(80 + i, BASIC)
        o[f"マージが効く {name}"] = (rc, (values or {}).get("マージ"))
    # 親 Issue の行がマージを許すのに効かない: 行のまま残し、名指しする
    api_set(home, blocked["ルールセットのレビュー"])
    o["行があるのに効かない"] = unat_show(BASIC + "cruise: マージ = 関門を通ればマージ\n")
    api_set(home, UNPROTECTED)
    # 引数: --unattended の無い --drop・--dist-confirmed、表に無い名前は 2。--unattended の無い apply は選んだことを書かない
    o["無人の引数"] = (run(mod, ["apply", "60", "--body-file", body("ua1", BASIC), "--digest", dig, "--drop", "自律マージ"], root)[0],
                     run(mod, ["apply", "60", "--body-file", body("ua2", BASIC), "--digest", dig, "--dist-confirmed"], root)[0],
                     run(mod, ["apply", "60", "--body-file", body("ua3", BASIC), "--digest", dig, "--unattended", "--drop", "マージ"], root)[0],
                     "cruise-issue-60.json" in ledgers())
    o["無人でない apply の選んだこと"] = choice(50)
    # 前の台帳の答え（外す）を残したまま台帳を消し、--unattended の無い apply で作り直すと、答えのファイルも消える（Verifier 1 パス目）
    unat_apply(67, BASIC, "--drop", "起こし直し")
    stale = choice(67)
    (plans / "cruise-issue-67.json").unlink()
    rc_s, out, d = show("unat67c", BASIC)
    r = run(mod, ["apply", "67", "--body-file", body("unat67d", BASIC), "--digest", d], root)
    o["作り直しで前の答えを消す"] = (stale, r[0], choice(67))

    # C10: gh の失敗は 4。gh が通れば同じ本文から同じ指紋（陽性対照）
    fake_gh(home, None)
    o["gh の失敗"] = run(mod, ["show", "50"], root)[0]
    fake_gh(home, BASIC)
    rc, out, _ = run(mod, ["show", "50"], root)
    args = (home / "gh-args").read_text(encoding="utf-8").split() if (home / "gh-args").is_file() else []
    o["gh を通す"] = (rc, f"指紋: {dig}" in str(out), args)
    # git の外: apply は 4 で、何も書かない
    outside = tmp / f"outside-{tag}"
    outside.mkdir()
    o["git の外"] = (run(mod, ["apply", "50", "--body-file", body("basic4", BASIC), "--digest", dig], outside)[0],
                    sorted(p.name for p in outside.rglob("*")))
    # 引数
    o["引数"] = (run(mod, ["show", "x"], root)[0], run(mod, ["show", "0", "--body-file", body("b5", BASIC)], root)[0],
                run(mod, ["apply", "50", "--body-file", body("b6", BASIC)], root)[0])
    return o


# 1 件ずつ (探す文字列, 置き換え) の組。docstring の「守る」の順に 1 行 1 件。
MUTATIONS = {
    "読み飛ばした行を出さない": [
        ('            skipped.append(f"{lineno} 行目: {line.strip()}")', "            pass")],
    "引用の中も読む": [
        ('        if m.group("quote"):', "        if False:")],
    "依存の中身を見ない": [
        ("            if not DEP_LIST_RE.match(text):", "            if False:")],
    "(depends:) の外の依存らしい語を見ない": [
        ("        if SUSPECT_RE.search(outside):", "        if False:")],
    "題の #番号 を見ない": [
        ("        if REF_RE.search(outside):", "        if False:")],
    "フェンスの閉じを開きと突き合わせない": [
        ('m.group("fence")[0] == fence[0] and len(m.group("fence")) >= len(fence)', "True")],
    "閉じの深さを見ない": [
        (' and width(m.group("indent")) <= indent + 3', "")],
    "タブを 1 桁と数える": [
        ("    return len(indent.expandtabs(4))", "    return len(indent)")],
    "インデントに全角の空白も数える": [
        ('FENCE_RE = re.compile(r"^(?P<indent>[ \\t]*)', 'FENCE_RE = re.compile(r"^(?P<indent>\\s*)')],
    "閉じの後ろの全角の空白を許す": [
        ('and not m.group("info").strip(" \\t") and', 'and not m.group("info").strip() and')],
    "改行以外でも行を分ける": [
        ('NEWLINE.split(body.removeprefix("\\ufeff"))', 'body.removeprefix("\\ufeff").splitlines()')],
    "BOM を外さない": [
        ('NEWLINE.split(body.removeprefix("\\ufeff"))', 'NEWLINE.split(body)')],
    "インラインコードの ``` を開きと読む": [
        ('    if not m or (m.group("fence")[0] == "`" and "`" in m.group("info")):', "    if not m:")],
    "閉じていないフェンスを通す": [
        ("    if fence:\n        raise", "    if False:\n        raise")],
    "HTML コメントの中も読む": [
        ("        line, in_comment = visible(line, in_comment)", "        pass")],
    "インラインコードの <!-- をコメントと読む": [
        ('    masked = CODE_RE.sub(lambda m: " " * len(m.group(0)), line)', "    masked = line")],
    "開いたコメントの --> をインラインコードの形では閉じと読まない": [
        ('        return "", line.find("-->") < 0', '        return "", masked.find("-->") < 0')],
    "行の途中で閉じない <!-- をコメントと読む": [
        ('                if line[:start].strip() == "":', "                if True:")],
    "閉じていない HTML コメントを通す": [
        ("    if in_comment:\n        raise", "    if False:\n        raise")],
    "同じ番号を通す": [
        ('        if number in done or any(i["number"] == number for i in items):', "        if False:")],
    "一覧に無い依存先を通す": [
        ("            if d not in listed and d not in done:", "            if False:")],
    "済んだ依存先を外さない": [
        ('        i["deps"] = [d for d in dict.fromkeys(i["deps"]) if d in listed]',
         '        i["deps"] = list(dict.fromkeys(i["deps"]))')],
    "本文の順のまま足す": [
        ("    return order(items)", "    return items")],
    "指紋を比べない": [
        ("    if digest(items, lines) != expected:", "    if False:")],
    "在る台帳を見ない": [
        ("    if path.exists():", "    if False:")],
    "失敗した台帳を残す": [
        ("            path.unlink(missing_ok=True)\n            raise Unknown(f\"ledger.py add", "            pass\n            raise Unknown(f\"ledger.py add")],
    "一覧に無い線を通す": [
        ("            if key not in table or value not in table[key]:", "            if key not in table:")],
    "同じ線の 2 行を通す": [
        ("            if key in lines:\n", "            if False:\n")],
    "本番反映の線を黙って落とす": [
        ('                ignored.append(f"{lineno} 行目（本番反映は広げられない）: {line.strip()}")', "                pass")],
    "形の違う cruise: の行を黙って落とす": [
        ('                skipped.append(f"{lineno} 行目（cruise: の線の形ではない）: {line.strip()}")', "                pass")],
    "指紋に線を含めない": [
        ("sorted(lines.items())]", "[]]")],
    "周の途中の課題の書いていない説明を他の項目と同じにする": [
        ("UNWRITTEN.get(key, UNWRITTEN[None])", "UNWRITTEN[None]")],
    "周の途中の課題の書いていない説明に既定と回らないことを書かない（#1914）": [
        ('"既定: 外に出す——直すべき課題は台帳に足さず、この cruise では回らない（起票の候補として PR コメントに残る）。新規の起動で', '"新規の起動で')],
    "マージ前の判断の書いていない説明を他の項目と同じにする（#829）": [
        ('    "マージ前の判断": "--absent の新規の起動で', '    "マージ前の判断（無効）": "--absent の新規の起動で')],
    "確かめた線を台帳に残さない": [
        ("    if written:\n        proc = ledger(", "    if False:\n        proc = ledger(")],
    "本文の線の違いを名指ししない": [
        ("        if differ:\n", "        if False:\n")],
    "チェックリストが無いことを全部済んだと言う": [
        ("        if done:\n", "        if True:\n")],
    "spec-loop から来た子を名指ししない": [
        ("    return first.startswith(HANDOFF)", "    return False")],
    "無人の既定を本文の行に上書きする": [
        ("        rest = {k: v for k, v in values.items() if k not in lines}", "        rest = dict(values)")],
    "外した項目の既定も書く": [
        ("        if name in drop:", "        if False:")],
    "show が無人の既定を出さない": [
        ('        for line in shown:\n            print(f"  {line}")', "        pass")],
    "マージが効かなくても自律マージを書く": [
        ('        if name == "自律マージ" and blocked and len(written) < len(values):', "        if False:")],
    "無料プランの 403 を保護なしと読まない": [
        ('        if "HTTP 403" in proc.stderr and PLAN_403_MESSAGE in proc.stderr + proc.stdout:', "        if False:")],
    "403 を文言で見分けず全部保護なしと読む": [
        (" and PLAN_403_MESSAGE in proc.stderr + proc.stdout:", ":")],
    "起こし直しの答えを残さない": [
        ('            choice.write_text(f"{RESTART}={\'外す\' if RESTART in drop else \'既定\'}\\n", encoding="utf-8")', "            pass")],
    "作り直しで前の答えを残す": [
        ("            choice.unlink(missing_ok=True)\n", "            pass\n")],
    "取れない子を黙って spec-loop から来ていないと数える": [
        ("        return proc.stderr.strip() or f\"gh issue view #{number} が {proc.returncode} で終わった\"", "        return False")],
}


def main() -> int:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t).resolve()
        isolate_env(tmp / "home")
        mod = load()
        o = scenario(mod, tmp, "correct")
        check("_Diverged は BaseException の直接の子（将来 except Exception に飲まれない）", _Diverged.__bases__ == (BaseException,))
        # 早く止める形の前提（`Observations`）——崩れると、途中の値の食い違いを「殺せた」と数えうる
        check("同じ鍵を 2 度書かず、書いた観測を後で変えない", o.unchanged())
        # 早く止める形の陰性対照: 正しい本体を別の名前で、変異の回と同じ呼び方（ref=）で回すと、食い違わずに最後まで走り同じ観測になる
        try:
            again = scenario(mod, tmp, "control", ref=dict(o))
        except _Diverged as exc:
            check(f"正しい本体を ref つきで回すと食い違う（鍵 {exc}）——止める形が何でも殺す", False)
        else:
            check("正しい本体を ref つきで回すと、食い違わずに同じ観測になる", again == o)

        print("取り出し（C1・C2・C5）")
        rc, out = o["show"]
        rows = re.findall(r"^#(\d+)\t依存: ([^\t]*)\t(.*)$", str(out), re.M)
        check("show は 0", rc == 0)
        check("依存先が先に来る順・[x] は入らない・コードフェンスの #77 は入らない",
              [int(r[0]) for r in rows] == [12, 15, 13, 14])
        check("依存と題", rows == [("12", "-", ""), ("15", "-", ""), ("13", "#12", "ログイン画面"), ("14", "#12, #13", "")])
        check("指紋は 12 桁", re.fullmatch(r"[0-9a-f]{12}", o["指紋"]) is not None)
        skipped = str(out).split("読み飛ばした行（#番号 で始まらない）:\n")[-1].split("線（cruise: の行）:")[0].splitlines()
        check("#番号 で始まらない行（受入基準・# の書き忘れ・#0）は読み飛ばした行として出る（「依存」を含んでも拒まない）",
              [l.strip() for l in skipped] == ["7 行目: - [ ] 受入基準: 依存の順に回る",
                                              "8 行目: - [ ] 16 (depends: #12)", "9 行目: - [ ] #0"])

        print("\n拒む形（C3・C4）: show も apply も 3 で、台帳を作らない")
        for name in REJECTED:
            check(f"{name}（apply は指紋ではなく書式で拒む）", o[f"拒む {name}"] == (3, 3, False, []))

        print("\n読む範囲（C3・C5）")
        rc, rows, skipped_extra = o["読む範囲"]
        check("show は 0", rc == 0)
        check("フェンス（違う印・インデント・長い印・中の深い印・タブの字下げ）とコメントの中は読まない・番号つきリストと"
              "インラインコードの ```・インラインコードの <!--・行の途中で閉じない <!--・開きの行の <!-- の後ろ・<!--> の後ろは読む",
              rows == [("12", "-", ""), ("14", "-", "-wip"), ("15", "-", ""), ("16", "-", "`<!--` と `-->`"), ("17", "-", ""),
                       ("19", "-", "a <!-- b"), ("20", "-", ""), ("22", "-", ""), ("23", "-", ""), ("13", "#12", "")])
        check("引用の中の行は読み飛ばした行として出る", skipped_extra == "16 行目（引用の中）: > - [ ] #96")
        rc, rows = o["フェンスの読み方"]
        check("フェンスの読み方（#760）: BOM の後ろの行を読む・\\x0b と全角の空白の後ろの印で閉じない・全角の空白の字下げで開かない",
              rc == 0 and rows == [("30", "-", ""), ("31", "-", "")])
        check("- で始まる題も台帳に入る（apply は 0）",
              o["読む範囲の apply"] == 0 and o["読む範囲の台帳"] == [(12, [], ""), (14, [], "-wip"), (15, [], ""), (16, [], "`<!--` と `-->`"), (17, [], ""),
                                          (19, [], "a <!-- b"), (20, [], ""), (22, [], ""), (23, [], ""), (13, [12], "")])

        print("\n指紋（C6）")
        check("書き換えた本文は 3 で、台帳を作らない", o["指紋の不一致"] == (3, []))

        print("\n台帳（C8）")
        check("apply は 0 で cruise-issue-50.json を作る", o["apply"] == 0 and o["台帳"] == ["cruise-issue-50.json"])
        check("台帳の中身（依存先が先・[x] への依存は外れる・題）",
              o["台帳の中身"] == [(12, [], ""), (15, [], ""), (13, [12], "ログイン画面"), (14, [12, 13], "")])
        check("next は依存の無い #12 と #15", o["next(初め)"] == (0, ["12", "15"]))
        check("#12 がマージ済みなら #13 も（並びは台帳に足した順）", o["next(#12 がマージ済み)"] == (0, ["15", "13"]))

        print("\n2 度目（C7）")
        check("3 で、#16 を名指しし、台帳を書き換えない", o["2 度目"] == (3, True, True))

        print("\nledger.py の失敗（C9）")
        check("4 で、作った台帳を残さない", o["add の失敗"] == (4, False))

        print("\n線（C13・#458）")
        n = BASIC.count("\n")
        check("show は 0 で、線を項目の順に出す（書いていない項目も出す）・本番反映は無視した行",
              o["線の show"][:2] == (0, ["直す線 = 既定", "仕様の穴 = 推奨で決めて起票",
                                         "実機確認: 書いていない（台帳に残さない。各周の読み方は absent-lines.md の「cruise で確かめた線」）",
                                         "マージ: 書いていない（台帳に残さない。各周の読み方は absent-lines.md の「cruise で確かめた線」）",
                                         "周の途中の課題: 書いていない（既定: 外に出す——直すべき課題は台帳に足さず、"
                                         "この cruise では回らない（起票の候補として PR コメントに残る）。新規の起動で 1 度だけ訊き、"
                                         "答えは台帳に残って既定より効く（再開では台帳の値を見る）。"
                                         ".claude/dev-loop.md の行は効かない。意味は found-lines.md）",
                                         "マージ前の判断: 書いていない（--absent の新規の起動でマージの線が効けば、起動時に 1 度だけ訊く。"
                                         "答えが無ければ台帳に残さず、止まる。.claude/dev-loop.md の行は効かない。"
                                         "--absent の周だけに効く。意味は absent-lines.md）",
                                         f"無視した行: {n + 3} 行目（本番反映は広げられない）: cruise: 本番反映 = する"]))
        check("引用・リストの中・形の違う cruise: の行は読み飛ばした行に出る（フェンス・コメントの中は出ない）",
              o["線の show"][2].splitlines()[-3:] == [
                  f"  {n + 4} 行目（cruise: の線の形ではない）: > cruise: マージ = 関門を通ればマージ",
                  f"  {n + 5} 行目（cruise: の線の形ではない）: - cruise: 実機確認 = Refs でマージ",
                  f"  {n + 6} 行目（cruise: の線の形ではない）: Cruise: マージ"])
        check("線は指紋に入る", o["線は指紋に入る"])
        check("線だけ書き換えた本文の apply は 3 で、台帳を作らない", o["線だけ書き換えた apply"] == (3, False))
        check("apply は 0 で、確かめた線と指紋を出所として台帳に残す",
              o["線の apply"] == 0 and o["線の台帳"] == ({"仕様の穴": "推奨で決めて起票", "直す線": "既定"}, True))
        check("線の無い本文の台帳には lines を書かない", o["線なしの台帳"] is False)
        check("2 度目に本文の線が違えば 3 で名指しし、台帳を変えない", o["線の 2 度目"] == (3, True, True))
        check("2 度目に本文の線が同じなら名指ししない", o["線が同じ 2 度目"] == (3, False))
        none, alldone = o["空の言い分け"]
        check("チェックリストが無いことと、全部済んだことを別の言葉で言う",
              "1 本も無い" in none and "/dev-loop:dev-loop" in none and "すべて [x]" in alldone)

        print("\n周の途中の課題の既定を起動時に見せる（#1914）")
        skill_text = CRUISE_SKILL.read_text(encoding="utf-8")
        page_text = CRUISE_PAGE.read_text(encoding="utf-8")
        unwritten = mod.UNWRITTEN["周の途中の課題"]
        check("SKILL.md §2（1 の説明と問いの画面）・公開ページ・show の説明が、同じ文で既定と回らないことを言う",
              found_default_missing(skill_text, page_text, unwritten) == [])
        # 陽性対照: どれか 1 つから文を外すと、その場所を名指しする
        check("陽性対照: 問いの画面から文を外すと名指しする",
              found_default_missing(skill_text.replace(f"`外に出す`——{FOUND_DEFAULT}", "`外に出す`"), page_text, unwritten)
              == ["SKILL.md §2 の問いの画面", "SKILL.md §2 の問いの画面の回し方"])
        check("陽性対照: 1 の説明から文を外すと名指しする",
              found_default_missing(skill_text.replace(f"既定の `外に出す`（{FOUND_DEFAULT}）", "既定の `外に出す`"), page_text, unwritten)
              == ["SKILL.md §2 の 1 の説明"])
        check("陽性対照: 問いの画面から回し方を外すと名指しする",
              found_default_missing(skill_text.replace("。回したいなら `台帳に足して直す` を選ぶ」", "」"), page_text, unwritten)
              == ["SKILL.md §2 の問いの画面の回し方"])
        check("陽性対照: 再開の言い直しを外すと名指しする",
              found_default_missing(skill_text.replace("を見せずに台帳の値で言い直して見せる**", "をそのまま見せる**"), page_text, unwritten)
              == ["SKILL.md §2 の再開の言い直し"])
        check("陽性対照: 問いが新規の起動でだけ出ることを §2 から外すと名指しする",
              found_default_missing(skill_text.replace("**この問いは新規の起動でだけ出る——", "**この問いは"), page_text, unwritten)
              == ["SKILL.md §2 の問いが出る起動"])
        check("陽性対照: 問いが新規の起動でだけ出ることを公開ページから外すと名指しする",
              found_default_missing(skill_text, page_text.replace("この問いは新規の起動でだけ出ます（再開では出ません）", "この問いは出ます"), unwritten)
              == ["公開ページの問いが出る起動"])
        check("陽性対照: show の説明から台帳の値が効くことを外すと名指しする",
              found_default_missing(skill_text, page_text, unwritten.replace("、答えは台帳に残って既定より効く（再開では台帳の値を見る）", "")) == ["show の説明"])
        check("陽性対照: 公開ページから回し方を外すと名指しする",
              found_default_missing(skill_text, page_text.replace("その課題を同じ cruise で直したいなら", "直したいなら"), unwritten)
              == ["公開ページの回し方"])
        check("陽性対照: 公開ページから文を外すと名指しする",
              found_default_missing(skill_text, page_text.replace(FOUND_DEFAULT, "回らない"), unwritten) == ["公開ページ"])
        check("陽性対照: show の説明から文を外すと名指しする",
              found_default_missing(skill_text, page_text, unwritten.replace(FOUND_DEFAULT, "")) == ["show の説明"])
        check("既定は外に出すのまま（ledger.py の LINES の最初の値）",
              mod.lines_table(LEDGER)["周の途中の課題"][0] == "外に出す")

        print("\nspec-loop から来た子 Issue（C14・#470）")
        tag_no = "#12, #13——仕様の穴 の線は効かない（値が 推奨で決めて起票（spec-loop の Issue を含む） でなければ、穴に当たれば止まる）"
        failed = "判定できなかった: #15（gh: #15 を取れなかった）"
        check("1 行目の印の子（BOM・前後の空白・CRLF でも）を名指しし、2 行目の印の子は数えない・取れない子は判定できなかったと名指しする（線なしは効かない）",
              o["子の印（線なし）"] == (0, [tag_no, failed]))
        check("仕様の穴 = 推奨で決めて起票 でも効かない（今までどおり）",
              o["子の印（推奨で決めて起票）"] == (0, [tag_no, failed]))
        check("推奨で決めて起票（spec-loop の Issue を含む） なら効く、と止まる穴を添えて言う",
              o["子の印（spec-loop を含む）"] == (0, [
                  "#12, #13——仕様の穴 の線が効く（周の中で実装に当たった穴だけ。Red テストと食い違う穴・既にした回答を変える穴・"
                  "内部の表に載る判断・指紋の不一致・周の途中の課題の穴では止まる）", failed]))
        check("その値の線は apply で台帳に残せる（LINES にある）", o["spec-loop を含む値の apply"] == 0)
        check("子の印は指紋に入らない（子の本文が変わっても同じ指紋）", o["子の印は指紋に入らない"])
        check("spec-loop から来た子が無ければ「無い」と言う（陽性対照の空）", o["子の印（無い）"] == (0, ["無い"]))

        print("\n無人の既定（C15・#2014）")
        auto = "自律マージ: 関門を通った周をマージし、マージの前の判断は推奨で決めて起票する（マージ = 関門を通ればマージ・マージ前の判断 = 推奨で決めて起票（後退・未達を含む））"
        restart = ("起こし直し: 利用上限で止まったら外側のループが解除の時刻まで待ち、再開の保険（launchd・30 分おき）を張る"
                   "（解除が遠い・週の上限・費用の上限では止まって知らせる）")
        found = "周の途中の課題: 周の途中の課題とフォローアップの Issue を台帳に足して回す（足すのは 10 件まで・後続の後続は利用者の判断待ち）（周の途中の課題 = 台帳に足して直す）"
        check("show --unattended は 3 つの既定を出す", o["無人の show"] == (0, [auto, restart, found]))
        check("--unattended の無い show は無人の既定を出さず、今の説明のまま", o["無人でない show"] == (0, False, True))
        check("--unattended の show は、既定の効く書いていない線を「無人の既定が効く」と出す",
              [l for l in o["無人の show の線"] if "無人の既定が効く" in l] == [
                  "マージ: 書いていない（無人の既定が効く——下の「無人の既定」）",
                  "周の途中の課題: 書いていない（無人の既定が効く——下の「無人の既定」）",
                  "マージ前の判断: 書いていない（無人の既定が効く——下の「無人の既定」）"])
        defaults = {"マージ": "関門を通ればマージ", "マージ前の判断": "推奨で決めて起票（後退・未達を含む）", "周の途中の課題": "台帳に足して直す"}
        check("線が無くても apply --unattended は 3 つの線を出所（起動口の無人の既定と時刻）つきで書き、起こし直しは既定",
              o["無人の apply"] == (0, defaults, True, "起こし直し=既定\n"))
        check("本文の行（マージ = 止まる・周の途中の課題 = 外に出す）に従い、マージ前の判断の既定も書かない",
              o["本文の行に従う"] == (0, {"マージ": "止まる", "周の途中の課題": "外に出す"}, True))
        check("本文の行に従うことを show が言う",
              o["本文の行に従う show"] == (0, ["自律マージ: 親 Issue の行 マージ = 止まる に従う（マージしないので、マージ前の判断の既定も書かない）",
                                            restart, "周の途中の課題: 周の途中の課題とフォローアップの Issue を台帳に足して回す（足すのは 10 件まで・後続の後続は利用者の判断待ち）・周の途中の課題 = 外に出す（親 Issue の行に従う）"]))
        check("--drop 自律マージ,起こし直し: マージの線を書かず、選んだことは外す、ほかの既定と本文の線は書く",
              o["外す（自律マージ・起こし直し）"] == (0, {"仕様の穴": "止まる", "周の途中の課題": "台帳に足して直す"}, "起こし直し=外す\n", True))
        check("--drop を 2 度渡すと両方外し、線が無ければ台帳に lines を書かない",
              o["外す（全部の線）"] == (0, None, "", "起こし直し=既定\n"))
        check("--dist-confirmed は出所の最後の括弧に印を置き、ledger.py show が配布の確認ありと読む",
              o["配布の印"][:2] == (0, True) and o["配布の印の show"])
        check("マージの線の無い --dist-confirmed は 3 で、台帳も選んだことも残さない", o["マージの無い配布の印"] == (3, None, False, None))
        for name in ("ルールセットのレビュー", "マージキュー", "保護のレビュー", "保護の 404（管理者でない）", "ルールセットを取れない", "既定のブランチを取れない",
                     "別の 403（権限）", "別の 403（ブランチ）", "保護の必須のレビューがプランの 403"):
            got = o[f"マージが効かない {name}"]
            check(f"マージが効かない（{name}）: show がそう出し、apply はマージの既定を書かず止まる線に落とす（周の途中の課題は書く）",
                  got[0] == 0 and got[1] is not None and got[1].startswith("自律マージ: このリポジトリではマージが効かない（")
                  and got[1].endswith("——既定を書かず、止まる線に落とす")
                  and got[2] == 0 and got[3] == {"周の途中の課題": "台帳に足して直す"})
        check("理由を名指しする（承認の人数・マージキュー・判定できなかった）",
              "承認 1 人" in str(o["マージが効かない ルールセットのレビュー"][1]) and "マージキュー" in str(o["マージが効かない マージキュー"][1])
              and "承認 2 人" in str(o["マージが効かない 保護のレビュー"][1])
              and "判定できなかった" in str(o["マージが効かない 保護の 404（管理者でない）"][1])
              and "判定できなかった" in str(o["マージが効かない 既定のブランチを取れない"][1]))
        check("プランの 403 以外の 403 と、保護の必須のレビューのプランの 403 は判定できなかったと名指しする（保護なしと読まない）",
              all("判定できなかった" in str(o[f"マージが効かない {n}"][1])
                  for n in ("別の 403（権限）", "別の 403（ブランチ）", "保護の必須のレビューがプランの 403")))
        for name in ("保護のレビューが無い", "承認 0 人", "ステータスチェックだけ", "無料プランの 403（ルールセット）", "無料プランの 403（ルールセットとブランチ）"):
            check(f"マージが効く（{name}）なら既定を書く", o[f"マージが効く {name}"] == (0, "関門を通ればマージ"))
        got = o["行があるのに効かない"]
        check("親 Issue の行がマージを許すのに効かなければ、行のまま名指しする",
              got[0] == 0 and got[1] is not None
              and got[1][0].startswith("自律マージ: このリポジトリではマージが効かない（")
              and got[1][0].endswith("（親 Issue の行 マージ = 関門を通ればマージ はそのまま）")
              and got[1][-1].startswith("注意: 親 Issue の行はマージを許すが、このリポジトリではマージが効かない（main のルールセットが承認 1 人"))
        check("--unattended の無い --drop・--dist-confirmed と表に無い名前は 2 で、台帳を作らない", o["無人の引数"] == (2, 2, 2, False))
        check("--unattended の無い apply は選んだことのファイルを書かない", o["無人でない apply の選んだこと"] is None)
        check("--unattended の無い apply で作り直すと、前の台帳の答え（外す）を消す", o["作り直しで前の答えを消す"] == ("起こし直し=外す\n", 0, None))

        print("\n判定できない（C10）・引数")
        check("gh の失敗は 4", o["gh の失敗"] == 4)
        check("gh を通しても同じ指紋（陽性対照）・gh issue view 50 --json body",
              o["gh を通す"][:2] == (0, True) and o["gh を通す"][2][:5] == ["issue", "view", "50", "--json", "body"])
        check("git の外の apply は 4 で、何も書かない", o["git の外"] == (4, []))
        check("番号でない・0・--digest なしは 2", o["引数"] == (2, 2, 2))

        print("\n終了コードが docstring の表と一致する（C11）")
        source = SCRIPT.read_text(encoding="utf-8")
        table = source.split("## 終了コード")[1].split("## ")[0]
        documented = {int(m) for m in re.findall(r"^\| (\d+) \|", table, re.M)}
        defined = {mod.EXIT_OK, mod.EXIT_USAGE, mod.EXIT_REJECTED, mod.EXIT_UNKNOWN}
        check(f"表 {sorted(documented)} と定数 {sorted(defined)}", documented == defined)

        print("\n変異テスト（壊したのに緑なら失格。C11）")
        for name, pairs in MUTATIONS.items():
            mutated = source
            missing = [n for n, _ in pairs if n not in mutated]
            if missing:
                check(f"変異を当てる先がある: {name}", False)
                continue
            for needle, replacement in pairs:
                mutated = mutated.replace(needle, replacement, 1)
            d = tmp / f"mut-{abs(hash(name))}"
            d.mkdir()
            broken = d / "parent-issue.py"
            broken.write_text(mutated, encoding="utf-8")
            # **読み込めない変異は「殺せた」ではなく「当てられなかった」**（test-ledger.py と同じ）
            try:
                mutant = load(broken)
            except Exception as exc:
                check(f"変異を読み込める（当てられなかった）: {name}: {type(exc).__name__}", False)
                continue
            # **食い違った時点で止める**（`Observations`。#494）——判定は止めない場合の `got != o` と同じ
            try:
                got = scenario(mutant, tmp, f"mut-{abs(hash(name))}", ref=dict(o))
            except _Diverged:
                check(f"変異を殺せる: {name}", True)
                continue
            except Exception:
                check(f"変異を殺せる: {name}", True)
                continue
            check(f"変異を殺せる: {name}", got != o)

        print("\n「守る」の行数と変異の数が 1 対 1 か（手で数えない）")
        body = source.split("守る:")[1].split("守らない:")[0]
        promises = [l for l in body.splitlines() if l.startswith("- ")]
        check(f"本体の「守る」{len(promises)} 行に対して変異が {len(MUTATIONS)} 件", len(promises) == len(MUTATIONS))

        print("\n実環境を対象にしない歯止め（C12）")
        try:
            assert_not_real_repo(REAL_REPO)
        except AssertionError:
            check("実リポジトリを対象にすると落ちる", True)
        else:
            check("実リポジトリを対象にすると落ちる", False)

    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("親 Issue の取り出しのテスト: すべて合格")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
