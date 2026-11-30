# Issue #1606: 案件がデザインシステムを名指し、項目の部品をその語彙で照らす（add・モック・MkDocs も足した列を受け付ける）

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）——cruise の確かめた線（台帳 `issue-1632`）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1606`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる。
確認の Issue #1635・#1636・#1639〜#1642・#1644〜#1651・#1653〜#1664・#1666〜#1674・#1676〜#1686・#1689〜#1694・#1696〜#1706 は閉じない・閉じるキーワードで指さない。フォローアップの #1687 は触らない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: screen-spec を minor（デザインシステムの名指し・部品の列・足した列を受け付ける口を足す。0.x なので minor。0.13.1 → 0.14.0）。spec-loop・dev-loop・design-system・platform-spec は触らない。
**マージの直前に上げ直すときは、main の先端の screen-spec の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` と `skills/add/SKILL.md` の 2 行）。

## 周の在り処

- ブランチ: `issue/1606-screen-spec-design-system`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1606`
- 起点: `76dfb20a`（`origin/main`）
- 周の base: `origin/main` → `76dfb20acf9128fe212bcb0f31f7f63ef0219a6e`

## 前の周から引き継ぐ前提

- #1619（PR #1652）: design-system の `build-outputs.py` が索引 `spec-profile/<名前>/` の層 `部品` を作っている——ファイル `components.csv`・形式の版 `1`・列 `ID,要約,リンク,名前,項目の種類`（`ID` は `部品ID`、`要約` は `表示名`）。原本は design-system の `references/outputs.md` の「索引」の表の `部品` の行で、使う側に「screen-spec の項目の `部品` の語彙（#1606）」とある。
- design-system の `references/tree.md` の「部品」: `名前` は英字で始まる英数字の識別名で部品どうしで重ねず、版をまたいで変えない。使う側はこの名前か `部品ID` で指す（#1606・#1612 で決める）。
- design-system の `references/outputs.md` の「使う側が読む時点」: 使う側が名指すのは `release-v<n>` のタグだけ（#1613。Issue #1606 のコメント: 止めるか警告にするかはこの Issue で決める）。
- #1605（`domain-rules.py`）・#1607（`design-sources.py`）: どのデザインシステムを読むかを引数 `<持ち主>/<リポジトリ> <名前> <タグ>` で受け、案件の行の形はこの周が決めるとした。
- screen-spec の `references/profiles.md` の「足す列と見出し行」: `add`・`build-mock.py`・MkDocs のフックは外部の profile が足した列を知らず、見出し行が決まりと違うとして断る。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 決めた値 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 名指す行の形 | (a) `settings.csv` に `デザインシステム,<持ち主>/<リポジトリ> <名前> <タグ>`（外部の profile の行と同じ形） (b) 3 つの行（リポジトリ・名前・タグ） (c) 外部の profile の行に足す | **(a)** | 外部の profile の行と同じ形で、読み方（spec-loop の `external-profile.py` の探し方・タグの時点）も同じ。3 つの値がそのまま `domain-rules.py`・`design-sources.py` の引数 `<持ち主>/<リポジトリ> <名前> <タグ>` に当たる（下の H9）。(c) は UI プロファイルとデザインシステムを別の概念にした #1609 の決めに反する |
| H2 | 名指したタグが `release-v<n>` の形でないとき | (a) 違反（1） (b) 警告（止めない） (c) 検査の前に止める（4） | **(b) 警告** | タグは在れば読めて、語彙の照合は成り立つ。作業中の版を名指すのは決まり（`outputs.md` の「使う側が読む時点」）に反するので知らせるが、試しに名指す・リリース前の確かめを止めない。違反にすると、決まりの外の接頭辞を使う組織の案件で 0 にならない |
| H3 | 部品の層の形をどこで決めるか | (a) design-system の `outputs.md` に「部品の層」の節を足す (b) screen-spec の `references/` に読む側の写しと形式の版の範囲を置き、作る側の原本は design-system の索引の表の行のまま | **(b)** | 作る側の形は #1619 で `outputs.md` の索引の表に既に決まっている（`名前`・`項目の種類`）。形式の版の受け付ける範囲は使う側のプラグインの `references/` に置く決まり（spec-loop の `references/external-profile.md` の「形式の版の範囲」）。design-system を触らずに済み、写しのずれはこのリポジトリのテストが design-system の `build-outputs.py` の `LAYERS` と突き合わせる |
| H4 | 項目の `部品` の値で何を受けるか | (a) `部品ID` か `名前` のどちらか (b) `名前` だけ (c) `部品ID` だけ | **(a)** | design-system の `tree.md` が「この名前か `部品ID` で指す」と書いている。どちらも層の中で重ならない（`名前` は部品どうしで重ねない・`ID` は鍵）。値はそのまま比べる（`、` で割らない——外部の profile の語彙と同じ） |
| H5 | `部品` の列の置き場所 | (a) `screen-items.csv` の最後（core・profile・外部の profile が足した列の後ろ） (b) core の列の直後 | **(a)** | 見出し行は core＋profile＋外部の profile の列の順で決まっていて、名指したものが足す列を後ろに足す形を崩さない。外部の profile が `screen-items.csv` に `部品` を足していれば、検査の前に止める（4。同じ名前の列が 2 つになる） |
| H6 | `add`・モック・MkDocs が足した列をどう受けるか | (a) 外部の profile とデザインシステムを読んで足す列を確かめる (b) core＋profile の列を先頭に持つ見出し行で、設定が外部の profile かデザインシステムを名指すときだけ後ろの列を受ける（デザインシステムなら `screen-items.csv` の最後が `部品`）。足した列の中身は検査（`check-screens.py`）が見る | **(b)** | モックと MkDocs のビルドは手元の clone の無い場所（正本の CI）でも走る（`references/mkdocs.md`）。clone を求めると、検査の前の参考資料が作れなくなる。足した列の名前と値の照合は検査が持ち、`add` のスキルは書いた後に検査を走らせる。名指さない案件は今までどおり決まりの列と同じでなければ断る（前と同じバイト） |
| H7 | モックと MkDocs の表で足した列を出すか | (a) 出さない（埋め込む列・出す列の表はそのまま） (b) 出す | **(a)** | 埋め込む列は共有の層の列だけという決まり（`references/mock.md` の「共有の層だけを出す」）で、外部の profile が足す列は誰が決めるかが決まっていない。部品でモックを描くのは #1614（描画キット）。出さなければ、足した列のある案件でもモックと頁の中身は変わらない |
| H8 | `init` でデザインシステムを名指す口 | (a) `--design-system "<持ち主>/<リポジトリ> <名前> <タグ>"`（`なし` なら書かない。省けば書かない） (b) 基盤の profile から初期値を引く（束） | **(a)**。束から引く口は作らない | 受入基準は名指した案件の `init` → `add` → 検査が 0 で、明示の口で満たせる。束の基盤の profile がデザインシステムを名指す形（design-system の `tree.md` の「案」）は、基盤の profile の `profile.csv` の形を変えることになり、platform-spec・design-system の決まりにも掛かる——この周では決めない（PR コメントの残課題） |
| H9 | `domain-rules.py`・`design-sources.py` を書き換えるか | (a) 書き換えない（行の 3 つの値をそのまま引数に渡せる） (b) 案件の `settings.csv` を読む口を足す | **(a)** | 行の値 `<持ち主>/<リポジトリ> <名前> <タグ>` は、2 つの口の引数 `<持ち主>/<リポジトリ> <デザインシステムの名前> <タグ>` と同じ順・同じ形（空白で区切った 3 つ）。design-system は screen-spec を読み込まない決まり（`references/spec-loop.md` の「依存の向き」）なので、`settings.csv` を読む口は足さない |

## 変更範囲

触る:

- `plugins/screen-spec/scripts/check-screens.py` — `デザインシステム` の行・部品の層の読み出し・`部品` の列と語彙・タグの警告・足した列を受け付ける見出し行の判定（`add`・モックが読み込む）
- `plugins/screen-spec/scripts/write-screens.py` — `init --design-system`・`add` が足した列を含む見出し行を受け付け、足した列のセルを空で置く
- `plugins/screen-spec/scripts/build-mock.py` — 足した列を含む見出し行を受け付ける
- `plugins/screen-spec/scripts/mkdocs-pages.py` — docstring（足した列を出さないこと。見出し行はモックの生成器が見る）
- `plugins/screen-spec/references/design-system.md` — 新規。名指しの行・部品の層の読む側の形と形式の版の範囲・語彙・タグ・読めないとき・見出し行
- `plugins/screen-spec/references/tables.md` — 設定の表の行・項目の表の `部品`・`init` と `add`・検査の表・終了コード
- `plugins/screen-spec/references/profiles.md` — 「足す列と見出し行」（`add`・モック・MkDocs が受け付ける）
- `plugins/screen-spec/references/mock.md` — 足した列の扱い・終了コードの見出し行
- `plugins/screen-spec/references/mkdocs.md` — 足した列の扱い
- `plugins/screen-spec/references/spec-loop.md` — 必要なら（外部の profile の読み込みにデザインシステムを足す）
- `plugins/screen-spec/skills/init/SKILL.md` — デザインシステムを名指すかを訊く・`--design-system` を渡す・版の 2 行
- `plugins/screen-spec/skills/add/SKILL.md` — 版の 2 行（足した列は空で置くこと）
- `plugins/screen-spec/README.md` — 中身の表（あれば）
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-check-screens.py` — デザインシステムの試料・変異・定数の突き合わせ（design-system の `build-outputs.py` の `LAYERS` とも）
- `scripts/test-write-screens.py` — `init --design-system` → `add` → 検査が 0・外部の profile が足した列のある案件の `add`
- `scripts/test-build-mock.py` — 足した列のある案件でモックが断らない・名指さない案件のバイトが同じ
- `scripts/test-screen-spec-pages.py` — 足した列のある案件でサイトのモックが作れる
- `CLAUDE.md` — screen-spec の項（デザインシステムの名指し）
- `docs/plans/issue-1606.md`

