#!/usr/bin/env python3
"""画面・項目・遷移の表から、UI モック（HTML 1 枚）を生成する。

usage: python3 build-mock.py <docs ディレクトリ> [--upto <n>] [--since <コミットかタグ>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/mock.md` である**（このプラグインの中にある）。下の定数（出力の置き場所・描き方のファイルの置き場所と名前・
版の中で止めるディレクトリの名前・出す列・説明の欄に出す画面の列）はその写しで、
**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-build-mock.py` が突き合わせる。**

- **表の置き場所・列・種別・散文の節と、spec-loop の見つけ方・版の範囲・重ね方は `check-screens.py` を読み込む**（写さない）。
  重ね方は spec-loop の `merge-versions.py`、内部の層の Q&A の番号の形は spec-loop の `check-qa-csv.py`（どちらも `check-screens.py` 経由）。
- v1〜v<n>（`--upto` を省くと作業中の版 = 番号が最大の版）を重ねた表から、`<docs の親>/build/mock/v<n>/index.html` を書く。
- 出力は HTML 1 枚。表（許可した列だけ）を JSON にして埋め込み、描き方の JS も埋め込む。外のファイル・CDN を読まない。
- **描き方の差し替え**: `<docs の親>/screen-spec/renderers/<画面ID>.js`（素の JS。関数の本体として `ctx` を受ける）を埋め込む。
  **`<docs>/screen-spec/renderers/`（`docs/` の下でも版のディレクトリの外。#1542）を、根の直下より先に探し、両方に在れば何も書かずに止める**。
  **どれかの版のディレクトリの下に `renderers` という名前のディレクトリが在れば、何も書かずに止める**（版の中に置くとサインオフで比べる範囲に入る）。
- **何で作ったかを書き込む**: 版・表の出どころ（`docs` の git のコミットとそれを指すタグ。未コミットの変更の有無）・生成器の版（screen-spec の
  `plugin.json`）・描き方のファイルのコミット。時刻は書かない（同じ入力から同じバイト）。
- **共有の層だけを出す**: 許可した列のほかは埋め込まず、どのセルからも内部の層の Q&A の番号（`D-`）を外す。
- **表の検査の結果に依らず作る**（違反・未決定のある表でも作る。検査は `check-screens.py` を先に回す——#1095 の確認の Issue で決めた値）。
- **差分の印**（#1096）: v2 以降は前の版から（spec-loop の `diff-versions.py` の `compare` を読み込む——写さない）、`--since <コミットかタグ>` を渡すと
  その時点から（その時点の `docs` を一時ディレクトリに取り出して同じ版まで重ね、`compare_maps` で比べる）、変えた画面・項目・遷移に印と根拠の Q&A の番号を付け、
  消したものを一覧に並べる。
- **レビュー会の進め方・未回答・未反映**（#1096）: 共有の層の Q&A のうち `反映済み` でない行を並べて「質問 → 画面」の逆引きで飛ばし、
  未回答の質問に掛かる項目・遷移に「推奨案（X）で描いている」と出し、画面に掛かる行に回答の未反映が残っていれば警告する（モックは作る）。
  推奨の選択肢に付ける印（`（推奨）`）は、下位の選択肢を持つ選択肢では親の文の直後・下位の括弧の前に置く（#2072。見分け方は spec-loop の `qa-to-pptx.py` の
  `marked_option` を読み込む——写さない。印の位置が末尾でない選択肢の無い案件のモックは前と同じバイト。`marked_option` の無い spec-loop では末尾に付けて警告する）。
- **デザインシステムで描く**（#1614）: `settings.csv` がデザインシステムを名指していれば、その描画キット（索引の層 `参照` の行 `kit-css`・`kit-js` が指す
  `kit/kit.css`・`kit/kit.js`）を手元の clone の名指したタグの時点から読んで埋め込み、`部品` のある項目をその部品の描き方で、無い項目を種類の部品の見た目（トークン）で描く。
  見出しの注記を見た目の出どころを名指す文にし、何で作ったかの印にデザインシステムを足し、書いたら標準出力に `見た目の出どころ: <出どころ>` を出す。
  **読めなければ書かずに 4**。design-system のスクリプトは読み込まない（読むのは spec-loop の `external-profile.py` で、clone の `git cat-file` だけ）。
  名指さない案件のモックは前と同じバイト。
- **画面本体と説明を分けて見る**（#1807）: 道具の帯に「説明を閉じる／開く」のボタンと、いまの画面を `?view=app` で新しいタブに開くリンクを置く。
  説明を閉じる既定は `settings.csv` の `説明の既定`（`開く`・`閉じる`。無ければ開く）。遷移の分岐の選びは `#stage` の外の欄に出し、
  `#stage` の `data-current-screen` にいまの画面の ID を持たせる。
- **見本のデータ**（#1814）: `<docs>/screen-spec/samples/` か `<docs の親>/screen-spec/samples/`（版の外。探す順と両方に在れば止めることは描き方の差し替えと同じ）の
  `<一覧の項目の番号>.csv`（一覧の行。1 列目が行の名前）・`<画面ID>.csv`（画面の中身——`項目,値` なら項目の値、ほかの見出しなら表）・
  `<画面ID>--<一覧の項目の番号>--<行の名前>.csv`（その一覧で押した行ごとの中身）を埋め込み、一覧に複数の行を描いて押した行で行き先の中身を出し分ける。
  見本で描いたところに注記 `SAMPLE_NOTE` を出し、何で作ったかの印に見本のディレクトリのコミットを足す。見本を置かない案件のモックは前と同じバイト。
- **失敗の分岐**（#1815）: 種類 `ボタン` の項目の `エラーメッセージ`（`FAILURE_COLUMN`）を、押した操作が失敗したときに画面に出すエラーとして埋め込み、
  そのボタンを押すと `#stage` の外の分岐の欄に表の遷移と失敗を並べ、失敗を選ぶと画面を移さずにボタンの直後にエラーを出す（文に未決定の印があれば印を付ける）。
  失敗を持たない案件のモックは前と同じバイト。
- **入力の形**（#1811）: 項目の表が入力の形と選択肢の列（`check-screens.py` の `INPUT_COLUMNS`）を持てば列を埋め込み、入力の形が `ラジオボタン` の項目を選択肢のラジオボタンで、
  `選択` の項目を選択肢の選択（`<select>`）で描き、選んだ値を入力の値にする。入力の形を持たない案件のモックは前と同じバイト。
- **押すと出すまとまり**（#1812）: 遷移の表が押すと出すまとまりの列（`check-screens.py` の `REVEAL_COLUMN`）を持てば列を埋め込み、遷移元と遷移先が同じ遷移の `出すまとまり` が名指すまとまりを
  そのボタンを押すまで隠し、同じ画面に留まる描き直しの間は出したまま、ほかの画面に移ると（戻っても）また隠す。持たない案件のモックは前と同じバイト。
- **見ている利用者**（#1813）: 権限一覧（spec-loop の `requirements/roles.csv`。読み方は `check-screens.py` の `role_matrix`）のロールごとに隠す項目と遷移を埋め込み、
  道具の帯の「見ている利用者」で選んだロールを `?viewer=<ロール>` にして開き直し、そのロールに見せない項目（`出す利用者` がそのロールを挙げない・隠した一覧の一覧の列・行ける遷移が無くなったボタン）と
  遷移（`操作` がそのロールに `不可`・隠した項目をきっかけにする）を外して描く（分岐の欄にもそのロールの遷移だけが出る）。選ばないと全部を出す。
  隠すものが 1 つも無い案件（権限一覧が無い・`出す利用者` も `不可` も無い）のモックは前と同じバイト。
  権限一覧が読めなければ止めずに警告し、切り替えを載せずに作る（表の検査の結果に依らず作る）。
- **外枠**（#1810）: `settings.csv` の外枠の行（読み方は `check-screens.py` の `frame_setting`、メニューの並びは `frame_menu`——写さない）を埋め込み、
  `外枠` のまとまりを根の画面の左の外枠（サイドメニュー）に、どの画面でも同じ項目を同じ順に並べ（欠けた項目は印の枠）、いまの画面を行き先にする項目を選択中にする。
  `外枠のまとめ` の 2 項目を 1 つの部品に、`外枠の下` を下に寄せ、`主ボタン` を塗り、`中央のカード` の画面を外枠なしのカードに、`製品の画面` の見出しの横に注記を出す。
  設定を置かない案件のモックは前と同じバイト。
- 標準ライブラリだけを使う。

終了コード:

- 0: 書いた
- 1: 決まりに反する——重ね合わせ（基準の時点の重ね合わせを含む）が spec-loop の決まりに反する・3 つの表が揃っていない・見出し行が決まりと違う
  （外部の profile・デザインシステムを名指した案件は、それらが足しうる列を後ろに受け付ける——`check-screens.py` の `header_accepts`。#1606）・描き方のファイルが版の中に在る・
  描き方のファイルか見本のデータのディレクトリが `docs/` の下と根の直下の両方に在る・`settings.csv` の `説明の既定` が `開く`・`閉じる` のほか、か行が 2 つ以上（#1807。読み方は `check-screens.py` の `explain_setting`）・外枠の行が決まりに反する（#1810。読み方は `check-screens.py` の `frame_setting`）。書かない
- 2: 判定していない——引数の誤り・`docs` が無い・`--upto` の版が無い・`--since` を解決できない（git の外・その時点に `docs` が無い）・読めない（見本のデータが UTF-8 でない・CSV として読めないときも）・書けない・想定外の例外
- 4: 検査の前に止めた——spec-loop が見つからない・spec-loop の版が読めない・対応の範囲の外（`check-screens.py` と同じ）・
  名指したデザインシステムの描画キットを読めない（clone・タグ・層 `部品`・`参照`・行・ファイル・UTF-8・外を読む書き方・設定の行の形。#1614）。書かない

**守ること**:

- 埋め込む画面・項目・遷移は重ねた全体の行だけ（モックにだけある画面・ボタンを作らない）
- 外を指す読み込み（`<script src>`・`<link>`・`<img>`・`url(`）を書かない。埋め込む描画キットが外を読む書き方（`KIT_EXTERNAL`）を持てば 4 で止め、デザインシステムで描くモックには外への要求を止める CSP（`KIT_CSP`）の `<meta>` を置く
- 版・表の出どころ・生成器の版・描き方のファイルのコミットを HTML に書く（見える文字と `<meta>`）
- 描き方のファイルが版の中に在れば 1 で止めて書かない（`--upto` より後の版でも）
- 許可した列のほかを埋め込まない。どのセルからも `D-` の番号を外す。外部の profile が足した列も埋め込まない。デザインシステムの `部品` は、デザインシステムで描く案件でだけ埋め込む
- 外部の profile・デザインシステムを名指した案件では、見出し行の後ろの足した列を受け付ける（見出し行の判定では読まない）。どちらも名指さなければ、見出し行が決まりの列と違えば今までどおり 1
- デザインシステムを名指した案件は、描画キットを名指したタグの時点から読んで埋め込む（`<style>`・別の `<script>`。閉じる並びを崩す）。読めなければ 4 で、出力のファイルを書かない（前の出力も変えない）。汎用の描き方に落とさない
- `部品` のセルは前後の空白を外し、未決定の印のあるセルは部品の無い項目として描く。`部品` のある項目は描画キットがその部品に返す要素の印と見た目を移して描き（表に無い部品なら誤りの要素を項目の前に、一覧の列の見出しならセルの中の先頭に出す。印を移した表のセルと一覧の包みは、描画キットの `.ds-part` の表示に依らず表のセル・ブロックのまま——`DESIGN_STYLE`）、無い項目は種類を `項目の種類` に挙げる最初の部品の見た目だけを当てる（当たらなければ汎用のまま）。遷移と入力のふるまいは変えない
- デザインシステムで描いたモックの見出しの注記は見た目の出どころを名指し、印（見える文字と `<meta>`）にリポジトリ・名前・タグ・タグのコミットを書く。名指さない案件のモックは前と同じバイト
- 書くのは出力の 1 ファイルだけ（正本・spec-loop・screen-spec を書かない。`__pycache__` も、正本の git の index も書かない——`--no-optional-locks`）
- 埋め込む JSON と描き方の JS が `</script` で HTML を閉じない。描き方のファイルは 1 つずつ別の `<script>` に置く（構文の誤りがほかを巻き込まない）
- 表の遷移は、きっかけの項目の種類（ボタン・一覧・表示・入力・一覧の列）に依らずモックの上で押せる。タブの中のタブは道筋のタブを選ぶ
- 差分の印は変わった画面・項目・遷移にだけ付ける（v1 には前の版からの印を付けない。埋め込む列が `D-` を外して同じなら変更に数えない）。根拠は共有の層の番号だけ（消した行は消した理由の番号も足す。理由は基準の時点に重ねた版から v<n> までの `removed.csv` から）
- 基準の時点は一時ディレクトリに取り出し、終わったら消す（正本・git の index に書かない）。解決できなければ 2、その時点の重ね合わせが決まりに反すれば 1
- レビュー会の進め方は共有の層の `反映済み` でない行だけを Q&A 表の順に並べ、質問の画面（画面・その項目・その画面を遷移元にする遷移のセルに番号がある画面）へ飛ぶ
- 未回答の注記は共有の層の未回答の行を指す項目・遷移にだけ出す。画面に掛かる行（共有と内部）に回答の未反映が残っていれば標準出力に警告する（0 のまま）
- 埋め込む Q&A は共有の層の行の許可した列だけ（内部の層の行を埋め込まない）
- 説明を閉じると `#explain`・`#provenance`・`#agenda`・`#removed` を隠して `#stage` を幅いっぱいにし、`説明の既定` が `閉じる` なら閉じて始める。ほかの値・行が 2 つ以上（値のある行があれば空の行も数える）なら 1 で止めて書かない
- `?view=app`（印は `<head>` で付ける）は道具の帯・会の進め方・消したもの・説明・何で作ったか・画面の見出しの ID と種別・未回答と差分の印とその入れ物を隠し、`#message`・描き方の失敗の表示・遷移の分岐の欄は出す。画面だけで開くリンクは描き直すたびにいまの画面を指す
- 見本のデータは版の外の置き場所からだけ読み、どのセル（見出し・行の名前を含む）からも `D-` の番号を外して埋め込む。名前・見出し・指す項目（`項目,値` は種類が `SAMPLE_VALUE_KINDS` の項目だけ。読める行が無ければファイルごと）と行が決まりに合わないファイルは警告して読まない（止めない）。見本の無い案件には見本の JSON・JS・CSS・印を足さない（前と同じバイト）
- 見本の一覧の行を押すと、表の `例` の行を押したときと同じ遷移で動き、遷移したとき（分岐の欄なら、その押下で開いた欄で選んで遷移したとき。行き先が表に無い選びは数えない）だけ押した行を一覧ごとに覚えて行き先の画面（タブ・ダイアログを含む）の中身をその行の見本にし（画面が複数の一覧の行ごとの見本を持てば、最後に押した一覧の行。同じ画面への遷移でも描き直した画面はその行で描く）、見出しに行の名前を出す。見本で描いたところには注記を出し、`?view=app` では隠す
- 失敗の分岐（#1815）は種類 `ボタン` の `エラーメッセージ` が空でない項目だけ（入力の項目の `エラーメッセージ` は失敗の分岐にしない）。そのボタンを押すと遷移の数（0 も）に依らず分岐の欄に表の遷移と失敗を並べ、失敗を選ぶと `#screen=`・`data-current-screen`・画面の要素を変えずに、ボタンの直後にエラー（`data-role="failure"`。画面の中に 1 つ。文に未決定の印があれば `data-undecided`）を出してボタンにフォーカスを戻し、`#message` を消す。遷移の無いボタンも失敗を持てば `aria-disabled` を `false` にし、カーソルを押せる形にする（灰色のまま。検査の違反のまま描く）。ほかのきっかけの欄を開いたまま押すと、説明の欄は押したボタンのものにする。文から `D-` を外す。失敗を持たない案件には失敗の JSON・JS・CSS を足さない（前と同じバイト）
- 入力の形（#1811）は種類 `入力` で入力の形が `ラジオボタン`・`選択` の項目だけ（選択肢から空の値と重なりを除き、`D-` を外す。入力の形か選択肢のセルに未決定の印があれば自由に入れる欄のまま）。
  汎用の描き方の入力欄を隠して同じ行にラジオボタンの組（`role="radiogroup"`）か選択を置き、入力欄の値（モックの中で覚えた値・`例`・見本の値）を最初の選びにする（選択肢に無ければ、ラジオボタンはどれも選ばず、選択は `INPUT_PLACEHOLDER` の選び）。
  選ぶと入力欄の値を選んだ値にして `input` の出来事を送る（画面を移って戻っても選んだまま）。入力の形を持たない案件には入力の形の JSON・JS・CSS を足さない（前と同じバイト）
- 押すと出すまとまり（#1812）は遷移元と遷移先が同じ遷移の `出すまとまり` だけ（空の値と重なりを除き、`D-` を外す。セルに未決定の印があればその遷移は何も隠さない）。
  名指したまとまり（`fieldset[data-group]`。画面はいちばん近い `data-tab-panel`・`data-dialog`・`data-screen-root`）を印 `data-reveal="hidden"` と `hidden` で隠し、その遷移を通ると `data-reveal="shown"` で出す。
  ほかの画面に移る（遷移でも、画面の選び・タブ・`#screen=` でも）と出したまとまりを忘れる。持たない案件には JSON・JS を足さない（前と同じバイト）
- 外枠（#1810）は `settings.csv` の外枠の行を検査と同じ `frame_setting` で読み、決まりに反すれば 1 で止めて書かない。行の無い案件には外枠の JSON・JS・CSS を足さない（前と同じバイト）
- 外枠を描く画面（根の画面が中央のカードでないとき）では、見出し（`.screen-head`）を上に残して高さを揃え、その下を左の外枠（`nav.frame-side`）と右の中身に分ける。外枠には `frame_menu` の並びの項目名ごとに枠（`data-frame-slot`）を置き、根の画面のその項目（そのまとまりのその名前の最初の項目）を印と注記ごと移し、無ければ印の枠（`data-frame-missing`）を置く。空になった外枠のまとまりの fieldset は外す。`外枠の下` の項目は外枠の下に寄せる
- 外枠の項目を `きっかけ` にする遷移の `遷移先` が、いまの画面・根の画面・それらの `選択中の対応` の右の画面のどれかなら、その項目に `aria-current="page"` を付ける
- `外枠のまとめ` の組は、見せる項目の枠に押す項目を移し、ラベルを見せる項目の値（見本の値を当てていればその値、無ければ `例`・`中身`・項目名の順）に ` ▾` を付けたものにして、見せる項目を外す。押す項目が入力なら隣の遷移の印をラベルにして入力欄を外す。押すと押す項目の遷移（失敗の分岐も）のまま。組の片方しか無い画面はある方をそのまま描く。主ボタンの塗りと選択中は、描画キットのトークンで描いた要素（インラインの style）にも当てる
- `主ボタン` の項目名のボタンを塗りで描く（遷移の無いボタンと描画キットの部品を除く）。`中央のカード` の画面は外枠を描かず、見出しの下をカードに入れる。`製品の画面` の画面の見出しの h1 の直後に注記を出し、`?view=app` では隠す。設定のどの値からも `D-` を外して埋め込む
- 遷移の分岐の選びは `#stage` の外の 1 つの欄に出し（`#stage` の中に出さない）、開くと最初の選びにフォーカスを移し、描き直し・きっかけを押す（前の選びを残さない）・行き先が表に無い選び・「閉じる」・Escape で閉じる（「閉じる」・Escape はフォーカスを持てるきっかけ——ボタンと「→」——にフォーカスを戻す）。`#stage` の `data-current-screen` は描き直すたびにいまの画面の ID（ダイアログならダイアログの ID）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **表の検査**（辿れない画面・遷移の無いボタン・Q&A の根拠） | `check-screens.py` が見る。生成器は検査の結果に依らず作る（遷移の無いボタンは灰色にして、押すと「遷移が表に無い」と出す） |
| **`renderers` のほかの名前で版の中に置いた JS** | 置き場所の名前で見る。版の中のどのファイルが描き方かは名前のほかに決める手段が無い |
| **描き方のファイルの中身**（表に無い名前を書いた・外を読む） | 素の JS で、案件の開発者が書く。表に無い遷移を呼べばモックが「遷移が表に無い」と出すところまで |
| **Chrome のほかのブラウザでの見え方** | 手元で確かめたのはヘッドレスの Chrome だけ（`scripts/test-build-mock.py --browser`） |
| **前の出力**（止めたときに `build/mock/v<n>/index.html` を消さない） | 止めたことは終了コードと出力で分かる |
| **基準の時点からの差分で、画面を消して連鎖で消えた項目・遷移の理由** | 前の版からの差分は `diff-versions.py` が画面の行の理由を添えるが、基準の時点からの差分は `removed.csv` でその行を名指しした理由だけを添える（`compare` の連鎖の理由の付け方を写さないため） |
| **変えた根拠のうち、セルに書いていない番号** | 根拠は変わった行のセル（と消した理由）にある番号だけ。行を変えた理由の質問を `根拠` に書かなければ出ない |
| **描画キットの中身**（部品の描き方・トークンの値） | design-system の生成器が作り、`--check` とタグの前の確かめが見る。ここは名指したタグの時点のバイトを、閉じる並びだけ崩して埋め込む。字句では `KIT_EXTERNAL` の書き方だけを見る（CSS のエスケープ・実行のときに組み立てる URL は字句で見ない）——それらは CSP（`KIT_CSP`）がブラウザで止める。CSP を守らないブラウザでの読み込みは守らない |
| **描画キットのモード** | 既定のモードで描く（`data-ds-mode` を付けない） |
| **フォントのファイル** | 埋め込まない。トークンの `fontFamily` の名前で、見る PC にあるフォントで描く |
| **版の中に置いた見本のデータ**（`docs/v<k>/screen-spec/samples/` など） | 置き場所の名前で見る。版の中では読まないので見本は描かれないが、止めない（描き方の `renderers` と違い、版の中の名前を予約していない） |
| **見本のデータの中身**（列が表と食い違う・値が仕様と違う） | 見本は架空で仕様ではない。表の検査（`check-screens.py`）も見本を読まない。注記で仕様ではないことを示すところまで |
| **デザインシステムで描く案件の、見本が足した一覧の列** | 見本にだけある列の見出しとセルは表の項目でない（`data-item` を持たない）ので、描画キットの部品の見た目を当てず汎用の見た目のまま。見本の列が表の一覧の列と同じ名前なら、その列の見出しを使う（キットの見た目のまま） |
| **見本で描いた値と `ctx.value`** | 描き方の差し替えの `ctx.value` は表の `例` かモックの中で覚えた値を返し、見本の値を返さない（見本は描いた後に当てる） |
| **失敗を持つボタンの押下を受ける描き方の差し替えの受け手** | 失敗の描き方は失敗を持つボタンの押下を文書の捕捉の段で止める（汎用の描き方の遷移を起こさないため）ので、描き方の差し替えが `ctx.button` の要素やその親に付けた `click` の受け手は、失敗を持つボタンでは走らない |
| **説明の欄のボタンの失敗の文** | 説明の欄は汎用の描き方（`APP`）が描き、`エラーメッセージ` を種類 `入力` の項目にだけ出す。`APP` を変えると失敗を持たない案件のバイトが変わるので、ボタンの失敗の文は分岐の欄にだけ出す |
| **ボタンのほかのきっかけの失敗**（入力の「→」・表示・一覧の行と列） | 失敗を引くのは種類 `ボタン` の `エラーメッセージ` だけ。ほかの種類の `エラーメッセージ` は表の検査が違反にする（入力は入力チェックの失敗で、説明の欄に出す） |
| **1 つのボタンの複数の失敗** | `エラーメッセージ` は 1 つの文なので、失敗は 1 つ。失敗の理由ごとに分けたいときは、文の中に並べる |
| **描き方の差し替えの画面の外枠** | 外枠に移すのは根の画面の中で描かれた項目の要素だけ。描き方の差し替えが描かなかった外枠の項目は、欠けた印の枠になる（表には在っても） |
| **外枠の設定の項目名が表に在るか** | 名前は画面ごとの項目名で、表に無い名前は描かないだけ（検査も照らさない）。照らすのは画面ID とまとまりの名前（検査の警告）まで |
| **ダイアログ・タブの画面の外枠** | 外枠は根の画面にだけ描く。ダイアログは根の画面の上に重なり、タブは根の画面の中身に入る（選択中は根の画面とダイアログ・タブの両方で決める） |
| **入力の形の項目を きっかけ にする遷移の「→」と、外枠のまとめの押す項目にした入力** | 「→」は今までどおり入力欄の隣に残る（選んでから押す）。外枠のまとめは入力欄を外すので、選択肢も描かない |
| **選択肢の値の意味**（選んだ値で画面の中身が変わる） | 選んだ値は入力の値になるだけ。値で変わる振る舞いは遷移の `条件` と分岐の欄で確かめる |
| **描き方の差し替えの画面の入力の形** | 描き方の差し替えが `ctx.item` で描いた入力欄（汎用の描き方の `input[type=text][data-item]`）には当てるが、描き方が別の要素で描いた入力には当てない |
| **描き方の差し替えの画面の出すまとまり** | 隠すのは汎用の描き方が描いたまとまりの枠（`fieldset[data-group]`）だけ。描き方の差し替えが枠を描かない画面のまとまりは隠さない |
| **外枠に移した項目の出すまとまり** | 外枠の描き方が外枠に移した項目は、もとのまとまりの枠の外にあるので隠さない |
| **説明の欄の遷移の行の出すまとまり** | 説明の欄は汎用の描き方（`APP`）が描く。`APP` を変えると列を持たない案件のバイトが変わるので出さない |
| **画面ごとに違う `出す利用者` を書いた外枠の項目** | メニューから外すのは外枠を描くどの画面でも隠れる項目名だけ。ある画面でだけ隠れる項目は、その画面で欠けた印の枠になる（外枠はどの画面にも同じ項目を出す前提——食い違いとして見せる） |
| **ロールでない状態（テナントの状態など）での出し分け** | 見ている利用者に並べるのは権限一覧のロールだけ（#1842）。状態で変わる振る舞いは遷移の `条件` と分岐の欄で確かめる |
| **画面そのものの出し分け**（そのロールが開けない画面） | 隠すのは項目と遷移だけ。画面の選び・`#screen=` ではどの画面も開ける（行ける遷移が無くなった画面も） |
| **描き方の差し替えが描いた要素と、説明の欄の Q&A・差分の印** | 隠すのは埋め込んだ表から外した項目と遷移だけ。描き方の差し替えが表のほかに描いた要素は隠さない。差分の印・Q&A の欄は隠した項目の番号も挙げうる |
| **外部の profile が `screen-items.csv` に `出す利用者` と同じ名前の列を足した案件** | 検査はその列を外部の profile の列と読むが、モックは列の名前で読む（入力の形・出すまとまりと同じ。`init` はその案件を止める） |
| **`TMPDIR` が git の作業ツリーの中を指すとき** | 基準の時点を取り出した一時ディレクトリが別の git の作業ツリーの中にあると、spec-loop の重ね方がその index を読む。既定の一時ディレクトリでは起きない |
"""

