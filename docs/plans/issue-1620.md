# Issue #1620: spec-loop: design-system の関門と、正本の根のディレクトリの名前を変える口

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1620`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue #1635・#1636 は閉じない・閉じるキーワードで指さない。

版の上げ方: spec-loop を minor（口を 2 つ足す。0.x なので minor。0.142.0 → 0.143.0）、dev-loop を minor（正本の根の名前を読む。2.27.0 → 2.28.0）、
design-system を patch（原本に口 3・5 が入ったことと下限を書き戻す。0.1.1 → 0.1.2）。**マージの直前に上げ直すときは、design-system の `references/spec-loop.md` の下限も spec-loop の上げ直した版に揃える**。

## 周の在り処

- ブランチ: `issue/1620-design-gate-and-canon-root`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1620`
- 起点: `6da38128`（`origin/main`）
- 周の base: `origin/main` → `6da3812872d1e0c55d63d0fc3d42b165b701dcf3`

## 着手の時点の数え直し（2026-11-29・6da38128）

Issue（2026-11-27 の数え）を、パスの文字列・正規表現の中の `docs` まで数え直した。コードで根を `docs` に決め打ちしている所:

| プラグイン | ファイル | 決め打ち |
| --- | --- | --- |
| spec-loop | `check-signoff.py` | `DOCS = "docs"`（照合の範囲・タグの一覧・作業ツリーの版） |
| spec-loop | `scaffold.py` | `DOCS = "docs"`（`DESIGN_PATH_IN_DOCS` も） |
| spec-loop | `check-frozen.py` | `DOCS = "docs"` |
| spec-loop | `build-proposal.py` | `signoff.DOCS`（上を読む） |
| spec-loop | `formal-baseline.py` | `frozen.DOCS`（上を読む） |
| spec-loop | `scaffold-estimate.py` | `scaffold.DOCS`（上を読む） |
| spec-loop | `autopilot-check.py` | `Path(project) / "docs"` |
| spec-loop | `intake-code.py` | `root / "docs"` |
| spec-loop | `review-meeting.py` | `root / "docs"` |
| spec-loop | `render-diagrams.py` | `root / "docs"` |
| spec-loop | `rework-metrics.py` | `ls-tree … -- docs`・`log -- docs/v*/…`・正規表現 `TABLE` |
| spec-loop | `templates/mkdocs/mkdocs.yml`（`init-mkdocs.py` が写す） | `docs_dir: docs` |
| dev-loop | `check-spec-writeback.py` | `root / "docs"` |
| dev-loop | `formal-sync.py` | `canon / "docs"`・`ls-tree … -- docs`・正規表現 `BASE_README` |

数え直して外れたもの: **screen-spec の `build-mock.py` は決め打ちではない**——`--since` の取り出しは渡された `docs` の git の接頭辞から取り、`tmp/"docs"` は一時ディレクトリの名前だけ。
`write-screens.py`・`mkdocs-pages.py` も渡された `docs`・MkDocs の `docs_dir` を読む。spec-loop の MkDocs のフック（`spec_loop_pages.py`）も `docs_dir` を読む。
ほかのスクリプト（`merge-versions.py`・`diff-versions.py`・`screen-gate.py`・`check-spec-exit.py`・platform-spec の 3 本など）は根を引数で受ける。
文書では spec-loop の `references/`（`versions.md` の「版は `docs/` 直下」ほか）と各スキルのコマンドの行の `docs`。

**複製の数**: 根の名前の読み方は spec-loop の `merge-versions.py` に 1 つ置き、spec-loop と screen-spec はそれを読む。dev-loop は spec-loop を読めないので
`check-spec-writeback.py` に写しを 1 つ持ち（`formal-sync.py` はそれを読む）、テストが原本と同じ試料で突き合わせる——複製は 2（原本と写し）。分けない理由: dev-loop の 2 本は spec-loop を相対パスで指せない（`spec-fingerprint.py` と同じ形）。
関門は `screen-gate.py` の形の 3 本目（`screen-gate.py`・`profile-gate.py` と見つけ方を写す——プラグインをまたいで読み込めないので写す前例のまま）。

## 変更範囲

触る:

