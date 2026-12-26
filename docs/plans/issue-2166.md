# Issue #2166: cmux・orca の `-r` が、PR でないツリーを読んでレビューしないようにする

- 利用者が居る周。直す線: `既定`（出所: 手順 3 の回答・2026-12-26）。
- dev-loop は 3.8.0 で回している（読み込まれた版。#2144 の実走と重なるので更新していない）。
- 版: cmux 1.2.0 → 1.2.1、orca 1.1.0 → 1.1.1（不具合の修正なので patch）。

## 変更範囲

触る:

- `plugins/cmux/skills/cmux/SKILL.md` — `-w`・`-r` の手順 4、`-r` の手順 1・2・5 と版
- `plugins/orca/skills/orca/SKILL.md` — `-w` の手順 4、`-r` の手順 1・2・4・5 と版
- `plugins/cmux/.claude-plugin/plugin.json` — 版
- `plugins/orca/.claude-plugin/plugin.json` — 版
- `.claude-plugin/marketplace.json` — 版
- `docs/plans/issue-2166.md` — この計画

触らない:

- cmux の手順 3（worktree の中なら作らない。#2155 の残課題 CR2-4）
- `description`・README・公開ページ。挙動の要約は変更後も正しい。

依存の追加・更新: なし
仕様の振る舞い: 該当なし（spec-loop の正本は無い）
形式検査のモデル: なし
生成物: なし（§8.2 の生成ブロックは dev-loop の `SKILL.md` から作る。`check-all.py` で確かめる）
プロパティテスト: なし（散文の手順だけで、入力の空間を持つコードが無い）
差分テスト: なし（振る舞いを変える周である）
デプロイ経路: main へのマージで Pages の再ビルドとプラグインの配布
周の大きさ: 同じ確認を 2 箇所（cmux・orca）に書く。分けない理由: 2 つのスキルは単体で配られ、片方から他方を指せない。
増減: 確認を足した分は、`-r` の手順 1・2 を「`-w` と同じ」にし、重複した説明を削って打ち消した（毎回読む文を増やさない決まり。cmux 6,021 → 6,015 字、orca 11,170 → 11,144 字）。

## 受入基準

| # | 不変条件 | 破りうる経路と確かめ方 |
| --- | --- | --- |
| 1 | cmux の `-r`・`-w` で `gh pr checkout` が失敗したら、先へ進まずに止まって伝える | ブランチが消えた PR・別の worktree で checkout 済み → 部分 clone で実際に失敗させ、手順だけを渡したエージェントが止まるかを見る |
| 2 | 部分 clone で `HEAD` が PR の head と違うとき、orca・cmux とも手順 5 に進まない | checkout の失敗／成功したが手元のブランチが PR より進んでいる／値が取れない → 同上 |
| 3 | `HEAD` が PR の head と同じなら、今までどおり手順 5 に進む（orca の手順 3 で「同じ」だった場合を含む） | 手順を読む・実際の PR で値を比べる |
| 4 | 削った説明で、`-r` の手順 1・2 の振る舞いが変わらない | `-w` の 1・2 と、変更前の `-r` の 1・2 を比べる |
| 5 | 版が 3 種類の箇所で揃い、毎回読む文が増えず、歯止めが緑 | `check-all.py`・PR の CI |

掛け算: 基準 1・2 × cmux・orca。orca の checkout の失敗で止まることは変更前からある。

測っていないこと: 実物の cmux・Orca の中での通しの `-r`（ブラウザ操作を含む）。確かめるのは手順 4・5 だけを取り出した形である。

## 確かめ

- 部分 clone（`--filter=blob:none`）で PR #2157（head のブランチは削除済み）: `gh pr checkout` は `couldn't find remote ref` で終了コード 1、`HEAD` は main のまま。
  その状態でも `git diff <baseRefOid>...<headRefOid>` は終了コード 0・6 ファイル。変更前の手順では、ここで止まらない。

## 関門の進捗（再開点）

- ブランチ: `issue/2166-checkout-guard`
- worktree: `.claude/worktrees/issue-2166`
- 起点と base: `origin/main` = `4d49ccadcae1c2f46a371a2ce9846b02def6fdbb`

```dev-loop-gates
周の base: 4d49ccadcae1c2f46a371a2ce9846b02def6fdbb
```

## 既知の限界・決着済みの論点

- 手順は散文なので、モデルが従うことは保証できない。確かめるのは「手順だけを渡したエージェントが止まる」ところまで。

- この周の起票: 0 件
