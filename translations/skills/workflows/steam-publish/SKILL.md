<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Steam パブリッシュ (Steamworks + SteamPipe)

完成したビルドをライブ Steam ストアページに持ち込む。2つのトラックが並行して実行され、両方の承認が得られるまでリリースできない：**ページの保存**（存在）と**構築**（SteamPipe のアップロードおよびゲームビルドチェックリスト）。エージェントはビルドスクリプトを書く・チェックし、steamcmdを駆動する。パートナーサイトのステップはユーザーのものなので、それらを確認し、生成されたIDを要求する。深層ビルドスクリプト、CI およびトラブルシューティングの詳細は `references/steampipe-build-scripts.md` に記載されている。料金、待機期間、レビュー時間は最終ページのバージョンノートに記載されている。

## 使いどころ

- Steam アプリの設定、デポとパッケージの構成、`app_build_*.vdf` / `depot_build_*.vdf` の作成、steamcmd でアップロード、ベータブランチの管理、ストアとビルドのレビューを通過し、Steam タイトルのリリースまたは更新を行う。
- プロジェクトのシグナル：`steam_appid.txt`、Steamworks SDK `tools/ContentBuilder/` フォルダ、`*.vdf` ビルドスクリプト、steamcmd が CI にある。

**対象外：** itch.io（`itch-publish`を使用）；価格戦略、税務または法的アドバイス（ユーザーにSteamworksドキュメントおよび自らのアドバイザーを指し示す）。

