# Issue #1812 — screen-spec: ボタンを押した後に出すまとまりを表で持ち、モックで押すまで隠す

**不在の周である**——cruise（親 Issue #1816）の子として回す。出所: `/dev-loop:cruise 1816 --absent` の起動（2026-12-02T04:14:30Z）の再開（2026-12-03）。
確かめた線（台帳 `issue-1816`。出所: 利用者の確認（起動時・2026-12-02T04:14:30Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1812 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。依存先 #1811（PR #1833）はマージ済み（main `ea983fbb`。screen-spec 0.22.0）。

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
- `scripts/test-check-screens.py`
- `scripts/test-write-screens.py`
- `scripts/test-screen-spec-pages.py`
- `scripts/test-design-system-template.py`
- `scripts/test-build-mock-reveal.py`
- `scripts/test-build-mock-frame.py`
- `scripts/test-build-mock-inputs.py`
- `scripts/check-all.py`
- `.github/workflows/plugins.yml`
- `CLAUDE.md`
- `docs/plans/issue-1812.md`

触らない:

- spec-loop——見出し行を版の間で変えない決まり（#1105。`merge-versions.py`）は変えない
- `plugin.json`・`marketplace.json` の description
- `scripts/test-build-mock.py`・`test-build-mock-design.py`・`test-build-mock-samples.py`・`test-build-mock-failures.py`——今の試料は列を持たない案件として前の振る舞いを見る

（`test-write-screens.py`・`test-screen-spec-pages.py`・`test-design-system-template.py` は `init` の新しい見出し行が列を持つことに合わせて試料を直す見込みで範囲に入れた。直さずに済めば触らない。）
（`test-build-mock-frame.py`・`test-build-mock-inputs.py` は実装の後に足した——描き方の並びを崩す変異の文字列が `render_html` の 1 行を写しており、出すまとまりの描き方 `{reveal_script}` が間に入ったので変異が当たらなくなった（check-all の 1 回目で落ちた）。試料は変えず、変異の文字列だけを直す。）

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/tables.md`（列と検査）と `references/mock.md`（モックの描き方）の 1 箇所ずつ。本体の定数はその写しで、テストが突き合わせる。
分けない理由: ほかの箇所は指すだけで、列挙を持たない。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

- **(a) どの表のどの列に持たせるか**——**推奨（採った値）: 遷移の表（`transitions.csv`）の任意の列 `出すまとまり`**。core の列（`根拠` まで）の直後に置く（profile の列 `種類`・外部の profile が足す列はその後ろ）。
  遷移元と遷移先が同じ遷移の行に、押すと出すまとまりの名前を `、` で区切って書く。理由: 押すと出すのはボタンの遷移の結果で、遷移の表は既にボタンの押下を 1 行ずつ持つ。項目の列（「出す条件」）にすると、まとまりの項目の数だけ同じ値を繰り返す。——確認の Issue #1838。
- **既にある見出し行の扱い**——Issue が「#1811 の決めに揃える」と指しているので穴ではない。#1835 の推奨（後から足す道を作らない。列は `init` が新しい見出し行に入れる）に揃える。#1835 が別の値に決まれば、この列も同じ道に乗る（新しい確認の Issue は立てない）。
  外部の profile が `transitions.csv` に同じ名前の列を足していれば、`init` だけ 4、検査はその列を外部の profile の列と読む（#1811 の CR2-1 と同じ扱い）。

### 周で決める内部の名前（spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- **値の区切り**: `、`（`references/tables.md` の「書き方の共通の決まり」）。前後の空白は外す。
- **検査**（列を持つ案件だけ。印のあるセルは当てない）: 空の要素・同じ要素・遷移元と遷移先が違う遷移の値・種類 `ボタン` でない `きっかけ` の値・遷移元の画面の項目のまとまりでない名前
  （一覧の中に描く一覧の列のまとまり——一覧の項目名——は数えない）・`きっかけ` のボタンを含むまとまり（押す前は隠れて押せない）を違反。項目の `画面ID`・`まとまり`・`種類` に未決定のセルがあって在るか決められない名前は警告（3 は印が出す）。
- **描き方**: 出すまとまりを持つ案件にだけ、別の `<script>`（汎用の描き方 `APP`・入力の形の描き方の後ろ、外枠の描き方の前）を足す。`APP` が積む通った遷移（`window.screenSpecMock.history`）を順に読み、
  遷移先がそれまでの画面と違えば出したまとまりを忘れ、遷移元と遷移先が同じ遷移のまとまりを出す。遷移を通らずに画面が変わった（`#stage` の `data-current-screen` が変わった）ときも忘れる。
  `fieldset[data-group]` のうち、その画面（いちばん近い `data-tab-panel`・`data-dialog`・`data-screen-root`）の出すまとまりを、出していなければ `data-reveal="hidden"`・`hidden`・`display: none` で隠し、出せば `data-reveal="shown"`。
  タブ・ダイアログもそれぞれ 1 つの画面に数える。`APP` は変えない（列を持たない案件は前と同じバイト）。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

