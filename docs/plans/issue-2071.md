# Issue #2071: spec_loop_pages.py: 推奨の印を下位の括弧の前に置く（#2069 の後続）

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2018 --absent` の起動（2026-12-17T10:44Z ごろ）。親 Issue #2018。この周は利用者が 2026-12-20 に cruise に入れた（「cruise に入れて直す」）。
- 使った線（出所: cruise の確かめた線（台帳 `issue-2018`）——利用者の確認（起動時・2026-12-17T10:45:19Z、配布を見せて確かめた））:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`周の途中の課題 = 台帳に足して直す`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`。
  **マージは親がする**——この周は PR を作り、PR 側の CI の最終結果を見るところまで。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **spec-loop を patch**（0.185.0 → 0.185.1。MkDocs のフックの推奨の印の位置の不具合を直す）。
  `marketplace.json`・`plugin.json`・spec-loop の全 `SKILL.md` の 2 行。**版を上げ直したら `references/tree.md` の「spec-loop 0.185.1 で、フックは」の行とテストの語も直す。**
- 出所の Issue: #2069 の周（PR #2070）の「周の範囲の外で見つけた課題」。見分け方の原本は #2069 で `qa-to-pptx.py` に入れた `sub_options_start`・`marked_option`。
- 並行の周: #2072（screen-spec の `build-mock.py`）。この周は screen-spec を触らない。

## 変更範囲

触る:

- `plugins/spec-loop/templates/mkdocs/hooks/spec_loop_pages.py` — Q&A の頁の推奨の選択肢のセル。下位の選択肢を持つなら「（推奨）」を親の文の直後・下位の括弧の前に置く（`qa-to-pptx.py` の `sub_options_start` の写し）。docstring の表の `qa` の行
- `scripts/test-init-mkdocs.py` — 下位を持つ推奨の試料（原本の例の行を本文から読む）・写しの突き合わせ（`qa-to-pptx.py` と同じ入力・`test-qa-to-pptx.py` の性質のテストを写しに当てる）・変異。既存の変異のうち、壊す箇所が増えた・消えたもの 2 つの壊す箇所を直す
- `plugins/spec-loop/references/qa-csv.md` — 「機械が読むもの」にフックの 1 行
- `plugins/spec-loop/references/tree.md` — 「ドキュメントのツール」のフックを取り込む版の注記に 1 行
- `plugins/spec-loop/skills/*/SKILL.md` — 版の 2 行
- `plugins/spec-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2071.md` — この計画

触らない:

- `plugins/spec-loop/scripts/qa-to-pptx.py`（原本。読むだけ）・`scripts/test-qa-to-pptx.py`（読み込んで試料と性質のテストを使うだけ）
- screen-spec の `build-mock.py`（並行の #2072 の範囲）
- `CLAUDE.md`（並行の周と衝突しうる。フックのテストの記述は既存の「写しを持つ」の行で足りる）
- `check-qa-csv.py`・Q&A 表の列

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし（`docs/v<n>/spec/formal/` が無い）

周の大きさ: 「フックが推奨の印をどこに付けるか」を述べる箇所は 4 つ——フックの実装と docstring・`qa-csv.md` の「機械が読むもの」・`tree.md` のフックの版の注記・テストの期待値。
見分け方の複製は 2 つ（`qa-to-pptx.py` と フックの写し）。分けない理由: どれも同じ 1 つの振る舞いの記述で、実装と同時に直さないと原本が古くなる。写しはフックが単独で動くための既存の形（列名・`fold`・`qa_is_provisional` と同じ）で、テストが突き合わせる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。既に雛形を写した正本には届かない（`tree.md` の「Q&A 表を移す」の手順 4 で取り込む——注記を足す）。`docs/plans/` の計画ファイルはサイトに載る。マージは親がする。

## 受入基準

