# Issue #1895: 実装が処理を非原子的な 2 段に分けたときの競合を、コードのモデルで表せない

- 起点: pstack の `maintain-formal-verification-skill`・`create-formal-verification-skill` と比べて見つけた穴（Issue 本文）。`formal-sync.py rerun` は対応の行為の定義のほか（`VARIABLES` を含む定義の外の行・`Init`・`Next`）を変えたコードのモデルを `判定できなかった` にするので、途中の状態の変数を足せず、2 段の間の割り込みをコードのモデルに書けない。
- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1901 --absent` の起動（2026-12-09T07:50Z）、利用者の確認（起動時 2026-12-09T07:50:17Z、配布を見せて確かめた）。台帳 `issue-1901` の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ（マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: **既定**（出所: cruise の確かめた線）。

## 方針

- コードのモデルに、**足した変数のための 3 つの形だけ**を許す（ほかは今までどおり `判定できなかった`）:
  1. 定義の外の行に、保存したモデルの一覧のどのファイルにも出ない名前だけを宣言する 1 行の `VARIABLE(S)`。
  2. Init の定義（`.cfg` の `INIT`、`SPECIFICATION` 形では `Spec` の本文の最初の `[]` より前の定義）の後ろの行に `/\ <足した変数> = <式>`——足した変数ごとにちょうど 1 回。式はプライムも足した変数も使わない。
  3. ほかの定義の後ろの行に `/\ UNCHANGED <足した変数>`（`<<…>>` も）——対応の行為を（たどって）使う定義（`Next` など）には足せない。
- 性質・制約などが（たどって）使う定義と、Init が使う補助の定義には 1 行も足せない（足した変数が性質と Init の判定に効かないことの機械の確かめ）。
- 対応の行為は今までどおり書き直してよい——段ごとの行為の選択肢（`Reserve(u) == ReadFree(u) \/ WriteBook(u)`）に書き直し、足した変数を使う。空振りの確かめ（#1896）は内側の行為の見出しを足すので、段に分けた行為もそのまま数える。
- 受入基準の案の 1 つ目の「例」（途中の状態の変数と分けた段の行為を足す）をそのまま採った。足した変数を書き直さない行為が決めなければ TLC が `not completely specified` で止まる（本物の TLC 2.19 で確かめた）ので、`UNCHANGED` を足す形が要る。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py` — `weakened` の足した変数の 3 つの形・docstring（弱めて通さない・守る・守らない）
- `plugins/dev-loop/skills/dev-loop/references/formal-sync.md` — 手順 2（段に分けて書く）と「関門に渡す」
- `plugins/spec-loop/agents/formal-checker.md` — 行為をまとめる項の括弧（formal-sync が段に分けて走らせ直せる）
- `scripts/test-formal-sync.py` — 試料（段に分けた写し・弱める形）・変異・`--tlc`（本物の TLC での陽性対照）
- `CLAUDE.md` — `formal-sync.py`・`test-formal-sync.py` の行
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック（`references/formal-sync.md` の行数）
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1895.md` — この計画

触らない:

- spec-loop の `check-formal-rerun.py`・`formal-baseline.py`・`check-tlc.py`（読み込むだけ）
- `touched`・`check`・空振りの確かめ（`vacuous`・`coverage`）の振る舞い
- Formal Checker が仕様のモデルを性質の水準で書く決まり（仕様のモデルは原子的な行為のまま——段に分けるのは実装の周のコードのモデル）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（振る舞いを意図して変える周。変えない部分——足した変数の無いコードのモデルの判定——は既存の試料 84 件が見る）
プロパティテスト: なし（入力は TLA+ の本文の決まった形の行で、往復・冪等・数値の境界の性質を持たない。許す形と許さない形は例の試料で両側を置く）

周の大きさ: 「コードのモデルで変えてよいもの」を述べる箇所は 5 つ（本体の docstring・`references/formal-sync.md` の手順 2 と「関門に渡す」・`formal-checker.md` の括弧・`CLAUDE.md` の 2 行・テストの docstring）。分けない理由: どれも同じ機能の説明で、原本は本体の docstring（ほかは指すか要約）。

版: dev-loop を 2.32.0 → **2.33.0**（能力の追加なので minor）、spec-loop を 0.161.0 → **0.161.1**（Formal Checker の定義の記述の修正なので patch）。親は版を割り当てない（cruise の `references/parallel.md` の「版とマージの順」）——マージの直前に main がどちらかの版を進めていたら、取り込んで次の版へ上げ直す（CLAUDE.md の「並行する周は、同じ版に上げて衝突する」）。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）とドキュメント（GitHub Pages。`docs/plans/` もサイトに載る）。マージで両方に乗る。

## 受入基準

経路（入口）——判定に入るのは (a) `formal-sync.py rerun`（CLI・`main()`）の `weakened` だけ。結果を使う側は (b) 周の手順 3（計画に写す行）と (c) `check`（計画の行を読む——結果の値の集合は変わらない）。周の手順の文書 (d) `references/formal-sync.md` が書き方を渡す。

| # | 不変条件 | 経路 | 確かめ方 |
| --- | --- | --- | --- |
| 1 | コードのモデルで、実装が行為を複数の段に分けていることを表せる——足した変数の 3 つの形（宣言の行・Init の初めの値・書き直さない行為の `UNCHANGED`）と段の選択肢に書き直した行為を足した写しは、弱めた違いにならず TLC まで走る（`反例なし` なら 0） | (a)(b)(d) | 試料「変数を足して行為を 2 段に分ける」（INIT 形）・「SPECIFICATION 形で変数を足して 2 段に分ける」が 0。変異「足した宣言の行を読まない」「SPECIFICATION 形の Init を読まない」で赤。本物の TLC で段の間を排他にした写しが `反例なし`（`--tlc`） |
| 2 | 足すことを許した形でも、性質を弱めて通す形は `判定できなかった`（4）——性質・制約などが使う定義と Init が使う補助の定義に足す・Init に足した変数でない条件や `=` でない形を足す・初めの値を 0 回か 2 回決める・初めの値に足した変数を使う・書き直さない行為にガードや保存したモデルの変数の `UNCHANGED` を足す・対応の行為を使う定義に `UNCHANGED` を足す・保存したモデルにある名前を宣言する・保存したモデルの宣言の行に混ぜる・変数を足さずに連言を足す | (a) | 試料 13 件が 4（理由の語つき）。変異 11 件で赤 |
| 3 | 足した変数が性質・Init の判定に効かないことを機械で確かめる——性質・制約の定義（たどって）と Init の補助の定義は保存したモデルと同じ本文（足した名前が出ない）、Init に足すのは足した変数の `=` だけ、ほかに足すのは `UNCHANGED <足した変数>` だけ | (a) | 受入基準 2 の試料のうち、性質に足す・Init の補助に足す・Init に保存したモデルの変数の条件を足す・初めの値を 2 つ決める・ガードを足すの 5 件と、その変異 |
| 4 | 陽性対照: 原子的な行為を非原子的な 2 段に分けたコードのモデルで、競合の反例が出る（`反例あり（コードの不具合）`。1） | (a)(b) | CI: 偽の TLC で段に分けた写しが TLC まで走り、反例を 1 にする試料。**本物の TLC**（`--tlc`、手元）: 空きを確かめて確保する `Reserve` を「読む」→「書く」に分けた写しで二重確保の反例（1）、#1895 より前の形の本体では同じ写しが `判定できなかった`（4）——直す前の赤・直した後の緑 |
| 5 | 足した変数の無いコードのモデルの判定は変わらない | (a)(c) | 既存の試料 84 件と変異 62 件が全部同じ結果 |
| 6 | docstring の「守る」に足した行ごとに変異がある | — | 守るに 8 行足し、変異 13 件（受入基準 2・1 の分）が全部赤 |
| 7 | 版の 3 種類（marketplace・plugin.json・全 SKILL.md の 2 行）が dev-loop 2.33.0・spec-loop 0.161.1 で揃い、生成ブロックが新しい | — | `check-plugin-versions.py`・`skill-metrics.py --check`・`check-all.py` |

必須要件の掛け算: 受入基準を両方の関門に渡す × 2 パス = 4 つの受け渡し（2 パス目が該当なしなら初回の 2 つ）。

生成物: あり——`docs/plugins/dev-loop-design.md` の §8.2 の生成ブロック（`references/formal-sync.md` の行数）。`skill-metrics.py --check` で鮮度を見る。

この環境で証明できないもの（未証明）:
- CI で本物の TLC を回すこと——CI に TLC は無い（テストは偽の TLC）。本物の TLC での陽性対照（受入基準 4）は手元の TLC 2.19（tla2tools v1.7.4）で `--tlc` を回した——言えるのはこの 1 版と、試料の Booking のモデルの形まで。

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1895-formal-sync-split-steps`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1895`・起点 18ceccf4・切った元の参照 `origin/main`・base `18ceccf4bceaa688b9b6930be32c7a466db8cb47`
- 割り目（手順 4 の完了）: 割らない（cruise の周）
- 実機確認（本物の TLC 2.19・tla2tools v1.7.4、2026-12-10）: `python3 scripts/test-formal-sync.py --tlc "java -XX:+UseParallelGC -cp <jar の絶対パス> tlc2.TLC"` で 5 件 OK——原子的なまま 0（反例なし）・2 段に分けて割り込める 1（反例あり（コードの不具合））・段の間を排他にした 0（反例なし。空振りでない: Reserve が 4 回、内側の行為 ReadFree・WriteBook を足した）・書き直さない行為に `UNCHANGED` を書かない 4（コードのモデルの本体が通らない——TLC の `not completely specified`）・#1895 より前の形の本体で 2 段に分ける 4（定義の外の行）
- 交絡を潰した手順: 本物の TLC の回で、4 になった試料が TLC が走らずに 4 になっていないかを、保存したモデルの本体が `反例なし` で走った行を各回に求めて潰した（最初の回は `HOME` を差し替えた中で利用者の `tlc` の包みが jar を見つけられず、TLC が走らないまま 4 の 2 件が「期待どおり」に見えた——呼び方を `HOME` に依らない形にし、走った行を条件に足した）。

```dev-loop-gates
周の base: 18ceccf4bceaa688b9b6930be32c7a466db8cb47
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 段に分けた行為の、全部の段が起きるか | 採らなかった（機械では見ない） | 空振りの確かめは行為の単位（#1896 の「書き直した行為の全部の分岐が起きるか」と同じ）。書く段が起きない書き直しは関門が見る（`references/formal-sync.md` の「関門に渡す」に足した） |
| 足した連言の行の字下げ | 採らなかった（読まない） | `UNCHANGED <足した変数>` はいつでも満たせ、Init の `=` は足した変数の値を 1 つ決めるだけなので、どの分岐に掛かっても保存したモデルの変数の動き方は変わらない。掛からなかった行為が足した変数を決めなければ TLC が止まる（4） |
| 対応に挙げた行為（`Reset` など）に足した変数のガードを書く | 採った（書き直しとして許す） | 対応の行為は今までどおり書き直してよい——今のコードがすることの写し方は関門が見る（#1178 からの自己申告の範囲） |
| 仕様のモデル（Formal Checker）を段に分けること | 採らなかった | 仕様のモデルは性質の水準（`formal-checker.md`）。段に分けるのは実装の周のコードのモデルで、`formal-checker.md` の括弧はそれを指すだけにした |
| `--tlc` を CI で回すこと | 採らなかった | CI に TLC が無い。`test-build-mock.py --browser` と同じく手元で回して PR に貼る |

## 経験の還元（手順 8）

- この周の起票: 0 件（不在の cruise の周で、周の中の起票はしない——確認の Issue は親が立てる。周の途中の課題は振り分けて PR コメントに書く）
