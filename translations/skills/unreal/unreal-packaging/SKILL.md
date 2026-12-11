<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アンリアルパッケージング＆クッキング

UE5プロジェクトを、正しいマップから開始し、エディタのないマシン上で実行できるビルドに変換し、コマンドラインから再現可能なビルドを作成する。ターゲット:**UE 5.8**.

## 使いどころ

- テストまたはリリースビルドの生成；開発、テスト、または販売の選択；起動マップとCookされるコンテンツの設定。
- CIでのスクリプトビルド（`RunUAT BuildCookRun`を使用）または、1つのビルドが失敗した理由を確認する方法。
- Cookされた出力とステージング出力の場所について理解する、特にZenストア。

***否定* を使用する場合：** 提出とデポの保存 → `steam-publish` / `itch-publish`。ゲームプレイの C++ コンパイルエラー → `unreal-cpp-gameplay`。エンジンのソースコードからビルドは範囲外

## 作業手順

1. **プロジェクトとエンジンを確認する。** `EngineAssociation` は `.uproject` 内のバージョンであり、ランチャーエンジンでは `5.8`、ソースビルドでは GUID（または空）となる。コンソールプラットフォームではソースビルドが必要である。ビルドマシン上のプラットフォーム SDK がエンジンの最低要件を満たしているかを確認する（バージョンノートを参照）。
2. **何がロードされ、何がCookされるかを設定する。** プロジェクト設定 → マップ＆モード → **ゲームデフォルトマップ**（`GameDefaultMap` に保存される `Config/DefaultEngine.ini` に格納）。実行時に名前で開かれるマップは、パッケージング → 「パッケージングに含めるマップのリスト」にリストアップされ、または `-map=` でコッキングされる必要がある。アセットがパスで読み込まれる場合、追加アセットディレクトリが必要となる。
3. **コンテンツの検証：** `UnrealEditor-Cmd <Project>.uproject -run=DataValidation -unattended` を実行し、すべてのエラーを修正した上でコッキングを行う。
4. **UATでビルド**（デフォルト）は、エディタからユーザーがパッケージする場合でも、コマンドラインが再現可能であるため、使用されます。

   ```bash
   # From Engine/Build/BatchFiles (RunUAT.bat on Windows, RunUAT.sh on macOS and Linux)
   RunUAT BuildCookRun -project="<abs path>/MyGame.uproject" -noP4 \
     -platform=Win64 -clientconfig=Development \
     -build -cook -stage -pak -archive -archivedirectory="<abs path>/Builds" \
     -utf8output
   ```

   `-clientconfig=Shipping`をリリース用に置き換える。`-map=Start+Level01`でサブセットをコンパイル。エディタのパス（プラットフォーム → Windows → プロジェクトパッケージ）およびプロジェクトランチャープロファイルは同じ手順を実行し、ランチャープロファイルは出力ログにその完全なUATコマンドラインを表示します。
5. **失敗時のログを確認する。** UAT はログ (`Log.txt`) およびコッキングログ (`Cook-*.txt`) のパスを表示する。これらを検索し、`Error:` を見つける。最初のエラーが原因であり、残りのエラーはそれから生じる。Windows上でランチャーエンジンを使用する場合、ログは `%APPDATA%\Unreal Engine\AutomationTool\Logs\<engine path>` に書き込まれ、ソースビルドでは `Engine/Programs/AutomationTool/Saved/Logs` に書き込まれる。
6. **パッケージされたビルドを実行（Verifyを参照）。** コッキングが完了したことは、コンテンツが変換されたことを意味するだけで、ゲームが開始されたことを意味しない。

## 確認

どの処理を実行したかを述べ、その証拠となる行を引用する。

1. **UATの結果：** は、`BUILD SUCCESSFUL` で終了し、終了コード 0 で終了し、アーカイブディレクトリには実行ファイルと `.pak`/`.utoc`/`.ucas` のファイルが `<Project>/Content/Paks` 以下に格納されます。
2. **開発ビルドでスモークランを行う。** アーカイブからログファイルを使って展開：`<archive>/Windows/MyGame.exe -log -unattended -windowed -ResX=1280 -ResY=720 -abslog="<dir>/smoke.log"`（GPU がなければ、`-nullrhi` を追加）。最初のマップに到達するまで実行し、そのプロセスを終了し、ログに期待される `LoadMap(/Game/...)` 行と、`Fatal error`、`Error:`、またはアセット不足の警告が含まれているかを確認する。
3. **配信用ビルド** ログの削除が行われており、開発またはテストバージョンと同様のコンテンツをスモークテストする。その後、ユーザーにShippingバージョンを起動させ、メインメニューに到達し、ゲーム自体のメニューから終了できるかを報告してもらう
4. **オプション：** プロジェクトに自動化テストがある場合、パッケージ化された開発版またはエディタ内で`unreal-cpp-gameplay`のように実行する必要がある。

