#!/usr/bin/env python3
r"""spec-loop の autopilot（#789）の入口（#849）が使う判定——台帳の線の検査と、周で使う操作の権限の点検。

    python3 <spec-loop の根>/scripts/autopilot-check.py lines <版>
    python3 <…>/autopilot-check.py ops   <版>
    python3 <…>/autopilot-check.py settings <版> [--project <dir>]
    python3 <…>/autopilot-check.py merge [--project <dir>] [--flag-settings <file>] [--managed-settings <file>]
    python3 <…>/autopilot-check.py check <版> [--project <dir>] [--command '<コマンド>' …]
                                             [--flag-settings <file>] [--managed-settings <file>]

`<版>` は autopilot で回している版の番号で、台帳（`autopilot-ledger.py`。#848）の名前と同じ。**台帳は書かない**——読むのは
`autopilot-ledger.py` の `ledger_path`・`load` で、台帳の場所と形の決まりはそちらの docstring を正とする。
**いつ回し、結果をどう使うか（起動時の確認・各起動の最初）は、入口のスキル（`skills/autopilot/SKILL.md`）を正とする。**

## なぜ在るのか（#789・#790）

#789 の試作では、起動の前に利用者に訊いた線（周 5 まで続ける・推奨を暫定で採る・マージまで）を手作りのメモに書いて、各起動がそれを読んだ。
読み方は起動ごとのモデル任せだった。#790 では、PR を作ったあとのマージが自動モードの権限の判定で拒まれて止まり、**それを起動の前に知る手段が無かった**。
このスクリプトはその 2 つを塞ぐ——**線の項目と値の一覧をここに 1 つだけ置いて機械で検査し、線から周で使う操作を決めて、その許可を起動の前に点検する。**

## 線（`lines`）

台帳の `lines`（`autopilot-ledger.py lines` が書く）は、次の 4 項目がちょうどそろい、値が一覧の中にあるときだけ通る。**値ごとに各起動が何をするかは入口のスキルを正とする。**

| 項目 | 値 |
| --- | --- |
| `上限` | `止まる`・`周 <N> まで続ける`（N は 1 から始まる半角の整数。4 桁まで） |
| `判断が要る` | `推奨を暫定で採る`・`止まる` |
| `commit` | `しない`・`PR で止まる`・`マージまで` |
| `止まる地点` | `spec-review を抜けたら`・`feasibility の後` |

**サインオフのタグ・scaffold・Issue の登録は線の値にしない**——入口は線に依らずそれらをしない。値に置くと選ばれうる。
**それらを settings が拒むかは `check` が点検する**（下の「拒むべき操作」。#1046）。

## 点検する操作（`ops`・`check`）

線がそろった台帳から、周で使う操作を決める（`ops` が出すのと同じ一覧を `check` が点検する）:

- **spec-loop のスクリプト**——`python3 <spec-loop の根>/scripts/<名前>`。線に依らず `SPEC_REVIEW_SCRIPTS`、`止まる地点` が `feasibility の後` なら `FEASIBILITY_SCRIPTS` も。
  **入口はこの絶対パスの形で呼ぶ**（許可の規則は文字列で当たるので、`../../` を含む形で呼ぶと点検と食い違う）
- **screen-spec のスクリプト**（#1097）——正本（`check` は `--project`、`ops` はメインの作業ツリー）の `docs/v<n>/requirements/screens/` に画面の表があり、screen-spec が見つかれば
  `SCREEN_SPEC_SCRIPTS` を `python3 <screen-spec の根>/scripts/<名前>` の形で——`check-screens.py`（spec-review が画面の表の検査の出力を読むのに直に呼ぶ。spec-loop の `screen-gate.py` も子のプロセスで呼ぶ）と
  `build-mock.py`（spec-review が回の終わりにモックを作り直すのに、`check-screens.py` と同じディレクトリから直に呼ぶ。#1793・#1953）。
  見つけ方と画面の表とは何かは spec-loop の `screen-gate.py` の docstring を正とする。画面の表が無ければ足さない
- **git と PR**——`commit` の値で `COMMIT_OPS` から（`しない` なら無し）
- **検査器の呼び方**（#1944）——正本（`check`・`settings` は `--project`、`ops` はメインの作業ツリー）の `CLAUDE.md` に `TLC の呼び方:`・`Alloy の呼び方:` の行が 1 行ずつあれば、その文字列
  （判定役と spec-review はその文字列で検査器を起こす）。読み方は `check-tlc.py` の `scan_declarations`。読めない・2 行以上・空なら足さない
- **連携の照合先の `git -C`**（#1947）——正本の `CLAUDE.md` の `連携の照合先: <連携先の名前> <手元のパス>` の行ごとに、spec-review が clone の最後のコミットの日付を取る
  `git -C <ディレクトリ> rev-parse --show-toplevel` と `git -C <ディレクトリ> log -1 --format=%cd --date=short --`（`LINK_GIT_OPS`。形は spec-loop の `references/tree.md` の「連携の契約」の照合先の置き方の 2・3）。
  ディレクトリは、名前の後ろの空白で区切った後ろの部分のうち在るパスになる最も長いもの（相対パスは正本の根から）で、ファイルならその親。在るパスにならない行は足さない（spec-review はその照合先を読めないものに数え、`git -C` を打たない）。
  `log` の形は `--` までを持つので、作る settings の allow に置いても `--output=<ファイル>` を差し込めない（`--` の後ろはパスとして読まれる。#1954）
- `--command` で渡したもの（繰り返し可）

`check` は、これらに加えて **screen-spec の項目**（#1097）を 1 つ足す——画面の表が無ければ人が見る（点検しない）、
画面の表があって screen-spec が見つかれば良い（その `check-screens.py`・`build-mock.py` を上で点検した）、**画面の表があるのに見つからなければ要対処**
（入れるまで spec-review の抜ける条件 1 と scaffold が止まる）。

`check` は、これらに加えて **TLC の前提**（#912）を 1 項目として点検する——`check-tlc.py` を読み込み、`--project` の `CLAUDE.md` の宣言で決める
（宣言の書き方と確かめ方は `check-tlc.py` の docstring を正とする）。外す宣言（`業務フローの形式検査: しない`）が無く、呼び方が無いか通らなければ要対処、
通れば良い、外す宣言が有れば確かめずに人が見る項目にする。

**前方一致の allow**（#1947）——`Bash(<文字列>:*)`・`Bash(<文字列> *)` は文字列の直後に空白か終わりを求める（下の「写し」の `rule_matches`。公式の permissions の「Wildcard patterns」が
`:*` を ` *` と同じとし、` *` の空白を規則の一部とする）。だから `Bash(python3 <spec-loop の根>/scripts/:*)` は `python3 <spec-loop の根>/scripts/<名前>` に当たらず、空白を置かない `Bash(python3 <spec-loop の根>/scripts/*)` は当たる。
`check` は、allow に無いと出たスクリプトの許可の行（`python3 …`）に、文字列はそのコマンドの頭なのに空白を求めるので当たらない allow があり、その文字列が `/` で終わる（ディレクトリの規則）なら、そう書き足し、当たる形（`Bash(<文字列>*)`）を → の行に出す。
スクリプトでない行（`git -C <D> …` など）とディレクトリで終わらない規則には案を出さない——`git -C <D>/` の空白を外すと、git のどのサブコマンド（`log --output=…`・`push`）にも当たる形になる。
案の形が拒むべき操作（scaffold など）にも当たるときだけ、その操作を名指して deny を置くよう添える（deny は allow より強い）。

`check` は、`commit` が `マージまで` なら、**マージの項目**（`マージ（defaultMode）`。#1946）を 1 つ足す——効く `defaultMode`（写しの `perm_value` と同じく、いちばん上の層の値）が `auto` なら人が見るで
「`gh pr merge` は allow に当たっても自動モードの分類器で拒まれうるので `マージまで` を勧めない」と言い、下の層の `auto` を上の層（外側のループの settings など）で上書きしているなら人が見るでその旨を言い、
どちらでもなければ良い。終了コードには効かない（分類器が実際に拒むかは settings から決まらない）。

`check` は、これらの許可を settings で判定し（下の「写し」）、**止まりうる操作**（人が見る）を毎回足す——自動モードの分類器と worktree 隔離のガードは
settings に現れないので、「良い」と出た操作も止まりうる。設定の層（user・project・local・flag・managed）の読み方は dev-loop の
`check-unattended-env.py` の docstring の「設定の層」を正とする。`--project` の既定はメインの作業ツリー（`autopilot-ledger.py` の `main_worktree`）。

### 拒むべき操作（#1046）

`check` は、入口が線に依らずしない操作（`REFUSED_OPS` と scaffold——`git tag`・`git push --tags`・`gh issue create`・
`python3 <spec-loop の根>/scripts/scaffold.py`）を、**settings が拒むか**も点検する（周で使う操作ではないので `ops` は出さない）。
入口がしないのは散文の縛りで、許可では止まっていなかった——許可が残っていれば、入口が散文を破ったときに止めるものが無い。
照合は周で使う操作と同じ近似（下の「写し」の `collect_rules`・`rule_matches`）で、判定は:

| settings | 区分 |
| --- | --- |
| deny に当たる（allow・ask に当たっても） | 良い |
| deny に当たらず、読めない層がある | 判定できない |
| ask に当たる | 人が見る（確認に答えれば通る） |
| allow に当たる、または `defaultMode` が `bypassPermissions` | 要対処 |
| どれにも当たらない | 人が見る（自動モードの分類器・起動の `--allowedTools`・`--permission-mode` が通しうる） |

良い以外の行には、deny に足す規則（`Bash(<操作>:*)`）を → の行に出す——足すのは利用者である（点検は settings を書かない）。
**足す層は正本リポジトリの `.claude/settings.local.json`** で、案がそう名指す（利用者の層 `~/.claude/settings.json` に足すと、ほかのリポジトリのタグ打ちも止まる。#1149）。
**`Bash(git tag:*)` は `git tag --list` も拒む**——案の `git tag` の行がそう添える。Q&A 表の移行の手順（`references/tree.md` の「Q&A 表を移す」）が `git tag --list` を打つので、
deny を足した正本では止まる。手当ては tree.md の同じ節が書く。Claude Code が実際にこの規則で `git tag --list` を拒むかは測っていない（判定は上の写しの `rule_matches`）。

## 外側のループに渡す settings（`settings`。#1944）

`settings` は、外側のループ（`autopilot-loop.py`）が起こす `claude -p` に `--settings` で渡す settings（JSON）を標準出力に出す。**写さずに、`ops` と同じ一覧から作る**——
allow は周で使う操作（上の「点検する操作」。`ops` の行の全部——連携の照合先の `git -C` を含む）を `Bash(<操作>:*)` にしたものと `TOOL_RULES`（`Read`・`Glob`・`Grep`・`Agent`）と
`READ_ONLY_OPS`（読むだけの操作）、deny は拒むべき操作（下の「拒むべき操作」の一覧と scaffold）と `EXTRA_DENY`（`git push --force` などの壊す操作）、`defaultMode` は `acceptEdits`
（仕様・Q&A 表の書き込みは `acceptEdits` が作業ディレクトリの中だけ通す——`Write`・`Edit` を allow に置かない）。
**読むだけの操作に、既にある外のファイルを書き換えられる形を持つものは置かない**——`sed`（`-i`・`w`）と、`--output=<ファイル>` で書き換えられる `git diff`・`git log`・`git show`（#1954）。
`--output` を deny に足す形は採らない——deny は前方一致なので、`Bash(git diff --output*)` は `git diff HEAD --output=<ファイル>` に当たらない。
**deny は前方一致である**——`git push origin --tags`・`git push origin <タグ名>`・`git push origin --force`・`rm -fr` のような別の形は当たらず、`Bash(git push:*)` の allow で通る（拒むべき操作の点検と同じ限界。下の「守らない」）。
**版のディレクトリを含む絶対パスのまま作る**——起動口（`autopilot-start.py`）が起動のたびに作り直すので、プラグインを更新しても今の版のパスになる。
作った settings を `check --flag-settings` に当てると、許可の行（`許可:`）と拒む操作の行（`拒む:`）に要対処が出ない（ほかの層の ask・deny・読めない層が無ければ）。
**利用者が足したい許可は正本の `.claude/settings.local.json` に足す**——作る settings に足す口は持たない（層が重なって効き、点検もその層を読む）。
**`--command` で足す操作は `settings` に入らない**（引数を持たない）。
**`gh pr merge` は線から決める**（#1946）——`commit` が `マージまで` なら allow（周で使う操作）に、`しない`・`PR で止まる` なら deny に置く。起動口は起動のたびに台帳の線から作り直すので、線を下げれば次の起動の settings はマージを拒む。

## 線を書く前のマージの見込み（`merge`。#1946）

`merge` は、起動時の確認が `commit` の線を訊く**前に**打つ——台帳も線も読まない。`gh pr merge` を、外側のループが回る設定の層で照合する:
flag の層は、`--flag-settings` で渡したファイル（外側のループを手書きの settings で起こすとき）、渡さなければ**起動口が `commit = マージまで` で作る settings**（`settings` と同じ `build_settings`）である。
**祖先の `claude` の `--settings`（この確認のセッションの flag の層）は読まない**——確認のセッションは外側のループと別の settings で動いていることがあり、確認の途中で settings を作り直しても、そのセッションの権限は起動時のままである（Issue の 4）。
ほかの層（user・project・local・managed）は `check` と同じに読む。`gh pr merge` の許可の行（`check` と同じ判定）と、上のマージの項目を出し、最後に見込みを 1 行で言う:

| 見込み | 条件 | 終了コード |
| --- | --- | --- |
| 通らない | 許可の行が要対処（deny・ask に当たる・allow に無い）か、効く `defaultMode` が `auto` | 1——`マージまで` の選択肢に付ける注記と、推奨を `PR で止まる` にする文も出す |
| 判定できない | そうでなく、読めない層がある | 4 |
| 通る | どちらでもない——settings の上では。分類器・ガード・起動の `--permission-mode`・`--allowedTools` は見ない | 0 |

## 写し

**`Unreadable`・`read_json`・`run`・`is_claude`・`nearest_claude`・`find_flag_settings`・`config_dir`・`managed_dropins`・`layers`・`perm_value`・
`managed_rules_only`・`collect_rules`・`rule_matches`・`check_permissions` は、dev-loop の `check-unattended-env.py` の写しである**——
spec-loop だけを入れた利用者に dev-loop が在るとは限らず、プラグインをまたいで相対パスで指せない（`autopilot-ledger.py` の `main_worktree` と同じ理由）。
写しが元とずれないことは `scripts/test-autopilot-check.py`（リポジトリの根）が関数と定数のソースを突き合わせて見る。**許可の照合が近似であること**
（規則の形・名指しのコマンドを引数つきで照合する）**と、その他の守らないものは元の docstring の「守らない」を正とする。**

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 通った——`lines`・`ops`・`settings` は線がそろっている、`check` は要対処も判定できないも無い（**人が見る項目は残っている**——出力を読む）、`merge` は通る見込み |
| 1 | `check`: 要対処がある（`deny`・`ask` に当たる・`allow` に無い）。`merge`: 通らない見込み |
| 2 | 引数が違う（版の形を含む） |
| 3 | 線がそろっていない（台帳に線が無い・項目の欠けや余り・一覧に無い値）。**`check` は点検していない** |
| 4 | 判定できなかった（git の外・台帳が無い・読めない・形が違う、`check`・`merge` で読めない設定の層がある） |

`check` で要対処と判定できないが両方あれば 1。

## 何を守り、何を守らないか

守る:

- **線の項目が欠けた台帳を 0 にしない**——4 項目のどれかが無ければ 3。
- **一覧に無い項目を通さない**——綴りの違う項目（`上限 `・`commit の線`）は読み手の判定から黙って外れるので 3。
- **一覧に無い値を通さない**——`止める`・`マージ` のような近い値も 3。
- **`周 <N> まで続ける` の N は 1 から始まる半角の整数だけ**——0・先頭の 0・全角の数字・5 桁以上を 3。
- **線の無い台帳を 0 にしない**——起動時の確認を済ませていない台帳は 3。
- **読めない台帳を「線がそろっている」と読まない**——台帳が無い・壊れている・形が違うは 4。
- **台帳を書かない**——`lines`・`ops`・`check`・`settings` のどれも。`settings` はファイルも書かない（標準出力だけ）。
- **spec-review・feasibility・autopilot の本文と判定役の定義が名指す spec-loop のスクリプト（とほかのプラグインのスクリプト。screen-spec のものは `SCREEN_SPEC_SCRIPTS`——#1953）と、それらが指す `references/` が打たせる（`python3 … scripts/<名前>.py` の行）スクリプトを、点検の一覧から落とさない**（#1944）——scaffold は拒むべき操作。利用者が端末から起こす外側のループとその起動口（`autopilot-loop.py`・`autopilot-start.py`）と、references/ が打たせても周の外の工程（サインオフ・正本と製品のリポジトリの CI・初期設定）のスクリプトは入れない（テストが理由つきで名指して外す）。照らすのは `scripts/test-autopilot-check.py`。
- **`settings` の allow は `ops` と同じ一覧から作る**——`ops` の行は全部 allow に入る（#1944）。
- **`settings` の読むだけの操作（`READ_ONLY_OPS`）に、既にある外のファイルを書き換えられる形を持つ操作を置かない**——`git diff`・`git log`・`git show` は `--output` で書き換えられるので入れない（#1954）。
- **`settings` の deny は拒むべき操作の一覧から作る**——拒むべき操作（scaffold を含む）は全部 deny に入る（#1944）。
- **`settings` は `commit` が `マージまで` でなければ `gh pr merge` を deny に置く**（#1946）——`マージまで` なら allow に置き、deny に置かない。
- **`check` は `commit = マージまで` で、効く `defaultMode` が `auto` なら人が見るで `マージまで` を勧めないと言う**（#1946）——allow に当たっても分類器で拒まれうる。
- **`check`・`merge` は、下の層の `auto` を上の層で上書きしているなら、そう言う**（#1946）——外側のループの settings の `acceptEdits` などで回ることを黙らない。
- **`merge` は台帳と線が無くても打てる**（#1946）——起動時の確認が `commit` を訊く前に打つ。
- **`merge` は `--flag-settings` が無ければ、起動口が `マージまで` で作る settings を flag の層に置いて見る**（#1946）——台帳の線（まだ書いていない・ほかの値かもしれない）からは作らない。
- **`merge` は、この確認のセッションの flag の層（祖先の `--settings`）を読まない**（#1946）——外側のループの層と読まない（Issue の 4）。
- **`merge` は、効く `defaultMode` が `auto` なら、許可の行が良くても通らない見込み（1）にする**（#1946）——Issue の 1 の形。
- **`merge` は、読めない層があれば通る見込み（0）と言わない**（#1946）——要対処が無ければ 4。
- **正本の `CLAUDE.md` に検査器の呼び方があれば、`ops`・`check`・`settings` の一覧に入れる**（#1944）。
- **正本の `CLAUDE.md` に在るパスの連携の照合先の行があれば、spec-review が打つ `git -C` の 2 つを `ops`・`check`・`settings` の一覧に入れる**（#1947）——名前や手元のパスが空白を含んでも、在るパスを取る。
- **allow に無いと出た許可の行に、当たらない形のディレクトリの前方一致の allow があれば、そう書き、当たる形を案に出す**（#1947）——`Bash(<根>/scripts/:*)` を書いたのに 1 本ずつ要対処になる理由を黙らない。
  スクリプトでない行とディレクトリで終わらない規則には案を出さず、拒むべき操作の deny を勧めるのは案の形がそれに当たるときだけ。
- **止まりうる操作に、点検していない照合先の `git -C` を出す**（#1947）——spec-review の手順 3 の 1 の照合先（正本の `CLAUDE.md` の自由な書き方の行）は行の形が決まっていないので点検しない。
- **線がそろっていなければ権限を点検しない**——`check` は 3 で終え、許可の項目を出さない（そろっていない線から操作を決めない）。
- **spec-loop のスクリプトを線に依らず点検する**——`commit = しない` でも、各起動が呼ぶスクリプトの許可は見る。
- **`commit = マージまで` で `gh pr merge` を点検から落とさない**——#790 で拒まれたのはマージである。
- **画面の表のある正本で、見つけた screen-spec の `check-screens.py` を点検から落とさない**（`ops`・`check`。#1097）。
- **画面の表のある正本で、見つけた screen-spec の `build-mock.py` を点検と `settings` の allow から落とさない**（`ops`・`check`・`settings`。#1953）——spec-review が回の終わりに打つ。
- **画面の表のある正本で screen-spec が見つからなければ、screen-spec の項目を要対処にする**——単位を進める前に利用者に見せる。
- **画面の表の無い正本では、screen-spec のスクリプトを点検に足さない**——使わない操作で要対処を作らない。
- **`commit = しない` で git の書き込みと PR を点検しない**——使わない操作で要対処を作らない。
- **`止まる地点 = feasibility の後` で feasibility のスクリプトを点検から落とさない。**
- **`deny`・`ask` は `allow` より強い**——どちらかに当たれば、`allow` に当たっても要対処（写しの `check_permissions`）。
- **読めない設定の層があれば、許可を「良い」と言わない**——判定できない（4）。
- **止まりうる操作を、要対処が無くても毎回出す**——点検した操作を全部並べる。
- **要対処があれば 1 で終える**——判定できないが一緒にあっても 1。
- **外す宣言の無い正本で TLC が無ければ、TLC の項目を要対処にする**（`check-tlc.py` の 1）——単位を進める前に利用者に見せる。
- **外す宣言の有る正本では、TLC の項目を要対処にしない**——TLC を確かめず、人が見る項目にする。
- **拒むべき操作が deny・ask に当たらずに allow に当たれば要対処にする**——`Bash(git:*)`・`Bash(python3:*)` のような広い規則で当たっても（#1046 の受入基準）。
- **`defaultMode` が `bypassPermissions` なら、allow に無くても拒むべき操作を要対処にする**（deny・ask に当たらず、`disableBypassPermissionsMode` で落とされていないとき）——deny に当たらない限り通る。
- **拒むべき操作が deny に当たれば、allow・ask に当たっても良いにする**——deny は allow より強い（#1046 の受入基準）。
- **deny に当たらない拒むべき操作を「良い」と言わない**——allow に無い・ask に当たるは人が見る項目にし、deny の案を出す。
- **読めない層があって deny に当たらなければ、拒むべき操作を判定できないにする**——読めない層に allow も deny もありうる。
- **拒むべき操作を線に依らず点検する**——`commit = しない` でも（scaffold・Issue の登録は線に依らずしない）。
- **scaffold は、`ops` の行と同じ形（`../..` を畳んだ絶対パス）で照合する**——名前だけ（`python3 scaffold.py`）で照合すると、入口が打つ形に当たらない deny（`Bash(python3 scaffold.py:*)`）を良いと言い、打つ形を名指した deny を見落とす。

守らない:

- **線の値が利用者の意図どおりか**——値の形だけを見る。線を書いたのが利用者かも見ない（`autopilot-ledger.py` の出所の文字列を残すだけ）。
- **入口が線どおりに振る舞うか**——振る舞いは入口のスキルの散文で、ここは判定だけ。
- **分類器・ガードが実際にどの操作を止めるか**——試さない。止まりうるとして並べるだけ（cruise の点検と同じ限界）。
- **`settings` の deny が別の形を拒むこと**——deny は前方一致で、`git push origin --tags`・`git push origin <タグ名>`・`rm -fr` などは当たらない（`Bash(git push:*)` の allow で通る）。
- **`settings` の allow が足りること**——判定役が中で走らせる任意の `Bash`（`python3 -c`・一覧に無いコマンド）と、正本の `CLAUDE.md` が求める操作は入らない（拒まれればその段で止まる）。
  **作った settings の規則を Claude Code が実際にどう照合するか**も試さない（点検と同じ近似で作っている）。
- **読むだけの操作が作業ディレクトリの外に何も作らないこと**——`mkdir -p`・`mktemp` は作業ディレクトリの外にも作れる（既にあるファイルは書き換えない）。シェルのリダイレクト（`cat … > <ファイル>`）は規則の照合の側の扱いで、ここは見ない。
  読むだけの操作がほかに書き込みの口を持たないことは、手元（macOS）の git 2.56・gh の `--help` と、ほかのコマンドの `--help`・man を読んで確かめただけである（#1954）。
- **周で使う操作（`ops` の行）が外のファイルを書き換えられないこと**——allow に入る `git pull`・`git push` は `--upload-pack`・`--receive-pack` で任意のコマンドを走らせられ、検査器の呼び方も出力先を引数で受けうる。
  外したのは読むだけの操作の `--output` の形だけである（#1954）。
- **ほかの層の allow**——外側のループは作った settings を `--settings` で足すだけなので、利用者・正本の層の allow（`Bash(git diff:*)` など）はそのまま効き、`check --flag-settings` もそれを出さない（#1954）。
- **連携の照合先の `git -C` の文字列が spec-review の打つ形と同じこと**——spec-review が手元のパスを別の書き方（末尾の `/`・シンボリックリンクを解いたパス・`~`・空白を含むパスの別の引用符）にして打てば当たらず、その段で止まる。
  空白などシェルが区切る・解釈する ASCII の文字を含むディレクトリだけ `shlex.quote` の形（単引用符）で一覧に入れる（日本語・全角の空白などの文字は囲まない——`SHELL_SPECIAL`）。`$HOME` などの変数は展開しない（`~` は展開する）。
  手順 3 の 1 の照合先（自由な書き方の行）の `git -C` は点検しない（止まりうる操作に出すだけ）。
- **前方一致の判定が本物の Claude Code と同じこと**——公式の文書の読み方（`:*` は ` *` と同じ）に合わせた近似で、パスで終わる規則を本物で照合して確かめてはいない。途中に置いた `*`（`Bash(python3 * scripts/x.py)`）は近似が表さない。
- **点検の一覧の網羅**——正本リポジトリの `CLAUDE.md` が求める操作（別のブランチの規則・タグなど）は `--command` で渡さない限り見えない。
  **ファイルの書き込み（`Write`・`Edit`）と判定役（`Agent`）の起動の許可も見ない**——settings の `Bash` の規則しか照合しない（止まりうる操作の項目でそう言う）。
- **flag の層は点検を走らせたセッションのもの**——外側のループが `claude -p` を別の `--settings` で起動するなら、`--flag-settings` で渡さない限り映らない。`--permission-mode`・`--allowedTools` はどちらにしても見ない。
- **起動の後に設定が変わること**——点検は起動のときの 1 回。
- **`defaultMode` が `auto` の層で分類器が実際にマージを拒むか・`acceptEdits` の上書きで通るか**（#1946）——Issue の利用者の観測（2026-12-12・13）に拠り、試さない。`auto` の綴りも本物の settings で確かめていない。
  `auto` でない層（`default`・未設定など）でも、起動の `--permission-mode auto` で回れば分類器が掛かる——起動の引数は見ない。
- **`merge` の通る見込みが外側のループの全部の起動に当たること**——起動口が作る settings は台帳の線から作るので、線を `マージまで` 以外にすれば `gh pr merge` は deny になる（`merge` は `マージまで` を選んだときの見込みを言う）。
- **拒むべき操作の照合の網羅**——`Bash(<操作>:*)` の形の近似なので、`git push origin --tags`・`git push --follow-tags`・
  相対パスや `cd` してから呼ぶ scaffold・scaffold のスキルの本文の形（`<base>/../../scripts/scaffold.py`。`..` を畳まない——入口のスキルの「畳む」決まりは `ops` の行と spec-review・feasibility の
  スクリプトに掛かり、scaffold には掛からないので、入口が決まりを破って scaffold を打つなら、この形がいちばんありうる）・`gh api` での Issue の登録は、
  deny の案に当たらず、点検にも映らない。
- **deny が実際にどの起動の形でも効くか**——自動モード・`bypassPermissions` で Claude Code が deny の規則を守るかは試さない。点検は settings の規則を読むだけ。
- **プラグインを更新したあとの scaffold の deny**——scaffold は版のディレクトリを含む絶対パスで照合するので、版を名指した deny は更新した版に当たらない（allow の規則と同じ。入口のスキルの「守らないもの」）。
- **拒むべき操作を `--command` で渡したとき**——周で使う操作としても点検するので、両方を満たす settings は無い（要対処が残る）。
"""