from __future__ import annotations

import csv
import html
import importlib.util
import io
import json
import os
import posixpath
import re
import subprocess
import sys
import tarfile
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # 読み込むスクリプトの `__pycache__` を書かない（`-I` では環境変数が効かない）
PLUGIN_ROOT = HERE.parent

# ---- `references/mock.md` の写し
OUT_DIR = "build/mock"  # リポジトリの直下（`docs` の親）
OUT_NAME = "index.html"
RENDERERS = "screen-spec/renderers"  # リポジトリの直下（版の外）。`docs/` の下（`<docs>/screen-spec/renderers`。版のディレクトリ `docs/v<n>/` の外）にも置ける（#1542）
RENDERER_SUFFIX = ".js"
FORBIDDEN_DIR = "renderers"  # 版のディレクトリの下に在れば止める
# 見本のデータ（#1814）。置き場所は描き方の差し替えと同じく版の外で、`<docs>/screen-spec/samples` を根の直下より先に探す
SAMPLES = "screen-spec/samples"
SAMPLE_SUFFIX = ".csv"
SAMPLE_KEY_SEPARATOR = "--"  # `<画面ID>--<一覧の項目の番号>--<行の名前>`
SAMPLE_VALUES_HEADER = ["項目", "値"]  # この見出しの画面の見本は、項目の値（ほかの見出しは中身の表）
SAMPLE_NOTE = "見本（架空。列は仕様ではない）"
# 埋め込む列（共有の層の列）。ここに無い列（profile の列のうち開発者が決めるもの——パスなど）は埋め込まない
SHOWN = {
    "screens": ["画面ID", "画面名", "種別", "親画面", "主たる利用者", "ステータス", "参考資料", "目的と背景", "できること",
                "機能", "帳票", "仕様書", "根拠"],
    "items": ["番号", "画面ID", "まとまり", "並び順", "項目名", "種類", "中身", "例", "必須", "入力チェック", "エラーメッセージ",
              "並び替え", "絞り込み", "根拠", "入力の形", "選択肢", "出す利用者"],  # 入力の形と選択肢（#1811）・出す利用者（#1813）は任意の列——列を持つ表の行にだけ入る
    "transitions": ["番号", "遷移元", "きっかけ", "操作", "条件", "遷移先", "結果", "根拠", "出すまとまり"],  # 出すまとまり（#1812）は任意の列——列を持つ表の行にだけ入る
}

# 埋め込む Q&A の列（共有の層の行だけ。レビュー会の進め方・未回答の注記・未反映の印に使う）
QA_SHOWN = ["No", "質問", "選択肢", "推奨", "回答", "状態"]
# Q&A の行の分け方（`references/mock.md` の「未回答・未反映」）
UNANSWERED, UNREFLECTED, PROVISIONAL, REFLECTED = "未回答", "未反映", "暫定反映", "反映済み"

# 見出しの見た目の注記（#1082。原本は spec-loop の `references/spec-scope.md` の「見た目」。この文書の写しは `references/mock.md` の「出力」）
APPEARANCE_NOTE = "確かめるのは項目・操作・遷移で、見た目（色・余白・フォント）は確かめる対象ではない"
LIST = "一覧"  # 項目の種類のうち、行の並ぶ表（`references/tables.md` の「項目の種類」）
SAMPLE_VALUE_KINDS = ("表示", "入力")  # 見本の `項目,値` で値を置き換えられる項目の種類（#1814。`references/mock.md` の「見本のデータ」）

# ---- デザインシステムで描く（#1614）。`references/mock.md` の「デザインシステムで描く」と `references/design-system.md` の「描画キット」の写し。
# 作る側の原本は design-system の `references/outputs.md` の「索引」（層 `参照`）と「描画キット」
KIT_LAYER = "参照"  # 索引の層。行 `kit-css`・`kit-js` の `リンク` が描画キットのファイル（リポジトリの根から）
KIT_RANGE = ("1", "2")  # 層 `参照` の形式の版。下限を含み、上限を含まない
KIT_CSS_ROW, KIT_JS_ROW = "kit-css", "kit-js"
KIT_GLOBAL = "DesignSystemKit"  # 描画キットが置く大域の名前
KINDS_COLUMN = "項目の種類"  # 層 `部品` の列。部品の無い項目は、その種類を挙げる最初の部品の見た目で描く
# 見た目の出どころを名指す注記（原本は spec-loop の `references/spec-scope.md` の「見た目」。spec-loop の `qa-to-pptx.py --appearance-from` も同じ形）
APPEARANCE_FROM_NOTE = "見た目は{}のもの（見た目の指摘はそちらへ）。確かめるのは項目・操作・遷移"
DESIGN_SOURCE = "デザインシステム {repo}@{tag}（{name}）"  # 見た目の出どころ
# 描画キットの中の、外を読む書き方——在れば読めないものとして止める（モックは外を読まない。`references/mock.md` の「デザインシステムで描く」）
KIT_EXTERNAL = {KIT_CSS_ROW: re.compile(r"url\(|@import|image-set\(|[\"']//", re.I),
                KIT_JS_ROW: re.compile(r"https?://|[\"'`]//|<script|<link|import\(|fetch\(|XMLHttpRequest|importScripts|\.src\b|Worker\(|WebSocket|EventSource|sendBeacon", re.I)}
# 書き方の列挙は字句に現れる形しか塞がない（CSS のエスケープ・組み立てた URL）——デザインシステムで描くモックには、外への要求を止める CSP を置く。
# 許すのはページに埋め込んだ style と script だけ（#1614 の 2 パス目 V2-1）。名指さない案件には置かない（前と同じバイト）
KIT_CSP = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
# 画面本体と説明を分けて見る（#1807）。`settings.csv` の `説明の既定` の名前と値の読み方は検査と同じもの（check-screens.py の
# EXPLAIN_KEY・EXPLAIN_VALUES・explain_setting）。行が無い・値が空なら `開く`
EXPLAIN_CLOSED = "閉じる"  # 説明を閉じて始める値
APP_VIEW = "view=app"  # 画面だけで開く問い合わせ（`?view=app`）
# 画面だけの表示の印は <head> で付ける——body の末尾の APP で付けると、隠すものが一瞬描かれる（/code-review 1 パス目）
VIEW_SCRIPT = ("if (/(?:^\\?|&)" + re.escape(APP_VIEW).replace("/", "\\/") + "(?:&|$)/.test(location.search)) "
               'document.documentElement.classList.add("view-app");')
CHOOSER_HEADING = "遷移の分岐（モックの操作の補助。実際の画面には出ない）"
# 失敗の分岐（#1815）。種類 `ボタン` の項目の `エラーメッセージ` が、押した操作が失敗したときに画面に出すエラー（画面は移らない）
FAILURE_COLUMN = "エラーメッセージ"
FAILURE_HEADING = " の遷移と失敗"  # 欄の見出し（項目名の後ろ）
FAILURE_PREFIX = "失敗（画面は移らない）: "  # 欄の失敗の選びの前置き
# 入力の形（#1811）。列の名前と語彙は検査と同じもの（check-screens.py の INPUT_COLUMNS・INPUT_FORMS）
INPUT_PLACEHOLDER = "（選ぶ）"  # 選択の最初の値が選択肢に無いとき（例が空など）の選びの文
# 外枠（#1810）。設定の行の名前と読み方は検査と同じもの（check-screens.py の FRAME_KEYS・frame_setting・frame_menu）
VIEWER_PARAM = "viewer"  # 見ている利用者で開く問い合わせ（`?viewer=<ロール>`。#1813）
VIEWER_LABEL = "見ている利用者"  # 道具の帯の選びの名前
VIEWER_NONE = "（選ばない——全部を出す）"  # 選ばない値の文言
FRAME_SIDE_LABEL = "外枠"  # 外枠の nav の aria-label
FRAME_MERGED_MARK = " ▾"  # まとめた部品のラベル（見せる項目の値）の後ろ
FRAME_MISSING_NOTE = "この画面に無い外枠の項目（外枠はどの画面にも同じ項目を出す）"  # 欠けた位置の印の title
FRAME_PRODUCT_NOTE = "外部の製品の画面: "  # 製品の画面の見出しの横の注記の前置き（続けて製品名）

GIT_LOCATION = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


screens_check = _load("screen_spec_check_screens", HERE / "check-screens.py")


class Refused(Exception):
    """決まりに反する（1）。"""


# ---- 共有の層だけにする

class Sharer:
    def __init__(self, qa_module) -> None:
        shape = re.sub(r"\(\?P<[^>]+>", "(?:", qa_module.INTERNAL_NUMBER.pattern)
        self.internal = re.compile(rf"(?<![A-Za-z0-9-]){shape}(?![0-9])")

    def clean(self, value: str) -> str:
        if not self.internal.search(value):
            return value
        text = self.internal.sub("", value)
        text = re.sub(r"[（(][\s、,]*[)）]", "", text)  # 番号だけを囲んでいた括弧
        text = re.sub(rf"(?:\s*{screens_check.SEPARATOR}\s*)+", screens_check.SEPARATOR, text)
        text = re.sub(rf"([（(]){screens_check.SEPARATOR}|{screens_check.SEPARATOR}([)）])", r"\1\2", text)  # 括弧の中に余った区切り
        text = re.sub(r"[ \t]{2,}", " ", text)  # 文の途中の番号を外して余った空白
        return text.strip().strip(screens_check.SEPARATOR).strip()


# ---- git（何で作ったか）

