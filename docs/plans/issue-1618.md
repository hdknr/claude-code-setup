# Issue #1618: design-system: init のスキルと書き込み・表の形の確定・機械の検査

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1618`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。
確認の Issue #1635・#1636・#1639・#1640・#1641・#1642 は閉じない・閉じるキーワードで指さない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: design-system を minor（スクリプト・スキル・雛形を足す。0.x なので minor。0.1.2 → 0.2.0）。spec-loop・dev-loop・screen-spec は触らない。
**マージの直前に上げ直すときは、main の先端の design-system の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` の 2 行）。

## 周の在り処

- ブランチ: `issue/1618-design-system-init-check`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1618`
- 起点: `0bda6a88`（`origin/main`）
- 周の base: `origin/main` → `0bda6a8832e6e303a1a210882ac74143935c0f67`

## 前の周から引き継ぐ前提

- #1620（PR #1638）: 関門 `design-gate.py` が `check-design-system.py <正本のディレクトリ> [--upto <n>] --spec-loop <根>` を子のプロセスで呼び、0 → 0・1/3 → 1・2 → 2・4 → 4 に読み替える。
  正本のディレクトリは正本の `CLAUDE.md` の `正本のディレクトリ: <名前>`（spec-loop の `merge-versions.py` の `canon_dir`）。design-system の spec-loop の下限は 0.143.0。
- #1617: spec-loop の `merge-versions.py` の `DESIGN_TABLES`（5 つの表・鍵・`部品の仕様` の連鎖）と `requirements/design/data/`。

## 変更範囲

触る:

- `plugins/design-system/scripts/check-design-system.py` — 新規。機械の検査（`references/review.md` の「機械の検査」）
- `plugins/design-system/scripts/write-design.py` — 新規。`init` のスキルが呼ぶ書き込み（`hint`・`init`）
- `plugins/design-system/skills/init/SKILL.md` — 新規。`/design-system:init`
- `plugins/design-system/templates/` — 新規。散文の雛形
- `plugins/design-system/references/tree.md` — 表の形の確定・設定の項目・決めたこと（モード・状態の足し方・基準の値）
- `plugins/design-system/references/review.md` — 機械の検査の確定（検査の名前・候補・`確かめ方` の `機械`）
- `plugins/design-system/references/spec-loop.md` — 既存の UI の棚卸しを決める・スクリプトが在ること
- `plugins/design-system/references/outputs.md` — モードを表でどう書くかが決まったことの指し先
- `plugins/design-system/README.md` — 中身の表・段 2 の状態
- `plugins/design-system/.claude-plugin/plugin.json` — 版・description
- `.claude-plugin/marketplace.json` — 版・description
- `scripts/test-check-design-system.py` — 新規
- `scripts/test-write-design.py` — 新規
- `scripts/test-design-gate.py` — 本物の design-system の写しが検査を持つようになったので、その試料（`sibling-real`）を「見つかって走る」に変える
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — design-system の項（スクリプト・スキル・テスト）
- `docs/plans/issue-1618.md`

触らない:

- spec-loop（`design-gate.py` を含む）——関門の呼び方は #1620 で決まっていて、この周はその呼ばれる側を作るだけ。spec-loop は design-system に依存しない
- screen-spec——語彙（項目の種類・`web-spa` の「誰が決めるか」）は写しを持ち、テストが突き合わせる（design-system は screen-spec を読み込まない）
- 生成物（索引・DTCG・描画キット）・サイト・判定役・引き渡し——#1619・#1611・#1621・#1622
- 既存の UI の棚卸しの道具——作らないと決める（下の H5）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）

## 複製の数

- 表の列・鍵の形・語彙・設定の項目: 原本 `references/tree.md`、写し `check-design-system.py` の定数（`write-design.py` は読み込む）。テストが突き合わせる——複製 2。
  分けない理由: 検査はスクリプト、決まりは人が読む原本（screen-spec の `tables.md` と `check-screens.py` と同じ形）。
- 機械の検査の名前（`確かめ方` の `機械:<検査>`）: 原本 `references/review.md`、写し `check-design-system.py`——複製 2（テストが突き合わせる）。
- screen-spec の語彙（項目の種類・`web-spa` の「誰が決めるか」の項目）: 写し 1（`check-design-system.py`）。テストが screen-spec の `check-screens.py` の定数と突き合わせる。
- spec-loop の見つけ方: screen-spec・platform-spec・spec-loop の `design-gate.py` に続く写し（プラグインをまたいで読み込めない前例のまま）。

## 推奨で決めた仕様の穴（線: 仕様の穴 = 推奨で決めて起票）

| # | 穴 | 選択肢 | 推奨（決めた値） | 理由 |
| --- | --- | --- | --- | --- |
| H1 | テーマ・モード（`tree.md` の「決めていないこと」） | (a) モードごとに列を足す (b) 鍵にモードを入れる（`<トークン>@<モード>` の行） (c) 表を分ける (d) この段では単一のモードだけ | (b)。モードは `settings.csv` の `モード`（`、` 区切り。最初が既定）で宣言し、既定でないモードの値だけを `<トークン>@<モード>` の行で書く | 見出し行は版の間で変えられない（列を足す (a) は後からモードを足せない）。鍵は spec-loop の登録（`DESIGN_TABLES`）の 1 列のまま変えずに済む。`@` は DTCG の名前の文字ではないので、生成器がモードごとのファイルに分けられる |
| H2 | `状態` の語彙を足す方法 | (a) `settings.csv` の `追加の状態`（`、` 区切り） (b) `components.csv` に列 (c) 語彙を決めない | (a) | 見出し行を変えない。足した状態は全部の部品で使える（部品ごとに絞る要は今のところ無い） |
| H3 | 機械の検査の基準の値（コントラスト比の閾値）の置き場所 | (a) `settings.csv` の項目 `コントラスト比の基準` (b) `rules.csv` に値の列 | (a)。1 以上 21 以下の数。無ければ、計算できる行があるとき基準を訊く候補を 1 件出す | `規則` は自由な文で、閾値は全体に 1 つ。規則の表に値の列を足すと、ほとんどの行で空の列になる |
| H4 | `確かめ方` が `機械` の規則と検査の結び方（`review.md` の「検査が見られない規則」） | (a) `機械:<検査の名前>`（検査の名前は検査が持つ一覧） (b) 規則ID を設定に書く (c) `機械` は全部候補 | (a)。名前は `コントラスト比`・`状態の行`・`キーボード操作`・`読み上げ`。素の `機械` と一覧に無い名前は候補（違反にしない） | 規則の文は自由で検査は文を読めない。結びつきを規則の行に置けば、規則を消すと結びつきも消える |
| H5 | 既存の UI の棚卸し（`spec-loop.md` の「決めていないこと」） | (a) 道具を作らず、spec-loop の `intake-code.py` で写して Q&A の質問の候補として起こす (b) 表の行の候補を起こす専用の道具 (c) やらない | (a) | 表の値を決めるのは決定者で、Q&A を通して表に反映する（req-loop）。`intake-code.py` の `rows` は回答待ちの Q&A の行を足す形で、デザインの質問にもそのまま使える |
| H6 | `init` が置く散文の雛形 | (a) `principles.md`（原則の説明）だけ (b) 部品・パターンの雛形も | (a) | 部品・パターンの頁（`<ID>.md`）は部品を足すときに置く（足すスキルは無い——この段の範囲の外）。原則はどのデザインシステムにも要る |
| H7 | 鍵の数字の桁 | (a) 3 桁以上（`CMP-001`） (b) 任意 | (a) | screen-spec の画面ID（`S-001`）と同じ。`CMP-1` と `CMP-001` を別の鍵にしない |
| H8 | `種類` と値の形を見る範囲 | (a) 単純な型（`color`・`dimension`・`duration`・`number`・`fontWeight`・`fontFamily`・`cubicBezier`）の形を見て、合成の型（`border`・`shadow`・`typography`・`transition`・`gradient`・`strokeStyle`）は空でないことだけ (b) 合成の型も CSV の文字列の形を決めて見る | (a)。色は `#RGB`・`#RRGGBB`・`#RGBA`・`#RRGGBBAA`、寸法は `px`・`rem`、時間は `ms`・`s` | 合成の型を 1 つのセルに書く形はまだ誰も使っていない（生成物の #1619 で DTCG に書くときに決める） |

