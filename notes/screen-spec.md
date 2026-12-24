# screen-spec プラグインの構成

> 読むとき: `plugins/screen-spec/` を触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `screen-spec/` - 画面設計書を spec-loop とは別に持つプラグイン（#1081。**spec-loop の決まりに従い、spec-loop は screen-spec に依存しない**。
    いまは表の検査と、スキル `init`・`add` と雛形と、UI モックの生成器（差分の印とレビュー会の進め方——#1096）と、profile `web-spa`（#1094）と、MkDocs のフック（#1098）まで）
    - `references/` - **表の形の原本**（画面・項目・遷移の 3 つの CSV の列と決まった値・案件ごとの設定（`settings.csv`）・`init` と `add`（採番）・検査と終了コードは `tables.md`、
      散文の仕様書の節・雛形・書き方・レビュー観点・共通仕様は `prose.md`、実現方式の profile（列・節と小見出し・方式が未定のとき・誰が決めるか）は `profiles.md`、
      対応する spec-loop の版の範囲と spec-loop の見つけ方は `spec-loop.md`、UI モックの生成器の決まりは `mock.md`、画面の入力と API の入力を照らす調べる道具の決まりは `input-contract.md`）
    - `profiles/` - profile ごとの雛形（`web-spa/`。仕様書の末尾の節と共通仕様の節。**`init` が案件の雛形と共通仕様の末尾に足す**）。
      **profile の列は表の見出し行に入るので、profile は表を置く最初の版で決める**（見出し行は版の間で変えない——#1105）
    - `skills/init/`・`skills/add/` - 画面設計書を始める・画面を 1 つ足すスキル（#1093。`/screen-spec:init`・`/screen-spec:add`）。**書き込みは同梱のスクリプトがし、スキルは値を利用者と決めるだけ**。
      **Q&A 表を書かず、番号を振らない**。共有の `references/` と `scripts/` を `../../` で指すので、**素のスキルとしては張れない**
    - `templates/` - 仕様書（`spec.md`。表で持つ節は表を出す印だけ）・共通仕様（`common.md`）・ワイヤーフレーム（`wireframe.xml`）の雛形。
      **ワイヤーフレームの雛形の拡張子を `.drawio` にしない**——`check-diagram-freshness.py` が `diagrams/` の外の `.drawio` を止める
    - `scripts/write-screens.py` - `init`・`add` のスキルが呼ぶ書き込み（#1093。`hint`・`init`・`add`）。作業中の版の `requirements/screens/` に表と雛形を置き、
      **画面ID をどの版の生の表の鍵とも重ねずに採番する**。`check-screens.py` を読み込み、spec-loop の見つけ方・版の範囲・表の列を共有する（写さない）。
      **書けないときは 1 つも書かない**。**`init` の `--profile` と `--external` を両方省くと、基盤の profile（platform-spec の `shared/platform/settings.csv`）の画面の層の `重ねる先` が初期値になる——platform-spec は読み込まず、設定の置き場所と項目名は写し**（#1460。決められなければ 4 で止まる）。守る／守らないは docstring を正とする。テストは `scripts/test-write-screens.py`
    - `scripts/check-screens.py` - 画面の表と散文の仕様書を、**spec-loop の重ね方（`merge-versions.py` の `merge`）で重ねた全体**に当てる検査（#1092。
      表どうし・入口から辿れること・遷移の無いボタン・Q&A の根拠・成果物の表への参照・未決定の印・散文の節）。**spec-loop の決まりは写さずに読み込み**（Q&A の番号の形・未決定の印・成果物の表の置き場所も）、
      **検査の前に spec-loop の版が対応の範囲かを確かめて、外なら 4 で止まる**。**ファイルを書かず、Q&A の番号を振らない**（起票の候補を出すだけ）。
      **`settings.csv` が外部の profile を名指したときだけ、spec-loop の `external-profile.py` を読み込んで画面の層を `web-spa` などの上に重ね、語彙・種別の既定・足す列を見る——読めない・`重ねる先` が食い違う・既定がその列に書けない値（同じ列の語彙・core の決まった値の外。#1571）・`種別`・`ステータス` の語彙が決まった値と 1 つも重ならない（#1581）なら 4**（#1458。決まりの原本は `references/profiles.md` の「外部の profile」）。
      **画面の層の種類 `答え` の行（既定の答え）は、`web-spa` の「誰が決めるか」で共有（推奨とリンクつき）・内部の起票の候補に分けて出す——番号を振らず、Q&A 表の `質問` に行の ID があれば出さない**（#1459）。
      **外部の profile とデザインシステムを両方名指した案件では、外部の profile の任意の層 `デザインシステム`（範囲は `release-v<n>` の n）・`部品の対応` を照らし、外れれば 4、合えばデザインシステムのパターンを利用者が決める部分の既定の答えにする**（#1612。原本は `references/design-system.md` の「UI プロファイルとの組み合わせ」）。
      **`settings.csv` の `デザインシステム` の行（`<持ち主>/<リポジトリ> <名前> <タグ>`）が名指したときだけ、索引の層 `部品` を同じ `external-profile.py` で読み（design-system のスクリプトは読み込まない）、`screen-items.csv` の最後の列 `部品` の値を層の `ID` か `名前` に照らす——読めなければ 4、タグが `release-v<n>` でなければ警告**（#1606。決まりの原本は `references/design-system.md`）。
      **`add`・モック・MkDocs は、外部の profile かデザインシステムを名指した案件の見出し行の足した列を、それらを読まずに受け付ける（`header_accepts`）**。
      **種類 `ボタン` の `エラーメッセージ`（押した操作が失敗したときのエラー。モックの失敗の分岐——#1815）は違反にしない**（列の意味の原本は `references/tables.md`）。
      **`settings.csv` の外枠の行（#1810）は `frame_setting` で読み（モックも同じこれで読む）、形の誤りを違反に、外枠を描く画面に欠けた外枠の項目（`frame_menu` の並び）を警告に出す——止めない**。
      **項目の表の任意の列 `入力の形`・`選択肢`（#1811。core の列の直後に組で置く——`core_columns`）を見て、語彙の外の入力の形・入力でない項目に書いた値・選択肢の空の要素と重なり・選択肢に無い `例` を違反に、ラジオボタン・選択で選択肢が空を 3 に数える**（列の原本は `references/tables.md` の「入力の形と選択肢」）。
      **遷移の表の任意の列 `出すまとまり`（#1812。core の列の直後——`OPTIONAL_COLUMNS`）を見て、遷移元と遷移先が違う遷移・ボタンでない `きっかけ`・遷移元の画面に無いまとまり・きっかけのボタンを含むまとまり・空の要素と重なりを違反に数える**（列の原本は `references/tables.md` の「押すと出すまとまり」）。
      **項目の表の任意の列 `出す利用者`（#1813。入力の形・選択肢の組の後ろ——任意の列の組 `OPTIONAL_GROUPS` は組ごとに置いても置かなくてもよい）を、spec-loop の権限一覧（`roles.csv`）の見出しのロールに照らし（`role_matrix`——モックも読む）、一覧に無い利用者・権限一覧が無いのに書いた利用者・空の要素と重なりを違反に数える**（列の原本は `references/tables.md` の「出す利用者」）。
      守る／守らないは docstring を正とする。テストは `scripts/test-check-screens.py`・`scripts/test-build-mock-frame.py`）
    - `scripts/build-mock.py` - 画面の表から **UI モック（HTML 1 枚）を生成する**（#1095。`check-screens.py` を読み込み、同じ重ね方の表から `<docs の親>/build/mock/v<n>/index.html` を書く——commit しない）。
      **外を読まず**、表は許可した列だけを JSON で埋め込み、**どのセルからも内部の層の番号（`D-`）を外す**。描き方の差し替えは版の外の `screen-spec/renderers/<画面ID>.js` で、
      **版の中に `renderers` のディレクトリが在れば止める**。版・表の出どころ・生成器の版・描き方のファイルのコミットを書き込む。**表の検査の結果に依らず作る**。
      前の版から（spec-loop の `diff-versions.py` を読み込む）・基準の時点（`--since`。一時ディレクトリに取り出して重ねる）から変えた画面・項目・遷移に印と根拠の Q&A の番号を付け、
      レビュー会の進め方（今回の会の質問 → 画面）・未回答の注記を出し、画面に掛かる回答の未反映を警告する（#1096）。
      **案件がデザインシステムを名指していれば、その描画キット（索引の層 `参照` の `kit-css`・`kit-js`）を手元の clone のタグの時点から読んで埋め込み、`部品` のある項目をその部品の描き方で、
      無い項目を種類の部品の見た目（トークン）で描き、見出しの注記に見た目の出どころを出す——読めなければ書かずに 4。design-system のスクリプトは読み込まない。名指さない案件のモックは前と同じバイト**（#1614）。
      **説明の開閉（既定は `settings.csv` の `説明の既定`。値の読み方と違反は `check-screens.py` の `explain_setting`）・画面だけの表示（`?view=app`）・`#stage` の外の遷移の分岐の欄を持つ**（#1807。決まりは `references/mock.md` の「画面本体と説明を分けて見る」）。
      **版の外の見本のデータ（`screen-spec/samples/` の CSV。架空で仕様ではない）を埋め込み、一覧に複数の行を描いて押した行で行き先の中身を出し分ける——見本を置かない案件のモックは前と同じバイト**（#1814。決まりは `references/mock.md` の「見本のデータ」）。
      決まりの原本は `references/mock.md`、守る／守らないは docstring を正とする。**種類 `ボタン` の `エラーメッセージ` を失敗の分岐にし、押すと `#stage` の外の欄に遷移と失敗を並べ、失敗を選ぶと画面を移さずにボタンの直後にエラーを出す——失敗を持たない案件のモックは前と同じバイト**（#1815。決まりは `references/mock.md` の「失敗の分岐（#1815）」）。
      **`settings.csv` の外枠の行（読み方は `check-screens.py` の `frame_setting`、メニューの並びは `frame_menu`）で、外枠のまとまりを左のサイドメニューにどの画面でも同じ並びで描き、いまの画面の項目を選択中にし、主ボタン・中央のカード・製品の画面の注記を描く——設定を置かない案件のモックは前と同じバイト**（#1810。決まりは `references/mock.md` の「外枠（#1810）」）。
      **レビュー会の進め方の推奨の印 `（推奨）` は、下位の選択肢を持つ推奨の選択肢では親の文の直後・下位の括弧の前に置く——見分け方は spec-loop の `qa-to-pptx.py` の `marked_option` を読み込み（JS に写さない）、印の位置が末尾でない選択肢の無い案件のモックは前と同じバイト。`marked_option` の無い spec-loop では末尾に付けて警告する**（#2072。決まりは `references/mock.md` の「レビュー会の進め方」）。
      **項目の表の `入力の形` が `ラジオボタン`・`選択` の入力の項目を、`選択肢` のラジオボタンの組・選択（`<select>`）で描き、選んだ値を入力の値にする——列を持たない案件・列が空の案件のモックは前と同じバイト**（#1811。決まりは `references/mock.md` の「入力の形（#1811）」）。
      **遷移の表の `出すまとまり`（遷移元と遷移先が同じ遷移）が名指すまとまりを、そのボタンを押すまで隠し、ほかの画面に移ると（戻っても）また隠す——列を持たない案件・列が空の案件のモックは前と同じバイト**（#1812。決まりは `references/mock.md` の「押すと出すまとまり（#1812）」）。
      **道具の帯の「見ている利用者」で権限一覧（spec-loop の `roles.csv`。読み方は `check-screens.py` の `role_matrix`）のロールを選ぶと `?viewer=<ロール>` で開き直し、項目の `出す利用者` がそのロールを挙げない項目・`操作` がそのロールに `不可` の遷移を表から外して描く——隠すものの無い案件のモックは前と同じバイト**（#1813。決まりは `references/mock.md` の「見ている利用者（#1813）」）。**見本のデータの一覧からも、隠した一覧の列と同じ名前の列を見出しと値ごと外す（1 列目が外れる一覧は行ごとの見本を使わない）——外す列の無い案件のモックは前と同じバイト**（#1847）。
      テストは `scripts/test-build-mock.py`・`scripts/test-build-mock-design.py`・`scripts/test-build-mock-samples.py`・`scripts/test-build-mock-failures.py`・`scripts/test-build-mock-frame.py`・`scripts/test-build-mock-inputs.py`・`scripts/test-build-mock-reveal.py`・`scripts/test-build-mock-viewer.py`・`scripts/test-build-mock-agenda.py`）
    - `scripts/mkdocs-pages.py`・`templates/mkdocs/screen_spec_pages.py` - **MkDocs のフック**（#1098）。正本に登録するのは薄いフック（screen-spec を環境変数 `SCREEN_SPEC_PLUGIN` か
      プラグインの記録から探して本体に渡すだけ）で、**`write-screens.py mkdocs` が spec-loop の `init-mkdocs.py --hook` で登録する（`mkdocs.yml` を書き換えない）**。
      本体は画面の表の行を仕様書の「表で持つ」節に表として出し（共有の層だけ・未決定のセルに `⚠️` の飾り）、ビルドのときに版ごとのモックを `build-mock.py` の `build` で作って（**基準の時点（`--since`）は渡さない**——サイトのモックに前回の会からの印は付かない）
      `build/mkdocs/mock/v<n>/`（`build-mock.py` の出力の `build/mock/` と分ける）に書いてサイトの `mock/v<n>/index.html` に置き、spec-loop の口（`spec_loop_mocks`）で `docs/mocks.md` の版ごとの節に載せる。**見つからなければ警告と注意書き（黙って空にしない）**。
      決まりの原本は `references/mkdocs.md`、守る／守らないは docstring を正とする。テストは `scripts/test-screen-spec-pages.py`）
    - `scripts/check-design-diff.py` - **案件が名指すデザインシステムの 2 つのタグ（設定のタグか `--old` と、`--new` か手元の clone の最新の `release-v<n>`）を比べ、項目の `部品` と Q&A 表の `質問` が指す部品・パターン・規則の行の変わった・消えた・リンクの切れたを起票の候補に出す**（#1608。
      **番号を振らない。読むだけ**。設定と表の読み方・spec-loop の見つけ方は `check-screens.py`、タグの読み出し・層・リンクは spec-loop の `external-profile.py` を読み込む——写さない。design-system のスクリプトは読み込まない。
      決まりの原本は `references/design-system.md` の「版を上げたとき」、守る／守らないは docstring を正とする。テストは `scripts/test-check-design-diff.py`）
    - `scripts/survey-input-contract.py` - **画面の入力の項目と、その画面が呼ぶ入口（中間表現の `operation`）の入力を照らし、食い違いと対応の引けない箇所を件数と種類で出す調べる道具**（#1596。
      **関門ではない**——件数に依らず 0。関門の置き場所と対応の持たせ方は、案件の正本に当てた結果を見てから決める）。画面と項目の対応は正本の外に置く対応の CSV（`--map`）で渡せ、無ければ `機能` の列と名前の一致で引く。
      **既定の出力は件数と種類だけ（名前・ID・パスを出さない）**、`--detail` で ID とパス。読むだけ。`check-screens.py` を読み込む（写さない）。
      決まりの原本は `references/input-contract.md`、守る／守らないは docstring を正とする。テストは `scripts/test-survey-input-contract.py`）
