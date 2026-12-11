<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity アニメーション (Animator / Mecanim)

`Animator` と Animator Controllers を使って、Unity 6.3 LTS (6000.3) のパラメータ、遷移、ブレンドツリー、レイヤー、およびヒューマノイドIKを制御する。`.controller` ファイルはテキストYAMLであるため、エディタを使わずにパラメータや状態を読むことができ、エディタのコードから構築できる。

## 使いどころ

- ステートマシンにクリップを接続し、スクリプトから駆動し、移動（アイドル、ウォーキング、ラン）をブレンドし、移動に上半身のアクションをレイヤーし、足または手のIKを適用
- プロジェクトには `*.controller` および `*.anim` アセット、またはアバター付きのリグモデルがある。

**使用しない場合：** のシンプルな値のスムーズ変化 (UI のフェード、位置のラーピング) → `unity-csharp-scripting` におけるコルーチン；NPC が攻撃または逃げるべき時 → `game-ai`；タイムラインによるカットシーンにはここでのスキルは存在しない。2Dスプライトフレームアニメーションは、スプライトキーフレームを使用する同じ Animator を使っている。

## 作業手順

1. **コードを書く前にコントローラーを読む** `.controller` YAMLにおいて、`m_AnimatorParameters`は各パラメータの`m_Name`と`m_Type`（1 Float、3 Int、4 Bool、9 Trigger）をリストアップし、各`AnimatorState`ドキュメントにはそれぞれの`m_Name`が存在します。スクリプト内の文字列はこれらと完全に一致しなければなりません。
2. **リグを設定する** ヒューマノイのIKおよびリテーゲティングには、モデルがヒューマノイドとしてインポートされている必要があります（モデルの`.meta`に`animationType: 3`）。モデルのリグを変更する前に確認が必要です。リグの変更はアバターを再構築します。
3. **パラメータで移動を駆動** キャッシュされた`Animator.StringToHash`IDを通じて(`SetFloat`, `SetBool`, `SetInteger`, `SetTrigger`)を経由し、トランジションが解決されるようにします。`CrossFadeInFixedTime`は意図的なスクリプトによる切断（例：ヒット反応）にのみ使用してください。
4. **連続的な動きをブレンドツリーでブレンドする** 1つの`Float`（または2D方向の場合の2つ）によって駆動され、複数の状態とトランジションではなくなります。
5. **上半身のアクションレイヤー** にアバター・マスクと`SetLayerWeight`を適用する。
6. **コードからコントローラーを生成または変更** エディタUIが利用できない場合（パターン3）、その後YAMLを再読み込みして確認する。
7. **確認** 以下のチェックを行う。

## パターン

### 1. スクリプトからのパラメータとキャッシュされたハッシュ値

```csharp
using UnityEngine;

[RequireComponent(typeof(Animator))]
public class CharacterAnim : MonoBehaviour
{
    private static readonly int Speed = Animator.StringToHash("Speed");
    private static readonly int IsGrounded = Animator.StringToHash("IsGrounded");
    private static readonly int Jump = Animator.StringToHash("Jump");
    private Animator _anim;

    private void Awake() => _anim = GetComponent<Animator>();

    public void Tick(float planarSpeed, bool grounded)
    {
        _anim.SetFloat(Speed, planarSpeed, 0.1f, Time.deltaTime);  // damped: no snapping
        _anim.SetBool(IsGrounded, grounded);
    }

    public void DoJump() => _anim.SetTrigger(Jump);   // consumed by the next matching transition
}
```

### 2. ちょうどトリガーした状態を待つ

```csharp
private System.Collections.IEnumerator AfterAttack()
{
    yield return null;   // let the Animator start the transition
    // During a transition the current state is the one being left; read the next one.
    AnimatorStateInfo info = _anim.IsInTransition(0)
        ? _anim.GetNextAnimatorStateInfo(0)
        : _anim.GetCurrentAnimatorStateInfo(0);
    yield return new WaitForSeconds(info.length);   // approximate inside blend trees
}
```

### 3. エディタのコードからコントローラーを構築

`Editor` フォルダにこのファイルを配置する。メニュー項目から実行する、Unity CLI で `unity command script eval --code 'BuildLocomotionController.Build();'` を使用して実行する、または `-executeMethod BuildLocomotionController.Build` でバッチモードで実行する。

```csharp
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

public static class BuildLocomotionController
{
    [MenuItem("Tools/Build Locomotion Controller")]
    public static void Build()
    {
        if (!AssetDatabase.IsValidFolder("Assets/Animation"))
            AssetDatabase.CreateFolder("Assets", "Animation");

        var controller = AnimatorController.CreateAnimatorControllerAtPath("Assets/Animation/Player.controller");
        controller.AddParameter("Speed", AnimatorControllerParameterType.Float);
        controller.AddParameter("Jump", AnimatorControllerParameterType.Trigger);

        AnimatorStateMachine sm = controller.layers[0].stateMachine;
        AnimatorState locomotion = sm.AddState("Locomotion");   // assign a clip or blend tree as its motion
        AnimatorState jump = sm.AddState("Jump");
        sm.defaultState = locomotion;

        AnimatorStateTransition toJump = locomotion.AddTransition(jump);
        toJump.hasExitTime = false;   // react to the trigger at once
        toJump.duration = 0.1f;
        toJump.AddCondition(AnimatorConditionMode.If, 0f, "Jump");

        AnimatorStateTransition back = jump.AddTransition(locomotion);
        back.hasExitTime = true;      // return when the jump clip nearly ends
        back.exitTime = 0.9f;

        AssetDatabase.SaveAssets();
    }
}
```