def git_bytes(cwd: Path, *args: str) -> bytes | None:
    """git の標準出力（失敗・走らせられなければ None）。任意のロックを取らない——正本の git の index を書き換えない。"""
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION}
    try:
        proc = subprocess.run(["git", "--no-optional-locks", "-C", str(cwd), *args], capture_output=True, env=env, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def git(cwd: Path, *args: str) -> str | None:
    out = git_bytes(cwd, *args)
    return None if out is None else out.decode("utf-8", "replace").strip()


def spec_loop_exclude(docs: Path, versions) -> list[str] | None:
    """`docs` の下の spec-loop の置き場所（記録と道具。表ではない。#1945）を `git status` から外すパス。置き場所が `docs` の下に無ければ []。
    決められなければ理由を標準エラーに警告して None。置き場所を読む口（`merge-versions.py` の `spec_loop_dir`）の無い古い spec-loop では []（前と同じ）。"""
    if versions is None or not hasattr(versions, "spec_loop_dir"):
        return []
    try:
        inside = versions.spec_loop_in_canon(versions.spec_loop_dir(docs.parent), docs.name)
    except versions.CanonDirError as e:
        # 置き場所を決められない理由（`spec-loop の置き場所:` の行など）を言う——モックは作り、注記は「確かめられない」にする
        print(f"警告: spec-loop の置き場所を決められない——{e}", file=sys.stderr)
        return None
    return [] if inside is None else [f":(exclude){inside}"]


def source_of_tables(docs: Path, versions=None) -> str:
    if git(docs, "rev-parse", "--is-inside-work-tree") != "true":
        return "git の外（コミットを決められない）"
    head = git(docs, "rev-parse", "HEAD")
    if not head:
        return "コミットが無い（git のリポジトリだがコミットを決められない）"
    tags = [t for t in (git(docs, "tag", "--points-at", "HEAD") or "").splitlines() if t]
    exclude = spec_loop_exclude(docs, versions)
    dirty = None if exclude is None else git(docs, "status", "--porcelain", "--untracked-files=all", "--", ".", *exclude)
    out = f"コミット {head}"
    if tags:
        out += f"（タグ: {', '.join(sorted(tags))}）"
    if dirty is None:
        out += "（未コミットの変更を確かめられない）"
    elif dirty:
        out += "（docs に未コミットの変更あり）"
    return out


def source_of_renderers(directory: Path, files: list[Path]) -> str:
    if not files:
        return "差し替え無し"
    if git(directory, "rev-parse", "--is-inside-work-tree") != "true":
        return "git の外（コミットを決められない）"
    last = git(directory, "log", "-1", "--format=%H", "--", ".")
    dirty = git(directory, "status", "--porcelain", "--untracked-files=all", "--", ".")
    out = f"コミット {last}" if last else "コミットが無い"
    if dirty is None:
        out += "（未コミットの変更を確かめられない）"
    elif dirty:
        out += "（未コミットの変更あり）"
    return out


def generator_version() -> str:
    try:
        data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "screen-spec（版が読めない）"
    return f"{data.get('name', 'screen-spec')} {data.get('version', '（版が読めない）')}"


# ---- 組み立て

def renderer_dir_of(docs: Path) -> Path:
    """描き方のファイルのディレクトリ（#1542）。`<docs>/screen-spec/renderers` を `<docs の親>/screen-spec/renderers` より先に探し、片方だけに在ればそれ、
    どちらにも無ければ根の直下（無いのだから読まれない）。**両方に在れば `Refused`**——どちらかを選ぶと、もう一方が黙って無視される。"""
    inside, root = docs / RENDERERS, docs.resolve().parent / RENDERERS
    found = [d for d in (inside, root) if d.exists() or d.is_symlink()]
    if len(found) == 2:
        raise Refused(f"描き方のファイルのディレクトリが 2 つある（どちらを正とするか決められない。片方を消す——references/mock.md）:\n  {inside.as_posix()}\n  {root.as_posix()}")
    return found[0] if found else root


def forbidden_renderers(versions) -> list[str]:
    found = []
    for _, root in versions:
        for current, dirs, _ in os.walk(root):
            for name in dirs:
                if name == FORBIDDEN_DIR:
                    found.append(Path(current, name).as_posix())
    return sorted(found)


def document_links(versions, upto: int, screens: dict, out_dir: Path, merged_files, link=None) -> dict[str, str]:
    """画面ID → 仕様書へのリンク。`link`（仕様書の Markdown のパス → リンク）を渡せばそれで作る（MkDocs のサイトに置くとき。#1098）。
    渡さなければ、出力の場所からの相対のパス。"""
    links = {}
    for key, row in screens.items():
        document = (row.get("仕様書") or "").strip()
        if not document or "/" in document or "\\" in document or not document.endswith(".md"):
            continue
        if screens_check.SCREENS_DIR + document not in merged_files:
            continue  # 重ねた全体に無い（removed.csv で消した）仕様書は指さない
        for _, root in reversed(versions[:upto]):
            path = root / screens_check.SCREENS_DIR / document
            if path.is_file():
                links[key] = link(path) if link else Path(os.path.relpath(path.resolve(), out_dir.resolve())).as_posix()
                break
    return links


def read_renderers(directory: Path, screens: dict) -> tuple[dict[str, str], list[Path], list[str]]:
    if not directory.is_dir():
        return {}, [], []
    embedded: dict[str, str] = {}
    used: list[Path] = []
    warnings: list[str] = []
    for path in sorted(directory.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        if not path.name.endswith(RENDERER_SUFFIX):
            warnings.append(f"{path}: 描き方のファイル（<画面ID>{RENDERER_SUFFIX}）でないので読まない")
            continue
        key = path.name[:-len(RENDERER_SUFFIX)]
        if key not in screens:
            warnings.append(f"{path}: 画面 {key} が表に無いので埋め込まない")
            continue
        try:
            embedded[key] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise screens_check.Unreadable(f"{path}: 読めない（{e}）") from None
        used.append(path)
    return embedded, used, warnings


def sample_dir_of(docs: Path) -> Path:
    """見本のデータのディレクトリ（#1814）。描き方の差し替え（`renderer_dir_of`）と同じ決め方——`<docs>/screen-spec/samples` を根の直下より先に探し、
    **両方に在れば `Refused`**。どちらにも無ければ根の直下（無いのだから読まれない）。"""
    inside, root = docs / SAMPLES, docs.resolve().parent / SAMPLES
    found = [d for d in (inside, root) if d.exists() or d.is_symlink()]
    if len(found) > 1:  # 描き方の `== 2` と字面を分ける（test-build-mock.py の変異がその行を 1 回だけ名指す）
        raise Refused(f"見本のデータのディレクトリが 2 つある（どちらを正とするか決められない。片方を消す——references/mock.md）:\n  {inside.as_posix()}\n  {root.as_posix()}")
    return found[0] if found else root


def nfc(text: str) -> str:
    """行の名前を比べる形（macOS のファイル名は NFD でありうる）。"""
    return unicodedata.normalize("NFC", text)


def read_samples(directory: Path, screens: dict, items: dict, sharer: Sharer) -> tuple[dict | None, list[Path], list[str]]:
    """見本のデータ（#1814）を読む。(埋め込む形——無ければ None, 読んだファイル, 警告)。読めない（UTF-8 でない）なら `Unreadable`（2）。
    名前が表に無い画面・一覧を指す・形が違う・見出しが無い・`.csv` でない・`項目,値` の行が画面に無い項目を指す・行の見本が一覧の見本に無い行を指すものは警告して読まない。
    どのセル（見出し・行の名前を含む）からも `D-` を外し、NFC にそろえる。"""
    if not directory.is_dir():
        return None, [], []
    lists_of = {no for no, it in items.items() if it.get("種類") == LIST}
    lists: dict[str, dict] = {}
    screens_out: dict[str, dict] = {}
    by_row: list[tuple[Path, str, str, str, dict]] = []  # (ファイル, 画面, 一覧, 行の名前, 中身)——一覧の見本を読んだ後に照らす
    used: list[Path] = []
    warnings: list[str] = []

    def cell(value: str) -> str:
        return nfc(sharer.clean(value.strip()))

    for path in sorted(directory.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        if not path.name.endswith(SAMPLE_SUFFIX):
            warnings.append(f"{path}: 見本のデータ（<名前>{SAMPLE_SUFFIX}）でないので読まない")
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            raise screens_check.Unreadable(f"{path}: 読めない（{e}）") from None
        try:
            rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
        except csv.Error as e:
            raise screens_check.Unreadable(f"{path}: CSV として読めない（{e}）") from None
        if not rows:
            warnings.append(f"{path}: 見出しの行が無いので読まない")
            continue
        header = [cell(c) for c in rows[0]]
        body = [[cell(c) for c in r][:len(header)] + [""] * max(0, len(header) - len(r)) for r in rows[1:]]
        parts = nfc(path.name[:-len(SAMPLE_SUFFIX)]).split(SAMPLE_KEY_SEPARATOR, 2)
        if len(parts) == 1 and parts[0] in lists_of and parts[0] not in screens:
            lists[parts[0]] = {"columns": header, "rows": body}
            used.append(path)
            continue
        if len(parts) not in (1, 3) or parts[0] not in screens:
            warnings.append(f"{path}: 名前が <画面ID>{SAMPLE_SUFFIX}・<一覧の項目の番号>{SAMPLE_SUFFIX}・"
                            f"<画面ID>{SAMPLE_KEY_SEPARATOR}<一覧の項目の番号>{SAMPLE_KEY_SEPARATOR}<行の名前>{SAMPLE_SUFFIX} のどれでもない"
                            "（表に無い画面・一覧でない項目を指す）ので読まない")
            continue
        screen = parts[0]
        if header == SAMPLE_VALUES_HEADER:
            values: dict[str, str] = {}
            for ref, value in ((r[0], r[1]) for r in body):
                own = [no for no, it in items.items() if it.get("画面ID") == screen]
                found = ref if ref in own else next((no for no in own if cell(items[no].get("項目名", "")) == ref), None)
                if found is None:
                    warnings.append(f"{path}: 項目 {ref!r} が画面 {screen} に無いので、その行を読まない")
                    continue
                if items[found].get("種類") not in SAMPLE_VALUE_KINDS:
                    warnings.append(f"{path}: 項目 {found} の種類が {'・'.join(SAMPLE_VALUE_KINDS)} でないので、その行を読まない")
                    continue
                if found in values:
                    warnings.append(f"{path}: 項目 {found} を 2 度指すので、後の行（{ref!r}）を読まない")
                    continue
                values[found] = value
            if not values:
                warnings.append(f"{path}: 読める行が無いので読まない")
                continue
            content = {"kind": "values", "values": values}
        else:
            content = {"kind": "table", "columns": header, "rows": body}
        if len(parts) == 1:
            screens_out.setdefault(screen, {"base": None, "byRow": {}})["base"] = content
            used.append(path)
        elif parts[1] not in lists_of:
            warnings.append(f"{path}: {parts[1]} が一覧の項目でないので読まない")
        else:
            by_row.append((path, screen, parts[1], cell(parts[2]), content))
    for path, screen, list_no, name, content in by_row:
        names = {row[0] for row in lists.get(list_no, {}).get("rows", []) if row}
        if name not in names:
            warnings.append(f"{path}: 一覧 {list_no} の見本に行 {name!r} が無いので読まない")
            continue
        screens_out.setdefault(screen, {"base": None, "byRow": {}})["byRow"].setdefault(list_no, {})[name] = content
        used.append(path)
    if not used:
        return None, [], warnings
    return {"note": SAMPLE_NOTE, "lists": lists, "screens": screens_out}, sorted(used), warnings


def script_safe(text: str) -> str:
    """`<script>` の中に置いても HTML を閉じない形（JS としての意味は変えない）。"""
    return re.sub(r"<(/script|!--)", lambda m: "<\\" + m.group(1), text, flags=re.IGNORECASE)


def style_safe(text: str) -> str:
    """`<style>` の中に置いても HTML を閉じない形（#1614。描画キットの CSS）。`</style` は CSS の文字列か注釈の中にしか書けず、
    `<\\/style` は文字列の中では同じ文字（CSS の `\\` に続く 16 進でない字はその字）、注釈の中では読まれない。"""
    return re.sub(r"</(style)", lambda m: "<\\/" + m.group(1), text, flags=re.IGNORECASE)


def json_for_script(data) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=False).replace("<", "\\u003c")


class Numbers:
    """セルの中の Q&A の番号（形は spec-loop の `check-qa-csv.py`。`check-screens.py` の `Checker` が作った正規表現を使う）。"""

    def __init__(self, checker) -> None:
        self.any = checker.qa_number  # 共有（`Q-`）と内部（`D-`）
        self.is_internal = checker.qa.is_internal_number

    def of(self, row: dict[str, str], shared_only: bool = False) -> list[str]:
        found: list[str] = []
        for value in row.values():
            for match in self.any.finditer(value or ""):
                number = match.group(0)
                if number not in found and not (shared_only and self.is_internal(number)):
                    found.append(number)
        return found


def load_diff(spec_loop: Path):
    """spec-loop の `diff-versions.py`（版の差分。写さない）。"""
    try:
        return screens_check._load("spec_loop_diff_versions", spec_loop / "scripts" / "diff-versions.py")
    except (OSError, SyntaxError, ImportError) as e:
        raise screens_check.Stop(f"{spec_loop / 'scripts'}: spec-loop のスクリプトを読み込めない（{e}）") from None


def load_qa_slides(spec_loop: Path):
    """spec-loop の `qa-to-pptx.py`（レビュー会の資料。推奨の印の付け方 `marked_option` を写さずに使う——#2072）。"""
    try:
        return screens_check._load("spec_loop_qa_to_pptx", spec_loop / "scripts" / "qa-to-pptx.py")
    except (OSError, SyntaxError, ImportError) as e:
        raise screens_check.Stop(f"{spec_loop / 'scripts'}: spec-loop のスクリプトを読み込めない（{e}）") from None


def agenda_marks(rows: list[dict], agenda: list[str], separator: str, spec_loop: Path, warnings: list[str]) -> dict[str, dict[str, str]]:
    """レビュー会の進め方で、推奨の印を末尾でない位置に付ける選択肢（#2072）——{質問の番号: {選択肢の文: 印を付けた文}}。

    選択肢の分け方と推奨の選び方は、描き方（`APP` の `agendaList`）と同じ——共有の層の値（`D-` を外した後）の `選択肢` を区切りで分け（前後を削らない）、
    `推奨` の値に `:` を続けた文字で始まる選択肢。印の位置は spec-loop の `qa-to-pptx.py` の `marked_option` が決め（写さない）、
    末尾（`<文>（推奨）`）と同じなら載せない——下位の選択肢を持たない案件は空で、埋め込みも描き方も足さない（前と同じバイト）。
    `marked_option` を持たない spec-loop（0.184.1 より前）では、推奨の選択肢があるときだけ警告して空を返す（印は今までどおり末尾）。"""
    by_no = {row["No"]: row for row in rows}
    picked = [(no, option, by_no[no]["推奨"]) for no in agenda if no in by_no and by_no[no].get("推奨") and by_no[no].get("選択肢")
              for option in by_no[no]["選択肢"].split(separator) if option.startswith(by_no[no]["推奨"] + ":")]
    if not picked:
        return {}
    marked_option = getattr(load_qa_slides(spec_loop), "marked_option", None)
    if marked_option is None:
        warnings.append("spec-loop の qa-to-pptx.py に marked_option が無い（0.184.1 より前）——レビュー会の進め方の推奨の印を、"
                        "下位の選択肢を持つ選択肢でも末尾に付けた（references/mock.md の「レビュー会の進め方」）")
        return {}
    marks: dict[str, dict[str, str]] = {}
    for no, option, label in picked:
        marked = marked_option(option, label)
        if marked != option + AGENDA_MARK:
            marks.setdefault(no, {})[option] = marked
    return marks


def baseline(docs: Path, ref: str, number: int, versions_module):
    """(基準の時点の名前, その時点の docs を重ねた全体, 重ねた版の番号)。`docs` の git で `ref` をコミットに解決し、その時点の `docs` を一時ディレクトリに
    取り出して（終わったら消す）、同じ版（その時点に無ければその時点の最大の版）まで重ねる。正本も git の index も書かない。"""
    if git(docs, "rev-parse", "--is-inside-work-tree") != "true":
        raise screens_check.Unreadable(f"--since {ref}: docs が git の作業ツリーの外——基準の時点を決められない")
    commit = git(docs, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if not commit:
        raise screens_check.Unreadable(f"--since {ref}: コミットに解決できない")
    prefix = (git(docs, "rev-parse", "--show-prefix") or "").rstrip("/")
    top = git(docs, "rev-parse", "--show-toplevel")
    # 根から呼ぶ——下のディレクトリから呼ぶと、git archive はその場所をもう一度前に付けて何も出さない
    archive = git_bytes(Path(top), "archive", "--format=tar", f"{commit}:{prefix}" if prefix else commit) if top else None
    if archive is None:
        raise screens_check.Unreadable(f"--since {ref}: その時点（コミット {commit}）の docs（{prefix or '.'}）を取り出せない——その時点に無いか、git が失敗した")
    with tempfile.TemporaryDirectory(prefix="screen-spec-since-") as tmp:
        target = Path(tmp) / "docs"
        target.mkdir()
        try:
            with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                if hasattr(tarfile, "data_filter"):
                    tar.extractall(target, filter="data")
                else:  # pragma: no cover — filter の無い古い Python
                    tar.extractall(target)
        except (tarfile.TarError, OSError) as e:
            raise screens_check.Unreadable(f"--since {ref}: その時点の docs を取り出せない（{e}）") from None
        try:
            try:
                problems, found, whole, _ = versions_module.merge(target, number)
                used = number
            except versions_module.OutOfRange:
                problems, found, whole, _ = versions_module.merge(target, None)  # その時点にはまだ v<n> が無い
                used = len(found)
        except versions_module.Unreadable as e:
            raise screens_check.Unreadable(f"--since {ref}: {e}") from None
    if problems:
        raise Refused(f"基準の時点（{ref}）の版の重ね合わせが spec-loop の決まりに反する:\n" + "\n".join(f"  {p}" for p in problems))
    return f"{ref}（コミット {commit}）", whole, used


def failures_of(items: list[dict[str, str]], checker) -> dict[str, dict[str, object]]:
    """失敗の分岐（#1815）——種類 `ボタン` の項目の番号 → エラーの文（`D-` を外した埋め込む値）と、文に未決定の印があるか。"""
    out: dict[str, dict[str, object]] = {}
    for item in items:
        message = (item.get(FAILURE_COLUMN) or "").strip()
        if item.get("種類") == screens_check.BUTTON and message:
            out[item["番号"]] = {"message": message,
                                 "undecided": bool(checker.find_markers(screens_check.mask_undecided(message)))}
    return out


def inputs_of(items: list[dict[str, str]], checker) -> dict[str, dict[str, object]]:
    """入力の形（#1811）——種類 `入力` で入力の形が `ラジオボタン`・`選択` の項目の番号 → 形と選択肢（`D-` を外した埋め込む値。空の値と重なりを除いた並び）。
    入力の形か選択肢のセルに未決定の印があれば、自由に入れる欄のまま描く（入れない）。"""
    out: dict[str, dict[str, object]] = {}
    for item in items:
        if item.get("種類") != screens_check.INPUT:
            continue
        form = (item.get(screens_check.INPUT_FORM) or "").strip()
        choices = item.get(screens_check.CHOICES) or ""
        if form not in screens_check.INPUT_FORMS or checker.find_markers(screens_check.mask_undecided(choices)):
            continue
        values: list[str] = []
        for value in choices.split(screens_check.SEPARATOR):
            value = value.strip()
            if value and value not in values:
                values.append(value)
        if values:
            out[item["番号"]] = {"form": form, "choices": values}
    return out


def reveals_of(transitions: list[dict[str, str]], checker) -> dict[str, dict[str, list[str]]]:
    """押すと出すまとまり（#1812）——遷移元と遷移先が同じ遷移の番号 → 出すまとまり（`D-` を外した埋め込む値。空の値と重なりを除いた並び）と、
    画面 → 押すまで隠すまとまり。セルに未決定の印があれば、その遷移は何も出さない（まとまりは隠さずに描く）。"""
    by_transition: dict[str, list[str]] = {}
    by_screen: dict[str, list[str]] = {}
    for row in transitions:
        value = row.get(screens_check.REVEAL_COLUMN) or ""
        source = (row.get("遷移元") or "").strip()
        if not value.strip() or not source or source != (row.get("遷移先") or "").strip() \
                or checker.find_markers(screens_check.mask_undecided(value)):
            continue
        groups: list[str] = []
        for group in value.split(screens_check.SEPARATOR):
            group = group.strip()
            if group and group not in groups:
                groups.append(group)
        if not groups:
            continue
        by_transition[row["番号"]] = groups
        held = by_screen.setdefault(source, [])
        held.extend(group for group in groups if group not in held)
    return {"transitions": by_transition, "screens": by_screen} if by_transition else {}


def viewers_of(data: dict, checker, whole) -> dict:
    """見ている利用者（#1813）——権限一覧（`roles.csv`。読み方は検査と同じ `role_matrix`）のロールごとに、隠す項目と遷移の番号。
    項目は `出す利用者` が決まっていて（空でも印のあるセルでもない）そのロールを挙げないもの・隠した一覧の一覧の列（同じ画面の、項目名がまとまりの一覧）・
    遷移が全部隠れるボタン、遷移は `操作` が権限一覧でそのロールに `不可` のもの・隠した項目をきっかけにするもの。
    見本のデータ（#1814）があれば、隠した一覧の列と同じ名前の見本の一覧の列も（`samples`。`hidden_sample_columns`。#1847）。
    権限一覧が無い・ロールが無い・どのロールにも隠すものが無ければ {}（埋め込まない——前と同じバイト）。"""
    matrix = checker.role_matrix(whole)
    if matrix is None or not matrix.roles:
        return {}
    items, transitions = data["items"], data["transitions"]
    undecided = lambda value: bool(checker.find_markers(screens_check.mask_undecided(value)))
    hidden_items: dict[str, list[str]] = {}
    hidden_transitions: dict[str, list[str]] = {}
    hidden_samples: dict[str, dict[str, list[str]]] = {}
    for role in matrix.roles:
        hidden: list[str] = []
        for item in items:
            value = item.get(screens_check.VIEWER_COLUMN) or ""
            names = {name.strip() for name in value.split(screens_check.SEPARATOR) if name.strip()}
            if names and not undecided(value) and role not in names:
                hidden.append(item["番号"])
        lists = {(item.get("画面ID"), item.get("項目名")) for item in items if item["番号"] in hidden and item.get("種類") == LIST}
        hidden += [item["番号"] for item in items if item["番号"] not in hidden and item.get("種類") == screens_check.LIST_COLUMN
                   and (item.get("画面ID"), item.get("まとまり")) in lists]
        gone: list[str] = []
        for row in transitions:
            operation = (row.get("操作") or "").strip()
            if role in matrix.denied.get(operation, ()) or (row.get("きっかけ") or "") in hidden:
                gone.append(row["番号"])
        for item in items:  # 押しても行ける遷移が 1 つも無いボタン（遷移の無いボタンは隠さない——灰色のまま「遷移が表に無い」と出す）
            mine = [row["番号"] for row in transitions if row.get("きっかけ") == item["番号"]]
            if item.get("種類") == screens_check.BUTTON and item["番号"] not in hidden and mine and all(no in gone for no in mine):
                hidden.append(item["番号"])
        if hidden:
            hidden_items[role] = [item["番号"] for item in items if item["番号"] in hidden]
            columns = hidden_sample_columns(items, set(hidden), (data.get("samples") or {}).get("lists", {}))
            if columns:
                hidden_samples[role] = columns
        if gone:
            hidden_transitions[role] = gone
    if not hidden_items and not hidden_transitions:
        return {}
    out = {"roles": matrix.roles, "param": VIEWER_PARAM, "label": VIEWER_LABEL, "none": VIEWER_NONE,
           "items": hidden_items, "transitions": hidden_transitions}
    if hidden_samples:  # 外す見本の列がある案件だけ（#1847）。ほかの案件は前と同じバイト
        out["samples"] = hidden_samples
    return out


def hidden_sample_columns(items: list[dict], hidden: set[str], sample_lists: dict) -> dict[str, list[str]]:
    """見ている利用者（#1847）——隠した一覧の列と同じ名前の、見本の一覧（#1814）の列（一覧の番号 → 列の名前）。
    隠した列は、`種類`・`画面ID`・`まとまり`・`項目名` の前後の空白を外して一覧の列と見て、`項目名` を NFC にそろえ、見本の見出しのセル（空白を外して読む）と比べる
    ——検査（`check-screens.py`）は名前の空白を外して読むので、空白のある名前も同じ列と見る（外す側に寄せる）。
    同じ名前の見える列は、見本の描き方（`SAMPLE_APP` の `drawList`）がその見出しで描くものだけを数え、外さない——汎用の描き方（`APP`）が一覧に描く列
    （`種類`・`画面ID`・`まとまり` を空白を外さずに比べる）のうち、`項目名` を NFC にそろえただけ（空白を外さない）で見本の見出しと同じもの。
    一覧そのものを隠したなら外さない（一覧が描かれない）。"""
    trimmed = lambda item, key: (item.get(key) or "").strip()
    out: dict[str, list[str]] = {}
    for no, sample in sample_lists.items():
        own = next((item for item in items if item["番号"] == no), None)
        if own is None or no in hidden:
            continue
        gone = {nfc(trimmed(item, "項目名")) for item in items if item["番号"] in hidden and trimmed(item, "種類") == screens_check.LIST_COLUMN
                and trimmed(item, "画面ID") == trimmed(own, "画面ID") and trimmed(item, "まとまり") == trimmed(own, "項目名")}
        gone -= {nfc(item.get("項目名") or "") for item in items if item["番号"] not in hidden and item.get("種類") == screens_check.LIST_COLUMN
                 and item.get("画面ID") == own.get("画面ID") and item.get("まとまり") == own.get("項目名")}
        names = [name for name in dict.fromkeys(sample["columns"]) if name in gone]
        if names:
            out[no] = names
    return out


def viewer_menu(viewers: dict, data: dict, frame: dict, sharer: Sharer) -> dict[str, dict[str, list[str]]]:
    """見ている利用者（#1813）のロールごとに、外枠（#1810）のメニューから外す項目名（まとまり → 項目名）——外枠を描くどの画面でも、そのまとまりのその項目名の項目が隠れるもの。
    照らし方はメニューの並び（`frame_menu`）と同じ——外枠を描く画面（`frame_screens`）の項目だけを、`まとまり`・`項目名`・`画面ID` の前後の空白を外して見る。
    外枠を描く画面も `frame_data` と同じく `D-` を外した設定で決める（`中央のカード` のセルに内部の層の番号を並べても、メニューの並びと同じ画面を数える。#1849）。"""
    drawn = set(screens_check.frame_screens(cleaned(frame, sharer), data["screens"]))
    trim = lambda item, key: (item.get(key) or "").strip()
    out: dict[str, dict[str, list[str]]] = {}
    for role, hidden in viewers["items"].items():
        drop: dict[str, list[str]] = {}
        for entry in data["frame"].get("menu", []):
            for name in entry["names"]:
                mine = [item["番号"] for item in data["items"] if trim(item, "画面ID") in drawn
                        and trim(item, "まとまり") == entry["group"] and trim(item, "項目名") == name]
                if mine and all(no in hidden for no in mine):
                    drop.setdefault(entry["group"], []).append(name)
        if drop:
            out[role] = drop
    return out


def frame_of(checker, whole) -> dict:
    """外枠の設定（#1810）。読み方は検査（`check-screens.py` の `frame_setting`）と同じで、決まりに反すれば Refused（1。黙って外枠なしに落とさない）。"""
    frame, problems = checker.frame_setting(whole)
    if problems:
        raise Refused("外枠の設定が決まりに反する（references/mock.md の「外枠（#1810）」）:\n" + "\n".join(f"  {p}" for p in problems))
    return frame


def frame_data(frame: dict, data: dict, sharer: Sharer) -> dict:
    """埋め込む外枠の設定（#1810）。メニューの並びは検査と同じ `frame_menu` で、`D-` を外した後の表から作る（描き方が引く項目名と揃える）。"""
    out: dict[str, object] = {"sideLabel": FRAME_SIDE_LABEL, "mergedMark": FRAME_MERGED_MARK, "missingNote": FRAME_MISSING_NOTE,
                              "productNote": FRAME_PRODUCT_NOTE}
    if screens_check.FRAME_KEY in frame:
        menu = screens_check.frame_menu(cleaned(frame, sharer), data["screens"], data["items"])  # 設定も表と同じく D- を外してから並べる
        out["menu"] = [{"group": group, "names": names} for group, names in menu.items()]
    for key, name in ((screens_check.FRAME_MERGE_KEY, "merge"), (screens_check.FRAME_BOTTOM_KEY, "bottom"),
                      (screens_check.PRIMARY_KEY, "primary"), (screens_check.CARD_KEY, "card"), (screens_check.SELECTED_KEY, "selected"),
                      (screens_check.PRODUCT_KEY, "product")):
        if key in frame:
            out[name] = cleaned(frame[key], sharer)  # 設定のどの値からも内部の層の番号を外す（表のセルと同じ）
    return out


def cleaned(value: object, sharer: Sharer) -> object:
    """設定の値（文字列・その並び・組・対応）の全部の文字列から `D-` を外す（#1810）。"""
    if isinstance(value, str):
        return sharer.clean(value)
    if isinstance(value, dict):
        return {sharer.clean(key): cleaned(item, sharer) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [cleaned(item, sharer) for item in value]
    return value


def shown_row(name: str, row: dict[str, str], sharer: Sharer, added: dict[str, list[str]] | None = None) -> dict[str, str]:
    """埋め込む列だけ（`added` はデザインシステムで描く案件の `部品` の列。#1614）。"""
    return {column: sharer.clean(row.get(column, "")) for column in SHOWN[name] + (added or {}).get(name, []) if column in row}


def diff_entry(kind: str, label: str, changes: dict, row_tables: dict, names: dict, numbers: Numbers, sharer: Sharer,
               removed_status: str, changed_status: str, added: dict[str, list[str]] | None = None) -> dict:
    """差分 1 つ分の印（画面・項目・遷移の鍵 → 追加／変更／削除）・根拠（共有の層の Q&A の番号）・消したもの。"""
    entry: dict[str, object] = {"kind": kind, "label": label, "marks": {}, "basis": {}, "removed": []}
    for path, (row_kind, _, _) in row_tables.items():
        name = names[path]
        marks: dict[str, str] = {}
        basis: dict[str, list[str]] = {}
        for change in changes.get(row_kind, []):
            if change.status == changed_status and shown_row(name, change.before, sharer, added) == shown_row(name, change.after, sharer, added):
                continue  # 埋め込まない列・内部の層の番号だけが変わった行——共有の層には変わって見えないので印を付けない
            row = change.after if change.after is not None else change.before
            marks[change.key] = change.status
            basis[change.key] = numbers.of(row, shared_only=True)
            if change.status == removed_status:  # 消した行は、消した理由（removed.csv）に書いた番号も根拠に足す
                basis[change.key] += [n for n in numbers.of({"理由": change.reason or ""}, shared_only=True) if n not in basis[change.key]]
                entry["removed"].append({"table": name, "kind": row_kind, "key": change.key, "row": shown_row(name, row, sharer, added),
                                         "reason": sharer.clean(change.reason or ""), "basis": basis[change.key]})
        entry["marks"][name] = marks
        entry["basis"][name] = basis
    return entry


def qa_class(row: dict[str, str], qa) -> str:
    """Q&A の行の分け方（`references/mock.md` の「未回答・未反映」）。"""
    if row.get("回答", "").strip() in ("", qa.NO_ANSWER):
        return UNANSWERED
    state = row.get("状態", "").strip()
    if state == qa.DONE:
        return REFLECTED
    if qa.is_provisional(row):
        return PROVISIONAL
    return UNREFLECTED


class Kit:
    """名指したデザインシステムの描画キット（タグの時点のファイル）と、描き方を引く部品の層（#1614）。"""

    def __init__(self, design, css: str, js: str, by_kind: dict[str, str]) -> None:
        self.design = design
        self.css = css
        self.js = js
        self.by_kind = by_kind  # 項目の種類 → その種類を挙げる最初の部品の名前（名前が空なら ID）

    @property
    def source(self) -> str:
        return DESIGN_SOURCE.format(repo=self.design.repo, tag=self.design.tag, name=self.design.name)

    @property
    def provenance(self) -> str:
        d = self.design
        return f"{d.repo} の {d.name}（タグ {d.tag}・コミット {d.commit}）"


def kit_path(link: str) -> str | None:
    """層 `参照` の `リンク` が、リポジトリの中のファイルを指す相対のパスなら正規化したもの。外・空・`#` 付きなら None。"""
    if not link or link.startswith("/") or "\\" in link or "#" in link or "\0" in link:
        return None
    norm = posixpath.normpath(link)
    if norm in (".", "..") or norm.startswith("../"):
        return None
    return norm


def read_kit(checker, whole) -> Kit | None:
    """`settings.csv` がデザインシステムを名指していれば、その描画キットを手元の clone のタグの時点から読む。名指さなければ None。
    読めなければ Stop（4。書かない——`references/mock.md` の「デザインシステムで描く」）。design-system のスクリプトは読み込まない。"""
    if not checker.named(whole, screens_check.DESIGN_KEY):
        return None
    setting = checker.named_setting(whole, screens_check.DESIGN_KEY)
    if not isinstance(setting, tuple):
        raise screens_check.Stop(f"{screens_check.SETTINGS} の {screens_check.DESIGN_KEY} の行を読めない"
                                 "（`<持ち主>/<リポジトリ> <名前> <タグ>` の 1 行——check-screens.py で直す）")
    design = checker.load_design(*setting)  # 読めなければ Stop
    ext = checker.external_module("デザインシステムを")
    texts: dict[str, str] = {}
    try:
        layer = ext.read_layer(design.clone, design.commit, design.name, KIT_LAYER, *KIT_RANGE)
        for rid in (KIT_CSS_ROW, KIT_JS_ROW):
            row = layer.rows.get(rid)
            if row is None:
                raise screens_check.Stop(f"{design.label} の描画キットを読めない: 層 {KIT_LAYER} に行 {rid} が無い")
            path = kit_path(row.get("リンク", "").strip())
            if path is None:
                raise screens_check.Stop(f"{design.label} の描画キットを読めない: 層 {KIT_LAYER} の行 {rid} の リンク がリポジトリの中のファイルを指していない")
            raw = ext.read_blob(design.clone, design.commit, path)
            try:
                texts[rid] = raw.decode("utf-8")
            except UnicodeDecodeError:
                raise screens_check.Stop(f"{design.label} の描画キットを読めない: {path} が UTF-8 でない") from None
            found = KIT_EXTERNAL[rid].search(texts[rid])
            if found:  # 埋め込むとモックが外を読む——汎用に落とさず止める
                raise screens_check.Stop(f"{design.label} の描画キットを読めない: {path} が外を読む書き方（{found.group(0)!r}）を持つ")
    except screens_check.Stop:
        raise
    except (ext.Undetermined, ext.LayerMissing) as e:
        raise screens_check.Stop(f"{design.label} の描画キットを読めない: {e}") from None
    except Exception as e:  # noqa: BLE001 — git が無い・パスが読めないなど。汎用の描き方に落とさない
        raise screens_check.Stop(f"{design.label} の描画キットを読めない: {type(e).__name__}: {e}") from None
    by_kind: dict[str, str] = {}
    for rid, row in design.rows.items():
        name = (row.get(screens_check.DESIGN_NAME) or "").strip() or rid
        for kind in (row.get(KINDS_COLUMN) or "").split(screens_check.SEPARATOR):
            kind = kind.strip()
            if kind and kind not in by_kind:
                by_kind[kind] = name
    return Kit(design, texts[KIT_CSS_ROW], texts[KIT_JS_ROW], by_kind)


def explain_closed(checker, whole) -> bool:
    """`settings.csv` の `説明の既定`（#1807）が `閉じる` なら True。読み方は検査（`check-screens.py` の `explain_setting`）と同じで、
    決まりに反すれば Refused（1。黙って既定に落とさない）。"""
    value, problem = checker.explain_setting(whole)
    if problem:
        raise Refused(f"{problem}（references/mock.md の「画面本体と説明を分けて見る」）")
    return value == EXPLAIN_CLOSED


def build(docs: Path, upto: int | None, spec_loop: Path, spec_loop_version: str, since: str | None = None,
          link=None, info: dict | None = None) -> tuple[Path, str, list[str]]:
    """(出力のディレクトリ, HTML, 警告)。書かない（書くのは `main`。MkDocs のフック（`mkdocs-pages.py`）も読み込んで使う）。
    `since` は基準の時点（`--since`。#1096）、`link` は仕様書へのリンクの作り方（`document_links`。#1098）。
    `info` を渡せば、デザインシステムで描いたとき `見た目の出どころ` を入れる（#1614。`main` が標準出力に出す）。
    MkDocs のフックは `since` を渡さない——サイトのモックに基準の時点からの印は付かない（前の版からの印は `--upto` と同じく付く）。"""
    checker = screens_check.Checker(spec_loop, docs, upto)
    problems, versions, whole = checker.merged()
    if problems:
        raise Refused("版の重ね合わせが spec-loop の決まりに反する:\n" + "\n".join(f"  {p}" for p in problems))
    number = upto or len(versions)
    forbidden = forbidden_renderers(versions)
    if forbidden:
        raise Refused("描き方のファイルを版の中に置いている（版の外の " + RENDERERS + "/ に置く——references/mock.md）:\n"
                      + "\n".join(f"  {p}" for p in forbidden))
    missing = [p for p in screens_check.TABLES if p not in whole.headers]
    if missing:
        raise Refused("画面の表が揃っていない（3 つの表を置く）: " + "、".join(missing))
    # 案件の profile の列（`references/profiles.md`）を足した見出し行で照らす。読めない・誤った profile なら決まりの列だけ（検査が違反を出す）。
    # 外部の profile・デザインシステムを名指した案件は、それらが足した列を後ろに受け付ける——読まずに判定する（手元の clone の無い CI でも作る。
    # 足した列は埋め込まない——`SHOWN` に無い。`references/mock.md` の「共有の層だけを出す」）
    profile = checker.read_profile(whole)
    extra = screens_check.PROFILES[profile]["columns"] if profile in screens_check.PROFILES else {}
    named = (checker.named(whole, screens_check.EXTERNAL_KEY), checker.named(whole, screens_check.DESIGN_KEY))
    for path in screens_check.TABLES:
        expected = screens_check.core_columns(path, whole.headers[path]) + extra.get(path, [])
        if not screens_check.header_accepts(path, whole.headers[path], profile, *named):
            raise Refused(f"{path}: 見出し行が決まり（{','.join(expected)}）と違う: {','.join(whole.headers[path])}")

    # デザインシステムを名指していれば描画キットを読む（#1614）——読めなければ Stop（4。書かない）。名指さなければ今までと同じバイト
    kit = read_kit(checker, whole)
    # 説明を閉じて始めるか（#1807）——値が違えば 1（書かない）。描画キットの後に読む（検査も読めないデザインシステムで先に 4 で止まる）
    closed = explain_closed(checker, whole)
    frame = frame_of(checker, whole)  # 外枠（#1810）——形が違えば 1（書かない）。置かない案件は前と同じバイト
    added = {"items": [screens_check.COMPONENT_COLUMN]} if kit else None

    sharer = Sharer(checker.qa)
    names = {screens_check.SCREENS: "screens", screens_check.ITEMS: "items", screens_check.TRANSITIONS: "transitions"}
    data: dict[str, object] = {}
    for path, name in names.items():
        data[name] = [shown_row(name, row, sharer, added) for row in whole.tables[path].values()]

    # ---- 差分の印（前の版から・基準の時点から）
    diff_versions = load_diff(spec_loop)
    # 画面の 3 つの表だけ——spec-loop の一覧にはデザインの表も載る（#1617）。それを画面の表として回さない
    row_tables = {path: checker.versions.ROW_TABLES[path] for path in names}
    numbers = Numbers(checker)
    diffs = []
    if number > 1:
        try:
            diff_problems, diff = diff_versions.compare(docs, number)
        except diff_versions.merge_versions.Unreadable as e:
            raise screens_check.Unreadable(str(e)) from None
        if diff_problems:
            raise Refused("前の版との差分を作れない:\n" + "\n".join(f"  {p}" for p in diff_problems))
        diffs.append(diff_entry("version", f"前の版（v{number - 1}）から", diff.changes, row_tables, names, numbers, sharer,
                                diff_versions.REMOVED, diff_versions.CHANGED, added))
    if since is not None:
        label, before, used = baseline(docs, since, number, checker.versions)
        reasons: dict = {}
        # 基準の時点に重ねた版から v<n> までの removed.csv の理由（それより前の版の理由は、基準の時点より前に消した行のもの）
        for _, root in versions[max(used, 1) - 1:number]:
            reasons.update(diff_versions.removal_reasons(root))
        changes = {}
        for path, (row_kind, _, _) in row_tables.items():
            changes[row_kind] = diff_versions.compare_maps(before.tables.get(path, {}), whole.tables[path])
            for change in changes[row_kind]:
                if change.status == diff_versions.REMOVED:
                    change.reason = reasons.get((row_kind, change.key), "")
        diffs.append(diff_entry("since", f"基準の時点 {label} から", changes, row_tables, names, numbers, sharer,
                                diff_versions.REMOVED, diff_versions.CHANGED, added))
    data["diffs"] = diffs

    # ---- Q&A（共有の層だけを埋め込む）・レビュー会の進め方・未回答の注記・未反映の警告
    qa = checker.qa
    screens_raw = whole.tables[screens_check.SCREENS]
    items_raw = whole.tables[screens_check.ITEMS]
    transitions_raw = whole.tables[screens_check.TRANSITIONS]
    screen_refs: dict[str, list[str]] = {}  # 画面 → その画面に掛かる Q&A の番号（共有と内部）
    for key, row in screens_raw.items():
        found = numbers.of(row)
        related = [r for r in items_raw.values() if r.get("画面ID") == key] + [r for r in transitions_raw.values() if r.get("遷移元") == key]
        for other in related:  # その画面の項目と、その画面を遷移元にする遷移
            found += [n for n in numbers.of(other) if n not in found]
        screen_refs[key] = found
    shared = {no: row for no, row in whole.qa.items() if not qa.is_internal_number(no)}
    all_qa = {**whole.qa, **whole.internal}
    agenda_numbers = [no for no, row in shared.items() if row.get("状態", "").strip() != qa.DONE]
    referenced = [n for found in screen_refs.values() for n in found if n in shared]
    embedded_qa = [no for no in shared if no in agenda_numbers or no in referenced]
    data["qa"] = [{column: sharer.clean(shared[no].get(column, "")) for column in QA_SHOWN} for no in embedded_qa]
    data["qaClass"] = {no: qa_class(shared[no], qa) for no in embedded_qa}
    data["agenda"] = [{"No": no, "screens": [key for key, found in screen_refs.items() if no in found]} for no in agenda_numbers]
    data["screenQa"] = {key: [n for n in found if n in shared] for key, found in screen_refs.items()}
    unanswered = {no for no in embedded_qa if data["qaClass"][no] == UNANSWERED}
    data["pending"] = {
        name: {key: [n for n in numbers.of(row, shared_only=True) if n in unanswered]
               for key, row in whole.tables[path].items() if any(n in unanswered for n in numbers.of(row, shared_only=True))}
        for path, name in ((screens_check.ITEMS, "items"), (screens_check.TRANSITIONS, "transitions"))}
    warnings: list[str] = []
    for key, found in screen_refs.items():
        for no in found:
            row = all_qa.get(no)
            if row is not None and qa_class(row, qa) == UNREFLECTED:
                warnings.append(f"画面 {key} に掛かる Q&A {no} は回答があるが未反映（回答を反映してからモックを作る——references/mock.md）")

    marks = agenda_marks(data["qa"], agenda_numbers, qa.OPTION_SEPARATOR, spec_loop, warnings)  # 推奨の印の位置（#2072）——下位の選択肢を持つ推奨の選択肢がある案件だけ埋め込む。ほかの案件は前と同じバイト
    if marks:
        data["agendaMarks"] = marks
    repo = docs.resolve().parent
    out_dir = repo / OUT_DIR / f"v{number}"
    screens = {row["画面ID"]: row for row in screens_raw.values()}
    renderer_dir = renderer_dir_of(docs)
    renderers, used, renderer_warnings = read_renderers(renderer_dir, screens)
    # 見本のデータ（#1814）——置いた案件だけ埋め込む。置かない案件（ディレクトリが無い・読める見本が 1 つも無い）は前と同じバイト
    sample_dir = sample_dir_of(docs)
    samples, sample_files, sample_warnings = read_samples(sample_dir, screens, {row["番号"]: row for row in items_raw.values()}, sharer)
    warnings = renderer_warnings + sample_warnings + warnings
    provenance = {
        "版": f"v{number}",
        "表の出どころ": source_of_tables(docs, checker.versions),
        "生成器": generator_version(),
        "描き方のファイル": source_of_renderers(renderer_dir, used),
        "spec-loop": spec_loop_version,
    }
    if samples:
        provenance["見本のデータ"] = source_of_renderers(sample_dir, sample_files)
    if kit:
        provenance["デザインシステム"] = kit.provenance
        data["design"] = {"source": kit.source, "byKind": kit.by_kind}
        if not screens_check.RELEASE_TAG.fullmatch(kit.design.tag):
            warnings.append(f"{screens_check.SETTINGS} {screens_check.DESIGN_KEY}: タグ {kit.design.tag!r} は release-v<n> の形でない"
                            "（リリースした版を名指す——作業中の版は承認の前の中身）")
        if info is not None:
            info["見た目の出どころ"] = kit.source
    if kit:  # 部品のセルの前後の空白を外し、未決定の印のあるセルは部品の無い項目として描く（検査の `cells` と同じ読み方）
        for item in data["items"]:
            value = (item.get(screens_check.COMPONENT_COLUMN) or "").strip()
            item[screens_check.COMPONENT_COLUMN] = "" if checker.find_markers(screens_check.mask_undecided(value)) else value
    data["provenance"] = provenance
    data["renderers"] = sorted(renderers)
    data["documents"] = document_links(versions, number, screens, out_dir, whole.files, link)
    data["proseSections"] = [name for name, tabled in screens_check.SECTIONS if not tabled]
    data["entryKind"] = screens_check.ENTRY_KIND
    data["childKinds"] = list(screens_check.CHILD_KINDS)
    data["tabKind"] = screens_check.REACHED_WITH_PARENT[0]  # 親の画面の中で切り替える種別。ほかの親を持つ種別（dialog）は親の上に重ねる
    data["separator"] = screens_check.SEPARATOR
    data["kinds"] = {"button": screens_check.BUTTON, "input": screens_check.INPUT, "listColumn": screens_check.LIST_COLUMN,
                     "list": LIST}
    data["appView"] = APP_VIEW
    data["qaWords"] = {"noRecommendation": qa.NO_RECOMMENDATION, "optionSeparator": qa.OPTION_SEPARATOR,
                       "unanswered": UNANSWERED, "unreflected": UNREFLECTED, "removed": diff_versions.REMOVED}
    if samples:
        data["samples"] = samples
    failures = failures_of(data["items"], checker)  # 失敗の分岐（#1815）——持つ案件だけ埋め込む。持たない案件は前と同じバイト
    if failures:
        data["failures"] = {"heading": FAILURE_HEADING, "prefix": FAILURE_PREFIX, "items": failures}
    inputs = inputs_of(data["items"], checker)  # 入力の形（#1811）——持つ案件だけ埋め込む。持たない案件は前と同じバイト
    if inputs:
        data["inputs"] = {"radio": screens_check.INPUT_FORMS[0], "select": screens_check.INPUT_FORMS[1], "placeholder": INPUT_PLACEHOLDER,
                          "items": inputs}
    reveals = reveals_of(data["transitions"], checker)  # 押すと出すまとまり（#1812）——持つ案件だけ埋め込む。持たない案件は前と同じバイト
    if reveals:
        data["reveals"] = reveals
    if frame:
        data["frame"] = frame_data(frame, data, sharer)
    try:
        viewers = viewers_of(data, checker, whole)  # 見ている利用者（#1813）——隠すものがある案件だけ埋め込む。ほかの案件は前と同じバイト
    except screens_check.Unreadable as e:  # 読めない権限一覧でモックを止めない（表の検査の結果に依らず作る。検査は前から 2 で止める）
        viewers = {}
        warnings.append(f"見ている利用者を切り替えずに作った——{e}")
    if viewers:
        menu = viewer_menu(viewers, data, frame, sharer) if "frame" in data else {}
        if menu:
            viewers["menu"] = menu
        data["viewers"] = viewers
    return out_dir, render_html(number, data, renderers, kit, closed), warnings


# ---- HTML

STYLE = """
:root { color-scheme: light; --line: #c8ccd2; --muted: #5b6370; --accent: #1f5fbf; --bg: #f5f6f8; --off: #9aa0a8; }
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, -apple-system, "Hiragino Sans", "Noto Sans JP", sans-serif; background: var(--bg); color: #1d2228; }
header.bar { padding: 8px 16px; background: #1d2228; color: #fff; font-size: 13px; display: flex; gap: 16px; flex-wrap: wrap; align-items: center; }
header.bar select { font: inherit; }
#app { display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 16px; padding: 16px; }
@media (max-width: 900px) { #app { grid-template-columns: 1fr; } }
#stage { position: relative; background: #fff; border: 1px solid var(--line); border-radius: 6px; padding: 16px; min-height: 320px; }
#explain { background: #fff; border: 1px solid var(--line); border-radius: 6px; padding: 12px 16px; font-size: 13px; }
#explain h2 { font-size: 14px; margin: 12px 0 4px; }
#explain dl { margin: 0; display: grid; grid-template-columns: 7em 1fr; gap: 2px 8px; }
#explain dt { color: var(--muted); }
#explain dd { margin: 0; white-space: pre-wrap; }
#message { min-height: 1.5em; margin: 0 16px; color: #a3261b; font-weight: bold; }
.screen-head { display: flex; align-items: baseline; gap: 8px; border-bottom: 1px solid var(--line); margin-bottom: 12px; }
.screen-head h1 { font-size: 18px; margin: 0 0 8px; }
.screen-head .meta { color: var(--muted); font-size: 12px; }
fieldset { border: 1px solid var(--line); border-radius: 4px; margin: 0 0 12px; padding: 8px 12px; }
legend { color: var(--muted); font-size: 12px; }
.field { display: grid; grid-template-columns: 10em 1fr; gap: 8px; align-items: center; margin: 4px 0; }
.field .label { color: var(--muted); }
.required::after { content: " *"; color: #a3261b; }
button.mock-button { font: inherit; padding: 4px 12px; margin: 4px 8px 4px 0; border: 1px solid var(--accent); background: #fff; color: var(--accent); border-radius: 4px; cursor: pointer; }
button.mock-button.no-transition { border-color: var(--off); color: var(--off); background: #eceef1; cursor: not-allowed; }
table.mock-list { border-collapse: collapse; width: 100%; margin: 4px 0; }
table.mock-list th, table.mock-list td { border: 1px solid var(--line); padding: 4px 8px; text-align: left; }
table.mock-list tr.clickable { cursor: pointer; }
table.mock-list tr.clickable:hover { background: #eef3fb; }
.clickable-item { cursor: pointer; color: var(--accent); text-decoration: underline; }
.tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--line); margin: 12px 0 8px; }
.tabs button { font: inherit; border: 1px solid var(--line); border-bottom: none; background: #eceef1; padding: 4px 12px; border-radius: 4px 4px 0 0; cursor: pointer; }
.tabs button[aria-selected="true"] { background: #fff; font-weight: bold; }
.overlay { position: absolute; inset: 0; background: rgba(29, 34, 40, 0.35); display: flex; align-items: center; justify-content: center; border-radius: 6px; }
.overlay .dialog { background: #fff; border-radius: 6px; padding: 16px; min-width: 60%; max-width: 90%; box-shadow: 0 4px 24px rgba(0,0,0,.25); }
.chooser { border: 1px solid var(--accent); border-radius: 4px; padding: 8px; margin: 8px 0; background: #f4f8fe; }
.chooser button { display: block; margin: 4px 0; font: inherit; cursor: pointer; }
footer#provenance { padding: 8px 16px 24px; color: var(--muted); font-size: 12px; }
footer#provenance dl { display: grid; grid-template-columns: 9em 1fr; gap: 2px 8px; margin: 0; }
footer#provenance dd { margin: 0; word-break: break-all; }
.renderer-error { color: #a3261b; }
.diff-mark { display: inline-block; font-size: 11px; padding: 0 6px; margin: 0 4px; border-radius: 8px; background: #fff3cd; color: #6b4e00; border: 1px solid #e0c060; }
.diff-mark[data-diff="追加"] { background: #e3f4e6; color: #1f5b2c; border-color: #8cc79a; }
.diff-mark[data-diff="削除"] { background: #fbe5e3; color: #7a1f17; border-color: #e0a19a; }
.pending-note { display: inline-block; font-size: 11px; padding: 0 6px; margin: 0 4px; border-radius: 4px; background: #eef3fb; color: #1f3f7a; border: 1px dashed #7d9bd1; }
.item-notes { margin: 0 0 4px; }
.unreflected { color: #a3261b; }
section.panel { margin: 0 16px 12px; background: #fff; border: 1px solid var(--line); border-radius: 6px; padding: 4px 12px; font-size: 13px; }
section.panel summary { cursor: pointer; font-weight: bold; padding: 4px 0; }
section.panel ol, section.panel ul { margin: 4px 0 8px; padding-left: 1.5em; }
section.panel li { margin: 4px 0; }
button.agenda-question, button.removed-entry, button.goto { font: inherit; border: none; background: none; color: var(--accent); text-decoration: underline; cursor: pointer; padding: 0; text-align: left; }
.options { color: var(--muted); }
header.bar button.bar-button { font: inherit; padding: 2px 10px; border: 1px solid #fff; background: none; color: #fff; border-radius: 4px; cursor: pointer; }
header.bar a { color: #fff; }
body.explain-closed #explain, body.explain-closed #provenance, body.explain-closed #agenda, body.explain-closed #removed { display: none; }
body.explain-closed #app, html.view-app #app { grid-template-columns: minmax(0, 1fr); }
html.view-app header.bar, html.view-app #agenda, html.view-app #removed, html.view-app #explain, html.view-app #provenance,
html.view-app .screen-head .meta, html.view-app .item-notes, html.view-app .pending-note, html.view-app .diff-mark { display: none; }
#chooser-panel { position: fixed; left: 16px; right: 16px; bottom: 16px; z-index: 10; max-width: 720px; margin: 0 auto; background: #fff;
  border: 1px solid var(--accent); border-radius: 6px; padding: 8px 12px; box-shadow: 0 4px 24px rgba(0,0,0,.25); font-size: 13px; }
#chooser-panel[hidden] { display: none; }
#chooser-panel .chooser-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
"""

APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var RENDERERS = window.screenSpecRenderers || {};
  var K = DATA.kinds;
  var screens = {}, order = [];
  DATA.screens.forEach(function (s) { screens[s["画面ID"]] = s; order.push(s["画面ID"]); });
  var itemsOf = {}, items = {};
  DATA.items.forEach(function (it, at) {
    it.__at = at;
    items[it["番号"]] = it;
    (itemsOf[it["画面ID"]] = itemsOf[it["画面ID"]] || []).push(it);
  });
  Object.keys(itemsOf).forEach(function (k) {
    itemsOf[k].sort(function (a, b) {
      var x = parseInt(a["並び順"], 10), y = parseInt(b["並び順"], 10);
      x = isNaN(x) ? Infinity : x; y = isNaN(y) ? Infinity : y;
      return x !== y ? (x < y ? -1 : 1) : a.__at - b.__at;
    });
  });
  var transitions = {}, byTrigger = {};
  DATA.transitions.forEach(function (t) {
    transitions[t["番号"]] = t;
    (byTrigger[t["きっかけ"]] = byTrigger[t["きっかけ"]] || []).push(t);
  });
  var W = DATA.qaWords;
  var qa = {};
  DATA.qa.forEach(function (q) { qa[q["No"]] = q; });
  var agendaList = document.getElementById("agenda-list");
  var removedList = document.getElementById("removed-list");
  var values = {};    // 項目の値（モックの中だけで覚える）
  var history = [];   // 通った遷移
  var selectedTab = {};
  var current = null;
  var stage = document.getElementById("stage");
  var explain = document.getElementById("explain");
  var message = document.getElementById("message");
  var picker = document.getElementById("screen-picker");
  var chooserPanel = document.getElementById("chooser-panel");
  var chooserBody = document.getElementById("chooser-body");
  var appLink = document.getElementById("app-view-link");
  var explainToggle = document.getElementById("explain-toggle");

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") node.className = attrs[k]; else node.setAttribute(k, attrs[k]);
    });
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function say(text) { message.textContent = text; }
  function nameOf(id) { return screens[id] ? screens[id]["画面名"] : id; }

  // ---- 差分の印（前の版から・基準の時点から）と未回答の注記
  function diffMarks(table, key) {
    var out = [];
    DATA.diffs.forEach(function (d) {
      var status = d.marks[table] && d.marks[table][key];
      if (status) out.push({diff: d, status: status, basis: (d.basis[table] && d.basis[table][key]) || []});
    });
    return out;
  }
  function markText(m) { return m.diff.label + " " + m.status + (m.basis.length ? "（根拠: " + m.basis.join(DATA.separator) + "）" : ""); }
  function markNodes(table, key, prefix) {
    return diffMarks(table, key).map(function (m) {
      return el("span", {"class": "diff-mark", "data-diff": m.status, "data-diff-of": m.diff.kind, "data-diff-table": table,
                         "data-diff-key": key}, (prefix || "") + markText(m));
    });
  }
  function pendingText(no) {
    var q = qa[no] || {};
    var r = q["推奨"];
    return (r && r !== W.noRecommendation ? "推奨案（" + r + "）で描いている。" : "推奨なし（表の値で描いている）。") + no + " は未回答";
  }
  function pendingOf(table, key) { return (DATA.pending[table] && DATA.pending[table][key]) || []; }
  function pendingNodes(table, key, prefix) {
    return pendingOf(table, key).map(function (no) {
      return el("span", {"class": "pending-note", "data-pending-table": table, "data-pending": key, "data-question": no}, (prefix || "") + pendingText(no));
    });
  }
  function notes(item) {  // 項目の印・注記と、それを きっかけ にする遷移の印・注記
    var nodes = markNodes("items", item["番号"]).concat(pendingNodes("items", item["番号"]));
    (byTrigger[item["番号"]] || []).forEach(function (t) {
      var prefix = "遷移 " + t["番号"] + ": ";
      nodes = nodes.concat(markNodes("transitions", t["番号"], prefix), pendingNodes("transitions", t["番号"], prefix));
    });
    if (!nodes.length) return null;
    var box = el("div", {"class": "item-notes", "data-notes": item["番号"]});
    nodes.forEach(function (n) { box.appendChild(n); });
    return box;
  }

  function follow(number) {
    var t = transitions[number];
    if (!t) { say("遷移が表に無い: " + number); return false; }
    if (!screens[t["遷移先"]]) { say("遷移 " + number + " の行き先 " + t["遷移先"] + " が画面の表に無い"); return false; }
    history.push(t);
    open(t["遷移先"]);
    return true;
  }

  function showTransitions(list) {
    clearExplain();
    var box = el("section");
    box.appendChild(el("h2", null, "ボタンの遷移"));
    list.forEach(function (t) {
      var dl = el("dl");
      var pairs = [["番号", t["番号"]], ["行き先", t["遷移先"] + " " + nameOf(t["遷移先"])], ["操作", t["操作"]], ["条件", t["条件"]],
       ["結果", t["結果"]], ["根拠", t["根拠"]]];
      diffMarks("transitions", t["番号"]).forEach(function (m) { pairs.push(["差分", markText(m)]); });
      pendingOf("transitions", t["番号"]).forEach(function (no) { pairs.push(["未回答", pendingText(no)]); });
      pairs.forEach(function (p) {
        dl.appendChild(el("dt", null, p[0])); dl.appendChild(el("dd", null, p[1] || "—"));
      });
      box.appendChild(dl);
    });
    explain.appendChild(box);
    drawHistory();
  }

  function trigger(item, node, attribute) {
    var list = byTrigger[item["番号"]] || [];
    node.setAttribute(attribute || "data-item", item["番号"]);
    node.addEventListener("mouseenter", function () { if (list.length) showTransitions(list); });
    node.addEventListener("focus", function () { if (list.length) showTransitions(list); });
    node.addEventListener("mouseleave", function () { drawExplain(current); });
    node.addEventListener("click", function (event) {
      event.preventDefault();
      closeChooser();  // 前のきっかけの選びを残さない（遷移が無い・1 つ・行き先が表に無いときも。#1807）
      if (!list.length) { say("遷移が表に無い: " + item["項目名"] + "（" + item["番号"] + "）を きっかけ にする遷移"); return; }
      if (list.length === 1) { follow(list[0]["番号"]); return; }
      var chooser = el("div", {"class": "chooser", "data-role": "chooser"});
      chooser.appendChild(el("div", null, item["項目名"] + " の遷移（条件で分かれる）"));
      list.forEach(function (t) {
        var b = el("button", {"type": "button", "data-transition": t["番号"]},
          t["番号"] + ": " + (t["条件"] || "条件なし") + " → " + nameOf(t["遷移先"]));
        b.addEventListener("click", function () { if (!follow(t["番号"])) closeChooser(); });  // 行き先が表に無ければ描き直さないので、ここで閉じる
        chooser.appendChild(b);
      });
      // 分岐の選びはモックの操作の補助で、実際の画面には出ない——画面（#stage）の外の欄に出す。欄は 1 つで、中身を入れ替える（#1807）
      chooserBody.appendChild(chooser);  // 中身は押した時点で空にしてある（上の closeChooser）
      chooserPanel.hidden = false;
      chooserFrom = node;  // 閉じたらフォーカスを戻す先
      chooser.querySelector("button").focus();  // キーボードでも次に選べる（欄は文書の最後にある）
    });
    return node;
  }

  function button(item) {
    var list = byTrigger[item["番号"]] || [];
    var b = el("button", {"type": "button", "class": "mock-button" + (list.length ? "" : " no-transition"),
                          "data-role": "button", "aria-disabled": list.length ? "false" : "true"}, item["項目名"]);
    return trigger(item, b);
  }

  function field(item) {
    var row = el("div", {"class": "field", "data-field": item["番号"]});
    var label = el("span", {"class": "label" + (item["必須"] === "はい" ? " required" : ""), "data-role": "item-name"}, item["項目名"]);
    row.appendChild(label);
    if (item["種類"] === K.input) {
      var input = el("input", {"type": "text", "data-item": item["番号"]});
      input.value = values[item["番号"]] !== undefined ? values[item["番号"]] : item["例"];
      input.addEventListener("input", function () { values[item["番号"]] = input.value; });
      row.appendChild(input);
      if (byTrigger[item["番号"]]) {  // 入力の項目を きっかけ にする遷移——入力欄は入力に使い、隣の印で遷移する
        var go = el("button", {"type": "button", "class": "mock-button follow-input"}, "→ " + item["項目名"]);
        row.appendChild(trigger(item, go, "data-trigger"));
      }
    } else {
      var shown = el("span", {"data-item": item["番号"]},
                     item["例"] || item["中身"] || (byTrigger[item["番号"]] ? item["項目名"] : ""));  // 押せる項目は空にしない
      if (byTrigger[item["番号"]]) { shown.className = "clickable-item"; trigger(item, shown); }
      row.appendChild(shown);
    }
    return row;
  }

  function listTable(item, columns) {
    var wrap = el("div", {"data-list": item["番号"]});
    wrap.appendChild(el("div", {"class": "label", "data-role": "item-name"}, item["項目名"]));
    var filters = columns.filter(function (c) { return c["絞り込み"] === "はい"; });
    filters.forEach(function (c) {
      var f = el("div", {"class": "field"});
      f.appendChild(el("span", {"class": "label"}, c["項目名"] + "（絞り込み）"));
      f.appendChild(el("input", {"type": "text", "data-filter": c["番号"]}));
      wrap.appendChild(f);
    });
    var table = el("table", {"class": "mock-list"});
    var head = el("tr");
    columns.forEach(function (c) {
      var th = el("th", {"data-item": c["番号"], "data-role": "item-name"}, c["項目名"] + (c["並び替え"] === "はい" ? " ⇅" : ""));
      if (byTrigger[c["番号"]]) { th.className = "clickable-item"; trigger(c, th); }
      head.appendChild(th);
    });
    table.appendChild(head);
    var row = el("tr");
    columns.forEach(function (c) { row.appendChild(el("td", null, c["例"] || "")); });
    if (!columns.length) row.appendChild(el("td", null, item["項目名"]));  // 列の無い一覧も押せる行を持つ
    if (byTrigger[item["番号"]]) { row.className = "clickable"; trigger(item, row); }
    else row.setAttribute("data-item", item["番号"]);
    table.appendChild(row);
    wrap.appendChild(table);
    return wrap;
  }

  function drawItems(id, container) {
    var list = itemsOf[id] || [];
    var lists = {};
    list.forEach(function (it) { if (it["種類"] === K.list) lists[it["項目名"]] = it; });
    var used = {};
    var groups = [], byGroup = {};
    list.forEach(function (it) {
      if (it["種類"] === K.listColumn && lists[it["まとまり"]]) return;  // 一覧の列は一覧の中に描く
      var g = it["まとまり"] || "";
      if (!byGroup[g]) { byGroup[g] = []; groups.push(g); }
      byGroup[g].push(it);
    });
    groups.forEach(function (g) {
      var box = el("fieldset", {"data-group": g});
      box.appendChild(el("legend", null, g));
      byGroup[g].forEach(function (it) {
        var drawnItems = [it];
        if (it["種類"] === K.button) box.appendChild(button(it));
        else if (it["種類"] === K.list) {
          var columns = list.filter(function (c) { return c["種類"] === K.listColumn && c["まとまり"] === it["項目名"]; });
          box.appendChild(listTable(it, columns));
          drawnItems = drawnItems.concat(columns);
        } else box.appendChild(field(it));
        drawnItems.forEach(function (d) { var n = notes(d); if (n) box.appendChild(n); });
      });
      container.appendChild(box);
    });
  }

  function context(id, container) {
    return {
      screen: screens[id],
      items: (itemsOf[id] || []).slice(),
      root: container,
      button: function (number) {
        var it = items[number];
        if (!it || it["画面ID"] !== id) return el("span", {"class": "renderer-error"}, "項目が表に無い: " + number);
        if (it["種類"] !== K.button) return el("span", {"class": "renderer-error"}, "ボタンでない項目: " + number);
        return button(it);
      },
      item: function (number) {
        var it = items[number];
        if (!it || it["画面ID"] !== id) return el("span", {"class": "renderer-error"}, "項目が表に無い: " + number);
        return it["種類"] === K.button ? button(it) : field(it);
      },
      value: function (number) { var it = items[number]; return values[number] !== undefined ? values[number] : (it ? it["例"] : undefined); },
      follow: follow
    };
  }

  function drawBody(id, container) {
    var custom = RENDERERS[id];
    if (!custom && DATA.renderers.indexOf(id) >= 0) {
      container.appendChild(el("p", {"class": "renderer-error"}, "描き方のファイル " + id + ".js を読み込めない（構文の誤りなど）——表の既定の描き方で描く"));
    }
    if (custom) {
      try { custom(context(id, container)); return; }
      catch (e) {
        container.appendChild(el("p", {"class": "renderer-error"}, "描き方のファイル " + id + ".js が失敗した: " + e + "（表の既定の描き方で描く）"));
      }
    }
    drawItems(id, container);
  }

  function drawScreen(id, container, path, drawn) {
    drawn = drawn || {};
    drawn[id] = true;  // 親画面が巡っている（検査の違反）とき、描いた画面をタブとして描き直さない
    var s = screens[id];
    var head = el("div", {"class": "screen-head"});
    head.appendChild(el("h1", {"data-role": "screen-name", "data-screen": id}, s["画面名"]));
    head.appendChild(el("span", {"class": "meta"}, id + " ・ " + s["種別"]));
    markNodes("screens", id).forEach(function (n) { head.appendChild(n); });
    container.appendChild(head);
    drawBody(id, container);
    var tabs = order.filter(function (k) { return screens[k]["種別"] === DATA.tabKind && screens[k]["親画面"] === id && !drawn[k]; });
    if (tabs.length) {
      var inPath = tabs.filter(function (k) { return path.indexOf(k) >= 0; })[0];
      var chosen = inPath ? inPath : (selectedTab[id] && tabs.indexOf(selectedTab[id]) >= 0 ? selectedTab[id] : tabs[0]);
      selectedTab[id] = chosen;
      var strip = el("div", {"class": "tabs", "role": "tablist"});
      tabs.forEach(function (k) {
        var b = el("button", {"type": "button", "role": "tab", "data-tab": k, "aria-selected": k === chosen ? "true" : "false"}, screens[k]["画面名"]);
        b.addEventListener("click", function () { selectedTab[id] = k; open(k); });
        strip.appendChild(b);
      });
      container.appendChild(strip);
      var panel = el("div", {"role": "tabpanel", "data-tab-panel": chosen});
      drawScreen(chosen, panel, path, drawn);
      container.appendChild(panel);
    }
  }

  function chain(id) {  // 根から id までの画面の並び（dialog・tab の親を遡る）
    var out = [id], seen = {};
    var s = screens[id];
    while (s && DATA.childKinds.indexOf(s["種別"]) >= 0 && screens[s["親画面"]] && !seen[s["画面ID"]]) {
      seen[s["画面ID"]] = true;
      out.unshift(s["親画面"]);
      s = screens[s["親画面"]];
    }
    return out;
  }

  var chooserFrom = null;
  function closeChooser() { chooserBody.textContent = ""; chooserPanel.hidden = true; chooserFrom = null; }
  function dismissChooser() {  // 「閉じる」・Escape——押したきっかけにフォーカスを戻す
    var back = chooserFrom;
    closeChooser();
    if (back && document.contains(back)) back.focus();
  }

  function render(id) {
    closeChooser();  // 画面が移ったら遷移の分岐の欄を閉じる（#1807）
    stage.textContent = "";
    current = id;
    document.getElementById("app").setAttribute("data-current", id);
    stage.setAttribute("data-current-screen", id);  // ダイアログなら、親でなくダイアログの ID（#1807）
    if (appLink) appLink.setAttribute("href", "?" + DATA.appView + "#screen=" + encodeURIComponent(id));
    var path = chain(id);
    var base = path[0];
    // 根の画面と、その中のタブ（入れ子のタブは道筋のものを選ぶ）を描く。dialog は根から順に重ねる
    var holder = el("div", {"data-screen-root": base});
    drawScreen(base, holder, path);
    stage.appendChild(holder);
    var overlaid = {};
    overlaid[base] = true;  // dialog の親が巡っている（検査の違反）とき、根の画面を重ねて描き直さない
    path.slice(1).forEach(function (k) {
      if (screens[k]["種別"] === DATA.tabKind || overlaid[k]) return;
      overlaid[k] = true;
      var overlay = el("div", {"class": "overlay", "data-dialog": k});
      var box = el("div", {"class": "dialog", "role": "dialog"});
      drawScreen(k, box, path);
      overlay.appendChild(box);
      stage.appendChild(overlay);
    });
    if (picker) picker.value = id;
    drawExplain(id);
  }

  function clearExplain() { explain.textContent = ""; }

  function pairList(pairs) {
    var dl = el("dl");
    pairs.forEach(function (p) { dl.appendChild(el("dt", null, p[0])); dl.appendChild(el("dd", null, p[1] || "—")); });
    return dl;
  }

  function drawHistory() {
    var box = el("section", {"data-role": "history"});
    box.appendChild(el("h2", null, "通った遷移"));
    if (!history.length) box.appendChild(el("p", null, "まだ無い"));
    var ol = el("ol");
    history.forEach(function (t) {
      ol.appendChild(el("li", {"data-transition": t["番号"]}, t["番号"] + ": " + nameOf(t["遷移元"]) + " → " + nameOf(t["遷移先"])));
    });
    box.appendChild(ol);
    explain.appendChild(box);
  }

  function drawChanges(id) {  // この画面・その項目・この画面を遷移元にする遷移の差分（消したものを含む）
    var lines = [];
    function add(table, key, what) {
      diffMarks(table, key).forEach(function (m) { lines.push({text: what + ": " + markText(m), status: m.status}); });
    }
    add("screens", id, "画面 " + id);
    (itemsOf[id] || []).forEach(function (it) { add("items", it["番号"], "項目 " + it["番号"] + " " + it["項目名"]); });
    DATA.transitions.forEach(function (t) { if (t["遷移元"] === id) add("transitions", t["番号"], "遷移 " + t["番号"]); });
    DATA.diffs.forEach(function (d) {
      d.removed.forEach(function (r) {
        var own = (r.table === "items" && r.row["画面ID"] === id) || (r.table === "transitions" && r.row["遷移元"] === id);
        if (own) lines.push({text: r.kind + " " + r.key + ": " + d.label + " " + W.removed + (r.reason ? "（理由: " + r.reason + "）" : "")
                                   + (r.basis.length ? "（根拠: " + r.basis.join(DATA.separator) + "）" : ""), status: W.removed});
      });
    });
    if (!lines.length) return;
    explain.appendChild(el("h2", null, "変わったもの"));
    var ul = el("ul", {"data-role": "changes"});
    lines.forEach(function (l) { ul.appendChild(el("li", {"data-diff": l.status}, l.text)); });
    explain.appendChild(ul);
  }

  function questionLine(no, extra) {
    var q = qa[no] || {};
    var li = el("li", {"data-question": no}, no + " " + (q["質問"] || "") + (extra ? "——" + extra : ""));
    if (q["選択肢"]) li.appendChild(el("div", {"class": "options"}, q["選択肢"] + "（推奨: " + (q["推奨"] || "—") + "）"));
    return li;
  }

  function drawQuestions(id) {  // その画面に掛かる未回答の Q&A と、回答はあるが未反映の Q&A（共有の層だけ）
    var numbers = DATA.screenQa[id] || [];
    var unanswered = numbers.filter(function (no) { return DATA.qaClass[no] === W.unanswered; });
    var unreflected = numbers.filter(function (no) { return DATA.qaClass[no] === W.unreflected; });
    if (unanswered.length) {
      explain.appendChild(el("h2", null, "この画面に掛かる未回答の Q&A"));
      var ul = el("ul", {"data-role": "unanswered"});
      unanswered.forEach(function (no) { ul.appendChild(questionLine(no, pendingText(no))); });
      explain.appendChild(ul);
    }
    if (unreflected.length) {
      explain.appendChild(el("h2", {"class": "unreflected"}, "回答はあるが未反映の Q&A（モックはまだ回答を反映していない）"));
      var ur = el("ul", {"data-role": "unreflected"});
      unreflected.forEach(function (no) { ur.appendChild(questionLine(no, "回答: " + ((qa[no] || {})["回答"] || ""))); });
      explain.appendChild(ur);
    }
  }

  function drawRemoved(d, r) {  // 消したものを説明の欄に出す（前の版・基準の時点の行。許可した列だけ）
    clearExplain();
    explain.appendChild(el("h2", null, "消したもの: " + r.kind + " " + r.key));
    var pairs = [["差分", d.label + " " + W.removed], ["理由", r.reason], ["根拠の Q&A", r.basis.join(DATA.separator)]];
    Object.keys(r.row).forEach(function (k) { pairs.push([k, r.row[k]]); });
    var dl = pairList(pairs);
    dl.setAttribute("data-role", "removed-detail");
    explain.appendChild(dl);
    drawHistory();
  }

  function drawExplain(id) {
    clearExplain();
    var s = screens[id];
    if (!s) { drawHistory(); return; }
    explain.appendChild(el("h2", null, "画面"));
    explain.appendChild(pairList([["画面", id + " " + s["画面名"]], ["種別", s["種別"]], ["目的と背景", s["目的と背景"]],
      ["できること", s["できること"]], ["主たる利用者", s["主たる利用者"]], ["ステータス", s["ステータス"]], ["根拠", s["根拠"]]]));
    drawChanges(id);
    drawQuestions(id);
    var list = itemsOf[id] || [];
    if (list.length) {
      explain.appendChild(el("h2", null, "項目"));
      list.forEach(function (it) {
        var pairs = [["項目", it["番号"] + " " + it["項目名"] + "（" + it["種類"] + "）"], ["中身", it["中身"]]];
        if (it["種類"] === K.input) pairs.push(["入力チェック", it["入力チェック"]], ["エラーメッセージ", it["エラーメッセージ"]]);
        pairs.push(["根拠", it["根拠"]]);
        explain.appendChild(pairList(pairs));
      });
    }
    var doc = DATA.documents[id];
    if (doc && DATA.proseSections.length) {
      explain.appendChild(el("h2", null, "仕様書の節（散文）"));
      var ul = el("ul");
      DATA.proseSections.forEach(function (name) {
        var li = el("li");
        li.appendChild(el("a", {"href": doc, "data-role": "prose-link"}, name));
        ul.appendChild(li);
      });
      explain.appendChild(ul);
    }
    drawHistory();
  }

  function open(id) {
    if (location.hash !== "#screen=" + encodeURIComponent(id)) location.hash = "#screen=" + encodeURIComponent(id);
    else { say(""); render(id); }
  }

  function fromHash() {
    closeChooser();
    var found = /^#screen=(.*)$/.exec(location.hash);
    var id = null;
    if (found) {
      try { id = decodeURIComponent(found[1]); } catch (e) { say("画面が表に無い: " + found[1]); return; }
    }
    if (id !== null && !screens[id]) { say("画面が表に無い: " + id); return; }
    say("");
    if (id === null) {
      id = order.filter(function (k) { return screens[k]["種別"] === DATA.entryKind; })[0] || order[0];
      if (!id) { stage.textContent = "画面の表に画面が無い"; drawHistory(); return; }
    }
    render(id);
  }

  if (agendaList) {  // レビュー会の進め方: 今回の会の質問を順に並べ、選ぶとその画面に飛ぶ
    if (!DATA.agenda.length) agendaList.appendChild(el("li", null, "今回の会の質問は無い"));
    DATA.agenda.forEach(function (a) {
      var q = qa[a.No] || {};
      var li = el("li", {"data-agenda": a.No});
      var title = el("button", {"type": "button", "class": "agenda-question", "data-question": a.No}, a.No + " " + (q["質問"] || ""));
      title.addEventListener("click", function () {
        if (a.screens.length) open(a.screens[0]); else say("質問 " + a.No + " は画面に掛からない（画面の表のどこからも指されていない）");
      });
      li.appendChild(title);
      li.appendChild(el("span", {"class": "meta"}, "（" + (DATA.qaClass[a.No] || "") + "）"));
      if (q["選択肢"]) {
        var ul = el("ul", {"class": "options"});
        q["選択肢"].split(W.optionSeparator).forEach(function (o) {
          ul.appendChild(el("li", null, o + (q["推奨"] && o.indexOf(q["推奨"] + ":") === 0 ? "（推奨）" : "")));
        });
        li.appendChild(ul);
      }
      var where = el("div");
      if (!a.screens.length) where.appendChild(el("span", {"class": "meta"}, "画面に掛からない"));
      a.screens.forEach(function (k) {
        var b = el("button", {"type": "button", "class": "goto", "data-goto": k}, "→ " + k + " " + nameOf(k));
        b.addEventListener("click", function () { open(k); });
        where.appendChild(b);
        where.appendChild(document.createTextNode(" "));
      });
      li.appendChild(where);
      agendaList.appendChild(li);
    });
  }
  if (removedList) {  // 消したもの（前の版から・基準の時点から）
    var count = 0;
    DATA.diffs.forEach(function (d) {
      d.removed.forEach(function (r) {
        count += 1;
        var li = el("li");
        var b = el("button", {"type": "button", "class": "removed-entry", "data-removed": r.key, "data-diff-of": d.kind},
                   d.label + ": " + r.kind + " " + r.key + (r.row["画面名"] || r.row["項目名"] ? " " + (r.row["画面名"] || r.row["項目名"]) : ""));
        b.addEventListener("click", function () { drawRemoved(d, r); });
        li.appendChild(b);
        removedList.appendChild(li);
      });
    });
    if (!count) removedList.appendChild(el("li", null, DATA.diffs.length ? "消したものは無い" : "比べる前の版も基準の時点も無い"));
  }
  if (picker) {
    order.forEach(function (k) {
      var marks = diffMarks("screens", k).map(function (m) { return "［" + m.status + "］"; }).join("");
      picker.appendChild(el("option", {"value": k}, marks + k + " " + screens[k]["画面名"]));
    });
    picker.addEventListener("change", function () { open(picker.value); });
  }
  document.getElementById("chooser-close").addEventListener("click", dismissChooser);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !chooserPanel.hidden) dismissChooser(); });
  if (explainToggle) {  // 説明を開く／閉じる（#1807）——説明・何で作ったか・会の進め方・消したものを隠し、画面本体を幅いっぱいに出す
    var syncToggle = function () {
      explainToggle.textContent = document.body.classList.contains("explain-closed") ? "説明を開く" : "説明を閉じる";
    };
    explainToggle.addEventListener("click", function () { document.body.classList.toggle("explain-closed"); syncToggle(); });
    syncToggle();
  }
  window.screenSpecMock = { follow: follow, open: open, history: history };
  window.addEventListener("hashchange", fromHash);
  fromHash();
})();
"""


# デザインシステムで描く（#1614）。汎用の描き方（`APP`）は変えずに、描いた要素に描画キットの部品の印と見た目を移す——
# `APP` を変えないので、名指さない案件のモックは前と同じバイトのまま。`APP` より前に置き、`#stage` に足された要素を描くたびに当てる
DESIGN_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var D = DATA.design;
  var kit = window.""" + KIT_GLOBAL + r""";
  var stage = document.getElementById("stage");
  if (!kit || typeof kit.render !== "function") {  // 描画キットが読み込めない（構文の誤りなど）——黙って汎用に落とさない
    var p = document.createElement("p");
    p.className = "renderer-error";
    p.setAttribute("data-role", "design-error");
    p.textContent = "描画キット（" + D.source + "）を読み込めない——汎用の描き方で描いている";
    document.body.insertBefore(p, document.getElementById("app"));
    return;
  }
  var items = {};
  DATA.items.forEach(function (it) { items[it["番号"]] = it; });
  function probe(name) {  // 描画キットで部品を描いた要素（描く先は文書の外）
    var holder = document.createElement("div");
    try { return kit.render(holder, name, {}); }
    catch (e) {
      var x = document.createElement("div");
      x.className = "ds-part ds-error";
      x.setAttribute("data-ds-error", String(e));
      x.textContent = "描画キットが失敗した: " + name + ": " + e;
      return x;
    }
  }
  function failed(part) { return (" " + part.className + " ").indexOf(" ds-error ") >= 0; }
  function look(from, to) {  // 見た目（インラインの var()）を移す。省略形は cssText でしか移らない
    if (from.style.cssText) to.style.cssText = (to.style.cssText ? to.style.cssText + " " : "") + from.style.cssText;
  }
  function dim(node) {  // 遷移の無いボタン——部品の見た目でも、押せないことが分かるように
    if ((" " + node.className + " ").indexOf(" no-transition ") >= 0) { node.style.opacity = "0.5"; node.style.cursor = "not-allowed"; }
  }
  function drawPart(node, it) {  // 部品のある項目は、その部品の描き方で描く
    var part = probe(it["部品"]);
    if (failed(part)) {  // 表に無い部品・部品の仕様——描画キットの誤りの要素をそのまま見せる
      // 表のセル（一覧の列の見出し）の前に置くと tr の中に余分な要素ができて見出しがずれるので、セルの中の先頭に入れる（#1766）
      if (node.tagName === "TH" || node.tagName === "TD") node.insertBefore(part, node.firstChild);
      else node.parentNode.insertBefore(part, node);
      node.setAttribute("data-ds-drawn", "error");
      return;
    }
    node.className = (node.className ? node.className + " " : "") + "ds-part";
    ["data-ds-component", "data-ds-variation", "data-ds-state", "data-ds-undecided"].forEach(function (a) {
      if (part.hasAttribute(a)) node.setAttribute(a, part.getAttribute(a));
    });
    look(part, node);
    dim(node);
    node.setAttribute("data-ds-drawn", "part");
  }
  function drawTokens(node, it) {  // 部品の無い項目は、形は汎用のまま、その種類を挙げる最初の部品の見た目（トークン）で描く
    var name = D.byKind[it["種類"]];
    var part = name ? probe(name) : null;
    if (!part || failed(part)) { node.setAttribute("data-ds-drawn", "generic"); return; }
    look(part, node);
    dim(node);
    node.setAttribute("data-ds-tokens-of", part.getAttribute("data-ds-component") || name);
    if (part.hasAttribute("data-ds-undecided")) node.setAttribute("data-ds-undecided", part.getAttribute("data-ds-undecided"));
    node.setAttribute("data-ds-drawn", "tokens");
  }
  function draw() {
    var nodes = stage.querySelectorAll("[data-list]:not([data-ds-drawn]), [data-item]:not([data-ds-drawn])");
    for (var i = 0; i < nodes.length; i++) {
      var node = nodes[i];
      if (node.tagName === "TR") { node.setAttribute("data-ds-drawn", "row"); continue; }  // 一覧の行——一覧（data-list）が描く
      var it = items[node.getAttribute("data-list") || node.getAttribute("data-item")];
      if (!it) { node.setAttribute("data-ds-drawn", "unknown"); continue; }
      if (it["部品"]) drawPart(node, it); else drawTokens(node, it);
    }
  }
  new MutationObserver(draw).observe(stage, {childList: true, subtree: true});
})();
"""


