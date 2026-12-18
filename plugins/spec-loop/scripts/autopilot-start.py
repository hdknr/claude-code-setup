#!/usr/bin/env python3
r"""spec-loop の autopilot の外側のループ（`autopilot-loop.py`。#850）を、長期トークンと作り直した settings で起こす起動口（#1944）。

    python3 <spec-loop の根>/scripts/autopilot-start.py <版> [--account <名前>] [--no-long-token] [--resume] [--dry-run] \
        [--no-timer | --interval <分>] [--restart-on-cost] [--managed-settings <path>] [<autopilot-loop.py に渡す引数> …] [-- <claude に足す引数> …]
                                                                                     # 起こす——再開の保険も既定で張る（#2050）
    python3 <…>/autopilot-start.py <版> --timer-install [--interval <分>] [--restart-on-cost] [--account <名前>] [--no-long-token] \
        [<autopilot-loop.py に渡す引数> …] [-- <claude に足す引数> …]                  # 起こさずに保険だけを張る（#1948）
    python3 <…>/autopilot-start.py <版> --timer-remove|--timer-status                # 保険を外す・状態を見る
    python3 <…>/autopilot-start.py <版> --tick [--restart-on-cost] [--account <名前>] …  # 保険（OS のジョブ）が打つ形
    python3 <…>/autopilot-start.py <版> [--account <名前>] --switch [--dry-run] [--no-timer] [<autopilot-loop.py に渡す引数> …]  # アカウントを替えて起こし直す（#1982）
    python3 <…>/autopilot-start.py [--account <名前>] --store-token|--status|--check   # 長期トークンの起動口に渡す
    python3 <…>/autopilot-start.py --install-launcher [置く場所]                         # 版を含まない起動口 spec-loop-autopilot を置く

**正本リポジトリの中（メインの作業ツリーでも worktree でもよい）で打つ。** 置いた起動口なら `spec-loop-autopilot <版> --account <名前>` と同じ。

## なぜ在るのか（#1944）

外側のループを長期トークンで回すには、`autopilot-loop.py` と dev-loop の `launch-with-long-token.sh` を、どちらもプラグインの版を含むパスで書き、
`claude -p` に渡す settings の allow に spec-loop のスクリプトを版を含む絶対パスで 1 本ずつ書く必要があった。実案件では、その allow に spec-review が使う
スクリプトが足りず（点検の一覧にも無く、点検は通った）、周の途中で拒まれて止まり、利用者が settings を手で直して `--lines` と台帳の `set` を打ち直した。
この起動口は、**起動のたびに今の版のパスで settings を作り直して点検し、通ったときだけ外側のループを起こす**——プラグインを更新しても、打つコマンドも settings も書き直さない。

## 1 回の起動（`<版>`）

0. この起動口が、Claude Code が読み込む spec-loop（`installed_plugins.json` の `installPath`）の中に無ければ 4——作る settings のパスが、`claude -p` が打つスクリプトのパスと食い違う
   （周の途中で拒まれて止まる）。記録が無い・spec-loop を記録していなければ確かめない（プラグインで入れていない）。
1. 台帳（`autopilot-ledger.py status <版>`）を見る。`done` なら何もせず 0。台帳が無ければ 3（対話で `/spec-loop:autopilot <版>` を起動して線を確かめる）。
   `stopped` なら理由と頼むことを出し、**`--resume` が無ければ 3**（`--resume --timer-install` も `--resume` と同じ）。読めない台帳は 4。
2. 線（`autopilot-check.py lines <版>`）がそろっていなければ 3。
3. settings を作る（`autopilot-check.py settings <版>`。何を allow・deny に置くかはその docstring の「外側のループに渡す settings」を正とする）。
   **書く先は台帳の隣の `.claude/plans/spec-autopilot-v<版>-settings.json` で、毎回上書きする**——手で直さない。足したい許可は正本の `.claude/settings.local.json` に足す。
4. 作った settings を `autopilot-check.py check <版> --flag-settings <それ>` に当てる。要対処（1）なら 5、判定できない（4）なら 4 で止まり、外側のループを起こさない。
5. 長期トークンの起動口（dev-loop の `launch-with-long-token.sh`。下の「見つけ方」）を探し、`[--account <名前>] --check` を当てる。見つからない・0 でなければ 6。
   `--no-long-token` なら探さずに素の `claude` を使う（対話ログインのトークンは 8 時間で切れる——#584）。
5a. **再開の保険を張れるかを確かめる**（#2050。`--tick` と `--no-timer` では確かめない）——保険を張れる OS（下の「再開の保険」）で、道具（`launchctl`・`crontab`）が PATH に在り、置いた起動口（`--install-launcher`）があること。
   無ければ 3（OS が違う・道具が無ければ 4）で、**台帳を戻さず、ループも起こさない**——張らずに回すなら `--no-timer` を付けて打ち直す。
6. `--resume` で台帳が `stopped` だったなら、ここで `autopilot-ledger.py set <版> status=running reason= next=` を打つ（**点検が通った後だけ**）。
6a. **再開の保険を張る**（#2050。下の `--timer-install` と同じ——張ってあれば置き換える）。張る引数は**この起動に渡したもの**——`--account`・`--no-long-token`・
   `--restart-on-cost`・`--interval`（無ければ 30 分）・`--managed-settings`・ループの引数・claude の引数。張れなければ（`launchctl`・`crontab` の失敗など）その終了コードで止まり、
   ループは起こさない（台帳は running に戻したまま）。**`--no-timer` なら張らず、張ってあれば外す**（このリポジトリと版のものだけ）。`--tick` は張らない（保険そのものが打っている）。
   **ループの終わりの記録（`-run.json`）に `no_timer`（`--no-timer` で起こしたか）を残す**——下の `--switch` が引き継ぐ。
   ループが中断（130）・シグナルで終わり、保険が張ってあれば、次の発火で起こし直すことと止め方（`--timer-remove`）を出す。
7. メインの作業ツリーを cwd にして、`autopilot-loop.py <版> --claude "bash <起動口> [--account <名前>]" [<渡す引数> …] -- --settings <作った settings> [<claude に足す引数> …]` を
   **子として起こし、終わるまで待つ**（#1948。前は exec で置き換わっていた）。起動口の終了コードはループの終了コード（シグナルで殺されたら 128 + その番号）。
   `--dry-run` なら 6・6a・7 をせずに、起こすコマンドと保険を張る（張らない）ことを出して 0（5a が通らなければ 3）。

### ループを 1 本に保つ（#1948）

**1 の後、settings を作る前に、台帳の隣のロックのファイル `.claude/plans/spec-autopilot-v<版>-run.lock` を `flock`（排他・待たない）で取る。**
取れなければ、同じリポジトリと版のループが動いている——**2 本目を起こさず、settings も書き換えずに 7 で止まる**（`--tick` なら 0）。
取ったロックはループが終わるまで持つ——起動口と、子のループ（ファイル記述子を渡す）の両方が持つので、起動口だけが殺されてもループが生きていれば取れない。
**7 で子を起こす直前に、終わりの記録 `.claude/plans/spec-autopilot-v<版>-run.json` を `{"pid": <起動口>, "started": <UTC>, "exit": null, "ended": ""}` で書き、
ループが終わったら `exit` に終了コード（シグナルで殺されたら負）と `ended` を書く**——終わりの無い記録は「落ちた（起動口ごと殺された・Mac の再起動）」である。
子はプロセスグループを分けて起こし（`preexec_fn=os.setpgrp`——Python 3.10 でも動く形）、起動口が受けた SIGINT・SIGTERM・SIGHUP を受けるたびに子に渡す（起動時に無視させられていたものは除く）。
子を起こせなければ（`OSError`・`ValueError`・`TypeError`・`SubprocessError`）記録の終わりに 4 を書いて 4 で止まる——終わりの無い記録を残さない（`--tick` が落ちたと読んで同じ失敗を繰り返さない）。

## 再開の保険（#1948）

外側のループが落ちる（起こした端末・セッションを閉じた・Mac を再起動した）と、無人のあいだ誰も起こし直さない。**保険は OS のジョブで、間隔ごとに起動口を `--tick` で打つ。**
セッションの中のタイマー（`CronCreate`）ではない——外側のループはセッションの外で動くので、セッションの中のタイマーでは落ちたループから戻せない。

### `<版> --tick`（OS のジョブが打つ）

1. 台帳が `done`・`stopped` なら、**保険を外し**（下の `--timer-remove` と同じ。台帳の `timer` に外したことを書く）、起こさずに 0。外した記録には張り直し方を書く。**`--resume` で戻せば、起動の 6a が保険も張り直す**（#2050。`--no-timer` なら張らない）。台帳が無い・読めなければ 3・4（外さない）。
2. ロックが取れなければ（ループが動いている）、何もせずに 0。
3. **前のループの終わり（`-run.json`）を見て、ループが自分で止まっていないときだけ先へ進む**——記録が無い・終わりが無い（落ちた）・130（中断）・負（シグナルで殺された）なら進む。
   **11（費用の上限）は `--restart-on-cost` があるときだけ進む**（起こし直すと費用の合計は 0 から数える——上限はループ 1 本ごとになる）。
   ほか（0・3・4・6〜10・12、`--restart-on-cost` の無い 11）なら、理由を出して起こさずに 0——空回り・起動の上限・`claude` の失敗・週の上限・費用を取れないの歯止めを、起こし直して外さない。
   利用者が手で起こし直せば、新しい記録で保険がまた効く。
4. 「1 回の起動」の 2〜6 と同じ（線・settings・点検・長期トークン。止まれば同じ終了コード）。
5. **端末から切り離して（fork して新しいセッションで）7 を行い、自分はすぐ 0 で終わる**——OS のジョブがループの終わりまで残らない（launchd のジョブを外すときにループを道連れにしない）。
   `--dry-run` なら切り離さずに、起こすコマンドを出して 0。

### `<版> --timer-install [--interval <分>] [--restart-on-cost]`

**ループを起こさずに保険だけを張る**（動いているループに後から張る・張る引数を替える）。**起こすときは打たなくてよい**——起動（`--resume` を含む）が既定で張る（上の 6a。#2050）。
`--resume` と一緒に渡すと、`--resume` の起動と同じ（戻して、張って、起こす。`--dry-run` も置ける。ループが動いていれば 7 で、張らない——動いているループに張るのは `--timer-install` だけ）。
`--tick`・`--no-timer` と、`--resume` が無ければ `--dry-run` とも一緒に渡さない（2）。
台帳が `running` で、置いた起動口（`--install-launcher`。`PATH` の `spec-loop-autopilot` か `~/.local/bin/spec-loop-autopilot`）があるときだけ張る——無ければ 3。
ジョブが打つのは `bash <置いた起動口> <版> --tick [--restart-on-cost] [--no-long-token] [--account <名前>] [<ループの引数> …] [-- <claude の引数> …]`（張るときに渡したものをそのまま）で、
cwd は正本のメインの作業ツリー、出力は台帳の隣の `spec-autopilot-v<版>-timer.log` に足していく。間隔は既定 30 分（5〜59 分）。
ジョブの名前は `io.github.hdknr.spec-loop-autopilot.<メインの作業ツリーのパスの SHA-256 の先頭 12 桁>.v<版>`（リポジトリと版ごとに 1 つ）。

- **macOS**: `~/Library/LaunchAgents/<名前>.plist`（`StartInterval`・`WorkingDirectory`・`AbandonProcessGroup`・ログ・張ったときの `PATH` と `CLAUDE_CONFIG_DIR`）を置いて `launchctl bootstrap gui/<uid> <plist>`。
- **Linux**: crontab に `*/<分> * * * * cd <作業ツリー> && PATH=<張ったときの PATH> <ジョブのコマンド> >> <ログ> 2>&1 # <名前>` の 1 行（印は行末の `# <名前>`）。
- **張り直しは置き換え**——同じ名前のものがあれば外してから張る（2 本にしない）。張ったら台帳の `timer` に「張った時刻・種類と名前・間隔・外し方」を書く。
- OS は `sys.platform`（環境変数 `SPEC_LOOP_TIMER_PLATFORM` に `darwin`・`linux` を置けばそれ。テストの口）で決め、ほかは 4。`launchctl`・`crontab` は `PATH` から呼ぶ。

### `<版> --timer-remove`・`<版> --timer-status`

`--timer-remove` はこのリポジトリと版の名前のものだけを外し（`launchctl bootout` して plist を消す・crontab の印の行を消す。ほかの行と plist は残す）、外したら台帳の `timer` に書く。張っていなければそう言って 0。
**`bootout` が失敗した・plist を消せないなら、外したと書かずに 4**（`--tick` が自分のジョブを外すときだけは、plist を消して台帳に書いてから `bootout` し、その結果を見ない——自分が止められても外れている）。
`--timer-status` は張ったか（plist と `launchctl print`・crontab の行）・台帳の `timer`・ループが動いているか（ロック）・前のループの終わり・次の `--tick` がすることを出す。**何も書かない**。張っていれば 0、無ければ 3。

`--managed-settings <path>` は 4 の点検に渡す（既定は `autopilot-check.py` の既定の場所。テストが実機の managed の層を読まないための口でもある）。
`autopilot-loop.py` の引数（`--max-total-usd` など）はそのまま渡す。**`--claude` と `--settings` は渡せない**（この起動口が決める。2）——
`autopilot-loop.py` は argparse の略記を受ける（`--clau` を `--claude` と読む）ので、ループに渡す引数では `--claude` の頭の部分（`--c` 以上）も拒む。

## `<版> --switch`（アカウントを替えて起こし直す。#1982）

利用上限で止まったループを、別のアカウント（`--account <名前>`。付けなければ既定の項目）の長期トークンで起こし直す。**手順の原本は公開ページ
https://hdknr.github.io/claude-code-setup/usage/switch-account/ を正とする**（cruise の `dev-loop-cruise --switch` と同じ形）。「1 回の起動」と同じ順で、違うのは次だけ:

- **ループが動いていれば（ロックが取れなければ）、記録の pid（起動口）を名指して 7——止めない**（止めるかは利用者が決める。SIGTERM を起動口に送ればループにも渡る。**保険が張ってあれば、SIGTERM の前に `--timer-remove` で外すよう出す**——シグナルで殺した終わりは `--tick` が「自分で止まっていない」と読み、前のアカウントで起こし直す。#2050 で保険が既定になった）。
- 台帳が `stopped` でも `--resume` は要らない——**点検と長期トークンの `--check` が通った後に** running に戻す（`--resume` と同じ）。`--check` が 0 でなければ 6 で、保険にも台帳にも触れない。
- **再開の保険が張られていれば、外して、`--account` だけ替えて張り直す**——間隔・`--restart-on-cost`・ループの引数・`--managed-settings` は張ってあったジョブのコマンドのまま
  （前の保険の `--no-long-token` は外す——張り直したジョブは長期トークンで起こす）。**いま起こすループには、今回渡した引数だけが渡る**（保険の引数は引き継がない——
  ふだんの起動と同じ。`--max-total-usd` などは打つたびに渡す）。
  張り直せなければ（置いた起動口が無いなど）その終了コードで止まり、保険は外れたまま、ループは起こさない——前のアカウントのジョブを残さない。
- **張られていなければ、ふだんの起動と同じく既定で張る**（#2050。上の 5a・6a——今回渡した `--account` とループの引数で、間隔は 30 分）。
  **ただし前のループを `--no-timer` で起こしていれば（記録の `no_timer`）、それを引き継いで張らない**（cruise の `dev-loop-cruise --switch` の #2049 と同じ考え——
  利用者が選んだ「保険を張らない」を切り替えで黙って覆さない。**ただし cruise は引数を 1 つでも置けば何も引き継がないが、ここは引数を置いても `no_timer` を引き継ぐ**——
  autopilot の `--switch` はもともと前の引数をループに引き継がず、引き継ぐのは張ってあった保険の形だけなので、`no_timer` もその保険の形として扱う。張りたいなら `--switch` の後に `--timer-install`）。記録に `no_timer` が無い（#2050 より前の起動口が書いた）なら張る側に読む。
- **`--no-timer` を付ければ張らず、張ってあれば外す**（張り直さない）。
- `--dry-run` は保険を張り直さず（張らず・外さず）、台帳も書かず、張り直す（張る・張らない）ことだけを言う。
- `--tick`・`--resume`・`--restart-on-cost`・`--no-long-token`・`--interval`・`--timer-*` とは一緒に渡さない（2）。

### 長期トークンの起動口の見つけ方

環境変数 `SPEC_LOOP_LONG_TOKEN_LAUNCHER` があればそのファイル。無ければ `${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/cache/claude-code-setup/dev-loop/<版>/skills/dev-loop/scripts/launch-with-long-token.sh`
のうち版の数の並びがいちばん大きいもの。**dev-loop を写さない**——起動口はキーチェーンを読み、トークンを出力に出さない守りを持っている（その docstring を正とする）。
**spec-loop だけを入れた利用者は、dev-loop を入れるか `--no-long-token` で起こす**——見つからなければ、その 2 つを出して止まる。

## `--store-token`・`--status`・`--check`

長期トークンの起動口に `[--account <名前>] <それ>` を渡して置き換わる（exec）。登録・確かめ方・終了コードは起動口の docstring を正とする。見つからなければ 6。

## `--install-launcher [置く場所]`

版を含まない起動口 `spec-loop-autopilot` を置く（既定は `~/.local/bin`）。置いたものは呼ぶたびに、Claude Code が読み込む spec-loop
（`${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/installed_plugins.json` の `spec-loop@claude-code-setup` の `installPath`。1 つに決まるときだけ）の `scripts/autopilot-start.py` を、
決まらなければ `…/plugins/cache/claude-code-setup/spec-loop/*/scripts/autopilot-start.py` のうち `sort -V` でいちばん後ろのものを `python3` で呼ぶ
（キャッシュに在る最大の版が読み込まれる版とは限らない——リポジトリの `CLAUDE.md` の「キャッシュに在ることは、読み込まれることではない」）。
**置いた起動口でないファイル・シンボリックリンク・ディレクトリが同じ名前で在れば上書きせずに 2**。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 台帳が `done`・`--dry-run` で起こせる形がそろった（`--switch` でも）・`--install-launcher` で置いた・保険を張った・外した・`--timer-status` で張ってある・`--tick` で何もしなかった・切り離して起こした。起こしたら `autopilot-loop.py` の終了コード（シグナルで殺されたら 128 + 番号）。長期トークンの起動口のモードはその終了コード（exec） |
| 2 | 引数が違う（版の形・`--account` の名前・渡せない引数・組み合わせられない引数・`--interval` の範囲）・`--install-launcher` で置けない |
| 3 | 利用者の操作が要る——台帳が無い・線がそろっていない・`stopped` で `--resume` が無い・保険を張るのに台帳が `running` でない・置いた起動口が無い（起動が既定で張るときも——`--no-timer` で避けられる）・`--timer-status` で張っていない |
| 4 | 判定できなかった——git の外・台帳が読めない・settings を作れない・書けない・点検が判定できない・ロックを取れない・保険を張れない OS・`launchctl`・`crontab` が失敗した |
| 5 | 点検に要対処がある（作った settings でも）——外側のループを起こしていない |
| 6 | 長期トークンの起動口が見つからない・その `--check` が 0 でない |
| 7 | 同じリポジトリと版のループが動いている（ロックが取れない）——2 本目を起こしていない・settings も書いていない（`--switch` でも。起動口の pid を名指す） |

## 何を守り、何を守らないか

守る:

- **点検に要対処・判定できないがあれば、外側のループを起こさない**（5・4）。
- **settings は起動のたびに作り直す**——前の版のパスの settings を使わない。
- **長期トークンの起動口が無ければ、素の `claude` に落ちずに止まる**（6）——落とすのは `--no-long-token` を渡したときだけ。
- **長期トークンの起動口の `--check` が 0 でなければ止まる**（6）——キーチェーンに無い・先に使われる認証が環境にある形を、外側のループの最初の起動の前に見せる。
- **`stopped` の台帳を、`--resume` が無ければ戻さない**（3）。
- **起動（初回・素の起動・`--resume`）は、`--no-timer` が無ければ、ループを起こす前に再開の保険を張る**（#2050）。
- **既定で張る保険は、起動に渡した引数（`--account`・ループの引数・`--interval`・`--restart-on-cost`）を引き継ぐ。**
- **既定で張れない（置いた起動口が無い）なら、台帳を戻さず、ループも起こさない**（3）。
- **`--no-timer` なら保険を張らず、張ってあれば外す**——保険を張れない OS・道具（`launchctl`・`crontab`）の無い環境でも、外せなくても（警告して）止まらずに起こす。
- **`--resume --timer-install` を受け付け、`--resume` と同じ（戻して、張って、起こす）にする。**
- **`--resume` でも、戻すのは点検と `--check` が通った後だけ**——要対処なら `stopped` のまま（5）。
- **台帳が無い・線がそろっていなければ起こさない**（3）——線は対話の起動時の確認でだけ書く。
- **`done` の台帳では何もしない**（0。settings も書かない）。
- **`--claude`・`--settings` を渡させない——ループに渡す引数では `--claude` の略した書き方（`--clau` など）も**（2）——この起動口の決めるものを黙って上書きさせない。
- **Claude Code が読み込む spec-loop の外の起動口では起こさない**（4）——settings のパスが外れて周の途中で拒まれる。
- **`--dry-run` は台帳を書かず、外側のループを起こさない**——保険も張らず外さない（`--tick --dry-run` は done・stopped でも外さない）。
- **`--install-launcher` は、置いた起動口でないファイル・シンボリックリンク・ディレクトリを上書きしない**（2）。
- **`--install-launcher` は、読めないファイルを置いた起動口と見なさない**——上書きしない（2）。
- **置いた起動口は版を含まない**——呼ぶたびに `autopilot-start.py` を探す。
- **置いた起動口は、読み込まれる版の記録（`installPath`）が 1 つに決まればそれを、キャッシュの最大の版より先に使う。**
- **同じリポジトリと版のループが動いていれば（ロックが取れなければ）、2 本目を起こさず settings も書き換えない**（7。`--tick` は 0）。
- **ループは子として走らせ、子にもロックを持たせる**——起動口だけが殺されても、ループが生きていればロックは取れない。
- **起こす直前に終わりを空にした記録を書き、ループが終わったら終了コードを書く**——落ちたら終わりの無い記録が残る。
- **`--tick` は台帳が `done`・`stopped` なら起こさずに保険を外す。**
- **`--tick` は、前のループが自分で止まった（記録の終わりが 0・3・4・6〜10・12）なら起こさない**——起こすのは終わりが無い・130・負のときだけ。
- **`--tick` は、前のループが費用の上限（11）で止まったら、`--restart-on-cost` があるときだけ起こす。**
- **`--tick` は起こすループを端末から切り離し（新しいセッション）、終わりを待たずに返る。**
- **`--tick` は保険を張り直さない**（#2050）——保険そのものが打っている。
- **`--timer-install` は台帳が `running` で、置いた起動口があるときだけ張る**（3）——ジョブは版を含まない起動口を打つ。
- **`--timer-install` の張り直しは置き換えで、同じリポジトリと版のジョブを 2 つにしない。**
- **`--timer-install`・`--timer-remove` は台帳の `timer` に張った・外したことを書く**——張ったときは種類と名前・間隔・外し方も、外したときは張り直し方も。
- **`--timer-remove` はこのリポジトリと版のジョブだけを外す**——ほかの crontab の行・ほかの plist を残す。
- **`--timer-remove` は外せなかったら（`launchctl bootout` の失敗・plist を消せない）、外したと書かずに 4**——外れていないジョブを外したと言わない。
- **`--timer-status` は何も書かない。**
- **`--switch` はループが動いていれば止めずに 7 で止まり、記録の起動口の pid を名指す。**
- **`--switch` は `stopped` の台帳を、点検と `--check` が通った後に running に戻す**——`--resume` は要らない。
- **`--switch` は張ってある保険を、`--account` だけ替えて張り直す**——間隔・`--restart-on-cost`・ループの引数は前のまま。
- **`--switch` が張り直す保険は長期トークンで起こす**——前の保険の `--no-long-token` を外す。
- **`--switch` は保険が張られていなければ、前のループを `--no-timer` で起こしていない限り張る**——記録の `no_timer` を引き継ぐ。
- **`--switch` は `--check` が 0 でなければ、保険にも台帳にも触れない**（6）。
- **`--switch --dry-run` は保険を張り直さず、台帳を書かない。**
- **`--switch` が保険を張り直せなければ、ループを起こさない**——保険は外れたまま（前のアカウントのジョブを残さない）。

守らない:

- **トークンの値**——読まない。`--check` の出力は起動口のもの（値を出さない守りは起動口の docstring）。
- **記録の `installPath` が 1 つに決まらないとき（user と project の scope で違う版など）に、読み込まれる版を選ぶこと**——置いた起動口はキャッシュの最大の版に落ち、
  その版が記録のどれにも無ければ起動口が 4 で止まる（どれかにあれば起こす——その scope の版と食い違うことは確かめない）。
- **記録が読み込まれる版を決めていること**——リポジトリの `CLAUDE.md` の「キャッシュに在ることは、読み込まれることではない」が、記録を書き換えたときの挙動は測っていないと言う。
- **作った settings で Claude Code が実際に許可・拒否すること**——点検と同じ近似で作り、点検で確かめるだけ。
- **判定役が中で走らせる任意の `Bash`**——settings に入らない（`autopilot-check.py` の docstring の「守らない」）。
- **起こした後のこと**——外側のループの決まり（`autopilot-loop.py` の docstring）。
- **置いた起動口の PATH**——置く場所が PATH に無ければ、その旨を出すだけ。
- **本物の launchd・cron がジョブを間隔ごとに起こすこと**（ログインしていないとき・スリープのあいだ・スリープ明けの追いつき方・`launchctl bootstrap` の形・自分のジョブを `bootout` したときの止まり方）——
  テストは偽の `launchctl`・`crontab` で、渡す引数と置くファイルだけを見る。**OS のジョブの環境で長期トークンの起動口がキーチェーンを読めること**も確かめていない。
- **起動口を通さずに起こしたループ**（`autopilot-loop.py` を直に起こす）——ロックも終わりの記録も持たないので、`--tick` はそれを動いていると見ずに 2 本目を起こしうる。
- **起動口だけが殺され、ループが生き残って終わったときの終わり**——記録の終わりは空のまま残るので、次の `--tick` は台帳が `running` なら落ちたと読んで起こし直す（ループが自分で止まっていても）。
- **利用者が意図して止めたループと、落ちたループの区別**——どちらも終わりが 130（中断）なので、保険を張ったまま Ctrl-C で止めると次の発火で起こし直す。止めるなら先に `--timer-remove`。
- **子を起こしてからシグナルの中継を置くまでのあいだに届いたシグナル**——起動口だけが終わり、ループは別のプロセスグループで残りうる（記録の終わりは空のまま）。
- **起こし直したループの費用の合計**——ループ 1 本ごとに 0 から数える。`--max-total-usd` は保険で起こし直すたびに新しい上限になる。
- **`--no-timer` で起こした後に `--timer-install` で張った保険は、記録の `no_timer` に反映しない**——その後の `--switch` は、保険が外れていれば張らない（張ってあれば張り直す）。
- **起動が既定で張る保険は、張ってあった保険の引数を引き継がず、今回の起動の引数で置き換える**（`--interval`・`--restart-on-cost`・`--max-total-usd` も）——引き継ぐのは `--switch` だけ。
- **既定で張る前の確かめ（5a）は OS・道具（`launchctl`・`crontab` が PATH に在るか）・置いた起動口だけ**——`launchctl`・`crontab` が張るときに失敗すると、`stopped` だった台帳は running に戻したまま、ループは起こさずに止まる（打ち直せば張り直す）。
- **`--switch` が保険の張られていないときに張る形は、今回の引数と 30 分**——`--switch` は `--interval`・`--restart-on-cost` を受けないので、前の形に戻すなら後から `--timer-install`。
- **`--switch` の 7 の案内どおりにループが動いているあいだに `--timer-remove` を打つと、台帳の `timer` の書き込みがループの台帳の書き込みと重なりうる**（#1948 の残課題と同じ競合）。
- **`--switch` が引き継ぐ `no_timer` は前のループの記録だけ**——`--timer-remove` で外した保険・記録の無いループ（起動口を通さずに起こしたもの）は引き継がない（張る側に読む）。
- **保険を張った後に線・設定・プラグインが変わること**——`--tick` は起こすたびに「1 回の起動」の 2〜5 を当て直すが、張ったときの引数（ループの引数・`--account`）は張り直すまで変わらない。
- **`--switch` が外してから張り直すまでのあいだ**——保険は外れている（`--tick` が起きない）。張り直しの途中で止められたら外れたまま。
  張り直せなかったとき、`stopped` だった台帳は running に戻したままで、止まった理由（`reason`・`next`）は消えている（保険を張るには running が要るので、戻してから張る）。
- **前のアカウントのトークンが有効か・新しいアカウントの上限が残っているか**——`--check` は項目が在るかを見るだけで、有効かは起動してみるまで分からない。
- **台帳の `timer` への同時の書き込み**——台帳と同じく後勝ち（`autopilot-ledger.py` の docstring）。記録は利用者の操作の跡で、ジョブの実物ではない——在るかは `--timer-status` で見る。
"""