- `plugins/spec-loop/scripts/design-gate.py` — 新規。デザインシステムの表の関門（口 3）
- `plugins/spec-loop/scripts/merge-versions.py` — 正本のディレクトリの名前を読む `canon_dir`（口 5 の原本）
- `plugins/spec-loop/scripts/check-signoff.py`
- `plugins/spec-loop/scripts/scaffold.py`
- `plugins/spec-loop/scripts/check-frozen.py`
- `plugins/spec-loop/scripts/build-proposal.py`
- `plugins/spec-loop/scripts/formal-baseline.py`
- `plugins/spec-loop/scripts/scaffold-estimate.py`
- `plugins/spec-loop/scripts/autopilot-check.py`
- `plugins/spec-loop/scripts/intake-code.py`
- `plugins/spec-loop/scripts/review-meeting.py`
- `plugins/spec-loop/scripts/render-diagrams.py`
- `plugins/spec-loop/scripts/rework-metrics.py`
- `plugins/spec-loop/scripts/init-mkdocs.py` — 雛形の `docs_dir` を根の名前で写す
- `plugins/spec-loop/templates/mkdocs/` — `docs_dir` の行と注釈
- `plugins/spec-loop/references/` — 正本の根（`versions.md` に節）・関門（`signoff-tags.md`・`tree.md`）
- `plugins/spec-loop/skills/*/SKILL.md` — 根の名前の 1 文・req-loop の関門・版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json`
- `plugins/dev-loop/skills/dev-loop/scripts/check-spec-writeback.py` — 根の名前の写し
- `plugins/dev-loop/skills/dev-loop/scripts/formal-sync.py`
- `plugins/dev-loop/skills/dev-loop/references/spec-writeback.md` — 根の名前の 1 文
- `plugins/dev-loop/skills/dev-loop/references/formal-sync.md` — 根の名前の 1 文
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック（`skill-metrics.py` が書き直す。dev-loop の `SKILL.md` の版の 2 行が変わるため）
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json`
- `plugins/design-system/references/spec-loop.md` — 口 3・5 が入ったこと・下限
- `plugins/design-system/README.md` — 段 5 の状態（必要なら）
- `plugins/design-system/references/tree.md` — ガイドの `docs/` とぶつかる項を、口 5 が入った形に（実装中に広げた——原本が「口 5 が入るまで含めない」と書いていた）
- `plugins/design-system/.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`
- `scripts/test-design-gate.py` — 新規
- `scripts/test-canon-dir.py` — 新規。根の名前を変えた正本で各スクリプトが正本を見つけること・写しの突き合わせ
- `scripts/test-merge-versions.py` — デザインシステムの名前の見張りの例外に `scripts/design-gate.py`
- `scripts/test-*.py` — 既存の回帰テストのうち、変えた口に当たるもの（必要なら試料）
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — 新しいスクリプトとテストの項
- `docs/plans/issue-1620.md`

触らない:

- design-system の検査そのもの（`check-design-system.py`）——#1618。関門はそれを子のプロセスで呼ぶだけ
- screen-spec のスクリプト——数え直しで決め打ちが無いと分かった（上の表）
- spec-review・scaffold・check-spec-exit への関門の配線——Issue は req-loop とサインオフの前の確かめだけを求め、design-system は spec-review・scaffold を使わない（design-system の `references/spec-loop.md` の「どの段を使うか」）
- プラグインの description（JSON 2 箇所）——カタログの紹介は変わらない

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）

## 推奨で決めた仕様の穴（線: 仕様の穴 = 推奨で決めて起票）

| # | 穴 | 選択肢 | 推奨（決めた値） | 理由 |
| --- | --- | --- | --- | --- |
| H1 | 根の名前をどこに書くか（と行の名前） | (a) 正本の `CLAUDE.md` の行 `正本のディレクトリ: <名前>` (b) 環境変数 (c) 専用のファイル | (a)。行の名前は `正本の根` にしない——spec-loop は「正本の根」をリポジトリの根の意味で 40 か所以上使っている（`review-meeting.py` の `<正本の根>` など） | Issue が挙げた形で、spec-loop は既に正本の `CLAUDE.md` の行（`TLC の呼び方:`）を読む。環境変数は正本ごとに持てず、別の周の dev-loop にも届かない |
| H2 | 行の形と、受ける名前 | (a) 1 つのパスの部分だけ（`/`・`\`・空白・`.`・`..` を断る）(b) 入れ子のパスも受ける (c) 英数字で始まり英数字・`.`・`_`・`-` だけ | (c)（1 パス目の指摘 CR1-5 で (a) から狭めた） | 版のパスは `<根>/v<n>/` の 1 段で数えている。名前は git の pathspec・YAML の値・正規表現にそのまま入るので、`#`・`*`・`[`・先頭の `:` を通すと黙って別のものを指す（`docs_dir: #ds` は YAML のコメント） |
| H3 | 行が 2 本以上・形が違うとき・`CLAUDE.md` が読めないとき | (a) 判定していない（各スクリプトの 2 など）で止める (b) 最初の行を使う (c) 既定の `docs` に落ちる | (a)。ただし `CLAUDE.md` が無い・ディレクトリ・UTF-8 で読めないが行が無いときは `docs`（1 パス目の指摘 CR1-1 で決め直した） | 黙って `docs` を読むと、名前を変えた正本を「無い」と読む——Issue の受入基準が禁じる形。行が無いと分かる `CLAUDE.md` で止めると、spec-loop を使わないリポジトリで dev-loop の PR の前の 2 本が止まる |
| H4 | dev-loop の 2 本をこの Issue で扱うか | (a) 扱う (b) 分ける | (a) | Issue の受入基準（案）が dev-loop の 2 本を名指す。分けると、名前を変えた正本の製品のリポジトリで 2 本が黙って 0 を返す期間が残る |
| H5 | 関門が呼ぶ design-system の検査の名前と引数 | (a) `scripts/check-design-system.py <docs> [--upto <n>] --spec-loop <根>`（design-system の `references/review.md` の名前・screen-spec の形）(b) 別の名前 | (a) | design-system の原本が名前と終了コードの分け方（0・1・2・3・4）を決めている。引数は spec-loop の見つけ方の 1（`--spec-loop`）に合わせる |
| H6 | 関門を配線する段 | (a) req-loop とサインオフの前の確かめだけ (b) spec-review・scaffold・抜ける条件 1 にも | (a) | Issue と原本の口 3 が名指すのは 2 つだけで、design-system は spec-review・scaffold を使わない |
| H7 | タグの時点を読むスクリプト（照合・提案書・凍結・作り直しの数）が根の名前をどの時点から読むか | (a) 作業ツリーの `CLAUDE.md` (b) タグの時点の `CLAUDE.md` | (a) | 1 つの名前で今の正本を読むのがふつうで、途中で根を改名した正本は想定しない（下の「既知の限界」に書く） |

