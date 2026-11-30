# Issue #1608: 案件が名指すデザインシステムの版を上げたとき、消えた部品・変わった既定を起票の候補として出す

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: `/dev-loop:cruise 1632 --absent` の起動（再開。2026-11-30T07:59Z）——cruise の確かめた線（台帳 `issue-1632`）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし。
子は PR を作り（`Fixes #1608`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる（確認の Issue は閉じない・閉じるキーワードで指さない）。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: screen-spec を minor（版を上げたときの起票の候補を出すスクリプトを足す。0.x なので minor。0.16.0 → 0.17.0）。spec-loop・dev-loop・design-system・platform-spec は触らない。
**マージの直前に上げ直すときは、main の先端の screen-spec の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` と `skills/add/SKILL.md` の 2 行）。

## 周の在り処

- ブランチ: `issue/1608-design-system-diff`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1608`
- 起点: `5ad2bcc9`（`origin/main`）
- 周の base: `origin/main` → `5ad2bcc9515e159df6c0cd5d1018ef2452121dd5`

## 前の周から引き継ぐ前提

- #1606（PR #1708 ほか）: 案件は `settings.csv` の `デザインシステム,<持ち主>/<リポジトリ> <名前> <タグ>` で名指し、`screen-items.csv` の最後の列 `部品` に部品の層の `ID` か `名前` を書く。`check-screens.py` は部品の層を spec-loop の `external-profile.py` で読む（design-system のスクリプトは読み込まない）。
- #1612（PR #1739）: 組み合わせが合えば、デザインシステムの層 `パターン` の `screen-spec の項目` を既定の答えの起票の候補に出し、共有の Q&A 表の `質問` にパターンの ID があれば候補を消す——**起票した Q&A の行は `質問` にパターンの ID を持つ**。
- #1614（PR #1761）: モックは描画キット（層 `参照`）を読む。この周は触らない。
- #1605: 索引の層 `規則`（`ID,要約,リンク,区分,対象`、形式の版 1）。案件の表に規則を指す列は無い。
- platform-spec の `check-profile-diff.py`（#1457）: 2 つのタグの差分から、指した行の変わった・消えた・リンクの切れたを起票の候補に出す（番号を振らない・読むだけ）。差分は spec-loop の `external-profile.py` の `diff_layers`・`check_links`。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 決めた値 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | どこで出すか | (a) 新しいスクリプト `scripts/check-design-diff.py` (b) `check-screens.py` に `--new` を足す (c) spec-loop の関門につなぐ | **(a)**。関門にはつながない | `check-screens.py` は 1 つの時点の検査で、2 つのタグを比べる口を足すと終了コードの意味（1 = 違反）が混ざる。platform-spec も照合（`check-infra-profile.py`）と差分（`check-profile-diff.py`）を分けている。関門（spec-loop の `screen-gate.py`）につなぐと spec-loop の決まりが変わるので、使うのは利用者がタグを上げるときに呼ぶ口にとどめる |
| H2 | 比べる 2 つの版 | (a) 古い版は設定のタグ（`--old` で替えられる）、新しい版は `--new` か、無ければ手元の clone の `release-v<n>` のタグのうち索引の `profile.csv` を持ち n が最大のもの (b) `--new` を必須にする (c) platform-spec の名前の形の規則を写す | **(a)** | デザインシステムの名指すタグは `release-v<n>` の決まり（design-system の `references/outputs.md` の「使う側が読む時点」）なので、名前の形の規則を写さずに n で並べられる。既に設定のタグを上げた後なら `--old <上げる前のタグ>` で比べられる |
| H3 | 案件の表が「指す」行 | (a) 部品は項目の `部品`（古い版の層の `ID` か `名前` で行に引く）、パターン・規則は Q&A 表（共有と内部。版を重ねた全体）の `質問` に ID が語の区切りで現れる行 (b) 規則は項目の部品を `対象` に持つ規則も指したと読む (c) 規則は見ない | **(a)** | 部品の値と、既定の答えから起票した Q&A の `質問` のパターンの ID（#1612）は、案件が実際に書いたもの。規則には案件の表の列が無く、Domain Checker の指摘から起票した Q&A の `質問` に規則の ID が書かれる形だけが「指す」に当たる。(b) は `対象` の `全体` で全部の規則が候補になり、指していない行を出さない決まりに反する |
| H4 | 項目の値が新しい版の語彙に無くなったとき | (a) 種類（変わった・消えた・リンクが切れた）は ID で決め、値が新しい版の `ID` か `名前` のどれにも当たらなければ詳しくに `新しい版の部品に無い` を足す (b) 語彙の外を別の種類にする | **(a)** | 種類を ID で決めるのは spec-loop の `diff_layers` と platform-spec と同じ。名前だけを変えた部品（`変わった（列: 名前）`）と、消えた部品の名前を別の ID が引き継いだ形（`消えた` だが値はまだ使える）を、詳しくで言い分ける |
| H5 | 層が無いとき | (a) 部品は古い版に必須（無ければ 4）、パターン・規則は任意（古い版に無ければ指した行が無い）。新しい版に層が無ければ、指した行を全部「消えた」 (b) どれも任意 | **(a)** | 部品の層は `check-screens.py` が求める層（無ければ 4）。パターン・規則は任意の層（#1612・#1605）。新しい版で層ごと消えたのを 4 にすると候補が出ない（platform-spec と同じ扱い） |
| H6 | 終了コード | (a) platform-spec と同じ——0 候補なし・1 候補か違反・2 判定していない・4 止めた (b) 候補は 0 のまま出す | **(a)** | 候補を出すのが目的の口で、呼ぶ側が候補の有無を終了コードで分けられる。古い版の語彙に無い項目の値（`check-screens.py` の違反と同じ）は 1 の違反 |

