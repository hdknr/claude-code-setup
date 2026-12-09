# Issue #1898: 決定表・計算ルールから、全組み合わせの入出力のケースを Red テストとして生成する（権限・ロールは対象外）

- cruise の周（親 #1901）。**不在の周**——出所: `/dev-loop:cruise 1901 --absent` の起動（2026-12-09T07:50Z）、利用者の確認（起動時、配布を見せて確かめた）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ（マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 範囲: Issue のコメント「範囲の決定（2026-12-09）」（リポジトリの持ち主が書いた）——**決定表・計算ルールだけを作る。権限・ロール（Alloy）は対象外とし、その判断を明記する。** 受入基準はそのコメントの絞った 5 項目を元にする。
- 上限と、超えたときの扱い（Issue のコメントが周の計画に任せたもの）: **1 つの決定表の組み合わせは 256 件まで。超えたら間引かずに、機能・表の番号・組み合わせの数・入力ごとの値の数を名指しして止まる（生成しない。終了コード 1）**。
  理由: 1 組み合わせが Red テスト 1 本と Issue の本文の 1 行になるので、本文と Red テストのファイルが読める大きさに収まる数にした。上げたくなったら、表を分ける（条件の少ない表に割る）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。spec-loop を minor で上げる（能力の追加。0.x なので minor）。marketplace・plugin.json・spec-loop の全 `SKILL.md` の 2 行。始めは 0.159.0 → 0.160.0。2 パス目の前に main（#1894 の 0.160.0・#1902 の 0.160.1）を取り込み（`a7a7c463`。版の行だけが衝突し、塊ごとに解いた。CLAUDE.md の 2 塊は main の行とこの周の行の両方を残した）、**main の先端 0.160.1 から minor で 0.161.0** に上げ直した。取り込みの後に「同じ名前を足す並行の周」の表の種類（`decision-table.py`・`tables`・`-T<n>-C<n>` の id・文書の節の名前）で main の差分を見て、ぶつかりは無かった。
  並行して #1896（dev-loop）が走るが、触るプラグインが違う。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で上げ直す。

## 設計

- 中間表現の機能に任意のキー `tables`（決定表の配列）を足す。1 つの表は `base`（同じ機能の入出力のケースの id——条件に使わない入力の項目の値をそこから取る）と `rules`（決定表の行の配列）。
  行は `ref`（仕様の中の決定表の行の番号。`check_ref` で原文に在ることを見る）・`when`（入力の項目 → 条件）・`expected` か `error`・任意の `qa`。
- 条件に書ける項目の型は boolean・`enum` のある string・integer（`nullable` は不可）。条件の形は 1 つの値・値の配列・integer の `{"min": a}`／`{"max": b}`／両方（含む）。`when` に無い項目は「どれでもよい」。
- **入力の分け方の原本は新しい `plugins/spec-loop/scripts/decision-table.py` の docstring と関数（`partition`）に 1 つだけ置く**。scaffold は `_load` で読み込み（写さない）、Formal Checker の定義（`agents/formal-checker.md`）は分け方をそこに指し、総当たりにそのスクリプトの CLI を使ってよいと書く。
  分け方: boolean は 2 値・enum は全部の値（代表値）・integer は条件が変わる境の両側の値（`min a` → a-1, a／`max b` → b, b+1／値 v → v-1, v, v+1）。境で分けたどの区間も 1 つ以上の値を持つので、区間の代表値はその値が兼ねる。直積は入力の項目の順。
- 組み合わせごとに当たる行を引き、**当たらない（抜け）・違う結果の行が 2 つ以上当たる（矛盾）なら止まる**（Formal Checker の数え方と同じ。同じ結果の重なりは最初の行に結ぶ）。
- 生成したケース: id `<機能>-T<表の番号>-C<組み合わせの番号>`、題 `決定表 <ref>: <項目>=<値>・…`、`ref` は当たった行。入出力のケースとして Red テストのメソッド・Issue の本文の Red テストの表・`--red-check`・v2 の追加／変更／保持に出る。並びは手で書いたケースの後ろに表の順・組み合わせの順。
- **機能の指紋（dev-loop の `spec-fingerprint.py` の写し）は機能のオブジェクトのまま**——展開したケースを中間表現に書き戻さない（指紋の式が 2 つのプラグインで一致したままになる）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/decision-table.py` — 新規。分け方・組み合わせ・抜けと矛盾の判定・CLI
- `plugins/spec-loop/scripts/scaffold.py` — `tables` の検査・展開・Red テスト・本文・`--red-check`・v2 の比べ・内訳
- `plugins/spec-loop/references/spec-ir.md` — `tables` の節
- `plugins/spec-loop/references/tree.md` — 形式検査の対象と実装（決定表は scaffold の経路・権限とロールは照らさない・理由・実装の側の手段）
- `plugins/spec-loop/agents/formal-checker.md` — 分け方の指し先
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 決定表を `tables` に書き起こす 1 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-decision-table.py` — 新規。回帰テスト（試料・変異・性質）
- `scripts/test-scaffold.py` — 生成・陽性対照・止まる試料・変異
- `scripts/check-all.py` — 新しいテストの収録
- `.github/workflows/plugins.yml` — 新しいテストのステップ
- `CLAUDE.md` — `decision-table.py` とテストの行・`scaffold.py` の行
- `docs/plans/issue-1898.md` — この計画