import datetime
import fcntl
import hashlib
import json
import os
import plistlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "autopilot-ledger.py"
CHECK = HERE / "autopilot-check.py"
LOOP = HERE / "autopilot-loop.py"
LAUNCHER_NAME = "spec-loop-autopilot"
LAUNCHER_MARK = "# autopilot-start.py --install-launcher が置いた起動口"
LONG_TOKEN_ENV = "SPEC_LOOP_LONG_TOKEN_LAUNCHER"
LONG_TOKEN_REL = Path("skills") / "dev-loop" / "scripts" / "launch-with-long-token.sh"
ACCOUNT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
TOKEN_MODES = ("--store-token", "--status", "--check")
TIMER_MODES = ("--timer-install", "--timer-remove", "--timer-status")
OWN_FLAGS = ("--no-long-token", "--resume", "--dry-run", "--tick", "--restart-on-cost", "--switch", "--no-timer", *TIMER_MODES)
TIMER_LABEL = "io.github.hdknr.spec-loop-autopilot"  # OS のジョブの名前の頭（#1948）
TIMER_PLATFORM_ENV = "SPEC_LOOP_TIMER_PLATFORM"  # darwin・linux（テストの口）。無ければ sys.platform
INTERVAL_DEFAULT = 30  # 分。cruise の再開タイマーと同じ既定
INTERVAL_MIN, INTERVAL_MAX = 5, 59  # cron の */N の 1 行で書ける範囲
INSTALLED_KEY = "spec-loop@claude-code-setup"  # installed_plugins.json のプラグインの鍵（#1944。読み込まれる版の記録）

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_USER = 3
EXIT_UNKNOWN = 4
EXIT_ACTION = 5
EXIT_TOKEN = 6
EXIT_RUNNING = 7
COST_LIMIT = 11  # autopilot-loop.py の費用の上限の終了コード
INTERRUPTED = 130  # autopilot-loop.py の中断の終了コード

