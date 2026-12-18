# Issue #2050: spec-loop autopilot の起動口の起動（初回・--resume）で再開の保険を既定で張る（--no-timer で外す）

- 出所: Issue #2050 の本文と、利用者（リポジトリの持ち主）が足したコメント（追記 1〜5）。
- **不在の周**——`/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）から委ねられた子の周。`AskUserQuestion` は使わない。
- 台帳の確かめた線（出所: 利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / 実機確認 = Refs でマージ / マージ = 関門を通ればマージ / 周の途中の課題 = 台帳に足して直す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **minor**（プラグイン `spec-loop` 0.184.0 → 0.185.0。起動口の既定の振る舞いを変える——0.x なので壊れる変更も minor。移行は docstring と公開ページに書く）。並行の #2061（0.184.0）を PR の前に取り込んで上げ直した。
- この周の範囲: **本文・追記 3・追記 4**（保険を既定で張る・`--no-timer`・`--resume --timer-install` を受ける・`--switch` との組み合わせ）。
  **追記 1・2・5 はこの周の範囲の外**（下の「仕様の穴」の 1。推奨で決めた）——PR は `Refs #2050` にして元の Issue を開けたままにする。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/autopilot-start.py` — 既定で保険を張る・`--no-timer`・`--resume --timer-install`・`--switch` の引き継ぎ・記録の `no_timer`。docstring
- `scripts/test-autopilot-start.py` — #2050 の試料と変異。既存の試料は既定で張る前提に合わせる
- `plugins/spec-loop/scripts/autopilot-ledger.py` — docstring の `timer` の欄の「書くのは」の 1 行だけ
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 「再開の保険」の節と 5 の起動口の手順（既定で張る）、版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/README.md` — autopilot の起動口の 1 段落
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/spec-loop-autopilot.md` — 公開ページの起動口と再開の保険
- `docs/usage/switch-account.md` — 公開ページの autopilot の `--switch` の保険の項
- `CLAUDE.md` — `autopilot-start.py` の説明の行
- `docs/plans/issue-2050.md` — この計画ファイル

触らない:

- spec-review・req-loop のスキル本文と references（並行の #2061 が触る）
- 追記 1（`stopped` の台帳を、頼んだことが済んだかを確かめて `--resume` なしで戻す・端末で訊く）・追記 2（上限の問いを起動口で訊く）・追記 5（プラグインの版がループの途中で変わったときの settings）——この周の範囲の外
- `--restart-on-cost` を既定にするか（本文が「別の判断」とした。起動の引数にあれば保険に渡すだけ）
- `autopilot-loop.py`・`autopilot-check.py`・cruise の `cruise-start.py`
- 本物の launchd・cron（テストは偽物）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本の無いリポジトリ）

## デプロイ経路

プラグインの配布（main へのマージ → カタログ）と、公開ページ（`docs/` → GitHub Pages）。

## 受入基準

不変条件 × 経路。保険（OS のジョブ）を張る・外す入口は、起動口の素の起動（初回・素の起動）・`--resume`・`--resume --timer-install`・`--timer-install`（保険だけ）・`--switch`・`--tick`（保険そのもの）・`--timer-remove`・`--dry-run`。
ループを起こす入口は素の起動・`--resume`・`--switch`・`--tick`。

