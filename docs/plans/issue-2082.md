# Issue #2082 計画

不在の周（cruise 親 #2090、`/dev-loop:cruise 2090 --absent`、2026-12-21）。出所: 利用者の確認（台帳の確かめた線）。
線: 直す線 = 既定 ／ 仕様の穴 = 推奨で決めて起票 ／ 実機確認 = Refs でマージ ／ マージ = 関門を通ればマージ ／ マージ前の判断 = 推奨で決めて起票 ／ 周の途中の課題 = 台帳に足して直す。
割り目: 割らない（cruise の周）。

## 周の在り処
- ブランチ: issue/2082-cruise-free-plan-403
- worktree: /Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2082
- base: origin/main = 3ef5d26a287046aa5f7ab60fae242dc0dbad85b6

## 変更範囲
触る:
- `plugins/dev-loop/skills/cruise/scripts/parent-issue.py` — 無料プランの 403 を保護なしと読む（gh_api・merge_block・docstring の守る）
- `scripts/test-parent-issue.py` — 偽の gh の 403 と回帰テスト・変異
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版 3.4.0 → 3.4.1（不具合修正なので patch）
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2082.md`
触らない: `merge-pr.py`・台帳（ledger.py）・cruise の SKILL.md の本文・他プラグイン。

## 受入基準（Issue 本文の案から）
- A1 HTTP 403 で本文が「Upgrade to GitHub Pro or make this repository public」の応答（ルールセット・ブランチ）を「保護なし」と判定し、自律マージを既定に入れる。ほかの 403・失敗は今までどおり判定できないとして書かない。
- A2 文言に頼る判定なので、偽の `gh` で両方の形を回帰テストに入れ、確かめた日と応答の形を docstring に書く。

推奨で決めたこと（マージ前の判断）: (1) ルールセットの 403 とブランチ（`branches/main`）の 403 を保護なしと読み、保護の必須のレビューを取る先の 403 は読み替えない（保護があるという応答の後なので保護なしと言えない）。(2) 「確かめた日」は #2014 の実機確認の観測（Issue 本文の応答）を出所に書く。この周で本物の無料プランのリポジトリには当てていない（未証明）。

## 不変条件と、それを破りうる経路
| 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- |
| I1 プラン文言の 403 だけを保護なしと読む | ルールセット・ブランチ・保護のレビューの 3 つの gh api と、権限・レート制限の別の 403・文言が無い 403 | gh_api の判定（HTTP 403 かつ文言）・merge_block の 2 箇所だけで読み替える。試料と変異 2 本 |
| I2 判定できないときは書かない側に倒す | 失敗・別の 403・保護の必須のレビューの先の 403・既定のブランチの失敗 | 既存の分岐のまま。試料で名指しを確かめる |
| I3 既存の判定を変えない | 承認 1 人・マージキュー・保護の 404・既存の効く形 | 既存試料 |
| I4 起動口（cruise-start.py）の `自律マージ` の既定と show の出力 | `show --unattended`・`apply --unattended` | 同じ merge_block を通る |

生成物: なし。プロパティテスト: なし（入力空間の広い不変条件が無い）。差分テスト: なし（振る舞いを変えない周ではない）。依存の追加・更新: なし。仕様の振る舞い: 変えない（正本なし）。
複製の数: 規範は parent-issue.py の docstring 1 箇所。分けない。増やす変更/減らす変更: 増やすだけ。

## 既知の限界・決着済みの論点
- 本物の無料プランのリポジトリでは当てていない（応答の形は Issue 本文の記録。未証明: 人間が実機で確かめる）。
- 文言が変われば「判定できなかった」に戻る（書かない側。意図）。

## 関門の進捗（再開点）
- 再開点: 実装完了（1c419757）。割らない（cruise の周）。報告のファイル: /tmp/gate-2082/gate-2082-verifier-1-20261221T121055Z.md（Verifier 1 パス目。反証 3 件）

## Verifier 1 パス目の採否
| 反証 | 採否 |
| --- | --- |
| V1 docstring に確かめた日が無い | 直す（受入基準 A2 を破る） |
| V2 応答の形が作者の仮定（本物の gh に未接触） | 残課題（未証明。人間が実機で確かめる。計画の既知の限界に既出） |
| V3 理由文に内部トークン 403-plan | 直す（軽微。文言に置換） |

## 手順 8
- この周の起票: 0 件
