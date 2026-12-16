# Issue #1980: spec-loop autopilot: claude -p の spec-review の 1 周が約 2 時間かかる

- 利用者が居る周（2026-12-15。利用者の直接の指示で開始）。
- 範囲: **案 A〜E**。案 F（TLC の作業ディレクトリを正本の外に置く）は #1945 と置き場所の決め方が重なるので #1981 に分けた（利用者の指示 2026-12-15）。
- 直す線: **既定**（出所: 手順 3 の回答 2026-12-15）。
- 案 A の Red Team の扱い: **Red Team を 2 つに分ける**（出所: 利用者の回答 2026-12-15）——本体は Formal Checker・Domain Checker と同時に起動し、
  「性質の対応」だけを Formal Checker の報告の後に短い Red Team で確かめる。対話の回も同じ形にする。
- 版の上げ方: spec-loop を minor（0.175.0 → 0.176.0。CLI のオプション・サブコマンドと手順の追加）。marketplace・plugin.json・spec-loop の全 `SKILL.md` の 2 行。

## Issue の案と、この周でする形

| 案 | この周でする形 |
| --- | --- |
| A 判定役の並列 | spec-review の手順 3・5: `claude -p` でも判定役を背景で同時に起こし、各体に報告を `build/spec-review/` のファイルにも書かせ（終わりの印）、親は `judge-runs.py wait <ファイル>…` を前景で繰り返して全部の印を待つ。Red Team を本体と「性質の対応」に分ける |
| B キャッシュを既定に | `check-formal-rerun.py`・`formal-statechart.py` は環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` のとき `--cache` を既定にする（`--no-cache` で外す）。`autopilot-loop.py` は起こす `claude` にこの環境変数を渡す。judge の段は round2 が記録した同じ入力に当たれば TLC を起こさない |
| C 時間切れの図を試さない | `tlc-cache.py` の `run` に `remember_timeout`: 時間切れの回の指紋と秒を記録し、同じ指紋で秒が記録以下なら TLC を起こさず時間切れを返す。`formal-statechart.py` の `--cache` の回だけが使う |
| D Bash の形 | 判定役が TLC を直に背景で走らせる回の複合のシェルの 1 行を、`tlc-cache.py ... --report <ファイル>` の素の 1 行に置き換える（同じ印を書くので `--wait` で待てる）。判定役への委譲文に「Bash は素の 1 行で（`;`・`&&`・`echo "exit=$?"` を足さない）」を足す |
| E `--wait` の区切り | `--wait` は報告のファイルが 10 秒のあいだ現れない・PID の行が書かれないときは区切りの終わりまで待たずに 6・2 を返す（起動が拒まれた回に 100 秒を失わない）。終わったら直ちに戻るのは今のまま |

## 変更範囲

触る:

- `plugins/spec-loop/scripts/judge-runs.py` — `wait` サブコマンド
- `plugins/spec-loop/scripts/check-formal-rerun.py` — 環境変数の既定・`--no-cache`・`--wait` の短い猶予
- `plugins/spec-loop/scripts/formal-statechart.py` — 環境変数の既定・`--no-cache`・時間切れを覚える
- `plugins/spec-loop/scripts/tlc-cache.py` — `remember_timeout`・CLI の `--report`・`--no-cache`
- `plugins/spec-loop/scripts/autopilot-loop.py` — 起こす `claude` に環境変数を渡す
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 手順 3・5 の起動と待ち、Red Team の分け方、委譲文
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 版の 2 行と、並列の待ちの指し先
- `plugins/spec-loop/agents/red-team.md` — 「性質の対応だけ」の呼び方
- `plugins/spec-loop/references/formal-tlc.md` — 背景の 1 行を `tlc-cache.py --report` に・素の 1 行
- `plugins/spec-loop/references/spec-exit.md` — 走らせ直しの既定の注記
- `plugins/spec-loop/references/tree.md` — CI の雛形に `--no-cache`・図の時間切れ
- `plugins/spec-loop/README.md` — 環境変数の記述
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-judge-runs.py` — `wait` の試料・変異
- `scripts/test-tlc-cache.py` — 時間切れの記録・`--report`・環境変数の既定の試料・変異
- `scripts/test-check-formal-rerun.py` — `--wait` の短い猶予の試料・変異
- `scripts/test-autopilot-loop.py` — 環境変数を渡すことの試料・変異
- `scripts/test-formal-statechart.py` — 必要なら（環境変数の分離）
- `docs/plugins/spec-loop.md` — 公開ページの記述（あれば）
- `docs/plugins/spec-loop-autopilot.md` — 外側のループが置く環境変数（実装中に広げた——autopilot の公開ページが `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` を書いていたので並べる）
- `CLAUDE.md` — スクリプトの行
- `docs/plans/issue-1980.md` — この計画