触らない:

- 権限・ロール（Alloy）を実装に当てる段——範囲の決定で対象外
- dev-loop（`spec-fingerprint.py`・`formal-sync.py`）——指紋の式も対象の扱いも変えない
- `check-formal-rerun.py`・`formal-statechart.py`——TLC の対象だけのまま
- `scaffold-estimate.py`——決定表の行は仕様のテストケースの表の行ではないので数え方は変わらない
- 性能テスト——入力は手で書いたケースのまま

依存の追加・更新: なし（標準ライブラリだけ）
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 分け方を述べる箇所は 4 つ（本体の docstring と `partition`・spec-ir.md・formal-checker.md・tree.md）と CLAUDE.md の 1 行。
分けない理由: 原本は本体の 1 つで、ほかの 3 つは指すだけにする（列挙を写さない）。テストが、scaffold が本体を読み込んでいること（本体を壊すと scaffold の出力が変わる）と、文書が本体を指していることを見る。

## デプロイ経路

ドキュメント（GitHub Pages）とプラグインの配布（マーケットプレイスの版）。マージで両方に乗る。

## 受入基準

経路（入口）——(a) scaffold の書く生成、(b) `--dry-run`、(c) `--check`、(d) `--red-check`（`--in-progress` も）、(e) v2 の分類（前の版の表と比べる）、(f) `--bundle`・`--foundation`・`--provisional`（本文と `issues.json`）、
(g) `decision-table.py` の CLI（Formal Checker が総当たりに使う）、(h) 中間表現を書く人（scaffold のスキル）、(i) Formal Checker（分け方を読む）。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | scaffold が、`tables` の決定表から全組み合わせ（入力ごとの境界値×代表値の直積）の入出力のケースを Red テストとして生成する。組み合わせの数・値は分け方どおり | (a)(b)(c)(f) | 試料: 2 入力（enum と integer の境）の表で、生成した Red テストのメソッドの数と入力の組が分け方の直積と一致 |
| 2 | 入力の分け方の原本は `decision-table.py` の 1 つで、scaffold はそれを読み込む（写さない）。Formal Checker の定義・spec-ir.md・tree.md はそこを指す | (a)(g)(i) | 本体の `partition` を壊すと scaffold の生成が変わる試料（変異）。文書の指し先の検査 |
| 3 | 生成したケースは決定表の行（`ref`）に結ばれ、id に表の番号と組み合わせの番号、題に入力の組み合わせがあり、Issue の本文の Red テストの表と失敗の出力から、どの行のどの組み合わせかが分かる | (a)(f) | 試料: 本文の行・Red テストのコメント・失敗したテストの名前 |
| 4 | 組み合わせの数が上限（256）を超える表は、間引かずに機能・表・数を名指しして止まる（書く生成・`--dry-run`・`--check`・`--red-check` が 1、書く生成は前の本文を消す） | (a)(b)(c)(d)(g) | 境は `test-decision-table.py`（enum 257 値の表で 1・256 値の表で 0。陽性対照）、scaffold の経路は `test-scaffold.py`（262 件の表で書く生成・`--dry-run`・`--check` が 1、前の本文を消す） |
| 5 | 抜け（どの行にも当たらない組み合わせ）・矛盾（違う結果の行が 2 つ以上当たる）があれば、組み合わせと行を名指しして止まる。同じ結果の重なりは止めない | (a)(b)(g) | 試料ごと |
| 6 | 表の形の違反（キー・`base` が無い／入出力でない・条件の項目が入力に無い／型が条件に書けない／`nullable`・値が型に合わない・`expected` が出力に合わない・`error` が `errors` に無い・`ref` が原文に無い・`qa`）は止まる | (a)(b) | 試料ごと |
| 7 | `references/tree.md` に、権限・ロールは実装と照らさないこと・その理由・実装の側で確かめる手段（Red テストの用意したケース）を書き、決定表・計算ルールは scaffold の `tables` の経路で実装に当たることを書く | (h)(i) | 文書の検査（テストが節の文言を見る） |
| 8 | 陽性対照: 決定表の 1 つの組み合わせだけ違う結果を返す実装に、生成した Red テストが失敗する（その組み合わせのテストだけ）。同じ実装は手で書いたケースだけなら緑。正しい実装は緑 | (a) | test-scaffold の試料 3 つ |
| 9 | `tables` を書かない中間表現からの生成物（`scaffold/`・本文・`issues.json`）と出力・終了コードは、周の前と 1 バイトも変わらない | (a)〜(f) | 差分テスト（下） |
| 10 | 分け方は、条件の境の近くを含むどの整数の入力についても、同じ当たり方（どの行に当たるか）の値を 1 つ以上持つ（区間の代表値を落とさない） | (g) | プロパティテスト（下） |
| 11 | `decision-table.py` の CLI は、形の違反で 2、抜け・矛盾・上限で 1、通れば 0 と分け方と組み合わせの数を出す | (g) | test-decision-table の試料 |
| 12 | 版の 3 種類が 0.161.0 で揃い、新しいテストが `check-all.py` と CI に収録され、CLAUDE.md の行がある | — | `check-plugin-versions.py`・`test-check-all.py` |
| 13 | 差分テスト: 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | (a)〜(f) | 差分テストの記録 |
| 14 | 表の各行（プロパティテスト）について、ライブラリがあれば、プロパティテストが性質を破る変異で反例を出して落ちる（Verifier が示す）／無ければ、代替のテスト（標準ライブラリの `random` で生成した入力）が同じ変異で落ちる | (g) | プロパティテストの表 |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）: **本物の Formal Checker が、決定表を `decision-table.py` の分け方で総当たりするか**——判定役を起こさない（課金・`claude` を起こさない約束）。定義の文言が指していることまでを確かめ、人間のレビューに回す。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図・書き出しは触らない。scaffold の生成物は案件の正本のもので、このリポジトリには無い）。