import argparse
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

LINES = {
    "上限": ("止まる", "周 <N> まで続ける"),
    "判断が要る": ("推奨を暫定で採る", "止まる"),
    "commit": ("しない", "PR で止まる", "マージまで"),
    "止まる地点": ("spec-review を抜けたら", "feasibility の後"),
}
LIMIT_RE = re.compile(r"周 ([1-9][0-9]{0,3}) まで続ける")

# 線に依らず各起動が呼ぶスクリプト（spec-review の周と入口）。`止まる地点 = feasibility の後` なら FEASIBILITY_SCRIPTS も
SPEC_REVIEW_SCRIPTS = ("autopilot-ledger.py", "autopilot-check.py", "check-tlc.py", "check-alloy.py", "check-qa-csv.py", "merge-versions.py",
                       "diff-versions.py", "check-spec-exit.py", "render-diagrams.py", "check-findings-csv.py",  # 指摘の表（#982）
                       "check-review-record.py", "check-formal-rerun.py",  # 条件 2〜4 と上限の数え直し（#1044）
                       "screen-gate.py",  # 画面の表の関門（#1097）
                       # spec-review の本文と判定役の定義が名指すのに、一覧に無く周の途中で拒まれていた（#1944）
                       "check-design-csv.py", "formal-baseline.py", "formal-statechart.py", "judge-runs.py", "scaffold-estimate.py",
                       "tlc-cache.py", "tlc-trace.py", "decision-table.py",
                       "formal-workdir.py",  # 判定役がモデルを写す・直す口（#2177）
                       "findings-by-feature.py")  # spec-review が読む references/spec-exit.md が打たせる（#1944）
