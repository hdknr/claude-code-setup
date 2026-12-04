#!/usr/bin/env python3
"""ガイドの MkDocs のサイトに差し込む、人間がレビューするデザインシステムの頁を作る（#1611）。MkDocs のフックの本体も兼ねる。

usage: python3 build-site.py <正本のディレクトリ> [--at <参照>] [--docs-dir <ガイドの docs_dir>] [--directory-urls] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/outputs.md` の「ドキュメントのサイト」である**（このプラグインの中にある）。下の定数はその写しで、
**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-build-site.py` が突き合わせる。**

- **頁は最新の版（作業中の版を含む）を重ねた全体から作る**——検査（同じ場所の `check-design-system.py`）を先に当て、違反（1）なら作らない。
  描画キットと索引は `build-outputs.py` の `Builder` で作り（写さない）、版の差分は spec-loop の `diff-versions.py` の `compare` で取る（写さない）。
- **書く先はガイドのリポジトリの根の `build/design-system/` だけ**（印 `.design-system-site`。コミットしない）。ガイドの文書・`mkdocs.yml`・正本・コミットした生成物を書き換えない。
- **`--at <参照>` はその時点の木を `git archive` で一時ディレクトリに写して作る**——作業ツリーの変更も未追跡のファイルも入らない（承認はサインオフのタグの時点の頁で行う）。
- MkDocs のフックとしては、ガイドに写した薄いフック（`templates/mkdocs/design_system_pages.py`）が `on_files`・`on_post_build` を渡す。
- 標準ライブラリだけを使う（`File` は MkDocs のもの——フックのときにだけ読み込む）。

終了コード（CLI）:

- 0: 作った。未決定の印があっても 0
- 1: 作らない——検査の違反・デザインの表が無い・設定の `名前` が決まっていない・その時点に正本のディレクトリが無い
- 2: 判定していない——引数の誤り・正本のディレクトリが無い・読めない・正本のディレクトリの名前が `CLAUDE.md` の行と違う・参照を解決できない・想定外の例外
- 4: 検査の前に止めた——spec-loop が見つからない・版が範囲の外（検査と同じ）
- 5: 書かない——`build/design-system/` が印の無い中身のあるディレクトリ・ディレクトリでない・シンボリックリンク

**守ること**:

- 検査が 1・2・4 なら作らない（何も書かない）
- 書くのは `build/design-system/` だけ。印の無い中身のあるディレクトリ・ディレクトリでないもの・シンボリックリンクなら 1 つも書かずに 5。印があれば中身を消して作り直す
- 全部の頁の頭に、版・作業中かリリース済みか（`release-v<n>` のタグの有無）・表の出どころ（作業ツリーと HEAD か、参照と SHA）・生成器の版を書く
- 最新の版が前の版から足した・変えた行に印と、行の `根拠` の共有の Q&A の番号を付ける。v1 だけなら付けない
- 未決定の印のあるセルの頭に `⚠️ ` を付け、頁の頭に未決定のセルを並べる。根拠の Q&A に回答があって反映していない行に `⚠️ 未反映` を付ける。色の見本は未決定なら描かない
- 内部の層（`D-`）の Q&A の行を出さず、どのセルからも `D-` の番号を外す
- 部品の見本は描画キット（`Builder` が作る `kit.css`・`kit.js` を頁の隣に置く）で描き、外を読まない
- 手で書く profile（`spec-profile/<名前>/` のうち生成器の印の無いもの）は層の表の先頭の 3 列だけを決まった形で描き、後ろの列はそのまま。切れたリンク（ファイルが無い・GitHub の見出しの id に無い節）に印を付ける。
  作業中かは `CLAUDE.md` の `profile のタグ: <名前> <接頭辞>` の系列の最新のタグと比べ、宣言が無ければそう書く
- フック: `DESIGN_SYSTEM_PAGES=off` なら差し込まない。`mkdocs gh-deploy` では `DESIGN_SYSTEM_PAGES=public` のときだけ差し込む。デプロイ・送信をしない
- フック: ビルドの後に、索引（生成した索引と手で書く profile）の各行のリンクがサイトの頁と見出しの id に当たるかを確かめ、当たらなければ警告する（`--strict` で落ちる）
- フック: サイトの同じ場所にガイドのファイルが在れば差し込まずに警告する。作れなければ警告と注意書きの頁 1 枚（黙って空にしない）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **散文の頁の中の相対のリンク・画像** | 書き換えずに出す——サイトの頁の場所から解けないと `--strict` で落ちる。散文はリンクを書かない形で書く |
| **前回のレビュー会の時点からの差分の印** | 前の版からの差分だけを付ける（Issue 本文の括弧の形は受入基準に無い） |
| **MkDocs の 1.6 のほかの版での `File` の作り方** | 確かめたのは 1.6 だけ（`File(src_uri, src_dir, dest_dir, use_directory_urls)`・`File.generated`） |
| **検索が `file://` で効くか** | ガイドの `mkdocs.yml` のテーマとプラグインが決める。実測は `references/outputs.md` |
| **`CLAUDE.md` の系列の宣言を読むときの、CommonMark と描いた HTML の細部**（行をまたぐインラインコード・HTML のブロックを始める行のほかの行で開く行をまたぐタグと、空行をまたぐタグ・タグの中の `>` のブラウザの細かい読み方・コメントを閉じた行の後ろで開き直すコメント・HTML のブロックで開いたコメントの閉じ `-->` が段落の文字としてエスケープされて閉じない形・`<script>`・`<style>` の HTML のブロックの中・`<textarea>`・`<xmp>` の中の、エスケープされて閉じない閉じタグ（コードの中）・段落の中で同じ段落に `-->` の無い `<!--`（文字）をまたぐリンク（`[a <!-- b](<svg>)`）・`<template>` の中の要素とコメントの中の `</template>` と入れ子の `<template>`・持ち越す範囲（`<noembed>`・`<noscript>`・`<template>` と段落の中の `<script>` など）の閉じタグのうち、段落の中で CommonMark が文字にするもの（コードの中・属性つきの `</noembed foo>`）・HTML のブロックの中でコメントを閉じた行の残りで開く中身が文字のタグ（持ち越さない）と、コメントを閉じた行の残りで開く `<textarea>`・`<xmp>`・`<plaintext>`（持ち越さない）・行をまたぐリンクのリンク先と参照の定義（`[a]: <svg>`）のリンク先の `<…>`・2 段以上入れ子の括弧を持つ裸のリンク先（`[a](x(y(z))<svg>)`）・エスケープした `\\` の後ろの `!`（`\\\\![[a](b)](<svg>)` の画像の `![` をエスケープと読む）・外来の要素の細かい読み方（HTML に戻る入り口の中で開いた HTML の要素を閉じる閉じタグ・外来の要素の中の閉じタグが外の HTML の要素を閉じる形・空行の後ろに続く入り口の中の Markdown のブロック・段落の中の強調の閉じる側の細かい規則）・種類 3〜5 の HTML のブロックの中身（ブラウザではコメントになる）・引用とリストの入れ子・リストの項目の中の字下げのコード・ここに挙げたほかの段落の切れ方） | 見えない行として外すのは、コードフェンス・行頭とリストの項目の頭と引用の頭で開く HTML コメント（`-->` を含む行まで）・段落の途中で開いて同じ段落で閉じるコメント・段落の後でない 4 文字以上の字下げの行だけ（#1687）と、行をまたぐ生の HTML のタグの中の行（段落の中は CommonMark のタグの形（閉じタグは属性を持たない）、HTML のブロックを始める行のタグは `=` の後ろの引用符の値を除いて最初の `>` まで（閉じなければブロックの終わりまで——ブラウザは空行の後ろもタグの中と読むが、そこは読まない）。タグを閉じた行は `>` の後ろから読む）と、HTML のブロックを始める行とタグを閉じた行の残りで開く `<!--` の後ろの `-->` を含む行まで（空行をまたぐ。#1721）。ただしそこで開いた中身が文字の `<script>`・`<style>`・`<textarea>`・`<iframe>`・`<title>`・`<noframes>`（`<svg>`・`<math>` を同じ行で開いた後ろを除く）の中の `<!--` は開かず、`<textarea>` のほかは閉じタグが後ろの行ならその間の行を見えない行として外す（閉じタグは空行の後ろも文書の終わりまで探し、無ければ文書の終わりまで外す。閉じタグが HTML のブロックの後ろなら、その行の残りはその行のブロックが HTML のブロックならブラウザの読み方、そうでなければ段落の読み方。`<textarea>` は中身が見えるので行の残りだけ。外来の要素は開いた名前を積み、閉じタグは積んだ名前だけを下ろす。#1759）。行の間では、開いたままの `<textarea>`（段落・見出し・リストの項目の中で開いたものも）を閉じタグまで空行もまたいで持ち越し、その間の行は見える文字として読む（タグ・コメント・柵を開かない）。外来の要素の積み上げも持ち越し（`<title>`・`<desc>`・`<foreignObject>`・MathML の字句の要素も積み、その直下は HTML の読み方）、HTML に戻すタグ（`<p>`・`<div>` など・属性つきの `<font>`）と、段落の中の Markdown のインライン（コード・強調・画像・行末の改行）と、Markdown のブロックの境目（段落・見出し・リストの項目と引用の閉じ、空行の後ろの Markdown のブロック・柵・字下げのコードの開き）は入り口まで閉じる。HTML のブロックの後ろの HTML のブロックは閉じない。種類 1〜5 の HTML のブロックは終える行（`</script>`・`-->`・`?>`・`>`・`]]>` を含む行）まで空行もまたいで続き、その次の行から新しいブロック。`<textarea>` を閉じた行の残りは、開いた行から空行と段落を切る行をたどって決めたブロックの読み方で読む。SVG の `<title>`・`<desc>` の中で開いた `<textarea>` の中の行は描かれないので読まない。段落・見出し・リストの項目の中で開いた `<textarea>` でない中身が文字のタグ（中身は描かれない）は、閉じタグまで（Markdown のブロックの境目も越えて）下の描かれない範囲と同じに持ち越す（#1800）。`<xmp>`・`<plaintext>` は `<textarea>` と同じに持ち越す（`<plaintext>` は文書の終わりまで）。`<noembed>`・`<noscript>`・`<template>`（外来の要素の外。中身は描かれない）は、同じ名前の閉じタグ（文字の並びで探す）まで空行もまたいで持ち越し、その間の行を見えない行として外す（閉じた行の残りは `<textarea>` を閉じた行と同じ読み方。段落の中でコメントを閉じた行の残りで開いたものも持ち越す。#1800）。段落の中のインラインのリンクのリンク先と題（`[a](<svg>)`・`[a](x<svg>)`・`[a](x "<svg>")`。同じ行でまだ閉じていない `[`——エスケープ・コード・タグ・自動リンクの中を除き、中でリンクを作った `[` は無効——を閉じる `]` の後ろが `(リンク先 題)` で閉じる形）はタグと読まない（#1800）。リストの項目・引用の中身の見出し・柵は 1 行で終わるブロック、中身の HTML のブロックはリストの項目なら中身の字下げの行、引用なら `>` の行だけが続く。種類 2〜5 の HTML のブロックも段落を切る。同じ段落に `-->` の無い段落の中の `<!--` は文字で、その後ろのタグも数える。強調は同じ行に閉じる側があるときだけ、画像は `![…](` の形だけを数える。外来の要素の直下（文字を描く `<text>` などと入り口の `<foreignObject>`・MathML の字句の要素の外）の行は描かれないので読まない（#1786）。段落が切れるとみなすのは、空行と、見出し・setext の下線・区切りの線（空白を挟んでよい）・柵・空でないリストの項目（番号は 1）・引用・行頭の `<!--`・段落を切れる HTML のブロック（種類 1 は開きのタグの後ろが空白・`>`・行末、種類 6 は空白・`>`・`/>`・行末。種類 2 は行頭の `<!--`）の行。閉じの `-->` を含む行はコメントの中として読み飛ばす |
| **頁の見た目**（テーマ・描画キットの部品の形） | 描画キットは参照の実装で、表の色・枠・影・文字の組をそのまま当てるだけ |
"""

