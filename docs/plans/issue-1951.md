# Issue #1951: spec-loop / dev-loop: 形式検査の環境の仮定（原子性・並行の数など）が scaffold の Issue に渡らず、実装が仮定を守るかを誰も見ない

- cruise の周（親 #1957）。**不在の周**——出所: `/dev-loop:cruise 1957 --absent` の起動（2026-12-14T01:20Z）。台帳の確かめた線:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = 止まる
  - マージ = 関門を通ればマージ（配布を見せて確かめた。マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（古い値）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: spec-loop を minor（0.174.0 → 0.175.0。記録の任意の項目・機能の任意のキー・本文の小見出しの追加——既存の入力の生成物は同じバイト）、dev-loop を minor（2.34.1 → 2.35.0。`spec-gap.md` に節を足す——手順の追加）。
  marketplace・plugin.json・各プラグインの全 `SKILL.md` の 2 行。マージ直前に main が進んでいたら main の先端の版から上げ直す。

## Issue の 3 項目の扱い

1. **Formal Checker の報告と記録で、環境の仮定を `置いた前提` と分ける**——報告に列 `環境の仮定`（`formal-checker.md`）、記録の任意の項目 `環境の仮定`（`tree.md`・`formal-baseline.py` の `ITEMS`・`parse_assumptions`）。
   種類は `原子性`・`並行の数`・`失敗のしかた`・`順序` の 4 つ。`formal-tlc.md` の「行為をまとめたら原子的なこと」は `原子性` に書く。spec-review の記録の書き方に足す。
2. **`scaffold.py` が環境の仮定を Issue の本文に写す**——機能の任意のキー `formal`（対象の名前の配列。トレースのケースの `formal` も数える）が指す対象の記録から、
   `## 受入基準` の中の小見出し `### 環境の仮定（形式検査が前提にしたこと）` に写す。`formal` を書かない中間表現の生成物は前と同じバイト（書いて仮定の無い対象だけを指す機能は、小見出しが出ず、機能の指紋の行だけが違う）。
3. **dev-loop の `spec-gap.md` に環境の仮定の節（受入基準として扱う・証明できなければ未証明か BLOCKED）を足し、`test-scaffold.py` が小見出しの写しを突き合わせる。**

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた）

- **穴 1: 機能と形式検査の対象をどう結ぶか。** Issue は「機能が対応する形式検査のモデルの環境の仮定を本文に写す」とだけ書き、結び方を決めていない。
  - 選択肢: (a) 中間表現の機能の任意のキー `formal`（対象の名前の配列。トレースのケースの対象も数える）で明示する ／ (b) 機能の `source` の仕様と対象の記録の性質の根拠（`ファイル:行`）の一致から機械で引く ／ (c) 対象ごとに全部の機能に写す
  - **決めた値: (a)**。理由: どの対象がどの機能に効くかは書き起こす側の判断で、(b) は仕様の行の一致が機能の範囲と合わない・(c) は関係の無い機能に未証明を撒く。(a) なら `trace.formal` と同じ流儀で、機械は記録の在ることと形だけを見る。
  - 確認の Issue: #1977

## 変更範囲

触る:

