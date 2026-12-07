# Issue #1881: spec-loop の TLC の検査結果を指紋でキャッシュする

## 変更範囲

触る:

- `plugins/spec-loop/scripts/tlc-cache.py` — 新規。指紋・キャッシュの読み書き・判定役が直に走らせる回の入口（CLI）
- `plugins/spec-loop/scripts/check-formal-rerun.py` — `--cache` を足す（既定は使わない）
- `plugins/spec-loop/scripts/formal-statechart.py` — `--cache` を足す（既定は使わない）
- `plugins/spec-loop/agents/formal-checker.md` — キャッシュを使ってよい検査と使わない検査
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 同上（手順 3・6 の走らせ直しと図）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/spec-loop/references/spec-exit.md` — 条件 4 の走らせ直しにキャッシュを付けてよいこと
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-tlc-cache.py` — 新規の回帰テスト（変異テストを含む）
- `scripts/test-check-formal-rerun.py` — 同じ（下の行）
- `scripts/test-formal-statechart.py` — 本体の呼び出しを変えたので、変異の文字列を合わせる（振る舞いの期待は変えない）
- `scripts/check-all.py` — 上のテストの登録
- `.github/workflows/plugins.yml` — 上のテストの CI のステップ
- `CLAUDE.md` — 新しいスクリプトとテストの行
- `docs/plans/issue-1881.md` — この計画

触らない:

- 案 2（陽性対照の並列化）・案 3（内部の Q&A 表の行の指紋）——この周の外（手順 3 の回答が返らなかったので推奨の「案 1 だけ」で進めた。PR の残課題に書く）
- dev-loop の `formal-sync.py`・CI の雛形（`references/tree.md`）——キャッシュを使わない（既定のまま）
- `check-tlc.py` の `run_model`——変えない（キャッシュは外から包む）

依存の追加・更新: なし
差分テスト: なし（既定（`--cache` なし）の振る舞いは変えない。既存の回帰テストがそのまま通ることで見る——旧い実装を正解にする比較は要らない）
プロパティテスト: なし（指紋の入力は 4 種で、種ごとの変異と陽性対照で当てる。値の空間を探る性質ではない）
生成物: なし（`skill-metrics.py` は dev-loop の `SKILL.md` だけ・図は触らない）

複製の数: 「キャッシュを使ってよい／使わない検査」の決まりは `tlc-cache.py` の docstring を原本にし、formal-checker.md・spec-review の SKILL.md・spec-exit.md・CLAUDE.md は指すだけ（4 箇所が指す。分けないのは、使う側ごとに手順の位置が違うから）。

## デプロイ経路

main へのマージ = プラグインの配布（`.claude/dev-loop.md` の「マージの反映: ドキュメントとプラグインの配布」）。

## 受入基準

不変条件 × 経路。経路（TLC を起こす入口）: (a) `check-formal-rerun.py`（前景・`--report`）、(b) `formal-statechart.py`、(c) 判定役が直に走らせる回（`tlc-cache.py` の CLI）、
(d) dev-loop の `formal-sync.py`（`rerun` を読み込む）、(e) 正本の CI の雛形、(f) `check-tlc.py` の確かめ。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | キャッシュを使う回で入力が変わらなければ、2 回目は TLC を起こさずに同じ終了コード・出力（判定・状態数）・書いたファイル（状態グラフの `.dot`）を返し、キャッシュから返したこと（指紋・記録した日時）を出力に出す | (a)(b)(c)。テストで偽の TLC の起動回数を数え、2 回目が 0 回・結果が同じ・印が出る |
| 2 | `.tla`・`.cfg`・TLC の版（呼び方に名の出るファイルのバイト）・呼び方と足したオプションのどれか 1 つを変えると当たらない | 変異ごとに陽性対照（変えなければ当たる）を取る |
| 3 | 反例のトレースの回（`-dumpTrace`）・時間切れ・起動できない回・止められた回は記録しない。呼び方から TLC のファイルを決められなければ使わず、そう言う | (a)(b)(c) 共通の `tlc-cache.py` |
| 4 | `--cache` を付けなければ前と同じ（記録も読みもしない） | (a)(b)。(d)(e)(f) は付けない——既存の回帰テストが通る |
| 5 | キャッシュは正本の外（既定 `~/.cache/spec-loop/tlc`、環境変数で変えられる）に置き、正本にも作業ツリーにも書かない | テストは環境変数で一時ディレクトリに向ける |
| 6 | 壊れた・食い違う記録は使わず、走らせ直す（誤った結果を返さない） | 記録を壊した試料 |
| 7 | formal-checker.md・spec-review の手順に、キャッシュを使ってよい検査（判定だけの回・状態グラフ）と使わない検査（反例のトレース）を書く | 文面 |
| 8 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目で渡す | 手順 5・6 |