from __future__ import annotations

import contextlib
import csv
import fnmatch
import html
import html.parser
import importlib.util
import io
import json
import logging
import os
import posixpath
import re
import shutil
import string
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parent
sys.dont_write_bytecode = True  # 検査と spec-loop を読み込むときに `__pycache__` を書かない

log = logging.getLogger("mkdocs.hooks.design_system_pages")

# ---- `references/outputs.md` の「ドキュメントのサイト」の写し
SITE_DIR = "design-system"  # サイトの中の置き場所
WORK_DIR = "build/design-system"  # ガイドのリポジトリの根からの作業場所（コミットしない）
SITE_MARKER = ".design-system-site"
INDEX_PAGE, TOKENS_PAGE, COMPONENTS_PAGE, PATTERNS_PAGE, RULES_PAGE, CHANGES_PAGE, QA_PAGE = (
    "index.md", "tokens.md", "components.md", "patterns.md", "rules.md", "changes.md", "qa.md")
COMPONENT_DIR, PATTERN_DIR, PROFILES_DIR = "components", "patterns", "profiles"
UNDECIDED_MARK = "⚠️"
UNREFLECTED_MARK = "⚠️ 未反映"
CHANGED_MARK = "🔶"
RELEASE_TAG = "release-v{}"
TAG_SERIES_KEY = "profile のタグ:"  # ガイドの `CLAUDE.md` の行: `profile のタグ: <名前> <接頭辞>`
ENV_PAGES = "DESIGN_SYSTEM_PAGES"
ENV_AT = "DESIGN_SYSTEM_AT"
PAGES_OFF, PAGES_PUBLIC = "off", "public"
DEPLOY_COMMANDS = ("gh-deploy",)