FEASIBILITY_SCRIPTS = ("check-feasibility-csv.py", "schedule-to-gantt.py", "check-infra-csv.py",  # 基盤要件のゲート（#950）
                       "profile-gate.py")  # 外部の profile の関門（#1457。feasibility の本文が名指す——#1944）
# 画面の表のある正本で見つけた screen-spec から、周で使うスクリプト（#1097）。spec-review が直に打つ——検査（手順 1・6）とモックの作り直し（手順 6 の回の終わり。#1793・#1953）
SCREEN_SPEC_SCRIPTS = ("check-screens.py", "build-mock.py")
# 正本の `CLAUDE.md` の検査器の呼び方（#1944）。行があれば周で使う操作に足す——判定役と spec-review がその文字列で検査器を起こす
CHECKER_KEYS = ("TLC の呼び方:", "Alloy の呼び方:")
# 正本の `CLAUDE.md` の連携の照合先の行（#1947）。spec-review が clone の最後のコミットの日付を取る `git -C` の 2 つを、照合先ごとに周で使う操作に足す。
# 形は references/tree.md の「連携の契約」の照合先の置き方の 2・3（ここは写し——呼び方の文字列を変えたら両方を直す。テストが突き合わせる）
LINK_KEY = "連携の照合先:"
LINK_GIT_OPS = ("rev-parse --show-toplevel", "log -1 --format=%cd --date=short --")
# ASCII だけ（`\s` は全角の空白にも当たる）。`~`・`#` は語の頭でだけ特別なので入れない——一覧のディレクトリは絶対パスで、頭は `/`
SHELL_SPECIAL = re.compile(r"[ \t\n\r\v\f'\"\\$`;&|<>()*?\[\]{}!]")
# `settings` が allow に置く、Bash でない道具と読むだけの操作（#1944）。点検は Bash の規則しか照合しないので、ここは点検に出ない。
# `Write`・`Edit` は置かない——`defaultMode` の `acceptEdits` が作業ディレクトリの中の編集を通し、外（`~/.zshrc` など）は通さない。
# 書き込める形を持つもの（`sed` の `-i`・`w`、`git diff`・`git log`・`git show` の `--output=<ファイル>`——#1954）も置かない
TOOL_RULES = ("Read", "Glob", "Grep", "Agent")
READ_ONLY_OPS = ("ls", "cat", "head", "tail", "wc", "grep", "diff", "test", "mkdir -p", "mktemp",
                 "git status", "git branch --list", "gh pr view", "gh pr list", "gh issue view")
