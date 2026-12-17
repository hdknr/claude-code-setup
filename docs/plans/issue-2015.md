# Issue #2015: spec-loop scaffold: infra.csv が無いときに Python を仮定せず、生成器の無い言語では言語に依らない生成物だけを作る（#1962 の 1）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。親 Issue #2018。
- 使った線（出所: cruise の確かめた線（台帳 `issue-2018`）——利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`周の途中の課題 = 台帳に足して直す`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。
  **マージは親がする**——この周は PR を作り、PR 側の CI の最終結果を見るところまで。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.181.1 → 0.182.0。表の無い正本で scaffold が止まる——壊れる変更だが 0.x なので minor で上げ、移行の手順を `references/tree.md` の「基盤要件」に書く）と
  **dev-loop を minor**（3.0.0 → 3.1.0——周の途中で main の #2013 が 2.37.0 → 3.0.0 に上げたので、取り込んだ後の版から上げた。`references/spec-gap.md` に、Red テストを作っていない本文の読み方を足す）。
  `marketplace.json`・`plugin.json`・各プラグインの全 `SKILL.md` の 2 行。並行の周（#2013 も dev-loop）との版の衝突はマージの直前に親が扱う。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — 基盤要件の関門（表が無ければ止める・生成器の無い言語なら言語に依らない生成物だけを作る）・生成器の表・本文の言い分け・`--red-check`・`--foundation`・残った生成物・docstring
- `scripts/test-scaffold.py` — 試料（表が無い・生成器の無い言語・Python の回帰）・変異・写しの突き合わせ・既定の試料に基盤要件の表を置く
- `scripts/test-*.py` のうち、本物の `scaffold.py` を基盤要件の表の無い正本に当てる試料を持つもの — 試料に基盤要件の表（言語 Python）を足す（実走で決めた——`check-all.py` で落ちた次のもの）
  - `scripts/test-check-spec-writeback.py`・`scripts/test-rebuild-scope.py`（`test-rework-metrics.py` はこの試料を読み込む）・`scripts/test-parent-checklist.py`・`scripts/test-green-list.py`・`scripts/test-scaffold-screens.py`（`test-design-sources.py`・`test-spec-loop-dir.py` はこの試料を読み込む）
