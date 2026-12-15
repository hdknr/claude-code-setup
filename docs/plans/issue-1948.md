# Issue #1948: spec-loop autopilot: dev-loop:cruise の再開タイマーに当たる保険が無く、外側のループが落ちる・待たずに止まると無人のあいだ戻らない

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**spec-loop を minor で上げる**（起動口に再開の保険の張る・外す・状態と、ループを 1 本に保つロックを足す——能力の追加。既存の引数・終了コードの意味は変えない）。
  marketplace・plugin.json・spec-loop の全 `SKILL.md` の 2 行。始めは 0.173.0 → 0.174.0。マージ直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から上げ直す。

## Issue の 6 項目の扱い

1. **起動時の確認で「再開の保険を張るか」を 1 度だけ訊き、張れる範囲の限界を同じ画面に出す**——autopilot の `SKILL.md` の「2. 起動時の確認」に項を足す。
   **張るのは利用者が端末で打つ**（`spec-loop-autopilot <版> --timer-install`）——「5. 外側のループを長期トークンで起こす」と同じく、起動口・キーチェーン・OS のジョブは利用者のもの。スキルは打たない。
2. **保険は OS の側に置く**——macOS は launchd の LaunchAgent（`StartInterval`）、Linux は crontab の 1 行。中身は「起動口を `--tick` で呼ぶ」で、`--tick` は台帳が `running`・このリポジトリと版のループが動いていない・前のループが自分の判断で止まっていないときだけ、同じ引数で外側のループを起こす（端末から切り離して起こし、自分はすぐ終わる）。
3. **ループを 1 本に保つ**——起動口が台帳の隣のロックのファイル（`spec-autopilot-v<版>-run.lock`）を `flock` で持ったまま、外側のループを子として走らせて終わりを待つ（今までの exec をやめる）。動いていれば 2 本目を起こさない（手で打てば 7、`--tick` なら何もせず 0）。
   **settings を作り直す前に**ロックを取る——動いているループの `claude -p` が読む settings を、2 本目の起動が書き換えない。
4. **止まったときは起こさない**——`--tick` は台帳が `stopped`・`done` なら起こさない。前のループの終わり（起動口が台帳の隣の `spec-autopilot-v<版>-run.json` に残す）が終了コードで、
   起こし直すのは「ループが自分で止まっていない」とき——記録に終わりが無い（落ちた・起動口ごと殺された）・130（中断。セッションを閉じた・SIGHUP）・負（シグナルで殺された）——だけ。
   **11（費用の上限）は `--restart-on-cost` を付けて張ったときだけ起こし直す**（Issue の「線か起動口の引数で利用者が決める」の引数の側）。10・12 と、ほかの止まり方（6・7・8・9・4・0・3）では起こさない（下の「仕様の穴」）。
5. **張ったものを台帳に残し、`done`・`stopped` になったら外す**——台帳に任意の欄 `timer`（文字列）を足し、張ったら「張った時刻・ジョブの種類と名前・間隔・外し方」、外したら「外した時刻と理由」を書く。
   `--tick` は台帳が `done`・`stopped` なら保険を外す（`stopped` からの `--resume` の後は張り直す——張り直し方は台帳の記録と出力が言う）。
6. **#1944 の起動口に張る・外す・状態を見るの 3 つを足す**——`<版> --timer-install [--interval <分>] [--restart-on-cost] [--account <名前>] [--no-long-token] [ループの引数 …] [-- claude の引数 …]`・`<版> --timer-remove`・`<版> --timer-status`。

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた）

