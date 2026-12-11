<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity Input System

Input System パッケージを介して入力の読み取りを行う（`com.unity.inputsystem`; Unity 6.3 LTS プロジェクトでは 1.20.x を使用）、これは古い `Input.GetAxis`/`Input.GetKey` インプットマネージャーを置き換えます。ターゲットは Unity 6.3 LTS（6000.3）です。

## 使いどころ

- 移動、ジャンプ、発射入力；アクションマップと制御スキーム；`PlayerInput` コンポーネント；スティックまたはWASDから`Vector2`を読み取る；ゲームパッド、キーボード、タッチに共通のアクションセット；Unity リバインディング API。
- `Packages/manifest.json` に`com.unity.inputsystem`がリストされている、またはプロジェクトに`*.inputactions`アセットが存在します。

各エンジンにおける**使用しない場合：**の入力アーキテクチャ（バッファリング、スクリーンリマッピング、デッドゾーン設計）→ `input-systems`；ベクトルを得てキャラクターを移動 → `unity-physics` / `unity-csharp-scripting`

## 作業手順

1. **ファイルからアクティブな入力処理を読み取る。** `ProjectSettings/ProjectSettings.asset` は `activeInputHandler: 0`（旧Input Managerのみ）、`1`（Input Systemのみ）または `2`（両方）です。パッケージは `0` に何も受け取りません。残りの`Input.GetAxis`呼び出しは `1` で例外を投げます。`Assets/` を検索し、`Input.Get`を確認してください。`1`を選択する前に、ユーザーに変更がEditorを再起動することを伝えます。
2. **プロジェクト全体のアクションを再利用する。** 新しい Unity 6プロジェクトは通常、`Assets/InputSystem_Actions.inputactions`を搭載しており、プロジェクト全体のアクションとして割り当てられます。`Player`マップ（`Move`、`Look`、`Attack`、`Interact`、`Crouch`、`Jump`、`Previous`、`Next`、`Sprint`）と`UI`マップを含みます。新たにアセットを追加するようにし、2つ目のアセットを作成しないでください。
3. **エディタが閉じられた状態で、アセットをJSONとして編集します。**A  `.inputactions`ファイルは JSON:  `maps[].actions[]`(`name`, `type`, `expectedControlType`)および  `maps[].bindings[]`( `path`例えば `<Keyboard>/space`, `action`,  `groups`制御方式については、  `isComposite`そして  `isPartOfComposite`つまり WASD) 新しい行動を一つ一つ与え、新しいものを束ねる   `id`GUID既存のエントリと同様に、ファイルを有効に保ってください JSON書きた後に読み直してください。
4. **読み取り方法を1つ選択する：**
   - **コード内のプロジェクト全体のアクション**, `InputSystem.actions.FindAction("Player/Move")`: ウィアと接続するアセット参照が存在せず、アクションは開始時に有効です。新規コードのデフォルトです。
   - **`PlayerInput` コンポーネント** がプロジェクトに既に使用されている場合、またはローカルコラボ (`PlayerInputManager`) が各参加デバイスに独自のプレイヤーを割り当てる場合。
   - **`InputActionReference` または別個のアセット** ツールやシステムが独自の動作を必要とする場合；あなたが `Enable()` および `Disable()` を自ら実行する。
5. **コンテキストに応じたアクションマップの切り替え**（プレイシーンとメニュー）の代わりに、すべてのハンドラーを守る必要はありません。
6. **確認** 以下のチェックを行う。

## パターン

### 1. プロジェクト全体のアクション（ポールド）

```csharp
using UnityEngine;
using UnityEngine.InputSystem;

public class PlayerControls : MonoBehaviour
{
    private InputAction _move, _jump;

    private void Awake()
    {
        _move = InputSystem.actions.FindAction("Player/Move");
        _jump = InputSystem.actions.FindAction("Player/Jump");
    }

    private void Update()
    {
        Vector2 move = _move.ReadValue<Vector2>();       // continuous value
        if (_jump.WasPressedThisFrame()) { /* jump */ }  // edge, true for one frame
    }
}
```

### 2. コールバックとマップ切り替え

```csharp
private InputActionMap _player, _ui;

private void Awake()
{
    _player = InputSystem.actions.FindActionMap("Player");
    _ui = InputSystem.actions.FindActionMap("UI");
}

private void Start() => _ui.Disable();   // project-wide actions enable every map at startup

private void OnEnable()  => _player.FindAction("Attack").performed += OnAttack;
private void OnDisable() => _player.FindAction("Attack").performed -= OnAttack;

private void OnAttack(InputAction.CallbackContext ctx) { /* attack once per press */ }

public void OpenMenu()  { _player.Disable(); _ui.Enable(); }
public void CloseMenu() { _ui.Disable(); _player.Enable(); }
```

### 3. `PlayerInput` でメッセージを送信

`PlayerInput` の動作 = メッセージ送信は、同じ GameObject 上のスクリプトに `On<ActionName>(InputValue)` を呼び出します: `void OnMove(InputValue v) => _move = v.Get<Vector2>();`, `void OnJump(InputValue v) { if (v.isPressed) Jump(); }`. メッセージをブロードキャストすると、子要素にも届きます。Invoke Unity イベントおよびInvoke C# イベントには名前付けの規則が不要です。

