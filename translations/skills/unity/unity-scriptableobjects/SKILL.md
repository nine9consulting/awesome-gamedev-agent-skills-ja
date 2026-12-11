<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity ScriptableObject アーキテクチャ

`ScriptableObject` アセットを使用してUnity 6.3 LTS (6000.3) で共有データを管理し、システムを分離するための構成、イベントチャネル、レジストリをプロジェクトアセットとしてシーンのシングルトンに置き換えることができます。SOアセットは、エディタなしで読み取り・検証できるYAMLファイルです

## 使いどころ

- デザイナーが編集可能な設定（武器性能、レベルデータ）、関連ないシステム間で共有される1つの値、送信者とリスナーが相互に参照すべきでない、シーンスキャンなしのアクティブオブジェクトのライブレジストリ。
- プロジェクトには`*.asset`ファイルが`: ScriptableObject`クラスによってバックアップされています

**使用しない場合：**の状態がGameObjectごとに異なる場合、MonoBehaviourに属するべきである。なぜなら、SOアセットはすべての参照者に共有されているため；進行状況の保存 → `save-systems`；アセットとして必要ない純粋なデータは`[System.Serializable]`クラスとして扱える

## 作業手順

1. **クラスを定義する** `ScriptableObject`を継承し、同じファイル名のファイルで`[CreateAssetMenu]`を設定することで、デザイナーがインスタンスを作成できるようになります。
2. **アセットを作成してください。** デザイナーは アセット > 新規を作成 メニューを使用する．コードから使用する場合は、エディタスクリプト（パターン3）を使用し、Unity が `.asset` とその `.meta` を有効な GUID で記録するようにする．新しい `.asset` ファイルを手書きで作成しない：`m_Script` GUID は スクリプトの `.meta` と一致しなければならない．
3. **参照してください。コピーは行わないでください。** MonoBehaviours は `[SerializeField]` の参照を保持する；すべての消費者が 同じデータを確認する．
4. **シリアル化されたフィールドに変更可能な実行時状態を含めないでください。** (`[System.NonSerialized]`) および プレイモード開始時にそれをリセットする（パターン2）なぜなら、プレイモードでのアセット編集はエディタに永続的に残るためである．
5. **ビルドにアセットが含まれていることを確認してください。** ビルド中にシーンに参照されているアセット、他のインクルードされたアセット、`Resources`フォルダ、またはAddressablesから参照されているアセットは、プレイヤーに含まれます。
6. **確認** 以下のチェックを行う。

## パターン

### 1. コンフィギュレーションアセット

```csharp
using UnityEngine;

[CreateAssetMenu(fileName = "WeaponData", menuName = "Game/Weapon Data")]
public class WeaponData : ScriptableObject
{
    public string displayName = "Pistol";
    public int damage = 10;
    public float fireRate = 0.25f;
    public GameObject projectilePrefab;
}
```

### 2. プレイ中にリセットされる共有実行時変数

```csharp
using UnityEngine;

[CreateAssetMenu(menuName = "Game/Float Variable")]
public class FloatVariable : ScriptableObject
{
    [SerializeField] private float initialValue;
    [System.NonSerialized] public float runtimeValue;   // never saved to the asset

    private void OnEnable()
    {
        runtimeValue = initialValue;
#if UNITY_EDITOR
        // With Reload Domain off, OnEnable does not run again on Play, so also reset there.
        UnityEditor.EditorApplication.playModeStateChanged -= ResetOnPlay;
        UnityEditor.EditorApplication.playModeStateChanged += ResetOnPlay;
#endif
    }

#if UNITY_EDITOR
    private void OnDisable() => UnityEditor.EditorApplication.playModeStateChanged -= ResetOnPlay;

    private void ResetOnPlay(UnityEditor.PlayModeStateChange change)
    {
        if (change == UnityEditor.PlayModeStateChange.ExitingEditMode) runtimeValue = initialValue;
    }
#endif
}
```

### 3. エディタコードからアセットを作成

`Editor`フォルダに配置してください。メニューから実行するか、Unity CLI で`unity command script eval --code 'WeaponAssets.CreateDefaults();'`を使用するか、または`-executeMethod WeaponAssets.CreateDefaults`でバッチモードで実行してください

```csharp
using UnityEditor;
using UnityEngine;

public static class WeaponAssets
{
    [MenuItem("Tools/Create Default Weapons")]
    public static void CreateDefaults()
    {
        if (!AssetDatabase.IsValidFolder("Assets/Data"))
            AssetDatabase.CreateFolder("Assets", "Data");

        var pistol = ScriptableObject.CreateInstance<WeaponData>();
        pistol.displayName = "Pistol";
        pistol.damage = 10;
        AssetDatabase.CreateAsset(pistol, "Assets/Data/Pistol.asset");   // writes .asset and .meta
        AssetDatabase.SaveAssets();
    }
}
```