**Steamworks SDK インテグレーションは範囲外。** ための`SteamAPI_Init`、達成状況、統計、Steam インプット、オーバーレイ、クラウド、ロビーまたはゲーム中のネットワーク関連コードについては、Valveの[Steamworks API の概要](https://partner.steamgames.com/doc/sdk/api)を読み、エンジンのバインディングを使用：[GodotSteam](https://godotsteam.com/) にGodot、[Steamworks.NET](https://steamworks.github.io/) または Facepunch.Steamworks にUnity および C#、またはUnrealのOnline Subsystem Steam プラグインを使用。このスキルは、SDK の `tools/ContentBuilder` を使用するのみ。

## 一時的な設定（ユーザーが行うもの）

1. **パートナーアカウントとSteam ダイレクト料金** ユーザーにオンボーディング（法的身分、銀行、税務）を完了させ、アプリごとの費用を支払い、その後**アプリID**を報告する。税務確認および、初期のいくつかのタイトルに関しては、支払いとリリースの間にカレンダー時間の間隔が存在するため、リリース日より前に費用を支払う必要がある（バージョンノートの数字を参照）。
2. **専用のビルドアカウント**ユーザーに別のものを作成するように依頼してください  Steamパートナーグループ内のアカウントのみ  **アプリメタデータの編集**そして **Steam にアプリの変更を公開する**. 近日公開予定の投稿も必要です **価格と割引の管理**ビルドアカウントがなくてもできる。 リリース後、ビルドをライブで設定します  `default`確認書をアカウントに送信します  Steamモバイル認証ツールまたは電話なので、そのアカウントは必要です。
3. **Steamworks SDK** でのアップロードマシン。使用されるのは`tools/ContentBuilder/`のみ：`builder*/`はOSごとのsteamcmd、`content/`はプレイヤーが取得するファイル、`scripts/`は`.vdf`ファイル、`output/`はログおよびチャンクキャッシュを保持。

アカウントパスワードやSteamCMDの`config.vdf`ログイントークンを決してコミットしない。参照資料には、サポートされているCIトークンのワークフローが記載されている。

## 作業手順

1. **App Adminでアプリを設定** ユーザーにその操作を実行して、デポIDを報告してもらう。
   - *インストール*: 1つの起動オプションごとにOSが対応。実行ファイルフィールドにサブフォルダ内のexeを配置し、先頭のスラッシュやドットを含めない。macOS ポイントに`Game.app`を指し、中身のバイナリには指さない（注意点を参照）。
   - *デポ*: ファイルのバケット（"ベースコンテンツ"、"Windowsコンテンツ"）ごとに1つのデポ。*[すべての言語]* / *[すべてのOS]* を残すのは、デポが本当にOSまたは言語に特化している場合のみである。
   - *関連パッケージおよびDLC*すべての倉庫を追加してください  **開発者補助**パッケージおよびストアパッケージ、または誰も(開発者を含む)がコンテンツを所有していません。
   - **公開** コンフィギュレーションを構築する。未公開の設定は最も一般的なアップロード失敗の原因である。
2. **ページトラックを保存** ユーザーにアセット、説明、タグ、トライラ、システム要件を入力させ、その後**コンテンツ調査**（一般コンテンツ、成熟コンテンツ、生成AI）を完成させる。その後**レビュー用に準備完了をマーク**を行う。承認はページを公開しない：誰かが**来週発売として投稿**をクリックしなければならない。そして、Coming Soon期間はページが公開されている間のみ実行される。
3. **ビルドスクリプトを書く** 1つのデポ：以下の最小限の`app_build`。複数のデポまたはプラットフォーム：1つの`depot_build_<DepotID>.vdf`ごとに1つ（参照、第1節）
4. **スクリプトを確認** と `scripts/check_steam_build.py` を使用し、すべての ERROR を修正する。その後、`"Preview" "1"` で1回の実行を行い、ログとマニフェストを出力し、アップロードは一切行わない。
5. **アップロード** `Preview` を削除し、ビルドアカウントで steamcmd を実行（パターン3）。ファイルを約 1 MB ごとに分割し、新たにアップロードされたチャンクのみをアップロードし、グローバルな **BuildID** を登録する。
6. **ベータブランチにまずビルドを公開** スクリプト内で `"SetLive" "<beta>"` を実行するか、あるいは `https://partner.steamgames.com/apps/builds/<AppID>` で **変更をプレビュー** を実行し、その後 **ビルドを即時公開** を実行する。ユーザーにそのブランチをインストールしてもらい、ストアページに記載されたすべてのOSで起動できるかを報告させる。その後、手動で `default` にプロモートする：`default` はスクリプトから設定できない。
7. **ビルドのレビュー** ストアプレゼンスの提出が最初に必要である。Valveが`default`にライブ中のビルドを審査する：近い最終版であり、すべての記載されたOSで起動可能で、ストアページに記載されたすべての機能が実装されていること。ユーザーにGame Buildチェックリストを完了させ、**レビュー用に準備完了をマーク** を実行させる。その中で1項目は、ユーザーがSteamの**プレイ**ボタンを押してゲームを5分以上プレイする必要があり、過去7日間または前回ビルドより古い場合でもその期間内に実行する必要がある。審査は1回のみ行われ、その後のアップデートは再審査されない。
8. **公開** タイトルは自らリリースしない。両方のトラックが承認され、Coming Soonが期間を経過した後、ユーザーが**アプリを公開**をクリックし、**今すぐ公開**、その後**今すぐ公開**を実行する。
9. **更新は後ほど:** アップロードを行い、ベータ、テストでライブ設定し、`default` にプロモートする。

## パターン

### 1. 最小アプリビルドスクリプト: `app_build_1000.vdf` が ContentBuilder のスクリプトフォルダ内にある

```text
// AppID 1000 with one depot (1001): upload everything under ../content recursively.
// VDF is Valve KeyValues: "key" "value", braces for nesting. Adjust IDs to your app.
"AppBuild"
{
    "AppID"       "1000"                 // your App ID
    "Desc"        "1.0.0 launch build"   // internal only; shown in Your Builds

    "ContentRoot" "..\content\"          // root of files to upload (relative to this file)
    "BuildOutput" "..\output\"           // logs + chunk cache

    "Depots"
    {
        "1001"                           // your Depot ID
        {
            "FileMapping"
            {
                "LocalPath"  "*"         // all files from ContentRoot
                "DepotPath"  "."         // mapped to the depot root
                "recursive"  "1"         // include subfolders
            }
        }
    }
}
```

2つのオプションのトップレベルキー: `"Preview" "1"` (ドライラン: ログとマニフェストのみ) および `"SetLive" "beta-qa"` (成功したビルド後にそのベータブランチにライブ設定を行う; ただし`default`を決して行わない)

### 2. ビルドスクリプトを確認（読み取り専用、ログイン不要）

```bash
# Paths are relative to this skill directory. Python 3.10+, standard library only.
python scripts/check_steam_build.py tools/ContentBuilder/scripts/app_build_1000.vdf
python scripts/check_steam_build.py app_build_1000.vdf --json --strict   # CI gate
```

```text
ERROR depot_build_1002.vdf:7: LocalPath "bin\*" matches no files under ../content
  fix: LocalPath is relative to the content root; check the folder names, ...
Depots:
  1001 [depot_build_1001.vdf]: 412 files, 1.8 GiB, 3 excluded, from ../content
Summary: 1 errors, 0 warnings in 3 files checked
```

0 = エラーなし、1 = エラー(または警告付き) `--strict`)、2 = ファイルが欠落しているかどうか  AppBuildスクリプト。 解決する  `ContentRoot`そして  `LocalPath`道  SteamPipe文書および報告書、デポごとに、アップロードするファイルおよびバイト。 エラー: 保存不能 VDF悪いものも、欠けているもの AppID/DepotIDデポ台の不備、または重複したデポ台、および  ContentRootまたは InstallScript, ア  LocalPath何も一致しない、あるいはファイルのないデポという、むずやしたフォルダーに名前を付けない。 警告:  `SetLive`なし  `Preview`(より大きく `default`)、行方不明 `Desc`,  `Local`ビルド、  BuildOutput内側 ContentRootスペルミスキー。 デポあたりの数とサイズを読み取ります。ビルドフォルダーよりもはるかに小さいデポは、通常、誤ったマッピングを意味します。 ログインしたりアップロードしたりすることは一度もありません。  `--help`チェックをすべて一覧表示します。

