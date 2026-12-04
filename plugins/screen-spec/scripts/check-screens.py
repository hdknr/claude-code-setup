#!/usr/bin/env python3
"""画面・項目・遷移の表と散文の仕様書を、spec-loop の重ね方で重ねた全体に当てて検査する。

usage: python3 check-screens.py <docs ディレクトリ> [--upto <n>] [--spec-loop <spec-loop のプラグインの根>]

**決まりの正は `references/tables.md`・`references/prose.md`・`references/profiles.md`・`references/design-system.md`・`references/spec-loop.md` である**（このプラグインの中にある）。
下の定数（表の置き場所・列・空でよい列・決まった値・入口の種別・散文の節・表を出す印・案件ごとの設定・profile の列と節と小見出し・
方式が未定の言い回し・対応する spec-loop の版の範囲・デザインシステムの行と部品の層の形・UI プロファイルとの組み合わせの層の形）はその写しで、
**写しがずれていないかは、このプラグインを置いているリポジトリの `scripts/test-check-screens.py` が突き合わせる。**

- **spec-loop の決まりを写さない**——版の重ね方は spec-loop の `merge-versions.py` の `merge`、Q&A の番号の形は `check-qa-csv.py`、
  未決定の印は `check-spec-exit.py` の `find_markers`、成果物の表の置き場所と番号の形は `check-design-csv.py` を読み込む。
  外部の profile とデザインシステムは、`settings.csv` が名指したときだけ `external-profile.py` を読み込む（#1458・#1606）。
  **design-system のスクリプトは読み込まない**——デザインシステムの索引は外部の profile の形なので、spec-loop の `external-profile.py` で読む。
- **検査の前に spec-loop を見つけ、版が対応の範囲（`SPEC_LOOP_MIN` 以上 `SPEC_LOOP_BELOW` 未満）に入るかを確かめる**——外なら何も検査せずに 4。
  見つけ方は `references/spec-loop.md` の「spec-loop の見つけ方」（`find_spec_loop`）。
- **ファイルを 1 つも書かない。Q&A の番号を振らない**——Q&A の番号を添えていない未決定の印と、外部の profile の既定の答え（#1459）は「起票の候補」として出すだけ。
- 標準ライブラリだけを使う。

終了コード:

- 0: 違反も未決定も無い（警告はあってもよい）。画面の表が 1 つも無いときも 0
- 1: 違反がある（未決定も併せて出す）。重ね合わせが spec-loop の決まりに反するときも 1
- 3: 違反は無いが、未決定の印か必須の欄の空がある
- 2: 判定していない——引数の誤り・`docs` が無い・読めない・想定外の例外
- 4: 検査の前に止めた——spec-loop が見つからない・spec-loop の版が読めない・対応の範囲の外。
  `settings.csv` が名指した外部の profile を読めない・決まりに合わない（`references/profiles.md` の「外部の profile」）。
  `settings.csv` が名指したデザインシステムを読めない・部品の層が決まりに合わない（`references/design-system.md`）。
  両方を名指した案件で、外部の profile の層 `デザインシステム`・`部品の対応` とデザインシステムのパターンの層が組み合わせの決まりに合わない（`references/design-system.md` の「UI プロファイルとの組み合わせ」。#1612）

**守ること**:

- 表に無い画面を指す項目・遷移・親画面を違反にする（v1 の行も、後の版で置いた行も、重ねた全体で照らす）
- 入口（種別 `top`）から遷移で辿れない画面を違反にする（`tab` は親の画面が辿れれば辿れる）。入口が 1 つも無いのも違反。
  ただし未決定のセル（遷移の `遷移元`・`遷移先`・`きっかけ`、画面の `種別`・`親画面`）があって決められないものは警告にする（未決定は 3 のまま）
- それを `きっかけ` にする遷移の無いボタンを違反にする。`きっかけ` が遷移元の画面の項目でないのも違反
- `根拠`・印に添えた番号・散文の Q&A の番号が重ねた Q&A 表（共有と内部）に無ければ違反、回答はあるが未反映の行・`removed.csv` で消した行なら警告
- 画面の `機能`・`根拠` の機能の番号・`帳票`・遷移の `操作` が成果物の表に無ければ違反（表が無いときも）
- 表のセルと散文に残った未決定の印を「未決定」（3）にし、Q&A の番号の無いものを「起票の候補」に出す。`⚠️` だけのものは警告
- 仕様書が無い・最初の見出しに画面ID が無い・節が無い／順が違う／重なる・空の節・理由の無い `N/A`・表から指されない仕様書を違反にする
- 種別 `tab`・`dialog` の画面の仕様書が、どの節も表を出す印だけか親の画面を指す文だけで（指す文だけの節が 1 つ以上）、`## 未決の論点` に未決定の印も Q&A の番号も無ければ警告にする（#1603。止めない）
- 案件ごとの設定（`settings.csv`）の `profile` を読み、`未設定`（設定が無いときも）なら profile の列と節を求めない。このプラグインの profile でも `未設定` でもなければ違反
- 案件ごとの設定の `説明の既定`（#1807）が `開く`・`閉じる` のほか、か行が 2 つ以上（値のある行があれば空の行も数える）なら違反。行が無い・値が空なら何も言わない
- 案件ごとの設定の外枠の行（#1810。`外枠`・`外枠のまとめ`・`外枠の下`・`主ボタン`・`中央のカード`・`選択中の対応`・`製品の画面`）は `frame_setting` で読み（UI モックも同じこれで読む）、行が 2 つ以上・空の要素・同じ要素・組の形でない・組の左右が同じ・組の左が 2 つ・`外枠のまとめ`・`外枠の下`・`選択中の対応` があって `外枠` が無いなら違反。行が無い・値が空なら何も言わない
- 外枠を描く画面（種別 `tab`・`dialog` でも `中央のカード` でもない画面）に、外枠のメニューの項目（`frame_menu`——どの画面でも同じ並び）が無ければ、画面と項目を警告に名指す（止めない）。項目の無いまとまり・画面の表に無い画面ID を名指す設定も警告
- profile があれば、表の見出し行に profile の列を求め、仕様書の末尾（`## 未決の論点` の後ろ）と共通仕様（置いたときだけ）に profile の節を 1 つ求め、
  節の小見出しを全部・どれも空でなく理由の無い `N/A` でないことを求める。節が `N/A。実現方式が未定` で始まれば小見出しを求めない
- profile の列の値（web-spa の `パス` の必須と形・遷移の `種類` の値）を見る。`N/A。実現方式が未定` のセルは値の決まりに当てない
- `N/A。実現方式が未定` を未決定の印に数えない（言い回しを伏せてから印を探す）
- 画面ID と項目・遷移の番号が表をまたいで重なるのを違反にする
- 見出し行・決まった値・種別や種類に合わない列の値を違反にし、必須の欄の空を 3 にする（種類 `ボタン` の `エラーメッセージ`——押した操作が失敗したときのエラー。#1815——は種類に合う列に数える。原本は `references/tables.md` の「項目」）
- 入力の形と選択肢（#1811）: `screen-items.csv` の見出し行が core の列（`根拠` まで）の直後に `入力の形`・`選択肢` を続けて持てば、それも core の列にする（`core_columns`）。持たない見出し行は今までどおり。
  外部の profile が `screen-items.csv` に同じ名前の列を足していれば、その列を外部の profile の列と読み、入力の形と選択肢の検査を当てない（#1811 より前の案件の結果を変えない。`init` は止める——`added_columns`）
- 列を持つ表で、種類 `入力` でない項目の `入力の形`・`選択肢`・語彙（`INPUT_FORMS`）の外の入力の形・入力の形が空（自由に入れる欄）の項目の選択肢・空の選択肢・同じ選択肢・
  入力の形が `ラジオボタン`・`選択` の項目の選択肢に無い `例` を違反にし、入力の形が `ラジオボタン`・`選択` の項目の空の選択肢を 3 にする（印のあるセルは当てない。原本は `references/tables.md` の「入力の形と選択肢（任意の列。#1811）」）
- 押すと出すまとまり（#1812）: `transitions.csv` の見出し行が core の列（`根拠` まで）の直後に `出すまとまり` を持てば、それも core の列にする（`core_columns`・`OPTIONAL_COLUMNS`）。持たない見出し行は今までどおり。
  外部の profile が `transitions.csv` に同じ名前の列を足していれば、その列を外部の profile の列と読み、押すと出すまとまりの検査を当てない（`init` は止める——`added_columns`）
- 列を持つ表で、`出すまとまり` の空の値・同じ値・遷移元と遷移先が違う遷移の値・種類 `ボタン` でない `きっかけ` の遷移の値・遷移元の画面の項目のまとまりでない名前（一覧の中に描く一覧の列のまとまりは数えない）・
  `きっかけ` のボタンを含むまとまりを違反にする。項目の `画面ID`・`まとまり`・`種類` に未決定のセルがあって在るか決められない名前は警告にする（印のあるセルは当てない。原本は `references/tables.md` の「押すと出すまとまり（任意の列。#1812）」）
- 出す利用者（#1813）: `screen-items.csv` の見出し行が core の列（入力の形・選択肢の組を持てばその後ろ）の直後に `出す利用者` を持てば、それも core の列にする（`core_columns`・`OPTIONAL_GROUPS`——任意の列の組は組ごとに置いても置かなくてもよい）。
  外部の profile が同じ名前の列を足していれば、その列を外部の profile の列と読み、出す利用者の検査を当てない（`init` は止める——`added_columns`）
- 列を持つ表で、`出す利用者` の空の値・同じ値・spec-loop の権限一覧（`requirements/roles.csv`）の見出しのロールに無い利用者・権限一覧が無いのに書いた利用者を違反にする。
  見出しのロール名に未決定の印があって在るか決められない利用者は警告にする（印のあるセルは当てない。権限一覧の読み方は `role_matrix`——モックも読む。原本は `references/tables.md` の「出す利用者（任意の列。#1813）」）
  この検査は `種類` に依らず、`種類` が未決定・空・語彙の外の行にも当てる（#1848。`種類` で決まるほかの列は `種類` が決まるまで当てない）。決まった行の報告は今までの位置（入力の形の検査の後）で出す
- spec-loop が見つからない・版が範囲の外なら、検査の前に 4 で止める（名指しした spec-loop が spec-loop でなければ、ほかを探さずに止める）
- ファイルを書かない（Q&A の番号を振らない。spec-loop を読み込むときの `__pycache__` も書かない）
- 外部の profile（#1458）: `settings.csv` に `外部の profile` の行が無ければ、spec-loop の `external-profile.py` を読み込まず、今までと同じに検査する（spec-loop にそのファイルが無くても）
- `外部の profile` の行が 2 つある（値のある行があれば値の空の行も数える。空の行だけなら外部の profile を使わない）・値が `<持ち主>/<リポジトリ> <名前> <タグ>` の形でなければ違反
- 外部の profile は spec-loop の `external-profile.py` で読む（探し方・タグの時点の読み出し・形式の版の範囲を写さない）。案件の根（`CLAUDE.md` を探す場所）は `docs` の親
- 外部の profile を読めない（spec-loop に `external-profile.py` が無い・clone が見つからない・タグが無い・画面の層が無い・形式の版が範囲の外）なら、検査の前に 4 で止める——外部の profile を外して検査を続けない
- 画面の層の `重ねる先` が `settings.csv` の `profile`（`未設定` を含む）と違えば、検査の前に 4 で止める
- 画面の層の行が決まりに合わない（後ろの列・`種類`・表・空の列・既に在る列を足す・語彙と既定の空の値・`screens.csv` でない既定・決まった種別でない既定・同じ列と種別の既定が 2 行・どこにも無い列の語彙と既定）なら 4。
  行の決まりで止めたもの（この項と下の 2 項・既定の答えの行の決まり）は `LayerRule`（`Stop` の下位。終了コードと文言は同じ）で、読めないのと分けて名指す（#1582）。
  層のファイルの中身が決まりに合わない（spec-loop の `read_layer` の `LayerContent`——ID が 2 行・列の数など。#1589）のと、
  profile の中身が決まりに合わない（spec-loop の `ProfileContent`——`profile.csv` の中身・層の `ファイル` の当たり先・形式の版が読めない形か下限より下。#1597）のも `LayerRule` にする
  （文言は今までの「読めない」のまま。`ProfileContent` を持たない spec-loop では `LayerContent` だけ、それも持たない古い spec-loop では読めないのと同じ）
- 既定の値が、その列に書けない値なら 4（#1571）——同じ列の外部の profile の語彙（在れば）に無い・core の決まった値の列（`種別`・`ステータス`）の決まった値に無い・`種別` の列の既定がその行の種別と違う。
  語彙も決まった値も無い列の既定は照らさない。語彙の行と既定の行の順に依らない
- 画面の表の決まった値の列（`種別`・`ステータス`）の外部の profile の語彙が、決まった値と 1 つも重ならなければ 4（#1581）——その列にはどの値も書けない
  （語彙の外も決まった値の外も違反で、Q&A の根拠でも通らない）。止めた理由に列・語彙・決まった値・語彙の行の ID を名指す。語彙の無い列・1 つでも重なる列は止めない。語彙の行の順に依らない
- 外部の profile が足す列を、core と profile の列の後ろに宣言の順で見出し行に求める
- 語彙のある列で、語彙の外の値を違反にする（印のあるセル・空のセル・`N/A。実現方式が未定` のセルは当てない）
- 種別の既定と違う値で、その画面の行の `根拠` に Q&A の番号が無いものを違反にする（番号があれば通す）
- 既定の答え（#1459）: 画面の層の種類 `答え` の行を、組み込みの profile の「誰が決めるか」の起票する表で分けて起票の候補に出す——`shared/qa.csv` の部分は推奨（行の ID・要約・リンク）を付けた共有の候補、
  `spec/qa-dev.csv` の部分は既定を採った内部の候補。決める人が 2 人の項目は `値` が空なら両方、`利用者`・`開発者` ならその部分だけ
- 既定の答えの候補を、その候補の Q&A 表（共有か内部）の行の `質問` に行の ID があれば出さない（もう一方の表の行は見ない）
- デザインシステム（#1606）: `settings.csv` に `デザインシステム` の行が無ければ、部品の層を読まず、`screen-items.csv` に `部品` の列を求めない（名指す前と同じに検査する）
- `デザインシステム` の行の形は `外部の profile` の行と同じに見る（2 つある・`<持ち主>/<リポジトリ> <名前> <タグ>` の形でなければ違反。空の行だけなら使わない）。タグが `release-v<n>` の形でなければ警告（止めない）
- デザインシステムは spec-loop の `external-profile.py` で読む（探し方・タグの時点・形式の版の範囲を写さない）。読めない（spec-loop に `external-profile.py` が無い・clone・タグ・`profile.csv`・層 `部品` が無い・
  形式の版が範囲の外・層の中身の欠陥）・層の先頭の 3 列の後ろが `名前,項目の種類` でなければ、検査の前に 4 で止める——デザインシステムを外して検査を続けない
- デザインシステムを名指せば、`screen-items.csv` の見出し行の最後（外部の profile が足す列の後ろ）に `部品` を求める。外部の profile が `screen-items.csv` に `部品` を足していれば 4
- 項目の `部品` の値が層の `ID` か `名前` のどれでもなければ違反にする（値はそのまま比べる。空・印のあるセルは当てない）
- 既定の答えの候補に Q&A の番号を付けず、終了コードを変えない。出すのは表・項目・決める人・行の ID・要約・リンクだけで、リンク先を読まない
- 種類 `答え` の行の `表` と `列` が組み込みの profile の誰が決めるかの項目でない・`要約` か `リンク` が空・`値` が空でも決める人でもない・同じ項目と部分の答えが 2 行・
  ID・`要約`・`リンク`・`表`・`列`・`値` に改行か制御文字（カテゴリ C と U+2028・U+2029）か Q&A の番号の形がある（出力の行を割る・振っていない番号を出す）なら 4。
  その止めた理由に ID を出さない（ID が割れる・番号の形のとき）
- UI プロファイルとの組み合わせ（#1612）: 案件が `デザインシステム` と `外部の profile` を両方名指すときだけ、外部の profile のタグの時点の任意の層 `デザインシステム`・`部品の対応` を読む。
  どちらかを名指さなければ、新しい層もパターンの層も読まない（今までと同じ）。どちらの層も無ければ今までと同じ
- 新しい層は spec-loop の `external-profile.py` の `read_layer` で読む——層が無いのは「無い」、中身の欠陥（`ProfileContent`・`LayerContent`）と先頭の 3 列の後ろの違いは `LayerRule`、ほかの読めないのは `Stop`（どれも 4）
- 層 `デザインシステム` が 1 行ちょうどでない・`下限` が正の整数でない・`上限` が空でも正の整数でもない・`下限` が `上限` より小さくないなら 4
- 層 `デザインシステム` の `リポジトリ`・`名前` が案件の `デザインシステム` の行と違えば 4（文字列で比べる）
- 案件のタグが `release-v<n>` の形でなければ 4（範囲と照らせない。範囲を持たない組み合わせでは今までどおり警告だけ）
- n が範囲の外なら 4——下限を含み、上限を含まない。上限が空なら上限なし（`in_release_range`）
- 層 `部品の対応` があって層 `デザインシステム` が無ければ 4
- 層 `部品の対応` の行の `部品`・`パッケージ`・`名前` のどれかが空・同じ組が 2 行・`部品` が名指したタグの部品の層の `ID` か `名前` のどれでもなければ 4
- 組み合わせが合えば、デザインシステムのタグの時点の層 `パターン` の `screen-spec の項目` が空でない行を、その項目の利用者が決める部分の共有の起票の候補（推奨: パターンの ID・要約・リンク）に出す。層が無ければ答えなし
- パターンが答える項目では、外部の profile の答えの利用者が決める部分を候補に出さず、警告でパターンの ID と外部の profile の行の ID を名指す。開発者が決める部分は外部の profile のまま。同じ項目に答えるパターンが 2 つでも両方出す
- パターンの候補を、共有の Q&A 表の行の `質問` にパターンの ID があれば出さない。候補は終了コードを変えない
- パターンの `screen-spec の項目` が誰が決めるかの項目でない・利用者が決めない項目・ID・要約・リンク・項目に改行か制御文字か Q&A の番号の形がある・要約かリンクが空なら 4（ID のときは止めた理由に ID を出さない）

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **画面ID・番号の prefix**（`settings.csv` の `画面IDの接頭辞`） | 接頭辞は `add` が採番に使う設定で、手で置いた画面ID を止めない（`references/tables.md` の「案件ごとの設定」） |
| **profile の小見出しの順・同じ `パス` を 2 つの画面が持つか・パスのパラメータの書き方** | 有無と中身だけを見る（`references/profiles.md`） |
| **後の版で profile を変えたとき** | profile の列は見出し行に入り、見出し行が版の間で違えば spec-loop の重ね方が止める（違反 1。`references/profiles.md` の「選び方」） |
| **セルの中身の意味**（目的が業務に合うか・入力チェックが足りるか） | 判断であって、一意に決まらない |
| **印を使わずに書いた未決定**（「あとで決める」） | 言い回しは列挙しきれない。spec-loop の `check-spec-exit.py` と同じ限界 |
| **成果物の表そのものの形** | spec-loop の `check-design-csv.py` が見る。ここは指す先の `id`・`操作` が在るかだけ |
| **`common.md` の profile の節以外の節** | 案件で節を足し、書いていない節は空のままでよい（`references/prose.md` の「共通仕様」）。Q&A の番号と未決定の印だけを見る。**profile を選んだ案件の共通仕様の profile の節（`## 実現方式: <profile>`）は見る**——小見出しを全部・どれも空でなく理由の無い `N/A` でないことを求める（上の「profile があれば」） |
| **ワイヤーフレーム（drawio）と画面遷移図** | 図の鮮度は spec-loop の `render-diagrams.py --check` |
| **本物のプラグインのキャッシュの形が変わったとき**（`installed_plugins.json` の形） | 1 つの実測（`plugins` の下に `<名前>@<マーケットプレイス>` → 入れた先の一覧）に合わせて読む。読めなければ見つからないとして 4 |
| **外部の profile のリンクが切れているか・本文の中身** | spec-loop の `external-profile.py check` が見る。ここは ID・値だけを使い、本文を読まない（`references/profiles.md` の「外部の profile」） |
| **語彙のセルを `、` で区切ること** | セルの値をそのまま比べる |
| **選択肢の中の `、`**（`、` を含む選択肢） | 選択肢は `、` で区切るので、`、` を含む値は 2 つの選択肢になる。書き方の決まり（`references/tables.md` の「書き方の共通の決まり」）の区切りと同じ |
| **既に表を持つ案件に入力の形と選択肢の列を足すこと** | 見出し行は版の間で変えない（#1105。spec-loop の重ね方が止める）。列は表を置く最初の版で入れる（#1811 の確認の Issue） |
| **既に表を持つ案件に押すと出すまとまりの列を足すこと** | 入力の形と選択肢の列と同じ（#1812） |
| **出すまとまりを出した後に、隠すボタン・再び隠す振る舞い** | 書けるのは押すと出すことだけ。隠すのはほかの画面に移ったとき（モックの決まり） |
| **外部の profile が入力の形と選択肢の列に語彙を足すこと** | 語彙の行が名指せる列は core（`COLUMNS`）・profile・外部の profile が足した列で、任意の列の組は数えない（どこにも無い列として 4）。入力の形の語彙はここの `INPUT_FORMS` だけ |
| **既定の値が、組み込みの profile の列の形（`web-spa` の `パス` が `/` で始まる）に合うか** | 照らすのは語彙と決まった値への在る無しだけ（#1571）。形の規則は語彙ではない |
| **外部の語彙が、決まった値と重なりつつ決まった値の外の値も持つか・重なりが入口の種別 `top` を欠くか** | 重なる値を書けば列の違反は消える（#1581 で止めるのは重なりが空のときだけ）。入口が無いのは入口の検査が違反にする |
| **`screen-items.csv`・`transitions.csv` の決まった値の列（`種類`・`必須` など、`web-spa` の遷移の `種類`）の語彙が、決まった値と重なるか** | 照らすのは画面の表の `種別`・`ステータス` だけ（#1581 の範囲）。ほかの表の決まった値の列は、重ならない語彙でも検査の前には止めない |
| **既定の答えをいつ起票したか・起票した Q&A の行の回答と状態** | 候補を消すのは、その表の `質問` に行の ID の文字列があるかだけで決める（ID が別の意味で書かれていても消える。`references/profiles.md` の「既定の答え」） |
| **外部の profile のタグを付け直したとき・後の版で外部の profile を変えたとき** | 足す列が変われば見出し行の違反（1）になる。どのタグで表を置いたかは覚えない（`references/profiles.md` の「外部の profile」） |
| **部品の `項目の種類` が項目の `種類` に合うか** | 照らすのは語彙（層の `ID` と `名前`）だけ（`references/design-system.md`）。部品で描けるかは使う側（UI プロファイル・モック）が決める |
| **名指したタグが実際にリリースした版か**（`release-v<n>` の形のほかのことと、作業中の版のタグを付け直したとき） | 形だけを見て警告する。タグの由来は案件の側から決められない |
| **デザインシステムの部品のリンク・本文**（`リンク` が切れているか） | spec-loop の `external-profile.py check` と design-system の `--check` が見る。ここは `ID`・`名前` だけを使う |
| **部品の対応の `パッケージ`・`名前` の中身と、対応の無い部品** | 実装の名前は UI プロファイルの持ち物で、在るかを案件の側から確かめられない。対応を足すかは引き渡しの Issue が決める（design-system の `references/handoff.md`。#1612） |
| **UI プロファイル自身のタグの形** | 外部の profile のタグは任意の名前（spec-loop の外部の profile の決まり）。範囲と照らすのは案件がデザインシステムに名指したタグだけ |
| **CSS フレームワークとトークンの対応** | UI プロファイルの規則として本文にリンクで置く。screen-spec は解釈しない（`references/design-system.md` の「UI プロファイルとの組み合わせ」） |
| **`init`・`add`・モック・MkDocs が組み合わせを確かめないこと** | 組み合わせを見るのは検査だけ。`init` の後の最初の検査が 4 で知らせる（#1612 の H12） |
| **外枠の設定の項目名（`外枠のまとめ`・`外枠の下`・`主ボタン`）が項目の表に在るか** | 項目名は画面ごとに置く名前で、無い名前はモックが描かないだけ。照らすのは画面ID とまとまりの名前（警告）と、欠けた外枠の項目（警告）まで |
| **外枠の項目の欠けが誤りか**（権限で出さない項目） | 欠けは警告で、止めるかを決めない（#1810 の確認の Issue）。モックは欠けた位置に印を描く |
| **パターンの `場面`・`使う部品`・`振る舞い` と、層 `パターン` の行の `screen-spec の項目` が空の行** | 既定の答えに使うのは ID・要約・リンク・`screen-spec の項目` だけ。項目の空の行は答えない |
"""