- `plugins/spec-loop/agents/formal-checker.md` — 報告の列 `環境の仮定`（目安 8,000 字以内）
- `plugins/spec-loop/references/formal-tlc.md` — 原子性の書き先
- `plugins/spec-loop/references/formal-calls.md` — 前回の仮定の確かめ直し
- `plugins/spec-loop/references/tree.md` — 記録の項目 `環境の仮定` と節「環境の仮定」
- `plugins/spec-loop/references/spec-ir.md` — `formal` のキー
- `plugins/spec-loop/references/handoff-issue.md` — 小見出し
- `plugins/spec-loop/skills/spec-review/SKILL.md` — 記録に写す行・委譲の引用文
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 機能の `formal` を書く指示（と版の 2 行）
- `plugins/spec-loop/scripts/formal-baseline.py` — `環境の仮定` の形（`parse_assumptions`・`parse_records`）
- `plugins/spec-loop/scripts/scaffold.py` — `formal` のキー・検査・本文の小見出し
- `plugins/dev-loop/skills/dev-loop/references/spec-gap.md` — 「環境の仮定」の節
- `scripts/test-formal-baseline.py` — 試料・変異
- `scripts/test-scaffold.py` — 試料・陽性対照・変異・写しの突き合わせ
- `CLAUDE.md` — formal-baseline・scaffold の行
- `docs/plugins/spec-loop.md` — 公開ページの記録の項目と引き継ぎの文
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `docs/plugins/dev-loop-design.md` — `skill-metrics.py` の生成ブロック（版の行を動かす）
- `docs/plans/issue-1951.md` — この計画

触らない:

- `plugins/spec-loop/scripts/check-formal-rerun.py`・`formal-statechart.py`・`intake-code.py`——記録の読み方は `formal-baseline.py` を読み込むだけで、任意の項目を足しても動きは変わらない
- dev-loop の `SKILL.md` の本文——節を足さず（小見出し）、版の 2 行だけ
- `SECTIONS`（本文の節は 7 つのまま）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「環境の仮定」の小見出しを述べる箇所は `scaffold.py`・`handoff-issue.md`・`spec-gap.md`（`test-scaffold.py` が 2 つの文書と突き合わせる）。記録の項目は `formal-baseline.py`・`tree.md`（`test-formal-baseline.py` が突き合わせる）。
分けない理由: 3 項目とも同じ流れ（判定役が書く → 記録 → scaffold が写す → dev-loop が読む）で、項目 1 の項目名・種類を項目 2・3 が読む——分けると同じ試料と文書を 2 回直す。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——(a) Formal Checker が報告に書く、(b) spec-review・formal-baseline が記録に写す、(c) `scaffold.py` が本文に写す（書く生成・`--dry-run`・`--check`・`--red-check`・`--bundle`）、(d) dev-loop が本文を読む。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | Formal Checker の報告と記録で、環境の仮定が `置いた前提` と区別できる（別の列・別の項目。種類の語彙つき） | (a)(b) | `formal-checker.md`・`tree.md`・`formal-baseline.py` の `ITEMS`（`test-formal-baseline.py` が `tree.md` の表と突き合わせる）。形の違反・行が無い・`なし` の試料 |
| 2 | `scaffold.py` は機能が指す対象の記録の `環境の仮定` を受入基準の中の小見出しに写す。トレースのケースの対象も数える。指していない機能には写さない | (c) | `test-scaffold.py` の試料（陽性対照: 仮定あり→小見出しが出る。陰性: `formal` なし・行なし・`なし`） |
| 3 | `formal` を書かない中間表現の生成物は前と同じバイト。`formal` を書いて仮定の無い対象（行が無い・`なし`）だけを指す機能は、小見出しを持たず、機能の指紋の行だけが違う | (c) | `test-scaffold.py`（既存の試料が全部通る・小見出しを書かない試料） |
| 4 | `formal` の形（名前の形・空・重複・記録が無い）と記録の `環境の仮定` の形の違反は 1 で止まり、何も書かない | (c) | `test-scaffold.py` の試料と変異 |
| 5 | v2 以降: `formal` を足した機能は変更（modify）として本文に仮定が写る | (c) | `test-scaffold.py` の v2 の試料 |
| 6 | dev-loop の `spec-gap.md` に環境の仮定の節があり、確かめる手段の決め方・証明できないものの扱い（未証明・BLOCKED）・弱めて書き換えないことを言う | (d) | 読み比べ |
| 7 | `test-scaffold.py` が小見出しの定数を `handoff-issue.md` と `spec-gap.md` に突き合わせる（写しを言い換えると落ちる） | — | `test-scaffold.py` の写しの突き合わせ（陽性対照つき） |
| 8 | 本体の「守る」の行と変異が数で 1 対 1 以上で、足した行の変異が殺せる | — | `test-formal-baseline.py`・`test-scaffold.py` |
| 9 | 判定役の定義が目安の字数に収まる | — | `test-agent-prose.py` |
| 10 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）:
- **本物の Formal Checker（LLM）が `環境の仮定` の列を実際に書き分けること**——判定役の起動はこの周では回さない（`test-agent-prose.py` は字数と指し先だけ）。次の spec-review を回した最初の周で、報告の `環境の仮定` の列が埋まるかを見る。
- **dev-loop の周が実際に `### 環境の仮定` の節を読んで未証明・BLOCKED に分けること**——規範の文面で、振る舞いの Eval は回していない。

