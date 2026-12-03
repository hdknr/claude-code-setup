# Issue #1811 — screen-spec: 画面の表の項目に入力の形と選択肢を持たせ、モックでラジオボタン・選択として描く

**不在の周である**——cruise（親 Issue #1816）の子として回す。出所: `/dev-loop:cruise 1816 --absent` の起動・2026-12-02T04:14:30Z。
確かめた線（台帳 `issue-1816`。出所: 利用者の確認（起動時・2026-12-02T04:14:30Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1811 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。依存先 #1807（PR #1818）・#1810（PR #1826）・#1814（PR #1821）・#1815（PR #1823）はマージ済み（main `179a684d`。screen-spec 0.21.0）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/check-screens.py` — 任意の列の組 `入力の形`・`選択肢`（core の列の直後）を見出し行に受け、値を検査する（`INPUT_COLUMNS`・`INPUT_FORMS`・`core_columns`）
- `plugins/screen-spec/scripts/build-mock.py` — 列を埋め込み（`SHOWN`）、入力の形の描き方（別の `<script>`。入力の形を持つ案件だけ）でラジオボタン・選択を描く
- `plugins/screen-spec/scripts/mkdocs-pages.py` — 列を持つ案件の節「6. 入力とバリデーション」に列を出す
- `plugins/screen-spec/scripts/write-screens.py` — `init` の新しい見出し行に列を入れる（`add` は両方の見出し行を受ける——`header_accepts`）
- `plugins/screen-spec/references/tables.md` — 新しい小見出し「入力の形と選択肢（任意の列。#1811）」と検査の表の行
- `plugins/screen-spec/references/mock.md` — 埋め込む列と、新しい節「入力の形（#1811）」
- `plugins/screen-spec/references/mkdocs.md` — 節 6 の列の注記
- `plugins/screen-spec/references/profiles.md` — 外部の profile の `列` の行に、入力の形と選択肢の名前を足さないこと（/code-review 2 パス目の CR2-1・CR2-6 で広げた。受入基準は A3 の経路「外部の profile」のまま）
- `scripts/test-check-screens.py` — 試料・変異・references の突き合わせ
- `scripts/test-write-screens.py` — 同上
- `scripts/test-screen-spec-pages.py` — 同上
- `scripts/test-build-mock-frame.py` — 変異の壊す箇所に入力の形の描き方（`{input_script}`）が入った並びを書く
- `scripts/test-design-system-template.py` — 足す項目の行に、`init` が入れる 2 列の空のセルを足す
- `scripts/test-build-mock-inputs.py` — 新しいテスト（CI の部分と `--browser` の部分）
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 同上
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版（0.21.0 → 0.22.0）
- `.claude-plugin/marketplace.json` — 同上
- `plugins/screen-spec/skills/init/SKILL.md` — 同上
- `plugins/screen-spec/skills/add/SKILL.md` — 同上
- `CLAUDE.md` — `check-screens.py`・`build-mock.py` の項に 1 句と、新しいテストの項（指すだけ）
- `docs/plans/issue-1811.md` — この計画

触らない:

- spec-loop——見出し行を版の間で変えない決まり（#1105。`merge-versions.py`）は変えない（下の「仕様の穴」の (b)）
- `plugin.json`・`marketplace.json` の description
- `scripts/test-build-mock.py`・`test-build-mock-design.py`・`test-build-mock-samples.py`・`test-build-mock-failures.py`——今の試料は列を持たない案件として前の振る舞いを見る

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/tables.md`（列と検査）と `references/mock.md`（モックの描き方）の 1 箇所ずつ。本体の定数はその写しで、テストが突き合わせる。
分けない理由: ほかの箇所は指すだけで、列挙を持たない。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

Issue の「決めていないこと」の 2 つと、そこから出た既存の案件の道。どれも表を書く人（画面の設計者）が何をどう書くかに関わるので、推奨で決めて確認の Issue に残す。

- **(a) core の列か profile の列か**——**推奨（採った値）: core の任意の列の組**。`screen-items.csv` の core の列（`根拠` まで）の直後に `入力の形`・`選択肢` を 2 つ続けて置いてもよい（置かなくてもよい）。
  profile（`web-spa`）の列・外部の profile が足す列・`部品` はその後ろ。理由: 選択肢は利用者に見える値で、実現方式（profile）に依らない。profile の列にすると profile `未設定` の案件で使えない。
  外部の profile が `screen-items.csv` に同じ名前の列を足していれば、`init` だけ 4（組を入れると 2 つになる）。検査はその列を外部の profile の列と読み、入力の形と選択肢の検査を当てない（#1811 より前の案件の結果を変えない。/code-review 2 パス目の CR2-1 で `部品` と同じ扱い——検査でも 4——から改めた）。
- **(b) 既にある案件で列を足す道**——**推奨（採った値）: 足さない（spec-loop の決まりを変えない）**。列は表を置く最初の版で入れる（`init` が新しい見出し行に入れる）。
  既に表を持つ案件は列の無い見出し行のまま今までどおり通り、入力の形は描けない（列を足す道は、spec-loop の見出し行の決まりを「後ろに任意の列を足す」まで緩める別の Issue）。
- **(c) 自由に入れる欄の表し方**——**推奨（採った値）: `入力の形` を空にする**。語彙は `ラジオボタン`・`選択` の 2 つだけ。`テキスト` は語彙の外（違反）。理由: 列を持つ案件でも大半の入力の項目は自由に入れる欄で、空を既定にすれば書く量が増えない。

### 周で決める内部の名前（spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- **選択肢の区切り**: `、`（`references/tables.md` の「書き方の共通の決まり」の複数の値の区切り。Issue の「`;` 区切りなど」は例示）。前後の空白は外す。
- **検査**（列を持つ案件だけ。印のあるセルは当てない）:
  種類 `入力` でない項目に `入力の形`・`選択肢` を書けば違反／`入力の形` が語彙の外なら違反／`ラジオボタン`・`選択` で `選択肢` が空なら必須の欄が空（3）／
  `入力の形` が空で `選択肢` があれば違反／選択肢の空の要素・同じ要素は違反／`ラジオボタン`・`選択` で `例` が選択肢に無ければ違反。
- **描き方**: 入力の形を持つ項目がある案件にだけ、入力の形の描き方の JS（別の `<script>`。汎用の描き方 `APP` の後・外枠の描き方の前）と CSS を足す。
  `APP` が描いた入力欄（`input[type=text][data-item]`）を隠して、同じ行にラジオボタンの組（`role="radiogroup"`）か `<select>` を置き、`入力欄の値` を最初の選びにする。
  選ぶと入力欄の値を選んだ値にし、`input` の出来事を送る（`APP` がモックの中の値として覚え、画面を移って戻っても選んだまま）。
  埋め込む JSON には入力の形を持つ案件だけ `inputs`（項目の番号 → 形と選択肢）を足す。`APP` は変えない（列を持たない案件は前と同じバイト）。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

screen-spec を minor で上げる（0.21.0 → 0.22.0。能力の追加）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add` の 2 本）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。
取り込んだ後に、並行する周が同じ名前（`INPUT_COLUMNS`・`INPUT_FORMS`・`inputs`・新しいテストの名前）を足していないかを見る。

## 受入基準（不変条件 × 経路）

