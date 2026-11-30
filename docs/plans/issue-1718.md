# Issue #1718 — cruise の短い起動口をプラグインが置き、起動の前に止まる理由が分かるようにする

## 周の形

- **不在の周（cruise の子）**。出所: `/dev-loop:cruise 1632 --absent` の起動・2026-11-29T03:30:40Z の利用者の確認（台帳の確かめた線）。
  台帳は書かない（書くのは親）。マージは親がする。
- 確かめた線: 直す線 = 既定／仕様の穴 = 推奨で決めて起票（確認の Issue は親が立てる）／マージ = 関門を通ればマージ（配布の確認あり）／
  周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／実機確認: 線なし（止まる）。
- **直す線: 既定**（出所: cruise の台帳の確かめた線）。
- 版の上げ方: **dev-loop を minor で上げる**（2.28.0 → 2.29.0。能力の追加）。マージの直前の上げ直しは main の先端の版から minor を 1 つ。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/scripts/launch-with-long-token.sh` — `--check`・`--session-start-hook`・`--status` の環境の点検・`--install-launcher` の点検の 1 行・起動口の `--check` の受け渡し
- `plugins/dev-loop/hooks/` — SessionStart のフック（`hooks.json`）
- `scripts/test-launch-with-long-token.py` — 回帰テストと変異
- `docs/usage/cruise-long-lived-token.md` — 手順の順と、フック・無効にする方法・`--check`
- `docs/plugins/dev-loop-cruise.md` — 部品の一覧の行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — dev-loop の項の版だけ
- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 版の 2 行だけ
- `plugins/dev-loop/skills/cruise/SKILL.md` — 版の 2 行だけ
- `docs/plans/issue-1718.md` — この計画
- `CLAUDE.md` — プロジェクト構成の dev-loop の `hooks/` の 1 項と `test-launch-with-long-token.py` の項の追記、commit-gate の項の「プラグインは hook を登録しない」をこの hook に絞る
- `plugins/dev-loop/skills/dev-loop/scripts/commit-gate.py` — docstring の「このプラグインは hook を登録しない（`hooks.json` を持たない）」を直す（範囲を広げた。理由: `hooks/hooks.json` を足すとこの記述が偽になる。2026-11-30 実装中に見つけた）
- `plugins/dev-loop/skills/dev-loop/references/verification-trailer.md` — 同じ記述（同上）

触らない:

- `check-unattended-env.py`（案 (b) は採らない——下の「仕様の穴」）
- spec-loop・design-system・screen-spec・platform-spec（並行の周 #1687・#1707 の範囲）
- `scripts/check-all.py`・`.github/workflows/`（テストは既存の `test-launch-with-long-token.py` に足すので収録は変わらない）

依存の追加・更新: なし

## 仕様の穴（推奨で決めた。確認の Issue は親が立てる）

1. **案 (a) の SessionStart フックを採るか**
   - 選択肢: (1) 採る——無ければ置き、無効は環境変数 ／ (2) 採るが置かずに知らせるだけ ／ (3) 採らない（(c) の手順の書き換えだけ）
   - **推奨: (1)**。理由: Issue の推奨が (a) で、受入基準も (a) を採るときの形で書かれている。置く先は `--install-launcher` と同じ守り
     （置いた起動口でないファイル・シンボリックリンクは上書きしない）で、書くのは印の付いた起動口 1 つだけ。利用者の同意なく `~/.local/bin` に書く点は、
     無効にする環境変数（`DEV_LOOP_LAUNCHER_HOOK=off`）と、置いたときに必ず 1 行知らせることで受ける。
2. **無効にする方法**: 環境変数 `DEV_LOOP_LAUNCHER_HOOK=off`（シェルの設定で `export`）。
   - 選択肢: 環境変数 ／ 印のファイル ／ settings の項目。**推奨: 環境変数**。理由: フックのプロセスは Claude Code を起動したシェルの環境を受け継ぐ（`CLAUDECODE` が付く形で、測っていない部分は下の未証明）。
     settings.json の `env` でフックに効くかは測っていない（公開ページにもそう書く）。
3. **macOS でないときのフック**: 何もしない（起動口の先の本体はキーチェーンを読むので macOS でしか動かない）。**推奨で決めた。**
4. **既に置いてある古い起動口（`--check` を受け渡さない形）**: フックは書き直さず（受入基準「在れば何もしない」）、古い形だと 1 行知らせて `--install-launcher` の打ち直しを案内する。
   見分けは起動口の中の形の印（`# 起動口の形: 2`）。**推奨で決めた。**
