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
| 新 | `0a496fb5040679bc3f0f7caca2d66c206e21cc8e`（狭いパスの指摘の直しの後に回し直した。前の回は `f6b5fbeb`（2 パス目の指摘対応の後）・`e0067693`（1 パス目の指摘対応の後）・`2b335588`（コミットの直前の作業ツリーで、中身はそのコミットと同じ）。4 回とも 74 件・違い 0 件） |
| 入力の出どころ | 生成——`scripts/test-readiness.py` の試料（`CASES` の全部。言語の表を持たない Python の正本）と、本物の scaffold で作った言語 Python の正本（Red テストあり・Red テストのファイルを外した）。言語の表が無い正本は `CASES` の合成の試料（`infra.csv` を持たない）が受ける。**74 件**（`CASES` 80 件から、言語を Python のほかにした試料と spec-loop の写しを変えた試料の 6 件を除く——旧は言語を読まないので比べる意味が無い。本物の scaffold の Python の試料 2 件を含む） |
| 正規化した項目 | 一時ディレクトリのパス（試料ごとに違う） |
| 結果 | 比べた 74 件・差分 0 件・一覧に無い差分 0 件（比べたもの: 終了コード・標準出力と書いた `table.md`・`guide.md`・読むだけを守ったか・書いた出力のファイルの一覧） |
| 回した場所 | リポジトリの外——旧は `git archive b402cb94… plugins/dev-loop/skills/readiness` を scratchpad の `c2017/old/` に取り出し、両方を一時ディレクトリに写して `scripts/test-readiness.py` の `run_one` で走らせた（台本は scratchpad の `c2017/diff.py`。リポジトリに残さない） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 関門の採否（1 パス目）

| # | 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V1-o1 | Verifier 1（観察） | 差分テストの入力から TypeScript・生成器の無い言語・spec-loop を変えた 6 件を外し、意図した変更は一覧でなく入力の除外で扱っている | 示せない（反証ではない） | 無し（受入基準 6 の「同じ」は Python の案件——受入基準 3——の範囲） | 退ける（旧は言語を読まないので、Python のほかの言語の試料は比べる相手が無い。承認済みの変更の一覧は「Python の案件で同じ」を崩す行を持たない） |
| C1-1 | /code-review 1 | TypeScript の試料が `--canon` と `docs/_spec-loop` の経路を当てていない（Red テストの有無の根が読みでしか確かめられていない） | 示せる（有無の根を正本にする変異が、どの試料でも赤にならなかった） | 1（経路 `--canon`・`docs/_spec-loop`） | 直す（試料 2 件と変異 2 件を足した。変異は新しい試料で落ちることを当てた） |
| C1-2 | /code-review 1 | 計画の差分テストの「入力の出どころ」が、回していない「言語の表を外した本物の scaffold の試料」を挙げる | 示せる（台本の入力に無い） | 5（記録が事実と合う） | 直す（記録を回したものに合わせた） |
| C1-3 | /code-review 1 | readiness の `SKILL.md` の TypeScript の回し方が素の `node --test` で、scaffold が本文に書く回し方（`--test-concurrency=1 --test-force-exit`）と違う。`<機能>` の名前も実物と違う | 示せる（`scaffold.py` の `NODE_TEST`） | 5 | 直す（scaffold が本文に書いた回し方を指す文にした） |
| C1-x | /code-review 1（範囲の外） | `code-review` のスキルがメインの作業ツリー（main の #2016）の差分を読み、`scaffold.py` に 5 件を挙げた（U+2028 の逃がし・TMPDIR の記号・`structuredClone`・空の JSON の理由・削除の本文） | 確かめていない | 無し（この周の差分の外） | 記録だけ（#2016 への指摘として親に報告する。2 パス目からは対象を worktree のブランチに名指して渡す） |

## 関門の採否（2 パス目）

