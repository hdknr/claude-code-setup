#!/usr/bin/env python3
"""`decision-table.py`（spec-loop の決定表の入力の分け方と、全組み合わせの抜け・矛盾。#1898）の回帰テスト。

    python3 scripts/test-decision-table.py

**本体はプラグインの中にある**（`plugins/spec-loop/scripts/`）。`test-tlc-trace.py` と同じ形。

**このテストは実環境を触らない。** CLI は一時ディレクトリを cwd にして `python3 -I` で走らせ、そこに何も書かないことも見る。
**scaffold が本体を読み込んで Red テストを作る経路は `test-scaffold.py` が見る**（分け方を壊すと scaffold の生成が変わる変異もそちら）。

**変異テストを含む。** 本体を 1 箇所ずつ壊し、**壊したのに観測がそろったままなら失格**とする。
**陽性対照**: 壊さない本体で全試料が期待どおりであること。本体の docstring の「守る」の行の数以上の変異があることを、テスト自身が数えて見る。

**プロパティテスト（不変条件 I10。計画ファイル `docs/plans/issue-1898.md`）**——Hypothesis は依存に無いので、標準ライブラリの `random` で表を生成する（seed は出力に出す。固定しない）。
性質: 生成した integer の条件の行の並びについて、窓（境の最小 -5 〜 最大 +5）のどの整数 x にも、当たる行の集合が x と同じ分け方の値が在る。
**性質を破る変異（境の片側を落とす）で反例を出して落ちること**も見る（陽性対照）。

終了コードの表と定数（`LIMIT`）、文書の指し先（`references/spec-ir.md`・`references/tree.md`・`agents/formal-checker.md`）も見る。
"""
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REAL_REPO = Path(__file__).resolve().parent.parent
PLUGIN = REAL_REPO / "plugins" / "spec-loop"
SCRIPT = PLUGIN / "scripts" / "decision-table.py"
SCAFFOLD = PLUGIN / "scripts" / "scaffold.py"
SPEC_IR = PLUGIN / "references" / "spec-ir.md"
TREE = PLUGIN / "references" / "tree.md"
FORMAL = PLUGIN / "agents" / "formal-checker.md"

failures: list[str] = []


def check(message: str, ok: bool, detail: str = "") -> None:
    if not ok:
        failures.append(f"{message}" + (f"\n      {detail}" if detail else ""))


FIELDS = {"rank": {"type": "string", "enum": ["silver", "gold"]}, "amount": {"type": "integer"},
          "member": {"type": "boolean"}, "note": {"type": "string"}}
RULES = [
    {"ref": "R-F1", "when": {"rank": "gold", "amount": {"min": 0}}, "expected": {"discount": 5}},
    {"ref": "R-F2", "when": {"rank": "silver", "amount": {"min": 10000}}, "expected": {"discount": 3}},
    {"ref": "R-F3", "when": {"rank": "silver", "amount": {"min": 0, "max": 9999}}, "expected": {"discount": 0}},
    {"ref": "R-F4", "when": {"amount": {"max": -1}}, "error": "INVALID_AMOUNT"},
]
GOOD_OUT = ('rank: "silver"・"gold"\namount: -1・0・9999・10000\n組み合わせ 8 件\n抜けも矛盾も無い\n')


def table(rules=None, fields=None) -> dict:
    return {"fields": FIELDS if fields is None else fields, "rules": RULES if rules is None else rules}


def with_rule(index: int, **change) -> list:
    rules = json.loads(json.dumps(RULES))
    rules[index].update(change)
    return rules


def enum_table(count: int) -> dict:
    values = [f"v{i}" for i in range(count)]
    return {"fields": {"kind": {"type": "string", "enum": values}},
            "rules": [{"ref": "R-1", "when": {"kind": values}, "expected": {"ok": True}}]}


