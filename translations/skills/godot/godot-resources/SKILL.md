<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot リソース (4.x)

`Resource`オブジェクトとしてモデル化し、`.tres`/`.res`に保存して安全に共有し、読み込み時に遅延を起こさない。**Godot 4.7**ターゲット（バージョンノートを参照）。

## 使いどころ

- アイテム、ステータス、敵設定、会話文、レベルメタデータなどのデータファイル；カスタム `Resource` サブクラス；`ResourceLoader`/`ResourceSaver` コード

***否定*を使用する場合：** シーン構造 → `godot-nodes-scenes`；プレイヤーの実行進捗、スロット、移行 → `save-systems`；C# → `godot-csharp`。

## コアワークフロー

1. **サブクラス `Resource`** と `class_name` および型付き `@export` フィールド（パターン1）。`class_name` はエディタが「新規リソース」やエクスポートタイプとして提供できるようにするもの。
2. **`.tres`ファイルとしてインスタンスを作成する。** そのまま書ける（パターン2）です。FileSystem ドックやインスペクタをクリックする必要はありません。大きな生成データには、バイナリ`.res`を使用してください。
3. **ノードから参照リソース** と `@export var data: ItemResource` または `@export var loot: Array[ItemResource]`、またはコード内でパスでロードします。
4. **読み込み** と `preload`（定常パス）または `load`（変動パス）；大規模シーンには `ResourceLoader.load_threaded_request` を使用してください（参照を参照）。
5. **変更する前に複製** が実行時における共有リソースを読み込み（パターン3）；同じパスを読み込んだすべてのノードが同じオブジェクトを保持します。
6. **終了前に確認する必要があります**
   - `.tres`/`.gd`ファイルを追加または移動した後、`godot-nodes-scenes`スキルの`scripts/check_godot_project.py <project-dir>`を実行して破損した`ext_resource`パス、uid、idを検出する。すべての`ERROR`を修正する。
   - データが正しく読み込まれ、コピーされているかをヘッドレステスト（パターン4）で確認する：まず、新規チェックアウトで`godot --headless --path . --import`を1回実行（これにより`class_name`タイプが解決される）、その後`godot --headless --path . --script res://tests/test_items.gd`を実行し、終了コードを読み取る。Godotバイナリ（`godot`、`godot4`、`$GODOT_BIN`）がない場合、ユーザーに両行を実行して出力結果を貼り付けてもらう。

## パターン

### 1. カスタムデータリソース

```gdscript
# res://items/item.gd
extends Resource
class_name ItemResource

@export var id: StringName = &""
@export var display_name: String = "Item"
@export_multiline var description: String = ""
@export var icon: Texture2D
@export var max_stack: int = 99
@export var value: int = 0
```

### 2. ハンドライターメソッドとしての`.tres`

```ini
[gd_resource type="Resource" script_class="ItemResource" format=3]

[ext_resource type="Script" path="res://items/item.gd" id="1_item"]

[resource]
script = ExtResource("1_item")
id = &"sword"
display_name = "Sword"
max_stack = 1
value = 50
```

`uid=`属性を除外する。次回ファイルが保存されたときにGodotがそれらを追加する。除外されたフィールドはスクリプトのデフォルト値を保持する。

### 3. 変更する前に共有データを複製

```gdscript
func give_unique_copy(template: ItemResource) -> ItemResource:
    # true = deep: copies nested arrays/dictionaries and *embedded* sub-resources, but
    # sub-resources saved in their own .tres stay shared. Use
    # template.duplicate_deep(Resource.DEEP_DUPLICATE_ALL) to copy those as well.
    var copy: ItemResource = template.duplicate(true)
    copy.value += 5                # mutating the copy won't touch the template .tres
    return copy
```

### 4. ヘッドレスチェック：ファイルがクラスとして読み込まれ、コピーは独立している

```gdscript
# res://tests/test_items.gd
extends SceneTree

func _initialize() -> void:
    var failed := 0
    var sword := load("res://items/sword.tres") as ItemResource
    if sword == null:
        failed += 1
        push_error("sword.tres did not load as ItemResource")
    else:
        var copy: ItemResource = sword.duplicate(true)
        copy.value += 1
        if copy.value == sword.value:
            failed += 1
            push_error("duplicate(true) shares state with the template")
    print("Results: %d failed" % failed)
    quit(1 if failed > 0 else 0)
```

