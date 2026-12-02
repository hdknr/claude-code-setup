# Issue #1805: test-formal-statechart.py が check-all の並行の下で SIGINT の試料を落とす

#1805 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。cruise #1633 の終わりに起票した不具合。

## 根因（この周で確かめたこと）

**負荷ではない。テストを `cmd &` の下で走らせると、SIGINT が無視の扱いで継がれる**のが原因（確かめた範囲と推定の境は下の各行）。

- 非対話のシェルの `cmd &` は、子の SIGINT（と SIGQUIT）を無視（SIG_IGN）にして起こす。無視の扱いは exec を越えて継がれる。
  `bash -c "python3 -c 'print(signal.getsignal(SIGINT))' & wait"` → `1`（SIG_IGN）。前景の Bash・道具の背景実行（`run_in_background`）では既定（`default_int_handler`）だった。
- `check-all.py` → テスト → 本体（`formal-statechart.py`）へ無視が継がれ、本体は設計どおり「親が無視にした信号は無視のまま」（#1594）にするので、
  SIGINT の試料だけが「信号の後 30 秒で終わらない: ''」で落ちる（SIGTERM・SIGHUP は `&` で無視にならないので通る）。
- 再現（scratchpad の道具 `repro1805.py`。テストの `signal_problems` を読み込んで回す）:
  - 負荷なし 5 回 × 3 信号: 全部緑。CPU の忙しいプロセス 40 本の下で 10 回 × 3 信号: 全部緑（30/30）——**負荷では再現しない**。
  - check-all と同じ起こし方（自分のプロセスグループ・パイプ）で 5 回 × 3 信号: 全部緑。
  - **`bash -c "… & wait"` で 1 回: SIGINT だけ FAIL（30.2 秒・`信号の後 30 秒で終わらない: ''`）、SIGTERM・SIGHUP は ok**——Issue の出力と同じ。
- **Issue の回が `&` で起こされたことは、トランスクリプトで確かめた**（1 パス目の /code-review の CR1-3 を受けて）: 落ちた回（2026-12-01T13:17。cruise #1633 の親＝この周と同じ会話の前半）の Bash は
  `( python3 …/run-serial.py -- python3 scripts/check-all.py > … 2>&1; echo "__DONE__ exit=$?" >> … ) &`——サブシェルを `&` で起こしていた（道具の `run_in_background` も付いていたが、
  `run_in_background` だけでは SIGINT は既定のままだった——この周の実測）。
- **#1794 の周（PR #1804）の子の 4 回がどう起こされたかは見ていない**——推定（同じ形で落ちたので、同じく `&` の下だったと読むが、確かめていない）。

## 周の形

- 直す線: 既定（出所: `.claude/dev-loop.md` に `直す線:` の行が無く、手順 3 で AskUserQuestion で訊いたが 300 秒で答えが返らなかった（2026-12-02）ので既定）
- 依存の追加・更新: なし
- 仕様の振る舞い: 変えない（テストだけを直す。本体 `formal-statechart.py` は触らない）
- 形式検査のモデル: このリポジトリに正本のモデルは無い（`docs/v<n>/spec/formal/` が無い）
- プロパティテスト: なし（信号の扱いは 3 つの信号 × 2 つの扱いの小さい有限の空間で、全部を列挙して当てる）
- 差分テスト: なし（受入基準に「振る舞いを変えない」を含まない——本体は変えず、テストの前提を作るだけ）
- 生成物なし（`scripts/` のテストだけ。図の書き出し・`skill-metrics.py` の生成ブロック・`diagrams/exports.json` に関わらない）
- 実験あり——交絡と潰した手順は「交絡」の節

## 変更範囲

触る:

- `scripts/test-formal-statechart.py` — 信号の試料で本体を起こす子の信号の扱いを既定に戻す・その前提の検査（陽性対照つき）
- `docs/plans/issue-1805.md` — この計画

触らない:

- `plugins/spec-loop/scripts/formal-statechart.py`・`check-tlc.py`——本体の「親が無視にした信号は無視のまま」は正しい設計（#1594）で、直すのはテストの前提
- `scripts/check-all.py`——子の SIGINT を既定に戻す案は採らない（下の「決着済みの論点」）
- ほかの SIGINT を使うテスト（`test-check-alloy.py`・`test-check-formal-rerun.py`・`test-run-serial.py`・`test-check-all.py`・`test-check-mutation-claims.py`）——
  同じ前提に乗るかを確かめた: main の版を `bash -c "… & wait"` で 1 回ずつ回し、5 本とも緑（rc=0）——同じ形で落ちるのはこの 1 本だけ（広げない）