触らない:

- spec-loop（`external-profile.py` を読み込むだけ）・design-system（`domain-rules.py`・`design-sources.py`・`build-outputs.py`・`references/`。H3・H9）・platform-spec・dev-loop
- 束の基盤の profile からデザインシステムを引く口（H8）
- モックを部品で描くこと（#1614）・UI プロファイルとの対応（#1612）・版を上げたときの起票の候補（#1608）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: あり（受入基準 3「名指さない案件の出力は前と同じバイト」——A4。下の「差分テスト」）
プロパティテスト: なし（往復・冪等性・等価性・数値の境界の不変条件が無い——語彙の在る無しと見出し行の判定で、試料ごとの在る・無いで判別できる）

## 乗るデプロイ経路

main へのマージ = GitHub Pages の再ビルド（CLAUDE.md の更新を含む）と、プラグイン（screen-spec）の配布（`.claude/dev-loop.md` の「マージの反映: ドキュメントとプラグインの配布」）。

## 周の大きさ（同じことを述べている箇所の数）

名指しの行の形: `references/design-system.md`（原本）・`references/tables.md` の設定の表・`check-screens.py` の定数・`init` のスキル の 4 箇所。
部品の層の形（層の名前・後ろの列・形式の版）: design-system の `outputs.md`（作る側の原本）・`build-outputs.py` の `LAYERS`・`references/design-system.md`（読む側の写しと範囲）・`check-screens.py` の定数 の 4 箇所。
足した列を受け付ける見出し行の判定: `check-screens.py` の関数 1 つ（`write-screens.py`・`build-mock.py` が読み込む）と、`references/profiles.md`・`mock.md`・`mkdocs.md`・`tables.md` の記述の 5 箇所。
分けない理由: 3 つとも同じ「名指したものが列を足す」ことの別の面で、受入基準が `init` → `add` → 検査・モック・サイトの通しを求める。判定の式は 1 箇所にして読み込む。写しのずれはテストが突き合わせる。

