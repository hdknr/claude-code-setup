# Claude Code Setup

Claude Code のセットアップガイドを mkdocs で構築・公開するプロジェクト。

**このファイルは毎セッション全文が文脈に載る。** ここにあるのは、どの作業でも守ることと、作業の前に読むファイルの表である。
**ファイルごとの説明・手順の詳細・経緯・実測は `notes/` を正とする。** スクリプトやプラグインのファイルを足したら、説明は表の該当する `notes/` のファイルに書く。

## プロジェクト構成

- `docs/` - mkdocs ドキュメントソース（**公開サイトになる**。Part 1〜3 + 付録リンク集・プラグインのページ・周の計画ファイル `docs/plans/`）
- `diagrams/` - drawio ダイアグラムソース（`diagrams/icons/` にブランドアイコン SVG）と、書き出しの宣言 `exports.json`
- `.claude-plugin/` - マーケットプレイスカタログ（`marketplace.json`）
- `plugins/` - プラグイン配布用ディレクトリ（**main に入ると利用者に配られる**）
  - `workspace-setup/`（コマンド）・`cmux/`・`orca/`（GitHub Issue/PR を扱うスキル）
  - `dev-loop/` - 1 Issue = 1 周のループ志向開発スキル
  - `spec-loop/` - dev-loop の手前にある要求側のループ
  - `screen-spec/`・`platform-spec/`・`design-system/` - 画面設計書・基盤要件・デザインシステムを spec-loop の決まりで扱うプラグイン
- `scripts/` - CI から呼ぶチェックスクリプトと、プラグインのスクリプトの回帰テスト（標準ライブラリのみ・ローカルでも実行可）
- `notes/` - 作業の前に読むファイル（下の表。公開サイトには載らない）
- `.claude/` - `commands/` と、dev-loop の追補設定 `dev-loop.md`
- `.github/workflows/` - `docs.yml`（Pages のデプロイと図の鮮度）・`plugins.yml`（歯止めと回帰テスト）・`release.yml`

## 作業の前に読むファイル

**触るものに当たる行のファイルを、着手前に読む。** 自動では載らない。

| 触るもの・すること | 読むファイル | 入っている節 |
| --- | --- | --- |
| drawio・`exports.json`・設計ドキュメント §8.2 の数字 | `notes/diagrams.md` | 図表の更新／書き出し忘れは差分では見えない／同じ形がもう 1 つある |
| `plugins/` の中身・版・`description`、「更新が届かない」の調査 | `notes/plugin-update.md` | プラグインの更新／version を上げるだけでは届かない／キャッシュに在ることは、読み込まれることではない／description は 3 箇所にある |
| main の取り込み・マージ・歯止めを回す範囲 | `notes/merge-and-checks.md` | 並行する周は、同じ版に上げて衝突する／歯止めは毎回全部回す |
| `SKILL.md` の節・`references/`・`prompts/` | `notes/skill-md.md` | `SKILL.md` は条件つきの節を `references/` に出す |
| 規範・件数・指し先・「この変異で赤になる」を書く | `notes/writing-rules.md` | 規範の原本は、スキルのディレクトリだけ／「ここには書かない」ではなく「〇〇を正とする」と書く／散文で書いた「この変異で赤になる」も、機械で当てる |
| `claude plugin eval`・`plugins/*/evals/` | `notes/evals.md` | 振る舞いを Eval で当てる |
| トークンの計測 | `notes/token-metrics.md` | トークン使用量を測る |
| ガードの挙動の計測 | `notes/guard-os.md` | ガードの挙動を別の OS で測る |
| リポジトリ全体の歯止め・計測のスクリプト、ワークフロー、`cmux`・`orca`・`workspace-setup` | `notes/repo-scripts.md` | ファイルごとの説明 |
| `plugins/dev-loop/` | `notes/dev-loop.md` | 同上 |
| dev-loop のテスト・計測（`scripts/`） | `notes/dev-loop-scripts.md` | 同上 |
| spec-loop のスキル・判定役・Q&A 表・レビュー会・関門 | `notes/spec-loop-skills-qa.md` | 同上 |
| spec-loop の見積り・レビューの記録・TLC の走らせ直し・設計書と基盤の表・図 | `notes/spec-loop-review-formal.md` | 同上 |
| spec-loop のサインオフ・提案書・scaffold・作り直しの量 | `notes/spec-loop-proposal-scaffold.md` | 同上 |
| spec-loop の版・マージ・MkDocs・autopilot・formal-baseline・TLC/Alloy の確かめ | `notes/spec-loop-versions-autopilot.md` | 同上 |
| spec-loop のテスト（PPTX・表・関門・画面と TypeScript の scaffold） | `notes/spec-loop-tests-1.md` | 同上 |
| spec-loop のテスト（レビューの記録・版・scaffold・autopilot・形式検査） | `notes/spec-loop-tests-2.md` | 同上 |
| `plugins/screen-spec/` ／ そのテスト | `notes/screen-spec.md` ／ `notes/screen-spec-tests.md` | 同上 |
| `plugins/design-system/` ／ そのテスト | `notes/design-system.md` ／ `notes/design-system-tests.md` | 同上 |
| `plugins/platform-spec/` とそのテスト | `notes/platform-spec.md` | 同上 |

