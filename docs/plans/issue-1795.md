# Issue #1795: spec-loop: MkDocs の雛形に、レビュー成果物の並びの目次と「表が無い（未検討）」の表示を足す

親 #1633 の「決めたいこと」の 4 の推奨案。spec-loop の MkDocs の雛形（`plugins/spec-loop/templates/mkdocs/`）に、レビュー成果物の並びで頁を辿れる目次を足し、表の無い項目を「表が無い（未検討）」と出す。
#1795 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。

## 周の形

- cruise #1633 の子の周。**不在の周**（`/dev-loop:cruise 1633 --absent` の起動・2026-12-01T08:27Z）。マージは親。
- 確かめた線（出所: 利用者の確認（起動時・親 Issue #1633 の `cruise:` の行・指紋 847d284895b6・2026-12-01T08:26:13Z、配布を見せて確かめた））:
  マージ = 関門を通ればマージ／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／直す線 = 既定／周の途中の課題 = 外に出す／仕様の穴・実機確認: 線なし（`.claude/dev-loop.md` の不在の線も無い → 既定＝止まる）。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor で上げる**（0.147.0 → 0.148.0。雛形のフックが描くものを足す）。並行の #1793 も spec-loop を上げるので、マージの直前に親の頼みで main を取り込み、main の先端の版から minor で 1 つ上げ直す（cruise の `references/parallel.md` の「版とマージの順」）。
- 並行の周: #1793（spec-review の手順）。触るファイルは版の行（`plugin.json`・`marketplace.json`・各 `SKILL.md` の版の 2 行）のほかは重ならない——spec-review の `SKILL.md` の本文と `agents/` は触らない。

## 変更範囲

触る:

- `plugins/spec-loop/templates/mkdocs/hooks/spec_loop_pages.py` — `review` の印（レビューの目次）を描く描画関数と、項目の並びの写し `REVIEW_ITEMS`。決定表などの表を描く関数を、見出しの深さと版の中のパスを受ける形に分ける（今のページの出力は変えない）
- `plugins/spec-loop/templates/mkdocs/docs/review.md` — レビューの目次の表示用ページ（新規）
- `plugins/spec-loop/templates/mkdocs/docs/index.md` — 表紙からレビューの目次へのリンク
- `plugins/spec-loop/references/tree.md` — 「ドキュメントのツール」にレビューの目次（並び・項目ごとの出どころ・アンカー・未検討の表示・報告に添える頁）の原本と、フックを取り込む版の行。冒頭のツリーに `docs/review.md`
- `scripts/test-init-mkdocs.py` — 目次・未検討の表示（陽性対照つき）・写しと原本の突き合わせの試料と変異。空の根に写るファイルの一覧
- `plugins/spec-loop/.claude-plugin/plugin.json`・`.claude-plugin/marketplace.json`・`plugins/spec-loop/skills/*/SKILL.md` の版の 2 行 — 版
- `docs/plans/issue-1795.md` — この計画

触らない:

- `plugins/spec-loop/skills/spec-review/SKILL.md` の本文（手順 7 の報告の形）——#1793 が報告の形を入れる。この周は報告に添える頁の決まりを原本（`tree.md`）に書くだけで、spec-review の報告の形からそこを指す 1 行は #1793 の後に回す（下の「未解決の判断」）
- `init-mkdocs.py`——雛形を全部写すので、本体は変えない
- screen-spec のフック・モックの作り方（#1098）——今までどおり
- proposal の提案書・仕様書の生成（Issue の範囲の外）

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

プラグインの配布（main へのマージでカタログの版が進む）。公開サイト（`docs/`）の公開ページは触らない（計画ファイルは公開されるが中身はこの周の記録）。

## 周の大きさ

同じことを述べている箇所:

- 目次の並びと項目ごとの出どころ: 原本 1（`tree.md` の「ドキュメントのツール」の表）と写し 1（フックの `REVIEW_ITEMS`）。**分けない理由**: フックは正本リポジトリへ写されて単独で動くので原本を読めない——ほかの写し（`QA_COLUMNS` など）と同じく、`test-init-mkdocs.py` が突き合わせる。親 #1633 の「レビュー成果物」の 2 と Issue の並びは要求で、原本は `tree.md`。
- 写すページの一覧: `tree.md` の冒頭のツリー・「ドキュメントのツール」の写すもの・テストの `EXPECTED_EMPTY`——今までと同じ形で 1 行ずつ足す。

