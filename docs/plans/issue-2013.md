# Issue #2013: cruise の起動口: 起動のときに確かめた後、周を端末から切り離した外側のループで回す（OS のジョブの保険・--status・--interactive。#2004 の前半）

- cruise の周（親 #2018）。**不在の周**——出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。台帳の確かめた線（出所: 利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ
  - 周の途中の課題 = 台帳に足して直す
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
  - 使った線の出所: cruise の確かめた線（台帳 `issue-2018`）。この周はマージしない（親の依頼——PR と PR 側の CI まで）。
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: **major dev-loop**（2.37.0 → 3.0.0）。置いた起動口 `dev-loop-cruise <親>` の既定の振る舞いが「対話のセッションの cruise」から「確かめた後に切り離した外側のループ」に変わる——
  CLAUDE.md の表の「既存の使い方が壊れる変更」に当たる（前の形は `--interactive` で残す）。3 種類: `marketplace.json`・`plugin.json`・dev-loop の全 `SKILL.md`（`dev-loop`・`cruise`・`readiness`）の 2 行。
  並行する周（#1998・#2012。どちらも spec-loop）とは版のファイルが重ならない。main が先に dev-loop を上げていたら、マージの直前に main の先端の版から major を 1 つ上げ直す（親がする）。

## Issue の項目の扱い

### 起動口の形（置いた起動口 `dev-loop-cruise` の形 4）

| 打つもの | すること |
| --- | --- |
| `dev-loop-cruise [--account <名前>] <親> [--absent] [ループの引数 …] [-- <claude の引数> …]` | **既定**。台帳が無ければ対話の `claude "/dev-loop:cruise <親> --absent --launch"` を起こして起動時の問いを確かめ（`--launch` はスキルが「確かめて台帳を作ったら周を始めずに止まる」印）、終わった後に台帳が在って進められる（`ledger.py status` が 0）なら、再開の保険（launchd のジョブ）を張り、外側のループ（`outer-loop.py <親> --absent`）を端末から切り離して起こし、起動口は返る。`--absent` は既定の別名 |
| `dev-loop-cruise <親> --interactive` | 今の形——長期トークンで対話の `claude "/dev-loop:cruise <親>"` を起こす（exec） |
| `dev-loop-cruise <親> --status` | 台帳の状態と進み・ループが動いているか（ロック・記録の pid）・前のループの終わり・保険の状態（`--account` を含む）を出す。キーチェーンに触れない |
| `dev-loop-cruise <親> --timer-remove` | 保険を外す |
| `dev-loop-cruise <親> --tick` | 保険（OS のジョブ）が打つ形——台帳が済んだ（5）・人待ち（3）なら保険を外し、ループが動いていれば何もせず、前のループが自分で止まっていなければ（記録なし・終わりなし・中断 130・シグナル・利用上限で待たずに止まった 10）切り離して起こし直す |
| `dev-loop-cruise [--account <名前>] --switch <親> [--absent]` | アカウントを替えて、**切り離したループで**起こし直す（同じ親のループがロックを持っていれば名指して 7）。保険を新しいアカウントで張り直す |
| `dev-loop-cruise [--account <名前>] --switch <親> --interactive` | 今の `--switch` の形（対話の `claude "/dev-loop:cruise <親>"`） |

- 判定・ロック・保険・切り離しは新しい `cruise/scripts/cruise-start.py`（Python）が持つ。本体 `launch-with-long-token.sh` はモード `--cruise` でそれに渡すだけ（キーチェーンは読まない——トークンは起こす `claude` ごとに本体の既定の起動が読む）。
- ロック: 台帳の隣の `cruise-issue-<親>-run.lock`（flock）。ループの終わりの記録: `cruise-issue-<親>-run.record`。ループの出力: `cruise-issue-<親>-run.log`。
  **名前を `.json` で終えない**——`merge-pr.py` は `.claude/plans/cruise-*.json` を全部台帳として読む（`.json` で終えるとマージが「台帳を読めない」で止まる）。