- **穴 1: 10・11 のほかに、どの止まり方で `--tick` が起こし直すか。** Issue は 10（起こさない）と 11（利用者が決める）だけを名指し、12 と 6・7・8・9・4 を決めていない（観測の 2 は 10・11・12 を「起こす者がいない」と並べる）。
  - 選択肢: (a) ループが自分で止まったときは全部起こさない——起こすのは落ちた・中断（130）・シグナルで殺されたときだけ（11 は引数で） ／ (b) 12 も 11 と同じ引数で起こし直す ／ (c) 6〜9・12 も起こし直す
  - **決めた値: (a)**。理由: 6〜9 は空回り・起動の上限・`claude` の失敗の歯止めで、起こし直すと歯止めを外す（7 の起動の上限は起こし直すたびに 0 から数える）。12 は費用を取れない起動があり、起こし直すと費用の合計が 0 から数えられて上限を守れない。4 は判定できない。
  - 確認の Issue: #1975

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-start.py` — ロック・ループの終わりの記録・子として走らせる・`--tick`・`--timer-install`・`--timer-remove`・`--timer-status`・docstring（使い方・1 回の起動・保険・終了コード・守る・守らない）
- `plugins/spec-loop/scripts/autopilot-ledger.py` — 任意の欄 `timer`（`set` に渡せる鍵・`show`・形の検査・docstring）
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 起動時の確認の保険の問い・5 の起動口の手順・守らないもの・版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/spec-loop-autopilot.md` — 外側のループで回すの節に保険の 1 段落（公開ページ）
- `CLAUDE.md` — `autopilot-start.py` の行（保険とロック）
- `scripts/test-autopilot-start.py` — ロック・記録・`--tick`・保険の 3 つの試料・変異
- `scripts/test-autopilot-ledger.py` — `timer` の欄の試料（`progress` に出ない・無い台帳も読める）・変異の検索文字列
- `docs/plans/issue-1948.md` — この計画

触らない:

- `plugins/spec-loop/scripts/autopilot-loop.py`——ロックと終わりの記録は起動口が持つ（ループを直に起こした形は 1 本に保たない——守らない）。写しの突き合わせ（cruise の `outer-loop.py`）を崩さない
- `plugins/spec-loop/scripts/autopilot-check.py`——settings と点検は今のまま
- dev-loop の cruise（`CronCreate` のタイマー・`usage-limit.md`）——別のプラグイン

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「再開の保険」を述べる箇所は `autopilot-start.py` の docstring・SKILL.md の起動時の確認と 5・公開ページ・CLAUDE.md の 4 つ（台帳の `timer` は `autopilot-ledger.py` の docstring と SKILL.md）。「ループを 1 本に保つ」は docstring・公開ページの 2 つ。
分けない理由: 6 項目とも同じ起動口の振る舞いで、保険（2・4・5・6）はロックと終わりの記録（3）に乗る——分けると同じ docstring と同じ試料を 2 回直す。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——(a) 利用者が端末で起動口を打つ（`<版>`・`--resume`・`--dry-run`・`--timer-install`・`--timer-remove`・`--timer-status`）、(b) OS のジョブが `<版> --tick` を打つ、
(c) 起動口を通さずに `autopilot-loop.py` を直に起こす、(d) 起動時の確認（スキル）が保険を訊く、(e) 台帳の `set`・`show`・`status`・`progress`（外側のループ・スキル・利用者）。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 同じリポジトリと版で、起動口が起こすループは 1 本まで——動いていれば（ロックが取れなければ）2 本目を起こさず、settings も書き換えない。手で打てば 7、`--tick` なら 0 | (a)(b) | テスト（ロックを持つ別のプロセスを置いた試料で、ループの偽物が呼ばれず settings が変わらない） |
| 2 | 起動口はループを子として走らせ、終わるまでロックを持ち、終わり（終了コード・時刻）を `spec-autopilot-v<版>-run.json` に残し、ループの終了コードで終わる。起こした時点で記録の終わりを空にする（落ちたら終わりの無い記録が残る） | (a)(b) | テスト（偽のループの終了コードが記録と起動口の終了コードに出る・偽のループの中から記録を読むと終わりが空・ロックが取られている） |
| 3 | `--tick` は台帳が `running` で、ロックが取れ、前のループの終わりが「無い・130・負（・`--restart-on-cost` なら 11）」のときだけ起こす。`stopped`・`done`・それ以外の終わり（10・12・6〜9・0・3・4、`--restart-on-cost` が無い 11）では起こさない | (b) | テスト（終わりの値ごとの試料） |
| 4 | `--tick` は台帳が `done`・`stopped` なら保険を外し、台帳の `timer` に外したことを書く | (b)(e) | テスト（偽の `launchctl`・`crontab`） |
| 5 | `--tick` は起こすとき端末から切り離し（新しいセッション）、自分はすぐ終わる——OS のジョブがループの終わりまで残らない | (b) | テスト（`--tick` が偽のループの終わりを待たずに 0 で返り、偽のループの記録の sid が起動口と違う） |
| 6 | `--timer-install` は台帳が `running` で置いた起動口があるときだけ張る——macOS は LaunchAgent の plist（`StartInterval`・`WorkingDirectory`・起動口の `--tick` と同じ引数・ログ・`PATH`）を置いて `launchctl bootstrap`、Linux は crontab に印つきの 1 行。張り直しは前のものを置き換える（2 本にしない）。台帳の `timer` に張った時刻・種類と名前・間隔・外し方を書く | (a)(e) | テスト（偽の `launchctl`・`crontab` と一時の `HOME`） |
| 7 | `--timer-remove` はこのリポジトリと版の保険だけを外す（ほかの crontab の行・ほかの版の plist を残す）。台帳の `timer` に外したことを書く | (a)(e) | テスト |
| 8 | `--timer-status` は張ったか・台帳の記録・ループが動いているか・前のループの終わり・次の `--tick` がすることを出し、何も書かない | (a) | テスト（前後で台帳・plist・crontab が変わらない） |
| 9 | 台帳の `timer` は任意の欄で、`set` で書け、`show` に出て、`progress` に出ない。`timer` の無い台帳も今までどおり読める | (e) | テスト（ledger） |
| 10 | 今までの起動口の振る舞い（点検の要対処で起こさない・`--resume`・`--dry-run`・置いた起動口・渡せない引数）が後退しない | (a) | 既存のテスト |
| 11 | 本体の「守る」の行と変異が 1 対 1 で、足した行の変異が殺せる | — | テスト |
| 12 | 文面（docstring・SKILL.md・公開ページ・CLAUDE.md）が実装と同じことを言う——とくにスキルの起動時の確認が保険を 1 度だけ訊き、限界（OS のジョブが動く条件・起こし直さない止まり方・起こし直すと費用の合計が 0 から・スリープ・確かめていないこと）を同じ画面に出し、打つのは利用者だと書く | (d) | 読み比べ |
| 13 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）:
- **本物の launchd・cron が plist・crontab の行を読んで、間隔ごとに `--tick` を起こすこと**（ログイン中だけか・スリープ明けに追いつくか・`launchctl bootstrap` の引数の形・自分のジョブを `bootout` したときの止まり方）——実機のジョブを張らない（利用者の環境を変える）。テストは偽の `launchctl`・`crontab` で、渡す引数と置くファイルだけを見る。
- **OS のジョブの環境で、長期トークンの起動口がキーチェーンを読めること**——同上。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で触らない。図・書き出しは触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——終わりの値は有限の表で全部を試料にする）

