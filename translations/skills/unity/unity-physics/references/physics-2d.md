<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 2D物理パターン (Unity 6.3 LTS, Rigidbody2D)

`unity-physics`の深さ。すべてのタイプは`UnityEngine`に含まれる。6000.3 スクリプティング API (`Rigidbody2D`, `Physics2D`, `ContactFilter2D`, `PlatformEffector2D`) およびタグ6000.3.28f1のC#リファレンスソースと照合。

## コンテンツ

- ボディタイプを選択
- 1. ダイナミックなプラットフォーム移動者
- 2. 接触フィルタ付きの床チェック
- 3. `Slide` を使用した運動キャラクター
- 4. 一方向プラットフォーム
- 5. コードにおけるレイヤーとシミュレーション設定
- リードバックチェック

## ボディタイプを選択

| `bodyType` | 移動されたもの | 使い用 |
|---|---|---|
| `Dynamic` | 力、重力、衝突 | 物理的に反応するプレイヤーとオブジェクト |
| `Kinematic` | あなたのコード (`MovePosition`, `linearVelocity`, `Slide`) | 移動プラットフォーム、スクリプトによるキャラクター |
| `Static` | 決して | レベルの幾何学 (`Collider2D` で `Rigidbody2D` がなければ静的) |

毎フレーム移動するコライダーは、静的ではなく `Kinematic` ボディに配置すべきである：静的コライダーを移動させるとエンジンがそれを再構築しなければならない。

## 1. ダイナミックなプラットフォーム移動者

```csharp
using UnityEngine;

[RequireComponent(typeof(Rigidbody2D))]
public class Runner2D : MonoBehaviour
{
    [SerializeField] private float speed = 6f, jumpSpeed = 12f;
    private Rigidbody2D _rb;
    private float _moveX;        // set from input in Update
    private bool _jumpQueued;    // set from input in Update, consumed once

    private void Awake()
    {
        _rb = GetComponent<Rigidbody2D>();
        _rb.interpolation = RigidbodyInterpolation2D.Interpolate;  // smooth under a following camera
        _rb.freezeRotation = true;                                 // no tipping over
    }

    private void FixedUpdate()
    {
        _rb.linearVelocityX = _moveX * speed;   // keep Y so gravity still applies
        if (_jumpQueued)
        {
            _rb.linearVelocityY = jumpSpeed;
            _jumpQueued = false;
        }
    }
}
```

## 2. 接触フィルタ付きの床チェック

`IsTouching` はソルバーがすでに見つけた接触情報を読み取り、したがってプレイヤー自身のコライダーの中からレイを開始するためのレイが存在しない。法線角範囲により壁や天井が除外される。

```csharp
[SerializeField] private LayerMask groundMask;
private ContactFilter2D _groundFilter;

private void Start()
{
    _groundFilter = new ContactFilter2D { useTriggers = false };
    _groundFilter.SetLayerMask(groundMask);
    _groundFilter.SetNormalAngle(45f, 135f);   // surface normals pointing roughly up
}

private bool IsGrounded() => _rb.IsTouching(_groundFilter);
```

1つのバッファを再利用するキャスト (2D `*NonAlloc` メソッドは Unity 6で非推奨となった):

```csharp
private readonly RaycastHit2D[] _hits = new RaycastHit2D[4];

private bool GroundBelow(float distance) =>
    Physics2D.Raycast(transform.position, Vector2.down, _groundFilter, _hits, distance) > 0;
```

## 3. `Slide` を使用した運動キャラクター

`Rigidbody2D.Slide` は表面に体を移動させ、与えられた `SlideMovement.gravity` を適用し、傾斜が `surfaceSlideAngle` より急な斜面では停止する。Unity のサンプルコードは `Update` から `Time.deltaTime` を呼び出して、ヒット結果と残りの速度を返す。

```csharp
[SerializeField] private Rigidbody2D.SlideMovement slide = new Rigidbody2D.SlideMovement();
private Rigidbody2D _rb;

private void Awake()
{
    _rb = GetComponent<Rigidbody2D>();
    _rb.bodyType = RigidbodyType2D.Kinematic;
}

// Call from Update; returns true when the body is standing on a surface.
public bool Move(float moveX, float speed)
{
    Rigidbody2D.SlideResults r = _rb.Slide(new Vector2(moveX * speed, 0f), Time.deltaTime, slide);
    return r.surfaceHit;   // RaycastHit2D converts to bool
}
```

## 4. 一方向プラットフォーム

プラットフォームに `PlatformEffector2D` を追加し、`useOneWay = true` と `surfaceArc`（180は上半分）を設定し、そのコライダーに **エフェクターで使用** をチェック（コードでは `collider.usedByEffector = true`）。このチェックがなければ、効果は発揮されない。落下するようにするには、一時的にペアを無視する（`Physics2D.IgnoreCollision(playerCollider, platformCollider, true)`）後、再び設定する。

## 5. コードにおけるレイヤーとシミュレーション設定

```csharp
int player = LayerMask.NameToLayer("Player"), enemy = LayerMask.NameToLayer("Enemy");
Physics2D.IgnoreLayerCollision(player, enemy, true);           // separate from the 3D matrix
bool ignored = Physics2D.GetIgnoreLayerCollision(player, enemy);
```

`Physics2D.simulationMode` はデフォルトで `FixedUpdate` である。`Update` は1フレームごとに1回ステップを実行し、`Script` はあなたが `Physics2D.Simulate(deltaTime)` を呼び出したまでステップを実行しない。『重力がない』プロジェクトはしばしば `m_SimulationMode` が `ProjectSettings/Physics2DSettings.asset` で変更されている。

## リードバックチェック

Unity CLI と準備されたエディタで、プレイモード中に：

```bash
unity command script eval --code 'var rb = Object.FindAnyObjectByType<Rigidbody2D>(); return rb.name + " " + rb.bodyType + " v=" + rb.linearVelocity + " sim=" + rb.simulated;'
```

その場合、同じ値を PlayMode テストアサートまたは一時的な `Debug.Log` に設定し、エディタログを確認する。