## 受入基準（不変条件 × 破りうる経路）

入口: `check-screens.py`（CLI）・`write-screens.py init`・`write-screens.py add`・`build-mock.py`（CLI と MkDocs のフックからの `build`）・MkDocs のフック（`mkdocs-pages.py` の `on_files`・`on_page_markdown`）・`survey-input-contract.py`（`check-screens.py` を読み込む）。
読むもの: 正本の `settings.csv`・3 つの表・Q&A 表・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md` の clone の行・profile の clone のタグの時点の `profile.csv` と層の表。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| A1 | **一時の git リポジトリのデザインシステム（タグつき）を名指した案件で、`init` → `add` → `check-screens.py` が 0**（受入基準 1） | `init --design-system`・`add`・検査 | `init` が設定の行と `部品` の列を書き、`add` が受け付け、検査が層を読んで照らす | `test-write-screens.py` で一時の git リポジトリの索引（本物の design-system の `build-outputs.py` の層の形の試料）を名指して `init` → `add` → `check-screens.py` が 0 |
| A2 | **語彙の外の部品で 1**（受入基準 1）——`部品` のセルの値が層の `ID` か `名前` のどれでもなければ違反。`ID` でも `名前` でも通る。空・未決定の印のセルは当てない | 項目の行の `部品` | 検査が層の行の `ID` と `名前` の集合に照らす | 語彙の外の値で 1（陽性対照: 同じ案件で `ID`・`名前` を書けば 0）。空と印のセルで 1 にならない |
| A3 | **外部の profile が列を足した案件で、`add` とモックとサイトの生成が断らない**（受入基準 2）。`add` は足した列のセルを空で置く | `write-screens.py add`・`build-mock.py`・MkDocs のフック | 見出し行の判定（H6）を 3 つが読み込む | 外部の profile が `screens.csv` と `screen-items.csv` に列を足した案件で `add` が 0（足した列が空の行）・`build-mock.py` が 0・フックがモックを置く。陽性対照: 周の base の本体では断る（`add` 3・モック 1） |
| A4 | **デザインシステムも外部の profile も名指さない案件の出力は前と同じバイト**（受入基準 3） | 検査・`init`・`add`・モック・MkDocs の頁 | 名指さなければ新しい読み出しも列も足さない | 既存の試料の期待値（出力の文言・バイト）を変えずに通る。**差分テスト**: 旧（周の base の SHA）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） |
| A5 | **デザインシステムを読めないときは検査の前に止める（4）**（受入基準 4）——clone が見つからない・タグが無い・`profile.csv` が無い・層 `部品` が無い・形式の版が範囲の外・層の後ろの列が `名前,項目の種類` でない・層のファイルの中身の欠陥・spec-loop に `external-profile.py` が無い | 検査・`init --design-system` | `external-profile.py` の `find_clone`・`resolve_tag`・`read_layer` と後ろの列の確かめ。外して検査を続けない | 読めない形ごとに 4 と「違反」の行が出ないこと |
| A6 | 名指しの行の形——`デザインシステム` の行が 2 つ（値のある行があれば）・値が `<持ち主>/<リポジトリ> <名前> <タグ>` の形でなければ違反（1）。値が空・行が無ければ使わない。タグが `release-v<n>` の形でなければ警告（H2） | 設定の行 | 外部の profile の行と同じ確かめ | 形ごとの 1 と、空の行で名指さない扱い。`release-v1` で警告なし・`v1` で警告（0 のまま） |
| A7 | 見出し行——デザインシステムを名指した案件の `screen-items.csv` の見出し行は core＋profile＋外部の profile の列＋`部品`。`部品` が無い・場所が違えば違反（1）。外部の profile が `screen-items.csv` に `部品` を足していれば 4。後の版で名指しを足す・外すと見出し行が変わり違反（版の間で変えない） | 見出し行・外部の profile の層・版の重ね合わせ | 検査が求める見出し行に `部品` を足す | `部品` の無い見出し行で 1・外部の profile が `部品` を足した層で 4・v2 で名指しを足した正本で 1 |
| A8 | 足した列の判定は名指したときだけ——名指さない案件で見出し行に余分な列があれば、`add` は今までどおり 3、モックは 1 で断る。デザインシステムだけを名指した案件の `screens.csv` に余分な列があれば断る | `add`・モック | 判定の関数（H6） | 名指さない案件の余分な列で `add` 3・モック 1。デザインシステムだけの案件の `screens.csv` の余分な列で `add` 3 |
| A9 | 本体の定数が `references/design-system.md`（行の名前・層の名前・後ろの列・形式の版・タグの形）と、層の形が design-system の `build-outputs.py` の `LAYERS` の `部品` の行と一致する | 原本だけ・本体だけ・作る側だけを変える | テストが突き合わせる | `test-check-screens.py` の照合と、原本を崩すと不一致になる陽性対照 |
| A10 | 書かない・番号を振らない・読み込みの向き——検査はファイルを書かず、`__pycache__` を書かず、clone を変えない。screen-spec は design-system のスクリプトを読み込まない（spec-loop の `external-profile.py` で読む）。spec-loop は screen-spec・design-system に依存しないまま | 検査・`init`・`add`・モック | 読み込み先を限る | 既存の「書かない」の確かめ（試料の前後のスナップショット）が新しい試料でも通る。`git diff <base> -- plugins/spec-loop plugins/design-system` が空。screen-spec のスクリプトが design-system のスクリプトを読み込まない（テストが見る） |
| A11 | 登録と版——screen-spec の版が 3 種類で揃って上がる・既存の歯止めが緑 | 版の据え置き | `check-plugin-versions.py`・`check-version-bump.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: A1〜A11 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: なし——本物の MkDocs でのビルドは `test-screen-spec-pages.py` が偽の `File` でフックを呼ぶ形のまま（既存の限界）。

