# Issue #1946: spec-loop autopilot: 線の commit を「マージまで」にしても、gh pr merge が通るかは動いている設定の層で変わり、起動時の確認と settings の雛形が示せない

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**spec-loop を minor で上げる**（`autopilot-check.py` に `merge` を足し、`check` に項目を足す——能力の追加。既存の引数・終了コードの意味は変えない）。
  marketplace・plugin.json・spec-loop の全 `SKILL.md` の 2 行。始めは 0.172.0 → 0.173.0。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から上げ直す。

## Issue の 4 項目の扱い

1. **起動時の確認で `commit` を訊く前に、マージが通る見込みを読む**——`autopilot-check.py merge`（台帳も線も要らない）を足す。外側のループに渡す settings（`--flag-settings` で手書きのものを渡せる。渡さなければ起動口が `マージまで` で作る settings）を flag の層に置き、ほかの層（user・project・local・managed）と合わせて `gh pr merge` の許可と効く `defaultMode` を見る。
   通らない見込み（deny・ask・allow に無い・効く defaultMode が `auto`）なら 1 で理由と、`マージまで` の選択肢への注記・推奨 `PR で止まる` の文を出す。スキル本文は問いの前にこれを打ち、注記と推奨を問いに載せる。
2. **雛形（`settings`）の `gh pr merge` を線から決める**——`マージまで` なら allow（今のまま）、`しない`・`PR で止まる` なら deny に置く。起動口は起動のたびに台帳の線から `settings` を作り直す（#1944）ので、起動口は触らない。
3. **`defaultMode` が `auto` の層で回すなら勧めない、と人が見るに出す**——`check` は `commit = マージまで` のとき項目 `マージ（defaultMode）` を足す。効く `defaultMode` が `auto` なら人が見るで「`マージまで` を勧めない」、下の層の `auto` を上の層（外側のループの settings など）で上書きしているならその旨（人が見る）、どちらでもなければ良い。
4. **確認の途中で settings を作り直したときは `--flag-settings` で作り直したファイルを見る**——スキル本文の「権限の点検」に手順として書く（確認のセッションの権限は起動時の settings のまま）。`merge` は既定でこのセッションの flag の層を読まない。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-check.py` — `MERGE_OP`・`AUTO_MODE`・`build_settings`（deny）・`merge_mode_item`・`cmd_check`・`merge` の副コマンド（`cmd_merge`・`build_parser`・`main`）・docstring（使い方・settings・merge・終了コード・守る・守らない）
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 線の問いの前の `merge`・権限の点検の項目と作り直しの手順・版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/spec-loop-autopilot.md` — 起動時の確認の要約に 1 項（公開ページ）
- `scripts/test-autopilot-check.py` — settings の deny・マージの項目・`merge` の試料・変異
- `docs/plans/issue-1946.md` — この計画

触らない:

- `rule_matches`・`check_permissions`・`perm_value`・`layers` ほかの写し（dev-loop の `check-unattended-env.py` と同じであることをテストが見る）
- `autopilot-start.py`・`autopilot-loop.py`——`settings` の出力をそのまま使う（線から作り直すので 2 は起動口に効く）
- `REFUSED_OPS`（拒むべき操作の点検）——`gh pr merge` を `拒む:` の点検に足さない（線に依らず拒む操作ではない。足すと利用者の層の allow を持つ人の点検に要対処が増える）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「`gh pr merge` の扱い」を述べる箇所は `autopilot-check.py` の docstring（settings・merge・守る）・SKILL.md の線と権限の点検・公開ページの 3 つ。「defaultMode auto」は docstring・`merge_mode_item`・SKILL.md の 3 つ。
分けない理由: 4 項目とも同じ `autopilot-check.py` の出力と同じスキルの「2. 起動時の確認」を直す。分けると版を 4 回上げ、同じ節を 4 回直す。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——(a) 利用者が起動時の確認で `merge`・`check <版>` を打つ（このセッションの flag の層を拾う・`--flag-settings` で渡す）、(b) 起動口が `settings <版>` を作って `check --flag-settings` で点検し外側のループに渡す、(c) `ops <版>`、
(d) 外側のループの `claude -p` が周の終わりに `gh pr merge` を打つ、(e) 利用者・正本・managed の層の settings（allow・deny・ask・defaultMode）。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | `settings` は `commit` が `マージまで` なら `Bash(gh pr merge:*)` を allow に置いて deny に置かず、`しない`・`PR で止まる` なら deny に置いて allow に置かない | (b)(d) | テスト（3 つの値） |
| 2 | 線の 24 通りの `settings` を `check --flag-settings` に当てると、今までどおり許可と拒む操作の行が全部良いで 0（後退しない） | (b) | 既存のテスト |
| 3 | `check` は `commit = マージまで` のとき項目 `マージ（defaultMode）` を出す——効く `defaultMode` が `auto` なら人が見るで `マージまで` を勧めないと言い、下の層の `auto` を上の層で上書きしているなら人が見るでその旨を言い、どちらでもなければ良い。`マージまで` でなければ出さない。終了コードを変えない | (a)(b)(e) | テスト |
| 4 | `merge` は台帳・線が無くても動き、`--flag-settings` が無ければ起動口が `マージまで` で作る settings を flag の層に置き、このセッションの flag の層（祖先の `--settings`）を読まない | (a) | テスト（台帳の無い時点で 0・生成した flag で user の auto を上書き） |
| 5 | `merge` は `gh pr merge` が deny・ask に当たる・allow に無い・効く `defaultMode` が `auto`（managed の層を含む）なら 1 で、理由と、`マージまで` への注記・推奨 `PR で止まる` の文を出す。読めない層があれば 4（通ると言わない）。通る見込みなら 0 で、分類器・ガード・`--permission-mode` を見ないことを言う | (a)(e) | テスト（Issue の 3 の形: 手書きの settings で deny → 1、1 の形: auto → 1） |
| 6 | `merge`・`check`・`settings` は台帳・設定のファイルを書かない | (a)(b) | テスト（既存の「読むだけ」「settings: 書かない」と `merge` の前後） |
| 7 | 本体の「守る」の行と変異が 1 対 1 で、足した行の変異が殺せる | — | テスト |
| 8 | 文面（docstring・SKILL.md・公開ページ）が実装と同じことを言う——とくにスキルの起動時の確認が `merge` を問いの前に打ち、作り直した settings を `--flag-settings` で点検する手順を書く | — | 読み比べ |
| 9 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）: **本物の Claude Code で、`defaultMode: auto` の層では allow があっても `gh pr merge` が分類器に拒まれ、`acceptEdits` の flag の層で上書きすると通ること**——`claude` を起こさない（課金）。根拠は Issue の起きたこと 1・2（利用者の観測）だけで、項目の文は「拒まれうる」「観測した」に留める。
**`defaultMode` の値の綴り `auto`** も本物の settings で確かめていない（Issue の本文の語）。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図・書き出しは触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——層と値の試料の組で足りる）

差分テスト: なし（受入基準に「振る舞いを変えない」が無い——2 の後退しないことは既存のテストで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| `gh pr merge` を拒むべき操作（`拒む:` の点検）に入れる | 採らなかった | 線に依らず拒む操作ではない。`マージまで` でない線の点検に足すと、利用者の層に allow を持つ人に要対処が増える。雛形の deny（受入基準 1）で足りる |
| `auto` の層では `マージまで` を要対処（1）にする | 採らなかった（人が見る） | Issue の 3 が「人が見る」と名指す。分類器が実際に拒むかは settings から決まらない |
| `merge` が既定でこのセッションの flag の層を読む | 採らなかった | Issue の 4——確認のセッションの flag は外側のループのものではない |
| 起動の `--permission-mode`・`--allowedTools` | 見ない（守らない） | settings に現れない（既存の「守らない」と同じ） |

## 関門の採否

### 1 パス目（Verifier: 反証 0 件・弱い点 2 件／/code-review: 指摘 7 件。どちらも a9d63dc9 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 1-1・Verifier 1 弱い点 1 | 「このセッションの flag の層を読まない」を判別する試料が無い。変異（`if False:`）は flag の層を消すだけで、祖先の `--settings` を読む形でない | 示せる（関門が `find_flag_settings` を読む変異体を作り、出力がバイトで同じだった） | 4・7 | 直す（変異をセッションの flag を読む形にし、試料の間だけ `find_flag_settings` を deny と auto の偽の settings を返す形に差し替える。正しい本体は 0 のまま） |
| /code-review 1-2 | 変異「merge に台帳を求める」は AttributeError で殺されているだけ。台帳の線から settings を作る回帰が残る（試料が全部 `マージまで` の台帳） | 示せる（テストのソース） | 4・7 | 直す（台帳の commit が `PR で止まる` の試料で 0。変異は台帳を読む形と、`マージまで` でない値で作る形の 2 つ。「守る」を 2 行に分けた） |
| /code-review 1-3・Verifier 1 弱い点 2 | SKILL.md・公開ページが「auto の層では拒まれ・通った」と事実として書く。Issue の観測は対話の auto mode で、1 回の報告 | 示せる（Issue の本文と文面） | 8（未証明の主張を断定） | 直す（「報告された」「確かめていない」に弱める） |
| /code-review 1-4 | 上書きの項目の「許可の行のとおりに決まる」が断定 | 示せる（文面） | 8 | 直す（「見込み」と報告の出所） |
| /code-review 1-5 | SKILL.md の点検のコードブロックが素の `check` だけで、`--flag-settings` で見る手順と食い違う | 示せる（SKILL.md の 113〜123 行） | 8 | 直す（作った settings を `--flag-settings` で点検する 2 行を足し、素の `check` はこのセッションの層だと書く） |
| /code-review 1-6 | `effective_mode` が null の `defaultMode` を飛ばし、`perm_value` と効く層が食い違う（上書きを言わない） | 示せる（関門の試料） | 3 | 直す（鍵の有無で層を決める。null の試料を足した） |
| /code-review 1-7 | `--flag-settings ""` で flag の層が黙って消える（`check` も同じ形で既存） | 示せる | 無し | 残課題（記録だけ: 受入基準を破らず、この周が持ち込んだ形でもない——`check` が前から同じ） |

