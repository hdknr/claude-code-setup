# Issue #1813 — screen-spec: モックの外で「見ている利用者」を切り替え、出さない項目と遷移を隠す

**不在の周である**——cruise（親 Issue #1816）の子として回す。出所: `/dev-loop:cruise 1816 --absent` の起動（2026-12-02T04:14:30Z）の再開（2026-12-03）。
確かめた線（台帳 `issue-1816`。出所: 利用者の確認（起動時・2026-12-02T04:14:30Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1813 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。依存先 #1812（PR #1839）はマージ済み（main `9bc34b1b`。screen-spec 0.23.0）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/check-screens.py`
- `plugins/screen-spec/scripts/build-mock.py`
- `plugins/screen-spec/scripts/mkdocs-pages.py`
- `plugins/screen-spec/scripts/write-screens.py`
- `plugins/screen-spec/references/tables.md`
- `plugins/screen-spec/references/mock.md`
- `plugins/screen-spec/references/mkdocs.md`
- `plugins/screen-spec/references/profiles.md`
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `plugins/screen-spec/skills/init/SKILL.md`
- `plugins/screen-spec/skills/add/SKILL.md`
- `scripts/test-build-mock-viewer.py`
- `scripts/test-check-screens.py`
- `scripts/test-write-screens.py`
- `scripts/test-design-system-template.py`
- `scripts/test-build-mock-inputs.py`
- `scripts/check-all.py`
- `.github/workflows/plugins.yml`
- `CLAUDE.md`
- `docs/plans/issue-1813.md`

触らない:

- spec-loop——権限一覧（`roles.csv`）の形と検査は spec-loop の `check-design-csv.py` のまま。見出し行を版の間で変えない決まり（#1105）も変えない
- `plugin.json`・`marketplace.json` の description
- `scripts/test-build-mock.py`・`test-build-mock-design.py`・`test-build-mock-samples.py`・`test-build-mock-failures.py`・`test-build-mock-frame.py`・`test-build-mock-reveal.py`——今の試料は隠すものの無い案件として前の振る舞いを見る

（`test-write-screens.py`・`test-design-system-template.py` は `init` の新しい見出し行が列を持つことに合わせて試料を直した。`test-build-mock-inputs.py` は埋め込む列の並びの最後が `出す利用者` になったので、原本との突き合わせと変異の文字列を直した。）

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/tables.md`（列と検査）と `references/mock.md`（モックの描き方）の 1 箇所ずつ。本体の定数はその写しで、テストが突き合わせる。権限一覧の読み方は `check-screens.py` の `role_matrix` の 1 箇所で、モックはそれを読む（写さない）。
分けない理由: ほかの箇所は指すだけで、列挙を持たない。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

- **(a) 表示の条件の持ち方**——**推奨（採った値）: 項目の表の任意の列 `出す利用者`（権限一覧の見出しのロールを `、` で区切る。空はだれにも見せる）＋遷移は既存の `操作` × 権限一覧の `不可`**。
  置き場所は core の列と入力の形・選択肢の組の後ろ。任意の列の組（`OPTIONAL_GROUPS`）は組ごとに置いても置かなくてもよい。——確認の Issue #1841（2026-12-03 に利用者が推奨のまま承認して閉じた。親の連絡）。
- **(b) ロールでない状態（テナントの状態など）**——**推奨（採った値）: 入れない**。切り替えに並ぶのは権限一覧のロールだけ。——確認の Issue #1842（同じく推奨のまま承認して閉じた）。
- **既にある見出し行の扱い**——#1812 と同じく #1835 の推奨（後から足す道を作らない。列は `init` が新しい見出し行に入れる）に揃える。外部の profile が同じ名前の列を足していれば `init` だけ 4、検査はその列を外部の profile の列と読む。

### 周で決める内部の名前・振る舞い（spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- **検査**（列を持つ案件だけ。印のあるセルは当てない）: 空の要素・同じ要素・権限一覧の見出しのロールに無い利用者・権限一覧が無いのに書いた利用者を違反。見出しのロール名に未決定の印があって決められない利用者は警告。
- **隠すもの**（ロールごと）: `出す利用者` がそのロールを挙げない項目・隠した一覧の一覧の列・`操作` がそのロールに `不可` の遷移・隠した項目をきっかけにする遷移・遷移が全部隠れたボタン（遷移がもとから無いボタンは隠さない）。外枠のメニューの項目は、その項目名の項目がどの画面でも隠れれば外す。
- **埋め込む条件（「指定」の意味）**: 権限一覧にロールがあり、どれかのロールに隠すものがあるときだけ `viewers` を埋め込み、道具の帯に選びを、埋め込んだ表の直後に描き方の JS を足す。ほかは前と同じバイト（列が無くても `不可` があれば遷移を隠す）。
- **描き方**: 選びは道具の帯（`#stage` の外）。選ぶと `?viewer=<ロール>` を付けて開き直す。JS は埋め込んだ JSON から隠すものを外して書き戻す——後ろの描き方（汎用・失敗・入力の形・出すまとまり・外枠）は全部、書き戻した表を読むので変えない。画面だけで開くリンクは `?view=app&viewer=<ロール>`。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

