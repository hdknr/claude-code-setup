# Issue #1832 — dev-loop: 全部の Issue を回し終えた後に、テストフェーズへ渡せるか（要件どおりに動くか）を判定し、テストの方向づけを渡す

**不在の周である**——cruise（親 Issue #1851）の子として回す。出所: `/dev-loop:cruise 1851 --absent` の起動（2026-12-04T00:31Z）。
確かめた線（台帳 `issue-1851`。出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1832 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。並行の周: #1847（screen-spec）・#1800（design-system）・#1850（依存の取得経路の設定）。

**Issue の背景の案件は公開しない**——Issue の本文が挙げる案件は非公開のリポジトリの可能性があるので、この計画・コード・テスト・PR には案件の名前・件数・中身を書かず、合成の試料で確かめる。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/dev-loop/skills/readiness/SKILL.md` — 新しいスキル `/dev-loop:readiness`
- `plugins/dev-loop/skills/readiness/scripts/readiness.py` — 確認表と方向づけの文書を作るスクリプト（標準ライブラリだけ。spec-loop の `scaffold.py` を `--spec-loop` で読み込む）
- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 版の 2 行
- `plugins/dev-loop/skills/cruise/SKILL.md` — 版の 2 行
- `plugins/dev-loop/README.md` — スキルの節
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版（2.29.0 → 2.30.0）と description（readiness を 1 句）
- `.claude-plugin/marketplace.json` — 版と description（plugin.json と同じ値）
- `scripts/test-readiness.py` — 新しいテスト（変異テストを含む）
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの CI のステップ
- `CLAUDE.md` — dev-loop の項にスキル・スクリプト・テストの行（指すだけ）
- `docs/plans/issue-1832.md` — この計画

触らない:

- cruise の手順（`skills/cruise/SKILL.md` の本文）——cruise は readiness を呼ばない（下の「仕様の穴」）。版の 2 行だけ
- spec-loop——読み込むだけ。`scaffold.py`・`merge-versions.py`・`check-qa-csv.py` の決まりは写さない
- dev-loop の周の手順（`skills/dev-loop/SKILL.md` の本文）——版の 2 行だけ

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 確認表の行・穴の鍵・判断のファイルの形・終了コードの本体は `readiness.py` の docstring の 1 箇所。スキルの手順は `SKILL.md` の 1 箇所。README・CLAUDE.md・description は指すだけ。
spec-loop の決まり（版の重ね合わせ・ケースの数え方・Q&A の列と状態・Red テストのファイル名）は読み込むので写しを持たない。cruise の親 Issue の書式は、テストが本物の `parent-issue.py` の `parse` に当てて突き合わせる。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

**readiness を cruise の終わりから呼ぶか、独立したスキルにするか**——Issue の本文が「設計で決める」とし、利用者が呼ぶ入口と cruise の終わり方に関わるので、仕様の穴として推奨で決め、確認の Issue に残す。

- 選択肢:
  - A（推奨・採った値）: 独立したスキル `/dev-loop:readiness`。cruise は呼ばず、利用者が全部の Issue を閉じた後に呼ぶ
  - B: cruise の終わりから自動で呼ぶ
  - C: cruise の終わりの報告に「readiness を呼べる」と案内だけ足す（スキルは A と同じ）
- 理由:
  - readiness は spec-loop の正本を持つ案件でだけ意味があり、ローカルで全部のテスト（e2e・受け入れのシナリオ）を回し、見た目を比べる判断と、穴ごとに利用者の承認が要る。cruise は正本の無いリポジトリでも回り、不在でも回る——B は正本の無い案件・利用者の居ない cruise の終わりで、判断できないことを始める。
  - cruise を使わずに全部の Issue を閉じた案件にも同じ入口が要る（cruise の終わりにだけ在ると届かない）。
  - Issue にした穴は親 Issue のチェックリストの形で出るので、A でも cruise で回せる（受入基準の 4）。
- 捨てた案: B——上の 1 つ目。C——A に案内を足すだけで、この周では cruise の手順を変えない（cruise の本文を変える周は、利用者が C を選んだときに立てる）。

### 周で決める内部の名前（spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- **要件の行**: 共有の Q&A 表（`shared/qa.csv`）の `反映済み` の行と、画面の表（`requirements/screens/data/screens.csv`）の `画面ID`。帳票・業務フローの図など表の行で持たないものは数えない（docstring の守らないもの）。
- **つながり**: 仕様のケースは、中間表現のケースの `ref`（Red テストとの機械のつながり）と、`suites` のパスの下のファイルに番号が出る引用を別の列で数える。番号の境目は前後が英数字・`_`・`-` に続かないこと。
- **判断のファイル**: JSON。スキルが `suites`（ローカルで回した組と結果）・`qa`（振り分け）・`visual`・`flow_errors`・`holes`・`focus`・`guide` を書き、スクリプトは形と網羅だけを見る。
- **開いている差し戻し**: 共有と内部の Q&A 表の `確認中` の行、`暫定反映` の行、本文が `<!-- spec-loop-handoff: v` で始まる開いた Issue（`gh issue list --json` の出力を渡す。スクリプトは `gh` を呼ばない）。
- **出力**: `--out` のディレクトリに `table.md`・`guide.md` と印 `.readiness`。印の無い空でないディレクトリには書かない。
- **親 Issue のチェックリスト**: Issue にした穴を `- [ ] #<番号> <中身>` で出す。同じ Issue の穴は 1 行にまとめ、題の `#<数>`・依存の語を言い換える（cruise の `parent-issue.py` が拒むため）。
- **理由で残せない穴**（1 パス目の Verifier の反証 2 から）: 落ちたテスト（`suite:`・全部落ちたケースと画面）・`暫定反映`・`確認中`・開いている spec-loop の Issue は、`{"reason": …}` を書くと 1。直すか Issue にする。
  Issue の「残った穴に理由が付いている状態」を、テストが無い・結果が無いケースと画面・振る舞いの決定・見た目・流れの途中のエラーに当てる——落ちているテストや確かめていない回答を抱えたまま「ローカルで確かめ終えた」と書かないため。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

