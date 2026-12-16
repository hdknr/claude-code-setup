# Issue #1991: spec-loop scaffold: provisional_unaffecting に挙げた行を確かめた後の流れの穴（rebuild-scope が 1・報告に出ない・前の版の手順）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1992 --absent` の起動（2026-12-16T02:01Z）。親 Issue #1992。
- 使った線（出所: cruise の確かめた線（台帳 `issue-1992`）——利用者の確認・親 Issue #1992 の `cruise:` の行・2026-12-16T02:01:26Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`。**`マージ` の線は無い**——この周はマージしない（PR を作り、PR 側の CI を見るところまで）。
- 周の途中の課題の線は台帳に無い——既定 `外に出す`（`references/found-lines.md`）。
- 版の上げ方: **spec-loop を patch**（0.177.1 → 0.177.2。main の取り込み（2026-12-16、main 915105d2 の 0.178.0）で 0.178.1 に上げ直した。文書の直しと、引けない No の出力に案内を添える直し——終了コード・ほかの出力は変えない）。
  `marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。マージの直前に main が進んでいたら、main の先端の版から patch で 1 つ上げた値にする（親が子に回す）。

## 仕様の穴（不在の線で推奨により決めた）

Issue の「直す方向の案（決めていない）」の D3 は、2 つの案のどちらにするかを決めていない。実装に要る判断なので、`仕様の穴 = 推奨で決めて起票` の線で推奨で決める。

- 穴: `rebuild-scope.py` に `provisional_unaffecting` に挙げた行の No を渡したとき、どう答えるか。
- 選択肢:
  - **A**: `rebuild-scope.py` に中間表現を読む口（例 `--ir <spec_ir.json>`）を足し、挙げた行なら「作り直しは要らない（Issue に効かないと決めた行）」と出して 0 で終える。
  - **B（推奨）**: 入力は今までどおり Issue の本文だけ。本文に無い No の行（`<No>` の引きと `--draft <No>`）に「中間表現の `provisional_unaffecting` に挙げた行なら、どの機能にも効かないと決めた行で、作り直す Issue は無い——中間表現で確かめる」を添え、終了コード 1 のまま。
    scaffold の報告（D4）が挙げた行を利用者に示し、`rebuild-scope.py` の docstring・`spec-ir.md` に「挙げた行は引けない」を書く。
- 決めた値: **B**。
- 推した理由: `rebuild-scope.py` の台帳は「登録した Issue の本文」で、入力は開発のリポジトリの一覧——中間表現は正本のリポジトリにあり、利用者が行を確かめると D2 のとおり挙げた行から消すので、後から当てた中間表現には残らない（台帳として安定しない）。
  B は誤解の元（「入力の取りこぼしに見える」）を出力の案内で消し、終了コード 1 の意味（引けない番号がある）は正しいまま。A は新しい入力の口と版の決まりを足す。
- 確認の Issue: #2000（rebuild-scope.py の答え方の確認。閉じない——利用者が閉じる）

## 変更範囲

触る:

- `plugins/spec-loop/scripts/rebuild-scope.py` — 本文に無い No の行の案内（`by_qa`・`draft_qa`）・docstring（終了コード 1・守らないもの）
- `scripts/test-rebuild-scope.py` — 挙げた行を本物の `scaffold.py --provisional` で作った試料・試料・変異・守ること
- `plugins/spec-loop/skills/scaffold/SKILL.md` — 7 の報告（D4）と版の 2 行
- `plugins/spec-loop/references/spec-ir.md` — 「Issue に効かない暫定の行」（D2・D3）
- `plugins/spec-loop/references/versions.md` — 「凍結していなければ、`v<n-1>` を直して作る」の 2（D2）
- `docs/plugins/spec-loop.md` — 公開ページの `rebuild-scope.py` の文（挙げた行は引けない）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1991.md` — この計画

触らない:

- `plugins/spec-loop/scripts/scaffold.py`——生成の出力（`Issue に効かない暫定の行 N 件`）・止まり方・メッセージは変えない
- `plugins/spec-loop/references/handoff-issue.md`——「この行は作り直す範囲の台帳（本文）に現れない」は既に正しい
- 中間表現を `rebuild-scope.py` に読ませる口（案 A を採らない）
- #1990 の残課題 C2・C3・C4・C7・D1（Issue の範囲の外）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「挙げた行を確かめた後の流れ」を述べる箇所は 6 つ——`rebuild-scope.py`（docstring・出力の 2 行）・`scaffold/SKILL.md` の 7・`spec-ir.md` の節・`versions.md` の 2・公開ページ・`handoff-issue.md`（触らない。既に正しい）。
分けない理由: D2・D3・D4 は同じ 1 つの流れ（利用者が挙げた行を確かめる）の 3 つの段で、片方だけ直すと文書の指し先が割れる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。**この周はマージしない**（`マージ` の線が無い）。

