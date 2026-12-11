<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity ビルドパイプライン

Unity 6.3 LTSプレイヤービルドの設定、スクリプト、自動化：シーン、プラットフォームターゲット、スクリプティングバックエンド、削除処理、ヘッドレス/CIビルド。ターゲット**Unity 6.3 LTS (6000.3)**。

## 使いどころ

- ビルド設定／プロファイルの設定、プラットフォームおよびスクリプティングバックエンド（Mono と IL2CPP）の選択、マネージドストリッピングによるビルドサイズの削減、繰り返し可能なビルドをスクリプトで実行する `BuildPipeline.BuildPlayer`、または CI／ヘッドレスビルドを接続する場合に使用する。
- プロジェクトに `ProjectSettings/EditorBuildSettings.asset` または CI ビルドスクリプトが存在する場合に使用する。

いつ  *否定*使用する:** 著者作成  CIサービス設定 エンドツーエンドは DevOpsこのスキルは以下のスキルをカバーしています Unity-サイドビルド  APIおよび設定。 コンソール/プラットフォーム認証の詳細はプラットフォームです。 NDA領土。 ストアフロントの投稿 →  `steam-publish`/ `itch-publish`. ビルド、  APKまたは大きすぎるWebビルド(アセット、圧縮、プラットフォームあたりのサイズ設定) → `unity-build-size`ここにストリッピング作業が戻っています。

## コアワークフロー

