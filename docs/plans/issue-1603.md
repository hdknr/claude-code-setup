# Issue #1603 — 画面が複数の機能を順に呼ぶところの分岐と画面の文言が、dev-loop まで決まらない

**不在の周**（cruise #1851 の子。`/dev-loop:cruise 1851 --absent` の起動・2026-12-04T00:31Z）。
線の出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた）——直す線 = 既定／仕様の穴 = 推奨で決めて起票／マージ = 関門を通ればマージ／
周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。

直す線: `既定`（出所: cruise の台帳の確かめた線）。

調査の結果は Issue のコメント（https://github.com/hdknr/claude-code-setup/issues/1603#issuecomment-7403996094）に置いた。

## 変更範囲

触る:

- `plugins/spec-loop/references/spec-exit.md` — 仕様チェックリストに「画面の結線」の行と節（案 1）
- `plugins/spec-loop/references/spec-scope.md` — 「画面の表」に「画面の文言の出どころ」（案 2）
- `plugins/spec-loop/agents/red-team.md` — 観点に画面の結線と文言の出どころ（案 1・2）
- `plugins/spec-loop/skills/spec-review/SKILL.md` — Planner が画面の結線を書くこと・Red Team への渡し方（案 1・2）。版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行だけ
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/screen-spec/scripts/check-screens.py` — 親を指すだけの子の画面の警告（案 3）
- `plugins/screen-spec/references/prose.md` — 警告の決まり（原本）
- `plugins/screen-spec/references/tables.md` — 検査の表の「散文」の行の警告
- `plugins/screen-spec/skills/*/SKILL.md` — 版の 2 行だけ
- `plugins/screen-spec/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 2 つのプラグインの版
- `scripts/test-check-screens.py` — 警告の試料・変異・定数の突き合わせ
- `docs/plans/issue-1603.md` — この計画

触らない:

- scaffold（`scaffold.py`・`spec-ir.md`・`handoff-issue.md`）——画面の結線の行を Issue の受入基準に写すことは、#1596 の対応の表と合わせて考える（Issue の本文のまま。確認の Issue に書く）
- `check-spec-exit.py`——画面の結線の行を機械で数えない（行が要る画面を決めるのも分岐を引くのも機械では決まらない——調査の 3）
- 案件の正本（手元に無い）
- 公開ページ（`docs/` の下）——spec-loop・screen-spec の決まりの写しは持っていない

依存の追加・更新: なし

仕様の振る舞い: なし（このリポジトリは spec-loop の正本ではない——`check-spec-writeback.py` が判定する）

プロパティテスト: なし（警告の判定は文の形と節の組の規則で、往復・冪等・等価・数値の境界ではない。入力の形は試料で 1 つずつ崩す）

差分テスト: なし（振る舞いを変えない周ではない——警告を足す周。警告の条件に当たらない入力の出力は、既存の試料の期待（「警告 0 件」を含む全文の照合）が見る）

生成物: なし（`check-screens.py` の出力・spec-loop の文書は生成物でない。`SKILL.md` の測定値の生成ブロックは dev-loop の設計ドキュメントで、spec-loop・screen-spec の `SKILL.md` の版の行は数えない——`skill-metrics.py --check` で確かめる）

同じことを述べている箇所の数:

- 画面の結線（案 1）: `spec-exit.md`（行と節が原本）・`red-team.md`（観点。指すだけ）・`spec-review/SKILL.md`（Planner の 1 行。指すだけ）= 3。原本は 1 つで、ほか 2 つは指すだけ
- 文言の出どころ（案 2）: `spec-scope.md`（原本）・`red-team.md`・`spec-review/SKILL.md`（渡し方）= 3。同上。既存の「見た目・配置・文言は見るな／見ない」が `spec-exit.md`・`red-team.md`・`spec-review/SKILL.md` の 3 箇所にあり、どれもサーバー側の振る舞いの突き合わせの限定として読めるよう、文言の出どころを指す
- 親を指すだけの警告（案 3）: `prose.md`（原本）・`tables.md`（検査の表）・`check-screens.py`（写し。テストが突き合わせる）= 3
- 分けない理由: 3 つの案は本文の「なぜ dev-loop まで残るか」の 3 つの原因に 1 つずつ当たり、どれも小さい。周を分けると、同じ Red Team の観点の節を 2 周が並べて触る

## デプロイ経路

マージで main に入り、プラグインの配布（版の 3 箇所）。`docs/` の公開ページは変えない。

## 受入基準

不変条件と、それを破りうる経路。

| # | 不変条件 | 経路（入口） | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| 1 | 仕様チェックリストに「画面の結線」の行があり、行が要る画面（種別 `dialog`・`flow`／画面の表の `機能` に 2 つ以上の機能／画面の表が無い正本では仕様が 1 つの画面から 2 つ以上の機能を順に呼ぶところ）と、4 つの分岐（呼び直した機能の結果が変わる・補助として読む機能が失敗する・最後の書き込みが失敗する・書き込みの応答が押す前の判定と違う）ごとに利用者に見せるものか「該当なし」と理由を書くことが決まっている | spec-review の Planner（`SKILL.md` 手順 2）・Red Team（`spec-exit.md` 全文を受け取る・`red-team.md` の観点）・scaffold（触らない） | `spec-exit.md` の行と節。Red Team の観点と Planner の 1 行が節を指す | 文書を読む（関門） |
| 2 | 画面の名前・題・確認や知らせの本文・欄の案内・空の値の表し方について、画面の表・散文の仕様書・見た目の正とするモックの 2 つ以上が書いていれば同じで、どれも書いていなければ共有の Q&A 表に起票する、という観点を Red Team が持ち、spec-review がそれを見よと渡す。既存の「見た目・配置・文言は見るな／見ない」と同じ文書の中で食い違わない | spec-review の Red Team への渡し方・`red-team.md`・`spec-exit.md` の「文書どうしの定義」・`spec-scope.md` の「画面の表」「見た目」 | `spec-scope.md` の原本。ほかは指す | 文書を読む（関門） |
| 3 | `check-screens.py` は、種別 `tab`・`dialog` の画面の仕様書で、13 の節がどれも表を出す印だけか親を指す文だけで（親を指す節が 1 つ以上）、`## 未決の論点` に未決定の印も Q&A の番号も無いとき、警告を 1 行出す。終了コードは変えない | CLI・spec-loop の `screen-gate.py`（子のプロセス。出力を写す）・`check-spec-exit.py --docs`・scaffold の関門・`write-screens.py`（`add` の後の検査） | `check_prose` から子の画面ごとに判定 | 試料（陽性対照: 親を指す文の形 3 つ——ID・ファイル名のリンク・`N/A。` の後ろの指す文） |
| 4 | 次では警告を出さない: 節の 1 つに子の画面だけの文がある・`## 未決の論点` に未決定の印か Q&A の番号がある・種別が `tab`・`dialog` でない・親を指す節が 1 つも無い（雛形の既定の文）・指す先が親でない画面 | 同上 | 判定の条件 | 試料（陰性対照）と、条件を 1 つずつ外す変異 |
| 5 | 警告の決まりの原本が `references/prose.md` にあり、`tables.md` の検査の表が指し、本体の定数（親を指す文の終わり）が原本と一致する | 本体・references | `test-check-screens.py` の突き合わせ（崩す陽性対照つき） | テスト |
| 6 | 版: spec-loop 0.153.0・screen-spec 0.25.0 を 3 種類（`marketplace.json`・`plugin.json`・`SKILL.md` の 2 行）にそろえる | 配布 | `check-plugin-versions.py` | 歯止め |
| 7 | 歯止めを全部回して緑・PR 側の CI が緑 | — | `check-all.py`（run-serial 越し）・`gh pr checks` | 歯止め |
| 8 | 案件の正本に案 1 の行を当てたとき、本文の 3〜5 が出る（陽性対照）。ほかの `dialog`・`flow` で同じ型が何件出るか | 案件の正本 | — | **BLOCKED**（案件の正本がこの環境に無い——道具・環境の欠落。マージの後に案件の正本で spec-review を回して件数で確かめる） |

必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（該当すれば）で渡す（4 つの受け渡し）。

この環境では証明できないもの（未証明）: なし（8 は環境が整えば証明できるので BLOCKED）。

## 未解決の判断・確認待ち

仕様の穴（不在の線で推奨により決めた。確認の Issue は PR を作った後に立てる）:

| 穴 | 選択肢 | 決めた値 | 理由 |
| --- | --- | --- | --- |
| 案 1（画面の結線の行）を入れるか・置き場所 | 入れる（`spec-exit.md` の仕様チェックリスト・Red Team が見る・scaffold は写さない）／入れない／scaffold まで写す | 入れる（scaffold は写さない） | 本文の 3〜5 の原因（分岐を書く単位が機能だけ）に直接当たる。scaffold に写すのは #1596 の対応の表と合わせて決める、と本文が言う |
| 案 2（文言の出どころ）を入れるか・置き場所 | 入れる（`spec-scope.md` の「画面の表」を原本、Red Team が見る）／入れない | 入れる | 本文の 1・2 の原因（文言を突く判定役がいない）に当たる。`spec-scope.md` は既に「項目の名前・入力チェックとエラーメッセージは共有の Q&A 表」と決めており、文言はその延長 |
| 案 3（親を指すだけの子の画面の警告）を入れるか・判定の形 | 入れる（警告・止めない。文の終わり `とおり`・`通り`・`と同じ` と、親の画面ID か仕様書のファイル名を含む文だけの節）／入れない／違反にする | 入れる（警告） | 本文の 3 つ目の原因。言い回しは列挙しきれないので止めない |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1603-screen-wiring`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1603`・起点 `61a49499`・base（`origin/main` の merge-base）`61a49499250233b749e25fc38f372721061026a5`
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡: 実験なし（試料はテストの中で陽性対照と陰性対照を並べる）

```dev-loop-gates
周の base: 61a49499250233b749e25fc38f372721061026a5
```

## 既知の限界・決着済みの論点

（関門の指摘と採否はここに 1 件 1 行で書く）

## 手順 8（マージの前に書く）

- この周の起票: 3 件（仕様の穴の確認の Issue 3 件——不在の線で推奨により決めた案 1・2・3。番号は PR を作った後に足す）
