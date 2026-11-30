# spec-loop との境目

design-system は spec-loop の決まりに従い、**spec-loop は design-system に依存しない**（#1613）。screen-spec・platform-spec と同じ形である
（screen-spec の `references/spec-loop.md`、platform-spec の `references/spec-loop.md`）。

デザインシステムを含めるガイドのリポジトリは、**spec-loop の正本リポジトリでもある**——Q&A の起票と番号・回答の反映・承認・版は spec-loop に任せ、
design-system は表の形と検査・生成・引き渡しを持つ（`references/tree.md`・`references/outputs.md`・`references/review.md`・`references/handoff.md`）。

## 写さずに読み込むもの

決まりを写さず、spec-loop のスクリプトを読み込んで使う。原本は spec-loop の `references/` で、ここには名前だけを置く。

| 使うもの | spec-loop の原本 | 読み込むスクリプト |
| --- | --- | --- |
| Q&A 表の列と番号の形・状態 | spec-loop の `references/qa-csv.md` | spec-loop の `scripts/check-qa-csv.py` |
| 未決定の印 | spec-loop の `references/spec-exit.md` の「未決定の印」 | spec-loop の `scripts/check-spec-exit.py` の `find_markers` |
| 版の置き方・重ね方・削除・凍結 | spec-loop の `references/versions.md` | spec-loop の `scripts/merge-versions.py`・spec-loop の `scripts/check-frozen.py` |
| 版の差分 | spec-loop の `references/versions.md` の「版の差分」 | spec-loop の `scripts/diff-versions.py` |
| サインオフのタグと照合 | spec-loop の `references/signoff-tags.md` | spec-loop の `scripts/check-signoff.py`（利用者が CLI で呼ぶ） |
| 外部のリポジトリの読み出し（使う側が索引を読む形） | spec-loop の `references/external-profile.md` | spec-loop の `scripts/external-profile.py` |
| レビュー会の資料 | spec-loop の `references/tree.md` の「レビュー会の記録」 | spec-loop の `scripts/qa-to-pptx.py`（`--links`・`--groups`） |

## spec-loop のどの段を使うか

| spec-loop の段 | ガイドのリポジトリで | 理由 |
| --- | --- | --- |
| req-loop（Q&A 表・レビュー会・回答の反映） | **使う** | design-system の検査が出す起票の候補に番号を振り、レビュー会で回答をもらう（`references/review.md` の「1 周」） |
| 2 つのサインオフ・照合 | **使う** | 承認の運用（記事の「誰が変更を承認するか」。記事は `README.md` の「出所」）。比べる範囲に表が入る（`requirements/` の中——`references/tree.md`）。予算側のタグ（`budget-<k>`）が何に合意するか（feasibility を使わない正本で）は下の「予算側のタグ」 |
| リリースのタグと凍結 | **使う** | 使う側が名指すのは `release-v<n>`（`references/outputs.md` の「使う側が読む時点」） |
| spec-review | **使わない**（design-system が自分のレビュー（`skills/review/`）を持つ。利用者が #1613 の D4 で選んだ「spec-review も通す」を、この形で代えた——利用者に確かめた。`references/review.md` の「判定役」） | 抜ける条件（`spec/` のチェックリスト・テストケース・形式検査）と中間表現が、デザインシステムの表に合わない。部品の状態とアクセシビリティは design-system の判定役が突く（`references/review.md` の「判定役」） |
| feasibility・proposal | 使わない（使ってもよい） | デザインシステムの成果物は提案書ではなくドキュメントのサイト（`references/outputs.md`）。ただし照合（`check-signoff.py`）は要求確定と予算の 2 つのタグを求める——予算側のタグが何に合意するかは下の「予算側のタグ」 |
| scaffold | **使わない** | 引き渡しの相手は UI プロファイルのリポジトリで、design-system が自分で作る（`references/handoff.md`） |
| autopilot | 使わない | 回すのは spec-review と feasibility で、上のとおり使わない |

## Q&A の番号を振らない

design-system の検査と判定役は**起票の候補**を出すだけで、Q&A の番号を振らず、Q&A 表を書かない——番号は spec-loop の req-loop が振る
（screen-spec の `references/spec-loop.md` の「Q&A の番号を振らない」と同じ理由）。

## 対応する spec-loop の版

| 下限（この版を含む） | 上限（この版を含まない） |
| --- | --- |
| `0.143.0` | `1.0.0` |