# デザインシステムで描くときだけ足す CSS（#1766）——描画キットの `.ds-part { display: inline-block }` は、部品の印を移した表のセル（一覧の列の見出し）を
# 表のセルとして並ばなくし、一覧の包みを縮める。`#stage` を前に付けた詳細度でキットの `.ds-part` に勝つ。包みの規則は th・td に当てない
# （描き方の差し替えがセルに data-list を付けても表のセルのまま——詳細度は包みの規則のほうが高い。#1766 の 2 パス目 CR-1）。名指さない案件には置かない（前と同じバイト）
DESIGN_STYLE = ("#stage th.ds-part, #stage td.ds-part { display: table-cell; }\n"
                "#stage [data-list].ds-part:not(th):not(td) { display: block; }")


# 見本のデータで描く（#1814）。汎用の描き方（`APP`）は変えずに、描いた一覧・画面に見本を当てる——`APP` を変えないので、見本を置かない案件のモックは
# 前と同じバイトのまま。`APP` より前に置き、`#stage` に足された要素を描くたびに当てる（デザインシステムで描く `DESIGN_APP` と同じ形）。
# 見本の行を押すと、行を覚えてから、汎用の描き方が作った例の行の押したときの動き（遷移・条件の分岐・遷移が無い旨）をそのまま起こす
SAMPLE_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var S = DATA.samples;
  var stage = document.getElementById("stage");
  var items = {};
  DATA.items.forEach(function (it) { items[it["番号"]] = it; });
  var chosen = {};      // 一覧ごとに、押して遷移した見本の行 {name, at}——遷移が起きたときだけ決める
  var order = 0;        // 押して遷移した順（画面が複数の一覧の見本を持つなら、最後に押した一覧の行で描く）
  var choice = null;    // 見本の行の押下で開いた分岐の欄 {row, box}（その欄の選びで遷移したらその行に決める）
  var picking = null;   // 分岐の欄の選びを押している間 {row, hash, before, prev}
  function choose(row) { chosen[row.list] = {name: row.name, at: ++order}; }
  function lastChosen(byRow) {  // その画面が行ごとの見本を持つ一覧のうち、最後に押して遷移した一覧と行
    var best = null;
    Object.keys(byRow).forEach(function (list) {
      var c = chosen[list];
      if (c && (!best || c.at > best.at)) best = {list: list, name: c.name, at: c.at};
    });
    return best;
  }
  var chooserBody = document.getElementById("chooser-body");
  function nfc(text) { return String(text || "").normalize("NFC"); }
  function moved(hash, before) { return location.hash !== hash || stage.firstElementChild !== before; }
  document.addEventListener("click", function (e) {  // 捕捉の段——選びの処理より先に、押す前の画面を覚え、行を仮に決める
    var b = e.target && e.target.closest ? e.target.closest("#chooser-body [data-transition]") : null;
    picking = b && choice && choice.box.contains(b) ? {row: choice.row, hash: location.hash, before: stage.firstElementChild, prev: chosen[choice.row.list]} : null;
    // 同じ画面への遷移は選びの処理の中でその場で描き直し、利用者の押下では描き直し（MutationObserver）が浮上の段より先に走るので、
    // 描き直す前に行を決めておく
    if (picking) choose(picking.row);
  }, true);
  document.addEventListener("click", function () {  // 浮上の段——選びの処理の後。遷移しなかった（行き先が表に無い）なら仮に決めた行を戻す
    if (picking && !moved(picking.hash, picking.before)) { if (picking.prev) chosen[picking.row.list] = picking.prev; else delete chosen[picking.row.list]; }
    picking = null;
  });
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") node.className = attrs[k]; else node.setAttribute(k, attrs[k]);
    });
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }
  function note(what) { return el("p", {"class": "sample-note", "data-role": "sample-note", "data-sample-of": what}, S.note); }
  function drawList(wrap) {  // 一覧を見本の列と行で描き直す。同じ名前の一覧の列の見出しはそのまま使う（並び替えの印・遷移）
    var no = wrap.getAttribute("data-list");
    var sample = S.lists[no];
    var table = wrap.querySelector("table.mock-list");
    wrap.setAttribute("data-sample", sample && table ? "list" : "none");
    if (!sample || !table || table.rows.length < 2) return;
    var head = table.rows[0], example = table.rows[1];
    var heads = Array.prototype.slice.call(head.cells);
    var byName = {};
    heads.forEach(function (th) { var it = items[th.getAttribute("data-item")]; if (it && !byName[nfc(it["項目名"])]) byName[nfc(it["項目名"])] = th; });
    var newHead = el("tr"), usedHeads = [];
    sample.columns.forEach(function (c) {
      var th = byName[c] && usedHeads.indexOf(byName[c]) < 0 ? byName[c] : null;
      if (th) usedHeads.push(th); else th = el("th", {"data-sample": "column"}, c);
      newHead.appendChild(th);
    });
    var rest = heads.filter(function (th) { return usedHeads.indexOf(th) < 0 && th.hasAttribute("data-item"); });
    rest.forEach(function (th) { newHead.appendChild(th); });  // 見本に無い一覧の列は後ろに、空のセルで
    var clickable = (" " + example.className + " ").indexOf(" clickable ") >= 0;
    table.textContent = "";
    table.appendChild(newHead);
    sample.rows.forEach(function (row) {
      var name = row[0] || "";
      var tr = el("tr", {"data-sample": "row", "data-sample-name": name});
      if (clickable) tr.className = "clickable";
      if (chosen[no] && chosen[no].name === name) tr.className += (tr.className ? " " : "") + "sample-selected";
      sample.columns.forEach(function (c, i) { tr.appendChild(el("td", null, row[i] || "")); });
      rest.forEach(function () { tr.appendChild(el("td", null, "")); });
      tr.addEventListener("click", function () {
        var before = stage.firstElementChild, hash = location.hash, box = chooserBody.firstChild;
        example.click();  // 例の行の押したときの動き（遷移・分岐の欄。遷移の無い一覧の例の行は何もしない）
        var row = {list: no, name: name};
        // 遷移した（行き先の #screen= を書いた——描き直しは hashchange の後——か、同じ画面をその場で描き直した）ときだけ行を決める
        if (moved(hash, before)) choose(row);
        else if (chooserBody.firstChild && chooserBody.firstChild !== box) choice = {row: row, box: chooserBody.firstChild};  // この押下で開いた欄——選んで遷移したときに決める
      });
      tr.addEventListener("mouseenter", function () { example.dispatchEvent(new Event("mouseenter")); });
      tr.addEventListener("mouseleave", function () { example.dispatchEvent(new Event("mouseleave")); });
      table.appendChild(tr);
    });
    wrap.insertBefore(note("list"), table);
  }
  function drawContent(h1) {  // 画面の見出しごとに、その画面の見本（選んだ行の見本か、画面の見本）を当てる
    var id = h1.getAttribute("data-screen");
    h1.setAttribute("data-sample-drawn", "1");
    var s = S.screens[id];
    if (!s) return;
    var pick = lastChosen(s.byRow);
    var content = (pick && s.byRow[pick.list][pick.name]) || s.base;
    var head = h1.parentNode, container = head.parentNode;
    if (pick) h1.appendChild(el("span", {"class": "sample-selected-name", "data-role": "sample-selected"}, "（" + pick.name + "）"));
    if (!content) return;
    var box = el("div", {"data-sample": "content", "data-sample-screen": id});
    box.appendChild(note(content.kind));
    if (content.kind === "table") {
      var table = el("table", {"class": "mock-list sample-table"});
      var tr = el("tr");
      content.columns.forEach(function (c) { tr.appendChild(el("th", null, c)); });
      table.appendChild(tr);
      content.rows.forEach(function (row) {
        var r = el("tr", {"data-sample": "row"});
        content.columns.forEach(function (c, i) { r.appendChild(el("td", null, row[i] || "")); });
        table.appendChild(r);
      });
      box.appendChild(table);
    } else {
      Object.keys(content.values).forEach(function (no) {
        var node = Array.prototype.filter.call(container.querySelectorAll("[data-item]"), function (n) { return n.getAttribute("data-item") === no; })[0];
        if (!node) return;
        if (node.tagName === "INPUT") { if (node.value === ((items[no] || {})["例"] || "")) node.value = content.values[no]; }
        else node.textContent = content.values[no];
        node.setAttribute("data-sample", "value");
      });
    }
    container.insertBefore(box, head.nextSibling);
  }
  function draw() {
    var lists = stage.querySelectorAll("[data-list]:not([data-sample])");
    for (var i = 0; i < lists.length; i++) drawList(lists[i]);
    var heads = stage.querySelectorAll('[data-role="screen-name"]:not([data-sample-drawn])');
    for (var j = 0; j < heads.length; j++) drawContent(heads[j]);
  }
  new MutationObserver(draw).observe(stage, {childList: true, subtree: true});
})();
"""

# 見本で描いたときだけ足す CSS（#1814）。`?view=app` では見本の注記を、ほかの注記と同じく隠す
SAMPLE_STYLE = (".sample-note { display: inline-block; font-size: 11px; padding: 0 6px; margin: 4px 0; border-radius: 4px; "
                "background: #fff3cd; color: #6b4e00; border: 1px dashed #e0c060; }\n"
                "table.mock-list tr.sample-selected { background: #eef3fb; }\n"
                ".sample-selected-name { font-weight: normal; margin-left: 4px; }\n"
                "html.view-app .sample-note { display: none; }")


# 失敗の分岐（#1815）。汎用の描き方（`APP`）は変えずに、失敗を持つボタンの押下を文書の捕捉の段で受け、`#stage` の外の分岐の欄に表の遷移と失敗を並べる——
# `APP` を変えないので、失敗を持たない案件のモックは前と同じバイトのまま。`APP` より前に置く（「閉じる」・Escape の受け手を汎用の描き方より先に付ける）。
# 失敗を選ぶと画面を描き直さずに、押したボタンの直後にエラーを出す
FAILURE_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var F = DATA.failures;
  var screens = {}, items = {}, byTrigger = {};
  DATA.screens.forEach(function (s) { screens[s["画面ID"]] = s; });
  DATA.items.forEach(function (it) { items[it["番号"]] = it; });
  DATA.transitions.forEach(function (t) { (byTrigger[t["きっかけ"]] = byTrigger[t["きっかけ"]] || []).push(t); });
  var stage = document.getElementById("stage");
  var panel = document.getElementById("chooser-panel");
  var body = document.getElementById("chooser-body");
  var closer = document.getElementById("chooser-close");
  var mine = null;  // この描き方が開いた欄 {box, from}——汎用の描き方が中身を入れ替えた・閉じたら、もう出ていない
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { if (k === "class") node.className = attrs[k]; else node.setAttribute(k, attrs[k]); });
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function nameOf(id) { return screens[id] ? screens[id]["画面名"] : id; }
  function showing() { return mine && !panel.hidden && body.contains(mine.box) ? mine : null; }
  function close(back) {
    var m = showing();
    mine = null;
    body.textContent = "";
    panel.hidden = true;
    if (back && m && document.contains(m.from)) m.from.focus();
  }
  function fail(no, node) {  // 画面は移らない——描き直さずに、押したボタンの直後にエラーを出す（画面の中に 1 つ）
    close(false);
    document.getElementById("message").textContent = "";  // 前の操作の知らせ（「遷移が表に無い」など）を残さない
    var old = stage.querySelectorAll("[data-role=\"failure\"]");
    for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);
    var f = F.items[no];
    var box = el("div", {"class": "mock-error", "role": "alert", "data-role": "failure", "data-failure": no}, f.message);
    if (f.undecided) box.setAttribute("data-undecided", "");
    if (document.contains(node)) { node.parentNode.insertBefore(box, node.nextSibling); node.focus(); }
  }
  document.addEventListener("click", function (e) {  // 捕捉の段——汎用の描き方のボタンの押下より先に受ける
    var node = e.target && e.target.closest ? e.target.closest("#stage [data-role=\"button\"][data-item]") : null;
    var no = node ? node.getAttribute("data-item") : null;
    if (!no || !F.items[no]) return;
    e.preventDefault();
    e.stopPropagation();
    if (showing()) close(false);  // 前の失敗の欄——フォーカスを前のボタンに戻さない
    if (!panel.hidden) {  // 汎用の描き方の欄——その「閉じる」で、フォーカスを戻す先ごと閉じる（前のきっかけにフォーカスが戻り、説明の欄がそのきっかけの遷移になる）
      closer.click();
      node.dispatchEvent(new Event("mouseleave"));  // 説明の欄を、押したボタンのものに描き直す（汎用の描き方の受け手）
      node.dispatchEvent(new Event("focus"));
    }
    var box = el("div", {"class": "chooser", "data-role": "chooser"});
    box.appendChild(el("div", null, items[no]["項目名"] + F.heading));
    (byTrigger[no] || []).forEach(function (t) {
      var b = el("button", {"type": "button", "data-transition": t["番号"]},
        t["番号"] + ": " + (t["条件"] || "条件なし") + " → " + nameOf(t["遷移先"]));
      b.addEventListener("click", function () { if (!window.screenSpecMock.follow(t["番号"])) close(false); });  // 行き先が表に無ければ描き直さないので、ここで閉じる
      box.appendChild(b);
    });
    var b = el("button", {"type": "button", "data-failure": no}, F.prefix + F.items[no].message);
    b.addEventListener("click", function () { fail(no, node); });
    box.appendChild(b);
    body.textContent = "";
    body.appendChild(box);
    panel.hidden = false;
    mine = {box: box, from: node};
    box.querySelector("button").focus();
  }, true);
  closer.addEventListener("click", function () { if (showing()) close(true); });
  function enable() {  // 遷移の無いボタンも、失敗を持てば押せる——灰色のまま、支援技術に押せないと読ませない
    var nodes = stage.querySelectorAll("[data-role=\"button\"][data-item][aria-disabled=\"true\"]");
    for (var i = 0; i < nodes.length; i++) {
      if (!F.items[nodes[i].getAttribute("data-item")]) continue;
      nodes[i].setAttribute("aria-disabled", "false");
      nodes[i].style.cursor = "pointer";  // 灰色の CSS・描画キットの dim() の not-allowed に勝つ（インライン）
    }
  }
  new MutationObserver(enable).observe(stage, {childList: true, subtree: true});
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && showing()) close(true); });
})();
"""

