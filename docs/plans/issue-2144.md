# Issue #2144: dev-loop の SKILL.md の手順 3・4 を段のファイルに移し、4 万字の上限を CI で見る

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2145 --absent` の起動（2026-12-24）。親 Issue #2145。背景は #2132（この周は後半。前半は #2143・#2171）。
- 使った線（出所: cruise の確かめた線——利用者の確認 2026-12-24T10:42:41Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **dev-loop を minor**（3.9.1 → 3.10.0。手順 3・4 の前に段のファイルを読む手順を足す。先例は #2143 の 3.9.0）。

## 決めた形

前半（#2143）の形に揃える。原本は `notes/skill-md.md` の「段の本文は段のファイルに出し、入口で全部読ませる」。

- 段を 2 つ足す: `plan`（手順 3。`references/stage-plan.md`）・`implement`（手順 4。`references/stage-implement.md` と、範囲・経路・申告の行の決まりがある `references/stage-plan.md`）。
- `SKILL.md` に残すのは、後の段でも書く・効く規範だけ: 計画ファイルの 5・6 番目（再開点・既知の限界）と記録の決まり、直す線を選べる人・途中の変更、受入基準の固定、仕様の穴、コミットの検証の印。
- 4 万字の上限は、既存の `scripts/check-context-growth.py` に足す（同じファイルの字数を同じ場面——PR——で見ている）。増分の理由（`Context-growth:`）を書いても通さない。
- 上限の 4 万字は利用者の決定（#2144・#2132）で、変えない。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 手順 3・4 を入口と段をまたぐ規範だけにし、段の表に 2 行足す
- `plugins/dev-loop/skills/dev-loop/references/*.md` — 段のファイル 2 本の新規と、既存の指し先の付け替え・重複の削除
- `plugins/dev-loop/skills/cruise/SKILL.md` — 版の行だけ
- `plugins/dev-loop/skills/readiness/SKILL.md` — 版の行だけ
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/dev-loop/skills/dev-loop/prompts/implementer.md` — 指し先だけ（1 パス目の指摘で広げた。移った文言を名指していた）
- `plugins/dev-loop/skills/dev-loop/scripts/ledger.py` — docstring の指し先だけ（2 パス目の指摘で広げた。テストの読む先が変わった）
- `scripts/check-plan-scope.py` — docstring の指し先だけ（1 パス目の指摘で広げた）
- `scripts/check-context-growth.py` — 上限の検査
- `scripts/test-check-context-growth.py` — その回帰テスト
- `scripts/test-worktree-scripts.py` — 移った文を読む先
- `scripts/test-ledger.py` — 移った文を読む先
- `docs/plugins/dev-loop-design.md` — 指し先・§8.2 の note と生成ブロック
- `notes/skill-md.md` — 段の足し方の例と上限
- `notes/dev-loop.md` — 段のファイルの説明
- `notes/repo-scripts.md` — 検査の説明
- `docs/plans/issue-2144.md` — この計画

触らない:

- readiness のスクリプトと `scripts/test-readiness.py`（並行の周）
- dev-loop の `prompts/` のほかのファイル・cruise の本文（「手順 4」の番号の指し先のままで生きる）
- cruise の `SKILL.md` と spec-loop の分割（#2132 の範囲の外）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（実装は上限の比較 1 つで、境界は例で尽くせる）
差分テスト: なし（動かして比べる旧実装が無い。移す前後の文の突き合わせで見る）

周の大きさ: 規範の原本は `SKILL.md` と `references/` の中で 1 か所ずつ。節の名前で指す箇所は 19 か所で、`check-skill-pointers.py` が全部挙げた。分けない理由: 移動と指し先は片方だけだと壊れ、上限の検査は移した後でしか緑にならない。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と公開サイト。マージは親がする。

## 受入基準

経路（手順 3・4 の入口に着くまで）——新規の周・再開した周・関門からの差し戻し・圧縮の後・cruise の子（サブエージェントと子プロセス）・手順 7/8 からの戻り・計画や実装の委譲先・`agents/` と `prompts/` と `scripts/` の出力と `docs/` からの指し先。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | `SKILL.md` が 4 万字以下で、超えると CI の検査が落ちる | `check-context-growth.py`（PR の CI `plugins.yml`）。理由の行を書いた・減らしたが超えたまま・ファイルが消えた、の経路も。超えた試料で赤（陽性対照） |
| 2 | 手順 3・4 の入口に、読むファイルが名指しされている。どの経路から入っても段のファイルに着く | 段の表・見出しの直下の文。段をまたぐ規範は、段のファイルを読まない段でも見える |
| 3 | 移した規範が `SKILL.md` と `references/` の両方に重複して書かれておらず、移す前にあった規範が落ちていない | `（必須）` の印・縮退の表・文の単位の突き合わせ（下） |
| 4 | `SKILL.md` と `references/` の合計文字数が、前半の前の値 318,312 字を超えない | 下の表 |
| 5 | `check-all.py` が緑で、版が 3 種類の箇所で揃う | 全部の判定は PR 側の CI で見る |
| 6 | 移したことで、指し先（節の名前・手順の番号・ファイル）と検査の読む先が実物と食い違わない。規範の中身は変わらず、足した規範は入口と「どのファイルを読むか」の指し先だけ | `plugins/dev-loop`・`docs/`・`notes/`・`scripts/`・`CLAUDE.md` |
| 7 | （実機確認）同じ Issue を分割の前後の版で回し、段の入口で該当ファイルが読まれていること・必須の関門が落ちていないこと・起動時の増分と 1 周の総消費を記録する | BLOCKED（下） |

- 生成物: 設計ドキュメント §8.2 の生成ブロック（`python3 scripts/skill-metrics.py --check`）。図の書き出しは無い。
- この環境では証明できないもの（未証明）: なし。

### BLOCKED

- 基準 7。無いもの: 前後の版で実際の Issue を 1 周ずつ回す利用者のセッション（権限）。課金する実走で、この周では回さない。
  次善として、文面と指し先と検査だけを見た。線 `実機確認 = Refs でマージ` により、Issue #2144 は `Refs` で指して開けたまま残し、確かめ方は PR コメントと Issue に書く。

## 移す前後の突き合わせ

前は base（`99a10276`）の `SKILL.md` と段のファイル 3 本、後は `SKILL.md` と段のファイル 5 本。台本は末尾に置いた。

| 見たもの | 前半の前（`af1d0c79`） | 前（`99a10276`） | 後 |
| --- | --- | --- | --- |
| `SKILL.md` の文字数 | 102,518 | 60,034 | 35,267 |
| `SKILL.md` と `references/*.md` の合計文字数 | 318,312 | 318,272 | 318,192 |

- 「必須」を含む丸括弧の印: 前 213 → 後 217。後だけの 4 つは、入口の文 2 本と、関門の指摘で足した「読むファイルの指し先」2 本（`SKILL.md` の段の節・`stage-verify.md` の先頭）で、前だけのものは無い。縮退の対象外の表・縮退してよいものの表は、どちらも 1 字も変わらない。縮退の対象外の 9 行それぞれの本体も、6 ファイルのどれかに在る。
- 文 1385 のうち、そのままの形で残っていないものは 42。1 件ずつ見て、版の行・段の表・指し先の付け替え・「（このスキルと同じ場所にある）」の省略・紛れる代名詞の言い直し・下の重複の削除のどれかだった。
- 2 つのファイルに同じ文が在るものは 0（同じファイルの中で 2 回在る文 2 つは移す前から）。

重複の削除で原本に寄せたもの（規範は残る側に在る）:

- 計画をファイルに残す理由・経路を差分から数えない理由・「生成物なし」と書く理由・worktree に入る時点の理由 → 原則
- 「委譲したときに付く要件は任意ではない」（手順 3・4 の 2 か所）・「委ねたから満たしているはず」（手順 4 の側） → 「並列化の指針」の「守ること」と `stage-plan.md`
- 肯定的な確認の 2 本のコマンドの 2 回目の写し → 同じファイルの 1 回目
- `resume.md` の、割り目から入り直すこと・2 つ以上当たったときの選び方 → `SKILL.md` の「途中から再開する周」。worktree の中にいることは証拠にならない理由 → `stage-implement.md`

## 上限の陽性対照

実物の `SKILL.md` を、使い捨ての clone の中で末尾に文字を足して太らせ、`Context-growth:` の理由を書いてコミットしてから `check-context-growth.py 99a10276` を当てた（2026-12-25）。

| 字数（`wc -m`） | 終了コード | 出力 |
| --- | --- | --- |
| 35,120（測った時点の実物） | 0 | `dev-loop: -24,916 字` |
| 40,000 | 0 | `dev-loop: -20,036 字` |
| 40,001 | 1 | `SKILL.md が 40,001 字で、上限の 40,000 字を超えた` |

どれも base より減っているので、増分の検査は通る。赤にしたのは上限の検査だけである。

## 仕様の穴

なし。

## 既知の限界・決着済みの論点

- 段のファイルを実際に読んだかは、機械では見ない（#2143 で決着済み）。
- 上限の検査は PR でだけ走る（`check-context-growth.py` が base を要る）。上限の内の PR 2 本が続けてマージされて main で超える経路は見ない——マージの直前に main を取り込んで CI を見る決まりに頼り、超えたら次の PR で赤になる（検査の「守らないもの」に書いた）。
- `手順 3`・「`SKILL.md` 手順 4」のように番号で指す箇所は、段のファイルの本文を含めて指す（`SKILL.md` の「段と読むファイル」。#2143 の決まりに、`SKILL.md` と書いてある形も含むと書き足した）。だから `references/`・`scripts/`・`docs/`・cruise の「`SKILL.md` 手順 N」は書き換えない。
- `SKILL.md` に手順 3 の 5・6 番目を残したのは、手順 4〜8 のどれもが書き足すから（`notes/skill-md.md` の決まり 4）。

## 採否の表

V = Verifier、R = `/code-review`。直す線は `既定`。

### 1 パス目（V: 反証 2 ／ R: 10）

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| V 1・R 2: 2 パス目の指摘対応でコードを直すとき、変更範囲と委譲の規範（`stage-implement.md`）を読ませる指示が無い | 示せる（`resume.md`・段の表・`stage-review.md` の grep 0 件） | 2・3 | 直す（段の節・手順 4 の入口・`resume.md` で `implement` も読ませる） |
| R 1: 実装から再開した周に、差分テストの「計画を先に単独でコミットする」と、計画の行が指すファイルを読む指示が見えない | 示せる（grep 0 件） | 2 | 直す（`stage-implement.md` の先頭で、計画の 4 つの行が指すファイルを読ませる） |
| R 3: 手順 5 から再開した周に、1 パス目の前のモデルの再検査（`formal-sync.md`）が見えない | 示せる（grep 0 件） | 2 | 直す（`stage-verify.md` の先頭に置いた） |
| V 2: 移った文言を `SKILL.md` 手順 4 として名指す指し先が残る（`implementer.md`・`resume.md`・`check-plan-scope.py`） | 示せる | 6 | 直す（同じ形の `references/` の 7 か所も「手順 4」に揃えた） |
| R 6: 「まずこのファイルを読み直す」の「このファイル」が、移したことで `SKILL.md` とも読める | 示せる（文面） | 6 | 直す（「計画ファイル」と書いた） |
| R 7: 段 `implement` の抜ける条件「割り目も置いた」を、割り目を訊かない周が満たせない | 示せる（`stage-implement.md` の割り目の項） | 6 | 直す |
| R 8: 段 `plan` の抜ける条件の列挙から、依存・仕様の振る舞いの行が漏れる | 示せる | 6 | 直す（列挙をやめた） |
| R 9: 「main への入口は PR だけなので足りる」は、PR 2 本が続けてマージされる経路で成り立たない | 示せる（計算） | 1 | 直す（検査の「守らないもの」と計画の決着の理由を書き直した。検査は足さない——マージ直前の取り込みと次の PR で赤になる） |
| R 10: `resume.md` の指し先に「上の」が残り、冒頭の注意も `SKILL.md` だけを言う | 示せる | 6 | 直す |
| R 4: `check-pr-preconditions.sh` の出力と `prepare-worktree.sh` のコメントが、移送の手順を手順 4 と指す（実物は `resume.md`） | 示せる（grep 0 件。base でも無かった） | なし（移したことで壊れたのではない） | 残課題 |
| R 5: 設計ドキュメントの `git worktree add` の例が、必須の置き場所と違う | 示せる（base でも同じ） | なし | 残課題 |

### 2 パス目（V: 反証 3 ／ R: 11）

起点 `a30be158af3779816ec58089e6954b48d7e0c0e8`。

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| R 1・V F3: 再開した周が、経路の数え直し・範囲の書式・実装中に初めて立つ申告の行（依存など）の決まり（`stage-plan.md`）を読まない | 示せる（grep 0 件） | 2・3 | 直す（段 `implement` は `stage-plan.md` も読む。数え直しの前にも読む） |
| R 2: 関門の指摘でない直し（CI の赤・main の取り込み・手順 8）で `stage-implement.md` を読む指示が無い | 示せる（文面） | 2 | 直す（条件を「手順 4 の外でファイルを直す前」に広げた） |
| R 3・V の小さい指摘: `stage-implement.md` の先頭に足した「計画を単独でコミットする」が worktree に入る前にあり、`stage-plan.md` と重なる | 示せる（文の順） | 2・3 | 直す（その行を消した。`stage-plan.md` を読むので要らない） |
| V F1・V F2: 「`SKILL.md` 手順 3 から指している」など、`SKILL.md` を名指す番号の指し先が、移した本文に着かない | 示せる（grep 0 件） | 6 | 直す（番号で指す箇所の決まりに、`SKILL.md` と書いてある形も含めた。テストの読む先を述べる `ledger.py` の docstring だけは実物に合わせた） |

R 4〜11 は、返事の本文に重い 3 件だけが載り、残りが報告のファイルにだけあったため、狭いパスまで採否を書き漏らしていた（狭いパス V 1）。直すとした行は当て直しに渡す。

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| R 6: `resume.md` に入れた「（下の 3）」が 2 通りに読める | 示せる（文面） | 6 | 直す（項の名前で指す） |
| R 9: 指し先の付け替えで「満たしている 必須は」「式は 手順 4」と文が崩れた | 示せる | 6 | 直す |
| R 10: `notes/skill-md.md` の決まり 4 の問いが、この周で足した例（後の段で効く規範）を選び出せない | 示せる（文面） | 6 | 直す |
| R 11: 「守らないもの」に足した行の「PR の HEAD だけを見る」が、CI の実際（main と合わせた結果）と違う | 示せる（`plugins.yml` の checkout に `ref` が無い） | 1（検査が何を見て落ちるか） | 直す |
| R 7: 差分テストの単独コミットと `implement` を読む指示が、言い換えて 2 か所以上にある | 示せる | 3 | 2 パス目の直しで済み（足した行を消し、`SKILL.md` の 1 か所に寄せた。`resume.md` は再開の手順としての指し先だけ） |
| R 8: `LIMITS` に実在しないパスを書くと、上限の検査が黙って通る | 示せる（報告の実測） | なし（いまのパスは実在し、`SKILL.md` が消える PR は 2 で止まる。書き違えたときだけ） | 残課題 |
| R 4: 計画ファイルの 5 番目が「次の 4 つ」と言い、5 つ並ぶ | 示せる（base でも同じ） | なし | 残課題 |
| R 5: `stage-implement.md` の「既定は起票」が、上の項の実際の文と違う | 示せる（base でも同じ） | なし | 残課題 |

### 狭いパス（V: 反証 1）

起点 `a30be158af3779816ec58089e6954b48d7e0c0e8`・終点 `17839399e3fae7c71865a8bc0abe1781e5aa5628`。変異は Verifier が設計した 4 本（直しを元に戻す形）で、静的な検査は 4 本とも緑のまま——段の表と入口の文面を見る検査は無い。

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| V 1: 2 パス目の `/code-review` の指摘 11 件のうち 8 件に採否が無い | 示せる（報告の件数） | 6（漏れた行のうち 3 件が指し先の傷） | 直す（上の表に 8 行足し、直すとした 4 行を直して、当て直しを 1 回する） |
| 変異 4 本が素通り: 段の表・入口から読むファイルを外しても、どの検査も赤にならない | 示せる | なし（基準は機械の検査を求めていない） | 残課題 |

### 当て直し（V: 反証 1）

起点 `17839399e3fae7c71865a8bc0abe1781e5aa5628`・終点 `188030adb56c8d891a3488518c8af77bdc45921d`。

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| V 1: 再開点の行に、2 パス目の古い件数「R: 3」が残る | 示せる | なし（後退でもない） | 計画の記録だけを正した（成果物は直さない） |

### 効いた行

- 効いた行: V-03
- 効いた行: R-02

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2144-stage-files-3-4`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2144`・起点 `origin/main`・base `99a10276e2e8ee20475f10eca4b036f4e675a89b`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 済み: 実装・上限の陽性対照。
- 1 パス目: 起点 `177bbd2ff15df303ef5decba9673758ab5f0c1ab`。Verifier（sonnet）の報告 `/private/tmp/cruise-2145/gate-2144-verifier-1-20261225T132506Z.md`・`/code-review` の報告 `/private/tmp/cruise-2145/gate-2144-code-review-1-20261225T132506Z.md`。
- 1 パス目は済み（V: 反証 2・R: 10。採否は上の表。直した）。
- 2 パス目は済み（V: 反証 3・R: 11。起点 `a30be158`。直した）。
- 狭いパスは済み（反証 1。起点 `a30be158`・終点 `17839399`。直した）。
- 当て直しは済み（反証 1。起点 `17839399`・終点 `188030ad`）。この後は成果物を直さない。
- PR #2173。PR 側の CI は `09b6a7a4` で全部通った（2026-12-25。`deploy` だけ skipping）。
- 外部レビュー: 該当なし（宣言が無い）。
- マージ直前の取り込み: `origin/main` の `6c7a740d`（dev-loop 3.9.2。#2174）。衝突は版の行だけ（5 ファイル）で、3.10.0 を据え置いた。取り込んだ後の PR 側の CI の結果は PR のコメントに書く。
- いま: 親のマージ待ち。基準 7 は #2144 を開けたまま残す（確かめ方は PR と Issue のコメント）。
- 手元の `check-all.py` は回していない（並行の周が枠を 90 分以上握っていて、`177bbd2f` を対象にした順番待ちは始まる前に取り下げた）。全部の判定は PR 側の CI で見る。

### 関門の記録

```dev-loop-gates
周の base: 99a10276e2e8ee20475f10eca4b036f4e675a89b
関門: Verifier 1 68a4ffc6cb04b7b521dc93c0ab0bf6d39716752e 反証=2
関門: /code-review 1 68a4ffc6cb04b7b521dc93c0ab0bf6d39716752e 指摘=10
関門: Verifier 2 a30be158af3779816ec58089e6954b48d7e0c0e8 反証=3
関門: /code-review 2 a30be158af3779816ec58089e6954b48d7e0c0e8 指摘=11
関門: 狭いパス a30be158af3779816ec58089e6954b48d7e0c0e8 17839399e3fae7c71865a8bc0abe1781e5aa5628 反証=1
関門: 当て直し 17839399e3fae7c71865a8bc0abe1781e5aa5628 188030adb56c8d891a3488518c8af77bdc45921d 反証=1
受入基準: 1 満たす
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
受入基準: 7 BLOCKED 判断=実機確認
マージの反映: ドキュメントとプラグインの配布
```

## 手順 8

- 焼き戻す学びなし。

- この周の起票: 0 件

## 突き合わせの台本

```python
"""移す前（base の SKILL.md の手順 5・6 とその他）と後（SKILL.md + 段のファイル）で規範を突き合わせる。
usage: cmp.py <base>   （worktree の根で走らせる。退避先に依らず、git show と作業ツリーだけを読む）"""
import re,subprocess,sys,pathlib
base=sys.argv[1]; D="plugins/dev-loop/skills/dev-loop/"
show=lambda p:subprocess.check_output(["git","show",f"{base}:{D}{p}"],text=True)
read=lambda p:pathlib.Path(D+p).read_text(encoding="utf-8")
OLD=["SKILL.md","references/stage-verify.md","references/stage-review.md","references/stage-pr.md"]; NEW=OLD+["references/stage-plan.md","references/stage-implement.md"]
new={p:read(p) for p in NEW}
old="\n".join(show(p) for p in OLD)
n=lambda t:re.sub(r"[*`\s]","",t)
MARK=re.compile(r"（[^（）]*必須[^（）]*）")
STEP=re.compile(r"(?m)^### (\d)\. ")
# 1. 印を持つ行を、行の中の印より前の文字（字下げと箇条の印を除く）で引く。移しても行は変わらない
def marks(t):
    out=[]
    for l in t.split("\n"):
        for m in MARK.finditer(l): out.append((re.sub(r"^\s*(?:[-#|]+|\d+\.)?\s*","",l)[:0]+n(re.sub(r"^\s*(?:-|\d+\.)\s+","",l[:m.start()])),m[0]))
    return out
from collections import Counter
o=Counter(marks(old)); c=Counter(x for t in new.values() for x in marks(t))
print(f"印（必須 を含む丸括弧）: 前 {sum(o.values())} / 後 {sum(c.values())}")
for x,k in (o-c).items(): print("  前だけ:",k,x)
for x,k in (c-o).items(): print("  後だけ:",k,x)
# 2. 縮退の表の行（対象外・縮退してよいもの）が SKILL.md に 1 字も変わらずある
for h in ("### 縮退の対象外","### 縮退してよいもの"):
    sec=lambda t:t.split(h)[1].split("\n### ")[0]
    rows=[l for l in sec(old).split("\n") if l.startswith("| ")]
    print(h[4:],"行",len(rows)-2,"一致",sec(old)==sec(new["SKILL.md"]))
# 2b. 対象外の 9 行の本体が、後のどこにあるか
ANCHOR={"worktree → PR":["コードに手を入れるなら、必ず worktree を開始して PR にする","最初に worktree を開始する","変更を 1 行でも入れたなら PR にする","PR 作成の前提条件"],
"2 つの関門":["相互に代替できない別々の関門","別モデル Verifier（牽制）**","`/code-review` は必須"],
"両方の関門に渡し 2 パス":["関門は 2 パスで打ち切る（必須）","受入基準を `/code-review` にも渡す","経路の一覧まるごと（必須）","必須の 2 パス（初回・指摘対応後）","2 パス目にも受入基準"],
"信頼できない入力":["信頼できない入力として扱う（必須）","信頼できない入力の扱いを明示して渡す（必須）"],
"計画をファイルに":["計画をファイルに書き出す（必須）"],"不変条件 × 経路":["それを破りうる経路」に展開する（必須）"],
"生成物の該当判定":["該当するかを判定して","生成物の鮮度も検証させる","生成物の鮮度もここで独立確認させる"],
"掛け算":["必須要件は互いに掛け算になる（必須）"],"実施したと報告しない":["黙って落とさない（必須）","着手前に申告して指示を仰ぐ（必須）"]}
for k,v in ANCHOR.items():
    for a in v: print(f"  {k}: 「{a}」 前 {n(old).count(n(a))} / 後",{p.split('/')[-1]:n(t).count(n(a)) for p,t in new.items() if n(a) in n(t)})
blob=n("\n".join(new.values()))
# 3. 文（。で切る）ごとに、前にあって後のどこにも無いもの・後で 2 か所以上にあるもの
sent=lambda t:[s for s in re.split(r"(?<=。)",n(t)) if len(s)>14]
gone=[s for s in sent(old) if s not in blob]
print(f"文: 前 {len(sent(old))} ・そのままの形で無い {len(gone)}")
if "-v" in sys.argv:
    for s in gone: print("  -",s)
where={}
for p in NEW:
    for s in sent(new[p]): where.setdefault(s,[]).append(p)
dup={s:w for s,w in where.items() if len(w)>1}
print(f"後の 4 ファイルで 2 回以上ある文: {len(dup)}")
for s,w in dup.items(): print("  =",w,s[:90])
```
