# Issue #1947: spec-loop autopilot: 起動時の権限の点検が、周で呼ぶスクリプトの全部を見ず、scripts/ の前方一致の規則も照合しない

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**spec-loop を minor で上げる**（点検の一覧に連携の照合先の `git -C` を足し、当たらない前方一致の allow を名指す——点検の能力の追加。線・引数・終了コードは変えない）。
  marketplace・plugin.json・spec-loop の全 `SKILL.md`（8 本）の 2 行。始めは 0.171.1 → 0.172.0。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から上げ直す。

## Issue の 4 項目の扱い

親 #1957 のチェックリストはこの周を「権限の点検の残り（前方一致の規則・git -C）」と名指す。

1. 一覧を本文・references が呼ぶスクリプトの全部にそろえ、試験で見張る——**#1944（マージ済み）が済ませた**（`SPEC_REVIEW_SCRIPTS` に 9 本を足し、`test-autopilot-check.py` の「網羅」が本文・判定役の定義・references の打たせる行を照らす）。この周は触らない。
2. spec-loop の外の操作（`git -C <連携の照合先>`・`java -cp <TLC>`）——TLC・Alloy の呼び方は #1944 が入れた。**この周で `連携の照合先:` の行ごとの `git -C` の 2 つを入れる**。行の形が決まっていない手順 3 の 1 の照合先の `git -C` は「止まりうる操作」（人が見る）に出す（Issue の「少なくとも人が見るに出す」）。
3. 前方一致の allow を照合する（実際の権限の判定と同じ当たり方で）・当たらない形なら理由に書く——**公式の permissions の「Wildcard patterns」は `:*` を ` *` と同じとし、` *` の空白を規則の一部とする**（`Bash(ls *)` は `lsof` に当たらず、`Bash(ls*)` は当たる）。
   本体の写しの `rule_matches` は既にこの当たり方（`:*`・` *` は直後に空白か終わり、`*` だけなら素の前方一致）なので、`Bash(<根>/scripts/:*)` が当たらないのは文書と同じ判定である。**この周は、当たらない形の allow があるときに理由に書き、当たる形（`Bash(<文字列>*)`）と scaffold の deny を案に出す**。照合そのもの（写し）は変えない。
4. settings の雛形を版に依らず許す形にする——**仕様の穴として推奨で決める（下の「仕様の穴」）**。

## 仕様の穴（不在の線で推奨により決めた）

- 穴: Issue の 4 項目め「#1944 の settings の雛形は、spec-loop のスクリプトを版に依らず許す形にする。scaffold だけは deny で除く」を入れるか。#1944 は版のディレクトリを含む絶対パスのまま作り、起動口（`autopilot-start.py`）が起動のたびに作り直す形を選んでマージ済み。
- 選択肢: (A) 今の形のまま（版を含むパス・起動のたびに作り直す）、(B) 版のディレクトリを `*` にした規則（`Bash(python3 <キャッシュ>/spec-loop/*/scripts/*)` など）で許し、scaffold を同じ形の deny で除く。
- 決めた値: **(A)**。理由: 版が変わるたびの書き直しは起動口の作り直しで既に起きない。(B) は古い版・ほかの版のスクリプトまで許し、deny も途中の `*` を使う形になって点検の近似（`rule_matches` は末尾の `*` しか表さない）で確かめられない。
- 確認の Issue: PR を作った後に立てる（番号は下の「関門の進捗」）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-check.py` — `LINK_KEY`・`LINK_GIT_OPS`・`link_directories`・`link_operations`・`cycle_operations`・`prefix_hints`・`cmd_check`・`stoppable_item`・docstring（点検する操作・前方一致の allow・settings・守る・守らない）
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 権限の点検の 2 項目と版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-autopilot-check.py` — 連携の照合先・前方一致の試料・写しの突き合わせ・変異
- `docs/plans/issue-1947.md` — この計画

触らない:

- `rule_matches`・`check_permissions` ほかの写し（dev-loop の `check-unattended-env.py` と同じであることをテストが見る。照合の当たり方は既に文書どおり）
- `plugins/spec-loop/references/tree.md`・spec-review の `SKILL.md`——`git -C` の打ち方の原本はそのまま（本体はその写し）
- `autopilot-start.py`・`autopilot-loop.py`——`settings` の出力をそのまま使う
- `SPEC_REVIEW_SCRIPTS`・`FEASIBILITY_SCRIPTS`（#1944 が済ませた）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「連携の照合先の `git -C` の形」を述べる箇所は 3 つ（`LINK_GIT_OPS`・docstring・autopilot の SKILL.md）と原本の tree.md（テストが突き合わせる）。「前方一致の allow」は docstring・`prefix_hints`・SKILL.md の 3 つ。
分けない理由: 2 つとも同じ `check` の出力を直す点検の追加で、Issue の残りの 2 項目。分けると版を 2 回上げる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。

## 受入基準

