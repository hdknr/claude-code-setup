#!/usr/bin/env python3
"""`loop-doctor.py` の回帰テスト（#2178）。

    python3 scripts/test-loop-doctor.py

**実環境も GitHub も触らない。** 記録・台帳・ループの出力は毎回テンポラリに作り（`assert_not_real_home`）、`gh` は偽物に差し替える。
試料は合成で、形は 2026-12-28 に手元の記録・ループの出力・jobs API から読んだものに合わせた。

**変異テストを含む。** 本体の docstring の「守る」の行ごとに 1 つ変異を当て、観測が変わらなければ失格とする。
"""
from __future__ import annotations

import concurrent.futures
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "loop-doctor.py"
SKILL = ROOT / ".claude" / "skills" / "loop-doctor" / "SKILL.md"
REAL = Path(os.path.expanduser("~")) / ".claude" / "projects"
SINCE, UNTIL = "2026-12-01", "2026-12-20"
SECRET = "Acme_Billing"
UUID = "12345678-1234-1234-1234-123456789abc"
failures: list[str] = []


def check(name: str, ok: bool) -> None:
    print(f"  {'OK' if ok else 'NG'}  {name}")
    if not ok:
        failures.append(name)


def assert_not_real_home(path: Path) -> None:
    resolved = path.resolve()
    assert resolved != REAL.resolve() and REAL.resolve() not in resolved.parents, "実ホームの記録を対象にしている"
    assert resolved.is_relative_to(Path(tempfile.gettempdir()).resolve()), "対象がテンポラリの外にある"


def load(source: str | None = None):
    """本体を読み込む。`source` を渡すと、書き換えた本体を同じ場所の本体として読む。"""
    name = f"loop_doctor_{abs(hash(source))}"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    if source is None:
        spec.loader.exec_module(module)
    else:
        exec(compile(source, str(SCRIPT), "exec"), module.__dict__)
    # 書き換えた本体は子プロセスから読めないので、スレッドで走らせる（本物のプロセスは CLI の試験で通す）
    module.futures.ProcessPoolExecutor = concurrent.futures.ThreadPoolExecutor
    return module


# --- 試料 ---

def stamp(day: str, minute: int) -> str:
    return (dt.datetime.fromisoformat(day) + dt.timedelta(minutes=minute)).isoformat() + ".000Z"