# dup-counts-ok: にも当たらない組み合わせ （試料ごとに違う表の期待する出力で、同じ数の写しではない）
# (名前, 表（dict）か生の文字列, 終了コード, 出力に在る文字列, 出力に無い文字列)
FIXTURES = [
    ("通る表", table(), 0, GOOD_OUT, None),
    # 条件に現れない項目（member・note）は分けない
    ("条件に無い項目は分けない", table(), 0, "組み合わせ 8 件", "member"),
    ("boolean は 2 値", table(rules=[{"ref": "R-1", "when": {"member": True}, "expected": {"d": 1}},
                                  {"ref": "R-2", "when": {"member": False}, "expected": {"d": 0}}]), 0, "member: false・true\n組み合わせ 2 件", None),
    ("enum は条件に無い値も分ける", table(rules=[{"ref": "R-1", "when": {"rank": "gold"}, "expected": {"d": 1}}]), 1,
     'rank: "silver"・"gold"\n組み合わせ 2 件\n抜け: どの行にも当たらない組み合わせが 1 件ある\n  rank="silver"', None),
    ("値の条件は両隣も分ける", table(rules=[{"ref": "R-1", "when": {"amount": 5}, "expected": {"d": 1}},
                                       {"ref": "R-2", "when": {"amount": {"max": 2}}, "expected": {"d": 0}},
                                       {"ref": "R-3", "when": {"amount": {"min": 8}}, "expected": {"d": 0}}]), 1,
     "amount: 2・3・4・5・6・7・8\n組み合わせ 7 件\n抜け: どの行にも当たらない組み合わせが 4 件ある", None),
    ("integer の enum は enum の値だけで分ける", table(fields={**FIELDS, "amount": {"type": "integer", "enum": [1, 2, 3]}},
                                                rules=[{"ref": "R-1", "when": {"amount": {"min": 2}}, "expected": {"d": 1}},
                                                       {"ref": "R-2", "when": {"amount": {"max": 1}}, "expected": {"d": 0}}]), 0,
     "amount: 1・2・3\n組み合わせ 3 件\n抜けも矛盾も無い", None),
    ("integer の enum の外の値を書けない", table(fields={**FIELDS, "amount": {"type": "integer", "enum": [1, 2, 3]}},
                                           rules=[{"ref": "R-1", "when": {"amount": 5}, "expected": {"d": 1}}]), 2, "値が型に合わない: 5", None),
    ("enum の値の型が違う", table(fields={**FIELDS, "amount": {"type": "integer", "enum": ["a"]}}), 2, "fields.amount.enum: 型に合う値", None),
    ("当たらない行を名指す", table(fields={**FIELDS, "amount": {"type": "integer", "enum": [1, 2, 3]}},
                                 rules=[{"ref": "R-1", "when": {"amount": {"min": 1}}, "expected": {"d": 1}},
                                        {"ref": "R-2", "when": {"amount": {"min": 10}}, "expected": {"d": 1}}]), 1,
     "どの組み合わせにも当たらない行がある（条件が入力の空間の外か、書き写しの誤り）: R-2", "抜けも矛盾も無い"),
    ("抜けを名指す", table(rules=RULES[:3]), 1, '抜け: どの行にも当たらない組み合わせが 2 件ある\n  rank="silver"・amount=-1\n  rank="gold"・amount=-1', "抜けも矛盾も無い"),
    ("範囲の上の抜けを名指す", table(rules=[RULES[0], RULES[2], RULES[3]]), 1, '  rank="silver"・amount=10000', None),
    ("矛盾を名指す", table(rules=RULES + [{"ref": "R-F5", "when": {"rank": "gold"}, "expected": {"discount": 1}}]), 1,
     '矛盾: 違う結果の行が 2 つ以上当たる組み合わせが 4 件ある\n  rank="gold"・amount=-1: R-F4・R-F5\n  rank="gold"・amount=0: R-F1・R-F5', None),
    ("同じ結果の重なりは矛盾でない", table(rules=RULES + [{"ref": "R-F5", "when": {"rank": "gold", "amount": {"min": 5}}, "expected": {"discount": 5}}]), 0,
     "抜けも矛盾も無い", "矛盾: "),
    ("ちょうど上限なら通す", enum_table(256), 0, "組み合わせ 256 件\n抜けも矛盾も無い", None),
    ("上限を超えたら間引かずに止める", enum_table(257), 1, "組み合わせ 257 件が上限 256 を超える（kind 257 値）。間引かない", "抜けも矛盾も無い"),
    ("nullable の項目は条件にできない", table(fields={**FIELDS, "rank": {**FIELDS["rank"], "nullable": True}}), 2, "nullable の項目は条件にできない", None),
    ("enum の無い string は条件にできない", table(rules=[{"ref": "R-1", "when": {"note": "x"}, "expected": {"d": 1}}]), 2, "enum の無い string は条件にできない", None),
    ("number は条件にできない", table(fields={**FIELDS, "rate": {"type": "number"}},
                                    rules=[{"ref": "R-1", "when": {"rate": 1}, "expected": {"d": 1}}]), 2, "条件に書ける型", None),
    ("boolean に整数を書けない", table(rules=[{"ref": "R-1", "when": {"member": 1}, "expected": {"d": 1}}]), 2, "値が型に合わない: 1", None),
    ("integer に真偽を書けない", table(rules=[{"ref": "R-1", "when": {"amount": True}, "expected": {"d": 1}}]), 2, "値が型に合わない: True", None),
    ("integer に小数を書けない", table(rules=[{"ref": "R-1", "when": {"amount": 1.5}, "expected": {"d": 1}}]), 2, "値が型に合わない: 1.5", None),
    ("enum に無い値を書けない", table(rules=with_rule(0, when={"rank": "platinum"})), 2, "値が型に合わない: 'platinum'", None),
    ("空の配列", table(rules=with_rule(0, when={"rank": []})), 2, "値の配列が空", None),
    ("重複のある配列", table(rules=with_rule(0, when={"rank": ["gold", "gold"]})), 2, "値の配列に重複がある", None),
    ("min が max より大きい", table(rules=with_rule(2, when={"amount": {"min": 5, "max": 4}})), 2, "min 5 が max 4 より大きい", None),
    ("範囲は integer だけ", table(rules=with_rule(0, when={"rank": {"min": 1}})), 2, "範囲（min・max）は integer の項目にだけ書ける", None),
    ("範囲のキー", table(rules=with_rule(0, when={"amount": {"low": 1}})), 2, "範囲のキーは min・max だけ", None),
    ("入力に無い項目", table(rules=with_rule(0, when={"size": 1})), 2, "when.size: 入力の項目に無い", None),
    ("結果が両方", table(rules=with_rule(0, error="X")), 2, "expected と error のちょうど片方だけを書く", None),
    ("結果が無い", table(rules=[{"ref": "R-1", "when": {"member": True}}]), 2, "expected と error のちょうど片方だけを書く", None),
    ("空の when", table(rules=with_rule(0, when={})), 2, "when: 1 つ以上の条件を持つオブジェクトでない", None),
    ("ref が無い", table(rules=[{"when": {"member": True}, "expected": {}}]), 2, ".ref: 仕様の中の行の番号", None),
    ("行に画面でも確かめる印（also。#2141）を書ける", table(rules=with_rule(0, also=["screen"])), 0, "", None),
    ("行の決まりに無いキー", table(rules=with_rule(0, note="x")), 2, "決まりに無いキー: ['note']", None),
    ("rules が空", table(rules=[]), 2, "rules が 1 つ以上の配列でない", None),
    ("表のキー", {"fields": FIELDS, "rules": RULES, "x": 1}, 2, "fields と rules だけを持つオブジェクトでない", None),
    ("JSON でない", "{", 2, "読めない", None),
]


