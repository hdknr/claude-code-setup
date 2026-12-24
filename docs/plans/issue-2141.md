# Issue #2141: spec-loop: Red テストになったケースにも画面で確かめる印を付け、Issue の画面の受入基準に出す

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2145 --absent` の起動（2026-12-24）。親 Issue #2145。背景は #2126（案 A に利用者が決めた）。
- 使った線（出所: cruise の確かめた線——利用者の確認 2026-12-24T10:42:41Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.193.0 → 0.194.0。中間表現の新しい任意の鍵——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。

## 決めた形（Issue が「鍵の名前と形は周で決めてよい」とした分）

- 鍵 `also`、値 `["screen"]`（空でない配列・重複なし・書ける値は `screen` だけ）。無いことが「印なし」。
- 置き場所: `features[].cases[].also`（入出力のケースとトレースのケース）と `features[].tables[].rules[].also`（決定表の行）。
- 印のあるケース・行には `ref` が要る（本文に仕様の行を写す・後の #2142 が番号で結ぶため）。
- 本文の小見出しは `### 画面でも確かめる受入基準`。Red テストの表の後、`### Red テストにしない受入基準` の前。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — 印の形の検査・本文の小見出し・内訳の行・docstring
- `plugins/spec-loop/scripts/decision-table.py` — 決定表の行の鍵に `also` を許す
- `plugins/spec-loop/scripts/rebuild-scope.py` — 本文の Red テストの表の終わりを新しい小見出しでも読む
- `scripts/test-scaffold.py`・`scripts/test-decision-table.py`・`scripts/test-rebuild-scope.py` — 試料と変異
- `plugins/spec-loop/references/spec-ir.md` — 印の形と、付けるかを決める決まり（原本）
- `plugins/spec-loop/references/handoff-issue.md` — 本文の新しい小見出し
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 印を付ける手順・監査の結果の扱い
- `plugins/spec-loop/agents/ir-auditor.md` — 印の付け忘れを見る
- `notes/spec-loop-proposal-scaffold.md`・`notes/spec-loop-skills-qa.md`・`notes/spec-loop-tests-2.md` — 説明の追従
- `plugins/spec-loop/skills/*/SKILL.md`・`plugins/spec-loop/.claude-plugin/plugin.json`・`.claude-plugin/marketplace.json` — 版
- `docs/` の設計ドキュメント §8.2 の生成ブロック — `skill-metrics.py` が書く（変わるとき）
- `docs/plans/issue-2141.md` — この計画

触らない:

- `plugins/dev-loop/`（`readiness` が印を読むのは #2142。並行する周 #2139 が触っている）
- Red テストの中身・生成器（印はテストを変えない）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（印の形は有限の誤りの型で、決定的な試料と変異で見る）

周の大きさ: 1 つの決まり（印の形と付け方）をスクリプトと文書に写す周。原本は `spec-ir.md` の 1 箇所で、`handoff-issue.md`・`SKILL.md`・`ir-auditor.md`・docstring は指す。分けない理由: 印だけ・本文だけでは受入基準 1 を満たさない。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（入口）——印を書ける場所は 3 つ（入出力のケース・トレースのケース・決定表の行）、読む側は `scaffold.py` の書く生成・`--dry-run`・`--check` と、本文を読む `rebuild-scope.py`。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | Red テストにした印つきのケースが、Issue の本文に画面の受入基準としても出る（Red テストの表からは消えない）。内訳の行で、Red テストのうち画面でも確かめる件数が分かる | 3 つの置き場所の試料と変異 |
| 2 | 印の無い中間表現からの生成物（`scaffold/` 全部・Issue の本文）と標準出力は、今と同じバイトである | 差分テスト（下）・既存の全試料 |
| 3 | #2126 の表の 6 つの形それぞれで、印を付けるかどうかを判断できる決まりが `spec-ir.md` にある | 文面。`ref` を持つケースの 6 形を 1 つずつ当てる |
| 4 | `ir-auditor` の指示に、印の付け忘れを探すことが入っている（報告の形にも列がある） | 文面 |
| 5 | 印の形が誤り（知らない値・型違い・空・重複・`ref` なし）なら、`scaffold.py` がケースか行を名指しして止まり、何も書かない | 誤りの型ごとの試料と変異 |
| 6 | 本文を読む側（`rebuild-scope.py`）が、新しい小見出しの行を Red テストの表の行に数えない | 試料と変異 |
| 7 | 版が 3 か所で揃い、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: 設計ドキュメント §8.2 の生成ブロック（`skill-metrics.py` で書き直し、`--check` で確かめる）。図の書き出しは無い。
- 未証明: `ir-auditor` が実際に付け忘れを見つけるか（モデルの振る舞い。課金する Eval は回さない）。受入基準 4 は指示に入っていることまで。

## 差分テスト

差分テスト: あり

| 項目 | 記録 |
| --- | --- |
| 旧 | 周の base `28a1c990a512ebea38bf4ec095aba6e88436a706` の木（`git archive` でリポジトリの外に取り出す） |
| 新 | （回した後に書く） |
| 入力の出どころ | （回した後に書く） |
| 正規化した項目 | （回した後に書く） |
| 結果 | （回した後に書く） |
| 回した場所 | （回した後に書く） |

### 承認済みの変更の一覧

承認済みの変更: なし

## 既知の限界・決着済みの論点

- 印を足す・外すだけでも機能の指紋は変わる（v2 以降は「変更」として Issue になる。ケースは `回帰`）。印は画面で確かめる範囲を変えるので、そのままにする。
- 印は「画面でも確かめる」ことだけを言い、画面のどの部分かは言わない。仕様の行の原文が本文に写る。
- dev-loop の `spec-gap.md` は `### Red テストにしない受入基準` だけを名指しして写させる。新しい小見出しを写すかは dev-loop の側（#2142）で扱う。

## 未解決の判断・確認待ち

仕様の穴: なし（鍵の名前と形は、Issue が周に任せている）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2141-screen-mark`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2141`・起点 `origin/main`・base `28a1c990a512ebea38bf4ec095aba6e88436a706`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- この周の起票: 0 件
