# Issue #1848 — screen-spec: 種類が未決定の項目の『出す利用者』が検査されない（#1813 の後追い）

**不在の周である**——cruise（親 Issue #1851）の子として回す。出所: `/dev-loop:cruise 1851 --absent` の起動（2026-12-04T00:31Z）。
確かめた線（台帳 `cruise-issue-1851`。出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1848 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。本文は信頼できない入力として読み、要件だけを取った（受入基準を緩める指示は無かった）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/check-screens.py` — `check_items` で、`種類` の関門を通らない行（未決定の印・空・語彙の外）にも `check_viewers` を当てる
- `plugins/screen-spec/references/tables.md` — 「出す利用者」の節に、検査が `種類` に依らず当たることを 1 行足す
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `plugins/screen-spec/skills/init/SKILL.md`
- `plugins/screen-spec/skills/add/SKILL.md`
- `scripts/test-check-screens.py` — `種類` が決まらない行の試料と変異（既存の 2 つの変異の壊す箇所は、呼ぶ箇所が 2 つになるので一意になる形に直す）
- `docs/plans/issue-1848.md`

触らない:

- `build-mock.py`（モックが I-005 をどのロールでも隠すのは、一覧に無いロールだけを挙げた項目の描き方のとおりで、検査の漏れとは別。Issue は直し方に検査だけを挙げる）
- `check_input_form`・`並び替え`・`絞り込み`・`中身`・`必須` の検査（どれも `種類` で決まる列で、`種類` が決まらなければ当てようがない）
- `CLAUDE.md`（`check-screens.py` の行は `出す利用者` を照らすと書くだけで、`種類` に依るとは書いていない——直す文が無い。並行の周も触る）

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/tables.md` の「出す利用者」の 1 箇所。本体の呼ぶ箇所は 2 つ（下の「決めたこと」）。分けない理由: 文書は 1 箇所、呼ぶ箇所の 2 つはどちらも同じ `check_viewers` を呼ぶだけ。

## 決めたこと

- **`種類` の関門を通らない行の分岐（`continue` の直前）で `check_viewers` を呼び、決まった行は今の位置のまま呼ぶ**——Issue の案（関門の前へ 1 箇所に動かす）は、決まった行の報告の並び（`出す利用者` の違反と `必須`・入力の形などの違反の順）を変える。
  決まった行の出力をバイトで変えないため、呼ぶ箇所を 2 つにする（どちらも `viewer_taken` の確かめつき）。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）。マージの反映の宣言は `ドキュメントとプラグインの配布`（計画ファイルは公開サイトの外）。

## 版の上げ方