5. **案 (b)（`check-unattended-env.py` が起動口の不在を名指す）**: この周では採らない。理由: 起動の前の点検は `--check` が持ち、(b) は cruise の起動時（起動した後）の点検なので
   「起動の前に分かる」には効かない。周の途中の課題として PR コメントに残す。
6. **`--check` の終了コード**: 起動したときに最初に止まる理由の終了コード（起動の順: macOS・security（2）→ 先に使われる認証（3）→ キーチェーン（2））。止まる理由が無ければ 0。
   `--status` は「項目が読めない（2）」を先に、項目が在って先に使われる認証があれば 3。

## 乗るデプロイ経路

main へのマージで GitHub Pages の再ビルド（`docs/`）と、プラグインの配布（`marketplace.json` の版）。マージの反映: ドキュメントとプラグインの配布。

## 受入基準

不変条件 × 経路。入口は「スクリプトの各モード（起動・`--store-token`・`--status`・`--check`・`--install-launcher`・`--session-start-hook`）と、置いた起動口の各引数の形と、プラグインのフックの登録（`hooks/hooks.json`）」。

| # | 不変条件 | 破りうる経路 | 守り方・証明 |
| --- | --- | --- | --- |
| 1 | プラグインを入れた後の最初のセッションで、`~/.local/bin/dev-loop-cruise` が無ければ置かれ、在れば何もしない | フックの登録（`hooks.json` の形・パス・イベント）／`--session-start-hook` の分岐 | テスト: `hooks.json` を JSON として読み、SessionStart・`startup`・`${CLAUDE_PLUGIN_ROOT}` の先の本体が実在し `--session-start-hook` を渡すこと。偽の HOME で無い→置く・在る→中身も時刻も変えず出力なし。**本物の Claude Code がフックを発火させるかは下の「実機確認」** |
| 2 | 置いた起動口でないファイル・切れたシンボリックリンク・起動口へのシンボリックリンクが同じ名前で在れば、フックは上書きせず 1 行知らせるだけ | `--session-start-hook` | テスト（中身・リンク先が変わらない・1 行・終了 0） |
| 3 | フックはキーチェーンに触れず、失敗してもセッションを止めない（終了 0） | `--session-start-hook`（書けない場所・macOS でない・無効） | テスト: 偽の `security` の記録が空・書けない置き場所でも 0 |
| 4 | 無効にする方法がある（`DEV_LOOP_LAUNCHER_HOOK=off`）を公開ページに書く | フック | テスト（off なら何も書かず出力なし）・公開ページの記述 |
| 5 | フックの振る舞い（無い・在る・別のファイル・無効）を `test-launch-with-long-token.py` と同じ形でテストする | テスト | テストが緑・変異が赤 |
| 6 | 公開ページの手順が「インストール → `claude setup-token` → `dev-loop-cruise --store-token` → `dev-loop-cruise <親> --absent`」 | `docs/usage/cruise-long-lived-token.md`・`docs/plugins/dev-loop-cruise.md` | 目視（関門が読む） |
| 7 | `--status`（起動口から渡す形も）が、`ANTHROPIC_AUTH_TOKEN`・`ANTHROPIC_API_KEY` が環境にあるかを名前だけで出し、あれば起動すると止まることと `unset` を案内し、終了コード 3 で区別する | `--status` 直・`dev-loop-cruise --status`・`--account` 付き | テスト |
| 8 | claude を起動せずに起動の前の点検（macOS・security・キーチェーン・先に使われる認証・セッションの中か・PATH）をまとめて出す口（`--check`。起動口からも）。トークンの値を読まない（`-w` を付けない） | `--check` 直・`dev-loop-cruise --check`・`--account` 付き | テスト（`claude` の記録が空・`security` に `-w` が無い・止まる理由ごとの終了コード） |
| 9 | 先に使われる認証が環境にあるとき、シェルの設定ファイル（`~/.zshrc`・`~/.zprofile`・`~/.zshenv`・`~/.bashrc`・`~/.bash_profile`・`~/.profile`）の該当行をファイルと行番号だけで出す。無ければ「ほかの場所」 | `--status`・`--check` | テスト（行の中身を出さない・コメントの行に当たらない） |
| 10 | 起動口を置いたとき（`--install-launcher`・フック）にも、同じ点検の結果（先に使われる認証と PATH。キーチェーンは見ない）を出す | `--install-launcher`・`--session-start-hook` | テスト |
| 11 | 値を出さないことを、偽の値を入れた環境と設定ファイルでテストする（出力に値・その 4 文字以上の一部が含まれない） | `--status`・`--check`・`--install-launcher`・フック・起動（3 で止まる） | テスト |
| 12 | 既存の振る舞い（起動・登録・`--store-token`・`--account`・置いた起動口の引数の検め）を壊さない | 全モード | 既存のテストと変異が全部緑・赤のまま |
| 13 | 「プラグインは hook を登録しない」と書いた記述が、登録する SessionStart のフックと食い違わない（範囲を広げた分） | `commit-gate.py` の docstring・`references/verification-trailer.md`・`CLAUDE.md` の commit-gate の項・ほかに同じことを述べる箇所 | `grep` で概念を探して目視（関門が読む） |