- **台帳の `timer` に書かない**——`timer` は「セッションの中のタイマー（`CronCreate`）への利用者の答え」で、`張った` と書くと、`claude -p` の親が §3 の 4 の張り直しの規定で `CronCreate` しうる。保険の在処は OS（`launchctl print`・plist）で見る。

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた。確認の Issue は親が立てる——子は立てない）

- **穴 1: 今の対話の形を残すオプションの名前。** 選択肢: (a) `--interactive` ／ (b) `--session` ／ (c) `--attach`。**決めた値: (a)**。理由: Issue の仮の名前で、#2004 も同じ語。「対話のセッションで回す」をそのまま言う。
- **穴 2: 起動時の確かめをどこでするか。** 選択肢: (a) 起動口が対話の `claude` を 1 度起こし、スキルが印 `--launch` のときだけ確かめて台帳を作ったら周を始めずに止まり、`/exit` の後に起動口がループを切り離す ／ (b) 起動口（Python）が端末で問いを出して台帳を作る ／ (c) 台帳が無ければ起こさず、先に対話で `/dev-loop:cruise <親> --absent` を打たせる。
  **決めた値: (a)**。理由: 問い（一覧・線・止まりうる操作・権限の点検）はスキルの §2・§3 が持っていて、(b) は写しになる。(c) は 1 本のコマンドで済まない。autopilot の `--lines` と同じ形。台帳が在れば（再開）対話を起こさない——`--absent` の再開は訊かない。
- **穴 3: 保険を外す台帳の状態と、`--tick` が起こし直すループの終わり。** 選択肢: (a) 外すのは済んだ（5）と人待ち（3）、起こし直すのは記録なし・終わりなし・中断（130）・シグナル・利用上限で待たずに止まった（10） ／ (b) (a) から 10 を除く ／ (c) 外すのは 5 だけ。
  **決めた値: (a)**。理由: cruise の台帳に autopilot の `stopped` は無く、人待ち（3）が「起こしても進まない」に当たる（利用者が判断して打ち直せば張り直る）。#2004 は「利用上限の後の起こし直しもこの保険が受け持てる」と書く——10 は解除が遠い・時刻の読めない週の上限で、30 分おきに試しても失うのは 1 回の起動。ほか（前進なし 6・起動の上限 7・`claude` の失敗 8・費用 11・12）は理由を片づけるまで進まないので起こさない。
- **穴 4: 外側のループの上限の既定。** 選択肢: (a) `outer-loop.py` の既定のまま（起動 20 回・前進なし 2 回・費用は上限なし）で、親の番号の後ろに書いたループの引数を渡す ／ (b) 起動口が費用の上限の既定を決める。**決めた値: (a)**。理由: 上限の値はこの Issue の範囲の外（無人の既定は #2014）。引数は保険のジョブにも同じものを書く（`--tick` が同じ引数で起こし直す）。
- **穴 5: `--switch` の既定。** 選択肢: (a) 既定は切り離したループ（新しいアカウントで保険も張り直す）、`--interactive` で今の形 ／ (b) 今の形のまま。**決めた値: (a)**。理由: Issue の「`--switch` は切り離したループを名指して 7」と、既定を切り離した形に揃える方針。保険を前のアカウントのまま残すと、`--tick` が前のアカウントで起こし直す。

## 変更範囲

触る:

