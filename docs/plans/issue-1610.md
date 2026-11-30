# Issue #1610: design-system: 雛形のリポジトリの原本と、公開の手順

cruise（親 #1632）の子の周。**利用者が不在の周**——線の出所: `/dev-loop:cruise 1632 --absent` の起動（再開。2026-11-30T07:59Z。台帳の確かめた線。台帳は親だけが書く）。

| 線 | 値 |
| --- | --- |
| 直す線 | 既定（出所: cruise の確かめた線） |
| 仕様の穴 | 推奨で決めて起票（確認の Issue は親が立てる） |
| マージ | 関門を通ればマージ（マージは親がする） |
| 周の途中の課題 | 外に出す |
| マージ前の判断 | 推奨で決めて起票（後退・未達を含む） |
| 実機確認 | 線なし（止まる） |

版の上げ方: **design-system を minor（0.8.0 → 0.9.0。雛形の原本と写すスクリプトを足す。0.x なので能力の追加を minor）**。dev-loop・spec-loop・screen-spec・platform-spec は触らない。
マージの直前に main を取り込んだら、main の先端の版から同じ上げ方で 1 つ上げ直す。

**外への公開はこの周でしない**（親の委譲文の指示。不在の線は外向きで取り消しにくい操作を許していない）——`gh repo create` などを打たない。原本と、公開の手順（利用者が打つコマンド）までを作り、公開そのものは受入基準 C3 の BLOCKED として扱う。

## 周の在り処

