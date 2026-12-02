# Issue #1815 — screen-spec: 遷移の表に行の無い失敗を、モックの外の分岐の欄から選んで画面の中にエラーとして出す

**不在の周である**——cruise（親 Issue #1816）の子として回す。出所: `/dev-loop:cruise 1816 --absent` の起動・2026-12-02T04:14:30Z。
確かめた線（台帳 `issue-1816`。出所: 利用者の確認（起動時・2026-12-02T04:14:30Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1815 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。依存先 #1807（PR #1818）・#1814（PR #1821）はマージ済み（main `635548eb`。screen-spec 0.19.0）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — 失敗の一覧の埋め込み（`failures`。失敗を持つ案件だけ）・失敗の分岐の描き方（別の `<script>` と CSS。失敗を持つ案件にだけ足す）
- `plugins/screen-spec/scripts/check-screens.py` — 種類 `ボタン` の項目の `エラーメッセージ` を違反にしない
- `plugins/screen-spec/references/tables.md` — `エラーメッセージ` の列の行（ボタンの失敗）
- `plugins/screen-spec/references/mock.md` — 新しい節「失敗の分岐（#1815）」と、まだ無いもの・出力の関係する行
- `scripts/test-build-mock-failures.py` — 新しいテスト（CI の部分と `--browser` の部分）
- `scripts/test-check-screens.py` — ボタンのエラーメッセージの試料と変異
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの CI のステップ
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版（0.19.0 → 0.20.0）
- `.claude-plugin/marketplace.json` — 版
- `plugins/screen-spec/skills/init/SKILL.md` — 版の 2 行
- `plugins/screen-spec/skills/add/SKILL.md` — 版の 2 行
- `CLAUDE.md` — `build-mock.py`・`check-screens.py` の項に 1 句と、新しいテストの項（指すだけ）
- `docs/plans/issue-1815.md` — この計画

触らない:

- spec-loop——失敗の一覧を spec-loop の成果物から引かない（下の「決めたこと」）。読み込みも写しも足さない
- `scripts/test-build-mock.py`・`test-build-mock-design.py`・`test-build-mock-samples.py`——今の試料は失敗を持たない案件として、そのまま前の振る舞いを見る
- `mkdocs-pages.py`——サイトのモックは `build-mock.py` の `build` の出力そのまま。サイトの仕様書の節「6. 入力とバリデーション」はボタンを出さない（下の「既知の限界」）
- `plugin.json`・`marketplace.json` の description

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/mock.md`（モックの振る舞い）と `references/tables.md`（列の意味）の 1 箇所ずつ。`build-mock.py` の docstring は守る／守らないの正（定数は写しで、テストが突き合わせる）、`CLAUDE.md` は 1 句と新しいテストの項。
分けない理由: ほかの箇所は指すだけで、列挙を持たない。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

**失敗の一覧をどこから引くか**——Issue が「周で決める」とし、画面の表の利用者（設計者）が書く列の意味に関わるので、仕様の穴として推奨で決め、確認の Issue に残す。

- **推奨（採った値）**: 画面の表から引く。**種類 `ボタン` の項目の `エラーメッセージ` に書いた文が、そのボタンを押した操作が失敗したときに画面に出すエラー**で、失敗では画面は移らない。
  ボタン 1 つにつき失敗は 1 つ（文が 1 つ）。`エラーメッセージ` が空のボタンは失敗の分岐を持たない（今までどおり）。
  出し方が決まっていなければ `未定（Q-xxx）` と書き、モックはその文（未定の印）をそのまま出す。`check-screens.py` は種類 `ボタン` の `エラーメッセージ` を違反にしない（今までは `入力` のほかでは空でなければ違反）。
- 理由:
  - spec-loop の仕様の「呼ぶ側の分岐」は機能ごとの散文で、どのボタンの失敗かを機械で結べない。画面の表を書く段（モックのレビュー会）では、まだ仕様が無いこともある。
  - 遷移の表に「同じ画面へ移る」行を足す形は、Issue の「遷移の表に行の無い失敗」と食い違い、行の無い失敗を確かめるという目的に合わない。
  - 入力の項目の `エラーメッセージ`（入力チェックの失敗）から引く形は、今のモックを変え（失敗を持たない正本も前と同じバイトでなくなる）、取り消しのボタンにまで入力の失敗が付く。
  - 列を足す形（`失敗` の列）は見出し行を変え、版の間で見出し行を変えない決まり（#1105）に当たる。既にある列で、ボタンには使っていなかった `エラーメッセージ` を使う。

### 周で決める内部の名前（spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- **選び方**: 失敗を持つボタンを押すと、いつでも `#stage` の外の分岐の欄（#1807 の `#chooser-panel`）を開き、表の遷移（`data-transition`）と失敗（`data-failure`。文 `失敗（画面は移らない）: <エラーメッセージ>`）を並べる。
  遷移が 0 のボタンは失敗だけを並べる。見出しは `<項目名> の遷移と失敗`。遷移の選びは今と同じ動き（`screenSpecMock.follow`）。
- **出し方**: 失敗を選ぶと欄を閉じ、画面を描き直さずに、押したボタンの直後に `div.mock-error`（`role="alert"`・`data-role="failure"`・`data-failure="<番号>"`）を出してボタンにフォーカスを戻す。
  前に出した失敗は消す（画面の中に 1 つ）。文に未決定の印があれば `data-undecided` を付けて破線で囲む。画面を描き直す（遷移・`#screen=`）と消える。
