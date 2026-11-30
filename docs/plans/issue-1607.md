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
| B7 | 依存の向き——本体が読み込むのは同じ場所の `check-design-system.py` と spec-loop の `external-profile.py`・`merge-versions.py` だけで、screen-spec・platform-spec を読み込まない | 本体の読み込み | 読み込み先を限る | テストが本体の読み込み先を見る（platform-spec を読み込む行を植えた陽性対照で落ちる） |
| B8 | 登録と版——`check-all.py`・`plugins.yml` にテストがあり、design-system の版が 3 種類で揃って上がる | 登録漏れ・版の据え置き | `test-check-all.py`・`check-plugin-versions.py`・`check-version-bump.py` | `check-all.py` が緑・PR 側の CI |

組み合わせ（必須要件の掛け算）: B1〜B8 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: なし——デザインの担当が初期値を見て消す・足す判断、dev-loop が見た目を比べる実走は受入基準に無い。

**生成物の該当判定**: 生成物なし——この周はリポジトリの生成物（図の書き出し・`skill-metrics.py` の生成ブロック）に触れない。`build-outputs.py` の生成物と `design/sources.csv` はテストの一時ディレクトリでだけ作る。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周。訊かず、/clear も案内しない）

```dev-loop-gates
周の base: 7055cf7118a03e7c75b5a8b0fcad8d25e4afc920
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| H1〜H8（上の「推奨で決めた仕様の穴」） | 採った（推奨の値） | 上の表 |
| spec-loop の `references/tree.md` の「デザインの正本の参照」に初期値の口を書くか | 採らなかった（書かない） | spec-loop は design-system を知らない決まり。口の説明は design-system の `outputs.md` が持つ |
| 名指したタグがリリースのタグか | 見ない（守らないものに書く） | 使う側が `release-v<n>` を名指す決まり（`outputs.md` の「使う側が読む時点」）。#1605 と同じ |

## 手順 8 の記録

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H8 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）