from __future__ import annotations

import csv
import importlib.util
import io
import json
import os
import re
import sys
import unicodedata
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
# spec-loop のスクリプトを読み込むときに `__pycache__` を書かない（このスクリプトはファイルを 1 つも書かない。`-I` では環境変数が効かない）
sys.dont_write_bytecode = True
PLUGIN_ROOT = HERE.parent

# ---- `references/spec-loop.md` の写し
SPEC_LOOP_NAME = "spec-loop"
SPEC_LOOP_MIN = (0, 93, 0)  # この版を含む
SPEC_LOOP_BELOW = (1, 0, 0)  # この版を含まない
SPEC_LOOP_ENV = "SCREEN_SPEC_SPEC_LOOP"
INSTALLED = "plugins/installed_plugins.json"

# ---- `references/tables.md` の写し
SCREENS_DIR = "requirements/screens/"
SCREENS = SCREENS_DIR + "data/screens.csv"
ITEMS = SCREENS_DIR + "data/screen-items.csv"
TRANSITIONS = SCREENS_DIR + "data/transitions.csv"
TABLES = (SCREENS, ITEMS, TRANSITIONS)
COLUMNS = {
    SCREENS: ["画面ID", "画面名", "種別", "親画面", "主たる利用者", "ステータス", "参考資料", "目的と背景", "できること",
              "機能", "帳票", "仕様書", "根拠"],
    ITEMS: ["番号", "画面ID", "まとまり", "並び順", "項目名", "種類", "中身", "例", "必須", "入力チェック", "エラーメッセージ",
            "並び替え", "絞り込み", "根拠"],
    TRANSITIONS: ["番号", "遷移元", "きっかけ", "操作", "条件", "遷移先", "結果", "根拠"],
}
# 空でよい列（種別・種類で決まる列は下の `check_*` が見る）
MAY_BE_EMPTY = {
    SCREENS: {"親画面", "参考資料", "機能", "帳票"},
    ITEMS: {"中身", "例", "必須", "入力チェック", "エラーメッセージ", "並び替え", "絞り込み"},
    TRANSITIONS: {"操作", "条件", "結果"},
}
SCREEN_KINDS = ("top", "list", "detail", "form", "flow", "preview", "dialog", "setting", "static", "tab")
ENTRY_KIND = "top"
CHILD_KINDS = ("tab", "dialog")  # 親画面を持つ種別
REACHED_WITH_PARENT = ("tab",)  # 親の画面が辿れれば辿れる種別
STATUSES = ("下書き", "記入中")
ITEM_KINDS = ("表示", "入力", "ボタン", "一覧", "一覧の列")
SCREEN_FIXED = {"種別": SCREEN_KINDS, "ステータス": STATUSES}  # 画面の表の決まった値の列（外部の profile の既定を照らす。#1571）
BUTTON = "ボタン"
INPUT = "入力"
LIST_COLUMN = "一覧の列"
LIST = "一覧"  # 行の並ぶ表（一覧の列はこの項目名をまとまりに書き、一覧の中に描く）
YES_NO = ("はい", "いいえ")
SEPARATOR = "、"
# 入力の形と選択肢（#1811）——`screen-items.csv` の任意の列の組。置くなら core の列（`根拠` まで）の直後に 2 つ続けて置く（profile の列・外部の profile の列・`部品` はその後ろ）
INPUT_COLUMNS = ["入力の形", "選択肢"]
INPUT_FORM, CHOICES = INPUT_COLUMNS
INPUT_FORMS = ("ラジオボタン", "選択")  # 入力の形の語彙。空は自由に入れる欄
# 押すと出すまとまり（#1812）——`transitions.csv` の任意の列。置くなら core の列（`根拠` まで）の直後に置く（profile の列 `種類`・外部の profile の列はその後ろ）
REVEAL_COLUMN = "出すまとまり"
# 見ている利用者（#1813）——`screen-items.csv` の任意の列。置くなら core の列（入力の形・選択肢の組を置くならその後ろ）の直後に置く。値は spec-loop の権限一覧（`roles.csv`）の見出しのロール
VIEWER_COLUMN = "出す利用者"
# 表ごとの core の任意の列の組（置くなら core の列の直後に、組の中はこの並びで全部、組どうしもこの順。置かない組は飛ばしてよい）
OPTIONAL_GROUPS = {ITEMS: [INPUT_COLUMNS, [VIEWER_COLUMN]], TRANSITIONS: [[REVEAL_COLUMN]]}
OPTIONAL_COLUMNS = {path: [name for group in groups for name in group] for path, groups in OPTIONAL_GROUPS.items()}  # 表ごとの core の任意の列の全部（`init` が入れる並び）
ROLE_DENIED = "不可"  # 権限一覧のセルのうち、そのロールにその操作をさせない値（spec-loop の `check-design-csv.py` の `ROLES_VALUES` の 1 つ）
WARNING_SIGNS = ("⚠",)  # `⚠️` は `⚠` に異体字の印が付いたもの

# ---- `references/prose.md` の写し
COMMON = "common.md"
SECTIONS = [
    ("1. 基本情報", True),
    ("2. 画面概要", True),
    ("3. レイアウト", True),
    ("4. データ表示", True),
    ("5. 操作とアクション", True),
    ("6. 入力とバリデーション", True),
    ("7. 状態", False),
    ("8. 権限とデータの見える範囲", True),
    ("9. 他システム連携", False),
    ("10. 同時編集", False),
    ("11. 表示ルール", False),
    ("12. 一覧・表の能力", True),
    ("13. 画面遷移", True),
    ("未決の論点", False),
]
TABLE_MARK = "<!-- screen-spec: 表 -->"
POINTER_ENDINGS = ("とおり", "通り", "と同じ")  # 親を指す文の終わり（#1603。「親を指すだけの子の画面」）
PARENT_WORDS = ("親の画面の仕様書", "親画面の仕様書")  # 画面ID・ファイル名のほかに親を指す言葉（#1603。仕様書まで言う形だけ）

NOT_APPLICABLE = re.compile(r"N/A[\s。．.:：、\-－—–()（）\[\]「」]*", re.IGNORECASE)
HEADING_LINE = re.compile(r"^ {0,3}#{1,6}([ \t].*)?$", re.MULTILINE)
HEADING = re.compile(r" {0,3}(#{1,6})[ \t]+(.*?)[ \t#]*$")
LIST_MARK = re.compile(r"^[ \t]*(?:[-+*>]|[0-9]+[.)])[ \t]+", re.MULTILINE)  # 箇条書き・引用の印
DECORATION = re.compile(r"[*_`~]")  # 強調・コードの印
FENCE = re.compile(r"(`{3,}|~{3,})")
COMMENT = re.compile(r"<!--.*?-->", re.S)

# ---- `references/tables.md` の「案件ごとの設定」の写し（`write-screens.py` もここを読む）
SETTINGS = SCREENS_DIR + "settings.csv"
SETTINGS_COLUMNS = ["項目", "値"]
PROFILE_KEY = "profile"
UNSET = "未設定"

