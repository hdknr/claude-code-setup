# Issue #1791 — CI の分類器: checkout の with: のフロー形式と空白だけの名前のパス

元の周: #1785（PR #1789）の狭いパスの VN-1・VN-4。関連の残課題 VN-2・VN-3 も同じ歯止めのテストの強さなので、この周で一緒に扱う（Issue 本文の「関連の残課題」）。

## 変更範囲

触る:

- `scripts/test-check-all.py` — `classifier_shape` が鍵ごとの値の形を決める（フロー形式・別名・アンカー・タグ・ブロックの値・式を断る）。試料と変異を足す
- `scripts/ci-changes.py` — `decide` が空白だけのパスを捨てない
- `scripts/test-ci-changes.py` — 上の契約と変異
- `docs/plans/issue-1791.md` — この計画

触らない:

- `.github/workflows/plugins.yml`（実物の `changes` ジョブは今の形のまま通ること——受入基準 3）
- `plugins/` 配下（版を上げない）
- `CLAUDE.md`（記述は「`gated_runs` の docstring を正とする」で指しているだけ）

依存の追加・更新: なし

## デプロイ経路

CI の歯止めとそのテストの変更。main へのマージで次の PR から効く。プラグインの配布は起きないが、`.claude/dev-loop.md` の宣言どおり `マージの反映: ドキュメントとプラグインの配布` を記録に書く。

## 受入基準

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| 1 | 分類のジョブの鍵の値は決まった形だけ——フロー形式（`{…}`・`[…]`）・別名（`*x`）・アンカー（`&x`）・タグ（`!x`）・ブロックの値（`\|`・`>`）・式（`${{ }}`。写しの行と分類器の `run:` を除く）を持つ分類のジョブは `gated_runs` が認めない | `with: {ref: x}`・`with: *w`・`with: ${{ fromJSON(vars.W) }}`・`uses: actions/checkout@${{ … }}`・`fetch-depth: ${{ … }}`・`runs-on: ${{ … }}`・`with:` の子に `ref:` | `classifier_shape` が鍵ごとに値の形を照らす。試料と変異 |
| 2 | 名前が空白だけのファイルを含む差分は `skip=false` | `decide` が空白だけのパスを捨てる・`is_light` が空白を外す | `decide` は空文字だけを捨てる。契約（`' '`・`'\t'`）と変異 |
| 3 | 実物の `plugins.yml` は今までどおり通る（`changes` ジョブを分類のジョブと認め、重いジョブを無条件に数える） | 値の形の決まりが実物の行を断る | `test-check-all.py --part registry` |
| 4 | 分類のジョブに許可していない鍵（`env`・`working-directory`・`container`・`continue-on-error`・`services`・`strategy`・`defaults`・`timeout-minutes`・`permissions`・`concurrency`・`needs`・`shell`・`if`）を置くと認めない。checkout 以外の action（`actions/github-script` を含む）も。最上位の `env:` も | 許可リストに鍵を足す・`uses:` の照らしを緩める・`WORKFLOW_WIDE_KEYS` から外す | 鍵ごとに作った試料（契約）と変異（VN-2） |
| 5 | `outputs:` の写しは直後の 1 行だけ、`skip:` の鍵は 1 本——重複キー（`skip:` を 2 つ並べる）は認めない | 2 つの確かめの片方・両方を外す | 重複キーの試料と変異（VN-3） |
| 6 | `test-check-all.py`・`test-ci-changes.py`・`check-all.py` が緑 | 歯止めの改変 | `check-all.py` |

規定同士の交点: 1×3（値の形の決まりが実物を断らない）・4×3・5×3・1×4（フロー形式で許可していない鍵を書く——`with: {env: …}` も断る）。

未証明: なし（GitHub Actions がフロー形式の `with:` で実際に別の木を取るかは、この周では確かめない——歯止めはそれを前提にせず形で断る。受入基準は「`gated_runs` が認めない」で、Actions の振る舞いに寄りかからない）

生成物: なし
プロパティテスト: なし（値の形は有限の規則で、境界の例を列挙して当てる）
差分テスト: なし（歯止めを強める周で、振る舞いを変えないことは受入基準に無い。受入基準 3 は実物 1 件の陽性対照）

