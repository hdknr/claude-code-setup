# Issue #1942: formal-tlc.md の「変数に依る置き換えでは名前つきの INSTANCE の手が効かない」を直す

- 利用者が居る周（2026-12-11）。直す線: **既定**（出所: 計画ファイルに書いた既定——`.claude/dev-loop.md` に `直す線:` の行が無く、この周では訊いていない。周の差分は文面 1 箇所で、既定と広げるで直す範囲が変わらない）。
- 版の上げ方: **spec-loop を patch で上げる**（0.168.0 → 0.168.1。記述の修正。`marketplace.json`・`plugin.json`・spec-loop の `SKILL.md` 8 本の 2 行）。
- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` が 0 を返すことで確かめる）
- 形式検査のモデル: このリポジトリに `docs/v<n>/spec/formal/` は無い
- 差分テスト: なし（振る舞いを変えない周ではない——文面の誤りを直す）
- プロパティテスト: なし（コードを変えない）
- 生成物: なし（`formal-tlc.md` から生成するものは無い。`skill-metrics.py` の生成ブロックは spec-loop の `SKILL.md` を測らない——`--check` で確かめる）

## 背景と、手元で測ったこと

Issue の測定を、著者が手元で測り直した（scratchpad の `m1942/`。TLC 2.19 of 08 August 2024・tla2tools v1.7.4・3,001 状態・`-workers 1`・`Finished in` の秒。`Heavy` は `big == [i \in 1..N |-> i]`）:

| 形 | 秒 |
| --- | --- |
| `H(n) == INSTANCE Heavy WITH N <- n` を `H(200000 + (x % 2))!big` で直に使う | 6 |
| `H == INSTANCE Heavy WITH N <- 200000 + (x % 2)` を `H!big` で使う | 6 |
| `F == [n \in {200000, 200001} \|-> H(n)!big]` に上げて `F[200000 + (x % 2)]` | 1 |

どれも 3,001 状態を全部たどり、不変条件の違反は無かった（判定は同じ）。1 回ずつの測定。

## 変更範囲

触る:

- `plugins/spec-loop/references/formal-tlc.md` — 「検査が重いとき」の 2 の、効かない条件の 1 文（198 行目）と、変数に依る置き換えを `F` に上げる形と測定
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行だけ
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1942.md` — この計画

触らない:

- `plugins/spec-loop/agents/formal-checker.md`——「検査が重いとき」を `formal-tlc.md` に指すだけ
- #1940 の残課題 P2-3（`LET` の速い形）・P2-4（見分け方の行から 2 につながらない）——Issue の「範囲の外」

複製の数: 同じ主張（変数に依ると効かない）を述べている箇所は `formal-tlc.md` の 198 行目の 1 箇所。171 行目（見分け方）は「試す」と指すだけで否定を言わず、195 行目は直書きの形の測定（真）。分けない。

## 受入基準

不変条件と、それを破りうる経路（読み手が「この手は効かない」と読む入口）:

1. **測った範囲を越える否定を言い切らない**——経路: 198 行目の文・195 行目（「速くならなかった」を一般の否定と読む）・171 行目の見分け方・`agents/formal-checker.md` から指される入口。どれも「変数に依るなら効かない」と言い切らないこと。
2. **変数に依る置き換えを `F` に上げる形と、その測定（直書き 6 秒・`F` 1 秒の程度）・TLC の版・状態数が書いてある**。
3. **書いた測定が事実である**——著者の手元の測定（上の表）と、関門が自分で走らせた結果が一致する程度。
4. **版を 3 箇所で上げる**（`marketplace.json`・`plugin.json`・spec-loop の `SKILL.md` 全部）。`check-plugin-versions.py` が通る。
5. **`formal-tlc.md` の文面の決まり**（`test-agent-prose.py`: 400 字を超える行が無い・Issue 番号を 2 つ持つ文が無い・コードスパンの外の括弧の入れ子が無い）を守る。
6. 掛け算: 1〜5 を Verifier と `/code-review` の両方に、2 パス目にも渡す。

証明できないもの（未証明）: 他の TLC の版（正式版の v1.8.0）・他の試料での速さ——文面は「測った範囲までしか言えない」と書く。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1942-formal-tlc-var-lift`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1942`・切った元の参照 `origin/main`・base `16b93064814feb36afa57c6f21decd9c276d08cf`
- 実験: 上の測定。交絡——「`F` が速いのは不変条件を評価していないから」の候補は、3 形とも 3,001 状態をたどり違反無しで終わったことと、直書きの 2 形（陽性対照: 遅い側）が同じ試料で 6 秒になることで潰した。

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 195 行目（名前つき・引数なしでも変数に依ると 6 秒）を消すか | 残す | 直書きの形の測定として真。すぐ後に `F` に上げる形を置く |

## 手順 8（マージの前に書く）

- この周の起票: 0 件（起票の候補なし。#1940 の残課題 P2-3・P2-4 は別に扱う）
