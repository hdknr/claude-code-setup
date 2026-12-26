#!/usr/bin/env python3
"""形式検査のモデルを残す場所を決め（`target`）、残したモデルの形を確かめ（`check`）、写し終えた一時のディレクトリを消す（`cleanup`）。

usage:
    python3 formal-baseline.py target [--repo <正本リポジトリ>]
    python3 formal-baseline.py check <docs/v<n>/spec/formal/<対象>>
    python3 formal-baseline.py cleanup [--repo <正本リポジトリ>] [--build] [<ディレクトリの絶対パス> …]

**決まりの正は `references/tree.md` の「形式検査のモデル」である**（このプラグインの中にある）。
下の定数（記録の項目・結果と前回のモデルの値）はその写しで、
**写しがずれていないかはこのリポジトリの `scripts/test-formal-baseline.py` が突き合わせて見る**。
`formal-baseline` のスキル（#1031）が 3 つとも呼び、`spec-review` の「モデルを残す」も `check` と `cleanup` を呼ぶ。

`target` — **モデルを書いてよい版**を決める:

- 版は `docs/` 直下の `v<n>`（見つけ方は `merge-versions.py` の `find_versions` を読み込む——写さない）。**書くのは番号が最大の版（作業中の版）だけ**。
- **作業中の版にリリースのタグ `release-v<n>` があれば書かない（3）**——凍結した版を直すと `check-frozen.py` が落ちる。
  次の版を作ってから呼び直す。タグの命名は `check-frozen.py` の `releases` を読み込む（写さない）。
- **手元のタグに加えて、リモートごとに `git ls-remote --tags` で訊いたタグも見る**——`--no-tags` で取った clone や、他の人が付けて
  まだ取っていない `release-v<n>` を「リリースしていない」と読まないため（#1031 の 1 パス目）。**どれか 1 つのリモートでも訊けなければ 2**。リモートが無ければ手元のタグだけを見る。
  **リポジトリの状態は変えない**——`git fetch` は使わない（利用者の `fetch.prune`・`fetch.pruneTags` に従って、手元にだけあるタグ（押す前のサインオフのタグ）を消すため。#1031 の 2 パス目）。
- 0 なら、書く場所（`docs/v<n>/spec/formal/`）と、保存したモデルを探す場所（v1 は同じ場所、v2 以降は重ね合わせた全体
  `build/merged/spec/formal/`——`merge-versions.py docs build/merged` が作る）を出す。

`check` — 残したモデルの 1 つの対象のディレクトリを確かめる:

- **置き場所**: 親が `spec/formal/` で、`<対象>` の名前が英小文字・数字・ハイフンだけ。
- **`README.md` の記録**: `| 項目 | 記録 |` の 2 列の表で、`tree.md` の項目が 1 行ずつ、記録が空でなく、同じ項目が 2 行無い。
  `結果` は `反例なし`／`反例あり` のどちらか（後ろに続けてよいのは `（` で始まる要約だけ。`判定できなかった` の対象は残さない）。
  `前回のモデル` も 4 つの値のどれか（同じく `（` で始まる要約を続けてよい）。
- **`モデルのファイル`**: バッククォートで囲んだファイルの名前が 1 つ以上あり、どれもこのディレクトリの通常のファイルである（`/` を含まない・`README.md` でない）。
- **`性質`（#1949）**: `` `<名前>` `<ファイル>:<行>` <1 文> `` を `、`（直後がバッククォートのものだけ——1 文の中の `、` では割らない）で区切った並びで、名前は 2 回書かない。
  根拠の `<ファイル>` は版のディレクトリ（`docs/v<n>/`）からの正規の相対パスで、`spec/formal/` の外。作業中の版から前の版へ順に探し、最初に見つかったファイルに `<行>` が在ること
  （`<対象>` が `v<n>` の下に無ければ、`spec/` の親から探す）。**TLC の本体（`check-formal-rerun.py` の `tlc_bodies`）があれば、本体の `.cfg` が（注釈の外で）`INVARIANT`・`INVARIANTS`・`PROPERTY`・`PROPERTIES` に挙げる名前と、`性質` の名前が同じ集まりであること**——
  設定にあって記録に無い（欠け）・記録にあって設定に無い、のどちらも違反。TLC でない対象は形と根拠だけを見る。**行が無いのは違反**（前から残したモデルの移行は `references/tree.md` の「性質と性質ごとの陽性対照」）。
- **`環境の仮定`（任意。#1951）**: 行があれば `なし`（仮定が無い）か、`` `<種類>` <実装が守ること 1 文> `` を `、`（直後が種類のバッククォートのものだけ——1 文の中の `、` では割らない）で区切った並び。種類は
  `原子性`・`並行の数`・`失敗のしかた`・`順序` の 4 つで、同じ項（種類と文）を 2 回書かない。`置いた前提`（仕様に無いことを補った点）とは別の項目で、実装が守らなければ「反例なし」が崩れる前提だけを書く。
  行が無くても違反にしない——前から残したモデルは持たない（scaffold は行が無い対象を Issue に写さない）。
- **`陽性対照のファイル`（任意。#1044）**: 行があれば `モデルのファイル` と同じ形で見る。**行が無くても違反にしない**——前から残したモデルは持たない
  （`check-formal-rerun.py` は、行が無い対象を「判定できなかった」にする）。
- **`到達の確かめのファイル`（任意。#1949）**: 同じく、行があれば同じ形で見て、行が無くても違反にしない。**`モデルのファイル`・`陽性対照のファイル` と同じ名前を書けば違反**——到達の確かめを性質の陽性対照に数えない。
- **`図の対応のファイル`・`状態遷移図のファイル`（任意。#1177）**: 同じく、行があれば同じ形で見て、行が無くても違反にしない——前から残したモデルは持たない
  （`formal-statechart.py` は対応が無い対象を描かない）。
- **`実装の対応`・`対応を確かめたコミット`（任意。#1178）**: 2 行ともそろって在るか、そろって無い（無いのは前から残したモデル）。
  `実装の対応` は `未実装` か、`` `<行為>` → `<ファイル>::<関数>` `` を `、` で区切った並び（行為は 2 回書かない。本体のモデル（`モデルのファイル` の `.tla` のうち陽性対照でないもの）が、注釈（`(* … *)`・`\\*`）を除いた本文の行頭から `<行為> ==` で定義していること。
  `.tla` が無い対象（Alloy など）は形だけを見る。本体の `.cfg` が（注釈の外で）名指す名前（`Init`・`Next`・性質）は行為として挙げない。ファイルは正規の相対パス（`./`・`..`・`//`・絶対パスは違反））。`対応を確かめたコミット` は `未実装` か 7〜40 桁の小文字の 16 進で、**`未実装` は 2 行で食い違わない**。
  対応のファイル・関数が在るか、コミットが在るかは見ない（正本と実装のリポジトリが別のことがある——dev-loop の `formal-sync.py` が実装のリポジトリで読む）。
- **`検査の重さ`（任意。#1903）**: 行があれば、TLC の本体・陽性対照・到達の確かめ（`check-formal-rerun.py` の `tlc_bodies`・`tlc_reaches`——`モデルのファイル`・`陽性対照のファイル`・`到達の確かめのファイル` の `.tla` のうち同じ名前の `.cfg` も一覧にあるもの）ごとに
  `` `<名前>.tla` <状態数> 状態・<秒> 秒 `` を `、` で区切って 1 つずつ書いてあり、**秒が走らせ直しの既定の上限（`check-formal-rerun.py` の `TIMEOUT`）の半分を超える回が無い**（ちょうど半分は通す）。
  形の違う項・本体でも陽性対照でも到達の確かめでもない名前・2 回書いた名前・書いていない本体・陽性対照・到達の確かめも違反。行が無くても違反にしない——前から残したモデルは持たない。
- **ディレクトリの中身は、`README.md` と `モデルのファイル`・`陽性対照のファイル`・`到達の確かめのファイル`・`図の対応のファイル`・`状態遷移図のファイル` の一覧だけ**——TLC の `states/`・Alloy の `<名前>/`・出力を落としたファイル・前に残したファイルが在れば違反。

`cleanup` — **Formal Checker が報告したモデルのディレクトリ**（`$TMPDIR` の下で組んで走らせた場所。TLC の `states/` などの作業ファイルが残る）を、
呼び出し元が `spec/formal/<対象>/` に写し終えてから消す（#1601。いつ呼ぶかは `skills/spec-review/references/stage-review-formal.md` の「モデルを残す」を正とする）。
**渡すパスは判定役の報告から来る——信頼できない入力なので、消してよい形かを確かめてから消す**:

- **消すのは、一時ディレクトリ（`tempfile.gettempdir()`——`TMPDIR` を読む——の実体）の下のディレクトリだけ**（一時ディレクトリそのものは消さない）。パスは絶対パスで、それ自体が symlink でないこと
  （途中の symlink は実体のパスで判定する——一時ディレクトリの中から外を指すリンクを辿った先は「外」）。
- **リポジトリ（`--repo` の git の根。git でなければ `--repo` そのもの。既定は cwd）と `HOME` について、それを含むもの・その中のものは消さない**——正本と利用者の家を消さない
  （`TMPDIR` が `HOME` かその祖先を指す環境でも、家の中は消さない）。
- 当たらないパスは**消さずに名指しする**（`消さなかった: <パス>（理由）`）。消し始めて消し切れなかったものも名指しする（`消せなかった: `）。ほかの渡したパスは消す。
- **無いパスは `無かった: ` と言って 0 に数える**——消すものが無い（前の回が消した・判定役が作らなかった）。途中が通常のファイルのパスも実在しえないので無いに数える。**在るのに辿れない（親が読めない）パスは無いと言わず、`消せなかった: ` で名指しする。**
- **正本の根の `build/` の直下の `formal-` で始まるディレクトリは、リポジトリの中でも消してよい**（#1981）——判定役が `$TMPDIR` に書けないときの置き場所（`agents/formal-checker.md` の「モデルの置き場所」）で、
  #1980 では判定役の外で手で作った `build/` の下の作業場所が残って 1 回分で 5.4 GB になった。親（`build/`）は根の実体の直下で symlink でないこと、それ自体が symlink でないディレクトリであること、
  **`git ls-files` が中に追跡されたファイルを 1 つも出さないこと**（git で確かめられなければ消さない）を確かめる。報告のパスとして渡されても同じ確かめで消す。
- **`--build` を付けると、渡したパスに加えて、根の `build/` の直下の `formal-` で始まる全部（ディレクトリと symlink）を同じ確かめで消す**——報告に載らない場所（judge の段で手で作った場所）を残さない。
  `build/` が無ければ `無かった: ` で 0、`build/` が symlink なら辿らずに `消さなかった: ` で 1、中を読めなければ `消せなかった: ` で 1（渡したパスは消す）。**パスも `--build` も無ければ 2。**
- **`--build` では、渡したパスが掃く `build/formal-*` の中（子孫。実体で比べる）なら、引数の検査から外して掃きに任せる**（#2012）——
  書く側が `build/formal-<名前>/<対象>/` のように作って報告の場所に子を渡しても 1 にしない。掃いた後に無ければ `消した: <パス>（掃きで <親> ごと）`、
  残れば `消せなかった: ` で 1（親を消さなかった理由は親の行が言う）。**`--build` を付けなければ今までどおり**——`build/formal-*` の直下でないパスは「一時ディレクトリの下でない」で 1。

終了コード:

- 0: `target` は書く場所を決めた／`check` は形どおり／`cleanup` は渡したパスを全部消した（無かったものを含む）
- 1: `check` の違反（違反を全部出す）／`cleanup` で消さなかった・消せなかったパスがある（全部名指しする）
- 2: 判定していない——git でない・浅い clone・リモートのタグを訊けない・版が無い・版の決まりに反する・ディレクトリが無い・`README.md` が読めない・`cleanup` にパスも `--build` も渡していない・想定外の例外
- 3: `target` で、作業中の版がリリース済み（書かない）

**守ること**:

| 守ること | 破る形 |
| --- | --- |
| 作業中の版がリリース済みなら書く場所を出さない（3） | 凍結した版に書いて `check-frozen.py` が落ちる |
| 版が無い・版の決まりに反する・浅い clone なら 2 で、書く場所を出さない | 「凍結していない」と読み違えて書く |
| リモートのタグも `ls-remote` で訊いて見る。訊けなければ 2 | `--no-tags` の clone・取っていないタグで、リリース済みの版に書く |
| `git fetch` を使わず、リポジトリを変えない | 利用者の `fetch.pruneTags` で、押す前のサインオフのタグが消える |
| 一覧に無いファイル・ディレクトリを違反にする | 検査器の作業ファイルや前の残りが基準のモデルに混ざる |
| 一覧のファイルが無ければ違反にする | 次の回が読むモデルが欠ける |
| 記録の項目が欠けた・空・2 行あるなら違反にする（`陽性対照のファイル`・`到達の確かめのファイル`・`図の対応のファイル`・`状態遷移図のファイル` は欠けてよい——空・2 行は違反） | 次の回が前提や陽性対照を確かめ直せない |
| `性質` の行が無ければ違反にする（#1949） | 何の性質を確かめたかが記録に残らず、自明な不変条件のモデルが基準として残る |
| `性質` の項の形（名前・`ファイル:行`・1 文）が違う・同じ名前が 2 回あれば違反にし、1 文の中の `、` では割らない（#1949） | 根拠の無い性質・名前の取り違えを通す・読点を含む 1 文を形の違反と読む |
| `性質` の根拠のファイルが作業中の版と前の版のどれにも無い・行が無い・`spec/formal/` の中・正規の相対パスでないなら違反にし、前の版にだけある仕様の行は通す（#1949） | 仕様に無い性質を根拠つきに見せる・モデル自身を根拠にする・差分だけの版で前の版の仕様を指せない |
| TLC の本体の `.cfg` が（注釈の外で）検査する性質と `性質` の名前が同じ集まりでなければ違反にする——欠けも余りも。時相の性質（`PROPERTY`）も数え、TLC でない対象は照らさない（#1949） | 設定が検査する自明な性質を記録から落とす・検査していない性質を記録に書く・注釈の中の名前を数える・Alloy の記録を落とす |
| `到達の確かめのファイル` の名前が `モデルのファイル`・`陽性対照のファイル` にもあれば違反にし、一覧のファイルとして残してよいとする（#1949） | 到達の確かめを性質の陽性対照に数える・到達の確かめを残すと違反になる |
| `陽性対照のファイル` の一覧のファイルが無ければ違反にし、一覧のファイルは残ってよいとする | 走らせ直し（`check-formal-rerun.py`）が陽性対照を読めない・陽性対照を残すと違反になる |
| `図の対応のファイル`・`状態遷移図のファイル` の一覧のファイルが無ければ違反にし、一覧のファイルは残ってよいとする（#1177） | 図（`formal-statechart.py`）が対応を読めない・質問から指す図が無い・対応と図を残すと違反になる |
| `結果`・`前回のモデル` は値そのものか、値に `（…）` の要約を 1 つだけ続けた形（閉じた後ろに何も無い）だけを通す | `反例なしかは判定できなかった`・`反例なし（N=3）かは判定できなかった` のような、走らせていないモデルが残る |
| `検査の重さ` の行があれば、秒が `check-formal-rerun.py` の `TIMEOUT` の半分を超える本体・陽性対照を名指して違反にし、ちょうど半分は通す（#1903） | 走らせ直すたびに時間切れ（判定できなかった）になるモデルが基準として残る |
| `検査の重さ` の行があれば、TLC の本体・陽性対照・到達の確かめ（#1949）の書き漏れ・一覧に無い名前・2 回書いた名前・形の違う項を違反にする（行が無いのは通す。#1903） | 軽い本体だけを書いて重い本体を見逃す・別の対象の重さを写す |
| `環境の仮定` の行があれば `なし` か `<種類>` <1 文> の並びだけを通す——種類の外・文の欠け・同じ項の 2 回は違反にし、行が無いのは通す（#1951） | 実装が守る環境の仮定が形のばらばらな文で残り scaffold が Issue に写せない・前から残したモデルが違反になる |
| 置き場所と名前の形を見る | 次の回が同じ名前で探せない |
| `実装の対応`・`対応を確かめたコミット` の片方だけ・`未実装` の食い違い・対応の形の違い・本体が定義しない行為・SHA でないコミットを違反にする（2 行とも無いのは通す。#1178） | dev-loop の周が触れたファイルからモデルを引けない・確かめていないのにコミットだけ進んだ形が残る |
| `SPECIFICATION` が公平性の外で直に使う定義（`Init`・`Next`）を行為として挙げたら違反にする（#1178 の 2 パス目） | `SPECIFICATION Spec` 形の設定で `Next`・`Init` を対応に挙げて書き直し、検査を弱める |
| 行為の定義と設定が名指す名前は、注釈（`(* … *)`・`\\*`）を除いてから読む（#1178 の 2 パス目） | 注釈の中だけの定義を本体が定義する行為として通す・設定の注釈に書いた名前で正しい記録を落とす |
| `cleanup` は一時ディレクトリの実体の下のディレクトリだけを消し、一時ディレクトリそのもの・外（途中の symlink で外を指す先を含む）は消さずに 1（#1601） | 報告のパスの誤りで、一時ディレクトリごと・正本や家のディレクトリを消す |
| `cleanup` は相対パス・symlink・ディレクトリでないものを消さずに 1 | cwd の取り違えでリポジトリの中を消す・リンクの先を消す |
| `cleanup` はリポジトリと `HOME` について、含むもの・その中のものを消さずに 1 | 一時ディレクトリの下に置いた正本（試料・clone）や家・家の中を消す（`TMPDIR` が家かその祖先を指す環境） |
| `cleanup` は根の `build/` の直下の `formal-` で始まるディレクトリを、リポジトリの中でも消す——明示のパスでも `--build` の掃きでも（#1981） | 判定役が `$TMPDIR` に書けずに正本に作った TLC の作業ディレクトリ（GB 単位）が消せずに残る |
| `cleanup` は `build/formal-*` でも、追跡されたファイルを含むもの（git で確かめられないものも）・symlink・ディレクトリでないもの・親が根の `build/` の実体でないものは消さずに 1。`build/` が symlink なら掃かずに 1（#1981） | commit した中身・リンクの先・`build/` を経た外を消す |
| `cleanup` は `build/` の直下でも `formal-` で始まらない名前（`build/spec-review/`・`build/merged/`・`build/formal`）を消さない（#1981） | 判定役の報告のファイル・重ね合わせた全体などほかの道具の作業場所を消す |
| `cleanup` の `--build` は根の `build/` が無ければ 0、パスも `--build` も無ければ 2（#1981） | 前の回が消したもので毎回止まる・何も渡さない呼び出しを「消した」と言う |
| `cleanup --build` で根の `build/` の中を読めなくても、渡したパスは消して 1（#1981） | 掃けないことで、今まで消せていた `$TMPDIR` のモデルの場所まで残す |
| `cleanup --build` で根の `build/` を辿れなければ、`formal-` で始まる子を `消せなかった:` で名指しして 1（#1981） | 種類を見られない子を落として「無かった」で 0 にする |
| `cleanup --build` は、掃く `build/formal-*` の子孫（実体で比べる）として渡したパスを引数の検査から外し、掃いた後に無ければ 0 に数え、残れば 1。`--build` を付けなければ子孫は今までどおり消さずに 1。掃く候補が symlink・渡したパスそのものが symlink なら受け持たない（#2012） | 報告の場所に `build/formal-*` の子を渡すと、掃きで消えたのに 1 で終わる・`--build` を付けない呼び出しが `build/` の下の深いパスを消す・親が消えなかったのに子を「消した」と言う |
| `build/formal-*` の追跡は大文字小文字を問わずに引く（#1981） | 大文字小文字の違う綴りで渡されたパスで、大文字小文字を区別しない FS の上の追跡された中身を消す |
| `cleanup` は消し切れなかったパスを名指しして 1、無いパス（`lstat` が「無い」か「途中がディレクトリでない」と言うもの）だけを 0 に数え、在るのに辿れないパスは名指しして 1 | 消せなかったものを「消した」と言う・前の回が消したもので毎回止まる・辿れないディレクトリを「無かった」と言って残す |

**守らないもの**:

| 守らないもの | なぜ |
| --- | --- |
| **リモートにも押していない `release-v<n>`**（他の人の手元にだけあるタグ） | 訊く先に無いものは見えない。タグは付けたら押す運用で守る |
| **モデルの中身が仕様に合っているか・検査器が本当に走らせたものか** | 判定役の仕事で、報告から写すときにスキルが守る（`cp` で写す） |
| **記録の値が正しいか**（陽性対照が本当に反例を出したか・前提が全部か） | 文面の真偽は機械で決まらない |
| **`性質` の 1 文と性質の定義が、根拠の行と同じことを言うか・性質が弱すぎないか**（#1949） | 文面の意味は機械で決まらない。`skills/spec-review/references/stage-review-formal.md` の「性質の対応」で判定役（Red Team）が確かめる |
| **根拠のファイルが `removed.csv` で消されたか・根拠の行が版の重ね合わせで別の行に動いたか**（#1949） | 行の数と在ることだけを見る。版を重ねた中身は `merge-versions.py` が持ち、ここでは作業中の版から前の版へ最初に見つかったファイルを読む |
| **`環境の仮定` が全部書かれているか・種類が合っているか・実装が本当に守っているか**（#1951） | 文面の真偽は機械で決まらない。書くのは判定役で、実装が守るかは dev-loop の周が受入基準として確かめる（`spec-gap.md` の「環境の仮定」） |
| **`実装の対応` のファイル・関数が在るか、`対応を確かめたコミット` が在るか・本当に確かめたか** | 正本と実装のリポジトリが別のことがあり、このディレクトリからは決まらない（dev-loop の `formal-sync.py` が実装のリポジトリで読む） |
| **`検査の重さ` の値が本当か・走らせ直す機械で収まるか**（#1903） | 値は判定役の機械で測ったもので、文面の真偽は機械で決まらない。半分の余裕で受ける（`references/formal-tlc.md` の「走らせ直しの上限に収める」） |
| **既定でない `--timeout` で走らせ直す運用**（#1903） | 比べるのは既定の上限だけ。上限を変える運用は呼ぶ側が決める |
| **`残した回` が記録の表の行を指しているか** | 記録の表は版ごとに `docs/` の外にあり、このディレクトリからは決まらない |
| **`cleanup` が、判定役の作った場所のうち `TMPDIR` の外のものを消すこと**（`TMPDIR` の違う環境で走った判定役・macOS の素の `mktemp -d`——`TMPDIR` を読まずに利用者の一時ディレクトリに作る） | 消し過ぎより残すほうに倒し、名指しする。判定役には `formal-workdir.py new` で作らせる（`agents/formal-checker.md`。#2177） |
| **`cleanup --build` が、`build/formal-*` が判定役の作ったものか**（#1981） | 名前で決める。正本の `build/` に `formal-` で始まる自前の作業場所を置く運用は消える——`build/` は commit しない生成物の置き場所で、同梱のスクリプトはその名前を使わない |
| **`cleanup --build` が、掃く `build/formal-*` と大文字小文字だけ違う綴りで渡した子を受け持つこと**（#2012） | 実体のパスで比べ、綴りを揃えない。受け持たない子は今までどおり `消さなかった:` で 1——消し過ぎより残すほうに倒す（親は掃くので実体は消える） |
| **`cleanup` が、渡したディレクトリが判定役の作ったものか** | 一時ディレクトリの下の、ほかの道具の作業中のディレクトリを渡されたら消す。渡すのは報告の `モデルの場所` だけ（spec-review の「モデルを残す」） |
| **前の版のモデルが重ね合わせた全体に残ること** | 決まりのとおり（前の版のファイルは直さない）。次の回は `モデルのファイル` の一覧だけを使う |

対象リポジトリ（正本リポジトリ）で単体で動くよう、**標準ライブラリだけ**を使う（`target` は `git` が要る）。
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


versions = _load("merge_versions", "merge-versions.py")
frozen = _load("check_frozen", "check-frozen.py")

# ---- `references/tree.md` の「形式検査のモデル」の写し（`README.md` の記録の項目）
ITEMS = ("対象", "検査器", "構成の大きさ", "結果", "性質", "陽性対照", "置いた前提", "環境の仮定", "前回のモデル", "モデルのファイル", "陽性対照のファイル", "到達の確かめのファイル", "図の対応のファイル", "状態遷移図のファイル", "検査の重さ", "実装の対応", "対応を確かめたコミット", "残した回")
# 行が無くてもよい項目（#1044。前から残したモデルは持たない——`check-formal-rerun.py` は無ければ判定できなかったにする。
# 図の対応と状態遷移図（#1177）も前から残したモデルは持たない——`formal-statechart.py` は対応が無ければ描かない）
# 検査の重さ（#1903）も前から残したモデルは持たない——行が無ければ上限と比べない
# 到達の確かめのファイル（#1949）は到達の確かめを持たない対象には無い——`性質` は無いと違反（前から残したモデルの移行は `references/tree.md` の「性質と性質ごとの陽性対照」）
# 環境の仮定（#1951）も前から残したモデルは持たない——行が無ければ scaffold は Issue に写さない
OPTIONAL = ("環境の仮定", "陽性対照のファイル", "到達の確かめのファイル", "図の対応のファイル", "状態遷移図のファイル", "検査の重さ", "実装の対応", "対応を確かめたコミット")
# 実装との対応（#1178）——2 行はそろって在るか、そろって無い。実装の前は両方 `未実装`
SYNC = ("実装の対応", "対応を確かめたコミット")
UNIMPLEMENTED = "未実装"
# `実装の対応` の 1 項: `<行為>` → `<ファイル>::<関数>`。項は `、` で区切る
MAPPING_ENTRY = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`\s*→\s*`([^`:\s]+)::([^`\s]+)`")
COMMIT = re.compile(r"[0-9a-f]{7,40}")
# 一覧のファイルを持つ項目（ディレクトリに在ってよいのは `README.md` とこれらの一覧のファイルだけ）
LISTS = ("モデルのファイル", "陽性対照のファイル", "到達の確かめのファイル", "図の対応のファイル", "状態遷移図のファイル")
RESULTS = ("反例なし", "反例あり")
PREVIOUS = ("無かった", "直さず使った", "直して使った", "組み直した")
README = "README.md"
NAME = re.compile(r"[a-z0-9-]+")
FILE = re.compile(r"`([^`]+)`")
# 検査の重さ（#1903）——TLC の本体と陽性対照ごとに `` `<名前>.tla` <状態数> 状態・<秒> 秒 `` を `、` で区切って並べる
WEIGHT = "検査の重さ"
# 性質（#1949）——`` `<名前>` `<ファイル>:<行>` <1 文> `` を `、` で区切って並べる（区切りは `、` の直後がバッククォートの所だけ——1 文の中の `、` で割らない）
PROPERTY = "性質"
REACH = "到達の確かめのファイル"
PROPERTY_ENTRY = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`\s*`([^`\s]+):([1-9][0-9]*)`\s*([^`\s][^`]*)")
PROPERTY_SPLIT = re.compile(r"、\s*(?=`)")
# TLC の設定（.cfg）の語——性質を名指す節（INVARIANT・PROPERTY と複数形）は、次の語までの名前を集める
CFG_KEYWORDS = ("CONSTANT", "CONSTANTS", "INIT", "NEXT", "SPECIFICATION", "INVARIANT", "INVARIANTS", "PROPERTY", "PROPERTIES", "CONSTRAINT", "CONSTRAINTS",
                "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "SYMMETRY", "VIEW", "CHECK_DEADLOCK", "POSTCONDITION", "ALIAS")
# 環境の仮定（#1951）——形式検査が前提にした、実装が守るべき環境の仮定。`` `<種類>` <実装が守ること 1 文> `` を `、` で区切って並べる
# （区切りは `、` の直後が種類のバッククォートの所だけ——1 文の中の `、` で割らない）。仮定が無いなら `なし`。
# **`置いた前提`（仕様に無いことを形式化のために補った点）とは別の項目**——実装が守らなければ「反例なし」が崩れる前提だけをここに書く。
# `scripts/scaffold.py` は機能が指す対象のこの行を Issue の本文に写し、dev-loop の `spec-gap.md` は受入基準として扱う（読み方は `parse_assumptions`——scaffold も読み込む）
ENV = "環境の仮定"
ENV_KINDS = ("原子性", "並行の数", "失敗のしかた", "順序")
ENV_NONE = "なし"
ENV_ENTRY = re.compile(r"`(" + "|".join(ENV_KINDS) + r")`\s*([^`\s][^`]*)")
ENV_SPLIT = re.compile(r"、\s*(?=`(?:" + "|".join(ENV_KINDS) + r")`)")
WEIGHT_ENTRY = re.compile(r"`([^`]+)`\s*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)\s*状態・([0-9]+(?:\.[0-9]+)?)\s*秒")


class Unjudged(Exception):
    """判定していない（終了コード 2）。"""


def target(repo: Path) -> tuple[int, list[str]]:
    try:
        return _target(repo)
    except frozen.Unjudged as e:  # git を起動できない
        return 2, [str(e)]


def _target(repo: Path) -> tuple[int, list[str]]:
    top = frozen.git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0 or not top.stdout.strip():
        return 2, [f"{repo}: git の作業ツリーでない。リリースのタグを確かめられないので判定していない"]
    root = Path(top.stdout.strip())
    problems: list[str] = []
    try:
        name = versions.canon_dir(root)  # 正本のディレクトリの名前（#1620）
    except versions.CanonDirError as e:
        return 2, [f"{e}。判定していない"]
    docs = root / name
    found = versions.find_versions(docs, problems) if docs.is_dir() else []
    if problems:
        return 2, problems + ["版の決まりに反する（references/versions.md）。判定していない"]
    if not found:
        return 2, [f"{docs}: 版（v<n>）が 1 つも無い。判定していない"]
    number = found[-1][0]
    shallow = frozen.git(root, "rev-parse", "--is-shallow-repository")
    if shallow.returncode != 0 or shallow.stdout.strip() == "true":
        return 2, ["浅い clone である（か確かめられない）。リリースのタグが見えないので判定していない"]
    remotes = frozen.git(root, "remote")
    if remotes.returncode != 0:
        return 2, [f"リモートを読めない: {remotes.stderr.strip()}。判定していない"]
    listed = frozen.git(root, "tag", "--list")
    if listed.returncode != 0:
        return 2, [f"タグを読めない: {listed.stderr.strip()}。判定していない"]
    names = listed.stdout.split()
    for remote in remotes.stdout.split():
        asked = subprocess.run(["git", "-C", str(root), "ls-remote", "--tags", remote], capture_output=True, text=True,
                               env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        if asked.returncode != 0:
            return 2, [f"リモート {remote} のタグを読めない（git ls-remote --tags: {asked.stderr.strip()}）。"
                       "取っていないタグを「リリースしていない」と読まないため判定していない"]
        names += remote_tags(asked.stdout)
    released = {n for n, _ in frozen.releases(names)}
    where = f"{name}/v{number}/{versions.FORMAL_DIR}"
    if number in released:
        return 3, [f"作業中の版 v{number} はリリース済み（release-v{number}）。{where} には書かない",
                   f"次の版（{name}/v{number + 1}/）を作ってから呼び直す（references/versions.md）"]
    saved = where if number == 1 else f"build/merged/{versions.FORMAL_DIR}（merge-versions.py {name} build/merged が作る）"
    return 0, [f"版: v{number}", f"書く場所: {where}<対象>/", f"保存したモデルを探す場所: {saved}"]


def remote_tags(output: str) -> list[str]:
    """`git ls-remote --tags` の出力（`<sha>\\trefs/tags/<名前>`、注釈つきタグは `^{}` の行も）からタグの名前を取る。"""
    names = []
    for line in output.splitlines():
        ref = line.partition("\t")[2]
        if ref.startswith("refs/tags/"):
            names.append(ref[len("refs/tags/"):].removesuffix("^{}"))
    return names


def one_of(value: str, allowed: tuple[str, ...]) -> bool:
    """値そのものか、値の直後に `（…）` の要約を 1 つだけ続けた形か（`反例あり（2 重の取り消し）`）。

    要約は `（` で始まり、それと対応する `）` で終わる（中の入れ子は構わない）。閉じた後ろに続けた語・閉じていない形・空の要約は通さない。
    """
    for a in allowed:
        if value == a:
            return True
        summary = value[len(a):] if value.startswith(a) else ""
        if len(summary) > 2 and summary[0] == "（" and closes_at_end(summary):
            return True
    return False


def closes_at_end(summary: str) -> bool:
    """`（` で始まる文字列の最初の `（` と対応する `）` が、ちょうど末尾にあるか。"""
    depth = 0
    for i, ch in enumerate(summary):
        depth += {"（": 1, "）": -1}.get(ch, 0)
        if depth == 0:
            return i == len(summary) - 1
    return False


def read_records(readme: Path) -> tuple[dict[str, str], list[str]]:
    try:
        text = readme.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise Unjudged(f"{readme}: 無い")
    except (OSError, UnicodeDecodeError) as e:
        raise Unjudged(f"{readme}: 読めない（{e}）")
    return parse_records(text, readme)


def parse_records(text: str, readme: Path | str) -> tuple[dict[str, str], list[str]]:
    """`README.md` の本文から記録の項目を読む（`read_records` の本体。scaffold も本文のバイトからこれで読む——写さない。#1951）。"""
    records: dict[str, str] = {}
    problems: list[str] = []
    for line in text.splitlines():
        row = line.strip()
        if not (row.startswith("|") and row.endswith("|") and len(row) > 1):
            continue
        item, _, value = row[1:-1].partition("|")
        item, value = item.strip(), value.strip()
        if item not in ITEMS:
            continue
        if item in records:
            problems.append(f"{readme}: 項目「{item}」が 2 行ある")
            continue
        records[item] = value
    return records, problems


