# Issue #1808 — spec-loop: 対話でモックを確かめて直し、確かめが終わってから仕様レビューを回す「モックレビュー」を足す

**不在の周である**——cruise（親 Issue #1816）の子として回す。出所: `/dev-loop:cruise 1816 --absent` の起動（2026-12-03 再開）。
確かめた線（台帳 `issue-1816`。出所: 利用者の確認（起動時・2026-12-02T04:14:30Z、配布を見せて確かめた））:
直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ / 周の途中の課題 = 外に出す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）。実機確認の線は無い。
#1808 は spec-loop から来た Issue ではない（本文に `spec-loop-handoff` の印は無い）。依存先 #1814（PR #1821）・#1815（PR #1823）・#1813（PR #1843）はマージ済み（main `a868c547`）。

**範囲**: Issue のコメント（hdknr・2026-12-02）のとおり、この周の範囲は Issue の「1. 対話でモックを確かめる」と「3. 確かめが終わったら仕様レビューへ渡す」——モックレビューのスキル本体。
「2. モックで振る舞いが分かるようにする」は #1814・#1815・#1807 に分けてマージ済み。

直す線: 既定（出所: cruise の台帳の確かめた線）

## 変更範囲

触る:

- `plugins/spec-loop/skills/mock-review/SKILL.md` — 新しいスキル `/spec-loop:mock-review`
- `plugins/spec-loop/scripts/mock-review.py` — 記録の書き込みと検査・状態・確かめの間の変更・モックの生成の口（標準ライブラリと `git`）
- `plugins/spec-loop/references/tree.md` — ツリーに `mock-review/v<n>.csv` の行と、新しい節「モックレビューの記録」（決まりの原本）
- `plugins/spec-loop/skills/req-loop/SKILL.md` — 手順 5 に 1 項（確かめ中なら仕様レビューと scaffold を勧めない）と版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行（autopilot・feasibility・formal-baseline・proposal・scaffold・spec-review）
- `plugins/spec-loop/README.md` — スキルの数・中身の表の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版（0.151.0 → 0.152.0）と description（mock-review を 1 句）
- `.claude-plugin/marketplace.json` — 版と description（plugin.json と同じ値）
- `scripts/test-mock-review.py` — 新しいテスト（変異テストを含む）
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの CI のステップ
- `CLAUDE.md` — spec-loop の項にスキル・スクリプト・テストの行（指すだけ）
- `docs/plans/issue-1808.md` — この計画

触らない:

- screen-spec——置き場所は spec-loop に決めた（下の「仕様の穴」）。モックは screen-spec の `build-mock.py` を子のプロセスで呼ぶだけで、screen-spec のファイルは変えない
- `review-meeting.py` と「レビュー会の記録」の決まり——会議の形は今のまま。モックレビューは別の記録を持つ
- spec-review・scaffold・autopilot の止まり方——確かめ中でも止めない（下の「既知の限界」）。勧めないのは mock-review と req-loop の止まるときの案内
- `references/operations.md`（利用者向けの要約）——流れの要約に足すかは別の周

依存の追加・更新: なし

仕様の振る舞い: 対象外（このリポジトリに spec-loop の正本は無い）

複製の数: 決まりの本体は `references/tree.md` の「モックレビューの記録」の 1 箇所。`mock-review.py` の定数はその写しで、テストが突き合わせる。
スキルの手順は `SKILL.md` の 1 箇所。README・CLAUDE.md・description は指すだけの 1 句。
分けない理由: ほかの箇所は指すだけで、列挙を持たない。

## 決めたこと

### 仕様の穴（推奨で決めて起票——確認の Issue）

**スキルの置き場所**——Issue のコメントが「周で決める」とし、利用者が呼ぶスキルの名前（`/spec-loop:mock-review` か `/screen-spec:…`）と、どのプラグインを入れれば使えるかに関わるので、仕様の穴として推奨で決め、確認の Issue に残す。

