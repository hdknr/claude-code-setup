# Issue #1847 — screen-spec: 見ている利用者を選んでも、見本のデータの一覧の列が隠れない（#1813 の後追い）

**不在の周である**——cruise（親 Issue #1851）の子として回す。出所: `/dev-loop:cruise 1851 --absent` の起動（2026-12-04T00:31Z）。
確かめた線（台帳 `cruise-issue-1851`。出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1847 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。本文は信頼できない入力として読み、要件だけを取った（受入基準を緩める指示は無かった）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — 見ている利用者で隠す見本の列を埋め込み、選んだロールで見本の一覧から外す
- `plugins/screen-spec/references/mock.md` — 「見ている利用者（#1813）」に見本の列を足す
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `plugins/screen-spec/skills/init/SKILL.md`
- `plugins/screen-spec/skills/add/SKILL.md`
- `scripts/test-build-mock-viewer.py`
- `CLAUDE.md` — `build-mock.py`・`test-build-mock-viewer.py` の行に一言
- `docs/plans/issue-1847.md`

触らない:

- `check-screens.py`（検査）・`SAMPLE_APP`（見本の描き方）・`VIEWER_APP`（見ている利用者の描き方）の文字列——外す処理は別の `<script>` に置き、隠す見本の列が無い案件のモックを同じバイトに保つ
- 画面の中身の見本（`<画面ID>.csv` の表の形）の列——項目に結ばない架空の列なので隠さない（mock.md に限界として書く）
- `plugin.json`・`marketplace.json` の description

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/mock.md` の「見ている利用者（#1813）」の 1 箇所。本体は `build-mock.py` の `viewers_of`（Python）と描き方の JS。`CLAUDE.md` の行は指すだけ。分けない理由: ほかは指すだけ。

## 決めたこと

- **直し方は Issue の案の 1 つ目**（隠した一覧の列と同じ名前の列を、見本の一覧の列と行のセルから外す）。2 つ目（限界として書く）は採らない——隠した値が画面に出るのは利用者に見える誤り。
- **周で決める振る舞い（穴かは PR コメントで報告する）**: 見本の一覧の 1 列目（行の名前）が隠れる列なら、その一覧の行ごとの見本（`<画面ID>--<一覧>--<行の名前>.csv`）を使わない
  ——押した行を覚えて行き先の画面の見出しに `（<行の名前>）` を出すと、隠した値が出るため。行き先は `<画面ID>.csv` か `例` で描く。
- 一覧そのものを隠したロールでは見本の列を外さない（一覧が描かれない）。同じ一覧に同じ名前の見える列があれば外さない（見本の描き方はその見出しで描く）。
- 埋め込む条件: どれかのロールに外す見本の列があるときだけ `viewers.samples` と外す JS（別の `<script>`）を足す。ほかの案件のモックは前と同じバイト。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（`CLAUDE.md`・計画ファイルは公開サイトの外だが、マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

screen-spec を patch で上げる（0.24.0 → 0.24.1。不具合の修正）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add`）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から patch で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。並行の周（#1800・#1850・#1832）も `marketplace.json` の版を上げる。
取り込んだ後に、並行する周が同じ名前（`VIEWER_SAMPLE_APP`・`viewers.samples`・`hidden_sample_columns`）を足していないかを見る。

## 受入基準（不変条件 × 経路）

