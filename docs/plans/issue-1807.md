# Issue #1807 — screen-spec: モックで画面本体と説明を分けて表示できるようにする（説明の開閉・?view=app）

**不在の周である**——cruise（親 Issue #1816）の子として回す。出所: `/dev-loop:cruise 1816 --absent` の起動・2026-12-02T04:14:30Z。
確かめた線（台帳 `issue-1816`。出所: 利用者の確認（起動時・2026-12-02T04:14:30Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1807 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。

**この周の範囲**は Issue のコメント「範囲の整理（cruise のため。2026-12-02）」のとおり:
本文の 1〜3（説明の開閉・`?view=app`・既定の開き方の設定）、追加の提案（1 回目）の 2 つ（説明の開閉で `#agenda`・`#removed` も開閉する・遷移の分岐の選びを `#stage` の外の欄に出す）、
追加の提案（4 回目）の 3（いまの画面の ID を `#stage` の属性 `data-current-screen` に持たせる）。ほかの追加の提案は #1810〜#1814 に分けてあり、この周では触らない。

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — 説明の開閉のボタン・`?view=app`・画面だけで開くリンク・既定の開き方（`settings.csv` の `説明の既定`）・遷移の分岐の欄（`#stage` の外）・`#stage` の `data-current-screen`
- `plugins/screen-spec/references/mock.md` — 上の決まりの原本（新しい節「画面本体と説明を分けて見る」と、描き方の分岐の行の書き換え）
- `plugins/screen-spec/references/tables.md` — 案件ごとの設定の表に `説明の既定` の行
- `scripts/test-build-mock.py` — CI の部分（埋め込み・既定の設定・止まる形・references の突き合わせ・変異）と `--browser` の部分（開閉・`?view=app`・分岐の欄・`data-current-screen`）
- `scripts/test-screen-spec-pages.py` — サイトのモックが同じ切り替えを持つこと（1 項）
- `scripts/test-check-screens.py` — 下の検査の試料・変異・崩し
- `plugins/screen-spec/scripts/check-screens.py` — `説明の既定` の値の検査（/code-review 1 パス目の指摘で範囲に足した。値の誤りを scaffold の書く生成より前に止める。生成器は同じ関数で読む）
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版（0.17.1 → 0.18.0）
- `.claude-plugin/marketplace.json` — 版
- `plugins/screen-spec/skills/init/SKILL.md` — 版の 2 行
- `plugins/screen-spec/skills/add/SKILL.md` — 版の 2 行
- `CLAUDE.md` — `build-mock.py` の項に 1 句（指すだけ）
- `docs/plans/issue-1807.md` — この計画

触らない:

- 外枠・選択中のメニュー・製品の画面の注記（#1810）・入力の形（#1811）・押した後に出すまとまり（#1812）・見ている利用者（#1813）・選んだ行による出し分け（#1814）
- `plugin.json`・`marketplace.json` の description（モックの機能を全部は列挙していない。足さない）
- `mkdocs-pages.py`——サイトのモックは `build-mock.py` の `build` の出力そのままなので、変えずに同じ切り替えを持つ

複製の数: 決まりの本体は `references/mock.md` の 1 箇所。`build-mock.py` の docstring は守る／守らないの正（定数は写しで、テストが突き合わせる）、`tables.md` は設定の行を 1 行（指し先つき）、`CLAUDE.md` は 1 句。
分けない理由: ほかの箇所は指すだけで、列挙を持たない。

## 決めたこと（Issue が名前と値を決めていないもの。利用者の業務に関わらない内部の名前——spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- 設定の行の名前は `説明の既定`、値は `開く`・`閉じる`。行が無い・値が空なら `開く`（今までと同じ見え方）。ほかの値・行が 2 つ以上（値のある行があれば空の行も数える）なら、検査（`check-screens.py`）が違反にし、生成器も何も書かずに 1 で止める（黙って既定に落とさない。読み方は検査の `explain_setting` 1 つ）。
- 説明を閉じると隠すのは `#explain`・`#provenance`・`#agenda`・`#removed` の 4 つ（追加の提案 1 回目の 1）。差分の印・未回答の注記は隠さない（それは `?view=app` が隠す）。
- `?view=app` は URL の問い合わせ（`location.search`）の `view=app` で決める。隠すのは道具の帯・`#agenda`・`#removed`・`#explain`・`#provenance`・`.pending-note`・`.diff-mark`。`#message` と遷移の分岐の欄は出す。
- 画面だけで開くリンクは道具の帯に置き、`?view=app#screen=<いまの画面>`（相対）を新しいタブで開く。画面が変わるたびに書き換える。
- 遷移の分岐の欄は `#stage` の外の 1 つの欄（下に重ねて出す。見出し「遷移の分岐（モックの操作の補助。実際の画面には出ない）」と「閉じる」）。描き直し（画面が変わる・`hashchange`）と「閉じる」で閉じ、別のきっかけを押すと中身を入れ替える。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（`CLAUDE.md` は公開しないが、マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