**掛け算**: (受入基準を両方の関門に渡す) × (2 パス) = 4 つの受け渡し（2 パス目が該当なしなら 2）。

**証明できないもの（未証明）**:

- U1: **本物の Claude Code に、マーケットプレイスから入れたプラグインの SessionStart フックが発火し、`${CLAUDE_PLUGIN_ROOT}` が版のディレクトリに展開されること**。
  `--plugin-dir` で読ませた写しで 1 回測る（下の「実機確認」）——マーケットプレイスから入れた経路は測れない（利用者の環境のプラグインを書き換えることになる）。
- U2: フックの出力（標準出力）が利用者の画面にどう出るか（モデルの文脈に入るだけか）。
- U3: settings.json の `env` に書いた `DEV_LOOP_LAUNCHER_HOOK` がフックのプロセスに届くか。
- （1 パス目の `/code-review` の指摘 3 を受けて測った）シェルで `export` した `DEV_LOOP_LAUNCHER_HOOK` がフックのプロセスに届くこと——`--plugin-dir` の写しで、値を置いた起動（`hookvar=[off]`）と置かない起動（`hookvar=[unset]`）を比べて確かめた（陽性と陰性の対照）。同じ記録で、フックが `LANG=en_US.UTF-8` を受け継ぐことも見た（UTF-8 の不具合がフックの文脈で起きる根拠）。

**生成物**: 該当なし——このリポジトリの生成物（drawio の書き出し・`SKILL.md` の測定値の生成ブロック）はこの周の差分の外。`SKILL.md` は版の 2 行だけ変えるので `skill-metrics.py --check` で確かめる。

**プロパティテスト: なし**（入力の空間が広い往復・冪等性の不変条件が無い。冪等性（在れば何もしない）は 2 回走らせる例で足りる）。

**差分テスト: なし**（「振る舞いを変えない」周ではない。既存の振る舞いは既存のテストが見る）。

## 周の大きさ

同じことを述べる箇所: 本体の冒頭のコメント（使い方・守る・守らない・終了コード）、公開ページ 2 枚、`CLAUDE.md` の項、テストの docstring = 5 箇所。
分けない理由: どれも同じ 1 本の起動口の口を足すことで、分けると片方の周で公開ページが実装と食い違う。

## 実機確認

- `--plugin-dir` に写したプラグイン（本体を記録だけする偽物に差し替える）で `claude -p` を 1 回起こし、SessionStart のフックが走ったか・`--session-start-hook` を受けたかを記録で見る（U1 の一部）。
  本物の `~/.local/bin` には書かない（本体を偽物にする）。測れなければ測っていないと書く。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1718-cruise-launcher-hook`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1718`・
  起点 6c8f7d60・base の参照 `origin/main`・base の SHA `6c8f7d60c4033a6a9cd976e4e03c8e684462371c`
- 手順 4 の割り目: 割らない（cruise の周）
- 関門 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet）と `/code-review` に渡す。**1 パス目の指摘対応の起点: a8b06eeb5bc16998354bf63e9a234c1f7ddc4a70**
  - Verifier 1 の報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1718-verifier-1-20261130T055956Z.md`
  - /code-review 1 の報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1718-code-review-1-20261130T055956Z.md`
  - 1 パス目の結果: Verifier 反証 1 件・/code-review 指摘 9 件（反証と同じものを含む）。終点 33ca52608d52f53299233d977d1d50815845689b。手順 4 への差し戻しあり（UTF-8 の展開・PATH の手順）
- 手順 6 の割り目（2 パス目の前）: 割らない（cruise の周）。残っているもの: 手順 5 の当て直し（Verifier 2）と /code-review 2 の両方
- 関門 2 パス目: 1 パス目の指摘対応のコミット 2d38ca88e590121c59c46c4c92ba08062a18b01b（起点 a8b06eeb からの成果物の差分は 0 行でない）に当てる
  - Verifier 2 の報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1718-verifier-2-20261130T064414Z.md`
  - /code-review 2 の報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1718-code-review-2-20261130T064414Z.md`
  - 2 パス目の結果: Verifier 反証 2 件・/code-review 指摘 9 件。終点 53938cdbbdb253823f649de02ce4ae66414b425d
