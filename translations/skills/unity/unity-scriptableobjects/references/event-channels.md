<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# イベントチャネルおよび実行時セット (Unity 6.3 LTS ScriptableObjects)

`unity-scriptableobjects`の深さ：SOアーキテクチャを採用するチームの主な理由となる2つの解離パターン。UnityマニュアルScriptableObjectドキュメントに照らして確認済み。設計はオリジナルである。

## コンテンツ

- イベントチャネル（直接参照のない発行者／購読者）
- 型付きパラメータ
- 実行時セット／登録済み
- 注意事項

## イベントチャネル（直接参照のない発行者／購読者）

リーザー(e.g。プレイヤーが死亡した場合)とリスナー(UI、音声、スポナー)は、共有された`GameEvent`アセットを参照しており、互いに参照していない。Inspectorでアセットを追加・削除することで、システム間の接続を一括で管理できる。

```csharp
using System.Collections.Generic;
using UnityEngine;

[CreateAssetMenu(menuName = "Game/Events/Game Event")]
public class GameEvent : ScriptableObject
{
    private readonly List<GameEventListener> _listeners = new();

    public void Raise()
    {
        // iterate backwards so a listener that unregisters in its handler is safe
        for (int i = _listeners.Count - 1; i >= 0; i--)
            _listeners[i].OnRaised();
    }

    public void Register(GameEventListener l)   { if (!_listeners.Contains(l)) _listeners.Add(l); }
    public void Unregister(GameEventListener l) { _listeners.Remove(l); }
}
```

```csharp
using UnityEngine;
using UnityEngine.Events;

public class GameEventListener : MonoBehaviour
{
    [SerializeField] private GameEvent channel;
    [SerializeField] private UnityEvent response;   // wire reactions in the Inspector

    private void OnEnable()  => channel.Register(this);
    private void OnDisable() => channel.Unregister(this);   // always unregister
    public  void OnRaised()  => response.Invoke();
}
```

使用方法：プレイヤーが`onPlayerDied.Raise()`を呼び出す。HUD、音楽マネージャー、リスポナーそれぞれが`GameEventListener`を`onPlayerDied`に指すことで、それぞれの反応を実行する。新たな反応を追加するのはInspectorの変更であり、コードの変更ではない。

### 型付きパラメータ

データを運ぶイベントについては、一般型のベースクラスまたは型付きチャネルを作成する

```csharp
using UnityEngine;

[CreateAssetMenu(menuName = "Game/Events/Int Event")]
public class IntEvent : ScriptableObject
{
    public event System.Action<int> OnRaised;
    public void Raise(int value) => OnRaised?.Invoke(value);   // e.g. score delta
}
```

型の具体的なチャンネル(`IntEvent`, `Vector3Event`)の数を少なくする方が、完全に一般化された`GameEvent<T>`を好むべきである。なぜならUnityは開いたジェネリック型のアセットを作成できないからである。

## 実行時セット／登録済み（共有され、リアルタイムで更新されるコレクション）

`FindObjectsByType`（または廃止された`FindObjectsOfType`）を毎フレーム実行するのではなく、オブジェクトはenable時に共有セットに自身を追加し、disable時に削除する。システム（AIターゲティング、ミニマップ）はそのセットを読み取る。

```csharp
using System.Collections.Generic;
using UnityEngine;

[CreateAssetMenu(menuName = "Game/Runtime Set/Enemy Set")]
public class EnemyRuntimeSet : ScriptableObject
{
    public readonly List<Enemy> Items = new();
    public void Add(Enemy e)    { if (!Items.Contains(e)) Items.Add(e); }
    public void Remove(Enemy e) => Items.Remove(e);
}
```

```csharp
using UnityEngine;

public class Enemy : MonoBehaviour
{
    [SerializeField] private EnemyRuntimeSet set;
    private void OnEnable()  => set.Add(this);
    private void OnDisable() => set.Remove(this);   // keep the set clean
}
```

今や「最も近い敵」は`set.Items`に対するループである——シーンスキャンは不要であり、リストは実際に生きているオブジェクトを正確に反映している。

## 注意事項

- `List` フィールドはランタイムで埋められ、プレイセッション間では**エディタ内で永続化する**されるまでScriptableObjectに保持されます。runtime sets をクリアすると`OnEnable`（または`OnDisable`）に設定され、前のセッションからの古いエントリが残らないようにします。Reload Domain をオフにした場合、その間のコールバックは実行されず、プレイモードの変更時にクリアする必要があります。メインスキルのパターン2と同様です。
- 常に`Unregister`/`Remove`を`OnDisable`で実行する。オブジェクトがクリーンアップされない場合、nullエントリが残り、リスナーにクラッシュを引き起こす。
- イベントチャネルは発行者のスレッド／フレーム上で同期的に呼び出される — 重いリスナーが発行者をブロッキングする。ハンドラは軽量にして、重い処理はコルーチンに移す
