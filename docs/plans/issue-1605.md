# Issue #1605: デザインシステムの原則・部品の使い方の規則を、Domain Checker の照合先として渡す

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）——cruise の確かめた線（台帳 `issue-1632`）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1605`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる。
確認の Issue #1635・#1636・#1639〜#1642・#1644〜#1651・#1653〜#1664・#1666〜#1674・#1676〜#1686 は閉じない・閉じるキーワードで指さない。フォローアップの #1637・#1687 は触らない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: design-system を minor（照合先の一覧を出すスクリプトを足す。0.x なので minor。0.5.0 → 0.6.0）。spec-loop・dev-loop・screen-spec・platform-spec は触らない。
**マージの直前に上げ直すときは、main の先端の design-system の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` と `skills/review/SKILL.md` の 2 行）。

## 周の在り処

- ブランチ: `issue/1605-design-system-rules-layer`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1605`
- 起点: `63acd0be`（`origin/main`）
- 周の base: `origin/main` → `63acd0be2d9e196ceeadc1f73e4bc62ec20eed33`

## 前の周から引き継ぐ前提

- #1619（PR #1652）: `build-outputs.py` が索引 `spec-profile/<名前>/` を spec-loop の外部の profile の形で作る。層 `規則` はもう作っている——ファイル `rules.csv`・形式の版 `1`・列 `ID,要約,リンク,区分,対象`（`ID`=`規則ID`・`要約`=`規則`）・`リンク` は規則の行を最後に置いた版の `rules.csv`。
  `references/outputs.md` の「索引」は「層 `規則` は #1605 が使う側として確定させる（列を変えるなら形式の版を上げる）」と書いている。
- #1618: `rules.csv` の `区分` の語彙（`原則`・`使い方`・`文言`・`アクセシビリティ`）と `対象`（`全体` か部品ID・パターンID、`、` で区切って複数）は `references/tree.md` の「規則」が原本、検査の写しは `check-design-system.py` の `RULE_KINDS`・`WHOLE`・`SEPARATOR`。
- platform-spec の `profile-layers.py architecture`（#1558）が同じ形の先例——照合先の一覧（Markdown）を標準出力に出し、行ごとに ID・観点・要約・本文の参照と、手元の clone のタグの時点を読むコマンドを載せる。切れたリンクは行に印を付けて残し 1。
- #1606（案件がデザインシステムを名指す行）はこの周の後。名指しの形には踏み込まない（下の H2）。

## 推奨で決めた仕様の穴（不在の線で推奨により決めた）

| # | 穴 | 選択肢 | 決めた値 | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 規則の層と照合先の一覧を出す口を、どのプラグインが持つか（本文は「screen-spec の `references/`」と「screen-spec か platform-spec か」） | (a) screen-spec (b) platform-spec (c) design-system | **(c) design-system** | 層は design-system の生成器（#1619）が作る生成物で、形の原本もすでに design-system の `references/outputs.md` にある。Issue のコメント（2026-11-27、持ち主）も「規則の層の形はそのプラグインの成果物として #1613 の設計の後に決める」。screen-spec・platform-spec は design-system を読み込まない（design-system の `references/spec-loop.md` の「依存の向き」）ので、(a)(b) なら作る側と読む側の写しが別のプラグインに分かれる。spec-loop は中身を知らない（external-profile.md）ままでよい |
| H2 | 案件がどのデザインシステム（リポジトリ・名前・タグ）を名指すかを、口がどこから読むか | (a) screen-spec の `settings.csv` の行（#1606 で足す予定） (b) 引数で受ける (c) design-system 独自の案件の設定ファイル | **(b) 引数 `<持ち主>/<リポジトリ> <名前> <タグ>`** | 名指しの行の形は #1606 が決める（この周の後）。(a) は #1606 の決める部分に踏み込み、design-system が screen-spec の設定を読むことになる（依存の向きに反する）。(c) は #1606 と別の設定を 2 つ持つことになる。引数なら #1606 の後もそのまま使え、行の値を引数に渡せばよい。手元の clone の探し方は spec-loop の決まり（`--clone`・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md` の行）のまま |
| H3 | 規則の層の形の原本をどこに置くか | (a) 新しいファイル `references/rules-layer.md` (b) `references/outputs.md` の「索引」の下に節を足す | **(b) `outputs.md` の「索引」の下の「規則の層（#1605）」** | 索引の 4 層の表と同じ場所に置けば、作る側（`build-outputs.py`）と読む側（照合先の一覧）の両方の原本が 1 箇所になる |
| H4 | 切れたリンクの行で「止まる」の意味 | (a) 何も出さずに止める (b) 行に印を付けて出し、終了コード 1 | **(b)** | platform-spec の `profile-layers.py architecture` と同じ。規則の文は `要約` にあるので、リンクが切れても Domain Checker の照合には使える。呼ぶ側は終了コードで止まれる |
| H5 | 照合先の一覧の並び | (a) 層の行の順のまま (b) `区分` ごとの節（語彙の順）に分け、節の中は層の行の順 | **(b)** | Domain Checker が観点（文言・アクセシビリティなど）ごとに照らせる。順は決定的 |
| H6 | 照合先の一覧に、`対象` の部品ID・パターンIDが同じ profile の部品・パターンの層に在るかを照らすか | (a) 照らす (b) 照らさない | **(b)**（守らないものに書く） | 作る側の検査（`check-design-system.py`）が「規則の `対象` が無い部品・パターンを指せば違反」で止めてから作る（生成器は違反なら書かない）。読む側で 2 度見る理由が無い |

