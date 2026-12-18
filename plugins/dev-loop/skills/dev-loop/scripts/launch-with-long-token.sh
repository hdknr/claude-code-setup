#!/bin/bash
# 長期トークン（`claude setup-token`）で claude を起動する起動口（#584）。
#
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh [claude の引数 ...]
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --store-token   # 入れる・入れ替える
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --status        # 入っているか（と、先に使われる認証が環境にあるか）
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --check         # 起動の前の点検（claude を起動しない）
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --cruise <親 Issue> [--absent] [オプション …]   # 確かめた後、切り離した外側のループで回す（#2013）
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --switch <親 Issue> [--absent|--interactive] [ループの引数 …]   # アカウントを替えて cruise を起こし直す（#1982・#2013）
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --account <名前> [上のどれか]
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --install-launcher [置く場所]   # 版を含まない短い起動口を置く
#     bash <このスキルの base ディレクトリ>/scripts/launch-with-long-token.sh --session-start-hook          # プラグインの SessionStart のフックが呼ぶ（#1718）
#
# --cruise <親 Issue> [--absent] [--interactive|--status|--tick|--timer-remove] [--no-timer] [--interval <分>] [ループの引数 …] [-- claude の引数 …]:
#   置いた起動口 dev-loop-cruise <親 Issue> … が渡す形（#2013）。同梱の ../../cruise/scripts/cruise-start.py に、このスクリプトの絶対パスと --account を添えてそのまま渡す（exec）。
#   **ここではキーチェーンを読まない**——既定は、台帳が無ければ対話の claude で起動時の問いを確かめ（このスクリプトの既定の起動を呼ぶ）、
#   外側のループ（outer-loop.py）を端末から切り離して起こし、再開の保険（launchd のジョブ）を張る。ループが起こす claude ごとに、このスクリプトの既定の起動がトークンを読む。
#   --interactive は今の対話の形（claude "/dev-loop:cruise <親>"）。判定・ロック・保険・終了コードは cruise-start.py の docstring を正とする。
# --switch <親 Issue> [--absent|--interactive] [ループの引数 …]: 利用上限で止まった cruise を、別のアカウント（--account）の長期トークンで起こし直す（#1982）。手順の原本は
#   https://hdknr.github.io/claude-code-setup/usage/switch-account/ を正とする。順に:
#   1. 同梱の ../../cruise/scripts/switch-check.py で、同じ親の cruise がほかで動いていないか（ps に見えるか）を見る——見えれば名指して止まる（7）。
#      進行中の行の worktree に残った背景の検査は名指すだけで先へ進む。**どちらも止めない**（止めるかは利用者が決める）。判定できなければ止まる（4）。
#   2. トークンを読む——**起動のときの登録には進まない**（対話の端末でも）。macOS でない・security が無い・先に使われる認証が環境にある・
#      項目が無い・読めない・値が空なら、起こさずに止まる（6）。入れるのは --store-token。
#   3. 既定（--absent も）は、cruise-start.py --switch に渡して切り離した外側のループで起こし直す（exec。#2013）——同じ親のループがロックを持っていれば 7、
#      台帳が無ければ 3、再開の保険（launchd のジョブ）は新しいアカウントで張り直す（ループの引数を何も置かずに切り替え、前のループを --no-timer で起こしていれば張らない——#2049）。ループの引数はそのまま渡す
#      （置かなければ前のループの記録から引き継ぐ。細部は cruise-start.py の docstring の --switch を正とする）。
#      --interactive なら cruise-start.py <親> --interactive に渡す——張ってある保険を外し、今の形の claude "/dev-loop:cruise <親>" を --account の項目のトークンで起こす。
# --check: 起動したときに見るもの——macOS か・security があるか・キーチェーンの項目が在るか（値は読まない。-w を付けない）・
#   先に使われる認証（ANTHROPIC_AUTH_TOKEN・ANTHROPIC_API_KEY）が環境に無いか・Claude Code のセッションの中か・起動口 dev-loop-cruise が PATH にあるか——を、
#   claude を起動せずに全部見て、止まる理由を一覧で出す（#1718）。先に使われる認証は**名前だけ**出し（値・長さ・先頭の文字は出さない）、
#   シェルの設定ファイル（~/.zshrc・~/.zprofile・~/.zshenv・~/.bashrc・~/.bash_profile・~/.profile）でその名前を export・代入している行を**ファイルと行番号だけ**出す
#   （行の中身は出さない——値が書いてありうる）。見つからなければ「ほかの場所」と出す。
# --session-start-hook: dev-loop プラグインの SessionStart のフック（plugins/dev-loop/hooks/hooks.json）が呼ぶ。~/.local/bin/dev-loop-cruise が無ければ置き、
#   置いたときだけ知らせる（置いた場所・PATH・先に使われる認証の点検）。在れば何もしない（前の形の起動口なら、書き直さずに 1 行知らせる）。
#   置いた起動口でないファイル・シンボリックリンクは上書きせず 1 行知らせる。**キーチェーンに触れない。どの分岐も 0 で終わる**（セッションを止めない）。
#   **環境変数 DEV_LOOP_LAUNCHER_HOOK=off なら何もしない**（無効にする方法）。macOS でなければ何もしない（起動口の先がキーチェーンを読むため）。
#
# **1 本のコマンドで足りる**（#1287）: キーチェーンに項目が無くても、**対話の端末（標準入力が端末）で、Claude Code のセッションの外なら、
#   --store-token と同じ入力を求めて登録し、そのまま起動する**。別の端末で --store-token を先に打つ必要は無い。
#   非対話（claude -p を起こす外側のループなど）・セッションの中では、今までどおり止まる。
#   `claude setup-token` はブラウザの認証なので自動化しない——別のタブで走らせ、表示されたトークンを入力に貼る。
# --install-launcher [置く場所]: 版を含まない起動口 dev-loop-cruise を置く（既定は ~/.local/bin。置いたものは呼ぶたびに、
#   入っている dev-loop プラグインの最新の版のこのスクリプトを探して呼ぶ——プラグインを更新しても、打つコマンドは変わらない）。
#   使い方（形 4。#2013）: dev-loop-cruise <親 Issue> [--absent] [オプション …]（= このスクリプトに --cruise <親 Issue> … を渡す——確かめた後、切り離した外側のループで回す）・
#   dev-loop-cruise <親 Issue> --interactive（今の対話の形）・dev-loop-cruise <親 Issue> --status|--timer-remove|--stop・
#   dev-loop-cruise [--account <名前>] --store-token|--status|--check・dev-loop-cruise [--account <名前>] --switch <親 Issue> [--absent|--interactive]（#1982）。**--account は最初に置く**。
#   置いた起動口でないファイルが同じ名前で在れば（切れたシンボリックリンクも）、上書きせず止まる（2）。
#   **最初の引数（--account の後ろ）が番号なら --cruise に渡す。番号でも --store-token・--status・--check・--switch でもなければ止まる（2）**。--install-launcher は --account と一緒には使わない（実行時に渡す）。
#
# --account <名前>: アカウントごとに別の項目（サービス名 claude-long-token-<名前>）を使う。名前は英数字で始め、英数字と . _ -（`-` で始まる名前は断る）。**--account は最初に置く**——ほかの位置（`--account=…` の形も）にあれば止まる（2）。--store-token・--status の後ろに引数があっても止まる（2）。
#   週の上限に近いアカウントから別のアカウントに切り替えて起動し直すため（利用者の指示 2026-10-29。
#   切り替えるのは利用者で、cruise は切り替えない）。付けなければ claude-long-token。
#
# macOS のキーチェーン（サービス名 claude-long-token）からトークンを読み、
# CLAUDE_CODE_OAUTH_TOKEN に入れて claude を起動する（引数はそのまま渡す——
# `… launch-with-long-token.sh "/dev-loop:cruise 474 --absent"` で cruise から始められる）。
# **この端末で起動する claude だけに効かせる**——.zshrc・.env・リポジトリに置かない。
# 入れ方と、確かめていないことは公開ページを正とする:
# https://hdknr.github.io/claude-code-setup/usage/cruise-long-lived-token/
#
# なぜ要るか: 対話ログイン（/login）の OAuth のアクセストークンは 8 時間で切れ、
# 更新に失敗すると不在の cruise が 401 で止まる（#584 で Mac Studio を測った）。
#
# --store-token: キーチェーンに入れる（在れば入れ替える。security add-generic-password -U … -w）。
#   **値は security のプロンプトに貼らせ、引数・表示・このスクリプトの変数に載せない**
#   （man security: 「-w を最後に置くと prompt される（recommended）」）。**Claude Code のセッションの中で走らせない**——
#   Claude Code の外（別のタブでよい）で `claude setup-token` を走らせ、表示されたトークンをそのプロンプトに貼る。
#   **起動のときの登録（上の 1 本のコマンド）も同じ入力で、同じ守りを掛ける。**
#   コメントに入れた日時（UTC）を残す——**トークンの発行日・期限ではない**（期限は手元からは読めない）。
# --status: 項目が在るかと、入れた日時（コメント）を出す。値は読まない（-w を付けない）。
#   加えて、先に使われる認証が環境にあれば、名前と unset の案内と設定ファイルの手がかり（--check と同じ）を出す（#1718）。
#
# 守る:
#   - **トークンが読めなければ、claude を起動せずに理由を出して止まる**——対話ログインのまま起動すると、
#     気づかないまま 8 時間で止まる状態に戻る。項目が無い・値が空・security が無い・macOS でない。
#     **項目が無い（44）とほかの理由で読めない（ロック・拒否）を分けて言う**——後者は入れ直しても直らない
#   - **長期トークンより先に使われる認証が環境にあれば止まる**——ANTHROPIC_AUTH_TOKEN は
#     CLAUDE_CODE_OAUTH_TOKEN より先に使われ、承認済みの ANTHROPIC_API_KEY は OAuth より先に使われる
#     （Claude Code 2.1.312 の本体の文字列で読んだ。版が変われば変わりうる）
#   - **トークンを出力に出さない**——表示・ログ・引数（ps に出る）に載せない。環境変数で渡す
#   - 環境に別の CLAUDE_CODE_OAUTH_TOKEN が既にあっても、キーチェーンの値で上書きする
#   - **--store-token を Claude Code のセッションの中（CLAUDECODE=1）では走らせない**——止まる（2）
#   - **起動のときの登録に進むのは、項目が無い（44）・標準入力が端末・Claude Code のセッションの外の 3 つが揃うときだけ**——
#     ほかの読めない理由（ロック・拒否）では進まない（入れ直しても直らない）。登録が失敗したら起動せずに止まる（2）
#   - **--install-launcher は、置いた起動口でないファイルを上書きしない**（2）。トークンには触れない
#   - **--check・--status はトークンの値を読まず（-w を付けない）、claude を起動しない**
#   - **先に使われる認証は名前だけを出す**——値・長さ・先頭の文字を出さない。設定ファイルの手がかりはファイルと行番号だけ（行の中身を出さない）
#   - **--status は、項目が在っても先に使われる認証が環境にあれば 3**（項目が無い・読めないは 2 のまま）
#   - **--check は PATH の起動口が前の形（--check を渡さない）なら ✓ と言わず、置き直しを言う**（止まる理由には数えない）
#   - **--check の終了コードは、起動したときに最初に止まる理由のもの**（起動の順: macOS・security → 先に使われる認証（3）→ キーチェーン（2））。無ければ 0
#   - **起動口を置いたとき（--install-launcher・フック）は、先に使われる認証と PATH の点検を出す**——キーチェーンは見ない（置く操作はトークンに触れない）
#   - **--switch は、同じ親の cruise が ps に見えれば起こさない（7）**——自分と祖先は数えない。動いているもの・残った背景の検査を止めない（名指すだけ）
#   - **--switch は起動のときの登録に進まない**——トークンが無い・読めない・空・先に使われる認証が環境にある・macOS でないなら起こさない（6）
#   - **--switch の後ろは親 Issue の番号、--absent・--interactive は 1 つずつで一緒には置けない**（ほかは 2）。確かめた後は、--interactive なら cruise-start.py <親> --interactive に、
#     そのほかは cruise-start.py --switch に渡す（どちらもトークンを環境に残さない——起こす claude ごとに読む）
#   - **--cruise はキーチェーンを読まず、cruise-start.py に --launcher（このスクリプトの絶対パス）と --account を添えて渡すだけ**
#   - **--session-start-hook はキーチェーンに触れず、どの分岐も 0 で終わる**。置いた起動口でないファイル・シンボリックリンクを上書きしない（--install-launcher と同じ守り）。
#     在る起動口は書き直さない。DEV_LOOP_LAUNCHER_HOOK=off・macOS でないなら何も書かず何も出さない
#
# 守らない:
#   - トークンが有効か（期限切れ・取り消し）——起動してみるまで分からない。切れていれば起動した claude が 401 を出す
#   - 起動のときの登録の入力が、画面に出ないこと・Ctrl-C で途中で止めたときの項目の状態（--store-token と同じ security のプロンプト）
#   - 置いた起動口の PATH——置く場所が PATH に無ければ、その旨を出すだけ
#   - 長期トークンで cruise のどの機能が動くか——公開ページの測る表
#   - 起動したセッションの Bash の環境にトークンが見えること——Claude Code 2.1.316 は起動時の CLAUDE_CODE_OAUTH_TOKEN を
#     Bash の環境から外す。長期トークンで起動したかは /status か check-unattended-env.py の「認証」で見る（env で見ない）
#   - security のプロンプトが入力を画面に出さないこと——man に書いていない。試していない
#   - macOS 以外のキーチェーン
#   - 先に使われる認証が、挙げた設定ファイルの外（direnv・launchd・ターミナルの設定・source した別のファイル）で入っていること——「ほかの場所」と出すだけ。
#     設定ファイルの手がかりは行の形（export・declare -x・typeset -x・代入）で当てるので、条件つき・関数の中の行も当たり、別名で入れる形は当たらない
#   - プラグインのフックが本物の Claude Code で発火すること・フックの出力が画面にどう出るか——フックの登録の形（hooks.json）はテストが見るが、
#     発火は公開ページの「確かめていないこと」を正とする
#   - --switch が ps に見えない cruise（対話の claude を起こしてから /dev-loop:cruise を打ったセッション）・ほかの利用者の同じ番号の cruise を見分けること（switch-check.py の docstring）
#   - --check の「この端末で起動すれば登録に進む」は、--check を走らせた端末（標準入力）と同じ形で起動したときの見込み
#
# 終了コード: 起動したら claude の終了コード（exec するので claude そのもの）。起動しなかったら
#   2: トークンが読めない（項目が無い（security の 44。登録に進めない形のとき）・ほかの理由で読めない・値が空・security が無い・macOS でない）・
#      起動のときの登録が失敗した。--status で項目が無い・読めない。--account の名前が不正・最初に無い。
#      --install-launcher が置けない（名前が使われている・引数が不正・書けない）。--check・--status・--store-token の後ろに引数がある
#   3: 長期トークンより先に使われる認証が環境にある（起動・--status で項目が在るとき・--check で最初に止まる理由のとき）
#   --check は起動したときに最初に止まる理由の終了コード（無ければ 0）。--session-start-hook は常に 0
#   --store-token は security の終了コード
#   --switch: 2 引数が違う・4 同じ親の cruise が動いているかを判定できない・6 トークンが使えない（上の 2 の理由）・7 同じ親の cruise がほかで動いている。
#     起こしたら cruise-start.py の終了コード（切り離して起こしたら 0。--interactive は起こした claude の終了コード）
#   --cruise: cruise-start.py の終了コード（docstring の表）

