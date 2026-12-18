# Issue #2016: spec-loop scaffold: TypeScript（Node.js）の Red テスト・型の生成器と Node での --red-check（#1962 の 2）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。親 Issue #2018。
- 使った線（出所: cruise の確かめた線（台帳 `issue-2018`）——利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`周の途中の課題 = 台帳に足して直す`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。
  **マージは親がする**——この周は PR を作り、PR 側の CI の最終結果を見るところまで。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.182.0 → 0.183.0。生成器を足す——能力の追加）と **dev-loop を patch**（3.1.0 → 3.1.1、main の取り込みで #2014 の 3.2.0 → 3.2.1、PR の後の取り込みで #2049 の 3.2.1 → 3.2.2。`references/spec-gap.md` の「Red テストを作っていない本文」の 1 行が「Python の Red テスト」と言うのを、生成器のある言語の Red テストと言い直す）。
  `marketplace.json`・`plugin.json`・各プラグインの全 `SKILL.md` の 2 行。並行の周（#2014）との版の衝突はマージの直前に扱う。
- 依存: #2015（PR #2029。main `e2bb741a`）——生成器の表（`GENERATORS`）の上に TypeScript の行を足す。main の先端から始めた。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — TypeScript の生成器（`types.ts`・`node:test` の Red テスト・性能テスト）・生成器ごとの名前の決まり（入口の名前の予約語・項目名・`impl_module` の形）・本文の言語ごとの書き方（ファイル・sha256・回し方・実装を置く場所・口の形）・`--red-check` を Node で走らせる・残った生成物を生成器ごとの名前で探す・docstring
- `scripts/test-scaffold-typescript.py`（新規）— TypeScript の正本の試料・Node で Red テストを走らせる陽性対照（実装なし・正しい実装・誤った実装）・`--red-check`・`--check`・本文・名前の決まり・言語の変更・変異
- `scripts/test-scaffold.py` — 生成器の無い言語の試料の言語を TypeScript から生成器の無い別の言語に替える（TypeScript に生成器ができるので）。Python の試料は変えない
- `scripts/check-all.py` — 新しい回帰テストの登録
- `.github/workflows/plugins.yml` — 新しい回帰テストの登録
- `plugins/spec-loop/references/spec-ir.md` — 言語ごとの違い（`impl_module`・口の形・予約語・型の限界）
- `plugins/spec-loop/references/tree.md` — scaffold の出力（TypeScript のファイル）・基盤要件のゲートの生成器の一覧
- `plugins/spec-loop/references/handoff-issue.md` — 本文の `## Red テスト` の言語ごとの形
- `plugins/spec-loop/references/monorepo.md` — Red テストを走らせる節の TypeScript の形
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 生成器の一覧・報告と版の 2 行
- `plugins/dev-loop/skills/dev-loop/references/spec-gap.md` — 上の 1 行
- `docs/plugins/spec-loop.md` — 公開ページの Red テストの節
- `CLAUDE.md` — 新しい回帰テストの行と、`scaffold.py` の行に TypeScript の生成器
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック（`skill-metrics.py` が書く）
- `docs/plans/issue-2016.md` — この計画

触らない:

- 中間表現の形（`spec-ir.md` の決まり。言語に依らないまま——言語ごとに変わるのは名前の決まりと `impl_module` の形だけ）
- `green-list.py`（緑のケースの一覧）——Python の Red テストを走らせるまま。TypeScript の正本で使えるようにするのは範囲の外（既知の限界に書く）
- `--provisional` の暫定の言語の扱い（暫定の言語が Python で始まらなければ止めるまま。#2031 の推奨のまま）
- 生成器の無い言語の扱い（#2015 のまま）
- JavaScript の生成器（Issue は TypeScript だけ）

依存の追加・更新: なし（Node は正本リポジトリの道具で、このリポジトリの依存の定義・lockfile は変えない。CI に Node を足さない——回帰テストは Node が無ければ走らせる部分を「走らせていない」と言い、手元で回した結果を PR に貼る）
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「scaffold がどの言語の生成器を持つか（いまは Python だけ）」を述べる箇所は 8 つ——`scaffold.py` の docstring・`tree.md`・`handoff-issue.md`・`spec-ir.md`・`monorepo.md`・`scaffold/SKILL.md`・dev-loop の `spec-gap.md`・公開ページ。
分けない理由: 生成器と、それが作るものを読む側の文書は同じ 1 つの決まりで、片方だけ直すと文書が実装と食い違う。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。マージは親がする。