### 3. ビルドをアップロード

```bat
REM Windows, from the SDK root. Use the build account, not an admin login.
tools\ContentBuilder\builder\steamcmd.exe ^
  +login <build_account> ^
  +run_app_build ..\scripts\app_build_1000.vdf ^
  +quit
```

LinuxおよびmacOSでは`builder_linux/steamcmd.sh`または`builder_osx/steamcmd.sh`を使用する（参照、セクション2）。最初のログインはインタラクティブである：ユーザーはパスワードとSteamガードコードをSteamCMDのプロンプトに入力する。コマンドライン引数にパスワードを記載しないで、シェル履歴、プロセスリストおよびCIログがそれらを暴露する可能性がある。その後およびCIの実行では、保存されたログイントークンが再利用される（参照、セクション4）。

## 確認

これらの処理を自分で実行し、結果を報告してください

1. `python scripts/check_steam_build.py <app_build.vdf> --strict`が終了コード0を返し、各デポのファイル数とサイズがビルドフォルダと一致する。
2. ザ  `Preview`実行コンソールは以下で終了します `Successfully finished AppID <id> build preview`およびその表現は  `BuildOutput`予想されるファイルを一覧表示します。 実際のアップロードでは、同じ行が 1 を報告する必要があります  BuildID代わりに `preview`; もしまだ書いてあるのなら `preview`,  `Preview`まだですか  `1`そして何もアップロードされなかった。
3. 失敗した場合、`*.log`ファイルを`BuildOutput`から読み取り、コンソールだけではなく、参照資料のトラブルシューティングテーブルとエラーを照合する。
4. ユーザーに、BuildIDがビルドページに表示され、意図されたブランチにライブで表示され、すべての記載されたOSで起動することを確認してもらいます。

## 注意事項

- **`default`はスクリプトからライブに設定できません。** `SetLive` はベータブランチのみで動作します。カスタマービルドはビルドページから手動でプロモートされます。
- **ビルド前にページを保存する** ストア存在が提出され、かつその両方が通過するまで、ビルドはレビューに提出できない。
- **来月のカレンダーが開始されていない** 承認されたページは、誰かが**来週発売として投稿**をクリックするまで隠されている。最小期間は公開日数のみをカウントする。
- **承認されたタイトルが自動リリースされない** 人物が**アプリを公開**を指定された時間にクリックする。
- **コンテンツ調査に生成AIが含まれていない** AIで作成された、プレイヤーに配信されるコンテンツ（アート、音声、テキスト、ローカライズ）は*事前生成*であり、ゲームが実行中に作成されたコンテンツは*リアルタイム生成*であり、また違法出力への制御手段の説明が必要である。AIツールを単に作業を速くするためだけに使用する場合は登録不要。承認後の修正は、Steamサポートなしでは行えない。
- **機能の欠如によりビルドが拒否された** ストアの基本情報タブにチェックされているすべての機能およびリストされているOSは、レビューされたビルドで正常に動作しなければならない。実装されていない機能はチェックを外す。
- **MacまたはLinuxのインストールにファイルが存在しない**OSの倉庫はパッケージに含まれていない。 すべての倉庫を追加してください *関連パッケージおよびDLC*.
- **"アプリケーション情報の取得に失敗"** 間違ったアプリID、アカウントがアプリを所有していない、またはアプリ管理者設定が一度も**リリース**されていない。
- **`status = 6`のビルド。** ビルドアカウントがアプリIDに対して権限を持っていない、または `ContentRoot`/`LocalPath` が空または誤ったフォルダを指しています。
- **macOSゲームはApple SiliconでIntelとして起動します。** ランチオプションが `Game.app/Contents/MacOS/Game` を指している場合、Steam クライアントのアーキテクチャで実行され、`Game.app` を指している場合、macOS がバンドル内の最適なアーキテクチャを選択できます。
- **リリース直前までにセキュリティ変更が行われた** ビルドアカウントのメールアドレスまたは電話番号を変更すると、数日間（バージョンノート）にわたってリリースされたアプリのライブビルド設定がブロックされる。
- **プライベートベータが漏洩した** ブランチパスワードを設定する前に、そのブランチにライブビルドを設定する。パスワードが設定されていないブランチは、*ゲームバージョンとベータ版*のすべての所有者に見える。
- **SteamデッキまたはSteamマシンで「不明」。** ハードウェアの互換性は別途レビューが必要で、ビルドレビューが完了した後に行われ、リリースをブロックしません。参照資料にチェックリストがあります。
- **ログイントークンがコミットされた** `config.vdf` およびアカウントパスワードは秘密情報です。トークンが漏洩した場合、アカウントの再セキュリティが必要になります。

