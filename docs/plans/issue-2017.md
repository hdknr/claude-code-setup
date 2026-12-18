# Issue #2017: dev-loop readiness: TypeScript の Red テストとのつながり（ref）を数える（#1962 の 3）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。親 Issue #2018。
- 使った線（出所: cruise の確かめた線（台帳 `issue-2018`）——利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`周の途中の課題 = 台帳に足して直す`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。
  **マージは親がする**——この周は PR を作り、PR 側の CI の最終結果を見るところまで。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **dev-loop を minor**（3.2.2 → 3.3.0。readiness が TypeScript の Red テストを読む——能力の追加）。`marketplace.json`・`plugin.json`・dev-loop の全 `SKILL.md` の 2 行。
- 依存: #2016（PR #2052。main `b402cb94`）——scaffold の TypeScript の生成器（`GENERATORS`・`decided_language`・`generator_for`・`TypeScriptGenerator.test_file`）を読み込む。main の先端から始めた。

## 実データでの失敗（着手前に確かめた）

本物の scaffold（`scripts/test-scaffold-typescript.py` の試料。言語 `TypeScript 5`・ケース F1-1・F1-2 に `ref`）で `scaffold/tests/f_001.test.mts` などを作り、
組 `{"paths": ["scaffold/tests/"], "result": "pass"}` で `readiness.py scan` を当てた:

- TypeScript: `ref（Red テスト）あり 2 件` と出るが、`case:F1-1 … 結果が無い`・`case:F1-2 … 結果が無い` が穴に出る——ref が無い `scaffold/tests/test_f_001.py` を指していて、通った組のファイル（`f_001.test.mts`）とつながらない。
- 同じ試料を Python にすると F1-1・F1-2 は穴に出ない（確かめた）。
- `scaffold/tests/` を空にしても、TypeScript の ref は 2 件のまま（ファイルを見ていない）。

## 変更範囲

触る:

- `plugins/dev-loop/skills/readiness/scripts/readiness.py` — ref の Red テストのファイル名を基盤要件の言語の生成器で引く（spec-loop の `decided_language`・`generator_for`・`PYTHON` を読み込む）・Python のほかの言語は在るファイルだけ数える・生成器の無い言語は数えない・古い spec-loop は 2・docstring
- `scripts/test-readiness.py` — 本物の scaffold で作った TypeScript・Python の試料（Red テストを外す陽性対照）・生成器の無い言語・Python のファイルの無い試料・古い spec-loop・変異
- `plugins/dev-loop/skills/readiness/SKILL.md` — 手順 2 の Red テストの回し方に TypeScript（`node --test`）の 1 句と版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `CLAUDE.md` — `readiness.py` と `test-readiness.py` の行に TypeScript の Red テスト（#2017）
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック（`skill-metrics.py` が書く。変われば）
- `docs/plans/issue-2017.md` — この計画

触らない:

- spec-loop（`scaffold.py` の生成器・言語の決め方）——読み込むだけ
- readiness の引用の数え方・穴・判断のファイルの形
- Python の案件の ref の数え方（ファイルの有無を見ないまま。下の「未解決の判断」1）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「ref がどの Red テストのファイルを指すか」を述べる箇所は 3 つ——`readiness.py` の docstring（表の行と守ること）・`CLAUDE.md` の `readiness.py` の行・readiness の `SKILL.md` 手順 2。
分けない理由: 同じ 1 つの決まりで、片方だけ直すと文書が実装と食い違う。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。`docs/` の公開ページは触らない（生成ブロックが変われば公開ページの §8.2 も変わる——main への push で GitHub Pages）。マージは親がする。

## 受入基準

経路（入口）——`readiness.py scan`・`readiness.py report`（確認表 `table.md`・方向づけの文書 `guide.md`・終了コード）。
正本の基盤要件の言語は Python・TypeScript（生成器あり）・生成器の無い言語（Go など）・表が無い（言語が決まっていない。#2015 より前の正本）。
正本と製品のリポジトリが同じ・別（`--canon`）。spec-loop の置き場所が直下・`docs/_spec-loop`。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 本物の scaffold で作った TypeScript の Red テスト（`scaffold/tests/<機能>.test.mts`）を置いた試料で、中間表現の `ref` を持つケースの ref が数えられ、その Red テストを含む通った組でケースが「確かめた」になる | `scan`・`report`。試料は本物の `scaffold.py` で作る（言語 `TypeScript 5`） |
| 2 | 1 の試料から Red テストのファイルを外すと、そのケースの ref が 0 になる（陽性対照） | 同じ試料から `scaffold/tests/*.test.mts` を消す |
| 3 | Python の案件での確認表（`table.md`・`guide.md`）・`scan` の出力・終了コードは変わらない——言語の表が無い正本・言語 Python の正本・Red テストのファイルが無い Python の案件を含む | 差分テスト（下の記録）と既存の試料 |
| 4 | 言語は spec-loop の scaffold と同じ決め方で読み、写さない——`scaffold.py` の `decided_language`・`generator_for`・`PYTHON` と生成器の `test_file` を読み込む。生成器の無い言語は Red テストを作らないので ref を数えない。これらを持たない古い spec-loop は 2（判定していない） | 本体を読む・試料（生成器の無い言語・名前を抜いた spec-loop） |
| 5 | readiness の文書（`readiness.py` の docstring・`SKILL.md`・`CLAUDE.md`）が実装と食い違わない——**文面が主張する事実が真であること** | 文面と実走を突き合わせる |
| 6 | 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト |
| 7 | 版が 3 か所で揃い（`check-plugin-versions.py`）、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロック（dev-loop の `SKILL.md` の版の 2 行だけを変える——`--check` で確かめる）。図の書き出しは無い。
- 未証明: なし。BLOCKED: なし（Node は要らない——readiness はテストを走らせず、ファイルの名前と有無と判断のファイルの結果だけを読む。試料の Red テストは本物の scaffold が作る）。
- プロパティテスト: なし（往復・冪等性・数値の境界の不変条件を足さない。ref の数え方は言語ごとの決定的な試料で見る）。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `b402cb94334839e8ce8f82aff08085bef8652ad8`（`git archive` でリポジトリの外に取り出す） |
| 新 | （回したら書く） |
| 入力の出どころ | 生成——`scripts/test-readiness.py` の試料（`CASES` の全部。言語の表を持たない Python の正本）と、本物の scaffold で作った言語 Python の正本（Red テストあり・Red テストのファイルを外した・言語の表を外した）。件数は回したら書く |
| 正規化した項目 | 一時ディレクトリのパス（試料ごとに違う） |
| 結果 | （回したら書く） |
| 回した場所 | リポジトリの外（scratchpad の `c2017/`） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち

（周の中で決めたら書く）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2017-readiness-ts-ref`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2017`・
  起点 `b402cb94`・base `b402cb94334839e8ce8f82aff08085bef8652ad8`（`origin/main`。`prepare-worktree.sh` の出力）。

## 既知の限界・決着済みの論点

（関門に渡すたびに足す）

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない——見つけた課題は `found-lines.md` の振り分けで親に報告する）