# 受け継いだ xtrace（SHELLOPTS・BASH_ENV の set -x）でトークンを標準エラーに出さない
set +x
SERVICE="claude-long-token"
ACCT=""
ACCT_ARGS=()
if [ "$1" = "--account" ]; then
    # 文字列全体で照合する（grep は行ごとなので、改行を含む名前を通してしまう）
    if ! [[ "$2" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
        echo "launch-with-long-token: --account の名前は英数字で始め、英数字と . _ - だけ（受け取った: '$2'）" >&2
        exit 2
    fi
    SERVICE="claude-long-token-$2"
    ACCT="--account $2 "
    ACCT_ARGS=(--account "$2")
    shift 2
fi
for arg in "$@"; do
    if [ "$arg" = "--account" ] || [ "${arg#--account=}" != "$arg" ]; then
        # 先頭でないと黙って既定の項目を使う（--store-token なら既定の項目を上書きする）ので、止める
        echo "launch-with-long-token: --account は最初に置く（例: --account work --store-token）" >&2
        exit 2
    fi
done
PAGE="https://hdknr.github.io/claude-code-setup/usage/cruise-long-lived-token/"
SWITCH_PAGE="https://hdknr.github.io/claude-code-setup/usage/switch-account/"
LAUNCHER_MARK="# launch-with-long-token.sh --install-launcher が置いた起動口"
# 起動口の中のこの行で、番号を --cruise に渡し --check・--switch を受け渡す形かを見分ける（フックは前の形を書き直さず、知らせるだけ。#1718・#1982・#2013）
LAUNCHER_FORM="# 起動口の形: 4"
# 変数の直後に ASCII でない文字（全角の括弧・ダッシュ）を続けるときは ${名前} で囲む——UTF-8 のロケールの bash は、名前の後ろの先頭バイトを名前に巻き込み、展開が空になる（#1718）
# 長期トークンより先に使われる認証（起動のときの検査は下の for の行。--check・--status・置いたときの点検はこの一覧）
AUTH_NAMES="ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY"
RC_FILES=".zshrc .zprofile .zshenv .bashrc .bash_profile .profile"

# 設定ファイルで name を export・代入している行を、ファイルと行番号だけで出す（行の中身は出さない——値が書いてありうる）
rc_hints() {
    local name=$1 f path n line found=0
    local re="^[[:space:]]*((export|declare[[:space:]]+-x|typeset[[:space:]]+-x)[[:space:]]+)?${name}="
    local re2="^[[:space:]]*export[[:space:]]+([A-Za-z_][A-Za-z0-9_]*[[:space:]]+)*${name}([[:space:]]|;|$)"
    for f in $RC_FILES; do
        path="$HOME/$f"
        [ -f "$path" ] && [ -r "$path" ] || continue
        n=0
        while IFS= read -r line || [ -n "$line" ]; do
            n=$((n + 1))
            if [[ "$line" =~ $re ]] || [[ "$line" =~ $re2 ]]; then
                echo "      手がかり: $path:$n"
                found=1
            fi
        done <"$path"
    done
    if [ "$found" -eq 0 ]; then
        echo "      手がかり: よく置く設定ファイル（~/.zshrc・~/.zprofile・~/.zshenv・~/.bashrc・~/.bash_profile・~/.profile）には見当たらない——ほかの場所（direnv・launchd・ターミナルの設定など）"
    fi
}
# 先に使われる認証のうち、環境に空でない値があるものの名前だけを AUTH_FOUND に入れる（値は持ち出さない）
auth_in_env() {
    local name
    AUTH_FOUND=""
    for name in $AUTH_NAMES; do
        if [ -n "${!name}" ]; then
            AUTH_FOUND="$AUTH_FOUND $name"
        fi
    done
    AUTH_FOUND="${AUTH_FOUND# }"
}
auth_report() {
    local name
    for name in $AUTH_FOUND; do
        echo "  ✗ $name が環境にある——起動すると止まる（3）。長期トークンより先に使われうる。この端末で unset $name してから起動する（値は出さない）"
        rc_hints "$name"
    done
}
path_note() {
    case ":$PATH:" in
    *":$1:"*) ;;
    *) echo "  $1 は PATH に無い——.zshrc などで PATH に足すか、$1/dev-loop-cruise を絶対パスで呼ぶ" ;;
    esac
}
# 起動口を置いたときの点検（--install-launcher・フック）。キーチェーンは見ない——置く操作はトークンに触れない
install_summary() {
    auth_in_env
    if [ -n "$AUTH_FOUND" ]; then
        echo "  点検: ${AUTH_FOUND// /・} が環境にある——このままでは起動すると止まる（3）。詳しくは dev-loop-cruise --check（キーチェーンは見ていない）"
    else
        echo "  点検: 先に使われる認証は環境に無い（キーチェーンは見ていない——dev-loop-cruise --check で見る）"
    fi
}
# 値は読まない（-w を付けない）。--status と --check が使う
keychain_attrs() {
    attrs=$(security find-generic-password -s "$SERVICE" 2>/dev/null)
    rc=$?
    stored=$(printf '%s\n' "$attrs" | sed -n 's/^ *"icmt"<blob>="\(.*\)"$/\1/p')
}
# 値はコマンド置換で変数に受けるだけ。表示しない（起動と --switch が使う）
read_token() {
    token=$(security find-generic-password -s "$SERVICE" -w 2>/dev/null)
    rc=$?
}
# 置いた起動口でないファイル・シンボリックリンクは上書きしない（2）
install_launcher() {
    local dir=$1
    local target="$dir/dev-loop-cruise"
    if [ -L "$target" ] || { [ -e "$target" ] && ! grep -qF -- "$LAUNCHER_MARK" "$target" 2>/dev/null; }; then
        # シンボリックリンクは、リンク先が起動口でも断る——cat > がリンク先（別の場所）に書く
        echo "launch-with-long-token: $target がシンボリックリンクか、このスクリプトが置いた起動口ではないファイル——上書きしない（置く場所を変えるか、消してから）" >&2
        return 2
    fi
    mkdir -p "$dir" || return 2
    # 引用符つきの here-document——中の $ は置くときに展開せず、起動口が走るときに展開する
    cat >"$target" <<'LAUNCHER_EOF' || return 2
#!/bin/bash
# launch-with-long-token.sh --install-launcher が置いた起動口（書き直すなら --install-launcher を打ち直す）
# 起動口の形: 4（番号は --cruise に渡す・--check・--switch を渡す）
#
#     dev-loop-cruise <親 Issue> [--absent] [オプション …]       # 確かめた後、切り離した外側のループで回す（既定。#2013）
#     dev-loop-cruise <親 Issue> --interactive                   # 今の対話の形（長期トークンで claude "/dev-loop:cruise <親>"）
#     dev-loop-cruise <親 Issue> --status|--timer-remove|--stop  # 状態を見る・保険を外す・ループを止めて保険も外す
#     dev-loop-cruise [--account <名前>] --store-token|--status|--check
#     dev-loop-cruise [--account <名前>] --switch <親 Issue> [--absent|--interactive]   # アカウントを替えて起こし直す
#
# 版を含まない。呼ぶたびに、入っている dev-loop プラグインのいちばん新しい版の launch-with-long-token.sh を探して呼ぶ。
base="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/cache/claude-code-setup/dev-loop"
script=$(ls -d "$base"/*/skills/dev-loop/scripts/launch-with-long-token.sh 2>/dev/null | sort -V | tail -1)
if [ -z "$script" ]; then
    echo "dev-loop-cruise: dev-loop プラグインの launch-with-long-token.sh が見つからない（${base}）" >&2
    exit 2
fi
account=()
if [ "$1" = "--account" ]; then
    if [ $# -lt 2 ]; then
        echo "dev-loop-cruise: --account の後ろに名前を置く" >&2
        exit 2
    fi
    account=(--account "$2")
    shift 2
fi
case "$1" in
--store-token | --status | --check | --switch)
    exec bash "$script" "${account[@]}" "$@"
    ;;
"")
    echo "使い方: dev-loop-cruise [--account <名前>] <親 Issue> [--absent|--interactive|--status|--timer-remove|--stop] ／ dev-loop-cruise [--account <名前>] --store-token|--status|--check ／ dev-loop-cruise [--account <名前>] --switch <親 Issue> [--absent|--interactive]" >&2
    exit 1
    ;;
esac
if ! [[ "$1" =~ ^[0-9]+$ ]]; then
    echo "dev-loop-cruise: 最初の引数は親 Issue の番号（例: dev-loop-cruise 1290。受け取った: '$1'）" >&2
    exit 2
fi
exec bash "$script" "${account[@]}" --cruise "$@"
LAUNCHER_EOF
    chmod +x "$target" || return 2
    return 0
}

if [ "$1" = "--install-launcher" ]; then
    if [ -n "$ACCT" ]; then
        echo "launch-with-long-token: --install-launcher は --account と一緒に使わない（置いた起動口に --account を渡す）" >&2
        exit 2
    fi
    if [ $# -gt 2 ]; then
        echo "launch-with-long-token: --install-launcher の後ろは置く場所 1 つだけ" >&2
        exit 2
    fi
    dir="${2:-$HOME/.local/bin}"
    install_launcher "$dir" || exit 2
    echo "置いた: $dir/dev-loop-cruise"
    path_note "$dir"
    echo "  使い方: dev-loop-cruise <親 Issue>（起動時に確かめた後、端末から切り離した外側のループで回す。今の対話の形は --interactive。トークンを入れるのは dev-loop-cruise --store-token）"
    install_summary
    exit 0
fi

if [ "$1" = "--session-start-hook" ]; then
    # プラグインの SessionStart のフック（#1718）。セッションを止めない——どの分岐も 0 で終わる。キーチェーンに触れない
    if [ "$DEV_LOOP_LAUNCHER_HOOK" = "off" ] || [ "$(uname -s 2>/dev/null)" != "Darwin" ]; then
        exit 0
    fi
    dir="$HOME/.local/bin"
    target="$dir/dev-loop-cruise"
    if [ ! -L "$target" ] && [ -e "$target" ] && grep -qF -- "$LAUNCHER_MARK" "$target" 2>/dev/null; then
        # 在れば何もしない（冪等）。前の形（--check を渡さない）なら、書き直さずに知らせるだけ
        if ! grep -qF -- "$LAUNCHER_FORM" "$target" 2>/dev/null; then
            echo "dev-loop: $target は前の形の起動口（--check か --switch を渡さない）——置き直すなら bash $0 --install-launcher（このフックは書き直さない。止めるなら DEV_LOOP_LAUNCHER_HOOK=off）"
        fi
        exit 0
    fi
    if ! msg=$(install_launcher "$dir" 2>&1); then
        echo "dev-loop: cruise の起動口を置かなかった——${msg#launch-with-long-token: }（このフックを止めるなら DEV_LOOP_LAUNCHER_HOOK=off）"
        exit 0
    fi
    echo "dev-loop: cruise の起動口を置いた: ${target}（使い方: dev-loop-cruise <親 Issue>——確かめた後、切り離した外側のループで回す。置かせないなら DEV_LOOP_LAUNCHER_HOOK=off）"
    path_note "$dir"
    install_summary
    exit 0
fi

if [ "$1" = "--check" ]; then
    if [ $# -gt 1 ]; then
        echo "launch-with-long-token: --check の後ろに引数を置かない（アカウントは最初に --account <名前>）" >&2
        exit 2
    fi
    first=0
    count=0
    # 起動の順（macOS・security → 先に使われる認証 → キーチェーン）に呼ぶ。最初の 1 つの終了コードを返す
    reason() {
        count=$((count + 1))
        if [ "$first" -eq 0 ]; then first=$1; fi
    }
    echo "起動の前の点検（claude は起動しない。トークンの値は読まない）——キーチェーンの項目: $SERVICE"
    platform=ok
    if [ "$(uname -s)" != "Darwin" ]; then
        echo "  ✗ macOS でない（uname: $(uname -s)）——キーチェーンを読めないので止まる（2）"
        platform=ng
        reason 2
    elif ! command -v security >/dev/null 2>&1; then
        echo "  ✗ security コマンドが無い——止まる（2）"
        platform=ng
        reason 2
    else
        echo "  ✓ macOS で、security コマンドがある"
    fi
    auth_in_env
    if [ -n "$AUTH_FOUND" ]; then
        auth_report
        reason 3
    else
        echo "  ✓ 先に使われる認証（${AUTH_NAMES// /・}）は環境に無い"
    fi
    if [ "$platform" = ok ]; then
        keychain_attrs
        if [ "$rc" -eq 0 ]; then
            echo "  ✓ キーチェーンに $SERVICE が在る（入れた記録: ${stored:-無い}——トークンの発行日・期限ではない）"
        elif [ "$rc" -eq 44 ] && [ -t 0 ] && [ "$CLAUDECODE" != "1" ]; then
            echo "  - キーチェーンに $SERVICE が無い——この端末（対話・Claude Code の外）で起動すれば、その場で登録してから起動する（入れるだけなら bash $0 ${ACCT}--store-token）"
        elif [ "$rc" -eq 44 ]; then
            echo "  ✗ キーチェーンに $SERVICE が無い——非対話の起動・Claude Code のセッションの中では登録に進まず止まる（2）。Claude Code の外の端末で bash $0 ${ACCT}--store-token"
            reason 2
        else
            echo "  ✗ キーチェーンの $SERVICE を読めなかった（security の終了コード ${rc}——キーチェーンのロック・アクセスの拒否など）——止まる（2）"
            reason 2
        fi
    fi
    if [ "$CLAUDECODE" = "1" ]; then
        echo "  - Claude Code のセッションの中で点検した——起動は Claude Code の外の端末で行う（ここからは登録・--store-token に進まない）"
    else
        echo "  ✓ Claude Code のセッションの外"
    fi
    launcher=$(command -v dev-loop-cruise 2>/dev/null)
    if [ -n "$launcher" ] && grep -qF -- "$LAUNCHER_MARK" "$launcher" 2>/dev/null && ! grep -qF -- "$LAUNCHER_FORM" "$launcher" 2>/dev/null; then
        # 前の形の起動口は --check か --switch を渡さない（番号でないとして 2 で止まる）
        echo "  - 起動口 dev-loop-cruise が PATH にあるが前の形（${launcher}。--check か --switch を渡さない）——置き直す: bash $0 --install-launcher"
    elif [ -n "$launcher" ]; then
        echo "  ✓ 起動口 dev-loop-cruise が PATH にある（${launcher}）"
    else
        echo "  - 起動口 dev-loop-cruise が PATH に無い（置く: bash $0 --install-launcher。置いた場所が PATH に無ければ足す）"
    fi
    if [ "$count" -eq 0 ]; then
        echo "止まる理由: なし——起動できる見込み（トークンが有効かは起動するまで分からない）"
    else
        echo "止まる理由: $count 件（起動すると終了コード $first で止まる）"
    fi
    exit "$first"
fi

if [ "$1" = "--cruise" ]; then
    # 確かめた後、切り離した外側のループで回す（#2013）。判定・ロック・保険・切り離しは cruise-start.py。キーチェーンはここで読まない
    shift
    case "$0" in
    */*) here="${0%/*}" ;;
    *) here="." ;;
    esac
    here=$(cd "$here" && pwd -P) || exit 2
    exec python3 "$here/../../cruise/scripts/cruise-start.py" --launcher "$here/${0##*/}" "${ACCT_ARGS[@]}" "$@"