## 変更範囲

触る:

- `plugins/screen-spec/scripts/check-design-diff.py` — 新規。2 つのタグの部品・パターン・規則の層を比べ、案件の表が指す行の変わった・消えた・リンクが切れたを起票の候補に出す
- `plugins/screen-spec/references/design-system.md` — 「版を上げたとき（#1608）」の節（候補の種類・指す行・層と形式の版・比べる版・終了コード）
- `plugins/screen-spec/README.md` — 中身の表と使い方
- `plugins/screen-spec/skills/init/SKILL.md` — 版の 2 行
- `plugins/screen-spec/skills/add/SKILL.md` — 版の 2 行
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — screen-spec の版
- `scripts/test-check-design-diff.py` — 新規。回帰テスト（変異テストを含む）
- `scripts/check-all.py` — 回帰テストの登録
- `.github/workflows/plugins.yml` — 回帰テストのステップ
- `CLAUDE.md` — スクリプトとテストの行
- `docs/plans/issue-1608.md` — この計画

触らない:

- `plugins/screen-spec/scripts/check-screens.py`・`build-mock.py`・`write-screens.py`・`mkdocs-pages.py`（読み込むだけ）
- `plugins/spec-loop/`・`plugins/design-system/`・`plugins/platform-spec/`・`plugins/dev-loop/`
- 説明文（`plugin.json`・`marketplace.json` の `description`）——能力の一覧は書き足さない（スキルの frontmatter と共変させる対象にしない）

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

## 乗るデプロイ経路

main へのマージでプラグインの配布（`marketplace.json`）と GitHub Pages の再ビルド（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 周の大きさ（同じことを述べている箇所の数）

- 候補の種類・指す行・比べる版・終了コード: `references/design-system.md`（原本）・`check-design-diff.py` の docstring と定数・`README.md`・`CLAUDE.md` の 4 箇所（README と CLAUDE.md は指すだけ）。
- 分けない理由: 新しい口 1 つで、原本は 1 箇所。写しのずれ（定数）はテストが突き合わせる。

