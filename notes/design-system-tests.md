# design-system の回帰テスト

> 読むとき: design-system のスクリプトのテストを触るとき。

- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `test-check-design-system.py` - design-system の機械の検査（#1618）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/` にある**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ**、`references/review.md` の「機械の検査」の行ごとに崩した正本で違反・未決定・起票の候補が出ることと、
    実行の前後で一時ディレクトリの全部が変わらないこと（Q&A の番号を振らない・`__pycache__` を書かない）を見る。**本体の定数が `references/` の原本と、screen-spec の語彙の写しが screen-spec の定数と、
    表の置き場所と鍵が spec-loop の `DESIGN_TABLES` と一致すること**（崩す陽性対照つき）と、**コントラスト比の性質（標準ライブラリの `random`。seed は出力に出す。性質を破る変異で落ちる陽性対照つき）**も見る
  - `test-build-outputs.py` - design-system の生成器（#1619）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/build-outputs.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ**、作る・`--check`・置き場所の印の決まり（5）・検査の違反で書かないこと・未決定のセルの出し方・単位ごとのリンクの版を見る。
    **索引は一時の git リポジトリにコミットしてタグを付け、本物の spec-loop の `external-profile.py check` が 4 層とも 0 を返すこと**（リンクを切った陽性対照で 1）、描画キットは `node` があれば偽の DOM で走らせる（無ければ「走らせていない」と言う）。
    **同じ入力から同じバイトと DTCG の往復（標準ライブラリの `random` で生成した表。seed は出力に出す。性質を破る変異で落ちる陽性対照つき）**と、本体の定数が `references/outputs.md` と一致することも見る
  - `test-build-site.py` - design-system のドキュメントの頁の生成器とフック（#1611）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/build-site.py` と `templates/mkdocs/design_system_pages.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べ、一時の git リポジトリのガイドで `python3 -I` で走らせる**（試料の正本は `test-check-design-system.py` の `base()` を読み込む）。頁と値（値を変えると頁が変わる陽性対照）・変更の印（同じ表を v1 だけに置くと付かない陽性対照）・未決定と未反映・`D-` を出さない・3 つの版と `release-v3`・変更履歴・`--at` の頁に作業ツリーの変更が入らない（`--at` なしに入る陽性対照）・書く場所・手で書く profile と、**偽の MkDocs の `File` でフックを呼んで差し込み・`gh-deploy`・`public`・`off`・ぶつかり**を見る。本体と薄いフックの定数が `references/outputs.md` と一致すること（崩す陽性対照つき）も見る。**`--mkdocs <mkdocs>` は手元で回す部分**——本物の `mkdocs build --strict` が通り、作った HTML の相対の参照が全部 `site/` の中に当たり、既定の slugify では日本語の見出しへのリンクで落ちる（陽性対照）。**CI からは呼ばない**（MkDocs が無い）——結果を PR に貼る
  - `test-domain-rules.py` - design-system の Domain Checker の照合先の一覧（#1605）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/domain-rules.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ、profile は一時の git リポジトリにタグを付けて作る**（ネットワークに出ない）。一覧の形・節の順・切れたリンク（1）・形に反する層（4）・層が無い（3）・clone とタグ（4）・引数（2）と、
    **本物の `build-outputs.py` で作った索引をコミットしてタグを付けた試料で全部の規則の行が出ること**（表を消した陽性対照で 1）、読むだけ（clone と案件の根が変わらず `__pycache__` を書かない）を見る。
    **本体の定数が `references/outputs.md` の「規則の層（#1605）」と、作る側の `build-outputs.py`・表の検査の `check-design-system.py`・`references/tree.md` の「規則」と一致すること**（崩す陽性対照つき）と、本体が読み込むのは `check-design-system.py` と spec-loop の `external-profile.py` だけであること（植えた陽性対照つき）も見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-design-sources.py` - design-system の `design/sources.csv` の初期値（#1607）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/design-sources.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ、profile は一時の git リポジトリにタグを付けて作る**（ネットワークに出ない）。出す行・切れたリンク（1）・形に反する層（4）・層や行が無い（3）・clone とタグ（4）・引数（2）、止めたときは `--write` でも書かないことと、**`--write` が根の直下・`docs/` の下・名前を変えた正本のディレクトリの下に在れば（ファイル・ディレクトリ・シンボリックリンク）5 でバイトを変えないこと**（無ければ書く陽性対照。確かめの後に作られたファイルを排他の作成で上書きしないことも）を見る。**本物の `build-outputs.py` で作った索引（モードつき）をコミットしてタグを付けた試料で全部の参照の行が出て、その CSV を本物の spec-loop の `scaffold.py`（`test-scaffold-screens.py` の試料）が通して本文に載せること**（バッククォートを入れた陽性対照で scaffold が止まる）、読むだけ（clone と案件の根が変わらず `__pycache__` を書かない）、spec-loop・screen-spec のスクリプトが本体の名前を持たないこと（植えた陽性対照つき）、**本体の定数が `references/outputs.md` の「参照の層（#1607）」と、作る側の `build-outputs.py`・spec-loop の `scaffold.py` の `DESIGN_*` と一致すること**（崩す陽性対照つき）、本体の読み込み先（植えた陽性対照つき）も見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-handoff.py` - design-system の UI プロファイルへの引き渡しの本文の生成器（#1622）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/handoff.py`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ、ガイドのリポジトリと UI プロファイルは一時の git リポジトリにタグを付けて作る**（試料の正本は `test-check-design-system.py` の `base()` を読み込む）。単位（別名の先の色だけ・部品の仕様の行だけ・パターンと規則・規則だけで 3・前のリリースが無ければ全部が追加・消した部品の撤去）、**別名を解いた値**（別名の先の変更で部品が出る・解いた値が同じ置き換えでは出ない陰性対照・合成の型の中の別名・モードの行）、本文の形（印・節の順・`D-` を出さない・コードスパン）、タグの時点（作業ツリーの変更と未追跡の版が入らない・タグが無ければ 2）、UI プロファイル（名前でも ID でも引く・対応の無い部品・範囲の外の注記・形ごとの 4）、書く場所（ほかを変えない・印の無いディレクトリで 5・印があれば作り直す・違反で書かない）と、本体の定数が `references/handoff.md` と screen-spec の `references/design-system.md` と一致すること（崩す陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数以上**
  - `test-design-system-template.py` - design-system の雛形の原本と写すスクリプト（#1610）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/templates/guide/` と `scripts/export-template.py`**。
    **一時の git リポジトリに design-system・spec-loop・screen-spec の写しをコミットしてそこから写し**、写した雛形をコミットして `release-v1` を付け、screen-spec（`init --design-system`・`add`・`check-screens.py`）・design-system の `domain-rules.py`・`design-sources.py` と雛形の CI（`check-guide.py`）に当てる（語彙の外の部品で落ちる陽性対照つき）。
    原本の表の列・写した索引の列と形式の版・読み手の形式の版・リンクの切れのどれでも赤になること、写した元（版とコミット）が README と CI の `ref` に入り置き換えの印が残らないこと、写す先が空でない・リポジトリの木の中（大文字小文字だけ違う書き方も）・未コミットの変更・git でない場所で何も書かないこと、雛形の CI が鮮度・検査・層の表とリンクを分けて落とし hook の中でもガイドの index を変えないこと（雛形の CI の変異つき）、
    本体の定数が `references/template.md` と一致すること（崩す陽性対照つき）を見る。**GitHub には何もしない**
  - `test-check-design-review.py` - design-system のレビューの記録の検査と抜ける条件（#1621）と、`check-design-system.py` が指摘の表の候補を出す部分の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べて `python3 -I` で走らせ**（試料の正本は `test-check-design-system.py` の `base()` を読み込む）、記録の列と値ごとに崩した記録で違反、抜ける条件を 1 つずつ崩して 3（全部満たして 0・`暫定反映`・前の回の `確かめられない` の陽性対照つき）、
    検査が候補の行を出して spec-loop の本物の `design-gate.py` がその行を写すこと・実行の前後で一時ディレクトリの全部が変わらないことを見る。**本体の定数が `references/review.md` と、判定役の名前が `agents/` の定義とレビューのスキルの `subagent_type` と一致すること**（崩す陽性対照つき）も見る
  - `test-write-design.py` - design-system の `init` の書き込みと雛形（#1618）の回帰テスト（変異テストを含む）。**本体は `plugins/design-system/scripts/write-design.py` と `templates/`**。
    **一時ディレクトリに design-system と本物の spec-loop の写しを並べ、スキルの手順をスクリプトで再現する**（`hint` → `init` → `check-design-system.py` → spec-loop の `design-gate.py`）。
    書くのが 7 つだけ・Q&A 表を書き換えない・置いた直後に検査も関門も 0・書けないとき（置き済み・版・置き場所・引数・spec-loop・重ね合わせ）に 1 つも書かないことと、雛形の名前が `references/tree.md` と合うことを見る
