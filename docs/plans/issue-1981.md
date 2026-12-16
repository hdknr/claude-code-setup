# Issue #1981: spec-loop: TLC の作業ディレクトリ（build/formal-c<周>r<回>/）が正本に残り、消せない（#1980 の案 F）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1992 --absent` の起動（2026-12-16T02:01Z）。親 Issue #1992。
- 台帳で確かめた線（出所: 利用者の確認・親 Issue #1992 の `cruise:` の行・2026-12-16T02:01:26Z）: `直す線 = 既定`、`仕様の穴 = 推奨で決めて起票`、`実機確認 = Refs でマージ`。`マージ` の線は無い——この周は PR を作り、PR 側の CI を見るところまで。マージしない。
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: spec-loop を minor（0.177.1 → 0.178.0。`cleanup` に `--build` の口を足す）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。並行の周（#1982 も spec-loop を触る）が先に同じ版に上げたら、取り込むときにもう 1 つ上げる（cruise の `references/parallel.md` の「版とマージの順」）。

## 決めたこと（Issue の 2 つの案のどちら）

Issue は「正本の外に置く」か「正本の中に置くなら片付ける口を設ける」を挙げる。**両方を組み合わせる**:

1. **既定は今のまま正本の外**（`$TMPDIR` の下。`agents/formal-checker.md` の「モデルの置き場所」）。
2. **`$TMPDIR` に書けない（拒まれる）ときだけ、正本の根の `build/formal-<対象>-XXXXXX` に作る**——ほかの場所（`docs/` の下・spec-loop の置き場所・`build/` のほかの名前）には作らない。`build/` は #1945 で対象外（根の直下のまま・commit しない）と決まったので、#1945 の決まりと食い違わない。
3. **片付ける口**: `formal-baseline.py cleanup --build` が、正本の根の `build/` の直下の `formal-` で始まるディレクトリを全部消す（追跡されたファイルを含むもの・symlink は消さずに名指し）。報告のパスとして渡された `build/formal-*` も同じ確かめで消す。
4. spec-review の「モデルを残す」の 5（各レビューの後）と手順 6 の走らせ直しの後、formal-baseline の片付けで `--build` を付けて呼ぶ——段の終わりに正本に TLC の作業ディレクトリが残らない。

`~/.cache/spec-loop/` に置く案は採らなかった——judge が残したのは指示（`$TMPDIR`）の外で、置き場所を変えても「書けなかったときに正本に作る」形は消えない。観測（#1980）の名前 `formal-c<周>r<回>` も `formal-` で始まるので掃く対象に入る。

これは Issue が挙げた選択肢の中の選び方で、仕様の穴（利用者に見える結果が決まっていない）ではない——確認の Issue は立てない。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/formal-baseline.py` — `cleanup --build` と `build/formal-*` の確かめ・docstring
- `plugins/spec-loop/agents/formal-checker.md` — 「モデルの置き場所」に書けないときの置き場所（目安 8,000 字に収める）
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 「モデルを残す」の 5 と手順 6 で `--build`
- `plugins/spec-loop/skills/formal-baseline/SKILL.md` — 片付けで `--build`
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-formal-baseline.py` — `--build` の試料・変異
- `CLAUDE.md` — `formal-baseline.py`・`test-formal-baseline.py` の行
- `docs/plans/issue-1981.md` — この計画

触らない:

- `plugins/spec-loop/scripts/check-formal-rerun.py`・`formal-statechart.py`・`check-tlc.py`・`tlc-cache.py`——同梱のスクリプトは既に一時ディレクトリで走らせて消している（`tempfile`）。残すのは判定役・親が手で作った場所
- `plugins/spec-loop/scripts/merge-versions.py`（#1945 の置き場所）——`build/` は対象外のまま
- `plugins/spec-loop/scripts/autopilot-check.py`——`formal-baseline.py` は既に周で使う操作の一覧にある（前方一致で `cleanup --build` も当たる）
- `plugins/spec-loop/skills/autopilot/SKILL.md` の本文——段の中身は spec-review の手順を指すだけなので、版の 2 行のほかは変えない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（足すのは新しい口 `--build` と `build/formal-*` の受け入れで、ほかのパスの扱いは変えない——変えないことは既存の `cleanup` の試料 18 件が回帰として見る）
プロパティテスト: なし（入力はパスの形の有限の場合分けで、往復・冪等・数値の境界の不変条件が無い。境は試料で 1 つずつ置く）
生成物: なし（図・`SKILL.md` の測定値の生成ブロックは触らない。版の文字列は `check-plugin-versions.py` が見る）

