# Issue #1607: 案件が名指すデザインシステムから、design/sources.csv の全体の行の初期値を引く

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）——cruise の確かめた線（台帳 `issue-1632`）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1607`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる。
確認の Issue #1635・#1636・#1639〜#1642・#1644〜#1651・#1653〜#1664・#1666〜#1674・#1676〜#1686・#1689〜#1694 は閉じない・閉じるキーワードで指さない。フォローアップの #1637・#1687 は触らない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: design-system を minor（案件の `design/sources.csv` の初期値を出すスクリプトを足す。0.x なので minor。0.6.0 → 0.7.0）。spec-loop・dev-loop・screen-spec・platform-spec は触らない。
**マージの直前に上げ直すときは、main の先端の design-system の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` と `skills/review/SKILL.md` の 2 行）。

## 周の在り処

- ブランチ: `issue/1607-design-system-sources`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1607`
- 起点: `7055cf71`（`origin/main`）
- 周の base: `origin/main` → `7055cf7118a03e7c75b5a8b0fcad8d25e4afc920`

## 前の周から引き継ぐ前提

- #1619（PR #1652）: `build-outputs.py` が索引 `spec-profile/<名前>/` の層 `参照` を作っている——ファイル `references.csv`・形式の版 `1`・列 `ID,要約,リンク`・`ID` は `tokens`・`tokens@<モード>`（既定でないモードごと）・`kit-css`・`kit-js`、`リンク` は `tokens/<名前>.tokens.json`・`tokens/<名前>.<モード>.tokens.json`・`kit/kit.css`・`kit/kit.js`。
  `references/outputs.md` の「索引」は「層 `参照` は #1607 が使う側として確定させる（列を変えるなら形式の版を上げる）」と書いている。
- #1605（PR #1688）: 同じ形の先例——`scripts/domain-rules.py` が名指したタグの時点の層を spec-loop の `external-profile.py` で読む。どのデザインシステムを読むかは引数 `<持ち主>/<リポジトリ> <名前> <タグ>`（案件の行は #1606）。
- spec-loop の `references/tree.md` の「デザインの正本の参照」（#1156・#1542）: `design/sources.csv` は版の外・見出し `対象,参照,メモ`・書くのはデザインの担当（かその指示を受けた開発者）・scaffold は `docs/design/sources.csv` を根の直下より先に探し、両方に在れば止める。`参照` は空にせず、バッククォート・`\`・改行を書かない。参照が実在するかは見ない（ほかのリポジトリを指してよい）。
- #1606（案件がデザインシステムを名指す行）はこの周の後。名指しの形には踏み込まない（下の H2）。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 決めた値 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 初期値を引く口をどのプラグインが持つか（題は「spec-loop・screen-spec」） | (a) spec-loop (b) screen-spec (c) design-system | **(c) design-system**（`scripts/design-sources.py`） | 層 `参照` は design-system の生成器が作る生成物で、形の原本も design-system の `references/outputs.md` にある。spec-loop は design-system に依存しない決まり（spec-loop のスクリプトで design-system の名前を持つのは `design-gate.py` だけ）で、screen-spec も design-system を読み込まない（design-system の `references/spec-loop.md` の「依存の向き」）。#1605 の H1 と同じ判断 |
| H2 | どのデザインシステム（リポジトリ・名前・タグ）を読むか | (a) screen-spec の `settings.csv` の行（#1606） (b) 引数で受ける (c) design-system 独自の案件の設定 | **(b) 引数 `<持ち主>/<リポジトリ> <名前> <タグ>`** | 名指しの行は #1606 が決める（この周の後）。#1605 の `domain-rules.py` と同じ受け方にし、#1606 の後は行の値を引数に渡す。手元の clone の探し方は spec-loop の決まりのまま |
| H3 | 書く口を作るか、案内だけにするか | (a) 標準出力に出すだけ (b) 標準出力に出し、`--write` を付けたときだけ、ファイルが無ければ根の `design/sources.csv` を作る (c) いつも書く | **(b)** | 受入基準「既にある案件では上書きしない」は書く口を前提にしている。書くのは人（デザインの担当かその指示を受けた開発者）が `--write` を付けて走らせたときだけで、spec-loop のスキルはこのスクリプトを呼ばない——「スキルが推測で書かない」を崩さない。(c) は初期値を確かめる前に書く |
| H4 | `参照` の書き方（デザインシステムは別のリポジトリにある） | (a) `<持ち主>/<リポジトリ>@<タグ>:<パス>` (b) ホスティングの URL（`https://github.com/…/blob/<タグ>/<パス>`） (c) パスだけ | **(a)** | #1605 の照合先の一覧・platform-spec の開発の進め方の層と同じ書き方で、タグで時点が決まる。(b) はホスティングを決め打ちする。(c) は案件の根からのパスと読まれ、別のリポジトリを指せない。リンクが URL（スキームつき）ならそのまま写す |
| H5 | 層 `参照` のどの行を写すか | (a) 全部（`tokens`・`tokens@<モード>`・`kit-css`・`kit-js`） (b) トークンだけ | **(a)** | 層 `参照` は「案件の `design/sources.csv` の `全体` の行」のための一覧として作られている（`outputs.md` の索引の表）。読む側で絞ると、何を正にするかの決めが作る側と読む側の 2 箇所に分かれる。要らない行は人が書く前に消せる（初期値） |
| H6 | 切れたリンクの行の扱い | (a) 何も出さず書かずに 1 (b) 行を出して 1 | **(a)** | `design/sources.csv` は残るファイルで、scaffold が Issue の本文に写す——タグの時点に無いファイルを見た目の正として配らない。CSV には印を付ける場所が無い（#1605 の一覧と違う） |
| H7 | `--write` が書く場所 | (a) 根の直下の `design/sources.csv` (b) `<正本のディレクトリ>/design/sources.csv` | **(a)**。どちらかに既にあれば（ファイルでなくても・シンボリックリンクでも）書かない | 根の直下が元の置き場所で、正本のディレクトリの名前に依らない（`docs/` の下は MkDocs で公開するときの選択——#1542）。両方を探すのは scaffold が両方を読むから（片方にあるのに他方に書くと scaffold が止まる） |
| H8 | 層 `参照` の形をどこで確定させるか | (a) 新しいファイル (b) `outputs.md` の「索引」の下に「参照の層（#1607）」 | **(b)** | #1605 の「規則の層」と同じ場所——作る側と読む側の原本が 1 箇所になる。形式の版 1 の列は `ID,要約,リンク` の 3 列だけ、`ID` は上の 4 つの形 |

