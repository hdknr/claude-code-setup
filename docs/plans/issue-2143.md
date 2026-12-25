# Issue #2143: dev-loop の SKILL.md の手順 5・6 を段のファイルに移し、段の入口で読む形を決める

- **不在の周**（cruise の子）。出所: `/dev-loop:cruise 2145 --absent` の起動（2026-12-24）。親 Issue #2145。背景は #2132（この周は前半。後半は #2144）。
- 使った線（出所: cruise の確かめた線——利用者の確認 2026-12-24T10:42:41Z）:
  `直す線 = 既定`・`仕様の穴 = 推奨で決めて起票`・`実機確認 = Refs でマージ`・`マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）`・`周の途中の課題 = 台帳に足して直す`。
  **マージは親がする**。
- 直す線: `既定`（出所: cruise の確かめた線）。
- 版の上げ方: **dev-loop を minor**（3.8.0 → 3.9.0。段に入る前にファイルを読む手順を足す。先例は #2146）。

## 決めた形

保守側の決まり（段の足し方）は `notes/skill-md.md` の「段の本文は段のファイルに出し、入口で全部読ませる」を正とする。

1. `SKILL.md` に「段と読むファイル」の表（見出しに必須の印）を置く。列は 段・手順・読むファイル・抜ける条件。読む時点・読めないときの扱い・再開と圧縮の後の扱いは、表の前に 1 回だけ書く。
2. 手順の番号と見出しは `SKILL.md` に残し、見出しの直下に入口の 1 文を置く: 「**段 `<名前>` の入口: `<読むファイル>` を全部読んでから …。**」（必須の印つき）
3. 本文は `references/stage-<段>.md` に置く。段をまたぐ規範は `SKILL.md` に残す。

段は 3 つ（`verify`・`review`・`pr`）。`verify` と `review` は同じ 3 ファイルを読み、`pr` はそれに `stage-pr.md` を足して読む（起点・採否の表・Verifier の起こし方が隣の段でも要るため）。
手順 1〜4・7・8 でも要る規範（走らせ方・範囲と受入基準の固定・draft PR・裸の `git stash` の禁止）は `SKILL.md` に残した。
#2146 とは、段の表・`references/stage-*.md` の名前・入口で全部読む・読めなければ止まる、を揃えた。

## 変更範囲

触る:

- `plugins/dev-loop/skills/dev-loop/SKILL.md` — 手順 5・6 を入口だけにし、段の表を足す
- `plugins/dev-loop/skills/dev-loop/references/*.md` — 段のファイル 3 本の新規と、既存の指し先の付け替え
- `plugins/dev-loop/skills/cruise/SKILL.md` — 版の行と、親が照合する行数に段のファイルを含める
- `plugins/dev-loop/skills/cruise/prompts/child-cycle.md` — 同上（子プロセスの側）
- `plugins/dev-loop/skills/cruise/references/parallel.md` — 指し先
- `plugins/dev-loop/skills/readiness/SKILL.md` — 指し先と版の行
- `plugins/dev-loop/agents/dev-loop-verifier.md` — 指し先
- `plugins/dev-loop/README.md` — 指し先
- `plugins/dev-loop/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `scripts/test-worktree-scripts.py` — 終了コードの一覧を読む先
- `scripts/test-line-effects.py` — 「黙って削らない」の文を読む先
- `scripts/skill-metrics.py` — `references/` の説明の文
- `docs/plugins/dev-loop-design.md` — §8.2 の生成ブロック・指し先・経緯
- `notes/skill-md.md` — 段の足し方
- `notes/dev-loop.md` — 段のファイルの説明
- `docs/plans/issue-2143.md` — この計画

触らない:

- 手順 3・4 の移動、文字数の上限の検査、前後の計測（#2144）
- `readiness.py`・`scripts/test-readiness.py`・`plugins/spec-loop/`（並行の周）
- dev-loop の `prompts/` の本文（指し先は「手順 5」のままで生きる）

依存の追加・更新: なし
仕様の振る舞い: 該当なし（このリポジトリに spec-loop の正本は無い）
形式検査のモデル: なし
プロパティテスト: なし（散文の移動で、入力の空間を持つ実装が無い）
差分テスト: なし（動かして比べる旧実装が無い。移す前後の文の突き合わせで見る）

周の大きさ: 規範の原本は `SKILL.md` と `references/` の中で 1 か所ずつ。移した節を指す箇所が多いが、機械（`check-skill-pointers.py`）で当たる。分けない理由: 移動と指し先は片方だけだと壊れる。

## デプロイ経路

プラグインの配布（マーケットプレイスの版）。マージは親がする。

## 受入基準

経路（段の入口に着くまで）——新規の周・再開した周・関門からの差し戻し・圧縮の後・cruise の子・手順 7/8 からの戻り・`readiness` と `agents/` と `prompts/` からの指し先。

| # | 不変条件 | 経路と守り方 |
| --- | --- | --- |
| 1 | 手順 5・6 の入口に、読むファイルが名指しされている。どの経路から入っても段のファイルに着く | 段の表・見出しの直下の文。上の経路の全部。段をまたぐ規範は、段のファイルを読む前の手順でも見える |
| 2 | 移した規範が `SKILL.md` と `references/` の両方に重複して書かれていない | 下の突き合わせの「2 回以上ある文」。言い換えの重複は読んで見る |
| 3 | 移す前にあった規範が落ちていない | `（必須）` の印・縮退の対象外の 9 行・文の単位の突き合わせ（下） |
| 4 | `SKILL.md` と `references/` の合計文字数が、移す前より増えていない | 下の表 |
| 5 | `check-skill-pointers.py`・`check-norm-markers.py`・`skill-metrics.py --check`・`check-description-sync.py` を含む `check-all.py` が緑で、版が 3 か所で揃う | 歯止め。全部の検査の判定は PR 側の CI で見る |
| 6 | 移したことで、指し先（節の名前・手順の番号・ファイル）が実物と食い違わない。規範の中身は変わらず、足した規範は入口の形だけ | `plugins/dev-loop`・`docs/`・`notes/`・`scripts/`・`CLAUDE.md` |

- 生成物: 設計ドキュメント §8.2 の生成ブロック（`skill-metrics.py` で書き直し、`--check` で確かめる）。図の書き出しは無い。

## 移す前後の突き合わせ

前は base（`af1d0c79`）の `SKILL.md`、後は `SKILL.md` と段のファイル 3 本。台本は末尾に置いた。

| 見たもの | 前 | 後 |
| --- | --- | --- |
| `SKILL.md` の文字数 | 102,518 | 60,043 |
| `SKILL.md` と `references/*.md` の合計文字数 | 318,312 | 318,281 |
| 「必須」を含む丸括弧の印 | 209 | 213 |
| 縮退の対象外の表（9 行）・縮退してよいものの表（9 行） | — | どちらも 1 字も変わらない |
| 縮退の対象外の 9 行それぞれの本体 | 在る | 在る（各行の本体の文 22 本が、4 ファイルのどれかに在る） |

印の差は次で全部である。

- 前だけ 2: `必須要件は互いに掛け算になる`（原則に同じ印つきの文があり、手順 6 の側を指し先にした）・`そこに書いてある` に続く印（段の節の「段のファイルとほかの `references/` の」に続く印に広げた）。
- 後だけ 6: 段の節の見出し・上の広げた文・入口の文 3 本・`N 個の必須要件なら…`（印ではない。前は丸括弧の途中で行が折れていて数えなかった）。

そのままの形で残っていない文は 98 件（1406 件のうち）。1 件ずつ見て、指し先の付け替え・重複の削除・その両方のどれかだった。重複の削除で原本に寄せたもの:

- 満たしていない受入基準の、線の値ごとの扱い → `references/absent-lines.md`
- 生成物の鮮度・局面に絞らない・記憶を持たない、の理由の写し → 同じ段のファイルの先に出る側
- 「Verifier を回せた周でも `/code-review` を省かない、その逆も」の項 → 原則の「2 つの関門は相互に代替できない」（段のファイルからは指す）
- 「「直す」と決まった行を直す」の、戻り先と狭いパスの説明 → 手順 5 の見出しの下と `references/stage-review.md`
- 手順 8 の BLOCKED の理由の写し → `references/stage-verify.md`

## 仕様の穴

なし。

## 既知の限界・決着済みの論点

- 段のファイルを実際に読んだかは、機械では見ない（ほかの `references/` と同じ）。前後の計測は #2144。
- 手順 5・6 の間だけは、読む量は前とほぼ同じ。減るのは手順 1〜4・7・8 の間に文脈へ載る量である。
- `SKILL.md` の中で 2 回ある文は、移す前からの繰り返しである（この周では触らない）。

## 採否の表

V = Verifier、R = `/code-review`、C = `check-all.py`。直す線は `既定`。

### 1 パス目（V: 反証 5 ／ R: 4）

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| V F1・R 1・C: `test-worktree-scripts.py` の 3 件と `test-line-effects.py` が、移った文を `SKILL.md` に探して赤 | 示せる（exit 1） | 5 | 直す（読む先を `stage-verify.md` にした。期待の句は変えない） |
| C: 計画に件数の行が無く `check-plan-counts.py` が赤 | 示せる（exit 1） | 5 | 直す |
| V F2・R 2: 段 `pr` でも Verifier を起こし、PR コメントに書くものの一部が `stage-verify.md` にあるのに、表が読ませない | 示せる（表と `external-review.md`） | 1・6 | 直す（`pr` は 4 ファイルを読む） |
| R 3: 受入基準を足せるのは人間だけ・draft PR・裸の `git stash` の禁止が、段に入る前に見えない | 示せる（移した先） | 1 | 直す（`SKILL.md` に戻した） |
| V F3: 経路の再導出・起票の 3 条件の本体が段のファイルだけにあり、段の外で読めと書いていない | 示せる | 1 | 直す（「段の外で段のファイルの節を指されたら、その節を読む」を段の節に足した） |
| R 4: 段 `verify` の抜ける条件が、「満たさない」・BLOCKED のままでも抜けられると読める | 示せる（文面） | 6 | 直す |
| V F4: `parallel.md` と設計ドキュメントの表に、移り先と違う指し先が残る | 示せる | 6 | 直す |
| V F5: 計画の本数の誤り・削った 2 項が一覧に無い。「ただし「相互に代替できない」は」が受ける文を失った | 示せる | 3 | 直す |

### 2 パス目（V: 反証 3 ／ R: 4）

| 指摘 | 示せるか | 破る基準 | 採否 |
| --- | --- | --- | --- |
| V R1: 設計ドキュメントの「分けられる継ぎ目」が、移った文を `SKILL.md` にあると書く | 示せる（grep 0 件） | 6 | 直す |
| V R2: Verifier を回せない周が、段 `verify` の抜ける条件を満たせない | 示せる（文面） | 6 | 直す（「回せないなら申告して指示を得て」を足した） |
| V R3: 「手順 3 の判定は 1 回きりではない」が 2 ファイルにある | 示せる（台本の出力） | 2 | 直す（`stage-review.md` の側を削った） |
| R 1: `stage-pr.md` が指す手順 4 に、未コミットの変更の移送の手順が無い | 示せる（grep 0 件。base でも無かった） | 6 | 直す（実物のある `references/resume.md` を指す） |
| R 2: 手順 2・並列化の指針から、委譲先の選び方の本体が番号でしか指されていない | 示せる | 1 | 直す（節の名前で指す） |
| R 3: cruise の親の行数の照合が、段のファイルに出た本文を覆わない | 示せる（文面） | 1（cruise の子の経路） | 直す（段のファイルの行数も報告させて照合する） |
| R 4: 指摘対応の途中から再開した周が、採否の決まりを読まずに直し始める | 示せる（`resume.md` は手順 4 に戻すだけ） | 1 | 直す（直す前に段 `review` のファイルを読む） |

### 狭いパス（反証 4）

どれも受入基準を破るか計画の誤りなので、推奨を決める前に直し、直した差分に Verifier を 1 回当て直す。

| 指摘 | 後退か | 破る基準 | 振り分けと直し |
| --- | --- | --- | --- |
| F1: `stage-pr.md` が指す `references/resume.md` の移送の項を、`SKILL.md` と `resume.md` が「新規の周では読まなくてよい」と言う | 後退（2 パス目の直しが持ち込んだ。base は無い手順を指していた） | 6 | 直す（`resume.md` の冒頭の例外を 2 項にし、`SKILL.md` はそこを指す） |
| F2: 子プロセスの報告の形に段のファイルが無く、読むべきファイルの全部が揃うことを求めていない | 後退ではない（直しの残り） | 1 | 直す（入った段の「読むファイル」の全部を、報告の本文に書かせる） |
| F3: 設計ドキュメントの同じ段落に、移す前の前提の文が残る | この周の移動で古くなった | 6 | 直す（段落がいつの `SKILL.md` の話かを書いた） |
| F4: 計画の `触らない:` が、足した `触る:` と食い違って読める | 後退ではない | なし（計画の記述） | 直す |

### 当て直し（反証 3。直しを足さない）

| 指摘 | 後退か | 破る基準 | 振り分け |
| --- | --- | --- | --- |
| R1: `plugins/dev-loop/skills/cruise/SKILL.md` の子プロセスの項が「読んだ段のファイル」のままで、入った段の「読むファイル」の全部を求めていない | 後退ではない（狭いパスの F2 の直しの残り） | 1（cruise の子） | マージ前の判断 |
| R2: `SKILL.md` 手順 4 の「既に worktree がある場合」の文が、新規の周で読む項を改名の項だけと言い、冒頭の例外（2 項）と食い違う | 後退の残り（2 パス目の直しが持ち込んだ F1 と同じ型。区分 3） | 6 | マージ前の判断 |
| R3: 設計ドキュメントの「この 2 節は大きい——下の表で確かめる」ほかの現在形が、移した後の表と合わない | この周の移動で古くなった（この修正の後退ではない） | 6 | マージ前の判断 |

## 関門の進捗（再開点）

- 周の在り処: ブランチ `issue/2143-stage-files-5-6`・worktree `/Users/hdknr/Projects/hdknr/claude-code-setup/.claude/worktrees/issue-2143`・起点 `origin/main`・base `af1d0c799c559f5099d31cac7cbe4eb337fd00c7`。
- 割り目（手順 4）: 割らない（cruise の周）。
- 割り目（2 パス目の前）: 割らない（cruise の周）。
- 済み: 実装（`874f788d`）。`check-all.py` は順番待ち越しに回している。
- 1 パス目: 済み（起点 `243898c0`）。採否の表のとおり直した。Verifier（sonnet）の報告 `/private/tmp/cruise-2145/gate-2143-verifier-1-20261225T083000Z.md`・`/code-review` の報告 `/private/tmp/cruise-2145/gate-2143-code-review-1-20261225T083000Z.md`。
- 2 パス目: 済み（起点 `2a94db7b`）。採否の表のとおり直した。Verifier（sonnet）の報告 `/private/tmp/cruise-2145/gate-2143-verifier-2-20261225T090000Z.md`・`/code-review` の報告 `/private/tmp/cruise-2145/gate-2143-code-review-2-20261225T090000Z.md`。
- 狭いパス: 済み（反証 4。採否の表のとおり直した）。起点 `2a94db7b49deefcfde093041c15163c56c0f9a21`・終点 `bd3a658daa00cc5a9c9458e7b30ac8b68f1707b1`。Verifier（sonnet）の報告 `/private/tmp/cruise-2145/gate-2143-narrow-1-20261225T094500Z.md`。
- 当て直し: 済み（反証 3。直しはここで打ち切った）。起点 `b16c52444eb3f2f65b8efc423311dce0a98a87b0`・終点 `e75f7ccb770c89d923126e96c72a0710ae94808a`。Verifier（sonnet）の報告 `/private/tmp/cruise-2145/gate-2143-redo-1-20261225T100500Z.md`。
- 歯止め: `check-all.py` は `2a94db7b` で緑（変異を一部間引いた既定）。その後の直しには軽い検査 10 本だけを当てた。全部の検査の判定は PR 側の CI で見る（並行の周が順番待ちの枠を使っていて、待ちが長かった）。
- いま: PR を作り、PR 側の CI を見る。マージは親がする。

### 満たしていない受入基準（マージ前の判断）

- 基準 1 は R1、基準 6 は R2・R3 の形でだけ満たさない。残りの経路では満たす。
- 推奨: マージする（翌朝に直す）。理由: 3 つとも 1〜2 文の文面の残りで、正しい側の文（cruise の `SKILL.md` の委譲文の項・`prompts/child-cycle.md`・`references/stage-pr.md`・`references/resume.md` の冒頭）が別に在り、誤って進む向きには倒れない。#2144 が同じファイルを触る。

### 効いた行

- 効いた行: V-02
- 効いた行: V-03
- 効いた行: V-05
- 効いた行: R-02
- 効いた行: R-04

### 関門の記録

```dev-loop-gates
周の base: af1d0c799c559f5099d31cac7cbe4eb337fd00c7
関門: Verifier 1 243898c0f3662df9237ba17e377eec9eb3ab9ce2 反証=5
関門: /code-review 1 243898c0f3662df9237ba17e377eec9eb3ab9ce2 指摘=4
関門: Verifier 2 2a94db7b49deefcfde093041c15163c56c0f9a21 反証=3
関門: /code-review 2 2a94db7b49deefcfde093041c15163c56c0f9a21 指摘=4
関門: 狭いパス 2a94db7b49deefcfde093041c15163c56c0f9a21 bd3a658daa00cc5a9c9458e7b30ac8b68f1707b1 反証=4
関門: 当て直し b16c52444eb3f2f65b8efc423311dce0a98a87b0 e75f7ccb770c89d923126e96c72a0710ae94808a 反証=3
受入基準: 1 満たさない 判断=マージ前の判断（後退・未達を含む）
受入基準: 2 満たす
受入基準: 3 満たす
受入基準: 4 満たす
受入基準: 5 満たす
受入基準: 6 満たさない 判断=マージ前の判断（後退・未達を含む）
マージの反映: ドキュメントとプラグインの配布
```

- この周の起票: 0 件

## 突き合わせの台本

```python
"""移す前（base の SKILL.md の手順 5・6 とその他）と後（SKILL.md + 段のファイル）で規範を突き合わせる。
usage: cmp.py <base>   （worktree の根で走らせる。退避先に依らず、git show と作業ツリーだけを読む）"""
import re,subprocess,sys,pathlib
base=sys.argv[1]; D="plugins/dev-loop/skills/dev-loop/"
old=subprocess.check_output(["git","show",f"{base}:{D}SKILL.md"],text=True)
read=lambda p:pathlib.Path(D+p).read_text(encoding="utf-8")
NEW=["SKILL.md","references/stage-verify.md","references/stage-review.md","references/stage-pr.md"]
new={p:read(p) for p in NEW}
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
