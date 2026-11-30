# Issue #1740 — formal-checker.md は actions に全部の行為を書けと言い、formal-statechart.py は skip と重なる行為を拒むので、状態遷移図が作れない

cruise #1632 の子の周（不在の周）。

## 確かめた事実（Issue の主張を実物で）

- `plugins/spec-loop/agents/formal-checker.md` の「図の対応」は、`actions` を「全部の行為に書く。」、`skip` を「描かない行為（`Done` など）」とだけ書き、重ねてはならないとは言っていなかった（c4141be4 の 98〜99 行）。
- `plugins/spec-loop/scripts/formal-statechart.py` の `read_view` は `set(skip) & set(named)` が空でなければ `actions と skip に同じ行為がある` で 1 にする（同じ版の 401〜402 行）。docstring の対応の表も「`actions` と重ねない」と書く。
- 同じ形の対応表を持つ `tlc-trace.py` も `actions` と `skip` の重なりを止める（docstring が「重ねない」と書く）。Formal Checker は「対応表の形はスクリプトの docstring を正とする」と指すだけで、食い違う文面を持たない。
- `references/tree.md` の「状態遷移図」は「行為ごとの言葉」とだけ書き、「全部」とは言わない——食い違いは `formal-checker.md` の 1 箇所だけ。

## 決めたこと（提案のどちらか）

**提案 1（`formal-checker.md` を直す）を採り、スクリプトの検査は緩めない。** 提案 2（スクリプトが `skip` の行為を `actions` から無視する）は採らない——
1 つの行為に「描く」と「描かない」の 2 つの決まりが当たる対応を、どちらを採ったか言わずに通すことになり、同じ形の表を持つ `tlc-trace.py`（重ねると 2）とも分かれる。
あわせて、判定役が返す前に自分の対応で重なりを確かめることを「手元で確かめてから書く」に足す（Issue の事例では判定役が「入れていない」と報告しながら入れていた）。
スクリプトを判定役のディレクトリに当てる口（`--check-view` のようなもの）は足さない（下の「触らない」）。

## 変更範囲

触る:

- `plugins/spec-loop/agents/formal-checker.md` — 「図の対応」の `actions`・`skip` の書き方と、手元の確かめ
- `plugins/spec-loop/scripts/formal-statechart.py` — docstring の「守ること」に重なりを通さない行を足すだけ（挙動は変えない）
- `scripts/test-formal-statechart.py` — 重なりの試料・変異・文面の突き合わせ（陽性対照つき）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の行だけ
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1740.md` — この計画

触らない:

- `formal-statechart.py` の挙動（重なりを拒む検査はそのまま。上の「決めたこと」）
- `tlc-trace.py`（同じ決まりを既に持つ。Formal Checker は docstring を指すだけ）
- 判定役のディレクトリに対応だけを当てる口（`--check-view` など）——Issue は任意として挙げる。足すとスクリプトの入口が増え、この周の受入基準の外。残課題として PR コメントに書く
- `references/tree.md`・spec-review・formal-baseline の文面（「全部の行為」と言っていない）
- `CLAUDE.md`（テストの項は「図と状態グラフの突き合わせ」を言うだけで、足した突き合わせは同じテストの中。版を言う行も無い）

- 依存の追加・更新: なし
- 仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
- 版の上げ方: spec-loop を patch（0.145.0 → 0.145.1。記述の誤りの修正）。マージの直前に main の先端の版から patch で 1 つ上げ直す
- 複製の数: `actions` と `skip` を重ねない決まりは、本体の docstring の対応の表（原本）・`formal-checker.md`（判定役への頼み方）の 2 箇所。役が違う（スクリプトの形の原本と判定役の書き方）ので分けない。テストが 2 つを突き合わせる
- 生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図も触らない）
- プロパティテスト: なし（対応の重なりは集合の交わりの有無の 1 分岐で、例の試料で両方の枝を当てられる）
- 差分テスト: なし（挙動を変えない周ではない——文面の修正と、既存の挙動の試料の追加。旧い実装を正解にする書き直しではない）

## 乗るデプロイ経路

main へのマージでプラグインの配布（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 受入基準（不変条件 × 経路）

| # | 不変条件 | 破りうる経路 | 守り方・証明 |
| --- | --- | --- | --- |
| 1 | Formal Checker の定義の「図の対応」の書き方どおりに書いた対応は、`formal-statechart.py` の対応の検査（`read_view`）に重なりで拒まれない——`actions` に `skip` の行為を書けと読める文が無い | `actions` の項／`skip` の項／「手元で確かめてから書く」／同じ定義のほかの節（反例・保存したモデルを渡されたとき）／spec-review・formal-baseline・`references/tree.md` が対応の書き方を言い換える箇所 | 文面の修正と、テストの文面の突き合わせ（#1740 の前の文面で食い違うと言う陽性対照）。ほかの言い換えの箇所は grep で「全部の行為」が無いことを見る |
| 2 | `formal-statechart.py` は `actions` と `skip` に同じ行為がある対応を 1 で拒み、`--out` に触らない（挙動を変えない） | `--out` あり／なし・本体・陽性対照 | 新しい試料（`--out` あり）と、検査を外す変異が試料で殺されること |
| 3 | 同じ形の対応表を持つ `tlc-trace.py` の決まり（重ねない）と食い違わない | `formal-checker.md` の対応表の頼み方 | 読む（`tlc-trace.py` の docstring を指すだけで、言い換えない） |
| 4 | 版が 3 種類の箇所で揃う | `plugin.json`・`marketplace.json`・spec-loop の全 `SKILL.md` の 2 行 | `check-plugin-versions.py`・`check-all.py` |
| 5 | 必須の組み合わせ: 受入基準を Verifier・`/code-review` の両方に 1・2 パスで渡す（2 パス目が「該当なし」なら 1 パス目の 2 つ） | — | 関門の記録 |

### 証明できないもの（未証明）

- 判定役（モデル）が直した文面のとおりに `actions` と `skip` を重ねずに書き、返す前に確かめること——この環境では本物の spec-review を回して判定役の振る舞いを確かめられない（`claude` を起こす eval は CI から呼ばず、この周では回さない）。
  機械で確かめるのは、文面が本体の検査と食い違わないことまで。PR コメントで人間のレビューに回す。

## 未解決の判断・確認待ち

- なし（不在の周。仕様の穴は無い——道具の文面と検査の食い違いで、利用者に見える振る舞いは変えない）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1740-statechart-skip-actions`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1740`・起点 `c4141be4`・base は参照 `origin/main` の merge-base `c4141be467abbee16035d8427895b33e0bbf51b3`
- 割り目（手順 4）: 割らない（cruise の周）
- 直す線: 既定（出所: cruise の確かめた線）
- マージ前の判断: 推奨で決めて起票（後退・未達を含む）（出所: cruise の確かめた線）
- 1 パス目の指摘対応の起点: `960708f48341a3bb19e4b886289f45e6cdddfd7b`（1 パス目の 2 つの関門に渡した HEAD）
- Verifier 1 パス目（dev-loop:dev-loop-verifier・sonnet）: 終点 `960708f4`・反証 0 件。報告 `scratchpad/gate-1740-verifier-1-20261130T114422Z.md`（呼び出しの結果は「報告を届けずに終わった」の形、ファイルに終わりの印つき。ファイルは要約で、テンプレート 260 行を読んだ・試料 44・変異 53 が緑・`read_view` で重なりの拒否と重ならない対応の受理を直に確かめた・base の文面で突き合わせが 3 件・HEAD で 0 件・版と生成物と図の鮮度・porcelain の前後が空）
- /code-review 1 パス目（high。受入基準は `prompts/review-handoff.md` を埋めて Skill の `args` で渡した）: 終点 `960708f4`（計画だけの `52cfef72` の後に起こした）・指摘 6 件（important 1・nit 5）。報告 `scratchpad/gate-1740-code-review-1-20261130T120847Z.md`（終わりの印つき）
- 1 パス目の指摘対応: 直す 3 行（CR1・CR2・CR3）、残課題 3 行（CR4・CR5・CR6）。手順 4 に差し戻しなし（Verifier の反証 0 件）
- 割り目（手順 6 の 2 パス目の前）: 割らない（cruise の周）
- 歯止め（`check-all.py`、run-serial 越し）: `960708f4` で `check-plan-counts.py` だけが落ちた（計画ファイルに件数の行が無い）——件数の行を足した

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 提案 2（スクリプトが `skip` の行為を `actions` から無視する） | 採らなかった | 1 つの行為に 2 つの決まりが当たる対応を黙って通す。`tlc-trace.py` の同じ決まりとも分かれる |
| 判定役のディレクトリに対応だけを当てる口 | 採らなかった（残課題） | 入口を足す変更で、この周の受入基準の外。判定役には自分の JSON で重なりを確かめさせる文面を足した |
| テストの文面の突き合わせは文字列を見るだけ | 採った（守らない側） | 判定役がそのとおりに書くかは見ない——未証明に置いた |

### 1 パス目の指摘の採否（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR1 | `formal-checker.md` の「手元で確かめてから書く」が「全部の状態と行為に言葉が当たる」を確かめ「当たらないなら直す」と言う——`skip` の行為は状態グラフに出るのに言葉を持たないので、従うと `skip` の行為を `actions` に足し、同じ文の重なりの禁止と矛盾する。本体の docstring の「守らないもの」の「機械が見るのは全部の状態と行為に言葉があることだけ」も同じ | 示せる（`960708f4` の `formal-checker.md` 104 行・`formal-statechart.py` 100 行の文面。`skip` の行為は `-dump` の状態グラフの辺に出る——本体の `render` が `skip` の辺を読んで捨てている） | 1（経路「手元で確かめてから書く」） | 直す |
| CR2 | `view_doc_problems` が「全部の行為」の語の有無しか見ず、「すべての行為に書く（`skip` の行為も）」や別の節の同じ文を通す | 示せる（/code-review が写しに当てて 0 件） | 1（証明の手段——突き合わせが判別しない） | 直す（節を限らず、全部・すべて・全て と 行為 を含む行が `skip` を名指して除くかを見る。陽性対照を足す） |
| CR3 | 重なりの試料が `--out` ありだけで、受入基準 2 の経路の `--out` なしが無い | 示せる（試料の表） | 2（経路 `--out` なし） | 直す（`--out` なしの試料を足す） |
| CR4 | `view_doc_problems` の本体の docstring の検査は、陽性対照で一度も赤にならない | 示せる（陽性対照は `formal-checker.md` だけを崩す） | 無し（受入基準は docstring の写しの一致を求めていない） | 残課題 |
| CR5 | 前の回の `view.json`（#1740 の前の文面で重なったもの）が次の回の出発点になりうることを `formal-checker.md` の「報告の形」が言わない | 示せない（重なった `view.json` が正本に残った例は無い——`formal-statechart.py` が 1 なら spec-review は図を残さないが `view.json` は残す。ただし返す前の確かめ（104 行）が返す JSON そのものを見るので、出発点の重なりも拾う） | 無し | 残課題 |
| CR6 | コミットのメッセージが `Refs #1740` だけで `Fixes` が無い | 示せる（`git log`） | 無し | 残課題（PR の本文に `Fixes #1740` を書く。マージは squash で PR の本文から閉じる運用） |

## 手順 8 の記録

- この周の起票: 0 件（不在の cruise の周で、周の中の起票は無い。残課題は PR コメントに残す）
