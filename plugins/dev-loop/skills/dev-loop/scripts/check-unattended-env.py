#!/usr/bin/env python3
r"""利用者が不在になる前に 1 度だけ回す、環境の点検（#394）。

    python3 <このスキルの base ディレクトリ>/scripts/check-unattended-env.py [--project <dir>]
        [--command '<コマンド>' ...] [--flag-settings <file>] [--managed-settings <file>]
    python3 <このスキルの base ディレクトリ>/scripts/check-unattended-env.py --cruise [--present] [--ledger <名前> [--since-last]] [...]
    python3 <このスキルの base ディレクトリ>/scripts/check-unattended-env.py --push-result '<返り値>'

**直さない。読むだけ**——何が足りないかと、どう直すかを出す（書くのは `--since-last` の点検の記録だけ。下の「前回と同じ項目を縮める」）。**利用者の設定を書き換える道具は、
不在の前に回すものとしては危険が勝る**（`--fix` を置かないのは意図である）。

## なぜ要るか（#389）

利用者不在で複数の周を回した運用で、**通知は「No mobile registered」のまま届かず、原因は
切り分けられなかった**。`PushNotification` は「Push when Claude decides」がオフだと
`mobile push is disabled in /config` で送られない。**どれも不在になってからでは直せない**
——気づく人がいない。

## 点検する項目

| 項目 | 見るもの | 良い | 要対処 |
| --- | --- | --- | --- |
| 許可 | settings の `permissions`（`allow`・`ask`・`deny`・`defaultMode`・`disableBypassPermissionsMode`） | 名指しのコマンドごとに、`allow` に当たるか `defaultMode` が `bypassPermissions`（`disableBypassPermissionsMode` で落とされていない） | `deny` か `ask` に当たる（`allow` があっても）／どれも無い |
| 自動継続 | settings の `autoContinueAtUsageLimit`（**managed・flag・user の層だけ**） | `true` | 未設定・`false`・真偽値でない |
| 質問の待ち | settings の `askUserQuestionTimeout`（**managed・flag・user の層だけ**） | `60s` `5m` `10m` | 未設定・`never`・それ以外 |
| 通知 | settings の全部の層（managed・flag・local・project・user）の `agentPushNotifEnabled`（`/config` の「Push when Claude decides」）と `inputNeededNotifEnabled`（「Push when actions required」）。**どの層にも無いときだけ**グローバル設定（下の「設定の層」）の値（#822） | `true` | 未設定（どこにも無い——本体の既定はオフ）・`false`。**ただし非対話の起動（`CLAUDE_CODE_ENTRYPOINT` が `sdk-cli`・`sdk-ts`・`sdk-py`。`-p` など）では、どの値でも 2 つを「人が見る」の 1 行にまとめる**（値を添え、要対処にも判定できないにもしない——通知の設定は人を呼ぶ経路の決め手にならない。#635） |
| スリープ | macOS の `pmset -g custom`・`pmset -g batt`・`ps` | いまの電源の `sleep` が 0、または `-t`・`-w` の無い `caffeinate` が system の idle sleep を防いでいる（`-i`・`-d`・`-s` か、アサーションのフラグ無し） | どちらも無い |
| 依存の取得経路（#996。**`--present` では出さない**） | `--project` の下の依存の定義（一覧は同じ場所の `check-deps-declared.py` の `DEPENDENCY_FILES`）と、生態系ごとの取得経路の設定（下の「依存の取得経路」） | **無い**——見つかっても「人が見る」（効いているかはファイルからは決まらない） | npm 系か Python の依存の定義があるのに、その場所にもプロジェクトの根にも取得経路の設定が 1 つも無い |
| 認証（#584。`--present` でも出す） | このスクリプトの環境変数と settings の `apiKeyHelper`。**環境に `CLAUDE_CODE_OAUTH_TOKEN` が無ければ、最寄りの祖先の `claude`（セッションを起動したプロセス）の環境**（`ps eww`。変数の名前と空かどうかだけ）——**Claude Code 2.1.316 は起動時のトークンを Bash の環境から外す**（下の「実測した前提」の認証の項） | `CLAUDE_CODE_OAUTH_TOKEN` が空でない——自分の環境か、起動した `claude` の環境（長期トークン） | どちらにも無い——対話ログインの OAuth（8 時間で切れる。`--present` では人が見る）。直し方に起動口 `launch-with-long-token.sh` の絶対パス |

認証の項目は、ほかに 2 つの判定を持つ（値は出力に出さない。見るのは空かどうかだけ）:

- **人が見る**——`ANTHROPIC_AUTH_TOKEN`・`ANTHROPIC_API_KEY` が空でない、か `apiKeyHelper` がある。長期トークン・対話ログインより先に使われうるので、どれで認証しているかは `/status` で見る。
  自分の環境に長期トークンが無く起動した `claude` の環境を見たときは、その環境の `ANTHROPIC_AUTH_TOKEN`・`ANTHROPIC_API_KEY` も同じ順で先に見る
- **判定できない**——`CLAUDECODE` が `1` でない（Claude Code のセッションの外で回した。セッションの起動のしかたは外から見えない）か、
  サブプロセスの環境から認証の変数が消される（`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` が真、または `GITHUB_ACTIONS` が真で前者が偽でない）か、
  自分の環境に長期トークンが無く、起動した `claude` の環境を読めない（`ps` の失敗・祖先に `claude` が無い・最寄りの `claude` が spare・環境が見えない）

**人が見る**（手元のファイルからは判定できないので、毎回出す。終了コードには効かない）:

- **モバイルの登録**——「No mobile registered」はサーバ側の状態で決まる。`/config` で確かめ、下の「通知の試験」で届くかを見る
- **Remote Control**——いまのセッションで繋がっているかは外から見えない。`remoteControlAtStartup` の値だけ添える。
  **iPhone がつながる先は、いまのセッション（`/remote-control`）であって `claude rc` の待ち受けではない**
  ——待ち受けは新しいセッションを起こすので、そこから送った 1 行は作業中のセッションに届かない
- **蓋を閉じる・電源が変わる**——`pmset` の値は電源ごとで、蓋を閉じればスリープする

## 依存の取得経路（#996）

**周の中で足された包が悪性でないか**を、関門（Verifier の包ごとの表。`references/dependencies.md`）より手前で守るのは、
**包を取りに行く経路の設定**である。**どの製品・設定を使うかはプロジェクトが選ぶ**ので、ここは**どれかがあるか**だけを見る。

- **依存の定義を探す**——`--project` の下を走査する（`.` で始まるディレクトリ・`node_modules`・`vendor`・`venv`・`__pycache__` は入らない）。
  パスの最後の要素が `check-deps-declared.py` の `DEPENDENCY_FILES` の npm・Python・Go・Rust・Ruby・PHP のどれかに当たるもの。
- **見る設定**（依存の定義のあるディレクトリと、`--project` の根の、次のファイルの行）:

  | 生態系 | ファイル | 行（どれか） | 意味 |
  | --- | --- | --- | --- |
  | npm 系 | `.npmrc` | `registry=` が `registry.npmjs.org` でない | レジストリのプロキシ |
  | npm 系 | `.npmrc` | `ignore-scripts=true` | インストールスクリプトを止める |
  | npm 系 | `.npmrc` | `before=` | 公開日の上限 |
  | npm 系 | `.yarnrc.yml` | `npmRegistryServer:` が既定でない・`enableScripts: false`・`npmMinimalAgeGate:` | 同上 |
  | npm 系 | `pnpm-workspace.yaml` | `minimumReleaseAge:` | 公開日の下限 |
  | npm 系 | `bunfig.toml` | `registry =` が `registry.npmjs.org` でない・`minimumReleaseAge =` | 同上 |
  | Python | `pyproject.toml`・`uv.toml` | `exclude-newer =`・`index-url =` が `pypi.org/simple` でない | 公開日の上限・レジストリのプロキシ |
  | Python | `requirements*.txt` | `--index-url`・`-i` が `pypi.org/simple` でない | レジストリのプロキシ |

  **追加の index（`[[tool.uv.index]]`・`[[tool.poetry.source]]`・`--extra-index-url`）は数えない**——既定の PyPI に足す取り先で、守りではない。

  **プロジェクトの `pip.conf` は見ない**——pip はプロジェクトのディレクトリの `pip.conf` を読まない（読むのは利用者・全体・venv の設定と `PIP_CONFIG_FILE`）。

- **判定**: 生態系（npm 系・Python）ごとに、依存の定義のあるディレクトリのどれにも（そこか根に）設定が 1 つも無い → **要対処**（直し方に上の 3 種類を挙げる）。
  どのディレクトリにもあれば **人が見る**（見つけた設定を名指す——プロキシが本物か・利用者の設定や環境変数が上書きしていないかは見えない）。
  **「良い」は出さない。** 設定ファイルを読めない、または依存の定義が見つかったプロジェクトで走査に失敗した場所があれば **判定できない**（依存の定義が見つからなければ、走査の失敗でも出さない）。設定を読まない生態系（Go・Rust・Ruby・PHP）は **人が見る**。**依存の定義が無ければ、この項目は出さない**（点検の出力と終了コードを変えない）。
- **行の値は見るが、その道具がその設定を本当に持つか・効いているかは確かめていない**——キーの一覧は道具の文書から写したもので、この周（#996）では道具を走らせて確かめていない。

## cruise の起動時（`--cruise`・`--present`。#466）

**cruise は `--absent` に依らず、台帳を作ったら 1 度これを回す**（cruise `SKILL.md` §3）——
利用者が居る cruise でも、**権限の拒否・確認で周が止まり、利用者の操作を待つ**（#466 の実測）。

- `--cruise` は 4 つを足す（4 つ目の到達できる範囲は下の「不在の間にどこまで進めるか」）:
    - **周で使う操作の宣言**——`--project` の `.claude/dev-loop.md` の `cruise の操作: <コマンド>` の行（1 行 1 コマンド。
      コードフェンスの中は読まない。フェンスは開いた記号と同じ種類・同じ長さ以上の行でだけ閉じる）を、点検するコマンド（既定か `--command`）に足す。**本番反映の口**
      （`gh workflow run …`・`aws ecs run-task …` など）は既定に無いので、ここで宣言させる。
      宣言が無ければ「人が見る」で、既定だけを見たと出す。読めなければ「判定できない」、値の無い行は「要対処」。
      **宣言の形に届かなかった行**（字下げ・箇条書き・引用・全角コロン）も読まずに「要対処」
    - **止まりうる操作**（人が見る）——**自動モードの分類器と worktree 隔離のガードは settings に現れない**ので、
      上で「良い」と出た操作も止まりうる。点検したコマンドを全部並べ、(a) 許可を足す・(b) その操作だけ利用者が打つ
      （`ledger.py user-ops`）・(c) その周を cruise の外に出す、の選び方を添える。**選ばせるのは cruise の `SKILL.md`**
    - **親の起動場所**——cwd が worktree の中（`--git-dir` ≠ `--git-common-dir`）なら要対処。**cruise の親は
      メインの作業ツリーから、worktree に入らずに起動するのが既定**（#466）——隔離のガードが別の worktree・別のリポジトリへの
      操作を拒むので
    - **到達できる範囲**——`--ledger` で渡した台帳の周ごとの到達と止まる要因。渡さなければ判定できない
- `--present` は**利用者が居る cruise**——不在に限る項目（自動継続・質問の待ち・通知・スリープ・人が見る 3 つ）を出さない。
  **認証は出す**（cruise の起動時に長期トークンで回すかを訊くため。#584）——8 時間のトークンは要対処ではなく人が見る（居れば `/login` で戻れる）。
  許可の要対処の文言も「確認で周が止まる」にする（答える人は居るが、そこで止まる）

## 不在の間にどこまで進めるか（`--cruise --ledger <名前>`。#490）

    python3 check-unattended-env.py --cruise [--present] --ledger issue-<親>

**cruise は起動時（新規・再開、`--absent` の有無に依らず）に台帳の名前を渡して回す**（cruise `SKILL.md` §3）。
台帳（同じ場所の `ledger.py` で読む。書かない）の済んでいない周ごとに、**到達**——「マージまで進む見込み」「PR で止まる」
「始まらない（依存先と、止まる元）」「止まっている」——と理由を出す。`--ledger` を渡さない `--cruise` は「判定できない」（見ていない）。

- **マージの線**（1 行）——不在の間に `マージ` の線が効くか。**機械で決まる部分だけを見る**:
  `--present` なら利用者が承認する（人が見る）。台帳の確かめた線の `マージ` → 無ければ `.claude/dev-loop.md` の
  `不在の線: マージ = …`（1 本だけ）が `関門を通ればマージ` でなければ効かない。台帳の `user_ops` に `gh pr merge`・`merge-pr.py` を
  含む操作があれば効かない（周はマージの手前で await）。`マージの反映:` の宣言（1 本だけ・フェンスとコメントの外）が
  `ドキュメントとプラグインの配布` なら、線が台帳にあり `ledger.py` の配布の確認の印があるときだけ効く。
  宣言がそれでないのにプラグインのカタログ（`.claude-plugin/marketplace.json`）があれば効かない（マージが配布を起こす）。
  `ドキュメントのみ` なら効く。宣言が無ければ「判定できない」（`CLAUDE.md` でしか決まらない）。
  **効くと出しても、照合（ワークフロー・`CLAUDE.md`・周の差分）は見ていない**——各周がマージの前に行う（`references/absent-lines.md`）
- **マージ前の判断の線**（1 行。人が見る。#1242）——台帳の確かめた線の `マージ前の判断` が古い値 `推奨で決めて起票` で、`ledger.py` の `LINES` に新しい値
  `推奨で決めて起票（後退・未達を含む）` があり、不在の間に上のマージの線が効く（か判定できない）ときだけ出す——新しい値があることと、古い値のままだと止まる場面
  （後退の分け方の 3 に入る後退——当て直しで残った・出た後退を含む・満たしていない受入基準のうち周が直さなかったもの）を名指しする（`references/absent-lines.md` の「後退・未達を含む値」。#1332。
  周が直して当て直した後に残った後退でない指摘は古い値でも推奨に回る——同じ節の「当て直しの後に残った指摘」。#1335。
  当て直しで初めて出た受入基準を破る指摘は、周が直さなかったものに入る——#1447）。
  **線は書き換えない**（線を広げられるのは利用者だけ）。新しい値・`止まる`・線が無い・`--present`・マージの線が効かないときは出さない
- **周ごと**（`到達 #<番号>`）——`await` は止まる（`note`）、`blocked` は止まる（`note` が `利用者の判断待ち:` で始まればそのまま、
  ほかは「止まっている」）、まとめの中で取り残された行（`ledger.py` の名指し）は止まる。進行中（`impl`・`gate`・`pr`）は
  `note` が `利用者の判断待ち:` で始まれば（まとめならどれか 1 行の `note` でも。`note` は代表にしか書かれないことがある）マージの前の判断待ちで止まる——
  ただし PR がマージ済みなら印より先にそちらを見る（判断が済んで利用者がマージした後の、古い台帳）。PR の番号があれば `gh pr view <番号> --json state,mergeable,files` で、
  閉じていれば止まる、`CONFLICTING` なら衝突で止まる（判断待ちの印もあれば併せて出す）、`MERGEABLE` でなければ（`UNKNOWN` など）判定できない、
  **進行中の行の開いた PR のうち、同じ `.claude-plugin/plugin.json` を触るものが 2 本以上**なら版の取り合いで判定できない
  （どれか 1 本は先にマージされ、残りはマージの直前に main を取り込んで版を上げ直す——版の行のほかに衝突すれば止まるが、どれが先かは決まらない。
  上げ直しは cruise の `references/parallel.md` の「版とマージの順」（#531）。まとめの行が同じ 1 本の PR を持つのは数えない。
  `await`・`blocked` の行の PR は不在の間にマージされないので数えない）、PR の欄が番号でなければ判定できない、
  マージ済みなら進む（台帳を直す）。**`merged_unverified`（実機確認待ち。#634）は `merged` と同じに、到達に出さず依存先として済んだと読む**——不在の間に進むものではない。
  そのほかはマージの線のとおり。`todo` は依存先を辿り（まとめの中の依存は済んだと読む。**まとめの行は、まとめの全行の外への依存で決まる**——`next` はまとめを全行が着手できるときだけ出す）、
  止まる依存先があれば「始まらない」と止まる元の番号を出す
- **まとめ**（`到達できる範囲`。人が見る）——マージまで進む・利用者の承認を待つ・止まる・判定できないの番号の一覧

止まる周は要対処（終了コード 1）、判定できない周は判定できない（2）、居る cruise の承認待ちは人が見る。

## 前回と同じ項目を縮める（`--cruise --ledger <名前> --since-last`。#635）

    python3 check-unattended-env.py --cruise --ledger issue-<親> --since-last

**cruise の `--absent` の再開で付ける**（いつ付けるかは cruise `SKILL.md` §3 を正とする）——再開のたびに同じ項目を全部出すと、
本当に人が要る報告が埋もれる（org-x/project-d#2427 で 10 回の起動し直しの報告に同じ項目が並んだ）。

- **記録**——台帳の隣の `cruise-<名前>.env-check`（メインの作業ツリーの `.claude/plans/`。**拡張子を `.json` にしない**——台帳の場所は `cruise-<名前>.json` なので、`-env-check.json` だと台帳 `<名前>-env-check` と同じ場所になり、その台帳を上書きする（#635 の 2 パス目）。台帳の場所は `ledger.py` の `ledger_path`）。
  中身は時刻・設定の層の一覧の指紋・項目ごとの区分と名前と指紋。**指紋は区分・名前・中身・直し方の全部から取る**（`pid` の数字は除く——再開のたびに変わる）。
  **付けたときだけ読み、今回の結果で書き直す**（書けなければその旨を出し、終了コードは変えない）。台帳は書かない
- **出力**——前回の記録と指紋が同じ項目は `[前回と同じ] N 項目（区分ごとの数。前回の時刻。要対処・判定できないの項目の名前）` の 1 行に縮め、変わった・新しい項目は全文で出す。
  前回あって今回は名前ごと無い項目は `[前回から消えた]` の 1 行に名前で出す。設定の層の一覧も、同じなら 1 行にする。
  **終了コードは付けないときと同じ**（縮めた項目も数える）
- **記録が無い・読めない・形が違う**なら、縮めずに全文を出す（注記の行で言う）

## 通知の試験（`--push-result`）

    python3 check-unattended-env.py --push-result '<PushNotification の返り値>'

**送るのはモデル、離れるのは人**なので、スクリプトは**返り値の判定だけ**をする（設定は読まない）。
手順（いつ送るか）は `SKILL.md` の環境点検の項を正とする。返り値の文字列は部分一致で見る——
`Remote Control inactive` と `Mobile push requested` には、非対話のセッション（`isNonInteractiveSession`。`-p` など）でなければ前に
`Terminal notification sent.` が付く（本体は OS の通知が実際に出たかを見ていない）。

| 返り値に含まれる | 判定 | 原因 | 対処 |
| --- | --- | --- | --- |
| `mobile push is disabled in /config` | 要対処 | 「Push when Claude decides」（`agentPushNotifEnabled`）がオフ | `/config` でオン |
| `this terminal is active` | やり直す（2） | 使用中と判定された（端末のフォーカスが分かればそれだけで決まり、分からなければ最後の操作から 60 秒以内） | **失敗ではない。** 遅らせて、端末を前面から外し、端末にも iPhone にも触らずに送り直す |
| `Remote Control inactive` | 要対処 | いまのセッションが Remote Control につながっていない | 作業中のセッションで `/remote-control` |
| `Mobile push requested` | 人が見る | **要求しただけ**——届いたかはサーバと iPhone で決まる | iPhone に届いたか。届かなければ iPhone の通知の許可・集中モード・アカウントと組織 |
| （どれでもない・空） | 判定できない（2） | 知らない文言（版が違う・写し間違い） | **送り直さない。** 返り値を言い換えずにそのまま渡し直す |

**判定の順に注意**（本体の `PushNotification`）: **使用中は Remote Control の有無より先に止まる**ので、
省かれた陰で Remote Control が切れていても分からない。**Remote Control がつながっていなければ
`/config` のオフは出ない**——直すたびに送り直して、次の返り値を見る。

## 設定の層

**managed > flag（`--settings`）> local > project > user** の順に重ねる。`permissions.allow`・
`permissions.ask`・`permissions.deny` は**全層を足し合わせ**、それ以外は**いちばん上の層の値**を採る。
**例外が 2 つある**: `autoContinueAtUsageLimit`・`askUserQuestionTimeout` は **managed・flag・user の層しか読まない**
（project・local に書いても効かない）。managed の `allowManagedPermissionRulesOnly` が `true` なら、
**許可の規則は managed の層のものだけ**を数える。

- user: `~/.claude/settings.json`（`CLAUDE_CONFIG_DIR` を置いていれば `$CLAUDE_CONFIG_DIR/settings.json`）
- project: `<project>/.claude/settings.json`、local: `<project>/.claude/settings.local.json`
  （`--project` の既定は cwd のリポジトリの**メインの作業ツリー**の root——**worktree の root ではない**。
  gitignore された `settings.local.json` は worktree に無い。リポジトリでなければ cwd）
- flag: `--flag-settings` で渡す。**渡さなければ、最寄りの祖先の `claude` の `--settings <file>`・`--settings=<file>`
  から拾う**（cmux は前者の形で起動する）。**最寄りの `claude` に無ければ、それより外側は見ない**。
  `claude` は `argv[0]` の名前が `claude` か、`…/versions/<版>` の本体を指す。
  **渡された・拾ったパスが無ければ「判定できない」**（未設定ではない）。**`ps` が失敗したときと、
  最寄りの `claude` が spare（`--bg-spare`。設定は引き継ぎで渡り、argv に無い）のときも「判定できない」**——
  flag の層を読めない層として積む
- managed: `--managed-settings` で渡す。既定は macOS の
  `/Library/Application Support/ClaudeCode/managed-settings.json`、Linux の `/etc/claude-code/managed-settings.json`。
  **同じ場所の `managed-settings.d/*.json` を名前順に、その上に重ねる**
- グローバル設定（通知の 2 キーが**どの settings の層にも無いとき**だけ読む。#822）: `<設定のディレクトリ>/.config.json` が在って空でなければそれ、
  無ければ `$CLAUDE_CONFIG_DIR/.claude.json`（置いていなければ `~/.claude.json`）

## 終了コード

- **0**: 要対処も判定できないも無い（**人が見る項目は残っている**——出力を読む）
- **1**: 要対処がある
- **2**: 要対処は無いが、判定できないがある（設定が壊れている・`pmset` が無い・macOS 以外 など）

`--push-result` も同じ 3 つで返す。**2 は「やり直す」（使用中で省かれた）と「判定できない」（知らない返り値）の両方**
——**終了コードでは分けられないので、ラベルを読む**（前者は送り直す、後者は返り値を渡し直す）。

## 実測した前提（2026-10-25・Claude Code 2.1.310・macOS）

本体の文字列で確かめた。**版が変われば変わりうる**:

- `autoContinueAtUsageLimit` は settings の真偽値で、**未設定のときの既定は別の条件で決まる**
  （文字列からは読み切れない）。だから**未設定を要対処にする**——明示させる
- `askUserQuestionTimeout` は settings の `60s` `5m` `10m` `never` で、既定は `never`
- `autoContinueAtUsageLimit`・`askUserQuestionTimeout` は `["policySettings","flagSettings","userSettings"]` の
  層だけから読む（`EM()`）
- グローバル設定の場所は `<設定のディレクトリ>/.config.json` が在って空でなければそれ、無ければ `.claude<接尾辞>.json`（`y_()`）
- managed（policySettings）の `allowManagedPermissionRulesOnly` が `true` なら、managed 以外の規則は無視される
- `managed-settings.d` を読む（`managed-settings.d read failed:` の文言がある）
- managed の `permissions.disableBypassPermissionsMode` は「a session that requests it anyway is downgraded」
- 設定のディレクトリは「$CLAUDE_CONFIG_DIR or ~/.claude」
- 子のセッションには `--settings=<x>` の形で渡す
- **走っている `claude` は、作業中に子として `caffeinate -i -t 300` を張る**。
  **だから `pmset -g assertions` の `PreventUserIdleSystemSleep` は、Claude 自身の作業で 1 になる**
  ——**待機中に保たれる根拠にならない**。`-t` の付いた `caffeinate` は数えない
- `PushNotification` の判定は ① Remote Control がつながっていて `agentPushNotifEnabled` が偽 → `config_off`、
  ② 使用中 → `user_present`、③ Remote Control がつながっていない → `no_transport`、④ 送信、の順
  （`CLAUDE_CODE_REMOTE`・リモートのセッション・transport が持続するセッションでは ①〜③ をすべて飛ばして送る）。
  使用中は、端末のフォーカスが分かればそれだけで決まり、分からなければ最後の操作から 60 秒以内（`Ins()`）。
  返り値の文字列は上の「通知の試験」の表のとおり
- 「No mobile registered」は `/config` の表示（`has_active_channel === false`）で、`PushNotification` の返り値ではない
- `claude remote-control`（`claude rc`）は「spawned sessions」を起こす待ち受け（`--help`）

認証（#584。**2.1.312 の本体の文字列で読んだ。Bash の環境から外す件と、長期トークンで使えない機能は 2.1.316 の実走**。
起動口で起動したセッションの中で「認証」が良いと出ることも 2.1.316 で見た——
[#584](https://github.com/hdknr/claude-code-setup/issues/584#issuecomment-6573400732)）:

- 認証のトークンの出所は `ANTHROPIC_AUTH_TOKEN` → `CLAUDE_CODE_OAUTH_TOKEN` → OAuth のファイル記述子 → `apiKeyHelper` → … →
  保存した claude.ai のログイン（対話ログイン）の順に選ぶ。API キー（`ANTHROPIC_API_KEY`・`apiKeyHelper`）があれば OAuth のトークンは使わない
- Bash などの子の環境から認証の変数を消すのは、`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` が真か、`GITHUB_ACTIONS` が真で前者が偽でないときだけ
  ——**と 2.1.312 の文字列では読んだが、2.1.316 の実走では違った**: 起動口で起動したセッション（`/status` は `Auth token: CLAUDE_CODE_OAUTH_TOKEN`、
  `ps eww` で見た `claude` のプロセスの環境に `CLAUDE_CODE_OAUTH_TOKEN` が在る）の Bash の環境に `CLAUDE_CODE_OAUTH_TOKEN` が無かった
  （利用者の観測。2026-11-02、macOS。[#584](https://github.com/hdknr/claude-code-setup/issues/584#issuecomment-6572028982)）。
  環境に `CLAUDE_CODE_OAUTH_TOKEN` を持つ `claude` のプロセス（2026-11-02 に手元で動いていたもの）でも、その子のうち `CLAUDECODE=1` を持つものの環境には `CLAUDE_CODE_OAUTH_TOKEN` が無く、持たないものには在った（#584 の続きの周で `ps eww` で名前だけ見た）。
  **だから自分の環境に無ければ、起動した `claude` の環境を見る**（どの版から外すようになったか・何を外すかは本体で確かめていない）
- 「env-var and setup-token sessions default to user:inference only」・「Remote Control requires a full-scope login token.
  Long-lived tokens (from `claude setup-token` or CLAUDE_CODE_OAUTH_TOKEN) are limited to inference-only」——
  と本体の文字列で読み、**2.1.316 で実測した**（2026-11-02。長期トークンと対話ログインの `claude` を同じ引数で起こして比べた——
  Remote Control だけは条件が違う。条件は公開ページ。[#584](https://github.com/hdknr/claude-code-setup/issues/584#issuecomment-6575918006)）:
  **claude.ai のコネクタ・claude.ai から届くスキル・Remote Control・Claude in Chrome は使えない**（エラーは出ず、黙って無い・繋がらない）。サブエージェントと `/code-review`（`low` だけ測った）は動く。
  上の `PushNotification` は `-p` では対照も送らないので**判定できていない**。表は公開ページを正とする（`TOKEN_PAGE`）

通知の 2 キーの読み方（#822。2026-11-06・Claude Code 2.1.318・macOS。**本体の文字列で読んだだけで、`/config` を切り替えて確かめる実走はしていない**）:

- `agentPushNotifEnabled` を読むのは `gi(key, 既定)`: 有効な settings の層を**上から**（policy → flag → local → project → user）見て、最初に値のある層の値を返す
  （project は user と同じファイルなら飛ばす——`Gm()`）。**どの層にも無ければ**グローバル設定の値を、型が正しく既定（`h0`）と違うときだけ返す
  （`legacyGlobalConfig`）。それも無ければ既定——`PushNotification` は `gi("agentPushNotifEnabled",!1)` なので**どこにも無ければオフ**
- `inputNeededNotifEnabled` は `gi()` では読まない（`gi("inputNeededNotifEnabled"` の呼び出しは無い）。読むのは `N()` の
  「重ねた settings（`gt()`）の値 ?? グローバル設定の値（型が正しいときだけ。`h0` とは比べない）」と `/config` の表示——層の順は上と同じ。
  **この通知を送るかはサーバの設定（`code_requires_action.enable_push`）で決まり**、手元の値は `/config` で切り替えたとき（と hydrate）にサーバへ送る
- `/config` の切り替えは user の settings に書く（`Vn("userSettings", …)`）。表示は「settings ?? グローバル設定 ?? 既定」に `??!1`
- サーバの通知の設定（`/api/claude_code/notification/preferences`）は、settings にもグローバル設定にも値が無いときだけ user の settings に写す
- 2.1.310 で読んだ「2 キーはグローバル設定にある」は、この版では古い（グローバル設定は settings の層に無いときの落とし先）

非対話の起動（#635。2026-11-03・Claude Code 2.1.317・macOS）:

- 本体は起動時に `CLAUDE_CODE_ENTRYPOINT` を、変数が無ければ非対話なら `sdk-cli`・対話なら `cli` に置き、`cli` が入っていて非対話なら `sdk-cli` に書き換える。
  ほかの値（`sdk-ts`・`sdk-py`・`claude-vscode` など）はそのまま残す（本体の文字列）。
  **対話のセッションの Bash は `cli`、そのセッションから起こした `claude -p` の Bash は `sdk-cli` だった**（実走）

## 何を守り、何を守らないか

守る:

- **読めなかったものを「良い」に混ぜない**——壊れた JSON・失敗したコマンドは「判定できない」。
  **ファイルが無いのは失敗ではない**（未設定として扱う。flag の層だけは例外——上の「設定の層」）。
  **値を見つける前に読めない層を通ったら、その項目は「判定できない」**——上の層が値を上書きしているかもしれない。
  許可は、`deny`・`ask` に当たらず読めない層がどこかにあれば「判定できない」
- **層の優先順位**——下の層の `true` を、上の層の `false` が打ち消す
- **`deny`・`ask` は `allow` より強い**——どちらかに当たれば要対処
- **Claude 自身の `caffeinate -t` を、スリープ防止の根拠にしない**——`-it 300`・`-t300` のようにまとめた形と、
  `-w`（プロセスの終わりまで）も時限として数える。`-m`（ディスク）・`-u`（利用者の操作。既定 5 秒）だけの形は数えない
- **人が見る項目を、要対処が無くても毎回出す**
- **使用中で省かれた通知を失敗と数えない**——`--push-result` は「やり直す」（2）で返し、1 にしない。
  **知らない返り値とはラベルで分ける**（どちらも 2）
- **送信の要求を「届いた」と言わない**——`Mobile push requested` は人が見る（iPhone に届いたか）
- **知らない返り値を「良い」に混ぜない**——判定できない
- **何も書かない**——設定ファイルにも、台帳にも。**例外は `--since-last` の点検の記録だけ**（台帳の隣の 1 ファイル）。付けなければどこにも書かない
- **通知の 2 キーを、本体と同じ順に読む**（#822。`agentPushNotifEnabled` は `gi()`、`inputNeededNotifEnabled` は `N()`）——managed（`.d` を含む）・flag・local・project・user の層を上から、
  どの層にも無いときだけグローバル設定。**settings の層に値があれば、グローバル設定の値も読めなさも判定に使わない**。
  **どこにも無いことを「良い」にしない**——本体の既定はオフ（要対処）
- **非対話の起動で、通知の 2 項目を要対処にも判定できないにもしない**——人が見る 1 行（値を添える）。
  **対話の起動・変数が無い・ほかの値では今までどおり**（未設定・`false` は要対処、読めなければ判定できない）
- **`--since-last` で、終了コードを縮めた出力から決めない**——縮めた項目も数える。**縮めた要対処・判定できないの名前を落とさない**（cruise は終えるときに名指しして渡す）。
  **人が見るの `マージ前の判断の線` も、縮めたときに名前を落とさない**（#1242。`--absent` の再開のたびに古い線の名指しが渡るように）。**指紋が同じでない項目を縮めない**（中身・直し方・区分のどれかが変われば全文）。
  **読めない・形の違う記録で縮めない**——全文を出す。`--cruise --ledger` の無い `--since-last` は使い方の誤り（2）で、何も書かない
- **`--cruise` で、宣言した操作を点検から落とさない**——既定（か `--command`）に足す。フェンスの中の行は宣言にしない。
  **種類の違うフェンスの記号では閉じない**。**宣言の形に届かなかった行を黙って読み飛ばさない**（要対処）。
  **フェンスとコメントの読み方は、同じ `.claude/dev-loop.md` を読む cruise の `run-serial.py` と同じにする**（#759。`visible_lines` の docstring）
- **依存の取得経路で「良い」を出さない**（#996）——設定が無ければ要対処、読めなければ判定できない、見つかっても人が見る。
  **`--present` では出さない**（居る cruise の点検の結果を変えない）
- **`--cruise` で、止まりうる操作を「良い」と出した操作からも外さない**——settings の判定とは別の区分で全部出す
- **`--cruise` で、worktree の中からの起動を「良い」にしない**——判定できなければ「判定できない」
- **`--present` で、許可の項目を落とさない**——落とすのは不在に限る項目だけ
- **認証で、セッションの外の環境・変数が消される環境を「8 時間」とも「長期トークン」とも言わない**——判定できない
- **認証で、長期トークンより先に使われうる認証があるのに「長期トークン」と言わない**——人が見る
- **認証のトークンの値を出さない**——空かどうかしか見ない
- **認証で、この Bash の環境に長期トークンが無いことだけで「8 時間」と言わない**——起動した `claude`（最寄りの祖先）の環境の変数の名前を見る。
  そこに長期トークンより先に使われうる認証があれば人が見る
- **認証で、起動した `claude` の環境を読めない（`ps` の失敗・祖先に `claude` が無い・spare・環境が見えない）ときに「8 時間」と言わない**——判定できない。
  **`PATH=`・`HOME=` のどちらも見えない環境は「見えない」であって、空ではない**
- **起動した `claude` の環境の値と環境の文字列を出さない**——点検が使うのは変数の名前だけ（`launcher_auth_names`。失敗の理由の文にも入れない）。
  値を返すのは cruise の `child-cycle.py` に渡す `launcher_auth_env` だけで、返すのは認証の変数の値に限る（呼ぶ側が出さない。#785）
  **引数に書かれた `NAME=…` を環境と読まない**——`ps eww` の出力から `ps ww` の出力（引数まで）を前から外して切り出す
- **flag の層と認証は、同じ最寄りの祖先の `claude` を見る**——外側の `claude` は、このセッションのものではない
- **`--cruise` で台帳を渡さない・読めない（無い・名前の形が違う・壊れている）ときに、到達を通過と読まない**——判定できない。
  `--ledger` は `--cruise` と一緒にだけ受ける（2）
- **`--cruise` で、既定ブランチへの PR で走るワークフローが無い（`.github/workflows` に `.yml`・`.yaml` が 1 本も無い・`pull_request` を書いたものが無い）リポジトリを黙って通さない**（#2081）——
  「PR 側の CI が無いので、`merge-pr.py` はマージまで進めない」と名指す（不在は要対処・居る cruise は人が見る。読めなければ判定できない）。
  **コメントの中の `pull_request` は数えない。`on:` の細部（ブランチの絞り込み・`paths`）と組織の必須のワークフローは見ない**（「良い」と言うのは `pull_request` を書いたファイルがあるときだけで、走ることの保証ではない）
- **到達で、衝突・閉じた PR・判断待ちの印・`await`・`blocked`・取り下げ・取り残された行を「進む」にしない**——止まる。
  **`gh` が失敗した・`mergeable` が `MERGEABLE` でない・PR の番号が読めないときも「進む」にしない**——判定できない
- **到達で、止まる・判定できない依存先を辿る**——依存の依存が止まっても「始まらない」と言い、止まる元の番号を出す。
  **まとめの中の依存は待たない**（`ledger.py` の `next` と同じ）
- **マージの線を、線が無い・台帳の線が `止まる`（`.claude/dev-loop.md` より先に読む）・`不在の線:` や宣言が 2 本以上・
  フェンスの中の宣言・マージを利用者が打つ（`user_ops`）・配布の宣言で印が無い・カタログがあるのに配布の宣言が無いときに「効く」と言わない**。
  宣言もカタログも無ければ判定できない
- **居る cruise（`--present`）で、マージの承認待ちを要対処にしない**——人が見る
- **マージ前の判断の線で、古い値（`推奨で決めて起票`）を黙って通さない**（#1242）——不在の間にマージの線が効く（か判定できない）なら、新しい値があることと止まる場面を人が見る 1 行で出す。
  **新しい値・`止まる`・線が無い・居る cruise・マージの線が効かないときには出さない**（陽性対照）。**要対処にしない**（終了コードを変えない——古い値は利用者が選んだ値でもある）
- **台帳を書かない**——`ledger.py` から使うのは読む関数と定数だけ（`load`・`ledger_path`・`is_stranded`・`has_dist_mark`・`DIST_MERGE`・`DIST_MARK`・`LINES`）。
  **これらの意味を `ledger.py` で変えると、ここの到達も変わる**。**`note` は切って出す**（同じ `note` が依存する周の数だけ並ぶ）

守らない:

- **非対話の起動の見分けは `CLAUDE_CODE_ENTRYPOINT` だけを見る**——非対話の親から対話の `claude` を起こすと、子は親の `sdk-cli` を継ぐ（本体は `cli` 以外を書き換えない）ので非対話と読む。
  **`-p` のセッションからモバイル通知が届くか**（Remote Control につながるか）は確かめていない——だから「届かない」とは言わず、決め手にならないと言う
- **`--since-last` の「前回」は、最後に `--since-last` を付けて回した点検である**——付けずに回した点検は記録しない。縮めた項目の全文は前回の出力にある
  （再開の報告だけを読む利用者は、起動時の報告で全文を見ている前提）。記録を書くのは付けたとき 1 度だけで、並行に 2 つ回すと後に書いたほうが残る

- **許可の照合は近似である**——`Bash`・`Bash(*)`・`Bash(<前置き>:*)`・`Bash(<前置き> *)`・
  `Bash(<前置き>*)`・`Bash(<コマンド>)` の形だけを見る。**名指しのコマンドは引数つきで呼ばれるものとして
  照合する**——引数の無い `Bash(git push)` は `git push -u origin <ブランチ>` に当たらないので、覆っていない。**ハーネスの照合器が正**で、
  **auto モードの分類器が何を通すかは見ない**（`allow` の無いコマンドは、分類器が拒否しても
  答える人がいないので要対処にしている）
- **サーバから配られる managed settings**——ファイルに無いものは見えない
- **`managed-settings.d/` の重ね方**——名前順に後のものが勝つとしているのは慣例からの推定で、本体の文字列では確かめていない
- **グローバル設定のファイル名の接尾辞**——本体は `.claude<接尾辞>.json` で、接尾辞は認証の形で変わる
  （`-custom-oauth` など）。**接尾辞の無い `.claude.json` だけを見る**。本体が `.config.json` を選ぶ条件の
  うち、空のファイルを書き込み可能な権限で選ぶ分岐は写したが、それより前の分岐（`J()`）は読み切れていない
- **祖先の `claude` の `--allowedTools`・`--disallowedTools`・`--permission-mode`**——規則の出所だが読まない
- **`autoContinueAtUsageLimit: true` が十分であること**——本体は課金の種類とフラグでも自動継続を止める。
  `true` は必要条件で、「良い」はそれを満たしたことしか言わない。**実データにも、続かなかった形がある**（#454。
  `scripts/count-usage-limit-resumes.py` で数えた。件数は少ない）——待ちを張らなかった停止があり（理由は記録に残らない）、
  Claude Code が終わると待ちは消える。
  タイマーを保険に張るかは利用者が決める（`docs/plugins/dev-loop-cruise.md` の §5）
- **通知の 2 キーの読み方が本体の実行時の挙動と同じこと**（#822）——2.1.318 の本体の文字列で読んだだけで、`/config` を切り替えて点検と
  `PushNotification` の結果を比べる実走はしていない。**`--setting-sources` で絞った層**（本体は絞った層を読まない）・**project が user と同じファイル**のときの飛ばし方
  （同じ中身なので値は変わらず、出所の名前だけが違う）・**グローバル設定の値が本体の既定（`h0`）と同じとき**の落とし方（本体は既定と同じ値を返さずに呼ぶ側の既定へ落とす。`h0` の値は確かめていない）・
  **サーバの通知の設定**（settings に写す前の値）は見ない。**`inputNeededNotifEnabled` の「良い」は手元の値が `true` であることだけを言う**——
  送るかを決めるサーバの値は見えず、settings を手で書き換えた値はサーバへ送られていないことがある
- **macOS の managed preferences（plist）**——読まない
- **`caffeinate <コマンド>` の形**——コマンドが終われば防止も終わるが、`-t` の無い形として数える
- **`ask` の規則と `bypassPermissions` の組**——`bypassPermissions` でも `ask` は要対処にしている（確認が出るかは確かめていない。安全側）
- **submodule・`--separate-git-dir` の作業ツリー**——`--project` の既定の root を誤りうる。`--project` で渡す
- **`--settings` に JSON を直接渡した形と、パスに空白を含む形**——`ps` の出力からは正しく切れない。
  `--flag-settings` で渡す
- **macOS 以外のスリープ**——判定できないと出す
- **2.1.310 以外の版でキー名が同じであること**——`PushNotification` の返り値の文字列も同じ
- **起動した `claude` の環境は、起動したときのもの**——`ps eww` が見せるのはプロセスの起動時の環境で、本体が起動後に選び直した認証は見えない。
  **自分の環境に長期トークンがあれば、起動した `claude` の環境は見ない**（そこにだけ在る API キーの類は見えない）。
  **値に空白を含む変数**——空白で区切るので、値の中の `NAME=…` を変数と読みうる。**`ps eww` で環境を出さない OS**——判定できないと出す。
  **最寄りの `claude` が、このセッションを起動したプロセスであること**——cmux などで `claude` の間に別のプロセスが入っても辿るが、
  `claude` という名前の別のプログラムを挟んだ形は見分けない。**2.1.316 以外の版で Bash の環境から外すか**——確かめていない（外さなければ自分の環境で決まる）
- **iPhone に届いたこと**——`Mobile push requested` から先は見えない
- **分類器・ガードが実際にどの操作を止めるか**——試さない（副作用の無い試し方は別の Issue）。止まりうるとして全部並べるだけ
- **セッションが worktree 隔離にあること**——見ているのは cwd だけ。メインの作業ツリーにいても、後で `EnterWorktree` すれば隔離される
- **`.claude/dev-loop.md` の宣言の網羅**——宣言に無い操作は見えない
- **iPhone からの操作が使用中になるか**——本体からは読み切れていない（利用者の実測。#407）。だから手順は両方から離れる形にしてある
- **到達は見込みである**——関門・CI・利用上限・権限の拒否で止まる周は数えない（起動時には分からない）。
  **マージの線の照合**（ワークフロー・`CLAUDE.md`・周の差分）は見ない。**宣言が無くカタログも無いリポジトリで、マージが反映を起こすか**は見ない（判定できない）
- **判断待ちは印 `利用者の判断待ち:`（全角のコロンも）で始まる `note` だけを読む**——印の無い自由文（「P1 はマージ前に人間が判断」）は読まない。
  印を書くのは親（cruise `SKILL.md` §4 の 4）。**狭いパスの指摘があるのに印の無い PR は「進む」と出る**
- **版の取り合いは `.claude-plugin/plugin.json` を触る PR だけを見る**——ほかの版のファイル・版を上げない衝突は見ない。
  `gh pr view` の `files` が多くのファイルを触る PR で全件を返すかは確かめていない
- **積んだ周（stacked）**——到達に数えない（`ledger.py` の `next` と同じ）
- **`gh pr view` の値の形**——偽の `gh` で当てている。本物の値の形は 2026-10-31 に cruise #474 の台帳の写しで 1 度見ただけ
- **長期トークンが有効か（期限切れ・取り消し）・8 時間を超えて止まらないこと**——値を読まないので見えない（公開ページの測る表）
- **対話ログインの保存先（キーチェーン・`~/.claude/.credentials.json`）**——読まない。長期トークンも API キーの類も無ければ、
  セッションは対話ログインで起動したと見なす（ほかの出所——OAuth のファイル記述子・クラウドの事業者——は見ない）
"""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_COMMANDS = (
    "git push",
    "gh pr create",
    "gh pr merge",
    "gh pr comment",
    "gh issue create",
)
TIMEOUT_OK = ("60s", "5m", "10m")
NON_INTERACTIVE = ("sdk-cli", "sdk-ts", "sdk-py")  # 非対話の起動の CLAUDE_CODE_ENTRYPOINT（#635。docstring の「実測した前提」）
MANAGED_DEFAULTS = {
    "darwin": "/Library/Application Support/ClaudeCode/managed-settings.json",
    "linux": "/etc/claude-code/managed-settings.json",
}