screen-spec を minor で上げる（0.17.1 → 0.18.0。能力の追加）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add` の 2 本）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。

## 受入基準（不変条件 × 経路）

入口は、生成したモックの HTML を開く 2 つの経路（`build-mock.py` の CLI の出力・MkDocs のフックがサイトに置くモック——どちらも `build` の出力）と、その中の画面を変える経路
（`#screen=` の書き換え・画面の選択・遷移のボタン／一覧の行／表示・入力の「→」・一覧の列・レビュー会の進め方・描き方の差し替えの `ctx.button`・`ctx.follow`）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 「説明を閉じる」を押すと `#explain`・`#provenance`・`#agenda`・`#removed` が見えなくなり、`#stage` が `#app` の幅いっぱいに広がる。もう一度押すと元に戻る | 種別ごとの画面（`dialog`・`tab`・描き方の差し替え）・画面を変えた後（閉じたまま続く） | `body` の印のクラス（`explain-closed`）と CSS。`--browser` で開閉の前後の表示と幅を測る |
| A2 | `index.html?view=app#screen=S-003` で開くと S-003 の画面本体だけが見え、道具の帯・会の進め方・消したもの・説明・何で作ったか・未決定と差分の印が見えない。遷移は `#screen=` で動く | ハッシュの書き換え・遷移のボタン・条件で分かれる遷移（分岐の欄）・`dialog` | `?view=app` で `body` に `view-app` を付け CSS で隠す。`--browser` で見える／見えないと遷移を測る |
| A3 | 画面だけの表示でも `#message` が見える | 表に無い遷移・表に無い画面 | `#message` を隠さない。`--browser` |
| A4 | 道具の帯に、いまの画面を `?view=app` で新しいタブに開くリンクがあり、画面が変わるたびにその画面を指す | ハッシュ・画面の選択・遷移・会の進め方 | 描き直しのたびに `href` を書き換える。`--browser` |
| A5 | 案件の設定 `説明の既定` が `閉じる` なら説明を閉じて始め、`開く`・行が無いなら開いて始める。ほかの値・2 行は書かずに 1 | CLI・MkDocs のフック・v2 で設定のファイルを置き直した案件 | `build` が設定を読み、HTML の `body` の印とボタンの文言を決める。CI の試料（閉じる・開く・無い・違う値・2 行・v2 で置き直す） |
| A6 | 遷移が 2 つ以上あるきっかけを押すと、分岐の選びが `#stage` の外に出て `#stage` の中には出ない。分岐を選ぶと遷移して欄は閉じ、別のきっかけを押し直しても選びは 1 つだけ。「閉じる」でも閉じる | ボタン・一覧の行・表示・入力の「→」・一覧の列（どれも `trigger` を通る）・画面だけの表示 | 分岐の欄（`#chooser-panel`）に描き、描き直しと「閉じる」で空にする。`--browser` |
| A7 | `#stage` の `data-current-screen` が、いまの画面の ID（`dialog` を開いていればダイアログの ID）を持つ | `dialog`・`tab`・入れ子のタブ・ハッシュ・遷移 | 描き直しのたびに付ける。`--browser` |
| A8 | MkDocs のサイトのモックも同じ切り替えを持つ（案件の側で後処理を置かなくてよい） | フックが書くモック | フックは `build` の出力をそのまま置く。`test-screen-spec-pages.py` でサイトのモックに切り替えの要素があることを見る |
| A9 | 外を読まない（1 ファイルで完結する）・今までの振る舞いを変えない | 足した HTML・CSS・JS | 既存の CI の試料（外を読む書き方が無い・`</script>` の数）と `--browser` の今までの行が全部通る |
| A10 | 本体の定数（設定の名前と値・分岐の欄の見出し）が `references/mock.md`・`tables.md` と一致し、崩すと落ちる | references の書き換え | `test-build-mock.py` の `reference_mismatches` と崩し |
| A11 | 版が 3 種類で 0.18.0・指し先が実在する | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: Chrome のほかのブラウザでの見え方（`build-mock.py` の「守らないもの」と同じ。手元にあるのはヘッドレスの Chrome だけ）。
デザインシステムで描くモックでの説明の開閉（描画キットの CSS が `#app`・`aside` の表示を上書きすれば効かない）——`--browser` で開閉を踏むのは名指さない試料だけで、`test-build-mock-design.py --browser` には開閉の行を足していない（/code-review 1 パス目の 4 番目で A1 の経路から外した。主張を測った範囲まで弱めた）。
MkDocs の本物の `mkdocs build` でのサイトのモックの振る舞い（A8）は、サイトのモックが `build` の出力と同じ関数の出力であることと、偽の `File` で置いたモックの HTML に切り替えの要素があることまで——本物のサイトをブラウザで踏むことはしない（CI に MkDocs が無いのは `test-screen-spec-pages.py` の docstring のとおり）。

