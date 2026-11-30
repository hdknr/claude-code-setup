# 雛形のリポジトリ

デザインシステムの雛形——クローンしてすぐ始められるガイドのリポジトリ——の原本と、公開リポジトリへの写し方の原本である（#1610。親 #1609）。
`scripts/export-template.py`（写すスクリプト）の定数はこの原本の写しで、このプラグインを置いているリポジトリのテスト（`test-design-system-template.py`）が突き合わせる。

**原本はこのプラグインの中に置き、公開リポジトリはその写しにする**（利用者と決めた。#1610 の案 A）——雛形を別のリポジトリにだけ置くと、design-system・spec-loop・screen-spec の形式の版と黙ってずれていく
（プラグインのキャッシュが古いまま使われ続けた形と同じ）。原本はこのリポジトリの CI で読み手に当てる（下の「回帰テスト」）。**写しを手で直さない**——直すのは原本で、写し直して届ける。

## 原本

`templates/guide/` に置く。形は `references/tree.md` の「ガイドのリポジトリ」（ガイドの文書と、構成要素のデザインシステム）で、中身は最小限にする:

| 置くもの | 中身 |
| --- | --- |
| `README.md` | 何のリポジトリか・写した元（下の「置き換える印」）・非公開のリポジトリで始める手順（「Use this template」で Private）・始め方・案件から名指す行 |
| `CLAUDE.guide.md` | ガイドの `CLAUDE.md`——`正本のディレクトリ: design-system` の行（`references/spec-loop.md` の「spec-loop に要る口」の 5） |
| `design-system/v1/` | デザインシステムの正本——共有と内部の Q&A 表、設定・5 つの表・散文（原則・部品とパターンの頁）の例。設定の `名前` は `example-ds` |
| `docs/index.md`・`mkdocs.yml` | ガイドの文書の骨組み（原則・部品・パターン・文言のルールの見出し）とサイトの設定（`references/outputs.md` の「見出しの id」の `toc`・`use_directory_urls: false`・フック）。デプロイの設定は置かない。依存の定義（`requirements.txt` など）も置かない——README が入れ方を書く |
| `templates/guide/scripts/check-guide.py`（写した先では `scripts/` の下） | 雛形の CI が呼ぶ検査（下の「雛形の CI」） |
| `github/workflows/check.yml` | 雛形の CI |
| `gitignore` | `site/`・`build/`・CI が道具を取得する場所 |

- **UI プロファイル・基盤の profile は入れない**（#1609 の範囲の外）。
- 表の例は、機械の検査（`references/review.md` の「機械の検査」）が違反・未決定・起票の候補を 1 件も出さない形にする。
- **生成物（索引・トークン・描画キット）と MkDocs のフックは原本に置かない**——下の「写すときに作るもの」。

## 名前を直すファイル

リポジトリの中で効いてしまう名前は、別の名前で原本に置き、写すときに直す（先頭の階層の名前で直す）:

| 原本の名前 | 写した先の名前 |
| --- | --- |
| `gitignore` | `.gitignore` |
| `github` | `.github` |
| `CLAUDE.guide.md` | `CLAUDE.md` |

理由: `.gitignore` はこのリポジトリのファイルの追跡を変え、入れ子の `CLAUDE.md` はこのリポジトリで作業する Claude Code のセッションに読まれる。`.github/` は入れ子では効かないが、写した先と同じ名前を避けて揃える。

## 置き換える印

| 印 | 置き換える値 | 置き場所 |
| --- | --- | --- |
| `{{写した元}}` | `hdknr/claude-code-setup の design-system <版>（spec-loop <版>）、コミット <SHA>` | `README.md` |
| `{{写した元のコミット}}` | プラグインを置いたリポジトリの HEAD のコミット | `github/workflows/check.yml`（CI が道具を取得する `ref`） |

- 版は各プラグインの `.claude-plugin/plugin.json` から、コミットは git から読む。**design-system か spec-loop に未コミットの変更があれば写さない**（コミットが中身を表さない）。
  写すのは原本のうち **git が追跡しているファイルだけ**——無視されたファイル（`.venv/` など）は写さない（写した元のコミットに無いものを入れない）。
- 写した先に印（`{{` と `}}` で囲んだ名前）が残れば止める。

## 写すときに作るもの

- **MkDocs のフック**——このプラグインの `templates/mkdocs/design_system_pages.py` を `hooks/design_system_pages.py` に写す（`references/outputs.md` の「差し込み方」）。
- **生成物**——写した先で `build-outputs.py` を走らせ、索引（`spec-profile/example-ds/`）・トークン・描画キットを作る。通らなければ写した先を消して止める。

原本に置かない理由: 置けば、生成器とフックが変わるたびに原本の写しが古くなる（#1610 が避けたい形）。写すたびに今の生成器で作れば、写しはいつもその版の生成器の形になる。

## 写す

```bash
python3 <design-system の base ディレクトリ>/scripts/export-template.py <空のディレクトリ>
```