## 受入基準（不変条件 × 経路）

経路（入口一覧）: 関門は `design-gate.py` の CLI（req-loop の手順 3・4 とサインオフの前の確かめが呼ぶ）。
根の名前は、根を自分で決める入口の全部——spec-loop の `check-signoff.py`・`build-proposal.py`・`check-frozen.py`・`formal-baseline.py target`・`scaffold.py`（書く生成・`--dry-run`・`--check`・`--red-check`）・`scaffold-estimate.py`・
`autopilot-check.py`（画面の表の点検）・`intake-code.py rows`・`review-meeting.py`（`notes`・`rows`・`groups`）・`render-diagrams.py`（書き出し・`--check`）・`rework-metrics.py`・`init-mkdocs.py`、
dev-loop の `check-spec-writeback.py`・`formal-sync.py`（`touched`・`rerun`・`check`）。根を引数で受けるスクリプトは、渡された名前のまま動く（変えない）。

| # | 不変条件 | 経路 | 守り方 | 証明 |
| --- | --- | --- | --- | --- |
| 1 | デザインの表（`requirements/design/data/` の 5 つ）が無い正本では、関門は重ね合わせもせず何も出さずに 0 で、design-system を探さない | `design-gate.py` | 表の有無を先に見る | `test-design-gate.py`（探したら印を書く偽物） |
| 2 | 表があれば、表の下（`requirements/design/` の `.csv`・`.md`）の未決定の印を design-system が無くても 1 にし、design-system の検査を子のプロセスで呼んで 0→0・1/3→1・2→2・4→4・知らないコード→2 に読み替え、出力を `design-system: ` を前に付けて全部写す。1 を 4・2 より強くする | 同上 | `screen-gate.py` の形 | 同上（陽性対照: 同じ正本で画面の関門は 0） |
| 3 | 表があるのに design-system が見つからなければ 4。名指した（引数・環境変数）ものが design-system でなければ、ほかを探さずに 4 | 同上 | 見つけ方 | 同上 |
| 4 | spec-loop で design-system の名前を持つのは `scripts/design-gate.py` だけ（植えると見つかる陽性対照） | spec-loop のファイル全部 | 見張りの例外 | `test-merge-versions.py` |
| 5 | req-loop とサインオフの前の確かめが関門を呼ぶと書いてある（4・2 で止まる・起票の候補の行を読む） | 文書 | 文面 | 関門が読む |
| 6 | 正本の `CLAUDE.md` に `正本のディレクトリ:` の行が無い正本は、今までどおり `docs/` で動く——出力と生成物が変わらない | 上の根を決める入口の全部 | 既定 `docs` | 既存の回帰テスト全部 ＋ 下の差分テスト |
| 7 | `正本のディレクトリ: <名前>` の正本では、spec-loop の根を決める入口の全部が `<名前>/v<n>/` を正本として読む（黙って「無い」と読まない）——`docs/` を置かずに名前の側にだけ版を置いた正本で、`docs` の正本と同じ判定・生成になる | 同上（spec-loop） | `merge-versions.py` の `canon_dir` | `test-canon-dir.py`（陽性対照: 行を外すと「無い」側に倒れる） |
| 8 | 同じ正本で dev-loop の `check-spec-writeback.py` と `formal-sync.py` が正本・モデルを見つける（`docs` だけを探して 0 を返さない） | dev-loop の 2 本 | 写しの `canon_dir` | `test-canon-dir.py`（陽性対照: 行を外すと 0「該当なし」に倒れる） |
| 9 | 行が 2 本以上・名前の形が違う（`/`・`\`・空白・`.`・`..`・空）・`CLAUDE.md` が読めないとき、どの入口も黙って `docs` を読まず、判定していない側（各スクリプトの判定していない終了コード）で止まり、理由を名指す | 同上 | `CanonDirError` | `test-canon-dir.py` |
| 10 | dev-loop の写しの読み方が spec-loop の原本と同じ試料で同じ結果（名前か拒否）を返す | 写し | 突き合わせ | `test-canon-dir.py`（写しを崩す陽性対照） |
| 11 | `init-mkdocs.py` が名前を変えた正本に雛形を写すとき、`mkdocs.yml` の `docs_dir` がその名前になる（無い正本では今と同じバイト） | `init-mkdocs.py` | 写すときに置き換える | `test-canon-dir.py`・`test-init-mkdocs.py` |
| 12 | 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト | — | 下の「差分テスト」 |
| 13 | 版を 3 箇所で揃えて上げる（spec-loop・dev-loop・design-system） | `check-plugin-versions.py`・`check-version-bump.py` | — | `check-all.py`・PR 側の CI |

この環境では証明できないもの: なし（どれもテストと差分テストで当たる）。BLOCKED: なし（design-system の検査はまだ無いが、関門の判定は偽の検査で全部の終了コードを当てられる——本物と組むのは #1618 の周）。
生成物: なし——このリポジトリの生成物（図の書き出し・設計ドキュメント §8.2 の生成ブロック）は触らない。dev-loop の `SKILL.md` は版の 2 行だけ変わる（`skill-metrics.py --check` は `check-all.py` が回す）。
プロパティテスト: なし（根の名前の読み方は行の有無・本数・名前の形の有限の分岐で、試料で全部の組を当てる。関門は終了コードの対応表）

## 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `6da3812872d1e0c55d63d0fc3d42b165b701dcf3`（`git archive` でリポジトリの外に取り出す） |
| 新 | `700212eaf6315088644e7bdd4865d2638777be1e`（2 パス目の指摘対応の後。`git archive` で取り出す。その後のコミットは計画ファイルだけ）。前に `52cb4f56`・`e348bcae`・`46eabc20` でも回した（どれも違い 0 件。ただし `CLAUDE.md` は 5 通りだけ——下の訂正） |
| 入力の出どころ | 生成——seed 0〜59 で正本の git リポジトリを 60 件作る（`docs/` の下に版 1〜3・画面の表の有無・仕様のケースの有無・形式検査のモデルの記録の有無・drawio の有無・`removed.csv`・`暫定反映`・形に合わない版の名前 `v02`。`CLAUDE.md` は 無い／ほかの行だけ／フェンスの中に `正本のディレクトリ:`／行頭でない `- 正本のディレクトリ:`／`正本の根: x`／UTF-8 で読めない（`# Caf\xe9`）／ディレクトリ／cp932 で鍵の無い本文 の 8 つから（後の 3 つは 2 パス目の指摘 V2-R3 の後に足した。60 件での数は 7・8・6・10・10・7・4・8）。サインオフとリリースのタグの有無・タグの後の直し）。各正本に 15 の入口を旧と新の両方で当てる——計 900 組。旧の終了コードは 0・1・2・3 が混ざる（記録の `CODES` の行） |
| 比べる出力 | 正本のディレクトリを自分で決める入口の全部——spec-loop の `check-signoff.py`・`build-proposal.py`・`check-frozen.py`・`formal-baseline.py target`・`scaffold.py --dry-run`・`scaffold-estimate.py list`・`autopilot-check.py` の `screen_spec_state`・`intake-code.py rows --dry-run`・`review-meeting.py notes`・`render-diagrams.py --check`・`rework-metrics.py`・`init-mkdocs.py`（`--dry-run` と書く形）、dev-loop の `check-spec-writeback.py`・`formal-sync.py` の `find_models`・`base_models`——の終了コード・標準出力と標準エラー・正本の中で足された／変わったファイル（`init-mkdocs.py` は書いた木の全部） |
| 正規化した項目 | (1) 正本の根と取り出した木のパス（旧と新で場所が違う）。(2) 7〜40 桁の 16 進（git の SHA——同じ seed でもコミットの時刻で違う）。ほかは正規化しない |
| 回した場所 | リポジトリの外（scratchpad） |
| 結果 | 900 組のうち違い **0 件**（`700212ea`。8 通りの `CLAUDE.md`）。**訂正**: 前の記録は `52cb4f56` の回を「7 通り」と書いたが、本体に通りを足す編集は背景で走らせたコマンドの中で失敗しており、その回も 5 通りだった（V2-R3）。**陽性対照（著者）**: 新の写しの `merge-versions.py` の `CANON_DIR_DEFAULT` を `"doc"` にする変異で、seed 0〜2 の 45 組のうち 37 組が違った（spec-loop の 12 の入口で違いが出る。dev-loop の 2 本は写しを持つので変わらない——変異が原本だけに入るため）。`e348bcae` は UTF-8 で読めない・ディレクトリの `CLAUDE.md` で止まった（CR1-1。その回の入力に入れていなかった）——`700212ea` はその 2 通りと cp932 の本文でも旧と同じ |

