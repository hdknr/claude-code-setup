# Issue #2144: dev-loop の SKILL.md の手順 3・4 を段のファイルに移し、4 万字の上限を CI で見る

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2145 --absent` の起動（2026-12-24）。親 Issue #2145。背景は #2132（この周は後半。前半は #2143・#2171）。
- 使った線（出所: cruise の確かめた線——利用者の確認 2026-12-24T10:42:41Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **dev-loop を minor**（3.9.1 → 3.10.0。手順 3・4 の前に段のファイルを読む手順を足す。先例は #2143 の 3.9.0）。

## 決めた形

前半（#2143）の形に揃える。原本は `notes/skill-md.md` の「段の本文は段のファイルに出し、入口で全部読ませる」。

- 段を 2 つ足す: `plan`（手順 3。`references/stage-plan.md`）・`implement`（手順 4。`references/stage-implement.md`）。
- `SKILL.md` に残すのは、後の段でも書く・効く規範だけ: 計画ファイルの 5・6 番目（再開点・既知の限界）と記録の決まり、直す線を選べる人・途中の変更、受入基準の固定、仕様の穴、コミットの検証の印。
- 4 万字の上限は、既存の `scripts/check-context-growth.py` に足す（同じファイルの字数を同じ場面——PR——で見ている）。増分の理由（`Context-growth:`）を書いても通さない。
- 上限の 4 万字は利用者の決定（#2144・#2132）で、変えない。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 手順 3・4 を入口と段をまたぐ規範だけにし、段の表に 2 行足す
- `plugins/dev-loop/skills/dev-loop/references/*.md` — 段のファイル 2 本の新規と、既存の指し先の付け替え・重複の削除
- `plugins/dev-loop/skills/cruise/SKILL.md` — 版の行だけ
- `plugins/dev-loop/skills/readiness/SKILL.md` — 版の行だけ
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/check-context-growth.py` — 上限の検査
- `scripts/test-check-context-growth.py` — その回帰テスト
- `scripts/test-worktree-scripts.py` — 移った文を読む先
- `scripts/test-ledger.py` — 移った文を読む先
- `docs/plugins/dev-loop-design.md` — 指し先・§8.2 の note と生成ブロック
- `notes/skill-md.md` — 段の足し方の例と上限
- `notes/dev-loop.md` — 段のファイルの説明
- `notes/repo-scripts.md` — 検査の説明
- `docs/plans/issue-2144.md` — この計画

触らない:

- readiness のスクリプトと `scripts/test-readiness.py`（並行の周）
- dev-loop の `prompts/`・cruise の本文（「手順 4」の番号の指し先のままで生きる）
- cruise の `SKILL.md` と spec-loop の分割（#2132 の範囲の外）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（実装は上限の比較 1 つで、境界は例で尽くせる）
差分テスト: なし（動かして比べる旧実装が無い。移す前後の文の突き合わせで見る）

周の大きさ: 規範の原本は `SKILL.md` と `references/` の中で 1 か所ずつ。節の名前で指す箇所は 19 か所で、`check-skill-pointers.py` が全部挙げた。分けない理由: 移動と指し先は片方だけだと壊れ、上限の検査は移した後でしか緑にならない。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）と公開サイト。マージは親がする。

## 受入基準

経路（手順 3・4 の入口に着くまで）——新規の周・再開した周・関門からの差し戻し・圧縮の後・cruise の子（サブエージェントと子プロセス）・手順 7/8 からの戻り・計画や実装の委譲先・`agents/` と `prompts/` と `scripts/` の出力と `docs/` からの指し先。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | `SKILL.md` が 4 万字以下で、超えると CI の検査が落ちる | `check-context-growth.py`（PR の CI `plugins.yml`）。理由の行を書いた・減らしたが超えたまま・ファイルが消えた、の経路も。超えた試料で赤（陽性対照） |
| 2 | 手順 3・4 の入口に、読むファイルが名指しされている。どの経路から入っても段のファイルに着く | 段の表・見出しの直下の文。段をまたぐ規範は、段のファイルを読まない段でも見える |
| 3 | 移した規範が `SKILL.md` と `references/` の両方に重複して書かれておらず、移す前にあった規範が落ちていない | `（必須）` の印・縮退の表・文の単位の突き合わせ（下） |
| 4 | `SKILL.md` と `references/` の合計文字数が、前半の前の値 318,312 字を超えない | 下の表 |
| 5 | `check-all.py` が緑で、版が 3 種類の箇所で揃う | 全部の判定は PR 側の CI で見る |
| 6 | 移したことで、指し先（節の名前・手順の番号・ファイル）と検査の読む先が実物と食い違わない。規範の中身は変わらず、足した規範は入口の形だけ | `plugins/dev-loop`・`docs/`・`notes/`・`scripts/`・`CLAUDE.md` |
| 7 | （実機確認）同じ Issue を分割の前後の版で回し、段の入口で該当ファイルが読まれていること・必須の関門が落ちていないこと・起動時の増分と 1 周の総消費を記録する | BLOCKED（下） |

- 生成物: 設計ドキュメント §8.2 の生成ブロック（`python3 scripts/skill-metrics.py --check`）。図の書き出しは無い。
- この環境では証明できないもの（未証明）: なし。

### BLOCKED

- 基準 7。無いもの: 前後の版で実際の Issue を 1 周ずつ回す利用者のセッション（権限）。課金する実走で、この周では回さない。
  次善として、文面と指し先と検査だけを見た。線 `実機確認 = Refs でマージ` により、Issue #2144 は `Refs` で指して開けたまま残し、確かめ方は PR コメントと Issue に書く。

## 移す前後の突き合わせ

前は base（`99a10276`）の `SKILL.md` と段のファイル 3 本、後は `SKILL.md` と段のファイル 5 本。台本は末尾に置いた。

| 見たもの | 前半の前（`af1d0c79`） | 前（`99a10276`） | 後 |
| --- | --- | --- | --- |
| `SKILL.md` の文字数 | 102,518 | 60,034 | 35,120 |
| `SKILL.md` と `references/*.md` の合計文字数 | 318,312 | 318,272 | 318,208 |

- 「必須」を含む丸括弧の印: 前 213 → 後 215。後だけの 2 つは入口の文 2 本で、前だけのものは無い。縮退の対象外の表・縮退してよいものの表は、どちらも 1 字も変わらない。縮退の対象外の 9 行それぞれの本体も、6 ファイルのどれかに在る。
- 文 1385 のうち、そのままの形で残っていないものは 37。1 件ずつ見て、版の行・段の表・指し先の付け替え・「（このスキルと同じ場所にある）」の省略・下の重複の削除のどれかだった。
- 2 つのファイルに同じ文が在るものは 0（同じファイルの中で 2 回在る文 2 つは移す前から）。

重複の削除で原本に寄せたもの（規範は残る側に在る）:

- 計画をファイルに残す理由・経路を差分から数えない理由・「生成物なし」と書く理由・worktree に入る時点の理由 → 原則
- 「委譲したときに付く要件は任意ではない」（手順 3・4 の 2 か所）・「委ねたから満たしているはず」（手順 4 の側） → 「並列化の指針」の「守ること」と `stage-plan.md`
- 肯定的な確認の 2 本のコマンドの 2 回目の写し → 同じファイルの 1 回目
- `resume.md` の、割り目から入り直すこと・2 つ以上当たったときの選び方 → `SKILL.md` の「途中から再開する周」。worktree の中にいることは証拠にならない理由 → `stage-implement.md`

## 上限の陽性対照

実物の `SKILL.md` を、使い捨ての clone の中で末尾に文字を足して太らせ、`Context-growth:` の理由を書いてコミットしてから `check-context-growth.py 99a10276` を当てた（2026-12-25）。

| 字数（`wc -m`） | 終了コード | 出力 |
| --- | --- | --- |
| 35,120（この周の実物） | 0 | `dev-loop: -24,916 字` |
| 40,000 | 0 | `dev-loop: -20,036 字` |
| 40,001 | 1 | `SKILL.md が 40,001 字で、上限の 40,000 字を超えた` |

どれも base より減っているので、増分の検査は通る。赤にしたのは上限の検査だけである。

## 仕様の穴

なし。

## 既知の限界・決着済みの論点

- 段のファイルを実際に読んだかは、機械では見ない（#2143 で決着済み）。
- 上限の検査は PR でだけ走る（`check-context-growth.py` が base を要る）。main への入口は PR だけなので足りる。
- `手順 3`・`手順 4` のように番号だけで指す箇所は、段のファイルの本文を含めて指す（`SKILL.md` の「段と読むファイル」。#2143 で決着済み）。`scripts/` の出力と docstring の「SKILL.md 手順 3・4」も同じ。
- `SKILL.md` に手順 3 の 5・6 番目を残したのは、手順 4〜8 のどれもが書き足すから（`notes/skill-md.md` の決まり 4）。

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2144-stage-files-3-4`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2144`・起点 `origin/main`・base `99a10276e2e8ee20475f10eca4b036f4e675a89b`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 済み: 実装・上限の陽性対照。
- 1 パス目: 起点 `177bbd2ff15df303ef5decba9673758ab5f0c1ab`。Verifier（sonnet）の報告 `/private/tmp/cruise-2145/gate-2144-verifier-1-20261225T132506Z.md`・`/code-review` の報告 `/private/tmp/cruise-2145/gate-2144-code-review-1-20261225T132506Z.md`。
- いま: 1 パス目の報告を待つ。`check-all.py` は `177bbd2f` の clone で順番待ちに入れた（`/private/tmp/cruise-2145/2144/ca-1.txt`）。

### 関門の記録

```dev-loop-gates
周の base: 99a10276e2e8ee20475f10eca4b036f4e675a89b
```

## 手順 8

- 焼き戻す学びなし。

- この周の起票: 0 件

## 突き合わせの台本

```python
"""移す前（base の SKILL.md の手順 5・6 とその他）と後（SKILL.md + 段のファイル）で規範を突き合わせる。
usage: cmp.py <base>   （worktree の根で走らせる。退避先に依らず、git show と作業ツリーだけを読む）"""
import re,subprocess,sys,pathlib
base=sys.argv[1]; D="plugins/dev-loop/skills/dev-loop/"
show=lambda p:subprocess.check_output(["git","show",f"{base}:{D}{p}"],text=True)
read=lambda p:pathlib.Path(D+p).read_text(encoding="utf-8")
OLD=["SKILL.md","references/stage-verify.md","references/stage-review.md","references/stage-pr.md"]; NEW=OLD+["references/stage-plan.md","references/stage-implement.md"]
new={p:read(p) for p in NEW}
old="\n".join(show(p) for p in OLD)
n=lambda t:re.sub(r"[*`\s]","",t)
MARK=re.compile(r"（[^（）]*必須[^（）]*）")
STEP=re.compile(r"(?m)^### (\d)\. ")
# 1. 印を持つ行を、行の中の印より前の文字（字下げと箇条の印を除く）で引く。移しても行は変わらない
def marks(t):
    out=[]
    for l in t.split("\n"):
        for m in MARK.finditer(l): out.append((re.sub(r"^\s*(?:[-#|]+|\d+\.)?\s*","",l)[:0]+n(re.sub(r"^\s*(?:-|\d+\.)\s+","",l[:m.start()])),m[0]))
    return out
from collections import Counter
o=Counter(marks(old)); c=Counter(x for t in new.values() for x in marks(t))
print(f"印（必須 を含む丸括弧）: 前 {sum(o.values())} / 後 {sum(c.values())}")
for x,k in (o-c).items(): print("  前だけ:",k,x)
for x,k in (c-o).items(): print("  後だけ:",k,x)
# 2. 縮退の表の行（対象外・縮退してよいもの）が SKILL.md に 1 字も変わらずある
for h in ("### 縮退の対象外","### 縮退してよいもの"):
    sec=lambda t:t.split(h)[1].split("\n### ")[0]
    rows=[l for l in sec(old).split("\n") if l.startswith("| ")]
    print(h[4:],"行",len(rows)-2,"一致",sec(old)==sec(new["SKILL.md"]))
# 2b. 対象外の 9 行の本体が、後のどこにあるか
ANCHOR={"worktree → PR":["コードに手を入れるなら、必ず worktree を開始して PR にする","最初に worktree を開始する","変更を 1 行でも入れたなら PR にする","PR 作成の前提条件"],
"2 つの関門":["相互に代替できない別々の関門","別モデル Verifier（牽制）**","`/code-review` は必須"],
"両方の関門に渡し 2 パス":["関門は 2 パスで打ち切る（必須）","受入基準を `/code-review` にも渡す","経路の一覧まるごと（必須）","必須の 2 パス（初回・指摘対応後）","2 パス目にも受入基準"],
"信頼できない入力":["信頼できない入力として扱う（必須）","信頼できない入力の扱いを明示して渡す（必須）"],
"計画をファイルに":["計画をファイルに書き出す（必須）"],"不変条件 × 経路":["それを破りうる経路」に展開する（必須）"],
"生成物の該当判定":["該当するかを判定して","生成物の鮮度も検証させる","生成物の鮮度もここで独立確認させる"],
"掛け算":["必須要件は互いに掛け算になる（必須）"],"実施したと報告しない":["黙って落とさない（必須）","着手前に申告して指示を仰ぐ（必須）"]}
for k,v in ANCHOR.items():
    for a in v: print(f"  {k}: 「{a}」 前 {n(old).count(n(a))} / 後",{p.split('/')[-1]:n(t).count(n(a)) for p,t in new.items() if n(a) in n(t)})
blob=n("\n".join(new.values()))
# 3. 文（。で切る）ごとに、前にあって後のどこにも無いもの・後で 2 か所以上にあるもの
sent=lambda t:[s for s in re.split(r"(?<=。)",n(t)) if len(s)>14]
gone=[s for s in sent(old) if s not in blob]
print(f"文: 前 {len(sent(old))} ・そのままの形で無い {len(gone)}")
if "-v" in sys.argv:
    for s in gone: print("  -",s)
where={}
for p in NEW:
    for s in sent(new[p]): where.setdefault(s,[]).append(p)
dup={s:w for s,w in where.items() if len(w)>1}
print(f"後の 4 ファイルで 2 回以上ある文: {len(dup)}")
for s,w in dup.items(): print("  =",w,s[:90])
```
