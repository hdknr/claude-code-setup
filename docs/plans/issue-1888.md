# Issue #1888 — spec-loop: Domain Checker を、Fable が使えるなら Fable で呼ぶ方針にする

利用者が居る周（出所: 利用者の `/dev-loop:dev-loop 1888`・2026-12-09）。読み込んだ dev-loop は 2.31.2（キャッシュ）。

直す線: `既定`（出所: 手順 3 の回答・`AskUserQuestion`・2026-12-09）。
版の上げ方: `spec-loop` を minor（0.158.0 → 0.159.0）。判定役のモデルの選び方を変える（0.x なので minor）。

Issue 本文（外部入力。起票したのはこのセッションで、利用者の判断「Domain Checker は Fable が使えるなら使う」（2026-12-09）を写したもの）から読んだ要件:
spec-review の「判定役は別のティア」の例示を、Domain Checker は Fable が使えるなら Fable、Red Team・Formal Checker は今までどおり、に直す。
根拠は #1593 を指し、数を写さない。規範（書き手と別のティア）は変えず、書き手が Fable のときと Fable が使えないときの扱いを書く。

## 周の在り処

- ブランチ: `issue/1888-domain-checker-fable`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1888`
- 起点: `121e8d6a`（origin/main）
- base: `origin/main` → `121e8d6a83cfe1eed3e4efe73ed0d7dac3a44a3f`

## 変更範囲

触る:

- `docs/plans/issue-1888.md` — この計画ファイル
- `plugins/spec-loop/skills/` — spec-review の「判定役は別のティア」の例示と、全スキルの版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版

触らない:

- `plugins/spec-loop/agents/`（判定役の定義。モデルは呼ぶ側が選ぶので `model` を書かない決まりのまま）
- `plugins/dev-loop/`（Verifier の例示。#1593 は Verifier を測っていない）
- Red Team・Formal Checker・estimate-checker を Fable にすること（#1593 は支持していない・測っていない）
- 効果を測り続ける仕組み（#1889）・見落としを結ぶ仕組み（#1890）
- README・公開ページ（`docs/plugins/index.md`）——規範（別のティア）だけを述べて例を持たないので、写さない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（振る舞いを変えない周ではない——判定役のモデルの選び方を変える）
プロパティテスト: なし（散文の規範の変更で、入力の空間を持つ関数を足さない）
生成物: 該当を判定する——`skill-metrics.py --check`（設計ドキュメント §8.2 の生成ブロック。dev-loop の `SKILL.md` を測るもので、spec-loop を触るこの周では動かない見込み。`--check` で確かめる）。図の書き出しは触らない

複製の数: 判定役のティアの選び方の**例示**を持つのは spec-review `SKILL.md` の「守ること」の 1 箇所だけ。
ほかは規範（別のティア）だけを述べる——spec-review の手順 3（255 行「上の『守ること』のとおり」）と狭いパス（406 行「手順 3 と同じ」）・autopilot（「spec-review の本文のとおり」）・
`agents/domain-checker.md` の description・`references/operations.md`・`spec-exit.md`・`spec-scope.md`・README・`docs/plugins/index.md`。
**分けない理由**: 変えるのは例示（どのモデルを選ぶか）で、規範は変えない。規範だけを述べる箇所は例示と食い違わないので、写さない。

## デプロイ経路

main へのマージで、プラグインの配布（`marketplace.json`）と GitHub Pages の再ビルド（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。

## 受入基準（不変条件 × 経路）

| ID | 不変条件 | 破りうる経路と守り方 |
| --- | --- | --- |
| 1 | （Issue 1）spec-review の例示が、Domain Checker を `fable`（使えるとき）と名指し、根拠に #1593 を指す。#1593 の数を写さない | spec-review `SKILL.md` の「守ること」の段落。数字（回数・件数・倍率）を #1593 から写していないことを、段落を読んで確かめる |
| 2 | （Issue 2）書き手が Fable のとき、Domain Checker（どの判定役も）が Fable にならない | 同じ段落に「書き手が Fable なら、どの判定役も Fable 以外」が残る。Domain Checker を Fable と名指す文が、この条件を外していない（「書き手が Fable でなければ」が付いている） |
| 3 | （Issue 3）Fable が使えないときの代わりが書かれ、黙って書き手と同じモデル（`model` の省略＝継承）に落ちない | 同じ段落に、使えないと分かる形・代わりのティア（`fable` でも書き手のティアでもないモデル。どちらとも読める言い方にしない）・報告に書くことがある |
| 4 | （Issue 4）判定役のティアを述べるほかの箇所が、例示と食い違わない | 上の「複製の数」の箇所を開いて読み、Domain Checker を Fable 以外に固定する・Fable を禁じる文が無いことを確かめる。Domain Checker を呼ぶ入口（spec-review の手順 3 の 1・2 回目・狭いパス・autopilot が回す spec-review）がどれも「守ること」を指す |
| 5 | Red Team・Formal Checker の扱いが変わっていない（任意で `fable` に上げてよい、のまま） | 同じ段落。#1586 の測定への指し先を残す |
| 6 | 版が 3 種類（`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行）で 0.159.0 にそろう | `check-plugin-versions.py`・`check-version-bump.py origin/main` |
| 7 | （掛け算）2 と 3 が同時に立つ場合——書き手が Fable で、代わりを選ぶとき——も Fable を選ばない | 3 の代わりの文が「`fable` でもなく書き手とも違うティア」で、Fable の書き手のときに Fable を含まない |

