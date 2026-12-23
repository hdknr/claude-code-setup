# Issue #2088: scaffold: 版の中の差分を Issue の状態で振り分け、作り直しか変更の Issue の案を出す（#1963 の 5）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.191.0 → 0.192.0。差の振り分けの追加——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前の取り込みと上げ直しは親がする。
- 前の周（#2085・#2086・#2087）からの引き継ぎ: 旗名・印は #2086（`--since`・`spec-since.py` の JSON）と #2087（`spec-loop-feature`・`spec-loop-hand`・`hit_kind`）を読み込んで使う。手で起こした Issue があるときの `modify`・`remove` の振り分け（確認の Issue #2118）は、
  この周の `rebuild`・`change` が受け持つ（手で起こした Issue は機能の印で引く）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/spec-triage.py`（新規）— 振り分けの本体
- `plugins/spec-loop/scripts/scaffold.py` — `--since` に `--issues`・`--prs`・`--ledger` を足す（読むだけのモードを本体に渡す）・docstring
- `plugins/spec-loop/references/handoff-issue.md` — 「差分の振り分け（--since と --issues）」
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 草案の後の使いどころ
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-spec-triage.py`（新規）— 試料と変異
- `scripts/check-all.py` — 新しい回帰テストの登録
- `.github/workflows/plugins.yml` — 新しい回帰テストの登録
- `CLAUDE.md` — 新しいスクリプトとテストの一覧
- `docs/plans/issue-2088.md` — この計画

触らない:

- 既定の流れ（旗なし）の出力・`spec-since.py`・`rebuild-scope.py`・dev-loop プラグイン（`ledger.py` に新しい口は足さない。下の判断 3）
- Issue の登録・本文の上書き・Issue を閉じること（利用者が決める。案を出すだけ）
- 作り直し（`rebuild`）の本文の生成（scaffold が作る本文。手で起こした Issue には生成器が使えないことがある）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（状態の決め方は決定的な試料と変異で見る）
差分テスト: なし。理由: `scaffold.py` の変更は旗の分岐（`--issues`・`--prs`・`--ledger`）と docstring だけで、旗の無い周の本文・索引の生成は 1 行も変えない（既存の `test-scaffold*.py` の全試料が見る）。

周の大きさ: 1 つの決まり（差の振り分け）を実装・文書・試料に写す周。同じ規範を述べる箇所は `handoff-issue.md`・`spec-triage.py` の docstring・`scaffold.py` の docstring・`scaffold/SKILL.md`・`CLAUDE.md` の 5 つ。分けない理由: 実装と文書が食い違うため。

生成物: `skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` の測定値で、この周は触らない。図の書き出しは無い。生成物なし。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（入口）——`spec-triage.py` の直の呼び出しと、`scaffold.py --since --issues`。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 差のある機能（と、回答が変わった Q&A を根拠にする機能）が、同じ機能の Issue の状態で振り分く: 着手前 `rebuild`・周の途中 `change-after-cycle`・マージ済み `change`・Issue 無し `register`。撤去は `withdraw`・次の変更・撤去の変更の案・`none` | 試料（本物の git リポジトリと gh の出力の JSON） |
| 2 | 状態は周の途中を先に読み、台帳・PR（`Fixes`・`Closes`・`Resolves`・`Refs`・`closingIssuesReferences`）・Issue の開閉で決める。複数の Issue は番号の最も大きいもの。確認の Issue・`NOT_PLANNED` で閉じたものは数えない。機能の印は手で起こした Issue・草案・scaffold の本文のどれでも読む | 試料と変異 |
| 3 | 変更の Issue の案は機能の印と手で起こした印（`--to` の SHA）を持ち、handoff の印を持たない。作業ツリーが `--to` なら印を付けず commit してからと書く。撤去の変更の案は機能の撤去とテストを消す受入基準を持つ | 試料 |
| 4 | 機能単位で突き合わせられないもの（分かれた・まとまった・題が変わった）は振り分けず名指しして 3。基準コミットが既に `--to` の Issue は `none` | 試料 |
| 5 | 入力の形の違い・git の誤りは 2。読むだけ（Issue も本文も台帳も書かず、`gh` も呼ばない）。`scaffold.py` は `--issues` を `--since` と、`--prs`・`--ledger` を `--issues` と一緒にだけ受け、ほかのモードとは組めない（2） | 試料 |
| 6 | cruise の台帳に入れる口は既存の `ledger.py add --deps --origin` で足りる（作り直しは行が既にあり、変更の Issue は足せる）。文書に書き、新しい口を足さない | 文面（`handoff-issue.md`） |
| 7 | 文書（`handoff-issue.md`・`scaffold/SKILL.md`・docstring・`CLAUDE.md`）が実装と食い違わない。今の既定の流れ（旗なし）は変わらない | 文面と既存の `test-scaffold*.py`・`test-spec-since.py` |
| 8 | 版が 3 か所で揃い、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 未証明: 実リポジトリの `gh issue list`・`gh pr list` の出力の形（試料は書式の説明にある `gh` の JSON の鍵を真似た）と、手で起こした Issue と旗で作った Issue が混ざる実案件での運用。

