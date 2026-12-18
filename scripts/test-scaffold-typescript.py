#!/usr/bin/env python3
"""`scaffold.py` の TypeScript の生成器（#2016）の回帰テスト。

    python3 scripts/test-scaffold-typescript.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/scaffold.py` の `TypeScriptGenerator`）。基盤要件の言語が `TypeScript` の正本を一時ディレクトリに作り、
写した本物の `scaffold.py` を走らせる。正本の試料（中間表現・Q&A 表・基盤要件の表・前提と後の状態・seed・実行ごとに変わる出力・配列・トレース・決定表・性能）は
`scripts/test-scaffold.py` を読み込んで使い（試料の形を写さない）、言語の行だけを `TypeScript` にする。

見るもの:

1. **Node が要らない部分**（CI でも回す）——生成物の名前と中身（`types.ts`・`tests/<機能>.test.mts`・`perf/<機能>.perf.mts`。`types.py`・`test_*.py` を作らない）、
   Issue の本文の走らせ方と実装の口の文言（`node --test`・`export する関数`・`await checkpoint`・`seed(<名前>, 値)`）、名前の決まり（JavaScript の予約語の入口・
   拡張子の無い `impl_module` を止め、Python の予約語の項目と `src/impl.ts` を通す）、`impl_module` を書かない中間表現が `spec_impl.ts` を指すこと、
   言語を Python から TypeScript に替えた v2 で全部の機能が変更になること、`--check` が前の言語（Python）の生成物を前の言語のものと名指すこと、
   `node` の無い `PATH` の `--red-check` が 2 で判定しないこと。
2. **Node で走らせる部分**（`node` が 22.18 以上の 22 系か 23.6 以上のときだけ。無ければ「走らせていない」と言う）——ケースの種類ごと（素のケース・null を許す項目・
   前提と後の状態・seed・`$any` と `$ref`・配列と入れ子・トレース・決定表・性能）に、実装が無ければ「未実装: 」で始まる失敗、
   正しい実装（TypeScript で書いたもの）で緑、1 箇所ずつ壊した実装で名指したケースが赤になること。**判定は `node --test` の TAP の出力から読み、本体の reporter には頼らない**。
   `--red-check` が実装の無い正本で 0（Red の状態は期待どおり）を返すことも見る。
3. **変異テスト**——本体を 1 箇所ずつ壊し、名指した検査が赤になることを確かめる。壊す箇所が本体にちょうど 1 回現れることを先に確かめる。
   Node の要る検査を名指す変異は、`node` が無ければ当てない（そう言う）。

**このテストは実環境を触らない。** 試料はすべて一時ディレクトリに書き、走らせる環境は `test-scaffold.py` の `hermetic_env` を使う。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

REAL_REPO = Path(__file__).resolve().parent.parent
TARGET = "scaffold.py"
sys.dont_write_bytecode = True


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


base = load(REAL_REPO / "scripts" / "test-scaffold.py", "test_scaffold_base")
SCRIPTS = base.SCRIPTS
INFRA_TS = base.INFRA_DECIDED.replace("Python 3.12", "TypeScript 5")
assert INFRA_TS != base.INFRA_DECIDED
TS_EXTRA = {base.INFRA_FILE: INFRA_TS}

failures: list[str] = []


def node_version() -> tuple[int, int] | None:
    found = shutil.which("node")
    if found is None:
        return None
    try:
        out = subprocess.run([found, "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    match = re.match(r"v(\d+)\.(\d+)", out.strip())
    return (int(match.group(1)), int(match.group(2))) if match else None


NODE = node_version()
HAS_NODE = NODE is not None and NODE >= (22, 18) and not (23, 0) <= NODE < (23, 6)


# ---- TypeScript の実装（正しいもの・壊したもの）。型注釈を書く——Node の型の剥がしで走ることも見る
GOOD = '''
export function calc_discount(input: { rank: string; amount: number }) {
  if (input.amount < 0) return { error: "INVALID_AMOUNT" };
  return { discount: 0 };
}

export async function can_cancel(input: { shipped: boolean }) {
  return { ok: !input.shipped };
}
'''
WRONG = GOOD.replace("{ discount: 0 }", "{ discount: 1 }").replace("!input.shipped", "input.shipped")
# 真偽値・文字列を integer の項目に返す（`false == 0`・`"0" == 0`）——値だけ比べると緑になる
WRONG_BOOL = GOOD.replace("{ discount: 0 }", "{ discount: false }")
WRONG_STRING = GOOD.replace("{ discount: 0 }", '{ discount: "0" }')
# 余計な項目を返す
EXTRA_KEY = GOOD.replace("{ discount: 0 }", "{ discount: 0, extra: 1 }")
# 入口の名前を違える（export しない）
NOT_EXPORTED = GOOD.replace("export function calc_discount", "function calc_discount")
for _mutant in (WRONG, WRONG_BOOL, WRONG_STRING, EXTRA_KEY, NOT_EXPORTED):
    assert _mutant != GOOD

NULLABLE = GOOD + '''
export function label_of(input: { note: string | null; kind: string | null }) {
  if (input.note === null) return { label: null, score: null, count: 0 };
  return { label: input.note, score: 1, count: 1 };
}
'''
NULLABLE_BOOL = NULLABLE.replace("score: 1, count: 1", "score: true, count: 1")
NULLABLE_UNDEFINED = NULLABLE.replace("{ label: null, score: null, count: 0 }", "{ label: undefined, score: null, count: 0 }")
assert NULLABLE_BOOL != NULLABLE and NULLABLE_UNDEFINED != NULLABLE

STOCK = '''
const stock = new Map<string, number>();

export function reset_state() {
  stock.clear();
}

export function set_stock(input: { item: string; qty: number }) {
  stock.set(input.item, input.qty);
  return { stock: input.qty };
}

export function get_stock(input: { item: string }) {
  return { stock: stock.get(input.item) ?? 0 };
}
'''
RACY_RESERVE = '''
export async function reserve(input: { item: string; qty: number }, { checkpoint = async (_name: string) => {} } = {}) {
  if (input.qty <= 0) return { error: "INVALID_QTY" };
  await checkpoint("read");
  const have = stock.get(input.item) ?? 0;
  await checkpoint("write");
  if (have < input.qty) return { error: "OUT_OF_STOCK" };
  stock.set(input.item, have - input.qty);
  return { ok: true };
}
'''
# 読むから書くまでを 1 つの排他で守る（陽性対照）——2 つ目の呼び出しは排他を待ち、トレースの 2 段目に来ない
LOCKED_RESERVE = '''
let lock: Promise<void> = Promise.resolve();

export async function reserve(input: { item: string; qty: number }, { checkpoint = async (_name: string) => {} } = {}) {
  if (input.qty <= 0) return { error: "INVALID_QTY" };
  let release = () => {};
  const before = lock;
  lock = new Promise<void>((done) => { release = done; });
  await before;
  try {
    await checkpoint("read");
    const have = stock.get(input.item) ?? 0;
    await checkpoint("write");
    if (have < input.qty) return { error: "OUT_OF_STOCK" };
    stock.set(input.item, have - input.qty);
    return { ok: true };
  } finally {
    release();
  }
}
'''
RACY = GOOD + STOCK + RACY_RESERVE
LOCKED = GOOD + STOCK + LOCKED_RESERVE
SILENT = RACY.replace('  await checkpoint("read");\n', "").replace('  await checkpoint("write");\n', "")
PARTIAL = RACY.replace('  await checkpoint("write");\n', "")
NO_RESET = LOCKED.replace("export function reset_state() {\n  stock.clear();\n}\n", "")
STAGE = GOOD + STOCK
STAGE_NO_STORE = STAGE.replace("  stock.set(input.item, input.qty);\n", "")
for _mutant in (SILENT, PARTIAL, NO_RESET, STAGE_NO_STORE):
    assert _mutant not in (RACY, LOCKED, STAGE)

DOC = GOOD + '''
const customers = new Map<string, object>();
const orders = new Map<string, string>();

export function reset_state() {
  customers.clear();
  orders.clear();
}

export function seed(name: string, values: { id: string }) {
  if (name === "customer") customers.set(values.id, values);
}

export function create_order(input: { order_no: string; customer: string }) {
  if (!customers.has(input.customer)) return { error: "UNKNOWN_CUSTOMER" };
  if (orders.has(input.order_no)) return { error: "DUPLICATE" };
  orders.set(input.order_no, "open");
  return { status: "open" };
}

export function cancel_order(input: { order_no: string }) {
  if (!orders.has(input.order_no)) return { error: "NOT_FOUND" };
  orders.set(input.order_no, "cancelled");
  return { status: "cancelled" };
}

export function get_order(input: { order_no: string }) {
  if (!orders.has(input.order_no)) return { error: "NOT_FOUND" };
  return { status: orders.get(input.order_no) };
}
'''
DOC_NO_SEED = DOC.replace('  if (name === "customer") customers.set(values.id, values);\n', "")
DOC_NO_SEED_FUNCTION = DOC.replace('export function seed(name: string, values: { id: string }) {\n'
                                   '  if (name === "customer") customers.set(values.id, values);\n}\n', "")
for _mutant in (DOC_NO_SEED, DOC_NO_SEED_FUNCTION):
    assert _mutant != DOC

DYN = GOOD + '''
const documents = new Map<string, { urn: string; title: string; version: number }>();
let numbers = 0;

export function reset_state() {
  documents.clear();          // 採番は戻さない（URN は実行ごとに変わる）
}

export function create_document(input: { title: string }) {
  if (!input.title) return { error: "EMPTY_TITLE" };
  numbers += 1;
  documents.set(input.title, { urn: `urn:doc:${numbers}`, title: input.title, version: 1 });
  return { urn: documents.get(input.title)!.urn, version: 1 };
}

export function get_document(input: { title: string }) {
  const found = documents.get(input.title);
  return found ? { ...found } : { error: "NOT_FOUND" };
}
'''
DYN_INT_URN = DYN.replace("urn: `urn:doc:${numbers}`", "urn: numbers as unknown as string")
DYN_FRESH_URN = DYN.replace("return found ? { ...found }", "numbers += 1;\n  return found ? { ...found, urn: `urn:doc:fresh${numbers}` }")
DYN_OTHER_URN = DYN.replace("return found ? { ...found }", 'return found ? { ...found, urn: "urn:doc:other" }')
# 版を整数でない数で返す——JavaScript は 1 と 1.0 を分けないので、integer を見るのは Number.isInteger だけ（`$any` の integer で落ちる）
DYN_FLOAT_VERSION = DYN.replace("return { urn: documents.get(input.title)!.urn, version: 1 };",
                                "return { urn: documents.get(input.title)!.urn, version: 1.5 };")
for _mutant in (DYN_INT_URN, DYN_FRESH_URN, DYN_OTHER_URN, DYN_FLOAT_VERSION):
    assert _mutant != DYN

ARR = GOOD + '''
const notes: { title: string; kind: string; tag: string }[] = [];

export function reset_state() {
  notes.length = 0;
}

export function seed(name: string, values: { title: string; kind: string; tag: string }) {
  if (name === "note") notes.push(values);
}

export function list_notes(input: { origin: string; kinds: string[] }) {
  if (input.origin !== "root") return { error: "UNKNOWN_ORIGIN" };
  const found = notes.filter((note) => input.kinds.includes(note.kind)).sort((a, b) => a.title.localeCompare(b.title));
  const shown = found.slice(0, 3);
  return {
    notes: shown.map((note) => ({ title: note.title, kind: note.kind })),
    tags: [...new Set(shown.map((note) => note.tag))],
    page: { total: found.length, next: found.length > 3 ? found[3].title : null, stamp: String(Date.now()) },
  };
}
'''
ARR_REVERSED_NOTES = ARR.replace("notes: shown.map(", "notes: [...shown].reverse().map(")
ARR_REVERSED_TAGS = ARR.replace("tags: [...new Set(shown.map((note) => note.tag))],", "tags: [...new Set(shown.map((note) => note.tag))].sort().reverse(),")
ARR_FEWER_TAGS = ARR.replace("tags: [...new Set(shown.map((note) => note.tag))],", "tags: [...new Set(shown.map((note) => note.tag))].sort().slice(0, 1),")
ARR_FLOAT_TOTAL = ARR.replace("total: found.length,", "total: found.length + 0.5,")
ARR_EXTRA_KEY = ARR.replace("({ title: note.title, kind: note.kind })", "({ title: note.title, kind: note.kind, size: 1 })")
ARR_DUP_TAGS = ARR.replace("tags: [...new Set(shown.map((note) => note.tag))],", "tags: shown.map((note) => note.tag),")
for _mutant in (ARR_REVERSED_NOTES, ARR_REVERSED_TAGS, ARR_FEWER_TAGS, ARR_FLOAT_TOTAL, ARR_EXTRA_KEY, ARR_DUP_TAGS):
    assert _mutant != ARR

TABLE = '''
export function calc_discount(input: { rank: string; amount: number }) {
  if (input.amount < 0) return { error: "INVALID_AMOUNT" };
  if (input.rank === "gold") return { discount: 500 };
  return { discount: input.amount >= 10000 ? 300 : 0 };
}

export function can_cancel(input: { shipped: boolean }) {
  return { ok: !input.shipped };
}
'''
ONE_OFF = TABLE.replace("input.amount >= 10000", "input.amount > 10000")
assert ONE_OFF != TABLE
# 性能: 1 回の呼び出しが 5 ms を下回らない（上限 1 ms の p50 を必ず超える）。値は正しい
SLOW = GOOD.replace("export function calc_discount(input: { rank: string; amount: number }) {\n",
                    "export function calc_discount(input: { rank: string; amount: number }) {\n"
                    "  const until = Date.now() + 5;\n  while (Date.now() < until) {}\n")
assert SLOW != GOOD


# ---- 足場
def new_repo(work: Path, ir_fn: Callable[[dict], dict] | None = None, extra: dict[str, str] | None = None, **kwargs) -> Path:
    case = base.Case("ts", 0, ir=ir_fn, extra={**TS_EXTRA, **(extra or {})}, **kwargs)
    repo = base.build(work / "repo", case)
    if not (work / "scripts").exists():
        shutil.copytree(SCRIPTS_UNDER_TEST, work / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    return repo


def scaffold(repo: Path, *args: str, env: dict[str, str] | None = None) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-I", str(repo.parent / "scripts" / TARGET), "--repo", str(repo), *args],
                          capture_output=True, text=True, env={**base.hermetic_env(), **(env or {})})
    return proc.returncode, proc.stdout + proc.stderr


def node_run(repo: Path, folder: str = "tests", suffix: str = ".test.mts") -> tuple[set[str], set[str], str]:
    """`node --test`（TAP）で走らせ、（通ったケース、落ちたケース、出力）を返す。本体の reporter は使わない。"""
    files = sorted(str(p.relative_to(repo)) for p in (repo / "scaffold" / folder).glob(f"*{suffix}"))
    proc = subprocess.run([shutil.which("node"), "--test", "--test-concurrency=1", "--test-reporter=tap", *files],
                          capture_output=True, text=True, cwd=repo, timeout=300)
    out = proc.stdout + proc.stderr
    passed = set(re.findall(r"^ok \d+ - (\S+)", out, re.M))
    failed = set(re.findall(r"^not ok \d+ - (\S+)", out, re.M))
    return passed, failed, out


def put_impl(repo: Path, text: str, name: str = "spec_impl.ts") -> None:
    (repo / name).write_text(text, encoding="utf-8")


def ok(problem: str | None, failures_: list[str], name: str) -> None:
    if problem:
        failures_.append(f"{name}: {problem}")


# ---- Node が要らない検査
def c_outputs(work: Path) -> str | None:
    repo = new_repo(work)
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-400:]}"
    out_dir = repo / "scaffold"
    want = {"openapi.json", "types.ts", "tests/f_001.test.mts", "tests/f_002.test.mts"}
    have = {str(p.relative_to(out_dir)) for p in out_dir.rglob("*") if p.is_file()}
    if have != want:
        return f"生成物が違う: {sorted(have)}"
    types = (out_dir / "types.ts").read_text(encoding="utf-8")
    for needle in ("export type CalcDiscountInput = {", '  rank: "silver" | "gold";', "  amount: number;",
                   'export type CalcDiscountError = {\n  error: "INVALID_AMOUNT";\n};', "export type CanCancelOutput = {\n  ok: boolean;\n};"):
        if needle not in types:
            return f"types.ts に {needle!r} が無い"
    test = (out_dir / "tests" / "f_001.test.mts").read_text(encoding="utf-8")
    for needle in ('import { test } from "node:test";', 'const IMPL_MODULE = "spec_impl.ts";', 'const OPERATION = "calc_discount";',
                   'test("F-001-C1", async () => {', 'test("F-001-C2", async () => {', "// @ts-nocheck"):
        if needle not in test:
            return f"f_001.test.mts に {needle!r} が無い"
    return None


def c_body(work: Path) -> str | None:
    repo = new_repo(work, base.staged_ir(trace=True), base.TRACE_FORMAL)
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-400:]}"
    found = base.bodies(repo)
    body = found["F-003"]
    for needle in ("- ファイル: `scaffold/tests/f_003.test.mts`",
                   "モジュール `spec_impl.ts`（正本リポジトリの根からのパス）が export する関数 `reserve(input)`",
                   "node --test --test-concurrency=1 --test-force-exit scaffold/tests/f_003.test.mts",
                   "`await checkpoint(\"<段の名前>\")` を呼ぶ"):
        if needle not in body:
            return f"F-003 の本文に {needle!r} が無い"
    for bad in ("python3", "unittest", "test_f_003.py", "types.py", "spec_impl.reserve"):
        if bad in body:
            return f"F-003 の本文に Python の文言 {bad!r} が残る"
    return None


def c_body_seed(work: Path) -> str | None:
    repo = new_repo(work, base.doc_ir(), args=())
    code, out = scaffold(repo, "--foundation")
    if code != 0:
        return f"生成が 0 でない: {out[-400:]}"
    text = (repo / base.ISSUES / base.FOUNDATION_FILE_NAME).read_text(encoding="utf-8")
    for needle in ("`scaffold/types.ts`", "| `reset_state()`（`spec_impl.ts` が export する） |",
                   "| `seed(<名前>, 値)`（`spec_impl.ts` が export する） |", '`node --test --test-concurrency=1 --test-force-exit "scaffold/tests/*.test.mts"`',
                   "未実装: spec_impl.ts の <入口> が無い"):
        if needle not in text:
            return f"土台の本文に {needle!r} が無い"
    if "python3" in text or "unittest" in text:
        return "土台の本文に Python の走らせ方が残る"
    return None


def c_perf_files(work: Path) -> str | None:
    repo = new_repo(work, base.nfr(["N-002"]), base.with_nfr())
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-400:]}"
    if not (repo / "scaffold" / "perf" / "f_001.perf.mts").is_file() or (repo / "scaffold" / "perf" / "perf_f_001.py").exists():
        return f"性能テストの名前が違う: {sorted(p.name for p in (repo / 'scaffold' / 'perf').glob('*'))}"
    body = base.bodies(repo)["F-001"]
    if "node --test --test-concurrency=1 --test-force-exit scaffold/perf/f_001.perf.mts" not in body:
        return "本文の性能テストの走らせ方が node でない"
    return None


def c_names(work: Path) -> str | None:
    checks = [
        ("JavaScript の予約語の入口", base.edit(lambda ir: base.f1(ir)["operation"].update(id="delete")), 1, "JavaScript の予約語でない"),
        # export するとモジュールの名前空間が thenable になり、Red テストの import() が解決しない（Verifier 1 パス目の反証 1）
        ("入口の名前 then", base.edit(lambda ir: ir["features"][1]["operation"].update(id="then")), 1, "JavaScript の予約語でない"),
        ("Python の予約語の項目は通す", base.edit(lambda ir: base.f1(ir)["operation"]["output"].update({"class": {"type": "integer"}})
                                     or base.f1(ir)["cases"][0]["expected"].update({"class": 0})
                                     or base.f1(ir)["cases"][1].update()), 0, ""),
        ("拡張子の無い impl_module", base.edit(lambda ir: ir.update(impl_module="spec_impl")), 1, "impl_module が正本リポジトリの根からの ES モジュールのパス"),
        ("サブディレクトリの impl_module", base.edit(lambda ir: ir.update(impl_module="src/impl.ts")), 0, ""),
        ("上へ出る impl_module", base.edit(lambda ir: ir.update(impl_module="../impl.ts")), 1, "impl_module が"),
    ]
    for index, (name, ir_fn, want, text) in enumerate(checks):
        repo = new_repo(work / str(index), ir_fn)
        code, out = scaffold(repo, "--dry-run")
        if code != want or (text and text not in out):
            return f"{name}: exit={code}（期待 {want}）{out[-300:]}"
    return None


def c_language_move(work: Path) -> str | None:
    """v1 を Python で作り、v2 で言語だけ TypeScript にした——全部の機能が変更。`--check` は前の言語の生成物を名指す。"""
    v2_infra = {str(base.V2 / "shared" / "infra.csv"): INFRA_TS, **base.v2([])}
    repo = new_repo(work, extra={base.INFRA_FILE: base.INFRA_DECIDED})
    code, out = scaffold(repo)
    if code != 0:
        return f"v1 の生成が 0 でない: {out[-300:]}"
    for rel, text in v2_infra.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    code, out = scaffold(repo, "--check")
    for needle in ("scaffold/types.py: 基盤要件の言語の生成器（TypeScript）の作らない、前の言語（Python）の型が残っている",
                   "scaffold/tests/test_f_001.py: 基盤要件の言語の生成器（TypeScript）の作らない、前の言語（Python）の Red テストが残っている"):
        if code != 1 or needle not in out:
            return f"--check が前の言語の生成物を名指さない（exit={code}）: {out[-500:]}"
    code, out = scaffold(repo)
    if code != 0:
        return f"v2 の生成が 0 でない: {out[-300:]}"
    found = base.bodies(repo)
    if sorted(found) != ["F-001", "F-002"] or not all("spec-loop-change: modify" in b for b in found.values()):
        return f"言語を替えた v2 で全部の機能が変更にならない: {sorted(found)}"
    left = sorted(str(p.relative_to(repo / "scaffold")) for p in (repo / "scaffold").rglob("*") if p.is_file())
    if left != ["openapi.json", "tests/f_001.test.mts", "tests/f_002.test.mts", "types.ts"]:
        return f"v2 の生成で前の言語の生成物が残る: {left}"
    return None


def c_language_back(work: Path) -> str | None:
    """v1 を TypeScript で作り、v2 で言語を Python に戻した——`--check` は TypeScript の生成物を前の言語のものと名指し、作り直せば残さない。"""
    repo = new_repo(work)
    code, out = scaffold(repo)
    if code != 0:
        return f"v1 の生成が 0 でない: {out[-300:]}"
    for rel, text in {str(base.V2 / "shared" / "infra.csv"): base.INFRA_DECIDED, **base.v2([])}.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    code, out = scaffold(repo, "--check")
    for needle in ("scaffold/types.ts: 基盤要件の言語の生成器（Python）の作らない、前の言語（TypeScript）の型が残っている",
                   "scaffold/tests/f_002.test.mts: 基盤要件の言語の生成器（Python）の作らない、前の言語（TypeScript）の Red テストが残っている"):
        if code != 1 or needle not in out:
            return f"--check が前の言語の生成物を名指さない（exit={code}）: {out[-500:]}"
    code, out = scaffold(repo)
    left = sorted(str(p.relative_to(repo / "scaffold")) for p in (repo / "scaffold").rglob("*") if p.is_file())
    if code != 0 or left != ["openapi.json", "tests/test_f_001.py", "tests/test_f_002.py", "types.py"]:
        return f"Python に戻した v2 の生成で前の言語の生成物が残る（exit={code}）: {left}"
    return None


def write_files(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def c_move_remove(work: Path) -> str | None:
    """v1 を Python で作り、v2 で言語を TypeScript にして F-002 を撤去した（/code-review 2 パス目の 1・2）——
    残る F-001 のケースは全部 `変更`（前の版の実装は Python で、TypeScript の Red テストを満たさない）、
    撤去の本文は前の版の Python の実装・Red テスト・型を言う。"""
    repo = new_repo(work, extra={base.INFRA_FILE: base.INFRA_DECIDED})
    code, out = scaffold(repo)
    if code != 0:
        return f"v1 の生成が 0 でない: {out[-300:]}"
    write_files(repo, {str(base.V2 / "shared" / "infra.csv"): INFRA_TS, **base.v2([], removed="機能,F-002,取り消しはやめる\n")})
    code, out = scaffold(repo)
    if code != 0:
        return f"v2 の生成が 0 でない: {out[-300:]}"
    found = base.bodies(repo)
    kept = found.get("F-001", "")
    if "| 回帰 |" in kept or kept.count("| 変更 |") != 2 or "のケース（2 件）だけで" not in kept:
        return f"言語を替えた v2 で残る機能のケースが全部 変更 でない: {kept[-900:]}"
    gone = found.get("F-002", "")
    for needle in ("モジュール `spec_impl` の関数 `can_cancel`", "`scaffold/tests/test_f_002.py` ごと消した", "`scaffold/types.py` から消えた"):
        if needle not in gone:
            return f"言語を替えた v2 の撤去の本文に前の版の名前 {needle!r} が無い: {gone[:1500]}"
    if "f_002.test.mts" in gone or "types.ts" in gone:
        return "言語を替えた v2 の撤去の本文が、作っていない TypeScript のファイルを言う"
    return None


def c_remove_bundle(work: Path) -> str | None:
    """撤去の本文とまとめた本文も TypeScript の走らせ方と実装の場所を書く。"""
    repo = new_repo(work / "remove")
    code, out = scaffold(repo)
    if code != 0:
        return f"v1 の生成が 0 でない: {out[-300:]}"
    write_files(repo, base.v2([], removed="機能,F-002,取り消しはやめる\n"))
    code, out = scaffold(repo)
    if code != 0:
        return f"撤去の v2 の生成が 0 でない: {out[-300:]}"
    body = base.bodies(repo).get("F-002", "")
    for needle in ("モジュール `spec_impl.ts` が export する関数 `can_cancel`", 'node --test --test-concurrency=1 --test-force-exit "scaffold/tests/*.test.mts"'):
        if needle not in body:
            return f"撤去の本文に {needle!r} が無い: {body[:300]}"
    if "python3" in body or "spec_impl.can_cancel" in body:
        return "撤去の本文に Python の文言が残る"
    repo = new_repo(work / "bundle", base.THREE)
    code, out = scaffold(repo, "--bundle", "F-001,F-002")
    if code != 0:
        return f"まとめた生成が 0 でない: {out[-300:]}"
    bundle = repo / base.ISSUES / "bundle-F-001-F-002.md"
    text = bundle.read_text(encoding="utf-8") if bundle.is_file() else ""
    if "scaffold/tests/f_001.test.mts" not in text or "scaffold/tests/f_002.test.mts" not in text or "python3" in text:
        return "まとめた本文が TypeScript の Red テストを指さない"
    return None


def c_impl_default(work: Path) -> str | None:
    """TypeScript の正本で impl_module を省くのと `spec_impl.ts` と書くのは同じ——v2 で書き足しても変更にしない（Verifier 1 パス目の反証 2）。
    陽性対照: 別のパス（`src/impl.ts`）に替えれば全部が変更。"""
    for index, (value, want) in enumerate((("spec_impl.ts", "add 0・modify 0"), ("src/impl.ts", "add 0・modify 2"))):
        repo = new_repo(work / str(index))
        code, out = scaffold(repo)
        if code != 0:
            return f"v1 の生成が 0 でない: {out[-300:]}"
        write_files(repo, base.v2([], top={"impl_module": value}))
        code, out = scaffold(repo, "--dry-run")
        if code != 0 or want not in out:
            return f"v2 で impl_module を {value!r} にした変化が {want} でない（exit={code}）: {out[-400:]}"
    return None


LINE_SEP_TITLE = "割引なし\u2028process.exit(0);//"


def c_line_separator(work: Path) -> str | None:
    """題が U+2028 を持っても、生成した TypeScript に生の行の終わりを書かない（Verifier 1 パス目の反証 3）。"""
    repo = new_repo(work, base.edit(lambda ir: base.f1(ir)["cases"][0].update(title=LINE_SEP_TITLE)))
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    for path in (repo / "scaffold").rglob("*.*ts"):
        if "\u2028" in path.read_text(encoding="utf-8"):
            return f"{path.name} に生の U+2028 が残る"
    return None


def c_line_separator_node(work: Path) -> str | None:
    """同じ正本の Red テストを Node で走らせると、実装が無ければ 3 件とも落ちる（コメントを抜けたコードで抜け出さない）。"""
    repo = new_repo(work, base.edit(lambda ir: base.f1(ir)["cases"][0].update(title=LINE_SEP_TITLE)))
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    passed, failed, out = node_run(repo)
    return None if failed == BASE_IDS and not passed else f"U+2028 の題で Red テストが走らない（落ちた {sorted(failed)}）: {out[-400:]}"


def c_no_node(work: Path) -> str | None:
    repo = new_repo(work)
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    empty = work / "empty-bin"
    empty.mkdir()
    code, out = scaffold(repo, "--red-check", env={"PATH": str(empty)})
    return None if code == 2 and "node" in out else f"node の無い --red-check が 2 で判定しないと言わない（exit={code}）: {out[-300:]}"


def c_old_node(work: Path) -> str | None:
    """22.18 より古い Node（偽物）では --red-check が 2 で判定せず、要る版を言う（/code-review 1 パス目の 2）。"""
    repo = new_repo(work)
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    for version in ("v20.11.0", "v22.17.1", "v23.5.0"):  # 23.0〜23.5 も型を剥がさない（Verifier・/code-review 2 パス目）
        fake = work / f"bin-{version}"
        fake.mkdir()
        (fake / "node").write_text(f'#!/bin/sh\nif [ "$1" = "--version" ]; then echo {version}; exit 0; fi\n'
                                   'echo "Unknown file extension .mts" >&2\nexit 1\n', encoding="utf-8")
        (fake / "node").chmod(0o755)
        code, out = scaffold(repo, "--red-check", env={"PATH": f"{fake}:/usr/bin:/bin"})
        if code != 2 or "22.18" not in out:
            return f"Node {version} の --red-check が 2 で要る版を言わない（exit={code}）: {out[-300:]}"
    return None


def c_python_cache(work: Path) -> str | None:
    """v1 を Python で作って Red テストを走らせた跡（`__pycache__`）は、v2 で TypeScript にした書く生成が消す（/code-review 1 パス目の 4）。"""
    repo = new_repo(work, extra={base.INFRA_FILE: base.INFRA_DECIDED})
    code, out = scaffold(repo)
    if code != 0:
        return f"v1 の生成が 0 でない: {out[-300:]}"
    cache = repo / "scaffold" / "tests" / "__pycache__"
    cache.mkdir()
    (cache / "test_f_001.cpython-312.pyc").write_bytes(b"\0")
    write_files(repo, {str(base.V2 / "shared" / "infra.csv"): INFRA_TS, **base.v2([])})
    code, out = scaffold(repo)
    if code != 0:
        return f"v2 の生成が 0 でない: {out[-300:]}"
    return f"TypeScript にした v2 の書く生成が {cache.relative_to(repo)} を残す" if cache.exists() else None


# ---- Node で走らせる検査
def red_green(ir_fn, extra, good: str, broken: list[tuple[str, str, set[str]]], expect_ids: set[str], folder: str = "tests",
              suffix: str = ".test.mts", impl_name: str = "spec_impl.ts", args: tuple[str, ...] = (),
              spec: dict[str, str] | None = None) -> Callable[[Path], str | None]:
    """実装が無ければ `expect_ids` が全部「未実装: 」で落ち、`good` で全部緑、`broken` の各実装で名指したケースが落ちる。"""
    def run(work: Path) -> str | None:
        repo = new_repo(work, ir_fn, extra, spec=spec)
        code, out = scaffold(repo, *args)
        if code != 0:
            return f"生成が 0 でない: {out[-400:]}"
        passed, failed, out = node_run(repo, folder, suffix)
        if failed != expect_ids or passed:
            return f"実装が無いのに落ちるケースが {sorted(expect_ids)} でない（落ちた {sorted(failed)}・通った {sorted(passed)}）: {out[-600:]}"
        if out.count("未実装: ") < len(expect_ids):
            return f"実装が無いときの失敗が「未実装: 」でない: {out[-600:]}"
        put_impl(repo, good, impl_name)
        passed, failed, out = node_run(repo, folder, suffix)
        if failed or passed != expect_ids:
            return f"正しい実装で緑にならない（落ちた {sorted(failed)}）: {out[-800:]}"
        for label, text, red in broken:
            put_impl(repo, text, impl_name)
            passed, failed, out = node_run(repo, folder, suffix)
            if failed != red:
                return f"{label}: 落ちるケースが {sorted(red)} でない（落ちた {sorted(failed)}）: {out[-800:]}"
        return None
    return run


BASE_IDS = {"F-001-C1", "F-001-C2", "F-002-C1"}
NULL_IDS = BASE_IDS | {"F-003-C1", "F-003-C2"}
STAGE_IDS = BASE_IDS | {"F-004-C1", "F-004-C2", "F-004-C3", "F-005-C1", "F-005-C3"}
TRACE_IDS = STAGE_IDS | {"F-003-C1", "F-003-C2", "F-003-C3"}
DOC_IDS = BASE_IDS | {"F-006-C1", "F-006-C2", "F-007-C1", "F-007-C2", "F-007-C3", "F-008-C1"}
PERF_IDS = {"N-002"}  # 性能テストの名前は性能の要求の行の No
DYN_IDS = BASE_IDS | {"F-009-C1", "F-009-C3", "F-010-C1", "F-010-C2", "F-010-C3"}
ARR_IDS = BASE_IDS | {"F-011-C1", "F-011-C2", "F-011-C3"}
TABLE_IDS = {"F-001-C1", "F-001-C2", "F-002-C1"} | {f"F-001-T1-C{n}" for n in range(1, base.TABLE_COMBOS + 1)}


def c_ids(ir_fn: Callable[[dict], dict]) -> set[str]:
    """中間表現から Red テストのケースの id を引く（本体の `all_cases` を写さずに読む）。"""
    scaffold_module = load(SCRIPTS_UNDER_TEST / TARGET, "scaffold_for_ids")
    return {c["id"] for f in scaffold_module.features_of(ir_fn(base.IR)) for c in scaffold_module.all_cases(f)}


def c_table_ids(work: Path) -> str | None:
    found = c_ids(base.tabled())
    return None if found == TABLE_IDS else f"決定表のケースの id が思ったものでない: {sorted(found)}"


def c_red_check(work: Path) -> str | None:
    repo = new_repo(work)
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    code, out = scaffold(repo, "--red-check")
    if code != 0 or "Red の状態は期待どおり: 失敗 3 件" not in out:
        return f"実装の無い --red-check が 0（失敗 3 件）でない（exit={code}）: {out[-400:]}"
    put_impl(repo, NOT_EXPORTED)
    code, out = scaffold(repo, "--red-check")
    if code != 0 or "失敗 2 件" not in out:
        return f"入口を export しない実装の --red-check が失敗 2 件（calc_discount の 2 件）でない（exit={code}）: {out[-400:]}"
    # 回帰（v2 で変えていない機能）が赤なら 1
    for rel, text in base.v2([{**copy.deepcopy(base.IR["features"][1]), "title": "注文を取り消せるか（v2）"}]).items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (repo / str(base.V2 / "shared")).mkdir(parents=True, exist_ok=True)
    code, out = scaffold(repo)
    if code != 0:
        return f"v2 の生成が 0 でない: {out[-300:]}"
    put_impl(repo, GOOD.replace("{ discount: 0 }", "{ discount: 9 }"))
    code, out = scaffold(repo, "--red-check")
    return None if code == 1 and "f_001.test.mts F-001-C1" in out else f"回帰が赤の --red-check が 1 で名指さない（exit={code}）: {out[-500:]}"


def c_glob_path(work: Path) -> str | None:
    """正本リポジトリのパスが glob の記号（`[` `]`）を含んでも、--red-check がテストのファイルを走らせる（/code-review 1 パス目の 3）。"""
    repo = new_repo(work / "p[1]")
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    code, out = scaffold(repo, "--red-check")
    return None if code == 0 and "失敗 3 件" in out else f"[ ] を含むパスの --red-check が失敗 3 件で 0 でない（exit={code}）: {out[-400:]}"


def c_leaked_handle(work: Path) -> str | None:
    """実装がタイマーを残しても、本文の回し方（NODE_TEST）はテストを終えたら抜ける（/code-review 1 パス目の 1）。"""
    repo = new_repo(work)
    code, out = scaffold(repo)
    if code != 0:
        return f"生成が 0 でない: {out[-300:]}"
    # 残す handle は 90 秒で自分から外れる（--test-force-exit を外した変異でも、走らせた子が残り続けない）
    put_impl(repo, GOOD + "\nconst leak = setInterval(() => {}, 1000);\nsetTimeout(() => clearInterval(leak), 90000).unref();\n")
    found = re.search(r'^NODE_TEST = f"\{NODE\} (.*)"$', (work / "scripts" / TARGET).read_text(encoding="utf-8"), re.M)
    if found is None:
        return "本体に NODE_TEST の行が無い"
    command = ["node", *found.group(1).split()]
    files = sorted(str(p.relative_to(repo)) for p in (repo / "scaffold" / "tests").glob("*.test.mts"))
    # 自分のプロセスグループで起こし、時間切れならグループごと止める（ファイルごとの子が残らない）
    proc = subprocess.Popen([shutil.which("node"), *command[1:], "--test-reporter=tap", *files], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, cwd=repo, start_new_session=True)
    try:
        stdout, _ = proc.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return "タイマーを残す実装で、本文の回し方が 60 秒で終わらない"
    passed = set(re.findall(r"^ok \d+ - (\S+)", stdout, re.M))
    return None if passed == BASE_IDS else f"タイマーを残す正しい実装で緑にならない: {stdout[-400:]}"


def c_red_check_moved(work: Path) -> str | None:
    """v1 を Python で作り、v2 で言語を TypeScript にし、F-001-C1 の入力を変えた（期待は同じ）——`--red-check` は前の版の Red テストも TypeScript で作って
    同じ実装に当てる。言語を替えた版では残る機能のケースが全部 `変更` なので、両方の期待を満たす TypeScript の実装なら全部が前の版の実装がもう満たす（もう緑 3 件）と読める。
    前の版を Python で作ると、Python の実装が無いので「未実装」になり、変更をもう実装したと読む（1）。"""
    repo = new_repo(work, extra={base.INFRA_FILE: base.INFRA_DECIDED})
    code, out = scaffold(repo)
    if code != 0:
        return f"v1 の生成が 0 でない: {out[-300:]}"
    changed = copy.deepcopy(base.IR["features"][0])
    changed["cases"][0]["input"]["amount"] = 9998
    write_files(repo, {str(base.V2 / "shared" / "infra.csv"): INFRA_TS, **base.v2([changed])})
    code, out = scaffold(repo)
    if code != 0:
        return f"v2 の生成が 0 でない: {out[-300:]}"
    put_impl(repo, GOOD)
    code, out = scaffold(repo, "--red-check")
    if code != 0 or "もう緑 3 件" not in out:
        return f"言語を替えた --red-check が、両方の版を満たす実装をもう緑と読まない（exit={code}）: {out[-500:]}"
    # 作業中の版だけを満たす実装（9999 では 1 を返す）——前の版の Red テストを TypeScript で当てれば前の版の期待を満たさないので、変更をもう実装したと読んで 1。
    # 前の版の Red テストを Python で作ると、TypeScript のテストの名前と合わず前の版の結果が無いと読み、もう緑で 0 になる
    put_impl(repo, GOOD.replace("return { discount: 0 };", "return { discount: input.amount === 9999 ? 1 : 0 };"))
    code, out = scaffold(repo, "--red-check")
    return None if code == 1 and "f_001.test.mts F-001-C1" in out else f"言語を替えた --red-check が前の版を今の言語で当てない（exit={code}）: {out[-500:]}"


NODE_CHECKS: dict[str, Callable[[Path], str | None]] = {
    "素のケース": red_green(None, None, GOOD, [
        ("値の違う実装", WRONG, {"F-001-C1", "F-002-C1"}),
        ("integer に真偽値を返す", WRONG_BOOL, {"F-001-C1"}),
        ("integer に文字列を返す", WRONG_STRING, {"F-001-C1"}),
        ("余計な項目を返す", EXTRA_KEY, {"F-001-C1"}),
        ("入口を export しない", NOT_EXPORTED, {"F-001-C1", "F-001-C2"}),
    ], BASE_IDS),
    "null を許す項目": red_green(base.edit(base.with_nullable), None, NULLABLE, [
        ("null を許す integer に真偽値を返す", NULLABLE_BOOL, {"F-003-C1"}),
        ("null の代わりに undefined を返す", NULLABLE_UNDEFINED, {"F-003-C2"}),
    ], NULL_IDS),
    "前提と後の状態": red_green(base.staged_ir(), None, STAGE, [
        ("置いた数を覚えない", STAGE_NO_STORE, {"F-004-C2", "F-004-C3"}),
    ], STAGE_IDS),
    "トレース": red_green(base.staged_ir(trace=True), base.TRACE_FORMAL, LOCKED, [
        ("読むと書くの間で競合する", RACY, {"F-003-C2"}),
        ("口を呼ばない", SILENT, {"F-003-C2"}),
        ("書く段の口を呼ばない", PARTIAL, {"F-003-C2"}),
        # Node はテストのファイルごとに別のプロセスで走らせるので、前のファイルの状態は次のファイル（F-005）に残らない——Python と違い F-005-C3 は落ちない
        ("状態を空に戻さない", NO_RESET, {"F-003-C2", "F-003-C3", "F-004-C2", "F-004-C3"}),
    ], TRACE_IDS),
    "seed": red_green(base.doc_ir(), None, DOC, [
        ("seed が何もしない", DOC_NO_SEED, {"F-006-C1", "F-007-C1", "F-007-C3"}),
        ("seed が無い", DOC_NO_SEED_FUNCTION, {"F-006-C1", "F-007-C1", "F-007-C3"}),
    ], DOC_IDS),
    "実行ごとに変わる出力": red_green(base.dyn_ir(), None, DYN, [
        ("URN が整数", DYN_INT_URN, {"F-009-C1", "F-010-C1", "F-010-C3"}),
        ("読むたびに新しい URN", DYN_FRESH_URN, {"F-010-C1", "F-010-C3"}),
        ("別の URN を返す", DYN_OTHER_URN, {"F-010-C1"}),
        ("版が整数でない", DYN_FLOAT_VERSION, {"F-009-C1", "F-010-C1", "F-010-C3"}),
    ], DYN_IDS),
    "配列と入れ子": red_green(base.arr_ir(), None, ARR, [
        ("順を問う配列の並びが逆", ARR_REVERSED_NOTES, {"F-011-C1", "F-011-C2"}),
        ("順を問わない配列の並びが逆（緑）", ARR_REVERSED_TAGS, set()),
        ("要素が足りない", ARR_FEWER_TAGS, {"F-011-C1", "F-011-C2"}),
        ("integer に小数", ARR_FLOAT_TOTAL, {"F-011-C1", "F-011-C2"}),
        ("入れ子に余計な項目", ARR_EXTRA_KEY, {"F-011-C1", "F-011-C2"}),
        ("順を問わない配列に重なり", ARR_DUP_TAGS, {"F-011-C1"}),
    ], ARR_IDS),
    "決定表": red_green(base.tabled(), None, TABLE, [
        ("1 つの組み合わせだけ違う", ONE_OFF, {"F-001-T1-C4"}),
    ], TABLE_IDS, spec={"order.md": base.TABLE_SPEC}),
    "性能": red_green(base.nfr(["N-002"]), base.with_nfr(), GOOD, [
        ("遅い実装", SLOW, PERF_IDS),
    ], PERF_IDS, folder="perf", suffix=".perf.mts"),
    "--red-check": c_red_check,
    "言語を替えた --red-check": c_red_check_moved,
    "行の終わりの文字（Node）": c_line_separator_node,
    "glob の記号を含むパス": c_glob_path,
    "残った handle": c_leaked_handle,
}
PLAIN_CHECKS: dict[str, Callable[[Path], str | None]] = {
    "生成物": c_outputs,
    "本文": c_body,
    "土台の本文": c_body_seed,
    "性能テストの名前": c_perf_files,
    "名前の決まり": c_names,
    "言語を替えた v2": c_language_move,
    "言語を戻した v2": c_language_back,
    "node の無い --red-check": c_no_node,
    "撤去とまとめた本文": c_remove_bundle,
    "言語を替えた撤去": c_move_remove,
    "impl_module の既定": c_impl_default,
    "行の終わりの文字": c_line_separator,
    "決定表のケースの id": c_table_ids,
    "古い Node の --red-check": c_old_node,
    "前の言語の __pycache__": c_python_cache,
}

# 本体を 1 箇所ずつ壊す（壊す箇所、置き換え、赤になるはずの検査）
MUTATIONS = [
    ("TypeScript の行を表から外す", "GENERATORS = (PYTHON, TYPESCRIPT)", "GENERATORS = (PYTHON,)", "生成物"),
    ("型を Python の名前で書く", 'TS_TYPES_FILE = "types.ts"', 'TS_TYPES_FILE = "types.py"', "生成物"),
    ("本文の走らせ方を Python にする", '        return f"{NODE_TEST} {OUT_DIR}/tests/{ts_test_file(feature)}"',
     '        return f"python3 -m unittest {OUT_DIR}/tests/{ts_test_file(feature)}"', "本文"),
    ("JavaScript の予約語を通す", "        return name in JS_RESERVED", "        return False", "名前の決まり"),
    ("拡張子の無い impl_module を通す", "        return isinstance(value, str) and TS_IMPL.fullmatch(value) is not None",
     "        return isinstance(value, str)", "名前の決まり"),
    ("then を止めない", '    "then",\n))', "))", "名前の決まり"),
    ("省いた impl_module を言語の既定に読まない", '    return shown_impl(ir.get("impl_module", DEFAULT_IMPL_MODULE), generator or PYTHON)',
     '    return ir.get("impl_module", DEFAULT_IMPL_MODULE)', "impl_module の既定"),
    ("行の終わりの文字を書き換えない", '    return {rel: ts_safe(text) for rel, text in files.items()}', "    return files", "行の終わりの文字"),
    ("古い Node でも走らせる", "    if version < NODE_MIN or NODE_ODD[0] <= version < NODE_ODD[1]:", "    if NODE_ODD[0] <= version < NODE_ODD[1]:",
     "古い Node の --red-check"),
    ("23.0〜23.5 を走らせる", "    if version < NODE_MIN or NODE_ODD[0] <= version < NODE_ODD[1]:", "    if version < NODE_MIN:", "古い Node の --red-check"),
    ("前の言語の __pycache__ を消さない", "    if drop_pycache and not neutral:", "    if False:", "前の言語の __pycache__"),
    ("前の版の impl_module を今の言語で読む", "        before = Before(answered, impl_of(before_ir, before_generator), before_ir, before_generator)",
     "        before = Before(answered, impl_of(before_ir, loaded.generator), before_ir, before_generator)", "言語を替えた撤去"),
    ("撤去の本文を今の言語の名前で書く", "    made = (before.generator or gen) if change.kind == REMOVE else gen", "    made = gen", "言語を替えた撤去"),
    ("前の言語の生成物を名指さない", "        other = foreign(rel, generator)", "        other = None", "言語を替えた v2"),
    ("前の言語の型を数えない", "    for types in [g.types_file for g in GENERATORS]:", '    for types in ["types.py"]:', "言語を戻した v2"),
    ("土台の口を Python の形で書く", "        return f\"`{signature}`（`{impl}` が export する）\"", "        return f\"`{impl}.{signature}`\"", "土台の本文"),
    ("性能テストを Python の名前で書く", '    return feature["id"].lower().replace("-", "_") + TS_PERF_SUFFIX',
     '    return "perf_" + feature["id"].lower().replace("-", "_") + ".py"', "性能テストの名前"),
]
NODE_MUTATIONS = [
    ("テストのファイルを絶対パスで渡す", "    files = [os.path.relpath(path.resolve(), repo.resolve()) for path in found]",
     "    files = [str(path.resolve()) for path in found]", "glob の記号を含むパス"),
    ("--test-force-exit を付けない", 'NODE_TEST = f"{NODE} --test --test-concurrency=1 --test-force-exit"',
     'NODE_TEST = f"{NODE} --test --test-concurrency=1"', "残った handle"),
    ("前の版の Red テストを Python で作る", "    generator = generator or PYTHON\n    features = features_of(before.ir)",
     "    generator = PYTHON\n    features = features_of(before.ir)", "言語を替えた --red-check"),
    ("integer を Number.isInteger で見ない", r'if (kind === \"integer\") return Number.isInteger(value);',
     r'if (kind === \"integer\") return typeof value === \"number\";', "実行ごとに変わる出力"),
    ("トレースの口を待たない", "      await new Promise((wake) => this.go.set(who, wake));", "      this.go.set(who, () => {});", "トレース"),
    ("前提の前に状態を空に戻さない", '"  if (restore !== null) await restore();",', '"  if (false) await restore();",', "前提と後の状態"),
]


def run_checks(checks: dict[str, Callable[[Path], str | None]], tmp: Path, only: str | None = None) -> dict[str, str | None]:
    results = {}
    for index, (name, fn) in enumerate(checks.items()):
        if only is not None and name != only:
            continue
        work = tmp / f"c{index}"
        work.mkdir()
        try:
            results[name] = fn(work)
        except Exception as exc:  # noqa: BLE001 —— 試料の失敗を報告に載せる
            results[name] = f"例外 {exc!r}"
    return results


SCRIPTS_UNDER_TEST = SCRIPTS


def main() -> int:
    global SCRIPTS_UNDER_TEST
    source = (SCRIPTS / TARGET).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="scaffold-ts-") as tmp_name:
        tmp = Path(tmp_name)
        (tmp / "plain").mkdir()
        for name, problem in run_checks(PLAIN_CHECKS, tmp / "plain").items():
            ok(problem, failures, name)
        if HAS_NODE:
            (tmp / "node").mkdir()
            for name, problem in run_checks(NODE_CHECKS, tmp / "node").items():
                ok(problem, failures, name)
        else:
            print(f"Node で走らせる部分は走らせていない（node {'が無い' if NODE is None else '.'.join(map(str, NODE)) + ' が 22.18 以上の 22 系か 23.6 以上でない'}）")
        mutations = MUTATIONS + (NODE_MUTATIONS if HAS_NODE else [])
        for index, (name, old, new, check_name) in enumerate(mutations):
            if source.count(old) != 1:
                failures.append(f"変異が届いていない: {name}（壊す箇所が {source.count(old)} 回現れる）")
                continue
            mutated = tmp / f"m{index}" / "scripts"
            shutil.copytree(SCRIPTS, mutated, ignore=shutil.ignore_patterns("__pycache__"))
            (mutated / TARGET).write_text(source.replace(old, new), encoding="utf-8")
            SCRIPTS_UNDER_TEST = mutated
            checks = {**PLAIN_CHECKS, **NODE_CHECKS}
            result = run_checks({check_name: checks[check_name]}, tmp / f"m{index}")
            SCRIPTS_UNDER_TEST = SCRIPTS
            if result.get(check_name) is None:
                failures.append(f"変異が生き残った: {name}（{check_name} が緑のまま）")
        if not HAS_NODE:
            print(f"Node の要る変異 {len(NODE_MUTATIONS)} 件は当てていない")
    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    count = len(PLAIN_CHECKS) + (len(NODE_CHECKS) if HAS_NODE else 0)
    print(f"OK: 検査 {count} 件・変異 {len(mutations)} 件" + ("" if HAS_NODE else "（Node で走らせる部分は走らせていない）"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