経路（入口）——(a) 利用者が起動時の確認で `check <版>` を打つ、(b) 起動口が `settings <版>` を作って `check --flag-settings` で点検し外側のループに渡す、(c) `ops <版>` を打つ、
(d) 周の中で spec-review が `git -C <D> rev-parse --show-toplevel`・`git -C <D> log -1 --format=%cd --date=short -- <P>` を打つ（連携の照合先・手順 3 の 1 の照合先）、(e) 利用者が settings に `Bash(<根>/scripts/:*)`・`Bash(<根>/scripts/ *)`・`Bash(<根>/scripts/*)` を書く。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 正本の `CLAUDE.md` の在るパスの `連携の照合先:` の行ごとに、`git -C <D> rev-parse --show-toplevel` と `git -C <D> log -1 --format=%cd --date=short --` が `ops`・`check`・`settings` の一覧に入る。D は相対パスなら正本の根から、ファイルなら親。名前・パスが空白を含んでも在るパスを取り、同じ D は 1 度、在らないパス・コードフェンスの中の行は入れない | (a)(b)(c) | テスト |
| 2 | 1 の操作を allow しない settings では `check` が 1 でその行が要対処（陽性対照）、作った settings を当てると 0 | (a)(b) | テスト |
| 3 | 作った allow が spec-review の打つ形（tree.md の 2・3）に当たり、`git -C <D> log` の `--output=<ファイル>` の形（`--` の前に置いた形も）に当たらない（#1954 を後退させない） | (b)(d) | テスト（`rule_matches`） |
| 4 | `LINK_GIT_OPS` の形が tree.md の「連携の契約」の取り方の行と同じ | (d) | テスト（写しの突き合わせ。1 文字変えた陽性対照） |
| 5 | `Bash(<根>/scripts/:*)`・`Bash(<根>/scripts/ *)` の allow では `check` が 1 で、spec-loop のスクリプトの行が全部「当たらない形」と書き、空白を置かない `Bash(<根>/scripts/*)` と scaffold の deny を案に出す。案の形なら全部良い・0（陽性対照） | (a)(e) | テスト |
| 6 | 当たる allow がある行・前方一致の allow の無い行には書き足さない | (a) | テスト |
| 7 | 止まりうる操作の項目が、点検していない手順 3 の 1 の照合先の `git -C` を言う | (a) | テスト |
| 8 | 後退しない——既存の試料（線の 24 通りの settings が 0・ops の並び・拒む操作・TLC・screen-spec）が今までどおり | (a)(b)(c) | 既存のテスト |
| 9 | 本体の「守る」の行と変異が 1 対 1 で、足した 3 行の変異が殺せる | — | テスト |
| 10 | 文面（docstring・SKILL.md）が実装と同じことを言う | — | 読み比べ |
| 11 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）: **本物の Claude Code が `Bash(<根>/scripts/:*)` を `<根>/scripts/<名前>` に当てないか・`Bash(<根>/scripts/*)` なら当てるか**——`claude` を起こさない（課金）。根拠は公式の permissions の「Wildcard patterns」の文（`:*` は ` *` と同じ・` *` の空白は規則の一部・`ls*` は `lsof` に当たる）を読んだ結果で、パスで終わる規則の例は文書に無い。
受入基準 5 は本体の近似（`rule_matches`）についての主張で、案の文は「公式の文書のとおり」と言うに留める。**spec-review が実際に打つ `git -C` の文字列が一覧と同じか**も、spec-review を走らせないので確かめない（tree.md の形との突き合わせまで）。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図・書き出しは触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——決まった形の行とパスの試料で足りる）

差分テスト: なし（受入基準に「振る舞いを変えない」が無い——点検の一覧を足し、理由を書き足す。8 の後退しないことは既存のテストで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| `rule_matches`（写し）を素の前方一致に変えて `Bash(<根>/scripts/:*)` を当てる | 採らなかった | 公式の文書は `:*` を ` *` と同じとし、空白を求める。変えると点検が本物より緩くなり、通ると言った操作が周で拒まれる（Issue の起きたことの逆向き） |
| 手順 3 の 1 の照合先（自由な書き方の行）の `git -C` を点検する | 点検しない（止まりうる操作に出す） | 行の形が決まっておらず、パスを機械で取れない |
| 版に依らず許す settings（Issue の 4 項目め） | 採らなかった（仕様の穴として推奨で決め、確認の Issue に回す） | 上の「仕様の穴」 |
| spec-review が別の書き方（末尾の `/`・`~`・別の引用符）で打つと当たらない | 守らない（docstring に書いた） | 点検は文字列の照合の近似 |
| 途中に置いた `*` の規則 | 守らない（docstring に書いた） | 近似が表さない（#1954 の 2 パス目の残課題と同じ） |

## 関門の採否

（関門に渡した後に足す）

## 未解決の判断

- 版に依らず許す settings を入れるか——確認の Issue（仕様の穴）

## 経験の還元

- この周の起票: 1 件（仕様の穴の確認の Issue。番号は関門の進捗）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1947-autopilot-check-prefix-git-c`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1947`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `ffb75087f0ddc91af137383227ff9cb920acac29`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 交絡を潰した手順: 前方一致の判定は、当たらない形（`:*`・` *`）と当たる形（`*` だけ）を同じ試料で並べ、当たる形で全部良い・0 になること（陽性対照）を見る。`git -C` の点検は allow しない settings で要対処（陽性対照）と作った settings で 0 を並べる。

## 関門の記録

```dev-loop-gates
周の base: ffb75087f0ddc91af137383227ff9cb920acac29
```
