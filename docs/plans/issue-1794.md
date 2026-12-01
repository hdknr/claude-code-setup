# Issue #1794: spec-loop: 抜ける条件に、図の書き出しの鮮度・反映先の実在・文書どうしの定義の広げを入れる

親 #1633 の「決めたいこと」の 1 の推奨案。機械で決まる部分（図の書き出しの鮮度・`反映先` のパスの実在）を条件 1（`check-spec-exit.py`）に、読まないと決まらない部分（`spec/` の外の成果物と仕様の定義の食い違い）を条件 2 の「文書どうしの定義」（`references/spec-exit.md`）に入れる。
#1794 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。

## 周の形

- cruise #1633 の子の周。**不在の周（`/dev-loop:cruise 1633 --absent` の起動・2026-12-01T08:27Z）**。マージは親。
- 確かめた線（出所: 利用者の確認（起動時・親 Issue #1633 の `cruise:` の行・指紋 847d284895b6・2026-12-01T08:26:13Z、配布を見せて確かめた））:
  マージ = 関門を通ればマージ／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／直す線 = 既定／周の途中の課題 = 外に出す／仕様の穴・実機確認: 線なし（`.claude/dev-loop.md` の不在の線も無い → 既定＝止まる）。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor で上げる**（0.148.0 → 0.149.0。条件 1 に判定を足す壊れる変更——0.x なので minor。移行の手順は `references/spec-exit.md` の「0.149.0 より前から使っている正本の移行」）。マージ直前に親が取り込みと上げ直しを頼んだら、main の先端の版から minor で 1 つ上げる（cruise の `parallel.md` の「版とマージの順」）。