GOOD, ACTION, UNKNOWN, HUMAN = "良い", "要対処", "判定できない", "人が見る"
RETRY = "やり直す"  # --push-result だけが使う。原因は分かっていて、送り直せば済む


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


SESSION_LAYERS = ("user", "flag", "managed", "managed.d")  # 本体の EM() が読む層
MANAGED_LAYERS = ("managed", "managed.d")


def effective(stack, key, only=None):
    """いちばん上の層の値。(値, 層の名前) か、未設定なら (None, None)。

    **値を見つける前に読めない層を通ったら (`Unreadable`, 層の名前)**——その層が値を
    上書きしているかもしれないので、下の層の値を「良い」の根拠にしない。
    `only` を渡せば、その名前の層だけを見る。"""
    for name, _path, data in reversed(stack):
        if only is not None and name not in only:
            continue
        if isinstance(data, Unreadable):
            return data, name
        if isinstance(data, dict) and key in data:
            return data[key], name
    return None, None


def perm_value(stack, key):
    """`permissions.<key>` について `effective()` と同じこと。"""
    for name, _path, data in reversed(stack):
        if isinstance(data, Unreadable):
            return data, name
        perms = data.get("permissions") if isinstance(data, dict) else None
        if isinstance(perms, dict) and key in perms:
            return perms[key], name
    return None, None


