<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 行動木コア：ブラックボード、ノード、葉、コンポジット、デコレータ

コンテンツ：
1. ブラックボード（辞書およびフィールド変体）
2. ノードベースと`Reset()`契約
3. ベースクラス：葉、コンポジット、デコレータ
4. 条件葉ノード
5. アクション葉(`MoveToTarget`, `Wait`)
6. コンポジット：`Sequence`, `Selector`, `ReactiveSelector`, `ReactiveSequence`, `Parallel`
7. デコレーター：`Inverter`, `ForceSuccess`, `Repeat`, `Cooldown`
8. ツリーの実行(`BehaviorTree`, フルエンテントアセンブリ)

完全で、配分意識に強い  C#行動ツリーランタイム。 木の論理は平凡である  C#エンジンタイプが不要。例葉はAを使用します  `Vector2`と Unityメンバー名(`magnitude`, `normalized`, `sqrMagnitude`) で、彼らは次のようにコンパイルする  Unity6. で  Godot4  C#同じ葉が必要です `Length()`,  `Normalized()`そして `LengthSquared()`エンジンの外側、  `System.Numerics.Vector2`ありますか `Length()`,  `LengthSquared()`そして `Vector2.Normalize(v)`. コンクリート製の操作で、エンジンの変形やナビゲーションに葉をつねってください。

1行の契約:すべてのノード  `Tick`返品 `Success`, `Failure`または `Running`そして、親がそれの意味を決める。 スポーンで一度木を作りましょう。1点あたりの割り当てを無料にしてください。

## ブラックボード — 共有状態システム

**ブラックボード**はエージェンツの作業メモリである。葉ノードが読み書きし、ノードは他のノードへの参照を持たない。この間接性が、同じ`MoveTo`アクションが追跡、パトロール、逃走のサブツリーを提供し、サブツリーが敵タイプ間で再利用できるようにする。

```csharp
using System.Collections.Generic;

// A typed key/value store. Keys are strings (or use enum/int keys to avoid hashing cost).
public sealed class Blackboard
{
    private readonly Dictionary<string, object> _values = new();

    public void Set<T>(string key, T value) => _values[key] = value!;

    public T Get<T>(string key, T fallback = default!)
        => _values.TryGetValue(key, out var v) && v is T t ? t : fallback;

    public bool TryGet<T>(string key, out T value)
    {
        if (_values.TryGetValue(key, out var v) && v is T t) { value = t; return true; }
        value = default!;
        return false;
    }

    public bool Has(string key) => _values.ContainsKey(key);
    public void Remove(string key) => _values.Remove(key);
}
```

ホットエージェントの場合は、**フィールド構造のブラックボード**（クラス上のパブリックフィールド）を文字列辞書よりも優先すべきです——ハッシュ化とボックス化が完全に削除されます。設計者が実行時に入力キーを追加する場合や、ボードをシリアライズする場合は、辞書形式を使用してください。

```csharp
// Zero-allocation alternative: a plain data object shared by every node on this agent.
public sealed class AgentContext
{
    public Vector2 Position;
    public Transform Target;      // null when no target
    public Vector2 Home;
    public float LastSeenTime;
    public readonly List<Vector2> Path = new();
}
```

## ノードのベースとステータス

```csharp
public enum Status { Success, Failure, Running }

// Every node in the tree derives from Node. dt is the decision-step delta (may differ from frame dt).
public abstract class Node
{
    public abstract Status Tick(Blackboard bb, float dt);

    // Parents reset terminal children and aborted branches; BehaviorTree does so for the root.
    // Clear execution-local state and release reservations. Repeated resets must be harmless.
    public virtual void Reset() { }
}
```

親が電話する  `Reset()`子供が帰ってきた直後  `Success`または `Failure`そして、彼らが放棄したとき  `Running`ブランチ。 ルートは同じルールに従います `BehaviorTree`. リセットはまさに無能である必要があります。祖先は、すでに清潔な子どもを再びリセットするかもしれません。 実行率とローカル状態(タイマー、アニメーション、予約)を明確にし、クールダウンの締め切りなどの永続的状態を維持します。 ノードにマークを付与するコードは、この親の責任を直接引き受けます。

## ベースクラス：葉、コンポジット、デコレータ

すべての木に適用される3つの構造ノードの種類：

