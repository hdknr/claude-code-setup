# Issue #1914: cruise の `周の途中の課題` の既定（外に出す）を起動時に分かるようにする

- cruise の周（親 #1919）。**不在の周**——出所: `/dev-loop:cruise 1919 --absent` の起動（2026-12-10T02:00Z）、利用者の確認（起動時・2026-12-10T02:00:05Z、配布を見せて確かめた）。台帳の確かめた線（cruise の確かめた線（台帳 `issue-1919`））:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ（マージは親がする）
  - 周の途中の課題 = 台帳に足して直す（子は起票せず、直すの行を報告に挙げる）
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 割り目（手順 4・手順 6）: 訊かない（cruise の子・不在の周）。
- 版の上げ方: **dev-loop を patch で上げる**（2.34.0 → 2.34.1。`marketplace.json`・`plugin.json`・dev-loop の `SKILL.md` 3 本（dev-loop・cruise・readiness）の 2 行）。
  マージの直前に main を取り込んだら、main の先端の版から patch で 1 つ上げた値に上げ直す。取り込んだら「同じ名前を足す並行の周」の種類（`test-parent-issue.py` の `MUTATIONS` の変異の名前）でぶつかりを見る。

## 仕様の穴（不在の線で推奨により決めた）

Issue は 2 案を並べ、どちらにするかを決めていない。`仕様の穴 = 推奨で決めて起票` の線で推奨を決めて進める。

- 選択肢:
  1. 既定を `台帳に足して直す` に変える
  2. **既定は `外に出す` のまま、起動時に分かるようにする**（問いの画面・`parent-issue.py show` の線の一覧・公開ページに、既定と、そのとき直すべき課題がこの cruise では回らないことを書く）
- 決めた値: **2**
- 理由: (a) 既定は「答えが無ければ／書かなければ」の値で、利用者が確かめていない値である——`台帳に足して直す` は起票と周を増やす向き（線を広げる向き）なので、`references/absent-lines.md` の「線を広げられるのは利用者だけ」と合わない。
  (b) 同じ形の `マージ前の判断` も、答えが無ければ狭い値（止まる）にしている。(c) 1 は線を書いていない既存の cruise（`--absent` の再開・`--timer` の発火を含む）の振る舞いを、利用者が確かめないまま変える。
  (d) Issue の問題（既定が起動時に分かりにくかった）は 2 で直接に直る。
- 確認の Issue: 起票する（番号は下の「関門の進捗」に書く。台帳の `decisions` に足すのは親）。

## 変更範囲

触る:

- `plugins/dev-loop/skills/cruise/SKILL.md` — §2 の 1 の説明と「台帳を作ったら」の問いの画面に、既定と、そのとき回らないことを書く・版の 2 行
- `plugins/dev-loop/skills/cruise/scripts/parent-issue.py` — `show` の「書いていない」`周の途中の課題` の説明（`UNWRITTEN`）と docstring の「守る」
- `scripts/test-parent-issue.py` — 期待の文・変異・3 箇所の文の一致の確かめ
- `docs/plugins/dev-loop-cruise.md` — 公開ページの線の説明
- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 版の 2 行だけ
- `plugins/dev-loop/skills/readiness/SKILL.md` — 版の 2 行だけ
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック（変わるなら。手で書かない）
- `docs/plans/issue-1914.md` — この計画

触らない:

- 既定の値そのもの（`ledger.py` の `LINES` の並び・`found-lines.md` の「線と既定」の表・`apply` が書いていない線を台帳に書かないこと）
- `周の途中の課題` 以外の線の説明
- `--absent` の再開・`--timer` の発火で問いを出さない決まり（§1。変えない）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
生成物: `skill-metrics.py` の生成ブロック（`docs/plugins/dev-loop-design.md` §8.2）——`SKILL.md` を触るので、`skill-metrics.py --check` が緑であること（再生成して差分 0）を受入基準 5 に入れる。図の書き出しは触らない。
プロパティテスト: なし（入力の空間が広い不変条件が無い——決まった 1 項目の文の出し方の変更）
差分テスト: なし（振る舞いを変えないことを受入基準にしない。`show` の出力の文を変える周）