def unknown_item(label, value, layer):
    return (UNKNOWN, label, f"{layer} の層 {value.path} を読めなかった（{value.reason}）——上書きされているかもしれない", "")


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


def check_auto_continue(stack):
    value, layer = effective(stack, "autoContinueAtUsageLimit", SESSION_LAYERS)
    label = "自動継続（autoContinueAtUsageLimit）"
    if isinstance(value, Unreadable):
        return [unknown_item(label, value, layer)]
    if value is True:
        return [(GOOD, label, f"true（{layer}）", "")]
    shown = "未設定（既定は条件で変わる）" if layer is None else f"{json.dumps(value)}（{layer}）"
    return [(ACTION, label, shown,
             'user の settings に "autoContinueAtUsageLimit": true を書く'
             '（/config の「Continue automatically at usage limit」。project・local では効かない）')]


def check_question_timeout(stack):
    value, layer = effective(stack, "askUserQuestionTimeout", SESSION_LAYERS)
    label = "質問の待ち（askUserQuestionTimeout）"
    if isinstance(value, Unreadable):
        return [unknown_item(label, value, layer)]
    if value in TIMEOUT_OK:
        return [(GOOD, label, f"{value}（{layer}）", "")]
    shown = "未設定（既定は never）" if layer is None else f"{json.dumps(value)}（{layer}）"
    return [(ACTION, label, shown,
             'user の settings に "askUserQuestionTimeout": "10m" などを書く（60s / 5m / 10m。project・local では効かない）'
             '——never だと質問で止まり続ける')]