- 並行の周: #1795（MkDocs の雛形。`templates/mkdocs/` 周辺）。この周は `templates/mkdocs/` を触らない——重なるのは spec-loop の版の行（`plugin.json`・`marketplace.json`・各 `SKILL.md` の版の 2 行）だけ。
- #1793 の子の記録（PR #1803 の V1 所見）: `red-team.md` が指す `spec-exit.md` の「文書どうしの定義」を広げるのはこの周。`red-team.md` と spec-review の渡し文は #1793 で広げ済みなので、この周は原本（`spec-exit.md`）だけを広げる。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/check-spec-exit.py` — 条件 1 に `反映先` のパスの実在と図の書き出しの鮮度を足す（`REF_ROOTS`・`REF_PATH`・`diagram_gate`・`missing_targets`・`check(targets=, diagrams=)`）・docstring
- `plugins/spec-loop/scripts/render-diagrams.py` — `--check` の判定を関数（`stale`・`clashing`）に切り出し、`check-spec-exit.py` が読み込めるようにする（振る舞いは変えない）
- `plugins/spec-loop/scripts/scaffold.py` — 関門の `spec_exit.check(...)` に `targets=False, diagrams=False` を渡す（scaffold の振る舞いを変えない）
- `plugins/spec-loop/references/spec-exit.md` — 条件 1・2 の表・「条件 1 を確かめる」・「反映先の実在」「図の書き出しの鮮度」と移行・仕様チェックリストの「文書どうしの定義」の行・「文書どうしの定義」の節
- `scripts/test-check-spec-exit.py` — 試料・変異・定数の突き合わせ
- `scripts/test-screen-gate.py` — 範囲を広げた（check-all の 1 回目で落ちた。手を動かす前に足した）: 画面の表の無い正本の試料の Q&A が画面の表を指していた（反映先の実在で止まる）・ワイヤーフレームの drawio は `--docs` なしで図の鮮度を判定していない（2）。受入基準は A6 のまま（今までの判定を変えない——画面の関門の試料の意図は保つ）
- `scripts/test-scaffold.py` — 範囲を広げた（同上）: scaffold の関門の呼び出しの形（`targets=False, diagrams=False` を足した）を見る文字列と変異。受入基準は A6 のまま
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1794.md` — この計画

触らない:

- spec-review の手順（追従・モックの作り直し・判定役への渡し方）と `agents/red-team.md`——#1793 で入れた。この周は原本を広げるだけ
- MkDocs の雛形（`templates/mkdocs/`）——#1795
- モック（commit しない生成物）——条件に入れない（Issue の「やること」3）
- scaffold の関門に新しい判定を当てること——一時ディレクトリの全体と正本の `docs` を渡さない形で、入力の指紋（#1707）が抜けた後の変更を止める。docstring の表と `spec-exit.md` に「当てない」と書く
- 公開ページ（`docs/plugins/`）——抜ける条件の列挙を持たない

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

プラグインの配布（main へのマージでカタログの版が進む）。公開サイトは変わらない（`docs/` の公開ページを触らない。計画ファイルは公開されるが中身はこの周の記録）。

## 周の大きさ

同じことを述べている箇所:

- 条件 1 の新しい判定: 本体の docstring（原本は `spec-exit.md` と言う）・`spec-exit.md` の条件の表・「条件 1 を確かめる」の節・「反映先の実在」「図の書き出しの鮮度」——4 箇所。**分けない理由**: 条件の表は 1 行の要約、節が原本、docstring はスクリプトの守る／守らないで、既存の #1707・#1297 と同じ形。`REF_ROOTS` の写しはテストが突き合わせる。
- 図の鮮度の判定: `render-diagrams.py` の 1 箇所（読み込む——写さない）。
- 「文書どうしの定義」の広げ: 仕様チェックリストの行・節・条件 2 の行——3 箇所（行は節を指す）。`red-team.md` と spec-review の渡し文は #1793 が書いた（2 箇所。原本を指す）。

## verify の受入基準（不変条件 × 経路）

不変条件:

- **I1**: 条件 1 は、`docs` の下に書き出しが今のソースのものでない図（drawio・BPMN）があれば 1 になり、どの図かを名指す。書き出し直せば 0 に戻る。判定は `render-diagrams.py --check` と同じで、描画系を起動しない。
- **I2**: 条件 1 は、反映した状態（`反映済み`・`暫定反映`）の行の `反映先` が指すパスが重ね合わせた全体に無ければ 1 になり、行の番号と指し先を名指す。共有の表と内部の表の両方。
- **I3**: 判定できない形（`--docs` が無いのに図がある・同じ `.svg` になる組）を 0 にしない（2）。
- **I4**: `spec-exit.md` の条件 2 の表・仕様チェックリストの行・「文書どうしの定義」の節に、画面の表・システム設計書の表・構成図の文字が広げた対象として書いてあり、重さの数え方は今の条件 2 と同じ。
- **I5**: 本体の定数（`REF_ROOTS`）と `references/` が一致し、テストがそれを見る。
- **I6**: 今までの判定（Q&A の状態・未決定の印・番号の重複・呼ぶ側の分岐・画面だけの反映先・画面の関門）と `render-diagrams.py` の振る舞いを変えない。scaffold の関門は今までどおり。

経路（条件 1 を当てる入口と、判定が読む材料から数えた）:

| 経路 | 不変条件 | どう守るか |
| --- | --- | --- |
| E1: CLI `check-spec-exit.py <qa> <spec> --docs docs`（spec-review の手順 6・scaffold のスキルの手順） | I1・I2・I3 | `diagram_gate`・`missing_targets` |
| E2: CLI で `--docs` を渡さない | I2・I3 | 重ねた全体に図のソースがあれば 2 |
| E3: CLI `--upto` つき | I1 | 図は `docs` の下を全部見る（`render-diagrams.py --check` と同じ範囲） |
| E4: `scaffold.py` の関門（`spec_exit.check(...)`） | I6 | `targets=False, diagrams=False` |
| E5: `render-diagrams.py --check` と書き出し | I6 | 関数に切り出しただけ（`test-render-diagrams.py`） |
| E6: 共有の表・内部の表の行 | I2 | 同じループで両方に当てる |
| E7: 版を重ねた全体（`merge-versions.py`）と版ごとの `docs/v<n>/` | I1・I2 | 反映先は重ねた全体、図は `docs` の下 |
| E8: 判定役（Red Team）が `spec-exit.md` を読む | I4 | 節の文 |

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | ソースを直して書き出していない drawio がある正本で `check-spec-exit.py` が 1 になり図を名指し、書き出し直すと 0（陽性対照） | `test-check-spec-exit.py` の図の試料（偽の draw.io で `render-diagrams.py` を走らせて書き出し直す）と変異 |
| A2 | `反映先` が実在しないファイルを指す反映した行で 1、行の番号と指し先を名指す | 同じテストの試料と変異 |
| A3 | `spec-exit.md` の条件 2 の表と「文書どうしの定義」の節に広げた対象が書いてあり、本体の定数と `references/` の一致を見るテストが通る | 同じテストの突き合わせ（陽性対照つき）・関門が読む |
| A4 | `test-check-spec-exit.py` に上の試料と変異を足す | テストの出力（試料 316 件・変異 260 件。この周で足した試料と変異の推移は関門の進捗に書く） |
| A5 | spec-loop の版を上げ、`check-all.py` が通る | `check-plugin-versions.py`・`check-all.py`（run-serial 越し） |
| A6 | 今までの判定と `render-diagrams.py`・scaffold の振る舞いを変えない（I6） | `test-check-spec-exit.py`・`test-render-diagrams.py`・`test-scaffold*.py`・`test-screen-gate.py`（check-all） |
| A7 | 足した文とコードが述べる事実が正しい（指した節・スクリプトの関数・置き場所が実物と合う） | 関門が実物で確かめる |
| A8 | 掛け算: 受入基準を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（2 パス目が「該当なし」なら 1 パス目だけ）に渡す | 計画の関門の進捗 |

- 未証明: なし（判定はスクリプトで、試料で確かめられる。判定役の振る舞い（I4 の読み方）は受入基準に入れていない——受入基準は節に書いてあることまで）。
- 生成物: **なし**——図（drawio）・`SKILL.md` の測定値（dev-loop の §8.2）は触らない。版の 3 種類の一致は `check-plugin-versions.py` が見る。
- プロパティテスト: なし（`反映先` のパスの読み方は形が少なく、境界（区切り・`/` の終わり・`..`・版の場所）を例で全部並べた。往復・冪等性の性質を持つ実装を足さない）
- 差分テスト: なし（`render-diagrams.py` の切り出しは振る舞いを変えないが、既存の `test-render-diagrams.py` の試料と変異（`--check` の判定の行をそのまま壊す）が旧い実装と同じ結果を見ている——旧い実装を正解にした差分テストは要らないと判断した）

## 未解決の判断・確認待ち

- なし（下の「既知の限界・決着済みの論点」に決めたものを書いた）

## 起票

- この周の起票: 0 件（周の途中の課題 = 外に出す。直すに振り分けた行は無く、記録だけの行は PR コメントに書いた）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1794-spec-exit-freshness`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1794`・起点 `ef5db35f`・base `origin/main`（`refs/remotes/origin/HEAD`）= `ef5db35f1f900e4db3c626b8328b4287491f83eb`
- 割り目（手順 4・手順 6）: 割らない（cruise の周）
- 交絡: 実験なし（テストの試料だけ）
- 実装: `95a64963`（本体・原本・テスト・版）・`b14b5b19`（check-all の 1 回目で落ちた 3 つを直す——`check-skill-pointers.py`（`spec-exit.md` の例の相対パス）・`test-screen-gate.py`（画面の表の無い正本の Q&A が画面の表を指していた・ワイヤーフレームの drawio は `--docs` なしで 2）・`test-scaffold.py`（scaffold の呼び出しの形）。`test-formal-statechart.py` の SIGINT の 30 秒も落ちた——下の「不安定なテスト」）
- 1 パス目の指摘対応の起点: `b14b5b19bebd583e7766cb389540b4d48ed58522`（1 パス目の関門に渡した時点の HEAD）
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1794-verifier-1-20261201T115104Z.md`）と `/code-review`（high。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1794-code-review-1-20261201T115104Z.md`）を起こした
- 1 パス目の結果: Verifier 反証 0 件（読んだ指示ファイル 197 行——`wc -l` と一致。所見 1 件は決着済みの区切りの範囲。`test-scaffold*`・`test-screen-gate`・check-all は親の check-all と重なって走らせていない）、`/code-review`（high）指摘 5 件（CR1-1〜CR1-5）。どちらも報告のファイルに終わりの印つきで在った
- 差し戻し（1 パス目）: あり——CR1-1・CR1-3・CR1-4・CR1-5 を直した（`cf8bee80`）。残課題は CR1-2。指摘対応の差分は 0 行でないので 2 パス目を回す
- 2 つ目の割り目: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2 パス目）と `/code-review` 2 パス目の両方
- check-all（run-serial 越し）: `cf8bee80` の後に回して失敗は `test-formal-statechart.py` だけ（下の不安定なテスト。単独で緑）
- 2 パス目: Verifier（sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1794-verifier-2-20261201T121857Z.md`）と `/code-review`（high。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1794-code-review-2-20261201T121857Z.md`）を `ec6cdc17d9ca559ff869ba7520565129399c0529` に起こした
- 2 パス目の結果: Verifier 反証 1 件（R1。読んだ指示ファイル 218 行——`wc -l` と一致。`test-scaffold`（723・572）・`test-screen-gate`（41・19）・`test-render-diagrams`（60・53）も緑）、`/code-review`（high）指摘 5 件（CR2-1〜CR2-5）。どちらも報告のファイルに終わりの印つきで在った
- 2 パス目の指摘対応（狭いパス）の起点: `730cd1e6e1995710c20bd9efecd1e0c0c6108752`（指摘対応に入る前に、採否の表を書いてコミットした時点の HEAD）
- 2 パス目の指摘対応の終点: `0d5a8842d0b0e295618dfd0a66b293f2e25c5af7`（コミットの直後に書いた）。CR2-1〜CR2-5・R1 を直した。残課題は無し
- 狭いパス: Verifier（sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1794-narrow-1-20261201T123222Z.md`）を範囲 `730cd1e6` → `0d5a8842` に起こした
- 狭いパスの結果: 反証 2 件（N1・N2。読んだ指示ファイル 229 行——`wc -l` と一致。後退を示す指摘なし）。自作の変異は時間で当てられず、probe 34 本で判別した
- まず周が直す（線 `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。absent-lines.md の「満たしていない受入基準は、推奨を決める前にまず周が直す」）: N1・N2 を直し、1 回だけ当て直す。起点 `b19787f274cc6ec4e882200ec8fbfeced005eb0e`（直す前に振り分けを書いてコミットした時点）
- 陽性対照（N1・N2）: `python3 -I /private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/pc1794.py`（worktree を cwd に。REF_PATH が根の大文字小文字違いと 2 段以上の前置きを読むか）——起点で NG（終了コード 1。6 件とも `[]`）、終点で OK（0）
- 終点 `8309bca22aa4332bf9500bac929fbb9113a08289`（コミットの直後に書いた）。テストは OK（試料 316 件・変異 260 件）
- 当て直し: Verifier（sonnet。報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/92f32129-5f93-4f09-88c6-166dc30236d7/scratchpad/gate-1794-redo-1-20261201T124844Z.md`）を範囲 `b19787f2` → `8309bca2` に起こした
- 当て直しの結果: 反証 0 件・後退 0 件（読んだ指示ファイル 233 行と報告——`wc -l` は 232。前の 2 体も Read の表示が 1 行多かった。陽性対照を起点 NG・終点 OK で走らせ直し、独立の変異 6 件はどれも赤）。N1・N2 は消えた（満たしたものとして扱う）。所見 1 件（途中に根の名前が出る外部のパスは根から読まれ、無ければ止まる——止める側で I2 を破らない）
- check-all（run-serial 越し）: `8309bca2` の後に回して失敗は `test-formal-statechart.py` だけ（下の不安定なテスト）
- 不安定なテスト: `test-formal-statechart.py`——check-all の中で 2 回とも「信号: SIGINT: 信号の後 30 秒で終わらない」で落ち、単独で run-serial 越しに回すと緑（試料 45 件・変異 53 件）。この周はこのテストも本体（`formal-statechart.py`）も触らない。負荷の下の時間の閾値と見て、直さず PR コメントの残課題に書く

