# spec-loop の回帰テスト（表・関門・画面の参考）

> 読むとき: spec-loop の PPTX・Q&A 表・抜ける条件・各 CSV・関門・置き場所・scaffold の画面と TypeScript のテストを触るとき。

- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `test-qa-to-pptx.py` - spec-loop の PPTX 生成の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**PowerPoint・LibreOffice で開けることは見ない**
    （CI に無い）——見るのは部品の揃い・XML の整形式・載る行・出力の決定性
  - `test-check-qa-csv.py` - spec-loop の Q&A 表の検査の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**（`test-find-cycle.py` と同じ形）。
    **本体の定数が `references/qa-csv.md` の表と一致することも見る**——決まりの原本は
    `references/` で、本体の定数はその写しなので
  - `test-check-spec-exit.py` - spec-loop の抜ける条件 1 の判定の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**未決定の印が `references/spec-exit.md` の表と
    一致することも見る**（`test-check-qa-csv.py` と同じ形）
  - `test-proposal-pptx.py` - **提案書・仕様書の PPTX の既定のデザイン**（#1289）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/` にある**。
    合成の材料（Q&A 120 件・費用 22 行・工程 14 行・図）を渡し、**描画はせず**構造（費用が別のページ・どの行も 1 度ずつ・ガントチャートの ◆ と網掛け・カードを割っても箇条を落とさない・別紙に全件・PNG の部品）を見る。
    **偽の `rsvg-convert`（`SPEC_LOOP_RSVG`）で、drawio の代わりの文字が変換の入力から消えることも見る**。描画の実機の結果は PR に貼る
  - `test-check-pptx-render.py` - **PPTX の描画の確かめ**（#1289）の回帰テスト（変異テストを含む）。**偽の `soffice`・`pdftotext`・`pdftoppm` を `PATH` の先頭に置く**（残りは `/usr/bin:/bin`）。
    手元に本物の道具があれば、収まる枚は 0・はみ出す枚は 1 も見る（無ければ「走らせていない」と言う）。
    **道具があっても描画できなければ（本体が 2・3・時間切れ）、本体の理由を出して「確かめられない」と言い、3 で終わる——緑にも NG にもしない**（#1359。読み分けは docstring を正とする）
  - `test-check-feasibility-csv.py` / `test-schedule-to-gantt.py` / `test-check-signoff.py` /
    `test-build-proposal.py` - spec-loop の段 3（#218）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。照合と提案書のテストは**一時ディレクトリに本物の git リポジトリと
    タグを作って**当てる（`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）。
    **`test-build-proposal.py` は子プロセスだけで判定する変異を作業者のプールで同時に当てる**（#1555。`--jobs N`、既定と上限 4。`check-all.py` が入れ子として親の半分を渡す）
  - `test-check-design-csv.py` - spec-loop のシステム設計書の成果物の表の検査（#957）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**本体の定数が `references/tree.md` の「システム設計書の成果物」と `references/nfr.md` の
    「性能のほかの種類」の表と一致することも見る**（`test-check-qa-csv.py` と同じ形）
  - `test-check-infra-csv.py` - spec-loop の基盤要件の表の検査（#950）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**本体の定数が `references/tree.md` の「基盤要件」の表と一致すること・
    根拠の Q&A の状態の名前が `check-qa-csv.py` の状態にあることも見る**（`test-check-design-csv.py` と同じ形）。
    **末尾の任意の列 `profile の行` の試料と、spec-loop の `scripts/`・`templates/` が platform-spec の名前を探す・求める先に持たないこと（`profile-gate.py` だけを除く——#1457。名前を植える陽性対照つき）も見る**（#1456）
  - `test-profile-gate.py` - spec-loop の外部の profile の関門（#1457）と、それを当てる `scaffold.py`・`build-proposal.py` の口の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。一時ディレクトリに本物の spec-loop の写しを置き、隣に本物の platform-spec の写しか、終了コードと受けた引数を記録する偽物を置く・置かない・名指す。
    **陽性対照: 同じ置き方で `profile の行` に値があれば呼ぶ**（値が無ければ呼ばない）。scaffold・提案書の正本の試料は `test-scaffold-screens.py`・`test-build-proposal.py` を読み込む。
    プラグインのキャッシュの形は一時の `CLAUDE_CONFIG_DIR` に作る——利用者の `~/.claude` は読まない。**変異の数は docstring の「守ること」の行の数と同じ**。口も壊して見る
  - `test-design-gate.py` - spec-loop のデザインシステムの表の関門（#1620）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/` にある**。
    読み替えは、受けた引数を出して決めた終了コードで終わる偽の design-system を隣に置く・名指す・キャッシュの記録に書く（一時の `CLAUDE_CONFIG_DIR`）で当てる。
    本物の design-system の写し（#1618 の検査を持つ）が隣なら見つかって本物の検査が走り、検査を外した写しは見つからない側（4）。**陽性対照: 同じ未定のデザインの表で、画面の関門は 0**
  - `test-canon-dir.py` - 正本のディレクトリの名前（#1620）の回帰テスト。**原本（spec-loop の `merge-versions.py` の `canon_dir`）と dev-loop の写しを同じ試料で突き合わせ**（写しを崩す陽性対照つき）、
    同じ中身を `docs/`（行なし）と `design-system/`（行あり）に置いた双子の正本で、正本のディレクトリを自分で決める入口の全部（spec-loop の 12・dev-loop の 2）が同じ結果を返すことを見る。
    **陽性対照: 行を外した `design-system/` の正本ではどの入口も違う結果になる**。一時ディレクトリの git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える
  - `test-spec-loop-dir.py` - spec-loop の置き場所（#1945）の回帰テスト。**原本（spec-loop の `merge-versions.py` の `spec_loop_dir`）と dev-loop の写しを同じ試料で突き合わせ**（写しの版の判定を崩す陽性対照つき）、値の性質（標準ライブラリの `random`。seed は出力に出す。原本の版の判定を外す陽性対照つき）と、直下に置いた正本と行で置き場所を決めた正本・既定の置き場所の正本の双子で、置き場所を自分で決める入口（scaffold・green-list・review-meeting・mock-review・judge-runs blind・`--spec-loop-dir`）が置き場所を読み替えれば同じ結果を返すこと（**陽性対照: 行を外した正本では scaffold が違う結果になる**）、拒否が入口まで届くこと、`init-mkdocs.py` の写し方、置き場所の下を `render-diagrams.py`・screen-spec の `build-mock.py` が数えないこと（置き場所の外は数える陽性対照つき）、readiness が製品のリポジトリの置き場所を読むことを見る。一時ディレクトリの git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える
  - `test-screen-gate.py` - spec-loop の画面の表の関門（#1097）と、それを条件 1 に入れる `check-spec-exit.py` の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/` にある**。**一時ディレクトリに本物の spec-loop の写しを置き、隣に本物の screen-spec の写しを置く・置かない・偽物を名指す**で当て、
    正本の試料は `test-check-screens.py` の `base()` を読み込む。**陽性対照: 同じ「未定」の正本で、画面の関門を当てない条件 1 は 0**。プラグインのキャッシュの形は一時の `CLAUDE_CONFIG_DIR` に作る——利用者の `~/.claude` は読まない
  - `test-scaffold-screens.py` - spec-loop の scaffold の画面の表の参考資料と生成したモック（#1099）の回帰テスト（変異テストを含む）。
    **本体は `plugins/spec-loop/scripts/scaffold.py`**。**一時ディレクトリに本物の spec-loop と screen-spec の写しを並べ、本物の `scaffold.py` と生成器を走らせる**
    （正本の試料は `test-screen-gate.py` の `reflected()` を読み込む）。**生成器の版だけを変えた v2 で本文 0 件と、陽性対照（中間表現を直せば変更）**、
    照合（`check-signoff.py`）が画面の表だけの違いを拾うこと（陽性対照つき。一時の git リポジトリで、`HOME`・`GIT_CONFIG_GLOBAL` を差し替える）も見る
  - `test-scaffold-typescript.py` - spec-loop の scaffold の TypeScript の生成器（#2016）の回帰テスト（変異テストを含む）。**本体は `plugins/spec-loop/scripts/scaffold.py`**。
    正本の試料は `test-scaffold.py` を読み込み、基盤要件の言語だけを `TypeScript` にして写した本物の `scaffold.py` を走らせる。生成物の名前と中身・本文の走らせ方と口の文言・名前の決まり・言語を替えた v2（両向き）・Node の無い `--red-check` を見る。
    **Node（22.18 以上の 22 系か 23.6 以上）があれば、ケースの種類ごとに実装が無ければ「未実装: 」で失敗・TypeScript で書いた正しい実装で緑・壊した実装で名指したケースが赤になることを `node --test` の TAP の出力で見る**。
    **CI の Node が古いか無ければその部分を走らせず、そう言う**——その部分の結果は PR に貼る