screen-spec を minor で上げる（0.22.0 → 0.23.0。能力の追加）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add` の 2 本）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。
取り込んだ後に、並行する周が同じ名前（`REVEAL_COLUMN`・`OPTIONAL_COLUMNS`・`REVEAL_APP`・`reveals`・`data-reveal`・新しいテストの名前）を足していないかを見る。

## 受入基準（不変条件 × 経路）

入口は、検査（`check-screens.py`）・モック（`build-mock.py` の CLI と MkDocs のフック——どちらも `build`）・サイトの仕様書の節（`mkdocs-pages.py`）・`init`／`add`（`write-screens.py`）の 4 つと、
見出し行の形（列あり・列なし・profile `web-spa`・外部の profile・デザインシステム）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 出すまとまりはボタンを押すまで隠れ、押すと出て、同じ画面に留まる遷移の描き直しの間は出したまま、ほかの画面へ移って戻るとまた隠れる | CLI・MkDocs のフック・置いた時点の画面・タブの画面・遷移で移る・`#screen=` で移る・タブを選び直す・`?view=app`・利用者の押下 | 出すまとまりの描き方の JS。`--browser` で押して見る |
| A2 | 無いまとまり・ボタンを指す行を、検査が名指す（陽性対照: 在るまとまりとボタンなら通る） | 無いまとまり・ほかの画面のまとまり・一覧の列のまとまり・遷移先が違う・ボタンでないきっかけ・無いきっかけ・きっかけを含むまとまり・空の要素・同じ要素 | `test-check-screens.py` の試料と変異 |
| A3 | 列を持たない既存の表は、検査もモックも前と同じ結果（モックは同じバイト） | 検査の全部の試料・CLI（`test-build-mock.py` の試料）・MkDocs のフック・デザインシステム・見本・失敗・外枠・入力の形の案件 | 列が無ければ埋め込む JSON・HTML・JS を変えない。差分テスト（下の「差分テスト」） |
| A4 | 列を持つ表と持たない表の両方が、検査・モック・`add`・サイトの節で通る | profile `未設定`・`web-spa`・外部の profile（同じ名前の列を足す） | 各テストの試料 |
| A5 | 本体の定数（列・印）が `references/tables.md`・`mock.md` と一致し、崩すと落ちる | references の書き換え | `test-check-screens.py`・`test-build-mock-reveal.py` の突き合わせと崩し |
| A6 | `init` の新しい見出し行に列が入る | `init`（profile・外部の profile・デザインシステム） | `test-write-screens.py` |
| A7 | 埋め込むまとまりの名前から `D-` を外す。未決定の印のあるセルの遷移はまとまりを隠さない | 出すまとまりのセル | CI と `--browser` |
| A8 | MkDocs のサイトのモックでも同じに動き、節 5 の `結果` の後ろに列が出る | MkDocs のフック | `test-build-mock-reveal.py` のフックの試料（サイトのモックに同じ埋め込みと描き方が載る——描き方は CLI と同じ `build`） |
| A9 | 版が 3 種類で 0.23.0・指し先が実在する・新しいテストが `check-all.py` と CI に登録されている | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py`・`test-check-all.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方。MkDocs の本物の `mkdocs build` でのサイトのモックの振る舞いは、フックが作ったファイルが CLI と同じ `build` の出力であるところまで（ブラウザで開くのは CLI の出力）。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し。