**生成物**: モックは commit しない生成物（`references/mock.md`）。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し。

差分テスト: なし（振る舞いを足す周で、「振る舞いを変えない」を受入基準にしていない。今までの振る舞いは既存の回帰テストの試料と `--browser` の行で見る——A9）。
プロパティテスト: なし（入力は設定の 2 値と画面の切り替えで、広い入力の空間を持たない）。
依存の追加・更新: なし。

## 実機確認

`python3 scripts/test-build-mock.py --browser`（ヘッドレスの Chrome を `node` で動かし、ネットワークを切って `file://` で開いて踏む）に A1〜A4・A6・A7 の行と、それぞれを壊した陽性対照を足して回す。

## 未解決の判断

- 無し（Issue が名前と値を決めていないものは上の「決めたこと」）。

## 直す線

`既定`（出所: cruise の台帳の確かめた線。不在の周）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1807-mock-view-toggle`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1807`・起点 `3aa45d1f`・base `origin/main` → `3aa45d1f77269689b87aff5404010606f6ce712c`
- 割り目（手順 4）: 割らない（cruise の周）
- 割り目（手順 6・2 パス目の前）: 割らない（cruise の周）

- 2 パス目の指摘対応の起点: `9580f5c4002b11a656c21f282ba325ae47e02c5a`（狭いパスの起点）
- 実装（手順 4）と 2 パス目の指摘対応の後: `test-build-mock.py`（CI: 試料 47・変異 52・references の崩し 11 と tables.md の崩し 1）、`--browser`（79 項目・陽性対照 38・失敗 0）、`test-check-screens.py`（試料 313・変異 241・崩し 59）、`test-build-mock-design.py`（CI と `--browser` 19 項目・陽性対照 12・失敗 0）、`test-screen-spec-pages.py`（サイトのモックの切り替えの要素。`app-view-link` を崩すと赤になる陽性対照を手で当てた）

## 既知の限界・決着済みの論点

- `--browser` は窓の幅を 1280px にして踏む（900px 以下では説明の欄がもともと画面の下に回り、幅の広がりを測れない）。開くのは 2 回（そのままと `?view=app`）なので、構文の誤りのある描き方の例外は 2 度まで数える。
- 描き直しの中の `closeChooser()` は、同じ画面への遷移（`open` がハッシュを変えずに描き直す）でだけ効く。`--browser` の陽性対照はハッシュの書き換えで閉じる側（`fromHash`）だけを壊して見ている。

### 1 パス目の採否（Verifier 反証 0 件・/code-review 指摘 8 件）

| # | 出所 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- | --- |
| V-参考 | Verifier（参考） | 開閉のボタンの文言と `aria-pressed` の二重表現 | 直す | CR-7 と同じ |
| CR-1 | /code-review（important） | `説明の既定` の誤りが検査を通り、scaffold の書く生成で初めて止まる | 直す | `check-screens.py` に `explain_setting` を置いて違反にし、生成器は同じ関数で読む（範囲に足した）。`test-check-screens.py` に試料 5・変異 4・崩し 1 |
| CR-2 | /code-review（nit） | CI の「欄が #stage の外」が #stage の中に置いても赤にならない | 直す | `</main>` より後ろを求める。欄を #stage の中に移す変異を CI に足した |
| CR-3 | /code-review（nit） | 分岐の欄にキーボードで届かない・Escape で閉じない | 直す | 開くと最初の選びにフォーカス、「閉じる」・Escape できっかけに戻す。`--browser` に 2 行・変異 3 |
| CR-4 | /code-review（nit） | A1 の経路「デザインシステムで描くモック」を測っていない | 直す（主張を弱める） | A1 の経路から外し、未証明に移した |
| CR-5 | /code-review（nit） | 空の行の数え方が隣の設定の行と食い違う | 直す | CR-1 の `explain_setting` で `named_setting` と同じ数え方（試料 `explain-twice-with-empty`・`explain-twice-empty`） |
| CR-6 | /code-review（nit） | `?view=app` で隠すものが一瞬描かれる | 直す | 印を `<head>` のスクリプトで `<html>` に付け、CSS を `html.view-app` に |
| CR-7 | /code-review（nit） | 文言と `aria-pressed` が食い違って読まれる | 直す | `aria-pressed` を外し `aria-controls="explain"`。文言が押したときの操作を言う |
| CR-8 | /code-review（nit） | `?view=app` で `.item-notes` の入れ物が残る | 直す | `html.view-app .item-notes` も隠す（中身は印と注記だけ）。`--browser` の隠す一覧と変異に足した |