## 受入基準（不変条件 × 破りうる経路）

入口: `check-design-diff.py`（CLI。新規）。読むもの: 正本の `settings.csv`・`screen-items.csv`・Q&A 表（共有と内部。版を重ねた全体）・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md` の clone の行・clone の 2 つのタグの時点の `profile.csv` と層 `部品`・`パターン`・`規則` の表。
ほかの入口（`check-screens.py`・`write-screens.py`・`build-mock.py`・`mkdocs-pages.py`・`survey-input-contract.py`）は周が触らない。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| A1 | **消えた部品**（Issue の受入基準 1）——一時の git リポジトリに 2 つのタグを作り、部品を 1 つ消した版を新しい版にすると、それを使う項目が `消えた` の候補として名指しされ、1 で終わる。**陽性対照**: 部品を消さない版では候補が出ず 0 | `check-design-diff.py` | 古い版の層で項目の値を行に引き、新しい版の層と ID で比べる | 試料（消した版で項目を名指して 1・消さない版で 0） |
| A2 | **変わった部品・リンクの切れた部品**——項目が指す部品の行のどれかの列が変われば `変わった`（変わった列を名指す）、新しい版でリンクが切れれば `リンクが切れた`。値が新しい版の `ID` か `名前` のどれにも当たらなければ詳しくに書く（H4）。指していない部品の変化・足した部品は出さない | 同上 | `diff` と同じ比べ方（列ごと）と、新しい版の `check_links` | 試料ごと（名前だけ変えた・項目の種類を変えた・リンクを切った・指していない部品を変えた・足した） |
| A3 | **変わった既定の答え**（Issue のやること 2）——Q&A 表の `質問` にパターンの ID を持つ行（既定の答えから起票した行）を、そのパターンが変わった・消えた・リンクが切れたとき、表と番号で名指しする。規則の ID を持つ行も同じ（H3）。`質問` に ID が無い行・指していない ID は出さない。ID は語の区切りで見る（`PAT-001` は `PAT-0010` に当たらない） | 同上 | 古い版の層の ID を `質問` で探す | 試料（共有と内部の Q&A・パターンと規則・語の区切り） |
| A4 | **番号を振らない・読むだけ**（Issue の受入基準 2）——出力に正本に無い Q&A の番号を出さない。実行の前後で clone（作業ツリー・HEAD・参照）と正本と走らせた場所と読み込んだプラグインの写しのバイトが変わらない（`__pycache__` も書かない） | 同上 | ファイルを書かない。clone はタグの時点を読むだけ | 全部の試料で前後のスナップショットが同じ・番号の照合 |
| A5 | **比べる版**（H2）——`--new` があればそれ、無ければ索引の `profile.csv` を持つ `release-v<n>` のうち n が最大のもの（索引を持たないタグ・形の違うタグは数えない）。`--old` があれば古い版をそれにする。2 つが同じなら比べずに 0 | 同上 | タグを並べて選ぶ | 試料（最大の n・索引の無い大きいタグ・`release-v10` と `release-v9` の数での並び・同じなら 0・`--old`） |
| A6 | **止まり方**——設定が無い（名指していない）なら clone を探さずに 0。設定の形の違反・古い版の語彙に無い項目の値は 1。clone・タグが無い・古い版に部品の層が無い・層の形（後ろの列・形式の版）が違うなら 4。引数の誤りは 2 | 同上 | `check-screens.py` の読み方（`named_setting`・`external_module`・spec-loop の見つけ方）を読み込む | 試料ごと |
| A7 | 本体の定数（種類・層と後ろの列・形式の版・候補の印）が `references/design-system.md` の「版を上げたとき」と一致し、層の後ろの列が `check-screens.py` の定数と design-system の `build-outputs.py` の `LAYERS` と一致する。読み込むのは `check-screens.py` と spec-loop のスクリプトだけ（design-system のスクリプトを読み込まない） | 原本だけ・本体だけを変える | テストが突き合わせる | 照合と、原本を崩すと不一致になる陽性対照。design-system の罠の印が書かれないこと |
| A8 | 登録と版——screen-spec の版が 3 種類で揃って上がる・新しいテストが `check-all.py` と CI に登録される・既存の歯止めが緑 | 版の据え置き・登録漏れ | `check-plugin-versions.py`・`check-version-bump.py`・`test-check-all.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: A1〜A8 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: なし。

