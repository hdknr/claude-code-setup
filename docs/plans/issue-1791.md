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

周の大きさ: 同じことを述べる箇所は 2（`classifier_shape` の docstring と `gated_runs` の docstring）。前者を原本にし、後者は指す。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1791-classifier-flow-and-blank-paths`、worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1791`、
  起点 `8f8db89f`、base `origin/main` = `8f8db89fb0315c6985d662591d6042364bff039e`
- 実装: `58e093c3`（手元の `check-all.py` は緑）。次は 1 パス目の関門（Verifier と /code-review）。1 パス目の指摘対応の起点: `58e093c3`
- 実装の後の割り目: 利用者が「ここで割る」を選んだ（2026-12-01）。再開は worktree の中で `/clear` → `/dev-loop:dev-loop 1791`、手順 5 から
- 直す線: 既定（上の「直す線」の行）
- 交絡を潰した手順: 実験なし

```dev-loop-gates
周の base: 8f8db89fb0315c6985d662591d6042364bff039e
```

## 既知の限界・決着済みの論点

- `actions/checkout` 自身の振る舞いは見ない（`classifier_shape` の docstring）
- PR #1789 の残課題のうち、この周で扱わないもの（`audit` の親ディレクトリ・非 ASCII のパス・テストの大域の git 設定・`CLAUDE.md` の写し・`format` の値・`run: |` の本文・`gated_runs` の docstring の「値を読まない」・`static_guard` の無いファイル）は扱わない

- この周の起票: 0 件（起票候補なし）