```csharp
// A leaf does the actual work; it has no children.
public abstract class Leaf : Node { }

// A composite has many children and defines how their statuses combine (see Composites below).
public abstract class Composite : Node
{
    protected readonly List<Node> Children = new();
    protected int Current;                       // resume index for Running composites

    public Composite Add(Node child) { Children.Add(child); return this; }

    public override void Reset()
    {
        Current = 0;
        foreach (var c in Children) c.Reset();
    }
}

// A decorator wraps exactly one child and transforms its status or gates it (see Decorators below).
public abstract class Decorator : Node
{
    protected Node Child = default!;
    public Decorator Wrap(Node child) { Child = child; return this; }
    public override void Reset() => Child.Reset();
}
```

## 条件葉ノード — 時間的に瞬間的な述語

**条件** は黒板を読み取り、同じターンに `Success` または `Failure` を返します。`Running` を返すことはなく、ゲーム状態を変更することもありません。再利用可能な述語は、テストを注入した小さなクラスまたは名前付き条件のサブクラスとして表現します。

```csharp
// Generic condition: succeed when a predicate over the blackboard holds.
public sealed class Condition : Leaf
{
    private readonly System.Func<Blackboard, bool> _predicate;
    public Condition(System.Func<Blackboard, bool> predicate) => _predicate = predicate;

    public override Status Tick(Blackboard bb, float dt)
        => _predicate(bb) ? Status.Success : Status.Failure;
}

// Named condition when the check is non-trivial or reused across trees.
public sealed class CanSeeTarget : Leaf
{
    private readonly float _sightRange;
    public CanSeeTarget(float sightRange) => _sightRange = sightRange;

    public override Status Tick(Blackboard bb, float dt)
    {
        if (!bb.TryGet<Vector2>("targetPos", out var target)) return Status.Failure;
        var self = bb.Get<Vector2>("position");
        // Real games also raycast for line of sight; keep the check cheap and cache the result.
        return (target - self).sqrMagnitude <= _sightRange * _sightRange
            ? Status.Success : Status.Failure;
    }
}
```

`System.Func`を事前に割り当てしたデリゲートに注意：木構造が構築される際に条件**一度**を設定し、1ターンごとに設定するのではなく、評価中にクロージャーが割り当てられるのを防ぐ。

## アクションが終了 — 多フレームワークで実行され、Runningを返す

**アクション**は完了するまで作業を行い`Running`を返し、完了した後は`Success`（または`Failure`が不可能な場合）を行う。`Running`を返すことで、歩行、アニメーション、または時間制限付き待機などは複数ターンにわたって実行され、親が再起動されない。

```csharp
// Move toward a blackboard target; Running until within arrive radius, then Success.
public sealed class MoveToTarget : Leaf
{
    private readonly float _speed, _arriveRadius;
    public MoveToTarget(float speed, float arriveRadius)
    { _speed = speed; _arriveRadius = arriveRadius; }

    public override Status Tick(Blackboard bb, float dt)
    {
        if (!bb.TryGet<Vector2>("targetPos", out var target)) return Status.Failure;
        var pos = bb.Get<Vector2>("position");
        var offset = target - pos;
        if (offset.magnitude <= _arriveRadius) return Status.Success;   // arrived

        pos += offset.normalized * _speed * dt;
        bb.Set("position", pos);          // in an engine, drive the NavMeshAgent / CharacterBody here
        return Status.Running;            // keep going next tick
    }
}

// A timed wait — the canonical Running action, useful for patrol pauses and cooldown holds.
public sealed class Wait : Leaf
{
    private readonly float _duration;
    private float _elapsed;
    public Wait(float duration) => _duration = duration;

    public override Status Tick(Blackboard bb, float dt)
    {
        _elapsed += dt;
        if (_elapsed < _duration) return Status.Running;
        return Status.Success;
    }

    public override void Reset() => _elapsed = 0f;   // restart cleanly if the branch is re-entered
}
```

`Wait`理由を示す  `Reset()`問題:その  `_elapsed`アキュムレータは完了または中止時にクリアリングしなければならず、あるいは2回目の実行が即座に終了する必要があります。

ザ `Sequence`/`Selector`/ `Parallel`実行ロジックとデコレータライブラリは、これらのベースクラスに直接構築されます。以下のコンポジットおよびデコレーターセクションを参照してください。

## 子ステータスの合成

複合材料は木の制御流流である。 あなたが常に使う2つは  `Sequence`(AND)および  `Selector`(または/フォールバック);  `Parallel`同時分岐をカバーします。

