<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity 物理 (3D PhysX および 2D)

Unity 6.3 LTS (6000.3) で物体を動かし、衝突判定を行い、お互いに衝突を検知できる。Unity には2つの物理エンジンがある：3D (`Rigidbody`, `Collider`, `Physics`) と 2-次元 (`Rigidbody2D`, `Collider2D`, `Physics2D`)。これらは互いに影響しない：`Rigidbody2D` が `BoxCollider` を透過し、3Dのコールバックは2Dのオブジェクトに対して発火しない。

## 使いどころ

- 物体に物理的な運動を与える、衝突やトリガーに応答し、レイヤーを設定し、地面チェックや視界用のレイキャストや形状キャスト、ジョイント、キネマティックマーカーを構成する。
- プロジェクトのシーンやプリファブは `Rigidbody`/`Collider` または `Rigidbody2D`/`Collider2D` を含む。

**使用しない場合：** 跨エンジン体験（固定タイムステップ選択、ジャイアント戦略、トンネリングのトレードオフ）→ `physics-tuning`；タイルマップコライダー2Dおよび複合マージ → `unity-tilemap-2d`；パスファインディングエージェント → `unity-navmesh`；移動を駆動する入力の読み取り → `unity-input-system`。もし Unity の公式 `fix-3d-physics-collisions` または `create-2d-physics` スキルがインストールされており、エディタが接続されている場合、エディタのシーン設定を駆動できる。このスキルは依然として API およびコードを所有している。

## 作業手順