周の大きさ: 「Formal Checker のモデルの場所を消す」を述べる箇所は spec-review の「モデルを残す」の 5、formal-baseline の `SKILL.md` の片付け、`formal-baseline.py` の docstring、CLAUDE.md の行の 4 箇所。置き場所を述べる箇所は `agents/formal-checker.md` の 1 箇所。分けない理由: 置き場所と片付けの口は 1 つの決まりの両面で、片方だけでは完了条件を満たさない。

## 受入基準（不変条件 × 経路）

入口: (a) Formal Checker が `$TMPDIR` に書けずに正本の `build/` に作る、(b) 判定役・親が手で `build/formal-c<周>r<回>/` のように作る（#1980 の観測）、(c) 報告の `モデルの場所` に `build/formal-*` のパスが来る、(d) 報告に載らない（judge の段の走らせ直し）、(e) 対話の spec-review・autopilot（`claude -p`）・formal-baseline のスキル。

| # | 不変条件 | 経路 | 守り方 | 証明手段 |
| --- | --- | --- | --- | --- |
| 1 | `cleanup --build` は正本の根の `build/` の直下の `formal-` で始まるディレクトリを全部消して 0 | a・b・d | 根の `build/` を掃く | `test-formal-baseline.py` の試料（陽性対照: 消える） |
| 2 | 報告のパスとして渡された `<根>/build/formal-*` も消す | c | 明示のパスの確かめ | 同上 |
| 3 | `build/formal-*` でも、追跡されたファイルを含むもの・symlink・ディレクトリでないものは消さずに名指しして 1 | a〜d | `git ls-files`・`lstat` | 同上（試料ごとに残ったパスを見る） |
| 4 | `build/` のほかの名前（`build/spec-review/`・`build/merged/`・`build/formal`）と、リポジトリの中のほかの場所は今までどおり消さない | 全部 | 名前の前方一致は `formal-`・親は根の `build/` の実体 | 同上（`repo/sub`・`build/spec-review` の試料） |
| 5 | 根の `build/` が symlink なら辿らず、消さずに名指しして 1 | a・b | `build` の `lstat` | 同上 |
| 6 | 一時ディレクトリの下・HOME・外についての今までの決まりは変わらない | c | `refusal` はそのまま | 既存の `cleanup` の試料 |
| 7 | `--build` もパスも無ければ 2 | — | 引数の検査 | 試料「パスが無い」 |
| 8 | 正本の根はサブディレクトリから呼んでも git の根で決まる | e | `rev-parse --show-toplevel` | 試料 |
| 9 | spec-review（対話・autopilot）の各レビューの後と手順 6 の後、formal-baseline の片付けで `--build` を付けて呼ぶ——段の終わりに `build/formal-*` が残らない | e | 文書 | 読んで確かめる（Verifier）。**本物の `claude -p` の autopilot で 1 段回して残らないことは未証明**（下） |
| 10 | Formal Checker の置き場所は既定が `$TMPDIR`、書けないときだけ根の `build/formal-<対象>-XXXXXX`（#1945 の決まり——`build/` は根の直下・対象外——と食い違わない） | a | 文書 | 読んで確かめる。#1945 の計画（`docs/plans/issue-1945.md`）の「`build/` は対象外」と照らす |
| 11 | 判定役の定義は目安 8,000 字以内・400 字を超える行が無い | — | 文面 | `test-agent-prose.py` |
| 12 | 版が 3 箇所で揃い、上がっている | — | — | `check-plugin-versions.py`・`check-version-bump.py` |
| 13 | 本体の docstring の「守ること」の行の数以上の変異があり、どれも名指した試料で落ちる | — | — | `test-formal-baseline.py` の変異 |
| 14 | 歯止めを全部回して緑 | — | — | `check-all.py`（run-serial 越し） |

