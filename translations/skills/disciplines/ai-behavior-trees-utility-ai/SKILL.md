<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 行動木とユーティリティAI

行動木（BT）はエージェントに順序付きで中断可能な優先度を提供し、ユーティリティAIはすべての選択肢を評価し、最も望ましいものを選ぶ。コードはシンプルC#であり、どのエンジンにも移植可能である。ただし、非自明な部分はライフサイクル契約（誰が何をいつリセットするか）であり、ほぼすべてのBTのバグがここに存在する

## 使いどころ

- 再利用可能な行動木ランタイムを構築または修正：ブラックボード、葉、コンポジット、デコレーター。
- ユーテイリティ決定器を構築：曲線、考慮事項、ヒステリシスを備えたセレクタ。
- これらを組み合わせ：行動木のブランチが、攻撃やターゲットの選択を評価した結果（評価値付き）をユーティリティに渡すようにします。

**このスキルではない：** FSM と BT、ステアリング、A*、フロー場、認識が `game-ai` に属する。Unrealの `BehaviorTree`/`Blackboard` アセット、`BTTask`/`BTService`、EQS および StateTree は `unreal-behavior-trees` に属する。物理的に移動するエージェント（`NavMeshAgent`、`NavigationAgent3D`）はエンジンのナビゲーションスキルに属する。

## 作業手順

1. **存在するものを読み込む。** 現在のAIコード、タイクサイト、世界の読み方を確認する。プロジェクトに既にBTプラグイン（Godot LimboAI または Beehave、Unity 行動、NodeCanvas）が存在する場合、それらを拡張するようにする。
2. **デフォルトの形状を選びなさい：BTは外側、ユーティリティは内側。** BTは「攻撃」「逃走」「徘徊」を決定；攻撃ブランチ内に存在するユーティリティノードがその選択を決定する。すべてのトップレベル行動が評価されたトレードオフ（需要に基づく村人）である場合にのみ、トップレベルでユーティリティを使用する。その他の場合は、デバッグが困難で、スワッティングが発生しやすい。
3. **まずブラックボードを設計する。** 観測が事実（`targetPos`, `health01`, `distToPlayer`）を記録し、葉ノードがそれらを読み取る。ノード同士の参照は一切保持されない。
4. **複合体ごとにメモリ型か反応型を選択する。** トップレベルに存在する優先選択は反応的であり、高いブランチが優先的に実行できる。`Sequence` の最初の子がガード条件である場合、それは`ReactiveSequence`でなければならない。そうでなければ、アクションが実行された時点でガードがチェックされなくなる。
5. **すべてのユーティリティ入力を0〜1に正規化する。** カーブを経由して結合する；0の場合は補償をかけて乗算し、0が拒否されるようにする。
6. **決定の周期をチェックする。** （ほとんどのNPCで5-15 Hz）を蓄積器から取得し、エージェント間でずらして配分する。移動とアニメーションは毎フレーム実行される。
7. **ヘッドレスチェックでそれを証明する。** （以下）：ブラックボードをスクリプト化し、N回タイクを実行し、ステータスシーケンスとリセットカウントを確認する。チューニング中に、実行中の葉ノードおよび各アクションのスコアを画面に描画する。

## ライフサイクル契約。

各ノードは`Success`、`Failure`、または`Running`を返す。親ノードは、子ノードが終端ステータスを返した時点でそれをリセットし、かつ子ノードを放棄する際には`Running`を実行する。木構造自体は終端ルートをリセットする。`Reset()`はイデマルプト（idempotent）でなければならない。また、実行に固有の状態（タイマー、予約）のみをクリアし、コールドダウン期限のような永続的な状態は一切クリアしない

```csharp
// Selector = fallback/OR: return the first child that is not Failure.
// `Current` (from Composite) remembers a Running child so the next tick resumes there.
public sealed class Selector : Composite
{
    public override Status Tick(Blackboard bb, float dt)
    {
        for (; Current < Children.Count; Current++)
        {
            var s = Children[Current].Tick(bb, dt);
            if (s == Status.Running) return Status.Running;            // resume here next tick
            Children[Current].Reset();                                // terminal child can re-enter cleanly
            if (s == Status.Success) { Current = 0; return Status.Success; }
        }
        Current = 0;
        return Status.Failure;                                         // every child failed
    }
}
```

