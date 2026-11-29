# Issue #1617: spec-loop: design-system の表を行の単位で重ねる登録・「見た目」の線・レビュー会の資料の口

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1617`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。

版の上げ方: spec-loop を minor（口を足す。0.x なので minor。0.141.0 → 0.142.0）、screen-spec を patch（`build-mock.py` が一覧の表を画面の表に絞る。0.13.0 → 0.13.1）、
design-system を patch（原本の下限と決めたことを書き戻す。0.1.0 → 0.1.1）。**マージの直前に上げ直すときは、design-system の `references/spec-loop.md` の下限も spec-loop の上げ直した版に揃える**。

## 周の在り処

- ブランチ: `issue/1617-spec-loop-design-tables`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1617`
- 起点: `bcfa72e6`（`origin/main`）
- 周の base: `origin/main` → `bcfa72e6bbe63c33cc5b45c06402c63a7dfe6929`

## 変更範囲

触る:

- `plugins/spec-loop/scripts/merge-versions.py` — 5 つの表の登録（種類・鍵・親を指す列）、連鎖を種類ごとに（`ROW_PARENTS`）、画面の種類の一覧（`SCREEN_ROW_KINDS`）
- `plugins/spec-loop/scripts/diff-versions.py` — 連鎖で消えた行の理由を親の種類で
- `plugins/spec-loop/scripts/screen-gate.py` — 一覧の表を画面の種類で絞る
- `plugins/spec-loop/scripts/check-signoff.py` — 画面の表の意味で書いた説明（コメント・docstring）を一般化する
- `plugins/spec-loop/scripts/build-proposal.py` — 同上（変数の名前も）
- `plugins/spec-loop/scripts/qa-to-pptx.py` — `--no-appearance-note`・`--link-label`
- `plugins/spec-loop/references/versions.md` — 行の単位で重ねる表の一覧・重ねるもの・削除の種類・版の差分・連鎖
- `plugins/spec-loop/references/spec-scope.md` — 「見た目」の線（表に列のある決定は見た目でない）・振り分けの例・注記を出さない口
- `plugins/spec-loop/references/tree.md` — 「デザインの正本の参照」の見た目の行に、表に列のある決定の例外を指す（1 パス目の指摘 CR1-3 で広げた——振り分けを行う原本とスキルが元の線のままだった）
- `plugins/spec-loop/skills/req-loop/SKILL.md` — 注記を出さない口・ラベルの口の 1 文と版の 2 行・見送りの種類 `見た目` に表に列のある決定の例外（CR1-3）
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行（spec-review は見た目の 2 か所に表に列のある決定の例外——CR1-3）
- `plugins/spec-loop/.claude-plugin/plugin.json`
- `plugins/screen-spec/.claude-plugin/plugin.json`
- `plugins/design-system/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `plugins/screen-spec/scripts/build-mock.py` — 一覧の表を画面の 3 つに絞る
- `plugins/screen-spec/skills/*/SKILL.md` — 版の 2 行
- `plugins/design-system/references/spec-loop.md` — 対応する spec-loop の版の下限・口 1・2・4 が入ったこと
- `plugins/design-system/references/tree.md` — 連鎖を決めたこと（「決めていないこと」の行を外す）
- `scripts/test-merge-versions.py` — 試料・変異・原本の照合・spec-loop がデザインシステムのプラグインの名前を持たない見張り
- `scripts/test-diff-versions.py` — 試料・変異
- `scripts/test-screen-gate.py` — 試料・変異
- `scripts/test-qa-to-pptx.py` — 試料・変異・spec-scope.md の注記の文と口の照合
- `scripts/test-build-mock.py` — 試料・変異
- `scripts/test-check-signoff.py` — 試料
- `scripts/test-build-proposal.py` — 試料
- `CLAUDE.md` — `qa-to-pptx.py` と `merge-versions.py` の項に 1 句ずつ
- `docs/plans/issue-1617.md`

触らない:

- design-system の関門（口 3）と正本の根の名前（口 5）——#1620
- design-system の表の中身の検査（列・値・参照）——#1618。spec-loop の重ね合わせは鍵と親を指す列だけを見る
- `review-meeting.py groups`（画面の表の逆引き。design-system は使わない——原本の口 4）
- `diff-versions.py` の `label`（題の列）を部品・パターンの名前に広げること——鍵で足りる。広げるなら別の周
- プラグインの description（JSON 2 箇所）——カタログの紹介は変わらない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）

## 方針

- **登録**: `merge-versions.py` に種類 `トークン`・`部品`・`部品の仕様`・`パターン`・`規則` と、`requirements/design/data/` の 5 つの表を足す。鍵の列は
  `トークン`・`部品ID`・`番号`・`パターンID`・`規則ID`（design-system の `references/tree.md` の列）。親を指す列は `部品の仕様` の `部品ID` だけ。
- **連鎖を種類ごとに**: `ROW_PARENTS`（種類 → 親の種類）を足し、親を指す列は親の種類の消した鍵にだけ当てる。今の画面の連鎖（項目・遷移 → 画面）はそのまま。
  **部品を消したら、その部品を指す部品の仕様の行も消したものとして扱う（推奨で決めた——画面と項目の前例と同じ。部品の仕様は部品の行が無ければ意味を持たない）**。
  `パターン` の `使う部品`・`規則` の `対象` は複数の値を持つセルなので連鎖させない（行を消すのではなくセルを直すことになる）——指す先が消えた参照は design-system の検査（#1618）が見る。
- **画面の表の意味で読む箇所を絞る**: `screen-gate.py` は種類が画面の種類（`SCREEN_ROW_KINDS`）の表だけを画面の表として読む。screen-spec の `build-mock.py` は自分の 3 つの表だけを回す
  （spec-loop の新しい定数を読まない——screen-spec の対応する spec-loop の版の下限を上げない）。
  `diff-versions.py`・`build-proposal.py`・`check-signoff.py` は種類を一般に扱っていて、表があるときだけ出す——そのまま。連鎖の理由だけを親の種類で書く。
- **見た目の線**: `spec-scope.md` の「見た目」を「版の中の表に列があり、その値として決める事項は見た目でない」と読める形にする。表はパスで指し、プラグインの名前を書かない。
- **レビュー会の資料**: `qa-to-pptx.py` に `--no-appearance-note`（`--links` か `--groups` と一緒に渡したとき注記を出さない）と `--link-label <文字列>`（`--links` の段落のラベル。既定 `モック`）を足す。
  どちらも、渡さなければ前と同じバイト。対になる口を渡さずに渡したら 2（黙って効かない口にしない）。
- **spec-loop が design-system の名前を持たない**: `test-merge-versions.py` で spec-loop のプラグインの全部のテキストのファイルに `design-system`・`design_system` が無いことを見る（植えた陽性対照つき）。

## 受入基準（不変条件 × 経路）

経路（入口一覧）: 重ね合わせ（`merge-versions.py` の CLI と `merge`）を読むもの——`diff-versions.py`（CLI・`compare`）・`check-spec-exit.py --docs`→`screen-gate.py`・`scaffold.py`・`build-proposal.py`（タグの時点）・
`check-signoff.py`（`removed.csv` の判定）・`review-meeting.py`・screen-spec の `check-screens.py`・`build-mock.py`（`--since` を含む）・`mkdocs-pages.py`・`write-screens.py`・`survey-input-contract.py`。
レビュー会の資料は `qa-to-pptx.py` の CLI だけ。見た目の線は spec-scope.md を読む req-loop・spec-review（文書）。

| # | 不変条件 | 経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| 1 | 5 つの表が行の単位で重なる——v2 に 1 行だけ置いても v1 の行が残る・同じ鍵は前の位置で置き換わる・`removed.csv` の 5 種類で行が消える（陽性対照: 一覧から外すとファイルの単位で重なり v1 の行が消える） | `merge-versions.py` CLI・`merge` | `ROW_TABLES` | `test-merge-versions.py` の試料と変異 |
| 2 | 部品を消すと、その部品を指す部品の仕様の行も消える・同じ版で消した部品を指す仕様の行を置くと 1。画面の連鎖は今のまま。**種類をまたいで連鎖しない**——部品を消しても同じ文字列の `画面ID` を持つ項目は残り、画面を消しても同じ文字列の `部品ID` を持つ仕様の行は残る | 同上 | `ROW_PARENTS` | 同上（またぐ試料つき） |
| 3 | 新しい種類は今ある種類と重ならず、`versions.md` の一覧（パス・種類・鍵・親を指す列・親の種類）・`removed.csv` の種類と本体の定数が一致する | 原本の照合 | 写しの照合 | `test-merge-versions.py` の `check_reference` |
| 4 | 版の差分に 5 つの種類が鍵の単位で出る——表があるときだけ。連鎖で消えた仕様の行の `削除` に消した部品の理由が付く | `diff-versions.py` CLI・`compare` | 種類ごとの比較 | `test-diff-versions.py` |
| 5 | デザインの表だけがある正本を、画面の表のある正本と読まない——`screen-gate.py` は 0 で何も出さず screen-spec を探さない。条件 1（`check-spec-exit.py --docs`）も同じ | `screen-gate.py`・`check-spec-exit.py --docs` | 画面の種類で絞る | `test-screen-gate.py` |
| 6 | 画面の表とデザインの表の両方がある正本で、screen-spec の `build-mock.py` がモックを作れる（v2 の前の版からの印・`--since` を含む）——デザインの表を画面の表として読まない | `build-mock.py` | 自分の 3 つの表だけを回す | `test-build-mock.py` |
| 7 | 照合（`check-signoff.py`）と提案書（`build-proposal.py`）がデザインの表を壊さない——照合は 5 種類の 2 度消しを 2 にし、提案書の「前の版からの変更」に 5 種類が表のあるときだけ載る | `check-signoff.py`・`build-proposal.py` | 一般の種類の扱い | `test-check-signoff.py`・`test-build-proposal.py` |
| 8 | 見た目の線: `spec-scope.md` が「表に列のある決定は見た目でない」と読め、例の行がある。注記を出さない口を名指す | 文書 | 文面 | 関門が読む・`test-qa-to-pptx.py` が注記の文の写しを照らす |
| 9 | `qa-to-pptx.py --no-appearance-note` で表紙に注記が出ない・`--link-label <文字列>` でリンクの段落のラベルが変わる。対の口が無い・空のラベル・2 度書いた、は 2 で出力を作らない | `qa-to-pptx.py` CLI | 引数の検査 | `test-qa-to-pptx.py` の試料と変異 |
| 10 | spec-loop のプラグインのどのテキストのファイルも `design-system`・`design_system` を持たない（植えると見つかる陽性対照） | spec-loop のファイル全部 | 見張り | `test-merge-versions.py` |
| 11 | 表を登録しない正本（5 つの表のパスにファイルを置かず、`removed.csv` に 5 種類を書かない正本）と、新しい口を渡さない呼び出しでは、動作と生成物が変わらない | 上の全部の経路 | 表が無ければ種類を出さない | 既存の回帰テスト全部 ＋ 下の差分テスト |
| 12 | 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト | — | 下の「差分テスト」 |
| 13 | 版を 3 箇所で揃えて上げる（spec-loop・screen-spec・design-system） | `check-plugin-versions.py`・`check-version-bump.py` | — | `check-all.py`・PR 側の CI |
| 14 | （1 パス目の指摘対応で広げた範囲——CR1-3）見た目の線が、振り分けを行う原本とスキル——`tree.md` の「デザインの正本の参照」・req-loop の見送りの種類 `見た目`・spec-review の見た目の 2 か所——でも、表に列のある決定を見た目から外すと読める | 文書 | 文面 | 関門が読む |
| 15 | （1 パス目の指摘対応で増えたコード——CR1-1）古い screen-spec の生成器（spec-loop の `ROW_TABLES` の全部を画面の表として回す 0.13.0 以前の形）と今の spec-loop を組んでも、表の無い v2 の正本・`--since`・デザインの表のある正本でモックが作れる——`ROW_TABLES` は画面の表の 3 つだけで、デザインの表は `ALL_ROW_TABLES` にだけ載る | `build-mock.py`（古い形）・MkDocs のフック | `ROW_TABLES` を変えない | `test-build-mock.py` の古い生成器の組（陽性対照: `ROW_TABLES` にデザインの表を混ぜると止まる）・`test-merge-versions.py` の照合・差分テストの古い screen-spec の組 |
| 16 | （1 パス目の指摘対応で増えたコード——CR1-2）提案書の PPTX の「前の版からの変更」で、デザインの表の種類の頁に鍵が残る（題を持たない種類は鍵を題に入れる）。画面の表の種類の頁は今のまま | `build-proposal.py --pptx` | `changes_material` | `test-build-proposal.py` |

この環境では証明できないもの: なし（どれもテストと差分テストで当たる）。BLOCKED: なし。
生成物: なし——このリポジトリの生成物（図の書き出し・設計ドキュメント §8.2 の生成ブロック）は触らない（dev-loop の `SKILL.md` も図も変えない）。`check-all.py` が `skill-metrics.py --check`・`check-diagram-freshness.py` を回す。
プロパティテスト: なし（重ね方と連鎖の判定は、鍵の文字どおりの一致と種類ごとの対応表で決まり、分岐が有限——種類 × 連鎖の有無 × 置く／消す——なので、試料で全部の組を当てる。往復・冪等性・数値の境界の型を持たない）

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `bcfa72e6bbe63c33cc5b45c06402c63a7dfe6929`（`git archive` でリポジトリの外に取り出す） |
| 新 | `192cf3fd6917f4a2cb590d3a0a8d4bccacb31d9d`（1 パス目の指摘対応の後。その後のコミットは計画ファイルだけ）。1 パス目の前は `685d05ce`・`41dfcf2a` で回した（どちらも違い 0 件） |
| 入力の出どころ | 生成——seed 0〜399 で正本を 400 件作る（版 1〜3・共有と内部の Q&A・ファイル・機能・画面の表・`removed.csv` の今ある 6 種類と決まりに無い種類・`requirements/design/` の下の 5 つの表のパス以外のファイル。決まりに反する入力も混ぜる——旧の `merge-versions.py` の終了コードは 0 が 210 件・1 が 206 件）＋ 周の base の `test-build-mock.py` の正本の試料 16 件 ＋ 同じく `--since` の試料 6 件（git の正本を 1 度作り、旧と新を同じ正本に当てる——1 パス目の指摘 CR1-4 で足した）。計 422 件 |
| 比べる出力 | `merge-versions.py`（全部・`--upto 1`）の終了コード・標準出力・標準エラー・書いた木のバイト、`diff-versions.py`（作業中の版と各版）の終了コードと出力、`screen-gate.py` の終了コードと出力、`qa-to-pptx.py`（口なし・`--links`・`--groups`・両方・`--focus`）の終了コードと PPTX のバイト、screen-spec の `build-mock.py`（`--since` を含む）の終了コードと出力と HTML。**組を 2 つ回す**——旧（base の spec-loop と screen-spec）と新（192cf3fd の両方）、旧と組（base の screen-spec と 192cf3fd の spec-loop——古い screen-spec と組む経路。CR1-1） |
| 正規化した項目 | (1) 取り出した木と作業ディレクトリのパス（旧と新で取り出した場所が違う——比べる前に同じ文字列に置き換える）。(2) **`removed.csv` の種類が決まりに無いときの文言が並べる種類の一覧**（登録する種類が増えるので、旧の一覧と新の一覧は必ず違う——その 1 行の種類の一覧の部分だけを置き換え、終了コードと名指す場所（ファイル:行）・残りの文言は比べる）。**これは関係の無い違いではなく、表を登録しない正本でも変わる出力である**（1 パス目の Verifier の反証 V1-1）——外して回した結果を下に並べ、満たしていない受入基準として推奨に回した。(3) プラグインの版の文字列（plugin.json の `version`。モックが生成器の版を書く——版を上げる決まりで必ず変わり、振る舞いではない）。ほかは正規化しない |
| 回した場所 | リポジトリの外（scratchpad） |
| 結果 | 192cf3fd: 旧と新 422 件で違い **0 件**（`p2.out`）・旧と組 422 件で違い **0 件**（`p2combo.out`）・正規化 (2) を外すと旧と新で **37 件**（`p2nonorm.out`。正規化 (2) だけで消えるので、違いはその 1 行だけ）。陽性対照: 新の写しの `ROW_PARENTS` から遷移を外す変異で 416 件中 7 件（著者、685d05ce の時点）・qa-to-pptx の既定のラベルを変える変異で違いを検出（Verifier 1 パス目）・組の spec-loop に `ROW_TABLES = ALL_ROW_TABLES` を入れる変異で 17 件（Verifier 2 パス目）。本体はリポジトリの外に置き、残さない（一度きりの検証）。
**比べた範囲（2 パス目の指摘 CR2-3・CR2-4）**: 比べたのは上の 5 本の出力だけで、`check-signoff.py`・`build-proposal.py`・`scaffold.py`・`review-meeting.py`・screen-spec の `check-screens.py`・`mkdocs-pages.py`・`write-screens.py`・`survey-input-contract.py` は比べていない。
build-mock を判別しているのは試料 22 件（正本の試料 16・`--since` 6）だけで、生成した 400 件は画面の表の見出しが screen-spec の決まりと合わず、旧も新も同じ文言で断る。
**生成器に CR2-1・CR2-2 の形（removed.csv の `ファイル` の行がデザインの表のパスを名指す・`requirements/Design/data/tokens.csv` を置く）を混ぜて回すと、422 件のうち 95 件で違い、95 件ともその形を含む入力だった（含まない入力で違ったのは 0 件。`cr2.out`）**——違いは上の「マージ前の判断」の (b)・(c) |

### 承認済みの変更の一覧

承認済みの変更: なし

## マージ前の判断（線: マージ前の判断 = 推奨で決めて起票（後退・未達を含む））

- **満たしていない受入基準 11・12**——表を登録しない正本でも、決まりに反する入力 3 つの形で出力が変わる:
  (a) `removed.csv` に決まりに無い種類を書くと、文言が並べる決まりの種類の一覧に 5 つが増える（V1-1。終了コード・名指す場所は同じ）、
  (b) `removed.csv` の種類 `ファイル` の行がデザインの表のパスを名指すと、`merge-versions.py` の文言が変わり（どちらも 1）、`check-signoff.py` が 0 から 2 になる（CR2-1）、
  (c) 5 つのパスと大文字小文字だけ違う名前でファイルを置くと、重ね合わせが 0 から 1 になる（CR2-2）。
  - **まず直す条件に入るか**: 入らない——どれも登録そのものの帰結で（決まりの種類を並べる文言・一覧の表はファイルとしては消せない・綴り違いを断る守り。画面の表の登録 #1091 と同じ）、表を登録しない正本だけ古い扱いにする直しは、登録した正本の守りを外すか、正本ごとに文言を偽る。陽性対照を示せる直しの形が無い。
  - **推奨: マージする（翌朝に直す）**——確認の Issue での推奨は「直さない（承認済みの変更として受け入れる）」。理由: 変わるのは決まりに反する入力だけで、(a) は同じ終了コードと場所で文言の一覧が増えるだけ、(b)・(c) は止まる向きの変化（前は黙って通した形を断る）で、誤ってマージ・配布する向きの経路が無い。決まりに反しない正本では、422 件の差分テストで違い 0 件（旧と新・旧と古い screen-spec の組）。
  - **確認の Issue に写す材料**: 背景——上の (a)〜(c) と、示したコマンドと入力（(a) は差分テストの `DIFFTEST_NO_KINDS_NORM=1` の 37 件、(b) は v2 の removed.csv に `ファイル,requirements/design/data/tokens.csv,不要` の 1 行だけの正本で `check-signoff.py --version 2`、(c) は `docs/v1/requirements/Design/data/tokens.csv` だけの正本で `merge-versions.py`）。
    翌朝に直す手順——直すものは無い見込み（受け入れるなら計画の「承認済みの変更」に足す形の確認だけ）。直すと決めたら、`merge-versions.py` の `UNIT_FILES`・`KINDS` の扱いを表ごとに分ける設計の Issue を立てる。revert すると、デザインの表の登録・見た目の線・資料の口が全部戻る。直さないと、上の 3 つの形の文言・終了コードがこの版のまま残る。
- ほかに「マージ前に人が判断」・直すに入った狭いパスの指摘・実機確認の線の外の BLOCKED: なし（狭いパスは該当なし。BLOCKED なし）

## 未解決の判断・確認待ち

- 部品を消したら部品の仕様の行も消す——推奨で決めた（上の「方針」）。Issue が「決める」とした事項で、design-system の `references/tree.md` の「決めていないこと」の行を、決めた形で書き戻す。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周。訊かない）
- 1 パス目の指摘対応の起点: `6ab9a5fd`（1 パス目の関門に渡した時点の HEAD。成果物は `41dfcf2a` と同じ——その間は計画ファイルだけ）
- Verifier 1 パス目: 終点 41dfcf2a（＋計画だけの 6ab9a5fd）。**反証 1 件**（V1-1）。未確認と書いた項目あり（build-mock・build-proposal のテスト・版の検査を走らせていない）——2 パス目に当てさせる。報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1617-verifier-1-20261129T042340Z.md`（呼び出しの結果は「報告を届けずに終わった」の形、ファイルに終わりの印つきの報告）
- /code-review 1 パス目: 終点 6ab9a5fd（成果物は 41dfcf2a と同じ）。**指摘 8 件**（CR1-1〜CR1-8）。報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1617-code-review-1-20261129T045448Z.md`
  （その前に受入基準を渡さずに /code-review を 1 度起こしてしまった——背景で走った。関門には数えない。報告は届いていない）
- 手順 4 への差し戻し: 1 パス目の採否の表で「直す」の 6 件を直した（192cf3fd）。V1-1 は直せず、満たしていない受入基準として推奨に回す
- 割り目（2 パス目の前）: 割らない（cruise の周。訊かない）。残っているのは Verifier の当て直し（2 パス目）と /code-review 2 パス目の両方
- Verifier 2 パス目: 終点 c2c091e2（成果物は 192cf3fd）。**反証 0 件**（V1-1 は直せないとした判断を誠実と判定）。報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1617-verifier-2-20261129T051336Z.md`
- /code-review 2 パス目: 終点 c2c091e2。**指摘 5 件**（CR2-1〜CR2-5）。報告のファイル: `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1617-code-review-2-20261129T051336Z.md`
- 2 パス目の指摘対応の起点: c2c091e2 以降の計画ファイルのコミット。**成果物を直した行は 0 件**（CR2-1・CR2-2 は直せない——満たしていない受入基準として推奨に回す。CR2-3・CR2-4 は計画の記録と差分テストの本体（リポジトリの外）で直した。CR2-5 は残課題）
- 狭いパス: 該当なし（2 パス目で成果物を直した行が 0 件）
- PR: #1634。PR 側の CI は 7b5d3dc4 で全部緑（deploy は PR では skipping）
- 外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- 交絡を潰した手順: 差分テストの陽性対照——新の写しの `ROW_PARENTS` から遷移を外した変異（遷移の連鎖を外す）を同じ 400 seed に当て、7 件の入力で違いを検出した（変異の無い新では 0 件）。

## 既知の限界・決着済みの論点

### 2 パス目の指摘の採否

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| CR2-1: removed.csv の種類 `ファイル` の行がデザインの表のパスを名指すと（5 つのパスにファイルを置かず、5 種類も書かない正本）、`check-signoff.py` が 0 から 2 に・`merge-versions.py` の文言が変わる | 示せる（関門が base と 192cf3fd の取り出した木で走らせた——check-signoff は旧 rc=0「一致する」、新 rc=2「ファイルとしては消せない」） | 11・12 | 直す——を試みたが、直せない（登録した表は「ファイルとしては消せない」が決まりで（versions.md の「一覧の表はファイルとしては消せない」）、画面の表の登録 #1091 と同じ守り。表を登録しない正本だけ古い扱いにすると、登録した正本でファイルとして消せてしまう）。**V1-1 と同じく満たしていない受入基準として推奨に回す** |
| CR2-2: 5 つのパスと大文字小文字だけ違うパス（`requirements/Design/data/tokens.csv`）にファイルを置いた正本で、重ね合わせが 0 から 1 に変わる | 示せる（関門が base と 192cf3fd で走らせた——旧 rc=0、新 rc=1「大文字小文字・Unicode の正規化だけ違う名前は置かない」） | 11・12 | 直す——を試みたが、直せない（登録した表の綴り違いを断るのは #511・#1091 と同じ守りで、外すと区別しないファイルシステムでだけ表として開ける）。**満たしていない受入基準として推奨に回す** |
| CR2-3: 差分テストの「違い 0」は受入基準 11 の経路より狭い（check-signoff・build-proposal などを比べていない・生成器が CR2-1・CR2-2 の形を作らない） | 示せる（difftest.py の比べる出力と生成器） | 12 | 直す（成果物ではない）——差分テストの記録に比べた範囲を限定して書き、生成器に CR2-1・CR2-2 の形を足して回した結果を並べた（下の「差分テスト」の表の「結果」） |
| CR2-4: 生成した 400 件の正本は build-mock の比較に効いていない（画面の表の見出しが screen-spec の決まりと合わず毎回断る） | 示せる | 12 | 直す（成果物ではない）——記録に「build-mock を判別しているのは試料 22 件」と書いた |
| CR2-5: 提案書の PPTX の 項目・遷移 の頁にも鍵が出ない（前からの欠陥。#1617 はデザインの表の種類だけ直した） | 示せる | 無し（この周が持ち込んだものではない） | 残課題（画面の表の種類の PPTX を変えると、表を登録しない正本の生成物が変わる——直すなら別の Issue） |

### 1 パス目の指摘の採否

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V1-1: 差分テストの正規化 (2)（`removed.csv` の種類が決まりに無いときの文言の種類の一覧）が、表を登録しない正本でも変わる出力を隠している | 示せる——正規化 (2) を外して同じ 400 seed を回すと、416 件のうち 37 件で違う（`nonorm.out`）。正規化 (2) だけを戻すと 0 件なので、違いはその 1 行だけ | 11・12 | 直す——を試みたが、直せない（登録する種類が増えれば、決まりの種類を並べる文言は必ず変わる。終了コードと名指す場所は同じ）。**満たしていない受入基準として推奨に回す**（下の「マージ前の判断」） |
| CR1-1: 古い screen-spec（0.13.0）と今の spec-loop を組むと、表の無い v2 の正本・`--since` で build-mock が KeyError | 示せる（関門が base の screen-spec と HEAD の spec-loop で test-build-mock.py を走らせ、v2 と --since の試料が全部 2） | 11 | 直す——`ROW_TABLES` を画面の表の 3 つに戻し、デザインの表を足した一覧を `ALL_ROW_TABLES` にした。受入基準 15 |
| CR1-2: 提案書の PPTX でデザインの表の種類の頁に「変化」の列しか出ない（鍵の列を落とし、題が空） | 示せる（関門が `change_slides` に 3 行を渡して頁の文字を数えた） | 7 | 直す——題を持たないデザインの表の種類は鍵を題に入れる（画面の表の種類は今のまま）。受入基準 16。決着済みの論点「題の列は画面だけ——鍵で出る」の理由は PPTX の経路で偽だった |
| CR1-3: 見た目の線を spec-scope.md だけで変え、tree.md 864・req-loop 253・spec-review 165・469 が元の線のまま | 示せる（その行の文面） | 8 | 直す——4 か所に例外を書き、範囲を広げた（受入基準 14） |
| CR1-4: 差分テストの build-mock の部分が判別していない（生成した正本は build-mock が毎回断る・`--since` の試料を除いている） | 示せる（difftest.py の `load_mock_cases` と生成器の見出し） | 12（空振りの形） | 直す——差分テストの本体（リポジトリの外）に test-build-mock.py の `--since` の試料（git の正本を 1 度作り旧と新を同じ正本に当てる）を足し、古い screen-spec と新しい spec-loop の組でも回す |
| CR1-5: 計画の差分テストの表が「回したら書く」のまま・版の正規化が書かれていない | 示せる | 12 | 直す——記録を書いた |
| CR1-6: 部品の表（親を指す列を持たない）の見出しの誤りの文言が「部品を指す列」と言う | 示せる | 無し | 残課題（画面の表の文言は前から同じ形。表を登録しない正本の文言を変えないため、画面の表と同じ形にそろえたまま） |
| CR1-7: qa-to-pptx.py の docstring の `--links` の段落が「モック: <リンク>」の固定の文のまま | 示せる（docstring の文。後ろの段落は `--link-label` を説明している） | 無し | 残課題 |
| CR1-8: 対の口の無い `--link-label`・`--no-appearance-note` を、列検査を通らない表で渡すと 1 になる（docstring は 2） | 示せる | 9 | 直す——対の口の検査を表を読む前に移した |


- `パターン` の `使う部品`・`規則` の `対象` は連鎖させない（採らなかった: 複数の値のセルの一部を消すのは行の削除ではなく書き換えで、重ね合わせが行の中身を書き換えると、置いた版の行と重ねた全体の行が食い違う）。指す先が消えた参照の検査は design-system の側（#1618）。
- `diff-versions.py` の題の列は画面だけ（採らなかった: 部品・パターンの `名前` を題にするのは範囲の外。鍵で「どれが変わったか」は出る——Markdown の比較は鍵の列を持ち、PPTX はデザインの表の種類だけ鍵を題に入れる。CR1-2）。
- `ROW_TABLES` は画面の表の 3 つだけのまま（採った: screen-spec 0.13.0 以前の生成器がその全部を画面の表として回すので、名前と中身を変えない。全部は `ALL_ROW_TABLES`。CR1-1）。

## 関門の記録

```dev-loop-gates
周の base: bcfa72e6bbe63c33cc5b45c06402c63a7dfe6929
関門: Verifier 1 6ab9a5fd 反証=1
関門: /code-review 1 6ab9a5fd 指摘=8
関門: Verifier 2 c2c091e2 反証=0
関門: /code-review 2 c2c091e2 指摘=5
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
受入基準: 11 満たさない 判断=マージ前の判断（後退・未達を含む）
受入基準: 12 満たさない 判断=マージ前の判断（後退・未達を含む）
受入基準: 13 満たす
受入基準: 14 満たす
受入基準: 15 満たす
受入基準: 16 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 手順 8 の記録

- 切り分けの層: 学びは 1 つ——「登録の周の『振る舞いを変えない』は、決まりに反する入力の文言・終了コードまで含めて書くと、登録そのものの帰結で必ず破れる」。戻し先は親 Issue の書き方ではなく、この周の受入基準の書き方（手順 3）の問題で、作業者向けの層に足すほどの一般則かは 1 周では言えない——焼き戻さない。
- 効いた行: V-11（V1-1: 差分テストの正規化が表を登録しない正本でも変わる出力を隠していた）
- 効いた行: R-01（CR1-1: 古い screen-spec と組む経路——差分テストが旧どうし・新どうししか比べていなかった）
- 効いた行: R-02（CR1-2: PPTX の経路で決着の理由が偽）
- 効いた行: R-02（CR1-3: 見た目の線がスキルの本文に通っていない）
- 効いた行: R-01（CR1-4: 差分テストの build-mock の部分が判別していない）
- 効いた行: R-02（CR1-5: 計画の記録が書く前のまま）
- 効いた行: R-02（CR1-7: docstring の固定の文）
- 効いた行: R-02（CR1-8: 対の口の検査の順と docstring の食い違い）
- 効いた行: R-04（CR2-1: 実際に当てて check-signoff の 0→2 を示した）
- 効いた行: R-04（CR2-2: 実際に当てて綴り違いの 0→1 を示した）
- 効いた行: R-01（CR2-3: 差分テストの比べた範囲が主張より狭い）
- 効いた行: R-01（CR2-4: 生成した正本が build-mock に効いていない）
- 効いた行: R-02（CR2-5: 項目・遷移の PPTX にも鍵が出ない）

- この周の起票: 0 件（cruise の不在の周。推奨で決めた判断の確認の Issue は親が立てる——子は起票しない）