### 関門の記録

```dev-loop-gates
周の base: ef5db35f1f900e4db3c626b8328b4287491f83eb
関門: Verifier 1 b14b5b19bebd583e7766cb389540b4d48ed58522 反証=0
関門: /code-review 1 b14b5b19bebd583e7766cb389540b4d48ed58522 指摘=5
関門: Verifier 2 ec6cdc17d9ca559ff869ba7520565129399c0529 反証=1
関門: /code-review 2 ec6cdc17d9ca559ff869ba7520565129399c0529 指摘=5
関門: 狭いパス 730cd1e6e1995710c20bd9efecd1e0c0c6108752 0d5a8842d0b0e295618dfd0a66b293f2e25c5af7 反証=2
関門: 当て直し b19787f274cc6ec4e882200ec8fbfeced005eb0e 8309bca22aa4332bf9500bac929fbb9113a08289 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 図の鮮度を `--upto` で前の版の時点に絞るか | 絞らない（`docs` の下を全部見る） | Issue の「`render-diagrams.py --check` と同じ判定」。`--check` は `docs` の下を全部見る |
| `--docs` を渡さない CLI で図があるとき | 2（判定していない） | 画面の関門（#1097）と同じ形。見ていないものを 0 にしない |
| scaffold の関門に新しい 2 つを当てるか | 当てない（`targets=False, diagrams=False`） | scaffold は重ね合わせた全体を一時ディレクトリに作り `docs` を渡さない。抜けた後の要求・共有の表の変更は入力の指紋（#1707）で止まる。Issue は条件 1 のスクリプトと `spec-exit.md` を範囲にしている |
| `反映先` のパスの区切り | 空白・句読点（`、`・`。`・`・` など）・括弧・引用符・`#` の手前まで。続けた文・グロブは無いと名指す（止める側） | `反映先` は自由文で区切りの決まりが無い。止める側に倒し、`spec-exit.md` に「区切る」と書いた |
| 読むパスの根 | `shared`・`requirements`・`spec`（`merge-versions.py` の `AREAS` を読む）。前置きの `./`・`v<n>/`・`docs/v<n>/`・`docs/` は外す。`feasibility/`・`proposal/` は読まない（1 パス目の CR1-1 で直した） | 重ね合わせた全体に入るのは `AREAS` だけ（`versions.md` の「重ねるもの」）。最初に `feasibility`・`proposal` も入れたのは、`tree.md` の版の直下のディレクトリを数えた誤り |
| 凍結した版の古い書き出しが名指されたとき | 止まって利用者に確かめる（移行の節） | `--docs` は版を全部見るので、作業中の版に置き直しても消えない。凍結した版を直すと `check-frozen.py` が止める。`render-diagrams.py --check` も同じ範囲で、利用者の CI が回していれば起きない |
| `red-team.md` と spec-review の渡し文を直すか（判定役の材料） | 直さない | #1793 が広げた材料を渡し、`red-team.md` は「見る範囲は `spec-exit.md` の『文書どうしの定義』を正とする」と指す。この周で原本を広げて揃う |