- **推奨（採った値）**: spec-loop に置く（`/spec-loop:mock-review`）。モックは、画面の表があるときだけ screen-spec の `build-mock.py` を子のプロセスで呼んで作る（screen-spec の見つけ方は `screen-gate.py` を読み込む——写さない）。画面の表が無ければ手で書いたモック（`requirements/mocks/`）を開く。
- 理由:
  - 指摘の振り分けの 1 つが「Q&A に起票する」で、番号を振るのは spec-loop のループの仕事——screen-spec は「Q&A 表を書かない・番号を振らない」決まり（screen-spec の `references/spec-loop.md`）。screen-spec に置くと、起票だけ別のスキルに回すことになり、1 対 1 の対話の中で起票と回答の反映を続けられない。
  - 「確かめの途中で仕様レビューと scaffold を勧めない」は spec-loop のループの順番の決まりで、spec-loop の中で持つほうが他のループ（req-loop）と揃う。
  - spec-loop は screen-spec に依存しない決まりは、画面の関門（`screen-gate.py`）と同じ形——画面の表があるときだけ子のプロセスで呼ぶ——で守れる。画面の表の無い正本でも使える（手で書いたモック）。
- 捨てた案: screen-spec に置く（Issue のコメントの案）——上の 1 つ目。起票の候補だけを記録して req-loop に起票させる形は、利用者が答えた質問を同じ対話で反映できない。

### 周で決める内部の名前（spec-gap.md の「何が仕様の穴か」のとおり、穴でなく計画に書く）

- **記録の置き場所**: 正本の根の直下の `mock-review/v<n>.csv`（版の外。commit する。サインオフで比べない）——`spec-review/v<n>.csv` と同じ扱い。
- **記録の列**: `種類,日付,対象,指摘,振り分け,記録`。種類は `開始`・`指摘`・`終了`。振り分けは `モックだけ直す`・`起票`・`見た目`。
  `開始`・`終了` の `記録` はその時点のコミット（40 桁の SHA）。`モックだけ直す` の `記録` は直した場所（空にしない）、`起票` の `記録` は起票した共有の Q&A の番号（重ね合わせた全体に在る）、`見た目` の `記録` は任意。
- **確かめ中**: 最後の `開始` の後に `終了` が無いこと。
- **確かめの間の変更**: 最後の `開始` のコミットから、`終了` のコミット（確かめ中なら作業ツリー）までの、正本のディレクトリの下の変えたファイルと、確かめを始めた版から作業中の版までの `spec/` のテストケースの番号の足した・変えた・消した——記録から機械で決める（`mock-review.py changes`。`finish` が出す）。
- **終える前に commit を求める**: `finish` は正本のディレクトリに commit していない変更があれば終えない（終了のコミットが確かめの間の変更を全部持つように）。
- **起票元**: `要求確定（モックレビュー <日付>）`（印 `Q-R-`。req-loop の起票と同じ番号の振り方）。

## デプロイ経路

main へのマージで、プラグインの配布（カタログ・link-skills の利用者）と GitHub Pages の再ビルド（マージの反映の宣言は `ドキュメントとプラグインの配布`）。

## 版の上げ方

spec-loop を minor で上げる（0.151.0 → 0.152.0。スキルの追加。0.x なので壊れる変更も minor）——`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md`（8 本——足す `mock-review` を含む）の 2 行。
マージの直前に main が進んでいたら、main の先端の spec-loop の版から minor で 1 つ上げた値にする（cruise の `references/parallel.md` の「版とマージの順」）。

## 受入基準（不変条件 × 経路）

