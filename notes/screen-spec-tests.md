# screen-spec の回帰テスト

> 読むとき: screen-spec のスクリプトのテストを触るとき。

- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `test-check-screens.py` - screen-spec の画面・項目・遷移の表の検査（#1092）の回帰テスト（変異テストを含む）。
    **本体は `plugins/screen-spec/scripts/` にある**。**一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて走らせ**（spec-loop の重ね方を読み込むので）、
    #1092 の受入基準の陽性対照・陰性対照・実行の前後で正本が変わらないこと（Q&A の番号を振らない）と、**本体の定数が `plugins/screen-spec/references/` の原本と一致すること**を見る。
    spec-loop の版の範囲は写しの `plugin.json` を書き換えて、プラグインのキャッシュの形は一時の設定のディレクトリ（`CLAUDE_CONFIG_DIR`）に作って当てる——利用者の `~/.claude` は読まない。
    **外部の profile（#1458）は試料ごとに一時の本物の git リポジトリ（タグつき）で作り、案件の `CLAUDE.md` の行か `SPEC_PROFILE_CLONE` で指す**（利用者の値は外す）。**既定の答えの候補（#1459）は、リンク先の本文の目印が出力に出ないことを、目印を要約に置くと出る陽性対照と並べて見る**。**UI プロファイルとの組み合わせ（#1612）は同じリポジトリに UI プロファイルと `release-v<n>` のデザインシステムを置いて当て、範囲の判定は `test_range_property_A1`（標準ライブラリの `random`。seed を出力に出す）で見る**
  - `test-check-design-diff.py` - screen-spec のデザインシステムの版の差分の候補（#1608）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/check-design-diff.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせ**（正本の試料は `test-check-screens.py` の `ds()` を読み込む）、索引は一時の git リポジトリにタグを付けて作る（ネットワークに出ない）。
    部品を消した版で使う項目が名指されること（消さない版で出ない陽性対照）・変わった・リンクが切れた・指していない行と足した行を出さない・パターンと規則（Q&A の `質問`。語の区切り）・比べる版の選び方・止まり方・`--upto`・
    読むだけ（正本・clone・走らせた場所・プラグインの写しが変わらない）・正本に無い番号を出さない・design-system を読み込まないことと、**本体の定数が `references/design-system.md` の「版を上げたとき」と design-system の `build-outputs.py` の `LAYERS` と一致すること**（崩す陽性対照つき）を見る
  - `test-write-screens.py` - screen-spec の `init`・`add` の書き込みと雛形（#1093）の回帰テスト（変異テストを含む）。
    **本体は `plugins/screen-spec/scripts/` と `plugins/screen-spec/templates/` にある**。**一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、スキルの手順をスクリプトで再現する**
    （`hint` → `init` → `add` → `check-screens.py`）。#1093 の受入基準（空の案件で 0・Q&A 表を書き換えない・表で持つ節は印だけ）・採番・書けないときに書かないことと、
    **雛形が `references/prose.md` の「雛形」に、本体の定数が `references/tables.md` に合うこと**を見る。**基盤の profile から引く初期値（#1460）は一時の git リポジトリの profile で当て、プラグインの隣に読み込まれたら印を書く偽の platform-spec を置いて読み込まないことと、写した設定の項目名が platform-spec の定数と一致することを見る**
  - `test-build-mock.py` - screen-spec の UI モックの生成器（#1095）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/` にある**。
    **引数なし（CI）は文字列と印で決まる部分**——一時の git リポジトリの正本で生成し、埋め込んだ表を表と突き合わせ、外を読まない・印・版の中の描き方で止まる・`D-` と許可の外の列が出ない・書くのは出力の 1 ファイルだけ、と
    **本体の定数が `references/mock.md` と一致すること**を見る。**`--browser` は手元で回す部分**——ヘッドレスの Chrome を `node` の組み込みの WebSocket で動かし（依存は足さない）、
    ネットワークを切って遷移の表の手順を踏み、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**（Chrome が無い）——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-design.py` - screen-spec の UI モックをデザインシステムの描画キットで描く部分（#1614）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時の git リポジトリのガイドに本物の design-system の `build-outputs.py` で索引と描画キットを作ってタグ `release-v1` を付け、案件の `CLAUDE.md` の行で指す**（`SPEC_PROFILE_CLONE` は外す）。
    キットのバイトのままの埋め込み・部品と種類の部品の引き当て・印と注記・外を読まない・同じバイト・**キットを変えると出力が変わる陽性対照**・読めない形ごとの 4（前の出力を変えない）・名指さない案件・読むだけ・
    design-system を読み込まない・本体の定数と原本（`mock.md`・`design-system.md`・spec-loop の `spec-scope.md`・`qa-to-pptx.py`・design-system の `build-outputs.py`）の一致・埋め込みのプロパティテスト（標準ライブラリの `random`。seed を出力に出す）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で描いた要素の印と計算した色・ふるまい・キットを変えたモックの色を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-samples.py` - screen-spec の UI モックを見本のデータで描く部分（#1814）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` を読み込む）。埋め込み・`D-` を外す・NFD の名前・警告して読まないもの・置き場所（両方で 1・UTF-8 でなければ 2・版の中は読まない）・見本を置かない案件・
    照合（`check-signoff.py`）に入らないこと（版の `requirements/` に置く陽性対照つき）・MkDocs のフック（`test-screen-spec-pages.py` の足場を読み込む）と、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で見本の行を押し比べ、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-failures.py` - screen-spec の UI モックの失敗の分岐（#1815）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**（と、ボタンの `エラーメッセージ` を違反にしない `check-screens.py`）。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()`、足場は `test-build-mock-samples.py` を読み込む）。埋め込み・`D-` を外す・入力の項目の `エラーメッセージ` を失敗にしない・失敗を持たない案件・検査（表示の項目に書く陽性対照つき）・MkDocs のフックと、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で失敗を選び、画面が移らずにエラーが出ること・閉じ方とフォーカス・ダイアログとタブと描き方の差し替え・`?view=app`・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-frame.py` - screen-spec の UI モックの外枠（#1810）と、`check-screens.py` の外枠の設定と欠けの警告の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py` と `check-screens.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()`、足場は `test-build-mock-samples.py` を読み込む）。埋め込み・設定を置かない案件・形の誤り（検査の違反とモックの 1）・欠けの警告（欠けない正本の陽性対照つき）・MkDocs のフックと、本体の定数が `references/mock.md`・`references/tables.md` と一致すること（崩す陽性対照つき）を見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で外枠の位置がどの画面でも同じこと・並びと欠けの印・選択中（対応・ダイアログ・タブ）・まとめた部品・下に寄せた項目・主ボタン・中央のカード・製品の注記（`?view=app` で隠れる）・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-inputs.py` - screen-spec の UI モックの入力の形（#1811）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の項目の表に `入力の形`・`選択肢` の列を足したもの、足場は `test-build-mock-samples.py` を読み込む）。埋め込み（`D-` を外す・空の値と重なりを除く・未定の選択肢と入力でない項目を入れない）・描き方の並び（汎用の後ろ・外枠の前）・列を持たない案件と列が空の案件に印が無いことと、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。列を持たない案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome でラジオボタン・選択の描き方と最初の選び・選ぶと入力の値になり画面を移っても残ること・見本の値・未定の選択肢・`?view=app`・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-reveal.py` - screen-spec の UI モックの押すと出すまとまり（#1812）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の遷移の表に `出すまとまり` の列を足したもの、足場は `test-build-mock-samples.py` を読み込む）。埋め込み（`D-` を外す・空の値と重なりを除く・未定のセルと遷移元と遷移先が違う遷移を入れない）・描き方の並び（汎用・入力の形の後ろ・外枠の前）・列を持たない案件と列が空の案件に印が無いこと・MkDocs のフック（節 5 の列とサイトのモック）と、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。列を持たない案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で押すまで隠れること・押すと出ること・同じ画面の描き直しで出したまま・ほかの画面（遷移・`#screen=`・タブ）へ移って戻るとまた隠れること・置いた時点の画面・未定のセル・`?view=app`・利用者の押下を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-viewer.py` - screen-spec の UI モックの見ている利用者（#1813）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**（権限一覧の読み方は `check-screens.py` の `role_matrix`）。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の項目の表に `出す利用者` の列を足し、権限一覧に `不可` を置いたもの、足場は `test-build-mock-samples.py` を読み込む）。ロールごとに隠す項目と遷移の埋め込み（未定のセルを隠さない・隠した一覧の列・行ける遷移の無くなったボタン・隠した項目をきっかけにする遷移）・描き方の並び（埋め込んだ表の直後）・隠すものの無い案件（列が無い・列が空・権限一覧が無い）に印が無いこと・列が無くても `不可` だけで遷移を隠すこと・MkDocs のフック（節 3 の列とサイトのモック）と、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。隠すものの無い案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。**見本のデータの一覧の列（#1847）は、一覧を見せたまま列だけを隠す試料で外す列の埋め込みと JS の位置を、一覧を隠す・同じ名前の見える列・同じ名前の列の無い見本の試料で外さないことを見る**。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で選ばないときは全部が出ること・`?viewer=` で隠した項目と分岐の欄の遷移・一覧に無い値・`?view=app`・画面だけのリンク・選び直しの開き直しを見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-build-mock-agenda.py` - screen-spec の UI モックのレビュー会の進め方の推奨の印の位置（#2072）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/build-mock.py`**（見分け方は spec-loop の `qa-to-pptx.py` の `marked_option`）。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べて `python3 -I` で走らせる**（正本の試料は `test-build-mock.py` の `base_files()` の Q&A 表に `test-qa-to-pptx.py` の下位の選択肢を持つ行（`SUB_ROWS`。原本の例の行を含む）と `D-` の注記を持つ行を足したもの、足場は `test-build-mock-samples.py` を読み込む）。埋め込みが `SUB_EXPECTED` と、全部の推奨の選択肢の文が写した spec-loop の `marked_option` の返す文と同じこと・`D-` を外すこと・下位の無い案件と推奨の選択肢が下位を持たない案件に印も描き方も無いこと・`marked_option` を持たない spec-loop で警告して末尾に付けること・描き方の並び・MkDocs のフックと、本体の定数が `references/mock.md` と一致すること（崩す陽性対照つき）を見る。下位の無い案件のモックが前と同じバイトであることは計画ファイルの差分テストが見る。
    **`--browser` は手元で回す部分**——ヘッドレスの Chrome で描いた一覧の選択肢の文と `?view=app` を見て、本体を壊したモックで NG になる陽性対照も回す。**CI からは呼ばない**——結果を PR に貼る。道具が無ければ 3
  - `test-screen-spec-pages.py` - screen-spec の MkDocs のフック（#1098）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/` にある**。
    **一時ディレクトリに screen-spec と本物の spec-loop（`templates/` を含む）の写しを並べ、`write-screens.py mkdocs` で登録した正本のフックを読み込んで MkDocs のイベントを直に呼ぶ**
    （`File` は偽物。`mkdocs build` は走らせない）。#1098 の受入基準（回し直しても登録が消えない・`docs/mocks.md` に版ごとの生成したモック・節に表）と、
    **本体の定数が `references/mkdocs.md` と一致すること**を見る
  - `test-survey-input-contract.py` - screen-spec の画面の入力と API の入力の照らし合わせの道具（#1596）の回帰テスト（変異テストを含む）。**本体は `plugins/screen-spec/scripts/` にある**。
    **一時ディレクトリに screen-spec と本物の spec-loop の写しを並べ、合成の試料（編集できる入力 8 つが保存の入口の入力に無い陽性対照・引けない理由ごとの試料・入れ子・`tab` の親・版の重ね合わせ）で走らせる**。
    既定の出力に試料の名前の目印と画面ID・項目の番号が出ないこと・実行の前後で正本とプラグインが変わらないことと、**本体の定数が `references/input-contract.md` と一致すること**を見る
