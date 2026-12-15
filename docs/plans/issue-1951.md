# Issue #1951: spec-loop / dev-loop: 形式検査の環境の仮定（原子性・並行の数など）が scaffold の Issue に渡らず、実装が仮定を守るかを誰も見ない

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: spec-loop を minor（0.174.0 → 0.175.0。記録の任意の項目・機能の任意のキー・本文の小見出しの追加——既存の入力の生成物は同じバイト）、dev-loop を minor（2.34.1 → 2.35.0。`spec-gap.md` に節を足す——手順の追加）。
  marketplace・plugin.json・各プラグインの全 `SKILL.md` の 2 行。マージ直前に main が進んでいたら main の先端の版から上げ直す。

## Issue の 3 項目の扱い

1. **Formal Checker の報告と記録で、環境の仮定を `置いた前提` と分ける**——報告に列 `環境の仮定`（`formal-checker.md`）、記録の任意の項目 `環境の仮定`（`tree.md`・`formal-baseline.py` の `ITEMS`・`parse_assumptions`）。
   種類は `原子性`・`並行の数`・`失敗のしかた`・`順序` の 4 つ。`formal-tlc.md` の「行為をまとめたら原子的なこと」は `原子性` に書く。spec-review の記録の書き方に足す。
2. **`scaffold.py` が環境の仮定を Issue の本文に写す**——機能の任意のキー `formal`（対象の名前の配列。トレースのケースの `formal` も数える）が指す対象の記録から、
   `## 受入基準` の中の小見出し `### 環境の仮定（形式検査が前提にしたこと）` に写す。`formal` を書かない中間表現の生成物は前と同じバイト（書いて仮定の無い対象だけを指す機能は、小見出しが出ず、機能の指紋の行だけが違う）。
3. **dev-loop の `spec-gap.md` に環境の仮定の節（受入基準として扱う・証明できなければ未証明か BLOCKED）を足し、`test-scaffold.py` が小見出しの写しを突き合わせる。**

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた）

- **穴 1: 機能と形式検査の対象をどう結ぶか。** Issue は「機能が対応する形式検査のモデルの環境の仮定を本文に写す」とだけ書き、結び方を決めていない。
  - 選択肢: (a) 中間表現の機能の任意のキー `formal`（対象の名前の配列。トレースのケースの対象も数える）で明示する ／ (b) 機能の `source` の仕様と対象の記録の性質の根拠（`ファイル:行`）の一致から機械で引く ／ (c) 対象ごとに全部の機能に写す
  - **決めた値: (a)**。理由: どの対象がどの機能に効くかは書き起こす側の判断で、(b) は仕様の行の一致が機能の範囲と合わない・(c) は関係の無い機能に未証明を撒く。(a) なら `trace.formal` と同じ流儀で、機械は記録の在ることと形だけを見る。
  - 確認の Issue: #1977

## 変更範囲

触る:

- `plugins/spec-loop/agents/formal-checker.md` — 報告の列 `環境の仮定`（目安 8,000 字以内）
- `plugins/spec-loop/references/formal-tlc.md` — 原子性の書き先
- `plugins/spec-loop/references/formal-calls.md` — 前回の仮定の確かめ直し
- `plugins/spec-loop/references/tree.md` — 記録の項目 `環境の仮定` と節「環境の仮定」
- `plugins/spec-loop/references/spec-ir.md` — `formal` のキー
- `plugins/spec-loop/references/handoff-issue.md` — 小見出し
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 記録に写す行・委譲の引用文
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 機能の `formal` を書く指示（と版の 2 行）
- `plugins/spec-loop/scripts/formal-baseline.py` — `環境の仮定` の形（`parse_assumptions`・`parse_records`）
- `plugins/spec-loop/scripts/scaffold.py` — `formal` のキー・検査・本文の小見出し
- `plugins/dev-loop/skills/dev-loop/references/spec-gap.md` — 「環境の仮定」の節
- `scripts/test-formal-baseline.py` — 試料・変異
- `scripts/test-scaffold.py` — 試料・陽性対照・変異・写しの突き合わせ
- `CLAUDE.md` — formal-baseline・scaffold の行
- `docs/plugins/spec-loop.md` — 公開ページの記録の項目と引き継ぎの文
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック（版の行を動かす）
- `docs/plans/issue-1951.md` — この計画

触らない:

- `plugins/spec-loop/scripts/check-formal-rerun.py`・`formal-statechart.py`・`intake-code.py`——記録の読み方は `formal-baseline.py` を読み込むだけで、任意の項目を足しても動きは変わらない
- dev-loop の `SKILL.md` の本文——節を足さず（小見出し）、版の 2 行だけ
- `SECTIONS`（本文の節は 7 つのまま）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「環境の仮定」の小見出しを述べる箇所は `scaffold.py`・`handoff-issue.md`・`spec-gap.md`（`test-scaffold.py` が 2 つの文書と突き合わせる）。記録の項目は `formal-baseline.py`・`tree.md`（`test-formal-baseline.py` が突き合わせる）。
分けない理由: 3 項目とも同じ流れ（判定役が書く → 記録 → scaffold が写す → dev-loop が読む）で、項目 1 の項目名・種類を項目 2・3 が読む——分けると同じ試料と文書を 2 回直す。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——(a) Formal Checker が報告に書く、(b) spec-review・formal-baseline が記録に写す、(c) `scaffold.py` が本文に写す（書く生成・`--dry-run`・`--check`・`--red-check`・`--bundle`）、(d) dev-loop が本文を読む。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | Formal Checker の報告と記録で、環境の仮定が `置いた前提` と区別できる（別の列・別の項目。種類の語彙つき） | (a)(b) | `formal-checker.md`・`tree.md`・`formal-baseline.py` の `ITEMS`（`test-formal-baseline.py` が `tree.md` の表と突き合わせる）。形の違反・行が無い・`なし` の試料 |
| 2 | `scaffold.py` は機能が指す対象の記録の `環境の仮定` を受入基準の中の小見出しに写す。トレースのケースの対象も数える。指していない機能には写さない | (c) | `test-scaffold.py` の試料（陽性対照: 仮定あり→小見出しが出る。陰性: `formal` なし・行なし・`なし`） |
| 3 | `formal` を書かない中間表現の生成物は前と同じバイト。`formal` を書いて仮定の無い対象（行が無い・`なし`）だけを指す機能は、小見出しを持たず、機能の指紋の行だけが違う | (c) | `test-scaffold.py`（既存の試料が全部通る・小見出しを書かない試料） |
| 4 | `formal` の形（名前の形・空・重複・記録が無い）と記録の `環境の仮定` の形の違反は 1 で止まり、何も書かない | (c) | `test-scaffold.py` の試料と変異 |
| 5 | v2 以降: `formal` を足した機能は変更（modify）として本文に仮定が写る | (c) | `test-scaffold.py` の v2 の試料 |
| 6 | dev-loop の `spec-gap.md` に環境の仮定の節があり、確かめる手段の決め方・証明できないものの扱い（未証明・BLOCKED）・弱めて書き換えないことを言う | (d) | 読み比べ |
| 7 | `test-scaffold.py` が小見出しの定数を `handoff-issue.md` と `spec-gap.md` に突き合わせる（写しを言い換えると落ちる） | — | `test-scaffold.py` の写しの突き合わせ（陽性対照つき） |
| 8 | 本体の「守る」の行と変異が数で 1 対 1 以上で、足した行の変異が殺せる | — | `test-formal-baseline.py`・`test-scaffold.py` |
| 9 | 判定役の定義が目安の字数に収まる | — | `test-agent-prose.py` |
| 10 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）:
- **本物の Formal Checker（LLM）が `環境の仮定` の列を実際に書き分けること**——判定役の起動はこの周では回さない（`test-agent-prose.py` は字数と指し先だけ）。次の spec-review を回した最初の周で、報告の `環境の仮定` の列が埋まるかを見る。
- **dev-loop の周が実際に `### 環境の仮定` の節を読んで未証明・BLOCKED に分けること**——規範の文面で、振る舞いの Eval は回していない。

生成物: なし（`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` の測定で、版の行だけ動く。書き直した）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——種類は有限の語彙、試料の表で足りる）

差分テスト: なし（「振る舞いを変えない」は受入基準 3 の「同じバイト」で、既存の試料が全部通ることで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 機能のオブジェクトの指紋は `formal` の名前だけで、記録の `環境の仮定` の中身は入らない | 限界として文書化（`spec-ir.md`） | 仮定だけが変わった版は機能の変更に数えない。開発に渡すには `formal` を書き直すか作り直しの Issue を起こす。記録を指紋に入れると、形式検査を回し直すたびに全機能が変更になる |
| 機能と対象を機械で引く | 採らなかった | 穴 1。明示の `formal` |
| 仮定ごとに別の Issue にする | 採らなかった | 受入基準の下の小見出し（`Red テストにしない受入基準` と同じ流儀）。1 機能 = 1 Issue を崩さない |
| 仮定の真偽を機械で見る | 守らない | 書くのは判定役・確かめるのは dev-loop の周 |

## 関門の採否

（関門の後に書く）

## 未解決の判断

（無し）

## 経験の還元

- この周の起票: 1 件（仕様の穴 1 の確認の Issue——不在の線 `仕様の穴 = 推奨で決めて起票`）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1951-formal-env-assumptions`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1951`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `4cb9818e9e4316937ab561fed6f0f60ba2f1884a`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 手順 4 の完了: 実装・テスト（test-formal-baseline 127 件・104 変異、test-scaffold 772 件・610 変異、test-agent-prose）が緑