## verify の受入基準

### 不変条件

| # | 不変条件 |
| --- | --- |
| A1 | `init` は作業中の版（いちばん大きい `v<n>`）の `requirements/design/` に、`settings.csv`（`名前`・`表示名`、渡せば `モード`）・5 つの表（見出し行だけ。列は `tree.md`）・散文の雛形だけを書き、ほかを書かない（Q&A 表を書かない・番号を振らない） |
| A2 | `init` は書けないとき 1 つも書かない——置き済み（重ねた全体か作業中の版に、5 つの表・`settings.csv`・雛形のどれかが在る）・版が無い（3）、引数の誤り（`名前` の形・空の `表示名`・モードの形。2）、spec-loop が無い・範囲の外（4）、重ね合わせが決まりに反する（1） |
| A3 | `init` の直後の正本に、検査が 0 を返す。spec-loop の関門（`design-gate.py`）も、隣に本物の design-system があれば 0 を返す |
| A4 | 検査の終了コードは `review.md` の形——0 通る（デザインの表が無いときも 0）・1 違反・2 判定していない・3 違反は無いが未決定の印か必須の欄の空・4 検査の前に止めた。1 は 3 より強い |
| A5 | 違反（1）にするもの: 表の形（5 つが揃っていない・見出し行・鍵の形・語彙・設定の項目と値）、`根拠` に Q&A の番号も規則ID も無い・指す Q&A が Q&A 表に無い・指す規則ID が無い、トークンの別名の行き先が無い・循環・別名の先と `種類` が違う・`種類` と値の形が合わない、モードの行の元・モードが無い、部品の仕様の `部品ID`・トークンの列が指す先が無い・`文字色`・`背景色` が色でない・同じ部品・バリエーション・状態の行が 2 つ、パターンの `使う部品` が無い、規則の `対象` が無い、散文の `<ID>.md` の ID が表に無い、`名前` を版の途中で変えた |
| A6 | 候補（終了コードを変えない `起票の候補: ` の行）にするもの: コントラスト比が基準を下回る行・基準が無いときに基準を訊く 1 件、部品に `フォーカス`・`無効` の行が無い、`キーボード操作`・`読み上げ` が空、どの部品の仕様からも参照されない `部品` の層のトークン、どのパターンからも使われない部品、検査の見られない `機械` の規則、Q&A の番号の無い未決定の印 |
| A7 | 表のセル・設定・散文の未決定の印（spec-loop の `find_markers`）は 3。印のあるセルは値の決まりに当てない |
| A8 | 検査はファイルを 1 つも書かない（`__pycache__` も）。Q&A の番号を振らない |
| A9 | spec-loop の見つけ方（引数・`DESIGN_SYSTEM_SPEC_LOOP`・隣・キャッシュの記録）と版の範囲（0.143.0 以上 1.0.0 未満）——名指しが spec-loop でなければほかを探さずに 4、範囲の外は 4 |
| A10 | スクリプトの定数（列・鍵の形・語彙・設定の項目・検査の名前・spec-loop の版の範囲と環境変数）が `references/` の原本と一致し、screen-spec の語彙の写しが screen-spec の定数と一致する（テストが崩すと落ちることも見る） |
| A11 | 決めたこと（H1〜H5）が原本に書かれ、`tree.md`・`spec-loop.md` の「決めていないこと」から外れている。原本の文がスクリプトの振る舞いと食い違わない |
| A12 | 版が 3 箇所で揃い（`plugin.json`・`marketplace.json`・`SKILL.md`）、description が JSON 2 箇所で揃う。新しいテストが `check-all.py` と CI に登録されている |
| A13 | コントラスト比の計算: 任意の 2 色について、対称・1 以上 21 以下・同じ色は 1・黒と白は 21（プロパティテスト。下の表） |
| A14 | spec-loop・dev-loop・screen-spec のファイルを変えない（spec-loop は design-system に依存しない） |

