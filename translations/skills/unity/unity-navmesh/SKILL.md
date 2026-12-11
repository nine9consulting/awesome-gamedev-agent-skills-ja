<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity NavMesh (AI Navigation)

NPCにUnity 6.3 LTS (6000.3)でのAI Navigationパッケージ2.0によるパスファインディングを提供する：歩行可能な表面を焼き付ける、障害物の周りをエージェントが移動するようにし、メッシュとパスが存在することを読み取り確認する。

> **バージョントラップ:**旧組み込みナビゲーションウィンドウ(オブジェクトおよびベイクタブ、ナビゲーション)
> 静的"フラグ)はなくなった。焼き付けはコンポーネントベースである：`NavMeshSurface`
> (`Unity.AI.Navigation`, パッケージ`com.unity.ai.navigation`) は焼き付け設定とを保持する。
> ベイクデータ。 パッケージの  **ウィンドウ > AI > ナビゲーション**エージェントの種類と領域のみを編集します。
> 実行時API (`NavMeshAgent`, `NavMesh`, `NavMeshObstacle`) は`UnityEngine.AI`に残る。

## 使いどころ

- エージェントはターゲットへ歩く、追跡、またはパトロールする必要がある；レベルには焼き込み済みの表面が必要；ドアや箱は実行時におけるパスをブロックすべきである；ターゲットが到達可能かどうかを知る必要がある
- プロジェクトには `com.unity.ai.navigation` が存在し、`NavMeshSurface` が含まれているか、あるいは `UnityEngine.AI` を使用しているスクリプトがある。

**使用しない場合：** が移動のタイミングと場所を決定 → `game-ai`または`ai-behavior-trees-utility-ai`; パスフィンドではない力駆動またはキネマティック移動 → `unity-physics`。もしUnityの公式`initialize-ai-navigation`スキルがインストールされ、エディタが接続されている場合、そのスキルはコンポーネントを追加・バケすることができる。このスキルは依然としてアジェンタコードおよびチェックを所有している。

## 作業手順

1. **パッケージにゲート**探してください  `com.unity.ai.navigation`で `Packages/packages-lock.json`だけでなく `manifest.json`エディタが解決していないパッケージは、追加されたことのない「タイプ未発見」のエラーと同じものを生成します。 見つからない場合は、追加する前に尋ねてください `manifest.json`.
2. **インベントリを確認した上で何かを追加する** でシーンを検索し、`NavMeshSurface`、`NavMeshAgent`、`NavMeshObstacle`、`NavMeshLink` および廃止された `OffMeshLink` を確認する。エージェントタイプ（半径、高さ、ステップ、傾斜）およびエリア名は `ProjectSettings/NavMeshAreas.asset` に存在する（`m_Settings`、`areas`）。
3. **表面をバケる** 1つのパスを選択する。
   - Unity と CLI が準備されたエディタ環境において：まだ `NavMeshSurface` をバケするコマンドが存在しない。`navmesh bake_surfaces` は `com.unity.pipeline` 1.0 で常に失敗するステブであり、`navmesh bake` は古い組み込みバケ機能である。別のパスを使用し、その後 CLI（ステップ6）で確認を行う。
   - プロセッダルまたはストリーミングされたレベル：幾何学が存在する後で `surface.BuildNavMesh()` を呼び出す（パターン3）。ディスクに保存されない。
   - それ以外の場合は、ユーザーに選択を依頼してください  GameObjectで  `NavMeshSurface`そしてプレスする **バケ**次に、ファイルから確認してください(ステップ6)。 ジオメトリのたびに再ベイクを行い、 `NavMeshModifier`s またはエージェントの設定が変更されました。
4. **`NavMeshAgent` を追加する** エージェントタイプが焼き込み済みのものと一致するもので、メッシュ上にスパーンされたもの。`SetDestination` で制御し、`pathPending` および `remainingDistance` で到達を検出する。
5. **実行時におけるパスブロッキング**と  `NavMeshObstacle`そして  `carving = true`リベークの代わりに。 別々の島々(レッジ、隙間)を橋で橋で橋で渡る `NavMeshLink`.
6. **確認** 以下のチェックを行う。

