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
- 確認の Issue: #1971。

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

### 1 パス目（Verifier: 反証 0 件／/code-review: 指摘 7 件。どちらも b35d803c に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 1-1 | `shlex.quote` は ASCII でない文字（日本語のディレクトリ名）も囲むので、spec-review が tree.md の形のまま打つ素の `git -C /…/参照/clone …` に作った allow が当たらない。docstring の「空白などシェルが区切る文字のときだけ」とも違う | 示せる（関門が試料で `rule_matches` が False を確かめた） | 3・10 | 直す（シェルが区切る・解釈する ASCII の文字を含むときだけ囲む `shell_word`。テストは実装の関数で組まない素の文字列で当てる） |
| /code-review 1-2 | `連携の照合先: 決済 ~/clones/pay` の `~` を展開しないので、その行は黙って落ちる | 示せる（関門が試料で `link_directories` が [] を確かめた） | 1（在るパスの行が入る） | 直す（`os.path.expanduser`） |
| /code-review 1-3 | 案が `Bash(git -C /a/b:*)` のような規則にも `Bash(git -C /a/b*)` を勧め、従うとどのサブコマンドにも当たって #1954 が外した `--output` の形が戻る | 示せる（関門が試料で案の文を確かめた） | 3（#1954 を後退させない） | 直す（案を出すのは `/` で終わるディレクトリの規則だけ） |
| /code-review 1-4 | 「同じディレクトリの scaffold.py も当たる」が固定の文で、spec-loop の外のディレクトリ（screen-spec）でも出る | 示せる（関門が試料で確かめた） | 10（文面が事実と同じ） | 直す（案の形が拒むべき操作に当たるときだけ、その操作を名指す） |
| /code-review 1-5 | 受入基準 6 の確かめが git の行を 1 行も見ていない | 示せる（テストの rows は `python3 <scripts>/` の行だけ） | 6（確かめが無い） | 直す（当たる allow のある git push と前方一致の allow の無い gh pr merge の行に書き足さないことを見る） |
| /code-review 1-6 | 「spec-review の打つ形に当たる」の確かめが実装と同じ `shlex.quote` で組んでいて循環 | 示せる（テストのソース） | 3（確かめが判別しない） | 直す（素の文字列・日本語・`~`・空白（単引用符）の 4 形で当てる） |
| /code-review 1-7 | 相対の `--project`（`check 3 --project .`）だと D が相対パスになり、spec-review の打つ絶対パスと食い違う | 示せる（関門の試料） | 1・3 | 直す（`Path(project).absolute()`） |
| Verifier 1 注記 1 | 案の `Bash(<根>/scripts/*)` と scaffold の deny の組でも、別の書き方（`scripts/../scripts/scaffold.py`）は deny に当たらない——公式の文書は deny をセキュリティ境界としない | 示せない（本物で走らせていない。点検の近似の「守らない」に前から書いてある形） | 無し | 残課題 |
| Verifier 1 注記 2 | 案が `/` で終わらない接頭辞にも出る（`Bash(python3 /x/s:*)` → `/x/scripts-evil/` にも当たる） | — | — | /code-review 1-3 の直しで消える（`/` で終わる規則だけ） |
| Verifier 1 注記 3 | 計画ファイルの未コミットの追記 | — | — | 記録だけ（関門の進捗の追記） |

