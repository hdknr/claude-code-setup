# Issue #2049: cruise-start.py の `--switch` が `--no-timer` を引き継がず、張らないと選んだ再開の保険を張る

- 出所: cruise #2018 の周の途中の課題（本文の先頭が `<!-- cruise-found: #2018 -->`）。元の周 #2014（PR #2030）の 1 回目の `/code-review` が #2013 の差分に挙げた指摘。
- **不在の周**——`/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）から委ねられた子の周。`AskUserQuestion` は使わない。
- 台帳の確かめた線（出所: 利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  直す線 = 既定 / 仕様の穴 = 推奨で決めて起票 / 実機確認 = Refs でマージ / マージ = 関門を通ればマージ / 周の途中の課題 = 台帳に足して直す / マージ前の判断 = 推奨で決めて起票（後退・未達を含む）
- 直す線: `既定`（出所: cruise の確かめた線）。
- 元の Issue が `cruise-found` なので、この周で見つけた行は found-lines.md の 3 つ（受入基準を破る・利用者に見える誤り・この周が持ち込んだ後退）に当たらなければ記録だけ（「後続の後続」）。
- 版の上げ方: **patch**（プラグイン `dev-loop` 3.2.0 → 3.2.1。不具合の修正）。マージの直前の取り込みで衝突すれば親が扱う。

## 変更範囲

触る:

- `plugins/dev-loop/skills/cruise/scripts/cruise-start.py` — 記録の `args` に `no_timer` を残し、`--switch` が何も置かれなければ引き継ぐ。docstring の `--switch` の節と「守る」
- `scripts/test-cruise-start.py` — #2049 のシナリオと変異
- `docs/usage/switch-account.md` — 公開ページの `--switch` の引き継ぎと保険の項
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/dev-loop/skills/*/SKILL.md` — 版の 2 行
- `docs/plans/issue-2049.md` — この計画ファイル
- `plugins/dev-loop/skills/dev-loop/scripts/launch-with-long-token.sh` — 冒頭のコメントの `--switch` の 3 だけ（1 パス目の /code-review の指摘 3 で広げた。振る舞いは変えない）
- `plugins/dev-loop/skills/cruise/references/usage-limit.md` — 「アカウントを替えて起こし直す」の 1 文（同じ指摘 3 で広げた）

触らない:

- `launch-with-long-token.sh` の振る舞い（本体の `--switch` は `--no-timer` を含む残りの引数をそのまま `cruise-start.py --switch` に渡す——変えない。コメントだけ直す）
- `outer-loop.py`・`ledger.py`・ほかの cruise のスクリプト
- PR #2030 の記録だけの残り 3 件（切り離した子の setsid・ログの失敗／保険の張り直しの出力の順／起動口の `--switch` の単独の `--absent`）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本の無いリポジトリ）

## デプロイ経路

プラグインの配布（main へのマージ → カタログ）と、公開ページ（`docs/` → GitHub Pages）。

## 受入基準

不変条件 × 経路。保険（launchd の plist）を張りうる入口は、既定の起動（`dev-loop-cruise <親>`）・`--switch`（本体の `--switch` → `cruise-start.py --switch`）・`--tick`（保険そのもの）の 3 つ。`--interactive` は外すだけ、`--status`・`--timer-remove`・`--stop` は張らない。

| # | 不変条件 | 経路 | 証明手段 |
| --- | --- | --- | --- |
| 1 | `--no-timer` で起こしたループを、何も置かずに `--switch` すると、保険を張らない（張ってあれば外す）。ループの引数は今までどおり引き継ぐ | `--switch`（引き継ぎ） | テスト（偽の `launchctl`・plist の有無）。直す前に赤・直した後に緑（陽性対照） |
| 2 | 引き継いだ `--no-timer` を記録に残し、続けて `--switch` しても張らない | `--switch` 2 回 | テスト |
| 3 | `--no-timer` で起こした既定の起動は、記録の `args.no_timer` を真にする | 既定の起動 | テスト |
| 4 | `--switch` に引数を 1 つでも置けば何も引き継がない（`--no-timer` を置かなければ張り、記録の `no_timer` は偽） | `--switch`（置いた） | テスト（仕様の穴 1 の推奨） |
| 5 | `no_timer` の無い古い記録（#2049 より前の起動口が書いた）は張る側に読む | `--switch`（古い記録） | テスト |
| 6 | 起こし直しを外した台帳（`launch.choice`）で張らなかったことは `no_timer` として残さない——作り直して既定に戻った台帳の `--switch` は張る | 既定の起動 → `--switch` | 既存のテスト（`--switch: 作り直して既定に戻った台帳では…保険を張る`）と変異 |
| 7 | `--tick` が起こしたループの記録は `no_timer` を偽にする（保険が張ってある） | `--tick` | コードの読み（`--tick` は保険が打つ形なので、保険が在る） |
| 8 | 既存の振る舞い（引数・claude の引数・間隔の引き継ぎ、`--no-timer` を置いた `--switch`、ロック・7・3）を壊さない | 全部 | `scripts/test-cruise-start.py` の既存の試料と変異が全部緑 |
| 9 | docstring と公開ページ（`docs/usage/switch-account.md`）が振る舞いと合う | 文書（1 パス目の指摘対応で広げた: 本体 `launch-with-long-token.sh` の冒頭のコメントの `--switch`・cruise の `references/usage-limit.md` の切り替えの 1 文も） | 読み合わせ（関門） |
| 10 | 版が 3 か所で揃い、生成ブロックが新しい | 版 | `check-plugin-versions.py`・`skill-metrics.py --check`・`check-all.py` |