## verify の受入基準（不変条件 × 経路）

不変条件:

- **I1**: 雛形を写した正本の `docs/review.md` は、レビュー成果物の並び（概要・機能・UI とモック・データ構造・権限・外部連携・業務フロー・運用フロー・システム構成・移行・受入・範囲の外・費用とスケジュール・前の版からの変更）の目次と、項目ごとの節を描く。
- **I2**: 表（ファイル）を置いていない出どころは、黙って空にせず「表が無い（未検討）」（図・文書・画面の表・モックはそれぞれの名詞）と出す。置けば消える。
- **I3**: 今までのページ（`qa`・`decision_table`・`infra`・`glossary`・`mocks` の印）の出力は変わらない。モックは今までどおりフック（#1098）で作ったものを `mocks.md` に載せる。
- **I4**: 並びと出どころの原本は `tree.md` にあり、フックの写しと一致する（テストが突き合わせる）。

経路（目次が描かれる・読まれる入口。差分からではなく、正本の MkDocs と雛形の入口から数えた）:

| 経路 | 不変条件 | どう守るか |
| --- | --- | --- |
| P1: 空の正本に `init-mkdocs.py` で雛形を写し、`mkdocs build`／`serve` する | I1・I2・I3 | 雛形に `docs/review.md`（`review` の印）を置き、`init-mkdocs.py` が全部写す |
| P2: 既に雛形を写した正本（新しい雛形が届かない） | I1・I3 | `tree.md` の取り込みの行（手順 4 の形でフックを取り込み、`docs/review.md` を写す） |
| P3: 正本の任意のページに `review` の印を書く（版の下のページを含む） | I1・I2 | リンクを印のページからの相対で書く（`PAGE_RENDERERS`） |
| P4: 綴りだけ違う版の中のファイル・一覧を読めないフォルダ | I2 | 既存の `lookup`／`lookup_dir` で探し、警告する（黙って「未検討」と読まない） |
| P5: ほかのプラグインのフックを登録した正本（screen-spec の生成したモック） | I3 | `mocks.md` へリンクし、口（`spec_loop_mocks`）の描き方は変えない |
| P6: 表示用のページ（`glossary.md` など）を持たない正本 | I1・I2 | 表を目次のページにそのまま描く（リンク先の無いリンクにしない） |
| P7: spec-review の回の終わりの報告 | I4 | 報告に添える頁（項目のアンカー）の決まりを `tree.md` に書く（報告の形から指すのは #1793 の後） |

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | 雛形を写した正本で、上の並びの目次が出る（14 項目がこの順で、目次のリンクが項目の節のアンカーに当たる） | `test-init-mkdocs.py` の試料（空の根に `init-mkdocs.py` で写し、写した `docs/review.md` をフックで描く） |
| A2 | 表を置いていない項目が「表が無い（未検討）」と出る。表を置くと消える（陽性対照） | 同上の試料（同じ項目に表を置く・置かない） |
| A3 | 雛形のフックの写しと本体の突き合わせ（`test-init-mkdocs.py`）が通る——今までの試料・変異が全部通り、足した写し（`REVIEW_ITEMS`）が `tree.md` の原本と一致する | `test-init-mkdocs.py` |
| A4 | spec-loop の版を上げ（3 種類が 0.148.0）、`check-all.py` が通る | `check-plugin-versions.py`・`check-all.py`（run-serial 越し） |
| A5 | 今までのページの出力が変わらない（I3）・モックは `mocks.md` へのリンクで、フックの口は変えない | 今までの試料（`hook_*`）がそのまま通る・`test-screen-spec-pages.py` |
| A6 | 足した文が述べる事実が正しい（出どころのパスが `tree.md` の冒頭のツリーと合う・指した節が実在する・取り込みの版が上げた版と合う） | 関門が実物で確かめる |
| A7 | 掛け算: 受入基準を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（2 パス目が「該当なし」なら 1 パス目だけ）に渡す | 計画の関門の進捗 |