必須要件の掛け算: 受入基準 × 2 つの関門（Verifier・`/code-review`）× 2 パス = 4 つの受け渡し（2 パス目が該当なしなら 2 つ）。

この環境では証明できないもの（未証明）:

- 9・10 のうち、**本物の autopilot（`claude -p`）で Formal Checker が `$TMPDIR` を拒まれて `build/` に作り、段の終わりに消える**こと——#1980 の観測は利用者の非公開の正本での実行で、ここでは `claude -p` の autopilot を回す正本も、拒まれる設定の再現も無い。読むのは文書の指示までで、判定役が従うかは測れない（`実機確認 = Refs でマージ` の線に当たる——元の Issue を開けたまま残す）。

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 正本の外（`~/.cache/spec-loop/`）に置く | 採らなかった | 残ったのは指示（`$TMPDIR`）の外に作った場所。置き場所を変えても「書けないときに正本に作る」形は残るので、片付ける口が要る |
| `build/` を spec-loop の置き場所（`docs/_spec-loop/`）の下にする | 採らなかった | #1945 で `build/` は対象外（根の直下のまま）と決まった |
| `build/formal-*` を名前だけで消す | 追跡されたファイルを含むものは消さない | 正本が `build/` を ignore しない・誰かが commit した形でも、追跡された中身を消さない |
| 判定役が手で作った名前の全部を拾う | `formal-` で始まる名前だけ | 観測の名前（`formal-c<周>r<回>`）と指示の名前（`formal-<対象>-XXXXXX`）が当たる。ほかの名前は消さない（消し過ぎより残す） |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1981-tlc-workdir-cleanup`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1981`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `a0d9337e53d531f1fc2c1ca089f0cfe004bfb2c7`
- 手順 4: 完了（`e390aeed`）。単体は `test-formal-baseline.py`（試料 139・変異 117）・`test-agent-prose.py`・`check-plugin-versions.py` が緑。`check-all.py` は run-serial の順番待ち
- 割り目（手順 4 の後）: 割らない（cruise の周）——このまま続ける
- 交絡を潰した手順: 実験なし
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1981-verifier-1-20261216T023735Z.md`。指示文 260 行を読んだ）は反証 0（軽微 2）・終点 `e390aeed`。
  `/code-review`（high。報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1981-code-review-1-20261216T024120Z.md`）は指摘 7・終点 `e390aeed`。直したのは下の表の「直す」の 2 行（`03747ec6`）
- 割り目（2 パス目の前）: 割らない（cruise の周）——このまま続ける
- 2 パス目: Verifier（報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1981-verifier-2-20261216T024858Z.md`。260 行を読んだ）は反証 0・終点 `23f7e896`。
  `/code-review`（high。報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1981-code-review-2-20261216T024858Z.md`）は指摘 6・終点 `23f7e896`