## パターン

### 1. リペイプタイマーを使って追跡する

```csharp
using UnityEngine;
using UnityEngine.AI;

[RequireComponent(typeof(NavMeshAgent))]
public class Chaser : MonoBehaviour
{
    [SerializeField] private Transform target;
    [SerializeField] private float repathInterval = 0.2f;
    private NavMeshAgent _agent;
    private float _nextRepath;

    private void Awake() => _agent = GetComponent<NavMeshAgent>();

    private void Update()
    {
        if (!target || Time.time < _nextRepath) return;
        _nextRepath = Time.time + repathInterval;
        _agent.SetDestination(target.position);
    }

    // pathPending guards the frames before the first path exists.
    public bool HasArrived() =>
        !_agent.pathPending && _agent.remainingDistance <= _agent.stoppingDistance;
}
```

### 2. コミットする前に到達可能性を確認する

```csharp
public static bool CanReach(NavMeshAgent agent, Vector3 destination)
{
    var path = new NavMeshPath();
    agent.CalculatePath(destination, path);
    return path.status == NavMeshPathStatus.PathComplete;   // Partial means another island
}
```

### 3. 実行時にバケを行い、ギャップを埋める

```csharp
using Unity.AI.Navigation;
using UnityEngine;

public class LevelNav : MonoBehaviour
{
    [SerializeField] private NavMeshSurface surface;

    // Call after spawning the level geometry.
    public void Rebuild() => surface.BuildNavMesh();

    // One-way drop from a ledge to the floor below.
    public NavMeshLink AddDrop(Vector3 ledge, Vector3 landing)
    {
        var link = gameObject.AddComponent<NavMeshLink>();
        // Points are local to this GameObject; the link ignores its scale.
        Quaternion toLocal = Quaternion.Inverse(transform.rotation);
        link.startPoint = toLocal * (ledge - transform.position);
        link.endPoint = toLocal * (landing - transform.position);
        link.width = 1f;
        link.bidirectional = false;
        return link;
    }
}
```

## 確認

使用したパスを明記する

- **Unity CLI で準備されたエディタ：** バイク後の処理でメッシュを読み取り、実際のパスを再取得します：

  ```bash
  unity command script eval --code 'var t = UnityEngine.AI.NavMesh.CalculateTriangulation(); return "triangles=" + t.indices.Length / 3;'
  unity command script eval --code 'var p = new UnityEngine.AI.NavMeshPath(); UnityEngine.AI.NavMesh.CalculatePath(GameObject.Find("Enemy").transform.position, GameObject.Find("Player").transform.position, UnityEngine.AI.NavMesh.AllAreas, p); return p.status.ToString();'
  ```

  三角形がゼロであることは、バケやロードが行われていないことを意味する。プレイモードでは、各エージェントに対して `agent.isOnNavMesh` および `agent.pathStatus` を読み取る。現在のコマンド名を `unity command --query navmesh` で確認する。
- **CLIなし：** バケド表面はシーンファイルに参照を保持する。`.unity` をグリープし、表面の `m_NavMeshData:` 行を検索する。`{fileID: 0}` は表面がバケられていないか、クリアされたことを意味し、`guid:` はバケドデータが存在することを意味する（資産ファイルが存在することを確認）。その後、シーンを読み込み、`NavMesh.CalculatePath` を2つの既知ポイント間で呼び出し、`PathComplete` を検証するPlayModeテストを記述する。実行方法は `unity-csharp-scripting` に記載されている。
- **確認できない行動：** にユーザーにプレイを開始させ、各エージェントがターゲットに到達したかどうか、およびその概算時間の報告を求める。

## 注意事項