## 受入基準

経路（入口）——`scaffold.py` の書く生成・`--dry-run`・`--check`・`--red-check`（`--in-progress`）・`--upto`・`--foundation`・`--bundle`・v2 以降の変更の判定。
基盤要件の言語は Python・TypeScript（生成器あり）・生成器の無い言語（Go など）。ケースの形は 入出力・前提と後の状態（`setup`・`after`・`seed`）・実行ごとに変わる出力（`$any`・`$ref`・`as`）・配列と入れ子のオブジェクト（`unordered`・`nullable`）・決定表・トレース。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 言語が TypeScript の正本で、中間表現の検査・Issue の本文（`issues.json`・課題一覧（案））・`scaffold/openapi.json` に加え、TypeScript の型（`scaffold/types.ts`）・Red テスト（`scaffold/tests/<機能>.test.mts`）・性能テスト（`nfr` を持つ機能だけ `scaffold/perf/<機能>.perf.mts`）ができる | 書く生成（0）・`--dry-run`（0・何も書かない）。陽性対照: 中間表現を壊すと 1 |
| 2 | 生成した Red テストを Node（`node --test`）で走らせると、実装が無ければケースの数だけ「未実装」で失敗し、正しい実装で全部緑になり、誤った実装で失敗する——ケースの形の全部（入出力・前提と後の状態・`seed`・`$any`・`$ref`・`as`・配列と入れ子・`unordered`・`nullable`・決定表・トレース）で | Node を走らせる部分（CI に使える Node が無ければ手元で回し、結果を PR に貼る）。陽性対照: 正しい実装で緑 |
| 3 | トレースのケースの Red テストは Python と同じ意味——口 `checkpoint` で段の前に止めてトレースの順に進め、競合する実装を赤に、正しい実装を緑にし、口を呼ばない・段を飛ばす実装を失敗にする | Node を走らせる部分。陽性対照: 排他を取る実装で緑 |
| 4 | `--red-check` が TypeScript の正本で Node で Red テストを走らせて判定する——v1 で実装なしは期待どおり（0）・変えないケースの失敗は 1・Node が無ければ 2（判定していない） | `--red-check`（Node を走らせる部分）と、Node が無い経路（偽の `PATH`） |
| 5 | `--check` が TypeScript の正本で鮮度を見る——生成直後は 0、手で直した・消した機能のテストが残った・Python の生成物が残った（言語を替えた）なら 1。書く生成は残りを消す | `--check`・書く生成 |
| 6 | 本文が言語の実装の場所と走らせ方を指す——`## Red テスト` のファイル・sha256・`node --test` の回し方・実装を置く場所（`impl_module` のモジュールが export する関数）・口（`reset_state`・`seed`・`checkpoint`）の形。性能予算・土台の本文・まとめた本文も | 書く生成の本文（追加・変更・撤去・`--foundation`・`--bundle`） |
| 7 | 名前の決まりがその言語の予約語で効く——TypeScript では入口の名前が JavaScript の予約語なら 1・項目名は Python の予約語でも通る・`impl_module` は正本の根からの ES モジュールのパス（形に反すれば 1）。Python の正本の決まりは変わらない | 書く生成。陽性対照: 同じ中間表現が Python の正本では 1 |
| 8 | v2 以降で言語を Python ↔ TypeScript に変えると、残る機能も全部を変更にする（#2015 の決まり——生成器が違う）。`--red-check` は前の版の Red テストを今の言語で作って同じ実装に当てる | v2 の書く生成・`--red-check` |
| 9 | Python の正本（言語が Python の表）での生成物（`scaffold/` の全部・Issue の本文・`issues.json`・課題一覧（案））と終了コード・出力は、前と同じバイト | 差分テスト（下の記録）。既存の回帰テスト |
| 10 | 生成器の無い言語（Go など）の正本の扱いは #2015 のまま（言語に依らない生成物だけ） | `test-scaffold.py` の試料（言語を替えた） |
| 11 | `references/spec-ir.md` に言語ごとの違い（`impl_module` の形・口の形・予約語・テストの置き場所と走らせ方・型の限界）が書いてあり、ほかの文書（`tree.md`・`handoff-issue.md`・`monorepo.md`・`scaffold/SKILL.md`・dev-loop の `spec-gap.md`・公開ページ・docstring）が実装と食い違わない——**文面が主張する事実が真であること** | 文面と実走を突き合わせる |
| 12 | 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト |
| 13 | 版が 3 か所で揃い（`check-plugin-versions.py`）、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロック（dev-loop の `SKILL.md` の版の 2 行だけを変える——`--check` で確かめる）。図の書き出しは無い。
- 未証明: なし。BLOCKED: なし（手元に Node v26.8.2 がある。CI に使える Node が無ければ、2・3・4 の Node を走らせる部分は手元で回して PR に貼る——Issue の受入基準がこの形を認める）。
- プロパティテスト: なし（往復・冪等性・数値の境界の不変条件を足さない。Red テストの意味が Python と同じこと（2・3）は、同じ試料と実装の組で Python と TypeScript の結果を突き合わせる決定的な試料で見る）。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `e2bb741a7152ce26a10a490118ee7be66adb7712`（`git archive` でリポジトリの外に取り出す） |
| 新 | `e8866e28`（2 パス目の直しと main の取り込みの後。`scaffold.py` の sha256 `d4d8abbc…`——`git archive` で取り出した木の `plugins/spec-loop/scripts/` で回した。前に実装のコミット `f3c953d3`・1 パス目の直しの後 `4cb21a03` でも回し、同じ結果だった。その後の `a380c05f` は `scaffold.py` の docstring の 1 行（守らないものの表の Node の版の文面）だけを変えた——挙動は変わらないので回し直していない） |
| 入力の出どころ | 生成——`scripts/test-scaffold.py` の試料（`CASES` の全部）を、試料ごとに旧と新の別の一時ディレクトリで同じ手順（`build` → 前段の生成 → `pre` → 試料の引数で `scaffold.py`）で走らせる。比べるのは前段と本番の終了コード・標準出力・標準エラーと、作業ディレクトリの全部のファイルのバイトと空のディレクトリ。言語が Python の表を持たない試料は比べる対象の外（受入基準 9 は Python の正本だけを言う）。試料の形は周の base の `test-scaffold.py` のもの（この周で生成器の無い言語の試料の言語を替えるが、それは比べる対象の外の試料） |
| 正規化した項目 | #2015 と同じ——試料が作る git のコミットの時刻を固定・`.git/index` を比べない・写した本体の `scripts/` を比べない。2 件（「基準コミット: git の作業ツリーの根でない」「親のリポジトリのタグで凍結と読まない」）は作業ディレクトリを親の git リポジトリにして写した本体もコミットする試料で、違いは親リポジトリの `.git` の中（オブジェクトと参照）だけ |
| 結果 | 試料 851 件: 同じ 805 件・比べる対象の外（言語が Python の表を持たない）44 件・違い 2 件（上の 2 件。親リポジトリの `.git` の中だけで、生成物・本文・終了コード・出力は同じ）。承認済みの変更の一覧に無い違いは 0 件。スクリプトは scratchpad の `t2016/diff.py`（#2015 の `diff-final.py` の写し） |
| 回した場所 | リポジトリの外（scratchpad の `t2016/`） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決め、親に報告する（起票は親）:

1. Red テストの道具——推奨: `node:test`（Node に入っていて依存を足さない。Issue の推奨のとおり）。
2. TypeScript の `impl_module` の形——推奨: 正本リポジトリの根からの ES モジュールのパス（拡張子つき。`.ts`・`.mts`・`.js`・`.mjs`）で、省けば `spec_impl.ts`。Red テストは走らせた場所（正本リポジトリの根）から解決する（Python の `python3 -m unittest` が根を読み込みの起点にするのと同じ）。
3. Red テストのファイルの拡張子——推奨: `.test.mts`（`package.json` の `type` に依らず ES モジュールとして読まれる）。型は `types.ts`。Node 22.18 以上（型を外して `.ts`・`.mts` を走らせる）を前提にし、`--red-check` は古い Node では 2（判定していない。/code-review 1 パス目の 2）。
4. 実装の口の形——推奨: 入口は `export function <id>(input)`（オブジェクトを返す。`async` でもよい）・`reset_state()`・`seed(<名前>, 値)`（値はオブジェクト）・トレースの口は 2 つ目の引数のオブジェクトの `checkpoint`（`await checkpoint("<段>")`。JavaScript は 1 本のスレッドなので、トレースの入口は `async` にして口を待つ）。
5. `integer` と `number` を JavaScript では区別できない——推奨: `integer` は `Number.isInteger` で見る（`1.0` は整数と読む）。既知の限界として `spec-ir.md` に書く。
6. 予約語——推奨: TypeScript の正本では入口の名前に JavaScript の予約語（と `eval`・`arguments`、export するとモジュールが thenable になる `then`——Verifier 1 パス目の反証 1）を使えず、項目名には予約語の制約を置かない（オブジェクトのキーは予約語でよい）。生成器の無い言語は今のまま Python の予約語で見る（#2015 のまま）。
7. `--provisional` で暫定の言語が TypeScript の表——推奨: 止めるまま（#2031 の推奨。TypeScript に生成器ができても、暫定の値で生成物の言語を決めない理由は変わらない）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2016-scaffold-typescript`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2016`・
  起点 `e2bb741a`・base `e2bb741a7152ce26a10a490118ee7be66adb7712`（`origin/main`。`prepare-worktree.sh` の出力）。