**生成物の該当判定**: 生成物なし——この周はリポジトリの生成物（図の書き出し・`skill-metrics.py` の生成ブロック）に触れない。モックはテストの一時ディレクトリでだけ作る。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | `76dfb20acf9128fe212bcb0f31f7f63ef0219a6e`（周の base。`git archive` でリポジトリの外に取り出して動かす） |
| 新 | `60b87b93022d99a87a372f3842c6b25ef73ce00a`（2 パス目の指摘対応の後——3 回目。2 回目は `a33932206fe92a259792815e4ea39881709ad942`（1 パス目の指摘対応の後）。`check-all.py` 116 本で緑の木。spec-loop は両方とも旧の木のもの——この周は触らない）。1 回目は `65ea8d1d` で回した（下の「結果」） |
| 入力の出どころ | サンプル——名指さない案件の試料（入力のどのファイルにも `外部の profile,`・`デザインシステム,` が無く、手順に `--external <値>`・`--design-system` が無く、旧の実行の後の `settings.csv` にも行が無いもの）。`test-check-screens.py` の試料 129 件（2 回目から、外部の profile のリポジトリを作る試料も、名指さないものは含める——CR1-3）・`test-write-screens.py` の試料 59 件（各手順の終了コードと出力・最後の正本の全ファイル・`check-screens.py` の結果。`<alone>`・`<old>`・`<noext>` の手順を持つ試料は除く）・`test-build-mock.py` の試料 33 件（終了コード・出力・HTML・書いたもの）・MkDocs の頁 2 件（`test-screen-spec-pages.py` の正本の試料と、作れない版を足した試料。仕様書の節の表・`docs/mocks.md`・置いたファイル・置いたモックの HTML・警告。2 回目から——CR1-3）。本体: scratchpad の `diff1606/difftest.py`（残さない——結果をここに残す） |
| 正規化した項目 | (1) 一時ディレクトリの根（旧と新で別の場所に置くので）→ `<root>`。(2) モックの HTML の生成器の版 `screen-spec 0.13.1`／`0.14.0`（この周で版を上げる——表の中身ではない）→ `<ver>`。(3) モックの HTML の 40 桁のコミット（試料の git リポジトリを旧と新で作り直すので、コミットの時刻で変わる——表と描き方の中身ではない）→ `<sha>`。外した試し: (3) を外した 1 回目は 33 件中 18 件が違い、違いは全部この 3 種の行だった（`diff` で見た） |
| 結果 | **3 回目（`60b87b93`）: 比べた 223 件、差分 0 件。** 2 回目（`a3393220`）: 比べた 223 件（検査 129・init と add 59・モック 33・MkDocs の頁 2）、差分 0 件。 1 回目（`65ea8d1d`）: 比べた 217 件。差分 1 件——`test-write-screens.py` の試料 `usage`（引数の誤りで出す使い方の表示。新は `init` の行に `[--design-system <デザインシステム>|なし]` が載る）。**承認済みの変更の一覧に無い**。案件の出力（検査の結果・書いたファイル・モック）ではなく、新しい引数を案内する表示なので A4 を破らないと判断したが、一覧に無い差分なので PR コメントのマージ前の判断に名指しする（推奨: マージする）。ほかの 216 件は差分 0。1 パス目の Verifier がこれを反証にし（V1-1）、使い方の表示を周の前のバイトに戻した（`a3393220`）——2 回目で 0 件 |
| 回した場所 | リポジトリの外（scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 関門の進捗（再開点）

