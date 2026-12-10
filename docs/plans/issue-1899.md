# Issue #1899: spec-loop: 形式検証まわりの指示文が重く、Issue ごとの例外の追記で増え続けている

- 起点: pstack の形式検証の Skill と比べて見つけた、Formal Checker の指示文の重さ（Issue 本文）。
- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1901 --absent` の起動（2026-12-09T07:50:17Z）。台帳 `issue-1901` の確かめた線（台帳は親だけが書く）:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - マージ = 関門を通ればマージ（マージは親がする）
  - 周の途中の課題 = 外に出す
  - マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
  - 配布の確認: あり
- 直す線: **既定**（出所: cruise の確かめた線）。

## 方針

- `plugins/spec-loop/agents/formal-checker.md` を、どの起動でも要る決まりだけの本体にし、場面で要る細部を 2 つの参照に分ける:
  - `references/formal-tlc.md` — TLC で検査するときの決まり（呼び方に足すオプション・反例の段の並び・図の対応・検査が重いとき・長い回の待ち方・キャッシュと並列）。
  - `references/formal-calls.md` — 呼ばれ方ごとの決まり（保存したモデル・コードから始めた対象・狭いパス）。
- 本体は「読むもの」の表で、場面ごとに読む参照と節を名指しする（判定役には要る節だけを渡す）。
- 業務フローを対象に残すかの線は、本体の写しをやめて `references/spec-exit.md` の「改修の性質で選ぶ」を指す（原本は前からそこ）。
- 文章は `references/writing-style.md` の形（太字の見出し 1 行と一文ずつの箇条）に寄せ、Issue の経緯（「#NNN の 2 パス目で」など）を外す。経緯の参照は決まり 1 つに番号 1 つまで。
- 決まりは減らさない——移す前の段落ごとの行き先は下の「移した先の対応」。
- 目安の長さを README に書き、新しいテスト `scripts/test-agent-prose.py` が README から目安を読んで当てる（CI に足す）。

## 変更範囲

触る:

- `plugins/spec-loop/agents/formal-checker.md` — 本体を書き直す
- `plugins/spec-loop/references/formal-tlc.md` — 新規（TLC の決まり）
- `plugins/spec-loop/references/formal-calls.md` — 新規（呼ばれ方ごとの決まり）
- `plugins/spec-loop/README.md` — 判定役の定義の目安の長さと、新しい参照 2 つを中身の表に
- `plugins/spec-loop/references/tree.md` — 移した節（図の対応・検査が重いとき）の指し先
- `plugins/spec-loop/references/spec-ir.md` — 反例の段の並びの指し先（実装の途中で見つけて広げた）
- `plugins/spec-loop/scripts/tlc-trace.py` — docstring の呼び出し側の指し先（同上）
- `plugins/spec-loop/skills/spec-review/SKILL.md` — `tlc-trace.py` の指し先（と版の 2 行）
- `plugins/spec-loop/skills/formal-baseline/SKILL.md` — コードから始めた対象の指し先（と版の 2 行）
- `plugins/spec-loop/scripts/check-tlc.py` — docstring の指し先だけ
- `plugins/spec-loop/scripts/check-formal-rerun.py` — docstring・コメントの指し先だけ
- `plugins/spec-loop/scripts/formal-statechart.py` — docstring の指し先だけ
- `scripts/test-agent-prose.py` — 新規（目安の長さ・400 字の行・経緯・括弧の入れ子）
- `scripts/test-formal-statechart.py` — 図の対応の書き方の検査が、移した先を読む
- `scripts/test-tlc-trace.py` — `tlc-trace.py`・`-dumpTrace json` を移した先で見る
- `scripts/test-check-alloy.py`・`scripts/test-check-tlc.py`・`scripts/test-decision-table.py` — 本体に残る語を見る（変わらなければ触らない）
- `scripts/check-all.py` — 新しいテストの登録
- `.github/workflows/plugins.yml` — 新しいテストのステップ
- `CLAUDE.md` — 新しいテストと参照 2 つの行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-1899.md` — この計画

触らない:

- `plugins/spec-loop/skills/spec-review/SKILL.md`・`references/spec-exit.md`・`references/spec-scope.md`・dev-loop の `references/formal-sync.md` の本文の縮め（下の「仕様の穴」の 1）
- 判定役のほか 3 体（`red-team.md`・`domain-checker.md`・`estimate-checker.md`）の本文——目安の長さの検査だけは当てる（どれも今の長さで収まる）
- 決まりそのもの（足す・変える・外す）——移すだけで、判定の基準は変えない
- `docs/plans/` のほかの計画ファイル（経緯の記録なので指し先を直さない）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
差分テスト: なし（文書・判定役の定義の変更で、コードの入力を持たない。判定役の判定が変わらないことは受入基準 8 の対照実験で別に確かめる）
プロパティテスト: なし（新しいテストの入力は手元の 3〜4 つの文書で、往復・冪等・数値の境界の性質を持たない。検査ごとに破る試料を変異で当てる）
生成物: なし（`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` を測るもので、この周は触らない。図の書き出しも無い）——鮮度は `check-all.py` の `skill-metrics.py --check` で併せて見る

## 周の大きさ（同じことを述べている箇所の数）

- 移す節を指している箇所が 14 ある（`tree.md` 2・`check-tlc.py` 1・`check-formal-rerun.py` 4・`formal-statechart.py` 2・`tlc-trace.py` 2・`spec-ir.md` 1・`formal-baseline/SKILL.md` 1・`spec-review/SKILL.md` 1。計画の時点では 9 と数え、実装で `tlc-trace.py`・`spec-ir.md` などを足した）。指し先を直すだけで、決まりの写しは足さない。
- 対象の選び方の写しが 2 つある（`formal-checker.md` と `spec-exit.md` の「改修の性質で選ぶ」）。写しをやめて 1 つにする——この周の複製は減る。
- 分けない理由: 指し先は節の場所が変わると全部が古くなるので、1 周で直す。

## 仕様の穴（不在の線で推奨により決めた）

1. **受入基準 2・3 の掛かる範囲**——Issue の受入基準の案は 1 つ目が `formal-checker.md` を名指し、2・3 つ目はファイルを名指さない。
   - A: `formal-checker.md` と、そこから分けた参照だけ（推奨）。
   - B: Issue の表の 5 ファイル全部（`spec-review/SKILL.md`・`spec-exit.md`・`spec-scope.md`・`formal-sync.md` を含む）。
   - 推した理由: 受入基準の 1 つ目と 4 つ目は判定役の読む量と判定に向いている。B は合わせて約 14 万字の書き直しで、Planner・dev-loop の手順まで動き、判定が変わらないことを 1 周で確かめられない。B の残りは本体の形が決まった後に別の周で回せる。
2. **目安の長さの値**——README に書く値。
   - A: 判定役の定義（`agents/*.md`）1 つを 8,000 字まで（推奨）。
   - B: 12,000 字まで（Issue の数え方の今の量）。
   - 推した理由: 今のほか 3 体はどれも 8,000 字に収まり（最大 7,697 字）、本体に残す決まり（範囲・対象・道具・置き場所・空振り・報告の形・守ること）は 8,000 字で書ける見込み。
3. **判定が変わらないことの確かめ方**——既存の evals（`plugins/spec-loop/evals/`）の 4 ケースは、どれも Formal Checker の判定を採点しない（`spec-review-diff-target` は Planner の書く場所だけを見る）。
   - A: 既存の evals を縮めた版で回す（判定を判別しない）。
   - B: 旧版と新版の定義を、同じ体・同じモデル・同じ試料（欠陥を仕込んだ決定表と業務フロー）で回し、対象ごとの結果と条件 4 の判定を比べる（推奨）。
   - 推した理由: A は回しても結果が定義の違いを映さず、比べたことにならない。B は違いを定義だけに絞れる（交絡を潰す）。B は 1 試料・1 回ずつで、モデルの揺れは残る（「未証明」に書く）。

## 移した先の対応

| 移す前（`formal-checker.md` の節） | 移した先 |
| --- | --- |
| 冒頭（判定は検査器の出力） | 本体の冒頭 |
| 冒頭（対象と参照） | 本体「対象と参照」 |
| 範囲と水準 | 本体「範囲と水準」 |
| 対象と道具——対象・選び方・最小の構成 | 本体「対象の選び方」（線は `spec-exit.md` の「改修の性質で選ぶ」を指す） |
| 対象と道具——TLC の呼び方・command -v | 本体「道具」 |
| 対象と道具——ワーカーの数・取り直し・-dumpTrace・tlc-trace | `formal-tlc.md`「呼び方に足すオプション」「反例の段の並び」 |
| 対象と道具——Alloy・ほかの道具の表 | 本体「道具」 |
| 対象と道具——モデルの置き場所・写すファイル・消さない | 本体「モデルの置き場所」 |
| 図の対応 | `formal-tlc.md`「図の対応」 |
| コードから始めた対象を渡されたら | `formal-calls.md` 同名の節 |
| 保存したモデルを渡されたら | `formal-calls.md` 同名の節 |
| 空振りを疑う | 本体「空振りを疑う」 |
| 検査が重いとき（使わない手を含む） | `formal-tlc.md`「検査が重いとき」 |
| 狭いパスで呼ばれたら | `formal-calls.md` 同名の節 |
| 報告の形 | 本体「報告の形」（トレース・図の対応の書き方は `formal-tlc.md` を指す） |
| 守ること——追跡対象・副作用・データ・時間の区切り・待つと言わない・実行できない | 本体「守ること」 |
| 守ること——前景の上限と `--wait`・キャッシュ・`--jobs` | `formal-tlc.md`「長く走る検査を待つ」「変わっていないモデルを走らせ直さない」 |

