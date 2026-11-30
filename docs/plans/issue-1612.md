# Issue #1612: 外部の UI プロファイルが実装するデザインシステムを名指し、部品と実装の対応を持つ

cruise（親 #1632）の子の周。**利用者が不在の周**——線の出所: `/dev-loop:cruise 1632 --absent` の起動・2026-11-29T03:30:40Z の利用者の確認（台帳の確かめた線。台帳は親だけが書く）。

| 線 | 値 |
| --- | --- |
| 直す線 | 既定（出所: cruise の確かめた線） |
| 仕様の穴 | 推奨で決めて起票（確認の Issue は親が立てる） |
| マージ | 関門を通ればマージ（配布の確認あり。マージは親がする） |
| 周の途中の課題 | 外に出す |
| マージ前の判断 | 推奨で決めて起票（後退・未達を含む） |
| 実機確認 | 線なし（止まる） |

版の上げ方: **screen-spec を minor（0.14.0 → 0.15.0。0.x なので能力の追加を minor）**、**design-system を patch（0.7.1 → 0.7.2。原本の「#1612 で決める」を決めた先に向け直すだけ）**。
マージの直前に main を取り込んだら、main の先端の版から同じ上げ方で 1 つ上げ直す。

## 周の在り処

- ブランチ: `issue/1612-ui-profile-design-system`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1612`
- 切った元の参照: `origin/main`（`refs/remotes/origin/HEAD`）
- 起点コミット・周の base: `ad497946adb137d5c3d3d51b579c15d788b46761`

## 前の周から引き継ぐ前提

- #1606（PR #1708）: 案件は `settings.csv` の `デザインシステム,<持ち主>/<リポジトリ> <名前> <タグ>` で名指し、`screen-items.csv` の最後の列 `部品` を索引の層 `部品` の `ID` か `名前` で照らす。原本は `plugins/screen-spec/references/design-system.md`。
  確認の Issue #1709〜#1717 は利用者が推奨のまま承認して閉じた（名指す行の形・部品の値は ID か名前・列は最後・add/モック/MkDocs は読まずに受ける・design-system の口は書き換えない）。
- spec-loop は design-system にも screen-spec にも依存しない。screen-spec は design-system のスクリプトを読み込まない（読むのは spec-loop の `external-profile.py`）。
- design-system の索引の層 `パターン`（`patterns.csv`。後ろの列 `screen-spec の項目`）は「誰が決めるか」の利用者が決める部分だけに答える（design-system の `references/tree.md` の「パターン」・`references/outputs.md` の「索引」）。
- 確認の Issue #1720 は開いている（閉じない・閉じるキーワードで指さない）。フォローアップ #1721 にはこの周で触らない。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 推奨 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | UI プロファイルがデザインシステムを名指す形 | (a) `profile.csv` に新しい層 `デザインシステム`（1 行）を足す (b) 画面の層に行の種類を足す (c) `profile.csv` の `重ねる先` に詰める | **(a)** | 層は任意に置け（無ければ名指さない＝任意）、画面の層の形（形式の版 1 の列と種類）を変えない。`重ねる先` は意味が違う |
| H2 | 範囲の書き方 | (a) 層の列 `リポジトリ`・`名前`・`下限`・`上限`——`release-v<n>` の n で下限を含み上限を含まない。上限は空でよい（上限なし） (b) タグの列挙 (c) タグ 1 つ | **(a)** | Issue の「タグか版の範囲」。デザインシステムのタグは `release-v<n>`（design-system の `outputs.md` の「使う側が読む時点」）で、形式の版の範囲と同じ半開区間の書き方に揃う |
| H3 | 部品と実装の対応の形 | (a) 新しい層 `部品の対応`（`ID,要約,リンク,部品,パッケージ,名前`。1 行 = 部品 1 つと実装 1 つの組。粒度の違いは行を重ねて書く） (b) 画面の層の行 (c) 1 行に複数を `、` で詰める | **(a)** | 組の表なら 1 対多・多対 1 をどちらも行の重ねで書け、セルを割らない |
| H4 | 対応の `部品` の値 | (a) 部品の `ID` か `名前` (b) `ID` だけ | **(a)** | #1606 の項目の `部品` と同じ（確認の Issue #1710 系で承認済みの形に揃える） |
| H5 | 組み合わせを確かめる時と、名指さないとき | (a) 案件がデザインシステムを名指し、かつ外部の profile がそれを名指すときだけ確かめ、どちらかが名指さなければ新しい層を読まない (b) 外部の profile の層を常に確かめる | **(a)** | 受入基準 2（どちらかが名指さなければ今までと同じ） |
| H6 | 案件のタグが `release-v<n>` の形でないのに外部の profile が範囲を持つ | (a) 範囲と照らせないので 4 (b) 警告で通す | **(a)** | 範囲の外を通すと受入基準 1 の「範囲の外なら 4」が抜ける。範囲を持たない組み合わせ（外部の profile が名指さない）では今までどおり警告だけ |
| H7 | `部品の対応` の層があるのに `デザインシステム` の層が無い（案件は名指す） | (a) 4 (b) 対応を読まない | **(a)** | 何の部品かを決められない対応を黙って捨てない |
| H8 | 「誰が決めるか」の既定の出どころ | (a) 組み合わせが合うとき、デザインシステムの層 `パターン` の `screen-spec の項目` を利用者が決める部分の既定の答え（共有の候補）にし、外部の profile の同じ項目の利用者の部分の答えは出さずに警告で名指す。開発者の部分は外部の profile のまま (b) 両方出す (c) 外部の profile を優先 | **(a)** | Issue の「利用者が決める部分はデザインシステムから、開発者が決める部分は UI プロファイルから」。両方出すと同じ部分に 2 つの推奨が並ぶ |
| H9 | デザインシステムのパターンの答えを出す範囲 | (a) H5 の組み合わせのときだけ (b) 案件がデザインシステムを名指せば常に | **(a)** | 受入基準 2（外部の profile が名指さなければ今までと同じ）。(b) は #1606 の案件の出力を変える |
| H10 | パターンの `screen-spec の項目` が「誰が決めるか」に無い・利用者が決めない項目・ID などに改行や Q&A の番号の形 | (a) 4（外部の profile の `答え` の行と同じ止め方） (b) 警告 | **(a)** | 同じ候補の行を割る・振っていない番号を出す危険は同じ。外部の profile の答えの決まりと揃える |
| H11 | 同じ項目に答えるパターンが 2 つ | (a) どちらも候補に出す (b) 4 | **(a)** | パターンは推奨で、1 つの項目に場面の違うパターンが並びうる（例: 確認ダイアログと入力ダイアログ）。決めるのは起票の後の利用者 |
| H12 | `init` が組み合わせを確かめるか | (a) 確かめない（検査だけが見る） (b) 確かめる | **(a)** | `init` は案件の値を書く口で、組み合わせが合わなければ最初の検査が 4 で知らせる。書く前の確かめを足すと `init` の止め方が増える。範囲の外 |
| H13 | `デザインシステム` の層の行の数・同じ対応が 2 行 | (a) どちらも 4（1 行ちょうど・同じ `部品`・`パッケージ`・`名前` の組は 1 行） (b) 通す | **(a)** | 名指しが 2 つあると照らす相手が決まらない。同じ組の重複は書き誤り |

## 変更範囲

触る:

- `plugins/screen-spec/scripts/check-screens.py` — 組み合わせの確かめ・対応の照合・既定の答えの出どころ
- `plugins/screen-spec/references/` — `design-system.md`・`profiles.md`（原本）、必要なら `tables.md`
- `plugins/screen-spec/skills/` — 版の 2 行だけ
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版
- `plugins/design-system/references/` — `tree.md`・`handoff.md`・`outputs.md` の「#1612 で決める」を決めた先に向け直す
- `plugins/design-system/skills/` — 版の 2 行だけ
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `plugins/design-system/scripts/check-design-system.py` — docstring の「#1612」の言及を向け直すだけ（あれば。コードは変えない）
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-check-screens.py` — 回帰テスト
- `CLAUDE.md` — `check-screens.py` の説明に #1612 を足す（あれば）
- `docs/plans/issue-1612.md` — この計画

