<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity C# スクリプティング (MonoBehaviour)

Unity 6.3 LTS (6000.3) および C# 9 における .NET スタンドアード 2.1 用に正しいプレイシナリオスクリプトを書く。プロジェクトの `.meta` ファイルを損なわず、エディタを開けずにコンパイルおよび動作を検証する。

## 使いどころ

- `MonoBehaviour` の作成または修正：ライフサイクルコールバック、コンポーネント参照、シリアル化されたフィールド、コルーチン、`async` と `Awaitable`。
- ファイルシステムからスクリプトやアセットを生成・移動・リネーム・削除する。
- ターミナルまたはCIからUnityプロジェクトをコンパイルまたはテストする場合、任意のUnityスキルについて。
- プロジェクトには`Assets/`、`ProjectSettings/`および`*.cs`ファイルが含まれる。

**使用しない場合：** の剛体と衝突反応 → `unity-physics`；プレイヤー入力の読み取り → `unity-input-system`；共有データ資産および設定 → `unity-scriptableobjects`；アニメーターのパラメータ → `unity-animation`；プレイヤーの構築 → `unity-build-pipeline`.

## 作業手順

1. **プロジェクトのバージョンをまず確認する。** `ProjectSettings/ProjectVersion.txt` は エディタバージョンを提供する；`Packages/manifest.json` は パッケージを更新する；どの `*.asmdef` ファイルも 新しいスクリプトがどのアセンブリに属するかを示す．プロジェクトのバージョンを維持する 限り、アップグレードを要求されない限り．Unity 6 エディタ以外の 6000.3 では、不明な API については、そのバージョンのドキュメントを確認する：メンバーを grep `https://docs.unity3d.com/<major.minor>/Documentation/ScriptReference/xrefmap.yml` で検索し、`https://docs.unity.com/en-us/engine/<major.minor>/script-reference/` のページ（例：`unityengine/rigidbody2d/addforce.md`）を参照する．Unity 6 以前は
   `https://docs.unity3d.com/<major.minor>/Documentation/ScriptReference/<Class>.<Member>.html`
   代わりに、パッケージドキュメントは`Library/PackageCache/<package>@*/Documentation~/`に記載されている。
2. **目的に応じてコールバックを選択する。** `Awake` は 自分のコンポーネントへの参照をキャッシュする；`OnEnable`/`OnDisable` は サブスクライブおよびアンサブスクライブを行う；`Start` は 他のオブジェクトの `Awake` に依存するものを接続する；`FixedUpdate` は 物理ボディ；`LateUpdate` は 移動に従って追従する（カメラ）．
3. **`[SerializeField] private`を使用してチューニングを公開する。** デザイナーが編集できるようにし、他のコードがアクセスできないようにする。シンプルなクラスは`[System.Serializable]`を設定しなければ表示されません。
4. **すべてのファイルをその`.meta`と共に移動する。** `.meta` はアセットのGUIDを保持します。新しい`.meta`を作成すると、新しいGUIDが生成され、古いインスタンスへのすべての参照が「スクリプトが見つかりません」と表示されます。新しいファイルは`.meta`を必要とせず、Unityは次回インポート時に自動でファイルを作成します。各`MonoBehaviour`または`ScriptableObject`クラスは、同じ名前のファイルに保存してください。
5. **チェックツールを実行する。** `python scripts/check_unity_project.py <project-dir>` (`--json` は マシン可読出力用)．すべての `ERROR` を修正する（重複または形式が不正なGUID、ファイルが移動されたがその `.meta` が失われた、スクリプト参照が欠落した）そして再実行し、終了コードが 0 になるまで繰り返す．このスキルのディレクトリから実行するか、インストールパスを解決する必要がある；Python 3.10+ が必要であり、テキストシリアル化されたアセットを読み取り、書き出さない．`--help` は 検査項目と終了コードをリストアップする．
6. **コンパイルする。** Unity CLI と準備されたエディタがあれば`unity recompile --project-path    <project>`；そうでなければ、バッチモードインポートと`grep -E "error CS[0-9]{4}"`のログを確認します。
7. **動作を検証する**で  EditModeまたは  PlayModeテストするか、実行中のエディターから値を読み返すか `unity command script eval`. 読む  `references/agent-checks.md`正確なコマンドについては、テストです  `.asmdef`そして結果の読み方。 どのチェックが実行され、どのチェックが実行できなかったかを報告します。

## パターン

### 1. リファクタリングに耐えるシリアル化されたフィールド

```csharp
using UnityEngine;
using UnityEngine.Serialization;

public class Turret : MonoBehaviour
{
    [SerializeField, Range(0.1f, 5f)] private float fireInterval = 0.5f;

    // Renamed from "range": without this attribute every scene and prefab loses the value.
    [FormerlySerializedAs("range")]
    [SerializeField] private float maxRange = 12f;

    [System.Serializable]
    public class Stats { public int hp = 100; public int armor = 0; }

    [SerializeField] private Stats stats = new();
}
```

### 2. 精確に停止できるコルーチン