1. **オブジェクトが使用しているエンジンを確認する前にコードに触れないでください。** シーンまたはプレファブ YAML を検索し、`Rigidbody2D:` または `Rigidbody:` ドキュメントヘッダー（および `BoxCollider2D:` と `BoxCollider:`）を確認する。相互作用するオブジェクトに2Dおよび3Dコンポーネントが混在しているのはバグであり、設計ではない。
2. **物理設定をテキストとして読み込み、インスペクタを通じて読み込むのではなく。**3D設定はライブで利用できます  `ProjectSettings/DynamicsManager.asset`(`m_QueriesHitTriggers`, `m_ContactPairsMode`, `m_LayerCollisionMatrix`2D設定  `ProjectSettings/Physics2DSettings.asset`(`m_QueriesHitTriggers`, `m_QueriesStartInColliders`, `m_SimulationMode`, `m_LayerCollisionMatrix`) マトリックスは六つのビットフィールドである:読み取り、変更する `Physics.GetIgnoreLayerCollision`/ `IgnoreLayerCollision`(2D:  `Physics2D`バージョン)は、編集するよりもむしろ。
3. **`FixedUpdate` で物理演算を行う。** `Update` で入力を受け取り、意図を保存し、力の適用または `linearVelocity` の設定、または `MovePosition` を `FixedUpdate` で呼び出します。どちらのエンジンもデフォルトで `FixedUpdate` 後にステップを進みます。
4. **物理のAPIを介してボディを動かす、Transformではなく。** `AddForce`、`linearVelocity`、`MovePosition`。動的ボディに `transform.position` を書き込むと、そのオブジェクトがテレポートされ、衝突解決がスキップされます。
5. **衝突判定かトリガーかを選びます。** 固体コライダーはブロックし、`OnCollisionEnter` を呼び出し（`OnCollisionEnter2D`）；`isTrigger` は通過し、`OnTriggerEnter` を呼び出し（`OnTriggerEnter2D`）。このペアのうち少なくとも1つにはrigidbodyが必要である。
6. **レイヤーペアを削除** 互いに接触しなくてよいもの。実行時`IgnoreLayerCollision`呼び出しは保存されない；持続的な変更を実現するには、ユーザーにペアをプロジェクト設定 > 物理 > レイヤー衝突マトリクスでチェックを外すように求めること。Unity CLI の `settings.physics set` はマトリクスをカバーしていない（重力、ソルバー反復回数、バウンスしきい値のみを設定する）。
7. **確認** いずれかのチェックに該当する場合、すべての一時ログを削除する。

## パターン

### 1. `FixedUpdate` での力ベースの移動（速度制限付き、3D）

```csharp
using UnityEngine;

[RequireComponent(typeof(Rigidbody))]
public class Mover : MonoBehaviour
{
    [SerializeField] private float accel = 30f, maxSpeed = 8f;
    private Rigidbody _rb;
    private Vector3 _input;   // set from Update / input system

    private void Awake() => _rb = GetComponent<Rigidbody>();

    private void FixedUpdate()
    {
        _rb.AddForce(_input * accel, ForceMode.Acceleration);     // mass-independent accel
        Vector3 flat = new(_rb.linearVelocity.x, 0, _rb.linearVelocity.z);
        if (flat.magnitude > maxSpeed)
        {
            flat = flat.normalized * maxSpeed;
            _rb.linearVelocity = new Vector3(flat.x, _rb.linearVelocity.y, flat.z);
        }
    }
}
```

`ForceMode`：`Force` および `Acceleration` は連続的（質量スケーリングあり/なし）であり、`Impulse` および `VelocityChange` は瞬時的（質量スケーリングあり/なし；ジャンプに使用）

### 2. トリガーを無視する床チェック（3D）

```csharp
[SerializeField] private LayerMask groundMask;   // only the Ground layer

private bool IsGrounded() =>
    Physics.Raycast(transform.position, Vector3.down, out RaycastHit _, 1.1f,
                    groundMask, QueryTriggerInteraction.Ignore);
```

### 3. 停止している物体を運ぶキネマティックプラットフォーム（3D）

```csharp
// isKinematic Rigidbody: MovePosition moves it through the solver, so bodies on top ride along.
private void FixedUpdate() =>
    _rb.MovePosition(_rb.position + Vector3.right * (2f * Time.fixedDeltaTime));
```

## 2D物理 (Rigidbody2D)

同じルール、異なるタイプ。3Dの習慣が入るトラップ：

| 3D | 2D相当のもの | 差異が問題になる点 |
|---|---|---|
| `Rigidbody.isKinematic` | `Rigidbody2D.bodyType` (`Dynamic`, `Kinematic`, `Static`) | `Rigidbody2D.isKinematic`は古びており、`bodyType`を設定してください |
| `OnCollisionEnter(Collision)` | `OnCollisionEnter2D(Collision2D)` | 3D名前のメソッドが2Dオブジェクトに適用されても実行されず、エラーは発生しない |
| `OnTriggerEnter(Collider)` | `OnTriggerEnter2D(Collider2D)` | 同じ |
| `Physics.Raycast` → `bool` + `out RaycastHit` | `Physics2D.Raycast` → `RaycastHit2D` | `if (hit)`または`hit.collider != null`をテスト |
| レイがコライダー内部から開始されても、そのコライダーを通過しない | `Physics2D.queriesStartInColliders`はデフォルトで有効 | プレイヤーの中心から発射される床レイキャストがプレイヤー自身に当たる |
| `RaycastNonAlloc` | `Physics2D.Raycast(origin, dir, contactFilter, results, distance)` | 2D `*NonAlloc`メソッドはUnity 6で非推奨 |
| `Vector3 angularVelocity` (rad/s) | `float angularVelocity` (学位/学位) | ユニットの変更 |

運動学的2次元のキャラクターの場合、  `Rigidbody2D.Slide`重度と勾配の限界を持つ体を表面に沿って移動させ、自分でキャストとスライドのループを書き記します。 地上検査のパターン `ContactFilter2D`一方通行のプラットフォームと  `Slide`います `references/physics-2d.md`.

## 確認

利用可能な最初のパスを選択し、使用したパスを指定してください.

- **Unity CLIをエディタ準備で実行**( `unity status --project-path <project>`レポート `ready`走る  `unity recompile --project-path <project>`エラーをコンパイルする場合、たとえば、状態を目から見直すのではなく、元の状態を読み取ります  `unity command script eval --code 'return Physics2D.GetIgnoreLayerCollision(LayerMask.NameToLayer("Player"), LayerMask.NameToLayer("Enemy"));'`あるいは、体の `bodyType`,  `collisionDetectionMode`そして  `linearVelocity`プレイモードを数秒後(`unity command editor.playmode start`) コマンドは変更されます  CLIリリース:現在の名前を検索  `unity command --query <word>`そして、その旗は `--help`.
- **PlayModeテスト、CLIを含むか含まないか**コード(床、落下する体、)でケースを作成する `yield return new WaitForSeconds(1f)`ボールが床の上に安らかに静止している、またはコールバックカウントが1)であるとアサートする。 実行してください `unity test <project> --mode PlayMode`または、なし  CLIバッチモードで:  `-batchmode -projectPath <project> -runTests -testPlatform PlayMode   -testResults <file>`(いいえ) `-quit`テストランナーが自ら退出する。 NUnitを読む XML出口コードだけでなく。 テストアセンブリのセットアップが完了しました `unity-csharp-scripting`.
- **感覚または視覚のみ：** ユーザーにプレイモードに入るように指示し、数値を報告させる（箱がy ≈ 1に置かれているか、1回の衝突あたり`OnCollisionEnter`のログの数）。

## 注意事項

- **`OnCollisionEnter` は `CharacterController` に対して発火しない.**`Move`剛性システムをバイパスして、通過を報告します `OnControllerColliderHit`. リジードボディを追加すると修復されず、どちらも別々の移動モードです。
- **トリガー呼び出しは決して発火しない** 2つのコライダーのうち1つは剛体（2D：`Rigidbody2D`、および`simulated`オン）が必要であり、両方のコライダーが有効である必要がある。2つの静的コライダーは報告されない。
- **2つのキネマティックボディ間、またはキネマティックボディと静的ボディ間での衝突メッセージは発生しない** デフォルトの3D接触ペアモードUnityでは、1つのボディが動的である場合のみ報告される。1つを動的とする、トリガーを使用する、または接触ペアモードを変更する。2Dでは、kinematic `Rigidbody2D`に`useFullKinematicContacts`をオンにする。
- **床レイまたは視線レイがトリガー体積に停止する** 両エンジンでデフォルトでトリガーにヒットするクエリが行われる。`QueryTriggerInteraction.Ignore`（3D）または`ContactFilter2D`と`useTriggers = false`（2及）を渡す、またはクエリでトリガーをヒットしないようにする。
- **2D床チェックは常に真である** レイはプレイヤー自身のコライダーの内部から開始され、`queriesStartInColliders`がそれを返す。プレイヤーのレイヤーをマスクから除外する、またはレイをコライダーの下に開始する。
- **わいせな警告 `velocity`, `drag`, `angularDrag`.** Unity 6 は3Dおよび2Dで`linearVelocity`、`linearDamping`、`angularDamping`にリネームされました（2Dでは`linearVelocityX`/`Y`も存在）。コンパイル時に警告が出るものの、`PhysicMaterial` → `PhysicsMaterial` はハードエラーになります。
- **動的ボディに `transform.position` を設定する.**衝突をテレポートしてスキップします。 Transform を記述した場合、クエリは次のステップまで古い位置を表示します。  `Physics.SyncTransforms()`(2D: `Physics2D.SyncTransforms()`) 同じフレームクエリの前に一度。
- **静止している物体が床が移動した後、空中に浮遊する**睡眠中の体は衝突や力で目覚めるが、その変形によって動く静的な衝突器がそれらを起こさない可能性がある。 通話 `WakeUp()`. すべてのフレームを動かすコライダーは、静止状態を保つのではなく、運動学的な硬直体を持つべきである。
- **高速物体が壁を透過する** 冲突検出を`Discrete`に上げる。3Dの`Continuous`スweepは静的コライダーのみに反応；`Continuous Dynamic`は他の連続動的体にも反応；`Continuous Speculative`はすべてに反応し、コストが低い。2Dでは`CollisionDetectionMode2D.Continuous`がある。弾については、経路に沿ったキャストがよくある。
- **移動中の物体に凹面を持つ `MeshCollider` を設定する.** コンカーブメッシュコライダーは静的または運動可能なみとなり、2つのコンカーブコライダーは衝突判定されません。凸コライダーを有効にしたり、プリミティブから構成された複合コライダーを作成し、スケールを一貫して保つこと。
- **複合体の一部が離れてしまう** コンポジットコライダーはルートに1つの剛体を持つ。子に追加された剛体は、別体として扱われる。
- **何も動かない、レイキャストは依然としてヒットする** `Time.timeScale = 0` はシミュレーションを停止し、クエリはまだコライダーの幾何学を読み取ります。2Dでは `Physics2D.simulationMode` を確認してください：`Script` が有効な場合、何も動きませんまで `Physics2D.Simulate` を呼び出します。

## 参考資料

- 2D移動、床チェック、一方向プラットフォーム、または運動制御型 `Slide` コントローラーにおいて `references/physics-2d.md` を読み取る.
- 3Dキャストのバリエーション (`SphereCast`, `RaycastAll`, `OverlapSphere`, 配列なしバッファ)、`LayerMask` ビット数学、3Dジョイントが必要な場合に `references/raycasting-and-joints.md` を読み取る.

## 関連 Skills

- `physics-tuning`: エンジン中立性、タイムステップ、質量比、安定性.
- `unity-csharp-scripting`: `FixedUpdate`/`Update` の分離、テストアセンブリ、`.meta` チェッカー.
- `unity-tilemap-2d`: ティルマップコライダーおよび複合コライダー.
- `unity-navmesh`: 力に依存しないエージェント移動

## バージョンに関する注意

最終確認日: 2026-11-30、Unity 6000.3.29f1 に対して。

- Unity 6 のリネーム（3Dおよび2D `velocity`/`drag`/`angularDrag`、`Rigidbody2D.isKinematic`、2D `*NonAlloc` クエリ、`Physics2D.OverlapCollider` → `Overlap`) は、6.3 で無効化された警告であり、API アップダートパスが存在する。`PhysicMaterial` はエラーである。ソース: Unity C# 参考資料（タグ 6000.3.29f1）、`Modules/Physics/ScriptBindings/*.deprecated.cs` および
  `Modules/Physics2D/ScriptBindings/Physics2D.deprecated.cs`
  (https://github.com/Unity-Technologies/UnityCsReference/tree/6000.3.29f1).
- Unity 6.3 には、低レベルの2D API、`UnityEngine.LowLevelPhysics2D`（`PhysicsWorld`、`PhysicsBody`）が別途提供されており、独自のワールドを備える。これは `Rigidbody2D` システムではない。Unity 6.5 では、これを Physics Core 2D と名前を変更し、名前空間 `Unity.U2D.Physics` に移動した。プロジェクトが既にそのシステムを使用している場合（スクリプトが `LowLevelPhysics2D` または `Unity.U2D.Physics` を使用している場合）のみ、このシステムを使用すべきである。`Rigidbody2D` のアドバイスは、そのボディに影響を与えない。
- Unity CLI 1.1.0（2026-11-25）および `com.unity.pipeline` パッケージ 1.0.1（2026-11-19）；コマンド名はリリースごとに変更される可能性がある。https://docs.unity.com/en-us/unity-cli および
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
- マニュアル: https://docs.unity.com/en-us/engine/6000.3/manual/unity-editor/editor-settings-reference/comp-manager-group/class-physics2dsettings およびスクリプティング API ページ（`Rigidbody2D`、`Physics2D`、`Rigidbody`、`Physics`）。