1. **作成するシーンをリストアップする** (ファイル → ビルドプロファイル → シーンリスト、または `EditorBuildSettings.scenes`)。リストに記載されており、有効なシーンのみが配布される。シーン0はスタートシーンである。ビルドプロファイルアセットは独自のシーンリストを保持できる（設定に追加 → シーンリスト）；その場合、そのプロファイルが自らのリストを構築し、グローバルリストを参照しない。
2. **プラットフォームターゲットを選択** および必要に応じてアクティブなビルドターゲットを切り替える (`BuildTarget` / `EditorUserBuildSettings`）。バッチモードでは、コマンドラインに `-buildTarget <name>` を渡す。`SwitchActiveBuildTarget` はそのモードでは利用不可。
3. **スクリプティングバックエンドを選択** (プレイヤー設定): **Mono** (高速反復、デスクトップ) と **IL2CPP** (AOT C++; 複数プラットフォームで必要、パフォーマンスが優れるが逆転が難しい)。IL2CPP はプラットフォームの C++ ツールチェーンをインストールする必要がある。 (補足: Unity は **CoreCLR** バックエンドを、現代的な .NET ランタイムとして Mono の代替として開発中だが、Unity 6.7 バータイプではまだ *experimental* であり、デスクトップ専用であり、生産環境に適さないと記載されているため、LTS 6.3 においては Mono と IL2CPP の選択が続く。)
4. **サイズ/パフォーマンスを調整:** の管理削除レベルを設定（無効（モノレシーバーのみ）→ 最小（IL2CPP のデフォルト）→ 中間 → 高い；Unity 6.3 で低レベルが廃止されるため、スキップ）、反射のみのコードを `link.xml` で保護する。各プラットフォームごとに品質設定を設定する。
5. **ビルドをスクリプト化** と `BuildPipeline.BuildPlayer(BuildPlayerOptions)` および **返された `BuildReport` を確認する** — 非`Succeeded` の結果は、パイプラインを通過させない。
6. **ヘッドレスで実行** を CI で `-batchmode -quit -executeMethod` に設定し、終了コードを確認する。
7. **確認** 実際の出力が実行されている（プレイヤーを起動する）こと、単にビルドが例外を投げずに終了しただけであることを確認する。

## パターン

### 1. ビルド結果のチェック付きスクリプト化ビルド

```csharp
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class BuildScript
{
    [MenuItem("Build/Windows x64")]
    public static void BuildWindows()
    {
        var options = new BuildPlayerOptions
        {
            scenes = new[] { "Assets/Scenes/Main.unity", "Assets/Scenes/Level1.unity" },
            locationPathName = "Builds/Windows/Game.exe",
            target = BuildTarget.StandaloneWindows64,
            options = BuildOptions.None,            // add BuildOptions.Development for a dev build
        };

        BuildReport report = BuildPipeline.BuildPlayer(options);
        BuildSummary summary = report.summary;

        if (summary.result != BuildResult.Succeeded)
            throw new System.Exception($"Build failed: {summary.totalErrors} errors");
        Debug.Log($"Build OK: {summary.totalSize} bytes in {summary.totalTime}");
    }
}
```

### 2. ヘッドレス / CI インベイクション

```bash
# Exit code is 0 on success; -quit ensures the editor closes; -nographics for build servers.
# -buildTarget makes the Editor start on that platform, so scripts compile with its defines.
Unity -batchmode -quit -nographics \
  -projectPath "/path/to/Project" \
  -buildTarget win64 \
  -executeMethod BuildScript.BuildWindows \
  -logFile -
```

### 3. 保存されたビルドプロファイルを作成

```csharp
using UnityEditor;
using UnityEditor.Build.Profile;
using UnityEditor.Build.Reporting;

public static class ProfileBuild
{
    [MenuItem("Build/Windows Release Profile")]
    public static void Build()
    {
        var profile = AssetDatabase.LoadAssetAtPath<BuildProfile>(
            "Assets/Settings/Build Profiles/WindowsRelease.asset");
        var options = new BuildPlayerWithProfileOptions
        {
            buildProfile = profile,                 // platform, scene list, defines from the asset
            locationPathName = "Builds/Windows/Game.exe",
            options = BuildOptions.None,
        };
        BuildReport report = BuildPipeline.BuildPlayer(options);
        if (report.summary.result != BuildResult.Succeeded)
            throw new System.Exception($"Build failed: {report.summary.totalErrors} errors");
    }
}
```

### 4. 削除されたコードを `link.xml` で保護

```xml
<!-- Assets/link.xml — keep types the linker can't see are used (reflection, JSON, plugins). -->
<linker>
  <assembly fullname="MyGameRuntime" preserve="all"/>
</linker>
```

## 注意事項

- **エディタでシーンが読み込まれているが、ビルドでは存在しない** がシーンリストに含まれていない（ファイル → ビルドプロファイル → シーンリスト、またはビルドプロファイル自体のリスト）か、無効になっている。`SceneManager.LoadScene` はリストに含まれるシーンのみを認識する。
- **IL2CPP ビルドが新規マシンで失敗**— プラットフォーム  C++ツールチェーン()e.g. Windowsビルドツール、Android NDK) はインストールされていない。 モノにはそのような要件はありません。
- **`MissingMethodException` / `TypeLoadException` だけがビルド中に存在** — マネージドストリッピングにより、リフレクションのみのコードが削除されました。ストリッピングレベルを下げたり、`link.xml` preserve entry を追加してください。
- **"BuildPlayer が返された" を成功と扱う** — `BuildReport.summary.result`を常に確認してください。エラーが返ることがあります。
- **Addressablesコンテンツが古くなっている／存在しない** — Addressables (`com.unity.addressables`) コンテンツは、ビルド → Addressables または `AddressableAssetSettings.BuildPlayerContent` で構築される。**プレイヤーのビルド時にAddressablesをビルドする** 設定により、プレイヤーのビルド中に構築可能だが、「グローバル設定を使用」に設定された場合、各マシンのプレファレンスに依存するため、CI で明示的にコンテンツを構築し、プロファイルのロードパスを確認する。
- **ビルドプラットフォームのコードがコンパイルできなかった** — スクリプトされた `BuildPlayer` がアクティブでないターゲットに設定されている場合、アクティブプラットフォームの `UNITY_*` デフィネーションを保持し、デフィネーションの変更はドメイン再読み込み後に適用される。プラットフォームをまずエディタで切り替えるか、`-buildTarget`（バッチモード）で起動する。
- **Google Playがアップロードを拒否した** — 2026-08-31 以降、新アプリおよびアップデートは API レベル36以上に必須となる。プロジェクトが古いレベルをピンしている場合、プレイヤー設定 → その他設定 → ターゲット API レベルを確認する。
- **グローバルリストに追加したシーンがビルドに無視されている** — ビルドするビルドプロファイルは独自のシーンリストを持つ。そのリストを編集する。シーンリストが存在しないプロファイルは、グローバルリストを使用する。
- **開発ビルドを配布する** — `BuildOptions.Development` はプロファイリング／デバッグに使用され、速度が遅い；リリース時には `BuildOptions.None` を使用する。

## 参考資料

- 完全な**マルチプラットフォーム CI ビルドスクリプト**（各プラットフォームごとの`-buildTarget`、バージョンスタンピング、引数解析、終了コード）について、コマンドラインからBuild Profileを作成する方法、およびAddressablesコンテンツビルド呼び出しについて、`references/ci-build-script.md`を参照してください。
- 主要ドキュメント: `ScriptReference/BuildPipeline.BuildPlayer`, `ScriptReference/BuildPlayerWithProfileOptions`, マニュアルページ "エディタコマンドライン引数" および "ビルド中のシーン管理"、および Unity マニュアルのビルドセクション（プレイヤー設定、管理コードの削除）。将来の CoreCLR バックエンドについては、`https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/scripting-backends/coreclr` にある実験的ノートを参照。

## 関連 Skills

- `steam-publish` / `itch-publish` — あなたがビルドしたプレイヤーを配布する。
- `unity-csharp-scripting` — ビルドスクリプトが使用するエディタスクリプト規約。
- `unity-build-size` — ビルドの大きさを決定する要素を特定し、縮小する、APK または Web ビルド。