触らない:

- `plugins/spec-loop/agents/formal-checker.md`——目安 8,000 字に 7,988 字。足す指示は委譲文と `formal-tlc.md` に置く
- `plugins/spec-loop/agents/domain-checker.md`——同じ理由で委譲文に置く
- `plugins/dev-loop/`——`formal-sync.py` は `rerun()` を関数で呼び、`cache` の既定は False のまま
- 案 F（#1981）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「判定役を前景で 1 体ずつ」を述べる箇所は spec-review の `SKILL.md` の手順 3（と手順 5 の指し先）。`--cache` を付けよの記述は spec-review の手順 3・6、`spec-exit.md`、`formal-tlc.md` の 4 箇所（環境変数の既定は付けよを置き換えずに足すので、4 箇所は書き換えない）。背景の印の 1 行は `formal-tlc.md` と `check-formal-rerun.py` の docstring の 2 箇所。
分けない理由: 5 案とも「autopilot の 1 周の待ち」を減らす同じ測定から来ており、B と C は同じ `tlc-cache.py` を、D と E は同じ印と `--wait` を触る。A だけは独立だが、利用者が同じ周に入れると決めた。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——(a) spec-review の手順 3（1 回目）・手順 5（2 回目・狭いパス）の判定役の起動を、対話と `claude -p` の両方で、(b) Formal Checker が `check-formal-rerun.py`・`tlc-cache.py`・TLC を直に呼ぶ回、(c) 親が手順 3 の「モデルを残す」で `formal-statechart.py` を呼ぶ回、(d) 手順 6（judge）の `check-formal-rerun.py`、(e) 正本の CI の雛形、(f) dev-loop の `formal-sync.py`、(g) `autopilot-loop.py` が `claude` を起こす。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | `claude -p` の spec-review の 1 段で、判定役の待ちは最も遅い体（Formal Checker のある回は max(Formal Checker＋性質の対応の Red Team, Red Team の本体, Domain Checker)）になり、報告は欠けない | (a) | spec-review の手順の文面（背景で同時・報告のファイル・`judge-runs.py wait` を前景で）。仕組みが `claude -p` で効くことは、`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` を 0・20000 にした `claude -p` の試験（陽性対照: 待たない回は報告が欠ける）で確かめた——下の「実験」 |
| 2 | `judge-runs.py wait` は全部のファイルに終わりの印があれば 0、1 つでも無ければ区切りの後に 3 と欠けたファイルの名前、引数の誤りは 2。印の無いファイルを終わったと読まない | (a) | `test-judge-runs.py` の試料と変異 |
| 3 | Red Team の本体と「性質の対応」を分けても、性質の対応は Formal Checker の報告の性質を受け取ってから確かめ、どちらの報告も手順 4 の表に載る | (a) | spec-review の手順・`red-team.md` の文面（読み比べ） |
| 4 | `SPEC_LOOP_TLC_CACHE_DEFAULT=1` のとき、`check-formal-rerun.py`・`formal-statechart.py` は `--cache` を付けなくてもキャッシュを使い、`--no-cache` で外せる。環境変数が無ければ前と同じ（付けなければ記録も読みもしない） | (b)(c)(d)(e) | `test-tlc-cache.py` の試料（陽性対照: 環境変数ありで 2 回目に `キャッシュから`、陰性: 無し・`--no-cache`） |
| 5 | `autopilot-loop.py` が起こす `claude` は `SPEC_LOOP_TLC_CACHE_DEFAULT=1` を持つ | (g) | `test-autopilot-loop.py`（偽の `claude` が環境変数を書く） |
| 6 | モデルが変わっていない段の走らせ直しと judge の確かめは、前に同じ入力で記録した回があれば TLC を起こさず、出力に `キャッシュから` が出る | (b)(d) | 4 と同じ試料（2 回目に偽の TLC が起きない） |
| 7 | `formal-statechart.py` は、キャッシュを使う回に、同じ指紋で前の回が同じ秒以下で時間切れなら TLC を起こさず時間切れ（4）を返し、そう言う。モデル・呼び方・TLC のファイルのどれかが変わる・秒を延ばすと試す。時間切れでない失敗は覚えない | (c) | `test-tlc-cache.py` の試料と変異 |
| 8 | `check-formal-rerun.py` の判定の回は時間切れを覚えない（判定できなかった回を次に走らせる） | (b)(d) | `test-tlc-cache.py`（`remember_timeout` は既定 False） |
| 9 | `tlc-cache.py --report <ファイル>` は `--wait` が読める印（1 行目の PID の行・最後の終わりの印と終了コード）を書き、既にあるファイルには書かない | (b) | `test-tlc-cache.py`（書いたファイルを `check-formal-rerun.py --wait` で読む） |
| 10 | `--wait` は、報告のファイルが猶予（10 秒）のあいだ無ければ 6、PID の行が猶予のあいだ書かれなければ 2 を、区切りの終わりを待たずに返す。走っている・終わったの判定は前と同じ | (b)(d) | `test-check-formal-rerun.py` の試料（時刻を測る）と変異 |
| 11 | `formal-sync.py`（`rerun` を関数で呼ぶ）と正本の CI の雛形はキャッシュを使わない | (e)(f) | `rerun()` の既定は False のまま・雛形に `--no-cache`（`test-check-formal-rerun.py` が雛形を抜き出して走らせる） |
| 12 | 判定役への委譲文と `formal-tlc.md` が、背景の TLC を素の 1 行（`tlc-cache.py --report`）で起こすよう言い、複合の形（`;`・`&&`・`echo "exit=$?"`）を求めない | (b) | 読み比べ・`grep` |
| 13 | 本体の「守る」の行と変異が数で 1 対 1 以上で、足した行の変異が殺せる | — | 各テスト |
| 14 | 判定役の定義が目安の字数に収まる | — | `test-agent-prose.py` |
| 15 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）:
- **本物の判定役（LLM）が報告のファイルを書き、親が `judge-runs.py wait` で待つこと**——仕組みは試験（haiku のサブエージェントが python でファイルを書く）で確かめたが、spec-review の判定役で回してはいない。
- **権限の拒否の数が減ること**（案 D）——委譲文と参照の文面で、本物の判定役の Bash の形は測っていない。
- **`judge-runs.py report` へのヒアドキュメントの 1 行が、autopilot の settings の許可に当たること**——許可の点検（`autopilot-check.py`）は `judge-runs.py` を一覧に持つが、ヒアドキュメントつきの形を本物の `claude -p` の許可で通してはいない（2 パス目の Verifier の注記）。