| # | 不変条件 | 経路 | 証明手段 |
| --- | --- | --- | --- |
| 1 | `stopped` の台帳で `<版> --resume` の 1 コマンドで、台帳が running に戻り、保険が張られ（`--timer-status` が 0）、ループが起きる | `--resume` | テスト（偽の `launchctl`・plist）。直す前に赤（陽性対照） |
| 2 | 初回・素の起動（台帳が running）でも、保険が張られてからループが起きる | 素の起動 | テスト |
| 3 | `--no-timer` を付けると保険を張らず、張ってあった保険（このリポジトリと版のもの）を外す。ほかの plist は残す | 素の起動・`--resume` | テスト |
| 4 | 既定で張る保険は、起動に渡した `--account`・ループの引数（`--max-total-usd` など）・`--interval`・`--restart-on-cost`・`--no-long-token`・claude の引数を引き継ぐ | 素の起動・`--resume` | テスト（plist の `ProgramArguments`・`StartInterval`） |
| 5 | 張れない（置いた起動口が無い）なら 3 で、台帳を戻さず（stopped のまま）・ループも起こさない。メッセージが `--no-timer` を名指す | 素の起動・`--resume` | テスト |
| 6 | `--resume --timer-install` を 2 で拒まず、`--resume` と同じ（戻して、張って、起こす） | `--resume --timer-install` | テスト |
| 7 | `--tick` は保険を張り直さない（張ってあるジョブがそのまま） | `--tick` | テスト（launchctl の呼び出しに bootstrap が無い） |
| 8 | `--dry-run` は保険を張らず・外さず、台帳も書かず、張る（張らない）ことを出す | `--dry-run`・`--no-timer --dry-run` | テスト |
| 9 | `--switch`: 張ってあれば今までどおり `--account` だけ替えて張り直す。張ってなければ、前のループの記録が `no_timer` でない限り張る。`--switch --no-timer` は張らず、張ってあれば外す。記録の `no_timer` を引き継いだら張らない | `--switch` | テスト |
| 10 | ループの終わりの記録（`-run.json`）に `no_timer` を残す（`--no-timer` の起動で真、既定の起動と `--tick` で偽） | 素の起動・`--tick` | テスト |
| 11 | 組み合わせ: `--no-timer` と `--tick`・`--restart-on-cost`・`--interval`・`--timer-install` は 2。`--interval` と `--tick`・`--switch` は 2。`--timer-install` と `--dry-run`・`--tick` は今までどおり 2 | 引数 | テスト |
| 12 | 既存の振る舞い（ロック・7・終わりの記録・`--tick` の判定・保険の張り直し・外し・状態・`--switch` の張り直し・置いた起動口）を壊さない | 全部 | `scripts/test-autopilot-start.py` の既存の試料と変異が全部緑（`--no-timer` を付けて既存の観測を保つ） |
| 13 | docstring・autopilot の `SKILL.md`・README・公開ページ（2 つ）・`CLAUDE.md`・台帳の docstring が振る舞いと合う（「`--resume` は張り直さない」「`--timer-install` を打ち直す」の古い文が残らない） | 文書 | 読み合わせ（関門）と `git grep` |
| 14 | 版が 3 か所で揃い、生成ブロックが新しい | 版 | `check-plugin-versions.py`・`skill-metrics.py --check`・`check-all.py` |
| 15 | 保険を張れない OS・道具（`launchctl`・`crontab`）が PATH に無い環境では、既定の起動は 4 でループを起こさず（台帳も戻さない）、`--no-timer` なら止まらずに起こす | 素の起動・`--resume`・`--no-timer` | テスト（`SPEC_LOOP_TIMER_PLATFORM=win32`・PATH を git・bash・python3・cat だけにした Linux・macOS） |

- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に渡す × 1・2 パス目（2 パス目が「該当なし」なら初回の 2 つ）。
- 証明できないもの（未証明）: なし。**本物の launchd・cron が張った保険で起こし直すこと**は #1948 の実機確認の範囲で、この周の基準は起動口が何を書き呼ぶか（偽の `launchctl`・`crontab` と plist）で決める。
- 生成物: `SKILL.md` の測定値（設計ドキュメント §8.2 の生成ブロック）——spec-loop の `SKILL.md` は版の 2 行と autopilot の本文を変える。`skill-metrics.py --check` で鮮度を見る（dev-loop の `SKILL.md` は触らない）。図の書き出しは該当なし。
- プロパティテスト: なし（入力は「起動の種類 × `--no-timer` の有無 × 保険の有無 × 記録の `no_timer`」の小さな組で、例で当てる）
- 差分テスト: なし（既定の振る舞いを意図して変える周。変えない部分は既存の試料と変異で見る）
- 複製の数: 同じ規範（「`--resume` は保険を張り直さない」「張るのは `--timer-install`」）を述べる箇所が 7 つ（`autopilot-start.py` の docstring・autopilot の `SKILL.md`（再開の保険・5）・README・公開ページ 2 つ・`CLAUDE.md`・台帳の docstring）。分けない理由: 振る舞いを変える周で、古い文が 1 つでも残ると利用者が 2 段の手順を打ち続ける。

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた。確認の Issue は親が立てる——子は立てない）