触らない: `plugins/spec-loop/`（依存の向き）・`plugins/design-system/scripts/` のコード・`plugins/screen-spec/scripts/write-screens.py`・`build-mock.py`・`mkdocs-pages.py`・`survey-input-contract.py`（H12。読み込む関数の口は変えない）・`plugins/platform-spec/`・`plugins/dev-loop/`・公開ページ（`docs/` の plans 以外）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: あり（受入基準 2「どちらかが名指さなければ今までと同じ」——A2。下の「差分テスト」）
プロパティテスト: あり（範囲の判定は数値の境界——A1。下の「プロパティテスト」）

## 乗るデプロイ経路

main へのマージでプラグインの配布（`marketplace.json`）と GitHub Pages の再ビルド（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 周の大きさ（同じことを述べている箇所の数）

- UI プロファイルの層の形（層の名前・後ろの列・形式の版・範囲の書き方）: `references/design-system.md`（原本）・`references/profiles.md`（外部の profile の節から指す）・`check-screens.py` の定数 の 3 箇所。
- 既定の答えの出どころ: `references/profiles.md` の「既定の答え」・`references/design-system.md`・`check-screens.py` の docstring と実装・design-system の `tree.md` の「パターン」（作る側の原本は答える範囲だけを書く） の 4 箇所。
- 「#1612 で決める」の指し先: design-system の `tree.md`・`handoff.md`・`outputs.md`・`check-design-system.py` の docstring の 4 箇所。
- 分けない理由: Issue の受入基準 1〜4 がどれも組み合わせの確かめ（同じ読み出し）に乗り、既定の答えの出どころはその組み合わせが合ったときだけ効く（H9）。写しのずれはテストが突き合わせる。