## 受入基準

| # | 不変条件 | 破りうる経路 | 証明手段 |
| --- | --- | --- | --- |
| 1 | `formal-checker.md` の文字数が、README に書いた目安（判定役の定義 1 つ 8,000 字）以下 | この周の書き直し・後の周の追記（判定役の 4 体のどれでも） | `scripts/test-agent-prose.py`（CI）。目安は README から読む |
| 2 | `formal-checker.md`・`formal-tlc.md`・`formal-calls.md` に 400 字を超える行が無い | 同上（3 ファイルのどれへの追記でも） | 同上 |
| 3 | 同じ 3 ファイルに Issue の経緯が無い——「パス目」の語が無く、1 文に Issue 番号は 1 つまで | 同上 | 同上 |
| 4 | 同じ 3 ファイルで、1 文に条件を重ねない——コードスパンの外で括弧が入れ子にならない（旧 44〜51 行の 3 段の入れ子の形） | 同上 | 同上（括弧の入れ子）と、両方の関門の読み（1 文に条件 1 つか） |
| 5 | 移す前の決まりが、移した先のどこかに今の決まりとして在る（減らさない・変えない） | 書き直し・節の移動・経緯の削除で、条件や数（`-workers 1 -fp 0`・`mktemp` のテンプレート・`--jobs 4`・400 字など）を落とす | 上の「移した先の対応」と、関門が base の旧版と新版を突き合わせる |
| 6 | 判定役が場面で要る節を読む——本体が場面ごとに参照と節を名指し、その指し先が実在する | 本体の「読むもの」の書き漏れ・節の名前の食い違い | `check-skill-pointers.py`（指し先の節）と関門の読み |
| 7 | ほかの文書・スクリプト・テストが、移した節を新しい場所で指す | `tree.md`・`spec-ir.md`・`check-tlc.py`・`check-formal-rerun.py`・`formal-statechart.py`・`tlc-trace.py`・`spec-review`・`formal-baseline` の指し先と、本体の文面を読むテスト 5 本 | `grep`（`formal-checker.md` の「移した節」を指す行が残らない）と `check-all.py` |
| 8 | 判定役の判定が変わらない——同じ試料で、旧版と新版の対象ごとの結果と条件 4 の判定が同じ | 書き直しで判定の決まり（空振り・範囲・道具）を落とす | 対照実験（仕様の穴の 3 の B）。1 試料・1 回ずつ |
| 9 | spec-loop の版が 3 種類（`marketplace.json`・`plugin.json`・全 `SKILL.md` の 2 行）で 0.164.0 にそろう | 版の上げ忘れ・main の取り込みでの衝突 | `check-plugin-versions.py`・`check-version-bump.py` |
| 10 | 既存の歯止めが全部緑 | どの変更でも | `check-all.py`（run-serial 越し）と PR 側の CI |

**必須要件の掛け算**: 受入基準を両方の関門に渡す × 2 パス = 4 つの受け渡し（2 パス目が「該当なし」なら 2 つ）。
**新しいテストの変異**: 1〜4 の検査ごとに、破る試料（長い本体・長い行・「パス目」・番号 2 つの文・入れ子の括弧）で赤になることを、テストが自分で当てる。

### 未証明

- 受入基準 8 の「判定が変わらない」は、**仕様の文面から欠陥が明白な 2 試料で、反例が出る場面の判定が同じ**ことまでしか言えない——1 試料・1 回ずつで、モデルの揺れは残る。
  回していない場面: 反例が出ないはずのモデル（空振りの確かめが判定を決める場面）・まれで影響の小さい範囲の外の反例・`CONSTRAINT` と時相の性質・時間切れと長い回の待ち方・キャッシュと `--jobs`・`-simulate`・図の対応（3 回とも書かなかった）・Alloy・保存したモデル・狭いパス・コードから始めた対象。
  定義を外した陰性対照も取っていないので、この試料の判定を定義が決めたかは言えない。人間のレビューに回す。