BLOCKED: 受入基準の外——Issue の完了条件「実案件で 1 周の時間を測り直して書く」は正本（案件のリポジトリ）が手元に無い（環境）。この周の受入基準には入れず、PR コメントで名指しし、Issue を閉じずに残す（`Refs`）。

生成物: `skill-metrics.py` の生成ブロック（dev-loop の `SKILL.md` は触らないので動かない見込み。`--check` で確かめる）。ほかに生成物なし。

プロパティテスト: なし（入力の空間が広い不変条件が無い——印・猶予・指紋は試料の表で足りる）

差分テスト: なし（「振る舞いを変えない」は受入基準 4・8・11 の「環境変数が無ければ・関数の既定は前と同じ」で、既存の試料が全部通ることで見る。`--wait` の起動の猶予は環境変数に依らず振る舞いを変える——変えることを受入基準 10 に挙げたので、差分テストの対象ではない）

## 実験（案 A の仕組み）

`claude -p`（2.1.347・haiku）で、背景のサブエージェント 2 体に `python3 probe_write.py <ファイル> 90`（90 秒待ってから印つきで書く）を走らせた。
- 待った回（親が `probe_wait.py` を前景で繰り返す）: `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=20000` と `=0`（`autopilot-loop.py` が渡す値）の両方で、2 体とも同じ秒に始まり 90 秒後に書いた（区間が重なる＝並列）。親の起動は約 100 秒。
- 陽性対照（待たずに終える回・ceiling 20000）: 2 体ともファイルを書かなかった（約 2 分後に確かめた）。**上限 0（autopilot の値）で待たない対照は取っていない**——0 で待った回が書いたことは上の行で見たが、0 で待たない回が書かないことは見ていない（2 パス目の `/code-review` の指摘）。
- 交絡: 書く側がサブエージェントの Bash で、判定役の報告ではない。モデルは haiku。spec-review の判定役の長さ（数十分）は試していない——観測窓は 1 回 90 秒・各 1 回。

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| キャッシュの既定を CLI で常に入れる | 採らなかった——環境変数で入れる | テスト・CI・`formal-sync.py` が `--cache` なしの「記録も読みもしない」に乗っており、既定を変えると利用者の `~/.cache` に書く・出力に注記が足される。autopilot は環境変数を渡す |
| 時間切れを `README.md` の記録に残す | 採らなかった——キャッシュの置き場所（正本の外）に覚える | 記録の項目を足すと `formal-baseline.py` の形が変わる。別の PC では 1 度試す |
| Red Team の待ちの依存（#1949） | 本体と性質の対応に分ける（利用者の決定） | 性質の対応だけが Formal Checker の報告を要る |
| `--wait` の 1.6 分の原因 | 起動が拒まれて報告のファイルができない回が、区切りの 100 秒を待って 6 になる形と読んだ（推定。案件の記録で確かめていない） | 終わったら直ちに戻るのは今の実装（2 秒ごとに見る）で確かめた |
| 案 F | #1981 に分けた | #1945 と置き場所の決め方が重なる |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1980-autopilot-spec-review-speed`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1980`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `f48967834cb30ec66a090ca7b50ce6ab68ce0534`
- 手順 4: 実装を終えた（`check-all.py` 135 本、落ちたのは件数の行だけ——足して直した）
- 割り目（手順 4 の後）: AskUserQuestion で訊いたが答えが無かった（300 秒）——このまま続けた
- 交絡を潰した手順: 上の「実験」（陽性対照つき）
- 1 パス目: Verifier（sonnet）反証 2 件・報告 `/private/tmp/claude-503/s/188660483182/scratchpad/gate-1980-verifier-1-20261215T082339Z.md`（ファイルは書かれず hand-back で届いた）／`/code-review` 指摘 7 件・報告 `/private/tmp/claude-503/s/188660483182/scratchpad/gate-1980-code-review-1-20261215T082339Z.md`。終点 03218ddf。指摘対応の起点 03218ddf、直しは b1575b21（採否は下の表）
- 2 パス目の前の割り目: AskUserQuestion で訊いたが答えが無かった（300 秒）——このまま続けた
- 2 パス目: Verifier（sonnet）反証 0 件・注記 3 件・報告 `/private/tmp/claude-503/s/188660483182/scratchpad/gate-1980-verifier-2-20261215T093211Z.md`／`/code-review` 指摘 6 件・報告 `/private/tmp/claude-503/s/188660483182/scratchpad/gate-1980-code-review-2-20261215T093211Z.md`。終点 cae04923。直しの起点 cae04923（採否は下の表）
- 狭いパス: Verifier（sonnet）反証 1 件（弱）・報告 `/private/tmp/claude-503/s/078143725339/scratchpad/gate-1980-verifier-narrow-20261215T120000Z.md`。起点 cae04923・終点 61b4e67b。指摘は直さず人間に渡す（下の表）
- 当て直し: 利用者の指示（2026-12-16）で狭いパスの反証 1 を直した（c61f75d9）。Verifier（sonnet）反証 0 件・報告 `/private/tmp/claude-503/s/078143725339/scratchpad/gate-1980-verifier-recheck-20261216.md`。起点 bdd7a284・終点 c61f75d9。受入基準 1・3 を満たす

