# リポジトリ全体の構成と、全体に掛かるスクリプト

> 読むとき: `scripts/` の歯止め・書き出し・計測、`diagrams/`、ワークフロー、`workspace-setup`・`cmux`・`orca` を触るとき。

- `docs/` - mkdocs ドキュメントソース（Part 1〜3 + 付録リンク集）
- `diagrams/` - drawio ダイアグラムソース（`diagrams/icons/` にブランドアイコン SVG）
  - `exports.json` - source → 書き出しの宣言と、書き出し時点の前提の指紋。
    **指紋は手で書かない**（`scripts/export-diagrams.py` が更新する）
- `.claude-plugin/` - マーケットプレイスカタログ（`marketplace.json`）
- `plugins/` - プラグイン配布用ディレクトリ
  - `workspace-setup/` - ワークスペース初期セットアップの**コマンド**（このプラグインだけスキルを持たない）
  - `cmux/` - cmux ウィンドウで GitHub Issue/PR を扱うスキル
  - `orca/` - Orca の内蔵ブラウザで GitHub Issue/PR を扱うスキル（`cmux/` の Orca 版）
- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `check-all.py` - **歯止めと回帰テストを全部回す入口**（**CI からは呼ばない**
    ——CI は各スクリプトを個別のステップとして呼ぶ。そのほうがどれが落ちたか UI に出る）。
    **中で並列に回す**（#430。既定は CPU の数、`--jobs 1` で直列。**並列で安全である前提と出力の順は docstring を正とする**）。
    **入力が前回の緑から変わっていない回帰テストは `CACHED` として回さない**（#1151。飛ばすかはハッシュで機械が決める。`--no-cache` で全部。
    **何を入力に数え、何を取りこぼすかは docstring を正とする**——取りこぼしの砦は、全部回す PR 側の CI。**差分が軽いパスだけの PR では重いジョブを飛ばす**——`ci-changes.py`。#1785）。
    **`--shard K/N` を受け CI が全シャードを回す回帰テスト（`THINNED`）は、既定で `--shard 1/4` を渡して変異を間引く**（#1556。`--all-mutants` で全部。
    全部の変異は PR 側の CI が当てる。**何を間引き、何が変わらないかは docstring を正とする**）
    - `check_all_trace/usercustomize.py` - 上のキャッシュが、回帰テストとその子の Python の読んだものを集める audit hook（#1151。
      **`check-all.py` が `PYTHONPATH` で差し込むだけで、手で読み込まない**。`sitecustomize` にしないのは Homebrew の Python が自前のものを持つから）
  - `check-plugin-versions.py` - カタログ構造と version 一致。**`agents/` の定義が許可リストで、
    読み取りと `Bash` 以外のツールと `model:` を持たないこと**も見る（#217）
  - `check-version-bump.py` - 中身を変えたのに version を上げていない差分（PR 限定）。
    **base の先端より版が下がった差分も落とす**（#253。比較は数値——`1.38.10` > `1.38.9`）
  - `test-check-version-bump.py` - 上の回帰テスト（変異テストを含む）
  - `check-description-sync.py` - description の同期漏れ（PR 限定）
  - `check-context-growth.py` - 使うたびに全文が載る文（`SKILL.md`・`CLAUDE.md`・`agents/`・`prompts/`）が、理由なく増えた差分と、上限の字数を超えたファイル（PR 限定。#2154・#2144）。
    **何を数え、何を守らないかは docstring を正とする**
  - `test-check-context-growth.py` - 上の回帰テスト（変異テストを含む）
  - `check-plan-scope.py` - 差分が計画ファイルの「変更範囲」に収まっているか（PR 限定）。**依存の申告（#996）も、プラグインの `check-deps-declared.py` の判定を読み込んで当てる**
  - `check-norm-markers.py` - `（必須）` が原本（**スキルのディレクトリ**＝
    `SKILL.md` ＋ `references/*.md`）の外に漏れていないか
  - `check-duplicate-counts.py` - **同じファイルの中で、同じ語句に違う数が付いていないか**
    （#138。**免除は `dup-counts-ok: <語句>` で語句を名指しさせる**）
  - `test-check-duplicate-counts.py` - 上の回帰テスト（変異テストを含む）。
    **`次の 6 つ` のような助詞を伴わない件数表現は収集しない**（#150。
    **広げる案は実データに当てて捨てた**——**何を守り何を守らないかは docstring を正とする**）
  - `check-bold-flanking.py` - **`plugins/` の Markdown の太字の `**` が、CommonMark（GitHub の描画）の flanking の規則で
    開け閉めできるか**（#525。決めた値は #537。手で直す周が 3 度続き、どの周も一部しか見つけていなかった）。
    **免除は行ごとの印 `bold-flanking-ok: <理由>` で名指しする。何を守り何を守らないかは docstring を正とする**
  - `test-check-bold-flanking.py` - 上の回帰テスト（変異テストを含む。試料は GitHub の描画で確かめた形）
  - `check-mutation-claims.py` - **散文で書かれた「この変異で赤になる」を機械で当てる**
    （#151。**`mutation-claim:` で始まる 1 行を主張の隣に置く**。
    **退避先に `.git` を持ち込まない**——worktree の `.git` は本体を指すファイルなので、
    素の `cp -R` では外に出ない。**「当てられなかった」は緑ではない**。
    **他の歯止めを子プロセスで回すので 1 本だけ重い**。
    **中で並列に当てる**（#431。退避先を作業者ごとに分ける。既定は CPU の数、`--jobs 1` で直列）。
    **何を守り何を守らないかは docstring を正とする**）
  - `test-check-mutation-claims.py` - 上の回帰テスト（変異テストを含む）
  - `check-skill-pointers.py` - **スキルの中の指し先**（`references/…` `prompts/…`
    `scripts/…`）が実在するか（#136。**`check-site-links.py` は絶対 URL しか見ない**）。
    **`../` で始まる指し先も見て、プラグインの外へ出たら落とす**（#216）。
    **散文の指し先（`下の「X」`・`` `references/x.md` の「X」 ``）の X も照合する**（#205）。
    **プラグイン直下の `agents/*.md` と `references/*.md` も見て、プラグインの根から解決する**（#332）
  - `test-check-skill-pointers.py` - 上の回帰テスト（変異テストを含む）
  - `check-plan-counts.py` - **計画ファイルの件数の行**（`- この周の起票: N 件`。dev-loop 手順 8）が
    集める側のパターンに当たる形で 1 本だけあり、入れ子の中に無いか（#384。**周の途中の計画ファイルも見る**
    ——PR の CI がマージ前の関門になる。**免除の条件と、何を守らないかは docstring を正とする**）
  - `test-check-plan-counts.py` - 上の回帰テスト（変異テストを含む）
  - `check-site-links.py` - 公開サイトへの絶対リンクが解決するか
    （`plugins/` だけでなく `CLAUDE.md` や `scripts/` も見る。**範囲の限界は docstring を正とする**）
  - `check-diagram-freshness.py` - drawio を編集して書き出しを更新していない乖離
  - `export-diagrams.py` - drawio の書き出しと `diagrams/exports.json` の更新（**CI からは呼ばない**）
  - `token-metrics.py` - ローカルのトランスクリプトからトークン使用量を集計（**CI からは呼ばない**
    ——入力が `~/.claude/projects/` にあり、リポジトリの外で利用者ごとに違う）
  - `loop-doctor.py` - cruise・autopilot・CI の実行の記録を計測してしきい値で判定し、超過した項目の Issue の下書きを作る（**CI からは呼ばない**。#2178）。
    使う手順は `.claude/skills/loop-doctor/SKILL.md`（配らないスキル）、**しきい値と根拠はスクリプトの `THRESHOLDS`、何を守り何を守らないかは docstring を正とする**
  - `test-loop-doctor.py` - 上の回帰テスト（変異テストを含む。実環境と GitHub を触らない）
  - `diagram_manifest.py` - 上の 2 本が共有する指紋の式と収集規則（**実行しない**。
    式が 2 箇所にあると片方だけ緑になるので 1 箇所に置く）
  - `skill-metrics.py` - `SKILL.md` の節構造を測り、設計ドキュメント §8.2 の
    生成ブロックに書き込む（`--check` で検査のみ）
  - `markdown_fences.py` - コードフェンスの除去と閉じ忘れの検出（**実行しない**。
    `check-plugin-versions.py` と `skill-metrics.py` が共有する。
    式が 2 箇所にあると片方だけ緑になるので 1 箇所に置く）
  - `site_links.py` - 絶対リンクの収集とアンカーの解決（**実行しない**。
    `check-plugin-versions.py` と `check-site-links.py` が共有する。同上）
  - `test-check-norm-markers.py` - 必須マーカー検査の回帰テスト（変異テストを含む）
  - `test-token-metrics.py` - 集計の回帰テスト（変異テストを含む。**本体は CI から呼ばないが
    テストは回す**——`test-export-diagrams.py` と同じ形）
  - `test-check-site-links.py` - リンク検査の回帰テスト（変異テストを含む）
  - `link-skills.sh` - スキルを `~/.claude/skills` へ素のスキルとして symlink する（bare 呼び出し用）
  - `test-check-all.py` - **収録漏れ**（`scripts/` に検査を足して登録し忘れた。**無条件のジョブの `--shard K/N` の行が 1..N を覆う形は全部を回したに数える**——#1475。`full_runs` の docstring を正とする）と
    集約の検査。**CI のステップをコメントアウトしても素通しだったのを直した**（#155。
    **「そもそも無い」と「コメントアウト」を分けて報告するが、
    分けられる条件があり、外れると前者に出る**——**条件は docstring を正とする**）。
    **変異テストを含む**（**何を守り何を守らないかは docstring を正とする**。**`MUTANTS` の観測は最初に破れた表明で止める**——#1560。本体そのままの契約は全部を回す）。
    **ジョブ単位の `if:`・`needs:` は赤だが、決まった形の skip（`needs: changes` と `if: needs.changes.outputs.skip != 'true'`。同じ `jobs:` に無条件の `changes` ジョブが `ci-changes.py` を走らせる）だけは無条件に数える**（#1785。`gated_runs` の docstring を正とする）
  - `ci-changes.py` - **CI の差分から、重いジョブを飛ばしてよいか（`skip`）を決める分類器**（#1785。`plugins.yml` の `changes` ジョブが走らせる）。
    **葉のプラグイン（orca・cmux・workspace-setup）・カタログ・`docs/`・`test-tab-match.py` だけの PR で `skip=true`**、表に無いパス・main への push・分類できない差分は全部回す。
    **`audit` は手元の `check-all.py` のトレースの記録で、条件つきのジョブのテストが軽いパスを読んでいないかを見る（CI からは呼ばない）**。規則と守る／守らないは docstring を正とする
  - `test-ci-changes.py` - 上の回帰テスト（変異テストを含む。本体は一時の git リポジトリに写して走らせる）。
    **実リポジトリの条件つきのジョブのスクリプトのソースに、`LIGHT` から作った軽いパスの名前が無いこと**（`test-tab-match.py` を戻す・軽いパスに重いプラグインを足す陽性対照つき）と、出力の名前が `test-check-all.py` の決まった形・`plugins.yml` の条件と一致することも見る
  - `test-check-plan-scope.py` - 変更範囲の検査の回帰テスト（変異テストを含む）
  - `test-tab-match.py` - orca・cmux の**タブ一致規則**の回帰テスト（#202。変異テストを含む）。
    **本体は両プラグインの `SKILL.md` の共通手順ブロック**——写しを作らず毎回抜き出し、
    偽の `orca` / `cmux` を `PATH` の先頭に置いて bash ごと流す。**実機の出力形は見ない**
  - `measure-guard-os.sh` / `measure-guard-os-inner.sh` / `measure-guard-os.Dockerfile` -
    ガードを Linux（コンテナ）と macOS の両方で発火させて測る（**CI からは呼ばない**。
    `docker` と `claude` を起こすので課金が発生する）。**probe の一覧は `-inner.sh` に
    1 箇所だけ置く**——2 箇所に置くと、観測された差が OS の差か probe の差か判別できない
  - `test-link-skills.py` / `test-check-description-sync.py` /
    `test-check-plugin-versions.py` / `test-check-diagram-freshness.py` /
    `test-export-diagrams.py` / `test-skill-metrics.py` - 上記の回帰テスト。
    **いずれも実環境を対象にしないことをアサートで担保している**
- `mkdocs.yml` - mkdocs 設定
- `pyproject.toml` - Python 依存関係（uv で管理）
- `.github/workflows/docs.yml` - GitHub Pages 自動デプロイ ＋ 図の鮮度チェック
  ＋ `SKILL.md` の測定値の鮮度チェック
- `.github/workflows/plugins.yml` - プラグインカタログの整合チェック
