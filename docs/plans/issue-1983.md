# Issue #1983 — 抜ける前にケースの出力の形を見る（spec-loop）

不在の周である。出所: `/dev-loop:cruise 1992 --absent` の起動（2026-12-16T02:01Z）。親 Issue #1992 の子として回す。
台帳で確かめた線（出所: 利用者の確認・親 Issue #1992 の `cruise:` の行・2026-12-16T02:01:26Z）: `直す線 = 既定`、`仕様の穴 = 推奨で決めて起票`、`実機確認 = Refs でマージ`。
`マージ` の線は無い——この周はマージしない（PR を作り、PR 側の CI を見るところまで）。

- 直す線: 既定（出所: cruise の確かめた線）
- 依存の追加・更新: なし
- プロパティテスト: なし（スクリプトの振る舞いを足さない。文書・判定役の定義・スキルの手順の周で、入力の空間の広い不変条件が無い）
- 差分テスト: なし（スクリプトの振る舞いを変えない。節の移しの「中身を変えない」は受入基準 3 で、移す前と後の本文の比較で確かめる）
- 生成物: なし（図の書き出し・`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` だけを測り、この周は触らない。公開サイトは main への push で作り直されるだけで、リポジトリに生成物を置かない）
- 仕様の振る舞い: このリポジトリは spec-loop の正本ではない（`check-spec-writeback.py` は正本が無ければ 0）。形式検査のモデルも無い。

## 変更範囲

触る:

- `plugins/spec-loop/references/spec-exit.md` — 「仕様チェックリスト」を移し、条件 3 に出力の形を足し、scaffold から戻した穴の経路と読んだ範囲の扱いを足す
- `plugins/spec-loop/references/spec-checklist.md` — 新規。移した「仕様チェックリスト」と「ケースの出力の形」
- `plugins/spec-loop/references/*.md` — 移した節への指し先の書き換え（`spec-ir.md`・`tree.md`・`handoff-issue.md`・`spec-scope.md` ほか、指しているもの）
- `plugins/spec-loop/agents/*.md` — Red Team の見るもの・読むもの・読んだ範囲の報告、書き起こしの監査役（新規 `ir-auditor.md`）、ほかの判定役の読んだ範囲の報告
- `plugins/spec-loop/skills/spec-review/SKILL.md` — ケースの一覧を Red Team に渡す・読み残しの扱い・scaffold から戻した穴の経路
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 書き起こしの監査の段・戻した穴の経路を指す
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/scripts/*.py` — 移した節の指し先（docstring・コメント・出力の文字列）と、点検の一覧に要るもの
- `plugins/spec-loop/README.md` — 参照と判定役の一覧
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-*.py` — 移した節を読むテストの読み先
- `docs/plugins/spec-loop.md` — 指し先があれば
- `CLAUDE.md` — spec-loop の `agents/` の行
- `docs/plans/issue-1983.md` — この計画

触らない:

- dev-loop・screen-spec・platform-spec・design-system のプラグイン
- `check-review-record.py`・`scaffold.py` の判定（scaffold から戻した穴の経路は、今の記録の表の実行の行のまま書ける形にする）
- 「形式検査の対象」など、仕様チェックリストのほかの節の置き場所（#1960 が後で `spec-exit.md`・`spec-scope.md` を触る）

## 乗るデプロイ経路

main へのマージでプラグインの配布と GitHub Pages の再ビルド（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。この周はマージしない。

## 決めたこと（Issue の提案の受け方）

Issue の提案 4 つを全部この周で受ける。欠陥 3（見落としが長く溜まる）には対応する提案が無い——提案 1（ケースの形を確かめる手段）と提案 3（担当の参照を全部読ませ、読み残しを判定できなかったにする）が原因を減らす。見落としの記録そのものは既に `judge-runs.py` の見落としの表（#1890）がある。

## 受入基準

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| 1 | 抜ける前に、仕様のテストケースごとに、Red テストで比べる期待の項目の値が全部仕様から決まるかを判定役が確かめる（Issue の欠陥 1・提案 1） | (a) 条件 3 の文面が「入力と期待結果がある」だけで、期待の項目の値を求めない／(b) Red Team の定義の見るものに無い／(c) spec-review が Red Team にケースの一覧を渡さず、判定役が拾い漏らす／(d) どちらにもできない（neither）ケースが抜ける前に見えない | `spec-exit.md` の条件 3 と `spec-checklist.md` の「ケースの出力の形」・Red Team の見るもの・spec-review の手順 3 が `scaffold-estimate.py list` の一覧を渡し、ケースごとの分け方と決まらない項目を返させる |
| 2 | scaffold の書き起こしで、仕様が決めていない値を埋めたまま生成に進まない（欠陥 4・提案 2） | (a) scaffold の手順に監査が無い／(b) 監査役が書き込める・書き手と同じティア／(c) 監査役の報告をそのまま正とする／(d) 監査で `仕様に無い` が出ても埋めて進む | scaffold の手順に「書き起こしの監査」の段・新しい判定役 `ir-auditor`（書き込みツールなし・`model` なし）・根拠を書き手が開いて確かめる・仕様に無い値は spec-review に戻す |
| 3 | 判定役が担当の参照を全部読める大きさに分け、読んだ範囲を報告させる。移した節の中身は変えない（欠陥 2・提案 3） | (a) `spec-exit.md` に節が残り二重になる／(b) 指し先（文書・スクリプトの docstring と出力・テスト）の書き換え漏れ／(c) 移す途中で本文が変わる／(d) 判定役が読み残しても判定を使う | 「仕様チェックリスト」を `spec-checklist.md` に移し、`spec-exit.md` には指し先だけ・`check-skill-pointers.py` と各テストが通る・移す前と後の本文を比べる・判定役の報告に読んだ範囲・読み残しの判定役の条件は `判定できなかった` |
| 4 | scaffold から戻した穴は、回を丸ごと回さずに、その穴の直しに絞ったレビューで受けられる。絞っても抜ける条件は緩まない（欠陥 5・提案 4） | (a) 経路が無く丸ごと 1 回になる／(b) 穴の外まで直したのに絞った経路で抜ける／(c) 絞った経路で判定役が欠けても抜ける／(d) 記録の表・指紋が残らず scaffold が通らない | `spec-exit.md` の「scaffold から戻した穴」・spec-review の手順・scaffold の手順が指す。狭いパスと同じ当てる役と 3 つの条件、条件 1・5、記録の実行の行と入力の指紋 |
| 5 | 版を揃えて上げ、歯止めと回帰テストが全部通る | 版の 3 か所のずれ・既存のテストが移した節を探して落ちる | `check-all.py`（`run-serial.py` 越し）と PR 側の CI |

未証明: なし（文書とテストで確かめられる）。
組み合わせ: 1×4（絞った経路でもケースの出力の形を見る役が当たるか）・2×4（監査で見つけた穴が 4 の経路に入る）・3×1（Red Team が読む参照に「ケースの出力の形」が入る）を関門に渡す。

## 周の在り処

- ブランチ: `issue/1983-case-output-shape`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1983`
- 起点コミット: `2e6c9877`
- base: `origin/main` → `2e6c98770eabf3e0783e9d1e3a95f3fcbf1b611d`
- 版の上げ方: spec-loop を minor で上げる（能力の追加。0.x なので壊れる変更も minor）。並行の周が spec-loop の版を上げたら、取り込みで次の版に上げ直す（cruise の `references/parallel.md` の「版とマージの順」）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）
- 関門の報告（リポジトリの外）: Verifier 1 `gate-1983-verifier-1-20261216T093554Z.md`・Verifier 狭い検証 `gate-1983-narrow-1-20261216T110218Z.md`・Verifier 2 `gate-1983-verifier-2-20261216T114112Z.md`（いずれも scratchpad）。code-review 1・2 は体が報告のファイルを書けず、親が通知の本文を写した（`relayed-1983-codereview-*.md`）
- 受入基準 4 を「満たす」とした根拠: Verifier 2 の判定（不変条件「穴の直しに絞ったレビューで受けられる・抜ける条件は緩まない」は、節・穴の外の判定・全役の返り・実行の行と入力の指紋で守られる）。ただし N5（穴のパスの実行の行が `judge-runs.py` の見落とし集計・`plan` の回の番号を歪める）は未解決で、不変条件の外の退行として人間に渡す（PR コメント）。N5 を満たさないと読むなら、この行は `満たさない` に書き換える
- 実験: なし

```dev-loop-gates
周の base: 2e6c98770eabf3e0783e9d1e3a95f3fcbf1b611d
# パス 1: Verifier は未コミットの木を見た（終点の 0392ed0b は、その直し F1〜F5 を含む最初のコミット。code-review 1 は 0392ed0b を見た）
関門: Verifier 1 0392ed0b 反証=6
関門: /code-review 1 0392ed0b 指摘=3
# パス 2: パス 1 の直し（F1〜F5・I1〜I3）と、その後の狭い検証の直し（N1〜N4）を含む 88ecc90d を、両方が見た
関門: Verifier 2 88ecc90d 反証=4
関門: /code-review 2 88ecc90d 指摘=1
# パス 2 の指摘は直さず人間に渡した（PR コメント）。2 パス目の後に直した行は無い
関門: 狭いパス 該当なし
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- 欠陥 3 には直接の提案が無く、この周は受けない（上の「決めたこと」）。決着の理由が誤っていると判断したなら、それは新しい反証である。
- この周の起票: 0 件