### 承認済みの変更の一覧

承認済みの変更: なし

## マージ前の判断（線: マージ前の判断 = 推奨で決めて起票（後退・未達を含む））

- **受入基準 6 と 9 が、`CLAUDE.md` が UTF-8 で読めない・ディレクトリの形で食い違う**——9 は「`CLAUDE.md` が読めないときは止まる」、6 は「行が無い正本は今までどおり」。
  1 パス目の指摘 CR1-1（spec-loop を使わないリポジトリで dev-loop の PR の前の 2 本が止まる後退）を直すために **6 を採った**: 行が無いと読み取れる `CLAUDE.md`（UTF-8 で読めないが鍵の行が無い・ディレクトリ）は `docs`、
  UTF-8 で読めず鍵の行がある・権限で読めないなら止まる（H3）。**9 の文言どおりには満たさない形**——`# Caf\xe9` だけの `CLAUDE.md`・ディレクトリの `CLAUDE.md` で止まらない。
  - **推奨: マージする**——止まらないのは「行が無い」と分かる形だけで、名前を変えた正本を「無い」と読む形（9 が防ぎたいもの）は残らない。直す前に赤・直した後に緑は採否の表の CR1-1。
  - **2 パス目と狭いパスで分かった、9 の文言の外の形**: UTF-8 で読めない `CLAUDE.md` は、鍵の語を UTF-8・cp932・EUC-JP・UTF-16（LE・BE）にしたバイト列がどこかにあれば止まる（V2-R1・CR2-1 で直した）。
    **それ以外の符号化（UTF-32・GB18030・Big5・ISO-2022-JP）で書いた鍵の行は `docs` と読む**（狭いパスの N-F2）。
  - **まず直す条件に入るか**: 入らない——9 の文言どおりにする直し（UTF-8 で読めない `CLAUDE.md` は全部止める）は、1 パス目の CR1-1 の後退（spec-loop を使わないリポジトリで dev-loop の PR の前の 2 本が 2 で止まる）を戻し、6 を破る。両方を満たす直しの形が無い。
  - **確認の Issue に写す材料**: 背景——上の食い違いと、示したコマンド（`# Caf\xe9` の `CLAUDE.md` のリポジトリで `check-spec-writeback.py <base>` が base 0・e348bcae 2・直した後 0）。
    翌朝に直す手順——9 の文言を「行がありうる `CLAUDE.md` が読めないとき」に直すか（受け入れる）、9 を採って 6 の例外にするか（`canon_dir` の `undecodable` の分岐を戻す）。戻すと、UTF-8 でない `CLAUDE.md` を持つすべてのリポジトリで dev-loop の 2 本が 2 で止まる。
    関門の記録は `受入基準: 9 満たさない 判断=マージ前の判断（後退・未達を含む）`。