## 確認

- **エディタ不要：** `.controller` を `m_AnimatorParameters` および状態名でグリップし、スクリプト内のすべての文字列または `StringToHash` 引数と比較する。実行時におけるタイプミスは影響を及ぼさないため、これは最も一般的なバグを無料で検出する。
- **Unity CLI で準備されたエディタ：** `unity command animation.animator get_controller`はコントローラーの全構造を読み取り（フラグを`--help`で確認）、プレイモードではリアルタイムの状態を読み取ります：`unity command script eval --code 'var a = GameObject.Find("Player").GetComponent<Animator>(); return a.GetCurrentAnimatorStateInfo(0).IsName("Locomotion") + " speed=" + a.GetFloat("Speed");'`
- **CLIなし：** PlayMode テストはキャラクターのプレファブをインスタンス化し、パラメータを設定し、数フレーム待機した後、`GetCurrentAnimatorStateInfo(0).IsName(...)` を検証する。テストのセットアップについては `unity-csharp-scripting` を参照。
- **視覚品質** （足滑り、ポップ）：ユーザーにプレイモード中にアニメーターウィンドウを確認してもらい、どの遷移が発火したか、足が滑ったかを報告してもらう。

## 注意事項

- **トリガーが遅れて発火するか、「スティック」する** イベントは遷移がそれを消費するまで保持される。現在消費できない場合、それらは予期しないタイミングで発火する。`ResetTrigger` そのタイミングが過ぎた場合、または持続状態を実現する `Bool` を使用する。
- **パラメータ名のスペルミスは無効にされる** 例外は発生しない。ハッシュ値をキャッシュし、コントローラー YAML と比較する（検証）。
- **遷移が鈍い感じになる。** `Has Exit Time` がクリップの終了時刻に到達するまで待つ。ジャンプやヒットなどの条件による遷移にはこれをオフにする
- **キャラクターがスライドするか、動かない。** `Apply Root Motion` がアクティブであるとき、コードがTransformを移動させたり、逆にその一方が移動させたりする。キャラクターごとにルートモーションまたはスクリプトによる移動を選択する
- **上半身レイヤーが全体のキャラクターを上書きする。** アバターマスクを割り当て、オーバーライドまたはアドディティブを選択し、レイヤー重みを設定する
- **`CrossFade`は予想以上に長時間かかる．** その期間は状態の長さに正規化される。`CrossFadeInFixedTime` は秒単位で測定される。
- **IKが何もしない。** IKは`OnAnimatorIK`内のみ適用され、レイヤーにIKパスが必要であり、ヒューマノイドアバターが必要です。
- **再有効化されたキャラクターがアニメーションを再開する。** GameObjectを無効にするとアニメーターがリセットされ、再有効化するとデフォルト状態に戻り、デフォルトパラメータで再スタートします。そのような状態を避けたい場合は`animator.keepAnimatorStateOnDisable = true`を設定し、オブジェクトをプールから取り出した際にパラメータを自らリセットしてください。

## 参考資料

- 1Dまたは2Dのブレンドツリー、アバターマスク付きレイヤー、ヒューマノイドIK（`OnAnimatorIK`、look-at、足IK）、または追加参照ポーズの設定時に`references/blend-trees-and-ik.md`を参照のこと．

## 関連 Skills

- `unity-csharp-scripting`：上記のMonoBehaviourおよびコルーチンのタイミング、およびテスト．
- `unity-physics`：アニメーションが表示するボディの移動．
- `game-ai`：どの状態をいつ再生するかを決定する．

## バージョンに関する注意

最終確認日：2026-11-11、Unity 6000.3.28f1 に対して．

- `AnimatorControllerParameterType`の値（Float 1、Int 3、Bool 4、Trigger 9）および編集器APIのパターン3（`CreateAnimatorControllerAtPath`、`AddParameter`、`AddState`、`AddTransition`、`AddCondition`、`hasExitTime`、`exitTime`、`duration`）において、モデル`.meta` `animationType`の値（ヒューマンは3）および`Animator.keepAnimatorStateOnDisable`は、タグ6000.3.28f1のUnityC#リファレンスソースで確認済み（`Modules/Animation/ScriptBindings/`、`Editor/Mono/Animation/`、`Editor/Mono/StateMachine.bindings.cs`）．
- `animation.animator get_controller`は`com.unity.pipeline`コマンドであり、1.0.1に対して確認済み：https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
- マニュアル：https://docs.unity.com/en-us/engine/6000.3/manualおよびスクリプティングAPI`Animator`．