```dev-loop-gates
周の base: f48967834cb30ec66a090ca7b50ce6ab68ce0534
関門: Verifier 1 03218ddf 反証=2
関門: /code-review 1 03218ddf 指摘=7
関門: Verifier 2 cae04923 反証=0
関門: /code-review 2 cae04923 指摘=6
関門: 狭いパス cae04923 61b4e67b 反証=1
関門: 当て直し bdd7a284 c61f75d9 反証=0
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

## 起票

- この周の起票: 1 件（#1981。案 F を分けた。利用者の指示）

## 関門の指摘の採否（1 パス目）

| 出所 | 指摘 | 採否 | 理由 |
| --- | --- | --- | --- |
| code-review 1・Verifier 反証 1 | Red Team の 2 つの呼び出しが判定役の記録の表で 2 行になり `check` が 1 | 直す | 受入基準 3 を破る（実測で再現）。`usage` に 2 つの jsonl を足し合わせる口を付け、1 行にする |
| code-review 2 | 報告をヒアドキュメントで書かせる指示が「素の 1 行」と食い違い、`rm` も要る | 直す | 受入基準 1・12 を破る（autopilot の許可で拒まれうる）。`judge-runs.py report`（標準入力・既にあるファイルに書かない）・在らない名前・通知の本文への逃げ道 |
| code-review 3 | 対の実行の影の報告を待つファイルと印が決まっていない | 残課題 | autopilot は対の実行をしない。影のヒアドキュメントは前からの形 |
| code-review 4 | `tlc-cache.py --report` の信号の窓 | 残課題 | 窓は短く、受入基準 9 の形は試料で確かめた。示せていない |
| code-review 5 | 覚えた時間切れが utime で延びて片付けで消えない | 残課題 | 受入基準 7（秒を延ばせば試す）は保たれる。期限は別に決める |
| code-review 6 | 猶予で抜けた直後に PID の行が出ると 3 の文言の秒が違う | 残課題 | 終了コードは正しい。文言だけ |
| code-review 7 | 計画の未証明と BLOCKED に同じ項目 | 直す | 計画の記述の食い違い。未証明から外した |
| Verifier 反証 2 | `差分テスト: なし` の理由が `--wait` の猶予を覆わない | 直す | 理由に書き足した |
| Verifier 低 | 変異「時間切れの印を見ずに覚える」が落ちない（rc None の非時間切れの経路） | 残課題 | 経路に届く試料が作れていない（Verifier も届かなかった）。示せていない |

## 関門の指摘の採否（2 パス目）

直す線: 既定（手順 3 の回答）。

| 指摘 | 中身 | 採否 | 理由 |
| --- | --- | --- | --- |
| Verifier 注記 1 | `report` のヒアドキュメントが非対話の許可に当たるかを測っていない | 直す | 未証明に足した（主張の訂正） |
| Verifier 注記 2 | `usage` が秒を足すことは docstring だけ | 残課題 | 試料（秒 105）で見ている。文面だけ |
| Verifier 注記 3 | UTF-8 でない標準入力で traceback（rc 1） | 残課題 | 判定役は UTF-8 の本文を書く。示せていない |
| code-review 1 | 性質の対応の呼び出しをいつ起こし、どう待つかが手順に無い | 直す | 受入基準 1（待ちは最も遅い体）を破る。Formal Checker の印が付いた回に起こし、待つファイルに足すと書いた |
| code-review 2 | `tlc-cache.py --report` が既にあるファイルを脇へ移さず、同じ名前の `--wait` が前の印で 0 を返す | 直す | 受入基準 9 を破る。`check-formal-rerun.py` と同じ `set_aside` を呼び、試料と変異を足した |
| code-review 3 | 起動の猶予 10 秒が CPU の負荷で誤る | 残課題 | 示せていない |
| code-review 4 | `usage` は 1 つの jsonl が読めなければ全部落ち、モデルが違えば `A・B` | 直す（後半） | 性質の対応だけの呼び出しを主と同じ `model` で起こすと SKILL に書いた。前半は既存の挙動 |
| code-review 5 | ヒアドキュメントが許可に「当たる」と言い切っている | 直す | 測っていない主張。docstring を弱め、未証明に足した |
| code-review 6 | 実験の待たない対照が上限 20000 だけで 0 では取っていない | 直す | 実験の節と SKILL に書き足した（測り直しはしない） |

## 狭いパスの指摘（直さず人間に渡す）

| 指摘 | 中身 | 扱い |
| --- | --- | --- |
| Verifier 狭いパス 1 | SKILL.md の「3 の出力が Formal Checker のファイルを名指さなくなった回に性質の対応を起こす」は、`wait` が 3 を経ずに 0 を返す（Formal Checker が最も遅い）形を扱っていない——0 で手順 4 へ進めば性質の対応が抜ける。区切りの途中で Formal Checker が終わると起こすのが最大 100 秒遅れる | 狭いパスでは直さず PR で渡した。**利用者の指示（2026-12-16「PRを直してすすめて」）でこの PR で直す**——待ちを 2 段に分けた（Formal Checker の報告 1 つだけを待ち、0 で性質の対応を起こし、残りの全部を待つ）。直しには Verifier の当て直しを 1 回当てる |
