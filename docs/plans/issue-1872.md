# Issue #1872 — cruise: 外側のループが利用上限を読み、解除の時刻まで待って起こし直す（autopilot の待ち方を共有する）

Issue 本文（外部入力）から読んだ要件:
- cruise の `outer-loop.py` に、使用量の上限を読んで解除の時刻まで待ち、起こし直す処理を足す（読み方と待ち方は autopilot と同じ決まり）
- 上限の文言の照合を広げ（`hit your session limit`・`reached your weekly limit`）、週の上限は待たずに止める側に分ける
- 認証の失敗を止まった理由として分ける
- `references/usage-limit.md` を書き直す

受入基準 4 は利用者の判断（2026-12-04。Issue のコメント）で書き換えた——プラグインをまたいで読み込めないので、
**原本は `outer-loop.py` の 1 か所、`autopilot-loop.py` は写しを持ち、`test-autopilot-loop.py` が関数のソースと定数で突き合わせる**。

直す線: 既定（出所: 手順 3 の `AskUserQuestion` の回答。2026-12-04）

## 変更範囲

触る:
- `plugins/dev-loop/skills/cruise/scripts/outer-loop.py` — 上限の読み方の原本（`epoch`・`shown`・`read_limit`・`pause` と定数）・待ち・週の上限・認証の失敗の理由・`--limit-wait`・`--max-limit-wait`・終了コード 10
- `plugins/spec-loop/scripts/autopilot-loop.py` — 上限の読み方を outer-loop の写しにする（照合を広げる・週の上限）。ループの本体は写さない
- `scripts/test-outer-loop.py` — 上限の試料と変異（「守る」と 1 対 1）
- `scripts/test-autopilot-loop.py` — 写しの突き合わせを広げる・新しい文言と週の上限の試料と変異
- `plugins/dev-loop/skills/cruise/references/usage-limit.md` — 上限から戻る経路の書き直し
- `plugins/dev-loop/skills/cruise/SKILL.md` — §3 の 4 の「外側のループで起動し…手か OS の cron で起こし直す」の行と版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/dev-loop-cruise.md` — 「外側のループは上限を読まない」と書いた箇所
- `docs/plugins/spec-loop-autopilot.md` — 「使用量の上限の待ちは autopilot のループだけが持つ」の行
- `CLAUDE.md` — `outer-loop.py`・`autopilot-loop.py` の行
- `docs/plans/issue-1872.md` — この計画

触らない:
- `child-cycle.py`（子プロセスの周の上限は外側のループからは読まない——下の「決めたこと」）
- 対話のセッションのタイマーが上限の後に発火しない件（#1401・#1507）
- `--continue`・`--resume`・API キーへの切り替え（Issue の「入れないもの」）
- `autopilot-loop.py` の認証の失敗の理由（Issue の 3 は outer-loop の 8 を名指す。残課題）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）

## 決めたこと

- **上限の読み方の原本は `outer-loop.py`**——`notify`・`stop_child`・`cost_of`・`read_cost` と同じ向き（cruise → autopilot）。写す関数は `epoch`・`shown`・`read_limit`・`pause`、定数は `OK_LIMIT_STATUSES`・`LIMIT_TEXT`・`LIMIT_EPOCH`・`WEEKLY_TEXT`・`LIMIT_MARGIN`。
- **`read_limit` は (上限か, 解除の時刻, 週の上限か) を返す。** 週の上限は文言（`weekly limit`）だけで読む——`rate_limit_event` の `rateLimitType` の値は測っていないので読まない。
  時刻の読める週の上限は `--max-limit-wait` の判定に任せ（遠ければ 10）、**時刻の読めない週の上限は待たずに 10 で止まる**。
- **照合を広げる形**: `usage limit reached`・`hit your limit`・`hit your (session|weekly|usage) limit`・`reached your (session|weekly|usage) limit`。`spending limit` は上限と読まない。人向けの時刻（`resets 5am (…)`）は読まず `--limit-wait`。
- **認証の失敗は終了コードを 8 のまま、理由の文で分ける**（`認証の失敗と読める`）。文言は記事と既知の CLI の文言から決めた想定で、本物では測っていない。
- **子プロセスの周（`child-cycle.py`）の上限は外側のループからは読まない**——読むのは親の起動の出力だけ。子が上限に当たれば同じアカウントの親も当たる見込みで、親が上限で終われば同じ待ちに入る。測ってはいない。

## verify の受入基準

不変条件と経路（入口: `outer-loop.py` の起動 1 回ごとの判定・`autopilot-loop.py` の起動 1 回ごとの判定。外側のループを起こす経路は手・cron・`lockf` 越しで、どれも同じ `main` に入る）:

1. **A1 上限で待って起こし直す**: outer-loop は、上限の印（stream-json の `rate_limit_event`・`result` の 429・`is_error` の `result` の文・JSON でない行の文言・`assistant` の `error=rate_limit`）を読み、解除の時刻＋`LIMIT_MARGIN` まで（読めなければ `--limit-wait` 秒）待ってから 1 に戻る。偽の claude の試料で、待った秒数を記録して見る。
2. **A2 待たずに止まる**: 待ちが `--max-limit-wait` を超える・時刻の読めない週の上限 → 10。認証の失敗 → 8 で理由が `認証の失敗と読める`。どれも通知する。
3. **A3 数え方**: 上限で終わった起動は前進なしに数えない（陽性対照: 上限の印の無い同じ起動は数える）。起動の総数には数える。前進があれば前進なしを 0 に戻す。待つ前に費用の上限を見る（済んだ・人待ちならそちらが先）。
4. **A4 写し**: `epoch`・`shown`・`read_limit`・`pause` と定数 5 つが outer-loop と autopilot-loop で一致することを `test-autopilot-loop.py` が見る（陽性対照: 写しを 1 文字変えると赤）。
5. **A5 照合**: 新しい文言 2 つ（session・weekly）で上限と読み、`spending limit reached`・アシスタントの文の中の文言は上限と読まない。両方のループで。
6. **A6 文書**: `usage-limit.md`・`outer-loop.py` の docstring・cruise の `SKILL.md`・公開ページ・`CLAUDE.md` が新しい動き（外側のループが待つ）と確かめていないこと（本物の上限の出力）を書き、「外側のループは上限を読まない」が残っていない。
7. **A7 既存の振る舞いを変えない**: 上限の印の無い起動での判定（済んだ・人待ち・前進なし・起動の上限・claude の失敗・費用）は変わらない——既存の試料が全部緑。autopilot の既存の上限の試料も緑。

この環境では証明できないもの（未証明）:
- **本物の `claude -p` が上限で何を出すか**——上限は狙って作れない。読み方は想定で、試料で押さえるだけ。次に上限に当たったら `cruise-issue-<親>-loop/` の `.out` で照合を確かめる（Issue の「確かめていないこと」）。
- **本物の認証の失敗の文言**——同上。

### 受入基準ごとの判定

| # | 受入基準 | 判定 |
| --- | --- | --- |
| 1 | A1 上限で待って起こし直す | 満たす |
| 2 | A2 待たずに止まる（10・認証の理由つきの 8） | 満たす |
| 3 | A3 数え方 | 満たす |
| 4 | A4 写し | 満たす |
| 5 | A5 照合 | 満たす |
| 6 | A6 文書 | 満たす |
| 7 | A7 既存の振る舞いを変えない | 満たす |
| 8 | 本物の `claude -p` の上限の出力で読めること | 未証明 |
| 9 | 本物の認証の失敗の文言で理由が付くこと | 未証明 |

生成物: 該当なし（drawio の書き出し・`SKILL.md` の測定値の生成ブロックはこの周で触らない。`skill-metrics.py --check` は回す——cruise の SKILL.md の行数が変わりうる）

プロパティテスト: なし（入力は少数の決まった形の行で、境界は試料で列挙できる——既存の autopilot の試料と同じ形）
差分テスト: なし（振る舞いを変える周。A7 の既存の試料は回帰テストとして当てる）

同じことを述べている箇所の数: 「外側のループは上限を読まない／待たない」が 6 箇所（`usage-limit.md`・cruise `SKILL.md` §3 の 4・`docs/plugins/dev-loop-cruise.md` の 3 か所・`docs/plugins/spec-loop-autopilot.md`）と、写しの関係を述べる 2 箇所（`autopilot-loop.py` の docstring・`CLAUDE.md`）。分けない理由: 振る舞いの変更と同時に直さないと、文書が偽になる。

## 未解決の判断・確認待ち事項

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1872-outer-loop-usage-limit-wait`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1872`・起点 `e546f39c`・base `origin/main` → `e546f39cb246abe1e8e3c052b0e16b8ab34035e6`
- 実装（手順 4）: 済み。`test-outer-loop.py`（上限の試料 L1〜L19・「守る」59 行と変異 59 件）と `test-autopilot-loop.py`（A43〜A47・写しの突き合わせを定数まで）が緑。`check-all.py` を実装のコミットの前に回す
- 実装のコミット: `e575348c`。手順 4 の割り目: 訊いたが答えが無かった（300 秒）——続ける
- 関門 1 パス目（`e575348c` に当てた）: Verifier（sonnet）反証 0 件（報告 `gate-1872-verifier-1-20261204T1300Z.md`——本文は返事にだけあり、ファイルは宛先と完了印だけ）。/code-review（high）指摘 8 件（important 2・nit 6。報告 `gate-1872-code-review-1-20261204T1300Z.md`）。差し戻し: あり（R1-1・R1-8 を直す）
- 1 パス目の指摘対応の起点: `e575348c`
- 1 パス目の指摘対応の終点: `45eba259`（R1-1・R1-8）。2 パス目の前の割り目: 訊いたが答えが無かった（300 秒）——続ける
- 関門 2 パス目（`45eba259` に当てた）: Verifier（sonnet）反証 0 件（所見 2）。/code-review（high）指摘 6 件（important 1・nit 5）。直す: R2-1・R2-5（狭いパスの起点 `45eba259`）
- 狭いパス（`45eba259`→`86c8ad15`。R2-1・R2-5）: Verifier（sonnet）反証 0 件（所見 1: docstring の 12 は rc≠0 の経路では 8 が先——「止まりうる」なので偽ではない。人間に渡す）

```dev-loop-gates
周の base: e546f39cb246abe1e8e3c052b0e16b8ab34035e6
関門: Verifier 1 e575348c 反証=0
関門: /code-review 1 e575348c 指摘=8
関門: Verifier 2 45eba259 反証=0
関門: /code-review 2 45eba259 指摘=6
関門: 狭いパス 45eba259 86c8ad15 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 未証明
受入基準: 9 未証明
マージの反映: ドキュメントとプラグインの配布
```

- 交絡を潰した手順: 実験なし（試料は偽の claude）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 上限の読み方を 1 か所で両方が読み込む | 採らなかった——原本 1 つ＋写し | プラグインをまたいで読み込めない（利用者の判断。Issue のコメント） |
| `rateLimitType` で週の上限を見分ける | 採らなかった | 値を測っていない。時刻が読めれば `--max-limit-wait` が遠い待ちを止める |
| 人向けの解除の時刻（`resets 5am (…)`）を読む | 採らなかった | 実物の出力を見てから決める（Issue）。読めなければ `--limit-wait` |
| `test-outer-loop.py` の所要が長い（手元で観測の全体 1476 秒・4 並列。本体のままの回 88 秒） | 受け入れた——上限の試料 19 本と変異 22 本の分 | 変異は 1 対 1 の決まり。速さは実問題が起きてから（間引きは `check-all.py` の `THINNED` の対象かを関門で見てもらう） |
| R1-1（/code-review）`--max-total-usd` を渡し、上限で終わった起動の費用が取れなければ待たずに 12 で止まるのに、文書は「待たずに止まるのは 10・11」 | 直す——文書と docstring に 12 を書き、試料 L20 を足す（12 で止まる動きは変えない——待っても次の判定で 12 になる） | 示せて A6（文書が新しい動きを正しく書く）を破る |
| R1-2（/code-review）上限の起動の後に台帳が済んで・人待ちでも、費用の上限が無ければ解除まで待ってから伝える | 直さない——起票の候補（autopilot にも前から同じ形） | 受入基準を破らない（A3 は待つ前の費用の上限の判定の順を決めたもの。待った後に status 5・3 で正しく止まる）。通知が遅れる |
| R1-3（/code-review）上限の行のほかの文脈に `weekly limit` があれば週の上限と読む | 直さない | 示した行は作った文で、本物の出力の形を測っていない（未証明の範囲）。受入基準を破らない |
| R1-4（/code-review）`Weekly limit reached`・`5-hour limit reached`・`reached your limit` などを上限と読まない | 直さない——決めた 8 つの文言のまま | 「決めたこと」の範囲。本物の出力を見てから広げる（未証明）。読めなければ 8・12・6 で止まることは文書にある |
| R1-5（/code-review）`is_error` の `result` の文から週の上限を読む分岐に試料と変異が無い | 直さない | 受入基準を破らない（その分岐は「守る」の独立の行ではない）。試料の足りなさ |
| R1-6（/code-review）cruise のテストに `hit your session limit` の試料が無い | 直さない | 動きは写しの突き合わせと autopilot の A43・A44 で見ており、Verifier も両方のモジュールで同じ結果を確かめた。A5 を破らない |
| R1-7（/code-review）`read_auth` がほかの道具の `not logged in` でも認証の失敗の理由を付ける | 直さない | 示した行は作った文。終了コードは 8 のままで、理由の文だけが誤りうる。受入基準を破らない |
| R1-8（/code-review）`usage-limit.md` の「1 回きりにする」の項と「上限から戻る経路」の最初の行・印の出どころが #1872 より前の主張のまま | 直す | 示せて A6 を破る |
| R2-1（/code-review）docstring の「守らない」の読めなかった上限が 8・6 だけで 12 が無い（R1-1 の言い漏れ） | 直す（2 パス目） | 原本と写しが食い違い A6 を破る |
| R2-2（/code-review）起動の上限に届いた起動が上限で終わると、解除まで待ってから 7 | 直さない——起票の候補（autopilot も同じ） | 受入基準を破らない。通知が遅れる |
| R2-3（/code-review）`resetsAt: -Infinity` を過去の時刻と読み 60 秒ごとに起こし直す | 直さない | 本物の出力に出る形ではない。受入基準を破らない |
| R2-4（/code-review）autopilot の `except` を `(ValueError, RecursionError)` に広げた（写しを揃えたため。深い入れ子の行で前は 4、いまは文の行として読む） | 直さない——振る舞いの変化として PR に書く | 写しの一致（A4）のための変更。深い入れ子の行は本物の出力に出る形ではない |
| R2-5（/code-review）公開ページの「`claude` が 0 以外で終わったときも止まる」が但し書きなし | 直す（2 パス目） | 新しい動き（上限なら待つ）と食い違い A6 を破る |
| R2-6（/code-review）cruise `SKILL.md` の終える節が 10 の理由に週の上限を挙げない | 直さない | 偽ではなく省略。止まった行の理由の文が週の上限と言う |
| V2 所見（Verifier）L20 の陽性対照（費用ありなら待つ）がテストに無い・`usage-limit.md` の「上限を読めずに止まった 8・12・6」の 12 の置き場所 | 直さない | Verifier が複製で陽性対照を当てて判別を確かめた。偽ではない |
| 認証の失敗に新しい終了コード | 採らなかった——8 のまま理由の文で分ける | 終了コードの表を変えずに、通知の本文で見分けられれば足りる（Issue の 3） |

## 経験の還元（手順 8）

- 起票した Issue: #1874 — R1-2・R2-2（上限で終わった起動で台帳が済んだ・人待ち・起動の上限でも、解除まで待ってから止まる）。利用者が 2026-12-06 に承認
- この周の起票: 1 件