終了コードと守ること・守らないことはスクリプトの docstring を正とする。写すスクリプトは **GitHub に何もしない**——リポジトリを作らず、push せず、設定を変えない。

## 公開する

公開は**利用者が打つ**（外に出る操作で、取り消しにくい）。名前の候補は `design-system-template`（#1610 の候補。決めるのは利用者）:

```bash
python3 plugins/design-system/scripts/export-template.py /tmp/design-system-template   # main に入ったコミットから写す
cd /tmp/design-system-template
git init -b main && git add -A && git commit -m "デザインシステムの雛形（写した元: design-system <版>・コミット <SHA>）"
gh repo create hdknr/design-system-template --public --source . --push
gh repo edit hdknr/design-system-template --template
```

- **写した元のコミットは GitHub に在ること**——雛形の CI がそのコミットを取得する。写すスクリプトは、リモートの追跡ブランチに含まれないコミットなら警告する。
- 雛形そのものは公開する。雛形から作るリポジトリは**非公開を既定**にする（README の始め方が「Use this template」で Private を選ぶ手順）——デザインシステムのサイトはほとんどの場合が非公開になる（#1611）。
- 公開した後に確かめること: 公開リポジトリの頁に「Use this template」が出る・README の「写した元」の行がそのコミット・Actions の `check` が緑。

## 写し直す

原本を直したら、**空のディレクトリに写し直し、公開リポジトリの clone の中身（`.git` のほか全部）を写しで置き換えて** commit・push する。公開リポジトリを手で直さない。

```bash
python3 plugins/design-system/scripts/export-template.py /tmp/design-system-template-new
cd <公開リポジトリの clone> && git rm -rq . && cp -R /tmp/design-system-template-new/. . && git add -A
git commit -m "写し直す（写した元: design-system <版>・コミット <SHA>）" && git push
```

雛形から作った利用者のリポジトリには届かない（「Use this template」は写した時点の中身でリポジトリを作る）——利用者のリポジトリの道具の版は、そのリポジトリの CI の `ref` で決まる。

## 雛形の CI

`.github/workflows/check.yml` が、写した元のコミットの claude-code-setup を取得し（`actions/checkout`）、`templates/guide/scripts/check-guide.py`（写した先では `scripts/` の下）を呼ぶ。**サイトはビルドもデプロイもしない。**

| 当てるもの | 通らないとき |
| --- | --- |
| design-system の `check-design-system.py` | 違反（1）。未決定の印と必須の欄の空（3）は通す——作業中の版にはふつうに残る |
| design-system の `build-outputs.py --check` | 生成物が表から作るものと違う・無い |
| spec-loop の `external-profile.py check`——`spec-profile/` の下の各 profile の `profile.csv` に並べた層ごとに、形式の版が数として読めること・層の表の形・リンクの指すファイル | 形が違う・リンクが切れている |

- **形式の版がどの範囲なら受け付けられるかは見ない**——範囲は読み手（screen-spec など）が決め、雛形の CI からは分からない。デザインシステムの索引の形は生成器の `--check` が見る（生成器の形のまま）。
  手で書く profile の版の範囲は、読み手の検査（案件の screen-spec など）で初めて分かる。
- 正本のディレクトリの名前は、取得した spec-loop の `merge-versions.py` の `canon_dir` で決める（読み方を写さない）。
- 層の表とリンクは、作業ツリーの今の中身（追跡しているファイルと、無視していない未追跡のファイル）を一時のリポジトリに写し、そこでタグを付けて読む——**雛形のリポジトリの作業ツリー・index・タグを変えない**（子の git に環境の `GIT_*` を渡さず、hook を走らせない——git の hook の中から呼んでも同じ）。`profile.csv` の BOM は外して読む。
- 手で書く profile（UI プロファイル・基盤の profile）を足したら、同じ CI がその層の表とリンクも当てる（`references/tree.md` の「ガイドラインとして一括で渡す」）。
- 道具の版を上げるのは、CI の定義の `ref` を新しいコミットにすること（雛形を写し直したときの `ref` を参考にする）。

## 回帰テスト

このリポジトリの `scripts/test-design-system-template.py` が、原本を一時の git リポジトリから写し、`release-v1` を付けて、
screen-spec（`init --design-system`・`add`・`check-screens.py`）・design-system の `domain-rules.py`（#1605）・`design-sources.py`（#1607）と雛形の CI に当てる。
索引の列・形式の版・リンクを壊した写しで赤になることも見る。

## 決めたこと

| 事項 | 決めたこと | 出所 |
| --- | --- | --- |
| 公開リポジトリの名前 | 候補は `design-system-template`。原本に焼き込まない（写す手順の引数） | #1610 の候補。不在の周で推奨により決めた——利用者が確かめる |
| 生成物とフックを原本に置くか | 置かず、写すときに作る | #1610 の周（上の「写すときに作るもの」） |
| 雛形の CI の道具の版 | 写した元のコミット | #1610 の周（上の「雛形の CI」） |
