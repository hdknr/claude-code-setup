# Issue #1611: design-system: 版を重ねた全体から、人間がレビューするドキュメントのサイトを生成する

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）——cruise の確かめた線（台帳 `issue-1632`）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1611`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる。
確認の Issue #1635・#1636・#1639〜#1642・#1644〜#1651・#1653〜#1664・#1666〜#1674 は閉じない・閉じるキーワードで指さない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: design-system を minor（サイトの頁の生成器とフックを足す。0.x なので minor。0.4.0 → 0.5.0）。spec-loop・dev-loop・screen-spec は触らない。
**マージの直前に上げ直すときは、main の先端の design-system の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` と `skills/review/SKILL.md` の 2 行）。

## 周の在り処

- ブランチ: `issue/1611-design-system-site`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1611`
- 起点: `45533724`（`origin/main`）
- 周の base: `origin/main` → `455337243d6f87fcfb10bbe08a8714581b8fcfdb`

## 前の周から引き継ぐ前提

- #1619（PR #1652）: `build-outputs.py` の `Builder`（索引・DTCG・描画キット）。未決定のセルの出し方 H12（確認の Issue #1656——サイトは #1611 で決めると残した）。
- #1621（PR #1665）: レビューのスキル・判定役・`check-design-review.py`。
- #1620: 正本のディレクトリは正本の `CLAUDE.md` の `正本のディレクトリ: <名前>`（spec-loop の `merge-versions.py` の `canon_dir`）。
- `references/outputs.md` の「ドキュメントのサイト」（#1613 で決めた枠）: 人が読む入口はガイドの MkDocs のサイト 1 つで、design-system は頁を**差し込む**（サイトを丸ごと作らない）。
  頁の作業場所は `build/design-system/`（コミットしない）。手で書く profile の層の表の頁も作る。Issue 本文の「生成した `site/`」はガイドのサイトの出力として読む。

## 変更範囲

触る:

- `plugins/design-system/scripts/build-site.py` — 新規。頁の生成器（CLI）と MkDocs のフックの本体
- `plugins/design-system/templates/mkdocs/design_system_pages.py` — 新規。ガイドに写す薄いフック（プラグインを探して本体に渡すだけ）
- `plugins/design-system/references/outputs.md` — 「ドキュメントのサイト」を原本にする（下の推奨で決めた穴）・「未決定のセル」のサイトの行・「決めていないこと」の更新
- `plugins/design-system/references/tree.md` — 木の `build/design-system/` の説明・差し込む形の行の更新
- `plugins/design-system/README.md` — 中身の表・段 4 の状態
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/.claude-plugin/plugin.json` — 版・description
- `.claude-plugin/marketplace.json` — 版・description
- `scripts/test-build-site.py` — 新規
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — design-system の項（サイトの生成器・フック・テスト）
- `docs/plans/issue-1611.md`

触らない:

- spec-loop（`merge-versions.py`・`diff-versions.py`・`external-profile.py` を含む）——読み込むだけ。spec-loop は design-system に依存しない
- `build-outputs.py`・`check-design-system.py`——読み込むだけ（`Builder` と `Checker` をそのまま使う）
- screen-spec——描画キットを使う側（#1614）は後の段
- ガイドの `mkdocs.yml`・ガイドの文書——design-system は書き換えない（フックの登録は利用者が `mkdocs.yml` に 1 行足す）
- 雛形のリポジトリと、その CI のデプロイ（#1610）・引き渡し（#1622）・束が名指すデザインシステム（#1606）
- 前回のレビュー会の時点からの差分の印（Issue 本文の括弧の「か、前回のレビュー会の時点」）——受入基準に無い。`触らない:` に置き、PR コメントの残課題に書く

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: なし（振る舞いを変えない受入基準を含まない——生成器とフックは新規）
プロパティテスト: なし（往復・冪等性・等価性・数値の境界の不変条件が無い——頁は表から描く一方向の出力で、受入基準は試料ごとの在る・無いで判別できる）

## 複製の数

- サイトの決まり（置き場所・頁の名前・印・環境変数・CLAUDE.md の行）: 原本 `references/outputs.md`、写し `build-site.py` の定数と docstring と薄いフックの定数。テストが突き合わせる——複製 3。
- 分けない理由: #1618・#1619 と同じ（決まりは人が読む原本、生成はスクリプト、薄いフックはガイドへ写されて単独で動く）。

## 推奨で決めた仕様の穴（線: 仕様の穴 = 推奨で決めて起票）