LAUNCHER_BODY = """#!/bin/bash
{mark}（書き直すなら --install-launcher を打ち直す）
#
#     {name} <版> [--account <名前>] [--resume] [--dry-run] [--no-timer] [autopilot-loop.py の引数 …] [-- claude に足す引数 …]
#     {name} [--account <名前>] --store-token|--status|--check
#
# 版を含まない。呼ぶたびに、入っている spec-loop プラグインのいちばん新しい版の autopilot-start.py を探して呼ぶ。
# Claude Code が読み込む版（installed_plugins.json の installPath。1 つに決まるときだけ）を先に使い、無ければキャッシュのいちばん新しい版。
config="${{CLAUDE_CONFIG_DIR:-$HOME/.claude}}"
base="$config/plugins/cache/claude-code-setup/spec-loop"
script=$(python3 -c 'import json,os,sys
try:
    e=json.load(open(sys.argv[1]))["plugins"]["{key}"]
    s={{os.path.join(x["installPath"],"scripts","autopilot-start.py") for x in e if x.get("installPath")}}
    s={{p for p in s if os.path.isfile(p)}}
    print(s.pop() if len(s)==1 else "")
except Exception:
    print("")' "$config/plugins/installed_plugins.json" 2>/dev/null)
[ -n "$script" ] || script=$(ls -d "$base"/*/scripts/autopilot-start.py 2>/dev/null | sort -V | tail -1)
if [ -z "$script" ]; then
    echo "{name}: spec-loop プラグインの autopilot-start.py が見つからない（${{base}}）" >&2
    exit 2
fi
exec python3 "$script" "$@"
"""