1. **Issue のコメントの追記 1・2・5 をこの周で直すか。**
   - (A) この周は本文・追記 3・追記 4（保険を既定で張る）だけにし、追記 1（`next` が Q&A の行なら回答の有無を見て戻す・端末で訊く）・追記 2（上限の問いを起動口で訊いて記録の表に書く）・追記 5（プラグインの版のずれで settings の許可が古くなる）は別の Issue に分ける。PR は `Refs #2050`。
   - (B) 全部をこの周で直す。
   - **推奨: (A)**。理由: 追記 2 は spec-review の記録の表（`利用者の判断` の行）の書き手を起動口に足すもので、並行の #2061 が触る spec-review を触る見込み。追記 1・5 はそれぞれ別の機構（回答の有無の判定・settings の許可の形）で、1 周に混ぜると関門が経路を見切れない。本文の題と受け入れの条件は (A) で全部満たす。
2. **`--switch` で保険が張られていないとき、張るか。**
   - (A) ふだんの起動と同じく既定で張る。ただし前のループを `--no-timer` で起こしていれば（`-run.json` の `no_timer`）引き継いで張らない（cruise の `--switch` の #2049 と同じ考え。ただし cruise は引数を置けば何も引き継がないが、autopilot は引数を置いても `no_timer` を引き継ぐ——autopilot の `--switch` が引き継ぐのは保険の形だけなので）。
   - (B) 今までどおり張らない。
   - **推奨: (A)**。理由: `--switch` は stopped の台帳も戻す（`--resume` と同じ再開の口）ので、張らないと本文の困りごと（戻したのに保険が無い）が `--switch` の経路に残る。cruise とそろう。
3. **autopilot の `SKILL.md` の起動時の問い（再開の保険）をどうするか。**
   - (A) 問いは残し、選択肢を「張る（既定・推奨）」「費用の上限でも起こし直す形で張る」「張らない（`--no-timer`）」にして、示すコマンドを既定で張る形にする。
   - (B) 問いをやめ、既定で張ることと `--no-timer` を案内するだけにする。
   - **推奨: (A)**。理由: 問いの画面が「張れる範囲の限界」を見せる場所になっていて（利用者が「張れば何があっても戻る」と思ったまま離れないため）、それを残したい。

## 既知の限界・決着済みの論点

（両方の関門に毎パス渡す。決着の理由が誤っていると判断したなら、それは新しい反証である。）

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 追記 1・2・5 をこの周で直さない | 採った（仕様の穴 1 の推奨 A） | 上の理由。PR は `Refs #2050` |
| `--switch` で張られていなければ既定で張る（記録の `no_timer` は引き継ぐ） | 採った（仕様の穴 2 の推奨 A） | cruise とそろえる。「`--switch` は張られていなければ張らない」の守る行を置き換えた |
| `--timer-install` を残す | 採った | 動いているループに後から張る・張る引数を替える口。`--resume` と一緒なら `--resume` と同じ |
| `--restart-on-cost` を既定にしない | 採った | 本文が「別の判断」とした。起動の引数にあれば保険に渡す |
| 張る前の確かめ（5a）は OS と置いた起動口だけ | 採った | `launchctl`・`crontab` の失敗は張るまで分からない。そのとき stopped だった台帳は running のままで、ループは起こさない（docstring の守らない） |
| 本物の launchd・cron での確かめ | この周の範囲の外 | #1948 の実機確認の範囲 |

