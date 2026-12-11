<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot C# / .NET (4.x)

GodotをC#に書き込み、ソースジェネレーターが受け入れる形式で作成し、コマンドラインからビルドし、正常に実行されることを確認してください。ターゲットは**Godot 4.7 .NET**であり、これは**.NET 8以降**SDK（Androidでは9以降）が必要です。.NET8および9は2026-11-10以降サポート外となり、**.NET 10 (LTS)**SDKをインストールしてください。まず`.csproj`を読みましょう：その`Sdk="Godot.NET.Sdk/x.y.z"`はエンジンバージョンです。

## 作業手順

1. **ツールチェーンを確認。** プロジェクトは Godot **.NET** エディタビルド（標準ビルドでは C# を読み込めない）および .NET SDK を必要とする。`dotnet --list-sdks` に 8.0 以上が表示されるべきであり、Android にエクスポートする場合は 9.0 以上が必要である。インストールした場合、サポートされている SDK（10.0 LTS）を使用すること。8.0 または 9.0 は使用しない。
2. **すべてのスクリプトは`public partial class`である**がその`.cs`ファイル名と一致し、Godot型を継承するもの。`[Export]`、`[Signal]`およびメソッドバインディングを接続するジェネレーターは、`partial`クラスに対してのみ動作します。
3. **PascalCaseにおけるオーバーライドライフサイクルメソッドをオーバーライドする** に `double` デルタ：`_Ready()`、`_Process(double delta)`、`_PhysicsProcess(double delta)`。
4. **シグナル：** `[Signal]` デリゲート名の `XxxEventHandler` が `Xxx` シグナル、`Xxx` C# イベントおよび `SignalName.Xxx` に変更された。`EmitSignal(SignalName.Xxx, ...)` で発行する。
5. **終了前に確認：**
   - ビルド: プロジェクトフォルダから`dotnet build <project>.csproj`を実行する必要があり、エラーなく0を返すべきである。Godotの実行時環境はC#をコンパイルしないため、ヘッドレス実行では最後にビルドされたものを使用する。 (`godot --headless --build-solutions --quit`もエディタ経由でビルドされる。)
   - 煙を.NETエディタバイナリで実行：`godot --headless --path <project> --quit-after 300 > run.log 2>&1`、その後`grep -nE "SCRIPT ERROR|^ERROR:" run.log`。コールバック内で未処理の例外は`ERROR:`としてログに記録され、ゲームは継続して実行され、終了コードは0のままになる。
   - `godot-nodes-scenes`がインストールされている場合、`python3 ../godot-nodes-scenes/scripts/check_godot_project.py <project>`は`.tscn`ファイル内の破損したスクリプトやシーンパスをキャッチする。
   - CIにおける動作テストでは、`godot-gdscript-headless-testing`に従い、テストステップの前にビルドを行う。

## パターン

### 1. ノードスクリプト：ライフサイクル、[Export]、GetNode<T>

```csharp
using Godot;

public partial class Player : CharacterBody2D
{
    [Export] public float Speed { get; set; } = 200.0f;
    [Export] public float JumpVelocity { get; set; } = -400.0f;

    private AnimatedSprite2D _sprite;

    public override void _Ready()
    {
        _sprite = GetNode<AnimatedSprite2D>("AnimatedSprite2D");
    }

    public override void _PhysicsProcess(double delta)
    {
        Vector2 v = Velocity;                       // struct copy: edit, then assign back
        if (!IsOnFloor())
            v += GetGravity() * (float)delta;
        if (Input.IsActionJustPressed("jump") && IsOnFloor())
            v.Y = JumpVelocity;

        float dir = Input.GetAxis("move_left", "move_right");
        v.X = dir != 0 ? dir * Speed : Mathf.MoveToward(v.X, 0, Speed);

        Velocity = v;
        MoveAndSlide();
    }
}
```

### 2. シグナルがC#イベントとして扱われる

```csharp
using Godot;

public partial class Health : Node
{
    [Signal] public delegate void HealthChangedEventHandler(int current, int max);

    private int _hp = 100;

    public override void _Ready() => HealthChanged += OnHealthChanged;

    public override void _ExitTree() => HealthChanged -= OnHealthChanged;

    public void TakeDamage(int amount)
    {
        _hp = Mathf.Max(_hp - amount, 0);
        EmitSignal(SignalName.HealthChanged, _hp, 100);
    }

    private void OnHealthChanged(int current, int max) => GD.Print($"HP {current}/{max}");
}
```

### シーンのインスタンス化

```csharp
public partial class Spawner : Node2D
{
    private static readonly PackedScene Bullet = GD.Load<PackedScene>("res://bullet.tscn");

    public void Shoot(Vector2 at)
    {
        var b = Bullet.Instantiate<Node2D>();
        b.Position = ToLocal(at);   // world -> this parent's space, before _Ready runs
        AddChild(b);
    }
}
```

### 4. C#からGDScriptを呼び出す

```csharp
Node gd = GetNode("Enemy");                       // a node with a .gd script
gd.Call("take_damage", 10);                       // snake_case names, checked at runtime
int score = gd.Get("score").AsInt32();
gd.Connect("died", Callable.From(OnDied));
```