差分テスト: なし（受入基準に「振る舞いを変えない」が無い——10 の後退しないことは既存のテストで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| ロックをループ（`autopilot-loop.py`）に持たせる | 採らなかった | Issue の 3 は起動口の項。ループは cruise の `outer-loop.py` の写しを持ち、終了コードの表と変異の数がテストで縛られている。起動口がループを子として走らせれば、ロックと終わりの記録をループを変えずに持てる。直に起こしたループは 1 本に保たない（守らない） |
| セッションの中のタイマー（`CronCreate`）を使う | 採らなかった | Issue の 2——外側のループはセッションの外で動く |
| スキルが `--timer-install` を打つ | 採らなかった | 起動口・キーチェーン・OS のジョブは利用者のもの（SKILL.md の 5 と同じ）。スキルは訊いて、打つコマンドを示す |
| `stopped` で保険を外さず、通知に外し方を書く | 採らなかった（外す） | Issue の 5 は「外す（か、外し方を通知に書く）」。外せば `stopped` のまま 30 分ごとに空振りしない。`--resume` の後は張り直す（台帳の記録と出力が言う） |
| 張る間隔 | 既定 30 分・5〜59 分 | cruise の再開タイマーと同じ既定。cron の `*/N` の 1 行で書ける範囲 |

## 関門の採否