入口: MkDocs の `on_page_markdown` → `qa` の印 → `render_qa` → `qa_section` の質問ごとの詳細の表の `選択肢` の行。推奨の印を描くのはここだけ（一覧の表の `推奨` の列はラベルだけで、選択肢の文を描かない——変えない）。
`review` の印の目次は Q&A 表を描かない。フックは正本へ写されて単独で動く（`init-mkdocs.py` が写す）——写した後のフックも同じファイル。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 推奨する選択肢が下位の選択肢（`qa-csv.md` の「選んだ後に決めることが残る選択肢」の 2 の形）を持つとき、「（推奨）」は親の文の直後・下位の括弧の前に 1 つだけ付き、最後の下位の直後に付かない。**原本の `qa-csv.md` の「例」の行（Q-S-002）を通すと `**C: 停止と分かる印を名前に添えて出す**（推奨）**（印の形: C1: … ／ C3: …）**` と描かれる**（推奨の選択肢は親の文も下位の括弧も太字） | `qa_section` → `recommended_option`。テスト `hook_recommendation_sub` |
| 2 | 下位の形に合わない選択肢（下位が 1 つ・下位のラベルが親のラベルでない・2 つ目が入れ子の中だけ）は今までどおり末尾に `**<選択肢>**（推奨）`。推奨しない選択肢は、下位を持っていても印も太字も付かない | 同上 |
| 3 | 見分け方は `qa-to-pptx.py` の `sub_options_start` と同じ答えを返す（写し）。写しを壊すとテストが落ちる | `check_sub_options_copy`（原本と同じ入力に当てる・原本のテストの性質のテスト I4・I1・I4（近い形）を写しに当てる・写しの変異） |
| 4 | **下位を持たない選択肢の頁の出力は前と同じ**——下位の形を持たない Q&A 表を描いた頁が、周の base のフックと同じ文字列 | 差分テスト（下）・今のテスト（`hook_recommendation` など）が緑 |
| 5 | セルの記号のエスケープは下位の括弧の側にも掛かる（`*`・`|`・`_`・`[` が表とブロックを壊さない） | テストの試料（Q-S-015） |
| 6 | 原本（`qa-csv.md` の「機械が読むもの」・`tree.md` のフックの注記）とフックの docstring が、事実どおりに書く | 文を読む・テストが `tree.md` の語を見る |
| 7 | 版が 3 か所で揃い（`check-plugin-versions.py`）、全部の歯止め（`check-all.py`）が緑 | 順番待ち越しに回す |
| 8 | 差分テストの行: 旧（周の base）と新（差分テストを回した成果物）に同じ入力を与えた出力が、正規化したあと、承認済みの変更の一覧に無い違いを 1 件も持たず、新側に挙動の変更を 1 か所入れると差分テストが差分を検出する（Verifier が示す） | 差分テスト |
| 9 | プロパティテストの行（下の表）: 表の各行について、代替（標準ライブラリの `random` で生成する性質のテスト）が、性質を破る変異で落ちる（Verifier が示す） | `test-init-mkdocs.py` の `check_sub_options_copy` |

- 生成物: なし（フックは雛形で、生成物として commit していない。`skill-metrics.py` の生成ブロックは dev-loop の `SKILL.md` だけ——`--check` で確かめる。図の書き出しは無い）。
- 未証明: `mkdocs build`（Material のテーマ）で描いた頁。**Python-Markdown 3.10.2（main の `.venv`。`tables` 拡張）単体では確かめた**——原本の例の行・後ろの空白（半角・全角）・前の空白・親の文の後ろの空白の 4 形で、`<strong>親</strong>（推奨）<strong>（下位）</strong>` の 2 つの太字が出た（リポジトリの外で、フックの `recommended_option` のセルを描いた）。CI に MkDocs が無い——今のテストの「`mkdocs build` は走らせない」のまま。
- BLOCKED: なし。
- 必須要件の掛け算: 受入基準を Verifier と `/code-review` の両方に、1・2 パス目に渡す（4 つの受け渡し。2 パス目が該当なしなら初回の 2 つ）。

### プロパティテスト

プロパティテスト: あり

| 不変条件の番号 | 型 | 性質（任意の x について） | テストの名前 | ライブラリ | 生成の設定 |
| --- | --- | --- | --- | --- | --- |
| 3 | 等価性 | 任意の選択肢の文 x とラベル L について、フックの `sub_options_start(x, L)` == `qa-to-pptx.py` の `sub_options_start(x, L)` | `check_sub_options_copy`（`sub_mismatches`） | 無い（下の行）——標準ライブラリの `random` | 2000 件＋原本のテストの試料の選択肢・seed は `test-qa-to-pptx.py` の `PROPERTY_SEED`（実行ごとに変わる。`QA_PPTX_PROPERTY_SEED` で渡せる）＋7。部品は原本のテストの `PROPERTY_TOKENS`・`PARENT_TOKENS`・`NEAR_MISSES`、下位の括弧（何を決めるかの有無・入れ子・下位 1〜4・閉じの欠け・余分な閉じ） |
| 1・2 | 等価性・位置 | 原本のテストの I4・I1・I4（近い形）——フックの写しの見分け方（`sub_options_start`）で印を置いた文が、下位を持たなければ `x + "（推奨）"`、持てば `p + "（推奨）" + s`。**当てるのは写しの見分け方で、セルの組み立て（`recommended_option` の太字・空白・エスケープ）は例の試料 `hook_recommendation_sub` が見る**（/code-review 1 パス目の指摘 2 で弱めた） | `check_sub_options_copy`（`tests.property_I4`・`property_I1`・`property_I4_near` を写しに当てる） | 同上 | 各 300 件・seed は原本のテストのまま |

