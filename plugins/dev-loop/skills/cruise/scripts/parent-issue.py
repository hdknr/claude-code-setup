#!/usr/bin/env python3
r"""親 Issue の本文に並べた Issue と依存を取り出し、確かめた結果だけを台帳にする。

    python3 <このスキルの base ディレクトリ>/scripts/parent-issue.py show  <親 Issue>
    python3 <…>/parent-issue.py apply <親 Issue> --digest <show が出した指紋>
    python3 <…>/parent-issue.py show  <親 Issue> --unattended                      # 起動口の確かめ（--launch）だけ
    python3 <…>/parent-issue.py apply <親 Issue> --digest <指紋> --unattended [--drop <項目>,…] [--dist-confirmed]

**いつ使い、利用者に何を確かめるかは `SKILL.md` を正とする**（このスクリプトと同じスキルの下にある）。
ここにあるのは親 Issue の書式と、このスクリプトが守るものである。

本文は `gh issue view <親> --json body -q .body` で取る（cwd のリポジトリ）。`--body-file` を渡せば、
そのファイルを本文として読む（テスト用）。台帳の読み書きは dev-loop の `scripts/ledger.py` に任せ、
子プロセスで呼ぶ——台帳の形・置き場所・状態は `ledger.py` の docstring を正とする。台帳の名前は `issue-<親>`。
**線の項目と値は `ledger.py` の `LINES` を読み込んで使う**（写しを作らない）。

## なぜ在るのか（#446）

オートクルーズ（#389）の起動は、回す Issue と依存を親セッションへ毎回文章で書き下していた。
一覧を親 Issue に置けば短いコマンドで起動できるが、**親 Issue の本文は信頼できない入力である**
（dev-loop の `references/untrusted-input.md`）。だから取り出しを 2 段に分ける——`show` が取り出した結果と
**指紋**を出し、利用者がそれを確かめてから `apply` が台帳にする。**`apply` は本文を取り直して指紋を比べる**ので、
確かめた後に本文が書き換えられたら台帳を作らない。

## 書式

```markdown
- [ ] #12
- [ ] #13 ログイン画面 (depends: #12)
- [ ] #14 (depends: #12, #13)
- [x] #11
```

- **チェックリストの行**（`-`・`*`・`+`・`1.`・`1)` のあとに `[ ]` か `[x]`）だけを読む。ほかの行は読まない。
  **コードフェンスの中（インデントされたものを含む）と HTML コメント（`<!-- … -->`）の中も読まない。**
  フェンスは**開いたのと同じ文字で、同じ長さ以上の行**で閉じる（インデントは開きの幅＋3 まで。タブは 4 桁の区切りまで数える。インデントは空白とタブだけ。閉じの印の後ろには空白とタブしか置けない）。
  行は改行（`\n`・`\r\n`・`\r`）でだけ分け、先頭の BOM は 1 つだけ外す。
  **フェンスの読み方の写しが `run-serial.py` と dev-loop の `check-unattended-env.py` にあり、リポジトリの `scripts/test-fence-copies.py` が
  同じ試料の表で突き合わせる**（#760。違えてあるのは `visible_lines` の docstring が挙げるものだけ）。
  `` ` `` の印の後ろに `` ` `` がある行はフェンスではない（インラインコード）。フェンスの開きの行の `<!--` は情報文字列で、コメントではない。
  HTML コメントは GitHub の画面に合わせて、**行頭の `<!--` から `-->` を含む行まで**と、**1 行の中で閉じる `<!-- … -->`** を読まない。
  **インラインコードの中の `<!--` と、行の途中で同じ行に閉じない `<!--` はコメントではない**（画面にそのまま見える）。
- 回す Issue の行は `#番号` で始める。番号の後ろの文は題として台帳に入れる。**`#番号` で始まらないチェックリストの行**
  （受入基準など）と**引用（`>`）の中のチェックリストの行**は台帳に入れず、`show` に**読み飛ばした行**として出す
  ——親 Issue に受入基準が混ざっていてもよい。
- 依存は `(depends: #番号, #番号)` を 1 つだけ書く。**題に `#番号` を書かない**（`blocked by #12` のような書き方を依存と読めないので拒む）。
- **`[x]` の行は済んだもの**として台帳に入れず、それへの依存は満たされたと読む（「マージ済み」とは読まない）。

### 線（#458）

```markdown
cruise: 直す線 = 既定
cruise: 仕様の穴 = 推奨で決めて起票
```

- **行頭（インデントは可）が `cruise:` の行**を、その cruise の線として読む。チェックリストの行ではない。
  **コードフェンス・HTML コメントの中は読まず、引用の中の行は読み飛ばした行として出す**（チェックリストと同じ）。
- 項目と値は `ledger.py` の `LINES` だけ。**線の意味と、どの周に効くかは dev-loop の `references/absent-lines.md` を正とする。**
- **`本番反映` の行は台帳に入れず、無視した行として出す**——広げられない。
- `show` は書いていない項目も「書いていない」と出す。**指紋に線を含める**——確かめた後に線を書き換えたら `apply` は台帳を作らない。
- `apply` は台帳を作ったあと、線を `ledger.py lines` で残す（出所は「利用者の確認」と親 Issue の番号と指紋）。
  **本文の線は、`show` の出力を利用者が確かめた後でしか台帳に入らない**——出所は本文ではなく確認である。

### spec-loop から来た子 Issue（#470）

`show` は、台帳に入れる（未チェックの）子 Issue の本文を 1 件ずつ `gh issue view <番号> --json body -q .body` で取り（`--body-file` でも取る）、
**1 行目**（先頭の BOM を 1 つ外し、前後の空白を除いたもの）が `<!-- spec-loop-handoff: v` で始まる子を、spec-loop から来た Issue として名指しする。
`仕様の穴` の線は、値が `推奨で決めて起票（spec-loop の Issue を含む）` のときだけそれらに効く（dev-loop の `references/absent-lines.md`）——
`show` は本文の線の値で、効く・効かないのどちらかを添える。**名指しは見せるためだけのもので、指紋にも台帳にも入れない。**

### 無人の既定（起動口の確かめ。#2014）

**`--unattended` は、起動口 `dev-loop-cruise <親>` の確かめ（cruise の `SKILL.md` の「起動口の確かめ（`--launch`）」）だけで使う**——
対話の形（`--interactive`・セッションで打つ `/dev-loop:cruise`）は付けず、今どおり項目ごとに訊く。値の意味は dev-loop の `references/absent-lines.md` の「cruise で確かめた線」を正とする。

| 項目（`--drop` の名前） | 既定 | 書く線 |
| --- | --- | --- |
| `自律マージ` | 関門を通った周をマージし、マージの前の判断は推奨で決めて起票する | `マージ = 関門を通ればマージ`・`マージ前の判断 = 推奨で決めて起票（後退・未達を含む）` |
| `起こし直し` | 利用上限で止まったら外側のループが解除の時刻まで待ち、再開の保険（launchd）を張る | 線ではない——台帳の隣の `cruise-issue-<親>-launch.choice` に `起こし直し=既定` か `起こし直し=外す` |
| `周の途中の課題` | 周の途中の課題とフォローアップの Issue を台帳に足して回す | `周の途中の課題 = 台帳に足して直す` |

- **親 Issue に行のある線は、その値に従う**——既定は書いていない線だけに効く。`--drop` も書いていない線だけを外す。
- `show --unattended` は、線の後ろに「無人の既定」の節を出す（指紋には入れない）。`apply --unattended` は、本文の線に既定を足して 1 度の `ledger.py lines` で書く。
  出所は本文の線があれば `利用者の確認（親 Issue #<親> の cruise: の行・指紋 <指紋>）＋利用者の確認（起動口の無人の既定・<時刻>）`、無ければ後ろだけ。
  **`--dist-confirmed`**（配布を見せて確かめた）は、出所の最後の括弧の中に `、配布を見せて確かめた）` を置く——台帳の線に `マージ = 関門を通ればマージ` が無ければ拒む（3）。
- **マージが効くか**: `自律マージ` を書く前に、既定のブランチ（`gh api repos/{owner}/{repo}` の `default_branch`）について、
  ルールセット（`gh api repos/{owner}/{repo}/rules/branches/<ブランチ>`）に承認 1 人以上の `pull_request` の規則かマージキュー（`merge_queue`）があるか、
  ブランチの保護（`…/branches/<ブランチ>` の `protected` が真なら `…/protection/required_pull_request_reviews`）が承認 1 人以上を求めるかを見る
  （404 は本文の `message` が `… not enabled`・`… not protected` のときだけ「求めない」と読む——管理者でなければ `Not Found` が返り、判定できない）。
  **どれかがある・判定できない（`gh` の失敗・読めない応答）なら、マージが効かないとして `自律マージ` の既定を書かず（止まる線に落とす）、`show` も `apply` もその理由を出す**。
  必須のステータスチェックは効く（各周の `merge-pr.py` が CI を待つ）。親 Issue に `マージ = 関門を通ればマージ` を書いたリポジトリでマージが効かなければ、書いた線のまま残して名指しだけする。

## 終了コード

| コード | 意味 |
| --- | --- |
| 0 | 通った（`show` は取り出した結果と指紋を出した。`apply` は台帳を作った） |
| 2 | 引数が違う（`--drop` の名前が表に無い・`--unattended` の無い `--drop`・`--dist-confirmed`） |
| 3 | 拒んだ——**台帳は作っていない**（書式の誤り・回すものが 0 件・指紋の不一致・台帳が既に在る・`LINES` に無い線の項目や値・同じ項目の線が 2 行・`マージ = 関門を通ればマージ` の無い `--dist-confirmed`） |
| 4 | 判定できなかった（`gh` が失敗した・本文が読めない・`ledger.py` が失敗した・`ledger.py` の `LINES` を読めない・git の外（`apply`））。**「回すものなし」とは答えていない** |

## 何を守り、何を守らないか

守る:

- **`#番号` で始まらないチェックリストの行は、`show` に読み飛ばした行として出す**——黙って飛ばすと、`# ` の書き忘れで
  回すはずの課題が台帳から落ちたことに、確かめる側が気づけない。
- **引用の中のチェックリストの行は台帳に入れず、読み飛ばした行として出す**——引用した他人の一覧を回さず、黙っても落とさない。
- **`(depends: …)` の中身が `#番号` のカンマ区切りでなければ拒む。**
- **依存の書き方らしい語（`depend`・`依存`）が `(depends: …)` の外にあれば拒む**——書き損じた依存を黙って落とさない。
- **題に `#番号` があれば拒む**——`(blocked by #12)` のような別の書き方の依存を、題として黙って落とさない。
- **コードフェンスの中のチェックリストは読まない**——書式の例を貼った本文で、例の Issue を回さない。
  **閉じは開きと同じ文字・同じ長さ以上で見る**——違う印で閉じたと読むと、例を読み、本物を落とす。
- **開きの幅＋3 より深い印では閉じない**——フェンスの中にインデントして貼った例の印で閉じたと読むと、例を読む。
- **インデントのタブは 4 桁の区切りまで数える**——タブを 1 桁と数えると、タブで字下げした例の印で閉じたと読む。
- **インデントは空白とタブだけで数える**——全角の空白などで字下げした行をフェンスの開き・閉じと読まない（#760）。
- **閉じの印の後ろに空白とタブ以外の文字（全角の空白など）がある行では閉じない**——閉じたと読むと、例を読み、本物を落とす（#760）。
- **行は改行でだけ分ける**——`\x0b`・`\x0c` などの後ろを別の行（閉じの印）と読まない（#760）。
- **先頭の BOM を 1 つ外して読む**——1 行目のチェックリストの行を落とさない（#760）。
- **`` ` `` の印の後ろに `` ` `` がある行をフェンスの開きと読まない**——インラインコードを開きと読むと、見える行を落とし、隠れた行を読む。
- **閉じていないコードフェンスは拒む**——閉じ忘れの後ろの行を、黙って全部落とさない。
- **HTML コメントの中のチェックリストは読まない**——Issue の画面に見えない行を、確かめさせずに回さない。
- **インラインコードの中の `<!--` をコメントの開きと読まない**——画面に見える行を、後ろの `-->` まで黙って落とさない。
- **開いたコメントの `-->` は、インラインコードの形でも閉じと読む**——コメントの中に code span は無いので、伏せると閉じを見落とし、後ろの見える行を落とす。
- **行の途中で同じ行に閉じない `<!--` をコメントの開きと読まない**——画面では文字のまま見える（次の項目で段落が切れる）。
- **本文の終わりまで閉じない行頭の `<!--` は拒む**——閉じ忘れの後ろの行を、黙って全部落とさない。
- **同じ番号が 2 行あれば拒む。**
- **一覧に無い依存先・自己依存・未チェックの間の循環を拒む**——どれも、その Issue が永遠に着手できない台帳になる。
- **`[x]` の行への依存は満たされたものとして外す**——依存先が済んでいるのに着手できない台帳にしない。
- **台帳には依存先が先に来る順で足す**——`ledger.py add` は台帳に無い依存先を拒む。
- **`apply` は本文を取り直し、指紋が `show` と同じときだけ台帳を作る**——確かめた後の書き換えを台帳に入れない。
- **台帳が既に在れば作り直さず、親 Issue にあって台帳に無い Issue を名指しする**——再開は台帳から行う。
- **`apply` の途中で `ledger.py` が失敗したら、この実行で作った台帳を消す**——半端な台帳を正として再開させない。
- **`LINES` に無い線の項目・値を拒む**——誤記を既定に倒して黙らせず、確かめる場面で直させる。
- **同じ項目の線が 2 行あれば拒む**——どちらを確かめたのかが分からない。
- **`本番反映` の線は台帳に入れず、無視した行として出す**——広げられない線を、黙って落としたように見せない。
- **`cruise:` を含むが線の形でない行は、読み飛ばした行として出す**——書き損じた線を黙って落とさない。
- **指紋に線を含める**——確かめた後に線だけを書き換えても、台帳を作らない。
- **書いていない `周の途中の課題` は、他の項目と違う説明で出す**（起動時に訊く・既定は外に出す・`.claude/dev-loop.md` は効かない）
  ——他の項目と同じ「台帳に残さない」を見せると、確かめる場面の説明が既定と食い違う（#464）。
- **書いていない `周の途中の課題` の説明は、既定の値（外に出す）と、そのとき直すべき課題がこの cruise では回らないことを先に言う**
  ——利用者は `台帳に足して直す` が既定だと思って書かずに起動し、途中で気づいて確かめ直した（#1914）。
- **書いていない `マージ前の判断` も、他の項目と違う説明で出す**（`--absent` の新規の起動でマージの線が効けば起動時に訊く・答えが無ければ止まる・`.claude/dev-loop.md` は効かない・`--absent` の周だけ。#919）
  ——他の項目の説明は `.claude/dev-loop.md` の宣言に倒れると読めるが、この線には宣言が無い（#829）。
- **`apply` は確かめた線を台帳に残す**——各周が台帳から読む。
- **`--unattended` の既定は、本文に行の無い線だけに書く**——親 Issue に書いた線を既定で上書きしない（#2014）。
- **`--drop` で外した項目の既定は書かない**——起動の確かめで外した答えを、黙って既定に戻さない。
- **`show --unattended` は 3 つの既定（自律マージ・起こし直し・周の途中の課題）を全部出す**——利用者が知らない既定で離れない。
- **マージが効かない・判定できないリポジトリでは `自律マージ` の既定を書かず、理由を出す**——必須のレビューを待つ PR の前で、マージに進めると思ったまま止まらせない。
- **無料プランの非公開リポジトリの 403（HTTP 403 で本文が `Upgrade to GitHub Pro or make this repository public …`）は「保護なし」と読み、`自律マージ` の既定を書く**——この形の 403 は
  ルールセットもブランチの保護も置けないという応答で、必須のレビューもマージキューも無い（#2082）。**文言に頼る判定**——確かめた日: 2026-12-21（#2082 の Issue 本文に記録された、#2014 の実機確認＝無料プランの非公開リポジトリでの応答。この周では本物には当てていない）。応答の形は、
  stderr が `gh: Upgrade to GitHub Pro or make this repository public to enable this feature. (HTTP 403)`（本文の `message` も同じ）。GitHub が文言を変えれば「判定できなかった」に戻る（書かない側）。
- **ほかの 403・失敗は今までどおり判定できないとして `自律マージ` の既定を書かない**——文言が違う 403（権限・レート制限）は読み替えない。
  ブランチの保護の必須のレビューを取る先の 403 も読み替えない（保護があるという応答のあとなので、保護なしとは言えない）。
- **`apply --unattended` は `起こし直し` の答えを台帳の隣のファイルに残す**（名前を `.json` で終えない——`merge-pr.py` は `cruise-*.json` を台帳として読む）——起動口が保険と待ちを決める。
- **`--unattended` の無い `apply` は、前の台帳が残した答えのファイルを消す**——起動口は在れば読むので、台帳を消して対話の形で作り直した親に前の `外す` が効かない。
- **台帳が既に在れば、本文の線が台帳の確かめた線と違うことも名指しする**——台帳は変えない（確かめ直すのは利用者）。
- **チェックリストの行が 1 本も無いことと、全部チェック済みのことを分けて言う**——前者は親 Issue でない Issue（1 件なら `/dev-loop:dev-loop`）。
- **`show` は、本文の 1 行目が spec-loop の印の子 Issue を名指しし、`仕様の穴` の線が効くかを本文の線の値で分けて添える**——起動時の確認で、
  線が効かないまま穴に当たれば止まる子を、利用者が確かめる前に見せる（#470）。
- **子 Issue の本文を取れなければ、その子を「判定できなかった」と名指しして続ける**——黙って「spec-loop から来ていない」に数えない。`show` は止めない。

守らない:

- **一覧に無いが閉じている依存先**——`gh` で状態を引かない。済んだ依存先は `[x]` の行として書く。
- **台帳を作った後の親 Issue の変更**——台帳に足すのは `ledger.py add`（`apply` は名指しするだけ）。
- **親 Issue のチェックボックスの更新**——読むだけで、本文を書き換えない。
- **一覧の Issue が開いているか・在るか**——各周の手順 1（`gh issue view`）で見る。
- **本物の `gh` の出力の形**——テストは `--body-file` と偽の `gh` で当てる。
- **起動の後のブランチの保護の変更と、必須のレビュー・マージキューのほかの規則**（署名・直線の履歴・デプロイ）——各周の `merge-pr.py` が止める。
  ルールセットの bypass（管理者が通れる）も見ない——無人の周は bypass で通さない。
- **本文から消した線**——台帳の確かめた線と比べるのは、本文にある項目だけ（消した項目は名指ししない）。
- **線が `.claude/dev-loop.md` の宣言とどう重なるか**——読み順は dev-loop の `references/absent-lines.md` が決める。
  本文に `仕様の穴` の線が無いとき、spec-loop から来た子に効くかは「本文の線が無い」として言い、宣言の値は読まない。
- **子 Issue の本文の 2 行目より後の印・`[x]` の子**——印は 1 行目だけを見る。済んだ子は回さないので取らない。
"""

