#!/usr/bin/env python3
r"""spec-loop の autopilot（#789）を外から繰り返し起こすループ（外側のループ。#850）。台帳（`autopilot-ledger.py`。#848）の `status` が
`running` のあいだだけ `claude -p` を 1 回ずつ起こし、使用量の上限に当たったら解除の時刻まで待って起こし直す。

    python3 <spec-loop の根>/scripts/autopilot-loop.py <版> [--max-launches 20] [--max-stalls 2] [--max-same-state 3] \
        [--limit-wait 1800] [--max-limit-wait 21600] [--max-total-usd <ドル>] [--autocompact-window <トークン数>] [--claude claude] [--prompt "/spec-loop:autopilot <版>"] \
        [-- <claude に足す引数> …]

**ふつうは起動口 `autopilot-start.py`（#1944）が、settings を作り直して点検し、長期トークンの起動口を `--claude` に、settings を `-- --settings` に渡してこれを起こす。**
直に起こすなら: 長期トークン（#584）で起こすときは、dev-loop の起動口を `--claude` に渡す——`--claude "bash <dev-loop の skills/dev-loop>/scripts/launch-with-long-token.sh"`
（アカウントを分けるなら起動口の決まりどおり `… launch-with-long-token.sh --account <名前>`）。起動口は受けた引数をそのまま `claude` に渡す。

## なぜ在るのか（#789・#790）

#789 の試作の外側のループ（手で書いた bash）は、`phase` が `done`・`stopped` のときだけ終わる作りで、エージェントが止まったことを `status` に書いても気づかず、
前進を台帳のファイルのハッシュで見ていたので、時刻と回数を書き換えるだけの起動を前進と数え、**約 15 時間・約 1,900 回 `claude -p` を空回りさせた**（#790）。
このループは、起こすかを台帳の `status` の 1 欄だけで決め（`autopilot-ledger.py status` の終了コード）、前進を進捗の欄（`autopilot-ledger.py progress`）だけで比べる。

**cruise の外側のループ（dev-loop の `skills/cruise/scripts/outer-loop.py`。#791）を写した形だが、import も相対パスでの呼び出しもしない**——spec-loop だけを
入れた利用者に dev-loop が在るとは限らず、プラグインをまたいで相対パスで指せない（`autopilot-ledger.py` の `main_worktree` の写しと同じ理由）。
**写しは `notify`・`stop_child`・`cost_of`・`read_cost` の 4 関数と、使用量の上限の読み方の `pause`・`epoch`・`shown`・`read_limit` の 4 関数と定数
`LIMIT_MARGIN`・`OK_LIMIT_STATUSES`・`LIMIT_TEXT`・`LIMIT_EPOCH`・`WEEKLY_TEXT`（#1872。元は cruise の `outer-loop.py`）と、#1167 の窓の `parse_window`・`window_flag`・`window_override_note` の 3 関数と定数（元は `child-cycle.py`）**で、元とずれないことを `scripts/test-autopilot-loop.py`（リポジトリの根）が関数のソースを突き合わせて見る。
ループの本体は、cruise に無い止め方（同じ状態での起動の上限）を持つので写しにしていない——使用量の上限の待ち方（解除の時刻・`--limit-wait`・`--max-limit-wait`・
時刻の読めない週の上限で止まる）は cruise の外側のループと同じ決まりである（#1872）。

## 1 回の起動

台帳 `<版>`（このスクリプトの隣の `autopilot-ledger.py`）について、

1. `autopilot-ledger.py status <版>` を走らせる。**0（`running`）のときだけ続ける**——3（`stopped`）・5（`done`）・4（判定できない）・表に無い値では起こさずに止まる。
2. `autopilot-ledger.py progress <版>`（`phase`・`cycle`・`stage`・`commit` だけの 1 行。`updated` などを含まない）を控える。
3. 起動の総数が `--max-launches` に達していれば、起こさずに止まる。**同じ `progress` から起こした起動（使用量の上限で終わったものを除く）が `--max-same-state` 回に
   達していれば、起こさずに止まる**——段を行き来させる（A→B→A→B…）起動は毎回 `progress` が変わって前進なしに数えられないので、こちらで止める（#858 の C1-5）。
   **`--max-total-usd` を渡したなら**、費用を取れなかった起動が 1 つでもあれば（12）、取れた分の合計が上限以上なら（11）、起こさずに止まる（下の「費用の数え方」）。
4. メインの作業ツリー（台帳の場所——`autopilot-ledger.py path` から）を cwd に、標準入力を閉じて

       <--claude> -p <--prompt> --output-format stream-json --verbose --append-system-prompt <追記> [--autocompact <トークン数>] [<足す引数> …]

   を起こし、終わるのを待つ。標準出力と標準エラーは台帳の隣の `spec-autopilot-v<版>-loop/` に起動ごとのファイルで残す（使用量の上限を読むため）。
   環境には **`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`** を置く——`-p` はターンを閉じた後の背景のタスクを上限の時間しか待たずに止める（#633。
   cruise の `outer-loop.py` と同じ。0 で止めずに待つことは測っていない）。利用者の環境に別の値があっても 0 で上書きし、上書きしたことを出す。
   **環境に `SPEC_LOOP_TLC_CACHE_DEFAULT=1` も置く**（#1980）——同梱の `check-formal-rerun.py`・`formal-statechart.py` が `--cache` を付けなくても TLC の結果のキャッシュを使い、
   変わっていないモデルの走らせ直し・時間切れの状態遷移図を毎回走らせない（`tlc-cache.py` の docstring）。**利用者の環境に値があれば上書きしない**（`0` で外せる）。
   **`--autocompact-window <値>` を渡したときだけ、起こす `claude` に `--autocompact <トークン数>` を足す**（#1167。**既定は渡さない**——渡さなければ起動コマンドは今と変わらない）。
   値の書式（数字だけ・`400k`・`1M`）・範囲（100000〜1000000）・トークン数への正規化・環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` に上書きされるときの表示は、cruise の
   `child-cycle.py` の `parse_window`・`window_flag`・`window_override_note` と同じ（**写しで、import も相対パスの呼び出しもしない**——上と同じ理由。ソースが一致することはテストが見る）。
   **書式・範囲の誤りは 2（起動の前）。** 窓は最初の起動の前に 1 度だけ出し、環境変数があれば効かないとも言う。
   **追記（`APPEND`）は、非対話の起動の決まりを渡す**——`status` が `running` でなければ何もせず台帳も書き換えずに終える・進めるのは次の 1 単位まで
   （#790 の直し方の「ループが終われなかったときの二重の歯止め」）。原本は入口のスキル（#849）で、追記は短く指すだけにする。
5. その起動の費用を数え（下の「費用の数え方」）、`費用:` の行に出す。
6. **出力に使用量の上限の印があれば**（下の「上限の読み方」）、解除の時刻に `LIMIT_MARGIN` 秒（既定 60）を足した時刻まで待って（時刻が読めなければ
   `--limit-wait` 秒）、1 に戻る。**待つ前に `status` を見て、0 でなければ待たずに 1 に戻る**（#1874。上限で終わったその起動の中で `done`・`stopped` になったなら、解除の時刻まで待たずに 0・3 で止まる）。
   **待つ前に、4 と同じ費用の上限を見る**——上限に達していれば待たずに止まる（何時間も待ってから止まらない）。待つ時間が `--max-limit-wait` 秒を超えるなら待たずに止まる（週の上限で何日も黙って待たない）。
   **待つ前に、起動の総数が `--max-launches` に達した・その起動の後の `progress` から起こした回数が `--max-same-state` に達したなら、待たずに 1 に戻る**（#1874。待った後も起こせないので、すぐ 7・9 で止まる）。
   **上限の起動は、前進なしにも同じ状態の回数にも数えない**（前進があれば前進なしの数を 0 に戻す）。**起動の総数には数える**——上限が続いても無限には回らない。
7. 上限の印が無く、`claude` が 0 以外で終わった・起こせなかったら止まる（ログインの期限切れなどで、何も進めずにすぐ終わる起動を繰り返さない）。
8. もう一度 `progress` を取り、2 と同じなら「前進なし」を 1 つ数える。**続けて `--max-stalls` 回になったら止まる**。変わっていれば数を 0 に戻す。

止まるときは、理由と費用（`費用: 取れた分の合計 …`）を標準出力の最後の行に出し、**通知する**（`osascript` が在れば macOS の通知。本文は argv で渡し、AppleScript の文字列に埋め込まない）。

### 上限の読み方

**原本は cruise の `outer-loop.py` の「上限の読み方」で、ここは写しの説明である**（#1872）。

出力（標準出力と標準エラー）の各行を JSON として読めれば、

- `type` が `rate_limit_event` の**最後の 1 つ**の `rate_limit_info.status` が `allowed`・`allowed_warning`・無し以外なら上限。`resetsAt`（UNIX 秒）が数なら解除の時刻。
- `type` が `result` で `api_error_status` が 429 なら上限。`is_error` が真なら、その `result` の文も下の文言で読む。
- `type` が `assistant` で `error` が `rate_limit` の行（トランスクリプトの記録の形）なら上限。`quotaLimits.resetsAt` が数なら解除の時刻。
  **ほかの `type` の `error` は見ない**（`api_retry` のような途中の再試行の印）。

JSON として読めない行は、文言 `usage limit reached`・`hit your limit`・`hit your session limit`・`hit your weekly limit`・`hit your usage limit`・
`reached your session limit`・`reached your weekly limit`・`reached your usage limit`（大文字小文字を区別しない）で上限と読み、どれの後ろでも `|<10 桁の数>` が続けば解除の時刻とする。
**その行（か `result` の文）に `weekly limit` があれば週の上限と読み、解除の時刻が読めなければ待たずに 10 で止まる**（#1872）。
**「limit reached」だけの文（`spending limit reached` など）は上限と読まない。** **JSON の中のアシスタントの文は読まない**——文が #790 のことを語っただけで上限と読まない。

**`claude` が 0 で終わり、最後の `result` が `is_error` でなければ、上の印があっても上限と読まない**——最後まで走りきった起動で、途中の再試行の印で待たない。
解除の時刻に使うのは数だけで、真偽値・NaN は読めないものとして扱う。**ミリ秒のように桁の多い値・無限・float に収まらない整数は、遠い時刻として読み、待ちが長すぎるので 10 で止まる**（単位は測っていない）。
**`rate_limit_event` で上限と決まったときは、解除の時刻もその event の `resetsAt` だけから読む**（無ければ読めない）——前の行の別の上限の時刻を引き継がない。

### 費用の数え方（#992）

- 起動の出力（stream-json）の**最後の** `result` の `total_cost_usd`。`result` が無い・その値が無い・数でない（真偽値・文字列）・負・有限でない・
  float に収まらない整数なら、**取れなかった起動**として数え、0 と数えない（読み方は cruise の `outer-loop.py` の `cost_of`・`read_cost` の写し）。
  **使用量の上限で終わった起動も数える**（費用が載っていれば足し、無ければ取れなかった起動）。`claude` を起こせなかった起動は数えない。
- **合計は、このループの起動の中だけ**——ループを起こし直すと 0 から数える（起動ごとの出力は残る）。**台帳には書かない**——
  `autopilot-ledger.py progress` に費用の欄は無く、前進の判定に混ざらない。
- **上限（`--max-total-usd`）は目安である**——`total_cost_usd` は API の料金に換算した推定で、サブスクリプションの利用枠そのものではなく、
  1 回の起動の途中では止めないので、最後の起動の分だけ上限を超えうる。**使用量の上限の待ちの代わりにはならない**（あれは利用枠の上限で、こちらは推定の金額）。
- **止まった行（通知の本文）には、上限を渡していなくても毎回費用を出す**——取れた分の合計・起動の回数と取れなかった回数（何回目か）。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 済んだ——`status` が 5（`done`） |
| 2 | 引数が違う（版の形——正の整数で先頭に 0 を付けない・桁が `int()` の上限を超える・上限が 1 未満・待ちが負・`--max-total-usd` が正の有限の数でない・`--autocompact-window` の書式と範囲・`--claude` を語に分けられない・`--prompt` が空）。**通知しない**（引数を読む前に止まる） |
| 3 | 止まった——`status` が 3（`stopped`）。理由と利用者に頼むことは `autopilot-ledger.py status <版>` の出力（止まった行にも写す） |
| 4 | 判定できなかった——`status` が 4 か表に無い値・`progress` が 0 以外・台帳の場所を決められない・出力の置き場を作れない・ループの中の予期しない例外。**「済んだ」とも「止まった」とも答えていない** |
| 6 | 前進なし——`progress` の変わらない起動が続けて `--max-stalls` 回 |
| 7 | 起動の上限——`--max-launches` 回起こした後も `status` が 0 |
| 8 | `claude` が 0 以外で終わった（使用量の上限と読めない）・起こせなかった |
| 9 | 同じ状態での起動の上限——同じ `progress` から（使用量の上限で終わらなかった）起動を `--max-same-state` 回起こした（段の行き来） |
| 10 | 使用量の上限の解除が遠い——待つ時間が `--max-limit-wait` 秒を超える・時刻の読めない週の上限 |
| 11 | 費用の上限——取れた分の合計が `--max-total-usd` 以上（次を起こす前と、使用量の上限を待つ前に見る） |
| 12 | 費用を取れない——`--max-total-usd` を渡したのに、費用を取れなかった起動がある（上限を守れると言えない） |
| 130 | 中断された（Ctrl-C・SIGTERM・SIGHUP。待ちの中も。起動時に無視させられていたシグナルは除く） |

## 何を守り、何を守らないか

守る:

- **`status` が 0 のときだけ `claude` を起こす**——起動の前に毎回見て、3・4・5・表に無い値では起こさずに止まる（`phase` は見ない。#790）。
- **前進は `progress` で比べる**——台帳のファイルのまま比べない（`updated` だけの書き換えを前進に数えない）。
- **`progress` を読めなければ止まる（4）**——読めない要約を「前進なし」「前進あり」のどちらにも数えない。
- **前進なしの起動が続けて `--max-stalls` 回になったら止まる。**
- **前進があったら、前進なしの数を 0 に戻す**——続けてでない前進なしで止めない。
- **起動の総数が `--max-launches` に達したら、起こさずに止まる**——使用量の上限で終わった起動も数える。
- **同じ `progress` から起こした起動が `--max-same-state` 回に達したら、起こさずに止まる**——段の行き来で前進なしに掛からない空回りを止める（#858 の C1-5）。
- **上限の印が無いまま `claude` が 0 以外で終わった・起こせなかったら止まる。**
- **出力に使用量の上限の印があれば、`claude` の失敗にせず、待ってから次の判定に戻る。**
- **解除の時刻が読めれば、その時刻に `LIMIT_MARGIN` 秒を足した時刻まで待つ。**
- **解除の時刻が読めなければ `--limit-wait` 秒待つ。**
- **待つ時間が `--max-limit-wait` 秒を超えるなら、待たずに止まる（10）。**
- **時刻の読めない週の上限（文言 `weekly limit`）は、待たずに止まる（10）**（#1872）。
- **上限で終わった起動は、前進なしに数えない。**
- **上限で終わった起動は、同じ状態の回数に数えない。**
- **上限で終わった起動でも、前進があれば前進なしの数を 0 に戻す。**
- **トランスクリプトの形（`error` が `rate_limit` のアシスタントの行）では `quotaLimits.resetsAt` を解除の時刻に読む。**
- **JSON でない行は上の 8 つの文言だけを上限と読む**——「limit reached」だけの文（`spending limit reached` など）を上限と読まない。
- **`|<10 桁>` は、どの文言の後ろでも解除の時刻に読む。**
- **`claude` が 0 で終わり、最後の `result` が成功なら上限と読まない**——途中の再試行の印（`api_retry` など）で待たない。
- **解除の時刻が時刻として表せない値（ミリ秒など）でも、例外にせず 10 で止まる。**
- **解除の時刻が float に収まらない整数でも、例外にせず 10 で止まる。**
- **`quotaLimits` が辞書でなくても例外にせず、時刻の読めない上限と読む。**
- **`rate_limit_event` で上限と決まったら、解除の時刻はその event からだけ読む**——前の行の別の上限の時刻を引き継がない。
- **上限と読めない失敗は、`progress` を読む前に 8 で止まる**——台帳が読めなくても `claude` の失敗の理由を隠さない。
- **`allowed_warning` の `rate_limit_event` と、JSON の中のアシスタントの文の「usage limit」を上限と読まない。**
- **`rate_limit_event` は最後の 1 つで決める**——途中で拒まれて後で `allowed` に戻った起動を上限と読まない。
- **引数を読めた後の止まるすべての経路で通知する**——済んだ・止まった・判定できない・前進なし・起動の上限・同じ状態の上限・`claude` の失敗・解除が遠い・費用の上限・費用を取れない・
  中断（`claude` の実行中も待ちの中も）・ループの中の予期しない例外。
- **`claude` の cwd はメインの作業ツリー**——worktree の中・サブディレクトリから呼んでも同じ。
- **`claude` の環境に `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` を置く**——利用者の環境に無くても、別の値があっても（上書きしたと出す）。
- **`claude` の環境に `SPEC_LOOP_TLC_CACHE_DEFAULT=1` を置く**（#1980）——利用者の環境に無いとき。
- **利用者の環境の `SPEC_LOOP_TLC_CACHE_DEFAULT` の値は上書きしない**（#1980。`0` で外せる）。
- **`--append-system-prompt` で追記（`APPEND`）を渡す。**
- **`--autocompact-window` を渡したときだけ、起こす `claude` に `--autocompact <トークン数>` を足す**（#1167）——渡さなければ起動コマンドは変えない。
- **窓はトークン数（100000〜1000000）の整数に正規化し、範囲の外・書式の誤りは起動の前に 2 で拒む**——`parse_window` は `child-cycle.py` の写しで、ソースが一致する。
- **渡した窓を起動の前に 1 度出し、環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` が設定されていれば効かないと言う**——設定されていなければ・窓を渡さなければ言わない。
- **`--output-format stream-json --verbose` を付けて起こす**——上限を `rate_limit_event`・`result` で読むため。
- **`--claude` に渡したコマンドに、`-p` と同じ引数を渡す**——長期トークンの起動口（`launch-with-long-token.sh`）を挟んでも、`claude` が同じ引数を受ける。
- **版は正の整数だけで、先頭の 0 と桁が `int()` の上限を超える値を 2 で拒む**——台帳と同じ形（`autopilot-ledger.py` が `03` を拒むので、ここで別の台帳を指さない）。
- **起動時に無視させられていた SIGTERM・SIGHUP（`nohup` の SIGHUP など。SIG_IGN）にはハンドラを置かない**——無視したまま回り続ける（cruise の `outer-loop.py` と同じ。#820）。
- **中断されたら、`claude` にまず SIGTERM を送って `GRACE` 秒（既定 10）終わるのを待ち、終わらなければ SIGKILL で止める**——`claude` を残したまま終わらない。
- **`notify`・`stop_child`・`cost_of`・`read_cost` は cruise の `outer-loop.py` の写しで、ソースが一致する**（テストが突き合わせる。費用の値の読み方の「守る」は `outer-loop.py` を正とする）。
- **`pause`・`epoch`・`shown`・`read_limit` と定数 `LIMIT_MARGIN`・`OK_LIMIT_STATUSES`・`LIMIT_TEXT`・`LIMIT_EPOCH`・`WEEKLY_TEXT` は cruise の `outer-loop.py` の写しで、ソースが一致する**（#1872。テストが突き合わせる）。
- **費用の読めない起動を 0 と数えない**——取れなかった起動として数える（#992）。
- **使用量の上限で終わった起動の費用も数える。**
- **起こせなかった起動は、費用を数える起動に入れない。**
- **取れた分の合計が `--max-total-usd` 以上なら、次を起こさずに止まる（11）**——ちょうど上限でも起こさない。
- **使用量の上限を待つ前にも費用の上限を見て、達していれば待たずに止まる（11）。**
- **`--max-total-usd` を渡したなら、費用を取れなかった起動があれば、次を起こさずに止まる（12）。**
- **`--max-total-usd` を渡さなければ、費用を取れなくても止めない**——止まった行に数を出すだけ。
- **止まった行（通知の本文）に、費用の合計と取れなかった起動の数を出す**——上限を渡していなくても・費用で止まったのでなくても。
- **中断・例外で終わった起動を、取れなかった起動として数える**（#992 の 1 パス目）。
- **使用量の上限を待つ前に費用の上限に達していても、済んだ・止まったなら待たずに上の判定に戻る**——済んだ台帳を「費用の上限」と言わない（#992 の 1 パス目）。
- **上限で終わった起動の中で済んだ・止まったなら、費用の上限が無くても、待たずに上の判定に戻る**（#1874）——0・3 で止まる通知を解除の時刻まで遅らせない。
- **上限で終わった起動で起動の総数が `--max-launches` に届いたなら、待たずに上の判定に戻る**（#1874）——待った後も起こせないので、7 を解除の時刻まで遅らせない。
- **上限で終わった起動の後の `progress` から起こした回数が `--max-same-state` に達していれば、待たずに上の判定に戻る**（#1874）——9 を解除の時刻まで遅らせない。
- **済んだ・止まったの判定は、起動の前の費用の上限より先。**

守らない:

- **本物の `claude -p` が使用量の上限で何を出して終わるか**——上の「上限の読み方」は、cruise の `references/child-process.md` の表 3（子の出力に `rate_limit_event` と
  `result` の `api_error_status` が載る。試しでは `allowed` しか見ていない）と、トランスクリプトの記録の形（`scripts/count-usage-limit-resumes.py`）から決めた想定である。
  上限は狙って作れないので、本物で確かめていない。**読めなかった上限は、`claude` が 0 以外で終わったなら `claude` の失敗（8）、0 で終わったなら前進なし（続けて `--max-stalls` 回で 6）か
  同じ状態での起動の上限（9）として止まって通知する**——空回りはしないが、待って再開もしない。
- **表示の時刻（`resets 6pm` など）を読むこと**——時間帯に依るので読まず、`--limit-wait` 秒待つ。
- **入口（#849）の名前・引数と、入口が追記に従うか**——既定の `--prompt` は #789 の例の名前で、入口が決まったら `--prompt` で合わせる。
  入口が `stopped` で台帳を書き換えない・1 単位で止めることは、このループからは確かめない（止めるのは `status` と `progress` の判定）。
- **台帳と実物（コミット・PR）が一致しているか**——`status` も `progress` も台帳の値だけで決める（`autopilot-ledger.py` の「守らない」）。
- **通知が見えること**——`osascript` が 0 で終わったかも見ない。`osascript` の無い環境（macOS 以外）では通知を出さない（理由は標準出力に出る）。
- **1 回の起動の長さ**——`claude` を待つだけで、時間で打ち切らない。
- **窓が実際に効くか**——`--autocompact` を渡すまでである。実物の `claude` で窓が効くことを確かめたのは cruise の子プロセスの起動口（`child-cycle.py`。小さな呼び出し）で、
  この外側のループが起こす実物の autopilot では確かめていない。環境変数に上書きされるかは、起動した時点の環境の値で言うだけで、settings の `env` が重ねる値は読まない。
- **`claude` の版・許可モード・モデル・認証**——足す引数（`--` の後ろ）と `--claude` で利用者が決める。長期トークンの起動口が読めない（キーチェーンに無い）なら、起動口が
  0 以外で終わるので 8 で止まる。
- **同じ台帳を回すループ・対話のセッションが他に走っていないか**——台帳を書くのは 1 体である。
- **出力の置き場（`spec-autopilot-v<版>-loop/`）を消すこと・大きさ**——起動ごとにファイルが増える。
- **本物の `total_cost_usd` が何を含むか**——cruise の `outer-loop.py` の「守らない」と同じ（1 回だけ測った（2026-11-15・Claude Code 2.1.325・haiku・背景の `Agent` 1 体）——`result` は 3 つで、`total_cost_usd` はどれも同じ値だった。`modelUsage` のキャッシュ読みの累計は親の 2 ターンの `usage` の和より大きかった（差を背景の体の分と読んでいるが、差は引き算の残りで、体の `usage` と突き合わせてはいない）。3 つが同じ値なので、最初と最後のどちらを読むかもこの 1 回では分けられない。判定役を回す実際の起動では測っていない）。
  使用量の上限・中断で終わった起動の `result` に費用が載るかも測っていない（載らなければ取れなかった起動になる）。
  **`--max-total-usd` を渡したループでは、費用の載らない使用量の上限の起動は、待って再開せずに 12 で止まる**——上限を守れると言えないので。
- **上限を超えないこと**——判定は起動と起動の間（と使用量の上限の待ちの前）だけで、起動の途中では止めない。値は API の料金に換算した推定である。
- **ループを起こし直した後の合計**——このループの起動の中だけを数える（台帳に書かないので、前のループの分を数える出所が無い）。
"""