生成物: なし（`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` の測定で、版の行だけ動く。書き直した）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——種類は有限の語彙、試料の表で足りる）

差分テスト: なし（「振る舞いを変えない」は受入基準 3 の「同じバイト」で、既存の試料が全部通ることで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 機能のオブジェクトの指紋は `formal` の名前だけで、記録の `環境の仮定` の中身は入らない | 限界として文書化（`spec-ir.md`） | 仮定だけが変わった版は機能の変更に数えない。開発に渡すには `formal` を書き直すか作り直しの Issue を起こす。記録を指紋に入れると、形式検査を回し直すたびに全機能が変更になる |
| 機能と対象を機械で引く | 採らなかった | 穴 1。明示の `formal` |
| 仮定ごとに別の Issue にする | 採らなかった | 受入基準の下の小見出し（`Red テストにしない受入基準` と同じ流儀）。1 機能 = 1 Issue を崩さない |
| 仮定の真偽を機械で見る | 守らない | 書くのは判定役・確かめるのは dev-loop の周 |

## 関門の採否

### 1 パス目（Verifier: 反証 6 件／/code-review: 指摘 8 件。どちらも a63cda4c に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| Verifier 1 F1 | formal ありで仮定の無い対象は「前と同じバイト」ではない（機能の指紋の行が違う）。テストも判別しない | 示せる（生成物の指紋の行の差） | 3 | 直す（文書・名前・試料の文言を「小見出しを書かない」に） |
| Verifier 1 F2・/code-review 1-3 | tree.md が「1 文にバッククォートを書かない」を言わない（`ENV_ENTRY` は拒む） | 示せる（バッククォートつきの文で None） | 1・2 | 直す（tree.md に足す） |
| Verifier 1 F3 | 足した守り 4 つが変異で殺せない | 示せる（変異が生き残った） | 8 | 一部直す（撤去の変異・2 行の記録の試料を足した）。残りは残課題 |
| Verifier 1 F4 | `\|` の二重エスケープ | 示せる（文面） | 無し | 残課題 |
| Verifier 1 F5・/code-review 1-4 | 記録に 2 行あると scaffold が黙って 1 行目を写す | 示せる | 4 | 直す（2 行は 1 で止める） |
| Verifier 1 F6 | 差分テストが無いのに受入基準 3 が「振る舞いを変えない」 | 示せない（本体は同じバイトを自分で確かめた） | 無し | 採らない（受入基準 3 の文言を直した） |
| /code-review 1-1 | scaffold の SKILL.md が機能の `formal` を書けと言わない | 示せる（文面） | 2 | 直す（SKILL.md に足す） |
| /code-review 1-2 | spec-review の委譲の引用文が「置いた前提」だけ | 示せる（文面） | 1 | 直す |
| /code-review 1-5 | 変異・REMOVE・bundle・check・重複・非 UTF-8 の試料が足りない | 一部示せる | 8 | 一部直す（REMOVE）。残りは残課題 |
| /code-review 1-6 | TLC の対象で `環境の仮定` を必須にしない | 示せない（運用の判断。`tree.md` は書くと言う） | 無し | 残課題 |
| /code-review 1-7 | formal-checker.md の字数合わせで無関係な行を削った | 示せる（文面） | 9 | 残課題（圧縮の指し先は 2 パス目で見たが残った） |
| /code-review 1-8 | CLAUDE.md の挿入位置 | 示せる | 無し | 直す |

