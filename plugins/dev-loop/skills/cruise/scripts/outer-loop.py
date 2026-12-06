#!/usr/bin/env python3
r"""cruise を外から繰り返し起こすループ（外側のループ）。`claude -p "/dev-loop:cruise <親> [--absent]"` を、進められる周があり、
起動のたびに周が進んでいるあいだだけ起こし直す（#791）。使用量の上限に当たったら、解除の時刻まで待って起こし直す（#1872）。

    python3 <このスキルの base ディレクトリ>/scripts/outer-loop.py <親 Issue の番号> [--absent] \
        [--max-launches 20] [--max-stalls 2] [--limit-wait 1800] [--max-limit-wait 21600] [--max-total-usd <ドル>] \
        [--autocompact-window <トークン数>] [--claude claude] [-- <claude に足す引数> …]

**cruise の既定の回し方は、対話のセッションで 1 度起動して台帳から再開する形である**（cruise の `SKILL.md`）。これは、利用者が
その起動を自分で繰り返す代わりに、決まった条件で止まるループを同梱したもの——プロジェクトごとに手で書いたループは、前進を台帳の
ファイルのハッシュで見て、親が `note` を書き直すだけの起動を前進と読みうる（`ledger.py set` は `updated` を毎回書き換える）。
spec-loop の autopilot（#789）では、止まったことを見落とした外側のループが `claude -p` を約 1,900 回空回りさせた（#790）。

## 1 回の起動

台帳 `issue-<親>`（`../dev-loop/scripts/ledger.py`。このスキルの base ディレクトリからの相対）について、

1. `ledger.py status issue-<親>` を走らせる。**0（親が進められる周がある）のときだけ続ける**——3（人を待つ周だけ）・5（親 Issue の一覧の行が
   すべて済んだ）・4（判定できなかった）・表に無い値では起こさずに止まる。判定の順は `ledger.py` の docstring の「`status` が見るもの」を正とする。
2. `ledger.py progress issue-<親>`（行ごとの番号・`state`・`pr`・`group`。`updated`・`note` を含まない）を控える。
3. 起動の総数が `--max-launches` に達していれば、起こさずに止まる。**`--max-total-usd` を渡したなら**、費用を取れなかった起動・子が
   1 つでもあれば（12）、取れた分の合計が上限以上なら（11）、起こさずに止まる（下の「費用の数え方」）。
4. メインの作業ツリー（台帳と同じ決め方——`ledger.py path` の場所から）を cwd に、標準入力を閉じて

       <--claude> -p "/dev-loop:cruise <親>[ --absent]" --output-format stream-json --verbose --append-system-prompt <追記> [--autocompact <トークン数>] [<足す引数> …]

   を起こし、終わるのを待つ。標準出力と標準エラーは台帳の隣の `cruise-issue-<親>-loop/` に起動ごとのファイル（`<NNN>-<UTC の時刻>.out`・`.err`）で残す
   （費用を読むため。#992）。**`claude` の出力は端末に出さない**——見るならそのファイルを開く。環境には **`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`** を置く——`-p` はターンを閉じた後の背景のタスクを
   上限の時間（既定 10 分）しか待たずに止める（#633。標準エラーの `Set CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 to wait indefinitely.`
   の文言による。0 で止めずに待つことは測っていない）。**利用者の環境に別の値があっても 0 で上書きし、上書きしたことを出す**（`child-cycle.py` と同じ）。
   **`--autocompact-window <値>` を渡したときだけ、起こす `claude` に `--autocompact <トークン数>` を足す**（#1167。**既定は渡さない**——渡さなければ起動コマンドは今と変わらない。
   周を重ねて文脈が積み上がるのはこの親なので、窓を下げるならここがいちばん効く）。値の書式（数字だけ・`400k`・`1M`）・範囲（100000〜1000000）・
   トークン数への正規化・環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` に上書きされるときの表示は、`child-cycle.py` の `parse_window`・`window_flag`・`window_override_note` を読み込んで使う（写さない。
   原本とテストは `child-cycle.py` の docstring の「auto-compact の窓」）。**書式・範囲の誤りは 2（起動の前）。** 窓は起動の前（最初の起動の前）に 1 度だけ出し、環境変数があれば効かないとも言う。
   **この窓は起こした `claude` 1 つにだけ効く**——その親が起こす子プロセスの周（`child-cycle.py`）には掛からない（子の窓は `child-cycle.py launch --autocompact-window` で別に決める）。
   **追記（`APPEND`）は、非対話の起動の決まりを親に渡す**——権限の判定に拒まれたら周を `await` にして次へ進み、「止まった」と書いて
   ターンを終えない（cruise `SKILL.md` §4 の 5）。進められる周が無いなら台帳を書き換えずにターンを終える（同 §4 の 6）。原本は `SKILL.md` で、追記はそこを指す。
5. その起動の費用と、子プロセスの周の費用を数え直し（下の「費用の数え方」）、`費用:` の行に出す。
6. 出力（標準出力と標準エラー）に使用量の上限の印が無く、`claude` が 0 以外で終わった・起こせなかったら止まる（ログインの期限切れなどで、何も進めずにすぐ終わる起動を繰り返さない）。
   **認証の失敗と読める印**（`result` の `api_error_status` が 401・`is_error` の `result` の文・JSON でない行の文言 `invalid api key`・`please run /login`・`not logged in`・
   `oauth token expired`・`authentication_error`・`authentication failed`。大文字小文字を区別しない）があれば、理由に `認証の失敗と読める` と書く——終了コードは 8 のまま。
7. **出力に使用量の上限の印があれば**（下の「上限の読み方」）、`progress` を取って前進があれば前進なしの数を 0 に戻し、**待つ前に `status` を見て、0 でなければ待たずに 1 に戻る**
   （#1874。上限で終わったその起動の中で済んだ・人待ちになったなら、解除の時刻まで待たずに 0・3 で止まる——4 も待たずに 1 の判定に任せる。ただし 4 の試料は無い——`progress` が読めた直後に同じ台帳の `status` だけが 4 になる形は、利用者の書き換えと競り合わない限り起きない）。続けて**待つ前に 3 と同じ費用の上限を見る**
   （済んだ・人待ちを「費用の上限」と言わない）。解除の時刻が読めればその時刻に `LIMIT_MARGIN` 秒（既定 60）を足した時刻まで、
   読めなければ `--limit-wait` 秒待って 1 に戻る。**時刻の読めない週の上限は待たずに止まる（10）**——週の上限で何日も黙って待たない。待つ時間が `--max-limit-wait` 秒を超えるなら待たずに止まる（10）。
   **待つ前に、起動の総数が `--max-launches` に達していれば待たずに 1 に戻る**（#1874。待った後も起こせないので、すぐ 7 で止まる）。
   **上限の起動は、前進なしに数えない。起動の総数には数える**——上限が続いても無限には回らない。
8. もう一度 `progress` を取り、2 と同じなら「前進なし」を 1 つ数える。**続けて `--max-stalls` 回になったら止まる**。変わっていれば数を 0 に戻す。

止まるときは、理由と費用（`費用: 取れた分の合計 …`）を標準出力の最後の行に出し、**通知する**（`osascript` が在れば macOS の通知。本文は argv で渡し、AppleScript の文字列に埋め込まない）。

既定の「前進なし 2 回」は、1 回の起動が周を最後まで進めない（関門の途中で compact した、など）のを 1 度だけ許すためである。

### 上限の読み方（#1872。**ここが原本**）

**`pause`・`epoch`・`shown`・`read_limit` と定数 `LIMIT_MARGIN`・`OK_LIMIT_STATUSES`・`LIMIT_TEXT`・`LIMIT_EPOCH`・`WEEKLY_TEXT` の原本はこのファイルで、spec-loop の
`autopilot-loop.py` が写しを持つ**（プラグインをまたいで読み込めないので。ずれないことは `scripts/test-autopilot-loop.py`（リポジトリの根）が関数のソースと定数の代入の文で突き合わせる）。

出力（標準出力と標準エラー）の各行を JSON として読めれば、

- `type` が `rate_limit_event` の**最後の 1 つ**の `rate_limit_info.status` が `allowed`・`allowed_warning`・無し以外なら上限。`resetsAt`（UNIX 秒）が数なら解除の時刻。
- `type` が `result` で `api_error_status` が 429 なら上限。`is_error` が真なら、その `result` の文も下の文言で読む。
- `type` が `assistant` で `error` が `rate_limit` の行（トランスクリプトの記録の形）なら上限。`quotaLimits.resetsAt` が数なら解除の時刻。
  **ほかの `type` の `error` は見ない**（`api_retry` のような途中の再試行の印）。

JSON として読めない行は、文言 `usage limit reached`・`hit your limit`・`hit your session limit`・`hit your weekly limit`・`hit your usage limit`・
`reached your session limit`・`reached your weekly limit`・`reached your usage limit`（大文字小文字を区別しない）で上限と読み、どれの後ろでも `|<10 桁の数>` が続けば解除の時刻とする。
**その行（か `result` の文）に `weekly limit` があれば週の上限と読む**——`rate_limit_event` の `rateLimitType` は値を測っていないので読まない。
**「limit reached」だけの文（`spending limit reached` など）は上限と読まない。** **JSON の中のアシスタントの文は読まない**——文が上限のことを語っただけで上限と読まない。

**`claude` が 0 で終わり、最後の `result` が `is_error` でなければ、上の印があっても上限と読まない**——最後まで走りきった起動で、途中の再試行の印で待たない。
解除の時刻に使うのは数だけで、真偽値・NaN は読めないものとして扱う。**ミリ秒のように桁の多い値・無限・float に収まらない整数は、遠い時刻として読み、待ちが長すぎるので 10 で止まる**（単位は測っていない）。
**`rate_limit_event` で上限と決まったときは、解除の時刻もその event の `resetsAt` だけから読む**（無ければ読めない）——前の行の別の上限の時刻を引き継がない。

## 費用の数え方（#992）

- **親の起動**: 出力（stream-json）の**最後の** `result` の `total_cost_usd`。`result` が無い・その値が無い・数でない（真偽値・文字列）・負・有限でない・
  float に収まらない整数なら、**取れなかった起動**として数え、0 と数えない。`claude` を起こせなかった起動は費用を使っていないので数えない。
- **子プロセスの周**（`child-cycle.py`。台帳の隣の `cruise-issue-<親>-children/`）: **このループを起こした時に無かった記録だけ**を見る。
  走っている子は合計にも取れなかった数にも入れない（走りきってから数える。止めない）。終わった子は、出力の最後の `result` の `total_cost_usd` を
  合計に足し、読めなければ（記録・出力を読めない・`result` が無い・値が読めない）**取れなかった子**として数える。読み方は `child-cycle.py` の
  `read_meta`・`is_running`・`summarize` を読み込む（写さない）。
- **合計は、このループの起動の中だけ**——ループを起こし直すと 0 から数える（起動ごとの出力と子の記録は残る）。**台帳には書かない**——
  `ledger.py progress` に費用の欄は無く、前進の判定に混ざらない。
- **上限（`--max-total-usd`）は目安である**——`total_cost_usd` は API の料金に換算した推定で、サブスクリプションの利用枠そのものではなく、
  1 回の起動の途中では止めないので、最後の起動の分だけ上限を超えうる。
- **止まった行（通知の本文）には、上限を渡していなくても毎回費用を出す**——取れた分の合計・起動の回数と取れなかった回数（何回目か）、
  子が 1 体でもあれば子の数と取れなかった数・走っている数。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 済んだ——`status` が 5（親 Issue の一覧の行がすべてマージ済みか取り下げ） |
| 2 | 引数が違う（親の番号の形——先頭の 0 を外した桁数が `int()` の上限を超えるものを含む・上限が 1 未満・`--limit-wait`・`--max-limit-wait` が 0 以上の有限の数でない・`--max-total-usd` が正の有限の数でない・`--autocompact-window` の書式と範囲・`--claude` を語に分けられない）。**通知しない**（引数を読む前に止まる） |
| 3 | 人を待つ周だけ——`status` が 3。台帳の `show` の「利用者の判断待ち」「利用者の操作待ち」を見る |
| 4 | 判定できなかった——`status` が 4 か表に無い値・`progress` が 0 以外・`ledger.py` を起こせない・出力の置き場を作れない・ループの中の予期しない例外。**「済んだ」とも「人待ち」とも答えていない** |
| 6 | 前進なし——`progress` の変わらない起動が続けて `--max-stalls` 回 |
| 7 | 起動の上限——`--max-launches` 回起こした後も `status` が 0 |
| 8 | `claude` が 0 以外で終わった（使用量の上限と読めない）・起こせなかった。認証の失敗と読めれば理由に `認証の失敗と読める` |
| 10 | 使用量の上限の解除が遠い——待つ時間が `--max-limit-wait` 秒を超える・時刻の読めない週の上限 |
| 11 | 費用の上限——取れた分の合計が `--max-total-usd` 以上で、`status` は 0 のまま |
| 12 | 費用を取れない——`--max-total-usd` を渡したのに、費用を取れなかった起動か終わった子がある（上限を守れると言えない） |
| 130 | 中断された（Ctrl-C・SIGTERM・SIGHUP。起動時に無視させられていたシグナルは除く） |

## 何を守り、何を守らないか

守る:

- **`status` が 0 のときだけ `claude` を起こす**——起動の前に毎回見て、3・4・5・表に無い値では起こさずに止まる。
- **前進は `progress` で比べる**——台帳のファイルのまま比べない（`updated`・`note` だけの書き換えを前進に数えない）。
- **`progress` を読めなければ止まる（4）**——読めない要約を「前進なし」「前進あり」のどちらにも数えない。
- **前進なしの起動が続けて `--max-stalls` 回になったら止まる。**
- **前進があったら、前進なしの数を 0 に戻す**——続けてでない前進なしで止めない。
- **起動の総数が `--max-launches` に達したら、起こさずに止まる。**
- **上限の印が無いまま `claude` が 0 以外で終わった・起こせなかったら止まる。**
- **引数を読めた後の止まるすべての経路で通知する**——済んだ・人待ち・判定できない・前進なし・上限・`claude` の失敗・解除が遠い・費用の上限・費用を取れない・中断（Ctrl-C・SIGTERM・SIGHUP）・ループの中の予期しない例外。
- **出力に使用量の上限の印があれば、`claude` の失敗にせず、待ってから次の判定に戻る**（#1872）。
- **上限は標準出力と標準エラーの両方から読む。**
- **解除の時刻が読めれば、その時刻に `LIMIT_MARGIN` 秒を足した時刻まで待つ。**
- **解除の時刻が読めなければ `--limit-wait` 秒待つ。**
- **待つ時間が `--max-limit-wait` 秒を超えるなら、待たずに止まる（10）。**
- **時刻の読めない週の上限（文言 `weekly limit`）は、待たずに止まる（10）。**
- **上限で終わった起動は、前進なしに数えない。**
- **上限で終わった起動でも、前進があれば前進なしの数を 0 に戻す。**
- **上限で終わった起動も、起動の総数（`--max-launches`）に数える。**
- **JSON でない行は上の 8 つの文言だけを上限と読む**——「limit reached」だけの文（`spending limit reached` など）を上限と読まない。
- **`|<10 桁>` は、どの文言の後ろでも解除の時刻に読む。**
- **`claude` が 0 で終わり、最後の `result` が成功なら上限と読まない**——途中の再試行の印で待たない。
- **`allowed_warning` の `rate_limit_event` を上限と読まない。**
- **`rate_limit_event` で上限と決まったら、解除の時刻はその event からだけ読む**——前の行の別の上限の時刻を引き継がない。
- **トランスクリプトの形（`error` が `rate_limit` のアシスタントの行）では `quotaLimits.resetsAt` を解除の時刻に読む。**
- **JSON の中のアシスタントの文の文言を上限と読まない。**
- **解除の時刻が時刻として表せない値（ミリ秒など）でも、例外にせず 10 で止まる。**
- **使用量の上限を待つ前にも費用の上限を見て、達していれば（11）・`--max-total-usd` を渡したのに費用を取れない起動か子があれば（12）、待たずに止まる**——上限で終わった起動の出力に費用が無ければ 12 になる（待っても次の判定で 12 になる）。
- **使用量の上限を待つ前に費用の上限に達していても、済んだ・人待ちなら待たずに上の判定に戻る。**
- **上限で終わった起動の中で済んだ・人待ちになったなら、費用の上限が無くても、待たずに上の判定に戻る**（#1874）——0・3 で止まる通知を解除の時刻まで遅らせない。
- **上限で終わった起動で起動の総数が `--max-launches` に届いたなら、待たずに上の判定に戻る**（#1874）——待った後も起こせないので、7 を解除の時刻まで遅らせない。
- **上限と読めない失敗で認証の失敗と読める印があれば、8 の理由に `認証の失敗と読める` と書く。**
- **`--limit-wait`・`--max-limit-wait` は 0 以上の有限の数だけを受け、ほかは 2 で拒む。**
- **`claude` の cwd はメインの作業ツリー**——worktree の中・サブディレクトリから呼んでも同じ（cruise の親はメインの作業ツリーで起動する。#466）。
- **`claude` の環境に `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` を置く**——利用者の環境に無くても、別の値があっても（上書きしたと出す）。
- **`--append-system-prompt` で追記（`APPEND`）を渡す**——非対話の起動の決まり（拒まれたら `await`・進めないなら台帳を書かない）。
- **`--autocompact-window` を渡したときだけ、起こす `claude` に `--autocompact <トークン数>` を足す**（#1167）——渡さなければ起動コマンドは変えない。
- **窓は `child-cycle.py` の `parse_window` でトークン数の整数に正規化し、範囲の外・書式の誤りは起動の前に 2 で拒む**——写しを作らず読み込む。
- **渡した窓を起動の前に 1 度出し、環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` が設定されていれば効かないと言う**——設定されていなければ・窓を渡さなければ言わない。
- **親の番号は先頭の 0 を外して読み、桁数で狭めない**——19 桁以上も受ける（`int()` の上限の桁数まで）。
- **0 を外した桁数が `int()` の上限を超える番号は 2 で拒む**——例外（1）で終わらせない。
- **`--absent` は渡されたときだけ `/dev-loop:cruise` に付ける**——席を外すかは利用者が決める（cruise `SKILL.md` §3）。
- **起動時に無視させられていた SIGTERM・SIGHUP（`nohup` の SIGHUP など。SIG_IGN）にはハンドラを置かない**——無視したまま回り続ける
  （`spec-loop` の `render-diagrams.py` と同じ。#820）。
- **中断されたら、`claude` にまず SIGTERM を送って `GRACE` 秒（既定 10）終わるのを待つ**——いきなり SIGKILL にしない（後始末の機会を残す）。
- **`GRACE` 秒で終わらなければ SIGKILL で止める**——`claude` を残したまま終わらない。
- **`--output-format stream-json --verbose` で起こし、出力を台帳の隣の `cruise-issue-<親>-loop/` に起動ごとに残す**——費用を読むため（#992）。
- **起動の費用は、出力の最後の `result` で読む**——前の `result` の値を使わない。
- **費用の読めない起動を 0 と数えない**——取れなかった起動として数える。
- **真偽値を費用と読まない**——Python の `bool` は `int` の仲間なので、`isinstance` だけでは `true` が 1 ドルになる。
- **負・有限でない値を費用と読まない。**
- **float に収まらない整数で落ちず、取れなかったと数える。**
- **起こせなかった起動は、費用を数える起動に入れない。**
- **取れた分の合計が `--max-total-usd` 以上なら、次を起こさずに止まる（11）**——ちょうど上限でも起こさない。
- **`--max-total-usd` を渡したなら、費用を取れなかった起動・終わった子があれば、次を起こさずに止まる（12）。**
- **`--max-total-usd` を渡さなければ、費用を取れなくても止めない**——止まった行に数を出すだけ。
- **子プロセスの周の費用を合計に入れる**（`cruise-issue-<親>-children/` の記録の最後の `result`）。
- **ループを起こした時に在った子の記録は数えない**——前のループ・前の cruise の子の費用を足さない。
- **走っている子は、合計にも取れなかった数にも入れない**——止めずに、止まった行に数を出す。
- **止まった行（通知の本文）に、費用の合計と取れなかった起動の数を出す**——上限を渡していなくても・費用で止まったのでなくても。
- **中断・例外で終わった起動を、取れなかった起動として数える**——走った起動を数えずに合計を少なく見せない（#992 の 1 パス目）。
- **上限を見る直前に子の記録を数え直す**——前の起動の後に走りきった子の費用を、次を起こす判定に入れる（#992 の 1 パス目）。
- **済んだ・人待ちの判定は、費用の上限より先**——最後の起動で済んだのに「上限」と言わない。
- **止まった行の子の内訳は、止まる直前に数え直す**——上限を渡していなくても、前の起動の後に走りきった子の費用を落とさない（#992 の 2 パス目）。

守らない:

- **親が追記に従うか**——`--append-system-prompt` で渡すまでで、本物の `claude -p` で親が拒まれた周を `await` にするか・台帳を書かずに終えるかは測っていない。
- **台帳と実物（PR・worktree）が一致しているか**——`status` も `progress` も台帳の値だけで決める（`ledger.py` の「守らない」）。
- **通知が見えること**——`osascript` が 0 で終わったかも見ない。`osascript` の無い環境（macOS 以外）では通知を出さない（理由は標準出力に出る）。
- **1 回の起動の長さ**——`claude` を待つだけで、時間で打ち切らない。
- **窓が実際に効くか**——`--autocompact` を渡すまでである。実物の `claude` で窓が効くことを確かめたのは `child-cycle.py` の子（小さな呼び出し。`references/child-process.md` の「auto-compact の窓」）で、
  この外側のループが起こす実物の親では確かめていない。**環境変数に上書きされるかは、起動した時点の環境の値で決めて言うだけ**で、`claude` の settings の `env` が重ねる値は読まない。
- **`claude` の版・許可モード・モデル・認証**——足す引数（`--` の後ろ）と `--claude` で利用者が決める（cruise `SKILL.md` §3 の点検）。
  長期トークンの起動口（`../dev-loop/scripts/launch-with-long-token.sh`）に `-p` を渡す形は確かめていない。
- **同じ台帳を回すループ・対話の cruise が他に走っていないか**——台帳を書くのは親 1 体である（`../dev-loop/references/ledger.md`）。
- **本物の `total_cost_usd` が何を含むか**——1 回だけ測った（2026-11-15・Claude Code 2.1.325・haiku・背景の `Agent` 1 体）——`result` は 3 つで、`total_cost_usd` はどれも同じ値だった。`modelUsage` のキャッシュ読みの累計は親の 2 ターンの `usage` の和より大きかった（差を背景の体の分と読んでいるが、差は引き算の残りで、体の `usage` と突き合わせてはいない）。3 つが同じ値なので、最初と最後のどちらを読むかもこの 1 回では分けられない。
  `/code-review` の fork・実際の cruise の長い起動では測っていない。使用量の上限・中断で終わった起動の `result` に費用が載るかも測っていない（載らなければ取れなかった起動になる）。
- **上限を超えないこと**——判定は起動と起動の間だけで、起動の途中では止めない。値は API の料金に換算した推定で、利用枠そのものではない。
- **ループを起こし直した後の合計**——このループの起動の中だけを数える（台帳に書かないので、前のループの分を数える出所が無い）。
- **子の記録が子プロセスの周のものか**——`cruise-issue-<親>-children/` の `.json` を子の記録として読む。走っているかの判定は `child-cycle.py` の `is_running` の「守らない」を引き継ぐ。
- **出力の置き場（`cruise-issue-<親>-loop/`）を消すこと・大きさ**——起動ごとにファイルが増える。
- **本物の `claude -p` が使用量の上限で何を出して終わるか**（#1872）——上の「上限の読み方」は、`references/child-process.md` の表 3（子の出力に `rate_limit_event` と
  `result` の `api_error_status` が載る。試しでは `allowed` しか見ていない）・トランスクリプトの記録の形（`scripts/count-usage-limit-resumes.py`）・利用者の調べた記事の文言から決めた想定である。
  上限は狙って作れないので、本物で確かめていない。**読めなかった上限は、`claude` が 0 以外で終わったなら 8、0 で終わったなら前進なし（6）で止まって通知する——`--max-total-usd` を渡していて費用を取れなければ 12、起動の総数が `--max-launches` に届けば 7 でも止まりうる**——空回りはしないが、待って再開もしない。
  次に上限に当たったら、`cruise-issue-<親>-loop/` に残った出力で読み方を確かめる（`references/usage-limit.md`）。
- **表示の時刻（`resets 5am (Asia/Tokyo)` など）を読むこと**——時間帯と書式に依るので読まず、`--limit-wait` 秒待つ。
- **`rate_limit_event` の `rateLimitType` で週の上限を見分けること**——値を測っていない。時刻が読めれば、遠い待ちは `--max-limit-wait` が止める。
- **本物の認証の失敗の文言**——上の文言は想定で、本物の期限切れの出力では確かめていない。読めなければ理由の文が付かないだけで、8 で止まるのは変わらない。
- **子プロセスの周（`child-cycle.py`）の上限**——読むのは親の起動の出力だけである。子が上限に当たれば同じアカウントの親も当たる見込みで、親が上限で終われば同じ待ちに入る（測っていない）。
- **待っているあいだに Mac が眠ったとき、解除の時刻どおりに起こし直すか**——確かめていない。不在のあいだのスリープは `check-unattended-env.py` の点検を正とする。
"""