### 経路（不変条件を破りうる入口）

| 入口 | 掛かる不変条件 | どう守るか |
| --- | --- | --- |
| `write-design.py init`（CLI を直に） | A1・A2 | 書く前に全部を決め、1 つずつ一時のファイルから置き換える。置き済み・版・引数・spec-loop・重ね合わせを書く前に見る |
| `write-design.py hint` | A1（何も書かない） | 読むだけ |
| `/design-system:init` のスキル | A1・A2・A3 | 書くのはスクリプトだけ。スクリプトが 0 以外なら止まる。書いた後に検査を走らせる |
| `check-design-system.py`（CLI を直に。人・スキル） | A4〜A9 | 終了コードの決め方は `Report.code`。spec-loop を先に見つける |
| `design-gate.py` から子のプロセスで | A3・A4・A9 | 引数の形（`<正本のディレクトリ> --spec-loop <根> [--upto <n>]`）を受ける。`--upto` を版の重ね合わせに渡す |
| `--upto` で前の版の時点 | A4・A5 | spec-loop の `merge(docs, upto)` に渡す。`名前` の変更の検査も `upto` までの版だけを見る |
| v2 以降で行を足す・変える・`removed.csv` で消す | A5 | 重ね合わせは spec-loop の `merge`。消した部品を指す仕様の行は spec-loop の連鎖で消え、パターン・規則の参照は検査が見る |
| プラグインのキャッシュの形（`installed_plugins.json`） | A9 | `check-screens.py` と同じ読み方の写し |
| `python3 -I`・`-OO` で走らせる | A4・A8 | `sys.dont_write_bytecode`・docstring が無くても使い方を出せる |