- **描き方**: 失敗を持つ案件にだけ、失敗の描き方の JS（別の `<script>`。汎用の描き方 `APP` より前に置き、文書の捕捉の段でボタンの押下を受ける——見本の描き方と同じ形）と CSS を足す。
  `APP` は変えない（失敗を持たない案件は前と同じバイト）。埋め込む JSON には失敗を持つ案件だけ `failures`（ボタンの番号 → 文と未決定の印）を足す。文は `D-` を外したもの（`Sharer`）。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

screen-spec を minor で上げる（0.19.0 → 0.20.0。能力の追加）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add` の 2 本）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。

## 受入基準（不変条件 × 経路）

入口は、生成したモックの HTML を開く 2 つの経路（`build-mock.py` の CLI の出力・MkDocs のフックがサイトに置くモック——どちらも `build` の出力）と、
失敗を持つボタンに着く経路（遷移 0・1・2 以上のボタン・`dialog`（親の上）・`tab`（親の中）・描き方の差し替えの画面・`?view=app`・見本のデータを置いた案件・デザインシステムで描く案件）と、
欄の閉じ方（失敗の選び・遷移の選び・「閉じる」・Escape・ほかのきっかけ・描き直し）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| C1 | 失敗を持つボタンを押すと、`#stage` の外の欄に表の遷移と失敗が並び、失敗を選ぶと画面は移らず（`#screen=`・`data-current-screen`・画面の要素が同じ）、画面の中のボタンの直後にエラーの文が出る | 遷移 0・1・2 以上のボタン・`dialog`・`tab`・`?view=app`・見本のデータを置いた案件 | 失敗の描き方の JS が捕捉の段で押下を受けて欄を作る。`--browser` で選んで見る |
| C2 | 出し方が未定（文に未決定の印）なら、未定の印（`未定（Q-xxx）`）がエラーと一緒に出て、`data-undecided` の印が付く | 未決定の文・決まった文 | 未決定の印は生成のときに `find_markers` で決めて埋め込む。CI で埋め込み、`--browser` で文と印 |
| C3 | 欄の遷移を選ぶと、今と同じく遷移する。欄は閉じ方（遷移・失敗・「閉じる」・Escape・ほかのきっかけ・描き直し）で閉じ、「閉じる」・Escape・失敗の選びはボタンにフォーカスを戻す | 遷移 1・2 以上・行き先が表に無い遷移 | `--browser` |
| C4 | 失敗を持たない正本のモックは前と同じバイト | CLI（`build-mock.py` の全部の試料）・MkDocs のフックの経路・デザインシステムで描く案件・見本のデータを置いた案件・入力の項目の `エラーメッセージ` | 失敗が無ければ埋め込む JSON・HTML・JS・CSS を変えない。差分テスト（下の「差分テスト」） |
| C5 | MkDocs のサイトのモックでも同じに動く | フックが書くモック | フックは `build` の出力をそのまま置く。CI でフック（`mkdocs-pages.py` の `on_files`）を偽の `File` で呼び、サイトのモックに失敗と失敗の描き方が載ることを見る |
| C6 | 種類 `ボタン` の `エラーメッセージ` を `check-screens.py` が違反にしない。ほかの種類（`入力` を除く）では今までどおり違反 | `表示`・`一覧`・`一覧の列`・`ボタン` | `test-check-screens.py` の試料と変異 |
| C7 | 埋め込む失敗の文から `D-` を外す。`build-mock.py` は外を読まないまま、出力は HTML 1 枚 | 失敗の文 | CI |
| C8 | 本体の定数（欄の見出し・失敗の選びの文・印の名前）が `references/mock.md` と一致し、崩すと落ちる | references の書き換え | `test-build-mock-failures.py` の突き合わせと崩し |
| C9 | 版が 3 種類で 0.20.0・指し先が実在する・新しいテストが `check-all.py` と CI に登録されている | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py`・`test-check-all.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方（`build-mock.py` の「守らないもの」と同じ）。
MkDocs の本物の `mkdocs build` でのサイトのモックの振る舞い（C5）は、サイトのモックが `build` の出力と同じ関数の出力であることと、偽の `File` で置いたモックの HTML に失敗が載ることまで（#1814 の B6 と同じ）。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し。

プロパティテスト: なし（入力の空間は「ボタンの遷移の数（0・1・2 以上）× 文の未決定の有無 × 欄の閉じ方」で、境目の例で尽くせる。等価性の型の不変条件は C4 で、旧い実装との比較——差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 C4「失敗を持たない正本のモックは前と同じバイト」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `635548eb6ad35d894fcc2eae6e26e9e2ace1d5e5` の木（`git archive` で取り出す） |
| 新 | 実装の最後のコミット（関門の後に書く） |
| 入力の出どころ | 旧の木の `test-build-mock.py` の試料・`test-build-mock-samples.py` の見本の試料・`test-build-mock-design.py` の足場の案件。CLI と MkDocs のフックの経路 |
| 正規化した項目 | プラグインの根の絶対パス・版の印 |
| 結果 | （回した後に書く） |
| 回した場所 | 手元の macOS（リポジトリの外の scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち事項

- 失敗の一覧の出どころ（上の「仕様の穴」）——確認の Issue（起票の後に番号を書く）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1815-mock-failure-branch`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1815`・起点 `635548eb`・base `635548eb6ad35d894fcc2eae6e26e9e2ace1d5e5`（参照 `origin/main`）
- 割り目（手順 4）: 割らない（cruise の周）
- 実験なし（着手時）

## 既知の限界・決着済みの論点

- サイトの仕様書の節「6. 入力とバリデーション」（`mkdocs-pages.py`）は種類 `入力` の項目だけを出すので、ボタンの失敗の文は節の表に出ない（モックと画面の表には出る）。節に足すかは別の周。
