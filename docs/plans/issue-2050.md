# Issue #2050: spec-loop autopilot の起動口の起動（初回・--resume）で再開の保険を既定で張る（--no-timer で外す）

- 出所: Issue #2050 の本文と、利用者（リポジトリの持ち主）が足したコメント（追記 1〜5）。
- **不在の周**——`/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）から委ねられた子の周。`AskUserQuestion` は使わない。
- 台帳の確かめた線（出所: 利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / 実機確認 = Refs でマージ / マージ = 関門を通ればマージ / 周の途中の課題 = 台帳に足して直す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **minor**（プラグイン `spec-loop` 0.183.0 → 0.184.0。起動口の既定の振る舞いを変える——0.x なので壊れる変更も minor。移行は docstring と公開ページに書く）。並行の #2061 も spec-loop を上げるので、マージの直前の取り込みで親が扱う。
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
| 15 | 保険を張れない OS では、既定の起動は 4 でループを起こさず（台帳も戻さない）、`--no-timer` なら止まらずに起こす | 素の起動・`--no-timer` | テスト（`SPEC_LOOP_TIMER_PLATFORM=win32`） |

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
   - (A) ふだんの起動と同じく既定で張る。ただし前のループを `--no-timer` で起こしていれば（`-run.json` の `no_timer`）引き継いで張らない（cruise の `--switch` の #2049 と同じ形）。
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

## 未解決の判断・確認待ち

- 仕様の穴 1・2・3（上）——推奨で進めた。確認の Issue は親が立てる。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2050-autopilot-default-timer`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2050`・起点 `51cadc77`・base の参照 `origin/main`（`refs/remotes/origin/HEAD`）・base の SHA `51cadc774412e7d1ca9b2efdccfbd29734d6677e`
- 割り目（手順 4）: 割らない（cruise の周）

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。仕様の穴 1〜3 の確認の Issue と、追記 1・2・5 の Issue は親が立てる）