## 開発コマンド

```bash
uv sync --no-install-project    # 依存関係インストール
uv run mkdocs serve              # ローカルプレビュー (http://127.0.0.1:8000)
uv run mkdocs build              # サイトビルド
```

## 図表の更新

drawio ファイルを編集したら、**書き出しスクリプトで書き出す**。生の CLI を直接叩かない:

```bash
python3 scripts/export-diagrams.py <name>    # 例: architecture（拡張子は不要）
```

- **指紋（`diagrams/exports.json`）と、設計ドキュメント §8.2 の生成ブロックを手で書かない。** 後者は `python3 scripts/skill-metrics.py` が書く（`SKILL.md` を編集したら走らせる）
- 新しい図は、先に `exports.json` にエントリを作る

### 書き出し忘れは差分では見えない

CI（`docs.yml`）の `check-diagram-freshness.py` が指紋で見る。書き出し直して `git diff` で比べる方法は採れない
（同じソースから書き出してもバイトは一致しない。12 件を書き出し直して 6 件しか一致しなかった）。詳細は `notes/diagrams.md` を正とする。

## プラグインの更新

`plugins/` 配下の `SKILL.md` やコマンド定義を変更したら、**バージョンを必ず上げる**（据え置くと、利用者のキャッシュが更新を検知できない）。
**3 種類の箇所を同じ版に揃える**:

- `plugins/<name>/.claude-plugin/plugin.json` の `version`
- `.claude-plugin/marketplace.json` の該当プラグインの `version`
- そのプラグインが持つ `SKILL.md` **すべて**の、見出しの直後の 2 行（`<!-- skill-version: … -->` と `> **このスキルの版: …**`）

刻み方は semver——能力・手順の追加は **minor**、不具合・記述の修正は **patch**、既存の使い方が壊れる変更は **major**。
**版が 0.x のプラグインは、壊れる変更も minor で上げ**、移行の手順を原本（`references/`）に書く。
詳細・確認のコマンド・利用者に届くまでの実測は `notes/plugin-update.md` を正とする。

### キャッシュに在ることは、読み込まれることではない

読み込まれる版を決めているのは `~/.claude/plugins/installed_plugins.json` で、キャッシュに在る最大の版ではない。
記録を進めるのは `claude plugin update`（利用者の操作）。常に最新を使うなら `scripts/link-skills.sh` を**メインの作業ツリーから**実行する。
詳細は `notes/plugin-update.md` を正とする。

### description は 3 箇所にある