def global_config_path(home, env):
    """本体の y_() の写し: `<設定のディレクトリ>/.config.json` が在って空でなければそれ、
    無ければ `$CLAUDE_CONFIG_DIR/.claude.json`（置いていなければ `~/.claude.json`）。接尾辞は見ない（docstring）。"""
    legacy = (Path(env["CLAUDE_CONFIG_DIR"]).expanduser() if env.get("CLAUDE_CONFIG_DIR") else home) / ".claude.json"
    candidate = config_dir(home, env) / ".config.json"
    try:
        st = candidate.stat()
    except OSError:
        return legacy
    if stat.S_ISREG(st.st_mode) and (st.st_size > 0 or (st.st_mode & 0o222 and not legacy.exists())):
        return candidate
    return legacy


def non_interactive(env):
    """非対話の起動（`-p` など）なら `CLAUDE_CODE_ENTRYPOINT` の値、そうでなければ None（#635）。
    本体は起動時にこの変数を、非対話なら `sdk-cli`・対話なら `cli` に置く（docstring の「実測した前提」）。"""
    value = env.get("CLAUDE_CODE_ENTRYPOINT", "")
    return value if value in NON_INTERACTIVE else None


NOTIF_KEYS = (("agentPushNotifEnabled", "Push when Claude decides"),
              ("inputNeededNotifEnabled", "Push when actions required"))


def notification_value(stack, home, env, key):
    """本体の gi()・N() の写し（2.1.318。docstring の「実測した前提」）: settings の層を上から見て最初の値、
    どの層にも無ければグローバル設定の値。(値, 出所) を返す——値は `Unreadable` のことがあり、
    どこにも無ければ (None, None)。**settings の層に値があれば、グローバル設定は読まない。**"""
    value, layer = effective(stack, key)
    if layer is not None:
        return value, layer
    path = global_config_path(home, env)
    data = read_json(path)
    if isinstance(data, Unreadable):
        return data, f"グローバル設定 {path}"
    if isinstance(data, dict) and key in data:
        return data[key], f"グローバル設定 {path}"
    return None, None


def check_notifications(stack, home, env=None):
    env = os.environ if env is None else env
    found = [(key, ui, *notification_value(stack, home, env, key)) for key, ui in NOTIF_KEYS]
    entry = non_interactive(env)
    if entry:
        # 非対話の起動では、通知の設定は人を呼ぶ経路の決め手にならない——要対処にも判定できないにもせず、1 行で言う（#635）
        shown = "・".join(f"{key}: " + ("未設定" if source is None else
                                       f"{source} を読めなかった: {value.reason}" if isinstance(value, Unreadable) else
                                       f"{json.dumps(value)}（{source}）")
                         for key, _ui, value, source in found)
        return [(HUMAN, "通知", f"非対話の起動（CLAUDE_CODE_ENTRYPOINT={entry}。-p など）——通知の設定は人を呼ぶ経路の決め手にならない（{shown}）",
                 "人を呼ぶ経路は起動した側で用意する（外側のループの見張り・Issue のコメントなど）。"
                 "-p のセッションからモバイル通知が届くかは確かめていない")]
    items = []
    for key, ui, value, source in found:
        label = f"通知（{key}）"
        if isinstance(value, Unreadable):
            # settings の層なら、その層が値を上書きしているかもしれない。グローバル設定なら、値がそこにあるかもしれない
            where = source if source.startswith("グローバル設定") else f"{source} の層 {value.path}"
            items.append((UNKNOWN, label, f"{where} を読めなかった（{value.reason}）", ""))
        elif value is True:
            items.append((GOOD, label, f"true（{source}）", ""))
        else:
            shown = ("未設定（settings の層にもグローバル設定にも無い——本体の既定はオフ）" if source is None
                     else f"{json.dumps(value)}（{source}）")
            items.append((ACTION, label, shown, f"/config の「{ui}」をオンにする（user の settings に書かれる）"))
    return items


def parse_pmset_custom(text):
    """{電源の名前: sleep の分}。"""
    out, source = {}, None
    for line in text.splitlines():
        if line and not line.startswith(" ") and line.rstrip().endswith(":"):
            source = line.rstrip()[:-1]
            continue
        m = re.match(r"^\s*sleep\s+(\d+)", line)
        if m and source:
            out[source] = int(m.group(1))
    return out


def timed_caffeinate(argv):
    """`-t`（時間）か `-w`（プロセスの終わりまで）を持つか。`-it 300`・`-t300` のようにまとめた形も見る。"""
    for arg in argv[1:]:
        if not arg.startswith("-"):
            if arg.isdigit():
                continue  # -t・-w の値
            return False  # ここから先は caffeinate が走らせるコマンド
        if re.fullmatch(r"-[dimsutw]*[tw][dimsutw]*\d*", arg):
            return True
    return False