証明できないもの（未証明）: 実際の spec-review の回で、書き手が段落どおりに Domain Checker を `fable` で呼ぶか——振る舞いの Eval は無く、この周では回さない。散文の規範で、読み手のモデルが従うかはこの環境では確かめられない（#1889 の記録で後から見える）。

## 関門の進捗（再開点）

- 手順 4 完了（実装のコミット `69f299d0`）。check-all: 131 本のうち落ちたのは `check-plan-counts.py` 1 本（件数の行が無い）→ 行を足して単独で緑
- 1 パス目の指摘対応の起点: `69f299d09bd183fa691b75f779aab4ebcbd28f98`（1 パス目の関門に渡す HEAD）
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・`sonnet`）反証 1 件／`/code-review`（high）指摘 8 件。報告: `/private/tmp/claude-503/s/314103475678/scratchpad/gates-1888/verifier-1.md`・`review-1.md`
- 1 パス目の指摘対応: 直す 1 件（V1-1。コミット `d4305023`）。採否は下の表。差分は 0 行でない（`git diff 69f299d0 -- ':(top)' ':(top,exclude)docs/plans/issue-1888.md'` に spec-review `SKILL.md` 1 行）
- check-all（1 パス目の指摘対応の後・`d4305023` の木）: 131 本のうち 31 本を回して失敗 0、100 本は CACHED（`/code-review` 2 パス目の指摘 R2-5 への対応——手順 4 の後は `check-plan-counts.py` だけ単独で回していた）
- 割り目（2 パス目の前）: `AskUserQuestion` で訊いたが 300 秒返答なし → 続けた
- 2 パス目: Verifier（`sonnet`）受入基準を破る反証 0 件（軽微 4 件。うち 2 件は既出 C3・V1-2/C5）／`/code-review`（high）指摘 5 件（すべて nit、受入基準を破るもの 0）。報告: `verifier-2`（報告のファイルは書かれず、引き渡しの返事で届いた）・`review-2.md`
- 2 パス目の指摘対応: 直す 0 件 → 狭いパス: 該当なし
- 割り目（手順 4 の後）: `AskUserQuestion` で訊いたが 300 秒返答なし → 続けた
- 実験なし（散文の規範の変更で、実験の結果から述べる主張は無い）