### 1 パス目（Verifier: 反証 4 件／/code-review: 指摘 9 件。どちらも 5003d809 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 1-1 | `Popen(process_group=0)` は Python 3.11 から。README の前提は 3.10 以上で、3.10 では TypeError（`except OSError` に当たらない）——ループが起きず、記録は終わりの無いまま残って `--tick` が毎回同じ失敗を繰り返す | 示せる（関門が python3.10 で走らせ、`<版>` は TypeError の 1・`--tick` は記録が exit null） | 2・10（前の exec は 3.10 で起きた——この周の後退） | 直す（`preexec_fn=os.setpgrp` にし、起こせない失敗を広く受けて記録に 4 を書く） |
| /code-review 1-2・Verifier 1 反証 2 | cron の行は張ったときの `CLAUDE_CONFIG_DIR` を渡さない（plist は渡す）。既定でない設定のディレクトリの利用者では `--tick` が毎回止まる | 示せる（cron の行に `PATH=` しか無い。置いた起動口は `${CLAUDE_CONFIG_DIR:-$HOME/.claude}` を探す） | 無し（docstring は Linux の行を `PATH=` だけと書き、受入基準 6 の文面どおり） | 残課題 |
| /code-review 1-3 | テストの環境の `PATH` が利用者のまま——利用者が案内どおり `~/.local/bin` に起動口を置くと、`shutil.which` が本物を拾ってテストが赤くなる | 示せる（この機械の `PATH` に `~/.local/bin` が在る。置けば「置いた起動口が無い」の試料が 3 でなくなる） | 11（テストが利用者の環境で赤） | 直す（テストの `PATH` から `spec-loop-autopilot` を持つディレクトリを外す） |
| /code-review 1-4 | SKILL.md の「外したことと張り直し方は台帳の `timer` と `--timer-status` が言う」が実装と合わない——外したときの記録に張り直し方が無く、`--resume` も言わない | 示せる（`remove_timer` の記録の文字列・`--resume` の出力） | 12 | 直す（外した記録に張り直すコマンドを入れ、`--resume` で台帳の `timer` が「外した」なら張り直し方を出す。文面を合わせる） |
| /code-review 1-5 | 張り直しの `bootout` の直後の `bootstrap` が非同期で失敗しうる | 示せない（本物の launchctl で確かめていない） | 無し | 残課題 |
| /code-review 1-6・Verifier 1 反証 3 | cron の `*/N` は 60 を割り切らない N で間隔が縮む・行の中の素の `%` を逃がさない | 示せない（本物の cron を走らせていない） | 無し | 残課題 |
| /code-review 1-7 | `--timer-install` の `set timer=…` が動いているループの書き込みと重なると、ほかの欄を巻き戻しうる | 示せない（競合） | 無し | 残課題 |
| /code-review 1-8 | `remove_timer` が `plist.unlink()` の OSError を受けず、`launchctl bootout` の失敗を捨てて「外した」と言う | 示せる（偽の launchctl の bootout を失敗させると「外した」と台帳に書く） | 7（外していないのに外したと書く） | 直す（`--tick` が自分のジョブを外すときのほかは先に bootout して終了コードを見る。失敗なら外したと書かずに 4。unlink の失敗も 4） |
| /code-review 1-9 | Popen と中継の間に届いたシグナルでループが取り残される。docstring の「1 度だけ渡す」が実装（受けるたびに渡す）と合わない | 競合は示せない。文面は示せる | 12（文面） | 文面は直す（「受けるたびに子に渡す」）。競合は残課題 |
| Verifier 1 反証 1 | 利用者が意図して Ctrl-C で止めたループも、保険が次の発火で起こし直す——文面の限界に無い | 示せる（関門が SIGINT を送り、記録に 130 が残った） | 12 | 直す（SKILL.md・公開ページ・docstring の「守らない」に「止めるなら先に `--timer-remove`」） |
| Verifier 1 反証 4 | 「守る」の行と変異が数で 1 対 1 でも、行の前半（空の記録・running のときだけ張る）に専用の変異が無い | 示せない（当てていない） | 無し | 残課題 |