- プラグインの版（`plugins/` を触らないので上げない）

## デプロイ経路

main への push で GitHub Actions がサイトを作り直すが、触るのは `scripts/` のテストと計画ファイルだけで、プラグインもサイトの中身も変わらない。
`.claude/dev-loop.md` の宣言は `マージの反映: ドキュメントとプラグインの配布`（リポジトリの性質の宣言で、記録はそれと揃える）。

## 周の大きさ

同じことを述べる箇所: テストの docstring の「見るもの 7」と、`default_signals` の docstring と、新しい検査の見出しの 3 箇所（同じファイルの中）。
分けない理由: 1 つの前提を作る直しで、3 箇所とも同じファイル・同じ周の中にある。

## verify の受入基準（不変条件 × 経路）

| # | 不変条件 | 経路（破りうる入口）と守り方 |
| --- | --- | --- |
| A1 | 信号の試料（SIGTERM・SIGINT・SIGHUP）が、テストを走らせた側の信号の扱いに依らず、本体の「信号で止まる」振る舞いを当てる | 入口: 前景の直起動／`cmd &`（SIGINT 無視）／`nohup`（SIGHUP 無視）／走らせた側の信号のマスク（ブロック。2 パス目の CR2-1 で足した経路——`default_signals` がブロックも外し、テストが 3 つをブロックした下でも 3 つの試料と片付けの試料を回す）／check-all（自分のプロセスグループ・パイプ）／run-serial 越し／CI。守り方: 本体を起こす子で 3 つの信号を既定に戻す（`preexec_fn=default_signals`）。テスト自身が 3 つを無視にした下で 3 つの試料を回す検査で見る |
| A2 | 直しが本体の「親が無視にした信号は無視のまま」の試料（`親が無視にした信号: *`）を弱めない | 入口: `ignored_problems` の `preexec_fn`（その信号だけ SIG_IGN）。守り方: その試料は触らず、既存の変異（「親が無視にした信号を奪う」ほか）が殺されることを見る |
| A3 | 前提の検査が判別する——直しを外した写しで赤になる | 入口: `signal_problems` の `preexec_fn` を外す。守り方: 陽性対照（戻さない子は無視を継ぐ）と、写しを `&` なしの前景で回して赤になること |
| A4 | テストを緑にするための skip・sleep・待ちの延長・リトライ・期待のゆるめを入れていない | 入口: 差分の全部。守り方: 30 秒・60 秒の待ち・試料・期待を変えていないことを差分で見る |
| A5 | 既存の試料と変異が全部通り、変異の数が減らない（`OK: 試料 45 件・変異 53 件`） | 入口: テストの前景の直起動・`&` の下・check-all |
| A6 | 交点: A1 × A4——前提を作る直しが、待ちを足して通す形になっていない | 直しは信号の扱いを変えるだけで、時間に触れない |

証明できないもの（未証明）: なし。
**CI（Linux）の上での `&` の扱い**は、POSIX のシェルの決まり（非対話のシェルの非同期のリストは SIGINT・SIGQUIT を無視）で同じはずだが、Linux では走らせていない——CI は `&` で起こさないので、CI での合否には関わらない。

## 未解決の判断・確認待ち

- なし

## 起票

- この周の起票: 0 件

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1805-statechart-sigint-ignored`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1805`・
  起点 `3aa45d1f`・base の参照 `origin/main`・base の SHA `3aa45d1f77269689b87aff5404010606f6ce712c`
- 割り目（手順 4）: AskUserQuestion で訊いたが 300 秒で答えが返らなかった（2026-12-02）——割らずに続けた
- 1 パス目の指摘対応の起点: `fa22f46c38fca0f21e9a7344beaefe39c050cb73`（1 パス目の 2 つの関門に渡した HEAD）
- 関門 1 パス目: Verifier（sonnet・`dev-loop:dev-loop-verifier`。報告 `…/scratchpad/gate-1805-verifier-1.md`）**反証 0 件**。`/code-review high`（報告 `…/scratchpad/gate-1805-review-1.md`。
  起動の直後に受入基準の受け渡し（`prompts/review-handoff.md`）を SendMessage で送った——起動の引数には base しか渡していなかった）**指摘 4 件**（直す 1・残課題 2・計画の記述 1）。手順 4 への差し戻しなし