- `plugins/dev-loop/skills/cruise/scripts/cruise-start.py` — 新規。起動の判定・対話の確かめの起動・ロック・終わりの記録・切り離し・保険（launchd）・`--status`・`--tick`・`--timer-remove`・`--interactive`・`--switch` の後半
- `plugins/dev-loop/skills/dev-loop/scripts/launch-with-long-token.sh` — モード `--cruise`・`--switch` の既定と `--interactive`・置いた起動口の形 4・冒頭のコメント
- `plugins/dev-loop/skills/cruise/SKILL.md` — 呼び出し形と印 `--launch`（確かめだけで止まる）・§3 の 4（`--launch` ではタイマーを訊かない）・版の 2 行
- `plugins/dev-loop/skills/cruise/references/usage-limit.md` — 上限から戻る経路に起動口の既定（切り離したループと保険）を足す
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/dev-loop/README.md` — 起動口の既定の 1 文（あれば）
- `docs/plugins/dev-loop-cruise.md` — 新しい既定
- `docs/usage/switch-account.md` — 新しい既定（`--switch`）
- `docs/usage/cruise-long-lived-token.md` — 新しい既定
- `scripts/test-cruise-start.py` — 新規。偽の `launchctl`・`claude`・外側のループ・起動口で当てる（変異テストを含む）
- `scripts/test-launch-with-long-token.py` — 形 4・`--cruise`・`--switch` の既定と `--interactive` の試料と変異
- `scripts/check-all.py` — 新しいテストの収録
- `.github/workflows/plugins.yml` — 新しいテストの収録
- `CLAUDE.md` — `cruise-start.py` と `test-cruise-start.py` の行、`launch-with-long-token.sh` の行
- `docs/plans/issue-2013.md` — この計画

触らない:

- `plugins/dev-loop/skills/cruise/scripts/outer-loop.py`——外側のループそのものは変えない（spec-loop の `autopilot-loop.py` との写しの突き合わせを崩さない）
- `plugins/dev-loop/skills/dev-loop/scripts/ledger.py`——台帳の形は変えない（`timer` に書かない理由は上）
- `plugins/spec-loop/**`——autopilot は変えない（`cruise-start.py` は `autopilot-start.py` の形に倣うが、読み込まない——プラグインをまたいで読まない）
- `plugins/dev-loop/hooks/hooks.json`

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 起動口の振る舞いの原本は `cruise-start.py` の docstring と本体の冒頭のコメント。使い方の原本は公開ページ `docs/plugins/dev-loop-cruise.md`（切り替えは `docs/usage/switch-account.md`）。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。マージの反映: ドキュメントとプラグインの配布。

## 受入基準

経路（入口）——(a) 利用者が端末で置いた起動口 `dev-loop-cruise …` を打つ、(a') 本体 `launch-with-long-token.sh --cruise …`・`cruise-start.py` に直に渡す、(b) OS のジョブが `dev-loop-cruise <親> --tick` を打つ、(c) 公開ページ・スキルの案内を読む、(d) 対話の `claude` が `/dev-loop:cruise <親> --absent --launch` で起きる。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 既定（`<親>`・`<親> --absent`）: 台帳が無ければ対話の `claude "/dev-loop:cruise <親> --absent --launch"` を起こし、終わった後に台帳が在って status 0 なら外側のループ（`outer-loop.py <親> --absent --claude "bash <本体> [--account <名前>]" …`）を端末から切り離して起こし、起動口は返る。台帳が作られなければ起こさない（3） | (a)(a') | テスト（偽の `claude`・偽の外側のループ。起動口が返った後にループが記録を書く） |
| 2 | 台帳が在れば対話を起こさず、トークンの `--status` が通れば切り離して起こす（通らなければ 6）。済んだ（5）なら起こさず 0、人待ち（3）なら起こさず 3 | (a)(a') | テスト |
| 3 | 保険: 起こすときに launchd のジョブ（`/bin/bash <置いた起動口> [--account <名前>] <親> --tick [ループの引数]`）を張る（`--no-timer` なら張らず、張ってあれば外す）。置いた起動口（形 4）が無ければ起こさない | (a) | テスト（偽の `launchctl`・plist） |
| 4 | `--tick`: 台帳が 5・3 なら保険を外し、ループが動いていれば何もせず、前のループが自分で止まっていなければ（記録なし・終わりなし・130・シグナル・10）切り離して起こす。ほかの終わりでは起こさない | (b) | テスト |
| 5 | `--status`: 台帳の状態・ループが動いているか（記録の pid）・前のループの終わり・保険（在るか・読み込まれているか・アカウント）を出す。メインの作業ツリーでも worktree でも同じ台帳を見る。キーチェーンに触れない | (a) | テスト |
| 6 | `--interactive` は今の対話の形（`claude "/dev-loop:cruise <親>"`）を起こし、`--absent` は既定と同じ | (a) | テスト |
| 7 | 同じ親でループがロックを持っていれば、既定・`--interactive`・`--switch` とも名指して 7 で起こさない。`--switch` は既定で切り離したループを新しいアカウントで起こし、保険も新しいアカウントで張り直す。`--switch --interactive` は今の形 | (a) | テスト |
| 8 | スキル: `--launch` の印の起動は、新規の起動の問いを確かめて台帳を作り、再開タイマーを訊かず張らず、周を始めずに止まって `/exit` を促す（台帳が在れば何も訊かずに促す） | (d) | 読み比べ（スキルの本文） |
| 9 | 公開ページ（`dev-loop-cruise.md`・`switch-account.md`・`cruise-long-lived-token.md`）が新しい既定を書く | (c) | 読み比べ・`check-site-links.py` |
| 10 | 台帳の隣に置くファイル（ロック・記録・ログ）が、`merge-pr.py` の台帳の列挙（`cruise-*.json`）に入らない | (a) | テスト（名前の形） |
| 11 | 本物の `claude` と launchd で、端末を閉じても周が回り続けること・保険が落ちたループを起こし直すこと（実機確認） | (a)(b) | **BLOCKED（実機確認）**——線 `実機確認 = Refs でマージ`。Issue に実機での確かめ方をコメントし、`Refs #2013` で PR を作る |
| 12 | 今までの起動口の振る舞い（起動・登録・`--check`・`--status`・フック・置いた起動口の版の探し方・`--store-token`）が後退しない | (a') | 既存のテスト |
| 13 | 本体・`cruise-start.py` の「守る」の行ごとに変異を当て、殺せる | — | テスト |
| 14 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |
| 15 | （1 パス目の指摘から）`--stop` は保険を外し、印を書いてからループを止め、`--tick` は印のあるループを起こし直さない。`--interactive`（`--switch --interactive` も）は保険を外してから対話の cruise を起こす。`--switch` はループの引数を置かなければ張ってある保険の引数と間隔を引き継ぐ。既定の起動はロックを最初に取って確かめと保険の張り直しの間も持つ。`--tick` は読めないループの引数で保険を外す。確かめの途中の Ctrl-C は 130 | (a)(b) | テスト |
| 16 | （2 パス目の指摘から）`--stop` の印は別のファイルで、起こす途中の起動口は印を見てループを起こさず、`--stop` は `ps` でこの親の起動口と見える pid にだけ送る。`--switch` は記録に残した前のループの引数を引き継ぐ（保険が無くても）。`--claude` の省略形も拒む。ロックは一瞬の取得と重なっても取り直し、`--interactive` は対話の間ロックを持つ | — | テスト |

Issue の受入基準との対応: Issue の 1 → 1・2・3・Issue の 2 → 3・4・Issue の 3 → 5・Issue の 4 → 6・Issue の 5 → 7・Issue の 6 → 9・Issue の 7 → 11。8・10 はこの周の作りから来たもの。

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス。

この環境で証明できないもの（未証明・BLOCKED）:
- **11（実機確認）**——本物の `claude` を長期トークンで切り離して起こし、端末を閉じても回ること・launchd が `--tick` を打つことは、利用者の鍵と課金と launchd を使う。線が `Refs でマージ` なので BLOCKED のまま進める。
- **8**——スキルの本文に `--launch` の扱いを書くことは読み比べで見るが、本物の `claude` が印に従って周を始めずに止まるかは確かめない（11 と一緒に実機で見る）。

生成物: `SKILL.md` の測定値（`skill-metrics.py`——dev-loop の `SKILL.md` の版の 2 行を変えるので `--check` で鮮度を見る）。図・書き出しは触らない。

プロパティテスト: なし（入力の空間が広い不変条件が無い——`--tick` が起こすかは前のループの終わりの有限の値で見る）

差分テスト: なし（受入基準 12 の「後退しない」は既存のテストがそのまま見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| `--stop` を使わずに止めたループ（pid に直に `kill`・ログアウト）を保険が起こし直す | 守らない（docstring の「守らない」・公開ページに「止めるなら `--stop`」） | 落ちたのとシグナルで止めたのを見分けられない——落ちたループを起こし直すのが保険の役目 |
| リポジトリを動かした・消した後の保険が外れない | 守らない（記録だけ。docstring の「守らない」） | `--tick` は台帳の場所を決められず、どの保険かも決められない。外し方（`launchctl bootout`・plist の削除）は利用者 |
| 保険を Linux（cron）にも張る | 張らない（macOS の launchd だけ） | 長期トークンの起動口がそもそも macOS のキーチェーンだけを読む |
| ループの引数の検査 | `outer-loop.py` の `build_parser` を読み込んで、切り離す前に当てる（同じプラグインの中） | 切り離した後に 2 で落ちると、端末は返った後で見えない。値の範囲（上限が 1 以上など）はループが見る——`--status` の前のループの終わりに出る |
| 台帳の `timer` に保険を書く | 書かない | 上の「Issue の項目の扱い」 |

## 関門の採否

| パス | 関門 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- | --- |
| 1 | Verifier 反証 1 ／ /code-review 1 | 案内どおり SIGTERM で止めたループ（130）を保険が起こし直す | 直す | `--stop`（保険を外し、記録に印 `stop` を書いてから SIGTERM。`--tick` は印で起こさない）を足し、案内を `--stop` にした |
| 1 | Verifier 反証 2 | 切り離す前の終わりの無い記録のコメント（`--tick` が前の終わりを読まない）が偽。行を消しても緑 | 直す | 親の書き込みを消した（すぐ終わった子の終わりの記録を上書きしうる）。記録は子だけが書くと docstring に書いた |
| 1 | /code-review 2 | `--interactive` の間に、前に張った保険が外側のループを起こし、2 体が同じ台帳を回す | 直す | `--interactive` は保険を外してから exec。`--switch --interactive` も本体から `cruise-start.py --interactive` に渡す |
| 1 | /code-review 3 | `--switch` が前のループの引数（`--max-total-usd` など）と間隔を落とす | 直す | 引数を置かない `--switch` は張ってある plist の `--tick` の後ろと間隔を引き継ぐ |
| 1 | /code-review 4 ／ Verifier（指摘に留めた窓） | 保険の張り直しがロックの前——2 本目が 7 で止まっても保険が書き換わる・確かめが 2 つ走る | 直す | ロックを最初に取り、確かめの対話と保険の張り直しの間も持ち、切り離した子に渡す |
| 1 | /code-review 5 | `--tick` が台帳を見る前に止まる経路（引数が読めない・台帳の場所が決まらない）で保険が外れない | 一部直す・一部は記録だけ | 引数が読めないときは保険を外して 2。台帳の場所が決まらない（リポジトリを動かした）ときは決められる保険が無いので「守らない」に書いた |
| 1 | /code-review 6 | 確かめの途中の Ctrl-C・fork の失敗がトレースバックで終わり、fork の失敗は終わりの無い記録を残す | 直す | Ctrl-C は 130 と 1 行、fork の失敗は Stop(4)（親は記録を書かなくなった） |
| 2 | Verifier 反証 1 ／ /code-review 3 | `--stop` の「走っている claude の後で止まる」が偽（outer-loop は claude に SIGTERM、10 秒で SIGKILL） | 直す | docstring・出力・公開ページを「周の途中で切れる」に直し、守らないに足した |
| 2 | /code-review 1 ／ Verifier 反証 2 の一部 | `--stop` が起こす途中の起動口と重なると、古い記録の pid（使い回されうる）に送り、印は子の記録で消えてループが起きる。起動口だけ消えたときは 0 を返す。受け口を置く前の窓 | 直す | 印を記録から別のファイル（`-run.stop`）に移し、`--stop` は印を書いてから記録を読み、子は受け口を置き記録を書いてから印を見る。送るのは `ps` でこの親の `cruise-start.py` と見える pid だけ、決められなければ 4。打ち直しで印を外す |
| 2 | /code-review 2 ／ Verifier 反証 2 の一部 | `--switch` の引き継ぎが plist 頼みで、`--no-timer`・保険を外した後に上限が落ちる。claude の引数だけの引き継ぎが試されていない | 直す | ループの引数・claude の引数・置いた間隔を記録（`args`）に残し、`--switch` はそこから引き継ぐ。間隔は置いたかを None で持つ |
| 2 | /code-review 4 | `--claude` の argparse の省略形（`--cla`）が検査をすり抜ける | 直す | 既定を印に差し替えて読み、置いたかで拒む（既定と同じ値を置いても上書きになるので） |
| 2 | /code-review 5 | `lock_held` の一瞬の取得と重なった起動・`--tick` が 7・何もしないと読み違える。`--interactive` が確かめた直後に既定の起動と重なる | 直す | `take_lock` は 1 秒まで取り直す。`--interactive` はロックを取り、継げる記述子にして exec（対話の間持つ） |
| 狭いパス | Verifier 反証 1 | `--interactive` が継げる記述子で exec し、対話の claude の子孫が残るとロックが残る | 直す（推奨の直し・当て直し） | exec をやめ、子として起こして終わるまで自分がロックを持つ（記述子は継がない。Ctrl-C は子のもの） |
| 狭いパス | Verifier 反証 2 | ロックを取ってから印を外すまでの間に打たれた `--stop` の印を、打ち直しが消す | 直す（推奨の直し・当て直し） | 外すのはロックを取る前の時刻より古い印だけ。残った印があれば保険を張らずに 0 で止まり、`--tick` は印のとき自分の保険を外す |
| 狭いパス | Verifier 反証 3 | 素通りした変異 6 つ（`--tick` が記録に残す間隔・`--switch` の間隔だけの引き継ぎ・`is_launcher` の部分・`--stop` の終わり済み／pid の防御・`run_loop` の記録と印の順・起こす途中のシグナルの受け渡し） | 記録だけ（マージ前の判断に載せる） | 振る舞いの誤りではなくテストの網羅の穴。順の競合は試料に差し込む口が要る。`--switch --interval 10` が前のループの引数を落とすのは「1 つも置かなければ引き継ぐ」のとおりで、文書に書いてある |
| 狭いパス | Verifier 反証 4 | `observe` が例外を「殺した」に数える | 記録だけ（マージ前の判断に載せる） | 既存のほかのテストと同じ形。例外の変異を分けて数えるのはこの周の外 |
| 当て直し | Verifier 反証 1 | 新しい試料「子孫が残ってもロックを放す」が判別しない（子孫の `sleep` が出力のパイプを継ぎ、起動口の終わりを 8 秒待たせる）。変異「ロックを子に継ぐ」が素通り | 直す（テストだけ） | 子孫の入出力を `/dev/null` に切った。変異が赤になるのを確かめた。あわせて、ロックを取った後の印（時刻が後の印）を打ち直しが外さないことを試料に足し、素通りしていた変異「打ち直した後の印も外す」を赤にした |
| 当て直し | Verifier 指摘（反証に数えない）1・2 | `--interactive` の起動口だけへの SIGTERM で対話の claude が残りロックが空く／印と打ち直しの時刻の比べ方の窓 | 記録だけ（docstring の「守らない」に足した） | どちらも利用者の操作か時計の粒度の内の窓で、直すには起動口がシグナルを子に渡す形・印をロックの中で書く形が要る |
| 全体 | 著者の check-all | 変異つきの全体で 2 本が素通り（`run_loop` の印の確かめ・`--claude` の完全一致の検査）。Ctrl-C の試料が走らせる側の SIGINT の無視で陽性対照で赤 | 直す（当て直し 3・4） | 偽の `launchctl` の bootstrap が印を書く試料を足した。完全一致の検査は省略形の検査と重なり `--absent` には届かない死んだ検査なので消した。試料は起動口を既定の SIGINT で起こす |
| 2 | Verifier 反証 2 の一部 | `tick_refusal` の印の判定を弱める変異・pass_fds を外す変異が素通り | 一部直す | 印はファイルになり `--tick` の確かめの最中の試料で殺す。pass_fds は起動口が SIGKILL されたときだけの差で、Verifier も穴と断定しない——守らないに「起動口が消えて残ったループ」を書いた |

## 未解決の判断

（無し）

## 経験の還元

- この周の起票: 0 件（仕様の穴の確認の Issue は親が立てる）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2013-cruise-detached-loop`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2013`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `a818cad2bb9585b6667420f903c2c3f483600938`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 割り目（2 パス目の前）: 割らない（cruise の周）
- 関門: Verifier 1 パス目（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-verifier-1-20261217T122144Z.md`）・/code-review 1 パス目（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-code-review-1-20261217T123936Z.md`）を通した。2 パス目（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-verifier-2-20261217T132559Z.md`・`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-code-review-2-20261217T132559Z.md`）も通した。指摘は採否の表のとおり直した。狭いパス（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-narrow-1-20261217T134049Z.md`）も通した——反証 1・2 は推奨の直しとして直し、当て直し（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-reapply-1-20261217T135025Z.md`）を通した。その反証 1（テストの試料）を直し、2 回目の当て直し（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-reapply-2-20261217T140217Z.md`。反証 0）を通した。check-all で Ctrl-C の試料が走らせる側の SIGINT の無視で赤になったのを直し、3 回目の当て直し（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-reapply-3-20261217T140919Z.md`。反証 0）を通した。変異つきの全体で素通りした 2 本（`run_loop` の印の確かめ・死んだ `--claude` の完全一致の検査）を直し、4 回目の当て直し（`/private/tmp/claude-503/s/321959324180/scratchpad/gate-2013-reapply-4-20261217T143115Z.md`。反証 0）を通した——関門は全部済んだ。残りは check-all の結果・PR・CI
- PR: まだ

## 関門の記録

```dev-loop-gates
周の base: a818cad2bb9585b6667420f903c2c3f483600938
関門: Verifier 1 a680e7cd 反証=2
関門: /code-review 1 a680e7cd 指摘=6
関門: Verifier 2 bace12ab 反証=2
関門: /code-review 2 bace12ab 指摘=5
関門: 狭いパス bace12ab 5b82e0f9 反証=4
関門: 当て直し 5b82e0f9 a89ff178 反証=1
関門: 当て直し a89ff178 e8d0c7b3 反証=0
関門: 当て直し e8d0c7b3 52601548 反証=0
関門: 当て直し 52601548 14c22e03 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 BLOCKED 判断=実機確認
受入基準: 9 満たす
受入基準: 10 満たす
受入基準: 11 BLOCKED 判断=実機確認
受入基準: 12 満たす
受入基準: 13 満たす
受入基準: 14 満たす
受入基準: 15 満たす
受入基準: 16 満たす
マージの反映: ドキュメントとプラグインの配布
```