import argparse
import datetime
import json
import math
import os
import re
import signal
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

LEDGER = Path(__file__).resolve().parent / "autopilot-ledger.py"
BG_CEILING = "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"
TLC_CACHE_DEFAULT = "SPEC_LOOP_TLC_CACHE_DEFAULT"  # 同梱の tlc-cache.py の DEFAULT_ENV と同じ名前（#1980。テストが突き合わせる）
GRACE = 10  # 中断のとき claude の後始末を待つ秒数（過ぎたら SIGKILL）
LIMIT_MARGIN = 60  # 解除の時刻のあと、起こし直すまでに足す秒数

# auto-compact の窓（#1167）。**cruise の `child-cycle.py` の `parse_window`・`window_flag`・`window_override_note` と定数の写し**——プラグインをまたいで読み込まない（上の理由）。
# ソースが一致することを `scripts/test-autopilot-loop.py` が見る
AUTOCOMPACT_ENV = "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
WINDOW_MIN, WINDOW_MAX = 100_000, 1_000_000
WINDOW_FORM = re.compile(r"([0-9]{1,12})([kKmM]?)")  # ASCII の数字だけ。桁を絞って `int()` の桁数の上限に当たらない
# 非対話の起動の決まり（#850）。原本は入口のスキル（#849）——ここは #790 の二重の歯止めを短く渡すだけ
APPEND = (
    "この起動は spec-loop の autopilot の外側のループ（autopilot-loop.py）が起こした非対話の起動で、利用者は応答しない（#850）。"
    "台帳（autopilot-ledger.py）の status が running でなければ、何もせず、台帳も書き換えずに終える。"
    "進めるのは台帳の次の 1 単位までにする。進められないなら、確かめた回数・時刻・「変わらず」を台帳に書かずに終える"
    "——止まるなら status=stopped と reason・next を書く。"
)
TITLE = "spec-loop の autopilot の外側のループが止まりました"
OK_LIMIT_STATUSES = (None, "allowed", "allowed_warning")
LIMIT_TEXT = re.compile(r"usage limit reached|hit your (?:session |weekly |usage )?limit|reached your (?:session |weekly |usage )limit", re.IGNORECASE)
LIMIT_EPOCH = re.compile(r"(?:usage limit reached|hit your (?:session |weekly |usage )?limit|reached your (?:session |weekly |usage )limit)\|(\d{10})\b", re.IGNORECASE)
WEEKLY_TEXT = re.compile(r"weekly limit", re.IGNORECASE)