- **JSON の 2 箇所（`marketplace.json` と `plugin.json`）は同じ値に揃える。** `SKILL.md` の frontmatter は揃えない（起動の判断に使う別目的の文章）
- どれかを直したら、残りも点検する。片側だけが正しいときは、コミットメッセージの**最後の段落**（`Co-Authored-By:` と同じ段落）に `Skip-description-sync: <理由>` を書く

詳細は `notes/plugin-update.md` を正とする。

### 並行する周は、同じ版に上げて衝突する

**マージが通ったことは、版が正しいことを意味しない**（両側が同じ版に上げていると衝突しない）。main を取り込むときは:

1. `git merge origin/main`
2. 生成ブロック（設計ドキュメント §8.2）が衝突したら、main 側を取ってから `python3 scripts/skill-metrics.py` で書き直す。
   衝突は塊ごとに解く——**`git checkout --ours`／`--theirs` でファイルごと取らない**（衝突していない側の変更まで捨てる）
3. **版を次の patch に上げる**（上の 3 種類の箇所）
4. `git diff origin/main` で、main との正味の差分がその周の変更だけであることを見る
5. **PR を出した後のマージ直前の取り込みなら、ローカルの `check-all.py` は回さず**、`python3 scripts/check-plugin-versions.py` と
   `python3 scripts/skill-metrics.py --check` の 2 本だけ回して push し、`gh pr checks <n>` で PR 側の CI が全部通るのを見る。
   マージの直前に `git fetch` してから `git merge-base --is-ancestor origin/main <PR の先端>` で確かめ、含まなければ取り込み直す。
   PR を出す前の取り込みなら、`check-all.py` を回してから push する

cruise の周の版の順は、cruise の `references/parallel.md` の「版とマージの順」を正とする。
取り込みで増えた検査の見つけ方、main が変えた値を前提にしたコメントの探し方は `notes/merge-and-checks.md` を正とする。

### 歯止めは毎回全部回す

**1 本ずつ選ばない。** コミットする前に、**これ 1 本**を回す:

```bash
python3 scripts/check-all.py        # 歯止めと回帰テストを全部（本数は出力が言う）
```

- **「この編集はあの検査に関係ない」と判断して省かない**——関係の有無を判断する側が間違える
- **手元の緑を根拠に「緑」と報告しない。** 手元の既定は変異を一部間引く（全部当てるなら `--all-mutants`）。push したあと `gh pr checks <n>` で PR 側を見る。
  `no checks reported` は CI が走っていない
- **例外は、PR を出した後のマージ直前の main の取り込みだけ**（上の 5）。マージの前に PR 側の CI を見ることは省かない

理由と経緯は `notes/merge-and-checks.md` を正とする。

### 振る舞いを Eval で当てる

`claude plugin eval` は**課金する**。CI からは呼ばない。worktree 隔離セッションからは起動できない。
**Eval の scaffold を手で走らせない**——`git config` がリポジトリ共有の設定に入り、全 worktree に効く。
手順と、git が動くホストかの確かめ（陽性対照）は `notes/evals.md` を正とする。

### 書き方の決まり

- **dev-loop の規範は、スキルのディレクトリ（`SKILL.md` と `references/*.md`）の中にしか書かない**。README・公開ページ・設計ドキュメントは指すだけ
- 複製を寄せるときは「ここには書かない」ではなく**「〇〇を正とする」と書く**。件数は 1 箇所にだけ書く

詳細は `notes/writing-rules.md` を正とする。

## Git ワークフロー

- Issue 対応はブランチを切って PR 経由でマージ（ブランチ名: `issue/<番号>-<説明>`）
- main への直接プッシュはしない
- コミットメッセージに `Fixes #<番号>` を含めて Issue を自動クローズ

## デプロイ

- リポジトリ: github.com/hdknr/claude-code-setup（公開）
- サイト: https://hdknr.github.io/claude-code-setup/
- main への push で GitHub Actions が自動デプロイ