### 2 パス目（Verifier: 反証 7 件／/code-review: 指摘 6 件。どちらも 5130694f に当てた）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| Verifier 2 F0 | 計画の「触る」が 1 行に `・` で並び、check-plan-scope.py が赤（15 ファイル） | 示せる（exit 1） | 無し（CI） | 直す（1 行 1 パスに） |
| Verifier 2 F1・F2・/code-review 2-1 | tree.md・scaffold のコメント・計画に「前と同じバイト」の言い切りが残る | 示せる | 3 | 直す |
| /code-review 2-4 | 公開ページと tree.md の check の一覧が環境の仮定に追随していない | 示せる（文面） | 1 | 直す |
| Verifier 2 F7 | scaffold/SKILL.md の指示が spec-ir.md の「二重に書かない」と矛盾・計画の触らない側を越えた | 示せる（文面） | 3 | 直す（重ねてよいと書く・計画を直す） |
| Verifier 2 F6・/code-review 2-2 | 2 行の記録の検査に登録した変異が無い | 示せる | 8 | 直す（変異を登録） |
| Verifier 2 F3・F4・F5・/code-review 2-2 | 対象が複数・同じ対象を 2 か所から指す・前置きの文の突き合わせの試料が無い | 示せる（自作の試料で赤） | 8 | 残課題 |
| /code-review 2-3 | 指紋に入るのは `formal` の名前だけで、仮定だけが変わった版は変更に数えない | 示せる（既知の限界。計画に決着済み） | 無し | 残課題（既知の限界の表） |
| /code-review 2-5 | 重複行の判定が問題文に項目名が含まれることに依る・`env_section` を 2 回呼ぶ | 示せない | 無し | 残課題 |
| Verifier 2 F8・/code-review 2-6 | formal-checker.md の字数合わせの削り | 示せる（文面） | 9 | 残課題 |

### 狭いパス（2 パス目の指摘対応 5130694f..f14118e4 に Verifier を 1 回。反証 3 件。直さず残課題）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 狭いパス R1 | `env_same_bytes` が「指紋の行だけが違う」を判別しない（足した行の変異が素通り） | 示せる（変異が生き残った） | 3・8 | 残課題 |
| 狭いパス R2 | 対象ごとの見出し行を落とす変異が素通り | 示せる | 8 | 残課題 |
| 狭いパス R3 | 指紋の式から `formal` を外す変異が環境の仮定の試料で素通り（スイート全体では未確認） | 示せる | 8 | 残課題 |

実装の誤りは見つからなかった（反証はどれもテストの判別力）。

### 当て直し（F3・F4・F5・R1・R2・R3 を直した差分 2e200739..dde41722 に Verifier を 1 回。sonnet。反証 1 件）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 当て直し N1 | 対象が複数で全部に仮定があるとき、最初の対象を写した直後に `break` する変異が全 776 試料を素通りする（追加した試料は前の対象が空の場合だけ） | 示せる（Verifier の自作の試料: 変異なし緑・変異あり赤） | 2・8 | 人間が決める（当て直しで初めて出た指摘。古い値の線では止まる）。推奨: 直してからマージする |
| 当て直し（軽微） | 仮定を並べ替える変異も素通り（同じ試料の不足）・`ENV_INTRO_NEEDLES` を文書と突き合わせない | 示せる（前者） | 2（前者） | N1 と同じ試料で直る。記録だけ |

### 当て直し 2（N1 を直した差分 e65c136c..ca045b60 に Verifier を 1 回。sonnet。反証 0 件）

