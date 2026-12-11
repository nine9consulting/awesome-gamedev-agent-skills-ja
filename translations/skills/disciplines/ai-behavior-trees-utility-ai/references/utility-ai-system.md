<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ユーティリティAIシステム：カーブ、考慮事項、評価器

コンテンツ：
1. 応答曲線ライブラリ (`Curves`、含む `Compensate`)
2. 考慮事項
3. スコア付けされた行動と補償係数
4. 評価器：ヒステリシス付きargmax、ソフトマックス

ユーティリティAIは*「今すぐ最も望ましい行動はどれか？」*を算術的に処理する：各候補行動をいくつかの**考慮事項**で記述し、各事実を**正規化された応答曲線**を通じて0〜1に変換し、それらをスコアに組み合わせ、選択する。BTコアと同じC#のみのスタイル；`UtilityAction.Behavior`にはオプションのBTサブツリーが保持されており、ハイブリッドを実現する。

黄金則：**各考慮事項は0～1を出力する。** ランジの混在（一つは0〜1、もう一つは0〜100）は大きな値が支配し、重みが意味を失う。

## 応答曲線ライブラリ

曲線は*どう*を事実から欲求へと変換する。`t`は0〜1の標準化された入力（最初に`InverseLerp01`を使って事実を標準化する）。すべての出力は0〜1にクリップされる。

```csharp
public static class Curves
{
    public static float Clamp01(float x) => x < 0f ? 0f : x > 1f ? 1f : x;

    // Normalize a raw fact into 0..1 (a==0 output, b==1 output). Handles inverted ranges (a>b).
    public static float InverseLerp01(float x, float a, float b)
        => a == b ? (x >= b ? 1f : 0f) : Clamp01((x - a) / (b - a));

    // Linear: desire tracks the fact directly. The one-argument overload is what lets
    // `Curves.Linear` be passed as a Func<float, float>: optional parameters do not count
    // for method-group conversion, so a single method with defaults would not compile there.
    public static float Linear(float t) => Clamp01(t);
    public static float Linear(float t, float slope, float yIntercept)
        => Clamp01(slope * t + yIntercept);

    // Polynomial: exponent>1 = ease-in (low until high t); exponent<1 = ease-out (rises fast early).
    public static float Polynomial(float t, float exponent)
        => Clamp01((float)System.Math.Pow(Clamp01(t), exponent));

    public static float Quadratic(float t) => Polynomial(t, 2f);      // slow start, sharp finish
    public static float InverseQuadratic(float t)                     // fast start, gentle finish
        => Clamp01(1f - (1f - Clamp01(t)) * (1f - Clamp01(t)));

    // Exponential: k>0 grows steeply near 1; useful for "only care when nearly full/empty".
    public static float Exponential(float t, float k = 4f)
        => Clamp01(((float)System.Math.Exp(k * Clamp01(t)) - 1f) / (System.MathF.Exp(k) - 1f));

    // Logistic / sigmoid: a smooth S-curve with an adjustable threshold. k = steepness, mid = 0.5 crossing.
    public static float Sigmoid(float t, float k = 8f, float mid = 0.5f)
        => Clamp01(1f / (1f + System.MathF.Exp(-k * (Clamp01(t) - mid))));

    // Smoothstep: eased 0..1 with zero slope at both ends; good default for "soft threshold".
    public static float Smoothstep(float t) { t = Clamp01(t); return t * t * (3f - 2f * t); }

    // Compensation for a product of `count` factors (see "Scored actions" below).
    public static float Compensate(float product, int count)
    {
        if (count <= 1) return Clamp01(product);
        float modFactor = 1f - 1f / count;              // 0 for one factor, -> 1 as count grows
        float makeUp = (1f - product) * modFactor;
        return Clamp01(product + makeUp * product);     // a 0 product stays 0 (still a veto)
    }
}
```