- 未証明: なし。**本物の `mkdocs build` は CI に無い**（MkDocs と Material の組を入れていない——`test-init-mkdocs.py` の docstring）が、手元（このリポジトリの `.venv` の MkDocs 1.6.1・Material）で、
  空の根に `init-mkdocs.py` で写した正本に試料（Q&A 表・用語集・機能一覧・業務フロー・画面の仕様書・範囲の文書・v2 の機能一覧と `removed.csv`）を置いて `mkdocs build --strict` を回し、
  0 で終わること・`site/review.html` の目次の 14 のリンク（`#review-…`）がどれもページの `id` に当たること・相対のリンク（`glossary.html`・`mocks.html`・画面の仕様書・業務フローの `.svg`・範囲の文書）がどれも `site/` の中のファイルに当たることを確かめた（手順 5。PR に貼る）。
- 生成物: **なし**——図（drawio）・`SKILL.md` の測定値（dev-loop の §8.2）は触らない。版の 3 種類の一致は `check-plugin-versions.py` が見る。
- プロパティテスト: なし（描くのは決まった 14 項目の並びと在る／無いで、入力の空間の広い往復・冪等性・境界を持たない）
- 差分テスト: なし——振る舞いを変えない周ではない（印を足す）。今までのページの出力が変わらないこと（I3）は、今までの試料が出力の文字列をそのまま見ている（`hook_decision_table` など）ことで確かめる。

## 未解決の判断・確認待ち

- Issue の「やること」4（spec-review の回の終わりの報告に、追従した成果物をサイトのどの頁で見られるかを添える）: **#1793 が報告の形を入れる前なので、決まりの原本（項目ごとのアンカーと「報告に添える」）を `tree.md` に書き、spec-review の `SKILL.md` は触らない**（親の指示——#1793 の範囲に広げない）。spec-review の報告の形からこの原本を指す 1 行は #1793 のマージの後に要る。受入基準には入っていない（Issue の受入基準は A1〜A4）。PR に `Refs` で残し、親に報告する。

## 起票

- この周の起票: 0 件（周の途中の課題 = 外に出す。起票の候補は PR コメントに書き、確認の Issue は親が立てる）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1795-mkdocs-review-toc`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1795`・起点 `a4883ca1`・base `origin/main`（`refs/remotes/origin/HEAD`）= `a4883ca1a1f6a5b591c70c9447be24b25dab6941`
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 交絡: 実験なし（実機確認は手元の `mkdocs build --strict` で、陽性側も見た——目次のリンクがアンカーに当たる・相対のリンクが `site/` のファイルに当たる。試料は scratchpad の `mkverify1795.sh`）
- 1 パス目の指摘対応の起点: `5f966fac417e823665dd87ebdc106d3cec08677d`（1 パス目の関門に渡した時点の HEAD）
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1795-verifier-1-20261201T101757Z.md`）と `/code-review`（high。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1795-code-review-1-20261201T101757Z.md`）を起こした
- 1 パス目の結果: Verifier 反証 0 件（読んだ指示ファイル 260 行・委嘱ファイル 79 行——`wc -l` と一致。`mkverify1795.sh` を回し直して build 0・アンカー 14 件当たる）、`/code-review`（high）指摘 10 件（CR1-1〜CR1-10。important 2・nit 8）。どちらも報告のファイルに終わりの印つきで在った
- 差し戻し（1 パス目）: あり——CR1-2・CR1-6・CR1-9 を直した。残課題は CR1-1・CR1-3〜CR1-5・CR1-7・CR1-8・CR1-10。指摘対応の差分は 0 行でないので 2 パス目を回す
- 2 つ目の割り目: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2 パス目）と `/code-review` 2 パス目の両方
- 2 パス目: Verifier（sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1795-verifier-2-20261201T102838Z.md`）と `/code-review`（high。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1795-code-review-2-20261201T102838Z.md`）を `c0313f671fc02feda488b79a9ae496cea1dccbea` に起こした
- 2 パス目の指摘対応（狭いパス）の起点: 2 パス目の関門の報告を受けた時点の HEAD（指摘対応に入る前に書く）
- 不安定なテスト: なし

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 目次をどこに置くか | 新しいページ `docs/review.md`（`review` の印）に置き、表紙からリンクする（採った） | `mkdocs.yml` の nav は書かない決まり（自動）。印で描けば、ほかのページと同じく CSV を写さずに描ける |
| 表示用のページを持たない表（機能一覧・データモデルなど）をどう見せるか | 目次のページの項目の節に、決定表と同じく見出しの行どおりの表として版ごとに描く（採った） | 頁を辿れる目次にするには、辿る先が要る。ページを 14 個増やすより、項目の節に描くほうが小さい |
| 表示用のページを持つ表（用語集・決定表・基盤要件・モック）の扱い | ページがサイトに在ればリンクにし、無ければ表をそのまま描く（モックは描かずにページが無いと書く） | 同じ表を 2 か所に描かない。古い正本（ページを写していない）でも辿れる |
| 「前の版からの変更」の中身 | v2 以降の版のディレクトリに置いたファイルの一覧と `removed.csv` を描く。v1 だけなら「前の版が無い（v1 だけ）」 | v2 以降には差分だけを置く決まり（`versions.md`）なので、置いたファイルが足した・変えたもの。フックは単独で動き、重ね合わせ（`diff-versions.py`）を読み込めない |
| 版を重ね合わせるか | 重ね合わせない（ほかの印と同じく版ごと） | フックは単独で動く。`qa`・`decision_table` と同じ |
| デザインシステムの表（`requirements/design/data/`）・`design/sources.csv` を UI に入れるか | 入れない | Issue の並びと #1633 の「レビュー成果物」の 2 に無い。任意の構成要素で、design-system のプラグインが自分のサイトを持つ |