入口: `mock-review.py` の口（`start`・`add`・`status`・`check`・`changes`・`finish`・`mock`）と、記録を手で書き換える経路（Excel で開く・行を消す・順を入れ替える）、スキル `mock-review` の手順、req-loop の止まるときの案内。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| M1 | 利用者の指摘は、`モックだけ直す`・`起票`・`見た目` のどれか 1 つに振り分けて記録に 1 行で残る。ほかの振り分け・空の指摘・`モックだけ直す` の空の記録・`起票` の番号の無い記録・表に無い番号・内部の層の番号は残らない（1） | `add`・手で書いた記録（`check`・`status`・`finish` が読む） | `add` は書く前に記録全体を検査し、通らなければ書かない。テストの試料と変異 |
| M2 | 記録の順の決まり——`指摘` は確かめ中にだけ、`開始` は確かめ中でないときだけ、`終了` は確かめ中にだけ。`開始`・`終了` の記録はその正本の git に在るコミット | `start` の 2 度押し・確かめ中でない `add`・`finish`・手で書いた順・存在しないコミット | 同上 |
| M3 | 確かめ中かが `status` の終了コードで分かる（確かめ中 3・そうでない 0・記録が決まりに反する 1・判定できない 2）。確かめ中の出力は、仕様レビューと scaffold をまだ勧めないと言う。確かめ中に作業中の版が進んでも確かめ中のまま | 記録が無い・空の記録のファイル・終えた・再開した（2 度目の `開始`）・確かめ中に次の版のディレクトリを作る・確かめ中の記録が 2 つ | `status`。テスト |
| M4 | 確かめの間に正本のディレクトリの下で足した・変えた・消したファイルと、確かめを始めた版から作業中の版までの `spec/` のテストケースの番号の足した・変えた・消したが、`finish`（と `changes`）の出力に仕様レビューの対象として出る。開始より前の変更・正本のディレクトリの外は出ない | commit した変更・commit していない変更と追跡していないファイル（`changes`）・名前を変えた正本のディレクトリ（`正本のディレクトリ:` の行）・確かめ中に次の版のディレクトリを作る・前の版の記録で起票した Q&A の行を後の版で消す | `git diff` を開始のコミットから取る。テスト（一時の git リポジトリ） |
| M5 | `start`・`finish` は正本のディレクトリに commit していない変更があれば行を書かずに 1（開始より前の変更を確かめの間の変更に混ぜない） | 未 commit の変更・追跡していないファイル | `git status --porcelain`。テスト |
| M6 | `mock` は、画面の表があれば screen-spec の `build-mock.py` を確かめ中なら開始のコミットを `--since` に渡して呼び、その終了コードを返す。画面の表が無ければ 3（screen-spec を探さない）、見つからなければ 4。screen-spec を読み込まない | 画面の表の有無・確かめ中か・名指した screen-spec でないもの | `screen-gate.py` の見つけ方を読み込む。テスト（偽の screen-spec） |
| M7 | 書くのは記録のファイルだけ（`start`・`add`・`finish`）。`status`・`check`・`changes`・`mock`（モックの出力は `build-mock.py` が書く）は正本を書かない。Q&A 表を書かない | 全部の口 | テストで前後のファイルを比べる |
| M8 | スキルは確かめの途中で仕様レビューと scaffold を勧めず、利用者が「確かめが終わった」と言って `finish` が通ったときだけ、記録した変更を示して仕様レビューを案内する。req-loop の止まるときの案内も、確かめ中なら仕様レビューと scaffold を勧めない | スキルの止まるとき・終えるとき・req-loop の手順 5 | `SKILL.md` の文面（関門が読む） |
| M9 | スキルは、利用者に見える結果が決まっていない指摘を推奨つきで共有の Q&A 表に起票し（req-loop の手順 3 と同じ書き方）、仕様・画面の表に未決定の印（番号つき）を付け、回答をもらったら仕様とモックの両方に反映する（req-loop の手順 2 と同じ決まり）。見た目は範囲の外として記録だけにする。回答を推測で埋めない | スキルの手順 | `SKILL.md` の文面（関門が読む） |
| M10 | 本体の定数（置き場所・列・種類・振り分け・起票元の詳細）が `references/tree.md` の「モックレビューの記録」と一致し、崩すと落ちる | references の書き換え | テストの突き合わせと崩し |
| M11 | 版が 3 種類で 0.152.0・description が JSON の 2 箇所で一致・指し先が実在する・新しいテストが `check-all.py` と CI に登録されている・description の共変（新しいスキルだけ要約が変わるので `Skip-description-sync:` の trailer） | `check-plugin-versions.py`・`check-version-bump.py`・`check-skill-pointers.py`・`check-description-sync.py`・`test-check-all.py` | `check-all.py` |
| X1 | 必須の掛け算: 受入基準を Verifier と `/code-review` の両方 × 1・2 パス目に渡す | — | 再開点で記録 |

