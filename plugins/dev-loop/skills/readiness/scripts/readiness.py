#!/usr/bin/env python3
"""全部の Issue を回し終えた案件で、テストフェーズへ渡せるか（実装の完了）を確認表で判定し、テストチームへの方向づけの文書を作る（#1832）。

usage: python3 readiness.py scan   --spec-loop <dir> --judgments <判断のファイル> [--canon <正本の根>] [--repo <製品の根>]
       python3 readiness.py report --spec-loop <dir> --judgments <判断のファイル> --issues <Issue の一覧> --out <出力のディレクトリ>
                                   [--canon <正本の根>] [--repo <製品の根>]

`/dev-loop:readiness` の手順の道具である（同じプラグインの `skills/readiness/SKILL.md`）。**機械で決まること**——要件と仕様の ID がどのテストに
つながり、そのテストがローカルで通ったか——を数え、**判断が要ること**（仕様に引かれていない Q&A の決定の振り分け・見た目の比較・流れの途中の
エラー・人に見てほしいこと）はスキルが判断のファイルに書いたものを形と網羅で確かめて表に載せる。**テストを走らせない・デプロイしない・Issue を
立てない・正本を書き換えない。**

- `--spec-loop`: spec-loop プラグインの base ディレクトリ（`scripts/scaffold.py` を持つ）。**版の重ね合わせ・仕様のテストケースの数え方・
  Q&A 表の列と状態・Red テストのファイル名と、それを決める基盤要件の言語の読み方（`decided_language`・`generator_for`）は spec-loop のものを読み込む——写さない**（`formal-sync.py` と同じ形）。
- `--canon`: spec-loop の正本の根（既定は `--repo`）。正本のディレクトリ（既定 `docs`。正本の `CLAUDE.md` の `正本のディレクトリ:` の行）の版を
  **メモリ上で**重ね合わせた全体を見る。
- `--repo`: 製品のリポジトリの根（既定は cwd）。判断のファイルの `suites` の `paths` と、Red テスト（`scaffold/tests/`。`scaffold/` は製品のリポジトリの spec-loop の置き場所の下——spec-loop の `merge-versions.py` の `spec_loop_dir` で読む。#1945）はここから読む。
- `--issues`: `gh issue list --state open --json number,title,body --limit 1000` の出力（JSON の配列）。**`gh` は呼ばない。**
  本文の先頭が `<!-- spec-loop-handoff: v` の開いた Issue（まだ実装を終えていない機能）を穴に数える。

**確認表の行**:

| 要件・仕様 | つながりの数え方 |
| --- | --- |
| 共有の Q&A の決定（`shared/qa.csv` の状態 `反映済み`） | 番号が重ね合わせた全体の `spec/` の文書（内部の Q&A 表 `spec/qa-dev.csv` と形式検査のモデルを除く）に出るか |
| 画面（`requirements/screens/data/screens.csv` の `画面ID`。表が無ければ行も無い） | 画面ID が `suites` の `paths` の下のファイルに出るか（引用） |
| 仕様のテストケース（`spec/` の表の番号。spec-loop の `case_rows`） | **`ref`**——中間表現（`spec/spec_ir.json`）のケースの `ref` がその番号の Red テスト（`scaffold/tests/` の、基盤要件の言語の生成器が決める名前——Python は `test_<機能>.py`、TypeScript は `<機能>.test.mts`）。**引用**——番号が `suites` の `paths` の下のファイルに出る。**2 つを別の列で数える**（ID が出ることと確かめていることは別） |
| 画面でも確かめるケース（中間表現の印。下の「画面でも確かめる印」。印が 1 つも無ければ行も無い） | 番号が**画面のテスト**に 1 件ずつ出るか（下の「画面のテスト」） |

**画面でも確かめる印**（#2142）: spec-loop の中間表現は、Red テストにしたケースのうち画面の部分が残るものに印 `"also": ["screen"]` を付ける（ケースと決定表の行。形と付け方の決まりは spec-loop の
`references/spec-ir.md` の「画面でも確かめる印」を正とする。同じ `ref` のどれか 1 つに印があれば、その番号は画面でも確かめる）。Red テストは関数の戻り値だけを見るので、**印のある番号は、Red テストが緑でも、画面のテストが無ければ穴に残す。**

**画面のテスト**（#2142）: 判断のファイルの `suites` で `"screen": true` と書いた組の `paths` の下のファイル。**画面を動かして確かめる組**（e2e・画面の部品のテスト）にだけ書く——ファイルの名前や中身からは推さない。
`scaffold/` の下（Red テスト・性能テスト）は、`screen` の組の `paths` に入っていても画面のテストと読まない。印のある番号は、画面のテストに**1 件ずつ**出て、そのファイルが通っていれば**確かめた**。

- **番号の範囲は数えない**——端の番号も、間の番号も。範囲と読むのは、番号のすぐ隣（空白・引用符・どの種類の括弧も・バッククォート・`*` は挟んでよい）に、同じ行で次のどれかがあるもの:
  `〜`・`~` と、数字か、英字の後ろに数字が続く語（番号。`~200ms`・`〜e2e` のような、番号でない値や語も）か、最後の部分だけが違う番号（`F1-1〜F1-76`・`F1-1〜76`・`F1-5a〜F1-5f`・`F1-5a〜f`・`行1〜行4`・`F1-1〜F2-3`・`F1-1〜R10`）／ ダッシュ（種類と長さは問わない。`--` も）・`..`・`…`・`から`・`to`・`through` と、最後の部分だけが違う番号（`F1-1 – F1-76`）／
  空白を挟まない `–`・`..` と数字（`F1-1..76`）。`F1-3 - 2 件`・`F1-3、F1-4`・`F1-3〜並べ替え` は範囲でない。同じファイルのほかの場所に 1 件ずつ出ていれば数える。
- **別の番号の一部は数えない**——後ろに `.`・`/`・`:` と数字が続く形（`R-F10.1` は `R-F10` でない）と、数字で始まる番号の前に英数字と `.`・`/`・`:` が付く形（spec-loop の `check_ref` と同じ読み方。全角の `．` は `.` と同じ）。
- **全角の `：`・`／` と、`①`・`²` のような数字の記号**は、番号の中か、番号のすぐ後ろかで読み方を分ける（#2164・#2165）:

  | 所 | `：`・`／` | 数字の記号 |
  | --- | --- | --- |
  | 番号の中 | 半角と同じ（`IPv4/IPv6` は `IPv4／IPv6` でも数える）。**ただし英数字と数字の間は、`ref` もそう書いたときだけ**（`R-F10:2` は `R-F10：2 件` を数えない。`ref` が `R-F10：2` なら数える） | 数字と同じ（`F1-1` は `F1-①`、`1行` は `①行` でも数える）。**ただし英数字のすぐ後ろと、数字だけの番号は、`ref` もそう書いたときだけ**（`F1-11` は `F1-1①` を、`1` は `「①」` を数えない。`ref` が `F1①`・`①` なら数える） |
  | 番号のすぐ後ろ | 番号の続きと読まない（`F1-1：2 件`・`正常系：2 件`・`F1-①：3 件` は、それぞれの番号の引用） | 英数字で終わる番号なら続きと読まない（`F1-1①` は `F1-1` の引用）。ほかの字で終わる番号なら続きと読む（`正常系①` は `正常系` でない）。揃えても数字で始まらない記号（`⑴`・`❶`）は、どの番号の続きとも読まない |

  逆に、`ref` を記号や全角で書いた番号は、テストの半角の綴りでも数える（`①` は `【1】`）。同じ番号の印のある `ref` に綴りが 2 つ以上あれば、どれかの綴りで見る（印の無いケースの `ref` の綴りは見ない）。
- **英字と数字の組でない番号**（決定表の行の `3`・`1.5`・`3-1`・`A` など。数字と `.`・`-`・`/`・`:` だけか、英字だけ）は、`【3】` か `「3」` と書いたものだけを数える——裸の `3`・`1.5` は件数や値と見分けられない。
- **題名に番号が 1 件ずつ出るだけの引用は数える**——テストが期待を確かめているかは読めない（「守らないもの」）。だから確認表に、番号ごとに画面のテストのファイルを出す。
- 印の無いケースと画面ID の引用は、範囲の端も今までどおり数える。

**ref の Red テストの言語**（#2017）: spec-loop の scaffold と同じ決め方で読む——重ね合わせた全体の基盤要件の表（`shared/infra.csv`）の決まった言語の生成器（`generator_for`）で、
表が無い・言語が決まっていない正本は Python（#2015 より前の正本は Python の Red テストしか作られていない）。**生成器の無い言語（Go など）は Red テストを作らないので、ref を数えない。**
**Python のほかの言語（TypeScript）は、そのファイルが `scaffold/tests/` に在るケースだけを ref に数える。Python はファイルの有無を見ない**（#2017 より前のまま——無ければ「結果が無い」で穴になる）。

番号・画面ID が「出る」は、前後が英数字・`_`・`-` に続かないこと（`F1-3` は `F1-30`・`F1-3-1`・`XF1-3` に当たらない）。ファイルは UTF-8 で読み、読めないファイルは飛ばして件数を出す。

**テストの結果**: 判断のファイルの `suites` が、ローカルで回したテストの組（名前・コマンド・パス・`pass` か `fail`）を持つ。ファイルの結果は、そのファイルを含む
`paths` の組の結果である（2 つ以上の組に含まれれば、どれかが `fail` なら落ちたと読む）。ケースは、つながったファイルのどれかが `pass` の組にあれば**確かめた**。

**穴**（`holes` の鍵）:

| 鍵 | 中身（**太字**は理由で残せない——直すか Issue にする） |
| --- | --- |
| `case:<番号>` | **仕様のケースに、つながるテストが無い・つながるテストの結果が無い（どの組にも入っていない——回していない）・つながるテストが全部落ちた**。中間表現の `excluded` に理由つきで挙げたケースは穴にしない |
| `case-screen:<番号>` | **画面でも確かめる印のある番号に、画面のテストが無い・全部落ちた**（`case:<番号>` とは別に数える。Red テストが緑でも消えない。決定表の行の番号など、仕様のテストケースの表に無い番号も） |
| `qa:<No>` | 仕様に引かれていない決定を `振る舞い` に振り分けた・**`暫定反映` の行**・**`確認中` の行**（共有と内部の表。開いている差し戻し） |
| `screen:<画面ID>` | **画面の要求に、つながるテストが無い・結果が無い・全部落ちた** |
| `suite:<名前>` | **テストの組が `fail`** |
| `issue:#<番号>` | **開いている spec-loop の Issue** |
| `visual:<対象>` | 見た目の比較で `違い（直す）` |
| `flow:<シナリオ>` | 流れの途中のエラーが定義に入っていない（`defined` が false） |

**判断のファイル**（JSON。スキルが書く）:

    {"suites": [{"name": "Red テスト", "command": "python3 -m unittest discover scaffold/tests", "paths": ["scaffold/tests/"], "result": "pass"}],
     "qa": {"Q-R-012": {"class": "範囲の外", "reason": "…"}},
     "visual": [{"target": "S-001 注文の画面", "against": "モック", "result": "一致"}],
     "flow_errors": [{"scenario": "受注から出荷", "allowed": "数量を入れ忘れて止められ、直して進む", "defined": true}],
     "holes": {"case:F1-3": {"reason": "…"}, "qa:Q-R-020": {"issue": 1234}},
     "focus": [{"theme": "本物に近いデータでの通し", "detail": "…"}],
     "guide": {"test_guide": "…", "bug_report": "…"}}

- `suites`（`scan`・`report` とも必須）: 1 つ以上。`name`（空でない・重ならない）・`command`（空でない）・`paths`（`--repo` の中の在るパス。1 つ以上。`./` つき・絶対パスも `--repo` からの相対に揃えて読む——symlink は解かない）・`result`（`pass`・`fail`）・`screen`（任意。真偽。画面を動かして確かめる組なら `true`——上の「画面のテスト」）。
  `paths` の下でも、正本のディレクトリ（`--canon` の `docs`）と scaffold の生成物（`scaffold/` の `tests/`・`perf/` の外）は引用を探さない——仕様書と Issue の本文に番号が出るのは確かめたことにならない。
- `qa`: **仕様に引かれていない決定の全部**を、`class` が `振る舞い`・`範囲の外`・`非機能・基盤` のどれかに振り分ける。`範囲の外`・`非機能・基盤` は `reason`（空でない 1 行）が要る。
  引かれていない決定に無い番号は書かない。**`振る舞い` だけが穴**で、`範囲の外` は理由つきで外し、`非機能・基盤` は「実環境で確かめる」として方向づけの既知の制約に渡す。
- `visual`・`flow_errors`: 配列か、`{"none": "<比べる相手・異常の定義が無い理由>"}`。`visual` の要素は `target`・`against`（モック・見本・デザインの正本など）・`result`
  （`一致`・`違い（直す）`・`違い（そのまま）`・`比べられない`。後の 2 つは `reason` が要る）。`flow_errors` の要素は `scenario`・`allowed`（シナリオか受け入れの文書が
  「足してよい」とした異常）・`defined`（真偽）。`target`・`scenario` は重ならない。
- `holes`: 穴の鍵 → `{"reason": "<そのまま残す理由>"}`（理由つきの穴——開いた穴に数えない。上の表の太字の穴には書けない——組を書かなければ引用は探されず「テストが無い」に見えるので、
  ケースと画面はどれも理由で残せない。テストにしないケースは正本の中間表現の `excluded` に理由つきで挙げる）か `{"issue": <番号>}`（Issue にした穴——開いた穴のまま、親 Issue のチェックリストに載る）。
  **今の穴に無い鍵は書かない**（直して消えた穴の古い行を残さない）。
- `focus`: 1 つ以上。`theme`・`detail`（空でない）。`guide`: `test_guide`（テストガイドの使い方）・`bug_report`（不具合の報告の経路）（空でない）。

`scan`: 判断に要るもの——仕様に引かれていない決定（番号と質問）・つながりの無い仕様のケースと画面・ほかの穴——を出す。`suites` のほかの節は読まない。何も書かない。

`report`: 判断のファイルの全部の節を確かめ、`--out` に確認表（`table.md`）と方向づけの文書（`guide.md`）を書く（印 `.readiness` も置く）。
**判定は開いた穴の有無だけで決め、割合（例: 98%）では決めない。** 開いた穴が残れば、`guide.md` の頭に「下書き」と書き、Issue にした穴を
親 Issue のチェックリストの行（`- [ ] #<番号> <中身>`。cruise の `parent-issue.py` が読む形）で出す。

方向づけの文書の節: 1 自動テストで確かめた範囲（組ごとに、確かめたケースの番号）・2 人に重点的に見てほしいこと（`focus` と、見た目の `比べられない`・`違い（そのまま）`）・
3 既知の制約（`非機能・基盤` は実環境で確かめる・`範囲の外`・理由つきの穴・中間表現の `excluded`）・4 テストガイドの使い方と不具合の報告の経路。
**頭に、テスト環境の構築（デプロイ・テストデータ・実環境でのシナリオの実走）はこの文書の範囲の外であることを書く。** 内部の Q&A の番号（`D-`。spec-loop の `check-qa-csv.py` の `INTERNAL_NUMBER`）は、
判断のファイルの自由記述・Q&A の質問・中間表現の理由・組の名前に書かれていても `（内部の番号）` に置き換えて出さず（仕様のケースの番号・画面ID は置き換えない）。

終了コード: 0 実装の完了（開いた穴が無い。`scan` は出し終えた）／ 1 判断のファイルの形か網羅の違反（`report` は書かない）／ 2 判定していない（引数・ファイルが無いか読めない・
正本のディレクトリや版が無い・重ね合わせが決まりに反する・中間表現の形が違う・`--spec-loop` が違うか古い）／ 3 開いた穴が残る（`report` は書いた）／ 5 `--out` が印 `.readiness` の無い、空でないディレクトリ（書かない）か、書けない。

**守ること**:

- 仕様のケースの `ref` と引用を別の列で数え、片方だけのケースはもう片方を 0 と出す
- ref の Red テストのファイル名を基盤要件の言語の生成器で引き（言語が決まっていなければ Python）、生成器の無い言語では ref を数えず、Python のほかの言語は在るファイルだけを ref に数え、Python はファイルの有無を見ない
- spec-loop の言語の読み方（`decided_language`・`generator_for`・`PYTHON` と生成器の `test_file`）を持たない古い spec-loop は 2
- 画面でも確かめる印のある番号を、ケース・トレースのケース・決定表の行のどれからも、Red テストの言語・仕様の表に在るかに依らず集め、画面のテストが無いか全部落ちていれば、Red テストが緑でも穴にする
- 画面のテストは `screen` が `true` の組のファイルだけで、`scaffold/` の下は数えず、番号の範囲・別の番号の一部・英字と数字の組でない裸の番号は数えず、題名の 1 件ずつの番号は数える
- 画面でまだ確かめていない番号を、確認表で「確かめた」とだけ出さず、方向づけの文書の「自動テストで確かめた範囲」に載せない
- 印が 1 つも無ければ、確認表・方向づけの文書・出力に印の行を出さない（印を読めない古い spec-loop でも同じに動く）
- 印の形が違う・`ref` が無い・印を読めない古い spec-loop に印のある中間表現を渡したら 2（印を黙って落とさない）、印があるのに `suites` の `screen` が真偽でなければ 1（印の無い正本では `screen` を読まない——出力も終了コードも変わらない）
- つながるテストが無い・結果が無い・全部落ちたケースと画面を穴にし、中間表現の `excluded` に挙げたケースは穴にしない
- 番号・画面ID は前後が英数字・`_`・`-` に続く箇所を引用に数えない
- 仕様に引かれていない共有の決定を全部振り分けていなければ 1、振り分けの外の番号・決まりの外の `class`・理由の無い `範囲の外`・`非機能・基盤` も 1
- `振る舞い` に振り分けた決定・`暫定反映`・`確認中` の行を穴にし、`範囲の外`・`非機能・基盤` は穴にしない
- `visual`・`flow_errors` が無いか形が違えば 1、`違い（直す）`・定義に無い異常を穴にする
- `suites` の `fail` の組と、開いている spec-loop の Issue を穴にする
- 開いた穴が残れば 3 で「実装の完了」と出さず、無ければ 0。割合では決めない
- `holes` の理由つきの穴は開いた穴に数えず（仕様のケース・画面・落ちた組・暫定反映・確認中・開いている spec-loop の Issue の穴に理由を書けば 1）、Issue にした穴は開いた穴のまま `- [ ] #<番号>` の行（同じ Issue の穴は 1 行）で出し、その行の題に `#<数>`・依存の語を残さない（`parent-issue.py` が読める）
- 今の穴に無い `holes` の鍵は 1
- 方向づけの文書は 4 つの節とテスト環境の構築を範囲の外とする行を持ち、開いた穴が残れば頭に下書きと書き、`D-` の番号をどの欄から来ても出さない
- 書くのは `--out` の `table.md`・`guide.md`・`.readiness` だけで、印の無い空でないディレクトリと、読めない・書けない `--out` には書かずに 5
- `paths` の下でも、正本の文書と scaffold の生成物（`tests/`・`perf/` を除く）からは引用を探さない——ファイルの実体で比べ、symlink・大文字小文字の別綴りで書いた `paths` でも外す。symlink の後ろに `..` を置いて、書いた場所と解いた場所が違う `paths` は 1
- `suites` の無い判断のファイル・読めない入力・無い `--issues`（`report`）は 2（0 にしない）

**守らないもの**:

- **判断が正しいか**——振り分け・見た目の比較・流れの途中のエラーの有無は、スキルが判断して書く。機械は形と網羅だけを見る。
- **Python の Red テストのファイルが在るか**——Python の案件は、ファイルが無くても中間表現の `ref` を数える（#2017 より前のまま。結果は「結果が無い」で穴になる）。
- **Red テストのファイルがそのケースのテストを含むか**——ref はケースの機能の Red テストのファイル（Python は名前、ほかの言語は在ること）で結ぶ。scaffold を回した後に中間表現へ足したケースは、古いファイルが残って組が通っていれば「確かめた」になる（どの言語も同じ）。
- **scaffold が作ったときの言語**——言語は作業中の版まで重ねた正本から読む。言語を変えた版で scaffold を回し直す前に readiness を回すと、前の言語の Red テストは数えず、ref のケースは穴になる（穴が出る側）——今の言語が Python なら Python の名前で数えた ref の結果が無いので「結果が無い」、ほかの言語ならファイルが無いので「テストが無い」。
- **基盤要件の表の言語の行が暫定のときの言語**——決まった言語だけを読む（spec-loop の `decided_language`）。暫定なら言語が決まっていない正本として Python で読む。
- **引用が確かめていること**——番号がテストのファイルに出ても、そのテストがその性質を確かめているかは見ない（だから `ref` と分けて数える）。
- **画面のテストが期待を確かめているか**——番号が題名に 1 件ずつ出れば数える。中身を開いて見るのはスキルである（確認表の「画面でも確かめるケース」のファイル）。
- **`screen` の組が本当に画面を動かすか**——組を分けて書くのはスキルである。画面を動かさないテストを混ぜた組に `screen` を書けば、それも画面のテストと読む。
- **別の機能・別の決定表にある同じ番号の行の区別**——印は番号で引く（spec-loop の決まり）ので、同じ番号の行はまとめて 1 件になり、どれか 1 つの画面のテストで確かめたことになる。
- **全角の `：`・`／` の前までが別の番号でもある番号**——`画面A` と `画面A：1` の両方が番号なら、`画面A：1` の引用は `画面A` の引用にもなる（番号のすぐ後ろの `：` は続きと読まないので）。
- **印の付け忘れ・置き場所の違う印**（機能や最上位に書いた `also`）——付け忘れは spec-loop の監査役が見て、置き場所は scaffold が止める。
- **上に挙げた形のほかの範囲の書き方**（`F1-1 以降`・`F1-1 ほか`・`F1-1から76`・`F1-1 – 76`・最後の部分のほかも違う `F1-1 – F2-3`・行をまたぐ範囲）——端の番号を 1 件の引用と読む。
- **`suites` の結果が本当にいまのものか**——スキルがローカルで回した結果を書く。このスクリプトはテストを走らせない。
- **`suites` の `paths` の下の、`.` で始まる場所と `__pycache__`**——引用を探さない（`paths` そのものが `.` で始まる場所なら、その下は探す）。
- **番号の形に当たらない表のケース**——spec-loop の `case_rows` が数えない表は確認表に出ない（scaffold の見積もりと同じ限界）。
- **画面のほかの要求**（帳票・業務フローの図など）——表の行として持たないものは数えない。
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

PASS, FAIL = "pass", "fail"
RESULTS = (PASS, FAIL)
BEHAVIOR, OUT_OF_SCOPE, NONFUNCTIONAL = "振る舞い", "範囲の外", "非機能・基盤"
QA_CLASSES = (BEHAVIOR, OUT_OF_SCOPE, NONFUNCTIONAL)
QA_NEEDS_REASON = (OUT_OF_SCOPE, NONFUNCTIONAL)
SAME, DIFF_FIX, DIFF_KEEP, NOT_COMPARED = "一致", "違い（直す）", "違い（そのまま）", "比べられない"
VISUAL_RESULTS = (SAME, DIFF_FIX, DIFF_KEEP, NOT_COMPARED)
VISUAL_NEEDS_REASON = (DIFF_KEEP, NOT_COMPARED)
TOP_KEYS = ("suites", "qa", "visual", "flow_errors", "holes", "focus", "guide")
GUIDE_KEYS = ("test_guide", "bug_report")
SCREEN_KEY = "画面ID"
MARKER = ".readiness"
TABLE, GUIDE = "table.md", "guide.md"
OUT_OF_STAGE = "テスト環境の構築（テストチームが使う環境へのデプロイ・テストデータ・実環境でのシナリオの実走）は、この文書の範囲の外である（次の段階）。"
READ_LIMIT = 4 * 1024 * 1024
INTERNAL_REDACTED = "（内部の番号）"
EXCLUDED_NAME = "excluded"
NO_SCREEN_TEST, SCREEN_FAILED = "画面のテストが無い", "画面のテストが落ちた"
PUNCTUATION = [c for c in map(chr, range(0x10000)) if unicodedata.category(c).startswith("P")]
BRACKETS = "".join(re.escape(c) for c in PUNCTUATION if unicodedata.category(c) in ("Ps", "Pe", "Pi", "Pf"))  # 括弧と、向きのある引用符の全部
WRAP = rf"[ \t`*\"'<>{BRACKETS}]*"  # 番号と区切りの間に挟んでよいもの（NFKC の後）
WAVES = "〜~〰∼"
DASHES = "−" + "".join(re.escape(c) for c in PUNCTUATION if unicodedata.category(c) == "Pd" and c not in WAVES)
SIGN = "\0"  # 全角の `：`・`／` と数字の記号の前に置く印（`screen_text`）
BARE = re.compile(r"[0-9][0-9./:-]*|[A-Za-z]+")  # 英字と数字の組でない番号——裸では件数・値・式と見分けられない


class Unjudged(Exception):
    """判定していない（2）。"""


class Violation(Exception):
    """判断のファイルの形か網羅の違反（1）。"""

    def __init__(self, lines: list[str]):
        super().__init__("\n".join(lines))
        self.lines = lines


class Refused(Exception):
    """出力のディレクトリに書かない（5）。"""


def load_spec_loop(directory: Path):
    script = directory / "scripts" / "scaffold.py"
    if not script.is_file():
        raise Unjudged(f"{script}: 無い——--spec-loop は spec-loop プラグインの base ディレクトリ（scripts/scaffold.py を持つ）")
    spec = importlib.util.spec_from_file_location("readiness_scaffold", script)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True  # spec-loop のディレクトリに __pycache__ を書かない
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # 読み込めない spec-loop は判定しない
        raise Unjudged(f"{script}: 読み込めない（{type(exc).__name__}: {exc}）")
    needs = {"scaffold.py": (module, ("set_root", "spec_case_rows", "versions", "qa", "IR_PATH", "EXCLUDED", "QA_PATH", "OUT_DIR", "OUT_NAME", "HANDOFF_MARKER",
                                      "decided_language", "generator_for", "PYTHON")),
             "check-qa-csv.py": (getattr(module, "qa", None), ("INTERNAL_NUMBER", "is_internal_number", "is_provisional", "DONE")),
             "merge-versions.py": (getattr(module, "versions", None), ("INTERNAL_QA_PATH", "SCREENS_DATA", "merge", "find_versions", "is_formal", "Unreadable", "spec_loop_dir", "spec_loop_join", "CanonDirError"))}
    for where, (mod, names) in needs.items():
        for name in names:
            if mod is None or not hasattr(mod, name):
                raise Unjudged(f"{directory}: spec-loop が古い（{where} に {name} が無い）")
    if not callable(getattr(module.PYTHON, "test_file", None)):
        raise Unjudged(f"{directory}: spec-loop が古い（scaffold.py の PYTHON に test_file が無い——言語ごとの Red テストのファイル名を引けない）")
    return module


def handoff_prefix(scaffold) -> str:
    """spec-loop の Issue の本文の印の版の手前まで（`<!-- spec-loop-handoff: v`）——どの版の印も同じ Issue と読む。"""
    marker = scaffold.HANDOFF_MARKER
    if not isinstance(marker, str) or " v" not in marker:
        raise Unjudged(f"spec-loop の HANDOFF_MARKER の形が違う（{marker!r}。版の印 ` v<数>` が無い）——readiness が対応していない spec-loop")
    return marker[:marker.rindex(" v") + 2]


def normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip()


def id_pattern(ident: str) -> re.Pattern[str]:
    return re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(ident) + r"(?![A-Za-z0-9_]|-[A-Za-z0-9])")


def range_patterns(ident: str) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """番号の直後と直前に当てる、範囲の相手の形（docstring の「画面のテスト」。文字列は NFKC の後）。"""
    if BARE.fullmatch(ident):
        peer = r"[「【][A-Za-z0-9./:-]+[」】]"
    else:
        prefix, tail = re.fullmatch(r"(.*?)([A-Za-z0-9]*)", ident, re.DOTALL).groups()
        if not prefix:  # `R10`——頭の英字までを同じとみなす
            prefix = re.match(r"[A-Za-z]*", tail).group(0)
        peer = re.escape(prefix) + (r"[A-Za-z]*[0-9][A-Za-z0-9]*" if re.search(r"[0-9]", tail) else r"[A-Za-z0-9]+")
    letter = r"|[A-Za-z](?![A-Za-z0-9_])" if re.search(r"[A-Za-z]\Z", ident) else ""
    wave, dash = f"[{WAVES}]", rf"(?:[{DASHES}]+|\.{{2,}}|から|(?<=\s)(?:to|through)(?=\s))"
    after = rf"{WRAP}{wave}{WRAP}(?:[A-Za-z_-]*[0-9]|{peer}{letter})|{WRAP}{dash}{WRAP}{peer}(?![A-Za-z0-9_])|(?:–|\.\.)[0-9]"
    before = rf"(?:[0-9]|{peer}){WRAP}{wave}{WRAP}\Z|(?<![A-Za-z0-9_-]){peer}{WRAP}{dash}{WRAP}\Z"
    return re.compile(after), re.compile(before)


def screen_text(raw: str) -> str:
    """NFKC に揃える。揃えると半角の `:`・`/`・数字と見分けられなくなる字（全角の `：`・`／` と、`①`・`²` などの数字の記号の並び）の前に `SIGN` を残す。"""
    out, numeral = [], False
    for c in raw.replace(SIGN, "\1"):  # 元の中身にある同じ字は、印と読まない
        previous, numeral = numeral, c > "\x7f" and unicodedata.category(c) == "No"
        out.append(SIGN + c if c in "：／" or numeral and not previous else c)
    return unicodedata.normalize("NFKC", "".join(out))


def screen_pattern(ident: str, spellings: set[str]) -> re.Pattern[str]:
    """`screen_text` の中の番号（docstring の「画面のテスト」の記号の表）。`spellings` は中間表現の `ref` の綴り（`SIGN` つき）。"""
    written = {len(s[:m.start()].replace(SIGN, "")) for s in spellings for m in re.finditer(SIGN, s)}  # ref が記号で書いた所
    body = ""
    for i, c in enumerate(ident):
        after_word = re.match(r"[A-Za-z0-9]", ident[i - 1:i])
        ambiguous = after_word and re.match(r"[0-9]", ident[i + 1:]) if c in ":/" else after_word or ident.isdigit()  # 番号の続きか別の語かを決められない所
        body += (f"{SIGN}?" if i in written or not ambiguous else "") + re.escape(c)
    end = "" if re.match(r"[A-Za-z0-9]", ident[-1]) else f"(?!{SIGN}[0-9])"
    return re.compile(rf"(?<![A-Za-z0-9_-])(?<![_-]{SIGN}){body}(?![A-Za-z0-9_]|-{SIGN}?[A-Za-z0-9]){end}")


def plain(text: str, written: set[str]) -> str:
    """範囲の相手を見る形: 英数字のすぐ後ろの記号は別の語なので空白で切り（`F1-1①` を `F1-11` と読まない）、ほかの印は外す。番号の綴り `written`（引用と `ref`）にもその形があれば、相手の番号の中の記号なので切らない（`TC①〜TC③`）。"""
    after_word = rf"(?<=[A-Za-z0-9]){SIGN}"
    return (text if any(re.search(after_word, s) for s in written) else re.sub(after_word, " ", text)).replace(SIGN, "")


def citation(text: str, ident: str, spellings: set[str]) -> str | None:
    """`screen_text` の中に番号が 1 件ずつ出れば `one`、範囲の端としてだけ出れば `range`、出なければ None。"""
    after, before = range_patterns(ident)
    found = None
    for m in screen_pattern(ident, spellings).finditer(text):
        if re.compile(rf"[./:]{SIGN}?[0-9]").match(text, m.end()) or ident[:1].isdigit() and re.search(r"[A-Za-z0-9][./:]\Z", text[max(0, m.start() - 2):m.start()]):
            continue  # 別の番号の一部
        if BARE.fullmatch(ident) and text[max(0, m.start() - 1):m.start()] + text[m.end():m.end() + 1] not in ("「」", "【】"):
            continue
        start, stop = text.rfind("\n", 0, m.start()) + 1, text.find("\n", m.end())
        rest = text[m.end():stop if stop >= 0 else len(text)]
        written = spellings | {m.group()}
        if after.match(plain(rest, written)) or before.search(plain(text[start:m.start()], written)):
            found = "range"
        else:
            return "one"
    return found


def screen_marked(scaffold, features: list) -> dict[str, set[str]]:
    """画面でも確かめる印（spec-loop の `references/spec-ir.md` の「画面でも確かめる印」）のある番号 → 中間表現の `ref` の綴り（`screen_text` の形）。形は spec-loop の `check_also` で見る。"""
    key = getattr(scaffold, "ALSO", "also")
    items = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        groups = [("cases", feature.get("cases"))]
        tables = feature.get("tables")
        groups += [(f"tables[{i}].rules", t.get("rules")) for i, t in enumerate(tables if isinstance(tables, list) else []) if isinstance(t, dict)]
        items += [(f"{feature.get('id')}.{where}[{i}]", item) for where, group in groups if isinstance(group, list)
                  for i, item in enumerate(group) if isinstance(item, dict) and key in item]
    if not items:
        return {}
    for name in ("SCREEN", "check_also", "bare_number"):
        if not hasattr(scaffold, name):
            raise Unjudged(f"中間表現に画面でも確かめる印（{key}）があるのに、spec-loop が古い（scaffold.py に {name} が無い）")
    problems, numbers = [], {}
    for at, item in items:
        found = scaffold.check_also(at, item)
        if not found and not (isinstance(item["ref"], str) and scaffold.bare_number(item["ref"])):
            found = [f"{at}: ref が空でない文字列でない: {item['ref']!r}"]
        problems += found
        if not found and scaffold.SCREEN in item[key]:
            numbers.setdefault(scaffold.bare_number(item["ref"]), set()).add(scaffold.bare_number(screen_text(item["ref"])))
    if problems:
        raise Unjudged(f"{scaffold.IR_PATH}: 画面でも確かめる印の形が違う（spec-loop の references/spec-ir.md）: " + " / ".join(problems))
    return numbers


def merged(scaffold, canon: Path, repo: Path | None = None) -> dict[str, bytes]:
    try:
        scaffold.set_root(canon)
    except scaffold.Unjudged as exc:
        raise Unjudged(str(exc)) from None
    if repo is not None and repo.resolve() != canon.resolve():
        # Red テスト（`scaffold/`）は製品のリポジトリの spec-loop の置き場所の下にある（#1945。正本と同じリポジトリなら set_root が決めた置き場所）
        try:
            scaffold.OUT_DIR = scaffold.versions.spec_loop_join(scaffold.versions.spec_loop_dir(repo), scaffold.OUT_NAME)
        except scaffold.versions.CanonDirError as exc:
            raise Unjudged(f"{exc}。判定していない") from None
    docs = canon / scaffold.DOCS
    if not docs.is_dir():
        raise Unjudged(f"{docs}: 正本のディレクトリが無い（--canon は spec-loop の正本の根）")
    versions = scaffold.versions
    try:
        if not versions.find_versions(docs, []):
            raise Unjudged(f"{docs}: 版（v1 など）が 1 つも無い")
        problems, _, _, rendered = versions.merge(docs)
    except versions.Unreadable as exc:
        raise Unjudged(f"{exc}。重ね合わせていない")
    if problems:
        raise Unjudged("版の重ね合わせが決まりに反する（spec-loop の references/versions.md）: " + " / ".join(problems))
    return rendered


def csv_rows(rendered: dict[str, bytes], rel: str) -> list[dict[str, str]]:
    data = rendered.get(rel)
    if data is None:
        return []
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Unjudged(f"{rel}: UTF-8 で読めない")
    return [{k: (v or "") for k, v in row.items() if k is not None} for row in csv.DictReader(io.StringIO(text))]


class Facts:
    """正本と製品から機械で決まること。"""

    def __init__(self, scaffold, canon: Path, repo: Path, suites: list[dict]):
        self.repo = repo
        rendered = merged(scaffold, canon, repo)
        qa = scaffold.qa
        self.internal = re.compile(r"(?<![A-Za-z0-9_])(?:" + qa.INTERNAL_NUMBER.pattern + r")(?![A-Za-z0-9_])")
        spec_texts = []
        for rel in sorted(rendered):
            if not rel.startswith("spec/") or rel == scaffold.versions.INTERNAL_QA_PATH or scaffold.versions.is_formal(rel):
                continue
            try:
                spec_texts.append(rendered[rel].decode("utf-8-sig"))
            except UnicodeDecodeError:
                continue
        spec_text = "\n".join(spec_texts)
        # 共有の Q&A
        self.decided: dict[str, str] = {}      # 反映済みの番号 → 質問
        self.unreferenced: dict[str, str] = {}  # そのうち仕様に引かれていない
        self.provisional: list[tuple[str, str]] = []
        self.open_rows: list[tuple[str, str]] = []
        for rel, internal in ((scaffold.QA_PATH, False), (scaffold.versions.INTERNAL_QA_PATH, True)):
            for row in csv_rows(rendered, rel):
                number, state, question = row.get("No", "").strip(), row.get("状態", "").strip(), row.get("質問", "").strip()
                if not number:
                    continue
                if qa.is_provisional(row):
                    self.provisional.append((number, question))
                elif state == qa.DONE:
                    if not internal:
                        self.decided[number] = question
                        if not id_pattern(number).search(spec_text):
                            self.unreferenced[number] = question
                else:
                    self.open_rows.append((number, question))
        # 画面
        self.screens = [row.get(SCREEN_KEY, "").strip() for row in csv_rows(rendered, scaffold.versions.SCREENS_DATA + "screens.csv") if row.get(SCREEN_KEY, "").strip()]
        # 仕様のケース
        self.cases: dict[str, tuple[str, int]] = {}
        for rel, line, number, _ in scaffold.spec_case_rows(rendered):
            self.cases.setdefault(normalize(number), (rel, line))
        # 中間表現の ref と excluded
        self.refs: dict[str, set[str]] = {}
        self.excluded: dict[str, str] = {}
        self.marked: dict[str, set[str]] = {}  # 画面でも確かめる印のある番号 → ref の綴り
        raw = rendered.get(scaffold.IR_PATH)
        if raw is not None:
            try:
                ir = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeDecodeError, ValueError, RecursionError):
                raise Unjudged(f"{scaffold.IR_PATH}: JSON として読めない")
            if not isinstance(ir, dict):
                raise Unjudged(f"{scaffold.IR_PATH}: 最上位が JSON のオブジェクトでない")
            features = ir.get("features") or []
            excluded = ir.get(scaffold.EXCLUDED) or []
            if not isinstance(features, list) or not isinstance(excluded, list) or any(
                    isinstance(f, dict) and not isinstance(f.get("cases") or [], list) for f in features):
                raise Unjudged(f"{scaffold.IR_PATH}: features・features[].cases・{scaffold.EXCLUDED} が配列でない（spec-loop の references/spec-ir.md）")
            self.marked = screen_marked(scaffold, features)
            # Red テストのファイル名は基盤要件の言語の生成器が決める（#2017。spec-loop の scaffold と同じ決め方——表が無い・言語が決まっていなければ Python、
            # 生成器の無い言語は Red テストを作らない）。Python のほかの言語は在るファイルだけを数え、Python はファイルの有無を見ない（前のまま）
            language = scaffold.decided_language(rendered)
            generator = scaffold.PYTHON if language is None else scaffold.generator_for(language)
            for feature in features:
                if generator is None or not isinstance(feature, dict) or not isinstance(feature.get("id"), str):
                    continue
                path = f"{scaffold.OUT_DIR}/tests/{generator.test_file(feature)}"
                if generator is not scaffold.PYTHON and not (repo / path).is_file():
                    continue
                for case in feature.get("cases") or []:
                    if isinstance(case, dict) and isinstance(case.get("ref"), str):
                        self.refs.setdefault(normalize(case["ref"]), set()).add(path)
            for item in excluded:
                if isinstance(item, dict) and isinstance(item.get("ref"), str):
                    self.excluded[normalize(item["ref"])] = str(item.get("reason", "")).strip()
        # 組ごとのファイルと引用（正本の文書と scaffold の生成物は、paths の下にあってもテストでないので外す。
        # 文字列でなくファイルの実体（stat の dev と inode）で比べる——symlink・大文字小文字の別綴りで書いた paths でも外す）
        skipped = identities(canon / scaffold.DOCS, repo / scaffold.OUT_DIR)
        allowed = identities(repo / scaffold.OUT_DIR / "tests", repo / scaffold.OUT_DIR / "perf")
        generated = identities(repo / scaffold.OUT_DIR)  # Red テスト・性能テストは、screen の組の下でも画面のテストでない
        screen_files: set[str] = set()
        self.file_results: dict[str, str] = {}
        self.unreadable = 0
        texts: dict[str, str] = {}
        raws: dict[str, str] = {}
        for suite in suites:
            for path in suite["paths"]:
                for file in files_under(repo, path):
                    rel = file.relative_to(repo).as_posix()
                    if not searched(file, repo, skipped, allowed):
                        continue
                    if suite.get("screen") and searched(file, repo, generated, set()):
                        screen_files.add(rel)
                    previous = self.file_results.get(rel)
                    self.file_results[rel] = FAIL if FAIL in (previous, suite["result"]) else PASS
                    if rel in texts:
                        continue
                    try:
                        if file.stat().st_size > READ_LIMIT:
                            raise UnicodeDecodeError("utf-8", b"", 0, 1, "too large")
                        raws[rel] = file.read_text(encoding="utf-8-sig")
                        texts[rel] = unicodedata.normalize("NFKC", raws[rel])
                    except (UnicodeDecodeError, OSError):
                        texts[rel] = ""
                        self.unreadable += 1
        self.citations: dict[str, list[str]] = {}
        for ident in list(self.cases) + self.screens:
            pattern = id_pattern(ident)
            self.citations[ident] = sorted(rel for rel, text in texts.items() if text and pattern.search(text))

        self.screen_tests: dict[str, list[str]] = {}   # 印のある番号 → 1 件ずつ出る画面のテスト
        self.screen_ranges: dict[str, list[str]] = {}  # 印のある番号 → 範囲の端としてだけ出る画面のテスト
        screen_texts = {rel: screen_text(raws.get(rel, "")) for rel in sorted(screen_files)} if self.marked else {}
        for ident, spellings in self.marked.items():
            kinds = {rel: citation(text, ident, spellings) for rel, text in screen_texts.items()}
            self.screen_tests[ident] = [rel for rel, kind in kinds.items() if kind == "one"]
            self.screen_ranges[ident] = [rel for rel, kind in kinds.items() if kind == "range"]

    def screen_outcome(self, number: str) -> str:
        """印のある番号の画面のテストの結果: 確かめた・画面のテストが落ちた・画面のテストが無い。"""
        outcome = self.outcome(self.screen_tests[number])
        if outcome == "確かめた":
            return outcome
        if outcome == "落ちた":
            return SCREEN_FAILED
        ranges = self.screen_ranges[number]
        if ranges:
            return NO_SCREEN_TEST + f"（番号の範囲の引用だけ: {', '.join(ranges)}）"
        return NO_SCREEN_TEST + (f"（英字と数字の組でない番号は 【{number}】 か 「{number}」 と書いたものだけを数える）" if BARE.fullmatch(number) else "")

    def screen_pending(self, number: str) -> bool:
        return number in self.screen_tests and self.screen_outcome(number) != "確かめた"

    def outcome(self, files: list[str]) -> str:
        """つながるファイルの結果: 確かめた・落ちた・結果が無い・テストが無い。"""
        if not files:
            return "テストが無い"
        results = [self.file_results.get(f) for f in files]
        if PASS in results:
            return "確かめた"
        if FAIL in results:
            return "落ちた"
        return "結果が無い"


def identities(*paths: Path) -> set[tuple[int, int]]:
    """在る場所の実体（stat の dev と inode）。無い場所は入れない。"""
    found = set()
    for path in paths:
        try:
            st = path.stat()
        except OSError:
            continue
        found.add((st.st_dev, st.st_ino))
    return found


def searched(file: Path, repo: Path, skipped: set, allowed: set) -> bool:
    """引用を探すファイルか。書いたパスと解いたパスの両方の祖先を近い順にたどり、外す場所が許す場所より先に当たれば探さない。"""
    for chain, stop in ((file.parents, repo), (file.resolve().parents, repo.resolve())):
        for parent in chain:
            try:
                st = parent.stat()
            except OSError:
                break
            ident = (st.st_dev, st.st_ino)
            if ident in allowed:
                break
            if ident in skipped:
                return False
            if parent == stop:
                break
    return True


def files_under(repo: Path, rel: str) -> list[Path]:
    target = repo / rel
    if target.is_file():
        return [target]
    return sorted(p for p in target.rglob("*") if p.is_file() and not any(part.startswith(".") or part == "__pycache__" for part in p.relative_to(target).parts))


def read_json(path: Path, what: str):
    if not path.is_file():
        raise Unjudged(f"{path}: {what}が無い")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Unjudged(f"{path}: {what}を JSON として読めない（{type(exc).__name__}）")


def one_line(value) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value.strip()


def check_screen(suites: list[dict]) -> None:
    """画面でも確かめる印のある正本でだけ当てる（印の無い正本は `screen` を読まない）。"""
    problems = [f"suites[{i}]: screen が真偽でない（{suite['screen']!r}）" for i, suite in enumerate(suites) if not isinstance(suite.get("screen", False), bool)]
    if problems:
        raise Violation(problems)


def check_suites(data, repo: Path) -> list[dict]:
    suites = data.get("suites") if isinstance(data, dict) else None
    if not isinstance(suites, list) or not suites:
        raise Unjudged("判断のファイルに suites（ローカルで回したテストの組。1 つ以上）が無い——テストを回して結果を書いてから当てる")
    problems, names = [], set()
    for i, suite in enumerate(suites):
        label = f"suites[{i}]"
        if not isinstance(suite, dict):
            problems.append(f"{label}: オブジェクトでない")
            continue
        name = suite.get("name")
        if not one_line(name):
            problems.append(f"{label}: name が空か 1 行でない")
        elif name.strip() in names:
            problems.append(f"{label}: name が重なる: {name.strip()}")
        else:
            names.add(name.strip())
        if not one_line(suite.get("command")):
            problems.append(f"{label}: command が空か 1 行でない")
        if suite.get("result") not in RESULTS:
            problems.append(f"{label}: result が {'・'.join(RESULTS)} のどれでもない（{suite.get('result')!r}）")
        paths = suite.get("paths")
        if not isinstance(paths, list) or not paths or not all(isinstance(p, str) and p.strip() for p in paths):
            problems.append(f"{label}: paths が 1 つ以上のパスの配列でない")
            continue
        for p in paths:
            if "\x00" in p:
                problems.append(f"{label}: paths の {p!r} に NUL がある")
                continue
            try:
                target = (repo / p).resolve()
            except (OSError, ValueError, RuntimeError) as exc:
                problems.append(f"{label}: paths の {p!r} を解決できない（{type(exc).__name__}）")
                continue
            if not (target == repo.resolve() or repo.resolve() in target.parents):
                problems.append(f"{label}: paths の {p} が --repo の外を指す")
            elif Path(os.path.normpath(repo / p)).resolve() != target:
                problems.append(f"{label}: paths の {p} は symlink の後ろに .. があり、書いた場所と解いた場所が違う（.. を使わずに書く）")
            elif not target.exists():
                problems.append(f"{label}: paths の {p} が無い（--repo からの相対パス）")
    if problems:
        raise Violation(problems)
    return [{**s, "name": s["name"].strip(), "paths": [Path(os.path.relpath(os.path.normpath(repo / p), repo)).as_posix() for p in s["paths"]]} for s in suites]


def judge_items(value, what: str, key: str, check_item) -> list[str]:
    problems = []
    if isinstance(value, dict) and set(value) == {"none"}:
        if not one_line(value["none"]):
            problems.append(f"{what}: none の理由が空か 1 行でない")
        return problems
    if not isinstance(value, list):
        problems.append(f"{what}: 無いか、配列でも {{\"none\": \"<理由>\"}} でもない")
        return problems
    seen = set()
    for i, item in enumerate(value):
        label = f"{what}[{i}]"
        if not isinstance(item, dict):
            problems.append(f"{label}: オブジェクトでない")
            continue
        name = item.get(key)
        if not one_line(name):
            problems.append(f"{label}: {key} が空か 1 行でない")
        elif name.strip() in seen:
            problems.append(f"{label}: {key} が重なる: {name.strip()}")
        else:
            seen.add(name.strip())
        problems += [f"{label}: {p}" for p in check_item(item)]
    return problems


def visual_item(item) -> list[str]:
    problems = []
    if not one_line(item.get("against")):
        problems.append("against（比べた相手）が空か 1 行でない")
    result = item.get("result")
    if result not in VISUAL_RESULTS:
        problems.append(f"result が {'・'.join(VISUAL_RESULTS)} のどれでもない（{result!r}）")
    elif result in VISUAL_NEEDS_REASON and not one_line(item.get("reason")):
        problems.append(f"result が {result} なら reason（空でない 1 行）が要る")
    return problems


def flow_item(item) -> list[str]:
    problems = []
    if not one_line(item.get("allowed")):
        problems.append("allowed（足してよいとした異常）が空か 1 行でない")
    if not isinstance(item.get("defined"), bool):
        problems.append("defined が真偽でない")
    return problems


def holes_of(facts: Facts, suites: list[dict], qa_judged: dict, visual, flows, issues: list[dict] | None) -> tuple[dict[str, str], set[str]]:
    """(穴の鍵 → 中身, 理由で残せない穴の鍵)。仕様のケースと画面の穴（テストが無い・回していない・落ちた）・落ちた組・暫定反映・確認中・開いている spec-loop の Issue は、
    理由をつけても確かめ終えたことにならない——組を書かなければ引用は探されず「テストが無い」に見えるので、テストが無いも残せない。テストにしないケースは正本の中間表現の `excluded` に挙げる。"""
    holes: dict[str, str] = {}
    fixed_only: set[str] = set()
    for number, (rel, line) in facts.cases.items():
        if number in facts.excluded:
            continue
        files = sorted(facts.refs.get(number, set()) | set(facts.citations.get(number, [])))
        outcome = facts.outcome(files)
        if outcome != "確かめた":
            holes[f"case:{number}"] = f"仕様のケース {number}（{rel}:{line}）: {outcome}"
            fixed_only.add(f"case:{number}")
    for number in facts.marked:
        if facts.screen_pending(number):
            where = "{}:{}".format(*facts.cases[number]) if number in facts.cases else "仕様のテストケースの表に無い番号"
            holes[f"case-screen:{number}"] = f"画面でも確かめるケース {number}（{where}）: {facts.screen_outcome(number)}"
    for ident in facts.screens:
        outcome = facts.outcome(facts.citations.get(ident, []))
        if outcome != "確かめた":
            holes[f"screen:{ident}"] = f"画面 {ident}: {outcome}"
            fixed_only.add(f"screen:{ident}")
    for number, question in facts.unreferenced.items():
        if (qa_judged.get(number) or {}).get("class") == BEHAVIOR:
            holes[f"qa:{number}"] = f"Q&A {number}（{question}）: 振る舞いの決定が仕様に引かれていない"
    for number, question in facts.provisional:
        holes[f"qa:{number}"] = f"Q&A {number}（{question}）: 暫定反映のまま（利用者が確かめていない）"
        fixed_only.add(f"qa:{number}")
    for number, question in facts.open_rows:
        holes[f"qa:{number}"] = f"Q&A {number}（{question}）: 確認中（開いている差し戻し）"
        fixed_only.add(f"qa:{number}")
    for suite in suites:
        if suite["result"] == FAIL:
            holes[f"suite:{suite['name']}"] = f"テストの組 {suite['name']}（{suite['command'].strip()}）: 落ちた"
            fixed_only.add(f"suite:{suite['name']}")
    for issue in issues or []:
        holes[f"issue:#{issue['number']}"] = f"Issue #{issue['number']}（{issue['title']}）: 開いている spec-loop の Issue"
        fixed_only.add(f"issue:#{issue['number']}")
    if isinstance(visual, list):
        for item in visual:
            if item.get("result") == DIFF_FIX:
                holes[f"visual:{item['target'].strip()}"] = f"見た目 {item['target'].strip()}（{item['against'].strip()} と比べた）: 違い（直す）"
    if isinstance(flows, list):
        for item in flows:
            if item.get("defined") is False:
                holes[f"flow:{item['scenario'].strip()}"] = f"流れの途中のエラー {item['scenario'].strip()}（{item['allowed'].strip()}）: 定義に入っていない"
    return holes, fixed_only


def handoff_issues(path: Path, prefix: str) -> list[dict]:
    data = read_json(path, "Issue の一覧（gh issue list --json number,title,body の出力）")
    if not isinstance(data, list):
        raise Unjudged(f"{path}: Issue の一覧が JSON の配列でない")
    found = []
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("number"), int):
            raise Unjudged(f"{path}: number の無い要素がある（gh issue list --json number,title,body の出力を渡す）")
        if str(item.get("state", "OPEN")).upper() != "OPEN":
            continue
        if str(item.get("body") or "").lstrip("\ufeff").startswith(prefix):
            found.append({"number": item["number"], "title": str(item.get("title") or "").strip()})
    return found


def check_judgments(data, facts: Facts, suites: list[dict], issues: list[dict]) -> tuple[dict[str, str], dict[str, dict]]:
    """判断のファイルの残りの節を確かめ、(穴, holes の値) を返す。"""
    problems = []
    unknown = sorted(set(data) - set(TOP_KEYS))
    if unknown:
        problems.append(f"最上位に決まりの外のキー: {', '.join(unknown)}（書けるのは {'・'.join(TOP_KEYS)}）")
    qa_judged = data.get("qa", {})
    if not isinstance(qa_judged, dict):
        problems.append("qa が番号からオブジェクトへの対応でない")
        qa_judged = {}
    qa_judged = {normalize(k): v for k, v in qa_judged.items()}
    for number in sorted(set(qa_judged) - set(facts.unreferenced)):
        problems.append(f"qa: {number} は仕様に引かれていない決定に無い（振り分けるのは引かれていない共有の決定だけ）")
    for number in sorted(set(facts.unreferenced) - set(qa_judged)):
        problems.append(f"qa: 仕様に引かれていない決定 {number}（{facts.unreferenced[number]}）を振り分けていない")
    for number, item in qa_judged.items():
        if not isinstance(item, dict):
            problems.append(f"qa: {number}: オブジェクトでない")
            continue
        kind = item.get("class")
        if kind not in QA_CLASSES:
            problems.append(f"qa: {number}: class が {'・'.join(QA_CLASSES)} のどれでもない（{kind!r}）")
        elif kind in QA_NEEDS_REASON and not one_line(item.get("reason")):
            problems.append(f"qa: {number}: class が {kind} なら reason（空でない 1 行）が要る")
    visual, flows = data.get("visual"), data.get("flow_errors")
    problems += judge_items(visual, "visual", "target", visual_item)
    problems += judge_items(flows, "flow_errors", "scenario", flow_item)
    focus = data.get("focus")
    if not isinstance(focus, list) or not focus:
        problems.append("focus（人に重点的に見てほしいこと）が 1 つ以上の配列でない")
    else:
        for i, item in enumerate(focus):
            if not isinstance(item, dict) or not one_line(item.get("theme")) or not isinstance(item.get("detail"), str) or not item["detail"].strip():
                problems.append(f"focus[{i}]: theme（1 行）と detail（空でない）が要る")
    guide = data.get("guide")
    if not isinstance(guide, dict) or any(not isinstance(guide.get(k), str) or not guide[k].strip() for k in GUIDE_KEYS):
        problems.append(f"guide に {'・'.join(GUIDE_KEYS)}（空でない文字列）が要る")
    elif set(guide) - set(GUIDE_KEYS):
        problems.append(f"guide に決まりの外のキー: {', '.join(sorted(set(guide) - set(GUIDE_KEYS)))}")
    if problems:
        raise Violation(problems)
    holes, fixed_only = holes_of(facts, suites, qa_judged, visual, flows, issues)
    marks = data.get("holes", {})
    if not isinstance(marks, dict):
        raise Violation(["holes が穴の鍵からオブジェクトへの対応でない"])
    for key, item in marks.items():
        if key not in holes:
            problems.append(f"holes: {key} は今の穴に無い（直して消えた穴の行を残さない）")
        elif not isinstance(item, dict) or len(item) != 1 or not (
                ("reason" in item and one_line(item["reason"])) or ("issue" in item and isinstance(item["issue"], int) and not isinstance(item["issue"], bool) and item["issue"] > 0)):
            problems.append(f"holes: {key}: {{\"reason\": \"<1 行>\"}} か {{\"issue\": <番号>}} のどちらか 1 つ")
        elif "reason" in item and key.startswith("case-screen:"):
            problems.append(f"holes: {key}: 画面でも確かめるケースの穴は理由で残せない（画面のテストを足すか、{{\"issue\": <番号>}} にする。印が誤りなら spec-loop の周で印を外す）")
        elif "reason" in item and key in fixed_only:
            problems.append(f"holes: {key}: 仕様のケース・画面・落ちた組・暫定反映・確認中・開いている spec-loop の Issue の穴は理由で残せない（直すか、{{\"issue\": <番号>}} にする。"
                            f"テストにしないケースは正本の中間表現の {EXCLUDED_NAME} に理由つきで挙げる）")
    if problems:
        raise Violation(problems)
    return holes, marks


def case_rows(facts: Facts) -> list[tuple[str, str, int, int, str]]:
    rows = []
    for number, (rel, line) in facts.cases.items():
        refs = sorted(facts.refs.get(number, set()))
        cites = facts.citations.get(number, [])
        if number in facts.excluded:
            state = f"外した（{facts.excluded[number] or '理由なし'}）"
        else:
            state = facts.outcome(sorted(set(refs) | set(cites)))
        if facts.screen_pending(number):
            state += f"。画面はまだ（{facts.screen_outcome(number)}）"
        rows.append((number, f"{rel}:{line}", len(refs), len(cites), state))
    return rows


def summary_lines(facts: Facts) -> list[str]:
    rows = case_rows(facts)
    ref = sum(1 for r in rows if r[2])
    cite = sum(1 for r in rows if r[3])
    both = sum(1 for r in rows if r[2] and r[3])
    neither = sum(1 for r in rows if not r[2] and not r[3] and not r[4].startswith("外した"))
    excluded = sum(1 for r in rows if r[4].startswith("外した"))
    return [f"仕様のケース {len(rows)} 件: ref（Red テスト）あり {ref} 件・引用あり {cite} 件・両方 {both} 件・どちらも無い {neither} 件・外した {excluded} 件",
            *([f"画面でも確かめるケース {len(facts.marked)} 件: 画面のテストで確かめた {sum(1 for n in facts.marked if not facts.screen_pending(n))} 件・"
               f"まだ {sum(1 for n in facts.marked if facts.screen_pending(n))} 件"] if facts.marked else []),
            f"共有の Q&A の決定 {len(facts.decided)} 件: 仕様に引かれていない {len(facts.unreferenced)} 件・暫定反映 {len(facts.provisional)} 件・確認中（共有と内部）{len(facts.open_rows)} 件",
            f"画面 {len(facts.screens)} 件: テストに出る {sum(1 for s in facts.screens if facts.citations.get(s))} 件"
            + (f"（UTF-8 で読めず引用を探していないファイル {facts.unreadable} 本）" if facts.unreadable else "")]


def checklist_title(text: str, internal: re.Pattern[str]) -> str:
    """親 Issue のチェックリストの題——cruise の `parent-issue.py` が題に許さない `#<数>`・依存の語を言い換え（Issue の題・Q&A の質問から来る）、
    内部の Q&A の番号を置き換える（親 Issue は GitHub に貼る）。"""
    text = redact(internal, text)
    text = re.sub(r"#(?=[0-9])", "No.", text)
    text = re.sub(r"depend", "dep.", text, flags=re.IGNORECASE).replace("依存", "依拠")
    return " ".join(text.split())


def redact(internal: re.Pattern[str], text: str) -> str:
    """内部の Q&A の番号を `（内部の番号）` に置き換える。全角で書いた番号（`Ｄ－００１`）も、1 文字ずつ NFKC で揃えた写しで探す——置き換えない部分は元の文字のまま。"""
    shadow = "".join(n if len(n := unicodedata.normalize("NFKC", c)) == 1 else c for c in text)
    out, last = [], 0
    for m in internal.finditer(shadow):
        out += [text[last:m.start()], INTERNAL_REDACTED]
        last = m.end()
    return "".join(out) + text[last:]


def cell(value: str) -> str:
    return " ".join(value.replace("|", "\\|").split())


def code(value: str) -> str:
    """コードスパン——中のバッククォートの並びより長いバッククォートで囲む。"""
    value = " ".join(value.split())
    fence = "`" * (max((len(m) for m in re.findall(r"`+", value)), default=0) + 1)
    pad = " " if value.startswith("`") or value.endswith("`") else ""
    return f"{fence}{pad}{value}{pad}{fence}"


def table_text(facts: Facts, suites, data, holes, marks) -> tuple[str, list[str], list[str]]:
    open_holes = [k for k in holes if "reason" not in (marks.get(k) or {})]
    grouped: dict[int, list[str]] = {}
    for k in holes:
        if "issue" in (marks.get(k) or {}):
            grouped.setdefault(marks[k]["issue"], []).append(checklist_title(holes[k], facts.internal))
    checklist = [f"- [ ] #{number} {' / '.join(texts)}" for number, texts in grouped.items()]  # 同じ Issue の穴は 1 行（parent-issue.py は同じ番号の 2 行を拒む）
    verdict = "実装の完了（開いた穴が無い）" if not open_holes else f"まだ（開いた穴 {len(open_holes)} 件）"
    out = ["# テストフェーズへの引き渡しの確認表", "", f"判定: {verdict}", "", *[f"- {line}" for line in summary_lines(facts)], "",
           "## 要件 → 仕様", "", "### 仕様に引かれていない共有の Q&A の決定", ""]
    if facts.unreferenced:
        out += ["| No | 質問 | 振り分け | 理由 |", "| --- | --- | --- | --- |"]
        for number, question in facts.unreferenced.items():
            item = data["qa"].get(number) or next((v for k, v in data["qa"].items() if normalize(k) == number), {})
            out.append(f"| {number} | {cell(question)} | {item.get('class', '')} | {cell(str(item.get('reason', '')))} |")
    else:
        out.append("なし")
    out += ["", "### 画面", ""]
    if facts.screens:
        out += ["| 画面ID | 引用（ファイル） | 結果 |", "| --- | --- | --- |"]
        for ident in facts.screens:
            cites = facts.citations.get(ident, [])
            out.append(f"| {ident} | {len(cites)} | {facts.outcome(cites)} |")
    else:
        out.append("画面の表が無い")
    out += ["", "## 仕様のケース → テスト → 結果", "", "| 番号 | 場所 | ref（Red テスト） | 引用（ファイル） | 結果 |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {n} | {where} | {r} | {c} | {cell(s)} |" for n, where, r, c, s in case_rows(facts)]
    if facts.marked:
        names = [cell(s["name"]) for s in suites if s.get("screen")]
        out += ["", "## 画面でも確かめるケース（中間表現の印）", "", f"画面のテストと読んだ組: {'・'.join(names) if names else '無い（suites に screen が true の組が無い）'}", "",
                "| 番号 | 画面のテスト（番号が 1 件ずつ出るファイル。中身は読んでいない） | 結果 |", "| --- | --- | --- |"]
        out += [f"| {cell(n)} | {cell(', '.join(facts.screen_tests[n])) or '—'} | {cell(facts.screen_outcome(n))} |" for n in facts.marked]
    out += ["", "## テストの組（ローカル）", "", "| 名前 | コマンド | パス | 結果 |", "| --- | --- | --- | --- |"]
    out += [f"| {cell(s['name'])} | {cell(code(s['command']))} | {cell(', '.join(s['paths']))} | {s['result']} |" for s in suites]
    out += ["", "## 見た目", ""] + items_text(data["visual"], ("target", "against", "result", "reason"), ("対象", "比べた相手", "結果", "理由"))
    out += ["", "## 流れの途中のエラー", ""] + items_text(data["flow_errors"], ("scenario", "allowed", "defined", "reason"), ("シナリオ", "足してよいとした異常", "定義に入っている", "理由"))
    out += ["", "## 穴", ""]
    if holes:
        out += ["| 鍵 | 中身 | 扱い |", "| --- | --- | --- |"]
        for key, text in holes.items():
            mark = marks.get(key) or {}
            how = f"理由つきで残す: {mark['reason']}" if "reason" in mark else (f"Issue #{mark['issue']}" if "issue" in mark else "未処理")
            out.append(f"| `{key}` | {cell(text)} | {cell(how)} |")
    else:
        out.append("なし")
    if checklist:
        out += ["", "## 親 Issue のチェックリスト（Issue にした穴）", "", *checklist]
    return "\n".join(out) + "\n", open_holes, checklist


def items_text(value, keys, heads) -> list[str]:
    if isinstance(value, dict):
        return [f"比べていない・定義が無い: {value['none'].strip()}"]
    if not value:
        return ["なし"]
    lines = ["| " + " | ".join(heads) + " |", "|" + " --- |" * len(heads)]
    for item in value:
        lines.append("| " + " | ".join(cell(shown(item.get(k, ""))) for k in keys) + " |")
    return lines


def shown(value) -> str:
    if isinstance(value, bool):
        return "はい" if value else "いいえ"
    return str(value)


def guide_text(facts: Facts, suites, data, holes, marks, open_holes) -> str:
    """方向づけの文書。内部の Q&A の番号（`D-`。spec-loop の `INTERNAL_NUMBER`）は、判断のファイルの自由記述・Q&A の質問・中間表現の理由・組の名前に書かれていても出さない
    ——置き換えるのは自由記述だけで、仕様のケースの番号・画面ID（`D-` の形でも Q&A の番号ではない）は置き換えない。"""
    def t(value: str) -> str:
        return redact(facts.internal, " ".join(value.split()))

    out = ["# テストチームへの方向づけ", ""]
    if open_holes:
        out += [f"状態: 下書き（実装の完了の前。開いた穴 {len(open_holes)} 件——確認表の「穴」）", ""]
    else:
        out += ["状態: 実装の完了（ローカルで確かめ終えた）", ""]
    out += [OUT_OF_STAGE, "", "## 1. 自動テストで確かめた範囲（手で繰り返さなくてよい）", ""]
    for suite in suites:
        if suite["result"] != PASS:
            continue
        numbers = []
        for number, (rel, _) in facts.cases.items():
            if number in facts.excluded:
                continue  # テストにしないと決めたケースは節 3 に載る
            if facts.screen_pending(number):
                continue  # 画面でまだ確かめていない——手で繰り返さなくてよい範囲に入れない（下の行に載る）
            files = sorted(facts.refs.get(number, set()) | set(facts.citations.get(number, [])))
            if any(facts.file_results.get(f) == PASS and in_suite(f, suite) for f in files):
                numbers.append(number)
        screens = [s for s in facts.screens if any(in_suite(f, suite) for f in facts.citations.get(s, []))]
        out.append(f"- **{t(suite['name'])}**（{code(t(suite['command']))}）: 仕様のケース {len(numbers)} 件"
                   + (f"（{', '.join(numbers)}）" if numbers else "") + (f"・画面 {', '.join(screens)}" if screens else ""))
    pending = [n for n in facts.marked if facts.screen_pending(n)]
    if pending:
        out.append(f"- **画面ではまだ確かめていない**（上の件数に入れていない）: {', '.join(pending)}")
    out += ["", "根拠は確認表の「仕様のケース → テスト → 結果」（ref は Red テストとの機械のつながり、引用はテストのファイルに番号が出ること）。", "",
            "## 2. 人に重点的に見てほしいこと", ""]
    for item in data["focus"]:
        out.append(f"- **{t(item['theme'])}**: {t(item['detail'])}")
    if isinstance(data["visual"], list):
        for item in data["visual"]:
            if item.get("result") in VISUAL_NEEDS_REASON:
                out.append(f"- **見た目（{item['result']}）**: {t(item['target'])}——{t(item['against'])} と。{t(item['reason'])}")
    out += ["", "## 3. 既知の制約", ""]
    for number, question in facts.unreferenced.items():
        item = next((v for k, v in data["qa"].items() if normalize(k) == number), {})
        if item.get("class") == NONFUNCTIONAL:
            out.append(f"- **実環境で確かめる**（{number}）: {t(question)}——{t(item['reason'])}")
    for number, question in facts.unreferenced.items():
        item = next((v for k, v in data["qa"].items() if normalize(k) == number), {})
        if item.get("class") == OUT_OF_SCOPE:
            out.append(f"- **範囲の外**（{number}）: {t(question)}——{t(item['reason'])}")
    for number, reason in facts.excluded.items():
        out.append(f"- **テストにしないと決めた仕様のケース**（{number}）: {t(reason) if reason else '理由なし'}")
    for key, text in holes.items():
        mark = marks.get(key) or {}
        if "reason" not in mark:
            continue  # 内部の Q&A の行の穴（暫定反映・確認中）は理由で残せないので、ここには来ない
        out.append(f"- **残した穴**: {t(text)}——{t(mark['reason'])}")
    out += ["", "## 4. テストガイドの使い方と不具合の報告の経路", "", f"- テストガイド: {t(data['guide']['test_guide'])}",
            f"- 不具合の報告: {t(data['guide']['bug_report'])}"]
    return "\n".join(out) + "\n"


def in_suite(rel: str, suite: dict) -> bool:
    """`rel` が組の `paths`（`check_suites` が `--repo` からの相対に揃えたもの）の下か。"""
    return any(p == "." or rel == p or rel.startswith(p + "/") for p in suite["paths"])


def write_out(out: Path, table: str, guide: str) -> None:
    try:
        if out.exists() and not out.is_dir():
            raise Refused(f"{out}: ディレクトリでない。書かない")
        if out.is_dir() and any(out.iterdir()) and not (out / MARKER).is_file():
            raise Refused(f"{out}: 印 {MARKER} の無い、空でないディレクトリ。書かない（このスクリプトが作ったディレクトリか、空のディレクトリを渡す）")
    except OSError as exc:
        raise Refused(f"{out}: 読めない（{type(exc).__name__}: {exc}）。書かない")
    try:
        out.mkdir(parents=True, exist_ok=True)
        (out / MARKER).write_text("readiness.py の出力（table.md・guide.md）。作り直すと上書きする\n", encoding="utf-8")
        (out / TABLE).write_text(table, encoding="utf-8")
        (out / GUIDE).write_text(guide, encoding="utf-8")
    except OSError as exc:
        raise Refused(f"{out}: 書けない（{type(exc).__name__}: {exc}）。書けたものが残っていれば作り直すまで使わない")


def scan(facts: Facts) -> list[str]:
    lines = [*summary_lines(facts), "", "仕様に引かれていない共有の Q&A の決定（judgments の qa に全部振り分ける）:"]
    lines += [f"  {n}  {q}" for n, q in facts.unreferenced.items()] or ["  なし"]
    holes, _ = holes_of(facts, [], {}, None, None, None)
    lines += ["", "穴の候補（上の決定のうち振る舞いに振り分けたもの・落ちた組・開いている Issue・見た目・流れの途中のエラーは report が足す）:"]
    lines += [f"  {k}  {v}" for k, v in holes.items()] or ["  なし"]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="テストフェーズへの引き渡しの確認表と方向づけの文書（#1832）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "report"):
        p = sub.add_parser(name)
        p.add_argument("--spec-loop", type=Path, required=True)
        p.add_argument("--judgments", type=Path, required=True)
        p.add_argument("--canon", type=Path)
        p.add_argument("--repo", type=Path, default=Path.cwd())
        if name == "report":
            p.add_argument("--issues", type=Path, required=True)
            p.add_argument("--out", type=Path, required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    repo = args.repo.resolve()
    canon = (args.canon or args.repo).resolve()
    try:
        if not repo.is_dir():
            raise Unjudged(f"{repo}: --repo がディレクトリでない")
        data = read_json(args.judgments, "判断のファイル")
        if not isinstance(data, dict):
            raise Violation([f"{args.judgments}: 最上位が JSON のオブジェクトでない"])
        suites = check_suites(data, repo)
        scaffold = load_spec_loop(args.spec_loop.resolve())
        facts = Facts(scaffold, canon, repo, suites)
        if facts.marked:
            check_screen(suites)
        if args.command == "scan":
            print("\n".join(scan(facts)))
            return 0
        issues = handoff_issues(args.issues, handoff_prefix(scaffold))
        holes, marks = check_judgments(data, facts, suites, issues)
        table, open_holes, checklist = table_text(facts, suites, data, holes, marks)
        guide = guide_text(facts, suites, data, holes, marks, open_holes)
        write_out(args.out, table, guide)
    except Unjudged as exc:
        print(f"判定していない: {exc}", file=sys.stderr)
        return 2
    except Violation as exc:
        print("判断のファイルが決まりに反する（書いていない）:", file=sys.stderr)
        for line in exc.lines:
            print(f"  {line}", file=sys.stderr)
        return 1
    except Refused as exc:
        print(f"書かない: {exc}", file=sys.stderr)
        return 5
    print("\n".join(summary_lines(facts)))
    print(f"書いた: {args.out / TABLE}・{args.out / GUIDE}")
    if open_holes:
        print(f"判定: まだ（開いた穴 {len(open_holes)} 件）——「実装の完了」と報告しない")
        for key in open_holes:
            print(f"  {key}  {holes[key]}")
        if checklist:
            print("親 Issue のチェックリスト（Issue にした穴）:")
            print("\n".join(checklist))
        return 3
    print("判定: 実装の完了（開いた穴が無い）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