## 参考資料

- アプリが複数のデポやプラットフォームを持つ場合、`FileExclusion`/`FileProperties`が必要、ベータブランチを使用、CIからアップロード、Steamデッキ認証をターゲットとしている場合、またはビルドが失敗した場合に`references/steampipe-build-scripts.md`を読みます。
- `scripts/check_steam_build.py`：アップロード前に実行（パターン2）；`--help`はすべてのチェックに使用。

## 関連 Skills

- `itch-publish`：itch.ioでの同じゲームにButlerを搭載し、しばしばSteamと共に販売されます。
- `game-jam` / `prototype-fast`：同じプロジェクトの初期段階。

## バージョンに関する注意

最終確認日：2026-11-3及時。Steamが変更した場合、関連ページを再確認してください。

- **Steam 直接料金:**USDアプリ1件につき100件(または現地で同等)。返金不可。商品が届くと再入金される  USD調整後総売上1,000件(未払い)  Steam支払い方法を除く  Steamウォレット資金。
- **税金確認：** バルブのページでは、2日から7日（オンボーディング FAQ）および最大30日（オンボーディング）の期間が必要で、追加の書類の提出を要する場合があります。実行中は税情報がロックされます。
- **最初の数タイトル：** アプリ料金の支払いからゲームのリリースまでに21日間かかります。
- **来週以降：** 新しい製品はリリース前には少なくとも2週間、Coming Soonとして公開する必要があります。
- **レビュー：** ストア存在確認は通常3日から5日（リリースプロセス；オンボーディングではストアページおよびビルド確認に1日から5日）かかります。バルブは、必要日付の7日以上前までに確認を求めます。
- **アカウントセキュリティ変更：** リリースされたアプリに対してビルドを公開するには3日間の待機が必要です。公開はSteam モバイル認証またはSMSによって確認されます。
- **Steam デッキ / Steam マシンのレビュー:** リザルトは約1週間後自動的に公開され、まず修正ビルドがアップロードされなければなりません。
- **macOS 起動:** Steam クライアントプロセスは x86_64 であり、Apple Silicon上で直接バイナリ起動は x86_64 として実行されます。
- 出典: [Steam 直接料金](https://partner.steamgames.com/doc/gettingstarted/appfee), [オンボーディング](https://partner.steamgames.com/doc/gettingstarted/onboarding), [オンボーディング FAQ](https://partner.steamgames.com/doc/gettingstarted/faq), [来月に公開予定](https://partner.steamgames.com/doc/store/coming_soon), [レビュープロセス](https://partner.steamgames.com/doc/store/review_process), [リリースプロセス](https://partner.steamgames.com/doc/store/releasing), [コンテンツ調査](https://partner.steamgames.com/doc/gettingstarted/contentsurvey), [Steam へのアップロード](https://partner.steamgames.com/doc/sdk/uploading), [ブランチ](https://partner.steamgames.com/doc/store/application/branches), [Steam デッキとSteam マシンの互換性レビュー](https://partner.steamgames.com/doc/steamhardware/compat).