| # | 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V2-o1 | Verifier 2（観察） | V1-o1 と同じ（受入基準 6 の文面に「Python の案件」の限定が無い） | 示せない（反証ではない） | 無し | 退ける（受入基準は手順 3 で固定した。6 の「同じ」は受入基準 3 の Python の案件を指す——TypeScript の変更は受入基準 1・2 の試料が直に見る） |
| C2-1 | /code-review 2 | ref はファイル単位で、そのケースのテストを含むかは見ない（Python も同じ粒度。docstring の「守らないもの」に無い） | 示せる（中間表現に足したケースと古いファイル——読みで） | 5（文書が守らないことを書かない） | 直す（「守らないもの」に書いた。振る舞いは変えない——Python と同じ粒度） |
| C2-2 | /code-review 2 | 言語は正本から読み、scaffold が作ったときの言語は見ない（言語を変えた版で回し直す前は穴が出る） | 示せる（読みで。穴が出る側） | 5 | 直す（「守らないもの」に書いた） |
| C2-3 | /code-review 2 | `load_spec_loop` の `needs` に、もう使わないモジュールの `test_file` が残る | 示せない（今の spec-loop は持つ） | 無し | 直す（`needs` から外した。生成器の `test_file` は別に確かめている） |
| C2-x | /code-review 2（スキルの 2 件） | 古い spec-loop の 2 の文言・spec-loop の言語の関数が例外を出す形 | 前者は決着済み 2、後者は再現しない（レビューが壊れた表を当てて None） | 無し | 退ける |

## 未解決の判断・確認待ち

1. **仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で推奨により決めた）: ref は Red テストのファイルが在ることを求めるか。**
   Issue は「Red テストを外すと 0」を受入基準に持つが、今の ref は中間表現だけで決まり、ファイルを見ない（Python も）。
   - A: Python のほかの言語だけ、在るファイルを ref に数える。Python は前のまま【推奨・採った】——受入基準の「外すと 0」を TypeScript で満たし、受入基準 3（Python の確認表を変えない）も満たす。
     Python でファイルが無いケースは「結果が無い」で穴になる（穴であることは変わらない）。
   - B: どの言語も在るファイルだけを数える——Python のファイルが無いケースの表示が「ref 1・結果が無い」から「ref 0・テストが無い」に変わり、受入基準 3 に反する。
   - C: ファイルを見ない（中間表現だけ）——TypeScript で「外すと 0」を満たせない。
   親が確認の Issue にする（子は起票しない）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2017-readiness-ts-ref`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2017`・
  起点 `b402cb94`・base `b402cb94334839e8ce8f82aff08085bef8652ad8`（`origin/main`。`prepare-worktree.sh` の出力）。
