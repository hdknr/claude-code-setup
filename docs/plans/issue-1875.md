# Issue #1875 — spec-loop: 連携先が受け取る値・形を『利用者に見える結果』に入れ、共有の Q&A 表に起票させる

**不在の周である**——cruise（親 Issue #1876）の子として回す。出所: `/dev-loop:cruise 1876 --absent` の起動（2026-12-06T05:05Z）。
確かめた線（台帳 `cruise-issue-1876`。出所: 利用者の確認（親 Issue #1876 の `cruise:` の行・起動時・2026-12-06、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
`.claude/dev-loop.md` の宣言: `マージの反映: ドキュメントとプラグインの配布`。
直す線: `既定`（出所: cruise の確かめた線）。
#1875 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。本文に `作り直しの元: ` の行は無い。

## 変更範囲

触る:

- `plugins/spec-loop/references/spec-scope.md` — 原本。振り分けの表の「共有の Q&A 表に起票する」の行・決める順の 4（手段として先に止めない）と 5（判定の問いの範囲）・迷う例 2 行
- `plugins/spec-loop/references/spec-exit.md` — 条件 5 と「内部の表の行を確かめる」の問いに同じ範囲（指すだけ）
- `plugins/spec-loop/agents/domain-checker.md` — 内部の行を確かめる問い・費用の項の括弧・振り分けの案の列に同じ範囲
- `plugins/spec-loop/agents/red-team.md` — 費用の項の括弧（写し）
- `plugins/spec-loop/agents/formal-checker.md` — 費用の項の括弧（写し）
- `plugins/spec-loop/references/operations.md` — 2 層の問いの括弧（写し）
- `plugins/spec-loop/references/qa-csv.md` — 層の表の共有の行の括弧（写し）
- `plugins/spec-loop/references/tree.md` — 「欄ごとの決める人」の連携先の項（仕様の中の契約も同じと指す）・用語集の「型・API の英語名」の項（連携先が受け取る名前は別と指す）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行だけ
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1875.md` — この計画

触らない:

- 公開ページ（`docs/plugins/index.md`・`docs/plugins/spec-loop.md`）と `plugins/spec-loop/README.md`——どれも括弧の定義を持たず `spec-scope.md` を指すだけ
- `plugins/spec-loop/references/spec-ir.md` の「入口と観測点を置いてよい範囲」——scaffold が入口の名前・項目名を置いてよいとする表。連携先が受け取る入口の名前との関係は振り分けの線ではなく書き起こしの決まりで、変えると scaffold の止まり方が変わる（残課題に書く）
- req-loop・intake・hearing の「利用者に見える結果が変わらない質問は起票しない」——どれも `spec-scope.md` を指して線を読む（定義の写しを持たない）
- 可逆性の線（#863 で足さないと決めた。Issue の「範囲の外」）
- スクリプト・テスト（定数に当たる文言を変えない——振り分けの 6 つの名前は変えない）

複製の数: 定義の原本は `spec-scope.md` の 1 箇所（表の行と決める順の 5）。写し（括弧で「利用者に見える結果」の中身を並べる箇所）は
`operations.md`（1）・`qa-csv.md`（1）・`red-team.md`（1）・`formal-checker.md`（1）・`domain-checker.md`（3: 費用の項・内部の行の問い・振り分けの案）・`spec-exit.md`（2: 条件 5・内部の表の行を確かめる）・`tree.md`（2: 連携先の欄・型の英語名）＝ **11 箇所 / 8 ファイル**。
分けない理由: 写しを残したまま原本だけ直すと、判定役（agents）が古い括弧で「連携の綴りは内部」と案を出し続ける——Issue の原因そのもの（判定の問いが連携先を名指さない）が写しの側に残る。写しは括弧に 1 句を足すだけに揃え、中身の列挙は原本だけに置く。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）。`docs/` は触らないので Pages の中身は変わらない（再ビルドは走る）。

## 版の上げ方

spec-loop を minor で上げる（0.154.0 → 0.155.0。振り分けの線の変更——0.x なので壊れる変更も minor）——`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md`（8 本）の 2 行。
マージの直前に main が進んでいたら、main の先端の spec-loop の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。
移行の手順: 既存の正本の内部の表に、連携先の契約の行が残っていてもこの版で自動では動かない——次の `spec-review` で Domain Checker が作業中の版で足した・変えた行を新しい問いで確かめる（前の版から変わらない行は確かめ直さない——`spec-exit.md` の「内部の表の行を確かめる」のまま）。

その他の該当判定:

- 生成物: なし（`docs/` の図・`SKILL.md` の測定値の生成ブロック（dev-loop のみ）に触れない。プラグインの文書だけ）
- 依存の追加・更新: なし
- プロパティテスト: なし（文書の規範の変更で、入力の空間を持つ不変条件が無い）
- 差分テスト: なし（振る舞いを変えない周ではない——判定の線を変える周）
- 仕様の振る舞い: このリポジトリは spec-loop の正本ではない（`check-spec-writeback.py` が 0 で確かめる）

## 受入基準（不変条件 × 経路）

入口（この規範で振り分けを決める場所）: spec-review の手順 4 の振り分け（`spec-scope.md` を読む）／判定役 3 体の振り分けの案（`agents/*.md`）／
Domain Checker が内部の行を確かめる問い（`domain-checker.md`・`spec-exit.md`）／req-loop・intake・hearing の起票の線（`spec-scope.md` を指す）／`operations.md`・`qa-csv.md` の層の説明（写し）／`tree.md` の欄の決める人。

| # | 不変条件 | 破りうる経路 | 守り方 | 証明手段 |
| --- | --- | --- | --- | --- |
| 1 | 決める順の 5 の判定の問いが、利用者に見える結果に**連携先（相手のシステム）が受け取る・返す値と形**（API・イベントの契約、値の綴り、URL・パス、ID・URN・番号の体系、データの形）を含めると名指し、それを共有の Q&A 表に起票するとする（回答は相手に確かめた利用者——`tree.md` の連携先と同じ） | 5 の問いが画面・通知・業務の判定だけを挙げたまま | 5 に範囲を書く | 文書を読む（関門） |
| 2 | 決める順は「最初に当たった区分にする」ので、**連携先が受け取る値と形が 4（手段か）で先に止まらない** | 4 で「手段」→ 実装に渡す・内部 | 4 に「手段ではない（5 で見る）」と書く。縦の線の「外部との約束」と食い違わない | 文書を読む（関門） |
| 3 | 振り分けの表の「共有の Q&A 表に起票する」の行が同じ範囲を名指す | 表の行が「規約・契約に関わるもの」だけ | 表の行に書く | 文書を読む（関門） |
| 4 | 迷う例に、連携先にだけ見える契約の値を共有に振る例がある（Issue の退けた理由「綴りの細部」「仕様が結果を決めている」「環境が https だけ」の形に当たる例） | 例が無い | 2 行足す | 文書を読む（関門） |
| 5 | Domain Checker が内部の行を確かめる問いに同じ範囲が入っている——`domain-checker.md` の「内部の Q&A 表に置いた判断」の問い、`spec-exit.md` の条件 5 と「内部の表の行を確かめる」 | 問いの括弧が旧いまま | 3 箇所に書く | 文書を読む（関門）＋ grep |
| 6 | 「利用者に見える結果」の中身を括弧で並べる写しが、原本と食い違わない——旧い括弧「（画面・通知・業務の判定）」だけの写しが `plugins/spec-loop/` に残らない。判定役の振り分けの案と費用の項も同じ | 写しの直し漏れ（`operations.md`・`qa-csv.md`・`red-team.md`・`formal-checker.md`・`domain-checker.md`・`tree.md`） | 全部の写しに 1 句を足す | `grep -rn "画面・通知・業務の判定）" plugins/spec-loop` で旧い形が 0 件（関門が独立に引く） |
| 7 | `tree.md` の用語集の「型・API の英語名は表に書かない——利用者に見える結果を変えない実現の手段」が、新しい線（連携先が受け取る項目名は結果）と食い違わない | 用語集の項が「API の英語名」を一律に手段と言う | 連携先が受け取る名前は別と書く | 文書を読む（関門） |
| 8 | 版が 3 種揃って 0.155.0（`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md`） | 上げ漏れ | 全部上げる | `check-plugin-versions.py`・`check-version-bump.py`（check-all に含む） |
| 9 | 歯止めを全部回して緑（`check-all.py`）、PR 側の CI が緑 | 指し先の誤り（`check-skill-pointers.py`）・件数の写し（`check-duplicate-counts.py`）・太字（`check-bold-flanking.py`）など | run-serial 越しに check-all、PR の後に `gh pr checks` | check-all の出力・`gh pr checks` |
| 10 | 必須要件の掛け算——受入基準を Verifier と `/code-review` の両方に、1 パス目と 2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら 2 つ） | 片方・片パスにだけ渡す | 委譲文に毎回入れる | 関門の記録 |

この環境で証明できないもの（未証明）: **振り分けの線を変えたことで、実案件の仕様レビューで連携先の契約が最初の回から共有に振られるか**——判定役（LLM）の振る舞いで、実案件の正本と回を重ねないと測れない。人間のレビューに回す。

## 未解決の判断・確認待ち

- なし（Issue の提案のとおりに入れる）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1875-integration-contract-shared`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1875`・起点 `97c62cf3`・base の参照 `origin/main`（`refs/remotes/origin/HEAD`）・base の SHA `97c62cf3561848a62782d516481426c8386d5218`
- 割り目（手順 4）: 割らない（cruise の周）
- 関門: まだ
- 交絡を潰した手順: 実験なし

```dev-loop-gates
周の base: 97c62cf3561848a62782d516481426c8386d5218
```

## 既知の限界・決着済みの論点

- `spec-ir.md` の「入口と観測点を置いてよい範囲」は変えない（変更範囲の「触らない」）。
- `spec-exit.md` の仕様チェックリストの「呼ぶ側の分岐」の行の括弧「（画面・通知・業務の判定）」は変えない——振り分けの定義ではなく、分岐ごとに**利用者に何を見せるか**を書かせる項目で、連携先の契約の振り分けとは別。受入基準 6 の grep はこの 1 行を除いて 0 件を見る。

## 経験の還元（手順 8）

- この周の起票: 0 件（周の中で起票する候補は無い——不在の周で、確認の Issue は親が立てる）