- **バケタブやナビゲーションスタティックを検索中** はAIナビゲーション2.0で削除された。`NavMeshSurface` からビイクを行う。
- **森を通過するルートがリバケイ後に消えてしまった。** AI Navigation 2.0.16以降、バケは地形に塗られたツリーを含む。プレファブに `NavMeshModifier` を設定して「オブジェクトの削除」を選択することで、ツリーを除外する。
- **エージェントは移動せず、元の位置にワープする。** それは焼き込み済みのメッシュに含まれていない、または表面が焼き込み済みになっていない、あるいは有効になっていない（アクティブなGameObjectsにのみ有効な表面がデータを読み込む）。`NavMesh.SamplePosition`を使ってスポーンをスナップし、`agent.Warp`を使って移動させること。Transformを動かさない。
- **`PathPartial`.** ターゲットは別の島にある。`NavMeshLink`を追加または幾何学を拡張し、一つの表面が両方をカバーするようにする。部分的なパスは近い端までしか到達しない。
- **エージェントは新しいジオメトリを無視する。** メッシュは焼き込みデータである。実行時プロパティには刻印`NavMeshObstacle`または`BuildNavMesh()`が必要である。
- **NPC に Rigidbody が存在すると、エージェントがジッターまたはズレを起こす。** エージェントと非運動体の`Rigidbody` がどちらもTransformを移動させる。エージェントが制御している間は、その体を運動体に変更する。
- **同じ GameObject 上に `NavMeshObstacle` を持つエージェントは、回転またはスライドを起こす。** 自分自身を回避する。一度に一つだけを有効にし、たとえばNPCが停止したときにエージェントをオフにし、障害物をオンにする。
- **エージェントのサイズが焼き付けられたエージェントタイプと一致しない。** ガップに詰まってしまうか、浮遊してしまう。エージェントのタイプ、半径、高さは表面のエージェントタイプと一致させる必要がある。
- **古いシーンにおける `OffMeshLink`。** AIナビゲーション2.0で廃止され、追加コンポーネントメニューから削除された。`NavMeshLink` に置き換えるべきで、これはTransformエンドポイントと`activated`フラグを追加する。
- **多くのエージェントに対して、毎フレーム `SetDestination` を実行する。** パス検索が無駄になる。タイマーで再パス（パターン1）またはターゲットが閾値を超えて移動したときに再パスする。
- **エージェント同士がジャッターする。** `avoidancePriority`および障害回避品質を調整するか、動きが決まらないブロッカーには障害物を使用する。

## 参考資料

- AIナビゲーション（手動）：https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/index.html（`NavMeshSurface`、`NavMeshLink` および「NavMesh エージェントとその他のコンポーネントの使用」ページを参照し、バケ設定を変更するか、エージェントを物理と混在させる場合に適用）。

## 関連 Skills

- `game-ai`: エンジン中立の決定(FSM、ステアリング、パーセプション) がこの移動を使用する場合。
- `unity-csharp-scripting`: アジェンタ周辺のMonoBehaviour、テストアセンブリおよび`.meta`チェック機能。
- `tower-defense`、`fps-shooter`: パスフィンドとゲームプレイを組み合わせたジャンル。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- AI Navigation 2.0.17(2026-11-23リリース)は、最新の2.0パッケージです  Unity6000.0以降、  Unityパッケージレジストリ(https://packages.unity.com/com.unity.ai.navigation) `NavMeshSurface.m_NavMeshData`,  `NavMeshLink`プロパティおよび  `BuildNavMesh`2.0.17パッケージソースで確認されました。
- `OffMeshLink`の非推奨: https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/whats-new.html
- `navmesh bake_surfaces`は`com.unity.pipeline` 1.0.1において常に失敗するスタブ。
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/commands/baking.html
- 実行時APIはUnity C#リファレンスソースのタグ6000.3.28f1で確認され、`Modules/AI/` (`NavMesh.CalculateTriangulation`、`CalculatePath`、`SamplePosition`、`NavMeshAgent.isOnNavMesh`)。