fi

stop() {
    code=$1
    shift
    {
        echo "launch-with-long-token: claude を起動しない——$*"
        echo "  手順: $PAGE"
    } >&2
    exit "$code"
}

if [ "$1" = "--switch" ]; then
    # アカウントを替えて cruise を起こし直す（#1982）。止めない・登録に進まない——冒頭のコメントの --switch
    shift
    if ! [[ "$1" =~ ^[1-9][0-9]*$ ]]; then
        echo "launch-with-long-token: --switch の後ろは親 Issue の番号（例: --account work --switch 1290 --absent。受け取った: '$1'）" >&2
        exit 2
    fi
    parent=$1
    shift
    absent=""
    interactive=""
    rest=()
    for arg in "$@"; do
        if [ "$arg" = "--absent" ] && [ -z "$absent" ]; then
            absent=" --absent"
        elif [ "$arg" = "--interactive" ] && [ -z "$interactive" ]; then
            interactive=1
        elif [ "$arg" = "--absent" ] || [ "$arg" = "--interactive" ] || [ "$arg" = "--switch" ] || [ "$arg" = "--cruise" ]; then
            echo "launch-with-long-token: --switch <親 Issue> の後ろに $arg を 2 度・ほかのモードと一緒に置かない" >&2
            exit 2
        else
            rest+=("$arg")
        fi
    done
    if [ -n "$interactive" ] && { [ -n "$absent" ] || [ ${#rest[@]} -gt 0 ]; }; then
        echo "launch-with-long-token: --switch <親 Issue> --interactive の後ろには何も置かない（--absent とも一緒に使わない）" >&2
        exit 2
    fi
    echo "アカウントを替えて cruise（#${parent}）を起こし直す——キーチェーンの項目: $SERVICE（手順: $SWITCH_PAGE）"
    PAGE="$SWITCH_PAGE"  # 止まったときの「手順:」も切り替えの手順を指す
    case "$0" in
    */*) here="${0%/*}" ;;
    *) here="." ;;
    esac
    python3 "$here/../../cruise/scripts/switch-check.py" "$parent"
    check_rc=$?
    if [ "$check_rc" -eq 7 ]; then
        exit 7
    elif [ "$check_rc" -ne 0 ]; then
        echo "launch-with-long-token: 同じ親の cruise が動いているかを判定できない（switch-check.py の終了コード ${check_rc}）——起こさない" >&2
        exit 4
    fi
    if [ "$(uname -s)" != "Darwin" ]; then
        stop 6 "macOS のキーチェーンだけを読む（uname: $(uname -s)）"
    fi
    if ! command -v security >/dev/null 2>&1; then
        stop 6 "security コマンドが無い"
    fi
    auth_in_env
    if [ -n "$AUTH_FOUND" ]; then
        auth_report >&2
        stop 6 "${AUTH_FOUND// /・} が環境にある——長期トークンより先に使われうる。unset してから打ち直す"
    fi
    read_token
    if [ "$rc" -eq 44 ]; then
        stop 6 "キーチェーンに $SERVICE が無い——--switch は登録に進まない。Claude Code の外の端末で bash $0 ${ACCT}--store-token で入れてから打ち直す"
    elif [ "$rc" -ne 0 ]; then
        stop 6 "キーチェーンの $SERVICE を読めなかった（security の終了コード ${rc}——キーチェーンのロック・アクセスの拒否など）"
    fi
    if [ -z "${token}" ]; then
        stop 6 "キーチェーンの $SERVICE の値が空"
    fi
    # 確かめた後は cruise-start.py に渡す（#2013）。トークンを環境に残さない——起こす claude ごとにこのスクリプトが読む
    unset token
    here=$(cd "$here" && pwd -P) || exit 4
    if [ -n "$interactive" ]; then
        # 今の形: 張ってある保険（launchd）を外してから対話の claude "/dev-loop:cruise <親>"。セッションの中のタイマーは前のセッションの中にしか無い
        exec python3 "$here/../../cruise/scripts/cruise-start.py" --launcher "$here/${0##*/}" "${ACCT_ARGS[@]}" "$parent" --interactive
    fi
    exec python3 "$here/../../cruise/scripts/cruise-start.py" --launcher "$here/${0##*/}" "${ACCT_ARGS[@]}" --switch "$parent" "${rest[@]}"
fi

if [ "$(uname -s)" != "Darwin" ]; then
    stop 2 "macOS のキーチェーンだけを読む（uname: $(uname -s)）"
fi
if ! command -v security >/dev/null 2>&1; then
    stop 2 "security コマンドが無い"
fi

case "$1" in
--store-token | --status)
    if [ $# -gt 1 ]; then
        # 後ろの引数は使わない——黙って捨てると、別のアカウントのつもりで既定の項目を上書きする
        echo "launch-with-long-token: $1 の後ろに引数を置かない（アカウントは最初に --account <名前>）" >&2
        exit 2
    fi
    ;;
esac
# キーチェーンに入れる（--store-token と、起動のときの登録が使う）。値は security のプロンプトに貼らせる
store_token() {
    echo "Claude Code の外（別のタブでよい）で claude setup-token を走らせ、表示されたトークンを次のプロンプトに貼る。"
    echo "キーチェーンの $SERVICE に入れる（在れば入れ替える）。"
    security add-generic-password -U -a "$USER" -s "$SERVICE" \
        -j "launch-with-long-token.sh --store-token $(date -u +%Y-%m-%dT%H:%M:%SZ)" -w
}

case "$1" in
--store-token)
    if [ "$CLAUDECODE" = "1" ]; then
        # セッションの Bash から走らせると、入れる値がセッションの記録を通りうる
        stop 2 "Claude Code のセッションの中では入れない——Claude Code の外で bash $0 ${ACCT}--store-token を走らせる"
    fi
    store_token
    exit $?
    ;;
--status)
    keychain_attrs
    if [ "$rc" -eq 44 ]; then
        echo "キーチェーンに $SERVICE が無い（入れる: bash $0 ${ACCT}--store-token）"
        status=2
    elif [ "$rc" -ne 0 ]; then
        echo "キーチェーンの $SERVICE を読めなかった（security の終了コード ${rc}——キーチェーンのロック・アクセスの拒否など）"
        status=2
    else
        echo "キーチェーンに $SERVICE が在る（入れた記録: ${stored:-無い}）——トークンの発行日・期限ではない。有効かは起動して確かめる"
        status=0
    fi
    # 先に使われる認証は、項目が在っても起動を止める（#1718）。項目が無い・読めない（2）はそのまま
    auth_in_env
    if [ -n "$AUTH_FOUND" ]; then
        auth_report
        if [ "$status" -eq 0 ]; then
            status=3
        fi
    fi
    exit "$status"
    ;;