def cycle(projects: Path, folder: str, session: str, cwd: Path, issue: int, skill: str, versions, day="2026-12-05",
          minutes=60, refused=0, stuck=False, output=100000, also=None, wake=None) -> None:
    """周 1 つの記録。モデルの時間が `minutes` 分、その後の人間待ちが 500 分。"""
    rows = [{"type": "user", "message": {"role": "user", "content":
             f"<command-name>/dev-loop:{skill}</command-name><command-args>{issue}</command-args>"}}]
    for v in versions:
        rows.append({"type": "user", "isMeta": True, "message": {"role": "user", "content": [
            {"type": "text", "text": f"Base directory for this skill: /c/dev-loop/{v}/skills/{skill}\n\n<!-- skill-version: {v} -->"}]}})
    if also:  # 同じセッションで別の番号も起動した（混在）
        rows.append({"type": "user", "message": {"role": "user", "content":
                     f"<command-name>/dev-loop:{skill}</command-name><command-args>{also}</command-args>"}})
    times = [0] * len(rows)
    for _ in range(refused):
        rows.append({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t", "is_error": True, "content": GUARD + " x, but it is complex. Refusing to run it"}]}})
        times.append(0)
    rows.append({"type": "assistant", "message": {"id": f"m-{session}", "model": "x", "stop_reason": "end_turn",
                 "content": [{"type": "text", "text": "ok"}], "usage": {"output_tokens": output}}})
    times.append(minutes)
    rows.append({"type": "user", "message": {"role": "user", "content": "続けて"}})
    times.append(minutes + 500)
    if stuck:  # 60 分後に解ける上限。`wake` を渡すと、その分だけ後に通知で動き出す
        reset = dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc) + dt.timedelta(minutes=minutes + 560)
        rows.append({"type": "assistant", "error": "rate_limit", "quotaLimits": {"resetsAt": reset.timestamp()}, "message": {"content": []}})
        times.append(minutes + 500)
    if wake:
        rows += [{"type": "user", "message": {"role": "user", "content": "<task-notification>x</task-notification>"}},
                 {"type": "assistant", "message": {"id": f"w-{session}", "model": "x", "content": [{"type": "text", "text": "ok"}]}}]
        times += [minutes + 500 + wake] * 2
    target = projects / folder
    target.mkdir(parents=True, exist_ok=True)
    with (target / f"{session}.jsonl").open("w", encoding="utf-8") as handle:
        for i, (r, t) in enumerate(zip(rows, times)):
            handle.write(json.dumps({**r, "uuid": f"{session}-{i}", "timestamp": stamp(day, t), "cwd": str(cwd)}) + "\n")


def launch(folder: Path, number: int, *, stage="planner", version="0.180.1", minutes=1, denied=0, day="20261205",
           status=None, error=False, result=True, session="none", old=True) -> None:
    """起動 1 回の出力。台帳を読んだ行（いまの段）が始めに、段を済ませた行（**次の段**）が終わりに出る。"""
    rows = [{"type": "system", "subtype": "init", "session_id": session, "path": f"/c/spec-loop/{version}/skills"}]
    if stage:
        rows.append({"type": "user", "content": f"running: phase=spec-review 周=7 段={stage}"})
    rows += [{"type": "system", "subtype": "permission_denied"}] * denied
    if stage:
        rows.append({"type": "user", "content": "phase=spec-review cycle=7 stage=narrow commit=abc"})
    if result:
        end = {"type": "result", "is_error": error, "api_error_status": status, "session_id": session,
               "modelUsage": {"x": {"outputTokens": 200000, "inputTokens": None}}}
        rows += [{**end, "duration_ms": minutes * 60000 - 6000}, {**end, "duration_ms": 6000}]  # ターンごとに 1 行。長さは足す
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{number:03}-{day}T0000{number % 60:02}Z.out"
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    if old:
        os.utime(out, (out.stat().st_mtime - 7200,) * 2)


def build(tmp: Path):
    projects, repo = tmp / "projects", tmp / "work" / "Client_Co" / SECRET
    plans = repo / ".claude" / "plans"
    plans.mkdir(parents=True)
    (repo / ".git").mkdir()
    (repo / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:zenith-corp/ledger-core.git\n', encoding="utf-8")
    folder = "-work-Client-Co-Acme-Billing"
    # 単独の周: 版 3 が 5 周（中央値 200 分 = 超過）・版 2 が 5 周（10 分 = 異常なし）・版の混在 1 周・期間より前から続く 1 周
    for i in range(5):
        cycle(projects, folder, f"a{i}", repo, 100 + i, "dev-loop", ["3.1.0"], minutes=200, refused=1)
        cycle(projects, folder, f"b{i}", repo, 200 + i, "dev-loop", ["2.9.0"], minutes=10)
    cycle(projects, folder, "mix", repo, 300, "dev-loop", ["2.9.0", "3.1.0"], minutes=10)
    cycle(projects, folder, "old", repo, 301, "dev-loop", ["2.9.0"], day="2026-11-30", minutes=2000)
    cycle(projects, folder, "late", repo, 304, "dev-loop", ["2.9.0"], day="2026-12-21", minutes=900)  # 期間より後
    cycle(projects, folder, "m1", repo, 302, "dev-loop", ["3.1.0"], minutes=5)  # 番号 302 は混在のセッションにも出る
    cycle(projects, folder, "m2", repo, 302, "dev-loop", ["3.1.0"], minutes=900, also=303)
    # cruise: 済んだ 2 件の台帳つき 5 周（200 分 → 1 件 100 分 = 超過）。1 周は台帳に await、1 周は台帳が無いまま止まった
    for i in range(6):
        cycle(projects, folder, f"c{i}", repo, 400 + i, "cruise", ["3.1.0"], minutes=200, stuck=i in (1, 5))
        states = ["merged", "merged_unverified"] + (["await"] if i == 0 else [])
        if i < 5:
            (plans / f"cruise-issue-{400 + i}.json").write_text(json.dumps({"issues": [{"state": s} for s in states]}), encoding="utf-8")
    (sub_other := projects / folder / "judge-session" / "subagents").mkdir(parents=True)
    (sub_other / "agent-2.meta.json").write_text(json.dumps({"agentType": "general-purpose"}), encoding="utf-8")
    (sub_other / "agent-2.jsonl").write_text("", encoding="utf-8")
    loop = plans / "spec-autopilot-v1-loop"
    for i in range(5):
        launch(loop, i, minutes=30, denied=20, session="judge-session" if i == 0 else "none")
    launch(loop, 10, stage="commit")
    launch(loop, 11, stage="planner", status=429, error=True, minutes=0, session="cut-session")
    launch(loop, 12, stage="planner", result=False, session="lost-session")
    launch(loop, 13, stage="planner", day="20261101", minutes=1)
    launch(loop, 15, stage="fix1", status=429, error=True)  # この段はこの 1 回だけで、標本が残らない
    launch(loop, 14, stage="planner", result=False, old=False)  # いま走っている
    (projects / (re.sub(r"[^A-Za-z0-9]", "-", str(repo.parent)) + "-hidden-client")).mkdir()  # 記録が消えて cwd の読めないリポジトリ
    sub = projects / folder / "judge-session" / "subagents"
    sub.mkdir(parents=True, exist_ok=True)
    (sub / "agent-1.meta.json").write_text(json.dumps({"agentType": "spec-loop:formal-checker"}), encoding="utf-8")
    (sub / "agent-1.jsonl").write_text("\n".join(json.dumps(
        {"type": "assistant", "timestamp": stamp("2026-12-05", t), "message": {"id": "j", "model": "x", "usage": {"output_tokens": 1}}})
        for t in (0, 40)), encoding="utf-8")
    cut = projects / folder / "cut-session" / "subagents"  # 上限で切れた起動の判定役
    cut.mkdir(parents=True)
    for name in ("agent-1.meta.json", "agent-1.jsonl"):
        (cut / name).write_text((sub / name).read_text(encoding="utf-8"), encoding="utf-8")
    # red-team は標本が 1 つも残らない: 上限で切れた起動・結果の行の無い起動・最後まで終わったが記録の読めないもの
    gone = projects / folder / "lost-session" / "subagents"
    gone.mkdir(parents=True)
    for place, name in ((cut, "agent-3"), (gone, "agent-3"), (sub, "agent-3")):
        (place / f"{name}.meta.json").write_text(json.dumps({"agentType": "spec-loop:red-team"}), encoding="utf-8")
        (place / f"{name}.jsonl").write_text("" if place is sub else (sub / "agent-1.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
    (sub / "agent-4.meta.json").write_text('{"agentType": "spec-lo', encoding="utf-8")  # 途中で切れて、役が分からない
    (sub / "agent-5.meta.json").write_text("{}", encoding="utf-8")
    (sub / "agent-6.jsonl").write_text("{}\n", encoding="utf-8")  # meta.json が無い
    (sub / "agent-7.meta.json").write_text(json.dumps({"agentType": "spec-loop:red-team"}), encoding="utf-8")
    (sub / "agent-7.jsonl").write_text(json.dumps({k: v for k, v in json.loads((sub / "agent-1.jsonl").read_text(encoding="utf-8").splitlines()[-1]).items()
                                                   if k != "timestamp"}) + "\n", encoding="utf-8")  # 時刻が無い
    return projects, repo


def ci_sample():
    """PR の run: 1 日 1 本 × 20 日（前半 60 分・後半 120 分・律速は heavy）＋ skip の多い run・失敗・再実行・取り消し。"""
    runs, jobs = [], {}
    for i in range(20):
        day = f"2026-12-{1 + i:02}"
        start = dt.datetime.fromisoformat(day)
        runs.append({"databaseId": i, "attempt": 1, "conclusion": "success", "createdAt": stamp(day, 0), "startedAt": stamp(day, 0)})
        iso = lambda m, s=start: (s + dt.timedelta(minutes=m)).isoformat() + "Z"  # noqa: E731
        light = i >= 15
        jobs[i] = [{"name": "check", "conclusion": "success", "created_at": iso(0), "started_at": iso(0), "completed_at": iso(2)},
                   *({"name": n, "conclusion": "skipped" if light else "success", "created_at": iso(0),
                      "started_at": iso(1), "completed_at": iso(1 if light else end)} for n, end in (("heavy", 61 if i < 10 else 121), ("mid", 30)))]
    for n, (conclusion, attempt) in enumerate([("failure", 1), ("success", 2), ("cancelled", 1)], 90):
        runs.append({"databaseId": n, "attempt": attempt, "conclusion": conclusion, "createdAt": stamp("2026-12-03", 0),
                     "startedAt": stamp("2026-12-03", 0)})
    return runs, jobs


class FakeGh:
    """`subprocess.run` の代わり。呼ばれた引数を残し、決めた答えを返す。"""

    def __init__(self, issues=(), broken=False):
        self.calls, self.issues, self.broken = [], list(issues), broken
        self.runs, self.jobs = ci_sample()
        self.limit = 1000

    def __call__(self, argv, **_):
        self.calls.append(argv)
        out, option = "", dict(zip(argv, argv[1:]))
        if argv[1:3] == ["run", "list"]:
            first, last = option["--created"].split("..")
            inside = [r for r in self.runs if first <= r["createdAt"][:10] <= last and option["--event"] == "pull_request"]
            out = json.dumps(inside[::-1][:self.limit])
        elif argv[1] == "api":
            out = json.dumps({"jobs": self.jobs[int(re.search(r"runs/(\d+)/", argv[2]).group(1))]})
        elif argv[1:3] == ["issue", "list"]:
            mark = '"loop-doctor: ' in option["--search"]
            out = json.dumps([i for i in self.issues if (option["--state"] == "all" or i["state"] == "OPEN")
                              and mark == ("loop-doctor: " in (i["body"] or ""))])
        return subprocess.CompletedProcess(argv, 1 if self.broken else 0, out, "boom" if self.broken else "")


@contextlib.contextmanager
def fake_gh(module, fake):
    original = module.subprocess.run
    module.subprocess.run = fake
    try:
        yield fake
    finally:
        module.subprocess.run = original


def run(module, *args) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = module.main([str(a) for a in args])
    return code, out.getvalue()


GOOD = "# CI が遅い\n\n<!-- loop-doctor: ci.wall / PR の run -->\n\nあるリポジトリで 3 回。https://github.com/hdknr/claude-code-setup/issues/929の目標と、12/26 の PR 12 本。"\
       "scripts/loop-doctor.py と読み/書き/消し。UTF-8。github.com/hdknr/claude-code-setup/issues/929 とhttps://hdknr.github.io/claude-code-setup/ を見る。\n"
BAD = {
    "リポジトリ名": f"{SECRET} で起きた",
    "リポジトリ名（綴り違い）": "acme-billing で起きた",
    "組織名": "client_co の案件",
    "リポジトリ名（区切り無し）": "AcmeBillingで起きた",
    "リポジトリ名（空白）": "acme billing で起きた",
    "リポジトリ名（全角）": "Ａｃｍｅ＿Ｂｉｌｌｉｎｇ で起きた",
    "記録に cwd の無いリポジトリ": "hidden-client で起きた",
    "origin の名前": "ZENITH-CORP の ledger-core",
    "絶対パス": "/Users/someone/x.py を見た",
    "絶対パス（助詞でない日本語の直後）": "記録/Users/someone/x.py",
    "絶対パス（日本語の直後）": "場所は/Users/someone/x.py です",
    "絶対パス（コロンの直後）": "場所:/data1/clientx/x.py",
    "絶対パス（ほかの根）": "/srv/clientx/x.py",
    "スキームの無い URL": "gitlab.example.com/grp/proj",
    "スキームの無い GitHub": "github.com/other/thing",
    "番号のパス": "issues/45 を見た",
    "ホームのパス": "~/notes/x",
    "ホームのパス（日本語の直後）": "記録は~/notes/x",
    "ホームのパス（変数）": "$HOME/clientx",
    "Windows のパス": "置き場はC:\\clients\\x",
    "記録のディレクトリ名": "-Users-someone-x",
    "ほかのリポジトリの URL": "https://github.com/other/thing/issues/3",
    "名前の似た別のリポジトリの URL": "https://github.com/hdknr/claude-code-setup-private/issues/3",
    "GitHub のほかの URL": "https://gitlab.com/o/r/-/issues/3",
    "課題管理の URL": "https://spam.example.com/view/x",
    "ファイルの URL": "file:///data",
    "課題キー": "対応はFOO-15で行う",
    "リポジトリつきの番号": "other/thing#3",
    "裸の番号": "課題 #12 で起きた",
    "裸の番号（日本語の直後）": "課題#12で起きた",
    "裸の番号（語の直後）": "Issue#12",
    "番号（# 無し）": "PR 34 と Issue 12",
    "番号（コロン）": "Issue: 45 を見た",
    "番号（日本語の名前）": "プルリクエスト 45 で直した",
    "セッション ID": UUID,
    "セッション ID（日本語の直後）": f"セッション{UUID}です",
    "メールアドレス": "someone@example.com",
    "書きかけの欄": "{{原因}}",
    # #2183 で通っていたもの
    "ブランチの名前": "issue/45-login で直した",
    "番号（番号の語）": "Issue番号45 を見た",
    "番号（No.）": "Issue No.45 を見た",
    "番号（括弧）": "Issue（45）を見た",
    "番号のパス（pulls）": "pulls/45 を見た",
    "ポートつきのホスト": "git.example.com:8443 で動く",
    "ポートつきのホスト（パスつき）": "git.example.com:8443/grp/proj",
    "ポートつきの IP": "10.0.0.12:8080",
    "scp の形": "git.example.com:grp/proj",
    # 通すもの（FINE）と隣り合う形
    "番号（番号は）": "Issue番号は45",
    "番号（記号と No.）": "Issue: No.45",
    "番号（括弧の中の No.）": "Issue（No.45）",
    "このリポジトリの番号につないだ番号": "hdknr/claude-code-setup#2178/#45",
    "このリポジトリの Issue の URL につないだ番号": "https://github.com/hdknr/claude-code-setup/issues/9/acme/app/pull/45",
    "このリポジトリに見える名前": "nothdknr/claude-code-setup/issue-45",
    "ファイル名の並びに見えるホスト（末尾）": "plugin.json/client.login",
    "ファイル名に見えるホスト": "client.rs/index.html",
    "ファイル名の並びの続き": "plugin.json/marketplace.json/clientx",
    "似た名前のリポジトリ": "hdknr/claude-code-setup-private/issue-45",
    "ほかのリポジトリの計画ファイル": "other/docs/plans/issue-45.md",
    "このリポジトリの URL の隣の番号": "https://github.com/hdknr/claude-code-setup/issues/929 と #45",
    "このリポジトリの URL の中の名前": f"https://github.com/hdknr/claude-code-setup/blob/main/{SECRET}.md",
    "このリポジトリの URL の中のセッション ID": f"https://github.com/hdknr/claude-code-setup/blob/main/{UUID}.md",
    "ファイル名の並びに見えるホスト": "gitlab.example.com/plugin.json",
    "ネットワークのパス（ドメインの名前）": "//files.example.com/share/x を見た",
    # 頭の段に日本語の無いパス。記号が混ざっても止める
    **{f"絶対パス（{path}）": path for path in ("/@acme/clientx/app", "/{env}/clientx/app", "/srv+data/clientx/x", "/client%20x/app", "場所は/@acme/clientx/app")},
    "ネットワークのパス（`:` の後に `.`）": "//https:No.host:8080/",
    "番号（数えない語が続く）": "Issue 45 を見た",
    **{f"絶対パス（日本語の字の範囲の外: {path}）": path for path in ("/𠮷/資料", "/ゝ/資料", "/・/資料")},
    **{f"ポートつきのホスト（末尾が {end}）": f"git.example.{end}:8443" for end in ("com", "net", "org", "jp")},
}
# 見分けられないもの。止めも通しもせず、利用者に確かめる（#2185）
ASK = {
    "絶対パス（日本語の段）": "場所: /クライアント/資料",
    "番号（数量に見える語が続く）": "Issue 45 本文に書かれていた",
    "番号（!）": "!45 を見た",
    "絶対パス（日本語の段・語の直後）": "場所は/クライアント/資料",
    "ネットワークのパス": "//host/share/x を見た",
    "ポートつきのホスト（1 語）": "gitserver:8080/x",
    "番号（件名）": "Issue 45 件名が違う",
    "番号（回答）": "PR 45 回答待ち",
    "番号（個別）": "Issue 45 個別に見る",
    "番号（つづき）": "Issue 45 つづき",
    "番号（本対応）": "Issue 45 本対応で直す",
    "番号（件分析）": "Issue 45 件分析した",
    "番号（プロジェクトの後の !）": "grp/proj!45 を見た",
    "絶対パス（矢印の後の日本語の段）": "→ /クライアント/資料",
    "絶対パス（助詞と空白の後の日本語の段）": "場所から /顧客/資料",
    "絶対パス（一覧の印の後の日本語の段）": "1. /顧客/資料",
    "絶対パス（保存先の後の日本語の段）": "保存先 /顧客/資料",
    "絶対パス（長い日本語の段）": "資料 /クライアント/見積",
    "絶対パス（英字の混ざる日本語の段）": "参照 /顧客A/x",
    "絶対パス（日本語の段・場所の語の直後）": "場所は/顧客/資料",
    "絶対パス（空白の後の長い最後の段）": "台帳 /顧客/株式会社山田商事",
    **{f"絶対パス（{word}と空白の後の日本語の段）": f"{word} /顧客/資料" for word in ("場所", "パス", "置き場", "フォルダ", "ディレクトリ")},
    "番号（件分かった）": "Issue 45 件分かった",
    "番号（回目）": "Issue 45 回目で直した",
    **{f"番号（{before}の後の !）": f"{before}!45{after}" for before, after in (("修正", ""), ("**", "**"), ("→", ""), ("|", "|"), (">", ""), ("【", "】"))},
    "番号（! と時点）": "!45 時点",
    "番号（! と日本語）": "!45 日本語対応",
    "番号（! と月曜）": "!45 月曜",
    "ポートつきのホスト（内部の名前）": "db.client.internal:5432",
    "ネットワークのパス（コロンの直後）": "場所：//host/share/x",
    "空白の後の並び": "申請 /承認/登録 の流れ",
    "式の否定": "a||!1 と b=!2 と c?!1:d",
    "見出しの番号": "課題（1）背景と目的",
    "半角の ! の後の倍": "OK!3 倍になった",
    # #2185 の例
    **{text: text for text in (
        "申請 /承認/登録の画面", "Issue 3 件分だけ", "PR 30 本中だけ", "Issue 3 件分から", "a,!1", "{!1}", "x;!1", "self.logger.info:42", "app.config.local:12", "//TODO/fix",
        "課題（45）", "MR ！45", "!45 位置を直す", "db.local:5432", "registry:5000/_catalog", "場所が/クライアント/資料", "保存先を/顧客/資料にする")},
    # #2183 の W1〜W7 のうち、見分けられない形
    **{text: text for text in ("資料 /顧客/佐藤はなこ", "資料 /顧客/見積もり書", "フォルダを/作成/削除", "パスが/相対/絶対で違う", "db.prod.internal:443", "未解決の課題（12）", "プルリク（3）", "threading.local:1234")},
    "番号（全角の語の後の全角の !）": "ＭＲ！45",
    "番号（全角の空白の後の全角の !）": "MR\u3000！45",
    **{f"絶対パス（{path}）": path for path in ("/〇〇/資料", "/々/資料")},
    **{f"絶対パス（{before}の直後）": f"{before}/顧客/見積" for before in "「『（(：:`\"'"},
    **{f"絶対パス（{word}の直後の記号の段）": f"{word}/@acme/clientx" for word in ("場所が", "場所を")},
    "番号（課題と No.）": "課題（No.45）",
    "番号（プルリクエストと括弧）": "プルリクエスト（45）",
    "番号（チケットと括弧）": "チケット（45）",
    "絶対パス（鉤括弧の中の日本語の段）": "「/顧客/資料」",
    **{f"場所の語（{word}）の直後": f"{word}は/顧客/資料" for word in ("場所", "パス", "保存先", "置き場", "フォルダ", "ディレクトリ")},
    **{f"場所の語と助詞（{word}）": f"場所{word}/顧客/資料" for word in "はがを"},
    **{f"内部のホスト（{end}）": f"db.{end}:5432" for end in ("local", "internal", "intra", "lan", "corp")},
    **{f"語でもある末尾のホスト（{end}）": f"db.prod.{end}:5432" for end in ("io", "dev", "app", "co", "info", "biz", "cloud", "example", "test")},
    **{f"数える字（{unit}）に語が続く": f"Issue 45 {unit}対応" for unit in "本件回個つ"},
}
# 通すもの（#2183）
FINE = {
    "計画ファイルの名前": "`docs/plans/issue-2178.md` を見る",
    "このリポジトリの URL の中の issue-N": "https://github.com/hdknr/claude-code-setup/blob/main/docs/plans/issue-2178.md を見る",
    "このリポジトリの URL の中のブランチ": "https://github.com/hdknr/claude-code-setup/tree/issue/2183-loop-doctor-check",
    "このリポジトリの URL の直後の数": "https://github.com/hdknr/claude-code-setup/pull/2182 12 月",
    "数量（件以上）": "PR 12 件以上",
    "数量（件分）": "Issue 3 件分",
    "数量（本中）": "PR 30 本中 4 本",
    "数量（幅）": "PR 10〜12 本",
    "数量（つ）": "課題 3 つ",
    "ファイル名の並び": "plugin.json/marketplace.json の版",
    "ファイル名の並び（3 つ）": "SKILL.md/README.md/plugin.json",
    "ファイルの行": "scripts/loop-doctor.py:123 と loop-doctor.py:45",
    "助詞の並び": "は/が/を の違い",
    "散文の並び（ひらがな）": "常に/ときどき/しない",
    "散文の並び（助詞の後の漢字）": "一覧で/編集/削除を行う",
    "散文の並び（または）": "または/クリック/選択",
    "このリポジトリの URL（コロンの直後）": "元の周：https://github.com/hdknr/claude-code-setup/blob/main/docs/plans/issue-2178.md",
    "このリポジトリの番号（コロンの直後）": "参照：hdknr/claude-code-setup#2178",
    "このリポジトリの API のパス": "gh api repos/hdknr/claude-code-setup/pulls/2182",
    "数量（個）": "PR 3 個",
    "数量（つまで）": "Issue 番号は 1 つまで",
    "数量（割合）": "PR 50%",
    "ファイル名の並び（コロンの隣）": "版：plugin.json/marketplace.json：違う",
    "ファイルの行（ほかの拡張子）": "App.vue:12 と main.tf:30",
    "項目の名前と数": "ci.wall：61 分",
    **{f"散文の並び（{text}）": text for text in ("あるいは/クリック/選択", "ボタンを/クリック/選択する", "フォルダの/作成/削除を行う")},
    "このリポジトリの scp の形": "clone は github.com:hdknr/claude-code-setup",
    "このリポジトリの URL（スキーム無し）": "//github.com/hdknr/claude-code-setup/issues/1",
    "公開サイトの URL の中の issue-N": "https://hdknr.github.io/claude-code-setup/plans/issue-2178/",
    "このリポジトリの URL の印の中の issue-N": "https://github.com/hdknr/claude-code-setup/blob/main/x.md?plain=1#issue-45",
    "項目の名前と日付": "since:2026/12/01 から",
    "名前と行番号": "logger.info:42 で落ちる",
    "数量（程度など）": "Issue 3 件程度と PR 5 本未満と PR 4 本前後",
    "数量（回中）": "課題 45 回中 3 回",
    "文の終わりの !（全角）": "効果は！3 段になった",
    "手元のサーバ": "localhost:8000/x と 127.0.0.1:8000",
    "文の終わりの !": "完了！12 番目を出す",
    "英字の後の文の終わりの !": "OK！12 月に出す",
    "時刻の並び": "12:30/13:00",
    # #2183 の W2・W4・W7 のうち、通すもの
    **{text: text for text in ("tokens:12000/周", "size:4096/", "結果は ！3 倍", "（！2 回目）", "row.co:120")},
    "2 段で、語でもある末尾": "example.io:8443",
    # docstring の「守らない」に挙げた、通る形
    **{text: text for text in ("資料、/顧客/見積", "→/顧客/見積", "[/顧客/見積]", "【/顧客/見積】", "“/顧客/見積”", "**/顧客/見積**", "資料は/顧客/見積", "記録/@acme/app",
                               "gitserver:8080", "gitserver:443/x", "gitserver:8080/顧客", "db:5432/1x", "gitserver:grp/proj")},
    **{f"数量（{word}）": f"PR 3 件{word}修正" for word in ("以上", "以下", "以内", "未満", "前後", "程度")},
    **{f"数量（{unit}・幅）": f"PR 10〜12 {unit}" for unit in "本件回個"},
    **{f"数量（別に続く {unit}）": f"Issue 45 3 {unit}ある" for unit in "本件回"},
    **{f"数量（幅の {mark}）": f"PR 10{mark}12 個" for mark in "~–-"},
    **{f"数量（分の後の {after}）": f"PR 3 件分{after}" for after in ("の", "を", "は", "が", "に", "で", "、", "。", ")", " と", "3", "")},
    **{f"数量（つの後の {after}）": f"課題 3 つ{after}" for after in ("の", "を", "は", "が", "に", "で", "、", "。", ")", " と", "")},
}


def key(rows):
    return {(r["item"], r["kind"], r["version"]): (r["verdict"], None if r["value"] is None else round(r["value"], 2), r["n"])
            for r in rows}


def observe(module, tmp: Path, projects: Path) -> dict:
    """本体に試料を当てた結果。変異はこれが変わるかで見る。"""
    seen = {}
    work = Path(tempfile.mkdtemp(dir=tmp))
    report = work / "report.json"
    with fake_gh(module, FakeGh()) as fake:
        seen["measure"], seen["text"] = run(module, "--projects", projects, "measure", "--since", SINCE, "--until", UNTIL, "--report", report)
        seen["text"] = seen["text"].replace(str(work), "")
        data = json.loads(report.read_text(encoding="utf-8"))
        seen["rows"] = key(data["rows"])
        seen["drafts"] = [run(module, "draft", report, i, "--out", work / f"{i}.md")[0] for i in range(len(data["rows"]))]
        seen["calls"] = sorted({tuple(c[1:3]) if c[1] != "api" else ("api",) for c in fake.calls})
        try:
            module.gh("issue", "create", "--title", "x")
            seen["create"] = "通った"
        except module.GhFailed:
            seen["create"] = "断った"
    seen["halted"] = module.halted({"reset": 1, "shown_reset": None, "resumer_ts": None, "replies": [(2, False)], "later": False, "fate": "自動継続"}, module.tools()[2])
    draft = work / "draft.md"
    empty = work / "empty"
    empty.mkdir()
    for name, body in {"良い下書き": "", **BAD, **ASK, **FINE, "止めるものと確かめるもの": "//TODO/fix と #45"}.items():
        draft.write_text(GOOD + body, encoding="utf-8")
        seen[f"check:{name}"], seen[f"said:{name}"] = run(module, "--projects", projects, "check", draft)
    draft.write_text(GOOD, encoding="utf-8")
    seen["check:名前が無い"] = run(module, "--projects", empty, "check", draft)[0]
    marked = {"number": 7, "title": "前の", "state": "OPEN", "body": "x\n<!-- loop-doctor: ci.wall / PR の run -->"}
    closed = {**marked, "number": 9, "state": "CLOSED"}
    group = {**marked, "number": 10, "body": "<!-- loop-doctor: ci.wall / 別の組 -->"}
    other = {"number": 8, "title": "近い", "state": "OPEN", "body": None}
    for name, fake in {"同じ": FakeGh([marked, other]), "近い": FakeGh([other]), "閉じた": FakeGh([closed]), "別の組": FakeGh([group]), "無い": FakeGh(), "失敗": FakeGh(broken=True)}.items():
        with fake_gh(module, fake):
            seen[f"dup:{name}"] = run(module, "duplicates", draft)
    saved, module.measure_ci = module.measure_ci, lambda *_: {}["壊れた"]
    seen["crash"] = run(module, "measure", "ci")
    seen["crash"] = (seen["crash"][0], "計測が落ちた: KeyError" in seen["crash"][1])
    module.measure_ci = saved
    return seen


# 「守る」の行（先頭の語）→ (元の文字列, 変異)
MUTATIONS = {
    "標本が少ない組": ("limit is None or n < MIN_SAMPLES", "limit is None"),
    "「超過」でない行": ('draft_text(chosen) if chosen["verdict"] == OVER else None', "draft_text(chosen)"),
    "標本が全部外れた組": ("{pair: [] for pair in seen}", "{}"),
    "型と版を混ぜて": ("groups[(kind, version)].append(value)", 'groups[(kind, "全部")].append(value)'),
    "1 つの周に 2 つの版": ("return keys.pop() if len(keys) == 1 else MIXED", "return sorted(keys)[0]"),
    "skip の多い run": ('full = [r for r in read if not r["light"]]', "full = [r for r in read if 'wall' in r]"),
    "期間より前に": ("if first[:10] < since or", "if"),
    "台帳の読めない cruise": ('if u["kind"] == SINGLE or ledger:', 'if u["kind"] == SINGLE or ledger or u["stuck"]:'),
    "番号の混ざった": ('        if u["mixed"]:\n', "        if False:\n"),
    "autopilot の起動に": ('r"phase=\\S+ 周=\\d+ 段=(\\w+|-)"', 'r"phase=\\S+ cycle=\\d+ stage=(\\w+)"'),
    "いま走っている起動": ('if r and not r["running"]]', "if r]"),
    "計測が落ちた対象": ("            return unknown(target, f\"計測が落ちた", "            raise\n            return unknown(target, f\"計測が落ちた"),
    "名前の一覧が空": ("    if not names:\n", "    if False:\n"),
    "非公開かもしれない": ("    for name in sorted(names):\n        if re.search", "    for name in []:\n        if re.search"),
    "文の終わりの全角の": ('.replace("\\ue000", "。")', '.replace("\\ue000", "!")'),
    "見分けられない形": ("return 1 if found else 3", "return 1 if found else 0"),
    "絶対パス": ('("絶対パス", re.compile(r"(?<![A-Za-z0-9_./~}])', '("絶対パス", re.compile(r"(?<![\\w./~}])'),
    "このリポジトリと公開サイト": ('rf"(?<!{re.escape(REPO)})#', 'rf"(?<!\\w)#'),
    "数量（": (r"以上|以下", "以下"),
    "上限の後の応答が": ("        return not any(after) and", "        return False and"),
    "セッション ID": ('("セッション ID", re.compile(r"', '("セッション ID", re.compile(r"(?!)'),
    "書きかけの欄": ("for m in BLANK.finditer(text)]", "for m in []]"),
    "同じ項目・同じ組": ("bucket = same if hit and", "bucket = same if"),
    "`gh` は読み取り": ("    if not allowed:\n", "    if False:\n"),
    "リポジトリの名前を": ('return {name: f"repo-{i}" for', "return {name: name for"),
}


LOCATIONS = ("場所", "パス", "保存先", "置き場", "フォルダ", "ディレクトリ")
INNER = ("local", "internal", "intra", "lan", "corp")
WORDY = ("io", "dev", "app", "co", "info", "biz", "cloud", "example", "test")
AMOUNTS = ("以上", "以下", "以内", "未満", "前後", "程度")
AFTER = tuple((c, c) for c in "のをはがにで、。)") + ((r"\s", " と"),)
# 直し → (元の文字列, 戻した形, 扱いが変わる試料)。#2183・#2185
LEAK_MUTATIONS = {
    "このリポジトリの URL の中": ("({NUMBER, NUMBER_PATH}, re.compile(rf\"", "({NUMBER, NUMBER_PATH}, re.compile(rf\"(?!)", "このリポジトリの URL の中の issue-N"),
    "公開サイトの URL の中": ("(?:{re.escape(REPO)}|{re.escape(SITE)})/", "(?:{re.escape(REPO)})/", "公開サイトの URL の中の issue-N"),
    "URL の印": ("~?=&-]*(?:#[A-Za-z][A-Za-z0-9_-]*)?", "~&-]*", "このリポジトリの URL の印の中の issue-N"),
    "番号のページは番号で終える": (r"/(?:(?:issues|pulls?)/\d+", "/(?:(?!)", "このリポジトリの Issue の URL につないだ番号"),
    "このリポジトリに見える名前": ("(?<![A-Za-z0-9_-])(?:{re.escape(REPO)}|", "(?:{re.escape(REPO)}|", "このリポジトリに見える名前"),
    "1 語のホスト": (r"(?!localhost:)[a-z]", "(?!)[a-z]", "ポートつきのホスト（1 語）"),
    "localhost": ("(?!localhost:)", "", "手元のサーバ"),
    "場所の中なら止めない": ("if not any(start <=", "if True or not any(start <=", "計画ファイルの名前"),
    "場所からはみ出した分を見る": ("and not re.search(r\"[A-Za-z0-9/]\", text[end:m.end()])", "", "ファイル名の並びの続き"),
    "はみ出しても、英数字が無ければ止めない": ("r\"[A-Za-z0-9/]\", text[end", "r\".\", text[end", "ファイル名の並び（コロンの隣）"),
    "計画ファイルの名前": (r"docs/plans/issue-\d+\.md(", r"docs/plans/issue-x\.md(", "計画ファイルの名前"),
    "ほかのリポジトリの計画ファイル": (r"(?<![A-Za-z0-9_./~}-])docs/plans", "docs/plans", "ほかのリポジトリの計画ファイル"),
    "ファイル名の並び": ("({URL}, re.compile(rf\"", "({URL}, re.compile(rf\"(?!)", "ファイル名の並び"),
    "ホストの末尾でもある拡張子": ("|toml|csv", "|rs|toml|csv", "ファイル名に見えるホスト"),
    "IP": (r"\d{1,3}(?:\.\d{1,3}){3}:\d+", "(?!)", "ポートつきの IP"),
    "127.0.0.1": (r"(?!127\.0\.0\.1:|0\.0\.0\.0:)", "", "手元のサーバ"),
    "番号の語": ("番号[はがの]?|", "", "番号（番号の語）"),
    "番号の語の助詞": ("番号[はがの]?|", "番号|", "番号（番号は）"),
    "No.": (r"|No\.?|", "|", "番号（No.）"),
    "pulls": ("pulls?|merge", "pull|merge", "番号のパス（pulls）"),
    "日本語の段のパス": ("(JAPANESE, re.compile(rf\"{OPEN}", "(JAPANESE, re.compile(rf\"(?!){OPEN}", "資料 /顧客/佐藤はなこ"),
    "日本語の段のパスの前の括弧": ("(?<![^\\s「『", "(?<![^\\s『", "絶対パス（鉤括弧の中の日本語の段）"),
    "頭の段に日本語の無いパス": ("|{PLACE}は){FOREIGN}", "|{PLACE}は)(?!){FOREIGN}", "絶対パス（/@acme/clientx/app）"),
    "頭の段に日本語の無いパス（場所の語の直後）": ("(?:{OPEN}|{PLACE}は){FOREIGN}", "(?:{OPEN}){FOREIGN}", "絶対パス（場所は/@acme/clientx/app）"),
    "頭の段に日本語があれば止めない": ("/`ぁ-んァ-ヶー一-龥々〇]+/", "/`]+/", "資料 /顧客/佐藤はなこ"),
    **{f"頭の段の日本語の字（{c}）": ("龥々〇]", "龥々〇]".replace(c, ""), f"絶対パス（{path}）") for c, path in (("々", "/々/資料"), ("〇", "/〇〇/資料"))},
    "助詞は 3 つだけ": ("{PLACE}[はがを](/", "{PLACE}[はがをの](/", "散文の並び（フォルダの/作成/削除を行う）"),
    **{f"助詞（{word}）": ("{PLACE}[はがを](/", "{PLACE}[" + "はがを".replace(word, "") + "](/", f"場所の語と助詞（{word}）") for word in "はがを"},
    **{f"場所の語（{word}）": ('PLACE = "(?:場所|パス|保存先|置き場|フォルダ|ディレクトリ)"', 'PLACE = "(?:' + "|".join(w for w in LOCATIONS if w != word) + ')"', f"場所の語（{word}）の直後")
       for word in LOCATIONS},
    "ネットワークのパスは `.` があれば止める": (r"[A-Za-z0-9_:-]*\.[A-Za-z0-9_.:-]*/", "(?!)/", "ネットワークのパス（ドメインの名前）"),
    "`.` の無いネットワークのパスは確かめる": ("{NETWORK}[A-Za-z0-9][A-Za-z0-9_.:-]*/", "{NETWORK}(?!)/", "//TODO/fix"),
    "ネットワークのパス（コロンの直後）": ("(?<![A-Za-z0-9/])(?<![A-Za-z0-9+.-]:)//", "(?<![A-Za-z0-9:/])//", "ネットワークのパス（コロンの直後）"),
    "このリポジトリの URL（スキーム無し）": ("//(?!{OURS})\"", "//\"", "このリポジトリの URL（スキーム無し）"),
    **{f"ホストの末尾（{end}）": ('HOST = "com|net|org|jp"', f'HOST = "{"|".join(e for e in ("com", "net", "org", "jp") if e != end)}"', f"ポートつきのホスト（末尾が {end}）")
       for end in ("com", "net", "org", "jp")},
    **{f"内部のホスト（{end}）": (f'INNER = "{"|".join(INNER)}"', f'INNER = "{"|".join(e for e in INNER if e != end)}"', f"内部のホスト（{end}）") for end in INNER},
    **{f"語でもある末尾（{end}）": (f'WORDY = "{"|".join(WORDY)}"', f'WORDY = "{"|".join(e for e in WORDY if e != end)}"', f"語でもある末尾のホスト（{end}）") for end in WORDY},
    "語でもある末尾は 3 段から": (r"\.){{2,}}(?:{WORDY})", r"\.)+(?:{WORDY})", "名前と行番号"),
    "このリポジトリの scp の形": (r"(?!github\.com:{re.escape(REPO)}(?![a-z0-9_.-]))", "", "このリポジトリの scp の形"),
    "ポート": (r":(?:\d{{2,5}}(?!\d)|".replace("{{", "{").replace("}}", "}"), ":(?:", "ポートつきのホスト"),
    "scp の形": (r"|[a-z0-9_.~-]+/[a-z0-9_.-]+)", ")", "scp の形"),
    "日付はポートではない": (r":\d{4,5}/(?=[a-z_])", r":\d{4,5}/", "項目の名前と日付"),
    "1 語のホストのパス": (r":\d{4,5}/(?=[a-z_])", r":\d{4,5}/(?=[a-z])", "registry:5000/_catalog"),
    "ブランチの名前": ("{NOUN}(?:/|[ :-]*", "{NOUN}(?:[ :-]*", "ブランチの名前"),
    "番号の語の前の記号": ("(?:/|[ :-]*(?:{NAMED}", "(?:/| ?(?:{NAMED}", "番号（記号と No.）"),
    "英語の番号の語と括弧は止める": (r"|{ENGLISH} ?\(", r"|(?!){ENGLISH} ?\(", "番号（括弧）"),
    "括弧の中の番号の語": (r"{ENGLISH} ?\( ?(?:{NAMED} ?)?", r"{ENGLISH} ?\( ?", "番号（括弧の中の No.）"),
    "日本語の番号の語と括弧は確かめる": (r"|{NATIVE} ?\(", r"|(?!){NATIVE} ?\(", "課題（45）"),
    "括弧の中の番号の語（日本語）": (r"{NATIVE} ?\( ?(?:{NAMED} ?)?", r"{NATIVE} ?\( ?", "番号（課題と No.）"),
    **{f"日本語の番号の語（{word}）": ('r"(?:プルリク(?:エスト)?|課題|チケット)"', f'r"(?:{rest})"', sample) for word, rest, sample in (
        ("プルリクエスト", "プルリク|課題|チケット", "番号（プルリクエストと括弧）"), ("課題", "プルリク(?:エスト)?|チケット", "課題（45）"),
        ("チケット", "プルリク(?:エスト)?|課題", "番号（チケットと括弧）"))},
    "! と数字": ('re.compile(r"![1-9]', 're.compile(r"(?!)![1-9]', "番号（!）"),
    "番号の語の後の全角の !": (r're.sub(rf"({NOUN} ?)\ue000(?=\d)", r"\1!", text, flags=re.I)', "text", "MR ！45"),
    "全角の語は、正規化してから見る": ('unicodedata.normalize("NFKC", text.replace("！", "\\ue000"))', 'text.replace("！", "\\ue000")', "番号（全角の語の後の全角の !）"),
    "文の終わりの全角の !": ('.replace("\\ue000", "。")', '.replace("\\ue000", "!")', "文の終わりの !（全角）"),
    "数える字が続けば止めない": ("{NUMBERED}{UNCOUNTED}", "{NUMBERED}", "Issue 3 件分だけ"),
    "数える字が無ければ止める": ("{NUMBERED}{UNCOUNTED}", "(?!){NUMBERED}", "番号（数えない語が続く）"),
    "止めない幅": (r'UNCOUNTED = r"(?![\d ]*(?:[~〜–-]\d+)?', r'UNCOUNTED = r"(?![\d ]*', "数量（幅）"),
    **{f"止めない数える字（{unit}）": ("*[本件回個つ%])", "*[" + "本件回個つ%".replace(unit, "") + "])", "数量（割合）" if unit == "%" else f"数える字（{unit}）に語が続く") for unit in "本件回個つ%"},
    "割合": ("(?![一-龥])|%)|", "(?![一-龥]))|", "数量（割合）"),
    "数量は確かめない": ("{NUMBERED}{COUNTED}", "{NUMBERED}", "数量（件以上）"),
    **{f"数量の語（{word}）": ("以上|以下|以内|未満|前後|程度|", "|".join(w for w in AMOUNTS if w != word) + "|", f"数量（{word}）") for word in AMOUNTS},
    **{f"数える字（{unit}）": (r"*(?:[本件回個](?:以", "*(?:[" + "本件回個".replace(unit, "") + "](?:以", f"数量（{unit}・幅）") for unit in "本件回個"},
    **{f"別に続く数える字（{unit}）": (r"(?![\d ]*(?:[本件回](?![一-龥])|%)", r"(?![\d ]*(?:[" + "本件回".replace(unit, "") + r"](?![一-龥])|%)", f"数量（別に続く {unit}）") for unit in "本件回"},
    **{f"幅の印（{mark}）": (r"|\d*(?:[~〜–-]\d+)?", r"|\d*(?:[" + "~〜–-".replace(mark, "") + r"]\d+)?", "数量（幅）" if mark == "〜" else f"数量（幅の {mark}）") for mark in "~〜–-"},
    **{f"分の後（{after}）": (r"[分中](?=[のをはがにで、。)\s\d]|$)", r"[分中](?=[" + r"のをはがにで、。)\s\d".replace(after, "") + "]|$)", f"数量（分の後の {name}）")
       for after, name in AFTER + ((r"\d", "3"),)},
    "分の後（終わり）": (r"で、。)\s\d]|$)", r"で、。)\s\d])", "数量（分の後の ）"),
    "中": ("[分中](?=", "[分](?=", "数量（本中）"),
    "件分かったは確かめる": (r"[分中](?=[のをはがにで、。)\s\d]|$)", "[分中]", "番号（件分かった）"),
    **{f"つの後（{after}）": (r"つ(?=まで|[のをはがにで、。)\s]|$)", r"つ(?=まで|[" + r"のをはがにで、。)\s".replace(after, "") + "]|$)", f"数量（つの後の {name}）") for after, name in AFTER},
    "つの後（終わり）": (r"で、。)\s]|$)", r"で、。)\s])", "数量（つの後の ）"),
    "つまで": ("つ(?=まで|", "つ(?=", "数量（つまで）"),
    "つづきは確かめる": (r"つ(?=まで|[のをはがにで、。)\s]|$)", "つ", "番号（つづき）"),
    "止めるものに収まれば出さない": ("any(s.start() <= start and m.end() <= s.end() for _, s in sure)", "False", None),
    "はみ出すものは出す（後ろ）": ("s.start() <= start and m.end() <= s.end()", "s.start() <= start < s.end()", None),
    "はみ出すものは出す（前）": ("s.start() <= start and m.end() <= s.end()", "m.end() <= s.end()", None),
    "場所の語の後のパスの頭で見る": ("start = m.start(m.lastindex or 0)", "start = m.start()", None),
}


# 止めるものと重なる形 → 確かめるものの件数
OVERLAPS = {
    "Issue 45 と /Users/資料/x": 0, "場所は/Users/someone/x": 0, "//files.example.com/x": 0,
    "場所は/クライアント/資料、課題#45": 1, "/顧客/資料と、Issue 45": 1, "//TODO/fix#45": 1, "場所：/顧客/a@b.co": 1, "/顧客/acme-billing": 1,
    "//acme-billing/x、//TODO/fix": 1, "acme-billing:8080/clientx": 1, "資料 /顧客a@b.co/山田/見積": 1, "https://a.example.com/:/顧客/見積)の案": 1,
}
# `check` の出力の全部。(下書き, 終了コード, 止めるもの, 確かめるもの)。GOOD の後は 6 行目から始まる
BARE = "裸の番号（このリポジトリなら URL で書く）"
LONG = "長い行" * 40 + " と !7"
LISTED = (
    (GOOD + f"!1 と課題（2）\n//TODO/fix と db.local:5432\n#45 と Issue 46\n//TODO/fix\n{LONG}\n", 1, [f"{BARE}: #45", f"{BARE}: Issue 46"],
     ["ネットワークのパス: //TODO/fix（7 行目: //TODO/fix と db.local:5432）", "ネットワークのパス: //TODO/fix（9 行目: //TODO/fix）", "ほかのホスト: db.local:5432（7 行目: //TODO/fix と db.local:5432）",
      f"{BARE}: 課題(2)（6 行目: !1 と課題（2））", f"{BARE}: !1（6 行目: !1 と課題（2））", f"{BARE}: !7（10 行目: {LONG}）"]),
    (GOOD + "{{番号は !1 を書く}}\n", 1, ["書きかけの欄: {{番号は !1 を書く}}"], [f"{BARE}: !1（6 行目: {{{{番号は !1 を書く}}}}）"]),
    (GOOD + "!1 と {{原因}}\n", 1, ["書きかけの欄: {{原因}}"], [f"{BARE}: !1（6 行目: !1 と {{{{原因}}}}）"]),
    ("題が無い !1\n", 1, ["1 行目の題（`# `）か、項目の印が無い"], [f"{BARE}: !1（1 行目: 題が無い !1）"]),
    (GOOD + "!1\n", 3, [], [f"{BARE}: !1（6 行目: !1）"]),
)
LISTED_MUTATIONS = {
    "確かめるものを 1 件で打ち切る": ("for line in unsure:", "for line in unsure[:1]:"),
    "止めるものを 1 件で打ち切る": ("for line in found:", "for line in found[:1]:"),
    "行の中身が 1 行目": ("{lines[number].strip()}", "{lines[0].strip()}"),
    "行の中身が空": ("{lines[number].strip()}", ""),
    "行番号が定数": ("{number + 1} 行目", "6 行目"),
    "行の中身を切る": ("{lines[number].strip()}", "{lines[number].strip()[:60]}"),
    "同じ当たりを 1 回だけ出す": ("    return found, unsure\n", "    return found, list({u.split('（')[0]: u for u in unsure}.values())\n"),
    "書きかけの欄だけなら確かめるで終わる": ("return 1 if found else 3", "return 1 if any('書きかけ' not in f for f in found) else 3"),
    "題が無いだけなら確かめるで終わる": ("return 1 if found else 3", "return 1 if any('1 行目の題' not in f for f in found) else 3"),
}
# SKILL.md の手順 → 欠けてはならない文
SKILL_RULES = (("## 3. ", "**自分の判断だけで登録しない**"), ("## 4. ", "検査が 3 だったなら、挙がった一覧を**省かずに全部**見せ"), ("## 4. ", "一覧があるなら、残してよいかも同じ質問で訊く"))
HALT_MUTATIONS = {
    "API エラーだけなら停止": ("return not any(after) and", "return False and", "通知の後が API エラーだけ"),
    "窓を閉じた後の応答": (' and not stop["later"]', "", "API エラーの後、遅れた自動継続で続いた"),
    "人間が動かした時刻から見る": ('(limits.reset_of(stop), stop["resumer_ts"])', "(limits.reset_of(stop),)", "解ける前に人間が動かし、API エラーだけ"),
    "早いほうの時刻から見る": ("min(starts)", "max(starts)", "解ける前に人間が動かし、API エラーだけ"),
    "解ける前の応答を見ない": (" and at >= min(starts)", "", "解ける前の通知に応答し、解けた後は API エラーだけ"),
}
# `count-usage-limit-resumes.py` の側
REPLY_MUTATIONS = {
    "API エラーの印": ('rec.get("isApiErrorMessage") or ', "", "印だけの API エラー"),
    "同じ上限に当たった": ("elif is_limit:", "elif False:", "解ける前に人間が動かし、同じ上限に当たった"),
    "合成の応答は API エラーではない": ('not (rec.get("isApi', '(rec.get("message") or {}).get("model") != "<synthetic>" and not (rec.get("isApi', "API エラーでない合成の応答がある"),
    "窓を閉じた後の API エラーは数えない": ("elif real and last is not None", "elif last is not None", "遅れた自動継続の後も API エラーだけ"),
    "窓を閉じた後の応答は、直前の停止のもの": ("last = stop\n", "last = last or stop\n", "次の上限の後に、遅れた自動継続で続いた"),
    "窓を閉じた後": ('last["later"] = True', "pass", "API エラーの後、遅れた自動継続で続いた"),
}


def main() -> int:
    with tempfile.TemporaryDirectory() as raw:
        tmp = Path(raw).resolve()
        projects, repo = build(tmp)
        assert_not_real_home(projects)
        module = load()
        seen = observe(module, tmp, projects)
        rows = seen["rows"]
        source_text = SCRIPT.read_text(encoding="utf-8")

        print("計測と判定")
        check("版 3 の単独の周は、人間待ちを除いた 200 分で超過", rows[("cruise.minutes", "単独の周", "3")] == ("超過", 200.0, 5))
        check("版 2 の単独の周は異常なし（期間より前から続く周を入れない）", rows[("cruise.minutes", "単独の周", "2")] == ("異常なし", 10.0, 5))
        check("版の混ざった周は「混在」の組で、標本が少なく判定できない", rows[("cruise.minutes", "単独の周", "混在")] == ("判定できない", 10.0, 1))
        check("cruise は済んだ Issue 1 件あたり（台帳の無い周を入れない）", rows[("cruise.minutes", "cruise", "3")] == ("超過", 100.0, 5))
        check("番号の混ざったセッションに出る周は、時間に入れず件数を注に出す", "番号の混ざったセッションを持つ周 1 件" in seen["text"])
        check("台帳の読めない cruise の件数を注に出す", "台帳が読めない cruise 1 件" in seen["text"])
        check("停止は、上限で止まったままの周と台帳の await（台帳の無い周を分母に入れない）",
              rows[("cruise.stops", "cruise", "3")] == ("超過", 40.0, 5))
        check("ガードの拒否は 100 リクエストあたり", rows[("cruise.denials", "単独の周", "3")] == ("超過", 100.0, 6))
        check("加重トークンは出力 × 5", rows[("cruise.tokens", "単独の周", "3")][1] == 0.5)
        check("autopilot は段と版の組（上限と途中で切れた起動・期間の外を時間に入れない）",
              rows[("autopilot.minutes", "planner", "0.180")] == ("超過", 30.0, 5))
        check("autopilot のトークンは modelUsage の加重", rows[("autopilot.tokens", "planner", "0.180")] == ("超過", 1.0, 5))
        check("autopilot の拒否", rows[("autopilot.denials", "planner", "0.180")] == ("超過", 20, 5))
        check("段は始めの行から取る（終わりの行の次の段を付けない）", {k[1] for k in rows if k[0] == "autopilot.minutes"} == {"planner", "commit", "fix1"})
        check("いま走っている起動を外して注に出す", "いま走っている起動 1 件" in seen["text"])
        check("上限で終わった起動は停止に数えない（9 回のうち 1 回）", rows[("autopilot.stops", "全段", "0.180")] == ("超過", 11.11, 9))
        check("標本が残らなかった段も、標本 0 の行で出す", rows[("autopilot.minutes", "fix1", "0.180")] == ("判定できない", None, 0))
        check("判定役の時間を役ごとに出す", rows[("autopilot.judges", "formal-checker", "0.180")] == ("判定できない", 40.0, 1))
        judges = rows.get(("autopilot.judges", "red-team", "0.180"))
        check("標本が全部外れた判定役の組も、標本 0 の行で出す", judges == ("判定できない", None, 0))
        lines = [t for t in seen["text"].splitlines() if "途中で切れた起動の判定役" in t]
        check("外した判定役の件数を、判定役の行の注にだけ出す",
              len(lines) == 1 and "判定役の起動 1 回" in lines[0] and "途中で切れた起動の判定役 3 件" in lines[0] and "記録の読めない判定役 2 件" in lines[0]
              and "役の読めないサブエージェント 3 件" in lines[0])
        check("CI の壁時計（skip の多い run を除く）", rows[("ci.wall", "PR の run", "–")] == ("超過", 61.0, 15))
        check("伸びは後半 ÷ 前半", rows[("ci.trend", "PR の run", "–")] == ("超過", 1.98, 5))
        check("律速のジョブを名指しする", rows[("ci.slowest-job", "heavy", "–")] == ("超過", 60.0, 15))
        check("失敗と再実行は取り消しを除いた 22 本から数える", rows[("ci.failures", "PR の run", "–")][1:] == (4.55, 22)
              and rows[("ci.reruns", "PR の run", "–")][1:] == (4.55, 22))
        check("超過があれば終了コード 1", seen["measure"] == 1)
        check("表に期間・値・標本の数が出る", f"{SINCE} 〜 {UNTIL}" in seen["text"] and "| 超過 | 61.00 分 | 10 | 15 |" in seen["text"])
        check("報告の表にリポジトリの名前を出さない", "repo-1" in seen["text"] and "Acme" not in seen["text"])

        print("材料が無いとき")
        with fake_gh(module, FakeGh(broken=True)):
            code, text = run(module, "--projects", tmp / "none", "measure", "--since", SINCE, "--until", UNTIL)
        check("記録も GitHub も読めなければ、全部「判定できない」で 3", code == 3 and "異常なし" not in text and "超過" not in text
              and all(spec["name"] in text for spec in module.THRESHOLDS.values()))
        code, text = seen["crash"]
        check("計測が例外で落ちた対象は「判定できない」で 3", code == 3 and text)
        lone = tmp / "lone"
        now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
        for i in range(5):
            cycle(lone, "-x", f"n{i}", repo, 500 + i, "dev-loop", ["3.1.0"], day=(now - dt.timedelta(hours=10)).isoformat(), minutes=60)
        code, text = run(module, "--projects", lone, "measure", "cruise")
        check("まだ続くかもしれない周を標本に入れず、件数を注に出す", code == 3 and "24 時間以内に動いた周 5 件" in text)
        units = [{"kind": "cruise", "version": "3", "cwd": None, "stuck": i < 5, "active": False, "mixed": False, "issue": i,
                  "minutes": 1, "tokens": 0, "requests": 0, "refused": 0} for i in range(100)]
        check("台帳の無い cruise 100 周（停止 5）を、停止 100% と出さない・要求 0 件の周のトークンを異常なしと出さない",
              {r["verdict"] for r in module.cruise_rows(units, SINCE, UNTIL)} == {"判定できない"})
        alone = [{**u, "kind": "単独の周", "stuck": False} for u in units[:5]]
        got = module.cruise_rows(alone + units, SINCE, UNTIL)
        check("要求 0 件の周のトークンを 0 と数えない", key(got)[("cruise.tokens", "単独の周", "3")] == ("判定できない", None, 0))
        check("標本が全部外れた型の行を、標本 0 の「判定できない」で出す",
              key(got)[("cruise.minutes", "cruise", "3")] == ("判定できない", None, 0) and key(got)[("cruise.minutes", "単独の周", "3")][0] == "異常なし")
        half = tmp / "half"
        launch(half, 1, old=False)
        path = next(half.glob("*.out"))
        weights = module.tools()[0].WEIGHTS
        whole = module.read_launch(path, weights)
        path.write_text(path.read_text(encoding="utf-8") + '\n{"type": "assistant"}\n', encoding="utf-8")
        check("途中のターンの結果の後に続きがある起動は、いま走っている", (whole["running"], module.read_launch(path, weights)["running"]) == (False, True))
        path.write_text(json.dumps({"type": "result", "duration_ms": 1, "modelUsage": {}}), encoding="utf-8")
        check("使用量の無い起動のトークンを 0 と数えない", module.read_launch(path, weights)["tokens"] is None)
        pair = tmp / "pair"
        cycle(pair, "-x", "p1", repo, 901, "dev-loop", ["3.1.0"], day="2026-12-05", stuck=True)
        cycle(pair, "-x", "p2", repo, 901, "dev-loop", ["3.1.0"], day="2026-12-06")
        check("停止は最後のセッションで決める", [u["stuck"] for u in module.scan_shard(str(pair), ["-x"], SINCE, UNTIL)] == [False])
        check("区切りの無い名前を、区切りつきの書き方でも止める",
              all(module.leaks(t, {"acmebilling"})[0] for t in ("Acme Billing の周", "acme-billing", "acme_billing")))
        parked = tmp / "parked"
        (parked / ".git").mkdir(parents=True)
        (parked / ".claude" / "plans").mkdir(parents=True)
        for i in range(5):
            (parked / ".claude" / "plans" / f"cruise-issue-{i}.json").write_text(json.dumps(
                {"issues": [{"state": "merged"}, {"state": "impl"}] if i else [{"state": "dropped"}]}), encoding="utf-8")
        units = [{**units[i], "cwd": str(parked), "stuck": False} for i in range(5)]
        got = {r["item"]: r for r in module.cruise_rows(units, SINCE, UNTIL)}
        check("進行中の行を残して放置された cruise は停止に数える", (got["cruise.stops"]["value"], got["cruise.stops"]["n"]) == (80, 5))
        check("進行中・済んだ件数 0 の cruise を外したことを注に出す",
              "進行中の行が残る cruise 4 件" in got["cruise.minutes"]["note"] and "済んだ件数が 0 の cruise 1 件" in got["cruise.minutes"]["note"])
        odd = [{"conclusion": c, "attempt": 1} for c in ["success"] * 5 + ["timed_out"] * 4 + ["startup_failure", "cancelled", None]]
        got = {r["item"]: r for r in module.ci_rows(odd, [], SINCE, UNTIL)}["ci.failures"]
        check("時間切れと起動の失敗も失敗に数え、取り消しと未完了は数えない", (got["value"], got["n"]) == (50, 10))
        only = tmp / "only"
        cycle(only, "-x", "mixed", repo, 800, "dev-loop", ["3.1.0"], also=801)
        text = run(module, "--projects", only, "measure", "cruise", "--since", SINCE, "--until", UNTIL)[1]
        check("周が 1 つもできない混在のセッションも注に出す", "番号の混ざったセッション 1 件" in text)
        for name, minutes, expected in (("続いた", 400, False), ("続かない", None, True)):
            woke = tmp / f"woke-{name}"
            cycle(woke, "-x", "w", repo, 900, "dev-loop", ["3.1.0"], stuck=True, wake=minutes)
            found = module.scan_shard(str(woke), ["-x"], SINCE, UNTIL)
            check(f"上限が解けた後に応答が{name}周の停止", [u["stuck"] for u in found] == [expected])
        def answer(kind: str) -> dict:
            """上限の後に来る記録 1 つ。"""
            text = lambda model, body, **more: {"type": "assistant", **more, "message": {"id": kind, "model": model, "content": [{"type": "text", "text": body}]}}  # noqa: E731
            again = dt.datetime.fromisoformat("2026-12-05").replace(tzinfo=dt.timezone.utc) + dt.timedelta(minutes=620)
            later = again + dt.timedelta(minutes=300)
            return {"次の上限": text("<synthetic>", "limit", isApiErrorMessage=True, error="rate_limit", quotaLimits={"resetsAt": later.timestamp()}),
                    "通知": {"type": "user", "message": {"role": "user", "content": "<task-notification>x</task-notification>"}},
                    "人間": {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "続けて"}},
                    "自動継続": {"type": "user", "origin": {"kind": "auto-continuation"}, "message": {"role": "user", "content": "続けて"}},
                    "エラー": text("<synthetic>", "Failed to authenticate", isApiErrorMessage=True, error="authentication_failed"),
                    "エラー（印だけ）": text("<synthetic>", "API Error", isApiErrorMessage=True),
                    "合成": text("<synthetic>", "No response requested."),
                    "上限": text("<synthetic>", "limit", isApiErrorMessage=True, error="rate_limit", quotaLimits={"resetsAt": again.timestamp()}),
                    "応答": text("x", "ok")}[kind]

        # 上限は 560 分に来て、620 分に解ける
        tails = {
            "通知の後が API エラーだけ": ([(700, "通知"), (701, "エラー")], True),
            "人間の入力の後が API エラーだけ": ([(700, "人間"), (701, "エラー")], True),
            "自動継続の後が API エラーだけ": ([(700, "自動継続"), (701, "エラー")], True),
            "印だけの API エラー": ([(700, "通知"), (701, "エラー（印だけ）")], True),
            "API エラーの後に本物の応答がある": ([(700, "通知"), (701, "エラー"), (702, "応答")], False),
            "API エラーでない合成の応答がある": ([(700, "人間"), (701, "合成")], False),
            "解ける前に人間が動かし、本物の応答がある": ([(600, "人間"), (601, "応答")], False),
            "解ける前に人間が動かし、API エラーだけ": ([(600, "人間"), (601, "エラー")], True),
            "解ける前に人間が動かし、同じ上限に当たった": ([(600, "人間"), (601, "上限")], True),
            "解ける前の通知に応答し、解けた後は API エラーだけ": ([(600, "通知"), (601, "応答"), (700, "通知"), (701, "エラー")], True),
            "API エラーの後、遅れた自動継続で続いた": ([(625, "通知"), (626, "エラー"), (760, "自動継続"), (761, "応答")], False),
            "遅れた自動継続の後も API エラーだけ": ([(625, "通知"), (626, "エラー"), (760, "自動継続"), (761, "エラー")], True),
            "遅れた自動継続で続いた後、別の上限の後が API エラーだけ": (
                [(625, "通知"), (626, "エラー"), (760, "自動継続"), (761, "応答"), (800, "次の上限"), (930, "通知"), (931, "エラー")], True),
            "次の上限の後に、遅れた自動継続で続いた": (
                [(700, "人間"), (701, "応答"), (800, "次の上限"), (930, "通知"), (931, "エラー"), (1060, "自動継続"), (1061, "応答")], False),
        }

        def halts(module, place: str) -> dict:
            out = {}
            for i, (name, (tail, _)) in enumerate(tails.items()):
                woke = tmp / f"{place}-{i}"
                cycle(woke, "-x", "w", repo, 900, "dev-loop", ["3.1.0"], stuck=True)
                with (woke / "-x" / "w.jsonl").open("a", encoding="utf-8") as handle:
                    for n, (at, kind) in enumerate(tail):
                        handle.write(json.dumps({**answer(kind), "uuid": f"e-{n}", "timestamp": stamp("2026-12-05", at), "cwd": str(repo)}) + "\n")
                out[name] = [u["stuck"] for u in module.scan_shard(str(woke), ["-x"], SINCE, UNTIL)]
            return out

        stops = halts(module, "stop")
        for name, (_, expected) in tails.items():
            check(f"上限: {name}周の停止は {expected}", stops[name] == [expected])
        for i, (name, (old, new, broken)) in enumerate(HALT_MUTATIONS.items()):
            if source_text.count(old) != 1:
                check(f"直しを戻す先が 1 箇所: {name}", False)
                continue
            check(f"直しを戻すと赤になる: {name}", halts(load(source_text.replace(old, new)), f"mutated-{i}")[broken] != stops[broken])
        source = SCRIPT.with_name("count-usage-limit-resumes.py")
        limits_text = source.read_text(encoding="utf-8")
        for i, (name, (old, new, broken)) in enumerate(REPLY_MUTATIONS.items()):
            if limits_text.count(old) != 1:
                check(f"直しを戻す先が 1 箇所: {name}", False)
                continue
            mutated = tmp / f"limits-{i}.py"
            mutated.write_text(limits_text.replace(old, new), encoding="utf-8")
            broken_module = load()
            real_tools = broken_module.tools
            broken_module.tools = lambda: (*real_tools()[:2], broken_module._load("ld_limits_mutated", mutated))  # noqa: B023
            check(f"直しを戻すと赤になる: {name}", halts(broken_module, f"reply-{i}")[broken] != stops[broken])
        stale = tmp / "stale.json"
        stale.write_text("{}", encoding="utf-8")
        module.render, saved = (lambda *_: {}["壊れた"]), module.render
        check("予期しない例外は 2 で、前の報告を残さない",
              run(module, "--projects", tmp / "none", "measure", "cruise", "--report", stale)[0] == 2 and not stale.exists())
        module.render = saved
        capped = FakeGh()
        capped.limit = module.RUN_LIMIT = 10
        with fake_gh(module, capped):
            got = module.list_runs("2026-11-01", UNTIL)
        module.RUN_LIMIT = 1000
        check("一覧が上限で切れたら、期間を割って全部取る", sorted(r["databaseId"] for r in got) == sorted(r["databaseId"] for r in capped.runs))
        with fake_gh(module, FakeGh()):
            check("期間の外の run を取らない", len(module.list_runs("2026-12-02", "2026-12-02")) == 1)
        for target in module.TARGETS:
            with fake_gh(module, FakeGh()):
                code, text = run(module, "--projects", projects, "measure", target, "--since", SINCE, "--until", UNTIL)
            others = [s["name"] for i, s in module.THRESHOLDS.items() if not i.startswith(target + ".")]
            check(f"{target} だけを測る", code == 1 and not any(f"| {name} |" in text for name in others))
        check("p90 は最大ではない", module.p90(list(range(1, 11))) == 9)
        twin = tmp / "twin"
        for i in range(5):  # 同じ番号の 2 セッションが同じ時間に走った。片方は拒否の記録の複写を持つ
            cycle(twin, "-one", f"t{i}", repo, 600 + i, "dev-loop", ["3.1.0"], minutes=60, refused=1)
            source_file = twin / "-one" / f"t{i}.jsonl"
            (twin / "-one" / f"u{i}.jsonl").write_text(source_file.read_text(encoding="utf-8").replace(f"m-t{i}", f"m-u{i}"), encoding="utf-8")
        cycle(twin, "-two", "z", repo, 700, "dev-loop", ["3.1.0"], minutes=60)
        report = tmp / "twin.json"
        run(module, "--projects", twin, "measure", "cruise", "--since", SINCE, "--until", UNTIL, "--repo", "one", "--report", report)
        found = json.loads(report.read_text(encoding="utf-8"))["local_only"]["sources"]["cruise"]
        check("--repo に合うリポジトリだけを測る", len(found) == 5)
        check("重なったセッションは壁時計で頭打ち・複写された拒否は 1 回", {(u["minutes"] <= 560, u["refused"]) for u in found} == {(True, 1)})
        with fake_gh(module, FakeGh()):
            text = run(module, "measure", "ci", "--since", "20261201", "--until", "20261205")[1]
        check("ハイフンの無い日付もそろえる", "期間: 2026-12-01 〜 2026-12-05" in text)
        check("期間が逆なら 2", run(module, "measure", "ci", "--since", UNTIL, "--until", SINCE)[0] == 2)
        rows_ok = [module.row("ci.wall", "–", "–", v, 5, SINCE, UNTIL) for v in (10, 10.01)]
        check("しきい値ちょうどは異常なし・超えたら超過", [r["verdict"] for r in rows_ok] == ["異常なし", "超過"])
        check("標本 4 は判定できない・5 は判定する", [module.verdict(99, n, 10) for n in (4, 5)] == ["判定できない", "超過"])
        module.measure_ci, saved = (lambda a, b: ([module.row("ci.wall", "–", "–", 1, 9, a, b)], [])), module.measure_ci
        check("全部「異常なし」なら 0", run(module, "measure", "ci")[0] == 0)
        module.measure_ci = saved

        print("しきい値")
        check("どの項目にも、名前・単位・しきい値・根拠・検索語がある",
              all(all(s.get(k) for k in ("name", "unit", "limit", "basis", "search")) for s in module.THRESHOLDS.values()))
        check("測った項目が全部 THRESHOLDS にある", {i for i, _, _ in rows} == set(module.THRESHOLDS))
        skill = SKILL.read_text(encoding="utf-8")
        check("SKILL.md はしきい値を書かずに指す", "THRESHOLDS" in skill and not re.search(r"しきい値[^。\n]*\d+ ?(分|%|倍|回)", skill))

        print("下書き")
        report = tmp / "r.json"
        with fake_gh(module, FakeGh()):
            run(module, "--projects", projects, "measure", "--since", SINCE, "--until", UNTIL, "--report", report)
        data = json.loads(report.read_text(encoding="utf-8"))["rows"]
        check("超過の行だけ下書きを書き、ほかは 3", seen["drafts"] == [0 if r["verdict"] == "超過" else 3 for r in data] and 3 in seen["drafts"])
        refused = next(i for i, r in enumerate(data) if r["verdict"] != "超過")
        run(module, "draft", report, refused, "--out", tmp / "no.md")
        check("断ったときはファイルを作らない", not (tmp / "no.md").exists())
        check("無い番号・負の番号は 2", [run(module, "draft", report, *n)[0] for n in ([999, "--out", tmp / "no.md"], ["--out", tmp / "no.md", "--", "-1"])] == [2, 2])
        passed, titles = [], []
        for i, r in enumerate(data):
            if r["verdict"] == "超過":
                run(module, "draft", report, i, "--out", tmp / "d.md")
                titles.append((tmp / "d.md").read_text(encoding="utf-8").splitlines()[0])
                body = module.BLANK.sub("測った", (tmp / "d.md").read_text(encoding="utf-8"))
                (tmp / "d.md").write_text(body, encoding="utf-8")
                passed.append(run(module, "--projects", projects, "check", tmp / "d.md")[0])
        check(f"欄を埋めた下書きは検査を通る（{len(passed)} 本）", passed and set(passed) == {0})

        print("情報の検査")
        check("良い下書きは通る", seen["check:良い下書き"] == 0)
        for label, group, code in (("止める", BAD, 1), ("確かめる", ASK, 3), ("通す", FINE, 0)):
            for name in group:
                check(f"{label}: {name}", seen[f"check:{name}"] == code)
        plain = {n: t for n, t in {**BAD, **ASK, **FINE}.items() if n != "書きかけの欄"}
        check("試料の名前が重ならない", len({**BAD, **ASK, **FINE}) == len(BAD) + len(ASK) + len(FINE))
        words = {"acme-billing", "client-co", "zenith-corp", "ledger-core", "hidden-client"}

        def verdict(m, text):
            found, unsure = m.leaks(text, words)
            return "止める" if found else "確かめる" if unsure else "通す"

        expected = {n: "止める" if n in BAD else "確かめる" if n in ASK else "通す" for n in plain}
        check("試料は、それだけを書いても同じ判定", {n: verdict(module, t) for n, t in plain.items()} == expected)
        text = seen["said:db.local:5432"]
        check("確かめるものは、当たったところと行を出す", "**利用者に確かめる**" in text and "ほかのホスト: db.local:5432（6 行目: " in text and "**止める**" not in text)
        text = seen["said:止めるものと確かめるもの"]
        check("止めるものと確かめるものがあれば、1 で両方を出す", seen["check:止めるものと確かめるもの"] == 1 and "#45" in text.split("**利用者に確かめる**")[0] and "//TODO/fix" in text.split("**利用者に確かめる**")[1])
        check("確かめるものを全部出す", len(module.leaks("!1 と課題（2）\n//TODO/fix と db.local:5432", set())[1]) == 4)
        def overlaps(m):
            return {t: len(m.leaks(t, words)[1]) for t in OVERLAPS}

        def listed(m):
            said = []
            for body, *_ in LISTED:
                (tmp / "listed.md").write_text(body, encoding="utf-8")
                code, text = run(m, "--projects", projects, "check", tmp / "listed.md")
                stop, _, ask = text.partition("**利用者に確かめる**")
                said.append((body, code, *([line[2:] for line in part.splitlines() if line.startswith("- ")] for part in (stop, ask))))
            return tuple(said)

        check("止めるものに収まるところだけ、確かめるものに出さない", overlaps(module) == OVERLAPS)
        check("`check` は、止めるものと確かめるものを、行の中身まで全部出す", listed(module) == LISTED)
        for name, (old, new) in LISTED_MUTATIONS.items():
            check(f"出力を壊すと赤になる: {name}", source_text.count(old) == 1 and listed(load(source_text.replace(old, new))) != LISTED)
        for name, (old, new, broken) in LEAK_MUTATIONS.items():
            if source_text.count(old) != 1:
                check(f"直しを戻す先が 1 箇所: {name}", False)
                continue
            mutant = load(source_text.replace(old, new))
            changed = verdict(mutant, plain[broken]) != expected[broken] if broken else overlaps(mutant) != OVERLAPS
            check(f"直しを戻すと赤になる: {name}", changed)
        away = tmp / "away"
        cycle(away, "-x", "a", tmp / "work" / "Client_Co" / SECRET / "secret-client", 1, "dev-loop", ["3.1.0"])
        (away / (re.sub(r"[^A-Za-z0-9]", "-", str(Path.home())) + "-Projects-neworg-secretapp")).mkdir()
        names = module.private_names(away)[0]
        check("上の階層のリポジトリに吸われた場所と、親を推せない記録の部分の名前も照らす", {"secret-client", "neworg", "secretapp"} <= names)
        (tmp / "untitled.md").write_text(GOOD[2:], encoding="utf-8")
        check("題の無い下書きを止める", run(module, "--projects", projects, "check", tmp / "untitled.md")[0] == 1)
        check("照らす名前が無ければ 2", seen["check:名前が無い"] == 2)

        print("重複と登録")
        check("同じ印の開いた Issue があれば番号を出して 3", seen["dup:同じ"][0] == 3 and "#7 OPEN" in seen["dup:同じ"][1])
        check("閉じた同じ印は、再発かを見る印つきで 4", seen["dup:閉じた"][0] == 4 and "#9 CLOSED 前の（同じ項目・同じ組" in seen["dup:閉じた"][1])
        check("同じ項目でも組が違えば 4", seen["dup:別の組"][0] == 4 and "#10" in seen["dup:別の組"][1])
        check("題にシェルが展開する文字を入れない", all("`" not in t and "$" not in t for t in titles))
        check("言葉だけ近ければ 4", seen["dup:近い"][0] == 4 and "#8" in seen["dup:近い"][1])
        check("無ければ 0・確かめられなければ 2", (seen["dup:無い"][0], seen["dup:失敗"][0]) == (0, 2))
        check("計測が呼ぶ gh は読み取りだけ", seen["calls"] == [("api",), ("run", "list")])
        check("Issue を作る呼び出しを断る", seen["create"] == "断った")
        writes = [("api", f"repos/{module.REPO}/actions/runs/1", "-X", "DELETE"), ("api", f"repos/{module.REPO}/issues"), ("issue", "close"), ("run", "rerun")]
        denied = []
        for args in writes:
            with fake_gh(module, FakeGh()) as fake, contextlib.suppress(module.GhFailed):
                module.gh(*args)
            denied.append(not fake.calls)
        check("書き込みになる形をどれも断る", all(denied))
        source = SCRIPT.read_text(encoding="utf-8")
        check("本体が外のコマンドを呼ぶのは gh() の 1 箇所", source.count("subprocess.run(") == 1 and "os.system" not in source and "Popen" not in source)
        ask, create = skill.find("AskUserQuestion"), skill.find("gh issue create --repo")
        listed = skill.find("利用者に確かめる")
        check("SKILL.md は、確かめるものの一覧の扱いを、承認の前に書く", 0 < listed < ask and "**3**: 利用者に確かめる" in skill)
        check("SKILL.md の手順が、一覧を全部見せて訊くまで登録しないと書く", all(rule in skill.partition("\n" + head)[2].partition("\n## ")[0] for head, rule in SKILL_RULES))
        check("SKILL.md は承認を訊いた後にだけ登録する", 0 < ask < create and skill.count("gh issue create --repo") == 1)

        print("本物の入口（子プロセス）")
        proc = subprocess.run([sys.executable, str(SCRIPT), "--projects", str(projects), "measure", "cruise", "--since", SINCE, "--until", UNTIL],
                              capture_output=True, text=True, check=False)
        check("プロセスを分けて走らせても同じ値", proc.returncode == 1 and "| 200.00 分 | 135 | 5 |" in proc.stdout)

        print("変異テスト（壊したのに観測が変わらなければ失格）")
        for name, (old, new) in MUTATIONS.items():
            if source.count(old) != 1:
                check(f"変異を当てる先が 1 箇所: {name}", False)
                continue
            try:
                changed = observe(load(source.replace(old, new)), tmp, projects) != seen
            except Exception as error:  # noqa: BLE001 — 変異で落ちたら、何で落ちたかを出して殺せたと数えない
                print(f"      {type(error).__name__}: {error}")
                changed = False
            check(f"変異を殺せる: {name}", changed)
        promises = [line[2:] for line in source.split("\n守る:\n")[1].split("\n守らない:\n")[0].splitlines() if line.startswith("- ")]
        check("「守る」の行と変異が 1 対 1", len(promises) == len(MUTATIONS) and all(any(p.startswith(m) for m in MUTATIONS) for p in promises))

        try:
            assert_not_real_home(REAL)
        except AssertionError:
            check("実ホームを対象にすると落ちる", True)
        else:
            check("実ホームを対象にすると落ちる", False)
    print()
    if failures:
        print(f"FAILED: {len(failures)} 件")
        print("\n".join(f"  - {f}" for f in failures))
        return 1
    print("loop-doctor のテスト: すべて合格")
    return 0


GUARD = load().tools()[1].GUARD_PREFIX

if __name__ == "__main__":
    raise SystemExit(main())
