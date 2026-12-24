# ガードの挙動を別の OS で測る

> 読むとき: worktree 隔離のガードの挙動を測るとき。

### ガードの挙動を別の OS で測る

worktree 隔離セッションのガードについて、**#122 の前半で「他の harness 版」、後半で
「他の OS（Linux・コンテナ）」を測った**。手順と結果は
[#122](https://github.com/hdknr/claude-code-setup/issues/122) を正とする（ここに再掲しない）。

```bash
docker build -f scripts/measure-guard-os.Dockerfile -t guard-probe:2.1.278 \
  --build-arg CLAUDE_VERSION=2.1.278 scripts/   # 像を作る（1 度だけ）
bash scripts/measure-guard-os.sh <出力先>          # Linux（コンテナ）
bash scripts/measure-guard-os.sh --host <出力先>   # macOS（このホスト）
python3 scripts/test-collect-guard-rejections.py  # 収集側のテスト
```

**認証はマウントでは渡らない**——`~/.claude` も `~/.claude.json` も
マウントしたうえで `Not logged in` になる（**macOS の資格情報は Keychain にあり、
ファイルとして存在しない**）。**`claude setup-token` の長期トークンを
`CLAUDE_CODE_OAUTH_TOKEN` で渡す。**

**拒否 0 件は「拒否されなかった」ではない。** 測定が成立していない場合も同じ 0 件が出るので、
**通るはずの形（陽性対照）が通ることを併せて見る**。スクリプトは
**出力先が空でなければ断り**（回し直しで二重計上するため）、
**0 件なら非ゼロで終わる**。

**この比較が main/sidechain の構成で交絡していないかは、あとから測った**（#159）——
**両 OS とも拒否はすべて main-chain で、sidechain は皆無だった**ので、
**#122 の比較の解釈に条件は付かない**。**内訳と、確かめていないことの範囲は
[#159](https://github.com/hdknr/claude-code-setup/issues/159) を正とする**（ここに再掲しない）。
**測り直しは要らなかった**——**出力先を残しておけば、あとから別の切り口で数え直せる**
（コンテナ側は `PROBE_COPY_TRANSCRIPTS=1` が持ち出した記録、ホスト側は `--cwd-prefix`）。
**scratchpad に置くと消える**ので、残す気があるならリポジトリの外の安定した場所を指すこと。

**Windows と実機 Linux では測っていない。** **#122 は閉じた**（2026-09-21）——
**題（「測る手段が無い」）は両軸とも成り立たなくなり、残る 2 件に寄りかかっている主張が
1 つも無い**（`references/guard-rejections.md` が「OS に依らないと読んではならない」
「測ったのはコンテナ」「Windows は測っていない」を必須の印つきで持っている）。
**実機で問題が起きたら、その時点で起票する。**