- ほかに「マージ前に人が判断」・直すに入った狭いパスの指摘・実機確認の線の外の BLOCKED: なし（狭いパスの指摘は記録だけ 2 件・捨てる 1 件——上の表）

## 未解決の判断・確認待ち

- 上の「推奨で決めた仕様の穴」の H1〜H7（確認の Issue は親が立てる）

## 関門の進捗（再開点）

- 割り目（手順 4・6）: 割らない（cruise の周——訊かない）
- 手順 4: 済み（実装 `6d897769`・`46eabc20`・`e348bcae`。`check-all.py` は `e348bcae` で緑——109 本中 19 本を回し 90 本は CACHED、その前の回で 105 本の回帰テストが OK）
- 1 パス目: Verifier と `/code-review` に `e348bcae`（の後の計画ファイルだけのコミット）を渡す。1 パス目の指摘対応の起点: `364be4230d3b335ab1f61538ba2959221faba0fa`（1 パス目の関門に渡した時点の HEAD）
- 1 パス目の結果: Verifier 反証 1 件・`/code-review` 指摘 6 件（採否は下の表。直すのは 4 件）。指摘対応 `52cb4f56`。`check-all.py` 緑（68 本を回し、ほかは CACHED）。差分テストを `52cb4f56` で回し直した（違い 0 件）
- 2 パス目: Verifier と `/code-review` に `52cb4f56` の後の計画ファイルだけのコミットを渡す（手順 5 の当て直しと手順 6 の 2 パス目の両方）。base は同じ `6da38128`
- 2 パス目の結果: Verifier 反証 3 件（直す 2）・`/code-review` 指摘 8 件（直す 2）。指摘対応 `d450b1e0`・`700212ea`。`check-all.py` 緑（68 本を回し、ほかは CACHED）。差分テストを `700212ea` で回し直した（違い 0 件）
- 狭いパス: `cff7a3ab` → `700212ea` に別ティアの Verifier を 1 回——反証 3 件（記録だけ 2・捨てる 1。上の表）。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1620/gate-1620-narrow-1-20261129T095717Z.md`
- PR #1638。PR 側の CI は全部通った（20 pass・deploy は skipping）。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い——`external-reviews.py` が 3）
- 関門の報告のファイル（2 パス目）: Verifier `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1620/gate-1620-verifier-2-20261129T090728Z.md`・
  `/code-review` `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1620/gate-1620-code-review-2-20261129T090728Z.md`
- 関門の報告のファイル（1 パス目）: Verifier `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1620/gate-1620-verifier-1-20261129T080753Z.md`・
  `/code-review` `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1620/gate-1620-code-review-1-20261129T080753Z.md`
- 交絡を潰した手順: 差分テストの陽性対照（上の「差分テスト」の結果）。双子の正本のテストは、行を外した対照で全部の入口が違う結果になることを見る（`test-canon-dir.py`）

## 既知の限界・決着済みの論点

### 狭いパスの指摘（採否は人間が決める——不在の周の線で振り分けと推奨を下の「マージ前の判断」に書く）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 振り分け（`references/found-lines.md`） |
| --- | --- | --- | --- | --- |
| N-F1 | 回帰テストが鍵の語の探し方の部品（表の `utf-8`・語にコロンを含めない・ファイル全体を探す）を判別しない——変異 M5・M8・M10 が素通り（陽性対照つき） | 示せる（変異が緑のまま。陽性対照は Verifier の出力） | 無し（コードは正しく、試料の穴） | 記録だけ（試料の穴） |
| N-F2 | UTF-32・GB18030・Big5・ISO-2022-JP で書いた鍵の行は `docs` と読む | 示せる（Verifier の出力） | 9 の文言（`CLAUDE.md` が読めないときは止まる）——6 と 9 の食い違いの延長 | 記録だけ（実際の利用でまず起きない符号化。周の前の main には正本のディレクトリの読み方そのものが無く、後退でもない）。下の「マージ前の判断」の 9 の行に足す |
| N-F3 | 差分テストの入口 `review-meeting.py notes` は 60 件すべてが会の記録の無いことで 2 になり、根の読み方を判別しない | 示せない——`notes` は会の記録を読む前に `merged(root)` で正本のディレクトリを読む（`review-meeting.py` の `notes` の 1 行目）。読み違えれば「正本の <名前>/ が無い」で止まり文言が変わるので、判別はしている | 無し | 捨てる（確かめて成り立たなかった） |

### 2 パス目の指摘の採否（線: 直す線 = 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V2-R1 | Verifier: CR1-1 の直しが、cp932・UTF-16 で書いた `正本のディレクトリ: ds` の行を持つ `CLAUDE.md` を黙って `docs` と読む穴を作った（`e348bcae` までは拒否していた） | 示せる——`canon_dir` が `cp932 docs`・`utf-16 docs`（Verifier の出力。著者も再現） | 9 | 直す——UTF-8 で読めないときは、UTF-16・cp932・EUC-JP で読んだ本文に鍵の語があれば拒否（原本と写し）。試料 4 件を足した。直す前（その分岐を外す変異）は赤 `cp932 で書いた行は拒否: 'docs' ≠ '拒否'` ほか、直した後は緑 |
| V2-R2 | Verifier: 名前の形が YAML の型（`null`・`true`・`123`）を通し、`init-mkdocs.py` が `docs_dir: null` と書きうる | 示せない（走らせた出力ではない——この環境に PyYAML・MkDocs が無いと Verifier が書いている） | 無し（示せないので） | 残課題 |
| V2-R3 | Verifier: 差分テストの入力が CR1-1 の分岐（UTF-8 で読めない・ディレクトリの `CLAUDE.md`）を踏まない | 示せる——差分テストの本体の `CLAUDE_VARIANTS` は 5 通りのままだった（著者が足したつもりの編集は、背景で走らせたコマンドの中で失敗していた——記録の「7 通り」は誤り） | 12（差分テストの入力が受入基準 6 の形を覆わない） | 直す——本体に UTF-8 で読めない・ディレクトリ・cp932 で鍵の無い `CLAUDE.md` の 3 通りを足して回し直し、記録を書き直す |
| CR2-1 | /code-review 2: V2-R1 の直しはファイル全体をほかの符号化で読めたときしか効かず、cp932・EUC-JP の行の後に UTF-8 が混ざる・BOM の無い UTF-16-BE・末尾が欠けた UTF-16 で `正本のディレクトリ: ds` を黙って `docs` と読む | 示せる——混ざった試料で `d450b1e0` の `canon_dir` が `docs`（/code-review の出力。著者も再現） | 9 | 直す——鍵の語を UTF-8・cp932・EUC-JP・UTF-16-LE・UTF-16-BE にしたバイト列がファイルのどこかにあれば拒否（原本と写し）。試料 4 件を足した。直す前（`d450b1e0`）は `docs`、直した後は拒否 |
| CR2-2 | /code-review 2: 差分テストの記録が `d450b1e0` の後を書いていない（「新」が `52cb4f56`・「7 通り」）。受入基準 9 の文言も H2 で狭めた形に直っていない | 示せる（記録と本体・コミットの時刻の食い違い） | 12 | 直す——最後の終点で 60 件を回し直して記録を書き直す。**受入基準 9 の文言は直さない**——受入基準を書き換えられるのは人間だけで、狭めた名前の形は 9 が挙げる形を全部含む（9 の文言どおりに拒否する）ので食い違いは無い |
| CR2-3 | /code-review 2: `init-mkdocs.py` が `mkdocs.yml` の在る正本でも `canon_dir` を読み、行が 2 本ある `CLAUDE.md` では `--hook` の登録まで 2 で止まる | 示せない（行が 2 本ある `CLAUDE.md` はこの周の前には意味を持たない形で、受入基準 9 のとおり止まる側に倒れる） | 無し | 残課題 |
| CR2-4 | /code-review 2: spec-loop を使わないリポジトリでも `CLAUDE.md` が権限で読めない・symlink のループなら dev-loop の 2 本が 2 | 示せる（自分を指す symlink の試料。まれな形） | 無し（9 のとおり止まる側。6 は読める正本の話） | 残課題 |
| CR2-5 | /code-review 2: 複数行の HTML コメントの中の `正本のディレクトリ:` の行も読む（`.claude/dev-loop.md` の読み方と食い違う） | 示せる（試料） | 無し（決まり——コードフェンスの外の行頭——のとおりの読み方） | 残課題 |
| CR2-6 | /code-review 2: `design-gate.py --upto` が版の数より大きくても、デザインの表が無ければ黙って 0（`screen-gate.py` の写しで同じ形） | 示せる（試料） | 無し（1 のとおり表が無ければ 0） | 残課題 |
| CR2-7 | /code-review 2: `CLAUDE.md` の `test-canon-dir.py` の項の入口の数が古い（spec-loop の 12 → 14） | 示せる（文言） | 無し | 残課題 |
| CR2-8 | /code-review 2: `check-frozen.py` の `DOCS = "docs"` が読む側の無い定数になった | 示せない（いまの挙動は変わらない） | 無し | 残課題 |

- 狭いパスの起点: `cff7a3ab821a2f5a4917b65abdd2a8090d1dbb85`（2 パス目の指摘対応を始める直前の HEAD）。終点: `700212eaf6315088644e7bdd4865d2638777be1e`（V2-R1 の直し `d450b1e0` と CR2-1 の直し）。
  **順序の注記**: V2-R1 の直し `d450b1e0` は `/code-review` 2 パス目を起こす前にコミットしたので、`/code-review` 2 パス目はそれを含む木（終点 `d450b1e0`）を見た。狭いパスは起点から終点までの両方の直しに当てる

### 1 パス目の指摘の採否（線: 直す線 = 既定）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| V1-F1 | Verifier: 差分テストと回帰テストが、`scaffold.py` の `set_root` が `DESIGN_PATH_IN_DOCS`（`<正本のディレクトリ>/design/sources.csv`）を名前に追従させるかを判別しない | 示せる——`DESIGN_PATH_IN_DOCS = "docs/" + DESIGN_PATH` の変異が `test-canon-dir.py` を通った（Verifier の出力） | 7（判定・生成が同じ——証明の手段が欠けていた） | 直す——双子の正本に `<名前>/design/sources.csv` を置き、入口「scaffold.py のデザインの正本の参照」を足した。直す前（変異）は赤 `docs=0 'docs/design/sources.csv' / design-system=0 'design/sources.csv'`、直した後は緑 |
| CR1-1 | /code-review: spec-loop の正本でないリポジトリでも、`CLAUDE.md` が UTF-8 で読めない・ディレクトリなら dev-loop の `check-spec-writeback.py`・`formal-sync.py check` が 2 で止まる | 示せる——`# Caf\xe9` の `CLAUDE.md` のリポジトリで `check-spec-writeback.py <base>` が旧 0・新（e348bcae）2 | 6・12（行の無い正本は今までどおり） | 直す——`canon_dir`（原本と写し）は行があるときだけ UTF-8 で読めないことを拒否し、ディレクトリは `docs`。直した後は 0。試料 2 件を足した（変異で赤） |
| CR1-2 | /code-review: dev-loop の規範（`spec-gap.md` の起票先と比べる範囲の pathspec・`absent-lines.md`・`SKILL.md` の formal-sync.md を読む条件）に `docs/v<n>` の決め打ちが残る | 示せない（文書の読み違いの可能性。名前を変えた正本で回した周の実物は無い） | 無し（受入基準は 2 本のスクリプト） | 残課題（振り分けは手順 8 で） |
| CR1-3 | /code-review: 出力・docstring の文言に `docs` の決め打ちが残る（`check-spec-writeback.py` の judge の `where`・`autopilot-check.py` の項目の文・`check-frozen.py`・`render-diagrams.py` の docstring の「標準ライブラリだけ」など） | 示せない（走らせた出力ではない。判定・終了コードは変わらない） | 無し | 残課題 |
| CR1-4 | /code-review: `autopilot-check.py ops` が、正本のディレクトリの名前を決められないとき screen-spec の点検を黙って一覧から落として 0 | 示せる——行を 2 本書いた正本で `ops` が 0・理由なし（`scratchpad/1620/cr14.py`） | 9（理由を名指す） | 直す——理由を出して 4（判定できなかった）。双子の正本の入口に `ops` を足した（直す前は赤） |
| CR1-5 | /code-review: 名前の形の検査が緩い——`#ds`（YAML のコメント）・`ds[1]`（pathspec の glob）・先頭の `:` を通す | 示せる——`正本のディレクトリ: #ds` で `init-mkdocs.py` が `docs_dir: #ds` を書く（YAML では値が無い）。決まりを読めば決まる形 | 11（`docs_dir` がその名前になる）・7 | 直す——名前を「英数字で始まり英数字・`.`・`_`・`-` だけ」に狭めた（原本と写し）。試料 6 件を足した（緩めると赤） |
| CR1-6 | /code-review: コードフェンスを読み飛ばす処理が spec-loop の中で `check-tlc.py` の `scan_declarations` と 2 つ目の写しになった | 示せない（将来片方だけ直したときの食い違い） | 無し | 残課題 |