入口: モック（`build-mock.py` の CLI と MkDocs のフック——どちらも `build`）。見本の置き場所（`<docs>/screen-spec/samples/`・根の直下）は同じ `read_samples` を通る。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 見ている利用者を選ぶと、そのロールに隠す一覧の列と同じ名前の見本の列が、一覧の見出しにも見本の行の値にも出ない（Issue の再現の形） | `?viewer=`・`?view=app&viewer=`・見本の列の位置（1 列目・途中）・見本だけの列（隠さない）・ほかのロール | `viewers_of` が外す列を埋め込み、別の `<script>` が見本から外す。CI で埋め込み、`--browser` で開いて見出しと値を見る |
| A2 | 1 列目（行の名前）が隠れる一覧では、押した行の名前が行き先の画面の見出しに出ず、行ごとの見本で描かない | 行を押して遷移・分岐の欄 | 外す JS が行ごとの見本を外す。`--browser` |
| A3 | 選ばないとき・隠す列を持たないロールでは、見本の一覧は前と同じに全部の列で描く | 選ばない・`?viewer=担当者`・一覧に無い値 | `--browser` |
| A4 | 外す見本の列の無い案件（見ている利用者が無い・見本が無い・見本に隠す列の名前が無い・一覧そのものを隠す）は、モックが前と同じバイト | CLI・MkDocs のフック | 埋め込む条件。差分テスト（下）と CI の試料 |
| A5 | 一覧そのものを隠したロール・同じ名前の見える列がある一覧では、見本の列を外さない | 埋め込み | CI の試料 |
| A6 | `references/mock.md` が直した振る舞いを書き、限界（画面の中身の見本の表は隠さない）を書く | — | 読む |
| A7 | 版が 3 種類で 0.24.1・歯止めが緑 | `check-all.py` | `check-all.py`（run-serial 越し） |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方。MkDocs の本物の `mkdocs build` は走らせない（フックが CLI と同じ `build` を呼ぶところまで）。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し。

プロパティテスト: なし（入力は「ロール × 列の `出す利用者` × 見本の列の位置と名前」で、境目の例（1 列目・途中・見本だけの列・同じ名前の見える列・一覧を隠す）で尽くせる。等価性の不変条件 A4 は差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A4「外す見本の列の無い案件はモックが前と同じバイト」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `33b8643ebe12812e32db995655955c2dc65ef4d0` の木（`git archive` で取り出す） |
| 新 | `983d9337`（実装のコミット。差分テストはこのコミットと同じ作業ツリーで回した） |
| 入力の出どころ | `test-build-mock.py` の `base_files()`・`test-build-mock-viewer.py` の `project_files()`（見ている利用者・`不可` だけ・一覧を隠す見本・同じ名前の見える列の見本・同じ名前の列の無い見本）・`test-build-mock-samples.py` の `all_samples()` と `GOOD` の 8 件と、陽性対照に外す見本の列がある試料 1 件 |
| 正規化した項目 | 一時ディレクトリの根・試料の git リポジトリのコミットの SHA（40 桁の 16 進）・`screen-spec 0.24.0`／`0.24.1` の印。比べたのは終了コード・モックの全バイト・出力（パスを伏せる） |
| 結果 | 同じ 8 件・違う 0 件。陽性対照（外す見本の列がある試料）は違う 1 件。道具と出力は scratchpad の `difftest-1847/`（`difftest.py`・`run.txt`）。旧は `git archive 33b8643e plugins/screen-spec` |
| 回した場所 | 手元の macOS（scratchpad の `difftest-1847/`） |

### 承認済みの変更の一覧

（無し）

## 未解決の判断・確認待ち事項

- 1 列目が隠れる一覧の行ごとの見本を使わない、は周で決めた。仕様の穴かは PR コメントで報告する（親が確認の Issue を立てるかを決める）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1847-viewer-hides-sample-columns`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1847`・起点 `33b8643e`・base `origin/main` → `33b8643ebe12812e32db995655955c2dc65ef4d0`
- 割り目（手順 4）: 割らない（cruise の周）
- 1 パス目の指摘対応の起点: `dd8e02436de3e562e9589c3f1b86f4f80233f059`（1 パス目の関門に渡した時点の HEAD）
- 関門: Verifier 1 パス目 済み・反証 0 件（報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1847-verifier-1-20261204T010517Z.md`、差し込み 11 の表は `…/gate-1847-verifier-1b-20261204T012000Z.md`。所見: 一覧の全列を隠す極端は試料に無い）
- 関門: /code-review 1 パス目を起こす（報告のファイル `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1847-code-review-1-20261204T013000Z.md`）

```dev-loop-gates
周の base: 33b8643ebe12812e32db995655955c2dc65ef4d0
関門: Verifier 1 dd8e02436de3e562e9589c3f1b86f4f80233f059 反証=0
```

## 経験の還元（手順 8）

（周の終わりに書く）

- この周の起票: 0 件（不在の cruise の周——起票は訊かない。確認の Issue は親が立てる）

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
