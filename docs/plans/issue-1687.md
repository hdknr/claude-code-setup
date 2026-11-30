# Issue #1687: build-site.py が段落の途中で開く複数行の HTML コメントの中の profile のタグの宣言を読む（#1611 の R2）

#1611（PR #1675）のフォローアップ（`<!-- cruise-followup: #1632 -->`）。作り直しの元: #1686（確認の Issue。推奨「マージする（翌朝に直す）」のまま利用者が承認して閉じた——閉じるキーワードでは指さない）。

## 周の形

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 1632 --absent` の起動・2026-11-29T03:30:40Z の利用者の確認（台帳の確かめた線）。台帳は書かない（親だけ）。
- 確かめた線: 直す線 = 既定／仕様の穴 = 推奨で決めて起票／マージ = 関門を通ればマージ（配布の確認あり。マージは親）／周の途中の課題 = 外に出す／マージ前の判断 = 推奨で決めて起票（後退・未達を含む）／実機確認: 線なし（止まる）。
- **直す線: 既定**（出所: cruise の確かめた線）。
- 版の上げ方: **design-system を patch で上げる**（0.7.0 → 0.7.1。不具合の修正）。マージ直前に上げ直すなら main の先端の版から patch で 1 つ。

## 変更範囲

触る:

- `plugins/design-system/scripts/build-site.py` — `Site.series()` のコメントの開き方と、docstring の「守らないもの」の 1 行
- `scripts/test-build-site.py` — `s_profiles` の試料を足す
- `plugins/design-system/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `plugins/design-system/skills/init/SKILL.md` — 版の 2 行
- `plugins/design-system/skills/review/SKILL.md` — 版の 2 行
- `docs/plans/issue-1687.md` — この計画

触らない:

- `plugins/design-system/references/outputs.md`（コメントの読み方を書いていない——複製なし）・ほかのプラグイン・CI 定義

- 依存の追加・更新: なし
- 仕様の振る舞い: このリポジトリに spec-loop の正本は無い（`check-spec-writeback.py` は何も求めない）

## デプロイ経路

main へのマージで GitHub Pages の再ビルドとプラグインの配布（`.claude/dev-loop.md` の `マージの反映: ドキュメントとプラグインの配布`）。マージは親がする。

## 周の大きさ

同じことを述べている箇所: コメントの読み方は `Site.series()` の 1 箇所だけ（`TAG_SERIES_KEY` を読むのも `series()` だけ・呼ぶのは `pages()` の 1 箇所）。`references/outputs.md` は宣言の形だけを書き、コメントの扱いを書いていない。複製の数 1——分ける必要なし。

## 受入基準

不変条件: **ガイドの `CLAUDE.md` の系列の宣言（`profile のタグ: <名前> <接頭辞>`）は、Markdown で描くと見えない行（コードフェンス・HTML コメントの中）からは読まず、見える行からは読む**。

経路（入口）: `Site.series()` を通る全部——CLI の `build-site.py`（作業ツリー）・`--at <参照>`（`git archive` の写しの `CLAUDE.md`）・MkDocs のフック（同じ `Site` を呼ぶ）。どれも `pages()` → `series()` の 1 本で、守るのは `series()` の 1 箇所。

| # | 受入基準 | 証明手段 |
| --- | --- | --- |
| A1 | 段落の行の途中で開いて次の行以降に続く HTML コメント（`メモ <!--\nprofile のタグ: acme-ui ui-v\n-->`）の中の宣言を読まない——`series()` が `{}`、頁は「タグの系列が宣言されていない」 | `s_profiles` の試料（直す前に赤・直した後に緑）と `series()` の直の probe |
| A2 | リストの項目で開くコメント（`- <!--\n  profile のタグ: acme-ui ui-v\n  -->`）の中も読まない | 同上 |
| A3 | 行の途中のインラインコードの `<!--`（`` メモ `<!--` は注釈 ``）はコメントを開かず、後ろの本物の宣言を読む——`{'acme-ui': 'ui-v'}` のまま | `s_profiles` の既存の陽性対照が緑のまま・probe（2 本のバッククォートも） |
| A4 | 既存の挙動を壊さない——柵（3 本・入れ子・情報文字列つきの行）と行頭の HTML コメントの中は読まない、同じ行で閉じるコメントの後ろの宣言は読む、`test-build-site.py` の全体が緑 | `test-build-site.py`（`check-all.py` の中）・probe |
| A5 | 版が 3 種類（`marketplace.json`・`plugin.json`・`SKILL.md` 2 本の 2 行）で 0.7.1 に揃い、歯止めが全部緑・PR 側の CI が全部通る | `check-all.py`（run-serial 越し）・`gh pr checks` |

- 証明できないもの（未証明）: なし。
- 生成物: **なし**——`build-site.py` の出力（`build/design-system/`）はリポジトリにコミットしない。図・`SKILL.md` の測定値（§8.2）は dev-loop の `SKILL.md` を触らないので該当しない（`skill-metrics.py --check` は `check-all.py` の中で回る）。
- プロパティテスト: なし（入力は Markdown の行の形で、示す形は Issue が名指した 2 つと既存の試料。往復・冪等性の不変条件を持たない）
- 差分テスト: なし（振る舞いを変える修正——読んでいた宣言を読まなくする）

## 未解決の判断・確認待ち

