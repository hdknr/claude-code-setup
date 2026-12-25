#!/usr/bin/env python3
r"""決定表の入力の分け方と、全組み合わせの抜け・矛盾（#1898）。

    python3 <spec-loop の根>/scripts/decision-table.py <表の JSON>

**読むだけ**——標準出力に入力ごとの値・組み合わせの数・抜けと矛盾を出す。ファイルは書かない。

**入力の分け方の原本はここである。** 同じ決まりを 2 つが使う:

- **`scaffold.py`** は、中間表現の機能の `tables`（`references/spec-ir.md` の「決定表のケース」）をこのモジュールで分け、組み合わせごとの入出力のケースを Red テストにする（読み込む——写さない）。
- **Formal Checker**（`agents/formal-checker.md`）は、Z3 が無いときの決定表・計算ルールの総当たりを、この分け方でする（このスクリプトを CLI で走らせてよい）。

仕様の上で総当たりした分け方と、実装に当てる Red テストの分け方が同じなので、仕様で「抜け・矛盾なし」と確かめた組み合わせを、そのまま実装に当てられる。

## 表の JSON（CLI）

    {"fields": {"rank": {"type": "string", "enum": ["silver", "gold"]}, "amount": {"type": "integer"}},
     "rules": [{"ref": "R-F1", "when": {"rank": "gold"}, "expected": {"discount": 5}},
               {"ref": "R-F2", "when": {"rank": "silver", "amount": {"min": 10000}}, "expected": {"discount": 3}},
               {"ref": "R-F3", "when": {"rank": "silver", "amount": {"max": 9999}}, "expected": {"discount": 0}}]}

- `fields`——入力の項目（中間表現の `operation.input` と同じ形。`type`・`enum`・`nullable`）。**条件に書けるのは boolean・`enum` のある string・integer で、`nullable` でない項目だけ**
  （integer・boolean にも `enum` を書ける——書けば入力の空間はその値だけになる）。
  `scaffold.py` は `operation.input` を渡す（CLI の `fields` には、条件に使う項目だけを書けばよい）。
- `rules`——決定表の行の並び。行は `ref`（仕様の中の行の番号。1 行の文字列）・`when`（項目 → 条件。1 つ以上）・結果（`expected` のオブジェクトか `error` の名前の、ちょうど片方）。
  `scaffold.py` の中間表現では `qa`・`also`（画面でも確かめる印。#2141）も書ける（ここでは見ない）。**結果の中身（出力の項目と型）はここでは見ない**——`scaffold.py` が中間表現の検査で見る。
- **条件**——1 つの値（`true`・`"gold"`・`3`）・値の配列（1 つ以上・重複なし）・integer だけの範囲 `{"min": a}`・`{"max": b}`・`{"min": a, "max": b}`（両端を含む。`a <= b`）。
  **`when` に無い項目は「どの値でもよい」**。

## 入力の分け方

**条件に現れる項目**（どれかの行の `when` に在る項目）だけを分け、`fields` の項目の順に並べて直積を取る:

| 型 | 値 |
| --- | --- |
| boolean | `false`・`true`（全部の値が代表値） |
| `enum` のある項目（string・integer・boolean） | `enum` の全部の値を `enum` の順に（全部の値が代表値。境で分けない——`enum` の外の値は入力にならない） |
| integer（`enum` なし） | **境界値**——条件が変わる境の両側。値 `v`（配列の要素も）→ `v-1`・`v`・`v+1`、`min a` → `a-1`・`a`、`max b` → `b`・`b+1`。小さい順・重複なし |

**integer の代表値は境界値が兼ねる**——境で分けたどの区間（境の間と、両端の区間）も 1 つ以上の境界値を含むので、区間ごとの当たり方（どの行に当たるか）はどれも組み合わせに現れる。

**組み合わせの数の上限は `LIMIT`（256）**——超えたら間引かずに、項目ごとの値の数を名指しして止める（1）。上げたくなったら、表を条件の少ない表に分ける。

## 抜けと矛盾

組み合わせごとに、`when` の条件を全部満たす行を引く:

- **抜け**——どの行にも当たらない組み合わせ。
- **矛盾**——違う結果の行が 2 つ以上当たる組み合わせ（同じ結果の行どうしの重なりは矛盾ではない——最初の行に結ぶ）。
- **当たらない行**——どの組み合わせにも当たらない行。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 抜けも矛盾も無い（入力ごとの値と組み合わせの数を出す） |
| 1 | 抜けか矛盾がある、どの組み合わせにも当たらない行がある、組み合わせの数が上限を超える |
| 2 | 引数が違う・読めない・JSON でない・表の形が違う（条件に書けない型・値が型に合わない・結果の形など） |

## 何を守り、何を守らないか

守る:

- **boolean は 2 値とも、enum は全部の値を分ける**——条件に現れた値だけに絞らない。
- **`enum` のある integer・boolean は `enum` の値だけで分ける**——`enum` の外の境界値で組み合わせを作らない（手で書いたケースが拒む値を Red テストにしない）。
- **integer の境は両側の値を入れる**——`min a` の `a-1`、`max b` の `b+1`、値 `v` の `v-1` と `v+1` を落とさない。
- **条件に現れない項目は分けない**——直積に入れない（`scaffold.py` は中間表現の `base` のケースの値を使う）。
- **組み合わせの順を決める**——項目は `fields` の順、値は上の表の順。同じ表から同じ並びを出す。
- **上限を超える表を間引かない**——組み合わせを 1 つも出さずに 1。
- **抜けを黙って通さない**——当たる行の無い組み合わせを名指しして 1。
- **違う結果の行が重なる組み合わせを名指しする**——どれかに決めずに 1。同じ結果の重なりは止めずに最初の行に結ぶ。
- **どの組み合わせにも当たらない行を名指しする**——`enum` の値を 1 つも含まない範囲など、入力の空間の外の条件の行は 1（scaffold の内訳は表の行の全部を Red テストに数えるので、当たらない行を通さない）。
- **条件に書けない型・`nullable` の項目を条件にした表を読まない**——2（scaffold では生成しない）。
- **型に合わない条件の値を読まない**——boolean に `1`、integer に `true`・`1.5`、enum に無い値、空の配列・重複のある配列、`min > max`、integer でない項目の範囲は 2。
- **ファイルを書かない**——出すのは標準出力だけ。

守らない:

- **number（小数）・`enum` の無い string・配列・オブジェクトを条件にできない**——境の両側の値が決まらない・代表値を足すと仕様に無い値を作る。そういう決定表は Red テストの用意したケース（中間表現の `cases`）か受入基準（`acceptance`）にする。
- **結果の中身が仕様と一致するか**——行の結果は仕様の決定表から写したものとして読む（写し違いは見ない）。
- **条件の式（`amount * rate > 100` のような項目をまたぐ式）**——条件は項目ごとに独立。式の条件は入力の項目に分けて書けなければ、この形では書けない。
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

LIMIT = 256
CONDITION_TYPES = ("boolean", "string", "integer")
RESULT_KEYS = ("expected", "error")
RULE_KEYS = {"ref", "when", "expected", "error", "qa", "also"}
NAMED = 10  # 抜け・矛盾を名指しする数（残りは件数だけ）


def is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def one_line(value) -> bool:
    return isinstance(value, str) and value.strip() != "" and "\n" not in value and "\r" not in value


def type_fits(kind, value) -> bool:
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "integer":
        return is_int(value)
    if kind == "string":
        return isinstance(value, str)
    return False


def value_fits(field: dict, value) -> bool:
    """値が項目の型に合い、`enum` があればその値のどれか（型も同じ——`1` と `true` を同じ値と読まない）。"""
    if not type_fits(field.get("type"), value):
        return False
    return "enum" not in field or any(type(v) is type(value) and v == value for v in field["enum"])


def condition_field_problem(field) -> str | None:
    """条件に書けない項目なら理由を返す。"""
    if not isinstance(field, dict) or field.get("type") not in CONDITION_TYPES:
        kind = field.get("type") if isinstance(field, dict) else field
        return f"条件に書ける型（boolean・enum のある string・integer）でない: {kind!r}"
    if field.get("nullable") is True:
        return "nullable の項目は条件にできない"
    if field["type"] == "string" and not (isinstance(field.get("enum"), list) and field["enum"]):
        return "enum の無い string は条件にできない"
    return None


def condition_problem(field: dict, cond) -> str | None:
    """条件の値の形が項目の型に合わなければ理由を返す。"""
    if isinstance(cond, dict):
        if field.get("type") != "integer":
            return "範囲（min・max）は integer の項目にだけ書ける"
        keys = set(cond)
        if not keys or not keys <= {"min", "max"}:
            return f"範囲のキーは min・max だけ（1 つ以上）: {sorted(map(str, keys))}"
        if not all(is_int(cond[k]) for k in keys):
            return "範囲の値が integer でない"
        if keys == {"min", "max"} and cond["min"] > cond["max"]:
            return f"min {cond['min']} が max {cond['max']} より大きい"
        return None
    if isinstance(cond, list):
        if not cond:
            return "値の配列が空"
        if not all(value_fits(field, v) for v in cond):
            return f"値の配列に型に合わない値がある: {cond!r}"
        if len({json.dumps(v) for v in cond}) != len(cond):
            return f"値の配列に重複がある: {cond!r}"
        return None
    if not value_fits(field, cond):
        return f"値が型に合わない: {cond!r}"
    return None


def rule_problems(where: str, fields: dict, rules) -> list[str]:
    """行の並びの形の違反（結果の中身は見ない——`expected` がオブジェクトか・`error` が文字列かだけ）。"""
    if not isinstance(rules, list) or not rules:
        return [f"{where}: rules が 1 つ以上の配列でない"]
    problems = []
    for index, rule in enumerate(rules):
        at = f"{where}.rules[{index}]"
        if not isinstance(rule, dict):
            problems.append(f"{at}: オブジェクトでない")
            continue
        extra = sorted(set(rule) - RULE_KEYS)
        if extra:
            problems.append(f"{at}: 決まりに無いキー: {extra}")
        if not one_line(rule.get("ref")) or rule["ref"] != rule["ref"].strip():
            problems.append(f"{at}.ref: 仕様の中の行の番号（1 行・前後に空白なし）でない: {rule.get('ref')!r}")
        if ("expected" in rule) == ("error" in rule):
            problems.append(f"{at}: expected と error のちょうど片方だけを書く")
        elif "expected" in rule and not isinstance(rule["expected"], dict):
            problems.append(f"{at}.expected: オブジェクトでない")
        elif "error" in rule and not isinstance(rule["error"], str):
            problems.append(f"{at}.error: 文字列でない")
        when = rule.get("when")
        if not isinstance(when, dict) or not when:
            problems.append(f"{at}.when: 1 つ以上の条件を持つオブジェクトでない")
            continue
        for name, cond in when.items():
            if name not in fields:
                problems.append(f"{at}.when.{name}: 入力の項目に無い")
                continue
            reason = condition_field_problem(fields[name]) or condition_problem(fields[name], cond)
            if reason:
                problems.append(f"{at}.when.{name}: {reason}")
    return problems


def condition_fields(fields: dict, rules: list) -> list[str]:
    """条件に現れる項目（`fields` の順）。"""
    used = {name for rule in rules for name in rule["when"]}
    return [name for name in fields if name in used]


def integer_values(name: str, rules: list) -> list[int]:
    points: set[int] = set()
    for rule in rules:
        if name not in rule["when"]:
            continue
        cond = rule["when"][name]
        if isinstance(cond, dict):
            if "min" in cond:
                points |= {cond["min"] - 1, cond["min"]}
            if "max" in cond:
                points |= {cond["max"], cond["max"] + 1}
        else:
            for v in (cond if isinstance(cond, list) else [cond]):
                points |= {v - 1, v, v + 1}
    return sorted(points)


def partition(fields: dict, rules: list) -> dict[str, list]:
    """入力の分け方（上の「入力の分け方」）。項目 → 値の並び。形の検査（`rule_problems`）を通った表に当てる。"""
    parts: dict[str, list] = {}
    for name in condition_fields(fields, rules):
        kind = fields[name]["type"]
        if "enum" in fields[name]:
            parts[name] = list(fields[name]["enum"])
        elif kind == "boolean":
            parts[name] = [False, True]
        else:
            parts[name] = integer_values(name, rules)
    return parts


def size(parts: dict[str, list]) -> int:
    total = 1
    for values in parts.values():
        total *= len(values)
    return total


def combinations(parts: dict[str, list]) -> list[dict]:
    names = list(parts)
    return [dict(zip(names, values)) for values in itertools.product(*(parts[n] for n in names))]


def matches(cond, value) -> bool:
    if isinstance(cond, dict):
        return cond.get("min", value) <= value <= cond.get("max", value)
    if isinstance(cond, list):
        return any(type(v) is type(value) and v == value for v in cond)
    return type(cond) is type(value) and cond == value


def hits(rule: dict, combo: dict) -> bool:
    return all(matches(cond, combo[name]) for name, cond in rule["when"].items())


def result_of(rule: dict) -> str:
    key = "expected" if "expected" in rule else "error"
    return json.dumps({key: rule[key]}, ensure_ascii=False, sort_keys=True)


def label(combo: dict) -> str:
    return "・".join(f"{name}={json.dumps(value, ensure_ascii=False)}" for name, value in combo.items())


def judge(fields: dict, rules: list, limit: int = LIMIT) -> tuple[list[tuple[dict, int]], list[str]]:
    """([(組み合わせ, 結ぶ行の番号)], 止める理由)。止める理由があれば組み合わせは返さない。"""
    parts = partition(fields, rules)
    total = size(parts)
    if total > limit:
        sizes = " × ".join(f"{name} {len(values)} 値" for name, values in parts.items())
        return [], [f"組み合わせ {total} 件が上限 {limit} を超える（{sizes}）。間引かない——表を条件の少ない表に分ける"]
    pairs, gaps, conflicts, used = [], [], [], set()
    for combo in combinations(parts):
        found = [i for i, rule in enumerate(rules) if hits(rule, combo)]
        used |= set(found)
        if not found:
            gaps.append(combo)
        elif len({result_of(rules[i]) for i in found}) > 1:
            conflicts.append((combo, found))
        else:
            pairs.append((combo, found[0]))
    problems = []
    unused = [rule["ref"] for i, rule in enumerate(rules) if i not in used]
    if unused:
        problems.append("どの組み合わせにも当たらない行がある（条件が入力の空間の外か、書き写しの誤り）: " + "・".join(unused))
    if gaps:
        problems.append(f"抜け: どの行にも当たらない組み合わせが {len(gaps)} 件ある")
        problems += [f"  {label(combo)}" for combo in gaps[:NAMED]]
    if conflicts:
        problems.append(f"矛盾: 違う結果の行が 2 つ以上当たる組み合わせが {len(conflicts)} 件ある")
        problems += [f"  {label(combo)}: " + "・".join(rules[i]["ref"] for i in found) for combo, found in conflicts[:NAMED]]
    return ([] if problems else pairs), problems


def field_problems(fields) -> list[str]:
    if not isinstance(fields, dict) or not fields:
        return ["fields が 1 つ以上の項目を持つオブジェクトでない"]
    problems = []
    for name, field in fields.items():
        if not isinstance(field, dict) or not isinstance(field.get("type"), str):
            problems.append(f"fields.{name}: type を持つオブジェクトでない")
        elif "enum" in field and not (isinstance(field["enum"], list) and field["enum"]
                                      and all(type_fits(field["type"], v) for v in field["enum"])
                                      and len({json.dumps(v) for v in field["enum"]}) == len(field["enum"])):
            problems.append(f"fields.{name}.enum: 型に合う値の 1 つ以上の配列（重複なし）でない")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: decision-table.py <表の JSON>", file=sys.stderr)
        return 2
    path = Path(argv[0])
    try:
        table = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        print(f"{path}: 読めない（{exc.__class__.__name__}: {exc}）", file=sys.stderr)
        return 2
    if not isinstance(table, dict) or set(table) != {"fields", "rules"}:
        print(f"{path}: fields と rules だけを持つオブジェクトでない", file=sys.stderr)
        return 2
    problems = field_problems(table["fields"])
    if not problems:
        problems = rule_problems("表", table["fields"], table["rules"])
    if problems:
        print("\n".join(problems), file=sys.stderr)
        print("表の形が違う。判定していない", file=sys.stderr)
        return 2
    parts = partition(table["fields"], table["rules"])
    for name, values in parts.items():
        print(f"{name}: " + "・".join(json.dumps(v, ensure_ascii=False) for v in values))
    print(f"組み合わせ {size(parts)} 件")
    _, problems = judge(table["fields"], table["rules"])
    if problems:
        print("\n".join(problems))
        return 1
    print("抜けも矛盾も無い")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）
        print(f"想定外の例外で止まった（{e.__class__.__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