| # | 穴 | 選択肢 | 推奨（決めた値） | 理由 |
| --- | --- | --- | --- | --- |
| H19 | ガイドのサイトに頁を差し込む形（`outputs.md`・`tree.md` が #1611 で決めると残した） | (a) 薄いフック（`templates/mkdocs/design_system_pages.py`）を利用者がガイドの `hooks/` に写し、ガイドの `mkdocs.yml` の `hooks:` に 1 行足す。フックは design-system を探して本体（`build-site.py`）に渡し、本体が `build/design-system/` に頁を作ってサイトの `design-system/` に置く (b) 生成器がガイドの `docs/design-system/` に頁を書く (c) MkDocs のプラグイン（pip の包） | (a)。design-system は `mkdocs.yml` もガイドの文書も書かない | ガイドの文書は design-system の外（書き換えない——`tree.md`）。(c) は依存の追加になる。screen-spec の薄いフックと同じ形で、頁の作り方はプラグインの更新で届く |
| H20 | 頁の構成 | (a) `design-system/` の下に `index`・`tokens`・`components`（一覧）と部品ごとの `components/<部品ID>`・`patterns` と `patterns/<パターンID>`・`rules`（規則ごとの見出し）・`changes`（変更履歴）・`qa`（Q&A）・`profiles/<名前>/`（手で書く profile） (b) 1 枚の頁 | (a) | 部品・パターンの散文の頁（`<ID>.md`）が行の単位なので、索引の `リンク` が頁に 1 対 1 で当たる。規則は散文を持たないので見出しで指す |
| H21 | 手で書く profile のタグの系列をどこで宣言するか（`outputs.md` の「決めていないこと」） | (a) ガイドの `CLAUDE.md` の行 `profile のタグ: <名前> <接頭辞>`（profile ごとに 1 行） (b) `spec-profile/<名前>/` の中の印のファイル (c) デザインシステムの `settings.csv` | (a)。宣言が無ければ頁に「タグの系列が宣言されていない」と書き、作業中ともリリース済みとも言わない | `正本のディレクトリ:` と同じ置き場所で、版の外の設定。(b) は使う側が読む profile の中を汚す。(c) は版の中で、profile の承認の範囲（サインオフの外）と合わない |
| H22 | 未決定の印のあるセルをサイトにどう出すか（`outputs.md` の「決めていないこと」・H12 の残り） | (a) セルはそのまま出し頭に `⚠️ ` を付ける。頁の頭に未決定の行の一覧（引用の段落）。色の見本は描かない。部品の見本は描画キットの `data-ds-undecided` のまま描き、未決定と添える (b) 行を出さない (c) 空にする | (a)。回答が反映されていない行（根拠の Q&A に回答があり状態が反映済みでない）にも `⚠️ 未反映` を付ける | 会は未決定を見せる場でもある（H12 と同じく、決まった値に見せない・黙って消さない）。`⚠️` は飾りで、印の代わりにしない（screen-spec の表と同じ） |
| H23 | Q&A を読む頁をどこに置くか（`outputs.md` の「決めていないこと」） | (a) design-system が `design-system/qa` に重ねた全体の共有の Q&A 表を出し、頁の中の Q の番号をそこへリンクする (b) 置かない（正本の CSV を読ませる） | (a)。内部の層（`D-`）の行は出さず、どのセルからも `D-` の番号を外す | レビュー会と承認で、根拠の Q&A を同じサイトで読める。内部の層は利用者に見せない（spec-loop の決まり——`diff-versions.py`・screen-spec の `build-mock.py` と同じ） |
| H24 | 既定は非公開をどう守るか（`outputs.md` の「選び方は #1611 で決める」） | (a) フックは `mkdocs build`・`serve` では差し込み、`mkdocs gh-deploy` では差し込まない（環境変数 `DESIGN_SYSTEM_PAGES=public` で差し込む）。`DESIGN_SYSTEM_PAGES=off` でどの命令でも差し込まない。生成器とフックはデプロイ・送信をしない (b) 既定で差し込まず、`on` で差し込む | (a) | レビューする人の手元のビルドで頁が出ないと、会の資料にならない。MkDocs が自分でデプロイする命令（`gh-deploy`）だけは既定で外す。CI でビルドして公開する形は雛形（#1610）が既定でデプロイしない |
| H25 | タグの時点から作る口 | (a) 生成器の `--at <参照>`・フックの環境変数 `DESIGN_SYSTEM_AT=<参照>`——その時点の木を `git archive` で一時ディレクトリに写して、そこから作る (b) worktree を作る | (a) | 読むだけで作業ツリーを変えない（作業ツリーの変更も未追跡のファイルも入らない）。spec-loop の proposal がタグの時点から作るのと同じ考え方 |
| H26 | 見出しの id を GitHub と揃える方法 | (a) フックがビルドの後に、索引（生成した索引と手で書く profile）の各行のリンクがサイトの頁と見出しの id に当たるかを確かめ、当たらなければ警告（`--strict` で落ちる）。ガイドの `mkdocs.yml` に `pymdownx.slugs.slugify(case="lower")` を書く手順を原本に置く (b) フックが `toc` の設定をメモリの上で書き換える | (a) | ガイドの描き方を黙って変えない。食い違いは警告で見える（既定の slugify なら日本語の見出しで落ちる——受入基準の陽性対照） |
| H27 | 検査の違反（1）の表から頁を作るか | (a) 作らない（生成器と同じ）。フックは警告と注意書きの頁 1 枚 (b) 作る | (a) | 描画キットと別名の解決は違反の無い表を前提にする（`build-outputs.py` と同じ線）。レビューのスキルは会の前に検査を当てる |