class Stop(Exception):
    """起動口を止める（終了コードと理由）。"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def say(message, err=False):
    print(message, file=sys.stderr if err else sys.stdout, flush=True)


def run(argv, cwd):
    """子のプロセスを走らせ、(終了コード, 標準出力, 標準エラー)。"""
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def version_key(path):
    """キャッシュの版のディレクトリの名前を、数の並びで比べる鍵にする（数でない部分は 0 より前）。"""
    return [(1, int(p)) if p.isdigit() else (0, p) for p in re.split(r"[.\-]", path.name)]


def find_long_token():
    """長期トークンの起動口のパス（無ければ None）。見つけ方は docstring。"""
    named = os.environ.get(LONG_TOKEN_ENV)
    if named:
        return Path(named) if Path(named).is_file() else None
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "cache" / "claude-code-setup" / "dev-loop"
    try:
        found = [d for d in base.iterdir() if (d / LONG_TOKEN_REL).is_file()]
    except OSError:
        return None
    return (max(found, key=version_key) / LONG_TOKEN_REL) if found else None


def token_missing_message():
    return ("長期トークンの起動口（dev-loop の launch-with-long-token.sh）が見つからない——dev-loop プラグインを入れる"
            f"（`claude plugin install dev-loop@claude-code-setup`）か、{LONG_TOKEN_ENV} で起動口のパスを渡す。"
            "対話ログインのまま回すなら --no-long-token（トークンは 8 時間で切れる）")


def parse(argv):
    """(モード, 版 or None, account, 自分のフラグの集合, ループの引数, claude に足す引数, 置く場所 or managed, 間隔)。"""
    if "--" in argv:
        cut = argv.index("--")
        argv, extra = argv[:cut], argv[cut + 1:]
    else:
        extra = []
    account = None
    managed = None
    interval = None
    rest = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--account":
            if i + 1 >= len(argv) or not ACCOUNT_RE.fullmatch(argv[i + 1]):
                raise Stop(EXIT_USAGE, "--account の後ろに名前を置く（英数字で始め、英数字と . _ - だけ）")
            if account is not None:
                raise Stop(EXIT_USAGE, "--account が 2 つある")
            account = argv[i + 1]
            i += 2
            continue
        if arg == "--managed-settings":
            if i + 1 >= len(argv) or managed is not None:
                raise Stop(EXIT_USAGE, "--managed-settings の後ろにパスを 1 つ置く")
            managed = argv[i + 1]
            i += 2
            continue
        if arg == "--interval":
            if i + 1 >= len(argv) or interval is not None or not re.fullmatch(r"[1-9][0-9]?", argv[i + 1]) \
                    or not INTERVAL_MIN <= int(argv[i + 1]) <= INTERVAL_MAX:
                raise Stop(EXIT_USAGE, f"--interval の後ろに分を 1 つ置く（{INTERVAL_MIN}〜{INTERVAL_MAX}）")
            interval = int(argv[i + 1])
            i += 2
            continue
        if arg.startswith("--account="):
            raise Stop(EXIT_USAGE, "--account <名前> の形で渡す（= でつながない）")
        rest.append(arg)
        i += 1
    if managed is not None and rest and rest[0] in ("--install-launcher",) + TOKEN_MODES:
        raise Stop(EXIT_USAGE, f"--managed-settings は {rest[0]} と一緒に渡さない")
    if interval is not None and rest and rest[0] in ("--install-launcher",) + TOKEN_MODES:
        raise Stop(EXIT_USAGE, f"--interval は {rest[0]} と一緒に渡さない")
    if rest and rest[0] == "--install-launcher":
        if account is not None or extra or len(rest) > 2:
            raise Stop(EXIT_USAGE, "--install-launcher の後ろは置く場所 1 つだけ（--account は実行するときに渡す）")
        return "install", None, None, set(), [], [], (rest[1] if len(rest) == 2 else None), None
    if rest and rest[0] in TOKEN_MODES:
        if len(rest) > 1 or extra:
            raise Stop(EXIT_USAGE, f"{rest[0]} の後ろに引数を置かない（--account <名前> は置ける）")
        return rest[0], None, account, set(), [], [], None, None
    if not rest:
        raise Stop(EXIT_USAGE, f"使い方: {LAUNCHER_NAME} <版> [--account <名前>] [--resume] [--dry-run] [--no-timer] ／ "
                               f"{LAUNCHER_NAME} [--account <名前>] --store-token|--status|--check ／ --install-launcher [置く場所]")
    version = rest[0]
    if not re.fullmatch(r"[1-9][0-9]*", version):
        raise Stop(EXIT_USAGE, f"最初の引数は版の番号（正の整数。先頭に 0 を付けない。受け取った: {version!r}）")
    flags = {a for a in rest[1:] if a in OWN_FLAGS}
    loop_args = [a for a in rest[1:] if a not in OWN_FLAGS]
    for arg in loop_args + extra:
        if forbidden(arg, abbrev=arg in loop_args):
            raise Stop(EXIT_USAGE, f"{arg.split('=')[0]} は渡せない——この起動口が決める（`--claude` は略した書き方も）")
    check_combination(flags, account, loop_args, extra, managed, interval)
    return "run", version, account, flags, loop_args, extra, managed, interval


def check_combination(flags, account, loop_args, extra, managed, interval=None):
    """保険（#1948・#2050）の引数の組み合わせ。合わなければ Stop(2)。"""
    timers = [f for f in TIMER_MODES if f in flags]
    if len(timers) > 1:
        raise Stop(EXIT_USAGE, f"{' と '.join(timers)} は一緒に渡さない")
    if timers and timers[0] != "--timer-install":
        if flags - {timers[0]} or account is not None or loop_args or extra or managed is not None or interval is not None:
            raise Stop(EXIT_USAGE, f"{timers[0]} の後ろに引数を置かない（<版> {timers[0]} の形）")
    if "--timer-install" in flags and flags & ({"--tick", "--no-timer"} | (set() if "--resume" in flags else {"--dry-run"})):
        raise Stop(EXIT_USAGE, "--timer-install は --tick・--no-timer と、--resume が無ければ --dry-run とも一緒に渡さない")
    if "--no-timer" in flags and (flags & {"--tick", "--restart-on-cost"} or interval is not None):
        raise Stop(EXIT_USAGE, "--no-timer は --tick・--restart-on-cost・--interval と一緒に渡さない（保険を張らないので間隔も起こし直しの形も要らない）")
    if interval is not None and flags & {"--tick", "--switch"}:
        raise Stop(EXIT_USAGE, "--interval は --tick・--switch と一緒に渡さない（--tick は張ってある保険が打つ形・--switch は張ってあった間隔のまま張り直し、張られていなければ 30 分で張る——間隔を変えるなら --switch の後に --timer-install）")
    if "--tick" in flags and "--resume" in flags:
        raise Stop(EXIT_USAGE, "--tick は --resume と一緒に渡さない——stopped は利用者が --resume で戻す")
    if "--switch" in flags and flags & {"--tick", "--resume", "--restart-on-cost", "--no-long-token", *TIMER_MODES}:
        raise Stop(EXIT_USAGE, "--switch は --tick・--resume・--restart-on-cost・--no-long-token・--timer-* と一緒に渡さない"
                               "（stopped は --switch が戻す・張ってある保険は --switch が張り直す。張らないなら --no-timer は置ける）")