### 2 パス目（Verifier: 反証 3 件／/code-review: 指摘 9 件。どちらも 90c50694 に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| /code-review 2-1・Verifier 2 反証 1 | 変異「--tick が stopped で外さない」の当て先が 1-8 の直しの後の本体に無い | 示せる（check-all の 2 回目で FAIL。当て先を直せば殺せる——Verifier が確かめた） | 11 | 直す（当て先を `own_job=True` を含む形に） |
| /code-review 2-2 | `--tick --dry-run` が台帳の done・stopped で本物の保険を外し、台帳に書く | 示せる（`--dry-run` の確認より前に `remove_timer` が走る） | 10（`--dry-run` は台帳を書かない） | 直す（`--dry-run` なら外さずに「外す」と出すだけ。試料と表明を足す） |
| /code-review 2-3 | 計画ファイルに件数の行が無く check-plan-counts.py が赤 | 示せる（check-all の 2 回目で FAIL） | 無し（周の記録） | 直す（件数の行を書く——関門の対象外の記録の直し） |
| /code-review 2-4 | `launchctl print` の失敗を「読み込まれていない」と読み、bootout を飛ばして外したと書く | 示せない（本物の launchctl で print が失敗する形を確かめていない） | 無し | 残課題 |
| /code-review 2-5 | 手で打ったループが端末のバックグラウンドのグループで走る（Ctrl-Z・`stty tostop`） | 示せない（本物の端末で確かめていない） | 無し | 残課題 |
| /code-review 2-6 | docstring の「例外の種類に依らず 4 を書く」が実装（4 種類の例外）と合わない | 示せる（文面と実装） | 12 | 直す（文面を受ける例外に合わせる） |
| /code-review 2-7 | `--timer-status` の排他のロックの試しが、同時の起動を 7 にしうる | 示せない（競合） | 無し | 残課題 |
| /code-review 2-8 | テストの `PATH` から起動口を持つディレクトリを丸ごと外すと、同じ場所の python3・git も外れうる | 示せない（確かめていない） | 無し | 残課題 |
| /code-review 2-9 | 公開ページの「ループは 1 本まで」が、直に起こしたループを含むと読める | 示せる（同じページが直に起こす形を案内する） | 12 | 直す（「起動口から起こしたループは」に絞る） |
| Verifier 2 反証 2 | 1-1 の直しの「起こせなければ記録に 4」を当てる試料・変異が無い（例外を OSError に戻す変異が生き残る） | 示せる（変異が生き残った） | 無し（受入基準 11 は「守る」の行の変異。この主張は「守る」の行でない） | 残課題 |
| Verifier 2 反証 3 | `--tick` が自分のジョブを外すときの順序（own_job）を当てる試料が無い（外す変異が生き残る） | 示せる（変異が生き残った）。実機の bootout の振る舞いは示せない | 無し | 残課題 |

### 狭いパス（2 パス目の指摘対応 90c50694..3c4c1a95 に Verifier を 1 回。反証 2 件。指摘は直さず残課題）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 狭いパス 反証 A | done の台帳での `--tick --dry-run` が保険を外さないことを当てる試料が無い（変異 M2: done 側の呼び出しだけ `dry` を False にする、が生き残る） | 示せる（変異が生き残った。stopped 側の対称の変異 M3 は殺せる） | 無し（受入基準 11 は「守る」の行と変異の 1 対 1。足した節は既存の行への追記で、専用の行ではない） | 残課題 |
| 狭いパス 反証 B | `--tick` なしの `--dry-run` が done の台帳で保険を外さないことを当てる試料が無い（変異 M10 が生き残る） | 示せる（変異が生き残った） | 無し | 残課題 |

直した行（2-1・2-2・2-3・2-6・2-9）の実装そのものの誤りは見つからなかった。変異 10 件のうち殺せたのは 8 件。

## 未解決の判断

（無し）

## 経験の還元

