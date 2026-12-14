# Issue #1954: spec-loop: autopilot の settings が許す git diff/log/show は --output で外に書ける

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**spec-loop を patch で上げる**（作る settings の allow から書き込める形を持つ操作を外す不具合の修正。線・引数・出力の形は変えない）。
  marketplace・plugin.json・spec-loop の全 `SKILL.md`（8 本）の 2 行。始めは 0.171.0 → 0.171.1。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から patch で上げ直す。

## 設計

- `autopilot-check.py` の `READ_ONLY_OPS` から `git diff`・`git log`・`git show` を外す（Issue の候補 1）。置き換えは置かない——autopilot が回す spec-review・feasibility・autopilot の `SKILL.md` と判定役の定義は、この 3 つを打つ操作として名指さない（`grep` で確かめた）。
  判定役が証拠のために打つなら、ほかの一覧に無い `Bash` と同じく拒まれてその段で止まる（docstring の「守らない」の「`settings` の allow が足りること」のまま）。
- `--output` を deny に足す形（Issue の候補 2）は採らない——deny は前方一致なので `Bash(git diff --output*)` は `git diff HEAD --output=<ファイル>` に当たらない（一時リポジトリでこの形も外のファイルを書き換えた。テストが `rule_matches` で当たらないことを見る）。
- docstring（外側のループに渡す settings の節・「守る」・「守らない」）とコメントを揃える（Issue の候補 3）: 書き込める形を持つもの（`sed` の `-i`・`w`、`git diff`・`git log`・`git show` の `--output`）は置かない。
  「守る」に 1 行足し、変異（3 つを戻す）を 1 つ足す（行と変異は 1 対 1）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-check.py` — `READ_ONLY_OPS`・その上のコメント・docstring（外側のループに渡す settings・守る・守らない）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-autopilot-check.py` — 作った settings の allow に `--output` の形が当たらないこと・前提の陽性対照・deny が前方一致で別の形に当たらないこと・変異
- `docs/plans/issue-1954.md` — この計画

触らない:

- `plugins/spec-loop/scripts/autopilot-start.py`・`autopilot-loop.py`——`settings` の出力をそのまま使うので変わらない
- `READ_ONLY_OPS` のほかの操作（`mkdir -p`・`mktemp` は外にも作れるが、既にあるファイルを書き換えない。Issue の範囲の外——PR コメントの残課題に書く）
- `CLAUDE.md`・公開ページ（`docs/plugins/spec-loop-autopilot.md`）——作る中身は docstring を正とすると指しているだけで、読むだけの操作を列挙していない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「settings の allow に置く読むだけの操作」を述べる箇所は 3 つ（`READ_ONLY_OPS` の値・その上のコメント・docstring の「外側のループに渡す settings」の節）。テストの期待は `mod.READ_ONLY_OPS` を読む（写していない）。
分けない理由: 値は 1 箇所で、ほかはそれを述べる文。Issue の 3 つの候補は同じ不変条件の実装・文面・歯止めで、分けると歯止めの無い修正か、赤のままの歯止めになる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。

## 受入基準

経路（入口）——(a) 起動口（`autopilot-start.py`）が `settings <版>` で作る settings を外側のループの `claude -p` に渡す（線の 24 通り・画面の表の有無・検査器の呼び方の有無）、(b) 利用者が `settings <版>` を直に打って中身を見る、
(c) 作った settings を `check --flag-settings` に当てる、(d) 周の中の体（spec-review・feasibility・判定役）が `Bash` で `git diff`・`git log`・`git show` を `--output` つきで（オプションを前に置いた形も）打つ。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 作る settings の allow のどの規則も、`git diff --output=<f>`・`git log --output=<f>`・`git show --output=<f>` と、オプションを前に置いた形（`git diff HEAD --output=<f>` など）に当たらない——線の 24 通り・検査器の呼び方あり・画面の表のある正本のどれでも | (a)(b)(d) | テスト（本体の `rule_matches` で作った allow を照らす） |
| 2 | 1 の前提が本物である（陽性対照）——一時リポジトリで `git diff`・`git log`・`git show` に `--output=<外のファイル>` を付けると、既にある外のファイルが書き換わる。直す前の allow（`Bash(git diff:*)` など）は 1 の形に当たる | (d) | テスト（一時リポジトリで git を走らせる・`rule_matches`） |
| 3 | `--output` を deny に足す形では足りない根拠——`Bash(git diff --output*)` は `git diff HEAD --output=<f>` に当たらない | (d) | テスト（`rule_matches`） |
| 4 | 後退しない——作った settings は今までどおり `check --flag-settings` で 0（24 通り）、allow は Bash でない道具・ops の行の全部・読むだけの操作の順、deny は変わらない | (a)(c) | 既存のテスト |
| 5 | 文面（docstring の 3 か所とコメント）が実装と同じことを言う——書き込める形を持つもの（`sed` の `-i`・`w`、`git diff`・`git log`・`git show` の `--output`）を置かないこと、deny に足さない理由 | — | 読み比べ |
| 6 | 本体の「守る」の行と変異が 1 対 1 で、3 つを戻す変異が殺せる | — | テスト |
| 7 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）: **本物の Claude Code が、作った settings の下で `git diff --output=…` を拒むか**——`claude` を起こさない（課金）。許可の照合は本体の写しの `rule_matches`（近似。dev-loop の `check-unattended-env.py` の「守らない」）までで確かめる。
allow に無い操作を自動モードの分類器が通すかは settings に現れない（`check` が毎回「止まりうる操作」に出す）。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図・書き出しは触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——一覧に 3 つの名前が無いことと、決まった形の照合）