### 証明できないもの（未証明）

- 本物のプラグインのキャッシュの形が変わったとき——1 つの実測の形に合わせて読む（screen-spec と同じ限界）。
- 実際のデザインの担当者が `init` のスキルで値を決める流れ（`AskUserQuestion` の対話）——スキルの文面は関門が読むだけで、走らせていない。

### 生成物

生成物なし——設計ドキュメント §8.2 の生成ブロックは dev-loop の `SKILL.md` から作るもので、この周は dev-loop を触らない。図（drawio）も触らない。

プロパティテスト: あり

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| A13 | 数値の境界 | 任意の 2 色 a・b について `ratio(a,b) == ratio(b,a)`、`1 <= ratio <= 21`、`ratio(a,a) == 1`、黒と白は 21、明るさが同じ向きに離れるほど比は下がらない | `test_contrast_A13` | 無い（Python の Hypothesis が依存の定義（`pyproject.toml`）にも lockfile（`uv.lock`）にも無い）／代替: 標準ライブラリの `random` で生成した入力の例のテスト（`test_contrast_A13`）／理由: このリポジトリのテストは標準ライブラリだけで書く（`CLAUDE.md` の `scripts/`）。依存を足すのは Issue が頼んでいない | 1 回 2000 組・seed は毎回変え、出力に出す・生成器は 0〜255 の整数 3 つ組の全域と端の 6 色（黒・白・原色・灰）。16 進の読み方は 3 桁と 6 桁の等価だけ（V1-R2 で記録を実物に合わせた） |

受入基準に足す行: 表の各行について、ライブラリがあれば、プロパティテストが、性質を破る変異で反例を出して落ちる（Verifier が示す）／無ければ、代替の例のテストが、同じ変異で落ちる。この周は無い側の分岐（上の記録）。

差分テスト: なし（新しい検査と書き込みを足す周で、受入基準に「振る舞いを変えない」を持たない。`test-design-gate.py` の試料の変更は関門の振る舞いを変えない——偽物で当てる試料は残す）

## 未解決の判断・確認待ち事項

- H1〜H8 は推奨で決めた（PR コメントと上の表。確認の Issue は親が立てる）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）。
- 実装の歯止め: `check-all.py`（run-serial 越し）で 111 本のうち 108 本が緑・3 本が赤。`check-skill-pointers.py`・`check-plan-counts.py` は指し先と件数の行を直して `54847b0d` で個別に緑。
  `test-intake-code.py` の赤は「このリポジトリの作業ツリーを変えていない」——**回している間に著者が作業ツリーの文書を直したため**（交絡。テストが実リポジトリの `git status` を前後で比べる）。
  作業ツリーを触らずに単独で回し直して緑（試料 37 件・変異 46 件）。