- `plugins/spec-loop/references/tree.md` — 「基盤要件」の「ゲート」と移行・「scaffold の出力」
- `plugins/spec-loop/references/handoff-issue.md` — Red テストを作っていない本文の形
- `plugins/spec-loop/references/spec-ir.md` — 中間表現は言語に依らない・`impl_module` の行
- `plugins/spec-loop/references/monorepo.md` — Python でないときの段落
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 止まったときの扱い・報告と版の 2 行
- `plugins/dev-loop/skills/dev-loop/references/spec-gap.md` — Red テストを作っていない本文の読み方
- `docs/plugins/spec-loop.md` — 公開ページの Red テストの節
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2015.md` — この計画
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック（`skill-metrics.py` が書く。`spec-gap.md` の行数）

触らない:

- TypeScript の生成器（次の Issue）
- 中間表現の形（`spec-ir.md` の決まり。言語に依らないまま）
- `build-proposal.py`・`check-infra-csv.py` の判定と終了コード（表が無いときの proposal の扱いは Issue の範囲の外）
- `--provisional` の暫定の言語の扱い（暫定の言語が Python で始まらなければ止めるまま——Issue の「暫定の回答の関門は今と同じに効く」）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「scaffold が言語をどう扱うか（Python だけ・表が無ければ警告して Python）」を述べる箇所は 9 つ——`scaffold.py` の docstring（作るもの・基盤要件・守らないもの）・
`tree.md`（ゲートの表と箇条・scaffold の出力の表）・`handoff-issue.md`・`spec-ir.md`・`monorepo.md`・`scaffold/SKILL.md`・dev-loop の `spec-gap.md`・公開ページ・`test-scaffold.py` の試料のコメント。
分けない理由: 関門の振る舞いと本文の形と、それを読む側（dev-loop）の文書は同じ 1 つの決まりで、片方だけ直すと文書が実装と食い違う。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。マージは親がする。

## 受入基準

経路（入口）——`scaffold.py` の書く生成・`--dry-run`・`--check`・`--red-check`・`--upto`（前の版の時点）・`--foundation`・`--bundle`・`--provisional`。
基盤要件の表の状態は 表が無い・言語が Python に決定・言語が生成器の無い値（TypeScript など）に決定・未決定・暫定・違反。読む側は dev-loop の `spec-gap.md`。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 基盤要件の表（`shared/infra.csv`）が無い正本では、Python の Red テスト・型を作らず、言語が決まっていないことと基盤要件の質問の起票（feasibility・req-loop）を示して止まる（1） | 書く生成・`--dry-run`・`--check`・`--red-check`。書く生成は前の本文を消し、`scaffold/` に何も足さない。陽性対照: 同じ正本に言語 Python の表を置くと 0 |
| 2 | 言語を生成器の無い値に決めた正本では、中間表現の検査・Issue の本文（と `issues.json`・課題一覧（案））・`scaffold/openapi.json`（と参考資料の写し）が作られ、`scaffold/types.py`・`scaffold/tests/`・`scaffold/perf/` は作られない | 書く生成（0）・`--dry-run`（0・何も書かない）。陽性対照: 中間表現を壊すと 1（検査は効く） |
| 3 | 2 のとき、作らなかったこと（Red テスト・型・性能テストと言語）が出力と本文に出る。本文は Red テストのファイル・sha256・Python の回し方を持たない | 書く生成・`--dry-run` の出力と、追加・変更・撤去の本文・`--bundle` の本文 |
| 4 | 2 のとき `--check` は言語に依らない契約で新しさを見る——前に作った Python の生成物（生成の印の付いた `types.py`・Red テスト・性能テスト）が残れば古いと言い、書く生成はそれを消す | `--check`・書く生成 |
| 5 | 2 のとき `--red-check` は Red テストが無いので判定しない（2）。`--foundation` は土台の本文が Red テストを前提にするので受け付けない（2） | `--red-check`・`--foundation` |
| 6 | Python の正本（言語が Python の表）での生成物（`scaffold/` の全部・Issue の本文・`issues.json`・課題一覧（案））と終了コード・出力は、前と同じバイト | 差分テスト（下の記録）。既存の回帰テスト |
| 7 | 関門（条件 1・仕様レビューの記録・暫定の回答・成果物の表・画面）は言語に依らず今と同じに効く | 生成器の無い言語の正本で、記録の最後が `抜けていない`・`暫定反映` の行・未決定の印で 1 |
| 8 | 生成器を言語ごとに差し替えられる形——言語から生成器を引く表があり、生成器の作るもの（型・Red テスト・性能テスト）は 1 か所で決まる。中間表現は言語に依らない（`spec-ir.md` の形を変えない） | コードの形（表に生成器を足せば使われる）。`spec-ir.md` の差分が決まりを変えていない |
| 9 | `--upto` で前の版の時点を見るときは基盤要件の関門を当てないまま——表が無ければ前と同じく Python で比べ、言語が生成器の無い値に決まっていればその契約で比べる | `--check --upto`・`--dry-run --upto` |
| 10 | 暫定の言語（`--provisional`）の扱いは今と同じ——Python で始まれば作り、始まらなければ止める（1） | 書く生成 |
| 11 | dev-loop の `spec-gap.md` が、Red テストを作っていない本文の印の行（本体の定数）を同じ文言で持ち、読み方（受入基準の表のケースをテストに書き起こす・照合は機能の指紋だけ）を書く | `test-scaffold.py` の写しの突き合わせ（言い換えた陽性対照つき） |
| 12 | 文書（`scaffold.py` の docstring・`tree.md`・`handoff-issue.md`・`spec-ir.md`・`monorepo.md`・`scaffold/SKILL.md`・`spec-gap.md`・公開ページ）が実装と食い違わない——**文面が主張する事実が真であること** | 文面と実走を突き合わせる |
| 13 | 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト |
| 14 | 版が 3 か所で揃い（`check-plugin-versions.py`）、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロック（dev-loop の `SKILL.md` の版の 2 行だけを変える——`--check` で確かめる）。図の書き出しは無い。
- 未証明: なし。BLOCKED: なし（受入基準はどれもこの環境で走らせて確かめられる）。
- プロパティテスト: なし（関門の分岐と本文の言い分けを足すだけで、往復・冪等性・数値の境界の不変条件を足さない。等価性（6）は差分テストで見る）。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `58f9f4978bbb2c9b7d248e89950852713226b085`（`git archive` でリポジトリの外に取り出す）。周の途中で main（`57c34761`。#2013）を取り込んで base が `57c34761c5dbf2a48beb50b26384dd05478671c7` に進んだが、`git diff 58f9f497 57c34761 -- plugins/spec-loop/scripts scripts/test-scaffold.py` は空——旧の木は取り込んだ後の base と同じ中身 |
| 新 | `696357b9835744d5249ea7894c0abda9d7239848`（実装のコミット。回したのはその木の `plugins/spec-loop/scripts/` と同じ中身の写し——`diff -r -x __pycache__` で一致を確かめた） |
| 入力の出どころ | 生成——`scripts/test-scaffold.py` の試料 836 件（`CASES` の全部。この周で既定の試料に言語 Python の基盤要件の表を置いた形）を、試料ごとに旧と新の別の一時ディレクトリで同じ手順（`build` → 前段の生成 → `pre` → 試料の引数で `scaffold.py`）で走らせる。seed は無い（決定的な試料）。比べるのは前段と本番の終了コード・標準出力・標準エラーと、作業ディレクトリの全部のファイルのバイト（sha256）と空のディレクトリ。言語が Python の表を持たない試料（表を置かない試料・生成器の無い言語の試料）29 件は比べる対象の外（`EXCLUDED`。受入基準 6 は Python の正本だけを言う） |
| 正規化した項目 | (1) 試料が作る git のコミットの時刻を固定（`GIT_AUTHOR_DATE`・`GIT_COMMITTER_DATE`）——旧と新で別に作るので、時刻でコミットの SHA と本文の基準コミットが変わる。(2) `.git/index` を比べない（ファイルの stat を持つ）。(3) 写した本体の `scripts/` を比べない（旧と新で違うのは当然）。(4) 2 件（「基準コミット: git の作業ツリーの根でない」「親のリポジトリのタグで凍結と読まない」）は、作業ディレクトリ自体を git の親リポジトリにして写した本体（`scripts/scaffold.py`）もコミットする試料で、違いは親リポジトリの `.git` の中（オブジェクトと参照）だけ——生成物・本文・終了コード・出力は同じ |
| 結果 | 836 件のうち 805 件が同じ、29 件が対象の外、2 件が上の (4) の `.git` の中だけの違い——**承認済みの変更の一覧に無い違いは 0 件**。1 回目（正規化 (1) の前）に `--bundle` の本文の 5 件で `sha256 を持つ` の空白が落ちた違いを見つけて直した（実装の誤り。`test-scaffold.py` の `bundled` に文面の確かめと変異「まとめた本文の Python の文面を変える」を足した）。陽性対照（著者）: 新の写しに 1 か所ずつ変更を入れて同じ比較——(a) 課題一覧（案）の `" Red テスト"` の前の空白を落とす（`v2` の試料 55 件で 34 件が違う）、(b) 本文の `neutral = loaded.generator is None` を `is not None` にする（`記録` の試料 18 件で 6 件が違う） |
| 回した場所 | リポジトリの外（scratchpad の `t2015/`——比べるスクリプト `diff.py`、旧は `git archive 58f9f497… plugins/spec-loop/scripts` を取り出した `old/`、新は `new-scripts/`、陽性対照は `mut-scripts/`・`mut2-scripts/`、結果は `diff-new.txt`・`diff-mut.txt`・`diff-mut2.txt`。一時の作業ディレクトリは `$TMPDIR/scaffold-diff-2015/`） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち

- （実装の中で仕様の穴を見つけたら、推奨で決めてここに書き、親に報告する）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2015-scaffold-language-neutral`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2015`・
  起点 `58f9f497`・base `58f9f4978bbb2c9b7d248e89950852713226b085`（`origin/main`。`prepare-worktree.sh` の出力）。
  main を取り込んだ（`5ad9e634`。#2013 の dev-loop 3.0.0）後の base は `57c34761c5dbf2a48beb50b26384dd05478671c7`（`git merge-base origin/main HEAD`）——関門にはこれを渡す。
- 割り目（手順 4）: 割らない（cruise の周）。
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet。木 `52b567a9`）: 反証 0 件。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2015-verifier-1-20261217T185829Z.md`。
  観察 1 件（計画の「触る」に `test-scaffold-screens.py` が無い）は計画に足して直した。Verifier は `test-scaffold.py` の全体を順番待ちで回せなかった（未確認と申告）——著者の回（`check-all.py` 緑・`test-scaffold.py` OK: 試料 836 件・変異 661 件）が木 `696357b9` で回している。

## 既知の限界・決着済みの論点

- TypeScript の生成器は次の Issue——この周は生成器を差し替えられる形と、生成器の無い言語の扱いまで。**決着の理由が誤っていると判断したなら、それは新しい反証である。**

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない——見つけた課題は `found-lines.md` の振り分けで親に報告する）