EXIT_DONE = 0
EXIT_USAGE = 2
EXIT_STOPPED = 3
EXIT_UNKNOWN = 4
EXIT_STALLED = 6
EXIT_LIMIT = 7
EXIT_CLAUDE = 8
EXIT_SAME_STATE = 9
EXIT_LIMIT_FAR = 10
EXIT_BUDGET = 11
EXIT_COST_UNKNOWN = 12
EXIT_INTERRUPTED = 130


def parse_window(text):
    """窓の指定をトークン数の整数にする。数字だけ（トークン数）・`k`（千）・`M`（百万）。読めない・範囲（100000〜1000000）の外なら ValueError。"""
    form = WINDOW_FORM.fullmatch(text) if isinstance(text, str) else None
    if form is None:
        raise ValueError(f"窓の書式が違う: {text!r}（数字だけ（トークン数）・400k・1M の形）")
    tokens = int(form.group(1)) * {"": 1, "k": 1000, "m": 1_000_000}[form.group(2).lower()]
    if not WINDOW_MIN <= tokens <= WINDOW_MAX:
        hint = "（数字だけはトークン数——400k と書けば 400000）" if not form.group(2) and tokens < WINDOW_MIN else ""
        raise ValueError(f"窓が範囲の外: {text!r} は {tokens} トークン（{WINDOW_MIN}〜{WINDOW_MAX}）{hint}")
    return tokens