### 2 パス目（Verifier: 反証 0 件／/code-review: 指摘 7 件。どちらも f02b62e1 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 2-1 | 1-3 の直しが足りない——`Bash(git -C /Users/me/clones/:*)` のように `/` で終わる git の規則には、まだ `Bash(git -C /Users/me/clones/*)` を勧め、`log --output=…`・`push --force` にも当たる | 示せる（関門が試料で案の文と `rule_matches` を確かめた） | 3（#1954 を後退させない） | 直す（案を出すのはスクリプトの行（`python3 …`）だけ） |
| /code-review 2-2 | 案の `Bash(python3 <根>/scripts/*)` は `python3 <根>/scripts/../../../../tmp/evil.py` にも当たる——案は scaffold の deny しか言わない | 示せる（`rule_matches` が True） | 無し（受入基準 5 はこの案を出すこと） | 残課題（マージ前の判断に載せる） |
| /code-review 2-3 | `SHELL_SPECIAL` の `\s` は全角の空白にも当たり、全角の空白を含むディレクトリを囲む（docstring・1-1 の直しと食い違う）。`~`・`#` も語の途中で囲む | 示せる（関門の試料） | 3・10 | 直す（ASCII の文字だけ・`~` `#` を外す） |
| /code-review 2-4 | 照合先が正本の中のファイル・git の外なら spec-review は `log` を打たないのに、点検は `log` の許可も求める | 示せる（関門の試料） | 無し（受入基準 1 は 2 つを入れること） | 残課題 |
| /code-review 2-5 | 「在るパスになる最も長いもの」を判別する試料が無い（`reversed(rests)` の変異が通る） | 示せる（関門の変異） | 1（確かめが無い） | 直す（短い後ろの部分も正本の根に在る試料） |
| /code-review 2-6 | 連携の照合先の行が無いときも「連携の照合先の行のものだけを点検した」と言う | 示せる（関門の試料） | 7・10 | 直す（行の無いときは「行も無い」と言う） |
| /code-review 2-7 | scaffold の deny が既にあって `拒む:` が良いでも、deny を置くよう勧める | 示せる | 無し（案の文は誤りでない） | 残課題 |
| Verifier 2 注記 1 | 非常に広い規則（`Bash(python3 /:*)`）には `Bash(python3 /*)` を勧める（元の規則と同じ範囲） | — | 無し | 残課題 |
| Verifier 2 注記 2 | 引用符で囲んだパス（`連携の照合先: Z "refs/a b"`）は在るパスにならず黙って落ちる | 示せる | 無し（tree.md に引用符の決まりが無い） | 残課題 |
| Verifier 2 注記 3 | 括弧を含むディレクトリ名の規則を本物の Claude Code が読めるかは未確認 | 示せない | 無し | 残課題 |

### 狭いパス（Verifier: 反証 0 件・観察 2 件。f02b62e1 → 91ec6a36）と当て直し

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 狭いパス 観察 A | 2-3 の「`~`・`#` を囲まない」を固定するテストの試料が無い（`~#` を足し戻す変異が素通りする見込み。関数の出力が変わる陽性対照つき） | 示せる（関数の直当て） | 無し | 人が決める——推奨: 記録だけ（振り分けは記録だけ: 受入基準を破らず、利用者に見える誤りでも後退でもない。PR コメント） |
| 狭いパス 観察 B | 止まりうる操作の「（連携の照合先の行も無い）」は、行が在っても全部が在るパスにならないときにも出る | 示せる（陽性対照: `連携の照合先: 無い /nonexistent-1947/x` だけの正本で、97d8f6c9 の本体は「行も無い」と言う＝ rc 1） | 10（文面が事実と同じ） | 直す（振り分け: この周が持ち込んだ利用者に見える誤り）。マージ前の判断の推奨「直してからマージする」で直した——bac78ce0 で「（在るパスの連携の照合先の行が無い）」にし、同じ陽性対照が rc 0。当て直しの Verifier（97d8f6c9 → bac78ce0）は反証 0 件 |

- 1 パス目の検証中に、親が作業ツリーの `autopilot-check.py` を一時書き換え（約 2 分）、気づいて戻した（Verifier の終わりの `git status` は計画ファイルだけ）。同じ時間に走っていた `check-all.py` の 4 本は「入力が変わった」で記録されなかった——最終の木で回し直す。

## 未解決の判断

- 版に依らず許す settings を入れるか——確認の Issue #1971（仕様の穴）

## 経験の還元

- この周の起票: 1 件（#1971——仕様の穴の確認の Issue）