プロパティテスト: あり

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| 10 | 数値の境界 | 生成した integer の条件の行の並び（値・`min`・`max`・範囲）について、窓（境の最小 -5 〜 最大 +5）のどの整数 x にも、当たる行の集合が x と同じ分け方の値が在る | `test_partition_covers_I10` | 無い（Hypothesis は依存の定義にも lockfile にも無い）／代替: 標準ライブラリの `random` で生成した例のテスト（`test_partition_covers_I10`）／理由: Issue も利用者も依存の追加を頼んでいない（不在の周は足さない） | 表 500 個・seed は出力に出す（固定しない）・行 1〜4・境の値 -50〜50 |

差分テスト: あり

## 承認済みの変更

承認済みの変更: なし

## 差分テストの記録

- 旧: 周の base `2fe7142f828a1a2a48b138a86539db88d9f45164` の `plugins/spec-loop/scripts/`（`git archive` でリポジトリの外に取り出す）
- 新: `4c669595`（1 パス目の指摘を直した後。差分テストを回した時点の `plugins/spec-loop/scripts/` と同じ。最初に回した `10ab958a` でも同じ結果だった——下の結果の 2 行目）
- 入力の出どころ: `scripts/test-scaffold.py` の試料（`4c669595` の `CASES` 753 件）のうち `tables` を含まないもの 723 件（名前が `決定表` で始まる 30 件を外す）。試料ごとに同じパスへ正本を作り直し（`build`・`generate_first`・`pre` も同じ）、新旧の `scripts/` を同じパスに置いて同じ引数で走らせる。git の日時は `GIT_AUTHOR_DATE`・`GIT_COMMITTER_DATE` で固定（基準コミットの SHA を揃えるため）。道具: `/private/tmp/claude-503/s/035856545960/scratchpad/diff1898/harness.py`（`run-serial.py` 越し）
- 正規化した項目: なし（終了コード・標準出力・標準エラーと、生成した正本の木のファイル（`.git` と `__pycache__` を除く）の sha256 をそのまま比べる）
- 結果: 同じ 723 件・違う 0 件（承認済みの変更の一覧に無い違い 0 件）
- 最初の回（`10ab958a`・試料 746 件のうち 723 件）も同じ 723 件・違う 0 件
- 陽性対照: 新側の `scaffold.py` の Red テストのコメントの書式を 1 か所変えた写し（`# {id}: {title}` → `# {id} {title}`）で先頭 10 件に当てると、違う 2 件（Red テストのファイルと本文を生成する試料。残り 8 件は生成の前に止まる試料）——差分テストは挙動の変更を検出する
- 回した場所: リポジトリの外（scratchpad の一時ディレクトリ）