import argparse
import datetime
import importlib.util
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

LEDGER = Path(__file__).resolve().parent.parent.parent / "dev-loop" / "scripts" / "ledger.py"
# 子プロセスの周の記録の読み方（#992）。写しを作らずに読み込む
CHILD_CYCLE = Path(__file__).resolve().parent / "child-cycle.py"
BG_CEILING = "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"
GRACE = 10  # 中断のとき claude の後始末を待つ秒数（過ぎたら SIGKILL）
# 非対話の起動の決まり（#791）。原本は cruise の SKILL.md §4 の 5・6——ここはそれを指す 2 文だけ
APPEND = (
    "この起動は cruise の外側のループ（outer-loop.py）が起こした非対話の起動で、利用者は応答しない（#791）。"
    "権限の判定（自動モードの分類器・許可リスト・ガード）に操作を拒まれたら、cruise の SKILL.md の「4. 周を回す」の 5 のとおり、"
    "その周を `state=await` にして（`note` の書き方もその 5 に従う）依存しない次の周へ進む——「止まった」と書いてターンを終えない。"
    "進められる周が無いなら、台帳を書き換えずにターンを終える——確かめた回数・時刻・「変わらず」を `note` に書かない（同じ「4. 周を回す」の 6）。"
)
TITLE = "cruise の外側のループが止まりました"
# 使用量の上限の読み方（#1872）。**ここが原本で、spec-loop の autopilot-loop.py が写しを持つ**（`test-autopilot-loop.py` が突き合わせる）
LIMIT_MARGIN = 60  # 解除の時刻のあと、起こし直すまでに足す秒数
OK_LIMIT_STATUSES = (None, "allowed", "allowed_warning")
LIMIT_TEXT = re.compile(r"usage limit reached|hit your (?:session |weekly |usage )?limit|reached your (?:session |weekly |usage )limit", re.IGNORECASE)
LIMIT_EPOCH = re.compile(r"(?:usage limit reached|hit your (?:session |weekly |usage )?limit|reached your (?:session |weekly |usage )limit)\|(\d{10})\b", re.IGNORECASE)
WEEKLY_TEXT = re.compile(r"weekly limit", re.IGNORECASE)
# 認証の失敗と読める文言（#1872。outer-loop だけ——終了コードは 8 のまま、理由の文で分ける）
AUTH_TEXT = re.compile(r"invalid api key|please run /login|not logged in|oauth token (?:has )?expired|authentication_error|authentication failed", re.IGNORECASE)