## 変更範囲

触る:

- `plugins/design-system/scripts/design-sources.py` — 新規。層 `参照` をタグの時点から読み、`design/sources.csv` の `全体` の行を出す（`--write` で、無ければ書く）
- `plugins/design-system/references/outputs.md` — 「索引」の下に「参照の層（#1607）」（形・`ID` の形・形式の版の範囲・出す行の形・書く決まり）。索引の表の「#1607 が確定させる」の書き換え
- `plugins/design-system/references/spec-loop.md` — 「依存の向き」に初期値の向き（spec-loop は design-system を読み込まない）を 1 行
- `plugins/design-system/references/tree.md` — 「ガイドラインとして一括で渡す」の表のデザインシステムの行の「今ある口」
- `plugins/design-system/README.md` — 中身の表・子の Issue の段 3 の状態
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/.claude-plugin/plugin.json` — 版・description
- `.claude-plugin/marketplace.json` — 版・description
- `scripts/test-design-sources.py` — 新規
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — design-system の項（スクリプトとテスト）
- `docs/plans/issue-1607.md`

触らない:

- spec-loop（`scaffold.py`・`references/tree.md` の「デザインの正本の参照」・スキルを含む）——読み込むだけ。`design/sources.csv` の形と、書くのはデザインの担当という決まりはそのまま
- screen-spec・platform-spec——読み込まない。#1606（案件がデザインシステムを名指す行）には踏み込まない
- `build-outputs.py`——層 `参照` の作り方は変えない（形式の版 1 のまま確定させる）。定数はテストが突き合わせる

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: なし（振る舞いを変えない受入基準を含まない——口は新規）
プロパティテスト: なし（往復・冪等性・等価性・数値の境界の不変条件が無い——層の表から CSV を描く一方向の出力で、受入基準は試料ごとの在る・無いで判別できる）

## 乗るデプロイ経路

main へのマージ = GitHub Pages の再ビルド（CLAUDE.md の更新を含む）と、プラグイン（design-system）の配布（`.claude/dev-loop.md` の「マージの反映: ドキュメントとプラグインの配布」）。

## 周の大きさ（同じことを述べている箇所の数）

層 `参照` の形（列・`ID` の形・リンクの先・形式の版）を述べる箇所: `outputs.md`（原本。索引の表の行と新しい節）・`design-sources.py` の定数・`build-outputs.py` の `REFERENCE_LAYER`・`REFERENCE_FILE`・`REF_*`・`HEAD3`・`FORMAT_VERSION`（作る側）の **3 箇所**。
`design/sources.csv` の形（見出し・`全体`・`参照` に書けない文字）を述べる箇所: spec-loop の `references/tree.md`（原本）・`scaffold.py` の `DESIGN_*`・`design-sources.py` の定数の **3 箇所**。
分けない理由: スクリプトは単独で動く定数を持つのがこのリポジトリの形で、写しのずれはテスト（B1）が突き合わせる。CLAUDE.md・README は指すだけで列挙を持たない。

## 受入基準（不変条件 × 破りうる経路）

入口: `design-sources.py`（CLI。読み込んで使う側は無い。spec-loop・screen-spec からは呼ばない）。読むもの: 引数・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md`（clone の行・正本のディレクトリの行）・spec-loop（`--spec-loop`・`DESIGN_SYSTEM_SPEC_LOOP`・隣・キャッシュの記録）・profile の clone のタグの時点の `profile.csv` と層の表。書くもの: `--write` のときだけ案件の根の `design/sources.csv`。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| B1 | 層 `参照` の形の原本が `references/outputs.md` にあり、本体の定数（層の名前・列・`ID` の形・形式の版の範囲）と一致する。作る側（`build-outputs.py` の `REFERENCE_LAYER`・`HEAD3`・`REF_*`・`FORMAT_VERSION`）とも一致する。本体の `design/sources.csv` の形の定数（見出し・`全体`・書けない文字）が spec-loop の `scaffold.py` の `DESIGN_COLUMNS`・`DESIGN_WHOLE`・`DESIGN_PATH` と一致する | 原本だけ・本体だけ・作る側だけ・scaffold だけを変える | テストが原本の表と作る側・scaffold の定数を読み、突き合わせる | `test-design-sources.py` の照合と、原本を崩すと不一致になる陽性対照 |
| B2 | **一時の git リポジトリのデザインシステムから、`scaffold.py` の検査を通る `design/sources.csv` の `全体` の行が出る**（受入基準 1）。行は層の行の順に `全体,<持ち主>/<リポジトリ>@<タグ>:<パス>,<メモ>` | 本物の生成器で作った索引・モードのある索引・手で作った profile・URL のリンク | 層は spec-loop の `external-profile.py` の `read_layer` で読み、行を描く | 本物の `build-outputs.py` で作った索引をコミットしてタグを付けた試料で 0 と全部の参照の行。出した CSV を本物の spec-loop の `scaffold.py`（画面を持つ正本。`test-scaffold-screens.py` の試料）に置いて 0 と、画面を持つ機能の本文の `## 参考資料` に全部の行が載ること |
| B3 | **既に `design/sources.csv` がある案件では上書きしない**（受入基準 2）——`--write` は根の直下の `design/sources.csv` と `<正本のディレクトリ>/design/sources.csv` のどちらかが在れば（ファイルでも・ディレクトリでも・シンボリックリンクでも）1 つも書かずに 5。`design` がシンボリックリンクでも 5 | 根の直下に在る・`docs/` の下に在る・正本のディレクトリの名前を変えた正本の下に在る・書いている間に作られる | 書く前に両方を見る。書くときは排他の作成（`open(…, "x")`） | 在る形ごとに 5 とバイトが変わらないこと。無ければ書いて 0（陽性対照） |
| B4 | **デザインシステムを名指さない案件では何も変わらない**（受入基準 3）——名指さなければ（引数が無ければ）何も読まず書かず 2。spec-loop・screen-spec はこのスクリプトを呼ばず、この周で変わらない | 引数なしの起動・spec-loop の scaffold・spec-loop と screen-spec のスクリプトからの呼び出し | 本体は引数を求める。spec-loop・screen-spec を触らない | 引数なしで 2 と案件の根が変わらないこと。spec-loop・screen-spec のスクリプトがこのスクリプトの名前を持たないこと（名前を植えた陽性対照で落ちる）。`git diff <base> -- plugins/spec-loop plugins/screen-spec` が空 |
| B5 | 形に反する層では止める（4。何も出さず書かない）——見出しが `ID,要約,リンク` でない・`ID` が形の外・`要約` か `リンク` が空・どの列も改行を含む・`リンク` が符号化した改行を含む・`参照` にバッククォートか `\` が入る・同じ `参照` が 2 行・形式の版が範囲（1 以上 2 未満）の外。層 `参照` が無い・行が無いは 3。切れたリンクは何も出さず書かずに 1。clone が見つからない・タグが無いは 4、引数の誤りは 2 | 層の表の各列・`profile.csv` の形式の版・clone の探し方 | 本体の検査と spec-loop の `read_layer`・`check_links`・`find_clone`・`resolve_tag` | 崩した試料ごとの終了コードと、標準出力が空で案件の根が変わらないこと。崩さない試料で 0（陽性対照） |
| B6 | `--write` を付けなければ何も書かない。付けても書くのは `design/sources.csv`（と無ければ `design/`）だけ——clone を変えず、`__pycache__` を書かない | spec-loop のスクリプトの読み込み・git の操作・書き込み | `sys.dont_write_bytecode`・spec-loop の git は読むだけ・書くのは 1 ファイル | 走らせた前後で clone の `git status --porcelain`・HEAD・`for-each-ref`、案件の根の全ファイル（中身まで。`--write` では足したファイルだけが違う）、写したプラグインに `__pycache__` が無いこと |
| B7 | 依存の向き——本体が読み込むのは同じ場所の `check-design-system.py`・`domain-rules.py`（1 パス目の CR1-7 で、計画の書き漏れを実装に合わせて足した——同じ design-system の中の読み込みで、向きは変わらない）と spec-loop の `external-profile.py`・`merge-versions.py` だけで、screen-spec・platform-spec を読み込まない | 本体の読み込み | 読み込み先を限る | テストが本体の読み込み先を見る（platform-spec を読み込む行を植えた陽性対照で落ちる） |
| B8 | 登録と版——`check-all.py`・`plugins.yml` にテストがあり、design-system の版が 3 種類で揃って上がる | 登録漏れ・版の据え置き | `test-check-all.py`・`check-plugin-versions.py`・`check-version-bump.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: B1〜B8 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: なし——デザインの担当が初期値を見て消す・足す判断、dev-loop が見た目を比べる実走は受入基準に無い。

