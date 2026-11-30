# Issue #1722 — Formal Checker の走らせ直しが Bash の前景の上限（10 分）を超え、裏に回した検査の終わりを待ったまま判定役が止まる

cruise #1632 の子の周（不在の周）。

## 決めたこと（提案 1 のどちらの形か）

Issue の提案 1 は 2 つの形を挙げる。**2 つ目（裏で走らせて終わりの印を書き、前景で区切って待つ）を採る。** 1 つ目（モデルを選んで走らせる引数）は採らない——
Issue の案件では**本体 1 本だけでも約 12 分**かかっており、モデルごとに分けても 1 回の呼び出しが前景の上限（600 秒）に収まらない。分けても上限が守れない形を決まりにしない。

- `check-formal-rerun.py --report <ファイル>`——出力を報告のファイルに書き、1 行目に `__FORMAL_RERUN_PID__ <pid>`、終わったら最後に `__FORMAL_RERUN_DONE__ exit=<終了コード>` を書く。
  既にあるファイルには書かない（古い印で待ちが抜けないように）。
- `check-formal-rerun.py --wait <ファイル> [--slice <秒>]`——区切りの時間（既定 100 秒。Bash の前景の既定の上限 120 秒に収まる）だけ待ち、
  印があれば 0（走らせ直しの終了コードを出す）、印が無く持ち主が居れば 3（もう一度待つ）、印が無く持ち主が居なければ 5（止まった）、ファイルが無ければ 6、1 行目が PID の行でなければ 2。