- 割り目（2 パス目の前）: AskUserQuestion で利用者が「ここで割る」を選んだ（2026-12-02）
- **再開点**（2 パス目の前に書いたもの。いまは関門が全部済んだ——上の狭いパスの行）: 1 パス目の指摘対応は済み（終点 `e1cd318d77bc6fce2ecf8962893260b250e3fd07`。起点 `fa22f46c…` からの差分は 0 行ではない）。
  **残っているのは 2 つ**——(1) 手順 5 の Verifier の当て直し（2 パス目。base `3aa45d1f…` を渡し、指摘対応の差分 `fa22f46c..e1cd318d` を名指す）、
  (2) 手順 6 の `/code-review` 2 パス目（受入基準の受け渡しを起動の文面に入れる——1 パス目は起動の後に SendMessage で送った）。
  2 パス目の指摘対応を始める前に、その直前の HEAD を狭いパスの起点としてここに書く
- 2 パス目（2026-12-02 に `/clear` 後の再開で起動）: Verifier（sonnet・`dev-loop:dev-loop-verifier`。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1805/1884a601-03d0-4e01-940c-bb69ae36d45b/scratchpad/gate-1805-verifier-2-20261202T044110Z.md`）・
  `/code-review high`（報告 同じ scratchpad の `gate-1805-code-review-2-20261202T044110Z.md`。受入基準の受け渡しを起動の引数に入れた）。
  結果: Verifier **反証 0 件**。`/code-review` **指摘 3 件**（CR2-1 直す・CR2-2 / CR2-3 残課題。採否の表（2 パス目））
- 2 パス目の指摘対応の起点（狭いパスの起点）: `e25681f6c1fc9ca08f6dc839aa9e57456429579c`（指摘対応に入る直前の HEAD）
- 2 パス目の指摘対応の終点: `267e70af4793721b2d53428214f9eb8ee067ad26`（CR2-1 を直した。check-all は緑——1 回目は回している間に計画ファイルを編集して `test-intake-code.py` の「作業ツリーを変えていない」が落ちた。編集せずに回し直して失敗 0）
- 狭いパス: Verifier（sonnet・`dev-loop:dev-loop-verifier`。報告 同じ scratchpad の `gate-1805-narrow-1-20261202T045611Z.md`）**反証 0 件**（独立の変異 3 本——`ignored_problems` を戻す・SIGINT だけ外す・外す行を消す——はどれも赤、素通り 0）。
  **関門は全部済んだ**——残るのは PR の作成・PR 側の CI・マージの前の照合と承認
- PR #1817（head `eb134cf0`）: PR 側の CI 21 pass・1 skipping・`MERGEABLE`。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）。`check-gates.py` は照合を通った。マージは利用者の承認待ち
- 1 パス目の指摘対応: CR1-1 を直した（`cleanup_problems` も既定に戻した子で起こし、無視の下の検査に足した）。CR1-3 は計画の「根因」を確かめた事実で書き直した

### 交絡

- 「負荷が原因」の候補: CPU の忙しいプロセス 40 本の下で 30/30 緑 → 負荷では起きない（陰性）。同じ道具を `&` の下で回すと SIGINT だけ 1/1 赤（陽性）——同じ観測点で両側を見た。
- 「check-all の起こし方（プロセスグループ・パイプ）が原因」の候補: 同じ起こし方で 15/15 緑 → 違う。
- 「テストの直しが本当に前提を作ったか」: 直しを外した写しで、新しい検査が `信号の後 30 秒で終わらない: ''` で赤（陽性対照）。直した版は前景・`&` の下とも `OK: 試料 45 件・変異 53 件`。
- 観測窓: macOS（Darwin 27.2.0）・この PC の Python 3 だけ。Linux では走らせていない。

### 関門の記録

```dev-loop-gates
周の base: 3aa45d1f77269689b87aff5404010606f6ce712c
関門: Verifier 1 fa22f46c38fca0f21e9a7344beaefe39c050cb73 反証=0
関門: /code-review 1 fa22f46c38fca0f21e9a7344beaefe39c050cb73 指摘=4
関門: Verifier 2 e25681f6c1fc9ca08f6dc839aa9e57456429579c 反証=0
関門: /code-review 2 e25681f6c1fc9ca08f6dc839aa9e57456429579c 指摘=3
関門: 狭いパス e25681f6c1fc9ca08f6dc839aa9e57456429579c 267e70af4793721b2d53428214f9eb8ee067ad26 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- **`check-all.py` で子の SIGINT を既定に戻す案は採らない**——直すのはテストの前提で、テストを `&` で直に走らせた場合（check-all を通らない）にも効く形にするため。check-all の `stop_all` が `&` の下で子に SIGINT を送っても子が無視する（GRACE の後の SIGKILL で止まる）ことは、この周の受入基準の外として残課題に書く。
- **本体（`formal-statechart.py`）の「親が無視にした信号は無視のまま」は変えない**——#1594 で決めた設計（`nohup` で起こした実行を端末を閉じただけで止めない）。
- 決着の理由が誤っていると判断したなら、それは新しい反証である。