## 変更範囲

触る:

- `plugins/design-system/scripts/domain-rules.py` — 新規。規則の層をタグの時点から読み、Domain Checker の照合先の一覧にして標準出力に出す
- `plugins/design-system/references/outputs.md` — 「索引」の下に「規則の層（#1605）」（形・語彙・形式の版の範囲・照合先の一覧の形）。索引の表の「#1605 が確定させる」の書き換え・「使う側」の行
- `plugins/design-system/references/spec-loop.md` — 「依存の向き」に照合先の一覧の向き（spec-loop は design-system を読み込まない）を 1 行
- `plugins/design-system/README.md` — 中身の表・子の Issue の段 3 の状態
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `plugins/design-system/.claude-plugin/plugin.json` — 版・description
- `.claude-plugin/marketplace.json` — 版・description
- `scripts/test-domain-rules.py` — 新規
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — design-system の項（スクリプトとテスト）
- `docs/plans/issue-1605.md`
- **1 パス目の指摘対応で広げた（CR1-1。作る側が原本の「改行を含めない」を守らず、正しいリリースで読む側が 4 で止まった）**:
  - `plugins/design-system/scripts/check-design-system.py` — 規則の行のセルの改行を違反にする（docstring の守ること 1 行）
  - `scripts/test-check-design-system.py` — その試料と変異
  - `plugins/design-system/references/tree.md` — 「規則」に「どのセルも改行を含めない」
  - `plugins/design-system/references/review.md` — 「機械の検査」の表に 1 行

触らない:

- spec-loop（`external-profile.py`・spec-review・Domain Checker の定義を含む）——読み込むだけ。spec-review は正本の `CLAUDE.md` に書いた照合先のパスを読む（今のまま）
- screen-spec・platform-spec——読み込まない。#1606（案件がデザインシステムを名指す行・部品の層の形）には踏み込まない
- `build-outputs.py`・`check-design-system.py`——読み込むだけ（`build-outputs.py` は読み込まず、定数はテストが突き合わせる）
- 規則の層の列・形式の版——#1619 の形（形式の版 1）のまま確定させ、変えない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: なし（振る舞いを変えない受入基準を含まない——口は新規）
プロパティテスト: なし（往復・冪等性・等価性・数値の境界の不変条件が無い——一覧は層の表から描く一方向の出力で、受入基準は試料ごとの在る・無いで判別できる）

## 乗るデプロイ経路

main へのマージ = GitHub Pages の再ビルド（`docs/` は触らないが CLAUDE.md の更新は含む）と、プラグイン（design-system）の配布（`.claude/dev-loop.md` の「マージの反映: ドキュメントとプラグインの配布」）。

## 周の大きさ（同じことを述べている箇所の数）

規則の層の形（列・`区分` の語彙・`対象` の形・形式の版）を述べる箇所: `outputs.md`（原本。新しい節）・`domain-rules.py` の定数・`build-outputs.py` の `LAYERS` と `FORMAT_VERSION`（作る側）・`check-design-system.py` の `RULE_KINDS`・`WHOLE`・`SEPARATOR`（表の検査）・`tree.md` の「規則」（表の原本）の **5 箇所**。
分けない理由: スクリプトは単独で動く定数を持つのがこのリポジトリの形で、写しのずれはテスト（A1）が突き合わせる。CLAUDE.md・README は指すだけで列挙を持たない。

## 受入基準（不変条件 × 破りうる経路）