**証明できないもの（未証明）**: スキルの対話（M8・M9）が実際の利用者との対話でそのとおりに振る舞うか——スキルの文面は関門が読むだけで、`claude` を起こして回す Eval はこの周では作らない（spec-loop の Eval は差分モードの 4 ケースだけ）。

**生成物**: 生成物なし（`SKILL.md` の測定値（設計 §8.2）は dev-loop の `SKILL.md` だけを測るので動かない——`skill-metrics.py --check` で確かめる。図の書き出しは無し）。

プロパティテスト: なし（入力は記録の行の並びで、決まりは「種類 × 確かめ中か」と「振り分け × 記録の形」の有限の組で、境目の例で尽くせる）

差分テスト: なし（振る舞いを変えない受入基準は無い——新しいスキルとスクリプトを足すだけで、req-loop は止まるときの案内に 1 項を足す）

## 関門の指摘と採否

### 1 パス目（Verifier 反証 2 件・/code-review 指摘 6 件。終点 `b871ea5c`）

/code-review の体は Skill の `code-review` を起こしたが、そのフォークが範囲を外れて main の直前のコミット（#1813）を見ていた——体がそれに気づいて捨て、渡した範囲（`a868c547..b871ea5c`。18 ファイル）を自分で読んで当てた結果を報告した。数えるのはその報告の 6 件（範囲の外の 3 件は数えない。#1813 の後追いの材料として親に渡す）。

| 出所 | 指摘 | 採否 | 理由・直したこと |
| --- | --- | --- | --- |
| Verifier V1・/code-review R3 | 開始の時点に commit していない変更が、確かめの間の変更に出る（M4） | 直す | `start` も正本のディレクトリの未 commit の変更で 1（`finish` と同じ `uncommitted`）。試料 `start_dirty`・変異 1 |
| Verifier V2・/code-review R4 | 0 バイトの既存の記録に `start` すると見出しの無い記録を書く | 直す | 空のファイルも見出しから書く。試料 `empty_record`・変異 1 |
| /code-review R1 | `check-description-sync.py` が落ちる（trailer が無い） | 直す | 直しのコミットに `Skip-description-sync:` を置く。M11 の経路にも足した |
| /code-review R2 | 確かめ中に次の版のディレクトリを作ると、開いた確かめを見失う（status が 0） | 直す | 前の版の記録に確かめ中のものがあれば終えるまでそちらを使い、確かめ中が 2 つなら 1。試料 `next_version`・変異 2。tree.md に 1 行 |
| /code-review R5 | `mock` の 4 が 2 つの意味を持つ | 直す | SKILL の手順 2 の 4 の文言に「生成器が spec-loop を読めずに止めた」を足す |
| /code-review R6 | 正本の根が git のトップレベルでないとき、出すパスの形がそろわない | 直す | `git diff --relative`。試料 `subdir`・変異 1 |
| check-all（関門でない） | `check-plan-counts.py`: 件数の行が無い | 直す | 下の「経験の還元」に件数の行を置いた |

- 効いた行: V-01
- 効いた行: V-03
- 効いた行: R-02
- 効いた行: R-04