```csharp
private Coroutine _spawnLoop;

private void OnEnable()  => _spawnLoop = StartCoroutine(SpawnLoop());
private void OnDisable() { if (_spawnLoop != null) StopCoroutine(_spawnLoop); }

private System.Collections.IEnumerator SpawnLoop()
{
    var wait = new WaitForSeconds(1f);   // allocate once, reuse
    while (true) { Spawn(); yield return wait; }
}

private void Spawn() { }
```

`async`/`await`における`Awaitable`の場合、実行順序およびカスタムyieldインストラクションについては`references/lifecycle-and-coroutines.md`を参照。

## 注意事項

- **`?.`および`??`が破壊されたオブジェクト上に存在する。** Unity は `==` を上書きし、破壊されたオブジェクトは `null` と等しくなりますが、`?.`、`??`、`is null` はその上書きをスキップし、現実の参照を確認します。`if (target)`または`target == null`を使用して、`UnityEngine.Object`から派生したすべてのクラスに適用してください。
- **シリアル化されたフィールドの名前を変更すると、その保存された値が消える。** 名前を変更したとき、`[FormerlySerializedAs("old")]` (名前空間 `UnityEngine.Serialization`) を追加する。
- **リファクタリング後に「スクリプトが見つかりません」エラーが発生する。** `.meta` が残り、再生成された、またはクラス名がファイル名と一致しなくなった。チェックツールはこれらすべてを報告する。
- **`Update`における物理。** フォースまたは`MovePosition`が`FixedUpdate`の外側にあると、ジャッジが発生し、フレームレートに依存します。入力は`Update`で読み取り、`FixedUpdate`で適用します。
- **オブジェクト間の順序。** すべての `Awake` 関数呼び出しの終了が、`Start` すべての呼び出しの前に完了するが、`Awake` の間の順序および `Start` の間の順序は、スクリプト実行順序が設定されていない限り未定義である。オブジェクト間の接続は `Start` で行う。
- **コルーチンはGameObjectが無効化されたときに停止する。** `SetActive(false)` はそれらを終了させます。コンポーネントの`enabled = false`だけを設定しても終了しません。必要であれば`OnEnable`で再起動します。
- **`async`メソッドはそのオブジェクトが破壊された後も実行を続ける。** `destroyCancellationToken` を `Awaitable` に渡すと待機（それらは`OperationCanceledException`を投げます）し、それぞれの`Awaitable`インスタンスは一度だけ待機されます：これらはプールされています。
- **`FindObjectOfType`/`FindObjectsOfType`における古びた警告** は 6.3 以降で `FindAnyObjectByType` または `FindObjectsByType(FindObjectsSortMode.None)` を使用します。6.4 以降では `FindFirstObjectByType` および `FindObjectsSortMode` オーバーロードは廃止されており、`FindAnyObjectByType` および `FindObjectsByType<T>()` を使用してください。これらすべてはシーンをスキャンし、結果をキャッシュします。
- **ホットパスで繰り返し`GetComponent`が発生**: `Awake` に安定した参照をキャッシュし、一時的な検索がボトルネックであると判断する前にプロファイリングを行ってください。
- **最初の`Update`は`Start`と同時にフレーム内で実行可能**: 他のオブジェクトが後に設定するフィールドを保護してください。

## 参考資料

- コマンドラインからプロジェクトをコンパイルまたはテストする際、Unity CLIコマンド、バッチモードコマンド、アセンブリファイルのテスト、ログの場所、NUnit結果の読み方を`references/agent-checks.md`で確認
- コールバック間の順序が重要、またはコルーチンのyieldインストラクション、`CustomYieldInstruction`および`Awaitable`のコルーチン待機の同等機能において`references/lifecycle-and-coroutines.md`を確認
- `scripts/check_unity_project.py`: ステップ5で実行し、ブラックボックスとして`--help`を使用してソースコードを読む

## 関連 Skills

- `unity-physics`: `Rigidbody`、衝突判定および`FixedUpdate`の運動
- `unity-input-system`: これらのスクリプトにプレイヤー入力の読み取り
- `unity-scriptableobjects`: スクリプト間でシングルトンを使わずにデータを共有

## バージョンに関する注意

最終確認日: 2026-11-30、Unity 6000.3.29f1 に対して。

- 6.3以降、`FindObjectsOfType`は古びており、6.4以降、`FindFirstObjectByType`および`FindObjectsByType(FindObjectsSortMode)`も古びる。ソース: Unity C#リファレンス、`Runtime/Export/Scripting/UnityEngineObject.bindings.cs`タグ6000.3.29f1および6000.4.12f1 (https://github.com/Unity-Technologies/UnityCsReference)
- `?.`/`??` の注意点：スクリプト API `Object` ページ (https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/object).
- イベントの順序：https://docs.unity.com/en-us/engine/6000.3/manual/scripting/managing-update-order/execution-order
- Unity CLI 1.1.0 および `com.unity.pipeline` 1.0. 1. エクスイットコード：https://docs.unity.com/en-us/unity-cli/reference/output-formats. コマンド：
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
- テストランナーのコマンドライン (`-runTests` は `-quit` をサポートしていない)：
  https://docs.unity.com/en-us/engine/6000.3/manual/programming-environment/test-framework-introduction/reference-command-line