# 失敗の分岐を持つ案件だけ足す CSS（#1815）。出し方が未定（文に未決定の印）なら破線で囲む
FAILURE_STYLE = ("#stage .mock-error { margin: 4px 0; padding: 4px 8px; border: 1px solid #d08080; border-radius: 4px; "
                 "background: #fdecea; color: #8a1c1c; }\n"
                 "#stage .mock-error[data-undecided] { border-style: dashed; }")


# 推奨の印の位置（#2072）。汎用の描き方（`APP`）は推奨の選択肢の末尾に印（`AGENDA_MARK`）を付けて描く。下位の選択肢を持つ推奨の選択肢だけ、
# 生成器が spec-loop の `marked_option` で決めた文（印を親の文の直後・下位の括弧の前に置いた文）に置き換える——見分け方を JS に写さない。
# `APP` を変えないので、置き換える選択肢の無い案件のモックは前と同じバイトのまま。描き方の最後（外枠の描き方の後ろ）に置く——`APP` が読み込みのときに 1 度だけ描いた
# レビュー会の進め方の一覧（`#stage` の外。ほかの描き方は触らない）に当てる
AGENDA_MARK = "（推奨）"
AGENDA_MARK_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var M = DATA.agendaMarks;
  Object.keys(M).forEach(function (no) {
    Array.prototype.forEach.call(document.querySelectorAll("#agenda-list > li"), function (li) {
      if (li.getAttribute("data-agenda") !== no) return;
      Array.prototype.forEach.call(li.querySelectorAll("ul.options > li"), function (o) {
        Object.keys(M[no]).forEach(function (option) {
          if (o.textContent === option + """ + '"' + AGENDA_MARK + '"' + r""") o.textContent = M[no][option];
        });
      });
    });
  });
})();
"""


# 入力の形（#1811）。汎用の描き方（`APP`）は変えずに、`APP` が描いた入力欄（`input[type=text][data-item]`）を隠し、同じ行に選択肢のラジオボタンの組か
# 選択（`<select>`）を置く——`APP` を変えないので、入力の形を持たない案件のモックは前と同じバイトのまま。最初の選びは入力欄の値（モックの中で覚えた値か `例`。
# 見本の値を当てていればその値）。選ぶと入力欄の値を選んだ値にして `input` の出来事を送る（`APP` がモックの中の値として覚える）。
# `APP` の後ろ・外枠の描き方の前に置く——見本・描画キットの描き方（先に作った MutationObserver）が描き終えた入力欄に当て、外枠はその後に行ごと動かす
INPUT_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var P = DATA.inputs;
  var stage = document.getElementById("stage");
  var serial = 0;
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { if (k === "class") node.className = attrs[k]; else node.setAttribute(k, attrs[k]); });
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function nameOf(input) {  // 項目名（同じ行の見出し）——ラジオボタンの組と選択の読み上げの名前
    var row = input.closest(".field");
    var label = row ? row.querySelector("[data-role=\"item-name\"]") : null;
    return label ? label.textContent : "";
  }
  function choose(input, value) {  // 選んだ値を入力の値にする——汎用の描き方の入力欄の受け手がモックの中の値として覚える
    input.value = value;
    input.dispatchEvent(new Event("input", {bubbles: true}));
  }
  function radios(input, no, p) {
    var group = el("span", {"class": "mock-choices", "role": "radiogroup", "data-role": "choices", "data-choices-for": no,
                            "data-input-form": p.form, "aria-label": nameOf(input)});
    var name = "screen-spec-choice-" + no + "-" + (++serial);  // 描き直すたびに別の名前（前の画面の組と混ざらない）
    p.choices.forEach(function (c) {
      var label = el("label", {"class": "mock-choice"});
      var r = el("input", {"type": "radio", "name": name, "value": c, "data-choice-for": no});
      r.checked = input.value === c;
      r.addEventListener("change", function () { if (r.checked) choose(input, c); });
      label.appendChild(r);
      label.appendChild(document.createTextNode(c));
      group.appendChild(label);
    });
    return group;
  }
  function select(input, no, p) {
    var s = el("select", {"class": "mock-choices", "data-role": "choices", "data-choices-for": no, "data-input-form": p.form, "aria-label": nameOf(input)});
    var known = p.choices.indexOf(input.value) >= 0;
    if (!known) s.appendChild(el("option", {"value": "", "data-placeholder": ""}, P.placeholder));  // 最初の値が選択肢に無い——選んでいない
    p.choices.forEach(function (c) { s.appendChild(el("option", {"value": c}, c)); });
    s.value = known ? input.value : "";
    s.addEventListener("change", function () { choose(input, p.choices.indexOf(s.value) >= 0 ? s.value : ""); });  // 「（選ぶ）」を選び直したら入力の値を空にする
    return s;
  }
  function draw() {
    // 入力欄が外された（外枠のまとめの押す項目など）か、別の場所へ移された選ぶ形は外す——外枠の描き方は変えない（外枠を描く案件のモックは前と同じバイトのまま）
    var held = stage.querySelectorAll("[data-choices-for]");
    for (var j = 0; j < held.length; j++) {
      if (!held[j].screenSpecInput || held[j].screenSpecInput.parentNode !== held[j].parentNode) held[j].parentNode.removeChild(held[j]);
    }
    var nodes = stage.querySelectorAll("input[type=\"text\"][data-item]:not([data-input-form])");
    for (var i = 0; i < nodes.length; i++) {
      var input = nodes[i], no = input.getAttribute("data-item"), p = P.items[no];
      if (!p || !input.parentNode) continue;
      input.setAttribute("data-input-form", p.form);
      input.hidden = true;
      input.style.display = "none";  // 描画キットの見た目（インラインの display）に勝つ
      var shape = p.form === P.radio ? radios(input, no, p) : select(input, no, p);
      shape.screenSpecInput = input;  // 対の入力欄——入力欄が外されたら選ぶ形も外す
      input.parentNode.insertBefore(shape, input.nextSibling);
    }
  }
  new MutationObserver(draw).observe(stage, {childList: true, subtree: true});
  // 置いた時点の画面——前の <script> の後のマイクロタスクの区切りで、先に作った MutationObserver（見本・描画キット）は当て終えている
  draw();  // 置いた時点の画面
})();
"""

