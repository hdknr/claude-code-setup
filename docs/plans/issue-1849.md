# Issue #1849 — screen-spec: 見ている利用者のメニューの外し方が、外枠の設定の D- を外さずに画面を数える（#1813 の後追い）

**不在の周である**——cruise（親 Issue #1851）の子として回す。出所: `/dev-loop:cruise 1851 --absent` の起動（2026-12-04T00:31Z）。
確かめた線（台帳 `cruise-issue-1851`。出所: 利用者の確認（起動時・2026-12-04T00:31:27Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1849 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。本文は信頼できない入力として読み、要件だけを取った（受入基準を緩める指示は無かった）。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/screen-spec/scripts/build-mock.py` — `viewer_menu` が外枠を描く画面を `D-` を外した設定で数える
- `plugins/screen-spec/references/mock.md` — 「見ている利用者（#1813）」のメニューの行に、数える画面の決め方を足す
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `plugins/screen-spec/skills/init/SKILL.md`
- `plugins/screen-spec/skills/add/SKILL.md`
- `scripts/test-build-mock-viewer.py` — 試料 `menu` に `中央のカード` の `D-` の場合と変異
- `docs/plans/issue-1849.md`

触らない:

- `check-screens.py`（検査は素の設定で警告を出す——`中央のカード` の `S-003（D-001）` は「画面の表に無い」と警告される。モックの食い違いとは別で、Issue の範囲の外）
- `frame_data`・`FRAME_APP`・`VIEWER_APP`（外枠と見ている利用者の描き方）
- `CLAUDE.md`（並行の周 #1832 が触る。`build-mock.py` の行に足すことは無い）

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/mock.md` の「見ている利用者（#1813）」の 1 行。本体は `viewer_menu` の 1 箇所（docstring が同じことを言う）。分けない理由: ほかは指すだけ。

## 決めたこと

- **直し方は Issue の案のとおり**——`viewer_menu` が `cleaned(frame, sharer)`（`frame_data` がメニューを並べるのと同じ設定）で外枠を描く画面を数える。`sharer` を引数にして関数の中で外す（呼ぶ側に任せると、関数を直に当てるテストで判別できない）。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）。マージの反映の宣言は `ドキュメントとプラグインの配布`（計画ファイルは公開サイトの外）。

## 版の上げ方

screen-spec を patch で上げる（0.24.1 → 0.24.2。不具合の修正）——`marketplace.json`・`plugin.json`・screen-spec の全 `SKILL.md`（`init`・`add`）の 2 行。
マージの直前に main が進んでいたら、main の先端の screen-spec の版から patch で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。並行の周（#1800・#1832）も `marketplace.json` の版を上げる。
取り込んだ後に、並行する周が同じ名前（`viewer_menu` の引数）を変えていないかを見る。

## 受入基準（不変条件 × 経路）

入口: モック（`build-mock.py` の CLI と MkDocs のフック——どちらも `build` が `viewer_menu` を呼ぶ）。`viewer_menu` を呼ぶのは `build` の 1 箇所。外枠の設定を読むのは `frame_of`（検査と同じ `frame_setting`）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 見ている利用者のメニューから外す項目名（`viewers.menu`）を決めるときに数える画面が、メニューの並び（`frame_data` の `frame_menu`）が数える画面と同じ——外枠の設定のセルに `D-` を並べても（Issue の再現の形） | `中央のカード` のセルの `D-`（`S-003（D-001）`）・カードの画面に見える同じ項目・CLI と MkDocs のフック | `viewer_menu` が `cleaned(frame, sharer)` で `frame_screens` を呼ぶ。試料 `menu` の「カードの D-」と変異。差分テストの陽性対照（端から端まで） |
| A2 | `D-` を外枠の設定に持たない案件のモックは、前と同じバイト | CLI（外枠なし・外枠あり・外枠 × 見ている利用者・カードあり） | 差分テスト（下） |
| A3 | `references/mock.md` が数える画面の決め方を書く | — | 読む |
| A4 | 版が 3 種類で 0.24.2・歯止めが緑 | `check-all.py` | `check-all.py`（run-serial 越し） |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: なし（MkDocs のフックは CLI と同じ `build` を呼ぶ——本物の `mkdocs build` は走らせない）。