入口: `domain-rules.py`（CLI。読み込んで使う側は無い）。読むもの: 引数・`SPEC_PROFILE_CLONE`・案件の `CLAUDE.md` の clone の行・spec-loop（`--spec-loop`・`DESIGN_SYSTEM_SPEC_LOOP`・隣・キャッシュの記録）・profile の clone のタグの時点の `profile.csv` と層の表。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| A1 | 規則の層の形の原本が `references/outputs.md` にあり、本体の定数（列・`区分` の語彙・`対象` の `全体` と区切り・形式の版の範囲・層の名前）と一致する。作る側（`build-outputs.py` の `LAYERS` の規則の行・`FORMAT_VERSION`）と表の検査（`check-design-system.py` の `RULE_KINDS`・`WHOLE`・`SEPARATOR`）とも一致する | 原本だけ・本体だけ・作る側だけを変える | テストが 3 つを原本の表から読み、突き合わせる | `test-domain-rules.py` の照合と、原本を崩すと不一致になる陽性対照 |
| A2 | 一時の git リポジトリに作った profile（タグつき）から照合先の一覧が出て 0。行ごとに `ID`・`区分`・`対象`・`要約`・本文の参照（`<持ち主>/<リポジトリ>@<タグ>:<パス>`）を載せ、タグの時点の本文を読むコマンド（`git -C <clone> show <commit>:<パス>`）を載せる。`区分` の語彙の順の節に分ける | profile を本物の生成器で作ったとき・手で作ったとき | 層は spec-loop の `external-profile.py` の `read_layer` で読み、行を描く | 本物の `build-outputs.py` で作った索引をコミットしてタグを付けた試料で 0 と全部の規則の行。手で作った profile でも同じ |
| A3 | リンクの切れた行は一覧に `（リンクが切れている: <理由>）` を付けて残し、終了コード 1 | ファイルがタグの時点に無い・リポジトリの外・節が見出しに無い | spec-loop の `check_links` | 散文・表を消した試料で 1 と印。消さない同じ試料で 0（陽性対照） |
| A4 | 形に反する層では止める（4。何も出さない）——見出しが `ID,要約,リンク,区分,対象` でない・`区分` が語彙の外・`対象` が空・`要約` が空・どの列も改行を含む・`リンク` が符号化した改行を含む・形式の版が範囲（1 以上 2 未満）の外。profile に層 `規則` が無ければ 3。clone が見つからない・タグが無いは 4、引数の誤りは 2 | 層の表の各列・`profile.csv` の形式の版・clone の探し方 | 本体の検査と spec-loop の `read_layer`・`find_clone`・`resolve_tag` | 崩した試料ごとの終了コードと出力。崩さない試料で 0（陽性対照） |
| A5 | 読むだけ——clone と正本を変えない | spec-loop のスクリプトの読み込み（`__pycache__`）・git の操作 | `sys.dont_write_bytecode`・spec-loop の git は読むだけの操作 | 走らせた前後で clone の `git status --porcelain`・HEAD・`for-each-ref`、案件の根の全ファイル（中身まで）、写したプラグインに `__pycache__` が無いこと |
| A6 | 依存の向き——design-system の本体は screen-spec・platform-spec を読み込まず、spec-loop は変えない | 本体の読み込み・この周の差分 | 読み込むのは spec-loop の `external-profile.py` と同じ場所の `check-design-system.py` だけ | テストが本体の読み込み先を見る（screen-spec・platform-spec の名前を植えた陽性対照で落ちる）。spec-loop の差分は `git diff <base> -- plugins/spec-loop` が空 |
| A7 | 登録と版——`check-all.py`・`plugins.yml` にテストがあり、design-system の版が 3 種類で揃って上がる | 登録漏れ・版の据え置き | `test-check-all.py`・`check-plugin-versions.py`・`check-version-bump.py` | `check-all.py` が緑・PR 側の CI |

**1 パス目の指摘対応で広げた経路（手順 4 の「範囲を広げたら、受入基準も広げる」。既存の行は消さない）**:
A1 の破りうる経路に「作る側の表の検査が、原本の形式の版 1 の行の制約（改行を含めない）を守らない」を足す——守り方は `check-design-system.py` が規則の行のセルの改行を違反にし、生成器は違反なら作らない。証明は `test-check-design-system.py` の試料「規則のセルの改行: 1」と、`test-domain-rules.py` の本物の生成器で改行を含む規則の文が 1 で索引を作らないこと。
この検査は spec-loop の関門（`design-gate.py`）・`build-site.py`・`check-design-review.py` も読み込むので、改行を含む規則の行はそこでも違反（関門は 1）になる——形式の版 1 の索引に書けない行を承認させないための、意図した変化。
新たな未証明: なし。生成物の該当: なし（変わらず）。

組み合わせ（必須要件の掛け算）: A1〜A7 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（あれば）に渡す——4 つの受け渡し。

**この環境では証明できないもの（未証明）**: なし——Domain Checker が一覧を読んで実際に照合に使うか（spec-review の実走）は受入基準に無い（spec-review は正本の `CLAUDE.md` の照合先のパスを今のまま読む）。