def run_cli(script: Path, payload, work: Path, args=None) -> tuple[int, str, list[str]]:
    work.mkdir(parents=True, exist_ok=True)
    path = work / "table.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    before = sorted(p.name for p in work.iterdir())
    proc = subprocess.run([sys.executable, "-I", str(script)] + ([str(path)] if args is None else args),
                          capture_output=True, text=True, cwd=work, timeout=60,
                          env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"})
    after = sorted(p.name for p in work.iterdir())
    return proc.returncode, proc.stdout + proc.stderr, [n for n in after if n not in before]


def observe(script: Path, tmp: Path) -> list[str]:
    """試料ごとの食い違い（空なら全部が期待どおり）。"""
    bad = []
    for index, (name, payload, code, present, absent) in enumerate(FIXTURES):
        got, out, written = run_cli(script, payload, tmp / f"f{index}")
        if got != code:
            bad.append(f"{name}: 終了コード {got}（期待 {code}）: {out[-300:]}")
        elif present and present not in out:
            bad.append(f"{name}: 出力に {present!r} が無い: {out[-300:]}")
        elif absent and absent in out:
            bad.append(f"{name}: 出力に {absent!r} がある: {out[-300:]}")
        elif written:
            bad.append(f"{name}: ファイルを書いた: {written}")
    for index, args in enumerate(([], ["a", "b"])):
        got, out, _ = run_cli(script, "{}", tmp / f"a{index}", args=args)
        if got != 2 or "usage" not in out:
            bad.append(f"引数 {args}: 2 と usage でない: {got} {out[-200:]}")
    return bad


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def random_rules(rng: random.Random) -> list[dict]:
    rules = []
    for i in range(rng.randint(1, 4)):
        shape = rng.choice(["value", "list", "min", "max", "range"])
        a, b = sorted(rng.sample(range(-50, 51), 2))
        cond = {"value": a, "list": sorted(set(rng.sample(range(-50, 51), rng.randint(1, 3)))), "min": {"min": a},
                "max": {"max": b}, "range": {"min": a, "max": b}}[shape]
        rules.append({"ref": f"R-{i}", "when": {"x": cond}, "expected": {"r": i}})
    return rules


def bounds(rules: list[dict]) -> list[int]:
    found = []
    for rule in rules:
        cond = rule["when"]["x"]
        found += list(cond.values()) if isinstance(cond, dict) else (cond if isinstance(cond, list) else [cond])
    return found


def property_counterexample(module, seed: int, tables: int = 500):
    """性質 I10 の反例（無ければ None）。"""
    rng = random.Random(seed)
    fields = {"x": {"type": "integer"}}
    for _ in range(tables):
        rules = random_rules(rng)
        values = module.partition(fields, rules)["x"]
        signature = lambda v: tuple(module.hits(rule, {"x": v}) for rule in rules)
        covered = {signature(v) for v in values}
        points = bounds(rules)
        for x in range(min(points) - 5, max(points) + 6):
            if signature(x) not in covered:
                return {"rules": rules, "x": x, "partition": values}
    return None


# 本体の docstring の「守る」の各行に 1 つ以上。(名前, 探す文字列, 置き換え, 殺す試料の名前)
MUTATIONS = [
    ("enum を条件に現れた値に絞る", '            parts[name] = list(fields[name]["enum"])\n',
     '            parts[name] = [v for v in fields[name]["enum"] if any(matches(r["when"][name], v) for r in rules if name in r["when"])]\n',
     "enum は条件に無い値も分ける"),
    ("enum のある integer を境で分ける", '        if "enum" in fields[name]:\n            parts[name] = list(fields[name]["enum"])\n',
     '        if "enum" in fields[name] and kind == "string":\n            parts[name] = list(fields[name]["enum"])\n', "integer の enum は enum の値だけで分ける"),
    ("integer の enum の外の値を通す", '    return "enum" not in field or any(type(v) is type(value) and v == value for v in field["enum"])\n',
     '    return True\n', "integer の enum の外の値を書けない"),
    ("boolean を 1 値にする", "            parts[name] = [False, True]\n", "            parts[name] = [True]\n", "boolean は 2 値"),
    ("min の下の値を落とす", '                points |= {cond["min"] - 1, cond["min"]}\n', '                points |= {cond["min"]}\n', "抜けを名指す"),
    ("max の上の値を落とす", '                points |= {cond["max"], cond["max"] + 1}\n', '                points |= {cond["max"]}\n', "範囲の上の抜けを名指す"),
    ("値の両隣を落とす", "                points |= {v - 1, v, v + 1}\n", "                points |= {v}\n", "値の条件は両隣も分ける"),
    ("条件に無い項目も分ける", "    return [name for name in fields if name in used]\n",
     '    return [name for name in fields if name in used or fields[name].get("type") == "boolean"]\n', "条件に無い項目は分けない"),
    ("値の順を逆にする", "    return sorted(points)\n", "    return sorted(points, reverse=True)\n", "通る表"),
    ("上限を見ない", "    if total > limit:\n", "    if False:\n", "上限を超えたら間引かずに止める"),
    ("上限を 1 つずらす", "LIMIT = 256\n", "LIMIT = 255\n", "ちょうど上限なら通す"),
    ("当たらない行を数えない", "    if unused:\n", "    if False:\n", "当たらない行を名指す"),
    ("抜けを数えない", "        if not found:\n            gaps.append(combo)\n", "        if not found:\n            continue\n", "抜けを名指す"),
    ("矛盾を数えない", "        elif len({result_of(rules[i]) for i in found}) > 1:\n", "        elif False:\n", "矛盾を名指す"),
    ("同じ結果の重なりを矛盾にする", "        elif len({result_of(rules[i]) for i in found}) > 1:\n", "        elif len(found) > 1:\n", "同じ結果の重なりは矛盾でない"),
    ("nullable を条件に通す", '    if field.get("nullable") is True:\n', "    if False:\n", "nullable の項目は条件にできない"),
    ("enum の無い string を通す", '    if field["type"] == "string" and not (isinstance(field.get("enum"), list) and field["enum"]):\n',
     "    if False:\n", "enum の無い string は条件にできない"),
    ("boolean に整数を通す", "        return isinstance(value, bool)\n", "        return isinstance(value, (bool, int))\n", "boolean に整数を書けない"),
    ("integer に真偽を通す", "    return isinstance(value, int) and not isinstance(value, bool)\n", "    return isinstance(value, int)\n", "integer に真偽を書けない"),
    ("min > max を通す", '        if keys == {"min", "max"} and cond["min"] > cond["max"]:\n', "        if False:\n", "min が max より大きい"),
    ("重複のある配列を通す", "        if len({json.dumps(v) for v in cond}) != len(cond):\n", "        if False:\n", "重複のある配列"),
    ("ファイルを書く", '    print("抜けも矛盾も無い")\n', '    print("抜けも矛盾も無い")\n    Path("out.txt").write_text("x")\n', "通る表"),
]


def guards_count(source: str) -> int:
    text = source.split("守る:", 1)[1].split("守らない:", 1)[0]
    return sum(1 for line in text.splitlines() if line.startswith("- "))


def main() -> int:
    source = SCRIPT.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="decision-table-test-") as tmp:
        tmp = Path(tmp)
        # 正しい本体（陽性対照）
        bad = observe(SCRIPT, tmp / "good")
        for line in bad:
            check(f"正しい本体で試料が期待どおりでない: {line}", False)
        # 変異
        by_name = {f[0]: f for f in FIXTURES}
        check(f"変異の数（{len(MUTATIONS)}）が docstring の「守る」の行の数（{guards_count(source)}）より少ない",
              len(MUTATIONS) >= guards_count(source) >= 10)
        for index, (name, before, after, killer) in enumerate(MUTATIONS):
            count = source.count(before)
            if count != 1:
                check(f"変異が届いていない: {name}（壊す箇所が {count} 回現れる）", False)
                continue
            check(f"変異の殺す試料が無い: {name}（{killer}）", killer in by_name)
            mutated = tmp / f"mut{index}" / "decision-table.py"
            mutated.parent.mkdir()
            mutated.write_text(source.replace(before, after), encoding="utf-8")
            fixtures = [by_name[killer]]
            saved = FIXTURES[:]
            FIXTURES[:] = fixtures
            try:
                bad = observe(mutated, tmp / f"mutwork{index}")
            finally:
                FIXTURES[:] = saved
            check(f"変異が生き残った: {name}（{killer} で殺せるはず）", bool(bad))

        # プロパティテスト（I10）
        seed = random.SystemRandom().randrange(2 ** 32)
        print(f"test_partition_covers_I10: seed {seed}")
        module = load(SCRIPT, "decision_table_good")
        found = property_counterexample(module, seed)
        check(f"test_partition_covers_I10: 分け方が区間の代表値を落とした（seed {seed}）: {found}", found is None)
        # 陽性対照: 性質を破る変異（境の片側を落とす）で反例が出る
        for index, name in enumerate(("min の下の値を落とす", "max の上の値を落とす", "値の両隣を落とす")):
            _, before, after, _ = next(m for m in MUTATIONS if m[0] == name)
            path = tmp / f"prop{index}" / "decision-table.py"
            path.parent.mkdir()
            path.write_text(source.replace(before, after), encoding="utf-8")
            broken = property_counterexample(load(path, f"decision_table_prop{index}"), seed)
            check(f"test_partition_covers_I10 の陽性対照: {name} で反例が出ない（seed {seed}）", broken is not None)

    # 終了コードの表・定数
    codes = re.findall(r"^\| ([0-9]) \|", source.split("## 終了コード", 1)[1].split("##", 1)[0], flags=re.MULTILINE)
    check("終了コードの表が 0・1・2 でない", codes == ["0", "1", "2"], f"{codes}")
    module = load(SCRIPT, "decision_table_const")
    check("LIMIT が docstring の上限と違う", module.LIMIT == 256 and f"`LIMIT`（{module.LIMIT}）" in source)

    # scaffold は写さずに読み込む
    scaffold = SCAFFOLD.read_text(encoding="utf-8")
    check("scaffold.py が decision-table.py を読み込んでいない", 'dtable = _load("decision_table", "decision-table.py")' in scaffold)
    check("scaffold.py が分け方の写しを持つ", "def partition" not in scaffold and "def integer_values" not in scaffold)

    # 文書の指し先
    spec_ir = SPEC_IR.read_text(encoding="utf-8")
    section = spec_ir.split("## 決定表のケース", 1)[1].split("\n## ", 1)[0] if "## 決定表のケース" in spec_ir else ""
    check("references/spec-ir.md に「決定表のケース」の節が無い", bool(section))
    check("spec-ir.md の「決定表のケース」が分け方の原本（scripts/decision-table.py）を指していない",
          "`scripts/decision-table.py`" in section and f"{module.LIMIT}" in section, section[:300])
    formal = FORMAL.read_text(encoding="utf-8")
    check("agents/formal-checker.md の総当たりが分け方の原本を指していない", "scripts/decision-table.py" in formal)
    tree = TREE.read_text(encoding="utf-8")
    alloy = tree.split("### 権限・ロールは実装と照らさない", 1)[1].split("\n#", 1)[0] if "### 権限・ロールは実装と照らさない" in tree else ""
    check("references/tree.md に「権限・ロールは実装と照らさない」の節が無い", bool(alloy))
    for needle in ("理由", "用意したケース", "`tables`"):
        check(f"tree.md の「権限・ロールは実装と照らさない」に {needle!r} が無い", needle in alloy, alloy[:300])

    if failures:
        print(f"{len(failures)} 件の失敗:\n")
        for message in failures:
            print(f"  - {message}")
        return 1
    print(f"OK: 試料 {len(FIXTURES)} 件・変異 {len(MUTATIONS)} 件・性質 1 件（陽性対照 3 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