プロパティテスト: なし（入力の空間は「遷移の形（同じ画面・違う画面）× きっかけの種類 × まとまりの在り処（同じ画面・ほかの画面・一覧の列・きっかけを含む）× 値の形（空・要素の空・重なり・印）」で、境目の例で尽くせる。等価性の型の不変条件は A3 で、旧い実装との比較——差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A3「列を持たない表はモックが前と同じバイト」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `ea983fbb3059f34d7bbb68d1b1a593aa9b9c03fa` の木（`git archive` で取り出す） |
| 新 | `68a452d8959579c7239186191fb09bd6e59abcb0`（1 パス目の直しのコミット。V1-1 で当て直した——最初は `4bedde19` で回し、同じ結果だった） |
| 入力の出どころ | #1811 の周と同じ道具（`test-build-mock.py` の `CASES` のうち git の正本で引数なし・0 で終わる試料・`test-build-mock-failures.py`・`test-build-mock-frame.py` の `project_files()`・見本 3 件・描画キット 1 件）に、`test-build-mock-inputs.py` の `project_files()`（入力の形を持つ案件）を足したもの——どれも遷移の表に列を持たない案件 |
| 正規化した項目 | 写したプラグインの根の絶対パス・`screen-spec 0.22.0`／`0.23.0` の印 |
| 結果 | 同じ 22 件・違う 0 件（`check-screens.py` の出力と終了コード・`build-mock.py` のモックのバイトと出力。18 件 + 見本と描画キットの 4 件）。陽性対照: 新の側の出すまとまりの描き方を列が無くても埋め込む変異（`--mutate`）で 22 件とも違う。道具と出力は scratchpad の `difftest-1812/`（`difftest.py`・`difftest2.py`・`run.txt`（`4bedde19`）・`run2.txt`（`68a452d8`）） |
| 回した場所 | 手元の macOS（リポジトリの外の scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち事項

- 上の「仕様の穴」の (a)——確認の Issue #1838。閉じない（閉じるのは利用者）
- 既にある見出し行の扱いは #1835 に揃える（#1835 は閉じない）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1812-reveal-after-button`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1812`・起点 `ea983fbb`・base `ea983fbb3059f34d7bbb68d1b1a593aa9b9c03fa`（参照 `origin/main`）
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡を潰した手順: 差分テスト（上の「差分テスト」）の陽性対照。ほかに実験なし
- 再開点: 1・2 パス目を通した（Verifier 1 反証 0・`/code-review` 1 指摘 2（直す 1・記録だけ 1）・直し `68a452d8`・Verifier 2 反証 0・`/code-review` 2 指摘 0）。狭いパスは該当なし。次は check-all・PR の前提条件・PR
- 割り目（2 パス目の前）: 割らない（cruise の周）

### 1 パス目の指摘と採否（Verifier 1・`/code-review` 1。終点 `faf4fb90`）

| # | 出所 | 指摘 | 振り分け | 理由・対応 | 仕様の穴か |
| --- | --- | --- | --- | --- | --- |
| V1-1 | Verifier 1（11） | 差分テストの「新」`4bedde19` から HEAD までの差が計画ファイルだけでない（テスト 3 本の変異の文字列と試料） | 直す | 1 パス目の直しのコミットで差分テストを当て直し、「新」をその SHA にする | 穴ではない（記録の手順） |
| V1-2 | Verifier 1（所見 2）・CR1-2（2） | 親の画面のまとまりを出した後にタブを選ぶ・ダイアログを開くと、親の画面の出したまとまりも忘れる——決めた振る舞いだが `mock.md` に書いていない | 直す | `mock.md` の「押すと出すまとまり」に 1 文足す。計画の既知の限界の行も広げる | 穴ではない（計画の「タブ・ダイアログもそれぞれ 1 つの画面」から決まる） |
| CR1-1 | `/code-review` 1（該当なし） | 外部の profile が `transitions.csv` に同じ名前の列を足した案件で、検査とモック・サイトの節の読みが食い違う | 記録だけ | 実際の利用でまず起きない形（外部の profile が core の任意の列と同じ名前の列を足す。`init` は 4 で止める）。既知の限界の表に 1 行 | — |