def check(directory: Path) -> tuple[int, list[str]]:
    if not directory.is_dir():
        return 2, [f"{directory}: ディレクトリでない。判定していない"]
    problems: list[str] = []
    resolved = directory.resolve()
    if f"{resolved.parent.parent.name}/{resolved.parent.name}/" != versions.FORMAL_DIR:
        problems.append(f"{directory}: 置き場所が spec/formal/<対象>/ でない")
    if not NAME.fullmatch(resolved.name):
        problems.append(f"{directory}: 対象の名前「{resolved.name}」が英小文字・数字・ハイフンだけでない")
    try:
        records, found = read_records(directory / README)
    except Unjudged as e:
        return 2, [f"{e}。判定していない"]
    problems += found
    for item in ITEMS:
        if item not in records:
            if item not in OPTIONAL:
                problems.append(f"{README}: 項目「{item}」の行が無い")
        elif not records[item]:
            problems.append(f"{README}: 項目「{item}」の記録が空")
    result = records.get("結果", "")
    if result and not one_of(result, RESULTS):
        problems.append(f"{README}: 結果が {'／'.join(RESULTS)} のどちらでもない（続けてよいのは「（」で始まる要約だけ。判定できなかった対象は残さない）: {result!r}")
    previous = records.get("前回のモデル", "")
    if previous and not one_of(previous, PREVIOUS):
        problems.append(f"{README}: 前回のモデルが {'／'.join(PREVIOUS)} のどれでもない（続けてよいのは「（」で始まる要約だけ）: {previous!r}")
    listed: list[str] = []
    counts = []
    for item in LISTS:
        names = FILE.findall(records.get(item, ""))
        if records.get(item) and not names:
            problems.append(f"{README}: {item}にバッククォートで囲んだ名前が 1 つも無い")
        for name in names:
            path = directory / name
            if "/" in name or name in (README, ".", ".."):
                problems.append(f"{README}: {item}「{name}」はこのディレクトリのファイルの名前でない")
            elif path.is_symlink() or not path.is_file():
                problems.append(f"{README}: {item}「{name}」がこのディレクトリの通常のファイルとして無い")
        listed += names
        counts.append(f"{item} {len(names)} 件")
    for entry in sorted(p.name for p in directory.iterdir()):
        if entry != README and entry not in listed:
            problems.append(f"{directory}/{entry}: モデルのファイルの一覧に無い（陽性対照・図の対応・状態遷移図のファイルの一覧にも無い。検査器の作業ファイル・出力・前の残りは残さない）")
    reach = set(FILE.findall(records.get(REACH, "")))
    for item in ("モデルのファイル", "陽性対照のファイル"):
        for name in sorted(reach & set(FILE.findall(records.get(item, "")))):
            problems.append(f"{README}: 「{name}」が{REACH}と{item}の両方にある（到達の確かめは陽性対照・本体に数えない——#1949）")
    problems += check_sync(directory, records)
    problems += check_weight(records)
    problems += check_properties(directory, records)
    problems += check_assumptions(records)
    if problems:
        return 1, problems
    return 0, [f"{directory}: 形どおり（{'・'.join(counts)}）"]