def window_flag(tokens):
    """子の `claude` に足す引数。窓を渡さなければ空（起動コマンドを変えない）。"""
    return [] if tokens is None else ["--autocompact", str(tokens)]


def window_override_note(tokens, env):
    """渡した窓が環境変数に上書きされて効かないなら、そう言う 1 行。窓を渡していない・環境変数が無い（空）なら None。"""
    value = env.get(AUTOCOMPACT_ENV)
    if tokens is None or value is None or not str(value).strip():
        return None
    return (f"窓 {tokens} は効かない: 環境変数 {AUTOCOMPACT_ENV}={str(value).strip()[:40]!r} が設定されていて、"
            "--autocompact より優先される（効くのは環境変数の値）")


def ledger(*args):
    """(終了コード, 標準出力)。起こせなければ (None, 理由)。"""
    try:
        r = subprocess.run([sys.executable, str(LEDGER), *args], capture_output=True, text=True)
    except OSError as exc:
        return None, f"autopilot-ledger.py を起こせない: {exc}"
    if r.stderr:
        sys.stderr.write(r.stderr)
    return r.returncode, r.stdout


def progress(version):
    code, out = ledger("progress", version)
    return out if code == 0 else None


def notify(body):
    if not shutil.which("osascript"):
        return
    # 値は argv で渡す（AppleScript の文字列に埋め込まない）
    script = ("on run argv\n"
              "display notification (item 1 of argv) with title (item 2 of argv)\n"
              "end run")
    try:
        subprocess.run(["osascript", "-e", script, body, TITLE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def pause(seconds):
    """使用量の上限の解除を待つ（テストが差し替える）。"""
    time.sleep(seconds)


def epoch(value):
    """解除の時刻（UNIX 秒）を float で。読めなければ None（数でない・真偽値・NaN）。無限と float に収まらない整数は無限（遠い時刻）。"""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        value = float(value)
    except OverflowError:  # 桁の多すぎる整数——例外にせず遠い時刻として読む
        return math.inf
    return None if math.isnan(value) else value


def shown(reset):
    """解除の時刻の表示。表せない値（ミリ秒で桁が多い、など）でも例外にしない。"""
    try:
        return f"解除 {datetime.datetime.fromtimestamp(reset, datetime.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    except (ValueError, OverflowError, OSError):
        return f"解除 {reset}（時刻として表せない）"


def read_limit(paths, rc):
    """(上限か, 解除の時刻（UNIX 秒）か None, 週の上限か)。出力のファイルを読む。"""
    limited, reset, weekly, last_event, last_result = False, None, False, None, None
    for path in paths:
        try:
            lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                event = json.loads(line)
            except (ValueError, RecursionError):
                event = None
            if not isinstance(event, dict):
                if LIMIT_TEXT.search(line):
                    limited = True
                    weekly = weekly or bool(WEEKLY_TEXT.search(line))
                    m = LIMIT_EPOCH.search(line)
                    if m:
                        reset = int(m.group(1))
                continue
            kind = event.get("type")
            if kind == "rate_limit_event":
                last_event = event.get("rate_limit_info") or {}
            elif kind == "result":
                last_result = event
                if event.get("api_error_status") == 429:
                    limited = True
                text = event.get("result")
                if event.get("is_error") and isinstance(text, str) and LIMIT_TEXT.search(text):
                    limited = True
                    weekly = weekly or bool(WEEKLY_TEXT.search(text))
                    m = LIMIT_EPOCH.search(text)
                    if m:
                        reset = int(m.group(1))
            elif kind == "assistant" and event.get("error") == "rate_limit":
                limited = True
                quota = event.get("quotaLimits")
                at = epoch(quota.get("resetsAt")) if isinstance(quota, dict) else None
                if at is not None:
                    reset = at
    if isinstance(last_event, dict) and last_event.get("status") not in OK_LIMIT_STATUSES:
        limited = True
        reset = epoch(last_event.get("resetsAt"))  # 上限を決めた event の時刻だけ——前の別の上限の時刻を引き継がない
    if rc == 0 and isinstance(last_result, dict) and not last_result.get("is_error"):
        return False, None, False  # 最後まで走りきった起動——途中の再試行の印で待たない
    return limited, reset, weekly


def cost_of(value):
    """費用の値を float で。読めなければ None——数でない・真偽値・負・有限でない・float に収まらない整数を 0 と読まない。"""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        value = float(value)
    except OverflowError:  # 桁の多すぎる整数——例外にせず読めないものとして扱う
        return None
    return value if math.isfinite(value) and value >= 0 else None


def read_cost(path):
    """その起動の費用（出力の最後の `result` の `total_cost_usd`）。`result` が無い・値が読めなければ None。"""
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    last = None
    for line in lines:
        try:
            event = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(event, dict) and event.get("type") == "result":
            last = event
    return cost_of(last.get("total_cost_usd")) if last is not None else None


class Costs:
    """このループの起動の中の費用（#992）。台帳には書かない——`progress` に混ぜない。"""

    def __init__(self):
        self.known = 0.0
        self.launches = 0  # 費用を数えた起動（起こせなかった起動は入れない）
        self.missing = []  # 取れなかった起動の番号

    def add(self, n, cost):
        self.launches += 1
        if cost is None:
            self.missing.append(n)
        else:
            self.known += cost

    def summary(self):
        line = f"取れた分の合計 ${self.known:.2f}・起動 {self.launches} 回のうち取れなかった {len(self.missing)} 回"
        if self.missing:
            line += "（" + "・".join(f"{n} 回目" for n in self.missing) + "）"
        return line


def over_budget(args):
    """費用で止まるなら (終了コード, 理由)、止まらないなら None。上限を渡していなければ止めない。"""
    if args.max_total_usd is None:
        return None
    if args.costs.missing:
        return EXIT_COST_UNKNOWN, f"費用を取れない起動がある——上限 ${args.max_total_usd:.2f} を守れると言えないので起こさない"
    if args.costs.known >= args.max_total_usd:
        return EXIT_BUDGET, f"費用の上限 ${args.max_total_usd:.2f} に達した（status は running のまま）"
    return None


def launch(args, main_tree, logs, n):
    """(終了コード か None, 出力のファイルの組)。"""
    cmd = [*args.claude_cmd, "-p", args.prompt, "--output-format", "stream-json", "--verbose",
           "--append-system-prompt", APPEND, *window_flag(args.window), *args.extra]
    env = dict(os.environ)
    if env.get(BG_CEILING) not in (None, "0"):
        print(f"{BG_CEILING}={env[BG_CEILING]} を 0 で上書きした")
    env[BG_CEILING] = "0"
    env.setdefault(TLC_CACHE_DEFAULT, "1")  # 利用者の値（`0` で外す）は残す（#1980）
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out, err = logs / f"{n:03d}-{stamp}.out", logs / f"{n:03d}-{stamp}.err"
    print(f"起こす: {shlex.join(cmd[:3])} …（cwd: {main_tree}・出力: {out}）", flush=True)
    proc = None
    try:
        with open(out, "wb") as fo, open(err, "wb") as fe:
            proc = subprocess.Popen(cmd, cwd=main_tree, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe, env=env)
            return proc.wait(), (out, err)
    except OSError as exc:
        print(f"claude を起こせない: {exc}", file=sys.stderr)
        return None, (out, err)
    except BaseException:  # 中断（Ctrl-C・SIGTERM・SIGHUP）——`subprocess.run` のようにいきなり SIGKILL にしない
        if proc is not None:
            stop_child(proc)
        raise


def stop_child(proc):
    """claude に SIGTERM を送り、`GRACE` 秒待っても終わらなければ SIGKILL。"""
    try:
        proc.terminate()
    except OSError:
        pass
    try:
        proc.wait(timeout=GRACE)
    except BaseException:  # 時間切れ・待つあいだの 2 度目の中断——claude を残して終わらない
        proc.kill()
        proc.wait()


def run_loop(args):
    """(終了コード, 理由)。"""
    code, out = ledger("path", args.version)
    if code != 0:
        return EXIT_UNKNOWN, f"台帳の場所を決められない（autopilot-ledger.py path: {code}）"
    path = Path(out.strip())
    main_tree = path.parent.parent.parent
    logs = path.with_name(path.stem + "-loop")
    try:
        logs.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return EXIT_UNKNOWN, f"出力の置き場を作れない（{logs}: {exc}）"
    if args.window is not None:
        print(f"auto-compact の窓: {args.window} トークンを --autocompact で渡す（起こす claude 1 つにだけ効く）", flush=True)
        note = window_override_note(args.window, os.environ)
        if note is not None:
            print(note, flush=True)
    launches = stalls = 0
    seen = {}
    while True:
        code, out = ledger("status", args.version)
        print(f"status: {code} {out.strip()}", flush=True)
        if code == 5:
            return EXIT_DONE, f"済んだ（{out.strip()}）"
        if code == 3:
            return EXIT_STOPPED, f"止まった（{' '.join(out.split())}）"
        if code != 0:
            return EXIT_UNKNOWN, f"判定できなかった（status: {code}）"
        before = progress(args.version)
        if before is None:
            return EXIT_UNKNOWN, "判定できなかった（progress を読めない）"
        if launches >= args.max_launches:
            return EXIT_LIMIT, f"起動の上限 {args.max_launches} 回に達した（status は running のまま）"
        if seen.get(before, 0) >= args.max_same_state:
            return EXIT_SAME_STATE, f"同じ状態（{before.strip()}）から {seen[before]} 回起こした（{launches} 回起動）"
        stop = over_budget(args)
        if stop:
            return stop
        launches += 1
        try:
            rc, files = launch(args, main_tree, logs, launches)
        except BaseException:  # 中断・例外——走った起動の費用を読めないので、取れなかったと数える
            args.costs.add(launches, None)
            raise
        if rc is not None:
            args.costs.add(launches, read_cost(files[0]))
        print(f"費用: {args.costs.summary()}", flush=True)
        limited, reset, weekly = read_limit(files, rc) if rc is not None else (False, None, False)
        if not limited and rc != 0:  # progress を読む前に——台帳が読めなくても失敗の理由を隠さない
            return EXIT_CLAUDE, f"claude が失敗した（{rc if rc is not None else '起こせない'}・{launches} 回目の起動）"
        after = progress(args.version)
        if after is None:
            return EXIT_UNKNOWN, "判定できなかった（progress を読めない）"
        if limited:
            if after != before:
                stalls = 0
            if reset is not None:
                wait = max(0.0, reset - time.time()) + LIMIT_MARGIN
                why = shown(reset)
            else:
                wait = args.limit_wait
                why = "解除の時刻を読めない"
            code, _ = ledger("status", args.version)
            if code != 0:  # 済んだ・止まった・判定できない——待たずに上の判定に任せる（#1874）
                continue
            stop = over_budget(args)
            if stop:  # 使用量の上限を待つ前に——上限を超えた後に何時間も待ってから止まらない
                return stop
            if reset is None and weekly:
                return EXIT_LIMIT_FAR, f"週の使用量の上限（解除の時刻を読めない）——待たずに止まる（{launches} 回目の起動）"
            if wait > args.max_limit_wait:
                return EXIT_LIMIT_FAR, f"使用量の上限の解除が遠い（{why}・待ち {wait:.0f} 秒 > {args.max_limit_wait} 秒・{launches} 回目の起動）"
            if launches >= args.max_launches or seen.get(after, 0) >= args.max_same_state:
                continue  # 起動の上限・同じ状態の上限——待った後も起こせないので、待たずに上の判定に任せる（#1874）
            print(f"使用量の上限（{why}）——{int(wait)} 秒待つ", flush=True)
            pause(wait)
            continue
        seen[before] = seen.get(before, 0) + 1
        if after == before:
            stalls += 1
            print(f"前進なし（続けて {stalls} 回）", flush=True)
            if stalls >= args.max_stalls:
                return EXIT_STALLED, f"前進なしが続けて {stalls} 回（{launches} 回目の起動）"
        else:
            stalls = 0


def build_parser():
    p = argparse.ArgumentParser(description="spec-loop の autopilot を外から繰り返し起こすループ（#850）")
    p.add_argument("version", help="autopilot で回している版の番号（docs/v<n>/ の n）")
    p.add_argument("--max-launches", type=int, default=20, help="起動の総数の上限（既定 20）")
    p.add_argument("--max-stalls", type=int, default=2, help="前進なしが続けてこの回数で止まる（既定 2）")
    p.add_argument("--max-same-state", type=int, default=3, help="同じ progress から起こす回数の上限（既定 3）")
    p.add_argument("--limit-wait", type=int, default=1800, help="上限の解除の時刻が読めないとき待つ秒数（既定 1800）")
    p.add_argument("--max-limit-wait", type=int, default=21600, help="これより長く待つなら止まる（秒。既定 21600）")
    p.add_argument("--max-total-usd", type=float, default=None, help="費用の合計の上限（ドル。既定なし——上限なし）")
    p.add_argument("--autocompact-window", default=None,
                   help="起こす claude に渡す auto-compact の窓（トークン数・400k・1M。100000〜1000000。既定は渡さない。#1167）")
    p.add_argument("--claude", default="claude", help="claude を起こすコマンド（既定 claude。長期トークンなら起動口）")
    p.add_argument("--prompt", default=None, help="起こす文（既定 /spec-loop:autopilot <版>）")
    return p


class Interrupted(Exception):
    """SIGTERM・SIGHUP を受けた。"""


def _on_signal(signum, _frame):
    raise Interrupted(signal.Signals(signum).name)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # `--` の後ろは claude に足す引数。argparse に任せない——Python 3.11 以前は、位置引数の後に選択肢があると `--` の後ろを拒む
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    head = argv[:argv.index("--")] if "--" in argv else argv
    try:
        args = build_parser().parse_args(head)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else 0
    args.extra = extra
    try:
        args.claude_cmd = shlex.split(args.claude)
    except ValueError:
        args.claude_cmd = []
    args.window = None
    window_problem = None
    if args.autocompact_window is not None:
        try:
            args.window = parse_window(args.autocompact_window)
        except ValueError as exc:
            window_problem = str(exc)
    if window_problem is not None:
        print(f"引数が違う: --autocompact-window: {window_problem}", file=sys.stderr)
        return EXIT_USAGE
    # ASCII の数字だけで、先頭の 0 を付けない（台帳と同じ形）。桁が `int()` の上限（`sys.get_int_max_str_digits()`。0 は上限なし）を超えるものも拒む
    limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
    if (not re.fullmatch(r"[1-9][0-9]*", args.version) or (limit and len(args.version) > limit)
            or args.max_launches < 1 or args.max_stalls < 1 or args.max_same_state < 1
            or args.limit_wait < 0 or args.max_limit_wait < 0 or not args.claude_cmd
            or (args.max_total_usd is not None and not (math.isfinite(args.max_total_usd) and args.max_total_usd > 0))
            or (args.prompt is not None and not args.prompt.strip())):
        print("引数が違う: 版は正の整数（先頭に 0 を付けない）、上限は 1 以上、待ちは 0 以上、--max-total-usd は正の有限の数、"
              "--claude は語に分けられるコマンド、--prompt は空でない", file=sys.stderr)
        return EXIT_USAGE
    args.costs = Costs()
    if args.prompt is None:
        args.prompt = f"/spec-loop:autopilot {args.version}"
    # **起動時に無視させられていたら（`nohup` の SIGHUP など。SIG_IGN）置かない**——上書きすると、無視させて起動した側の意図を破って止まる（#820 と同じ）
    saved = {s: signal.signal(s, _on_signal) for s in (signal.SIGTERM, signal.SIGHUP)
             if signal.getsignal(s) != signal.SIG_IGN}
    try:
        code, reason = run_loop(args)
    except KeyboardInterrupt:
        code, reason = EXIT_INTERRUPTED, "中断された"
    except Interrupted as exc:
        code, reason = EXIT_INTERRUPTED, f"中断された（{exc}）"
    except Exception as exc:  # noqa: BLE001 — どの経路でも通知する（守る）
        code, reason = EXIT_UNKNOWN, f"判定できなかった（予期しない例外: {type(exc).__name__}: {exc}）"
    finally:
        for s, h in saved.items():
            signal.signal(s, h)
    line = f"autopilot の外側のループ: 止まった（v{args.version}: {reason}）"
    line += f" 費用: {args.costs.summary()}"
    print(line, flush=True)
    notify(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