## 関門の採否（1 パス目）

| # | 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V1 | Verifier 1 | 反証 0 件。ただし動的な検証（テストの実行・変異 6 件）は、同じリポジトリの別の周の `check-all.py` と自分の `check-all.py` で順番待ちが空かず、1 回も走らせられなかった（静的読解だけ） | — | — | 2 パス目の Verifier は順番待ちが空いた時点で起こす（自分の `check-all.py` を待たせない） |
| C1-1 | /code-review 1 | cron の無い Linux（`crontab` が PATH に無い）で `--no-timer` がループを起こせない（`remove_timer` が `crontab -l` を起こせずに 4）。既定の起動も 5a を通って台帳を戻してから 4 | 示せる（道具だけの PATH の試料。直す前の本体で `--no-timer` が 4） | #3・#15（この周が持ち込んだ後退——前は素の起動が crontab に触れなかった） | 直す——`timer_tool_missing()` を足し、5a で道具も見る（4）・`--no-timer` は道具が無ければ外さずに起こす。試料を足した |
| C1-2 | /code-review 1 | 公開ページの切り替えの手順（pid に SIGTERM → `--switch`）が、保険が既定になって競合する（殺した終わりを `--tick` が前のアカウントで起こし直す） | 示せる（コードの読み: `tick_refusal` は負の終わりで起こす） | #13（文書が振る舞いと合う——この周で保険が全員の既定になり、手順が偽になる） | 直す——`--switch` の 7 の出力と公開ページに「SIGTERM の前に `--timer-remove`」を足した。試料は 7 の出力に `--timer-remove` が在るかを見る |
| C1-3 | /code-review 1 | 「cruise の #2049 と同じ」と書くが、cruise は引数を置けば何も引き継がず、autopilot は引数を置いても `no_timer` を引き継ぐ | 示せる（`cruise-start.py` 82〜83 行） | #13 | 直す——振る舞いは変えず（autopilot の `--switch` が引き継ぐのは保険の形だけ）、違いを docstring・公開ページ・計画に書いた |
| C1-4 | /code-review 1 | `--resume --timer-install --dry-run` が 2 で、`--resume --dry-run` と食い違う。動いているループには `--resume --timer-install` が 7 で張らない | 示せる | #6（`--resume` と同じ） | 直す——`--resume` があれば `--dry-run` を許す。7 で張らないのは `--resume` と同じなので docstring に書いた |
| C1-5 | /code-review 1 | 素の起動・`--resume` が、張ってあった保険を今回の引数で黙って置き換える（`--max-total-usd`・`--restart-on-cost` が落ちる） | 示せる | 無し（#4 は「起動に渡した引数を引き継ぐ」——Issue の本文のとおり） | 記録だけ——docstring の「守らない」に書いた（張ってあった保険の引数を引き継ぐのは `--switch` だけ） |
| C1-6 | /code-review 1 | `--no-timer` で起こした後に `--timer-install` で張った保険を、記録の `no_timer` が反映しない（後の `--switch` が張らない） | 示せる（筋書き） | 無し | 記録だけ——docstring の「守らない」に書いた（直すと `run_loop` の終わりの書き込みと競合する） |

## 関門の採否（2 パス目）