def check_weight(records: dict[str, str]) -> list[str]:
    """`検査の重さ`（#1903）の行があれば、形・網羅と、走らせ直しの既定の上限の半分を超える回を見る。行が無い・空なら何も言わない（空は `check` が言う）。

    見る相手（TLC の本体と陽性対照）の決め方は `check-formal-rerun.py` の `tlc_bodies`、上限は同じスクリプトの `TIMEOUT`——読み込む（写さない）。
    `check-formal-rerun.py` は読み込むときにこのスクリプトを読み込むので、ここで遅れて読み込む。
    """
    value = records.get(WEIGHT, "")
    if not value:
        return []
    rerun = _load("check_formal_rerun", "check-formal-rerun.py")
    bodies, controls = rerun.tlc_bodies(records)
    expected = {f"{n}.tla" for n in bodies + controls + rerun.tlc_reaches(records)}
    limit = rerun.TIMEOUT / 2
    problems: list[str] = []
    seen: set[str] = set()
    for part in value.split("、"):
        match = WEIGHT_ENTRY.fullmatch(part.strip())
        if not match:
            problems.append(f"{README}: {WEIGHT}の項が `<名前>.tla` <状態数> 状態・<秒> 秒 の形でない: {part.strip()!r}")
            continue
        name, seconds = match.group(1), float(match.group(3))
        if name in seen:
            problems.append(f"{README}: {WEIGHT}に「{name}」が 2 回ある")
            continue
        seen.add(name)
        if name not in expected:
            problems.append(f"{README}: {WEIGHT}の「{name}」は TLC の本体・陽性対照・到達の確かめでない（モデルのファイル・陽性対照のファイル・到達の確かめのファイルの一覧の、同じ名前の .cfg もある .tla でない）")
        elif seconds > limit:
            problems.append(f"{README}: {WEIGHT}の「{name}」が {match.group(3)} 秒で、走らせ直しの既定の上限（check-formal-rerun.py の --timeout の既定 {rerun.TIMEOUT} 秒）の半分 {limit:g} 秒を超える"
                            "——残す前に縮める（references/formal-tlc.md の「走らせ直しの上限に収める」）")
    for name in sorted(expected - seen):
        problems.append(f"{README}: {WEIGHT}に TLC の「{name}」が無い（本体・陽性対照・到達の確かめは全部書く）")
    return problems


