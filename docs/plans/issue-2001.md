# Issue #2001: test-check-formal-rerun-jobs.py が main の先端の check-all で落ちた（SIGINT で 20 秒以内に終わらない）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1992 --absent` の起動（2026-12-16T02:01Z）。親 Issue #1992。
  利用者の直接の指示（2026-12-16。「修正して」）で回す周で、親 Issue の一覧の外（台帳に足した）。
- 使った線（出所: cruise の確かめた線（台帳 `issue-1992`）——利用者の確認・親 Issue #1992 の `cruise:` の行・2026-12-16T02:01:26Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`。**`マージ` の線は無い**——この周はマージしない（PR を作り、PR 側の CI を見るところまで）。
- 周の途中の課題の線は台帳に無い——既定 `外に出す`（`references/found-lines.md`）。
- 版の上げ方: **上げない**——変えるのはリポジトリの `scripts/` の回帰テストと計画ファイルだけで、`plugins/` の中身を変えない（`check-version-bump.py` の対象の外）。

## 切り分け（実データ）

**原因は、走らせる側が SIGINT を無視（`SIG_IGN`）にしていて、それがテストの起こす試料に受け継がれること。** 本体の不具合ではない。

- 本体（`check-formal-rerun.py`・`check-tlc.py` の `catch_signals`）は、**親が無視にした信号は無視のまま**にする（#1600 の決まり。docstring の「守ること」の表と、`test-check-formal-rerun.py` が `preexec_fn` で `SIG_IGN` にした試料で見ている）。
  非対話のシェルの背景のジョブ（`( … ) &`）は SIGINT を無視にして子に渡す——試料の `check-formal-rerun.py` は SIGINT を無視のまま走り続け、テストの 20 秒の期限で落ちる。
- **2 回の観測はどちらも `( … ) &` で起こした `check-all.py` の中だった**（トランスクリプトから引いた起動のコマンド）:
  - 親の main の先端の回（2026-12-16T06:22Z）: `(python3 …/run-serial.py -- python3 scripts/check-all.py > …/main-checkall.txt 2>&1; echo …) &`
  - #1982 の周の回（2026-12-16T02:42Z）: `(python3 …/run-serial.py --timeout 3600 -- python3 scripts/check-all.py > $OUT 2>&1; echo …) & echo $! > $OUT.pid`
  - どちらも SIGTERM を通り、SIGINT で落ちた（SIGHUP は SIGINT の後なので走っていない）。
- **再現（負荷の無いときに、同じ出力で）**——`python3 scripts/test-check-formal-rerun-jobs.py 信号`:
  - 素の前面: 緑（1.7 秒）。
  - `trap '' INT` の下: `NG: 信号 SIGINT: 20 秒で終わらない（走っている TLC を待っている）`（20.9 秒）。
  - `( … ) &` の形（親と同じ）: 同じ NG。
  - 手元の確かめ: 非対話のシェルで `( python3 … & )`・`bash -c 'python3 … & wait'` の中の Python は SIGINT が `SIG_IGN`、前面と Claude Code の `run_in_background` では `default_int_handler`。
- **負荷については弱めて言う**: 負荷の無い回で SIGINT を無視にすれば同じ失敗が出ること、2 回の観測がその形の中だったことまで。**負荷だけで同じ失敗が出るかは測っていない**（期限は延ばさない——負荷が原因だと示す証拠は無い）。

## 変更範囲

触る:

- `scripts/test-check-formal-rerun-jobs.py` — 本体（試料）を起こすところ全部で、信号の扱いを既定から始める（`preexec_fn`）。走らせる側が無視にしていても通ることを見る検査を足す。docstring
- `docs/plans/issue-2001.md` — この計画

触らない:

- `plugins/spec-loop/scripts/check-formal-rerun.py`・`check-tlc.py`——親が無視にした信号は無視のまま（#1600）は正しい決まり
- テストの 20 秒の期限（延ばさない——負荷が原因だと示す証拠が無い）
- ほかの回帰テスト（下の「横に洗った」の結果を見て決める——当たれば計画に足してから触る）
- cruise の `references/parallel.md` の背景の起動の形（`run_in_background` の形は SIGINT を無視にしない。`( … ) &` で起こした側の形の問題は、テストが走らせる側に依らなくすることで閉じる）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「試料は既定の信号の扱いから始める」を述べる箇所は、このテストの本体を起こす 6 か所（`World.run`・信号・報告・例外・途中の信号・回収）と docstring。同じテストの中なので 1 つの周で揃える。

## デプロイ経路

リポジトリの回帰テストだけ——プラグインの配布にも公開ページにも乗らない（反映経路なし）。**この周はマージしない**（`マージ` の線が無い）。

## 受入基準