- 判定役が TLC を直に走らせる長い回も、同じ形の印（シェルで `__FORMAL_RERUN_PID__ $$` と `__FORMAL_RERUN_DONE__ exit=$?` を書く）にして `--wait` で待てる。形の原本は `check-formal-rerun.py` の docstring。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/check-formal-rerun.py` — `--report`・`--wait`
- `plugins/spec-loop/agents/formal-checker.md` — 長い検査の待ち方・「待つ」と言ってターンを終えない（提案 1・2）
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 守ること（中間の通知を受けた書く側の確かめ。提案 3）・手順 7 の走らせ直しの待ち方・版の行
- `plugins/spec-loop/references/spec-exit.md` — 条件 4 の走らせ直しの待ち方を指す
- `plugins/spec-loop/skills/*/SKILL.md` — 版の行だけ
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-check-formal-rerun.py` — 回帰テスト（試料と変異）
- `CLAUDE.md` — `check-formal-rerun.py` とそのテストの項
- `docs/plans/issue-1722.md` — この計画

触らない:

- dev-loop の `formal-sync.py`（`rerun` を読み込む。関数の形は変えないので影響しない。`formal-sync.py rerun` 自体が 10 分を超えうるのは残課題——並行の周 #1718 が dev-loop を触る）
- `references/tree.md` の CI の雛形（CI には前景の上限が無い）
- モデルを選んで走らせる引数（上の「決めたこと」）

- 依存の追加・更新: なし
- 版の上げ方: spec-loop を minor（0.144.0 → 0.145.0。能力の追加）。マージの直前に main の先端の版から minor で 1 つ上げ直す
- 複製の数: 「待つと言ってターンを終えない」は判定役（`formal-checker.md`）と書く側（`spec-review/SKILL.md`）の 2 箇所——役が違うので分けない。印の形は `check-formal-rerun.py` の docstring が原本で、ほかは指すだけ（`formal-checker.md` にはシェルの形の 1 行の例だけ置く）
- 生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md` で、触らない。図も触らない）
- プロパティテスト: なし（入力はファイルの形と終わり方の有限の場合分けで、例で全部の枝を当てられる）
- 差分テスト: なし（機能の追加。`--report` なしの経路は既存の試料がそのまま当たる。旧い実装を正解にする書き直しではない）

## 乗るデプロイ経路

main へのマージでプラグインの配布（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 受入基準（不変条件 × 経路）

| # | 不変条件 | 破りうる経路 | 守り方・証明 |
| --- | --- | --- | --- |
| 1 | `--report` 付きの走らせ直しは、どの終わり方でも、報告のファイルの最後の行に `__FORMAL_RERUN_DONE__ exit=<その回の終了コード>` を書く（印の値＝プロセスの終了コード） | 0・1・4 の通常の終わり／信号（SIGTERM・SIGINT・SIGHUP。128+n）／信号の扱いを戻す入口の信号／想定外の例外（2） | 回帰テストで各終わり方を子のプロセスで起こし、終了コードと印の値を突き合わせる |
| 2 | `--report` は判定・終了コード・出力の行を変えない | 既存の全試料（反例あり・空振り・時間切れ・状態数…） | 既存の試料を `--report` 付きでも回し、終了コードと語が同じで、語が報告のファイルに出ることを見る |
| 3 | 既にある報告のファイルを上書きせず 2 で終わる（古い印で待ちが抜けない） | 同じパスで 2 回起こす | 試料 |
| 4 | `--wait` は前景の区切りの時間の中で必ず戻り、状態を終了コードで分ける: 印あり 0（走らせ直しの終了コードを出す）／印なし・持ち主あり 3／印なし・持ち主なし 5／ファイルなし 6／PID の行なし 2 | 走っている途中・終わった後・SIGKILL で止まった後・起動前・形の違うファイル・区切りの途中で印が出る | 回帰テストで各状態を作って当てる。SIGKILL の後は 5（緑にしない） |
| 5 | 判定役（Formal Checker）は、前景の上限を超えうる検査を背景で起こしたら `--wait` で前景で区切って待ち、「待つ」と言ってターンを終えず、結果がそろってから報告する | `check-formal-rerun.py` を判定役が走らせる回／判定役が TLC を直に走らせる回 | `formal-checker.md` の「守ること」の文面（散文。下の「未証明」） |
| 6 | 書く側（spec-review）は、判定役から「裏の処理を待っている」の中間の通知を受けたら、その処理（プロセス・報告のファイル）を確かめ、終わっていれば SendMessage で報告を促し、それでも返らなければ今の「報告を返さなかった判定役」の扱いにする。書く側が自分で走らせ直す手順 7 も `--report`/`--wait` で待つ | 1 回目・2 回目のレビュー・狭いパス・再実行の判定役／手順 7 の走らせ直し／`claude -p`（前景で 1 体ずつ呼ぶ形） | `spec-review/SKILL.md` の文面（散文。下の「未証明」） |
| 7 | 版が 3 種類の箇所で揃い、CLAUDE.md の項が新しい口を言う | `plugin.json`・`marketplace.json`・spec-loop の全 `SKILL.md` の 2 行 | `check-plugin-versions.py`・`check-all.py` |
| 8 | 必須の組み合わせ: 受入基準を Verifier・`/code-review` の両方に 1・2 パスで渡す（2 パス目が「該当なし」なら 1 パス目の 2 つ） | — | 関門の記録 |

### 証明できないもの（未証明）

- 5・6 は判定役・書く側のモデルの振る舞いで、この環境では本物の spec-review を回して判定役が止まらないことを確かめられない（`claude` を起こす eval は CI から呼ばず、この周では回さない）。
  機械で確かめるのは、印と待ちの道具（1〜4）と、文面が道具の口を正しく指していることまで。PR コメントで人間のレビューに回す。
- `--wait` の 100 秒が、利用者の Claude Code の Bash の前景で背景に回されないこと——dev-loop の `references/parallel.md` が 2.1.318 で 100 秒の前景の待ちが回ったと記録している。この周では測っていない。

## 未解決の判断・確認待ち

- なし（不在の周。仕様の穴は無い——道具の口の設計は判定役の手順の内側）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1722-formal-rerun-foreground`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1722`・起点 `3a8b7d56`・base は参照 `origin/main` の merge-base `3a8b7d56abfa249ed2418c1e5d6fbb5bcc1e4f0a`
- 割り目（手順 4）: 割らない（cruise の周）
- 直す線: 既定（出所: cruise の確かめた線）
- 関門: まだ
- 交絡: 実験なし（まだ）

```dev-loop-gates
周の base: 3a8b7d56abfa249ed2418c1e5d6fbb5bcc1e4f0a
```

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| モデルを選んで走らせる引数（提案 1 の 1 つ目） | 採らなかった | 本体 1 本で 12 分の案件があり、分けても前景の上限に収まらない |
| `--wait` の持ち主の確かめが pid の生死だけ | 採った（守らない側に書く） | pid の使い回し・ゾンビは生きていると読む——そのときは区切りの時間を繰り返すだけで、緑にはならない |
| `formal-sync.py rerun`（dev-loop）も 10 分を超えうる | 残課題 | dev-loop の範囲。並行の周 #1718 が dev-loop を触る |
</content>
</invoke>

## 手順 8 の記録

- この周の起票: 0 件（不在の cruise の周で、周の中の起票は無い。残課題は PR コメントに残す）