- 1 パス目: Verifier と `/code-review` に渡す。1 パス目の指摘対応の起点: `54847b0d120760335d07a01aaacfef0446be7d79`（1 パス目の関門に渡す時点の成果物の HEAD。この後の計画ファイルだけのコミットを関門に渡す）
  - Verifier 1: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1618/gate-1618-verifier-1-20261129T112722Z.md`
  - `/code-review` 1: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1618/gate-1618-code-review-1-20261129T112722Z.md`
- 1 パス目の結果: Verifier 反証 3 件・`/code-review` 指摘 10 件（採否は下の表。直す 7 件の 1 パス目の対応——V1-R1 と CR1-1 は同じ）。指摘対応 `d26900ba`（直す前に赤・直した後に緑の試料と変異を足した）。`check-all.py` 緑（26 本を回し、85 本は CACHED）
- 割り目（手順 6・2 パス目の前）: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2）と手順 6 の 2 パス目（`/code-review` 2）の両方
- 2 パス目: Verifier と `/code-review` に `d26900ba` の後の計画ファイルだけのコミットを渡す。base は同じ `0bda6a88`
  - Verifier 2: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1618/gate-1618-verifier-2-20261129T115638Z.md`
  - `/code-review` 2: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1618/gate-1618-code-review-2-20261129T115638Z.md`
- 2 パス目の結果: Verifier 反証 3 件・`/code-review` 指摘 7 件（採否は下の表。直す 3 件の 2 パス目の対応——V2-R1 と CR2-1、V2-R3 と CR2-2 は同じ）
- 狭いパス: 2 パス目の指摘対応の起点 `42ae2b959d09b22efc280d3c1ee9e3582fd26916`（指摘対応に入る直前の HEAD）・終点 `2f588f2c8514819f4a0f8fbb9b152a9e4d180033`（指摘対応のコミット）。
  `check-all.py` は件数の行の重なり（計画ファイル）を直して緑（ほかは CACHED か緑）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1618/gate-1618-narrow-1-20261129T121723Z.md`
- 狭いパスの結果: 反証 1 件（N-F1。下の表）。N-F1 はこの周の受入基準 A1 を破る（`.gitkeep` だけの `requirements/design/` で `init` が書かない）ので、
  `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）` の線の「満たしていない受入基準は、推奨を決める前にまず周が直す」に従い、周が直して 1 回だけ当て直す。
  当て直しの起点 `2a025e758a79cc241c3a313d0d996e0a5d774b71`（直す前の HEAD）・終点 `159ffd60981862c8fa00d0321046931d4e8dd0d4`（直しのコミット）。`check-all.py` 緑（CACHED を除いて全部緑）。
  陽性対照（N-F1 を示したのと同じ入力——`.gitkeep`・`.DS_Store` だけの `requirements/design/` に `init`）: `bash <scratchpad>/1618/pc-nf1.sh <SHA>` が、起点 `2a025e75` で `init` 3（「置き済み——… .DS_Store、… .gitkeep」）、終点 `159ffd60` で `init` 0・直後の検査 0。
  当て直しの報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1618/gate-1618-redo-1-20261129T122535Z.md`

```dev-loop-gates
周の base: 0bda6a8832e6e303a1a210882ac74143935c0f67
関門: Verifier 1 f78f3b51369f81318b843fad004f6ac4c373209b 反証=3
関門: /code-review 1 f78f3b51369f81318b843fad004f6ac4c373209b 指摘=10
関門: Verifier 2 42ae2b959d09b22efc280d3c1ee9e3582fd26916 反証=3
関門: /code-review 2 42ae2b959d09b22efc280d3c1ee9e3582fd26916 指摘=7
関門: 狭いパス 42ae2b959d09b22efc280d3c1ee9e3582fd26916 2f588f2c8514819f4a0f8fbb9b152a9e4d180033 反証=1
```

## 既知の限界・決着済みの論点

直す線は既定——「示せる」かつ「破る受入基準がある」行だけ直す。