dev-loop を minor で上げる（2.29.0 → 2.30.0。スキルの追加）——`marketplace.json`・`plugin.json`・dev-loop の全 `SKILL.md`（3 本——足す `readiness` を含む）の 2 行。
並行の周（#1847・#1800・#1850）も `marketplace.json` の版を上げる。マージの直前に main が進んでいたら、main の先端の dev-loop の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。

## 受入基準（不変条件 × 経路）

入口: `readiness.py` の `scan`・`report` と、判断のファイル・Issue の一覧・出力のディレクトリを手で用意する経路、スキル `readiness` の手順。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| R1 | （Issue の受入基準 1）確認表が要件 → 仕様の ID → テスト → 結果をつなぎ、仕様のケースの `ref` と引用を別の列で数える。片方だけのケースはもう片方を 0 と出す。番号の境目に当たる語（`F1-30`・`XF1-3`・`F1-3-1`・`F1_3`）は引用に数えない | 中間表現の `ref`・テストのファイルの本文・2 つの組に入るファイル | `Facts`・`case_rows`。テストの試料と変異 |
| R2 | （受入基準 2）仕様に引かれていない共有の Q&A の決定を全部振り分けていなければ 1。`振る舞い` だけが穴で、`範囲の外`・`非機能・基盤` は理由が要り、穴にならず方向づけの既知の制約に載る | 判断のファイルの `qa` | `check_judgments`。テスト |
| R3 | （受入基準 3）見た目の比較と流れの途中のエラーの有無が確認表に出る。`違い（直す）`・定義に無い異常は穴、`違い（そのまま）`・`比べられない` は理由つきで人に見てほしいことに載る。比べる相手・異常の定義が無ければ `{"none": 理由}` で、無い節・形の違う節は 1 | `visual`・`flow_errors` | 同上 |
| R4 | （受入基準 4）開いた穴が残れば 3 で「実装の完了」と出さず（割合では決めない）、無ければ 0。落ちたテスト・暫定反映・確認中・開いている spec-loop の Issue は理由で残せない（1）。Issue にした穴は親 Issue のチェックリストの行で出て、cruise の `parent-issue.py` が読める | `holes`・`report` の終了コード・題に `#<数>`・依存の語がある穴・同じ Issue にした 2 つの穴 | `table_text`・`checklist_title`。テストが本物の `parse` に当てる（言い換えない題が拒まれる陽性対照） |
| R5 | （受入基準 5）方向づけの文書が確認表から作られ、4 つの節（自動テストで確かめた範囲・人に見てほしいこと・既知の制約・テストガイドと不具合の報告）を持つ。開いた穴が残れば頭に下書きと書き、内部の Q&A の番号（`D-`）をどの欄（判断のファイルの自由記述・中間表現の理由・穴）から来ても出さない | `guide_text`（spec-loop の `INTERNAL_NUMBER` で置き換える） | テスト |
| R6 | （受入基準 6）テスト環境の構築（デプロイ）を含めないことがスキルの本文と方向づけの文書に書いてあり、スクリプトはテストを走らせず・`gh` を呼ばず・正本と製品を書かない | `SKILL.md` の「段階の線引き」・`OUT_OF_STAGE`・全部の口 | 文面（関門が読む）とテストの前後の比較（正本・製品・spec-loop と dev-loop の写しが変わらず `__pycache__` も書かない） |
| R7 | 0 にしない——`suites` の無い判断のファイル・読めない入力・無い `--issues`・違う `--spec-loop`・版の無い正本は 2、無いパスの組・古い `holes` の鍵・形の違う値は 1 | 引数・入力のファイル | テスト |
| R8 | 書くのは `--out` の 3 つだけで、印の無い空でないディレクトリは 5、印があれば作り直す。違反・判定していないときは書かない | `--out` | `write_out`。テスト |
| R9 | 版が 3 種類で 2.30.0・description が JSON の 2 箇所で一致・指し先が実在する・新しいテストが `check-all.py` と CI に登録されている・description の共変（新しいスキルを足しただけで、dev-loop と cruise の frontmatter の要約は変わらないので `Skip-description-sync:` の trailer） | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py`・`check-description-sync.py`・`test-check-all.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: スキルの対話（全部のテストを回して `suites` に書く・振り分けと見た目の判断・穴ごとに利用者に訊いて承認したものだけ Issue にする）が、実際の利用者との対話でそのとおりに振る舞うか——文面は関門が読むだけで、`claude` を起こして回す Eval はこの周では作らない。
実案件（Issue の背景の案件）に当てた結果——非公開の可能性があるので、合成の試料だけで確かめる。