| 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| 当て直し 2 L4（軽微） | 対象ごとの仮定の箇条の後ろの空行を落とす変異が素通りする（2 つ目の見出し行が前の箇条の続きの行になる。直しの前から在る試料の弱さ） | 示せる（Verifier の自作の変異） | なし | 残課題——人間レビューに渡す（当て直しの後に直しを足さない） |

不安定なテスト: test-check-formal-rerun-jobs.py — 1 回目: 落ちた（check-all の並列の中で「信号 SIGINT: 20 秒で終わらない」。壁時計 2453 秒、同時に走った test-autopilot-check 等が 2000 秒級）／回し直し: 緑（同じテストを単独で run-serial 越しに 1 回。検査 10 件・変異 17 件）／根因: 不明（負荷の疑い。この周は信号の扱い（check-formal-rerun.py）を触っていない。1 回目も run-serial 越しだったので、parallel.md の「負荷による偽の失敗」の回し直しの条件には当たらない）

## 未解決の判断

- **マージ前の判断（決着）**: 当て直しで初めて出た N1（受入基準 2・8）。利用者の判断（直接の指示・2026-12-15T04:18:51Z）で **直してからマージする**——推奨どおり。この周は利用者の判断で進める（`scripts/test-scaffold.py` に試料 1 件と変異 2 件を足した ca045b60。当て直し 2 で N1 は消えた）
- 残課題は採否の表の「残課題」——人間レビューに渡す

## 経験の還元

- この周の起票: 1 件（仕様の穴 1 の確認の Issue——不在の線 `仕様の穴 = 推奨で決めて起票`）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1951-formal-env-assumptions`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1951`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `4cb9818e9e4316937ab561fed6f0f60ba2f1884a`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 手順 4 の完了: 実装・テスト（test-formal-baseline 127 件・104 変異、test-scaffold 772 件・610 変異、test-agent-prose）が緑
- 1 パス目: Verifier 1（opus）報告 /private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/f6cde95d-8b4d-494a-adec-f74c2cf649d0/scratchpad/gate-1951-verifier-1-20261215T015445Z.md・/code-review 1（high）報告 …/gate-1951-code-review-1-20261215T015445Z.md（どちらも a63cda4c）。1 パス目の指摘対応のコミット: 5130694f
- 割り目（2 パス目の前）: 割らない（cruise の周）
- 2 パス目: Verifier 2（opus）報告 …/gate-1951-verifier-2-20261215T021557Z.md・/code-review 2 報告 …/gate-1951-code-review-2-20261215T021557Z.md（どちらも 5130694f）
- 狭いパスの起点（2 パス目の指摘対応を始める直前の HEAD）: 5130694f73f251201936a5723846f03ffbe17d5f
- 狭いパスの終点（2 パス目の指摘対応の最後のコミット）: f14118e4722109c6f440db01dc752c78b9ca5fc1
- 狭いパス（opus）: 報告 …/gate-1951-narrow-1-20261215T022500Z.md——反証 3 件。直さず残課題
- check-all.py（2e200739）: run-serial 越しに 135 本中 88 本を回し、失敗 1（test-check-formal-rerun-jobs.py の「信号 SIGINT: 20 秒で終わらない」）。同じテストを単独で run-serial 越しに回し直すと緑（検査 10 件・変異 17 件）——下の「不安定なテスト」
- 再開（2026-12-15T03:09Z、新しい親から。`/dev-loop:cruise 1957 --absent` の続き。前の子とは連絡がつかない）
- 満たしていない受入基準を直す（absent-lines.md の「満たしていない受入基準は、推奨を決める前にまず周が直す」。台帳の線 `マージ前の判断 = 推奨で決めて起票`（古い値））:
  対象は、2 パス目で残課題にした F3・F4・F5（受入基準 2・7・8 を破る。示せる）と狭いパスの R1・R2・R3（受入基準 3・8。示せる）——どれもテストの判別力で、`scripts/test-scaffold.py` だけを直す（受入基準は足さず変えない）