esac

for name in ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY; do
    if [ -n "${!name}" ]; then
        stop 3 "$name が環境にある——長期トークンより先に使われうる。この端末で unset $name してから起動し直す（どこで入っているかの手がかりは bash $0 ${ACCT}--check）"
    fi
done

read_token
if [ "$rc" -eq 44 ] && [ -t 0 ] && [ "$CLAUDECODE" != "1" ]; then
    # 項目が無い・対話の端末・Claude Code のセッションの外が揃うときだけ、登録に進んでから起動する（#1287）。
    # 44 のほか（ロック・拒否）では進まない——入れ直しても直らない
    echo "キーチェーンに $SERVICE が無い——登録してから起動する。"
    store_token
    store_rc=$?
    if [ "$store_rc" -ne 0 ]; then
        stop 2 "キーチェーンの $SERVICE に入れられなかった（security の終了コード ${store_rc}）"
    fi
    read_token
fi
if [ "$rc" -eq 44 ]; then
    stop 2 "キーチェーンに $SERVICE が無い（Claude Code の外の対話の端末で bash $0 ${ACCT}\"/dev-loop:cruise <親> [--absent]\" を打てば、登録してから起動する。入れるだけなら bash $0 ${ACCT}--store-token）"
elif [ "$rc" -ne 0 ]; then
    # 44 のほか（ロック・ダイアログの拒否など）を「無い」と言わない——入れ直しても直らない
    stop 2 "キーチェーンの $SERVICE を読めなかった（security の終了コード ${rc}——キーチェーンのロック・アクセスの拒否など。security unlock-keychain を確かめる）"
fi
if [ -z "$token" ]; then
    stop 2 "キーチェーンの $SERVICE の値が空"
fi

export CLAUDE_CODE_OAUTH_TOKEN="$token"
unset token
exec claude "$@"