screen-spec を minor で上げる（0.23.0 → 0.24.0。能力の追加）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add` の 2 本）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。
取り込んだ後に、並行する周が同じ名前（`VIEWER_COLUMN`・`OPTIONAL_GROUPS`・`RoleMatrix`・`role_matrix`・`VIEWER_APP`・`viewers`・`viewer-picker`・`data-viewer`・`test-build-mock-viewer.py`）を足していないかを見る。

## 受入基準（不変条件 × 経路）

入口は、検査（`check-screens.py`）・モック（`build-mock.py` の CLI と MkDocs のフック——どちらも `build`）・サイトの仕様書の節（`mkdocs-pages.py`）・`init`／`add`（`write-screens.py`）の 4 つと、
見出し行の形（列あり・列なし・入力の形の組と両方・profile `web-spa`・外部の profile・デザインシステム）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 見ている利用者を選ぶと、そのロールに出さない項目が隠れ、分岐の欄にそのロールの遷移だけが出る | 選び直し・`?viewer=`・`?view=app`・画面だけのリンク・一覧の列・ボタン・未定のセル・一覧に無い値・外枠のメニュー | 描き方の JS と `viewers_of`。`--browser` で開いて見る。CI で埋め込みと変異 |
| A2 | 選ばない（既定）ときは、前と同じに全部が出る | 選ばない・一覧に無い値 | `--browser` |
| A3 | 一覧に無い利用者を名指す行を、検査が名指す（陽性対照: 一覧の利用者なら通る） | 無いロール・操作の名前・権限一覧が無い・空の要素・同じ要素・未定の見出し | `test-check-screens.py` の試料と変異 |
| A4 | 隠すものの無い既存の正本は、検査もモックも前と同じ結果（モックは同じバイト）で、既存の見出し行も通る | 検査の全部の試料・CLI（`test-build-mock.py` の試料）・MkDocs のフック・デザインシステム・見本・失敗・外枠・入力の形・出すまとまりの案件 | 埋め込む条件。差分テスト（下の「差分テスト」） |
| A5 | 列を持つ表と持たない表の両方が、検査・モック・`add`・サイトの節で通る（入力の形の組と両方・片方） | profile `未設定`・`web-spa`・外部の profile（同じ名前の列を足す） | 各テストの試料 |
| A6 | 本体の定数（列・問い合わせ・印・文言）が `references/tables.md`・`mock.md` と一致し、崩すと落ちる | references の書き換え | `test-check-screens.py`・`test-build-mock-viewer.py` の突き合わせと崩し |
| A7 | `init` の新しい見出し行に列が入り、外部の profile が同じ名前を足せば `init` が 4 | `init` | `test-write-screens.py` |
| A8 | MkDocs のサイトのモックでも同じに埋め込まれ、節 3 の `種類` の後ろに列が出る | MkDocs のフック | `test-build-mock-viewer.py` のフックの試料 |
| A9 | 版が 3 種類で 0.24.0・指し先が実在する・新しいテストが `check-all.py` と CI に登録されている | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py`・`test-check-all.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方。`<select>` を利用者がマウスで選ぶ操作（`--browser` は値を変えて `change` を送る）。MkDocs の本物の `mkdocs build` でのサイトのモックの振る舞いは、フックが作ったファイルが CLI と同じ `build` の出力であるところまで。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し。

プロパティテスト: なし（入力の空間は「ロール × 項目の `出す利用者`（空・印・挙げる・挙げない）× 遷移の `操作`（空・可・不可・印）× 項目の種類（一覧・一覧の列・ボタン）」で、境目の例で尽くせる。等価性の型の不変条件は A4 で、旧い実装との比較——差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A4「隠すものの無い正本はモックが前と同じバイト」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `9bc34b1b97bbb25f75f87323d9521c2556c7f753` の木（`git archive` で取り出す） |
| 新 | `b09f3179`（実装のコミット） |
| 入力の出どころ | #1812 の周と同じ道具（`test-build-mock.py` の `CASES` のうち git の正本で引数なし・0 で終わる試料・`test-build-mock-failures.py`・`test-build-mock-frame.py`・`test-build-mock-inputs.py` の `project_files()`・見本・描画キット）に、`test-build-mock-reveal.py` の `project_files()`（出すまとまりを持つ案件と列が空の案件）を足したもの——どれも項目の表に `出す利用者` を持たず、権限一覧に `不可` が無い |
| 正規化した項目 | 写したプラグインの根の絶対パス・`screen-spec 0.23.0`／`0.24.0` の印 |
| 結果 | 同じ 20 件・違う 0 件（`check-screens.py` の出力と終了コード・`build-mock.py` のモックのバイトと出力）。陽性対照: 新の側の見ている利用者の描き方を隠すものが無くても載せる変異（`--mutate`）で 20 件とも違う。道具と出力は scratchpad の `difftest-1813/`（`difftest.py`・`run.txt`・`run-mut.txt`）。描画キットで描く案件は試料に入れていない（`test-build-mock-design.py` の試料は権限一覧に `不可` を持たず、隠すものの無い案件として緑） |
| 回した場所 | 手元の macOS（リポジトリの外の scratchpad の `difftest-1813/`） |

### 承認済みの変更の一覧

承認済みの変更: `init` が置く `screen-items.csv` の見出し行に `出す利用者` が入る（受入基準 A7。差分テストの試料は `init` を通らない）
承認済みの変更: 列を持たない既存の正本でも、権限一覧（`roles.csv`）に `不可` があり遷移の `操作` がその行を名指せば、モックに見ている利用者の選び・描き方・`viewers` が足される（「決めたこと」の (b) と試料 `denied-only`。隠すものが在るので A4 の「隠すものの無い案件」には入らない。差分テストの試料は `不可` の無い権限一覧に絞ってある。1 パス目の /code-review の指摘 3 で書き足した）

## 未解決の判断・確認待ち事項

- 上の「仕様の穴」の (a)・(b)——確認の Issue #1841・#1842。どちらも 2026-12-03 に利用者が推奨のまま承認して閉じた（親の連絡）
- 既にある見出し行の扱いは #1835 に揃える（#1835 は閉じない）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1813-mock-viewer-switch`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1813`・起点 `9bc34b1b`・base `9bc34b1b97bbb25f75f87323d9521c2556c7f753`（参照 `origin/main`）
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡を潰した手順: 差分テストの陽性対照。ほかに実験なし
- 1 パス目（終点 `eb34ddff`）: Verifier 反証 2 件・/code-review 指摘 3 件（/code-review は `git log 9bc34b1b..eb34ddff` の 2 コミットを読んだと貼った——範囲は合う）。
  - 指摘 1（両方）読めない権限一覧（UTF-8 でない `roles.csv`）でモックを作らなくなった（A4 の後退）——**直す**。`build` で `Unreadable` を受けて警告し、切り替えを載せずに作る。試料 `unreadable` と変異「読めない権限一覧でモックを止める」
  - 指摘 2（両方）`viewer_menu` の照らし方が `frame_menu` と違う（空白を外さない・外枠を描かない画面の項目も数える）——**直す**。`frame_screens` と前後の空白を外す照らし方に揃える。試料 `menu`（空白・ダイアログ・残る陽性対照）と変異 2 件
  - 指摘 3（/code-review）`不可` だけの既存の正本でバイトが変わる形が承認済みの変更の一覧に無い——**直す**（一覧に書き足した。振る舞いは変えない）
  - Verifier の周辺の点: ロール名が `constructor` などの Object の継承名だと `VIEWER_APP` の引き方が落ちる——**記録だけ**（実際の利用でまず起きない形——権限一覧の見出しのロール名に JavaScript の継承名を置く案件は無い）
  - Verifier は自分の待ちを止める `pkill` で親の待ちも止めた（申告あり。check-all には触れていない）。親は viewer のテストを投げ直した
  - check-all（1 パス目の前に投げた回）: 127 本・失敗 1（`test-intake-code.py` の「このリポジトリの作業ツリーを変えていない」——回している間に著者が作業ツリーを直したため。直しのコミットの後に回し直す）
- 2 パス目（終点 `42f31081`）: Verifier 反証 0 件（軽い指摘 1）・/code-review 指摘 1 件（範囲 `9bc34b1b..42f31081` の 3 コミットを読んだと貼った）。
  - /code-review: ある画面でだけ隠れる外枠の項目が、その画面で欠けた印の枠になる（`b09f3179` から）——**記録だけ**（決着表。実際の利用でまず起きない形）。振る舞いを原本 `mock.md` と docstring の「守らないもの」に書いた（`FRAME_APP` を変えると外枠を持つ全部の案件のバイトが変わる——A4）
  - Verifier（軽い指摘）: 読めない権限一覧で止めずに警告する振る舞いが原本と docstring に無い——**直す**（`mock.md` の「見ている利用者」と終了コードの表、docstring に書いた）
- 狭いパス（`42f31081..a9119a27`）: Verifier 反証 0 件
- check-all（`a9119a27`・clean な木）: 127 本・失敗 0（35 本を回し 92 本は CACHED。その前の `42f31081` の回も失敗 0。最初の回の `test-intake-code.py` の赤は、回している間に著者が作業ツリーを直したため——clean な木の回で緑）
- PR #1843（head `3246532b` で PR 側の CI 23 pass・1 skipping（deploy））。PR の前の 1 行の検査（前提・依存・仕様への戻し・形式検査）は全部 0
- 再開点: PR を出して CI が通った。マージは親が受け持つ（cruise の周）

```dev-loop-gates
周の base: 9bc34b1b97bbb25f75f87323d9521c2556c7f753
関門: Verifier 1 eb34ddff 反証=2
関門: /code-review 1 eb34ddff 指摘=3
関門: Verifier 2 42f31081 反証=0
関門: /code-review 2 42f31081 指摘=1
関門: 狭いパス 42f31081 a9119a27 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
受入基準: A9 満たす
受入基準: X1 満たす
マージの反映: ドキュメントとプラグインの配布
```
- 割り目（2 パス目の前）: 割らない（cruise の周）

## 経験の還元（手順 8）

仕様の穴 (a)・(b) の確認の Issue を起票した（#1841・#1842）。マージは親が受け持つ（cruise の周）——手順 8 はこの計画ファイルにだけ書く。

- この周の起票: 2 件

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 仕様の穴 (a) 表示の条件の持ち方 | 採った: 項目の列 `出す利用者` ＋ 遷移は `操作` × 権限一覧 | 上の「仕様の穴」。#1841 |
| 仕様の穴 (b) ロールでない状態 | 採った: 入れない | #1842 |
| 外枠の項目名が、ある画面ではそのロールに隠れ、ほかの画面では見えるとき、隠れる画面で欠けた印の枠になる（2 パス目の /code-review の指摘） | 記録だけ（原本 `mock.md` と docstring の「守らないもの」に振る舞いを書いた） | 実際の利用でまず起きない形——外枠はどの画面にも同じ項目を出す前提（#1810）で、同じメニューの項目に画面ごとに違う `出す利用者` を書く案件は無い。書いたなら食い違いとして見える。`FRAME_APP` を変えると外枠を持つ全部の案件のモックのバイトが変わる（A4） |
| 画面そのものの出し分け | 隠さない（画面の選び・`#screen=` で開ける） | Issue が求めるのは項目と遷移。`build-mock.py` の docstring の「守らないもの」 |
| 外部の profile が `screen-items.csv` に `出す利用者` と同じ名前の列を足した案件で、検査（外部の profile の列と読む）とモック・サイトの節（列の名前で読む）の読みが食い違う | 記録だけ | 実際の利用でまず起きない形——外部の profile が core の任意の列と同じ名前の列を足すことになり、`init` はその案件を 4 で止める。#1811・#1812 と同じ扱い |