| # | 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V2 | Verifier 2 | 反証 0 件。ただし別の周（#2068）の `check-all.py` が順番待ちの枠を持ち続け、テストと変異 5 件を走らせられなかった（直接の関数の呼び出しと静的読解だけ）。変異を当てる作業スクリプトを残した | — | — | 著者がその作業スクリプト（Verifier が設計した変異 5 件）を順番待ちに通して当てる（下の再開点） |
| C2-1 | /code-review 2 | C1-2 の直しで足した手順（`--timer-remove` → SIGTERM → `--switch`）では、張り直す保険から `--restart-on-cost` と間隔が落ち、`--switch` はそれを受けないので戻せない。`--interval` の拒否の文言も偽 | 示せる（コードの読み） | #13（この周の直しが足した手順が利用者に形を黙って落とさせる——後退） | 直す——7 の出力・公開ページ・拒否の文言に「戻すなら `--switch` の後に `--timer-install --interval … --restart-on-cost`」を足し、docstring の守らないに書いた（`--switch` に受けさせる形は採らない——張ってあれば前の形で張り直す規則と 2 通りになる） |
| C2-2 | /code-review 2 | `crontab -l` が「no crontab」以外で失敗する Linux（cron.deny など）では、`--no-timer` がまだ 4 で止まる | 示せる（偽の crontab を拒ませた試料。直す前の本体で 4） | #3・#15（後退） | 直す——`--no-timer` の外しが Stop なら警告して起こす |
| C2-3 | /code-review 2 | 保険が既定になったのに、Ctrl-C（130）で止めたループを次の発火が起こし直すことを、止めた時点で言わない | 示せる（試料: 130 で終わったときの出力） | 無し（#1948 の守らないにある振る舞い）——ただしこの周で全員の既定になり、利用者に見える誤りになる | 直す——ループが 130・負で終わり、保険が張ってあれば、起こし直すことと `--timer-remove` を出す |
| C2-4 | /code-review 2 | 道具の無い環境の `--no-timer --dry-run` が「張ってあれば外す」と言い、本番と食い違う | 示せる | #8 | 直す——「外すものは無い」と言う |
| C2-5 | /code-review 2 | 道具の無い Linux の `--switch` が `timer_command` の「crontab を起こせない」で 4 になり、`--no-timer` を名指さない（pre_existing） | 示せる | 無し（pre_existing）——直しが 1 行なので直す | 直す——道具が無ければ張ってある保険を読まず、5a が `--no-timer` を名指して 4 |
| C2-6 | /code-review 2 | `--switch` の 7 の案内（SIGTERM の前に `--timer-remove`）を保険の有無を見ずに出す。動いているループの台帳の書き込みと重なりうる | 示せる（出し分け: 試料） | 無し | 直す（出し分け）・記録だけ（台帳の書き込みの重なりは #1948 の残課題と同じ——docstring の守らないに写した） |

## 未解決の判断・確認待ち

