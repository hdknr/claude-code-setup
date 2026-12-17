# Issue #1998: spec-loop scaffold: --provisional でも、基盤要件の表に暫定の行があると止まる（Q&A 表の関門と扱いが割れている）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。親 Issue #2018。
- 使った線（出所: cruise の確かめた線（台帳 `issue-2018`）——利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`周の途中の課題 = 台帳に足して直す`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。
  **マージは親がする**——この周は PR を作り、PR 側の CI の最終結果を見るところまで。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.180.1 → 0.181.0。`--provisional` の基盤要件の関門の振る舞いを変える——旗なしの振る舞い・終了コードの意味は変えない）。
  `marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。並行の周（#2012 も spec-loop）との版の衝突はマージの直前に親が扱う。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — `infra_gate` が `--provisional` で暫定の行を止めずに名指しする・決まった基盤要件の行から暫定の項目を分ける・docstring（基盤要件・仮回答）
- `plugins/spec-loop/scripts/check-infra-csv.py` — `Report` に暫定の行の項目・決定・根拠を持たせる（判定・終了コードは変えない）・docstring
- `scripts/test-scaffold.py` — 試料（暫定の行を通す・名指し・分けた行・止まる形）・変異・見るもの
- `scripts/test-check-infra-csv.py` — `Report` の暫定の行の値の試料（足すなら）
- `plugins/spec-loop/references/tree.md` — 「基盤要件」の「ゲート」（scaffold の行と箇条）
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 止まったときの扱い・`--provisional` の段・報告（7）と版の 2 行
- `docs/plugins/spec-loop.md` — 公開ページの `--provisional` の文
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1998.md` — この計画

触らない:

- `plugins/spec-loop/scripts/build-proposal.py`——提案書の関門は暫定で止めるまま（`--provisional` の旗を持たない。Issue の範囲の外）
- 仮回答の印の本文の形（`handoff-issue.md` の「仮回答の印」）——基盤の根拠の No を指す機能には、今の仕組み（機能・ケースの `qa`）で印が付く。基盤要件の行のために新しい印を足さない
- `check-infra-csv.py` の判定と終了コード（0・1・2・3・4）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「scaffold の基盤要件の関門が暫定で止まる／`--provisional` の扱い」を述べる箇所は 6 つ——`scaffold.py` の docstring（基盤要件・仮回答の 2 段落）・
`tree.md` の「ゲート」・`scaffold/SKILL.md`（止まったとき・`--provisional`・報告）・公開ページ・`test-scaffold.py` の試料のコメント・`check-infra-csv.py` の docstring（読み込む側の名前だけ。中身は変わらない）。
分けない理由: 関門の振る舞いと、それを述べる文書は同じ 1 つの決まりで、片方だけ直すと文書が実装と食い違う。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。マージは親がする。

## 決めたこと（実装の判断。仕様の穴ではない）

- **言語が暫定の行**: `--provisional` で通すときも、暫定の値が Python で始まらなければ止める（今の「黙って Python で作らない」の決まりを暫定の値にも当てる）。Python で始まれば、暫定の項目として名指しして作る。
- **根拠の Q&A が指されず `provisional_unaffecting` にも無い**: 基盤要件の暫定の行の根拠は `暫定反映` でなければ形式の違反（`check-infra-csv.py` の `qa_matches`）なので、その No は Q&A 表の関門の「指していない `暫定反映` の行」に必ず数えられ、基盤要件の関門より前に止まる（Issue の提案 1 の下の項）。基盤要件の関門は同じ判定を写さず、名指しの行で「指す機能が無い」形を出さない。
- **名指しの置き場所**: 決まった基盤要件の行（`基盤要件（…）: …——開発のリポジトリの CLAUDE.md（開発の前提）に写す`）には暫定の項目を入れず、続けて `基盤要件の暫定の行 N 件（…）` の見出しと、項目ごとに `項目=決定（根拠 No・指す機能 F-…）` を出す。書く生成と `--dry-run` の標準出力（決まった基盤要件の行と同じ場所）。決まった項目が 1 つも無ければ、決まった基盤要件の行は出さない。

## 受入基準

