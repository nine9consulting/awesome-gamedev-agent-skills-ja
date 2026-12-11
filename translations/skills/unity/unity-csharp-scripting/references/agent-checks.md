<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unityの変更をクリックせずに確認（Unity 6.3 LTS）

`unity-csharp-scripting`の深さと、他のUnityスキルが参照する設定。変更を証明するための最も安いチェックを実行し、どのチェックが実行されたかを報告する。

## コンテンツ

- チェック順序
- パスA：Unity CLI および接続されたエディタ
- パスB：バッチモード、CLIなし
- テストアセンブリ
- 結果の読み取り
- ただ人間が判断できる場合

## チェック順序

1. `python scripts/check_unity_project.py <project>`：`.meta`、GUID、スクリプトの欠落エラー。Unityは不要。
2. コンパイルチェック：`error CS`行なし。
3. EditModeテスト：論理部分、ScriptableObjectデータ、アセットコンテンツ。
4. PlayModeテスト：物理、アニメーション、入力、NavMesh、フレームが必要なすべての項目。
5. 実行中のエディタからライブ状態を読み取る（パスAのみ）
6. ユーザーに見せてもらい、数値を報告してもらう

まず`ProjectSettings/ProjectVersion.txt`を読み込み（`m_EditorVersion`）、そのEditorバージョンを使用する。新しいEditorで開かれたプロジェクトは自動でアップグレードされ、ユーザーが明示的に要求していない。

## パスA：Unity CLI および接続されたエディタ

`unity --version`が動作し、プロジェクトに`com.unity.pipeline`パッケージ（`Packages/manifest.json`）が存在する場合にのみ利用可能。コマンドやフラグはリリースごとに変更されるため、`unity command --query <word>`でコマンドを検索し、`<command> --help`でフラグを確認し、出力の解析時に`--format json`を追加する。

```bash
unity status --project-path <project>                  # is this project's Editor ready?
unity recompile --project-path <project>               # compile errors, no build
unity test <project> --mode EditMode --output editmode.xml
unity command script eval --project-path <project> --code 'return Application.unityVersion;'
unity command console get --project-path <project>     # recent Console output
```

- `script eval`はEditor内でC#を実行し、`return x;`の値をJSONとして返す。`UnityEngine`、`UnityEditor`、`System.Linq`、`System.Collections.Generic`は既にインポートされている。状態の読み取り（フィールド値、コンポーネントの設定、アセットのコンテンツ）に利用可能。プロジェクトの編集はファイルに残すことで、バージョン管理に反映される。
- `unity test`がテスト実行後に失敗した場合（リトライでも同じ結果）、8を返し、実行が終了しなかった場合（コンパイルエラー、ライセンスなし、Editorクラッシュ、タイムアウト）は6を返す。結果を確認する前に、6の原因を修正する。
- 複数のEditorが開いている場合、`--project-path`を常に通過させる。そうでなければCLIは現在のディレクトリを含むプロジェクトのEditorを選択し、別のチェックアウトの可能性がある。
- コンパイルエラーで起動したEditorはSafe Modeに移行し、コマンドを実行できない。その際、`unity status`はエラーをリストアップする。ファイルを修正し、再実行する。
- CLI（`curl -fsSL https://unity.com/install.sh | bash`）またはパッケージ（`unity pipeline install`）のインストールにより、ユーザーのマシンまたはプロジェクトが変更されるため、事前に確認を行う。

## パスB：バッチモード、CLIなし

エディタバイナリは、バージョン `ProjectVersion.txt` の Unity ハブインストールフォルダにあります。その場所が明らかでない場合は、ユーザーにパスを尋ねます。バッチモードでは、すでにエディタで開いているプロジェクトを開くことができません。そのため、まずそのプロジェクトを閉じてください、またはパスAを使用してください。

```bash
# Compile check: imports the project, compiles scripts, exits.
"$UNITY" -batchmode -nographics -quit -projectPath "$PROJECT" -logFile "$PWD/compile.log"
grep -E "error CS[0-9]{4}" compile.log

# Tests: no -quit, the test runner exits by itself when it finishes.
"$UNITY" -batchmode -nographics -projectPath "$PROJECT" -runTests \
  -testPlatform EditMode -testResults "$PWD/editmode.xml" -logFile "$PWD/tests.log"
```

`-testPlatform PlayMode` を PlayMode のテストに、`-testFilter <regex>` をサブセット実行に使用します。`-testResults` および `-logFile` については絶対パスを指定してください。

インタラクティブセッションのエディタログは、`~/.config/unity3d/Editor.log`（Linux）、`~/Library/Logs/Unity/Editor.log`（macOS）または `%LOCALAPPDATA%\Unity\Editor\Editor.log`（Windows）にあります。Unity 6.5以降では、Use Global Editor Log または `-useGlobalLog` が設定されていない場合に限り `<project>/Logs/Editor.log` になります。`Application.consoleLogPath` はそのパスを返します。`error CS` およびあなたの独自の `Debug.Log` タグをグリープで検索してください。

## テストアセンブリ

テストはそれぞれのアセンブリ定義に存在します。フォルダとファイルを直接作成してください。次回インポート時に Unity が `.meta` ファイルを書き出します。

`Assets/Tests/EditMode/EditModeTests.asmdef`:

```json
{
  "name": "EditModeTests",
  "references": ["UnityEngine.TestRunner", "UnityEditor.TestRunner", "Game"],
  "includePlatforms": ["Editor"],
  "overrideReferences": true,
  "precompiledReferences": ["nunit.framework.dll"],
  "autoReferenced": false,
  "defineConstraints": ["UNITY_INCLUDE_TESTS"]
}
```

PlayMode テストでは、`"includePlatforms": []` を持つ別のフォルダを作成し、`UnityEditor.TestRunner` を `references` からドロップしてください。

`"Game"`プロジェクト自身のランタイムアセンブリです。 アセンブリ定義では、事前定義された値を参照することはできません `Assembly-CSharp`つまり、ゲームスクリプトに「いいえ」がある場合  `.asmdef`しかし、それらの周りに1つ追加するか(より大きな変更点:最初に尋ねる)か、テストでエンジンの種類やオブジェクトをテストに保存してください。

最小限の PlayMode テスト：

```csharp
using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

public class SmokeTests
{
    [UnityTest]
    public IEnumerator BoxComesToRestOnFloor()
    {
        var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);   // top face at y = 0.5
        floor.transform.localScale = new Vector3(10f, 1f, 10f);
        var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
        box.transform.position = new Vector3(0f, 5f, 0f);
        box.AddComponent<Rigidbody>();

        yield return new WaitForSeconds(2f);

        Assert.That(box.transform.position.y, Is.EqualTo(1f).Within(0.1f));
    }
}
```

## 結果の読み取り

- 結果ファイルは NUnit 3 XML です。ルート `test-run` 要素には `result`、`total`、`passed`、`failed` が含まれており、各失敗した `test-case` には `failure/message` が存在します。その数値とメッセージを報告し、終了コードから「テストが通過」という結果だけを報告しないでください。
- 一時的削除  `Debug.Log`調査および投げ捨ての実験シーンを最後まで終える前に、どの検査が実行されたか、どのチェックが実行されなかったか、およびなぜ実行されたかをレポートで述べてください。

## ただ人間が判断できる場合

感覚、タイミング、視覚は目で確認が必要。明確で数値化可能な要件を設定する：「プレイモードに入り、5回ジャンプし、着地アニメーションが何回再生されたかを教えてください」というのが、「見た目が正しいか」を確認するより優れている。何か赤いコンソールテキストが出た場合は、その内容を確認する。
