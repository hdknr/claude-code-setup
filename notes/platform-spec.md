# platform-spec プラグインの構成と回帰テスト

> 読むとき: `plugins/platform-spec/` とそのテストを触るとき。

- `plugins/` - プラグイン配布用ディレクトリ
  - `platform-spec/` - spec-loop の基盤要件（`shared/infra.csv`）を、組織の開発ガイドのような外部の設計パターン（profile）とつなぐプラグイン（#1312。**spec-loop は platform-spec に依存しない**——
    置かなければ今の `infra.csv` と `check-infra-csv.py` のまま動く。いまは基盤の層の形と照合（#1456）と、版の差分の候補（#1457）と、アーキテクチャと開発の進め方の層を使う側に渡す形にして出す口（#1558）まで。スキルはまだ持たない）
    - `references/` - **決まりの原本**（基盤の層の表の形・形式の版の範囲・案件の設定（版の中の `shared/platform/settings.csv`）・`profile の行` の書き方・照合は `infra-profile.md`、
      spec-loop との境目・対応する spec-loop の版・spec-loop の見つけ方は `spec-loop.md`、アーキテクチャと開発の進め方の層の形・語彙・層ごとの持ち物（platform-spec か使う側か）・出すものの形は `layers.md`）。profile の置き場所と読み方は spec-loop の `references/external-profile.md` を正とし、写さない
    - `scripts/check-infra-profile.py` - 案件の `infra.csv` の末尾の任意の列 `profile の行` が、案件の設定のタグの時点の基盤の層に在るかを照らし、無い ID（別のタグにだけ在る ID も）を名指しする（#1456。
      **spec-loop の重ね方（`merge-versions.py`）・列の名前（`check-infra-csv.py` の `PROFILE_COLUMN`）・外部の profile の読み方（`external-profile.py`）を読み込む——写さない**。読むだけ。
      spec-loop の見つけ方は screen-spec と同じ順の写し（platform-spec は screen-spec に依存しない）。案件の設定の任意の項目 `確かめたタグ`（#1457）も受ける。守る／守らないは docstring を正とする。テストは `scripts/test-check-infra-profile.py`）
    - `scripts/check-profile-diff.py` - 案件の設定のタグと profile の新しい版（`--new` か、手元の clone のタグのうち profile を持つものの中で版の順が最も後ろのもの）を比べ、
      `profile の行` が指す行のうち変わった・消えた・リンクの切れた行を、共有の Q&A 表に起票する候補（`起票の候補: `）として出す（#1457。**番号を振らない。読むだけ**。
      新しい版が `タグ`・`確かめたタグ` と同じなら比べない。設定の読み方と spec-loop の見つけ方は `check-infra-profile.py`、差分は spec-loop の `external-profile.py` を読み込む——写さない。
      spec-loop の `profile-gate.py` が子のプロセスで呼ぶ。決まりの原本は `references/infra-profile.md` の「版の差分と関門」、守る／守らないは docstring を正とする。テストは `scripts/test-check-profile-diff.py`）
    - `scripts/profile-layers.py` - 案件の設定のタグの時点の profile のアーキテクチャの層を spec-review の **Domain Checker の照合先の一覧**（`architecture`。読むコマンドに手元の clone のパスが入るので正本の版の外に置く）に、
      開発の進め方の層を **dev-loop の `.claude/dev-loop.md` の雛形**と正本の `CLAUDE.md` の `impl_module` の行（`dev-loop`。本文は写さず `<リポジトリ>@<タグ>:<パス>` で指し、手元のパスを書かない）にして標準出力に出す（#1558。**読むだけ。使う側は platform-spec を読み込まない**——
      雛形の読み方は dev-loop の `references/profile-template.md`）。設定の読み方と spec-loop の見つけ方は `check-infra-profile.py`、層の読み出しとリンクは spec-loop の `external-profile.py` を読み込む——写さない。
      決まりの原本は `references/layers.md`、守る／守らないは docstring を正とする。テストは `scripts/test-profile-layers.py`）

- `scripts/` - CI から呼ぶチェックスクリプト（標準ライブラリのみ・ローカルでも実行可）
  - `test-check-infra-profile.py` - platform-spec の `infra.csv` と外部の profile の基盤の層の照合（#1456）の回帰テスト（変異テストを含む）。
    **本体は `plugins/platform-spec/scripts/` にある**。**一時ディレクトリに本物の spec-loop と platform-spec の写しを並べ、profile は一時の git リポジトリにタグを付けて作る**（ネットワークに出ない）。
    在る ID・無い ID・タグの外の ID・止まり方（1・4・2）・読むだけ（clone と正本が変わらない）と、**本体の定数が `plugins/platform-spec/references/` と一致すること**を見る。
    **変異の数は docstring の「守ること」の行の数と同じ**（壊さない写しの陰性対照つき）
  - `test-check-profile-diff.py` - platform-spec の profile の版の差分の候補（#1457）の回帰テスト（変異テストを含む）。**本体は `plugins/platform-spec/scripts/` にある**。
    一時ディレクトリに本物の spec-loop と platform-spec の写しを並べ、profile は一時の git リポジトリにタグ（`v9`・`v10`・profile を持たないタグなど）を付けて作る。
    候補の種類と名指し・指していない行を出さない・番号を振らない・新しい版の決め方・止まり方・読むだけと、**候補の性質のプロパティテスト（標準ライブラリの `random`。性質を破る変異で落ちる陽性対照つき）**・
    本体の定数が `references/infra-profile.md` と一致することを見る。**変異の数は docstring の「守ること」の行の数と同じ**
  - `test-profile-layers.py` - platform-spec のアーキテクチャの層と開発の進め方の層の出す口（#1558）の回帰テスト（変異テストを含む）。**本体は `plugins/platform-spec/scripts/` にある**。
    一時ディレクトリに本物の spec-loop と platform-spec の写しを並べ、profile は一時の git リポジトリにタグ（形の違う試料のタグを含む）を付けて作る。
    照合先の一覧と雛形の形・**雛形に手元のパスが出ないこと**・止まり方（1・2・3・4）・読むだけと、**本体の定数が `references/layers.md` と、雛形の印と行の形が dev-loop の `references/profile-template.md`・`SKILL.md` と、
    `impl_module` の行が spec-loop の `references/monorepo.md` の例と一致すること**（崩す陽性対照つき）を見る。**変異の数は docstring の「守ること」の行の数と同じ**