def prevents_idle_sleep(argv):
    """system の idle sleep を防ぐか——`-i`・`-d`・`-s` を持つか、アサーションのフラグが 1 つも無い
    （`man caffeinate`: 無ければ idle sleep を防ぐ）。`-m`（ディスク）・`-u`（利用者の操作）だけなら防がない。"""
    flags = ""
    for arg in argv[1:]:
        if not arg.startswith("-"):
            if arg.isdigit():
                continue
            break
        flags += re.sub(r"\d", "", arg[1:])
    assertions = set(flags) & set("dimsu")
    return not assertions or bool(assertions & set("ids"))


def long_lived_caffeinate(ps_text):
    """`-t`・`-w` の無い、idle sleep を防ぐ caffeinate のコマンド行。"""
    found = []
    for line in ps_text.splitlines():
        argv = line.split()
        if (argv and Path(argv[0]).name == "caffeinate" and not timed_caffeinate(argv)
                and prevents_idle_sleep(argv)):
            found.append(line.strip())
    return found


def check_sleep(platform):
    label = "スリープ"
    if platform != "darwin":
        return [(UNKNOWN, label, f"{platform} のスリープは点検しない（macOS だけ）", "")]
    ok_custom, custom = run(["pmset", "-g", "custom"])
    ok_batt, batt = run(["pmset", "-g", "batt"])
    ok_ps, ps_text = run(["ps", "-axo", "command="])
    if not (ok_custom and ok_batt and ok_ps):
        return [(UNKNOWN, label, "pmset か ps を読めなかった", "")]
    m = re.search(r"Now drawing from '([^']+)'", batt)
    sleeps = parse_pmset_custom(custom)
    if not m or m.group(1) not in sleeps:
        return [(UNKNOWN, label, "いまの電源の sleep を pmset から読めなかった", "")]
    source, minutes = m.group(1), sleeps[m.group(1)]
    if minutes == 0:
        return [(GOOD, label, f"{source} の sleep が 0（スリープしない）", "")]
    keep = long_lived_caffeinate(ps_text)
    if keep:
        return [(GOOD, label, f"-t の無い caffeinate が在る（{keep[0][:60]}）", "")]
    return [(ACTION, label,
             f"{source} の sleep が {minutes} 分で、-t の無い caffeinate が無い"
             "（Claude 自身の caffeinate -t 300 は作業中しか張られない）",
             "別の端末で `caffeinate -i` を回しておく（または `sudo pmset -c sleep 0`）")]


LAUNCHER = Path(__file__).resolve().parent / "launch-with-long-token.sh"
TOKEN_PAGE = "https://hdknr.github.io/claude-code-setup/usage/cruise-long-lived-token/"
AHEAD_OF_TOKEN = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY")  # 長期トークンより先に使われうる（docstring）


def truthy(value):
    return value is not None and str(value).strip().lower() in ("1", "true", "yes", "on")


def env_scrubbed(env):
    """本体の写し: 子の環境から認証の変数を消すか。`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` が真、
    または `GITHUB_ACTIONS` が真で前者が偽（`0` `false` `no` `off`）でない。"""
    scrub = env.get("CLAUDE_CODE_SUBPROCESS_ENV_SCRUB")
    off = scrub is not None and str(scrub).strip().lower() in ("0", "false", "no", "off")
    return truthy(scrub) or (truthy(env.get("GITHUB_ACTIONS")) and not off)


AUTH_NAMES = AHEAD_OF_TOKEN + ("CLAUDE_CODE_OAUTH_TOKEN",)
ENV_SEEN = ("PATH=", "HOME=")  # 環境が見えている印——見えなければ「無い」と読まない


def launcher_auth_names(pid=None):
    """最寄りの祖先の `claude`（このセッションを起動したプロセス）の環境で、値が空でない認証の変数の名前（#584）。
    (frozenset or None, 失敗の理由 or None)。**値は返さない**——読み方は `launcher_auth_env` にあり、ここは名前だけを返す。"""
    found, why = launcher_auth_env(pid)
    return (None if found is None else frozenset(found)), why


def launcher_auth_env(pid=None):
    """最寄りの祖先の `claude` の環境の、値が空でない認証の変数（`AUTH_NAMES` だけ）。(dict or None, 失敗の理由 or None)。
    **値を返すのは、子に渡すため**（cruise の `child-cycle.py`。#785）——呼ぶ側は値を出力・記録・例外に入れない。
    失敗の理由の文には環境の文字列を入れない。
    環境は `ps eww` の出力から、引数だけの `ps ww` の出力を前から外して切り出す——引数に書かれた `NAME=…` を環境と読まない。"""
    cpid, argv, why = nearest_claude(pid)
    if why:
        return None, why
    if cpid is None:
        return None, "祖先に claude のプロセスが見つからなかった"
    if "--bg-spare" in argv:
        return None, f"最寄りの claude（pid {cpid}）は spare から引き継いだセッションで、起動した環境とは限らない"
    ok_bare, bare = run(["ps", "ww", "-o", "command=", "-p", str(cpid)])
    ok_full, full = run(["ps", "eww", "-o", "command=", "-p", str(cpid)])
    bare, full = bare.rstrip("\n"), full.rstrip("\n")
    if not (ok_bare and ok_full) or not bare.strip() or not full.startswith(bare):
        return None, f"ps が claude（pid {cpid}）の環境を読めなかった"
    words = full[len(bare):].split()
    if not any(w.startswith(ENV_SEEN) for w in words):
        return None, f"claude（pid {cpid}）の環境が見えなかった（ほかの利用者のプロセス・OS の制限など）"
    return {n: v for n, _, v in (w.partition("=") for w in words) if n in AUTH_NAMES and v}, None


def check_auth(stack, env, present=False, ancestor=None):
    """認証の方式（#584）。**値は出さない**——空かどうかだけを見る。
    居る（`present`）なら、8 時間のトークンは要対処ではなく人が見る——居れば `/login` で戻れる。
    自分の環境に長期トークンが無ければ、起動した claude の環境（`ancestor`。既定は `launcher_auth_names`）を見る
    ——Claude Code 2.1.316 は起動時の `CLAUDE_CODE_OAUTH_TOKEN` を Bash の環境から外す（docstring）。"""
    label = "認証"
    if env.get("CLAUDECODE") != "1":
        return [(UNKNOWN, label, "Claude Code のセッションの外で回している——セッションがどの認証で起動したかは、その中でしか見えない",
                 "cruise のセッションの中（Bash）で回す")]
    if env_scrubbed(env):
        return [(UNKNOWN, label, "子の環境から認証の変数が消される設定（CLAUDE_CODE_SUBPROCESS_ENV_SCRUB／GITHUB_ACTIONS）——ここからは見えない",
                 "/status の認証の行で見る")]
    ahead = [name for name in AHEAD_OF_TOKEN if str(env.get(name) or "").strip()]
    helper, layer = effective(stack, "apiKeyHelper")
    if isinstance(helper, Unreadable):
        return [unknown_item(label, helper, layer)]
    if helper is not None:
        ahead.append(f"apiKeyHelper（{layer}）")
    if ahead:
        return [(HUMAN, label, ", ".join(ahead) + " がある——長期トークン・対話ログインより先に使われうる",
                 f"どれで認証しているかを /status で見る。長期トークンで回すなら、外して起動口で起動し直す: bash {LAUNCHER}")]
    token_fix = ("長期トークンでは claude.ai のコネクタ・claude.ai から届くスキル・Remote Control・Claude in Chrome が使えない（エラーは出ず黙って無い）"
                 f"——2.1.316 で実測。通知は判定できていない（表: {TOKEN_PAGE}）")
    if str(env.get("CLAUDE_CODE_OAUTH_TOKEN") or "").strip():
        return [(GOOD, label, "長期トークン（CLAUDE_CODE_OAUTH_TOKEN）で起動している——対話ログインの 8 時間のトークンではない",
                 token_fix)]
    names, why = (ancestor or launcher_auth_names)()
    if why is not None:
        return [(UNKNOWN, label, "この Bash の環境に CLAUDE_CODE_OAUTH_TOKEN が無く、起動した claude の環境も読めなかった"
                 f"（{why}）——Claude Code は起動時のトークンを Bash の環境から外すので、Bash の環境だけでは決めない",
                 "/status の認証の行で見る")]
    names = names or frozenset()
    ahead = [name for name in AHEAD_OF_TOKEN if name in names]
    if ahead:
        return [(HUMAN, label, ", ".join(ahead) + " が起動した claude の環境にある——長期トークン・対話ログインより先に使われうる",
                 f"どれで認証しているかを /status で見る。長期トークンで回すなら、外して起動口で起動し直す: bash {LAUNCHER}")]
    if "CLAUDE_CODE_OAUTH_TOKEN" in names:
        return [(GOOD, label, "長期トークン（起動した claude の環境の CLAUDE_CODE_OAUTH_TOKEN）で起動している"
                 "——対話ログインの 8 時間のトークンではない（この Bash の環境には渡っていない）", token_fix)]
    return [(HUMAN if present else ACTION, label,
             "対話ログインの OAuth で起動している（起動した claude の環境にも CLAUDE_CODE_OAUTH_TOKEN が無い）"
             "——アクセストークンは 8 時間で切れ、更新に失敗すると 401 で止まる",
             f"長期トークンで回すなら: このセッションを終え、Claude Code の外の端末で bash {LAUNCHER} \"/dev-loop:cruise <親> [--absent]\" と打って起動し直す"
             "（キーチェーンに未登録なら、別のタブで claude setup-token を走らせ、その場の入力に表示されたトークンを貼る——登録してから起動する。"
             f"入れ替えるだけなら --store-token。版を含まない短い起動口は bash {LAUNCHER} --install-launcher で置く。入れ方: {TOKEN_PAGE}）")]


def human_items(stack):
    rc, layer = effective(stack, "remoteControlAtStartup")
    if isinstance(rc, Unreadable):
        rc_shown = f"remoteControlAtStartup: {layer} の層を読めなかった"
    else:
        rc_shown = f"remoteControlAtStartup: {json.dumps(rc)}（{layer}）" if layer else "remoteControlAtStartup: 未設定"
    return [
        (HUMAN, "モバイルの登録", "/config の通知の欄に「No mobile registered」が出ていないか",
         "通知の試験で届くかを見る（SKILL.md の環境点検の項。返り値は --push-result で判定）"),
        (HUMAN, "Remote Control", f"いまのセッションが繋がっているか（{rc_shown}）",
         "作業中のセッションで /remote-control——claude rc の待ち受けは別のセッションを起こす。"
         "iPhone から 1 行送って、このセッションに届くかを見る"),
        (HUMAN, "電源と蓋", "蓋を閉じない・電源を AC のまま保つ（pmset の値は電源ごと）", ""),
    ]


PUSH_RESULTS = (  # (返り値に含まれる文字列, 判定, 原因, 対処)。判定の順は本体の PushNotification と同じ
    ("mobile push is disabled in /config", ACTION,
     "「Push when Claude decides」（agentPushNotifEnabled）がオフ", "/config でオン"),
    ("this terminal is active", RETRY,
     "使用中と判定された（端末のフォーカスが分かればそれだけで決まり、分からなければ最後の操作から 60 秒以内）",
     "失敗ではない。遅らせて、端末を前面から外し（別のアプリを前面に）、端末にも iPhone にも触らずに送り直す"),
    ("Remote Control inactive", ACTION,
     "いまのセッションが Remote Control につながっていない", "作業中のセッションで /remote-control"),
    ("Mobile push requested", HUMAN,
     "要求しただけ——届いたかはサーバと iPhone で決まる",
     "iPhone に届いたか。届かなければ iPhone の通知の許可・集中モード・アカウントと組織"),
)


def check_push_result(text):
    for needle, status, cause, fix in PUSH_RESULTS:
        if needle in text:
            return [(status, "通知の試験", cause, fix)]
    return [(UNKNOWN, "通知の試験", f"知らない返り値: {text!r}",
             "送り直さない——PushNotification の返り値を言い換えずにそのまま渡し直す。それでも知らないなら版が違う")]


def report_push(items, out=None):
    out = out or sys.stdout
    for status, label, detail, fix in items:
        print(f"[{status}] {label}: {detail}", file=out)
        print(f"        → {fix}", file=out)
    return exit_code(items)


def exit_code(items):
    statuses = {s for s, *_ in items}
    if ACTION in statuses:
        return 1
    if UNKNOWN in statuses or RETRY in statuses:
        return 2
    return 0


DECLARE = re.compile(r"^cruise の操作:(.*)$")
# 宣言の形に届かなかった行（字下げ・箇条書き・引用・全角コロン）——黙って読み飛ばさずに要対処にする
NEAR = re.compile(r"^\s*(?:(?:[-*+>]|\d+[.)])\s*)*cruise\s*の\s*操作")
# コードブロック（フェンス）とコメントの読み方は `../../cruise/scripts/run-serial.py` の `declared_lines` の写し（同じ `.claude/dev-loop.md` を読む）。
# 3 つの写し（ここ・run-serial.py・parent-issue.py）は、リポジトリの `scripts/test-fence-copies.py` が同じ試料の表で突き合わせる（#759）
NEWLINE = re.compile(r"\r\n|\r|\n")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
COMMENT_BLOCK = re.compile(r"(?: {0,3}(?:[-*+]|[0-9]{1,9}[.)])[ \t]+| {0,3}>[ \t]?)* {0,3}<!--")  # 行頭（空白 3 つまで・リストや引用の印の直後）で始まるコメント。それ以外は段落の中のコメント（#758）