入口は、検査（`check-screens.py`）・モック（`build-mock.py` の CLI と MkDocs のフック——どちらも `build`）・サイトの仕様書の節（`mkdocs-pages.py`）・`init`／`add`（`write-screens.py`）の 4 つと、
見出し行の形（列あり・列なし・profile `web-spa`・外部の profile・デザインシステム）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 入力の形が `ラジオボタン` の項目は選択肢のラジオボタンで、`選択` は選択肢の `<select>` で描かれ、選んだ値が入力の値になる（モックの中で覚え、画面を移って戻っても選んだまま） | CLI・MkDocs のフック・見本のデータを置いた案件・外枠を描く案件・`?view=app` | 入力の形の描き方の JS。`--browser` で選んで見る |
| A2 | 語彙の外の入力の形・`入力` でない項目の入力の形と選択肢を、検査が違反として名指す（陽性対照: 語彙の中・入力の項目なら通る） | 表示・ボタン・一覧・一覧の列・語彙の外・空の選択肢・空の要素・同じ要素・選択肢に無い例・入力の形の空と選択肢 | `test-check-screens.py` の試料と変異 |
| A3 | 列を持たない既存の表は、検査もモックも前と同じ結果（モックは同じバイト） | 検査の全部の試料・CLI（`test-build-mock.py` の試料）・MkDocs のフック・デザインシステム・見本・失敗・外枠の案件 | 列が無ければ埋め込む JSON・HTML・JS・CSS を変えない。差分テスト（下の「差分テスト」） |
| A4 | 列を持つ表と持たない表の両方が、検査・モック・`add`・サイトの節で通る | profile `未設定`・`web-spa`・外部の profile・デザインシステム | 各テストの試料 |
| A5 | 本体の定数（列・語彙）が `references/tables.md` と一致し、崩すと落ちる | references の書き換え | `test-check-screens.py` の突き合わせと崩し。モックの定数は `references/mock.md` と（`test-build-mock-inputs.py`） |
| A6 | `init` の新しい見出し行に列が入る | `init`（profile・外部の profile・デザインシステム） | `test-write-screens.py` |
| A7 | 埋め込む選択肢から `D-` を外す。未決定の印のある入力の形・選択肢は自由に入れる欄のまま描く | 選択肢のセル | CI |
| A8 | 版が 3 種類で 0.22.0・指し先が実在する・新しいテストが `check-all.py` と CI に登録されている | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py`・`test-check-all.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方。デザインシステムで描く案件の入力の形の振る舞いは、CI の試料まで——**道具（Chrome）は在るので未証明ではなく「測れるが測っていない」**。読んだ限りでは、描画キットの部品の印と見た目は隠した入力欄にだけ当たり、見える選ぶ形は汎用の見た目のまま（/code-review 2 パス目の CR2-2。残課題）。
MkDocs の本物の `mkdocs build` でのサイトの節は、`test-screen-spec-pages.py` の偽の `File` で呼ぶところまで。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し。

プロパティテスト: なし（入力の空間は「項目の種類 × 入力の形（空・語彙・語彙の外・印）× 選択肢の形（空・要素の空・重なり）× 例の在り無し」で、境目の例で尽くせる。等価性の型の不変条件は A3 で、旧い実装との比較——差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A3「列を持たない表はモックが前と同じバイト」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `179a684d32c5cff00c4007dd59174e5cb0495ca7` の木（`git archive` で取り出す） |
| 新 | `37cfcd1c184f0467753386a0d1aecf29e79d6cf9`（1 パス目の指摘対応の後。前は `26c9d586`）の `plugins/screen-spec/`（版 0.22.0。spec-loop は両方とも作業ツリーの写し——この周は spec-loop を変えない）。そこから作業ツリーまでの差は計画ファイルだけ |
| 入力の出どころ | （1 パス目の指摘 CR1-3 で足した）見本のデータ 3 件（`test-build-mock-samples.py` の `project_files(GOOD)`・`project_files(all_samples())`・版の `requirements/` に置いた見本）とデザインシステムの描画キットで描く案件 1 件（`test-build-mock-design.py` の `project_files()` と、本物の design-system の `build-outputs.py` で作ったガイド）——道具は `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/difftest/difftest2.py`。加えて `test-build-mock.py` の `CASES` のうち git の正本で引数なし・0 で終わる試料 14 件（デザインの表・外部の profile・`web-spa`・説明の開閉を含む）と、`test-build-mock-failures.py`・`test-build-mock-frame.py` の `project_files()`（失敗の分岐・外枠）の計 16 件——どれも列を持たない案件。同じ正本に旧と新の `build-mock.py`（CLI）と `check-screens.py` を当て、終了コード・モックのバイト・出力を比べる。MkDocs のフックは同じ `build` を呼ぶ（`test-screen-spec-pages.py` の期待は変えていない） |
| 正規化した項目 | 写したプラグインの根の絶対パス（旧と新で別の一時ディレクトリ）・`screen-spec 0.21.0`／`0.22.0` の印 |
| 結果 | **16 件とも同じ**（終了コード・モックのバイト・CLI の出力・検査の終了コードと出力）。陽性対照: 新の CSS を入力の形の無い案件にも載せる形に壊すと 16 件とも違う。2026-12-03 に新 = `37cfcd1c` で回し直した——`difftest.py` は 16 件とも同じ（陽性対照 `--mutate` で 16 件とも違う）、`difftest2.py` は 4 件とも同じ（`--mutate` で 4 件とも違う）。1 パス目の指摘対応で外枠の描き方に手を入れた形は `frame` の 1 件が違った——外枠の描き方を変えずに入力の形の描き方の側で直した。道具は `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/difftest/difftest.py`（リポジトリの外。消えうる。陽性対照は `--mutate`）。**陽性対照が壊すのはモックの CSS だけで、検査の側には陽性対照が無い**。外部の profile の試料（`added-columns-external-only`）は旧新とも手元の clone が無く 4 で止まるので、**検査 × 外部の profile の経路はこの差分テストでは当てていない**（/code-review 2 パス目の CR2-3。その経路は `test-check-screens.py` の `input-ext-adds-form` が周の前と同じ 0 を見る） |
| 回した場所 | 手元の macOS（リポジトリの外の scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち事項