import argparse
import datetime
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_REJECTED = 3
EXIT_UNKNOWN = 4

LEDGER = Path(__file__).resolve().parents[2] / "dev-loop" / "scripts" / "ledger.py"
# spec-loop の scaffold が作った Issue の本文の 1 行目の印（dev-loop の references/spec-gap.md）と、それにも効く `仕様の穴` の値（#470）
HANDOFF = "<!-- spec-loop-handoff: v"
SPEC_GAP_KEY = "仕様の穴"
SPEC_GAP_ALL = "推奨で決めて起票（spec-loop の Issue を含む）"
# show が「書いていない」項目に添える説明（項目ごとに違うものだけ名指しし、残りは None の文）
UNWRITTEN = {
    None: "台帳に残さない。各周の読み方は absent-lines.md の「cruise で確かめた線」",
    "周の途中の課題": "既定: 外に出す——直すべき課題は台帳に足さず、この cruise では回らない（起票の候補として PR コメントに残る）。新規の起動で 1 度だけ訊き、答えは台帳に残って既定より効く（再開では台帳の値を見る）。.claude/dev-loop.md の行は効かない。意味は found-lines.md",
    "マージ前の判断": "--absent の新規の起動でマージの線が効けば、起動時に 1 度だけ訊く。答えが無ければ台帳に残さず、止まる。.claude/dev-loop.md の行は効かない。--absent の周だけに効く。意味は absent-lines.md",
}
# 無人の既定（起動口の確かめ。#2014）——--drop の名前ごとに書く線。起こし直しは線ではない（台帳の隣のファイル）
UNATTENDED = {
    "自律マージ": {"マージ": "関門を通ればマージ", "マージ前の判断": "推奨で決めて起票（後退・未達を含む）"},
    "起こし直し": {},
    "周の途中の課題": {"周の途中の課題": "台帳に足して直す"},
}
UNATTENDED_TEXT = {
    "自律マージ": "関門を通った周をマージし、マージの前の判断は推奨で決めて起票する",
    "起こし直し": "利用上限で止まったら外側のループが解除の時刻まで待ち、再開の保険（launchd・30 分おき）を張る"
                  "（解除が遠い・週の上限・費用の上限では止まって知らせる）",
    "周の途中の課題": "周の途中の課題とフォローアップの Issue を台帳に足して回す（足すのは 10 件まで・後続の後続は利用者の判断待ち）",
}
RESTART = "起こし直し"
DIST_MARK = "、配布を見せて確かめた）"
CHECK_RE = re.compile(r"^\s*(?P<quote>(?:>\s*)+)?(?:[-*+]|[0-9]+[.)])\s+\[(?P<mark>[ xX])\]\s*(?P<rest>.*)$")
ITEM_RE = re.compile(r"^#([0-9]+)(?![0-9A-Za-z_])(.*)$")
DEPS_RE = re.compile(r"\(depends:([^)]*)\)")
DEP_LIST_RE = re.compile(r"^#[0-9]+(\s*,\s*#[0-9]+)*$")
SUSPECT_RE = re.compile(r"depend|依存", re.IGNORECASE)
LINE_RE = re.compile(r"^\s*cruise:\s*(?P<key>[^=]*?)\s*=\s*(?P<value>.*?)\s*$")
MENTION_RE = re.compile(r"cruise:", re.IGNORECASE)
FORBIDDEN = "本番反映"
REF_RE = re.compile(r"#[0-9]+")
FENCE_RE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
NEWLINE = re.compile(r"\r\n|\r|\n")
CODE_RE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")