MARKER_TEXT = "# design-system のサイトの頁の作業場所の印（build-site.py が書く。手で書かない）\n# このディレクトリの全部を生成器が作り直す\n"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Stop(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


class Result:
    def __init__(self) -> None:
        self.root: Path | None = None
        self.files: list[str] = []  # `build/design-system/` からのパス（印を除く）
        self.checks: list[tuple[str, str, str, str]] = []  # (どの索引の行か, リンク, サイトの中の src_uri, 節)
        self.report = ""


# ---- 小さな道具

def git(root: Path, *args: str, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=env, timeout=120)


def esc(text: str) -> str:
    """表のセルに入れる文字列——HTML の特別な文字・`|`・改行を書き換える。"""
    text = html.escape(text.strip(), quote=False).replace("|", "&#124;")
    return re.sub(r"\r\n|[\r\n]", "<br>", text)


def rel(target: str, page: str) -> str:
    """頁（`build/design-system/` からのパス）から、同じ所の別の頁へのリンク。"""
    return posixpath.relpath(target, posixpath.dirname(page) or ".")


def shift_headings(text: str) -> str:
    """散文の見出しを 1 段下げる（頁の題の下に入れる）。コードフェンスの中は変えない。"""
    out, fence = [], None
    for line in text.splitlines():
        m = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if m:
            if fence is None:
                fence = m.group(1)[0]
            elif m.group(1)[0] == fence:
                fence = None
        if fence is None and re.match(r" {0,3}#{1,5}(?:[ \t]|$)", line):
            line = "#" + line.lstrip(" ")
        out.append(line)
    return "\n".join(out)


class IdParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()

    def handle_starttag(self, tag, attrs) -> None:
        for name, value in attrs:
            if name == "id" and value is not None:
                self.ids.add(value)


def html_ids(text: str) -> set[str]:
    parser = IdParser()
    parser.feed(text)
    return parser.ids


def missing_anchors(checks: list[tuple[str, str, str, str]], pages: dict[str, str | None]) -> list[str]:
    """索引の行のリンクがサイトの頁と見出しの id に当たらないもの。`pages` はサイトの中の src_uri → 頁の HTML（無ければ None）。"""
    problems = []
    for where, link, target, anchor in checks:
        page = pages.get(target)
        if page is None:
            problems.append(f"{where} のリンク {link}: サイトに頁 {target} が無い")
            continue
        if anchor and not ({anchor, unquote(anchor)} & html_ids(page)):
            problems.append(f"{where} のリンク {link}: サイトの頁 {target} に見出しの id #{unquote(anchor)} が無い"
                            "（ガイドの mkdocs.yml の toc の slugify を pymdownx.slugs.slugify(case=\"lower\") にして GitHub と揃える——references/outputs.md）")
    return problems


# ---- 頁を作る

# 柵のほかに段落を切る行（CommonMark の近似。#1687）——見出し・setext の下線・区切りの線（空白を挟んでよい——#1721）・空でないリストの項目（番号は 1 だけが段落を切る）・引用・
# 段落を切れる HTML のブロック（種類 1・2・6。`<span>` などの種類 7 は切らない）。種類 1 は開きのタグだけで後ろが空白・`>`・行末、種類 6 は後ろが空白・`>`・`/>`・行末（#1721）
HTML_BLOCK_TAGS = ("address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|"
                   "fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|"
                   "optgroup|option|p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul")
HTML_BLOCK = r"<(?:script|pre|style|textarea)(?:[ \t>]|$)|</?(?:" + HTML_BLOCK_TAGS + r")(?:[ \t>]|/>|$)"
HTML_BLOCK_START = re.compile(r" {0,3}(?:" + HTML_BLOCK + ")", re.IGNORECASE)  # 段落を切れる HTML のブロック（種類 1・6）を始める行
PARAGRAPH_BREAK = re.compile(r" {0,3}(#{1,6}(\s|$)|=+\s*$|-+\s*$|(-[ \t]*){3,}$|(\*[ \t]*){3,}$|(_[ \t]*){3,}$|[-*+][ \t]+\S|0{0,8}1[.)][ \t]+\S|>|<!--|" + HTML_BLOCK + ")", re.IGNORECASE)
# 生の HTML のタグ（CommonMark）——閉じタグは属性を持たない
HTML_TAG = re.compile(r"</[A-Za-z][A-Za-z0-9-]*\s*>|<[A-Za-z][A-Za-z0-9-]*(?:\s+[A-Za-z_:][A-Za-z0-9_.:-]*(?:\s*=\s*(?:[^\s\"'=<>`]+|'[^']*'|\"[^\"]*\"))?)*\s*/?>")
class _TagEnd:
    def __init__(self, end: int) -> None:
        self._end = end

    def end(self) -> int:
        return self._end


class _BrowserTag:
    """HTML のブロックの中のタグ（ブラウザの字句の読み方の近似。#1721）——`HTML_TAG` と同じく `match(text, i)` で読む。
    名前の後ろは、属性の名前（1 文字目の `=` は名前の文字）の後ろの `=` に続く引用符の値を除いて最初の `>` まで。
    閉じなければ（引用符の値が閉じなくても）読む範囲の終わりまでタグの中。正規表現にしないのは、閉じないタグで遅くならないため（1 文字ずつ 1 度だけ読む）。"""

    START = re.compile(r"</?[A-Za-z]")
    SPACE = " \t\n\f"
    # 中身が文字のタグ（#1759）——開きのタグの後ろは同じ名前の閉じタグ（`</名前` の後ろが空白・`/`・`>`・行末）までタグもコメントも開かない
    RAW_TEXT = re.compile(r"<(script|style|textarea|iframe|title|noframes)(?=[ \t\n\f/>]|$)", re.IGNORECASE)
    # 外来の要素（#1759）——`<svg>`・`<math>` の中の `<title>`・`<style>`・`<script>` は中身が文字でない
    FOREIGN = re.compile(r"<(/?)(svg|math)(?=[ \t\n\f/>]|$)", re.IGNORECASE)
    # 外来の要素の中で積む要素（#1786）——文字を描く要素（`TEXT_NAMES`）と、HTML の読み方に戻る入り口（`INTEGRATION`。HTML に戻すタグで閉じない。
    # SVG の `<title>`・`<desc>` は入り口だが文字を描かない）。SVG の要素は SVG の中で、MathML の要素は MathML の中でだけ数える
    SVG_NAMES = ("text", "tspan", "textpath", "foreignobject", "title", "desc")
    MATH_NAMES = ("mi", "mo", "mn", "ms", "mtext")
    TEXT_NAMES = ("text", "tspan", "textpath", "foreignobject", *MATH_NAMES)
    INTEGRATION = ("foreignobject", "title", "desc", *MATH_NAMES)
    TEXT_IN_FOREIGN = re.compile(r"<(/?)(" + "|".join(SVG_NAMES + MATH_NAMES) + r")(?=[ \t\n\f/>]|$)", re.IGNORECASE)
    # 外来の要素の中で HTML に戻すタグ（HTML の仕様の "breakout"。#1786）——開いている外来の要素を、HTML の読み方に戻る入り口まで閉じる。`<font>` の属性による形は見ない
    # 中身が見える文字のタグ（#1786）——`<textarea>` と同じに、閉じタグまで（`<plaintext>` は文書の終わりまで）空行もまたいで見える文字として持ち越す
    VISIBLE_RAW = re.compile(r"<(xmp|plaintext)(?=[ \t\n\f/>]|$)", re.IGNORECASE)
    # 中身が描かれないタグ（#1800）——`<noembed>`・`<noscript>`（スクリプトが効くブラウザ）の中身は文字で、`<template>` の中身は文書に描かれない。
    # 閉じタグ（文字の並びで探す）まで空行もまたいで持ち越し、中の行の宣言を読まない
    HIDDEN = re.compile(r"<(noembed|noscript|template)(?=[ \t\n\f/>]|$)", re.IGNORECASE)
    # 持ち越す範囲のうち中身が見えるもの（ほかの持ち越す範囲——描かれない範囲と段落の中で開いた中身が文字のタグ——の中の行は読まない。#1800）
    SHOWN_NAMES = ("textarea", "xmp", "plaintext")
    FONT = re.compile(r"<font(?=[ \t\n\f/>])[^>]*?[ \t\n\f](?:color|face|size)[ \t\n\f]*=", re.IGNORECASE)  # 属性で HTML に戻す `<font>`
    BREAKOUT = re.compile(r"<(?:/(?:br|p)|b|big|blockquote|body|br|center|code|dd|div|dl|dt|em|embed|head|h[1-6]|hr|i|img|li|listing|menu|meta|nobr|ol|p|pre|ruby|s|small|span|"
                          r"strong|strike|sub|sup|table|tt|u|ul|var)(?=[ \t\n\f/>]|$)", re.IGNORECASE)

    def foreign(self, text: str, i: int, end: int, opened: list[str]) -> list[str]:
        """`text[i:end]` のタグを読んだ後ろの、開いている外来の要素の名前の積み上げ（`opened` は読む前）。`<svg>`・`<math>` は積み、
        閉じタグは積み上げにある名前だけをその名前まで下ろし（無ければ読み飛ばす——`<math>` の中の `</svg>` は閉じない）、`<svg/>` は開いてすぐ閉じるので積まない（#1759）。"""
        tag = self.FOREIGN.match(text, i)
        if tag is None and opened:
            return self.inside(text, i, end, opened)
        if tag is None or text.startswith("/>", end - 2):
            return opened
        name = tag.group(2).lower()
        if not tag.group(1):
            return [*opened, name]
        return opened[:len(opened) - 1 - opened[::-1].index(name)] if name in opened else opened

    def space(self, opened: list[str]) -> str:
        """積み上げのいちばん内側の外来の要素の名前空間（`svg` か `math`）——外来の要素の中で開いた `<svg>`・`<math>` は、入り口の中でなければ外側の名前空間のまま。"""
        ns = opened[0]
        for k in range(1, len(opened)):
            if opened[k] in ("svg", "math") and opened[k - 1] in self.INTEGRATION:
                ns = opened[k]
        return ns

    def inside(self, text: str, i: int, end: int, opened: list[str]) -> list[str]:
        """外来の要素の中の `<svg>`・`<math>` でないタグ（#1786）。HTML に戻す入り口（`<foreignObject>`・`<title>`・`<desc>`・MathML の字句の要素）の外なら、
        HTML に戻すタグは入り口まで閉じ、文字を描く要素（`<text>` など）と入り口は積む。閉じタグは積み上げにある名前だけをその名前まで下ろす。"""
        if opened[-1] not in self.INTEGRATION and (self.BREAKOUT.match(text, i) or self.FONT.match(text, i, end)):
            return self.breakout(opened)
        tag = self.TEXT_IN_FOREIGN.match(text, i)
        if tag is None or text[end - 2:end] == "/>":
            return opened
        low = tag.group(2).lower()
        if not tag.group(1):
            return opened if opened[-1] in self.INTEGRATION or (low in self.SVG_NAMES) != (self.space(opened) == "svg") else [*opened, low]
        if low not in opened:
            return opened
        return opened[:max(k for k, x in enumerate(opened) if x == low)]

    def breakout(self, opened: list[str]) -> list[str]:
        """HTML に戻すタグを読んだ後ろの積み上げ——HTML に戻る入り口まで閉じる（#1786）。"""
        while opened and opened[-1] not in self.INTEGRATION:
            opened = opened[:-1]
        return opened

    def in_foreign(self, opened: list[str]) -> bool:
        """外来の要素の読み方の中か（#1786）——HTML に戻る入り口（`<foreignObject>`・`<title>`・`<desc>`・MathML の字句の要素）の直下は HTML の読み方。"""
        return bool(opened) and opened[-1] not in self.INTEGRATION

    def shows_text(self, opened: list[str]) -> bool:
        """開いている外来の要素の中の文字が描かれるか（#1786）——外来の要素の外か、文字を描く要素の中。`<svg>`・`<math>` の直下の文字は描かれない。"""
        return not opened or opened[-1] in self.TEXT_NAMES

    def visible_end(self, text: str, n: int, name: str, end: int) -> tuple[int, str]:
        """`<xmp>`・`<plaintext>` を読んだ後ろの、行（`text[:n]`）の中の閉じタグの位置と、行の終わりで開いたままの名前（閉じれば空。#1786）。"""
        found = None if name == "plaintext" else re.compile(rf"</{name}(?=[ \t\n\f/>]|$)", re.IGNORECASE).search(text, end, n)
        return (found.start(), "") if found else (max(n, end), name)

    def raw_text_end(self, text: str, n: int, i: int, end: int) -> int | None:
        """`text[i:end]` が中身が文字のタグを開くなら、その閉じタグの位置。開かなければ None（#1759）。
        `<textarea>` は中身が見えるので行（`text[:n]`）の中だけを探し、無ければ行の長さ（開きのタグが行をまたぐならそのタグの終わり）。
        ほかは後ろの行（`text[n + 1:]`。空行の後ろも文書の終わりまで——ブラウザは空行の後ろも中身と読む）まで探し、無ければ `text` の長さ
        ——行の長さを越える位置は、呼ぶ側が行をまたぐタグと同じに読む（間の行は見えない）。"""
        name = self.RAW_TEXT.match(text, i)
        if name is None:
            return None
        close = re.compile(rf"</{name.group(1)}(?=[ \t\n\f/>]|$)", re.IGNORECASE)
        if name.group(1).lower() == "textarea":
            found = close.search(text, end, n)
            return found.start() if found else max(n, end)
        found = close.search(text, end)
        return found.start() if found else len(text)

    def match(self, text: str, i: int) -> _TagEnd | None:
        if not self.START.match(text, i):
            return None
        j, n = i + 2, len(text)
        while j < n and text[j] not in self.SPACE + "/>":  # タグの名前
            j += 1
        while j < n:
            if text[j] == ">":
                return _TagEnd(j + 1)
            if text[j] in self.SPACE + "/":
                j += 1
                continue
            j += 1  # 属性の名前の 1 文字目（`=`・引用符も名前の文字）
            while j < n and text[j] not in self.SPACE + "/>=":
                j += 1
            k = j
            while k < n and text[k] in self.SPACE:
                k += 1
            if k < n and text[k] == "=":  # 属性の値
                k += 1
                while k < n and text[k] in self.SPACE:
                    k += 1
                if k < n and text[k] in "\"'":
                    close = text.find(text[k], k + 1)
                    if close < 0:
                        return _TagEnd(n)  # 引用符の値が閉じない
                    j = close + 1
                else:
                    while k < n and text[k] not in self.SPACE + ">":
                        k += 1
                    j = k
        return _TagEnd(n)  # タグが閉じない


BROWSER_TAG = _BrowserTag()
# 型 7 の HTML のブロックを始める行（CommonMark）——行に 1 つの開きか閉じのタグだけ（`script`・`style`・`pre`・`textarea` のほか）。段落の途中では始まらない（#1786）
HTML_BLOCK_TYPE7 = re.compile(r" {0,3}(?!</?(?:script|style|pre|textarea)(?:[\s/>]|$))(?:" + HTML_TAG.pattern + r")[ \t]*", re.IGNORECASE)
EMPHASIS = re.compile(r"[*_]+(?=[^\s*_])")  # 強調を開きうる `*`・`_` の並び（後ろが空白でない。#1786）
IMAGE = re.compile(r"!\[[^\]]*\]\(")  # 画像（`<img>` を描く）
# リンクの後ろ半分（`](リンク先 "題")`。CommonMark のインラインのリンク。#1800）——リンク先（角括弧で書いたもの・括弧の釣り合う裸のもの）と題の中の `<…>` はタグでない。
# 行をまたぐリンクは見ない
LINK_DEST = re.compile(r"\]\([ \t]*(?:<(?:[^<>\n\\]|\\.)*>|(?:(?:[^\s()<\\]|\\.|\((?:[^\s()\\]|\\.)*\))(?:[^\s()\\]|\\.|\((?:[^\s()\\]|\\.)*\))*)?)"
                       r"(?:[ \t]+(?:\"(?:[^\"\n\\]|\\.)*\"|'(?:[^'\n\\]|\\.)*'|\((?:[^()\n\\]|\\.)*\)))?[ \t]*\)")
AUTOLINK = re.compile(r"<[A-Za-z][A-Za-z0-9.+-]{1,31}:[^\x00-\x20<>]*>")  # 自動リンク（CommonMark。角括弧より強い——中の `[`・`]` は数えない。#1800）


def emphasis_opens(line: str, i: int) -> bool:
    """`line[i]` から強調が開くか（近似。#1786）——開く側の並びの後ろが空白でなく（`_` は前が英数字でない）、同じ行に閉じる側（前が空白でない同じ文字）がある。"""
    run = EMPHASIS.match(line, i)
    if run is None or line[i] == "_" and i > 0 and line[i - 1].isalnum():
        return False
    return re.compile(rf"(?<=[^\s{re.escape(line[i])}]){re.escape(line[i])}").search(line, run.end()) is not None
# 種類 1〜5 の HTML のブロックを始める行と、そのブロックを終える行が含むもの（CommonMark）——終えた行の次の行からは新しいブロック（#1786）
COMMENT_END = re.compile("-->")
HTML_BLOCK_ENDS = ((re.compile(r" {0,3}<(?:script|pre|style|textarea)(?=[ \t>]|$)", re.IGNORECASE), re.compile(r"</(?:script|pre|style|textarea)>", re.IGNORECASE)),
                   (re.compile(r" {0,3}<!--"), COMMENT_END), (re.compile(r" {0,3}<\?"), re.compile(r"\?>")),
                   (re.compile(r" {0,3}<!\[CDATA\["), re.compile(r"\]\]>")), (re.compile(r" {0,3}<![A-Za-z]"), re.compile(">")))


def block_end(line: str) -> re.Pattern | None:
    """`line` が種類 1〜5 の HTML のブロックを始めるなら、そのブロックを終える行が含むもの（無ければ None）。"""
    return next((end for begin, end in HTML_BLOCK_ENDS if begin.match(line)), None)


class _Carry:
    """行の間で持ち越す、ブラウザの読み方の状態（#1786）——開いたままの `<textarea>`（中身は見える文字。閉じタグまで空行もまたぐ）と描かれない範囲（#1800）・
    開いている外来の要素の名前の積み上げ。"""

    def __init__(self) -> None:
        self.foreign: list[str] = []
        # 閉じタグまで持ち越すタグの名前——中身が見える文字のタグ（`textarea`・`xmp`・`plaintext`）か、中身が描かれないタグ（`noembed`・`noscript`・`template` と、
        # 段落の中で開いた `<textarea>` でない中身が文字のタグ。#1800）
        self.textarea = ""
        self.html = True  # いまの行が HTML のブロックの中か（段落の中なら Markdown のインラインが外来の要素を閉じる）

    def breakout(self) -> None:
        """Markdown が描くブロックの境目のタグ（段落・見出し・リスト・引用・コードの開きと閉じ——どれも HTML に戻すタグ）を読んだ後ろ。
        外来の要素は HTML に戻る入り口（`<title>` など）まで閉じる（#1786）。"""
        self.foreign = BROWSER_TAG.breakout(self.foreign)


def fence_mark(line: str) -> re.Match | None:
    """コードフェンスを開く行か（CommonMark: 3 つ以上の ` か ~。` の柵の情報文字列に ` を含む行は柵でない）。"""
    mark = re.match(r" {0,3}(`{3,}|~{3,})(.*)$", line)
    return mark if mark and not (mark.group(1)[0] == "`" and "`" in mark.group(2)) else None


def unclosed_comment(line: str, rest: str = "", tag: re.Pattern | _BrowserTag = HTML_TAG, tail: str = "",
                     carry: _Carry | None = None) -> tuple[int | None, int]:
    """行の中で閉じていない `<!--` の位置（無ければ None）と、読み終えた位置。CommonMark の読み方で、インラインコード（同じ長さのバッククォートの対。
    対の無いバッククォートは文字）・バックスラッシュでエスケープした文字・生の HTML のタグの中の `<!--` は開かず、コメントの中のバッククォートはコードでない（#1687）。
    生の HTML のタグ（`tag` の形）は、同じ段落か HTML のブロックの後ろの行 `rest`（改行でつなぐ）へまたいでよい——またいだタグの属性の中の `<!--` も開かず、
    読み終えた位置は行の長さを越える（呼ぶ側はタグを閉じた行の `>` の後ろから読む。#1721）。
    中身が文字のタグ（`tag` がブラウザの読み方のとき）の閉じタグは `rest` の後ろの `tail`（HTML のブロックの後ろの文書の終わりまでの行）まで探す（#1759）。
    `carry` を渡せば、前の行から持ち越した状態から読み始め、行の終わりの状態——開いている外来の要素の積み上げ（段落の読み方のタグも数える）・
    閉じタグまで持ち越すタグ（`<textarea>` と描かれない範囲。#1800）——を書き戻す（#1786）。"""
    text = f"{line}\n{rest}" if rest else line
    whole = f"{text}\n{tail}" if tail else text
    # foreign: 開いている外来の要素（`<svg>`・`<math>`）の名前の積み上げ（#1759。前の行から持ち越したものから——#1786）
    i, foreign, textarea = 0, list(carry.foreign) if carry else [], ""
    # openers: 段落の中の、同じ行でまだ閉じていない `[`（"link"）・`![`（"image"）と、中でリンクを作ったので無効になった `[`（"dead"）の積み上げ
    # （エスケープ・コード・タグ・自動リンクの中を除く。CommonMark のリンクの中にリンクは作らない。#1800）
    openers: list[str] = []
    # markdown: 段落の中（HTML のブロックの中でない）——Markdown のインラインのコード・強調・画像は `<code>`・`<em>`・`<strong>`・`<img>` を描き、
    # どれも HTML に戻すタグなので開いている外来の要素を入り口まで閉じる（#1786）
    markdown = carry is not None and not carry.html
    while i < len(line):
        if line[i] == "\\" and i + 1 < len(line) and line[i + 1] in string.punctuation:
            i += 2
        elif line[i] == "`":
            run = len(line) - i - len(line[i:].lstrip("`"))
            close = re.compile(rf"(?<!`)`{{{run}}}(?!`)").search(line, i + run)
            i = close.end() if close else i + run
            if close and markdown:
                foreign = BROWSER_TAG.breakout(foreign)
        elif markdown and foreign and (emphasis_opens(line, i) or IMAGE.match(line, i)):
            foreign = BROWSER_TAG.breakout(foreign)  # 強調か画像を開く（閉じる側は探さない——近似）
            i += 1
        elif markdown and (auto := AUTOLINK.match(line, i)):
            i = auto.end()
        elif markdown and line[i] == "[":
            openers.append("image" if line.startswith("!", i - 1) and not line.startswith("\\", i - 2) else "link")
            i += 1
        elif markdown and line[i] == "]" and openers:
            kind = openers.pop()
            link = None if kind == "dead" else LINK_DEST.match(line, i)
            i = link.end() if link else i + 1  # 段落の中のリンクのリンク先と題の `<…>` はタグでない（#1800）
            if link and kind == "link":
                openers = ["dead" if k == "link" else k for k in openers]
        elif (raw := tag.match(text, i)) is not None:
            opened = i
            i = raw.end()  # 生の HTML のタグの属性の中の `<!--` は開かない
            close, outer = None, foreign  # outer: このタグを読む前の積み上げ——タグはその読み方で読む（`<svg>` の中の `<title>` は SVG の要素）
            if isinstance(tag, _BrowserTag):
                foreign = tag.foreign(text, opened, i, foreign)
                close = None if tag.in_foreign(outer) else tag.raw_text_end(whole, len(line), opened, i)
                # 行の中で閉じない `<textarea>`・`<xmp>`・`<plaintext>` は次の行へ持ち越す（#1786）
                if not tag.in_foreign(outer) and (vis := tag.VISIBLE_RAW.match(text, opened) or tag.HIDDEN.match(text, opened)):
                    close, textarea = tag.visible_end(text, len(line), vis.group(1).lower(), i)  # 描かれない範囲も同じに持ち越す（#1800）
                else:
                    textarea = "textarea" if close is not None and close >= len(line) and tag.RAW_TEXT.match(text, opened).group(1).lower() == "textarea" else ""
            else:
                foreign = BROWSER_TAG.foreign(text, opened, i, foreign)  # 段落の読み方のタグも外来の要素を数える——次の行へ持ち越す（#1786）
                # 段落の中で開く中身が文字のタグ（#1786）も、閉じタグまで（Markdown のブロックの境目も越えて）持ち越す——`<textarea>`・`<xmp>`・`<plaintext>` の中身は見える文字、
                # ほか（`<script>` など・`<noembed>`・`<noscript>`・`<template>`）は描かれない範囲（#1800）
                if not BROWSER_TAG.in_foreign(outer) and (vis := BROWSER_TAG.VISIBLE_RAW.match(text, opened) or BROWSER_TAG.HIDDEN.match(text, opened)
                                                          or BROWSER_TAG.RAW_TEXT.match(text, opened)):
                    close, textarea = BROWSER_TAG.visible_end(text, len(line), vis.group(1).lower(), i)
            if close is not None:
                i = close  # 中身が文字のタグの中の `<!--` も開かない——閉じタグが後ろの行なら、間の行は見えない（#1759）
        elif line.startswith("<!--", i):
            end = line.find("-->", i + 2)  # `<!-->`・`<!--->` も閉じたコメント（CommonMark 0.31）
            if end < 0:
                if carry is not None:
                    carry.foreign, carry.textarea = foreign, ""
                return i, i
            i = end + 3
        else:
            i += 1
    if markdown and re.search(r"(?: {2,}|\\)$", line):
        foreign = BROWSER_TAG.breakout(foreign)  # 段落の中の改行の `<br>`（行末の 2 つ以上の空白かバックスラッシュ）
    if carry is not None:
        carry.foreign, carry.textarea = foreign, textarea
    return None, i


def declare(line: str, found: dict[str, str]) -> None:
    """見える行が系列の宣言（`profile のタグ: <名前> <接頭辞>`）なら `found` に足す。"""
    m = re.fullmatch(rf" {{0,3}}{re.escape(TAG_SERIES_KEY)}\s*(\S+)\s+(\S+)\s*", line)
    if m:
        found[m.group(1)] = m.group(2)


def following(lines: list[str], i: int, quote: bool, block: bool) -> list[tuple[int, int, str]]:
    """`lines[i]` と同じ段落（`block` なら同じ HTML のブロック——空行の前まで）の後ろの行を `(行, 行の中の頭の位置, 中身)` で並べる（#1687・#1721）。
    段落は空行と、段落を切る行（見出し・setext の下線・区切りの線・柵・リストの項目・引用・行頭の `<!--`・HTML のブロック）の前で終わる。
    引用の中の段落（`quote`）は行の頭の `>` を外して読む。"""
    out = []
    for j in range(i + 1, len(lines)):
        head = re.match(r" {0,3}> ?", lines[j]) if quote else None
        nxt = lines[j][head.end():] if head else lines[j]
        if not nxt.strip() or not block and (fence_mark(nxt) or PARAGRAPH_BREAK.match(nxt)):
            break
        out.append((j, head.end() if head else 0, nxt))
    return out


class Site:
    def __init__(self, chk, checker, builder, dv, vm, ep, *, root: Path, src_root: Path, canon: Path, at: tuple[str, str] | None,
                 docs_dir: str, directory_urls: bool) -> None:
        self.chk, self.checker, self.builder, self.dv, self.vm, self.ep = chk, checker, builder, dv, vm, ep
        self.root, self.src_root, self.canon, self.at = root, src_root, canon, at
        self.docs_dir = docs_dir.strip("/")
        self.directory_urls = directory_urls
        self.whole = checker.whole
        self.raw = {path: self.whole.tables[path] for path in chk.TABLES}
        self.settings = checker.settings
        self.name = builder.name
        self.display = self.display_name() or self.name
        self.modes = self.settings.get("modes") or []
        self.n = len(checker.version_list)
        qa = checker.qa
        self.qa_mod = qa
        self.shared = {no: row for no, row in self.whole.qa.items() if not qa.is_internal_number(no)}
        all_qa = {**self.whole.qa, **self.whole.internal}
        self.unreflected = {no for no, row in all_qa.items() if not qa.is_internal_number(no)
                            and row.get("回答", "").strip() not in ("", qa.NO_ANSWER) and row.get("状態") not in qa.REFLECTED}
        internal = re.sub(r"\(\?P<[^>]+>", "(?:", qa.INTERNAL_NUMBER.pattern)
        shared = re.sub(r"\(\?P<[^>]+>", "(?:", qa.NUMBER.pattern)
        self.internal_re = re.compile(rf"(?<![A-Za-z0-9-]){internal}(?![0-9])")
        self.shared_re = re.compile(rf"(?<![A-Za-z0-9-]){shared}(?![0-9])")
        self.kinds = {path: kind for path, (kind, _, _) in vm.DESIGN_TABLES.items()}
        self.diffs = {}
        for k in range(1, self.n + 1):
            problems, diff = dv.compare(canon, k)
            if problems:
                raise Stop(1, f"v{k} の差分を取れない: {problems[0]}")
            self.diffs[k] = diff
        latest = self.diffs[self.n] if self.n > 1 else None
        self.latest: dict[str, dict[str, str]] = {}
        if latest is not None:
            for kind, changes in latest.changes.items():
                self.latest[kind] = {c.key: c.status for c in changes if c.status != dv.REMOVED}
        self.released = self.release_state()
        self.checks: list[tuple[str, str, str, str]] = []
        self.pages: dict[str, str] = {}

    # ---- 頁の頭

    def display_name(self) -> str:
        """設定の `表示名`（未決定の印があれば使わない）。"""
        data = self.whole.files.get(self.chk.SETTINGS)
        if data is None:
            return ""
        try:
            rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
        except (UnicodeDecodeError, csv.Error):
            return ""
        for row in rows[1:]:
            if len(row) == 2 and row[0].strip() == self.chk.DISPLAY_KEY and not self.checker.spec_exit.find_markers(row[1]):
                return row[1].strip()
        return ""

    def release_state(self) -> bool | None:
        tag = RELEASE_TAG.format(self.n)
        proc = git(self.root, "rev-parse", "-q", "--verify", f"refs/tags/{tag}", env=self.ep._child_env())
        if proc.returncode == 0:
            return True
        inside = git(self.root, "rev-parse", "--is-inside-work-tree", env=self.ep._child_env())
        return False if inside.returncode == 0 and inside.stdout.strip() == b"true" else None

    def source(self) -> str:
        if self.at is not None:
            return f"`{self.at[0]}`（{self.at[1][:12]}）の時点の木"
        head = git(self.root, "rev-parse", "HEAD", env=self.ep._child_env())
        sha = head.stdout.decode().strip()[:12] if head.returncode == 0 else ""
        return f"作業ツリー（HEAD {sha}）" if sha else "作業ツリー（git の HEAD を読めない）"

    def generator(self) -> str:
        try:
            version = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")).get("version", "?")
        except (OSError, ValueError):
            version = "?"
        return f"design-system {version}（`build-site.py`）"

    def head(self, title: str) -> list[str]:
        tag = RELEASE_TAG.format(self.n)
        if self.released:
            state = f"**v{self.n}（リリース済み）**——`{tag}` のタグがある。"
        else:
            why = "" if self.released is False else "（git の作業ツリーでないのでタグを確かめられない）"
            state = f"**v{self.n}（作業中）**{why}——承認前の内容である。案件から参照するのは `release-v<n>` のタグの時点である。"
        return [f"# {title}", "", f"> {esc(self.clean(self.display))}（`{self.name}`）の {state}",
                f"> 表の出どころ: {self.source()}・v1〜v{self.n} を重ねた全体・生成器: {self.generator()}", ""]

    # ---- セル

    def clean(self, text: str) -> str:
        if not self.internal_re.search(text):
            return text.strip()
        text = self.internal_re.sub("\0", text)
        text = re.sub(r"[、・,]\s*\0|\0\s*[、・,]", "", text)
        text = re.sub(r"[（(]\s*\0\s*[）)]", "", text)
        return text.replace("\0", "").strip()

    def qa_links(self, text: str, page: str) -> str:
        def one(m: re.Match) -> str:
            no = m.group(0)
            return f"[{no}]({rel(QA_PAGE, page)}#{no})" if no in self.shared else no
        return self.shared_re.sub(one, text)

    def cell(self, text: str, page: str) -> str:
        marked = bool(self.checker.spec_exit.find_markers(text))
        out = self.qa_links(esc(self.clean(text)), page)
        return f"{UNDECIDED_MARK} {out}" if marked else out

    def undecided(self, path: str, rows: dict[str, dict[str, str]]) -> list[str]:
        found = []
        for key, row in rows.items():
            for column in self.chk.COLUMNS[path]:
                if self.checker.spec_exit.find_markers(row.get(column, "")):
                    found.append(f"`{esc(key)}` の {column}")
        return found

    def undecided_block(self, entries: list[str]) -> list[str]:
        if not entries:
            return []
        return [f"> {UNDECIDED_MARK} **未決定のセルが {len(entries)} 個ある**——決まった値ではない（{UNDECIDED_MARK} の付いたセル）。", ">",
                *[f"> - {e}" for e in entries], ""]

    def numbers(self, text: str) -> list[str]:
        return list(dict.fromkeys(self.shared_re.findall(self.clean(text))))

    def marks(self, path: str, key: str, row: dict[str, str], page: str) -> str:
        out = []
        status = self.latest.get(self.kinds[path], {}).get(key)
        if status:
            basis = [no for no in self.numbers(row.get("根拠", "")) if no in self.shared]
            refs = "・".join(self.qa_links(no, page) for no in basis)
            out.append(f"{CHANGED_MARK} v{self.n} で{status}" + (f"（根拠: {refs}）" if refs else "（根拠の Q&A なし）"))
        late = [no for column in self.chk.COLUMNS[path] for no in self.numbers(row.get(column, "")) if no in self.unreflected]
        if late:
            out.append(f"{UNREFLECTED_MARK} " + "・".join(self.qa_links(no, page) for no in dict.fromkeys(late)))
        return "<br>".join(out)

    def table(self, head: list[str], rows: list[list[str]]) -> list[str]:
        return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *["| " + " | ".join(r) + " |" for r in rows], ""]

    # ---- トークン

    def swatch(self, key: str) -> str:
        name, _, mode = key.partition(self.chk.MODE_MARK)
        decided = self.checker.rows[self.chk.TOKENS]
        row = decided.get(key, {})
        if row.get("種類") != self.chk.COLOR:
            alias = self.chk.cell_alias(row.get("種類"), row.get("値", "")) if row.get("値") else None
            if alias:
                value = self.checker.resolve(decided, name, mode or None)
                return f"= {esc(value)}" if value is not None else ""
            return ""
        value = self.checker.resolve(decided, name, mode or None)
        if value is None or not self.chk.HEX.fullmatch(value):
            return ""
        box = f'<span style="display:inline-block;width:1.6em;height:1em;vertical-align:middle;border:1px solid #8888;background:{value}"></span>'
        return box + (f" {value}" if value != row.get("値") else "")

    def tokens_page(self) -> None:
        page = TOKENS_PAGE
        path = self.chk.TOKENS
        rows = self.raw[path]
        lines = self.head("トークン") + self.undecided_block(self.undecided(path, rows))
        lines += ["表（`tokens.csv`）の行から作った。`@<モード>` の行は既定でないモードの値である。", ""]
        by_layer: dict[str, list[str]] = {}
        for key, row in rows.items():
            by_layer.setdefault(row.get("層", "").strip(), []).append(key)
        for layer in list(self.chk.LAYERS) + [l for l in by_layer if l not in self.chk.LAYERS]:
            keys = by_layer.get(layer)
            if not keys:
                continue
            lines += [f"## {esc(layer) or '（層が空）'}", ""]
            body = [[self.marks(path, k, rows[k], page), f"`{esc(k)}`", self.cell(rows[k].get("種類", ""), page), self.cell(rows[k].get("値", ""), page),
                     self.swatch(k), self.cell(rows[k].get("説明", ""), page), self.cell(rows[k].get("根拠", ""), page)] for k in keys]
            lines += self.table(["印", "トークン", "種類", "値", "見本・解いた値", "説明", "根拠"], body)
        self.pages[page] = "\n".join(lines)

    # ---- 部品

    def ids_linked(self, text: str, page: str) -> str:
        out = self.cell(text, page)

        def one(m: re.Match) -> str:
            ident = m.group(0)
            if ident in self.raw[self.chk.COMPONENTS]:
                return f"[{ident}]({rel(f'{COMPONENT_DIR}/{ident}.md', page)})"
            if ident in self.raw[self.chk.PATTERNS]:
                return f"[{ident}]({rel(f'{PATTERN_DIR}/{ident}.md', page)})"
            return ident
        return re.sub(r"(?<![A-Za-z0-9\[/-])(?:CMP|PAT)-[0-9]{3,}(?![0-9])", one, out)

    def kit_path(self, page: str, file: str) -> str:
        """頁の HTML の場所から `kit/` のファイルへの相対のパス（生の HTML なので MkDocs は書き換えない）。"""
        depth = page.count("/") + (1 if self.directory_urls and posixpath.basename(page) != INDEX_PAGE else 0)
        return "../" * depth + f"kit/{file}"

    def samples(self, page: str, specs: list[tuple[str, dict[str, str]]], component: dict[str, str]) -> list[str]:
        name = component.get("名前", "").strip()
        label = self.clean(component.get("表示名", "")) or name
        if not specs or not name:
            return ["この部品の仕様の行が無いので、見本を描かない。", ""]
        cells = []
        for key, spec in specs:
            open_ = [c for c in self.chk.COLUMNS[self.chk.SPECS] if self.checker.spec_exit.find_markers(spec.get(c, ""))]
            note = f"（{UNDECIDED_MARK} 未決定の列は描かない）" if open_ else ""
            attrs = {"data-ds-sample": name, "data-ds-variation": spec.get("バリエーション", "").strip(), "data-ds-state": spec.get("状態", "").strip(),
                     "data-ds-label": label}
            attr = " ".join(f'{k}="{html.escape(v, quote=True)}"' for k, v in attrs.items())
            caption = html.escape(f"{key} {attrs['data-ds-variation']}・{attrs['data-ds-state']}{note}", quote=False)
            cells.append(f'<div style="display:inline-block;margin:0 1em 1em 0;vertical-align:top"><div {attr}></div><br><small>{caption}</small></div>')
        groups = self.modes or [None]
        out = [f'<link rel="stylesheet" href="{self.kit_path(page, "kit.css")}">', '<div class="ds-samples">']
        for mode in groups:
            mode_attr = f' data-ds-mode="{html.escape(mode, quote=True)}"' if mode else ""
            heading = f"<p><strong>モード: {html.escape(mode, quote=False)}</strong></p>" if mode else ""
            out.append(f'<div{mode_attr} style="padding:0.5em">{heading}' + "".join(cells) + "</div>")
        out += ["</div>", f'<script src="{self.kit_path(page, "kit.js")}"></script>',
                "<script>document.querySelectorAll('[data-ds-sample]').forEach(function (el) { if (el.childNodes.length) return; "
                "DesignSystemKit.render(el, el.getAttribute('data-ds-sample'), {variation: el.getAttribute('data-ds-variation'), "
                "state: el.getAttribute('data-ds-state'), label: el.getAttribute('data-ds-label')}); });</script>", ""]
        return out

    def prose(self, ident: str) -> list[str]:
        data = self.whole.files.get(f"{self.chk.DESIGN_DIR}{ident}.md")
        if data is None:
            return []
        text = data.decode("utf-8-sig", "replace")
        return ["## 説明（散文）", "", shift_headings(self.clean_prose(text)), ""]

    def clean_prose(self, text: str) -> str:
        return "\n".join(self.clean(line) if self.internal_re.search(line) else line for line in text.splitlines())

    def row_table(self, path: str, key: str, row: dict[str, str], page: str) -> list[str]:
        body = [[column, self.ids_linked(row.get(column, ""), page)] for column in self.chk.COLUMNS[path]]
        return self.table(["項目", "内容"], body)

    def components_pages(self) -> None:
        path, specs_path = self.chk.COMPONENTS, self.chk.SPECS
        rows, specs = self.raw[path], self.raw[specs_path]
        page = COMPONENTS_PAGE
        entries = self.undecided(path, rows) + self.undecided(specs_path, specs)
        lines = self.head("部品") + self.undecided_block(entries)
        body = []
        for key, row in rows.items():
            mine = [k for k, s in specs.items() if s.get("部品ID", "").strip() == key]
            mark = self.marks(path, key, row, page)
            changed = [k for k in mine if self.latest.get(self.kinds[specs_path], {}).get(k)]
            if changed:
                mark = "<br>".join(x for x in (mark, f"{CHANGED_MARK} v{self.n} で部品の仕様を変えた（{'・'.join(changed)}）") if x)
            body.append([mark, f"[{key}]({rel(f'{COMPONENT_DIR}/{key}.md', page)})", self.cell(row.get("名前", ""), page), self.cell(row.get("表示名", ""), page),
                         self.cell(row.get("項目の種類", ""), page), self.cell(row.get("目的", ""), page)])
        lines += self.table(["印", "部品ID", "名前", "表示名", "項目の種類", "目的"], body)
        self.pages[page] = "\n".join(lines)
        for key, row in rows.items():
            sub = f"{COMPONENT_DIR}/{key}.md"
            mine = [(k, s) for k, s in specs.items() if s.get("部品ID", "").strip() == key]
            title = f"{key} {self.clean(row.get('表示名', '')) or self.clean(row.get('名前', ''))}"
            lines = self.head(esc(title)) + self.undecided_block(self.undecided(path, {key: row}) + self.undecided(specs_path, dict(mine)))
            mark = self.marks(path, key, row, sub)
            lines += ([mark, ""] if mark else []) + ["## 表の行", ""] + self.row_table(path, key, row, sub)
            lines += ["## 部品の仕様", ""]
            columns = [c for c in self.chk.COLUMNS[specs_path] if c != "部品ID"]
            spec_rows = [[self.marks(specs_path, k, s, sub)] + [self.ids_linked(s.get(c, ""), sub) for c in columns] for k, s in mine]
            lines += self.table(["印"] + columns, spec_rows) if spec_rows else ["この部品の仕様の行は無い。", ""]
            lines += ["## 見本（描画キット）", ""] + self.samples(sub, mine, row)
            lines += self.prose(key)
            self.pages[sub] = "\n".join(lines)

    def patterns_pages(self) -> None:
        path = self.chk.PATTERNS
        rows = self.raw[path]
        page = PATTERNS_PAGE
        lines = self.head("パターン") + self.undecided_block(self.undecided(path, rows))
        body = [[self.marks(path, k, r, page), f"[{k}]({rel(f'{PATTERN_DIR}/{k}.md', page)})", self.cell(r.get("名前", ""), page),
                 self.cell(r.get("場面", ""), page), self.ids_linked(r.get("使う部品", ""), page)] for k, r in rows.items()]
        lines += self.table(["印", "パターンID", "名前", "場面", "使う部品"], body)
        self.pages[page] = "\n".join(lines)
        for key, row in rows.items():
            sub = f"{PATTERN_DIR}/{key}.md"
            lines = self.head(esc(f"{key} {self.clean(row.get('名前', ''))}")) + self.undecided_block(self.undecided(path, {key: row}))
            mark = self.marks(path, key, row, sub)
            lines += ([mark, ""] if mark else []) + ["## 表の行", ""] + self.row_table(path, key, row, sub) + self.prose(key)
            self.pages[sub] = "\n".join(lines)

    def rules_page(self) -> None:
        path = self.chk.RULES
        rows = self.raw[path]
        page = RULES_PAGE
        lines = self.head("規則") + self.undecided_block(self.undecided(path, rows))
        for key, row in rows.items():
            lines += [f"### {key}", ""]
            mark = self.marks(path, key, row, page)
            lines += ([mark, ""] if mark else [])
            columns = [c for c in self.chk.COLUMNS[path] if c != "規則ID"]
            lines += self.table(columns, [[self.ids_linked(row.get(c, ""), page) for c in columns]])
        if not rows:
            lines += ["規則の行は無い。", ""]
        self.pages[page] = "\n".join(lines)

    # ---- 変更履歴と Q&A

    def label(self, kind: str, change) -> str:
        value = change.after if change.after is not None else change.before
        if not isinstance(value, dict):
            return ""
        if kind == self.kinds[self.chk.SPECS]:
            return esc(self.clean(" ".join(value.get(c, "") for c in ("部品ID", "バリエーション", "状態"))))
        for column in ("表示名", "名前", "規則", "説明", "質問"):
            if value.get(column):
                return esc(self.clean(value[column]))
        return ""

    def changes_page(self) -> None:
        page = CHANGES_PAGE
        lines = self.head("変更履歴") + ["各版が前の版の時点の全体から足した・変えた・消したもの（spec-loop の `diff-versions.py` で取った）。v1 は前の版が無いので全部が追加である。", ""]
        shown = [kind for kind in self.kinds.values()] + [self.vm.KIND_QA, self.vm.KIND_FILE]
        for k in range(self.n, 0, -1):
            diff = self.diffs[k]
            lines += [f"## v{k}" + ("（前の版が無い）" if k == 1 else f"（v{k - 1} の時点との比較）"), ""]
            any_change = False
            for kind in shown:
                changes = diff.changes.get(kind, [])
                if kind == self.vm.KIND_FILE:
                    changes = [c for c in changes if c.key.startswith(self.chk.DESIGN_DIR) and not c.key.startswith(self.chk.DATA_DIR)]
                if not changes:
                    continue
                any_change = True
                counts = "・".join(f"{s} {sum(1 for c in changes if c.status == s)}" for s in self.dv.STATUSES)
                lines += [f"### {kind}（{counts}）", ""]
                for c in changes:
                    text = self.label(kind, c)
                    line = f"- {c.status} `{esc(self.clean(c.key))}`" + (f" {text}" if text else "")
                    if c.status == self.dv.REMOVED:
                        line += f"（理由: {esc(self.clean(c.reason or '')) or '書かれていない'}）"
                    lines.append(line)
                lines.append("")
            if not any_change:
                lines += ["この版で変わったものは無い。", ""]
        self.pages[page] = "\n".join(lines)

    def qa_page(self) -> None:
        page = QA_PAGE
        lines = self.head("Q&A") + ["重ねた全体の共有の Q&A 表（`shared/qa.csv`）。内部の層（`D-`）は出さない。", ""]
        columns = ["質問", "選択肢", "推奨", "回答", "状態", "反映先"]
        body = []
        for no, row in self.shared.items():
            mark = UNREFLECTED_MARK if no in self.unreflected else ""
            body.append([mark, f'<a id="{html.escape(no, quote=True)}"></a>{esc(no)}', *[self.cell(row.get(c, ""), page) for c in columns]])
        lines += self.table(["印", "No", *columns], body) if body else ["共有の Q&A の行は無い。", ""]
        self.pages[page] = "\n".join(lines)

    # ---- 手で書く profile

    def series(self) -> dict[str, str]:
        found: dict[str, str] = {}
        try:
            text = (self.src_root / "CLAUDE.md").read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return found
        lines = text.splitlines()
        fence: tuple[str, int] | None = None
        # コメントの中にいる間の終わり方（#1687）: ("block", 0) は `-->` を含む行まで（空行をまたぐ）、("upto", 行) は段落の途中で開いたコメントの閉じの行まで
        comment: tuple[str, int] | None = None
        # 行をまたぐ生の HTML のタグ（#1721）: (閉じの行, 閉じの行の `>` の後ろの位置, HTML のブロックの中か, 引用の中か)——間の行はタグの中（属性）で見えない
        tag: tuple[int, int, bool, bool] | None = None
        para = False  # 前の行が段落の行か（4 文字以上の字下げを字下げのコードと読むかを決める）
        # 前の行から持ち越す開いたままの `<textarea>` と外来の要素（#1786）と、いまのブロックの形（None: 空行の後ろで次の行からブロックが始まる・"html": HTML のブロック・
        # "para": 段落（段落を切る行で終わる——閉じの `</p>` が外来の要素を閉じる）・"single": 1 行で終わる見出しと、HTML のブロックを中身に持つリストの項目と引用
        # （閉じタグが外来の要素を閉じる）・"end": 閉じタグを含む行で終わった種類 1 の HTML のブロック（次が HTML のブロックでなければ外来の要素を閉じる））
        carry, shape, closer, ended, since, indent, item_raw = _Carry(), None, None, None, (0, False, True), 0, False  # since: `<textarea>` を開いた行・その行が HTML のブロックの中か・その中の文字が描かれるか
        for i, line in enumerate(lines):
            start, raw, quoted = 0, False, False  # 行のどこから読むか・HTML のブロックの中のタグとして読むか・引用の中か
            rest = False  # 行の残りか（閉じた位置が行頭でも、ブロックの始まりとは読まない——#1786）
            if tag is not None:
                if i < tag[0]:
                    continue  # 行をまたぐ生の HTML のタグの中（属性）は見えない
                (_, start, raw, quoted), tag, rest = tag, None, True  # タグを閉じた行は `>` の後ろから読む（宣言の形は行の全体なので読まない）
            if carry.textarea:  # 前の行で開いたままの `<textarea>` の中は、閉じタグまで空行もまたいで見える文字——タグもコメントも柵も開かない（#1786）
                shut = None if carry.textarea == "plaintext" else re.compile(rf"</{carry.textarea}(?=[ \t\n\f/>]|$)", re.IGNORECASE).search(line, start)
                if shut is None:
                    para = bool(line.strip())
                    if not start and since[2] and carry.textarea in BROWSER_TAG.SHOWN_NAMES:  # SVG の `<title>`・`<desc>` の中で開いた `<textarea>` と、描かれない範囲（#1800）は描かれない
                        declare(line, found)
                    continue
                # 閉じた行の残りは、その行の Markdown のブロックの読み方で読む——開いた行から Markdown のブロックの境目（空行・段落を切る行）をたどる
                html = since[1]
                for k in range(since[0] + 1, i + 1) if closer is None else ():  # 種類 1 の HTML のブロックの中なら閉じた行まで同じブロック
                    if not lines[k].strip():
                        html = None
                    elif html is None or html is False and PARAGRAPH_BREAK.match(lines[k]):
                        html = bool(HTML_BLOCK_START.match(lines[k]) or block_end(lines[k]) or html is None and HTML_BLOCK_TYPE7.fullmatch(lines[k]))
                if html != since[1]:
                    shape, closer = "html" if html else "para", None
                raw = bool(html)
                if re.match(r" {0,3}#{1,6}(\s|$)", line):
                    shape = "single"  # 閉じた行が見出しなら、見出しの閉じタグが外来の要素を閉じる
                start, carry.textarea, rest = shut.start(), "", True
            if comment is not None:
                kind, n = comment
                if kind == "upto" and i == n or kind == "block" and "-->" in line:
                    comment, para = None, kind == "upto"
                    # 閉じの `-->` の行の残りのタグも外来の要素を数える（行は宣言でないので読まない——#1786）
                    rest_carry = _Carry()
                    rest_carry.foreign, rest_carry.html = carry.foreign, shape in ("html", "item", "end")
                    unclosed_comment(line[line.find("-->") + 3:], tag=BROWSER_TAG if rest_carry.html else HTML_TAG, carry=rest_carry)
                    carry.foreign = rest_carry.foreign
                    if rest_carry.textarea and rest_carry.textarea not in BROWSER_TAG.SHOWN_NAMES:  # 行の残り（段落の読み方）で開いた描かれない範囲も持ち越す（#1800）
                        carry.textarea, since = rest_carry.textarea, (i, rest_carry.html, True)
                    if closer is COMMENT_END:
                        shape, closer, ended = "end", None, COMMENT_END  # 種類 2 の HTML のブロックは閉じの `-->` を含む行で終わる（#1786）
                continue  # HTML コメントの中の例は宣言でない
            mark = fence_mark(line) if not start else None
            if fence is None and mark:
                fence, para = (mark.group(1)[0], len(mark.group(1))), False
                shape = None
                carry.breakout()  # 柵の `<pre>` は外来の要素を閉じる（#1786）
                continue
            if fence is not None:
                # 閉じは同じ文字・開きの長さ以上・情報文字列なし（CommonMark）。中の短い柵や情報文字列つきの行では閉じない
                close = re.match(r" {0,3}(`{3,}|~{3,})(.*)$", line)
                if close and close.group(1)[0] == fence[0] and len(close.group(1)) >= fence[1] and not close.group(2).strip():
                    fence = None
                continue  # コードフェンスの中の例は宣言でない
            if not line.strip():
                para = False
                if closer is not None:
                    continue  # 種類 1〜5 の HTML のブロックは、終える行まで空行をまたいで続く（#1786）
                if shape not in ("html", "end"):
                    carry.breakout()  # 段落・見出し・リストの項目の閉じタグは外来の要素を閉じる（#1786）
                shape = None  # HTML のブロックの後ろは、次のブロックが Markdown のブロックなら閉じる（HTML のブロックなら開いたまま）
                continue
            if shape == "end" and ended is not COMMENT_END and not start and not rest:
                para = False  # 種類 1 の HTML のブロックの後ろの字下げの行は字下げのコード（#1786）
            if not start and not para and len(line) - len(line.lstrip(" ")) >= 4:
                carry.breakout()  # 字下げのコードの `<pre>` は外来の要素を閉じる（#1786）
                continue  # 字下げのコードの中の `<!--` はコメントを開かない（4 文字以上の字下げは宣言の形にも当たらない）
            heading = re.match(r" {0,3}#{1,6}(\s|$)", line) if not start else None
            if not start and not rest and not (shape == "item" and (re.match(r" {0,3}>", line) if indent < 0 else len(line) - len(line.lstrip(" ")) >= indent)):
                # ブロックの始まりと、段落を切る行（#1786）——前の段落の閉じの `</p>`・見出しとリストの項目と引用の閉じタグは、開いている外来の要素を閉じる。
                # リストの項目・引用の中身の HTML のブロックは、中身の字下げのある行だけが続き（後ろの行は段落の続きにならない）
                started = shape in (None, "single", "end", "item") or shape == "para" and (PARAGRAPH_BREAK.match(line) or block_end(line))
                if started:
                    html = bool(HTML_BLOCK_START.match(line) or block_end(line) or shape != "para" and HTML_BLOCK_TYPE7.fullmatch(line))
                    if shape in ("single", "para", "item") or not html:
                        carry.breakout()
                    shape, closer = "html" if html else "para", block_end(line) if html else None
                item = re.match(r" {0,3}(?:(?:[-*+]|[0-9]{1,9}[.)])[ \t]+|>[ \t]?)", line)
                if heading:
                    shape = "single"
                elif started and shape == "para" and item and (re.match(r"#{1,6}(\s|$)", line[item.end():]) or fence_mark(line[item.end():])):
                    shape = "single"  # リストの項目・引用の中身の見出しと柵（閉じタグ・`<pre>` が外来の要素を閉じる）
                elif started and shape == "para" and item and (HTML_BLOCK_START.match(line, item.end()) or HTML_BLOCK_TYPE7.fullmatch(line, item.end()) or block_end(line[item.end():])):
                    shape, indent = "item", -1 if line.lstrip(" ").startswith(">") else item.end()  # 引用の中身は `>` の行だけが続く
                    item_raw = not block_end(line[item.end():])  # 種類 2〜5（コメントなど）のほかはブラウザの読み方で読む
            if closer is not None and closer.search(line):  # 種類 1〜5 の HTML のブロックを終える行（タグを閉じた行の残りでも。#1786）
                shape, closer, ended = "end", None, closer
            # 行頭・リストの項目の頭・引用の頭で始まる HTML のブロック（段落ではない——後ろの字下げの行は字下げのコード）
            block = re.match(r" {0,3}(?:(?:[-*+]|[0-9]{1,9}[.)]) +|> ?)?(?=<!--)", line) if not start else None
            # HTML のブロックの中のタグはブラウザが読む（#1721）。`<script>`・`<style>`・`<textarea>`・`<iframe>`・`<title>`・`<noframes>` の中身は文字（タグもコメントも開かない）——
            # 行頭で開いても行の途中で開いても、ブラウザのタグの読み方（`_BrowserTag.raw_text_end`）が閉じタグまで読み飛ばす（#1759）
            raw = raw or not start and bool(HTML_BLOCK_START.match(line))
            raw = raw or shape == "item" and item_raw  # リストの項目・引用の中身の HTML のブロックもブラウザが読む（#1786）
            quote = quoted or not start and re.match(r" {0,3}> ?", line) is not None
            # タグは同じ段落か HTML のブロックの後ろの行へまたいでよい（#1721）
            cont = following(lines, i, quote, raw) if "<" in line[start:] and not heading else []
            # 中身が文字のタグの閉じタグは HTML のブロックの後ろ（空行の後ろ）も文書の終わりまで探す（#1759）——そこで閉じた行は、
            # その行のブロック（前の空行の後ろの最初の行から）が HTML のブロックならブラウザの読み方、そうでなければ段落の読み方で読む
            tail = [(j, 0, lines[j]) for j in range((cont[-1][0] if cont else i) + 1, len(lines))] if raw and "<" in line[start:] and not heading else []
            carry.html = shape in ("html", "item", "end")
            opener, stop = unclosed_comment(line[start:], "\n".join(nxt for _, _, nxt in cont), BROWSER_TAG if raw else HTML_TAG, carry=carry, tail=
                                            "\n".join(nxt for _, _, nxt in tail))
            if carry.textarea:
                since = (i, shape in ("html", "item", "end"), BROWSER_TAG.shows_text(carry.foreign))
            if stop > len(line) - start:  # タグが後ろの行で閉じる——閉じの行と `>` の後ろの位置
                stop -= len(line) - start + 1
                for n, (j, head, nxt) in enumerate(cont + tail):
                    if stop <= len(nxt):
                        if n < len(cont):
                            tag = (j, head + stop, raw, quote)
                        else:
                            first = j
                            while first > i + 1 and lines[first - 1].strip():
                                first -= 1
                            tag = (j, stop, bool(HTML_BLOCK_START.match(lines[first])), False)
                            if closer is not None and closer.search(lines[j]):  # 空行をまたいで続いた種類 1 の HTML のブロックを閉じた行（#1786）
                                tag, shape, closer, ended = (j, stop, True, False), "end", None, closer
                            else:
                                shape, closer = "html" if tag[2] else "para", None  # 閉じた行は空行の後ろのブロックの中（#1786）
                        break
                    stop -= len(nxt) + 1
                para = True
                continue
            opener = None if opener is None else start + opener
            if opener is not None and not heading:  # 見出しは 1 行で終わるので、見出しの行の `<!--` は文字のまま描かれる
                if block and opener == block.end() or raw:
                    # HTML のブロックの `<!--`（HTML のブロックを始める行とタグを閉じた行の残りの `<!--` も——#1721）は生のまま描かれ、
                    # ブラウザは閉じの `-->` までをコメントにする——空行・入れ物の終わりをまたいでも `-->` を含む行まで
                    comment, para = ("block", 0), False
                    continue
                # 段落の途中で開いたコメント（引用の中の段落を含む）: 同じ段落に `-->` があるときだけ、その行まで。無ければ `<!--` は文字のまま描かれ、
                # 後ろの行は見える（段落の終わりは `following`）
                for j, _, nxt in cont:
                    if "-->" in nxt:
                        comment = ("upto", j)
                        break
                pos = opener + 4
                while comment is None and pos is not None:  # 文字のままの `<!--` の後ろのタグも外来の要素を数える（#1786）
                    again, _ = unclosed_comment(line[pos:], tag=HTML_TAG, carry=carry)
                    pos = None if again is None else pos + again + 4
                if carry.textarea:  # 文字のままの `<!--` の後ろで開いて持ち越すタグ（#1800）
                    since = (i, shape in ("html", "item", "end"), BROWSER_TAG.shows_text(carry.foreign))
                para = True
                continue
            para = not heading and not block
            if start:
                continue  # タグを閉じた行の残り（行の全体ではない）は宣言でない
            if BROWSER_TAG.shows_text(carry.foreign):  # `<svg>`・`<math>` の直下の文字は描かれない（#1786）
                declare(line, found)
        return found

    def profile_state(self, name: str, prefix: str | None) -> str:
        if prefix is None:
            return f"タグの系列が宣言されていない（ガイドの `CLAUDE.md` に `{TAG_SERIES_KEY} {name} <接頭辞>` の行が無い）——作業中かを示せない"
        env = self.ep._child_env()
        proc = git(self.root, "tag", "--list", f"{prefix}*", env=env)
        tags = [t for t in proc.stdout.decode().split() if re.fullmatch(rf"{re.escape(prefix)}[0-9]+", t)] if proc.returncode == 0 else []
        if not tags:
            return f"作業中（系列 `{prefix}` のタグが無い）"
        tag = max(tags, key=lambda t: int(t[len(prefix):]))
        where = f"spec-profile/{name}"
        if self.at is not None:
            changed = git(self.root, "diff", "--quiet", tag, self.at[1], "--", where, env=env).returncode != 0
        else:
            changed = (git(self.root, "diff", "--quiet", tag, "--", where, env=env).returncode != 0
                       or bool(git(self.root, "ls-files", "--others", "--exclude-standard", "--", where, env=env).stdout.strip()))
        return f"作業中（`{tag}` から変えた）" if changed else f"`{tag}` の時点"

    def site_target(self, path: str, anchor: str, rid: str) -> tuple[str, str] | None:
        """リポジトリの根からのパスが、サイトのどの頁（src_uri）と節に当たるか。サイトの外なら None。"""
        docs = self.docs_dir + "/"
        if self.docs_dir and path.startswith(docs):
            return path[len(docs):], anchor
        prefix = re.match(rf"{re.escape(self.canon.name)}/v[1-9][0-9]*/{re.escape(self.chk.DESIGN_DIR)}(.*)", path)
        if not prefix:
            return None
        rest = prefix.group(1)
        stem = posixpath.splitext(posixpath.basename(rest))[0]
        if "/" not in rest and rest.endswith(".md") and self.chk.PROSE_ID.fullmatch(stem):
            return f"{SITE_DIR}/{COMPONENT_DIR if stem.startswith('CMP-') else PATTERN_DIR}/{stem}.md", anchor
        table = self.chk.DESIGN_DIR + rest
        if table == self.chk.COMPONENTS and rid in self.raw[table]:
            return f"{SITE_DIR}/{COMPONENT_DIR}/{rid}.md", anchor
        if table == self.chk.PATTERNS and rid in self.raw[table]:
            return f"{SITE_DIR}/{PATTERN_DIR}/{rid}.md", anchor
        if table == self.chk.RULES and rid in self.raw[table]:
            return f"{SITE_DIR}/{RULES_PAGE}", anchor or rid.lower()
        if table == self.chk.TOKENS:
            return f"{SITE_DIR}/{TOKENS_PAGE}", anchor
        return None

    def link_cell(self, link: str, rid: str, page: str, where: str) -> str:
        link = link.strip()
        if not link:
            return ""
        if self.ep.SCHEME_RE.match(link):
            return f"[{esc(link)}](<{link}>)" if not re.search(r"[\s<>]", link) else esc(link)
        raw_path, _, raw_anchor = link.partition("#")
        path = self.ep._safe_rel(unquote(raw_path).lstrip("/")) if raw_path.strip("/") else None
        anchor = unquote(raw_anchor)
        broken = None
        if path is None:
            broken = "リポジトリの中のファイルを指していない"
        elif not (self.src_root / path).exists():
            broken = "ファイルがその時点に無い"
        elif anchor and path.endswith(".md") and (self.src_root / path).is_file():
            text = (self.src_root / path).read_bytes().decode("utf-8", "replace").removeprefix("﻿")
            if not ({raw_anchor, anchor} & self.ep.heading_ids(text)):
                broken = f"節 #{anchor} が {path} の見出しに無い"
        if broken:
            return f"{UNDECIDED_MARK} 切れたリンク `{esc(link)}`（{esc(broken)}）"
        target = self.site_target(path, anchor, rid)
        if target is None:
            return f"`{esc(link)}`（サイトの外）"
        src, anchor = target
        self.checks.append((where, link, src, anchor))
        href = posixpath.relpath(src, posixpath.dirname(f"{SITE_DIR}/{page}"))
        return f"[{esc(link)}]({href}{'#' + anchor if anchor else ''})"

    def profile_pages(self) -> list[tuple[str, str, str]]:
        base = self.src_root / self.ep.PROFILE_ROOT
        made = []
        series = self.series()
        for entry in sorted(base.iterdir()) if base.is_dir() else []:
            if not entry.is_dir() or entry.is_symlink() or (entry / self.builder_marker()).exists():
                continue
            name = entry.name
            page = f"{PROFILES_DIR}/{name}/index.md"
            state = self.profile_state(name, series.get(name))
            lines = self.head(f"profile: {esc(name)}") + [f"手で書く profile（`spec-profile/{esc(name)}/`）。**{state}**。本文はガイドの文書に人が書き、層の表の `リンク` がそこを指す。", ""]
            try:
                profile = list(csv.reader(io.StringIO((entry / self.ep.PROFILE_FILE).read_bytes().decode("utf-8-sig"), newline="")))
            except (OSError, UnicodeDecodeError, csv.Error) as e:
                lines += [f"{UNDECIDED_MARK} `{self.ep.PROFILE_FILE}` を読めない（{esc(str(e))}）。", ""]
                self.pages[page] = "\n".join(lines)
                made.append((name, page, state))
                continue
            if not profile or tuple(profile[0]) != tuple(self.ep.PROFILE_COLUMNS):
                lines += [f"{UNDECIDED_MARK} `{self.ep.PROFILE_FILE}` の見出しが `{','.join(self.ep.PROFILE_COLUMNS)}` でない。", ""]
                self.pages[page] = "\n".join(lines)
                made.append((name, page, state))
                continue
            body = []
            for i, row in enumerate(profile[1:], start=1):
                if len(row) != len(self.ep.PROFILE_COLUMNS):
                    body.append([f"{UNDECIDED_MARK} {i} 行目の列の数が違う", "", "", ""])
                    continue
                layer, version, file, over = (c.strip() for c in row)
                sub = f"{PROFILES_DIR}/{name}/layer-{i}.md"
                body.append([f"[{esc(self.clean(layer))}]({rel(sub, page)})", esc(self.clean(version)), f"`{esc(self.clean(file))}`", esc(self.clean(over))])
                self.layer_page(entry, name, layer, version, file, sub, state)
            lines += self.table(["層", "形式の版", "ファイル", "重ねる先"], body) if body else ["層の行が無い。", ""]
            self.pages[page] = "\n".join(lines)
            made.append((name, page, state))
        return made

    def builder_marker(self) -> str:
        return self.builder_module.MARKER

    def layer_page(self, entry: Path, name: str, layer: str, version: str, file: str, page: str, state: str) -> None:
        lines = self.head(f"profile: {esc(name)} の層 {esc(self.clean(layer))}") + [f"**{state}**。形式の版 `{esc(self.clean(version))}`。先頭の 3 列のほかは、使う側のプラグインが意味を持つ列で、そのまま出す。", ""]
        rel_file = self.ep._safe_rel(file) if file and not file.startswith("/") else None
        matched: list[Path] = []
        if rel_file:
            pattern = rel_file
            for p in sorted(entry.rglob("*")):
                r = p.relative_to(entry).as_posix()
                if p.is_file() and r.count("/") == pattern.count("/") and fnmatch.fnmatchcase(r, pattern):
                    matched.append(p)
        if not matched:
            lines += [f"{UNDECIDED_MARK} `ファイル` `{esc(file)}` に当たるファイルが無い。", ""]
            self.pages[page] = "\n".join(lines)
            return
        for path in matched:
            r = path.relative_to(entry).as_posix()
            try:
                rows = list(csv.reader(io.StringIO(path.read_bytes().decode("utf-8-sig"), newline="")))
            except (OSError, UnicodeDecodeError, csv.Error) as e:
                lines += [f"{UNDECIDED_MARK} `{esc(r)}` を読めない（{esc(str(e))}）。", ""]
                continue
            if not rows or tuple(rows[0][:3]) != tuple(self.ep.LAYER_HEAD):
                lines += [f"{UNDECIDED_MARK} `{esc(r)}` の先頭の列が `{','.join(self.ep.LAYER_HEAD)}` でない。", ""]
                continue
            head = rows[0]
            if len(matched) > 1:
                lines += [f"## {esc(r)}", ""]
            body = []
            for row in rows[1:]:
                row = row + [""] * (len(head) - len(row))
                rid = row[0].strip()
                body.append([esc(self.clean(rid)), esc(self.clean(row[1])), self.link_cell(row[2], rid, page, f"spec-profile/{name}/{r} の {rid}")]
                            + [esc(self.clean(c)) for c in row[3:len(head)]])
            lines += self.table([esc(self.clean(h)) for h in head], body) if body else ["行が無い。", ""]
        self.pages[page] = "\n".join(lines)

    def index_checks(self, outputs: dict[str, bytes]) -> None:
        """生成した索引（`spec-profile/<名前>/`）の各行のリンクがサイトのどこに当たるか（ビルドの後に確かめる）。"""
        base = f"{self.ep.PROFILE_ROOT}/{self.name}/"
        for _, filename, _, _, _ in self.builder_module.LAYERS:
            data = outputs.get(base + filename)
            if data is None:
                continue
            for row in list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))[1:]:
                rid, link = row[0], row[2]
                path, _, anchor = link.partition("#")
                target = self.site_target(path, unquote(anchor), rid)
                if target is not None:
                    self.checks.append((f"{base}{filename} の {rid}", link, target[0], target[1]))

    # ---- 入口の頁

    def index_page(self, profiles: list[tuple[str, str, str]]) -> None:
        page = INDEX_PAGE
        count = lambda path: len(self.raw[path])
        undecided = sum(len(self.undecided(p, self.raw[p])) for p in self.chk.TABLES)
        changed = sum(len(self.latest.get(kind, {})) for kind in self.kinds.values())
        lines = self.head(f"{esc(self.clean(self.display))} のデザインシステム")
        lines += ["レビュー会と承認で人が読む頁である。表と Q&A で決めたことを、この頁から辿って確かめる。", ""]
        lines += [f"- [トークン]({TOKENS_PAGE})——{count(self.chk.TOKENS)} 行",
                  f"- [部品]({COMPONENTS_PAGE})——{count(self.chk.COMPONENTS)} 個（部品の仕様 {count(self.chk.SPECS)} 行）",
                  f"- [パターン]({PATTERNS_PAGE})——{count(self.chk.PATTERNS)} 個",
                  f"- [規則]({RULES_PAGE})——{count(self.chk.RULES)} 行",
                  f"- [変更履歴]({CHANGES_PAGE})——v1〜v{self.n}",
                  f"- [Q&A]({QA_PAGE})——共有の Q&A {len(self.shared)} 行（回答があって反映していない {len(self.unreflected & set(self.shared))} 行）", ""]
        lines += [f"- {UNDECIDED_MARK} 未決定のセル: {undecided} 個" if undecided else "- 未決定のセル: 無い",
                  f"- {CHANGED_MARK} v{self.n} で足した・変えた行: {changed} 行" if self.n > 1 else "- 前の版が無い（v1）ので、変更の印は付けない", ""]
        if profiles:
            lines += ["## 手で書く profile", ""] + [f"- [{esc(n)}]({p})——{s}" for n, p, s in profiles] + [""]
        self.pages[page] = "\n".join(lines)

    def build(self, outputs: dict[str, bytes]) -> dict[str, str]:
        self.tokens_page()
        self.components_pages()
        self.patterns_pages()
        self.rules_page()
        self.changes_page()
        self.qa_page()
        profiles = self.profile_pages()
        self.index_page(profiles)
        self.index_checks(outputs)
        return {p: text.rstrip("\n") + "\n" for p, text in self.pages.items()}