### 1 パス目（Verifier 反証 3 件・`/code-review` 指摘 10 件）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1-R1 / CR1-1 | `init` が OS の書き込みの拒否で途中まで書いて残す（5 つの表が残り、次の `init` は置き済みの 3）。「書いていない」とも言う | 示せる——`requirements/design/` を 555・`data/` を書ける形で `init` → 表 5 つが残る（Verifier・/code-review とも再現） | A2 | 直す——途中で失敗したら置いた分を戻して 3（戻せなければ残ったものを名指して 2） |
| V1-R2 | コントラスト比の性質のテストが、性質を保ったまま式を壊す変異（`s / 12.0`・`#RGBA` を読まない）を通す。計画の生成器の説明（16 進の全域）が実際（整数 3 つ組）とずれる | 示せる（変異が緑のまま） | 無し（A13 の性質はどれも保たれる。本体の値は正しい） | 残課題——落とした主張（暗部の区間と `#RGBA` の読み方は性質のテストの外）として PR コメントに名指す。計画の生成器の説明は記録を直す |
| V1-R3 | 雛形の `N/A。まだ書いていない` は印ではないので、原則が未記入のまま検査・関門が 0 | 示せる（init 直後に 0） | 無し（A3 は init の直後に 0 を求める） | 残課題 |
| CR1-2 | `init` が印に当たる名前・表示名（`todo-ds`・`TODO App`）を受け、直後の検査が 3・関門が 1 | 示せる——`init --name todo-ds --display-name "Todo DS"` → 検査 3・関門 1（/code-review が再現） | A3 | 直す——名前・表示名・モードが spec-loop の未決定の印か Q&A の番号の形に当たれば 2 で何も書かない |
| CR1-3 | デザインの表が無いのに重ね合わせの問題（表と関係ない `qa.csv`・版が無い）で検査が 1 | 示せる——`qa.csv` だけ壊れた正本で 1（/code-review が再現） | A4（表が無ければ 0） | 直す——重ね合わせの前に、版のディレクトリに表が在るかを関門と同じ形で見る |
| CR1-4 | `モード`・`追加の状態` が未決定だと、それに頼る行（モードの行・足した状態の行）が違反（1）になる | 示せる——`モード,未定（Q-002）` と `color.white@ダーク` で 1（/code-review が再現） | A7・A4 | 直す——設定の値が未決定のときは、それに頼る行の値の決まりを当てない（3 のまま） |
| CR1-5 | 引数の形の検査が、版・spec-loop・重ね合わせの後（版の無い正本に `--name BAD` で 3） | 示せる | 無し（どちらの理由でも何も書かない。理由が 2 つ重なったときの順は A2 が決めていない） | 残課題 |
| CR1-6 | テストの突き合わせが鍵の頭・桁・基準の範囲・モードの名前の禁止の文字を原本と比べていない | 示せる——`tree.md` の `PAT-` を崩しても `test_copies` が緑 | A10（鍵の形） | 直す——鍵の頭と桁・基準の範囲・モードの名前の禁止の文字を原本から読んで比べ、崩す陽性対照を足す |
| CR1-7 | 「基準が無い」の候補が、基準が未決定・形の違反のときにも出る。件数が行 × モード | 示せる——`コントラスト比の基準,22` で違反と並んで候補が出る | A6（基準が無いときに 1 件） | 直す——項目が無いときだけ出し、数えるのは計算できた行 |
| CR1-8 | 改行を含むセルの候補の行が割れ、関門の写しの 2 行目から先が候補として読まれない | 示せる（試料） | A6（候補は `起票の候補: ` の行で出す） | 直す——出力の行の改行を `⏎` にする |
| CR1-9 | `write-design.py` が読み込みの失敗（検査のスクリプトが無い）でトレースバックの 1 | 示せる（壊れたキャッシュ） | 無し（壊れた導入。受入基準の経路ではない） | 残課題 |
| CR1-10 | `v01/` だけの正本で `init` が 1 でなく 3 | 示せない（走らせていない） | 無し | 残課題 |
### 2 パス目（Verifier 反証 3 件・`/code-review` 指摘 7 件）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V2-R1 / CR2-1 | 戻しが、失敗したそのファイルの一時ファイル（`.settings.csv.write-design`）を既にあるディレクトリに残し、「何も置いていない」と言う | 示せる——既にある `requirements/design/` に `chflags uappnd`（一時ファイルは作れるが rename が EPERM）で `init` → 3 で一時ファイルが残る（/code-review が再現。Verifier は `Path.replace` を差し替えて再現） | A2 | 直す——書いている途中のファイルの一時ファイルも戻しで消し、消せなければ名指して 2 |
| V2-R2 | 戻しのテストが 1 試料だけで、ディレクトリを比べず、作ったディレクトリを消す・戻しきれないときの 2 を押さえていない（独立の変異 6 本が素通り） | 示せる（変異が緑のまま。実装は当たっている——Verifier の手当てで確かめた） | 無し（本体の振る舞いは A2 を満たす。テストの厚さは受入基準ではない） | 残課題——ただし V2-R1 の直しの試料で、ディレクトリまで比べる形と、作ったディレクトリを戻す試料と、rename の失敗の試料を足す（一部を覆う） |
| V2-R3 / CR2-2 | `コントラスト比の基準,`（空の値）だと違反にも基準を訊く候補にもならない（CR1-7 の直しが作った） | 示せる——空の値の試料で 0・候補 0 件、行を消すと候補 1 件（両方が再現） | A6 | 直す——項目を書いたと読むのは、値が空でないか未決定の印のときだけ |
| CR2-3 | `requirements/design/` に前から散文（`CMP-001.md`）がある正本で、`init` が 0 で終わり、直後の検査が 1 | 示せる——`CMP-001.md` だけの正本で `init` 0・検査 1（/code-review が再現） | A3 | 直す——作業中の版か重ねた全体の `requirements/design/` にファイルが 1 つでもあれば置き済みとして 3 |
| CR2-4 | 部品の仕様の `状態` が未決定だと、同じ件を「状態 フォーカス の行が無い」の候補にも出す（参照されないトークンも同じ形） | 示せる（試料） | 無し（候補が重なるだけ。A6 は候補を出すことを求め、重なりを禁じていない） | 残課題 |
| CR2-5 | `init` の Q&A の番号の形の拒否が、語の途中（`IQ-100 Studio`）にも当たる（検査の側は前を見る） | 示せる | 無し（拒むのは書かない側で、A3 は破れない） | 残課題 |
| CR2-6 | `確かめ方` の全角のコロン（`機械：コントラスト比`）が候補でなく違反 | 示せる | 無し（決まった形の外の値は違反——A5 の語彙） | 残課題 |
| CR2-7 | OSError でない例外では戻しが走らず、表が残ったまま 2・「書いていない」 | 示せない（コードを読んでの判断。当てていない） | 無し | 残課題 |