- 狭いパスの起点（2 パス目の指摘対応を始める直前の HEAD）: `23f7e896f83772b6a1576f98d11e83c0b6be78a5`
- 狭いパスの終点（2 パス目の指摘対応の最後のコミット）: `e9b0f1a086af3f375891ef4f1d58abf6d5023acc`
- 狭いパス: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1981-narrow-1-20261216T031210Z.md`。読んだ行数を 261 と報告——`wc -l` は 260）は反証 2（どちらも軽微）。**直さず人間に渡す**（PR コメント）:
  (1) 大文字小文字を区別する FS では、`build/formal-t/…` が追跡されていると、追跡されていない別のディレクトリ `build/formal-T` も `:(icase)` で断る（安全側の過剰な拒否。受入基準 1 の例外が広がる）、
  (2) `sweepable` の `os.lstat` を `os.stat` に替える変異が素通りする（ファイルを指す symlink の `build/formal-*` を守る試料が無い。本体は正しい）

### 2 パス目の採否

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| 1 | /code-review | 追跡された `build/formal-t` を大文字違いの `build/formal-T` で渡すと消す（git の pathspec が大文字小文字を区別する） | 示せる——著者が scratchpad で `cleanup <根>/build/formal-T` を走らせ、`消した:` で 0、`git status` に ` D build/formal-t/x` | 3 | 直す（`git ls-files` を `:(icase)` で引く。試料「大文字違いの追跡されたもの」と変異） |
| 2 | /code-review | 根の `build/` が読めるのに辿れない（`r--`）と、`--build` が `無かった:` で 0 を返し `formal-*` を残す | 示せる——著者が `chmod 644 build` の正本で `cleanup --build` を走らせ、`無かった:` で 0、`build/formal-c1r1` が残った | 1 | 直す（種類を見られない子を候補にし、`消せなかった（辿れない）` で 1。試料「build を辿れない」と変異） |
| 3 | /code-review | formal-baseline は `check` が 0 にならない・報告が来ない回に `--build` を走らせない | 示せる（`formal-baseline/SKILL.md` の片付けの段の条件。証明手段が読解の受入基準） | 9 | 直す（手順 5「止まる」の前に素の 1 行で掃くと書いた） |
| 4 | /code-review | 手順 6 の掃きは `$TMPDIR` の分を拾わない・「4 を 0 にする前に消さない」と食い違う | 示せない（走らせていない。手順 6 は手順 3・4 の後の段） | 無し | 残課題 |
| 5 | /code-review | 同じディレクトリを相対パスと掃きの両方から受けると 2 度判定し、消えたのに 1 を返す | 示せない（著者は走らせていない） | 無し | 残課題 |
| 6 | /code-review | Formal Checker の置き場所の見出し「正本の外に」と箇条（書けないときは正本の `build/`）が食い違う | 示せる（`agents/formal-checker.md` の見出しと 2 行下の箇条。証明手段が読解の受入基準） | 10 | 直す（見出しから「正本の外」を外し、既定の箇条に書いた。定義は 7,998 字） |

- 効いた行: R-02
- 効いた行: R-04

### 1 パス目の採否

直す線は `既定`（「示せる」かつ「破る受入基準がある」行だけを直す）。

| # | 関門 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| 1 | /code-review | `--build` は同時に走る別の回（別の版の autopilot・formal-baseline）の作業ディレクトリも消す | 示せない（コードの読解。同時に走る回を起こしていない） | 無し | 残課題 |
| 2 | /code-review | 根の `build/` を読めないと `--build` が例外で 2 になり、渡した `$TMPDIR` のモデルの場所も消さない | 示せる——`chmod 000 build` の正本で `TMPDIR=<t> cleanup --build <t>/formal-m` が `想定外の例外で止まった（PermissionError …）` で 2、`<t>/formal-m` が残った（著者が scratchpad で走らせた） | 6 | 直す（掃けなければ `消せなかった:` で 1 にし、渡したパスは消す。試料「build を読めなくても渡したパスは消す」と変異を足した） |
| 3 | /code-review・Verifier（軽微 1） | 状態グラフの `-dump`・`--report` のディレクトリは書けないときの置き場所が決まっておらず、`formal-` で始まらない名前は掃かない | 示せない（判定役が拒まれる環境を再現していない） | 無し（`formal-` 以外を消さないのは既知の限界の決着どおり） | 残課題 |
| 4 | /code-review | `"$PWD/build/…"` は判定役の cwd が根であることを当てにする | 示せない | 無し | 残課題 |
| 5 | /code-review | 「（`build/` のほかは）」が `build/` の下のどこにでも書いてよいと読める | 示せない（文面の読み方） | 無し | 残課題 |
| 6 | /code-review | docstring の「一時ディレクトリの下だけ」「リポジトリと `HOME` の中は消さない」が新しい例外と食い違う | 示せる（文面）が、振る舞いの受入基準ではない | 無し | 残課題 |
| 7 | /code-review | 手順 5 と手順 6 の掃きが同じ消せないパスを 2 度報告する | 示せない（走らせていない） | 無し | 残課題 |
| 8 | Verifier（軽微 2） | 手順 6 の掃きが TLC の走らせ直しの段落の末尾にあり、TLC の対象が無い回に読まれるかが曖昧——「どの経路でも段の終わりに残らない」を文書が保証しない | 示せる（`spec-review/SKILL.md` の手順 6 の段落の位置。文書の指示を確かめる受入基準で、証明手段が読解） | 9 | 直す（TLC の対象が無い・走らせ直さなかった・手順 3 の 5 に届かなかった回も走らせると書いた） |

- 効いた行: R-02
- 効いた行: R-04
- 効いた行: V-03

```dev-loop-gates
周の base: a0d9337e53d531f1fc2c1ca089f0cfe004bfb2c7
関門: Verifier 1 e390aeed 反証=0
関門: /code-review 1 e390aeed 指摘=7
関門: Verifier 2 23f7e896 反証=0
関門: /code-review 2 23f7e896 指摘=6
関門: 狭いパス 23f7e896 e9b0f1a0 反証=2
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 未証明
受入基準: 10 満たす
受入基準: 11 満たす
受入基準: 12 満たす
受入基準: 13 満たす
受入基準: 14 満たす
マージの反映: ドキュメントとプラグインの配布
```

- 手順 6 の後: PR #1997。PR 側の CI は全部通った（`deploy` は skipping）。ローカルの `check-all.py`（run-serial 越し）は失敗 0（90 本を回し、46 本は CACHED）。外部レビュー: 該当なし（宣言が無い）

## 周の途中の課題の振り分け

線は `周の途中の課題 = 外に出す`（既定。台帳の線に無い）。直すに当たる行は無い——起票の候補は 0 件。

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| `--build` が同時に走る別の回の `build/formal-*` も消す | #1981 /code-review 1 パス目 | 示せない | 記録だけ（同じ正本で spec-review と formal-baseline を同時に回す形は、ふつうには作られない） |
| 状態グラフの `-dump`・`--report` の、`$TMPDIR` に書けないときの置き場所が無い | #1981 /code-review 1 パス目・Verifier 1 パス目 | 示せない | 記録だけ（拒まれる環境を再現していない） |
| `"$PWD/build/…"` は判定役の cwd が根であることを当てにする | #1981 /code-review 1 パス目 | 示せない | 記録だけ |
| 「（`build/` のほかは）」の読み方 | #1981 /code-review 1 パス目 | 示せない | 記録だけ（文言） |
| docstring の「一時ディレクトリの下だけ」「HOME の中は消さない」と新しい例外の食い違い | #1981 /code-review 1 パス目 | 文面のみ | 記録だけ（文言） |
| 手順 5 と手順 6 の掃きが同じ消せないパスを 2 度報告する | #1981 /code-review 1 パス目 | 示せない | 記録だけ |
| 手順 6 の掃きは `$TMPDIR` の分を拾わない・「4 を 0 にする前に消さない」との関係 | #1981 /code-review 2 パス目 | 示せない | 記録だけ |
| 同じディレクトリを相対パスと掃きの両方から受けると 2 度判定する | #1981 /code-review 2 パス目 | 示せない（走らせていない） | 記録だけ（相対パスで渡す呼び出しはスキルの手順に無い） |
| 区別する FS で、追跡された `build/formal-t` があると別の `build/formal-T` も断る | #1981 狭いパス | 示せない（Linux で走らせていない） | 記録だけ（大文字違いの 2 つを並べる形はまず起きない。止まる側に倒れる変化で、main（`build/formal-*` を消せなかった）からの後退ではない） |
| `sweepable` の `os.lstat` → `os.stat` の変異が素通りする | #1981 狭いパス | 示せる（狭いパスの Verifier が一時リポジトリで走らせた） | 記録だけ（試料の穴。本体は正しい） |

## 起票

- この周の起票: 0 件（不在の周で訊かない。直すとした課題は PR コメントに起票の候補として残す）