未証明: 本物の TLC・本物の 81 本のモデルでの時間の短縮（本物の TLC は CI に無い。手元に TLC があれば 1 回当てて PR に貼る）。

## 未解決の判断

- 手順 3 の AskUserQuestion（範囲・直す線）に回答が無かった（2026-12-07）→ 推奨の「案 1 だけ」と `既定` で進めた。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1881-tlc-cache`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1881`・起点 8fde2419・base `origin/main` = 8fde2419778f23c1197908fc330c7f6314709383
- 直す線: 既定（出所: 手順 3 の AskUserQuestion に回答が無かった——既定）
- 手順 4 の割り目: AskUserQuestion に回答が無かった（2026-12-07）→ 推奨の「続ける」
- 1 パス目の起点（関門に渡す終点）: 3903127c2c00f23d6dd1e23a1377039b793b7a36
- 関門: 1 パス目——Verifier 反証 2 件・/code-review 指摘 7 件（終点 3903127c）。採否は下の表（採る 7・採らない 2）。指摘対応の起点（2 パス目に渡す差分の起点）: 3903127c
- 2 パス目の前の割り目: AskUserQuestion に回答が無かった（2026-12-07）→ 推奨の「続ける」。2 パス目に渡した終点: a4a0c9cc
- 2 パス目——Verifier 反証 0 件（軽微な観察 2）・/code-review 指摘 7 件。採否は下の表（採る 6・採らない 3）。2 パス目の修正は狭いパス（起点 a4a0c9cc）に当てる
- 狭いパス（a4a0c9cc..2a8a7cd8）: Verifier 反証 0 件・軽微な観察 2 件（直さず PR コメントで人間に渡す）。報告 `/private/tmp/claude-503/s/422235374516/scratchpad/gate-1881-verifier-narrow-20261207T044341Z.md`
  - 観察 1: tree.md が勧める呼び方 `-cp "${TLA2TOOLS_JAR:-$HOME/…}"` は `${V:-d}` を展開できず、キャッシュを使わない側に倒れる（誤った当たりは無い）
  - 観察 2: 当たった回は `-dump` の書く先が symlink なら指し先に書く（外れた回は symlink を消す。素の TLC も指し先に書く）
- PR: #1882
- PR の CI（Linux）で `test-tlc-cache.py` が落ちた——dash の `sh` は TLC を exec せず、殺された TLC を 137 で返し、記録していた。128+信号も記録しないように直し（6714f1d2）、当て直しの Verifier は反証 0 件（報告 `/private/tmp/claude-503/s/422235374516/scratchpad/gate-1881-verifier-recheck-20261207T052839Z.md`）
- 交絡: 本物の TLC の実測は同じモデル・同じ呼び方・空のキャッシュで 1 回目と 2 回目を比べた（直した後にも取り直して同じ指紋・同じ `.dot`）