- check-all.py の 1 回目（a9d63dc9）は、1 パス目の指摘対応で作業ツリーを書き換えたので途中で止めた（結果は使わない。最終の木で回し直す）。

### 2 パス目（Verifier: 反証 0 件・弱い点 1・軽微 1／/code-review: 指摘 5 件。どちらも 1e3a40ff に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 2-1 | マージの試料の観測に一時ディレクトリのパスが入り、何も変えない変異でも「殺せた」になる | 示せる（関門の NOOP の変異） | 7 | 直す（観測のパスを `<base>` に置き換えた。狭いパスが NOOP で差が出ないこと・8 件の変異が差を出すことを確かめた） |
| /code-review 2-2 | 前からある観測（TLC・連携・検査器の呼び方）にも一時パスが入り、変異ループ全体の判定（`got != o`）が判別しない | 示せる（base 0125aa9 でも同じ） | 無し（この周の前から。この周の足した変異は狭いパスがキー単位で殺せたと確かめた） | 残課題（記録だけ: この周が持ち込んだ後退ではない） |
| /code-review 2-3 | `defaultMode: null` の層を上書きとみなし、見込みが楽観側に倒れうる | 示せない（本物の Claude Code の null の扱いを確かめていない） | 無し | 残課題 |
| /code-review 2-4 | 変異「このセッションの flag を読む」の観測で、`merge: 台帳が無い` が本物の `find_flag_settings` を呼ぶ（変異の時だけ実環境を読む） | 示せる（ソース） | 無し | 残課題（記録だけ: 正しい本体は呼ばない） |
| /code-review 2-5 | SKILL.md の点検の手順に、`settings` の終了コードを見る指示が無い | 示せる（文面） | 無し | 残課題 |
| Verifier 2 弱い点 | managed の層が auto のとき、手当ての文が効かない上書きを勧める | 示せる（関門の試料: managed の auto は起動口の flag でも 1） | 8 | 直す（managed なら線を下げる・管理者に相談する文にし、表明を足した） |
| Verifier 2 軽微 | managed と flag の両方に同じ allow があると、当たった規則が重複して表示される | 示せる | 無し | 残課題 |

### 狭いパス（Verifier: 反証 0 件・弱い点 2。b5245448 → beed47c5）と当て直し（反証 0 件。beed47c5 → ba6446b6）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 狭いパス 弱い点 A | 2-1 の直しはマージのキーの偽陽性を消しただけで、変異ループ全体の判定は 2-2 のまま判別しない | 示せる | 無し（2-2 と同じ。この周の 8 件はキー単位で殺せた） | 人が決める——推奨: 記録だけ（振り分け: 受入基準を破らず、この周が持ち込んだ後退でもない） |
| 狭いパス 弱い点 B | managed の手当ての文は変異ループの観測に入らず、main() の表明 1 本だけが守る | 示せる | 無し | 人が決める——推奨: 記録だけ。当て直しの直し（ba6446b6）で手当ての行（→）が観測に入り、分岐を壊す変異 3 種がキーで差を出すようになった（当て直しの Verifier が確かめた） |
| PR の CI（spec-loop-tools、beed47c5） | 2 パス目で足した表明「merge: managed の auto の手当ては…」が赤——観測の行が手当ての行（→）を落としていた（テストの誤り） | 示せる（CI の job 151702331654 で FAIL 1 件） | 7（テストが赤） | 直す（この周が持ち込んだ後退。マージ前の判断の推奨「直してからマージする」で直し、当て直しを 1 回当てた: 直す前の式は False・後は True の陽性対照、NOOP の陰性対照、反証 0 件。ba6446b6 の PR の CI の spec-loop-tools は緑） |

## 未解決の判断

（無し）

## 経験の還元

- この周の起票: 0 件（仕様の穴は無く、関門の指摘で直すに入った行は周の中で直した）

