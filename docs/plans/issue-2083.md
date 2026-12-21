# Issue #2083 計画

不在の周（cruise 親 #2090、`/dev-loop:cruise 2090 --absent`、2026-12-21）。出所: 利用者の確認（台帳の確かめた線）。
線: 直す線 = 既定 ／ 仕様の穴 = 推奨で決めて起票 ／ 実機確認 = Refs でマージ ／ マージ = 関門を通ればマージ ／ マージ前の判断 = 推奨で決めて起票（後退・未達を含む） ／ 周の途中の課題 = 台帳に足して直す。
割り目: 割らない（cruise の周）。

## 周の在り処
- ブランチ: issue/2083-ledger-pr-column
- worktree: /Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2083
- 起点: origin/main = ed2867c0cdfa8a2f167b175d268dff88cb07da7d
- base: ed2867c0cdfa8a2f167b175d268dff88cb07da7d

## 変更範囲
触る:
- `plugins/dev-loop/skills/dev-loop/scripts/ledger.py` — `set` が PR の列の空の `pr` の行を作る書き込みを 3 で拒む（docstring の守る・守らない）
- `scripts/test-ledger.py` — 回帰テストと変異（既存の `state=pr` の試料に pr を足す）
- `plugins/dev-loop/skills/dev-loop/references/absent-lines.md` — `state=pr` の例に、列が空なら `pr=` も渡すと足す（/code-review 1 パス目の指摘）
- `plugins/dev-loop/skills/dev-loop/references/ledger.md` — いつ書くかに `state=pr pr=#<番号>` を同じ呼び出しで
- `plugins/dev-loop/skills/cruise/SKILL.md` — 4-2 に親が PR を台帳に書く形を名指す
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版 3.4.1 → 3.4.2（不具合修正なので patch）
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `.claude-plugin/marketplace.json` — 版
- `docs/plugins/dev-loop-design.md` — skill-metrics の生成ブロック
- `docs/plans/issue-2083.md`
触らない: `merge-pr.py`・`cleanup-cycle.py`（読む側）・`add`・`load` の検査（既存の台帳を読めなくしない）・他プラグイン。

## 受入基準（Issue 本文の案から）
| 番号 | 受入基準 |
| --- | --- |
| A1 | `ledger.py set` が、状態を `pr` にするのに PR の列が番号の形でない書き込みを拒む（3。台帳は変えない）。cruise の SKILL.md が `state=pr` と同じ呼び出しで `pr=<番号>` を渡すと名指す |
| A2 | 回帰テスト（`scripts/test-ledger.py`）で、PR の列の無い `pr` の行が通らないことを見る |

推奨で決めたこと（マージ前の判断）: 拒むのは `state` か `pr` を渡した `set` だけにし、既に `pr` で列の空の行（手で直した台帳・古い台帳）は `load` で読めなくせず、`note=` だけの `set` も止めない（全書き込みを拒むと、直すための `set pr=` が通らなくなる）。理由は docstring の「守らない」に書く。

## 不変条件と、それを破りうる経路
| 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- |
| I1 状態 `pr` の行は PR の列が空でない | `set state=pr`（列なし）・`set pr=`（`pr` の行の列を消す）・まとめの代表への `set state=pr` が全行に伝わる形・空白だけの値 | `cmd_set` の検査（渡した後の値で見る）。試料と変異 |
| I2 既存の台帳・書き込みを壊さない | 列の入った行の `state=pr`・`note=` だけの set・`state=merged pr=`・戻す形（`state=todo pr= …`）・手で直した古い行 | 同じ検査が「渡した後の値」で見るので通る。試料 |
| I3 ほかの書き込み口 | `add`（常に todo）・`group`・`lines`・`user-ops`・`timer` | state を `pr` にしない（変えない） |

生成物: docs/plugins/dev-loop-design.md の生成ブロックのみ（skill-metrics.py を回して差分ゼロ）。プロパティテスト: なし（入力空間の広い不変条件が無い）。差分テスト: なし（振る舞いを変えない周ではない）。依存の追加・更新: なし。仕様の振る舞い: 変えない（正本なし）。
複製の数: 規範は ledger.py の docstring を正にして ledger.md・cruise SKILL.md が指す（3 箇所。同じ呼び出しで渡すという 1 行だけで、分けない）。増やす変更/減らす変更: 増やすだけ。
版の上げ方: 3.4.1 → 3.4.2（3 箇所）。マージの直前の取り込みと上げ直しは親が別途頼む。

## 既知の限界・決着済みの論点
- 既に `pr` で列の空の行は検出して直すのではなく、`set pr=` で直す前提（#2013 の実機確認の台帳は人間が直す）。

## 起票
- この周の起票: 0 件

## 関門の進捗（再開点）
割らない（cruise の周）。1 パス目の指摘対応の起点: 7f06eebb（Verifier 1 パス目の時点の HEAD。amend 後の SHA は git log で見る）。
- Verifier 1 パス目（報告 /tmp/gate-2083/gate-2083-verifier-1-20261221T135528Z.md）: 反証 2 件。
- 採否の表: (1) `pr=-`・`PR #6` のような番号でない値が通る → 直す（受入基準 A1 の目的を破る。示せる）。`#?[1-9][0-9]*` の形だけ通す。試料と docstring を足した。(2) cruise SKILL.md の `state=pr note=…` の例に pr が無い → 直す（同じ文書の食い違い）。例に「列が空なら `pr=#<番号>` も渡す」を足した。

- /code-review 1 パス目（medium、PR #2093）: nit 2 件。(1) cruise の例と absent-lines の例に pr が無い → 直した（a7035a52）。(2) 列の空の古い行を note= だけの set で検出しない → 決着済み（既知の限界）。
- 2 パス目 Verifier（1 パス目の指摘対応 7f06eebb..a7035a52 に当てた。報告 /tmp/gate-2083/gate-2083-narrow-1-20261221T140629Z.md）: 反証 2 件。R1 計画の変更範囲に absent-lines.md が無い → 直した（計画ファイルだけ）。R2 fullmatch の形（後ろのゴミ・Unicode 数字・`#` 無し・0）を固定する試料が無く変異 4 件が素通り → 直さない（実装は正しく受入基準を破らない。PR コメントの残課題）。

```dev-loop-gates
周の base: ed2867c0cdfa8a2f167b175d268dff88cb07da7d
関門: Verifier 1 7f06eebb017875044129e5b7b4f1b4b49a6fdb09 反証=2
関門: /code-review 1 b361bb6f 指摘=2
関門: Verifier 2 a7035a527339b2a9f766643ab2b9348beb9c231a 反証=2
関門: /code-review 2 77d473257a15681a868945679467828234d68896 指摘=2
関門: 狭いパス 該当なし
受入基準: A1 満たす
受入基準: A2 満たす
マージの反映: ドキュメントとプラグインの配布
```

- /code-review 2 パス目（77d47325）: nit 2 件（古い行の検出なし・fullmatch の形の試料なし）。どちらも 2 パス目の指摘で受入基準を破らないので直さず、PR コメントの残課題に書く。2 パス目の指摘対応は計画ファイルだけ（R1）で、狭いパスは該当なし。