class Refused(Exception):
    """拒んだ（台帳は作っていない）。"""


class Unknown(Exception):
    """判定できなかった。"""


def visible(line, in_comment):
    """HTML コメントを除いた行の残りと、行末でコメントの中にいるかを返す（GitHub の画面に合わせる）。
    行頭の `<!--` は `-->` を含む行まで続く（その行の残りも読まない）。行の途中の `<!--` は同じ行で閉じるときだけ
    コメントで、閉じなければ文字のまま。インラインコードの中の `<!--` は開きと見ないが、開いた後の `-->` は
    インラインコードの形でも閉じと読む（コメントの中に code span は無い）。"""
    masked = CODE_RE.sub(lambda m: " " * len(m.group(0)), line)
    if in_comment:
        return "", line.find("-->") < 0
    out, pos = "", 0
    while True:
        start = masked.find("<!--", pos)
        if start < 0:
            return out + line[pos:], False
        after = start + 4
        if line.startswith(">", after) or line.startswith("->", after):
            end = after + (1 if line[after] == ">" else 2)
        else:
            close = line.find("-->", after)
            if close < 0:
                if line[:start].strip() == "":
                    return out, True
                return out + line[pos:], False
            end = close + 3
        out, pos = out + line[pos:start], end


def width(indent):
    """インデントの幅（タブは 4 桁の区切りまで）。"""
    return len(indent.expandtabs(4))