差分テスト: なし（受入基準に「振る舞いを変えない」が無い——allow を狭めることが目的。4 の後退しないことは既存のテストで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| `--output` を deny に足す（Issue の候補 2） | 採らなかった | deny は前方一致で、オプションを前に置いた形に当たらない（受入基準 3） |
| 書き込みの口を持たない形に置き換える（Issue の候補 1 の後半） | 置き換えない | autopilot が回す本文と判定役の定義は 3 つを打つ操作として名指さない。git の差分・履歴を読む `--output` の無い形は無い |
| `mkdir -p`・`mktemp` も作業ディレクトリの外に作れる | この周では外さない | 既にあるファイルを書き換えない（#1952 の理由——外のファイルを上書きさせない——に当たらない）。Issue の範囲の外。PR コメントの残課題 |
| シェルのリダイレクト（`cat x > ~/.zshrc`）・`--ext-diff`・textconv | 範囲の外 | リダイレクトの扱いは Claude Code の照合の側で、点検の近似（`rule_matches`）は見ない。3 つは外すので `--ext-diff` も残らない |
| 許可の照合は近似（前方一致の写し） | 前から | dev-loop の `check-unattended-env.py` の「守らない」を正とする |

## 関門の採否

### 1 パス目（Verifier: 反証 0 件／/code-review: 指摘 4 件。どちらも 0a1ce963 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 1 | 足した「守る」の行「settings の allow に、外のファイルに書き込める形を持つ操作を置かない」は誤り——allow に入る `git pull`・`git push` は `--upload-pack`・`--receive-pack` で外のファイルを書き換えられる | 示せる（関門が一時の場所で `git pull --upload-pack=<cmd>` が外のファイルを PRE→PWNED にした。docstring の文が allow 全体を主張しているのは本文で読める） | 5（文面が実装と同じことを言う） | 直す（「守る」の行を読むだけの操作 `READ_ONLY_OPS` に狭め、`ops` の行の書き込みの口を「守らない」に書く） |
| /code-review 2 | 作った settings は `--settings` で足す flag の層だけで、利用者・正本の層の `Bash(git diff:*)` は効く。3 つを `EXTRA_DENY` に足す案が検討されていない | 示せない（ほかの層に allow を置いた正本は手元に無い。前からの形——#1944 の起動口の設計） | 無し（1 は作る settings の allow について） | 残課題（「守らない」に 1 行書いた——文面の正確さとして 1 の直しと同じ節に入れた。deny に足すかは PR コメントで人に渡す） |
| /code-review 3 | 新しい変異は `got != o` で殺せるが、新しい観測（`--output` の形に当たる allow）が無くても「settings: 出力」の差で殺せる——新しい検査が判別していることを示さない | 示せない（今のテストの壊れ方ではなく、変異の判別の弱さ。判別は正しい本体の陽性対照が示す） | 無し（6 は満たす） | 残課題 |
| /code-review 4 | docstring の「読むだけの操作に、ファイルに書き込める形を持つものは置かない」は `mktemp`・`mkdir -p`（外に作れる）と食い違う | 示せる（`mktemp /path/foo.XXXX` が外に作る。「守らない」の行とも本文で食い違う） | 5 | 直す（「既にある外のファイルを書き換えられる形」に揃える） |
| Verifier 1 | （反証 0 件。テスト全体は回さず、本体の関数を直に当てた。報告のファイルには要約だけが書かれ、全文は引き渡しで届いた） | — | — | — |

### 2 パス目（Verifier: 反証 1 件／/code-review: 指摘 3 件。どちらも 25a3eeac に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| Verifier 2 | 計画の「autopilot が回す本文は 3 つを名指さない」は references まで見ていない——`references/spec-exit.md` の見落としの表（#1890）の「最初にあった回」を `git log --until` で引く手順がある | 示せない（その手順は「人が決める」もので、autopilot の周がそこを通るかは示されていない） | 無し | 残課題 |
| /code-review 2-1 | deny を退けた理由「deny は前方一致」は本物の Claude Code では誤り——公式の文書では `*` を途中に置ける（`Bash(git diff *--output*)`）。flag の層の deny はほかの層の allow にも勝つ | 示せない（本物の Claude Code では走らせていない。根拠は文書を読んだ結果。受入基準 3 は近似の `rule_matches` についての主張） | 無し | 残課題（PR コメントで人に渡す。理由を「近似が表せず、本物での照合を確かめていない」に弱めるか、途中のワイルドカードの deny を足すかを推奨つきで書く） |
| /code-review 2-2 | 「守らない」の ops の行の書き込みの口に `schedule-to-gantt.py <out>`・`formal-statechart.py --out` が抜けている | 示せない（文は例を挙げる形で、全部とは言っていない） | 無し | 残課題 |
| /code-review 2-3 | spec-review が読む tree.md の `git -C <D> log`・`git checkout HEAD -- …` も allow に無い | 示せない（前から——`Bash(git log:*)` は `git -C` の形に当たらない） | 無し | 残課題 |