**生成物の該当判定**: 生成物なし——図の書き出し・`skill-metrics.py` の生成ブロックに触れない（`SKILL.md` は版の 2 行だけ。`skill-metrics.py --check` で確かめる）。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## プロパティテスト

プロパティテスト: なし（往復・冪等性・等価性・数値の境界の不変条件が無い。A5 の n の並びは `release-v9`・`release-v10` の試料で境界を見る——入力の空間は「索引を持つタグの集合」で、例で偏る範囲が無い）

## 差分テスト

差分テスト: なし（受入基準に「振る舞いを変えない」が無い——既存の入口のコードを変えず、新しいスクリプトを足すだけ）

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）
- 割り目（手順 6）: （該当時に書く）
- 実装のコミット: `8ea8672b8ad40d1e1fe7a0d101f0776bc9cf152f`。関門の前の `check-all.py`（順番待ち越し）: 118 本・失敗 1（`check-plan-counts.py`——件数の行が無かった。行を足して単独で 0 を確かめた）。`test-check-design-diff.py` は試料 43 件・変異 23/23。
- 1 パス目の起点（1 パス目の関門に渡した時点の HEAD）: `8ea8672b8ad40d1e1fe7a0d101f0776bc9cf152f`
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1608-verifier-1-20261130T151030Z.md`（起こした時点で書いた。結果は下に）
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1608-code-review-1-20261130T151030Z.md`（同上）。文面は `prompts/review-handoff.md` を埋めた全文を scratchpad の `handoff-1608-cr1.md`（151 行）に置いて読ませた。
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet。呼び出しの結果は「報告を届けずに終わった」の形で、報告のファイルに終わりの印つきの報告があった）: 反証 0 件（観察 3——V1-1〜V1-3）。テンプレートの行数 260 を報告（`wc -l` と一致）。
- /code-review 1 パス目（high。スキルが分岐した背景の実行）: 指摘 6 件（CR1-1〜CR1-6）。渡した文面の行数 151 を報告（一致）。
- 1 パス目の指摘対応: CR1-1 を直した（`d9876be0`）。`check-all.py`（順番待ち越し）緑——35/118 本を回し、ほかは CACHED・失敗 0。
- 割り目（手順 6）: 割らない（cruise の周）。残っているもの: Verifier 2 パス目と /code-review 2 パス目の両方。
- Verifier 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1608-verifier-2-20261130T153348Z.md`（HEAD `d9876be0` で起こした）
- /code-review 2 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1608-code-review-2-20261130T153348Z.md`（同上。文面は `handoff-1608-cr2.md`）
- Verifier 2 パス目（`dev-loop:dev-loop-verifier`・sonnet）: 反証 0 件（試料の強さの指摘 4——V2-1〜V2-4。独自の変異 16 本、うち素通り 4 本に陽性対照つき）。テンプレートの行数 260 を報告。
- /code-review 2 パス目（high）: 指摘 4 件（CR2-1〜CR2-4）。渡した文面の行数 170 を報告（一致）。
- 2 パス目の指摘対応の起点（狭いパスの起点）: `d9876be042cfffd91c209d13bec64a6aca476710`。終点: `483c1b8a870d9d250f2542fbbf568c829fafef7c`（CR2-1 の直し）。`check-all.py`（順番待ち越し）緑——29/118 本を回し、ほかは CACHED・失敗 0。
- 狭いパス（Verifier・sonnet）: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1608-narrow-1-20261130T161246Z.md`
- 狭いパス（`dev-loop:dev-loop-verifier`・sonnet）: 反証 0 件（試料の穴 2——NP-1・NP-2。独自の変異 6 本、素通り 2 本に陽性対照つき）。CR1-1 と CR2-1 の両方を守り、起点と終点を設定 11 種に当てて差は意図した profile の 2 種だけ。テンプレートの行数 260 を報告。

```dev-loop-gates
周の base: 5ad2bcc9515e159df6c0cd5d1018ef2452121dd5
関門: Verifier 1 8ea8672b8ad40d1e1fe7a0d101f0776bc9cf152f 反証=0
関門: /code-review 1 8ea8672b8ad40d1e1fe7a0d101f0776bc9cf152f 指摘=6
関門: Verifier 2 d9876be042cfffd91c209d13bec64a6aca476710 反証=0
関門: /code-review 2 d9876be042cfffd91c209d13bec64a6aca476710 指摘=4
関門: 狭いパス d9876be042cfffd91c209d13bec64a6aca476710 483c1b8a870d9d250f2542fbbf568c829fafef7c 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