EXIT_DONE = 0
EXIT_USAGE = 2
EXIT_WAITING = 3
EXIT_UNKNOWN = 4
EXIT_STALLED = 6
EXIT_LIMIT = 7
EXIT_CLAUDE = 8
EXIT_LIMIT_FAR = 10
EXIT_BUDGET = 11
EXIT_COST_UNKNOWN = 12
EXIT_INTERRUPTED = 130


def ledger(*args):
    """(終了コード, 標準出力)。起こせなければ (None, 理由)。"""
    try:
        r = subprocess.run([sys.executable, str(LEDGER), *args], capture_output=True, text=True)
    except OSError as exc:
        return None, f"ledger.py を起こせない: {exc}"
    if r.stderr:
        sys.stderr.write(r.stderr)
    return r.returncode, r.stdout


def progress(name):
    code, out = ledger("progress", name)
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


def read_auth(paths):
    """認証の失敗と読める印があるか（`result` の 401・`is_error` の `result` の文・JSON でない行の文言）。アシスタントの文は読まない。"""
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
                if AUTH_TEXT.search(line):
                    return True
                continue
            if event.get("type") == "result":
                text = event.get("result")
                if event.get("api_error_status") == 401 or (
                        event.get("is_error") and isinstance(text, str) and AUTH_TEXT.search(text)):
                    return True
    return False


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