なし。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/1687-build-site-midline-comment`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-1687`・起点 `6c8f7d60`・base の参照 `origin/main`・base の SHA `6c8f7d60c4033a6a9cd976e4e03c8e684462371c`
- 割り目（手順 4）: 割らない（cruise の周）
- 実験: probe（`Site.series()` を `ee9952c2`・`b10a60eb`・直した版の 3 つに同じ 8 入力で当てた）。陽性対照: 同じ probe でインラインコードの試料と「同じ行で閉じる」「閉じた後の本物」は読む側に出る。
- 1 パス目: 起点（1 パス目の指摘対応の起点）`6f58a5fa2de73fb567f5dac9fe2b6e3b2c02c6dc`。Verifier 1 の報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1687-verifier-1-20261130T041935Z.md`・/code-review 1 の報告のファイル `/private/tmp/claude-503/-Users-hdknr-Projects-hdknr-claude-code-setup/9ca242d9-1e14-4e59-880c-ea52c4e9c7a3/scratchpad/gate-1687-code-review-1-20261130T041935Z.md`。結果: **Verifier 1 反証 1 件・/code-review 1 指摘 6 件**（採否は下の表）。差し戻し: 1 パス目の指摘対応として手順 4 に戻った（直す 5 件）
- 直す前の赤: `s_profiles` が足した 3 試料（段落の途中・リストの項目・閉じた後に開き直す）で失敗（直した後に緑）。

## 既知の限界・決着済みの論点

### 1 パス目の採否

| 指摘 | 実物で失敗を示せるか | 破る受入基準 | 採否 |
| --- | --- | --- | --- |
| V1-1／CR1-1: 段落の途中の `<!--` が段落（空行・見出し・リストの項目の終わり）の中で閉じないと、描くと見える後ろの宣言を読まない | 示せる——probe: `メモ <!-- x\n\nprofile のタグ: acme-ui ui-v` が main `6c8f7d60` で `{'acme-ui': 'ui-v'}`・`6f58a5fa` で `{}`（見出し・`- <!--\n\n` の形も同じ） | 不変条件の後ろ半分（見える行からは読む）・A4 | 直す |
| CR1-2: 行頭のコメントの閉じ `-->` がバッククォートの中にあると閉じない（コメントの中のバッククォートはコードでない） | 示せる——probe: `<!-- 閉じは \`-->\`\nprofile …` が main で読む・`6f58a5fa` で `{}` | 不変条件の後ろ半分・A4（行頭の HTML コメント） | 直す |
| CR1-3: 字下げのコードの中の `<!--`・エスケープした `\<!--` でもコメントを開く | 示せる——probe: どちらも main で読む・`6f58a5fa` で `{}` | 不変条件の後ろ半分・A4 | 直す |
| CR1-4: 計画の不変条件が一般の形なのに、見える側の試料が 1 つだけ（主張が測った範囲より広い） | 計画ファイルは関門の検査対象でない（手順 6）。docstring の「守らないもの」の部分は CR1-1〜3 の直しで書き直す | 無し | 残課題（直しの中で docstring の行を書き直した） |
| CR1-5: 長さの揃わないバッククォート（`` ``<!--` ``）でインラインコードを外しすぎ、コメントの中の宣言を読む | 示せる——probe（pandoc gfm ではコメント）: `6f58a5fa` で `{'acme-ui': 'ui-v'}` | 不変条件の前半（見えない行からは読まない） | 直す |
| CR1-6: 2 本のバッククォートの陽性対照が `s_profiles` に無い（素朴な正規表現に縮めても緑） | 示せる——`re.sub(r'\`[^\`]*\`', '', 'メモ \`\`<!--\`\` は注釈')` が `<!--` を残す | 無し（A3 の証明手段の穴） | 直す（CR1-1・2・5 の直しの試料として `s_series` に足す） |

1 パス目の指摘対応: `Site.series()` のコメントの読み方を CommonMark に寄せて書き直した——行の中の閉じていない `<!--` は字句の読み（`unclosed_comment`。インラインコードの対・対の無いバッククォート・エスケープ・コメントの中のバッククォート）で決め、
行頭で開くものは `-->` まで、リストの項目の頭で開くものは `-->` か項目の終わりまで、段落の途中で開くものは同じ段落（空行・見出し・柵の前）に `-->` があるときだけ、段落の後でない 4 文字以上の字下げの行は開かない。
`test-build-site.py` に `s_series`（`Site.series()` を本文ごとに直に呼ぶ 20 試料）と変異 9 本を足した。陽性対照: `s_series` は `6f58a5fa`（1 パス目の版）で 10 件・main `6c8f7d60` で 7 件落ち、直した版で 0 件。

| 論点 | 決着 | 理由 |
| --- | --- | --- |
| 行をまたぐインラインコード・コメントを閉じた行（`-->`）の後ろで開き直すコメント・空行と見出しと柵のほかで段落が切れる形・引用の入れ物の終わり・リストの項目の中の字下げのコード | 採らない（docstring の「守らないもの」に 1 行） | CommonMark の全部は写さない。閉じの行の後ろに宣言は書けない（`fullmatch`）ので、読み違えるのは次の行以降だけ。引用の中の行は `>` で始まり宣言の形に当たらない。どれもガイドの `CLAUDE.md` でまれ |

```dev-loop-gates
周の base: 6c8f7d60c4033a6a9cd976e4e03c8e684462371c
関門: Verifier 1 6f58a5fa2de73fb567f5dac9fe2b6e3b2c02c6dc 反証=1
関門: /code-review 1 6f58a5fa2de73fb567f5dac9fe2b6e3b2c02c6dc 指摘=6
```

## 手順 8（経験の還元）

- この周の起票: 0 件（不在の周。周の中の起票は親が立てる確認の Issue だけで、この周には無い）