def closes(line, char, width):
    """フェンスの閉じ行か（CommonMark）: 字下げは空白 3 つまで（タブは 4 桁に数えるので、タブの字下げでは閉じない）、
    開いた印と同じ文字を同じ数以上、後ろには空白とタブだけ（全角の空白などは置けない）。"""
    body = line.lstrip(" ")
    if len(line) - len(body) > 3:
        return False
    run = len(body) - len(body.lstrip(char))
    return run >= width and not body[run:].strip(" \t")


def opens(line):
    """フェンスの開き行か（CommonMark）。開くなら (印の文字, 数)。`` ` `` の印の後ろ（情報文字列）に `` ` `` があれば開かない（インラインコード）。"""
    opened = FENCE.match(line)
    if not opened:
        return None
    mark = opened.group(1)
    if mark[0] == "`" and "`" in line[opened.end():]:
        return None
    return mark[0], len(mark)


def visible_lines(text):
    """フェンスの中と HTML コメントの中を除いた行（宣言として読む行。コメントは外した残り）。`.claude/dev-loop.md` の宣言はどれもこれで読む。
    行は改行（`\n`・`\r\n`・`\r`）でだけ分ける（`str.splitlines` は `\x0b`・`\x0c` などでも分ける）。開き行は元の行で見る
    （コメントを外した残りで見ない）——開き行の後ろの `<!--` は情報文字列。段落の中で始まって閉じないコメントは、開き行で終わる
    （CommonMark ではフェンスが段落を割り込む。段落の中かの決め方は run-serial.py の `declared_lines` と同じ）。BOM は読む側（`read_dev_loop_md`）が 1 つ外す。"""
    fence, comment, inline = None, False, False
    for line in NEWLINE.split(text):
        if fence:
            if closes(line, *fence):
                fence = None
            continue
        opened = None if comment and not inline else opens(line)
        if opened:
            fence, comment = opened, False
            continue
        kept, rest, started = "", line, comment
        while rest:
            if comment:
                close = rest.find("-->")
                if close < 0:
                    rest = ""
                else:
                    comment, rest = False, rest[close + 3:]
            else:
                start = rest.find("<!--")
                if start < 0:
                    kept, rest = kept + rest, ""
                else:
                    kept, comment, rest = kept + rest[:start], True, rest[start + 4:]
                    inline = inline if started else not COMMENT_BLOCK.match(line)  # 開き直しは、行が始まったときのコメントの種類を継ぐ
        yield kept


def read_dev_loop_md(project):
    """`.claude/dev-loop.md` の本文。無ければ空。読めなければ例外（OSError・UnicodeDecodeError）。"""
    try:
        return (Path(project) / ".claude" / "dev-loop.md").read_text(encoding="utf-8-sig")  # BOM を行頭に残さない
    except FileNotFoundError:
        return ""


def declared_commands(project):
    """`.claude/dev-loop.md` の `cruise の操作:` の行。(コマンドの一覧, 項目の一覧)。"""
    path = Path(project) / ".claude" / "dev-loop.md"
    label = "周で使う操作の宣言"
    try:
        text = read_dev_loop_md(project)
    except (OSError, UnicodeDecodeError) as exc:
        return [], [(UNKNOWN, label, f"{path} を読めなかった（{exc}）——宣言した操作を点検できない", "")]
    commands, empty, broken = [], 0, 0
    for line in visible_lines(text):
        m = DECLARE.match(line)
        if not m:
            broken += bool(NEAR.match(line))
            continue
        value = m.group(1).strip()
        if not value:
            empty += 1
        elif value not in commands:
            commands.append(value)
    items = []
    if broken:
        items.append((ACTION, label, f"{path} に書式の崩れた `cruise の操作` の行が {broken} 本ある——読まなかった",
                      "行頭から半角のコロンで `cruise の操作: <コマンド>` と書く（字下げ・箇条書き・全角コロンにしない）"))
    if empty:
        items.append((ACTION, label, f"{path} に値の無い `cruise の操作:` の行が {empty} 本ある",
                      "1 行に 1 コマンドを書く（例: `cruise の操作: gh workflow run infra-apply.yml`）"))
    if commands:
        items.append((GOOD, label, f"{path} から {len(commands)} 件: " + ", ".join(f"`{c}`" for c in commands), ""))
    else:
        items.append((HUMAN, label, f"{path} に `cruise の操作:` の行が無い——既定の操作だけを見た",
                      "本番反映の口など、周で打つ操作を `cruise の操作: <コマンド>` で 1 行 1 コマンド宣言する"))
    return commands, items


def stoppable_items(commands):
    return [(HUMAN, "止まりうる操作",
             "自動モードの分類器と worktree 隔離のガードは settings に現れない——上で良いと出た操作も止まりうる: "
             + ", ".join(f"`{c}`" for c in commands),
             "操作ごとに (a) 許可を足す（/permissions・update-config）(b) その操作だけ利用者が打つ（ledger.py user-ops）"
             "(c) その周を cruise の外に出す、を利用者が選ぶ")]


def parent_location(cwd=None):
    label = "親の起動場所"
    try:
        proc = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir"],
                              cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:
        return [(UNKNOWN, label, f"git を起動できなかった（{exc}）", "")]
    lines = proc.stdout.split("\n")[:2] if proc.returncode == 0 else []
    if len(lines) != 2 or not all(lines):
        return [(UNKNOWN, label, "git で worktree の中かを判定できなかった", "")]
    git_dir, common = (Path(x) for x in lines)
    if git_dir != common:
        return [(ACTION, label, f"worktree の中から起動している（{git_dir}）——別の worktree・別のリポジトリへの操作が"
                 "隔離のガードに拒まれうる",
                 f"メインの作業ツリー（{common.parent if common.name == '.git' else common}）で、worktree に入らずに起動し直す")]
    return [(GOOD, label, "worktree の外（メインの作業ツリー）", "")]


PR_CI = "PR 側の CI"
PR_TRIGGER = re.compile(r"\bpull_request(?:_target)?\b")


def pr_ci_items(project, present=False):
    """既定ブランチへの PR で走るワークフローがあるか（#2081）。**ファイルを読むだけ**で、`on:` の条件の細部（ブランチの絞り込み・`paths`）や
    組織の必須のワークフローは見ない——見つからない・読めないときに、「PR 側の CI が無いのでマージまで進めない」と名指す。

    `merge-pr.py` は検査が 0 本の PR を通過と読まず、ワークフローが 1 本も定義されていなければ、0 本のまま 60 秒で 5 で止まる。居る cruise でも同じ（マージは利用者が決める）。"""
    wf = Path(project) / ".github" / "workflows"
    why = "PR 側の CI が無いので、merge-pr.py はマージまで進めず 5 で止まる（検査が 0 本の PR を通過と読まない）"
    fix = "CI を足すか、マージを利用者が決める周として回す（CI の無いリポジトリでマージしてよいかは線に書かれていない）"
    try:
        files = sorted(f for f in wf.iterdir() if f.suffix in (".yml", ".yaml")) if wf.is_dir() else []
        texts = [(f.name, f.read_text(encoding="utf-8")) for f in files]
    except (OSError, UnicodeDecodeError) as exc:
        return [(UNKNOWN, PR_CI, f".github/workflows を読めなかった（{exc}）——PR で走るワークフローがあるか見ていない", "")]
    kind = HUMAN if present else ACTION
    if not files:
        return [(kind, PR_CI, f"ワークフローが 1 本も無い（.github/workflows）——{why}", fix)]
    hits = [n for n, t in texts if any(PR_TRIGGER.search(line.split("#", 1)[0]) for line in t.splitlines())]
    if not hits:
        return [(kind, PR_CI, f"既定ブランチへの PR で走るワークフローが見つからない（pull_request を書いたものが無い。{len(files)} 本を見た）——{why}", fix)]
    return [(GOOD, PR_CI, f"pull_request を書いたワークフローがある: {', '.join(hits[:3])}"
             "（走る条件・ブランチの絞り込みは見ていない）", "")]


# ---- cruise の到達できる範囲（#490）----
REACH = "到達"
REACH_SUMMARY = "到達できる範囲"
MERGE_LINE = "マージの線"
DECISION_LINE = "マージ前の判断の線"  # 到達の項目の名前（#1242）
DECISION_KEY = "マージ前の判断"  # 台帳の確かめた線の項目（ledger.py の LINES の鍵）
DECISION_OLD, DECISION_NEW = "推奨で決めて起票", "推奨で決めて起票（後退・未達を含む）"
NAMED_HUMAN = (DECISION_LINE,)  # --since-last で縮めても名前を出す人が見るの項目（#1242）
JUDGE_MARKS = ("利用者の判断待ち:", "利用者の判断待ち：")  # `note` の先頭の印。found-lines.md が blocked の行に書く印と同じ語（cruise SKILL.md §4 の 4）
ABSENT_MERGE = re.compile(r"^不在の線:\s*マージ\s*=(.*)$")
REFLECT = re.compile(r"^マージの反映:(.*)$")
REFLECT_DOCS, REFLECT_DIST = "ドキュメントのみ", "ドキュメントとプラグインの配布"
CATALOG = (".claude-plugin", "marketplace.json")
MERGE_OPS = ("gh pr merge", "merge-pr.py")  # user_ops にあれば、マージは利用者が打つ（周は await で止まる）
PLUGIN_MANIFEST = ".claude-plugin/plugin.json"
PR_NUMBER = re.compile(r"#?([1-9][0-9]*)")
IN_PROGRESS = ("impl", "gate", "pr")
KIND_STATUS = {"merge": GOOD, "user": HUMAN, "stop": ACTION, "unknown": UNKNOWN}
KIND_ORDER = ("stop", "unknown", "user", "merge")  # 依存先のうち、先に挙げる側
NOTE_WIDTH = 80  # note を出すときの長さ（依存する周が多いと同じ note が並ぶ）


def clip(text, width=NOTE_WIDTH):
    text = " ".join(text.split())
    return text if len(text) <= width else text[:width] + "…"