- 上の「仕様の穴」の (a)・(b)・(c)——確認の Issue #1834（(a)）・#1835（(b)）・#1836（(c)）。閉じない（閉じるのは利用者）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1811-input-choices`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1811`・起点 `179a684d`・base `179a684d32c5cff00c4007dd59174e5cb0495ca7`（参照 `origin/main`）
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡を潰した手順: 差分テスト（上の「差分テスト」）の陽性対照（新の CSS を無条件に載せる形に壊すと 16 件とも違う）。ほかに実験なし
- 再開（2026-12-03、cruise の子・前の子は週の利用上限で止まった）: check-all を回し直し、`check-plan-scope.py` だけが落ちた（`触る:` の 1 行に複数のパターンを書いており、行の先頭のパターンしか読まれなかった）——1 行 1 パターンに直した（範囲は広げていない）。ほかは 125 本中キャッシュを含めて緑
- 1 パス目の指摘対応の起点: `b00861eca332ae14bfded34a4568d8cc882f5bd4`（1 パス目の関門に渡した時点の HEAD）
- 関門の報告のファイル: Verifier 1 パス目 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/gate-1811-verifier-1-20261203T052400Z.md`・/code-review 1 パス目 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/gate-1811-code-review-1-20261203T052400Z.md`
- Verifier 1 パス目: 通した——反証 1 件（差分テストの承認済みの変更の一覧の確定のコミットに成果物が混ざる。成果物の反証 0 件）
- /code-review 1 パス目: 通した——指摘 6 件（important 2・nit 4）
- 1 パス目の指摘対応: 済んだ（`37cfcd1c`。採否の表で直すとした CR1-1・CR1-2・CR1-4 と、差分テストを見本とデザインシステムへ広げた CR1-3）。手順 4 への差し戻し 1 回（この指摘対応）
- 割り目（手順 6 の 2 パス目の前）: 割らない（cruise の周）
- 狭いパス: 通した——反証 1 件（NF1。記録だけ）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/gate-1811-verifier-narrow-20261203T083000Z.md`
- 残る関門: なし。PR #1833 を作った（CI の `check-plan-scope.py` が `references/profiles.md` を範囲の外と名指した——2 パス目の直しで触ったのに範囲に足していなかった。範囲に足した）
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- 再開点: PR 側の CI が通るのを見る（マージは親）
- check-all（2 パス目の指摘対応の後）: 125 本・失敗 0（37 本を回し、88 本はキャッシュ）
- check-all（指摘対応の後）: 125 本・失敗 0（35 本を回し、90 本はキャッシュ）
- 2 パス目の報告のファイル: Verifier 2 パス目 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/gate-1811-verifier-2-20261203T070000Z.md`・/code-review 2 パス目 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/6586cc54-8d9d-43bb-8eeb-402df80d256d/scratchpad/gate-1811-code-review-2-20261203T070000Z.md`
- Verifier 2 パス目: 通した——反証 0 件（軽微な点: 入力の形・例の前後の空白で検査とモックが食い違う。受入基準に掛からない——記録だけ）
- /code-review 2 パス目: 通した——指摘 6 件（important 2・nit 4）。採否は「既知の限界」の表の CR2-1〜CR2-6
- 2 パス目の指摘対応の起点: `5e4d7a6693b0e57d2b184774fad73aa18555aa5d`（2 パス目の関門に渡した時点の HEAD）
- 2 パス目の指摘対応: CR2-1 を直す（本体）・CR2-2・CR2-3 は計画の主張を弱める（計画ファイルだけ）。直した後は狭いパス（Verifier 1 回）

## 関門の記録

```dev-loop-gates
周の base: 179a684d32c5cff00c4007dd59174e5cb0495ca7
関門: Verifier 1 b00861eca332ae14bfded34a4568d8cc882f5bd4 反証=1
関門: /code-review 1 b00861eca332ae14bfded34a4568d8cc882f5bd4 指摘=6
関門: Verifier 2 5e4d7a6693b0e57d2b184774fad73aa18555aa5d 反証=0
関門: /code-review 2 5e4d7a6693b0e57d2b184774fad73aa18555aa5d 指摘=6
関門: 狭いパス 5e4d7a6693b0e57d2b184774fad73aa18555aa5d 9fef28ffa0b109c2b0f9ceca6482ae85215a9cc0 反証=1
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
受入基準: X1 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 経験の還元（手順 8）

