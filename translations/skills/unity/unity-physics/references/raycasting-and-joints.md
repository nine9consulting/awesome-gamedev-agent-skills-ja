<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# レイキャストのバリエーションとジョイント (Unity 6.3 LTS PhysX)

`unity-physics`の深さ。すべてのタイプは`UnityEngine`に含まれる。`ScriptReference/Physics`およびジョイントコンポーネントページと確認済み。

## LayerMaskのビット演算

`LayerMask`は32ビットのレイヤー集合。一般的な構成：

```csharp
int mask = LayerMask.GetMask("Ground", "Enemy");   // by name (recommended)
int onlyGround = 1 << LayerMask.NameToLayer("Ground");  // single layer by index
int everythingButPlayer = ~(1 << LayerMask.NameToLayer("Player"));  // invert
```

`Physics.Raycast(..., layerMask)`: レイヤーのビットが設定されているもののみをテストする。キャスト内のトリガーを *無視* するには、`QueryTriggerInteraction.Ignore` を最後の引数として渡す。

## キャストバリエーション

```csharp
// Single nearest hit along a ray.
if (Physics.Raycast(origin, dir, out RaycastHit hit, maxDistance, mask)) { /* hit.point, hit.normal, hit.collider */ }

// Thick ray — good for "can a character-sized body pass?".
if (Physics.SphereCast(origin, radius, dir, out RaycastHit sHit, maxDistance, mask)) { }

// All hits along the ray (unordered) — e.g. shoot-through targets.
RaycastHit[] hits = Physics.RaycastAll(origin, dir, maxDistance, mask);

// Non-allocating versions write into a buffer you own (no GC each call) — prefer in hot paths.
private readonly RaycastHit[] _buffer = new RaycastHit[8];
int count = Physics.RaycastNonAlloc(origin, dir, _buffer, maxDistance, mask);

// Overlap tests (no direction): what is inside this volume right now?
Collider[] inRange = Physics.OverlapSphere(center, radius, mask);
```

ヒント：
- `RaycastHit.normal`はヒット時の表面法線であり、デカルの向き調整や傾斜角の計算に使用（`Vector3.Angle(hit.normal, Vector3.up)`）。
- フレームごとのコードでは、`NonAlloc`／バッファオーバーライドを優先してガベージコレクションを回避。
- レイが *内部* コライダーを開始する場合、そのコライダーは報告されない；レイをコライダーの外側から開始する。 (`Physics.queriesHitBackfaces` は別の設定で、メッシュコライダーの裏面三角形のみにクエリが当たるよう制限する。)

## ジョイント

ジョイントは2つのRigidBody（または体を世界に接続する場合、`Connected Body`が空の場合）を接続します。

| ジョイント | 拘束 | 典型的な用途 |
|-------|-----------|-------------|
| `FixedJoint` | すべての6DOF（剛体的に接続） | 破壊可能な部分をワeldする |
| `HingeJoint` | 一つの軸周りの回転、モーター／制限／スプリングを用いる | ドア、ホイール、ペンドルム |
| `SpringJoint` | スプリングによる距離計算 | バンジーや柔らかいリボン |
| `ConfigurableJoint` | 6DOFの任意の組み合わせ | カスタムラグダール/車両制約 |

```csharp
// A motorised hinge (e.g. a powered door).
var hinge = gameObject.AddComponent<HingeJoint>();
hinge.axis = Vector3.up;
hinge.useMotor = true;
hinge.motor = new JointMotor { force = 100f, targetVelocity = 90f /* deg/s */ };
```

### 破壊可能なジョイント

```csharp
fixedJoint.breakForce  = 500f;     // newtons before the joint snaps
fixedJoint.breakTorque = 500f;
// When it breaks, the engine calls this on the GameObject:
private void OnJointBreak(float breakForce) => Debug.Log($"Joint broke at {breakForce}");
```

## 注意事項

- ジョイントは`FixedUpdate`でシミュレートされます；`Update`からジョイントプロパティを設定することは可能ですが、効果は次の物理ステップで適用されます。
- `ConfigurableJoint`のロックまたは制限軸は、ジョイントの初期方向に対して相対的です — ジョイントを追加する前に、体を静止姿勢に設定してください。
- 非常に硬いジョイントと大きな質量比は不安定です；`Default Solver Iterations`（プロジェクト設定 → 物理）を増加させ、大きな力で対処してください。
