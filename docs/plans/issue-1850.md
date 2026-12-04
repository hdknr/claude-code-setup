# Issue #1850 — 依存の取得経路（Python）を守る設定を置く——不在の点検が要対処を出す

**不在の周である**——cruise（親 Issue #1851）の子（サブエージェント）として回す。出所: `/dev-loop:cruise 1851 --absent` の起動（2026-12-04T00:31Z）。
確かめた線（台帳 `issue-1851`。出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1850 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `pyproject.toml` — 根の `[tool.uv]` に `exclude-newer = "7 days"` を足す
- `uv.lock` — 上の設定で作り直す（`[options]` の節（キー 2 つ: 番兵の `exclude-newer = "0001-01-01…"` と `exclude-newer-span = "P7D"`）だけが増える。包の解決は変えない）
- `docs/plans/issue-1850.md`

触らない:

- `plugins/spec-loop/templates/mkdocs/pyproject.toml`（雛形）——下の「仕様の穴」の (b) で、置かないと決めた
- `plugins/dev-loop/skills/dev-loop/scripts/check-unattended-env.py`（点検）——根の設定は依存の定義のあるどのディレクトリにも数える（`check_dependency_path` の `not hits and not root_hits`）ので、雛形のディレクトリを走査から外さなくても要対処は消える
- プラグイン（`plugins/`）・`marketplace.json`——触らないので版は上げない

依存の追加・更新: あり

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 守りの設定は根の `pyproject.toml` の 1 行と、それを写した `uv.lock` の `[options]`（uv が書く生成物）の 2 箇所。uv.lock は手で書かず `uv lock` で作る。
分けない理由: 設定と lockfile は 1 組で、片方だけ入れると CI の `uv sync` が lockfile を書き換える。

版の上げ方: プラグインを触らないので、どのプラグインの版も上げない（並行の周 #1847・#1800・#1832 と `marketplace.json` で衝突しない）。
main を取り込んだら、`pyproject.toml`・`uv.lock` の衝突と、並行の周が同じファイルを触っていないかを見る。

差分テスト: なし（リファクタリング・移行・書き直し・性能改善ではない。「包の解決が変わらない」は、base の `uv.lock` の `[[package]]` と新しい `uv.lock` の `[[package]]` を比べることそのものが証明で、旧い実装として走らせる対象が無い）

プロパティテスト: なし（入力の空間が広い不変条件が無い。設定は 1 行で、確かめるのは固定の lockfile と固定の点検の出力）

生成物: `uv.lock`（`uv lock` が `pyproject.toml` から作る）。鮮度は `uv lock --locked`（lockfile が `pyproject.toml` と食い違えば非 0）で見る。ほかの生成物（図の書き出し・`SKILL.md` の測定値）は触らない。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

Issue の「決めること」は、実装に要る判断で Issue が決めていない（穴）。線 `仕様の穴 = 推奨で決めて起票` で推奨により決め、確認の Issue を立てる。

- **(a) どの守りを置くか**——選択肢: ①公開日の上限を相対で `exclude-newer = "7 days"`【推奨・採った値】／②固定の日付 `exclude-newer = "<日付>"`／③社内のプロキシの `index-url`。
  理由: このリポジトリは公開でプロキシを持たない（③は無い）。②は依存を上げるたびに日付も上げる手間がある。①は uv 0.11.14 で動くことを確かめた（下の受入基準 A2・A3）。
  7 日は dev-loop の不在の周の依存の追加の止まる条件「公開から 7 日未満」（`references/absent-lines.md`）と同じ値にした。——確認の Issue: （PR を出した後に立てて番号を書く）
- **(b) 雛形にも置くか・点検の側をどうするか**——選択肢: ①雛形にも点検にも手を入れない（根の設定が雛形のディレクトリにも数えられる）【推奨・採った値】／②雛形の `pyproject.toml` にも置く（spec-loop の版を上げる）／③点検の走査から `templates/` を外す。
  理由: ②は利用者のリポジトリの取得経路の運用（プロキシ・日付）を雛形が決めることになる。③は点検の決まりを変えるが、①で受入基準が満たせるので要らない。——確認の Issue: （同上）

## verify の受入基準

### 不変条件