# 入力の形を持つ案件だけ足す CSS（#1811）
INPUT_STYLE = ("#stage .mock-choices { display: inline-flex; flex-wrap: wrap; gap: 4px 12px; align-items: center; }\n"
               "#stage .mock-choice { display: inline-flex; gap: 4px; align-items: center; }")


# 押すと出すまとまり（#1812）。汎用の描き方（`APP`）は変えずに、遷移元と遷移先が同じ遷移の `出すまとまり` の列が名指すまとまり（`fieldset[data-group]`）を、
# そのボタンを押すまで隠す。押した（`APP` の通った遷移 `history` に入った）まとまりは、同じ画面に留まる描き直しの間は出したまま、ほかの画面に移ると（戻っても）また隠す。
# まとまりの画面は、いちばん近いタブ（`data-tab-panel`）・ダイアログ（`data-dialog`）・根の画面（`data-screen-root`）で決める。
# `APP`・入力の形の後ろ・外枠の描き方の前に置き、置いた時点の画面と、`#stage` に足された要素を描くたびに当てる——`APP` を変えないので、持たない案件のモックは前と同じバイトのまま
REVEAL_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var V = DATA.reveals;
  var stage = document.getElementById("stage");
  var mock = window.screenSpecMock || {history: []};
  var seen = 0, last = null, shown = {};  // 読んだ通った遷移の数・出したまとまりの画面・出したまとまり（画面 + "\n" + まとまり）
  function own(map, key) { return !!map && Object.prototype.hasOwnProperty.call(map, key); }
  function sync() {
    var history = mock.history || [];
    for (; seen < history.length; seen++) {  // 通った遷移を順に——ほかの画面に移ったら出したまとまりを忘れる
      var t = history[seen];
      if (t["遷移先"] !== last) { shown = {}; last = t["遷移先"]; }
      if (t["遷移元"] === t["遷移先"] && own(V.transitions, t["番号"])) {
        V.transitions[t["番号"]].forEach(function (g) { shown[last + "\n" + g] = true; });
      }
    }
    var now = stage.getAttribute("data-current-screen");
    if (now !== last) { shown = {}; last = now; }  // 遷移を通らずに移った（画面の選び・タブ・#screen=）
    var boxes = stage.querySelectorAll("fieldset[data-group]");
    for (var i = 0; i < boxes.length; i++) {
      var box = boxes[i];
      var owner = box.closest("[data-tab-panel], [data-dialog], [data-screen-root]");
      if (!owner) continue;
      var id = owner.getAttribute("data-tab-panel") || owner.getAttribute("data-dialog") || owner.getAttribute("data-screen-root");
      var group = box.getAttribute("data-group");
      if (!own(V.screens, id) || V.screens[id].indexOf(group) < 0) continue;
      var open = !!shown[id + "\n" + group];
      if (box.getAttribute("data-reveal") === (open ? "shown" : "hidden")) continue;
      box.setAttribute("data-reveal", open ? "shown" : "hidden");
      box.hidden = !open;
      box.style.display = open ? "" : "none";  // 汎用の見た目・描画キットの見た目（display）に勝つ
    }
  }
  new MutationObserver(sync).observe(stage, {childList: true, subtree: true, attributes: true, attributeFilter: ["data-current-screen"]});
  sync();  // 置いた時点の画面
})();
"""


# 外枠（#1810）。汎用の描き方（`APP`）は変えずに、根の画面を描くたびに、外枠のまとまりの項目を左の外枠（サイドメニュー）に並べ替え、主ボタン・中央のカード・
# 製品の画面の注記を当てる——`APP` を変えないので、設定を置かない案件のモックは前と同じバイトのまま。`APP` と見本・失敗・描画キットの描き方の後ろに置き（それらが描き終えた画面を並べ替える——見本の中身の箱も外枠の右に入る）、置いた時点の画面と、`#stage` に足された要素を描くたびに当てる
# 見ている利用者（#1813）——埋め込んだ表の後ろ、ほかのどの描き方よりも前に置く。`?viewer=<ロール>` で開いたら、そのロールに隠す項目と遷移を
# 埋め込んだ JSON から外して書き戻す（後ろの描き方は全部、書き戻した表を読む）。選び直すと問い合わせを変えて開き直す
VIEWER_APP = r"""
(function () {
  var holder = document.getElementById("screen-spec-data");
  var DATA = JSON.parse(holder.textContent);
  var V = DATA.viewers;
  var role = new URLSearchParams(location.search).get(V.param);
  if (V.roles.indexOf(role) < 0) role = null;  // 一覧に無い値は選ばないのと同じ
  var picker = document.getElementById("viewer-picker");
  if (picker) {
    [""].concat(V.roles).forEach(function (r) {
      var option = document.createElement("option");
      option.value = r;
      option.textContent = r || V.none;
      picker.appendChild(option);
    });
    picker.value = role || "";
    picker.addEventListener("change", function () {
      var params = new URLSearchParams(location.search);
      if (picker.value) params.set(V.param, picker.value); else params.delete(V.param);
      var query = params.toString();
      location.href = location.pathname + (query ? "?" + query : "") + location.hash;
    });
  }
  if (!role) return;
  document.documentElement.setAttribute("data-viewer", role);
  var gone = function (list) { var out = {}; (list || []).forEach(function (no) { out[no] = true; }); return out; };
  var items = gone(V.items[role]), transitions = gone(V.transitions[role]);
  DATA.items = DATA.items.filter(function (row) { return !items[row["番号"]]; });
  DATA.transitions = DATA.transitions.filter(function (row) { return !transitions[row["番号"]]; });
  var menu = (V.menu || {})[role];
  if (menu && DATA.frame && DATA.frame.menu) {
    DATA.frame.menu = DATA.frame.menu.map(function (entry) {
      var drop = menu[entry.group] || [];
      return { group: entry.group, names: entry.names.filter(function (name) { return drop.indexOf(name) < 0; }) };
    });
  }
  DATA.appView = DATA.appView + "&" + encodeURIComponent(V.param) + "=" + encodeURIComponent(role);  // 画面だけで開いても同じ利用者で見る
  holder.textContent = JSON.stringify(DATA);
})();
"""

# 見ている利用者で隠す見本の一覧の列（#1847）。外す見本の列がある案件だけ、見ている利用者の描き方の直後に別の <script> で置く
# （ほかの案件は前と同じバイト）。1 列目（行の名前）が隠れる一覧は、行ごとの見本を使わない——押した行の名前が隠した値になる
VIEWER_SAMPLE_APP = r"""
(function () {
  var holder = document.getElementById("screen-spec-data");
  var DATA = JSON.parse(holder.textContent);
  var role = document.documentElement.getAttribute("data-viewer");
  var drop = role ? (DATA.viewers.samples || {})[role] : null;
  if (!drop || !DATA.samples) return;
  Object.keys(drop).forEach(function (no) {
    var sample = DATA.samples.lists[no];
    if (!sample) return;
    var keep = [];
    sample.columns.forEach(function (c, i) { if (drop[no].indexOf(c) < 0) keep.push(i); });
    if (keep[0] !== 0) Object.keys(DATA.samples.screens).forEach(function (id) { delete DATA.samples.screens[id].byRow[no]; });
    DATA.samples.lists[no] = {columns: keep.map(function (i) { return sample.columns[i]; }),
                              rows: sample.rows.map(function (row) { return keep.map(function (i) { return row[i]; }); })};
  });
  holder.textContent = JSON.stringify(DATA);  // 後ろの見本の描き方（SAMPLE_APP）が読む
})();
"""

FRAME_APP = r"""
(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("screen-spec-data").textContent);
  var R = DATA.frame;
  var stage = document.getElementById("stage");
  var items = {}, byTrigger = {};
  DATA.items.forEach(function (it) { items[it["番号"]] = it; });
  DATA.transitions.forEach(function (t) { (byTrigger[t["きっかけ"]] = byTrigger[t["きっかけ"]] || []).push(t); });
  var shows = {}, pressed = {};  // まとめた組: 見せる項目名 → 押す項目名・押す項目名 → 見せる項目名
  (R.merge || []).forEach(function (p) { shows[p[0]] = p[1]; pressed[p[1]] = p[0]; });
  function has(list, value) { return !!list && list.indexOf(value) >= 0; }
  function own(map, key) { return !!map && Object.prototype.hasOwnProperty.call(map, key); }
  function trim(value) { return (value || "").trim(); }
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { if (k === "class") node.className = attrs[k]; else node.setAttribute(k, attrs[k]); });
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function find(screen, group, name) {  // その画面の、そのまとまりのその名前の項目（表の順で最初の 1 つ）
    for (var i = 0; i < DATA.items.length; i++) {
      var it = DATA.items[i];
      if (trim(it["画面ID"]) === screen && trim(it["まとまり"]) === group && trim(it["項目名"]) === name) return it;
    }
    return null;
  }
  function nodeOf(holder, no) {  // 項目を描いた要素——入力・表示は行ごと、一覧は包みごと
    var node = holder.querySelector("[data-list=\"" + CSS.escape(no) + "\"], [data-item=\"" + CSS.escape(no) + "\"]");
    if (!node) return null;
    var row = node.closest("[data-field]");
    return row && holder.contains(row) ? row : node;
  }
  function clickable(node, no) {
    return node.getAttribute("data-item") === no ? node : (node.querySelector("[data-item=\"" + CSS.escape(no) + "\"]") || node);
  }
  function move(slot, holder, no) {  // 項目と、その印・注記を枠に移す
    var node = nodeOf(holder, no);
    if (!node) return null;
    slot.appendChild(node);
    var notes = holder.querySelector("[data-notes=\"" + CSS.escape(no) + "\"]");
    if (notes) slot.appendChild(notes);
    return node;
  }
  function select(node, no, targets) {  // 項目を きっかけ にする遷移の 遷移先 が、いまの画面（と対応で決めた画面）なら選択中
    var hit = (byTrigger[no] || []).some(function (t) { return has(targets, t["遷移先"]); });
    if (!hit) return;
    var target = node.querySelector("[data-trigger=\"" + CSS.escape(no) + "\"]") || clickable(node, no);   // 入力の項目は隣の遷移の印
    target.classList.add("frame-selected");
    target.setAttribute("aria-current", "page");
  }
  function frame(holder, root, current) {
    var targets = [current, root];
    [current, root].forEach(function (k) { if (own(R.selected, k)) targets.push(R.selected[k]); });
    var side = el("nav", {"class": "frame-side", "data-frame-side": "", "aria-label": R.sideLabel});
    var bottom = el("div", {"class": "frame-bottom"});
    R.menu.forEach(function (g) {
      var box = el("div", {"class": "frame-group", "data-frame-group": g.group});
      g.names.forEach(function (name) {
        if (own(pressed, name) && has(g.names, pressed[name])) return;  // まとめた組の押す項目は、見せる項目の枠に描く
        var slot = el("div", {"class": "frame-slot", "data-frame-slot": name});
        var it = find(root, g.group, name);
        var other = own(shows, name) && has(g.names, shows[name]) ? find(root, g.group, shows[name]) : null;
        var drawn = null;
        if (other) {
          drawn = move(slot, holder, other["番号"]);
          if (drawn && it) {  // 押す項目を、見せる項目の値に ▾ を付けたラベルで描く（押すと押す項目の遷移へ）。片方しか無い画面は在るほうをそのまま
            var trig = drawn.querySelector("[data-trigger=\"" + CSS.escape(other["番号"]) + "\"]");   // 入力の項目は隣の印で遷移する
            var target = trig || clickable(drawn, other["番号"]);
          }
          if (drawn && it && target.tagName === "INPUT") {  // 遷移の印の無い入力は 1 つの部品にできない——まとめずに 2 項目をそのまま描く
            var both = nodeOf(holder, it["番号"]);
            if (both) slot.insertBefore(both, drawn);
          } else if (drawn && it) {
            if (trig) Array.prototype.slice.call(drawn.querySelectorAll("input[data-item=\"" + CSS.escape(other["番号"]) + "\"]")).forEach(function (n) { n.parentNode.removeChild(n); });
            var shown = nodeOf(holder, it["番号"]);
            var value = shown ? clickable(shown, it["番号"]) : null;   // 見本の値を当てた後なら、その値をラベルにする
            target.textContent = (value && value.hasAttribute("data-sample") ? (value.tagName === "INPUT" ? value.value : value.textContent)
                                  : (it["例"] || it["中身"] || it["項目名"])) + R.mergedMark;
            target.setAttribute("data-frame-merged", it["番号"]);
            target.setAttribute("title", other["項目名"]);
            if (shown) shown.parentNode.removeChild(shown);
            var notes = holder.querySelector("[data-notes=\"" + CSS.escape(it["番号"]) + "\"]");
            if (notes) slot.appendChild(notes);
          }
          if (drawn) select(drawn, other["番号"], targets);
        }
        if (!drawn && it) {
          drawn = move(slot, holder, it["番号"]);
          if (drawn) select(drawn, it["番号"], targets);
        }
        if (!drawn) {  // 欠けた項目——位置を保つ印（ほかの項目の位置を動かさない）
          slot.setAttribute("data-frame-missing", "");
          slot.appendChild(el("span", {"class": "frame-missing", "title": R.missingNote}, name));
        }
        (has(R.bottom, name) ? bottom : box).appendChild(slot);
      });
      if (box.firstChild) side.appendChild(box);
    });
    if (bottom.firstChild) side.appendChild(bottom);
    var groups = R.menu.map(function (g) { return g.group; });
    Array.prototype.slice.call(holder.querySelectorAll(":scope > fieldset[data-group]")).forEach(function (f) {
      if (has(groups, f.getAttribute("data-group")) && !f.querySelector(":scope > :not(legend)")) f.parentNode.removeChild(f);
    });
    var head = holder.querySelector(":scope > .screen-head");
    var layout = el("div", {"class": "frame-layout"});
    var main = el("div", {"class": "frame-main"});
    Array.prototype.slice.call(holder.childNodes).forEach(function (n) { if (n !== head) main.appendChild(n); });
    layout.appendChild(side);
    layout.appendChild(main);
    holder.appendChild(layout);
    holder.classList.add("frame-on");
  }
  function card(holder) {  // 外枠を描かずに、見出しの下を中央のカードに
    var head = holder.querySelector(":scope > .screen-head");
    var box = el("div", {"class": "frame-card", "data-frame-card": ""});
    Array.prototype.slice.call(holder.childNodes).forEach(function (n) { if (n !== head) box.appendChild(n); });
    holder.appendChild(box);
  }
  function decorate() {  // 製品の画面の注記（見出しの横）と主ボタン——ダイアログ・タブの画面にも当てる
    var heads = stage.querySelectorAll("h1[data-role=\"screen-name\"][data-screen]");
    for (var i = 0; i < heads.length; i++) {
      var id = heads[i].getAttribute("data-screen");
      var next = heads[i].nextElementSibling;
      var inner = heads[i].closest(".frame-main, .frame-card");   // タブの画面の見出しは中身の中——注記は根の画面の見出しの末尾に出す
      var top = inner ? inner.closest("[data-screen-root]").querySelector(":scope > .screen-head") : null;
      if (!own(R.product, id)) continue;
      if (top) {
        if (!top.querySelector("[data-product-note=\"" + CSS.escape(id) + "\"]")) top.appendChild(el("span", {"class": "product-note", "data-product-note": id}, R.productNote + R.product[id]));
      } else if (!(next && next.hasAttribute("data-product-note"))) {
        heads[i].parentNode.insertBefore(el("span", {"class": "product-note", "data-product-note": id}, R.productNote + R.product[id]), next);
      }
    }
    if (!R.primary) return;
    var buttons = stage.querySelectorAll("[data-role=\"button\"][data-item]");
    for (var j = 0; j < buttons.length; j++) {
      var it = items[buttons[j].getAttribute("data-item")];
      if (it && has(R.primary, trim(it["項目名"]))) buttons[j].classList.add("frame-primary");
    }
  }
  function draw() {
    var holder = stage.querySelector(":scope > [data-screen-root]");
    if (holder && !holder.hasAttribute("data-frame-done")) {
      holder.setAttribute("data-frame-done", "");
      var root = holder.getAttribute("data-screen-root");
      if (has(R.card, root)) card(holder);
      else if (R.menu) frame(holder, root, stage.getAttribute("data-current-screen"));
    }
    decorate();   // 並べ替えの後——タブの見出しが中身に入った後で注記の置き場所を決める
  }
  // 汎用の描き方の後ろに置く——見本・失敗・描画キットの描き方（先に作った MutationObserver）が先に走り、外枠はその後の画面を並べ替える
  new MutationObserver(draw).observe(stage, {childList: true, subtree: true});
  draw();
})();
"""

# 外枠の設定を置いた案件だけ足す CSS（#1810）。外枠を描く画面は見出しの高さを揃える（外枠の位置をどの画面でも同じにする）。
# 主ボタンの塗りは、遷移の無いボタンと描画キットで描いた部品（`.ds-part`）には当てない。選択中かつ主ボタンの規則は主ボタンの規則と詳細度が同じなので、
# 主ボタンの規則の後ろに置く——選択中は主ボタンの塗りより強い（#1831）。文字色もほかの選択中の項目と同じ `var(--accent)` にする（選択中の見た目で描く）
FRAME_STYLE = ("#stage .frame-on > .screen-head { flex-wrap: nowrap; white-space: nowrap; height: 40px; overflow-x: auto; overflow-y: hidden; }\n"
               "#stage .frame-layout { display: grid; grid-template-columns: 200px minmax(0, 1fr); gap: 16px; }\n"
               "#stage .frame-side { display: flex; flex-direction: column; gap: 4px; min-height: 320px; padding: 8px; background: #f0f2f5; border-radius: 4px; }\n"
               "#stage .frame-group, #stage .frame-bottom { display: flex; flex-direction: column; gap: 2px; }\n"
               "#stage .frame-bottom { margin-top: auto; padding-top: 8px; border-top: 1px solid var(--line); }\n"
               "#stage .frame-slot > button.mock-button { display: block; width: 100%; margin: 0; text-align: left; }\n"
               "#stage .frame-slot > .field { grid-template-columns: 1fr; margin: 0; }\n"
               "#stage .frame-slot > .field > .label { display: none; }\n"
               "#stage .frame-selected { background: #dde8f8 !important; border-color: var(--accent) !important; font-weight: bold; }\n"
               "#stage .frame-missing { display: block; padding: 2px 8px; border: 1px dashed var(--off); border-radius: 4px; color: var(--off); font-size: 12px; }\n"
               "#stage .frame-card { max-width: 420px; margin: 24px auto; padding: 16px 24px; background: #fff; border: 1px solid var(--line); "
               "border-radius: 8px; box-shadow: 0 2px 12px rgba(0,0,0,.12); }\n"
               "#stage button.mock-button.frame-primary:not(.no-transition):not(.ds-part) { background: var(--accent) !important; color: #fff !important; }\n"
               "#stage .frame-slot button.mock-button.frame-selected.frame-primary { background: #dde8f8 !important; color: var(--accent) !important; }\n"
               "#stage .product-note { font-size: 11px; padding: 0 6px; border-radius: 4px; background: #f3eefb; color: #4a2d7a; border: 1px solid #b9a3dc; }\n"
               "html.view-app #stage .product-note { display: none; }\n"
               "@media (max-width: 700px) { #stage .frame-layout { grid-template-columns: 1fr; } }")


def render_html(number: int, data: dict, renderers: dict[str, str], kit: Kit | None = None,
                closed: bool = False) -> str:
    provenance = data["provenance"]
    metas = [("version", provenance["版"]), ("tables", provenance["表の出どころ"]),
             ("generator", provenance["生成器"]), ("renderers", provenance["描き方のファイル"])]
    if kit:  # デザインシステムで描いた（#1614）。名指さない案件は前と同じバイト
        metas.append(("design-system", provenance["デザインシステム"]))
    samples = "samples" in data  # 見本のデータを置いた案件（#1814）。置かない案件は前と同じバイト
    if samples:
        metas.append(("samples", provenance["見本のデータ"]))
    csp = f'\n<meta http-equiv="Content-Security-Policy" content="{html.escape(KIT_CSP, quote=True)}">' if kit else ""
    meta = "\n".join(f'<meta name="screen-spec-{key}" content="{html.escape(value, quote=True)}">' for key, value in metas)
    note = APPEARANCE_FROM_NOTE.format(kit.source) if kit else APPEARANCE_NOTE
    kit_style = f'\n<style id="design-system-kit">{style_safe(kit.css)}</style>' if kit else ""
    if kit:  # 表のセルと一覧の包みを、描画キットの .ds-part の表示に依らず表のセル・ブロックのまま（#1766）
        kit_style += f'\n<style id="design-system-cells">{DESIGN_STYLE}</style>'
    kit_script = (f"<script>\n{script_safe(kit.js)}\n</script>\n<script>{DESIGN_APP}</script>\n" if kit else "")
    sample_style = f'\n<style id="screen-spec-samples">{SAMPLE_STYLE}</style>' if samples else ""
    sample_script = f"<script>{SAMPLE_APP}</script>\n" if samples else ""
    failures = "failures" in data  # 失敗の分岐を持つ案件（#1815）。持たない案件は前と同じバイト
    failure_style = f'\n<style id="screen-spec-failures">{FAILURE_STYLE}</style>' if failures else ""
    failure_script = f"<script>{FAILURE_APP}</script>\n" if failures else ""
    picked = "inputs" in data  # 入力の形を持つ案件（#1811）。持たない案件は前と同じバイト
    input_style = f'\n<style id="screen-spec-inputs">{INPUT_STYLE}</style>' if picked else ""
    input_script = f"<script>{INPUT_APP}</script>\n" if picked else ""
    revealed = "reveals" in data  # 押すと出すまとまりを持つ案件（#1812）。持たない案件は前と同じバイト
    reveal_script = f"<script>{REVEAL_APP}</script>\n" if revealed else ""
    marked = "agendaMarks" in data  # 推奨の印を下位の括弧の前に置く選択肢がある案件（#2072）。ほかの案件は前と同じバイト
    mark_script = f"<script>{AGENDA_MARK_APP}</script>\n" if marked else ""
    viewed = "viewers" in data  # 見ている利用者で隠すものがある案件（#1813）。ほかの案件は前と同じバイト
    viewer_script = f"<script>{VIEWER_APP}</script>\n" if viewed else ""
    if viewed and "samples" in data["viewers"]:  # 見ている利用者で外す見本の列がある案件（#1847）。ほかの案件は前と同じバイト
        viewer_script += f"<script>{VIEWER_SAMPLE_APP}</script>\n"
    viewer_picker = (f'<label id="viewer-choice">{html.escape(VIEWER_LABEL)} <select id="viewer-picker" aria-label="{html.escape(VIEWER_LABEL, quote=True)}"></select></label>'
                     if viewed else "")
    framed = "frame" in data  # 外枠の設定を置いた案件（#1810）。置かない案件は前と同じバイト
    frame_style = f'\n<style id="screen-spec-frame">{FRAME_STYLE}</style>' if framed else ""
    frame_script = f"<script>{FRAME_APP}</script>\n" if framed else ""
    footer = "".join(f"<dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd>" for k, v in provenance.items())
    # 描き方のファイルは 1 つずつ別の <script> に置く——構文の誤りが、ほかのファイルを巻き込まない
    blocks = ["<script>window.screenSpecRenderers = {};</script>"]
    for key in sorted(renderers):
        blocks.append(f"<script>\nwindow.screenSpecRenderers[{json_for_script(key)}] = function (ctx) {{\n{script_safe(renderers[key])}\n}};\n</script>")
    renderer_script = "\n".join(blocks)
    # 説明の既定（#1807）——閉じて始める案件は body に印のクラスを付ける。ボタンの文言は描いた後に JS も揃える
    body_class = ' class="explain-closed"' if closed else ""
    toggle = "説明を開く" if closed else "説明を閉じる"  # 文言が押したときの操作を言う（状態の属性は置かない——文言と食い違って読まれる）
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">{csp}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>画面モック v{number}</title>
{meta}
<script>{VIEW_SCRIPT}</script>
<style>{STYLE}</style>{kit_style}{sample_style}{failure_style}{input_style}{frame_style}
</head>
<body{body_class}>
<header class="bar"><span>画面モック（画面の表から生成した参考資料。受入基準ではない）。{html.escape(note)}</span><label>画面 <select id="screen-picker" aria-label="画面"></select></label><button type="button" id="explain-toggle" class="bar-button" aria-controls="explain">{toggle}</button>{viewer_picker}<a id="app-view-link" href="?{APP_VIEW}" target="_blank" rel="noopener">画面だけを新しいタブで開く</a></header>
<div id="message" role="status"></div>
<section class="panel" id="agenda"><details open><summary>レビュー会の進め方（今回の会の質問。選ぶとその画面に飛ぶ）</summary><ol id="agenda-list"></ol></details></section>
<section class="panel" id="removed"><details><summary>消したもの</summary><ul id="removed-list"></ul></details></section>
<div id="app"><main id="stage"></main><aside id="explain" aria-label="説明"></aside></div>
<footer id="provenance"><dl>{footer}</dl></footer>
<section id="chooser-panel" aria-label="遷移の分岐" hidden><div class="chooser-head"><strong>{html.escape(CHOOSER_HEADING)}</strong><button type="button" id="chooser-close">閉じる</button></div><div id="chooser-body"></div></section>
<script type="application/json" id="screen-spec-data">{json_for_script(data)}</script>
{viewer_script}{renderer_script}
{kit_script}{sample_script}{failure_script}<script>{APP}</script>{input_script}{reveal_script}{frame_script}{mark_script}
</body>
</html>
"""


