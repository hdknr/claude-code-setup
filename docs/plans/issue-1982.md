# Issue #1982: cruise・autopilot: 利用上限で止まったとき、アカウントとトークンを入れ替えて再開する手順を標準化・コマンド化する

- cruise の周（親 #1992）。**不在の周**——出所: `/dev-loop:cruise 1992 --absent` の起動（2026-12-16T02:01Z）。台帳の確かめた線（出所: 利用者の確認・親 Issue #1992 の cruise: の行、2026-12-16T02:01:26Z）:
  - 直す線 = 既定
  - 仕様の穴 = 推奨で決めて起票
  - 実機確認 = Refs でマージ
  - （`マージ` の線は無い——この周はマージしない。PR と PR 側の CI まで）
- 直す線: **既定**（出所: cruise の確かめた線）。
- 版の上げ方: このリポジトリは PR ごとに版を上げる。**dev-loop と spec-loop を minor で上げる**（どちらも起動口に `--switch` を足す——能力の追加。既存の引数・終了コードの意味は変えない）。
  始めは dev-loop 2.36.0 → 2.37.0・spec-loop 0.177.1 → 0.178.0。marketplace・plugin.json・各プラグインの全 `SKILL.md` の 2 行。
  並行する周（#1991・#1981）が同じプラグインの版を上げうる——マージの直前に main が進んでいたら、CLAUDE.md の「並行する周は、同じ版に上げて衝突する」の手順で main の先端の版から上げ直す（マージは親がする）。

## Issue の項目の扱い

サブコマンドの名前は周に任されている（Issue の「`--switch` は仮の名前」）——**`--switch` に決めた**（両方の起動口で同じ名前・同じ終了コードの形）。

### cruise: `dev-loop-cruise [--account <名前>] --switch <親 Issue> [--absent]`

`launch-with-long-token.sh` のモード `--switch`（置いた起動口 `dev-loop-cruise` は `--switch` を本体へ渡す。起動口の形を 3 に上げる）。

1. **同じ親の cruise がほかで動いていれば名指して止まる（7）**——同梱の `cruise/scripts/switch-check.py` が `ps` の行を見る（`/dev-loop:cruise <親>` を語の境で含む `claude`・`outer-loop.py <親>`。自分と祖先は除く）。**止めない**（下の仕様の穴 1）。
2. **進行中の行（台帳の `impl`・`gate`・`pr`）の worktree に残った背景の検査を名指す**——`ps` の行に worktree のパスを含むものと、run-serial の枠の記録（`dev-loop-serial/slot-*.lock`）の場所が worktree の下のもの。名指すだけで止めず、起こすのも止めない（仕様の穴 1）。
3. **トークンが無い・使えなければ起こさない（6）**——起動のときの登録には進まない（`--store-token` を案内する）。先に使われる認証が環境にあっても 6。
4. 通れば、そのアカウントの長期トークンで `claude "/dev-loop:cruise <親> [--absent]"` を起こす（exec）。
5. **再開の保険（セッションの中のタイマー）は張り直さない**（仕様の穴 2）——前のセッションのタイマーはそのセッションの中にしか無い。起こした cruise が再開の規定（cruise の `SKILL.md` の 3 の 4）どおりに扱う。出力でそう言う。
6. **`/login` の経路は残す**（仕様の穴 3）——手順の原本にどちらを選ぶかを書く。

### autopilot: `spec-loop-autopilot <版> [--account <名前>] --switch [ループの引数 …]`

`autopilot-start.py` のフラグ `--switch`。

1. **動いているループがロックを持っていれば、記録の pid を名指して 7**——止めない（仕様の穴 1）。
2. トークンの `--check`（今までの起動の 5）——0 でなければ 6（保険にも台帳にも触れない）。
3. **保険が張られていれば、外して新しいアカウントで張り直す**——間隔・`--restart-on-cost`・ループの引数は張ってあったものを引き継ぎ、`--account` だけ替える。
4. **台帳が `stopped` なら、点検の後に running に戻す**（`--resume` と同じ。`--switch` があれば `--resume` は要らない）。
5. ループを起こす（今までの起動の 7）。

### 共通

- **手順の原本は 1 か所**——公開ページ `docs/usage/switch-account.md`（新規）。cruise の `SKILL.md`（再開タイマーの限界の段落）・`references/usage-limit.md`・autopilot の `SKILL.md` の 5・公開ページ `docs/plugins/spec-loop-autopilot.md`・`docs/usage/cruise-long-lived-token.md` の「アカウントを分ける」はそこを指すだけ。

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた）

