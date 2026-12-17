# Issue #2012: spec-loop spec-review: Formal Checker の作業場所を build/ と名指さず、既定の $TMPDIR に任せる

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。親 Issue #2018。
- 台帳で確かめた線（出所: 利用者の確認・起動時・2026-12-17T10:45:19Z、配布を見せて確かめた）: `直す線 = 既定`、`仕様の穴 = 推奨で決めて起票`、`実機確認 = Refs でマージ`、`マージ = 関門を通ればマージ`、`周の途中の課題 = 台帳に足して直す`、`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。マージは親がする——この周は PR を作り、PR 側の CI を見るところまで。
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: spec-loop を patch（0.180.1 → 0.180.2。不具合の修正——口は足さない）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。並行の周（#1998 も spec-loop）が先に同じ版に上げたら、マージの直前に親が扱う。

## 何が起きていたか（文脈）

- 手順の本文はどこも Formal Checker の作業場所を `build/formal-c…` と**指示**していない。名前 `build/formal-c<周>r<回>/` が出てくるのは spec-review の「モデルを残す」の 5 と `formal-baseline.py` の docstring の**経緯の説明**（#1980 で手で作られた場所）だけで、書く側はこれを形として写したと見る（#2003 の対照の回の名前と一致）。手順は判定役に置き場所を渡すなとも言っていない。
- `cleanup --build <build/formal-X/<対象>>` は、渡したパスが `build/formal-*` の**直下でない**（1 段深い）ので「一時ディレクトリの下でない」で消さずに 1。掃きが親を消すので中身は消えるが、終了コードは 1。
- round2 の分が commit の段まで残ったのは、「モデルを残す」の 5（掃き）が 4 が全部 0 になったときだけ走り、手順 6 の掃きは judge の段でしか走らないため——5 に届かない回はその段の終わりに掃かれない。

## 決めたこと

Issue は片付けの直し方を 2 つ挙げる（引数で `build/` の下を渡さない／`--build` が受け持つパスを引数の検査から外す）。**両方を組み合わせる**:

1. **書く側は Formal Checker に置き場所を名指さない**（spec-review の Formal Checker に渡すものの行・formal-baseline も同じ渡し方を指す）。経緯の説明から `formal-c<周>r<回>` の名前を外す。
2. **判定役の側でも、呼び出し元が名指した置き場所に従わない**（`agents/formal-checker.md` の「モデルの置き場所」。既定と書けないときの 2 つだけ）——書く側が誤って名指しても、`$TMPDIR` に書ければ正本に作らない。
3. **`cleanup --build` は、掃きが受け持つ `build/formal-*` の中のパス（渡したパスが掃く候補の子孫）を引数の検査から外し、親を掃いた後に無いことを確かめて `消した:` と数える**——`--build` を付けない呼び出しでは今までどおり 1（明示の `build/formal-*` の直下だけを受ける）。
4. **「モデルを残す」の 5 に届かなかったレビュー（1 回目・2 回目・狭いパス）でも、その段を終える前に `cleanup --build` を走らせる**——round2 の分を round2 の段の終わりで消す。autopilot の段の表の注記で、段の中で片付けを済ませることを指す。

これは Issue が挙げた選択肢の中の選び方で、仕様の穴ではない——確認の Issue は立てない。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/formal-baseline.py` — `cleanup --build` の子孫の扱い・docstring（経緯の名前を外す）
- `plugins/spec-loop/agents/formal-checker.md` — 「モデルの置き場所」に名指しに従わない 1 行
- `plugins/spec-loop/skills/spec-review/SKILL.md` — Formal Checker に渡すもの・「モデルを残す」の 5 の経緯と、届かなかったレビューの片付け
- `plugins/spec-loop/skills/formal-baseline/SKILL.md` — 置き場所を名指さない
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 段の中で片付けを済ませる注記
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-formal-baseline.py` — 子孫のパスの試料・変異・名指しの文書の検査（陽性対照つき）
- `CLAUDE.md` — `formal-baseline.py`・`test-formal-baseline.py` の行
- `docs/plans/issue-2012.md` — この計画

触らない:

- `plugins/spec-loop/scripts/check-formal-rerun.py`・`formal-statechart.py`・`tlc-cache.py`——同梱のスクリプトは一時ディレクトリで走らせて消す
- `scripts/test-agent-prose.py`——足す行は目安（8,000 字・400 字の行）の中に収める。検査そのものは変えない
- autopilot の本物の回での確かめ——#2003 が受け持つ

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（変えるのは `--build` を付けた呼び出しで掃く候補の子孫を渡したときの扱いだけ。ほかのパスの扱いを変えないことは既存の `cleanup` の試料が回帰として見る）
プロパティテスト: なし（入力はパスの形の有限の場合分けで、往復・冪等・数値の境界の不変条件が無い。境は試料で 1 つずつ置く）
生成物: なし（図・`SKILL.md` の測定値の生成ブロックは触らない。版の文字列は `check-plugin-versions.py` が見る）

周の大きさ: 「Formal Checker の置き場所」を述べる箇所は `agents/formal-checker.md` の「モデルの置き場所」・spec-review の Formal Checker に渡すもの・formal-baseline の `SKILL.md`（spec-review を指す）の 3 箇所。「片付け」を述べる箇所は spec-review の「モデルを残す」の 5・手順 6・formal-baseline の片付け・autopilot の注記・`formal-baseline.py` の docstring・CLAUDE.md の行の 6 箇所。分けない理由: 名指しを止めることと片付けが 1 にならないことは同じ観測（#2003）の両面で、片方だけでは受入基準の 2 を満たさない。

## 受入基準（不変条件 × 経路）

入口: (a) spec-review の 1 回目・2 回目・狭いパスで Formal Checker を起こす、(b) formal-baseline で起こす、(c) autopilot の round1・round2・narrow の段（spec-review の手順を指す）、(d) 「モデルを残す」の 5 の `cleanup --build <報告の場所>`、(e) 5 に届かなかったレビューの終わり、(f) 手順 6・formal-baseline の止まる前の `cleanup --build`（引数なし）。

1. spec-review・formal-baseline・autopilot の `SKILL.md` と `agents/*.md` に、Formal Checker の作業場所を `build/formal-c…` と名指す記述が無い。テスト（`test-formal-baseline.py`）が文書を読んで見て、名指しを植えると赤になる（陽性対照）。経路 (a)(b)(c)。
2. 書く側の手順（spec-review の Formal Checker に渡すもの。formal-baseline は spec-review を指す）が置き場所を名指さないと言い、判定役の定義が呼び出し元の名指しに従わないと言う。経路 (a)(b)(c)。
3. `$TMPDIR` に書ける既定の形: 報告の場所（`$TMPDIR` の下）を渡した `cleanup --build` が 0 で終わり、その場所を消し、`build/formal-*` が無いことを `無かった:` で言う（試料）。書く側・判定役が正本に作らないこと自体はモデルの振る舞いで、未証明（下）。経路 (d)(f)。
4. `$TMPDIR` に書けない形: 判定役の定義の書けないときの形 `build/formal-<対象>-XXXXXX` を報告の場所として渡した `cleanup --build` が 0 で消す（#1981 の形を保つ）。経路 (d)。
5. 書く側が誤って `build/formal-X/` の下に対象ごとのディレクトリを作り、その子孫を報告の場所として渡しても、`cleanup --build` は 0 で終わり、全部消える（#2003 の観測の形）。`--build` を付けなければ今までどおり 1 で、子孫を消さない（引数の検査を緩めるのは掃きが受け持つときだけ）。経路 (d)。
6. 掃く候補の子孫でも、掃きが親を消せなかった（追跡されたファイルを含む・symlink）なら 0 にしない——親の `消さなかった:` で 1。経路 (d)。
7. 「モデルを残す」の 5 に届かなかったレビューでも、その段（レビュー）を終える前に `cleanup --build` を走らせると本文が言う（round2 の分を round2 の段の終わりで消す）。autopilot の本文が段の中で片付けを済ませることを指す。経路 (e)(c)。
8. 既存の `cleanup` の試料（一時ディレクトリの下・リポジトリ・HOME・symlink・追跡・`build/` の直下の `formal-` でない名前）は変わらず通る。
9. 版の 3 箇所が揃い、`check-all.py` が緑（run-serial 越し）。

| # | 判定 | 根拠 |
| --- | --- | --- |
| 1 | 満たす | `test-formal-baseline.py` の名指しの検査（植えると赤の変異 7 件）。Verifier 1・/code-review 1・2 が grep で 0 件を確かめた |
| 2 | 満たす | spec-review の「Formal Checker には、モデルの置き場所を渡さない」・formal-baseline の指し先・`agents/formal-checker.md` の「呼び出し元が名指した場所にも」。テストの REQUIRED と変異 |
| 3 | 満たす | 試料「既定の TMPDIR の場所を --build で渡す」（主張は 1 パス目の 3 で弱めた） |
| 4 | 満たす | 試料「書けないときの場所を --build で渡す」 |
| 5 | 満たす | 試料「build の子を --build で渡す」「build の子を --build なしで渡す」と変異。#2003 の形の再現で旧 1 → 新 0 |
| 6 | 満たす | 試料「build の子の親が追跡されている」「build の symlink の子は受け持たない」「build の子を指す symlink は受け持たない」 |
| 7 | 満たす | spec-review の「5 を走らせないままレビューを終えるなら」・autopilot の「Formal Checker の作業場所もその段の中で片付ける」・formal-baseline の「5. 止まる」 |
| 8 | 満たす | 既存の試料が全部緑（試料 149・変異 132） |
| 9 | 満たす | `check-plugin-versions.py` 0・`check-all.py`（run-serial 越し）の結果は下の再開点 |

必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1 パス目と 2 パス目に渡す（4 つの受け渡し。2 パス目が「該当なし」なら初回の 2 つ）。

未証明: 本物の autopilot（`claude -p`）で書く側が置き場所を名指さなくなるか——モデルの振る舞いで、この環境では回していない（#2003 が受け持つ。Issue の受入基準の 4）。
BLOCKED: なし。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2012-formal-checker-tmpdir`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2012`・起点 `a818cad2`・base `origin/main` = `a818cad2bb9585b6667420f903c2c3f483600938`
- 手順 4 の割り目: 割らない（cruise の周）
- 関門: 1 パス目済み（Verifier・sonnet: 反証 0 件、報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2012-verifier-1-20261217T105549Z.md`／/code-review high: nit 7 件、報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2012-code-review-1-20261217T105549Z.md`）。
  1 パス目の当て先 `b4a129a25dd948a68ff63e63829d2da2cac4d319`。指摘対応 `b4a129a2..96952ba0`。2 パス目の報告: `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2012-verifier-2-20261217T111300Z.md`・`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2012-code-review-2-20261217T111300Z.md`
- 2 パス目の前の割り目: 割らない（cruise の周）
- `check-all.py`（run-serial 越し）: 1 回目は `check-plan-counts.py` だけ落ちた（件数の行が無かった——`f3e84db6` で足した）。2 回目（`f3e84db6`）で緑（20 本を回し 116 本は CACHED・失敗 0）。
- 2 パス目済み（Verifier・sonnet: 反証 0 件／/code-review high: 4 件、報告は上のパス）。指摘対応 `c5186d9b..6e5e105e`。
- 狭いパス 1 回目済み（Verifier・sonnet: 反証 1 件——祖先が symlink のパスを受け持つことを判別する試料が無い。直さず PR コメントで人間に渡す）。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2012-narrow-1-20261217T112011Z.md`
- 交絡: 実験なし

```dev-loop-gates
周の base: a818cad2bb9585b6667420f903c2c3f483600938
関門: Verifier 1 b4a129a25dd948a68ff63e63829d2da2cac4d319 反証=0
関門: /code-review 1 b4a129a25dd948a68ff63e63829d2da2cac4d319 指摘=7
関門: Verifier 2 c5186d9b98c271741a817b5fad688e7577d2fb5f 反証=0
関門: /code-review 2 c5186d9b98c271741a817b5fad688e7577d2fb5f 指摘=4
関門: 狭いパス c5186d9b98c271741a817b5fad688e7577d2fb5f 6e5e105e6c2e34856b1ea8059399d9cdd34e3ed4 反証=1
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 1 パス目の採否

| # | 出所 | 指摘 | 採否 | 理由・対応 |
| --- | --- | --- | --- | --- |
| 1 | /code-review 1 | 届かなかったレビューの素の掃きが `$TMPDIR` の報告の場所を消さない・「対象を 1 つも残さなかった」が 5 と食い違う | 採る | 報告を受け取っていれば `モデルの場所` を並べ、受け取れなかったときだけ素の形。括弧を「4 が 0 にならないまま止まる」に（`96952ba0`） |
| 2 | /code-review 2 | 受け取れなかった回の掃きが走っている判定役の場所を消しうる | 採る | 「判定役が終わったと分かってから掃く」を足し、テストが行を見る（`96952ba0`） |
| 3 | /code-review 3 | 基準 3 の試料は「正本に作らない」を判別しない | 採る（主張を弱める） | 基準 3 を「`cleanup` が 0 で消し `無かった:` を言う」に弱め、正本に作らないことは未証明に寄せた |
| 4 | /code-review 4 | 名指しの検査が `build/formal-c` の形だけ | 採らない | 既知の限界の表 |
| 5 | /code-review 5 | 「渡さない」が「まるごと渡す」の一覧の中 | 採る | 一覧の外の段落にし、呼ぶ側の決まりと書く（`96952ba0`） |
| 6 | /code-review 6 | テストの docstring の番号が 6・8・7 | 採る | 並べ直し（`96952ba0`） |
| 7 | /code-review 7 | 大文字小文字違いの子を受け持たない | 採らない（守らないものに書く） | 既知の限界の表と docstring の守らないもの（`96952ba0`） |
| 8 | 周（自分） | autopilot の指し先「同じ手順 3 の「…」」を `check-skill-pointers.py` が自分のファイルで探して赤（関門は拾わず） | 直す | `../spec-review/SKILL.md` の「…」に（formal-baseline も）（`96952ba0`） |
| - | Verifier 1 | 反証 0 件。所見: symlink の除外を外す変異は終了コードでは等価 | 記録だけ | テストの変異「symlink の候補も受け持つ」は出力の行（`消さなかった: …（一時ディレクトリ（`）で殺している（試料 `build の symlink の子は受け持たない`） |

## 2 パス目の採否

| # | 出所 | 指摘 | 採否 | 理由・対応 |
| --- | --- | --- | --- | --- |
| 1 | /code-review 2 | formal-baseline の「5. 止まる」に 1 パス目の直し（報告の場所を並べる・終わってから掃く）が入っていない | 採る | 同じ形に（`6e5e105e`） |
| 2 | /code-review 2 | 子を指す symlink を渡すと親を掃いた後に「掃きの … が消えていない」と事実と違う理由で 1 | 採る | 渡したパスそのものが symlink なら後回しにしない。試料と変異（`6e5e105e`） |
| 3 | /code-review 2 | 手順 6 の素の掃きが報告の場所も受け持つと読める | 採る | `build/formal-*` の備えと書き、報告の場所は手順 3 を指す（`6e5e105e`） |
| 4 | /code-review 2 | autopilot のやり直しで前の試みの `$TMPDIR` の場所を渡さない | 採らない | 既知の限界の表（この周の前からの形） |
| - | Verifier 2 | 反証 0 件 | - | - |

## 狭いパスの指摘（直さず人間に渡す）

| # | 指摘 | 分類 | 理由 |
| --- | --- | --- | --- |
| N1 | `swept_owner` が「渡したパスの最後の成分が symlink か」で見ることを、祖先が symlink のパス（`alias/build/formal-w/sub`）の試料が判別しない（変異 M3 `realpath != abspath なら None` が素通り） | 記録だけ（テストの隙間。製品は正しく、実測 rc=0） | 後退ではない。PR コメントに載せる |

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 本物の autopilot での確かめ | 採らなかった（この周では回さない） | Issue の受入基準が #2003 に任せている |
| 名指しの検査が `build/formal-c…` の形だけを見る（`build/formal-r<回>/` などは見ない） | 採らなかった（広げない） | 受入基準 1 の文言どおり。広い形（`build/formal-` に続く任意の名前）は、判定役の定義の書けないときの形 `build/formal-<対象>-XXXXXX` と区別できない。置き場所を渡さない・名指しに従わないの肯定の文言（REQUIRED）が補う（/code-review 1 パス目の 4） |
| autopilot の段が報告の後・5 の前に切れてやり直すと、前の試みの `$TMPDIR` の場所を渡さない | 採らなかった（この周の前からの形） | 起こし直した判定役の新しい報告の場所だけが並び、素の `--build` は `$TMPDIR` を見ない。前の試みの報告を台帳に持たないため。#2003 の観測（実走）で起きるかを見る（/code-review 2 パス目の 4） |
| 大文字小文字だけ違う綴りの子を受け持たない | 採らなかった（守らないものに書いた） | 消し過ぎより残す側。親は掃くので実体は消え、子は `消さなかった:` で 1（/code-review 1 パス目の 7） |

## 経験の還元（手順 8）

- この周の起票: 0 件（子は起票しない。直す線の候補は親への報告に書く）
- 効いた行: R-01（/code-review 1 パス目の 3。基準 3 の試料が「正本に作らない」を判別しないと示した）
- 効いた行: R-02（/code-review 1 パス目の 1・2 と 2 パス目の 1・3。書いた手順が 5 の決まり・formal-baseline・手順 6 と食い違うことを事実で示した）
- 効いた行: R-04（/code-review 1 パス目の 4 と 2 パス目の 2。子を指す symlink で理由の文が食い違うことを実験で示した）
- 効いた行: V-06（狭いパス。祖先が symlink のパスを判別する試料が無いことを、変異 M3 が届くと陽性対照つきで示した）