## 注意事項

- **リソースは参照で共有される**すべて  `load()`あるパスは同じキャッシュされたオブジェクトを返すため、変更するとすべてのユーザーが変更されます(また、再度保存することで変更がファイル内に書き込まれます)。 インスタンス状態ごとに重複するか、または設定します  `resource_local_to_scene = true`シーンインスタンスごとにコピーの場合。
- **深コピーでも元のサブリソースが変更される**→  `duplicate(true)`ファイルに埋め込まれたサブリソースのコピーのみ。1つは独自のリソースとして保存される  `.tres`(e.g共有された  `stats.tres`内側 `goblin.tres`) 同じオブジェクトのままです。 使用  `duplicate_deep(Resource.DEEP_DUPLICATE_ALL)`それらもコピーしなければならない場合。
- **`class_name`はエディタおよびタイプ使用時に必須である。** これがないと、"新しいリソース"からクラスが読み込まれず、`@export`型として使えないです。
- **ヘッドレスまたはCI実行時に`class_name`が「宣言されていない」となる。** → 新規チェックアウト時に`.godot/`のグローバルクラスキャッシュが欠落しています。まず`godot --headless --path . --import`を実行してください。
- **`res://`はエクスポートされたゲームでは読み取り専用である。** 実行時データを`user://`に書き込みます。`ResourceSaver.save`を`res://`に変換するのは、プロジェクトフォルダから実行している間のみ有効です。
- **`.gd`または`.tres`をエディタ外に移動すると`ext_resource`パスが破損する。** スクリプトとともに`.uid`サイドカーアイテムを移動し、チェックを行うと、まだ解決可能なuidを持つ場合、リンクが維持されます。
- **リソースに格納されたノードはシリアライズされない** リソースはデータを保持する；シーンを `PackedScene` として参照するが、ノードインスタンスには参照しない。
- **サイクル参照** (A が B を保持し、B が A を保持) は、保存または読み込み時に正常に動作しない可能性がある；データグラフはサイクルを避けるか、ID でリンクする必要がある。
- **`preload`と`load`の比較。** `preload`は定常パスを必要とし、スクリプトと共に読み込まれます。`load`は実行時パスを取るため、最初に`ResourceLoader.exists()`を確認してください（オプションファイル）。
- **エクスポートされたリソースは読み込める** `.tres` ファイルはデフォルトでバイナリに変換される (`editor/export/convert_text_resources_to_binary` だが、`.pck` に含まれるすべての内容が抽出可能なので、その中には機密情報を含まない。

## 参考資料

- `references/resource-patterns.md` を読み込む必要がある場合、スレッドによるロードと進行状況、`resource_local_to_scene`、`@tool` リソース、新しいファイルタイプ用のカスタム `ResourceFormatLoader`/`Saver`、UID の処理、または多数のデータファイル用のレジストリレイアウトを使用します.

## 関連 Skills

- `godot-gdscript` は、`@export` アノテーションでリソースフィールドを定義する際に使用されます.
- `godot-nodes-scenes` は、シーンのインスタンス化とリソースデータの共有、およびチェックャーの処理に使用されます.
- `save-systems` は、実行時進行状況を永続化するためのもの（静的データとは別）です.
- `godot-gdscript-headless-testing` を使用して、CI でのデータテストを実行します.
- `unity-scriptableobjects`等価について  Unityパターン。

## バージョンに関する注意

2026-11-03 まで確認済み。Godot 4.7.2-stable（2026-08-18 にリリース）に対応。

- `Resource.duplicate_deep()` および `DEEP_DUPLICATE_ALL` は 4.5 から存在します.
- `.uid` 用のスクリプトおよびシェーダーのサイドカーファイルは 4.4 から存在し、それらをコミットしてください.
- テキスト形式が書き込みます  `script_class`では  `[gd_resource]`ヘッダー;4.6以降、書き込みや読み取りが終了した `load_steps`そのため、それを格納する古いファイルは引き続き読み込まれます。

ソース：[リソース @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/Resource.xml)、[resource_format_text.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/scene/resources/resource_format_text.cpp)、[リソース](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html)、[Godot プロジェクト内のファイルパス](https://docs.godotengine.org/en/stable/tutorials/io/data_paths.html)。