## 注意事項

- **`Cannot instantiate C# script because the associated class could not be found`** → クラス名がファイル名と異なり（大小文字敏感）、またはプロジェクトが再ビルドされていません。
- **生成コードによるビルドエラー、またはInspectorに`[Export]`が存在しない** → クラスが `partial` でない、またはプロジェクトが再ビルドされていない。インスペクタは最後の成功したビルド時のメンバーのみを表示する。
- **`CallDeferred("AddChild", node)`が動作しない** → 文字列ベースのエンジン呼び出し（`Call`, `CallDeferred`, `Get`, `Set`, `Connect`）は、エンジンの snake_case 名前を使用する。`MethodName.AddChild`（または `"add_child"`）を渡す。
- **オーバーライドは実行されない** → ケースや署名が間違っている（`_process`、または`float delta`）。C# は PascalCase と `double` を使用する。
- **`error GD0201: The name of the delegate ... must end with 'EventHandler'`** → `XxxEventHandler` に名前を変更してください。シグナル名はサフィックスを除いた名前です。
- **`ObjectDisposedException`がシグナルハンドラー内で使われている** → 受け取ったオブジェクトが解放され、送信側が生き残っていた。Godot がその接続を切断できなかったのは、シグナルがカスタム `[Signal]` またはハンドラが変数をキャプチャするラムダ関数だったため。`-=` を `_ExitTree()` でアンサブスクライブ（パターン2）し、使用するノードが存在しない場合、`GodotObject.IsInstanceValid(node)` を確認する。
- **`Velocity.X`の編集はコンパイルされない**→ `Vector2`,  `Color`そして  `Transform2D`構造物である。 コピー、変更、再割り当て。
- **言語間呼び出しは何もしない** → 名前は翻訳されない：GDScript は C# ノードをその C# 名前（`node.TakeDamage(10)`）で呼び出し、C# は GDScript をその snake_case 名前（`Call("take_damage", 10)`）で呼び出す。引数の数が間違っているか、名前が誤っている `Call()` は、.NET エディタバイナリ（たとえば煙の実行）で実行された際に `ERROR: Invalid call ...` をログ出力するが、これはデバッグのみであり、テスト中に効果を確認するためアサートも行う。
- **`Console.WriteLine` の出力が欠落しています**→ 使用 `GD.Print`/`GD.PrintErr`/ `GD.PushError`出力パネルおよびログファイルに到達します。
- **Webエクスポートに失敗する** → C# プロジェクトは Godot 4 でウェブにエクスポートできない。Android および iOS は動作するが実験的であり、iOS エクスポートには macOS が必要である。
- **Androidエクスポートは失敗するがデスクトップでは正常に動作する** → 生成された`.csproj`はAndroidで`net9.0`に切り替わるため、.NET9以降のSDKが必要です。ファイルを編集する際もこの条件を維持してください。

## 参考資料

- `references/csharp-setup-and-interop.md` に関する `.csproj` の詳細および NuGet、エクスポート属性のバリエーション、`Godot.Collections` と `System.Collections`、`await ToSignal(...)`、`[GlobalClass]` リソース、GDScript から C# までの API テーブル、および各プラットフォームのエクスポートに関するノートを参照してください

## 関連 Skills

- `godot-gdscript`：これらのパターンの GDScript への対応
- `godot-signals-groups`：シグナルアーキテクチャ、言語に依存しない
- `godot-resources`：データリソース；`[GlobalClass]` は C# の `class_name` です
- `godot-export`：プリセットおよびコマンドラインエクスポート
- `unity-csharp-scripting`:  C#で Unity開発者向け。

## バージョンに関する注意

最終確認日：2026-11-30、Godot 4.7.2 ドキュメントおよびエンジンソース（C# はこの確認のためにビルドまたは実行されませんでした）に基づく

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- SDK の最小要件：.NET 8 以降、.NET 9 以降（Android エクスポート用）。生成された `.csproj` は `net8.0` および `net9.0` に適用され、`GodotTargetPlatform` が `android` の場合に .NET 8 および 9 は 2026-11-10 でサポート終了；.NET 10（LTS）は 2028-11-14 までサポートされています
- Godot 4.8（RC1、2026-11-27）は .NET 10 以降を必要とします
- Webエクスポート：C# における Godot 4. でのサポートは行われていません。AndroidおよびiOS：4.2以降で実験的に提供されています。
- 出典: [C# の基本](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html), [.NET サポートポリシー](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core), [C# のシグナル](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_signals.html), [言語間スクリプト](https://docs.godotengine.org/en/stable/tutorials/scripting/cross_language_scripting.html), [ProjectGenerator.cs @ 4.7.2](https://github.com/godotengine/godot/blob/4.7.2-stable/modules/mono/editor/GodotTools/GodotTools.ProjectEditor/ProjectGenerator.cs), [ExceptionUtils.cs @ 4.7.2](https://github.com/godotengine/godot/blob/4.7.2-stable/modules/mono/glue/GodotSharp/GodotSharp/Core/NativeInterop/ExceptionUtils.cs), [Godotのリリース](https://github.com/godotengine/godot/releases).