## 受入基準（不変条件 × 破りうる経路）

入口: `check-screens.py`（CLI）・`write-screens.py`（`init`・`add`・`hint`・`mkdocs`。`check-screens.py` を読み込む）・`build-mock.py`（CLI と MkDocs のフック）・`survey-input-contract.py`（読み込む）。
読むもの: 正本の `settings.csv`・3 つの表・Q&A 表・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md` の clone の行・UI プロファイルとデザインシステムの clone のタグの時点の `profile.csv` と層の表。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| A1 | **組み合わせ**（受入基準 1）——一時の git リポジトリのデザインシステム（`release-v<n>` のタグ）と UI プロファイル（タグつき。層 `デザインシステム` が同じリポジトリ・名前と範囲を名指す）で、案件の名指すタグが範囲の中なら検査は 0、範囲の外（下限より下・上限と同じか上）・リポジトリが違う・名前が違うなら検査の前に 4。案件のタグが `release-v<n>` の形でなければ 4（H6）。上限が空なら上限なし。**範囲の判定はプロパティテストで当てる**: 表の各行について、ライブラリがあれば、プロパティテストが、性質を破る変異で反例を出して落ちる（Verifier が示す）／無ければ、代替の例のテスト（標準ライブラリの `random` で生成した値。seed を出力に出す）が、同じ変異で落ちる | 検査（`check-screens.py`） | 名指しを読み、案件の行と照らす | 合う組み合わせで 0・範囲の外で 4（陽性対照: 同じ試料でタグを範囲の中にすると 0）。リポジトリ・名前の違いで 4。下の「プロパティテスト」 |
| A2 | **どちらかが名指さなければ今までと同じ**（受入基準 2）——案件が `デザインシステム` を名指さない・外部の profile を名指さない・外部の profile に層 `デザインシステム` も `部品の対応` も無いとき、出力と終了コードは周の base と同じ。旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 検査・`init`・`add`・モック | 名指しが揃わなければ新しい層を読まない（H5・H9） | 既存の試料の期待値を変えずに通る。差分テスト（下の「差分テスト」） |
| A3 | **対応の照合**（受入基準 3）——層 `部品の対応` の行の `部品` が、案件の名指したタグの部品の層の `ID` か `名前` のどれでもなければ、検査の前に 4。`ID` でも `名前` でも通る。1 つの部品に 2 つの実装・2 つの部品に 1 つの実装（行の重ね）を書ける。`部品`・`パッケージ`・`名前` の空・同じ組が 2 行・後ろの列が `部品,パッケージ,名前` でない・`デザインシステム` の層が無い（H7）は 4 | 検査 | 対応の層を読み、部品の層の語彙と照らす | 無い部品の ID で 4（陽性対照: 同じ試料で在る ID・名前に直すと 0）。1 対 2・2 対 1 で 0。形ごとの 4 |
| A4 | **既定の答えの出どころ**（Issue のやること 5）——組み合わせが合うとき、デザインシステムの層 `パターン` の行の `screen-spec の項目` を、その項目の利用者が決める部分の共有の起票の候補（推奨: パターンの ID・要約・リンク）に出す。外部の profile の同じ項目の利用者の部分の答えは出さず、警告で両方の ID を名指す。開発者の部分の答えは外部の profile のまま。共有の Q&A 表の `質問` にパターンの ID があれば出さない。項目が「誰が決めるか」に無い・利用者が決めない・改行や制御文字や Q&A の番号の形があれば 4（H10）。層 `パターン` が無ければ答えなし。候補は終了コードを変えない | 検査 | 組み合わせが合ったときだけ読む（H9） | 候補が出ること・外部の profile の利用者の部分が消え開発者の部分が残ること（陽性対照: パターンの無い試料では外部の profile の利用者の部分が出る）・`質問` に ID で消える・形ごとの 4 |
| A5 | **読むだけ**（受入基準 4）——検査は clone と正本を変えない（ファイルを書かない・`__pycache__` を書かない・clone の参照・HEAD・作業ツリーが同じ） | 検査 | 読むのは `external-profile.py` のタグの時点の読み出しだけ | 新しい試料で実行の前後の clone と正本のスナップショットが同じ |
| A6 | 読み込みの向き——screen-spec は design-system のスクリプトを読み込まない。spec-loop は screen-spec・design-system に依存しないまま（`plugins/spec-loop/` を触らない） | 検査 | spec-loop の `external-profile.py` だけで読む | 既存の罠のテスト（design-system のスクリプトを読み込まない）が通る。`git diff <base> -- plugins/spec-loop` が空 |
| A7 | 本体の定数が `references/design-system.md` の UI プロファイルの層の表（層の名前・後ろの列・形式の版）と一致する。パターンの層の後ろの列が design-system の `build-outputs.py` の `LAYERS` の `パターン` の行と一致する | 原本だけ・本体だけを変える | テストが突き合わせる | 照合と、原本を崩すと不一致になる陽性対照 |
| A8 | 登録と版——screen-spec・design-system の版が 3 種類で揃って上がる・既存の歯止めが緑 | 版の据え置き | `check-plugin-versions.py`・`check-version-bump.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: A1〜A8 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: なし。