既存のアセットをエディタコードで変更するには、`AssetDatabase.LoadAssetAtPath<WeaponData>(path)`で読み込み、フィールドを設定し、`EditorUtility.SetDirty(asset)`を呼び出し、その後`AssetDatabase.SaveAssets()`を実行します。`SetDirty`を省略すると、次の再読み込み時に変更が失われます

## 確認

- **エディタ不要：** SOアセットは YAML である。各 `.asset` は `MonoBehaviour:` ドキュメントを持ち、`m_Script: {fileID: 11500000, guid: ..., type: 3}`、`m_Name`、およびシリアル化フィールドごとに1行の記述 (`damage: 10` ) を持つ。値をグリップし、`unity-csharp-scripting` の `check_unity_project.py` を実行して、すべての `m_Script` GUID がスクリプトに解決されているかを確認する。
- **Unity CLI で準備されたエディタ：** 読み込んだ値を再び読み取ります：`unity command script eval --code 'return AssetDatabase.LoadAssetAtPath<WeaponData>("Assets/Data/Pistol.asset").damage;'`
- **テスト：** EditModeテストは、アセットを`AssetDatabase.LoadAssetAtPath`でロードし、その値を確認するか、イベントチャンネルを`ScriptableObject.CreateInstance`で試行できます（セットアップは`unity-csharp-scripting`にあります）。
- **プレイモードリセット：** ユーザーにプレイモードに入る・離れる操作を2回行い、インスペクタ上で表示されるアセットの値が変更されたかどうかを報告してください。

## 注意事項

- **プレイモードを離れた後に値が変更された場合。** プレイモードでのSOアセットの編集はエディタ内で継続（ビルドの再起動では保存されません）。変更可能な状態は`[NonSerialized]`フィールドに保持し、リセットしてください。
- **`OnEnable`リセットが動作しなくなりました** リロードドメインがオフ（Unity 6.6以降の新プロジェクトのデフォルト）の場合、Play時にロードされたSOは再生成されず、`OnEnable`は実行されません。また、`EditorApplication.playModeStateChanged`（パターン2）または静的`[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]`メソッドからリセットされます。
- **フィールドをリネームすると、すべてのアセット内のデータが削除されます。** アセットの名前を変更した際には`[UnityEngine.Serialization.FormerlySerializedAs("oldName")]`を追加してください。
- **アセンブリに関連付けられたスクリプトが読み込めません** クラス名がファイル名と異なる、スクリプトにコンパイルエラーがある、またはスクリプトの `.meta` GUID が変更されている.
- **オブジェクトごとの状態を想定しています** 2つのエネミーが1つのSOを参照している場合、そのSOの値が共有される。現在のHPは MonoBehaviour に保持する。
- **ビルドでは見つかりませんが、エディタでは問題ありません** ビルドに該当するアセットへの参照が含まれていないため、削除されました。シーンまたは参照されているアセットから参照を設定するか、`Resources`またはAddressablesを介して読み込みしてください。
- **`Update`はありません** SOは`Awake`、`OnEnable`、`OnDisable`、`OnDestroy`、そしてエディタ上で`OnValidate`および`Reset`されます。フレームコールバックは存在しません。
- **`CreateInstance`オブジェクトの漏れ** ランタイムで生成されたインスタンスはUnityオブジェクトです；使用終了後には`Destroy`してください。

## 参考資料

- 読む  `references/event-channels.md`イベントチャネルを追加する場合(a  `GameEvent`リスナー、型付きペイロード、または置き換えるランタイムセットの場合  `FindObjectsByType`スキャン。

## 関連 Skills

- `unity-csharp-scripting`：これらのアセット、テスト、および`.meta`チェックを行うMonoBehaviours
- `save-systems`：進行状況をディスクに書き込む
- `card-game`、`rpg`、`survival-crafting`：SOデータに基づくジャンル

## バージョンに関する注意

最終確認日：2026-11-11、Unity 6000.3.28f1 に対して．

- 手動："ScriptableObject" および "プレイモードに入る際、ドメイン再読み込みを無効化" (https://docs.unity.com/en-us/engine/6000.3/manual), スクリプティング API `ScriptableObject` `CreateAssetMenuAttribute` `AssetDatabase.CreateAsset` `EditorUtility.SetDirty` `Serialization.FormerlySerializedAsAttribute`
- `script eval` は `com.unity.pipeline` コマンドであり、1.0.1 と比較された
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