### 1 パス目の採否の表（直す線: 既定）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| CR1-1 | /code-review 1（important） | `settings.csv` の見出し行が決まりと違うと、デザインシステムを名指していても「名指していない」で 0 になる（`named_setting` は見出しの違反を `read_profile` が出す前提で None を返す） | 示せる——試料 `bad-settings-header`（見出し `項目,値,メモ`・新しい版で CMP-002 を消す）を直す前の本体に当てて exit=0「名指していない——比べるものが無い」（著者が走らせた） | A6（設定の形の違反は 1） | 直す |
| CR1-2 | /code-review 1（important） | 新しい版で、指した行の無い任意の層（規則・パターン）の形式の版だけが範囲の外でも 4 になり、しかも部品の候補の行を出した後に止まる | 示せる（レビューの probe。著者は走らせていない） | 無し——A6 は「層の形（後ろの列・形式の版）が違うなら 4」で、4 で止まる振る舞いはそのとおり。候補の行の出る順は受入基準に無い | 残課題 |
| CR1-3 | /code-review 1（nit） | `screen-items.csv` の見出しに `部品` が無いと、項目は 1 つも指したと読まれず候補 0 件・0 で終わる（`check-screens.py` なら見出しの違反） | 示せる（レビューの probe） | 無し——A6 の違反の一覧に見出し行の照合は無い。`部品` の列の無い表を照らすのは `check-screens.py`（タグを上げた後の検査） | 残課題 |
| CR1-4 | /code-review 1（nit） | 変異「形の違うタグも数える」は振る舞いではなくクラッシュ（`int('')`）で殺されている。`release-v[0-9]+` に緩める変異（`release-v011`）は生き残る | 示せる（レビューの probe） | 無し——本体は `release-v011` を数えない（`check-screens.py` の `RELEASE_TAG`）。試料の強さの指摘 | 残課題 |
| CR1-5 | /code-review 1（nit） | 古い版の部品の層に同じ `名前` の行が 2 つあると、名前の値は最初の行に引かれる | 示せない（合成の書き方。design-system の決まりは `名前` を部品どうしで重ねない） | 無し | 残課題 |
| CR1-6 | /code-review 1（nit） | screen-spec の `description`（JSON 2 箇所）に新しい口が載っていない | 示せる（読む） | 無し——計画の `触らない:` で決めた（説明文は能力の一覧を書き足さない） | 残課題 |
| V1-1 | Verifier 1（観察） | 消えた部品の名前を別の ID が引き継いだ形（H4）の専用の試料が無い | 示せない | 無し | 残課題 |
| V1-2 | Verifier 1（観察） | 内部の Q&A の番号（`D-`）を標準出力に出す | 示せない（端末の出力で、共有の層の生成物ではない） | 無し | 残課題 |
| V1-3 | Verifier 1（観察） | 名前が複数行で重なる場合は最初の行に引く（CR1-5 と同じ） | 示せない | 無し | 残課題 |

