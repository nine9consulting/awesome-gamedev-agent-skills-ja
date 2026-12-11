<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# butler: CI/CD、フルフラグ参照、および更新チェックAPI

デプスの設定について`itch-publish`。自動アップロード、完全`butler push`フラグセット、プレイヤーへの更新通知に関しては、このドキュメントを参照してください。主なドキュメントと照合：[ビューティーのマニュアル](https://itch.io/docs/butler)（インストール、ログイン、プッシュ）。最終確認日：2026-11-11、butler v15.32.0（最新リリース）

コンテンツ：
1. forの認証  CI(`BUTLER_API_KEY`)
2. CIにレビュー済みのButlerリリースをインストールする
3. GitHubアクションの例
4. `butler push`フラグ参照
5. プレイヤーにアップデートを通知

## 1. forの認証  CI(`BUTLER_API_KEY`)

インタラクティブ `butler login` はブラウザを開きます — CI では無意味です。代わりに **`BUTLER_API_KEY`** 環境変数を設定し、butter が自動的に使用します。

キーの取得場所：
- ローカルで`butler login`を1回実行し、その後クレデンシャルファイルから読み込む
  - Linux: `~/.config/itch/butler_creds`
  - macOS: `~/Library/Application Support/itch/butler_creds`
  - Windows: `%USERPROFILE%\.config\itch\butler_creds`
- または、あなたの itch.io **APIキー** ページ (`itch.io/user/settings/api-keys`) で1つを生成する — 関連するキーのソースが `wharf` に設定されている。

それを CI シークレットとして保存します。**決して** で表示する；公開ビルドログにキーが漏れると、すぐに API キー画面でそれを無効にします。

## 2. 実行済みのバーチャルマシンリリースをCIにインストール

公式リリースとその期待される SHA-256 をピン留める。このLinux amd64の例では、[バートル v15.32.0](https://github.com/itchio/butler/releases/tag/v15.32.0) のアセットを使用する。更新時に、両方の定数を確認する。同じインストールステップで変動するエンドポイントからチェックサムを取得して、それを使って独立した検証を行うことはしない。

```bash
set -euo pipefail
BUTLER_VERSION=15.32.0
BUTLER_SHA256=5db7b053fc9b578b86ffaf3520a12b952eb95c9225171cc5720dfbc9fe4574b3
curl -fL -o butler.zip "https://github.com/itchio/butler/releases/download/v${BUTLER_VERSION}/butler-linux-amd64.zip"
printf '%s  %s\n' "$BUTLER_SHA256" butler.zip | sha256sum -c -
unzip -jq butler.zip   # -j: the release zip keeps its files in a linux-amd64/ folder
chmod +x butler
./butler -V        # prints version; confirms it runs
```

別のOS/アーキテクチャの場合、同じ公式リリースからそのOS/アーキテクチャのアセットとディジェットを選択する。ブロスの永続チャンネルURLは発見に役立つが、`LATEST`は時間とともに変化し、再現可能なCIピンとはならない。インストールおよびビルド手順には発行認証情報は含まれず、アップローダーそのものが信頼される必要がある。

## 3. GitHubアクションの例

```yaml
name: Publish to itch.io
on:
  push:
    tags: ["v*"]            # publish when you tag a release
jobs:
  butler:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      # ... your build steps produce ./build/windows, ./build/linux, etc. ...
      - name: Install butler
        run: |
          set -euo pipefail
          BUTLER_VERSION=15.32.0
          BUTLER_SHA256=5db7b053fc9b578b86ffaf3520a12b952eb95c9225171cc5720dfbc9fe4574b3
          curl -fL -o butler.zip "https://github.com/itchio/butler/releases/download/v${BUTLER_VERSION}/butler-linux-amd64.zip"
          printf '%s  %s\n' "$BUTLER_SHA256" butler.zip | sha256sum -c -
          unzip -jq butler.zip   # flatten the zip's linux-amd64/ folder
          chmod +x butler
      - name: Push builds
        env:
          BUTLER_API_KEY: ${{ secrets.BUTLER_API_KEY }}   # available only to the uploader
        run: |
          VERSION="${GITHUB_REF_NAME#v}"     # tag v1.2.0 -> 1.2.0
          ./butler push ./build/windows leafy/my-game:windows --userversion "$VERSION"
          ./butler push ./build/linux   leafy/my-game:linux   --userversion "$VERSION"
```

GitLab CIの場合、公開ジョブに保護されたマスクされた`BUTLER_API_KEY`をスコープし、通常のビルドジョブにはそのマスクを適用しない。同じピンされたインストールおよび検証シーケンスを使用する。

## 4. `butler push`フラグの参照（butler v15.32.0と比較）

| フラグ | 用途 |
|---|---|
| `--userversion <v>` | Itchの自動インクリメント整数ではなく、明示的なバージョン文字列を設定する。 |
| `--userversion-file <f>` | ファイルからバージョン文字列を読み込む（1行、UTF-8、BOMなし） |
| `--if-changed` | コンテンツが最新のビルドと同一である場合、プッシュをスキップする。 |
| `--hidden` | アップロードを非表示にする —  **only**プッシュが 1 つを生成すると、  *新規*チャネル;既存のものに関するエラー。 |
| `--ignore '<glob>'` | マッチングファイルを除外；繰り返し適用（`--ignore '*.pdb' --ignore '*.dSYM'`）。 |
| `--dry-run` | プッシュされるファイルをすべてリストアップ（要約も含む）；アップロードは行われず、ログインは不要。 |
| `--no-auto-unzip` | 1つの`.zip`を保持するフォルダをプッシュする。デフォルトでは（`--auto-unzip`）ZIPの中身をプッシュするが、これに変更できる。 |
| `--dereference` | シンボリックリンクを追跡し、そのターゲットのコピーをアップロードする（ビルドサイズが大きくなるため、注意をもって使用する）。 |
| `--fix-permissions` | デフォルトで有効：MacおよびLinuxの実行ファイルを検出し、実行権限ビットを設定する。`--no-fix-permissions`で無効になる。 |
| `--auto-wrap` | デフォルトで有効：ソースパスがmacOS`.app`バンドルの場合、バンドルをビルドのトップレベルフォルダとして保持する。 |
| `-i, --identity <file>` | 別のファイルから認証情報を読み書きし、1マシン上で複数のitch.ioアカウントを使用可能にする。 |

ターゲットは数値のゲームIDまたはゲームページURL（`butler push ./build https://leafy.itch.io/my-game:windows`）として指定できる。

関連するコマンド：

| コマンド | 用途 |
|---|---|
| `butler login` / `butler logout` | ローカル認証情報を認可／削除（ブラウザフロー）。 |
| `butler version` | butlerのバージョンを表示（インストール確認＋PATH）。 |
| `butler which` | 実行中のバートルバイナリのフルパスを表示。 |
| `butler status <user>/<game>` | チャンネルとその最新バージョンを表示する |
| `butler push-preview <dir> <user>/<game>:<ch>` | 最後のビルドと`NEW/MODIFIED/DELETED/SAME`を比較；`--changes-only`を追加すると変更なしを隠す。ログインが必要；アップロードは行われない。 |
| `butler validate <dir>` | ビルドフォルダとその`.itch.toml`マニフェスト（存在する場合）をチェック。オフラインモード。 |
| `butler upgrade` | Butler自体を最新バージョンに更新する |

備考：
- 処理：プッシュ後、ビルドは高速な"デフォルト"パッチにより即座にライブ状態になる；itch.ioはその後、最適化された（サイズが小さい）パッチをバックグラウンドで再生成——大きなゲームでは約30分かかる。その進行状況はチャンネルのビルド一覧に表示される。プレイヤーはこの処理にブロックされない。
- リモート/SSH ホストから作業中: `butler login` が URL を表示する；ローカルで開き、リダイレクトされた（読み込みされていない）ページのアドレスをコピーし、ターミナルに貼り付けます。

## 5. プレイヤーに更新を通知（認証不要）

アプリではなく直接ダウンロードしたプレイヤーは自動更新されない。チャンネルの最新ユーザー版を確認し、ゲーム内に通知する：

```text
GET https://api.itch.io/wharf/latest?target=<user>/<game>&channel_name=<channel>
# or by numeric game_id (from the Edit game page URL):
GET https://api.itch.io/wharf/latest?game_id=<id>&channel_name=<channel>

Response: { "latest": "1.2.0" }   // omitted if the latest build has no user-version
```

`latest` とビルドバージョンを比較（`--userversion` でプッシュ）し、「更新あり」というメッセージを表示します。プライベートゲームは未公開タイトルを漏らさないために、「無効なゲーム」というエラーを返します。