- 割り目（手順 4）: 割らない（cruise の周）。
- `check-all.py`（実装のコミットの後。2026-12-17T23:18Z〜）: 順番待ちの上限（3600 秒）で止まり走りきっていない。落ちたのは `check-plan-counts.py`・`check-plan-scope.py`（計画ファイルの件数の行と変更範囲の行の形——`6a2b315d` で直した）と `test-cruise-start.py`（1878 秒。この周は dev-loop の版の行しか触らない——走り直しで見る）。
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet。木 `6a2b315d`）: 反証 3 件。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-verifier-1-20261217T235810Z.md`。直しは `59e261c0`・`12da3075`。
- `/code-review` 1 パス目（high。木 `59e261c0`——起こした後に文面だけのコミット `12da3075` を足した。見たかは分からないので 2 パス目が覆う範囲に数える）: 指摘 8 件（important 3・nit 4・pre_existing 1）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-code-review-1-20261218T002953Z.md`。直しは `f0bda39f`。
- 割り目（2 パス目の前）: 割らない（cruise の周）。

### 1 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| V1 | Verifier | 入口の名前 `then` は export するとモジュールの名前空間が thenable になり、Red テストの `import()` が解決しない（固まる） | 採る（直す） | TypeScript の入口の名前に使えない語に `then` を足す。試料「入口の名前 then」と変異。`spec-ir.md` に書く |
| V2 | Verifier | TypeScript の正本で `impl_module` を省くのと `spec_impl.ts` と書くのが版の間で違う値になり、変更が出る | 採る（直す） | 版の間で比べる値を `impl_of`（省けば言語の既定）で読む。試料「impl_module の既定」（別のパスなら全部が変更の陽性対照つき）と変異 |
| V3 | Verifier | 題などの U+2028・U+2029 が `//` のコメントを抜けてコードになる | 採る（直す） | 生成した TypeScript の全部で `\u2028`・`\u2029` と書く（`ts_safe`）。試料 2 件（生の文字が残らない・Node で 3 件とも落ちる）と変異 |
| C1 | /code-review | 実装が handle を残すと `node --test` が抜けず、`--red-check` が 600 秒待って 2 | 採る（直す） | `NODE_TEST` に `--test-force-exit`（本文の回し方と `--red-check` の両方）。試料「残った handle」（60 秒で抜けて緑）と変異 |
| C2 | /code-review | 22.18 より古い Node では `--red-check` が 2 でなく 1 | 採る（直す） | `node --version` を読み、古ければ 2。試料「古い Node の --red-check」（偽の node）と変異。docstring の表を直す |
| C3 | /code-review | 正本のパスに glob の記号があると `node --test` がテストのファイルに当たらない | 採る（直す） | テストのファイルを正本リポジトリの根からの相対のパスで渡す（相対のパスに記号があれば 2）。試料「glob の記号を含むパス」と変異 |
| C4 | /code-review | Python から TypeScript に替えた書く生成が `tests/__pycache__` を残す | 採る（直す） | Python でない生成器の書く生成が `tests/`・`perf/` の `__pycache__`（中身がファイルだけ）を消す。試料と変異 |
| C5 | /code-review | 入出力のケースを持たない機能の性能テストが空の入力で落ちる（Python も前から同じ） | 記録だけ（pre_existing） | 前からある Python の形を写したもの。この周の範囲の外——親に報告する |
| C6 | /code-review | `NAMING` の初めの値が `None` で、`check_ir` を通らずに検査の関数を呼ぶと落ちる | 採る（直す） | 初めの値を `PYTHON` にする |
| C7 | /code-review | TypeScript の項目名の違反の文言が条件を 2 度言う | 採る（直す） | `field_note` を「予約語の制約は無い」にする |
| C8 | /code-review | 試料の関数 `plant_typescript` が Go の表を置く | 採る（直す） | `plant_go` に改名 |