# ---- `references/profiles.md` の写し
PROFILES = {
    "web-spa": {
        "columns": {SCREENS: ["パス"], TRANSITIONS: ["種類"]},
        "screen": ["ディープリンク・別タブ", "戻る・進む・再読み込み", "ダイアログの実体", "一覧の送り方", "ファイル出力・印刷", "認証と権限の外れ"],
        "common": ["アプリの外枠", "対象デバイスと画面幅"],
        # 「誰が決めるか」の表: 項目 → 起票する表（表の 3 列目の順）。外部の profile の既定の答えの候補の行き先（#1459）
        "deciders": {
            "パス": ("spec/qa-dev.csv",),
            "種類": ("shared/qa.csv",),
            "ディープリンク・別タブ": ("shared/qa.csv",),
            "戻る・進む・再読み込み": ("shared/qa.csv",),
            "ダイアログの実体": ("shared/qa.csv", "spec/qa-dev.csv"),
            "一覧の送り方": ("shared/qa.csv",),
            "ファイル出力・印刷": ("shared/qa.csv", "spec/qa-dev.csv"),
            "認証と権限の外れ": ("shared/qa.csv",),
            "アプリの外枠": ("shared/qa.csv",),
            "対象デバイスと画面幅": ("shared/qa.csv",),
        },
    },
}
SHARED_QA = "shared/qa.csv"  # 利用者が決めるものを起票する表
INTERNAL_QA = "spec/qa-dev.csv"  # 開発者が決めるものを起票する表
DECIDED_BY = {SHARED_QA: "利用者", INTERNAL_QA: "開発者"}
PROFILE_SECTION = "実現方式: "  # 続けて profile の名前
PATH_COLUMN = "パス"  # web-spa: `/` で始まる。種別が `tab`・`dialog`（CHILD_KINDS）のときだけ空でよい
TAB_COLUMN = "種類"  # web-spa（遷移）: 空は同じタブ
TAB_KINDS = ("同じタブ", "別タブ")
PROFILE_UNDECIDED_TEXT = "N/A。実現方式が未定"
# NFKC にしてから当てる。強調・コードの印（`**N/A**。…`）が字の間に入っても同じ言い回しと読む——伏せる側と節・セルを読む側で揃える
PROFILE_UNDECIDED = re.compile(r"[*_`~]*".join(map(re.escape, PROFILE_UNDECIDED_TEXT)), re.IGNORECASE)

# ---- `references/profiles.md` の「外部の profile」の写し（#1458）
EXTERNAL_KEY = "外部の profile"  # settings.csv の行。値は `<持ち主>/<リポジトリ> <名前> <タグ>`
EXTERNAL_REPO = re.compile(r"[^/\s]+/[^/\s]+")
EXTERNAL_LAYER = "画面"
EXTERNAL_RANGE = ("1", "2")  # 形式の版。下限を含み、上限を含まない
EXTERNAL_COLUMNS = ("種類", "表", "列", "種別", "値")  # 先頭の `ID,要約,リンク` の後ろ
EXTERNAL_ADD = "列"
EXTERNAL_VOCAB = "語彙"
EXTERNAL_DEFAULT = "既定"
EXTERNAL_ANSWER = "答え"  # 既定の答え（#1459）。`表` は表のファイルか下の 2 つ、`列` は誰が決めるかの項目、`値` は空か決める人
EXTERNAL_KINDS = (EXTERNAL_ADD, EXTERNAL_VOCAB, EXTERNAL_DEFAULT, EXTERNAL_ANSWER)
ANSWER_PLACES = {"仕様書": "screen", "共通仕様": "common"}  # 小見出しの項目の `表`
LINE_BREAKING = ("Zl", "Zp")  # カテゴリ C のほかに出力の行を割る文字のカテゴリ（U+2028・U+2029）
EXTERNAL_SCRIPT = "external-profile.py"  # spec-loop の scripts/ に在る共通の部分（読み込む——写さない）

# ---- `references/design-system.md` の写し（#1606）。部品の層の形の作る側の原本は design-system の `references/outputs.md` の「索引」
DESIGN_KEY = "デザインシステム"  # settings.csv の行。値は `<持ち主>/<リポジトリ> <名前> <タグ>`（外部の profile の行と同じ形）
EXPLAIN_KEY = "説明の既定"  # settings.csv の行。UI モックが説明を閉じて始めるか（#1807。モックでの使い方は references/mock.md の「画面本体と説明を分けて見る」）
EXPLAIN_VALUES = ("開く", "閉じる")
# 外枠（#1810）。settings.csv の行。UI モックが外枠（サイドメニュー）・主ボタン・中央のカード・製品の注記を描く（references/mock.md の「外枠（#1810）」）
FRAME_KEY = "外枠"  # 外枠として描くまとまりの名前
FRAME_MERGE_KEY = "外枠のまとめ"  # `<見せる項目名>+<押す項目名>`
FRAME_BOTTOM_KEY = "外枠の下"  # 外枠の下に寄せる項目名
PRIMARY_KEY = "主ボタン"  # 塗りで描くボタンの項目名
CARD_KEY = "中央のカード"  # 外枠を描かずに中央のカードで描く画面ID
SELECTED_KEY = "選択中の対応"  # `<画面ID>=<画面ID>`
PRODUCT_KEY = "製品の画面"  # `<画面ID>=<製品名>`
FRAME_KEYS = (FRAME_KEY, FRAME_MERGE_KEY, FRAME_BOTTOM_KEY, PRIMARY_KEY, CARD_KEY, SELECTED_KEY, PRODUCT_KEY)
FRAME_PAIRS = {FRAME_MERGE_KEY: "+", SELECTED_KEY: "=", PRODUCT_KEY: "="}  # 組で書く行と、組の区切り
FRAME_NEEDS = (FRAME_MERGE_KEY, FRAME_BOTTOM_KEY, SELECTED_KEY)  # `外枠` の行が無ければ書けない行
DESIGN_LAYER = "部品"
DESIGN_RANGE = ("1", "2")  # 形式の版。下限を含み、上限を含まない
DESIGN_COLUMNS = ("名前", "項目の種類")  # 先頭の `ID,要約,リンク` の後ろ
DESIGN_NAME = "名前"  # 部品の名前の列——項目の `部品` は層の `ID` かこの列の値
COMPONENT_COLUMN = "部品"  # デザインシステムを名指した案件の screen-items.csv の最後の列
RELEASE_TAG = re.compile(r"release-v[1-9][0-9]*")  # 名指すタグの形。外れれば警告（止めない）

# ---- `references/design-system.md` の「UI プロファイルとの組み合わせ」の写し（#1612）
PAIR_LAYER = "デザインシステム"  # UI プロファイル（外部の profile）の任意の層。1 行ちょうど
PAIR_COLUMNS = ("リポジトリ", "名前", "下限", "上限")  # 先頭の `ID,要約,リンク` の後ろ
PAIR_RANGE = ("1", "2")  # 形式の版。下限を含み、上限を含まない
MAPPING_LAYER = "部品の対応"  # UI プロファイルの任意の層。1 行 = 部品 1 つと実装 1 つの組
MAPPING_COLUMNS = ("部品", "パッケージ", "名前")
MAPPING_RANGE = ("1", "2")
PATTERN_LAYER = "パターン"  # デザインシステムの索引の層。作る側の原本は design-system の `references/outputs.md` の「索引」
PATTERN_COLUMNS = ("screen-spec の項目",)
PATTERN_RANGE = ("1", "2")
BOUND = re.compile(r"[1-9][0-9]*")  # 範囲の `下限`・`上限`（`release-v<n>` の n）


def frame_screens(frame: dict, screens) -> list[str]:
    """外枠を描く画面の ID（表の順）——種別が `tab`・`dialog`（親の画面の中か上に描く）でも `中央のカード` でもない画面（#1810）。"""
    card = frame.get(CARD_KEY, [])
    out = []
    for row in screens:
        key = (row.get("画面ID") or "").strip()
        if key and (row.get("種別") or "").strip() not in CHILD_KINDS and key not in card:
            out.append(key)
    return out


def frame_menu(frame: dict, screens, items) -> dict[str, list[str]]:
    """外枠のまとまりごとの、メニューの項目名の並び（#1810）——外枠を描く画面を表の順に、その画面の項目を `並び順` の順に見て、最初に現れた順。
    どの画面でも同じ並びにする（UI モックの生成器も読む）。`screens`・`items` は行の辞書の並び（`D-` を外した後の行でもよい）。"""
    order = {key: at for at, key in enumerate(frame_screens(frame, screens))}

    def place(entry):
        at, row = entry
        number = (row.get("並び順") or "").strip()
        return order[(row.get("画面ID") or "").strip()], int(number) if re.fullmatch(r"[0-9]+", number) else float("inf"), at  # `①` などは int にしない

    menu: dict[str, list[str]] = {}
    for group in frame.get(FRAME_KEY, []):
        members = [(at, row) for at, row in enumerate(items)
                   if (row.get("まとまり") or "").strip() == group and (row.get("画面ID") or "").strip() in order]
        names: list[str] = []
        for _, row in sorted(members, key=place):
            name = (row.get("項目名") or "").strip()
            if name and name not in names:
                names.append(name)
        menu[group] = names
    return menu


def frame_missing(frame: dict, screens, items) -> list[tuple[str, str, str]]:
    """外枠を描く画面のうち、メニューの項目が無い組 (画面ID, まとまり, 項目名)——検査が警告に出す（#1810。止めない）。
    `外枠のまとめ` の組の片方だけが無い画面は数えない——モックは在るほうをその枠に描き、欠けの印を出さない。"""
    menu = frame_menu(frame, screens, items)
    have = {((row.get("画面ID") or "").strip(), (row.get("まとまり") or "").strip(), (row.get("項目名") or "").strip()) for row in items}
    partner = {}
    for left, right in frame.get(FRAME_MERGE_KEY, []):
        partner[left], partner[right] = right, left
    return [(key, group, name) for key in frame_screens(frame, screens) for group, names in menu.items() for name in names
            if (key, group, name) not in have
            and not (name in partner and partner[name] in names and (key, group, partner[name]) in have)]


def in_release_range(n: int, low: int, high: int | None) -> bool:
    """`release-v<n>` が UI プロファイルの範囲に入るか——下限を含み、上限を含まない。上限が None なら上限なし。"""
    return low <= n and (high is None or n < high)


def core_columns(path: str, header: list[str] | None, taken: tuple[str, ...] | list[str] = ()) -> list[str]:
    """core の列——見出し行が core の列の直後に、その表の任意の列の組（`OPTIONAL_GROUPS`）を組ごとに全部この並びで持てば、それも含める（組の順はこの順。置かない組は飛ばす）。
    `screen-items.csv` の `入力の形`・`選択肢`（#1811）と `出す利用者`（#1813）、`transitions.csv` の `出すまとまり`（#1812）。
    `taken`（外部の profile が足す列の名前）を含む組は core の列と読まない——外部の profile の列と読む。

    検査（`check`）・`header_accepts`（`add`・モック・MkDocs）が読む。見出し行を渡さなければ（`None`）core の列だけ。
    """
    out = list(COLUMNS[path])
    if header is None:
        return out
    for group in OPTIONAL_GROUPS.get(path, []):
        if not any(name in taken for name in group) and header[len(out):len(out) + len(group)] == group:
            out += group
    return out


def has_input_columns(header: list[str] | None) -> bool:
    """`screen-items.csv` の見出し行が、入力の形と選択肢の列（#1811）を持つか。"""
    return INPUT_FORM in core_columns(ITEMS, header)


def has_viewer_column(header: list[str] | None) -> bool:
    """`screen-items.csv` の見出し行が、出す利用者の列（#1813）を持つか。"""
    return VIEWER_COLUMN in core_columns(ITEMS, header)


def header_accepts(path: str, header: list[str], profile: str | None, external: bool, design: bool) -> bool:
    """見出し行が、core＋profile の列で始まり、後ろに名指したものが足しうる列だけを持つか（`references/design-system.md` の「見出し行」）。

    `write-screens.py` の `add` と `build-mock.py`（MkDocs のフックも）が読み込む——外部の profile とデザインシステムを読まずに判定する（手元の clone の無い場所でも作れる）。
    外部の profile を名指せば後ろの列を何でも受け、デザインシステムを名指せば `screen-items.csv` の最後に `部品` を求める。足した列の名前と中身はこの検査（`check`）が見る。
    どちらも名指さなければ core＋profile の列と同じときだけ受ける（名指す前と同じ）。
    core の列は `core_columns`——`screen-items.csv` は入力の形と選択肢の列（#1811）を持っても持たなくても受ける。
    """
    base = core_columns(path, header) + (PROFILES[profile]["columns"].get(path, []) if profile in PROFILES else [])
    if header[:len(base)] != base:
        return False
    rest = header[len(base):]
    if design and path == ITEMS:
        if not rest or rest[-1] != COMPONENT_COLUMN:
            return False
        rest = rest[:-1]
    return external or not rest


def has_reveal_column(header: list[str] | None) -> bool:
    """`transitions.csv` の見出し行が、押すと出すまとまりの列（#1812）を持つか。"""
    return REVEAL_COLUMN in core_columns(TRANSITIONS, header)


def input_columns_taken(external: dict[str, list[str]] | None) -> list[str]:
    """外部の profile が `screen-items.csv` に足す列のうち、入力の形と選択肢の列（#1811）と同じ名前のもの。"""
    return [name for name in (external or {}).get(ITEMS, []) if name in INPUT_COLUMNS]


def reveal_column_taken(external: dict[str, list[str]] | None) -> list[str]:
    """外部の profile が `transitions.csv` に足す列のうち、押すと出すまとまりの列（#1812）と同じ名前のもの。"""
    return [name for name in (external or {}).get(TRANSITIONS, []) if name == REVEAL_COLUMN]


def viewer_column_taken(external: dict[str, list[str]] | None) -> list[str]:
    """外部の profile が `screen-items.csv` に足す列のうち、出す利用者の列（#1813）と同じ名前のもの。"""
    return [name for name in (external or {}).get(ITEMS, []) if name == VIEWER_COLUMN]


def added_columns(external: dict[str, list[str]] | None, design, init: bool = False) -> dict[str, list[str]]:
    """core＋profile の列の後ろに足す列——外部の profile が足す列（宣言の順）と、デザインシステムを名指せば `screen-items.csv` の最後の `部品`。

    外部の profile が `screen-items.csv` に `部品` を足していれば、同じ名前の列が 2 つになるので Stop（`check` と `write-screens.py` の `init` が使う）。
    入力の形と選択肢の列（#1811）・押すと出すまとまりの列（#1812）・出す利用者の列（#1813）と同じ名前を足していれば、`init`（`init=True`。core の任意の列を入れるので 2 つになる）だけ Stop。
    検査は止めず、その案件の見出し行の同じ名前の列を外部の profile の列と読む（`input_columns_taken`・`reveal_column_taken`・`viewer_column_taken`。前の案件の結果を変えない）。
    """
    added = {path: list((external or {}).get(path, [])) for path in TABLES}
    clash = input_columns_taken(external) if init else []
    if clash:  # 入力の形と選択肢（#1811）は core の任意の列——外部の profile が同じ名前を足せば、どちらの列か決まらない
        raise Stop(f"外部の profile が {ITEMS.rsplit('/', 1)[1]} に足す列 {'・'.join(clash)} が、core の任意の列（{'・'.join(INPUT_COLUMNS)}）と重なる")
    clash = reveal_column_taken(external) if init else []
    if clash:  # 押すと出すまとまり（#1812）も core の任意の列——同じ形
        raise Stop(f"外部の profile が {TRANSITIONS.rsplit('/', 1)[1]} に足す列 {REVEAL_COLUMN} が、core の任意の列（{REVEAL_COLUMN}）と重なる")
    clash = viewer_column_taken(external) if init else []
    if clash:  # 出す利用者（#1813）も core の任意の列——同じ形
        raise Stop(f"外部の profile が {ITEMS.rsplit('/', 1)[1]} に足す列 {VIEWER_COLUMN} が、core の任意の列（{VIEWER_COLUMN}）と重なる")
    if design:
        if COMPONENT_COLUMN in added[ITEMS]:
            raise Stop(f"外部の profile が {ITEMS.rsplit('/', 1)[1]} に列 {COMPONENT_COLUMN} を足していて、{design.label} の列 {COMPONENT_COLUMN} と重なる")
        added[ITEMS].append(COMPONENT_COLUMN)
    return added


def breaks_line(text: str) -> bool:
    """改行・制御文字（カテゴリ C）・行の区切り（U+2028・U+2029）があるか——パターンの答え（#1612）の起票の候補の行を割る。"""
    return any(unicodedata.category(ch)[0] == "C" or unicodedata.category(ch) in LINE_BREAKING for ch in text)


def mask_undecided(text: str) -> str:
    """`N/A。実現方式が未定` を伏せた文字列（NFKC。長さは正規化の後のまま）——未決定の印に数えない。"""
    return PROFILE_UNDECIDED.sub(lambda m: "\0" * len(m.group(0)), unicodedata.normalize("NFKC", text))


def bare_not_applicable(content: str) -> bool:
    """`N/A` だけで理由が無いか（強調・コード・箇条書き・引用の印は外して見る）。"""
    return NOT_APPLICABLE.fullmatch(DECORATION.sub("", LIST_MARK.sub("", content)).strip()) is not None