ライブラリ: 無い（Python の Hypothesis が依存の定義（`pyproject.toml`）にも lockfile（`uv.lock`）にも無い。このリポジトリの歯止めは標準ライブラリだけ）／代替: 標準ライブラリの `random` で生成する性質のテスト（このリポジトリの既存の形）／理由: 依存を足さない（Issue も利用者も頼んでいない）

### 差分テスト

差分テスト: あり

| 項目 | 書くもの |
| --- | --- |
| 旧 | 周の base `d9dad905b2847ae435d3b1ba5b080e1cf7daa7ad`（参照 `origin/main`）。`git archive` でリポジトリの外に取り出した `plugins/spec-loop/templates/mkdocs/hooks/spec_loop_pages.py` |
| 新 | `9b9347e198dea8a1327eb6d3241fc3ad17d9d5ba`（1 パス目の指摘の直しの後。作業ツリーのフックを写して当て、同じ結果。前に `c1761e02`・`6cf7ff50` にも当てて同じ結果——旧とバイトが違い、同じ実装を指していない） |
| 入力の出どころ | 生成（下位の形を持たない Q&A 表。1 表 0〜6 行・選択肢 2〜4・推奨（`なし` を含む）・状態（確認中・暫定反映・反映済み）・回答・費用。選択肢の本体の部品は全角の括弧・鉤括弧・`／`・` ／ `・`: `・`*`・`|`・`_`・`[`・`&`・`<`・改行・`#`・バッククォート・数字・非 ASCII で、ラベルの英大文字を持たない——`<ラベル>1: ` は足した近い形の中にしか現れない。選択肢の 4 割の末尾に下位の形に近いが合わない括弧（`test-qa-to-pptx.py` の `NEAR_MISSES` のうち、区切りが半角の ` / ` の形を除いた 12 形）を足す）。seed `20712020`・`20712021` の 300 表ずつ（600 表）。生成器は scratchpad の `diff2071-tools/difftest.py`（残さない——結果をここに残す）。比べるのは `qa_section` が返す頁の行の並び（Markdown） |
| 正規化した項目 | なし（頁の Markdown の文字列をそのまま比べる） |
| 承認済みの変更の一覧 | 下の節 |
| 結果 | 比べた 600 表（どれも両方とも例外なし）・差分 0・一覧に無い差分 0。**陽性対照**: 新の写しの下位の判定を「外側のどの括弧も下位と読む」（`if (m := head.match(top)) and second in top[m.end():]:` を `if True:`）に変えると、seed `20712020` の 300 表で差分 137 |
| 回した場所 | リポジトリの外（scratchpad） |

#### 承認済みの変更の一覧

承認済みの変更: なし

（差分テストの入力は下位の形を持たない行だけで、そこでは「変わらない」が受入基準 4。下位を持つ行の出力が変わるのはこの周の目的で、差分テストの入力の外——受入基準 1・2 の例のテストと性質のテストが見る。）

## 未解決の判断・確認待ち

- なし（仕様の穴なし——位置は Issue の受入基準が決めている。太字の範囲（下位の括弧も太字にする）は Issue が決めていないが、利用者に見える結果は「推奨の選択肢が太字で、印が下位の括弧の前」で、
  推奨の選択肢の全体を太字にする今の決まり（#267）を保つ選び方——仕様の穴ではなく実装の選び方として扱う）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2071-mkdocs-recommend-before-sub`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2071`・起点 `d9dad905`・
  base `d9dad905b2847ae435d3b1ba5b080e1cf7daa7ad`（参照 `origin/main`。`prepare-worktree.sh` の出力）