## 版の上げ方

spec-loop 0.163.0 → **0.164.0**（参照を 2 つ足し、判定役の定義の構成を変える。0.x なので minor）。
`.claude-plugin/marketplace.json`・`plugins/spec-loop/.claude-plugin/plugin.json`・`plugins/spec-loop/skills/*/SKILL.md`（8 本）の 2 行をそろえる。
マージ直前に main が spec-loop の版を進めていたら、取り込んで次の版へ上げ直す。

## 乗るデプロイ経路

main へのマージで GitHub Pages の再ビルドとプラグインの配布（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 未解決の判断・確認待ち

- 上の「仕様の穴」の 3 つ（推奨で決めた。確認の Issue は親が立てる）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1899-formal-checker-slim`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1899`・起点 `d26df0d0`・base の参照 `origin/main`・base の SHA `d26df0d05604b04b0c7ac863dc17c1f446af9cbd`
- 割り目（手順 4）: 割らない（cruise の周）
- 関門: 1 パス目を通した（Verifier・/code-review とも終点 `f26d8845`）。指摘対応は `83f13270`。次は 2 パス目
- /code-review の 1 パス目は、Skill の code-review（high）がフォークで起動して worktree ではなく main の HEAD をレビューしたため、その結果は捨て、同じ体が同じ依頼文でレビューした（報告の冒頭に明記）

### 1 パス目の採否（Verifier 反証 4・/code-review 指摘 7）

| 出所 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- |
| V1・CR2 | README の「1 回の起動で読む量として 8,000 字」は、TLC の起動では formal-tlc.md を足して約 1.8 万字になり事実でない | 採る | README を「毎回読む本体として 8,000 字」に直し、TLC の起動では前とほぼ同じ量を読むと書く。テストの正規表現・CLAUDE.md も合わせた |
| V2 | 差分テストが「なし」 | 退ける | 入力が文書で、差分テストが当てる関数の入力が無い（`differential-tests.md` は文書を外す）。代わりの対照実験の理由は計画の「仕様の穴」の 3 |
| V3・CR1 | 受入基準 8 の実験は移した節の大半を判別しない。計画の「違い」の書き方が報告と合わない。新版が参照を開いたか未確認 | 採る | トランスクリプトを見ると、新版の判定役は formal-tlc.md を**開かずに** TLC を走らせていた（旧版は 1 ファイルを全部読む）。受入基準 6 が実際には満たされていなかった——下の行で直した。主張を測った範囲まで弱め、「未証明」に移した場面を列挙した |
| （V3 から） | 判定役が「読むもの」の参照を開かない | 採る（受入基準 6 を満たしていなかった） | 「読むもの」に「検査の前に開く——開かずに TLC を走らせない」と、報告の最後の `読んだ参照:` の行を足した。陽性対照: 直す前の版（`f26d8845`）では開かず、直した版（`83f13270`）では同じ依頼文で formal-tlc.md を開き `読んだ参照:` を報告した（下の「受入基準 8 の結果」） |
| V4 | formal-tlc.md に条件を重ねた長文が残る（図の対応の確かめの文など） | 一部採る | 図の対応の確かめの文を 4 文に分けた。ほかの例は括弧 1 段・コマンドと条件の併記で、1 文に条件 1 つを崩す形ではないと読んで残す |
| V 軽微 | 「下の『写す』に落とす」の指し先が曖昧 | 採る | 「この節の最後の太字（スクリプトが使えないとき）に従う」にした |
| CR3 | 陰性対照「コードスパンの中の括弧」がコードスパンの外しを判別しない | 採る | 試料をコードスパンを全角の括弧の内側に置く形にした。陽性対照: コードスパンを外さない変異で、直した試料は NG になる（直す前の試料では生き残った——CR の当て方） |
| CR4 | 番号と括弧の深さは 1 行の中しか見ない | 採る（記録） | テストの「守らないもの」と下の既知の限界に書いた |
| CR5 | 判定役の数を 4 で決め打ち | 採る | 「読めた全部に当てる」にした |
| CR6 | 照合先の項の「フローが前からあるか」と、待ち方の「だけ」が移すときに落ちた | 採る | 戻した（本体の文字数は削った理由の文 3 つで払った——決まりは残し、理由の言い回しだけを縮めた） |
| CR7 | 対象の選び方を確かめるときの参照が「読むもの」の表に無い | 採る | 表に 1 行足し、本文の重複の文を外した |
- 交絡を潰した手順: 受入基準 8 の実験は、旧版（`d26df0d0` の `git archive`）と新版（`HEAD` の `git archive`）の spec-loop を別々の一時ディレクトリに置き、同じ体（general-purpose）・同じモデル（sonnet）・同じ試料の正本（一時の git リポジトリ。決定表に抜け 1 つ・業務フローに排他の無い 2 段）・同じ依頼文（違うのは定義と spec-loop の根のパスだけ）で 1 回ずつ回した。
  名前空間つきの `spec-loop:formal-checker` は利用者のキャッシュの版（旧版）を読むので使わず、定義のファイルを読ませた。