経路（入口）——テストが本体を起こすところ: (a) `World.run`（並び・並列・報告の並び・引数）、(b) 信号、(c) 報告（`--report` と SIGTERM）、(d) 例外（`raiser.py` 越し）、(e) 途中の信号（`midway.py` 越し）、(f) 回収（SIGKILL）。
走らせる側の信号の扱い: 前面（既定）／`( … ) &` と `trap '' INT`（SIGINT が無視）／`nohup` と `trap '' HUP`（SIGHUP が無視）。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 走らせる側が SIGINT を無視にしていても、テスト全部（変異テストを含む）が緑 | (a)〜(f) の起こし方で信号の扱いを既定に戻す。`trap '' INT` の下と `( … ) &` の形で全部を走らせる。**陽性対照**: 直す前のテストは同じ形で `NG: 信号 SIGINT: 20 秒で終わらない` |
| 2 | 走らせる側が SIGHUP を無視にしていても、テスト全部が緑 | `trap '' HUP` の下で全部を走らせる。**陽性対照**: 直す前のテストは同じ形で SIGHUP で落ちる |
| 3 | 素の前面でも今までどおり緑で、変異は全部、名指しした検査の名指しした表明で落ちる | テスト全部を走らせる |
| 4 | テストの中に、走らせる側が無視にした場合を見る検査があり、起こし方から既定に戻すのを外すと落ちる | 足す検査は、テストの側で SIGINT・SIGHUP を無視にしてから信号の検査を当てる。**陽性対照**: `preexec_fn` を外したテストで、その検査が落ちる |
| 5 | 本体は変えず、親が無視にした信号は無視のまま（#1600）を保つ | `git diff` に `plugins/` が無い。`test-check-formal-rerun.py` が緑 |
| 6 | 全部の歯止め（`check-all.py`）と PR 側の CI が緑 | 順番待ち越しに回す。`gh pr checks` |

- 生成物: なし（`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` を触らないので変わらない。図の書き出しも無い）。
- 未証明: なし。BLOCKED: なし。
- プロパティテスト: なし（信号の扱いは 3 値（既定・無視・扱い）× 3 信号の有限の組で、例で全部当てられる）。
- 差分テスト: なし（テストの起こし方を直すだけで、本体の振る舞いを変えない——変わらないことは本体の差分が 0 行で見る）。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

## 横に洗った（同じ配置の実験）

`( … ) &` の形で回した 2 回の `check-all.py` で、信号を送るテストのうち CACHED で走っていなかったもの（`test-run-serial.py`・`test-outer-loop.py`・`test-render-diagrams.py`、片方で CACHED の `test-autopilot-loop.py`・`test-check-all.py`）を、SIGINT を無視にした下で走らせる。**結果: この周では洗っていない**（変えるのは当該テストだけ。ほかのテストの SIGINT 無視の下での振る舞いは未測定で、残課題として PR に書く。check-all が `( … ) &` 越しで再び落ちたら当たる）。

## 未解決の判断・確認待ち

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2001-inherited-sigint`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2001`・起点 `2e6c9877`・base `origin/main` → `2e6c98770eabf3e0783e9d1e3a95f3fcbf1b611d`
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 関門: 検証（Verifier・/code-review）は PR 後に 1 パス。ローカル: 本体テスト全部が `( … ) &` 越しで緑（SIGINT 無視の下・変異 17 件）、`preexec_fn` を無効にした陽性対照で `NG: 走らせる側が無視: 信号 SIGINT: 20 秒で終わらない`
- 交絡を潰した手順: 上の「切り分け」——同じ出力を負荷の無い回で、信号の扱いだけを変えて出し入れした（前面は緑・無視は NG）。負荷だけで出るかは測っていない（主張を弱めた）

## 既知の限界・決着済みの論点

- 期限（20 秒）を延ばさない——負荷が原因だと示す証拠が無く、無視の継承なら延ばしても落ちる。
- 本体の「親が無視にした信号は無視のまま」を変えない——#1600 の決まりで、`nohup` の下の SIGHUP などで利用者が望む振る舞い。

## 件数

- この周の起票: 0 件

## 関門の記録

```dev-loop-gates
周の base: 2e6c98770eabf3e0783e9d1e3a95f3fcbf1b611d
関門: Verifier 1 6969c78500146326ddc5ea47f3838445980e89b5 反証=0
関門: /code-review 1 6969c78500146326ddc5ea47f3838445980e89b5 指摘=3
関門: 2 パス目 該当なし 6969c78500146326ddc5ea47f3838445980e89b5
関門: 狭いパス 該当なし
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```

- Verifier 1（opus）: 反証 0 件。F1（計画の「横に洗った」の結果が未記入）は「洗っていない」と書いて直した（計画ファイルのみの変更）。
- /code-review 1（medium）: nit 3 件。振り分け:
  - `preexec_fn` とスレッドの併用の恐れ → **捨てる**: テストの走らせ側（`main`）は単一スレッド。スレッドを使うのは試料（子）の中だけ。
  - `inherited` が `signals()` しか通らない → **捨てる**: SIGINT・SIGHUP を送るのは `signals()` だけ（他の経路は SIGTERM のみで、継承された無視の影響を受けない）。
  - `inherited` の `finally` で `getsignal` が None のとき SIG_DFL に戻す → **記録だけ**: Python のプロセスの INT・HUP は None にならない（到達しない）。
- 受入基準 2: `trap '' HUP` の下で本体全部（検査 11 件・変異 17 件）が緑。6: `check-all.py --no-cache` は 122 本が緑のまま 3600 秒の期限で打ち切られ、残りを含む通常の全部通しは `14/136 本を回した（失敗 0）`・exit 0。