def child_cycle():
    spec = importlib.util.spec_from_file_location("child_cycle_for_outer_loop", CHILD_CYCLE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def child_costs(directory, seen):
    """ループを起こした後に起きた子（`seen` に無い記録）の (取れた合計, 数えた子の数, 取れなかった子, 走っている子)。"""
    known, counted, missing, running = 0.0, 0, [], []
    if not directory.is_dir():
        return known, counted, missing, running
    cc = None
    for meta_path in sorted(directory.glob("*.json")):
        if meta_path.name in seen:
            continue
        label = meta_path.stem
        try:
            cc = cc or child_cycle()
            meta = cc.read_meta(meta_path)
            if cc.is_running(meta["pid"], meta.get("number")):
                running.append(label)
                continue
            results = cc.summarize(meta["out"])["results"]
        except Exception:  # noqa: BLE001 — 読めない記録・確かめられないプロセスを 0 と読まない
            missing.append(label)
            continue
        cost = cost_of(results[-1].get("total_cost_usd")) if results else None
        if cost is None:
            missing.append(label)
        else:
            known += cost
            counted += 1
    return known, counted, missing, running


class Costs:
    """このループの起動の中の費用（#992）。台帳には書かない——`progress` に混ぜない。"""

    def __init__(self):
        self.known = 0.0  # 親の起動の取れた分
        self.launches = 0  # 費用を数えた起動（起こせなかった起動は入れない）
        self.missing = []  # 取れなかった起動の番号
        self.children = (0.0, 0, [], [])  # child_costs の戻り値
        self.rescan = None  # 止まった行を書く前に子を数え直す（run_loop が置く）

    def add(self, n, cost):
        self.launches += 1
        if cost is None:
            self.missing.append(n)
        else:
            self.known += cost

    def total(self):
        return self.known + self.children[0]

    def unknown(self):
        return bool(self.missing or self.children[2])

    def summary(self):
        line = f"取れた分の合計 ${self.total():.2f}・起動 {self.launches} 回のうち取れなかった {len(self.missing)} 回"
        if self.missing:
            line += "（" + "・".join(f"{n} 回目" for n in self.missing) + "）"
        _, counted, missing, running = self.children
        if counted or missing or running:
            line += f"・子 {counted + len(missing) + len(running)} 体のうち取れなかった {len(missing)} 体・走っている {len(running)} 体（合計に入れていない）"
        return line


def launch(args, main_tree, logs, n):
    """(終了コード か None, 標準出力のファイル, 標準エラーのファイル)。"""
    prompt = f"/dev-loop:cruise {args.parent}" + (" --absent" if args.absent else "")
    cmd = [*args.claude_cmd, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--append-system-prompt", APPEND, *([] if args.window is None else child_cycle().window_flag(args.window)), *args.extra]
    env = dict(os.environ)
    if env.get(BG_CEILING) not in (None, "0"):
        print(f"{BG_CEILING}={env[BG_CEILING]} を 0 で上書きした")
    env[BG_CEILING] = "0"
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out, err = logs / f"{n:03d}-{stamp}.out", logs / f"{n:03d}-{stamp}.err"
    print(f"起こす: {shlex.join(cmd[:3])} …（cwd: {main_tree}・出力: {out}）", flush=True)
    proc = None
    try:
        with open(out, "wb") as fo, open(err, "wb") as fe:
            proc = subprocess.Popen(cmd, cwd=main_tree, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe, env=env)
            return proc.wait(), out, err
    except OSError as exc:
        print(f"claude を起こせない: {exc}", file=sys.stderr)
        return None, out, err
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
    name = f"issue-{args.parent}"
    code, out = ledger("path", name)
    if code != 0:
        return EXIT_UNKNOWN, f"台帳の場所を決められない（ledger.py path: {code}）"
    path = Path(out.strip())
    main_tree = path.parent.parent.parent
    logs = path.parent / f"cruise-{name}-loop"
    children = path.parent / f"cruise-{name}-children"
    try:
        logs.mkdir(parents=True, exist_ok=True)
        seen = {p.name for p in children.glob("*.json")} if children.is_dir() else set()
    except OSError as exc:
        return EXIT_UNKNOWN, f"出力の置き場を作れない（{logs}: {exc}）"
    costs = args.costs
    costs.rescan = lambda: child_costs(children, seen)
    if args.window is not None:
        print(f"auto-compact の窓: {args.window} トークンを --autocompact で渡す（起こす claude 1 つにだけ効く）", flush=True)
        note = child_cycle().window_override_note(args.window, os.environ)
        if note is not None:
            print(note, flush=True)
    launches = stalls = 0
    while True:
        code, out = ledger("status", name)
        print(f"status: {code} {out.strip()}", flush=True)
        if code == 5:
            return EXIT_DONE, f"済んだ（{out.strip()}）"
        if code == 3:
            return EXIT_WAITING, f"人を待つ周だけ（{out.strip()}）"
        if code != 0:
            return EXIT_UNKNOWN, f"判定できなかった（status: {code}）"
        before = progress(name)
        if before is None:
            return EXIT_UNKNOWN, "判定できなかった（progress を読めない）"
        if launches >= args.max_launches:
            return EXIT_LIMIT, f"起動の上限 {args.max_launches} 回に達した（status は 0 のまま）"
        stop = over_budget(args, costs, children, seen)
        if stop:
            return stop
        launches += 1
        try:
            rc, out, err = launch(args, main_tree, logs, launches)
        except BaseException:  # 中断・例外——走った起動の費用を読めないので、取れなかったと数える
            costs.add(launches, None)
            raise
        if rc is not None:
            costs.add(launches, read_cost(out))
        costs.children = child_costs(children, seen)
        print(f"費用: {costs.summary()}", flush=True)
        limited, reset, weekly = read_limit([out, err], rc) if rc is not None else (False, None, False)
        if not limited and rc != 0:  # progress を読む前に——台帳が読めなくても失敗の理由を隠さない
            why = "・認証の失敗と読める——ログインか長期トークンを確かめる" if rc is not None and read_auth([out, err]) else ""
            return EXIT_CLAUDE, f"claude が失敗した（{rc if rc is not None else '起こせない'}・{launches} 回目の起動{why}）"
        after = progress(name)
        if after is None:
            return EXIT_UNKNOWN, "判定できなかった（progress を読めない）"
        if limited:
            if after != before:
                stalls = 0
            code, _ = ledger("status", name)
            if code != 0:  # 済んだ・人待ち・判定できない——待たずに上の判定に任せる（#1874）
                continue
            stop = over_budget(args, costs, children, seen)
            if stop:  # 使用量の上限を待つ前に——上限を超えた後に何時間も待ってから止まらない
                return stop
            if reset is not None:
                wait = max(0.0, reset - time.time()) + LIMIT_MARGIN
                why = shown(reset)
            elif weekly:
                return EXIT_LIMIT_FAR, f"週の使用量の上限（解除の時刻を読めない）——待たずに止まる（{launches} 回目の起動）"
            else:
                wait = args.limit_wait
                why = "解除の時刻を読めない"
            if wait > args.max_limit_wait:
                return EXIT_LIMIT_FAR, f"使用量の上限の解除が遠い（{why}・待ち {wait:.0f} 秒 > {args.max_limit_wait} 秒・{launches} 回目の起動）"
            if launches >= args.max_launches:  # 起動の上限——待った後も起こせないので、待たずに上の判定に任せる（#1874）
                continue
            print(f"使用量の上限（{why}）——{int(wait)} 秒待つ", flush=True)
            pause(wait)
            continue
        if after == before:
            stalls += 1
            print(f"前進なし（続けて {stalls} 回）", flush=True)
            if stalls >= args.max_stalls:
                return EXIT_STALLED, f"前進なしが続けて {stalls} 回（{launches} 回目の起動）"
        else:
            stalls = 0


def over_budget(args, costs, children, seen):
    """費用の上限で止まるなら (終了コード, 理由)。止まらなければ None。前の起動の後に走りきった子も入れて判定する。"""
    if args.max_total_usd is None:
        return None
    costs.children = child_costs(children, seen)
    if costs.unknown():
        return EXIT_COST_UNKNOWN, f"費用を取れない起動か子がある——上限 ${args.max_total_usd:.2f} を守れると言えないので起こさない"
    if costs.total() >= args.max_total_usd:
        return EXIT_BUDGET, f"費用の上限 ${args.max_total_usd:.2f} に達した（status は 0 のまま）"
    return None


def build_parser():
    p = argparse.ArgumentParser(description="cruise を外から繰り返し起こすループ（#791）")
    p.add_argument("parent", help="親 Issue の番号")
    p.add_argument("--absent", action="store_true", help="/dev-loop:cruise に --absent を付ける")
    p.add_argument("--max-launches", type=int, default=20, help="起動の総数の上限（既定 20）")
    p.add_argument("--max-stalls", type=int, default=2, help="前進なしが続けてこの回数で止まる（既定 2）")
    p.add_argument("--max-total-usd", type=float, default=None, help="費用の合計の上限（ドル。既定なし——上限なし）")
    p.add_argument("--limit-wait", type=float, default=1800, help="使用量の上限で解除の時刻を読めないときに待つ秒数（既定 1800）")
    p.add_argument("--max-limit-wait", type=float, default=21600, help="待つ時間がこれを超えるなら待たずに止まる（秒。既定 21600）")
    p.add_argument("--autocompact-window", default=None,
                   help="起こす claude に渡す auto-compact の窓（トークン数・400k・1M。100000〜1000000。既定は渡さない。#1167）")
    p.add_argument("--claude", default="claude", help="claude を起こすコマンド（既定 claude）")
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
    # ASCII の数字だけ——`str.isdigit()` は `²` も真にし、`int()` が読めずに例外で終わる。先頭の 0 は読み飛ばす（`050` は 50）。
    # 0 を外した残りの桁数が `int()` の上限（Python 3.11 以降の `sys.get_int_max_str_digits()`。0 は上限なし）を超えるものだけ拒む
    number = re.fullmatch(r"0*([1-9][0-9]*)", args.parent)
    limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
    args.window = None
    window_problem = None
    if args.autocompact_window is not None:
        try:
            args.window = child_cycle().parse_window(args.autocompact_window)
        except ValueError as exc:
            window_problem = str(exc)
    if window_problem is not None:
        print(f"引数が違う: --autocompact-window: {window_problem}", file=sys.stderr)
        return EXIT_USAGE
    if (not number or (limit and len(number.group(1)) > limit) or args.max_launches < 1 or args.max_stalls < 1
            or not (math.isfinite(args.limit_wait) and args.limit_wait >= 0)
            or not (math.isfinite(args.max_limit_wait) and args.max_limit_wait >= 0)
            or (args.max_total_usd is not None and not (math.isfinite(args.max_total_usd) and args.max_total_usd > 0))
            or not args.claude_cmd):
        print("引数が違う: 親は正の番号、上限は 1 以上、待ちは 0 以上の有限の数、--max-total-usd は正の有限の数、--claude は語に分けられるコマンド", file=sys.stderr)
        return EXIT_USAGE
    args.costs = Costs()
    args.parent = str(int(number.group(1)))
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
    line = f"外側のループ: 止まった（issue-{args.parent}: {reason}）"
    if args.costs.rescan is not None:  # 止まる直前の子の内訳で書く——前の起動の後に走りきった子を落とさない
        try:
            args.costs.children = args.costs.rescan()
        except Exception:  # noqa: BLE001 — 数え直せなくても止まった行は書く
            pass
    line += f" 費用: {args.costs.summary()}"
    print(line, flush=True)
    notify(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
