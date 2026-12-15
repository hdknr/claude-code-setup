# Issue #1945: spec-loop: 直下に作るフォルダを、新規の正本では既定で docs/ の下（版の外）に置く

**不在の周（cruise #1957 の子。`/dev-loop:cruise 1957 --absent` の起動、2026-12-15T05:15Z）。** 線の出所: 利用者の確認（起動時・親 Issue #1957 の `cruise:` の行・2026-12-14T01:20:08Z、配布を見せて確かめた）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / 実機確認 = 止まる / マージ = 関門を通ればマージ（マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（古い値）。
子は PR を作り（`Fixes #1945`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は閉じない・閉じるキーワードで指さない。

版の上げ方（cruise の `references/parallel.md` の「版とマージの順」）: spec-loop を minor（口を足す。0.x なので minor。0.175.0 → 0.176.0）、
dev-loop を minor（置き場所の写しと読む口。2.35.0 → 2.36.0）、screen-spec を patch（置き場所の下を `docs` の変更に数えない・文書。0.25.0 → 0.25.1）。
**マージの直前に main を取り込んだら、3 つとも main の版の次に上げ直す**（親が子に取り込みを回す）。

## 周の在り処

- ブランチ: `issue/1945-spec-loop-dir`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1945`
- 起点: `f4896783`（`origin/main`）
- 周の base: `origin/main` → `f48967834cb30ec66a090ca7b50ce6ab68ce0534`

## 着手の時点の数え直し（2026-12-15・f4896783）

spec-loop が正本の根の直下に決め打ちで置くフォルダと、その読み書きの入口:

| フォルダ | 決め打ち | 入口 |
| --- | --- | --- |
| `spec-review/` | `scaffold.py` の `REVIEW_DIR`・`judge-runs.py blind` の `spec-review/v<n>.csv`・`git status -- spec-review` | scaffold の「抜けた」の読み・判定役の記録の写し |
| `reviews/` | `review-meeting.py` の `REVIEWS` | 会のディレクトリの検査（`notes`・`rows`） |
| `mock-review/` | `mock-review.py` の `RECORD_DIR` | `start`・`add`・`status`・`check`・`changes`・`finish` |
| `scaffold/` | `scaffold.py` の `OUT_DIR`（Issue の本文・目録・鮮度）・`green-list.py`（`scaffold.OUT_DIR`）・dev-loop の readiness（`scaffold.OUT_DIR` を製品のリポジトリに当てる） | 書く生成・`--dry-run`・`--check`・`--red-check`・`green-list.py record`・`check`・readiness |
| `hooks/spec_loop_pages.py`・`hooks/spec_loop_plugins/` | `init-mkdocs.py` の `HOOK`・`PLUGINS_DIR`・雛形 `templates/mkdocs/`（`mkdocs.yml` の `hooks:`） | `init-mkdocs.py`（雛形の写し・`--hook`。screen-spec の `write-screens.py mkdocs` もこれを呼ぶ） |

置き場所が `docs/` の下になると、`docs/` の下を見るものに置き場所が混ざる——`render-diagrams.py`（`docs/` の下の drawio・SVG を全部たどる）・
`mock-review.py`（`changes` は開始から `docs/` の下の変更を仕様レビューの対象に出し、`finish` は `docs/` の下に commit していない変更があれば書かない）・
screen-spec の `build-mock.py`（`docs` に未コミットの変更があるかをモックに書き込む）・MkDocs（`docs_dir` の下を全部公開する——雛形の `exclude_docs`）。
版の重ね合わせ（`merge-versions.py` の `find_versions`）は `v` と数字で始まる名前だけを読むので、`_spec-loop` は入らない。

数え直して外れたもの: `check-review-record.py`・`check-findings-csv.py`・`findings-by-feature.py` は表のパスを引数で受ける（決め打ちが無い）。
`formal-baseline.py`・`autopilot-ledger.py` の `spec-review` は段・スキルの名前でフォルダではない。`intake-code.py`・`parent-checklist.py` は `build/` だけを指す（`build/` は対象外）。
`autopilot-check.py`・`autopilot-start.py`（#1944）は置き場所のパスを持たない（#1944 のテストが「起動口と settings に正本のフォルダの置き場所を書かない」を見ている）。
design-system の `export-template.py` が写すのは design-system 自身のフック（`hooks/design_system_pages.py`）で、spec-loop の置き場所の対象ではない。
dev-loop の `check-spec-writeback.py` が見る `scaffold-green.txt`・`scaffold-source.txt` は直下のまま（Issue のとおり）。

**複製の数**: 置き場所の読み方は spec-loop の `merge-versions.py` に 1 つ置き（`spec_loop_dir`）、spec-loop と screen-spec と readiness（`--spec-loop` で spec-loop を読む）はそれを読む。
dev-loop は spec-loop を相対パスで指せないので `check-spec-writeback.py` に写しを 1 つ持ち（`spec-gap.md` の比べ方のコマンドがその口で置き場所を出す）、テストが原本と同じ試料で突き合わせる——複製は 2（原本と写し）。
分けない理由: `canon_dir`（#1620）と同じ形・同じ理由。文書は `references/versions.md` に節を 1 つ置き、ほかの本文・スキルの `spec-review/` などは「置き場所の下に読み替える」と 1 文で指す（#1620 の `docs` と同じ形）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/merge-versions.py` — 置き場所の読み方 `spec_loop_dir`（原本）と `--spec-loop-dir` の口
- `plugins/spec-loop/scripts/scaffold.py` — `OUT_DIR`・`REVIEW_DIR` を置き場所から
- `plugins/spec-loop/scripts/green-list.py`
- `plugins/spec-loop/scripts/judge-runs.py`
- `plugins/spec-loop/scripts/review-meeting.py`
- `plugins/spec-loop/scripts/mock-review.py`
- `plugins/spec-loop/scripts/init-mkdocs.py` — フックの置き場所・`mkdocs.yml` の `hooks:` と `exclude_docs`
- `plugins/spec-loop/scripts/render-diagrams.py` — 置き場所の下をたどらない
- `plugins/spec-loop/scripts/check-spec-exit.py` — `--docs` の図の鮮度（`render-diagrams.py` を読み込む）に置き場所の除外を渡す
- `plugins/spec-loop/templates/mkdocs/` — 雛形の `mkdocs.yml` の注釈（必要なら）
- `plugins/spec-loop/references/` — 置き場所の節（`versions.md`）・`tree.md`・`monorepo.md`・`spec-exit.md`
- `plugins/spec-loop/skills/*/SKILL.md` — 置き場所の 1 文・版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json`
- `plugins/screen-spec/scripts/build-mock.py` — 置き場所の下を `docs` の変更に数えない
- `plugins/screen-spec/scripts/write-screens.py` — 置き場所を読めない古い spec-loop にはフックを登録しない（関門 2 パス目の CR2-8 で範囲を広げた。受入基準は不変条件 3 の経路に足す——`check_old_spec_loop` が見る）
- `plugins/screen-spec/references/` — フックの置き場所の 1 文（`mkdocs.md`・`spec-loop.md` の下限）
- `plugins/screen-spec/templates/mkdocs/screen_spec_pages.py` — 説明の 1 文
- `plugins/screen-spec/skills/*/SKILL.md` — 版の 2 行
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `plugins/dev-loop/skills/dev-loop/scripts/check-spec-writeback.py` — 置き場所の読み方の写しと、置き場所を出す口
- `plugins/dev-loop/skills/dev-loop/references/spec-gap.md`・`references/absent-lines.md` — 置き場所の 1 文と比べ方のコマンド
- `plugins/dev-loop/skills/readiness/scripts/readiness.py` — 製品のリポジトリの置き場所の `scaffold/` を読む
- `plugins/dev-loop/skills/readiness/SKILL.md`
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json`
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック（`skill-metrics.py` が書き直す。dev-loop の `SKILL.md` の版の 2 行が変わるため）
- `.claude-plugin/marketplace.json`
- `scripts/test-spec-loop-dir.py` — 新規。読み方・写しの突き合わせ・双子の正本・止まる形・プロパティ
- `scripts/test-*.py` — 既存の回帰テストのうち、変えた口に当たるもの（必要なら試料）
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — 新しいテストの項と、変えたスクリプトの項の 1 文
- `docs/plans/issue-1945.md`

触らない:

- `build/`・`site/`（Issue のとおり対象外）・`scaffold-green.txt`・`scaffold-source.txt`（直下のまま）
- design-system のスクリプト（`design-review/` は design-system のフォルダで、Issue の対象の一覧に無い。`export-template.py` は design-system のフックを写す）
- 登録済みの Issue の本文（Issue のとおり書き換えない）
- `autopilot-check.py`・`autopilot-start.py`（置き場所のパスを持たない——#1944 のテストが見ている）
- プラグインの description（JSON 2 箇所）——カタログの紹介は変わらない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）

## 推奨で決めた仕様の穴（線: 仕様の穴 = 推奨で決めて起票）

| # | 穴 | 選択肢 | 推奨（決めた値） | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 行が `.` で、既定の新しい置き場所（`docs/_spec-loop/`）にも記録があるとき | (a) 止める（旧と新の両方に記録）(b) 行に従って直下だけを読む | (a) | Issue は「移す途中で旧と新の両方に記録があったら止める（どちらを読むか黙って選ばない）」——行の `.` は置き場所を決めるが、もう一方の記録を黙って捨ててよい理由にならない |

## 受入基準（不変条件 × 経路）

経路（入口一覧）: 置き場所を自分で決める入口の全部——spec-loop の `scaffold.py`（書く生成・`--dry-run`・`--check`・`--red-check`。Issue の本文のパス・目録・「抜けた」の読み）・
`green-list.py`（`record`・`check`）・`judge-runs.py blind`・`review-meeting.py`（`notes`・`rows`）・`mock-review.py`（`start`・`add`・`status`・`check`・`changes`・`finish`）・
`init-mkdocs.py`（雛形・`--hook`・`--dry-run`。screen-spec の `write-screens.py mkdocs` 経由も）・`render-diagrams.py`（書き出し・`--check`）・`merge-versions.py --spec-loop-dir`、
screen-spec の `build-mock.py`（未コミットの変更の注記）、dev-loop の readiness・`check-spec-writeback.py --spec-loop-dir`。
表のパスを引数で受けるスクリプト（`check-review-record.py`・`check-findings-csv.py`・`findings-by-feature.py`・`judge-runs.py` の `plan`・`check`・`summary`）は、渡されたパスのまま動く（変えない）。

| # | 不変条件 | 経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| 1 | 行が無く、直下に旧の置き場所のフォルダ（`spec-review/`・`reviews/`・`mock-review/`・`scaffold/`・`hooks/spec_loop_pages.py`）が 1 つでも在る正本で、全部を今と同じ直下で読み書きする（`hooks/` だけ在る形でも `spec-review/` を直下に作る） | 上の入口の全部 | `spec_loop_dir` が `.` | 既存の回帰テスト全部 ＋ 下の差分テスト ＋ `test-spec-loop-dir.py` |
| 2 | 行が無く、旧の置き場所のフォルダが 1 つも無い正本で、全部を `<正本のディレクトリ>/_spec-loop/` の下に作り、直下に作らない（陽性対照: 直下に `spec-review/` を置くと直下を読む） | 同上 | 既定の置き場所 | `test-spec-loop-dir.py` |
| 3 | 行の `.` で直下に置ける | 同上 | 行が勝つ | 同上 |
| 4 | 行がある正本で、対象のフォルダを全部、設定した置き場所で読み書きし、直下に作らない——直下に置いた形と行を付けた形の双子の正本で、各入口の結果がパスを読み替えれば同じ（陽性対照: 行を外すと違う結果になる） | 同上 | 同上 | 同上 |
| 5 | 版のディレクトリの中（`docs/v1/x`）・根の外（`..`・絶対パス）・正本のディレクトリの外（`other/x`）・正本のディレクトリそのもの・形の違う名前・symlink を経る値・行が 2 本以上・UTF-8 で読めず行がありうる `CLAUDE.md` で、どの入口も黙って直下を読まず判定していない側で止まり、`spec-loop の置き場所:` の行を名指す | 同上 | `SpecLoopDirError` | 同上 |
| 6 | 旧（直下）と新（置き場所）の両方に記録があると止まる（行が無いときは既定の置き場所、行が `.` のときも既定の置き場所——H1）。行のある正本で記録が行の指さない側（直下と既定の置き場所のうち行の値でないもの）にだけ在るときも止まる。行のある正本の直下は記録の形で読む（関門 1・2 パス目の指摘で足した——下の採否の表） | 同上 | 同上 | 同上 |
| 7 | `init-mkdocs.py` が雛形の `hooks:` と `exclude_docs` を置き場所に合わせて書き、フックを置き場所の下に置く（`mkdocs.yml` が既にあれば書き換えない。直下の形では今と同じバイト） | `init-mkdocs.py`（雛形・`--hook`） | 写すときに置き換える | `test-spec-loop-dir.py`・`test-init-mkdocs.py` |
| 8 | `scaffold/` を置き場所に作ったとき、Issue の本文のパス・`green-list.py`・`scaffold.py --check`・dev-loop（spec-gap の比べ方・readiness）が同じ置き場所を指す——直下の `scaffold/` の形と双子で、生成した Red テストが同じ結果になる | scaffold・green-list・readiness・`check-spec-writeback.py --spec-loop-dir` | 同上 | `test-spec-loop-dir.py` |
| 9 | dev-loop の置き場所の読み方の写しが spec-loop の原本と同じ試料で同じ結果（置き場所か拒否）を返す（写しを崩す陽性対照つき） | 写し | 突き合わせ | `test-spec-loop-dir.py` |
| 10 | `monorepo.md` に、この行を使うレイアウトと既存の正本の移し方（`scaffold/` と実装の CI の直し方を含む）がある。決まりの原本は `versions.md` の節 | 文書 | 文面 | 関門が読む |
| 11 | 置き場所が正本のディレクトリの下にあっても、`docs/` の下を見る入口に記録が混ざらない——`render-diagrams.py` は置き場所の下をたどらず、`mock-review.py` の `changes` は置き場所の下を変更に出さず `finish` は置き場所の下の未 commit で止まらず、`build-mock.py` は置き場所の下の未 commit を `docs` の変更に数えない | 3 本 | 置き場所を外す | `test-spec-loop-dir.py`（陽性対照: 置き場所の外の `docs/` の変更は出る） |
| 12 | 旧（周の base）と新（差分テストを回した成果物）に、直下の形（旧の置き場所のフォルダが在る）の同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト | — | 下の「差分テスト」 |
| 13 | 版を 3 箇所で揃えて上げる（spec-loop・dev-loop・screen-spec） | `check-plugin-versions.py`・`check-version-bump.py` | — | `check-all.py`・PR 側の CI |

この環境では証明できないもの: 本物の `mkdocs build` で置き場所のフックが読まれ `exclude_docs` が効くこと（CI に MkDocs が無い——`test-init-mkdocs.py` と同じく書いた `mkdocs.yml` の中身までを見る）。
手元に MkDocs があれば回して PR に貼る。**手元で回した（2026-12-15・`f888d398` の init-mkdocs・このリポジトリの uv の MkDocs）**: 空の正本に `init-mkdocs.py` で写し、`docs/_spec-loop/spec-review/` に目印のファイルを置いて `mkdocs build` が通り、目印はサイトに出ない。陽性対照: `exclude_docs` の `/_spec-loop/` の行を消すと目印がサイト（`_spec-loop/spec-review/notes.html`・検索の索引）に出る。フックの行を在りもしないパスにすると設定の誤りで止まる（＝置き場所のフックを読んでいる）。BLOCKED: なし。
生成物: 設計ドキュメント §8.2 の生成ブロック（dev-loop の `SKILL.md` の版の 2 行が変わる——`skill-metrics.py` で書き直し、`--check` で鮮度を見る）。図の書き出しは触らない。

プロパティテスト: あり

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| 5 | 等価性 | 生成した行の値 x について、`spec_loop_dir` が通すのは「x が `.`」か「`/` で区切った各部分が名前の形で、先頭が正本のディレクトリの名前、2 つ以上の部分、2 つ目が版の形でない」ときだけ（テストの側で別に書いた判定と一致） | `test_value_property_I5` | 無い（Python の Hypothesis が依存の定義にも lockfile にも無い）／代替: 標準ライブラリの `random` で生成した例のテスト／理由: 依存を足さない（このリポジトリの検査は標準ライブラリだけ） | 例の数 400・seed は毎回変え出力に出す・部分は空・`.`・`..`・`v1`・`V2`・`_x`・`-x`・空白・`\`・非 ASCII・正本の名前から選ぶ |
| 9 | 等価性 | 同じ生成の値と `CLAUDE.md` の中身で、dev-loop の写しが原本と同じ結果（置き場所か拒否）を返す | `test_copy_property_I9` | 同上 | 同上 |

受入基準に足す行: 表の各行について、代替の例のテスト（標準ライブラリの `random`）が、性質を破る変異（版の形の判定を外す・写しの先頭の名前の照合を外す）で落ちる（Verifier が示す）。

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `f48967834cb30ec66a090ca7b50ce6ab68ce0534`（`git archive` でリポジトリの外に取り出す） |
| 新 | `b9ba8d35`（1 パス目の指摘を直したコミット。最初は `f231af40`（実装のコミット）で回した。`git archive` でリポジトリの外に取り出す。前の子は未コミットの作業ツリーで回していた——2026-12-15 の子がコミットの後に回し直した） |
| 入力の出どころ | `scripts/test-scaffold-screens.py` の `base()`（画面の表つきの v1 の正本）に、直下の `spec-review/v1.csv`（抜けた）を置いた正本を 2 形——(a) 直下に `hooks/spec_loop_pages.py` だけ在る（旧の印）・(b) 行 `spec-loop の置き場所: .`——で作る。直下の形だけを入力にする（行の無い・旧のフォルダの無い正本は Issue が振る舞いを変える範囲なので入れない） |
| 比べる出力 | 形ごとに 16 件（計 32 件）——`scaffold.py` の書く生成・`--check`・`--red-check` の終了コードと出力、`scaffold/` の全ファイルの中身、`build/scaffold/issues/` の全ファイル、`green-list.py record`・`check`、`review-meeting.py notes`、`mock-review.py start`（と記録が直下に在るか）・`status`、`judge-runs.py blind`、`init-mkdocs.py` の出力と書いた全ファイル、`render-diagrams.py --check`、`check-spec-writeback.py HEAD~1`、直下以外に `scaffold/` を作らないか |
| 正規化した項目 | 一時ディレクトリのパス（`<根>`・`<plugins>`）・コミットの SHA（7〜40 桁の 16 進）・生成した時点の HEAD の日時（ISO 8601）・モックの sha256（64 桁）・生成器の版の文字列（`screen-spec <版>`・`spec-loop <版>`——版を上げたので必ず違う） |
| 回した場所 | リポジトリの外（scratchpad） |
| 結果 | 比べた出力 32 件・違い 0 件。陽性対照: 新側の `scaffold.py` の `OUT_NAME` を `scaffold2` に変えると違い 8 件（2 形のそれぞれで、書く生成・`--check`・`scaffold/` の中身・Issue の本文）。新 = `f231af40`・`b9ba8d35` で回し直しても同じ（2026-12-15）。2 つ目の陽性対照: 新側の雛形の `mkdocs.yml` に 1 行足すと違い 2 件（2 形の `init-mkdocs`——書いたファイルも比べている。`difftest-mk.py`・`result-mut-mk.txt`）。スクリプトと結果は scratchpad の `diff1945b/`（`difftest.py`・`result.txt`・`result-mut.txt`） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち

- H1 の確認の Issue（立てたら番号を書く）

## 関門の進捗（再開点）

- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 1 パス目の指摘対応の起点: `f231af40`（1 パス目の関門に渡した時点の HEAD。実装のコミット）
- Verifier 1 パス目: 済（反証 0・観察 2。`/private/tmp/claude-503/s/846355983185/scratchpad/gate-1945-verifier-1-20261215T075912Z.md`）
- /code-review 1 パス目: 済（指摘 11。`/private/tmp/claude-503/s/846355983185/scratchpad/gate-1945-code-review-1-20261215T080200Z.md`）。採否は「既知の限界・決着済みの論点」の表——10 件直し 1 件退けた。直しは `b9ba8d35`
- 2 パス目: 済（終点 `b9ba8d35`。Verifier 反証 1・/code-review 指摘 9。採否は「既知の限界・決着済みの論点」の表）
- 2 パス目の指摘対応の起点: `b9ba8d35`・終点: `f888d398`
- 狭いパス: 済（`git diff b9ba8d35 f888d398`。反証 2——どちらもテストの抜け（R1: 直下の `scaffold/tests` の枝・R2: 古い spec-loop の登録の止め）。本体の誤りは無し。差分テスト（新 = `f888d398`）違い 0・陽性対照 8。`/private/tmp/claude-503/s/846355983185/scratchpad/gate-1945-narrow-1-20261215T103615Z.md`）。指摘は PR に 1 件ずつ書き、マージ前の判断（推奨で決めて起票・古い値）で扱う
- マージ前の判断: R1・R2 とも「直してからマージする」で直した（起点 `6927a36d`）。当て直しの検証を 1 回: 済（`6927a36d..1a32f69f`・反証 0。`/private/tmp/claude-503/s/846355983185/scratchpad/gate-1945-narrow-2-20261215T105213Z.md`）
- PR 側の CI の失敗（UTC の日時の正規化）を直した `36526d5a` に当て直しの検証を 1 回: 済（反証 0。`/private/tmp/claude-503/s/846355983185/scratchpad/gate-1945-reapply-1-20261215T110852Z.md`）
- 周の関門は全部済。残りは PR 側の CI と親のマージ（割らない（cruise の周））
- 実装の続き（2026-12-15）: 前の子の作業ツリーで `check-all.py` が 9 本落ちていた——直して緑（46/136 回し・90 本 CACHED・失敗 0）にしてから `f231af40` にコミットした
- 交絡を潰した手順: 旧と新を同じ一時ディレクトリ・同じ `HOME`・`GIT_CONFIG_GLOBAL`・同じ試料の作り方で回し、違うのはプラグインの写しの出どころだけ。版の文字列の違いは版を上げたことによるので正規化した（正規化の前は `refs/mock/index.html` の生成器の版の 2 行だけが違った）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 穴の記録 H1: 行が `.` で、既定の新しい置き場所（`docs/_spec-loop/`）にも記録があるとき | 採った: (a) 止める（`SpecLoopDirError`） | 不在の線 `仕様の穴 = 推奨で決めて起票` で推奨により決めた（上の「推奨で決めた仕様の穴」）。確認の Issue を立てる。受入基準は足さない（不変条件 6 はこの値を書いた行のまま） |
| 実装の続き（2026-12-15 の子）: 前の子の実装で `check-all.py` が 9 本落ちていた | 直した: 試料のフックの場所を置き場所から引く（`test-screen-spec-pages.py` の `hooks_dir`。`test-build-mock-*` はそれを読む）・`test-scaffold.py` の置き場所の照合を `OUT_NAME` に・`references/tree.md` の「レビュー会の記録」の表の置き場所のセルからバッククォートの `versions.md` を外す（本体の定数との突き合わせ）・計画に件数の行 | 新しい既定（旧の置き場所の無い正本は `docs/_spec-loop/` の下）に試料が追いついていなかった。どれもテストと文書の追従で、本体の振る舞いは変えていない |

関門の指摘の採否（1 件 1 行）:

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR1-1 行のある正本で、記録が行の指さない側にだけ在ると黙って空の側を読む（重要） | 示せる（関門の試料: 行 `docs/_spec-loop` で直下に `mock-review/` だけ → `docs/_spec-loop`） | 6 の趣旨（どちらを読むか黙って選ばない）。Issue の「移す途中で止める」 | 直した: 反対側に記録があれば、行のある正本では片側でも止める（原本と写し・試料 3 件・`versions.md`・`monorepo.md`）。不変条件 6 の文言に足した。H1 の確認の Issue の本文もこの振る舞いで書く |
| CR1-2 旧の置き場所の印に `hooks/spec_loop_plugins` が無い | 示せる（直下に登録だけの正本が既定に倒れる） | 1 | 直した: 印に足した（原本と写し・試料・`versions.md`） |
| CR1-3 `init-mkdocs.py` の `port_problems` が名前だけで照らす | 示せる（直下の `hooks/` を指したままの `mkdocs.yml` で注意が出ない） | 7 の周辺（登録が呼ばれない形を言う） | 直した: 置き場所の下のパスごと照らす。試料と陽性対照を `test-spec-loop-dir.py` に足した |
| CR1-4 差分テストが init-mkdocs の書いたファイルを比べていない | 示せない——誤り | — | 退けた: `difftest.py` の init-mkdocs の結果は `norm` を通らず 3 つ目の要素（書いたファイル）ごと比べる。新側の雛形の `mkdocs.yml` に 1 行足す陽性対照で 2 形とも `init-mkdocs` に違いが出た（`diff1945b/difftest-mk.py`・`result-mut-mk.txt`） |
| CR1-5 mock-review の frontmatter の description が旧の置き場所 | 文面 | 10 の周辺 | 直した |
| CR1-6 `init-mkdocs.py` の docstring「行の無い正本の出力は変えない」が偽 | 文面 | 7 | 直した: 正本のディレクトリの行の話に狭め、`test-canon-dir.py` の検査の名前も直した |
| CR1-7 大文字小文字を区別しない FS で `Reviews/` が旧の印になる | 示せる（関門の試料 d） | 2 | 直した: ディレクトリの一覧で綴りのまま照らす（原本と写し・試料） |
| CR1-8 既定の置き場所が symlink を経ても通る（Verifier の観察 1 と同じ） | 示せる | 5 の趣旨 | 直した: 既定も部分ごとに確かめて止める（原本と写し・試料 2 件・`versions.md`） |
| CR1-9 `scaffold.py` の docstring に「正本の根の spec-review」 | 文面 | 10 の周辺 | 直した |
| CR1-10 別のリポジトリの形で、名前を変えた正本の置き場所の行を製品のリポジトリに書くと止まる | 示せる（関門の試料） | 8 | 直した: `tree.md` に `正本のディレクトリ:` の行も同じ値で書くと書いた（文面） |
| CR1-11 screen-spec の init のスキルが根の直下の `hooks/spec_loop_pages.py` だけを見て、新しい正本でフックの登録を飛ばす（重要） | 示せる（新しい正本ではフックが `docs/_spec-loop/hooks/` にある） | 7・8 の趣旨（入口が置き場所を指す） | 直した: 置き場所（`--spec-loop-dir`）の下を見るよう `SKILL.md` を直した |
| V1 観察 2: 差分テストの 16 件に `reviews/` の `rows`・mock-review の `add`・`finish` が無い | — | — | 記録だけ: それらは双子の正本（`test-spec-loop-dir.py`）と既存の回帰テストで見ている |
| V2-1・CR2-1 行の値が既定でも `.` でもないと、既定の置き場所にだけ在る記録を見ずに空の側を読む（重要。2 つの関門が同じ穴） | 示せる（行 `docs/sl`・`docs/_spec-loop/mock-review/` だけ → `docs/sl`） | 6 | 直した: 反対側を「直下と既定の置き場所のうち行の値でないもの」の両方にした（原本と写し・試料・`versions.md`） |
| CR2-2 根の直下に実装の `reviews/`・`scaffold/` があると、行を書いても「直下にだけ在る」で止まり行が勝たない（重要） | 示せる（関門の試料） | 3・4 | 直した: 行のある正本の直下は、中身が spec-loop の記録の形か（`SPEC_LOOP_RECORDS`）で読む。行の無い正本は名前のまま（不変条件 1）。試料 5 件 |
| CR2-3 前から持つ `mkdocs.yml` の正本で、新しい既定の置き場所の記録が公開サイトに載る（重要・情報の公開） | 示せる（`exclude_docs` の無い設定） | 7・11 の趣旨 | 直した: `init-mkdocs.py` が在る設定の `exclude_docs` に置き場所が無ければ `注意:` を出す（行ごとに照らす）・`versions.md` に手で足すと書いた。在る設定は書き換えない（今までの決まり）。試料と陽性対照 |
| CR2-4 `monorepo.md` の移す手順の `git mv` が、`docs/_spec-loop/` が無いと失敗する | 示せる（関門が一時リポジトリで rc=128） | 10 | 直した: 先に `mkdir -p` |
| CR2-5 dev-loop の `spec-gap.md` の sha256 の段に、本文の `scaffold/…` を置き場所に読み替えると書いていない | 文面 | 8 | 直した |
| CR2-6 `build-mock.py` が置き場所を決められないとき理由を言わない | 示せる | 5 | 直した: 標準エラーに `警告:` で理由（`spec-loop の置き場所:` の行を含む）を出す。モックは作る（前と同じ）。テストは足していない（狭いパスで見る） |
| CR2-7 `port_problems` の照合が部分文字列で、直下の形で置き場所のフックを指す設定を通す | 示せる | 7 の周辺 | 直した: `mkdocs.yml` の項目の行と等しいかで照らす（`points_at`）。試料 |
| CR2-8 screen-spec が古い spec-loop（0.175.0 以前）と組むと、フックを直下に登録して後で「両方に在る」になる | 示せる（関門の筋書き） | 7 の周辺 | 直した（別の手当て）: `write-screens.py mkdocs` が、見つけた spec-loop が `spec_loop_dir` を持たなければ登録せずに 2。`SPEC_LOOP_MIN` を上げるのは、検査（`check-screens.py`）まで古い spec-loop で止めることになり広すぎるので採らなかった |
| CR2-9 `--spec-loop-dir` に在りもしない根を渡すと既定を出して 0 | 示せる | 5 の趣旨 | 直した: 根がディレクトリでなければ止める（原本と写し・試料） |
| `check-all.py` の 4 回目で `test-check-formal-rerun-jobs.py` が「SIGINT で 20 秒で終わらない」で落ちた | 単独で回し直して緑（検査 10・変異 17） | — | 記録: この周は形式検査のスクリプトに触れていない。重い検査が並んだときの時間の境の揺れと読む。5 回目の `check-all.py` は全部緑 |
| 狭いパス R1: 直下の `scaffold/tests` の枝（原本と写し）を外す変異がテストを素通りする | マージ前の判断: 直してからマージする（推奨。PR のコメント） | — | 直した: 試料 `scaffold/tests/t.py`・`scaffold/types.py` を足した。原本・写しの `|tests` を外す変異で赤（原本は試料と突き合わせの両方で） |
| 狭いパス R2: 古い spec-loop に screen-spec がフックを登録しない止めを外す変異がテストを素通りする | マージ前の判断: 直してからマージする（推奨。PR のコメント） | — | 直した: `check_old_spec_loop`（`def spec_loop_dir(` の目印を消した写しで 2・何も書かない、今の写しで登録する陽性対照）。止めを外す変異で赤 |
| PR 側の CI（design-system のジョブ・Linux）で `test-spec-loop-dir.py` の双子の Issue の本文が食い違った | 直した（テストの正規化だけ） | — | 原因: UTC で作ったコミットの日時を git が `…Z` で出し、正規化の正規表現（`±hh:mm` だけ）が当たらなかった。手元で `TZ=UTC` で再現し（直す前の式で 2 件の失敗・直した式で緑）、`Z` も受けるようにした。当て直しの検証を 1 回 |
| 関門の手順の逸脱: 2 パス目の `/code-review` が走っている間に、Verifier 2 パス目の反証を受けて作業ツリーを直し始めた | — | — | 記録: `/code-review` は 2 回目の見直しの試しを証拠に使わず、最後の指摘はコミット済みの `b9ba8d35` を読んで立てたと報告した。2 パス目の指摘は全部 `b9ba8d35` に対するものとして扱い、直しは狭いパスに当てる |

## 関門の記録

```dev-loop-gates
周の base: f48967834cb30ec66a090ca7b50ce6ab68ce0534
関門: Verifier 1 f231af40 反証=0
関門: /code-review 1 f231af40 指摘=11
関門: Verifier 2 b9ba8d35 反証=1
関門: /code-review 2 b9ba8d35 指摘=9
関門: 狭いパス b9ba8d35 f888d398 反証=2
関門: 当て直し 6927a36d 1a32f69f 反証=0
関門: 当て直し 0592e92b 36526d5a 反証=0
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

## 手順 8 の記録

- この周の起票: 1 件（仕様の穴 H1 の確認の Issue——不在の線 `仕様の穴 = 推奨で決めて起票` で立てる）
