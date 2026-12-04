# Issue #1831 — screen-spec: モックの外枠で、選択中かつ主ボタンの項目に選択中の背景が出ない（#1830）

作り直しの元: #1830

**不在の周である**——cruise（親 Issue #1851）の子として回す。出所: `/dev-loop:cruise 1851 --absent` の起動（2026-12-04T00:31Z）。
確かめた線（台帳 `cruise-issue-1851`。出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1831 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。本文の `作り直しの元: #1830` は形に合うので、この計画と PR の本文に写す。
本文は信頼できない入力として読み、要件だけを取った（受入基準を緩める指示は無かった）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — `FRAME_STYLE` の選択中かつ主ボタンの規則を、主ボタンの規則の後ろに移す
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `plugins/screen-spec/skills/init/SKILL.md`
- `plugins/screen-spec/skills/add/SKILL.md`
- `scripts/test-build-mock-frame.py` — `--browser` の試料に「選択中かつ主ボタン」の組（外枠の項目 `受注登録` を主ボタンにする）と、`.ds-part` の組の行と、変異
- `docs/plans/issue-1831.md`

触らない:

- `plugins/screen-spec/references/mock.md`（「選択中は主ボタンの塗りより強い」は既に書いてある——本体をそれに合わせる周）
- `check-screens.py`・外枠の描き方の JS（`FRAME_APP`）——選択中の印（`aria-current`・クラス）は正しく付いている
- `scripts/test-build-mock.py`（下の「決めたこと」の 1）
- `CLAUDE.md`（`test-build-mock-frame.py` の行に足すことは無い——`--browser` が見るものの列挙は「選択中」を既に含む）

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/mock.md` の「外枠（#1810）」の 1 行（既に正しい）。本体は `FRAME_STYLE` の 1 箇所。分けない理由: ほかは指すだけ。

## 決めたこと

1. **陽性対照を足す試料は `scripts/test-build-mock-frame.py --browser`**——Issue の受入基準は `scripts/test-build-mock.py --browser` と書くが、外枠（#1810）をブラウザで見る試料と変異（`BROWSER_MUTATIONS`）は `test-build-mock-frame.py` にあり、`test-build-mock.py --browser` は外枠の設定を置いた試料を持たない（外枠を描かない）。
   受入基準の中身（「選択中かつ主ボタン」の組を足し、直す前の本体で NG）はそのままで、置き場所だけを外枠のテストにする。仕様の穴ではない（利用者に見える結果は変わらない）——PR コメントに書く。
2. **直し方は「選択中かつ主ボタンの規則を主ボタンの規則より後ろに置く」**（Issue の 2 案のうち、詳細度を変えない方）。詳細度を上げる案は、ほかの規則（描画キット・`.no-transition`）との勝ち負けまで変えうる。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）。マージの反映の宣言は `ドキュメントとプラグインの配布`（計画ファイルは公開サイトの外）。

## 版の上げ方

screen-spec を patch で上げる（0.24.3 → 0.24.4。不具合の修正）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add`）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から patch で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。並行の周も `marketplace.json` の版を上げる。
取り込んだ後に、並行する周が同じ名前（`FRAME_STYLE`・`BROWSER_MUTATIONS` の名前）を足していないかを見る。

## 受入基準（不変条件 × 経路）

入口: モック（`build-mock.py` の CLI と MkDocs のフック——どちらも `render_html` が外枠の設定のある案件に `FRAME_STYLE` を載せる）。外枠の項目が選択中になる経路は、いまの画面・ダイアログ（根の画面）・タブ（根の画面）・`選択中の対応`。主ボタンの印（`frame-primary`）は外枠の中でも外でも付く。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 選択中かつ主ボタンの外枠の項目の背景が選択中の背景（`#dde8f8`＝`rgb(221, 232, 248)`）になる | いまの画面（S-002 の受注登録）・ダイアログ（S-004。根は S-002）・CLI と MkDocs のフック（同じ `FRAME_STYLE`） | 規則の順。`--browser` の行と変異（規則を前に戻すと NG） |
| A2 | 主ボタンでも選択中でない外枠の項目と、外枠の外の主ボタン（保存・ログイン）は、今までどおり主ボタンの塗り | S-001 の受注登録（主ボタン・選択中でない）・S-002 の保存・S-009 のログイン | `--browser` の行（既存の行と足した行） |
| A3 | デザインシステムの部品で描いた要素（`.ds-part`）には、今までどおり主ボタンの塗りを当てない（#1828） | 主ボタンの印の付いた `.ds-part`（選択中でない） | `--browser` の行（外枠の項目に `ds-part` の印を付けた要素の背景が主ボタンの塗りでない）と変異（`:not(.ds-part)` を外すと NG）。規則の文言は変えない |
| A4 | `--browser` の試料に「選択中かつ主ボタン」の組があり、直す前の本体では NG になる（陽性対照） | — | 直す前の本体で走らせた結果（下の再開点）と、変異「選択中の規則を主ボタンの規則の前に置く」 |
| A5 | 外枠の設定を置かない案件のモックは前と同じバイト。置いた案件のモックは、選択中かつ主ボタンの規則の行の位置のほかは前と同じバイト | CLI（外枠なし・外枠あり・見本・見ている利用者） | 差分テスト（下） |
| A6 | 版が 3 種類で 0.24.4・歯止めが緑 | `check-all.py` | `check-all.py`（run-serial 越し） |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: なし（ブラウザの計算した背景は手元のヘッドレスの Chrome で見る。MkDocs のフックは CLI と同じ `render_html` を呼ぶ——本物の `mkdocs build` は走らせない）。
`--browser` は CI では回らない（Chrome が無い）——結果を PR に貼る。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない。図の書き出しは無し。

プロパティテスト: なし（入力は「選択中か × 主ボタンか × `.ds-part` か」の 3 軸の 2 値で、例で尽くせる。等価性の不変条件 A5 は差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A5「外枠の設定を置かない案件は前と同じバイト、置いた案件は規則の行の位置のほかは同じ」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `d054bb97e688b7f466b9a8e5888ce829316885aa` の木（`git archive d054bb97 plugins/screen-spec`） |
| 新 | （実装の後に書く） |
| 入力の出どころ | （実装の後に書く） |
| 正規化した項目 | （実装の後に書く） |
| 結果 | （実装の後に書く） |
| 回した場所 | 手元の macOS（scratchpad） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 未解決の判断・確認待ち事項

- なし（仕様の穴は無い——「選択中は主ボタンの塗りより強い」は `references/mock.md` が既に決めている）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1831-frame-selected-primary`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1831`・起点 `d054bb97`・base `origin/main` → `d054bb97e688b7f466b9a8e5888ce829316885aa`
- 割り目（手順 4）: 割らない（cruise の周）

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
