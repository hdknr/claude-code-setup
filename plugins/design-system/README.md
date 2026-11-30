# design-system

デザインシステムを [spec-loop](../spec-loop/README.md) の決め方（Q&A 表・レビュー会・承認・版）で作るプラグインです（設計は [#1613](https://github.com/hdknr/claude-code-setup/issues/1613)、親は [#1609](https://github.com/hdknr/claude-code-setup/issues/1609)）。
デザインシステムは、組織のシステム構築ガイドの文書のリポジトリの中に置き、そのリポジトリで design-system と spec-loop を使って進めます（ガイドに何を含めるかは任意で、デザインシステムだけのガイドもあります）。表（トークン・部品・部品の仕様・パターン・規則）を検査し、
使う側（案件の screen-spec・組織の UI プロファイル）が読む生成物と、人間がレビューするドキュメントの頁（ガイドのサイトに差し込む）を作ります。

**デザインシステムと UI プロファイルは別の概念です**——デザインシステムは見た目と振る舞いのルール（技術に依存しない）、UI プロファイルはそれを実装する方式（組織ごとの screen-spec の外部の profile）で、UI プロファイルがデザインシステムを参照します。

design-system は spec-loop の決まりに従い、**spec-loop は design-system に依存しません**。

いまは設計の原本と、`init` のスキル・書き込み・機械の検査（#1618）と、生成物（索引・DTCG のトークン・描画キット）の生成器（#1619）と、レビューのスキル・判定役・レビューの記録の検査（#1621）と、ガイドのサイトに差し込むドキュメントの頁の生成器とフック（#1611）と、索引の層 `規則` を Domain Checker の照合先の一覧にして出すスクリプト（#1605）と、UI プロファイルへの引き渡しの Issue の本文の生成器と登録のスキル（#1622）と、雛形のリポジトリの原本とそれを写すスクリプト（#1610。公開リポジトリを作るのは利用者——`references/template.md` の「公開する」）までです。

## 中身

| 場所 | 何があるか |
| --- | --- |
| `references/spec-loop.md` | spec-loop との境目——読み込むもの・使う段と使わない段・対応する spec-loop の版・spec-loop の見つけ方・spec-loop に要る口 |
| `references/tree.md` | ガイドのリポジトリ（世界観と構成要素）の木・設定・5 つの表の列・散文・profile と並べる形 |
| `references/outputs.md` | 生成物——索引（`spec-profile/<名前>/`）・DTCG のトークン・描画キット・ドキュメントのサイトと、コミットと鮮度・使う側が読む時点 |
| `references/review.md` | 1 周の形・誰が決めるか・機械の検査・判定役・レビューの記録・レビューを抜ける条件 |
| `references/template.md` | 雛形のリポジトリ——原本の中身・名前を直すファイル・置き換える印・写すときに作るもの・公開と写し直しの手順・雛形の CI |
| `references/handoff.md` | UI プロファイルへの引き渡しの Issue（単位・本文・印・置き場所・複数の UI プロファイル・dev-loop が印を読まないこと） |
| `scripts/check-design-system.py` | 機械の検査——spec-loop の重ね方で重ねた全体の表・設定・散文に当て、違反と起票の候補を出す（`references/review.md` の「機械の検査」）。spec-loop の関門（`design-gate.py`）が子のプロセスで呼ぶ |
| `scripts/build-outputs.py` | 生成器——検査を先に当て、索引（`spec-profile/<名前>/`）・DTCG のトークン（`tokens/`）・描画キット（`kit/`）をガイドのリポジトリの根に作る。`--check` は書かずに比べる（`references/outputs.md` の「生成器」） |
| `scripts/domain-rules.py` | 照合先の一覧——名指したタグの時点の索引の層 `規則` を、spec-review の Domain Checker の照合先の一覧（Markdown）にして標準出力に出す。読むだけ（`references/outputs.md` の「規則の層（#1605）」） |
| `scripts/design-sources.py` | 案件の `design/sources.csv` の初期値——名指したタグの時点の索引の層 `参照` を、`全体` の行の CSV にして標準出力に出す。`--write` で、案件に無いときだけ書く（上書きしない）（`references/outputs.md` の「参照の層（#1607）」） |
| `scripts/build-site.py` | ドキュメントの頁の生成器と MkDocs のフックの本体——最新の版を重ねた全体から、トークン・部品（描画キットの見本）・パターン・規則・変更履歴・Q&A・手で書く profile の層の表の頁を `build/design-system/` に作り、ガイドのサイトの `design-system/` に差し込む。変更の印・未決定と未反映の飾り・版と出どころ。`--at` でタグの時点から作る（`references/outputs.md` の「ドキュメントのサイト」） |
| `scripts/handoff.py` | 引き渡しの本文の生成器——`release-v<n>` のタグの時点の木を前のリリースと比べ、変わった部品ごと（指すトークンは別名を解いた値で比べる）・トークンで 1 件・パターンごとに、印 `<!-- design-system-handoff: v1 -->` で始まる本文を `build/design-system-handoff/` に作る。UI プロファイルを名指せば部品と実装の対応を出す。登録はしない（`references/handoff.md`） |
| `skills/handoff/` | `/design-system:handoff <n>`——名指す UI プロファイルを利用者と決めて本文を作り、一覧を見せて登録するかと登録先（UI プロファイルの実装のリポジトリ）を確かめてから `gh issue create` で登録する |
| `scripts/export-template.py` | 雛形の原本を公開リポジトリに入れる形に写す——名前を直し、写した元（版とコミット）を書き、フックと生成物を作る。GitHub には何もしない（`references/template.md`） |
| `templates/guide/` | 雛形のリポジトリの原本（ガイドの形。表の例・ガイドの文書の骨組み・検査だけをする CI。生成物は写すときに作る） |
| `templates/mkdocs/design_system_pages.py` | ガイドの `hooks/` に写して `mkdocs.yml` の `hooks:` に登録する薄いフック（design-system を探して本体に渡すだけ） |
| `scripts/write-design.py` | `init` のスキルが呼ぶ書き込み（`hint`・`init`）——作業中の版の `requirements/design/` に設定・5 つの表・散文の雛形を置く |
| `scripts/check-design-review.py` | レビューの記録（`design-review/v<n>.csv`・`v<n>-findings.csv`）の形の検査（`check`）と、レビューを抜ける条件の判定（`exit`。機械の検査を読み込んで当て直す）（`references/review.md` の「スクリプト」） |
| `agents/` | 判定役 3 体——`state-checker`（状態）・`accessibility-checker`（アクセシビリティ）・`rule-checker`（規則）。書き込みツールを持たず、`model` を書かない（`references/review.md` の「判定役」） |
| `skills/review/` | `/design-system:review`——検査を当て、判定役に突かせ、指摘を振り分けて記録に足し、抜ける条件を確かめる。起票の候補は検査が出し、番号は req-loop が振る |
| `skills/init/` | `/design-system:init`——置く値（名前・表示名・モード）を利用者と決め、上のスクリプトで置いて検査が通ることを確かめる |
| `templates/` | 散文の雛形（`principles.md`）と、ガイドに写す MkDocs のフック（`mkdocs/`）と、雛形のリポジトリの原本（`guide/`） |

## 出所

原本が「記事」と引くのは、デザインシステムの基本をまとめた記事 <https://hdknr.github.io/blogs/posts/2026/11/design-system-basics/> である（親 #1609 の本文が参考に挙げたもの）。

## 子の Issue

設計（#1613）の後に、次の順で入れます。

| 段 | 中身 | Issue |
| --- | --- | --- |
| 1 | spec-loop: 5 つの表を行の単位で重ねる登録と、「見た目」の線と、レビュー会の資料の注記とリンクの文（`references/spec-loop.md` の「spec-loop に要る口」の 1・2・4） | #1617 |
| 2 | design-system: `init` のスキルと書き込み、表の形の確定、機械の検査（`references/tree.md`・`references/review.md` の「機械の検査」）。既存の UI の棚卸しを起こせるかもここで決める（`references/spec-loop.md` の「既存の UI の棚卸し」） | #1618 |
| 3 | design-system: 生成物——索引・DTCG のトークン・描画キットと `--check`（`references/outputs.md`）。索引の層 `規則` は #1605（Domain Checker の照合先の一覧を出す `scripts/domain-rules.py` も）、層 `参照` は #1607 が使う側として確定させる | #1619（#1605・#1607 はこの段の後。#1605・#1607 は入った） |
| 4 | design-system: ドキュメントのサイト | #1611 |
| 5 | spec-loop: 関門と、正本の根のディレクトリの名前を変える口（`references/spec-loop.md` の「spec-loop に要る口」の 3・5）。名前を変える口は dev-loop の 2 本（正本を探す側）も読む | #1620 |
| 6 | design-system: レビューのスキルと判定役（`references/review.md` の「判定役」） | #1621 |
| 7 | design-system: UI プロファイルへの引き渡し（`references/handoff.md`）と、dev-loop が印を読むか（読まないと決めた） | #1622（入った） |
| 8 | 雛形のリポジトリの原本と公開——雛形はガイドのリポジトリの形（ガイドの文書とデザインシステムを含める。`references/tree.md` の「ガイドのリポジトリ」。原本と写す手順は `references/template.md`） | #1610（原本と写すスクリプトが入った。公開は利用者） |

デザインシステム・UI プロファイル・基盤の profile は 1 つのリポジトリに共存させてよく、組織のガイドラインの束として案件に一括で渡せる（`references/tree.md` の「モノレポで共存させる」）。リポジトリはいつも**組織のシステム構築ガイドの文書のリポジトリ**で、ガイドの文書が全体の世界観を説明し、デザインシステム・UI プロファイル・基盤の profile をその構成要素として持つ（`references/tree.md` の「ガイドのリポジトリ」）。人が読む入口はガイドのサイト 1 つで、design-system はそこへ頁を差し込む（`references/outputs.md` の「ドキュメントのサイト」）。design-system を使うには、正本のディレクトリの名前を変える spec-loop の口が前提になる——ガイドのリポジトリの `CLAUDE.md` に `正本のディレクトリ: design-system` と書く（#1620 で入った。`references/spec-loop.md` の「spec-loop に要る口」の 5）。

使う側（screen-spec）の Issue は #1606（案件がデザインシステムを名指す。束の基盤の profile から初期値を引く形もここ）・#1612（UI プロファイルとの対応）・#1614（UI モックを描画キットで描く）・#1608（版を上げたときの起票の候補）です。