def main(argv: list[str]) -> int:
    args = list(argv)
    named = None
    upto = None
    since = None
    try:
        while "--spec-loop" in args:
            at = args.index("--spec-loop")
            if at + 1 >= len(args) or named is not None:
                raise ValueError("--spec-loop には spec-loop のプラグインの根を 1 つ渡す")
            named = args[at + 1]
            del args[at:at + 2]
        while "--upto" in args:
            at = args.index("--upto")
            if at + 1 >= len(args) or upto is not None or not re.fullmatch(r"[1-9][0-9]*", args[at + 1]):
                raise ValueError("--upto には 1 以上の整数を 1 つ渡す")
            upto = int(args[at + 1])
            del args[at:at + 2]
        while "--since" in args:
            at = args.index("--since")
            if at + 1 >= len(args) or since is not None or not args[at + 1] or args[at + 1].startswith("-"):
                raise ValueError("--since には基準の時点（コミットかタグ）を 1 つ渡す")
            since = args[at + 1]
            del args[at:at + 2]
        if len(args) != 1 or args[0].startswith("-"):
            raise ValueError(__doc__.splitlines()[2] if __doc__ else
                             f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    docs = Path(args[0])
    if not docs.is_dir():
        print(f"{docs}: ディレクトリが無い——作っていない", file=sys.stderr)
        return 2
    try:
        spec_loop = screens_check.find_spec_loop(named, docs)
        shown = screens_check.check_version(spec_loop)
    except screens_check.Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    try:
        info: dict = {}
        out_dir, text, warnings = build(docs, upto, spec_loop, f"spec-loop {shown}", since, info=info)
    except screens_check.Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    except Refused as e:
        print(f"作っていない: {e}", file=sys.stderr)
        return 1
    except screens_check.Unreadable as e:
        print(f"{e}——作っていない", file=sys.stderr)
        return 2
    for warning in warnings:
        print(f"警告: {warning}")
    target = out_dir / OUT_NAME
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    except OSError as e:
        print(f"{target}: 書けない（{e}）——作っていない", file=sys.stderr)
        return 2
    print(f"書いた: {target}")
    if "見た目の出どころ" in info:  # req-loop がレビュー会の PPTX に `qa-to-pptx.py --appearance-from` で同じ出どころを渡す（#1614）
        print(f"見た目の出どころ: {info['見た目の出どころ']}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で作っていない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