- 実装のコミット: `08910826`・`65ea8d1d`（`check-all.py`（run-serial 越し）116 本で緑——26 本を回し、残りは入力が変わらず CACHED）
- 割り目（手順 4）: 割らない（cruise の周。訊かず、/clear も案内しない）
- 差分テスト: 上の「差分テスト」の結果（217 件・差分 1 件）
- 1 パス目の指摘対応の起点: `00de4fa4e79bb8319a158c8be539cb2ba4cdfb8d`（1 パス目の 2 つの関門に渡した時点の HEAD）
- Verifier 1 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1606-verifier-1-20261130T020049Z.md`
- /code-review 1 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1606-code-review-1-20261130T020049Z.md`
- /code-review 1 パス目: 指摘 7 件（CR1-1〜CR1-7。下の「1 パス目の採否」）
- 1 パス目の指摘対応: 直す 5 件（V1-1・CR1-1・CR1-2・CR1-3・CR1-6）・残課題 3 件
- 1 パス目の指摘対応のコミット: `a33932206fe92a259792815e4ea39881709ad942`（`check-all.py` 116 本で緑——29 本を回し、残りは CACHED。差分テストの 2 回目も 0 件）。起点 `00de4fa4` からの成果物の差分は 3 ファイル（0 行でない）→ 2 パス目を回す
- 割り目（2 パス目の前）: 割らない（cruise の周。訊かない）。残っているのは手順 5 の当て直し（Verifier 2 パス目）と手順 6 の 2 パス目（/code-review 2 パス目）の両方
- Verifier 2 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet。関門に渡した HEAD `0565a7cde843655979e8268098509a270a70c7a6`）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1606-verifier-2-20261130T024440Z.md`
- Verifier 2 パス目: 反証 0 件（陽性対照: 新側の写しに変異 2 本を入れた差分テストが 34 件・96 件を検出——空振りでない）
- /code-review 2 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1606-code-review-2-20261130T024440Z.md`
- /code-review 2 パス目: 指摘 6 件（CR2-1〜CR2-6。下の「2 パス目の採否」）。直す 2 件（CR2-1・CR2-2）・残課題 4 件
- 狭いパスの起点: `6dbfe651b6406ddce97fe29a45bc2d0acb577e78`（2 パス目の指摘対応を始める直前の HEAD。指摘対応の間に取り込みはしない）
- 狭いパスの終点: `60b87b93022d99a87a372f3842c6b25ef73ce00a`（2 パス目の指摘対応のコミット。test-write-screens・test-build-mock・test-screen-spec-pages が緑、`check-all.py` は計画ファイルの件数の語句（`check-duplicate-counts.py`）だけで落ち、計画を直した。差分テスト 3 回目 223 件・差分 0）
- 狭いパス: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1606-narrow-1-20261130T034500Z.md`
- 狭いパス: 反証 0 件（独立の変異: `write-screens.py` に design-system を読み込む行を足すと test-write-screens.py の罠の確かめが赤——届いている。差分テストに新側の変異を入れて 2 件を検出）。後退なし。当て直し: 該当なし（直すに入った狭いパスの指摘も、満たしていない受入基準も無い）
- PR: #1708（`d9adfb60` で作成。PR 側の CI は 20 本 pass・`deploy` は PR では skipping）。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- マージ: 親がする（子は PR 側の CI を見るところまで）
- Verifier 1 パス目: 反証 1 件（V1-1。起動した agent は `dev-loop:dev-loop-verifier`——呼び出しの結果は「報告を届けずに終わった」の形で、報告は報告のファイルに終わりの印つきで在った）

```dev-loop-gates
周の base: 76dfb20acf9128fe212bcb0f31f7f63ef0219a6e
関門: Verifier 1 00de4fa4e79bb8319a158c8be539cb2ba4cdfb8d 反証=1
関門: /code-review 1 00de4fa4e79bb8319a158c8be539cb2ba4cdfb8d 指摘=7
関門: Verifier 2 0565a7cde843655979e8268098509a270a70c7a6 反証=0
関門: /code-review 2 0565a7cde843655979e8268098509a270a70c7a6 指摘=6
関門: 狭いパス 6dbfe651b6406ddce97fe29a45bc2d0acb577e78 60b87b93022d99a87a372f3842c6b25ef73ce00a 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
受入基準: A9 満たす
受入基準: A10 満たす
受入基準: A11 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| H1〜H9（上の「推奨で決めた仕様の穴」） | 採った（推奨の値） | 上の表 |
| 部品の `項目の種類` と項目の `種類` が合うか | 見ない（守らないものに書く） | 受入基準は語彙だけ。部品で描けない種類の項目に部品を当てたかは、使う側（#1612・#1614）で決める |
| 名指したタグが実際にリリースした版か | 形（`release-v<n>`）だけを見て警告する | タグの由来（spec-loop のリリースの手順で付けたか）は案件の側から決められない |
| 差分テストの差分 1 件（引数の誤りで出す `write-screens.py` の使い方の表示に `--design-system` が載る） | 直した（V1-1）——使い方の表示を周の前のバイトに戻し、`--design-system` は docstring の `init` の項と `init` のスキルが案内する。2 回目の差分テストで 0 件 | 承認済みの変更の一覧は「なし」で確定していて、不在の周は足せない |