これはメモリの変種です。先取りすることはできません。 `Sequence`, `ReactiveSelector`, `ReactiveSequence`, `Parallel`装飾業者および  `BehaviorTree`同じ契約に従ってください `references/behavior-tree-core.md`.

## ユーティリティスコアリングを1つのスニペットで実現する。

```csharp
// A consideration maps one raw fact to 0..1 through a response curve.
float Score(Blackboard bb)
{
    float distance01 = Curves.InverseLerp01(bb.Get<float>("distToPlayer"), 20f, 2f); // near = 1
    float health01   = Curves.Sigmoid(bb.Get<float>("health01"), k: 8f, mid: 0.4f);  // hurt = low
    // A 0 in any factor still vetoes the action; compensation stops each extra
    // consideration from dragging every score toward 0. No allocation per call.
    return Curves.Compensate(distance01 * health01, count: 2);
}
```

選択：現在進行中のアクションに対してインエラの補正が約0.05、デフォルトはargmax；デザイナーが多様性を求める場合、ソフトマックス（温度約0.2）を使用する。

## ヘッドレス・タイク・テスト

プロジェクトのテストランナー（Unityテストフレームワーク、GdUnit4、xUnit）でこの構造を実行し、目視で調整する前に実行する。`Assert`はフレームワークのアサートを指す。プローブ葉はターンをカウントし、リセットするため、ライフサイクルのバグが数値として現れる

```csharp
sealed class Probe : Leaf
{
    public int Ticks, Resets; readonly int _after; readonly Status _end;
    public Probe(int after, Status end = Status.Success) { _after = after; _end = end; }
    public override Status Tick(Blackboard bb, float dt) => ++Ticks >= _after ? _end : Status.Running;
    public override void Reset() { Ticks = 0; Resets++; }
}
// Guard lost mid-action: the running action must be aborted, not resumed.
var bb = new Blackboard(); var chase = new Probe(after: 3);
var seq = new ReactiveSequence().Add(new Condition(b => b.Get<bool>("sees"))).Add(chase);
bb.Set("sees", true);  Assert(seq.Tick(bb, 0.1f) == Status.Running);
bb.Set("sees", false); Assert(seq.Tick(bb, 0.1f) == Status.Failure && chase.Ticks == 0);
```

カバーすべき内容は、`Wait`が連続して2回実行されても、それぞれの実行が完全な時間を使うこと、ガードが失われた場合にそのアクションが中止されること、ブランチが中止された後でもコールドダウンがブロックされること、すべてのアクションが0点を獲得した場合にユーティリティが`null`を返すこと（呼び出し側が対応）である

## 注意事項