### 狭いパス（反証 1 件）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| N-F1 | CR2-3 の直しが、隠しファイル（`.gitkeep`・`.DS_Store`）だけの `requirements/design/` も置き済みと数え、`init` が 3 で書かない。検査はそれらを読まないので害（直後の検査が 1）が無い。直しの起点（`42ae2b95`）では通っていた——後退を示す | 示せる——`.gitkeep` だけの正本で `init` が「置き済み——…/.gitkeep」の 3（狭いパスの Verifier が再現）。`.gitkeep` は git で空のディレクトリを残すふつうの形 | A1（書くべきときに書かない）。後退（直しの起点で通り、終点で落ちる） | 振り分け: 直す（この周の受入基準を破る・利用者に見える誤り）。線のとおり周が直す——置き済みに数えるのは、対象のほかは検査が読む散文（`requirements/design/` の下の `.md`）だけにする。陽性対照と 1 回の当て直しで示す |

| 観察（Verifier） | 部品の `名前` の「版をまたいで変えない」を検査が見ない・候補の文面（読み上げの空でもキーボード操作に触れる）・空の環境変数を未設定と扱うことが原本に無い | 示せる（文面） | 無し（A11 は検査が主張する振る舞いと原本の食い違い。部品の名前の規則は検査を主張していない） | 残課題 |

## 手順 8 の記録

- この周の起票: 0 件（不在の周——推奨で決めた仕様の穴の確認の Issue は親が立てる。周の中で起票した Issue は無い）