## 既知の限界・決着済みの論点

- 台帳が無ければ Issue と PR だけで状態を決める（台帳のほうが新しいことがある。cruise で回すなら `--ledger` を渡す）。採った。
- 同じ機能に複数の Issue があれば最新の 1 件で決める（古い Issue の状態は `issues` に並べる）。採った。
- 変更の Issue を立てる・台帳に足す・本文を上書きすることはしない（案を出すだけ）。採った。
- `rebuild` の本文は scaffold が作る本文で、このスクリプトは作らない。採った。

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決めた（確認の Issue は下の表。閉じない・閉じる語で指さない）:

| # | 決めたこと（推奨） | 確認の Issue |
| --- | --- | --- |
| 1 | 入口は `scaffold.py --since --issues`（本体は読むだけの `spec-triage.py`）。変更の Issue の本文の案（手で起こす形）は出し、作り直しの本文は出さない | #2120 |
| 2 | 状態は台帳・PR・Issue の開閉を合わせ、周の途中を先に読む。複数の Issue は番号の最も大きいもの | #2121 |
| 3 | 台帳に新しい口を足さず、既存の `ledger.py add --deps --origin` を使う | #2122 |

### 1 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| V1・C3 | Verifier・/code-review | `DUPLICATE` で閉じた Issue をマージ済みと読む。台帳の `dropped` の扱いが文書に無い | 採る（直す） | `NOT_PLANNED`・`DUPLICATE` を数えない。`dropped` を docstring・handoff-issue.md に書いた。試料と変異 |
| V2 | Verifier | 入力のキー（`state`・閉じた Issue の `stateReason`・PR の `state`）が欠けても 2 にならず誤った振り分けになる | 採る（直す） | 欠ければ 2。試料と変異 |
| V3 | Verifier | 中間表現が無い（`no-ir`）で 3 でも、回答だけが変わった機能を振り分ける | 採る（直す） | `no-ir` があれば振り分けない。試料と変異 |
| V4・V10 | Verifier | `scaffold.py` の省略形の旗（`--pr`・`--i`）が新しい旗と曖昧になる | 採る（直す） | `allow_abbrev=False`（省略形の旗は元から文書に無い。副作用: 他の省略形も効かなくなる）。PR 本文に書く |
| V5 | Verifier | 台帳の `gate`・`Closes`・scaffold の本文の基準・`dropped`・新しい順の一覧を判別する試料が無い | 採る（直す） | 試料と変異を足した |
| V6 | Verifier | `dropped` が文書に無い | 採る（直す） | V1 と同じ |
| V7・C1 | Verifier・/code-review | 手で起こした本文（変更の Issue の案から立てたものを含む）を `rebuild` と読んで scaffold の本文で上書きさせる | 採る（直す） | 注記を足した（手で直すか上書きするかは利用者が決める）。試料と変異 |
| V9 | Verifier | 案の 1 行目が cruise の印の頭 `<!-- dev-loop: ` を使う | 採る（直す） | `<!-- spec-triage: … -->` にした。試料と変異 |
| C5 | /code-review | 撤去の案に「変わらないケースは回帰」が残り矛盾 | 採る（直す） | 撤去では書かない。試料と変異 |
| C6 | /code-review | JSON の `issues[].state` と `issue_state` が docstring に無い | 採る（直す） | docstring に書いた |
| C2 | /code-review | `--limit 1000` を超えた Issue は見えない | 記録だけ | docstring の「守らないこと」に書いた（実リポジトリの運用の限界。警告は足さない） |
| C4 | /code-review | PR 本文の `fix`・`refs` の散文が状態を決めうる | 記録だけ | 文書の読み方（キーワードの後の `#N`）のとおり。散文の誤読は作り話に近い |
| V8 | Verifier | 他のリポジトリの Issue を指す `closingIssuesReferences` を同じ番号に数える | 記録だけ | 入力は 1 つのリポジトリの一覧を前提にする（`--prs` も同じリポジトリで取る） |