### 2 パス目（Verifier 反証 2 件・/code-review 指摘 3 件。終点 `63b3c642`）

/code-review の体は Skill を起こさず、渡した範囲（`a868c547..63b3c642`。18 ファイル）と直しの差分（`b871ea5c..63b3c642`）を自分で読んだ。

| 出所 | 指摘 | 採否 | 理由・直したこと |
| --- | --- | --- | --- |
| Verifier D1・/code-review R2-1 | 1 パス目の直しで、終えた前の版の記録まで今の全体と git に照らすようになり、後の版で Q&A の行を消すと全部の口が 1 で止まる（回帰） | 直す | 前の版の記録は確かめ中か（開始・終了の並び）だけを見て、検査は使う記録だけにかける。試料 `removed_later`・変異 2 |
| Verifier D2・/code-review R2-2 | 確かめ中に作業中の版が進むと、始めた版の `spec/` のテストケースの変更を落とす（M4） | 直す | 確かめを始めた版から作業中の版までの `spec/` を数える。`next_version` に足した・変異 1。既知の限界の理由も直した |
| /code-review R2-3・Verifier の自作変異（`.strip()` を外して緑） | 空の記録の扱いが 0 バイトにしか効かない（改行だけなら 1、BOM だけなら BOM を落とす） | 直す | 空白と改行だけのファイルは記録が無いのと同じに読み、見出しから書くときに BOM を保つ。`empty_record` を 4 つの形に・変異 2 |
| Verifier の自作変異（終えた後も追跡していないファイルを足す変異が緑） | 終えた後の `changes` に追跡していないファイルを足しても試料が落ちない | 記録だけ | 終えるときは `finish` が未 commit の変更で断るので、終えた後の `changes` で追跡していないファイルが出るのは、終えた後に利用者が新しいファイルを置いたときだけで、表示が 1 行増える側の誤り。実際の利用でまず起きない形（終えた後に `changes` を呼ぶのは対象を見直すときで、そのとき新しいファイルを置いていない） |

- 効いた行: V-05
- 効いた行: R-04

## 未解決の判断・確認待ち事項

- スキルの置き場所（上の「仕様の穴」）——確認の Issue（番号は下の再開点）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1808-mock-review`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1808`・起点 `a868c547`・base `a868c547ceaae474c8e24b8e8bc14fb6af3eb4ef`（参照 `origin/main`）
- 割り目（手順 4）: 割らない（cruise の周）
- 実験なし（着手時）
- 1 パス目: Verifier（sonnet）反証 2・/code-review 指摘 6（終点 `b871ea5c`）。check-all（run-serial 越し）: 128 本中 2 本落ち（`check-plan-counts.py`・`check-description-sync.py`。どちらも上の表で直す）
- 1 パス目の指摘対応の起点は `b871ea5c`（終点 `63b3c642`）。check-all（`63b3c642`）: 0（128 本中 48 本 CACHED）
- 2 パス目: Verifier 反証 2・/code-review 指摘 3（終点 `63b3c642`）。2 パス目の指摘対応の起点: `63b3c642`

## 経験の還元（手順 8）

- この周の起票: 0 件

## 既知の限界・決着済みの論点

- **spec-review・scaffold・autopilot は、確かめ中でも止めない**——Issue の受入基準は「勧めない」で、利用者が直に呼んだときに止めるかは求めていない。勧めないのは mock-review と req-loop の止まるときの案内。
- **確かめの間の変更のテストケースは、確かめを始めた版から作業中の版までの `spec/` だけを見る**——それより前の版は凍結（リリース済み）か始める前からの版で、確かめの間に直すのは始めた時点の作業中の版とその後の版である。
- **前の版の記録は確かめ中か（開始・終了の並び）だけを見て、番号やコミットを照らし直さない**——終えた記録をいまの全体に照らすと、後の版で Q&A の行を消しただけで全部の口が止まる（2 パス目の指摘）。
