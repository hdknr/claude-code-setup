#!/usr/bin/env python3
"""ガイドのリポジトリ（デザインシステムの雛形から作ったもの）の検査。雛形の CI（`.github/workflows/check.yml`）が呼ぶ。

    python3 scripts/check-guide.py <claude-code-setup の根>

claude-code-setup の design-system と spec-loop のプラグインを使って、次の 3 つを当てる（どれか 1 つでも通らなければ 1）:

1. デザインシステムの検査（design-system の `check-design-system.py`）——違反（1）なら通らない。未決定の印と必須の欄の空（3）は通す（作業中の版にはふつうに残る）。
2. 生成物の鮮度（design-system の `build-outputs.py --check`）——表から作り直した索引・トークン・描画キットと、コミットしたものが同じか。
3. `spec-profile/` の下の各 profile の層の表とリンク（spec-loop の `external-profile.py check`）——`profile.csv` に並べた層ごとに、
   形式の版が数として読めることと、層の表の形と、リンクの指すファイルが在ること。**形式の版がどの範囲なら受け付けられるかは見ない**——
   範囲は読み手（screen-spec など）が決め、ここでは分からない。デザインシステムの索引の形は 2 の `--check` が見る。
   作業ツリーの今の中身（追跡しているファイルと、無視していない未追跡のファイル）を一時のリポジトリに写してタグを付けて読む——
   **このリポジトリの作業ツリーとタグには触らない**。

正本のディレクトリの名前は、取得した spec-loop の `merge-versions.py` の `canon_dir` で `CLAUDE.md` から決める（読み方を写さない）。
サイトはビルドもデプロイもしない。標準ライブラリと git だけを使う。

終了コード: 0 通る・1 通らない・2 引数の誤り（道具が見つからない・リポジトリの根でない・正本のディレクトリの名前を決められない）。
"""
from __future__ import annotations

import csv
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAG = "guide-check"
REPO = "local/guide"


def canon_name(spec_loop: Path) -> str:
    """spec-loop の `merge-versions.py` の `canon_dir` を読み込んで呼ぶ（決められなければ `CanonDirError`）。"""
    spec = importlib.util.spec_from_file_location("spec_loop_merge_versions", spec_loop / "scripts" / "merge-versions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.canon_dir(ROOT)


def run(label: str, argv: list[str], ok: tuple[int, ...] = (0,)) -> bool:
    proc = subprocess.run(argv, capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).rstrip()
    passed = proc.returncode in ok
    print(f"[{'OK' if passed else 'NG'}] {label}（終了コード {proc.returncode}）")
    if out:
        print("    " + out.replace("\n", "\n    "))
    return passed


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    """git を `repo` で走らせる。環境の `GIT_*`（hook の中の `GIT_INDEX_FILE` など）を子に渡さず、hook を走らせない——
    一時のリポジトリの操作が、このリポジトリの index や利用者の hook に届かないように。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=check", "-c", "user.email=check@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", f"core.hooksPath={os.devnull}", *args],
                          capture_output=True, text=True, env=env)


def layers(profile_csv: Path) -> list[str]:
    """`profile.csv` の層ごとに `<層>=<版>,<上限>`——範囲は書いてある版を必ず含む（範囲を見ないため。docstring の 3）。
    読めない行は版をそのまま渡し、spec-loop の検査に止めさせる。"""
    out = []
    with profile_csv.open(encoding="utf-8-sig", newline="") as f:  # 表計算の道具が付ける BOM を外す（spec-loop の読み手と同じ）
        for row in csv.DictReader(f):
            layer, version = (row.get("層") or "").strip(), (row.get("形式の版") or "").strip()
            head = version.split(".")[0]
            upper = str(int(head) + 1) if head.isdigit() else version
            out.append(f"{layer}={version},{upper}")
    return out


def check_profiles(spec_loop: Path) -> bool:
    profiles = sorted(p for p in (ROOT / "spec-profile").glob("*/profile.csv"))
    if not profiles:
        print("[OK] spec-profile/ の下に profile が無い（見るものが無い）")
        return True
    listed = git(ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listed.returncode != 0:
        print(f"[NG] 作業ツリーのファイルを並べられない: {listed.stderr.strip()}")
        return False
    passed = True
    with tempfile.TemporaryDirectory(prefix="check-guide-") as d:
        copy = Path(d) / "guide"
        copy.mkdir()
        for rel in sorted(set(filter(None, listed.stdout.split("\0")))):
            source = ROOT / rel
            if source.is_file() and not source.is_symlink():
                target = copy / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "check"), ("tag", TAG)):
            r = git(copy, *args)
            if r.returncode != 0:
                print(f"[NG] 一時のリポジトリを作れない（git {args[0]}）: {r.stderr.strip()}")
                return False
        for profile_csv in profiles:
            name = profile_csv.parent.name
            argv = [sys.executable, str(spec_loop / "scripts" / "external-profile.py"), "check", "--repo", REPO, "--profile", name,
                    "--tag", TAG, "--clone", str(copy)]
            for layer in layers(profile_csv):
                argv += ["--layer", layer]
            passed &= run(f"spec-profile/{name}/ の層の表とリンク", argv)
    return passed


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    tools = Path(argv[0]).resolve()
    design, spec_loop = tools / "plugins" / "design-system", tools / "plugins" / "spec-loop"
    for need in (design / "scripts" / "check-design-system.py", design / "scripts" / "build-outputs.py", spec_loop / "scripts" / "external-profile.py",
                 spec_loop / "scripts" / "merge-versions.py"):
        if not need.is_file():
            print(f"道具が見つからない: {need}", file=sys.stderr)
            return 2
    if not (ROOT / ".git").exists():
        print(f"git のリポジトリの根でない: {ROOT}", file=sys.stderr)
        return 2
    sys.dont_write_bytecode = True
    try:
        canon = ROOT / canon_name(spec_loop)
    except Exception as e:  # noqa: BLE001 —— spec-loop の CanonDirError（と読み込めない merge-versions.py）
        print(f"正本のディレクトリの名前を決められない: {e}", file=sys.stderr)
        return 2
    common = ["--spec-loop", str(spec_loop)]
    passed = run("デザインシステムの検査", [sys.executable, str(design / "scripts" / "check-design-system.py"), str(canon), *common], ok=(0, 3))
    passed &= run("生成物の鮮度", [sys.executable, str(design / "scripts" / "build-outputs.py"), str(canon), "--check", *common])
    passed &= check_profiles(spec_loop)
    print("通った" if passed else "通らなかった")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