def ledger_module():
    """同じ場所の `ledger.py`（台帳の読み方・場所・印の読み方を 2 箇所に置かない）。"""
    spec = importlib.util.spec_from_file_location("cruise_ledger", Path(__file__).resolve().parent / "ledger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DEPENDENCY_PATH = "依存の取得経路"
DEPS_SKIP_DIRS = ("node_modules", "vendor", "venv", "__pycache__")
JUDGED_ECOSYSTEMS = {"npm": "npm 系", "python": "Python"}
# (生態系, ファイル名の glob, 行の正規表現, 意味)。docstring の「依存の取得経路」の表と同じ順
DEPS_GUARDS = (
    ("npm", ".npmrc", r"^\s*registry\s*=\s*(?![\"']?https?://registry\.npmjs\.org/?[\"']?\s*$)\S", "レジストリのプロキシ（registry）"),
    ("npm", ".npmrc", r"^\s*ignore-scripts\s*=\s*true\s*$", "インストールスクリプトを止める（ignore-scripts）"),
    ("npm", ".npmrc", r"^\s*before\s*=\s*\S", "公開日の上限（before）"),
    ("npm", ".yarnrc.yml", r"^\s*npmRegistryServer\s*:\s*(?![\"']?https?://registry\.(?:npmjs\.org|yarnpkg\.com)/?[\"']?\s*$)\S",
     "レジストリのプロキシ（npmRegistryServer）"),
    ("npm", ".yarnrc.yml", r"^\s*enableScripts\s*:\s*false\b", "インストールスクリプトを止める（enableScripts）"),
    ("npm", ".yarnrc.yml", r"^\s*npmMinimalAgeGate\s*:", "公開日の下限（npmMinimalAgeGate）"),
    ("npm", "pnpm-workspace.yaml", r"^\s*minimumReleaseAge\s*:", "公開日の下限（minimumReleaseAge）"),
    ("npm", "bunfig.toml", r"^\s*registry\s*=\s*(?![\"']?https?://registry\.npmjs\.org/?[\"']?\s*$)\S", "レジストリのプロキシ（bunfig.toml）"),
    ("npm", "bunfig.toml", r"^\s*minimumReleaseAge\s*=", "公開日の下限（bunfig.toml）"),
    ("python", "pyproject.toml", r"^\s*exclude-newer\s*=", "公開日の上限（exclude-newer）"),
    ("python", "pyproject.toml", r"^\s*index-url\s*=\s*(?![\"']?https?://pypi\.org/simple/?[\"']?\s*$)\S", "レジストリのプロキシ（pyproject.toml の index-url）"),
    ("python", "uv.toml", r"^\s*exclude-newer\s*=", "公開日の上限（exclude-newer）"),
    ("python", "uv.toml", r"^\s*index-url\s*=\s*(?![\"']?https?://pypi\.org/simple/?[\"']?\s*$)\S", "レジストリのプロキシ（uv.toml の index-url）"),
    ("python", "requirements*.txt", r"^\s*(?:--index-url|-i)(?:\s+|=)(?!https?://pypi\.org/simple/?\s*$)\S", "レジストリのプロキシ（requirements の --index-url）"),
)


def deps_module():
    """同じ場所の `check-deps-declared.py`（依存のファイルの一覧を 2 箇所に置かない。#996）。"""
    spec = importlib.util.spec_from_file_location("check_deps_declared", Path(__file__).resolve().parent / "check-deps-declared.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def dependency_dirs(project):
    """{生態系: {ディレクトリ}} と、走査で失敗したパスの一覧。"""
    ecosystem_of = deps_module().ecosystem_of
    found, errors = {}, []
    for top, dirs, names in os.walk(project, onerror=lambda e: errors.append(f"{e.filename}: {e.strerror}")):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in DEPS_SKIP_DIRS)
        for name in names:
            eco = ecosystem_of((Path(top) / name).relative_to(project).as_posix())
            if eco and eco != "取得経路の設定":
                found.setdefault(eco, set()).add(Path(top))
    return found, errors


def guards_in(directory, eco):
    """そのディレクトリの取得経路の設定。(見つけた意味の一覧, 読めなかったものの一覧)。"""
    hits, errors = [], []
    for g_eco, pattern, line_re, meaning in DEPS_GUARDS:
        if g_eco != eco:
            continue
        for path in sorted(directory.glob(pattern)):
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as e:
                errors.append(f"{path}: {e}")
                continue
            if any(re.search(line_re, line) for line in text.splitlines()):
                hits.append(f"{meaning}（{path.name}）")
    return hits, errors


def check_dependency_path(project):
    """依存の取得経路（#996）。**「良い」は出さない**——docstring の「依存の取得経路」。"""
    project = Path(project)
    found, walk_errors = dependency_dirs(project)
    items = []
    if walk_errors and found:
        # 依存の定義が見つかったプロジェクトだけ——見えなかった場所に別の依存の定義がありうる。無ければ出さない（終了コードを変えない）
        items.append((UNKNOWN, DEPENDENCY_PATH, "走査できなかった場所がある: " + "; ".join(walk_errors[:3]), ""))
    for eco, label in JUDGED_ECOSYSTEMS.items():
        dirs = sorted(found.get(eco, ()))
        if not dirs:
            continue
        name = f"{DEPENDENCY_PATH}（{label}）"
        root_hits, errors = guards_in(project, eco)
        lacking, seen = [], set(root_hits)
        for d in dirs:
            hits, errs = ([], []) if d == project else guards_in(d, eco)
            errors += errs
            seen.update(hits)
            if not hits and not root_hits:
                lacking.append(str(d.relative_to(project)) or ".")
        if errors:
            items.append((UNKNOWN, name, "設定を読めなかった: " + "; ".join(errors[:3]), ""))
        elif lacking:
            items.append((ACTION, name,
                          f"依存の定義のある場所（{', '.join(lacking)}）にも根にも、取得経路を守る設定が見つからない",
                          "レジストリのプロキシ・公開日の下限・インストールスクリプトを止める設定のどれかを置く"
                          "（どれを使うかはプロジェクトが選ぶ。見る設定は check-unattended-env.py の docstring）"))
        else:
            items.append((HUMAN, name, "見つけた設定: " + "・".join(sorted(seen)),
                          "効いているか（プロキシが本物か・利用者の設定や環境変数が上書きしていないか）を人が見る"))
    others = sorted(e for e in found if e not in JUDGED_ECOSYSTEMS)
    if others:
        items.append((HUMAN, f"{DEPENDENCY_PATH}（ほか）",
                      f"設定を読まない生態系の依存の定義がある（{', '.join(others)}）", "取得経路の守りは人が見る"))
    return items  # 依存の定義が無ければ何も出さない（点検の出力と終了コードを変えない）


def gh_pr(project, number):
    """`gh pr view` の state・mergeable・files。読めなければ None。"""
    try:
        proc = subprocess.run(["gh", "pr", "view", str(number), "--json", "state,mergeable,files"],
                              cwd=project, capture_output=True, text=True, check=False)
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def merge_effect(project, data, present, lg):
    """不在の間に `マージ` の線が効くか。(種類, 項目)。種類は merge・user・stop・unknown。
    **機械で決まる部分だけを見る**——照合（ワークフロー・CLAUDE.md・周の差分）は各周がマージの前に行う。"""
    if present:
        return "user", (HUMAN, MERGE_LINE, "居る cruise——マージは利用者が承認する（`マージ` の線は不在の周だけに効く）", "")
    try:
        lines = list(visible_lines(read_dev_loop_md(project)))
    except (OSError, UnicodeDecodeError) as exc:
        return "unknown", (UNKNOWN, MERGE_LINE, f".claude/dev-loop.md を読めなかった（{exc}）——マージの線が効くかを決められない", "")
    confirmed = data.get("lines", {})
    values = confirmed.get("values", {})
    if "マージ" in values:
        line, origin = values["マージ"], "台帳の確かめた線"
    else:
        decl = [m.group(1).strip() for m in map(ABSENT_MERGE.match, lines) if m]
        line, origin = (decl[0] if len(decl) == 1 else None), "`.claude/dev-loop.md` の `不在の線:`"
    if line != lg.DIST_MERGE:
        now = f"{origin} が `マージ = {line}`" if line else "台帳にも `.claude/dev-loop.md` にも 1 本だけの `マージ` の線が無い"
        return "stop", (ACTION, MERGE_LINE, f"効かない——{now}。不在の周はマージせず PR で止まる",
                        "マージまで進めるなら、離れる前に利用者が `マージ` の線を確かめる（cruise SKILL.md §1・§2）")
    ops = [c for c in data.get("user_ops", {}).get("commands", []) if any(m in c for m in MERGE_OPS)]
    if ops:
        return "stop", (ACTION, MERGE_LINE, "効かない——マージは利用者が打つ操作（台帳の user_ops: "
                        + ", ".join(f"`{c}`" for c in ops) + "）。周はマージの手前で await になる", "")
    reflects = [m.group(1).strip() for m in map(REFLECT.match, lines) if m]
    reflect = reflects[0] if len(reflects) == 1 and reflects[0] in (REFLECT_DOCS, REFLECT_DIST) else None
    caveat = "照合（ワークフロー・CLAUDE.md・周の差分）は各周がマージの前に行う——ここでは見ていない"
    if reflect == REFLECT_DIST:
        if origin == "台帳の確かめた線" and lg.has_dist_mark(confirmed.get("source", "")):
            return "merge", (GOOD, MERGE_LINE, f"効く（宣言 `{REFLECT_DIST}`・台帳の配布の確認あり）。{caveat}", "")
        return "stop", (ACTION, MERGE_LINE, f"効かない——宣言は `{REFLECT_DIST}` だが、{origin} に配布の確認"
                        f"（印 `{lg.DIST_MARK}`）が無い。配布を起こすマージは cruise ごとの確認でだけ効く",
                        "離れる前に、配布を見せて確かめ直す（cruise SKILL.md §1・§2 の 1）")
    try:
        Path(project).joinpath(*CATALOG).stat()
        catalog = True
    except FileNotFoundError:
        catalog = False
    except OSError as exc:
        return "unknown", (UNKNOWN, MERGE_LINE, f"プラグインのカタログの有無を確かめられない（{exc}）", "")
    if catalog:
        return "stop", (ACTION, MERGE_LINE, f"効かない——マージがプラグインのカタログ（{'/'.join(CATALOG)}）を配るのに、"
                        f"`マージの反映:` の宣言が `{REFLECT_DIST}` でない（{'`' + reflect + '`' if reflect else '宣言なし'}）。"
                        "マージは本番反映として扱われ、各周は PR で止まる", "")
    if reflect == REFLECT_DOCS:
        return "merge", (GOOD, MERGE_LINE, f"効く（宣言 `{REFLECT_DOCS}`）。{caveat}", "")
    return "unknown", (UNKNOWN, MERGE_LINE, "`マージの反映:` の宣言が無い（か 2 本以上・知らない値）——マージが反映を起こすかは "
                       "CLAUDE.md・deploy runbook で決まり、このスクリプトは読まない（判定できなければ効かない）", "")


def decision_items(data, present, merge_kind, lg):
    """台帳の `マージ前の判断` が古い値のまま、不在の間にマージの線が効くなら、新しい値と止まる場面を人が見る 1 行で名指しする（#1242）。
    **線は書き換えない**——確かめ直すのは利用者だけ（`references/absent-lines.md` の「線を広げられるのは利用者だけ」）。"""
    if present or merge_kind not in ("merge", "unknown"):
        return []  # 居る cruise・マージの線が効かない周では、この線も効かない
    if data.get("lines", {}).get("values", {}).get(DECISION_KEY) != DECISION_OLD:
        return []
    if DECISION_NEW not in lg.LINES.get(DECISION_KEY, ()):
        return []  # 新しい値の無い版の ledger.py——名指す先が無い
    return [(HUMAN, DECISION_LINE,
             f"台帳の確かめた線は `{DECISION_KEY} = {DECISION_OLD}`（古い値）——不在の間、後退の分け方の 3 に入る後退"
             "（当て直しで残った後退・直していない後退など、1・2 に当たらない後退すべて）と満たしていない受入基準では、その周がマージの前で止まる"
             "——満たしていない受入基準は、周がまず直して 1 回当て直し、周が直さなかったものと、当て直しで後退が残った・出たものが止まる"
             "（利用者の判断待ち。依存する周も始まらない。当て直しで初めて出た受入基準を破る指摘は、周が直さなかったものに入る。直して当て直した後に残ったものは、当て直しで後退が残った・出たのでなければ"
             "古い値でも推奨に回る——references/absent-lines.md の「当て直しの後に残った指摘」）。"
             f"新しい値 `{DECISION_NEW}` なら、それらも推奨に回る——推奨が「マージする（翌朝に直す）」ならマージし、確認の Issue とフォローアップの Issue が立つ"
             "（推奨が「止める」・推奨が無い判断と、CI が緑でない・影響範囲・宣言の外の反映・依存の表などほかの止まる条件は、新しい値でも止まる。"
             "references/absent-lines.md の「後退・未達を含む値」）",
             "止めずに進めるなら、離れる前に利用者が線を確かめ直す（cruise SKILL.md §1 の `ledger.py lines`）。"
             "このスクリプトも cruise も、線を書き換えない——古い値のまま離れるなら、止まった周は 6 で終えるときに渡される")]


def reach_items(project, name, present, pr_view=None):
    """台帳の済んでいない周ごとに、不在の間の到達（マージまで・PR で止まる・始まらない・止まっている）と理由。読むだけ。"""
    try:
        lg = ledger_module()
        data = lg.load(lg.ledger_path(name, cwd=project))
    except Exception as exc:  # ledger.py の Usage・Unknown と、読み込めなかった ledger.py——どれも「見ていない」
        return [(UNKNOWN, REACH_SUMMARY, f"台帳 {name} を読めなかった（{exc}）——不在の間にどこまで進めるかを見ていない", "")]
    pr_view = pr_view or (lambda n: gh_pr(project, n))
    merge_kind, merge_item = merge_effect(project, data, present, lg)
    rows = {i["number"]: i for i in data["issues"]}

    def pr_number(issue):
        m = PR_NUMBER.fullmatch(issue.get("pr", "").strip())
        return int(m.group(1)) if m else None

    infos = {}
    for i in data["issues"]:
        n = pr_number(i)
        if i["state"] in IN_PROGRESS and n and n not in infos:  # await・blocked の PR は不在の間にマージされない
            infos[n] = pr_view(n)
    manifests = {}
    for n, info in infos.items():
        if isinstance(info, dict) and info.get("state") == "OPEN":
            for f in info.get("files") or []:
                path = f.get("path", "") if isinstance(f, dict) else ""
                if path.endswith(PLUGIN_MANIFEST):
                    manifests.setdefault(path, set()).add(n)
    contended = {n: (path, sorted(prs)) for path, prs in manifests.items() if len(prs) > 1 for n in prs}

    def merge_tail(prefix):
        return {"merge": ("merge", f"{prefix}マージまで進む見込み（関門・CI が通れば）"),
                "user": ("user", f"{prefix}PR で止まる（マージは利用者が承認する）"),
                "stop": ("stop", f"{prefix}PR で止まる（{MERGE_LINE}が効かない——上の「{MERGE_LINE}」）"),
                "unknown": ("unknown", f"{prefix}PR から先は判定できない（{MERGE_LINE}——上の「{MERGE_LINE}」）")}[merge_kind]

    def members(issue):
        """まとめの全行（まとめに入っていなければ自分だけ）。まとめは 1 つの周・1 本の PR なので、判断待ちも依存も全行で見る。"""
        g = issue.get("group", "")
        return [r for r in data["issues"] if r.get("group", "") == g] if g else [issue]

    def judged(issue):
        """まとめの中で `利用者の判断待ち:` で始まる note（印は 1 行にだけ書かれうる——note はまとめの全行に書かれない）。"""
        return next((r.get("note", "") for r in members(issue) if r.get("note", "").startswith(JUDGE_MARKS)), "")

    def own(issue):
        state, note = issue["state"], issue.get("note", "")
        if lg.is_stranded(issue):
            return "stop", "落ちたのにまとめの中で merged のまま（戻すまで、依存する周は始まらない）"
        if state == "await":
            return "stop", f"利用者の操作待ち: {clip(note) or 'note が空'}"
        if state == "blocked":
            mark = judged(issue)  # まとめなら代表の印も読む（note は代表にしか書かれないことがある）
            return "stop", clip(mark) if mark else f"止まっている: {clip(note) or 'note が空'}"
        n = pr_number(issue)
        if state in IN_PROGRESS and issue.get("pr", "").strip() and not n:
            return "unknown", f"台帳の PR の欄 {issue['pr']!r} が番号でない——実物で確かめる"
        info = infos.get(n) if state in IN_PROGRESS and n else None
        if isinstance(info, dict) and info.get("state") == "MERGED":
            # 判断待ちの印より先に見る——判断が済んで利用者がマージしたのに、台帳がまだ古いことがある
            return "merge", f"PR #{n} はマージ済み（台帳は {state} のまま——親が台帳を直す）"
        wait = f"マージの前に{clip(judged(issue))}" if state in IN_PROGRESS and judged(issue) else ""
        also = f"（ほかに: {wait}）" if wait else ""
        if isinstance(info, dict) and info.get("state") == "CLOSED":
            return "stop", f"PR #{n} は閉じている{also}"
        if isinstance(info, dict) and info.get("mergeable") == "CONFLICTING":
            return "stop", f"PR #{n} が main と衝突している（不在の周は直しに戻らない）{also}"
        if wait:
            return "stop", wait
        if state in IN_PROGRESS and n:
            if not isinstance(info, dict):
                return "unknown", f"PR #{n} の状態を読めなかった（gh pr view が失敗した・形が違う）"
            if info.get("mergeable") != "MERGEABLE":
                return "unknown", f"PR #{n} の mergeable が {info.get('mergeable')!r}——数秒おいて回し直す"
            if n in contended:
                path, prs = contended[n]
                return "unknown", (f"PR {'・'.join(f'#{p}' for p in prs)} が同じ版のファイル（{path}）を上げる——"
                                   "どれか 1 本が先にマージされると、残りはマージの直前に main を取り込んで版を上げ直す——版の行のほかに衝突すれば止まる（どれが先かは決まらない。cruise の references/parallel.md の「版とマージの順」）")
            return merge_tail(f"PR #{n}: ")
        if state == "pr":
            return "unknown", "状態は pr だが台帳に PR の番号が無い——実物で確かめる"
        if state in IN_PROGRESS:
            return merge_tail("続けて PR を作り、")
        return None  # todo は依存で決まる

    memo = {}

    def outcome(number):
        """(種類, 理由, 止まる元の番号)。

        **依存の輪の守りを置かない**（#736）——台帳は上の `lg.load` が `validate` を通してから渡す。`validate` は行ごとの依存の輪と、
        まとめを 1 つに数えた依存の輪（ここが辿る形——まとめの中の依存は数えない）の両方を拒むので、輪のある台帳（手で直したものも）はここに来ない。"""
        if number in memo:
            return memo[number]
        issue = rows[number]
        if issue["state"] == "dropped":
            memo[number] = ("stop", "取り下げ", number)
        elif issue["state"] in lg.MERGED and not lg.is_stranded(issue):
            memo[number] = ("merge", "マージ済み", number)  # merged_unverified も依存先としては済んだ（#634）
        elif issue["state"] != "todo":
            kind, why = own(issue)
            memo[number] = (kind, why, number)
        else:
            deps = [(d, outcome(d)) for d in dict.fromkeys(d for r in members(issue) for d in r["deps"])
                    if not (issue.get("group") and rows[d].get("group") == issue["group"])]
            worst = min((o[0] for _d, o in deps), key=KIND_ORDER.index, default="merge")
            if worst == "merge":
                start = "着手できる" if all(rows[d]["state"] in lg.MERGED for d, _o in deps) else "依存のマージの後に着手"
                kind, why = merge_tail(f"{start}——")
                memo[number] = (kind, why, number)
            else:
                d, (_k, why, root) = next((d, o) for d, o in deps if o[0] == worst)
                lead = {"stop": "始まらない", "unknown": "始まるか判定できない", "user": "依存先のマージを待つ"}[worst]
                memo[number] = (worst, f"{lead}——依存先 #{d}（元: #{root} {why}）" if root != d
                                else f"{lead}——依存先 #{d}: {why}", root)
        return memo[number]

    items = [merge_item] + decision_items(data, present, merge_kind, lg)
    groups = {k: [] for k in KIND_ORDER}
    for i in data["issues"]:
        if i["state"] == "dropped" or (i["state"] in lg.MERGED and not lg.is_stranded(i)):
            continue
        kind, why, _root = outcome(i["number"])
        groups[kind].append(i["number"])
        items.append((KIND_STATUS[kind], f"{REACH} #{i['number']}", why, ""))
    names = {"merge": "マージまで進む見込み", "user": "利用者の承認を待つ", "stop": "止まる", "unknown": "判定できない"}
    items.append((HUMAN, REACH_SUMMARY, "; ".join(
        f"{names[k]}: " + (", ".join(f"#{n}" for n in groups[k]) or "なし") for k in ("merge", "user", "stop", "unknown")),
        "止まる周を不在の前に片づけるか（マージ・衝突の解消・判断）、止まったまま離れるかを利用者が決める"))
    return items


def gather(project, commands, flag_path, managed_path, home, platform, flag_note=None, env=None,
           cruise=False, present=False, cwd=None, ledger=None, pr_view=None, ancestor=None):
    stack = layers(project, flag_path, managed_path, home, env, flag_note)
    items = []
    declared_items = []
    if cruise:
        declared, declared_items = declared_commands(project)
        commands = tuple(commands) + tuple(c for c in declared if c not in commands)
    for name, path, data in stack:
        if isinstance(data, Unreadable):
            items.append((UNKNOWN, f"設定（{name}）", f"{path} を読めなかった: {data.reason}",
                          "--flag-settings で渡す" if name == "flag" else ""))
    items += declared_items
    items += check_permissions(stack, commands, present)
    if cruise:
        items += stoppable_items(commands)
        items += parent_location(cwd)
        items += pr_ci_items(project, present)
        items += (reach_items(project, ledger, present, pr_view) if ledger else
                  [(UNKNOWN, REACH_SUMMARY, "台帳を渡していない——不在の間にどこまで進めるかを見ていない",
                    "`--ledger issue-<親>` を付けて回し直す（cruise SKILL.md §3）")])
    if not present:
        items += check_auto_continue(stack)
        items += check_question_timeout(stack)
        items += check_notifications(stack, home, env)
        items += check_sleep(platform)
        items += human_items(stack)
        items += check_dependency_path(project)
    items += check_auth(stack, os.environ if env is None else env, present, ancestor)
    return stack, items


RECORD_FORMAT = 1
PID = re.compile(r"pid \d+")  # 再開のたびに変わる——記録の比べ方では同じに読む


def stack_lines(stack):
    lines = []
    for name, path, data in stack:
        state = "無い" if data is None else ("読めない" if isinstance(data, Unreadable) else "在る")
        lines.append(f"  {name:8} {path}  [{state}]")
    return lines


def fingerprint(text):
    return hashlib.sha256(PID.sub("pid N", text).encode("utf-8")).hexdigest()[:16]


def item_key(item):
    """項目の指紋——区分・名前・中身・直し方の全部（pid の数字は除く）。どれかが変われば「変わった」になる。"""
    return fingerprint("\0".join(item))


def record_path(project, name):
    """前回の点検の記録の場所——台帳の隣の `cruise-<名前>.env-check`（メインの作業ツリー。#635）。
    **`.json` で終えない**——台帳の場所（`cruise-<名前>.json`）とは拡張子で分かれ、どの台帳の名前とも重ならない。"""
    lg = ledger_module()
    return lg.ledger_path(name, cwd=project).with_name(f"cruise-{name}.env-check")


def read_record(path):
    """(記録, 読めなかった理由)。無ければ (None, None)。**形の違う記録は読めないとして扱う——縮めすぎない**。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, None
    except (OSError, ValueError) as exc:
        return None, f"{path} を読めなかった: {exc}"
    if not (isinstance(data, dict) and data.get("format") == RECORD_FORMAT
            and isinstance(data.get("updated"), str) and isinstance(data.get("stack"), str)
            and isinstance(data.get("items"), list)
            and all(isinstance(i, dict) and isinstance(i.get("key"), str) and isinstance(i.get("label"), str)
                    for i in data["items"])):
        return None, f"{path} の形が違う"
    return data, None


def write_record(path, stack, items):
    """今回の点検を記録する。書けなければ理由を返す（終了コードは変えない）。**書くのはこのファイルだけ**。"""
    data = {"format": RECORD_FORMAT, "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "stack": fingerprint("\n".join(stack_lines(stack))),
            "items": [{"key": item_key(it), "status": it[0], "label": it[1]} for it in items]}
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        return f"{path} に書けなかった: {exc}"
    return None


def since_last(project, name, stack, items):
    """前回の記録を読み、今回の結果で書き直す。(前回の記録か None, 出力に添える注記の一覧)。"""
    try:
        path = record_path(project, name)
    except Exception as exc:  # ledger.py の Usage（名前の形）と、読み込めなかった ledger.py
        return None, [f"記録の場所を決められなかった（{exc}）——全文を出す。今回の結果も記録していない"]
    previous, why = read_record(path)
    notes = []
    if why:
        notes.append(f"前回の記録を読めなかった（{why}）——全文を出す")
    elif previous is None:
        notes.append(f"前回の記録が無い——全文を出す（{path}）")
    failed = write_record(path, stack, items)
    notes.append(f"今回の結果を記録できなかった（{failed}）——次も全文を出す" if failed else f"今回の結果を記録した（{path}）")
    return previous, notes


def report(stack, items, out=None, previous=None, notes=()):
    out = out or sys.stdout
    if previous is not None and fingerprint("\n".join(stack_lines(stack))) == previous["stack"]:
        print("設定の層: 前回と同じ", file=out)
    else:
        print("設定の層（低 → 高）:", file=out)
        for line in stack_lines(stack):
            print(line, file=out)
    print(file=out)
    shown = items
    if previous is not None:
        before = {i["key"] for i in previous["items"]}
        same = [it for it in items if item_key(it) in before]
        shown = [it for it in items if item_key(it) not in before]
        if same:
            counts = "・".join(f"{s} {n}" for s in (ACTION, UNKNOWN, HUMAN, GOOD)
                              if (n := sum(1 for it in same if it[0] == s)))
            # 要対処・判定できないは名前を出す——親が利用者に渡すときに名指しできるように（#635 の 1 パス目）
            named = "".join(f"。{s}: " + "・".join(it[1] for it in same if it[0] == s)
                            for s in (ACTION, UNKNOWN) if any(it[0] == s for it in same))
            # 人が見るのうち、古い線の名指しも名前を出す——cruise が --absent の再開のたびに渡せるように（#1242）
            kept = [it[1] for it in same if it[0] == HUMAN and it[1] in NAMED_HUMAN]
            named += f"。{HUMAN}: " + "・".join(kept) if kept else ""
            print(f"[前回と同じ] {len(same)} 項目（{counts}。前回 {previous['updated']}{named}）"
                  "——全文は --since-last を外して回す", file=out)
    for status, label, detail, fix in shown:
        print(f"[{status}] {label}: {detail}", file=out)
        if fix:
            print(f"        → {fix}", file=out)
    if previous is not None:
        now = {it[1] for it in items}
        gone = [i["label"] for i in previous["items"] if i["label"] not in now]
        if gone:
            print(f"[前回から消えた] {len(gone)} 項目: {'・'.join(gone)}", file=out)
    for note in notes:
        print(f"記録: {note}", file=out)
    code = exit_code(items)
    print(file=out)
    print({0: "要対処なし（人が見る項目は上を読む）",
           1: "要対処がある——不在になる前に直す",
           2: "判定できない項目がある"}[code], file=out)
    return code


def default_project():
    """メインの作業ツリーの root。**worktree の root ではない**——gitignore された
    `settings.local.json` はメインの作業ツリーにしか無い。"""
    ok, out = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"])
    if ok and out.strip():
        return Path(out.strip()).parent
    return Path.cwd()


def main(argv=None):
    ap = argparse.ArgumentParser(description="利用者が不在になる前の環境点検（読むだけ）")
    ap.add_argument("--project", type=Path, default=None)
    ap.add_argument("--command", action="append", default=None,
                    help="許可を点検するコマンド（繰り返し可。既定: %s）" % ", ".join(DEFAULT_COMMANDS))
    ap.add_argument("--flag-settings", default=None)
    ap.add_argument("--managed-settings", default=None)
    ap.add_argument("--cruise", action="store_true",
                    help="cruise の起動時: 宣言した操作・止まりうる操作・親の起動場所・到達できる範囲（--ledger）を足す")
    ap.add_argument("--present", action="store_true",
                    help="利用者が居る: 不在に限る項目（自動継続・質問の待ち・通知・スリープ）を出さない")
    ap.add_argument("--ledger", default=None,
                    help="cruise の台帳の名前（例: issue-474）: 済んでいない周ごとに、不在の間の到達と止まる要因を出す")
    ap.add_argument("--push-result", default=None,
                    help="PushNotification の返り値を判定する（設定は読まない）")
    ap.add_argument("--since-last", action="store_true",
                    help="cruise の --absent の再開: 前回の点検と同じ項目を 1 行に縮め、今回の結果を台帳の隣に記録する（--cruise --ledger と一緒に）")
    args = ap.parse_args(argv)
    if args.ledger is not None and not args.cruise:
        ap.error("--ledger は --cruise と一緒にだけ使う")
    if args.since_last and args.ledger is None:
        ap.error("--since-last は --cruise --ledger と一緒にだけ使う")

    if args.push_result is not None:
        return report_push(check_push_result(args.push_result))

    flag_path, flag_note = args.flag_settings, None
    if flag_path is None:
        flag_path, flag_note = find_flag_settings()
    managed = args.managed_settings or MANAGED_DEFAULTS.get(sys.platform)
    project = args.project or default_project()
    stack, items = gather(project, tuple(args.command or DEFAULT_COMMANDS),
                          flag_path, managed, Path.home(), sys.platform, flag_note,
                          cruise=args.cruise, present=args.present, ledger=args.ledger)
    if args.since_last:
        previous, notes = since_last(project, args.ledger, stack, items)
        return report(stack, items, previous=previous, notes=notes)
    return report(stack, items)


if __name__ == "__main__":
    sys.exit(main())