- 根を途中で改名した正本（古いタグは `docs/` に版を持ち、作業ツリーの `CLAUDE.md` は新しい名前）は、照合・提案書・凍結・作り直しの数がタグの時点を新しい名前で読む——H7。想定しない
- 根の名前が spec-loop の使う根の下のディレクトリ（`build/`・`scaffold/`・`design/`）と同じ名前のときの衝突は断らない——H2 は形だけを見る

## 関門の記録

```dev-loop-gates
周の base: 6da3812872d1e0c55d63d0fc3d42b165b701dcf3
関門: Verifier 1 0ea902a1 反証=1
関門: /code-review 1 0ea902a1 指摘=6
関門: Verifier 2 cff7a3ab 反証=3
関門: /code-review 2 d450b1e0 指摘=8
関門: 狭いパス cff7a3ab 700212ea 反証=3
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 満たす
受入基準: 8 満たす
受入基準: 9 満たさない 判断=マージ前の判断（後退・未達を含む）
受入基準: 10 満たす
受入基準: 11 満たす
受入基準: 12 満たす
受入基準: 13 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 手順 8 の記録

- 切り分けの層: この周は 2 つの口（関門・正本のディレクトリの名前）を 1 周で入れ、関門は 2 パスと狭いパスで正本のディレクトリの読み方（符号化の扱い）に指摘が集中した。
  親 Issue の書き方に戻すなら「口 5 を spec-loop と dev-loop で分ける」より「`CLAUDE.md` の読み方を 1 つの道具にする」が効くが、それは CR1-6 の残課題（`check-tlc.py` の `scan_declarations` との写し）で、この周では戻さない。
- 学び（作業者向け）: 背景で起こしたコマンドの中の前置きの処理（`python3 - <<EOF` の編集）が失敗しても、背景の待ちの出力の印は後ろの処理の終了コードだけを言うので、失敗が見えない——差分テストの入力の編集が効いていないまま記録を書いた（V2-R3）。前置きの処理は前面で走らせて結果を見てから背景に回す。
- 効いた行: V-11（V1-F1: 差分テストと回帰テストがデザインの正本の参照の追従を判別しない）
- 効いた行: R-04（CR1-1: spec-loop を使わないリポジトリで UTF-8 でない CLAUDE.md が dev-loop の 2 本を止める——実測）
- 効いた行: なし（CR1-2: dev-loop の規範の docs の決め打ち——経路の数え直し）
- 効いた行: R-02（CR1-3: 出力と docstring の docs の決め打ち）
- 効いた行: なし（CR1-4: autopilot-check.py ops が黙って落とす）
- 効いた行: なし（CR1-5: 名前の形が緩い）
- 効いた行: なし（CR1-6: フェンスの読み方の写し）
- 効いた行: V-01（V2-R1: cp932・UTF-16 の鍵の行を docs と読む）
- 効いた行: V-03（V2-R2: 名前が YAML の型を通す）
- 効いた行: V-11（V2-R3: 差分テストの入力が CR1-1 の分岐を踏まない）
- 効いた行: R-04（CR2-1: 符号化が混ざった CLAUDE.md の鍵を見落とす——実測）
- 効いた行: R-01（CR2-2: 差分テストの記録が最後の終点を覆わない）
- 効いた行: なし（CR2-3: init-mkdocs.py が mkdocs.yml の在る正本でも canon_dir を読む）
- 効いた行: なし（CR2-4: CLAUDE.md の symlink のループ）
- 効いた行: R-04（CR2-5: HTML コメントの中の行も読む）
- 効いた行: なし（CR2-6: design-gate.py の --upto の範囲）
- 効いた行: R-02（CR2-7: CLAUDE.md の入口の数）
- 効いた行: なし（CR2-8: check-frozen.py の使われない定数）
- 効いた行: V-05（N-F1: 鍵の探し方の部品を試料が判別しない）
- 効いた行: V-03（N-F2: UTF-32 などの符号化の鍵の行）
- 効いた行: V-11（N-F3: 差分テストの review-notes の入口）

### 周の途中の課題の振り分け（`references/found-lines.md`。線: 周の途中の課題 = 外に出す）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| dev-loop の規範（`spec-gap.md`・`absent-lines.md`・`SKILL.md`）の `docs/v<n>` の決め打ち | #1620 /code-review 1 パス目（CR1-2） | 示せない（名前を変えた正本で回した周の実物が無い） | 記録だけ——名前を変えた正本はまだ無い（design-system の #1618 以降で作られる）。実際に回して誤ったら起票する |
| 出力・docstring の `docs` の決め打ち | #1620 /code-review 1 パス目（CR1-3） | 示せない（文言） | 記録だけ（文言） |
| フェンスの読み方の写し（`check-tlc.py` と `canon_dir`） | #1620 /code-review 1 パス目（CR1-6） | 示せない | 記録だけ |
| 名前が YAML の型（`null`・`true`・`123`）を通す | #1620 Verifier 2 パス目（V2-R2） | 示せない（MkDocs で走らせていない） | 記録だけ |
| `init-mkdocs.py` が `mkdocs.yml` の在る正本でも名前を読んで止まる | #1620 /code-review 2 パス目（CR2-3） | 示せない（この周の前に意味を持たない形） | 記録だけ |
| `CLAUDE.md` が権限で読めない・symlink のループで dev-loop の 2 本が 2 | #1620 /code-review 2 パス目（CR2-4） | 示せる（試料） | 記録だけ（実際の利用でまず起きない形） |
| HTML コメントの中の `正本のディレクトリ:` の行も読む | #1620 /code-review 2 パス目（CR2-5） | 示せる（試料） | 記録だけ（決まりどおりの読み方。食い違いは文言） |
| `design-gate.py --upto` の範囲の外を表の無い正本で黙って 0 | #1620 /code-review 2 パス目（CR2-6） | 示せる（試料） | 記録だけ（`screen-gate.py` と同じ形。打ち間違いの版はまれ） |
| `CLAUDE.md` の `test-canon-dir.py` の項の入口の数が古い | #1620 /code-review 2 パス目（CR2-7） | 示せる（文言） | 記録だけ（文言） |
| `check-frozen.py` の使われない `DOCS` | #1620 /code-review 2 パス目（CR2-8） | 示せない | 記録だけ |
| 鍵の探し方の部品を試料が判別しない | #1620 狭いパス（N-F1） | 示せる（変異が緑） | 記録だけ（試料の穴） |
| UTF-32・GB18030・Big5・ISO-2022-JP の鍵の行を `docs` と読む | #1620 狭いパス（N-F2） | 示せる | 記録だけ（実際の利用でまず起きない符号化。9 の文言との食い違いは「マージ前の判断」） |

- この周の起票: 0 件（cruise の不在の周。推奨で決めた判断の確認の Issue は親が立てる——子は起票しない。振り分けで直すに入った行は無い）