```csharp
// Sequence = AND: tick children in order; stop at the first that is not Success.
// Resumes at the Running child next tick ("memory" variant).
public sealed class Sequence : Composite
{
    public override Status Tick(Blackboard bb, float dt)
    {
        for (; Current < Children.Count; Current++)
        {
            var s = Children[Current].Tick(bb, dt);
            if (s == Status.Running) return Status.Running;   // resume here next tick
            Children[Current].Reset();                       // ready for its next execution
            if (s == Status.Failure) { Current = 0; return Status.Failure; }
        }
        Current = 0;
        return Status.Success;                                // every child succeeded
    }
}

// Selector = OR / fallback: return the first child that is not Failure.
public sealed class Selector : Composite
{
    public override Status Tick(Blackboard bb, float dt)
    {
        for (; Current < Children.Count; Current++)
        {
            var s = Children[Current].Tick(bb, dt);
            if (s == Status.Running) return Status.Running;   // resume here next tick
            Children[Current].Reset();
            if (s == Status.Success) { Current = 0; return Status.Success; }
        }
        Current = 0;
        return Status.Failure;                                // every child failed
    }
}
```

**メモリベースと反応型** 上記の*記憶する*以降の`Running`子ノードに進み、そこから再開する。これは効率的だが、優先度の高い兄弟ノードが中断できない。戦闘AIの一般的なケースである**反応型**セレクタでは、毎ターン0番目のインデックスから子ノードを再チェックし、早期の子ノードが意思を変更した場合に進行中のブランチを中止する。

```csharp
// Reactive selector: earlier (higher-priority) children can preempt a lower running branch.
public sealed class ReactiveSelector : Composite
{
    private int _running = -1;
    public override Status Tick(Blackboard bb, float dt)
    {
        for (int i = 0; i < Children.Count; i++)
        {
            var s = Children[i].Tick(bb, dt);
            if (s != Status.Running) Children[i].Reset();
            if (s == Status.Failure) continue;
            if (_running != -1 && _running != i) Children[_running].Reset();  // abort old branch
            _running = s == Status.Running ? i : -1;
            return s;                                       // Success or Running
        }
        _running = -1;
        return Status.Failure;
    }

    public override void Reset() { base.Reset(); _running = -1; }
}
```

反応型セレクタは自身の*子供*を0番目から再評価するが、メモリ`Sequence`を持つ子ノードは自身の進行中のアクションを継続するため、そのシーケンスの先頭条件がアクション実行中に再チェックされない。条件が進行中のアクションを常に監視する必要がある（「プレイヤーが見える限り追跡する」）場合、**反応型シーケンス**を使用する。

```csharp
// Reactive sequence: re-checks every child from index 0 each tick. If an earlier child stops
// succeeding, the later Running child is aborted with Reset(). Put only conditions (or cheap,
// repeatable actions) in front of the long-running child.
public sealed class ReactiveSequence : Composite
{
    private int _running = -1;
    public override Status Tick(Blackboard bb, float dt)
    {
        for (int i = 0; i < Children.Count; i++)
        {
            var s = Children[i].Tick(bb, dt);
            if (s != Status.Running) Children[i].Reset();
            if (s == Status.Success) continue;
            if (_running > i) Children[_running].Reset();   // an earlier child stopped us
            _running = s == Status.Running ? i : -1;
            return s;                                       // Failure or Running
        }
        _running = -1;
        return Status.Success;
    }

    public override void Reset() { base.Reset(); _running = -1; }
}
```