- 計画の確定: `482c8886`（計画ファイルだけ）。実装: `2b335588`（`check-all.py` を順番待ち越しに 37/138 本・失敗 0・101 本 CACHED）。
- 手順 4 の割り目: 割らない（cruise の周）。
- 1 パス目の関門に渡した時点の HEAD: `a92b5477`
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2017-verifier-1-20261218T045535Z.md`（dev-loop:dev-loop-verifier・sonnet）。反証 0 件・観察 2 件
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2017-code-review-1-20261218T045535Z.md`。指摘 3 件（C1-1〜C1-3）と範囲の外 5 件。直すは C1-1〜C1-3。手順 4 への差し戻し: なし
- 1 パス目の指摘対応: C1-1〜C1-3 を直した。足した `docs/_spec-loop` の試料が共有の組（`TS_SUITE`）を書き換え、後ろの試料が落ちた（`check-all.py` の 1 回目で `test-readiness.py` が FAIL）——試料ごとに組を写すように直し、`check-all.py` 19/138 本・失敗 0（119 本 CACHED）
- 2 つ目の割り目（2 パス目の前）: 割らない（cruise の周）
- 2 パス目の関門に渡した時点の HEAD: `c8c33a19`（1 パス目の指摘対応の起点 `a92b5477`）
- Verifier 2 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2017-verifier-2-20261218T052216Z.md`（dev-loop:dev-loop-verifier・sonnet）。反証 0 件・観察 1 件
- /code-review 2 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2017-code-review-2-20261218T052216Z.md`（引数 `high issue/2017-readiness-ts-ref`——スキルが読んだ差分は指定の差分と一致）。指摘 3 件（C2-1〜C2-3）。直すは C2-1〜C2-3
- 2 パス目の指摘対応の起点（狭いパスの起点）: `c8c33a19`
- 2 パス目の指摘対応の終点（狭いパスの終点）: `f6b5fbeb`（C2-1〜C2-3。`check-all.py` 16/138 本・失敗 0）
- 狭いパス: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2017-narrow-1-20261218T054411Z.md`（dev-loop:dev-loop-verifier・sonnet。差分 `git diff c8c33a19 f6b5fbeb`）。反証 1 件（N1-1）
- N1-1（受入基準 5 を満たさない——この周が足した文が片方の向きで偽）: 線 `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）` の「満たしていない受入基準は先に直す」で直した。
  直す前に赤・直した後に緑: scratchpad の `c2017/lang-moved.py`（Python で作った Red テスト → 言語 TypeScript は「テストが無い」、TypeScript で作った Red テスト → 言語 Python は「結果が無い」を、docstring の行が言うか）。
  起点 `e174f088`（直す前の HEAD。計画ファイルだけのコミット）・終点 `0a496fb5`。`check-all.py` 25/138 本・失敗 0

## マージ前の判断（不在の線 `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`）

1. **狭いパスの反証 N1-1（受入基準 5 を満たさなかった——この周が足した docstring の行が片方の向きで偽）**: 推奨 **直してからマージする**——直した（`0a496fb5`）。
   直す前に赤・直した後に緑を同じ台本（`lang-moved.py`）で見て、別のティア（sonnet）の Verifier を直しの差分に 1 回当て直した（反証 0 件）。受入基準 5 は `満たす`。
2. **残課題（記録だけ）**: 1 パス目の `/code-review` のスキルがメインの作業ツリーの差分を読んで挙げた `scaffold.py`（#2016）への 5 件——この周の差分の外で、確かめていない。推奨 **マージする**（この周の受入基準に関わらない。親に報告する）。

## 関門の記録

```dev-loop-gates
周の base: b402cb94334839e8ce8f82aff08085bef8652ad8
関門: Verifier 1 a92b547755fe0c14ffa3464c85c202f2cc285105 反証=0
関門: /code-review 1 a92b547755fe0c14ffa3464c85c202f2cc285105 指摘=3
関門: Verifier 2 c8c33a19200db0d572b27e19dcaf960d66edc94c 反証=0
関門: /code-review 2 c8c33a19200db0d572b27e19dcaf960d66edc94c 指摘=3
関門: 狭いパス c8c33a19200db0d572b27e19dcaf960d66edc94c f6b5fbeb8affc6672261d187fa6a27333629e3fb 反証=1
関門: 当て直し e174f0880efb793fd74079cbc8f786d805bb1049 0a496fb5040679bc3f0f7caca2d66c206e21cc8e 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- **Python の案件は、Red テストのファイルが無くても ref を数える**——前のままにした（受入基準 3）。ファイルが無ければ組の結果が引けず「結果が無い」で穴になるので、穴が隠れることはない（未解決の判断 1。親が確認の Issue にする）。
- **言語の読み方を持たない古い spec-loop（#2015 より前。`decided_language`・`generator_for`・`PYTHON` が無い）は 2 で止まる**——前は Python として動いた。readiness は `--spec-loop` に渡した spec-loop を読み込むので、利用者のキャッシュの spec-loop が古ければ上げる（`claude plugin update`）。写しを持たずに古い spec-loop でも動かすと、言語の決め方が 2 箇所になる。
- **Node は使わない**——readiness はテストを走らせず、Red テストのファイルの名前と有無と、判断のファイルの組の結果だけを読む。試料の Red テストは本物の `scaffold.py` が作る（Node を要らない）。TypeScript の Red テストが本当に走って緑になるかは #2016 の `test-scaffold-typescript.py` の受け持ち。
- **基盤要件の言語が暫定（`暫定`）の行は、言語が決まっていない正本として Python で読む**——spec-loop の `decided_language` がそう返す。scaffold は暫定の言語では止まり、`--provisional` でも暫定の言語が Python で始まるときだけ作る（`scaffold.py` の `infra_gate`）——作られるのは Python の Red テストなので、Python で読むのと合う。

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない——見つけた課題は `found-lines.md` の振り分けで親に報告する）
- 切り分けの層: 学びなし——#2017 は #1962 の 3 を切り出した 1 件で、粒度は合っていた（戻し先なし）
- 焼き戻す学び: なし（「`/code-review` のスキルに対象を名指さないと、呼んだ側の cwd（メインの作業ツリー）の差分を読む」は 1 パス目で起き、2 パス目で引数にブランチを名指して防いだ——規範に足すほどの再発の実例は 1 件。親に報告する）
- 効いた行: R-02（C1-2・C1-3・C2-1・C2-2。記述の事実確認で、文書と実物の食い違いを挙げた）
- 効いた行: R-01（C1-1。試料が経路を判別しているかを問うた）
- 効いた行: V-05（N1-1。直した文の主張を当てて、片方の向きで偽を見つけた）
- 外部レビュー: 該当なし（PR #2062 で `external-reviews.py` が 3——`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い）