### 2 パス目の採否（Verifier 反証 0 件・/code-review 指摘 9 件）

| # | 出所 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- | --- |
| CR2-1 | /code-review（important） | `説明の既定` の誤りだけで表・散文の検査が全部止まる | 直す | 違反に足すのを最後（早く返す道も含めて `finish` の直前）にした。試料 `explain-unknown-tables-still-checked`・変異 1 |
| CR2-2 | /code-review（nit） | CR-2 の陽性対照が `</main>` を消して倒れ、順序の句を判別しない | 直す | 欄だけを #stage の中へ移し、`</main>` を欄の後ろに残す変異にした |
| CR2-3 | /code-review（nit） | フォーカスを戻せるのはボタンと「→」だけ | 直す（主張を弱める） | mock.md と docstring をフォーカスを持てるきっかけに絞った（tabindex は足さない——表示・行・列をキーボードで押せるようにするのはこの周の範囲の外） |
| CR2-4 | /code-review（nit） | きっかけにフォーカスを戻すと説明の欄が「ボタンの遷移」になる | 記録だけ | Tab でそのきっかけにフォーカスしたときと同じ既存の振る舞い（focus で遷移を出し、blur で戻さない）で、この周が変えたものではない |
| CR2-5 | /code-review（nit） | 遷移の無いきっかけ・行き先が表に無い選びで前の選びが残る | 直す | きっかけを押したら先に閉じ、行き先が表に無い選びでも閉じる。`--browser` に行と変異（試料に遷移の無いボタン I-029 を S-002 に足した） |
| CR2-6 | /code-review（nit） | 読めないデザインシステムと誤った値で検査（4）と生成器（1）の止まる順が違う | 直す | 生成器で描画キットの後に読む。試料 `explain-bad-kit-unreadable`・変異 1 |
| CR2-7 | /code-review（nit） | `VIEW_SCRIPT` が `APP_VIEW` から作られていない | 直す | `APP_VIEW` から組み立てる |
| CR2-8 | /code-review（nit） | 同じ変異を 2 回当てている | 直す | 重複を消した（2 行の判定は `test-check-screens.py` が崩す） |
| CR2-9 | /code-review（nit） | `?view=app` で画面の ID と種別・描き方の失敗の表示が出る | 直す | ID と種別（`.screen-head .meta`）は隠し、描き方の失敗の表示は出すと mock.md に書いた |

### 狭いパス（Verifier 反証 1 件。直さずに人間に渡す）

| # | 指摘 | 扱い |
| --- | --- | --- |
| N-1 | CR2-5 の後半「行き先が表に無い分岐を選ぶと欄を閉じる」（`if (!follow(…)) closeChooser();`）は、試料も変異も踏んでいない（戻しても赤にならない） | 記録だけ（人間に渡す）。A6 の受入基準（「分岐を選ぶと遷移して欄は閉じる」）は遷移できる選びで測っており、この枝は行き先が表に無い（検査の違反の）表でだけ通る。測るには行き先の無い遷移の試料を `--browser` に足す——後続の周で拾える |

## 経験の還元（手順 8）

- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。PR #1818）
- PR 側の CI: 全部通った（`3da10f64`。deploy は PR では skipping）
- この周の起票: 0 件
- 効いた行: R-01
- 効いた行: R-02
- 効いた行: R-04
- 効いた行: R-05
- 効いた行: R-06
- 効いた行: V-01
- 効いた行: V-02

```dev-loop-gates
周の base: 3aa45d1f77269689b87aff5404010606f6ce712c
関門: Verifier 1 d7113d85e889e26e6fa1cd741d9c92ab77067338 反証=0
関門: /code-review 1 d7113d85e889e26e6fa1cd741d9c92ab77067338 指摘=8
関門: Verifier 2 9580f5c4002b11a656c21f282ba325ae47e02c5a 反証=0
関門: /code-review 2 9580f5c4002b11a656c21f282ba325ae47e02c5a 指摘=9
関門: 狭いパス 9580f5c4002b11a656c21f282ba325ae47e02c5a 578562935c633cd08417c8848966390add282cca 反証=1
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
受入基準: X1 満たす
マージの反映: ドキュメントとプラグインの配布
```