def forbidden(arg, abbrev):
    """この起動口が決める引数か。`autopilot-loop.py` は argparse の略記（`--clau` を `--claude` と読む）を受けるので、
    ループに渡す引数では `--claude` の頭の部分（`--c` 以上）も拒む（#1944）。`claude` に渡す引数（`--` の後ろ）は略記を読まないので、完全な名前だけ。"""
    name = arg.split("=")[0]
    if name == "--settings":
        return True
    if abbrev:
        return len(name) >= 3 and "--claude".startswith(name)
    return name == "--claude"


def installed_paths():
    """Claude Code が読み込む spec-loop の場所（installed_plugins.json の `installPath`。#120・#1944）。
    記録が無い・spec-loop が無ければ None（プラグインで入れていない——確かめない）。読めなければ Stop(4)。"""
    path = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "installed_plugins.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise Stop(EXIT_UNKNOWN, f"読み込まれる版の記録を読めない: {path}: {exc}") from exc
    try:
        entries = data.get("plugins", {}).get(INSTALLED_KEY) or []
        paths = [Path(e["installPath"]) for e in entries if isinstance(e, dict) and e.get("installPath")]
    except (AttributeError, TypeError) as exc:
        raise Stop(EXIT_UNKNOWN, f"読み込まれる版の記録の形が違う: {path}") from exc
    return paths or None


def check_installed():
    """この起動口が、Claude Code が読み込む spec-loop の中にあるか。違えば作る settings のパスが外れる（周の途中で拒まれる）。"""
    paths = installed_paths()
    if paths is None:
        return
    here = HERE.parent.resolve()
    if here not in {p.resolve() for p in paths}:
        names = "・".join(str(p) for p in paths)
        raise Stop(EXIT_UNKNOWN, f"この起動口は {here} にあるが、Claude Code が読み込む spec-loop は {names}——作る settings のパスが外れる。"
                                 f"`claude plugin update spec-loop@claude-code-setup` で揃えるか、読み込まれる版の scripts/autopilot-start.py を使う"
                                 f"（置いた起動口は記録の installPath を先に使う）")


def main_worktree(cwd):
    code, out, err = run([sys.executable, str(LEDGER), "path", "1"], cwd)
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳の場所を決められない: {(err or out).strip()}")
    # path は <メインの作業ツリー>/.claude/plans/spec-autopilot-v1.json
    return Path(out.strip()).parent.parent.parent


def start(version, account, flags, loop_args, extra, cwd, managed=None, interval=None):
    check_installed()
    project = main_worktree(cwd)
    tick = "--tick" in flags
    code, out, err = run([sys.executable, str(LEDGER), "status", version], project)
    stopped = False
    dry = "--dry-run" in flags
    if code == 5:
        if tick:
            dry_or_remove(project, version, "台帳が done", dry)
        say(f"台帳は done——何もしない（{out.strip()}）")
        return EXIT_OK
    if code == 3:
        say(out.strip())
        if tick:
            dry_or_remove(project, version, "台帳が stopped", dry)
            say("台帳は stopped——起こさない（--tick）。--resume で戻すと保険も張り直す（--no-timer なら張らない）")
            return EXIT_OK
        if "--resume" not in flags and "--switch" not in flags:
            say(f"台帳は stopped——上の「頼むこと」を済ませたら `{LAUNCHER_NAME} {version} --resume` で戻して起こす"
                "（戻すのは点検が通った後。再開の保険も既定で張る——張らないなら --no-timer）", err=True)
            return EXIT_USER
        stopped = True
    elif code == 4:
        ledger = project / ".claude" / "plans" / f"spec-autopilot-v{version}.json"
        if not ledger.exists():
            say(f"台帳が無い（{ledger}）——先に対話のセッションで `/spec-loop:autopilot {version}` を起動して線を確かめる", err=True)
            return EXIT_USER
        raise Stop(EXIT_UNKNOWN, f"台帳を読めない: {(err or out).strip()}")
    elif code != 0:
        raise Stop(EXIT_UNKNOWN, f"台帳の status が 0・3・5 でない（{code}）: {(err or out).strip()}")

    lock = take_lock(project, version)
    if lock is None:
        holder = (read_record(project, version) or {}).get("pid")
        say(f"同じリポジトリと版のループが動いている（{lock_path(project, version)} を持っている。"
            f"起動口の pid {holder if holder else '不明'}）——2 本目を起こさない（settings も書き換えない）", err=not tick)
        if "--switch" in flags:
            say("  --switch は動いているループを止めない——止めるかは利用者が決める（止めるなら上の pid に SIGTERM を送る——ループにも渡る——"
                f"か、ループの終わりを待ってから `{LAUNCHER_NAME} {version} --account <名前> --switch` を打ち直す）", err=True)
            if timer_installed(project, version):
                say(f"  再開の保険が張ってある——SIGTERM の前に `{LAUNCHER_NAME} {version} --timer-remove` で外す（シグナルで殺したループは"
                    "保険の次の発火が前のアカウントで起こし直し、--switch はまた 7 になる）。外した後の --switch は今回の引数・30 分で張る——"
                    f"前の間隔・--restart-on-cost に戻すなら、--switch の後に `{LAUNCHER_NAME} {version} --timer-install --interval <分> --restart-on-cost …`", err=True)
        return EXIT_OK if tick else EXIT_RUNNING
    if tick:
        refusal = tick_refusal(read_record(project, version), "--restart-on-cost" in flags)
        if refusal:
            say(f"起こさない（--tick）: {refusal}")
            return EXIT_OK

    code, out, err = run([sys.executable, str(CHECK), "lines", version], project)
    if code == 3:
        say(err.strip(), err=True)
        say(f"線がそろっていない——対話のセッションで `/spec-loop:autopilot {version} --lines` を起動して確かめ直す", err=True)
        return EXIT_USER
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"線を確かめられない（{code}）: {(err or out).strip()}")

    code, out, err = run([sys.executable, str(CHECK), "settings", version, "--project", str(project)], project)
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"settings を作れない（{code}）: {(err or out).strip()}")
    settings = project / ".claude" / "plans" / f"spec-autopilot-v{version}-settings.json"
    try:
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(out, encoding="utf-8")
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"settings を書けない: {settings}: {exc}") from exc
    say(f"settings を作り直した: {settings}")

    check = [sys.executable, str(CHECK), "check", version, "--project", str(project), "--flag-settings", str(settings)]
    code, out, err = run(check + (["--managed-settings", managed] if managed else []), project)
    say(out.rstrip())
    if code == 1:
        say("点検に要対処がある——外側のループを起こさない。上の → を済ませてから起動し直す"
            "（正本の層に足すなら .claude/settings.local.json。作った settings は毎回上書きする）", err=True)
        return EXIT_ACTION
    if code != 0:
        raise Stop(EXIT_UNKNOWN, f"点検が判定できない（{code}）: {err.strip()}")

    if "--no-long-token" in flags:
        claude = ["claude"]
        say("長期トークンを使わない（--no-long-token）——対話ログインのトークンは 8 時間で切れる")
    else:
        launcher = find_long_token()
        if launcher is None:
            say(token_missing_message(), err=True)
            return EXIT_TOKEN
        claude = ["bash", str(launcher)] + (["--account", account] if account else [])
        code, out, err = run(claude + ["--check"], project)
        say((out + err).rstrip())
        if code != 0:
            say(f"長期トークンの起動口の --check が {code}——上の理由を直してから起動し直す"
                f"（登録は `{LAUNCHER_NAME}{' --account ' + account if account else ''} --store-token`）", err=True)
            return EXIT_TOKEN

    command = [sys.executable, str(LOOP), version, "--claude", shlex.join(claude), *loop_args, "--", "--settings", str(settings), *extra]
    no_timer = "--no-timer" in flags
    # 道具の無い環境では張ってある保険も読めない——張ってないと読み、下の 5a が --no-timer を名指して止める（#2050 の /code-review 2）
    old = timer_command(project, version) if "--switch" in flags and not no_timer and timer_tool_missing() is None else None
    inherited = "--switch" in flags and old is None and not no_timer and (read_record(project, version) or {}).get("no_timer") is True
    if inherited:
        no_timer = True  # 利用者が選んだ「保険を張らない」を切り替えで覆さない（cruise の #2049 と同じ考え。引数を置いても引き継ぐ点は違う）
    arm = not tick and not no_timer and old is None  # 既定で張る（#2050）。--switch で張ってあれば張り直す（rearm）
    if arm:
        code, refusal = timer_refusal()
        if refusal:
            say(refusal, err=True)
            say("保険を張れない——台帳を戻さず、ループも起こさない。張らずに回すなら --no-timer を付けて打ち直す", err=True)
            return code
    minutes = interval or INTERVAL_DEFAULT
    if "--dry-run" in flags:
        say("起こすコマンド（--dry-run。台帳は書かず、起こさない）:")
        say(shlex.join(command))
        if old is not None:
            say(f"--switch: 張ってある再開の保険を --account {account or '（既定の項目）'} で張り直す（--dry-run——張り直していない）")
        elif arm:
            say(f"再開の保険を {minutes} 分おきで張る（--dry-run——張っていない）")
        elif not tick:
            missing = timer_tool_missing()
            say("再開の保険は張らない" + ("（前のループを --no-timer で起こした）" if inherited else "（--no-timer）")
                + (f"——外すものは無い（{'張れない OS' if missing == 'OS' else missing + ' が PATH に無い'}）" if missing
                   else "——張ってあれば外す（--dry-run——外していない）"))
        return EXIT_OK
    if old is not None:
        remove_timer(project, version, "--switch でアカウントを替える")
    elif not tick and no_timer:
        if timer_tool_missing() is None:  # 張れない OS・道具（launchctl・crontab）の無い環境には外すものも無い——--no-timer で起こす口を塞がない
            try:
                remove_timer(project, version, "--no-timer で起動した")
            except Stop as exc:  # crontab -l が拒まれる・bootout の失敗——張らずに回す口は塞がない（#2050 の /code-review 2）
                say(f"再開の保険を外せなかった（{exc}）——張ってあれば残っている。外すなら `{LAUNCHER_NAME} {version} --timer-remove`", err=True)
        say("再開の保険: 張らない" + ("（前のループを --no-timer で起こした——--switch が引き継ぐ）" if inherited else "（--no-timer）"))
    if stopped:
        code, out, err = run([sys.executable, str(LEDGER), "set", version, "status=running", "reason=", "next="], project)
        if code != 0:
            raise Stop(EXIT_UNKNOWN, f"台帳を running に戻せない（{code}）: {(err or out).strip()}")
        say("台帳を running に戻した（--switch）" if "--switch" in flags else "台帳を running に戻した（--resume）")
    if old is not None:
        rearm(old, version, account, cwd)
    elif arm:
        keep = flags & {"--restart-on-cost", "--no-long-token"}
        code = timer_install(version, account, keep, loop_args, extra, cwd, minutes, managed=managed)
        if code != EXIT_OK:
            raise Stop(code, "再開の保険を張れなかった——ループは起こしていない（台帳が stopped だったなら running に戻してある）。"
                             "直してから打ち直すか、張らずに回すなら --no-timer を付けて打ち直す")
    say(f"外側のループを起こす: {shlex.join(command)}")
    if tick:
        return detach(command, project, version, lock)
    return run_loop(command, project, version, lock, no_timer=no_timer)