### 1 パス目の採否

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1-1 | 差分テストが承認済みの変更の一覧に無い差分を 1 件持つ（`write-screens.py` の引数の誤りの使い方の表示に `--design-system` が載る） | 示せる（差分テストの出力 `write usage: old=… new=…`） | A4（証明の列「一覧に無い違いを 1 件も持たず」を字義で破る） | 直す——使い方の表示を周の前のバイトに戻す（`--design-system` は docstring の `init` の項と `init` のスキルが案内する）。直す前: 差分 1 件／直した後: 差分テストを回し直して 0 件を示す |
| CR1-1 | 部品の層のファイルの先頭に空の行があると、spec-loop の `read_layer` は読めるのに検査が 4 で止まる（見出しを空の行を飛ばさずに読み直していた） | 示せる（/code-review が scratchpad で再現。試料 `ds-blank-first-line` で直す前 4） | A1（名指した案件で 0）——読める索引を読めないとして止める | 直す——見出しを `read_layer` と同じく空でない最初の行で読む。試料 `ds-blank-first-line`（直す前 4・直した後 0）と変異「見出しの空の行を飛ばさない」 |
| CR1-2 | A10 の証明「screen-spec が design-system のスクリプトを読み込まない（テストが見る）」を見るテストが無い | 示せる（テストの中身） | A10（証明の列の主張が事実でない） | 直す——`test-check-screens.py` の試料ごとに、プラグインの隣へ読み込まれたら印を書く偽の design-system を置く（印は「書かない」の確かめが拾う）。変異「design-system のスクリプトを読み込む」が陽性対照 |
| CR1-3 | 差分テストが MkDocs の頁と、外部の profile のリポジトリを作る名指さない試料（`ds-header-not-named` など）を比べていない | 示せる（差分テストの本体の入力の選び方） | A4（比べる項目が受入基準の「同じ」より狭い——入口の列に「MkDocs の頁」がある） | 直す——差分テストに MkDocs の頁（仕様書の節の表・`docs/mocks.md`・置いたモック・警告。正本の試料 2 つ）を足し、試料の除き方を「設定か入力が名指すとき」だけにする |
| CR1-4 | デザインシステムを名指していて `部品` の列が無いとき、`add`・モックの断りの文が実物と同じ見出し行を「決まり」として示し、直す場所が読めない | 示せる（試料 `ds-add-items-without-component` の出力） | 無し（断ること自体は正しい。文の分かりやすさ） | 残課題 |
| CR1-5 | 設定の同じ行が 2 つ（値あり＋空）のとき、検査は 1・モックは通す・`add` は最後の行で読む——3 つの入口で読みがそろわない | 示せない（/code-review はコードを読んで判断し、走らせていない） | 無し（検査が違反 1 を出す。`add`・モックは検査の前の道具） | 残課題 |
| CR1-6 | A9 の突き合わせが形式の版を文字列で比べ、作る側が `10` に上げても範囲の中に見える | 示せる（`"1" <= "10" < "2"` が真） | A9（作る側だけを変える経路を判別しない） | 直す——桁ごとの数で比べる。崩し「作る側の形式の版を 10 にする」が陽性対照 |
| CR1-7 | 部品の層の中で `名前` が重なっても黙って受ける | 示せる（/code-review の試料 dup-name で 0） | 無し（受入基準は語彙の照合。名前を重ねないのは作る側の design-system の検査の決まり） | 残課題 |