### 採否の表（1 パス目）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR1-1 | 「前の版からの変更」が `removed.csv` を丸ごと描くので、内部の層の `D-` の行と理由が出る | 示せる（`v2/removed.csv` に `Q&A,D-001,…`） | 無し（I1〜I4 は内部の層を描かないことを言わない。`spec/qa-dev.csv` 自体も MkDocs がそのままサイトに写すので、新しく見える範囲は増えない） | 残課題 |
| CR1-2 | UI モックだけ綴り違い・一覧を読めないフォルダを警告せずに「モックが無い（未検討）」と出す | 示せる（`v1/Requirements/mocks/a.html` で警告 0 件。直す前の `5f966fac` のフックで 0 件・直した後で 2 件——陽性対照） | I2（経路 P4「警告する（黙って未検討と読まない）」） | 直す |
| CR1-3 | 画面の節が `common.md` を画面の仕様書として並べる | 示せる | 無し | 残課題 |
| CR1-4 | v2 の `Removed.csv`（綴り違い）を警告せず「置いたもの」に数える | 示せる | 無し（黙って落とさず、置いたものとして名指す） | 残課題 |
| CR1-5 | 書き出しの無い `er.drawio`・`infra.drawio` でも「図が無い（未検討）」 | 示せる | 無し（出どころは書き出しの `.svg`——原本の表のとおり） | 残課題 |
| CR1-6 | テストの「出どころが冒頭のツリーに在る」は名前しか見ないのに、docstring がパスまで見ると読める | 示せる（`review_copy_mismatches` の比べ方） | A6（述べる事実が正しい） | 直す（docstring を「名前が在る」に弱めた） |
| CR1-7 | 画面の表だけで screen-spec のフックを登録していない正本でも、モックのページへリンクする（辿った先は「まだ無い」） | 示せない（モックのページ自体が「まだ無い」と書くので、黙った食い違いではない） | 無し | 残課題 |
| CR1-8 | 綴り違いの表に警告と「表が無い（未検討）」が並ぶ | 示せる | 無し（警告は出るので黙っていない。綴りどおりの表は無いのが事実） | 残課題 |
| CR1-9 | 報告に添えるアンカーを `review.md#…` と書いたが、サイトの URL は `review.html#…` | 示せる（雛形の `use_directory_urls: false`） | A6 | 直す（サイトの URL と正本の中のリンクを分けて書いた） |
| CR1-10 | 版が 1 つも無い正本でも「前の版が無い（v1 だけ）」 | 示せない（コードを読んだだけ。版の無い正本ではほかの項目も全部未検討） | 無し | 残課題 |