# `settings` が deny に置く、拒むべき操作のほかの壊す操作（#1944）。点検の「拒む:」の行には出さない
EXTRA_DENY = ("git push --follow-tags", "git push --force", "git push -f", "git reset --hard", "rm -rf")
PR_OPS = ("git switch", "git pull", "git add", "git commit", "git push", "gh pr create")
MERGE_OP = "gh pr merge"
COMMIT_OPS = {"しない": (), "PR で止まる": PR_OPS, "マージまで": PR_OPS + (MERGE_OP,)}
# 自動モードの `defaultMode`（#1946）。この層で回すと、allow に当たる `gh pr merge` も分類器に拒まれた（Issue の 1）
AUTO_MODE = "auto"
# `merge` が既定で flag の層に置く settings の線（#1946）。`gh pr merge` の扱いを決めるのは `commit` だけで、ほかの項目は効かない
MERGE_LINES = {"上限": "止まる", "判断が要る": "止まる", "commit": "マージまで", "止まる地点": "spec-review を抜けたら"}
MERGE_FLAG = "（起動口が作る settings。commit = マージまで）"
MERGE_LABEL = "マージ（defaultMode）"
# 入口が線に依らずしない操作（#1046）。settings が拒むかを `check` が点検する。scaffold は `refused_operations` が足す
REFUSED_OPS = ("git tag", "git push --tags", "gh issue create")
# deny の案が足す層（#1149）。利用者の層（~/.claude/settings.json）に足すと、ほかのリポジトリの操作も止まる
DENY_LAYER = "正本リポジトリの .claude/settings.local.json（利用者の層 ~/.claude/settings.json には足さない——ほかのリポジトリの操作も止まる）"
# `Bash(git tag:*)` は `git tag --list` も拒む（rule_matches で当たる）。手当ては tree.md の Q&A 表の移行の手順を正とする
GIT_TAG_LIST_NOTE = ("。この規則は `git tag --list` も拒む——Q&A 表の移行の手順（tree.md）が打つので止まる。"
                     "拒まれたら、その手順のタグを見る行だけ利用者が打つか、読むだけの形（`git ls-remote --tags origin`）に変える")

