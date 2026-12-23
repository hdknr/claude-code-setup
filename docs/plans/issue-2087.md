# Issue #2087: scaffold: 手で起こした Issue と旗で作った Issue を同じ機能として扱い、二重に登録しない（#1963 の 4）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2090 --absent` の起動（2026-12-21）。親 Issue #2090。
- 使った線（出所: cruise の確かめた線——利用者の確認）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を minor**（0.190.0 → 0.191.0。手で起こした Issue の印と `rebuild-scope.py --registered`——能力の追加）。`marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前の取り込みと上げ直しは親がする。
- 後続 #2088 が頼る約束: 手で起こした Issue の印は `<!-- spec-loop-feature: <機能の id> -->` と `<!-- spec-loop-hand: <基準コミット 40 桁> -->`（handoff の印は付けない）。引く道具は `rebuild-scope.py --issues <gh の一覧> --registered <索引>`。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/scaffold.py` — 定数 `HAND_MARKER` と docstring（出力は変えない）
- `plugins/spec-loop/scripts/rebuild-scope.py` — `--registered`（索引の項目ごとに登録済みの Issue を引く）・docstring
- `scripts/test-rebuild-scope.py` — `--registered` の試料と変異・原本の文書との突き合わせ
- `plugins/spec-loop/references/handoff-issue.md` — 「手で起こした Issue の印」
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 登録の手順 6 の 1 を `--registered` で引く
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2087.md` — この計画

触らない:

- scaffold の本文・索引・`scaffold/` の出力（旗なし・旗ありとも 1 バイトも変えない）・dev-loop プラグイン
- 手で起こした Issue の作り直し・変更の Issue への振り分け（#2088）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（印の行の一致・種類の分け方は決定的な試料と変異で見る）

周の大きさ: 1 つの決まり（手で起こした Issue の印と引き）を実装・文書・試料に写す周。複製: 印の定数（scaffold.py）・文書（handoff-issue.md）・手順（scaffold/SKILL.md）の 3 箇所で、テストが突き合わせる。分けない理由: 実装と文書が食い違うため。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（入口）——登録の前の `rebuild-scope.py --registered`（`issues.json`・`partners.json`）、scaffold の本文の生成（変えない）。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 手で起こした Issue（機能の印 + `spec-loop-hand`）・旗で作った草案・scaffold の本文（閉じたものも）・機能の印だけの本文があるとき、`add` の項目は「登録しない」と出る（種類を添える）。無ければ「登録する」 | 試料（本物の scaffold の本文・草案） |
| 2 | `modify`・`remove` は同じ変化の印があるときだけ登録しない。前の版の Issue・手で起こした Issue だけなら登録する側に出て、同じ機能の前の Issue として挙がる。まとめた本文は機能の部分ごとに比べる | 試料 |
| 3 | 連携先（`spec-loop-partner-of: <機能>@<連携先>`）と土台の印でも引ける。別の連携先・機能の id の前方一致では当たらない | 試料 |
| 4 | 入力の形の違い（索引・本文・併用の引数）は 2 で止まる。読むだけ（Issue も本文も書かない） | 試料 |
| 5 | 文書（`handoff-issue.md`・scaffold の `SKILL.md`・docstring）が実装と食い違わない。印の定数は scaffold.py が持ち、文書と突き合わせる | 文面と試料 |
| 6 | 今の既定の流れ（scaffold の出力・旗の挙動）は変わらない | 既存の `test-scaffold*.py` の全試料 |
| 7 | 版が 3 か所で揃い、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロックは変わらない（`--check` で確認済み）。図の書き出しは無い。
- 未証明: 手で起こした Issue と旗で作った Issue がある実リポジトリでの運用（入力の形は読むだけの `gh issue list` の出力で Verifier が動作を確認済み）。

## 差分テスト

差分テスト: なし。理由: `scaffold.py` の変更は定数 1 つと docstring だけで、本文・索引の生成は 1 行も変えない（既存の `test-scaffold*.py` の全試料が見る）。`rebuild-scope.py` の既存の旗は、まとめた本文の部分の頭の印の空白を許す直し（`FEATURE_LINE`）で、空白つきの印の本文でだけ出力が直る向きに変わる（空白の無い本文は同じ。既存の全試料が見る）。`--registered` は新しい旗。

## 既知の限界・決着済みの論点

- コードフェンス・引用の中にある印の行も数える（行全体が印の行だけを読む。本文の中身が機能の仕様と合っているかは見ない）。採った（読むだけの道具で、上書きか閉じるかは利用者が決める）。
- 連携先の項目は 1 つのリポジトリの一覧で引く（`partners.json` に複数の `repo` があれば、リポジトリごとに取った一覧で回す。SKILL の手順に書いた）。採った。
- 手で起こした Issue に変化の印は無いので、`modify`・`remove` は登録する側に出る（確認の Issue #2118）。採った。
- 実リポジトリでの運用は見ない（試料の入力は既存の `--drafts` と同じ鍵）。

## 未解決の判断・確認待ち

仕様の穴は線「仕様の穴 = 推奨で決めて起票」で推奨で決めた（確認の Issue は下の表。閉じない・閉じる語で指さない）:

| # | 決めたこと（推奨） | 確認の Issue |
| --- | --- | --- |
| 1 | 手で起こす Issue の印は機能の印 + `spec-loop-hand: <基準コミット 40 桁>` の 2 行。handoff の印は付けない | #2116 |
| 2 | 二重登録の引きは新しいスクリプトでなく `rebuild-scope.py --registered`（読むだけ） | #2117 |
| 3 | `modify`・`remove` は同じ変化の印があるときだけ登録しない。手で起こした Issue だけなら登録する側に出す | #2118 |

### 1 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| V1・C1 | Verifier・/code-review | まとめた項目は 1 機能が当たると全部が「登録しない」になり、当たらない機能が落ちる | 採る（直す） | 機能ごとに当たりを数え、一部だけなら「一部だけ登録済み」と名指す。試料と変異 |
| V2・C3 | Verifier・/code-review | 印の行の末尾の空白で当たらず二重登録の側に出る | 採る（直す） | 前後の空白を無視して比べる。試料と変異 |
| C2 | /code-review | partners の出力に登録先 repo が無い | 採る（直す） | 連携先の項目に登録先を出す。試料 |
| V3 | Verifier | 差分テストが「なし」なのに「振る舞いを変えない」主張 | 記録だけ | scaffold.py の変更は定数と docstring のみで、既存の全試料が見る（理由は差分テストの節） |
| V4 | Verifier | 未証明の gh の出力形の分類が強い | 記録だけ | 読むだけの gh issue list の出力で動くことは Verifier が確認。未証明は「実リポジトリでの運用」まで弱めた |

### 2 パス目の採否

| # | 関門 | 指摘 | 採否 | 直し方 |
| --- | --- | --- | --- | --- |
| R1（Verifier 2） | Verifier 2 | 空白の直しが `parts()` と揃わず、まとめた本文の部分の頭の印に空白があると前の機能の部分と比べて modify が落ちる | 採る（直す） | `FEATURE_LINE` が前後の空白を許す。試料と変異 |
| R2・R2-1 | Verifier 2・/code-review 2 | 「一部だけ登録済み」を文書（SKILL の 6 の 1・handoff-issue.md・scaffold の docstring）が扱わず、下の古い決まりと食い違う | 採る（直す） | 3 か所に書いた。SKILL に「丸ごと登録せず利用者に示す」 |
| R3 | Verifier 2 | 一部だけ登録済みの出力が前の版の Issue を挙げない | 採る（直す） | 添える。試料 |
| R5・R2-3 | Verifier 2・/code-review 2 | `hit_kind` が空白を無視せず種類・基準コミットが誤る | 採る（直す） | 前後の空白を外して読む。試料と変異 |
| R6 | Verifier 2 | 1 つの機能に複数の Issue が当たる一部だけ登録済みの試料が無い | 採る（直す） | 試料を足した |
| R2-2 | /code-review 2 | modify・remove で手で起こした Issue があっても「登録する」と出て、手順が利用者に見せない | 採る（直す） | SKILL に「前の Issue に手で起こしたものが挙がれば登録の前に利用者に示す」を書いた（機械の 3 つ目の結果にはしない。振り分けは #2088） |
| R4 | Verifier 2 | 差分テストが「なし」 | 記録だけ | V3 と同じ |

### 狭いパスの指摘（人に渡す。直していない）

- N1 `FEATURE_LINE` の空白が SP・TAB だけで、`has_line`（`str.strip`）と食い違う——U+3000・NBSP が部分の頭の印の後ろにあると、まとめた本文の modify を誤って「登録しない」にする。
- N2 まとめた本文の 2 行目の印（`BUNDLE.fullmatch`）は空白を許さない——手で直した本文の末尾の空白で同じ誤りになる。
- N3 「前後の空白」の試料が行頭・種類の判定・まとめた本文の種類を判別しない（著者の変異のうち 3 本が届いていないか素通り）。
- N4 差分テストの申告が不正確だった（`--drafts` の出力が空白つきの本文で直る向きに変わる）——上の差分テストの節を書き直した。
いずれも手で起こした本文に空白が混じるときの縁で、受入基準 1〜6 の主経路は壊さない。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2087-scaffold-dedupe-hand-issues`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2087`・起点 `origin/main`・base `5aa9575f8273bd6688a6528e8950b39908323081`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- 確認の Issue（仕様の穴の推奨）: #2116・#2117・#2118。
- 報告のファイル（`/private/tmp/claude-503/s2087/`）: Verifier 1 `gate-2087-verifier-1-20261223.md`・/code-review 1 `gate-2087-review-1-20261223.md`・Verifier 2 `gate-2087-verifier-2-20261223.md`・/code-review 2 `gate-2087-review-2-20261223.md`・狭いパス `gate-2087-narrow-1-20261223.md`。
- 1 パス目の指摘対応の起点: `8c42ef6c8d7a777c737db32dcd4f6ec7344035c7`（終点 `7419e1245af595c09d616ca650323b66ca9bc259`）。2 パス目・狭いパスの指摘対応: 起点 `7419e1245af595c09d616ca650323b66ca9bc259`・終点 `66658aac619b3cb1eddd89d8472139c5c895b186`。
- 狭いパスの指摘は直さず人間に渡した（上の節）。その後のコミット（必須マーカーの文言・計画。`260a5320`）に当て直しの Verifier を 1 回当てた（報告 `gate-2087-redo-1-20261223.md`。反証 3: 当て直しの行が記録に無い→足した／受入基準 2・6 の判定と狭いパスの縁の矛盾→主経路は満たし、縁は狭いパスの指摘として人に渡した（判定は主経路）／差分テストの申告→上の節に書いた理由のとおり記録だけ）。

```dev-loop-gates
周の base: 5aa9575f8273bd6688a6528e8950b39908323081
関門: Verifier 1 8c42ef6c8d7a777c737db32dcd4f6ec7344035c7 反証=3
関門: /code-review 1 8c42ef6c8d7a777c737db32dcd4f6ec7344035c7 指摘=3
関門: Verifier 2 7419e1245af595c09d616ca650323b66ca9bc259 反証=6
関門: /code-review 2 7419e1245af595c09d616ca650323b66ca9bc259 指摘=3
関門: 狭いパス 7419e1245af595c09d616ca650323b66ca9bc259 66658aac619b3cb1eddd89d8472139c5c895b186 反証=4
関門: 当て直し 66658aac619b3cb1eddd89d8472139c5c895b186 260a53209e9adfb67b1e7fa5c518d9b560b8da61 反証=3
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。確認の Issue は仕様の穴の推奨の記録で、件数に数えない）
- 学び: 空白を許す直しは、同じ行を読む別の正規表現（`FEATURE_LINE`・`BUNDLE`・`has_line`）と揃える。1 か所だけ直すと別の経路が黙って登録を落とす向きに倒れる（Verifier 2 が実測）。焼き戻し先: なし（周の記録のみ）
