<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# SteamPipe: 高級ビルドスクリプト、ブランチ、CI/CD、トラブルシューティング

`steam-publish` の深さ。1つのデポと1つの`app_build.vdf`が足りない場合に読む — 複数のプラットフォーム／言語、ファイルフィルタ、ベータブランチ、自動アップロード、またはビルドが通らない場合。すべてのファイル形式はValve **KeyValues (VDF)** である。主なドキュメントを確認：Steamworks → SDK → [Steam へのアップロード](https://partner.steamgames.com/doc/sdk/uploading)。最終確認日：2026-11-1-1

コンテンツ：
1. アプリビルドスクリプト（別途デポスクリプトを含む）
2. プラットフォームごとのビルド実行
3. ブランチ（ベータ）
4. CI/CDアップロード（トークンベースログイン）
5. パッチサイズの清掃
6. SteamデッキとSteamマシンの互換性レビュー
7. トラブルシューティングテーブル

## 1. アプリビルドスクリプト（別途デポスクリプトを含む）

複数のデポを持つアプリでは、アプリスクリプトを簡潔に保ち、各デポごとに1つのデポスクリプトを参照してください。慣例：`app_build_<AppID>.vdf`と`depot_build_<DepotID>.vdf`。

```text
// scripts/app_build_1000.vdf  — game 1000 with a Windows depot (1001) and a content depot (1002).
"AppBuild"
{
    "AppID"       "1000"
    "Desc"        "1.2.0"
    "ContentRoot" "..\content\"
    "BuildOutput" "..\output\"

    // Optional top-level switches:
    // "Preview" "1"          // dry run: write manifest/logs, upload nothing
    // "SetLive" "beta-qa"    // auto-set live on this BETA branch (never "default")
    // "Local"   "..\..\ContentServer\htdocs"   // build to a Local Content Server instead

    "Depots"
    {
        "1001" "depot_build_1001.vdf"   // reference external depot scripts
        "1002" "depot_build_1002.vdf"
    }
}
```

```text
// scripts/depot_build_1002.vdf — file mapping, exclusions, and special file flags.
"DepotBuild"
{
    "DepotID" "1002"

    // Map a subtree into a folder inside the depot.
    "FileMapping"
    {
        "LocalPath" "bin\*"          // wildcards '*' and '?' allowed
        "DepotPath" "executables\"
        "Recursive" "1"
    }

    "FileExclusion" "*.pdb"          // drop debug symbols everywhere
    "FileExclusion" "bin\tools\*"    // drop a whole subtree

    // Mark files that the game/user writes at runtime so updates don't clobber them:
    "FileProperties"
    {
        "LocalPath"  "settings.cfg"
        "Attributes" "userconfig"    // user-modified: never overwritten, never flagged on verify
    }
    // "versionedconfig" is like userconfig but IS overwritten when you change it in the depot
    // (use only for genuine format changes/bug fixes).
}
```

備考：
- 各デポごとに`DepotBuild`内で`ContentRoot`を上書きできます。
- `InstallScript "<file.vdf>"`は、デポをマウントするアプリに対してSteamクライアントが実行するインストールスクリプト（前提条件、レジストリ、ショートカットなど）をマークおよび署名します。ほとんどのゲームでは必要ありません。
- スクリプトの名前は自由に設定できます。`app_build_<AppID>` / `depot_build_<DepotID>`の慣例は、複数アプリを構築するマシンを整理するためのものです。

## 2. プラットフォームごとのビルド実行

```bash
# Windows
tools\ContentBuilder\builder\steamcmd.exe +login <account> +run_app_build ..\scripts\app_build_1000.vdf +quit

# Linux / macOS (bootstrap once, then build)
./tools/ContentBuilder/builder_linux/steamcmd.sh +login <account> +run_app_build ../scripts/app_build_1000.vdf +quit
```

最初に実行する際は、インタラクティブなプロンプトに認証情報を入力してください。パスワードはargv、シェル履歴、ログに記録しないでください。無人実行の場合は、セクション4に記載されているようにログイントークンを準備し、保護してください。

macOS初のブートストラップ: `cd tools/ContentBuilder/builder_osx`, `chmod +x steamcmd`, `bash ./steamcmd.sh`それから  `exit`一度到達したら  `Steam>`プロンプトです。

## 3. ブランチ（ベータ版）— 顧客が見ることの前にテストしてください

**デフォルト** ブランチは顧客が実際に取得するものである。常にベータブランチでビルドを検証する。

1. App Admin の **ビルド** ページでブランチを作成する。名前には **スペースのない入力** を含める。プライベートである場合は **パスワード** を追加（プレイヤーは *プロパティ → ゲームバージョンとベータ版* で入力する）。*前に* を設定し、ブランチにビルドを公開するか、そのコンテンツがプライベートでない場合、公開しない。
2. ビルドをアップロード（steamcmdなど、上記の通り）するか、`"SetLive" "<branch>"`で自動的にターゲットを設定できます。
3. ビルドページで：*ブランチのライブ設定…* のブランチ、**変更をプレビュー**、そして **ビルドを即時公開** を選択する。
4. Steam クライアントでオプイン：ゲームを右クリック → *プロパティ* → *ゲームバージョンとベータ版* → ブランチを選択。Steam がダウンロードされ、インストールされているブランチに置き換わる。

補足：**なし** つの方法で `default` ブランチを自動でライブに設定できる — テスト済みのベータビルドを手動でデフォルトにプロモートする。リリース済みゲームの場合、このステップはリクエストアカウントのSteam モバイル認証（またはSMS その電話番号）に認可プロンプトを送信するため、認証が付いているアカウントから実行する

ゲームは`ISteamApps`（`GetNumBetas`、`GetBetaInfo`、`SetActiveBeta`、`GetCurrentBetaName`）を通じて自らブランチを切り替えることもできます——つまり、このスキルの外側でのインゲームAPI作業です。

## 4. CI/CDアップロード（トークンベースログイン、スクリプトにパスワードなし）

steamcmd が `config.vdf` に Steam Guard によるインタラクティブログイン後に生成したログイントークンを保存する。CI はそのトークンを再利用し、パスワードを代用する。

1. ビルドマシン（または一時的に）で `steamcmd +login <username>` を実行し、パスワードと Steam Guard コードを入力し、`info` をタイプして「接続済み」と確認した後、`quit` を実行する。
2. **CI の実行間で `<Steam>/config/config.vdf` を保持する** (シークレットアーテファクトとしてキャッシュする). このファイルは更新されたログイントークンを保持しています。
3. 次の実行では **パスワードなし** でログイン：`steamcmd +login <username>`。

```yaml
# GitHub Actions sketch — restore the token, then build. Never echo the token.
# Store the base64 of config.vdf as a repo secret (e.g. STEAM_CONFIG_VDF).
# Assumes steamcmd is already installed on the runner and treats ~/Steam as <Steam>.
- name: Restore steam login token
  run: |
    mkdir -p ~/Steam/config
    echo "${{ secrets.STEAM_CONFIG_VDF }}" | base64 -d > ~/Steam/config/config.vdf
- name: Upload build to Steam
  run: |
    steamcmd +login "${{ secrets.STEAM_BUILD_ACCOUNT }}" \
      +run_app_build "$PWD/scripts/app_build_1000.vdf" +quit
```

- `<Steam>` は steamcmd が自らインストールするフォルダであり、steamcmd のインストール方法に依存する。同じイメージ上で初めてインタラクティブログインした際に、ログインが書き出した `config/config.vdf` を見つけ、そのパスにトークンを復元する。
- `+run_app_build` に絶対パス（上記のように）を渡すことで、作業ディレクトリに依存しないようにする。
- ビルド実行が `Account Login Denied` を表示した場合、Steam Guard がそれをブロッキングしている。steamcmd で `set_steam_guard_code <code>` を実行（アカウントメールアドレスから取得したコード）し、再ログインを試みる。
- ログイン時にパスワードを再入力すると、**新規** Steam ガードトークンが発行され、そのトークンがログインに必須となる——CI ではこれを回避し、その後に`config.vdf`を再エクスポートする。
- `config.vdf`、アカウントパスワード、または Steam Guard コードを表示したり、コミットしたりしない。トークンが漏洩した場合は、アカウントを再セキュリティ化する。

## 5. パッチサイズの衛生（更新を小さく保つ）

SteamPipe は約 1 MB チャンクの粒度で差分を取っており、変更されたみのチャンクのみを送信する。更新の膨張を避けるために：

- 自らのパックファイルをアセット境界を越えるように圧縮または暗号化しない。小さな変更が全体の圧縮ブロブを再構成する。Steam が自ら圧縮を行うようにする。
- パッケージファイル内のアセット変更をローカライズし、アセットの順序を再配置しない。パッケージファイルは~1-2 GBまでに保ち、レベルや機能ごとにグループ化する。新しいコンテンツの場合は、**新規**パッケージファイルを追加するようにし、大きな既存ファイルを再構成しない。
- **Unreal Engine** pak のアライメント：`-patchpaddingalign=1048576 -blocksize=1048576` でビルドを行うことで、再アライメントは SteamPipe のブロックサイズにずれ、パッチサイズが小さくなる

## 6. Steam Deck と Steam Machine の互換性レビュー

別途レビューが行われる：リリースにはブロックされないが、プレイヤーが見ることのできるバージョン（Verified、Playable、Unsupported、または未レビューのUnknown）を設定し、Steam デッキ、Steam マシン、およびその他のSteamOSデバイスそれぞれに1つの評価を設定する。デッキ上でVerifiedが設定された場合、マシン上でVerifiedとみなされる。

- **レビュー中：** では、Valveがいくつかのゲームを自社でキューリングしている。パートナーはアプリのリリースページの「Technical Tools」から *Steamハードウェア互換性レビュー* にアクセスして、テストするブランチを選択（デフォルトでは選択しない）を要求できる。標準的なビルドレビューを完了する必要がある。結果はメールで届けられる。約1週間後、自動的に公開される。それ以前に修正ビルドをアップロードすると、公開が遅れ、再テストがトリガーされる。
- **確認チェックリスト（両方のデバイス）** デフォルトのコントローラー設定により、すべてのコンテンツに適用され、インゲーム設定の変更なしで動作する。画面表示の文字は現在のコントローラーに一致する（コントローラーを使用中はキーボードやマウスの文字が表示されない——Steam インプット API がこれを処理する）；テキスト入力は、Steamworks API を通じてオンスクリーンキーボードを開くか、コントローラーで使える入力方法を提供する。デフォルト設定はプレイ可能なフレームレート（デッキでは800pで30fps、マシンでは1080p）で動作し、「サポートされていないOS/GPU」の警告は表示されず、どのランチャーもコントローラーで操作可能である。
- **デッキのみの表示チェック：** サポートされている解像度（1280x800が推奨、または1280x720）を設定し、1280x800での文字サイズが9 px以上である（12 pxが推奨）。
- Windows用ゲームはProtonを介して実行；Proton固有のブロッカーにより、未サポートと表示され、Valveが修正し再テストした後までその状態が続く。

## 7. トラブルシューティング表

| 症状 | 可能性のある原因 | 対処 |
|---|---|---|
| `Failed to get application info for app NNNNN` | アプリIDが間違っている、アカウントがアプリを所有していない、または設定が公開されていない | スクリプト内のアプリIDを確認；所有権を確認；**公開** アプリ設定をApp Adminで確認 |
| `ERROR! Failed 'DepotBuild …' status = 6` | ビルドアカウントに権限がなく、または`ContentRoot`/`LocalPath`が誤っているか空である | *アプリメタデータの編集* + *アプリ変更の公開* を付与し、パスはスクリプトに対して相対的であり、ファイルを含むことを確認する。 |
| `Account Login Denied`がsteamcmdに存在 | Steamが自動ログインをブロック | `set_steam_guard_code <code>`その後、再試行する。保存する  `config.vdf`将来のランニング用 |
| 実行が`Successfully finished AppID NNNNN build preview`で終了し、BuildIDが表示されない | `"Preview" "1"`はアプリビルドスクリプトに残っているため、アップロードされた内容は存在しない | `Preview`を削除（または`0`に設定）し、ビルドを再実行 |
| ビルドがアップロードされたが、プレイヤーが受け取っていない | ビルドが設定されていないか、あるいはベータブランチのみにライブ設定されている | Buildsページから正しいブランチ（デフォルトはmanual）にライブ設定する |
| Windowsのインストールファイル、Mac/Linuxのインストールファイルが存在しない | OSデポがパッケージに追加されていない | *関連パッケージおよびDLC* にすべてのデポをパッケージに追加 |
| 起動時に"無効なコンテンツ設定"が発生 | 選択されたブランチにビルドが設定されていない、起動オプションが不正、またはアカウントがデポを所有していない | ビルドをライブに設定；*インストール* の起動オプションを確認；開発者パッケージにデポを追加 |
| 自分のアカウントからダウンロードされるファイルが存在しない | アカウントが所有するパッケージにデポが含まれていない | 走る  Steamと `-dev`それから  `licenses_for_app <AppID>`コンソールで荷物とその倉庫を確認する。行方不明の倉庫を追加する |
| SteamCMDコマンドの構文を忘れてしまった | — | `Steam>` プロンプトで `find <partial>` (e.g. `find build_installer`) を実行して一致するコマンドと引数を表示 |

`BuildOutput` 内の `*.log` ファイル（コンソールではなく）を確認し、ビルド失敗時の正確なエラーを確認
