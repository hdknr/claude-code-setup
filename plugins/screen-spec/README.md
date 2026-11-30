# screen-spec

画面設計書を [spec-loop](../spec-loop/README.md) とは別に持つプラグインです（計画は [#1081](https://github.com/hdknr/claude-code-setup/issues/1081)）。
画面の仕様を、表（画面・項目・遷移の 3 つの CSV）と散文の仕様書の組み合わせで持ち、表を spec-loop の版の重ね方で重ねた全体に検査を当てます。

screen-spec は spec-loop の決まり（Q&A 表・版の重ね方・未決定の印）に従い、spec-loop は screen-spec に依存しません。画面の無い案件では spec-loop を単独で使えます。

いまは表の検査と、画面設計書を始めて画面を足すスキル（`init`・`add`）と雛形と、表から UI モックを作る生成器（前の版・前回の会からの差分の印とレビュー会の進め方を含む）と、実現方式の profile（`web-spa`）と、その上に重ねる外部の profile（組織の開発ガイドなど。検査が読んで節の既定の答えを推奨として Q&A の起票の候補に出し、`init` が書く——基盤の profile が名指せば初期値にする）と、案件が名指すデザインシステムの部品の語彙で項目の `部品` を照らすこと（#1606）と、そのデザインシステムの描画キットの部品とトークンで UI モックを描くこと（#1614）と、MkDocs で表とモックを見せるフックまでです。

## スキル

| スキル | すること |
| --- | --- |
| `/screen-spec:init` | spec-loop の正本の作業中の版に `requirements/screens/` を用意する（3 つの表・案件ごとの設定・共通仕様・仕様書の雛形） |
| `/screen-spec:add` | 画面ID を採番し、画面の表に 1 行足し、仕様書とワイヤーフレームの雛形を置く |

どちらも Q&A 表を書かず、Q&A の番号を振りません。書くのは同梱のスクリプト（`scripts/write-screens.py`）で、書いた後に検査を走らせます。

## 中身

| 場所 | 何があるか |
| --- | --- |
| `references/tables.md` | 画面・項目・遷移の表の置き場所・列・決まった値と、検査の項目と終了コード |
| `references/prose.md` | 散文の仕様書の形（表とのつながり・節の名前と順・空の節と N/A）・雛形・書き方・レビュー観点・共通仕様 |
| `references/profiles.md` | 実現方式の profile（選び方・足す列と節・方式が未定のとき・外部の profile の上乗せ（設定の行・画面の層の表・語彙と既定・既定の答え・基盤の profile から引く初期値・受け付ける形式の版）・`web-spa` の列と小見出しと誰が決めるか） |
| `references/design-system.md` | デザインシステム——名指す設定の行・部品の層の読む側の形と受け付ける形式の版・項目の `部品` の語彙・見出し行（`add`・モック・MkDocs が足した列を受け付ける判定）・描画キットの読む側の形（#1614）・`init`・読めないとき・版を上げたときの起票の候補（#1608） |
| `references/spec-loop.md` | spec-loop との境目——対応する spec-loop の版の範囲・spec-loop の見つけ方・Q&A の番号を振らないこと |
| `references/mkdocs.md` | MkDocs のフックの決まり——登録（spec-loop の登録の口）・このプラグインの見つけ方・表を仕様書の節に出す行と列・版ごとのモックの置き場所 |
| `references/mock.md` | UI モックの生成器の決まり——出力の置き場所・種別ごとの描き方・デザインシステムで描くこと（#1614）・説明の欄・共有の層だけを出すこと・差分の印・レビュー会の進め方・未回答と未反映・描き方の差し替え・何で作ったかの印・終了コード |
| `scripts/check-screens.py` | 表と散文の仕様書の検査（標準ライブラリのみ。spec-loop のスクリプトを読み込む） |
| `scripts/check-design-diff.py` | 案件が名指すデザインシステムの 2 つのタグを比べ、項目の `部品` と Q&A の `質問` が指す行の変わった・消えた・リンクの切れたを起票の候補に出す（#1608。読むだけ。`check-screens.py` を読み込む） |
| `scripts/build-mock.py` | 表から UI モック（HTML 1 枚）を生成する（標準ライブラリのみ。`check-screens.py` を読み込む） |
| `scripts/write-screens.py` | `init`・`add` のスキルが呼ぶ書き込み（表と雛形を置く・画面ID を採番する・MkDocs のフックを登録する。標準ライブラリのみ） |
| `scripts/mkdocs-pages.py` | MkDocs のフックの本体（表を仕様書の節に出す・版ごとのモックをサイトに置く。正本に登録した薄いフックが読み込む） |
| `templates/` | MkDocs の正本に登録する薄いフック（`mkdocs/screen_spec_pages.py`）・仕様書（`spec.md`）・共通仕様（`common.md`）・ワイヤーフレーム（`wireframe.xml`。drawio の中身で、拡張子を `.drawio` にしない——このリポジトリの図の検査が `diagrams/` の外の `.drawio` を止めるので）の雛形 |
| `profiles/` | profile ごとの雛形（`web-spa/spec.md`＝仕様書の末尾の節、`web-spa/common.md`＝共通仕様の節） |
| `skills/` | `init`・`add` のスキル |

## 検査を走らせる

```bash
python3 scripts/check-screens.py <正本リポジトリの docs ディレクトリ> [--upto <n>] [--spec-loop <spec-loop のプラグインの根>]
```

終了コードと出力の形は `references/tables.md` の「検査」を正とします。

## デザインシステムの版を上げるとき

```bash
python3 scripts/check-design-diff.py <正本リポジトリの docs ディレクトリ> [--upto <n>] [--old <タグ>] [--new <タグ>] [--spec-loop <spec-loop のプラグインの根>]
```

案件が名指すデザインシステムのタグと新しいリリース（無ければ手元の clone の最新の `release-v<n>`）を比べ、項目が使う部品・Q&A の質問が指すパターンと規則のうち、変わった・消えた・リンクの切れた行を起票の候補に出します（番号は振りません）。決まりは `references/design-system.md` の「版を上げたとき」を正とします。

## UI モックを作る

```bash
python3 scripts/build-mock.py <正本リポジトリの docs ディレクトリ> [--upto <n>] [--since <前回の会のコミットかタグ>] [--spec-loop <spec-loop のプラグインの根>]
```

`<docs の親>/build/mock/v<n>/index.html` に書きます（commit しない）。v2 以降は前の版から、`--since` を渡すとその時点から変えた画面・項目・遷移に印が付き、モックの「レビュー会の進め方」から今回の会の質問の画面に飛べます。決まりは `references/mock.md` を正とします。
案件がデザインシステムを名指していれば、その描画キットで部品とトークンを描きます——手元の clone が要り、読めなければ作りません（`references/mock.md` の「デザインシステムで描く」）。

## MkDocs で見せる

```bash
python3 scripts/write-screens.py mkdocs <正本リポジトリの docs ディレクトリ>
```

spec-loop の MkDocs の雛形のフックに、このプラグインのフックを登録します（`mkdocs.yml` は書き換えません）。画面の表の行が仕様書の節に表として出て、
ビルドのときに版ごとのモックが `build/mkdocs/mock/v<n>/` に生成されて（`build-mock.py` の出力の `build/mock/` は書き換えません）`docs/mocks.md` に載ります（サイトのモックには基準の時点（`--since`）からの差分の印を付けません。前の版からの印は付きます）。決まりは `references/mkdocs.md` を正とします。
