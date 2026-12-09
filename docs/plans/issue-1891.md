# Issue #1891: spec-review が連携先のシステムの契約と突き合わせずに抜ける（照合先が無いと黙って縮退する）

- 範囲は利用者と `AskUserQuestion` で決めた（2026-12-09。3 問とも推奨）:
  1. 直す線: **既定**（出所: 手順 3 の回答、2026-12-09）。
  2. 「連携あり」の判定は**スキルの判断（散文）**——表の行（入出力の一覧・関係者の表の連携先・基盤要件の連携の行）・聞き取りの記録・仕様と要求の文面から決め、迷ったら訊く。スクリプトは足さない。
  3. 契約の正は**共有の Q&A 表で利用者が決め、決まったら仕様の連携の箇所に `契約の正:` で書く**。手元の clone のパスは正本の `CLAUDE.md` の `連携の照合先:` の行（版の外）。
- Issue のコメント（持ち主）の「ヒアリングすべき: 他システムとの連携があるか・どのシステムとどの様に連携するか」も範囲に入れる（req-loop の初回ヒアリング）。

## 変更範囲

触る:

- `plugins/spec-loop/skills/spec-review/SKILL.md` — 「はじめに」の表に連携の照合先の行・手順 3 の起動前の確かめに連携の照合先と照合先の鮮度・Domain Checker に渡すもの・手順 7 の報告
- `plugins/spec-loop/agents/domain-checker.md` — 観点「連携の契約との食い違い」と、見た照合先の鮮度の報告
- `plugins/spec-loop/references/tree.md` — 節「連携の契約（#1891）」（`連携の照合先:` の行・`契約の正:`・食い違ったときの扱い）
- `plugins/spec-loop/references/hearing.md` — 型に「他のシステムとの連携」を足し、落とし先
- `plugins/spec-loop/references/spec-scope.md` — 「決める順」の 5 から契約の正の節を指す 1 文（要るなら）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1891.md` — この計画

触らない:

- spec-loop の `scripts/`（判定は散文——上の 2）・抜ける条件（`spec-exit.md` の条件 1〜5 は変えない。連携の照合先が無いまま進めても抜ける条件は変えない）
- `formal-baseline` の SKILL.md（手順 3 の 1〜3 だけを当てる。連携の照合先の確かめは新しい 4 にして Formal Checker の回には掛けない）
- `autopilot` の SKILL.md（手順 3 の照合先の不足で止まる場面に、そのまま入る）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（振る舞いを変えない周ではない——スキルの手順を足す）
プロパティテスト: なし（散文の変更で、入力の空間を持つ関数を足さない）

周の大きさ: 連携の照合先の決まりを述べる箇所は 4 つ（tree.md の節が原本・spec-review の SKILL.md の「はじめに」の表と手順 3・domain-checker.md）と hearing.md の 1 項。
分けない理由: 原本は tree.md の 1 節にし、ほかは指すだけにする。Domain Checker の観点は渡す側（SKILL.md）と受ける側（agent）で対になるので同じ周で入れる。

## デプロイ経路

ドキュメント（GitHub Pages）とプラグインの配布（マーケットプレイスの版）。マージで両方に乗る。

## 受入基準

経路（入口）: (a) spec-review の 1 回目のレビューの手順 3、(b) 2 回目のレビュー（手順 5 で手順 3 を確かめ直す）、(c) autopilot から回る spec-review（訊く場面は止まる）、(d) formal-baseline（手順 3 の 1〜3 だけ）、(e) req-loop の初回ヒアリング、(f) Domain Checker の起動（渡すもの）、(g) 手順 7 の報告。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 仕様・要求に外部のシステムとの連携（作成・照会・知らせ・認証）があるのに、その連携先の `連携の照合先:` の行が無い・読めないとき、判定役を起動する前に名指しし、`用意してから呼び直す`／`用意せずに進める` を訊く——黙って照合先なしで進まない | (a)(b)(c) | SKILL.md 手順 3 の新しい 4 と「足りなければ」の段落を読む。autopilot の止まる場面（手順 3 の照合先の不足）に入ることを読む |
| 2 | 「連携あり」の判定の材料と、迷ったら訊く向きが書いてある。連携が無いと判定できる場合（材料のどれにも出ない）は訊かない | (a) | tree.md の節と手順 3 を読む |
| 3 | Domain Checker に、連携先ごとの照合先と、契約の突き合わせの観点（認証の方式と発行元・endpoint と口の名前・冪等性と再送の結果・エラーの形・知らせの schema）を渡し、食い違いの振り分けの案は契約の正で決める——連携先の文書が正で利用者の決定が値を決めていないときだけ「仕様を直す」（`spec-scope.md` の「決める順」の 5 の既存の決まり #1875 と食い違わない）、ほかは「共有の Q&A 表に起票する」 | (f) | SKILL.md の渡すものと domain-checker.md の観点が同じ 5 項目を挙げる |
| 4 | 契約の正の置き場所（Q&A で決め、仕様に `契約の正:`）と、食い違ったときの扱い（共有の Q&A 表へ起票。仕様を連携先に黙って合わせない）が tree.md にあり、ほかは指すだけ | — | tree.md の節を読む。ほかの箇所が列挙を複製していないことを grep |
| 5 | 照合先が git の clone なら最後のコミットの日付を取り（読むだけ。fetch しない）、Domain Checker に渡し、報告（判定役の「見た照合先」と手順 7）に出す | (a)(f)(g) | SKILL.md・domain-checker.md を読む |
| 6 | formal-baseline は連携の照合先を求めない（手順 3 の 1〜3 だけ） | (d) | formal-baseline の SKILL.md が「1〜3」を指したまま、新しい確かめが 4 であることを読む |
| 7 | req-loop の初回ヒアリングが、他のシステムとの連携の有無・どのシステムとどう連携するか・契約の正を聞き、落とし先（聞き取りの記録・関係者の表・決まらないことは Q&A）がある。型の番号を指す箇所が食い違わない | (e) | hearing.md を読む。「下の 8」などの番号の参照を grep |
| 8 | 版の 3 種類が揃い、歯止めが全部緑 | — | `check-plugin-versions.py`・`check-all.py` |

この環境で証明できないもの（未証明）: **本物の spec-review・Domain Checker を回したときに、連携のある案件で実際に名指しが出て、食い違いを挙げるか**——判定役と `claude` を起こさない（課金）。人間のレビューに回す。
Issue の「確かめていないこと」の 2（Domain Checker の時間とトークンの増え方）も測らない。

## 生成物

生成物なし（drawio・`SKILL.md` の測定値は dev-loop の `SKILL.md` だけを測る——spec-loop の `SKILL.md` は対象外）。`skill-metrics.py --check` は check-all で回る。

## 未解決の判断

なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1891-integration-contract-check`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1891`・起点 `121e8d6a`・base（`origin/main` の merge-base）`121e8d6a83cfe1eed3e4efe73ed0d7dac3a44a3f`
- 実装: `4f683768`（check-all 緑。手元で `check-plan-counts.py` だけ件数の行を足して直した）
- 関門: 1 パス目を起動（2026-12-09）。Verifier（`dev-loop:dev-loop-verifier`・sonnet）の報告 `/private/tmp/claude-503/s/172357750487/scratchpad/gate-1891-verifier-1-20261209T051528Z.md`・`/code-review` の報告 `/private/tmp/claude-503/s/172357750487/scratchpad/gate-1891-code-review-1-20261209T051528Z.md`
- 1 パス目の指摘対応の起点: このコミット（計画ファイルの更新だけを足したもの）——下の関門の記録の `base` の次に当てる
- 割り目（手順 4）: 割った（`/clear` して `/dev-loop 1891` で再開した）
- 交絡を潰した手順: 実験なし

## 既知の限界・決着済みの論点

- 「連携あり」をスクリプトで決めない（利用者の決定 2026-12-09）——文面だけに出る連携を拾うには判断が要る。誤って訊く側に倒す。
- 連携の照合先が無いまま `用意せずに進める` を選んでも、抜ける条件は変えない（Issue の提案は「訊く」までで、抜ける条件の強化は求めていない）。手順 7 で見なかった連携先を名指す。

## 手順 8 の記録

- この周の起票: 0 件（起票の候補なし）