- 仕様の穴 1・2・3（上）——推奨で進めた。確認の Issue は親が立てる。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2050-autopilot-default-timer`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2050`・起点 `51cadc77`・base の参照 `origin/main`（`refs/remotes/origin/HEAD`）・base の SHA `51cadc774412e7d1ca9b2efdccfbd29734d6677e`
- 割り目（手順 4）: 割らない（cruise の周）
- 周の途中の main の取り込み: `b6608647`（#2061 の `5a611276`。衝突なし。両側が 0.184.0 に上げていたので 0.185.0 に上げ直した——`a8cefeaa`）。関門の差分は `git diff 5a611276`（取り込んだ main の先端から）
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2050-verifier-1-20261218T102800Z.md`（dev-loop:dev-loop-verifier・sonnet。HEAD `a8cefeaa`）
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2050-code-review-1-20261218T104700Z.md`（HEAD `a8cefeaa`）
- Verifier 1 パス目: 反証 0 件（動的な検証は順番待ちで走らせられず）。/code-review 1 パス目: 指摘 6 件（C1-1〜C1-6）。直すは C1-1〜C1-4
- 2 つ目の割り目（2 パス目の前）: 割らない（cruise の周）
- 1 パス目の指摘対応の起点: `a8cefeaa`、終点: `da191778`（check-all: 88/138 回し失敗 0・50 は CACHED、test-autopilot-start は全体が OK）
- Verifier 2 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2050-verifier-2-20261218T125121Z.md`（dev-loop:dev-loop-verifier・sonnet。HEAD `da191778`）
- /code-review 2 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2050-code-review-2-20261218T125121Z.md`（HEAD `da191778`）
- Verifier 2 パス目: 反証 0 件（テストと変異は順番待ちで走らせられず）。/code-review 2 パス目: 指摘 6 件（C2-1〜C2-6）。直すは C2-1〜C2-6（C2-6 の台帳の重なりは記録だけ）
- 2 パス目の指摘対応の起点（狭いパスの起点）: `da191778`
- 陽性対照（2 パス目の直し）: 足した試料を直す前の本体（`da191778` の `autopilot-start.py`）に当てると 5 件が赤（「張っていない」の 1 件は陰性対照で緑のまま）、直した後は 0 件
- Verifier 2 パス目が設計した変異 5 件（作業スクリプト `/private/tmp/claude-503/s/321959324180/scratchpad/v2run/run.py`）を著者が順番待ちに通して当てた（HEAD `866befe5`）: 4 件が赤、「--no-timer の外しを無条件にする」は生き残り（外しの失敗を警告に落としたので起動の結果が同じ）→ `689da2e1` で道具の無い環境の `--no-timer` が警告を出さないことを見て、同じ変異で赤になることを確かめた
- 狭いパス（Verifier）: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2050-narrow-1-20261218T151420Z.md`（dev-loop:dev-loop-verifier・sonnet。差分 `da191778..689da2e1`）。反証 0 件——ただし順番待ちが別の周（#2068）の `check-all.py` で空かず、Verifier 自身はテストと変異を走らせられなかった。Verifier が設計した変異 7 件（作業スクリプト `/private/tmp/claude-503/s/321959324180/scratchpad/v2050/h.py`）は著者が順番待ちに通して当てた（結果 `/private/tmp/claude-503/s/321959324180/scratchpad/v2050-author.txt`）: 正しい本体で失敗 0、M1・M2・M3・M5・M6 が赤、**M4（中断の案内が負の終了を見ない）・M7（`timer_installed` が道具の無さを見ない）が生き残り**——狭いパスの指摘は直さず人間に渡す（PR コメント。下の「狭いパスの指摘」）

## 狭いパスの指摘（直さない——PR コメントで人間に渡す）

| # | 指摘 | 分類 |
| --- | --- | --- |
| N-1 | 変異 M4 が生き残る: ループがシグナルで終わった（負の終了コード）ときの中断の案内を、試料が見ていない（130 だけを見る）。コードは `code < 0` も見ている | 記録だけ（試料の強さの不足。振る舞いは直した形のまま） |
| N-2 | 変異 M7 が生き残る: `timer_installed` の道具の確かめを外しても試料の結果が同じ。cron は `timer_command` が Stop を投げて偽に落ちるので同値、launchd は plist のファイルを読むので launchctl が無くても張ってあると読む——macOS で launchctl だけが無い環境の案内の出し分けを試料が見ていない | 記録だけ（launchctl の無い macOS は現実に無い形） |
| N-3 | 道具の無い環境の「切り替え: 道具が無い」の試料は `--no-timer` が出力に在るかだけを見る（Verifier の判別の疑い）——直す前の本体では 0 でループを起こしていた（陽性対照で赤）ので判別している | 捨てる（陽性対照で判別を確かめた） |

```dev-loop-gates
周の base: 51cadc774412e7d1ca9b2efdccfbd29734d6677e
関門: Verifier 1 a8cefeaa 反証=0
関門: /code-review 1 a8cefeaa 指摘=6
関門: Verifier 2 da191778 反証=0
関門: /code-review 2 da191778 指摘=6
関門: 狭いパス da191778 689da2e1 反証=0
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
受入基準: 12 満たす
受入基準: 13 満たす
受入基準: 14 満たす
受入基準: 15 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 経験の還元

- 効いた行: なし（関門は台帳の行の番号を返さなかった）
- この周の起票: 0 件（cruise の子は起票しない。仕様の穴 1〜3 の確認の Issue と、追記 1・2・5 の Issue は親が立てる）