## 不変条件と経路（受入基準）

入口（この周の成果物を呼ぶ・読むもの）: E1 `build-site.py` の CLI（作業ツリーから）・E2 `build-site.py --at <参照>`・E3 ガイドの MkDocs に登録した薄いフック（`mkdocs build`・`serve`・`gh-deploy`。環境変数 `DESIGN_SYSTEM_PAGES`・`DESIGN_SYSTEM_AT`）・
E4 ビルドしたサイトを `file://` で開く人・E5 生成した索引（`build-outputs.py` の `spec-profile/<名前>/`）と手で書く profile の `リンク`。

| # | 不変条件（受入基準） | 経路と守り方 | 証明手段 |
| --- | --- | --- | --- |
| A1 | 一時の正本（2 つの版）から作ったサイトで `mkdocs build --strict` が通り、トークンの頁が表の値から作られる（値を変えると頁が変わる） | E1・E3。頁は重ねた全体の表から描く | テストの CLI の試料（値を変えて頁が変わる・陽性対照）と、`--mkdocs` で本物の `mkdocs build --strict`（手元。CI に MkDocs が無い） |
| A2 | v2 で変えた部品・トークンに印と根拠の Q&A の番号が付き、変えていないものには付かない（陽性対照つき） | E1・E2・E3。印は spec-loop の `diff-versions.py` の最新の版の差分から | テストの試料（v2 で 1 つ変えた行に印・番号、ほかに無い。同じ表で v2 を置かない陽性対照） |
| A3 | 未決定の印のある行が目立つ表示になる（H22） | E1〜E3。トークン・部品・部品の仕様・パターン・規則のどの頁でも | テストの試料（印のあるセルに `⚠️ `・頁の頭の一覧。印の無い試料では出ない） |
| A4 | 3 つの版（v1・v2・作業中の v3）の正本で、サイトが v3 を重ねた全体になり作業中と示される。`release-v3` を付けるとリリース済みと示される | E1・E2・E3。全部の頁の頭に版と状態 | テストの試料（一時の git リポジトリ。全部の頁を見る） |
| A5 | 変更履歴の頁に各版の追加・変更・削除が出る | E1〜E3。`diff-versions.py` の `compare` を版ごとに | テストの試料（v2 で足す・変える・`removed.csv` で消す。消した理由も） |
| A6 | サインオフのタグの時点から作った頁が、作業ツリーの変更を含まない（H25） | E2・E3（`DESIGN_SYSTEM_AT`） | テストの試料（タグの後に表を変え・未追跡の版を置き、`--at` の頁に出ず、`--at` なしの頁に出る陽性対照） |
| A7 | 生成した `site/` をサーバー無しで（`file://` で）開いてページの行き来ができる（検索が効くかは実測して書く） | E4。`use_directory_urls: false` の既定で、頁の中のリンクと描画キットの参照は相対 | `--mkdocs` で本物のビルドの HTML の相対の `href`・`src` が全部 `site/` の中のファイルに当たる。検索は手元の Chrome で実測し原本に書く |
| A8 | 雛形の既定ではどこにもデプロイしない（H24） | E3。生成器とフックはデプロイ・送信をしない。`gh-deploy` では既定で差し込まない | テストの試料（偽の MkDocs の `File` でフックを呼び、`gh-deploy` で 0 頁・`public` で差し込む・`off` で 0 頁。本体にデプロイ・送信の呼び出しが無い）。雛形の CI は #1610 |
| A9 | 索引の各行の `リンク` が、生成したサイトの見出しの id と一致する（日本語の見出しを含む試料で、既定の slugify なら赤になる陽性対照つき。H26） | E5・E3。生成した索引と手で書く profile のどちらも | テストの試料（HTML の id の照合の関数）と、`--mkdocs` の本物のビルド（既定の `toc` で警告して `--strict` が落ちる・`pymdownx.slugs.slugify(case="lower")` で通る） |
| A10 | design-system が書くのは `build/design-system/` だけ（印 `.design-system-site`）で、印の無い同じ名前のディレクトリに中身があれば書かない。ガイドの文書・`mkdocs.yml`・正本・コミットした生成物を書き換えない | E1〜E3 | テストの試料（実行の前後の木の比較・印の無いディレクトリで 5） |
| A11 | 全部の頁に版・表の出どころ（作業ツリーか参照と SHA）・生成器の版を書く | E1〜E3 | テストの試料 |
| A12 | 頁に内部の層（`D-`）の番号と行が出ない（H23） | E1〜E3 | テストの試料（`D-` の番号を根拠に持つ行） |
| A13 | 本体と薄いフックの定数が `references/outputs.md` と一致する | — | テストの突き合わせ（崩すと落ちる） |
| A14 | 手で書く profile の層の表の頁が、先頭の 3 列を決まった形・後ろの列をそのまま出し、作業中かを宣言した系列のタグで示し、切れたリンクに印を付ける（H21） | E1〜E3・E5 | テストの試料（一時の git リポジトリ・系列のタグ・切れたリンク） |