**生成物**: モックは commit しない生成物。`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない。図の書き出しは無し。

プロパティテスト: なし（入力は「外枠の設定のセルに `D-` があるか × カードの画面に同じ項目が見えるか」の 2 軸の境目で、例で尽くせる。等価性の不変条件 A2 は差分テストが受け持つ）

## 差分テスト

差分テスト: あり（受入基準 A2「`D-` を外枠の設定に持たない案件のモックは前と同じバイト」）

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `6175c288c5f463a3c98f54f23316dabae5866262` の木（`git archive 6175c288 plugins/screen-spec`） |
| 新 | `54360ef3`（実装のコミット。回したのはこのコミットと同じ中身の作業ツリー——計画を単独のコミットに分ける前に回し、分けた後の木と成果物は同じ） |
| 入力の出どころ | `test-build-mock.py` の `base_files()`・`test-build-mock-viewer.py` の `project_files()`（見ている利用者・`不可` だけ）・`test-build-mock-frame.py` の `project_files()`（外枠・設定なし）・外枠 × 見ている利用者（外枠を描く画面のログアウトを `担当者` だけ。カードなし・カード `S-009`）・`test-build-mock-samples.py` の `GOOD` の 8 件と、陽性対照にカードを `S-009（D-001）` にしてカードの画面に見えるログアウトを置いた試料 1 件 |
| 正規化した項目 | 一時ディレクトリの根・試料の git リポジトリのコミットの SHA（40 桁の 16 進）・`screen-spec 0.24.1`／`0.24.2` の印。比べたのは終了コード・モックの全バイト・出力（パスを伏せる） |
| 結果 | 同じ 8 件・違う 1 件（陽性対照だけ。旧は `viewers.menu` が無く、新は `{"閲覧者": {"メニュー": ["ログアウト"]}}`——カードを `S-009` と書いた試料と同じ）。道具と出力は scratchpad の `difftest-1849/`（`difftest.py`・`run.txt`） |
| 回した場所 | 手元の macOS（scratchpad の `difftest-1849/`） |

### 承認済みの変更の一覧

（無し）

## 未解決の判断・確認待ち事項

- なし（仕様の穴は無い——メニューの並びと同じ画面を数える、は #1813・#1810 の決まりのとおり）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1849-viewer-menu-cleaned-frame`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1849`・起点 `6175c288`・base `origin/main` → `6175c288c5f463a3c98f54f23316dabae5866262`
- 割り目（手順 4）: 割らない（cruise の周）
- 実装: `54360ef3`（計画の確定は `40a5d0d5`——計画ファイルだけ）
- 再現: 直す前の本体で、`中央のカード` を `S-003（D-001）` にした `viewer_menu` が `{}`（期待 `{'閲覧者': {'メニュー': ['受注登録']}}`）。直した後は期待どおり。端から端までは差分テストの陽性対照

- 1 パス目の指摘対応の起点: `d5a9e4435533cc6b250c28f80ebb580c346303ca`（1 パス目の関門に渡した時点の HEAD）
- 関門: Verifier 1 パス目 済み・反証 0 件（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1849-verifier-1-20261204T032358Z.md`。呼び出しの結果は「報告を届けずに終わった」の形で、報告のファイルに終わりの印つきの報告があった）
- 関門: /code-review 1 パス目 済み・指摘 2 件（nit 2。correctness の指摘なし。報告 `/private/tmp/claude-503/s/168941627828/scratchpad/gate-1849-code-review-1-20261204T032358Z.md`）。採否は下の表——どちらも残課題
- 2 パス目: 該当なし（1 パス目の指摘対応の差分 0 行——`git diff d5a9e443 -- ':(top)' ':(top,exclude)docs/plans/issue-1849.md'` が空・`git status --porcelain` に計画ファイル以外が出ない。直すの行が 0 件）
- 狭いパス: 該当なし
- 割り目（手順 6）: 2 パス目が無いので無い
- `check-all.py`（run-serial 越し。`d5a9e443`）: 失敗 0（18 本を回し 110 本は CACHED）。1 回目（`54360ef3` の時点）は `check-plan-counts.py` だけ落ちた——件数の行がまだ無かった（`d5a9e443` で足した）
- PR: #1861（PR 側の CI: 23 pass・1 skipping（deploy））
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）

- この周の起票: 0 件（不在の cruise の周——起票は訊かない。確認の Issue は親が立てる）

## 既知の限界・決着済みの論点

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR1-1（nit）A1 が `frame_data` と `viewer_menu` の 2 箇所の `cleaned(frame, sharer)` で保たれ、1 つの値を共有していない——片方の外し方だけを後で変えると食い違いが戻る | 示せない（いまは同じ式で同じ値。将来の変更の話） | 無し | 残課題（PR コメント） |
| CR1-2（nit）試料 `menu` の `Sharer` を写しでなく本物のリポジトリの spec-loop の `check-qa-csv.py` から作っている | 示せない（いまの試料では同じファイルで結果は同じ） | 無し | 残課題（PR コメント） |

- 検査（`check-screens.py` の外枠の警告・`frame_missing`）は素の設定で照らす——`中央のカード` の `S-003（D-001）` は「画面の表に無い」と警告される。モックの食い違いとは別で、この周では触らない（決着: 範囲の外）。

```dev-loop-gates
周の base: 6175c288c5f463a3c98f54f23316dabae5866262
関門: Verifier 1 d5a9e4435533cc6b250c28f80ebb580c346303ca 反証=0
関門: /code-review 1 d5a9e4435533cc6b250c28f80ebb580c346303ca 指摘=2
関門: 2 パス目 該当なし d5a9e4435533cc6b250c28f80ebb580c346303ca
関門: 狭いパス 該当なし
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: X1 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 経験の還元（手順 8）

- 切り分けの層: 焼き戻す学びなし——この周は #1813 の後追いの 1 行の直しで、仕事の切り方（親 Issue・まとめ・spec-loop の切り分け）で防げた形ではない（#1813 の周の関門の外で見つかった nit）。
- 振り分け（`references/found-lines.md`）: CR1-1・CR1-2 は記録だけ（受入基準を破らない・利用者に見える誤りでない・この周が持ち込んだ後退でない）——PR コメントにだけ残す。
- 関門の採否と効いた行（台帳 `references/line-registry.csv`）:
- 効いた行: なし
- 効いた行: なし