- **ガードが再チェックされない** メモリ `Sequence` が実行中の子を再開するため、`[CanSeePlayer?, Chase]` が視界を失った後も永遠に追いかける。`ReactiveSequence` を使用するか、ブラックボード入力が消えたらアクションを失敗させる。
- **優先度は一切プリエミプトされない** メモリ `Selector` がルートにある場合、実行中のパトロールを再開し、攻撃を再び要求しない。トップレベルの優先選択子は反応的であり、その枝を放棄した際に`Reset()`を実行しなければ、その枝の移動またはアニメーションが継続する。
- **タイムドリブンアクションが2回目で即時終了** `Wait`/`Repeat` アクセュレーターがクリアされなかったのは、親が終端子の`Reset()`をスキップしたため。
- **クールダウン回避** `Cooldown` が`Reset()`内で準備完了時間をクリアする場合、エージェントが枝間の切り替えを繰り返すたびに攻撃を実行する。リセット間で期限を維持する。
- **`Parallel`は完了した子ノードを再起動する** 成功した子プロセスを再起動すると、そのプロセスが再び開始され、`RequireAll`は1ターンですべての子プロセスが成功することを確認しない。各子プロセスの結果を保存する。
- **`Sequence`内のコールドダウンはエージェントをパトロールに戻す** 1ターンごとにブロッキングされた場合に、`ForceSuccess`をラップする。"冷却期間を待つ"という場合に、ブランチを保持するようにする。
- **複合範囲** 0〜100の範囲にある考慮事項が他の0〜100の範囲にあるものと並んで存在する場合、1つが優先され、重みが無意味になる。すべてのカーブ出力の範囲を0〜1にクリップする。
- **シンプルな製品はより多くの考慮を受けて沈む** 5つの0.8の要因は0.33になる。補償係数(`Curves.Compensate`)を適用し、完全に0を veto として保持する。
- **インエリアが否決されたアクションを再生する** ヒステリシスボーナスは、正の原始スコアにのみ加算する。
- **ソフトマックスがオーバーフロー** 小さな温度（`exp(score / 0.01)` はfloatで無限大）の場合。まず`exp`の最良スコアを引く。
- **ガベージコレクションのピーク** スポーン時に一度だけツリーを構築する；`Tick` は何も割り当てない（LINQ なし、ローカル変数をキャッチするクロージャーなし、ホットブラックボードでのボックス化なし）。頻繁にタイクを実行するエージェントには、`Dictionary<string, object>` をフィールドクラスに代用する。
- **葉の間で命が消費される** 条件内でのレイキャストおよびパスクエリがCPUを支配する；認識キャッシュはブラックボードに事実を記録し、パスファインディングはタイマーで実行する。

## 参考資料

- `references/behavior-tree-core.md`：実行時自身（ブラックボード、基底クラス、すべてのコンポジット含む、包括的に反応型のもの、`Parallel`、デコレーター、`BehaviorTree`）を読み取るとき
- `references/utility-ai-system.md`: スコアリングの構築時に読み込まれる（カーブライブラリ、補償、`Consideration`、`UtilityAction`、argmaxおよびsoftmax選択）。
- `references/practical-examples.md`: 完全なエージェントを適応させる必要があるときに読み込まれる（ガードパトロール／戦闘BT、ニーズに基づく村人、ハイブリッド`UtilitySelectorNode`）。
- `references/best-practices-and-pitfalls.md`: 複数エージェントへのスケーリングやデバッグ時に読み込まれる（タイムスライス、AILOD、イベント駆動による中止、デバッグオーバーレイ、再現可能なランダム性）。

## 関連 Skills

- `game-ai`: 决定モデルの選択、FSM、ステアリング、パスファインディング、認識。
- `unreal-behavior-trees`: UnrealのアセットベースBT、ブラックボード、EQSおよびStateTree。
- `unity-navmesh`: 「移動する」という意図を実行する`NavMeshAgent`。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- ザ  C#エンジンタイプのないコンパイル。 葉の使い方の例  Unity6  `Vector2`メンバー名(`magnitude`, `normalized`, `sqrMagnitude`)  Godot4  C#用途 `Length()`, `Normalized()`, `LengthSquared()`;  `System.Numerics.Vector2`用途  `Length()`そして `Vector2.Normalize(v)`.
- リポジトリのテスト`tests/test_ai_examples.py`は、.NET 10 SDKで公開されたブロックをコンパイルし、ライフサイクルシナリオを実行する。
- 拡張すべきBTプラグイン（最新リリースはチェック：Unity ベイハビア `com.unity.behavior` 1.0.17、LimboAI 1.8.1およびBeehave 2.9.3 for Godot）。
- 出典：デイブ・マーカーとマイク・レーウェルの「Building a Better Centaur: AI at Massive Scale」、GDC 2015 AIサミット（https://www.gdcvault.com/play/1021848）；Unityパッケージレジストリ（https://packages.unity.com/com.unity.behavior）；GitHubリリースのlimbonaut/limboaiおよびbitbrain/beehave。