- **穴 1: 動いているもの（ほかのセッションの cruise・autopilot のループ・worktree に残った背景の検査）を `--switch` が止めるか。** Issue は「止めるかどうかは決める」と書く。
  - 選択肢: (a) 止めない——動いている cruise・ループがあれば名指して起こさずに止まる（7）。残った背景の検査は名指して先へ進む ／ (b) 確かめてから止める（`kill`）——対話の問いが要る ／ (c) 黙って止める
  - **決めた値: (a)**。理由: 止める対象の見分けは `ps` の行の文字列で、別の利用者・別のリポジトリの同じ番号の cruise を誤って止めうる。止めると前のセッションの途中の書き込み（台帳・worktree）が壊れうる。起動口は非対話（不在の再開・cron）でも走るので、問いを置けない。止めるのは利用者が名指しされた pid を見て決める。残った背景の検査は、cruise の再開の規定（`parallel.md` の「止まっている枠の持ち主」）が親の側で扱う。
  - 確認の Issue: #1994
- **穴 2: cruise の再開の保険（セッションの中のタイマー）を `--switch` が張り直すか。** Issue は「張り直すかを決める」と書く。
  - 選択肢: (a) 張り直さない——起こした cruise が再開の規定どおりに扱う（`--absent` なら張らない・居る再開なら訊き直す）／ (b) 起動口が `--timer` を付けて起こす ／ (c) 起動口が OS のジョブを張る
  - **決めた値: (a)**。理由: タイマーは `CronCreate` でセッションの中にしか無く、起動口（セッションの外）からは張れない。(b) の `--timer` は「タイマーの発火」の印で、付けると起動時の問いが出なくなる（cruise の `SKILL.md` の 3 の 4）。(c) は cruise の外側のループを OS のジョブで起こす別の仕組みで、Issue の範囲を越える。
  - 確認の Issue: #1995
- **穴 3: `/login` の経路（対話のセッションでアカウントを替える）を残すか。** Issue は「残すかを決め、残すならどちらを選ぶ場面かを書く」と書く。
  - 選択肢: (a) 残す——席に居て同じセッションの文脈で続けたいときは `/login`、離れる・長期トークンで回す・セッションが止まったときは `--switch` ／ (b) 廃して `--switch` だけ
  - **決めた値: (a)**。理由: `/login` は対話ログインのトークン（8 時間で切れる——#584）で、離れる回には向かないが、席に居て会話の文脈を残したい回には `--switch`（新しいセッション）より軽い。廃すると利用者の今の手段を奪う。
  - 確認の Issue: #1996

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/scripts/launch-with-long-token.sh` — モード `--switch`・置いた起動口の形 3（`--switch` を渡す）・冒頭のコメント（使い方・守る・守らない・終了コード）
- `plugins/dev-loop/skills/cruise/scripts/switch-check.py` — 新規。同じ親の cruise と、進行中の行の worktree に残った背景の検査を名指す（読むだけ）
- `plugins/dev-loop/skills/cruise/SKILL.md` — 再開タイマーの限界の段落から手順の原本を指す 1 文・版の 2 行
- `plugins/dev-loop/skills/cruise/references/usage-limit.md` — 手順の原本を指す 1 文
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `plugins/spec-loop/scripts/autopilot-start.py` — フラグ `--switch`・docstring（使い方・`--switch`・終了コード・守る・守らない）
- `plugins/spec-loop/skills/autopilot/SKILL.md` — 5 に `--switch` と手順の原本を指す 1 文・版の 2 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/usage/switch-account.md` — 新規。手順の原本（公開ページ）
- `docs/usage/cruise-long-lived-token.md` — 「アカウントを分ける」から原本を指す
- `docs/plugins/spec-loop-autopilot.md` — 外側のループの節から原本を指す
- `mkdocs.yml` — nav に新しいページ
- `CLAUDE.md` — `switch-check.py` の行と、`launch-with-long-token.sh`・`autopilot-start.py` の行に `--switch`
- `scripts/test-launch-with-long-token.py` — `--switch` の試料（偽の `ps`）・変異・形 3・`switch-check.py` の変異・変異の観測を同時に当てる（変異が 19 増え、直列では 15 分の時間切れに届いた）
- `scripts/test-autopilot-start.py` — `--switch` の試料（偽の `launchctl`・`crontab`）・変異
- `docs/plans/issue-1982.md` — この計画

触らない:

- `plugins/dev-loop/skills/cruise/scripts/outer-loop.py`・`plugins/spec-loop/scripts/autopilot-loop.py`——ループの写しの突き合わせを崩さない。切り替えは起動口の仕事
- `plugins/dev-loop/skills/dev-loop/scripts/ledger.py`・`run-serial.py`——読むだけ（台帳の場所は `ledger.py path`、枠の記録の形は run-serial の docstring）
- `plugins/dev-loop/hooks/hooks.json`——フックは同じ本体を呼ぶまま

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）

周の大きさ: 手順を述べる箇所は原本 1 つ（`docs/usage/switch-account.md`）と、それを指す 5 か所（1 文ずつ）。起動口の振る舞いは 2 つの本体の docstring・冒頭のコメント（守る・守らない）が正。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と、`docs/` の公開ページ（main への push で GitHub Pages）。

## 受入基準

経路（入口）——(a) 利用者が端末で `dev-loop-cruise [--account <名前>] --switch <親> [--absent]`（置いた起動口）を打つ、(a') 本体 `launch-with-long-token.sh` に直に `--switch` を渡す、
(b) 利用者が `spec-loop-autopilot <版> [--account <名前>] --switch …` を打つ、(c) 公開ページ・スキルの案内を読む。

| # | 不変条件 | 経路 | 守り方・確かめ方 |
| --- | --- | --- | --- |
| 1 | 手順が 1 か所（`docs/usage/switch-account.md`）に書かれ、利用上限の案内（cruise の `SKILL.md`・`usage-limit.md`・autopilot の `SKILL.md`・2 つの公開ページ）はそこを指すだけ | (c) | 読み比べ・`check-site-links.py`（指し先のアンカー） |
| 2a | cruise の `--switch`: 同じ親の cruise がほかで動いていれば（`ps` に見えれば）、名指して起こさずに 7。自分と起動口（直の親）は数えず、上の祖先（同じ親の cruise の中から打った）は数える。別の親の cruise では止まらない（2 パス目のコードレビューの指摘で「祖先は数えない」から直した——本物の起動で番号を含む祖先は同じ親の cruise しか無い） | (a)(a') | テスト（偽の `ps`） |
| 2b | cruise の `--switch`: トークンが無い（44）・読めない・空・先に使われる認証が環境にある・macOS でないなら起こさずに 6。起動のときの登録には進まない（対話の端末でも） | (a)(a') | テスト（偽の `security`・疑似端末） |
| 2c | cruise の `--switch`: 通れば、そのアカウントの項目のトークンを環境変数で渡して `claude "/dev-loop:cruise <親>[ --absent]"` を起こす。トークンは出力・引数に出さない | (a)(a') | テスト（偽の `claude`） |
| 2d | cruise の `--switch`: 進行中の行の worktree に残った背景の検査を名指して、止めずに先へ進む | (a)(a') | テスト（一時の台帳と偽の `ps`・枠の記録） |
| 2e | autopilot の `--switch`: ループが動いていれば（ロックが取れなければ）記録の pid を名指して 7。止めない | (b) | テスト |
| 2f | autopilot の `--switch`: トークンの `--check` が 0 でなければ 6 で、保険も台帳も触らない | (b) | テスト（偽の起動口） |
| 2g | autopilot の `--switch`: 保険が張られていれば、外して新しい `--account` で張り直す（間隔・`--restart-on-cost`・ループの引数は前のまま）。張られていなければ張らない | (b) | テスト（偽の `launchctl`・`crontab`） |
| 2h | autopilot の `--switch`: 台帳が `stopped` なら点検の後に running に戻して起こす（`--resume` なしで）。`--dry-run` は何も書かない | (b) | テスト |
| 3 | 本物の `claude` でアカウントを替えて起動し直すことを、cruise と autopilot で 1 回ずつ確かめる（実機確認） | (a)(b) | **BLOCKED（実機確認）**——線 `実機確認 = Refs でマージ`。Issue に実機での確かめ方をコメントし、`Refs #1982` でマージして Issue を開いたまま残す |
| 4 | 今までの起動口の振る舞い（起動・登録・`--check`・`--status`・フック・置いた起動口・autopilot の起動・保険・`--resume`）が後退しない | (a)(a')(b) | 既存のテスト |
| 5 | 本体の「守る」の行と変異が 1 対 1（autopilot）／守るの行ごとに変異（launcher）で、足した行の変異が殺せる | — | テスト |
| 6 | 版の 3 種類が揃う | — | `check-plugin-versions.py` |

Issue の受入基準との対応: Issue の 1 → 1・Issue の 2 → 2a〜2h（鍵・`claude`・OS のジョブは偽物）・Issue の 3 → 3。

組み合わせ（必須要件の掛け算）: 受入基準 × 2 つの関門 × 2 パス。

この環境で証明できないもの（未証明・BLOCKED）:
- **3（実機確認）**——本物の `claude` を別のアカウントの長期トークンで起こし、利用上限から戻ることは、利用者の鍵と課金を使う。線が `Refs でマージ` なので BLOCKED のまま進める。
- **`ps` に見えない cruise**——対話の `claude` を起こしてから `/dev-loop:cruise` を打ったセッションは、`ps` の行に親の番号が出ない。`--switch` はそれを見つけられない（守らない。原本に「前のセッションを閉じてから打つ」と書く）。

生成物: なし（`skill-metrics.py` の対象は dev-loop の `SKILL.md`——版の 2 行を変えるので `--check` で鮮度を見る。図・書き出しは触らない）。

プロパティテスト: なし（入力の空間が広い不変条件が無い——`ps` の行の当て方は有限の試料（語の境・別の番号・祖先）で見る）

差分テスト: なし（受入基準に「振る舞いを変えない」の項は 4 だが、既存のテストがそのまま見る）

## 既知の限界・決着済みの論点

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| サブコマンドの名前 | `--switch` | Issue が周に任せた。両方の起動口で同じ名前 |
| cruise の判定を bash に書く | 採らなかった（`switch-check.py`） | `ps` の行の当て方・台帳の JSON・枠の記録を bash で読むと誤りやすい。読むだけの Python にして試料で当てる |
| 起動口のテストの変異を同時に当てる | 採った（`JOBS` = CPU の数、上限 4） | 変異が増えて直列では 15 分を超えた（手元で `timeout 900` が 124 で切れた）。観測は変異ごとに別の木・試料ごとに別の一時ディレクトリで互いに独立。出力の並びは変異の並びのまま |
| autopilot の保険を張り直すときの引数 | 張ってあったものを引き継ぎ、`--account` だけ替える（`--no-long-token` は外す） | Issue の「新しいアカウントで張り直す」。保険は利用者が前に張ったもので、`--switch` が替えるのはアカウントだけ——今回の引数に替えると、張ったときの決め（上限・間隔）を黙って替える。**いま起こすループには今回の引数だけが渡る**（ふだんの起動と同じ。原本と docstring に書いた——1 パス目のコードレビューの指摘 2） |

## 関門の採否

| パス | 関門 | 指摘 | 採否 | 理由・直し |
| --- | --- | --- | --- | --- |
| 1 | Verifier | V1-1: `switch-check.py` の「祖先は数えない」を判別する試料が無い（`mine = {os.getpid()}` の変異が素通り） | 直す | 偽の `ps` が `PARENT` を switch-check の親の pid に置き換え、祖先の行が同じ親の cruise に当たる試料と、変異「祖先を数える」を足した |
| 1 | Verifier | V1-2: 残った背景の検査から自分・祖先を除く行が判別されない（`seen = set()` の変異が素通り） | 直す | 祖先の行が worktree のパスを含む試料と、変異「自分と祖先を残った背景の検査に名指す」を足した。`running` は 7 で先に終わるので `seen = set(mine)` にした |
| 1 | Verifier | V1-3: 原本の終了コードの表の 0 の行の `--dry-run` は autopilot だけ | 直す | 「（autopilot だけ）」を足した |
| 1 | /code-review | CR1-1: オプションを番号の前に置いた外側のループ（`outer-loop.py --max-launches 30 1992`）を見落とす（受入基準 2a） | 直す | `outer-loop.py` の後ろの語のどれかが番号なら数える（止まる側に倒れる——守らないに書いた）。試料と変異「外側のループで番号の前のオプションを見ない」を足した |
| 1 | /code-review | CR1-2: いま起こすループは今回の引数、張り直す保険は前の引数——計画の理由と食い違う | 直す（記述） | 振る舞いは変えず、原本・docstring に「いま起こすループには今回の引数だけ」と書き、計画の理由を直した |
| 1 | /code-review | CR1-3: 前の保険が `--no-long-token` なら、張り直しても `--account` が効かない | 直す | `rearm` が前のフラグから `--no-long-token` を外す。守るの行・試料・変異を足した |
| 1 | /code-review | CR1-4: `--switch` の 6 の「手順:」が長期トークンのページを指す | 直す | `--switch` の中で `PAGE` を切り替えの手順のページにした。試料と変異を足した |
| 2 | Verifier | 0 件（観察: `outer-loop.py <別の親> -- … <この親>` も数える——止まる側。守らないの範囲が `--` の後ろに触れていない） | 直す（記述） | 守らないに「`--` の後ろの語」を足した |
| 2 | /code-review | CR2-1: 番号を含む祖先は本物の起動では同じ親の cruise のセッションだけ——「祖先は数えない」は、その cruise の中から打った回に 2 体目を起こす | 直す | 除くのを自分と起動口（直の親）だけにし、上の祖先は数える。受入基準 2a の文言を直した（理由は表に）。試料「上の祖先」（7）と変異「起動口を数える」「上の祖先も除く」 |
| 2 | /code-review | CR2-2: `outer-loop.py 01992`（外側のループは先頭の 0 を受ける）を見落とす | 直す | 外側のループの語に `0*` を許す。試料と変異 |
| 2 | /code-review | CR2-3: autopilot で台帳が stopped かつ張り直しに失敗すると、台帳は running に戻ったまま理由も消える | 記録だけ | 保険を張るには running が要るので順序は変えない。止まるときの文言と docstring の守らないに書いた |
| 狭いパス | Verifier | N1: `0*` を `0?` にする変異（`outer-loop.py 001992` を数えない）が素通り——試料は先頭の 0 が 1 つだけ | 記録だけ | 本体は正しい（Verifier が実プロセスで確かめた）。テストの試料の穴。狭いパスの指摘は直さず PR コメントで人間に渡す |
| 狭いパス | Verifier | N2: `\s+0*` を `\s*0*` にする変異（`outer-loop.py 21992` を同じ親と数える）が素通り——手前に数字が付く番号の試料が無い | 記録だけ | 同上 |
| 当て直し | Verifier | 0 件（手元の check-all で落ちた `test-autopilot-start.py` の既存の変異「stopped を --resume なしで戻す」の当てる先が、この周が変えた行で消えていた——当てる先を新しい行に直した a0840363 に当てた） | — | ほかの変異の当てる先は全部 1 か所（Verifier が数えた） |

## 未解決の判断

（無し）

## 経験の還元

- この周の起票: 3 件（仕様の穴 1〜3 の確認の Issue——不在の線 `仕様の穴 = 推奨で決めて起票`）

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1982-switch-account`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1982`・起点 `origin/main`（`refs/remotes/origin/HEAD`）・base `a0d9337e53d531f1fc2c1ca089f0cfe004bfb2c7`
- 割り目（手順 4 の完了時）: 割らない（cruise の周）
- 割り目（2 パス目の前）: 割らない（cruise の周）
- 関門: 1 パス目（Verifier・/code-review）→ 直し b760ef98 → 2 パス目（両方）→ 直し 7aee494a → 狭いパス（反証 2 件——直さず PR コメントで人間に渡す）。
- PR: #1993（`Refs #1982`。この周はマージしない——線に `マージ` が無い）
- 狭いパスの起点 b760ef98・終点 7aee494a
- 手元の check-all（46f76012 の時点から走らせ、途中で直しを重ねた回）: `test-autopilot-start.py`（上の変異の当てる先）と `test-check-formal-rerun-jobs.py`（「信号 SIGINT: 20 秒で終わらない」——この周が触っていない spec-loop の TLC の並列。並行の周の検査と重なった負荷の下）が落ちた。前者は a0840363 で直し、当て直しを通した

## 関門の記録

```dev-loop-gates
周の base: a0d9337e53d531f1fc2c1ca089f0cfe004bfb2c7
関門: Verifier 1 46f760121555158395e16650c78b2ab51c7f7d41 反証=2
関門: /code-review 1 46f760121555158395e16650c78b2ab51c7f7d41 指摘=4
関門: Verifier 2 b760ef98 反証=0
関門: /code-review 2 b760ef98 指摘=3
関門: 狭いパス b760ef98 7aee494a 反証=2
関門: 当て直し d29cf567 a0840363 反証=0
受入基準: 1 満たす
受入基準: 2a 満たす
受入基準: 2b 満たす
受入基準: 2c 満たす
受入基準: 2d 満たす
受入基準: 2e 満たす
受入基準: 2f 満たす
受入基準: 2g 満たす
受入基準: 2h 満たす
受入基準: 3 BLOCKED 判断=実機確認
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たす
マージの反映: ドキュメントとプラグインの配布
```