2 パス目で直した行は 0 件——狭いパス: 該当なし。

## 未解決の判断

- なし

## 経験の還元

- この周の起票: 0 件（起票の候補なし。cruise の周の起票は親がする）

- 効いた行: R-04（/code-review 1-1: 「守る」の行の主張を git pull --upload-pack で当てて偽と示した）
- 効いた行: なし（/code-review 1-2: 決着の理由の不足。項の番号は該当なし）
- 効いた行: R-01（/code-review 1-3: 変異が新しい観測を判別していない）
- 効いた行: R-02（/code-review 1-4: 文面と mktemp の食い違い）
- 効いた行: V-03（Verifier 2: references が git log を打たせる）
- 効いた行: R-02（/code-review 2-1: deny の理由が本物の照合と食い違う）
- 効いた行: R-02（/code-review 2-2: 守らないの例の抜け）
- 効いた行: R-02（/code-review 2-3: tree.md の git -C の手順）
- 切り分けの層: 戻す先なし（Issue 1 件で閉じた欠落）
- 焼き戻す学び: なし（「守る」の行は主張の範囲を実装の範囲に合わせて書く——今回の関門が拾った型だが、既存の規範「実行されない主張は関門に当てさせる」で捕まった）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1954-autopilot-settings-git-output`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1954`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `8ef9cb608285416c6d4e04f1ca77adf3c3021be7`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 交絡を潰した手順: 前提（`--output` が外のファイルを書き換える）は一時リポジトリで実際に走らせ、`PRE` を置いた既存のファイルが diff・commit の文に変わることを見た（陽性対照。テストにも入れた）。
  `--output` の形に当たる allow が 0 件であることは、直す前の allow（`Bash(git diff:*)` など）が同じ形の全部に当たること（陽性対照）と並べて見る。
- 1 パス目の指摘対応の起点（先に当てた Verifier 1 に渡した時点の HEAD）: 0a1ce963fdf0265f3b5b94ccf5928642c9872060
- Verifier 1: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1954-verifier-1-20261214T085553Z.md（要約のみ。全文は引き渡し）・反証 0 件
- /code-review 1: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1954-code-review-1-20261214T085553Z.md・指摘 4 件（直す 2 件）
- 割り目（2 パス目の前）: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2）と /code-review 2 の両方
- 2 パス目の起点（1 パス目の指摘対応の後の HEAD）: 25a3eeac6a23dc16536cb5e59695d0b7947964d3
- Verifier 2: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1954-verifier-2-20261214T090443Z.md・反証 1 件（直す 0 件）
- /code-review 2: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1954-code-review-2-20261214T090443Z.md・指摘 3 件（直す 0 件）
- 狭いパス: 該当なし（2 パス目で直した行 0 件）
- 歯止め: `check-all.py`（run-serial 越し）を 7fa01c06 で回して緑——135 本中 83 本を回し失敗 0（52 本は CACHED。`test-autopilot-check.py` は 1198 秒で OK）。1 回目の `check-all.py`（0a1ce963 から始め、途中で docstring の直しをコミットした）も失敗 0 だったが、`test-autopilot-check.py` は入力が変わったので記録されず、2 回目を最終の木で回し直した
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` が 3）
- PR: #1968。PR 側の CI は全部 pass（deploy は skipping）
- テストの 1 回目（run-serial 越し）: 赤 1 件——受入基準 3 の確かめを `Bash(git diff --output:*)` で書いたが、`:*` は前方一致の後に空白を求める（`rule_matches`）ので `git diff --output=…` にも当たらず、陽性対照の側が偽だった。
  テストの誤り（本体ではない）。deny の例を空白を求めない `Bash(git diff --output*)` に直した（docstring・計画も）。ほかは全部緑（変異 34 件を全部殺し、「守る」34 行と 1 対 1）。

## 関門の記録

```dev-loop-gates
周の base: 8ef9cb608285416c6d4e04f1ca77adf3c3021be7
関門: Verifier 1 0a1ce963 反証=0
関門: /code-review 1 0a1ce963 指摘=4
関門: Verifier 2 25a3eeac 反証=1
関門: /code-review 2 25a3eeac 指摘=3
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