1 パス目の反証: Verifier 1 は 0 件（観察 3）、/code-review 1 は 6 件。直す: CR1-1 の 1 件（`read_profile` を先に当て、見出し行と profile の行の違反を 1 にする。試料 `bad-settings-header` と変異「設定の見出し行を見ない」を足した）。

### 2 パス目の採否の表（直す線: 既定）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| CR2-1 | /code-review 2（important） | CR1-1 の直し（`d9876be0`）が `read_profile` の違反を全部止めるので、見出し行と関係の無い profile の行の違反（未知の profile・行が 2 つ）で、デザインシステムを名指していない案件が 1 になり、名指した案件は比べずに止まる——1 パス目の直しが持ち込んだ後退 | 示せる——試料 `profile-violation-not-named`（profile `foo`・名指さない）を `d9876be0` に当てて exit=1「profile: 'foo' は…」、`profile-violation-named`（profile の行が 2 つ・CMP-002 を消す）で exit=1 の違反だけで候補が出ない（著者が走らせた） | A6（名指していないなら 0）・A1（消えた部品を名指す） | 直す |
| CR2-2 | /code-review 2（nit） | 新しい「守ること」（見出し行・profile の行）の試料が見出し行で名指した形だけで、早期 return を狭める変異が殺されない | 示せる（レビューの probe） | 無し（試料の強さ）——CR2-1 の直しで profile の行の 2 試料と `bad-settings-header` の「出力に無い」`→` を足した | 残課題（CR2-1 の直しの試料で覆った分を除く） |
| CR2-3 | /code-review 2（nit） | docstring は `diff_layers` を読み込むと書くが、本体は呼ばず列ごとの比べ方を `compare()` に写している | 示せる（`grep -n diff_layers` が docstring だけ） | 無し——A7 の突き合わせの対象（種類・層・後ろの列・形式の版・候補の印）ではない | 残課題 |
| CR2-4 | /code-review 2（nit） | 1 つの行が `変わった` と `リンクが切れた` の両方に当たると候補の行が 2 行出て、件数が起票の対象の数ではなく種類の行の数になる | 示せる（試料 `broken-link` の形） | 無し——A2 は種類ごとに名指すことまで | 残課題 |
| V2-1 | Verifier 2（試料の強さ） | 2 列以上が同時に変わる部品の試料が無い（`changed[:1]` の変異が素通り） | 示せる（Verifier の追加試料） | 無し（本体は正しい） | 残課題 |
| V2-2 | Verifier 2（試料の強さ） | 新しい版に在る名前の項目に「ID・名前に無い」を出さないことを見ていない（語彙から名前を外す変異が素通り） | 示せる（同上） | 無し（本体は正しい） | 残課題 |
| V2-3 | Verifier 2（試料の強さ） | Q&A の `質問` 以外の列にだけある ID を拾わないことを見ていない | 示せる（同上） | 無し（本体は正しい） | 残課題 |
| V2-4 | Verifier 2（試料の強さ） | 空の `部品` セルを照合しないことを見ていない | 示せる（同上） | 無し（本体は正しい） | 残課題 |

2 パス目の反証: Verifier 2 は 0 件（試料の強さの指摘 4）、/code-review 2 は 4 件。直す: CR2-1 の 1 件（設定は見出し行だけを照らし、profile の行は見ない。試料 `profile-violation-not-named`・`profile-violation-named` と変異「設定の profile の行も見る」を足し、変異「設定の見出し行を見ない」を新しい形に合わせた）。

