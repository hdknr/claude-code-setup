# Issue #1897: 対応を確かめたコミットから HEAD までのずれを見直す入口が無い

- 起点: pstack の `maintain-formal-verification-skill` と比べて見つけた穴（Issue 本文）。`formal-sync.py touched` は周の base からの差分しか見ないので、dev-loop を通らない変更・#1178 より前のモデル・周が触れない関数で、`対応を確かめたコミット` が古いまま残る。
- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1901 --absent` の起動、利用者の確認（起動時 2026-12-09T07:50:17Z、配布を見せて確かめた）。台帳 `issue-1901` の確かめた線（台帳は親だけが書く）:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ（マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 依存: #1895（PR #1910 でマージ済み。main a58d9409 の上に作る）。

## 方針

- `formal-sync.py` にサブコマンド `drift` を足す（Issue の受入基準の案の「スクリプトのサブコマンド」を採った——`touched`・`rerun` と同じ記録の読み方・同じモデルの選び方を使えるので、スキルにしない）。
- 正本の全部のモデル（番号が最大の版。`touched`・`rerun` と同じ `find_models`）を 1 行ずつ、4 つの区分で出す:
  `ずれの候補`（確かめたコミットから HEAD までに対応のファイルを変えたコミットがある。祖先でなければ中身で比べる）・`ずれなし`・`確かめていない`（2 行が無い・`未実装`・コミットが手元に無い・記録が読めない）・`対象外`（TLC でない）。
- ずれの候補には `rerun` の呼び方（そのモデルのディレクトリ）を添える——走らせ直しは今の `rerun` そのもの（弱めて通さない・結果の 4 区分を作り直さない）。
- 終了コード: 0 見直すものが無い／3 ずれの候補か確かめていないがある／2 判定できない。何も書かない。
- 周の手順には入れない（毎周の負担を増やさない）——`references/formal-sync.md` に、利用者が決めたときに回す入口として節を足す。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py` — `drift`（`is_tlc`・`since`・`drift`）と docstring（usage・drift の節・終了コード・守る・守らない）
- `plugins/dev-loop/skills/dev-loop/references/formal-sync.md` — 「対応を確かめたコミットからのずれを見直す」の節
- `plugins/spec-loop/references/tree.md` — 「実装との対応」に drift を指す 1 項
- `scripts/test-formal-sync.py` — drift の試料・変異・`then_rerun`・`also`・`canon`・`git` の手順
- `plugins/spec-loop/scripts/check-formal-rerun.py` — 本体の TLC のモデルの選び方を `tlc_bodies` に出す（drift が写さずに読む。1 パス目の指摘）
- `scripts/test-check-formal-rerun.py` — `tlc_bodies` に移した行を指す変異の 1 件
- `CLAUDE.md` — `formal-sync.py`・`test-formal-sync.py` の行
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1897.md` — この計画

触らない:

- `touched`・`rerun`・`check` の振る舞い
- spec-loop の `formal-baseline.py`（読み込むだけ）・`check-formal-rerun.py` の判定（`tlc_bodies` に出すだけで振る舞いは変えない）
- dev-loop の `SKILL.md` の手順（drift は周の手順ではない）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（既存のサブコマンドの振る舞いを変えない部分は、既存の試料と変異がそのまま見る——旧い実装を正解にした別の入力の出どころは要らない）
プロパティテスト: なし（入力は git の履歴と記録の決まった形で、往復・冪等・数値の境界の性質を持たない。区分ごとに両側の試料を置く）

周の大きさ: drift を述べる箇所は 5 つ（本体の docstring・`references/formal-sync.md` の節・`tree.md` の 1 項・`CLAUDE.md` の 2 行・テストの docstring）。分けない理由: 原本は本体の docstring で、ほかは指すか要約。

版: dev-loop を 2.33.0 → **2.34.0**（能力の追加なので minor）、spec-loop を 0.161.1 → **0.161.2**（`tree.md` の記述の追加なので patch）。親は版を割り当てない——マージの直前に main がどちらかの版を進めていたら、取り込んで次の版へ上げ直す（CLAUDE.md の「並行する周は、同じ版に上げて衝突する」）。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）とドキュメント（GitHub Pages。`docs/plans/` もサイトに載る）。マージで両方に乗る。

## 受入基準

経路（入口）——一覧を作るのは (a) `formal-sync.py drift`（CLI・`main()`）だけ。一覧の後の走らせ直しは (b) `formal-sync.py rerun`（既存）。手順の文書 (c) `references/formal-sync.md` の新しい節と (d) spec-loop の `tree.md` が入口を指す。
ずれを持ち込む経路（drift が拾うべき変更の入口）: dev-loop の周のコミット・周を通らないコミット（hotfix・手の PR・別のツール）・squash で入った PR（確かめたコミットが祖先でない）・変えて戻したコミット。

| # | 不変条件 | 経路 | 確かめ方 |
| --- | --- | --- | --- |
| 1 | 正本の全部の TLC のモデルについて、`対応を確かめたコミット` から HEAD までに対応のファイルを変えたコミットがあれば `ずれの候補` として一覧に出る（変えたコミットとファイルを名指し、3）。確かめる前のコミット・対応のほかのファイルだけの変更は数えない（`ずれなし`、0）。横の枝で変えて戻してマージした変更も数える。確かめたコミットが HEAD の祖先でなければ中身で比べる | (a)(c)(d) | 試料「周を通らないコミットで対応の関数を変える」「確かめた後に対応のファイルを変えていない」「変えて戻した」「横の枝で変えて戻してマージした」「祖先でない確かめたコミットで中身が違う」「squash で入った確かめたコミット」。変異 7 件（範囲の向き・範囲の始め・パスの絞り・3 の終了コード・`--full-history`・祖先でない 2 件）で赤 |
| 2 | 一覧のモデルを、今の `rerun` と同じ決まりで今のコードに当てられる——出した走らせ直しの行が、コードのモデルの置き場所を埋めるだけでそのまま `rerun` に通る（正本が別のディレクトリでも） | (a)(b) | 試料「一覧の対象を rerun で確かめる」「別のディレクトリの正本で rerun まで通す」: drift の出力の行を `shlex` で読んで走らせて `反例なし`（0）。変異「走らせ直しの行に正本を書かない」で赤 |
| 3 | 2 行の無いモデル・対応が `未実装` のモデル・対応の形が違うモデル（片方だけの行・SHA でないコミット）・確かめたコミットが手元に無いモデル・対応のファイルがどちらの時点にも無いモデル・記録が読めないモデルは `確かめていない` に出る（黙って外さない。記録が読めなくてもほかのモデルは続ける）。TLC でないモデルは `対象外` で名前を出し、見直すに数えない | (a) | 試料 8 件。変異 7 件（2 行・未実装・形・手元に無い・どちらにも無い・読めないと止める・TLC でないを数える）で赤 |
| 4 | 回帰テスト: dev-loop の周を通らないコミットで対応の関数を変えたリポジトリで、そのモデルが一覧に出る | (a) | 受入基準 1 の 1 つ目の試料（base で確かめたと書き、周の差分を渡さずに後のコミットで `app/counter.py` を変える）。変異「確かめた後のコミットを数えない」で赤 |
| 5 | 既存の `touched`・`rerun`・`check` の判定は変わらない | — | 既存の試料 118 件・変異 93 件が全部同じ結果（spec-loop の `test-check-formal-rerun.py` も緑——`tlc_bodies` に移した行を指す変異 1 件を移した） |
| 6 | docstring の「守る」に足した drift の行ごとに変異がある | — | 守るに 12 行足し、変異 15 件が全部赤（試料 136 件・変異 108 件） |
| 7 | 版の 3 種類（marketplace・plugin.json・全 SKILL.md の 2 行）が dev-loop 2.34.0・spec-loop 0.161.2 で揃い、生成ブロックが新しい | — | `check-plugin-versions.py`・`skill-metrics.py --check`・`check-all.py` |

必須要件の掛け算: 受入基準を両方の関門に渡す × 2 パス = 4 つの受け渡し（2 パス目が該当なしなら初回の 2 つ）。

生成物: あり——`docs/plugins/dev-loop-design.md` の §8.2 の生成ブロック（`references/formal-sync.md` の行数）。`skill-metrics.py --check` で鮮度を見る。

この環境で証明できないもの（未証明）:
- 実案件の正本と実装のリポジトリ（本物の squash の履歴・別のリポジトリの正本）での一覧——試料は一時の git リポジトリで、squash は「別の枝の先端で確かめ、同じ中身を main に別のコミットで入れた」形で作った。本物の GitHub の squash マージの履歴では当てていない。

## 不安定なテスト

- `scripts/test-check-formal-rerun-jobs.py`（1 パス目の指摘対応の check-all、2026-12-09T18:5xZ）: 「信号 SIGINT: 20 秒で終わらない（走っている TLC を待っている）」で 1 回落ち、単独で回し直すと緑、check-all を回し直しても緑。並行の周の負荷の下の時間の待ち合わせで、この周の変更（`tlc_bodies` に移しただけ）とは別の経路——直していない。

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1897-formal-drift-since-commit`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1897`・起点 a58d9409・切った元の参照 `origin/main`・base `a58d94097db296e19558d8694551dbc0701cf5df`
- 割り目（手順 4 の完了）: 割らない（cruise の周）
- 実機確認: 汎用手順（テスト）。drift は TLC を走らせない（一覧を作るだけ）。一覧の後の rerun は偽の TLC（CI と同じ）。
- 交絡を潰した手順: 実験なし（試料はどれも本物と変異で結果が分かれる対照つきの回帰テスト）。

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| drift を周の手順に入れる | 採らなかった | 毎周の負担を増やす。Issue が求めるのは入口——利用者が決めたときに回す（`references/formal-sync.md`） |
| 未コミット・未追跡の変更を drift で見る | 採らなかった | HEAD までのコミットを見る入口。周の中の未コミットは `touched` が見る（docstring の守らない） |
| `未実装` のまま実装が入ったかを見分ける | 採らなかった（全部 `確かめていない` に出す） | 対応が無いのでファイルを決められない。黙って外さないことで受入基準を満たす |
| 祖先でない確かめたコミットで、変えて戻した変更 | 採らなかった（見えない） | たどれないので中身で比べる。祖先なら変えて戻したコミットも数える |
| drift の終了コードを 1 にする | 採らなかった（3） | 1 は `rerun` の反例・`check` の PR を止める意味。一覧は候補で、性質を破るかは `rerun` が決める |
| 変えたコミットの件名を出す | 採った | 件名はリポジトリの中の文字列で、候補の名指しに要る。出すだけで従わない |

## 経験の還元（手順 8）

- この周の起票: 0 件（不在の cruise の周で、周の中の起票はしない——確認の Issue は親が立てる。周の途中の課題は振り分けて PR コメントに書く）