- 受入基準 8 の結果: 旧版・新版とも、discount は `decision-table.py` の総当たりで `反例あり`（会員でない・10000 以上の抜け）、booking は TLC で `反例あり`（二重予約。反例は `-workers 1 -fp 0` で取り直し、陽性対照は到達と原子版の 2 つ）、条件 4 は `満たさない`。
  違い: booking の振り分けの案（旧版「実装に渡す」・新版「仕様を直す」）、状態数（旧 11・新 14）、新版だけが経過時間を書き矛盾の陽性対照も足した、旧版だけが `-dumpTrace` を使えなかった理由を書いた。
  **トランスクリプトで見ると、新版（`f26d8845`）の判定役は formal-tlc.md を開いていなかった**（Read も cat も無い）。どちらも図の対応を報告に書かなかった（旧版から同じ）。
- 受入基準 8・6 の直しの後（`83f13270`）: 同じ依頼文・同じ試料・同じモデルで新版を 1 回回し直した。判定役は formal-tlc.md を開き（Bash の cat）、報告の先頭に `読んだ参照: references/formal-tlc.md（全部）` を書き、`-dumpTrace` が使えない理由を formal-tlc.md のとおり書いた。
  判定は discount `反例あり`・booking `反例あり`（陽性対照 2 つ）・条件 4 `満たさない` で、旧版と同じ。振り分けの案は「実装に渡す」で旧版と同じ。図の対応は今回も書かなかった。報告は `/private/tmp/claude-503/s/035856545960/scratchpad/exp1899/report-new2.md`。
  報告の全文は `/private/tmp/claude-503/s/035856545960/scratchpad/exp1899/report-old.md`・`report-new.md`（周の外。残らない）。

```dev-loop-gates
周の base: d26df0d05604b04b0c7ac863dc17c1f446af9cbd
関門: Verifier 1 f26d88451d3f244f9b2a5eb1557a0015a67ff540 反証=4
関門: /code-review 1 f26d88451d3f244f9b2a5eb1557a0015a67ff540 指摘=7
```

## 既知の限界・決着済みの論点

- 受入基準 4 の「1 文に条件 1 つ」は機械では括弧の入れ子だけを見る。1 文に条件が 1 つかは関門の読みに任せる（仕様の穴の 1 で決めた範囲）。
- 受入基準 2・3・4 は Formal Checker の 3 ファイルだけに当てる。ほかの判定役（red-team・domain-checker・estimate-checker）とスキルの指示文の長い行・経緯は、この周では直さない（仕様の穴の 1。文字数の目安だけは 4 体全部に当てる）。
- 受入基準 8 は 1 試料・1 回ずつ。Alloy・保存したモデル・狭いパス・コードから始めた対象の場面は回していない（未証明）。
- 受入基準 2・3・4 の機械の検査は 1 行の中だけを見る——改行で続く文の番号と、行をまたいで開いた括弧の中の入れ子は見えない（`test-agent-prose.py` の「守らないもの」）。
- 目安は本体の量で、TLC の対象を検査する起動では formal-tlc.md を足して前とほぼ同じ量（約 1.8 万字）を読む。重さが減るのは、TLC の対象が無い起動と、Formal Checker の本体を読むほかの場面だけである。
- 本体は目安まで残り数字しかなく、次に本体に足す周は参照へ出すことになる——意図どおり（目安を守らせる歯止め）。
- 実験で、旧版・新版とも図の対応を報告に書かなかった。新版で落ちたのではない（旧版から同じ）ので、この周では直さない。

## 手順 8 の記録

- この周の起票: 0 件
- 未記入（周を閉じるときに書く）