| # | 不変条件 |
| --- | --- |
| A1 | このリポジトリで `check-unattended-env.py --cruise --ledger issue-1851` を回すと、`依存の取得経路（Python）` が `[要対処]` でなく `[人が見る]` になる（点検は「良い」を出さない）。直す前（base）は `[要対処]` だった（陽性対照） |
| A2 | 置いた設定で `uv sync --no-install-project` が通り、`uv.lock` の包の解決（`[[package]]` の名前・版・ハッシュ）が base と変わらない。lockfile の差は `[options]` の設定の行だけ |
| A3 | `uv.lock` が `pyproject.toml` と食い違わない——`uv lock --locked` が 0 で、CI（`docs.yml` の `uv sync --no-install-project`）が lockfile を書き換えない |
| A4 | 設定が uv に効いている——同じ形で期間を長くすると（例: `300 days`）解決が古い版に変わる（設定が読まれず無視されていない陽性対照） |
| A5 | 雛形（`plugins/spec-loop/templates/mkdocs/pyproject.toml`）と点検（`check-unattended-env.py`）は変えない——`plugins/` に差分が無い |
| A6 | Verifier が、追加・更新した包ごとの表を返す（この周は包を足さない・変えないので、表が 0 行であることを lockfile の差から確かめて返す） |
| A7 | `check-deps-declared.py <base>` が 0（宣言 `あり`）で、PR 側の CI（`docs.yml` のビルドを含む）が通る |

### これを破りうる経路

| 不変条件 | 経路 | どう守るか |
| --- | --- | --- |
| A1 | 点検が見る場所: 根（`.`）と依存の定義のあるディレクトリ（`plugins/spec-loop/templates/mkdocs`）。根の `pyproject.toml` の `exclude-newer =` の行が、根の設定としてどちらにも数えられる | 根の行を置く。点検の正規表現 `^\s*exclude-newer\s*=` に当たる形で書く（行頭の空白・コメントの後ろに置かない） |
| A1 | 点検が読めない（文字コード・権限）→ `[判定できない]` | UTF-8 のまま書く |
| A2 | `uv lock`（作り直し）で解決が変わる | 期間を、lockfile の最も新しい upload-time（2026-02-15）より後になる長さにする（7 日）。lockfile の差を見る |
| A2 | `uv sync`（lockfile あり）で入る版が変わる | lockfile の版を入れるだけ。`--locked` で確かめる |
| A3 | CI の `uv sync`（`--locked` なし）が lockfile を作り直す・相対の値を日付で書き直す | lockfile に `exclude-newer-span = "P7D"` が残り、`uv lock --locked` が通ることを見る。2 回走らせて lockfile が変わらないことを見る |
| A3 | CI の uv の版（`setup-uv@v9.0.0` は既定で最新）が相対の指定を読めない | PR 側の CI の `docs.yml` が通ることで見る |
| A4 | uv が `[tool.uv]` の `exclude-newer` を読まない（キーの誤り・置き場所の誤り） | 長い期間の写しで解決が変わることを見る |
| A5 | 雛形・点検を触る | 差分のファイルの一覧を見る |
| A7 | 依存のファイルを触ったのに宣言が無い | 計画に `依存の追加・更新: あり` を置き、`check-deps-declared.py` と CI の `check-plan-scope.py` で見る |

### この環境では証明できないもの（未証明）

- **古い uv（相対の指定を読めない版）で `uv sync` した利用者がどうなるか**——手元の uv は 0.11.14 の 1 つだけで、古い版を持っていない。相対の指定をどの版から読むかも確かめていない。

### BLOCKED

なし。

## 既知の限界・決着済みの論点

- **点検は「良い」を出さない**——A1 で `[人が見る]` になるのが到達点（#996 の決まり）。
- **根の設定を雛形のディレクトリに数えるのは点検の今の決まり**（`check_dependency_path`）。雛形のディレクトリで uv を走らせたとき、uv が根の設定を読むかは別の話で、このリポジトリでは雛形のディレクトリで uv を走らせない（雛形は写す素材）。
- **守るのは uv の解決だけ**——`pip install`・playwright のブラウザの取得・npm は対象外（npm の依存の定義はこのリポジトリに無い）。
- **lockfile を使わずに一から解決すると、`7 days` でも 20 件以上の包が新しい版になる**（`/code-review` 1 パス目が測った）——「解決が変わらない」は既存の lockfile を好みとして使う作り直し（`uv lock`）での話で、A2 はそれを主張している。
- **`uv lock` は PyPI のメタデータを取りに行く**（ネットワーク）。周の中で `uv sync` したのは lockfile の版のままで、`--no-build`（sdist を build しない）で走らせた。

