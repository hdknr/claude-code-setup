---
name: cmux
description: "cmux のブラウザペインで GitHub Issue/PR を開く。番号だけなら Issue を表示、-w は PR を表示して worktree で gh pr checkout、-r はさらに gh pr diff でレビューを始める。-n は先に新しいターミナルタブを作る。cmux の中で Issue/PR を見たい・PR をローカルでレビューしたいときに使う。引数: [-n] [-w|-r] <number>"
---

# cmux スキル

<!-- skill-version: 1.2.0 -->
> **このスキルの版: 1.2.0**（プラグイン `cmux`）。
> 手元で読まれている版がリポジトリの最新より古いなら、
> `/plugin marketplace update` → `/plugin update cmux@claude-code-setup` の順に実行し、
> Claude Code を再起動する（[#63](https://github.com/hdknr/claude-code-setup/issues/63)）。

cmux のブラウザペインで GitHub Issue/PR を開き、worktree でレビューを行うスキル。

**呼び出し形**: プラグインとして入れた場合は `/cmux:cmux`（プラグイン提供のスキルは常に
プラグイン名で名前空間化される）。マニフェスト（`.claude-plugin/`）を持たない素のスキルとして
skills ディレクトリに置いた場合は `/cmux`（`~/.claude/skills/cmux/` なら全プロジェクト、
`<プロジェクト>/.claude/skills/cmux/` ならそのプロジェクトだけ）。
以下の本文は短い方の `/cmux` で表記する。

## `-n` フラグ — 新しいターミナルタブで開く

`-n` が指定された場合、処理の **最初に** 現在のペインに新しいターミナルタブ（サーフェス）を、
現在のディレクトリを作業ディレクトリにして作成する。非ゼロなら終了する:

```bash
cmux new-surface --working-directory "$(pwd)"
```

- **cd を送らない**（`cmux send "cd …"` を使わない）——送った文字列はシェルが解釈するので、
  **空白や単引用符を含むパスで壊れる**。`--working-directory` はシェルを通らない。
- **作ったサーフェスの ref を取り出して後から操作する形にしない**——取り出し方が版に依る
  （cmux 0.65.1 の `new-surface --json` は `surface_ref` を返し、`surface_id`・`ref` は無い）。
  取り損ねた空の ref で `send` すると、行き先が新しいタブではなくなる。

以降の処理（ブラウザ、worktree 等）を続ける。

## ブラウザペインの開き方（共通手順）

すべてのモードで URL をブラウザに表示する際は、**対象の GitHub URL を表示しているブラウザサーフェス** があれば再利用し、なければ新規作成する:

- **一致は「完全一致、または直後が `/` `#` `?`」に限る**——部分一致にすると
  `/issues/19` を開くときに `/issues/194` のサーフェスを再利用して上書きする。
- **完全一致のサーフェスを先に探し、無いときだけ下位ページ（直後が `/` `#` `?`）のサーフェスを使う**——
  先頭から順に取ると、`/pull/12/files` のサーフェスが手前にあるだけで、`/pull/12` のサーフェスがあっても
  `/pull/12/files` のほうを上書きする。
- **`list-panels` がブラウザサーフェスの `url` を返さない版がある**（cmux 0.65.1 で実測）。
  そのときは `cmux --json browser --surface <ref> url` で 1 枚ずつ取る——取らないと一致が
  1 度も起きず、開くたびにサーフェスが増える。
- **1 行目の `TARGET_URL=` を各モードの指示どおりに置き換え、ブロック全体を 1 回の Bash 呼び出しで流す。**
  呼び出しを分けるとシェル変数が消え、`BROWSER_SURFACE` が空になって毎回サーフェスが増える。
  `TARGET_URL` が空のまま探すと、URL を取れなかったサーフェス（空文字列）と一致して上書きするので、
  2 行目で `https://` で始まらない URL を拒否する。

URL は文字列に埋め込まず引数で渡す。`python3` は `-I` で起動する——無いと、カレントディレクトリ
（レビュー対象のリポジトリ）に置かれた `json.py`・`subprocess.py` が import されて走る:

```bash
TARGET_URL="<各モードで決める URL>"
case "$TARGET_URL" in https://*) ;; *) echo "URL を決められない: $TARGET_URL" >&2; exit 1 ;; esac
BROWSER_SURFACE=$(cmux --json list-panels 2>/dev/null | python3 -I -c "
import sys, json, subprocess
target = sys.argv[1]
data = json.load(sys.stdin)
def url_of(s):
    if s.get('url'):
        return s['url']
    try:
        out = subprocess.run(['cmux', '--json', 'browser', '--surface', s['ref'], 'url'],
                             capture_output=True, text=True, timeout=10).stdout
        return json.loads(out).get('url') or ''
    except Exception:
        return ''
urls = [(s, url_of(s)) for s in data.get('surfaces', []) if s.get('type') == 'browser']
hit = [s for s, u in urls if u == target] or \
      [s for s, u in urls if u.startswith(target) and u[len(target)] in '/#?']
if hit:
    print(hit[0]['ref'])
" "$TARGET_URL" 2>/dev/null || echo "")
if [ -n "$BROWSER_SURFACE" ]; then
    cmux browser --surface "$BROWSER_SURFACE" navigate "$TARGET_URL"
else
    cmux browser open-split "$TARGET_URL"
fi
```

## 使い方

### `/cmux <number>` — Issue モード

1. 「ブラウザペインの開き方」の共通手順を、1 行目を次に置き換えて流す
   （URL は `gh` に訊く。リモート URL を自分で組み立てると、`ssh://` 形式や
   GitHub Enterprise のリモートで URL が壊れる）:
   ```bash
   TARGET_URL=$(gh issue view <number> --json url -q .url)
   ```
   **`/issues/<number>` を自分で組み立てない**——PR の番号だと GitHub が `/pull/<number>` に
   転送するので、サーフェスの URL と一致せず、呼ぶたびにサーフェスが増える。`gh issue view` は
   PR の番号には `/pull/<number>` を返す。
   `gh issue view` が失敗する（存在しない番号・リポジトリの外）と `TARGET_URL` が空になり、
   共通手順の 2 行目（`https://` で始まるか）で止まる。

### `/cmux -w <number>` — PR worktree モード

1. `gh pr view <number>` で PR であることを確認する。PR でなければエラーメッセージを表示して終了。
2. 「ブラウザペインの開き方」の共通手順を、1 行目を次に置き換えて流す
   （`gh pr view` が失敗すると `TARGET_URL` が空になり、共通手順の 2 行目で止まる）:
   ```bash
   TARGET_URL=$(gh pr view <number> --json url -q '.url')
   ```
3. `EnterWorktree` ツールで worktree を作成する。
4. worktree 内で以下を実行:
   ```bash
   gh pr checkout <number>
   ```

### `/cmux -r <number>` — PR レビューモード

1. `gh pr view <number>` で PR であることを確認する。PR でなければエラーメッセージを表示して終了。
2. 「ブラウザペインの開き方」の共通手順を、1 行目を次に置き換えて流す
   （`gh pr view` が失敗すると `TARGET_URL` が空になり、共通手順の 2 行目で止まる）:
   ```bash
   TARGET_URL=$(gh pr view <number> --json url -q '.url')
   ```
3. worktree 内でなければ `EnterWorktree` ツールで worktree を作成する。
4. worktree 内で以下を実行:
   ```bash
   gh pr checkout <number>
   ```
5. PR のコード差分をレビューする。**差分や関連するコードを丸ごと表示しない**——表示したものは、以降ずっと文脈に残る。
   1. 差分をファイルに落とし、ファイルごとの追加・削除の行数で規模を見る
      （`<差分>` は、リポジトリの外の一時ファイルの絶対パスに置き換える）:
      ```bash
      gh pr diff <number> > <差分>
      git -C / apply --numstat <差分>
      ```
      **`-C /` を外さない**——リポジトリのサブディレクトリから走らせると、その外のファイルを黙って落とす。
      `gh pr diff` が失敗したら（300 ファイルを超える PR では失敗する）、落としたファイルは空か途中までなので使わない。
      PR のベースと head のコミット（1 行目の出力の 2 つ）の差分を取り直し、規模も見直す:
      ```bash
      gh pr view <number> --json baseRefOid,headRefOid -q '.baseRefOid + " " + .headRefOid'
      git fetch origin <baseRefOid>
      git diff <baseRefOid>...<headRefOid> > <差分>
      git -C / apply --numstat <差分>
      ```
      **`...`（3 点）で取る**——2 点だと、ベース側で進んだ変更が PR の変更に混ざる。
      **コミットをブランチ名や `HEAD` に置き換えない**——fork の clone や別のブランチにいるツリーでは無関係な変更が混ざり、マージ済みの PR では空になることがある。
      この `git diff` が失敗したら、PR の head がこのリポジトリに無い（手順 4 の checkout ができていない）ので、レビューを進めずに止まって伝える。
   2. 中心のファイル（振る舞いを変えるコード）から、`<差分>` の必要な範囲だけを読む。テスト・文書・生成物は後に回し、
      変更の主張を確かめるのに要る範囲だけを読む。変わっていないコードも、丸ごとではなく該当する関数や行の範囲で読む。
   3. **絞るのは表示で、探す範囲ではない。** この変更に合わせて直すべきなのに差分に出ていない箇所（呼び出し元・同じ決め打ち・
      手順書や文書の記述）は、差分に無いファイルも含めてリポジトリ全体を検索し、当たった場所の一覧だけを表示する。
   4. 追加と削除の合計が 1,000 行以上で、検索の一覧だけでは結論が出ず、いくつものファイルを読む調査
      （別リポジトリとの照合など）は、サブエージェントに分ける。調べるだけでファイルを変えないことと、
      結論と `ファイル:行` だけを返すことを指示する。1,000 行未満なら分けない——サブエージェントにも起動の費用がある。
   5. 指摘の根拠になるコードは、サブエージェントの報告だけで済ませず、該当箇所を自分で読んで確かめる。
   6. 読まずに残したファイルがあれば、レビューの結果にその名前を書く。
