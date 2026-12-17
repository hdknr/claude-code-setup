# cruise を長期トークンで起動する（8 時間の期限で止めない）

対話ログイン（`/login`）の OAuth のアクセストークンは **8 時間**で切れます。更新に失敗すると、
不在のあいだに動いていた cruise が `401 OAuth access token has expired` で止まり、`/login` するまで戻りません
（[#584](https://github.com/hdknr/claude-code-setup/issues/584)。Mac Studio で、朝のログインのちょうど 8 時間後に 401 が集中していました）。

`claude setup-token` が発行する**長期トークン**を、**cruise を動かす端末でだけ** `CLAUDE_CODE_OAUTH_TOKEN` に入れて起動すると、
この 8 時間の期限を避けられる見込みです。**ただし、長期トークンで起動した cruise が 8 時間を超えて止まらないことは、まだ確かめていません**
（下の「確かめていないこと」）。

**長期トークンでは、claude.ai のコネクタ・claude.ai から届くスキル（`anthropic-skills:*`）・Remote Control・Claude in Chrome が使えません**（Claude Code 2.1.316 で測りました。
**エラーは出ず、黙って無い・繋がらない**形です）。サブエージェントと `/code-review`（`low`）は動きました。通知が届くかは判定できていません
（下の「機能の表」）。

!!! warning "トークンを置かない場所"
    長期トークンの有効期間は、発行時に表示される期間が正です（#584 の記録では 1 年。ここでは確かめていません）。
    **`.zshrc`・`.env`・リポジトリ・Claude Code のセッションの中に置かないでください。**
    置くのは macOS のキーチェーンだけで、読むのは下の起動口だけです。
    **例外が 1 つあります**——cruise の周を `claude -p` の子プロセスで回す起動口（`cruise/scripts/child-cycle.py`）は、長期トークンで起動した親の子が
    同じトークンで回るように、親のセッションを起動した `claude` の環境からトークンを読み、子の環境に置きます（値は出力・記録に出しません。#785）。
    全部のセッションに効かせると、1 本のトークンをすべてのプロセスに配ることになります。

## 部品

| 部品 | 置き場所（dev-loop スキルの base ディレクトリから） | 役割 |
| --- | --- | --- |
| 起動口 | `scripts/launch-with-long-token.sh` | キーチェーンからトークンを読み、`CLAUDE_CODE_OAUTH_TOKEN` に入れて `claude` を起動する。**項目が無ければ、対話の端末（Claude Code の外）ではその場で登録してから起動する**。読めなければ**起動せずに理由を出して止まる**。`--store-token` で入れる・入れ替える、`--status` で入っているか（と先に使われる認証）を見る、`--check` で起動の前に止まる理由を見る、`--install-launcher` で版を含まない短い起動口を置く |
| フック | `hooks/hooks.json`（プラグインの根） | SessionStart のフックで、版を含まない起動口 `~/.local/bin/dev-loop-cruise` が無ければ置く（下の「起動口が置かれる仕組み」。止めるなら `DEV_LOOP_LAUNCHER_HOOK=off`） |
| 点検 | `scripts/check-unattended-env.py` | 「認証」の行で、長期トークンで起動したか、対話ログイン（8 時間）かを出す。Bash の環境に無ければ、セッションを起動した `claude` のプロセスの環境を見る（下の 3） |

base ディレクトリの場所は [オートクルーズ](../plugins/dev-loop-cruise.md) の「部品の一覧」の下を見てください。
**起動口が何をし、どこで止まるかは、起動口の冒頭のコメントを正とします**（ここは要点だけです）。

## 手順

### インストールから起動まで（短い起動口 `dev-loop-cruise`）

**次の 4 つで cruise を長期トークンで回せます**（2・3・4 は **Claude Code のセッションの外**の端末で打ちます。別のタブでよい）:

1. `/plugin install dev-loop@claude-code-setup` で入れ、Claude Code を起動し直す——**入れた後の最初のセッションで、版を含まない起動口 `~/.local/bin/dev-loop-cruise` が置かれます**（下の「起動口が置かれる仕組み」）
   - **`~/.local/bin` が PATH に無いなら足します**（macOS の既定の PATH には入っていません）——`.zshrc` に `export PATH="$HOME/.local/bin:$PATH"` を足して新しい端末を開くか、下のコマンドを `~/.local/bin/dev-loop-cruise` の絶対パスで打ちます
2. `claude setup-token`——ブラウザでログインし、表示されたトークンを控える
3. `dev-loop-cruise --store-token`——プロンプトにトークンを貼る（キーチェーンに入る）
4. `dev-loop-cruise <親 Issue>`——起動時の確かめの後、端末から切り離した外側のループで回します（[オートクルーズ](../plugins/dev-loop-cruise.md#detached)。対話のセッションで回すなら `--interactive`）

```bash
claude setup-token                       # 2
dev-loop-cruise --store-token            # 3
dev-loop-cruise --check                  # 起動の前の点検（任意。claude は起動しない）
dev-loop-cruise <親 Issue>               # 4（--absent を付けても同じ）
```

- **3 を飛ばしてもかまいません**——キーチェーンに長期トークンが無いとき、4 の起動時の確かめ（台帳が無いとき）と `--interactive` は、標準入力が端末で Claude Code のセッションの外なら、**その場で入力を求めて登録してから起動します**
  （入力は 3 と同じです）。台帳が在る（再開の）起動では登録に進まず、トークンが使えなければループを起こさずに 6 で終わります——`dev-loop-cruise --store-token` で入れてから打ち直してください。`claude setup-token` はブラウザの認証なので自動化していません——**別のタブで走らせ**、表示されたトークンを入力に貼ってください。
- 標準入力が端末でない起動（`claude -p` を起こす外側のループなど）と、Claude Code のセッションの中では、項目が無ければ**起動せずに止まります**（登録に進みません）。
  キーチェーンのロックなど、項目が無い以外の理由で読めないときも止まります（入れ直しても直らないため）。登録が失敗したときも起動せずに止まります。
- 置いた起動口は、呼ぶたびに**入っている dev-loop プラグインのいちばん新しい版**の起動口を探して呼ぶので、プラグインを更新しても打つコマンドは変わりません。
  `dev-loop-cruise [--account <名前>] --store-token`・`--status`・`--check` も同じです（`--account` は最初に置く）。
- `~/.local/bin` が PATH に無ければ、置いたときの知らせにもそう出ます（ただしフックの知らせが画面にどう出るかは確かめていません——下の「確かめていないこと」の 4。上の 1 の PATH を先に確かめてください）。

### 起動の前に、止まる理由を見る（`--check`・`--status`）

**`dev-loop-cruise --check`** は、起動したときに見るもの——macOS か・`security` があるか・キーチェーンの項目が在るか・
**長期トークンより先に使われる認証（`ANTHROPIC_AUTH_TOKEN`・`ANTHROPIC_API_KEY`）が環境に無いか**・Claude Code のセッションの中か・起動口が PATH にあるか——を、
**`claude` を起動せずに**全部見て、止まる理由を一覧で出します。**トークンの値は読みません**（`--status` と同じく、項目が在るかだけを見ます）。
終了コードは、起動したときに最初に止まる理由のもの（先に使われる認証なら 3、キーチェーンなら 2）で、止まる理由が無ければ 0 です。

**`dev-loop-cruise --status`** も、キーチェーンの項目に加えて、先に使われる認証が環境にあるかを出します。項目が在っても先に使われる認証があれば 3 で終わります。

先に使われる認証が環境にあったときは:

- **名前だけ**を出します——値・長さ・先頭の文字は出しません。`unset <名前>` してから起動し直してください。
- よく置かれるシェルの設定ファイル（`~/.zshrc`・`~/.zprofile`・`~/.zshenv`・`~/.bashrc`・`~/.bash_profile`・`~/.profile`）で、その名前を `export`・代入している行を、
  **ファイルと行番号だけ**出します（行の中身は出しません——値が書いてありうるため）。見つからなければ「ほかの場所（direnv・launchd・ターミナルの設定など）」と出ます。
- 起動口を置いたとき（下のフックと `--install-launcher`）にも、先に使われる認証と PATH の点検を 1 行出します（**キーチェーンは見ません**——置く操作はトークンに触れないので。キーチェーンまで見るのは `--check`）。

### 起動口が置かれる仕組み（SessionStart のフック）

Claude Code のプラグインには入れたときに走らせる口が無いので、dev-loop プラグインは **SessionStart のフック**（`plugins/dev-loop/hooks/hooks.json`。セッションの起動のとき）で
`launch-with-long-token.sh --session-start-hook` を呼びます。フックは:

- `~/.local/bin/dev-loop-cruise` が**無ければ置き**、置いたときだけ知らせます（置いた場所・PATH・先に使われる認証の点検）。**在れば何もしません。**
- 置いた起動口でないファイル・シンボリックリンクが同じ名前で在れば、**上書きせず 1 行知らせるだけ**です。前の版で置いた形の起動口（`--check` を渡さない）は書き直さず、
  `--install-launcher` で置き直すよう 1 行知らせます。
- **キーチェーン（トークン）に触れません。失敗してもセッションを止めません**（いつも 0 で終わります）。macOS でなければ何もしません。

**フックを止めるには、Claude Code を起動するシェルの環境で `DEV_LOOP_LAUNCHER_HOOK=off` にします**（例: `.zshrc` に `export DEV_LOOP_LAUNCHER_HOOK=off`）。
止めているときは何も書かず、何も出しません。**シェルで `export` した値がフックに届くことは、`claude -p --plugin-dir` で 1 回確かめました**（Claude Code 2.1.332・2026-11-30。値を置いた起動と置かない起動を比べた）。
**settings.json の `env` に書いた値がフックに届くかは確かめていません**——シェルの環境で止めてください。

**フックが本物の Claude Code で発火することは、確かめた範囲が限られます**（下の「確かめていないこと」の 4）。置かれていなければ、版を含む長いパスで 1 度打てば同じものが置かれます:

```bash
bash <base>/scripts/launch-with-long-token.sh --install-launcher         # 置き場所を変えるなら末尾に場所を渡す
```

### 版を含む長いパスで起動する

起動口を置かずに、版を含むパスで直接起動することもできます（振る舞いは `dev-loop-cruise` と同じです）:

```bash
bash <base>/scripts/launch-with-long-token.sh "/dev-loop:cruise <親 Issue> --absent"
```

引数はそのまま `claude` に渡ります。`<base>` の途中の `dev-loop/<版>/` はプラグインを更新すると変わるので、控えたコマンドは使えなくなります。

**この「その場で登録してから起動する」・短い起動口・フック・`--check` は、偽の `security`・`claude` と疑似端末と一時の `HOME` で確かめました**（`scripts/test-launch-with-long-token.py`）。
**本物のキーチェーンに登録する操作は走らせていません**——登録の入力の見え方（画面に出るか）と、登録した直後に読み直せることは、初めて使うときに確かめてください。

以下は、`<base>` の長いパスで登録・起動する場合の手順です。

### 1. トークンを発行してキーチェーンに入れる（先に入れておく・入れ替えるとき）

**Claude Code のセッションの外で**行います（別のタブでよい）。セッションの中（Bash や `!`）で `claude setup-token` を打つと、
表示されたトークンがセッションの記録に残ります。

```bash
claude setup-token                                   # ブラウザでログイン。表示されたトークンを控える
bash <base>/scripts/launch-with-long-token.sh --store-token   # プロンプトにトークンを貼る
```

- `--store-token` は `security add-generic-password -U -a "$USER" -s claude-long-token … -w` を走らせます。
  **`-w` を最後に置くと値をプロンプトで訊かれる**（`man security`）ので、トークンはシェルの履歴にも引数にも残りません。
  **プロンプトが入力を画面に出さないかは確かめていません。**
- 入れた日時（UTC）をキーチェーンの項目のコメントに残します。**これはトークンの発行日でも期限でもありません**——
  期限は手元からは読めません。切れていれば、起動した `claude` が 401 を出します。そのときはもう一度 1 を行います。
- 入っているかは `--status` で見られます（値は読みません）。先に使われる認証が環境にあるかも出ます（上の「起動の前に、止まる理由を見る」）。

### 2. 起動口で cruise を起動する（登録済みのとき）

```bash
bash <base>/scripts/launch-with-long-token.sh "/dev-loop:cruise <親 Issue> --absent"
```

引数はそのまま `claude` に渡ります。キーチェーンに無く登録にも進めない形（上の「インストールから起動まで」）・値が空・`security` が無い・macOS でないときは、**起動せずに止まります**
（対話ログインのまま起動すると、気づかないまま 8 時間で止まる状態に戻るためです）。
環境に `ANTHROPIC_API_KEY`・`ANTHROPIC_AUTH_TOKEN` があっても止まります——長期トークンより先に使われうるためです。

### 3. cruise の起動時の点検で確かめる

cruise は起動時に `check-unattended-env.py --cruise` を回し、「認証」の行を見せます。
**対話ログイン（8 時間）で起動していたら、長期トークンで回すかを訊きます**（利用者が居ないタイマーの再開では訊きません）。
長期トークンを選ぶと、cruise は起動し直すコマンド（上の「インストールから起動まで」）を見せて、**周を始めずに止まります**——起動し直すと台帳から続きます。

**長期トークンで起動していても、セッションの Bash の環境（`env`）には `CLAUDE_CODE_OAUTH_TOKEN` が見えません**（Claude Code 2.1.316 で観測。
起動時のトークンを Bash の環境から外しています）。だから点検は、Bash の環境に無ければ、セッションを起動した `claude` のプロセスの環境を
`ps eww` で見て、**変数の名前があり値が空でないかだけ**で決めます（値は出しません）。そのプロセスの環境を読めないときは「判定できない」と出し、
対話ログインとは言いません。**`env` の結果で「対話ログインで動いている」と判断しないでください**——確かめるのは `/status` の認証の行か、点検の「認証」の行です。

**動いているセッションの認証は、そのセッションの中からは切り替えられません。** トークンは起動した `claude` の環境変数で、
セッションの中のコマンド（子のプロセス）からは親の環境を変えられないためです。Claude Code に、セッションの途中で認証を入れ替える別の道があるかは確かめていません。

### アカウントを分ける（`--account`）

```bash
bash <base>/scripts/launch-with-long-token.sh --account work --store-token
bash <base>/scripts/launch-with-long-token.sh --account work "/dev-loop:cruise <親 Issue> --absent"
```

アカウントごとにキーチェーンの別の項目（`claude-long-token-<名前>`）を使います。週の上限に当たったアカウントから
別のアカウントに切り替えて起動し直すためのものです。**切り替えるのは利用者で、cruise は切り替えません。**
**利用上限で止まったときに替えて起こし直す手順（`--switch`）は [利用上限で止まったとき、アカウントを替えて再開する](switch-account.md) を正とします。**

## 確かめていないこと

次の 4 つのうち、2 と 3 は 2026-11-02 に確かめました（Claude Code 2.1.316）。**1 はまだ確かめていません。4 は一部だけです**:

1. **長期トークンで起動した cruise が、起動から 8 時間を超えても 401 で止まらないこと**——まだです
2. **cruise で使う機能が、長期トークンで動くか**——測りました。結果は下の「機能の表」です。
   **測っていないのは次の 4 つです**: 対話のセッションの中で、端末が使われていないときの通知・対話のセッションの中で `/remote-control` を打ったときの表示
   （起動時の `--remote-control` だけを見ました）・haiku 以外のモデル（Opus など）でのサブエージェントと、`low` 以外の effort（`high` など）の `/code-review`・
   対話ログインの側にだけ読み込まれた組み込みのプラグイン `cc-plugin-sec-default` が無いことで、何が変わるか（下の「機能の表」の後）
3. **点検が、長期トークンで起動したセッションの中で「良い」と出ること**——確かめました。起動口で起動したセッションの中から
   `check-unattended-env.py --cruise --present` を回し、「認証」が `[良い]`（起動した `claude` の環境の `CLAUDE_CODE_OAUTH_TOKEN`）と出ました
   （[#584 のコメント](https://github.com/hdknr/claude-code-setup/issues/584#issuecomment-6573400732)）。
   2.1.316 の Bash の環境には `CLAUDE_CODE_OAUTH_TOKEN` が無いので、点検は起動した `claude` のプロセスの環境を見ます（上の「3. cruise の起動時の点検で確かめる」）
4. **プラグインの SessionStart のフックで起動口が置かれること**（#1718）——フックの登録の形（`hooks.json`）と、フックが呼ぶ `--session-start-hook` の振る舞いはテストで確かめました。
   本物の Claude Code では、**プラグインの写しを `claude -p --plugin-dir` で 1 回起こし、フックが `--session-start-hook` を受けて `CLAUDE_PLUGIN_ROOT` が写しの場所だったことだけ**を確かめました（Claude Code 2.1.332・2026-11-30。本体は記録だけする偽物に差し替え）。
   **マーケットプレイスから入れたプラグインと対話の起動でフックが発火するかは確かめていません**（利用者の環境のプラグインを書き換えることになるため）。
   フックの出力が画面にどう出るか（モデルの文脈に入るだけか）・settings.json の `env` に書いた `DEV_LOOP_LAUNCHER_HOOK` がフックに届くかも確かめていません。
   入れた後のセッションで `~/.local/bin/dev-loop-cruise` が無ければ、上の `--install-launcher` で置いてください

### 機能の表

**長期トークンで起動した `claude` と、同じ端末の対話ログイン（Claude Team）の `claude` を、同じ引数で起こして比べました**
（Claude Code 2.1.316・`-p … --model haiku --permission-mode dontAsk`・一時のリポジトリに 1 行の差分）。
**Remote Control の行だけは条件が違います**——`-p` ではなく対話の起動で、`--remote-control <名前>` だけを付け（`--model` も `--permission-mode` も付けず、モデルは既定の Opus 5.5）、
信頼済みのリポジトリで疑似端末に 30 秒起こした画面を見ました。起動の引数はファイルに残っておらず、測った側の記録によります。
結果は [#584 のコメント](https://github.com/hdknr/claude-code-setup/issues/584#issuecomment-6575918006) です。
**ただしこのページのほうを正とします**——コメントの前書きの「同じ引数（`-p … haiku`）」は Remote Control の行に当たらず、
コメントには claude.ai から届くスキルの行と組み込みのプラグインの差が無く、道具の数も 1 つの組の値です（このページは生の出力から数え直しました）。

| 機能 | 長期トークン | 対照（対話ログイン） | 判定 |
| --- | --- | --- | --- |
| サブエージェント（`Agent`） | 親が指定した文字列を子が返した（子の `agentId` と、子が使ったトークン数が記録に残る） | 同じ | **動く** |
| `/code-review`（`low`） | 小さな差分の誤り（`a + b` → `a - b`）を正しく指摘した | 同じ | **動く**（`low` だけ測った） |
| claude.ai のコネクタ（`/mcp`） | 起動時の MCP サーバーに claude.ai のサーバーが 0 件・`mcp__claude_ai_*` の道具が 0 件 | 6 件（Claude Docs は接続済み）・道具 8 件 | **使えない**（エラーは出ず、黙って無い） |
| claude.ai から届くスキル（`anthropic-skills:*`） | 起動時のスキルが 37 個で、`anthropic-skills:*` が 0 個 | 46 個（`anthropic-skills:docs`・`docx`・`pdf`・`pptx`・`xlsx` などの 9 個が多い。`--chrome` の組では 47 個で、`claude-in-chrome` のスキルも長期トークンの側に無い） | **使えない**（エラーは出ず、黙って無い） |
| Remote Control（`--remote-control`） | 30 秒起こして Remote Control の表示が出ない。見出しの認証は `Claude API` | `/rc connecting…` → `/remote-control is active` | **使えない**（エラーは出ず、黙って繋がらない） |
| Claude in Chrome（`--chrome`） | 道具 0 件・`claude-in-chrome` のサーバーなし | 道具 22 件・接続済み | **使えない** |
| 通知（`PushNotification`） | 「Not sent — this terminal is active …」で送らない | 同じ文で送らない | **判定できない**——対照も送らないので、`-p` の起動では測れない |

同じ引数で起こした組どうしでは、MCP を除く道具の一覧は両方で同じでした（組によって 29 個か 31 個）。`code-review` のスラッシュコマンドも両方にありました。
**読み込まれたプラグインは 1 つ違いました**——`-p` のどの組でも、組み込みのプラグイン `cc-plugin-sec-default` が対話ログインの側にだけあり、長期トークンの側にはありませんでした
（9 個と 10 個。ほかは同じ）。これが無いことで何が変わるかは確かめていません（上の「確かめていないこと」の 2）。

**Remote Control が繋がらないので、不在のあいだに iPhone から様子を見ることはできません。** 通知が iPhone に届くかは判定できていません
（`-p` では対照も送らないので測れず、対話のセッションの中ではまだ測っていません——上の 2）。**cruise の周が claude.ai のコネクタ（Claude Docs など）・claude.ai から届くスキル・Claude in Chrome を使うなら、
長期トークンでは黙って無いので、その周は進められません。** 長期トークンで回すかは、8 時間で止まることと、これらが使えないことを比べて決めてください。

### 測り方（利用者が行う）

残っているのは上の「確かめていないこと」の 1 と、2 の測っていない 4 つです（3 は確かめました）。

```bash
# 1 と 2 のとおり入れて、新しい端末で起動する
bash <base>/scripts/launch-with-long-token.sh
```

起動したセッションで:

- `/status`——認証の行が `CLAUDE_CODE_OAUTH_TOKEN` から来ているか
- 測っていない 4 つ（上の 2）——対話のセッションの中で `/remote-control` を打ったときの表示・端末を離れているときの iPhone への通知の試し
  （[リモートコントロールの設定手順](advanced-remote-control.md)）・Opus などのモデルでサブエージェントに 1 つ読ませる／小さな差分に `low` 以外の effort（`high` など）で `/code-review`・
  `cc-plugin-sec-default` の有無で何が変わるか

8 時間を超えて止まらないか（上の 1）は、起動口で cruise を起動した時刻を控え、9 時間ほど後に、その間の記録に 401 が無いかを見ます:

```bash
grep -l "OAuth access token has expired" ~/.claude/projects/<プロジェクトのディレクトリ>/*.jsonl
```

[StopFailure の hook](usage-limit-stop-hook.md) を登録していれば、`~/.claude/usage-limit-stops.jsonl` に `authentication_failed` の行が無いことでも見られます。
結果は [#584](https://github.com/hdknr/claude-code-setup/issues/584) に書いてください。

## 関連

- [dev-loop のオートクルーズ](../plugins/dev-loop-cruise.md)
- [利用上限の停止をその場で記録する（StopFailure の hook）](usage-limit-stop-hook.md)
- [#473](https://github.com/hdknr/claude-code-setup/issues/473)（認証切れを cruise の停止として通知・点検・再開する）