def timer_refusal():
    """既定で保険を張る起動（#2050）の前に、張れるか（OS と置いた起動口）を確かめる。(終了コード, 理由)——張れるなら理由は空。
    OS が違えば 4、置いた起動口が無ければ 3。台帳を running に戻す前・ループを起こす前に当てる——張れずに途中で止まる形を減らす
    （launchctl・crontab の失敗はここでは見えない）。"""
    try:
        timer_kind()
    except Stop as exc:
        return exc.code, str(exc)
    tool = timer_tool_missing()
    if tool:
        return EXIT_UNKNOWN, f"{tool} が PATH に無い——この環境では保険（{timer_kind()}）を張れない。張らずに回すなら --no-timer"
    if placed_launcher() is None:
        return EXIT_USER, (f"置いた起動口 {LAUNCHER_NAME} が無い——先に `python3 {Path(__file__).resolve()} --install-launcher` で置く"
                           "（保険のジョブは版を含まない起動口を打つ）")
    return EXIT_OK, ""


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lock_path(project, version):
    return project / ".claude" / "plans" / f"spec-autopilot-v{version}-run.lock"


def record_path(project, version):
    return project / ".claude" / "plans" / f"spec-autopilot-v{version}-run.json"


def take_lock(project, version):
    """ロックのファイルを flock（排他・待たない）で取り、記述子を返す。動いているループが持っていれば None。"""
    path = lock_path(project, version)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"ロックのファイルを開けない: {path}: {exc}") from exc
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except OSError as exc:
        os.close(fd)
        raise Stop(EXIT_UNKNOWN, f"ロックを取れない: {path}: {exc}") from exc
    return fd


def lock_held(project, version):
    """ループが動いているか（ロックを取れないか）。取れたらすぐ放す——--timer-status のため。
    ロックのファイルが無ければ動いていない（作らない——--timer-status は何も書かない）。"""
    if not lock_path(project, version).exists():
        return False
    fd = take_lock(project, version)
    if fd is None:
        return True
    os.close(fd)
    return False


def read_record(project, version):
    """前のループの終わりの記録（無い・読めなければ None）。"""
    try:
        data = json.loads(record_path(project, version).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_record(project, version, data):
    path = record_path(project, version)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"ループの終わりの記録を書けない: {path}: {exc}") from exc


def tick_refusal(record, restart_on_cost):
    """--tick が起こさない理由（起こすなら空）。起こすのは、ループが自分で止まっていないときだけ。"""
    if record is None or "exit" not in record or record["exit"] is None:
        return ""  # 記録が無い・終わりが無い（落ちた）
    code = record["exit"]
    if not isinstance(code, int) or isinstance(code, bool):
        return f"前のループの終わりの記録が読めない（exit={code!r}）"
    if code == INTERRUPTED or code < 0:
        return ""  # 中断・シグナルで殺された
    if code == COST_LIMIT and restart_on_cost:
        return ""
    hint = "（--restart-on-cost で張れば起こし直す）" if code == COST_LIMIT else ""
    return (f"前のループが {code} で止まった（{record.get('ended') or '時刻なし'}）{hint}——ループが自分で止まったので起こし直さない。"
            f"理由を片づけたら手で起こす（{LAUNCHER_NAME} <版> …）")


def run_loop(command, project, version, lock, no_timer=False):
    """ループを子として走らせ、終わるまでロックを持ち、終わりを記録して、その終了コードを返す。
    記録の `no_timer` は、保険を張らずに（--no-timer で）起こしたか——--switch が引き継ぐ（#2050）。"""
    os.chdir(project)
    started = now()
    write_record(project, version, {"pid": os.getpid(), "started": started, "exit": None, "ended": "", "no_timer": no_timer})
    try:
        child = subprocess.Popen(command, cwd=project, pass_fds=(lock,), preexec_fn=os.setpgrp)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        write_record(project, version, {"pid": os.getpid(), "started": started, "exit": EXIT_UNKNOWN, "ended": now(), "no_timer": no_timer})
        raise Stop(EXIT_UNKNOWN, f"外側のループを起こせない: {exc}") from exc

    def forward(signum, _frame):
        try:
            child.send_signal(signum)
        except OSError:
            pass

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signal.getsignal(sig) is not signal.SIG_IGN:
            signal.signal(sig, forward)
    code = child.wait()
    write_record(project, version, {"pid": os.getpid(), "started": started, "exit": code, "ended": now(), "no_timer": no_timer})
    say(f"外側のループが終わった（{code}）")
    if (code == INTERRUPTED or code < 0) and timer_installed(project, version):
        # 保険が既定になったので、Ctrl-C で止めたつもりのループを次の発火が起こし直すことを、止めた時点で言う（#2050 の /code-review 2）
        say(f"再開の保険が張ってある——中断（{code}）は落ちたと見なされ、次の発火で起こし直す。止めておくなら `{LAUNCHER_NAME} {version} --timer-remove`", err=True)
    return code if code >= 0 else 128 - code