def checked_properties(cfg: str) -> tuple[list[str], list[str]]:
    """TLC の設定（.cfg）が検査する性質の名前——(不変条件（`INVARIANT`・`INVARIANTS`）, 時相の性質（`PROPERTY`・`PROPERTIES`）)。

    注釈を除き（`strip_comments`）、性質の語から次の設定の語までの名前を集める（#1949）。同じ名前は 1 度だけ。
    `check-formal-rerun.py` も性質ごとの陽性対照を見るのにこれで読む（写さない）。"""
    invariants: list[str] = []
    temporal: list[str] = []
    into: list[str] | None = None
    for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", strip_comments(cfg)):
        if word in CFG_KEYWORDS:
            into = invariants if word.startswith("INVARIANT") else temporal if word.startswith("PROPERT") else None
        elif into is not None and word not in into:
            into.append(word)
    return invariants, temporal


def evidence(directory: Path, path: str, line: int) -> str | None:
    """性質の根拠 `<ファイル>:<行>` が仕様の本文の行を指すか（指さなければ理由）。

    パスは版のディレクトリ（`docs/v<n>/`）からの相対パスで、作業中の版から前の版へ順に探し、最初に見つかったファイルの行の数と比べる
    （v2 以降は差分だけを持つので、仕様の本文が前の版にしか無いことがある）。`<対象>` が版のディレクトリの下に無ければ、
    `spec/formal/<対象>/` の 3 つ上（`spec/` の親）から探す。モデルの置き場所（`spec/formal/`）の中は指せない——性質の根拠はモデルの外の仕様の行である。"""
    if not normal_path(path):
        return "が正規の相対パスでない（`./`・`..`・絶対パスは書かない）"
    if path.startswith(versions.FORMAL_DIR):
        return f"がモデルの置き場所（{versions.FORMAL_DIR}）の中——仕様の本文の行を指す"
    root = directory.resolve().parent.parent.parent
    number = re.fullmatch(r"v([1-9][0-9]*)", root.name)
    candidates = [root.parent / f"v{k}" / path for k in range(int(number.group(1)), 0, -1)] if number else [root / path]
    for candidate in candidates:
        if candidate.is_file():
            try:
                count = len(candidate.read_text(encoding="utf-8").splitlines())
            except (OSError, UnicodeDecodeError) as e:
                return f"を読めない（{e}）"
            return None if line <= count else f"の行が無い（{candidate.name} は {count} 行）"
    return "のファイルが無い（作業中の版と前の版のどれにも）"