直す線: 既定（出所: 手順 3 の回答——`AskUserQuestion` で利用者が「既定」を選んだ。2026-12-01）

周の大きさ: 同じことを述べる箇所は 2（`classifier_shape` の docstring と `gated_runs` の docstring）。値の形の決まりは前者に書いた。後者は鍵の許可リストなどを並べたままで、値の形の決まりは持たない（1 パス目の CR1-1。残課題）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1791-classifier-flow-and-blank-paths`、worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1791`、
  起点 `8f8db89f`、base `origin/main` = `8f8db89fb0315c6985d662591d6042364bff039e`
- 実装: `58e093c3`（手元の `check-all.py` は緑）。次は 1 パス目の関門（Verifier と /code-review）。1 パス目の指摘対応の起点: `58e093c3`
- 実装の後の割り目: 利用者が「ここで割る」を選んだ（2026-12-01）。再開は worktree の中で `/clear` → `/dev-loop:dev-loop 1791`、手順 5 から
- 直す線: 既定（上の「直す線」の行）
- 1 パス目（2026-12-01 再開）: Verifier（`dev-loop:dev-loop-verifier`・sonnet）の報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1791/86c288fe-4671-4541-92f2-5a03c0c2bc3c/scratchpad/gate-1791-verifier-1-20261201T050830Z.md`、
  /code-review の報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1791/86c288fe-4671-4541-92f2-5a03c0c2bc3c/scratchpad/gate-1791-code-review-1-20261201T050830Z.md`。
  **結果: Verifier 反証 0 件**（報告のファイルは短い版——体の heredoc がガードに拒まれ、全文は返事で届いた）、**/code-review 指摘 8 件（すべて nit）**。採否は下の表——直す 1 件（CR1-3）
- 1 パス目の指摘対応: `outputs:` の `skip:` を 2 本並べた試料を足した（CR1-3）。陽性対照: 2 つの確かめ（`skip:` の鍵の数・`outputs:` の子が 1 行か）を両方外した版でだけ受理され、元の版・片方だけ外した版では断る（scratchpad の `pc5.py` で確かめた）。コミット `65dc8a0a`。`check-all.py` 緑（19/121 本を回し失敗 0、102 本 CACHED）
- 1 パス目の指摘対応の差分（起点 `58e093c3` から、計画ファイルを除く）: 0 行でない（`scripts/test-check-all.py` に試料 1 件）→ 2 パス目を回す
- 次: 2 パス目——手順 5 の当て直し（Verifier 2）と `/code-review` 2 パス目の両方。2 パス目の指摘対応の起点（狭いパスの起点）: 2 パス目の関門に渡す時点の HEAD を、渡す前にここへ書く
- 2 パス目の前の割り目: `AskUserQuestion` で訊いたが 300 秒答えが無く、このまま続けた（2026-12-01）
- 2 パス目: 関門に渡す HEAD はこの行を入れたコミット（`docs(plan): #1791 の 2 パス目の起点`）。2 パス目の指摘対応の起点（狭いパスの起点）も同じコミット（`1b73239597ab5bef1c8f1d42bec907447dbce602`）
- 2 パス目の報告のファイル: Verifier `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1791/86c288fe-4671-4541-92f2-5a03c0c2bc3c/scratchpad/gate-1791-verifier-2-20261201T060313Z.md`、
  /code-review `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1791/86c288fe-4671-4541-92f2-5a03c0c2bc3c/scratchpad/gate-1791-code-review-2-20261201T060313Z.md`。
  **結果: Verifier 反証 0 件**（所見 1 件——重複キーの試料は単独では判別が弱い。反証ではない）、**/code-review 指摘 3 件（すべて nit）**。採否は下の表——直す 0 件
- 2 パス目の指摘対応: なし（直す行 0 件）→ **狭いパス: 該当なし**
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` が 3）
- PR #1796。PR 側の CI は全部 pass（21 pass・1 skipping）
- 交絡を潰した手順: 実験なし

```dev-loop-gates
周の base: 8f8db89fb0315c6985d662591d6042364bff039e
関門: Verifier 1 13e90245 反証=0
関門: /code-review 1 13e90245 指摘=8
関門: Verifier 2 1b732395 反証=0
関門: /code-review 2 1b732395 指摘=3
関門: 狭いパス 該当なし
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- `actions/checkout` 自身の振る舞いは見ない（`classifier_shape` の docstring）
- PR #1789 の残課題のうち、この周で扱わないもの（`audit` の親ディレクトリ・非 ASCII のパス・テストの大域の git 設定・`CLAUDE.md` の写し・`format` の値・`run: |` の本文・`gated_runs` の docstring の「値を読まない」・`static_guard` の無いファイル）は扱わない