- 効いた行: R-04（/code-review 1-1: セッションの flag を読む変異が判別しない）
- 効いた行: R-04（/code-review 1-2: 台帳を求める変異が例外で殺されているだけ）
- 効いた行: R-02（/code-review 1-3: 観測の断定）
- 効いた行: R-02（/code-review 1-4: 上書きの文の断定）
- 効いた行: R-02（/code-review 1-5: SKILL.md のコードブロック）
- 効いた行: なし（/code-review 1-6: null の defaultMode）
- 効いた行: なし（/code-review 1-7: 空の --flag-settings）
- 効いた行: R-05（/code-review 2-1: NOOP の変異が殺せる）
- 効いた行: R-05（/code-review 2-2: 変異ループ全体の判別）
- 効いた行: R-02（/code-review 2-3: null の楽観）
- 効いた行: R-04（/code-review 2-4: 変異で実環境を読む）
- 効いた行: なし（/code-review 2-5: settings の終了コード）
- 効いた行: V-05（Verifier 1 弱い点 1: 祖先を読む変異が無い）
- 効いた行: V-03（Verifier 1 弱い点 2: 断定の文面）
- 効いた行: V-03（Verifier 2 弱い点: managed の手当て）
- 効いた行: なし（Verifier 2 軽微: 重複の表示）
- 効いた行: V-06（狭いパス 弱い点 A）
- 効いた行: V-06（狭いパス 弱い点 B）
- 切り分けの層: 戻す先なし（Issue 1 件の点検の追加で閉じた）
- 焼き戻す学び: なし（2 パス目で足した表明を全体のテストで回す前に関門と PR に出し、PR の CI で赤になった。関門の検証中に作業ツリーを書き換えて check-all を 3 度止めた——どちらも既知の型）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1946-autopilot-merge-outlook`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1946`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `0125aa9015f4e19a8007840e3951b51f9bed8507`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 1 パス目の指摘対応の起点（先に当てた関門に渡した時点の HEAD）: a9d63dc900b7bcab08861d13809f0874bf71f697
- Verifier 1（dev-loop:dev-loop-verifier・sonnet）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1946-verifier-1-20261214T133938Z.md（回収済み）
- /code-review 1（high）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1946-code-review-1-20261214T133938Z.md（回収済み）
- check-all.py の 1 回目（run-serial 越し・a9d63dc9）: 出力 /private/tmp/claude-503/s/195511273293/scratchpad/checkall-1946-1.txt（指摘対応で木を変えたので途中で止めた）
- 交絡を潰した手順: 実験なし（本物の Claude Code を起こさない。判定は settings の照合の近似で、試料ごとに陽性対照——auto で 1・acceptEdits の上書きで 0——を並べる）
- 割り目（2 パス目の前）: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2）と /code-review 2 の両方
- 1 パス目の指摘対応のコミット: 1e3a40ff（2 パス目はここに当てる）
- Verifier 2: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1946-verifier-2-20261214T135011Z.md・反証 0 件（弱い点 1・軽微 1）
- /code-review 2（high）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1946-code-review-2-20261214T135011Z.md・指摘 5 件（直す 1 件）
- check-all.py の 2 回目（1e3a40ff）は、2 パス目の指摘対応で木を変えたので途中で止めた（結果は使わない）
- 狭いパスの起点（2 パス目の指摘対応を始める直前の HEAD）: b5245448
- 狭いパスの終点（2 パス目の指摘対応の最後のコミット）: beed47c5
- 狭いパス: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1946-narrow-1-20261214T141500Z.md（回収済み）
- check-all.py の 3 回目（beed47c5）: 出力 /private/tmp/claude-503/s/195511273293/scratchpad/checkall-1946-3.txt（PR の CI の赤を直すので途中で止めた）
- PR: #1973。PR の CI の 1 回目（beed47c5）は spec-loop-tools が赤（上の表の最後の行）
- 当て直しの起点（PR の CI の赤の直しを始める直前の HEAD）: beed47c5・終点: ba6446b6
- 当て直し: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1946-redo-1-20261214T150000Z.md・反証 0 件（未確認 2: 変異ループ全体の NOOP は 2-2 の形・1 対 1 の表明は当てていない）
- check-all.py の 4 回目（run-serial 越し・ba6446b6）: exit 0。OK 19 本・CACHED 116 本、失敗 0（test-autopilot-check.py は変異の全部つきで 1663 秒で OK。test-line-effects.py・test-autopilot-loop.py は変異を 1/4 に間引いた——全部は PR 側の CI）
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——external-reviews.py が 3）

## 関門の記録

```dev-loop-gates
周の base: 0125aa9015f4e19a8007840e3951b51f9bed8507
関門: Verifier 1 a9d63dc9 反証=0
関門: /code-review 1 a9d63dc9 指摘=7
関門: Verifier 2 1e3a40ff 反証=0
関門: /code-review 2 1e3a40ff 指摘=5
関門: 狭いパス b5245448 beed47c5 反証=0
関門: 当て直し beed47c5 ba6446b6 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
マージの反映: ドキュメントとプラグインの配布
```