- 効いた行: V-11（V1-1。差し込み 11 の「承認済みの変更の一覧」で一覧に無い差分を反証にした）
- 効いた行: なし（CR1-1。/code-review は「該当なし」と添えた）
- 効いた行: R-02（CR1-2。「テストが見る」の記述と事実）
- 効いた行: R-01（CR1-3。実験（差分テスト）が主張を判別する範囲）
- 効いた行: なし（CR1-4）
- 効いた行: なし（CR1-5）
- 効いた行: R-04（CR1-6。実行されない主張——突き合わせの判別）
- 効いた行: なし（CR1-7）

### 2 パス目の採否

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR2-1 | 環境変数 `SPEC_PROFILE_CLONE` はリポジトリを問わず効く（spec-loop の探し方）ので、外部の profile とデザインシステムを別のリポジトリに置く案件で環境変数を使うと、デザインシステムを外部の profile の clone で探して 4（タグが無い）になる。`references/design-system.md` の clone の行の書き方（同じリポジトリなら 1 本でよい）は別のリポジトリでも環境変数でよいと読める | 示せる（/code-review が本物の `build-outputs.py` の索引で再現: 4「…にタグ release-v1 が無い」） | A1（名指した案件で 0）——その置き方では読めるはずの索引を読めない | 直す——`references/design-system.md` の「設定の行」に、環境変数は 1 つの clone しか名指せないので、別のリポジトリに置く案件では使わず `CLAUDE.md` の行で探させることを書く（探し方は spec-loop の決まりのまま——写さず変えない） |
| CR2-2 | A10 の罠（偽の design-system）は `test-check-screens.py` にしか無く、`write-screens.py`・`build-mock.py`・`mkdocs-pages.py` が design-system を読み込んでもテストが赤にならない | 示せる（テストの中身） | A10（証明「screen-spec のスクリプトが design-system のスクリプトを読み込まない（テストが見る）」） | 直す——`test-write-screens.py` の罠（偽の platform-spec）に偽の design-system を足し、`test-build-mock.py`・`test-screen-spec-pages.py` の写しの隣にも置く |
| CR2-3 | 項目の `部品` に `N/A。実現方式が未定` を書くと違反（外部の profile の語彙は外すのに）。理由がどこにも書いていない | 示せる（/code-review の当て） | 無し（A2 が外すのは空と未決定の印。決まりと実装は合っている） | 残課題 |
| CR2-4 | `init` のスキルの frontmatter の description と JSON の description が、デザインシステムの名指しに触れていない | 示せる | 無し | 残課題（点検した——description は外部の profile にも触れておらず、詳しい手順は本文に置く形のまま。直すなら 3 箇所の点検を 1 周で） |
| CR2-5 | `init --design-system` は `release-v<n>` でないタグを警告せずに書く（警告は後の検査で出る） | 示せる | 無し（A6 は検査の警告） | 残課題 |
| CR2-6 | `test-check-screens.py` の版の突き合わせが落ちたときの文言が「本体 True ／ 原本 False」で、直す側を逆に読ませる | 示せる（崩しを当てた出力） | 無し（判別はしている。文言だけ） | 残課題 |

- 効いた行: R-02（CR2-1）
- 効いた行: R-02（CR2-2）
- 効いた行: R-02（CR2-3）
- 効いた行: なし（CR2-4）
- 効いた行: R-02（CR2-5）
- 効いた行: R-04（CR2-6）

## 手順 8 の記録

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H9 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