### 1 パス目の指摘の採否（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1 | Verifier: 反証 0 件 | — | — | — |
| CR1-1 | `gated_runs` の docstring が分類のジョブの形を自分で並べ、値の形の決まりを含まない（計画の「後者は指す」と違う） | 示せる（`test-check-all.py` 1020 行付近。差分では触っていない） | 無し | 残課題（計画の「周の大きさ」の行を事実に合わせて直した） |
| CR1-2 | `runs-on:` が self-hosted のラベルも通す | 示せる（メモリ上で accepted=True） | 無し（受入基準 1 は値の形、4 は鍵と action。runner のラベルは挙げていない） | 残課題 |
| CR1-3 | 受入基準 5 の守り方「重複キーの試料」が無い（`outputs:` の下に `skip:` 2 本の試料が無い） | 示せる（`classified_variants` に無い） | 5（守り方が実在しない） | 直す |
| CR1-4 | `CLASSIFIER_VALUES` の `steps` の行が、どの試料・変異にも効かない | 示せる（`.*` にしても緑） | 無し | 残課題 |
| CR1-5 | 崩れの試料が 1 本の契約に束ねてあり、どれが通ったか出ない | 示せない（失敗の形ではなく診断のしやすさ） | 無し | 残課題 |
| CR1-6 | SHA で固定した `actions/checkout@<40 桁>` を断る（安全側の偽の赤） | 示せる | 無し | 残課題 |
| CR1-7 | `name:` の値が `? x`・`- x`・`a: b` を通す（YAML として不正） | 示せる | 無し（Actions がワークフローごと落とす） | 残課題 |
| CR1-8 | コミットが `Refs #1791` で `Fixes #1791` を持たない | 示せる | 無し | 残課題（PR の本文に `Fixes #1791` を書く。コードは変えない） |

### 2 パス目の指摘の採否（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V2-1 | Verifier 所見: 重複キーの試料は 2 つの確かめを両方外したときだけ受理される（片方を外す変異はほかの試料が殺す） | 示せる（Verifier の `probe.py`） | 無し（両方外すと契約が赤。穴ではないと Verifier も判断） | 残課題（CR2-1 と同じ） |
| CR2-1 | CR1-3 で足した重複キーの試料は、登録したどの変異の判定も変えない（外しても契約と変異の判定が変わらない）。計画とコミットの「陽性対照」はこの試料が判別しないことの言い換え | 示せる（/code-review の `an2.py`・`an3.py`） | 無し（受入基準 5 の不変条件は守られ、VN-3 の変異はほかの試料が殺す） | 残課題（受入基準 5 の守り方の書き方を、変異と試料の実際の対応に合わせるのは後の周） |
| CR2-2 | 「`id:` がフロー形式」「`outputs:` がフロー形式」の試料は、名前が言う値の形の確かめではなく行の数・位置で断られている（値の形の変異を殺さない） | 示せる | 無し（不変条件 1 は守られ、値の形の変異はほかの試料が殺す） | 残課題 |
| CR2-3 | `classifier_shape` は鍵の位置（どの鍵の子か）を見ず、`name:` の空の値も通す（`- name:` の下の `id: classify`、`with:` の子の `uses:` など）。docstring と注釈の「写しの `skip:` のほか」も実際と違う | 示せる（accepted=True） | 無し（どれも skip が空になる側か Actions がワークフローを断る側） | 残課題 |

- 効いた行: R-01（CR1-3・CR2-2: 試料が主張を判別しているかを当てた）
- 効いた行: R-02（CR1-1・CR1-2・CR1-6・CR1-7・CR2-3: 書いてあることを事実と照らした）
- 効いた行: R-04（CR1-4・CR2-1: 実行されない主張を写しで当てた）
- 効いた行: V-06（V2-1: 変異が届いているかを試料ごとに当てた）

- この周の起票: 0 件（起票候補なし）