- 効いた行: R-02（/code-review 1-1: 日本語のディレクトリを囲む——docstring と事実の食い違い）
- 効いた行: R-04（/code-review 1-2: `~` の行が黙って落ちるのを当てた）
- 効いた行: R-02（/code-review 1-3: 案が git のどのサブコマンドにも当たる形を勧める）
- 効いた行: R-02（/code-review 1-4: scaffold の文が spec-loop の外でも出る）
- 効いた行: R-01（/code-review 1-5: 受入基準 6 の確かめが git の行を見ていない）
- 効いた行: R-01（/code-review 1-6: 確かめが実装と同じ関数で組んで循環）
- 効いた行: R-04（/code-review 1-7: 相対の --project）
- 効いた行: R-02（/code-review 2-1: `/` で終わる git の規則にまだ案が出る）
- 効いた行: R-04（/code-review 2-2: `..` で外のファイルに当たる）
- 効いた行: R-02（/code-review 2-3: `\s` が全角の空白に当たる）
- 効いた行: R-04（/code-review 2-4: 正本の中のファイルの照合先にも log を求める）
- 効いた行: R-05（/code-review 2-5: 変異 reversed(rests) が素通り）
- 効いた行: R-02（/code-review 2-6: 行が無いのに「点検した」と言う）
- 効いた行: R-02（/code-review 2-7: deny が既にあっても勧める）
- 効いた行: V-01（Verifier 1 注記 1: deny の別の書き方）
- 効いた行: V-01（Verifier 1 注記 2: `/` で終わらない接頭辞の案）
- 効いた行: なし（Verifier 1 注記 3: 計画ファイルの追記）
- 効いた行: V-02（Verifier 2 注記 1: 広い規則への案）
- 効いた行: V-02（Verifier 2 注記 2: 引用符で囲んだパス）
- 効いた行: V-02（Verifier 2 注記 3: 括弧を含むディレクトリ名）
- 効いた行: V-01（狭いパス 観察 A: `~#` の試料が無い）
- 効いた行: V-02（狭いパス 観察 B: 「行も無い」の文が強い）
- 切り分けの層: 戻す先なし（Issue 1 件の点検の追加で閉じた）
- 焼き戻す学び: なし（関門の検証中に作業ツリーを触らない——永続メモリに既にある型を、この周でも 1 度破りかけた。戻して Verifier の報告と照らした）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1947-autopilot-check-prefix-git-c`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1947`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `ffb75087f0ddc91af137383227ff9cb920acac29`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 1 パス目の指摘対応の起点（先に当てた Verifier 1 に渡した時点の HEAD）: b35d803c3b36439d5d34d05950ad593506a180d4
- Verifier 1（dev-loop:dev-loop-verifier・sonnet。起動したのはその定義だと報告の形で確かめた）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1947-verifier-1-20261214T103146Z.md・反証 0 件（注記 3 件）
- /code-review 1（high）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1947-code-review-1-20261214T103146Z.md・指摘 7 件（直す 7 件）
- check-all.py（run-serial 越し・b35d803c）: 86/135 本を回し失敗 0（test-autopilot-check.py は 1372 秒で OK。4 本は上の書き換えの時間に重なり記録されず）
- 割り目（2 パス目の前）: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2）と /code-review 2 の両方
- テストの 1 回目（run-serial 越し・b35d803c の 1 つ前の木）: 赤 1 件——tree.md の鍵の行の確かめをバッククォートつきで書いたが、tree.md の該当行はコードフェンスの中で囲みが無い（テストの誤り）。直して b35d803c に入れた。ほかは全部緑（変異 37 件を全部殺し、「守る」37 行と 1 対 1）
- Verifier 2: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1947-verifier-2-20261214T110347Z.md・反証 0 件（注記 3 件。全体のテストは順番待ちで回せず、関数を直に当てた）
- /code-review 2: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1947-code-review-2-20261214T110347Z.md・指摘 7 件（直す 4 件）
- check-all.py の 2 回目（f02b62e1）は、2 パス目の直しの前に親が止めた（親自身の run-serial。最終の木で回し直す）
- 狭いパスの起点（2 パス目の指摘対応を始める直前の HEAD）: f02b62e1
- 狭いパスの終点（2 パス目の指摘対応の最後のコミット）: 91ec6a36
- 狭いパス: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1947-narrow-1-20261214T111244Z.md・反証 0 件（観察 2 件。テストの走行は順番待ちで回せず、関数の直当てと自分の変異 M1〜M5）
- check-all.py の 3 回目（run-serial 越し・97d8f6c9。コードは 91ec6a36 と同じ）: 85/135 本を回し失敗 0（test-autopilot-check.py は 1343 秒で OK）
- PR: #1970。確認の Issue: #1971（仕様の穴）
- 当て直しの起点（狭いパスの観察 B の直しを始める直前の HEAD）: 97d8f6c9・終点: bac78ce0
- 当て直し: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1947-redo-1-20261214T114054Z.md・反証 0 件（陽性対照を再現し、間引いたテストを走らせた）
- 外部レビュー: 下の「外部レビュー」の行
- 交絡を潰した手順: 前方一致の判定は、当たらない形（`:*`・` *`）と当たる形（`*` だけ）を同じ試料で並べ、当たる形で全部良い・0 になること（陽性対照）を見る。`git -C` の点検は allow しない settings で要対処（陽性対照）と作った settings で 0 を並べる。

## 関門の記録

外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）

```dev-loop-gates
周の base: ffb75087f0ddc91af137383227ff9cb920acac29
関門: Verifier 1 b35d803c 反証=0
関門: /code-review 1 b35d803c 指摘=7
関門: Verifier 2 f02b62e1 反証=0
関門: /code-review 2 f02b62e1 指摘=7
関門: 狭いパス f02b62e1 91ec6a36 反証=0
関門: 当て直し 97d8f6c9 bac78ce0 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
受入基準: 10 満たす
受入基準: 11 満たす
マージの反映: ドキュメントとプラグインの配布
```