### 狭いパスの指摘（採否は人間が決める）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| NP-1 | 見出しの照らしの `not rows or` を外す変異が素通りする——空の `settings.csv` を当てる試料が無い（変異では exit 2 の「想定外の例外」になり、判定していない側に倒れる） | 示せる（Verifier の陽性対照。本体は exit 1） | 無し（本体は正しい。試料の穴） | 人間が決める（振り分け: 記録だけ） |
| NP-2 | 見出しの `.strip()` を外す変異が素通りする——空白つきの見出しの試料が無い | 示せる（同上） | 無し（本体は正しい。試料の穴） | 人間が決める（振り分け: 記録だけ） |

### 振り分け（`references/found-lines.md`。周の途中の課題 = 外に出す）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| CR1-2 新しい版の指していない任意の層の形式の版で 4・候補の行を出した後に止まる | #1608 /code-review 1 パス目 | 示せる（合成の索引） | 記録だけ（終了コードは決まりどおり 4。新しいリリースの層の形式の版だけが範囲の外の索引は、design-system の生成器が作らない——まれな形） |
| CR1-3 `screen-items.csv` の見出しに `部品` が無いと候補 0 件 | #1608 /code-review 1 パス目 | 示せる（合成の表） | 記録だけ（その表は `check-screens.py` が見出しの違反で止める——まれな形） |
| CR1-4 「形の違うタグ」の変異がクラッシュで殺される | #1608 /code-review 1 パス目 | 示せる（変異） | 記録だけ（試料の穴） |
| CR1-5 同じ `名前` が 2 行 | #1608 /code-review 1 パス目 | 示せない | 記録だけ（design-system の決まりで作られない形） |
| CR1-6 `description` に新しい口が無い | #1608 /code-review 1 パス目 | 示せる（読む） | 記録だけ（文言。計画で決めた） |
| V1-1 H4 の名前の引き継ぎの試料が無い | #1608 Verifier 1 パス目 | 示せない | 記録だけ（試料の穴。/code-review 2 が probe で H4 どおりと確かめた） |
| V1-2 内部の番号を標準出力に出す | #1608 Verifier 1 パス目 | 示せない | 記録だけ（端末の出力） |
| V1-3 名前の重なり（CR1-5 と同じ） | #1608 Verifier 1 パス目 | 示せない | 記録だけ |
| CR2-2 profile と見出しの試料が名指した形だけ | #1608 /code-review 2 パス目 | 示せる | 記録だけ（試料の穴。CR2-1 の直しで 2 試料を足した） |
| CR2-3 docstring の `diff_layers` | #1608 /code-review 2 パス目 | 示せる（grep） | 記録だけ（文言） |
| CR2-4 件数が種類の行の数 | #1608 /code-review 2 パス目 | 示せる | 記録だけ（文言——各行の種類は正しい） |
| V2-1〜V2-4 試料の強さ（2 列・名前の注記・`質問` 以外の列・空のセル） | #1608 Verifier 2 パス目 | 示せる（変異） | 記録だけ（試料の穴。本体は正しい） |
| NP-1・NP-2 試料の穴 | #1608 狭いパス | 示せる（変異） | 記録だけ（試料の穴。本体は正しい） |

直す: 0 件（マージ前の判断に回る行は無い）。

- H1〜H6（上の表）は推奨で決めた。決めた値は受入基準を足さない（受入基準は上の表のまま）。
- 規則を「指す」のは Q&A の `質問` に規則の ID を書いた行だけ（H3）。項目の部品を `対象` に持つ規則の変化は出さない——決着: 採らなかった（`全体` で全部の規則が候補になる）。
- 手元の clone を取り直さない（`git fetch --tags` しない）——新しい版は手元の clone のタグでしか分からない（platform-spec と同じ）。
- 候補の起票先の表（共有か内部か）を決めない——候補は指した行を名指すだけで、起票は利用者と spec-loop の手順が決める。

## 手順 8 の記録

- 切り分けの層: 戻す学びは無い（関門の指摘は全部この周の範囲の中の試料の穴と文言）。焼き戻す学びなし。
- 効いた行: R-02
- 効いた行: R-04
- 効いた行: V-05
- 効いた行: V-06

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H6 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