**生成物**: 生成物なし（`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` を測る——版の 2 行だけ変えるので `skill-metrics.py --check` で確かめる。図の書き出しは無し）。

プロパティテスト: なし（境目は番号の前後の 1 文字で決まり、例で尽くせる。判断のファイルの形は節ごとの有限の組）

差分テスト: なし（振る舞いを変えない受入基準は無い——新しいスキルとスクリプトを足すだけ）

マージの反映: ドキュメントとプラグインの配布

## 関門の指摘と採否

### 1 パス目（Verifier 反証 3 件。終点 `ca332502`）

| # | 指摘 | 採否 | 対応 |
| --- | --- | --- | --- |
| V1-1 | 方向づけの文書に `D-` が出る——除去が穴の行にしか掛からず、`focus`・`guide`・`visual` の理由・`excluded` の理由は素通し。正規表現も spec-loop の手書きの写し | 採る（R5 の未達） | 文書全体を spec-loop の `INTERNAL_NUMBER` で `（内部の番号）` に置き換える。写しを消して読み込む。試料「内部の Q&A の番号をどの欄から来ても出さない」と変異 3 件 |
| V1-2 | 落ちた組を理由つきの穴にすると「実装の完了」と出る | 採る（R4 の趣旨） | 落ちたテスト・暫定反映・確認中・開いている Issue は理由で残せない（上の「決めたこと」）。試料 4 件と変異 8 件 |
| V1-3 | `suites` の `paths` が `.` で始まる場所だと、その下を読まない | 採る（軽） | `.` で始まる部分は `paths` からの相対で見る。docstring の守らないものに書く。試料と変異 |

