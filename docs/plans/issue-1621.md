# Issue #1621: design-system: レビューのスキルと判定役

**不在の周（cruise #1632 の子。`/dev-loop:cruise 1632 --absent`）。** 線の出所: 利用者の確認（起動時・2026-11-29T03:30:40Z）。
確かめた線: 直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / マージ = 関門を通ればマージ（配布の確認あり。マージは親がする）/ 周の途中の課題 = 外に出す /
マージ前の判断 = 推奨で決めて起票（後退・未達を含む）/ 実機確認: 線なし（止まる）。
子は PR を作り（`Fixes #1621`）、PR 側の CI を見るところまで。台帳は書かない。割り目では訊かない（cruise の周）。確認の Issue は親が立てる。
確認の Issue #1635・#1636・#1639〜#1642・#1644〜#1651・#1653〜#1664 は閉じない・閉じるキーワードで指さない。

直す線: 既定（出所: cruise の確かめた線）。

版の上げ方: design-system を minor（レビューのスキル・判定役・記録の検査を足し、検査の出力に候補の出どころを足す。0.x なので minor。0.3.0 → 0.4.0）。spec-loop・dev-loop・screen-spec は触らない。
**マージの直前に上げ直すときは、main の先端の design-system の版から minor で 1 つ上げる**（`plugin.json`・`marketplace.json`・`skills/init/SKILL.md` と `skills/review/SKILL.md` の 2 行ずつ）。

## 周の在り処

- ブランチ: `issue/1621-design-system-review`
- worktree: `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1621`
- 起点: `d36b46f5`（`origin/main`）
- 周の base: `origin/main` → `d36b46f5d6fb658986158aae2766f449e3606303`

## 前の周から引き継ぐ前提

- #1618（PR #1643）: `check-design-system.py`（0/1/2/3/4。起票の候補の行 `起票の候補: `）・表の形。
- #1619（PR #1652）: 生成器。`check-design-system.py` の `Checker` を読み込んで使う形。
- #1620（PR #1638）: spec-loop の関門 `design-gate.py`（検査の出力の行を `design-system: ` を前に付けて写す。req-loop がその `起票の候補: ` を読む）・正本のディレクトリの名前。

## 変更範囲

触る:

- `plugins/design-system/agents/state-checker.md` — 新規。状態の判定役
- `plugins/design-system/agents/accessibility-checker.md` — 新規。アクセシビリティの判定役
- `plugins/design-system/agents/rule-checker.md` — 新規。規則の判定役
- `plugins/design-system/skills/review/SKILL.md` — 新規。レビューのスキル
- `plugins/design-system/scripts/check-design-review.py` — 新規。記録の形の検査（`check`）と抜ける条件（`exit`）
- `plugins/design-system/scripts/check-design-system.py` — 記録の定数（`references/review.md` の写し）と、指摘の表の候補を起票の候補に出す・番号を Q&A 表に照らす部分
- `plugins/design-system/references/review.md` — 1 周・判定役の確定・レビューの記録・抜ける条件・形式検査を使わない・スクリプト・機械の検査の表の行
- `plugins/design-system/references/spec-loop.md` — 「決めていないこと」を「予算側のタグ」に（下の推奨で決めた穴）
- `plugins/design-system/README.md` — 中身の表・状態
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/.claude-plugin/plugin.json` — 版・description
- `.claude-plugin/marketplace.json` — 版・description
- `scripts/test-check-design-review.py` — 新規
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストの登録
- `CLAUDE.md` — design-system の項（判定役・スキル・スクリプト・テスト）
- `docs/plans/issue-1621.md`

触らない:

- spec-loop（`design-gate.py`・`check-findings-csv.py`・req-loop を含む）——読み込むだけ。spec-loop は design-system に依存しない。req-loop が判定役の候補を読む経路は、既存の関門の出力（`起票の候補: `）を使い、spec-loop に口を足さない
- screen-spec・platform-spec・dev-loop
- ドキュメントのサイト（#1611）・引き渡し（#1622）・`references/handoff.md`
- 判定役を呼ぶ eval（`claude` を起こして課金する。CI から呼ばない）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本ではない）
差分テスト: なし（機能の追加。`check-design-system.py` に足した分は指摘の表があるときだけ働き、無いときの出力は既存の回帰テスト `test-check-design-system.py` の範囲のまま——「振る舞いを変えない」を受入基準に置かない）

## 複製の数

- 記録の列・判定役の名前・振り分けの値・置き場所: 原本 `references/review.md`、写し `check-design-system.py` の定数（`check-design-review.py` は読み込む）——複製 2。判定役の名前は `agents/*.md` のファイルの名前と `skills/review/SKILL.md` の `subagent_type` にも現れる（4 箇所）。テストが全部を突き合わせる。
- 抜ける条件: 原本 `references/review.md` の「レビューを抜ける条件」、写し `check-design-review.py` の docstring と実装、要約 `skills/review/SKILL.md` の description・`CLAUDE.md`——複製 4。テストは実装を試料で見る（文の突き合わせはしない）。
- 分けない理由: #1618・#1619 と同じ（決まりは人が読む原本、判定はスクリプト、要約は起点で読まれる）。

## 推奨で決めた仕様の穴（線: 仕様の穴 = 推奨で決めて起票）

| # | 穴 | 選択肢 | 推奨（決めた値） | 理由 |
| --- | --- | --- | --- | --- |
| H19 | 判定役の数と名前（`review.md` の「判定役の案」） | (a) 案の 3 体（`state-checker`・`accessibility-checker`・`rule-checker`） (b) 状態とアクセシビリティの 2 体（規則は人が見る） (c) 1 体にまとめる | (a) | 案のまま。規則の判定役は spec-loop の Domain Checker に当たり、社内規約・既存の製品との食い違いは状態・アクセシビリティの観点と別の照合先を引く。観点を分けると盲点を共有しにくい |
| H20 | 判定役の候補を req-loop に渡す経路（`review.md` の「1 周」の 3・4） | (a) 記録の指摘の表に候補を書き、`check-design-system.py` が `Q&A` の空いた候補の行を `起票の候補: ` に出す（spec-loop の関門が写すので、req-loop の今の手順がそのまま読む。起票したら番号をその行の `Q&A` の列に書く） (b) spec-loop の req-loop に判定役の候補を読む口を足す (c) スキルの報告で利用者に渡し、手で req-loop に渡してもらう | (a) | spec-loop に口を足さない（spec-loop は design-system に依存しない）。req-loop は関門の出力の候補を 1 件ずつ起票して番号を印に添える手順を既に持つ。候補が起票されたかが記録に残り、抜ける条件で数えられる |
| H21 | 記録の置き場所と形（`review.md` の「判定役の報告と指摘の記録の形」） | (a) ガイドのリポジトリの根の `design-review/v<n>.csv`（実行の記録）・`v<n>-findings.csv`（指摘の表）。spec-review の記録と同じ考え方で、正本のディレクトリの外 (b) 正本の版の中（`design-system/v<n>/review/`） (c) 記録を持たない | (a)。列は `review.md` の「レビューの記録」 | 正本の版の中に置くと、版の重ね合わせとサインオフの照合に混ざる（spec-review が `spec-review/` を `docs/` の外に置くのと同じ理由）。記録が無いと抜ける条件を機械で判定できない |
| H22 | spec-loop の指摘の表（`check-findings-csv.py`）を読み込むか | (a) 読み込まず、design-system が自分の表の形と検査を持つ (b) spec-loop の検査を判定役と区分で引数を取る形に直して読み込む | (a) | spec-loop の検査は判定役の名前・6 つの区分（`仕様を直す`・`実装に渡す` を含む）を決め打ちにし、`回` を spec-review の記録に結ぶ。直すと spec-loop が design-system の判定役を知ることになる |
| H23 | 振り分けの区分 | (a) `共有の Q&A 表の候補`・`内部の Q&A 表の候補`・`退ける`（と `確かめられない` の行の `-`） (b) spec-loop の 6 つの区分のまま | (a) | 表の値を決めるのは決定者で、レビューのスキルは表を直さない（`仕様を直す` に当たる区分が無い）。範囲の外・実装に渡すは、デザインシステムの表の外の話なので退ける（理由を書く） |
| H24 | レビューを抜ける条件（`review.md` の「機械の検査が 0 で、最後のレビューの指摘が全部振り分け済み、の形を基にする」） | (a) 機械の検査が 0・記録の形・最後の回で 3 体が報告し `確かめられない` が無い・候補が全部起票されて反映された（`REFLECTED`） (b) (a) に加えて最後の回の指摘が 0 件 (c) 基のまま（機械の検査 0・最後の回が全部振り分け済み） | (a) | (b) は判定役が毎回何かを挙げうるので終わらない（dev-loop の関門の実測と同じ）。(c) は候補を起票しないまま抜けられる。`暫定反映` は spec-loop の条件 1 と同じく反映に数え、サインオフの照合が止める |
| H25 | 形式検査（部品の状態の遷移）を使うか | (a) 今は使わない（遷移を表に持たないので、モデルが表の外の決めごとになる） (b) 状態の判定役が TLC で遷移を書き起こす | (a) | 部品の仕様の表は状態ごとの行で、遷移の列が無い。遷移を表に持たせるときに決め直す |
| H26 | 予算側のサインオフのタグ（`budget-<k>`）が何に合意するか（`spec-loop.md` の「決めていないこと」） | (a) その版を配って使う側に移す費用を持つ人（ガイドの運用の責任者・UI プロファイルの持ち主の代表）が、その版の範囲（版の差分）と移す費用（引き渡しの Issue の数と使う側が版を上げる時期）に合意する。金額は置かない (b) 決定者が 2 つのタグを形だけ付ける (c) spec-loop の照合を 1 つのタグで通す口を足す | (a)。2 つのタグを同じ人が付けてもよい | 照合が 2 つのタグを求める形を変えずに、予算側のタグに中身を持たせる。(c) は spec-loop を変える。(b) は承認の意味が無い |
| H27 | 判定役を呼べない・機械の検査が 1 のときのスキルの振る舞い | (a) 黙って飛ばさずに止まる（1 は表の形を直すのが先） (b) 呼べた判定役だけで記録する | (a) | 飛ばした回を記録すると抜ける条件の「3 体が報告」を偽で満たす経路になる |

## 不変条件と経路（受入基準）

入口（この周の成果物を呼ぶ・読むもの）: `check-design-review.py check`・`exit`・`check-design-system.py`（spec-loop の `design-gate.py` が子のプロセスで呼び、req-loop がその出力を読む）・判定役の定義（`Agent` の `subagent_type` が `design-system:<名前>`）・レビューのスキル（`/design-system:review`）・`check-plugin-versions.py`（全プラグインの `agents/`）。

| # | 不変条件 | 破りうる経路 | 守り方 |
| --- | --- | --- | --- |
| A1 | 判定役 3 体が design-system の `agents/` にあり、`tools:` が `Read, Grep, Glob, Bash` の許可リストで `model:` を持たない | 定義の追加・変更 | `check-plugin-versions.py`（既存の歯止め）と、新しいテストの突き合わせ（崩す陽性対照つき） |
| A2 | 判定役の名前が原本（`review.md`）・`agents/` のファイルと frontmatter の `name`・スキルの `subagent_type`（名前空間つき）・本体の `JUDGES` で一致する | どれか 1 つの変更 | テストの突き合わせ（崩す陽性対照つき） |
| A3 | 記録の形の検査（`check`）が `review.md` の「レビューの記録」の列と値の決まりの全部を違反（1）にし、正しい記録・指摘の表の無い記録で 0、実行の記録が無ければ 2 | `check` | テストの試料（列と値ごとに 1 つずつ崩す）と変異 |
| A4 | 抜ける条件（`exit`）が 4 つの条件を全部満たすときだけ 0、どれかを満たさなければ 3 で、満たさない条件を全部出す。記録の形の違反は 1・版の名指しの誤りは 2・spec-loop が見つからなければ 4 | `exit` | テストの試料（条件ごとに崩す・全部満たす・`暫定反映`・前の回の `確かめられない` の陽性対照）と変異 |
| A5 | 機械の検査が、作業中の版の指摘の表の `Q&A` の空いた候補の行を、起票する表と番号の書き先を添えて `起票の候補: ` に出す（終了コードは変えない）。番号のある行は Q&A 表に照らす（無ければ違反・反映していなければ警告）。退けた行・作業中でない版の表・見出しの違う表からは出さない | `check-design-system.py`・spec-loop の `design-gate.py` | テストの試料（本物の `design-gate.py` が行を写すこと）と変異 |
| A6 | 2 つのスクリプトがファイルを書かない（`__pycache__` も）・Q&A の番号を振らない | どの呼び出しも | テストのどの試料でも実行の前後で一時ディレクトリの全部のバイトが同じ |
| A7 | 本体の定数（記録の列・置き場所・`機械の検査`・`確かめたか`・`振り分け` の値）が `review.md` と一致する | 原本と写し | テストの突き合わせ（崩す陽性対照つき） |
| A8 | 予算側のタグの決定が `spec-loop.md` の「予算側のタグ」に書かれ、「決めていないこと」から外れ、`review.md` の「1 周」の 7 がそこを指す。ほかの原本に古い指し先（`spec-loop.md` の「決めていないこと」）が残らない | 原本 | grep と `check-skill-pointers.py` |
| A9 | レビューのスキルが、機械の検査 → 重ねた全体 → 判定役（別ティア・名前空間つき・ツールの確かめ）→ 振り分け → 記録 → `check` → `exit` の手順を持ち、Q&A 表・表・散文を書かず、番号を振らず、commit せず、`exit` が 0 のときだけ抜けたと言う。指し先が実在する | スキル | `check-skill-pointers.py`・読む |
| A10 | 版が 4 箇所（`plugin.json`・`marketplace.json`・2 つの `SKILL.md`）で 0.4.0、description の JSON 2 箇所が同じ | 版と説明 | `check-plugin-versions.py`・`check-version-bump.py`・`check-description-sync.py` |
| A11 | スクリプトがリポジトリの外で単体で動く（`python3 -I`） | 呼び出し | テストが写したプラグインを `-I` で走らせる |
| A12 | `CLAUDE.md`・`README.md` の記述が実物と食い違わない | 文書 | 読む・`check-duplicate-counts.py` |

### 必須要件の掛け算

- 受入基準を Verifier と `/code-review` の両方に渡す × 1 パス目と 2 パス目 = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。

### 証明できないもの（未証明）

- 判定役が実際の表に対して有用な指摘（状態の抜け・WCAG の不足・規則との食い違い）を返すか——判定役の定義はこの版を配るまでプラグインのキャッシュに無く、名前空間つきの `subagent_type` で起こせない。`claude` を起こす eval は CI から呼ばない。人のレビューに回す。
- レビューのスキルを通しで回したときの振る舞い（判定役を別ティアで起こし、振り分けて記録する）——同じ理由で、配る前のスキルを `/design-system:review` で起こせない。
- req-loop が判定役の候補の行（「起票した番号をこの行の Q&A の列に書く」）に従って番号を指摘の表に書くか——req-loop はスキル（LLM の手順）で、関門の出力の候補を起票して番号を印に添える手順は持つが、指摘の表の列に書くことは req-loop の本文に無い。テストは候補の行が関門の出力に写るところまでを見る。

### 生成物の該当判定

この周の成果物に生成物は無い（記録はガイドのリポジトリが持つ）。このリポジトリの生成物（図・`skill-metrics.py` の生成ブロック）は触らない——`skill-metrics.py --check` と `check-diagram-freshness.py` は `check-all.py` で回る。

プロパティテスト: なし（記録の形の検査と抜ける条件は、列ごとの決まった値と行どうしの参照・回の連番で、往復・冪等性・等価性・数値の境界の型を持たない。値の組は試料で列ごとに崩して網羅する）

## 未解決の判断・確認待ち

- 推奨で決めた穴 H19〜H27（PR コメントに選択肢・推奨・理由。確認の Issue は親が立てる）。

## 関門の進捗（再開点）

- 割り目（手順 4）: 割らない（cruise の周）。
- 実装の歯止め: `check-all.py`（run-serial 越し）で 113 本が緑（失敗 0）。PR だけの歯止め（`check-version-bump.py`・`check-description-sync.py`——`Skip-description-sync:` の trailer つき・`check-plan-scope.py`・`check-plan-counts.py`）も緑。
- 参考（受入基準ではない）: `state-checker.md` を汎用の体（sonnet）に読ませ、欠陥を 3 つ仕込んだ表に当てた 1 回——3 つとも挙げた（報告 `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1621/gate-1621-smoke-state-checker.md`）。
- 1 パス目: Verifier と `/code-review` に渡す。base `d36b46f5`。1 パス目の指摘対応の起点: `eb8a3ef1a60e9ae5a2712ca6ac457867778417dc`（1 パス目の関門に渡す時点の成果物の HEAD）
  - Verifier 1（`dev-loop:dev-loop-verifier`・sonnet）: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1621/gate-1621-verifier-1-20261129T161954Z.md`——反証 0 件（読んだ行数 195 は `wc -l` と一致）
  - `/code-review` 1（high）: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1621/gate-1621-code-review-1-20261129T161954Z.md`——指摘 7 件（採否は下の表。直す 2 行: CR1-1・CR1-5）
  - 委譲の仕方: Verifier には差し込みを済ませた全文のファイル（`prompt-verifier-1.md`）を読ませた。`/code-review` には要点を引数に貼り、全文はファイル（`prompt-review-1.md`）を読ませた（報告の中身から、受入基準 A1〜A12 で見たことが分かる）
- 1 パス目の指摘対応: CR1-1・CR1-5 を直す。陽性対照は採否の表。指摘対応のコミット `55658b8f8e7e92062e06f44a1021d83ac5e3b623`
- 割り目（手順 6・2 パス目の前）: 割らない（cruise の周）。残っているのは手順 5 の当て直し（Verifier 2）と手順 6 の 2 パス目（`/code-review` 2）の両方
- 2 パス目: Verifier と `/code-review` に渡す。base は同じ `d36b46f5`。2 パス目の指摘対応の起点（狭いパスの起点）: `55658b8f8e7e92062e06f44a1021d83ac5e3b623`
  - Verifier 2: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1621/gate-1621-verifier-2-20261129T163406Z.md`——反証 0 件（読んだ行数 215 は `wc -l` と一致）
  - `/code-review` 2: 報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1621/gate-1621-code-review-2-20261129T163406Z.md`——指摘 4 件（採否は下の表。直す 2 行: CR2-1・CR2-2）
- `check-all.py`（1 パス目の指摘対応の後・run-serial 越し）: 113 本のうち 28 本を回し `test-intake-code.py` だけが赤——「このリポジトリの作業ツリーを変えていない」。走っている間に親が計画ファイルを書いたため（試料が作業ツリーの状態を前後で比べる）。単独で回し直して緑（試料 37 件・変異 46 件）。不安定なテストではなく、親の書き込みが交絡（以後、検査を回している間は計画ファイルを書かない）
- 2 パス目の指摘対応: CR2-1・CR2-2 を直す。陽性対照は採否の表。指摘対応のコミット `93c6e340edef65bfd384b658247a44b3935b645c`
- 狭いパス: 2 パス目の指摘対応の起点 `55658b8f8e7e92062e06f44a1021d83ac5e3b623`・終点 `93c6e340edef65bfd384b658247a44b3935b645c`。報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/1621/gate-1621-narrow-1-20261129T165437Z.md`
  - 結果: 反証 0 件（読んだ行数 231 は `wc -l` と一致）。Verifier が設計した変異 7 本は赤（index を空・`None`・違うキーにする 4 本と、未回答を警告にしない・確認中を反映扱い・無い番号を警告に降格の 3 本）。
    素通りした変異 2 本（下の「狭いパス」の表 N-1・N-2）——どちらも警告の側で、受入基準を破る実害は示せない
  - `check-all.py`（2 パス目の指摘対応の後・run-serial 越し。検査の間は計画ファイルを書かない）: 113 本のうち 22 本を回し失敗 0（91 本は CACHED）
- PR #1665（先端 `a7a931c5` で PR 側の CI が全部通った——成功 20・skip 1（deploy））。外部レビュー: 該当なし（`.claude/dev-loop.md` に `外部レビュー:` の宣言が無い。`external-reviews.py` の終了コード 3）。関門の結果・推奨で決めた穴・振り分けは PR コメントに書いた
- 交絡を潰した手順: 直した 4 行（CR1-1・CR1-5・CR2-1・CR2-2）の陽性対照は、同じ新しいテストの試料を直す前の本体（`git archive` で外に出した `eb8a3ef1`・`55658b8f` の本体）と直した後の本体で走らせ、前で赤・後で緑（設定は本体だけを変えた）。
  `test-intake-code.py` の赤は、検査の間に親が計画ファイルを書いたことが原因と特定した（単独で回し直して緑——不安定なテストではない）。

```dev-loop-gates
周の base: d36b46f5d6fb658986158aae2766f449e3606303
関門: Verifier 1 eb8a3ef1a60e9ae5a2712ca6ac457867778417dc 反証=0
関門: /code-review 1 eb8a3ef1a60e9ae5a2712ca6ac457867778417dc 指摘=7
関門: Verifier 2 55658b8f8e7e92062e06f44a1021d83ac5e3b623 反証=0
関門: /code-review 2 55658b8f8e7e92062e06f44a1021d83ac5e3b623 指摘=4
関門: 狭いパス 55658b8f8e7e92062e06f44a1021d83ac5e3b623 93c6e340edef65bfd384b658247a44b3935b645c 反証=0
受入基準: A1 満たす
受入基準: A2 満たす
受入基準: A3 満たす
受入基準: A4 満たす
受入基準: A5 満たす
受入基準: A6 満たす
受入基準: A7 満たす
受入基準: A8 満たす
受入基準: A9 満たす
受入基準: A10 満たす
受入基準: A11 満たす
受入基準: A12 満たす
マージの反映: ドキュメントとプラグインの配布
```

## 既知の限界・決着済みの論点

直す線は既定——「示せる」かつ「破る受入基準がある」行だけ直す。

### 1 パス目（Verifier 反証 0 件・`/code-review` 指摘 7 件）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR1-1 | 候補の行・違反の行が名指す行番号が CSV のレコードの順で、`案` のセルが複数行だと物理的な行とずれる（req-loop が違う行に番号を書く） | 示せる——`/code-review` の P10。陽性対照: 足した試料「検査の候補の行番号がセルの中の改行でずれない」「セルの中の改行で行番号がずれない: check 1」が `eb8a3ef1` の本体で赤 | A5（番号の書き先を添える） | 直す——`csv_records`（`reader.line_num` でレコードの始まりの行）を両方のスクリプトで使う |
| CR1-2 | 指摘の表の `Q&A` が Q&A 表に無いと機械の検査が違反（1）にし、生成器（`build-outputs.py`）と関門が止まる。記録を正本の外に置いた（H21）のに、検査の終了コードに混ざる | 示せる——`/code-review` の P1・P5 | 無し（A5 は「無ければ違反」と書いている——基準どおりの振る舞い） | 残課題（線は既定。受入基準は周の途中で変えない。PR コメントに推奨「警告にとどめる——`exit` の条件が止める」と書く） |
| CR1-3 | スキルの手順 2 は検査の 1 を「表の形が壊れている」と読むが、CR1-2 の経路では直すのは記録 | 示せる（CR1-2 と同じ試料で、スキルの文） | 無し | 残課題（CR1-2 と一緒に直すもの） |
| CR1-4 | 原本の「スクリプト」が `check` の終了コード 4 と版の誤りの 2 を書いていない（docstring にはある） | 示せる——`/code-review` の P4 | 無し（A3・A12 は `review.md` の終了コードの列挙を言わない） | 残課題 |
| CR1-5 | 記録の CSV の空行を「列の数（0）」の違反にする（spec-loop の `merge-versions.py` は空行を飛ばす） | 示せる——`/code-review` の P2。陽性対照: 足した試料「空行を飛ばす: check 0」「検査が空行を飛ばす: 0」が `eb8a3ef1` の本体で赤 | A3（正しい記録で 0） | 直す——`csv_records` が空行を飛ばす |
| CR1-6 | 機械の検査が指摘の表の番号の形を振り分けに関係なく `Q-`・`D-` とも通す（`check` は 1 にする） | 示せる——`/code-review` の P3 | 無し（A5 の「Q&A 表に照らす」は満たす。形は `check` が見る——docstring どおり） | 残課題 |
| CR1-7 | 判定役の定義の根拠の例（`component-specs.csv CS-003 …`）と、スキルが渡す形（`requirements/design/data/<表> …`）が違う | 示せない（振る舞いを起こしていない。読んで確かめた） | 無し | 残課題 |

### 2 パス目（Verifier 反証 0 件・`/code-review` 指摘 4 件）

| # | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- |
| CR2-1 | `exit` が版を git の index の綴りで読まず、大文字小文字を区別しない FS でディスクの上だけ `V2/` の正本を v1 と決めて「抜けた（0）」を返す | 示せる——`/code-review` が一時リポジトリで再現。陽性対照: 足した試料 `index_spelling` が `55658b8f` の本体で 0（期待 3）、直した後に 3 | A4（全部満たすときだけ 0） | 直す——`tracked` の index を `find_versions` に渡す（`Checker.placed()` と同じ） |
| CR2-2 | 機械の検査が、指摘の表の番号のある候補の行のうち未回答の Q&A に警告を出さない（`reference()` は回答のある未反映だけ警告） | 示せる——`/code-review` が実測。陽性対照: 足した試料「検査が未回答の番号を警告にする」が `55658b8f` の本体で赤 | A5（反映していなければ警告） | 直す——指摘の表の行は `状態` が `REFLECTED` でなければ警告（`review.md` の行も揃える） |
| CR2-3 | 機械の検査の見出しの警告が行番号を `:1` と決め打ち（先頭の空行でずれる）・空のファイルも「見出しが違う」と言う | 示せる（`/code-review` が実測） | 無し（候補を出さないことは守る。警告の文言だけ） | 残課題 |
| CR2-4 | デザインの表が無い正本で `exit` が候補の行ごとに「機械の検査が表を読めなかった」と言う（無いのであって読めなかったのではない） | 示せる（`/code-review` が実測） | 無し（終了コード 3 は正しい。文言だけ） | 残課題 |

記録だけ（`/code-review` 2 の補足）: req-loop の本文は、関門の候補の番号を「印に添える」と書くが、正本の外の `design-review/` の指摘の表に書けとは言わず、別の記録（`reviews/<日付>/notes.csv`）を書き換えない前例を持つ——req-loop が書かなければ、抜ける条件の 4 つ目は人が番号を書くまで満たせない。計画の未証明の 3 つ目のとおり。
（Verifier 2 の軽微な所見: 記録のセルの前後の空白を `.strip()` で許す——受入基準を破る実害は示せない。記録だけ）

不安定なテスト: test-token-metrics.py（PR 側の CI の build） — 1 回目: 落ちた（先端 `5197363f`。変異テストの試料の書き込みで `PermissionError: /tmp/tm-test-*/mutant-*/projects/repo-a/locked.jsonl`）／回し直し: 緑（`gh run rerun 46288301787 --failed`）／根因: 不明（この周の差分は token-metrics を触らない——`git diff d36b46f5 -- scripts/test-token-metrics.py scripts/token-metrics.py` が空。同じ中身の 1 つ前の先端 `a7a931c5` では緑）

### 狭いパス（反証 0 件・素通りした変異 2 本）

採否は「人間が決める」（`SKILL.md` 手順 6）。`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）` の線で、`references/found-lines.md` の「振り分け」に掛けた。

| # | 指摘 | 実物で失敗を示せるか | 振り分け | 推奨と後退の分け方 |
| --- | --- | --- | --- | --- |
| N-1 | 変異「`暫定反映` も警告にする」が素通りする——指摘の表の番号が `暫定反映` のとき警告しないことを守る試料が無い（本体は正しい。Verifier が自作の試料で陽性対照を取った） | 示せる（試料の穴） | 記録だけ（試料の穴） | マージする——後退ではない（本体は正しく、終了コードも変わらない） |
| N-2 | 変異「`removed.csv` で消した番号を違反にする」が素通りする——その試料が無い（陽性対照は取れなかった——`removed.csv` は v2 以降が要り、試料の組み方が v1 固定） | 示せない（陽性対照なし） | 記録だけ（試料の穴の疑い） | マージする——後退ではない |

- 判定役の名前は `review.md` の案の「状態の判定役」などを英語の名前（`state-checker` など）にした——spec-loop の判定役の名前（`red-team`・`domain-checker`）と同じ形。決着: 採った（理由: `subagent_type` とファイルの名前に使う）。
- 指摘の表の `Q&A` の列は req-loop が書く——req-loop の手順は spec-loop の中で、この周は変えない。req-loop は関門の候補の行の「番号をこの行の Q&A の列に書く」を読んで従う（候補の行が書き先を言う）。決着: 採った（H20）。req-loop がその文に従うかは、spec-loop の req-loop の手順（「起票した番号をその印に添える」）の解釈に依る——未証明の側。

## 手順 8（経験の還元）

### 周の途中の課題の振り分け（`references/found-lines.md`）

| 行 | 出所 | 実物で失敗を示せるか | 振り分け |
| --- | --- | --- | --- |
| 指摘の表の `Q&A` の番号が Q&A 表に無いと機械の検査が違反（1）にし、生成器と関門が止まる（CR1-2） | #1621 /code-review 1 パス目 | 示せる（合成の試料） | 記録だけ（req-loop が今起票した番号を書き損じる形は実際の利用でまず起きない。推奨: 警告にとどめる——`exit` の条件が止める） |
| スキルの手順 2 が検査の 1 を「表の形が壊れている」とだけ読む（CR1-3） | #1621 /code-review 1 パス目 | 示せる（同上） | 記録だけ（CR1-2 と同じ） |
| 原本の「スクリプト」が `check` の 4 と版の誤りの 2 を書かない（CR1-4） | #1621 /code-review 1 パス目 | 示せる | 記録だけ（文言。docstring にはある） |
| 機械の検査が指摘の表の番号の形を振り分けに関係なく通す（CR1-6） | #1621 /code-review 1 パス目 | 示せる（合成の試料） | 記録だけ（まれな書き方。`check` が 1 にする） |
| 判定役の定義の根拠の例とスキルが渡す形が違う（CR1-7） | #1621 /code-review 1 パス目 | 示せない | 記録だけ（文言） |
| 機械の検査の見出しの警告の行番号が `:1` の決め打ち・空のファイルも「見出しが違う」（CR2-3） | #1621 /code-review 2 パス目 | 示せる | 記録だけ（文言） |
| デザインの表が無い正本で `exit` が「表を読めなかった」と言う（CR2-4） | #1621 /code-review 2 パス目 | 示せる | 記録だけ（文言。終了コードは正しい） |
| 記録のセルの前後の空白を許す | #1621 Verifier 2 パス目 | 示せる | 記録だけ（まれな書き方） |
| `暫定反映` の番号を警告しないことを守る試料が無い（N-1）・`removed.csv` の番号の試料が無い（N-2） | #1621 狭いパス | N-1 は示せる・N-2 は示せない | 記録だけ（試料の穴） |
| index の綴りの試料は大文字小文字を区別する FS（CI の Linux）では走らない | #1621 実装 | 示せる | 記録だけ（試料の穴。手元の macOS で当てた） |
| req-loop が判定役の候補の番号を正本の外の指摘の表に書くか（`/code-review` 2 の補足——書かなければ抜ける条件の 4 つ目は人が番号を書くまで満たせない） | #1621 /code-review 2 パス目 | 示せない（req-loop の振る舞いを起こしていない） | 記録だけ（推奨で決めた穴 H20 の確認の材料に写す） |

直すの行は無い（起票の候補・`要確認` は無い）。推奨で決めた穴 H19〜H27 は確認の Issue にする材料（親が立てる）。

### 学び

- 切り分けの層: 戻す先は無い——レビューのスキル・判定役・記録の検査を 1 周に入れたのは段 6 の Issue の切り方どおりで、指摘は記録の読み方（行番号・空行・版の綴り）に集中した。切り方を変えても同じ読み方の作業は残る。
- 作業者向けの層: 検査を回している間に計画ファイルを書くと、作業ツリーの状態を前後で比べる回帰テスト（`test-intake-code.py`）が赤になる——この周で起きた。親の手順の注意で、焼き戻す先の文書は無い（`CLAUDE.md`・Skill は変えない。cruise の `references/parallel.md` の「負荷による偽の失敗」と同じ型）。
- spec-loop の CSV の読み方（空行を飛ばす・index の綴りで版を読む）を design-system が自分で持つと、同じ手当てを 1 つずつ落とす（CR1-5・CR2-1）。`csv_records` を `check-design-system.py` に 1 つ置いて両方から読む形にした。

- この周の起票: 0 件（不在の周で、周の中では起票しない。推奨で決めた穴 H19〜H27 の確認の Issue は親が立てる）

- 効いた行: R-04（CR1-1——セルの中の改行で行番号がずれるのを probe で示した）
- 効いた行: R-04（CR1-2——指摘の表の番号の書き損じで生成器と関門が止まるのを示した）
- 効いた行: R-02（CR1-3——スキルの手順 2 の読み方が CR1-2 の経路と食い違う）
- 効いた行: R-02（CR1-4——原本が check の終了コード 4 を書かない）
- 効いた行: R-04（CR1-5——空行で check が 1 になるのを示した）
- 効いた行: R-02（CR1-6——検査と check で番号の形の判定が食い違う）
- 効いた行: R-02（CR1-7——判定役の定義とスキルの根拠の形が違う）
- 効いた行: R-02（CR2-1——index の綴りで版を読まず exit が 0 を返すのを一時リポジトリで示した）
- 効いた行: R-01（CR2-2——未回答の番号に警告を出さない。試料が判別していなかった）
- 効いた行: R-02（CR2-3——見出しの警告の行番号の決め打ち）
- 効いた行: R-02（CR2-4——表が無いときの文言）
- 効いた行: V-06（N-1——素通りした変異に陽性対照を添えた）
- 効いた行: V-06（N-2——素通りした変異。陽性対照は取れなかったと書いた）