**生成物の該当判定**: 生成物なし——この周はリポジトリの生成物（図の書き出し・`skill-metrics.py` の生成ブロック）に触れない。`build-outputs.py` の生成物と `design/sources.csv` はテストの一時ディレクトリでだけ作る。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周。訊かず、/clear も案内しない）
- 実装のコミット: `4fdf5d8ca271bb96db31345e1e62e50ee26619ee`（`check-all.py`（run-serial 越し）116 本で緑）
- 1 パス目の指摘対応の起点: `4fdf5d8ca271bb96db31345e1e62e50ee26619ee`（1 パス目の 2 つの関門に渡した時点の HEAD）
- Verifier 1 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1607-verifier-1-20261130T000513Z.md`
- /code-review 1 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1607-code-review-1-20261130T000513Z.md`
- Verifier 1 パス目: 反証 0 件（軽微な所見 2 件は反証に数えない——下の「1 パス目の採否」）。/code-review 1 パス目: 指摘 8 件
- 1 パス目の指摘対応: 直す 4 件（CR1-1・CR1-2・CR1-3・CR1-4）と計画の B7 の書き漏れの訂正（CR1-7）。陽性対照は scratchpad の `pc1607/repro.py`（直す前: 前後の空白の層で 0 を返し本物の scaffold が exit=1、引数なしで案件の根に書く本体を試料が落とさない／直した後: 4、試料が落とす）
- 1 パス目の指摘対応のコミット: `6487989739737fb745a08a8c333be3bc8d8d172c`（`check-all.py` 116 本で緑——31 本を回し、残りは入力が変わらず CACHED）。起点 `4fdf5d8c` からの成果物の差分は 2 ファイル（0 行でない）→ 2 パス目を回す
- 割り目（2 パス目の前）: 割らない（cruise の周。訊かない）。残っているのは手順 5 の当て直し（Verifier 2 パス目）と手順 6 の 2 パス目（/code-review 2 パス目）の両方
- Verifier 2 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1607-verifier-2-20261130T002641Z.md`
- /code-review 2 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1607-code-review-2-20261130T002641Z.md`
- Verifier 2 パス目: 反証 0 件。/code-review 2 パス目: 指摘 5 件（下の「2 パス目の採否」）
- 狭いパスの起点: `6487989739737fb745a08a8c333be3bc8d8d172c`（2 パス目の指摘対応を始める直前の HEAD。指摘対応の間に取り込みはしない）
- 狭いパスの終点: `b6e28b922d53b5b329a73e400d427e787d6b0201`（2 パス目の指摘対応のコミット。`check-all.py` 116 本で緑——25 本を回し、残りは CACHED）。陽性対照は `pc1607/repro2.py`（直す前: rc=0 で `docs/design/sources.csv` を作った／直した後: rc=2 で書かない）
- 狭いパス: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1607-narrow-1-20261130T004624Z.md`
- 狭いパス: 反証 3 件・受入基準を破るもの 0 件・後退 2 件（N-2・N-3。どちらも書かずに止まる側に倒れる偽の停止で、実際の利用でまず起きない形——下の「狭いパスの指摘」）。当て直し: 該当なし（振り分けで直すに入った指摘も、満たしていない受入基準も無い）
- PR: #1695（`4c6fdd3e` で作成。PR 側の CI は全部 pass——`deploy` は PR では skipping。`check-gates.py --absent` も通った）。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- マージ: 親がする（子は PR 側の CI を見るところまで）

```dev-loop-gates
周の base: 7055cf7118a03e7c75b5a8b0fcad8d25e4afc920
関門: Verifier 1 4fdf5d8ca271bb96db31345e1e62e50ee26619ee 反証=0
関門: /code-review 1 4fdf5d8ca271bb96db31345e1e62e50ee26619ee 指摘=8
関門: Verifier 2 6487989739737fb745a08a8c333be3bc8d8d172c 反証=0
関門: /code-review 2 6487989739737fb745a08a8c333be3bc8d8d172c 指摘=5
関門: 狭いパス 6487989739737fb745a08a8c333be3bc8d8d172c b6e28b922d53b5b329a73e400d427e787d6b0201 反証=3
受入基準: B1 満たす
受入基準: B2 満たす
受入基準: B3 満たす
受入基準: B4 満たす
受入基準: B5 満たす
受入基準: B6 満たす
受入基準: B7 満たす
受入基準: B8 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 2 パス目の採否の表（下の「2 パス目の採否」） | 直す 1 件（CR2-1）・残課題 4 件 | 既定の線。直した差分には狭いパスを当てる |
| 1 パス目の採否の表（下の「1 パス目の採否」） | 直す 4 件（CR1-1〜CR1-4）・計画の訂正 1 件（CR1-7）・残課題 5 件 | 既定の線——「示せる」かつ「受入基準を破る」行だけ直す |
| H1〜H8（上の「推奨で決めた仕様の穴」） | 採った（推奨の値） | 上の表 |
| spec-loop の `references/tree.md` の「デザインの正本の参照」に初期値の口を書くか | 採らなかった（書かない） | spec-loop は design-system を知らない決まり。口の説明は design-system の `outputs.md` が持つ |
| 名指したタグがリリースのタグか | 見ない（守らないものに書く） | 使う側が `release-v<n>` を名指す決まり（`outputs.md` の「使う側が読む時点」）。#1605 と同じ |

