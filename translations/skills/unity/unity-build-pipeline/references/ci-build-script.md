<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# CI / ヘッドレスビルドスクリプト (Unity 6.3 LTS)

`unity-build-pipeline` の深さ：コマンドライン引数を受け取る再利用可能なエディタビルドスクリプトで、バージョンをスタンプし、適切な終了コードを返す。`ScriptReference/BuildPipeline.BuildPlayer`、`ScriptReference/EditorUserBuildSettings.SwitchActiveBuildTarget` および 6000.3 マニュアルページ「エディタコマンドライン引数」で検証済み。

コンテンツ：[パラメータ化されたビルドメソッド](#a-parameterised-build-method) · [CI から呼び出し](#invoking-from-ci) · [スクリプトなしで保存されたビルドプロファイルをビルド](#building-a-saved-build-profile-with-no-script) · [Addressablesコンテンツのビルド](#addressables-content-build-when-used) · [注意事項](#gotchas)

**Unity の独自の `-buildTarget` フラグでプラットフォームを選択し、スクリプト内部から選択しない。** `EditorUserBuildSettings.SwitchActiveBuildTarget` はバッチモードでは利用できません：プラットフォームの切り替えにはスクリプトの再コンパイルが必要であり、その処理は `-executeMethod` のコードが実行中の間には起こり得ません。`-buildTarget` はそのプラットフォームでエディタを起動させ、その際にスクリプトが正しい `UNITY_*` デフィネーションでコンパイルされるようにします。その値は、`win64`、`osxuniversal`、`linux64`、`android`、`ios` および `webgl` といった小文字名です。

## パラメータ化されたビルドメソッド

```csharp
using System;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class CIBuild
{
    // Invoke with: -buildTarget win64 -executeMethod CIBuild.Run -out Builds/Game.exe -appVersion 1.2.3
    public static void Run()
    {
        string[] args = Environment.GetCommandLineArgs();

        if (!HasArg(args, "-buildTarget"))
        {
            // Without it the build silently uses whatever platform the project was last on.
            Debug.LogError("[CIBuild] pass -buildTarget <name> so the Editor starts on that platform");
            EditorApplication.Exit(2);
            return;
        }

        string outPath = ArgValue(args, "-out", "Builds/Game.exe");
        string version = ArgValue(args, "-appVersion", PlayerSettings.bundleVersion);
        bool   dev     = HasArg(args, "-dev");

        // Already switched by -buildTarget at startup, with matching script defines.
        BuildTarget target = EditorUserBuildSettings.activeBuildTarget;

        PlayerSettings.bundleVersion = version;   // stamp the version into the player

        var options = new BuildPlayerOptions
        {
            scenes = EnabledScenes(),
            locationPathName = outPath,
            target = target,
            options = dev ? BuildOptions.Development : BuildOptions.None,
        };

        BuildReport report = BuildPipeline.BuildPlayer(options);
        BuildSummary s = report.summary;

        if (s.result == BuildResult.Succeeded)
        {
            Debug.Log($"[CIBuild] OK {target} {version} -> {outPath} ({s.totalSize} bytes)");
            EditorApplication.Exit(0);            // explicit success exit code for CI
        }
        else
        {
            Debug.LogError($"[CIBuild] FAILED: {s.totalErrors} errors, result={s.result}");
            EditorApplication.Exit(1);            // non-zero fails the pipeline
        }
    }

    private static string[] EnabledScenes() =>
        EditorBuildSettings.scenes.Where(sc => sc.enabled).Select(sc => sc.path).ToArray();

    private static int IndexOf(string[] args, string key) =>
        Array.FindIndex(args, a => string.Equals(a, key, StringComparison.OrdinalIgnoreCase));

    private static bool HasArg(string[] args, string key) => IndexOf(args, key) >= 0;

    private static string ArgValue(string[] args, string key, string fallback)
    {
        int i = IndexOf(args, key);
        return (i >= 0 && i + 1 < args.Length) ? args[i + 1] : fallback;
    }
}
```

## CI から呼び出し

```bash
# No -quit needed: the method ends the process itself with EditorApplication.Exit.
Unity -batchmode -nographics \
  -projectPath "$CI_PROJECT_DIR" \
  -buildTarget win64 \
  -executeMethod CIBuild.Run \
  -out "Builds/Win/Game.exe" -appVersion "1.2.$BUILD_NUMBER" \
  -logFile - || exit 1
```

- `-logFile -` を stdout にパイプし、CI が Unity ログをキャプチャできるようにする。
- `EditorApplication.Exit(code)` 内部のメソッドは終了コードを設定する信頼できる方法であり、未キャッチ例外も終了コード 1 で終了するが、`-quit` が `Debug.LogError` を終了した後は 0 が返される。
- エディタの起動ごとに1つのプラットフォームが使用されます：別の`-buildTarget`を指定してコマンドを再実行することで、次のプラットフォームを指定してください。
- クリーンなランナー上でビルドする前に、ライセンスタイプによってサポートされているプロビジョニングフローを使ってUnityライセンスを有効化してください。Unityの認証フラグ(`-username`/`-password`/`-serial`)はプロセス引数またはログに値を公開できます；実際の認証情報はコミットせず、シェル履歴に貼り付けてはいけません。アクティベーションシークレットはそのステップに限定し、プロビジョニングフローによって作成されたライセンスファイルも保護してください。

### スクリプトなしで保存されたビルドプロファイルをビルド

チームがビルドプロファイル資産にプラットフォーム設定を保持している場合、Unityはそのプロファイルを直接ビルドできます。

```bash
Unity -batchmode -nographics -quit \
  -projectPath "$CI_PROJECT_DIR" \
  -activeBuildProfile "Assets/Settings/Build Profiles/WindowsRelease.asset" \
  -build "Builds/Win/Game.exe" \
  -logFile -
```

`-activeBuildProfile`はプロジェクトルートからの相対パスを指定し、プロファイルのスクリプティング定義をコンパイル前に追加します（既存の定義を削除しません）。`-executeMethod`を使用して`-build`を代替すると、メソッドが実行される前に定義がコンパイルされます。その後、`BuildPipeline.BuildPlayer(new BuildPlayerWithProfileOptions { buildProfile = ..., locationPathName = ... })`でビルドを行うことで、プロファイル自体のシーンリストと設定が使用されます。

## Addressablesコンテンツのビルド（使用時）

```csharp
using UnityEditor.AddressableAssets.Settings;

// Build the Addressables content bundles BEFORE the player build, or runtime loads fail.
public static void BuildContent()
{
    AddressableAssetSettings.BuildPlayerContent(out var result);
    if (!string.IsNullOrEmpty(result.Error))
        throw new System.Exception($"Addressables build failed: {result.Error}");
}
```

プロジェクトの**プレイヤーのビルド時にAddressablesをビルドする**設定がオンであっても、CIを明示的に呼び出してください：その設定が「グローバル設定を使用」とされている場合、回答は各マシンのエディタ設定から来るので、クリーンなランナーはコンテンツビルドをスキップする可能性があります。

## 注意事項

- 電話しないでください  `EditorUserBuildSettings.SwitchActiveBuildTarget`バッチモードでは、そこでは利用できません。 使用  `-buildTarget`(または `-activeBuildProfile`) コマンドライン上。
- 読む orgs 経由  `Environment.GetCommandLineArgs()`含まれる Unity独自の旗。 カスタムキーの名前で、実際のキーと衝突できないようにします  Unity引数 (`-buildTarget`, `-build`,  `-quit`そして  `-version`すべて撮影されます。  `-version`エディタのバージョンを印刷し、構築せずに終了します。 `-out`,  `-appVersion`そして  `-dev`自由です。
- ビルドサーバーはプラットフォームモジュールがインストールされている必要があります（e.g。IL2CPPツールチェーン、Android SDK/NDK）または、ツールチェーンエラーでビルドが遅れて失敗します。