### 採否の表（1 パス目）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR1-1 | `REF_ROOTS` に `feasibility`・`proposal` を入れたが、重ね合わせた全体には `merge-versions.py` の `AREAS`（shared・requirements・spec）しか入らないので、見積り・提案書を指す反映した行が在っても必ず止まる。決着済みの論点「読むパスの根」の理由も誤り | 示せる——`versions.md` 112 行（`feasibility/`・`proposal/` は重ねない・出力にも入らない）と `merge-versions.py` 109 行の `AREAS`。/code-review が試料で exit=1 を実測 | I2・A7 | 直す（`REF_ROOTS` を `merge-versions.py` の `AREAS` から読む。`feasibility/`・`proposal/` で始まるパスは読まない） |
| CR1-2 | autopilot は「抜けていない」とき Q&A の行でしか止まりを決めず、図の鮮度・反映先で条件 1 が止まっても周を回し続ける | 示せない（autopilot を走らせていない。文言からの帰結。未決定の印・番号の重複など Q&A に依らない条件 1 の止まり方はこの周の前からある形） | 無し | 残課題 |
| CR1-3 | spec-review の手順 6・`spec-exit.md` の「条件 1 を確かめる」・本体の docstring が「`--docs` は画面の関門のため・画面の表が無ければ出力は変わらない」と言い、図の鮮度を入れたことと食い違う | 示せる——画面の表の無い正本で古い図があると `--docs` ありで 1・なしで 2（この周の図の試料「--docs が無くて重ねた全体に図がある」と「ソースを直して書き出していない図」） | A7 | 直す |
| CR1-4 | 版の場所を書き違えた反映先（`docs/spec/missing.md`・`./docs/v1/spec/gone.md`・`v1/spec/nope.md`）が読まれず黙って 0 | 示せる——/code-review が exit=0 を実測 | I2 | 直す（`./` の前置き・`v<n>/`・`<名前>/v<n>/`・`<名前>/<根>/`（`feasibility`・`proposal` を除く）を前置きとして読む） |
| CR1-5 | 在るかを `exists()` で見るので、大文字小文字を区別しない macOS と Linux で結果が割れる（`spec/Order.md`） | 示せる——macOS で `spec/order.md` だけ在る重ねた全体に `spec/Order.md` が通る | I2 | 直す（`merge-versions.py` の `exact` で綴りどおりに確かめる） |
| V1 所見 | `spec/a.md→spec/b.md`・末尾の `?`・`!` はパスの一部と読み、無いと名指す | —（止める側） | 無し | 決着済み（区切りの論点） |