```dev-loop-gates
周の base: 8fde2419778f23c1197908fc330c7f6314709383
関門: Verifier 1 3903127c 反証=2
関門: /code-review 1 3903127c 指摘=7
関門: Verifier 2 a4a0c9cc 反証=0
関門: /code-review 2 a4a0c9cc 指摘=7
関門: 狭いパス a4a0c9cc 2a8a7cd8 反証=0
関門: 当て直し f7c23759 6714f1d2 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- 呼び方に名の出ないファイル（ラッパーのスクリプトが中で読む jar・JDK）は指紋に入らない——docstring の「守らない」に書く。
- 指紋は作業ディレクトリの直下の `.tla`・`.cfg` の全部で、モデルが読まないファイルも入る（当たりにくくなるだけで、誤った当たりにはならない）。

### 1 パス目の指摘と採否（Verifier 2 件・/code-review 7 件）

報告: `/private/tmp/claude-503/s/422235374516/scratchpad/gate-1881-verifier-1-20261207T033106Z.md`・`/private/tmp/claude-503/s/422235374516/scratchpad/gate-1881-review-1-20261207T033106Z.md`。
/code-review には委譲文をファイルで渡した（貼らずに、パスと行数 137 を渡した）。

| # | 出所 | 指摘 | 示せるか | 受入基準 | 採否と理由 |
| --- | --- | --- | --- | --- | --- |
| R1 | review | 判定を出さずに終わった回（OOM・例外・`makeMetaDir`）も記録し、以後同じ失敗を返す | 示せる（偽 TLC で再現） | 3・6 | 採る——判定の印（`No error has been found`・違反の印）のある回だけ記録する |
| R2 | review | `-cp` がディレクトリ・ワイルドカード・未展開の変数だと TLC 本体のバイトが入らず、`java` だけで「決められた」と数える | 示せる | 2・3 | 採る——その形の `-cp` は使わない（そう言う） |
| R3 | review | 記録したファイルの中身を確かめずに戻す | 示せる | 6 | 採る——記録にファイルごとの sha256 を書き、読むときに照らす |
| R4 | review | 状態グラフの回で `<名前>.dump_liveness.dot` まで記録する（#1594 の消す対象） | 示せる | 1（返すのは状態グラフ）・#1594 | 採る——記録するのは `-dump` の書く先だけにする |
| R5 | review | 「Formal Checker の走らせ直しを含む前の回の出力を返す」は事実と違う（判定役の回は `-dumpTrace` を足すので記録しない） | 示せる（formal-checker.md） | 7 | 採る——文面と docstring の表を直す |
| R6 | review | TLC の子が外から信号で殺される（負の終了コード）と記録し、CLI は 247 などで終わる | 示せる（コードを読んで） | 3 | 採る——負の終了コードは記録せず、CLI は 128+信号 |
| R7 | review | 前のモデルの回が書く `_TTrace_<時刻>.tla` が後のモデルの指紋に入り毎回外れる | 示せない——本物の TLC 2.19 で違反を出させたが `_TTrace_` は書かなかった（2026-12-07） | — | 採らない（実害を示せない。外れるだけで誤った当たりにはならない） |
| V1 | verifier | 呼び方の 2 語目以降の `/` の無いファイル（`sh tlc.sh`・`-jar tla2tools.jar`）が指紋に入らない | 示せる | 2 | 採る——作業ディレクトリに在る通常のファイルなら混ぜる |
| V2 | verifier | 作業ディレクトリの下の入れ子の `.tla` が指紋に入らない | 弱い（TLC は入れ子を探さない） | — | 採らない——docstring の「守らない」に書く |

### 2 パス目の指摘と採否（Verifier 0 件・/code-review 7 件）

報告: `/private/tmp/claude-503/s/422235374516/scratchpad/gate-1881-verifier-2-20261207T040413Z.md`（反証 0。軽微な観察 2 件）・`/private/tmp/claude-503/s/422235374516/scratchpad/gate-1881-review-2-20261207T040413Z.md`。

| # | 出所 | 指摘 | 示せるか | 受入基準 | 採否と理由 |
| --- | --- | --- | --- | --- | --- |
| Q1 | review | 走らせる前から同じ中身の `-dump` の書く先があると、files={} の記録ができ、当たっても `.dot` が戻らない | 示せる（試料で再現） | 1 | 採る——走った後に書く先があれば前と比べずに記録し、`-dump` の回で書く先の無い記録は使わない |
| Q2 | review | `env tlc`・`nice tlc`・`time tlc` は起動の語だけが指紋に入り、TLC を上げても当たる。CLASSPATH で走る素の `java tlc2.TLC` も同じ | 示せる（試料で再現） | 2・3 | 採る——2 語目以降の `/` の無い語も `PATH` で引いて混ぜ、`java` を引いたのに jar が 1 つも無ければ使わない |
| Q3 | review | 違反を出した後にメモリ切れで落ちた回（`-continue`）も判定の印があるので記録される | 示せる（偽 TLC で当てる） | 3・6 | 採る——判定の印に加えて、走りきった印 `Finished in` のある回だけを記録する（本物の TLC 2.19 は違反・行き止まり・`-continue` の回にも出すことを確かめた） |
| Q4 | review | `-dump dot,… M` のように拡張子の無い名前では TLC が `M.dot` を書き、記録を探す名前とずれる | 示せる——本物の TLC 2.19 で `-dump dot,actionlabels Gx` が `Gx.dot` を書いた（2026-12-07） | 1 | 採る——dot の書く先に `.dot` が無ければ足して扱う。dot でない `-dump` は拡張子の規則を確かめていないので使わない |
| Q5 | review | `SPEC_LOOP_TLC_CACHE`・`XDG_CACHE_HOME` が相対パスだと cwd（正本の根でありうる）に記録を作る | 示せる（再現） | 5 | 採る——相対パスの値は使わず既定に落とす |
| Q6 | review | 「判定の回は `-dumpTrace` を足すので記録されない」は TLC 2.19（`-dumpTrace` が無い）では成り立たない | 示せる（formal-checker.md） | 7 | 採る——理由を「判定役の判定の回は `tlc-cache.py` を通さず、呼び方とファイルの組も違う」に直す |
| Q7 | review | `store` の中で `target` を上書きしている（いまは害が無い） | 示せない（害が無い） | — | 採らない（既定の線） |
| W1 | verifier | `Assumption … is false` は決定的なのに印に無く記録されない | 外れるだけ | — | 採らない（誤った結果は返さない。残課題） |
| W2 | verifier | 作業ディレクトリに残る出力先（`-userFile` など）が 2 語目のファイルとして指紋に入り、外れうる | 外れるだけ | — | 採らない（誤った当たりではない。残課題） |

## 本物の TLC での実測（手元。2026-12-07）

`tla2tools.jar`（`java -cp … tlc2.TLC -workers 1 -fp 0 -continue -dump dot,actionlabels M.dot`）で、90,601 状態の小さいモデル（デッドロックで rc=11）を `tlc-cache.py` の CLI に 2 回通した:

| 回 | 時間 | 印 | 出力 | `M.dot` |
| --- | --- | --- | --- | --- |
| 1 | 6.21 秒 | `走らせて記録した（指紋 1bbbf06886a4a7a5）` | — | — |
| 2 | 0.53 秒 | `キャッシュから（指紋 1bbbf06886a4a7a5・記録 …・記録した回の検査 5.5 秒）` | 印の行を除いて 1 回目と同じ | sha が 1 回目と同じ |

81 本の実案件のモデルでの短縮は測っていない（未証明のまま）。

## 手順 8

- この周の起票: 0 件（`${V:-d}` の呼び方でキャッシュが効かない件は、利用者が「起票しない」と回答——2026-12-07。案 2・案 3 は #1881 を開いたまま残す）
- 学び: 新しい規則（2 語目のファイルを指紋に入れる）を足した直しが、前の回の出力（`-dump` の書く先）まで指紋に入れて毎回外れる不具合を作った——変異テストで当てて見つけた。キャッシュの判定は「入れたもの」と「その回が書くもの」を分けて考える
