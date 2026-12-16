# Issue #1984: spec-loop scaffold: --provisional で、どの機能にも効かない暫定反映の行まで qa から指すよう求めて止まる

- 利用者が居る周（2026-12-15、`/dev-loop:dev-loop 1984`）。
- 直す線: **既定**（出所: 手順 3 の回答。`.claude/dev-loop.md` に `直す線:` の行が無いので訊いた）。
- 外し方: **提案 2（中間表現の最上位に `provisional_unaffecting` を置き、利用者に確かめて書く）**（出所: 手順 3 の回答。2026-12-15）。
  提案 1（`反映先` から自動で外す）は採らない——`反映先` は自由文（`決定表 4 行目`）でパスとは限らず、読み違えると Issue に効く行を黙って外す側に倒れる（仮回答の印が付かない）。
  提案 3（仕様から外れた行を閉じる書き方を `qa-csv.md` に決める）はこの周に入れない——Q&A 表の状態の決まりで、別の周の判断。PR コメントの残課題に書く。
- 版の上げ方: spec-loop を minor（0.175.0 → 0.176.0 → main の #1945 と重なったので 0.177.0。中間表現の任意の最上位のキーの追加——キーを書かない入力の生成物・出力は同じ）。
  marketplace・plugin.json・spec-loop の全 `SKILL.md` の 2 行。マージ直前に main が進んでいたら main の先端の版から上げ直す。

## 決めたこと（形）

- 中間表現の最上位の任意のキー `provisional_unaffecting`: 配列。要素は `{"qa": "<Q&A の No>", "reason": "<Issue に効かない理由を 1 行>"}`。`excluded` と同じ流儀（空の配列を許す・v2 以降は置き換え）。
- 形（どの時点でも。前の版の中間表現でも）: 配列・キーが 2 つだけ・どちらも空でない 1 行・`qa` を重複させない・`qa` が Q&A の No の形。
- 作業中の版の関門（`gate`）で: 挙げた `qa` が Q&A 表（共有・内部）に在り、状態が `暫定反映` であること（確かめた行・無い行は止める——外す行も消す）。
  機能・ケース・決定表の `qa` が指す行を挙げたら止める（効くと言いながら効かないと言う）。