この環境では証明できないもの（未証明）: なし（`mkdocs build --strict` と `file://` の行き来は手元の本物の MkDocs で確かめる——CI には MkDocs が無いので、その部分は手元の実行の結果を PR に貼る。検索は実測の結果を書くことが受入基準で、効くことは基準でない）。

生成物: なし（頁は `build/design-system/` に作りコミットしない。コミットする生成物——索引・トークン・キット——は変えない。`skill-metrics.py` の対象の `SKILL.md` は dev-loop だけで、この周は触らない）。

必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1 パス目と 2 パス目に渡す（2 パス目が「該当なし」なら初回の 2 つ）。

## 未解決の判断・確認待ち

- なし（穴は上の推奨で決めた。確認の Issue は親が立てる）

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）
- 実験: なし（まだ）

```dev-loop-gates
周の base: 455337243d6f87fcfb10bbe08a8714581b8fcfdb
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| CI に MkDocs が無いので、本物の `mkdocs build --strict`・`file://` の相対の参照・既定の slugify で落ちること（A1・A7・A9 の一部）は CI で回らない | 採った: テストの `--mkdocs <mkdocs>` で手元で回し、結果を PR に貼る。CI の部分は偽の MkDocs の `File` でフックを呼び、id の照合は関数を HTML の文字列に当てる | `test-build-mock.py --browser`・`test-init-mkdocs.py` と同じ線（CI に MkDocs と Material の組が無い） |
| `file://` で検索が効くか（A7 の括弧） | 実測して `outputs.md` に書いた: Material 9.7.1 の `search`・`offline` で「Initializing search」のまま 0 件（ネットワークを切った回も切らない回も）。`https://unpkg.com/iframe-worker/shim` を読みにいく。行き来と見本の描画はできた | 受入基準は「実測して書く」で、効くことは基準でない。テーマの側の挙動で、design-system の頁は外を読まない |
| 生成した索引のリンクがサイトの頁に当たるか（`site_target` の対応）は、CI の変異では見ていない | 採った: `--mkdocs` の本物のビルドでフックが確かめ、警告 0 で通ることを見る | 対応の表を CI で見るには本物の頁の id が要る |
| 散文の頁の中の相対のリンク・画像は書き換えない | 採らなかった（書き換え） | docstring の守らないもの。サイトの頁の場所から解けないと `--strict` で落ちる——散文はリンクを書かない形で書く |
| 雛形（#1610）の CI がデプロイしないこと（A8 の「雛形の既定」） | この周では生成器とフック（`gh-deploy` で差し込まない・送信の手段を持たない）まで | 雛形のリポジトリは #1610 |
| `release-v<n>` の有無は、`--at` で作ってもリポジトリのタグで見る | 採った | リリースはタグそのものなので、作った時点のリポジトリのタグが正 |
| 前回のレビュー会の時点からの差分の印（Issue 本文の括弧） | 採らなかった（`触らない:`） | 受入基準に無い。PR コメントの残課題に書く |

## 実機確認（手元）

- `python3 scripts/test-build-site.py --mkdocs <リポジトリの .venv/bin/mkdocs>`（MkDocs 1.6.1）: pymdownx の slugify で `mkdocs build --strict` が 0・差し込んだ頁 11・相対の参照の切れ 0、既定の slugify で日本語の見出しへのリンクの警告により非 0（陽性対照）。
- 手元の Chrome 158 のヘッドレスで、Material 9.7.1・`offline` のガイドを `file://` で開いた（scratchpad の使い捨ての `measure.mjs`）: 入口からトークンの頁へ移れた・部品の見本 6 つが描けた・検索は「Initializing search」のまま。外へのリクエストは unpkg の iframe-worker と Google Fonts（`theme.font: false` で Google Fonts は消えた）。

## 経験の還元（手順 8）

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H19〜H27 の確認の Issue は親が立てる）