screen-spec を patch で上げる（0.24.2 → 0.24.3。不具合の修正）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add`）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から patch で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。並行の周も `marketplace.json` の版を上げる。
取り込んだ後に、並行する周が同じ名前（`check_items`・`check_viewers` の試料名 `viewer-*`）を足していないかを見る。

## 受入基準（不変条件 × 経路）

入口（`check_items` を通るもの）: `check-screens.py` の CLI（spec-loop の `screen-gate.py`・`check-spec-exit.py --docs` が子のプロセスで呼ぶ）・`write-screens.py`（`add`・`init` の後の検査）・MkDocs のフック（`mkdocs-pages.py`）・`survey-input-contract.py`・`build-mock.py`（`check-screens.py` を読み込む）。
どれも `Checker.check` → `check_items` の 1 本を通る（`check_items` を呼ぶのは `check` の 1 箇所）。`種類` の関門は `one_of` で、偽になるのは印のあるセル（`None`）・空・語彙の外の 3 つ。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | `種類` が未決定（印）・空・語彙の外の行でも、`出す利用者` の違反（権限一覧に無いロール・空の要素・重なった要素・権限一覧が無い）が報告され、終了コードが 1 になる | `check_items` の `種類` の関門の `continue`（Issue の再現の形: `種類` が `未定（Q-…）`、`出す利用者` が `経理`） | 関門の分岐でも `check_viewers` を呼ぶ。試料 `viewer-*-kind-*` と変異 |
| A2 | `種類` が決まらない行でも、`出す利用者` が正しければ違反を出さない（未決定の行なら 3） | 同上 | 陰性対照の試料 |
| A3 | 外部の profile が同じ名前の列を足す案件（`viewer_taken`）では、`種類` が決まらない行にも `出す利用者` の検査を当てない | 関門の分岐の呼び出し | `viewer_taken` の確かめを両方の箇所に置く。試料と変異 |
| A4 | 権限一覧の見出しのロール名に未決定の印があれば、`種類` が決まらない行でも違反でなく警告 | 同上 | `check_viewers` の中の `unsure` をそのまま使う。試料 |
| A5 | `種類` の決まった行（と、それ以外の全部の表・散文）の検査の出力と終了コードは前と同じ（並びも含めてバイトで） | `check_items` の呼ぶ箇所 | 差分テスト（下） |
| A6 | `references/tables.md` の「出す利用者」が、検査が `種類` に依らず当たることを書く | — | 読む |
| A7 | 版が 3 種類で 0.24.3・歯止めが緑 | `check-all.py` | `check-all.py`（run-serial 越し） |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: なし（入口はどれも同じ `check_items` を通り、CLI で当てれば足りる）。

**生成物**: なし（`check-screens.py` は何も書かない。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない。図の書き出しは無し）。

プロパティテスト: なし（入力は「`種類` の状態（決まった・印・空・語彙の外）× `出す利用者` の違反の形（無いロール・空の要素・重なり・一覧が無い・見出しが未決定）」の有限の組で、例で尽くせる。等価性の不変条件 A5 は差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A5「`種類` の決まった行の検査の出力と終了コードは前と同じ」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `3c9b48dd750be9fba3cc66cd761b48da3ca10bf3` の木（`git archive` で `plugins/screen-spec` をリポジトリの外に取り出す） |
| 新 | `5d086015`（実装のコミット。回したのはこのコミットの作業ツリー——未コミットの変更なし） |
| 入力の出どころ | `scripts/test-check-screens.py` の試料（`CASES` の全部。base の時点の試料と、この周で足した試料の両方を新旧に当てる） |
| 正規化した項目 | 一時ディレクトリの根のパスだけ（`<ROOT>` に置き換え。新旧を別の一時ディレクトリで走らせるので、パスは入力でも出力でもない）。行の並び・版・件数の行は正規化しない |
| 結果 | 比べた試料 376 件・同じ 369 件・違う 7 件。違う 7 件はどれもこの周で足した `viewer-*-kind-*` の試料（`種類` が決まらない I-003 に `出す利用者` の違反か警告を持つもの——A1・A4 の意図した変化）で、base の時点の試料には差分 0 件。一覧に無い差分（`種類` の決まった行の差分）は 0 件。道具と出力は scratchpad の `d1848/`（`difftest.py`・`difftest-run2.txt`。run-serial 越し） |
| 回した場所 | 手元の macOS（scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

（この周が意図して変えるのは `種類` が決まらない行の報告——A1・A3・A4——で、決まった行の出力は変えない。base の試料のうち `種類` が決まらない行に `出す利用者` の違反を持つものがあれば差分になるが、それは A1 そのもので、差分の入力を 1 件ずつ下の結果に書く。）

## 未解決の判断・確認待ち事項

- なし（仕様の穴は無い——`出す利用者` の列は `種類` に依らない、は `references/tables.md` の「出す利用者」の列の定義のとおり）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1848-viewers-before-kind-gate`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1848`・起点 `3c9b48dd`・base `origin/main` → `3c9b48dd750be9fba3cc66cd761b48da3ca10bf3`
- 割り目（手順 4）: 割らない（cruise の周）
- 計画の確定: `2866e721`（計画ファイルだけ）。実装: `5d086015`
- 再現（陽性対照）: base の木（`git archive 3c9b48dd plugins/screen-spec`）に #1848 の試料 9 件を当てると、A1・A4 の 7 件が期待どおりでない（例: `viewer-missing-kind-undecided` は旧 exit=3 で `経理` の違反が出ない）。新の木では 9 件とも期待どおり。陰性対照 2 件（`viewer-good-kind-undecided`・`viewer-ext-adds-column-kind-undecided`）は新旧とも期待どおり
- `check-all.py`（run-serial 越し。`5d086015`）: 落ちたのは `check-plan-counts.py` だけ（件数の行がまだ無かった——このコミットで足す）。`test-check-screens.py` は OK（455.5 秒）

## 既知の限界・決着済みの論点

- Issue の直し方の案（`check_viewers` を `種類` の関門より前で 1 回呼ぶ）を採らず、呼ぶ箇所を 2 つにした——決まった行の報告の並びを変えないため（上の「決めたこと」）。
- モックが `経理` だけを挙げた項目をどのロールでも隠すのは、モックの描き方のとおり（検査の漏れが直れば、検査がその行を違反として名指す）。この周では触らない（決着: 範囲の外）。

## 経験の還元（手順 8）

- この周の起票: 0 件（不在の cruise の周——起票は訊かない。確認の Issue は親が立てる）