- 証明できないもの（未証明）: なし。**本物の launchd で保険が張られないこと**は #2013 の実機確認（Refs）の範囲で、この周の基準は起動口が何を書き呼ぶか（偽の `launchctl` と plist）で決める。
- 生成物: `SKILL.md` の測定値（設計ドキュメント §8.2 の生成ブロック）——版の 2 行だけを変えるので `skill-metrics.py --check` で鮮度を見る。図の書き出しは該当なし。
- プロパティテスト: なし（入力は「前の記録の `no_timer`（真・偽・無い）」×「`--switch` に置いたものの有無」の小さな組で、例で全部の組を当てる）
- 差分テスト: なし（振る舞いを意図して変える周。変えない部分は既存の試料と変異で見る）

## 仕様の穴（不在の線 `仕様の穴 = 推奨で決めて起票` で、推奨により決めた。確認の Issue は親が立てる——子は立てない）

1. **`--switch` に引数（ループの引数・claude の引数・`--interval`）を置いたとき、前の `--no-timer` を引き継ぐか。**
   - (A) 引き継がない——今の「1 つも置かなければ全部を引き継ぎ、置けば何も引き継がない」と同じ扱いにする（張らないなら `--no-timer` も置く）。
   - (B) いつも引き継ぐ——置いても `--no-timer` だけは残す（張り直したいときに `--switch` からは戻せず、`--stop` してから既定の起動で打ち直す）。
   - **推奨: (A)**。理由: 引き継ぎの決まりが 1 つで済み、`--interval`（保険の間隔）と同じ組で扱える。置いた利用者は全部を自分で決めている。

## 既知の限界・決着済みの論点

（両方の関門に毎パス渡す。決着の理由が誤っていると判断したなら、それは新しい反証である。）

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 引数を置いた `--switch` で `--no-timer` を引き継がない | 採った（仕様の穴 1 の推奨 A） | 引き継ぎの決まりを 1 つに保つ。docstring と公開ページに書いた |
| 本体の `launch-with-long-token.sh --switch` を変えない | 採った | `--no-timer` も残りの引数として `cruise-start.py --switch` に渡る。引き継ぎは `cruise-start.py` が決める |
| 本物の launchd での確かめ | この周の範囲の外 | #2013 の実機確認（Refs でマージ）の範囲 |
| PR #2030 の記録だけの残り 3 件 | 触らない | Issue の本文が記録だけとした |

## 関門の採否（1 パス目）

| # | 出所 | 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- | --- | --- |
| V1-1 | Verifier 1 | `--tick` が記録に書く `no_timer: False` を守る試料が無い（変異 2 本が素通り） | 示せる（Verifier の変異の観測） | 無し（#7 は「コードの読み」で、コードは正しい） | 残課題（試料の穴——記録だけ） |
| C1-1 | /code-review 1 | 引き継ぎの行が、置いた `--no-timer` でも「--no-timer で起こしたループ」と出し、起こし直しを外した台帳では「30 分おき」と出す | 示せる（レビューの probe） | 無し（張るかは正しい。表示だけ） | 残課題（found-lines: 受入基準を破らず、表示の言い回しの誤り。起こし直しを外した台帳の表示は #2014 からある） |
| C1-2 | /code-review 1 | 公開ページが `--no-timer` のループの切り替えで保険を張り直す方法を書いていない | 示せない（書いてないことの指摘。書いた文は事実と合う） | 無し | 残課題 |
| C1-3 | /code-review 1 | 本体のコメントと usage-limit.md が「保険を新しいアカウントで張り直す」と無条件に言う——この周で偽になった | 示せる（`launch-with-long-token.sh` 26 行・`usage-limit.md` 85 行） | #9（文書が振る舞いと合う。この周が偽にした文） | 直す（範囲を広げた——変更範囲と #9 に書いた） |
| C1-4 | /code-review 1 | `--timer-remove` で外した選択は記録に残らず、`--switch` が張り直す（pre_existing） | 示せる（レビューのシナリオ） | 無し（この周の前から。Issue の範囲外） | 残課題（記録だけ） |
| C1-5 | /code-review 1 | 試料の「陽性対照」の名前の行は前提を見ているだけ（判別は後ろの行） | 示せない（いまは判別している） | 無し | 残課題（試料の名前——記録だけ） |

## 未解決の判断・確認待ち

- 仕様の穴 1（上）——推奨 (A) で進めた。確認の Issue は親が立てる。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2049-switch-keeps-no-timer`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2049`・起点 `ffb8b8d2`・base の参照 `origin/main`（`refs/remotes/origin/HEAD`）・base の SHA `ffb8b8d222e8e079236dad227798a4d0d974d41b`
- 割り目（手順 4）: 割らない（cruise の周）
- 交絡を潰した手順: 陽性対照——#2049 の試料を直す前の `cruise-start.py`（`ffb8b8d2` の版）に当てて 6 件が赤、直した後は 0 件（同じ `suite`）。
- 1 パス目の指摘対応の起点: `03372cfb`（1 パス目の関門に渡した時点の HEAD）
- Verifier 1 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2049-verifier-1-20261218T005601Z.md`（dev-loop:dev-loop-verifier・sonnet）
- /code-review 1 パス目: 報告のファイル `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2049-code-review-1-20261218T005601Z.md`

## 経験の還元

- この周の起票: 0 件（cruise の子は起票しない。仕様の穴 1 の確認の Issue は親が立てる）