# ---- 作る

def extract(root: Path, at: str, env) -> tuple[Path, str]:
    proc = git(root, "rev-parse", "-q", "--verify", f"{at}^{{commit}}", env=env)
    if proc.returncode != 0:
        raise Stop(2, f"参照 {at} を解決できない（{root} の git で）——判定していない")
    sha = proc.stdout.decode().strip()
    archive = git(root, "archive", "--format=tar", sha, env=env)
    if archive.returncode != 0:
        raise Stop(2, f"{at} の時点の木を取り出せない（{archive.stderr.decode(errors='replace').strip()}）——判定していない")
    tmp = Path(tempfile.mkdtemp(prefix="design-system-site-"))
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        tar.extractall(tmp, filter="data")
    return tmp, sha


def prepare(out: Path) -> None:
    for parent in [out.parent, out]:
        if parent.is_symlink():
            raise Stop(5, f"{parent}: シンボリックリンク——書かない")
    if out.exists():
        if not out.is_dir():
            raise Stop(5, f"{out}: ディレクトリでない——書かない")
        if any(out.iterdir()) and not (out / SITE_MARKER).is_file():
            raise Stop(5, f"{out}: 印（{SITE_MARKER}）の無いディレクトリに中身がある——手で置いたものを消さないよう、書かない")