意図により選び得る:  **線形**比例的な欲求のため;  **二次関数／指数関数**極端に問題になるだけ。  **シグモイド／スムーズステップ**軟弱な閾値(健康が横切ると逃れる――40%) 曲線を逆にする  `1 - curve(t)`(e.g健康が低下するにつれて、治癒への欲求が高まる。

## 考慮事項 — 一つの事実、一つの曲線

**考慮**は、事実読み取り器を曲線にバインドし、0〜1の要因を生成する。一度作成して再利用する；各ターンの状態を保持しない。

```csharp
public sealed class Consideration
{
    public readonly string Name;
    private readonly System.Func<Blackboard, float> _fact;   // raw or pre-normalized fact
    private readonly System.Func<float, float> _curve;       // maps the fact to 0..1

    public Consideration(string name, System.Func<Blackboard, float> fact,
                         System.Func<float, float> curve)
    { Name = name; _fact = fact; _curve = curve; }

    public float Evaluate(Blackboard bb) => Curves.Clamp01(_curve(_fact(bb)));
}
```

```csharp
// Example considerations for a "attack the player" action.
var proximity = new Consideration("proximity",
    bb => Curves.InverseLerp01(bb.Get<float>("distToPlayer"), 20f, 2f),  // near -> 1
    Curves.Smoothstep);

var myHealth = new Consideration("myHealth",
    bb => bb.Get<float>("health01"),
    t => Curves.Sigmoid(t, k: 8f, mid: 0.35f));                          // low health -> low desire
```

## スコア付けされた行動と補償係数

`UtilityAction`は、その`weight`倍の**組み合わせ**の評価を算出する。考慮値が正確に0であれば行動が拒否され、ほぼ0は単に低い優先度を意味する。考慮値を増やすにつれて、単純な乗算は過剰に罰則を課す。Dave Markの**補償係数**を適用することで、考慮値が増えてもスコアが不適切に下がるのを防ぐ。

```csharp
public sealed class UtilityAction
{
    public readonly string Name;
    public float Weight = 1f;
    public readonly List<Consideration> Considerations = new();
    public Node Behavior;                         // optional BT subtree to run when chosen (hybrid)

    public UtilityAction(string name) => Name = name;
    public UtilityAction With(Consideration c) { Considerations.Add(c); return this; }

    public float Score(Blackboard bb)
    {
        int n = Considerations.Count;
        if (n == 0) return Weight;

        float product = 1f;
        for (int i = 0; i < n; i++) product *= Considerations[i].Evaluate(bb);

        // Compensation: add back some of what extra factors removed (Curves.Compensate).
        return Weight * Curves.Compensate(product, n);
    }
}
```

## 評価器 — スコアリングと選択

評価者はすべての行動に対してスコアを付け、1つを選択します。3つの戦略を提供します：**argmax**（最適）、**ソフトマックス**（確率的にスコアに重み付けされたもの — 多様性を保ちつつ無駄な選択を避け）、**重み付きランダム**（スコアの純粋な合計）。さらに **ヒステリシス**（現在の行動に対するインエラスボーナス）を追加し、エージェントが選択を揺らさずに決定するようにします。

両方の選択子は、インエラやソフトマックス重みの計算前に非正の原始スコアを除外する。行動が該当しない場合、現在の行動をクリアし、`null`を返す。呼び出し側がこの無行動結果を処理する必要がある。厳密にゼロの考慮値を用いることで、硬い制約を表現する。

```csharp
public sealed class UtilityEvaluator
{
    private readonly List<UtilityAction> _actions = new();
    private UtilityAction _current;

    public UtilityEvaluator Add(UtilityAction a) { _actions.Add(a); return this; }

    // Argmax with hysteresis: the currently-committed action gets a small bonus.
    public UtilityAction SelectBest(Blackboard bb, float inertiaBonus = 0.05f)
    {
        UtilityAction best = null; float bestScore = float.NegativeInfinity;
        foreach (var a in _actions)
        {
            float s = a.Score(bb);
            if (s <= 0f) continue;                      // inertia cannot revive a vetoed action
            if (a == _current) s += inertiaBonus;      // stickiness to avoid jitter
            if (s > bestScore) { bestScore = s; best = a; }
        }
        _current = best;
        return best;
    }

    // Softmax: choose proportionally to exp(score/temperature). Higher temp = more random.
    // Subtract the best score before exp(): with a small temperature, exp(score / 0.01)
    // overflows float to infinity and the roll stops working. The result is unchanged.
    public UtilityAction SelectSoftmax(Blackboard bb, System.Random rng, float temperature = 0.2f)
    {
        var weights = new float[_actions.Count];  // allocate once as a field on hot paths
        float maxScore = float.NegativeInfinity;
        int lastEligible = -1;
        for (int i = 0; i < _actions.Count; i++)
        {
            weights[i] = _actions[i].Score(bb);
            if (weights[i] <= 0f) { weights[i] = 0f; continue; }
            lastEligible = i;
            if (weights[i] > maxScore) maxScore = weights[i];
        }
        if (lastEligible == -1) { _current = null; return null; }
        float t = System.MathF.Max(temperature, 1e-4f);
        double sum = 0;
        int lastWeighted = -1;
        for (int i = 0; i < weights.Length; i++)
        {
            if (weights[i] <= 0f) continue;
            weights[i] = System.MathF.Exp((weights[i] - maxScore) / t);
            sum += weights[i];
            if (weights[i] > 0f) lastWeighted = i;
        }
        double roll = rng.NextDouble() * sum;          // retain precision near the exclusive upper bound
        for (int i = 0; i < weights.Length; i++)
        {
            if (weights[i] <= 0f) continue;            // also skip zero when the random roll is zero
            if ((roll -= weights[i]) < 0f) { _current = _actions[i]; return _actions[i]; }
        }
        _current = _actions[lastWeighted];            // never fall back to an underflowed zero weight
        return _current;
    }
}
```

使用方法：各決定ステップでスコアを評価し、勝者の`Behavior`（ハイブリッド）を実行するか、そのハンドラを直接呼び出す。チューニング中に各行動のリアルスコアをデバッグバーとして描画することで確認する。ユーティリティのバグは、ほとんどが曲線の形状が誤っているか、事実が正規化されていないことが原因であり、これらは画面上で明らかである。
