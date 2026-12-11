<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# インタラクティブリブインディングとローカルマルチプレイ (Input System 1.x)

`unity-input-system` の深さ：実行時制御リブインディングとスプリットスクリーンでのローカルコラボレーション。APIは`com.unity.inputsystem` 1.x (`UnityEngine.InputSystem`)から。

## インタラクティブな再バインド（「キーを押して再バインド」）

`InputActionRebindingExtensions.PerformInteractiveRebinding` は、プレイヤーが操作する次の制御を監視し、そのバインディングをオーバーライドとして書き換える。

```csharp
using UnityEngine.InputSystem;

private InputActionRebindingExtensions.RebindingOperation _rebind;

public void StartRebind(InputAction action, int bindingIndex)
{
    action.Disable();                                    // must be disabled while rebinding
    _rebind = action.PerformInteractiveRebinding(bindingIndex)
        .WithControlsExcluding("<Mouse>/position")       // ignore noisy controls
        .OnMatchWaitForAnother(0.1f)
        .OnComplete(op =>
        {
            op.Dispose();                                // always dispose the operation
            action.Enable();
            SaveBindings(action.actionMap.asset);        // persist (see below)
        })
        .OnCancel(op =>                                  // e.g. the player pressed Escape
        {
            op.Dispose();
            action.Enable();
        })
        .Start();
}
```

- リバインドはアセットのデフォルト設定の上に **バインドオーバーライド** として保存され、アセットはディスク上に変更されない。
- 個別のバインディングを`action.RemoveBindingOverride(bindingIndex)`でリセットし、すべてのバインディングを`action.actionMap.RemoveAllBindingOverrides()`でリセットできる。
- 現在のバインディングテキストを`action.GetBindingDisplayString(bindingIndex)`で表示する。

## リブインディングの保存・読み込み

オーバーライドのみをJSONでシリアライズし、読み込み時にそれらを復元する：

```csharp
private const string Key = "input_rebinds";

void SaveBindings(InputActionAsset asset)
    => PlayerPrefs.SetString(Key, asset.SaveBindingOverridesAsJson());

void LoadBindings(InputActionAsset asset)
{
    if (PlayerPrefs.HasKey(Key))
        asset.LoadBindingOverridesFromJson(PlayerPrefs.GetString(Key));
}
```

`PlayerPrefs` はキーバインディングに適している。大きな保存データには`save-systems`のアプローチを使用する。

## ローカルマルチプレイヤーで`PlayerInputManager`を使用

スクリーン分割または共有スクリーンでの協力プレイの場合、`PlayerInputManager`コンポーネントとプレイヤー用プリファブを追加し、そのプレイヤーに`PlayerInput`を設定します。マネージャーは接続されたデバイスごとに1人のプレイヤーをスポーンします。

```csharp
using UnityEngine;
using UnityEngine.InputSystem;

public class CoopSpawner : MonoBehaviour
{
    private void OnEnable()  => PlayerInputManager.instance.onPlayerJoined += HandleJoin;
    private void OnDisable() => PlayerInputManager.instance.onPlayerJoined -= HandleJoin;

    private void HandleJoin(PlayerInput player)
    {
        // Each PlayerInput owns its paired device(s); player.playerIndex identifies them.
        Debug.Log($"Player {player.playerIndex} joined on {player.devices[0].displayName}");
    }
}
```

- **参加行動の設定**: プレイヤーの参加方法を制御する（ボタンが押されたときに参加、アクション時に参加、または `JoinPlayer` を介して手動参加）。
- 各`PlayerInput`は自動的に自身のデバイスを割り当てられるため、2つのゲームパッドが2人のプレイヤーを操作するようになります。
- 1人のプレイヤーごとにUIには`MultiplayerEventSystem`と`InputSystemUIInputModule`が必要です。

## 注意事項

- 常に`Dispose()`を`RebindingOperation`に`OnComplete`/`OnCancel`で行う必要があります。そうでなければ、リークが発生し、常にリスニングを続けます。
- アクションを無効化した後にリブインディングを行うこと。無効化されていないアクションに対してリブインディングを試みると例外が発生する。
- 複合バインディング(e.g. WASD)は複数のバインディングインデックスを持ちます。各部分をインデックスごとに個別に再バインディングする必要があります。複合のルートを用いてはいけません。