### 2 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| R1 | Verifier 2 | 撤去のマージ済みの note・文書に「変わらないケースは回帰」が残る | 採る（直す） | note・docstring・handoff-issue.md を直した。試料と変異 |
| R2 | Verifier 2 | 手で起こした本文の注記・no-ir・キー欠け・dropped・省略形が文書に無い | 採る（直す） | handoff-issue.md と docstring に書いた |
| R4 | Verifier 2 | 直した先（gh の形の OPEN・閉じた PR・Resolves・省略形・撤去の note）を判別する試料が無い | 採る（直す） | 試料と変異を足した（草案・機能の印だけの種類の試料は記録だけ） |
| R3 | Verifier 2 | 台帳の `blocked` を周の途中と読み、着手前の `blocked` の行を `change-after-cycle` にする | 記録だけ | 文書に決めとして書いた（`blocked` は周の途中。実物で確かめるのは利用者）。2 つの意味を分ける材料が台帳に無い |
| R2-1 | /code-review 2 | PR 本文の `Refs #N` の散文が状態を決めうる | 記録だけ | 1 パス目の C4 と同じ |
| R2-2 | /code-review 2 | `--limit 1000` で切れると `register` になる | 記録だけ | 1 パス目の C2 と同じ（docstring に書いてある） |
| R2-3 | /code-review 2 | `allow_abbrev=False` が省略形の使い方を壊す | 記録だけ | 文書に書いた（省略形は文書に無い）。PR 本文に書く |
| R2-4 | /code-review 2 | 作業ツリーで作った本文の基準が `--to` と一致せず `none` にならない | 記録だけ | `none` は基準が `--to` の SHA と等しいときだけ（文書のとおり）。祖先判定は足さない |
| R2-5 | /code-review 2 | まとめた本文の手で起こした印が機能ごとでない | 記録だけ | 手で起こした本文は 1 機能 1 件が前提（#2087 の印の決まり） |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2088-spec-triage`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2088`・起点 `origin/main`・base `3aefe053c78da886ee29fa3302d1e69ad309c832`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- 確認の Issue（仕様の穴の推奨）: #2120・#2121・#2122。

### 狭いパスの指摘（直さず人間に渡す）

報告: `/private/tmp/claude-503/s2088/gate-2088-narrow-1-20261223T1000Z.md`。2 パス目の直し（`2cb8f429` から `d25a42c1`）に新しい不具合・退行は無い（反証 4。弱い 1・軽微 3）。

- 台帳の `blocked` を周の途中と読む決めを判別する試料が無い（`IN_CYCLE_LEDGER` から外す変異が生き残る）。文書には決めとして書いてある。人に渡す。
- `handoff-issue.md` のマージ済みの行の括弧が、撤去にも回帰の文が掛かるように読める。人に渡す。
- 同じ箇条に「数えない」の行が 2 回ある。人に渡す。
- 同梱の変異「OPEN の空の stateReason を拒む」が全試料を赤にする（結論は変わらない）。人に渡す。

```dev-loop-gates
周の base: 3aefe053c78da886ee29fa3302d1e69ad309c832
関門: Verifier 1 cd97f737f1c5410bedc8dfbf849fd8216e62bd8f 反証=10
関門: /code-review 1 cd97f737f1c5410bedc8dfbf849fd8216e62bd8f 指摘=6
関門: Verifier 2 2cb8f4290c5f9438633dfae7878e377864cc59de 反証=4
関門: /code-review 2 2cb8f4290c5f9438633dfae7878e377864cc59de 指摘=5
関門: 狭いパス 2cb8f4290c5f9438633dfae7878e377864cc59de d25a42c13b8d993a9ad4e5224f27e25039cc6d06 反証=4
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。確認の Issue は仕様の穴の推奨の記録で、件数に数えない）