### 採否の表（2 パス目）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR2-1 | 前置きの 2 つ目が根の名前も外すので、`spec/shared/errors.md` を `shared/errors.md` と読み（在っても赤）、`requirements/spec/order.md` を `spec/order.md` と読む（無くても緑） | 示せる——/code-review が試料で exit=1・exit=0 を実測 | I2 | 直す |
| CR2-2・V2 R1 | 原本と docstring が「`screen-spec/`・`../` の相対パス・`feasibility/`・`proposal/` の下は読まない」と言うが、`screen-spec/spec/x.md`・`../v2/spec/x.md`・`feasibility/v1/spec/x.md`・`Feasibility/spec/x.md` を読む | 示せる——両方の関門が probe で実測 | A7 | 直す（`..`・`.` で始まる名前を前置きに読まない・`feasibility`・`proposal` は大文字小文字を問わず前置きにしない。1 段の名前の後ろの根を読むことは文に書く） |
| CR2-3 | 反映先とファイルの名前の Unicode の正規化（NFC・NFD）が違うと、見た目が同じなのに無いと名指す | 示せる——/code-review が試料で exit=1 を実測 | I2 | 直す（名前を NFC にそろえて比べる） |
| CR2-4 | scaffold のスキルの手順 1 の止まったときの案内が、新しい 2 つの止まり方を知らない | 示せる——`skills/scaffold/SKILL.md` 84 行の文言 | A7 | 直す |
| CR2-5 | 後の版で消したファイルを凍結した版の行が指すとき、「反映先の実在」の直し方（パスを直す）どおりにすると凍結した版を直して `check-frozen.py` が止める | 示せる——`spec-exit.md` の「反映先の実在」の文言と移行の節 | A7 | 直す（前の版の行は作業中の版に同じ `No` の行を置いて直すと書く） |