## 確認

- **エディタ不要：**解析してください   `.inputactions`JSONコードが通るすべての名前を確認してください `FindAction`/ `FindActionMap`存在する(for `"Player/Jump"`地図  `Player`行動によって `Jump`)、その複合材料にはすべての部品がある。 確認する  `activeInputHandler`コードに一致します。
- **テスト：** パッケージの`InputTestFixture`はコードから仮想デバイスを追加し、コントロールを操作します。`com.unity.inputsystem`を`"testables"`の`Packages/manifest.json`でリストアップし、テスト`.asmdef`に`Unity.InputSystem`と`Unity.InputSystem.TestFramework`を追加してください（アセンブリのセットアップは`unity-csharp-scripting`にあります）。

  ```csharp
  using NUnit.Framework;
  using UnityEngine.InputSystem;

  public class JumpInputTests : InputTestFixture
  {
      [Test]
      public void SpaceTriggersJump()
      {
          var keyboard = InputSystem.AddDevice<Keyboard>();
          var jump = new InputAction("Jump", InputActionType.Button, "<Keyboard>/space");
          int performed = 0;
          jump.performed += _ => performed++;
          jump.Enable();

          Press(keyboard.spaceKey);

          Assert.That(performed, Is.EqualTo(1));
      }
  }
  ```

- **UnityCLIゲーム実行中:** `unity command runtime simulate_key` は `Space` をキー入力として Input System にアプリケーションに注入し、`unity command --query simulate` がターゲットにその入力項目をリストしている場合に、実行中のアプリに影響を与える。その影響を `unity command script eval` で読み取り、`--help` を確認する。
- **ハードウェア:** ユーザーに制御を押してもらい、入力ディバガー（ウィンドウ > アナリシス > 入力ディバガー）でデバイスとアクションについて表示されている内容を報告する。

## 注意事項

- **まったく入力がありません。** `activeInputHandler` が `0` と等しく、またはアクションまたはマップが有効になっていない場合。プロジェクト全体のアクションと `PlayerInput` のデフォルトマップは開始時に有効になるが、他のアセットから取得したアクションは有効にならない。
- **メニューが開いている間、ゲームプレイ操作が発火します。** プロジェクト全体のアクションは開始時にすべてのマップを有効にし、`PlayerInput` がそのアセットを使用する場合も含む。不要なマップは `Start` で無効にする（パターン2）。
- **`FindAction` は null を返します。** 名前または `Map/Action` パスがそのアセットに存在しない、または編集したアセットがプロジェクト全体として設定されたアセットと異なる場合（プロジェクト設定 > Input System パッケージ）。
- **`InvalidOperationException` に関する `UnityEngine.Input` クラスの情報。** 旧 `Input.GetAxis` / `GetKey` コードが `activeInputHandler` が `1` の状態で実行されている。そのコードを移植するか、`2` を設定して移行する。
- **ボタンは `ReadValue` を 0 と読み取ります。** プレスはエッジである。`performed` または `WasPressedThisFrame()` を使用し、`Update` でアクションを読み取る：`WasPressedThisFrame` が `FixedUpdate` でプレスを欠落させたり、2回読み取ったりする。
- **メッセージ送信ハンドラが発火しません。** スクリプトは GameObject と `PlayerInput` が同じでなければならない。ブロードキャストメッセージは子要素に到達する。
- **ハンドラが2回実行されます。** `OnEnable` が再度サブスクライブされたが、`OnDisable` よりアンサブスクライブが行われていない。
- **タッチまたはゲームパッドが検知できません。** デバイスが `PlayerInput` が許可するコントロールスキームのいずれにも属していない、または 2D ベクトルコンポジットが一部欠落している。

## 参考資料

- `references/rebinding.md` を読み取る場合: キー入力で再バインドを促すメッセージ、バインディングオーバーライドの保存および読み込み、`PlayerInputManager` を使用したスプリットスクリーンのローカルマルチプレイヤー。

## 関連 Skills

- `input-systems`: エンジンに依存しない入力アーキテクチャ、バッファリングおよびリマッピング設計。
- `unity-csharp-scripting`: これらのハンドラーおよびテストアセンブリ周りのMonoBehaviour
- `unity-physics`: 入力ベクトルを剛体に適用する

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- `com.unity.inputsystem` 1.20.1 (2026-10-05 にリリース、最小Unity 6000.0) は Unity パッケージレジストリの最新バージョン (https://packages.unity.com/com.unity.inputsystem) である。プロジェクト全体のアクションテンプレート、`activeInputHandler` の値 0/1/2 および `InputTestFixture` は 1.20.1 パッケージソースおよびその `Documentation~` ページ（テスト、セットアップテストアセンブリ、テスト書き方）で確認された
- マニュアル: https://docs.unity3d.com/Packages/com.unity.inputsystem@1.20/manual/index.html
- `runtime simulate_key` は `com.unity.pipeline` コマンドであり、1.0.1 と比較された
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
