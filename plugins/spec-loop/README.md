# spec-loop

コーディングエージェントの開発ループ（[dev-loop](../dev-loop/README.md)）の**手前にある、要求側のループ**を
扱うプラグインです。要求確定・仕様レビュー・実現性とコスト・提案書の 4 つのループと、
確定した仕様を dev-loop の入力（Issue）に変える引き渡しを、ループごとのスキルとして持ちます。

**スキルは `req-loop`（要求確定）・`spec-review`（仕様レビュー）・`feasibility`（実現性とコスト）・
`proposal`（提案書）・`scaffold`（dev-loop への引き渡し）の 5 本です**（計画は [#214](https://github.com/hdknr/claude-code-setup/issues/214)）。
**それらを利用者の不在のあいだに 1 単位ずつ回す入口 `autopilot` も持ちます**（下の「`autopilot` — 不在のあいだに回す入口」）。
**レビューをせずに今の仕様から形式検査のモデルを組んで残す `formal-baseline` も持ちます**（下の「`formal-baseline` — 形式検査のモデルを基準として残す」）。
**モックを利用者と 1 対 1 で確かめて直し、確かめが終わってから仕様レビューへ渡す `mock-review` も持ちます**（手順は [`skills/mock-review/SKILL.md`](skills/mock-review/SKILL.md)、記録の決まりは `references/tree.md` の「モックレビューの記録」を正とします）。

設計の背景（なぜ dev-loop と分けるか・なぜ 1 つのプラグインにまとめるか）は記事を参照:
<https://hdknr.github.io/blogs/posts/2026/10/spec-loop-plugin/>

## 中身

| 場所 | 何があるか |
| --- | --- |
| `references/tree.md` | 正本リポジトリのツリー（どこに何を置くか） |
| `references/operations.md` | 利用者向けの運用の決まりの要約（Q&A 表の 2 層・1 回の仕様レビューの流れ・抜ける条件と「抜けた」の意味・抜けたあとの回し直し・実行の上限・形式検査の対象の選び方・暫定の回答）。細部は指し先の `references/` が原本 |
| `references/qa-csv.md` | Q&A 表の列・起票元・状態（表の置き場所は `references/tree.md`） |
| `references/signoff-tags.md` | サインオフのタグの命名と、2 つの承認が同じ範囲を見ていたかの確かめ方 |
| `references/spec-exit.md` | 仕様レビューを抜ける条件・未決定の印・形式検査の対象・scaffold から戻した穴の受け方（穴のパス）・判定役が全部読む範囲 |
| `references/spec-checklist.md` | 条件 2 の仕様チェックリストと、条件 3 のテストケースの形（ケースの出力の形）——Red Team が全部読む決まり（#1983 で `spec-exit.md` から分けた） |
| `scripts/check-qa-csv.py` | Q&A 表が決まりどおりかの検査（標準ライブラリのみ） |
| `scripts/qa-to-pptx.py` | Q&A 表からレビュー会用の PPTX を作る（標準ライブラリのみ） |
| `references/hearing.md` | v1 で要求がまだ無いときと利用者が求めたときに、決定表の骨組みを作る前に業務の前提・判断の基準・優先順位を対話で聞き出す初回ヒアリング（req-loop の手順 0）の決まり |
| `references/intake.md` | 持ち込まれた動くコード（PR・ブランチ・ディレクトリ）から要求の候補を起こす取り込みの段（req-loop の手順 3a）の決まり |
| `references/external-profile.md` | 外部の profile（パターンの持ち主のリポジトリの `spec-profile/<名前>/`）の置き場所・`profile.csv` の列・層の表の先頭 3 列・形式の版の範囲・リンクの書き方・探し方の決まり（#1455） |
| `scripts/external-profile.py` | 外部の profile を中身を知らずに読む——手元の clone の探し方・タグの時点の読み出し（checkout しない）・形式の版の範囲・リンクの検査・2 つのタグの間の差分。platform-spec と screen-spec が読み込んで使う（標準ライブラリと `git`） |
| `scripts/intake-code.py` | 取り込みの段の機械で決まる部分——持ち込まれたコードを読むだけで写し（`snapshot`）、候補の JSON を検査して Q&A 表の回答待ちの行にし、基盤要件との食い違いを照らす（`rows`）（標準ライブラリと `git`） |
| `scripts/review-meeting.py` | モックと Q&A 表で進めるレビュー会の機械で決まる部分——会の記録（`reviews/<日付>/notes.csv`）を読んで回答の候補と指摘を出し（`notes`。何も書かない）、指摘の振り分けを検査して回答待ちの行として起票し（`rows`）、資料に載る質問を画面の表の逆引きで画面ごとにまとめる（`groups`。`qa-to-pptx.py --groups` に渡す）（標準ライブラリだけ） |
| `scripts/mock-review.py` | モックレビューの機械で決まる部分——記録（`mock-review/v<n>.csv`）の書き込みと検査・確かめ中か・確かめの間の変更（仕様レビューの対象）・画面の表があるときのモックの生成（screen-spec の `build-mock.py` を子のプロセスで呼ぶ）（標準ライブラリと `git`） |
| `references/feasibility-csv.md` | スケジュール（`schedule.csv`）と見積り（`estimate.csv`）の列 |
| `references/test-effort.md` | テストの工数の見積り方（工程の分け方・要求のつなぎ口から数える結合テストのケースと仕様のテストケースの区別・生産性と係数の目安と出典・受け入れテストの支援の張り付きと範囲・費用付きの質問）と、規模の文書の「テストの工数の突き合わせ」の節 |
| `scripts/check-spec-exit.py` | 仕様レビューを抜ける条件のうち、機械で決まる条件 1 の判定（標準ライブラリのみ） |
| `scripts/check-review-record.py` | 仕様レビューの記録（指摘の表と実行の記録）から、抜ける条件 2・3（と狭いパスの効く重さ）と実行の上限と、条件 5 のうち内部の Q&A 表の足した・変えた行を Domain Checker が確かめたかを数え直す。`scaffold.py` は最後の実行の行と、その行の入力の指紋（抜けた後に `requirements/`・`shared/` が変わったか。#1707）をここで読む（標準ライブラリのみ） |
| `scripts/check-formal-rerun.py` | 保存した TLC のモデルの本体と陽性対照を、正本の `CLAUDE.md` の呼び方で走らせ直し、抜ける条件 4 を判定し直す。`--report`・`--wait` で前景の上限を超える回を背景で待ち、`--cache`（環境変数 `SPEC_LOOP_TLC_CACHE_DEFAULT=1` で既定。#1980）で変わっていないモデルを走らせ直さない（標準ライブラリと TLC） |
| `scripts/formal-statechart.py` | 保存した TLC のモデルを TLC で展開し（`-dump dot,actionlabels`）、図の対応（`view.json`）の利用者の言葉で Mermaid の状態遷移図にする。規則を破る状態に印を付け、反例の経路を番号で描く。キャッシュを使う回は前の回の時間切れを覚え、同じ入力では試さない（#1980。標準ライブラリと TLC） |
| `scripts/check-feasibility-csv.py` | スケジュールと見積りの表が決まりどおりかの検査（標準ライブラリのみ） |
| `scripts/schedule-to-gantt.py` | スケジュールの表からガントチャート（SVG）を作る（標準ライブラリのみ） |
| `scripts/render-diagrams.py` | 正本リポジトリの `docs/` の下の drawio と BPMN を隣の SVG に書き出し、ソースの指紋を書き込む。`--check` で書き出しが今のソースのものかを確かめる（標準ライブラリと draw.io の CLI。BPMN は下の `render-bpmn.mjs`。図の決まりは `references/tree.md` の「図」を正とする） |
| `scripts/render-bpmn.mjs` | `render-diagrams.py` が呼ぶ BPMN の描画口。bpmn-js を headless の Chrome で動かし、BPMN 1 枚を SVG に書き出す（Node・bpmn-js・puppeteer-core・Chrome） |
| `scripts/check-signoff.py` | 同じ版の 2 つのサインオフのタグの時点で、2 つの承認が見た中身（`shared/`・`requirements/`・`spec/`・`removed.csv`）が一致するかの照合（標準ライブラリと `git`） |
| `scripts/build-proposal.py` | 照合が通ったときだけ、承認したタグの時点の中身から提案書と仕様書（`--pptx` で、決裁者が読める既定のデザインの PPTX と、利用者と決めたことの全件の別紙 `decisions.xlsx` も）を作る。デザインは正本の `CLAUDE.md` の指示で変えられる（`--pptx-script` ほか。`references/tree.md` の「PPTX のデザインと指示」）（標準ライブラリと `git`。図を PNG にするには `rsvg-convert`） |
| `scripts/proposal-pptx.py` | `build-proposal.py` が読み込む、提案書・仕様書の PPTX の既定のデザイン（実行しない。標準ライブラリだけ） |
| `scripts/check-pptx-render.py` | 生成した PPTX を LibreOffice で描画して、見切れ・図の中の代わりの文字・はみ出しを探し、1 ページずつの PNG を書く（LibreOffice と poppler。無ければ確かめられない） |
| `references/spec-ir.md` | 仕様の中間表現（`spec_ir.json`）の形 |
| `references/handoff-issue.md` | dev-loop に渡す Issue の本文の形 |
| `references/nfr.md` | 性能の要求の表（`shared/nfr.csv`）の列・性能を仕様に書く手順・要求の無い機能は最適化しない既定の原則・性能テスト |
| `scripts/scaffold.py` | 中間表現から OpenAPI・型・Red テスト・Issue の本文を作る。関門（仕様レビューを抜ける条件 1）を自分で通す（標準ライブラリのみ） |
| `scripts/green-list.py` | 製品のリポジトリで、scaffold の Red テストのうち緑のケースを一覧に書き（`record`）、CI で一覧のケースが緑のままかを見る（`check`）。決まりは `references/tree.md` の「Red テストを CI で走らせ続ける」（標準ライブラリのみ） |
| `references/versions.md` | 版のディレクトリ（`docs/v<n>/`）と、差分の重ね合わせ・削除（`removed.csv`）・凍結・前の構成からの移し方の決まり |
| `references/writing-style.md` | 正本に書く文書の文章の記法（太字の見出し 1 行と一文ずつの箇条）と、前の書き方の正本を移す手順と確かめ方 |
| `scripts/merge-versions.py` | 版ごとの差分を重ねて、ある版の時点の全体を作る（標準ライブラリのみ） |
| `scripts/diff-versions.py` | ある版が前の版から何を足し・変え・消したかを、前の版の時点の全体と比べて出す（標準ライブラリのみ） |
| `scripts/judge-runs.py` | 仕様レビューの判定役の起動ごとのモデル名と費用を子の記録から取り、ときどきの対の実行（影の判定役）の回と本番・影のモデルを決め、モデル × 判定役ごとの件数と費用を文面を出さずに数える。後で見つかった欠陥を見落としの表（`spec-review/v<n>-missed.csv`）で最初にあった回に結び、見落とした回とモデルを引いて見落としの件数も数える（#1890）。背景で同時に起こした判定役の報告を `report` で書かせて `wait` で待ち、Red Team の 2 つの呼び出しを `usage` で 1 行に足す（#1980）。報告を書けなかった判定役の最後の返事を、子の記録から `recover` で取り出す（#2177）。決まりは `references/spec-exit.md` の「判定役の記録の表」（標準ライブラリと `git`） |
| `scripts/formal-workdir.py` | 形式検査の作業場所を作り、保存したモデルを写し、モデルのファイルを書く・直す。背景の判定役は許可を訊けず `cp`・`sed -i` が拒まれるため（#2177）。書ける場所は一時ディレクトリと正本の `build/` の下の `formal-*` だけ。決まりは `references/formal-tlc.md` の「モデルを写す・書く・直す」（標準ライブラリと `git`） |
| `scripts/check-frozen.py` | リリースした版（`release-v<n>` のタグ）の `docs/v<n>/` が直されていないかの確かめ（標準ライブラリと `git`） |
| `templates/mkdocs/` | 正本リポジトリを MkDocs で閲覧するための雛形（設定・Q&A 表を CSV から描くフック・表示用のページ） |
| `scripts/autopilot-ledger.py` | autopilot の台帳（版ごとの `.claude/plans/spec-autopilot-v<版>.json`）の読み書き（標準ライブラリと `git`） |
| `scripts/autopilot-check.py` | autopilot の線の検査と、線から決まる周で使う操作の権限の点検・しない操作（タグ・Issue の登録・scaffold）を settings が拒むかの点検と、外側のループに渡す settings を作る（`settings`。#1944）（標準ライブラリと `git`） |
| `scripts/autopilot-start.py` | autopilot の外側のループの起動口——起動のたびに settings を作り直して点検し、長期トークン（dev-loop の起動口）で `autopilot-loop.py` を起こす。版を含まない `spec-loop-autopilot` を置ける（#1944。標準ライブラリと `git`） |
| `scripts/formal-baseline.py` | 形式検査のモデルを書いてよい版を決め（リリース済みなら書かない）、残したモデルの形（記録の項目・一覧に無いファイル・実装との対応の 2 行。#1178）を確かめる（標準ライブラリと `git`） |
| `scripts/check-tlc.py` | TLC が正本リポジトリの `CLAUDE.md` に書いた呼び方で使えるかの確かめ（標準ライブラリと、書いた呼び方の TLC。下の「前提」） |
| `scripts/tlc-trace.py` | TLC の反例の JSON（`-dumpTrace json`）と対応表から、トレースのケース（`references/spec-ir.md` の「トレースのケース」）を作る（標準ライブラリのみ） |
| `scripts/check-alloy.py` | Alloy が正本リポジトリの `CLAUDE.md` に書いた呼び方（`exec`）で使えるかの確かめ（標準ライブラリと、書いた呼び方の Alloy。下の「前提」の「Alloy の用意」） |
| `scripts/init-mkdocs.py` | 雛形を正本リポジトリへ写す（標準ライブラリのみ。`--hook` でほかのプラグインのフックを登録する口もある。いつ何を写すかは `references/tree.md` の「ドキュメントのツール」を正とする） |
| `skills/req-loop/` | 要求確定のループを 1 周（= レビュー会 1 回分）進めるスキル |
| `skills/spec-review/` | 仕様レビューのループを 1 回分進めるスキル（仕様を書く側） |
| `skills/feasibility/` | 実現性・コストのループを 1 回分進めるスキル（見積りを書く側） |
| `skills/proposal/` | 関門を照合して提案書を作るスキル |
| `skills/scaffold/` | 確定した仕様を Red テストと Issue に変え、dev-loop に渡すスキル |
| `skills/autopilot/` | 仕様レビューと実現性・コストのループを、利用者の不在のあいだに 1 単位ずつ進める入口 |
| `skills/formal-baseline/` | レビューをせずに、今の仕様から形式検査のモデルを組んで `spec/formal/` に基準として残すスキル |
| `skills/mock-review/` | モックを利用者と 1 対 1 で確かめて直し、確かめが終わってから仕様レビューへ渡すスキル |
| `agents/` | 仕様を批判する 3 つの判定役（`red-team`・`domain-checker`・`formal-checker`）と見積りの検証役（`estimate-checker`）と、scaffold の書き起こしの監査役（`ir-auditor`。#1983）。**書き込みツールを持たない** |
| `references/formal-tlc.md` | Formal Checker が TLC で検査するときの決まり（呼び方に足すオプション・反例の段の並び・図の対応・検査が重いとき・長い回の待ち方・キャッシュと並列）。TLC の対象があるときだけ読む |
| `references/formal-calls.md` | Formal Checker の呼ばれ方ごとの決まり（保存したモデル・コードから始めた対象・狭いパス）。当たる節だけ読む |

**判定役の定義（`agents/*.md`）は、毎回読む本体として 1 つ 8,000 字まで**を目安にします（#1899）。判定役は起動のたびに定義の全文を読むので、場面でしか要らない細部は `references/` に分け、定義の「読むもの」で場面ごとに名指します（Formal Checker の `references/formal-tlc.md`・`references/formal-calls.md`）。目安は本体の量で、場面で読む参照を足した 1 回の起動の量ではありません——Formal Checker が TLC の対象を検査する起動では、`references/formal-tlc.md` を足して前とほぼ同じ量を読みます。目安は `scripts/test-agent-prose.py`（リポジトリの CI）がこの行から読んで当てます。

**運用の決まりを 1 か所で追いたいとき**（なぜ質問が増えたのか・抜けたあとに回し直すのはいつか・上限に達すると何を訊かれるのか、など）は、[`references/operations.md`](references/operations.md) から読んでください。

**データの決まりは `references/` だけに書きます。** このファイルも、スキルも、公開ページも、
そこを指すだけで決まりを写しません。写しがあると、直すときに一部だけ直し漏れます。

**例外は 2 つあります。** 1 つは `references/operations.md`（利用者向けの要約）で、要約なので決まりの写しを持ち、各節の原本が正です（写しの鮮度は機械では見ていません）。

**もう 1 つはスクリプトの定数**で、機械で検査する以上、写しが要ります。
写しがずれていないかは、このリポジトリのテストが `references/` の表と突き合わせて確かめます
（`scripts/test-check-qa-csv.py`・`scripts/test-check-spec-exit.py`・`scripts/test-check-feasibility-csv.py`・
`scripts/test-check-signoff.py`・`scripts/test-scaffold.py`・`scripts/test-merge-versions.py`・`scripts/test-check-frozen.py`）。

## `req-loop` — 要求確定のループ

`/spec-loop:req-loop` で呼びます。1 回の実行で、前回のレビュー会でもらった回答を仕様に反映し、
未決定事項を選択肢付きの質問として Q&A 表に起票し、レビュー会用の PPTX を作って、
**利用者の回答待ちで止まります。** 回答をスキルが推測で埋めることはありません。
再開点は会話ではなく Q&A 表の状態から読むので、別のセッションで呼び直しても続きから始まります。

手順と守ることは [`skills/req-loop/SKILL.md`](skills/req-loop/SKILL.md) を正とします。

**プラグインとしてだけ使えます。** スキルは共有のデータの決まりとスクリプトを
プラグイン直下に置いて `../../` で指しているので、スキルのディレクトリだけを
素のスキルとして複製・symlink すると指し先が無くなります。

## `spec-review` — 仕様レビューのループ

`/spec-loop:spec-review` で呼びます。1 回の実行で、確定した要求から開発者向けの仕様を書き下し（このスキルが書く側）、
`agents/` の 3 つの判定役に**別のティアで**レビューさせて、指摘を振り分けます——開発者が決めてよいものは仕様を直し、
**利用者に見える結果が変わるものは共有の Q&A 表に起票して `req-loop` の回答待ちに差し戻します。** 費用・運用・内部の値だけが変わる選択は、内部の Q&A 表（`spec/qa-dev.csv`）に開発者の決定として記録します（費用は予算の責任者へ）。
範囲の外の場面は範囲の文書に記録し、実現の手段の指摘は実装に渡し、誤った指摘は理由をつけて退けます——いずれも仕様には足しません
（区分は仕様を直す・共有の Q&A 表に起票する・内部の Q&A 表に記録する・範囲の外として記録する・実装に渡す・退けるの 6 つ。線と区分の原本は `references/spec-scope.md`）。
**ループを抜ける条件（`references/spec-exit.md`）を満たしたときだけ「抜けた」と報告します。**

手順と守ることは [`skills/spec-review/SKILL.md`](skills/spec-review/SKILL.md) と、その「段と読むファイル」の表が挙げるファイルを正とします（段ごとに、要るファイルだけを読みます）。

**0.104.0 より前に仕様レビューを抜けた正本の v1 が作業中の版のあいだ**は、`spec-review` が内部の Q&A 表に残る**全部の行**を確かめ（初回は確かめていない行がまとめて対象になり）、利用者に見える結果が変わる行を共有の表へ移します
（回答は持ち越さないので、改修と関係の無い質問が利用者に出ます。前の判断は `推奨`・`推奨の理由` に写し、起票元に `確かめの追加で移した` と残します）。
注意と報告の分け方は `references/spec-exit.md` の「0.104.0 より前に抜けた正本の移行」を正とします。

**判定役はファイルを直接書くツールを持ちません**（`tools:` は許可リストで、読み取りと `Bash` だけ）。
`model` も定義に書かず、呼び出す側が仕様を書いたモデルと別のティアを選びます。
この形はこのリポジトリの `scripts/check-plugin-versions.py` が CI で確かめます。

## `feasibility` — 実現性・コストのループ

`/spec-loop:feasibility` で呼びます。1 回の実行で、要求・仕様から規模を数えて見積り（開発費・運用費）と
スケジュールを更新し、ガントチャートをスクリプトで生成し、**選択肢によって費用が変わる未決定事項を
費用付きの質問として Q&A 表に起票します**。テストの工数は工程ごとに見積もり、工程の比・積み上げ・受け入れテストの支援の張り付きの 3 つで突き合わせます（`references/test-effort.md`）。
見積りは `agents/estimate-checker.md` に**別のティアで**検証させます。
**予算責任者の合意待ちで止まります**——合意を推測で埋めることも、予算の承認のタグ（`signoff/v<n>/budget-<k>`）を付けることもありません。

手順と守ることは [`skills/feasibility/SKILL.md`](skills/feasibility/SKILL.md) を正とします。

## `proposal` — 提案書のループ

`/spec-loop:proposal` で呼びます。**同じ版の 2 つのサインオフのタグ（`signoff/v<n>/req-<k>`・`signoff/v<n>/budget-<k>`）の時点で
2 つの承認が見た中身（`docs/v<n>/shared/`・`requirements/`・`spec/` ほか。`references/signoff-tags.md`）が一致するかをスクリプトで照合し、一致したときだけ提案書を生成します**（LLM に判断させません）。
提案書は**承認したタグの時点の中身**から作るので、承認の後に直した中身は入りません。
**v2 以降は、前の版との比較（追加・変更・削除）を載せた変更の提案書になります**（`references/versions.md` の「版の差分」）。
**提案書と一緒に仕様書（規模・構成の図・機能・決定表・範囲の外）も作ります。利用者にまだ確かめていない暫定の回答（`暫定反映`）が残るうちは作りません**（`references/tree.md` の「仕様書」・`references/qa-csv.md` の「暫定の行の判別」）。
**決裁者の承認待ちで止まります。**

手順と守ることは [`skills/proposal/SKILL.md`](skills/proposal/SKILL.md) を正とします。

## `scaffold` — dev-loop への引き渡し

`/spec-loop:scaffold` で呼びます。仕様レビューを抜けた仕様を中間表現（`spec_ir.json`）に書き起こし、
同梱のスクリプトで OpenAPI・型・**Red テスト**（実装が無いと失敗するテスト）と **Issue の本文**を作って、
**1 機能 = Issue 1 件**で登録します（登録の前に利用者に確かめます。同じモジュール・同じ受入基準・同じデプロイ経路の機能は、
`--bundle` で選んで 1 件にまとめられます）。依存の連鎖（呼ぶ機能が呼ばれる機能に、Red テストが前提・後の状態でほかの機能の入口を呼ぶ機能がその機能に依存する。
循環すれば登録の前に止まります）は、登録した後に `parent-checklist.py` が dev-loop の cruise の親 Issue の書式で出します。
一から作る案件の v1 では `--foundation` で、実装の土台（モジュール・口・verify の手順）を作る Issue を 1 件足し、ほかの全部の Issue をそれに依存させます。**Issue の登録で止まり、以降は dev-loop が受け持ちます。**
v2 以降は前の版と比べて機能を**追加・変更・削除**に分け、**変わった機能だけ**を Issue にします——変更の Issue は
回帰（変わらないケースも緑であること）を、削除の Issue は撤去を受入基準に持ちます（形は `references/handoff-issue.md`）。
dev-loop は Issue の本文の印で spec-loop から来たことを知り、開発中に見つけた仕様の穴を
Q&A 表に起票元 `開発` で差し戻します（規定は dev-loop の `references/spec-gap.md`）。

手順と守ることは [`skills/scaffold/SKILL.md`](skills/scaffold/SKILL.md) を正とします。

```bash
python3 <spec-loop の base ディレクトリ>/scripts/scaffold.py [--repo <正本リポジトリ>] [--check [--upto <n>] | --dry-run [--upto <n>] | --red-check [--in-progress]] [--provisional] [--bundle F-001,F-002]... [--foundation]
python3 <spec-loop の base ディレクトリ>/scripts/parent-checklist.py --index build/scaffold/issues/issues.json --issues <gh issue list の出力>
python3 <spec-loop の base ディレクトリ>/scripts/green-list.py {record|check} [--repo <製品のリポジトリ>] [--list <一覧>]
```

`--check` は、置いてある `scaffold/` が今の中間表現から作るものと同じかを、バイトで確かめます（鮮度）。仕様のテストケースが中間表現に揃っていない（取りこぼし）ときも 1 になります（作業中の版を見るどのモードも。`--upto` で前の版の時点を見るときは止めません。`references/spec-ir.md` の「Red テストにしない受入基準」）。
`--upto <n>` を付けると `v<n>` の時点に当てます（差分の周を始める前の確かめ。`references/versions.md`）。
`--red-check` は Red テストを走らせ、回帰は緑で、追加・変更は失敗するか前の版の実装がもう満たすかを確かめます。
**実装が前の版の状態にあることを前提にせず**、前の版の Red テストも同じ実装に当てて確かめます。
この版をもう実装し始めた作り直しの経路では `--in-progress` を付けます。
実装を置くモジュールは、中間表現の `impl_module` に書きます（`references/spec-ir.md`）。
何を守り何を守らないか（終了コードを含む）は、スクリプトの docstring を正とします。
実装が緑にした機能の Red テストを製品のリポジトリの CI で走らせ続けるには `green-list.py` を使います——決まりと GitHub Actions の雛形は `references/tree.md` の「Red テストを CI で走らせ続ける」を正とします。

## `autopilot` — 不在のあいだに回す入口

`/spec-loop:autopilot <版>` で呼びます。**1 回の起動で、台帳の次の 1 単位**（仕様レビューの周の 1 段か、実現性とコストの 1 回）**だけを進めて終えます**——
`claude -p` で同じ引数を起動し直す外側のループ（[#850](https://github.com/hdknr/claude-code-setup/issues/850)）を前提にします。
台帳が無い起動では、上限に達したときに続けてよい周の番号（同じ機能が繰り返し満たさないあいだは続けず、範囲を決め直す質問の案を渡して止まります）・`判断が要る` の質問を推奨で暫定に採るか・commit とマージをどこまでするか・止まる地点を利用者に確かめて台帳に残し、
周で使う操作の権限を点検して示します（単位は進めません）。各起動は線に従って訊かず、線に無い判断では台帳を `stopped` にして止まります。
**サインオフのタグ・scaffold・Issue の登録はしません。**

外側のループは、同梱の起動口で長期トークンで起こします（#1944）——1 度だけ `python3 <spec-loop の根>/scripts/autopilot-start.py --install-launcher` で版を含まない `spec-loop-autopilot` を置き、
`spec-loop-autopilot --account <名前> --store-token` でトークンを入れたら、正本リポジトリで `spec-loop-autopilot <版> --account <名前>` を打ちます
（止まった後は `--resume`）。起こすときに再開の保険（OS のジョブ）も既定で張ります（#2050。張らないなら `--no-timer`）。settings は起動のたびに作り直すので手で書かず、プラグインを更新しても打つコマンドは変わりません。

手順と守ることは [`skills/autopilot/SKILL.md`](skills/autopilot/SKILL.md) を、台帳の形と線の一覧は `scripts/autopilot-ledger.py`・`scripts/autopilot-check.py` の docstring を、起動口は `scripts/autopilot-start.py` の docstring を正とします。

## `formal-baseline` — 形式検査のモデルを基準として残す

`/spec-loop:formal-baseline` で呼びます。`spec-review` は Formal Checker を呼ぶたびにモデルを `spec/formal/<対象>/` に残します（#908）が、それより前に抜けた仕様には残したモデルがありません。このスキルは**レビューをせずに**、Formal Checker だけを呼んで今の仕様からモデルを組み、基準として残します（#1031）。
**書くのは作業中の版だけで、リリース済みなら書かずに止まります。反例が出たらモデルを残して振り分けずに止まり、`spec-review` を回すよう伝えます。**

手順と守ることは [`skills/formal-baseline/SKILL.md`](skills/formal-baseline/SKILL.md) を、置き場所と記録の項目は `references/tree.md` の「形式検査のモデル」を、スクリプトが見るものは `scripts/formal-baseline.py` の docstring を正とします。

## Q&A 表を検査する

正本リポジトリで、Q&A 表（置き場所は `references/tree.md`）を引数に渡します:

```bash
python3 <spec-loop の base ディレクトリ>/scripts/check-qa-csv.py <Q&A 表のパス>
```

終了コードは、0 が決まりどおり、1 が決まりに反する箇所あり（全部を 1 行ずつ出す）、
2 が中身を検査していない（読めない・UTF-8 でない・空）です。
何を見て何を見ないかは、スクリプトの docstring を正とします。

## レビュー会用の PPTX を作る

`req-loop` が使うスクリプトを、単体でも呼べます:

```bash
python3 <spec-loop の base ディレクトリ>/scripts/qa-to-pptx.py <Q&A 表のパス> <出力先.pptx> [--title <題>] [--subtitle <副題>] [--focus <No>[,<No>…]]
```

載るのは状態が回答待ち・未反映の行だけで、Q&A 表が検査を通らなければ作りません。
`--focus` を渡すと、表紙の次に「今回の会で決めたい問」（最大 3 問。どれを選ぶかは `req-loop` の手順 4）の 1 枚を足します。
出力先の既定は `references/tree.md` の「スライドの置き場所」にあります。
何を守り何を守らないか（終了コードを含む）は、スクリプトの docstring を正とします。

## スケジュールと見積り・照合・提案書のスクリプト

`feasibility` と `proposal` が使うスクリプトを、単体でも呼べます:

```bash
python3 <spec-loop の base ディレクトリ>/scripts/check-feasibility-csv.py <schedule.csv> <estimate.csv>
python3 <spec-loop の base ディレクトリ>/scripts/schedule-to-gantt.py <schedule.csv> <出力先.svg>
python3 <spec-loop の base ディレクトリ>/scripts/check-signoff.py [--repo <正本リポジトリ>] [--version <n>] [--req <タグ>] [--budget <タグ>]
python3 <spec-loop の base ディレクトリ>/scripts/build-proposal.py [--repo <正本リポジトリ>] [--version <n>] [--out <出力先.md>] [--title <題>] [--spec-title <題>] [--pptx]
python3 <spec-loop の base ディレクトリ>/scripts/check-frozen.py [--repo <正本リポジトリ>]
python3 <spec-loop の base ディレクトリ>/scripts/diff-versions.py docs [--version <n>]
```

生成するもの（ガントチャート・提案書・仕様書）は、作れなかったときに前の出力を消します。
ガントチャートの前の出力を消せないとき（出力先のディレクトリが書けない・辿れないなど）は、2 で止まり、残った出力を名指しします（#499）。
出力先が symlink で、先を辿れないとき（#535）と先が辿れる通常のファイルのとき（#626）は、リンクも先も消さずに、リンクと先のパスを名指しして 2 で止まります（壊れたリンク・ディレクトリを指すリンクは消さずに名指しもしません。細部は docstring を正とします）。
ただし提案書と仕様書で消すのは、印 `.build-proposal` が名指しする前の出力だけです——印の無いファイル（spec-loop 0.25.0 までの出力・手で置いたもの）や
印が読めない場所の出力は、作れなかったときも残ります（このとき、残った出力の名前のファイルと読めない印を「今回の出力ではない」「印を読めない」と名指しします。出力先が決まる前に止まった 2——引数の解釈の失敗など——を除く）。
印が名指しするのに消せなかった出力も残ります（このときは 2 で止まり、残ったものを名指しします。`references/tree.md` の「生成物の置き場所」）。
印が名指しする出力が先の在る symlink なら、リンクも先も消さずに先のパスも名指しして 2 で止まり、印が読めない（symlink を含む）なら印を書き換えずに 2 で止まります（#512）。
作れたとき（0）も、印に無い出力の名前のファイルが残っていれば「今回の出力ではない」と名指しします（終了コードは 0 のまま）。
何を守り何を守らないか（終了コードを含む）は、各スクリプトの docstring を正とします。

## 図を書き出す

正本リポジトリの文書の図は、アスキーアートでも Mermaid でも描きません。業務フロー（スイムレーン）は BPMN で、それ以外の図は drawio で描き、どちらも SVG に書き出します
（どちらで描くかの線・置き場所・形式・描かないもの・BPMN の書き出しに要るものは `references/tree.md` の「図」を正とします）。次で書き出します:

```bash
python3 <spec-loop の base ディレクトリ>/scripts/render-diagrams.py [<正本リポジトリの根>] [--check]
```

`docs/` の下の `.drawio` と `.bpmn` を全部、隣の同じ名前の `.svg` に書き出し、ソースの指紋を書き出しに書き込みます。
`--check` は描画系（draw.io・Node・Chrome）を起動せず、書き出しが無い・古い・ソースが無いものを名指しします（CI でも回せます）。
draw.io の CLI は `DRAWIO` で差し替えられます。BPMN は同梱の `render-bpmn.mjs` が bpmn-js を headless の Chrome で動かして描き、
Node・bpmn-js と puppeteer-core（`SPEC_LOOP_BPMN_DEPS`）・Chrome（`CHROME_PATH`）が要ります——無ければ何も書かずに名指しして止まります。何を守り何を守らないか（終了コードを含む）は、スクリプトの docstring を正とします。

## 前提

- Python 3.10 以上（標準ライブラリだけを使います）
- 正本リポジトリが git で管理されていること（サインオフをタグで記録するため）
- **TLC（TLA+ のモデル検査器）が既定で必須です**（#912）。`spec-review` は、並行・リトライ・取り消しを含む業務フローを形式検査の対象に選ぶと
  TLC で検査します。TLC が無いと判定役を 1 体も起動せず、用意してから呼び直すか、用意せずに進める（業務フローは判定できず、その回は抜けません）かを訊きます。
  どの版で業務フローが対象になるかは周を回すまで決まらないので、**`spec-review` を回す前に用意してください。**
  `autopilot` は起動時の確認で TLC を点検し、Formal Checker を起こす段（`round1`・`round2`・`narrow`）の始めでも確かめて、TLC が無ければそこで止まります（`commit` の段と feasibility では止まりません）。

### TLC の用意

1. **Java と、TLA+ の `tla2tools.jar` を置きます**（スキルは入れません）。
2. **正本リポジトリの根の `CLAUDE.md` に、呼び方を行頭から 1 行で書きます**——後ろにモデルのファイル（`<名前>.tla`）を足して、モデルのディレクトリで走らせる形です:

```text
TLC の呼び方: java -cp /opt/tla/tla2tools.jar tlc2.TLC
```

`spec-review` の確かめ・`autopilot` の点検・Formal Checker は、どれもこの呼び方だけを使います——**`command -v` では探しません**
（jar で入れた TLC は `command -v` では見つからないため）。確かめは `scripts/check-tlc.py` で、呼び方に小さいモデルを 2 つ
（通るものと、わざと違反するもの）検査させて決めます:

```bash
python3 <spec-loop の base ディレクトリ>/scripts/check-tlc.py <正本リポジトリの根>
```

**反例を JSON で書く `-dumpTrace json` は任意です**——持つ TLC（TLA+ の v1.8.0 の `tla2tools.jar`・`apalache.jar` に入っている TLC）の呼び方なら、Formal Checker は反例の段の並びを `scripts/tlc-trace.py` で JSON から出します。v1.7.4（TLC 2.19）は持たず、そのときは今のとおり出力から写します（`check-tlc.py` はこれを確かめません）。

**TLC の版**——同梱のスクリプトが読む TLC の出力の形は、v1.7.4（TLC 2.19）と正式版の v1.8.0（2026-12）の両方で確かめてあります（#1892）。v1.8.0 は時相の性質の違反の文と状態グラフの形が変わり、`CONSTRAINT` と時相の性質を一緒に検査したときの警告を出さなくなりましたが、どちらの版でも判定と図は同じになります。

### 業務フローを形式検査しない案件

業務フローを一度も形式検査しない案件（例: 料金の計算ルールだけを直す案件）は、正本リポジトリの根の `CLAUDE.md` に次の 1 行を書くと、TLC を必須から外せます。
`autopilot` の点検と各段は TLC を確かめなくなります:

```text
業務フローの形式検査: しない
```

宣言が古くなっても（後の版で業務フローを対象に選んだ）、`spec-review` が対象を選んだときに TLC を確かめ、無ければ今のとおり判定役を起動せずに訊きます。
書き方の細部（コードフェンスの中の行は読まない・同じ行を 2 行書かない・値は `しない` だけ）と終了コードは、`scripts/check-tlc.py` の docstring を正とします。
Alloy（権限・ロールの検査器）は必須にしていません——権限・ロールを対象に選んだときに `spec-review` が確かめます（下の「Alloy の用意」）。
**0.73.0 より前から使っている正本の移行**（`PATH` の `tlc` を使っていた・TLC を入れていない）は、`references/spec-exit.md` の「0.73.0 より前から使っている正本の移行（1 度だけ）」を正とします。

### Alloy の用意

権限・ロールを形式検査の対象に選ぶ正本で要ります（#922）。

1. **Java と、Alloy 6 の jar（`alloy.jar`。[AlloyTools](https://alloytools.org/) の配布物）を置きます**（スキルは入れません）。
2. **正本リポジトリの根の `CLAUDE.md` に、呼び方を行頭から 1 行で、サブコマンド `exec` まで含めて書きます**——後ろにモデルのファイル（`<名前>.als`）を足して、モデルのディレクトリで走らせる形です:

```text
Alloy の呼び方: java -jar /opt/alloy/alloy.jar exec
```

**引数なし・`gui` の形（`java -jar alloy.jar` だけ・`alloy gui`）は書かないでください**——Alloy 6 の jar はどちらでも画面（GUI）を開き、`spec-review` の確かめや Formal Checker がそこで止まります。
`exec` が無いか `gui` が在る呼び方と、1 つのコマンドの形でない呼び方（`;`・`|`・`#`・`$`・`{` などのシェルの組み立てを含む・先頭が `java` でも名前に `alloy` を含むコマンドでもない）は、確かめが走らせずに「判定できない」と返します——**ラッパーの本文（`exec java -jar … "$@"`）をそのまま写さないでください**（先頭の `exec` はシェルの組み込みで、Alloy のサブコマンドではありません）。jar を起動するラッパー（`alloy` など）を `PATH` に置いているなら `Alloy の呼び方: alloy exec` でも構いません。
`spec-review` の確かめと Formal Checker は、どちらもこの呼び方だけを使います——**`command -v` では探しません**。確かめは `scripts/check-alloy.py` で、呼び方に小さいモデルを 2 つ
（到達でき反例の出ないものと、わざと反例の出るもの）CLI で検査させて決めます:

```bash
python3 <spec-loop の base ディレクトリ>/scripts/check-alloy.py <正本リポジトリの根>
```

書き方の細部と終了コードは `scripts/check-alloy.py` の docstring を正とします。
**0.75.0 より前から使っている正本の移行**（`PATH` の `alloy` を使っていた・Alloy の呼び方を自由な書き方で書いていた）は、`references/spec-exit.md` の「0.75.0 より前から使っている正本の移行（1 度だけ）」を正とします。