- 割り目（手順 4）: 割らない（cruise の周）
- 実装のコミット: `c1761e02`・`6cf7ff50`（指し先の直し）。`test-init-mkdocs.py`・`test-check-qa-csv.py`・`check-skill-pointers.py`・`check-plan-counts.py` は緑
- 手元の `check-all.py`（1 パス目の前。順番待ち越し）: 1 回目（`c1761e02` の時点から走り始め、途中で `6cf7ff50` の直しを入れた）で `check-skill-pointers.py`・`check-plan-counts.py`・`test-check-qa-csv.py` が赤——`6cf7ff50` で直し、走らせ直す（出力 `/private/tmp/claude-503/s/321959324180/scratchpad/check-all-2071-1.txt`）
- 1 パス目の起点（指摘対応の 0 行の判定）: `030c680c1927df4506b2c6b65e04bd6442bc314b`（1 パス目の関門に渡した HEAD）
- 1 パス目: Verifier（`dev-loop:dev-loop-verifier`・sonnet。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2071-verifier-1-20261220T041059Z.md`。呼び出しの結果は「報告を届けずに終わった」の形で、ファイルに終わりの印つきの報告）反証 1・
  `/code-review`（high。報告 `/private/tmp/claude-503/s/321959324180/scratchpad/gate-2071-code-review-1-20261220T041059Z.md`）指摘 4。指摘対応 `9b9347e1`（1 行以上——2 パス目は要る）
- 割り目（2 パス目の前）: 割らない（cruise の周）
- 2 パス目の起点（指摘対応を始める直前の SHA）: （2 パス目の関門の後に書く）

## 1 パス目の採否

| 出所 | 指摘 | 採否 | 理由・対応 |
| --- | --- | --- | --- |
| Verifier 反証 1（項 3） | 親の文が空白で終わり下位の括弧が続くと `**C: 文 **` で太字が描かれない（本物の MkDocs では未確認と自己申告） | 退ける | Python-Markdown 3.10.2 で描くと `<strong>C: 文 </strong>（推奨）<strong>（…）</strong>` で太字になる（MkDocs の描画は CommonMark ではない）。書式（`qa-csv.md`）も括弧の前に空白を置かない |
| /code-review 1（重さ important・項 2） | 推奨の選択肢が下位を持ち後ろに空白があると `**（…） **` で下位の括弧が太字にならない——この周が入れた後退 | 採る | `9b9347e1`: 下位を持つときだけ親の文の前の空白と下位の後ろの空白を太字の外に落とす（下位を持たない形は前と同じ——差分テストで差 0）。試料 Q-S-016・Q-S-017（全角）と変異「下位の括弧の後ろの空白を太字の中に残す」（直す前の形。赤→緑） |
| /code-review 2（nit・項 4） | 性質のテストはフックの `recommended_option` ではなく写しの見分け方に当たる | 採る（計画を弱める） | プロパティテストの表の 1・2 の行を「写しの見分け方を見る。セルの組み立ては例の試料」に書き直した |
| /code-review 3（nit） | `sub_example` の期待が原本の例の行をエスケープせずに組むので、例の行に記号が入ると理由を言わずに落ちる | 記録だけ | 今の例の行は記号を持たず、落ちるのは偽の緑ではなく赤（気づける）。原本の例を変えた周が直す |
| /code-review 4（pre_existing・項 2） | 推奨の選択肢が前に空白を持つと太字が開かない | 採る（下位を持つ形だけ） | `9b9347e1` で下位を持つ形は前の空白を落とす（試料 Q-S-018・変異「親の文の前の空白を太字の中に残す」）。下位を持たない形は前からの振る舞いで、受入基準 4（変えない）のため触らない——`check-qa-csv.py` が前の空白を拒む |

## 既知の限界・決着済みの論点

- 下位を持たない推奨の選択肢が前後に空白を持つと太字が崩れうる（前からの振る舞い。`check-qa-csv.py` は前の空白を拒む）——受入基準 4（下位を持たない頁は変えない）のため、この周は触らない。
- 親の文の後ろの空白（`C: 文 （…`）は太字の内側に残る——Python-Markdown は太字に描く（1 パス目の Verifier 反証 1 を退けた理由）。

- 本物の MkDocs での描画はテストが見ない（上の未証明）。
- フックの写しは `qa-to-pptx.py` の `sub_options_start` と同じ癖を持つ——#2069 の狭いパスの N1（区切りの前の空白を見ない変異が原本のテストを素通りする）はこの周のテストの写しの変異（`写しで区切りの空白を見ない`）では落ちるが、原本のテストの側は変えない（範囲の外）。

## 手順 8 の記録

- この周の起票: 0 件（不在の cruise の周。起票はせず、直すの行は親に報告する——親が利用者に渡す）