**生成物の該当判定**: 生成物なし——この周はリポジトリの生成物（図の書き出し・`skill-metrics.py` の生成ブロック）に触れない。`build-outputs.py` の生成物はテストの一時ディレクトリでだけ作る。

**交絡**: 実験なし（テストの試料で判定する。陽性対照はテストの中に置く）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周。訊かず、/clear も案内しない）
- 実装のコミット: `d59795540ae2ae1258e98680381f166665620f10`（`check-all.py` 115 本——1 回目は件数の行が無く `check-plan-counts.py` だけ落ちた。足して 2 回目で緑）
- 1 パス目の指摘対応の起点: `d59795540ae2ae1258e98680381f166665620f10`（1 パス目の 2 つの関門に渡した時点の HEAD）
- Verifier 1 パス目: 起動（`dev-loop:dev-loop-verifier`・sonnet）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1605-verifier-1-20261129T215628Z.md`
- /code-review 1 パス目: 起動。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1605-code-review-1-20261129T215628Z.md`

```dev-loop-gates
周の base: 63acd0be2d9e196ceeadc1f73e4bc62ec20eed33
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 1 パス目の採否の表（下の「1 パス目の採否」） | 直す 3 件（CR1-1+CR1-2・CR1-6・CR1-10）・残課題 6 件 | 既定の線——「示せる」かつ「受入基準を破る」行だけ直す |
| H1〜H6（上の「推奨で決めた仕様の穴」） | 採った（推奨の値） | 上の表 |
| 層の名前を Issue の仮の `デザイン` にしない | 採った: 層の名前は #1619 が作っている `規則` のまま | 作る側がもう `規則` で作っており、Issue の名前は「仮に」 |
| `区分` が未決定の印のセル（作業中の版の索引）で 4 になる | 採った（止める） | 使う側が名指すのは `release-v<n>` のタグだけ（`outputs.md` の「使う側が読む時点」）。リリースのタグには未決定の印が無い（spec-loop の関門が止める） |

## 手順 8 の記録

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H1〜H6 の確認の Issue は親が立てる。起票の承認は不在のため訊いていない）

## 1 パス目の採否

Verifier 1 パス目: 反証 0 件（ただし「とくに見てほしいこと」の 5——docstring の変異の主張——は独立に当てず「未確認」）。/code-review 1 パス目: 指摘 10 件。

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR1-1 | 作る側（`check-design-system.py`・`build-outputs.py`）が規則の文の改行を通し、正しいリリースでも `domain-rules.py` が 4 で止まる | 示せる——直す前: 改行を含む規則で `build-outputs.py` が 0（scratchpad の `pc1605/demo.py before`）。直した後: 1 と「RUL-004 規則: 改行を含む」（`after`） | A1（作る側が原本の形と一致する）・A2（本物の生成器の索引から 0） | 直す |
| CR1-2 | A1 の照合が列名と語彙だけで、作る側が行の制約を守るかを見ない | 示せる（CR1-1 と同じ実物） | A1 | 直す（CR1-1 と一緒に——本物の生成器の試料に改行を含む規則で 1 を足した） |
| CR1-3 | 読み方のコマンドがタグのコミットと clone を指すことを試料が確かめない（`show HEAD` の変異が生き残る） | 示せる（変異が生き残る） | 無し——本体の振る舞いは正しい。試料の穴 | 残課題 |
| CR1-4 | A3 の「リポジトリの外」「節が見出しに無い」の試料が無い | 示せる（試料が無い。手で当てると振る舞いは正しい） | 無し——試料の穴 | 残課題 |
| CR1-5 | 改行の試料が 要約 の U+2028 だけ | 示せる（変異が生き残る） | 無し——本体はどの列も見ている。試料の穴 | 残課題 |
| CR1-6 | 名前・タグの形の誤りが 2 でなく 4 | 示せる——直す前: `a/b`・`a..b` で 4。直した後: 2 | A4（引数の誤りは 2） | 直す |
| CR1-7 | 規則が 0 行でも見出しだけの一覧を出して 0 | 示せる | 無し——受入基準に無い | 残課題 |
| CR1-8 | 参照の `<パス>` に `#節` や空白があると、前置きのコマンドにそのまま入れられない | 示せる（手で作った profile） | 無し——作る側の規則の行のリンクは節も空白も持たない（`rules.csv` を指す） | 残課題 |
| CR1-9 | CLAUDE.md の design-system の要約文（「いまは …」）に #1605 が入っていない | 示せる | 無し | 残課題 |
| CR1-10 | A2 は行ごとに `区分` を求めるが、行に区分が無い（節の見出しだけ） | 示せる——直す前: `RUL-001（対象: 全体）`。直した後: `RUL-001（原則・対象: 全体）` | A2 | 直す |