- 下限は、関門（下の「spec-loop に要る口」の 3）と正本のディレクトリの名前を変える口（5）が入った spec-loop の版である（#1620）——その前の spec-loop では、
  デザインシステムの正本を `docs/` の外に置けず、関門も無い。表を行の単位で重ねる登録（1）・「見た目」の線（2）・レビュー会の資料の口（4）は 0.142.0 で入った（#1617）——その前の spec-loop では、表はファイルの単位で重なる。
- 上限は spec-loop が安定版を宣言するまで（screen-spec と同じ）。
- スクリプト（`scripts/check-design-system.py`・`scripts/write-design.py`）は、検査と書き込みの前に spec-loop の `.claude-plugin/plugin.json` の `version` を比べ、範囲の外なら止める（4）。

## spec-loop の見つけ方

screen-spec の `references/spec-loop.md` の「spec-loop の見つけ方」と同じ順の写しにする（design-system は screen-spec に依存しない）。環境変数の名前だけが違う。

1. 引数 `--spec-loop <spec-loop のプラグインの根>`
2. 環境変数 `DESIGN_SYSTEM_SPEC_LOOP`
3. リポジトリの形——design-system のプラグインの根の隣の `spec-loop`
4. プラグインのキャッシュの形——`installed_plugins.json` の `spec-loop@<同じマーケットプレイス>` の `installPath`

名指したものが spec-loop でなければ下へ進まずに止める——screen-spec と同じ。

## spec-loop に要る口

screen-spec を足したときも、spec-loop に中身を知らない口を足した（spec-loop の `references/tree.md` の「画面の表」・spec-loop の `scripts/screen-gate.py`（#1097）・`init-mkdocs.py --hook`（#1098））。
design-system でも次の口が要る。**どれも spec-loop の側の Issue で入れる**——この原本は形の案を置くだけで、決めるのはその Issue である。
**1・2・4 は #1617 で入った**——形の原本は spec-loop の `references/versions.md` の「行の単位で重ねる表」（5 つの表・種類・連鎖）、spec-loop の `references/spec-scope.md` の「見た目」（表に列のある決定は見た目でない）、
spec-loop の `scripts/qa-to-pptx.py` の `--no-appearance-note`・`--link-label` である。部品を消したら、その部品を指す部品の仕様の行も消したものとして扱う（画面と項目の前例と同じ。`使う部品`・`対象` のような複数の値のセルは連鎖させない）。
**3・5 は #1620 で入った**——関門は spec-loop の `scripts/design-gate.py`（検査は `check-design-system.py <正本のディレクトリ> [--upto <n>] --spec-loop <spec-loop の根>` を子のプロセスで呼び、0・1/3・2・4 を読み替える。見つけ方は引数 `--design-system`・環境変数 `SPEC_LOOP_DESIGN_SYSTEM`・隣・キャッシュの記録の順。req-loop とサインオフの前の確かめが呼ぶ）、
正本のディレクトリの名前は正本の `CLAUDE.md` の `正本のディレクトリ: <名前>` の行（既定 `docs`。形の原本は spec-loop の `references/versions.md` の「正本のディレクトリ」。dev-loop の `check-spec-writeback.py`・`formal-sync.py` も読む）。
ガイドのリポジトリは `正本のディレクトリ: design-system` と書いて、正本の版を `design-system/v<n>/` に置く。
下の表の 1〜5 の「案」の欄は、入れる前に書いた案のまま残す。