def write(out: Path, files: dict[str, bytes]) -> None:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / SITE_MARKER).write_text(MARKER_TEXT, encoding="utf-8")
    for path, data in sorted(files.items()):
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def generate(root: Path, canon: Path | None = None, *, at: str | None = None, docs_dir: str = "docs", directory_urls: bool = False,
             named: str | None = None) -> Result:
    """`build/design-system/` に頁を作る。止まるときは Stop（終了コードつき）。"""
    root = root.resolve()
    try:
        chk = _load("check_design_system", HERE / "check-design-system.py")
        bo = _load("build_outputs", HERE / "build-outputs.py")
    except (OSError, SyntaxError, ImportError) as e:
        raise Stop(2, f"{HERE}: 検査か生成器を読み込めない（{e}）——判定していない") from None
    bo.CHK = chk
    probe = canon if canon is not None else root
    try:
        spec_loop = chk.find_spec_loop(named, probe)
        shown = chk.check_version(spec_loop)
    except chk.Stop as e:
        raise Stop(4, f"止めた: {e}") from None
    scripts = spec_loop / "scripts"
    try:
        vm = _load("merge_versions", scripts / "merge-versions.py")
        dv = _load("diff_versions", scripts / "diff-versions.py")
        ep = _load("external_profile", scripts / "external-profile.py")
    except (OSError, SyntaxError, ImportError) as e:
        raise Stop(2, f"{scripts}: spec-loop のスクリプトを読み込めない（{e}）——判定していない") from None
    name = None
    if not at:  # --at では作業ツリーの CLAUDE.md を読まない（その時点の木の行で決める——下）
        try:
            name = vm.canon_dir(root)
        except vm.CanonDirError as e:
            raise Stop(2, f"{e}——判定していない") from None
        if canon is not None and canon.resolve().name != name:
            raise Stop(2, f"{canon}: 正本のディレクトリの名前が {root / 'CLAUDE.md'} の行（{name}）と違う——判定していない")
    env = ep._child_env()
    tmp = None
    result = Result()
    result.root = root
    try:
        at_info = None
        src_root = root
        if at:
            tmp, sha = extract(root, at, env)
            src_root, at_info = tmp, (at, sha)
            try:
                name = vm.canon_dir(src_root)  # その時点の CLAUDE.md の行で決める（作業ツリーの行を効かせない）
            except vm.CanonDirError as e:
                raise Stop(2, f"{at} の時点の {e}——判定していない") from None
        src_canon = src_root / name
        if not src_canon.is_dir():
            raise Stop(1, f"{src_canon}: 正本のディレクトリが無い——作るものが無い")
        checker = chk.Checker(spec_loop, src_canon, None)
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                code = checker.check()
        except chk.Unreadable as e:
            raise Stop(2, f"{e}——判定していない") from None
        result.report = f"spec-loop {shown}（{spec_loop}）の決まりで検査した\n" + buffer.getvalue()
        if code == 1:
            raise Stop(1, "検査の違反がある——頁を作らない（check-design-system.py の出力を見る）")
        if checker.whole is None:
            raise Stop(1, "デザインの表が無い——作るものが無い")
        builder = bo.Builder(chk, checker, src_canon)
        if not builder.name:
            raise Stop(1, f"{chk.SETTINGS} の {chk.NAME_KEY} が決まっていない——頁を作らない")
        outputs = builder.build()
        site = Site(chk, checker, builder, dv, vm, ep, root=root, src_root=src_root, canon=src_canon, at=at_info, docs_dir=docs_dir,
                    directory_urls=directory_urls)
        site.builder_module = bo
        pages = site.build(outputs)
        files = {p: t.encode("utf-8") for p, t in pages.items()}
        files[bo.KIT_CSS] = outputs[bo.KIT_CSS]
        files[bo.KIT_JS] = outputs[bo.KIT_JS]
        out = root / WORK_DIR
        prepare(out)
        write(out, files)
        result.files = sorted(files)
        result.checks = site.checks
        return result
    except chk.Unreadable as e:
        raise Stop(2, f"{e}——判定していない") from None
    except vm.Unreadable as e:
        raise Stop(2, f"{e}——判定していない") from None
    finally:
        if tmp is not None:
            shutil.rmtree(tmp, ignore_errors=True)