`Parallel`未完の子ども一人ひとりを一歩一歩踏め、政策で解決する――いつ成功するか  *any*(または *all*成功すれば、失敗する  *any*(または *all*) 失敗する。 「ストアリング中に攻撃する」または「再生」に使用してください  VFX移動中。 すでに完成した子どもは、成功裏に子どもを再び再確認すると、それを再開するということを覚えておく必要があります。  `RequireAll`そうすれば、すべての子どもが同じダニで成功するのを決して見ることはない。

```csharp
public enum ParallelPolicy { RequireOne, RequireAll }

public sealed class Parallel : Composite
{
    private readonly ParallelPolicy _success, _failure;
    private Status[] _results = System.Array.Empty<Status>();   // per-child result; Running = unfinished

    public Parallel(ParallelPolicy success, ParallelPolicy failure)
    { _success = success; _failure = failure; }

    public override Status Tick(Blackboard bb, float dt)
    {
        int n = Children.Count;
        if (_results.Length != n)                                 // first tick (or children changed)
        {
            _results = new Status[n];
            System.Array.Fill(_results, Status.Running);
        }

        int successes = 0, failures = 0;
        for (int i = 0; i < n; i++)
        {
            if (_results[i] == Status.Running)
            {
                _results[i] = Children[i].Tick(bb, dt);
                if (_results[i] != Status.Running) Children[i].Reset();
            }
            if (_results[i] == Status.Success) successes++;
            else if (_results[i] == Status.Failure) failures++;
        }

        var outcome = Status.Running;
        if ((_failure == ParallelPolicy.RequireOne && failures > 0) ||
            (_failure == ParallelPolicy.RequireAll && failures == n)) outcome = Status.Failure;
        else if ((_success == ParallelPolicy.RequireOne && successes > 0) ||
                 (_success == ParallelPolicy.RequireAll && successes == n)) outcome = Status.Success;
        else if (successes + failures == n) outcome = Status.Failure; // all done, no policy met

        if (outcome != Status.Running) Reset();   // stop children still running, clear the record
        return outcome;
    }

    public override void Reset()
    {
        base.Reset();                              // resets every child
        System.Array.Fill(_results, Status.Running);
    }
}
```

## デコレーター — 1つの子要素をラップしてその意味を変更

デコレーターは新しい葉を追加せずにポリシーを追加：結果を反転、ステータスを強制、冷却期間に制限、または繰り返す。各デコレーターはちょうど1つの子要素をラップする。

```csharp
// Inverter: Success <-> Failure (Running passes through). "NOT".
public sealed class Inverter : Decorator
{
    public override Status Tick(Blackboard bb, float dt)
    {
        var s = Child.Tick(bb, dt);
        if (s != Status.Running) Child.Reset();
        return s switch
        {
            Status.Success => Status.Failure,
            Status.Failure => Status.Success,
            _              => Status.Running,
        };
    }
}

// ForceSuccess: swallow a child's failure so a Sequence keeps going (optional steps).
public sealed class ForceSuccess : Decorator
{
    public override Status Tick(Blackboard bb, float dt)
    {
        var s = Child.Tick(bb, dt);
        if (s != Status.Running) Child.Reset();
        return s == Status.Running ? Status.Running : Status.Success;
    }
}

// Repeat: run the child up to n times (n <= 0 = forever), restarting on each Success.
public sealed class Repeat : Decorator
{
    private readonly int _count;
    private int _done;
    public Repeat(int count) => _count = count;

    public override Status Tick(Blackboard bb, float dt)
    {
        var s = Child.Tick(bb, dt);
        if (s == Status.Running) return Status.Running;
        Child.Reset();                               // includes failure and the final repetition
        if (s == Status.Failure) { _done = 0; return Status.Failure; }
        _done++;
        if (_count > 0 && _done >= _count) { _done = 0; return Status.Success; }
        return Status.Running;
    }

    public override void Reset() { base.Reset(); _done = 0; }
}

// Cooldown: gate the child so it can only run once per interval (attack/ability rate-limiting).
// No Reset() override on purpose: aborting the branch must not clear the cooldown, or an agent
// that flickers between branches attacks every time it re-enters.
public sealed class Cooldown : Decorator
{
    private readonly float _seconds;
    private float _readyAt;
    public Cooldown(float seconds) => _seconds = seconds;

    public override Status Tick(Blackboard bb, float dt)
    {
        float now = bb.Get<float>("time");
        if (now < _readyAt) return Status.Failure;     // still cooling down
        var s = Child.Tick(bb, dt);
        if (s != Status.Running) Child.Reset();
        if (s == Status.Success) _readyAt = now + _seconds;
        return s;
    }
}
```

## ツリーの実行

ルートを締め、意思決定のリズムに合わせてチェックしてください。 行動図はそうする  **否定**すべてのレンダリングフレームにチェックマークをする必要があります。5– 15 HzほとんどのNPCやスラッシュには十分に使用できます  CPUコスト。

```csharp
public sealed class BehaviorTree
{
    private readonly Node _root;
    private readonly Blackboard _bb;
    public BehaviorTree(Node root, Blackboard bb) { _root = root; _bb = bb; }

    public Status Tick(float dt)
    {
        _bb.Set("time", _bb.Get<float>("time") + dt);   // keep a clock for Cooldown/Wait
        var s = _root.Tick(_bb, dt);
        if (s != Status.Running) _root.Reset();
        return s;
    }
}

// Fluent assembly — build once at spawn, then tick.
var tree = new BehaviorTree(
    new ReactiveSelector()
        .Add(new ReactiveSequence()                      // combat branch (highest priority)
            .Add(new CanSeeTarget(sightRange: 12f))      // re-checked every tick
            .Add(new MoveToTarget(speed: 6f, arriveRadius: 1.5f))
            // ForceSuccess: while the cooldown blocks the swing, the guard holds position
            // instead of failing the branch and stepping back into Patrol for a tick.
            .Add(new ForceSuccess().Wrap(new Cooldown(0.8f).Wrap(new AttackTarget()))))
        .Add(new Patrol(waypoints)),                     // fallback
    blackboard);
```

`Patrol`そして  `AttackTarget`ゲーム特有の葉先であり、スキルのガードが両方を定義する。