def check_properties(directory: Path, records: dict[str, str]) -> list[str]:
    """`性質`（#1949）の形・根拠と、TLC の対象なら本体の設定が検査する性質との突き合わせ。行が無い・空なら何も言わない（`check` が言う）。

    TLC の本体の決め方は `check-formal-rerun.py` の `tlc_bodies`（読み込む——写さない）。本体の設定（.cfg）の `INVARIANT`・`PROPERTY` の名前と、
    記録の性質の名前は同じ集まりでなければならない——設定が検査するのに記録に無い性質（欠け）も、記録にあって設定が検査しない性質も違反。
    TLC でない対象（Alloy・総当たり・Z3）は形と根拠だけを見る。"""
    value = records.get(PROPERTY, "")
    if not value:
        return []
    problems: list[str] = []
    names: list[str] = []
    for part in PROPERTY_SPLIT.split(value):
        match = PROPERTY_ENTRY.fullmatch(part.strip())
        if not match:
            problems.append(f"{README}: {PROPERTY}の項が `<名前>` `<ファイル>:<行>` <1 文> の形でない（1 文にバッククォートを書かない）: {part.strip()!r}")
            continue
        name, path, line, _ = match.groups()
        if name in names:
            problems.append(f"{README}: {PROPERTY}に「{name}」が 2 回ある")
            continue
        names.append(name)
        reason = evidence(directory, path, int(line))
        if reason:
            problems.append(f"{README}: {PROPERTY}「{name}」の根拠 {path}:{line} {reason}")
    rerun = _load("check_formal_rerun", "check-formal-rerun.py")
    bodies, _ = rerun.tlc_bodies(records)
    checked: list[str] = []
    for body in bodies:
        try:
            invariants, temporal = checked_properties((directory / f"{body}.cfg").read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue  # 無い・読めないファイルは一覧の検査が出す
        checked += [n for n in invariants + temporal if n not in checked]
    for name in checked:
        if name not in names:
            problems.append(f"{README}: 本体の設定（.cfg）が検査する性質「{name}」が{PROPERTY}の行に無い（検査した性質は全部書く）")
    if bodies:
        for name in names:
            if name not in checked:
                problems.append(f"{README}: {PROPERTY}「{name}」を本体の設定（.cfg）が検査していない（INVARIANT・PROPERTY に無い）")
    return problems


def parse_assumptions(value: str) -> list[tuple[str, str]] | None:
    """`環境の仮定`（#1951）の値を (種類, 実装が守ること) の並びにする。`なし` は空の並び。形が違えば None。

    形: `` `<種類>` <1 文> `` を `、`（直後が種類のバッククォートのものだけ）で区切って並べる。種類は `ENV_KINDS` の 4 つ。同じ項（種類と文）を 2 回書けば None。
    scaffold（機能が指す対象の仮定を Issue の本文に写す）もこの関数で読む（写さない）。"""
    value = value.strip()
    if value == ENV_NONE:
        return []
    entries: list[tuple[str, str]] = []
    for part in ENV_SPLIT.split(value):
        match = ENV_ENTRY.fullmatch(part.strip())
        if not match:
            return None
        entry = (match.group(1), match.group(2).strip())
        if entry in entries:
            return None
        entries.append(entry)
    return entries or None


def check_assumptions(records: dict[str, str]) -> list[str]:
    """`環境の仮定`（#1951）の形。行が無い・空なら何も言わない（無いのは前から残したモデル、空は `check` が言う）。"""
    value = records.get(ENV, "")
    if value and parse_assumptions(value) is None:
        return [f"{README}: {ENV}が `なし` か、`<種類>` <1 文> を `、` で区切った並びでない（種類は {'・'.join(ENV_KINDS)}。1 文にバッククォートを書かない。同じ項を 2 回書かない）: {value!r}"]
    return []


def parse_mapping(value: str) -> list[tuple[str, str, str]] | None:
    """`実装の対応` の値を (行為, ファイル, 関数) の並びにする。`未実装` は空の並び。形が違えば None。

    形: `` `<行為>` → `<ファイル>::<関数>` `` を `、` で区切って並べる（ファイルは製品のリポジトリの根からのパス）。
    dev-loop の `formal-sync.py` もこの関数で読む（写さない）。
    """
    value = value.strip()
    if value == UNIMPLEMENTED:
        return []
    entries = []
    for part in value.split("、"):
        m = MAPPING_ENTRY.fullmatch(part.strip())
        if not m or not normal_path(m.group(2)):
            return None
        entries.append((m.group(1), m.group(2), m.group(3)))
    return entries or None


def normal_path(path: str) -> bool:
    """リポジトリの根からの正規の相対パスか（`./`・`..`・`//`・絶対パス・末尾の `/` は通さない——`git diff --name-only` の名前と文字列で突き合わせるため。#1178 の 1 パス目）。"""
    return not path.startswith("/") and "\\" not in path and posixpath.normpath(path) == path and not path.startswith("..")


def strip_comments(text: str) -> str:
    """TLA+ の注釈（入れ子の `(* … *)` と行の `\\*` から行末まで）を除く。文字列 `"…"` の中は除かない。改行は残す（行の区切りを変えない）。

    `.cfg` も同じ注釈の書き方なので、これで読む。dev-loop の `formal-sync.py` もこの関数で読む（写さない）。
    注釈の中の定義・名前を、TLC と同じく無いものとして読むため（#1178 の 1・2 パス目の指摘）。
    """
    out: list[str] = []
    i, depth, quoted = 0, 0, False
    while i < len(text):
        ch, two = text[i], text[i:i + 2]
        if depth:
            if two == "(*":
                depth, i = depth + 1, i + 2
            elif two == "*)":
                depth, i = depth - 1, i + 2
            else:
                if ch == "\n":
                    out.append(ch)
                i += 1
        elif quoted:
            out.append(ch)
            if ch == "\\" and i + 1 < len(text):
                out.append(text[i + 1])
                i += 2
                continue
            quoted = ch != '"'
            i += 1
        elif two == "(*":
            depth, i = 1, i + 2
        elif two == "\\*":
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
        else:
            quoted = ch == '"'
            out.append(ch)
            i += 1
    return "".join(out)


def spec_references(body: str) -> set[str]:
    """`SPECIFICATION` の定義の本文が、公平性（`WF_…(…)`・`SF_…(…)` の括弧の中）の外で直に使う名前（`Init`・`Next` など）。

    `Spec == Init /\\ [][Next]_x /\\ WF_x(Inc)` なら `Init`・`Next`（と `x`）。これらは状態の始まりと次の状態の関係そのもので、
    行為として書き直すと検査を弱められる（#1178 の 2 パス目の反証）。公平性に挙げた行為は書き直してよい。dev-loop の `formal-sync.py` もこの関数で読む（写さない）。
    """
    out: list[str] = []
    i = 0
    while i < len(body):
        m = re.compile(r"[WS]F_[^(\s]*\s*\(").match(body, i)
        if m and (i == 0 or not (body[i - 1].isalnum() or body[i - 1] == "_")):
            depth, j = 1, m.end()
            while j < len(body) and depth:
                depth += {"(": 1, ")": -1}.get(body[j], 0)
                j += 1
            i = j
            continue
        out.append(body[i])
        i += 1
    return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", "".join(out)))


def definition_body(text: str, name: str) -> str | None:
    """注釈を除いた TLA+ の本文で、行頭の `<name> ==` の定義の本文（次に行頭から始まる行の前まで）。無ければ None。"""
    m = re.search(rf"^{re.escape(name)}\s*==(.*?)(?=^\S|\Z)", strip_comments(text), re.MULTILINE | re.DOTALL)
    return None if m is None else m.group(1)


def defines(text: str, action: str) -> bool:
    """TLA+ の本文が、注釈の外の行頭から `<行為> ==`（引数つき `<行為>(…) ==` も）で定義しているか。"""
    return re.search(rf"^(?:LOCAL\s+)?{re.escape(action)}\s*(\([^)]*\))?\s*==", strip_comments(text), re.MULTILINE) is not None


def check_sync(directory: Path, records: dict[str, str]) -> list[str]:
    """`実装の対応`・`対応を確かめたコミット`（#1178）の形。2 行とも無ければ何も言わない（前からのモデル）。"""
    present = [item for item in SYNC if item in records]
    if not present:
        return []
    if len(present) == 1:
        missing = next(item for item in SYNC if item not in records)
        return [f"{README}: 「{present[0]}」があるのに「{missing}」の行が無い（実装との対応の 2 行はそろえて書く）"]
    mapping_value, commit_value = records[SYNC[0]], records[SYNC[1]]
    if not mapping_value or not commit_value:
        return []  # 空は上の「記録が空」で出している
    problems: list[str] = []
    mapping = parse_mapping(mapping_value)
    if mapping is None:
        problems.append(f"{README}: 実装の対応が「{UNIMPLEMENTED}」でも "
                        f"`<行為>` → `<ファイル>::<関数>` を「、」で区切った形でもない: {mapping_value!r}")
    if (mapping_value == UNIMPLEMENTED) != (commit_value == UNIMPLEMENTED):
        problems.append(f"{README}: 実装の対応と対応を確かめたコミットの片方だけが「{UNIMPLEMENTED}」（実装の前は両方、対応を書いたら確かめたコミットも書く）")
    elif commit_value != UNIMPLEMENTED and not COMMIT.fullmatch(commit_value):
        problems.append(f"{README}: 対応を確かめたコミットが「{UNIMPLEMENTED}」でも 7〜40 桁の小文字の 16 進でもない: {commit_value!r}")
    if mapping:
        controls = FILE.findall(records.get("陽性対照のファイル", ""))
        bodies = [n for n in FILE.findall(records.get("モデルのファイル", "")) if n.endswith(".tla") and n not in controls]
        texts = []
        named = ""
        for name in FILE.findall(records.get("モデルのファイル", "")):
            if name.endswith(".cfg") and name not in controls:
                try:
                    named += strip_comments((directory / name).read_text(encoding="utf-8")) + "\n"
                except (OSError, UnicodeDecodeError):
                    pass
        for name in bodies:
            try:
                texts.append((directory / name).read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                pass  # 無い・読めないファイルは一覧の検査が出す
        # SPECIFICATION 形の設定では、Spec が直に使う定義（Init・Next）も行為でない（#1178 の 2 パス目の反証）
        spec_direct: set[str] = set()
        for spec_name in re.findall(r"\bSPECIFICATION\s+([A-Za-z_][A-Za-z0-9_]*)", named):
            for t in texts:
                body = definition_body(t, spec_name)
                if body is not None:
                    spec_direct |= spec_references(body)
        seen: set[str] = set()
        for action, _, _ in mapping:
            if action in seen:
                problems.append(f"{README}: 実装の対応に行為「{action}」が 2 回ある")
            seen.add(action)
            if texts and not any(defines(t, action) for t in texts):
                problems.append(f"{README}: 実装の対応の行為「{action}」を、モデルのファイルの本体（.tla）が定義していない")
            if re.search(rf"\b{re.escape(action)}\b", named):
                problems.append(f"{README}: 実装の対応の「{action}」は本体の設定（.cfg）が名指す定義（INIT・NEXT・性質など）——行為でない")
            elif action in spec_direct:
                problems.append(f"{README}: 実装の対応の「{action}」は設定が名指す SPECIFICATION が直に使う定義（Init・Next など。公平性の外）——行為でない")
    return problems


def _contains(outer: Path, inner: Path) -> bool:
    """`outer` が `inner` と同じか、その祖先（どちらも実体のパス）。"""
    return outer == inner or outer in inner.parents


def _absent(path: Path) -> bool:
    """パスが無い（`lstat` が `FileNotFoundError`、または途中が通常のファイル——`NotADirectoryError`——で実在しえない）。
    辿れない（権限など）は無いと言わず `OSError` を投げる（#1601 の 2 パス目・狭いパス）。"""
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    return False


def refusal(path: Path, temp: Path, repo_real: Path, home_real: Path) -> str | None:
    """在る絶対パスを消してはならない理由（消してよければ None）。"""
    if path.is_symlink():
        return "symlink である"
    if not path.is_dir():
        return "ディレクトリでない"
    real = Path(os.path.realpath(path))
    if temp not in real.parents:
        return f"一時ディレクトリ（{temp}）の下でない" if real != temp else "一時ディレクトリそのものである"
    if _contains(real, repo_real) or _contains(repo_real, real):
        return f"リポジトリ（{repo_real}）を含むか、その中にある"
    if _contains(real, home_real) or _contains(home_real, real):
        return f"HOME（{home_real}）を含むか、その中にある"
    return None


BUILD_DIR = "build"
BUILD_PREFIX = "formal-"


def build_target(path: Path, build_real: Path | None) -> bool:
    """パスが正本の根の `build/` の直下の `formal-` で始まる名前か（親は実体で比べる。#1981）。"""
    return (build_real is not None and path.name.startswith(BUILD_PREFIX)
            and Path(os.path.realpath(path.parent)) == build_real)


def sweepable(child: Path) -> bool:
    """掃く候補か——名前が `formal-` で始まり、ディレクトリか symlink（種類を見られなければ候補にして、下の判定に名指しさせる）。"""
    if not child.name.startswith(BUILD_PREFIX):
        return False
    try:
        mode = os.lstat(child).st_mode
    except OSError:  # 辿れない——「無かった」と言わない（#1981 の関門）
        return True
    return stat.S_ISDIR(mode) or stat.S_ISLNK(mode)


def swept_owner(path: Path, swept: set[str]) -> str | None:
    """`--build` の掃きが受け持つ `build/formal-*` のうち、パスをその中に含むもの（無ければ None。#2012）。
    実体で比べる——パスの実体が候補の実体の中にあり、候補そのものではないこと。候補が symlink なら受け持たない
    （掃きが symlink を消さないので、親ごと消えたとは言えない）。渡したパスそのものが symlink でも受け持たない——
    親を掃いても symlink は残るので、今までどおり引数の検査に任せる。パスそのものは消さず、掃いた後に無いかだけを見る。"""
    if path.is_symlink():
        return None
    inner = Path(os.path.realpath(path))
    for owner in sorted(swept):
        top = Path(owner)
        if not top.is_symlink() and Path(os.path.realpath(top)) in inner.parents:
            return owner
    return None


def build_refusal(path: Path, root: str) -> str | None:
    """`build/formal-*` を消してはならない理由（消してよければ None。#1981）。"""
    if path.is_symlink():
        return "symlink である"
    if not path.is_dir():
        return "ディレクトリでない"
    try:
        rel = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
        # 大文字小文字だけ違う綴りで渡されても、実物の追跡を見落とさない（#1981 の関門）
        tracked = frozen.git(Path(root), "ls-files", "--", f":(icase){rel}")
    except frozen.Unjudged:
        return "git で追跡を確かめられない"
    if tracked.returncode != 0:
        return "git で追跡を確かめられない"
    if tracked.stdout.strip():
        return "追跡されたファイルを含む"
    return None


def cleanup(directories: list[str], repo: Path, sweep: bool = False) -> tuple[int, list[str]]:
    """Formal Checker が報告したモデルのディレクトリを、消してよい形のものだけ消す（#1601）。
    `sweep` なら根の `build/` の直下の `formal-` で始まるものも消す（#1981）。"""
    temp = Path(os.path.realpath(tempfile.gettempdir()))
    try:
        top = frozen.git(repo, "rev-parse", "--show-toplevel")
        root = top.stdout.strip() if top.returncode == 0 and top.stdout.strip() else str(repo)
    except frozen.Unjudged:  # git を起動できない——渡された場所そのものを守る
        root = str(repo)
    repo_real = Path(os.path.realpath(root))
    home_real = Path(os.path.realpath(Path.home()))
    build = Path(os.path.abspath(root)) / BUILD_DIR
    build_real = None
    if not build.is_symlink() and build.is_dir():
        build_real = Path(os.path.realpath(build))
    code, lines = 0, []
    swept: set[str] = set()
    if sweep:
        if build.is_symlink():
            code = 1
            lines.append(f"消さなかった: {build}（symlink である——掃かない）")
        elif build_real is None:
            lines.append(f"無かった: {build}/{BUILD_PREFIX}*")
        else:
            try:
                found = sorted(str(child) for child in build.iterdir() if sweepable(child))
            except OSError as e:
                # 掃けなくても、渡したパスは消す（#1981 の関門）
                code = 1
                found = []
                lines.append(f"消せなかった: {build}（中を読めない——{e.__class__.__name__}）")
            else:
                if not found:
                    lines.append(f"無かった: {build}/{BUILD_PREFIX}*")
            swept = set(found)
            directories = [*directories, *(f for f in found if f not in directories)]
    deferred: list[tuple[str, str]] = []
    for raw in directories:
        path = Path(raw)
        reason = None
        if not path.is_absolute():
            reason = "絶対パスでない"
        else:
            try:
                absent = _absent(path)
            except OSError as e:  # 在るかを決められない（親を辿れない）——無かったと言わない
                code = 1
                lines.append(f"消せなかった: {raw}（辿れない: {e.strerror or e}）")
                continue
            if absent:
                lines.append(f"無かった: {raw}")
                continue
            owner = swept_owner(path, swept)
            if owner is not None:  # 掃きが親ごと消す——引数の検査から外す（#2012）
                deferred.append((raw, owner))
                continue
            if build_target(path, build_real):
                reason = build_refusal(path, root)
            else:
                reason = refusal(path, temp, repo_real, home_real)
        if reason:
            code = 1
            lines.append(f"消さなかった: {raw}（{reason}）")
            continue
        try:
            shutil.rmtree(path)
        except OSError as e:
            code = 1
            lines.append(f"消せなかった: {raw}（{e.strerror or e}）")
            continue
        try:
            gone = _absent(path)
        except OSError:
            gone = False
        if not gone:
            code = 1
            lines.append(f"消せなかった: {raw}（消した後も残っている）")
        else:
            lines.append(f"消した: {raw}")
    for raw, owner in deferred:
        try:
            gone = _absent(Path(raw))
        except OSError:
            gone = False
        if gone:
            lines.append(f"消した: {raw}（掃きで {owner} ごと）")
        else:
            code = 1
            lines.append(f"消せなかった: {raw}（掃きの {owner} が消えていない）")
    return code, lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    sub = parser.add_subparsers(dest="command")
    t = sub.add_parser("target")
    t.add_argument("--repo", default=".", type=Path)
    c = sub.add_parser("check")
    c.add_argument("directory", type=Path)
    d = sub.add_parser("cleanup")
    d.add_argument("--repo", default=".", type=Path)
    d.add_argument("--build", action="store_true")
    d.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)
    if args.command == "target":
        code, lines = target(args.repo)
    elif args.command == "check":
        code, lines = check(args.directory)
    elif args.command == "cleanup":
        if not args.paths and not args.build:
            d.error("the following arguments are required: paths（か --build）")
        code, lines = cleanup(args.paths, args.repo, args.build)
    else:
        parser.print_usage(sys.stderr)
        return 2
    for line in lines:
        print(line, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # 想定外の例外も「判定していない」（2）。トレースバックの 1（違反）に化けさせない（#286）
        print(f"{Path(__file__).name}: 想定外の例外で止まった（{type(e).__name__}: {e}）。判定していない", file=sys.stderr)
        sys.exit(2)