# ---- MkDocs のフック（ガイドに写した薄いフックが渡す）

_state: dict = {"checks": [], "site": None, "files": None}


def notice(reason: str) -> str:
    return f"# デザインシステム\n\n> {UNDECIDED_MARK} デザインシステムの頁を作れない——{esc(reason)}\n"


def on_files(files, *, config, command: str | None = None):
    _state.update(checks=[], site=None, files=None)
    switch = os.environ.get(ENV_PAGES, "").strip()
    if switch == PAGES_OFF:
        log.info("design-system: %s=%s なので頁を差し込まない", ENV_PAGES, PAGES_OFF)
        return files
    if command in DEPLOY_COMMANDS and switch != PAGES_PUBLIC:
        log.info("design-system: mkdocs %s では頁を差し込まない（既定は非公開。差し込むなら %s=%s）", command, ENV_PAGES, PAGES_PUBLIC)
        return files
    from mkdocs.structure.files import File  # noqa: PLC0415 — ビルドのときにだけ読み込む
    root = Path(config["config_file_path"]).resolve().parent
    docs_dir = os.path.relpath(Path(config["docs_dir"]).resolve(), root).replace(os.sep, "/")
    taken = [f.src_uri for f in files if f.src_uri == SITE_DIR or f.src_uri.startswith(SITE_DIR + "/")]
    if taken:
        log.warning("design-system: サイトの %s/ にガイドのファイルが在る（%s）——頁を差し込まない", SITE_DIR, taken[0])
        return files
    try:
        result = generate(root, at=os.environ.get(ENV_AT) or None, docs_dir=docs_dir, directory_urls=bool(config["use_directory_urls"]))
    except Stop as e:
        log.warning("design-system: 頁を作れない（%s）", e)
        if hasattr(File, "generated"):
            files.append(File.generated(config, f"{SITE_DIR}/{INDEX_PAGE}", content=notice(str(e))))
        return files
    for line in result.report.splitlines():
        log.debug("design-system: %s", line)
    src = str(root / Path(WORK_DIR).parent)
    for path in result.files:
        files.append(File(f"{SITE_DIR}/{path}", src, config["site_dir"], config["use_directory_urls"]))
    _state.update(checks=result.checks, site=config["site_dir"], files=files)
    return files