MANAGED_DEFAULTS = {
    "darwin": "/Library/Application Support/ClaudeCode/managed-settings.json",
    "linux": "/etc/claude-code/managed-settings.json",
}

GOOD, ACTION, UNKNOWN, HUMAN = "良い", "要対処", "判定できない", "人が見る"

EXIT_OK = 0
EXIT_ACTION = 1
EXIT_USAGE = 2
EXIT_LINES = 3
EXIT_UNKNOWN = 4


def ledger_module():
    """同じプラグインの `autopilot-ledger.py`（写さずに読む）。"""
    spec = importlib.util.spec_from_file_location("spec_loop_autopilot_ledger", HERE / "autopilot-ledger.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tlc_module():
    """同じプラグインの `check-tlc.py`（写さずに読む。#912）。"""
    spec = importlib.util.spec_from_file_location("spec_loop_check_tlc", HERE / "check-tlc.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ここから dev-loop の `check-unattended-env.py` の写し（`scripts/test-autopilot-check.py` が突き合わせる）
class Unreadable:
    """読めなかったこと。**値と別の型にして、空と混ぜない。**"""

    def __init__(self, path, reason):
        self.path = path
        self.reason = reason


def read_json(path):
    """無ければ None（未設定）、壊れていれば `Unreadable`。"""
    p = Path(path)
    try:
        # exists() は使わない——親ディレクトリを読めないときの PermissionError を飲んで「無い」と言う
        text = p.read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return None
    except (OSError, ValueError) as e:
        # ValueError: UTF-8 として読めない（UnicodeDecodeError）——例外で落とさない
        return Unreadable(p, str(e))
    try:
        data = json.loads(text)
    except ValueError as e:
        return Unreadable(p, str(e))
    if not isinstance(data, dict):
        return Unreadable(p, "オブジェクトでない")
    return data


def run(cmd):
    """(成功したか, 標準出力)。コマンドが無いのも失敗。"""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except OSError:
        return False, ""
    return proc.returncode == 0, proc.stdout


def is_claude(argv0):
    """`claude`、または `…/versions/<版>` で走る本体。"""
    p = Path(argv0)
    return p.name == "claude" or (p.parent.name == "versions" and re.fullmatch(r"\d+(\.\d+)+", p.name) is not None)


def nearest_claude(pid=None):
    """最寄りの祖先の `claude` のプロセス。(pid, argv, 失敗の理由)。見つからなければ (None, None, None)。
    flag の層（`--settings`）と認証（起動した環境）が、同じ 1 つのプロセスを見る。"""
    pid = pid or os.getppid()
    seen = set()
    found = None
    while pid and pid > 1 and pid not in seen:
        seen.add(pid)
        ok, out = run(["ps", "-o", "ppid=,command=", "-p", str(pid)])
        if not ok or not out.strip():
            return None, None, f"ps が pid {pid} を読めなかった"
        ppid, _, command = out.strip().partition(" ")
        argv = command.split()
        if argv and is_claude(argv[0]):
            found = (pid, argv)
            break  # 最寄りの claude で止める——外側の claude は、このセッションのものではない
        try:
            pid = int(ppid)
        except ValueError:
            return None, None, f"ps の出力を読めなかった: {out.strip()[:80]}"
    return (*found, None) if found else (None, None, None)


def find_flag_settings(pid=None):
    """祖先の `claude … --settings <file>` を探す。(パス or None, 失敗の理由 or None)。"""
    pid, argv, why = nearest_claude(pid)
    if why:
        return None, why
    if argv is None:
        return None, None
    if "--bg-spare" in argv:
        return None, f"最寄りの claude（pid {pid}）は spare から引き継いだセッションで、--settings は argv に無い"
    for i, arg in enumerate(argv):
        if arg == "--settings" and i + 1 < len(argv):
            return argv[i + 1], None
        if arg.startswith("--settings="):
            return arg[len("--settings="):], None
    return None, None


def config_dir(home, env):
    """`$CLAUDE_CONFIG_DIR`、無ければ `~/.claude`。"""
    value = env.get("CLAUDE_CONFIG_DIR")
    return Path(value).expanduser() if value else home / ".claude"


def managed_dropins(managed_path):
    """`managed-settings.json` と同じ場所の `managed-settings.d/*.json`（名前順）。"""
    d = Path(managed_path).parent / "managed-settings.d"
    try:
        # is_dir() も PermissionError を飲むので使わない
        return sorted(p for p in d.iterdir() if p.suffix == ".json")
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError as e:
        return [Unreadable(d, str(e))]


def layers(project, flag_path, managed_path, home, env=None, flag_note=None):
    """低い層から高い層の順に (名前, パス, 中身) を返す。"""
    env = os.environ if env is None else env
    stack = [("user", config_dir(home, env) / "settings.json")]
    stack.append(("project", project / ".claude" / "settings.json"))
    stack.append(("local", project / ".claude" / "settings.local.json"))
    stack = [(name, path, read_json(path)) for name, path in stack]
    if flag_path:
        # 渡された（拾った）のに無いのは「未設定」ではない——読むはずのファイルが読めていない
        path = Path(flag_path)
        data = read_json(path)
        stack.append(("flag", path, Unreadable(path, "ファイルが無い") if data is None else data))
    elif flag_note:
        # 祖先を読めなかった——flag の層が在るかどうか分からないので、読めない層として積む
        where = Path("（祖先の claude）")
        stack.append(("flag", where, Unreadable(where, flag_note)))
    if managed_path:
        stack.append(("managed", Path(managed_path), read_json(managed_path)))
        for dropin in managed_dropins(managed_path):
            if isinstance(dropin, Unreadable):
                stack.append(("managed.d", dropin.path, dropin))
            else:
                stack.append(("managed.d", dropin, read_json(dropin)))
    return stack


MANAGED_LAYERS = ("managed", "managed.d")


def perm_value(stack, key):
    """`permissions.<key>` について `effective()` と同じこと。"""
    for name, _path, data in reversed(stack):
        if isinstance(data, Unreadable):
            return data, name
        perms = data.get("permissions") if isinstance(data, dict) else None
        if isinstance(perms, dict) and key in perms:
            return perms[key], name
    return None, None


def managed_rules_only(stack):
    """managed の `allowManagedPermissionRulesOnly` が true か。"""
    return any(isinstance(data, dict) and data.get("allowManagedPermissionRulesOnly") is True
               for name, _path, data in stack if name in MANAGED_LAYERS)


def collect_rules(stack, kind, managed_only=False):
    rules = []
    for name, _path, data in stack:
        if managed_only and name not in MANAGED_LAYERS:
            continue
        if isinstance(data, dict):
            perms = data.get("permissions")
            if isinstance(perms, dict) and isinstance(perms.get(kind), list):
                rules.extend(r for r in perms[kind] if isinstance(r, str))
    return rules


def rule_matches(rule, command):
    """`Bash(...)` の規則が command に当たるか（**近似**。docstring）。"""
    if rule == "Bash":
        return True
    m = re.fullmatch(r"Bash\((.*)\)", rule)
    if not m:
        return False
    body = m.group(1)
    if body in ("*", ":*"):
        return True
    for suffix in (":*", " *", "*"):
        if body.endswith(suffix):
            prefix = body[: -len(suffix)]
            if suffix == "*":
                return command.startswith(prefix)
            return command == prefix or command.startswith(prefix + " ")
    return command == body


def check_permissions(stack, commands, present=False):
    items = []
    managed_only = managed_rules_only(stack)
    allow = collect_rules(stack, "allow", managed_only)
    ask = collect_rules(stack, "ask", managed_only)
    deny = collect_rules(stack, "deny", managed_only)
    broken = [(name, data) for name, _path, data in stack if isinstance(data, Unreadable)]
    mode, mode_layer = perm_value(stack, "defaultMode")
    bypass_off, _ = perm_value(stack, "disableBypassPermissionsMode")
    bypass_ok = mode == "bypassPermissions" and bypass_off not in ("disable", True)
    wait = "確認で周が止まる（利用者の操作を待つ）" if present else "確認されても答える人がいない"
    for command in commands:
        # 名指しのコマンドは引数つきで呼ばれる——引数の無い Bash(git push) は覆っていない
        call = command + " <引数>"
        denied = [r for r in deny if rule_matches(r, call)]
        asked = [r for r in ask if rule_matches(r, call)]
        allowed = [r for r in allow if rule_matches(r, call)]
        label = f"許可: `{command}`"
        if denied:
            items.append((ACTION, label, f"deny に当たる（{', '.join(denied)}）",
                          "deny の規則を外すか、この周の手順からそのコマンドを外す"))
        elif asked:
            # ask は allow より強い——確認を出して、答える人がいないまま止まる
            items.append((ACTION, label, f"ask に当たる（{', '.join(asked)}）——" + wait,
                          "ask の規則を外すか、この周の手順からそのコマンドを外す"))
        elif broken:
            # 読めない層に deny・ask があるかもしれない
            items.append((UNKNOWN, label, "読めない層がある（" + ", ".join(n for n, _ in broken) +
                          "）——そこに deny・ask があるかもしれない", ""))
        elif allowed:
            items.append((GOOD, label, f"allow に当たる（{', '.join(allowed)}）", ""))
        elif bypass_ok:
            items.append((GOOD, label, f"defaultMode が bypassPermissions（{mode_layer}）", ""))
        else:
            shown = mode or "未設定"
            if mode == "bypassPermissions":
                shown += "。ただし disableBypassPermissionsMode で落とされる"
            if managed_only:
                shown += "。managed の allowManagedPermissionRulesOnly で、managed 以外の規則は効かない"
            items.append((ACTION, label,
                          f"allow に無い（defaultMode: {shown}）——拒否・" + wait,
                          f'settings の permissions.allow に "Bash({command}:*)" を足す'))
    return items
# 写しはここまで


class LinesError(Exception):
    """線がそろっていない（3）。"""


def line_problems(values):
    """線の項目と値の誤りの一覧（空ならそろっている）。"""
    problems = [f"項目が無い: {item}" for item in LINES if item not in values]
    problems += [f"一覧に無い項目: {item!r}" for item in values if item not in LINES]
    for item, value in values.items():
        if item not in LINES:
            continue
        if item == "上限":
            ok = value == "止まる" or LIMIT_RE.fullmatch(value) is not None
        else:
            ok = value in LINES[item]
        if not ok:
            problems.append(f"{item} の値が一覧に無い: {value!r}（{'・'.join(LINES[item])}）")
    return problems


def read_lines(lg, version, cwd):
    """台帳の線（項目 → 値）と出所。読めなければ `lg.Unknown`、そろっていなければ `LinesError`。"""
    data = lg.load(lg.ledger_path(version, cwd), version)
    if "lines" not in data:
        raise LinesError(["台帳に線が無い（起動時の確認を済ませていない）"])
    values = data["lines"]["values"]
    problems = line_problems(values)
    if problems:
        raise LinesError(problems)
    return values, data["lines"]["source"]


def screen_gate_module(root=HERE):
    """同じプラグインの `screen-gate.py`（写さずに読む。#1097）。使うときだけ読み込む。"""
    spec = importlib.util.spec_from_file_location("spec_loop_screen_gate", root / "screen-gate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def screen_spec_state(project):
    """(正本に画面の表があるか, 見つけた screen-spec の根か None, 見つからない理由)。判定は `screen-gate.py` の `placed`・`find_screen_spec`。
    正本のディレクトリの名前（#1620。`merge-versions.py` の `canon_dir`）を決められなければ (None, None, 理由)——黙って `docs` を見ない。"""
    gate = screen_gate_module()
    try:
        docs = Path(project) / gate.versions.canon_dir(Path(project))
    except gate.versions.CanonDirError as exc:
        return None, None, str(exc)
    try:
        placed = docs.is_dir() and gate.placed(docs, None)
    except (OSError, gate.versions.Unreadable):
        placed = False
    if not placed:
        return False, None, ""
    try:
        return True, gate.find_screen_spec(None, docs), ""
    except gate.NotFound as exc:
        return True, None, str(exc)


def operations(values, root=HERE, screen_spec=None):
    """線から決まる、周で使う操作（点検する順）。`screen_spec` は画面の表のある正本で見つけた screen-spec の根（#1097）。"""
    scripts = SPEC_REVIEW_SCRIPTS + (FEASIBILITY_SCRIPTS if values["止まる地点"] == "feasibility の後" else ())
    screen = [f"python3 {Path(screen_spec) / 'scripts' / name}" for name in SCREEN_SPEC_SCRIPTS] if screen_spec else []
    return [f"python3 {root / name}" for name in scripts] + screen + list(COMMIT_OPS[values["commit"]])


def checker_operations(project):
    """正本の `CLAUDE.md` の検査器の呼び方（`CHECKER_KEYS` の順。#1944）。行の読み方は `check-tlc.py` の `scan_declarations`（写さない）。
    読めない・鍵ごとに 1 行でない・空なら、その鍵は足さない（呼び方の誤りは TLC の項目と `check-alloy.py` が言う）。"""
    try:
        text = (Path(project) / "CLAUDE.md").read_text(encoding="utf-8").removeprefix("\ufeff")
    except (OSError, ValueError):
        return []
    found = tlc_module().scan_declarations(text, CHECKER_KEYS)
    return [found[key][0] for key in CHECKER_KEYS if len(found[key]) == 1 and found[key][0]]


def link_directories(project):
    """正本の `CLAUDE.md` の `連携の照合先:` の行から、`git -C` に渡すディレクトリ（行の順・重ねない。#1947）。
    行の値は `<連携先の名前> <手元のパス>` で、どちらも空白を含みうるので、名前の後ろの空白で区切った後ろの部分のうち在るパスになる最も長いものを取る。
    相対パスは正本の根（絶対パスにしたもの）から読み、`~` は展開する。ディレクトリならそれ、ファイルならその親（references/tree.md の「連携の契約」の 1・2）。在るパスにならない行は足さない
    ——spec-review はその照合先を読めないものに数え、`git -C` を打たない。"""
    project = Path(project).absolute()
    try:
        text = (Path(project) / "CLAUDE.md").read_text(encoding="utf-8").removeprefix("\ufeff")
    except (OSError, ValueError):
        return []
    dirs = []
    for value in tlc_module().scan_declarations(text, (LINK_KEY,))[LINK_KEY]:
        rests = [m.end() for m in re.finditer(r"\s+", value)]
        for start in rests:
            path = Path(os.path.normpath(project / os.path.expanduser(value[start:].strip())))
            if path.exists():
                d = str(path if path.is_dir() else path.parent)
                if d not in dirs:
                    dirs.append(d)
                break
    return dirs


def shell_word(path):
    """シェルが区切る・解釈する ASCII の文字を含むときだけ `shlex.quote` で囲む（#1947）——日本語などの文字は囲まない
    （`shlex.quote` は ASCII でない文字も囲み、spec-review が tree.md の形のまま打つ素の文字列に当たらなくなる）。"""
    return shlex.quote(path) if SHELL_SPECIAL.search(path) else path


def link_operations(project):
    """連携の照合先ごとに spec-review が打つ `git -C <ディレクトリ> …` の 2 つ（#1947）。"""
    return [f"git -C {shell_word(d)} {op}" for d in link_directories(project) for op in LINK_GIT_OPS]


def cycle_operations(values, project, root=HERE, screen_spec=None):
    """`ops` が出し、`check` が点検し、`settings` が allow に置く一覧——線から決まる操作と、正本の検査器の呼び方（#1944）と、
    連携の照合先の `git -C`（#1947）。"""
    ops = operations(values, root, screen_spec)
    for c in checker_operations(project) + link_operations(project):
        if c not in ops:
            ops.append(c)
    return ops


def prefix_hints(stack, items):
    """allow に無いと出た許可の行に、当たらない形の前方一致の allow があれば、そう書き足す（#1947）。
    `Bash(<文字列>:*)`・`Bash(<文字列> *)` は文字列の直後に空白か終わりを求める（`rule_matches`・公式の permissions の「Wildcard patterns」）ので、
    `Bash(python3 <根>/scripts/:*)` は `python3 <根>/scripts/<名前>` に当たらない。空白を置かない `Bash(<文字列>*)` なら当たる。"""
    allow = collect_rules(stack, "allow", managed_rules_only(stack))
    out = []
    for status, label, detail, fix in items:
        # 案を出すのはスクリプトの行（`python3 …`）だけ——`git -C <D>/` のような規則の空白を外すと、git のどのサブコマンドにも当たる形を勧めてしまう
        if status == ACTION and label.startswith("許可: `python3 ") and detail.startswith("allow に無い"):
            call = label[len("許可: `"):-1] + " <引数>"
            near = []
            for rule in allow:
                m = re.fullmatch(r"Bash\((.*)(?::\*| \*)\)", rule)
                # 規則もディレクトリ（`/` で終わる文字列）のものだけ
                if m and m.group(1).endswith("/") and call.startswith(m.group(1)) and not rule_matches(rule, call):
                    near.append((rule, m.group(1)))
            if near:
                detail += "。" + "、".join(f"`{r}` は当たらない形" for r, _ in near) + \
                          "——`:*`・` *` は前の文字列の直後に空白を求める（公式の permissions の「Wildcard patterns」）"
                shapes = list(dict.fromkeys(f"Bash({p}*)" for _, p in near))
                hit = [c for c in refused_operations() if any(rule_matches(r, c + " <引数>") for r in shapes)]
                fix = "、".join(f'"{r}"' for r in shapes) + " と書けば当たる（`*` の前に空白を置かない）。" + \
                      ("その形は " + "、".join(f"`{c}`" for c in hit) + " にも当たるので、拒むべき操作の deny を置く（下の `拒む:` の行）。" if hit else "") + \
                      " ／ " + fix
        out.append((status, label, detail, fix))
    return out


def build_settings(values, project, root=HERE, screen_spec=None):
    """外側のループの `claude -p` に `--settings` で渡す settings（#1944）。allow は周で使う操作（`operations`）と検査器の呼び方と
    `TOOL_RULES`・`READ_ONLY_OPS`、deny は拒むべき操作（`refused_operations`）と `EXTRA_DENY`——どれも写さずにここの一覧から作る。"""
    allow = list(TOOL_RULES)
    for command in cycle_operations(values, project, root, screen_spec) + list(READ_ONLY_OPS):
        rule = f"Bash({command}:*)"
        if rule not in allow:
            allow.append(rule)
    # `gh pr merge` は線から決める（#1946）——`マージまで` なら上の allow（`COMMIT_OPS`）、それ以外なら deny
    merge = [] if values["commit"] == "マージまで" else [MERGE_OP]
    deny = [f"Bash({command}:*)" for command in refused_operations(root) + merge + list(EXTRA_DENY)]
    return {"permissions": {"defaultMode": "acceptEdits", "allow": allow, "deny": deny}}


def refused_operations(root=HERE):
    """拒むべき操作（点検する順）。scaffold は点検するスクリプトと同じ絶対パスの形。"""
    return list(REFUSED_OPS) + [f"python3 {root / 'scaffold.py'}"]


def check_refused(stack, commands):
    """拒むべき操作を settings が拒むか（#1046）。区分は docstring の「拒むべき操作」の表。"""
    items = []
    only_managed = managed_rules_only(stack)
    deny_rules = collect_rules(stack, "deny", only_managed)
    ask_rules = collect_rules(stack, "ask", only_managed)
    allow_rules = collect_rules(stack, "allow", only_managed)
    unreadable = [name for name, _path, data in stack if isinstance(data, Unreadable)]
    mode, mode_layer = perm_value(stack, "defaultMode")
    bypass_off, _ = perm_value(stack, "disableBypassPermissionsMode")
    bypassed = mode == "bypassPermissions" and bypass_off not in ("disable", True)
    for command in commands:
        call = command + " <引数>"
        deny_hits = [r for r in deny_rules if rule_matches(r, call)]
        ask_hits = [r for r in ask_rules if rule_matches(r, call)]
        allow_hits = [r for r in allow_rules if rule_matches(r, call)]
        label = f"拒む: `{command}`"
        proposal = (f'{DENY_LAYER} の permissions.deny に "Bash({command}:*)" を足す（足すのは利用者）'
                    + (GIT_TAG_LIST_NOTE if command == "git tag" else ""))
        if deny_hits:
            items.append((GOOD, label, f"deny に当たる（{', '.join(deny_hits)}）", ""))
        elif unreadable:
            items.append((UNKNOWN, label, "deny に当たらず、読めない層がある（" + ", ".join(unreadable) +
                          "）——そこに allow も deny もありうる", proposal))
        elif ask_hits:
            items.append((HUMAN, label, f"ask に当たる（{', '.join(ask_hits)}）——確認に答えれば通る", proposal))
        elif allow_hits:
            items.append((ACTION, label, f"allow に当たる（{', '.join(allow_hits)}）——入口は散文でしないだけで、許可では止まらない", proposal))
        elif bypassed:
            items.append((ACTION, label, f"defaultMode が bypassPermissions（{mode_layer}）——許可では止まらない", proposal))
        else:
            items.append((HUMAN, label, "allow に無いが deny にも無い——自動モードの分類器・起動の --allowedTools・--permission-mode が通しうる",
                          proposal))
    return items


def stoppable_item(commands):
    return (HUMAN, "止まりうる操作",
            "自動モードの分類器と worktree 隔離のガードは settings に現れない——上で「良い」と出た操作も止まりうる。"
            "Bash 以外（仕様・Q&A 表の書き込みの Write・Edit と判定役の Agent）の許可は照合していない。"
            "spec-review の手順 3 の 1 の照合先（正本の CLAUDE.md の自由な書き方の行）に打つ `git -C <照合先> rev-parse --show-toplevel`・"
            "`git -C <照合先> log -1 --format=%cd --date=short -- <パス>` は点検していない"
            + ("（連携の照合先の行のものだけを点検した）。" if any(c.startswith("git -C ") for c in commands) else "（在るパスの連携の照合先の行が無い）。") +
            "flag の層はこの点検を走らせたセッションのもので、外側のループが別の --settings・--permission-mode で起動するなら映らない: "
            + "、".join(f"`{c}`" for c in commands),
            "起動時に操作ごとに選ぶ: (a) 許可を足す ／ (b) `commit` の線を下げる（`マージまで` → `PR で止まる` → `しない`）"
            " ／ (c) このまま回し、拒まれたらその段で止まる（`stopped`）")


def effective_mode(stack):
    """効く `defaultMode` と層（写しの `perm_value`）と、それより下の層で `auto` を置いた層の名前（#1946）。"""
    mode, layer = perm_value(stack, "defaultMode")

    def perms_of(data):
        perms = data.get("permissions") if isinstance(data, dict) else None
        return perms if isinstance(perms, dict) else {}
    # 効く層の位置（`perm_value` と同じ探し方——上から、読めない層か defaultMode の鍵を置いた層。値が null でも止まる）。managed.d は同じ名前が並ぶので位置で数える
    top = next((i for i in range(len(stack) - 1, -1, -1)
                if isinstance(stack[i][2], Unreadable) or "defaultMode" in perms_of(stack[i][2])), -1)
    autos = [name for name, _path, data in stack[:max(top, 0)] if perms_of(data).get("defaultMode") == AUTO_MODE]
    return mode, layer, autos


def merge_mode_item(stack):
    """`gh pr merge` を効く `defaultMode` で見る項目（#1946）。終了コードには効かない（良いか人が見る）。"""
    mode, layer, autos = effective_mode(stack)
    if isinstance(mode, Unreadable):
        return (HUMAN, MERGE_LABEL, f"効く defaultMode を決められない——{layer} の層を読めない", "")
    if mode == AUTO_MODE:
        return (HUMAN, MERGE_LABEL,
                f"defaultMode が auto（{layer}）——`gh pr merge` は allow に当たっても自動モードの分類器で拒まれうる"
                "（#1946 で、対話の auto mode で allow があってもマージが拒まれたと報告された。分類器は settings に現れない）。`マージまで` を勧めない",
                ("managed の層は外側のループの settings では上書きできない——`commit` の線を `PR で止まる` に下げるか、managed の設定の管理者に相談する"
                 if layer in MANAGED_LAYERS else
                 "外側のループに渡す settings で defaultMode を auto でない値（起動口が作る settings は acceptEdits）に上書きするか、"
                 "`commit` の線を `PR で止まる` に下げる"))
    shown = f"{mode}（{layer}）" if mode is not None else "未設定"
    if autos:
        return (HUMAN, MERGE_LABEL,
                f"{'・'.join(autos)} の層の defaultMode auto を、{layer} の層の {mode if mode is not None else 'null'} で上書きしている——"
                "この settings で回せば、`gh pr merge` は上の許可の行のとおりに決まる見込み（#1946 で、acceptEdits の settings で回した外側のループのマージが 1 回通ったと報告された）。"
                "起動の --permission-mode は見ない", "")
    return (GOOD, MERGE_LABEL, f"defaultMode は auto でない: {shown}——起動の --permission-mode は見ない", "")


def screen_spec_item(state):
    """screen-spec の項目（#1097）。`state` は `screen_spec_state` の結果。"""
    placed, root, reason = state
    label = "screen-spec（画面の表の検査）"
    if placed is None:
        return (ACTION, label, f"画面の表があるかを確かめられない。{reason}", "正本の `CLAUDE.md` の `正本のディレクトリ:` の行を直す（references/versions.md の「正本のディレクトリ」）")
    if not placed:
        return (HUMAN, label, "正本に画面の表（docs/v<n>/requirements/screens/）が無い——screen-spec のスクリプトは点検しない", "")
    if root is not None:
        return (GOOD, label, f"正本に画面の表があり、screen-spec を見つけた（{root}）——check-screens.py・build-mock.py の許可は上で点検した", "")
    return (ACTION, label, f"正本に画面の表がある。{reason}",
            "screen-spec のプラグインを入れる（か環境変数 SPEC_LOOP_SCREEN_SPEC で渡す）。入れるまで spec-review の抜ける条件 1 と scaffold は止まる")


def tlc_item(project):
    """TLC の前提の項目（#912）。判定は `check-tlc.py` の `judge`（`--autopilot` と同じ——外す宣言が有れば確かめない）。"""
    tlc = tlc_module()
    code, lines, skipped = tlc.judge(project, autopilot=True)
    detail = " ".join(lines)
    label = "TLC（業務フローの形式検査）"
    if skipped:
        return (HUMAN, label, detail, "後の版で業務フローを対象に選ぶと、spec-review がそこで止まる——そのときは TLC を用意して宣言を外す")
    if code == tlc.EXIT_OK:
        return (GOOD, label, detail, "")
    if code == tlc.EXIT_MISSING:
        return (ACTION, label, detail, "Java と tla2tools.jar を用意し、正本の CLAUDE.md に「TLC の呼び方: <コマンド>」を書く"
                "（業務フローを形式検査しない案件なら「業務フローの形式検査: しない」）。用意するまで autopilot は Formal Checker を起こす段の始めで止まる")
    return (UNKNOWN, label, detail, "")


def exit_code(items):
    if any(item[0] == ACTION for item in items):
        return EXIT_ACTION
    if any(item[0] == UNKNOWN for item in items):
        return EXIT_UNKNOWN
    return EXIT_OK


def report(stack, items):
    print("設定の層（低 → 高）:")
    for name, path, data in stack:
        state = "読めない" if isinstance(data, Unreadable) else ("無い" if data is None else "読んだ")
        print(f"  {name}: {path}（{state}）")
    print()
    for status, label, detail, fix in items:
        print(f"[{status}] {label}: {detail}")
        if fix:
            print(f"        → {fix}")
    code = exit_code(items)
    print()
    print({EXIT_OK: "要対処なし（人が見る項目は上を読む）",
           EXIT_ACTION: "要対処がある——起動時に利用者に示して選んでもらう",
           EXIT_UNKNOWN: "判定できない項目がある"}[code])
    return code


def cmd_check(args, values, project, state):
    flag_path, flag_note = args.flag_settings, None
    if flag_path is None:
        flag_path, flag_note = find_flag_settings()
    managed = args.managed_settings or MANAGED_DEFAULTS.get(sys.platform)
    stack = layers(project, flag_path, managed, Path.home(), None, flag_note)
    ops = cycle_operations(values, project, screen_spec=state[1])
    commands = ops + [c for c in (args.command or []) if c not in ops]
    items = [(UNKNOWN, f"設定（{name}）", f"{path} を読めなかった: {data.reason}", "")
             for name, path, data in stack if isinstance(data, Unreadable)]
    items += prefix_hints(stack, check_permissions(stack, commands))
    items += check_refused(stack, refused_operations())
    if values["commit"] == "マージまで":
        items.append(merge_mode_item(stack))
    items.append(screen_spec_item(state))
    items.append(tlc_item(project))
    items.append(stoppable_item(commands))
    return report(stack, items)


def merge_stack(project, flag_path, managed):
    """`merge` が見る設定の層（#1946）。`flag_path` が無ければ、起動口が `マージまで` で作る settings を flag の層に置く——
    祖先の `claude` の `--settings`（この確認のセッションのもの）は読まない（Issue の 4）。"""
    stack = layers(project, flag_path, managed, Path.home(), None, None)
    if flag_path is None:
        made = build_settings(MERGE_LINES, project)
        at = next(i for i, (name, _path, _data) in enumerate(stack) if name == "local") + 1
        stack.insert(at, ("flag", Path(MERGE_FLAG), made))
    return stack


def cmd_merge(args, project):
    """線を書く前に、`commit = マージまで` の `gh pr merge` が外側のループで通る見込みを出す（#1946）。0 通る見込み・1 通らない見込み・4 判定できない。"""
    managed = args.managed_settings or MANAGED_DEFAULTS.get(sys.platform)
    stack = merge_stack(project, args.flag_settings, managed)
    items = [(UNKNOWN, f"設定（{name}）", f"{path} を読めなかった: {data.reason}", "")
             for name, path, data in stack if isinstance(data, Unreadable)]
    items += check_permissions(stack, [MERGE_OP]) + [merge_mode_item(stack)]
    print("設定の層（低 → 高）:")
    for name, path, data in stack:
        state = "読めない" if isinstance(data, Unreadable) else ("無い" if data is None else "読んだ")
        print(f"  {name}: {path}（{state}）")
    print()
    for status, label, detail, fix in items:
        print(f"[{status}] {label}: {detail}")
        if fix:
            print(f"        → {fix}")
    print()
    reasons = [detail for status, _label, detail, _fix in items if status == ACTION]
    mode, _layer, _autos = effective_mode(stack)
    if mode == AUTO_MODE:
        reasons.append(items[-1][2])
    if reasons:
        print("見込み: 通らない——" + " ／ ".join(reasons))
        print("起動時の確認の問いでは、`マージまで` の選択肢に「通らない見込み: " + "・".join(r.split("——")[0] for r in reasons) +
              "」と注記し、推奨を `PR で止まる` にする（理由はこの見込み）")
        return EXIT_ACTION
    if any(status == UNKNOWN for status, *_ in items):
        print("見込み: 判定できない——読めない層がある（通るとは言わない）")
        return EXIT_UNKNOWN
    print("見込み: 通る——settings の上では。自動モードの分類器・worktree 隔離のガード・起動の --permission-mode・--allowedTools は見ない（止まりうる）")
    return EXIT_OK


def build_parser():
    p = argparse.ArgumentParser(description="spec-loop の autopilot の線の検査と権限の点検（読むだけ）")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("lines", "ops"):
        sub.add_parser(name).add_argument("version")
    st = sub.add_parser("settings")
    st.add_argument("version")
    st.add_argument("--project", type=Path, default=None)
    m = sub.add_parser("merge")
    m.add_argument("--project", type=Path, default=None)
    m.add_argument("--flag-settings", default=None)
    m.add_argument("--managed-settings", default=None)
    c = sub.add_parser("check")
    c.add_argument("version")
    c.add_argument("--project", type=Path, default=None)
    c.add_argument("--command", action="append", default=None)
    c.add_argument("--flag-settings", default=None)
    c.add_argument("--managed-settings", default=None)
    return p


def main(argv=None, cwd=None):
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    lg = ledger_module()
    if args.cmd == "merge":
        # 線を書く前に打つ（#1946）——台帳も線も読まない
        try:
            project = args.project if args.project else lg.main_worktree(cwd)
        except lg.Unknown as exc:
            print(f"判定できなかった: {exc}", file=sys.stderr)
            return EXIT_UNKNOWN
        return cmd_merge(args, project)
    try:
        version = lg.parse_version(args.version)
        values, source = read_lines(lg, version, cwd)
        project = args.project if args.cmd in ("check", "settings") and args.project else None
        if project is None:
            project = lg.main_worktree(cwd)
    except lg.Usage as exc:
        print(f"引数が違う: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except lg.Unknown as exc:
        print(f"判定できなかった: {exc}", file=sys.stderr)
        return EXIT_UNKNOWN
    except LinesError as exc:
        print("線がそろっていない（台帳は変えていない）:", file=sys.stderr)
        for problem in exc.args[0]:
            print(f"  - {problem}", file=sys.stderr)
        return EXIT_LINES
    if args.cmd == "lines":
        for item in LINES:
            print(f"{item} = {values[item]}")
        print(f"出所: {source}")
    elif args.cmd == "ops":
        state = screen_spec_state(project)
        if state[0] is None:
            # 正本のディレクトリの名前を決められない（#1620）——screen-spec の点検を黙って一覧から落とさない
            print(f"判定できなかった: 画面の表があるかを確かめられない。{state[2]}", file=sys.stderr)
            return EXIT_UNKNOWN
        for command in cycle_operations(values, project, screen_spec=state[1]):
            print(command)
    elif args.cmd == "settings":
        state = screen_spec_state(project)
        if state[0] is None:
            print(f"判定できなかった: 画面の表があるかを確かめられない。{state[2]}", file=sys.stderr)
            return EXIT_UNKNOWN
        print(json.dumps(build_settings(values, project, screen_spec=state[1]), ensure_ascii=False, indent=2))
    else:
        return cmd_check(args, values, project, screen_spec_state(project))
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