周の大きさ: 同じこと（既定は外に出す・そのとき直すべき課題はこの cruise では回らない）を述べる箇所は 5 つ——cruise `SKILL.md` §2 の 1、同 §2 の「台帳を作ったら」、`parent-issue.py` の `UNWRITTEN`、公開ページ、テストの期待の文。
分けない理由: Issue が 3 つの表示の場所（問いの画面・`show`・公開ページ）を名指しており、どれか 1 つでは起動時に分からない形が残る。ずれを防ぐため、テストが文の一致を 3 箇所（`SKILL.md`・`parent-issue.py`・公開ページ）で見る。

## 受入基準

入口（既定が利用者に見える場所の一覧）: 新規の起動の `show`（§2 の 1）・新規の起動の問い（§2 の「台帳を作ったら」）・再開の `show`（§1）・公開ページ・`found-lines.md` の表（変えない）。

| # | 不変条件 | 破りうる経路 | 証明手段 |
| --- | --- | --- | --- |
| 1 | `parent-issue.py show` は、書いていない `周の途中の課題` に「書いていない（既定: 外に出す——直すべき課題は起票の候補として PR コメントに残るだけで、この cruise では回らない。…）」と出す。書いた行は値だけを出す（今までどおり） | 新規・再開の `show`（同じ関数）・他の項目の説明に混ざる | `test-parent-issue.py` の `show` の出力の全行の比べ（変異: その文を外すと赤） |
| 2 | cruise `SKILL.md` §2 は、`周の途中の課題` を訊く問いの画面に「答えが無ければ（親 Issue に書かなければ）`外に出す`」と、そのとき直すべき課題がこの cruise では回らないことを出すよう書く。§2 の 1 の説明にも同じことを書く | §2 の 1・「台帳を作ったら」の 2 箇所のどちらかに無い | `test-parent-issue.py` が、`SKILL.md` の「台帳を作ったら」の段と §2 の 1 に `parent-issue.py` と同じ文があることを見る（陽性対照: 文を外した写しで赤） |
| 3 | 公開ページ（`docs/plugins/dev-loop-cruise.md`）が、書かない・答えないときの既定が `外に出す` で、そのとき直すべき課題がこの cruise では回らないこと、回したいなら `台帳に足して直す` を書くか起動時に選ぶことを書く | 線の説明の節に無い | 同じテストが公開ページに同じ文があることを見る |
| 4 | 既定は変えない——`LINES` の値の並び・`found-lines.md` の既定・書いていない線を `apply` が台帳に書かないこと | 既定を変える編集が紛れる | 差分に `ledger.py`・`found-lines.md` が無いこと・`test-ledger.py`（既定が外に出す）と `test-parent-issue.py`（線の無い本文の台帳に lines を書かない）が緑 |
| 5 | 版を 3 種で 2.34.1 に揃え、歯止めが全部緑（`skill-metrics.py --check` を含む） | 版の上げ忘れ・生成ブロックの古さ | `run-serial.py` 越しの `python3 scripts/check-all.py`・PR 側の CI |

規定 × 規定の交点: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目の両方で渡す（2 パス目が「該当なし」なら 1 パス目の 2 つ）。

未証明: 実際の cruise の起動で `AskUserQuestion` の画面にその文が出るか（モデルが `SKILL.md` に従うかは、この環境では起動せずに確かめられない。原理的に `claude` を起こす Eval が要る）——人間のレビューに回す。

## 未解決の判断・確認待ち

- 仕様の穴（上）の確認の Issue——利用者が戻ったら判断する。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1914-found-lines-default`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1914`・起点 `ef7141f3`・base `origin/main` → `ef7141f34c165ca175ff1dd5ada8508af52f2414`
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡を潰した手順: 実験なし（テストの陽性対照は受入基準 2 の写しで取る）

## 既知の限界・決着済みの論点

- 既定の値は変えない（仕様の穴として推奨 2 で決めた。理由は上）。決着の理由が誤っていると判断したなら、それは新しい反証である。
- `--absent` の再開・`--timer` の発火では問いが出ない（§1 の決まり。この周は変えない）——再開の `show` には新しい説明が出る。

## 経験の還元（手順 8）

（周の終わりに書く）