def on_post_build(*, config):
    files = _state.get("files")
    if files is None:
        return
    pages: dict[str, str | None] = {}
    for _, _, target, _ in _state["checks"]:
        if target in pages:
            continue
        found = files.get_file_from_path(target)
        if found is None:
            pages[target] = None
            continue
        try:
            pages[target] = Path(found.abs_dest_path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            pages[target] = None
    for problem in missing_anchors(_state["checks"], pages):
        log.warning("design-system: %s", problem)


# ---- CLI

def main(argv: list[str]) -> int:
    args = list(argv)
    opts: dict[str, str | None] = {"--at": None, "--docs-dir": None, "--spec-loop": None}
    directory_urls = False
    try:
        for flag in opts:
            while flag in args:
                at = args.index(flag)
                if at + 1 >= len(args) or opts[flag] is not None:
                    raise ValueError(f"{flag} には値を 1 つ渡す")
                opts[flag] = args[at + 1]
                del args[at:at + 2]
        if "--directory-urls" in args:
            directory_urls = True
            args.remove("--directory-urls")
        if len(args) != 1 or args[0].startswith("-"):
            raise ValueError(__doc__.splitlines()[2] if __doc__ else f"usage: python3 {Path(__file__).name} …")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    canon = Path(args[0])
    if not canon.is_dir():
        print(f"{canon}: ディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    try:
        result = generate(canon.resolve().parent, canon, at=opts["--at"], docs_dir=opts["--docs-dir"] or "docs", directory_urls=directory_urls,
                          named=opts["--spec-loop"])
    except Stop as e:
        print(e, file=sys.stderr if e.code in (2, 4, 5) else sys.stdout)
        return e.code
    print(result.report, end="")
    print(f"作った: {len(result.files)} 個の頁とファイル——{result.root / WORK_DIR}（サイトの {SITE_DIR}/ に差し込む）")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