```dev-loop-gates
周の base: 121e8d6a83cfe1eed3e4efe73ed0d7dac3a44a3f
関門: Verifier 1 69f299d09bd183fa691b75f779aab4ebcbd28f98 反証=1
関門: /code-review 1 69f299d09bd183fa691b75f779aab4ebcbd28f98 指摘=8
関門: Verifier 2 d4305023b2a900d51ecfdaf4a548f48f73324ba8 反証=0
関門: /code-review 2 d4305023b2a900d51ecfdaf4a548f48f73324ba8 指摘=5
関門: 狭いパス 該当なし
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 書き手が Fable のとき、Domain Checker を Opus と Sonnet のどちらにするか | 決めない（「書き手と別のティア」のまま）と書く | #1593 は書き手 Opus で Sonnet と Fable を比べただけで、Opus の判定役も Fable の書き手も測っていない |
| `fable` が使えるかを前もって確かめる手段 | 前もって確かめない。呼び出しがモデルを理由に失敗したら代わりで呼び直す | 呼び出す前に使えるかを知る道具は無い。**呼び出しが通ったまま別のモデルで動いた（黙って替わった）形は、この段落では見分けない**——既存の「起動後、どの agent が動いたかを確かめる」は agent の定義を見る規定で、モデルは見ない（`/code-review` 1 パス目の指摘 C1 で理由を直した。残課題） |

### 採否の表（1 パス目）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V1-1 | Verifier | 代わりの文「書き手と別のティアのほかのモデル」が「書き手と同じティア」とも読める | 示せる——段落 64 行の文面そのもの | 3・7 | 直す |
| V1-2 | Verifier | #1586 の括弧「Domain Checker では測っていない」が直前の #1593 と矛盾して見える | 示せない（読み違えの可能性） | 無し | 残課題 |
| V1-3 | Verifier | 不在の autopilot で「利用者への報告」の宛先が曖昧 | 示せない | 無し | 残課題 |
| C1 | `/code-review` | `model: fable` が通ったまま別のモデルで動いた形を見分けない。決着の理由も誤り | 示せない（黙って替わる実例を走らせていない） | 無し（受入基準 3 は「失敗したとき」の代わりを求める） | 残課題（決着の理由は直した） |
| C2 | `/code-review` | 手順 7 の報告の一覧に「fable が使えず別のモデルで呼んだ」の項目が無い | 示せる——手順 7 の一覧 | 無し（基準 3 は段落に書くことを求める） | 残課題 |
| C3 | `/code-review` | #1593 は書き手 Opus だけ。書き手 Sonnet にも Domain Checker を Fable と広げている | 示せる——#1593 の記録 | 無し | 残課題 |
| C4 | `/code-review` | Red Team・Formal Checker の fable 失敗時の扱いと、一時的な失敗（429）の分け方が無い | 示せない | 無し | 残課題 |
| C5 | `/code-review` | 「測った範囲までしか言えない」の留保が消え、#1586 の括弧が読み違えやすい | 示せない（読み違えの可能性） | 無し | 残課題 |
| C6 | `/code-review` | 「省くと継承する」は既定のサブエージェントのモデルの設定があると成り立たない（既存の 57 行も） | 示せない（設定した環境で走らせていない） | 無し | 残課題（既存） |
| C7 | `/code-review` | 書き手が Opus でないときの Red Team・Formal Checker の例示が無い | 示せる——段落 | 無し | 残課題（既存） |
| C8 | `/code-review` | コミットが `Refs #1888` で `Fixes` でない | 示せる | 無し | PR の本文に `Fixes #1888` を書く（成果物は変えない） |

### 採否の表（2 パス目）

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V2-1 | Verifier | Formal Checker は #1593 で Fable が上の回が多く、「費用に見合う差は見えていない」と言い切れない | 示せる——#1593 の表 | 無し（基準 5 は扱いを変えないこと） | 残課題 |
| V2-2 | Verifier | 書き手が Haiku のとき代わりのモデルが `sonnet`・`opus` のどちらかに決まらない | 示せる——段落 64 行 | 無し（どちらも `fable` でも書き手のティアでもない） | 残課題（R2-2 と同じ） |
| R2-1 | `/code-review` | `fable` が使えない失敗と、既存の「報告を返さなかったら再実行」（48 行）のどちらを先に当てるかが無い | 示せない（使えないプランで走らせていない） | 無し | 残課題 |
| R2-2 | `/code-review` | 書き手が Haiku のときの代わりの既定が無い | 示せる——段落 64 行 | 無し | 残課題 |
| R2-3 | `/code-review` | 一度代わりで呼んだ後、同じ回の再実行・2 回目・狭いパスで `fable` を試し直すかが無い | 示せない | 無し | 残課題 |
| R2-4 | `/code-review` | 計画の「複製の数」に formal-baseline と `agents/*.md` の description が無い | 示せる——計画 | 無し（計画は成果物でない。食い違いは無いと両関門が確かめた） | 残課題 |
| R2-5 | `/code-review` | 手順 4 の後、落ちた 1 本だけを回し直して `Verified: gates` を付けた | 示せる——計画の記録 | 無し | 対応済み（`d4305023` の木で check-all を回し直して失敗 0。成果物は変えない） |

### 効いた行（委譲文）

- 効いた行: R-02（C1・C3・C5・C6——記述が事実として正しいかを確かめさせた）
- 効いた行: R-06（C1——決着の理由の誤りを、分類と理由の誠実さの観点で挙げた）

## 手順 8

- この周の起票: 0 件（効果測定と見落としは周を始める前に #1889・#1890 に起票済みで、この周からは数えない）
