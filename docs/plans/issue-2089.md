# Issue #2089 計画

不在の周（cruise 親 #2090、`/dev-loop:cruise 2090 --absent`、2026-12-21）。出所: 利用者の確認（台帳の確かめた線）。
線: 直す線 = 既定 ／ 仕様の穴 = 推奨で決めて起票 ／ 実機確認 = Refs でマージ ／ マージ = 関門を通ればマージ ／ マージ前の判断 = 推奨で決めて起票（後退・未達を含む） ／ 周の途中の課題 = 台帳に足して直す。
割り目: 割らない（cruise の周）。

## 周の在り処
- ブランチ: issue/2089-qa-merge-conflicts
- worktree: /Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2089
- 起点: origin/main = 96a5dbe4728b1b30a093fbc7c4536e38010129c2
- base: 96a5dbe4728b1b30a093fbc7c4536e38010129c2

## 変更範囲
触る:
- `plugins/spec-loop/scripts/merge-qa.py` — Q&A 表の 3 者マージ（merge・driver・resolve）（新規）
- `scripts/test-merge-qa.py` — 本物の git merge の衝突を使った回帰テストと変異（新規）
- `plugins/spec-loop/references/qa-csv.md` — 「並行して書くとき」の節
- `scripts/check-all.py` — テストの収録
- `.github/workflows/plugins.yml` — テストの CI ステップ
- `scripts/test-autopilot-check.py` — qa-csv.md が名指す merge-qa.py を `outside` に理由つきで足す
- `CLAUDE.md` — 本体とテストの項
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版 0.187.0 → 0.188.0（能力の追加なので minor）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2089.md`
触らない: `check-qa-csv.py`・`merge-versions.py`・scaffold・dev-loop（`spec-gap.md` の振り直しの規定は既にあり、ここは機械の手段を足すだけ）・他プラグイン。

## 受入基準
| 番号 | 受入基準 |
| --- | --- |
| A1 | 開発からの起票と仕様レビューの書き換えを並行させても、Q&A 表のマージがぶつからない（または、ぶつかったときに機械的に解ける） |

推奨で決めたこと（仕様の穴）: (1) 起票を別のファイルに分けない——重ね合わせ・検査・提案書・照合が表の置き場所を読むので、分けると読む側の全部が変わる。番号の印ごとの並び（既存の決まり）に加え、残る衝突の形（末尾の追記どうし・末尾の書き換えと追記・同じ行の別のセル・開発の番号の取り合い）を行の番号を鍵にした 3 者マージで機械的に解く。(2) 解く口は git のマージドライバ（`.gitattributes` + 各 clone の設定）と、衝突後の `resolve` の 2 つ。GitHub 上のマージはドライバを読まないので、ブランチへ取り込んで解く。(3) 振り直すのは開発の印の番号だけで ours（後からマージする側）。それ以外は止める。確認の Issue を立てる。

## 不変条件と、それを破りうる経路
| 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- |
| I1 どちらかの行を黙って捨てない | 消した行と変えた行・同じセル・番号の取り合い・片側の変更を採り損ねる | 衝突は 1 で名指して書かない。試料と変異 19 件 |
| I2 変えていない行は元のまま（引用・BOM・CRLF） | 全行を書き直す | 行の元の文字列を保つ。試料と変異 |
| I3 解いた表は番号の順（base が順なら）で、番号が重複しない | 振り直しが theirs の番号を見ない・並べ直さない | 試料と変異 |
| I4 git・指定の出力以外に書かない | ドライバ・resolve の誤用 | 衝突中でなければ 2。`git add` はしない |

生成物: docs の生成ブロックのみ（skill-metrics.py）。プロパティテスト: なし。差分テスト: なし。依存の追加・更新: なし。仕様の振る舞い: 変えない（正本なし）。
複製の数: 規範は qa-csv.md を正にし、docstring・CLAUDE.md は指す。増やす変更/減らす変更: 増やすだけ。
版の上げ方: 0.187.0 → 0.188.0（3 箇所）。マージの直前の取り込みと上げ直しは親が別途頼む。

## 既知の限界・決着済みの論点
- GitHub 上のマージ（Web）でドライバが効くかは確かめていない（当てにしない）。`git config` は clone ごとで、強制しない（qa-csv.md に書く）。
- 振り直した番号を指す本文・コメント・中間表現の `qa`・見積りの `根拠` は人が直す（標準エラーに出す）。
- 並べ直しは base が番号の順のときだけ。順でない表は ours の並びに theirs の行を直前の行の後ろへ入れる。

- cherry-pick: 1 件ならドライバから向きが見えず先に入った番号が振り直されうる（`resolve` で解く）。範囲の cherry-pick は sequencer で theirs と読む。止まった操作が残ったままの普通のマージは `--later ours`。

## 起票
- この周の起票: 1 件

## 関門の進捗（再開点）
割らない（cruise の周）。実装済み・ローカルの test-merge-qa.py は緑。- Verifier 1 パス目（報告 /tmp/gate-2089/gate-2089-verifier-1-20261222T043000Z.md）: 反証 5 件。直した: 単独の CR（行の境を csv と揃える）・rebase／向きが逆のマージ（rebase の最中は theirs を振り直す・`--later`）・theirs が消した行の衝突と同じ行の足しの試料・ドライバが衝突の印を入れる・theirs だけの CRLF を揃える。
- /code-review 1 パス目（PR #2102。報告 /tmp/gate-2089/gate-2089-code-review-1-20261222T043500Z.md）: 4 件。直した: ドライバの印・rebase・単独の CR・パスの引用と更新後の再設定。
- Verifier 2 パス目（先端 16b9abe8。報告 /tmp/gate-2089/gate-2089-verifier-2-20261222T052000Z.md）: 反証 6 件。直した: ドライバが読めない表でも印を入れる（F1）・rebase の `--apply`／resolve／サブディレクトリの試料・cherry-pick は resolve（ドライバからは見えない限界を明記。F2）・行の終わりを見出し行で決める（F4）・予備の印・順でない表の試料と変異（F5）・並びの限界を明記（F6）。直さず限界: CR だけの表（F3）。
- /code-review 2 パス目（報告 /tmp/gate-2089/gate-2089-code-review-2-20261222T053000Z.md）: 3 件。直した: ドライバの読めない表（1）・rebase 中の普通のマージは `--later ours`（3）。直さず: 振り直した番号と相手の既存行の参照（2。標準エラーに出す既定の限界）。
- 2 パス目の指摘対応: 16b9abe8..98308a19。狭いパス（報告 /tmp/gate-2089/gate-2089-narrow-1-20261222T054500Z.md）: 反証 7 件。直さず PR コメントで振り分け（試料の穴 4・説明の強すぎ 2 は記録だけ。F7 は下の限界に追記）。
- 次: check-all.py の結果と PR 側の CI。

```dev-loop-gates
周の base: 96a5dbe4728b1b30a093fbc7c4536e38010129c2
関門: Verifier 1 649455fca7d99fada3df78eef4b0bd5391f47ece 反証=5
関門: /code-review 1 649455fca7d99fada3df78eef4b0bd5391f47ece 指摘=4
関門: Verifier 2 16b9abe88f4f5cd30487031c222a2c6159a99c2c 反証=6
関門: /code-review 2 16b9abe88f4f5cd30487031c222a2c6159a99c2c 指摘=3
関門: 狭いパス 16b9abe88f4f5cd30487031c222a2c6159a99c2c 98308a19bcf9df77e4d7116a0619ea6356d6f6c8 反証=7
受入基準: A1 満たす
マージの反映: ドキュメントとプラグインの配布
```