| # | 口 | 要る理由 | 案 |
| --- | --- | --- | --- |
| 1 | **行の単位で重ねる表の登録** | 利用者と決めた（#1613 の D2）——v2 以降に変えた行だけを置き、版の差分に「どのトークン・部品が変わったか」を出す。サイトの変更の印と引き渡しの Issue がこれに乗る | `versions.md` の「行の単位で重ねる表」と `merge-versions.py` の `KINDS`・`ROW_TABLES` に、`references/tree.md` の 5 つの表を種類（`トークン`・`部品`・`部品の仕様`・`パターン`・`規則`）つきで足す。今ある種類と重ねない。`ROW_TABLES` を読むスクリプト（`diff-versions.py`・`check-signoff.py`・`build-proposal.py`・`screen-gate.py` と、screen-spec の `build-mock.py`）も見直す（`versions.md` が求める）。**一覧の表や種類を画面の表の意味で読む箇所がある**ので、そのまま足すとデザインシステムの表を画面の表として扱う——画面の表の意味で読む箇所を種類で絞る。数えた箇所: `screen-gate.py`（`TABLES = tuple(versions.ROW_TABLES)`）・screen-spec の `build-mock.py`・`merge-versions.py` の連鎖（消した `画面` の ID だけを集め、全部の表の参照の列に当てる）・`diff-versions.py` の削除の理由（`画面` に固定）・`build-proposal.py`（`ROW_KINDS` を画面の種類として節にする）・`check-signoff.py`（`ROW_KINDS` の削除の行をまとめて扱う）。**連鎖は画面に固定**なので、部品を消したらその部品の仕様の行も消したものとして扱う（画面と項目の前例）には連鎖を種類ごとにする変更が要る——扱うかを決める（`references/tree.md` の「決めていないこと」）。表のパスは `requirements/design/data/`（`references/tree.md` の「ガイドのリポジトリ」。プラグインの名前を持たない） |
| 2 | **「見た目」の線** | spec-loop の `references/spec-scope.md` の「見た目」は、色・余白・フォントの指摘を共有の Q&A 表に起票しない。デザインシステムの表のセル（トークンの値・部品の状態）の質問がこれに当たって見送られる | 「表に列のある決定は見た目でない」と読める線にする——画面の表の項目が見た目でないのと同じ理屈（`spec-scope.md` の「見た目」は「画面の表にも仕様にも列や性質の無い描き方」と定義している）。表はパス（`requirements/design/data/`）で指し、プラグインの名前を spec-loop に持ち込まない（下の「依存の向き」） |
| 3 | **関門** | req-loop とサインオフの前の確かめが、デザインシステムの表の未決定の印と design-system の検査の結果を入れる（検査を飛ばしたまま承認しない） | `screen-gate.py` と同じ形——表があれば design-system の検査を子のプロセスで呼び、見つからなければ止める。spec-loop で design-system の名前を持つのはこのスクリプトだけにする（platform-spec の `profile-gate.py` と同じ形。テストが見る） |
| 4 | **レビュー会の資料** | 質問の頁に、生成したサイトの該当の頁を載せる `qa-to-pptx.py --links`・`--groups`（JSON を外から受ける）に design-system が JSON を渡す。**ただし今の `qa-to-pptx.py` は `--links` か `--groups` を渡すと表紙に「見た目は確かめる対象ではない」（`APPEARANCE_NOTE`）を必ず出す**——デザインシステムの会では見た目が範囲の中なので逆を伝える。注記を出さない口が要り、2 の「見た目」の線と一緒に決める（同じ子の Issue で入れる——`README.md` の「子の Issue」の段 1）。**リンクの段落の文も「モック: <リンク>」に固定されている**（`qa-to-pptx.py` の `--links`）——サイトの頁を渡すと「モック」と出るので、ラベルを変える口も要る。`review-meeting.py groups` は画面の表の逆引きなので使わない |
| 5 | **正本の根のディレクトリの名前** | 利用者の求め（#1613。2026-11-27）——ガイドのリポジトリでは、根の `docs/` がデザインシステムの正本だと名前から分からない。**design-system を使う前提になる**——デザインシステムを置くリポジトリは組織のガイドのリポジトリで（`references/tree.md` の「ガイドのリポジトリ」）、直下の `docs/` がガイドの MkDocs の文書なので、正本の版を `docs/v<n>/` に置くとガイドの文書に混ざる | 正本の根のディレクトリの名前（既定 `docs`）を、正本の `CLAUDE.md` の行などで変えられるようにする。**今は `docs` を決め打ちしている**——spec-loop の `scripts/` の 8 本（`check-signoff.py`・`scaffold.py`・`check-frozen.py` の `DOCS = "docs"`、`autopilot-check.py`・`intake-code.py`・`review-meeting.py`・`render-diagrams.py` の `root / "docs"`、`rework-metrics.py` の `ls-tree … -- docs` と 127 行の正規表現 `TABLE`）・MkDocs の雛形の `docs_dir: docs`・screen-spec の `build-mock.py`・**dev-loop の 2 本**（`check-spec-writeback.py` の `root / "docs"`、`formal-sync.py` の `canon / "docs"` と `ls-tree … -- docs` と 134 行の正規表現 `BASE_README`——製品のリポジトリの周が正本を探す側で、名前を変えても `docs/` を探し続けると正本もモデルも「無い」と読んで黙って 0 を返す）・spec-loop の `references/` の決まり（`versions.md` の「版は `docs/` 直下の `v<n>`」ほか）。この一覧は 2026-11-27 の main で数えたもので、子の Issue は着手の時点で数え直す（パスの文字列・正規表現の中の `docs/` も含めて）。名前は設定から読み、design-system の名前を spec-loop に持ち込まない。dev-loop の 2 本も同じ設定を読む（dev-loop の側の子 Issue）。**名前の候補は `design-system/`**——根の `design/` は spec-loop が `design/sources.csv`（デザインの正本の参照。spec-loop の `references/tree.md` の「デザインの正本の参照」）に使っている。入るまでは `docs/` |