### 関門の指摘の採否（1 パス目）

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR1-1: 相対の `exclude-newer` を読めない古い uv で `uv sync` すると、解析で止まるか守りを外して lockfile を作り直しうる。`[tool.uv] required-version` で下限を宣言すべき | 示せない（古い uv の実行は権限で拒否され、手元に無い。どちらになるかも確かめていない） | 無し（A2・A3 は手元の 0.11.14 と CI の最新の uv について。古い uv は「未証明」に挙げてある） | 残課題 |
| CR1-2: `pyproject.toml` のコメントが lockfile の番兵の行（`exclude-newer = "0001-01-01…"`）に触れていない。計画の「2 行だけ」が実際の差（節の見出し・キー 2 つ・空行）と合わない | 示せる（`git diff 33b8643e -- uv.lock` の 4 行） | 無し（コメントの書き方。計画ファイルは成果物ではないので、計画の言い方だけ直した） | 残課題 |
| CR1-3（前からある）: CI の `setup-uv@v9.0.0` は uv の版を固定せず、`uv sync` に `--locked` が無いので、将来の uv が span の扱いを変えると lockfile を黙って作り直してもビルドは緑 | 示せない（将来の uv の挙動） | 無し | 残課題 |

効いた行（手順 8。指摘 1 件に 1 行）:

- 効いた行: R-06
- 効いた行: R-02
- 効いた行: なし

## 関門の進捗（再開点）

### 周の在り処

- ブランチ: `issue/1850-uv-exclude-newer`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1850`
- 起点コミット: `33b8643e`
- 切った元の参照: `origin/main`（`refs/remotes/origin/HEAD`）
- base: `33b8643ebe12812e32db995655955c2dc65ef4d0`

### 進捗

- 手順 4 の割り目: 割らない（cruise の周）
- 1 パス目の指摘対応の起点: `39799cf60b05d66f4faa72f037e7e20a54802615`（1 パス目の 2 つの関門に渡した時点の HEAD）
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet。終点 `39799cf6`）: 反証 0 件。報告のファイル `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1850-verifier-1-20261204T004129Z.md`（呼び出しの結果は「報告を届けずに終わった」の形で、ファイルに終わりの印つきの報告があった）
- `/code-review` 1 パス目（終点 `39799cf6`）: 指摘 3 件（採否は下の表。直すは 0 件）。報告のファイル `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1850-code-review-1-20261204T004323Z.md`
- 差し戻し: なし（Verifier の反証 0 件）
- 2 パス目: 該当なし——1 パス目の指摘対応の差分 0 行（起点 `39799cf6`。`git diff 39799cf6 -- ':(top)' ':(top,exclude)docs/plans/issue-1850.md'` が空、`git status --porcelain` は計画ファイルだけ）。採否の表に「直す」の行は無い
- 狭いパス: 該当なし
- 手順 6 の割り目: 2 パス目が無いので置かない
- 交絡を潰した手順: A1 は base で `[要対処]`（陽性対照）→ 変更後 `[人が見る]`。A4 は `300 days` の写しで 4 つの包が古い版に変わる（設定が効いていることの陽性対照。`7 days` では 0 件）。

```dev-loop-gates
周の base: 33b8643ebe12812e32db995655955c2dc65ef4d0
関門: Verifier 1 39799cf6 反証=0
関門: /code-review 1 39799cf6 指摘=3
関門: 2 パス目 該当なし 39799cf6
関門: 狭いパス 該当なし
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 手順 8

- 焼き戻す学び: なし（切り分けの層も見た——この周は 1 Issue のままで、親 Issue の書き方・まとめの基準に戻すものは無い）

- この周の起票: 2 件（仕様の穴の確認の Issue 2 件——(a) 守りの形・(b) 雛形と点検。番号は PR を出した後に書く）