## 受入基準

経路（入口）——`rebuild-scope.py` の引き方: (a) `<Q&A の No>`、(b) `--draft <No>`、(c) 引数なしの一覧、(d) `#<番号>`、(e) `--changed`。文書: scaffold の報告（7）・`versions.md` の直す手順・`spec-ir.md` の節・公開ページ。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | `provisional_unaffecting` に挙げた No を `rebuild-scope.py` で引くと、その No を名指しし、「挙げた行なら作り直す Issue は無い——中間表現で確かめる」の案内が出る。終了コードは 1 のまま（D3。案 B） | (a)・(b) の両方。本物の `scaffold.py --provisional` で挙げた行を持つ本文を作った試料で、Issue の再現（Q-003）を当てる。陽性対照: 同じ入力で機能が指す No は 0 で範囲が出る |
| 2 | 本文にある No の引き・(c)〜(e) の出力・終了コードは変わらない | 既存の試料（`scripts/test-rebuild-scope.py`）がそのまま緑 |
| 3 | scaffold の報告（`SKILL.md` の 7）が、`--provisional` で作ったとき、生成の出力の `Issue に効かない暫定の行` の No と理由を利用者に示し、それらには作り直す Issue が無く `rebuild-scope.py` で引けないことを伝えると書く（D4） | `scaffold/SKILL.md` の 7。理由は中間表現の `reason` から示す |
| 4 | `versions.md` の「凍結していなければ」の 2 と `spec-ir.md` の節が、`v<n-1>` の中間表現の `provisional_unaffecting` から確かめた行を外すことを言い、そのとおりにすると 3 の scaffold が止まらない（D2）——**文面が主張する事実が真であること** | 実際に走らせる: 前の版の中間表現が挙げた行を `反映済み` にして外さずに作ると 1（`状態が 反映済み`）、外すと 0 |
| 5 | 公開ページの `rebuild-scope.py` の文が、挙げた行は引けない（作り直しは要らない）ことと食い違わない | `docs/plugins/spec-loop.md` |
| 6 | 版が 3 か所で揃い（`check-plugin-versions.py`）、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |

- 生成物: `skill-metrics.py` の生成ブロック（dev-loop の `SKILL.md` は触らないので変わらない——`--check` で確かめる）。図の書き出しは無い。
- 未証明: なし。BLOCKED: なし（受入基準はどれもこの環境で走らせて確かめられる）。
- プロパティテスト: なし（文言と出力の案内を足すだけで、入力の空間が広い不変条件を足さない）。
- 差分テスト: なし（リファクタリング・移行・書き直し・性能改善ではない。変わらない経路（2）は既存の回帰テストの期待値で見る）。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

## 未解決の判断・確認待ち

- D3 の決めた値（B）——確認の Issue #2000 で利用者に確かめる。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1991-provisional-unaffecting-followups`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1991`・
  起点 `a0d9337e`・base `a0d9337e53d531f1fc2c1ca089f0cfe004bfb2c7`（`origin/main`。`prepare-worktree.sh` の出力）。
- 割り目（手順 4）: 割らない（cruise の周）。
- 関門: 1 パス目（終点 `67447e21`）・2 パス目（終点 `3d69bd28`）・狭いパス（`3d69bd28`..`027dc83a`）まで通した。1 パス目の報告——Verifier の報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1991-verifier-1-20261216T025327Z.md`・`/code-review` の報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1991-code-review-1-20261216T025327Z.md`。
- 1 パス目の結果: Verifier（sonnet）反証 0 件（受入基準 1〜5 一致、4 は実走で確認。6 の `check-all.py` は頼んでいない）・`/code-review`（high）指摘 6 件（推奨 2・軽微 4）。
- 反証と差し戻し（1 パス目の採否の表）:

| # | 出所 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- | --- |
| R1 | /code-review 1 | 案内の「中間表現で確かめる」は、確かめた後には中間表現から行が消えていて使えない（案 A を退けた理由と同じ） | 採る | 「挙げていた時点の中間表現（scaffold の報告・作った時点の正本のコミット）で確かめる」に直し、scaffold の報告は挙げた No と理由を残すためと書く |
| R2 | /code-review 1 | 案内が本文に無い No の全部に出て、取りこぼし・打ち間違いのときに作り直しを見落とさせる向きに働く | 採る | 「挙げていなければ、入力の取り方（`--limit`・`--state all`）か No の打ち間違いを確かめる」を並べる。試料の期待にも足す |
| R3 | /code-review 1 | 「挙げた行はどの本文にも現れない」は版をまたぐと偽（前の版で機能が指していれば古い本文が残る） | 採る | docstring・`spec-ir.md` を「挙げた版で作った本文には現れない」にし、前の版の本文が残れば範囲として出すと書く。scaffold の `SKILL.md`・公開ページは「この回（そのとき）作った本文からは引けない」に |
| R4 | /code-review 1 | `versions.md` の止まり方の引用が抜き書きで grep に当たらない | 採る | 実際の出力の形（`spec_ir.json.provisional_unaffecting[<i>].qa: <No> は状態が 反映済み（暫定反映 でない）——…`）にする |
| R5 | /code-review 1 | `versions.md` の 4 で `v<n>` の中間表現が同じキーを書き直して挙げたままなら `v<n>` が止まる | 採る | 4 に「そこからも外す」を足す |
| R6 | /code-review 1 | 試料作りの素の `assert` | 退ける | 同じファイルのほかの試料作りと同じ既存の形で、この周で入った不整合ではない |

- 効いた行: R-02（R1〜R4。/code-review 1 パス目）
- 2 パス目の起点: `3d69bd28`（2 パス目の指摘対応を始める直前）。結果: Verifier（sonnet）反証 0 件（報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1991-verifier-2-20261216T050731Z.md`）・`/code-review`（自分で同じ観点。Skill は背景に回った）指摘 2 件（軽微 2。報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1991-code-review-2-20261216T050731Z.md`）。
- 2 パス目の採否の表:

| # | 出所 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- | --- |
| S1 | /code-review 2 | `rebuild-scope.py` の定数のコメントが「どの本文にも現れない」のまま（R1 の直しの取り残し） | 採る | 「挙げた版で作った本文には現れない」にそろえる |
| S2 | /code-review 2 | 前の版の本文が入力から漏れていると、案内の前半が「挙げていたから作り直しは無い」と読ませる——取り方の確認が「挙げていなければ」の側にしか無い | 採る | 取り方の確認を「挙げていたかに依らず、入力の取り方（`--limit`・`--state all`。前の版で作った本文も入るか）と No の打ち間違いを確かめる」にする。docstring・試料の期待も |
| S3 | Verifier 2（観察） | 「作った時点の正本のコミット」は、commit していない中間表現で作った回にはその内容を持たない | 記録だけ | scaffold が既知の限界として持つ形（基準コミットは生成時点の HEAD）で、この周の範囲の外 |

- 効いた行: R-02（S1・S2。/code-review 2 パス目）
- 狭いパス: 起点 `3d69bd28`・終点 `027dc83a`。Verifier（sonnet）反証 0 件・観察 1 件（報告 `/private/tmp/claude-503/s/036555170790/scratchpad/gate-1991-narrow-1-20261216T054808Z.md`）——
  案内の末尾「No の打ち間違いを確かめる」を消す変異が試料を素通りする（試料の期待の部分文字列が前半で終わる）。**直さずに PR コメントで人間に渡す**（狭いパスの指摘は直さない）。回帰ではない（この周で足した試料の見る範囲の狭さ）。
- 歯止め: `check-all.py` を順番待ち越しに 3 回（`67447e21` の前・`3d69bd28` の前・`027dc83a` の前）。1 回目は計画の件数の行が無く `check-plan-counts.py` だけ落ち、足して単独で緑。2・3 回目は 0。
- 交絡を潰した手順: まだ。

```dev-loop-gates
周の base: a0d9337e53d531f1fc2c1ca089f0cfe004bfb2c7
関門: Verifier 1 67447e21 反証=0
関門: /code-review 1 67447e21 指摘=6
関門: Verifier 2 3d69bd28 反証=0
関門: /code-review 2 3d69bd28 指摘=2
関門: 狭いパス 3d69bd28 027dc83a 反証=0
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

- 案 A（中間表現を読む口）は採らない——上の「仕様の穴」。**決着の理由が誤っていると判断したなら、それは新しい反証である。**

## 経験の還元

- この周の起票: 1 件（#2000——D3 の仕様の穴の確認の Issue。周の途中の課題の Issue の候補は 0 件。起票の承認は不在のため訊いていない）
- PR: #1999。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い）。不安定なテスト: なし。この周はマージしない（`マージ` の線が無い）。