- この周の起票: 1 件（仕様の穴 1 の確認の Issue——不在の線 `仕様の穴 = 推奨で決めて起票`）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1948-autopilot-resume-timer`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1948`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `31ba766b6542abd72930e1b70d0f20900ca832d6`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 1 パス目の指摘対応の起点（先に当てた関門に渡した時点の HEAD）: 5003d8093fc91676edd0ec8122d96ae0e23b3094
- Verifier 1（dev-loop:dev-loop-verifier・sonnet）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1948-verifier-1-20261214T153717Z.md
- /code-review 1（high）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1948-code-review-1-20261214T153717Z.md
- check-all.py の 1 回目（run-serial 越し・5003d809）: 出力 /private/tmp/claude-503/s/195511273293/scratchpad/checkall-1948-1.txt
- 交絡を潰した手順: 実験なし（本物の launchd・cron・claude を起こさない。判定は偽の launchctl・crontab・ループの試料で、各試料に陽性対照——ロックを放せば起こせる・--restart-on-cost で 11 が進む・ほかの版の印の行が残る——を並べる）
- Verifier 1: 反証 4 件（回収済み）・/code-review 1: 指摘 9 件（回収済み）。check-all.py の 1 回目は指摘対応で木を変えるので途中で止めた（結果は使わない）
- 1 パス目の指摘対応のコミット: 90c50694（2 パス目はここに当てる）。陽性対照: python3.10 で 5003d809 の起動口は `TypeError: … 'process_group'` の 1、90c50694 は子として起こして 9 を記録
- 割り目（2 パス目の前）: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2）と /code-review 2 の両方
- Verifier 2（sonnet）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1948-verifier-2-20261214T160105Z.md
  - 欠票: 体が 401（OAuth の期限切れ）で止まり報告が届かなかった（coordinator の知らせ）。新しいパスで起こし直した: /private/tmp/claude-503/s/195511273293/scratchpad/gate-1948-verifier-2-20261215T000636Z.md
- /code-review 2（high）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1948-code-review-2-20261214T160105Z.md
- check-all.py の 2 回目（run-serial 越し・90c50694）: 出力 /private/tmp/claude-503/s/195511273293/scratchpad/checkall-1948-2.txt——exit 1。落ちたのは check-plan-counts.py（件数の行が無い）と test-autopilot-start.py（変異「--tick が stopped で外さない」の当て先が無い——/code-review 2-1 と同じ）。ほかの 27 件の変異は殺せた
- /code-review 2: 指摘 9 件（回収済み）
- Verifier 2（起こし直し）: 反証 3 件（回収済み）
- 狭いパスの起点（2 パス目の指摘対応を始める直前の HEAD）: 90c50694cecc85d2775506b20ec403b9de89c9a9
- 狭いパスの終点（2 パス目の指摘対応の最後のコミット）: 3c4c1a95cb08a1e60416badbec387a890680d9c4
- 狭いパス（sonnet）: 報告 /private/tmp/claude-503/s/195511273293/scratchpad/gate-1948-narrow-1-20261215T002626Z.md——反証 2 件（回収済み）。直さず残課題（採否の表「狭いパス」）。先の名前 …T001607Z.md は体が起きておらずファイルが無い。新しいパスで起こした
- check-all.py の 3 回目（3c4c1a95）: 途中で止まった（結果は使わない）。4 回目（run-serial 越し・f811ce11。木は 3c4c1a95 と計画ファイルだけ違う）: 出力 /private/tmp/claude-503/s/195511273293/scratchpad/checkall-1948-4.txt——exit 0（FAIL 0・28 本 OK・残りは CACHED）

## 関門の記録

```dev-loop-gates
周の base: 31ba766b6542abd72930e1b70d0f20900ca832d6
関門: Verifier 1 5003d8093fc91676edd0ec8122d96ae0e23b3094 反証=4
関門: /code-review 1 5003d8093fc91676edd0ec8122d96ae0e23b3094 指摘=9
関門: Verifier 2 90c50694cecc85d2775506b20ec403b9de89c9a9 反証=3
関門: /code-review 2 90c50694cecc85d2775506b20ec403b9de89c9a9 指摘=9
関門: 狭いパス 90c50694cecc85d2775506b20ec403b9de89c9a9 3c4c1a95cb08a1e60416badbec387a890680d9c4 反証=2
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 未証明
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
受入基準: 10 満たす
受入基準: 11 満たす
受入基準: 12 満たす
受入基準: 13 満たす
マージの反映: ドキュメントとプラグインの配布
```
