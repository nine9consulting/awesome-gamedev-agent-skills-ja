<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# MonoBehaviour ライフサイクルとコルーチン (Unity 6.3 LTS)

`unity-csharp-scripting` スキルのDepth：完全な実行順序およびメインプレイブックに合わないコルーチンパターン。Unity マニュアルの「イベント関数実行順序」ページおよび`ScriptReference/MonoBehaviour`を確認。

## コンテンツ

- 実行順序
- コルーチンのyieldインストラクション
- `Awaitable` (async/await) によるコルーチンの代替
- カスタムyieldインストラクション
- 注意事項

## 実行順序（ゲームプレイに影響を与える部分）

各オブジェクトに対してエンジンがこの順序で呼び出す：

| フェーズ | コールバック | 実行する | 使い用 |
|-------|----------|------|---------|
| 読み込み | `Awake` | 一度、オブジェクトがロードされたとき——スクリプトコンポーネントが無効であっても、ただしGameObjectが無効な間は実行されない | `GetComponent`をキャッシュし、自身を設定 |
| 有効化 | `OnEnable` | オブジェクト/スクリプトが有効化された毎に | イベントにサブスクライブ、コルーチンを再起動 |
| 初期化 | `Start` | 一度、最初の`Update`の前に、そしてそれぞれの`Awake`の後に | 他のオブジェクトに依存するワイヤリング |
| 物理学 | `FixedUpdate` | 各固定ステップ（デフォルト 0.02s） | 剛体力、`MovePosition` |
| 物理学 | `OnTriggerXXX` / `OnCollisionXXX` | 物理ステップ中に | 衝突/トリガー反応 |
| フレーム | `Update` | 1フレームごとに | 入力ポーリング、非物理論理 |
| フレーム | `LateUpdate` | 1フレームごとに、すべての`Update`の後に | カメラフォロー、IK補正 |
| 無効 | `OnDisable` | オブジェクト/スクリプトが無効になるたびに | イベントの登録を解除 |
| テアダウン | `OnDestroy` | 一度だけ、破棄時に実行 | ネイティブハンドルの解放と保存 |

影響の主な点:

- `FixedUpdate`はフレームレートに応じて0回、1回、または複数回実行される可能性がある。raw「1フレームごとの」入力はそこから読み取らない。`Update`で読み取り、`FixedUpdate`で消費する。
- すべて  `Awake`呼び出しの終了前に完了 `Start`. 注文  *中間的なもの*`Awake`(およびその間 `Start`s) は、プロジェクト設定でスクリプト実行順序を設定しない限り、未定義です。
- `OnEnable`後から走る  `Awake`最初に有効化し、その後、再有効化するたびに再度有効にします。 すべてを組み合わせてください  `OnEnable`サブスクリプション付き  `OnDisable`重複するハンドラーを回避するためのサブスクリプション解除。

## コルーチンのyieldインストラクション

```csharp
yield return null;                          // resume at the start of the next frame
yield return new WaitForSeconds(2f);        // wait 2s of scaled game time (affected by Time.timeScale)
yield return new WaitForSecondsRealtime(2f);// wait 2s of real time (ignores timeScale; good for pause menus)
yield return new WaitForFixedUpdate();      // resume after the next physics step
yield return new WaitUntil(() => isReady);  // resume once the predicate is true
yield return new WaitWhile(() => isLoading);// resume once the predicate is false
yield return StartCoroutine(OtherRoutine());// run a nested coroutine to completion first
```

## `Awaitable` (async/await) によるコルーチンの代替

Unity 6船`UnityEngine.Awaitable`を実行し、`async`メソッドに必要な割り当てを最小限に抑えたawait可能なオブジェクトを提供する。コルーチンはマップを直接待つ。

| コルーチン | `Awaitable` |
|-----------|-------------|
| `yield return null` | `await Awaitable.NextFrameAsync()` |
| `yield return new WaitForSeconds(t)` | `await Awaitable.WaitForSecondsAsync(t)` |
| `yield return new WaitForFixedUpdate()` | `await Awaitable.FixedUpdateAsync()` |
| `yield return new WaitForEndOfFrame()` | `await Awaitable.EndOfFrameAsync()` |
| （同等のものなし） | `await Awaitable.BackgroundThreadAsync()` / `MainThreadAsync()` |

```csharp
using System;
using UnityEngine;

public class Blinker : MonoBehaviour
{
    [SerializeField] private Renderer target;

    private async void Start()
    {
        try
        {
            while (true)
            {
                target.enabled = !target.enabled;
                // The token cancels the wait when this component is destroyed.
                await Awaitable.WaitForSecondsAsync(0.5f, destroyCancellationToken);
            }
        }
        catch (OperationCanceledException) { /* destroyed: stop quietly */ }
    }
}
```

コルーチンとは異なるルール:

- asyncメソッドは、そのオブジェクトが無効化または破壊されたときに**否定**が停止される。`destroyCancellationToken`（オブジェクトが破壊される前に読み取る）を渡すか、各`await`後に状態を確認する。
- `Awaitable`インスタンスはプールされている：各**一度**をawaitする。結果を2回awaitしたい場合は、結果を保存し、`Awaitable`を保存しない。
- `BackgroundThreadAsync`の後に、ほとんどのUnityAPIは、あなたが`await Awaitable.MainThreadAsync()`まで実行するまで使用不可となる。バックグラウンド処理はプレイモードを終了しても停止せず、その場合は`Application.exitCancellationToken`を使用する。
- より望ましい  `async Awaitable`終わり  `async void`自分自身に呼びかける方法については、発信者が待つことができます。予約してください  `async void`つまり  Unity以下のようなメッセージ `Start`.

## カスタムyieldインストラクション

再利用可能な待機条件が必要な場合:

```csharp
public class WaitForAnimationEnd : CustomYieldInstruction
{
    private readonly Animator _a;
    private readonly int _layer;
    public WaitForAnimationEnd(Animator a, int layer = 0) { _a = a; _layer = layer; }
    // keepWaiting == true means "keep yielding"; false resumes the coroutine.
    public override bool keepWaiting => _a.GetCurrentAnimatorStateInfo(_layer).normalizedTime < 1f;
}
```

## 注意事項

- コルーチンは GameObject が **無効化されている**（`SetActive(false)`）またはスクリプトが破壊されたときに終了するが、スクリプトコンポーネントのみが無効化された場合（オブジェクト自体はアクティブ）には *否定* が発生する。必要であれば `OnEnable` で再起動する。
- ループごとに`new WaitForSeconds(x)`を割り当てることでゴミが発生するため、インスタンスをキャッシュする。