経路（入口）——`scaffold.py` の書く生成・`--dry-run`・`--check`・`--red-check`・`--upto`（前の版の時点）と、同じ `check-infra-csv.py` を読み込む `build-proposal.py`・CLI の `check-infra-csv.py`。旗は `--provisional` の有無。表の状態は 決定・暫定・未決定・形式の違反・読めない・表が無い。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | `--provisional` で、基盤要件の表の違反・未決定・読めないが無く暫定の行だけがあり、その根拠の Q&A（`暫定反映`）を中間表現の機能かケースの `qa` が指すなら、基盤要件の関門で止めずに作る（0） | 書く生成・`--dry-run`・`--check`・`--red-check`。Issue の再現の形（DBMS が暫定・根拠を F-001 が指す）で 0。陽性対照: 同じ試料で旗を外すと 1 |
| 2 | 1 のとき、暫定の行を項目・決定・根拠の No・その No を指す機能の id で名指しする | 書く生成と `--dry-run` の出力。指す機能が 2 つなら 2 つとも |
| 3 | 決まった基盤要件の行（`CLAUDE.md` に写す行）に暫定の項目が入らず、暫定の項目は別の行に「暫定」と分けて出る。決まった項目は今のまま決まった行に出る | 書く生成と `--dry-run`。全部が暫定なら決まった行は出ない |
| 4 | `--provisional` を付けないときは、暫定の行で今のまま止める（1。同じ文言） | 書く生成・`--dry-run`・`--check` |
| 5 | `--provisional` でも、形式の違反（1）・未決定（3）・読めない（2）・必ず置く項目が無い（3）は今のまま止める——暫定の行が混ざっていても | 書く生成・`--dry-run` |
| 6 | `--provisional` でも、暫定の行の根拠をどの機能・ケースも指さず `provisional_unaffecting` にも無ければ止める（1）。`provisional_unaffecting` に挙げていれば止めずに、名指しの行で Issue に効かない行と分かる | 書く生成。陽性対照: 機能から指すと 0 |
| 7 | 言語が暫定のとき、`--provisional` でも値が Python で始まらなければ止める（1）。Python なら 1・2・3 のとおり | 書く生成 |
| 8 | 根拠の No を指す機能の本文は、今の仕組みで仮回答の印を持ち、指さない機能の本文は変わらない | 書く生成の本文 |
| 9 | `build-proposal.py`・CLI の `check-infra-csv.py` の判定と終了コード（暫定で 3・4）は変わらない。`--upto` で前の版の時点を見るときは基盤要件の関門を当てないまま | 既存の回帰テスト（`test-build-proposal.py`・`test-check-infra-csv.py`・`test-scaffold.py` の `--upto` の試料） |
| 10 | 文書（`tree.md` の「ゲート」・`scaffold.py` の docstring・`scaffold/SKILL.md`・公開ページ）が実装と食い違わない——**文面が主張する事実が真であること** | 文面と実走を突き合わせる |
| 11 | 版が 3 か所で揃い（`check-plugin-versions.py`）、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロック（dev-loop の `SKILL.md` は触らないので変わらない——`--check` で確かめる）。図の書き出しは無い。
- 未証明: なし。BLOCKED: なし（受入基準はどれもこの環境で走らせて確かめられる）。
- プロパティテスト: なし（関門の分岐を 1 つ足すだけで、入力の空間が広い不変条件（往復・冪等性・等価性・数値の境界）を足さない）。
- 差分テスト: なし（リファクタリング・移行・書き直し・性能改善ではない。変わらない経路（4・5・9）は既存の回帰テストの期待値で見る）。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

## 未解決の判断・確認待ち

- なし（仕様の穴は無い——上の「決めたこと」は今の決まりの当てはめ）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1998-scaffold-infra-provisional`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1998`・
  起点 `a818cad2`・base `a818cad2bb9585b6667420f903c2c3f483600938`（`origin/main`。`prepare-worktree.sh` の出力）。
- 割り目（手順 4）: 割らない（cruise の周）。
- 実装: `749caa1f`（実装・試料・文書・版）。全部の歯止め: 順番待ち越しに走らせている。
- 関門: 1 パス目の起点 `749caa1f`（このコミットの親）。Verifier 1 パス目の報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-1998-verifier-1-20261217T110016Z.md`・`/code-review` 1 パス目 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-1998-code-review-1-20261217T110016Z.md`。
- 交絡を潰した手順: 新しい試料ごとに、旗の有無だけを変えた陽性対照（同じ中間表現・同じ Q&A 表・同じ基盤要件の表）を並べた——`--provisional` が 0 を作ったのか、試料がそもそも止まらない形なのかを分ける。
  `--check` も同じ（旗の無い `--check` が 1）。変異は殺し手の試料に当てて全部赤（手元の部分の走らせ方で 14 本）。

## 既知の限界・決着済みの論点

- `build-proposal.py` には `--provisional` が無く、暫定の基盤要件で止めるまま——Issue の範囲の外（提案書は承認の時点の全体に当て、仮回答のまま渡す道を持たない）。**決着の理由が誤っていると判断したなら、それは新しい反証である。**
- 基盤要件の関門は「根拠の No がどこからも指されない」を自分では判定しない——Q&A 表の関門が先に同じ No で止める（上の「決めたこと」）。**決着の理由が誤っていると判断したなら、それは新しい反証である。**

## 経験の還元

- この周の起票: 0 件（まだ）
