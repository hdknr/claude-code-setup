"""design-system の MkDocs のフック（ガイドのリポジトリに写す薄いフック。design-system の雛形）。

ガイドの `hooks/design_system_pages.py` に写し、ガイドの `mkdocs.yml` の `hooks:` に 1 行足す（`- hooks/design_system_pages.py`）。
**design-system は `mkdocs.yml` を書き換えない。** ここがするのは、design-system のプラグインを探して、その本体（`scripts/build-site.py`）にイベントを渡すことだけである
——頁の作り方は design-system の更新で届く（このファイルを写し直さない）。決まりは design-system の `references/outputs.md` の「ドキュメントのサイト」。

**design-system の見つけ方**（この順。最初に見つけたものを使う）:

1. 環境変数 `DESIGN_SYSTEM_PLUGIN`（design-system のプラグインの根）——design-system でなければ（`.claude-plugin/plugin.json` の `name`）、2 へ進まずに止める
2. Claude Code の設定のディレクトリ（`CLAUDE_CONFIG_DIR`、無ければ `~/.claude`）の `plugins/installed_plugins.json` の `design-system@<マーケットプレイス>` の `installPath`
   （ガイドを `projectPath` に含む `project` の記録を先に、無ければ `user`。1 つに決まらなければ見つからないと同じ）

**見つからない・読み込めないときは警告する（`mkdocs build --strict` は落ちる）**——黙って頁を落とさない。
Claude Code の入っていない環境（ガイドの CI）でビルドするなら、claude-code-setup を取得して `DESIGN_SYSTEM_PLUGIN` に `plugins/design-system`、
`DESIGN_SYSTEM_SPEC_LOOP` に `plugins/spec-loop` を渡す。標準ライブラリだけで動く（ガイドへ写されて単独で動く）。
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
from pathlib import Path

log = logging.getLogger("mkdocs.hooks.design_system_pages")

# design-system の references/outputs.md の写し（テストが突き合わせる）
ENV = "DESIGN_SYSTEM_PLUGIN"
NAME = "design-system"
INSTALLED = "plugins/installed_plugins.json"
IMPL = "scripts/build-site.py"

_found: dict[str, tuple[object | None, str]] = {}
_command: list[str | None] = [None]


def is_design_system(root: Path) -> bool:
    try:
        data = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("name") == NAME


def installed(root: Path) -> Path | None:
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        data = json.loads((config / INSTALLED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    plugins = data.get("plugins") if isinstance(data, dict) else None
    if not isinstance(plugins, dict):
        return None
    entries = [e for key, value in plugins.items() if isinstance(key, str) and key.startswith(NAME + "@") and isinstance(value, list)
               for e in value if isinstance(e, dict)]
    here = root.resolve()
    project = [e for e in entries if e.get("scope") == "project" and isinstance(e.get("projectPath"), str)
               and (here == Path(e["projectPath"]) or Path(e["projectPath"]) in here.parents)]
    user = [e for e in entries if e.get("scope") == "user"]
    chosen = project if project else user
    if len(chosen) != 1 or not isinstance(chosen[0].get("installPath"), str):
        return None
    return Path(chosen[0]["installPath"])


def find(root: Path) -> tuple[Path | None, str]:
    named = os.environ.get(ENV)
    if named:
        plugin = Path(named)
        return (plugin, "") if is_design_system(plugin) else (None, f"{ENV} が指す {plugin} は design-system のプラグインの根でない")
    plugin = installed(root)
    if plugin is not None and is_design_system(plugin):
        return plugin, ""
    return None, f"design-system が見つからない——環境変数 {ENV} に design-system のプラグインの根を渡す（references/outputs.md）"


def impl(config) -> object | None:
    """design-system の本体（`scripts/build-site.py`）。読み込めなければ警告して None。ビルドの間は覚えておく。"""
    root = Path(config["config_file_path"]).resolve().parent
    key = str(root)
    if key not in _found:
        plugin, reason = find(root)
        module = None
        if plugin is not None:
            try:
                spec = importlib.util.spec_from_file_location("design_system_build_site", plugin / IMPL)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
            except Exception as e:  # noqa: BLE001 — 読み込めないことを警告にする（ガイドの頁まで止めない）
                module, reason = None, f"{plugin / IMPL} を読み込めない（{type(e).__name__}: {e}）"
        _found[key] = (module, reason)
        if module is None:
            log.warning("design-system: %s", reason)
    return _found[key][0]


def on_startup(command, dirty=False):
    _command[0] = command


def on_files(files, config):
    _found.clear()
    module = impl(config)
    if module is None:
        return files
    return module.on_files(files, config=config, command=_command[0])


def on_post_build(config):
    module = impl(config)
    if module is not None:
        module.on_post_build(config=config)