- Verifier 2 パス目（sonnet。木 `4cb21a03`。その後は計画だけ）: 反証 1 件（弱い——Node 23.0〜23.5 を通す版判定）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-verifier-2-20261218T005430Z.md`。`test-scaffold-typescript.py` を Node 26.8.2 と 22.22.3 で緑、Node 22.15.1 で `--red-check` が 2 を自分で確かめた。差分テストの陽性対照（`behavior()` から入力を落とす）は差分を検出した。
- `/code-review` 2 パス目（high。木 `4cb21a03`）: 指摘 6 件（important 3・nit 3）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-code-review-2-20261218T004231Z.md`。
- 2 パス目の指摘対応: 起点 `341316aa`（対応を始める直前）・終点 `e8866e28`（最後のコミット）。間に main の取り込み `af4e4205`（#2014。dev-loop を 3.2.1 に上げ直した——版の行だけが衝突）が入る——直しの差分は `git diff 341316aa 29dabbde` と `git diff af4e4205 e8866e28`。
- main の取り込み（`af4e4205`）: #2014 が足した名前・番号との衝突なし（main が足したのは `docs/plans/issue-2014.md` だけで、スクリプト・試料・定数の名前を足していない）。

### 2 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| V2-1・C2-3 | Verifier・/code-review | 版の判定が Node 23.0〜23.5（型を剥がさない）を通す | 採る（直す） | 23 系は 23.6 以上を求める（`NODE_ODD`）。試料「古い Node の --red-check」に v22.17.1・v23.5.0 を足し、変異 2 件 |
| C2-1 | /code-review | 言語を替えた v2 で、残る機能のケースが全部 `回帰` になり、本文が「回帰のケースは緑」と言う（前の版の `impl_module` を今の言語で読むため） | 採る（直す） | 前の版の `impl_module` を前の版の言語の生成器で読む（`Before.generator`）。試料「言語を替えた撤去」と変異。`--red-check` の試料の期待（もう緑 3 件）を直した |
| C2-2 | /code-review | 言語を替えた v2 の撤去の本文が、前の版の実装・Red テスト・型を今の言語の名前で言う | 採る（直す） | 撤去の本文の実装・消したファイル・消えた型を前の版の言語の生成器で書く（`made`）。同じ試料と変異 |
| C2-4 | /code-review | `language_moved` の docstring の例が古い | 採る（直す） | 例を Python ↔ TypeScript・`Go` → `Rust` にする |
| C2-5 | /code-review | `generated_tests` の docstring が Python の名前だけを言う | 採る（直す） | 全部の生成器の名前を数えると書く |
| C2-6 | /code-review | `write` の引数 `foreign` が同じ名前の関数を隠す | 採る（直す） | `drop_pycache` に改名 |
| 著者 | — | 試料「残った handle」の変異（`--test-force-exit` を外す）が、時間切れで止めた後にファイルごとの Node の子を残す（手元で 8 個見つけて止めた） | 採る（直す） | プロセスグループで起こして時間切れならグループごと止め、残す handle は 90 秒で外れる（`e8866e28`） |