### 狭いパスの指摘の振り分け（found-lines の「振り分け」）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け | 理由（後退を示すか） |
| --- | --- | --- | --- | --- |
| N1: 根の名前の大文字小文字違い（`Spec/gone.md`・`SPEC/order.md`）は読まれず黙って 0 | #1794 狭いパス | 示せる（probe で `[]`） | 直す（この周の受入基準 I2 を破る——線 `マージ前の判断 = 推奨で決めて起票（後退・未達を含む）` の「まず周が直す」） | 後退ではない（1 パス目の前から同じ） |
| N2: 2 段以上の前置き（`docs/docs/spec/x.md`・`docs/v2/v3/spec/x.md`・`docs/V2/spec/g.md`）は読まれず黙って 0 | #1794 狭いパス | 示せる（probe で `[]`） | 直す（I2。同上） | 後退ではない（前の正規表現も 1 段まで） |

### 周の途中の課題の振り分け（手順 8。found-lines の「振り分け」）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| CR1-2: autopilot が Q&A に依らない条件 1 の止まり（図の鮮度・反映先・未決定の印・番号の重複）で止まらず周を回す | /code-review 1 パス目 | 示せない（autopilot を走らせていない。この周の前からの形） | 記録だけ |
| 当て直しの所見: 途中に根の名前が出る外部のパス（`src/app/requirements/x.txt`）は根から読まれ、無ければ止まる | 当て直し | 示せる（probe）が止める側 | 記録だけ |
| `test-formal-statechart.py` の SIGINT の 30 秒が check-all の負荷の下で落ちる | check-all | 示せる（4 回落ち、単独で緑） | 記録だけ（この周は触らない。不安定なテスト） |

## 判定

- 受入基準: A1〜A8 満たす（2 パス・狭いパス・当て直しの後）。
- マージ前の判断: 狭いパスの N1・N2 は「まず周が直す」で消えたので推奨に回すものは無い。BLOCKED・未証明・後退は無い。推奨は「マージする」。

## 手順 8

- 焼き戻す学び: なし（切り分けの層も見た——指摘の多くは `反映先` という自由文からパスを読む規則の境界で、周の切り方ではなく自由文を機械で読む形の帰結。戻す先なし）
- 効いた行: R-02（/code-review の CR1-1・CR1-3・CR2-2・CR2-4・CR2-5——記述の事実確認）
- 効いた行: R-04（/code-review の CR1-4・CR1-5・CR2-1・CR2-3——当てて確かめた）
- 効いた行: なし（/code-review の CR1-2——差分に現れていない経路）
- 効いた行: V-03（Verifier 2 パス目の R1——記述の事実確認）
- 効いた行: V-05（狭いパスの N1・N2——当てて確かめた）