### 1 パス目の採否

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR1-1 | 同じ参照かを strip の前の値で比べ、アンカーの末尾の `%20` を戻した参照（`…#a `）が別の行と見なされて出る——本物の scaffold は前後の空白を除いて重複として拒む | 示せる——`pc1607/repro.py` で、`kit/kit.css#a` と `kit/kit.css#a%20` の層に 0 を返し、出した CSV で本物の scaffold が exit=1「組が重複している」 | B2 | 直す: `参照` の前後に空白があれば 4（docstring の守ること 1 行・試料「前後の空白」・変異 1 本） |
| CR1-2 | B4 の試料「名指さない」が案件の根（引数が無ければ今のディレクトリ）を比べていない | 示せる——引数が無いときに今のディレクトリへ書く本体で、試料が None（`pc1607/repro.py`） | B4（証明） | 直す: 試料の cwd を案件の根にし、その本体を落とす陽性対照を `test_not_named` に置く |
| CR1-3 | 「spec-loop・screen-spec は呼ばない」の検査が `scripts/`・`templates/` の `*.py` だけを見て、陽性対照が `callers()` を通らない | 示せる——`skills/` の文書に名前を書いても緑（走査の範囲の外）。陽性対照は自前の走査 | B4（証明） | 直す: プラグインの全部のファイルを見て、陽性対照は `callers()` に植えたスキルの文書を渡す |
| CR1-4 | B1 の「書けない文字」が scaffold と突き合わされず、`\` の試料も変異も無い | 示せる——`FORBIDDEN` から `\` を外しても緑（指摘の報告） | B1 | 直す: scaffold の `read_design` の行から拒む文字を読んで突き合わせ、`\` の試料と変異を足す |
| CR1-5 | ディレクトリやリポジトリの根を指すリンクを出す | 示せる（指摘の報告） | 無し（B5 の列挙に無い。scaffold も通す） | 残課題 |
| CR1-6 | `design/` を作った後に書けないと、空の `design/` が残る | 示せない（排他の作成と競合する別のプロセス・書けない権限のときだけ） | 無し | 残課題 |
| CR1-7 | 計画の B7 が読み込み先に `domain-rules.py` を書いていない（実装・docstring・テストは 4 つ） | 示せる（計画と実装の食い違い） | B7（文言） | 計画の書き漏れを実装に合わせて訂正（同じ design-system の中の読み込みで、B7 の守る向き——screen-spec・platform-spec を読み込まない——は変わらない）。PR コメントの「マージ前の判断」で名指す |
| CR1-8 | 変異「--write なしでも書く」が共有の `world.project` に書いて残す | 示せない（今の順では結果が変わらない） | 無し | 残課題 |
| V1-a | （Verifier の軽微な所見）層の要約が `=` で始まるとメモが式に見える | 示せる（手で作った profile なら要約は任意の文——CR2-5 で理由を訂正） | 無し（scaffold は Markdown に写すだけで、B2 を破らない） | 残課題 |
| V1-b | （Verifier の軽微な所見）競合そのものを本物のタイミングで起こしていない | 示せない | 無し | 残課題（決着: 排他の作成を「確かめが無いと見る案件の根」で当てる試料で見ている） |

- 効いた行: R-04（CR1-1。出した CSV を本物の scaffold に当てて、重複で拒まれると示した）
- 効いた行: R-01（CR1-2。試料「名指さない」が案件の根を比べず判別していないと示した）
- 効いた行: R-01（CR1-3。陽性対照が本物の callers() を通らず、走査の範囲がスキルを見ないと示した）
- 効いた行: R-04（CR1-4。FORBIDDEN を縮める変異が生き残ると示した）
- 効いた行: R-02（CR1-5。リンクが生成物のファイルという記述を実装が見ていないと示した）
- 効いた行: R-02（CR1-6。「1 つも書かずに」の記述と実装の食い違い）
- 効いた行: R-02（CR1-7。計画の B7 と実装の食い違い）
- 効いた行: R-01（CR1-8。共有の試料を汚す変異）
- 効いた行: V-05（V1-a。要約を変えて出力を当てた）
- 効いた行: V-01（V1-b。競合の主張を判別しているかを見た）

### 2 パス目の採否

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR2-1 | 案件の根の下（`docs/`）から `--project` なしで `--write` を走らせると、根の直下に `design/sources.csv` があっても `docs/design/sources.csv` を書き、scaffold が「両方に在る」で止まる | 示せる——`pc1607/repro2.py`: rc=0 で `docs/design/sources.csv` を作った | B3 | 直す: `--write` は、案件の根が git の作業ツリーの中で、その根（`git rev-parse --show-toplevel`）でなければ 1 つも書かずに 2 |
| CR2-2 | バッククォートか `\` を含むタグ・リポジトリが 2 でなく 4 になる | 示せる（指摘の報告） | 無し（git に有効なタグで、出力は出さず書かないまま。B5 の「引数の誤り」に当たるかは決めていない） | 残課題 |
| CR2-3 | 「参照の前後に空白があれば 4」が原本の `outputs.md` と計画の B5 の列挙に無い | 示せる（文書） | 無し（受入基準を破らない。原本と本体の食い違い） | 残課題 |
| CR2-4 | B4 の「何も読まず」を試料が判別していない（2 と案件の根の不変だけを見る） | 示せる（引数を見る前に spec-loop を探す変異が緑のはず——指摘の報告） | 無し（B4 の証明の列は「引数なしで 2 と案件の根が変わらないこと」で、それは判別している。本体は引数を見て 2 を返すまで何も読み込まない——コードを読んで確かめた） | 残課題 |
| CR2-5 | V1-a の決着の理由「要約は作る側の固定の文」が誤り（手で作った profile では任意の文） | 示せる | 無し | 理由を訂正した（上の V1-a の行）。残課題のまま |

- 効いた行: R-02（CR2-1。上書きしない確かめが案件の根の求め方で破れると、走らせて示した）
- 効いた行: R-04（CR2-2。docstring の「clone を探す前に 2」を当てた）
- 効いた行: R-02（CR2-3。原本と本体の食い違い）
- 効いた行: R-01（CR2-4。試料が「読まず」を判別していない）
- 効いた行: R-02（CR2-5。決着の理由の誤り）

### 狭いパスの指摘（採否は人間が決める——不在の線では振り分けと推奨を PR コメントに書く）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 後退か | 振り分け・推奨 |
| --- | --- | --- | --- | --- | --- |
| N-1 | `project.resolve()` を `project` に変える変異が試料で生き残る（macOS の `/private` の別名の根で偽の 2 になる形を、テストが見ない） | 示せる（Verifier の変異 m1 と陽性対照） | 無し（実装は正しい） | いいえ（テストの穴） | 記録だけ。推奨: マージする |
| N-2 | 大文字小文字を区別しない FS で、`--project` を実際と違う大文字小文字で渡すと根なのに 2 | 示せる（Verifier の試料） | 無し（書かずに止まる側） | はい（修正の前は書けた） | 記録だけ（実際の利用でまず起きない形。止まる側に倒れ、正しい綴りで走らせ直せば書く）。推奨: マージする |
| N-3 | git でない案件の根が別の git リポジトリの下にあると 2 で止まり、根を名指しても直らない | 示せる（Verifier の試料） | 無し（書かずに止まる側） | はい | 記録だけ（spec-loop の正本は git の作業ツリーが前提で、実際の利用でまず起きない形）。推奨: マージする |

- 効いた行: V-06（N-1。変異が届いていることを陽性対照で示して素通りを報告した）
- 効いた行: V-01（N-2。主張「根でなければ 2」が根を判別しているかを見た）
- 効いた行: V-01（N-3。同上）

## 手順 8 の記録

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H8 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