## 関門の採否（1 パス目）

| 出所 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- |
| Verifier 反証 1・/code-review（並行して再現） | integer・boolean の `enum` を見ずに境界値で分け、`enum` の外の値で Red テストを作る（逆向きに偽の抜けで止まる） | 採る（直す） | `decision-table.py` の分け方を、`enum` のある項目は型によらず `enum` の値だけにした。値の照合も `enum` を見る。CLI は integer・boolean の `enum` を受ける。試料と変異（`decision-table.py` の 2・scaffold の 1） |
| Verifier 反証 2・/code-review（並行して再現） | 前の版の `--provisional` の照合（`cited_loosely`）が決定表の行の `qa` を数えない。`cited_qa` の変異が素通り | 採る（直す） | `cited_loosely` も行の `qa` を数える。今の版・前の版の試料と変異を 1 つずつ |
| Verifier 反証 3 | 差分テストの「新」`10ab958a` から HEAD までの差が計画ファイルだけでない（試料を 1 つ足した `8ad93fa5`） | 採る（記録を直す） | `plugins/spec-loop/scripts/` は `10ab958a` から 1 パス目の終点まで変えていない。足した試料は `tables` を含むので差分テストの対象の外。2 パス目の前に、直した本体で差分テストを回し直して記録を書き直す |
| /code-review 1 | 決定表のケースが、手で書いたケース・ほかの表のケースと同じ入力に違う結果を期待しても止まらない（緑にできない Red テスト） | 採る（直す） | `table_clashes` で同じ入力の違う結果を両方の id で名指して止める。試料 2 つ（書いたケース・2 つの表）と変異 |
| /code-review 2 | 同じ結果の重なりで前の行に全部覆われた行が、仕様のテストケースの内訳で「どちらにも無い」になり止まる。試料が同じ ref で判別しない | 採る（直す） | 内訳は表の行の全部を Red テストに数える。どの組み合わせにも当たらない行は `decision-table.py` が名指して止める（全部の行が 1 つ以上の組み合わせに当たり、その結果を期待する）。試料は自分の番号の行 R-F5 を仕様のテストケースの表に置いて書き直した |
| /code-review 3 | dev-loop の readiness の確認表が `tables[].rules[].ref` を読まず、決定表で Red テストにした行を穴と数える | 外に出す（修正の行。起票は親） | 別のプラグイン（dev-loop。並行の #1896 の周が版を上げる）で、この周の範囲（spec-loop の生成）の外。後退ではない（`tables` は新しい口で、今までの案件の確認表は変わらない）。仕様の穴ではない（readiness が scaffold の `all_cases` を読み込めば決まる） |
| /code-review 4 | `--foundation` の土台の本文の「Red テストのケース N 件」と seed の共有の分母が決定表のケースを数えない | 採る（直す） | `all_cases` で数える。試料と変異 |
| /code-review 5（nit） | 組み合わせの番号のずれの副作用（削除として出る・緑のケースの一覧と spec-writeback が指紋の変化と読む）が文書に無い | 採る（文書） | `spec-ir.md` の「決定表のケース」に書いた。id を内容から決める形は採らない——id は Red テストのメソッドの名前で、値に `-` や全角を含む enum から名前を作る決まりが要り、この周では決めない |

- **周の途中の手続きの誤り**: /code-review の 1 パス目が走っている間に、Verifier の反証 1・2 の直しを作業ツリーに書いた（/code-review の報告の `git status` の後の行に出た）。/code-review は起点の差分（`8ad93fa5`）で指摘を出しており、直しの検証はしていないと報告した——指摘は 1 パス目の終点のものとして採り、直しは 2 パス目で両方の関門に当てる。

## 未解決の判断

- なし

## 経験の還元

- この周の起票: 0 件

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1898-decision-table-red-tests`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1898`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `2fe7142f828a1a2a48b138a86539db88d9f45164`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 交絡を潰した手順: 実験なし（差分テストの陽性対照は記録の節）
- 1 パス目（起こした 2026-12-09T11:29:46Z・対象 `8ad93fa5`）: Verifier の報告 `/private/tmp/claude-503/s/035856545960/scratchpad/gate-1898-verifier-1-20261209T112946Z.md`・`/code-review` の報告 `/private/tmp/claude-503/s/035856545960/scratchpad/gate-1898-code-review-1-20261209T112946Z.md`