**生成物の該当判定**: 生成物なし——図の書き出し・`skill-metrics.py` の生成ブロックに触れない（`SKILL.md` は版の 2 行だけで、節の構造を変えない。`skill-metrics.py --check` で確かめる）。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## プロパティテスト

プロパティテスト: あり

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| A1 | 数値の境界 | 任意の n・下限 lo・上限 hi（空を含む）について、`release-v<n>` が範囲に入る ⇔ lo ≤ n かつ（hi が空 か n < hi）。期待は実装の外で直接の比較で作る | `test_range_property_A1` | 無い | 標準ライブラリの `random`・seed を出力に出す・境界（n = lo、n = hi − 1、n = hi、lo − 1）を含む・小さい値（lo 1〜6・hi は空か lo + 1〜10・n 1〜12）は seed に依らず全部（P1-1 の直し） |

ライブラリ: 無い（Python の Hypothesis がこのリポジトリの依存の定義にも lockfile にも無い——`pyproject.toml` に無く、歯止めは標準ライブラリだけの決まり）／代替: 例のテスト（`test_range_property_A1`。標準ライブラリの `random` で生成した値）／理由: 不在の周で依存を足さない（`references/property-tests.md`）

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | `ad497946adb137d5c3d3d51b579c15d788b46761`（周の base。`git archive` でリポジトリの外に取り出して動かす） |
| 新 | `76cef8bd`（実装のコミット。そこから今までの差は計画ファイルと `scripts/test-check-screens.py`（1 パス目の P1-1 の直し。テストのファイルだけで、比べる `check-screens.py` 本体と `plugins/` は差 0——2 パス目の Verifier が `git diff 76cef8bd HEAD -- plugins .claude-plugin CLAUDE.md` が空と確かめた）だけ） |
| 入力の出どころ | サンプル——**周の base の** `scripts/test-check-screens.py` の試料 `CASES` の全部 256 件（base の木から読み込む。どれも層 `デザインシステム`・`部品の対応` を持たない）。base の `run_one` で、旧（base の木の `plugins/screen-spec` の写し）と新（`76cef8bd` の木の写し）の `check-screens.py` を同じ試料・同じ spec-loop（base の木の写し。周は spec-loop を触らない）で走らせ、終了コードと出力（標準出力＋標準エラー＋base の試験台が足す「書いた」「番号を作った」の印）を比べた。`write-screens.py`・`build-mock.py` は周が触らず、その回帰テスト（`test-write-screens.py`・`test-build-mock.py`）も base から変えていない——base の期待値のまま新の `check-screens.py` を読み込んで `check-all.py` で緑（下の関門の前の歯止め） |
| 正規化した項目 | 側ごとの作業場所の根の絶対パス（`<作業場所>/old`・`<作業場所>/new`）を `<ROOT>` に置き換えただけ——試料を同じ形で別の場所に置いたことによる違いで、出力の中身ではない |
| 結果 | 比べた 256 件・差分 0 件・一覧に無い差分 0 件。**判別する範囲**: 入力のどれも層 `デザインシステム`・`部品の対応` を持たないので、A2 のうち「層が無い」分岐と、名指しの揃わない既存の試料の出力が変わらないことを判別する。片方だけ名指して層がある分岐と `header_accepts`（この周は変えていない）には届かない——前者は試料 `pair-ext-only`・`pair-ds-only` と変異が見る（採否の表の P1-2・P1-3）。**陽性対照**: 新の写しの `reached = walk(entries)` を `reached = set(screens)` にした変異で、同じ差分テストが 11 件の差分を出して 1 で終わった |
| 回した場所 | リポジトリの外（scratchpad の `difftest/`。`git archive ad497946`・`git archive 76cef8bd` で取り出した木。本体は scratchpad の `difftest/difftest.py`——残さない） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）
- 割り目（手順 6）: （該当時に書く）
- 再開（2026-11-30T08:00Z、cruise の子の新しい起動）: 実装は `76cef8bd` で済んでいた（未コミットなし）。差分テストを回して記録した（上の「差分テスト」）。
- 1 パス目の起点（1 パス目の関門に渡した時点の HEAD）: `bfb8cb550c3358ad6dbe485e2397f7ac803b8f6d`
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1612-verifier-1-20261130T081151Z.md`（起こした時点で書いた。結果は下に）
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1612-code-review-1-20261130T081151Z.md`（同上）
- Verifier 1 パス目（`dev-loop:dev-loop-verifier`・sonnet）: 反証 0 件（弱い点 3）。差し込み 10・11 の一部が未実施だったので同じ差し込みで 1 回当て直した（報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1612-redo-1-20261130T090000Z.md`。パスに数えない補い）: 反証 2 件（P1-1・P1-2）。
- /code-review 1 パス目（high）: 指摘 4 件（P1-3〜P1-6）。
- 1 パス目の指摘対応: P1-1 を直した（`test_range_property_A1` に小さい値の全部を足し、`RANGE_MUTATIONS` に「小さい上限を見ない」を足した。直す前は seed 1〜50 のうち 16 で捕まえ、直した後は 50/50——scratchpad の `pc1612/pc.py`）。`check-all.py` 緑（24 本を回し 92 本は CACHED・失敗 0。`test-check-screens.py` OK）。
- 割り目（手順 6）: 割らない（cruise の周）。残っているもの: Verifier 2 パス目と /code-review 2 パス目の両方。
- Verifier 2 パス目（HEAD `ae5ceef1` で起こした。成果物は `21234a99` と同じ）: 反証 0 件（記録の古さの nit 1——上の差分テストの記録の「新」の行を直した）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1612-verifier-2-20261130T092135Z.md`
- /code-review 2 パス目（high）: 指摘 5 件（nit。P2-1〜P2-5）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1612-code-review-2-20261130T092135Z.md`（同上）
- 2 パス目で直した行: 0 件（P2-1〜P2-5 は全部残課題）→ 狭いパス: 該当なし。
- PR #1739（先端 `c71c96e5`）の PR 側の CI: 20 件 pass・1 件 skipping（deploy）。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` が 3）。

