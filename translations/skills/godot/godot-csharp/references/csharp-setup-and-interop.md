<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot C# の設定と相互運用リファレンス (Godot 4.7 .NET)

`godot-csharp`の深さ補助。

コンテンツ：プロジェクトの設定；エクスポート属性；コレクション：Godot とシステム；アシントとシグナル；C# におけるカスタムリソース；C# から GDScript を呼び出す；一般的な Godot C# API の対応；ビルド／エクスポートの注意点。

## プロジェクト設定

- **Godot .NET** エディタビルド（ラベル「.NET」／「Mono」）を使用してください.
- **.NET SDK** をインストール：Godot 4.7 は **.NET 8** またはそれ以降、および **.NET 9** またはそれ以降が必要であり、Android へのエクスポートに使用します。.NET 8 および 、9 は 2026-11-10 以降サポート終了；.NET 10 (LTS) をインストールしてください.
- 最初の C# スクリプトは `<Project>.csproj` と `<Project>.sln` を作成します。`.csproj` は `<Project Sdk="Godot.NET.Sdk/4.7.x">`（これは GodotSharp API をインポートする）を設定し、`<TargetFramework>net8.0</TargetFramework>` を設定し、`GodotTargetPlatform` が `android` のときのみ適用される2番目の `net9.0` の値を追加します。編集時にその条件を維持してください。
- エディタからビルド（プレイ中にビルドされます）または `dotnet build` を使用します。エディタ設定では外部エディタ（VS、VS Code、Rider）を選択できます。
- NuGet パッケージを追加するには、`.csproj` `<ItemGroup>` を編集して再ビルドしてください。

## エクスポート属性

```csharp
[Export] public int Lives = 3;
[Export(PropertyHint.Range, "0,100,1")] public int Percent;
[Export(PropertyHint.Range, "0,1,0.01,or_greater")] public float Gain = 1f;
[Export(PropertyHint.File, "*.json")] public string DataPath;
[Export(PropertyHint.Enum, "Idle,Walk,Run")] public string State;
[Export] public Godot.Collections.Array<PackedScene> Waves = new();
[Export] public NodePath TargetPath;

[ExportGroup("Movement")]
[Export] public float Speed = 200f;
[ExportSubgroup("Air")]
[Export] public float AirControl = 0.4f;

[ExportCategory("Debug")]
[Export] public bool ShowGizmos;
```

`[ExportGroup]`/`[ExportSubgroup]`/`[ExportCategory]` でインスペクタを整理します。

## コレクション：Godot と システム

- `Godot.Collections.Array` および `Godot.Collections.Dictionary`（および一般的な `Array<T>`/`Dictionary<TKey,TValue>`）は Variant バックで、`[Export]` できるほか、エンジン API に渡され、GDScript と共有できる
- `System.Collections.Generic.List<T>`/`Dictionary<,>` は通常のC#であり、純粋なC#論理では速いが、**動作できません**はエンジン呼び出しにVariantsを期待する場合に直接エクスポートまたは渡すことができる。
- 必要な場合に変換：`new Godot.Collections.Array<int>(myList)`

## アシントとシグナルの組み合わせ

```csharp
public async void OpenChest()
{
    var anim = GetNode<AnimationPlayer>("AnimationPlayer");
    anim.Play("open");
    await ToSignal(anim, AnimationPlayer.SignalName.AnimationFinished);
    SpawnLoot();
}

// Timer await:
await ToSignal(GetTree().CreateTimer(0.5), SceneTreeTimer.SignalName.Timeout);
```

`ToSignal(obj, SignalName.X)` は C# の GDScript `await obj.x` に相当する

## カスタム リソース による C#

```csharp
using Godot;

[GlobalClass]                              // makes it appear in the New Resource dialog
public partial class ItemResource : Resource
{
    [Export] public string DisplayName { get; set; } = "Item";
    [Export] public int Value { get; set; }
    [Export] public Texture2D Icon { get; set; }
}
```

`[GlobalClass]` は C# の GDScript `class_name` に相当する。通常のロード／複製：`GD.Load<ItemResource>("res://sword.tres")`、`resource.Duplicate(true)`

## C# を GDScript から呼び出す

A   C#`[GlobalClass]`または、いずれか  C#ノードは、  GDScriptノード/クラス別。  GDScript通話  C#メソッド/プロパティが直接使用された場合  C#メンバーは `public`. 逆に  C#通話  GDScript経由 `Call`/`Get`/ `Set`そして、つながる  `Callable.From(method)`または `new Callable(this, MethodName.OnFoo)`.

## 一般的な Godot C# API の相当品

| GDScript | C# |
|----------|-----|
| `print(x)` | `GD.Print(x)` |
| `preload`/`load` | `GD.Load<T>("res://...")` |
| `instantiate()` | `packed.Instantiate<T>()` |
| `$Path` / `get_node` | `GetNode<T>("Path")` |
| `%Unique` | `GetNode<T>("%Unique")` |
| `queue_free()` | `QueueFree()` |
| `emit_signal("x", a)` | `EmitSignal(SignalName.X, a)` |
| `randf()` / `randi()` | `GD.Randf()` / `GD.Randi()` |
| `deg_to_rad(d)` | `Mathf.DegToRad(d)` |
| `is_instance_valid(o)` | `GodotObject.IsInstanceValid(o)` |

## ビルド／エクスポートの注意点

- サポート対象のエクスポートターゲット：Windows、Linux、macOS、および Android および iOS（両方実験的）。デスクトップエクスポートではゲームとともに .NET ランタイムが含まれる；Android では Mono ランタイムを使用；iOS は NativeAOT でコンパイルされ、Mac からエクスポートする必要がある
- **Webはサポートされていません** による C# プロジェクトは Godot 4 でエクスポートに失敗する。ウェブビルドでは GDScript を使用する。
- 生成された `obj/`, `bin/`, および `.godot/` をバージョン管理から除外してください (`.gitignore`).