def detach(command, project, version, lock):
    """--tick: 端末から切り離して（fork して新しいセッションで）ループを起こし、自分はすぐ返る。"""
    # 返る前に終わりの空の記録を置く（切り離した子が書く前に返っても、次の --tick が終わった記録と読まない）
    write_record(project, version, {"pid": os.getpid(), "started": now(), "exit": None, "ended": "", "no_timer": False})
    sys.stdout.flush()
    sys.stderr.flush()
    pid = os.fork()
    if pid:
        os.close(lock)
        say(f"外側のループを切り離して起こした（起動口の pid {pid}）")
        return EXIT_OK
    code = EXIT_UNKNOWN
    try:
        os.setsid()
        devnull = os.open(os.devnull, os.O_RDONLY)
        os.dup2(devnull, 0)
        code = run_loop(command, project, version, lock)
    except Stop as exc:
        say(f"{LAUNCHER_NAME}: {exc}", err=True)
        code = exc.code
    except BaseException as exc:  # 子のプロセスから main() に戻らない
        say(f"{LAUNCHER_NAME}: 切り離した起動口で予期しない例外: {exc!r}", err=True)
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(code)


def timer_label(project, version):
    key = hashlib.sha256(str(project).encode("utf-8")).hexdigest()[:12]
    return f"{TIMER_LABEL}.{key}.v{version}"


def timer_kind():
    """保険を張る OS のジョブの種類——`launchd`（macOS）か `cron`（Linux）。ほかは Stop(4)。"""
    name = os.environ.get(TIMER_PLATFORM_ENV) or sys.platform
    if name.startswith("darwin"):
        return "launchd"
    if name.startswith("linux"):
        return "cron"
    raise Stop(EXIT_UNKNOWN, f"保険を張れる OS ではない（{name}）——macOS（launchd）と Linux（cron）だけ。張らずに回すなら --no-timer")


def timer_installed(project, version):
    """このリポジトリと版の保険が張ってあるか（道具が無い・読めなければ偽）。案内を出し分けるだけに使う。"""
    if timer_tool_missing() is not None:
        return False
    try:
        return timer_command(project, version) is not None
    except Stop:
        return False


def timer_tool_missing():
    """保険の OS のジョブを扱う道具（launchd なら launchctl、cron なら crontab）が PATH に無ければその名前、在れば None。
    張れない OS も名前（`timer_kind` の Stop を読み替えて "OS"）で返す——--no-timer の外しを道具の無い環境で止めないため（#2050）。"""
    try:
        kind = timer_kind()
    except Stop:
        return "OS"
    tool = "launchctl" if kind == "launchd" else "crontab"
    return tool if shutil.which(tool) is None else None


def plist_path(label):
    return Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"


def launchd_domain():
    return f"gui/{os.getuid()}"


def read_crontab(project):
    """今の crontab の行（無ければ []）。"""
    try:
        code, out, err = run(["crontab", "-l"], project)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"crontab を起こせない: {exc}") from exc
    if code != 0:
        if "no crontab" in err.lower():
            return []
        raise Stop(EXIT_UNKNOWN, f"crontab -l が {code}: {err.strip()}")
    return out.splitlines()


def write_crontab(project, lines):
    try:
        proc = subprocess.run(["crontab", "-"], cwd=project, input="".join(f"{l}\n" for l in lines),
                              capture_output=True, text=True, check=False)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"crontab を起こせない: {exc}") from exc
    if proc.returncode != 0:
        raise Stop(EXIT_UNKNOWN, f"crontab - が {proc.returncode}: {proc.stderr.strip()}")


def is_our_cron_line(line, label):
    return line.rstrip().endswith(f"# {label}")


def launchd_loaded(project, label):
    try:
        code, _out, _err = run(["launchctl", "print", f"{launchd_domain()}/{label}"], project)
    except OSError as exc:
        raise Stop(EXIT_UNKNOWN, f"launchctl を起こせない: {exc}") from exc
    return code == 0


def set_timer_record(project, version, text):
    code, out, err = run([sys.executable, str(LEDGER), "set", version, f"timer={text}"], project)
    if code != 0:
        say(f"台帳の timer に書けなかった（{code}）: {(err or out).strip()}", err=True)
    return code == 0


def dry_or_remove(project, version, reason, dry):
    """--tick が done・stopped を見たとき保険を外す。--dry-run なら外さず台帳も書かずに、外すと言うだけ。"""
    if dry:
        say(f"--dry-run: 保険を外す（{reason}）——外していない・台帳も書いていない")
        return
    remove_timer(project, version, reason, own_job=True)


def removed_text(version, reason):
    """外したときの台帳の timer の文字列——張り直し方を含める。"""
    return (f"外した {now()}（{reason}）・張り直すなら: 起動口を打ち直す（{LAUNCHER_NAME} {version} …。stopped なら --resume——既定で張る）"
            f"か {LAUNCHER_NAME} {version} --timer-install …（正本の中で。張るときの引数を渡し直す）")


def remove_timer(project, version, reason, own_job=False):
    """このリポジトリと版の保険を外す（無ければ何もしない）。外したら台帳の timer に書き、外したかを返す。
    `--tick` が自分のジョブを外すとき（own_job）は、plist を消して台帳に書いてから bootout する（bootout で止められても外れている）。
    そのほかは先に bootout して終了コードを見る——失敗なら外したと書かずに Stop(4)。plist を消せなくても 4。"""
    label = timer_label(project, version)
    kind = timer_kind()
    if kind == "launchd":
        plist = plist_path(label)
        existed = plist.exists()
        loaded = launchd_loaded(project, label)
        if loaded and not own_job:
            code, out, err = run(["launchctl", "bootout", f"{launchd_domain()}/{label}"], project)
            if code != 0:
                raise Stop(EXIT_UNKNOWN, f"launchctl bootout が {code}: {(err or out).strip()}——保険は外れていない（台帳にも書かない）")
        if existed:
            try:
                plist.unlink()
            except OSError as exc:
                raise Stop(EXIT_UNKNOWN, f"plist を消せない: {plist}: {exc}") from exc
        if existed or loaded:
            set_timer_record(project, version, removed_text(version, reason))
            say(f"再開の保険を外した: launchd {label}（{reason}）")
        if loaded and own_job:
            run(["launchctl", "bootout", f"{launchd_domain()}/{label}"], project)
        return existed or loaded
    lines = read_crontab(project)
    kept = [line for line in lines if not is_our_cron_line(line, label)]
    if kept == lines:
        return False
    write_crontab(project, kept)
    set_timer_record(project, version, removed_text(version, reason))
    say(f"再開の保険を外した: cron {label}（{reason}）")
    return True


def placed_launcher():
    """置いた起動口（PATH の spec-loop-autopilot か ~/.local/bin の）。置いた起動口でなければ None。"""
    for candidate in (shutil.which(LAUNCHER_NAME), Path.home() / ".local" / "bin" / LAUNCHER_NAME):
        if candidate and Path(candidate).is_file() and placed_by_us(Path(candidate)):
            return Path(candidate).resolve()
    return None


def timer_command(project, version):
    """張ってある保険のジョブが打つコマンドと間隔（分）。張っていなければ None。形が読めなければ Stop(4)——--switch が張り直す元。"""
    label = timer_label(project, version)
    if timer_kind() == "launchd":
        plist = plist_path(label)
        if not plist.exists():
            return None
        try:
            body = plistlib.loads(plist.read_bytes())
            command, minutes = list(body["ProgramArguments"]), int(body["StartInterval"]) // 60
        except (OSError, ValueError, KeyError, TypeError, AttributeError, plistlib.InvalidFileException) as exc:
            raise Stop(EXIT_UNKNOWN, f"張ってある保険の plist を読めない: {plist}: {exc}——--timer-remove で外してから張り直す") from exc
    else:
        found = [line for line in read_crontab(project) if is_our_cron_line(line, label)]
        if not found:
            return None
        try:
            words = shlex.split(found[0])
            minutes = int(re.fullmatch(r"\*/([0-9]+)", words[0]).group(1))
            command = words[words.index("/bin/bash"):words.index(">>")]
        except (ValueError, AttributeError, IndexError) as exc:
            raise Stop(EXIT_UNKNOWN, f"張ってある保険の crontab の行を読めない（{label}）——--timer-remove で外してから張り直す") from exc
    if len(command) < 4 or command[0] != "/bin/bash" or command[2] != version or "--tick" not in command:
        raise Stop(EXIT_UNKNOWN, f"張ってある保険のコマンドの形が違う（{shlex.join(command)}）——--timer-remove で外してから張り直す")
    return command, minutes


def rearm(old, version, account, cwd):
    """--switch: 外した保険を、--account だけ替えて張り直す（間隔・--restart-on-cost・ループの引数は前のまま）。
    前の保険の --no-long-token は外す——--switch は長期トークンのアカウントに替える操作で、残すと張り直したジョブが --account を使わない。
    張り直せなければ Stop——保険は外れたままで、ループは起こさない（前のアカウントのジョブを残さない）。"""
    command, minutes = old
    args = ["--timer-install" if a == "--tick" else a for a in command[2:]]
    try:
        _mode, _version, _old_account, flags, loop_args, extra, managed, _interval = parse(args)
    except Stop as exc:
        raise Stop(EXIT_UNKNOWN, f"張ってあった保険の引数を読めない（{exc}）——保険は外れたまま。張り直すなら --timer-install を打つ") from exc
    minutes = min(max(minutes, INTERVAL_MIN), INTERVAL_MAX)
    flags = set(flags) - {"--no-long-token"}
    code = timer_install(version, account, flags, loop_args, extra, cwd, minutes, managed=managed)
    if code != EXIT_OK:
        raise Stop(code, "保険を新しいアカウントで張り直せなかった——保険は外れたまま。ループは起こしていない（台帳が stopped だったなら running に戻してある——"
                         "張り直すなら --timer-install を打ち、ループは打ち直す）")