仕様の穴 (a)・(b)・(c) の確認の Issue を起票した（#1834・#1835・#1836）。関門の指摘から起票したものは無い（採否の表で直すに当たった行は周で直した。残課題・記録だけは PR コメントに残した）。

- この周の起票: 3 件
- 効いた行: R-04（/code-review 1 パス目が docstring の限界の表「外枠のまとめは入力欄を外すので選択肢も描かない」を本物の Chrome で当てて偽と示した——CR1-1）
- 効いた行: R-02（/code-review 2 パス目が決めたこと (a) の「`部品` と同じ扱い」の理由を事実として確かめ、誤りと示した——CR2-1）
- 効いた行: R-01（/code-review 2 パス目が差分テストの検査の側に陽性対照が無く、外部の profile の試料が旧新とも 4 で止まって判別していないと示した——CR2-3）
- 効いた行: R-06（/code-review 2 パス目が未証明の分類を、道具が在るのに測っていないと示した——CR2-2）
- 効いた行: V-11（Verifier 1 パス目が差分テストの承認済みの変更の一覧の確定のコミットに成果物が混ざると示した——V1-1）
- 還元: 周の規範（SKILL.md・references）を変える学びは無し。外部の profile が足す列と同じ名前を core の任意の列にした周は、「列を持たない既存の案件」に外部の profile が同じ名前を足していた形を A3 の経路に数える（CR2-1 はこの数え漏れ）——この周の計画と決めたこと (a) に書いた

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 仕様の穴 (a) core の列か profile の列か | 採った: core の任意の列の組（`根拠` の直後に `入力の形`・`選択肢`） | 上の「仕様の穴」。不在の線（仕様の穴 = 推奨で決めて起票）で推奨により決め、確認の Issue に残す。受入基準は足さない |
| 仕様の穴 (b) 既にある案件で列を足す道 | 採った: 足さない（spec-loop の見出し行の決まり #1105 を変えない） | 同上 |
| 仕様の穴 (c) 自由に入れる欄の表し方 | 採った: `入力の形` を空にする（`テキスト` は語彙の外） | 同上 |
| 選択肢の区切り | 採った: `、`（Issue の「`;` 区切りなど」は例示） | `references/tables.md` の「書き方の共通の決まり」の複数の値の区切りに揃える。穴ではなく内部の決め（上の「周で決める内部の名前」） |
| V1-1（Verifier 1）差分テストの承認済みの変更の一覧の確定のコミット `26c9d586` に成果物が混ざる | 残課題（実物: `git show --stat 26c9d586` が 21 ファイル。破る受入基準: 無し——A3 は同じバイトの比較で、一覧の確定は受入基準の表に無い） | 下の行の決着のまま。PR コメントに残す |
| CR1-1（/code-review 1）外枠のまとめの押す項目が入力の形を持つ入力だと、ラジオボタンの組が残って見える | 直した（実物: 本物の Chrome で `radiogroupVisible: true`。破る: A1（外枠の経路で選んだ値が入力の値にならない）） | 入力の形の描き方の側で、対の入力欄が外された選ぶ形を外す。外枠の描き方を変えると外枠の案件のモックが前と違う（差分テストの `frame` が違った）ので変えない。直した後は `radiogroupPresent: false` |
| CR1-2（/code-review 1）--browser が外枠の経路を踏まない | 直した（破る: A1 の守り方「--browser で選んで見る」の外枠の経路） | --browser に外枠のまとめの試料の行と陽性対照を足した |
| CR1-3（/code-review 1）差分テストが見本とデザインシステムの経路を当てていない | 直した（実物: `difftest.py` の見本の試料は見本を持たない。破る: A3 の経路の守り方） | `difftest2.py` で見本 3 件・描画キット 1 件を足した（成果物の差分は無し） |
| CR1-4（/code-review 1）選択で「（選ぶ）」を選び直しても入力の値が前の値のまま | 直した（実物: 本物の Chrome で選び直した後の値が `速い`。破る: A1） | 値の無い選びで入力の値を空にする。--browser に行と陽性対照 |
| CR1-5（/code-review 1）A2 の `表示`・`一覧` の試料が無い | 残課題（示せない——いまは同じ分岐で違反になる） | PR コメントに残す |
| CR1-6（/code-review 1）外部の profile で列を持つ表のモックの試料が無い | 残課題（示せない） | PR コメントに残す |
| CR2-1（/code-review 2）外部の profile が `screen-items.csv` に `入力の形`・`選択肢` の列を足していると、列を持たない案件でも検査と init が 4 で止まる | 直した（実物: `test-check-screens.py` の試料 `input-ext-adds-form` が周の前は 0。破る: A3——列を持たない既存の表の検査の結果が変わる。決めたこと (a) の「`部品` と同じ扱い」の理由が誤り——`部品` はデザインシステムを名指して 2 つの列が本当にできるときだけ止める） | 検査はその列を外部の profile の列と読み、入力の形の検査を当てない（周の前と同じ 0）。`init` だけ止める（組を入れると 2 つになる）。`references/tables.md`・`profiles.md` に書いた（CR2-6 も兼ねる） |
| CR2-2（/code-review 2）デザインシステムで描く案件の入力の形の項目は、部品の印と見た目が隠した入力欄にだけ当たる | 残課題（破る受入基準: 無し——A1 は選んだ値が入力の値になること、A4 は通ること。部品の見た目は表に無い）。未証明の分類は「測れるが測っていない」に改めた | PR コメントに残す |
| CR2-3（/code-review 2）差分テストの検査の側に陽性対照が無く、外部の profile の試料は旧新とも 4 で止まる | 計画の主張を弱めた（「差分テスト」の結果の欄）——成果物の差分は無し | 検査 × 外部の profile は CR2-1 の試料が見る |
| CR2-4（/code-review 2）入力欄だけを別の親へ移す描き方の差し替えで、選ぶ形が消え入力欄も隠れたまま | 残課題（示せない——いまの外枠は行ごと動かし、リポジトリにそう描く差し替えは無い） | PR コメントに残す |
| CR2-5（/code-review 2）選択肢のセルの Q&A の番号の注記で、検査とモックの `例` の判定が食い違う・選択肢の番号を Q&A 表に照らさない | 残課題（破る受入基準: 無し——A7 は `D-` を外すこと。選択肢に番号を書くかは決めていない） | PR コメントに残す |
| CR2-6（/code-review 2）`references/profiles.md` に予約した名前が書いていない | 直した（CR2-1 と一緒に） | — |
| V2 の軽微な点（入力の形・例の前後の空白） | 記録だけ（受入基準に掛からない） | — |
| 狭いパスの NF1（Verifier）UI モックと MkDocs のフックは外部の profile を読まないので、外部の profile が `入力の形`・`選択肢` を core の直後に足していた #1811 より前の案件では、値が語彙に当たればモックが選ぶ形を描きうる（A3 の「前と同じバイト」から外れうる） | 記録だけ（実物で示していない——静的読解。`references/tables.md` には書いてあり、外部の profile にこの 2 つの名前を足さないと `profiles.md` に書いた） | 狭いパスの指摘は直さず人間に渡す。PR コメントに残す |
| 差分テストの承認済みの変更の一覧の確定 | 確かめられない（認める） | 計画ファイルを最初に入れたコミット `26c9d586` が成果物の変更も含む（前の子が計画と実装を同じコミットに入れた）。一覧は `承認済みの変更: なし` で、不在の周なので行を足す者もいない。履歴を書き換えて計画だけのコミットを先に作ることはしない（書き換えは履歴から見えず、確定の確かめを装うことになる） |