- `--provisional` のとき、挙げた行は「どこからも指されない」に数えない。出力に `Issue に効かない暫定の行 N 件（No・No）` と名指しし、終了コードには数えない。
- `--provisional` を付けないときは、挙げた行を止めない例外が効かない——`暫定反映` が残れば、挙げていても止まる。形と中身の照合は旗に依らず当たる（1 パス目の `/code-review` の指摘で文を直した）。
- 前の版の時点の判定（`unsettled_qa`）: `--provisional` のとき、前の版の中間表現が挙げた行も、指す行と同じく崩れに数えない。
- 機能のオブジェクトの外なので、Issue の本文・機能の指紋・`scaffold/` の生成物は変わらない（`excluded` と同じ）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — キーの形の検査・関門の照合・`uncited` から外す・出力・前の版の判定・docstring
- `plugins/spec-loop/references/spec-ir.md` — キーの表・`qa` の行・節「Issue に効かない暫定の行」
- `plugins/spec-loop/references/handoff-issue.md` — 「仮回答の印」の止まる条件
- `plugins/spec-loop/references/qa-csv.md` — scaffold の行
- `plugins/spec-loop/references/versions.md` — 前の版の崩れの判定
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 手順 4 の `--provisional` の指示（と版の 2 行）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-scaffold.py` — 試料・陽性対照・変異
- `scripts/test-check-qa-csv.py` — `scaffold.py` が `is_provisional` を呼ぶ数（4 → 6。関門の照合と出力で 2 つ足した）
- `docs/plugins/spec-loop.md` — 公開ページの仮回答の段落
- `CLAUDE.md` — scaffold.py の行
- `docs/plans/issue-1984.md` — この計画

触らない:

- `plugins/spec-loop/scripts/check-qa-csv.py`・`check-spec-exit.py`——Q&A 表と条件 1 の決まりは変えない
- `plugins/spec-loop/scripts/rebuild-scope.py`・`rework-metrics.py`——本文の印は変わらない（Issue に効かない行は本文に現れない）
- `反映先` の読み方（提案 1 を採らない）
- `qa-csv.md` の状態の決まり（提案 3）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 「`--provisional` でどこからも指されない暫定の行が残れば止まる」を述べる箇所は 8 つ——`scaffold.py`（docstring の 141 行・守らないものの表 265・266 行・`read_whole` の docstring・`unsettled_qa` の docstring）・`spec-ir.md` の `qa` の行・`handoff-issue.md`・`qa-csv.md`・`versions.md`・`scaffold/SKILL.md`・公開ページ・`CLAUDE.md`。
分けない理由: どの箇所も同じ 1 つの例外（挙げた行は数えない）を足すだけで、片方だけ直すと文書と挙動が割れる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——`scaffold.py` のモード: (a) 書く生成、(b) `--dry-run`、(c) `--check`、(d) `--red-check`、(e) `--upto`（前の版の時点）、(f) v2 以降の前の版の崩れの判定（`classify`）。旗: `--provisional` あり／なし。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | `--provisional` で、どの機能・ケースからも指されない `暫定反映` の行でも、`provisional_unaffecting` に挙げた行は止める理由にならず、生成できる（0） | (a)(b) | `test-scaffold.py` の試料（Issue の再現: 反映先が `requirements/purposes.csv` だけの行）。陽性対照: 挙げなければ 1 |
| 2 | 挙げた行は出力で `Issue に効かない暫定の行 N 件（No）` と名指しされ、終了コードに数えない | (a)(b) | 試料の出力 |
| 3 | 挙げていない指されない `暫定反映` の行が 1 件でも残れば、今までどおり 1 で止まり、何も書かない | (a)(b)(c) | 既存の試料と、挙げた行と挙げない行を混ぜた試料 |
| 4 | `--provisional` を付けなければ、挙げていても `暫定反映` が残れば 1 で止まる | (a)(b) | 試料 |
| 5 | 形の違反（配列でない・キーの過不足・空・2 行・重複・No の形）は 1 で止まる | (a)(b)(c)(e) | 試料と変異 |
| 6 | 作業中の版で、挙げた No が表に無い・`暫定反映` でない（`反映済み`・`確認中`）・機能／ケース／決定表の `qa` が指すなら 1 で止まる | (a)(b)(c) | 試料と変異 |
| 7 | キーを書かない中間表現の生成物と出力は前と同じ。キーを書いても Issue の本文・`scaffold/` の Red テスト・機能の指紋は変わらない | (a)(c) | 既存の試料が全部通る・キーの有無で本文が同じ試料 |
| 8 | v2 以降、`--provisional` のとき、前の版の中間表現が挙げた `暫定反映` の行は前の版の崩れに数えない。挙げていない指されない行は今までどおり崩れ | (f) | v2 の試料（陽性対照: 挙げなければ崩れで 1） |
| 9 | 文書（`spec-ir.md`・`handoff-issue.md`・`qa-csv.md`・`versions.md`・`scaffold/SKILL.md`・公開ページ・`CLAUDE.md`・docstring）が新しい例外を述べ、「利用者に確かめて書く」「推測で挙げない」を言う | — | 読み比べ |
| 10 | 本体の足した守りに変異があり、殺せる | — | `test-scaffold.py` の変異 |
| 11 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

この環境で証明できないもの（未証明）:
- **scaffold スキル（LLM）が、挙げる行を利用者に確かめてから書くこと**——規範の文面で、振る舞いの Eval は回さない。
- **Issue の報告者の案件（37 件）でそのまま通ること**——案件の正本はこのリポジトリに無い。同じ形（反映先が `requirements/`・`feasibility/`・`spec/scope.md` の範囲の外）の試料で代える。

生成物: なし（`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` の測定で、この周は dev-loop を触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——No の集合の差で、試料の表で足りる）

差分テスト: なし（「振る舞いを変えない」は受入基準 7 の「キーを書かない入力は同じ」で、既存の試料（約 780 件）が全部通ることで見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| `反映先` から自動で外す（提案 1） | 採らなかった | 利用者の選択。`反映先` は自由文で、読み違えると Issue に効く行を黙って外す |
| 挙げた行が本当に Issue に効かないか | 機械は見ない（守らない） | 効くかは書き起こしの判断。機械が見るのは形・在ること・状態・指していないこと |
| 仕様から外れた行を閉じる書き方（提案 3） | この周に入れない | Q&A 表の状態の決まりで、別の判断。残課題 |
| `--provisional` なしでもキーを効かせる | 採らなかった | 旗なしは「全部確かめた」の経路。暫定の行が残れば止めるのが #325 の決まり |
| 前の版の中間表現の中身の照合（在る・状態・指していない） | 前の版では見ない（形だけ） | 凍結した版は直せない（`excluded` と同じ）。崩れの判定は状態を直接見る |

### 1 パス目の指摘と採否（直す線: 既定）

Verifier: 反証 0 件。`/code-review`: 7 件（全部 nit）。

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| C1 | `spec-ir.md` の「旗なしでは何も変わらない」が事実と違う（中身の照合は旗に依らない） | 示せる——試料「旗なしでも前の版のキーから引き継いだ確かめた行で止める」が 1（文書は 0 を言う） | 9（文書が例外を正しく述べる） | 直す——文を直し、試料を足した（挙動は変えない。確かめた行をキーに残せば旗なしでも止まるのは正しい） |
| C2 | 中身の照合が `--upto` の前の版にも当たり、docstring の「作業中の版で」と食い違う | 示せない——いまの規則で作った v1 では 0（`/code-review` の実測）。規則が後で変わったときの話 | 無し | 残課題 |
| C3 | `D-` を挙げると「利用者が確かめた行」と誤った理由で止まる | 示せる（`/code-review` の実測で 1） | 無し——止まること自体は 6 のとおり | 残課題 |
| C4 | 決定表の `qa` が指す行を挙げる試料が無い・`確認中` は条件 1 の関門が先に止める | 示せない——`cited_qa` から決定表を落とす変異は、修正前の試料全件（795 件）のうち既存の「決定表: --provisional で行の qa だけが指す暫定反映」が殺した。`確認中` は 1 で止まる（理由は条件 1 の関門） | 無し（6・10 を満たす） | 残課題 |
| C5 | `--check`・`--upto` の形の違反と前の版のキーの崩れに試料が無い | 示せる——`unaffecting_loosely` の `isinstance(item, dict)` を外す変異が、修正前の試料全件（795 件）で赤 0 件（scratchpad の駆動スクリプトで当てた） | 5・10 | 直す——試料 3 件（`--check`・`--upto`・前の版のキーの要素が文字列）と変異を足した |
| C6 | 受入基準 9 の「推測で挙げない」を `versions.md` ほかが言わない | 示せる——`grep` で該当の句が無い | 9 | 直す——`handoff-issue.md`・`qa-csv.md`・`versions.md`・公開ページ・docstring に「`反映先` から推して挙げない」を足した |
| C7 | readiness が `provisional_unaffecting` を知らず、挙げた行を開いた穴にする | 示せない（走らせていない） | 無し（範囲の外） | 残課題 |

- 効いた行: R-02
- 効いた行: R-02
- 効いた行: R-02
- 効いた行: R-01
- 効いた行: R-01
- 効いた行: R-02
- 効いた行: なし


### 2 パス目の指摘と採否（直す線: 既定）

Verifier（当て直し）: 反証 0 件（`test-scaffold.py` 試料 799・変異 632 で緑。前の版の中間表現の形の違反を `--upto` を含む自前の試料で当てて 1）。`/code-review` 2 パス目: 4 件（全部 nit）。

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| D1 | 試料「--upto でも形に反すれば止める」は v1 だけの正本で、`--upto 1` が作業中の版を指す——経路 (e) を通っていない | 示せる（試料の正本に版が 1 つだけ。読んだ結果） | 無し——(e) の挙動は Verifier 2 パス目が v2 のある正本の前の版の形の違反で 1 を確かめた（5 を満たす） | 残課題（試料の名前と経路のずれ） |
| D2 | `versions.md` の「凍結していなければ v<n-1> を直して作る」手順が、前の版のキーから確かめた行を消すことを言わない | 示せない（走らせていない） | 無し | 残課題 |
| D3 | 挙げた行を確かめた後に `rebuild-scope.py` で引くと「根拠にした Issue が無い」で 1 になる | 示せない（走らせていない） | 無し（範囲の外。`rebuild-scope.py` は触らない） | 残課題 |
| D4 | scaffold の `SKILL.md` の報告の節が、`Issue に効かない暫定の行` を利用者に示すことを言わない | 示せない | 無し | 残課題 |

- 効いた行: R-01
- 効いた行: R-02
- 効いた行: R-02
- 効いた行: R-02


## 未解決の判断

- なし

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1984-scaffold-provisional-unaffecting`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1984`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `f48967834cb30ec66a090ca7b50ce6ab68ce0534`
- 手順 4: 完了（`test-scaffold.py` 試料 795 件・変異 631 件で緑。`check-all.py` は 2 本落ち——`test-check-qa-csv.py` の呼ぶ数の期待値（直した。試料 73・変異 94 で緑）と、この計画の件数の行（下に足した。数はマージ前に確かめる））
- 割り目（手順 4 の終わり）: 訊いた——「ここで割る」（2026-12-15）。再開は手順 5 の 1 パス目の関門（Verifier・`/code-review`）から。実装の終点 75b46a56
- 1 パス目（起動 2026-12-15T11:00Z）: 指摘対応の起点 71e29c00（関門に渡した HEAD。実装はコミット済み・作業ツリーは clean）。
  Verifier（dev-loop:dev-loop-verifier・sonnet）の報告: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1984/fb431611-ec04-40db-ab1a-9cb8590de5c8/scratchpad/gate-1984-verifier-1-20261215T110035Z.md`。
  `/code-review` の報告: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1984/fb431611-ec04-40db-ab1a-9cb8590de5c8/scratchpad/gate-1984-code-review-1-20261215T110035Z.md`。結果: Verifier 反証 0 件・`/code-review` 指摘 7 件（全部 nit。採否は「1 パス目の指摘と採否」——直す 3 件（C1・C5・C6）・残課題 4 件）

- 1 パス目の指摘対応: e32f2af3（起点 71e29c00 からの成果物の差分は 0 行でない——`scaffold.py` の docstring・文書 5 つ・`test-scaffold.py`）。`check-all.py` 失敗 0（87/135 本・CACHED 48）。
  残るのは **手順 5 の当て直し（Verifier 2 パス目）** と **`/code-review` 2 パス目** の両方。
- 割り目（2 パス目の前）: 訊いた——答えなし（300 秒。2026-12-15）。このまま続けた
- 2 パス目（起動 2026-12-15T12:02Z。関門に渡した HEAD は e32f2af3 の上の計画ファイルだけのコミット）:
  Verifier（当て直し）の報告: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1984/fb431611-ec04-40db-ab1a-9cb8590de5c8/scratchpad/gate-1984-verifier-2-20261215T120228Z.md`。
  `/code-review` の報告: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup--claude-worktrees-issue-1984/fb431611-ec04-40db-ab1a-9cb8590de5c8/scratchpad/gate-1984-code-review-2-20261215T120228Z.md`。結果: Verifier 反証 0 件・`/code-review` 指摘 4 件（全部 nit・全部残課題。「2 パス目の指摘と採否」）
- 2 パス目の指摘対応: 直した行 0 件——狭いパス: 該当なし
- main の取り込み（5f7e4949。#1945 が spec-loop を 0.176.0 にしていたので 0.177.0 に上げ直した——2828df69）。`check-all.py` 136/136 本・失敗 0。PR の前の検査 4 本も通った。
- PR #1990（2026-12-15）。PR 側の CI は 23 本 pass（deploy は skip）。外部レビュー: 宣言なし（該当なし）。`check-gates.py` は通った。
- マージの前の確認（起票とマージの承認）: 訊いた——答えなし（300 秒。2026-12-15）。**マージしていない。承認待ちで止めた**。再開するときは起票の件数とマージの承認を訊き直す
- 起票（2026-12-16。利用者の指示）: D2・D3・D4 を #1991 に 1 件で起票した。D3 は本物の `scaffold.py --provisional` と `rebuild-scope.py` で再現した（挙げた Q-003 で 1、陽性対照の Q-001 で 0）。D2・D4 は読んで確かめた。マージの承認はまだ

```dev-loop-gates
周の base: f48967834cb30ec66a090ca7b50ce6ab68ce0534
関門: Verifier 1 71e29c00 反証=0
関門: /code-review 1 71e29c00 指摘=7
関門: Verifier 2 acb67743 反証=0
関門: /code-review 2 acb67743 指摘=4
関門: 狭いパス 該当なし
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
受入基準: 11 満たす
マージの反映: ドキュメントとプラグインの配布
```

- この周の起票: 1 件
