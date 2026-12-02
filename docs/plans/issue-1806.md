# Issue #1806: spec-loop: spec-review の回の終わりの報告に、追従した成果物をサイトのどの頁で見られるかを添える

#1806 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。#1795 の「やること 4」の残り。

## 周の形

- 利用者が居る周（cruise ではない）。
- **直す線: 既定**（出所: 手順 3 の `AskUserQuestion` に 300 秒答えが無かった——答えが返らなければ `既定`）。

## 変更範囲

触る:

- `plugins/spec-loop/skills/spec-review/SKILL.md` — 手順 7 の「追従した成果物の一覧」に、頁（レビューの目次の項目のアンカー）を添える決まりを足す。版の 2 行
- `plugins/spec-loop/references/tree.md` — 「レビューの目次」の報告の項に、`docs/review.md` が無い正本での書き方を足す
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行だけ（0.150.0 → 0.151.0）
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — spec-loop の版
- `docs/plans/issue-1806.md` — この計画

触らない:

- フック（`templates/mkdocs/`）と `REVIEW_ITEMS`——並びとアンカーは変えない
- `agents/`・ほかのスキルの本文

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

main へのマージ = GitHub Pages の再ビルドとプラグインの配布（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。

## 周の大きさ

同じ決まりを述べる箇所: 2（`tree.md` の「レビューの目次」の報告の項が原本、`spec-review/SKILL.md` 手順 7 は指すだけ）。
分けない理由: 手順 7 は原本を指して書き方の要点だけを持ち、アンカーの表・URL の形は写さない——直すのは原本の 1 箇所に寄る。

## verify の受入基準（不変条件 × 経路）

- **A1** 手順 7 の「追従した成果物の一覧」が、成果物ごとにレビューの目次の項目のアンカーを添えることを求める。
  経路: spec-review の手順 7 を読む Planner（スキル本体）・autopilot の spec-review の段（同じ `SKILL.md` を読む）。
- **A2** 正本に `docs/review.md` が無い（MkDocs の雛形を使っていない）ときの書き方が決まっている——アンカーを添えずにそう書く。原本（`tree.md`）と手順 7 が食い違わない。
- **A3** 手順 7 の指し先（`../../references/tree.md` の「レビューの目次」）が `check-skill-pointers.py` を通る（陽性対照: 指し先の名前を崩すと落ちる）。
- **A4** アンカーの表・URL の形を手順 7 に写していない（原本は `tree.md` の 1 箇所）。
- **A5** 版が 3 種類（`marketplace.json`・`plugin.json`・spec-loop の 7 つの `SKILL.md` の 2 行）で 0.151.0 に揃う（`check-plugin-versions.py`）。
- **A6** 歯止めの全部（`check-all.py`）が緑——とくに `test-init-mkdocs.py`（`tree.md` の「レビューの目次」の表と `REVIEW_ITEMS` の突き合わせ）が、`tree.md` に項を足しても通る。

- 掛け算: A1〜A6 を Verifier と `/code-review` の両方に、1 パス目と 2 パス目（ある場合）に渡す。
- 未証明: なし（散文の決まりで、読む側が従うかは Eval の範囲。この周では Eval を回さない——受入基準は決まりがあることで、従わせることではない）。
- 生成物: `SKILL.md` の測定値の生成ブロック（`skill-metrics.py`）は dev-loop の `SKILL.md` だけを測る——spec-loop の `SKILL.md` は対象外。図の書き出し: なし。→ **生成物なし**（`skill-metrics.py --check` は回す）。
- プロパティテスト: なし（散文の決まりの追加で、入力の空間を持たない）
- 差分テスト: なし（振る舞いを変えない周ではない——報告に項目を足す）

## 未解決の判断・確認待ち

なし。

## 起票

- この周の起票: 0 件

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1806-review-report-anchors`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1806`・起点 `83bce0b1`・base は `origin/main`（`refs/remotes/origin/HEAD`）を解決した `83bce0b1223f22cb6cbe339caa3171685a694560`
- 交絡を潰した手順: 実験なし

### 関門の記録

```dev-loop-gates
周の base: 83bce0b1223f22cb6cbe339caa3171685a694560
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- アンカーの表は `tree.md` だけに置き、手順 7 は指す——写しを作らない（採った。周の大きさの理由）。