### 採否の表（1 パス目）

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V1: 反証 0 件 | — | — | — |
| CR1-1: `信号: 片付けの途中`（`cleanup_problems`）は信号の扱いを戻さずに本体を起こすので、走らせた側が SIGTERM を無視にしていると落ちる。新しい検査はそれを見ない | 示せる——`bash -c "trap '' TERM; exec python3 scripts/test-formal-statechart.py"` で `NG: 試料: 信号: 片付けの途中: … 終了コード 0（期待 143）`（レビューの実測） | A1 | 直す |
| CR1-2: #1805 の検査の間、テスト自身が 3 つの信号を無視にしているので、Ctrl-C・check-all の `stop_all` の SIGINT がテストに効かない（数秒の窓） | 示せない（走らせていない。レビューの読解） | 無し（A1〜A6 は試料が前提を作るかを見る。テストを止められるかは基準の外） | 残課題 |
| CR1-3: 計画の「根因」が、Issue の回が `&` で起こされたことを確かめた事実のように書いている | 記述の指摘（計画ファイルは関門の検査対象外） | 無し | 計画の記述を確かめた事実で書き直した（Issue の回は `&` だった——トランスクリプトで確認。#1794 の子は推定のまま） |
| CR1-4: 最後の行 `OK: 試料 45 件・変異 53 件` が #1805 の試料を数えないので、新しい検査が走ったかを要約から読めない | 示せない（失敗ではない。検査が落ちればテストは NG で止まる） | 無し（A5 は既存の数が減らないこと） | 残課題 |

### 採否の表（2 パス目）

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V2: 反証 0 件 | — | — | — |
| CR2-1: `default_signals` は扱いを戻すだけで、exec を越えて継がれる信号のマスク（ブロック）を外さない。走らせた側が SIGINT をブロックしていると SIGINT の試料が落ちる | 示せる——著者が走らせた: `python3 -c "…pthread_sigmask(SIG_BLOCK,{SIGINT}); os.execv(… test-formal-statechart.py)"` → rc=1・`NG: 試料: 信号: SIGINT: 信号の後 30 秒で終わらない: ''` | A1 | 直す（`default_signals` で 3 つのブロックも外す・ブロックした下の検査と陽性対照を足す。直した後、3 つをブロックした下で走らせると変異「親が無視にした信号を奪う」が生き残った——`ignored_problems` もブロックを継いでいた——ので、その子も `default_signals` の後にその信号だけを無視にする形にした） |
| CR2-2: #1805 の検査の間にテスト自身が 3 つを無視・ブロックしているので、その間の Ctrl-C は本体の子だけに届き、誤った原因（終了コード 130（期待 143））を名指す NG になりうる | 示せない（レビューの読解。走らせていない） | 無し（A1〜A6 はテストを止める操作を含まない） | 残課題（CR1-2 と同じ窓。直すなら試料の子を `start_new_session=True` で切り離す） |
| CR2-3: 陽性対照は SIGINT しか見ないのに、docstring は 3 つとも見るように読める | 示せない（読解。壊れれば後ろの試料で赤にはなる——原因の名前がずれるだけ） | 無し | 残課題（CR2-1 の直しで docstring を「SIGINT の無視・ブロックを継ぐ陽性対照」に書いたので、読み違いは減った） |