## 予算側のタグ

feasibility を使わない正本で、予算側のサインオフのタグ（`signoff/v<n>/budget-<k>`。spec-loop の `references/signoff-tags.md` では範囲・開発費・運用費・期間の合意）が何に合意するかを #1621 で決めた。
spec-loop の照合（`check-signoff.py`）は要求確定と予算の 2 つのタグを求め、2 つのタグの時点の `shared/`・`requirements/`・`spec/` が同じかを見る——タグの名前と照合は spec-loop のまま変えない。

- **予算側のタグは、その版を配って使う側に移す費用を持つ人の合意である**——ガイドの運用の責任者（UI プロファイルの持ち主の代表など。関係者の表を置くなら、その表で `合意` に `予算` を持つ関係者）が、
  **その版の範囲**（前の版から変わったトークン・部品・パターン・規則——spec-loop の `scripts/diff-versions.py` が出す版の差分）と、**移す費用**（変わった部品ごとの UI プロファイルへの引き渡しの Issue——`references/handoff.md`——の数と、使う側が版を上げる時期）に合意する。
- 金額と期間の見積りは置かない——feasibility を使わない（上の「spec-loop のどの段を使うか」）。合意する人が読むのは、要求確定のタグと同じく、タグの時点から作ったドキュメントのサイト（`references/outputs.md`）と版の差分である。
- 要求確定のタグ（`req-<k>`）は、デザインシステムの決定者（`references/review.md` の「誰が決めるか」）が、表の値と振る舞いを決めたことの合意である。2 つのタグを同じ人が付けてもよい（小さい組織で、決定者が運用も持つとき）——そのときも 2 つのタグを付ける（照合が 2 つを求める）。
- 照合が 2 つのタグの中身の食い違いを言ったら、spec-loop の決まりのとおり両方を取り直す（spec-loop の `references/signoff-tags.md`）。

## 既存の UI の棚卸し

既存の製品のコードから部品とトークンの候補を起こすこと（任意。Issue #1613 の利用のイメージの 2）は、**design-system の道具を作らず、spec-loop の持ち込まれたコードの取り込み（#998。spec-loop の `scripts/intake-code.py` と req-loop の手順 3a）をそのまま使う**（#1618 で決めた）。

- 取り込みは、持ち込まれたコードを読むだけで写し（`snapshot`）、候補を回答待ちの Q&A の行として起票する（`rows`）——デザインの質問（「既存の主ボタンの色 `#0055ff` をトークン `color.blue.600` にするか」）も同じ形で起票できる。
- **表の行は起こさない**——表の値を決めるのは決定者で、回答を表に反映するのは req-loop である（上の「Q&A の番号を振らない」と同じ理由）。表の行の候補を直に起こす専用の道具は、その形で足りないと分かってから考える。

## 依存の向き

- spec-loop の `scripts/`・`references/` は design-system の名前を持たない（上の 3 の関門（spec-loop の `scripts/design-gate.py`）だけが例外——spec-loop の側のテストが見る）。
- design-system は screen-spec・platform-spec を読み込まない。screen-spec が design-system の生成物を読む向きはある（`references/outputs.md` の「使う側」）が、それも生成物を git で読むだけで、design-system のスクリプトを読み込まない。
- spec-review の Domain Checker の照合先（#1605）も同じ向きである——design-system の `scripts/domain-rules.py` が索引の層 `規則` を一覧にして出し、spec-review は正本の `CLAUDE.md` に書いた照合先のパスを読むだけで、design-system を読み込まない（`references/outputs.md` の「規則の層（#1605）」）。
- 案件の `design/sources.csv` の `全体` の行の初期値（#1607）も同じ向きである——design-system の `scripts/design-sources.py` が索引の層 `参照` を `design/sources.csv` の形にして出し（`--write` で、無ければ書き）、spec-loop の scaffold はできたファイルを今までどおり読むだけで、design-system を読み込まない。spec-loop・screen-spec のスキルとスクリプトはこれを呼ばない（`references/outputs.md` の「参照の層（#1607）」）。