def opens(line):
    """`line` がフェンスを開くなら (印, インデントの幅) を、開かなければ None を返す。
    `` ` `` の印の後ろに `` ` `` があればインラインコードで、フェンスではない（CommonMark）。"""
    m = FENCE_RE.match(line)
    if not m or (m.group("fence")[0] == "`" and "`" in m.group("info")):
        return None
    return m.group("fence"), width(m.group("indent"))


def closes(line, fence, indent):
    """`line` が `fence`（開いたフェンスの印）を閉じるか——同じ文字で、同じ長さ以上で、後ろに空白とタブしか無く
    （全角の空白などがあれば閉じない）、インデントが開きの幅＋3 まで（それより深い印はフェンスの中身）。"""
    m = FENCE_RE.match(line)
    return bool(m) and m.group("fence")[0] == fence[0] and len(m.group("fence")) >= len(fence) \
        and not m.group("info").strip(" \t") and width(m.group("indent")) <= indent + 3


def lines_table(ledger_script):
    """`ledger.py` の `LINES`（線の項目と値）。写しを作らないために読み込む。"""
    try:
        spec = importlib.util.spec_from_file_location("cruise_ledger", ledger_script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.LINES
    except Exception as exc:  # 読めない理由は問わない——判定できなかった
        raise Unknown(f"ledger.py の LINES を読めなかった: {exc}") from exc


def visible_lines(body):
    """本文のうち、コードフェンスと HTML コメントの外の行を (行番号, コメントを外した残り) で出す。先頭の BOM は 1 つだけ外す。
    行は改行（`\n`・`\r\n`・`\r`）でだけ分ける（`str.splitlines` は `\x0b`・`\x0c` などでも分ける）。開きの行は元の行で見る。
    閉じていないフェンス・行頭のコメントは、出し終えたあとで拒む（`Refused`）。
    **フェンスの読み方は `run-serial.py`・dev-loop の `check-unattended-env.py` と同じ試料で突き合わせる**（リポジトリの
    `scripts/test-fence-copies.py`）。違うのは次の 4 つ:
    開きの字下げを数えない（リストの中のフェンス）・閉じの深さを開きの幅から数える・
    行の途中で同じ行に閉じない `<!--` を文字と読む——この 3 つはチェックリストの行が段落を切るので意図して違える。
    4 つ目、行頭のコメントを閉じる行の `-->` の後ろを読まない——GitHub の描画と合わない形がある（`-->` の後ろの文字は見え、
    そこで開き直した `<!--` は後ろを隠す。3 つ目の、行頭のコメントを閉じた後ろで開き直した `<!--` も同じ）。後続の Issue で直す。"""
    fence, in_comment = None, False
    for lineno, line in enumerate(NEWLINE.split(body.removeprefix("\ufeff")), 1):
        if fence:
            if closes(line, fence, indent):
                fence = None
            continue
        opened = None if in_comment else opens(line)
        if opened:
            (fence, indent), fence_line = opened, lineno
            continue
        was_in_comment = in_comment
        line, in_comment = visible(line, in_comment)
        if in_comment and not was_in_comment:
            comment_line = lineno
        yield lineno, line
    if fence:
        raise Refused(f"{fence_line} 行目のコードフェンス {fence} が閉じていない（後ろの行を読めない）")
    if in_comment:
        raise Refused(f"{comment_line} 行目の <!-- が閉じていない（後ろの行を読めない）")


def parse(body, table):
    """本文から ([{"number", "deps", "title"}]（未チェックだけ・依存先が先）, 読み飛ばした行, 線, 無視した行) を返す。"""
    items, skipped, done = [], [], set()
    lines, ignored = {}, []
    for lineno, line in visible_lines(body):
        decl = LINE_RE.match(line)
        if decl:
            key, value = decl.group("key"), decl.group("value")
            if key == FORBIDDEN:
                ignored.append(f"{lineno} 行目（本番反映は広げられない）: {line.strip()}")
                continue
            if key not in table or value not in table[key]:
                raise Refused(f"{lineno} 行目: 宣言できない線 {key} = {value}（"
                              + "・".join(f"{k}: {' / '.join(v)}" for k, v in table.items()) + "）")
            if key in lines:
                raise Refused(f"{lineno} 行目: 線 {key} が 2 行ある")
            lines[key] = value
            continue
        m = CHECK_RE.match(line)
        if not m:
            if MENTION_RE.search(line):
                skipped.append(f"{lineno} 行目（cruise: の線の形ではない）: {line.strip()}")
            continue
        if m.group("quote"):
            skipped.append(f"{lineno} 行目（引用の中）: {line.strip()}")
            continue
        item = ITEM_RE.match(m.group("rest").strip())
        if not item or int(item.group(1)) == 0:
            skipped.append(f"{lineno} 行目: {line.strip()}")
            continue
        number, rest = int(item.group(1)), item.group(2)
        found = DEPS_RE.findall(rest)
        if len(found) > 1:
            raise Refused(f"{lineno} 行目: (depends: …) が 2 つある")
        deps = []
        if found:
            text = found[0].strip()
            if not DEP_LIST_RE.match(text):
                raise Refused(f"{lineno} 行目: (depends: …) の中身が #番号 のカンマ区切りでない: {text}")
            deps = [int(d) for d in re.findall(r"[0-9]+", text)]
        outside = DEPS_RE.sub("", rest)
        if SUSPECT_RE.search(outside):
            raise Refused(f"{lineno} 行目: 依存の書き方らしい語が (depends: #番号) の外にある: {line.strip()}")
        if REF_RE.search(outside):
            raise Refused(f"{lineno} 行目: 題に #番号 がある（依存なら (depends: #番号) で書き、そうでなければ # を外す）: "
                          f"{line.strip()}")
        if number in done or any(i["number"] == number for i in items):
            raise Refused(f"{lineno} 行目: #{number} が 2 行ある")
        if m.group("mark") in "xX":
            done.add(number)
            continue
        items.append({"number": number, "deps": deps, "title": " ".join(outside.split())})
    if not items:
        if done:
            raise Refused("未チェックの Issue が 0 件（すべて [x]——回すものが無い）")
        raise Refused("回す Issue のチェックリストの行（- [ ] #番号）が 1 本も無い"
                      "（親 Issue でなければ、1 件は /dev-loop:dev-loop <番号> で回す）")
    listed = {i["number"] for i in items}
    for i in items:
        for d in i["deps"]:
            if d == i["number"]:
                raise Refused(f"#{d} が自分に依存している")
            if d not in listed and d not in done:
                raise Refused(f"#{i['number']} の依存先 #{d} が一覧に無い（済んでいるなら [x] の行で書く）")
        i["deps"] = [d for d in dict.fromkeys(i["deps"]) if d in listed]
    return order(items), skipped, lines, ignored


def order(items):
    """依存先が先に来る順（同じ段では本文の順）。未チェックの間の循環は拒む。"""
    placed, out, rest = set(), [], list(items)
    while rest:
        ready = [i for i in rest if all(d in placed for d in i["deps"])]
        if not ready:
            raise Refused("依存が循環している: " + ", ".join(f"#{i['number']}" for i in rest))
        for i in ready:
            placed.add(i["number"])
            out.append(i)
        rest = [i for i in rest if i["number"] not in placed]
    return out


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest(items, lines):
    raw = json.dumps([[[i["number"], i["deps"], i["title"]] for i in items], sorted(lines.items())],
                     ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def read_body(parent, body_file, cwd):
    if body_file:
        try:
            return Path(body_file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise Unknown(f"本文を読めなかった: {exc}") from exc
    try:
        proc = subprocess.run(["gh", "issue", "view", str(parent), "--json", "body", "-q", ".body"],
                              cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise Unknown(f"gh を起動できなかった: {exc}") from exc
    if proc.returncode != 0:
        raise Unknown(f"gh issue view #{parent} が失敗した: {proc.stderr.strip()}")
    return proc.stdout


def ledger(ledger_script, cwd, *args):
    try:
        proc = subprocess.run([sys.executable, str(ledger_script), *args],
                              cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise Unknown(f"ledger.py を起動できなかった: {exc}") from exc
    return proc


def child_origin(number, cwd):
    """子 Issue の本文の 1 行目が spec-loop の印か。取れなければ理由の文字列を返す（黙って False にしない）。"""
    try:
        proc = subprocess.run(["gh", "issue", "view", str(number), "--json", "body", "-q", ".body"],
                              cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:
        return f"gh を起動できなかった: {exc}"
    if proc.returncode != 0:
        return proc.stderr.strip() or f"gh issue view #{number} が {proc.returncode} で終わった"
    first = NEWLINE.split(proc.stdout.removeprefix("\ufeff"), maxsplit=1)[0].strip()
    return first.startswith(HANDOFF)


def show_origins(items, lines, cwd):
    """spec-loop から来た子 Issue を名指しし、`仕様の穴` の線が効くかを本文の線の値で添える。"""
    found, unknown = [], []
    for i in items:
        got = child_origin(i["number"], cwd)
        if got is True:
            found.append(f"#{i['number']}")
        elif got is not False:
            unknown.append(f"#{i['number']}（{got}）")
    print("spec-loop から来た Issue（本文の 1 行目が <!-- spec-loop-handoff: v）:")
    if not found:
        print("  無い")
    elif lines.get(SPEC_GAP_KEY) == SPEC_GAP_ALL:
        print(f"  {', '.join(found)}——{SPEC_GAP_KEY} の線が効く"
              "（周の中で実装に当たった穴だけ。Red テストと食い違う穴・既にした回答を変える穴・内部の表に載る判断・"
              "指紋の不一致・周の途中の課題の穴では止まる）")
    else:
        print(f"  {', '.join(found)}——{SPEC_GAP_KEY} の線は効かない（値が {SPEC_GAP_ALL} でなければ、穴に当たれば止まる）")
    for line in unknown:
        print(f"  判定できなかった: {line}")


PLAN_403 = "HTTP 403（無料プランの機能制限）"
PLAN_403_MESSAGE = "Upgrade to GitHub Pro or make this repository public"


def gh_api(path, cwd):
    """(状態, JSON)。状態は "ok"・"404"・`PLAN_403`・理由の文字列（判定できなかった）。

    `PLAN_403` は、無料プランの非公開リポジトリが機能（ルールセット・ブランチの保護）を持てないときの 403
    （HTTP 403 で本文が `Upgrade to GitHub Pro or make this repository public …`。#2082）だけ。ほかの 403 は理由の文字列。"""
    try:
        proc = subprocess.run(["gh", "api", path], cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:
        return f"gh を起動できなかった: {exc}", None
    if proc.returncode != 0:
        if "HTTP 404" in proc.stderr or '"status":"404"' in proc.stdout.replace(" ", ""):
            try:
                body = json.loads(proc.stdout)
            except ValueError:
                body = None
            return "404", body
        if "HTTP 403" in proc.stderr and PLAN_403_MESSAGE in proc.stderr + proc.stdout:
            return PLAN_403, None
        return f"gh api {path} が {proc.returncode} で終わった: {proc.stderr.strip()}", None
    try:
        return "ok", json.loads(proc.stdout)
    except ValueError:
        return f"gh api {path} の応答を読めなかった", None


def count_of(value):
    """承認の人数。数でなければ 0（真偽値も 0）。"""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def merge_block(cwd):
    """既定のブランチでマージが効かない理由（効くなら None）。判定できなければその理由（効かないと読む）。"""
    state, repo = gh_api("repos/{owner}/{repo}", cwd)
    branch = repo.get("default_branch") if state == "ok" and isinstance(repo, dict) else None
    if not isinstance(branch, str) or not branch:
        return f"判定できなかった（既定のブランチ: {state if state != 'ok' else '応答に default_branch が無い'}）"
    state, rules = gh_api(f"repos/{{owner}}/{{repo}}/rules/branches/{branch}", cwd)
    if state == PLAN_403:
        rules = []  # 無料プランの非公開リポジトリはルールセットを置けない（#2082）——規則は無い
    elif state != "ok" or not isinstance(rules, list):
        return f"判定できなかった（ルールセット: {state if state != 'ok' else '応答が一覧でない'}）"
    for rule in rules:
        kind = rule.get("type") if isinstance(rule, dict) else None
        params = rule.get("parameters") if isinstance(rule, dict) else None
        if kind == "merge_queue":
            return f"{branch} のルールセットがマージキューを使う（gh pr merge がその場でマージしない）"
        if kind == "pull_request" and isinstance(params, dict) and count_of(params.get("required_approving_review_count")) > 0:
            return f"{branch} のルールセットが承認 {count_of(params['required_approving_review_count'])} 人のレビューを求める"
    state, info = gh_api(f"repos/{{owner}}/{{repo}}/branches/{branch}", cwd)
    if state == PLAN_403:
        return None  # 同上——ブランチの保護も置けない
    if state != "ok" or not isinstance(info, dict):
        return f"判定できなかった（ブランチ: {state if state != 'ok' else '応答が読めない'}）"
    if not info.get("protected"):
        return None
    state, reviews = gh_api(f"repos/{{owner}}/{{repo}}/branches/{branch}/protection/required_pull_request_reviews", cwd)
    message = reviews.get("message") if state == "404" and isinstance(reviews, dict) else None
    if isinstance(message, str) and ("not enabled" in message or "not protected" in message):
        return None  # 保護はあるが必須のレビューが無い（管理者でなければ 404 の Not Found になり、判定できない）
    if state != "ok" or not isinstance(reviews, dict):
        return f"判定できなかった（ブランチの保護の必須のレビュー: {state if state != 'ok' else '応答が読めない'}）"
    count = count_of(reviews.get("required_approving_review_count"))
    if count > 0:
        return f"{branch} のブランチの保護が承認 {count} 人のレビューを求める"
    return None


def unattended(lines, drop, blocked):
    """(足す線, 項目ごとの見せる行)。本文に行のある線は足さない。外した項目・マージが効かないときの自律マージも足さない。"""
    add, shown = {}, []
    for name, values in UNATTENDED.items():
        written = [k for k in values if k in lines]
        if name in drop:
            shown.append(f"{name}: 外した" + (f"（親 Issue の行 {', '.join(f'{k} = {lines[k]}' for k in written)} はそのまま）" if written else ""))
            continue
        if name == "自律マージ" and blocked and len(written) < len(values):
            shown.append(f"{name}: このリポジトリではマージが効かない（{blocked}）——既定を書かず、止まる線に落とす"
                         + (f"（親 Issue の行 {', '.join(f'{k} = {lines[k]}' for k in written)} はそのまま）" if written else ""))
            continue
        if name == "自律マージ" and "マージ" in lines and lines["マージ"] != "関門を通ればマージ":
            shown.append(f"{name}: 親 Issue の行 マージ = {lines['マージ']} に従う（マージしないので、マージ前の判断の既定も書かない）")
            continue
        rest = {k: v for k, v in values.items() if k not in lines}
        add.update(rest)
        note = "".join(f"・{k} = {lines[k]}（親 Issue の行に従う）" for k in written)
        body = "・".join(f"{k} = {v}" for k, v in rest.items())
        shown.append(f"{name}: {UNATTENDED_TEXT[name]}" + (f"（{body}）" if body else "") + note)
    if blocked and lines.get("マージ") == "関門を通ればマージ":
        shown.append(f"注意: 親 Issue の行はマージを許すが、このリポジトリではマージが効かない（{blocked}）——各周はマージの手前で止まりうる")
    return add, shown


def cmd_show(items, skipped, lines, ignored, table, cwd=None, unattended_mode=False):
    for i in items:
        deps = ", ".join(f"#{d}" for d in i["deps"]) or "-"
        print(f"#{i['number']}\t依存: {deps}\t{i['title']}")
    if skipped:
        print("読み飛ばした行（#番号 で始まらない）:")
        for line in skipped:
            print(f"  {line}")
    print("線（cruise: の行）:")
    covered = {k for values in UNATTENDED.values() for k in values} if unattended_mode else set()
    for key in table:
        if key in lines:
            print(f"  {key} = {lines[key]}")
        elif key in covered:
            print(f"  {key}: 書いていない（無人の既定が効く——下の「無人の既定」）")
        else:
            print(f"  {key}: 書いていない（{UNWRITTEN.get(key, UNWRITTEN[None])}）")
    for line in ignored:
        print(f"  無視した行: {line}")
    if unattended_mode:
        _, shown = unattended(lines, set(), merge_block(cwd))
        print("無人の既定（起動口の確かめ。書いていない線だけに効く。外すなら apply の --drop に項目の名前）:")
        for line in shown:
            print(f"  {line}")
    show_origins(items, lines, cwd)
    print(f"指紋: {digest(items, lines)}")


def cmd_apply(items, lines, parent, expected, ledger_script, cwd, unattended_mode=False, drop=(), dist=False):
    if digest(items, lines) != expected:
        raise Refused(f"指紋が違う（show の後に本文が変わったか、別の親 Issue）: {digest(items, lines)} ≠ {expected}")
    name = f"issue-{parent}"
    proc = ledger(ledger_script, cwd, "path", name)
    if proc.returncode != 0:
        raise Unknown(f"台帳の場所を決められなかった: {proc.stderr.strip()}")
    path = Path(proc.stdout.strip())
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            have = {i["number"] for i in data["issues"]}
            confirmed = data.get("lines", {}).get("values", {})
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise Unknown(f"既に在る台帳を読めなかった: {exc}") from exc
        missing = [f"#{i['number']}" for i in items if i["number"] not in have]
        note = f"親 Issue にあって台帳に無い: {', '.join(missing)}" if missing else "親 Issue の Issue はすべて台帳に在る"
        differ = [f"{k} = {v}（台帳: {confirmed.get(k, '無い')}）" for k, v in lines.items() if confirmed.get(k) != v]
        if differ:
            note += f"。本文の線が台帳の確かめた線と違う（台帳は変えていない）: {', '.join(differ)}"
        raise Refused(f"台帳が既に在る（再開は ledger.py show {name}）: {path}。{note}")
    proc = ledger(ledger_script, cwd, "init", name)
    if proc.returncode != 0:
        raise Unknown(f"ledger.py init が失敗した: {proc.stderr.strip()}")
    for i in items:
        args = ["add", name, str(i["number"]), "--deps", ",".join(map(str, i["deps"]))]
        if i["title"]:
            args.append(f"--title={i['title']}")  # 題が - で始まっても値として渡す
        proc = ledger(ledger_script, cwd, *args)
        if proc.returncode != 0:
            path.unlink(missing_ok=True)
            raise Unknown(f"ledger.py add #{i['number']} が失敗したので、作った台帳を消した: {proc.stderr.strip()}")
    shown = []
    written = dict(lines)
    sources = [f"利用者の確認（親 Issue #{parent} の cruise: の行・指紋 {expected}）"] if lines else []
    if unattended_mode:
        add, shown = unattended(lines, set(drop), merge_block(cwd))
        written.update(add)
        if add:
            sources.append(f"利用者の確認（起動口の無人の既定・{now()}）")
    if dist:
        if written.get("マージ") != "関門を通ればマージ":
            path.unlink(missing_ok=True)
            raise Refused("--dist-confirmed なのに台帳の線に マージ = 関門を通ればマージ が無い（作った台帳を消した）")
        sources[-1] = sources[-1][:-1] + DIST_MARK
    if written:
        proc = ledger(ledger_script, cwd, "lines", name, *(f"{k}={v}" for k, v in written.items()),
                      f"--source={'＋'.join(sources)}")
        if proc.returncode != 0:
            path.unlink(missing_ok=True)
            raise Unknown(f"ledger.py lines が失敗したので、作った台帳を消した: {proc.stderr.strip()}")
    choice = path.with_name(f"cruise-issue-{parent}-launch.choice")
    try:
        if unattended_mode:
            choice.write_text(f"{RESTART}={'外す' if RESTART in drop else '既定'}\n", encoding="utf-8")
        else:  # 前の台帳の答えを、新しい台帳に効かせない（起動口は在れば読む）
            choice.unlink(missing_ok=True)
    except OSError as exc:
        path.unlink(missing_ok=True)
        raise Unknown(f"選んだことを書けなかった・前の答えを消せなかったので、作った台帳を消した: {choice}: {exc}") from exc
    print(f"台帳を作った: {path}（{len(items)} 件）")
    print("線: " + (", ".join(f"{k} = {v}" for k, v in written.items()) or "本文に無い（台帳に残していない）"))
    for line in shown:
        print(f"無人の既定: {line}")
    print(f"続きは: ledger.py show {name}")


def build_parser():
    p = argparse.ArgumentParser(description="親 Issue の一覧から台帳を作る")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("show", "apply"):
        s = sub.add_parser(name)
        s.add_argument("parent", type=int)
        s.add_argument("--body-file")
        s.add_argument("--unattended", action="store_true")
        if name == "apply":
            s.add_argument("--digest", required=True)
            s.add_argument("--drop", action="append", default=[])
            s.add_argument("--dist-confirmed", action="store_true")
    return p


def main(argv=None, cwd=None, ledger_script=LEDGER):
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    if args.parent <= 0:
        print("引数が違う: 親 Issue の番号は正の整数", file=sys.stderr)
        return EXIT_USAGE
    drop = [d.strip() for v in getattr(args, "drop", []) for d in v.split(",") if d.strip()]
    unknown = [d for d in drop if d not in UNATTENDED]
    if unknown or (drop and not args.unattended) or (getattr(args, "dist_confirmed", False) and not args.unattended):
        print(f"引数が違う: --drop・--dist-confirmed は --unattended と一緒に、--drop は {' / '.join(UNATTENDED)}"
              + (f"（受け取った: {', '.join(unknown)}）" if unknown else ""), file=sys.stderr)
        return EXIT_USAGE
    try:
        table = lines_table(ledger_script)
        items, skipped, lines, ignored = parse(read_body(args.parent, args.body_file, cwd), table)
        if args.cmd == "show":
            cmd_show(items, skipped, lines, ignored, table, cwd, args.unattended)
        else:
            cmd_apply(items, lines, args.parent, args.digest, ledger_script, cwd, args.unattended, drop,
                      args.dist_confirmed)
    except Refused as exc:
        print(f"拒んだ（台帳は作っていない）: {exc}", file=sys.stderr)
        return EXIT_REJECTED
    except Unknown as exc:
        print(f"判定できなかった: {exc}", file=sys.stderr)
        return EXIT_UNKNOWN
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