`/code-review` 1 の注: 起動した `code-review` スキルの fork が差分を取り違えて #1811 のコミットを見たので、その結果は採らず、関門の体が #1812 の差分と受入基準を直に読んだ結果だけを採った（報告のファイルに経緯）。

### 2 パス目（Verifier 2・`/code-review` 2。終点 `5f922456`）

- Verifier 2: 反証 0 件。1 パス目で未確認だった A2・A4・A6 を `test-check-screens.py`・`test-write-screens.py` で確かめ、`68a452d8` の 1 文（ダイアログ）をリポジトリの外のヘッドレス Chrome の probe で当てて一致。差分テストを独立の変異で当て直して判別する。未確認として返したもの: タブでの親のまとまり（読解のみ）・見本と描画キットの 4 件の再実行・承認済みの変更の一覧の 6 本（一覧が空）。
- `/code-review` 2: 指摘 0 件。**関門の体は `code-review` スキルを起動せず**、差分と受入基準を直に読んだ（1 パス目でスキルの fork が別のコミットを見たので、渡した文面がそれを許した）。
- 2 パス目の直しは 0 行——狭いパスは該当なし。
- X1（受入基準を両方の関門 × 1・2 パス目に渡す）: 1・2 パス目とも、受入基準の表を Verifier と `/code-review` の両方に渡した（scratchpad の `gate-1812-common.md`・`gate-1812-common-2.md`）。

## 関門の記録

```dev-loop-gates
周の base: ea983fbb3059f34d7bbb68d1b1a593aa9b9c03fa
関門: Verifier 1 faf4fb90 反証=0
関門: /code-review 1 faf4fb90 指摘=2
関門: Verifier 2 5f922456 反証=0
関門: /code-review 2 5f922456 指摘=0
関門: 狭いパス 該当なし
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

## 経験の還元（手順 8）

仕様の穴 (a) の確認の Issue を起票した（#1838）。マージは親が受け持つ（cruise の周）——手順 8 はこの計画ファイルにだけ書く。

- この周の起票: 1 件

- 効いた行: V-11（差分テストの「新」の SHA から HEAD までの差が計画ファイルだけでないと示した——当て直して記録を直した）
- 効いた行: R-02（ダイアログ・タブで親の画面の出したまとまりも忘れることが mock.md に書かれていないと示した）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 仕様の穴 (a) どの表のどの列に持たせるか | 採った: 遷移の表の任意の列 `出すまとまり`（`根拠` の直後） | 上の「仕様の穴」。不在の線（仕様の穴 = 推奨で決めて起票）で推奨により決め、確認の Issue #1838 に残す。受入基準は足さない |
| 既にある見出し行の扱い | 採った: #1835 の推奨に揃える（後から足す道を作らない） | Issue が「#1811 の決めに揃える」と指す |
| 描き方の差し替えの画面・外枠に移した項目・説明の欄の遷移の行 | 隠さない・出さない（`build-mock.py` の docstring の「守らないもの」） | 汎用の描き方（`APP`）を変えると列を持たない案件のバイトが変わる。隠すのは汎用の描き方が描いたまとまりの枠だけ |
| タブを選び直したとき・親の画面のまとまりを出した後にタブを選ぶ・ダイアログを開くとき | 出したまとまりを忘れる | タブも 1 つの画面（画面の表の行）。「ほかの画面に移って戻ると戻る」に数える。1 パス目の指摘（CR1-2・V1-所見 2）で `mock.md` に書き足した |
| 外部の profile が `transitions.csv` に `出すまとまり` と同じ名前の列を足した案件で、検査（外部の profile の列と読み、当てない）とモック・サイトの節（見出し行だけを見て core の列と読む）の読みが食い違う（CR1-1） | 記録だけ | 実際の利用でまず起きない形——外部の profile が core の任意の列と同じ名前の列を足すことになり、`init` はその案件を 4 で止める（新しい見出し行は作れない）。#1811 の入力の形の列（`inputs_taken`）と同じ扱い |