- 狭いパス（Verifier・sonnet。`341316aa..e8866e28`——直しの差分は `341316aa..29dabbde` と `af4e4205..e8866e28`）: 反証 1 件（F1——文面が Node の版を「22.18 以上」のまま言い、23.0〜23.5 を除く判定と食い違う。試料の `HAS_NODE` も同じ）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-narrow-1-20261218T012221Z.md`。Verifier が設計した変異 2 件（`made = gen`・`before_generator = loaded.generator`）はどちらも赤。
- F1 は受入基準 11（文面が主張する事実が真）を満たさないので、マージの前に直した（直す前の `grep -rn "22\.18"` で 6 ファイルが「22.18 以上」と言った——赤。直した後は「22.18 以上の 22 系か 23.6 以上」——緑）: `a380c05f`。当て直し（Verifier・sonnet。`b2e35380..a380c05f`）: 反証 1 件（F2——`plugins.yml` のコメントが古い線のまま）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-redo-1-20261218T013222Z.md`。境（22.17・22.18・23.0・23.5・23.6・24.0）で本体と試料の式が一致することを Verifier が確かめた。
- F2 を直した（`fb5461c4`。コメント 1 行）。当て直し（Verifier・sonnet。`a380c05f..fb5461c4`）: 反証 0 件（`docs/plans/` を除く全体に古い線が残らない）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-redo-2-20261218T013842Z.md`。
- `check-all.py`（2026-12-18T01:22Z〜。木は走らせている間に `a380c05f`・`fb5461c4` の文面の直しが入った）: `test-scaffold.py` が赤——変異 3 件（`__pycache__` の片付けと `write` の引数）が、2 パス目で足した TypeScript の片付け（C4）の同じ文面にも当たって届かなかった。`test-cruise-start.py` も赤（変異「ロックを取り直さない」が素通り。#2014 の試料で、この周は `cruise-start.py` とその試料に触れない——`git diff origin/main` が空。実装のコミットの後の 1 回目の `check-all.py` でも 1878 秒で落ちた。負荷の下の揺れの疑い——親に報告する）。ほかは全部緑か CACHED。
- 歯止めの赤の直し（`14a004a5`。挙動を変えずに文面を分け、変異の 1 件の文字列を新しい呼び出しに合わせた）: `test-scaffold.py` → `OK: 試料 851 件・変異 678 件`、`test-scaffold-typescript.py` → `OK: 検査 29 件・変異 23 件`。当て直し（Verifier・sonnet。`8f9b063e..14a004a5`）: 反証 0 件。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2016-redo-3-20261218T025131Z.md`。弱い所見 1 件（TypeScript の片付けの「消さない」側——サブディレクトリ・シンボリックリンクを含む `__pycache__`——に試料が無く、条件を外す変異が生き残る）は記録だけ（受入基準 5 は残りを消すことを言い、消さない側の守りは生成器の無い言語の片付けの試料が押さえている。親に報告する）。

```dev-loop-gates
周の base: e2bb741a7152ce26a10a490118ee7be66adb7712
関門: Verifier 1 6a2b315da2912cb394d4abf8615ee53a84b9b4fe 反証=3
関門: /code-review 1 59e261c0d0242dd0f88f937a58cfb0849690cf15 指摘=8
関門: Verifier 2 4cb21a03487c79ff3eb487ec38b1180db170215c 反証=1
関門: /code-review 2 4cb21a03487c79ff3eb487ec38b1180db170215c 指摘=6
関門: 狭いパス 341316aa8c2a82c8d19e2269cdb00cdf3e11b842 e8866e28d11daa70c33134784c661930bf0adb70 反証=1
関門: 当て直し b2e35380 a380c05f605b07b10fee838443b768f2190f9579 反証=1
関門: 当て直し a380c05f605b07b10fee838443b768f2190f9579 fb5461c4e7aa40bcebd16b856bbe4dd08e8d4bb6 反証=0
関門: 当て直し 8f9b063e3b424b9a80aba5eeee8246fbd10e2967 14a004a58b6df9dfd4b198c31da10612045d3d2b 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
受入基準: 10 満たす
受入基準: 11 満たす
受入基準: 12 満たす
受入基準: 13 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- `green-list.py`（緑のケースの一覧）は Python の Red テストを走らせるまま——TypeScript の正本で緑のケースの一覧を使うのは範囲の外（`tree.md` に書く）。
- JavaScript の数は 2^53 を超える整数を正確に持てない——中間表現の値は JSON のまま埋め込む。
- 前の版が生成器の無い言語（Go など）で、今の版で TypeScript にして機能を撤去すると、撤去の本文は前の版に無かった TypeScript の Red テストを「消した」と言う（前の版の言語に生成器が無いので、今の言語の名前で書く）。
- 入出力のケースを持たない機能の性能テストは空の入力で落ちる（Python の性能テストも前から同じ。/code-review 1 パス目の C5。範囲の外——親に報告する）。

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない——見つけた課題は `found-lines.md` の振り分けで親に報告する）
- 効いた行: V-03（狭いパスの F1 と当て直しの F2——文面が言う Node の版の線を、判定の式と照らして古い写しを見つけた）
- 効いた行: V-02（狭いパスの F1——主張ごとに一次ソースの行を引いて、6 ファイルの文面と本体の式の食い違いを並べた）
- （手順 8 で書き足す）