```dev-loop-gates
周の base: ad497946adb137d5c3d3d51b579c15d788b46761
関門: Verifier 1 bfb8cb550c3358ad6dbe485e2397f7ac803b8f6d 反証=2
関門: /code-review 1 bfb8cb550c3358ad6dbe485e2397f7ac803b8f6d 指摘=4
関門: Verifier 2 ae5ceef1 反証=0
関門: /code-review 2 ae5ceef1 指摘=5
関門: 狭いパス 該当なし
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
| P1-1 | Verifier 1（当て直し） | `test_range_property_A1` の生成が小さい値（上限 ≤ 3）に薄く、「上限 ≤ 3 なら上限を無視」の性質を破る変異が seed 次第で素通りする | 示せる——scratchpad の `pc1612/pc.py`（テストの関数と本体の `in_release_range` を取り出して当てる）で、seed 1〜50 のうち変異を捕まえたのは 16、素通りが 34 | A1（性質を破る変異で代替の例のテストが落ちる） | 直す |
| P1-2 | Verifier 1（当て直し） | 差分テストの入力（base の `CASES`）は `header_accepts` に届かず、その変異が差分 0 で素通りする | 示せる（Verifier の変異 B で差分 0） | 無し——`header_accepts` はこの周が変えていない（`git diff ad497946` に本体の変更なし）。`add`・モックの経路は base から変えていない `test-write-screens.py`・`test-build-mock.py` が新の `check-screens.py` を読み込んで見る | 残課題（差分テストの範囲の限界として記録に書く） |
| P1-3 | /code-review 1（nit）・Verifier 1（弱い点 3） | 差分テストの「差分 0 件」は A2 の分岐のうち「両方名指して層が無い」しか判別しない（片方だけ名指し・層ありの入力が無い。陽性対照は新しい経路と無関係な場所） | 示せない（コードの読み。差分テストの結論そのものは真） | 無し——A2 の「新側に挙動の変更を 1 か所入れると差分テストが検出する」は満たし、片方だけの分岐は試料 `pair-ext-only`・`pair-ds-only` と変異「片方だけでも組み合わせの層を読む」が押さえる | 残課題（差分テストの記録に判別する範囲を書き足す） |
| P1-4 | /code-review 1（important） | design-system の `check-design-system.py` は `screen-spec の項目` に `パス`（開発者だけが決める項目）を許すが、screen-spec はそのパターンで組み合わせた案件の検査を 4 で止める——作る側で気づけない | 示せない（コードの読み。走らせていない） | 無し——A4 の「利用者が決めない項目は 4」（H10）どおりの振る舞い。作る側の口（design-system の検査）はこの周の範囲の外（`触らない: plugins/design-system/scripts/ のコード`） | 残課題（design-system の検査に利用者が決めない項目を違反にする口を足す候補。仕様の穴ではない——design-system の原本 `tree.md` の「パターン」が「利用者が決める部分だけに答える」と決めている） |
| P1-5 | /code-review 1（nit） | 外部の profile の答えの行の ID で既に起票・回答した項目も、組み合わせを入れるとパターンから利用者の部分が改めて起票の候補に出る | 示せない（コードの読み） | 無し——A4 は「`質問` にパターンの ID があれば出さない」まで | 残課題（仕様の穴: 既に答えた項目の扱い。選択肢 (a) 外部の profile の行の ID の起票の跡でもパターンの候補を消す (b) 候補は出し、警告に既に答えた行を添える (c) 今のまま。推奨 (a)——同じ利用者に同じことを 2 度訊かない） |
| P1-6 | /code-review 1（nit） | 新しい 2 つの層（`デザインシステム`・`部品の対応`）の止めた理由がセル（行 ID・リポジトリ・名前・パッケージ）を素のまま出し、改行を含むセルで出力の行を割れる（外部の profile の画面の層の既存の止め方と同じ形） | 示せない（コードの読み。走らせていない） | 無し——A3 は形ごとの 4 までで、止めた理由の行の形は受入基準に無い。止まる（4）ことは変わらない | 残課題 |
| P1-7 | Verifier 1（弱い点 1） | `RELEASE_TAG`・`BOUND` の桁数に上限が無く、4300 桁を超えると `int()` が例外になりうる | 示せない（読解のみ） | 無し（現実の入力ではない） | 残課題 |
| P1-8 | Verifier 1（弱い点 2） | プロパティテストの期待が本体と同じ式の形 | 示せない | 無し——式は原本の半開区間の言葉の直接の読みで、境界を必ず含め、変異 3 本（P1-1 の直しで 4 本）で落ちる | 残課題 |

1 パス目の反証: Verifier 1 は 0 件（当て直しで 2 件——P1-1・P1-2）、/code-review 1 は 4 件（P1-3〜P1-6）。直す: P1-1 の 1 件。

### 2 パス目の採否の表（直す線: 既定）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| P2-1 | /code-review 2（nit） | P1-1 の直しの docstring は小さい値の上限を「空か下限 + 1〜10」と書くが、コードは `range(low + 1, 11)` で上限は 10 まで | 示せる（組を数えると下限 6 の上限は 7〜10） | 無し——変異を捕まえる力は足りている（4 本とも緑） | 残課題 |
| P2-2 | /code-review 2（nit） | `optional_layer` は `ProfileContent` だけを `LayerRule` にし、spec-loop 0.138〜0.139 の `LayerContent` で素の Stop になる（docstring と食い違う。終了コードは同じ 4） | 示せない（走らせていない） | 無し（終了コードは 4 のまま） | 残課題 |
| P2-3 | /code-review 2（nit） | パターンの候補を消す判定は `質問` の素のパターン ID だけで、別のデザインシステムの同じ ID の跡で消える | 示せない | 無し（A4 の文言どおり） | 残課題 |
| P2-4 | /code-review 2（nit） | 外部の profile の答えを消した警告が、パターンを起票・回答した後も毎回出る | 示せない（A4 の文言どおりの振る舞い） | 無し | 残課題 |
| P2-5 | /code-review 2（nit） | `plugins/screen-spec/README.md` の能力の一覧と references の表の行が #1612 を挙げていない | 示せる（README を読む） | 無し | 残課題 |
| P2-6 | Verifier 2（nit） | 差分テストの記録の「新」の行の「そこから今までの差は計画ファイルだけ」が P1-1 の直しの後は偽 | 示せる | 無し（周の記録。比べる本体は差 0） | 記録を直した（計画ファイルだけ） |

2 パス目の反証: Verifier 2 は 0 件、/code-review 2 は 5 件。2 パス目で直した成果物: 0 行。

### 振り分け（`references/found-lines.md`。周の途中の課題 = 外に出す）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| P1-2 差分テストが `header_accepts` に届かない | #1612 Verifier 1 パス目（当て直し） | 示せる（合成の変異） | 記録だけ（試料の穴。この周が変えていない関数） |
| P1-3 差分テストが片方だけの名指しの分岐を判別しない | #1612 /code-review 1 パス目 | 示せない | 記録だけ（試料の穴。記録に判別する範囲を書いた） |
| P1-4 design-system の検査が `パス` のパターンを通し、組み合わせた案件が 4 で止まる | #1612 /code-review 1 パス目 | 示せない（合成の書き方。実物の profile に無い） | 記録だけ（作る側の検査の口。design-system の原本は「利用者が決める部分だけに答える」と決めている） |
| P1-5 既に答えた項目をパターンから訊き直す | #1612 /code-review 1 パス目 | 示せない | 記録だけ（仕様の穴の候補: (a) 外部の profile の行の ID の起票の跡でもパターンの候補を消す (b) 候補は出し警告に添える (c) 今のまま。推奨 (a)） |
| P1-6 新しい層の止めた理由がセルを素のまま出す | #1612 /code-review 1 パス目 | 示せない | 記録だけ（まれな書き方。止まる終了コードは変わらない） |
| P1-7 桁数の上限が無い | #1612 Verifier 1 パス目 | 示せない | 記録だけ（実際の利用でまず起きない） |
| P1-8 期待が本体と同じ式の形 | #1612 Verifier 1 パス目 | 示せない | 記録だけ（試料の形） |
| P2-1 docstring の上限の書き方 | #1612 /code-review 2 パス目 | 示せる | 記録だけ（文言） |
| P2-2 古い spec-loop で `LayerContent` が素の Stop | #1612 /code-review 2 パス目 | 示せない | 記録だけ（終了コードは同じ） |
| P2-3 パターン ID に名前空間が無い | #1612 /code-review 2 パス目 | 示せない | 記録だけ（まれな形——名指しを替えた案件） |
| P2-4 消した答えの警告が残る | #1612 /code-review 2 パス目 | 示せない | 記録だけ（文言どおりの振る舞い） |
| P2-5 README が #1612 を挙げない | #1612 /code-review 2 パス目 | 示せる | 記録だけ（文言） |

直す: 0 件（マージ前の判断に回る行は無い）。

## 手順 8 の記録

- 切り分けの層: 戻す学びは無い（関門の指摘は全部この周の範囲の中の記録だけ）。焼き戻す学びなし。
- 効いた行: V-10
- 効いた行: V-11
- 効いた行: R-01
- 効いた行: R-02
- 効いた行: R-04

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H13 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