def plain_sentence(text: str) -> str:
    """文の飾り（箇条書き・引用・強調・コードの印）と、頭の `N/A`・終わりの句読点を外した文（#1603）。"""
    plain = DECORATION.sub("", LIST_MARK.sub("", text)).strip()
    head = NOT_APPLICABLE.match(plain)
    if head:
        if head.group(0).rstrip().endswith("(") and plain.endswith(")"):  # `N/A（…）` の開き括弧は N/A と一緒に外した
            plain = plain[:-1]
        plain = plain[head.end():]
    plain = plain.strip().rstrip(".．:：、 \t").strip()
    if plain.startswith("(") and plain.endswith(")"):  # 括弧で包んだ文（NFKC の後なので半角）
        plain = plain[1:-1].strip().rstrip(".．:：、 \t").strip()
    return plain


def points_to(sentence: str, names: list[str]) -> bool:
    """親を指す文か——親の画面ID・仕様書のファイル名・`PARENT_WORDS` のどれかを含み、`POINTER_ENDINGS` のどれかで終わる（#1603）。"""
    return sentence.endswith(POINTER_ENDINGS) and any(
        re.search(rf"(?<![A-Za-z0-9-]){re.escape(name)}(?![A-Za-z0-9-])", sentence) for name in names)


def undecided_profile(text: str) -> bool:
    """`N/A。実現方式が未定` で始まるか（強調・箇条書きの印は外して見る）。"""
    plain = LIST_MARK.sub("", unicodedata.normalize("NFKC", text)).strip().lstrip("*_`~")
    return PROFILE_UNDECIDED.match(plain) is not None


class Stop(Exception):
    """検査の前に止める（4）。"""


class LayerRule(Stop):
    """外部の profile の画面の層を読めたが、行が決まりに合わない（4）——読めないのとは分ける（#1582）。
    層のファイルの中身が決まりに合わない（spec-loop の `read_layer` の `LayerContent`——ID が 2 行・列の数など。#1589）のと、
    profile の中身が決まりに合わない（spec-loop の `ProfileContent`——`profile.csv` の中身・`ファイル` の当たり先・形式の版が読めない形か下限より下。#1597）のも、これにする。

    同じ外部の profile を名指し直しても止まるので、`write-screens.py` の `hint` と引数を省いた `init` が案内を言い分けるのに使う。終了コードと文言は `Stop` と同じ。
    """


class Unreadable(Exception):
    """判定していない（2）。"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_version(text: object) -> tuple[int, int, int] | None:
    if not isinstance(text, str):
        return None
    match = re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", text)
    return tuple(int(part) for part in match.groups()) if match else None


def manifest(root: Path) -> dict | None:
    try:
        data = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def is_spec_loop(root: Path) -> bool:
    data = manifest(root)
    return data is not None and data.get("name") == SPEC_LOOP_NAME


def installed_spec_loop(docs: Path) -> Path | None:
    """プラグインのキャッシュの形（`<config>/plugins/cache/<マーケットプレイス>/screen-spec/<版>/`）のとき、
    `installed_plugins.json` が名指しする同じマーケットプレイスの spec-loop を返す。形が違う・読めない・1 つに決まらなければ None。"""
    if PLUGIN_ROOT.parent.name != "screen-spec":
        return None
    market = PLUGIN_ROOT.parent.parent.name
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        data = json.loads((config / INSTALLED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    entries = data.get("plugins", {}).get(f"{SPEC_LOOP_NAME}@{market}") if isinstance(data, dict) and isinstance(data.get("plugins"), dict) else None
    if not isinstance(entries, list):
        return None
    here = docs.resolve()
    project = [e for e in entries if isinstance(e, dict) and e.get("scope") == "project" and isinstance(e.get("projectPath"), str)
               and (here == Path(e["projectPath"]) or Path(e["projectPath"]) in here.parents)]
    user = [e for e in entries if isinstance(e, dict) and e.get("scope") == "user"]
    chosen = project if project else user
    if len(chosen) != 1 or not isinstance(chosen[0].get("installPath"), str):
        return None
    return Path(chosen[0]["installPath"])


def find_spec_loop(named: str | None, docs: Path) -> Path:
    """`references/spec-loop.md` の「spec-loop の見つけ方」の順に探す。名指しされたものが spec-loop でなければ、ほかを探さずに止める。"""
    for source, value in (("--spec-loop", named), (SPEC_LOOP_ENV, os.environ.get(SPEC_LOOP_ENV) or None)):
        if value is not None:
            root = Path(value)
            if not is_spec_loop(root):
                raise Stop(f"{source} が指す {root} は spec-loop のプラグインの根でない（.claude-plugin/plugin.json の name が spec-loop でない・読めない）")
            return root
    sibling = PLUGIN_ROOT.parent / SPEC_LOOP_NAME
    if is_spec_loop(sibling):
        return sibling
    cached = installed_spec_loop(docs)
    if cached is not None and is_spec_loop(cached):
        return cached
    raise Stop(f"spec-loop が見つからない——--spec-loop <spec-loop のプラグインの根> か環境変数 {SPEC_LOOP_ENV} で渡す")


def check_version(root: Path) -> str:
    version = parse_version((manifest(root) or {}).get("version"))
    shown = ".".join(map(str, version)) if version else None
    if version is None:
        raise Stop(f"{root}: spec-loop の版が読めない（.claude-plugin/plugin.json の version）")
    if not (SPEC_LOOP_MIN <= version < SPEC_LOOP_BELOW):
        raise Stop(f"spec-loop の版 {shown}（{root}）は対応の範囲の外——"
                   f"{'.'.join(map(str, SPEC_LOOP_MIN))} 以上 {'.'.join(map(str, SPEC_LOOP_BELOW))} 未満（references/spec-loop.md）")
    return shown


class Report:
    def __init__(self) -> None:
        self.violations: list[str] = []
        self.undecided: list[str] = []
        self.empty: list[str] = []
        self.warnings: list[str] = []
        self.candidates: list[str] = []

    def lines(self) -> list[str]:
        out = [f"違反: {m}" for m in self.violations]
        out += [f"必須の欄が空: {m}" for m in self.empty]
        out += [f"未決定: {m}" for m in self.undecided]
        out += [f"警告: {m}" for m in self.warnings]
        out += [f"起票の候補: {m}" for m in self.candidates]
        out.append(f"違反 {len(self.violations)} 件・必須の欄が空 {len(self.empty)} 件・未決定 {len(self.undecided)} 件・"
                   f"警告 {len(self.warnings)} 件・起票の候補 {len(self.candidates)} 件")
        return out

    def code(self) -> int:
        if self.violations:
            return 1
        return 3 if self.undecided or self.empty else 0


class External:
    """外部の profile の画面の層を、screen-spec の言葉に読み替えたもの（`references/profiles.md` の「外部の profile」）。"""

    def __init__(self, repo: str, name: str, tag: str, source: str) -> None:
        self.repo = repo
        self.name = name
        self.tag = tag
        self.source = source
        self.columns: dict[str, list[str]] = {path: [] for path in TABLES}  # 足す列（宣言の順）
        self.vocab: dict[str, dict[str, list[str]]] = {}  # 表 → 列 → 語彙（宣言の順）
        self.defaults: dict[tuple[str, str], tuple[str, str]] = {}  # (列, 種別) → (既定の値, 行の ID)
        self.answers: dict[tuple[str, str], tuple[str, str, str]] = {}  # (項目, 起票する表) → (行の ID, 要約, リンク)（宣言の順）
        self.clone: Path | None = None  # 読んだ clone とタグのコミット——組み合わせの層を読む（#1612）
        self.commit: str | None = None

    @property
    def label(self) -> str:
        return f"外部の profile {self.repo} の {self.name}（タグ {self.tag}）"


class Design:
    """デザインシステムの部品の層を、項目の `部品` の語彙に読み替えたもの（`references/design-system.md`。#1606）。"""

    def __init__(self, repo: str, name: str, tag: str, source: str) -> None:
        self.repo = repo
        self.name = name
        self.tag = tag
        self.source = source
        self.ids: set[str] = set()  # 層の `ID`（部品ID）
        self.names: set[str] = set()  # 層の `名前`
        self.rows: dict[str, dict[str, str]] = {}  # 層の行（ID → 列 → 値。層の順）——モックが `項目の種類` で描き方を引く（#1614）
        self.clone: Path | None = None  # 読んだ clone とタグのコミット——パターンの層と描画キットを読む（#1612・#1614）
        self.commit: str | None = None

    @property
    def label(self) -> str:
        return f"デザインシステム {self.repo} の {self.name}（タグ {self.tag}）"


class RoleMatrix:
    """権限一覧（spec-loop の `requirements/roles.csv`）の読み——見出しのロール（決まったもの・左から・重なりを除く）と、操作 → `不可` のロール（#1813）。"""

    def __init__(self, roles: list[str], denied: dict[str, set[str]], unsure: bool) -> None:
        self.roles = roles
        self.denied = denied
        self.unsure = unsure  # 見出しのロール名に未決定の印がある