- 当て直しの直しの起点: 2e200739b4bf48e99d52ffd2465eb7a84e521726
- 当て直しの直しの終点: dde41722c81b0226659e6292a7339314226a2ab2（`scripts/test-scaffold.py` だけ。試料 776 件・変異 618 件が緑）
- 陽性対照（同じ 6 つの変異を、起点と終点の `test-scaffold.py` の「環境の仮定」の試料に当てる。scratchpad の `pc1951.py`）: 起点（13 試料）で 6 つとも素通り・終点（15 試料）で 6 つとも赤。変異なしはどちらも緑
- 当て直し（sonnet。実装の直しは opus）: 報告 /private/tmp/claude-503/s/340554205825/scratchpad/gate-1951-redo-1-20261215T032409Z.md——直した 6 件（F3・F4・F5・R1・R2・R3）は 6 つとも消えた（陽性対照を走らせ直して、起点で素通り・終点で赤）。新たな反証 1 件（N1。下の採否の表）
- 当て直しの後: N1 はこの手順の当て直しで初めて出た、この周の受入基準（2・8）を破る指摘なので、古い値の線では直さず止まる（absent-lines.md の「満たしていない受入基準は、推奨を決める前にまず周が直す」の 4）。当て直しの終点の後に成果物を変えるコミットを足さない
- 利用者の判断（2026-12-15T04:18:51Z。直接の指示）: N1 を直してからマージする——この周は利用者の判断で進める
- 当て直し 2 の直しの起点: e65c136caa668cfd6194f8d1c925d15fc81c7e46
- 当て直し 2 の直しの終点: ca045b60ffb3030890c9e8cc0a45cc40600f64fd（`scripts/test-scaffold.py` だけ。仮定を持つ 2 つの対象の試料 1 件と、2 つ目の対象を落とす変異・仮定を並べ替える変異。試料 777 件・変異 620 件が緑）
- 陽性対照（`pc1951b.py`。同じ 8 つの変異を起点と終点の「環境の仮定」の試料に当てる）: 起点（15 試料）で N1・N1' が素通り（ほかの 6 つは赤）・終点（16 試料）で 8 つとも赤。変異なしはどちらも緑
- 当て直し 2（sonnet。直しは opus）: 報告 /private/tmp/claude-503/s/340554205825/scratchpad/gate-1951-redo-2-20261215T042522Z.md（Verifier が書かなかったので、引き渡しの本文を親が写した）——N1 と並べ替えは消えた。受入基準 2・8 を満たす。新たな反証なし（L4 は軽微で残課題）。当て直しの後に直しを足さない
- 交絡を潰した手順: 実験なし（本物の LLM・TLC・GitHub を起こさない。判定は一時ディレクトリの試料と、各試料の陽性対照）

## 関門の記録

```dev-loop-gates
周の base: 4cb9818e9e4316937ab561fed6f0f60ba2f1884a
関門: Verifier 1 a63cda4c45a9d7ba3e6a12904ba2a8d80cf26ebc 反証=6
関門: /code-review 1 a63cda4c45a9d7ba3e6a12904ba2a8d80cf26ebc 指摘=8
関門: Verifier 2 5130694f73f251201936a5723846f03ffbe17d5f 反証=7
関門: /code-review 2 5130694f73f251201936a5723846f03ffbe17d5f 指摘=6
関門: 狭いパス 5130694f73f251201936a5723846f03ffbe17d5f f14118e4722109c6f440db01dc752c78b9ca5fc1 反証=3
関門: 当て直し 2e200739b4bf48e99d52ffd2465eb7a84e521726 dde41722c81b0226659e6292a7339314226a2ab2 反証=1
関門: 当て直し e65c136caa668cfd6194f8d1c925d15fc81c7e46 ca045b60ffb3030890c9e8cc0a45cc40600f64fd 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たす
受入基準: 10 満たす
マージの反映: ドキュメントとプラグインの配布
```