def timer_install(version, account, flags, loop_args, extra, cwd, interval, managed=None):
    check_installed()
    project = main_worktree(cwd)
    kind = timer_kind()
    code, out, err = run([sys.executable, str(LEDGER), "status", version], project)
    if code != 0:
        say((out or err).strip(), err=True)
        say(f"保険を張るのは台帳が running のときだけ——台帳が無ければ対話で `/spec-loop:autopilot {version}`、"
            f"stopped なら `{LAUNCHER_NAME} {version} --resume`（戻した後に既定で張る）", err=True)
        ledger = project / ".claude" / "plans" / f"spec-autopilot-v{version}.json"
        return EXIT_UNKNOWN if code not in (3, 5) and ledger.exists() else EXIT_USER
    launcher = placed_launcher()
    if launcher is None:
        say(f"置いた起動口 {LAUNCHER_NAME} が無い——先に `python3 {Path(__file__).resolve()} --install-launcher` で置く"
            "（ジョブは版を含まない起動口を打つ。プラグインを更新しても張り直さない）", err=True)
        return EXIT_USER
    command = ["/bin/bash", str(launcher), version, "--tick"]
    command += [f for f in ("--restart-on-cost", "--no-long-token") if f in flags]
    command += (["--account", account] if account else []) + (["--managed-settings", managed] if managed else [])
    command += loop_args + (["--", *extra] if extra else [])
    label = timer_label(project, version)
    log = project / ".claude" / "plans" / f"spec-autopilot-v{version}-timer.log"
    remove_timer(project, version, "張り直す")
    if kind == "launchd":
        plist = plist_path(label)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        if os.environ.get("CLAUDE_CONFIG_DIR"):
            env["CLAUDE_CONFIG_DIR"] = os.environ["CLAUDE_CONFIG_DIR"]
        body = {"Label": label, "ProgramArguments": command, "WorkingDirectory": str(project),
                "StartInterval": interval * 60, "RunAtLoad": False, "AbandonProcessGroup": True,
                "StandardOutPath": str(log), "StandardErrorPath": str(log), "EnvironmentVariables": env}
        try:
            plist.parent.mkdir(parents=True, exist_ok=True)
            plist.write_bytes(plistlib.dumps(body))
        except OSError as exc:
            raise Stop(EXIT_UNKNOWN, f"plist を置けない: {plist}: {exc}") from exc
        try:
            code, out, err = run(["launchctl", "bootstrap", launchd_domain(), str(plist)], project)
        except OSError as exc:
            plist.unlink(missing_ok=True)
            raise Stop(EXIT_UNKNOWN, f"launchctl を起こせない: {exc}") from exc
        if code != 0:
            plist.unlink(missing_ok=True)
            raise Stop(EXIT_UNKNOWN, f"launchctl bootstrap が {code}: {(err or out).strip()}（plist は消した）")
        where = f"launchd {label}（{plist}）"
    else:
        line = (f"*/{interval} * * * * cd {shlex.quote(str(project))} && PATH={shlex.quote(os.environ.get('PATH', '/usr/bin:/bin'))} "
                f"{shlex.join(command)} >> {shlex.quote(str(log))} 2>&1 # {label}")
        write_crontab(project, read_crontab(project) + [line])
        where = f"cron {label}"
    removal = f"{LAUNCHER_NAME} {version} --timer-remove（正本の中で）"
    set_timer_record(project, version, f"張った {now()}・{where}・{interval} 分おき"
                     + ("・費用の上限（11）でも起こし直す" if "--restart-on-cost" in flags else "") + f"・外し方: {removal}")
    say(f"再開の保険を張った: {where}・{interval} 分おき")
    say(f"  打つもの: {shlex.join(command)}（cwd: {project}・出力: {log}）")
    say(f"  外し方: {removal}・状態: {LAUNCHER_NAME} {version} --timer-status")
    say("  起こすのは台帳が running で、ループが動いておらず、前のループが自分で止まっていない（終わりが無い・中断・シグナル）ときだけ"
        + ("（費用の上限でも起こす）" if "--restart-on-cost" in flags else "") + "。done・stopped を見たら外す")
    return EXIT_OK


def timer_remove(version, cwd):
    check_installed()
    project = main_worktree(cwd)
    if not remove_timer(project, version, "利用者が --timer-remove"):
        say(f"再開の保険は張っていない（{timer_kind()} {timer_label(project, version)}）")
    return EXIT_OK


def timer_status(version, cwd):
    check_installed()
    project = main_worktree(cwd)
    label = timer_label(project, version)
    kind = timer_kind()
    if kind == "launchd":
        plist = plist_path(label)
        loaded = launchd_loaded(project, label)
        installed = plist.exists() or loaded
        try:
            restart_on_cost = "--restart-on-cost" in plistlib.loads(plist.read_bytes()).get("ProgramArguments", [])
        except (OSError, ValueError, plistlib.InvalidFileException, AttributeError):
            restart_on_cost = False
        say(f"保険: launchd {label}——plist {'在る' if plist.exists() else '無い'}・launchctl {'読み込み済み' if loaded else '読み込まれていない'}")
    else:
        found = [line for line in read_crontab(project) if is_our_cron_line(line, label)]
        installed = bool(found)
        restart_on_cost = bool(found) and " --restart-on-cost " in f" {found[0]} "
        say(f"保険: cron {label}——" + (found[0] if found else "crontab に無い"))
    code, out, err = run([sys.executable, str(LEDGER), "show", version], project)
    record_line = next((line for line in out.splitlines() if line.startswith("再開の保険:")), "")
    say(record_line or f"台帳: {(err or out).strip() or '読めない'}")
    code, out, err = run([sys.executable, str(LEDGER), "status", version], project)
    say(f"台帳の状態: {(out or err).strip()}")
    running = lock_held(project, version)
    say(f"ループ: {'動いている（ロックを持っている）' if running else '動いていない'}")
    record = read_record(project, version)
    say(f"前のループ: {json.dumps(record, ensure_ascii=False) if record else '記録なし'}")
    if not installed:
        nxt = "張っていない"
    elif code in (3, 5):
        nxt = "保険を外す（台帳が stopped・done）"
    elif code != 0:
        nxt = "台帳を読めないので何もしない"
    elif running:
        nxt = "何もしない（ループが動いている）"
    else:
        refusal = tick_refusal(record, restart_on_cost)
        nxt = f"起こさない——{refusal}" if refusal else "外側のループを起こす（点検と長期トークンの --check が通れば）"
    say(f"次の --tick: {nxt}")
    return EXIT_OK if installed else EXIT_USER


def token_mode(mode, account, cwd):
    launcher = find_long_token()
    if launcher is None:
        say(token_missing_message(), err=True)
        return EXIT_TOKEN
    argv = ["bash", str(launcher)] + (["--account", account] if account else []) + [mode]
    os.execvp("bash", argv)
    return EXIT_UNKNOWN  # 届かない


def placed_by_us(target):
    try:
        return LAUNCHER_MARK in target.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def install(place):
    directory = Path(place) if place else Path.home() / ".local" / "bin"
    target = directory / LAUNCHER_NAME
    if target.is_symlink() or (target.exists() and (not target.is_file() or not placed_by_us(target))):
        say(f"{target} がシンボリックリンク・ディレクトリか、読めないか、この起動口が置いたファイルではない——上書きしない（置く場所を変えるか、消してから）", err=True)
        return EXIT_USAGE
    try:
        directory.mkdir(parents=True, exist_ok=True)
        target.write_text(LAUNCHER_BODY.format(mark=LAUNCHER_MARK, name=LAUNCHER_NAME, key=INSTALLED_KEY), encoding="utf-8")
        target.chmod(0o755)
    except OSError as exc:
        say(f"置けない: {target}: {exc}", err=True)
        return EXIT_USAGE
    say(f"置いた: {target}")
    if str(directory.resolve()) not in [str(Path(p).resolve()) for p in os.environ.get("PATH", "").split(os.pathsep) if p]:
        say(f"  {directory} は PATH に無い——.zshrc などで PATH に足すか、{target} を絶対パスで呼ぶ")
    say(f"  使い方: {LAUNCHER_NAME} <版> [--account <名前>]（正本リポジトリの中で。トークンの登録は {LAUNCHER_NAME} [--account <名前>] --store-token）")
    return EXIT_OK


def main(argv=None, cwd=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        mode, version, account, flags, loop_args, extra, place, interval = parse(argv)
        if mode == "install":
            return install(place)
        if mode in TOKEN_MODES:
            return token_mode(mode, account, cwd)
        if "--timer-install" in flags and "--resume" not in flags:
            return timer_install(version, account, flags, loop_args, extra, cwd or os.getcwd(),
                                 interval or INTERVAL_DEFAULT, managed=place)
        if "--timer-remove" in flags:
            return timer_remove(version, cwd or os.getcwd())
        if "--timer-status" in flags:
            return timer_status(version, cwd or os.getcwd())
        return start(version, account, flags, loop_args, extra, cwd or os.getcwd(), managed=place, interval=interval)
    except Stop as exc:
        say(f"{LAUNCHER_NAME}: {exc}", err=True)
        return exc.code


if __name__ == "__main__":
    raise SystemExit(main())