- 効いた行: V-03
- 効いた行: V-01

### 1 パス目（/code-review 指摘 6 件。Verifier の反証を直した作業ツリー（未コミット）を見た——レビューの最中に作業ツリーが変わったと報告にある）

| # | 指摘 | 採否 | 対応 |
| --- | --- | --- | --- |
| C1-1 | `paths` を `./tests/e2e/` で書くと、確認表は確かめたと出すのに方向づけの文書の節 1 がその組を 0 件と出す | 採る（R1・R5） | `check_suites` が `paths` を `--repo` からの相対に揃え、`in_suite` はそれで比べる。試料と変異 |
| C1-2 | 仕様のケースの番号が `D-` の形だと、節 1 の番号が置き換わり、理由つきの穴が既知の制約から消える | 採る（R5） | 置き換えは自由記述（`focus`・`guide`・`visual`・Q&A の質問と理由・`excluded` の理由・組の名前とコマンド・穴の理由）にだけ当て、ケースの番号・画面ID は置き換えない。内部の Q&A の穴の除外は、内部の行が理由で残せなくなったので消した。試料と変異 |
| C1-3 | 中間表現の `cases`・`excluded` が配列でないとトレースバックで 1 | 採る（R7） | 2（判定していない）にする。試料 2 件と変異 |
| C1-4 | spec-loop の置き場所・印・暫定の判別を写している | 採る | `QA_PATH`・`INTERNAL_QA_PATH`・`SCREENS_DATA`・`OUT_DIR`・`HANDOFF_MARKER`（版の手前まで）・`is_provisional` を読み込み、無ければ「spec-loop が古い」で 2。前の版の印も読む試料と変異 |
| C1-5 | 「結果が無い」（回していない）ケース・画面を理由で残せる | 採る（R4） | 理由で残せない穴に足す。試料と変異 |
| C1-6 | `gh issue list --limit 1000` で一覧が切れると spec-loop の Issue を数えない | 採る（軽） | スキルの手順 1 に「件数が `--limit` と同じなら上げて取り直す」 |

- 効いた行: R-02

## 関門の記録

```dev-loop-gates
周の base: 33b8643ebe12812e32db995655955c2dc65ef4d0
```

## 未解決の判断・確認待ち事項

- readiness を cruise から呼ぶか独立のスキルにするか（上の「仕様の穴」）——確認の Issue（PR を作った後に立てる。推奨のまま進めた。閉じるのは利用者）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1832-readiness-handoff`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1832`・起点 `33b8643e`・base `33b8643ebe12812e32db995655955c2dc65ef4d0`（参照 `origin/main`）
- 割り目（手順 4）: 割らない（cruise の周）
- 実験なし（着手時）
- 実装のコミット `b2eca64a`・`ca332502`。check-all（`ca332502`、run-serial 越し）: 129 本・失敗 0
- 1 パス目: Verifier（sonnet）反証 3（報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1832-verifier-1-20261204T011843Z.md`）・/code-review 指摘 6（報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1832-code-review-1-20261204T014337Z.md`）。終点 `ca332502`
- 1 パス目の指摘対応の起点は `ca332502`

## 経験の還元（手順 8）

- この周の起票: 1 件（確認の Issue——仕様の穴の線で立てる。関門の指摘からの起票は 0）

## 既知の限界・決着済みの論点

- **スクリプトはテストを走らせない**——`suites` の結果はスキルがローカルで回して書く。結果がいまのものかは見ない（docstring の守らないもの）。
- **引用は確かめていることを示さない**——番号がテストのファイルに出るだけで、その性質を確かめているかは読まない。だから `ref` と別の列で数え、方向づけの文書でもその旨を書く。
- **帳票・業務フローの図など、表の行で持たない要求は確認表に出ない**——見た目（`visual`）と流れ（`flow_errors`）の判断で拾う。