- 狭いパス: **起点 53938cdbbdb253823f649de02ce4ae66414b425d**（2 パス目の指摘対応を始める直前の HEAD）。**終点 b7b88452b0e4bd5bc0a5f1607f72f9f116055f71**（2 パス目の指摘対応 V2-R1・CR2-6 のコミット。`check-all.py` 緑・`test-launch-with-long-token.py` 緑で変異 4 本を足した）
  - 前のセッションの子は 2 パス目の指摘対応の途中で終わった（未コミットの差分が残っていた）。再開した子（2026-11-30T08:00Z〜）がその差分を読んで採否の表の「直す」2 行に当たることを確かめ、テストと `check-all.py` を回してコミットした
  - 狭いパスの報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/5f2de11e-09bf-4b42-921c-49d4c6e74dc8/scratchpad/gate-1718-narrow-1-20261130T081643Z.md`（Verifier・sonnet）
- 反証と差し戻し: 1 パス目に差し戻しあり（上）。2 パス目の指摘は直して狭いパスへ
- 交絡を潰した手順（実機確認の 1 回）: 2026-11-30T04:56Z・Claude Code 2.1.332。プラグインの写し（名前を `dev-loop-probe1718` に変え、本体を「引数と `CLAUDE_PLUGIN_ROOT` を scratchpad のファイルに足すだけ」の偽物に差し替え）を
  `claude -p --plugin-dir <写し> --model haiku --max-turns 1` で 1 回起こした。記録に `args=--session-start-hook`・`root=<写しの絶対パス>` が 1 行ずつ残った（陽性）。
  交絡の候補: 入っている dev-loop（2.27.0）のフック——2.27.0 は `hooks/` を持たず、記録先は偽物だけが知るパスなので除ける。本物の `~/.local/bin/dev-loop-cruise` は 2026-11-24 の時刻のまま（偽物は書かない）。
  観測窓: `-p` の起動 1 回だけ。**マーケットプレイスから入れた経路・対話の起動・出力の見え方（U1 の残り・U2）は測っていない**。

```dev-loop-gates
周の base: 6c8f7d60c4033a6a9cd976e4e03c8e684462371c
関門: Verifier 1 33ca52608d52f53299233d977d1d50815845689b 反証=1
関門: /code-review 1 33ca52608d52f53299233d977d1d50815845689b 指摘=9
関門: Verifier 2 53938cdbbdb253823f649de02ce4ae66414b425d 反証=2
関門: /code-review 2 53938cdbbdb253823f649de02ce4ae66414b425d 指摘=9
```

## 既知の限界・決着済みの論点

- 案 (b) は採らない（上の「仕様の穴」の 5）。
- フックは置き済みの古い起動口を書き直さない（受入基準 1 の「在れば何もしない」。知らせるだけ）。

### 1 パス目の指摘の採否（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1・CR1 | UTF-8 のロケールで `$target（`・`$launcher）`・`$rc——`・`$base）` の展開が空になり、置いた場所・PATH の場所・終了コード・探した場所が壊れたバイトになる | 示せる——`LC_ALL=en_US.UTF-8 /bin/bash -c 'target=/a/b; echo "x: $target（y"'` が `x: \274\210y`。フックが `LANG=en_US.UTF-8` を受け継ぐことも実機の記録で見た | 7・8・10（置いた場所・PATH・--check と --status の読めなかった理由）、1（フックが置く起動口の中の `$base）`） | **直す**（297・345・356・417 の行と起動口の 214 の行）。起動の経路の 454 `$store_rc）`・462 `$rc——` は前からある行で受入基準に当たらない——残課題とした（**2 パス目の V2-R1 で取り消して直した**） |
| CR2 | `hooks/` を足すので、`マージの反映: ドキュメントとプラグインの配布` の宣言に従わない（`absent-lines.md` の照合）——cruise の線ではマージしない | 示せる——差分に `plugins/dev-loop/hooks/hooks.json` がある | 無し（マージの判断） | **マージ前の判断（止まる）**（2 パス目の V2-R2 で名前を直した） |
| CR3 | シェルの環境変数がフックに届くかを測っていない | 測った——届く（`hookvar=[off]`）・置かない対照は `unset`。示せないので直す対象は無いが、公開ページと計画に測った範囲を書いた | 4（の実機の側） | 測って記録（コードは変えない） |
| CR4 | 起動口を直に書くので、途中の失敗で印つきの壊れた起動口が残る | 示せない（容量不足・並行の起動の想定） | 無し | 残課題 |
| CR5 | `CLAUDE_CONFIG_DIR` の違い・`--plugin-dir` で、見つけられない起動口を黙って置く | 示せない（起こりうる形） | 無し | 残課題 |
| CR6 | 手順 3 が裸のコマンド名で、macOS の既定の PATH に `~/.local/bin` が無い | 示せる——macOS の既定の PATH（`/etc/paths`）に `~/.local/bin` は無い。置いたときの PATH の知らせが画面に出るかは U2 | 6（手順のとおりに打つと 3 で止まる） | **直す**（手順 1 の下に PATH を足す行、知らせの文を弱める） |
| CR7 | 形の印の部分一致——将来 3 に上げると前の形と読む | 示せない（将来の形） | 無し | 残課題 |
| CR8 | 「入れたときに走らせる口が無い」を探した範囲なしに書いている | 示せない（反例を指せない） | 無し | 残課題 |
| CR9 | 無効は `off` だけで、`0`・`false` などは黙って無視 | 示せない（決めた仕様の範囲） | 無し | 残課題 |

### 2 パス目の指摘の採否（直す線: 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V2-R1 | 起動の経路の `$store_rc）`（455）・`$rc——`（463）が同じ UTF-8 の型で残る。1 パス目に「受入基準に当たらない」とした理由が誤り | 示せる——偽の `security`（36）・`LC_ALL=en_US.UTF-8` で起動すると、463 の理由の中の終了コードが壊れたバイトになる（Verifier が od で示した） | 8（起動の前に分かる止まる理由と、起動したときに出す止まる理由は同じ文——起動のときの文だけ壊れる） | **直す**（1 パス目の採否の 454・462 の残課題を取り消す） |
| V2-R2・CR2 | `hooks/` を足すので `マージの反映` の宣言に従わない——「残課題」の名前は止まる条件を弱める | 示せる——差分に `plugins/dev-loop/hooks/hooks.json` | 無し（マージの判断） | **マージ前の判断（止まる）**——親はこの線ではマージしない。PR コメントに推奨を書く |
| CR2-1 | 前の形・別のファイル・置けないとき、起動のたび（cruise の子の `claude -p` ごと）に同じ 1 行が文脈に入り、コマンドを勧める | 示せる（仕様の分岐のとおり） | 無し（受入基準 2 は「1 行知らせるだけ」） | 残課題 |
| CR2-2 | `--install-launcher <別の場所>` で置いた利用者にも `~/.local/bin` に 2 つ目を置く | 示せる（scratch で確認された） | 無し（受入基準 1 は `~/.local/bin` に無ければ置く） | 残課題 |
| CR2-3 | 判別しない機械では UTF-8 の変異が置換元の検査より前に飛び、陽性対照の UTF-8 の節が黙って飛ぶ | 示せない（この機械は判別する側） | 無し | 残課題 |
| CR2-4 | `docs/plugins/dev-loop-cruise.md` の部品の行が macOS だけ・発火の未証明を落として断定 | 示せない（読み手の誤解の想定） | 無し | 残課題 |
| CR2-5 | 公開ページの「点検を 1 行出します」——PATH に無ければ PATH の行と点検の行の 2 行 | 示せる（本体の出力） | 無し（受入基準 10 は点検を出すこと） | 残課題 |
| CR2-6 | `--check` は PATH の起動口が前の形（`--check` を渡さない）でも ✓ と言い、続けて `dev-loop-cruise --check` を打つと 2 で止まる | 示せる——この機械の本物の `~/.local/bin/dev-loop-cruise`（2026-11-24 に置いた）に形の印が無い（`grep -c "起動口の形: 2"` が 0）。その形の起動口は `--check` を番号でないとして 2 で止める（テストの試料で再現） | 8（起動口からも `--check` を打てる） | **直す**（前の形なら ✓ でなく置き直しを言う） |
| CR2-7 | 勧めるコマンドの `$0` を引用符で囲まない（空白のあるパスで割れる） | 示せない（空白のあるパスの想定） | 無し | 残課題 |
| CR2-8 | 起動口が呼ぶのはキャッシュの版の最大で、`installed_plugins.json` の版とは限らない（前からある） | 示せない（版を戻した利用者の想定） | 無し | 残課題 |
| CR2-9 | `--session-start-hook` が `--account`・余分な引数を黙って受ける | 示せる（scratch で確認された） | 無し（`hooks.json` からは渡らない） | 残課題 |

## 手順 8 の記録

- この周の起票: 0 件（不在の cruise の子。推奨で決めた仕様の穴の確認の Issue は親が立てる）