- ブランチ: `issue/1610-design-system-template`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1610`
- 切った元の参照: `origin/main`（`refs/remotes/origin/HEAD`）
- 起点コミット・周の base: `f0e28deb0a9c613edef59ba39dd4ee94ceecc6c9`

## 前の周から引き継ぐ前提

- Issue のコメント（2026-11-27）: 雛形の原本はデザインシステムのプラグイン（#1613 で足した design-system）の構成で決め直す。公開するのは雛形だけで、そこから作るリポジトリは非公開が既定——README の始め方は「Use this template」で**非公開**のリポジトリを作る手順にし、雛形の CI はサイトをどこにもデプロイしない。
- design-system の `README.md` の「子の Issue」の段 8: 雛形はガイドのリポジトリの形（`references/tree.md` の「ガイドのリポジトリ」）。正本のディレクトリは `design-system`（`CLAUDE.md` の `正本のディレクトリ:` の行。#1620）。
- 索引の形は #1619・#1605・#1607 のまま（`references/outputs.md`）。使う側の screen-spec の名指しは #1606（`settings.csv` の `デザインシステム,<持ち主>/<リポジトリ> <名前> <タグ>`）。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 推奨 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 公開リポジトリの名前（Issue は「周で利用者に確かめる」） | (a) `hdknr/design-system-template` (b) `hdknr/guide-template`（ガイドのリポジトリの形なので） | **(a)** | Issue の候補。雛形が持つ構成要素はデザインシステムだけで、名前で探す人はデザインシステムを探している。名前は写す手順の引数で、原本に焼き込まない（決め直しても原本は変わらない） |
| H2 | 生成物（索引・トークン・描画キット）を原本に置くか | (a) 原本には置かず、写すときに本物の生成器で作る (b) 原本に置き、`--check` で鮮度を見る | **(a)** | (b) は生成器の形が変わるたびに原本の写しが古くなり、Issue が避けたい「黙ってずれる」の形そのもの。(a) なら写すたびに今の生成器で作る。MkDocs のフックも同じで、写すときにプラグインの `templates/mkdocs/` から写す |
| H3 | 雛形の CI がどの版の道具で検査するか | (a) 写した元のコミットの claude-code-setup を取得して使う (b) いつも main の先端 | **(a)** | 写した元と同じ版の決まりで当たる（再現できる）。版を上げるのは写し直し（README の手順） |

開発者が決めた細部（利用者に見える結果を変えない。原本に書く）:

- H4 原本の置き場所は `plugins/design-system/templates/guide/`。リポジトリの中で効いてしまう名前（`.gitignore`・`.github/`・`CLAUDE.md`——入れ子の `CLAUDE.md` は Claude Code のセッションに読まれる）は別の名前で置き、写すときに直す。
- H5 写すスクリプトは `plugins/design-system/scripts/export-template.py <写す先>`。写す先が空でなければ何も書かない。写した元（design-system・spec-loop の版とコミット）は、プラグインを置いたリポジトリが git で、プラグインに未コミットの変更が無いときだけ書ける（そうでなければ止める）。

## 変更範囲

触る:

- `plugins/design-system/templates/guide/` — 新規。雛形の原本
- `plugins/design-system/scripts/export-template.py` — 新規。原本を写す
- `plugins/design-system/references/template.md` — 新規。雛形の原本（中身・写し方・公開の手順・CI）
- `plugins/design-system/references/` — `outputs.md`・`tree.md` の #1610 への言及
- `plugins/design-system/README.md` — 中身の表・子の Issue の段 8
- `plugins/design-system/skills/` — 版の 2 行だけ
- `plugins/design-system/.claude-plugin/plugin.json` — 版・description
- `.claude-plugin/marketplace.json` — 版・description
- `scripts/test-design-system-template.py` — 新規。回帰テスト
- `scripts/check-all.py` — 回帰テストの登録
- `.github/workflows/plugins.yml` — 回帰テストのステップ
- `CLAUDE.md` — design-system の項（原本・スクリプト・テスト）
- `docs/plans/issue-1610.md` — この計画

触らない: `plugins/screen-spec/`・`plugins/spec-loop/`・`plugins/platform-spec/`・`plugins/dev-loop/`（読む側は今のまま。雛形はその決まりに当てるだけ）・design-system のほかのスクリプトのコード（呼ぶだけ）・公開ページ（`docs/` の plans 以外）・GitHub のリポジトリの作成と設定（外向きの操作。C3）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: なし（新しい原本とスクリプトを足すだけで、既存のスクリプトの振る舞いを変えない——既存の回帰テストがそのまま通ることで見る）
プロパティテスト: なし（写すのは決まったファイルの組で、往復・冪等性・数値の境界の不変条件を持たない。写す先が空でないときに書かないことは例の試料で当てる）

## 乗るデプロイ経路

main へのマージでプラグインの配布（`marketplace.json`）と GitHub Pages の再ビルド（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。公開リポジトリは利用者が手順で作る（この周の経路の外）。マージは親がする。

## 周の大きさ（同じことを述べている箇所の数）

- 雛形の中身・写し方・公開の手順: `references/template.md`（原本）・`export-template.py` の定数と docstring・雛形の `README.md`（始め方。利用者向け）・`README.md`（指すだけ）・`CLAUDE.md`（要約）の 5 箇所。定数はテストが原本と突き合わせる。
- 分けない理由: 原本・写すスクリプト・テストは同じ受入基準（写した雛形が読み手に通る）を閉じるのに 3 つとも要る。

## 受入基準（不変条件 × 破りうる経路）

入口: `export-template.py`（CLI）・雛形の CI（`scripts/check-guide.py` を `.github/workflows/check.yml` が呼ぶ）・雛形を使う側（screen-spec の `write-screens.py init --design-system`・`add`・`check-screens.py`、design-system の `domain-rules.py`・`design-sources.py`）・`check-plugin-versions.py`・`check-skill-pointers.py`。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| C1 | **写した雛形を名指した案件で screen-spec の検査が 0**——原本を写した一時のガイドのリポジトリ（git、`release-v1`）を名指し、`init --design-system` → `add` → 項目の `部品` に雛形の部品 → `check-screens.py` が 0。#1605・#1607 の口（`domain-rules.py`・`design-sources.py`）も 0 | 原本の表・生成器・読み手のどれかが変わる | 写すときに本物の生成器で作り、テストで本物の読み手に当てる | テスト（陽性対照: 語彙の外の部品で 1） |
| C2 | **形式を壊すと赤**——原本の表の列（索引の列になる）・索引の形式の版・リンクの切れのどれを壊しても、テストが赤になる | 原本・写し・読み手の形式のずれ | テストが壊した写しで同じ流れを回す | 変異ごとに赤（壊さない写しで緑の陽性対照） |
| C3 | **公開リポジトリの README に写した元の版が書かれている**——写した README に design-system・spec-loop の版とコミットが入り、写しに置き換えの印（`{{`）が残らない。公開リポジトリそのもの（作成・Template repository の設定・push）は利用者の操作 | 写すスクリプト・公開の操作 | 写すスクリプトが書き込む | 写した README の行（テスト）。**公開リポジトリは BLOCKED**（下） |
| C4 | **写すスクリプトの安全**——写す先が空でない・プラグインに未コミットの変更がある・git でないときは 1 つも書かずに止める。原本・プラグインを書き換えない | 写すスクリプト | 書く前に確かめる | テスト（写す前後でプラグインが同じ） |
| C5 | **雛形の CI**——雛形の `scripts/check-guide.py` が、検査（違反で赤）・生成物の `--check`・`spec-profile/` の各層の表とリンク（タグの時点。作業ツリーとリポジトリの参照を変えない）を当てる。CI はデプロイしない | 雛形の CI | 写した雛形で回す | テスト（写した雛形で 0、リンクを切ると赤、生成物を古くすると赤）。GitHub Actions の上で走ることは未証明（下） |
| C6 | **非公開が既定**——README の始め方が「Use this template」で非公開のリポジトリを作る手順で、雛形の CI と `mkdocs.yml` がサイトを公開しない | 原本の文面 | 原本 | 原本を読む（テストが CI の定義に `deploy`・`pages` が無いことを見る） |
| C7 | 登録と版——design-system の版が 3 種類で揃って上がる・description が JSON 2 箇所で揃う・回帰テストが `check-all.py` と CI に載る・既存の歯止めが緑 | 版の据え置き・登録漏れ | `check-plugin-versions.py`・`check-version-bump.py`・`test-check-all.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: C1〜C7 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

### BLOCKED（手段が無い——利用者の操作が要る）

- **C3 の公開リポジトリ**（`github.com/hdknr/<名前>` の作成・Template repository の設定・写しの push）——外向きで取り消しにくい操作で、不在の線が許していない（親の指示）。無いのは**権限**。次善: 写した README の行をテストで見る。マージの後の確かめ方は PR コメントに書く。

### 証明できないもの（未証明）

- 雛形の CI が GitHub Actions の上で走ること（`actions/checkout` で写した元のコミットを取得できる・ubuntu の python で動く）——Actions を起こせない。同じ検査の本体（`check-guide.py`）は手元で走らせる。
- 「Use this template」で作ったリポジトリが非公開になること——GitHub の画面の操作。

**生成物の該当判定**: 生成物あり——雛形の索引・トークン・描画キットとフックは**写すときに作る**（原本に置かない。H2）。写した雛形で生成器の `--check` が 0 であることを C5 で見る。`skill-metrics.py` の生成ブロック・図の書き出しには触れない。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）
- 実装: `5e4cac75`（`check-all.py`（run-serial 越し）: 1 回目は `check-skill-pointers.py` だけが落ち（`references/template.md` の指し先）、直した 2 回目は 33 本 OK・87 本 CACHED・失敗 0）
- 1 パス目の起点（1 パス目の関門に渡した時点の HEAD）: `5e4cac75b5b9c241f3edba3c722a8e16080fd28c`
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-verifier-1-20261130T174000Z.md`（起こした時点で書いた。結果は下に）
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-code-review-1-20261130T174000Z.md`（同上）
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet。ツールは Read・Grep・Glob・Bash——書き込みツールなし）: 反証 1 件（V1-1）。呼び出しの結果は「報告を届けずに終わった」の形で、報告はファイルに終わりの印つきで届いた。委譲文 186 行を読んだと報告（親の `wc -l` は 185 行——末尾の改行の数え方の差で、全文を読んでいる）
- /code-review 1 パス目（high。スキルが分岐した背景の実行）: 指摘 8 件（CR1-1〜CR1-8）。委譲文 149 行を読んだと報告（親の `wc -l` と一致）
- 1 パス目の指摘対応: V1-1・CR1-1・CR1-2・CR1-3・CR1-4・CR1-7 を `ccfae87e` で直した。あわせて、関門が見なかった `check-plan-scope.py` の赤（雛形の `requirements.txt` が依存の定義に数えられる）を、雛形に依存の定義を置かない形で直した（README が入れ方を書く）。`test-design-system-template.py` は変異 12 本まで OK。`check-all.py`（`ccfae87e` の木。run-serial 越し）: 失敗 0。差分は 0 行でない——2 パス目を回す
- 割り目（手順 6）: 割らない（cruise の周）。残っているもの: Verifier 2 パス目と /code-review 2 パス目の両方
- Verifier 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-verifier-2-20261130T190000Z.md`（HEAD `ccfae87e` で起こした。結果は下に）
- /code-review 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-code-review-2-20261130T190000Z.md`（同上）
- Verifier 2 パス目（`dev-loop:dev-loop-verifier`・sonnet。ツールは Read・Grep・Glob・Bash）: 反証 0 件。1 パス目の直し 6 件を外の複製で当て直し、どれも届いていると報告。呼び出しの結果は「報告を届けずに終わった」の形で、報告はファイルに終わりの印つきで届いた
- /code-review 2 パス目（high）: 指摘 7 件（CR2-1〜CR2-7）。委譲文 166 行を読んだと報告（親の `wc -l` と一致）
- 2 パス目の指摘対応の起点: `ccfae87e5634f1dbf9cffb24924d67beafff5af2`（指摘対応を始める直前の HEAD）・終点: `8019aee9257034e43cda470080806e8565ffaea1`（直した行: CR2-1〜CR2-4。試料 4 つ（手で書く profile・リンクの切れ・BOM・hook の中）と、雛形の CI の変異 4 本・写すスクリプトの変異 1 本を足した。`test-design-system-template.py` は OK。`check-all.py`（`8019aee9` の木。run-serial 越し）: 失敗 0）
- 狭いパス: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-narrow-1-20261130T201500Z.md`（結果は下に）
- 狭いパス（`dev-loop:dev-loop-verifier`・sonnet。ツールは Read・Grep・Glob・Bash）: 反証 2 件（NP-1・NP-2）。委譲文 220 行を読んだと報告（親の `wc -l` は 219 行——末尾の改行の数え方の差）
- 満たしていない受入基準を直す（マージ前の判断の線。`absent-lines.md` の「満たしていない受入基準は、推奨を決める前にまず周が直す」）: NP-1（C4）。起点: `8019aee9257034e43cda470080806e8565ffaea1`・終点: `734bcaac4abb948c651d2fa1bfa779f6dfe1e249`。陽性対照（`<外>/nonexist/../../repo/newdir` に写す）: 起点で 0・木の中に `newdir/`（赤）、終点で 3・作らない（緑）。`check-all.py`（`734bcaac` の木）: 失敗 0
- 当て直し: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-redo-1-20261130T213000Z.md`（結果は下に）
- 当て直し（`dev-loop:dev-loop-verifier`・sonnet）: 反証 0 件。陽性対照を起点（赤: rc=0・`?? newdir/`）と終点（緑: rc=3）で走らせ直し、C4 を満たすと判定。テストの穴 1 件（RD-1）を記録として挙げた。委譲文 227 行を読んだと報告（親の `wc -l` は 226 行）。NP-1 は当て直しで消えた——満たしていない受入基準として残らない
- PR #1777。PR 側の CI の 1 回目: `spec-loop-tables` の `test-design-system-template.py` だけが落ちた——「木の中を書き方のまま比べる」の変異（2 パス目で足した）が、大文字と小文字を区別するファイルシステム（Linux）では等価で落ちない。手元（macOS）では落ちていた。
  起点 `555543ab4f63a14f36db5e9b7861483f0d79c1b8` の後に、その変異を区別するファイルシステムでは当てない直しを `88ad855a` で足した（C7。`check-all.py` 失敗 0）。この直しは当て直しの終点の後のコミットなので、直した差分だけに Verifier をもう 1 回当てる（2 回目の当て直し——親への報告で名指す）
- 当て直し 2: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1610-redo-2-20261130T194500Z.md`（結果は下に）
- 当て直し 2（`dev-loop:dev-loop-verifier`・sonnet）: 反証 0 件。区別する／しないファイルシステムを外の dmg で作って、変異が区別するほうでは等価（13 通りの入力で差 0）と確かめた。観察 1 件（O-1——`case_insensitive()` を常に False にする変異は手元でも緑。記録だけ）。委譲文 243 行を読んだと報告（親の `wc -l` は 242 行）
- PR #1777。PR 側の CI（先端 `ff15867c`）: 20 件 pass・1 件 skipping（deploy）。`check-gates.py --absent`: 照合を通った。PR コメントに関門の結果・BLOCKED と推奨・残課題を書いた
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` が 3）

```dev-loop-gates
周の base: f0e28deb0a9c613edef59ba39dd4ee94ceecc6c9
関門: Verifier 1 5e4cac75b5b9c241f3edba3c722a8e16080fd28c 反証=1
関門: /code-review 1 5e4cac75b5b9c241f3edba3c722a8e16080fd28c 指摘=8
関門: Verifier 2 ccfae87e5634f1dbf9cffb24924d67beafff5af2 反証=0
関門: /code-review 2 ccfae87e5634f1dbf9cffb24924d67beafff5af2 指摘=7
関門: 狭いパス ccfae87e5634f1dbf9cffb24924d67beafff5af2 8019aee9257034e43cda470080806e8565ffaea1 反証=2
関門: 当て直し 8019aee9257034e43cda470080806e8565ffaea1 734bcaac4abb948c651d2fa1bfa779f6dfe1e249 反証=0
関門: 当て直し 555543ab4f63a14f36db5e9b7861483f0d79c1b8 88ad855add1784c533d67310d46a3ccb7d3d6fdd 反証=0
受入基準: C1 満たす
受入基準: C2 満たす
受入基準: C3 BLOCKED 判断=マージ前の判断（後退・未達を含む）
受入基準: C4 満たす
受入基準: C5 満たす
受入基準: C6 満たす
受入基準: C7 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

### 1 パス目の採否の表（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1-1 | テストの「生成物を古くすると赤」の試料が項目の種類（語彙）を壊していて、赤の原因が検査の違反——鮮度のステップを消しても赤のまま | 示せる（Verifier が外の複製で鮮度のステップを消して rc=1 のまま） | C5 | 直す——索引に効く列（表示名）だけを変え、出力に生成物が古いことまで見る。検査の違反で赤になる試料も分けて足す |
| CR1-1 | 雛形の CI の「形式の版がその版の範囲」は、範囲を検査する当の `profile.csv` から作るので必ず通る | 示せる（版 2 にしても層の検査は OK） | C5（`check-guide.py` と `template.md` が述べる守り方が偽） | 直す——範囲は読み手が決めるので見ないと書き、主張を「版が数として読める・表の形・リンク」に弱める（生成した索引の形は生成器の `--check` が見る） |
| CR1-2 | `check-guide.py` の正本のディレクトリの読み方が spec-loop の `canon_dir` の写しで、全角のコロンなどで食い違い、正しい `CLAUDE.md` で CI が赤 | 示せる（全角のコロンで鮮度が 2） | C5。リポジトリの `CLAUDE.md` の「`canon_dir` もここに 1 つだけ置き」にも反する | 直す——取得した spec-loop の `merge-versions.py` を読み込んで `canon_dir` を呼ぶ |
| CR1-3 | 写す先がプラグインを置いたリポジトリの中でも止まらず、原本の中に写しを書く | 示せる（原本の下に写して `??` が出た） | C4 | 直す——写す先の実体がリポジトリの木の中なら 3 |
| CR1-4 | 生成器が失敗したときと印が残ったときに写す先を消すことを、テストが当てていない（2 つの変異が生き残る） | 示せる（変異が落ちない） | C3（印が残らない）・C4（作りかけを残さない） | 直す——試料と変異を足す |
| CR1-5 | README の始め方は最新のプラグインで生成物を作らせるが、CI は写した元のコミットで `--check` する——版が違えば CI が赤 | 示せない（版の違う生成器の出力の差はいま無い。将来の版の話） | 無し | 残課題 |
| CR1-6 | 置き換えの印の残りの照合が GitHub Actions の式 `${{ … }}` にも当たる | 示せない（今の原本は式を使わない） | 無し | 残課題 |
| CR1-7 | 写すのが作業ツリーで、無視されたファイル（`.venv/` など）も写り、README の「写した元: コミット X」が中身を表さない | 示せる（ルートの `.gitignore` が無視するファイルは `git status` に出ず写る——試料で示す） | C3（写した元が中身を表す） | 直す——`git ls-files` で追跡しているファイルだけを写す |
| CR1-8 | 写す途中の OSError で写す先が残る | 示せない（書けない環境を作っていない） | 無し | 残課題 |

### 2 パス目の採否の表（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR2-1 | 雛形の CI を git の hook の中（`GIT_INDEX_FILE` あり）で走らせると、一時のリポジトリの `git add` がガイドの本物の index に書き込む | 示せる（/code-review の実測: stage が変わり `git fsck` が壊れた index を報告） | C5（作業ツリーと参照を変えない） | 直す（狭いパスを当てる）——子の git から `GIT_*` を外し、`core.hooksPath` を空にする |
| CR2-2 | 雛形の CI の層の表とリンクの段を外しても、テストが緑——リンクを切る試料が鮮度でも落ちる | 示せる（/code-review が段を外した複製でテストを緑にした） | C5（リンクを切ると赤の証明） | 直す（同上）——鮮度に効かない手で書く profile の切れたリンクの試料で、出力にその段の NG が出ることを見る |
| CR2-3 | BOM の付いた `profile.csv` で雛形の CI が「引数が違う」で赤（spec-loop の読み手は受け付ける） | 示せる（実測） | C5（正しいガイドで赤） | 直す（同上）——`utf-8-sig` で読む |
| CR2-4 | 大文字と小文字を区別しないファイルシステムで、写す先を大文字小文字だけ違えると、木の中への写しを止める判定をすり抜ける | 示せる（macOS で実測） | C4 | 直す（同上）——実在するいちばん近い祖先から上を `os.path.samefile` で比べる |
| CR2-5 | 追跡しているシンボリックリンクを一時のリポジトリに写さず、切れたと誤って報告しうる | 示せない（試料で当てていない） | 無し | 残課題 |
| CR2-6 | 手元で雛形の CI を走らせると、利用者のグローバルの `core.hooksPath` の hook が一時のリポジトリの commit で走る | 示せない（未確認） | 無し | 残課題（CR2-1 の直しで `core.hooksPath` を空にするので、あわせて閉じる） |
| CR2-7 | 写す先の親ディレクトリを作ったまま、止めたときに残す | 示せない（未確認） | 無し | 残課題 |

### 狭いパスの採否の表（人間が決める——不在の線 `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）` で推奨を決める）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 振り分け（`found-lines.md`） | 採否 |
| --- | --- | --- | --- | --- | --- |
| NP-1 | CR2-4 の直しで、写す先に `..` を含む未作成のパス（`<外>/nonexist/../../<リポジトリ>/newdir`）を渡すと、木の中に書く——直す前（`ccfae87e`）は 3 で止まっていた | 示せる（Verifier の外の複製で、`8019aee9` は 0 で `?? newdir/`、`ccfae87e` は 3） | C4 | 直す（受入基準を破る・この周が持ち込んだ後退） | 満たしていない受入基準として周が直し、当て直しを 1 回当てる——実在する祖先を探す前に `resolve()` で `..` を畳む |
| RD-1（当て直し） | 木の中の判定を文字だけで `..` を畳む形（`os.path.normpath`）に書き換えても、テストの試料が落とさない——シンボリックリンクの後ろの `..` で木に戻る試料が無い | 示せる（Verifier の変異とプローブ。陽性対照つき） | 無し（終点の実装は正しい——テストの穴） | 記録だけ（後退でない・受入基準を破らない） | 残課題 |
| NP-2 | 雛形の CI の `core.hooksPath` を空にする行を外しても、テストが緑 | 示せる（Verifier の変異と、グローバルの hook の印で届いていることの陽性対照） | 無し（CR2-6 は残課題。テストの穴で、本体は正しく hook を走らせない——Verifier の陽性対照で原本は印を作らなかった） | 記録だけ（後退でない・受入基準を破らない） | 残課題 |

- 公開リポジトリの名前は H1 の推奨（`design-system-template`）。原本に名前を焼き込まない——写す手順の引数。決着: 採った（確認の Issue で利用者に確かめる）。
- 生成物を原本に置かない（H2）——写すたびに今の生成器で作る。決着: 採った。
- 雛形の CI は写した元のコミットの道具を使う（H3）。決着: 採った。

### 振り分け（`references/found-lines.md`。周の途中の課題 = 外に出す）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| CR1-5 README の手順の道具の版と CI の `ref` が食い違いうる | #1610 /code-review 1 パス目 | 示せない（将来の版の話） | 記録だけ（受入基準に無い。利用者に見える誤りになりうるので PR コメントで推奨を書く） |
| CR1-6 置き換えの印の照合が Actions の式に当たる | #1610 /code-review 1 パス目 | 示せない | 記録だけ（今の原本は式を使わない） |
| CR1-8 写す途中の OSError で写す先が残る | #1610 /code-review 1 パス目 | 示せない | 記録だけ |
| CR2-5 追跡しているシンボリックリンクを一時のリポジトリに写さない | #1610 /code-review 2 パス目 | 示せない | 記録だけ |
| CR2-6 利用者のグローバルの hook | #1610 /code-review 2 パス目 | 示せない | 記録だけ（CR2-1 の直しで `core.hooksPath` を空にした） |
| CR2-7 止めたときに作った親ディレクトリが残る | #1610 /code-review 2 パス目 | 示せない | 記録だけ |
| NP-2 `core.hooksPath` の行を外してもテストが緑 | #1610 狭いパス | 示せる（陽性対照つき） | 記録だけ（テストの穴。後退でない） |
| RD-1 文字だけで `..` を畳む形をテストが落とさない | #1610 当て直し | 示せる（陽性対照つき） | 記録だけ（テストの穴。後退でない） |
| O-1 `case_insensitive()` を常に False にしても手元のテストが緑 | #1610 当て直し 2 | 示せる | 記録だけ（テストの穴。後退でない） |

直す: NP-1（狭いパス。受入基準 C4 を破る・この周が持ち込んだ後退）——満たしていない受入基準として周が直し、当て直しで消えた。マージ前の判断に回るものは C3 の公開リポジトリ（BLOCKED）だけ。

## 手順 8 の記録

- 切り分けの層: 戻す学びは無い（指摘は写すスクリプトのパスの判定と雛形の CI の git の扱いの端に集中し、仕事の切り方を変えても同じ作業が残る）。焼き戻す学びなし。
- 効いた行: V-01
- 効いた行: V-05
- 効いた行: V-06
- 効いた行: V-08
- 効いた行: R-01
- 効いた行: R-02
- 効いた行: R-04
- 効いた行: R-05

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H3 と C3 の公開リポジトリの確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
