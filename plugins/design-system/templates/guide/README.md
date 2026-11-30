# デザインシステムの雛形

組織のシステム構築ガイドの文書のリポジトリに、デザインシステムを置いて始めるための雛形です。
デザインシステムは、見た目と振る舞いのルール（トークン・部品・部品の仕様・パターン・規則）を表で持ち、
Q&A 表・レビュー会・承認・版の決め方（spec-loop）で育てます。

写した元: {{写した元}}

この雛形は [hdknr/claude-code-setup](https://github.com/hdknr/claude-code-setup) の design-system のプラグインが持つ原本の写しです。
写しを手で直さないでください——直すのは原本で、写し直して届けます。

## 非公開のリポジトリで始める

デザインシステムには社内の規則やデザインツールの URL が入るので、雛形から作るリポジトリは非公開を既定にします。

1. この雛形の GitHub の頁で **Use this template** → **Create a new repository** を選びます。
2. Visibility で **Private** を選んで作ります。
3. 作ったリポジトリを手元に clone します。

雛形の CI（`.github/workflows/check.yml`）は検査だけをして、サイトをどこにもデプロイしません。

## 中身

```text
CLAUDE.md                         # 正本のディレクトリ（design-system）を spec-loop に伝える
README.md
mkdocs.yml                        # ガイドのサイト（MkDocs）。デプロイはしない
docs/                             # ガイドの文書
hooks/design_system_pages.py      # デザインシステムの頁をサイトに差し込むフック
design-system/v1/                 # デザインシステムの正本（spec-loop の版のディレクトリ）
  shared/qa.csv                   #   共有の Q&A 表
  spec/qa-dev.csv                 #   内部の Q&A 表
  requirements/design/            #   設定・表・散文
spec-profile/example-ds/          # 生成物——案件が読む索引
tokens/example-ds.tokens.json     # 生成物——DTCG のトークン
kit/                              # 生成物——描画キット
scripts/check-guide.py            # 雛形の CI が呼ぶ検査
```

表の例（トークン・部品 2 つ・パターン 2 つ・規則 5 つ）と Q&A 表の例が入っています。案件に合わせて書き直してください。

## 始め方

1. **名前を決める**——`design-system/v1/requirements/design/settings.csv` の `名前`（英小文字・数字・`-`）と `表示名` を変えます。
   名前は案件が名指す名前で、最初のリリースの後は変えません。変えたら、古い `spec-profile/example-ds/` と `tokens/example-ds.tokens.json` を消してから生成物を作り直します。
2. **表を書く**——`design-system/v1/requirements/design/data/` の CSV を表計算の道具で書きます。列の決まりは design-system の `references/tree.md` にあります。
   決めたことの根拠は `shared/qa.csv` の Q&A の番号で書きます。
3. **道具を入れる**——Claude Code を使うなら、プラグインを入れます:

   ```text
   /plugin marketplace add hdknr/claude-code-setup
   /plugin install spec-loop@claude-code-setup
   /plugin install design-system@claude-code-setup
   ```

   Claude Code を使わない人は、claude-code-setup を clone して、下のスクリプトを直接呼べます（Python 3 と git だけで動きます）。
4. **検査して生成物を作る**:

   ```bash
   python3 <claude-code-setup>/plugins/design-system/scripts/check-design-system.py design-system
   python3 <claude-code-setup>/plugins/design-system/scripts/build-outputs.py design-system
   python3 scripts/check-guide.py <claude-code-setup>
   ```

   生成物（`spec-profile/`・`tokens/`・`kit/`）は表と一緒にコミットします。
5. **レビューして承認する**——Claude Code では `/design-system:review` で判定役に突かせ、spec-loop の req-loop でレビュー会を回します。
6. **リリースする**——2 つの承認を取ってから `release-v1` のタグを付けます。案件はこのタグで名指します。

## 案件から使う

案件の screen-spec の設定（`requirements/screens/settings.csv`）に、このリポジトリとデザインシステムの名前とタグを書きます:

```text
デザインシステム,<持ち主>/<このリポジトリ> example-ds release-v1
```

手元の clone の場所は、案件の `CLAUDE.md` に `外部の profile の clone: <持ち主>/<このリポジトリ> <パス>` の行で書きます。

## サイト

`pip install mkdocs-material` の後に `mkdocs serve` で手元に開けます（MkDocs 1.6.1・Material 9.7.1 で確かめた形です）（design-system のプラグインが入っていれば、デザインシステムの頁が差し込まれます）。
`mkdocs gh-deploy` では既定でデザインシステムの頁を差し込みません。サイトを公開するかは、リポジトリの持ち主が選んでください。