class Checker:
    def __init__(self, spec_loop: Path, docs: Path, upto: int | None) -> None:
        scripts = spec_loop / "scripts"
        self.scripts = scripts
        try:
            self.versions = _load("merge_versions", scripts / "merge-versions.py")
            self.design = _load("check_design_csv", scripts / "check-design-csv.py")
        except (OSError, SyntaxError, ImportError) as e:
            raise Stop(f"{scripts}: spec-loop のスクリプトを読み込めない（{e}）") from None
        self.qa = self.versions.qa
        self.find_markers = self.design.spec_exit.find_markers
        # 番号の形は spec-loop の `check-qa-csv.py` の `NUMBER`・`INTERNAL_NUMBER`（名前の付いたグループは 2 つを並べると重なるので外す）
        shapes = "|".join(re.sub(r"\(\?P<[^>]+>", "(?:", p.pattern) for p in (self.qa.NUMBER, self.qa.INTERNAL_NUMBER))
        self.qa_number = re.compile(rf"(?<![A-Za-z0-9-])(?:{shapes})(?![0-9])")
        self.feature_number = re.compile(rf"(?<![A-Za-z0-9-]){re.escape(self.design.ID_PREFIX[self.design.FEATURES])}[0-9]{{3,}}(?![0-9])")
        self.docs = docs
        self.upto = upto
        self.report = Report()
        self.undecided_cells: set[tuple[str, str, str]] = set()  # 印のあったセル（表のパス, 鍵, 列）
        self.profile: str | None = UNSET
        self.columns = dict(COLUMNS)
        self.inputs_taken = False  # 外部の profile が入力の形・選択肢と同じ名前の列を足すか（#1811）
        self.reveal_taken = False  # 同じく押すと出すまとまり（#1812）
        self.viewer_taken = False  # 同じく出す利用者（#1813）
        self.viewers: RoleMatrix | None = None
        self.patterns: list[tuple[str, str, str, str]] = []  # 組み合わせが合ったときのパターンの答え (項目, パターンの ID, 要約, リンク)（#1612）
        self.pattern_label = ""

    # ---- 読む

    def merged(self):
        try:
            problems, versions, whole, _ = self.versions.merge(self.docs, self.upto)
        except self.versions.Unreadable as e:
            raise Unreadable(str(e)) from None
        return problems, versions, whole

    def text(self, whole, path: str) -> str | None:
        if path not in whole.files:
            return None
        try:
            return whole.files[path].decode("utf-8-sig")
        except UnicodeDecodeError:
            raise Unreadable(f"{path}: UTF-8 で読めない") from None

    def column(self, whole, path: str, name: str | None) -> set[str] | None:
        """成果物の表の 1 つの列の値。`name` が None なら 1 列目。表が無ければ None。"""
        text = self.text(whole, path)
        if text is None:
            return None
        try:
            rows = list(csv.reader(io.StringIO(text, newline="")))
        except csv.Error as e:
            raise Unreadable(f"{path}: CSV として読めない（{e}）") from None
        if not rows:
            return set()
        at = 0 if name is None else (rows[0].index(name) if name in rows[0] else None)
        if at is None:
            return set()
        return {row[at].strip() for row in rows[1:] if len(row) > at and row[at].strip()}

    def removed_qa(self, versions) -> set[str]:
        removed: set[str] = set()
        for _, root in versions[:self.upto]:
            path = root / self.versions.REMOVED
            if path.is_file():
                for _, kind, target in self.versions.read_removed(path, []):
                    if kind == self.versions.KIND_QA:
                        removed.add(target)
        return removed

    # ---- 1 つのセル・1 つの行

    def marked(self, where: str, value: str) -> bool:
        """未決定の印があれば数えて True。`⚠` だけなら警告する。"""
        hits = self.find_markers(mask_undecided(value))
        if hits:
            for _, marker in hits:
                self.report.undecided.append(f"{where}: 未決定の印 {marker!r}")
            if not self.qa_number.search(value):
                self.report.candidates.append(f"{where}: {value.strip()}")
            return True
        if any(sign in value for sign in WARNING_SIGNS):
            self.report.warnings.append(f"{where}: ⚠️ だけで未決定の印が無い（未決定なら印と Q&A の番号を書く）")
        return False

    def references(self, where: str, value: str) -> None:
        for match in self.qa_number.finditer(value):
            number = match.group(0)
            row = self.all_qa.get(number)
            if row is None:
                if number in self.removed:
                    self.report.warnings.append(f"{where}: removed.csv で消した Q&A {number} を指す（反映を確かめる）")
                else:
                    self.report.violations.append(f"{where}: Q&A {number} が Q&A 表に無い")
            elif row.get("回答") != self.qa.NO_ANSWER:
                self.report.warnings.append(f"{where}: Q&A {number} は回答がある（反映を確かめる）")

    def cells(self, path: str, key: str, row: dict[str, str]) -> dict[str, str]:
        """印の無いセルの値（前後の空白を除く）。印のあるセルは値の決まりに当てないので入れない。空の必須の欄は数える。"""
        decided = {}
        for name in self.columns[path]:
            value = row[name]
            where = f"{path} {key} {name}"
            if self.marked(where, value):
                self.references(where, value)  # 印に添えた Q&A の番号も Q&A 表に在ること
                self.undecided_cells.add((path, key, name))
                continue
            decided[name] = value.strip()
            if not decided[name] and name not in MAY_BE_EMPTY[path] and name in COLUMNS[path]:
                self.report.empty.append(where)
        if "根拠" in decided:
            self.references(f"{path} {key} 根拠", decided["根拠"])
            for match in self.feature_number.finditer(decided["根拠"]):
                self.listed(f"{path} {key} 根拠", match.group(0), self.features, self.design.FEATURES, "機能")
        return decided

    def listed(self, where: str, value: str, known: set[str] | None, table: str, what: str) -> None:
        if known is None:
            self.report.violations.append(f"{where}: {what} {value} を指すが {table} が無い")
        elif value not in known:
            self.report.violations.append(f"{where}: {what} {value} が {table} に無い")

    def one_of(self, where: str, value: str | None, allowed: tuple[str, ...], what: str) -> bool:
        if value is None or value == "":
            return False
        if value not in allowed:
            self.report.violations.append(f"{where}: {what} {value!r} は決まった値（{'・'.join(allowed)}）でない")
            return False
        return True

    def must_be_empty(self, where: str, value: str | None, why: str) -> None:
        if value:
            self.report.violations.append(f"{where}: {why}には書かない（{value!r}）")

    # ---- 表

    def check(self) -> int:
        problems, versions, whole = self.merged()
        if problems:
            for problem in problems:
                self.report.violations.append(f"版の重ね合わせ: {problem}")
            return self.finish()
        placed = [path for path in TABLES if path in whole.headers]
        if not placed:
            print("画面の表が無い（requirements/screens/data/ に 3 つの表のどれも無い）——検査するものが無い")
            return 0
        self.profile = self.read_profile(whole)
        # UI モックの見せ方（#1807）——値の誤りは、モックを作る前にここで違反にする。表の検査を止めないよう、違反に足すのは最後（列にも行にも効かない設定）
        _, explain_problem = self.explain_setting(whole)
        frame, frame_problems = self.frame_setting(whole)  # 外枠（#1810）——同じく最後に違反に足す

        def finish() -> int:
            if explain_problem:
                self.report.violations.append(explain_problem)
            self.report.violations.extend(frame_problems)
            return self.finish()

        external = self.read_external(whole)
        if external is False:
            return finish()
        design = self.read_design(whole)
        if design is False:
            return finish()
        if external and design:
            self.check_pairing(external, design)
        extra = PROFILES[self.profile]["columns"] if self.profile in PROFILES else {}
        added = added_columns(external.columns if external else None, design)
        # 外部の profile が入力の形・選択肢と同じ名前の列を足していれば、その列は外部の profile の列（core の任意の列の組と読まない——#1811 より前と同じ結果）
        self.inputs_taken = bool(external and input_columns_taken(external.columns))
        self.reveal_taken = bool(external and reveal_column_taken(external.columns))  # 押すと出すまとまり（#1812）も同じ形
        self.viewer_taken = bool(external and viewer_column_taken(external.columns))  # 出す利用者（#1813）も同じ形
        # 外部の profile が足す列と同じ名前の任意の列の組は core の列と読まない（`core_columns` の `taken`）
        self.columns = {path: core_columns(path, whole.headers.get(path), external.columns.get(path, []) if external else ())
                        + extra.get(path, []) + added.get(path, [])
                        for path in TABLES}
        for path in TABLES:
            if path not in whole.headers:
                self.report.violations.append(f"{path}: 表が無い（3 つの表は揃えて置く。行が無くても見出し行は置く）")
            elif whole.headers[path] != self.columns[path]:
                parts = ([f"profile {self.profile} の列"] if extra.get(path) else []) + ([f"{external.label} の列"] if external and external.columns.get(path) else [])
                parts += [f"{design.label} の列 {COMPONENT_COLUMN}"] if design and path == ITEMS else []
                shown = f"決まり（{'・'.join(parts)}を足した）" if parts else "決まり"
                self.report.violations.append(f"{path}:1: 見出し行が{shown}（{','.join(self.columns[path])}）と違う: {','.join(whole.headers[path])}")
        if self.report.violations:
            return finish()

        self.all_qa = {**whole.qa, **whole.internal}
        self.removed = self.removed_qa(versions)
        self.features = self.column(whole, self.design.FEATURES, "id")
        self.reports = self.column(whole, self.design.REPORTS, "id")
        self.roles = self.column(whole, self.design.ROLES, None)
        self.viewers = self.role_matrix(whole)  # 出す利用者（#1813）の照らし先——権限一覧の見出しのロール

        screens = {k: self.cells(SCREENS, k, row) for k, row in whole.tables[SCREENS].items()}
        items = {k: self.cells(ITEMS, k, row) for k, row in whole.tables[ITEMS].items()}
        transitions = {k: self.cells(TRANSITIONS, k, row) for k, row in whole.tables[TRANSITIONS].items()}

        for (a, keys_a), (b, keys_b) in ((("画面", screens), ("項目", items)), (("画面", screens), ("遷移", transitions)),
                                          (("項目", items), ("遷移", transitions))):
            for key in sorted(set(keys_a) & set(keys_b)):
                self.report.violations.append(f"{a}と{b}の番号 {key} が重なる（表をまたいでも重ねない）")

        self.check_screens(screens)
        self.check_items(screens, items)
        self.check_transitions(screens, items, transitions)
        self.check_reach(screens, transitions)
        self.check_profile_cells(screens, transitions)
        if external:
            self.check_external(external, whole, {SCREENS: screens, ITEMS: items, TRANSITIONS: transitions})
        if design:
            self.check_design(design, items)
        self.check_prose(whole, screens)
        self.check_frame(frame, whole)
        return finish()

    def check_frame(self, frame: dict, whole) -> None:
        """外枠（#1810）——外枠を描く画面に無いメニューの項目と、何も指さない設定を警告に出す（止めない。`references/mock.md` の「外枠（#1810）」）。"""
        if not frame:
            return
        screens = list(whole.tables[SCREENS].values())
        items = list(whole.tables[ITEMS].values())
        known = {(row.get("画面ID") or "").strip() for row in screens}
        groups = {(row.get("まとまり") or "").strip() for row in items}
        for group in frame.get(FRAME_KEY, []):
            if group not in groups:
                self.report.warnings.append(f"{SETTINGS} {FRAME_KEY}: まとまり {group!r} の項目が {ITEMS} に無い")
        named = [(CARD_KEY, key) for key in frame.get(CARD_KEY, [])]
        for setting in (SELECTED_KEY, PRODUCT_KEY):
            named += [(setting, key) for key in frame.get(setting, {})]
        named += [(SELECTED_KEY, key) for key in frame.get(SELECTED_KEY, {}).values()]
        for setting, key in named:
            if key not in known:
                self.report.warnings.append(f"{SETTINGS} {setting}: 画面 {key} が画面の表に無い")
        for key, group, name in frame_missing(frame, screens, items):
            self.report.warnings.append(f"{ITEMS}: 画面 {key} に外枠 {group!r} の項目 {name!r} が無い"
                                        "（外枠はどの画面にも同じ項目を出す——モックは欠けた位置に印を描く）")

    # ---- 外部の profile（`references/profiles.md` の「外部の profile」。#1458）

    def named_setting(self, whole, key: str) -> tuple[str, str, str] | None | bool:
        """`settings.csv` の `外部の profile`・`デザインシステム`（`key`）の行。無い・値が空なら None、形が違えば違反を出して False。"""
        text = self.text(whole, SETTINGS)
        if text is None:
            return None
        rows = list(csv.reader(io.StringIO(text, newline="")))  # 読めないことは read_profile が先に見ている
        if not rows or [cell.strip() for cell in rows[0]] != SETTINGS_COLUMNS:
            return None  # 見出し行の違反は read_profile が出している
        values = [row[1].strip() if len(row) > 1 else "" for row in rows[1:] if row and row[0].strip() == key]
        if not values:
            return None
        if len(values) >= 2 and any(values):  # 値のある行があれば、空の行も数える。空の行だけなら使わない（周の前と同じ）
            self.report.violations.append(f"{SETTINGS} {key}: 行が {len(values)} つある（案件に 1 つまで）")
            return False
        if not values[0]:
            return None
        parts = values[0].split()
        if len(parts) != 3 or not EXTERNAL_REPO.fullmatch(parts[0]):
            self.report.violations.append(f"{SETTINGS} {key}: {values[0]!r} は `<持ち主>/<リポジトリ> <名前> <タグ>` の形でない")
            return False
        return parts[0], parts[1], parts[2]

    def explain_setting(self, whole) -> tuple[str | None, str | None]:
        """`settings.csv` の `説明の既定`（#1807）の値と、決まりに反するときの理由。UI モックの生成器（`build-mock.py`）も同じこれで読む。
        行が無い・値が空・設定が無い・見出し行が違う（`read_profile` が違反を出す）なら値は None（`開く`）。
        値のある行があれば空の行も数え（`named_setting` と同じ）、2 つ以上か `開く`・`閉じる` のほかなら理由を返す。"""
        text = self.text(whole, SETTINGS)
        if text is None:
            return None, None
        rows = list(csv.reader(io.StringIO(text, newline="")))  # 読めないことは read_profile が先に見ている
        if not rows or [cell.strip() for cell in rows[0]] != SETTINGS_COLUMNS:
            return None, None
        values = [row[1].strip() if len(row) > 1 else "" for row in rows[1:] if row and row[0].strip() == EXPLAIN_KEY]
        if len(values) >= 2 and any(values):
            return None, f"{SETTINGS} {EXPLAIN_KEY}: 行が {len(values)} つある（案件に 1 つまで）"
        if not values or not values[0]:
            return None, None
        if values[0] not in EXPLAIN_VALUES:
            return None, f"{SETTINGS} {EXPLAIN_KEY}: {values[0]!r} は {'・'.join(EXPLAIN_VALUES)} のどちらでもない"
        return values[0], None

    def frame_setting(self, whole) -> tuple[dict, list[str]]:
        """`settings.csv` の外枠の行（#1810。`FRAME_KEYS`）と、決まりに反するときの理由の並び。UI モックの生成器（`build-mock.py`）も同じこれで読む。
        値のある行だけを返す（`外枠`・`外枠の下`・`主ボタン`・`中央のカード` は要素の並び、`外枠のまとめ` は組の並び、`選択中の対応`・`製品の画面` は左 → 右の辞書）。
        行が 2 つ以上（値のある行があれば空の行も数える）・空の要素・同じ要素・組の形でない・組の左右が同じ（`外枠のまとめ`・`選択中の対応`）・
        組の左が 2 つ・外枠の中の指定（`FRAME_NEEDS`）があって `外枠` の行が無いなら理由を返し、値は空にする。設定が無い・見出し行が違う（`read_profile` が違反を出す）なら空。"""
        text = self.text(whole, SETTINGS)
        if text is None:
            return {}, []
        rows = list(csv.reader(io.StringIO(text, newline="")))  # 読めないことは read_profile が先に見ている
        if not rows or [cell.strip() for cell in rows[0]] != SETTINGS_COLUMNS:
            return {}, []
        frame: dict = {}
        problems: list[str] = []
        for key in FRAME_KEYS:
            values = [row[1].strip() if len(row) > 1 else "" for row in rows[1:] if row and row[0].strip() == key]
            where = f"{SETTINGS} {key}"
            if len(values) >= 2 and any(values):
                problems.append(f"{where}: 行が {len(values)} つある（案件に 1 つまで）")
                continue
            if not values or not values[0]:
                continue
            parts = [part.strip() for part in values[0].split(SEPARATOR)]
            if not all(parts):
                problems.append(f"{where}: {values[0]!r} に空の要素がある（要素は {SEPARATOR} で区切る）")
                continue
            if len(set(parts)) != len(parts):
                problems.append(f"{where}: {values[0]!r} に同じ要素が 2 つある")
                continue
            mark = FRAME_PAIRS.get(key)
            if mark is None:
                frame[key] = parts
                continue
            pairs = [[side.strip() for side in part.split(mark)] for part in parts]
            if any(len(pair) != 2 or not all(pair) or (key != PRODUCT_KEY and pair[0] == pair[1]) for pair in pairs):
                problems.append(f"{where}: {values[0]!r} は `<左>{mark}<右>`（左右は空でない{'' if key == PRODUCT_KEY else '・左右が違う'}）を {SEPARATOR} で区切った形でない")
                continue
            lefts = [pair[0] for pair in pairs] + ([pair[1] for pair in pairs] if key == FRAME_MERGE_KEY else [])
            if len(set(lefts)) != len(lefts):
                problems.append(f"{where}: {values[0]!r} で同じ{'項目名' if key == FRAME_MERGE_KEY else '画面ID'}が 2 つの組にある")
                continue
            frame[key] = pairs if key == FRAME_MERGE_KEY else dict(pairs)
        needs = [key for key in FRAME_NEEDS if key in frame]
        if needs and FRAME_KEY not in frame and not any(p.startswith(f"{SETTINGS} {FRAME_KEY}:") for p in problems):
            problems.append(f"{SETTINGS} {'・'.join(needs)}: {FRAME_KEY} の行が無い（外枠の中の指定は、外枠のまとまりを名指してから書く）")
        return ({} if problems else frame), problems

    def external_setting(self, whole) -> tuple[str, str, str] | None | bool:
        return self.named_setting(whole, EXTERNAL_KEY)

    def named(self, whole, key: str) -> bool:
        """`settings.csv` に `key` の行が値つきで在るか——形は見ない（`add`・モックが `header_accepts` に渡す。形の違反は検査が出す）。"""
        try:
            text = self.text(whole, SETTINGS)
            rows = list(csv.reader(io.StringIO(text or "", newline="")))
        except (Unreadable, csv.Error):
            return False
        return any(len(row) > 1 and row[0].strip() == key and row[1].strip() for row in rows[1:])

    def external_module(self, what: str):
        """spec-loop の `external-profile.py`（外部の profile とデザインシステムを読む——写さない）。無い・読み込めなければ Stop。"""
        path = self.scripts / EXTERNAL_SCRIPT
        if not path.is_file():
            raise Stop(f"{SETTINGS} が{what}名指しているが、spec-loop に {EXTERNAL_SCRIPT} が無い（spec-loop の版が古い）")
        try:
            return _load("spec_loop_external_profile", path)
        except (OSError, SyntaxError, ImportError) as e:
            raise Stop(f"{path}: 読み込めない（{e}）") from None

    # ---- デザインシステム（`references/design-system.md`。#1606）

    def read_design(self, whole) -> Design | None | bool:
        """名指したデザインシステムの部品の層を読む。無ければ None、設定の形が違えば False（違反は出した）、読めなければ Stop。"""
        setting = self.named_setting(whole, DESIGN_KEY)
        if setting is None or setting is False:
            return setting
        design = self.load_design(*setting)
        if not RELEASE_TAG.fullmatch(design.tag):
            self.report.warnings.append(f"{SETTINGS} {DESIGN_KEY}: タグ {design.tag!r} は release-v<n> の形でない"
                                        "（リリースした版を名指す——作業中の版は承認の前の中身）")
        print(f"{design.label}（{design.source}）の部品で、項目の {COMPONENT_COLUMN} を照らす")
        return design

    def load_design(self, repo: str, name: str, tag: str) -> Design:
        """名指したデザインシステムの索引の層 `部品` を読む。読めない・層の後ろの列が決まりと違えば Stop。

        `settings.csv` の行に依らない——`write-screens.py` の `init` が、書く前に読めるかを確かめるためにも読み込む。
        """
        ext = self.external_module("デザインシステムを")
        design = Design(repo, name, tag, "")
        try:
            clone, design.source = ext.find_clone(repo, project=self.docs.resolve().parent)
            commit = ext.resolve_tag(clone, tag)
            layer = ext.read_layer(clone, commit, name, DESIGN_LAYER, *DESIGN_RANGE)
            # 見出しは空でない最初の行——spec-loop の `read_layer` と同じ読み方（空の行を飛ばす）
            heads = [next((r for r in csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline="")) if r), [])
                     for path in layer.files]
        except (ext.Undetermined, ext.LayerMissing) as e:  # 中身の欠陥（ProfileContent・LayerContent）も同じに止める——行の決まりは持たない
            raise Stop(f"{design.label} を読めない: {e}") from None
        except Exception as e:  # noqa: BLE001 — git が無い・パスが読めないなど。デザインシステムを外して検査を続けない
            raise Stop(f"{design.label} を読めない: {type(e).__name__}: {e}") from None
        for path, head in zip(layer.files, heads):
            if tuple(head[len(ext.LAYER_HEAD):]) != DESIGN_COLUMNS:
                raise Stop(f"{design.label} を読めない: {path} の先頭の 3 列の後ろが `{','.join(DESIGN_COLUMNS)}` でない: "
                           f"{','.join(head[len(ext.LAYER_HEAD):])}")
        design.clone, design.commit = clone, commit
        design.rows = dict(layer.rows)
        for rid, row in layer.rows.items():
            design.ids.add(rid)
            if row[DESIGN_NAME].strip():
                design.names.add(row[DESIGN_NAME].strip())
        return design

    def check_design(self, design: Design, items: dict[str, dict[str, str]]) -> None:
        """項目の `部品` が、層の `ID` か `名前` のどれかであること。空・印のあるセルは当てない（`cells` が印のセルを外している）。"""
        for key, row in items.items():
            value = row.get(COMPONENT_COLUMN)
            if value and value not in design.ids and value not in design.names:
                self.report.violations.append(f"{ITEMS} {key} {COMPONENT_COLUMN}: {value!r} は {design.label} の部品（ID か名前）に無い")

    # ---- UI プロファイルとの組み合わせ（`references/design-system.md` の「UI プロファイルとの組み合わせ」。#1612）

    def optional_layer(self, ext, clone, commit, name: str, layer: str, rng: tuple[str, str], columns: tuple[str, ...], label: str):
        """任意の層を読む。無ければ None。読めなければ Stop、中身の欠陥と先頭の 3 列の後ろの違いは LayerRule。"""
        try:
            found = ext.read_layer(clone, commit, name, layer, *rng)
            heads = []
            for path in found.files:  # 見出しは空でない最初の行（spec-loop の `read_layer` と同じ読み方）
                lines = [r for r in csv.reader(io.StringIO(ext.read_blob(clone, commit, path).decode("utf-8-sig"), newline="")) if r]
                heads.append(lines[0] if lines else [])
        except ext.LayerMissing:
            return None
        except getattr(ext, "ProfileContent", ()) as e:  # 中身の欠陥（LayerContent を含む）——名指し直しても止まる。古い spec-loop では下の Undetermined
            raise LayerRule(f"{label} の層 {layer} を読めない: {e}") from None
        except ext.Undetermined as e:
            raise Stop(f"{label} の層 {layer} を読めない: {e}") from None
        except Exception as e:  # noqa: BLE001 — git が無い・パスが読めないなど。組み合わせを外して検査を続けない
            raise Stop(f"{label} の層 {layer} を読めない: {type(e).__name__}: {e}") from None
        for path, head in zip(found.files, heads):
            if tuple(head[len(ext.LAYER_HEAD):]) != columns:
                raise LayerRule(f"{label} の層 {layer} を読めない: {path} の先頭の 3 列の後ろが `{','.join(columns)}` でない: "
                                f"{','.join(head[len(ext.LAYER_HEAD):])}")
        return found

    def check_pairing(self, external: External, design: Design) -> None:
        """案件が外部の profile とデザインシステムを両方名指したとき、外部の profile の層 `デザインシステム`・`部品の対応` を照らし、
        合えばデザインシステムの層 `パターン` を既定の答えに読む。合わなければ Stop（検査の前に 4）。どちらの層も無ければ何もしない。"""
        ext = self.external_module("外部の profile を")
        label = external.label
        named = self.optional_layer(ext, external.clone, external.commit, external.name, PAIR_LAYER, PAIR_RANGE, PAIR_COLUMNS, label)
        mapping = self.optional_layer(ext, external.clone, external.commit, external.name, MAPPING_LAYER, MAPPING_RANGE, MAPPING_COLUMNS, label)
        if named is None:
            if mapping is not None:
                raise LayerRule(f"{label} に層 {MAPPING_LAYER} があるのに層 {PAIR_LAYER} が無い（何のデザインシステムの部品の対応かを決められない）")
            return
        if len(named.rows) != 1:
            raise LayerRule(f"{label} の層 {PAIR_LAYER} の行が {len(named.rows)} 行ある（1 行ちょうど）")
        (rid, row), = named.rows.items()
        repo, ds_name, low, high = (row[c].strip() for c in PAIR_COLUMNS)
        where = f"{label} の層 {PAIR_LAYER} の行 {rid}"
        if not BOUND.fullmatch(low) or (high and not BOUND.fullmatch(high)):
            raise LayerRule(f"{where}: 下限 {low!r}・上限 {high!r} は正の整数でない（上限は空でよい）")
        low_n, high_n = int(low), (int(high) if high else None)
        if high_n is not None and low_n >= high_n:
            raise LayerRule(f"{where}: 下限 {low} が上限 {high} より小さくない")
        if (repo, ds_name) != (design.repo, design.name):
            raise Stop(f"{where} が実装するのはデザインシステム {repo} の {ds_name} で、{SETTINGS} の {DESIGN_KEY}（{design.repo} の {design.name}）と違う")
        if RELEASE_TAG.fullmatch(design.tag) is None:
            raise Stop(f"{design.label}: タグ {design.tag!r} が release-v<n> の形でなく、{where} の範囲と照らせない")
        shown = f"release-v{low} 以上" + (f" release-v{high} 未満" if high else "（上限なし）")
        if not in_release_range(int(design.tag[len("release-v"):]), low_n, high_n):
            raise Stop(f"{design.label} は {where} の範囲（{shown}）の外")
        seen: set[tuple[str, ...]] = set()
        for mid, mrow in (mapping.rows.items() if mapping is not None else ()):
            at = f"{label} の層 {MAPPING_LAYER} の行 {mid}"
            pair = tuple(mrow[c].strip() for c in MAPPING_COLUMNS)
            if not all(pair):
                raise LayerRule(f"{at}: {'・'.join(MAPPING_COLUMNS)} のどれかが空")
            if pair in seen:
                raise LayerRule(f"{at}: 同じ組（{','.join(pair)}）が 2 行ある")
            seen.add(pair)
            if pair[0] not in design.ids and pair[0] not in design.names:
                raise LayerRule(f"{at}: 部品 {pair[0]!r} は {design.label} の部品（ID か名前）に無い")
        print(f"{label} は {design.label} を実装する（範囲 {shown}）")
        self.read_patterns(ext, design)

    def read_patterns(self, ext, design: Design) -> None:
        """デザインシステムの層 `パターン` の `screen-spec の項目` を、利用者が決める部分の既定の答えに読む（層が無ければ答えなし）。決まりに合わなければ Stop。"""
        layer = self.optional_layer(ext, design.clone, design.commit, design.name, PATTERN_LAYER, PATTERN_RANGE, PATTERN_COLUMNS, design.label)
        if layer is None or self.profile not in PROFILES:
            return
        deciders = PROFILES[self.profile]["deciders"]
        for pid, row in layer.rows.items():
            item = row[PATTERN_COLUMNS[0]].strip()
            if not item:
                continue
            where = f"{design.label} のパターン {pid}"
            summary, link = row["要約"].strip(), row["リンク"].strip()
            # 候補の行・止めた理由にそのまま出る欄（外部の profile の答えの行と同じ確かめ）。ID を先に見て、ID の止めた理由には ID を出さない
            for name, text in (("ID", pid), ("要約", summary), ("リンク", link), (PATTERN_COLUMNS[0], item)):
                place = f"{design.label} のパターンの行" if name == "ID" else where
                if breaks_line(text):
                    raise LayerRule(f"{place}: {name} に改行か制御文字がある（起票の候補の行に出せない）")
                if self.qa_number.search(text) is not None:
                    raise LayerRule(f"{place}: {name} に Q&A の番号の形がある（番号は振らない——候補に番号を出さない）")
            if item not in deciders:
                raise LayerRule(f"{where}: {PATTERN_COLUMNS[0]} {item!r} は profile {self.profile} の誰が決めるかの項目でない")
            if SHARED_QA not in deciders[item]:
                raise LayerRule(f"{where}: {item} を決めるのは {'・'.join(DECIDED_BY[t] for t in deciders[item])} で、"
                                f"{DECIDED_BY[SHARED_QA]}ではない（パターンは{DECIDED_BY[SHARED_QA]}が決める部分にだけ答える）")
            if summary == "":
                raise LayerRule(f"{where}: 要約が空（既定の答えの推奨にする 1 行）")
            if link == "":
                raise LayerRule(f"{where}: リンクが空")
            self.patterns.append((item, pid, summary, link))
        self.pattern_label = design.label

    def read_external(self, whole) -> External | None | bool:
        """外部の profile の画面の層を読む。無ければ None、設定の形が違えば False（違反は出した）、読めない・決まりに合わなければ Stop。"""
        setting = self.external_setting(whole)
        if setting is None or setting is False:
            return setting
        if self.profile is None:
            return False  # profile の行の違反は read_profile が出している
        external = self.load_external(*setting)
        print(f"{external.label}（{external.source}）を profile {self.profile} に重ねて検査する")
        return external

    def load_external(self, repo: str, name: str, tag: str) -> External:
        """名指した外部の profile の画面の層を読み、`self.profile` に重ねられるかと行の決まりを見る。読めない・決まりに合わなければ Stop。

        `settings.csv` の行に依らない——`write-screens.py` の `init` が、書く前に足す列を知るためにも読み込む（#1460）。
        """
        ext = self.external_module("外部の profile を")
        label = f"外部の profile {repo} の {name}（タグ {tag}）"
        try:
            clone, source = ext.find_clone(repo, project=self.docs.resolve().parent)
            commit = ext.resolve_tag(clone, tag)
            layer = ext.read_layer(clone, commit, name, EXTERNAL_LAYER, *EXTERNAL_RANGE)
        except getattr(ext, "ProfileContent", getattr(ext, "LayerContent", ())) as e:  # profile の中身の欠陥（#1589・#1597）——名指し直しても止まるので行の決まりと同じに分ける。古い spec-loop には無い
            raise LayerRule(f"{label} を読めない: {e}") from None
        except (ext.Undetermined, ext.LayerMissing) as e:
            raise Stop(f"{label} を読めない: {e}") from None
        except Exception as e:  # noqa: BLE001 — git が無い・パスが読めないなど。外部の profile を外して検査を続けない
            raise Stop(f"{label} を読めない: {type(e).__name__}: {e}") from None
        if self.profile not in PROFILES:
            raise Stop(f"{label}: {SETTINGS} の {PROFILE_KEY} が {self.profile!r} で、重ねる組み込みの profile が無い（{UNSET} には重ねられない）")
        if layer.base != self.profile:
            raise Stop(f"{label} の層 {EXTERNAL_LAYER} の 重ねる先 {layer.base!r} が {SETTINGS} の {PROFILE_KEY} {self.profile!r} と食い違う")
        external = External(repo, name, tag, source)
        external.clone, external.commit = clone, commit
        try:
            return self.check_layer(ext, layer, label, external)
        except Stop as e:  # 行の決まり（#1582）——読めないのと分けて名指す
            raise LayerRule(str(e)) from None

    def check_layer(self, ext, layer, label: str, external: External) -> External:
        """読めた画面の層の行を決まりに照らし、足す列・語彙・既定・答えを `external` に持つ。決まりに合わなければ Stop（`load_external` が LayerRule にする）。"""
        tables = {path.rsplit("/", 1)[1]: path for path in TABLES}
        builtin = PROFILES[self.profile]["columns"] if self.profile in PROFILES else {}
        uses: list[tuple[str, str, str]] = []  # (表, 列, 行の ID)——足した列を全部読んでから在るかを見る
        for rid, row in layer.rows.items():
            where = f"{label} の行 {rid}"
            if tuple(row)[len(ext.LAYER_HEAD):] != EXTERNAL_COLUMNS:
                raise Stop(f"{where}: 先頭の 3 列の後ろが `{','.join(EXTERNAL_COLUMNS)}` でない: {','.join(tuple(row)[len(ext.LAYER_HEAD):])}")
            kind, table, column, screen_kind, value = (row[c].strip() for c in EXTERNAL_COLUMNS)
            if kind == EXTERNAL_ANSWER:
                self.read_answer(external, rid, row, where)
                continue
            if table not in tables:
                raise Stop(f"{where}: 表 {table!r} は {'・'.join(tables)} のどれでもない")
            target = tables[table]
            if not column:
                raise Stop(f"{where}: 列が空")
            if kind == EXTERNAL_ADD:
                if column in COLUMNS[target] + builtin.get(target, []) + external.columns[target]:
                    raise Stop(f"{where}: 列 {column} は {table} に既に在る（足す列は重ねない）")
                external.columns[target].append(column)
            elif kind == EXTERNAL_VOCAB:
                if not value:
                    raise Stop(f"{where}: 語彙の値が空")
                external.vocab.setdefault(target, {}).setdefault(column, []).append(value)
                uses.append((target, column, rid))
            elif kind == EXTERNAL_DEFAULT:
                if target != SCREENS:
                    raise Stop(f"{where}: 既定は {SCREENS.rsplit('/', 1)[1]} の列にだけ書く（種別は画面の列）")
                if screen_kind not in SCREEN_KINDS:
                    raise Stop(f"{where}: 種別 {screen_kind!r} は決まった種別（{'・'.join(SCREEN_KINDS)}）でない")
                if not value:
                    raise Stop(f"{where}: 既定の値が空")
                if (column, screen_kind) in external.defaults:
                    raise Stop(f"{where}: 種別 {screen_kind} の列 {column} の既定が 2 行ある（{external.defaults[(column, screen_kind)][1]} と）")
                external.defaults[(column, screen_kind)] = (value, rid)
                uses.append((target, column, rid))
            else:
                raise Stop(f"{where}: 種類 {kind!r} は {'・'.join(EXTERNAL_KINDS)} のどれでもない")
        for target, column, rid in uses:
            if column not in COLUMNS[target] + builtin.get(target, []) + external.columns[target]:
                raise Stop(f"{label} の行 {rid}: 列 {column} は {target.rsplit('/', 1)[1]} に無い（core・profile {self.profile}・足した列のどれでもない）")
        # 決まった値の列の語彙が決まった値と 1 つも重ならなければ止める（#1581）——語彙の外の値も決まった値の外の値も違反で、
        # Q&A の根拠でも通らないので、その列にはどの値も書けない
        for column, fixed in SCREEN_FIXED.items():
            values = external.vocab.get(SCREENS, {}).get(column)
            if values is not None and not set(values) & set(fixed):
                ids = "・".join(r for r, row in layer.rows.items() if row["種類"].strip() == EXTERNAL_VOCAB
                                and tables.get(row["表"].strip()) == SCREENS and row["列"].strip() == column)
                raise Stop(f"{label} の行 {ids}: 列 {column} の語彙（{'・'.join(values)}）が決まった値（{'・'.join(fixed)}）と 1 つも重ならない"
                           "（その列にはどの値も書けない）")
        # 既定の値が、その列に書ける値でなければ止める（#1571）——書けない既定を持つ種別の画面は、どの値を書いても違反になる
        for (column, screen_kind), (value, rid) in external.defaults.items():
            where = f"{label} の行 {rid}"
            vocab = external.vocab.get(SCREENS, {}).get(column)
            if vocab is not None and value not in vocab:
                raise Stop(f"{where}: 種別 {screen_kind} の列 {column} の既定 {value!r} が {label} の語彙（{'・'.join(vocab)}）に無い")
            fixed = SCREEN_FIXED.get(column)
            if fixed is not None and value not in fixed:
                raise Stop(f"{where}: 種別 {screen_kind} の列 {column} の既定 {value!r} が決まった値（{'・'.join(fixed)}）に無い")
            if column == "種別" and value != screen_kind:
                raise Stop(f"{where}: 種別 {screen_kind} の列 種別 の既定 {value!r} が種別と違う（種別 {screen_kind} の画面の種別は {screen_kind} だけ）")
        return external

    def read_answer(self, external: External, rid: str, row: dict[str, str], where: str) -> None:
        """種類 `答え` の行（`references/profiles.md` の「既定の答え」。#1459）。誰が決めるかの項目と決める人の部分を確かめて持つ。決まりに合わなければ Stop。"""
        table, item, value = row["表"].strip(), row["列"].strip(), row["値"].strip()
        summary, link = row["要約"].strip(), row["リンク"].strip()
        # 候補の行・止めた理由にそのまま出る欄——改行・制御文字・行の区切り（U+2028・U+2029。`splitlines()` が割る）は出力の行を割り（別の行を作る）、
        # Q&A の番号の形は振っていない番号を出す。ID を先に見る（ほかの欄の止めた理由は ID を含む `where` で出す）
        for name, text in (("ID", rid), ("要約", summary), ("リンク", link), ("表", table), ("列", item), ("値", value)):
            at = f"{external.label} の答えの行" if name == "ID" else where  # ID は出さない（割れる・番号の形をそのまま出すことになる）
            if any(unicodedata.category(ch).startswith("C") or unicodedata.category(ch) in LINE_BREAKING for ch in text):
                raise Stop(f"{at}: {name} に改行か制御文字がある（起票の候補の行に出せない）")
            if self.qa_number.search(text):
                raise Stop(f"{at}: {name} に Q&A の番号の形がある（番号は振らない——候補に番号を出さない）")
        builtin = PROFILES[self.profile]
        places = {path.rsplit("/", 1)[1]: builtin["columns"].get(path, []) for path in TABLES}
        places.update({place: builtin[part] for place, part in ANSWER_PLACES.items()})
        if table not in places:
            raise Stop(f"{where}: 答えの表 {table!r} は {'・'.join(places)} のどれでもない")
        if not item:
            raise Stop(f"{where}: 列が空")
        if item not in places[table]:
            raise Stop(f"{where}: {table} の {item!r} は profile {self.profile} の誰が決めるかの項目でない（{'・'.join(places[table]) or 'なし'}）")
        if not summary:
            raise Stop(f"{where}: 要約が空（既定の答えの推奨にする 1 行）")
        if not link:
            raise Stop(f"{where}: リンクが空（既定の答えは外部の文書の節をリンクで指す）")
        targets = builtin["deciders"][item]
        if value:
            if value not in DECIDED_BY.values():
                raise Stop(f"{where}: 答えの値 {value!r} は空か {'・'.join(DECIDED_BY.values())} のどれかでない")
            targets = tuple(t for t in targets if DECIDED_BY[t] == value)
            if not targets:
                raise Stop(f"{where}: {item} を決めるのは {'・'.join(DECIDED_BY[t] for t in builtin['deciders'][item])} で、{value} ではない")
        for target in targets:
            if (item, target) in external.answers:
                raise Stop(f"{where}: {item} の{DECIDED_BY[target]}が決める部分の答えが 2 行ある（{external.answers[(item, target)][0]} と）")
            external.answers[(item, target)] = (rid, summary, link)

    def answer_candidates(self, external: External, whole) -> None:
        """既定の答えを起票の候補に出す。番号は振らない。その候補の Q&A 表の行の `質問` に行の ID があれば出さない（起票した跡）。

        組み合わせが合ってパターンが答える項目（#1612）は、利用者が決める部分を外部の profile の答えに代えてパターンから出し、外部の profile の行は警告で名指す。
        """
        answered = {item for item, *_ in self.patterns}
        for (item, target), (rid, summary, link) in external.answers.items():
            if target == SHARED_QA and item in answered:
                pids = "・".join(p for i, p, *_ in self.patterns if i == item)
                self.report.warnings.append(f"{item} の{DECIDED_BY[SHARED_QA]}が決める部分は {self.pattern_label} のパターン {pids} が答える——"
                                            f"{external.label} の行 {rid} の答えは候補に出さない")
                continue
            rows = whole.qa if target == SHARED_QA else whole.internal
            mention = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(rid)}(?![A-Za-z0-9_-])")
            if any(mention.search(r.get("質問") or "") for r in rows.values()):
                continue
            if target == SHARED_QA:
                text = f"推奨: {summary}（{external.label} の行 {rid}・{link}）"
            else:
                text = f"{external.label} の既定を採る: {summary}（行 {rid}・{link}）"
            self.report.candidates.append(f"{target}: {item}（{DECIDED_BY[target]}が決める）——{text}。起票するなら質問に {rid} を書く")
        for item, pid, summary, link in self.patterns:
            asked = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(pid)}(?![A-Za-z0-9_-])")
            if any(asked.search(r.get("質問") or "") for r in whole.qa.values()):
                continue
            self.report.candidates.append(f"{SHARED_QA}: {item}（{DECIDED_BY[SHARED_QA]}が決める）——推奨: {summary}（{self.pattern_label} のパターン {pid}・{link}）。"
                                          f"起票するなら質問に {pid} を書く")

    def check_external(self, external: External, whole, decided: dict[str, dict[str, dict[str, str]]]) -> None:
        """語彙の外の値と、根拠の無い既定と違う値。印のあるセル・空のセル・`N/A。実現方式が未定` は当てない。"""
        for path, columns in external.vocab.items():
            for column, values in columns.items():
                for key, row in decided[path].items():
                    value = row.get(column)
                    if not value or undecided_profile(value):
                        continue
                    if value not in values:
                        self.report.violations.append(f"{path} {key} {column}: {value!r} は {external.label} の語彙（{'・'.join(values)}）に無い")
        for (column, kind), (default, rid) in external.defaults.items():
            for key, row in decided[SCREENS].items():
                if row.get("種別") != kind:
                    continue
                value = row.get(column)
                if not value or undecided_profile(value) or value == default:
                    continue
                if not self.qa_number.search(whole.tables[SCREENS][key].get("根拠", "")):
                    self.report.violations.append(f"{SCREENS} {key} {column}: 種別 {kind} の既定 {default!r}（{external.label} の行 {rid}）と違う "
                                                  f"{value!r} の根拠に Q&A の番号が無い")
        self.answer_candidates(external, whole)

    def read_profile(self, whole) -> str | None:
        """`settings.csv` の `profile`。設定が無い・行が無ければ `未設定`。決まりに反すれば違反を出して None。"""
        text = self.text(whole, SETTINGS)
        if text is None:
            return UNSET
        try:
            rows = list(csv.reader(io.StringIO(text, newline="")))
        except csv.Error as e:
            raise Unreadable(f"{SETTINGS}: CSV として読めない（{e}）") from None
        if not rows or [cell.strip() for cell in rows[0]] != SETTINGS_COLUMNS:
            self.report.violations.append(f"{SETTINGS}:1: 見出し行が決まり（{','.join(SETTINGS_COLUMNS)}）と違う")
            return None
        values = [row[1].strip() if len(row) > 1 else "" for row in rows[1:] if row and row[0].strip() == PROFILE_KEY]
        if not values:
            return UNSET
        if len(values) > 1:
            self.report.violations.append(f"{SETTINGS}: {PROFILE_KEY} の行が {len(values)} つある")
            return None
        if values[0] != UNSET and values[0] not in PROFILES:
            self.report.violations.append(f"{SETTINGS} {PROFILE_KEY}: {values[0]!r} はこのプラグインの profile（{'・'.join(PROFILES)}）でも {UNSET} でもない")
            return None
        return values[0]

    def check_profile_cells(self, screens, transitions) -> None:
        """profile の列の値（`references/profiles.md`）。印のあるセルは `cells` が外している。"""
        columns = PROFILES[self.profile]["columns"] if self.profile in PROFILES else {}
        if PATH_COLUMN in columns.get(SCREENS, []):
            for key, row in screens.items():
                value = row.get(PATH_COLUMN)
                where = f"{SCREENS} {key} {PATH_COLUMN}"
                if value is None or undecided_profile(value):
                    continue
                if value == "":
                    if row.get("種別") not in CHILD_KINDS:
                        self.report.empty.append(f"{where}（profile {self.profile}。種別 {'・'.join(CHILD_KINDS)} のほかは書く）")
                elif not value.startswith("/"):
                    self.report.violations.append(f"{where}: {value!r} は / で始まらない")
        if TAB_COLUMN in columns.get(TRANSITIONS, []):
            for key, row in transitions.items():
                value = row.get(TAB_COLUMN)
                if value and not undecided_profile(value):
                    self.one_of(f"{TRANSITIONS} {key} {TAB_COLUMN}", value, TAB_KINDS, TAB_COLUMN)

    def check_screens(self, screens: dict[str, dict[str, str]]) -> None:
        documents: dict[str, str] = {}
        for key, row in screens.items():
            where = f"{SCREENS} {key}"
            kind = row.get("種別")
            self.one_of(f"{where} 種別", kind, SCREEN_KINDS, "種別")
            self.one_of(f"{where} ステータス", row.get("ステータス"), STATUSES, "ステータス")
            parent = row.get("親画面")
            if kind in CHILD_KINDS:
                if parent == "":
                    self.report.empty.append(f"{where} 親画面（種別 {kind} の画面は親画面を書く）")
                elif parent is not None and parent not in screens:
                    self.report.violations.append(f"{where} 親画面: {parent} が画面の表に無い")
                elif parent == key:
                    self.report.violations.append(f"{where} 親画面: 自分を親にしている")
            elif kind in SCREEN_KINDS:
                self.must_be_empty(f"{where} 親画面", parent, f"種別 {kind} の画面")
            elif parent and parent not in screens:
                self.report.violations.append(f"{where} 親画面: {parent} が画面の表に無い")
            for value in self.split(row.get("機能")):
                self.listed(f"{where} 機能", value, self.features, self.design.FEATURES, "機能")
            for value in self.split(row.get("帳票")):
                self.listed(f"{where} 帳票", value, self.reports, self.design.REPORTS, "帳票")
            document = row.get("仕様書")
            if document:
                if "/" in document or "\\" in document or not document.endswith(".md") or document == COMMON or document.startswith("."):
                    self.report.violations.append(f"{where} 仕様書: {document!r} は {SCREENS_DIR} の直下の <slug>.md でない")
                elif document in documents:
                    self.report.violations.append(f"{where} 仕様書: {document} を画面 {documents[document]} も指している（画面ごとに別のファイル）")
                else:
                    documents[document] = key

    def check_items(self, screens, items) -> None:
        for key, row in items.items():
            where = f"{ITEMS} {key}"
            screen = row.get("画面ID")
            if screen and screen not in screens:
                self.report.violations.append(f"{where} 画面ID: {screen} が画面の表に無い")
            order = row.get("並び順")
            if order and not re.fullmatch(r"[1-9][0-9]{0,8}", order):
                self.report.violations.append(f"{where} 並び順: {order!r} は正の整数でない")
            kind = row.get("種類")
            if not self.one_of(f"{where} 種類", kind, ITEM_KINDS, "種類"):
                # 出す利用者は種類に依らない（#1848）——種類が未決定・空・語彙の外の行にも当てる。
                # 決まった行は下の位置のまま呼ぶ（報告の並びを変えない）
                if not self.viewer_taken:
                    self.check_viewers(where, row)
                continue
            if kind != BUTTON and row.get("中身") == "":
                self.report.empty.append(f"{where} 中身")
            if kind == INPUT:
                if row.get("必須") == "":
                    self.report.empty.append(f"{where} 必須（種類 {INPUT} の項目は書く）")
                self.one_of(f"{where} 必須", row.get("必須"), YES_NO, "必須")
            else:
                for name in ("必須", "入力チェック", "エラーメッセージ"):
                    if name == "エラーメッセージ" and kind == BUTTON:
                        continue  # ボタンを押した操作が失敗したときのエラー（#1815。モックの失敗の分岐）
                    self.must_be_empty(f"{where} {name}", row.get(name), f"種類 {kind} の項目")
            if not self.inputs_taken:  # 同じ名前の列が外部の profile の列なら当てない
                self.check_input_form(where, kind, row)
            if not self.viewer_taken:
                self.check_viewers(where, row)
            for name in ("並び替え", "絞り込み"):
                if kind == LIST_COLUMN:
                    if row.get(name) == "":
                        self.report.empty.append(f"{where} {name}（種類 {LIST_COLUMN} の項目は書く）")
                    self.one_of(f"{where} {name}", row.get(name), YES_NO, name)
                else:
                    self.must_be_empty(f"{where} {name}", row.get(name), f"種類 {kind} の項目")

    def check_input_form(self, where: str, kind: str, row: dict[str, str]) -> None:
        """入力の形と選択肢（#1811。`references/tables.md` の「入力の形と選択肢」）。列の無い表・印のあるセルは `row` に無い（`None`）ので当てない。"""
        form, choices = row.get(INPUT_FORM), row.get(CHOICES)
        if kind != INPUT:
            for name, value in ((INPUT_FORM, form), (CHOICES, choices)):
                self.must_be_empty(f"{where} {name}", value, f"種類 {kind} の項目")
            return
        picks = form in INPUT_FORMS
        if form:
            self.one_of(f"{where} {INPUT_FORM}", form, INPUT_FORMS, INPUT_FORM)
        if picks and choices == "":
            self.report.empty.append(f"{where} {CHOICES}（{INPUT_FORM} が {form} の項目は書く）")
        if not choices:
            return
        if form == "":
            self.report.violations.append(f"{where} {CHOICES}: {INPUT_FORM} が空（自由に入れる欄）の項目には書かない（{choices!r}）")
        values = [value.strip() for value in choices.split(SEPARATOR)]
        if "" in values:
            self.report.violations.append(f"{where} {CHOICES}: 空の選択肢がある（{SEPARATOR} で区切る。{choices!r}）")
        doubled = sorted({value for value in values if value and values.count(value) > 1})
        if doubled:
            self.report.violations.append(f"{where} {CHOICES}: 同じ選択肢が 2 つある（{'・'.join(doubled)}）")
        example = row.get("例")
        if picks and example and example not in values:
            self.report.violations.append(f"{where} 例: {example!r} は {CHOICES} に無い（{INPUT_FORM} が {form} の項目の例は選択肢のどれか）")

    def check_viewers(self, where: str, row: dict[str, str]) -> None:
        """出す利用者（#1813。`references/tables.md` の「出す利用者」）。列の無い表・印のあるセル・空のセルは当てない。"""
        value = row.get(VIEWER_COLUMN)
        if not value:
            return
        names = [name.strip() for name in value.split(SEPARATOR)]
        if "" in names:
            self.report.violations.append(f"{where} {VIEWER_COLUMN}: 空の利用者がある（{SEPARATOR} で区切る。{value!r}）")
        repeated_names = sorted({name for name in names if name and names.count(name) > 1})
        if repeated_names:
            self.report.violations.append(f"{where} {VIEWER_COLUMN}: 同じ利用者が 2 つある（{'・'.join(repeated_names)}）")
        matrix = self.viewers
        for name in dict.fromkeys(name for name in names if name):
            if matrix is None:
                self.report.violations.append(f"{where} {VIEWER_COLUMN}: 利用者 {name} を指すが {self.design.ROLES} が無い")
            elif name not in matrix.roles:
                message = f"{where} {VIEWER_COLUMN}: 利用者 {name} が {self.design.ROLES} の見出しのロールに無い"
                if matrix.unsure:
                    self.report.warnings.append(f"{message}かもしれない（見出しのロール名に未決定の印があるので決められない）")
                else:
                    self.report.violations.append(message)

    def role_matrix(self, whole) -> RoleMatrix | None:
        """権限一覧（spec-loop の `requirements/roles.csv`）の見出しのロール（決まったものを左から、重なりを除いて）と、操作 → そのロールの可否。表が無ければ None。
        検査の `出す利用者`（#1813）とモック（`build-mock.py`）の見ている利用者の切り替えが読む。表の形の検査は spec-loop の `check-design-csv.py` が受け持つ。"""
        text = self.text(whole, self.design.ROLES)
        if text is None:
            return None
        try:
            rows = list(csv.reader(io.StringIO(text, newline="")))
        except csv.Error as e:
            raise Unreadable(f"{self.design.ROLES}: CSV として読めない（{e}）") from None
        header = rows[0] if rows else []
        roles: list[str] = []
        at: dict[str, int] = {}
        unsure = False
        for index, name in enumerate(header[1:], start=1):
            name = name.strip()
            if not name:
                continue
            if self.find_markers(name):
                unsure = True
                continue
            if name not in at:
                roles.append(name)
                at[name] = index
        denied: dict[str, set[str]] = {}
        for row in rows[1:]:
            operation = row[0].strip() if row else ""
            if not operation or self.find_markers(operation):
                continue
            denied[operation] = {role for role, index in at.items() if len(row) > index and row[index].strip() == ROLE_DENIED}
        return RoleMatrix(roles, denied, unsure)

    def check_transitions(self, screens, items, transitions) -> None:
        triggered: set[str] = set()
        for key, row in transitions.items():
            where = f"{TRANSITIONS} {key}"
            for name in ("遷移元", "遷移先"):
                value = row.get(name)
                if value and value not in screens:
                    self.report.violations.append(f"{where} {name}: {value} が画面の表に無い")
            trigger = row.get("きっかけ")
            if trigger:
                triggered.add(trigger)
                if trigger not in items:
                    self.report.violations.append(f"{where} きっかけ: {trigger} が項目の表に無い")
                elif row.get("遷移元") and items[trigger].get("画面ID") not in (None, row["遷移元"]):
                    self.report.violations.append(f"{where} きっかけ: 項目 {trigger} は遷移元 {row['遷移元']} の項目でない"
                                                  f"（{items[trigger]['画面ID']} の項目）")
            operation = row.get("操作")
            if operation:
                self.listed(f"{where} 操作", operation, self.roles, self.design.ROLES, "操作")
            if not self.reveal_taken:  # 同じ名前の列が外部の profile の列なら当てない
                self.check_reveal(where, row, items)
        # きっかけが未決定の遷移は、遷移元の画面（遷移元も未決定ならどの画面でも）のボタンを 1 つずつ指しうる。
        # 指しうる数より遷移の無いボタンが多ければ、どれかは確かに遷移が無い（違反）。指しうる数に収まれば決められない（警告）
        open_by_source: dict[str | None, int] = {}
        for key, row in transitions.items():
            if (TRANSITIONS, key, "きっかけ") in self.undecided_cells:
                open_by_source[row.get("遷移元")] = open_by_source.get(row.get("遷移元"), 0) + 1
        untriggered: dict[str | None, list[str]] = {}
        for key, row in items.items():
            if row.get("種類") == BUTTON and key not in triggered:
                untriggered.setdefault(row.get("画面ID"), []).append(key)
        for screen, keys in untriggered.items():
            room = sum(open_by_source.values()) if screen is None else open_by_source.get(screen, 0) + open_by_source.get(None, 0)
            for key in keys:
                message = f"{ITEMS} {key}: ボタン {items[key].get('項目名', '')!r} を きっかけ にする遷移が無い"
                if len(keys) <= room:
                    self.report.warnings.append(f"{message}かもしれない（きっかけが未決定の遷移があるので決められない）")
                elif room:
                    self.report.violations.append(f"{message}（きっかけが未決定の遷移は {room} つで、{len(keys)} 個のボタンの少なくとも "
                                                  f"{len(keys) - room} 個は遷移が無い）")
                else:
                    self.report.violations.append(message)

    def check_reveal(self, where: str, row: dict[str, str], items) -> None:
        """押すと出すまとまり（#1812。`references/tables.md` の「押すと出すまとまり」）。列の無い表・印のあるセルは `row` に無い（`None`）ので当てない。"""
        value = row.get(REVEAL_COLUMN)
        if not value:
            return
        groups = [group.strip() for group in value.split(SEPARATOR)]
        if "" in groups:
            self.report.violations.append(f"{where} {REVEAL_COLUMN}: 空のまとまりがある（{SEPARATOR} で区切る。{value!r}）")
        repeated = sorted({group for group in groups if group and groups.count(group) > 1})
        if repeated:
            self.report.violations.append(f"{where} {REVEAL_COLUMN}: 同じまとまりが 2 つある（{'・'.join(repeated)}）")
        source, target = row.get("遷移元"), row.get("遷移先")
        if source and target and source != target:
            self.report.violations.append(f"{where} {REVEAL_COLUMN}: 遷移元 {source} と遷移先 {target} が違う遷移には書かない（同じ画面に留まる遷移に書く）")
        trigger = row.get("きっかけ")
        button = items.get(trigger) if trigger else None
        if button is not None and button.get("種類") is not None and button.get("種類") != BUTTON:
            self.report.violations.append(f"{where} {REVEAL_COLUMN}: きっかけ {trigger} は種類 {button['種類']} の項目（ボタンを押して出すまとまりに書く）")
        if not source:  # 遷移元が未決定——どの画面のまとまりか決められない
            return
        known, unsure = set(), False  # 遷移元の画面のまとまり（一覧の中に描く一覧の列は数えない）・未決定のセルで決められないか
        lists = {item.get("項目名") for item in items.values() if item.get("画面ID") == source and item.get("種類") == LIST}
        for key, item in items.items():
            cell = lambda name: (ITEMS, key, name) in self.undecided_cells
            if item.get("画面ID") != source:
                unsure = unsure or cell("画面ID")
                continue
            if cell("まとまり") or cell("種類"):
                unsure = True
            if item.get("まとまり") and not (item.get("種類") == LIST_COLUMN and item.get("まとまり") in lists):
                known.add(item["まとまり"])
        for group in dict.fromkeys(group for group in groups if group):
            if group not in known:
                message = f"{where} {REVEAL_COLUMN}: まとまり {group!r} が遷移元 {source} の項目に無い"
                if unsure:
                    self.report.warnings.append(f"{message}かもしれない（項目の画面ID・まとまり・種類に未決定のセルがあるので決められない）")
                else:
                    self.report.violations.append(message)
        if button is not None and button.get("画面ID") == source and button.get("まとまり") in groups:
            self.report.violations.append(f"{where} {REVEAL_COLUMN}: まとまり {button['まとまり']!r} はきっかけのボタン {trigger} を含む（押す前は隠れて押せない）")

    def check_reach(self, screens, transitions) -> None:
        if not screens:
            return
        entries = [key for key, row in screens.items() if row.get("種別") == ENTRY_KIND]
        undecided = lambda table, key, name: (table, key, name) in self.undecided_cells  # noqa: E731
        if not entries:
            message = f"{SCREENS}: 入口の画面（種別 {ENTRY_KIND}）が無い"
            if any(undecided(SCREENS, key, "種別") for key in screens):
                self.report.warnings.append(f"{message}かもしれない（種別が未決定の画面があるので決められない）")
            else:
                self.report.violations.append(message)
                return
        edges: dict[str, list[str]] = {}
        for row in transitions.values():
            if row.get("遷移元") in screens and row.get("遷移先") in screens:
                edges.setdefault(row["遷移元"], []).append(row["遷移先"])
        children: dict[str, list[str]] = {}
        for key, row in screens.items():
            if row.get("種別") in REACHED_WITH_PARENT and row.get("親画面") in screens:
                children.setdefault(row["親画面"], []).append(key)

        def walk(starts) -> set[str]:
            seen = set(starts)
            queue = deque(starts)
            while queue:
                here = queue.popleft()
                for there in edges.get(here, []) + children.get(here, []):
                    if there not in seen:
                        seen.add(there)
                        queue.append(there)
            return seen

        reached = walk(entries)
        # 辿れるかもしれない画面: 種別が未決定（入口かもしれない）・親画面が未決定のタブ（か種別も未決定）・遷移元が未決定の遷移の遷移先から辿れるもの。
        # 遷移先が未決定の遷移は、遷移元が辿れる（かもしれない）か未決定なら、どの画面へも行きうる
        seeds = [key for key, row in screens.items()
                 if undecided(SCREENS, key, "種別")
                 or (undecided(SCREENS, key, "親画面") and row.get("種別") in REACHED_WITH_PARENT)]
        seeds += [row["遷移先"] for key, row in transitions.items() if undecided(TRANSITIONS, key, "遷移元") and row.get("遷移先") in screens]
        maybe = walk(set(seeds) | reached)
        anywhere = any(undecided(TRANSITIONS, key, "遷移先") and (row.get("遷移元") in maybe or undecided(TRANSITIONS, key, "遷移元"))
                       for key, row in transitions.items())
        for key in screens:
            if key not in reached:
                message = f"{SCREENS} {key}: 入口の画面から遷移で辿れない"
                if anywhere or key in maybe:
                    self.report.warnings.append(f"{message}かもしれない（未決定の遷移・種別・親画面があるので決められない）")
                else:
                    self.report.violations.append(message)

    @staticmethod
    def split(value: str | None) -> list[str]:
        return [part.strip() for part in (value or "").split(SEPARATOR) if part.strip()]

    # ---- 散文

    def check_prose(self, whole, screens) -> None:
        referenced = {}
        for key, row in screens.items():
            document = row.get("仕様書")
            if not document or "/" in document or "\\" in document or not document.endswith(".md") or document == COMMON:
                continue
            referenced[document] = key
            path = SCREENS_DIR + document
            text = self.text(whole, path)
            if text is None:
                self.report.violations.append(f"{SCREENS} {key} 仕様書: {path} が無い")
                continue
            self.check_document(path, text, key)
            self.check_parent_only(path, text, key, row, screens)
        for path in sorted(whole.files):
            if not path.startswith(SCREENS_DIR) or not path.endswith(".md"):
                continue
            name = path[len(SCREENS_DIR):]
            if "/" in name:
                continue
            if name == COMMON:
                common = self.text(whole, path) or ""
                self.scan_lines(path, common)
                if self.profile in PROFILES:
                    lines = self.without_comments(common)
                    self.check_profile_section(path, lines, self.headings(lines), PROFILES[self.profile]["common"], after=None)
            elif name not in referenced:
                self.report.violations.append(f"{path}: どの画面の 仕様書 からも指されていない（表から指されない仕様書を残さない）")

    def scan_lines(self, path: str, text: str) -> None:
        for number, line in enumerate(text.splitlines(), start=1):
            where = f"{path}:{number}"
            self.marked(where, line)
            self.references(where, line)

    @staticmethod
    def without_comments(text: str) -> list[str]:
        """HTML のコメントを外した行（行の位置は保ち、表を出す印は残す）。コードブロックの中の `<!--` はコメントに数えない。"""
        lines = text.splitlines()
        fenced: dict[int, str] = {}
        fence = None
        for at, line in enumerate(lines):
            opened = FENCE.match(line.lstrip())
            if fence is not None or opened:
                fenced[at] = line
                lines[at] = ""
                if fence is None:
                    fence = opened.group(1)
                elif opened and opened.group(1)[0] == fence[0] and len(opened.group(1)) >= len(fence):
                    fence = None
        joined = COMMENT.sub(lambda m: m.group(0) if m.group(0) == TABLE_MARK else "\n" * m.group(0).count("\n"), "\n".join(lines))
        out = joined.split("\n")
        for at, line in fenced.items():
            out[at] = line
        return out

    def check_document(self, path: str, text: str, key: str) -> None:
        self.scan_lines(path, text)
        # HTML のコメントの中の見出しは見出しに数えない（表を出す印は残す）。行の位置は保つ
        lines = self.without_comments(text)
        headings = self.headings(lines)
        title = next((h for h in headings if h[1] == 1), None)
        if title is None or key not in title[2]:
            self.report.violations.append(f"{path}: 最初の # の見出しに画面ID {key} を書いていない")
        names = [name for name, _ in SECTIONS]
        found: dict[str, int] = {}
        for index, (at, level, heading) in enumerate(headings):
            if level != 2 or heading not in names:
                continue
            if heading in found:
                self.report.violations.append(f"{path}:{at + 1}: 節 ## {heading} が 2 つある")
                continue
            found[heading] = index
            end = next((h[0] for h in headings[index + 1:] if h[1] <= 2), len(lines))
            body = "\n".join(lines[at + 1:end])
            tabled = dict(SECTIONS)[heading]
            content = unicodedata.normalize("NFKC", HEADING_LINE.sub("", COMMENT.sub("", body))).strip()  # 小見出しだけの節は空
            if tabled and TABLE_MARK in body:
                continue
            if not content:
                self.report.violations.append(f"{path}:{at + 1}: 節 ## {heading} が空（書くことが無ければ N/A と理由を書く）")
            elif bare_not_applicable(content):
                self.report.violations.append(f"{path}:{at + 1}: 節 ## {heading} が N/A だけで理由が無い")
        for name in names:
            if name not in found:
                self.report.violations.append(f"{path}: 節 ## {name} が無い")
        order = [name for name in names if name in found]
        if [found[name] for name in order] != sorted(found[name] for name in order):
            self.report.violations.append(f"{path}: 節の順が決まり（references/prose.md）と違う")
        if self.profile in PROFILES:
            last = names[-1]
            self.check_profile_section(path, lines, headings, PROFILES[self.profile]["screen"],
                                       after=headings[found[last]][0] if last in found else None)

    def check_parent_only(self, path: str, text: str, key: str, row: dict, screens: dict) -> None:
        """親の画面の仕様書を指すだけの子の画面を警告にする（#1603。`references/prose.md` の「親を指すだけの子の画面」）。止めない。"""
        kind, parent = row.get("種別"), row.get("親画面")
        if kind not in CHILD_KINDS or parent not in screens:
            return
        # 親の画面ID・仕様書のファイル名・親を指す言葉。文と同じく NFKC にして飾りの印を外す（`order_new.md` の `_` も）
        names = [DECORATION.sub("", unicodedata.normalize("NFKC", name))
                 for name in (parent, screens[parent].get("仕様書"), *PARENT_WORDS) if name]
        lines = self.without_comments(text)  # 見出しはコメントの外だけ数える
        headings = self.headings(lines)
        pointing = False
        for index, (at, level, heading) in enumerate(headings):
            if level != 2 or heading not in dict(SECTIONS):
                continue
            end = next((h[0] for h in headings[index + 1:] if h[1] <= 2), len(lines))
            body = "\n".join(lines[at + 1:end])
            if heading == SECTIONS[-1][0]:
                raw = "\n".join(text.splitlines()[at + 1:end])  # コメントの中の印も数える（本体の未決定の検査と同じ）
                if self.find_markers(mask_undecided(raw)) or self.qa_number.search(unicodedata.normalize("NFKC", raw)):
                    return  # 未決の論点がある
                continue
            content = unicodedata.normalize("NFKC", COMMENT.sub("", HEADING_LINE.sub("", body)))  # 小見出しとコメントは文に数えない
            sentences = [s for s in (plain_sentence(part) for part in re.split(r"[。\n]", content)) if s]
            if not sentences:
                continue  # 表を出す印だけの節（空の節は check_document が違反にする）
            if not all(points_to(sentence, names) for sentence in sentences):
                return  # この画面だけのことを書いた節がある
            pointing = True
        if pointing:
            self.report.warnings.append(
                f"{path}: 種別 {kind} の画面 {key} の節が親の画面 {parent} の仕様書を指すだけで、## {SECTIONS[-1][0]} に未決定の印も Q&A の番号も無い"
                "——この画面だけのこと（題・本文・失敗したときの出し方など）を書くか、未決の論点に挙げる")

    @staticmethod
    def headings(lines: list[str]) -> list[tuple[int, int, str]]:
        """(行の位置, 段, 見出しの文字) の並び。コードブロックの中の行は見出しに数えない。"""
        headings: list[tuple[int, int, str]] = []
        fence = None
        for at, line in enumerate(lines):
            opened = FENCE.match(line.lstrip())
            if fence is not None:
                if opened and opened.group(1)[0] == fence[0] and len(opened.group(1)) >= len(fence):
                    fence = None
                continue
            if opened:
                fence = opened.group(1)
                continue
            match = HEADING.match(line)
            if match:
                headings.append((at, len(match.group(1)), match.group(2).strip()))
        return headings

    def check_profile_section(self, path: str, lines: list[str], headings, subsections: list[str], after: int | None) -> None:
        """profile の節（`references/profiles.md` の「足すもの」）。`after` は節より前に在るべき見出しの行の位置（仕様書の `## 未決の論点`）。"""
        name = PROFILE_SECTION + self.profile
        places = [index for index, (_, level, heading) in enumerate(headings) if level == 2 and heading == name]
        if not places:
            self.report.violations.append(f"{path}: 節 ## {name} が無い（profile {self.profile}）")
            return
        for index in places[1:]:
            self.report.violations.append(f"{path}:{headings[index][0] + 1}: 節 ## {name} が 2 つある")
        index = places[0]
        at = headings[index][0]
        if after is not None and at < after:
            self.report.violations.append(f"{path}:{at + 1}: 節 ## {name} を末尾（## {SECTIONS[-1][0]} の後ろ）に置いていない")
        end = next((h[0] for h in headings[index + 1:] if h[1] <= 2), len(lines))
        # 方式が未定かは、節の見出しから最初の小見出しまでの本文で決める（小見出しの中の言い回しで節ごと通さない）
        lead = next((h[0] for h in headings[index + 1:] if h[0] < end), end)
        if undecided_profile(COMMENT.sub("", "\n".join(lines[at + 1:lead]))):
            return
        inner = [(i, h) for i, h in enumerate(headings) if at < h[0] < end]
        for subsection in subsections:
            found = next(((i, h) for i, h in inner if h[1] == 3 and h[2] == subsection), None)
            if found is None:
                self.report.violations.append(f"{path}:{at + 1}: 節 ## {name} に小見出し ### {subsection} が無い"
                                              f"（方式が未定なら節を N/A。実現方式が未定 と書く）")
                continue
            i, (sub_at, _, _) = found
            sub_end = next((h[0] for h in headings[i + 1:] if h[1] <= 3), len(lines))
            content = unicodedata.normalize("NFKC", HEADING_LINE.sub("", COMMENT.sub("", "\n".join(lines[sub_at + 1:sub_end])))).strip()
            if not content:
                self.report.violations.append(f"{path}:{sub_at + 1}: 小見出し ### {subsection} が空（書くことが無ければ N/A と理由を書く）")
            elif bare_not_applicable(content):
                self.report.violations.append(f"{path}:{sub_at + 1}: 小見出し ### {subsection} が N/A だけで理由が無い")

    def finish(self) -> int:
        for line in self.report.lines():
            print(line)
        return self.report.code()


def main(argv: list[str]) -> int:
    args = list(argv)
    named = None
    upto = None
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
        if len(args) != 1 or args[0].startswith("-"):
            raise ValueError(__doc__.splitlines()[2] if __doc__ else
                             f"usage: python3 {Path(__file__).name} …（-OO で docstring が無く、使い方を出せない）")
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    docs = Path(args[0])
    if not docs.is_dir():
        print(f"{docs}: ディレクトリが無い——判定していない", file=sys.stderr)
        return 2
    try:
        spec_loop = find_spec_loop(named, docs)
        shown = check_version(spec_loop)
        checker = Checker(spec_loop, docs, upto)
    except Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    print(f"spec-loop {shown}（{spec_loop}）の決まりで検査する")
    try:
        return checker.check()
    except Stop as e:
        print(f"止めた: {e}", file=sys.stderr)
        return 4
    except Unreadable as e:
        print(f"{e}——判定していない", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # noqa: BLE001 — 想定外の例外を 0 や 1 にしない
        print(f"想定外の例外で判定していない: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