## 注意事項

- **ビルド中に黒画面または空のレベルが表示される：** ゲームデフォルトマップが設定されていない、またはそのマップ（または名前で開くマップ）がコッキングされていない
- **エディタに存在するアセットがビルド中に見つからない：** そのアセットに硬参照が存在しないため、コッキングがスキップされた。そのディレクトリをコッキングに追加するか、コッキング済みアセットから参照する
- **`Saved/Cooked/<Platform>`には`.uasset`ファイルが存在しません：** 5.8 Zen Server では、デフォルトでコッキング出力のストアとして機能するため、そのフォルダには小さな `ue.projectstore` マーカーだけが含まれます。ステージングまたはアーカイブフォルダを配布する場合、`-pak` で構築されたものを使います。`-pak` を無視した場合、コンテンツが Zen サーバーからストリーミングされ、配布可能ではありません。
- **ゼンサーバーは毎回CIステップで開始および終了します：** によるチームおよび CI マシン向けに、Epic は `LimitProcessLifetime=false` を `[Zen.AutoLaunch]` の下で `DefaultEngine.ini` に推奨しています。ビルドエージェントが長時間実行される `zenserver` プロセスを耐えられるようにしてください。
- **ログなしで発生する配信専用のバグ：** Shippingでは`UE_LOG`およびコンソールが削除されている。テストバージョンで再現し、Shippingに似た最適化を含むツールが保持されているかを確認する
- **配信用ビルドから脱出できない：** コンソール `quit` コマンドは存在しません。ゲームは独自の終了オプションを必要とします。
- **プラットフォームSDKでのビルド中に早期にエラーが発生します：** でインストールされた Visual Studio、Windows SDK または Xcode がエンジンの最小要件より古いか、またはランチャーエンジンでコンソールプラットフォームを使用している場合です。
- **最初のクックが非常に時間がかかる：** シェーダーおよびすべてのアセットは最初から完全に再コンパイルされ、その後のコンパイルはインクリメンタルです。最初のコンパイルが遅いのは問題ではありません。コンパイルログが成長しているのを確認してください。
- **ブループリントのネイティブ化を期待している：** これは UE5 で削除されました。プロファイルを設定し、ホットロジックを C++ に移動してください。

## 参考資料

- Epicドキュメント：[プロジェクトのパッケージング](https://dev.epicgames.com/documentation/unreal-engine/packaging-your-project), [ビルド操作：クック、パッケージング、デプロイ](https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine), [Zenserverをクック出力ストアとして使用](https://dev.epicgames.com/documentation/unreal-engine/using-zen-storage-server-as-cooked-output-store-for-unreal-engine), [アンリアル・オートメーション・ツールの概要](https://dev.epicgames.com/documentation/unreal-engine/unreal-automation-tool-overview-for-unreal-engine)。

## 関連 Skills

- `steam-publish` / `itch-publish`: アーカイブされたビルドのアップロード
- `unreal-cpp-gameplay`: コンパイルエラーと自動テスト
- `performance-optimization`: パッケージされたビルドのプロファイリング

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- 現在のリリース: UE 5.8 (5.8.4 ホットフィックス、2026年10月)；UE 5.9 はプレビュー中で、実験的な WebAssembly ターゲットと WebGPU レンダリングを追加
- UE 5.8 Windows: Visual Studio 2022 17.14 以降（2026年以降を推奨）、MSVC 14.38 以上（14.50 以上を推奨）、Windows SDK 10.0.22621.0 以上（10.0.26100.0 がデフォルト）。macOS: Xcode 15.2 以上（15.4 以上を推奨）。Linux: clang 20.1.8。その他のプラットフォームについては、リリースノートのプラットフォーム SDK アップグレード表を参照
- UE 5.8 では、Windows on Arm 用のゲームビルドを実験的に提供：`-clientarchitecture=arm64`、または `arm64+x64` による並列実行用のエクスイキュブル。5.8 ではエディタ自体が Arm64 で動作しない
- UE 5.8ではゼンサーバーをデフォルトのコンパイル出力ストアとして設定しています。以前にゼンサーバーを無効にしていたプロジェクトは、その設定を維持します。
- ソース： [UE 5.8 リリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8), [UE 5.9 プレビューリリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes), [5.8.4 ヒートフィックスアナウンスメント](https://forums.unrealengine.com/t/5-8-4-hotfix-released/2842775).
